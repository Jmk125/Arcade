"""Art for the buried tomb."""
import math
import random
import pygame as pg

import tomb as T

d = pg.draw
INK = (14, 11, 20)
STONE = (112, 90, 72)
DARKSTONE = (66, 52, 48)
SAND = (178, 144, 96)
GOLD = (255, 204, 84)
WHITE = (250, 244, 224)
HOT = (255, 90, 60)
LIME = (130, 250, 160)
TEAL = (80, 230, 225)
GLYPH = ((255, 120, 90), (110, 230, 140), (100, 200, 255), (255, 214, 90))
PLAYER = ((90, 200, 255), (255, 170, 60))

_floor = None


def glyph(s, k, x, y, col, r=12):
    if k == 0:                                      # sun
        d.circle(s, col, (x, y), r * 0.55)
        for i in range(8):
            a = i * math.tau / 8
            d.line(s, col, (x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7),
                   (x + math.cos(a) * r * 1.1, y + math.sin(a) * r * 1.1), 3)
    elif k == 1:                                    # eye
        d.polygon(s, col, [(x - r, y), (x, y - r * 0.7), (x + r, y), (x, y + r * 0.7)], 3)
        d.circle(s, col, (x, y), r * 0.3)
    elif k == 2:                                    # wave
        for off in (-r * 0.4, r * 0.4):
            d.lines(s, col, False, [(x - r + i * r / 2, y + off + (-4 if i % 2 else 4)) for i in range(5)], 3)
    else:                                           # pyramid
        d.polygon(s, col, [(x - r, y + r * 0.7), (x, y - r), (x + r, y + r * 0.7)], 3)
        d.line(s, col, (x - r * 0.5, y), (x + r * 0.5, y), 3)


def floor():
    """The stonework, painted once."""
    global _floor
    if _floor:
        return _floor
    f = pg.Surface((T.W, 360))
    f.fill(INK)
    rng = random.Random(8)
    for x in range(0, T.W, 40):
        for y in range(30, 350, 40):
            low, high = T.TIGHT if T.CORRIDOR[0] <= x < T.CORRIDOR[1] else (T.TOP, T.BOTTOM)
            inside = low - 20 < y + 20 < high + 20
            base = SAND if inside else DARKSTONE
            j = rng.randint(-12, 10)
            col = tuple(max(0, min(255, int(c * (0.62 if inside else 0.8)) + j)) for c in base)
            d.rect(f, col, (x + 1, y + 1, 38, 38), 0, 4)
            if rng.random() < 0.12:
                d.line(f, INK, (x + rng.randint(4, 36), y + 6), (x + rng.randint(4, 36), y + 30), 1)
    for x in range(30, T.W, 160):                   # wall carvings
        low, high = T.TIGHT if T.CORRIDOR[0] <= x < T.CORRIDOR[1] else (T.TOP, T.BOTTOM)
        for y in (low - 28, high + 28):
            d.rect(f, INK, (x - 17, y - 14, 34, 28), 0, 4)
            glyph(f, rng.randrange(4), x, y, (130, 102, 66), 9)
    for x in (T.CORRIDOR[0], T.CORRIDOR[1]):
        for y in (20, T.TIGHT[1] + 12):
            d.rect(f, INK, (x - 14, y, 28, 98))
            d.rect(f, STONE, (x - 10, y + 4, 20, 90))
            for j in range(5):
                d.rect(f, INK, (x-10, y+8+j*18, 20, 3))
                d.rect(f, SAND, (x-9, y+11+j*18, 16, 2))
    _floor = f
    return f


def torch(s, x, y, t, k):
    d.rect(s, (90, 60, 40), (x - 3, y, 6, 14))
    for r, col in ((9, (180, 70, 30)), (6, (255, 150, 40)), (3, (255, 236, 150))):
        d.circle(s, col, (x + math.sin(t * 9 + k) * 2, y - 2 - math.sin(t * 13 + k * 2) * 2), r)


def spikes(s, o, x0, t):
    for k, left in enumerate(T.BANDS):
        x = left - x0
        if not -70 < x < 660:
            continue
        up, warn = o.spikes_up(k), o.spikes_warning(k)
        d.rect(s, (52, 40, 40), (x, T.TOP - 8, T.BAND, T.BOTTOM - T.TOP + 16), 0, 4)
        d.rect(s, HOT if up else GOLD if warn else DARKSTONE, (x, T.TOP - 8, T.BAND, T.BOTTOM - T.TOP + 16), 2, 4)
        for i in range(3):
            for j in range(9):
                u, v = x + 11 + i * 17, T.TOP + 4 + j * 29
                if up:
                    d.polygon(s, INK, [(u - 7, v + 8), (u, v - 14), (u + 7, v + 8)])
                    d.polygon(s, (208, 218, 226), [(u - 4, v + 6), (u, v - 11), (u + 4, v + 6)])
                else:
                    d.circle(s, INK, (u, v + 4), 3)


def door(r, s, o, x0, t):
    x = T.DOOR - x0
    if not -260 < x < 700:
        return
    for k, (u, v) in enumerate(T.TILES):
        u -= x0
        held = k in o.on.values()
        d.rect(s, INK, (u - T.TILE - 3, v - T.TILE - 3, T.TILE * 2 + 6, T.TILE * 2 + 6), 0, 8)
        lit = held or o.showing() == k
        d.rect(s, tuple(c // 2 for c in GLYPH[k]) if lit else STONE, (u - T.TILE, v - T.TILE, T.TILE * 2, T.TILE * 2), 0, 6)
        glyph(s, k, u, v, WHITE if lit else GLYPH[k], 17)
    if o.door:
        for y in (T.TOP - 40, T.BOTTOM - 6):
            d.rect(s, STONE, (x - 14, y, 28, 46))
        return
    d.rect(s, INK, (x - 20, T.TOP - 40, 40, T.BOTTOM - T.TOP + 80))
    d.rect(s, STONE, (x - 15, T.TOP - 36, 30, T.BOTTOM - T.TOP + 72))
    now = o.showing()
    d.rect(s, INK, (x - 76, 26, 66, 66), 0, 10)
    d.rect(s, GLYPH[now] if now is not None else STONE, (x - 76, 26, 66, 66), 3, 10)
    if now is not None:
        glyph(s, now, x - 43, 59, GLYPH[now], 22)
    for i in range(len(o.sequence)):
        d.circle(s, INK, (x, 104 + i * 40), 9)
        d.circle(s, LIME if i < o.entered else DARKSTONE, (x, 104 + i * 40), 6)


def mummy(s, x, y, age):
    wob = math.sin(age * 8) * 2
    d.ellipse(s, INK, (x - 14, y + 8, 28, 9))
    for side in (-1, 1):
        d.line(s, INK, (x + side * 7, y - 2), (x + side * 17, y + 4 + side * wob), 6)
        d.line(s, (214, 204, 170), (x + side * 7, y - 2), (x + side * 16, y + 4 + side * wob), 3)
    d.ellipse(s, INK, (x - 11 + wob, y - 17, 22, 31))
    d.ellipse(s, (214, 204, 170), (x - 9 + wob, y - 15, 18, 27))
    for k in range(4):
        d.line(s, (148, 134, 108), (x - 8 + wob, y - 10 + k * 6), (x + 8 + wob, y - 13 + k * 6), 2)
    for side in (-4, 4):
        d.circle(s, HOT, (x + side + wob, y - 8), 2)


def draw(r, c, o, t):
    s = pg.Surface((640, 360))
    cam = int(o.camera())
    s.blit(floor(), (0, 0), (cam, 0, 640, 360))
    for k, x in enumerate(range(120, T.W, 220)):
        if -20 < x - cam < 660:
            low, high = T.TIGHT if T.CORRIDOR[0] <= x < T.CORRIDOR[1] else (T.TOP, T.BOTTOM)
            torch(s, x - cam, low - 30, o.time, k)
    # stairs
    sx, sy = T.STAIRS[0] - cam, T.STAIRS[1]
    for i in range(6):
        d.rect(s, INK, (sx - 46 + i * 3, sy - 44 + i * 2, 66 - i * 6, 88 - i * 4), 0, 4)
        d.rect(s, (90 + i * 26, 76 + i * 22, 62 + i * 14), (sx - 43 + i * 3, sy - 41 + i * 2, 60 - i * 6, 82 - i * 4), 2)
    spikes(s, o, cam, o.time)
    for k, x in enumerate(T.DARTS):
        y = T.TOP - 24 if k % 2 == 0 else T.BOTTOM + 24
        if -30 < x - cam < 670:
            d.rect(s, INK, (x - cam - 17, y - 15, 34, 30), 0, 6)
            d.rect(s, STONE, (x - cam - 14, y - 12, 28, 24), 0, 5)
            d.circle(s, INK, (x - cam, y), 7)
            d.circle(s, HOT if (o.time + k * 0.37) % 1.75 > 1.45 else DARKSTONE, (x - cam, y), 4)
            d.line(s, (96, 68, 52), (x - cam, T.TOP), (x - cam, T.BOTTOM), 1)
    for x, y, vy in o.darts:
        u, way = x - cam, 1 if vy > 0 else -1
        d.line(s, INK, (u, y - way * 14), (u, y + way * 5), 6)
        d.line(s, TEAL, (u, y - way * 13), (u, y + way * 3), 2)
        d.polygon(s, WHITE, [(u - 4, y), (u, y + way * 9), (u + 4, y)])
    door(r, s, o, cam, o.time)
    for x, y in T.COFFINS:
        if -40 < x - cam < 680:
            open_ = o.phase != "in"
            d.rect(s, INK, (x - cam - 20, y - 27, 40, 54), 0, 14)
            d.rect(s, DARKSTONE if open_ else (196, 150, 60), (x - cam - 16, y - 23, 32, 46), 0, 11)
            if not open_:
                d.circle(s, INK, (x - cam, y - 9), 8)
                d.circle(s, GOLD, (x - cam, y - 9), 6)
                d.line(s, INK, (x - cam - 10, y + 5), (x - cam + 10, y + 5), 3)
    # the relic on its plinth
    rx, ry = T.RELIC[0] - cam, T.RELIC[1]
    if -60 < rx < 700:
        d.rect(s, INK, (rx - 27, ry - 6, 54, 34), 0, 6)
        d.rect(s, STONE, (rx - 23, ry - 3, 46, 27), 0, 4)
        if not o.carrier:
            for i in range(10):
                a = i * math.tau / 10 + t
                d.line(s, (130, 104, 56), (rx, ry - 20), (rx + math.cos(a) * 44, ry - 20 + math.sin(a) * 44), 2)
            idol(s, rx, ry - 14 + math.sin(t * 3) * 3)
    for x, y, left in o.rubble:
        u = x - cam
        size = 26 * (1.1 - left)
        d.ellipse(s, INK, (u - size, y - size * 0.6, size * 2, size * 1.2))
        d.ellipse(s, HOT, (u - 26, y - 16, 52, 32), 2)
        d.circle(s, INK, (u, y - left * 230), 13)
        d.circle(s, STONE, (u, y - left * 230), 10)
    for m in o.mummies:
        mummy(s, m[0] - cam, m[1], m[3])
    for p in sorted(o.crew, key=lambda p: o.pos[p.i][1]):
        x, y = o.pos[p.i]
        u = x - cam
        fx, fy = o.face[p.i]
        way = int(round(math.atan2(fx, -fy) / (math.pi / 4))) % 8
        d.ellipse(s, INK, (u - 12, y + 7, 24, 9))
        if p.inv <= 0 or int(t * 18) % 2:
            img = r.player_sprite(p.i, way, o.step[p.i], p.flash > 0, p.suit)
            s.blit(img, img.get_rect(center=(u, y - 2)))
        if o.carrier is p:
            idol(s, u, y - 28)
    for x, y, vx, vy, life in o.shots:
        d.line(s, GOLD, (x - cam, y), (x - cam - vx * 0.025, y - vy * 0.025), 4)
        d.circle(s, WHITE, (x - cam, y), 2)
    if o.boulder:
        x, spin = o.boulder[0] - cam, o.boulder[2]
        y = (T.TIGHT[0] + T.TIGHT[1]) / 2
        d.ellipse(s, INK, (x - 56, y + 28, 112, 36))
        d.circle(s, INK, (x, y), T.BOULDER + 12)
        d.circle(s, STONE, (x, y), T.BOULDER + 8)
        for i in range(6):
            a = spin + i * math.tau / 6
            far = 22 + 16 * (i % 2)
            d.circle(s, DARKSTONE, (x + math.cos(a) * far, y + math.sin(a) * far), 9)
            d.line(s, INK, (x + math.cos(a) * 12, y + math.sin(a) * 12),
                   (x + math.cos(a + 0.35) * 52, y + math.sin(a + 0.35) * 52), 2)
        d.circle(s, SAND, (x - 18, y - 22), 7)
    for x, y, age in o.dust:
        d.circle(s, (150, 126, 100), (x - cam, y), max(1, 7 * (1 - age)))
    if o.phase == "out" and o.wall - cam < 660:          # the collapse
        x = o.wall - cam
        rng = random.Random(int(o.wall // 9))
        d.rect(s, INK, (x, 0, 660 - x, 360))
        for y in range(10, 360, 26):
            for k in range(3):
                u = x + k * 34 + rng.uniform(-10, 14)
                v = y + rng.uniform(-8, 8)
                rad = rng.uniform(15, 25)
                d.circle(s, INK, (u, v), rad + 3)
                d.circle(s, STONE if k == 0 else DARKSTONE, (u, v), rad)
    if o.shake > 0:
        c.fill(INK)
        c.blit(pg.transform.scale(s, c.get_size()), (random.randint(-5, 5), random.randint(-5, 5)))
    else:
        pg.transform.scale(s, c.get_size(), c)
    hud(r, c, o, t)


def idol(s, x, y):
    d.polygon(s, INK, [(x - 13, y + 11), (x - 9, y - 7), (x, y - 16), (x + 9, y - 7), (x + 13, y + 11)])
    d.polygon(s, GOLD, [(x - 10, y + 9), (x - 6, y - 6), (x, y - 12), (x + 6, y - 6), (x + 10, y + 9)])
    d.circle(s, TEAL, (x, y - 2), 4)
    d.circle(s, WHITE, (x - 2, y - 4), 1)


def hud(r, c, o, t):
    f = r.fonts
    for k, p in enumerate(o.crew):
        x = 14 if k == 0 else 726
        d.rect(c, INK, (x, 10, 220, 40), 0, 7)
        f.text(c, p.name, 12, PLAYER[p.i], (x + 12, 30), "ml")
        d.rect(c, (70, 30, 44), (x + 56, 22, 150, 16))
        d.rect(c, LIME if p.hp > 35 else HOT, (x + 56, 22, int(150 * max(0, p.hp) / p.mhp), 16))
    goal = ("GET THE RELIC OUT" if o.phase == "out" else "STEP ON THE TILES IN THE ORDER THE DOOR SHOWS"
            if not o.door and any(o.pos[p.i][0] > 1880 for p in o.humans()) else "FIND THE RELIC")
    d.rect(c, INK, (250, 500, 460, 30), 0, 7)
    f.text(c, goal, 8, GOLD, (480, 515), "mc")
    if o.phase == "in" and any(math.dist(o.pos[p.i], T.RELIC) < 52 for p in o.humans()):
        f.text(c, "ACTION: TAKE THE RELIC", 12, WHITE, (480, 470), "mc")
    if o.until > 0:
        f.text(c, o.message, 16, HOT if o.phase == "out" else WHITE, (480, 72), "mc")
    if o.clock < 1.0 and o.phase == "in":
        veil = pg.Surface(c.get_size())
        veil.set_alpha(int(255 * (1 - o.clock)))
        c.blit(veil, (0, 0))
    if o.phase == "up":
        veil = pg.Surface(c.get_size())
        veil.set_alpha(int(255 * min(1.0, o.clock / 1.5)))
        c.blit(veil, (0, 0))


def entrance(r, s, o, cx, cy, t):
    """On the surface, once the three ruins are dug: stairs going down."""
    x, y = o.x - cx, o.y - cy
    d.ellipse(s, INK, (x - 66, y - 34, 132, 86))
    d.ellipse(s, STONE, (x - 60, y - 30, 120, 76))
    d.ellipse(s, SAND, (x-56, y-27, 112, 69), 3)
    d.rect(s, INK, (x-36, y-20, 72, 54), 0, 6)
    for side in (-1, 1):
        glyph(s, 1, x+side*45, y+5, GOLD, 6)
    for i in range(5):
        d.rect(s, (150 - i * 30, 122 - i * 25, 84 - i * 17), (x - 34 + i * 4, y - 18 + i * 10, 68 - i * 8, 10))
        d.rect(s, (205-i*40, 167-i*32, 117-i*22), (x-34+i*4, y-18+i*10, 68-i*8, 2))
    for side in (-1, 1):
        d.rect(s, INK, (x + side * 62 - 9, y - 52, 18, 66), 0, 4)
        d.rect(s, SAND, (x + side * 62 - 6, y - 49, 12, 60), 0, 3)
        torch(s, x + side * 62, y - 58, t, side)
    if not o.done:
        r.fonts.text(s, "ENTER THE TOMB", 8, GOLD, (x, y + 66), "mc")
