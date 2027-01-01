"""The look of the thunderhead: dark sky, generators, lightning and the charge display."""
import math, random
from functools import lru_cache
import pygame as pg
import view
import thunderhead
from catharsis import pos, aim

D = pg.draw
BOLT, HOT, WARNING = (170, 214, 255), (255, 255, 255), (255, 224, 90)
CHARGE, DANGER, CORE = (105, 240, 255), (255, 76, 88), (255, 70, 180)
NIGHT = (62, 58, 100)          # everything behind the models is multiplied by this
FLOOR = -62


@lru_cache(None)
def clouds():
    """Storm clouds that reach down to the horizon (row 300) and no further."""
    s = pg.Surface((960, 312))
    rng = random.Random(7)
    base = (44, 48, 95)                    # the darkened haze of the cloud floor
    for y in range(312):
        D.line(s, view.mix((14, 12, 34), (66, 58, 104), min(1, y / 250)), (0, y), (959, y))
    for layer, colour in enumerate(((42, 34, 72), (58, 48, 92), (34, 28, 60), (80, 68, 118))):
        for _ in range(34):
            x, y = rng.randrange(960), 30 + layer * 62 + rng.randrange(-24, 32)
            r = rng.randrange(26, 64)
            for off in (-960, 0, 960):
                for dx, dy, k in ((0, 0, 1), (-.8, .25, .7), (.85, .3, .6)):
                    D.ellipse(s, colour, (x + off + dx * r - r * k, y + dy * r - r * k * .55, r * k * 2, r * k * 1.1))
    for y in range(262, 312):              # melt into the floor without a seam
        veil = pg.Surface((960, 1))
        veil.fill(base)
        veil.set_alpha(int(255 * min(1, (y - 262) / 36)))
        s.blit(veil, (0, y))
    return s


@lru_cache(None)
def overcast():
    """The same clouds with a see-through lower edge, for skies with no floor drawn under them."""
    s = pg.Surface((960, 370), pg.SRCALPHA)
    s.blit(clouds(), (0, 0))
    for y in range(312, 370):              # carry the last row further down
        s.blit(s, (0, y), (0, 311, 960, 1))
    for y in range(190, 370):
        s.fill((255, 255, 255, int(255 * max(0, 1 - (y - 190) / 180))), (0, y, 960, 1), special_flags=pg.BLEND_RGBA_MULT)
    return s


def sky(s, storm, yaw, horizon, floor=True):
    """Laid over the bright sky and cloud floor, so the clearing is just this fading out."""
    # the whole picture first, so no tilt or dive can leave a bright strip
    s.fill(view.mix((255, 255, 255), NIGHT, storm.dark / thunderhead.DARK), special_flags=pg.BLEND_RGB_MULT)
    img = clouds() if floor else overcast()
    img.set_alpha(int(255 * storm.dark / thunderhead.DARK))
    shift = int(yaw * 960 / math.tau) % 960
    for off in (-shift, 960 - shift):
        s.blit(img, (off, horizon - 300))
    if storm.flash:
        k = int(52 * min(1, storm.flash / .18) * storm.dark)
        s.fill((k, k, min(255, k + 24)), special_flags=pg.BLEND_RGB_ADD)


@lru_cache(256)
def dim(maker, n, level):
    return [(points, view.mix(colour, (18, 16, 46), .6 * level), double) for points, colour, double in maker(n)]


@lru_cache(None)
def tower(live):
    ink, steel = (28, 24, 46), (108, 112, 150)
    m = view.box(0, -26, 0, 8, 36, 8, ink) + view.box(0, -44, 0, 20, 5, 20, steel)
    m += view.box(0, -8, 0, 14, 3, 14, (187, 27, 52))
    if live:
        m += view.gem(0, 2, 0, 8, 10, 8, CORE)
        for sx in (-1, 1):
            m += view.box(sx * 9, 2, 0, 2, 18, 2, steel) + view.gem(sx * 9, 13, 0, 2, 3, 2, CHARGE)
    else:
        m += view.gem(0, -7, 0, 6, 3, 6, ink)
    return m


def billow(cx, cy, cz, r, colour, sides=8):
    """A rounded lump, lit from above, with a flatter underside."""
    rings = [(-.34, .72), (0, 1), (.36, .84), (.64, .5)]
    def at(level, i):
        up, wide = rings[level]
        a = i * math.tau / sides + level * .4
        return (cx + r * wide * math.cos(a), cy + r * up, cz + r * wide * math.sin(a))
    tones = [view.mix(colour, (12, 10, 30), .3), colour, view.mix(colour, (150, 138, 200), .22),
             view.mix(colour, (170, 160, 222), .42), view.mix(colour, (12, 10, 30), .42)]
    faces = []
    for level in range(3):
        for i in range(sides):
            faces.append((tones[level + 1], [at(level, i), at(level, i + 1), at(level + 1, i + 1), at(level + 1, i)], True))
    for i in range(sides):
        faces.append((tones[3], [at(3, i), at(3, i + 1), (cx, cy + r * .78, cz)], True))
        faces.append((tones[4], [at(0, i), at(0, i + 1), (cx, cy - r * .42, cz)], True))
    return [(points, tone, double) for tone, points, double in faces]


@lru_cache(None)
def puff(kind, level=9):
    """A floating bank of storm cloud, big enough to hide a generator."""
    shade = (90, 80, 136) if kind % 2 else (74, 68, 120)
    lift = view.mix(shade, (214, 230, 252), 1 - level / 9)
    m = billow(0, 2, 0, 20, lift)
    m += billow(-22, -2, 4, 14, lift, 7)
    m += billow(21, -1, -3, 15, lift, 7)
    if kind == 2:
        m += billow(5, 13, 3, 12, lift, 7)
    return m


@lru_cache(None)
def banks():
    """Fixed places: a loose screen round every generator and more scattered between."""
    rng = random.Random(23)
    out = []
    for gx, gy, gz in thunderhead.SITES:
        turn = rng.random() * math.tau
        for i in range(5):
            a = turn + i * math.tau / 5 + rng.uniform(-.25, .25)
            r = rng.uniform(52, 86)
            out.append((gx + math.sin(a) * r, gy + rng.uniform(-20, 22), gz + math.cos(a) * r, i % 3))
    while len(out) < 46:
        a, r = rng.random() * math.tau, math.sqrt(rng.random()) * (thunderhead.AREA - 30)
        x, z = math.sin(a) * r, math.cos(a) * r
        if math.hypot(x, z + 158) > 90 and all(math.dist((x, z), (g[0], g[2])) > 110 for g in thunderhead.SITES):
            out.append((x, rng.uniform(4, 108), z, len(out) % 3))
    return out


def jagged(a, b, seed, spread=6, parts=7):
    rng = random.Random(seed)
    path = [a]
    for i in range(1, parts + 1):
        k = i / parts
        path.append(tuple(p + (q - p) * k + (rng.uniform(-spread, spread) if i < parts else 0) for p, q in zip(a, b)))
    return path


def forked(a, b, seed, spread=9, parts=10):
    main = jagged(a, b, seed, spread, parts)
    rng = random.Random(seed + 99)
    paths = [main]
    for i in rng.sample(range(1, parts - 2), 3):
        x, y, z = main[i]
        end = (x + rng.uniform(-34, 34), y - rng.uniform(16, 42), z + rng.uniform(-34, 34))
        paths.append(jagged(main[i], end, seed + i, 5, 4))
    return paths


def glow(s, c, paths, colour, width=3, halo=1.0):
    """A bright core inside a soft additive bloom, sorted into the scene by depth."""
    segments, depths = [], []
    for path in paths:
        for a, b in zip(path, path[1:]):
            a, b = c.local(*a), c.local(*b)
            if a[2] > b[2]:
                a, b = b, a
            if b[2] <= 4:
                continue
            if a[2] < 4:
                t = (4 - a[2]) / (b[2] - a[2])
                a = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), 4)
            segments.append(tuple((240 + c.focal * p[0] / p[2], c.h / 2 - c.focal * p[1] / p[2]) for p in (a, b)))
            depths.append((a[2] + b[2]) * .5)
    if not segments:
        return

    def paint():
        xs = [p[0] for q in segments for p in q]
        ys = [p[1] for q in segments for p in q]
        area = pg.Rect(min(xs) - 20, min(ys) - 20, max(xs) - min(xs) + 40, max(ys) - min(ys) + 40)
        area = area.clip(s.get_rect())
        if area.w < 4 or area.h < 4:
            return
        small = pg.Surface((area.w // 4, area.h // 4))
        sx, sy = small.get_width() / area.w, small.get_height() / area.h
        for shade, thick in ((.5, 9), (1.0, 4)):
            tone = tuple(min(255, int(v * shade * halo)) for v in colour)
            for q in segments:
                D.line(small, tone, *[((x - area.x) * sx, (y - area.y) * sy) for x, y in q], thick)
        s.blit(pg.transform.smoothscale(small, area.size), area.topleft, special_flags=pg.BLEND_RGB_ADD)
        for a, b in segments:
            D.line(s, colour, a, b, width + 2)
        for a, b in segments:
            D.line(s, HOT, a, b, width)

    view.effect(c, sum(depths) / len(depths), paint)


def ring(line, s, c, x, y, z, r, colour, width=1, sides=14):
    points = [(x + r * math.cos(i * math.tau / sides), y, z + r * math.sin(i * math.tau / sides))
              for i in range(sides + 1)]
    for a, b in zip(points, points[1:]):
        line(s, c, a, b, colour, width)


def world(s, c, p, storm, add, line):
    tick = int(storm.clock * 18)
    lit = storm.dark / thunderhead.DARK
    level = round(9 * lit)
    if lit > .3:
        # the storm wall around the arena, with lightning of its own
        edge = thunderhead.AREA + 60
        for j in range(30):
            a = j * math.tau / 30 + storm.clock * .01
            add(puff(j % 3, level), math.sin(a) * edge, 10 + (j * 37) % 90, math.cos(a) * edge, scale=2.2)
        beat = int(storm.clock / .55)
        if storm.clock % .55 < .2:
            rng = random.Random(beat)
            a = p.heading + rng.uniform(-1.3, 1.3)
            x, z = p.x + math.sin(a) * 430, p.z + math.cos(a) * 430
            glow(s, c, forked((x, 220, z), (x + rng.uniform(-50, 50), FLOOR, z), beat, 16, 9),
                 (150, 130, 255), 1, .8)
    for x, y, z, kind in banks():
        if lit > .05 and math.dist((x, z), (c.x, c.z)) < 640:
            add(puff(kind, level), x, y, z, scale=.55 + .45 * lit)
    for n, g in enumerate(storm.gens):
        add(tower(not g.dead), *pos(g), yaw=storm.clock * .8 if not g.dead else 0)
        if g.dead:
            continue
        # its feed into the clouds only flickers now and then
        if (storm.clock + n * .9) % 3.6 < .5:
            glow(s, c, [jagged((g.x, g.y + 12, g.z), (g.x, 230, g.z), tick + n, 9, 9)], CORE, 1)
        ring(line, s, c, g.x, g.y + 2, g.z, g.radius + 2 + math.sin(storm.clock * 5 + n), CHARGE)
    for n, strike in enumerate(storm.strikes):
        x, z = strike.x, strike.z
        if not strike.done:
            left = 1 - strike.age / thunderhead.WARN
            y = strike.owner.y
            glow(s, c, [jagged((x, FLOOR, z), (x, 160, z), tick * 3 + n, 4, 16)], WARNING, 1, .35 + .6 * (1 - left))
            ring(line, s, c, x, y, z, thunderhead.HIT, DANGER, 2)
            ring(line, s, c, x, y, z, storm.near(), CHARGE, 2, 20)
            ring(line, s, c, x, y, z, thunderhead.HIT + (storm.near() - thunderhead.HIT) * left, WARNING, 2)
        else:
            flicker = int(strike.age * 22)
            glow(s, c, forked((x, 220, z), (x, FLOOR, z), flicker + n * 31), BOLT, 4, 1.25)
            spread = 14 + (strike.age - thunderhead.WARN) * 110
            glow(s, c, [[(x + spread * math.cos(i * math.tau / 10), FLOOR + 4, z + spread * math.sin(i * math.tau / 10))
                         for i in range(11)]], CHARGE, 2)
    for a, b, _ in storm.arcs:
        glow(s, c, [jagged(a, b, tick, 6, 9), jagged(a, b, tick + 5, 9, 7)], CHARGE, 3, 1.2)


def hud(s, c, p, storm, label, blip):
    if storm.clock < .8:                  # break out of the cloud the cutscene flew into
        fog = pg.Surface((480, c.h - 22))
        fog.fill((30, 26, 56))
        fog.set_alpha(int(255 * (1 - storm.clock / .8)))
        s.blit(fog, (0, 22))
    charge = storm.charge_of(p)
    middle = 330 if c.split else 446          # clear of the radar
    low = c.h - (62 if c.split else 30)       # co-op: above the shared radio box
    label("CHARGE", middle, low, CHARGE)
    x0 = middle - 23
    for i in range(thunderhead.FULL_CHARGE):
        s.fill((28, 34, 70), (x0 + i * 16, low + 9, 14, 7))
        if i < charge:
            s.fill(HOT if charge == thunderhead.FULL_CHARGE and int(storm.clock * 6) % 2 else CHARGE,
                   (x0 + i * 16, low + 9, 14, 7))
    live = [g for g in storm.gens if not g.dead]
    for g in live:
        # once jammed, the radar only gets a glimpse now and then
        if not storm.jammed() or storm.clock % 4 < 1:
            blip(pos(g), CORE, 5)
    if storm.clearing is not None:
        label("THE SKY IS CLEARING", 240, 40, WARNING, 22)
        return
    locked = storm.lock(p)
    for g in live:
        u = c.project(*pos(g))
        if u and 16 < u[0] < 464 and 30 < u[1] < c.h - 10 and (g is locked or math.dist(pos(p), pos(g)) < 190):
            r = max(9, round(u[2] * g.radius))
            tone = WARNING if g is locked else CORE
            D.rect(s, tone, (u[0] - r, u[1] - r, r * 2, r * 2), 2 if g is locked else 1)
            label("FIRE!" if g is locked else "GENERATOR", u[0], max(36, u[1] - r - 7), tone)
    if charge == thunderhead.FULL_CHARGE and locked is None and live:
        # point the way, since radar is gone by the second generator
        g = min(live, key=lambda g: math.dist(pos(p), pos(g)))
        _, turn, climb = aim(p, pos(g))
        angle = math.atan2(turn, climb if abs(turn) < 1.4 else 0)
        x, y = 240 + math.sin(angle) * 70, c.h / 2 - math.cos(angle) * 46
        tip = lambda a, d: (x + math.sin(a) * d, y - math.cos(a) * d)
        D.polygon(s, WARNING, [tip(angle, 10), tip(angle + 2.4, 8), tip(angle - 2.4, 8)])
