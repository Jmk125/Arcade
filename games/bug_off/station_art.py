"""Cinder Station art: lava outside, metal decks inside, doors, consoles and the station map."""
import math
import random
import pygame as pg

import cinder_lava
import dropship
import landing
import meltdown_art
import mission_art
import station_map as M
import supply_art
from station_map import TILE

d = pg.draw
INK = (10, 6, 12)
STEEL = (112, 100, 116)
TOP = (138, 124, 142)
PALE = (206, 196, 210)
WHITE = (248, 244, 236)
GOLD = (255, 214, 90)
HOT = (255, 196, 70)
LAVA = (255, 104, 30)
CYAN = (80, 230, 255)
GREEN = (100, 245, 140)
RED = (255, 76, 68)
BLUE = (80, 150, 255)
PURPLE = (196, 120, 255)
KEY = (255, 0, 255)
DOOR_COL = {"card": RED, "power": BLUE, "shortcut": PURPLE, "crack": (170, 130, 96), "bridge": GOLD}


def furnace_edges(s, m):
    """Bake the heat tint and jointed steel edging into the static deck."""
    rim = pg.Surface((TILE, 10))
    rim.fill(INK)
    rim.fill((99, 57, 61), (0, 1, TILE, 6))
    rim.fill((255, 119, 39), (0, 1, TILE, 2))
    rim.fill((48, 37, 49), (2, 4, TILE-4, 4))
    for x in (4, 14, 24):
        d.line(rim, (236, 152, 56), (x, 7), (x+3, 4), 3)
    glow = pg.Surface((TILE, TILE))
    for y in range(TILE):
        k = (1-y/TILE)**2
        glow.fill((int(109*k), int(29*k), int(4*k)), (0, y, TILE, 1))
    edges = []
    for i, (dx, dy) in enumerate(((0,-1), (-1,0), (0,1), (1,0))):
        edges.append((dx, dy, pg.transform.rotate(rim, i*90), pg.transform.rotate(glow, i*90)))
    for ty in range(M.TH):
        for tx in range(M.TW):
            if m.tile(tx, ty) != M.FLOOR:
                continue
            x, y = tx*TILE, ty*TILE
            for dx, dy, strip, light in edges:
                neighbor = m.tile(tx+dx, ty+dy)
                outside = ty >= M.TH - M.CELL_H + 4 and neighbor == M.WALL
                if neighbor == M.LAVA or outside:
                    s.blit(light, (x, y), special_flags=pg.BLEND_RGB_ADD)
                    s.blit(strip, (x + max(dx, 0)*(TILE-10), y + max(dy, 0)*(TILE-10)))


def plate(s, x, y, v):
    d.rect(s, (60, 53, 66) if v < 3 else (54, 48, 61), (x, y, TILE, TILE))
    d.rect(s, (38, 32, 44), (x, y, TILE, TILE), 1)
    d.line(s, (82, 73, 86), (x+2, y+1), (x+29, y+1))
    d.line(s, (32, 28, 41), (x+2, y+30), (x+29, y+30), 2)
    if v == 7:
        for j in range(3):
            d.rect(s, (26, 20, 30), (x + 6, y + 8 + j * 7, 20, 3))
            d.rect(s, (99, 83, 93), (x+6, y+11+j*7, 20, 1))
    elif v == 6:
        for u in (5, 26):
            for w in (5, 26):
                d.circle(s, (96, 88, 104), (x + u, y + w), 2)


def deck(station):
    """The whole station's fixed floor and walls, drawn once per layout."""
    if getattr(station, "deck", None) is None:
        m = station.map
        s = pg.Surface((M.TW * TILE, M.TH * TILE))
        s.fill(KEY)
        rng = random.Random(3)
        for ty in range(M.TH):
            for tx in range(M.TW):
                kind = m.tile(tx, ty)
                x, y = tx * TILE, ty * TILE
                v = rng.randrange(14)
                if kind == M.FLOOR:
                    plate(s, x, y, v)
                elif kind == M.WALL and ty >= M.TH - M.CELL_H + 4:
                    # Radial outriggers under the exposed landing platform.
                    for dx, dy in ((0,1), (0,-1), (1,0), (-1,0)):
                        if m.tile(tx+dx, ty+dy) != M.FLOOR:
                            continue
                        u, v = x+16+dx*16, y+16+dy*16
                        for length, thickness, col in ((19, 17, INK), (16, 11, (85, 63, 72)), (12, 5, STEEL)):
                            d.line(s, col, (u,v), (u-dx*length,v-dy*length), thickness)
                        d.circle(s, INK, (u-dx*14,v-dy*14), 6)
                        d.circle(s, HOT, (u-dx*14,v-dy*14), 3)
                elif kind == M.WALL:
                    near = [m.tile(tx + i, ty + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
                    if any(n != M.WALL for n in near):
                        d.rect(s, STEEL, (x, y, TILE, TILE))
                        d.rect(s, TOP, (x, y, TILE, 9))
                        d.rect(s, INK, (x, y, TILE, TILE), 2)
                        d.rect(s, (90, 76, 94), (x+4, y+11, 24, 5))
                        for offset in (5, 24):
                            d.rect(s, (65, 54, 74), (x+offset, y+4, 3, 3))
                        if m.tile(tx, ty + 1) != M.WALL:            # a face you look at, below the cap
                            d.rect(s, (70, 60, 78), (x, y + 18, TILE, 14))
                            if v < 3:
                                d.rect(s, HOT, (x + 9, y + 22, 14, 5))
        room = station.pad
        d.circle(s, GOLD, (room.x, room.y), 92, 6)
        d.circle(s, (120, 100, 60), (room.x, room.y), PAD_INNER, 2)
        for u, v in ((-24, 0), (24, 0)):
            d.rect(s, GOLD, (room.x + u - 6, room.y - 42, 12, 84))
        d.rect(s, GOLD, (room.x - 24, room.y - 6, 48, 12))
        for i in range(32):
            a = i * math.tau / 32
            u, v = math.cos(a), math.sin(a)
            d.line(s, GOLD if i % 4 == 0 else STEEL,
                   (room.x+102*u, room.y+102*v), (room.x+116*u, room.y+116*v), 5)
        for room in station.rooms.values():
            trim(s, room)
        furnace_edges(s, m)
        s.set_colorkey(KEY)
        station.deck = s.convert() if pg.display.get_surface() else s
    return station.deck


PAD_INNER = 72


def crate(s, x, y):
    d.rect(s, INK, (x - 21, y - 21, 42, 42))
    d.rect(s, (150, 112, 62), (x - 18, y - 18, 36, 36))
    d.line(s, INK, (x - 16, y - 16), (x + 16, y + 16), 3)


def trim(s, room):
    """Fittings that make a landmark recognisable. All of them are flat, so nothing snags on them."""
    x, y = int(room.x), int(room.y)
    w, h = room.w * TILE // 2, room.h * TILE // 2
    if room.kind == "control":
        d.ellipse(s, (44, 58, 86), (x - 150, y - 100, 300, 200), 6)
        for i in range(-3, 4):
            u = x + i * 70
            d.rect(s, INK, (u - 28, y - h + 6, 56, 34))
            d.rect(s, (30, 110, 140) if i % 2 else (40, 140, 90), (u - 23, y - h + 11, 46, 22))
            for j in range(3):
                d.line(s, CYAN, (u - 18, y - h + 16 + j * 6), (u - 18 + (i * 7 + j * 11) % 36, y - h + 16 + j * 6), 2)
    elif room.kind == "foundry":
        d.rect(s, INK, (x - 74, y - h + 2, 148, 62))
        d.rect(s, (100, 80, 82), (x - 68, y - h + 6, 136, 52))
        d.rect(s, LAVA, (x - 40, y - h + 20, 80, 38))
        d.rect(s, HOT, (x - 24, y - h + 34, 48, 24))
        for u in (-1, 1):
            d.line(s, (84, 76, 94), (x + u * 62, y - h + 70), (x + u * 62, y + h - 20), 6)
    elif room.kind == "core":
        for r in (232, 176, 120):
            d.ellipse(s, (96, 66, 62), (x - r, y - 20 - int(r * .82), r * 2, int(r * 1.64)), 4)
        for i in range(12):
            a = i * math.tau / 12
            d.line(s, (120, 90, 60), (x + math.cos(a) * 240, y - 20 + math.sin(a) * 196),
                   (x + math.cos(a) * 270, y - 20 + math.sin(a) * 222), 8)
    elif room.kind == "cardroom":
        for i in range(5):
            u = x - 120 + i * 60
            d.rect(s, INK, (u - 22, y - h + 6, 44, 48))
            d.rect(s, (62, 92, 110), (u - 18, y - h + 10, 36, 40))
            d.circle(s, RED, (u + 10, y - h + 30), 3)
        d.circle(s, (120, 46, 44), (x, y), 34, 3)
    elif room.kind == "generator":
        for u in (-1, 1):
            d.rect(s, INK, (x + u * 130 - 34, y - 54, 68, 108))
            d.rect(s, (86, 104, 128), (x + u * 130 - 29, y - 49, 58, 98))
            for j in range(6):
                d.line(s, (48, 62, 84), (x + u * 130 - 29, y - 40 + j * 16), (x + u * 130 + 28, y - 40 + j * 16), 4)
            d.line(s, BLUE, (x + u * 96, y), (x + u * 24, y - 60), 5)
    elif room.kind == "bridgeworks":
        for u in (-1, 1):
            d.circle(s, INK, (x + u * 120, y), 40)
            d.circle(s, (170, 140, 80), (x + u * 120, y), 34, 7)
            for i in range(6):
                a = i * math.tau / 6
                d.line(s, (170, 140, 80), (x + u * 120, y), (x + u * 120 + math.cos(a) * 32, y + math.sin(a) * 32), 4)
    elif room.kind == "medbay":
        for u in (-110, 110):
            d.rect(s, INK, (x + u - 26, y + 20, 52, 88))
            d.rect(s, WHITE, (x + u - 21, y + 25, 42, 78))
            d.rect(s, (120, 190, 220), (x + u - 21, y + 25, 42, 22))
        d.rect(s, RED, (x - 8, y + 34, 16, 52))
        d.rect(s, RED, (x - 26, y + 52, 52, 16))
    elif room.kind == "armory":
        for i in range(6):
            u = x - 100 + i * 40
            d.rect(s, INK, (u - 8, y - h + 8, 16, 58))
            d.line(s, PALE, (u, y - h + 14), (u, y - h + 56), 4)
        for u in (-120, 120):
            crate(s, x + u, y + 70)
    elif room.kind == "entry":
        for j in range(5):
            d.line(s, (150, 124, 60), (x - 40, y + h - 20 - j * 34), (x, y + h - 46 - j * 34), 6)
            d.line(s, (150, 124, 60), (x, y + h - 46 - j * 34), (x + 40, y + h - 20 - j * 34), 6)


def door(s, door, cx, cy, t, font):
    col = DOOR_COL[door.kind]
    xs = [a for a, _ in door.tiles]
    ys = [b for _, b in door.tiles]
    r = pg.Rect(min(xs) * TILE - cx, min(ys) * TILE - cy,
                (max(xs) - min(xs) + 1) * TILE, (max(ys) - min(ys) + 1) * TILE)
    if not r.colliderect(s.get_rect().inflate(120, 120)):
        return
    if door.kind == "bridge":
        span = r.w if door.across else r.h
        out = int(span * door.glide)
        if out:
            deck_r = pg.Rect(r.x, r.y, out, r.h) if door.across else pg.Rect(r.x, r.y, r.w, out)
            d.rect(s, (118, 108, 126), deck_r)
            for k in range(8, out, 14):
                a = (r.x + k, r.y + 4) if door.across else (r.x + 4, r.y + k)
                b = (r.x + k, r.bottom - 4) if door.across else (r.right - 4, r.y + k)
                d.line(s, (70, 62, 80), a, b, 3)
            d.rect(s, INK, deck_r, 4)
        else:
            end = (r.x - 6, r.y, 8, r.h) if door.across else (r.x, r.y - 6, r.w, 8)
            d.rect(s, GOLD, end)
        return
    if door.glide >= 1:
        return
    if door.kind == "crack":
        d.rect(s, (104, 86, 80), r)
        d.rect(s, INK, r, 3)
        mx, my = r.center
        for a in (0.4, 1.9, 3.3, 4.6):
            d.lines(s, INK, False, [(mx, my), (mx + math.cos(a) * 9, my + math.sin(a) * 14),
                                    (mx + math.cos(a + .5) * 16, my + math.sin(a + .3) * 30)], 2)
        return
    # two leaves that slide apart
    keep = 1 - door.glide
    if door.across:
        h = int(r.h / 2 * keep)
        leaves = (pg.Rect(r.x + 4, r.y, r.w - 8, h), pg.Rect(r.x + 4, r.bottom - h, r.w - 8, h))
    else:
        w = int(r.w / 2 * keep)
        leaves = (pg.Rect(r.x, r.y + 4, w, r.h - 8), pg.Rect(r.right - w, r.y + 4, w, r.h - 8))
    pulse = .6 + .4 * math.sin(t * 4)
    for leaf in leaves:
        if leaf.w and leaf.h:
            d.rect(s, (66, 56, 76), leaf)
            d.rect(s, tuple(int(c * pulse) for c in col), leaf, 4)
    if door.glide == 0:
        d.circle(s, INK, r.center, 13)
        d.circle(s, col, r.center, 10)
        font.text(s, {"card": "K", "power": "P", "shortcut": "S"}[door.kind], 8, INK, r.center, "mc", shadow=False)


def console(s, c, x, y, t):
    d.ellipse(s, INK, (x - 26, y + 8, 52, 18))
    if c.kind == "shortcut":
        d.rect(s, INK, (x - 17, y - 6, 34, 26))
        d.rect(s, STEEL, (x - 14, y - 3, 28, 20))
        end = (x + (14 if c.done else -14), y - 24)
        d.line(s, PALE, (x, y + 4), end, 6)
        d.circle(s, GREEN if c.done else PURPLE, end, 7)
    else:
        col = {"map": CYAN, "power": BLUE, "bridge": GOLD}[c.kind]
        d.rect(s, INK, (x - 24, y - 26, 48, 46))
        d.rect(s, STEEL, (x - 20, y - 22, 40, 38))
        d.rect(s, GREEN if c.done else col if int(t * 3) % 2 else (40, 56, 74), (x - 15, y - 18, 30, 18))
        for i in range(3):
            d.rect(s, PALE, (x - 14 + i * 11, y + 6, 7, 5))
    if c.progress and not c.done:
        d.arc(s, WHITE, (x - 30, y - 40, 60, 60), math.pi / 2 - math.tau * c.progress, math.pi / 2, 5)


def keycard(s, x, y, t):
    y += int(math.sin(t * 4) * 4)
    d.rect(s, INK, (x - 15, y - 11, 30, 22))
    d.rect(s, RED, (x - 12, y - 8, 24, 16))
    d.rect(s, GOLD, (x - 8, y - 4, 7, 8))
    d.line(s, WHITE, (x + 2, y - 2), (x + 9, y - 2), 2)


def vent(s, x, y, t):
    d.rect(s, INK, (x - 20, y - 15, 40, 30))
    for j in range(4):
        d.rect(s, HOT if int(t * 8 + j) % 3 == 0 else (130, 120, 134), (x - 15 + j * 9, y - 11, 4, 22))


def foe(s, e, x, y, t):
    """Station creatures, drawn from shapes so they look nothing like the planet bugs."""
    x, y = int(x), int(y)
    flash = e.hurt > 0
    a = e.face

    def at(r, off=0.0):
        return x + math.cos(a + off) * r, y + math.sin(a + off) * r

    if e.kind == "cindermite":
        step = math.sin(e.anim * 22) * .3
        for off in (.9, 2.2, -.9, -2.2):
            d.line(s, INK, (x, y), at(13, off + step), 3)
        d.circle(s, INK, (x, y), 9)
        d.circle(s, WHITE if flash else (255, 134, 40), (x, y), 7)
        d.circle(s, HOT, at(3), 3)
        for off in (.45, -.45):
            d.circle(s, INK, at(6, off), 2)
    elif e.kind == "slagshell":
        if e.state == "windup":
            d.line(s, RED, at(24), at(150), 3 if int(t * 14) % 2 else 1)
        for off in (1.2, 1.9, -1.2, -1.9):
            d.line(s, INK, (x, y), at(27, off + math.sin(e.anim * 9 + off) * .15), 6)
        d.circle(s, INK, (x, y), 21)
        d.circle(s, WHITE if flash else (92, 84, 98), (x, y), 18)
        d.circle(s, (255, 110, 40), at(-9), 8)          # the soft glowing back
        d.circle(s, HOT, at(-9), 4)
        plate_pts = [at(25, o) for o in (-1.1, -.6, 0, .6, 1.1)] + [at(12, o) for o in (.8, 0, -.8)]
        d.polygon(s, (168, 160, 176), plate_pts)
        d.polygon(s, INK, plate_pts, 3)
        if e.state == "stun":
            for i in range(3):
                q = t * 5 + i * math.tau / 3
                d.circle(s, GOLD, (x + math.cos(q) * 18, y - 24 + math.sin(q) * 6), 4)
    else:
        if e.under:
            return
        out = 1.0
        if e.state == "rise":
            out = 0.0
            for r in (10, 18):
                k = int(r * (1.3 - e.t))
                d.ellipse(s, HOT, (x - k, y - k // 2, k * 2, k), 2)
        elif e.state == "sink":
            out = max(0.0, e.t / .35)
        d.ellipse(s, HOT, (x - 22, y - 5, 44, 20), 3)
        if out:
            h = int(30 * out)
            d.ellipse(s, INK, (x - 14, y - h, 28, h + 12))
            d.ellipse(s, WHITE if flash else (206, 62, 36), (x - 11, y - h + 3, 22, h + 6))
            for off in (.5, -.5):
                eye = (x + math.cos(a + off) * 6, y - h + 11 + math.sin(a + off) * 4)
                d.circle(s, HOT, eye, 4)
                d.circle(s, INK, eye, 2)


def world(app, surf, g, p, t):
    """One player's view. Returns the camera, like the outdoor renderer does."""
    s = g.station
    width, height = surf.get_size()
    cx, cy = app.camera(g, p, (width, height))
    departing = g.ex_state == "liftoff"
    if g.phase == "intro":
        cx, cy = g.start[0] - width / 2, g.start[1] - height / 2
        cx = max(0, min(g.W - width, cx))
        cy = max(0, min(g.H - height, cy))
    elif departing:
        cx, cy = dropship.camera(g, width, height)
    elif g.shake[p.i] > 0:
        cx += random.uniform(-3, 3)
        cy += random.uniform(-3, 3)
    cx, cy = int(cx), int(cy)

    cinder_lava.draw(surf, cx, cy, t)
    surf.blit(deck(s), (0, 0), (cx, cy, width, height))
    room = s.pad
    for i in range(8):
        a = i * math.tau / 8 + .39
        x, y = room.x + math.cos(a) * 130 - cx, room.y + math.sin(a) * 130 - cy
        d.circle(surf, INK, (x, y), 8)
        d.circle(surf, RED if s.phase == "critical" and int(t * 5) % 2 else GREEN, (x, y), 5)
    for dr in s.doors:
        door(surf, dr, cx, cy, t, app.fonts)
    for c in s.consoles:
        if -60 < c.x - cx < width + 60 and -60 < c.y - cy < height + 60:
            console(surf, c, int(c.x - cx), int(c.y - cy), t)
            if not c.done and math.hypot(p.x - c.x, p.y - c.y) < 240:
                app.fonts.text(surf, c.kind.upper(), 8, WHITE, (int(c.x - cx), int(c.y - cy) - 40), "mc")
    if not s.card:
        keycard(surf, int(s.card_at[0] - cx), int(s.card_at[1] - cy), t)
    core = g.objs[0]
    if -420 < core.x - cx < width + 420 and -420 < core.y - cy < height + 420:
        meltdown_art.draw(app, surf, core, cx, cy, t)
    for x, y, left in s.flares:
        u, v = int(x - cx), int(y - cy)
        d.circle(surf, INK, (u, v), 48, 5)
        d.circle(surf, RED, (u, v), 46, 3)
        d.circle(surf, HOT, (u, v), max(3, int(46 * (1 - left / 1.15))))
    if s.phase == "critical" and int(t * 3) % 2:
        d.rect(surf, RED, surf.get_rect(), 5)

    for it in (() if departing or g.phase == "intro" else g.pickups):
        x, y = it["x"] - cx, it["y"] - cy
        if -55 < x < width + 55 and -30 < y < height + 54:
            supply_art.idle(app, surf, it, p, x, y)
    if g.phase == "intro":
        landing.draw_pods(app, surf, g, cx, cy)
        return cx, cy
    if departing:
        for q in g.alive_players():
            if q.i not in g.boarded:
                app.draw_player(surf, q, cx, cy, t)
        dropship.draw(app, surf, g, g.ex[0] - cx, g.ex[1] - cy, g.ex_clock)
        return cx, cy
    for mate in g.players:
        if mate.respawn:
            age = landing.G.REDEPLOY_TIME - mate.respawn - landing.G.TOUCHDOWN
            landing.draw_pod(app, surf, mate, cx, cy, age, g.theme)
    for x, y, left in s.fights.vents:
        if -40 < x - cx < width + 40 and -40 < y - cy < height + 40:
            vent(surf, int(x - cx), int(y - cy), t)
    for e in g.enemies:
        if -60 < e.x - cx < width + 60 and -60 < e.y - cy < height + 60:
            app.draw_enemy(surf, e, cx, cy, t)
    for x, y in s.sealed:
        r = pg.Rect(x * TILE - cx, y * TILE - cy, TILE, TILE)
        if r.colliderect(surf.get_rect()):
            d.rect(surf, (66, 56, 76), r)
            d.rect(surf, RED if int(t * 4) % 2 else (150, 40, 40), r, 4)
    for q in sorted(g.alive_players(), key=lambda q: q.y):
        app.draw_player(surf, q, cx, cy, t)
        app.draw_gear(surf, g, q, cx, cy)
    app.draw_shots(surf, g, cx, cy)
    for mate in g.players:
        if not mate.alive and not mate.respawn:
            app.draw_beacon(surf, g, mate, cx, cy)
    supply_art.collect(app, surf, g, cx, cy)
    if p.alive and p.charge is not None:
        mission_art.aim(surf, g, p, cx, cy, landing.G.GRENADE_CHARGE)
    # the way home, once it matters
    if s.phase != "explore" and p.alive and math.hypot(p.x - g.ex[0], p.y - g.ex[1]) > 150:
        spot = s.toward(p.x, p.y, g.ex[0], g.ex[1], 5)
        if spot:
            a = math.atan2(spot[1] - p.y, spot[0] - p.x)
            tip = lambda r, o: (p.x - cx + math.cos(a + o) * r, p.y - cy + math.sin(a + o) * r)
            pts = [tip(52, 0), tip(32, .42), tip(32, -.42)]
            d.polygon(surf, GREEN, pts)
            d.polygon(surf, INK, pts, 2)
    for text, x, y, a, col in g.popups:
        if 0 < x - cx < width and 0 < y - cy < height:
            app.fonts.text(surf, text, 8, col, (x - cx, y - cy), "tc")
    if s.phase == "critical":
        app.fonts.text(surf, "CORE BLOWS IN %02d" % math.ceil(s.left), 16, RED, (width // 2, 56), "mc")
    return cx, cy


# ---- the map ----------------------------------------------------------------------------------------------------
STRIP = 16          # room under the map for what the crew is holding
EDGE = 4            # pixels of margin inside the map


def bounds(station):
    """The part of the grid this layout actually uses, in world pixels."""
    rooms = station.rooms.values()
    x0 = min(r.tx for r in rooms) * TILE
    y0 = min(r.ty for r in rooms) * TILE
    x1 = max(r.tx + r.w for r in rooms) * TILE
    y1 = max(r.ty + r.h for r in rooms) * TILE
    return x0, y0, x1 - x0, y1 - y0


def map_size(width):
    return width, width + STRIP


def map_view(app, c, g, t, mx, my):
    s = g.station
    w, h = app.mm.get_size()
    x0, y0, bw, bh = bounds(s)
    k = min((w - EDGE * 2) / bw, (h - STRIP - EDGE * 2) / bh)
    ox = mx + (w - bw * k) / 2 - x0 * k
    oy = my + (h - STRIP - bh * k) / 2 - y0 * k
    c.fill((24, 12, 18), (mx, my, w, h))
    known = set(s.seen)
    near = {b for a in s.seen for b in s.rooms[a].links}
    if s.mapped:
        known |= set(s.rooms)

    def spot(room):
        return ox + room.x * k, oy + room.y * k

    drawn = set()
    for cell, room in s.rooms.items():
        for other in room.links:
            pair = frozenset((cell, other))
            if pair not in drawn and (cell in known or other in known):
                drawn.add(pair)
                d.line(c, (130, 116, 134), spot(room), spot(s.rooms[other]), 2)
    for cell, room in s.rooms.items():
        if cell not in known and cell not in near:
            continue
        r = pg.Rect(ox + room.tx * TILE * k, oy + room.ty * TILE * k,
                    max(5, room.w * TILE * k - 1), max(5, room.h * TILE * k - 1))
        if cell in known:
            col = {"pad": GREEN, "core": RED, "control": CYAN, "foundry": LAVA}.get(room.kind)
            d.rect(c, (92, 78, 96), r)
            if col:
                d.rect(c, col, r, 2)
        else:
            d.rect(c, (92, 78, 96), r, 1)
    for dr in s.doors:
        if not dr.open and dr.kind != "crack" and (dr.a in known or dr.b in known):
            d.rect(c, DOOR_COL[dr.kind], (ox + dr.x * k - 3, oy + dr.y * k - 3, 6, 6))
    if not s.card and s.by["cardroom"].cell in known:
        d.rect(c, RED, (ox + s.card_at[0] * k - 3, oy + s.card_at[1] * k - 2, 7, 5))
    for console_ in s.consoles:
        room = s.room_at(console_.x, console_.y)
        if not console_.done and room and room.cell in known:
            d.circle(c, WHITE, (ox + console_.x * k, oy + console_.y * k), 2)
    for p in g.players:
        if p.alive:
            d.circle(c, landing.G.Player.COLORS[p.i], (ox + p.x * k, oy + p.y * k), 3)
            d.circle(c, WHITE, (ox + p.x * k, oy + p.y * k), 3, 1)
    y = my + h - STRIP + 3
    x = mx + 3
    for have, col, label in ((s.card, RED, "KEY"), (s.power, BLUE, "PWR")):
        d.rect(c, col if have else (60, 48, 62), (x, y, 9, 9))
        app.fonts.text(c, label, 8, WHITE if have else STEEL, (x + 12, y + 1))
        x += w // 2
