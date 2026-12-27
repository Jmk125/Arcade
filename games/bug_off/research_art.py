"""Field research art: the shuttle, the scientists, their specimens and scanners."""
from world_depth import place
import math
import pygame as pg
import mission_style as ms

import field_art
import research

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
WHITE = (240, 250, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
HOT = (255, 80, 56)
LIME = (115, 254, 155)
HAIR = ((120, 74, 44), (238, 206, 110), (60, 52, 70))


def shuttle(s, x, y, lift, t):
    spread = max(10, 80 - lift * 0.15)
    d.ellipse(s, INK, (x - spread, y + 14, spread * 2, spread * 0.45), 0 if lift < 40 else 3)
    field_art.ship(s, x, y - lift, t, lift > 2)
    for side in (-1, 1):
        u, v = x + side*34, y - lift
        ms.armor(s, u-7, v-9, 14, 20, RIM)
        ms.grille(s, u-5, v-6, 10, 2)
        d.rect(s, CYAN, (u-4, v+6, 8, 3))


def scientist(s, x, y, i, t, moving, down):
    if down:
        d.ellipse(s, INK, (x - 17, y - 6, 34, 18))
        d.ellipse(s, WHITE, (x - 14, y - 4, 22, 13))
        d.circle(s, (238, 190, 150), (x + 11, y + 1), 6)
        return
    bob = math.sin(t * 11 + i) * 2 if moving else 0
    d.ellipse(s, INK, (x - 10, y + 7, 20, 8))
    d.rect(s, INK, (x - 9, y - 7 + bob, 18, 22), 0, 6)
    d.rect(s, WHITE, (x - 7, y - 5 + bob, 14, 17), 0, 4)          # lab coat
    d.line(s, RIM, (x, y - 4 + bob), (x, y + 11 + bob), 1)
    for side in (-1, 1):
        d.rect(s, (156, 187, 203), (x+side*6-1, y+bob, 3, 10))
    d.rect(s, INK, (x+1, y+bob, 5, 6))
    d.rect(s, CYAN, (x+2, y+1+bob, 3, 3))
    d.circle(s, INK, (x, y - 12 + bob), 9)
    d.circle(s, (238, 190, 150), (x, y - 11 + bob), 7)
    d.ellipse(s, HAIR[i], (x - 8, y - 21 + bob, 16, 9))
    for side in (-3, 3):
        d.rect(s, INK, (x+side-3, y-13+bob, 6, 5))
        d.rect(s, CYAN, (x+side-2, y-12+bob, 4, 2))
        d.rect(s, WHITE, (x+side-2, y-12+bob, 1, 2))


def console(r, s, x, y, t, waiting):
    d.ellipse(s, INK, (x - 34, y + 6, 68, 26))
    d.rect(s, INK, (x - 26, y - 34, 52, 56), 0, 8)
    d.rect(s, RIM, (x - 23, y - 31, 46, 50), 0, 6)
    d.rect(s, (16, 60, 56), (x - 18, y - 27, 36, 22))
    if waiting:
        f = (t * 0.8) % 1
        d.circle(s, LIME, (x, y - 16), 3 + 9 * f, 1)
        r.fonts.text(s, "CALL SCIENCE SHUTTLE", 8, LIME, (x, y + 44), "mc")
    d.line(s, INK, (x + 14, y - 34), (x + 14, y - 52), 3)
    d.circle(s, HOT if int(t * 3) % 2 else RIM, (x + 14, y - 54), 4)


def bubble(r, s, x, y, text, col):
    wide = len(text) * 8 + 16
    d.rect(s, INK, (x - wide / 2, y - 12, wide, 22), 0, 8)
    d.rect(s, col, (x - wide / 2, y - 12, wide, 22), 2, 8)
    d.polygon(s, col, [(x - 5, y + 9), (x + 5, y + 9), (x, y + 17)])
    r.fonts.text(s, text, 8, WHITE, (x, y - 1), "mc")


def draw(r, s, o, cx, cy, t):
    g = o.g
    x, y = o.x - cx, o.y - cy
    px, py = o.pad[0] - cx, o.pad[1] - cy
    ex, ey = g.ex[0] - cx, g.ex[1] - cy
    if o.done:
        console(r, s, x, y, t, False)
        return
    console(r, s, x, y, t, o.phase == "call")
    if o.phase == "landing":
        k = min(1.0, o.clock / o.LANDING)
        place(r, float("inf"), shuttle, s, px, py, (1 - k) ** 2 * 430, t)
    elif o.phase in ("request", "scan"):
        place(r, py, shuttle, s, px, py, 0, t)
    elif o.phase == "escort":
        place(r, ey - 6, shuttle, s, ex, ey - 6, 0, t)
        r.fonts.text(s, "BRING THEM ABOARD  %d/3" % len(o.aboard), 8, LIME, (ex, ey + 58), "mc")
    elif o.phase == "takeoff":
        place(r, float("inf"), shuttle, s, ex, ey - 6, (o.clock / o.TAKEOFF) ** 2 * 500, t)
    if o.phase == "request" and not o.target.dead:
        u, v = o.target.x - cx, o.target.y - cy
        rad = o.target.r + 10 + math.sin(t * 6) * 3
        d.circle(s, GOLD, (u, v), rad, 2)
        d.polygon(s, INK, [(u - 11, v - rad - 20), (u + 11, v - rad - 20), (u, v - rad - 3)])
        d.polygon(s, GOLD, [(u - 7, v - rad - 18), (u + 7, v - rad - 18), (u, v - rad - 7)])
        r.fonts.text(s, "SPECIMEN", 8, GOLD, (u, v - rad - 28), "mc")
    if o.phase == "scan":
        u, v = o.sample[0] - cx, o.sample[1] - cy
        rad = research.SPECIMENS[o.current][0] == "brute" and 26 or 17
        d.ellipse(s, INK, (u - rad, v - rad * 0.6, rad * 2, rad * 1.2))
        d.ellipse(s, (120, 70, 140), (u - rad + 3, v - rad * 0.6 + 3, rad * 2 - 6, rad * 1.2 - 6))
        d.ellipse(s, CYAN, (u - rad - 4, v - rad * 0.6 - 3, rad * 2 + 8, rad * 1.2 + 6), 2)
        i = o.current
        if not o.down[i] and math.dist(o.sites[i], o.sample) < 40:
            a, b = o.sites[i][0] - cx, o.sites[i][1] - cy - 6
            sweep = math.sin(t * 5) * rad
            d.line(s, CYAN, (a, b), (u + sweep, v - 6), 2)
            d.line(s, CYAN, (a, b), (u + sweep, v + 6), 2)
            for k in range(3):                                  # the notes piling up
                f = (t * 0.7 + k / 3) % 1
                d.rect(s, WHITE, (a + 10 + f * 14, b - 14 - f * 28, 7, 9))
                d.line(s, RIM, (a + 11 + f * 14, b - 11 - f * 28), (a + 15 + f * 14, b - 11 - f * 28), 1)
        d.rect(s, INK, (u - 34, v + rad + 4, 68, 11), 0, 3)
        d.rect(s, CYAN, (u - 31, v + rad + 7, int(62 * min(1, o.scan)), 5))
    if not (o.out()):
        return
    for i in range(3):
        if i in o.aboard:
            continue
        u, v = o.sites[i][0] - cx, o.sites[i][1] - cy
        place(r, v, scientist, s, u, v, i, t, not (o.phase == "scan" and i == o.current), o.down[i])
        if o.health[i] < 100 or o.down[i]:
            col = LIME if o.health[i] > 50 else GOLD if o.health[i] > 25 else HOT
            d.rect(s, INK, (u - 17, v - 30, 34, 7))
            d.rect(s, col, (u - 15, v - 28, int(30 * o.health[i] / 100), 3))
        if o.down[i]:
            r.fonts.text(s, "HELP!", 8, HOT, (u, v - 40), "mc")
            if o.progress[i]:
                d.rect(s, INK, (u - 20, v + 16, 40, 8))
                d.rect(s, LIME, (u - 18, v + 18, int(36 * o.progress[i]), 4))
        elif o.phase == "request" and i == o.current:
            bubble(r, s, u, v - 48, "I NEED A " + research.SPECIMENS[i][1], GOLD)
