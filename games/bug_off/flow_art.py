"""Flow Race art: pipe tiles, the pump, the refinery, bursts and the gusher."""
from world_depth import place
import math
import random
import pygame as pg
import mission_style as ms

import flow

d = pg.draw
T = flow.TILE
INK = (13, 17, 33)
RIM = (52, 68, 86)
STEEL = (119, 151, 168)
PALE = (176, 204, 214)
WHITE = (228, 255, 255)
CYAN = (89, 221, 254)
GOLD = (255, 188, 74)
HOT = (255, 91, 62)
LIME = (115, 254, 155)
OIL = (255, 164, 48)
SIDE = ((0, -1), (1, 0), (0, 1), (-1, 0))


def leg(s, x, y, side, width, col, reach=1.0, inward=False):
    """A straight run from the tile's middle to one edge, or a part of it."""
    dx, dy = SIDE[side]
    half = T / 2
    a = (x + dx * half, y + dy * half) if inward else (x, y)
    f = half * reach
    b = (a[0] - dx * f, a[1] - dy * f) if inward else (x + dx * f, y + dy * f)
    d.line(s, col, a, b, width)


def pipe(s, x, y, sides, rim, body):
    for width, col in ((22, INK), (16, rim)):
        for side in sides:
            leg(s, x, y, side, width, col)
        d.circle(s, col, (x, y), width // 2)
    for side in sides:
        leg(s, x, y, side, 8, body)
        dx, dy = SIDE[side]
        u, v = x + dx * 27, y + dy * 27
        d.line(s, INK, (u-dy*10, v-dx*10), (u+dy*10, v+dx*10), 9)
        d.line(s, PALE, (u - dy * 9, v - dx * 9), (u + dy * 9, v + dx * 9), 4)
    d.circle(s, body, (x, y), 4)
    d.circle(s, rim, (x, y), 10, 2)


def fluid(s, x, y, came, out, frac, t):
    if frac > 0:
        leg(s, x, y, came, 10, OIL, min(1.0, frac * 2), inward=True)
    if frac > 0.5:
        d.circle(s, OIL, (x, y), 5)
        leg(s, x, y, out, 10, OIL, min(1.0, frac * 2 - 1))
    if frac >= 1:
        for side in (came, out):
            u = (t * 1.8 + side / 4) % 1 * T / 2
            dx, dy = SIDE[side]
            d.circle(s, (255, 226, 150), (x + dx * u, y + dy * u), 2)


def pump(r, s, o, x, y, t):
    running = o.phase in ("flow", "gush", "over")
    d.ellipse(s, INK, (x - 42, y + 8, 76, 26))
    d.rect(s, INK, (x - 38, y - 26, 62, 50), 0, 6)
    ms.armor(s, x - 35, y - 23, 56, 44, RIM)
    ms.grille(s, x - 30, y - 4, 18, 3)
    bob = math.sin(t * (9 if running else 2)) * (8 if running else 2)
    d.rect(s, STEEL, (x - 24, y - 40 + bob, 12, 28))
    d.rect(s, GOLD, (x - 29, y - 46 + bob, 22, 9), 0, 3)
    d.rect(s, PALE, (x - 22, y - 36 + bob, 3, 23))
    ms.armor(s, x - 29, y - 17, 22, 10, STEEL)
    d.circle(s, INK, (x + 6, y - 2), 13)
    d.circle(s, GOLD if o.phase == "count" and int(t * 4) % 2 else CYAN, (x + 6, y - 2), 9)
    d.line(s, INK, (x + 20, y), (x + 46, y), 22)
    d.line(s, OIL if running else STEEL, (x + 18, y), (x + 46, y), 10)
    r.fonts.text(s, "PUMP", 8, PALE, (x - 8, y + 34), "mc")


def refinery(r, s, o, x, y, t):
    full = 0.0
    if o.phase == "gush":
        full = min(1.0, o.clock / 1.5)
    if o.done or o.phase == "over":
        full = 1.0
    d.ellipse(s, INK, (x - 40, y + 20, 84, 28))
    d.line(s, INK, (x - 54, y), (x - 26, y), 22)
    d.line(s, OIL if full else STEEL, (x - 54, y), (x - 26, y), 10)
    d.rect(s, INK, (x - 30, y - 50, 62, 86), 0, 12)
    ms.armor(s, x - 27, y - 47, 56, 80, RIM, 10)
    d.rect(s, STEEL, (x - 21, y - 37, 6, 59))
    for i in range(11):
        d.rect(s, PALE, (x - 14, y - 34 + i * 5, 6 if i % 5 == 0 else 3, 1))
    for k in range(3):
        d.line(s, STEEL, (x - 27, y - 30 + k * 26), (x + 28, y - 30 + k * 26), 3)
    d.rect(s, INK, (x - 8, y - 38, 18, 62))
    d.rect(s, OIL, (x - 5, y + 21 - 56 * full, 12, 56 * full))
    d.line(s, INK, (x + 16, y - 48), (x + 16, y - 78), 12)
    d.line(s, STEEL, (x + 16, y - 48), (x + 16, y - 78), 6)
    r.fonts.text(s, "REFINERY", 8, PALE, (x, y + 46), "mc")


def draw(r, s, o, cx, cy, t):
    w, h = s.get_size()
    left, top = o.left - cx, o.top - cy
    if left > w + 120 or top > h + 120 or left + flow.COLS * T < -120 or top + flow.ROWS * T < -120:
        return
    d.rect(s, INK, (left - 6, top - 6, flow.COLS * T + 12, flow.ROWS * T + 12), 0, 8)
    chain, home = ([], False) if o.done or o.phase in ("burst", "gush", "over") else o.connected()
    chain = set(chain)
    locked = o.locked()
    for c in range(flow.COLS):
        for row in range(flow.ROWS):
            x, y = left + c * T + T / 2, top + row * T + T / 2
            ready = (c, row) in chain
            d.rect(s, (44, 62, 66) if ready else (34, 42, 60), (x - 30, y - 30, 60, 60), 0, 5)
            d.rect(s, (90, 190, 130) if ready else RIM, (x - 30, y - 30, 60, 60), 1, 5)
            if (c, row) not in locked:
                rim = LIME if ready else STEEL
                pipe(s, x, y, flow.openings(o.tiles[c][row]), rim, (38, 56, 70))
    for i, (c, row, came, out) in enumerate(o.filled + ([o.head] if o.head else [])):
        x, y = left + c * T + T / 2, top + row * T + T / 2
        pipe(s, x, y, (came, out), GOLD, (38, 56, 70))
        fluid(s, x, y, came, out, 1.0 if i < len(o.filled) else o.frac, t)
    # the tile each trooper would turn
    if o.targets():
        for p in o.g.players:
            c, row = int((p.x - o.left) // T), int((p.y - o.top) // T)
            if p.alive and not p.cpu and 0 <= c < flow.COLS and 0 <= row < flow.ROWS and (c, row) not in locked:
                x, y = left + c * T, top + row * T
                d.rect(s, WHITE, (x + 1, y + 1, T - 2, T - 2), 2, 6)
    for line, seconds in o.stomp.items():
        c, row = divmod(line, flow.ROWS)
        x, y = left + c * T + T / 2, top + row * T + T / 2
        d.arc(s, HOT, (x - 26, y - 26, 52, 52), 0, math.tau * min(1.0, seconds / o.STOMP), 4)
    px, py = o.pump[0] - cx, o.pump[1] - cy
    rx, ry = o.refinery[0] - cx, o.refinery[1] - cy
    place(r, py, pump, r, s, o, px, py, t)
    place(r, ry, refinery, r, s, o, rx, ry, t)
    if o.phase == "waiting" and not o.done:
        d.rect(s, INK, (left + flow.COLS * T / 2 - 136, top - 4, 272, 16), 0, 4)
        r.fonts.text(s, "STAND ON A PIPE AND PRESS ACTION", 8, CYAN, (left + flow.COLS * T / 2, top + 4), "mc")
    elif o.phase == "count":
        r.fonts.text(s, "FLOW IN", 8, GOLD, (px - 4, py - 82), "mc")
        r.fonts.text(s, str(math.ceil(o.clock)), 24, HOT if o.clock < 3 else GOLD, (px - 4, py - 64), "mc")
    elif home:
        r.fonts.text(s, "CONNECTED!", 8, LIME, (px - 4, py - 66), "mc")
    if o.phase == "burst" and o.spark:
        x, y = o.spark[0] - cx, o.spark[1] - cy
        rng = random.Random(int(t * 16))
        for _ in range(26):
            a, far = rng.uniform(0, math.tau), rng.uniform(6, 62)
            u, v = x + math.cos(a) * far, y + math.sin(a) * far * 0.7 - far * 0.3
            d.line(s, OIL, (x, y), (u, v), 1)
            d.circle(s, (255, 214, 120) if far < 30 else OIL, (u, v), rng.randint(2, 5))
    if o.phase == "gush":
        tall = min(1.0, o.clock / 0.6) * 150
        rng = random.Random(int(t * 20))
        x, y = rx + 16, ry - 78
        d.line(s, OIL, (x, y), (x, y - tall), 10)
        for _ in range(70):
            f = rng.random()
            side = rng.uniform(-1, 1) * (8 + 76 * f * f)
            d.circle(s, (255, 214, 120) if f < 0.3 else OIL, (x + side, y - tall + f * f * 120 + rng.uniform(-10, 10)),
                     rng.randint(2, 6))
