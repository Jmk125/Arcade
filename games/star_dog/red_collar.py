"""The four Red Collar fighters: two villain shapes, each ace in their own colours.

Same format and axes as ship_model.py.  The dogfights draw these scaled up by SCALE but place muzzle flashes
at unscaled distances, so the cannon tips sit at ship_model's muzzle points divided by SCALE.
"""
from ship_model import MUZZLE, MUZZLE_X, _face, diamond, loft, pane, tube

BLACK, SHADE, STEEL = (34, 28, 44), (58, 48, 74), (112, 106, 130)
EYE, EYE_HOT = (255, 46, 62), (255, 190, 160)
CRIMSON, RED, ORANGE = (214, 30, 54), (255, 58, 75), (240, 112, 24)
PLUM, PINK, WHITE = (68, 45, 100), (205, 76, 190), (240, 236, 226)
GOLD, GUARD = (255, 204, 72), (45, 36, 57)
SCALE = 1.52  # cloud_art.fighters


def _plate(front, back, face, under, edge):
    n = len(front)
    mid = [sum(p[i] for p in front + back) / (2 * n) for i in range(3)]
    out = _face(front, face, mid) + _face(back, under, mid)
    for i in range(n):
        j = (i + 1) % n
        out += _face([front[i], front[j], back[j], back[i]], edge, mid)
    return out


def slab(pts, thick, top, under=BLACK, edge=SHADE):
    """A convex wing plate, thick up and down."""
    return _plate([(x, y + thick / 2, z) for x, y, z in pts], [(x, y - thick / 2, z) for x, y, z in pts],
                  top, under, edge)


def fin(pts, thick, colour, edge=BLACK):
    """A convex upright plate."""
    return _plate([(x - thick / 2, y, z) for x, y, z in pts], [(x + thick / 2, y, z) for x, y, z in pts],
                  colour, colour, edge)


def spike(x, y, z0, z1, r, colour):
    return loft([tube(x, y, z0, r, 5), tube(x, y, z1, .02, 5)], [colour])


def thruster(x, y, z, r, colour, glow):
    m = loft([tube(x, y, z + 3.4, r * .45), tube(x, y, z + 2.2, r), tube(x, y, z, r * 1.08),
              tube(x, y, z - .25, r * .85)], [colour, SHADE, BLACK], caps=(True, False))
    return m + _face(tube(x, y, z - .15, r * .8), glow, (x, y, z + 2))


def visor(z, w, h, y):
    """A low slit canopy that glows."""
    return loft([pane(z + 2.6, .05, y, y + .05), pane(z + .6, w, y, y + h), pane(z - 1.4, w * 1.1, y, y + h * .9),
                 pane(z - 2.8, w * .5, y - .1, y + .1)],
                [[EYE, EYE_HOT, EYE, BLACK], [EYE, EYE_HOT, EYE, BLACK], [SHADE, BLACK, SHADE, BLACK]])


def cannons():
    m, (y, z) = [], (MUZZLE[0] / SCALE, MUZZLE[1] / SCALE)
    for s in (-1, 1):
        x = s * MUZZLE_X / SCALE
        m += loft([tube(x, y, -1.4, .24, 6), tube(x, y, .5, .18, 6)], [SHADE])
        m += loft([tube(x, y, .5, .1, 6), tube(x, y, z, .1, 6)], [STEEL])
    return m


def dagger(body, accent, mark=None):
    """A long black-bladed arrowhead with tall fins."""
    mark = mark or accent
    m = loft([diamond(9.6, .02, .03, .02), diamond(3.0, .8, .75, .5), diamond(-1.0, 1.25, 1.25, .85),
              diamond(-4.2, .9, .8, .6)], [body, body, SHADE])
    m += visor(.6, .72, .75, .95)
    for s in (-1, 1):
        m += slab([(s * .8, .1, 3.6), (s * 7.4, -.5, -3.6), (s * 6.8, -.5, -4.8), (s * .9, .1, -3.4)], .34, body)
        m += slab([(s * 1.6, .34, 2.4), (s * 7.4, -.3, -3.6), (s * 6.3, -.25, -3.6)], .1, accent, accent, accent)
        m += fin([(s * 6.9, -.6, -2.2), (s * 7.5, -.6, -4.7), (s * 9.0, 2.9, -6.2), (s * 8.7, 2.7, -4.9)],
                 .26, accent)
        m += fin([(s * 1.2, .7, -1.0), (s * 1.3, .7, -4.0), (s * 2.6, 4.4, -6.4)], .24, mark)
        m += spike(s * 7.35, -.5, -3.8, 1.8, .24, STEEL)
        m += thruster(s * 1.7, -.1, -4.6, .72, body, EYE)
    return m + cannons()


def hornet(main, dark, blade, fins, edge, mark=None):
    """Mostly engine: banded body, two big thrusters and a stinger."""
    mark = mark or main
    m = loft([diamond(6.4, .05, .06, .06), diamond(3.2, .95, .85, .7), diamond(.6, 1.1, 1.2, .9),
              diamond(-1.0, .9, 1.0, .75), diamond(-3.0, 1.35, 1.35, 1.1), diamond(-5.0, .5, .5, .45)],
             [mark, dark, main, dark, main])
    m += visor(1.6, .7, .65, .75)
    m += spike(0, -.55, -3.6, -8.6, .42, STEEL)
    for s in (-1, 1):
        m += slab([(s * .9, .2, .4), (s * 3.6, .2, -1.2), (s * 3.6, .2, -3.0), (s * 1.0, .2, -3.2)], .4, dark)
        m += thruster(s * 4.5, .1, -5.2, 1.35, main, GOLD)
        m += loft([tube(s * 4.5, .1, -3.6, 1.45), tube(s * 4.5, .1, -2.9, 1.45)], [dark])
        m += spike(s * 4.5, .1, -1.9, 2.4, .34, STEEL)
        m += slab([(s * 5.6, .1, -1.6), (s * 9.0, -.9, -4.6), (s * 8.4, -.9, -5.6), (s * 5.7, .1, -4.6)], .24, blade)
        m += fin([(s * 4.5, 1.2, -2.4), (s * 4.5, 1.2, -5.0), (s * 5.9, 3.9, -6.4)], .24, fins, edge)
        m += fin([(s * 4.5, -1.0, -3.0), (s * 4.5, -1.0, -5.0), (s * 5.3, -2.8, -6.0)], .22, fins, edge)
        m += spike(s * .55, -.5, 4.2, 7.4, .2, STEEL)
    return m + cannons()


def fighter(k):
    """0 Ace, 1 Bandit, 2 Rocket, 3 Duchess."""
    if k == 0:
        return dagger(BLACK, CRIMSON)
    if k == 1:
        return hornet(PLUM, BLACK, PLUM, RED, BLACK)
    if k == 2:
        return dagger(BLACK, ORANGE)
    return hornet(PINK, PLUM, WHITE, WHITE, RED)


def guard(k):
    """The final stage's dark-and-gold paint, keeping a flash of each ace's colour."""
    mark = (CRIMSON, PINK if k == 3 else (150, 80, 220), ORANGE, PINK)[k]
    if k in (0, 2):
        return dagger(GUARD, GOLD, mark)
    return hornet(GOLD, GUARD, GOLD, mark, GOLD, mark)
