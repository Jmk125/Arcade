"""Redline GP: the track, the cars and the race. Nothing here draws, so it can be tested on its own.

Distances are in metres. A car's `x` is how far it is right of the middle of the road, and `dist` is how far
it has driven from the start line (negative on the grid).
"""
import math
import random

from tracks import TRACKS

SEG = 5.0              # length of one slice of road
HALF = 7.0             # half the width of the tarmac
VERGE = 14.0           # as far out as a car can get
TOP = 90.0             # flat out, about 324 km/h
LAPS = 3
CAR_W, CAR_L = 2.0, 4.6

# name, short code, body colour, stripe colour, top speed, how well they take bends (0-1)
RIVALS = [
    ("V. KANE", "KAN", (28, 28, 34), (230, 40, 50), 86.0, 0.95),
    ("R. SATO", "SAT", (235, 235, 240), (220, 40, 40), 84.8, 0.90),
    ("M. DUARTE", "DUA", (250, 140, 30), (40, 40, 50), 84.5, 0.82),
    ("E. LINDQVIST", "LIN", (40, 110, 220), (250, 250, 250), 84.0, 0.88),
    ("J. OKAFOR", "OKA", (40, 160, 80), (250, 220, 60), 83.0, 0.80),
    ("P. MORETTI", "MOR", (200, 30, 40), (250, 250, 250), 82.5, 0.76),
    ("H. VOSS", "VOS", (150, 155, 170), (30, 200, 190), 81.5, 0.84),
    ("C. ARNAUD", "ARN", (120, 60, 180), (250, 200, 60), 80.5, 0.72),
    ("T. BRANDT", "BRA", (250, 215, 40), (30, 30, 40), 79.5, 0.74),
    ("L. PEREIRA", "PER", (20, 170, 190), (250, 120, 160), 78.5, 0.70),
    ("D. HOLLIS", "HOL", (240, 110, 170), (250, 250, 250), 77.5, 0.66),
]
PLAYER_LOOKS = (((225, 40, 45), (255, 215, 60)), ((150, 230, 40), (30, 34, 50)))
PATIENCE = 30.0          # how long the other driver has once the first of you takes the flag
# your car: top speed, pull, braking, how fast it changes lane, and how hard bends throw it (less is better)
STOCK = {"top": TOP, "accel": 30.0, "brakes": 55.0, "turn": 15.0, "drift": 1.0}


class Track:
    def __init__(self, key="harbour"):
        self.key = key
        self.name, sections = TRACKS[key]
        self.curve, self.y = [], []
        height = 0.0
        for count, bend, climb in sections:
            ease = max(1, min(12, count // 3))
            for i in range(count):
                edge = min(1.0, (i + 1) / ease, (count - i) / ease)     # bends tighten and open gently
                self.curve.append(bend * edge)
                t = (i + 1) / count
                self.y.append(height + climb * (1 - math.cos(math.pi * t)) / 2)
            height += climb
        self.n = len(self.curve)
        for i in range(self.n):                                          # join the end back to the start
            self.y[i] -= height * (i + 1) / self.n
        self.length = self.n * SEG

    def bend(self, dist):
        return self.curve[int(dist // SEG) % self.n]

    def height(self, dist):
        i = int(dist // SEG)
        f = dist / SEG - i
        a, b = self.y[(i - 1) % self.n], self.y[i % self.n]
        return a + (b - a) * f


class Car:
    def __init__(self, name, code, body, stripe, x, dist, top=TOP, skill=1.0, player=False):
        self.name, self.code, self.body, self.stripe = name, code, body, stripe
        self.x, self.dist, self.top, self.skill, self.player = x, dist, top, skill, player
        self.v, self.steer, self.lane = 0.0, 0.0, x
        self.lap_start, self.laps_done, self.best_lap, self.last_lap = 0.0, 0, None, None
        self.finished = None
        self.draft = self.rough = False
        self.bumped = 0.0
        self.scuffed = self.failure = False
        self.laps, self.styles, self.broken = LAPS, (), False
        self.accel, self.brakes, self.turn, self.drift = (STOCK[k] for k in ("accel", "brakes", "turn", "drift"))

    @property
    def lap(self):
        return min(self.laps, self.laps_done + 1)

    @property
    def gear(self):
        return 1 + min(6, int(self.v / TOP * 7))

    @property
    def revs(self):
        """0 to 1 within the current gear, for the dial and the engine note."""
        band = self.v / TOP * 7
        low = 0.15 if self.gear == 1 else 0.45
        return min(1.0, low + (band - (self.gear - 1)) * (1 - low))


class Race:
    def __init__(self, seed=None, track=None, players=1, rivals=None, laps=LAPS, car=None, grid="mid",
                 rain=None, sabotage=None):
        """`rivals` are tuples as in RIVALS, optionally with a tuple of driving styles on the end.
        `grid` puts you "front", "mid" or "back"; `rain` is how many laps are dry before it starts;
        `sabotage` is how far you get before your engine lets go."""
        self.laps, self.rain, self.sabotage, self.boom_at = laps, rain, sabotage, None
        self.lap_offset = 0
        self.rng = random.Random(seed)
        self.track = track or Track()
        self.cars = []
        car_stats = car
        slot = 0
        if rivals is None:
            rivals = RIVALS[:len(RIVALS) - (players - 1)]      # still twelve cars with two of you
        line = list(rivals)
        at = {"front": 0, "mid": min(8, len(line)), "back": len(line)}[grid]
        for p in range(players):
            line.insert(at + p, p)                             # ninth (and tenth) of twelve in a full field
        grid = line
        self.players = [None] * players
        for entry in grid:
            x, dist = (-3.2 if slot % 2 == 0 else 3.2), -12.0 - slot * 7.0
            if isinstance(entry, int):
                name = "YOU" if players == 1 else "PLAYER %d" % (entry + 1)
                code = "P%d" % (entry + 1)
                car = Car(name, code, *PLAYER_LOOKS[entry], x, dist, player=True)
                for key, value in (STOCK if car_stats is None else car_stats).items():
                    setattr(car, key, value)
                car.laps = laps
                self.players[entry] = car
                self.cars.append(car)
            else:
                name, code, body, stripe, top, skill = entry[:6]
                rival = Car(name, code, body, stripe, x, dist, top, skill)
                rival.laps, rival.styles = laps, entry[6] if len(entry) > 6 else ()
                self.cars.append(rival)
            slot += 1
        self.player = self.players[0]
        self.boss = next((c for c in self.cars if not c.player), self.player)
        self.lights = 4.5                         # seconds until the start
        self.time = 0.0
        self.events = []
        self.over = False
        self.done_for = 0.0

    @property
    def wet(self):
        return self.rain is not None and max(c.laps_done for c in self.players) >= self.rain

    # ---- places ---------------------------------------------------------------------------------------
    def order(self):
        return sorted(self.cars, key=lambda c: (0, c.finished) if c.finished is not None else (1, -c.dist))

    def place(self, car):
        return self.order().index(car) + 1

    # ---- one tick -------------------------------------------------------------------------------------
    def step(self, dt, steer=0.0, gas=False, brake=False, second=(0.0, False, False)):
        """Move on by `dt`. The second player's controls are `second` = (steer, gas, brake)."""
        inputs = ((steer, gas, brake), second)
        if self.lights > 0:
            before = math.ceil(self.lights)
            self.lights -= dt
            if math.ceil(self.lights) != before:
                self.events.append(("go" if self.lights <= 0 else "light", None))
            return
        self.time += dt
        if self.sabotage is not None and self.boom_at is None:
            if max(c.dist for c in self.players) >= self.sabotage:
                self.boom_at = self.time
                for c in self.players:
                    c.broken = True
                self.events.append(("boom", None))
        wet = self.wet
        if wet and not getattr(self, "was_wet", False):
            self.events.append(("rain", None))
        self.was_wet = wet
        for car in self.cars:
            was = car.dist
            if car.player and car.finished is None:
                self._drive(car, dt, *inputs[self.players.index(car)])
            else:
                self._think(car, dt)
            car.dist += car.v * dt
            self._count_laps(car, was, dt)
        self._contact()
        flags = [c.finished for c in self.players if c.finished is not None]
        if len(flags) == len(self.players):
            self.done_for += dt
            self.over = self.done_for > 2.5
        elif flags and self.time - min(flags) > PATIENCE:
            self.over = True
        rivals = [c.finished for c in self.cars if not c.player]
        if rivals and None not in rivals and self.time - max(rivals) > PATIENCE:
            self.over = True
        if self.boom_at is not None and self.time - self.boom_at > 5.0:
            self.over = True

    def _draft(self, car):
        return any(0 < o.dist - car.dist < 22 and abs(o.x - car.x) < 1.6 for o in self.cars if o is not car)

    def _drive(self, car, dt, steer, gas, brake):
        bend = self.track.bend(car.dist)
        accel, brakes, turn, drift = car.accel, car.brakes, car.turn, car.drift
        if self.wet:
            accel, brakes, turn, drift = accel * 0.9, brakes * 0.78, turn * 0.85, drift * 1.15
        if car.broken:                                        # no drive, and the steering has a mind of its own
            gas = brake = False
            steer = steer * 0.3 + math.sin(self.time * 7) * 0.45
            car.v -= 14 * dt
        car.steer = steer
        car.bumped = max(0.0, car.bumped - dt)
        car.draft = car.v > 40 and self._draft(car)
        top = car.top + (6.0 if car.draft else 0.0)
        if brake:
            car.v -= brakes * dt
        elif gas:
            if car.v < top:
                car.v += accel * max(0.08, 1 - (car.v / top) ** 2) * dt
            else:
                car.v -= 8 * dt
        else:
            car.v -= 12 * dt
        was_rough, car.rough = car.rough, abs(car.x) > HALF
        if car.rough:
            if car.v > 32:
                car.v -= 45 * dt
            if car.v > 10 and not was_rough:
                self.events.append(("rough", car))
        car.v = max(0.0, car.v)
        grip = min(1.0, car.v / 25)
        car.x += steer * turn * grip * dt
        car.x -= bend * 240 * drift * (car.v / TOP) ** 2 * dt       # bends throw you to the outside
        if abs(car.x) > VERGE:
            car.x = math.copysign(VERGE, car.x)
            car.v *= max(0.0, 1 - 1.5 * dt)

    def _think(self, car, dt):
        """A rival: hold a line, ease off for bends and go round whatever is in the way."""
        bend = abs(self.track.bend(car.dist + 40))
        target = car.top - max(0.0, bend - 0.02) * 330 * (1.15 - car.skill)
        if car.finished is not None:
            target = 45.0
        yours = [c.dist for c in self.players]                # keep the field close enough to race
        if car.dist - max(yours) > 120 and "clean" not in car.styles:
            target *= 0.95
        elif min(yours) - car.dist > 160:
            target *= 1.05
        if self.wet and "rain" not in car.styles:
            target *= 0.965
        blocker = None
        for o in self.cars:
            if o is not car and 0 < o.dist - car.dist < 30 and abs(o.x - car.x) < 2.4:
                if blocker is None or o.dist < blocker.dist:
                    blocker = o
        if blocker and blocker.v < target + 2:
            side = -1 if blocker.x > 0 else 1
            car.lane = max(-5.0, min(5.0, blocker.x + side * 3.4))
            if blocker.dist - car.dist < 9 and abs(blocker.x - car.x) < 2.0:
                target = min(target, blocker.v - 2)
        elif "clean" not in car.styles and self.rng.random() < dt * (1.4 if "weave" in car.styles else 0.25):
            car.lane = self.rng.uniform(-4.5, 4.5)
        for o in self.players:                               # rivals with dirty habits
            ahead, across = o.dist - car.dist, abs(o.x - car.x)
            line = max(-5.5, min(5.5, o.x))
            if "block" in car.styles and -28 < ahead < -6:
                car.lane = line
            if "ram" in car.styles and abs(ahead) < 4 and across < 5:
                car.lane = line
            if "hunt" in car.styles and 6 < ahead < 45 and across < 3 and car.finished is None:
                target += 4.0
        if car.code == "MOR" and "hunt" in car.styles and car.finished is None:
            for leader in self.players:
                if 14 < leader.dist - car.dist < 32 and not blocker:
                    car.lane = max(-5, min(5, leader.x))
        if car.code == "SAT" and "clean" in car.styles and not blocker and bend > .025:
            car.lane = math.copysign(3.5, self.track.bend(car.dist + 40))
        if car.failure:
            car.lane, target = 8.0, 23.0
        want = max(-1.0, min(1.0, car.lane - car.x))
        car.steer = want
        car.x += want * 6.0 * dt
        if car.v < target:
            kick = 1.7 if "launch" in car.styles and self.time < 8 else 1.0
            car.v = min(target, car.v + 27 * kick * car.skill * max(0.1, 1 - (car.v / car.top) ** 2) * dt + 2 * dt)
        else:
            car.v = max(target, car.v - 40 * dt)

    def _count_laps(self, car, was, dt):
        line = (car.laps_done + 1) * self.track.length
        if car.finished is not None or car.dist < line:
            return
        now = self.time - (car.dist - line) / max(car.v, 1.0)
        car.last_lap = now - car.lap_start
        car.lap_start = now
        car.laps_done += 1
        better = car.best_lap is None or car.last_lap < car.best_lap
        if better:
            car.best_lap = car.last_lap
        if car.laps_done >= self.laps:
            car.flag_speed = car.v
            car.finished = now
            if car.player:
                self.events.append(("flag", car))
        elif car.player:
            self.events.append(("final" if car.laps_done == self.laps - 1 else "lap", car))

    def _contact(self):
        """Running into the back of a car costs you speed. Touching side by side pushes you apart."""
        done = []
        for me in self.players:
            done.append(me)
            if me.finished is not None:
                continue
            for o in self.cars:
                if o in done and o.finished is None:           # that pair has been dealt with
                    continue
                ahead, side = o.dist - me.dist, me.x - o.x
                if abs(ahead) >= CAR_L or abs(side) >= CAR_W:
                    continue
                push = 1.0 if side >= 0 else -1.0
                if ahead > 1.5 and me.v > o.v:
                    me.v = o.v * 0.82
                    me.dist = o.dist - CAR_L
                elif ahead < -1.5 and o.v > me.v:
                    o.v = me.v * 0.9
                    o.dist = me.dist - CAR_L
                else:
                    me.x += push * (CAR_W - abs(side)) * 0.6
                    o.x -= push * (CAR_W - abs(side)) * 0.6
                    me.v *= 0.99
                if me.bumped <= 0:
                    me.scuffed = o.scuffed = True
                    me.bumped = 0.4
                    self.events.append(("bump", me))


def clock(seconds):
    if seconds is None:
        return "-:--.--"
    hundredths = int(round(seconds * 100))
    return "%d:%02d.%02d" % (hundredths // 6000, hundredths // 100 % 60, hundredths % 100)
