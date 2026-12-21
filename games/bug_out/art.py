"""All sprites, tiles and backgrounds are drawn in code (like Bug Off!): chunky pixel art with a dark outline."""
import math
import random

import pygame

from defs import *

INK = (10, 8, 20)
_cache = {}


def S(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def outline(s, col=INK):
    m = pygame.mask.from_surface(s)
    sil = m.to_surface(setcolor=col + (255,), unsetcolor=(0, 0, 0, 0))
    out = S(s.get_width() + 2, s.get_height() + 2)
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(sil, (dx, dy))
    out.blit(s, (1, 1))
    return out


def up(s, k=2):
    return pygame.transform.scale(s, (s.get_width() * k, s.get_height() * k))


def sh(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def cached(key, fn):
    v = _cache.get(key)
    if v is None:
        v = _cache[key] = fn()
    return v


# ---- the trooper ------------------------------------------------------------------------------------------
Player_COLORS = [(70, 170, 255), (255, 120, 70)]


def quant(ax, ay):
    qx = 0 if abs(ax) < .3 else (1 if ax > 0 else -1)
    qy = 0 if abs(ay) < .3 else (1 if ay > 0 else -1)
    return qx, qy


def hero(pi, frame, aim, face, state, flash=False):
    """Low-res art drawn at 16x19 then doubled. state: run / stand / jump / prone. aim: (qx, qy)."""
    key = ("hero", pi, frame, aim, face, state, flash)
    s = _cache.get(key)
    if s is not None:
        return s
    team = Player_COLORS[pi]
    dark = sh(team, .5)
    skin, boot, armor, visor = (240, 200, 160), (40, 46, 70), (96, 108, 140), (141, 255, 255)
    if state == "prone":
        b = S(20, 7)
        b.fill(boot, (0, 3, 3, 3))
        b.fill(team, (3, 2, 10, 4))
        b.fill(dark, (3, 5, 10, 1))
        b.fill(team, (13, 1, 4, 4))
        b.fill(visor, (15, 2, 2, 2))
        b.fill(armor, (16, 4, 4, 1))
        b.fill((255, 220, 120), (19, 4, 1, 1))
    elif state == "jump":
        b = S(13, 13)
        pygame.draw.circle(b, team, (6, 6), 5)
        pygame.draw.circle(b, dark, (6, 6), 3)
        ang = frame * math.pi / 2
        b.fill(visor, (6 + int(math.cos(ang) * 4), 6 + int(math.sin(ang) * 4), 2, 2))
        pygame.draw.circle(b, armor, (6, 6), 1)
    else:
        b = S(16, 19)
        run = state == "run"
        lift = [0, 1, 0, 2][frame % 4]
        for lx, o in ((4, lift), (9, 2 - lift if run else 0)):
            b.fill(boot, (lx, 12, 3, 7 - (o if run else 0)))
            b.fill(armor, (lx, 12, 3, 3))
        b.fill(team, (4, 6, 8, 7))
        b.fill(dark, (4, 11, 8, 2))
        b.fill(armor, (4, 10, 8, 1))
        b.fill(sh(team, 1.4), (5, 7, 2, 2))
        b.fill(team, (5, 0, 6, 6))
        b.fill(dark, (5, 5, 6, 1))
        b.fill(visor, (8 if face > 0 else 5, 2, 3, 2))
        ax, ay = aim
        ln = math.hypot(ax, ay) or 1
        sx, sy = 8, 8
        ex, ey = sx + ax / ln * 7, sy + ay / ln * 7
        pygame.draw.line(b, armor, (sx, sy), (ex, ey), 2)
        b.fill(skin, (sx - 1, sy - 1, 2, 2))
        b.fill((255, 220, 120), (int(ex), int(ey), 1, 1))
    out = up(outline(b), 2)
    if flash:
        out.fill((150, 150, 150, 0), special_flags=pygame.BLEND_RGB_ADD)
    _cache[key] = out
    return out


# ---- enemies ----------------------------------------------------------------------------------------------
ECOL = {
    "crawler": ((215, 78, 60), (110, 30, 30)), "runner": ((235, 150, 50), (130, 70, 20)), "hopper": ((120, 200, 90), (50, 110, 50)),
    "flyer": ((255, 210, 60), (200, 90, 20)), "gnat": ((255, 100, 160), (130, 30, 80)), "spitter": ((170, 90, 220), (80, 40, 120)),
    "turret": ((120, 70, 150), (60, 30, 90)), "sniper": ((90, 200, 220), (30, 90, 120)), "brute": ((200, 70, 70), (100, 30, 40)),
    "nest": ((150, 70, 60), (80, 30, 40)), "pillbox": ((90, 100, 140), (40, 46, 80)), "carrier": ((100, 220, 200), (30, 110, 120)),
}


def enemy(kind, frame, face, hurt, extra=0):
    key = ("en", kind, frame, face, hurt, extra)
    s = _cache.get(key)
    if s is not None:
        return s
    col, dk = ECOL[kind]
    if hurt:
        col, dk = (255, 255, 255), (220, 220, 230)
    eye = (255, 255, 120)
    if kind == "crawler":
        b = S(15, 10)
        pygame.draw.ellipse(b, col, (1, 2, 13, 7))
        pygame.draw.ellipse(b, dk, (4, 4, 7, 4))
        for k in range(3):
            o = 1 if (k + frame) % 2 else 0
            b.fill(dk, (2 + k * 4, 8 + o - 1, 1, 2))
        b.fill(eye, (11, 3, 2, 2))
        b.fill((255, 235, 200), (13, 1, 1, 2))
        b = up(outline(b), 2)
    elif kind == "runner":
        b = S(12, 17)
        for lx in (3, 7):
            b.fill(dk, (lx + (frame if lx == 3 else -frame) * 1, 11, 2, 5))
        b.fill(col, (3, 5, 6, 7))
        b.fill(dk, (3, 9, 6, 2))
        pygame.draw.ellipse(b, col, (3, 0, 6, 6))
        b.fill(eye, (7, 2, 2, 2))
        b.fill((255, 235, 200), (3, 0, 1, 2))
        b.fill(INK, (9, 7, 4, 2))
        b = up(outline(b), 2)
    elif kind == "hopper":
        b = S(14, 12)
        pygame.draw.ellipse(b, col, (1, 2, 12, 9))
        pygame.draw.ellipse(b, dk, (3, 6, 8, 4))
        b.fill(eye, (9, 3, 2, 2))
        b.fill(eye, (4, 3, 2, 2))
        leg = 2 if frame else 0
        b.fill(dk, (0, 9 + leg // 2, 3, 2))
        b.fill(dk, (11, 9 + leg // 2, 3, 2))
        b = up(outline(b), 2)
    elif kind == "flyer":
        b = S(16, 12)
        wing = (6, 1) if frame else (6, 4)
        pygame.draw.ellipse(b, (200, 240, 255), (3, wing[1] - 1, 10, 4))
        pygame.draw.ellipse(b, col, (3, 4, 10, 6))
        b.fill(dk, (5, 5, 1, 4))
        b.fill(dk, (8, 5, 1, 4))
        b.fill(eye, (11, 5, 2, 2))
        b.fill(INK, (2, 6, 2, 1))
        b = up(outline(b), 2)
    elif kind == "gnat":
        b = S(8, 8)
        pygame.draw.circle(b, col, (4, 5), 2)
        b.fill((200, 240, 255), (1 if frame else 2, 1, 3, 2))
        b.fill((200, 240, 255), (5 if frame else 4, 1, 3, 2))
        b.fill(eye, (4, 4, 1, 1))
        b = up(outline(b), 2)
    elif kind == "spitter":
        sw = 1 + extra * .3
        b = S(16, 15)
        pygame.draw.ellipse(b, dk, (1, 7, 14, 8))
        pygame.draw.ellipse(b, col, (2, 2, 12, 11))
        pygame.draw.circle(b, (160, 255, 90), (8, 8), int(2 * sw + .5))
        b.fill(eye, (4, 4, 2, 2))
        b.fill(eye, (10, 4, 2, 2))
        b = up(outline(b), 2)
    elif kind == "turret":
        b = S(16, 14)
        pygame.draw.ellipse(b, dk, (0, 6, 16, 8))
        pygame.draw.ellipse(b, col, (2, 1, 12, 11))
        b.fill((255, 90, 90), (6, 4, 4, 4))
        b = up(outline(b), 2)
    elif kind == "sniper":
        b = S(12, 17)
        b.fill(dk, (3, 11, 2, 5))
        b.fill(dk, (7, 11, 2, 5))
        b.fill(col, (2, 5, 8, 7))
        pygame.draw.ellipse(b, col, (2, 0, 8, 7))
        b.fill((255, 90, 90), (6 if face > 0 else 3, 2, 3, 2))
        b.fill(INK, (10 if face > 0 else 0, 7, 2, 3))
        b = up(outline(b), 2)
    elif kind == "brute":
        b = S(24, 20)
        for k in range(4):
            o = 1 if (k + frame) % 2 else 0
            b.fill(dk, (3 + k * 5, 14 + o, 3, 5))
        pygame.draw.ellipse(b, col, (1, 2, 22, 15))
        pygame.draw.ellipse(b, dk, (4, 5, 16, 8))
        for k in range(4):
            b.fill(sh(col, 1.3), (4 + k * 5, 2, 2, 3))
        pygame.draw.ellipse(b, sh(col, 1.1), (14, 1, 9, 8))
        b.fill(eye, (19, 3, 2, 2))
        b.fill((255, 235, 200), (22, 8, 2, 3))
        b = up(outline(b), 2)
    elif kind == "nest":
        b = S(24, 18)
        pygame.draw.ellipse(b, dk, (0, 5, 24, 13))
        pygame.draw.ellipse(b, col, (2, 1, 20, 15))
        for k in range(4):
            hx = 5 + k * 5
            b.fill(INK, (hx, 5 + (k % 2) * 4, 3, 3))
            b.fill((200, 255, 120), (hx + 1, 6 + (k % 2) * 4, 1, 1))
        b = up(outline(b), 2)
    elif kind == "pillbox":
        o = extra
        b = S(16, 14)
        b.fill(dk, (0, 5, 16, 9))
        b.fill(col, (1, 6, 14, 7))
        b.fill(sh(col, 1.3), (1, 6, 14, 1))
        if o:
            b.fill(INK, (3, 1, 10, 5))
            b.fill((255, 255, 160), (5, 2, 6, 3))
        else:
            b.fill(dk, (2, 3, 12, 3))
            b.fill(col, (3, 4, 10, 1))
        b = up(outline(b), 2)
    else:  # carrier
        b = S(18, 12)
        wing = 1 if frame else 4
        pygame.draw.ellipse(b, (220, 255, 255), (4, wing - 1, 10, 4))
        pygame.draw.ellipse(b, col, (2, 3, 14, 8))
        b.fill(eye, (13, 5, 2, 2))
        b = up(outline(b), 2)
    if face > 0 and kind in ("crawler", "runner", "hopper", "flyer", "brute", "carrier") or False:
        pass
    if face > 0:
        b = pygame.transform.flip(b, True, False) if kind in ("crawler", "hopper", "brute", "flyer") else b
    elif kind in ("runner", "sniper", "carrier"):
        b = pygame.transform.flip(b, True, False)
    _cache[key] = b
    return b


def capsule(letter, t):
    key = ("cap", letter, int(t * 8) % 2)
    s = _cache.get(key)
    if s is None:
        col = WEAPONS[letter]["cap"] if letter in WEAPONS else {"+": (255, 120, 150), "W": (130, 220, 255), "U": (255, 240, 120)}[letter]
        b = S(22, 16)
        pygame.draw.ellipse(b, INK, (0, 0, 22, 16))
        pygame.draw.ellipse(b, col, (1, 1, 20, 14))
        pygame.draw.ellipse(b, sh(col, 1.4), (3, 2, 14, 4))
        _cache[key] = s = b
        f = pygame.font.Font(None, 18)
        t = f.render(letter, True, INK)
        b.blit(t, (11 - t.get_width() // 2, 8 - t.get_height() // 2))
    return s


# ---- tiles ------------------------------------------------------------------------------------------------
def rock_tile(biome, top, var, left, right, below_solid):
    P = BIOMES[biome]
    base, light, dark = P["rock"]
    cap = P["cap"]
    b = pygame.Surface((TILE, TILE))
    b.fill(base)
    rng = random.Random(var * 131 + (7 if top else 3))
    for _ in range(7):
        x, y, w, h = rng.randrange(0, 28), rng.randrange(0, 28), rng.randrange(3, 9), rng.randrange(2, 5)
        b.fill(rng.choice((light, dark, sh(base, 1.12), sh(base, .88))), (x, y, w, h))
    for _ in range(3):
        b.fill(dark, (rng.randrange(0, 30), rng.randrange(4, 30), 2, 2))
    if top:
        b.fill(sh(cap, .55), (0, 0, TILE, 9))
        b.fill(cap, (0, 0, TILE, 7))
        b.fill(sh(cap, 1.25), (0, 0, TILE, 2))
        for x in range(0, TILE, 4):
            h = 7 + (rng.randrange(0, 4))
            b.fill(sh(cap, .7), (x, 7, 3, h - 7))
        b.fill(INK, (0, 0, TILE, 1))
    if not left:
        b.fill(INK, (0, 0, 1, TILE))
    if not right:
        b.fill(INK, (TILE - 1, 0, 1, TILE))
    return b


def platform_tile(biome, kind, var):
    P = BIOMES[biome]
    col = P["plat"]
    b = S(TILE, TILE)
    if kind == ONEWAY:
        b.fill(INK, (0, 0, TILE, 12))
        b.fill(col, (0, 1, TILE, 9))
        b.fill(sh(col, 1.3), (0, 1, TILE, 2))
        b.fill(sh(col, .6), (0, 8, TILE, 2))
        for x in range(4, TILE, 8):
            b.fill(sh(col, .7), (x, 3, 2, 5))
    elif kind == BRIDGE:
        b.fill(INK, (0, 0, TILE, 10))
        b.fill(sh(col, .8), (0, 1, TILE, 7))
        b.fill(sh(col, 1.2), (1, 1, TILE - 2, 2))
        b.fill(INK, (2, 10, 3, 6))
        b.fill(INK, (TILE - 5, 10, 3, 6))
        b.fill(P["glow"], (TILE // 2 - 1, 3, 2, 2))
    else:  # CRUMBLE
        pygame.draw.polygon(b, INK, [(0, 0), (TILE, 0), (TILE - 3, 16), (TILE // 2, 22), (3, 16)])
        pygame.draw.polygon(b, sh(col, 1.15), [(1, 1), (TILE - 1, 1), (TILE - 4, 14), (TILE // 2, 20), (4, 14)])
        b.fill(sh(col, 1.5), (1, 1, TILE - 2, 3))
        pygame.draw.line(b, INK, (10, 4), (14, 14), 1)
        pygame.draw.line(b, INK, (22, 4), (18, 12), 1)
    return b


def spike_tile(biome):
    P = BIOMES[biome]
    b = S(TILE, TILE)
    for k in range(4):
        x = k * 8
        pygame.draw.polygon(b, INK, [(x, TILE), (x + 4, 14), (x + 8, TILE)])
        pygame.draw.polygon(b, P["spike"], [(x + 1, TILE), (x + 4, 17), (x + 7, TILE)])
    return b


def liquid_tile(biome, frame):
    P = BIOMES[biome]
    a, c = P["liq"]
    b = pygame.Surface((TILE, TILE))
    b.fill(c)
    for x in range(0, TILE, 2):
        y = int(4 + math.sin((x + frame * 6) * .35) * 2)
        b.fill(a, (x, y, 2, TILE - y))
    b.fill(sh(a, 1.5), (0, 3, TILE, 2))
    return b


# ---- parallax backgrounds -----------------------------------------------------------------------------------
def sky(biome):
    def mk():
        P = BIOMES[biome]
        s = pygame.Surface((CW, CH))
        c0, c1 = P["sky"]
        for y in range(0, CH, 3):
            u = y / CH
            s.fill(tuple(int(c0[i] + (c1[i] - c0[i]) * u) for i in range(3)), (0, y, CW, 3))
        rng = random.Random(5)
        if biome in ("cavern", "wreck", "abyss", "core", "magma"):
            for _ in range(70):
                v = rng.randrange(90, 230)
                s.fill((v, v, min(255, v + 20)), (rng.randrange(CW), rng.randrange(CH // 2 + 80), 2, 2))
        if biome in ("jungle", "ruins", "frozen"):
            pygame.draw.circle(s, sh(P["sky"][1], 1.18), (CW - 200, 110), 54)
            pygame.draw.circle(s, sh(P["sky"][1], 1.35), (CW - 200, 110), 40)
        return s
    return cached(("sky", biome), mk)


def layer(biome, which):
    """A tileable 960-wide silhouette strip. which=0 far, 1 near."""
    def mk():
        P = BIOMES[biome]
        rng = random.Random(hash((biome, which)) & 0xffff)
        h = 330 if which == 0 else 260
        s = S(CW, h)
        col = P["far"] if which == 0 else P["near"]
        style = P["bg"]
        base = h
        x = 0
        while x < CW:
            w = rng.randrange(60, 140) if which == 0 else rng.randrange(20, 70)
            if style in ("jungle", "ice", "ruins", "lava", "core"):
                hh = rng.randrange(70, 230) if which == 0 else rng.randrange(40, 150)
                if style == "jungle" and which == 1:
                    pygame.draw.rect(s, col, (x + w // 2 - 4, base - hh, 8, hh))
                    pygame.draw.circle(s, col, (x + w // 2, base - hh), w // 2 + 8)
                    pygame.draw.circle(s, sh(col, 1.2), (x + w // 2 - 6, base - hh - 6), w // 3)
                elif style == "ruins":
                    pygame.draw.rect(s, col, (x, base - hh, w // 2, hh))
                    pygame.draw.rect(s, sh(col, 1.2), (x - 3, base - hh, w // 2 + 6, 8))
                else:
                    pygame.draw.polygon(s, col, [(x - w, base), (x + w // 2, base - hh), (x + 2 * w, base)])
                    pygame.draw.polygon(s, sh(col, 1.25), [(x + w // 2, base - hh), (x + w // 2 + w // 3, base - hh * .6), (x + w // 2 - w // 5, base - hh * .55)])
            elif style == "cave":
                hh = rng.randrange(40, 180)
                pygame.draw.polygon(s, col, [(x, 0), (x + w, 0), (x + w // 2, hh)])
                if which == 1:
                    cy = rng.randrange(120, 250)
                    pygame.draw.polygon(s, P["glow"], [(x + w // 2, base - cy), (x + w // 2 + 6, base - cy + 24), (x + w // 2 - 6, base - cy + 24)])
            elif style == "hive":
                hh = rng.randrange(60, 220)
                pygame.draw.ellipse(s, col, (x, base - hh, w, hh * 2))
                pygame.draw.ellipse(s, sh(col, 1.3), (x + w // 4, base - hh + 10, w // 2, hh // 2))
            elif style == "metal":
                hh = rng.randrange(50, 240)
                pygame.draw.rect(s, col, (x, base - hh, w, hh))
                for yy in range(base - hh + 8, base - 6, 18):
                    for xx in range(x + 6, x + w - 6, 14):
                        if rng.random() < .35:
                            s.fill(P["glow"], (xx, yy, 5, 6))
            else:  # deep
                hh = rng.randrange(60, 220)
                pygame.draw.rect(s, col, (x + w // 3, 0, 6, hh))
                pygame.draw.circle(s, P["glow"], (x + w // 3 + 3, hh), 5 if which else 3)
                pygame.draw.polygon(s, col, [(x - w, base), (x + w // 2, base - hh // 2), (x + 2 * w, base)])
            x += w
        return s
    return cached(("layer", biome, which), mk)
