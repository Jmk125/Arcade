"""Meltdown art: the core, its gauges, the coolant tank and the control rods."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

import meltdown as M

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


def mix(a, b, f):
    return tuple(int(u + (v - u) * f) for u, v in zip(a, b))


def heat_colour(temp):
    if temp < M.COLD:
        return CYAN
    if temp <= M.HOT:
        return mix(LIME, GOLD, max(0.0, (temp - 55) / (M.HOT - 55)))
    return mix(GOLD, HOT, min(1.0, (temp - M.HOT) / 12))


def flask(s, x, y):
    d.rect(s, INK, (x - 9, y - 13, 18, 26), 0, 6)
    d.rect(s, CYAN, (x - 6, y - 8, 12, 18), 0, 4)
    d.rect(s, PALE, (x - 4, y - 16, 8, 6))
    d.line(s, WHITE, (x - 3, y - 5), (x - 3, y + 6), 2)


def core(s, o, x, y, t):
    running = o.phase == "run" and not o.done
    col = heat_colour(o.temp) if o.phase == "run" else RIM
    shake = random.uniform(-3, 3) if running and o.temp > 85 else 0
    x += shake
    d.ellipse(s, INK, (x - 92, y - 4, 184, 80))
    ms.plinth(s, x, y + 36, 184, 80)
    for side in (-1, 1):                                                # cooling stacks
        u = x + side * 66
        d.polygon(s, INK, [(u - 24, y + 24), (u - 15, y - 66), (u + 15, y - 66), (u + 24, y + 24)])
        d.polygon(s, STEEL, [(u - 20, y + 20), (u - 12, y - 62), (u + 12, y - 62), (u + 20, y + 20)])
        d.ellipse(s, INK, (u - 16, y - 72, 32, 14))
        d.ellipse(s, ms.DARK, (u - 11, y - 69, 22, 7))
        d.line(s, PALE, (u - 9, y - 56), (u - 16, y + 16), 3)
        for j in range(3):
            ms.armor(s, u - 13 - j*2, y - 49 + j*27, 26 + j*4, 8, RIM)
        ms.grille(s, u - 9, y - 38, 18, 3)
        hot = o.temp > M.HOT and running
        if running or o.hiss > 0:
            for k in range(5):
                f = (t * (1.6 if hot else 0.6) + k / 5 + side * 0.13) % 1
                d.circle(s, (240, 244, 250) if o.hiss > 0 or not hot else (150, 110, 110),
                         (u + math.sin(t * 2 + k) * 6, y - 70 - f * 70), 5 + f * 13)
    d.rect(s, INK, (x - 46, y - 92, 92, 128), 0, 24)                    # the vessel
    d.rect(s, STEEL, (x - 41, y - 87, 82, 118), 0, 20)
    d.rect(s, INK, (x - 25, y - 70, 50, 80), 0, 14)
    for side in (-1, 1):
        ms.grille(s, x + side*33 - 6, y - 55, 12, 10)
    for i in range(5):
        d.rect(s, ms.DARK, (x-16, y-58+i*14, 32, 6))
    if o.phase == "run" or o.done:
        d.rect(s, mix(INK, col, 0.55), (x - 21, y - 66, 42, 72), 0, 11)
        beat = 1 + math.sin(t * (3 + o.temp / 9)) * 0.18
        d.circle(s, col, (x, y - 30), 15 * beat)
        d.circle(s, WHITE, (x, y - 30), 7 * beat)
        for k in range(3):
            a = t * (2 + o.temp / 30) + k * math.tau / 3
            d.circle(s, col, (x + math.cos(a) * 17, y - 30 + math.sin(a) * 30), 4)
    for v in (-78, 18):
        d.rect(s, INK, (x - 44, y + v, 88, 11), 0, 4)
        for i in range(8):
            d.rect(s, GOLD if i % 2 else RIM, (x - 40 + i * 10, y + v + 2, 10, 7))
    d.circle(s, HOT if int(t * (8 if o.temp > M.HOT else 2)) % 2 else (100, 40, 40), (x, y - 98), 7)
    if o.phase == "off":
        d.rect(s, INK, (x - 26, y + 34, 52, 26), 0, 6)
        d.rect(s, LIME if int(t * 3) % 2 else (50, 110, 80), (x - 20, y + 39, 40, 14), 0, 4)


def rod(r, s, o, i, x, y, core_x, core_y, t):
    up = o.up[i]
    d.line(s, INK, (x, y + 10), (core_x, core_y + 34), 8)
    d.line(s, HOT if up and int(t * 6) % 2 else RIM, (x, y + 10), (core_x, core_y + 34), 3)
    d.ellipse(s, INK, (x - 30, y - 2, 60, 30))
    d.ellipse(s, RIM, (x - 24, y + 1, 48, 22))
    rise = 44 * (1 - o.push[i]) if up else 0
    d.rect(s, INK, (x - 10, y - rise - 4, 20, rise + 18), 0, 5)
    if up:
        d.rect(s, mix(LIME, HOT, 0.5 + 0.5 * math.sin(t * 8)), (x - 6, y - rise, 12, rise + 8), 0, 3)
    d.rect(s, INK, (x - 16, y - rise - 14, 32, 14), 0, 5)
    d.rect(s, HOT if up else STEEL, (x - 12, y - rise - 11, 24, 8), 0, 3)
    if up:
        r.fonts.text(s, "PUSH DOWN", 8, HOT, (x, y + 40), "mc")


def tank(r, s, o, x, y, t):
    d.ellipse(s, INK, (x - 40, y + 6, 80, 30))
    d.rect(s, INK, (x - 30, y - 62, 60, 86), 0, 18)
    d.rect(s, (60, 130, 170), (x - 26, y - 58, 52, 78), 0, 15)
    d.rect(s, CYAN, (x - 26, y - 34, 52, 54), 0, 15)
    for k in range(4):
        f = (t * 0.7 + k / 4) % 1
        d.circle(s, WHITE, (x - 14 + k * 9, y + 12 - f * 40), 2)
    d.rect(s, PALE, (x - 30, y - 24, 60, 7))
    flask(s, x + 36, y + 8)
    r.fonts.text(s, "COOLANT", 8, CYAN, (x, y - 74), "mc")


def meter(r, s, o, x, y):
    """Temperature above, charge below."""
    w = 220
    left = x - w / 2
    d.rect(s, INK, (left - 8, y - 16, w + 16, 62), 0, 9)
    d.rect(s, (44, 90, 120), (left, y, w * M.COLD / 100, 14))
    d.rect(s, (40, 120, 76), (left + w * M.COLD / 100, y, w * (M.HOT - M.COLD) / 100, 14))
    d.rect(s, (130, 48, 44), (left + w * M.HOT / 100, y, w * (100 - M.HOT) / 100, 14))
    u = left + w * min(100, o.temp) / 100
    d.line(s, INK, (u, y - 5), (u, y + 19), 7)
    d.line(s, WHITE, (u, y - 4), (u, y + 18), 3)
    col = heat_colour(o.temp)
    word = "FULL POWER" if o.done else "TOO COLD" if o.temp < M.COLD else "CHARGING" if o.temp <= M.HOT else "TOO HOT!"
    r.fonts.text(s, "%d DEG  %s" % (o.temp, word), 8, col, (x, y - 8), "mc")
    d.rect(s, RIM, (left, y + 24, w, 14), 0, 4)
    d.rect(s, GOLD, (left, y + 24, int(w * o.charge), 14), 0, 4)
    r.fonts.text(s, "CHARGE %d%%" % (100 * o.charge), 8, WHITE, (x, y + 31), "mc")


def draw(r, s, o, cx, cy, t):
    x, y = o.x - cx, o.y - cy
    w, h = s.get_size()
    if not (-520 < x < w + 520 and -520 < y < h + 520):
        return
    if o.phase == "run" and not o.done:
        for i, (u, v) in enumerate(o.rods):
            rod(r, s, o, i, u - cx, v - cy, x, y, t)
        tank(r, s, o, o.tank[0] - cx, o.tank[1] - cy, t)
    place(r, y, _vessel, r, s, o, x, y, t)


def _vessel(r, s, o, x, y, t):
    core(s, o, x, y, t)
    if o.blast > 0:
        k = 1 - o.blast / 1.6
        for i, col in enumerate((WHITE, CYAN if o.done else HOT, GOLD)):
            d.circle(s, col, (x, y - 30), max(8, 430 * k - i * 26), max(1, int(14 * (1 - k))))
    if (o.phase == "run" and not o.done) or (o.done and o.blast > 0):   # hold on 100% at the end
        meter(r, s, o, x, y - 168)
    elif o.phase == "off" and not o.done:
        r.fonts.text(s, "START THE REACTOR", 8, LIME, (x, y + 80), "mc")
