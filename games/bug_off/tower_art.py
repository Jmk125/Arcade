"""Spore towers: a tall living spire that watches, swells and spits."""
from math import sin, cos, pi, tau
import pygame as pg
from field_art import INK, WHITE

d = pg.draw
BARK = ((38, 20, 50), (76, 40, 92), (118, 66, 136), (170, 108, 184))
SPORE = ((58, 104, 40), (126, 214, 62), (218, 255, 132))
EYE = (255, 78, 92)


def blob(s, c, x, y, w, h):
    d.ellipse(s, c, (round(x - w / 2), round(y - h / 2), round(w), round(h)))


def limb(s, pts, width, c):
    """A tapering tendril with a dark outline."""
    for extra, col in ((4, INK), (0, c)):
        for i in range(len(pts) - 1):
            w = max(2, width - i * 3) + extra
            d.line(s, col, pts[i], pts[i + 1], w)
            d.circle(s, col, pts[i + 1], w // 2)


def roots(s, x, y, hurt):
    c = WHITE if hurt else BARK[1]
    blob(s, (20, 12, 30), x, y + 8, 100, 40)
    for dx, dy in ((-52, 6), (-36, 22), (0, 28), (38, 21), (54, 4)):
        limb(s, [(x, y - 2), (x + dx * .55, y + dy * .4 + 2), (x + dx, y + dy)], 12, c)


def draw(s, e, x, y, t):
    portrait = getattr(e, "portrait", False)       # the field guide draws it small and still
    x, y = round(x), round(y) + (28 if portrait else 0)
    hurt = e.hurt > 0
    life = max(0, e.hp / e.mhp)
    seed = e.x * .013 + e.y * .007          # so a group does not sway in step
    charge = max(0.0, min(1.0, 1 - getattr(e, "cd", 9) / .8))      # the last moments before a shot
    frenzy = getattr(e, "frenzy", False)
    body = lambda i: WHITE if hurt else BARK[i]

    # sickly light pooling around the base
    glow = pg.Surface((150, 90), pg.SRCALPHA)
    beat = .5 + .5 * sin(t * 2.6 + seed)
    for k, a in () if portrait else ((1.0, 22), (.72, 30), (.46, 40)):
        blob(glow, (*SPORE[1], int(a + 12 * beat)), 75, 45, 140 * k, 76 * k)
    s.blit(glow, (x - 75, y - 36))
    roots(s, x, y, hurt)

    # curved thorns framing the trunk
    for side in (-1, 1):
        w = sin(t * 1.7 + seed + side) * 3
        limb(s, [(x + side * 18, y - 8), (x + side * 37 + w, y - 34), (x + side * 36 + w, y - 62),
                 (x + side * 25 + w * 2, y - 80)], 13, body(1))

    # ribbed trunk: stacked bulbs, narrowing upward
    sway = sin(t * 1.4 + seed)
    for i, (w, h, up) in enumerate(((58, 30, 2), (48, 30, 20), (38, 28, 39), (30, 26, 56))):
        cx = x + round(sway * i * .8)
        cy = y - up
        blob(s, INK, cx, cy, w + 6, h + 6)
        blob(s, body(0), cx, cy, w, h)
        blob(s, body(1), cx - 2, cy - 3, w - 8, h - 9)
        blob(s, body(2), cx - w * .2, cy - 5, w * .34, h * .36)
        d.arc(s, INK, (cx - w / 2, cy - h / 2 + 3, w, h - 2), pi * 1.12, pi * 1.88, 3)

        # A pulse travels up the exposed vertebrae.
        for side in (-1, 1):
            u = cx + side * w * .29
            d.polygon(s, body(2), [(u, cy), (u+side*8, cy-9), (u+side*5, cy+4)])
        blob(s, INK, cx, cy+3, 10, 8)
        blob(s, WHITE if hurt else (185, 252, 106) if sin(t*5-i) > .4 else (86, 148, 91),
             cx, cy+2, 6, 4)

    # spore sacs swelling on the sides
    for i, (dx, up, r) in enumerate(((-27, 16, 10), (25, 26, 12), (-19, 46, 8), (17, 56, 7))):
        pulse = 1 + .16 * sin(t * 4 + seed + i * 1.9) + charge * .25
        rr = r * pulse
        d.circle(s, INK, (x + dx, y - up), rr + 3)
        d.circle(s, SPORE[0], (x + dx, y - up), rr)
        d.circle(s, SPORE[1], (x + dx - 1, y - up - 1), rr * .68)
        d.circle(s, SPORE[2], (x + dx - 3, y - up - 3), rr * .24)

    # crown: petals that part as it gets ready to fire, around one tracking eye
    hx, hy = x + round(sway * 3), y - 76
    spread = 1 + charge * .35
    for i, a in enumerate((-pi / 2, -pi / 2 - .82, -pi / 2 + .82, -pi / 2 - 1.62, -pi / 2 + 1.62)):
        length = (38 if i == 0 else 33) * spread
        tip = (hx + cos(a) * length, hy + sin(a) * length)
        left = (hx + cos(a - .55) * 16, hy + sin(a - .55) * 16)
        right = (hx + cos(a + .55) * 16, hy + sin(a + .55) * 16)
        d.polygon(s, body(2), (left, tip, right))
        d.polygon(s, INK, (left, tip, right), 3)
        d.line(s, body(3), (hx, hy), tip, 3)
    d.circle(s, INK, (hx, hy), 21)
    d.circle(s, body(2), (hx, hy), 18)
    d.circle(s, (34, 10, 30), (hx, hy), 13)
    ex, ey = hx + cos(e.face) * 4, hy + sin(e.face) * 3
    if frenzy:
        d.circle(s, EYE, (hx, hy), 26 + round(4 * sin(t * 14)), 3)
    d.circle(s, EYE, (ex, ey), 9 + 3 * frenzy)
    d.circle(s, (255, 196, 120), (ex, ey), 5)
    d.line(s, INK, (ex, ey - 5), (ex, ey + 5), 3)
    d.circle(s, WHITE, (ex - 3, ey - 3), 2)
    if charge > 0:
        d.circle(s, SPORE[2], (hx, hy), 22 + round((1 - charge) * 20), 2)

    # motes drifting off the crown
    for i in range(7):
        u = (t * .33 + i / 7 + seed) % 1
        a = tau * i / 7 + seed
        px, py = hx + cos(a) * (14 + 30 * u) + sin(t * 2 + i) * 4, hy - 8 - 40 * u
        d.circle(s, SPORE[2] if u < .5 else SPORE[1], (px, py), 3 if u < .6 else 2)

    # cracks leak light as it takes damage
    for limit, pts in ((.7, ((-6, -4), (2, -14), (-3, -24), (5, -33))),
                       (.4, ((14, 2), (8, -10), (16, -20), (9, -30))),
                       (.2, ((-18, 6), (-12, -6), (-17, -18)))):
        if life < limit:
            line = [(x + a, y + b) for a, b in pts]
            d.lines(s, INK, False, line, 5)
            d.lines(s, SPORE[2], False, line, 2)

    if portrait:
        return
    if getattr(e, "shielded", False):
        bubble(s, x, y - 40, t + seed)
    top = y - 126
    d.rect(s, INK, (x - 31, top - 2, 62, 10))
    d.rect(s, (70, 20, 34), (x - 28, top + 1, 56, 4))
    d.rect(s, (255, 84, 96), (x - 28, top + 1, round(56 * life), 4))


def stump(s, x, y, t):
    """What is left once a tower has been cut down."""
    x, y = round(x), round(y)
    roots(s, x, y, False)
    blob(s, INK, x, y - 6, 54, 34)
    blob(s, BARK[1], x, y - 6, 48, 28)
    d.polygon(s, BARK[2], ((x - 22, y - 8), (x - 16, y - 30), (x - 7, y - 14), (x, y - 24),
                           (x + 9, y - 13), (x + 18, y - 27), (x + 22, y - 8)))
    blob(s, (34, 10, 30), x, y - 10, 34, 14)
    blob(s, SPORE[0], x + 3, y - 9, 16, 6)


SHIELD = (120, 230, 255)


def bubble(s, x, y, t):
    """A shimmering shell: the tower cannot be hurt while a vein still feeds it."""
    w, h = 112, 132
    shell = pg.Surface((w + 8, h + 8), pg.SRCALPHA)
    cx, cy = w // 2 + 4, h // 2 + 4
    blob(shell, (*SHIELD, 38), cx, cy, w, h)
    d.ellipse(shell, (*SHIELD, 190), (4, 4, w, h), 2)
    for i in range(3):
        u = (t * .45 + i / 3) % 1
        half = w / 2 * max(0, 1 - (2 * u - 1) ** 2) ** .5
        d.arc(shell, (*SHIELD, 130), (cx - half, 4 + h * u - 8, half * 2 + 1, 16), pi, tau, 2)
    s.blit(shell, (x - cx, y - cy))


def bend(a, b, u, cx, cy, t):
    """A point along the sagging vein from a to b."""
    dx, dy = b.x - a.x, b.y - a.y
    n = max(1.0, (dx * dx + dy * dy) ** .5)
    w = sin(u * pi) * (10 + 3 * sin(t * 2 + u * 9))
    return a.x + dx * u - dy / n * w - cx, a.y + dy * u + dx / n * w - cy


def network(s, job, cx, cy, t):
    """Veins on the ground: pod to both towers, with sap running toward the towers."""
    for a, b, p in job.live_veins():
        for tower in (a, b):
            pts = [bend(p, tower, i / 10, cx, cy, t) for i in range(11)]
            for width, col in ((13, INK), (8, BARK[1]), (2, BARK[3])):
                d.lines(s, col, False, pts, width)
            for i in range(3):
                u = (t * .7 + i / 3) % 1
                at = bend(p, tower, u, cx, cy, t)
                d.circle(s, SPORE[1], at, 5)
                d.circle(s, SPORE[2], at, 2)


def pod(s, e, x, y, t):
    x, y = round(x), round(y)
    hurt = e.hurt > 0
    beat = 1 + .13 * sin(t * 6 + e.x)
    roots_c = WHITE if hurt else BARK[1]
    blob(s, (20, 12, 30), x, y + 8, 52, 22)
    for dx, dy in ((-24, 8), (-10, 17), (13, 16), (25, 5)):
        limb(s, [(x, y), (x + dx, y + dy)], 8, roots_c)
    d.circle(s, INK, (x, y - 6), 19 * beat + 3)
    d.circle(s, WHITE if hurt else SPORE[0], (x, y - 6), 19 * beat)
    d.circle(s, SPORE[1], (x - 2, y - 8), 13 * beat)
    d.circle(s, SPORE[2], (x - 6, y - 13), 4)
    for a in (-2.3, -1.57, -.84):
        d.line(s, BARK[2], (x + cos(a) * 14, y - 6 + sin(a) * 14), (x + cos(a) * 28, y - 6 + sin(a) * 28), 5)
    if e.hp < e.mhp:
        d.rect(s, INK, (x - 18, y - 40, 36, 7))
        d.rect(s, SPORE[1], (x - 16, y - 38, round(32 * max(0, e.hp) / e.mhp), 3))


def seed(s, e, x, y, t):
    """A landed seed, wobbling faster as it gets ready to hatch."""
    x, y = round(x), round(y)
    urgency = 1 - max(0, getattr(e, "fuse", 0)) / 2.6
    lean = sin(t * (8 + 20 * urgency) + e.x) * 4 * urgency
    d.circle(s, EYE, (x, y), 24, 2)
    d.arc(s, WHITE, (x - 24, y - 24, 48, 48), pi / 2, pi / 2 + tau * (1 - urgency), 3)
    blob(s, INK, x + lean, y - 3, 28, 34)
    blob(s, WHITE if e.hurt > 0 else BARK[2], x + lean, y - 3, 23, 29)
    blob(s, SPORE[1], x + lean - 2, y - 5, 12, 16)
    if urgency > .5:
        d.lines(s, INK, False, [(x + lean - 9, y - 6), (x + lean - 2, y - 1), (x + lean + 2, y - 8), (x + lean + 9, y - 3)], 2)


def mortars(s, job, cx, cy, t):
    """Seeds in the air, and the circle where each one will come down."""
    for sx, sy, tx, ty, left in job.flying:
        u = max(0, min(1, 1 - left / job.FLIGHT))
        gx, gy = round(tx - cx), round(ty - cy)
        d.circle(s, EYE, (gx, gy), 24, 2)
        d.circle(s, EYE, (gx, gy), max(3, round(24 * u)), 1)
        x = sx + (tx - sx) * u - cx
        y = sy + (ty - sy) * u - cy - sin(u * pi) * 130
        for i in range(1, 4):
            v = max(0, u - i * .05)
            d.circle(s, SPORE[0], (sx + (tx - sx) * v - cx, sy + (ty - sy) * v - cy - sin(v * pi) * 130), 7 - i * 1.5)
        d.circle(s, INK, (x, y), 11)
        d.circle(s, SPORE[1], (x, y), 8)
        d.circle(s, SPORE[2], (x - 3, y - 3), 3)
