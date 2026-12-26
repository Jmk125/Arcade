"""The Ancient Gate: haul three relics, open it, and go into the Dark Between."""
import math
import random

import operations

RELICS = 3
OPENING = 14.0
W, H = 1800, 1300                   # the realm
ENTRY = (900.0, 1150.0)
BEACONS = ((340.0, 860.0), (1460.0, 720.0), (640.0, 280.0))
LAMP, HALF = 340.0, 0.46            # reach and half-angle of a lamp
FOOT = 72.0                         # the small glow around your feet
BEACON_GLOW = 165.0
SPEED = 176.0
MASKS = 5
SEGMENTS = 3


def relic_spots(x, y):
    return [(x - 246, y + 110), (x, y - 246), (x + 246, y + 110)]


class Relic:
    """Held in your arms. It slows you a little."""
    kind = "relic"
    slow, heavy = 0.78, False

    def __init__(self, gate, p, i):
        self.gate, self.p, self.i = gate, p, i

    def drop(self):
        if self.p.carry is self:
            self.p.carry = None
        if self.gate.held.pop(self.i, None):
            self.gate.relics[self.i] = self.p.x, self.p.y + 14


class NightGate(operations.Operation):
    """The objective on the planet."""
    use_r = 58

    def __init__(self, g, x, y, kind="portal"):
        super().__init__(g, x, y, kind)
        self.sites = relic_spots(x, y)
        self.relics = {i: g.free_point(*pt, 24) for i, pt in enumerate(self.sites)}
        self.held = {}
        self.placed = 0
        self.phase = "gather"
        self.timer = OPENING
        self.wave = 1.0

    def targets(self):
        if self.done or self.g.dive:
            return []
        if self.phase == "gather":
            out = list(self.relics.values())
            if self.held:
                out.append((self.x, self.y))
            return out
        return [(self.x, self.y)] if self.phase == "enter" else []

    def points(self):
        if self.done:
            return []
        return self.targets() or [(self.x, self.y)]

    def prompt(self):
        if self.phase == "enter":
            return "ACTION: STEP THROUGH THE GATE"
        return "ACTION: TAKE OR PLACE A RELIC"

    def status(self):
        if self.done:
            return "DONE"
        if self.phase == "gather":
            return "RELICS %d/%d" % (self.placed, RELICS)
        return "%ds" % math.ceil(self.timer) if self.phase == "opening" else "ENTER"

    def interact(self, p, held, pressed, dt):
        g = self.g
        if p.cpu or not pressed or self.done or g.dive:
            return
        if self.phase == "enter":
            if math.dist((p.x, p.y), (self.x, self.y)) < self.use_r:
                g.dive = Realm(g, self)
                g.sfx("descent", 1)
            return
        if self.phase != "gather":
            return
        if p.carry and p.carry.kind == "relic":
            if math.dist((p.x, p.y), (self.x, self.y)) < self.use_r:
                self.held.pop(p.carry.i, None)
                p.carry = None
                p.release_action = True
                self.placed += 1
                g.sfx("success", 1)
                g.shake = [0.5 for _ in g.shake]
                if self.placed >= RELICS:
                    self.phase = "opening"
                    g.banner("THE GATE IS WAKING - DEFEND IT", 3)
                    g.sfx("alarm", 1)
                else:
                    g.banner("RELIC %d OF %d IN PLACE" % (self.placed, RELICS), 2)
        elif p.carry is None and self.relics:
            i = min(self.relics, key=lambda k: math.dist(self.relics[k], (p.x, p.y)))
            if math.dist(self.relics[i], (p.x, p.y)) < self.use_r:
                del self.relics[i]
                self.held[i] = p.carry = Relic(self, p, i)
                p.release_action = True
                g.sfx("pickup", 1)
                g.banner("CARRY IT TO THE GATE", 2)
                g.make_pack(*self.sites[i], 2 + g.level // 3, 260, spread=100)

    def update(self, dt):
        if self.done or self.phase != "opening":
            return
        g = self.g
        if not any(math.dist((p.x, p.y), (self.x, self.y)) < 230 for p in g.alive_players()):
            return
        self.timer -= dt
        self.wave -= dt
        if self.wave <= 0:
            self.wave = 3.2
            g.spawn_wave(self.x, self.y, 4 + g.level // 3, 230, 300)
        if self.timer <= 0:
            self.timer = 0.0
            self.phase = "enter"
            g.banner("THE GATE IS OPEN", 3)
            g.sfx("launch", 1)


# ---- beyond the gate ----------------------------------------------------------------------------------------
class Soul:
    def __init__(self, p, x, y):
        self.p, self.x, self.y = p, x, y
        self.aim = -math.pi / 2
        self.lamp = True
        self.inv = self.cool = self.revive = self.step = 0.0
        self.down = False


class Thing:
    def __init__(self, kind, x, y, hp):
        self.kind, self.x, self.y = kind, x, y
        self.hp = hp
        self.awake = kind != "mimic"
        self.holds = None
        self.age = 0.0
        self.flash = 0.0
        self.dead = False


class King:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.state, self.t = "circle", 2.5
        self.angle = 0.0
        self.vx = self.vy = 0.0
        self.hp = self.full = 1
        self.flash = 0.0


class Realm:
    stage = "realm"

    def __init__(self, g, gate):
        self.g, self.gate = g, gate
        self.rng = random.Random(g.seed ^ 0xDA2C)
        self.crew = g.alive_players()
        for p in self.crew:
            if p.hack:
                p.hack.cancel()
            if p.carry:
                p.carry.drop()
            p.ride = p.charge = None
        humans = [p for p in self.crew if not p.cpu]
        self.souls = [Soul(p, ENTRY[0] - 30 + 60 * k, ENTRY[1] - 70) for k, p in enumerate(humans)]
        self.souls += [Soul(p, ENTRY[0], ENTRY[1] - 20) for p in self.crew if p.cpu]
        self.phase = "seek"             # seek, omen, mask, court, night, shatter, run, out
        self.clock = self.time = 0.0
        self.lit = [False] * len(BEACONS)
        self.progress = [0.0] * len(BEACONS)
        self.spent = [False] * len(BEACONS)
        self.things, self.shots, self.orbs, self.bursts = [], [], [], []
        self.dropped = []               # lamps lying on the ground: [x, y, soul]
        self.king = None
        self.masks, self.real, self.hits = [], 0, 0
        self.spawn = 4.0
        self.hand_wait = 6.0
        self.beat = 0.0
        self.murmur = 5.0
        self.checkpoint = (ENTRY[0], ENTRY[1] - 70)
        self.fallen = 0.0
        self.shake = 0.0
        self.message, self.until = "FOLLOW THE VIOLET LIGHT", 4.0
        self.cam = [ENTRY[0] - 480, ENTRY[1] - 420]

    # ---- helpers ------------------------------------------------------------------------------------------
    def say(self, text, seconds=3.0):
        self.message, self.until = text, seconds

    def humans(self):
        return [s for s in self.souls if not s.p.cpu]

    def standing(self):
        return [s for s in self.humans() if not s.down]

    def nearest(self, x, y, lamps=False):
        live = [s for s in self.standing() if s.lamp or not lamps]
        return min(live, key=lambda s: math.hypot(s.x - x, s.y - y)) if live else None

    @property
    def lights_out(self):
        return self.phase == "night" and self.king and self.king.state != "stunned"

    def in_cone(self, s, x, y):
        dx, dy = x - s.x, y - s.y
        d = math.hypot(dx, dy)
        if d > LAMP:
            return False
        turn = (math.atan2(dy, dx) - s.aim + math.pi) % math.tau - math.pi
        return abs(turn) < HALF

    def visible(self, x, y, feet=True):
        """Is this spot lit by anything steady?  The glow at your feet shows things, but doesn't stop them."""
        for s in self.souls:
            if s.down:
                continue
            if feet and math.hypot(x - s.x, y - s.y) < FOOT:
                return True
            if s.lamp and not self.lights_out and self.in_cone(s, x, y):
                return True
        for i, (bx, by) in enumerate(BEACONS):
            if self.lit[i] and not self.spent[i] and math.hypot(x - bx, y - by) < BEACON_GLOW:
                return True
        return False

    def burst(self, x, y, size, color=(170, 110, 255)):
        self.bursts.append([x, y, size, 0.0, color])

    def goal(self):
        """Where the arrow points."""
        if self.phase == "seek":
            return BEACONS[sum(self.lit)]
        if self.phase == "run":
            return ENTRY
        if self.phase == "night":
            live = [b for i, b in enumerate(BEACONS) if not self.spent[i]]
            s = self.nearest(self.king.x, self.king.y)
            return min(live, key=lambda b: math.dist(b, (s.x, s.y))) if live and s else None
        return None

    def focus_point(self):
        live = self.standing() or self.humans()
        return (sum(s.x for s in live) / len(live), sum(s.y for s in live) / len(live))

    # ---- one frame ----------------------------------------------------------------------------------------
    def tick(self, dt, inputs):
        self.clock += dt
        self.time += dt
        self.until = max(0.0, self.until - dt)
        self.shake = max(0.0, self.shake - dt)
        self.bursts = [[x, y, size, age + dt, c] for x, y, size, age, c in self.bursts if age + dt < 0.55]
        if self.phase == "out":
            if self.clock >= 1.6:
                self.surface()
            return
        for s in self.souls:
            self.walk(s, inputs, dt)
        fx, fy = self.focus_point()
        want = max(0.0, min(W - 960.0, fx - 480)), max(0.0, min(H - 540.0, fy - 270))
        for k in (0, 1):
            self.cam[k] += (want[k] - self.cam[k]) * min(1.0, 5 * dt)
        self.fly(dt)
        self.creep(dt)
        self.story(dt)
        self.sounds(dt)
        if self.humans() and not self.standing() and self.phase != "out":
            self.fallen += dt
            if self.fallen > 2.0:
                self.regroup()
        else:
            self.fallen = 0.0

    def walk(self, s, inputs, dt):
        p = s.p
        s.inv = max(0.0, s.inv - dt)
        s.cool -= dt
        if s.down:
            helper = next((q for q in self.souls if q is not s and not q.down and not q.p.cpu
                           and (math.hypot(q.x - s.x, q.y - s.y) < 55 or q.lamp and self.in_cone(q, s.x, s.y))), None)
            s.revive = s.revive + dt if helper else max(0.0, s.revive - dt)
            if s.revive >= 2.5:
                s.down, s.revive, s.inv = False, 0.0, 2.0
                p.hp = p.mhp * 0.5
                self.say("BACK ON YOUR FEET")
                self.g.sfx("respawn", 1)
            return
        fire = None
        held = False
        if p.cpu:
            lead = next((q for q in self.humans() if not q.down), None) or self.humans()[0]
            dx, dy = lead.x - 46 - s.x, lead.y + 30 - s.y
            mx, my = max(-1.0, min(1.0, dx / 45)), max(-1.0, min(1.0, dy / 45))
            s.aim = lead.aim + math.pi          # covers your back
            near = [t for t in self.things if t.awake and self.in_cone(s, t.x, t.y)]
            if near:
                t = min(near, key=lambda t: math.hypot(t.x - s.x, t.y - s.y))
                fire = math.atan2(t.y - s.y, t.x - s.x)
        else:
            inp = (inputs[p.i] or {}) if p.i < len(inputs) else {}
            mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
            ax, ay = inp.get("fx", 0), inp.get("fy", 0)
            held = inp.get("act", False)
            if ax or ay:
                fire = math.atan2(ay, ax)
                s.aim = fire
        n = math.hypot(mx, my)
        if n > 1:
            mx, my = mx / n, my / n
        if n > 0.1:
            s.step += dt * 8
        s.x = max(40.0, min(W - 40.0, s.x + mx * SPEED * dt))
        s.y = max(40.0, min(H - 40.0, s.y + my * SPEED * dt))
        others = [q for q in self.humans() if q is not s and not q.down]
        if others and not p.cpu:            # the two of you can't leave each other's screen
            o = others[0]
            s.x = max(o.x - 720, min(o.x + 720, s.x))
            s.y = max(o.y - 380, min(o.y + 380, s.y))
        if fire is not None and s.cool <= 0:
            s.cool = 0.17
            fire = self.assist(s, fire)
            self.shots.append([s.x + math.cos(fire) * 16, s.y + math.sin(fire) * 16,
                               math.cos(fire) * 660, math.sin(fire) * 660, 0.55])
            self.g.sfx("shoot", 0.3)
        for d in list(self.dropped):
            if d[2] is s and math.hypot(d[0] - s.x, d[1] - s.y) < 34:
                s.lamp = True
                self.dropped.remove(d)
                self.g.sfx("pickup", 1)
        if self.phase == "seek" and held and not p.cpu:
            i = sum(self.lit)
            if math.dist((s.x, s.y), BEACONS[i]) < 60:
                self.progress[i] += dt / 3.5
                if self.progress[i] >= 1.0:
                    self.kindle(i)

    def assist(self, s, fire):
        """Eight directions are coarse: bend a shot onto whatever is close to the line of fire."""
        marks = [(t.x, t.y) for t in self.things if t.awake]
        if self.phase == "court":
            marks += self.masks
        elif self.king:
            marks.append((self.king.x, self.king.y))
        best, off = fire, 0.40
        for x, y in marks:
            turn = (math.atan2(y - s.y, x - s.x) - fire + math.pi) % math.tau - math.pi
            if abs(turn) < off and math.hypot(x - s.x, y - s.y) < 360:
                best, off = fire + turn, abs(turn)
        return best

    def kindle(self, i):
        g = self.g
        self.lit[i] = True
        bx, by = BEACONS[i]
        self.burst(bx, by, 150, (190, 140, 255))
        self.checkpoint = (bx, by + 50)
        for s in self.humans():
            s.p.hp = min(s.p.mhp, s.p.hp + s.p.mhp * 0.35)
        g.sfx("success", 1)
        if i == 0:
            self.say("FIRST BEACON.  NOT EVERY LIGHT IS YOURS...", 4)
            for x, y in ((800, 900), (1180, 780)):
                self.things.append(Thing("mimic", x, y, 7))
        elif i == 1:
            self.say("SECOND BEACON.  HOLD ON TO YOUR LAMP...", 4)
            for x, y in ((1120, 460), (840, 520)):
                self.things.append(Thing("mimic", x, y, 7))
        else:
            self.phase, self.clock = "omen", 0.0
            self.things = []
            self.say("SOMETHING VAST IS LOOKING AT YOU", 3.5)
            g.sfx("alarm", 0.8)

    def hurt(self, s, damage):
        if s.p.cpu or s.inv > 0 or s.down or self.phase in ("shatter", "out"):
            return False
        s.p.hp -= damage * (0.75, 1.0, 1.3)[self.g.diff]
        s.inv = 1.1
        self.shake = max(self.shake, 0.3)
        self.g.sfx("hurt", 1)
        if s.p.hp <= 0:
            s.p.hp, s.down = 1.0, True
            self.say("%s IS DOWN - SHINE YOUR LAMP ON THEM" % s.p.name if len(self.humans()) > 1
                     else "THE DARK TAKES YOU...", 3)
        return True

    def regroup(self):
        x, y = self.checkpoint
        self.fallen = 0.0
        for k, s in enumerate(self.souls):
            s.x, s.y = x - 20 + 40 * k, y
            s.down, s.lamp, s.inv = False, True, 2.5
            if not s.p.cpu:
                s.p.hp = s.p.mhp * 0.6
        self.things = [t for t in self.things if t.kind == "mimic" and not t.awake]
        self.orbs, self.dropped = [], []
        if self.king:
            self.king.x, self.king.y = x, y - 420
            self.king.state, self.king.t = "circle", 2.5
        self.say("YOU WAKE BESIDE THE LAST LIGHT", 3)

    def fly(self, dt):
        for q in list(self.shots):
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[4] -= dt
            if self.strike(q) or q[4] <= 0:
                self.shots.remove(q)
        for o in list(self.orbs):
            o[0] += o[2] * dt
            o[1] += o[3] * dt
            o[4] -= dt
            hit = next((s for s in self.standing() if math.hypot(s.x - o[0], s.y - o[1]) < 17), None)
            if hit:
                self.hurt(hit, 9)
            if hit or o[4] <= 0:
                self.orbs.remove(o)

    def strike(self, q):
        x, y = q[0], q[1]
        for t in self.things:
            if not t.dead and math.hypot(t.x - x, t.y - y) < 20:
                t.hp -= 1
                t.flash = 0.12
                t.awake = True
                if t.hp <= 0:
                    self.kill(t)
                return True
        k = self.king
        if self.phase == "court":
            for i, (mx, my) in enumerate(self.masks):
                if math.hypot(mx - x, my - y) < 36:
                    if i != self.real:
                        self.burst(mx, my, 50)
                        self.things.append(Thing("stalker", mx, my, 3))
                        self.shuffle()
                    else:
                        k.hp -= 1
                        k.flash = 0.12
                        self.hits += 1
                        if k.hp <= 0:
                            k.x, k.y = mx, my
                            self.begin_night()
                        elif self.hits % 9 == 0:
                            self.burst(mx, my, 60)
                            self.shuffle()
                    return True
        elif k and self.phase in ("mask", "night") and math.hypot(k.x - x, k.y - y) < 50:
            if self.phase == "mask" and self.visible(k.x, k.y) or k.state == "stunned":
                k.hp -= 1
                k.flash = 0.12
                if self.phase == "mask":
                    if k.hp <= 0:
                        self.begin_court()
                elif k.hp <= 0:
                    self.shatter()
                elif k.hp % (k.full // SEGMENTS) == 0:
                    self.snuff()
            return True
        return False

    def kill(self, t):
        t.dead = True
        self.burst(t.x, t.y, 30)
        self.g.sfx("squish", 1)
        if t.holds:
            self.dropped.append([t.x, t.y, t.holds])
            t.holds = None
            self.say("YOUR LAMP IS ON THE GROUND", 2)

    # ---- the things in the dark ---------------------------------------------------------------------------
    def creep(self, dt):
        for t in self.things:
            if t.dead:
                continue
            t.age += dt
            t.flash = max(0.0, t.flash - dt)
            s = self.nearest(t.x, t.y)
            if not s:
                continue
            dx, dy = s.x - t.x, s.y - t.y
            d = math.hypot(dx, dy) or 1.0
            if t.kind == "stalker":
                if self.visible(t.x, t.y, feet=False):
                    continue                        # frozen for as long as it is watched
                speed = 126 if self.phase == "run" else 138
                t.x += dx / d * speed * dt
                t.y += dy / d * speed * dt
                if d < 24 and self.hurt(s, 11):
                    t.x, t.y = t.x - dx / d * 210, t.y - dy / d * 210
            elif t.kind == "mimic":
                if not t.awake:
                    if d < 105:
                        t.awake = True
                        self.burst(t.x, t.y, 44, (255, 90, 90))
                        self.g.sfx("spawn", 1)
                    continue
                t.x += dx / d * 150 * dt
                t.y += dy / d * 150 * dt
                if d < 26 and self.hurt(s, 16):
                    t.x, t.y = t.x - dx / d * 180, t.y - dy / d * 180
            else:                                   # a crawling hand
                if t.holds:
                    o = t.holds
                    ax, ay = t.x - o.x, t.y - o.y
                    far = math.hypot(ax, ay) or 1.0
                    if far < 290:
                        t.x += ax / far * 112 * dt
                        t.y += ay / far * 112 * dt
                    t.x = max(50.0, min(W - 50.0, t.x))
                    t.y = max(50.0, min(H - 50.0, t.y))
                    if t.age > 9:                   # it gets bored and drops it
                        self.kill(t)
                else:
                    s = self.nearest(t.x, t.y, lamps=True)
                    if not s:
                        continue
                    dx, dy = s.x - t.x, s.y - t.y
                    d = math.hypot(dx, dy) or 1.0
                    t.x += dx / d * 128 * dt
                    t.y += dy / d * 128 * dt
                    if d < 22 and not s.p.cpu and s.inv <= 0:
                        s.lamp = False
                        t.holds, t.age = s, 0.0
                        self.say("IT HAS YOUR LAMP!  SHOOT IT", 3)
                        self.g.sfx("wrong", 1)
        self.things = [t for t in self.things if not t.dead]

    def lurker(self, kind, hp):
        """Something new, out where the light isn't."""
        s = self.rng.choice(self.standing())
        for _ in range(12):
            a = self.rng.uniform(0, math.tau)
            far = self.rng.uniform(360, 470)
            x, y = s.x + math.cos(a) * far, s.y + math.sin(a) * far
            if 40 < x < W - 40 and 40 < y < H - 40 and not self.visible(x, y):
                self.things.append(Thing(kind, x, y, hp))
                return

    # ---- what happens when --------------------------------------------------------------------------------
    def story(self, dt):
        g = self.g
        two = len(self.humans()) > 1
        if not self.standing():
            return
        if self.phase in ("seek", "run"):
            lit = sum(self.lit)
            cap = (9 if two else 7) if self.phase == "run" else 2 + lit + (2 if two else 1)
            self.spawn -= dt
            if self.spawn <= 0:
                self.spawn = 0.5 if self.phase == "run" else 1.7
                if sum(t.kind == "stalker" for t in self.things) < cap:
                    self.lurker("stalker", 3)
            if self.phase == "seek" and lit >= 2:
                if not any(t.kind == "hand" for t in self.things):
                    self.hand_wait -= dt
                    if self.hand_wait <= 0:
                        self.hand_wait = 12.0
                        self.lurker("hand", 4)
            if self.phase == "run" and any(math.dist((s.x, s.y), ENTRY) < 62 for s in self.standing()):
                self.phase, self.clock = "out", 0.0
                self.say("YOU MADE IT OUT", 3)
                g.sfx("success", 1)
        elif self.phase == "omen":
            self.shake = 0.1
            if self.clock >= 3.5:
                fx, fy = self.focus_point()
                k = self.king = King(fx, fy - 380)
                k.angle = -math.pi / 2
                k.hp = k.full = 110 if two else 75
                self.phase, self.clock = "mask", 0.0
                self.say("THE FACELESS KING  -  IT CAN ONLY BE HURT IN THE LIGHT", 4)
        elif self.phase == "mask":
            self.hunt(dt)
            self.spawn -= dt
            if self.spawn <= 0:
                self.spawn = 4.0
                if len(self.things) < (4 if two else 3):
                    self.lurker("stalker", 3)
        elif self.phase == "court":
            self.court(dt)
        elif self.phase == "night":
            self.night(dt)
        elif self.phase == "shatter":
            self.shake = 0.3
            if self.rng.random() < dt * 9:
                self.burst(self.king.x + self.rng.uniform(-60, 60), self.king.y + self.rng.uniform(-70, 70),
                           self.rng.randint(24, 60), (240, 230, 255))
                g.sfx("boom", 0.7)
            if self.clock >= 3.0:
                self.phase, self.clock = "run", 0.0
                self.king = None
                self.spawn = 0.0
                for i in range(len(BEACONS)):
                    self.spent[i] = False
                self.say("THE GATE HAS REOPENED - RUN!", 4)
                g.sfx("alarm", 1)

    def hunt(self, dt):
        """Phase one: it circles out of sight, stares, then lunges."""
        k = self.king
        k.flash = max(0.0, k.flash - dt)
        s = self.nearest(k.x, k.y)
        k.t -= dt
        if k.state == "circle":
            k.angle += dt * 0.9
            fx, fy = self.focus_point()
            tx, ty = fx + math.cos(k.angle) * 380, fy + math.sin(k.angle) * 250
            k.x += (tx - k.x) * min(1.0, 2.0 * dt)
            k.y += (ty - k.y) * min(1.0, 2.0 * dt)
            if k.t <= 0:
                k.state, k.t = "stare", 0.9
                self.g.sfx("spawn", 1)
        elif k.state == "stare":
            if k.t <= 0:
                d = math.hypot(s.x - k.x, s.y - k.y) or 1.0
                k.vx, k.vy = (s.x - k.x) / d * 440, (s.y - k.y) / d * 440
                k.state, k.t = "lunge", 1.3
                self.g.sfx("launch", 0.5)
        else:
            k.x += k.vx * dt
            k.y += k.vy * dt
            if math.hypot(s.x - k.x, s.y - k.y) < 48:
                self.hurt(s, 17)
            if k.t <= 0:
                k.angle = math.atan2(k.y - s.y, k.x - s.x)
                k.state, k.t = "circle", 1.2

    def begin_court(self):
        k = self.king
        self.burst(k.x, k.y, 130, (240, 230, 255))
        self.phase, self.clock = "court", 0.0
        k.hp = k.full = 84 if len(self.humans()) > 1 else 56
        self.hits = 0
        self.court_at = list(self.focus_point())
        k.angle, k.t = 0.0, 2.5
        self.shuffle()
        self.court(0.0)
        self.say("FIVE MASKS.  ONLY THE REAL ONE CASTS A SHADOW", 4.5)
        self.g.sfx("alarm", 0.8)

    def shuffle(self):
        self.real = self.rng.choice([i for i in range(MASKS) if i != self.real])

    def court(self, dt):
        k = self.king
        k.flash = max(0.0, k.flash - dt)
        k.angle += dt * 0.42
        fx, fy = self.focus_point()
        self.court_at[0] += (fx - self.court_at[0]) * min(1.0, 0.7 * dt)
        self.court_at[1] += (fy - self.court_at[1]) * min(1.0, 0.7 * dt)
        cx, cy = self.court_at
        self.masks = [(cx + math.cos(k.angle + i * math.tau / MASKS) * 250,
                       cy + math.sin(k.angle + i * math.tau / MASKS) * 185) for i in range(MASKS)]
        k.x, k.y = self.masks[self.real]
        k.t -= dt
        if k.t <= 0:
            k.t = 1.1
            x, y = self.rng.choice(self.masks)
            s = self.nearest(x, y)
            d = math.hypot(s.x - x, s.y - y) or 1.0
            self.orbs.append([x, y, (s.x - x) / d * 165, (s.y - y) / d * 165, 3.0])
            self.g.sfx("spit", 0.8)

    def begin_night(self):
        k = self.king
        self.burst(k.x, k.y, 160, (240, 230, 255))
        self.phase, self.clock = "night", 0.0
        self.masks, self.orbs, self.things, self.dropped = [], [], [], []
        for s in self.souls:
            s.lamp = True
        for i in range(len(BEACONS)):
            self.spent[i] = False
        k.hp = k.full = SEGMENTS * (36 if len(self.humans()) > 1 else 24)
        k.state, k.t = "stalk", 2.0
        k.x, k.y = self.far_from_players()
        self.say("YOUR LAMPS ARE OUT.  LURE IT INTO A BEACON", 5)
        self.g.sfx("alarm", 1)

    def far_from_players(self):
        fx, fy = self.focus_point()
        a = self.rng.uniform(0, math.tau)
        return max(60.0, min(W - 60.0, fx + math.cos(a) * 430)), max(60.0, min(H - 60.0, fy + math.sin(a) * 300))

    def night(self, dt):
        k = self.king
        k.flash = max(0.0, k.flash - dt)
        k.t -= dt
        if k.state == "stunned":
            if k.t <= 0:                            # it shook it off; that beacon can be used again
                k.state, k.t = "stalk", 2.0
                k.x, k.y = self.far_from_players()
                self.say("IT SHOOK OFF THE LIGHT - LURE IT AGAIN", 3)
            return
        s = self.nearest(k.x, k.y)
        d = math.hypot(s.x - k.x, s.y - k.y) or 1.0
        speed = 96 + 16 * sum(self.spent)
        k.x += (s.x - k.x) / d * speed * dt
        k.y += (s.y - k.y) / d * speed * dt
        if d < 46:
            self.hurt(s, 16)
        if k.t <= 0:
            for i, (bx, by) in enumerate(BEACONS):
                if not self.spent[i] and math.hypot(k.x - bx, k.y - by) < 175:
                    k.state, k.t = "stunned", 6.0
                    self.flare = i
                    self.burst(bx, by, 190, (255, 244, 210))
                    self.say("IT'S EXPOSED - SHOOT!", 3)
                    self.g.sfx("boom", 1)
                    break

    def snuff(self):
        """A third of the King burned away, and that beacon with it."""
        k = self.king
        self.spent[self.flare] = True
        self.burst(k.x, k.y, 130, (240, 230, 255))
        k.state, k.t = "stalk", 2.0
        k.x, k.y = self.far_from_players()
        self.say("THE LIGHT DIES.  LURE IT TO ANOTHER", 3.5)
        self.g.sfx("death", 0.7)

    def shatter(self):
        k = self.king
        self.phase = "shatter"
        self.clock = 0.0
        k.state = "stunned"
        self.g.sfx("death", 1)
        self.say("THE MASK IS BREAKING!", 3)

    def sounds(self, dt):
        self.beat -= dt
        self.murmur -= dt
        near = [t for t in self.things if t.awake]
        if self.king:
            near.append(self.king)
        close = min((math.hypot(t.x - s.x, t.y - s.y) for t in near for s in self.standing()), default=999)
        if close < 210 and self.beat <= 0:
            self.beat = 0.45 + close / 330
            self.g.sfx("heartbeat", 1.0 - close / 420)
        if self.murmur <= 0:
            self.murmur = self.rng.uniform(5.0, 11.0)
            self.g.sfx("whisper", 0.7)

    # ---- back to the planet -------------------------------------------------------------------------------
    def surface(self):
        g, gate = self.g, self.gate
        g.dive = None
        for s in self.souls:
            p = s.p
            p.hp = max(p.hp, p.mhp * 0.5)
            p.inv = max(p.inv, 2.0)
            p.release_action = True
            p.charge = None
        weapons = __import__("game").WEAPON_ORDER
        for i, kind in enumerate(("weapon", "health", "weapon", "grenade", "weapon", "health")):
            x, y = g.free_point(gate.x - 100 + 40 * i, gate.y + 60 + 14 * (i % 2), 14)
            g.pickups.append(dict(x=x, y=y, kind=kind, w=g.rng.choice(weapons), age=0.0, crate=True))
        gate.finish()
