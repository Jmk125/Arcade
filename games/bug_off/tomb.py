"""The buried tomb under the temple: dig it open, cross the traps, take the relic and run."""
import math
import random

import operations

W = 2600
TOP, BOTTOM = 70, 310               # walkable height of the halls
TIGHT = (130, 250)                  # the boulder corridor
CORRIDOR = (1240, 1880)
STAIRS = (62, 190)
RELIC = (2500, 190)
DOOR = 2300
TILES = ((1950, 118), (2150, 118), (1950, 262), (2150, 262))
TILE = 30                           # half size of a floor tile
BANDS = [270 + 100 * i for i in range(5)]
BAND = 56
DARTS = [820 + 95 * i for i in range(5)]
COFFINS = ((2360, 92), (2360, 288), (2540, 92), (2540, 288))
BOULDER = 50
SPEED = 165.0
LEASH = 290


class Temple(operations.Operation):
    """Three ruins hide the stairs; the objective ends when the relic is carried back up them."""

    def __init__(self, g, x, y, kind="temple"):
        super().__init__(g, x, y, kind)

    def descending(self):
        return not self.remaining()

    def targets(self):
        if self.done:
            return []
        return [(self.x, self.y)] if self.descending() else super().targets()

    def prompt(self):
        return "ACTION: GO DOWN THE STAIRS" if self.descending() else super().prompt()

    def status(self):
        if self.done:
            return "DONE"
        return "STAIRS OPEN" if self.descending() else super().status()

    def interact(self, p, held, pressed, dt):
        if not self.descending():
            super().interact(p, held, pressed, dt)
            if self.descending() and not self.done:
                self.g.banner("THE STAIRS ARE OPEN!", 2.5)
                self.g.sfx("hatch", 1)
            return
        if p.cpu or not pressed or self.done or math.dist((p.x, p.y), (self.x, self.y)) > self.use_r:
            return
        if any(q.carry for q in self.g.alive_players()):
            self.g.banner("DELIVER CARGO FIRST")
            return
        self.g.dive = Tomb(self.g, self)
        self.g.sfx("descent", .8)


class Tomb:
    stage = "tomb"

    def __init__(self, g, temple):
        self.g, self.temple = g, temple
        self.rng = random.Random(g.seed ^ 0x70B1)
        self.crew = g.alive_players()
        for p in self.crew:
            if p.hack:
                p.hack.cancel()
            p.ride = p.charge = None
        humans = [p for p in self.crew if not p.cpu]
        self.pos = {p.i: [110.0, 170.0 + 40 * k] for k, p in enumerate(humans)}
        for p in self.crew:
            if p.cpu:
                self.pos[p.i] = [100.0, 215.0]
        self.face = {p.i: (1.0, 0.0) for p in self.crew}
        self.step = {p.i: 0.0 for p in self.crew}
        self.cool = {p.i: 0.0 for p in self.crew}
        self.on = {p.i: None for p in self.crew}
        self.clock = 0.0
        self.phase = "in"                   # in, out (escaping), up
        self.time = 0.0
        self.door = False
        sequence = [self.rng.randrange(4)]
        while len(sequence) < 5:
            sequence.append(self.rng.choice([k for k in range(4) if k != sequence[-1]]))
        self.sequence = sequence
        self.entered = 0
        self.show = 0.0                     # clock of the symbol display
        self.carrier = None
        self.boulder = None                 # [x, speed, spin]
        self.rolled = set()
        self.mummies = []
        self.shots = []
        self.darts = []                     # [x, y, vy]
        self.rubble = []                    # [x, y, fall time left]
        self.dust = []                      # [x, y, age]
        self.wall = W + 80.0
        self.fall = self.raise_ = 0.0
        self.volley = {}
        self.shake = 0.0
        self.message, self.until = "THE TOMB: WATCH YOUR STEP", 3.0
        self.leader_trail = []

    # ---- helpers ------------------------------------------------------------------------------------------
    def humans(self):
        return [p for p in self.crew if not p.cpu]

    def say(self, text, seconds=2.5):
        self.message, self.until = text, seconds

    def camera(self):
        xs = [self.pos[p.i][0] for p in self.humans()]
        lead = self.carrier if self.carrier else None
        middle = sum(xs) / len(xs) if not lead else (self.pos[lead.i][0] * 2 + sum(xs) / len(xs)) / 3
        ahead = -70 if self.phase == "out" else 70
        return max(0.0, min(W - 640.0, middle + ahead - 320))

    def spikes_up(self, band):
        cycle, up = (1.9, 0.75) if self.phase == "out" else (2.5, 0.95)
        return (self.time - band * 0.45) % cycle < up

    def spikes_warning(self, band):
        cycle = 1.9 if self.phase == "out" else 2.5
        return (self.time - band * 0.45) % cycle > cycle - 0.35

    def bounds(self, x):
        return TIGHT if CORRIDOR[0] <= x <= CORRIDOR[1] else (TOP, BOTTOM)

    def hurt(self, p, damage):
        if p.cpu or p.inv > 0:
            return False
        p.hp = max(1.0, p.hp - damage * (0.75, 1.0, 1.3)[self.g.diff])
        p.inv, p.flash = 0.9, 0.2
        self.shake = max(self.shake, 0.25)
        self.g.sfx("hurt", 0.8)
        return True

    def knock(self, p, dx, dy):
        self.move(p, dx, dy)

    def move(self, p, dx, dy):
        x, y = self.pos[p.i]
        low, high = self.bounds(x)
        nx = max(24.0, min(W - 24.0, x + dx))
        if not self.door and x < DOOR - 12 < nx:
            nx = DOOR - 12
        lo, hi = self.bounds(nx)
        if not lo <= y <= hi:                # the corridor mouth is narrower than the halls
            if y + dy < lo - 1 or y + dy > hi + 1:
                nx = x
                lo, hi = low, high
        self.pos[p.i] = [nx, max(lo, min(hi, y + dy))]

    # ---- one frame ----------------------------------------------------------------------------------------
    def tick(self, dt, inputs):
        self.clock += dt
        self.time += dt
        self.until = max(0.0, self.until - dt)
        self.shake = max(0.0, self.shake - dt)
        if self.phase == "up":
            if self.clock >= 1.6:
                self.surface()
            return
        if self.clock < 1.0:                # climbing down
            return
        for p in self.crew:
            p.inv = max(0.0, p.inv - dt)
            p.flash = max(0.0, p.flash - dt)
            self.cool[p.i] -= dt
            if p.cpu:
                self.follow(p, dt)
            else:
                self.control(p, (inputs[p.i] or {}) if p.i < len(inputs) else {}, dt)
        cam = self.camera()
        if len(self.humans()) > 1:          # nobody gets left off the screen
            for p in self.humans():
                self.pos[p.i][0] = max(cam + 24, min(cam + 616, self.pos[p.i][0]))
        self.puzzle(dt)
        self.traps(dt)
        self.fight(dt)
        if self.phase == "out":
            self.collapse(dt)
            if self.pos[self.carrier.i][0] < 90:
                self.phase, self.clock = "up", 0.0
                self.say("YOU MADE IT!", 3)
                self.g.sfx("success", 1)

    def control(self, p, inp, dt):
        mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
        n = math.hypot(mx, my)
        if n > 1:
            mx, my = mx / n, my / n
        fx, fy = inp.get("fx", 0), inp.get("fy", 0)
        speed = SPEED * (0.9 if fx or fy else 1.0) * (0.87 if self.carrier is p else 1.0)
        self.move(p, mx * speed * dt, my * speed * dt)
        if n > 0.1:
            self.step[p.i] += dt * 9
        if fx or fy:
            m = math.hypot(fx, fy)
            self.face[p.i] = (fx / m, fy / m)
            self.fire(p)
        elif n > 0.5:
            self.face[p.i] = (mx / n, my / n)
        if inp.get("actp") and self.phase == "in" and math.dist(self.pos[p.i], RELIC) < 52:
            self.take(p)

    def follow(self, p, dt):
        leader = self.humans()[0]
        x, y = self.pos[leader.i]
        if not self.leader_trail or math.dist(self.leader_trail[-1], (x, y)) > 14:
            self.leader_trail.append((x, y))
        if len(self.leader_trail) > 4:
            tx, ty = self.leader_trail.pop(0) if len(self.leader_trail) > 5 else self.leader_trail[0]
            sx, sy = self.pos[p.i]
            if math.dist((sx, sy), (x, y)) > 46:
                d = math.hypot(tx - sx, ty - sy) or 1.0
                go = min(d, SPEED * 1.1 * dt)
                self.pos[p.i] = [sx + (tx - sx) / d * go, sy + (ty - sy) / d * go]
                self.face[p.i] = ((tx - sx) / d, (ty - sy) / d)
                self.step[p.i] += dt * 9
        if self.mummies:
            sx, sy = self.pos[p.i]
            m = min(self.mummies, key=lambda m: math.hypot(m[0] - sx, m[1] - sy))
            d = math.hypot(m[0] - sx, m[1] - sy)
            if 0 < d < 240:
                self.face[p.i] = ((m[0] - sx) / d, (m[1] - sy) / d)
                self.fire(p)

    def fire(self, p):
        if self.cool[p.i] > 0:
            return
        self.cool[p.i] = 0.17
        x, y = self.pos[p.i]
        u, v = self.face[p.i]
        self.shots.append([x + u * 12, y + v * 12, u * 430, v * 430, 0.7])
        self.g.sfx("shoot", 0.4)

    # ---- the puzzle door ----------------------------------------------------------------------------------
    def showing(self):
        """Which symbol the door is lighting right now, or None."""
        if self.door or self.entered:
            return None
        t = self.show % (len(self.sequence) * 0.7 + 1.6)
        i = int(t / 0.7)
        return self.sequence[i] if i < len(self.sequence) and t % 0.7 < 0.55 else None

    def puzzle(self, dt):
        if self.door:
            return
        if any(1870 < self.pos[p.i][0] for p in self.humans()):
            self.show += dt
        for p in self.humans():
            x, y = self.pos[p.i]
            tile = next((k for k, (u, v) in enumerate(TILES) if abs(x - u) < TILE and abs(y - v) < TILE), None)
            if tile is not None and tile != self.on[p.i]:
                if tile == self.sequence[self.entered]:
                    self.entered += 1
                    self.g.sfx("beep", 1)
                    if self.entered == len(self.sequence):
                        self.door = True
                        self.say("THE DOOR GRINDS OPEN")
                        self.g.sfx("hatch", 1)
                        self.shake = 0.5
                else:
                    self.entered, self.show = 0, 0.0
                    self.say("WRONG TILE! WATCH THE DOOR AGAIN", 2)
                    self.hurt(p, 8)
                    self.g.sfx("death", 0.4)
            self.on[p.i] = tile
            if self.door:
                return

    # ---- traps --------------------------------------------------------------------------------------------
    def traps(self, dt):
        for k, left in enumerate(BANDS):
            if self.spikes_up(k):
                for p in self.humans():
                    x, y = self.pos[p.i]
                    if left < x < left + BAND and self.hurt(p, 12):
                        self.knock(p, 34 if self.phase == "out" else -34, 0)
        period = 1.25 if self.phase == "out" else 1.75
        for k, x in enumerate(DARTS):
            beat = int((self.time + k * 0.37) / period)
            if beat != self.volley.get(k, beat):
                down = k % 2 == 0
                self.darts.append([x, TOP - 14.0 if down else BOTTOM + 14.0, 290.0 if down else -290.0])
                if abs(x - self.camera() - 320) < 340:
                    self.g.sfx("beep", 0.2)
            self.volley[k] = beat
        for d in list(self.darts):
            d[1] += d[2] * dt
            hit = next((p for p in self.humans() if abs(self.pos[p.i][0] - d[0]) < 12
                        and abs(self.pos[p.i][1] - d[1]) < 15), None)
            if hit:
                self.hurt(hit, 10)
            if hit or not TOP - 20 <= d[1] <= BOTTOM + 20:
                self.darts.remove(d)
        self.roll(dt)

    def roll(self, dt):
        # wait until the last trooper is inside, so it never lands on anyone
        if "in" not in self.rolled and self.phase == "in" and 1410 < min(
                self.pos[p.i][0] for p in self.humans()) < 1700:
            self.rolled.add("in")
            self.boulder = [CORRIDOR[0] + BOULDER, 132.0, 0.0]
            self.say("BOULDER! RUN!", 2)
            self.g.sfx("alarm", 1)
        if "out" not in self.rolled and self.phase == "out" and self.pos[self.carrier.i][0] < 1790:
            self.rolled.add("out")
            self.boulder = [CORRIDOR[1] + 10.0, -128.0, 0.0]
            self.say("ANOTHER BOULDER! RUN!", 2)
            self.g.sfx("alarm", 1)
        if not self.boulder:
            return
        b = self.boulder
        b[0] += b[1] * dt
        b[2] += b[1] * dt / BOULDER
        self.shake = max(self.shake, 0.05)
        way = 1 if b[1] > 0 else -1
        for p in self.crew:
            x, y = self.pos[p.i]
            if CORRIDOR[0] - 20 < x < CORRIDOR[1] + 20 and abs(x - b[0]) < BOULDER + 8:
                if p.cpu or self.hurt(p, 20):
                    pass
                self.pos[p.i][0] = b[0] + way * (BOULDER + 12)
        end = CORRIDOR[1] - 62 if way > 0 else CORRIDOR[0] + 62     # it breaks up before the doorway
        if (b[0] - end) * way >= 0:
            self.dust += [[b[0] + self.rng.uniform(-40, 40), self.rng.uniform(*TIGHT), 0.0] for _ in range(20)]
            self.boulder = None
            self.shake = 0.5
            self.g.sfx("boom", 0.8)

    # ---- the relic and the way out ------------------------------------------------------------------------
    def take(self, p):
        self.carrier, self.phase = p, "out"
        self.wall = W + 90.0
        self.boulder = None
        self.say("THE TOMB IS COLLAPSING! GET BACK TO THE STAIRS!", 3.5)
        self.g.sfx("alarm", 1)
        self.g.sfx("boom", 1)
        self.shake = 1.0
        for x, y in COFFINS:
            self.wake(x, y)

    def wake(self, x, y):
        self.mummies.append([float(x), float(y), 3, self.rng.uniform(0, 6)])
        self.dust += [[x + self.rng.uniform(-18, 18), y + self.rng.uniform(-18, 18), 0.0] for _ in range(6)]

    def collapse(self, dt):
        self.wall -= 60.0 * dt
        self.shake = max(self.shake, 0.06)
        carrier = self.pos[self.carrier.i]
        self.fall -= dt
        if self.fall <= 0:
            self.fall = 0.42
            x = max(90, carrier[0] - self.rng.uniform(-60, 250))
            y = self.rng.uniform(*self.bounds(x))
            self.rubble.append([x, y, 1.0])
        for r in list(self.rubble):
            r[2] -= dt
            if r[2] <= 0:
                for p in self.humans():
                    if math.dist(self.pos[p.i], r[:2]) < 28:
                        self.hurt(p, 11)
                self.dust += [[r[0] + self.rng.uniform(-20, 20), r[1] + self.rng.uniform(-12, 12), 0.0]
                              for _ in range(5)]
                self.rubble.remove(r)
                self.g.sfx("boom", 0.25)
        # more of them claw out of the walls on the way home
        self.raise_ -= dt
        if self.raise_ <= 0 and carrier[0] > 300:
            self.raise_ = 2.6
            x = carrier[0] - self.rng.uniform(200, 260)
            self.wake(max(60, x), self.rng.choice(self.bounds(x)))
        for p in self.crew:
            if self.pos[p.i][0] > self.wall - 14:
                self.pos[p.i][0] = self.wall - (40 if self.hurt(p, 14) or p.cpu else 14)

    def fight(self, dt):
        for m in self.mummies:
            m[3] += dt
            p = min(self.humans(), key=lambda p: math.dist(self.pos[p.i], m[:2]))
            x, y = self.pos[p.i]
            d = math.hypot(x - m[0], y - m[1])
            if d > 4:
                m[0] += (x - m[0]) / d * 68 * dt
                m[1] += (y - m[1]) / d * 68 * dt
            if d < 20 and self.hurt(p, 9):
                self.knock(p, (x - m[0]) / max(d, 1) * 22, (y - m[1]) / max(d, 1) * 22)
        for s in list(self.shots):
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
            m = next((m for m in self.mummies if math.hypot(m[0] - s[0], m[1] - s[1]) < 16), None)
            if m:
                m[2] -= 1
                if m[2] <= 0:
                    self.mummies.remove(m)
                    self.dust += [[m[0] + self.rng.uniform(-10, 10), m[1] + self.rng.uniform(-10, 10), 0.0]
                                  for _ in range(5)]
                    self.g.sfx("death", 0.25)
            if m or s[4] <= 0 or not 40 < s[1] < 340:
                self.shots.remove(s)
        self.mummies = [m for m in self.mummies if m[0] < self.wall]
        self.dust = [[x, y - 14 * dt, age + dt] for x, y, age in self.dust if age < 0.8]

    def surface(self):
        g = self.g
        g.dive = None
        for p in self.crew:
            p.inv = max(p.inv, 1.8)
            p.release_action = True
            p.charge = None
            p.hp = max(p.hp, p.mhp * 0.5)       # catch your breath before the surface fight
        self.temple.finish()
