"""Big gun art: the cannon, its shells and console, and the view of the strike from orbit."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

import cannon

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
STEEL = (119, 151, 168)
PALE = (176, 204, 214)
WHITE = (240, 255, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
BRASS = (214, 150, 52)
HOT = (255, 80, 56)
LIME = (115, 254, 155)


def mix(a, b, f):
    f = max(0.0, min(1.0, f))
    return tuple(int(u + (v - u) * f) for u, v in zip(a, b))


def shell(s, x, y, big=1.0):
    """A shell standing on its base at (x, y)."""
    w, h = 11 * big, 40 * big
    d.polygon(s, INK, [(x - w - 2, y + 2), (x - w - 2, y - h * 0.6), (x, y - h - 3), (x + w + 2, y - h * 0.6), (x + w + 2, y + 2)])
    d.rect(s, BRASS, (x - w, y - h * 0.58, w * 2, h * 0.58))
    d.polygon(s, HOT, [(x - w, y - h * 0.58), (x, y - h), (x + w, y - h * 0.58)])
    d.rect(s, INK, (x - w, y - h * 0.34, w * 2, 4 * big))
    d.line(s, (255, 226, 150), (x - w + 3, y - h * 0.54), (x - w + 3, y - 4), 3)


def arrow(s, x, y, key, col, size=6):
    ux, uy = {"u": (0, -1), "d": (0, 1), "l": (-1, 0), "r": (1, 0)}[key]
    d.polygon(s, col, [(x + ux * size, y + uy * size), (x - ux * size - uy * size, y - uy * size + ux * size),
                       (x - ux * size + uy * size, y - uy * size - ux * size)])


def gun(s, o, x, y, t):
    elev = 1.0 if o.phase in ("ready", "fired", "after") or o.done else o.elev
    wobble = math.sin(t * 23) * 0.07 * o.off + (math.sin(t * 50) * 0.05 if o.clank else 0)
    a = math.radians(12 + 56 * elev) + wobble
    ux, uy = math.cos(a), -math.sin(a)
    d.ellipse(s, INK, (x - 102, y - 10, 204, 76))
    ms.plinth(s, x, y + 28, 204, 76)
    for side in (-1, 1):                                        # splayed feet
        d.line(s, INK, (x + side * 40, y + 8), (x + side * 96, y + 40), 22)
        d.line(s, RIM, (x + side * 40, y + 8), (x + side * 96, y + 40), 14)
        d.circle(s, INK, (x + side * 96, y + 40), 16)
        ms.collar(s, x + side * 96, y + 40, 13)
    d.rect(s, INK, (x - 76, y - 18, 152, 62), 0, 14)
    ms.armor(s, x - 72, y - 14, 144, 54, RIM, 10)
    for i in range(12):
        d.rect(s, GOLD if i % 2 else INK, (x - 72 + i * 12, y + 30, 12, 9))
    pivot = x - 18, y - 32
    kick = 26 if o.phase == "after" and o.clock < 0.5 else 0
    back = pivot[0] - ux * (38 + kick), pivot[1] - uy * (38 + kick)
    mid = pivot[0] + ux * (60 - kick), pivot[1] + uy * (60 - kick)
    tip = pivot[0] + ux * (150 - kick), pivot[1] + uy * (150 - kick)
    for start, end, wide, col in ((back, mid, 48, (92, 116, 136)), (mid, tip, 32, STEEL)):
        d.line(s, INK, start, end, wide + 8)
        d.line(s, col, start, end, wide)
        for frac, tint in ((.35, ms.DARK), (.18, ms.STEEL)):
            dx, dy = -uy * wide * frac, ux * wide * frac
            d.line(s, tint, (start[0]+dx, start[1]+dy), (end[0]+dx, end[1]+dy), 5)
        nx, ny = -uy * wide * 0.26, ux * wide * 0.26
        d.line(s, PALE, (start[0] - nx, start[1] - ny), (end[0] - nx, end[1] - ny), 4)
    for f in (0.0, 0.55, 1.0):
        u, v = mid[0] + (tip[0] - mid[0]) * f, mid[1] + (tip[1] - mid[1]) * f
        d.line(s, INK, (u + uy * 24, v - ux * 24), (u - uy * 24, v + ux * 24), 11)
        d.line(s, GOLD, (u + uy * 21, v - ux * 21), (u - uy * 21, v + ux * 21), 5)
    d.circle(s, INK, tip, 17)
    d.circle(s, (60, 30, 40), tip, 10)
    d.circle(s, INK, pivot, 30)
    d.circle(s, STEEL, pivot, 25)
    d.circle(s, RIM, pivot, 14)
    d.circle(s, GOLD, pivot, 6)
    for i in range(cannon.SHELLS):                              # one lamp per shell
        u = x - 48 + i * 24
        d.circle(s, INK, (u, y + 14), 10)
        d.circle(s, LIME if i < o.loaded else (70, 54, 58), (u, y + 14), 7)


def console(r, s, o, x, y, t):
    d.ellipse(s, INK, (x - 40, y + 4, 80, 30))
    d.rect(s, INK, (x - 34, y - 46, 68, 66), 0, 8)
    d.rect(s, RIM, (x - 31, y - 43, 62, 60), 0, 6)
    d.rect(s, (16, 40, 44), (x - 27, y - 39, 54, 24))
    if o.phase == "ready":
        pulse = 3 * math.sin(t * 8)
        d.circle(s, INK, (x, y - 1), 17 + pulse)
        d.circle(s, HOT, (x, y - 1), 14 + pulse)
        d.circle(s, (255, 190, 170), (x - 4, y - 6), 5)
        r.fonts.text(s, "FIRE", 8, HOT, (x, y - 27), "mc")
        return
    for i in range(cannon.SHELLS):
        u = x - 20 + i * 10
        d.rect(s, LIME if i < o.typed or o.phase in ("raise", "fired", "after") or o.done else (60, 90, 90), (u - 3, y - 30, 7, 7))
    for k in range(9):
        d.rect(s, PALE, (x - 14 + k % 3 * 11, y - 9 + k // 3 * 8, 7, 5))


def code_panel(r, s, o, x, y):
    """The launch code, one more arrow with every shell loaded."""
    d.rect(s, INK, (x - 76, y - 13, 152, 28), 0, 7)
    d.rect(s, GOLD, (x - 76, y - 13, 152, 28), 1, 7)
    for i in range(cannon.SHELLS):
        u = x - 56 + i * 28
        if i < o.loaded:
            arrow(s, u, y + 1, o.code[i], LIME if i < o.typed else WHITE, 8)
        else:
            r.fonts.text(s, "?", 12, (110, 120, 140), (u, y + 1), "mc")


def draw(r, s, o, cx, cy, t):
    x, y = o.x - cx, o.y - cy
    w, h = s.get_size()
    if not (-460 < x < w + 460 and -460 < y < h + 460):
        return
    for i, (u, v) in o.shells.items() if not o.done else ():
        u, v = u - cx, v - cy
        d.ellipse(s, INK, (u - 26, v - 2, 52, 22))
        d.ellipse(s, GOLD, (u - 24, v - 1, 48, 20), 2)
        shell(s, u, v + 6, 1.15)
    place(r, y, gun, s, o, x, y, t)
    tx, ty = o.terminal[0] - cx, o.terminal[1] - cy
    place(r, ty, console, r, s, o, tx, ty, t)
    if o.done:
        return
    if o.phase == "load":
        r.fonts.text(s, "LOAD SHELLS %d/%d" % (o.loaded, cannon.SHELLS), 8, GOLD, (x, y + 62), "mc")
        code_panel(r, s, o, x, y + 84)
    elif o.phase == "code":
        code_panel(r, s, o, tx, ty + 46)
        if o.typer:
            r.fonts.text(s, "FIRE DIRECTIONS TYPE  -  ACTION LEAVES", 8, CYAN, (tx, ty + 70), "mc")
    elif o.phase == "raise":
        d.rect(s, INK, (x - 62, y + 58, 124, 13), 0, 4)
        d.rect(s, CYAN, (x - 59, y + 61, int(118 * o.elev), 7))
        r.fonts.text(s, "TAKING AIM %d%%" % (100 * o.elev), 8, CYAN, (x, y + 83), "mc")
        if o.off > 0:
            col = HOT if o.off > 0.35 else GOLD
            d.rect(s, INK, (x - 62, y + 93, 124, 13), 0, 4)
            d.rect(s, col, (x - 59, y + 96, int(118 * o.off), 7))
            d.line(s, WHITE, (x - 59 + 118 * 0.35, y + 93), (x - 59 + 118 * 0.35, y + 106), 2)
            r.fonts.text(s, "OFF AIM - CRANK IT!" if o.off > 0.35 else "DRIFTING", 8, col, (x, y + 118), "mc")


# ---- the view from orbit --------------------------------------------------------------------------------------------
def planet(g, radius):
    rng = random.Random(g.seed)
    th = g.theme
    s = pg.Surface((radius * 2, radius * 2), pg.SRCALPHA)
    s.fill(th["ground"])
    for col, n, lo, hi in ((th["g2"], 70, 20, 70), (th["edge"], 26, 14, 55), (th["rock"], 40, 6, 26)):
        for _ in range(n):
            x, y, size = rng.uniform(0, radius * 2), rng.uniform(0, radius * 2), rng.uniform(lo, hi)
            for k in range(4):
                d.ellipse(s, col, (x + k * size * 0.45, y + rng.uniform(-8, 8), size, size * rng.uniform(0.35, 0.7)))
    for _ in range(60):                                                 # cloud streaks
        x, y = rng.uniform(0, radius * 2), rng.uniform(0, radius * 2)
        d.ellipse(s, mix(th["ground"], (255, 255, 255), 0.35), (x, y, rng.uniform(20, 90), rng.uniform(4, 10)))
    shade = pg.Surface(s.get_size(), pg.SRCALPHA)                       # night side
    for k in range(12):
        d.circle(shade, (4, 6, 20, 20), (radius * 1.5, radius * 1.45), int(radius * (1.55 - k * 0.07)))
    s.blit(shade, (0, 0))
    mask = pg.Surface(s.get_size(), pg.SRCALPHA)
    d.circle(mask, (255, 255, 255, 255), (radius, radius), radius)
    s.blit(mask, (0, 0), special_flags=pg.BLEND_RGBA_MIN)
    return s


def cutscene(r, c, g, cine):
    w, h = c.get_size()
    t = cine.t
    radius = int(h * 0.56)
    if cine.cache is None:
        rng = random.Random(g.seed + 1)
        stars = [(rng.randrange(w), rng.randrange(h), rng.choice((1, 1, 1, 2))) for _ in range(220)]
        cine.cache = planet(g, radius), stars
    ball, stars = cine.cache
    c.fill((5, 6, 18))
    for i, (x, y, size) in enumerate(stars):
        bright = 120 + int(100 * abs(math.sin(t * 1.3 + i)))
        d.circle(c, (bright, bright, min(255, bright + 30)), (x, y), size)
    jolt = max(0.0, 1 - (t - cine.HIT) / 1.2) * 9 if t >= cine.HIT else 0
    mx = w // 2 + math.sin(t * 61) * jolt
    my = int(h * 0.62) + math.cos(t * 47) * jolt
    for k in range(5, 0, -1):                                           # atmosphere
        d.circle(c, mix((5, 6, 18), g.theme["glow"], 0.55 - k * 0.09), (mx, my), radius + k * 6)
    c.blit(ball, (mx - radius, my - radius))

    def on_globe(angle, far=1.0):
        return mx + math.cos(angle) * radius * far, my + math.sin(angle) * radius * far

    start = on_globe(math.radians(206), 0.8)
    end = on_globe(math.radians(324), 0.6)
    over = mx - radius * 0.12, my - radius * 1.2

    def arc(f):
        return tuple((1 - f) ** 2 * a + 2 * (1 - f) * f * b + f * f * e for a, b, e in zip(start, over, end))

    if cine.AWAY <= t < cine.AWAY + 0.7:                                # muzzle flash on the surface
        k = (t - cine.AWAY) / 0.7
        d.circle(c, GOLD, start, int(6 + 40 * k), max(1, int(9 * (1 - k))))
        d.circle(c, WHITE, start, max(1, int(14 * (1 - k))))
    d.circle(c, HOT if int(t * 6) % 2 else GOLD, end, 9, 2)
    if cine.AWAY <= t < cine.HIT:
        f = (t - cine.AWAY) / (cine.HIT - cine.AWAY)
        f = f * f * (3 - 2 * f)
        for k in range(26):
            back = f - k * 0.014
            if back > 0:
                d.circle(c, mix(GOLD, (70, 60, 90), k / 26), arc(back), max(1, 7 - k // 4))
        d.circle(c, WHITE, arc(f), 7)
    if t >= cine.HIT:
        k = t - cine.HIT
        ex, ey = end
        nx, ny = ex - mx, ey - my                                       # straight up, as seen from the ground
        n = math.hypot(nx, ny)
        nx, ny = nx / n, ny / n
        for wave in range(3):
            q = k - wave * 0.35
            if 0 < q < 2.2:
                wide, tall = 30 + q * 190, 16 + q * 92
                d.ellipse(c, mix(WHITE, g.theme["glow"], q / 2.2), (ex - wide, ey - tall, wide * 2, tall * 2),
                          max(1, int(9 - q * 4)))
        d.ellipse(c, (40, 22, 20), (ex - 46, ey - 22, 92, 44))          # the scar
        d.ellipse(c, mix(GOLD, (90, 40, 30), k / 3), (ex - 30, ey - 14, 60, 28))
        rise = min(1.0, k / 2.2)
        rise = 1 - (1 - rise) ** 3
        tall = 140 * rise
        cool = min(1.0, k / 3.0)
        fire = mix((255, 236, 170), (228, 96, 46), cool)
        smoke = mix((255, 170, 80), (112, 86, 100), cool)
        rng = random.Random(9)
        for i in range(22):                                             # the stem
            f = i / 21
            px, py = ex + nx * tall * f, ey + ny * tall * f
            size = (20 - 9 * math.sin(f * math.pi)) * (0.4 + rise)
            d.circle(c, smoke if i % 2 else fire, (px + rng.uniform(-4, 4), py + rng.uniform(-4, 4)), int(size))
        tx, ty = ex + nx * tall, ey + ny * tall
        side = -ny, nx
        for ring, col, n_, spread, size in ((0, smoke, 16, 76, 30), (1, fire, 12, 52, 23), (2, mix(WHITE, fire, cool), 7, 26, 15)):
            for i in range(n_):
                a = i * math.tau / n_ + k * (0.5 if ring % 2 else -0.4)
                u = math.cos(a) * spread * rise
                v = math.sin(a) * spread * 0.42 * rise + ring * 9 * rise
                d.circle(c, col, (tx + side[0] * u + nx * v, ty + side[1] * u + ny * v), int(size * (0.35 + 0.65 * rise)))
        if k < 0.55:                                                    # the flash
            glare = pg.Surface((w, h), pg.SRCALPHA)
            glare.fill((255, 250, 225, int(255 * (1 - k / 0.55))))
            c.blit(glare, (0, 0))
    bar = int(h * 0.075 * min(1.0, t / 0.4))
    c.fill((0, 0, 0), (0, 0, w, bar))
    c.fill((0, 0, 0), (0, h - bar, w, bar))
    r.fonts.text(c, "ORBITAL VIEW  -  %s" % g.pname, 12, PALE, (w // 2, bar // 2), "mc")
    if t > 1.0:
        r.fonts.text(c, "ACTION TO SKIP", 8, (130, 140, 165), (w - 90, h - bar // 2), "mc")
