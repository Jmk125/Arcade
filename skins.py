"""Drawing for the WOODGRAIN 1977, VECTOR, ARCADE MARQUEE and BLACK 16-BIT themes.

All on the launcher's 480 x 270 canvas.  Each theme has a background, a title, a panel, a selection bar and a
frame for the cover art; the launcher does the rest (lists, pop-ups, controller screens) from the theme colours.
The pictures are drawn here in code: no real product's logos or artwork.
"""
import math
import random

import pygame

KINDS = {"wood", "vector", "marquee", "black16"}
W, H = 480, 270

_cache = {}


def _cached(name, make):
    if name not in _cache:
        _cache[name] = make()
    return _cache[name]


def _centred(app, text, y, colour, under):
    for (dx, dy), c in zip(((2, 2), (0, 0)), (under, colour)):
        app.text(text, app.f_big, c, (W // 2 - app.f_big.size(text)[0] / 2 + dx, y + dy))


# ----------------------------------------------------------------------------- woodgrain
STRIPES = ((204, 52, 36), (232, 112, 32), (240, 170, 40), (246, 214, 80))


def _wood():
    rnd = random.Random(77)
    surf = pygame.Surface((W, H))
    surf.fill((112, 68, 36))
    y = 0
    while y < H:
        shade = rnd.choice(((96, 56, 28), (128, 80, 42), (86, 50, 26), (138, 90, 50), (104, 62, 32)))
        wave, phase = rnd.uniform(0.6, 2.6), rnd.uniform(0, 6)
        points = [(x, y + math.sin(x / 55 + phase) * wave + math.sin(x / 17 + phase * 2) * 0.6) for x in range(0, W + 8, 8)]
        pygame.draw.lines(surf, shade, False, points, rnd.choice((1, 1, 2)))
        y += rnd.randint(2, 4)
    for _ in range(5):                                   # a few knots
        cx, cy = rnd.randrange(W), rnd.randrange(H)
        for i in range(3):
            pygame.draw.ellipse(surf, (84, 48, 24), (cx - 4 - i * 5, cy - 1 - i * 2, 8 + i * 10, 3 + i * 4), 1)
    return surf


def _wood_background(app, t):
    app.screen.blit(_cached("wood", _wood), (0, 0))
    pygame.draw.rect(app.screen, (22, 16, 12), (0, 0, W, 30))
    for i, colour in enumerate(STRIPES):
        pygame.draw.rect(app.screen, colour, (0, 30 + i * 2, W, 2))
    pygame.draw.rect(app.screen, (22, 16, 12), (0, 240, W, 30))
    pygame.draw.line(app.screen, (196, 160, 96), (0, 239), (W, 239))


def _wood_title(app, t):
    _centred(app, app.title_raw.upper(), 2, (246, 226, 180), (150, 60, 20))
    for side in (24, W - 84):                            # speaker slats
        for x in range(side, side + 60, 6):
            pygame.draw.rect(app.screen, (70, 54, 42), (x, 8, 3, 15))


def _wood_panel(app, r, border):
    pygame.draw.rect(app.screen, (60, 34, 16), r.inflate(6, 6), border_radius=6)
    pygame.draw.rect(app.screen, (24, 18, 14), r, border_radius=4)
    pygame.draw.rect(app.screen, (196, 160, 96), r, 1, border_radius=4)


def _wood_select(app, r, t, arrow):
    pygame.draw.rect(app.screen, (232, 112, 32), r)
    pygame.draw.rect(app.screen, (246, 214, 80), (r.x, r.y, r.w, 2))
    pygame.draw.rect(app.screen, (204, 52, 36), (r.x, r.bottom - 2, r.w, 2))
    if arrow:
        pygame.draw.rect(app.screen, (24, 18, 14), (r.x + 6, r.centery - 3, 6, 6))


def _wood_frame(app, r):
    for i, colour in enumerate(STRIPES[::-1]):
        pygame.draw.rect(app.screen, colour, r.inflate(2 + i * 2, 2 + i * 2), 1)


# ----------------------------------------------------------------------------- vector
BEAM, GLOW = (170, 236, 255), (24, 70, 104)


def _glow_lines(screen, points, closed=True, colour=BEAM, glow=GLOW):
    pygame.draw.lines(screen, glow, closed, points, 3)
    pygame.draw.lines(screen, colour, closed, points, 1)


def _rocks():
    rnd = random.Random(5)
    rocks = []
    for _ in range(9):
        size = rnd.choice((7, 11, 18))
        shape = [(math.cos(i * math.pi / 5) * size * rnd.uniform(.65, 1.15),
                  math.sin(i * math.pi / 5) * size * rnd.uniform(.65, 1.15)) for i in range(10)]
        rocks.append((shape, rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(-9, 9), rnd.uniform(-6, 6),
                      rnd.uniform(-.4, .4)))
    return rocks


def _vector_background(app, t):
    app.screen.fill((0, 2, 6))
    for x, y, phase in app.stars:
        b = 60 + int(60 * (0.5 + 0.5 * math.sin(t * 1.5 + phase)))
        app.screen.set_at((x, (y * 9 // 5) % H), (b, b, b + 30))
    for shape, x, y, vx, vy, spin in _cached("rocks", _rocks):
        cx, cy, a = (x + vx * t) % (W + 40) - 20, (y + vy * t) % (H + 40) - 20, spin * t
        points = [(cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a))
                  for px, py in shape]
        _glow_lines(app.screen, points, colour=(70, 110, 140), glow=(12, 30, 48))


def _vector_title(app, t):
    title = app.title_raw.upper()
    w = app.f_big.size(title)[0]
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        app.text(title, app.f_big, (34, 96, 140), (W / 2 - w / 2 + dx, 4 + dy))
    app.text(title, app.f_big, (232, 250, 255), (W / 2 - w / 2, 4))
    for left, step in ((W / 2 - w / 2 - 26, -1), (W / 2 + w / 2 + 26, 1)):    # a little ship each side
        _glow_lines(app.screen, [(left - step * 9, 17), (left + step * 9, 10), (left + step * 4, 17),
                                 (left + step * 9, 24)])
        _glow_lines(app.screen, [(left + step * 16, 17), (left + step * 130, 17)], False)


def _vector_panel(app, r, border):
    pygame.draw.rect(app.screen, (0, 6, 14), r)
    c = 8                                                # cut corners
    _glow_lines(app.screen, [(r.x + c, r.y), (r.right - c, r.y), (r.right - 1, r.y + c), (r.right - 1, r.bottom - c),
                             (r.right - c, r.bottom - 1), (r.x + c, r.bottom - 1), (r.x, r.bottom - c), (r.x, r.y + c)])


def _vector_select(app, r, t, arrow):
    pygame.draw.rect(app.screen, (10, 46, 72), r)
    _glow_lines(app.screen, [r.topleft, (r.right - 1, r.y), (r.right - 1, r.bottom - 1), (r.x, r.bottom - 1)],
                colour=(255, 255, 255), glow=(60, 150, 200))
    if arrow:
        y = r.centery
        _glow_lines(app.screen, [(r.x + 14, y), (r.x + 5, y - 5), (r.x + 8, y), (r.x + 5, y + 5)])


def _vector_frame(app, r):
    r = r.inflate(4, 4)
    for corner, dx, dy in ((r.topleft, 1, 1), (r.topright, -1, 1), (r.bottomright, -1, -1), (r.bottomleft, 1, -1)):
        x, y = corner
        _glow_lines(app.screen, [(x + dx * 16, y), (x, y), (x, y + dy * 12)], False)


# ----------------------------------------------------------------------------- arcade marquee
def _marquee_background(app, t):
    app.screen.fill((46, 8, 22))
    for x in range(0, W, 24):                            # curtain folds
        pygame.draw.rect(app.screen, (62, 12, 28), (x, 0, 10, H))
        pygame.draw.rect(app.screen, (36, 6, 18), (x + 16, 0, 5, H))


def _marquee_title(app, t):
    sign = pygame.Rect(100, 6, W - 200, 28)
    pygame.draw.rect(app.screen, (22, 14, 30), sign.inflate(16, 10), border_radius=7)
    pygame.draw.rect(app.screen, (255, 236, 170), sign, border_radius=3)
    pygame.draw.rect(app.screen, (255, 250, 222), sign.inflate(-30, -12), border_radius=8)
    _centred(app, app.title_raw.upper(), 6, (196, 24, 48), (240, 170, 60))
    bulbs = [(x, sign.y - 3) for x in range(sign.x - 3, sign.right + 4, 14)]
    bulbs += [(sign.right + 4, sign.centery)]
    bulbs += [(x, sign.bottom + 2) for x in range(sign.right + 3, sign.x - 4, -14)]
    bulbs += [(sign.x - 4, sign.centery)]
    for i, spot in enumerate(bulbs):                     # chasing lights
        lit = (i - int(t * 7)) % 3 == 0
        pygame.draw.circle(app.screen, (255, 244, 150) if lit else (150, 92, 30), spot, 2)
    for x in (40, W - 40):                               # a star each side
        points = [(x + math.sin(i * math.pi / 5) * (13 if i % 2 == 0 else 5),
                   20 - math.cos(i * math.pi / 5) * (13 if i % 2 == 0 else 5)) for i in range(10)]
        pygame.draw.polygon(app.screen, (250, 196, 60), points)


def _marquee_panel(app, r, border):
    pygame.draw.rect(app.screen, (210, 150, 40), r.inflate(4, 4), border_radius=6)
    pygame.draw.rect(app.screen, (20, 14, 40), r, border_radius=4)
    pygame.draw.rect(app.screen, (250, 206, 90), r, 1, border_radius=4)


def _marquee_select(app, r, t, arrow):
    pygame.draw.rect(app.screen, (250, 196, 60), r, border_radius=4)
    pygame.draw.rect(app.screen, (255, 244, 190), r, 1, border_radius=4)
    if arrow:
        a = int(math.sin(t * 8) * 2)
        pygame.draw.polygon(app.screen, (196, 24, 48),
                            [(r.x + 5 + a, r.centery - 5), (r.x + 12 + a, r.centery), (r.x + 5 + a, r.centery + 5)])


def _marquee_frame(app, r):
    pygame.draw.rect(app.screen, (250, 206, 90), r.inflate(6, 6), 2, border_radius=3)
    for x, y in (r.inflate(4, 4).topleft, r.inflate(4, 4).topright, r.inflate(4, 4).bottomleft,
                 r.inflate(4, 4).bottomright):
        pygame.draw.circle(app.screen, (255, 250, 210), (x, y), 3)


# ----------------------------------------------------------------------------- black 16-bit
RED, BLUE = (214, 30, 44), (36, 92, 214)


def _black16_background(app, t):
    app.screen.fill((8, 8, 11))
    for y in range(0, 110):                              # the gloss on a black lid
        v = int(34 * (1 - y / 110))
        pygame.draw.line(app.screen, (8 + v, 8 + v, 11 + v), (0, y), (W, y))
    for i in range(10):                                  # round vent grooves, mostly behind the panels
        pygame.draw.circle(app.screen, (30, 30, 36), (W // 2, 372), 132 + i * 9, 1)
    pygame.draw.rect(app.screen, RED, (0, 34, W, 2))
    pygame.draw.rect(app.screen, (190, 192, 200), (0, 36, W, 1))


def _black16_title(app, t):
    title = app.title_raw.upper()
    w = app.f_big.size(title)[0]
    for dy, colour in ((2, BLUE), (1, (120, 124, 140)), (0, (236, 238, 246))):
        app.text(title, app.f_big, colour, (18 + dy, 3 + dy))
    x = 32 + w
    for i, colour in enumerate((BLUE, BLUE, RED)):
        left = x + i * 12
        pygame.draw.polygon(app.screen, colour, [(left + 10, 8), (left + 18, 8), (left + 8, 27), (left, 27)])
    text = "16-BIT"
    app.text(text, app.f_med, (190, 192, 200), (W - 18 - app.f_med.size(text)[0], 11))


def _black16_panel(app, r, border):
    pygame.draw.rect(app.screen, (20, 20, 26), r, border_radius=5)
    pygame.draw.rect(app.screen, (96, 98, 110), r, 1, border_radius=5)
    pygame.draw.line(app.screen, (176, 178, 190), (r.x + 5, r.y), (r.right - 6, r.y))
    pygame.draw.line(app.screen, BLUE, (r.x + 10, r.bottom - 1), (r.right - 11, r.bottom - 1))


def _black16_select(app, r, t, arrow):
    pygame.draw.rect(app.screen, BLUE, r)
    pygame.draw.rect(app.screen, (110, 160, 255), (r.x, r.y, r.w, 1))
    pygame.draw.rect(app.screen, RED, (r.x, r.y, 4, r.h))
    if arrow:
        pygame.draw.polygon(app.screen, (255, 255, 255),
                            [(r.x + 9, r.centery - 4), (r.x + 15, r.centery), (r.x + 9, r.centery + 4)])


def _black16_frame(app, r):
    pygame.draw.rect(app.screen, (176, 178, 190), r.inflate(4, 4), 1)
    pygame.draw.rect(app.screen, RED, (r.x - 2, r.y - 2, 30, 2))
    pygame.draw.rect(app.screen, BLUE, (r.right - 28, r.bottom, 30, 2))


# ----------------------------------------------------------------------------- what the launcher calls
def background(app, kind, t):
    {"wood": _wood_background, "vector": _vector_background, "marquee": _marquee_background,
     "black16": _black16_background}[kind](app, t)


def title(app, kind, t):
    {"wood": _wood_title, "vector": _vector_title, "marquee": _marquee_title, "black16": _black16_title}[kind](app, t)


def panel(app, kind, rect, border):
    {"wood": _wood_panel, "vector": _vector_panel, "marquee": _marquee_panel,
     "black16": _black16_panel}[kind](app, pygame.Rect(rect), border)


def select(app, kind, rect, t, arrow):
    {"wood": _wood_select, "vector": _vector_select, "marquee": _marquee_select,
     "black16": _black16_select}[kind](app, pygame.Rect(rect), t, arrow)


def frame(app, kind, rect):
    {"wood": _wood_frame, "vector": _vector_frame, "marquee": _marquee_frame,
     "black16": _black16_frame}[kind](app, pygame.Rect(rect))
