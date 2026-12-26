"""The rover: a big crawler you escort, ride as gunner, patch up, and guard while it deploys."""
import math

import operations


class Rover(operations.Operation):
    use_r = 48
    SPEED = 62.0
    ROUTE = 1300.0          # pixels of driving
    REACH = 230             # a trooper this close keeps it rolling
    HULL = 46               # bugs this close (plus their size) chew on it
    DEPLOY, CHARGE, BEAM = 2.5, 22.0, 3.0

    def __init__(self, g, x, y, kind="rover"):
        super().__init__(g, x, y, kind)
        self.started = self.stalled = False
        self.gunner = None
        self.heading = self.aim = -math.pi / 2
        self.rolled = self.cool = self.clock = self.charge = 0.0
        self.barriers = []      # [(enemy, path index)]
        self.alerted = set()
        self.moving = False
        self.wave = 3.0

    def plan_route(self):
        super().plan_route()
        cut, far, last = [], 0.0, self.start
        for pt in self.path:
            far += math.dist(last, pt)
            cut.append(pt)
            last = pt
            if far >= self.ROUTE:
                break
        self.path = cut
        self.heading = self.aim = math.atan2(cut[-1][1] - self.y, cut[-1][0] - self.x)

    def barricade(self):
        """Two webbed barriers across the route."""
        for i in (len(self.path) // 3, 2 * len(self.path) // 3):
            if i > 2:
                e = self.g.add_enemy("barrier", *self.path[i], None)
                self.barriers.append((e, i))

    def blocking(self):
        for e, i in self.barriers:
            if not e.dead and e in self.g.enemies and math.dist((e.x, e.y), (self.x, self.y)) < e.r + 70:
                return e
        return None

    @property
    def rear(self):
        return self.x - math.cos(self.heading) * 66, self.y - math.sin(self.heading) * 66

    # ---- what a trooper can do -------------------------------------------------------------------------------
    def targets(self):
        if self.done or self.phase == "beam":
            return []
        if not self.started:
            return [(self.x, self.y)]
        out = [] if self.gunner else [(self.x, self.y)]
        if self.hp < 100:
            out.append(self.rear)
        return out

    def patching(self):
        return self.started and self.hp < 100 and any(
            not p.cpu and math.dist((p.x, p.y), self.rear) < self.use_r for p in self.g.alive_players())

    def prompt(self):
        if not self.started:
            return "ACTION TO START ROVER"
        return "HOLD ACTION: PATCH ROVER" if self.patching() else "ACTION: MAN THE CANNON"

    def interact(self, p, held, pressed, dt):
        if p.cpu or not (held or pressed) or not self.targets():
            return
        g = self.g
        if not self.started:
            if pressed:
                if self.path is None:
                    self.plan_route()
                self.started = self.active = True
                self.barricade()
                g.banner("ROVER ROLLING - STAY WITH IT!", 2.5)
                g.sfx("alarm", 1)
                p.release_action = True
            return
        if self.hp < 100 and math.dist((p.x, p.y), self.rear) < self.use_r:
            if held:
                self.hp = min(100.0, self.hp + 30 * dt)
                if self.stalled and self.hp >= 35:
                    self.stalled, self.active = False, True
                    g.banner("ROVER PATCHED - MOVING", 2)
            return
        if pressed and not self.gunner and p.carry is None:
            self.gunner, p.ride, p.release_action = p, self, True
            p.x, p.y, p.vx, p.vy = self.x, self.y, 0.0, 0.0
            g.sfx("pickup", 1)
            g.banner("CANNON MANNED - ACTION TO HOP OFF", 2.5)

    def ride(self, p, inp, dt):
        """Run instead of normal movement while p mans the cannon."""
        if p is not self.gunner:
            p.ride = None
            return
        p.x, p.y, p.vx, p.vy, p.moving = self.x, self.y - 6, 0.0, 0.0, False
        p.inv = max(p.inv, 0.2)
        pressed = inp.get("actp", False)
        if p.release_action:
            p.release_action = inp.get("act", False)
        elif pressed:
            self.eject()
            return
        fx, fy = inp.get("fx", 0), inp.get("fy", 0)
        p.firing = False
        self.cool -= dt
        if fx or fy:
            self.aim = math.atan2(fy, fx)
            p.face = (math.cos(self.aim), math.sin(self.aim))
            if self.cool <= 0:
                self.cool = 0.13
                g = self.g
                ux, uy = p.face
                for side in (-9, 9):
                    g.bullets.append(g.make_bullet(self.x + ux * 8 - uy * side, self.y - 6 + uy * 8 + ux * side,
                                                   ux * 640, uy * 640, 17, 0.75, p.i))
                g.snd("shot", self.x, self.y, 0.5)

    def eject(self):
        p = self.gunner
        if not p:
            return
        self.gunner, p.ride = None, None
        p.release_action = True
        side = self.heading + math.pi / 2
        p.x, p.y = self.g.free_point(self.x + math.cos(side) * 66, self.y + math.sin(side) * 66, 12)

    # ---- the run ----------------------------------------------------------------------------------------------
    def status(self):
        if self.done:
            return "DONE"
        if not self.started:
            return "START"
        if self.stalled:
            return "STALLED"
        if self.phase in ("charge", "beam"):
            return "CHARGE %d%%" % (100 * self.charge / self.CHARGE)
        if self.phase == "deploy":
            return "DEPLOYING"
        return "ROADBLOCK" if self.blocking() else "%d HP" % self.hp

    def update(self, dt):
        if self.done:
            return
        g = self.g
        if self.gunner and (not self.gunner.alive or self.gunner.ride is not self):
            self.gunner.ride = None
            self.gunner = None
        self.moving = False
        if not self.started:
            return
        if self.phase == "beam":
            self.clock += dt
            if self.clock >= self.BEAM:
                self.eject()
                self.finish()
            return
        self.bitten(dt)
        for e, _ in self.barriers:          # disturbing a roadblock, even from afar, wakes what's inside
            if e not in self.alerted and e.hp < e.mhp:
                self.ambush(e)
        near = self.gunner or any(math.dist((p.x, p.y), (self.x, self.y)) < self.REACH for p in g.alive_players())
        if self.phase == "waiting":
            if near and not self.stalled:
                self.drive(dt)
        elif self.phase == "deploy":
            self.clock += dt
            if self.clock >= self.DEPLOY:
                self.phase, self.wave = "charge", 1.0
                g.banner("CHARGING THE BEAM - HOLD THEM OFF!", 3)
        elif self.phase == "charge" and near and not self.stalled:
            self.charge = min(self.CHARGE, self.charge + dt)
            if self.charge >= self.CHARGE:
                self.phase, self.clock = "beam", 0.0
                g.banner("FIRING!", 2.5)
                g.sfx("launch", 1)
                g.explode(self.x, self.y, 520, 400, safe=True)
                return
        self.wave -= dt
        if self.wave <= 0 and near:
            fighting = self.phase == "charge"
            self.wave = 3.8 if fighting else 5.0
            g.spawn_wave(self.x, self.y, 3 + (g.level // 3 if fighting else 0), 280, 380)

    def ambush(self, wall):
        self.alerted.add(wall)
        self.g.banner("ROADBLOCK! SHOOT IT OPEN", 3)
        self.g.sfx("alarm", 1)
        self.g.spawn_wave(wall.x, wall.y, 4 + self.g.level // 3, 120, 230)

    def drive(self, dt):
        g = self.g
        wall = self.blocking()
        if wall:
            if wall not in self.alerted:
                self.ambush(wall)
            return
        travel = dt * self.SPEED
        while travel > 0 and self.index < len(self.path):
            x, y = self.path[self.index]
            d = math.hypot(x - self.x, y - self.y)
            if d > 0.1:
                turn = (math.atan2(y - self.y, x - self.x) - self.heading + math.pi) % math.tau - math.pi
                self.heading += turn * min(1.0, 3 * dt)
            if d > travel:
                self.x += (x - self.x) * travel / d
                self.y += (y - self.y) * travel / d
                self.rolled += travel
                travel = 0
                self.moving = True
                break
            self.x, self.y = x, y
            self.rolled += d
            travel -= d
            self.index += 1
        # the big wheels squash anything small in the way
        fx, fy = self.x + math.cos(self.heading) * 44, self.y + math.sin(self.heading) * 44
        for e in list(g.enemies):
            if not e.dead and e.mhp < 60 and e.kind in ("crawler", "spitter", "bomber") and math.hypot(e.x - fx, e.y - fy) < 40 + e.r:
                g.kill(e, self.gunner.i if self.gunner else -1)
        if self.index >= len(self.path):
            self.phase, self.clock = "deploy", 0.0
            g.banner("ON SITE - DEPLOYING", 2.5)
            g.sfx("success", 1)

    def bitten(self, dt):
        if self.stalled:
            return
        for e in self.g.enemies:
            if e.dead or e.frozen or e.kind in ("barrier", "pod", "seed", "egg", "root", "nest", "tower"):
                continue
            dx, dy = e.x - self.x, e.y - self.y
            far = math.hypot(dx, dy)
            if far < e.r + self.HULL:
                self.hp -= 3.5 * dt
                if 0.01 < far < self.HULL and e.r < 24:     # the hull is solid: they can't crawl under it
                    e.x, e.y = self.x + dx / far * self.HULL, self.y + dy / far * self.HULL
        if self.hp <= 0:
            self.hp, self.stalled, self.active = 0.0, True, False
            self.g.banner("ROVER STALLED - PATCH IT AT THE BACK", 3.5)
            self.g.sfx("death", 1)
