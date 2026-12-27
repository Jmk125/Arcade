"""The timing line shown to whoever is arming a charge."""
import pygame as pg
import mission_style as ms

import arming

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
RED = (120, 44, 46)
WHITE = (240, 255, 255)
GOLD = (255, 188, 74)
HOT = (255, 80, 56)
LIME = (115, 254, 155)


def panel(r, s, o, p):
    i = o.job(p)
    if i is None:
        return
    stage = o.workers[i][1]
    half = arming.STAGES[stage][0]
    w, h = 340, 92
    x, y = (s.get_width() - w) // 2, s.get_height() - h - 74
    flash = o.flash.get(i, 0.0)
    edge = LIME if flash > 0 else HOT if flash < 0 else GOLD
    d.rect(s, INK, (x, y, w, h), 0, 10)
    ms.armor(s, x + 2, y + 2, w - 4, h - 4, (31, 47, 69), 9)
    for side in (x + 14, x + w - 41):
        for j in range(3):
            d.line(s, edge, (side+j*9, y+19), (side+j*9+5, y+10), 4)
    r.fonts.text(s, "ARMING CHARGE  -  STEP %d OF %d" % (stage + 1, len(arming.STAGES)), 8, edge, (x + w / 2, y + 15), "mc")
    bar, wide = x + 20, w - 40
    d.rect(s, INK, (bar-5, y+30, wide+10, 26))
    for tick in range(31):
        d.rect(s, ms.ICE, (bar+tick*10, y+56, 1, 6 if tick%5==0 else 3))
    d.rect(s, RED, (bar, y + 34, wide, 18), 0, 5)
    d.rect(s, LIME, (bar + wide * (0.5 - half), y + 34, wide * half * 2, 18))
    d.line(s, INK, (bar + wide / 2, y + 34), (bar + wide / 2, y + 51), 2)
    u = bar + wide * o.marker(i)
    d.line(s, INK, (u, y + 27), (u, y + 59), 9)
    d.line(s, WHITE, (u, y + 28), (u, y + 58), 5)
    d.polygon(s, edge, [(u-7, y+23), (u+7, y+23), (u, y+31)])
    for k in range(len(arming.STAGES)):
        d.circle(s, LIME if k < stage else RIM, (x + 20 + k * 18, y + 75), 6)
    r.fonts.text(s, "PRESS FIRE IN THE GREEN", 8, WHITE, (x + w / 2 + 34, y + 75), "mc")
