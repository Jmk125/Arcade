"""Live Wire art: the generator, the electrified cables and the tesla pylons."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
STEEL = (119, 151, 168)
WHITE = (228, 255, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
COPPER = (196, 112, 62)
HOT = (255, 91, 62)


def mix(a, b, f):
    return tuple(int(u + (v - u) * f) for u, v in zip(a, b))


def arc(s, a, b, t, seed, c=CYAN, jit=7):
    rng = random.Random(int(t * 24) * 131 + seed)
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 16))
    pts = [a] + [(a[0] + (b[0] - a[0]) * i / n + rng.uniform(-jit, jit),
                  a[1] + (b[1] - a[1]) * i / n + rng.uniform(-jit, jit)) for i in range(1, n)] + [b]
    d.lines(s, c, False, pts, 4)
    d.lines(s, WHITE, False, pts, 1)


def plug(s, x, y):
    d.rect(s, INK, (x - 7, y - 6, 14, 12), 0, 3)
    d.rect(s, GOLD, (x - 5, y - 4, 10, 8), 0, 2)
    d.circle(s, WHITE, (x, y), 2)


def generator(s, x, y, t, live):
    d.ellipse(s, INK, (x - 46, y - 4, 92, 34))
    ms.plinth(s, x, y + 13, 92, 34)
    d.rect(s, INK, (x - 34, y - 20, 68, 38), 0, 6)
    ms.armor(s, x - 31, y - 17, 62, 32, RIM)
    for i in range(6):
        d.rect(s, GOLD if i % 2 else INK, (x - 31 + i * 10.4, y + 8, 11, 7))
    for side in (-24, 24):
        d.rect(s, INK, (x + side - 9, y - 38, 18, 32), 0, 5)
        for j in range(4):
            d.line(s, COPPER, (x + side - 7, y - 34 + j * 7), (x + side + 7, y - 33 + j * 7), 4)
            d.rect(s, GOLD, (x + side - 5, y - 35 + j * 7, 4, 2))
        ms.armor(s, x + side - 7, y - 38, 14, 5, STEEL)
    d.circle(s, INK, (x, y - 16), 19)
    ms.collar(s, x, y - 16, 18)
    glow = CYAN if live else (90, 130, 150)
    d.circle(s, mix(INK, glow, 0.55 + 0.3 * math.sin(t * 6)), (x, y - 16), 11)
    for i in range(3):
        a = t * (5 if live else 1) + i * math.tau / 3
        d.line(s, WHITE, (x, y - 16), (x + 10 * math.cos(a), y - 16 + 10 * math.sin(a)), 3)
    if live:
        arc(s, (x - 24, y - 40), (x + 24, y - 40), t, 7, jit=6)


def cable(s, pts, t, integrity):
    worn = 1 - max(0.0, integrity) / 100
    core = mix(CYAN, HOT, worn)
    d.lines(s, mix(INK, core, 0.3), False, pts, 11)
    d.lines(s, INK, False, pts, 7)
    d.lines(s, core, False, pts, 3)
    for p in pts[1:-1]:
        d.circle(s, INK, p, 2)
    # pulses of current running out to the plug
    for k in range(3):
        u = (t * 1.6 + k / 3) % 1 * (len(pts) - 1)
        i = int(u)
        f = u - i
        a, b = pts[i], pts[i + 1]
        d.circle(s, WHITE, (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), 4)
    rng = random.Random(int(t * 18))
    for _ in range(5 + int(worn * 8)):
        x, y = pts[rng.randrange(len(pts))]
        d.line(s, WHITE, (x, y), (x + rng.uniform(-11, 11), y + rng.uniform(-11, 11)), 1)


def pylon(r, s, x, y, t, lit, waiting, i):
    if waiting:
        pulse = 30 + 5 * math.sin(t * 7)
        d.circle(s, GOLD, (x, y), pulse, 2)
        r.fonts.text(s, "PLUG IN", 8, GOLD, (x, y + 40), "mc")
    d.ellipse(s, INK, (x - 26, y - 8, 52, 24))
    d.ellipse(s, RIM, (x - 21, y - 7, 42, 18))
    d.polygon(s, INK, [(x - 13, y + 2), (x - 6, y - 52), (x + 6, y - 52), (x + 13, y + 2)])
    d.polygon(s, STEEL, [(x - 9, y), (x - 4, y - 50), (x + 4, y - 50), (x + 9, y)])
    for j in range(5):
        w = 15 - j * 1.6
        d.ellipse(s, INK, (x - w - 1, y - 14 - j * 8, w * 2 + 2, 8))
        band = CYAN if lit and int(t * 10 - j) % 5 == 0 else COPPER if lit else (105, 84, 74)
        d.ellipse(s, band, (x - w, y - 13 - j * 8, w * 2, 5))
    d.circle(s, INK, (x, y - 57), 12)
    d.circle(s, CYAN if lit else RIM, (x, y - 57), 9)
    d.circle(s, WHITE if lit else STEEL, (x - 3, y - 60), 3)
    if lit:
        d.circle(s, mix(INK, CYAN, 0.6), (x, y - 57), 16 + int(3 * math.sin(t * 9 + i)), 2)
        for k in range(3):
            a = t * 2.4 + k * math.tau / 3 + i
            arc(s, (x, y - 57), (x + 30 * math.cos(a), y - 57 + 22 * math.sin(a)), t, i * 9 + k, jit=4)


def draw(r, s, o, cx, cy, t):
    x, y = o.x - cx, o.y - cy
    w, h = s.get_size()
    if not (-400 < x < w + 400 and -400 < y < h + 400):
        return
    ends = [(u - cx, v - cy) for u, v in o.pylons]
    # plugged-in lines stay on the ground, humming
    for i, (u, v) in enumerate(ends):
        if i in o.linked or o.done:
            health = 1.0 if o.done else max(0.0, o.line[i]) / 100
            core = mix(HOT, CYAN, health)
            d.line(s, INK, (x, y), (u, v), 7)
            d.line(s, mix(INK, core, 0.55 + 0.25 * math.sin(t * 8 + i)), (x, y), (u, v), 3)
            if health < 1 and o.surge is None:
                bx, by = x + (u - x) * 0.45, y + (v - y) * 0.45
                d.rect(s, INK, (bx - 22, by - 15, 44, 8))
                d.rect(s, core, (bx - 20, by - 13, int(40 * health), 4))
                if health < 0.6 and int(t * 6) % 2:
                    r.fonts.text(s, "!", 8, HOT, (bx, by - 26), "mc")
                arc(s, (bx - 9, by), (bx + 9, by), t, i + 70, c=HOT, jit=8)
    if o.on and not o.done and o.surge is None:
        d.circle(s, (40, 82, 104), (x, y), int(o.REACH), 1)   # how far the cable reaches
    if not o.done:
        place(r, y, generator, s, x, y, t, o.on)
        for c in o.cables.values():
            cable(s, [(u - cx, v - cy) for u, v in c.nodes], t, c.integrity)
            u, v = c.p.x - cx, c.p.y - cy
            d.rect(s, INK, (u - 17, v + 17, 34, 7))
            d.rect(s, mix(HOT, CYAN, c.integrity / 100), (u - 15, v + 19, max(0, int(30 * c.integrity / 100)), 3))
    for i, (u, v) in enumerate(ends):
        lit = o.done or i in o.linked
        place(r, v, pylon, r, s, u, v, t, lit, bool(o.cables) and not lit, i)
    if o.done:
        return
    if o.charge is not None and o.surge is None:
        full = o.charge / o.CHARGE
        paused = len(o.linked) < 3
        col = HOT if paused else CYAN
        d.rect(s, INK, (x - 46, y - 72, 92, 13), 0, 3)
        d.rect(s, col, (x - 43, y - 69, int(86 * full), 7))
        r.fonts.text(s, "LINE CUT" if paused else "CHARGING", 8, col, (x, y - 84), "mc")
        if not paused:
            d.circle(s, mix(INK, CYAN, 0.3 + 0.4 * full), (x, y - 16), int(26 + 26 * full + 3 * math.sin(t * 10)), 2)
    for k, (x0, y0, x1, y1, _) in enumerate(o.bolts):
        arc(s, (x0 - cx, y0 - cy), (x1 - cx, y1 - cy), t, k)
    if o.surge is not None:
        grow = 1 - o.surge / o.SURGE
        for u, v in ends:
            arc(s, (x, y - 16), (u, v - 57), t, int(u), jit=14)
        for k in range(12):
            a = k * math.tau / 12 + t
            reach = 60 + 440 * grow
            arc(s, (x, y - 16), (x + reach * math.cos(a), y + reach * math.sin(a)), t, k + 40, jit=13)
        d.circle(s, WHITE, (x, y - 16), int(20 + 500 * grow), 3)
