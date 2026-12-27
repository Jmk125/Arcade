"""Satellite Lock art: the big dishes, the sky tracking screen and the orbital laser."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

import satlock

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
STEEL = (119, 151, 168)
PALE = (188, 212, 222)
WHITE = (240, 255, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
HOT = (255, 80, 56)
LIME = (115, 254, 155)
VIOLET = (210, 159, 255)


def beamline(s, a, b, w, col):
    d.line(s, INK, a, b, w + 5)
    d.line(s, col, a, b, w)


def dish(s, x, y, aim, t, manned, lamps):
    """A lattice tower with a great bowl that swings to follow the crosshair."""
    ax, ay = aim
    d.ellipse(s, INK, (x - 58, y + 6, 116, 44))
    ms.plinth(s, x, y + 28, 116, 44)
    for side in (-1, 1):
        beamline(s, (x + side * 38, y + 26), (x + side * 10, y - 46), 7, STEEL)
    for k in range(3):
        v = y + 14 - k * 20
        w = 33 - k * 8
        beamline(s, (x - w, v), (x + w, v - 14), 3, RIM)
        beamline(s, (x + w, v), (x - w, v - 14), 3, RIM)
    d.rect(s, INK, (x - 18, y - 60, 36, 20), 0, 6)
    d.rect(s, GOLD, (x - 15, y - 57, 30, 14), 0, 5)
    # the bowl: it leans toward the aim, and opens up as it tips toward the sky
    bx, by = x + ax * 26, y - 92 + ay * 14
    tall = 52 + (ay + 1) * 13
    beamline(s, (x, y - 54), (bx, by + tall * 0.3), 11, PALE)
    lean = -ax * 28
    bowl = pg.Surface((132, 132), pg.SRCALPHA)
    cx, cy = 66, 66
    d.ellipse(bowl, INK, (cx - 62, cy - tall / 2 - 4, 124, tall + 8))
    d.ellipse(bowl, STEEL, (cx - 58, cy - tall / 2, 116, tall))
    d.ellipse(bowl, PALE, (cx - 52 + ax * 5, cy - tall / 2 + 4 - ay * 2, 104, tall - 12))
    d.ellipse(bowl, (146, 176, 196), (cx - 36 + ax * 10, cy - tall / 2 + 11 - ay * 4, 72, tall - 27))
    for k in range(8):
        a = k * math.tau / 8
        d.line(bowl, STEEL, (cx, cy), (cx + math.cos(a) * 55, cy + math.sin(a) * (tall / 2 - 3)), 2)
    for radius in (18, 42):
        h = radius * tall / 116
        d.ellipse(bowl, STEEL, (cx-radius, cy-h, radius*2, h*2), 1)
    d.arc(bowl, (236, 255, 255), (cx-56, cy-tall/2+2, 112, tall-4), .6, 2.8, 3)
    ms.collar(bowl, cx, cy, 10)
    bowl = pg.transform.rotate(bowl, lean)
    s.blit(bowl, (bx - bowl.get_width() / 2, by - bowl.get_height() / 2))
    # feed horn out in front of the bowl
    fx, fy = bx + ax * 30, by - 34 + ay * 16
    for dx in (-44, 0, 44):
        d.line(s, INK, (bx + dx, by + (tall * 0.34 if not dx else 0)), (fx, fy), 4)
        d.line(s, PALE, (bx + dx, by + (tall * 0.34 if not dx else 0)), (fx, fy), 2)
    d.circle(s, INK, (fx, fy), 9)
    d.circle(s, HOT if int(t * 4) % 2 else (130, 50, 60), (fx, fy), 6)
    if manned:
        for k in range(4):
            f = (t * 1.5 + k / 4) % 1
            d.circle(s, VIOLET, (fx + ax * 70 * f, fy - 110 * f), 6 + 16 * f, 2)
    for i in range(satlock.LOCKS):
        d.circle(s, INK, (x - 16 + i * 16, y + 34), 7)
        d.circle(s, LIME if i < lamps else (70, 54, 58), (x - 16 + i * 16, y + 34), 5)


def bird(s, x, y, t, real, scale=1.0):
    spin = math.sin(t * 2.3) * 0.25
    ux, uy = math.cos(spin), math.sin(spin)
    for side in (-1, 1):
        px, py = x + ux * side * 17 * scale, y + uy * side * 17 * scale
        d.line(s, INK, (x, y), (px, py), 3)
        d.line(s, (70, 110, 200), (px - ux * 8 * scale, py - uy * 8 * scale), (px + ux * 8 * scale, py + uy * 8 * scale), int(10 * scale))
        d.line(s, (150, 190, 255), (px - uy * 4, py + ux * 4), (px + uy * 4, py - ux * 4), 1)
    d.circle(s, INK, (x, y), int(8 * scale))
    d.circle(s, GOLD, (x, y), int(6 * scale))
    d.circle(s, WHITE if int(t * 5) % 2 else HOT, (x, y - 9 * scale), 2)
    if real:                                            # only the true one is transmitting
        f = (t * 1.3) % 1
        d.circle(s, LIME, (x, y), 9 + 20 * f, 1)


def screen(r, s, o, p, t):
    """The dish operator's view of the night sky."""
    w, h = 396, 272
    left, top = (s.get_width() - w) // 2, s.get_height() - h - 86
    sky = pg.Surface((w, h))
    sky.fill((9, 10, 34))
    rng = random.Random(21)
    for i in range(110):
        x, y = rng.randrange(w), rng.randrange(h - 30)
        d.circle(sky, (110, 120, 170) if (i + int(t * 3)) % 9 else WHITE, (x, y), 1)
    d.ellipse(sky, (30, 22, 56), (-120, h - 34, w + 240, 150))
    d.ellipse(sky, (110, 90, 170), (-120, h - 34, w + 240, 150), 2)

    def at(u, v):
        return w / 2 + u * (w / 2 - 30), h / 2 - 6 + v * (h / 2 - 46)

    for i, (u, v) in enumerate(o.decoys()):
        bird(sky, *at(u, v), t + i * 2.1, False)
    sx, sy = at(*o.satellite())
    bird(sky, sx, sy, t, True)
    if o.locked >= 1:                                   # clouds to lose it behind
        for k in range(2 + o.locked):
            x = ((t * (24 + k * 7) + k * 137) % (w + 160)) - 80
            y = 46 + (k * 53) % (h - 110)
            for i in range(5):
                d.ellipse(sky, (44, 42, 78), (x + i * 17 - 40, y - 12 + (i % 2) * 8, 46, 26))
    cur = o.cursor.get(p.i, [0, 0])
    cx, cy = at(*cur)
    on = o.on_target(p)
    col = LIME if on else CYAN
    d.circle(sky, col, (cx, cy), 27, 2)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.line(sky, col, (cx + dx * 17, cy + dy * 17), (cx + dx * 38, cy + dy * 38), 2)
    if o.progress > 0:
        d.arc(sky, LIME, (cx - 34, cy - 34, 68, 68), math.pi / 2, math.pi / 2 + math.tau * min(1.0, o.progress), 5)
    r.fonts.text(sky, "SATELLITE %d OF %d" % (min(o.locked + 1, satlock.LOCKS), satlock.LOCKS), 8, VIOLET, (10, 12), "tl")
    for i in range(satlock.LOCKS):
        d.circle(sky, LIME if i < o.locked else RIM, (w - 58 + i * 20, 16), 6)
    r.fonts.text(sky, "TRACKING" if on else "STEER WITH MOVE  -  ACTION LEAVES", 8, col, (w / 2, h - 14), "mc")
    if o.flash > 0:
        r.fonts.text(sky, "LOCKED!", 24, LIME, (w / 2, h / 2), "mc")
    d.rect(s, INK, (left - 6, top - 6, w + 12, h + 12), 0, 12)
    s.blit(sky, (left, top))
    d.rect(s, LIME if on else VIOLET, (left - 6, top - 6, w + 12, h + 12), 3, 12)


def draw(r, s, o, cx, cy, t):
    w, h = s.get_size()
    x, y = o.x - cx, o.y - cy
    if -460 < x < w + 460 and -460 < y < h + 460:
        d.line(s, INK, (x - 150, y + 24), (x + 150, y + 24), 9)
        d.line(s, VIOLET if o.locked else RIM, (x - 150, y + 24), (x + 150, y + 24), 3)
        lamps = satlock.LOCKS if o.done else o.locked
        for i, (u, v) in enumerate(o.sites):
            place(r, v - cy, dish, s, u - cx, v - cy, o.aim[i], t, i in o.riders, lamps)
            if o.phase == "track" and i not in o.riders and not o.done:
                r.fonts.text(s, "MAN THE DISH", 8, VIOLET, (u - cx, v - cy + 58), "mc")
        if o.phase == "track" and o.progress > 0 and not o.done:
            d.rect(s, INK, (x - 42, y + 36, 84, 11), 0, 3)
            d.rect(s, LIME, (x - 39, y + 39, int(78 * o.progress), 5))
    # scorched ground, then the beam itself
    for px, py, age in o.trail:
        u, v = px - cx, py - cy
        if -80 < u < w + 80 and -80 < v < h + 80:
            d.ellipse(s, (20, 14, 20), (u - 32, v - 18, 64, 36))
            if age < 1.2:
                d.ellipse(s, (255, 140, 60), (u - 20 * (1.2 - age), v - 11 * (1.2 - age), 40 * (1.2 - age), 22 * (1.2 - age)))
    if o.phase != "laser" or o.done:
        return
    u, v = o.spot[0] - cx, o.spot[1] - cy
    rng = random.Random(int(t * 30))
    wide = 34 + math.sin(t * 40) * 5
    for col, extra in ((VIOLET, 30), ((170, 246, 255), 10), (WHITE, -14)):
        d.line(s, col, (u, -40), (u, v), int(wide + extra))
    for k in range(3):
        f = (t * 2.2 + k / 3) % 1
        d.ellipse(s, CYAN, (u - o.BURN * f - 20, v - (o.BURN * f + 20) * 0.55, (o.BURN * f + 20) * 2, (o.BURN * f + 20) * 1.1), 3)
    d.ellipse(s, WHITE, (u - 34, v - 18, 68, 36))
    for _ in range(26):
        a, far = rng.uniform(0, math.tau), rng.uniform(20, o.BURN + 14)
        end = u + math.cos(a) * far, v + math.sin(a) * far * 0.6 - rng.uniform(0, 26)
        d.line(s, rng.choice((GOLD, WHITE, CYAN)), (u, v), end, 2)
    r.fonts.text(s, "STEER THE LASER  %ds" % math.ceil(o.left), 8, WHITE, (u, v + 56), "mc")
