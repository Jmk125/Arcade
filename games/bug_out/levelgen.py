"""Level generator. Every level is built from the same small kit of PLATFORM STYLES, re-skinned per biome:

    FLOOR     solid ground slab            LEDGE   thin one-way platform (jump up through it, down+jump to drop)
    BRIDGE    one-way span that collapses behind you     CRUMBLE  stepping stone that drops then regrows
    LIFT      moving platform (a Lift entity)            PILLAR   solid cover block on the floor
    SPIKES    hazard strip on the floor    PIT     liquid-filled gap

Patterns below stamp those styles into a grid, always starting and ending on a floor row so the path is continuous
and every jump stays inside what the player can do (gaps <= 3 tiles, step-ups <= 2-3 rows). A stage is just a list of
patterns picked by weight, then populated with enemies/pickups, then closed with a one-screen boss arena."""
import random

from defs import *

FMIN, FMAX = 9, 17


class Lift:
    def __init__(self, x0, x1, row, w=3, speed=80, phase=0.0):
        self.x0, self.x1 = x0 * TILE, x1 * TILE        # px range the left edge travels between
        self.w = w * TILE
        self.y = self.py = row * TILE
        self.x = self.px = self.x0 + (self.x1 - self.x0) * phase
        self.speed = speed
        self.dir = 1
        self.wait = 0.0
        self.dx = 0.0

    def update(self, dt):
        self.px, self.py = self.x, self.y
        if self.wait > 0:
            self.wait -= dt
            self.dx = 0.0
            return
        self.x += self.dir * self.speed * dt
        if self.x >= self.x1:
            self.x, self.dir, self.wait = self.x1, -1, 0.7
        elif self.x <= self.x0:
            self.x, self.dir, self.wait = self.x0, 1, 0.7
        self.dx = self.x - self.px


class Level:
    def __init__(self, w, biome, stage, boss, h=LEVEL_H):
        self.w, self.h = w, h
        self.vertical = False
        self.liquid_row = h - 2
        self.tiles = [bytearray(w) for _ in range(h)]
        self.biome, self.stage, self.boss = biome, stage, boss
        self.lifts = []
        self.spawns = []          # (kind, x_px, y_px, extra)
        self.arena_x0 = w - ARENA_W
        self.start = (3 * TILE, 0)
        self.patterns = []

    def tile(self, x, y):
        if x < 0 or x >= self.w:
            return SOLID
        if y < 0:
            return AIR
        if y >= self.h:
            return AIR
        return self.tiles[y][x]

    def set(self, x, y, t):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.tiles[y][x] = t

    def floor_row(self, x):
        """Topmost standable row in column x (used for spawning / the start point)."""
        for r in range(self.h - 2):
            if self.tiles[r][x] in STANDS:
                return r
        return None


# ---- the platform style kit ---------------------------------------------------------------------
def style_floor(lv, x0, x1, top):
    for x in range(x0, min(x1, lv.w)):
        for y in range(top, lv.h):
            lv.tiles[y][x] = SOLID


def style_pit(lv, x0, x1):
    for x in range(x0, min(x1, lv.w)):
        for y in range(lv.liquid_row, lv.h):
            lv.tiles[y][x] = LIQUID


def style_ledge(lv, x0, x1, row, kind=ONEWAY):
    for x in range(x0, min(x1, lv.w)):
        if lv.tiles[row][x] == AIR:
            lv.tiles[row][x] = kind


def style_pillar(lv, x, w, top, floor):
    for xx in range(x, x + w):
        for y in range(top, floor):
            lv.set(xx, y, SOLID)


def style_spikes(lv, x0, x1, floor):
    for x in range(x0, x1):
        lv.set(x, floor - 1, SPIKE)


class Gen:
    def __init__(self, stage, biome, boss, seed, diff=1):
        self.rng = random.Random(seed)
        self.stage, self.biome, self.boss, self.diff = stage, biome, boss, diff
        n = min(360, 200 + 14 * stage)
        self.lv = Level(n + 60 + ARENA_W, biome, stage, boss)
        self.x = 0
        self.fr = 16
        self.n = n

    # ---- patterns (each starts and ends on floor row self.fr) ----
    def p_flat(self, hard=False):
        n = self.rng.randint(6, 12)
        style_floor(self.lv, self.x, self.x + n, self.fr)
        self.x += n

    def p_tiers(self):
        r, lv = self.rng, self.lv
        n = r.randint(14, 20)
        style_floor(lv, self.x, self.x + n, self.fr)
        x = self.x + r.randint(1, 3)
        while x < self.x + n - 5:
            w = r.randint(5, 8)
            row = self.fr - 3
            style_ledge(lv, x, x + w, row)
            if self.fr - 6 >= 2 and r.random() < 0.55:
                style_ledge(lv, x + 2, x + w + 1, self.fr - 6)
            x += w + r.randint(2, 4)
        self.x += n

    def p_pillars(self):
        r, lv = self.rng, self.lv
        n = r.randint(14, 20)
        style_floor(lv, self.x, self.x + n, self.fr)
        x = self.x + 3
        while x < self.x + n - 4:
            w, h = r.randint(2, 3), r.randint(1, 2)
            style_pillar(lv, x, w, self.fr - h, self.fr)
            x += w + r.randint(4, 6)
        self.x += n

    def p_spikes(self):
        r, lv = self.rng, self.lv
        n = r.randint(14, 20)
        style_floor(lv, self.x, self.x + n, self.fr)
        x = self.x + 4
        while x < self.x + n - 4:
            w = r.randint(2, 3)
            style_spikes(lv, x, x + w, self.fr)
            x += w + r.randint(4, 6)
        self.x += n

    def p_gaps(self):
        r, lv = self.rng, self.lv
        for _ in range(r.randint(1, 3)):
            style_floor(lv, self.x, self.x + r.randint(4, 6), self.fr)
            self.x += lv_run(lv, self.x, self.fr)
            w = r.randint(2, 3)
            style_pit(lv, self.x, self.x + w)
            self.x += w
        n = r.randint(4, 6)
        style_floor(lv, self.x, self.x + n, self.fr)
        self.x += n

    def p_bridge(self):
        r, lv = self.rng, self.lv
        style_floor(lv, self.x, self.x + 4, self.fr)
        self.x += 4
        w = r.randint(8, 14)
        style_pit(lv, self.x, self.x + w)
        style_ledge(lv, self.x, self.x + w, self.fr, BRIDGE)
        if self.fr - 4 >= 2 and r.random() < 0.6:
            style_ledge(lv, self.x + 2, self.x + w - 2, self.fr - 4)
        self.x += w
        style_floor(lv, self.x, self.x + 5, self.fr)
        self.x += 5

    def p_lifts(self):
        r, lv = self.rng, self.lv
        style_floor(lv, self.x, self.x + 4, self.fr)
        self.x += 4
        w = r.randint(9, 13)
        style_pit(lv, self.x, self.x + w)
        for i in range(2):
            lv.lifts.append(Lift(self.x, self.x + w - 3, self.fr, 3, 70 + 10 * min(6, self.stage // 3), i * 0.5))
        self.x += w
        style_floor(lv, self.x, self.x + 5, self.fr)
        self.x += 5

    def p_stones(self):
        r, lv = self.rng, self.lv
        style_floor(lv, self.x, self.x + 4, self.fr)
        self.x += 4
        w = r.randint(8, 13)
        style_pit(lv, self.x, self.x + w)
        x = self.x + 2
        while x + 2 <= self.x + w - 1:
            style_ledge(lv, x, x + 2, self.fr, CRUMBLE)
            x += 4
        self.x += w
        style_floor(lv, self.x, self.x + 5, self.fr)
        self.x += 5

    def p_plateau(self):
        r, lv = self.rng, self.lv
        up = r.choice((2, 3, 4)) if self.fr - 4 >= FMIN else 2
        rows = []
        cur = self.fr
        while cur - self.fr > -up:
            cur -= r.choice((1, 2))
            rows.append(max(FMIN, cur))
        for row in rows:
            n = r.randint(3, 4)
            style_floor(lv, self.x, self.x + n, row)
            self.x += n
        n = r.randint(8, 12)
        style_floor(lv, self.x, self.x + n, rows[-1])
        self.x += n
        self.fr = rows[-1]

    def p_descend(self):
        r, lv = self.rng, self.lv
        drop = r.randint(3, 7)
        self.fr = min(FMAX, self.fr + drop)
        n = r.randint(8, 12)
        style_floor(lv, self.x, self.x + n, self.fr)
        self.x += n

    def p_ascend(self):
        """A cliff climbed with staggered ledges (each 3 rows apart, overlapping so you can jump straight up)."""
        r, lv = self.rng, self.lv
        k = r.choice((2, 3)) if self.fr - 9 >= FMIN else 2
        k = 2 if self.fr - 3 * k < FMIN else k
        n0 = 8
        style_floor(lv, self.x, self.x + n0 + 6 * k, self.fr)
        for i in range(k):
            ox = self.x + 3 + i * 3
            style_ledge(lv, ox, ox + 4, self.fr - 3 * (i + 1))
        top = self.fr - 3 * k
        cliff = self.x + 3 + (k - 1) * 3 + 4
        style_floor(lv, cliff, cliff + 10, top)
        # clear the old floor under the cliff top so the cliff face is solid but the approach stays open
        self.x = cliff + 10
        self.fr = top

    def goto_row(self, target):
        """Connect to a target floor row with <=2-row steps (used before the boss arena)."""
        while self.fr != target:
            d = 1 if self.fr < target else -1
            self.fr += d * min(2, abs(target - self.fr))
            style_floor(self.lv, self.x, self.x + 4, self.fr)
            self.x += 4

    PATTERNS = [("flat", 1, 3), ("tiers", 1, 5), ("pillars", 1, 3), ("gaps", 1, 4), ("bridge", 1, 3), ("spikes", 2, 3),
                ("lifts", 2, 3), ("stones", 3, 3), ("plateau", 1, 3), ("descend", 1, 2), ("ascend", 2, 2)]

    def pick(self):
        opts = []
        for name, mn, wt in self.PATTERNS:
            if self.stage < mn:
                continue
            if name == "descend" and self.fr > FMAX - 3:
                continue
            if name in ("plateau",) and self.fr - 3 < FMIN:
                continue
            if name == "ascend" and self.fr - 6 < FMIN:
                continue
            if name == "tiers" and self.fr - 3 < 3:
                continue
            opts.append((name, wt))
        tot = sum(w for _, w in opts)
        v = self.rng.random() * tot
        for name, w in opts:
            v -= w
            if v <= 0:
                return name
        return opts[0][0]

    def p_bunker(self):
        # A covered low road and a continuous firing platform above it.
        x, row = self.x, self.fr
        style_floor(self.lv, x, x+24, row)
        style_ledge(self.lv, x+2, x+22, row-3)
        for offset in (6, 15):
            style_pillar(self.lv, x+offset, 2, row-1, row)
        kind = self.rng.choice(("spitter", "turret", "crawler"))
        self.lv.spawns.append((kind, (x+18)*TILE+16, (row-3)*TILE, None))
        self.x += 24

    def build(self, gauntlet=False):
        lv = self.lv
        style_floor(lv, 0, 12, self.fr)          # safe start
        self.x = 12
        last = None
        while self.x < self.n:
            if gauntlet:
                name = ("bunker" if len(lv.patterns)%3 == 0 else
                        self.rng.choice(("flat", "pillars", "tiers", "bridge", "gaps")))
            else:
                name = self.pick()
            if name == last and name in ("flat", "descend", "plateau", "ascend"):
                name = "tiers"
            last = name
            x0 = self.x
            getattr(self, "p_" + name)()
            lv.patterns.append((name, x0, self.x, self.fr))
            populate(self, name, x0, self.x)
        self.goto_row(ARENA_ROW)
        ax = self.x
        w = ax + ARENA_W
        for row in lv.tiles:
            del row[w:]
        lv.w = w
        lv.arena_x0 = ax
        style_floor(lv, ax, w, ARENA_ROW)
        arena_ledges(lv, self.boss)
        # start position
        lv.start = (3 * TILE, lv.floor_row(3) * TILE)
        return lv


def lv_run(lv, x, fr):
    """Columns already floored by style_floor starting at x (used by p_gaps to hop forward)."""
    n = 0
    while x + n < lv.w and lv.tiles[fr][x + n] == SOLID:
        n += 1
    return n


ARENA_LEDGES = {
    "excavator":[(5,3,6),(18,3,6)], "eater":[(6,3,5),(19,3,5)],
    "sleeper":[(3,3,5),(22,3,5)], "curator":[(4,3,6),(12,6,6),(20,3,6)],
    "roc":[(5,3,5),(20,3,5)],
    "hollow":[(3,3,6),(21,3,6)],
    "huntsman":[(4,3,6),(12,6,6),(20,3,6)],
    "stalker":[(5,3,5),(20,3,5)],
    "orchid":[(5,3,5),(20,3,5)],
    "echo":[(3,3,6),(12,6,6),(21,3,6)],
    "cryo":[(6,3,5),(17,3,6)],
    "furnace":[(1,3,7),(9,6,5),(16,6,5),(22,3,7)],
    "empress":[(4,3,6),(12,6,6),(20,3,6)],
    "assimilator":[(4,3,6),(15,3,6)],
    "scarab":[(2,3,5),(23,3,5)],
    "horror":[(4,3,6),(12,6,6),(20,3,6)],
    "mimic":[(4,3,6),(20,3,6)],
    "mandible": [(8, 4, 5), (17, 4, 5)],
    "spore": [(4, 4, 6), (20, 4, 6), (12, 7, 6)],
    "worm": [(6, 4, 5), (19, 4, 5)],
    "moth": [(3, 4, 5), (22, 4, 5), (12, 4, 6)],
    "colossus": [(9, 4, 4), (18, 4, 4)],
    "tank": [(5, 4, 5), (20, 4, 5)],
    "wall": [(14, 4, 6), (8, 7, 5)],
    "scorpion": [(7, 4, 5), (18, 4, 5)],
    "leviathan": [(4, 4, 5), (12, 6, 6), (21, 4, 5)],
    "overmind": [(3, 4, 5), (22, 4, 5), (12, 7, 6)],
}


def arena_ledges(lv, boss):
    for ox, up, w in ARENA_LEDGES.get(boss, []):
        style_ledge(lv, lv.arena_x0 + ox, lv.arena_x0 + ox + w, ARENA_ROW - up)


# ---- population: enemies, pickups ------------------------------------------------------------------
def stands(lv, x0, x1, r0=2, r1=None):
    out = []
    r1 = min(lv.liquid_row, lv.h - 1) if r1 is None else r1
    for x in range(max(0, x0), min(lv.w, x1)):
        for r in range(max(2, r0), r1):
            t = lv.tiles[r][x]
            if t in (SOLID, ONEWAY) and lv.tiles[r - 1][x] == AIR and lv.tiles[r - 2][x] == AIR:
                out.append((x, r, t))
    return out


def populate(gen, name, x0, x1):
    lv, rng, stage = gen.lv, gen.rng, gen.stage
    if x1 < 22:
        return
    pool = {k: w for k, w in BIOMES[gen.biome]["pool"].items() if ENEMY_MIN_STAGE.get(k, 1) <= stage}
    if not pool:
        return
    dens = (0.5 + 0.06 * stage) * (0.8, 1.0, 1.2)[gen.diff]
    if name in ("gaps", "bridge", "lifts", "stones"):
        dens *= 0.5
    count = int((x1 - x0) / 6.0 * dens + rng.random())
    sp = stands(lv, x0 + 3, x1 - 2)
    kinds, wts = list(pool), list(pool.values())
    for _ in range(count):
        k = rng.choices(kinds, wts)[0]
        if k == "flyer":
            lv.spawns.append(("flyer", (x0 + rng.randint(0, max(1, x1 - x0))) * TILE, rng.randint(120, 300), None))
            continue
        if not sp:
            break
        x, r, t = rng.choice(sp)
        if k in ("sniper", "turret") and t == SOLID and rng.random() < 0.5:
            cand = [s for s in sp if s[2] == ONEWAY]
            if cand:
                x, r, t = rng.choice(cand)
        lv.spawns.append((k, x * TILE + 16, r * TILE, None))
    # guaranteed goodies: weapon pillbox roughly every 40 columns, flying carrier every ~55
    if sp and rng.random() < (x1 - x0) / 40.0:
        x, r, t = rng.choice(sp)
        lv.spawns.append(("pillbox", x * TILE + 16, r * TILE, rng.choice(DROP_WEAPONS)))
    if rng.random() < (x1 - x0) / 55.0:
        lv.spawns.append(("carrier", (x0 + 4) * TILE, rng.randint(110, 230), rng.choice(DROP_WEAPONS + "W")))
    if rng.random() < (x1 - x0) / 140.0 and sp:
        x, r, t = rng.choice(sp)
        lv.spawns.append(("pillbox", x * TILE + 16, r * TILE, "+"))


def generate(stage, biome, boss, seed, diff=1, mode="run"):
    lv = Gen(stage, biome, boss, seed, diff).build(mode == "gauntlet")
    lv.spawns.sort(key=lambda s: s[1])
    if stage == 1:                                    # a gift near the start so the first minute is fun
        sp = stands(lv, 26, 34)
        if sp:
            x, r, t = sp[0]
            lv.spawns.append(("pillbox", x * TILE + 16, r * TILE, "S"))
            lv.spawns.sort(key=lambda s: s[1])
    return lv
