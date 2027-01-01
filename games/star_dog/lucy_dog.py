"""Lucy as a real dog for the living-room ending: curled on the cushion, chin over her paws.

x right, y up, z away from the camera, so her face points down -z.
"""
import math
from functools import lru_cache
import view
from ship_model import loft

# She is basically white: pale tan only on the ears and a wash over the head.
COAT, COAT_LIGHT, COAT_SHADE = (238, 231, 214), (250, 246, 234), (222, 209, 184)
EAR, EAR_SHADE, CREAM = (218, 184, 136), (196, 160, 114), (255, 253, 244)
NOSE, EYE, IRIS, WHITE = (36, 27, 32), (30, 18, 24), (92, 52, 32), (255, 253, 240)
PINK, GOLD = (255, 92, 146), (255, 204, 72)
HEAD = (11, 3, -10)                       # middle of the skull, for close-ups
SIDES = 12


def _ring(centre, a, b, axis):
    x, y, z = centre
    out = []
    for i in range(SIDES):
        c, s = math.cos(i * math.tau / SIDES), math.sin(i * math.tau / SIDES)
        out.append({"x": (x, y + a * s, z + b * c), "y": (x + a * c, y, z + b * s),
                    "z": (x + a * c, y + b * s, z)}[axis])
    return out


def tube(path, colours, axis):
    """path: (centre, radius, radius) rings; colours: one, or one per segment."""
    if not isinstance(colours, list):
        colours = [colours] * (len(path) - 1)
    return loft([_ring(c, a, b, axis) for c, a, b in path], colours)


def ball(x, y, z, rx, ry, rz, colour):
    steps = ((-1, .05), (-.82, .57), (-.45, .89), (0, 1), (.45, .89), (.82, .57), (1, .05))
    return tube([((x, y, z + u * rz), rx * r, ry * r) for u, r in steps], colour, "z")


def _eyes(state):
    m = []
    for side in (-1, 1):
        x = 11 + side * 4.1
        if state == "asleep":
            for dx, dy in ((-1.5, .35), (-.5, -.25), (.5, -.25), (1.5, .35)):
                m += ball(x + dx, 4.3 + dy, -17.7, .75, .38, .5, EYE)
        else:
            wide = state == "scared"
            m += ball(x, 4.5, -17.0, 2.3, 2.7 if wide else 2.2, 1.0, WHITE)
            size = .85 if wide else 1.5
            m += ball(x, 4.4, -18.0, size, size * 1.1, .6, IRIS)
            m += ball(x, 4.4, -18.45, size * .6, size * .7, .35, EYE)
            m += ball(x - size * .4, 4.4 + size * .5, -18.8, .4, .4, .2, WHITE)
        lift = 8.6 if state == "scared" else 7.5
        m += ball(x + side * .2, lift, -16.2, 1.9, .55, .7, COAT_SHADE)
    return m


@lru_cache(None)
def dog(state):
    """state: "asleep", "awake" or "scared"."""
    # loaf-shaped body running left from the chest
    m = tube([((-25, -2, 0), .6, .6), ((-22, -1, 0), 6.5, 7), ((-16, 0, 0), 9, 8.5), ((-8, -1, 0), 7.8, 7.5),
              ((0, 0, 0), 9, 7.5), ((6, 0, 0), 6, 5.5), ((9, 0, 0), .8, .8)],
             [COAT, COAT, COAT, COAT, COAT_LIGHT, COAT_LIGHT], "x")
    m += ball(-17, -2.5, -5.5, 8, 7, 4.5, COAT_SHADE)                                  # haunch
    m += tube([((-19, -8, -9), 1.4, 2), ((-10, -8.4, -10), 1.9, 2.4)], COAT_LIGHT, "x")
    m += ball(-9, -8.3, -10.2, 2.9, 2.1, 2.7, CREAM)
    m += ball(3, -2, -5, 6.5, 7.5, 5, CREAM)                                           # chest
    for z, end in ((-7.5, 20), (-13, 23)):                                             # front legs, stretched out
        m += tube([((1, -6, z), 2.6, 2.6), ((12, -7.6, z - 1), 2.1, 2.3), ((end - 1.5, -8, z - 1), 2.0, 2.2)],
                  [COAT, COAT_LIGHT], "x")
        m += ball(end - .5, -8, z - 1.3, 3.2, 2.5, 2.9, CREAM)                         # round paw
    tail = [(-23, -4, -1), (-25, -7, -6), (-21, -8.5, -11), (-15, -8.5, -13), (-10, -8.6, -13)]
    for i, (a, b) in enumerate(zip(tail, tail[1:])):
        m += tube([(a, 2.1 - i * .2, 2.1 - i * .2), (b, 1.9 - i * .2, 1.9 - i * .2)], CREAM if i == 3 else COAT_LIGHT, "x")
    # collar and tag, under the chin
    m += tube([((10.5, -6.4, -9), 6.4, 6.2), ((10.5, -4.4, -9), 6.6, 6.4)], PINK, "y")
    m += ball(11, -7.2, -15.6, 1.5, 1.6, .8, GOLD)
    # head
    hx, hy, hz = HEAD
    m += ball(hx, hy, hz, 9.4, 9.2, 8, COAT)
    m += ball(hx, hy + 4.5, hz - 2.5, 6, 4.6, 5, COAT_LIGHT)
    m += tube([((11, .4, -14), 5.6, 4.4), ((11, 0, -19), 4.6, 3.5), ((11, -.1, -21.3), 3.2, 2.4),
               ((11, -.2, -22), .8, .6)], CREAM, "z")
    m += ball(11, 1.6, -21.9, 2.1, 1.45, 1.2, NOSE)
    m += ball(11, -.3, -22.1, .3, 1.1, .3, NOSE)
    if state == "scared":
        m += ball(11, -2.4, -21, 1.6, 1.5, .8, NOSE)
    else:
        for side in (-1, 1):
            m += ball(11 + side * .9, -1.5, -22.0, 1.0, .32, .3, NOSE)
    # her wiry beard: soft clumps either side of the chin, and shaggy brows
    for side in (-1, 1):
        for dx, y, rx, ry in ((3.7, -1.5, 1.7, 2.0), (2.1, -2.8, 1.5, 1.8)):
            m += ball(11 + side * dx, y, -18.6, rx, ry, 1.3, CREAM)
        high = 8.7 if state == "scared" else 7.7
        m += ball(11 + side * 4.6, high, -16.7, 1.9, .75, .7, CREAM)
    # long soft ears hanging beside the face
    for side in (-1, 1):
        flare = 1.0 if state == "scared" else 0
        m += tube([((11 + side * 5.5, 11.2, -10), .6, .8), ((11 + side * 8.6, 9.4, -11), 2.6, 2.2),
                   ((11 + side * (10.4 + flare), 3 + flare, -12), 3.3, 1.7),
                   ((11 + side * (10.8 + flare * 2), -3.5 + flare * 2, -12), 3.1, 1.5),
                   ((11 + side * (10.2 + flare * 2), -7 + flare * 2, -12), .8, .6)],
                  [EAR, EAR, EAR, EAR_SHADE], "y")
    return m + _eyes(state)


def draw(s, cam, x, y, state):
    view.draw_model(s, cam, dog(state), x, y, 0)
