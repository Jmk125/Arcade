"""Train intercept: a terminal by the line, bikes dropped from orbit, and a running gunfight."""
import math
import random

import operations

TRACK = 270.0                       # the line runs across the middle of the chase screen
CARS = (                            # tail first, engine last: name, left edge, length, half height, spots, strength
    ("TAIL GUN CAR", 0, 230, 52, ((0.5, -1), (0.5, 1)), 14),
    ("MISSILE CAR", 290, 230, 52, ((0.28, -1), (0.72, -1), (0.5, 1)), 12),
    ("CARGO CAR", 580, 270, 56, ((0.25, -1), (0.75, -1), (0.25, 1), (0.75, 1)), 10),
    ("ENGINE", 910, 300, 62, ((0.3, -1), (0.62, -1), (0.3, 1), (0.62, 1)), 14),
)
CARGO = 2
LENGTH = 1210
BIKE, SPEED = 14.0, 285.0
RUSH = 440.0                        # how fast the ground goes by
PASS, DROP, MOUNT, LEAVE, INTRO = 3.0, 4.6, 5.4, 6.2, 8.0
REWARDS = ("weapon", "health", "weapon", "grenade", "weapon", "health")


class TrainJob(operations.Operation):
    """The objective on the planet: empty tracks and a terminal."""

    def __init__(self, g, x, y, kind="train"):
        super().__init__(g, x, y, kind)

    def targets(self):
        return [] if self.done or self.g.dive else [(self.x, self.y)]

    def points(self):
        return [] if self.done else [(self.x, self.y)]

    def prompt(self):
        return "ACTION: INTERCEPT THE TRAIN"

    def status(self):
        return "DONE" if self.done else "CALL"

    def line(self):
        return self.y - 100

    def interact(self, p, held, pressed, dt):
        if p.cpu or not pressed or self.done or self.g.dive or math.dist((p.x, p.y), (self.x, self.y)) > self.use_r:
            return
        if any(q.carry for q in self.g.alive_players()):
            self.g.banner("DELIVER CARGO FIRST")
            return
        self.g.dive = Chase(self.g, self)
        self.g.banner("TRAIN INCOMING!", 2)
        self.g.sfx("alarm", 1)

    def update(self, dt):
        pass


class Bike:
    def __init__(self, p, x, y):
        self.p, self.x, self.y = p, x, y
        self.hp = 100.0
        self.inv = self.cool = self.wreck = 0.0
        self.face = (1.0, 0.0)


class Chase:
    stage = "train"

    def __init__(self, g, job):
        self.g, self.job = g, job
        self.rng = random.Random(g.seed ^ 0x7A11)
        self.crew = g.alive_players()
        for p in self.crew:
            if p.hack:
                p.hack.cancel()
            p.charge = None
            p.ride = self
            p.vx = p.vy = 0.0
        self.phase = "intro"            # intro, chase, stop, loot, out
        self.clock = self.time = 0.0
        self.mounted = False
        self.bikes = []
        self.car = 0
        self.spots = [[[CARS[i][1] + CARS[i][2] * u, TRACK + CARS[i][3] * side, CARS[i][5]]
                       for u, side in CARS[i][4]] for i in range(len(CARS))]
        self.cam = -330.0
        self.scroll, self.speed = 0.0, RUSH
        self.shots, self.bullets, self.missiles = [], [], []
        self.mines, self.rocks, self.booms, self.jets = [], [], [], []
        self.turret = [1.5 + i * 0.6 for i in range(len(CARS))]
        self.special = 2.5
        self.rock = 2.0
        self.shake = 0.0
        self.message, self.until = "", 0.0
        self.looted = False

    # ---- helpers ------------------------------------------------------------------------------------------
    @property
    def hides(self):
        return self.mounted             # troopers are drawn until they are on their bikes

    def focus(self, p):
        return self.job.x, self.job.y - 60

    def say(self, text, seconds=2.5):
        self.message, self.until = text, seconds

    def humans(self):
        return [p for p in self.crew if not p.cpu]

    def boom(self, x, y, size=30, loud=True):
        self.booms.append([x, y, size, 0.0])
        if loud:
            self.g.sfx("boom", min(1.0, size / 60))

    def bike_of(self, p):
        return next((b for b in self.bikes if b.p is p), None)

    def ride(self, p, inp, dt):
        """The surface trooper does nothing while the chase runs; tick() reads the controls."""

    # ---- one frame ----------------------------------------------------------------------------------------
    def tick(self, dt, inputs):
        self.clock += dt
        self.time += dt
        self.until = max(0.0, self.until - dt)
        self.shake = max(0.0, self.shake - dt)
        self.booms = [[x, y, size, age + dt] for x, y, size, age in self.booms if age + dt < 0.5]
        if self.phase == "intro":
            self.intro(dt, inputs)
            return
        self.scroll += self.speed * dt
        for b in self.bikes:
            self.drive(b, inputs, dt)
        if self.bikes:
            xs = [b.x for b in self.bikes if not b.p.cpu]
            want = max(-380.0, min(LENGTH - 600.0, sum(xs) / len(xs) - 430))
            self.cam += (want - self.cam) * min(1.0, 4 * dt)
        self.fly(dt)
        if self.phase == "chase":
            self.attack(dt)
        elif self.phase == "stop":
            self.speed = max(0.0, RUSH * (1 - self.clock / 3.5))
            if self.rng.random() < dt * 7:
                self.boom(CARS[3][1] + self.rng.uniform(20, 280), TRACK + self.rng.uniform(-60, 60),
                          self.rng.randint(24, 48))
                self.shake = 0.3
            if self.clock >= 4.0:
                self.phase, self.clock = "loot", 0.0
                self.say("GRAB THE CARGO!", 4)
        elif self.phase == "out" and self.clock >= 1.6:
            self.surface()

    def intro(self, dt, inputs):
        g = self.g
        was = self.clock - dt
        if was < 0.3 <= self.clock:
            g.sfx("launch", 1)
        if was < DROP <= self.clock:
            g.sfx("boom", 1)
        if was < MOUNT <= self.clock:
            g.sfx("hatch", 1)
            self.mounted = True
        if was < LEAVE <= self.clock:
            g.sfx("descent", 1)
        self.shake = max(self.shake, 0.1) if self.clock < PASS else self.shake
        skip = self.clock > 1.0 and any(i and i.get("actp") for i in inputs)
        if self.clock >= INTRO or skip:
            self.start()

    def start(self):
        self.phase, self.clock, self.mounted = "chase", 0.0, True
        humans = self.humans()
        self.bikes = [Bike(p, -200.0 - 60 * k, TRACK + (-130 if k % 2 == 0 else 130))
                      for k, p in enumerate(humans)]
        self.bikes += [Bike(p, -290.0, TRACK + 160) for p in self.crew if p.cpu]
        self.say("SHOOT THE GLOWING PARTS - TAIL GUN FIRST", 3.5)

    def drive(self, b, inputs, dt):
        p = b.p
        b.inv = max(0.0, b.inv - dt)
        b.cool -= dt
        if b.wreck > 0:
            b.wreck -= dt
            b.x -= 160 * dt
            if b.wreck <= 0:
                b.x = max(self.cam + 60, b.x - 120)
                b.y = TRACK + (-160 if b.y < TRACK else 160)
                b.hp, b.inv = 100.0, 2.0
                self.g.sfx("hatch", 0.8)
            return
        fire = None
        inp = {}
        if p.cpu:
            lead = self.bikes[0]
            mx = max(-1.0, min(1.0, (lead.x - 80 - b.x) / 50))
            my = max(-1.0, min(1.0, (lead.y + (44 if lead.y > TRACK else -44) - b.y) / 50))
            if self.phase == "chase":
                live = [s for s in self.spots[self.car] if s[2] > 0 and (s[1] < TRACK) == (b.y < TRACK)]
                if live:
                    s = min(live, key=lambda s: math.hypot(s[0] - b.x, s[1] - b.y))
                    d = math.hypot(s[0] - b.x, s[1] - b.y) or 1.0
                    if d < 320:
                        fire = (s[0] - b.x) / d, (s[1] - b.y) / d
        else:
            inp = (inputs[p.i] or {}) if p.i < len(inputs) else {}
            mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
            fx, fy = inp.get("fx", 0), inp.get("fy", 0)
            if fx or fy:
                m = math.hypot(fx, fy)
                fire = fx / m, fy / m
        n = math.hypot(mx, my)
        if n > 1:
            mx, my = mx / n, my / n
        drag = -30.0 if self.phase == "chase" else 0.0      # ease off and you drop back
        b.x += (mx * SPEED + drag) * dt
        b.y += my * SPEED * dt
        b.x = max(self.cam + 24, min(self.cam + 936, b.x))
        b.y = max(34.0, min(506.0, b.y))
        self.block(b)
        if fire and b.cool <= 0:
            b.cool = 0.14
            b.face = fire
            self.shots.append([b.x + fire[0] * 16, b.y + fire[1] * 16, fire[0] * 700, fire[1] * 700, 0.6])
            self.g.sfx("shoot", 0.3)
        if (self.phase == "loot" and not p.cpu and inp.get("actp") and not self.looted
                and self.by_cargo(b)):
            self.looted = True
            self.phase, self.clock = "out", 0.0
            self.say("CARGO SECURED!", 3)
            self.g.sfx("success", 1)

    def by_cargo(self, b):
        _, left, wide, half = CARS[CARGO][:4]
        return left - 30 < b.x < left + wide + 30 and abs(b.y - TRACK) < half + 62

    def block(self, b):
        """Bikes slide along the cars; the couplings are the only way across."""
        for _, left, wide, half, _, _ in CARS:
            x0, x1 = left - 11, left + wide + 11
            y0, y1 = TRACK - half - BIKE, TRACK + half + BIKE
            if x0 < b.x < x1 and y0 < b.y < y1:
                push = min((b.x - x0, "l"), (x1 - b.x, "r"), (b.y - y0, "u"), (y1 - b.y, "d"))[1]
                if push == "l":
                    b.x = x0
                elif push == "r":
                    b.x = x1
                elif push == "u":
                    b.y = y0
                else:
                    b.y = y1

    def damage(self, b, amount):
        if b.p.cpu or b.inv > 0 or b.wreck > 0 or self.phase != "chase":
            return False
        b.hp -= amount * (0.75, 1.0, 1.3)[self.g.diff]
        b.inv = 0.6
        self.shake = max(self.shake, 0.25)
        self.g.sfx("hurt", 0.8)
        if b.hp <= 0:
            b.hp, b.wreck = 0.0, 1.8
            self.boom(b.x, b.y, 44)
            self.say("BIKE WRECKED - NEW ONE INBOUND", 2)
        return True

    # ---- the train fights back ----------------------------------------------------------------------------
    def nearest(self, x, y):
        live = [b for b in self.bikes if b.wreck <= 0 and not b.p.cpu]
        return min(live, key=lambda b: math.hypot(b.x - x, b.y - y)) if live else None

    def aim(self, x, y, speed, spread=0.0):
        b = self.nearest(x, y)
        if not b or math.hypot(b.x - x, b.y - y) > 620:
            return
        a = math.atan2(b.y - y, b.x - x) + spread
        self.bullets.append([x, y, math.cos(a) * speed, math.sin(a) * speed, 3.0])

    def attack(self, dt):
        g, rng = self.g, self.rng
        hard = 1.0 + 0.04 * min(10, g.level)
        for i in range(self.car, len(CARS)):
            self.turret[i] -= dt * hard
            if self.turret[i] <= 0:
                self.turret[i] = 2.3
                x = CARS[i][1] + CARS[i][2] * 0.5
                if self.cam - 60 < x < self.cam + 1020:
                    self.aim(x, TRACK, 210)
        self.special -= dt * hard
        _, left, wide, half = CARS[self.car][:4]
        if self.special <= 0 and left < self.cam + 1100:
            middle = left + wide * 0.5
            if self.car == 0:                               # a spread from the tail gun
                self.special = 2.6
                for spread in (-0.3, 0.0, 0.3):
                    self.aim(left + 20, TRACK, 230, spread)
            elif self.car == 1:                             # homing missiles
                self.special = 2.4
                for side in (-1, 1):
                    self.missiles.append([middle + side * 50, TRACK, 0.0, side * 190.0, 4.0])
                g.sfx("launch", 0.4)
            elif self.car == 2:                             # mines rolled off the side
                self.special = 1.1
                side = rng.choice((-1, 1))
                self.mines.append([left + 10, TRACK + side * (half + rng.uniform(24, 150))])
            else:                                           # steam from the boiler
                self.special = 2.2
                for side in (-1, 1):
                    self.jets.append([left + wide * rng.choice((0.3, 0.62, 0.45)), side, 0.0])
        self.rock -= dt
        if self.rock <= 0:
            self.rock = rng.uniform(0.9, 1.5)
            side = rng.choice((-1, 1))
            self.rocks.append([self.cam + 1250, TRACK + side * rng.uniform(105, 225), rng.uniform(16, 26)])

    def fly(self, dt):
        for s in list(self.shots):
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
            if self.strike(s) or s[4] <= 0:
                self.shots.remove(s)
        for q in list(self.bullets):
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[4] -= dt
            hit = next((b for b in self.bikes if not b.p.cpu and math.hypot(b.x - q[0], b.y - q[1]) < 15), None)
            if hit:
                self.damage(hit, 7)
            if hit or q[4] <= 0:
                self.bullets.remove(q)
        for m in list(self.missiles):
            b = self.nearest(m[0], m[1])
            if b and m[4] < 3.6:
                d = math.hypot(b.x - m[0], b.y - m[1]) or 1.0
                k = min(1.0, 2.2 * dt)
                m[2] += ((b.x - m[0]) / d * 200 - m[2]) * k
                m[3] += ((b.y - m[1]) / d * 200 - m[3]) * k
            m[0] += m[2] * dt
            m[1] += m[3] * dt
            m[4] -= dt
            hit = next((b for b in self.bikes if not b.p.cpu and math.hypot(b.x - m[0], b.y - m[1]) < 20), None)
            if hit:
                self.damage(hit, 14)
            if hit or m[4] <= 0:
                self.boom(m[0], m[1], 26)
                self.missiles.remove(m)
        for m in list(self.mines):
            m[0] -= 170 * dt
            hit = next((b for b in self.bikes if not b.p.cpu and math.hypot(b.x - m[0], b.y - m[1]) < 24), None)
            if hit:
                self.damage(hit, 16)
                self.boom(m[0], m[1], 36)
            if hit or m[0] < self.cam - 60:
                self.mines.remove(m)
        for r in list(self.rocks):
            r[0] -= self.speed * 0.85 * dt
            for b in self.bikes:
                if math.hypot(b.x - r[0], b.y - r[1]) < r[2] + 10:
                    self.damage(b, 18)
            if r[0] < self.cam - 80:
                self.rocks.remove(r)
        for j in list(self.jets):
            j[2] += dt
            if 0.8 <= j[2] < 1.5:
                half = CARS[3][3]
                for b in self.bikes:
                    away = (b.y - TRACK) * j[1]
                    if abs(b.x - j[0]) < 34 and half - 4 < away < half + 135:
                        self.damage(b, 13)
            if j[2] >= 1.5:
                self.jets.remove(j)

    def strike(self, s):
        """One of our shots: glowing spots first, then whatever solid thing is in the way."""
        x, y = s[0], s[1]
        if self.phase == "chase":
            for spot in self.spots[self.car]:
                if spot[2] > 0 and math.hypot(spot[0] - x, spot[1] - y) < 21:
                    spot[2] -= 1
                    self.boom(x, y, 9, False)
                    if spot[2] <= 0:
                        self.boom(spot[0], spot[1], 46)
                        self.shake = 0.35
                        self.cleared()
                    return True
        for m in self.missiles:
            if math.hypot(m[0] - x, m[1] - y) < 16:
                self.boom(m[0], m[1], 22)
                self.missiles.remove(m)
                return True
        for m in self.mines:
            if math.hypot(m[0] - x, m[1] - y) < 17:
                self.boom(m[0], m[1], 28)
                self.mines.remove(m)
                return True
        if any(math.hypot(r[0] - x, r[1] - y) < r[2] for r in self.rocks):
            return True
        return any(left < x < left + wide and abs(y - TRACK) < half - 6 for _, left, wide, half, _, _ in CARS)

    def cleared(self):
        if any(s[2] > 0 for s in self.spots[self.car]):
            return
        _, left, wide, half = CARS[self.car][:4]
        for _ in range(6):
            self.boom(left + self.rng.uniform(0, wide), TRACK + self.rng.uniform(-half, half), 40, False)
        self.g.sfx("boom", 1)
        for b in self.bikes:
            b.hp = min(100.0, b.hp + 35)
        self.car += 1
        self.special = 2.0
        if self.car < len(CARS):
            self.say("%s DOWN - NOW THE %s" % (CARS[self.car - 1][0], CARS[self.car][0]), 3)
            return
        self.car = len(CARS) - 1
        self.phase, self.clock = "stop", 0.0
        self.bullets, self.missiles, self.mines, self.jets, self.rocks = [], [], [], [], []
        self.say("BOILER BLOWN - THE TRAIN IS STOPPING!", 3.5)
        self.g.sfx("success", 1)

    # ---- back to the planet -------------------------------------------------------------------------------
    def surface(self):
        g, job = self.g, self.job
        g.dive = None
        for p in self.crew:
            p.ride = None
            p.inv = max(p.inv, 1.8)
            p.release_action = True
            p.charge = None
        weapons = __import__("game").WEAPON_ORDER
        for i, kind in enumerate(REWARDS):
            x, y = g.free_point(job.x - 100 + 40 * i, job.y + 55 + 14 * (i % 2), 14)
            g.pickups.append(dict(x=x, y=y, kind=kind, w=g.rng.choice(weapons), age=0.0, crate=True))
        job.finish()
