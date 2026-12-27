"""The buried titan: repair it, watch it dig itself out, climb in and crush the swarm."""
import math

import operations

PARTS = ("LEGS", "WEAPONS", "CORE")
QUOTA = 400                     # bugs to kill: a minute or so of fighting
ALIVE = 46                      # most of the swarm on the field at once
WALK = 130.0
RISE = 3.5


class Titan(operations.Operation):
    def __init__(self, g, x, y, kind="titan"):
        super().__init__(g, x, y, kind)
        self.sites = [(x - 246, y + 130), (x, y - 270), (x + 246, y + 130)]
        self.phase = "repair"
        self.step = 0
        self.clock = 0.0
        self.tx, self.ty = x, y             # where its feet are
        self.pilots = []                    # driver first, gunner second
        self.riders = []
        self.aim = (1.0, 0.0)
        self.face = 1.0
        self.walk = 0.0                     # stride, for the legs and the footfalls
        self.foot = 0
        self.punch = self.cool = self.salvo = 0.0
        self.shells = []                    # [x, y, vx, vy, life]
        self.swarm = []
        self.kills = 0
        self.wave = 0.0

    # ---- on foot -------------------------------------------------------------------------------------------
    @property
    def hides(self):
        return True

    @property
    def use_r(self):
        return 76 if self.phase == "board" else 52

    def hatch(self):
        return self.x, self.y + 34

    def targets(self):
        if self.done:
            return []
        if self.phase == "repair":
            return [self.sites[self.step]]
        return [self.hatch()] if self.phase == "board" else []

    def prompt(self):
        return "ACTION: CLIMB IN" if self.phase == "board" else "HOLD ACTION: REPAIR " + PARTS[min(2, self.step)]

    def points(self):
        if self.done or self.phase == "rise":
            return []
        return self.targets() or [(self.tx, self.ty)]

    def status(self):
        if self.done:
            return "DONE"
        if self.phase == "repair":
            return "REPAIR %d/3" % self.step
        if self.phase == "fight":
            return "BUGS %d/%d" % (self.kills, QUOTA)
        return {"rise": "IT WAKES", "board": "CLIMB IN"}[self.phase]

    def interact(self, p, held, pressed, dt):
        if p.cpu or self.done or not (held or pressed) or not self.targets():
            return
        if math.dist((p.x, p.y), self.targets()[0]) > self.use_r:
            return
        g = self.g
        if self.phase == "board":
            if pressed:
                self.board(p)
            return
        if not held:
            return
        self.progress[self.step] += dt / 1.5
        if self.progress[self.step] < 1.0:
            return
        self.fixed.add(self.step)
        self.step += 1
        g.sfx("success", 1)
        g.shake = [0.8 for _ in g.shake]
        if self.step < 3:
            g.banner("%s REPAIRED - THE GROUND IS SHAKING" % PARTS[self.step - 1], 2.5)
            g.make_pack(*self.sites[self.step], 3 + g.level // 3, 240, spread=100)
        else:
            self.phase, self.clock = "rise", 0.0
            g.banner("THE TITAN WAKES!", 3)
            g.sfx("alarm", 1)

    def board(self, first):
        g = self.g
        crew = [p for p in g.alive_players() if not p.cpu]
        self.pilots = sorted(crew, key=lambda p: p is not first)
        for p in self.pilots:
            if p.hack:
                p.hack.cancel()
            if p.carry:
                p.carry.drop()
            p.ride, p.charge, p.release_action = self, None, True
            p.x, p.y = self.tx, self.ty
        self.phase, self.active, self.clock = "fight", True, 0.0
        self.riders = [p for p in g.alive_players() if p.cpu]       # the CPU buddy sits it out inside
        for p in self.riders:
            p.ride = self
        self.had = len(g.pickups)
        g.sfx("hatch", 1)
        g.banner("THE SWARM IS COMING - CRUSH THEM!", 3)
        for _ in range(26):
            self.hatchling()

    def focus(self, p):
        return self.tx, self.ty - 145

    # ---- in the cockpit ------------------------------------------------------------------------------------
    def ride(self, p, inp, dt):
        """One pilot does everything; with two, one walks and punches while the other shoots."""
        if p in self.riders:
            p.x, p.y = self.tx, self.ty - 10
            p.inv = max(p.inv, 0.5)
            p.firing = p.moving = False
            return
        if p not in self.pilots:
            p.ride = None
            return
        pressed = inp.get("actp", False)
        if p.release_action:
            p.release_action = inp.get("act", False)
            pressed = False
        p.inv = max(p.inv, 0.5)
        p.firing = p.moving = False
        alone = len(self.pilots) == 1
        fx, fy = inp.get("fx", 0), inp.get("fy", 0)
        if p is self.pilots[0]:
            mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
            n = math.hypot(mx, my)
            if n > 1:
                mx, my = mx / n, my / n
            if n > 0.15:
                g = self.g
                old_x, old_y = self.tx, self.ty
                self.tx = max(130.0, min(g.W - 130.0, self.tx + mx * WALK * dt))
                self.ty = max(220.0, min(g.H - 40.0, self.ty + my * WALK * dt))
                if g.cut and abs(self.tx-g.cut[0]) < 115:
                    if not g.crossing_open() or abs(self.ty-g.cut[1]) >= 31:
                        if abs(old_x-g.cut[0]) >= 115:
                            self.tx = old_x
                        else:
                            self.ty = old_y
                self.walk += dt * 2.3
                if abs(mx) > 0.2:
                    self.face = 1.0 if mx > 0 else -1.0
                if int(self.walk * 2) != self.foot:
                    self.foot = int(self.walk * 2)
                    self.stomp()
            if pressed or (not alone and (fx or fy)):
                self.swing(p)
        if alone or p is self.pilots[1]:
            if fx or fy:
                m = math.hypot(fx, fy)
                self.aim = fx / m, fy / m
                self.fire()
            if not alone and pressed:
                self.missiles(p)
        p.x, p.y = self.tx, self.ty - 10
        p.vx = p.vy = 0.0

    def hit(self, x, y, radius, damage, who=0):
        g = self.g
        for e in list(g.enemies):
            if not e.dead and math.hypot(e.x - x, e.y - y) < radius + e.r:
                g.dmg_enemy(e, damage, who)

    def stomp(self):
        x = self.tx + (38 if self.foot % 2 else -38)
        self.hit(x, self.ty, 62, 90, self.pilots[0].i)
        g = self.g
        g.booms.append([x, self.ty + 6, 30, 0.0])
        g.shake = [max(s, 0.12) for s in g.shake]
        g.sfx("boom", 0.25)

    def swing(self, p):
        if self.punch > 0:
            return
        self.punch = 0.55
        x, y = self.tx + self.face * 150, self.ty - 20
        self.hit(x, y, 115, 220, p.i)
        self.hit(self.tx, self.ty, 90, 120, p.i)
        g = self.g
        for _ in range(4):
            g.booms.append([x + g.rng.uniform(-70, 70), y + g.rng.uniform(-55, 55), 40, 0.0])
        g.shake = [max(s, 0.3) for s in g.shake]
        g.sfx("boom", 0.7)

    def muzzle(self):
        return self.tx + self.aim[0] * 92, self.ty - 118 + self.aim[1] * 70

    def fire(self):
        if self.cool > 0:
            return
        self.cool = 0.2
        x, y = self.muzzle()
        # the barrel is high up, so shells angle down onto the ground where they're aimed
        tx, ty = self.tx + self.aim[0] * 330, self.ty + self.aim[1] * 250
        d = math.hypot(tx - x, ty - y) or 1.0
        self.shells.append([x, y, (tx - x) / d * 720, (ty - y) / d * 720, d / 720])
        self.g.sfx("shoot", 0.6)

    def missiles(self, p):
        if self.salvo > 0:
            return
        self.salvo = 3.5
        g = self.g
        live = [e for e in g.enemies if not e.dead and math.hypot(e.x - self.tx, e.y - self.ty) < 420]
        for e in g.rng.sample(live, min(8, len(live))):
            g.booms.append([e.x, e.y, 46, 0.0])
            self.hit(e.x, e.y, 36, 160, p.i)
        g.sfx("launch", 0.8)

    # ---- the run -------------------------------------------------------------------------------------------
    def hatchling(self):
        g = self.g
        a = g.rng.uniform(0, math.tau)
        far = g.rng.uniform(330, 470)
        x, y = g.free_point(self.tx + math.cos(a) * far * 1.15, self.ty + math.sin(a) * far * 0.85, 10)
        roll = g.rng.random()
        kind = "crawler" if roll < 0.86 else "spitter" if roll < 0.96 else "brute"
        self.swarm.append(g.add_enemy(kind, x, y, None))

    def update(self, dt):
        if self.done:
            return
        g = self.g
        self.clock += dt
        self.punch = max(0.0, self.punch - dt)
        self.cool -= dt
        self.salvo = max(0.0, self.salvo - dt)
        if self.phase == "rise":
            g.shake = [max(s, 0.1) for s in g.shake]
            if int(self.clock * 6) != int((self.clock - dt) * 6):
                g.booms.append([self.x + g.rng.uniform(-130, 130), self.y + g.rng.uniform(-10, 40), 44, 0.0])
                g.sfx("boom", 0.3)
            if self.clock >= RISE:
                self.phase = "board"
                g.banner("CLIMB IN!", 2.5)
        if self.phase != "fight":
            return
        for s in list(self.shells):
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
            struck = any(not e.dead and math.hypot(e.x - s[0], e.y - s[1]) < e.r + 8 for e in g.enemies)
            if struck or s[4] <= 0:
                g.booms.append([s[0], s[1], 34, 0.0])
                self.hit(s[0], s[1], 46, 70, self.pilots[-1].i)
                self.shells.remove(s)
        dead = sum(1 for e in self.swarm if e.dead)
        self.kills = min(QUOTA, self.kills + dead)
        self.swarm = [e for e in self.swarm if not e.dead]
        if self.kills >= QUOTA:
            self.victory()
            return
        self.wave -= dt
        if self.wave <= 0:
            self.wave = 0.6
            for _ in range(min(5, ALIVE - len(self.swarm))):
                self.hatchling()

    def victory(self):
        g = self.g
        for e in self.swarm:
            if not e.dead:
                g.dmg_enemy(e, 99999)
        self.swarm, self.shells = [], []
        del g.pickups[self.had + 8:]            # a tidy reward, not a carpet of crates
        for i, p in enumerate(self.pilots + self.riders):
            p.ride = None
            p.x, p.y = g.free_point(self.tx - 40 + 80 * i, self.ty + 56, 12)
            p.inv, p.release_action = 2.0, True
        self.pilots, self.riders = [], []
        self.x, self.y = self.monument = self.tx, self.ty    # it stands guard where you left it
        g.banner("SWARM CRUSHED! THE TITAN STANDS GUARD", 3.5)
        g.sfx("success", 1)
        self.finish()
