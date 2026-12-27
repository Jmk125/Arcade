"""The titan, drawn big: buried, digging itself out, and walking."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms
import mission_style as ms

import titan as T

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
ARMOR = (86, 106, 128)
STEEL = (122, 144, 168)
PALE = (188, 208, 222)
GOLD = (255, 188, 74)
CYAN = (76, 232, 249)
HOT = (255, 80, 56)
LIME = (115, 254, 155)
DIRT = (104, 78, 64)

W, H = 420, 330
GX, GY = 210, 300               # where the feet stand on the body surface
_body = None


def plate(s, x, y, w, h, col, r=8):
    """A block of armour centred on x, y."""
    d.rect(s, INK, (x - w / 2 - 3, y - h / 2 - 3, w + 6, h + 6), 0, r + 2)
    ms.armor(s, x - w / 2, y - h / 2, w, h, col, r)


def limb(s, a, b, wide, col):
    d.line(s, INK, a, b, wide + 8)
    d.line(s, col, a, b, wide)
    d.circle(s, INK, b, wide // 2 + 3)
    d.circle(s, STEEL, b, wide // 2)


def body(t, walk=0.0, aim=(1.0, 0.3), face=1.0, punch=0.0, awake=True):
    global _body
    if _body is None:
        _body = pg.Surface((W, H), pg.SRCALPHA)
    s = _body
    s.fill((0, 0, 0, 0))
    stride = math.sin(walk * math.pi * 2)
    lean = math.sin(walk * math.pi * 4) * 3
    for side in (-1, 1):                                                # legs
        lift = max(0.0, stride * side) * 16
        hip, knee, foot = (GX + side * 34, GY - 98), (GX + side * 56, GY - 56 - lift), (GX + side * 52, GY - 14 - lift)
        limb(s, hip, knee, 30, ARMOR)
        limb(s, knee, foot, 26, RIM)
        plate(s, knee[0], knee[1], 34, 24, GOLD)
        plate(s, foot[0] + side * 6, foot[1] + 6, 66, 26, STEEL)
        for k in (-20, 0, 20):
            d.rect(s, INK, (foot[0] + side * 6 + k - 3, foot[1] + 14, 6, 6))
    y = GY + lean
    plate(s, GX, y - 102, 100, 32, RIM)                                 # hips
    plate(s, GX, y - 162, 132, 96, ARMOR, 22)                           # chest
    for side in (-1, 1):
        for k in range(3):
            d.line(s, INK, (GX + side * 34, y - 134 + k * 8), (GX + side * 58, y - 140 + k * 8), 4)
        u = GX + side * 44
        ms.armor(s, u-13, y-190, 26, 38, RIM)
        ms.grille(s, u-9, y-184, 18, 4)
        ms.collar(s, u, y-159, 5)
    ms.grille(s, GX-24, y-109, 48, 3)
    glow = 17 + math.sin(t * 5) * 2
    d.circle(s, INK, (GX, y - 162), 28)
    d.circle(s, RIM, (GX, y - 162), 24)
    d.circle(s, CYAN if awake else (46, 66, 78), (GX, y - 162), glow)
    if awake:
        d.circle(s, (240, 255, 255), (GX, y - 162), glow * 0.45)
    plate(s, GX, y - 232, 66, 50, STEEL, 16)                            # head
    ms.grille(s, GX-13, y-222, 26, 2)
    plate(s, GX, y - 236, 48, 16, INK, 5)
    d.rect(s, CYAN if awake else (60, 40, 40), (GX - 20, y - 240, 40, 8), 0, 3)
    for side in (-1, 1):
        d.line(s, INK, (GX + side * 30, y - 250), (GX + side * 46, y - 280), 7)
        d.circle(s, HOT if awake and int(t * 3) % 2 else RIM, (GX + side * 46, y - 280), 6)
    for side in (-1, 1):                                                # shoulders
        plate(s, GX + side * 94, y - 196, 68, 52, GOLD, 20)
        for j in (-1, 0, 1):
            u = GX + side*94 + j*12
            d.line(s, INK, (u-4, y-185), (u+4, y-194), 5)
        for k in (-16, 0, 16):
            d.circle(s, INK, (GX + side * 94 + k, y - 208), 4)
    gun = 1 if aim[0] >= 0 else -1
    shoulder = (GX + gun * 94, y - 186)                                 # cannon arm follows the aim
    elbow = (GX + gun * 116, y - 138)
    limb(s, shoulder, elbow, 28, ARMOR)
    tip = (elbow[0] + aim[0] * 74, elbow[1] + aim[1] * 74)
    d.line(s, INK, elbow, tip, 34)
    d.line(s, RIM, elbow, tip, 26)
    d.line(s, PALE, elbow, tip, 6)
    ms.collar(s, *elbow, 14)
    d.circle(s, INK, tip, 17)
    d.circle(s, HOT, tip, 7)
    fist_side = -gun                                                    # the other arm punches
    shoulder = (GX + fist_side * 94, y - 186)
    k = math.sin(min(1.0, punch / 0.55) * math.pi) if punch > 0 else 0.0
    elbow = (GX + fist_side * (122 + 20 * k), y - 134 + 4 * k)
    hand = (GX + fist_side * (112 + 58 * k), y - 82 - 6 * k)
    limb(s, shoulder, elbow, 28, ARMOR)
    limb(s, elbow, hand, 26, RIM)
    plate(s, hand[0], hand[1] + 8, 50 + 16 * k, 46 + 14 * k, STEEL, 14)
    for i in (-14, 0, 14):
        d.line(s, INK, (hand[0] + i, hand[1] + 16), (hand[0] + i, hand[1] + 34), 4)
    return s


def mound(s, x, y, wide, t):
    rng = random.Random(9)
    d.ellipse(s, INK, (x - wide / 2 - 4, y - 24, wide + 8, 62))
    d.ellipse(s, DIRT, (x - wide / 2, y - 20, wide, 54))
    for _ in range(34):
        u, v = x + rng.uniform(-wide / 2, wide / 2), y + rng.uniform(-10, 30)
        r = rng.randint(4, 11)
        d.circle(s, INK, (u, v), r + 2)
        d.circle(s, rng.choice(((136, 104, 82), (88, 66, 56))), (u, v), r)


def walker(s, x, y, t, o=None):
    """Standing on its own two feet at x, y."""
    d.ellipse(s, INK, (x - 112, y - 22, 224, 50))
    if o:
        img = body(t, o.walk, o.aim, o.face, o.punch)
    else:
        img = body(t, t * 0.6, (math.cos(t * 0.5), 0.3))
    s.blit(img, (x - GX, y - GY))


def draw(r, s, o, cx, cy, t):
    w, h = s.get_size()
    if o.phase == "fight" or o.done:
        x, y = o.tx - cx, o.ty - cy
    else:
        x, y = o.x - cx, o.y - cy
    if o.phase == "repair":
        for i, (a, b) in enumerate(o.sites):
            u, v = a - cx, b - cy
            done = i in o.fixed
            d.line(s, INK, (x, y), (u, v), 9)
            d.line(s, LIME if done else RIM, (x, y), (u, v), 3)
            plate(s, u, v, 40, 30, LIME if done else GOLD if i == o.step else RIM)
            if i == o.step:
                d.circle(s, GOLD, (u, v), 34 + math.sin(t * 5) * 3, 2)
                r.fonts.text(s, "REPAIR " + T.PARTS[i], 8, GOLD, (u, v - 48), "mc")
                if o.progress[i]:
                    d.rect(s, INK, (u - 24, v + 22, 48, 9))
                    d.rect(s, LIME, (u - 22, v + 24, int(44 * o.progress[i]), 5))
    if o.done:
        return                  # the history pass draws it from now on
    if not (-460 < x < w + 460 and -460 < y < h + 460):
        return
    place(r, y, _titan, r, s, o, x, y, cx, cy, t)


def _titan(r, s, o, x, y, cx, cy, t):
    if o.phase in ("repair", "rise"):
        # how much of it is out of the ground: head first, more with every repair, then all of it
        shown = 72 + 26 * o.step
        if o.phase == "rise":
            k = min(1.0, o.clock / T.RISE)
            shown = 150 + (H - 10 - 150) * k
        img = body(t, awake=o.phase == "rise")
        top = GY - 285
        shake = random.uniform(-3, 3) if o.phase == "rise" else 0
        ground = y + 10
        s.blit(img, (x - GX + shake, ground - shown), (0, top, W, shown))
        mound(s, x, ground, 250, t)
        if o.phase == "repair":                                         # one great hand in the dirt
            hx = x + 176
            for i in range(4):
                limb(s, (hx - 27 + i * 18, y + 10), (hx - 32 + i * 22, y - 34 - (i % 2) * 8), 12, ARMOR)
            plate(s, hx, y + 14, 80, 34, STEEL, 14)
            mound(s, hx, y + 34, 104, t)
        return
    walker(s, x, y, t, o)
    if o.phase == "board":
        a, b = o.hatch()
        d.circle(s, LIME, (a - cx, b - cy), 30 + math.sin(t * 6) * 4, 3)
        r.fonts.text(s, "CLIMB IN", 8, LIME, (a - cx, b - cy + 44), "mc")
        return
    for u, v, vx, vy, life in o.shells:
        d.line(s, GOLD, (u - cx, v - cy), (u - cx - vx * 0.03, v - cy - vy * 0.03), 9)
        d.circle(s, (255, 250, 220), (u - cx, v - cy), 6)


def cockpit(r, s, o, p, t):
    """What the pilots see over the view."""
    w, h = s.get_size()
    x = w / 2
    d.rect(s, INK, (x - 130, 4, 260, 38), 0, 8)
    r.fonts.text(s, "BUGS CRUSHED  %d / %d" % (o.kills, T.QUOTA), 8, LIME, (x, 15), "mc")
    d.rect(s, RIM, (x - 118, 25, 236, 10), 0, 3)
    d.rect(s, LIME, (x - 118, 25, int(236 * o.kills / T.QUOTA), 10), 0, 3)
    if len(o.pilots) == 1:
        hint = "MOVE: WALK   FIRE: CANNON   ACTION: PUNCH"
    elif p is o.pilots[0]:
        hint = "YOU DRIVE   ACTION: PUNCH"
    else:
        hint = "YOU SHOOT   ACTION: MISSILES"
    wide = len(hint) * 8 + 20
    d.rect(s, INK, (x - wide / 2, h - 30, wide, 22), 0, 7)
    r.fonts.text(s, hint, 8, CYAN, (x, h - 19), "mc")
