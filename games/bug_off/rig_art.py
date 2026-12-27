"""Deep drill art: the derrick, its bit, pistons and stacks, the cracking ground and the console."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

from cannon_art import arrow

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
STEEL = (119, 151, 168)
PALE = (176, 204, 214)
WHITE = (240, 255, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
HOT = (255, 80, 56)
LIME = (115, 254, 155)


def strut(s, a, b, w=9, col=STEEL):
    d.line(s, INK, a, b, w + 5)
    d.line(s, col, a, b, w)


def cracks(s, x, y, depth):
    rng = random.Random(11)
    for i in range(11):
        a = i * math.tau / 11 + rng.uniform(-0.2, 0.2)
        pts = [(x + math.cos(a) * 62, y + 14 + math.sin(a) * 36)]
        far = 62
        for k in range(int(1 + depth * 7)):
            far += 19
            b = a + rng.uniform(-0.3, 0.3)
            pts.append((x + math.cos(b) * far, y + 14 + math.sin(b) * far * 0.6))
        d.lines(s, INK, False, pts, 4)
        if depth > 0.7:
            d.lines(s, (90, 210, 230), False, pts, 1)


def crystals(s, x, y, t, grow):
    rng = random.Random(3)
    for i in range(14):
        a = i * math.tau / 14
        u, v = x + math.cos(a) * rng.uniform(58, 92), y + 16 + math.sin(a) * rng.uniform(30, 50)
        h, w = rng.uniform(18, 40) * grow, rng.uniform(6, 10)
        col = rng.choice(((110, 240, 255), (205, 150, 255), (140, 255, 190)))
        d.polygon(s, INK, [(u - w - 2, v + 2), (u, v - h - 3), (u + w + 2, v + 2)])
        d.polygon(s, col, [(u - w, v), (u, v - h), (u + w, v)])
        d.line(s, WHITE, (u - 2, v - 3), (u, v - h + 4), 2)
        if (int(t * 6) + i) % 7 == 0:
            d.circle(s, WHITE, (u, v - h), 3)


def bit(s, x, y, spin, hot):
    """The auger: a tapering screw whose flutes roll as it turns."""
    top, tip = y - 58, y + 28
    body = [(x - 27, top), (x + 27, top), (x, tip)]
    d.polygon(s, INK, [(x - 31, top - 3), (x + 31, top - 3), (x, tip + 6)])
    d.polygon(s, (255, 150, 90) if hot else PALE, body)
    for k in range(6):
        f = (k + (spin / 3) % 1) / 6
        v = top + (tip - top) * f
        half = 27 * (1 - f)
        d.line(s, INK, (x - half, v - 6), (x + half, v + 6), 6)
        d.line(s, STEEL, (x - half, v - 9), (x + half, v + 3), 3)


def machine(s, o, x, y, t, running, hot):
    shudder = math.sin(t * 40) * 1.5 if running else 0
    d.ellipse(s, INK, (x - 112, y - 18, 224, 96))
    ms.plinth(s, x, y + 30, 224, 96)
    d.ellipse(s, (8, 8, 16), (x - 50, y + 4, 100, 42))                   # the bore hole
    # back legs of the derrick
    for side in (-1, 1):
        strut(s, (x + side * 72, y - 6), (x + side * 20, y - 186), 7, RIM)
    bit(s, x + shudder, y + 8, o.spin, hot)
    # drive shaft and motor
    strut(s, (x + shudder, y - 140), (x + shudder, y - 52), 18, PALE)
    for k in range(5):
        v = y - 130 + (k * 18 + o.spin * 14) % 80
        d.line(s, INK, (x - 9 + shudder, v), (x + 9 + shudder, v + 6), 3)
    d.rect(s, INK, (x - 46 + shudder, y - 132, 92, 56), 0, 10)
    ms.armor(s, x - 42 + shudder, y - 128, 84, 48, (214, 136, 40))
    d.rect(s, GOLD, (x - 42 + shudder, y - 128, 84, 18), 0, 8)
    ms.armor(s, x - 37 + shudder, y - 125, 74, 10, GOLD)
    ms.grille(s, x - 18 + shudder, y - 124, 36, 1)
    for i in range(5):
        d.line(s, INK, (x - 34 + i * 17 + shudder, y - 104), (x - 34 + i * 17 + shudder, y - 86), 5)
    lamp = HOT if hot or o.phase in ("jam", "stall") else LIME if running else GOLD
    d.circle(s, INK, (x + shudder, y - 136), 10)
    d.circle(s, lamp if running or int(t * 5) % 2 else RIM, (x + shudder, y - 136), 7)
    # pistons either side, pumping in turn
    for side in (-1, 1):
        pump = math.sin(o.spin * 0.8 + (math.pi if side > 0 else 0)) * 14
        u = x + side * 64
        d.rect(s, INK, (u - 15, y - 46, 30, 62), 0, 6)
        d.rect(s, RIM, (u - 11, y - 42, 22, 54), 0, 4)
        strut(s, (u, y - 46), (u, y - 72 + pump), 9, PALE)
        d.rect(s, INK, (u - 14, y - 84 + pump, 28, 14), 0, 4)
        d.rect(s, GOLD, (u - 11, y - 81 + pump, 22, 8), 0, 3)
        strut(s, (u, y - 80 + pump), (x + side * 40, y - 100), 5)
    # smoke stacks
    for side in (-1, 1):
        u = x + side * 98
        d.rect(s, INK, (u - 12, y - 74, 24, 92), 0, 5)
        d.rect(s, STEEL, (u - 8, y - 70, 16, 84))
        d.rect(s, INK, (u - 14, y - 82, 28, 12), 0, 3)
        if running or hot:
            for k in range(5):
                f = (t * (1.3 if hot else 0.8) + k / 5 + side * 0.1) % 1
                col = (232, 238, 244) if hot else (104, 98, 118)
                d.circle(s, col, (u + math.sin(t * 2 + k) * 7 + side * f * 18, y - 84 - f * 74), 5 + f * 12)
    # the front frame and crown
    for side in (-1, 1):
        strut(s, (x + side * 92, y + 40), (x + side * 26, y - 200), 11)
        d.circle(s, INK, (x + side * 92, y + 40), 15)
        d.circle(s, GOLD, (x + side * 92, y + 40), 10)
    for k, (wide, v) in enumerate(((66, -64), (48, -130), (33, -175))):
        strut(s, (x - wide, y + v), (x + wide, y + v), 5, RIM if k else STEEL)
    d.rect(s, INK, (x - 38, y - 214, 76, 22), 0, 6)
    for i in range(6):
        d.rect(s, GOLD if i % 2 else INK, (x - 33 + i * 11, y - 209, 11, 12))
    d.circle(s, INK, (x, y - 220), 9)
    d.circle(s, HOT if int(t * 3) % 2 else (110, 40, 40), (x, y - 220), 6)
    if running:                                                         # flying rubble
        rng = random.Random(int(t * 15))
        for _ in range(14):
            side = rng.choice((-1, 1))
            f = rng.random()
            u, v = x + side * (20 + 90 * f), y + 24 - math.sin(f * math.pi) * rng.uniform(14, 52)
            d.rect(s, INK, (u - 3, v - 3, 8, 8))
            d.rect(s, (150, 118, 108), (u - 2, v - 2, 5, 5))


def console(s, o, x, y, t):
    d.ellipse(s, INK, (x - 34, y + 6, 68, 26))
    d.rect(s, INK, (x - 30, y - 34, 60, 56), 0, 8)
    d.rect(s, RIM, (x - 27, y - 31, 54, 50), 0, 6)
    screen = (16, 40, 44) if not o.asking() else (90, 30, 30) if int(t * 4) % 2 else (50, 20, 30)
    d.rect(s, screen, (x - 22, y - 27, 44, 22))
    for k in range(6):
        d.rect(s, PALE, (x - 17 + k % 3 * 13, y + 1 + k // 3 * 8, 9, 5))


def panel(r, s, o, x, y, t):
    """The big read-out over the console for whatever the machine needs."""
    w, h = 216, 74
    x = x - 40
    edge = LIME if o.flash > 0 else HOT if o.flash < 0 else GOLD
    d.rect(s, INK, (x - w / 2, y - h, w, h), 0, 9)
    d.rect(s, edge, (x - w / 2, y - h, w, h), 2, 9)
    title = {"start": "START CODE", "stall": "REBOOT CODE", "heat": "OVERHEATING", "jam": "BIT JAMMED",
             "rock": "HARD ROCK"}[o.phase]
    r.fonts.text(s, title, 8, edge, (x, y - h + 12), "mc")
    if not o.typer:
        r.fonts.text(s, "PRESS ACTION AT CONSOLE", 8, WHITE, (x, y - 34), "mc")
        r.fonts.text(s, "MOVE TO STEP AWAY", 8, (130, 150, 170), (x, y - 16), "mc")
        return
    if o.phase in ("start", "stall"):
        for i, key in enumerate(o.code):
            u = x - 80 + i * 32
            d.rect(s, RIM, (u - 13, y - 49, 26, 26), 0, 5)
            arrow(s, u, y - 36, key, LIME if i < o.typed else WHITE, 8)
        r.fonts.text(s, "TYPE WITH FIRE DIRECTIONS", 8, CYAN, (x, y - 11), "mc")
    elif o.phase == "heat":
        left = x - 90
        d.rect(s, (90, 40, 40), (left, y - 46, 180, 18), 0, 5)
        d.rect(s, LIME, (left + 180 * (o.zone - 0.11), y - 46, 180 * 0.22, 18))
        d.line(s, WHITE, (left + 180 * o.needle, y - 52), (left + 180 * o.needle, y - 22), 4)
        r.fonts.text(s, "ACTION IN THE GREEN  %d/%d" % (o.vents, o.VENTS), 8, CYAN, (x, y - 11), "mc")
    elif o.phase == "jam":
        cx_, cy_ = x - 66, y - 34
        lit = int(t * 9) % 4
        for i, key in enumerate("urdl"):
            dx, dy = ((0, -1), (1, 0), (0, 1), (-1, 0))[i]
            arrow(s, cx_ + dx * 17, cy_ + dy * 17, key, GOLD if i == lit else RIM, 7)
        d.rect(s, RIM, (x - 26, y - 46, 116, 18), 0, 5)
        d.rect(s, mix(HOT, LIME, o.grip), (x - 23, y - 43, int(110 * o.grip), 12))
        r.fonts.text(s, "SPIN THE STICK", 8, CYAN, (x + 32, y - 17), "mc")
    elif o.phase == "rock":
        d.circle(s, RIM, (x - 58, y - 36), 22)
        arrow(s, x - 58, y - 36, o.key, LIME if o.struck and o.flash > 0 else WHITE, 14)
        ring = 22 + 14 * (1 - o.beat / o.BEAT)
        d.circle(s, GOLD, (x - 58, y - 36), ring, 2)
        for i in range(o.BEATS):
            d.rect(s, LIME if i < o.beats else RIM, (x - 20 + i * 15, y - 46, 11, 20))
        r.fonts.text(s, "HIT THE ARROW", 8, CYAN, (x + 40, y - 14), "mc")


def mix(a, b, f):
    return tuple(int(u + (v - u) * f) for u, v in zip(a, b))


def draw(r, s, o, cx, cy, t):
    x, y = o.x - cx, o.y - cy
    w, h = s.get_size()
    if not (-420 < x < w + 420 and -420 < y < h + 420):
        return
    broke = o.done or o.phase == "breach"
    if o.depth > 0:
        cracks(s, x, y, o.depth)
    running = not o.done and (o.phase == "breach" or (o.phase == "drill" and o.active))
    place(r, y, _derrick, r, s, o, x, y, cx, cy, t, running, broke)


def _derrick(r, s, o, x, y, cx, cy, t, running, broke):
    machine(s, o, x, y, t, running, o.phase == "heat")
    if broke:
        grow = 1.0 if o.done else min(1.0, o.clock / 1.2)
        crystals(s, x, y, t, grow)
    if o.phase == "breach" and not o.done:                              # the geyser
        rng = random.Random(int(t * 20))
        tall = 260 * min(1.0, o.clock / 0.5)
        d.line(s, (120, 240, 255), (x, y - 220), (x, y - 220 - tall), 18)
        for _ in range(60):
            f = rng.random()
            u = x + rng.uniform(-1, 1) * (10 + 100 * f)
            v = y - 220 - tall + f * f * 190 + rng.uniform(-14, 14)
            col = rng.choice(((110, 240, 255), (205, 150, 255), (255, 226, 140)))
            d.polygon(s, col, [(u, v - 6), (u + 4, v), (u, v + 6), (u - 4, v)])
    tx, ty = o.terminal[0] - cx, o.terminal[1] - cy
    console(s, o, tx, ty, t)
    if o.done:
        return
    if o.phase != "start":
        gx = x - 150                                                    # depth gauge
        d.rect(s, INK, (gx - 9, y - 130, 18, 156), 0, 6)
        d.rect(s, CYAN, (gx - 5, y - 126, 10, 148 * o.depth))
        for mark, _ in ((0.25, 0), (0.5, 0), (0.75, 0)):
            d.line(s, WHITE, (gx - 9, y - 126 + 148 * mark), (gx + 9, y - 126 + 148 * mark), 2)
        r.fonts.text(s, "%dM" % (300 * o.depth), 8, CYAN, (gx, y + 38), "mc")
        col = LIME if o.hp > 55 else GOLD if o.hp > 25 else HOT
        d.rect(s, INK, (x - 52, y + 62, 104, 12), 0, 4)
        d.rect(s, col, (x - 49, y + 65, int(98 * o.hp / 100), 6))
        r.fonts.text(s, "DRILL HULL", 8, col, (x, y + 84), "mc")
    if o.asking():
        panel(r, s, o, tx, ty + 114, t)          # below the console, clear of the machine
