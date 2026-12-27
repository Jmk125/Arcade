"""Fuel run art: the dispenser pad, the leaking tank, its trail and the allied ship."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

import field_art

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
STEEL = (119, 151, 168)
WHITE = (228, 255, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
ORANGE = (255, 130, 44)
HOT = (255, 80, 56)
LIME = (115, 254, 155)

_tanks = {}


def tank_sprite(angle, roll):
    """The tank seen from above, nose along +x, turned to its heading."""
    key = (int(round(math.degrees(angle) / 10)) % 36, roll)
    if key not in _tanks:
        s = pg.Surface((74, 60), pg.SRCALPHA)
        for x in (12, 46):
            for y in (3, 45):
                d.rect(s, INK, (x, y, 17, 12), 0, 4)
                for k in range(3):
                    d.line(s, STEEL, (x + 3 + (k * 5 + roll * 2) % 14, y + 2), (x + 3 + (k * 5 + roll * 2) % 14, y + 9), 2)
        d.rect(s, INK, (5, 9, 64, 42), 0, 19)
        d.rect(s, (214, 92, 36), (8, 12, 58, 36), 0, 16)
        d.rect(s, ORANGE, (8, 14, 58, 18), 0, 9)
        d.line(s, (255, 205, 130), (18, 18), (54, 18), 3)
        d.rect(s, (153, 57, 35), (17, 41, 40, 5))
        d.rect(s, (255, 240, 180), (26, 17, 13, 2))
        for u in (12, 58):
            ms.grille(s, u, 24, 6, 2)
        for x in (20, 52):
            d.rect(s, INK, (x, 12, 5, 36))
            d.line(s, STEEL, (x + 2, 13), (x + 2, 47), 2)
            ms.armor(s, x - 1, 26, 7, 8, STEEL)
        d.circle(s, INK, (37, 30), 9)
        ms.collar(s, 37, 30, 9, GOLD)
        d.circle(s, INK, (37, 30), 2)
        d.polygon(s, INK, [(68, 23), (73, 30), (68, 37)])
        _tanks[key] = pg.transform.rotate(s, -key[0] * 10)
    return _tanks[key]


def bar(r, s, x, y, frac, col, label):
    d.rect(s, INK, (x - 34, y - 5, 68, 11), 0, 3)
    d.rect(s, col, (x - 31, y - 2, int(62 * max(0.0, min(1.0, frac))), 5))
    r.fonts.text(s, label, 8, col, (x, y - 17), "mc")


def pad(r, s, x, y, t, waiting):
    d.rect(s, INK, (x - 46, y - 36, 92, 76), 0, 10)
    d.rect(s, RIM, (x - 42, y - 32, 84, 68), 0, 8)
    for i in range(8):
        d.rect(s, GOLD if i % 2 else INK, (x - 42 + i * 10.5, y + 28, 11, 8))
        d.rect(s, GOLD if i % 2 else INK, (x - 42 + i * 10.5, y - 32, 11, 8))
    d.circle(s, (38, 48, 66), (x, y), 24)
    d.circle(s, GOLD if waiting else STEEL, (x, y), 24, 2)
    # dispenser arm
    d.rect(s, INK, (x - 58, y - 46, 16, 58), 0, 3)
    d.rect(s, STEEL, (x - 55, y - 43, 10, 52))
    d.line(s, INK, (x - 50, y - 42), (x - 24, y - 42), 9)
    d.line(s, GOLD, (x - 50, y - 42), (x - 25, y - 42), 5)
    d.circle(s, LIME if int(t * 3) % 2 else (40, 110, 80), (x - 50, y - 50), 4)


def flame(s, x, y, t, seed, size=1.0):
    rng = random.Random(int(t * 14) * 53 + seed)
    for col, w, h in ((HOT, 11, 24), (ORANGE, 8, 17), (GOLD, 4, 10)):
        u, hh = x + rng.uniform(-4, 4), (h + rng.uniform(-5, 7)) * size
        d.polygon(s, col, [(u - w * size, y + 4), (u + rng.uniform(-4, 4), y - hh), (u + w * size, y + 4)])
        d.circle(s, col, (u, y + 3), w * size)


def draw(r, s, o, cx, cy, t):
    if o.done:
        return
    w, h = s.get_size()

    def on(u, v, m=60):
        return -m < u < w + m and -m < v < h + m

    # spilled fuel
    for i, (px, py, burn, _) in enumerate(o.puddles):
        u, v = px - cx, py - cy
        if not on(u, v):
            continue
        d.ellipse(s, (64, 40, 18), (u - 13, v - 8, 26, 17))
        d.ellipse(s, (158, 98, 28), (u - 9, v - 5, 17, 10))
        if burn is None and (int(t * 2) + i) % 5 == 0:
            d.circle(s, GOLD, (u - 3, v - 2), 2)
    px, py = o.pad[0] - cx, o.pad[1] - cy
    if on(px, py, 90):
        pad(r, s, px, py, t, o.phase in ("ready", "dry"))
    # where it's headed
    sx, sy = o.depot[0] - cx, o.depot[1] - cy
    if o.phase in ("ready", "push"):
        far = 0.0
        a = (o.x, o.y)
        nxt = 34.0
        for b in o.route[o.step:]:
            seg = math.dist(a, b)
            while seg and far + seg >= nxt and nxt < 260:
                f = (nxt - far) / seg
                u, v = a[0] + (b[0] - a[0]) * f - cx, a[1] + (b[1] - a[1]) * f - cy
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                bright = 0.45 + 0.55 * max(0, math.sin(t * 7 - nxt / 28))
                col = tuple(int(c * bright) for c in LIME)
                tip = (u + 7 * math.cos(ang), v + 7 * math.sin(ang))
                for side in (-1, 1):
                    d.line(s, col, tip, (u + 7 * math.cos(ang + side * 2.4), v + 7 * math.sin(ang + side * 2.4)), 3)
                nxt += 34
            far += seg
            a = b
        if on(sx, sy, 130):
            d.circle(s, LIME, (sx, sy), int(105 + 3 * math.sin(t * 5)), 2)
            r.fonts.text(s, "PUSH THE TANK HERE", 8, LIME, (sx, sy + 120), "mc")
    # the allied ship
    rise = o.clock * o.clock * 62 if o.phase == "launch" else 0
    if on(sx, sy, 180) or o.phase == "launch":
        d.ellipse(s, INK, (sx - 62, sy + 6, 124, 36))
        if o.phase == "launch":
            for k in range(14):
                rng = random.Random(int(t * 20) * 31 + k)
                reach = 20 + min(1.0, o.clock) * 90
                d.circle(s, (150, 140, 150), (sx + rng.uniform(-reach, reach), sy + 24 + rng.uniform(-9, 12)), rng.randint(5, 12))
            for side in (-28, 28):
                flame(s, sx + side, sy + 4 - rise, t, side, 1.7)
                d.line(s, ORANGE, (sx + side, sy + 6 - rise), (sx + side, sy + 6 - rise + min(46, rise)), 6)
        place(r, float("inf") if rise else sy - 36, field_art.ship, s, sx, sy - 36 - rise, t)
    if o.phase == "launch":
        return
    # hose
    x, y = o.x - cx, o.y - cy
    if o.phase in ("filling", "broken"):
        pts = [(x + (sx - x) * f, y + (sy - 26 - y) * f + math.sin(f * math.pi) * 26) for f in [i / 12 for i in range(13)]]
        d.lines(s, INK, False, pts, 11)
        d.lines(s, (90, 96, 112), False, pts, 6)
        if o.phase == "filling":
            for k in range(4):
                i = (t * 2.2 + k / 4) % 1 * 12
                a, b = pts[int(i)], pts[int(i) + 1]
                d.circle(s, GOLD, (a[0] + (b[0] - a[0]) * (i % 1), a[1] + (b[1] - a[1]) * (i % 1)), 4)
    # the tank
    if on(x, y):
        d.ellipse(s, INK, (x - 34, y + 6, 68, 26))
        sprite = tank_sprite(o.heading, int((o.x + o.y) / 5) % 7)
        if o.phase == "dry":
            sprite = sprite.copy()
            sprite.fill((90, 90, 90), special_flags=pg.BLEND_RGB_MULT)
        shake = math.sin(t * 40) * 1.2 if o.phase == "push" and o.pushing else 0
        place(r, y, s.blit, sprite, (x - sprite.get_width() // 2 + shake, y - sprite.get_height() // 2))
        if o.phase == "push":
            back = o.heading + math.pi
            for k in range(3):
                f = (t * 2.4 + k / 3) % 1
                d.circle(s, GOLD, (x + math.cos(back) * (28 + 12 * f), y + math.sin(back) * (28 + 12 * f) + 9 * f * f), 3 - 2 * f)
        if o.phase in ("push", "ready", "dry"):
            col = LIME if o.fuel > 55 else GOLD if o.fuel > 25 else HOT
            if o.fuel > 25 or int(t * 6) % 2 or o.phase == "dry":
                bar(r, s, x, y - 44, o.fuel / 100, col, "RAN DRY" if o.phase == "dry" else "FUEL %d%%" % math.ceil(o.fuel))
        if o.phase in ("hookup", "broken"):
            d.circle(s, GOLD, (x, y), int(44 + 3 * math.sin(t * 7)), 2)
            r.fonts.text(s, "HOLD ACTION", 8, GOLD, (x, y + 54), "mc")
            if o.hook > 0:
                bar(r, s, x, y - 44, o.hook / o.HOOK, CYAN, "HOOKING UP" if o.phase == "hookup" else "REPAIRING")
    if o.phase in ("filling", "broken"):
        bar(r, s, sx, sy - 116, o.fill / 100, CYAN, "FUEL %d%%" % o.fill)
        col = LIME if o.hull > 55 else GOLD if o.hull > 25 else HOT
        bar(r, s, sx, sy - 90, o.hull / 100, col, "HULL" if o.phase == "filling" else "DAMAGED")
        if o.hull < 50:
            for k in range(6):
                f = (t * 0.8 + k / 6) % 1
                d.circle(s, (120, 116, 128), (sx - 20 + k * 8 + math.sin(t * 3 + k) * 5, sy - 46 - f * 46), 3 + 7 * f)
    # fire on top of everything on the ground
    for i, (px, py, burn, _) in enumerate(o.puddles):
        if burn is not None and on(px - cx, py - cy):
            flame(s, px - cx, py - cy, t, i, min(1.0, burn))
