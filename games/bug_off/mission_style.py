"""Small hard-surface details for field equipment, in world pixels."""
import math
from pygame import draw as d

INK = (10, 16, 31)
DARK = (30, 46, 65)
STEEL = (91, 125, 149)
ICE = (183, 221, 227)
GOLD = (255, 179, 56)


def armor(s, x, y, w, h, col, cut=5):
    """Inset bevel with a top-left light source. Coordinates are the upper left."""
    x, y, w, h = map(round, (x, y, w, h))
    a, b = x + w - 1, y + h - 1
    k = min(cut, w // 3, h // 3)
    pts = [(x, y+k), (x+k, y), (a-k, y), (a, y+k),
           (a, b-k), (a-k, b), (x+k, b), (x, b-k)]
    light = tuple(min(255, c + 52) for c in col[:3])
    shade = tuple(c * 3 // 5 for c in col[:3])
    d.polygon(s, col, pts)
    d.lines(s, shade, False, pts[3:], 3 if h >= 14 else 1)
    d.lines(s, light, False, pts[:3], 2 if h >= 12 else 1)
    if w >= 34 and h >= 22:
        for u in (x+5, a-5):
            for v in (y+5, b-5):
                d.rect(s, INK, (u-1, v-1, 4, 4))
                d.rect(s, ICE, (u-1, v-1, 2, 2))


def grille(s, x, y, w, rows):
    d.rect(s, INK, (x, y, w, rows*5+2))
    for i in range(rows):
        d.rect(s, STEEL, (x+2, y+2+i*5, w-4, 2))


def plinth(s, x, y, w, h):
    """Recessed turntable, segmented rim and yellow alignment marks."""
    for inset, color in ((3, STEEL), (6, DARK), (10, INK), (13, (43, 62, 81))):
        d.ellipse(s, color, (x-w/2+inset, y-h/2+inset, w-2*inset, h-2*inset))
    for i in range(16):
        a = math.tau*i/16
        u, v = math.cos(a), math.sin(a)
        d.line(s, GOLD if i % 4 == 0 else INK,
               (x+u*(w/2-3), y+v*(h/2-3)), (x+u*(w/2-10), y+v*(h/2-10)), 3)


def collar(s, x, y, radius, color=STEEL):
    d.circle(s, INK, (x, y), radius)
    d.circle(s, color, (x, y), radius-2)
    d.arc(s, ICE, (x-radius+2, y-radius+2, radius*2-4, radius*2-4), .6, 2.9, 2)
    d.circle(s, DARK, (x, y), radius//2)
