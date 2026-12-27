"""Rover art: a six-wheeled crawler with a gun turret, deploy legs, a beam mast and barricades."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
STEEL = (119, 151, 168)
PALE = (176, 204, 214)
WHITE = (228, 255, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
AMBER = (214, 136, 40)
HOT = (255, 91, 62)
LIME = (115, 254, 155)
WEB = (206, 196, 214)

_bodies = {}


def body(angle, roll):
    """Seen from above, nose along +x, turned to its heading."""
    key = (int(round(math.degrees(angle) / 7.5)) % 48, roll)
    if key not in _bodies:
        s = pg.Surface((150, 112), pg.SRCALPHA)
        for x in (10, 58, 106):
            for y in (2, 82):
                d.rect(s, INK, (x, y, 36, 28), 0, 9)
                ms.armor(s, x + 3, y + 3, 30, 22, RIM)
                for k in range(4):
                    u = x + 4 + (k * 8 + roll * 2) % 29
                    d.line(s, INK, (u, y + 3), (u, y + 24), 3)
        d.polygon(s, INK, [(6, 20), (112, 18), (146, 40), (146, 72), (112, 94), (6, 92)])
        d.polygon(s, AMBER, [(10, 24), (111, 22), (141, 42), (141, 70), (111, 90), (10, 88)])
        d.polygon(s, GOLD, [(10, 24), (111, 22), (137, 40), (137, 54), (10, 54)])
        for v in (25, 79):
            ms.armor(s, 30, v, 28, 8, (183, 92, 30))
            d.rect(s, INK, (104, v, 9, 8))
            d.rect(s, (208, 255, 252), (106, v+2, 5, 4))
        d.line(s, (255, 235, 150), (13, 25), (107, 24), 2)
        for i in range(5):                                  # rear hazard stripes
            d.line(s, INK, (12, 28 + i * 13), (26, 38 + i * 13), 6)
        d.rect(s, INK, (28, 34, 30, 44), 0, 5)
        for i in range(4):
            d.line(s, STEEL, (31, 40 + i * 10), (55, 40 + i * 10), 4)
        d.polygon(s, INK, [(106, 34), (126, 40), (132, 56), (126, 72), (106, 78)])
        d.polygon(s, CYAN, [(109, 38), (123, 43), (128, 56), (123, 69), (109, 74)])
        d.line(s, WHITE, (111, 42), (121, 47), 3)
        for y in (30, 82):
            d.circle(s, WHITE, (133, y), 4)
        d.rect(s, INK, (62, 26, 40, 8))
        d.rect(s, INK, (62, 78, 40, 8))
        _bodies[key] = pg.transform.rotate(s, -key[0] * 7.5)
    return _bodies[key]


def turret(s, x, y, aim, rider, t):
    ux, uy = math.cos(aim), math.sin(aim)
    for side in (-9, 9):
        a = x - uy * side, y + ux * side
        b = a[0] + ux * 40, a[1] + uy * 40
        d.line(s, INK, a, b, 11)
        d.line(s, STEEL, a, b, 6)
        d.circle(s, INK, b, 6)
        d.circle(s, HOT if rider else PALE, b, 3)
    d.circle(s, INK, (x, y), 23)
    d.circle(s, RIM, (x, y), 20)
    d.circle(s, STEEL, (x - 3, y - 4), 12)
    if rider:
        d.circle(s, INK, (x, y - 4), 11)
        d.circle(s, rider, (x, y - 4), 9)
        d.line(s, CYAN, (x + ux * 2 - uy * 5, y - 4 + uy * 2 + ux * 5), (x + ux * 6, y - 4 + uy * 6), 3)
    else:
        d.circle(s, LIME if int(t * 2) % 2 else (50, 120, 90), (x, y - 4), 5)


def barrier(s, x, y, t, frac):
    """A heap of rock lashed together with webbing, straddling the route."""
    d.ellipse(s, INK, (x - 52, y - 6, 104, 46))
    rng = random.Random(5)
    for i in range(11):
        u, v = x - 40 + rng.uniform(-4, 4) + i * 8, y + rng.uniform(-12, 14)
        r = rng.randint(10, 17)
        d.circle(s, INK, (u, v), r + 2)
        d.circle(s, (104, 92, 118), (u, v), r)
        d.circle(s, (146, 134, 160), (u - 4, v - 4), r // 2)
    for i in range(int(3 + 9 * frac)):
        a = (x - 52 + rng.uniform(0, 26), y - 34 + rng.uniform(0, 62))
        b = (x + 26 + rng.uniform(0, 26), y - 34 + rng.uniform(0, 62))
        d.line(s, WEB, a, b, 2)
    for i in range(4):
        d.circle(s, (178, 255, 110), (x - 30 + i * 20, y - 14 + math.sin(t * 3 + i) * 3), 4)
    d.rect(s, INK, (x - 34, y - 44, 68, 9))
    d.rect(s, HOT, (x - 32, y - 42, int(64 * frac), 5))


def draw(r, s, o, cx, cy, t):
    x, y = o.x - cx, o.y - cy
    w, h = s.get_size()
    # where it's going
    if o.path and not o.done:
        bx, by = o.path[-1][0] - cx, o.path[-1][1] - cy
        for i, pt in enumerate(o.path[o.index:o.index + 7]):
            if i % 2 == int(t * 3) % 2:
                d.circle(s, GOLD, (pt[0] - cx, pt[1] - cy), 4)
        if o.phase == "waiting" and -90 < bx < w + 90 and -90 < by < h + 90:
            d.circle(s, GOLD, (bx, by), int(62 + 3 * math.sin(t * 4)), 2)
            r.fonts.text(s, "DEPLOY SITE", 8, GOLD, (bx, by + 72), "mc")
    for e, _ in o.barriers:
        if not e.dead and e in o.g.enemies and -90 < e.x - cx < w + 90 and -90 < e.y - cy < h + 90:
            place(r, e.y - cy, barrier, s, e.x - cx, e.y - cy, t, max(0.0, e.hp / e.mhp))
    beaming = o.phase == "beam" and not o.done
    if not (-200 < x < w + 200 and -200 < y < h + 200) and not beaming:
        return
    out = 1.0 if o.done or o.phase in ("charge", "beam") else min(1.0, o.clock / o.DEPLOY) if o.phase == "deploy" else 0.0
    d.ellipse(s, INK, (x - 64, y - 18, 128, 76))
    if out:                                                  # outrigger legs
        for sx in (-1, 1):
            for sy in (-1, 1):
                a = o.heading + math.atan2(sy, sx)
                foot = x + math.cos(a) * (48 + 46 * out), y + math.sin(a) * (48 + 46 * out) + 8
                d.line(s, INK, (x, y), foot, 13)
                d.line(s, STEEL, (x, y), foot, 7)
                d.circle(s, INK, foot, 13)
                d.circle(s, GOLD, foot, 9)
    place(r, y, _vehicle, r, s, o, x, y, cx, cy, t, out, beaming)


def _vehicle(r, s, o, x, y, cx, cy, t, out, beaming):
    sprite = body(o.heading, int(o.rolled / 3) % 4)
    shake = math.sin(t * 34) if o.moving else 0
    s.blit(sprite, (x - sprite.get_width() // 2, y - sprite.get_height() // 2 + shake))
    if o.moving:
        for k in range(5):
            f = (t * 1.6 + k / 5) % 1
            a = o.heading + math.pi + (0.5 if k % 2 else -0.5)
            d.circle(s, (156, 130, 136), (x + math.cos(a) * (66 + 36 * f), y + math.sin(a) * (66 + 36 * f)), 3 + 6 * f, 2)
    rider = o.gunner
    colour = type(rider).COLORS[rider.i] if rider else None
    turret(s, x, y - 10 + shake, o.aim if rider else o.heading, colour, t)
    if out:                                                  # the beam mast
        top = y - 24 - 84 * out
        d.line(s, INK, (x, y - 22), (x, top), 12)
        d.line(s, PALE, (x, y - 22), (x, top), 6)
        for k in range(3):
            v = y - 36 - k * 24 * out
            d.line(s, GOLD, (x - 12 + k * 2, v), (x + 12 - k * 2, v), 4)
        full = o.charge / o.CHARGE if not o.done else 1.0
        d.circle(s, INK, (x, top), 16)
        d.circle(s, CYAN, (x, top), int(5 + 8 * full))
        d.circle(s, WHITE, (x - 3, top - 3), 3)
        if o.phase == "charge" and not o.stalled:
            rng = random.Random(int(t * 18))
            for k in range(int(3 + 9 * full)):
                a = rng.uniform(0, math.tau)
                f = (t * 2 + k / 12) % 1
                far = (1 - f) * 70
                d.circle(s, CYAN, (x + math.cos(a) * far, top + math.sin(a) * far), 2 + 2 * f)
        if beaming:
            top = y - 108
            width = max(4, int(46 * math.sin(math.pi * min(1.0, o.clock / o.BEAM)) + 4 * math.sin(t * 40)))
            for col, wide in ((CYAN, width + 22), ((170, 246, 255), width + 8), (WHITE, width // 2 + 2)):
                d.line(s, col, (x, top), (x, top - 700), wide)
            for k in range(3):
                reach = ((o.clock * 1.2 + k / 3) % 1) * 520
                d.circle(s, CYAN, (x, y), int(reach), 3)
    if o.done:
        return
    # damage
    if o.hp < 70:
        for k in range(4 if o.hp < 35 else 2):
            f = (t * 0.9 + k / 4) % 1
            d.circle(s, (92, 88, 104), (x - 24 + k * 15 + math.sin(t * 3 + k) * 6, y - 20 - f * 60), 4 + 9 * f)
    if o.hp < 40:
        rng = random.Random(int(t * 12))
        for _ in range(7):
            u, v = x + rng.uniform(-44, 44), y + rng.uniform(-28, 28)
            d.line(s, GOLD, (u, v), (u + rng.uniform(-13, 13), v + rng.uniform(-13, 13)), 2)
    if not o.started:
        r.fonts.text(s, "ROVER - PRESS ACTION", 8, GOLD, (x, y - 74), "mc")
        return
    top = y - 74 - 84 * out
    col = LIME if o.hp > 55 else GOLD if o.hp > 25 else HOT
    frac = o.hp / 100
    if o.phase == "charge" and not o.stalled:           # the bar fills with the beam; hull sits under it
        if o.hp < 100:
            d.rect(s, INK, (x - 44, top + 5, 88, 7), 0, 3)
            d.rect(s, col, (x - 41, top + 7, int(82 * frac), 3))
        col, frac = (90, 225, 255), o.charge / o.CHARGE
    d.rect(s, INK, (x - 44, top - 5, 88, 11), 0, 3)
    d.rect(s, col, (x - 41, top - 2, int(82 * frac), 5))
    label = ("STALLED!" if o.stalled else "CHARGING %d%%" % (100 * o.charge / o.CHARGE) if o.phase == "charge"
             else "ROADBLOCK" if o.blocking() else "HULL %d" % o.hp)
    r.fonts.text(s, label, 8, col, (x, top - 17), "mc")
    if o.hp < 100 and not beaming:
        u, v = o.rear[0] - cx, o.rear[1] - cy
        d.circle(s, col, (u, v), int(17 + 2 * math.sin(t * 7)), 2)
        d.line(s, col, (u - 6, v + 6), (u + 6, v - 6), 4)
        d.circle(s, col, (u + 6, v - 6), 5, 2)
        r.fonts.text(s, "PATCH", 8, col, (u, v + 28), "mc")
