"""Train intercept art: the armoured train, the hover bikes, the cutscenes and the chase."""
import math
import random
import pygame as pg
import mission_style as ms
from world_depth import place

import train_chase as T

d = pg.draw
INK = (13, 17, 33)
RIM = (52, 68, 86)
IRON = (84, 92, 112)
STEEL = (122, 140, 164)
PALE = (188, 204, 218)
WHITE = (240, 250, 255)
CYAN = (76, 232, 249)
GOLD = (255, 188, 74)
HOT = (255, 80, 56)
LIME = (115, 254, 155)
PAINT = ((132, 62, 58), (86, 96, 66), (70, 84, 122), (58, 52, 68))
PLAYER = ((90, 200, 255), (255, 170, 60))


def plate(s, x, y, w, h, col, r=6):
    d.rect(s, INK, (x - 3, y - 3, w + 6, h + 6), 0, r + 2)
    ms.armor(s, x, y, w, h, col, r)


def turret(s, x, y, angle, dead):
    d.circle(s, INK, (x, y), 22)
    d.circle(s, RIM if dead else STEEL, (x, y), 18)
    if dead:
        d.line(s, INK, (x - 10, y - 10), (x + 10, y + 10), 5)
        return
    u, v = math.cos(angle), math.sin(angle)
    for side in (-5, 5):
        a = (x - v * side, y + u * side)
        d.line(s, INK, a, (a[0] + u * 32, a[1] + v * 32), 8)
        d.line(s, PALE, a, (a[0] + u * 31, a[1] + v * 31), 4)
    d.circle(s, HOT, (x, y), 7)


def car(s, i, x, y, t, dead=False, spin=0.0):
    """One car seen from above, with its front to the right. x is its left edge, y the track."""
    _, _, wide, half, _, _ = T.CARS[i]
    paint = (64, 56, 60) if dead else PAINT[i]
    dark = tuple(int(c * 0.6) for c in paint)
    light = tuple(min(255, int(c * 1.3) + 10) for c in paint)
    for u in (0.1, 0.28, 0.72, 0.9):                                    # wheels showing at the sides
        for side in (-1, 1):
            wx, wy = x + wide * u, y + side * (half + 2)
            plate(s, wx - 17, wy - 7, 34, 14, IRON, 4)
            roll = (spin * 90) % 11
            for k in range(3):
                d.line(s, PALE, (wx - 14 + k * 11 + roll, wy - 5), (wx - 14 + k * 11 + roll, wy + 5), 2)
    if i < 3:
        d.line(s, INK, (x + wide, y), (x + wide + 60, y), 16)           # coupling
        d.line(s, IRON, (x + wide, y), (x + wide + 60, y), 8)
    plate(s, x, y - half + 6, wide, half * 2 - 12, dark, 10)
    plate(s, x + 8, y - half + 14, wide - 16, half * 2 - 28, paint, 8)
    for end in (x+1, x+wide-9):
        for v in (y-26, y+13):
            d.rect(s, INK, (end, v, 8, 14))
            d.rect(s, IRON if dead else GOLD, (end+2, v+2, 4, 10))
    d.line(s, light, (x + 14, y - half + 18), (x + wide - 14, y - half + 18), 3)
    for u in range(int(x) + 16, int(x + wide) - 10, 18):               # rivets
        for v in (-half + 10, half - 10):
            d.circle(s, PALE, (u, y + v), 2)
    if i == 0:                                                          # armoured tail with a gun cupola
        for k in range(4):
            d.line(s, INK, (x + 26 + k * 16, y - 26), (x + 26 + k * 16, y + 26), 5)
        plate(s, x + 140, y - 30, 70, 60, dark)
        turret(s, x + 115, y, math.pi + math.sin(t * 1.3) * 0.5, dead)
    elif i == 1:                                                        # missile racks
        for k in range(2):
            u = x + 24 + k * 116
            plate(s, u, y - 30, 66, 60, IRON)
            for a in range(3):
                for b in range(2):
                    cx, cy = u + 13 + a * 20, y - 15 + b * 30
                    d.circle(s, INK, (cx, cy), 8)
                    if not dead:
                        d.circle(s, HOT if int(t * 3 + a + b) % 3 == 0 else GOLD, (cx, cy), 5)
        turret(s, x + 115, y, math.sin(t) * 1.6, dead)
    elif i == 2:                                                        # the vault
        plate(s, x + 34, y - 34, wide - 68, 68, (168, 130, 58))
        for k in range(1, 5):
            d.line(s, (110, 82, 40), (x + 34 + k * 40, y - 32), (x + 34 + k * 40, y + 32), 4)
        d.circle(s, INK, (x + wide / 2, y), 24)
        d.circle(s, GOLD, (x + wide / 2, y), 20)
        for k in range(4):
            a = k * math.pi / 2 + (0 if dead else t)
            d.line(s, INK, (x + wide / 2, y), (x + wide / 2 + math.cos(a) * 18, y + math.sin(a) * 18), 4)
        turret(s, x + 46, y, math.pi - 0.5 + math.sin(t) * 0.4, dead)
    else:                                                               # engine: cab, boiler, stacks, plough
        plate(s, x + 10, y - half + 14, 84, half * 2 - 28, dark)
        plate(s, x + 24, y - 32, 52, 64, CYAN if not dead else RIM)
        d.line(s, WHITE, (x + 34, y - 24), (x + 60, y - 4), 3)
        plate(s, x + 104, y - 36, 150, 72, IRON, 30)
        d.line(s, PALE, (x + 118, y - 22), (x + 240, y - 22), 5)
        for k in range(4):
            d.rect(s, GOLD, (x + 122 + k * 34, y - 36, 9, 72))
        for k in (0, 1):
            u = x + 150 + k * 66
            d.circle(s, INK, (u, y), 23)
            d.circle(s, STEEL, (u, y), 18)
            d.circle(s, INK, (u, y), 10)
            for n in range(6):                                          # smoke streaming back
                f = (t * 1.8 + n / 6 + k * 0.4) % 1
                col = (70, 62, 74) if not dead else (40, 36, 44)
                d.circle(s, col, (u - f * 150, y - 4 + math.sin(f * 9 + k) * 10), 6 + f * 10)
        nose = x + wide
        d.polygon(s, INK, [(nose - 22, y - half + 2), (nose + 46, y), (nose - 22, y + half - 2)])
        d.polygon(s, GOLD, [(nose - 16, y - half + 12), (nose + 36, y), (nose - 16, y + half - 12)])
        for k in (-28, 0, 28):
            d.line(s, INK, (nose - 16, y + k), (nose + 26, y + k * 0.25), 5)
        d.circle(s, INK, (nose - 30, y), 14)
        d.circle(s, WHITE, (nose - 30, y), 10)


_whole = None


def whole_train(t):
    """The entire train on its own surface, for the pass-by on the planet."""
    global _whole
    if _whole is None:
        _whole = pg.Surface((T.LENGTH + 120, 200), pg.SRCALPHA)
    _whole.fill((0, 0, 0, 0))
    for i in range(len(T.CARS)):
        car(_whole, i, 40 + T.CARS[i][1], 100, t, spin=t * 8)
    return _whole


def bike(s, x, y, col, t, face=None, rider=True):
    for side in (-1, 1):                                                # thruster trail
        f = (t * 9 + side) % 1
        d.line(s, CYAN, (x - 18, y + side * 6), (x - 34 - f * 16, y + side * 6), 4)
    d.ellipse(s, INK, (x - 27, y - 12, 56, 26))
    d.polygon(s, col, [(x - 22, y - 9), (x + 6, y - 7), (x + 28, y), (x + 6, y + 7), (x - 22, y + 9)])
    for side in (-1, 1):
        plate(s, x - 20, y + side * 11 - 4, 18, 8, IRON, 3)
        d.rect(s, col, (x-17, y+side*11-1, 9, 2))
    d.line(s, PALE, (x + 8, y - 11), (x + 8, y + 11), 4)
    d.circle(s, WHITE, (x + 22, y), 3)
    if rider:
        d.circle(s, INK, (x - 4, y), 11)
        d.circle(s, WHITE, (x - 4, y), 8)
        d.rect(s, col, (x - 2, y - 5, 7, 10), 0, 3)
        u, v = face or (1.0, 0.0)
        d.line(s, INK, (x - 2, y), (x - 2 + u * 20, y + v * 20), 6)
        d.line(s, PALE, (x - 2, y), (x - 2 + u * 19, y + v * 19), 2)


def boom(s, x, y, size, age):
    k = age / 0.5
    d.circle(s, HOT, (x, y), size * (0.4 + k), max(1, int(size * 0.5 * (1 - k))))
    d.circle(s, GOLD, (x, y), size * 0.6 * (1 - k))
    d.circle(s, WHITE, (x, y), size * 0.3 * (1 - k))


def planet_tracks(s, o, cx, cy):
    """Across the whole map on the surface."""
    y = o.line() - cy
    w = s.get_width()
    if not -60 < y < s.get_height() + 60:
        return
    d.rect(s, (60, 50, 52), (0, y - 27, w, 54))
    for u in range(-(cx % 26), w + 26, 26):
        d.rect(s, INK, (u, y - 25, 11, 50))
        d.rect(s, (130, 92, 64), (u + 2, y - 23, 7, 46))
    for side in (-15, 15):
        d.line(s, INK, (0, y + side), (w, y + side), 8)
        d.line(s, PALE, (0, y + side - 1), (w, y + side - 1), 3)


def console(r, s, o, cx, cy, t):
    planet_tracks(s, o, cx, cy)
    place(r, o.y - cy, _signal, r, s, o, o.x - cx, o.y - cy, t)


def _signal(r, s, o, x, y, t):
    d.ellipse(s, INK, (x - 34, y + 6, 68, 26))
    plate(s, x - 23, y - 31, 46, 50, RIM)
    d.rect(s, (60, 34, 30) if not o.done else (20, 60, 44), (x - 18, y - 27, 36, 22))
    d.line(s, INK, (x + 30, y - 66), (x + 30, y + 14), 8)               # signal post
    d.circle(s, INK, (x + 30, y - 68), 10)
    d.circle(s, LIME if o.done else HOT if int(t * 3) % 2 else (90, 40, 40), (x + 30, y - 68), 7)
    if not o.done and not o.g.dive:
        r.fonts.text(s, "INTERCEPT THE TRAIN", 8, GOLD, (x, y + 44), "mc")


def intro(r, c, o, t):
    """Cutscenes played out on the planet itself."""
    g, job, p = o.g, o.job, o.humans()[0]
    world = r.single_world
    r.theme(g.theme)
    cx, cy = r.draw_world(world, g, p, t)
    w, h = world.get_size()
    line = job.line() - cy
    if o.clock < T.PASS + 0.4:                                          # the train blows through
        k = o.clock / T.PASS
        train = pg.transform.smoothscale(whole_train(o.time), (int((T.LENGTH + 120) * 0.75), 150))
        x = -train.get_width() + k * (w + train.get_width())
        world.blit(train, (x, line - 75))
        for n in range(14):
            d.line(world, WHITE, ((n * 131 + o.time * 900) % w, line - 80 + (n * 47) % 160),
                   ((n * 131 + o.time * 900) % w + 40, line - 80 + (n * 47) % 160), 2)
    for n, q in enumerate(o.crew):
        x, y = job.x - cx - 80 + n * 160, job.y - cy + 34
        col = PLAYER[q.i]
        if o.clock < PASS_END:
            continue
        if o.clock < T.DROP:                                            # dropped like the pods
            k = (o.clock - PASS_END) / (T.DROP - PASS_END)
            high = y - (1 - k) * 420
            d.ellipse(world, INK, (x - 30 * k, y - 8 * k, 60 * k, 16 * k))
            d.line(world, GOLD, (x, high - 70), (x, high - 16), 16)
            d.line(world, WHITE, (x, high - 46), (x, high - 16), 6)
            plate(world, x - 26, high - 18, 52, 36, IRON, 12)
            d.rect(world, col, (x - 16, high - 6, 32, 8), 0, 3)
            continue
        if o.clock < T.DROP + 0.4:
            boom(world, x, y, 46, (o.clock - T.DROP))
        away = max(0.0, o.clock - T.LEAVE)
        bx = x + away * away * 300
        by = y + (job.line() - cy + (-52 if n % 2 == 0 else 52) - y) * min(1.0, away / 0.8)
        bike(world, bx, by, col, o.time, rider=o.mounted)
    pg.transform.scale(world, c.get_size(), c)
    r.fonts.text(c, "ACTION TO SKIP", 8, PALE, (900, 520), "mc")
    if o.clock > T.INTRO - 0.5:
        veil = pg.Surface(c.get_size())
        veil.set_alpha(int(255 * min(1.0, (o.clock - T.INTRO + 0.5) / 0.5)))
        c.blit(veil, (0, 0))


PASS_END = T.PASS + 0.3


def ground(s, o):
    base = o.g.theme["edge"]
    floor = tuple(min(255, int(v * 1.5) + 34) for v in base[:3])
    s.fill(floor)
    rng = random.Random(5)
    for n in range(150):
        x = (rng.randrange(1400) - o.scroll - o.cam) % 1400 - 200
        y = rng.randrange(540)
        size = rng.randint(3, 11)
        tone = rng.choice((-22, -12, 18))
        col = tuple(max(0, min(255, v + tone)) for v in floor)
        d.ellipse(s, col, (x, y, size * 2, size))
        if o.speed > 100:
            d.line(s, col, (x + size * 2, y + size // 2), (x + size * 2 + o.speed * 0.06, y + size // 2), 2)
    y = T.TRACK
    d.rect(s, (58, 48, 52), (0, y - 62, 960, 124))
    for u in range(int(-((o.scroll + o.cam) % 42)), 1000, 42):
        d.rect(s, INK, (u, y - 56, 18, 112))
        d.rect(s, (126, 90, 64), (u + 3, y - 53, 12, 106))
    for side in (-34, 34):
        d.line(s, INK, (0, y + side), (960, y + side), 12)
        d.line(s, PALE, (0, y + side - 2), (960, y + side - 2), 4)


def draw(r, c, o, t):
    if o.phase == "intro":
        intro(r, c, o, t)
        return
    s = pg.Surface((960, 540))
    ground(s, o)
    cam = o.cam
    for x, y, size in o.rocks:
        u = x - cam
        if u > 960:
            if int(o.time * 8) % 2:
                d.circle(s, HOT, (938, y), 13)
                r.fonts.text(s, "!", 16, WHITE, (938, y), "mc")
        elif u > -60:
            d.ellipse(s, INK, (u - size - 3, y - size - 3, size * 2 + 6, size * 2 + 6))
            d.circle(s, (130, 112, 108), (u, y), size)
            d.circle(s, (172, 154, 142), (u - size * 0.3, y - size * 0.3), size * 0.4)
    stopping = o.phase != "chase"
    for i, (name, left, wide, half, _, _) in enumerate(T.CARS):
        if -wide - 120 < left - cam < 1000:
            dead = stopping or i < o.car
            car(s, i, left - cam, T.TRACK, o.time, dead, o.scroll / 440)
            if dead and i != T.CARGO:
                for n in range(5):
                    f = (o.time * 1.2 + n / 5) % 1
                    d.circle(s, (52, 46, 56), (left - cam + wide * 0.4 - f * 120, T.TRACK - 14 - f * 50), 6 + f * 15)
    if o.phase == "chase":
        for i, spots in enumerate(o.spots):
            for x, y, hp in spots:
                u = x - cam
                if not -30 < u < 990:
                    continue
                if hp <= 0:
                    d.circle(s, INK, (u, y), 14)
                elif i == o.car:
                    pulse = 16 + math.sin(o.time * 8) * 3
                    d.circle(s, INK, (u, y), pulse + 3)
                    d.circle(s, HOT, (u, y), pulse)
                    d.circle(s, GOLD, (u, y), pulse * 0.6)
                    d.circle(s, WHITE, (u, y), 4)
                    d.rect(s, INK, (u - 18, y + (-32 if y < T.TRACK else 24), 36, 8))
                    d.rect(s, LIME, (u - 16, y + (-30 if y < T.TRACK else 26), int(32 * hp / T.CARS[i][5]), 4))
                elif i > o.car:                                         # still shielded
                    d.circle(s, INK, (u, y), 12)
                    d.circle(s, IRON, (u, y), 9)
    if o.phase in ("loot", "out"):
        left, wide, half = T.CARS[T.CARGO][1:4]
        d.rect(s, GOLD if int(o.time * 4) % 2 else WHITE,
               (left - cam - 8, T.TRACK - half - 8, wide + 16, half * 2 + 16), 4, 14)
    for x, side, age in o.jets:
        u, y0 = x - cam, T.TRACK + side * T.CARS[3][3]
        if age < 0.8:
            if int(age * 14) % 2:
                d.line(s, GOLD, (u, y0), (u, y0 + side * 135), 4)
                d.circle(s, GOLD, (u, y0 + side * 135), 7)
        else:
            for n in range(11):
                f = n / 10
                d.circle(s, (236, 240, 248), (u + math.sin(age * 30 + n) * 8, y0 + side * f * 135), 12 + f * 20)
    for x, y in o.mines:
        u = x - cam
        d.circle(s, INK, (u, y), 16)
        d.circle(s, IRON, (u, y), 12)
        for n in range(6):
            a = n * math.tau / 6 + o.time * 3
            d.line(s, INK, (u, y), (u + math.cos(a) * 18, y + math.sin(a) * 18), 4)
        d.circle(s, HOT if int(o.time * 8) % 2 else GOLD, (u, y), 5)
    for x, y, vx, vy, life in o.missiles:
        a = math.atan2(vy, vx)
        u, v = x - cam, y
        d.line(s, GOLD, (u - math.cos(a) * 24, v - math.sin(a) * 24), (u, v), 5)
        d.line(s, INK, (u - math.cos(a) * 9, v - math.sin(a) * 9), (u + math.cos(a) * 11, v + math.sin(a) * 11), 10)
        d.line(s, HOT, (u - math.cos(a) * 7, v - math.sin(a) * 7), (u + math.cos(a) * 9, v + math.sin(a) * 9), 5)
    for x, y, vx, vy, life in o.bullets:
        d.circle(s, INK, (x - cam, y), 8)
        d.circle(s, (255, 96, 180), (x - cam, y), 6)
        d.circle(s, WHITE, (x - cam, y), 2)
    for b in o.bikes:
        if b.wreck > 0:
            a = b.wreck * 9
            d.circle(s, IRON, (b.x - cam + math.cos(a) * 14, b.y + math.sin(a) * 14), 9)
            d.circle(s, PLAYER[b.p.i], (b.x - cam - math.cos(a) * 14, b.y - math.sin(a) * 14), 7)
            continue
        if b.inv <= 0 or int(t * 16) % 2:
            bike(s, b.x - cam, b.y, PLAYER[b.p.i], o.time + b.p.i, b.face)
    for x, y, vx, vy, life in o.shots:
        d.line(s, GOLD, (x - cam, y), (x - cam - vx * 0.022, y - vy * 0.022), 5)
        d.circle(s, WHITE, (x - cam, y), 3)
    for x, y, size, age in o.booms:
        boom(s, x - cam, y, size, age)
    if o.shake > 0:
        c.fill(INK)
        c.blit(s, (random.randint(-5, 5), random.randint(-5, 5)))
    else:
        c.blit(s, (0, 0))
    hud(r, c, o)


def hud(r, c, o):
    f = r.fonts
    for k, b in enumerate(o.bikes):
        x = 14 + k * 236
        d.rect(c, INK, (x, 10, 224, 34), 0, 7)
        f.text(c, b.p.name, 12, PLAYER[b.p.i], (x + 10, 27), "ml")
        d.rect(c, (70, 30, 44), (x + 58, 19, 154, 16))
        d.rect(c, LIME if b.hp > 35 else HOT, (x + 58, 19, int(154 * max(0, b.hp) / 100), 16))
    d.rect(c, INK, (700, 10, 246, 34), 0, 7)
    for i in range(len(T.CARS)):
        done = i < o.car or o.phase != "chase"
        d.rect(c, LIME if done else HOT if i == o.car else RIM, (712 + i * 56, 19, 48, 16), 0, 4)
    f.text(c, "TAIL            ENGINE", 8, PALE, (823, 54), "mc")
    goal = {"chase": "DESTROY THE " + T.CARS[o.car][0], "stop": "IT'S STOPPING",
            "loot": "DRIVE TO THE CARGO CAR AND PRESS ACTION", "out": "CARGO SECURED"}[o.phase]
    d.rect(c, INK, (250, 500, 460, 30), 0, 7)
    f.text(c, goal, 8, GOLD, (480, 515), "mc")
    if o.phase == "loot" and any(o.by_cargo(b) for b in o.bikes if not b.p.cpu):
        f.text(c, "ACTION: GRAB THE CARGO", 12, WHITE, (480, 470), "mc")
    if o.until > 0:
        f.text(c, o.message, 16, WHITE, (480, 80), "mc")
    if o.phase == "chase" and o.clock < 0.6:
        veil = pg.Surface(c.get_size())
        veil.set_alpha(int(255 * (1 - o.clock / 0.6)))
        c.blit(veil, (0, 0))
    if o.phase == "out":
        veil = pg.Surface(c.get_size())
        veil.set_alpha(int(255 * min(1.0, o.clock / 1.5)))
        c.blit(veil, (0, 0))
