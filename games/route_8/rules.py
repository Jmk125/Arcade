"""Route 8: the street and everything that happens on it.  No drawing in here, so it can be tested.

World units: u is across the street (0 = the centre line), v is distance down the route, z is height."""
import random
import hazards

ROAD, KERB = 62, 86                  # edge of the tarmac, edge of the pavement
HOUSE_IN, HOUSE_OUT = 118, 168       # the two sides of a house (mirrored for the left side of the street)
HOUSE_LEN, HOUSE_TALL = 56, 40
SPACING = 132
HOUSES_PER_SIDE = 18
BAG = 12
GRAVITY = 260.0


class House:
    def __init__(self, side, v, subscriber, style):
        self.side, self.v, self.subscriber, self.style = side, v, subscriber, style
        self.result = None           # "porch", "door", "mailbox", "cancelled", "missed"
        self.broken = set()          # which windows are smashed

    @property
    def mailbox(self):
        return self.side * 92, self.v - 16

    def windows(self):
        """(low u, high u, low z, high z) of the two windows on the wall that faces down the street."""
        for a, b in ((HOUSE_IN + 3, HOUSE_IN + 15), (HOUSE_OUT - 15, HOUSE_OUT - 3)):
            yield (min(a * self.side, b * self.side), max(a * self.side, b * self.side), 9, 27)


class Rider:
    def __init__(self, number, u):
        self.number, self.u = number, u
        self.lead = 60.0             # how far ahead of the camera
        self.z = self.air = 0.0
        self.papers = 10
        self.down = 0.0              # seconds left lying on the road
        self.safe = 2.0              # seconds left of not being able to crash
        self.cool = 0.0
        self.bell = 0.0
        self.score = 0
        self.delivered = 0
        self.lean = 0
        self.paint = self.combo = 0
        self.boost = self.combo_time = self.draft = 0.
        self.launch = self.trick = False
        self.duration,self.height = .5,22
        self.effect = None
        self.effect_time = self.drift = 0.0


class Paper:
    def __init__(self, owner, u, v, z, vu, vv):
        self.owner, self.u, self.v, self.z = owner, u, v, z
        self.vu, self.vv, self.vz = vu, vv, 62.0
        self.live = True             # still able to hit things
        self.age = self.rest = 0.0


class Thing:
    """An obstacle or a pick-up."""
    SIZE = {"can": (8, 8), "cone": (6, 6), "pothole": (11, 9), "dog": (8, 8), "car": (17, 30),
            "parked": (16, 28), "bundle": (10, 10), "hydrant": (5, 5),
            "truck": (18, 48), "coin": (13, 14)}
    SIZE.update(hazards.SIZE)
    SIZE.update(police=(17,30),runner=(17,30),gold=(13,14))
    LOW = hazards.LOW + ("can", "cone", "pothole", "dog", "hydrant")         # these can be hopped

    def __init__(self, kind, u, v, colour=0):
        self.kind, self.u, self.v, self.colour = kind, u, v, colour
        self.vu = self.vv = 0.0
        self.gone = False
        self.used = set()
        self.scared = False
        self.origin, self.side = u, -1 if u<0 else 1
        self.age = self.phase = 0.0
        self.trigger = None
        self.unloaded = False


class Route:
    half = KERB - 6                  # how far from the middle a rider can get

    def __init__(self, players=1, seed=None, town=1):
        self.town = town
        self.wallet = self.paint = self.gold = 0
        self.mods = set()
        self.last_stage = -1
        self.parts = 0
        self.practice = False
        self.banked = 0              # bonuses earned on earlier legs of the trip
        self.rng = random.Random(seed)
        self.players = players
        self.riders = [Rider(0, 0)] if players == 1 else [Rider(0, -30), Rider(1, 30)]
        self.cam = 0.0
        self.speed = 62.0
        self.t = 0.0
        self.spares = 3 if players == 1 else 5
        self.houses, self.things, self.papers = [], [], []
        self.events = []             # sounds and pop-up messages for the screen: (name, u, v, text)
        self.over = None             # "finished" or "wrecked"
        self.bonus = 0
        self._build()

    def _build(self):
        rng = self.rng
        share = 0.4 if self.players == 1 else 0.55
        for side in (-1, 1):
            offset = 0 if side < 0 else SPACING // 2
            for i in range(HOUSES_PER_SIDE):
                self.houses.append(House(side, 330 + i * SPACING + offset, rng.random() < share, rng.randrange(5)))
        self.houses.sort(key=lambda h: h.v)
        self.length = 330 + HOUSES_PER_SIDE * SPACING + 200
        v = 420.0
        while v < self.length - 250:
            kind = rng.choice(("can", "cone", "pothole", "parked", "car", "dog", "can", "pothole", "hydrant"))
            if kind == "parked":
                u = rng.choice((-1, 1)) * (ROAD - 18)
            elif kind == "car":
                u = rng.choice((-26, 26))
            elif kind == "dog":
                u = rng.choice((-1, 1)) * 100
            elif kind in ("can", "hydrant"):
                u = rng.choice((-1, 1)) * rng.uniform(52, 76)
            else:
                u = rng.uniform(-48, 48)
            self.things.append(Thing(kind, u, v, rng.randrange(4)))
            v += (rng.uniform(85, 150) if self.players == 2 else rng.uniform(100, 175)) * max(0.6, 1.0 - 0.1 * (self.town - 1))
        hazards.populate(self, Thing)
        for v in range(560, int(self.length) - 300, 390):
            self.things.append(Thing("bundle", rng.uniform(-40, 40), float(v)))

        if rng.random()<.18:
            self.things.append(Thing("gold",rng.choice((-44,44)),rng.randrange(800,2400)))

    @property
    def capacity(self):
        return 16 if 2 in self.mods else BAG

    # ---- what a rider does -------------------------------------------------------------------------
    def emit(self, name, u=0.0, v=0.0, text=""):
        self.events.append((name, u, v, text))

    def throw(self, r, side):
        if r.down > 0 or r.cool > 0 or self.over:
            return
        if r.papers <= 0:
            r.cool = 0.3
            self.emit("empty", r.u, self.cam + r.lead, "OUT OF PAPERS")
            return
        r.papers -= 1
        r.cool = 0.22
        self.papers.append(Paper(r.number, r.u + side * 8, self.cam + r.lead + 4, 18 + r.z, side * 150.0, self.speed + 30))
        self.emit("throw")

    def hop(self, r):
        if r.down <= 0 and r.air <= 0 and not self.over:
            r.air = r.duration = .68 if 1 in self.mods else .5
            r.height = 30 if 1 in self.mods else 22
            self.emit("hop")

    def ring(self, r):
        if r.down <= 0 and r.bell <= 0 and not self.over:
            r.bell = 0.8
            self.emit("bell")
            for th in self.things:
                if th.kind in ("dog","crab") and abs(th.u - r.u) < 90 and abs(th.v - self.cam - r.lead) < 90:
                    th.scared = True

    def crash(self, r):
        r.effect_time = 0
        r.down, r.safe = 1.3, 3.3
        r.air = r.z = 0.0
        r.launch = r.trick = False
        r.boost = r.draft = r.combo_time = r.combo = 0
        self.spares -= 1
        self.emit("crash", r.u, self.cam + r.lead, "CRASH!")
        if self.spares < 0:
            self.spares = 0
            self.over = "wrecked"

    # ---- time passing ------------------------------------------------------------------------------
    def step(self, dt, steer):
        """steer: one (left/right, faster/slower) pair of -1..1 for each rider."""
        if self.over:
            return
        self.t += dt
        up = [s[1] for r, s in zip(self.riders, steer) if r.down <= 0]
        target = 66 + 34 * (sum(up) / len(up) if up else -0.5)
        self.speed += (target - self.speed) * min(1.0, dt * (7 if 0 in self.mods and target<self.speed else 3))
        self.cam += self.speed * dt
        for r, (x, y) in zip(self.riders, steer):
            self._ride(r, dt, x, y)
        self._bump()
        self._move_things(dt)
        self._move_papers(dt)
        for h in self.houses:
            if h.subscriber and h.result is None and h.v + HOUSE_LEN < self.cam - 10:
                h.result = "missed"
                self.emit("miss", h.side * 90, self.cam + 30, "MISSED!")
        if not self.over and self.cam >= self.length:
            self.over = "finished"
            subs = [h for h in self.houses if h.subscriber]
            if subs and all(h.result in ("porch", "door", "mailbox") for h in subs):
                self.bonus = 2000
            self.emit("cheer")

    def _bump(self):
        """Two riders cannot be in the same spot."""
        if len(self.riders) == 2:
            a, b = self.riders
            if abs(a.u - b.u) < 16 and abs(a.lead - b.lead) < 20 and a.down <= 0 and b.down <= 0:
                push = (16 - abs(a.u - b.u)) / 2 * (1 if a.u >= b.u else -1)
                a.u, b.u = a.u + push, b.u - push

    def carry_on(self, before):
        """Take the score and spare bikes over from the last leg of the trip."""
        self.wallet,self.gold,self.paint = before.wallet,before.gold,before.paint
        self.mods = before.mods.copy()
        self.parts,self.last_stage = before.parts,before.last_stage
        self.spares = before.spares
        for mine, theirs in zip(self.riders, before.riders):
            mine.score = theirs.score
            mine.paint = self.paint
            if 2 in self.mods:mine.papers = 16
        self.banked = before.score - sum(r.score for r in before.riders)

    def _ride(self, r, dt, x, y):
        r.cool = max(0.0, r.cool - dt)
        r.safe = max(0.0, r.safe - dt)
        r.bell = max(0.0, r.bell - dt)
        if r.down > 0:
            r.down = max(0.0, r.down - dt)
            r.lead += (60 - r.lead) * min(1.0, dt * 2)
            r.u += (max(-40, min(40, r.u)) - r.u) * min(1.0, dt * 3)
            return
        x = hazards.steer(r,x,dt)
        r.lean = (x > 0.3) - (x < -0.3)
        r.u = max(-self.half, min(self.half, r.u + x * 105 * dt))
        r.lead = max(25.0, min(170.0, r.lead + y * 70 * dt))
        if r.air > 0:
            r.air = max(0.0, r.air - dt)
            r.z = r.height * (1 - (2*r.air/r.duration - 1)**2) if r.air else 0.0

    def _move_things(self, dt):
        for th in self.things:
            if th.gone or not self.cam - 80 < th.v < self.cam + 430:
                continue
            if th.kind in hazards.SIZE:
                hazards.advance(self,th,dt,Thing)
            elif th.kind == "car":
                th.v -= 38 * dt
            elif th.kind == "dog":
                if th.scared:
                    th.u += (1 if th.u >= 0 else -1) * 120 * dt
                else:
                    near = min(self.riders, key=lambda r: abs(self.cam + r.lead - th.v))
                    gap = th.v - self.cam - near.lead
                    if 0 < gap < 130:
                        th.u += max(-1.0, min(1.0, (near.u - th.u) / 10)) * 52 * dt
                        th.v -= 18 * dt
            w, l = Thing.SIZE[th.kind]
            for r in self.riders:
                if th.gone or r.down > 0 or abs(r.u - th.u) > w or abs(self.cam + r.lead - th.v) > l:
                    continue
                if th.kind == "gold":
                    from road_events import golden
                    th.gone = True
                    golden(self,r)
                elif th.kind == "bundle":
                    th.gone = True
                    r.papers = min(self.capacity, r.papers + 8)
                    self.emit("bundle", th.u, th.v, "+PAPERS")
                elif r.safe <= 0 and not (th.kind in Thing.LOW and r.z > 7):
                    if th.kind in hazards.SIZE:
                        hazards.contact(self,r,th)
                        continue
                    if th.kind == "dog":
                        th.scared = True
                    self.crash(r)

    def _move_papers(self, dt):
        keep = []
        for p in self.papers:
            p.age += dt
            if p.z <= 0 and p.vz <= 0:                     # lying where it landed
                p.rest += dt
                if p.v > self.cam - 40:
                    keep.append(p)
                continue
            old_v = p.v
            p.u += p.vu * dt
            p.v += p.vv * dt
            p.vz -= GRAVITY * dt
            p.z += p.vz * dt
            if p.live and self._paper_hits(p, old_v):
                if p.live is None:                         # caught
                    continue
            if p.z <= 0:
                p.z, p.vz = 0.0, -1.0
                if p.live:
                    self._landed(p)
                p.live = False
            keep.append(p)
        self.papers = keep

    def _paper_hits(self, p, old_v):
        for r in self.riders:
            if r.number != p.owner and r.down <= 0 and abs(p.u - r.u) < 12 and abs(p.v - self.cam - r.lead) < 22 and p.z < 36:
                if r.papers < self.capacity:
                    r.papers += 1
                    p.live = None
                    self.emit("catch", r.u, p.v, "CAUGHT!")
                    return True
        for th in self.things:
            if not th.gone and th.kind in hazards.BREAKABLE + ("dog", "can", "cone") and abs(p.u - th.u) < 10 and abs(p.v - th.v) < 12 and p.z < 18:
                if th.kind == "dog":
                    th.scared = True
                else:
                    th.gone = True
                self._score(p.owner, 20, "thud", th.u, th.v)
                p.live, p.vu, p.vv = False, 0.0, 0.0
                return True
        for h in self.houses:
            if abs(h.v - p.v) > 130:
                continue
            mu, mv = h.mailbox
            if abs(p.u - mu) < 8 and abs(p.v - mv) < 11 and 6 < p.z < 30:
                p.live, p.vu, p.vv, p.z = False, 0.0, 0.0, 0.0
                if h.subscriber and h.result is None:
                    self._deliver(p.owner, h, "mailbox", 250, "MAILBOX! +250")
                else:
                    self._score(p.owner, 25, "thud", mu, mv)
                return True
            inside = HOUSE_IN <= p.u * h.side <= HOUSE_OUT and p.z < HOUSE_TALL
            front = inside and old_v < h.v <= p.v
            flank = inside and h.v < p.v < h.v + HOUSE_LEN
            if not (front or flank):
                continue
            glass = None
            if front:
                for i, (a, b, lo, hi) in enumerate(h.windows()):
                    if a <= p.u <= b and lo <= p.z <= hi:
                        glass = i
            elif 9 <= p.z <= 27 and 10 < p.v - h.v < HOUSE_LEN - 10:
                glass = 2
            p.live, p.vu, p.vv = False, 0.0, 0.0
            p.v = h.v - 2 if front else p.v
            if glass is not None:
                h.broken.add(glass)
                if h.subscriber:
                    if h.result != "cancelled":
                        h.result = "cancelled"
                        self.emit("smash", p.u, p.v, "CANCELLED!")
                    else:
                        self.emit("smash", p.u, p.v)
                else:
                    self._score(p.owner, 75, "smash", p.u, p.v)
            elif front and h.subscriber and h.result is None:
                self._deliver(p.owner, h, "door", 100, "DELIVERED +100")
            else:
                self.emit("thud")
            return True
        return False

    def _landed(self, p):
        for h in self.houses:
            if (h.subscriber and h.result is None and 82 <= p.u * h.side <= 175 and h.v - 44 <= p.v <= h.v + 10):
                self._deliver(p.owner, h, "porch", 100, "DELIVERED +100")
                return

    def _deliver(self, owner, house, how, points, text):
        house.result = how
        r = self.riders[owner]
        r.delivered += 1
        r.score += points
        self.emit("deliver", house.side * 100, house.v - 10, text)

    def _score(self, owner, points, sound, u, v):
        self.riders[owner].score += points
        self.emit(sound, u, v, "+%d" % points)

    # ---- totals ------------------------------------------------------------------------------------
    @property
    def score(self):
        return sum(r.score for r in self.riders) + self.bonus + self.banked

    def tally(self):
        subs = [h for h in self.houses if h.subscriber]
        done = sum(h.result in ("porch", "door", "mailbox") for h in subs)
        return done, len(subs)
