#!/usr/bin/env python3
"""
WONKY KONG  -  an original arcade climber roguelike, made with pygame.

Climb the girders, dodge what the Big Wonk hurls at you, grab the Power Core,
pick an upgrade, and see how many rounds you can survive.  Stages shuffle without repeats
and get nastier every round.

Run:   python wonky_kong.py
Needs: pygame 2.x  (numpy is used for sound; the game runs silent without it)
"""
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import pygame

try:
    import numpy as np
except ImportError:  # sound is optional
    np = None

W, H = 224, 256
LARGE_SIZE = (336, 384)
G = 640.0          # gravity, px/s^2
TITLE = "WONKY KONG"


# ----------------------------------------------------------------------------
#  Tiny helpers
# ----------------------------------------------------------------------------
def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def sign(v):
    return (v > 0) - (v < 0)


def wrap_text(text, width):
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + (1 if cur else 0) <= width:
            cur = (cur + " " + word) if cur else word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------------------------
#  5x7 pixel font
# ----------------------------------------------------------------------------
_FONT_SRC = {
    "A": "01110/10001/10001/11111/10001/10001/10001",
    "B": "11110/10001/10001/11110/10001/10001/11110",
    "C": "01110/10001/10000/10000/10000/10001/01110",
    "D": "11110/10001/10001/10001/10001/10001/11110",
    "E": "11111/10000/10000/11110/10000/10000/11111",
    "F": "11111/10000/10000/11110/10000/10000/10000",
    "G": "01110/10001/10000/10111/10001/10001/01111",
    "H": "10001/10001/10001/11111/10001/10001/10001",
    "I": "01110/00100/00100/00100/00100/00100/01110",
    "J": "00111/00010/00010/00010/00010/10010/01100",
    "K": "10001/10010/10100/11000/10100/10010/10001",
    "L": "10000/10000/10000/10000/10000/10000/11111",
    "M": "10001/11011/10101/10101/10001/10001/10001",
    "N": "10001/11001/10101/10011/10001/10001/10001",
    "O": "01110/10001/10001/10001/10001/10001/01110",
    "P": "11110/10001/10001/11110/10000/10000/10000",
    "Q": "01110/10001/10001/10001/10101/10010/01101",
    "R": "11110/10001/10001/11110/10100/10010/10001",
    "S": "01111/10000/10000/01110/00001/00001/11110",
    "T": "11111/00100/00100/00100/00100/00100/00100",
    "U": "10001/10001/10001/10001/10001/10001/01110",
    "V": "10001/10001/10001/10001/10001/01010/00100",
    "W": "10001/10001/10001/10101/10101/11011/10001",
    "X": "10001/10001/01010/00100/01010/10001/10001",
    "Y": "10001/10001/01010/00100/00100/00100/00100",
    "Z": "11111/00001/00010/00100/01000/10000/11111",
    "0": "01110/10001/10011/10101/11001/10001/01110",
    "1": "00100/01100/00100/00100/00100/00100/01110",
    "2": "01110/10001/00001/00010/00100/01000/11111",
    "3": "11110/00001/00001/01110/00001/00001/11110",
    "4": "00010/00110/01010/10010/11111/00010/00010",
    "5": "11111/10000/11110/00001/00001/10001/01110",
    "6": "00110/01000/10000/11110/10001/10001/01110",
    "7": "11111/00001/00010/00100/01000/01000/01000",
    "8": "01110/10001/10001/01110/10001/10001/01110",
    "9": "01110/10001/10001/01111/00001/00010/01100",
    ".": "00000/00000/00000/00000/00000/01100/01100",
    ",": "00000/00000/00000/00000/01100/00100/01000",
    "!": "00100/00100/00100/00100/00100/00000/00100",
    "?": "01110/10001/00001/00010/00100/00000/00100",
    ":": "00000/01100/01100/00000/01100/01100/00000",
    "-": "00000/00000/00000/11111/00000/00000/00000",
    "+": "00000/00100/00100/11111/00100/00100/00000",
    "/": "00001/00010/00010/00100/01000/01000/10000",
    "'": "00100/00100/01000/00000/00000/00000/00000",
    ">": "10000/01000/00100/00010/00100/01000/10000",
    "<": "00001/00010/00100/01000/00100/00010/00001",
    "=": "00000/00000/11111/00000/11111/00000/00000",
    "*": "00000/10101/01110/11111/01110/10101/00000",
    "_": "00000/00000/00000/00000/00000/00000/11111",
    "(": "00010/00100/01000/01000/01000/00100/00010",
    ")": "01000/00100/00010/00010/00010/00100/01000",
    "%": "11001/11010/00010/00100/01000/01011/10011",
    "^": "00100/01010/10001/00000/00000/00000/00000",
    "|": "00100/00100/00100/00100/00100/00100/00100",
    "$": "00100/01111/10100/01110/00101/11110/00100",
    " ": "00000/00000/00000/00000/00000/00000/00000",
}
FONT_BITS = {k: v.split("/") for k, v in _FONT_SRC.items()}


class Font:
    def __init__(self):
        self.cache = {}

    def glyph(self, ch, color, scale):
        key = (ch, color, scale)
        s = self.cache.get(key)
        if s is None:
            bits = FONT_BITS.get(ch.upper(), FONT_BITS["?"])
            s = pygame.Surface((5 * scale, 7 * scale), pygame.SRCALPHA)
            grad = isinstance(color[0], tuple)
            for r, row in enumerate(bits):
                col = lerp_col(color[0], color[1], r / 6) if grad else color
                for c, b in enumerate(row):
                    if b == "1":
                        pygame.draw.rect(s, col, (c * scale, r * scale, scale, scale))
            self.cache[key] = s
        return s

    @staticmethod
    def width(text, scale=1):
        return max(0, len(text) * 6 * scale - scale)

    def draw(self, surf, text, x, y, color=(255, 255, 255), scale=1, shadow=None, center=False, right=False):
        text = str(text)
        if center:
            x = x - self.width(text, scale) // 2
        elif right:
            x = x - self.width(text, scale)
        x = int(x)
        y = int(y)
        if shadow:
            self.draw(surf, text, x + scale, y + scale, shadow, scale)
        for i, ch in enumerate(text):
            if ch != " ":
                surf.blit(self.glyph(ch, color, scale), (x + i * 6 * scale, y))


# ----------------------------------------------------------------------------
#  Pixel art
# ----------------------------------------------------------------------------
# Riveter uses the same 12x16 footprint for both players.
HERO_PAL = {
    "k": (22, 14, 34), "h": (19, 177, 185), "H": (121, 255, 240), "s": (250, 200, 150),
    "g": (250, 210, 60), "w": (255, 255, 255), "o": (240, 100, 40), "j": (245, 113, 42),
    "p": (57, 100, 168), "b": (137, 69, 41), "B": (83, 45, 31), "d": (217, 124, 72),
    "G": (255, 215, 79),
}
HERO_TOP = [
    "...kkkkkk...",
    "..khHHhhhk..",
    "..khhhhghk..",
    ".khHHHHhhhhk",
    "..kBBswkwk..",
    "..kBdsssssk.",
    "...kdssssk..",
    "...kkoook...",
    "..kjgpjpgk..",
    "..kjppppjk..",
    "..kspGppsk..",
]
# Back view with opposite hand and boot reaching for the next rung.
HERO_CLIMB_A = [
    "...kkkkkk...",
    "..khHHhhhk..",
    "..khhhhhhk..",
    ".khHHHHhhhk.",
    "..kBBBBBBk..",
    "ksksBBBBsk..",
    "kskkddddk...",
    "kjjkooookk..",
    ".kjpjjjjpjk.",
    "..kjppppjsk.",
    "..kkppppkk..",
    "...kpppppk..",
    "...kppkppk..",
    "...kppkbbbk.",
    "...kbbkkkk..",
    "..kbbbk.....",
]
HERO_LEGS = {
    "idle": ["..kppppppk..", "..kppkkppk..", "..kpp..ppk..", "..kbb..bbk..", ".kbbb..bbbk."],
    "walkA": ["..kppppppk..", "..kppkkppk..", ".kppk..kppk.", ".kbbk..kbbk.", "kbbbk..kbbbk"],
    "walkB": ["..kppppppk..", "...kppppk...", "...kppppk...", "...kbbbbk...", "..kbbbbbbk.."],
    "jump": ["..kppppppk..", ".kppkkkkppk.", "kppk....kppk", "kbbk....kbbk", ".kk......kk."],
}


HERO_PAL2 = dict(HERO_PAL, h=(235, 80, 80), H=(255, 175, 160), j=(205, 95, 205))


def make_sprite(rows, pal):
    w = max(len(r) for r in rows)
    s = pygame.Surface((w, len(rows)), pygame.SRCALPHA)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                s.set_at((x, y), pal[ch])
    return s


def outline(surf, color=(12, 8, 24)):
    w, h = surf.get_size()
    out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    out.blit(surf, (1, 1))
    src = out.copy()
    for y in range(h + 2):
        for x in range(w + 2):
            if src.get_at((x, y)).a == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w + 2 and 0 <= ny < h + 2 and src.get_at((nx, ny)).a > 0:
                        out.set_at((x, y), color)
                        break
    return out


def build_hero(pal=None):
    pal = pal or HERO_PAL

    def compose(top, legs):
        return make_sprite(top + HERO_LEGS[legs], pal)

    S = {}
    S["idle"] = compose(HERO_TOP, "idle")
    S["walk"] = [compose(HERO_TOP, "walkA"), compose(HERO_TOP, "walkB")]
    S["jump"] = compose(HERO_TOP, "jump")
    climbing = make_sprite(HERO_CLIMB_A, pal)
    S["climb"] = [climbing, pygame.transform.flip(climbing, True, False)]
    return S


def make_boss(pose):
    """Procedural pixel art for the Big Wonk (original ape-ish brute with mismatched eyes)."""
    S = pygame.Surface((46, 58), pygame.SRCALPHA)
    d = pygame.draw
    y0 = 14
    FD, FM, FL = (74, 44, 116), (108, 68, 158), (146, 104, 196)
    TN, TS = (236, 180, 126), (198, 136, 94)
    GOLD, RED, WHITE, BLK = (250, 210, 60), (225, 50, 60), (255, 255, 255), (30, 14, 40)
    # legs
    d.ellipse(S, FD, (8, y0 + 30, 14, 10))
    d.ellipse(S, FD, (24, y0 + 30, 14, 10))
    d.ellipse(S, FM, (10, y0 + 31, 8, 4))
    d.ellipse(S, FM, (26, y0 + 31, 8, 4))
    # body
    d.ellipse(S, FD, (4, y0 + 11, 38, 28))
    d.ellipse(S, FM, (8, y0 + 12, 30, 14))
    d.ellipse(S, TS, (11, y0 + 18, 24, 19))
    d.ellipse(S, TN, (12, y0 + 19, 22, 16))
    # belly emblem: golden gear-cross
    d.circle(S, GOLD, (23, y0 + 28), 5, 1)
    d.rect(S, GOLD, (22, y0 + 24, 2, 9))
    d.rect(S, GOLD, (19, y0 + 27, 8, 2))
    # arms
    sh_l, sh_r = (9, y0 + 17), (37, y0 + 17)
    if pose == 0:
        hl, hr = (4, y0 + 35), (42, y0 + 35)
    elif pose == 1:
        hl, hr = (17, y0 + 27), (42, y0 + 35)
    elif pose == 2:
        hl, hr = (4, y0 + 35), (29, y0 + 27)
    else:
        hl, hr = (9, y0 - 6), (37, y0 - 6)
    for sh, hd in ((sh_l, hl), (sh_r, hr)):
        d.line(S, FD, sh, hd, 9)
        d.line(S, FM, (sh[0], sh[1] - 1), (hd[0], hd[1] - 1), 4)
        d.circle(S, FD, hd, 5)
        d.circle(S, FL, (hd[0] - 1, hd[1] - 1), 2)
    # ears + head
    d.circle(S, TS, (11, y0 + 10), 3)
    d.circle(S, TS, (35, y0 + 10), 3)
    d.ellipse(S, FD, (11, y0, 24, 20))
    d.ellipse(S, FM, (13, y0 + 1, 20, 8))
    # wonky orange crest
    d.polygon(S, (255, 130, 30), [(14, y0 + 4), (13, y0 - 5), (21, y0 + 1)])
    d.polygon(S, (255, 150, 40), [(19, y0 + 2), (26, y0 - 9), (29, y0 + 2)])
    d.polygon(S, (255, 110, 30), [(27, y0 + 2), (37, y0 - 3), (33, y0 + 6)])
    d.rect(S, (255, 230, 90), (26, y0 - 9, 2, 2))
    # face
    d.ellipse(S, TS, (14, y0 + 6, 18, 13))
    d.ellipse(S, TN, (14, y0 + 6, 17, 12))
    d.line(S, FD, (15, y0 + 8), (21, y0 + 10), 2)      # wonky brows
    d.line(S, FD, (25, y0 + 10), (31, y0 + 7), 2)
    d.ellipse(S, WHITE, (16, y0 + 10, 5, 4))           # small eye
    d.rect(S, RED, (18, y0 + 11, 2, 2))
    d.ellipse(S, WHITE, (24, y0 + 9, 7, 6))            # big eye
    d.rect(S, RED, (26, y0 + 10, 3, 3))
    d.rect(S, BLK, (27, y0 + 11, 1, 1))
    d.rect(S, TS, (21, y0 + 13, 1, 1))
    d.rect(S, BLK, (20, y0 + 14, 1, 1))
    d.rect(S, BLK, (23, y0 + 14, 1, 1))
    if pose == 3:   # roaring
        d.polygon(S, BLK, [(17, y0 + 15), (30, y0 + 15), (29, y0 + 20), (18, y0 + 20)])
        d.rect(S, RED, (20, y0 + 18, 7, 2))
        d.rect(S, WHITE, (18, y0 + 15, 3, 2))
        d.rect(S, WHITE, (22, y0 + 15, 3, 2))
        d.rect(S, GOLD, (26, y0 + 15, 3, 2))
    else:           # crooked grin
        d.polygon(S, BLK, [(16, y0 + 16), (30, y0 + 15), (30, y0 + 18), (18, y0 + 19)])
        d.rect(S, WHITE, (18, y0 + 16, 3, 2))
        d.rect(S, WHITE, (22, y0 + 16, 3, 2))
        d.rect(S, GOLD, (26, y0 + 15, 2, 2))
    if pose == 3:   # gear held overhead
        cx, cy = 23, 7
        d.circle(S, (170, 175, 190), (cx, cy), 5)
        for i in range(8):
            a = i * math.pi / 4
            d.rect(S, (215, 215, 230), (round(cx + math.cos(a) * 6) - 1, round(cy + math.sin(a) * 6) - 1, 3, 3))
        d.circle(S, (60, 60, 80), (cx, cy), 2)
    return outline(S)


def make_gear(k):
    S = pygame.Surface((13, 13), pygame.SRCALPHA)
    c = (6, 6)
    ang0 = k * math.pi / 16
    pygame.draw.circle(S, (170, 175, 192), c, 4)
    for i in range(8):
        a = ang0 + i * math.pi / 4
        pygame.draw.rect(S, (216, 218, 232), (round(c[0] + math.cos(a) * 5) - 1, round(c[1] + math.sin(a) * 5) - 1, 3, 3))
    pygame.draw.circle(S, (96, 100, 125), c, 2)
    pygame.draw.line(S, (60, 62, 86), c, (round(c[0] + math.cos(ang0) * 4), round(c[1] + math.sin(ang0) * 4)))
    S.set_at((c[0] - 2, c[1] - 2), (245, 245, 255))
    return outline(S)


def make_spark(k):
    S = pygame.Surface((11, 14), pygame.SRCALPHA)
    d = pygame.draw
    lean = 1 if k else -1
    d.polygon(S, (230, 50, 40), [(5 + lean * 3, 0), (3, 5), (7, 5)])
    d.polygon(S, (240, 120, 30), [(5 - lean * 3, 2), (2, 6), (6, 6)])
    d.ellipse(S, (230, 50, 40), (1, 4, 9, 9))
    d.ellipse(S, (250, 140, 30), (2, 6, 7, 7))
    d.ellipse(S, (255, 220, 80), (3, 8, 5, 4))
    S.set_at((3, 7), (255, 255, 255))
    S.set_at((7, 7), (255, 255, 255))
    S.set_at((3, 8), (20, 10, 30))
    S.set_at((7, 8), (20, 10, 30))
    return outline(S)


def hammer_frame(body, pal, raised):
    """Compose a full pose facing right, centered on the player's feet at (18, 30)."""
    frame = pygame.Surface((36, 30), pygame.SRCALPHA)
    ink, skin, sleeve = pal["k"], pal["s"], pal["j"]
    # Keep the head, torso and moving legs, replacing the idle arms.
    frame.blit(body, (12, 14))
    for x in (12, 21):
        frame.fill((0, 0, 0, 0), (x, 22, 3, 3))
    draw = pygame.draw
    if raised:
        # The shaft angles away from the cheek into a two-handed overhead grip.
        grip, socket = (23, 20), (20, 5)
        arms = [((16, 23), (18, 23), (23, 20)), ((20, 23), (24, 22), (22, 16))]
    else:
        grip, socket = (18, 21), (33, 21)
        arms = [((20, 22), (22, 24), (24, 21)), ((16, 23), (17, 24), (20, 21))]
    for shoulder, elbow, hand in arms:
        for col, width in ((ink, 4), (sleeve, 2)):
            draw.lines(frame, col, False, (shoulder, elbow, hand), width)
    for color, thickness in ((ink, 4), ((205, 130, 60), 2)):
        draw.line(frame, color, grip, socket, thickness)
    for _, _, (x, y) in arms:
        frame.fill(ink, (x-1, y-2, 3, 4))
        frame.fill(skin, (x-1, y-1, 2, 2))
    if not raised:
        draw.line(frame, sleeve, (16, 23), (23, 23), 2)
        frame.fill(skin, (23, 21, 2, 2))
    steel = make_sprite([
        "kkkkkkkkkkkk",
        "kwwwwwwwwwwk",
        "kHSSSggSSSHk",
        "kHSSSooSSSHk",
        "kHdddoodddHk",
        "kddddddddddk",
        "kkkkkkkkkkkk",
    ], dict(pal, H=(225,240,255), S=(164,183,213), d=(88,97,137)))
    if not raised:
        steel = pygame.transform.rotate(steel, -90)
    frame.blit(steel, steel.get_rect(center=socket))
    return frame


def hammer_poses(hero, pal):
    """Cache both directions and all movement frames outside the game loop."""
    frames = {}
    for name in ("idle", "walk", "jump"):
        for step, body in enumerate(hero[name] if name=="walk" else [hero[name]]):
            for raised in (False, True):
                frame = hammer_frame(body, pal, raised)
                frames[name, step, raised, 1] = frame
                frames[name, step, raised, -1] = pygame.transform.flip(frame, True, False)
    return frames


def make_hammer_pickup():
    S = pygame.Surface((9, 11), pygame.SRCALPHA)
    pygame.draw.rect(S, (150, 100, 50), (4, 4, 2, 7))
    pygame.draw.rect(S, (230, 190, 60), (0, 0, 9, 5))
    pygame.draw.rect(S, (255, 245, 150), (0, 0, 9, 1))
    pygame.draw.rect(S, (170, 120, 30), (0, 4, 9, 1))
    return outline(S)


def make_bomb():
    S = pygame.Surface((13, 14), pygame.SRCALPHA)
    pygame.draw.circle(S, (44, 46, 70), (6, 8), 5)
    pygame.draw.circle(S, (80, 84, 120), (5, 7), 2)
    S.set_at((4, 6), (190, 200, 240))
    pygame.draw.line(S, (190, 150, 90), (7, 3), (9, 1))
    S.set_at((10, 0), (255, 200, 60))
    S.set_at((10, 1), (255, 120, 30))
    return outline(S)


# ----------------------------------------------------------------------------
#  Audio (everything synthesised at startup; silent if numpy/mixer missing)
# ----------------------------------------------------------------------------
NOTE_IDX = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name):
    n = NOTE_IDX[name[0]]
    i = 1
    if name[i] in "#b":
        n += 1 if name[i] == "#" else -1
        i += 1
    return 12 * (int(name[i:]) + 1) + n


def mfreq(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


SONGS = {
    "title": dict(bpm=132, bass="A2 A2 F2 G2 A2 A2 F2 E2".split(), lead=(
        "E5:2 E5:1 D5:1 C5:2 A4:2  C5:2 D5:1 E5:1 A4:4  F5:2 F5:1 E5:1 D5:2 C5:2  D5:2 E5:1 D5:1 B4:4  "
        "E5:2 E5:1 D5:1 C5:2 A4:2  C5:1 D5:1 E5:2 G5:2 E5:2  A5:2 G5:1 F5:1 E5:2 C5:2  B4:2 C5:1 B4:1 G#4:2 E4:2"),
        wave="square", duty=0.25),
    "s0": dict(bpm=156, bass="D2 D2 Bb1 A1".split(), lead=(
        "D5:1 F5:1 A5:2 F5:1 D5:1 A4:2  D5:1 F5:1 A5:2 G5:1 F5:1 E5:2  "
        "D5:1 F5:1 Bb5:2 A5:1 F5:1 D5:2  C#5:1 E5:1 A5:2 G5:1 E5:1 C#5:2"), wave="square", duty=0.5),
    "s1": dict(bpm=142, bass="E2 E2 C2 D2".split(), lead=(
        "E5:2 R:1 E5:1 G5:2 B4:2  E5:2 R:1 E5:1 F#5:2 D5:2  C5:2 R:1 C5:1 E5:2 G4:2  D5:2 R:1 D5:1 F#5:2 A4:2"),
        wave="square", duty=0.125),
    "s2": dict(bpm=170, bass="G2 Eb2 F2 D2".split(), lead=(
        "G5:1 D5:1 G5:1 D5:1 Bb5:1 D5:1 A5:1 D5:1  Eb5:1 G5:1 Bb5:1 G5:1 G5:2 F5:2  "
        "F5:1 A5:1 C6:1 A5:1 F5:2 E5:2  D5:1 F#5:1 A5:1 F#5:1 D6:2 C6:2"), wave="saw", duty=0.5),
    "s3": dict(bpm=150, bass="A2 F2 G2 E2".split(), lead=(
        "A5:1 E5:1 C5:1 E5:1 A5:2 G5:2  F5:1 C5:1 A4:1 C5:1 F5:2 E5:2  "
        "G5:1 D5:1 B4:1 D5:1 G5:2 F5:2  E5:2 G#5:2 B5:2 E5:2"), wave="square", duty=0.25),
    "s4": dict(bpm=128, bass="C2 G2 A2 F2".split(), lead=(
        "C5:1 E5:1 G5:1 E5:1 C6:2 G5:2  B4:1 D5:1 G5:1 D5:1 B5:2 G5:2  "
        "A4:1 C5:1 E5:1 C5:1 A5:2 E5:2  F5:1 A5:1 C6:1 A5:1 F5:2 R:2"), wave="tri", duty=0.5),
    "s5": dict(bpm=176, bass="D2 D2 Bb1 C2".split(), lead=(
        "D5:1 D5:1 A5:1 D5:1 F5:1 D5:1 A5:2  D5:1 D5:1 C6:1 D5:1 A5:1 D5:1 G5:2  "
        "Bb4:1 Bb4:1 F5:1 Bb4:1 D5:1 Bb4:1 F5:2  C5:1 C5:1 G5:1 C5:1 E5:1 C5:1 G5:2"), wave="square", duty=0.5),
    "upgrade": dict(bpm=110, bass="C3 G2 A2 F2".split(), lead=(
        "E5:2 G5:2 C6:2 G5:2  D5:2 G5:2 B5:2 G5:2  C5:2 E5:2 A5:2 E5:2  A4:2 C5:2 F5:4"), wave="tri", duty=0.5),
}


class Audio:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.sfx = {}
        self.songs = {}
        self.music_ch = None
        self.current = None
        if np is None or not pygame.mixer.get_init():
            return
        try:
            self.sr, _, self.chn = pygame.mixer.get_init()
            pygame.mixer.set_reserved(1)
            self.music_ch = pygame.mixer.Channel(0)
            self._build()
            self.ok = True
        except Exception as exc:  # pragma: no cover
            print("audio disabled:", exc)

    # -- synthesis -----------------------------------------------------------
    def tone(self, f0, dur, wave="square", duty=0.5, vol=0.4, f1=None):
        n = max(1, int(self.sr * dur))
        t = np.arange(n) / self.sr
        f = f0 if f1 is None else f0 + (f1 - f0) * t / dur
        ph = (np.cumsum(np.broadcast_to(f, (n,))) / self.sr) % 1.0
        if wave == "square":
            w = np.where(ph < duty, 1.0, -1.0)
        elif wave == "tri":
            w = 4 * np.abs(ph - 0.5) - 1
        elif wave == "saw":
            w = 2 * ph - 1
        elif wave == "sine":
            w = np.sin(2 * np.pi * ph)
        else:
            w = np.random.uniform(-1, 1, n)
        env = np.minimum(1, t / 0.004) * np.minimum(1, np.maximum(0, (dur - t)) / 0.012) * (1 - 0.4 * t / dur)
        return w * env * vol

    def seq(self, notes, wave="square", vol=0.35, step=0.07):
        parts = [self.tone(mfreq(midi(n)), step, wave, 0.5, vol) for n in notes]
        return np.concatenate(parts)

    def to_sound(self, arr, gain=1.0):
        a = np.clip(arr * gain, -1, 1)
        a = (a * 32000).astype(np.int16)
        if self.chn == 2:
            a = np.column_stack((a, a))
        return pygame.sndarray.make_sound(np.ascontiguousarray(a))

    def song(self, spec):
        eighth = 60.0 / spec["bpm"] / 2
        bars = len(spec["bass"])
        total = int(self.sr * eighth * 8 * bars) + 64
        out = np.zeros(total)

        def put(arr, at):
            i = int(at * self.sr)
            j = min(total, i + len(arr))
            out[i:j] += arr[: j - i]

        pos = 0.0
        for tok in spec["lead"].split():
            name, dur = tok.split(":")
            d = int(dur) * eighth
            if name != "R":
                put(self.tone(mfreq(midi(name)), d * 0.92, spec["wave"], spec["duty"], 0.22), pos)
            pos += d
        for b, root in enumerate(spec["bass"]):
            r = midi(root)
            for k in range(8):
                m = r + (12 if k in (2, 6) else 0)
                put(self.tone(mfreq(m), eighth * 0.85, "tri", 0.5, 0.34), (b * 8 + k) * eighth)
                if k % 2 == 1:
                    put(self.tone(0, 0.03, "noise", vol=0.07), (b * 8 + k) * eighth)
                if k % 4 == 0:
                    put(self.tone(150, 0.09, "sine", vol=0.4, f1=45), (b * 8 + k) * eighth)
        return out

    def _build(self):
        T = self.tone
        S = {}
        S["jump"] = T(280, 0.16, "square", 0.5, 0.3, 720)
        S["land"] = T(130, 0.05, "tri", vol=0.35, f1=70)
        S["step"] = T(190, 0.025, "tri", vol=0.12)
        S["climb"] = T(520, 0.03, "square", 0.25, 0.1)
        S["swing"] = T(210, 0.06, "tri", vol=0.18, f1=150)
        S["smash"] = np.concatenate([T(0, 0.06, "noise", vol=0.35), T(500, 0.18, "square", 0.5, 0.3, 90)])
        S["die"] = np.concatenate([T(700 - i * 55, 0.07, "square", 0.5, 0.3) for i in range(12)])
        S["hit"] = np.concatenate([T(0, 0.08, "noise", vol=0.4), T(300, 0.2, "square", 0.5, 0.3, 80)])
        S["pickup"] = self.seq(["C5", "E5", "G5", "C6"], "square", 0.3, 0.05)
        S["core"] = self.seq(["C5", "E5", "G5", "C6", "E6", "G6", "C7"], "square", 0.3, 0.06)
        S["select"] = T(820, 0.04, "square", 0.5, 0.2)
        S["confirm"] = np.concatenate([T(520, 0.05, "square", 0.5, 0.25), T(880, 0.09, "square", 0.5, 0.25)])
        S["throw"] = np.concatenate([T(0, 0.12, "noise", vol=0.2), T(110, 0.14, "sine", vol=0.4, f1=60)])
        S["stomp"] = T(100, 0.1, "sine", vol=0.45, f1=40)
        S["tick"] = T(1300, 0.018, "square", 0.5, 0.12)
        S["score"] = T(900, 0.08, "square", 0.5, 0.2, 1500)
        S["oneup"] = self.seq(["E5", "G5", "E6", "C6", "D6", "G6"], "square", 0.28, 0.06)
        S["shield"] = T(900, 0.25, "tri", vol=0.3, f1=300)
        S["warn"] = T(440, 0.1, "square", 0.5, 0.15)
        S["clear"] = self.seq(["C5", "E5", "G5", "C6", "G5", "C6", "E6", "G6", "C7"], "square", 0.28, 0.08)
        S["over"] = self.seq(["G4", "E4", "C4", "A3", "F3", "D3", "C3"], "saw", 0.25, 0.16)
        self.sfx = {k: self.to_sound(v) for k, v in S.items()}
        for name, spec in SONGS.items():
            self.songs[name] = self.to_sound(self.song(spec), 0.8)

    # -- playback ------------------------------------------------------------
    def play(self, name):
        if self.ok and not self.muted:
            s = self.sfx.get(name)
            if s:
                s.play()

    def music(self, name, loops=-1):
        self.current = name
        if not self.ok:
            return
        self.music_ch.stop()
        if name and name in self.songs:
            self.music_ch.set_volume(0.0 if self.muted else 0.5)
            self.music_ch.play(self.songs[name], loops=loops)

    def set_muted(self, m):
        self.muted = m
        if self.ok:
            self.music_ch.set_volume(0.0 if m else 0.5)
            if m:
                pygame.mixer.stop()
                if self.current:
                    self.music_ch.play(self.songs[self.current], loops=-1)
                    self.music_ch.set_volume(0.0)


# ----------------------------------------------------------------------------
#  Input (keyboard + gamepad, unified)
# ----------------------------------------------------------------------------
K = pygame
KEYMAP = {
    "left": (K.K_LEFT, K.K_a), "right": (K.K_RIGHT, K.K_d),
    "up": (K.K_UP, K.K_w), "down": (K.K_DOWN, K.K_s),
    "jump": (K.K_SPACE, K.K_z, K.K_x, K.K_k),
    "confirm": (K.K_RETURN, K.K_SPACE, K.K_z, K.K_KP_ENTER),
    "back": (K.K_ESCAPE, K.K_BACKSPACE),
    "pause": (K.K_ESCAPE, K.K_p, K.K_TAB, K.K_RETURN),
}
# raw-joystick fallback (only used for pads SDL has no mapping for)
PAD_BUTTONS = {
    "jump": (0, 1, 2, 3), "confirm": (0,), "back": (1,), "pause": (6, 7, 9),
}
# two-player co-op: player 1 = left side of the keyboard (or the first pad), player 2 = arrows (or the second pad)
KEYMAP_P = [
    {"left": (K.K_a,), "right": (K.K_d,), "up": (K.K_w,), "down": (K.K_s,), "jump": (K.K_SPACE, K.K_z, K.K_x, K.K_f, K.K_LSHIFT)},
    {"left": (K.K_LEFT,), "right": (K.K_RIGHT,), "up": (K.K_UP,), "down": (K.K_DOWN,),
     "jump": (K.K_RCTRL, K.K_RSHIFT, K.K_k, K.K_l, K.K_KP0, K.K_SLASH)},
]
MOVE_ACTS = {"left", "right", "up", "down", "jump"}


class Input:
    """Keyboard + gamepad.  Pads SDL knows (Xbox, PlayStation, Switch...) go through the
    standardised game-controller API so A / B / Start are the same on every pad."""

    def __init__(self):
        self.held = set()
        self.pressed = set()
        self.typed = []
        self.pads = {}     # raw joysticks
        self.ctrls = {}    # mapped controllers
        self.ev_pressed = set()
        self.held_p = [set(), set()]
        self.pressed_p = [set(), set()]
        self.start_confirms = True   # Start acts as "confirm" in menus (not in-game)
        try:
            from pygame._sdl2 import controller as _c
            _c.init()
            self._c = _c
        except Exception:
            self._c = None
        self.order = []   # controller ids, player 1 first
        for i in range(pygame.joystick.get_count()):
            self.add_pad(i)
        self.read_order()

    def read_order(self):
        """Players follow the order pygame lists controllers in (the launcher puts player 1 first)."""
        self.order = []
        for i in range(pygame.joystick.get_count()):
            try:
                self.order.append(pygame.joystick.Joystick(i).get_instance_id())
            except pygame.error:
                pass

    def add_pad(self, index):
        try:
            if self._c and self._c.is_controller(index):
                c = self._c.Controller(index)
                self.ctrls[c.as_joystick().get_instance_id()] = c
                return
        except Exception:
            pass
        try:
            j = pygame.joystick.Joystick(index)
            self.pads[j.get_instance_id()] = j
        except Exception:
            pass

    def _ctrl_button(self, b):
        out = set()
        if b in (pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_B,
                 pygame.CONTROLLER_BUTTON_X, pygame.CONTROLLER_BUTTON_Y):
            out.add("jump")
        if b == pygame.CONTROLLER_BUTTON_A:
            out.add("confirm")
        if b == pygame.CONTROLLER_BUTTON_B:
            out.add("back")
        if b in (pygame.CONTROLLER_BUTTON_START, pygame.CONTROLLER_BUTTON_BACK):
            out.add("pause")
            if b == pygame.CONTROLLER_BUTTON_START and self.start_confirms:
                out.add("confirm")
        if b == pygame.CONTROLLER_BUTTON_DPAD_LEFT:
            out.add("left")
        if b == pygame.CONTROLLER_BUTTON_DPAD_RIGHT:
            out.add("right")
        if b == pygame.CONTROLLER_BUTTON_DPAD_UP:
            out.add("up")
        if b == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
            out.add("down")
        return out

    def poll(self, events):
        self.ev_pressed = set()
        self.typed = []
        for e in events:
            if e.type == pygame.KEYDOWN:
                for act, keys in KEYMAP.items():
                    if e.key in keys:
                        self.ev_pressed.add(act)
                if e.key in (K.K_LEFT, K.K_a):
                    self.ev_pressed.add("left")
                if e.key in (K.K_RIGHT, K.K_d):
                    self.ev_pressed.add("right")
                if e.key in (K.K_UP, K.K_w):
                    self.ev_pressed.add("up")
                if e.key in (K.K_DOWN, K.K_s):
                    self.ev_pressed.add("down")
                if e.unicode and e.unicode.isalpha():
                    self.typed.append(e.unicode.upper())
            elif e.type == pygame.CONTROLLERBUTTONDOWN:
                self.ev_pressed |= self._ctrl_button(e.button)
            elif e.type == pygame.JOYBUTTONDOWN:
                if getattr(e, "instance_id", -1) in self.ctrls:
                    continue
                for act, btns in PAD_BUTTONS.items():
                    if e.button in btns:
                        self.ev_pressed.add(act)
                if e.button in (7, 9) and self.start_confirms:
                    self.ev_pressed.add("confirm")
            elif e.type == pygame.JOYDEVICEADDED:
                self.add_pad(e.device_index)
                self.read_order()
            elif e.type == pygame.JOYDEVICEREMOVED:
                iid = getattr(e, "instance_id", -1)
                self.pads.pop(iid, None)
                self.ctrls.pop(iid, None)
                self.read_order()
        cur = set()
        keys = pygame.key.get_pressed()
        for act, ks in KEYMAP.items():
            if any(keys[k] for k in ks):
                cur.add(act)
        for c in list(self.ctrls.values()):
            try:
                ax = c.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32768.0
                ay = c.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32768.0
                if ax < -0.5:
                    cur.add("left")
                if ax > 0.5:
                    cur.add("right")
                if ay < -0.5:
                    cur.add("up")
                if ay > 0.5:
                    cur.add("down")
                for b in (pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_DPAD_RIGHT,
                          pygame.CONTROLLER_BUTTON_DPAD_UP, pygame.CONTROLLER_BUTTON_DPAD_DOWN,
                          pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_B,
                          pygame.CONTROLLER_BUTTON_X, pygame.CONTROLLER_BUTTON_Y,
                          pygame.CONTROLLER_BUTTON_START, pygame.CONTROLLER_BUTTON_BACK):
                    if c.get_button(b):
                        cur |= self._ctrl_button(b)
            except Exception:
                pass
        for j in list(self.pads.values()):
            try:
                ax = j.get_axis(0) if j.get_numaxes() > 0 else 0
                ay = j.get_axis(1) if j.get_numaxes() > 1 else 0
                hx = hy = 0
                if j.get_numhats() > 0:
                    hx, hy = j.get_hat(0)
                if ax < -0.5 or hx < 0:
                    cur.add("left")
                if ax > 0.5 or hx > 0:
                    cur.add("right")
                if ay < -0.5 or hy > 0:
                    cur.add("up")
                if ay > 0.5 or hy < 0:
                    cur.add("down")
                nb = j.get_numbuttons()
                for act, btns in PAD_BUTTONS.items():
                    if any(b < nb and j.get_button(b) for b in btns):
                        cur.add(act)
            except pygame.error:
                pass
        self.pressed = (cur - self.held) | self.ev_pressed
        self.held = cur
        self._poll_players(events)

    def _ctrl_held(self, c):
        out = set()
        try:
            ax = c.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32768.0
            ay = c.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32768.0
            if ax < -0.5:
                out.add("left")
            if ax > 0.5:
                out.add("right")
            if ay < -0.5:
                out.add("up")
            if ay > 0.5:
                out.add("down")
            for b in (pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_DPAD_RIGHT,
                      pygame.CONTROLLER_BUTTON_DPAD_UP, pygame.CONTROLLER_BUTTON_DPAD_DOWN,
                      pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_B,
                      pygame.CONTROLLER_BUTTON_X, pygame.CONTROLLER_BUTTON_Y):
                if c.get_button(b):
                    out |= self._ctrl_button(b)
        except Exception:
            pass
        return out & MOVE_ACTS

    def _joy_held(self, j):
        out = set()
        try:
            ax = j.get_axis(0) if j.get_numaxes() > 0 else 0
            ay = j.get_axis(1) if j.get_numaxes() > 1 else 0
            hx = hy = 0
            if j.get_numhats() > 0:
                hx, hy = j.get_hat(0)
            if ax < -0.5 or hx < 0:
                out.add("left")
            if ax > 0.5 or hx > 0:
                out.add("right")
            if ay < -0.5 or hy > 0:
                out.add("up")
            if ay > 0.5 or hy < 0:
                out.add("down")
            nb = j.get_numbuttons()
            if any(b < nb and j.get_button(b) for b in PAD_BUTTONS["jump"]):
                out.add("jump")
        except pygame.error:
            pass
        return out

    def _poll_players(self, events):
        """Separate input for the two co-op players (keyboard halves, pad 1 / pad 2)."""
        have = list(self.ctrls) + list(self.pads)
        order = [i for i in self.order if i in have] + sorted(i for i in have if i not in self.order)

        def who(iid):
            return min(1, order.index(iid)) if iid in order else 0

        ev = [set(), set()]
        for e in events:
            if e.type == pygame.KEYDOWN:
                for i, km in enumerate(KEYMAP_P):
                    for act, ks in km.items():
                        if e.key in ks:
                            ev[i].add(act)
            elif e.type == pygame.CONTROLLERBUTTONDOWN:
                ev[who(getattr(e, "instance_id", -1))] |= self._ctrl_button(e.button) & MOVE_ACTS
            elif e.type == pygame.JOYBUTTONDOWN:
                iid = getattr(e, "instance_id", -1)
                if iid not in self.ctrls and e.button in PAD_BUTTONS["jump"]:
                    ev[who(iid)].add("jump")
        cur = [set(), set()]
        keys = pygame.key.get_pressed()
        for i, km in enumerate(KEYMAP_P):
            for act, ks in km.items():
                if any(keys[k] for k in ks):
                    cur[i].add(act)
        for iid, c in list(self.ctrls.items()):
            cur[who(iid)] |= self._ctrl_held(c)
        for iid, j in list(self.pads.items()):
            cur[who(iid)] |= self._joy_held(j)
        self.pressed_p = [(cur[i] - self.held_p[i]) | ev[i] for i in range(2)]
        self.held_p = cur

    @property
    def pad_connected(self):
        return bool(self.pads or self.ctrls)


# ----------------------------------------------------------------------------
#  Saved data
# ----------------------------------------------------------------------------
def save_dir():
    base = os.environ.get("APPDATA")
    p = Path(base) / "WonkyKong" if base else Path.home() / ".wonkykong"
    try:
        p.mkdir(parents=True, exist_ok=True)
        return p
    except OSError:
        return Path(__file__).resolve().parent


DEFAULT_SCORES = [("WNK", 25000, 7), ("KNG", 18000, 5), ("ACE", 12000, 4), ("ZIP", 8000, 3), ("BOP", 5000, 2),
                  ("MOO", 3500, 2), ("JAM", 2500, 1), ("PIX", 1500, 1), ("TOT", 1000, 1), ("BIT", 500, 1)]


DEFAULT_COOP = [("WNK+KNG", 40000, 8), ("ACE+ZIP", 28000, 6), ("BOP+MOO", 20000, 5), ("JAM+PIX", 14000, 4),
                ("TOT+BIT", 9000, 3), ("AAA+BBB", 6000, 3), ("CAT+DOG", 4000, 2), ("SUN+MON", 2500, 2),
                ("RED+BLU", 1500, 1), ("YOU+ME!", 800, 1)]


class Store:
    def __init__(self):
        self.path = save_dir() / "wonky_kong_save.json"
        self.scores = [dict(name=n, score=s, round=r) for n, s, r in DEFAULT_SCORES]
        self.coop_scores = [dict(name=n, score=s, round=r) for n, s, r in DEFAULT_COOP]
        self.settings = dict(fullscreen=False, muted=False, crt=True)
        try:
            data = json.loads(self.path.read_text())
            if isinstance(data.get("scores"), list):
                self.scores = [dict(name=str(x["name"])[:3], score=int(x["score"]), round=int(x.get("round", 1)))
                               for x in data["scores"]][:10]
            if isinstance(data.get("coop_scores"), list):
                self.coop_scores = [dict(name=str(x["name"])[:7], score=int(x["score"]), round=int(x.get("round", 1)))
                                    for x in data["coop_scores"]][:10]
            self.settings.update({k: v for k, v in data.get("settings", {}).items() if k in self.settings})
        except Exception:
            pass
        self.scores.sort(key=lambda s: -s["score"])
        self.coop_scores.sort(key=lambda s: -s["score"])

    def save(self):
        try:
            self.path.write_text(json.dumps(dict(scores=self.scores, coop_scores=self.coop_scores,
                                                 settings=self.settings), indent=1))
        except OSError:
            pass

    @property
    def hi(self):
        return self.scores[0]["score"] if self.scores else 0

    def hi_for(self, coop=False):
        t = self.coop_scores if coop else self.scores
        return t[0]["score"] if t else 0

    def qualifies(self, score, coop=False):
        t = self.coop_scores if coop else self.scores
        return score > 0 and (len(t) < 10 or score > t[-1]["score"])

    def add(self, name, score, rnd, coop=False):
        t = self.coop_scores if coop else self.scores
        t.append(dict(name=name, score=score, round=rnd))
        t.sort(key=lambda s: -s["score"])
        del t[10:]
        self.save()

# ----------------------------------------------------------------------------
#  Difficulty settings  (everything the balance simulator tunes lives here)
# ----------------------------------------------------------------------------
# r = round number starting at 0.  A round is one level; every 3rd round is a boss round.
TUNE_V1 = dict(           # the original settings (balance v1), kept so old play data can be reproduced
    gear_ramp=0.06, gear_cap=2.0,                          # gear speed: 1 + gear_ramp*r, capped
    throw_start=2.5, throw_ramp=0.13, throw_min=0.95,      # seconds between throws: start - ramp*r, floored
    boss_throw=0.82, boss_double=0.30,                     # boss rounds: throw faster / more double throws
    ladder0=0.16, ladder_ramp=0.02, ladder_cap=0.45,       # chance a gear rides down a ladder
    double_start=3, double_ramp=0.08, double_cap=0.40,     # double throws begin at round double_start
    bonus0=4500, bonus_ramp=150, bonus_min=2500,           # bonus timer at the start of a level
    spark_every=2, spark_max=5,                            # +1 spark every spark_every rounds
    spark_speed0=22.0, spark_ramp=2.5,                     # spark speed: speed0 + ramp*r
    lives=3, life_every=20000,                             # starting lives, points per extra life
    belt_scale=1.0, belt_resist=1.0,                       # conveyor strength; push while walking against a belt
)
TUNE_V2 = dict(TUNE_V1, gear_ramp=0.04, gear_cap=1.8, throw_start=2.6, throw_ramp=0.09, throw_min=1.1,
               boss_throw=0.9, boss_double=0.15, ladder0=0.14, ladder_ramp=0.015, ladder_cap=0.40,
               double_start=4, double_ramp=0.06, double_cap=0.35, bonus_ramp=100, bonus_min=2800,
               spark_every=3, spark_speed0=20.0, spark_ramp=1.6, belt_scale=0.6, belt_resist=0.5)
# Balance v3 as shipped: ramp x0.3, 3 lives, extra life every 9000 points (found with tune_balance.py); an average
# run lasts about 6 to 7 minutes.  Re-run the tuner and paste its output here to change it.
TUNE = dict(TUNE_V2, **{'gear_ramp': 0.012, 'throw_ramp': 0.027, 'ladder_ramp': 0.0045, 'double_ramp': 0.018, 'bonus_ramp': 30.0, 'spark_ramp': 0.48, 'life_every': 9000})
LEVEL_EASE = {'GIRDERS': 0.9, 'FACTORY': 0.35, 'TOWER': 0.35, 'ROOFTOPS': 0.8, 'RUINS': 0.51, 'FOUNDRY': 0.8, 'ICE CAVE': 0.47, 'SKY BRIDGE': 0.67, 'JUNGLE': 0.78, 'HAUNTED': 0.35, 'SPIRAL': 0.72, 'GAUNTLET': 0.67, 'FAST LANE': 0.94, 'CANDY LAND': 0.67, 'DEEP SEA': 0.54, 'CASTLE': 0.56, 'TEMPLE': 0.5, 'VOLCANO': 0.8, 'SKYLIFT': 0.35, 'TOY ROOM': 0.42, 'FLOOD': 0.86, 'MINE SHAFT': 0.35, 'KITCHEN': 0.8, 'LIBRARY': 0.64, 'PIRATE SHIP': 0.84}           # per-level trim: below 1.0 = gentler (slower gears/sparks, longer gaps between throws)
TUNE_SHIPPED, EASE_SHIPPED = dict(TUNE), dict(LEVEL_EASE)


# ----------------------------------------------------------------------------
#  Play log (feeds the hidden stats page and the balance simulator)
# ----------------------------------------------------------------------------
BALANCE_VERSION = 3       # bump when difficulty settings change so old plays can be told apart


def fmt_time(sec):
    sec = int(round(sec))
    return "%d:%02d" % (sec // 60, sec % 60)


def analyse(runs):
    """Numbers shared by the stats page and the text report (latest balance version only)."""
    import statistics
    from collections import Counter
    if not runs:
        return None
    bal = max(r.get("bal", 1) for r in runs)
    rs = [r for r in runs if r.get("bal", 1) == bal]
    A = dict(bal=bal, n=len(rs), n_all=len(runs), coop=sum(1 for r in rs if r.get("coop")))
    walls = [r["wall"] for r in rs]
    A["wall_avg"], A["wall_med"] = statistics.mean(walls), statistics.median(walls)
    A["wall_min"], A["wall_max"] = min(walls), max(walls)
    A["play_avg"] = statistics.mean(r.get("play", 0) for r in rs)
    A["upg_avg"] = statistics.mean(r.get("upg", 0) for r in rs)
    A["pause_avg"] = statistics.mean(r.get("paused", 0) for r in rs)
    A["rounds_avg"] = statistics.mean(r["rounds"] for r in rs)
    A["rounds_best"] = max(r["rounds"] for r in rs)
    A["score_avg"] = statistics.mean(r["score"] for r in rs)
    A["score_best"] = max(r["score"] for r in rs)
    att = [a for r in rs for a in r.get("att", [])]
    A["tries"] = len(att)
    A["win_pct"] = 100.0 * sum(1 for a in att if a["o"] == "clear") / max(1, len(att))
    kill = Counter(a["c"] for a in att if a["o"] == "death")
    A["kill"] = kill.most_common()
    lv = {}
    for a in att:
        d = lv.setdefault(a["l"], dict(tries=0, clears=0, csecs=0.0, dsecs=0.0, deaths=0, cause=Counter()))
        d["tries"] += 1
        if a["o"] == "clear":
            d["clears"] += 1
            d["csecs"] += a["s"]
        else:
            d["deaths"] += 1
            d["dsecs"] += a["s"]
            d["cause"][a["c"]] += 1
    A["levels"] = lv
    rd = {}
    for a in att:
        d = rd.setdefault(min(a["r"], 12), dict(tries=0, clears=0))
        d["tries"] += 1
        d["clears"] += a["o"] == "clear"
    A["by_round"] = rd
    A["last"] = rs[-1]
    A["recent"] = rs[-14:][::-1]
    return A


def build_report(runs):
    A = analyse(runs)
    if not A:
        return "WONKY KONG play stats\n\nNo runs recorded yet.\n"
    L = ["WONKY KONG - play stats (balance v%d, %d runs%s)" % (
        A["bal"], A["n"], "" if A["n"] == A["n_all"] else ", %d older runs ignored" % (A["n_all"] - A["n"])), ""]
    L.append("Runs: %d (%d co-op)" % (A["n"], A["coop"]))
    L.append("Run time start->game over: avg %s  median %s  shortest %s  longest %s" % (
        fmt_time(A["wall_avg"]), fmt_time(A["wall_med"]), fmt_time(A["wall_min"]), fmt_time(A["wall_max"])))
    L.append("  of which in levels %s, upgrade screens %s, paused %s (averages)" % (
        fmt_time(A["play_avg"]), fmt_time(A["upg_avg"]), fmt_time(A["pause_avg"])))
    L.append("Rounds reached: avg %.1f  best %d" % (A["rounds_avg"], A["rounds_best"]))
    L.append("Score: avg %d  best %d" % (A["score_avg"], A["score_best"]))
    L.append("Level attempts: %d, won %.0f%%" % (A["tries"], A["win_pct"]))
    tot = sum(v for _, v in A["kill"]) or 1
    L.append("Killed by: " + ", ".join("%s %d%%" % (k, 100 * v // tot) for k, v in A["kill"]))
    L.append("")
    L.append("%-12s %5s %5s %7s %7s  %s" % ("LEVEL", "tries", "won%", "win s", "die s", "killers"))
    for name, d in sorted(A["levels"].items(), key=lambda kv: kv[1]["clears"] / max(1, kv[1]["tries"])):
        L.append("%-12s %5d %4.0f%% %7.0f %7.0f  %s" % (
            name, d["tries"], 100.0 * d["clears"] / d["tries"], d["csecs"] / max(1, d["clears"]),
            d["dsecs"] / max(1, d["deaths"]), ", ".join("%s %d" % kv for kv in d["cause"].most_common(3))))
    L.append("")
    L.append("By round: " + "  ".join("R%d%s %d/%d" % (k, "+" if k == 12 else "", v["clears"], v["tries"])
                                      for k, v in sorted(A["by_round"].items())))
    L.append("")
    L.append("Recent runs (newest first):")
    L.append("%-5s %-6s %-3s %-9s %-8s %s" % ("mode", "time", "rnd", "score", "ended", "last death"))
    for r in A["recent"]:
        deaths = [a for a in r.get("att", []) if a["o"] == "death"]
        L.append("%-5s %-6s %-3d %-9d %-8s %s" % (
            "coop" if r.get("coop") else "solo", fmt_time(r["wall"]), r["rounds"], r["score"], r.get("end", ""),
            ("%s on %s" % (deaths[-1]["c"], deaths[-1]["l"])) if deaths else ""))
    L.append("")
    L.append("Upgrades picked in the last runs: " + "; ".join(
        ",".join("%s%d" % kv for kv in (r.get("ups") or [{}])[0].items()) or "none" for r in A["recent"][:8]))
    return "\n".join(L) + "\n"


class PlayLog:
    MAX_RUNS = 400

    def __init__(self):
        self.path = save_dir() / "play_log.json"
        self.txt_path = save_dir() / "play_stats.txt"
        self.runs = []
        try:
            d = json.loads(self.path.read_text())
            if isinstance(d.get("runs"), list):
                self.runs = d["runs"][-self.MAX_RUNS:]
        except Exception:
            pass

    def add(self, rec):
        self.runs.append(rec)
        self.runs = self.runs[-self.MAX_RUNS:]
        self.save()

    def save(self):
        try:
            self.path.write_text(json.dumps(dict(version=1, runs=self.runs), separators=(",", ":")))
            self.txt_path.write_text(build_report(self.runs))
        except OSError:
            pass


class RunTracker:
    """Wall-clock bookkeeping for one run, from pressing start to game over (menus, pauses and upgrade screens included)."""

    def __init__(self, game, coop):
        self.g = game
        self.coop = coop
        self.t0 = game.now()
        self.paused = 0.0
        self.upg = 0.0
        self.up_t0 = None
        self.att = None
        self.attempts = []
        self.done = False

    def add_pause(self, dt):
        self.paused += dt
        if self.att and self.att["t_run"] is not None:
            self.att["p"] += dt

    def begin_attempt(self, name, rnd, boss):
        self.att = dict(l=name, r=rnd + 1, b=int(boss), t_run=None, p=0.0)

    def mark_run(self):
        if self.att and self.att["t_run"] is None:
            self.att["t_run"] = self.g.now()

    def end_attempt(self, outcome, cause="", lost=0):
        a, self.att = self.att, None
        if not a:
            return
        t_run = a["t_run"] if a["t_run"] is not None else self.g.now()
        self.attempts.append(dict(l=a["l"], r=a["r"], b=a["b"], o=outcome, c=cause,
                                  s=round(max(0.0, self.g.now() - t_run - a["p"]), 1), x=lost))

    def pick_start(self):
        self.up_t0 = self.g.now()

    def pick_end(self):
        if self.up_t0 is not None:
            self.upg += self.g.now() - self.up_t0
            self.up_t0 = None

    def finish(self, why):
        if self.done:
            return None
        self.done = True
        g, run = self.g, self.g.run
        wall = g.now() - self.t0
        if not self.attempts and wall < 8:
            return None
        return dict(ts=time.strftime("%Y-%m-%d %H:%M"), bal=BALANCE_VERSION, coop=int(self.coop), end=why,
                    wall=round(wall, 1), paused=round(self.paused, 1), upg=round(self.upg, 1),
                    play=round(sum(a["s"] for a in self.attempts), 1), rounds=run.round + 1,
                    won=sum(1 for a in self.attempts if a["o"] == "clear"), score=run.total,
                    ups=[dict(p.up) for p in run.profiles], att=self.attempts)


# ----------------------------------------------------------------------------
#  Stage geometry
# ----------------------------------------------------------------------------
class Seg:
    """One platform segment.  flags (comma separated): c = crumbles, i = ice, mAMP/PERIOD = slides."""

    def __init__(self, row, x1, y1, x2, y2, conv=0.0, flags=""):
        self.row = row
        self.x1, self.y1, self.x2, self.y2 = float(x1), float(y1), float(x2), float(y2)
        self.conv = self.base_conv = conv * TUNE["belt_scale"]
        self.crumble = self.ice = False
        self.mover = None
        self.lift = None
        for tok in flags.split(","):
            if tok == "c":
                self.crumble = True
            elif tok == "i":
                self.ice = True
            elif tok.startswith("m"):
                amp, per = tok[1:].split("/")[:2]
                self.mover = (float(amp), float(per))
            elif tok.startswith("v"):          # vertical lift: vAMP/PERIOD[/PHASE]
                parts = tok[1:].split("/")
                self.lift = (float(parts[0]), float(parts[1]), float(parts[2]) if len(parts) > 2 else 0.0)
        self.bx1, self.bx2 = self.x1, self.x2
        self.by1, self.by2 = self.y1, self.y2
        self.voff = 0.0
        self.dx = 0.0
        self.alive = True
        self.timer = 0.0
        self.respawn = 0.0
        self.img = None
        self.img_oy = 0

    @property
    def dynamic(self):
        return self.crumble or self.mover is not None or self.lift is not None

    def reset(self):
        self.conv = self.base_conv
        self.x1, self.x2 = self.bx1, self.bx2
        self.y1, self.y2 = self.by1, self.by2
        self.voff = 0.0
        self.dx = 0.0
        self.alive = True
        self.timer = 0.0
        self.respawn = 0.0

    def y_at(self, x):
        if self.x2 == self.x1:
            return self.y1
        return self.y1 + (self.y2 - self.y1) * (x - self.x1) / (self.x2 - self.x1)

    @property
    def downhill(self):
        """+1 if it slopes down to the right, -1 left, 0 flat."""
        return sign(self.y2 - self.y1)


class Ladder:
    def __init__(self, stage, x, row_top, row_bot):
        self.x, self.row_top, self.row_bot = x, row_top, row_bot
        self.seg_top = stage.seg_at(row_top, x)
        self.seg_bot = stage.seg_at(row_bot, x)
        assert self.seg_top and self.seg_bot, (stage.name, x, row_top, row_bot)
        self.y_top = self.seg_top.y_at(x)
        self.y_bot = self.seg_bot.y_at(x)


# --- backgrounds --------------------------------------------------------------
def gradient(surf, stops, step=4):
    for y in range(0, H, step):
        t = y / H
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                surf.fill(lerp_col(c0, c1, (t - t0) / max(1e-6, t1 - t0)), (0, y, W, step))
                break


def skyline(surf, rnd, col, hmin, hmax, win=None, wcol=(250, 220, 110)):
    x = 0
    while x < W:
        bw, bh = rnd.randrange(14, 28), rnd.randrange(hmin, hmax)
        pygame.draw.rect(surf, col, (x, H - bh, bw, bh))
        if win:
            for wy in range(H - bh + 4, H - 6, 8):
                for wx in range(x + 3, x + bw - 3, 6):
                    if rnd.random() < win:
                        surf.fill(wcol, (wx, wy, 2, 3))
        x += bw


def bg_night(surf, rnd):
    gradient(surf, [(0, (10, 8, 38)), (0.5, (40, 20, 80)), (1, (96, 42, 116))])
    for _ in range(70):
        c = rnd.choice([(255, 255, 255), (255, 240, 170), (170, 200, 255)])
        surf.set_at((rnd.randrange(W), rnd.randrange(0, 160)), c)
    pygame.draw.circle(surf, (245, 238, 205), (182, 44), 11)
    pygame.draw.circle(surf, (24, 16, 56), (187, 40), 10)
    skyline(surf, rnd, (36, 20, 72), 40, 110, 0.25, (160, 120, 90))
    skyline(surf, rnd, (20, 12, 46), 20, 80, 0.25)


def bg_brick(surf, rnd):
    surf.fill((14, 34, 46))
    for y in range(0, H, 8):
        off = 8 if (y // 8) % 2 else 0
        for x in range(-16, W, 16):
            pygame.draw.rect(surf, (20, 48, 62), (x + off + 1, y + 1, 14, 6))
            pygame.draw.rect(surf, (28, 64, 80), (x + off + 1, y + 1, 14, 1))
    for cx, cy, r in ((40, 120, 30), (190, 210, 26), (176, 92, 22), (30, 214, 18)):
        for i in range(12):
            a = i * math.pi / 6
            pygame.draw.circle(surf, (10, 26, 36), (round(cx + math.cos(a) * (r + 3)), round(cy + math.sin(a) * (r + 3))), 4)
        pygame.draw.circle(surf, (10, 26, 36), (cx, cy), r)
        pygame.draw.circle(surf, (20, 48, 62), (cx, cy), r // 3)
    for x in (6, 214):
        pygame.draw.rect(surf, (60, 40, 30), (x, 0, 6, H))
        pygame.draw.rect(surf, (96, 64, 40), (x, 0, 2, H))


def bg_lattice(surf, rnd):
    gradient(surf, [(0, (10, 6, 30)), (1, (60, 18, 84))])
    for x in range(-H, W, 28):
        pygame.draw.line(surf, (34, 18, 70), (x, 0), (x + H, H))
        pygame.draw.line(surf, (34, 18, 70), (x + H, 0), (x, H))
    for _ in range(40):
        surf.set_at((rnd.randrange(W), rnd.randrange(H)), (150, 110, 230))
    for x in (0, 216):
        pygame.draw.rect(surf, (28, 16, 60), (x, 0, 8, H))
        pygame.draw.rect(surf, (70, 44, 130), (x + (6 if x == 0 else 0), 0, 2, H))


def bg_sunset(surf, rnd):
    gradient(surf, [(0, (34, 14, 76)), (0.55, (214, 84, 110)), (1, (255, 176, 96))])
    pygame.draw.circle(surf, (255, 236, 170), (150, 178), 24)
    skyline(surf, rnd, (126, 54, 112), 50, 120)
    skyline(surf, rnd, (52, 22, 70), 30, 90, 0.22, (255, 200, 110))


def bg_desert(surf, rnd):
    gradient(surf, [(0, (52, 30, 96)), (0.45, (214, 110, 96)), (1, (252, 192, 104))])
    pygame.draw.circle(surf, (255, 226, 150), (172, 150), 20)
    pygame.draw.polygon(surf, (160, 76, 78), [(10, 214), (64, 150), (118, 214)])
    pygame.draw.polygon(surf, (128, 56, 70), [(84, 214), (126, 170), (168, 214)])
    for x in range(W):
        y1 = 214 + int(math.sin(x / 19.0) * 5)
        surf.fill((196, 104, 62), (x, y1, 1, H - y1))
        y2 = 232 + int(math.sin(x / 11.0 + 2) * 4)
        surf.fill((140, 70, 56), (x, y2, 1, H - y2))
    for x in (34, 118, 198):
        pygame.draw.rect(surf, (176, 98, 72), (x, 176, 10, 46))
        pygame.draw.rect(surf, (210, 130, 90), (x, 176, 3, 46))
        pygame.draw.rect(surf, (176, 98, 72), (x - 2, 172, 14, 6))


def bg_lava(surf, rnd):
    gradient(surf, [(0, (14, 4, 12)), (0.6, (64, 12, 18)), (0.86, (200, 60, 16)), (1, (255, 150, 40))])
    for x in range(0, W, 22):
        h = rnd.randrange(14, 40)
        pygame.draw.polygon(surf, (22, 6, 12), [(x, 0), (x + 22, 0), (x + 11, h)])
    for x in range(0, W, 30):
        h = rnd.randrange(10, 34)
        pygame.draw.polygon(surf, (36, 8, 14), [(x, H), (x + 30, H), (x + 15, H - h)])
    for _ in range(60):
        surf.set_at((rnd.randrange(W), rnd.randrange(60, 230)), rnd.choice([(255, 150, 40), (255, 210, 80), (200, 60, 20)]))


def bg_ice(surf, rnd):
    gradient(surf, [(0, (4, 10, 44)), (1, (52, 108, 172))])
    for x in range(-H, W, 40):
        pygame.draw.line(surf, (14, 40, 96), (x, 0), (x + H // 2, H), 2)
    for x in range(0, W, 18):
        h = rnd.randrange(12, 46)
        pygame.draw.polygon(surf, (170, 222, 250), [(x, 0), (x + 18, 0), (x + 9, h)])
        pygame.draw.polygon(surf, (110, 170, 220), [(x + 9, 0), (x + 18, 0), (x + 9, h)])
    for _ in range(80):
        surf.set_at((rnd.randrange(W), rnd.randrange(H)), (235, 248, 255))


def bg_space(surf, rnd):
    gradient(surf, [(0, (2, 2, 12)), (1, (28, 10, 58))])
    for _ in range(140):
        c = rnd.choice([(255, 255, 255), (170, 190, 255), (255, 220, 170), (110, 110, 160)])
        surf.set_at((rnd.randrange(W), rnd.randrange(H)), c)
    pygame.draw.circle(surf, (60, 110, 200), (168, 84), 32)
    pygame.draw.circle(surf, (28, 50, 120), (178, 94), 28)
    pygame.draw.circle(surf, (70, 124, 214), (168, 84), 32, 1)
    pygame.draw.ellipse(surf, (196, 176, 226), (122, 72, 92, 24), 2)
    pygame.draw.circle(surf, (200, 200, 214), (40, 60), 6)
    pygame.draw.circle(surf, (120, 120, 140), (42, 62), 4)


def bg_jungle(surf, rnd):
    gradient(surf, [(0, (6, 30, 28)), (1, (34, 122, 64))])
    for _ in range(26):
        cx, cy = rnd.randrange(W), rnd.randrange(H)
        w, h = rnd.randrange(24, 60), rnd.randrange(10, 20)
        pygame.draw.ellipse(surf, rnd.choice([(14, 70, 40), (10, 56, 34), (22, 92, 50)]), (cx - w // 2, cy - h // 2, w, h))
    for x in range(8, W, 26):
        top = rnd.randrange(0, 40)
        pygame.draw.line(surf, (8, 44, 26), (x, top), (x + rnd.randrange(-6, 6), top + rnd.randrange(90, 200)), 2)
    for _ in range(18):
        surf.fill((250, 240, 120), (rnd.randrange(W), rnd.randrange(40, 230), 1, 1))


def bg_haunt(surf, rnd):
    gradient(surf, [(0, (8, 6, 22)), (1, (40, 64, 60))])
    pygame.draw.circle(surf, (196, 255, 214), (62, 54), 18)
    pygame.draw.circle(surf, (150, 220, 176), (56, 50), 5)
    for y, w in ((40, 120), (58, 90), (76, 140)):
        pygame.draw.rect(surf, (30, 30, 62), (rnd.randrange(0, 100), y, w, 5))
    for x in range(6, W, 30):
        h = rnd.randrange(16, 34)
        pygame.draw.rect(surf, (12, 14, 28), (x, H - h, 14, h))
        pygame.draw.circle(surf, (12, 14, 28), (x + 7, H - h), 7)
    for x in (24, 186):
        pygame.draw.line(surf, (10, 10, 22), (x, H), (x, 120), 3)
        pygame.draw.line(surf, (10, 10, 22), (x, 150), (x + 22, 118), 2)
        pygame.draw.line(surf, (10, 10, 22), (x, 160), (x - 20, 132), 2)


def bg_vault(surf, rnd):
    gradient(surf, [(0, (10, 12, 40)), (1, (78, 50, 24))])
    for x in range(-H, W, 32):
        pygame.draw.line(surf, (60, 48, 40), (x, 0), (x + H, H))
        pygame.draw.line(surf, (60, 48, 40), (x + H, 0), (x, H))
    for x in (0, 214):
        pygame.draw.rect(surf, (66, 46, 26), (x, 0, 10, H))
        pygame.draw.rect(surf, (140, 104, 50), (x + (8 if x == 0 else 0), 0, 2, H))
    for _ in range(30):
        surf.set_at((rnd.randrange(W), rnd.randrange(H)), (230, 190, 90))


def bg_storm(surf, rnd):
    gradient(surf, [(0, (6, 0, 16)), (1, (92, 10, 52))])
    for x in range(-H, W, 36):
        pygame.draw.line(surf, (40, 8, 52), (x, 0), (x + H, H))
    for bx in (50, 170):
        x, y = bx, 0
        pts = [(x, y)]
        while y < H - 40:
            x += rnd.randrange(-12, 13)
            y += rnd.randrange(14, 28)
            pts.append((x, y))
        pygame.draw.lines(surf, (130, 80, 190), False, pts, 3)
        pygame.draw.lines(surf, (230, 200, 255), False, pts, 1)
    skyline(surf, rnd, (18, 4, 28), 14, 50)


def bg_neon(surf, rnd):
    gradient(surf, [(0, (6, 0, 20)), (0.6, (44, 0, 76)), (1, (130, 0, 120))])
    cx, cy = 112, 170
    pygame.draw.circle(surf, (255, 90, 170), (cx, cy), 46)
    for k in range(7):
        pygame.draw.rect(surf, (70, 0, 92), (cx - 48, cy + 2 + k * 6, 96, 1 + k // 2))
    surf.fill((20, 0, 40), (0, 196, W, H - 196))
    for i in range(14):
        y = 196 + int((i / 13.0) ** 2 * 60)
        pygame.draw.line(surf, (200, 40, 220), (0, y), (W, y))
    for x in range(-200, W + 200, 28):
        pygame.draw.line(surf, (200, 40, 220), (int(cx + (x - cx) * 0.15), 196), (x, H))
    for _ in range(40):
        x, y = rnd.randrange(W), rnd.randrange(30, 190)
        pygame.draw.line(surf, rnd.choice([(80, 240, 255), (255, 120, 220)]), (x, y), (x + rnd.randrange(8, 28), y))


def bg_candy(surf, rnd):
    gradient(surf, [(0, (255, 196, 226)), (0.6, (200, 190, 255)), (1, (140, 210, 255))])
    for _ in range(9):
        cx, cy = rnd.randrange(W), rnd.randrange(20, 150)
        for dx in (-12, 0, 12):
            pygame.draw.ellipse(surf, (255, 250, 255), (cx + dx - 12, cy - 6 + abs(dx) // 6, 26, 14))
    for x in (30, 90, 150, 200):
        y = rnd.randrange(120, 190)
        c1 = rnd.choice([(255, 90, 150), (90, 200, 255), (255, 210, 70)])
        pygame.draw.line(surf, (255, 255, 255), (x, y), (x, H), 2)
        pygame.draw.circle(surf, c1, (x, y), 12)
        pygame.draw.circle(surf, (255, 255, 255), (x, y), 12, 1)
        pygame.draw.circle(surf, (255, 255, 255), (x, y), 7, 1)
        pygame.draw.circle(surf, c1, (x, y), 3)
    for x in range(0, W, 28):
        pygame.draw.circle(surf, (255, 150, 190), (x + 14, H + 8), 28)


def bg_reef(surf, rnd):
    gradient(surf, [(0, (8, 78, 130)), (1, (4, 18, 56))])
    for x in range(-40, W, 50):
        pygame.draw.polygon(surf, (14, 96, 150), [(x, 0), (x + 24, 0), (x + 80, H), (x + 30, H)])
    for _ in range(40):
        pygame.draw.circle(surf, (120, 200, 240), (rnd.randrange(W), rnd.randrange(H)), rnd.randrange(1, 4), 1)
    for x in range(0, W, 20):
        h = rnd.randrange(14, 50)
        pygame.draw.ellipse(surf, (6, 36, 66), (x, H - h, 14, h * 2))
    for _ in range(6):
        x, y = rnd.randrange(20, W - 20), rnd.randrange(40, 200)
        pygame.draw.ellipse(surf, (240, 160, 60), (x, y, 10, 5))
        pygame.draw.polygon(surf, (240, 160, 60), [(x, y + 2), (x - 4, y - 1), (x - 4, y + 5)])


def bg_castle(surf, rnd):
    surf.fill((26, 24, 38))
    for y in range(0, H, 12):
        off = 12 if (y // 12) % 2 else 0
        for x in range(-24, W, 24):
            pygame.draw.rect(surf, (34, 32, 50), (x + off + 1, y + 1, 22, 10))
            pygame.draw.rect(surf, (44, 42, 64), (x + off + 1, y + 1, 22, 1))
    for x in (30, 100, 170):
        pygame.draw.rect(surf, (8, 8, 28), (x, 120, 24, 50))
        pygame.draw.circle(surf, (8, 8, 28), (x + 12, 120), 12)
        for _ in range(4):
            surf.set_at((x + rnd.randrange(2, 22), rnd.randrange(112, 168)), (200, 200, 255))
    for x in (8, 208):
        pygame.draw.rect(surf, (90, 60, 40), (x, 196, 4, 20))
        pygame.draw.circle(surf, (255, 150, 40), (x + 2, 192), 6)
        pygame.draw.circle(surf, (255, 225, 100), (x + 2, 193), 3)


def bg_volcano(surf, rnd):
    gradient(surf, [(0, (8, 2, 10)), (0.55, (46, 10, 14)), (1, (120, 34, 12))])
    for x in range(0, W, 34):
        h = rnd.randrange(30, 96)
        pygame.draw.polygon(surf, (30, 10, 16), [(x, H), (x + 34, H), (x + 17, H - h)])
    for x in range(-10, W, 26):
        h = rnd.randrange(14, 48)
        pygame.draw.polygon(surf, (20, 8, 16), [(x, 0), (x + 26, 0), (x + 13, h)])
    for _ in range(10):
        x, y = rnd.randrange(10, W - 10), rnd.randrange(40, 220)
        for _ in range(6):
            nx, ny = x + rnd.randrange(-6, 7), y + rnd.randrange(4, 12)
            pygame.draw.line(surf, (255, 120, 30), (x, y), (nx, ny))
            x, y = nx, ny
    for _ in range(50):
        surf.set_at((rnd.randrange(W), rnd.randrange(30, 240)), rnd.choice([(255, 150, 40), (255, 210, 80)]))
    for x in (0, 216):
        pygame.draw.rect(surf, (24, 10, 20), (x, 0, 8, H))
        pygame.draw.rect(surf, (200, 70, 20), (x + (7 if x == 0 else 0), 0, 1, H))


def bg_office(surf, rnd):
    gradient(surf, [(0, (18, 20, 56)), (0.6, (70, 60, 130)), (1, (230, 120, 130))])
    pygame.draw.circle(surf, (255, 226, 170), (60, 190), 18)
    skyline(surf, rnd, (40, 36, 92), 60, 150, 0.4, (255, 230, 140))
    skyline(surf, rnd, (24, 22, 66), 30, 100, 0.4, (150, 200, 255))
    for x in range(0, W, 32):
        pygame.draw.line(surf, (16, 18, 48), (x, 0), (x, H))
    for y in range(20, H, 32):
        pygame.draw.line(surf, (16, 18, 48), (0, y), (W, y))
    for x in (0, 216):
        pygame.draw.rect(surf, (20, 24, 64), (x, 0, 8, H))
        pygame.draw.rect(surf, (90, 120, 200), (x + (7 if x == 0 else 0), 0, 1, H))


def bg_toy(surf, rnd):
    surf.fill((176, 206, 250))
    for x in range(0, W, 16):
        pygame.draw.rect(surf, (160, 192, 244), (x, 0, 8, H))
    for y in range(10, H, 26):
        for x in range(8 + (y // 26 % 2) * 16, W, 32):
            surf.fill((255, 255, 255), (x, y, 2, 2))
            surf.fill((255, 255, 255), (x - 1, y + 1, 4, 0 + 1))
    pygame.draw.rect(surf, (250, 250, 255), (148, 30, 58, 66))              # window
    pygame.draw.rect(surf, (22, 24, 72), (152, 34, 22, 28))
    pygame.draw.rect(surf, (22, 24, 72), (180, 34, 22, 28))
    pygame.draw.rect(surf, (22, 24, 72), (152, 66, 22, 26))
    pygame.draw.rect(surf, (22, 24, 72), (180, 66, 22, 26))
    pygame.draw.circle(surf, (255, 240, 170), (164, 46), 6)
    pygame.draw.circle(surf, (22, 24, 72), (167, 44), 5)
    for _ in range(14):
        surf.set_at((rnd.choice((rnd.randrange(153, 173), rnd.randrange(181, 201))), rnd.randrange(35, 90)), (255, 255, 255))
    cols = [(230, 60, 60), (250, 200, 40), (60, 180, 90), (60, 120, 230), (180, 90, 220), (250, 140, 40)]
    for i, x in enumerate((10, 40, 70, 118, 126, 198, 210)):                 # giant crayons
        h = rnd.randrange(60, 150)
        c = cols[i % len(cols)]
        dk = (max(0, c[0] - 70), max(0, c[1] - 70), max(0, c[2] - 70))
        pygame.draw.rect(surf, c, (x, H - h, 10, h))
        pygame.draw.rect(surf, dk, (x + 8, H - h, 2, h))
        pygame.draw.polygon(surf, (236, 214, 170), [(x, H - h), (x + 10, H - h), (x + 5, H - h - 9)])
        pygame.draw.polygon(surf, c, [(x + 3, H - h - 4), (x + 7, H - h - 4), (x + 5, H - h - 9)])
        pygame.draw.rect(surf, (255, 255, 255), (x + 1, H - h + 6, 3, 8))
    for x, y, c in ((92, 40, (250, 200, 40)), (60, 22 + 40, (230, 60, 60)), (16, 70, (60, 180, 90))):   # alphabet blocks
        pygame.draw.rect(surf, c, (x, y, 22, 22))
        pygame.draw.rect(surf, (255, 255, 255), (x + 3, y + 3, 16, 16), 1)
        pygame.draw.circle(surf, (255, 255, 255), (x + 11, y + 11), 4)
    pygame.draw.rect(surf, (190, 130, 70), (0, 247, W, 9))                  # floor
    for x in range(0, W, 28):
        pygame.draw.line(surf, (150, 92, 44), (x, 247), (x, 255))
    pygame.draw.rect(surf, (244, 214, 110), (0, 249, W, 6))                 # ruler
    for x in range(0, W, 4):
        pygame.draw.line(surf, (110, 76, 30), (x, 249), (x, 251 if x % 16 else 253))


def bg_flood(surf, rnd):
    gradient(surf, [(0, (6, 36, 52)), (1, (2, 12, 28))])
    for y in range(0, H, 10):
        off = 10 if (y // 10) % 2 else 0
        for x in range(-20, W, 20):
            pygame.draw.rect(surf, (8, 52, 68), (x + off + 1, y + 1, 18, 8))
    for x in (30, 90, 150, 200):
        pygame.draw.rect(surf, (12, 80, 90), (x, 0, 8, H))
        pygame.draw.rect(surf, (40, 150, 150), (x, 0, 2, H))
        for y in range(20, H, 52):
            pygame.draw.rect(surf, (12, 80, 90), (x - 2, y, 12, 5))
    for _ in range(26):
        x, y = rnd.randrange(W), rnd.randrange(30, 230)
        pygame.draw.line(surf, (30, 100, 120), (x, y), (x, y + rnd.randrange(6, 20)))
    for _ in range(20):
        pygame.draw.circle(surf, (110, 220, 230), (rnd.randrange(W), rnd.randrange(30, 240)), rnd.randrange(1, 3), 1)


def bg_mine(surf, rnd):
    surf.fill((34, 22, 18))
    for _ in range(500):
        surf.set_at((rnd.randrange(W), rnd.randrange(H)), rnd.choice([(48, 32, 24), (24, 16, 12), (60, 42, 30)]))
    for y in range(40, H, 64):
        pygame.draw.rect(surf, (96, 62, 34), (0, y, W, 5))
        pygame.draw.rect(surf, (60, 38, 20), (0, y + 5, W, 2))
    for x in (2, 214):
        pygame.draw.rect(surf, (96, 62, 34), (x, 0, 8, H))
        pygame.draw.rect(surf, (140, 96, 54), (x, 0, 2, H))
    for _ in range(26):
        x, y = rnd.randrange(14, W - 14), rnd.randrange(30, 240)
        c = rnd.choice([(90, 230, 255), (255, 214, 80), (255, 120, 200)])
        pygame.draw.polygon(surf, c, [(x, y - 3), (x + 2, y), (x, y + 3), (x - 2, y)])
    for x, y in ((110, 70), (60, 170)):
        pygame.draw.circle(surf, (90, 56, 24), (x, y), 9)
        pygame.draw.circle(surf, (255, 190, 80), (x, y), 5)
        pygame.draw.circle(surf, (255, 240, 170), (x, y), 2)


def bg_kitchen(surf, rnd):
    surf.fill((200, 224, 226))
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            if ((x + y) // 16) % 2:
                pygame.draw.rect(surf, (186, 212, 216), (x, y, 16, 16))
    for x in range(0, W, 16):
        pygame.draw.line(surf, (150, 184, 190), (x, 0), (x, H))
    pygame.draw.rect(surf, (140, 96, 60), (0, 26, W, 4))
    for x in (24, 70, 120, 170, 204):
        pygame.draw.line(surf, (90, 90, 100), (x, 30), (x, 40))
        pygame.draw.circle(surf, rnd.choice([(150, 154, 170), (210, 90, 70), (230, 190, 70)]), (x, 48), 9)
        pygame.draw.circle(surf, (60, 60, 76), (x, 48), 6, 1)
    pygame.draw.rect(surf, (250, 250, 255), (96, 120, 36, 40))
    pygame.draw.rect(surf, (120, 200, 255), (100, 124, 28, 32))
    pygame.draw.line(surf, (250, 250, 255), (114, 124), (114, 156))
    pygame.draw.line(surf, (250, 250, 255), (100, 140), (128, 140))
    for x in (12, 190):
        pygame.draw.rect(surf, (210, 70, 70), (x, 160, 20, 30))
        pygame.draw.rect(surf, (255, 255, 255), (x, 160, 20, 5))


def bg_library(surf, rnd):
    surf.fill((52, 30, 22))
    for y in range(18, H - 8, 32):
        x = 0
        while x < W:
            bw, bh = rnd.randrange(3, 7), rnd.randrange(14, 26)
            c = rnd.choice([(180, 50, 56), (50, 110, 170), (60, 140, 80), (210, 170, 60), (130, 70, 160), (220, 220, 200)])
            pygame.draw.rect(surf, c, (x, y + 28 - bh, bw, bh))
            pygame.draw.line(surf, (24, 12, 10), (x + bw - 1, y + 28 - bh), (x + bw - 1, y + 27))
            x += bw
        pygame.draw.rect(surf, (98, 60, 34), (0, y + 28, W, 4))
    for x in (0, 216):
        pygame.draw.rect(surf, (74, 44, 26), (x, 0, 8, H))


def bg_ship(surf, rnd):
    gradient(surf, [(0, (14, 20, 60)), (0.55, (120, 70, 120)), (0.75, (250, 160, 110)), (1, (30, 60, 120))])
    pygame.draw.circle(surf, (255, 236, 190), (170, 120), 20)
    pygame.draw.rect(surf, (60, 36, 24), (108, 14, 6, 200))
    pygame.draw.polygon(surf, (230, 216, 190), [(114, 24), (114, 100), (176, 100), (160, 36)])
    pygame.draw.polygon(surf, (200, 184, 156), [(108, 30), (108, 100), (60, 100), (72, 40)])
    for x in (60, 176):
        pygame.draw.line(surf, (40, 26, 20), (111, 16), (x, 110))
    pygame.draw.rect(surf, (30, 60, 120), (0, 196, W, 60))
    for y in range(200, H, 8):
        for x in range(-8 + (y // 8 % 2) * 8, W, 16):
            pygame.draw.arc(surf, (110, 160, 220), (x, y, 12, 6), 0.3, 2.8)
    for _ in range(40):
        surf.set_at((rnd.randrange(W), rnd.randrange(0, 120)), (255, 255, 255))


def bg_clockwork(surf, rnd):
    gradient(surf, [(0,(15,16,41)), (.6,(62,35,50)), (1,(24,19,37))])
    for x,y,r in [(22,69,20),(193,116,33),(52,213,38),(151,217,17)]:
        for j in range(12):
            a = j*math.pi/6
            pygame.draw.circle(surf,(102,62,47),(round(x+r*math.cos(a)),round(y+r*math.sin(a))),5)
        pygame.draw.circle(surf,(102,62,47),(x,y),r,5)
        for j in range(6):
            a = j*math.pi/3
            pygame.draw.line(surf,(102,62,47),(x,y),(x+r*math.cos(a),y+r*math.sin(a)),4)
    for r,col in [(47,(38,19,29)),(45,(165,102,48)),(42,(42,32,55)),(36,(73,44,53))]:
        pygame.draw.circle(surf,col,(112,128),r)
    for n in range(60):
        a = n*math.pi/30
        k = 3 if n%5==0 else 1
        pygame.draw.circle(surf,(209,148,72),(round(112+39*math.cos(a)),round(128+39*math.sin(a))),k)


def bg_bigtop(surf, rnd):
    surf.fill((36,14,53))
    for i in range(12):
        x = i*24-32
        pygame.draw.polygon(surf,(109,28,64) if i%2 else (52,24,65),
                            [(112,18),(x,117),(x+24,117)])
        pygame.draw.circle(surf,(125,36,70),(x+12,116),12)
    for y in (49,113,184):
        for x in range(0,W,6):
            yy = y+round(11*math.sin(math.pi*x/112))
            surf.fill((255,195,89) if x%12 else (255,103,128),(x,yy,2,2))
    for i in range(200):
        x,y = rnd.randrange(W),rnd.randrange(195,H)
        pygame.draw.circle(surf,rnd.choice([(54,34,86),(96,41,87),(19,15,43)]),(x,y),3)


def bg_mirrors(surf, rnd):
    gradient(surf,[(0,(12,8,38)),(.48,(29,32,87)),(1,(13,6,32))])
    for i in range(8):
        x,y = i*13,30+i*10
        col = (24,78,109) if i%2 else (83,38,121)
        pygame.draw.rect(surf,col,(x,y,W-2*x,226-20*i),2)
        for u in (x,W-x-1):
            pygame.draw.line(surf,col,(u,y),(112,142))
            pygame.draw.line(surf,col,(u,H-i*10),(112,142))
    pygame.draw.circle(surf,(13,11,49),(112,142),23)
    for r in range(6,24,5):
        pygame.draw.arc(surf,(80,86,167),(112-r,142-r,2*r,2*r),r,r+4,2)


def bg_hive(surf, rnd):
    gradient(surf,[(0,(34,14,41)),(.5,(82,35,25)),(1,(43,16,30))])
    for i in range(13):
        for j in range(10):
            x,y = 19*i,27*j+13*(i%2)
            corners = [(x+14*math.cos(n*math.pi/3),y+14*math.sin(n*math.pi/3)) for n in range(6)]
            pygame.draw.polygon(surf,rnd.choice([(94,42,27),(58,24,34),(115,54,28)]),corners)
            pygame.draw.polygon(surf,(49,19,26),corners,2)
            if rnd.random()<.3:
                pygame.draw.line(surf,(172,88,32),(x-6,y-10),(x+5,y-10),2)


def bg_radio(surf, rnd):
    gradient(surf,[(0,(9,16,49)),(.65,(64,38,111)),(1,(236,93,71))])
    for _ in range(74):
        surf.set_at((rnd.randrange(W),rnd.randrange(150)),(140,136,190))
    for x,y in [(24,127),(193,103),(112,48)]:
        for j in range(y,H,14):
            w = 2+(j-y)//7
            for d in (-1,1):
                pygame.draw.line(surf,(27,21,60),(x+d*w,j),(x+d*(w+2),j+14),2)
                pygame.draw.line(surf,(27,21,60),(x+d*w,j),(x-d*(w+2),j+14))
        pygame.draw.circle(surf,(251,82,106),(x,y),3)
        for r in (9,16,23):
            for a in (-.7,math.pi-.7):
                pygame.draw.arc(surf,(111,102,186),(x-r,y-r,2*r,2*r),a,a+1.4,1)
    skyline(surf,rnd,(17,14,39),15,50,.34)


THEMES = {
    "clock": dict(bg=bg_clockwork, top=(255,219,125), body=(167,88,44), dark=(87,44,33), bot=(50,21,25), pat="studs"),
    "tent": dict(bg=bg_bigtop, top=(255,231,183), body=(236,63,89), dark=(148,28,67), bot=(64,11,48), pat="stripe"),
    "mirror": dict(bg=bg_mirrors, top=(163,248,255), body=(59,120,207), dark=(38,58,146), bot=(17,14,70), pat="rivet"),
    "hive": dict(bg=bg_hive, top=(255,215,101), body=(175,93,34), dark=(126,58,24), bot=(60,22,21), pat="stone"),
    "radio": dict(bg=bg_radio, top=(156,255,196), body=(33,157,135), dark=(22,65,91), bot=(10,27,61), pat="girder"),
    "night":   dict(bg=bg_night,   top=(255, 140, 120), body=(205, 55, 75), dark=(120, 22, 44), bot=(80, 14, 36), pat="girder"),
    "brick":   dict(bg=bg_brick,   top=(215, 225, 235), body=(130, 142, 156), dark=(70, 78, 96), bot=(44, 48, 66), pat="rivet"),
    "lattice": dict(bg=bg_lattice, top=(170, 220, 255), body=(70, 110, 220), dark=(36, 54, 140), bot=(24, 30, 90), pat="studs"),
    "sunset":  dict(bg=bg_sunset,  top=(255, 214, 140), body=(196, 96, 52), dark=(110, 46, 34), bot=(70, 28, 28), pat="girder"),
    "desert":  dict(bg=bg_desert,  top=(250, 232, 170), body=(200, 160, 100), dark=(124, 90, 60), bot=(86, 56, 44), pat="stone"),
    "lava":    dict(bg=bg_lava,    top=(255, 170, 70), body=(92, 78, 92), dark=(44, 36, 52), bot=(26, 20, 32), pat="rivet"),
    "ice":     dict(bg=bg_ice,     top=(240, 252, 255), body=(140, 200, 242), dark=(80, 130, 204), bot=(50, 84, 152), pat="studs"),
    "space":   dict(bg=bg_space,   top=(160, 255, 232), body=(40, 150, 154), dark=(20, 80, 104), bot=(10, 40, 64), pat="studs"),
    "jungle":  dict(bg=bg_jungle,  top=(176, 230, 110), body=(128, 84, 44), dark=(72, 46, 26), bot=(42, 26, 18), pat="stone"),
    "haunt":   dict(bg=bg_haunt,   top=(176, 255, 200), body=(64, 104, 96), dark=(30, 52, 62), bot=(18, 28, 40), pat="stone"),
    "vault":   dict(bg=bg_vault,   top=(255, 238, 150), body=(204, 152, 56), dark=(124, 82, 22), bot=(74, 46, 16), pat="girder"),
    "neon":    dict(bg=bg_neon,    top=(130, 255, 255), body=(40, 50, 150), dark=(14, 18, 90), bot=(8, 10, 50), pat="rivet"),
    "candy":   dict(bg=bg_candy,   top=(255, 255, 255), body=(255, 120, 176), dark=(200, 64, 120), bot=(130, 30, 84), pat="stripe"),
    "reef":    dict(bg=bg_reef,    top=(255, 210, 200), body=(236, 106, 126), dark=(150, 52, 86), bot=(90, 30, 62), pat="stone"),
    "castle":  dict(bg=bg_castle,  top=(220, 220, 235), body=(124, 124, 156), dark=(66, 66, 94), bot=(36, 36, 60), pat="stone"),
    "volcano": dict(bg=bg_volcano, top=(255, 160, 60), body=(84, 62, 74), dark=(38, 28, 44), bot=(22, 14, 26), pat="stone"),
    "office":  dict(bg=bg_office,  top=(190, 230, 255), body=(92, 112, 156), dark=(46, 56, 100), bot=(26, 32, 66), pat="rivet"),
    "toy":     dict(bg=bg_toy,     top=(255, 232, 110), body=(236, 62, 62), dark=(160, 24, 44), bot=(100, 14, 32), pat="studs"),
    "flood":   dict(bg=bg_flood,   top=(150, 240, 230), body=(40, 126, 138), dark=(20, 72, 90), bot=(10, 40, 58), pat="rivet"),
    "mine":    dict(bg=bg_mine,    top=(236, 196, 120), body=(124, 82, 50), dark=(72, 44, 26), bot=(40, 24, 16), pat="girder"),
    "kitchen": dict(bg=bg_kitchen, top=(255, 255, 255), body=(214, 120, 90), dark=(150, 70, 56), bot=(96, 44, 40), pat="rivet"),
    "library": dict(bg=bg_library, top=(255, 214, 140), body=(150, 92, 52), dark=(92, 52, 30), bot=(54, 28, 16), pat="stone"),
    "ship":    dict(bg=bg_ship,    top=(236, 196, 124), body=(150, 100, 60), dark=(90, 56, 30), bot=(54, 32, 18), pat="girder"),
    "storm":   dict(bg=bg_storm,   top=(255, 170, 255), body=(176, 64, 176), dark=(92, 22, 104), bot=(56, 12, 70), pat="studs"),
}


# --- level layouts -------------------------------------------------------------
# rows: list of rows, each a list of segments (x1, y1, x2, y2, conveyor_speed[, flags]).
# The last row is the little ledge that holds the Power Core.  Rows must be 22px+ apart.
def mirror(d, **over):
    nd = dict(d)
    rows = []
    for row in d["rows"]:
        nr = []
        for t in row:
            x1, y1, x2, y2, cv = t[:5]
            nr.append((W - x2, y2, W - x1, y1, -cv, t[5] if len(t) > 5 else ""))
        rows.append(nr)
    nd["rows"] = rows
    nd["ladders"] = [(W - x, a, b) for (x, a, b) in d["ladders"]]
    nd["hammers"] = [(r, W - x) for (r, x) in d["hammers"]]
    nd["sparks"] = [(r, W - x) for (r, x) in d["sparks"]]
    nd["boss"] = (d["boss"][0], W - d["boss"][1])
    nd["core"] = (d["core"][0], W - d["core"][1])
    nd["spawn"] = W - d.get("spawn", 24)
    nd["bdir"] = -d.get("bdir", 1)
    nd.update(over)
    return nd


_GIRDERS = dict(
    name="GIRDERS", theme="night", music="s0", attacks=["roll"], spark_base=1,
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 200, 216, 0)],
        [(24, 178, 224, 170, 0)],
        [(0, 140, 200, 148, 0)],
        [(24, 116, 224, 108, 0)],
        [(0, 78, 190, 84, 0)],
        [(84, 48, 140, 48, 0)],
    ],
    ladders=[(176, 1, 0), (84, 1, 0), (40, 2, 1), (140, 2, 1), (190, 3, 2), (96, 3, 2),
             (40, 4, 3), (150, 4, 3), (170, 5, 4), (60, 5, 4), (112, 6, 5)],
    hammers=[(2, 205), (4, 100), (3, 40)], sparks=[(1, 150), (3, 60), (2, 120), (4, 200), (1, 40)],
    boss=(5, 26), core=(6, 112))

_FACTORY = dict(
    name="FACTORY", theme="brick", music="s1", attacks=["roll"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 206, 100, 206, -26), (124, 206, 224, 206, -26)],
        [(0, 172, 60, 172, 26), (84, 172, 224, 172, 26)],
        [(0, 138, 150, 138, -26), (174, 138, 224, 138, -26)],
        [(0, 104, 100, 104, 26), (124, 104, 224, 104, 26)],
        [(0, 76, 210, 76, 0)],
        [(150, 48, 200, 48, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (40, 2, 1), (150, 2, 1), (100, 3, 2), (200, 3, 2),
             (30, 4, 3), (140, 4, 3), (80, 5, 4), (190, 5, 4), (176, 6, 5)],
    hammers=[(2, 20), (3, 190), (1, 60)], sparks=[(1, 150), (3, 60), (2, 200), (4, 40), (1, 40)],
    boss=(5, 26), core=(6, 175))

_TOWER = dict(
    name="TOWER", theme="lattice", music="s2", attacks=["bounce"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 76, 208, 0), (100, 208, 224, 208, 0)],
        [(0, 176, 130, 176, 0), (154, 176, 224, 176, 0)],
        [(0, 144, 50, 144, 0), (74, 144, 224, 144, 0)],
        [(0, 112, 100, 112, 0), (124, 112, 224, 112, 0)],
        [(0, 80, 200, 80, 0)],
        [(90, 52, 140, 52, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (110, 2, 1), (200, 2, 1), (40, 3, 2), (170, 3, 2),
             (90, 4, 3), (200, 4, 3), (70, 5, 4), (160, 5, 4), (116, 6, 5)],
    hammers=[(2, 60), (4, 180), (3, 120)], sparks=[(1, 150), (3, 150), (2, 200), (4, 40), (1, 20)],
    boss=(5, 26), core=(6, 115))

_ROOFTOPS = dict(
    name="ROOFTOPS", theme="sunset", music="s4", attacks=["roll", "roll", "bounce"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 196, 200, 212, 0)],
        [(24, 164, 224, 148, 0)],
        [(0, 112, 200, 126, 0)],
        [(0, 76, 190, 86, 0)],
        [(84, 50, 140, 50, 0)],
    ],
    ladders=[(170, 1, 0), (60, 1, 0), (50, 2, 1), (150, 2, 1), (40, 3, 2), (160, 3, 2),
             (60, 4, 3), (150, 4, 3), (112, 5, 4)],
    hammers=[(2, 200), (3, 30), (1, 40)], sparks=[(1, 150), (2, 120), (3, 60), (2, 200), (1, 40)],
    boss=(4, 26), core=(5, 112))

_RUINS = dict(
    name="RUINS", theme="desert", music="s3", attacks=["roll"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 60, 208, 0), (60, 208, 140, 208, 0, "c"), (140, 208, 200, 208, 0)],
        [(24, 176, 100, 176, 0), (100, 176, 170, 176, 0, "c"), (170, 176, 224, 176, 0)],
        [(0, 142, 56, 142, 0), (56, 142, 128, 142, 0, "c"), (128, 142, 200, 142, 0)],
        [(24, 110, 110, 110, 0), (110, 110, 180, 110, 0, "c"), (180, 110, 224, 110, 0)],
        [(0, 78, 150, 78, 0), (150, 78, 206, 78, 0, "c")],
        [(90, 50, 140, 50, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (30, 2, 1), (190, 2, 1), (30, 3, 2), (190, 3, 2),
             (40, 4, 3), (195, 4, 3), (40, 5, 4), (105, 5, 4), (115, 6, 5)],
    hammers=[(2, 60), (4, 200), (3, 20)], sparks=[(1, 30), (3, 150), (2, 200), (4, 60), (1, 170)],
    boss=(5, 26), core=(6, 115))

_FOUNDRY = dict(
    name="FOUNDRY", theme="lava", music="s5", attacks=["roll", "bomb"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 206, 224, 206, 34)],
        [(0, 172, 92, 172, -34), (116, 172, 224, 172, -34)],
        [(0, 138, 150, 138, 34), (172, 138, 224, 138, 34)],
        [(0, 104, 72, 104, -34), (96, 104, 224, 104, -34)],
        [(0, 76, 210, 76, 0)],
        [(60, 48, 110, 48, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (40, 2, 1), (180, 2, 1), (60, 3, 2), (200, 3, 2),
             (40, 4, 3), (190, 4, 3), (50, 5, 4), (180, 5, 4), (85, 6, 5)],
    hammers=[(2, 20), (3, 190), (1, 60)], sparks=[(1, 150), (3, 60), (2, 200), (4, 40), (1, 40)],
    boss=(5, 26), core=(6, 85))

_SKY = dict(
    name="SKY BRIDGE", theme="space", music="s2", attacks=["bounce", "bomb"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 64, 208, 0), (160, 208, 224, 208, 0), (84, 208, 120, 208, 0, "m28/4.0")],
        [(0, 174, 100, 174, 0), (164, 174, 224, 174, 0), (108, 174, 144, 174, 0, "m24/3.6")],
        [(0, 140, 60, 140, 0), (130, 140, 224, 140, 0), (70, 140, 104, 140, 0, "m36/4.4")],
        [(0, 108, 110, 108, 0), (150, 108, 224, 108, 0), (112, 108, 146, 108, 0, "m20/3.2")],
        [(0, 78, 210, 78, 0)],
        [(140, 50, 190, 50, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (30, 2, 1), (195, 2, 1), (40, 3, 2), (190, 3, 2),
             (40, 4, 3), (190, 4, 3), (60, 5, 4), (190, 5, 4), (165, 6, 5)],
    hammers=[(2, 30), (3, 200), (4, 40)], sparks=[(1, 30), (3, 30), (2, 200), (4, 200), (1, 200)],
    boss=(5, 26), core=(6, 165))

_SPIRAL = dict(
    name="SPIRAL", theme="vault", music="s1", attacks=["roll", "bomb"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 170, 208, 0)],
        [(54, 176, 224, 176, 0)],
        [(0, 144, 170, 144, 0)],
        [(54, 112, 224, 112, 0)],
        [(0, 80, 170, 80, 0)],
        [(76, 52, 126, 52, 0)],
    ],
    ladders=[(30, 1, 0), (160, 1, 0), (70, 2, 1), (160, 2, 1), (100, 3, 2), (150, 3, 2),
             (70, 4, 3), (160, 4, 3), (90, 5, 4), (150, 5, 4), (100, 6, 5)],
    hammers=[(2, 200), (4, 200), (3, 30)], sparks=[(1, 100), (3, 120), (2, 200), (4, 100), (1, 40)],
    boss=(5, 26), core=(6, 100))

_GAUNTLET = dict(
    name="GAUNTLET", theme="storm", music="s5", attacks=["roll", "bounce", "bomb"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 206, 70, 206, 20), (70, 206, 150, 206, 0, "c"), (150, 206, 224, 206, 20)],
        [(0, 172, 100, 172, -30), (124, 172, 224, 172, -30)],
        [(0, 138, 56, 138, 0), (150, 138, 224, 138, 0), (78, 138, 112, 138, 0, "m38/4.4")],
        [(0, 104, 80, 104, 0), (104, 104, 150, 104, 0, "c"), (150, 104, 224, 104, 0)],
        [(0, 76, 210, 76, 0)],
        [(150, 48, 200, 48, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (40, 2, 1), (180, 2, 1), (30, 3, 2), (190, 3, 2),
             (40, 4, 3), (190, 4, 3), (60, 5, 4), (190, 5, 4), (176, 6, 5)],
    hammers=[(2, 20), (3, 170), (1, 200)], sparks=[(1, 30), (3, 200), (2, 150), (4, 40), (1, 200)],
    boss=(5, 26), core=(6, 176), spark_base=3)

_FASTLANE = dict(
    name="FAST LANE", theme="neon", music="s5", attacks=["roll", "roll", "bounce"], gear_speed=1.3,
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 206, 224, 206, 42)],
        [(0, 172, 90, 172, -42), (114, 172, 224, 172, -42)],
        [(0, 138, 150, 138, 42), (174, 138, 224, 138, 42)],
        [(0, 104, 100, 104, -42), (124, 104, 224, 104, -42)],
        [(0, 76, 210, 76, 0)],
        [(150, 48, 200, 48, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (40, 2, 1), (180, 2, 1), (60, 3, 2), (200, 3, 2),
             (40, 4, 3), (190, 4, 3), (50, 5, 4), (180, 5, 4), (176, 6, 5)],
    hammers=[(2, 20), (3, 200), (1, 60)], sparks=[(1, 150), (3, 60), (2, 200), (4, 40), (1, 40)],
    boss=(5, 26), core=(6, 176))

_CANDY = dict(
    name="CANDY LAND", theme="candy", music="s4", attacks=["roll", "bounce"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 206, 90, 214, 0), (114, 214, 224, 206, 0)],
        [(10, 178, 100, 170, 0), (124, 170, 214, 178, 0)],
        [(0, 138, 90, 146, 0), (114, 146, 224, 138, 0)],
        [(10, 114, 100, 106, 0), (124, 106, 214, 114, 0)],
        [(0, 76, 210, 76, 0)],
        [(90, 48, 140, 48, 0)],
    ],
    ladders=[(40, 1, 0), (190, 1, 0), (50, 2, 1), (180, 2, 1), (40, 3, 2), (170, 3, 2),
             (50, 4, 3), (180, 4, 3), (60, 5, 4), (170, 5, 4), (115, 6, 5)],
    hammers=[(2, 50), (4, 180), (3, 40)], sparks=[(1, 40), (3, 170), (2, 50), (4, 180), (1, 190)],
    boss=(5, 26), core=(6, 115))

_REEF = dict(
    name="DEEP SEA", theme="reef", music="s4", attacks=["roll", "bomb"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 206, 70, 206, 0), (154, 206, 224, 206, 0), (86, 206, 122, 206, 0, "m26/4.2")],
        [(24, 172, 70, 172, 0), (70, 172, 150, 172, 0, "c"), (150, 172, 224, 172, 0)],
        [(0, 138, 60, 138, 0), (160, 138, 224, 138, 0), (76, 138, 112, 138, 0, "m34/4.8")],
        [(0, 104, 90, 104, 0), (90, 104, 170, 104, 0, "c"), (170, 104, 200, 104, 0)],
        [(0, 76, 210, 76, 0)],
        [(60, 48, 110, 48, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (40, 2, 1), (190, 2, 1), (30, 3, 2), (190, 3, 2),
             (40, 4, 3), (190, 4, 3), (60, 5, 4), (190, 5, 4), (85, 6, 5)],
    hammers=[(2, 30), (3, 200), (1, 40)], sparks=[(1, 30), (3, 200), (2, 190), (4, 40), (1, 200)],
    boss=(5, 26), core=(6, 85))

_CASTLE = dict(
    name="CASTLE", theme="castle", music="s3", attacks=["roll", "roll", "bounce"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 50, 208, 0), (74, 208, 150, 208, -22), (174, 208, 224, 208, 0)],
        [(24, 176, 100, 176, 22), (124, 176, 200, 176, 22)],
        [(0, 144, 60, 144, 0), (84, 144, 140, 144, -22), (164, 144, 224, 144, 0)],
        [(24, 112, 100, 112, 22), (124, 112, 200, 112, 22)],
        [(0, 80, 210, 80, 0)],
        [(84, 52, 140, 52, 0)],
    ],
    ladders=[(25, 1, 0), (190, 1, 0), (40, 2, 1), (190, 2, 1), (40, 3, 2), (180, 3, 2),
             (40, 4, 3), (180, 4, 3), (60, 5, 4), (180, 5, 4), (112, 6, 5)],
    hammers=[(2, 40), (4, 180), (3, 100)], sparks=[(1, 30), (3, 40), (2, 50), (4, 150), (1, 200)],
    boss=(5, 26), core=(6, 112))

_VOLCANO = dict(
    name="VOLCANO", theme="volcano", music="s5", attacks=["roll", "bounce"], spark_base=1,
    liquid="lava",
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 170, 212, 0)],
        [(54, 178, 224, 174, 0)],
        [(0, 144, 170, 148, 0)],
        [(54, 114, 224, 110, 0)],
        [(0, 80, 170, 84, 0)],
        [(100, 50, 150, 50, 0)],
    ],
    ladders=[(40, 1, 0), (120, 1, 0), (70, 2, 1), (150, 2, 1), (60, 3, 2), (140, 3, 2),
             (150, 4, 3), (70, 4, 3), (60, 5, 4), (110, 5, 4), (125, 6, 5)],
    hammers=[(2, 200), (4, 100), (3, 40)], sparks=[(1, 150), (3, 60), (2, 120), (4, 200), (1, 40)],
    boss=(5, 26), core=(6, 125))


def _skylift_rows(cv):
    return [
        [(0, 240, 224, 240, 0)],
        [(0, 208, 168, 208, 0), (200, 208, 224, 208, 0)],
        [(0, 176, 24, 176, 0), (56, 176, 168, 176, cv), (200, 176, 224, 176, 0)],
        [(0, 144, 24, 144, 0), (56, 144, 168, 144, -cv), (200, 144, 224, 144, 0)],
        [(0, 112, 24, 112, 0), (56, 112, 168, 112, cv), (200, 112, 224, 112, 0)],
        [(56, 80, 224, 80, 0)],
        [(88, 52, 136, 52, 0)],
        [(168, 192, 200, 192, 0, "v16/4/0")],        # lifts live in their own rows
        [(24, 160, 56, 160, 0, "v16/4/0.5")],
        [(168, 128, 200, 128, 0, "v16/4/0.25")],
        [(24, 96, 56, 96, 0, "v16/4/0.75")],
    ]


_SKYLIFT = dict(
    name="SKYLIFT", theme="office", music="s1", attacks=["roll", "bomb", "bounce"], spark_base=2,
    rows=_skylift_rows(0),
    ladders=[(40, 1, 0), (120, 1, 0), (112, 6, 5)],
    hammers=[(2, 100), (4, 100), (3, 100)], sparks=[(1, 100), (3, 100), (2, 100), (4, 100), (1, 30)],
    boss=(5, 200), bdir=-1, core=(6, 112))

_TOY = dict(
    name="TOY ROOM", theme="toy", music="s4", attacks=["roll", "bounce"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 96, 208, 20), (120, 208, 224, 208, 20)],
        [(0, 176, 60, 176, -20), (84, 176, 224, 176, -20)],
        [(0, 144, 130, 144, 20), (154, 144, 224, 144, 20)],
        [(0, 112, 40, 112, -20), (64, 112, 224, 112, -20)],
        [(0, 80, 200, 80, 0)],
        [(96, 52, 150, 52, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (40, 2, 1), (170, 2, 1), (110, 3, 2), (190, 3, 2),
             (30, 4, 3), (180, 4, 3), (100, 5, 4), (30, 5, 4), (120, 6, 5)],
    hammers=[(2, 200), (4, 120), (3, 40)], sparks=[(1, 30), (3, 40), (2, 200), (4, 200), (1, 150)],
    boss=(5, 26), core=(6, 120))

_KITCHEN = dict(
    name="KITCHEN", theme="kitchen", music="s3", attacks=["roll", "bomb"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 208, 80, 208, 26), (104, 208, 224, 208, 26)],
        [(0, 176, 120, 176, -26), (144, 176, 224, 176, -26)],
        [(0, 144, 80, 144, 26), (104, 144, 224, 144, 26)],
        [(0, 112, 120, 112, -26, "c"), (144, 112, 224, 112, -26)],
        [(0, 80, 200, 80, 0)],
        [(84, 52, 140, 52, 0)],
    ],
    ladders=[(30, 1, 0), (190, 1, 0), (40, 2, 1), (170, 2, 1), (60, 3, 2), (190, 3, 2),
             (40, 4, 3), (170, 4, 3), (60, 5, 4), (180, 5, 4), (112, 6, 5)],
    hammers=[(2, 40), (4, 180), (3, 190)], sparks=[(1, 30), (3, 60), (2, 170), (4, 40), (1, 190)],
    boss=(5, 26), core=(6, 112))

_LIBRARY = dict(
    name="LIBRARY", theme="library", music="s0", attacks=["roll", "bounce"],
    rows=[
        [(0, 240, 224, 240, 0)],
        [(0, 206, 60, 206, 0), (164, 206, 224, 206, 0), (78, 206, 146, 206, 0, "m18/4.0")],
        [(0, 172, 76, 172, 0), (76, 172, 152, 172, 0, "c"), (152, 172, 224, 172, 0)],
        [(0, 138, 60, 138, 0), (164, 138, 224, 138, 0), (78, 138, 146, 138, 0, "m18/3.4")],
        [(0, 104, 90, 104, 0), (90, 104, 170, 104, 0, "c"), (170, 104, 200, 104, 0)],
        [(0, 76, 210, 76, 0)],
        [(60, 48, 110, 48, 0)],
    ],
    ladders=[(30, 1, 0), (200, 1, 0), (40, 2, 1), (190, 2, 1), (30, 3, 2), (190, 3, 2),
             (40, 4, 3), (190, 4, 3), (60, 5, 4), (190, 5, 4), (85, 6, 5)],
    hammers=[(2, 30), (3, 200), (1, 40)], sparks=[(1, 30), (3, 200), (2, 190), (4, 40), (1, 200)],
    boss=(5, 26), core=(6, 85))

LEVELS = [
    _GIRDERS, _FACTORY, _TOWER, _ROOFTOPS, _RUINS, _FOUNDRY,
    mirror(_GIRDERS, name="ICE CAVE", theme="ice", music="s4", ice_rows=(1, 2, 3, 4, 5),
           attacks=["bounce", "roll"], spark_base=2),
    _SKY, mirror(_ROOFTOPS, name="JUNGLE", theme="jungle", music="s0", attacks=["roll", "bounce"]),
    mirror(_FACTORY, name="HAUNTED", theme="haunt", music="s3", attacks=["roll", "bomb"], extra_sparks=1),
    _SPIRAL, _GAUNTLET,
    _FASTLANE, _CANDY, _REEF, mirror(_CASTLE),
    mirror(_RUINS, name="TEMPLE", theme="vault", music="s1"),
    _VOLCANO, _SKYLIFT, _TOY,
    mirror(_VOLCANO, name="FLOOD", theme="flood", music="s4", liquid="water", attacks=["roll", "roll", "bounce"]),
    mirror(dict(_SKYLIFT, rows=_skylift_rows(16)), name="MINE SHAFT", theme="mine", music="s3", attacks=["roll", "bounce"]),
    _KITCHEN,
    mirror(_LIBRARY, name="LIBRARY", theme="library", music="s0"),
    mirror(_FASTLANE, name="PIRATE SHIP", theme="ship", music="s3", gear_speed=0.95, attacks=["roll", "bounce", "bomb"]),
]


# Large maps share the same jump, sprite and tile sizes as the original maps.
# Each deck specifies the ladders up from below, then its spans:
# (left, right[, belt speed, flags, rise at right]). Lifts get independent rows.
def large_stage(name, theme, music, decks, boss, core, hammers, sparks,
                spawn=24, attacks=("roll", "bounce"), ease=.70, lifts=(), **options):
    width, height = LARGE_SIZE
    rows = [[(0, height-16, width, height-16, 0)]]
    ladders = []
    for r, (climbs, *spans) in enumerate(decks, 1):
        y = height - 16 - 33*r
        row = []
        for left, right, *spec in spans:
            belt, flags, rise = spec + [0, "", 0][len(spec):]
            row.append((left, y, right, y-rise, belt, flags))
        rows.append(row)
        ladders.extend((x, r, r-1) for x in climbs)
    top = len(rows)
    y = height - 16 - 33*top
    rows.append([(core-33, y, core+33, y, 0)])
    ladders.append((core, top, top-1))
    for r, left, right, phase in lifts:
        y = height - 16 - 33*r - 16.5
        rows.append([(left, y, right, y, 0, f"v16.5/4/{phase}")])
    return dict(name=name, size=LARGE_SIZE, theme=theme, music=music, rows=rows,
                ladders=ladders, boss=(top-1, boss), bdir=1 if boss<core else -1,
                core=(top, core), spawn=spawn, hammers=hammers, sparks=sparks,
                attacks=attacks, ease=ease, **options)


LEVELS.extend([
    # Long sloping runs with a shorter, exposed route through the middle.
    large_stage("SWITCHBACK", "sunset", "s0", [
        ((126,294), (28,336,0,"",6)),
        ((46,218), (0,310,0,"",-6)),
        ((132,286), (30,336,0,"",6)),
        ((56,236), (0,306,0,"",-6)),
        ((106,276), (32,336,0,"",6)),
        ((64,196), (0,302,0,"",-6)),
        ((142,274), (36,336,0,"",6)),
        ((72,225), (0,306,0,"",-5)),
    ], 25, 178, [(2,266),(5,154),(7,306)],
       [(2,174),(6,120),(3,310),(5,208),(1,234)], attacks=("roll",), ease=.86),

    # Two separate stairwells meet at the skybridge. Both lead to the roof.
    large_stage("TWIN SPIRES", "night", "s3", [
        ((48,282), (0,145),(191,336)),
        ((116,210), (20,145),(191,314)),
        ((42,288), (0,145),(191,336)),
        ((122,212), (18,318)),
        ((66,272), (0,155),(181,336)),
        ((134,204), (22,155),(181,315)),
        ((52,282), (0,155),(181,336)),
        ((124,218), (0,336)),
    ], 308, 168, [(1,230),(4,168),(6,92)],
       [(1,73),(5,262),(3,240),(6,120),(7,215)], spawn=168, attacks=("bounce","bomb")),

    large_stage("ROLLER MILL", "brick", "s1", [
        ((86,254), (0,168,24),(168,336,-24)),
        ((34,158,302), (0,136,28),(150,336,18)),
        ((100,222), (34,310,-24)),
        ((56,162,284), (0,166,-26),(166,336,26)),
        ((118,242), (0,84),(98,268,-30),(282,336)),
        ((174,258), (32,312,20)),
        ((58,202,286), (0,136,22),(136,336,-20)),
        ((118,248), (24,336,12)),
    ], 308, 144, [(2,198),(4,82),(7,241)],
       [(1,138),(4,223),(5,150),(6,90),(3,268)], spawn=310,
       attacks=("roll","roll","bomb"), ease=.64),

    # Brittle tiles offer shortcuts; the outside ladders are always anchored.
    large_stage("GLASSWORKS", "neon", "s2", [
        ((54,274), (0,108),(108,136,0,"c"),(136,200),(200,228,0,"c"),(228,336)),
        ((88,168,250), (64,182),(196,276)),
        ((126,212), (80,150),(150,184,0,"c"),(184,264)),
        ((98,230), (0,120),(120,150,0,"c"),(150,316)),
        ((62,180,248), (30,208),(208,236,0,"c"),(236,336)),
        ((110,296), (32,134),(134,162,0,"c"),(162,218),(232,317)),
        ((48,186,248), (36,95),(95,124,0,"c"),(124,268)),
        ((136,238), (0,280)),
    ], 26, 210, [(2,76),(5,282),(7,134)],
       [(2,133),(5,155),(4,77),(7,256),(6,203)], attacks=("roll","bounce","bomb")),

    large_stage("FROSTLINE", "ice", "s4", [
        ((84,266), (0,336,0,"i")),
        ((28,191,296), (0,122,0,"i"),(134,336)),
        ((72,230), (34,262,0,"i",5)),
        ((108,184), (0,145),(145,336,0,"i",6)),
        ((38,222,310), (0,120,0,"i"),(134,336,0,"i")),
        ((82,258), (52,298)),
        ((130,222), (0,155,0,"i",-8),(172,336,0,"i",8)),
        ((65,274), (26,336,0,"",-5)),
    ], 310, 158, [(2,160),(4,100),(6,202)],
       [(1,178),(4,278),(5,182),(7,115),(3,156)], spawn=306,ease=.60),

    # The carriages shuttle across alternate gaps, with a fixed ladder detour.
    large_stage("ORBIT YARD", "space", "s2", [
        ((62,248), (0,336)),
        ((110,298), (0,128),(146,190,0,"m16/3"),(208,336)),
        ((42,234), (14,320)),
        ((120,286), (0,166),(184,230,0,"m16/3.6"),(248,336)),
        ((60,262), (0,310)),
        ((98,206,279), (20,116),(134,178,0,"m16/2.8"),(196,336)),
        ((48,248), (0,336)),
        ((130,304), (32,336)),
    ], 310, 188, [(1,159),(3,272),(6,72)],
       [(1,294),(3,118),(5,206),(7,125),(2,56)], attacks=("bounce","bounce","roll")),

    large_stage("MAGMA RUN", "volcano", "s5", [
        ((102,276), (72,336,0,"",7)),
        ((168,308), (0,336,-18)),
        ((78,214), (0,278,0,"",-8)),
        ((44,148,244), (0,336,18)),
        ((116,210,302), (88,336,0,"",8)),
        ((150,272), (0,312,0,"",4)),
        ((58,202), (0,142),(142,172,0,"c"),(172,269)),
        ((92,258), (0,300)),
    ], 26, 196, [(1,220),(4,194),(6,68)],
       [(3,114),(6,208),(1,255),(5,190),(7,79)], liquid="lava", ease=.72),

    # Four lift shafts cut across the longer zigzag ladder route.
    large_stage("DRY DOCK", "ship", "s3", [
        ((72,216), (0,280)),
        ((120,), (0,280),(312,336)),
        ((66,232), (0,24),(56,336,-14)),
        ((256,), (0,24),(56,336)),
        ((88,188), (56,336)),
        ((144,), (0,280),(312,336)),
        ((66,246), (0,24),(56,336,16)),
        ((220,), (0,24),(56,336)),
    ], 308, 128, [(1,245),(4,174),(7,100)],
       [(2,205),(4,120),(6,238),(3,70),(5,159)], spawn=308,
       lifts=[(1,280,312,0),(3,24,56,.5),(5,280,312,.25),(7,24,56,.75)], ease=.62),

    large_stage("CANOPY", "jungle", "s0", [
        ((52,168,274), (12,86),(100,226),(240,324)),
        ((70,138,300), (24,184),(198,320)),
        ((112,242), (0,156),(170,286)),
        ((48,206,266), (18,128,0,"",6),(146,224),(240,314)),
        ((100,168,282), (0,132),(146,204),(218,336)),
        ((58,188,244), (24,114,0,"",6),(128,212),(226,316)),
        ((84,156,290), (0,186),(200,336)),
        ((118,234), (0,310)),
    ], 24, 175, [(1,122),(4,244),(6,72)],
       [(1,201),(4,114),(6,280),(5,64),(7,247)], spawn=170, ease=.68),

    large_stage("TIDAL LOCK", "reef", "s4", [
        ((82,246), (0,336)),
        ((126,288), (48,336,-20)),
        ((64,186,248), (0,112),(112,144,0,"c"),(144,300)),
        ((88,220), (0,336,16)),
        ((30,155,268), (0,174),(190,336)),
        ((110,226), (56,152,0,"",-7),(170,314,0,"",7)),
        ((82,175,282), (0,336,-18)),
        ((52,242), (0,310,0,"",7)),
    ], 24, 166, [(2,203),(4,54),(6,278)],
       [(1,148),(3,180),(6,120),(5,251),(7,207)], spawn=310,
       attacks=("roll","bounce","bomb"), liquid="water", ease=.65),
])


# Original-size maps. Each has a conventional ladder route as well as its feature.
LEVELS.extend([
    dict(name="CLOCKWORK", theme="clock", music="s1", attacks=["roll","bounce"],
         ease=.66, reverse_period=4, tip="BELTS REVERSE EVERY 4 SECONDS",
         rows=[
             [(0,240,224,240,0)],
             [(0,208,96,208,24),(112,208,224,208,-24)],
             [(12,176,212,176,22)],
             [(0,144,66,144,-18),(80,144,144,144,24),(158,144,224,144,-18)],
             [(0,112,224,112,-22)],
             [(12,80,224,80,0)],
             [(56,48,112,48,0)]],
         ladders=[(36,1,0),(156,1,0),(80,2,1),(196,2,1),(32,3,2),(112,3,2),
                  (174,3,2),(52,4,3),(134,4,3),(202,4,3),(36,5,4),(150,5,4),(84,6,5)],
         hammers=[(2,147),(4,94),(1,60)], sparks=[(2,180),(4,65),(1,123),(3,93),(5,120)],
         boss=(5,198),bdir=-1,core=(6,84)),
    dict(name="BIG TOP",theme="tent",music="s4",attacks=["bounce","roll","bounce"],
         springs=[(0,68),(2,162),(4,104)], tip="JUMP ON A SPRING TO VAULT UP",
         ease=.72, spawn=192,
         rows=[
             [(0,240,224,240,0)],
             [(20,207,98,207,0),(126,207,204,207,0)],
             [(0,168,112,180,0),(112,180,224,168,0)],
             [(0,142,68,142,0),(90,142,192,142,0)],
             [(22,110,202,110,0)],
             [(0,78,173,78,0)],
             [(104,46,166,46,0)]],
         ladders=[(40,1,0),(184,1,0),(84,2,1),(142,2,1),(30,3,2),(112,3,2),
                  (180,3,2),(54,4,3),(148,4,3),(76,5,4),(162,5,4),(132,6,5)],
         hammers=[(2,60),(4,187),(1,162)], sparks=[(1,67),(3,162),(2,15),(4,122),(5,93)],
         boss=(5,24),core=(6,132)),
    dict(name="MIRROR LAB",theme="mirror",music="s2",attacks=["roll","bomb"],
         portals=[((1,66),(3,168)),((2,150),(4,44))],tip="PRESS UP IN MATCHING PORTALS",
         ease=.71,
         rows=[
             [(0,240,224,240,0)],
             [(0,208,87,208,0),(137,208,224,208,0)],
             [(14,176,210,176,0)],
             [(0,144,78,144,0),(146,144,224,144,0)],
             [(0,112,92,112,0),(132,112,224,112,0)],
             [(0,80,224,80,0)],
             [(82,48,142,48,0)]],
         ladders=[(44,1,0),(180,1,0),(24,2,1),(201,2,1),(62,3,2),(193,3,2),
                  (25,4,3),(208,4,3),(74,5,4),(154,5,4),(112,6,5)],
         hammers=[(2,104),(4,180),(1,151)], sparks=[(2,125),(4,67),(3,155),(5,94),(1,155)],
         boss=(5,199),bdir=-1,core=(6,112)),
    dict(name="HONEYCOMB",theme="hive",music="s0",attacks=["roll","roll","bounce"],
         honey=[(1,100,146),(2,53,85),(3,132,178),(4,78,118),(5,64,94)],
         tip="HONEY SLOWS YOU AND ROLLING GEARS",ease=.82,
         rows=[
             [(0,240,224,240,0)],
             [(0,206,195,214,0)],
             [(28,181,224,171,0)],
             [(0,140,88,144,0),(102,144,206,150,0)],
             [(22,118,224,108,0)],
             [(0,78,184,84,0)],
             [(98,48,158,48,0)]],
         ladders=[(76,1,0),(176,1,0),(42,2,1),(162,2,1),(74,3,2),(112,3,2),
                  (192,3,2),(34,4,3),(124,4,3),(160,4,3),(53,5,4),(152,5,4),(128,6,5)],
         hammers=[(2,128),(3,18),(4,198)], sparks=[(1,152),(3,120),(2,82),(4,36),(5,102)],
         boss=(5,23),core=(6,128)),
    dict(name="RADIO TOWER",theme="radio",music="s5",attacks=["bounce","roll","bomb"],
         pulses=[(1,26),(3,196),(4,64)],tip="TOUCH A BEACON TO CLEAR GEARS",
         spawn=112,ease=.76,
         rows=[
             [(0,240,224,240,0)],
             [(0,208,76,208,0),(94,208,224,208,0)],
             [(22,176,202,176,0)],
             [(0,144,58,144,0),(76,144,148,144,0),(166,144,224,144,0)],
             [(42,112,182,112,0)],
             [(12,80,212,80,0)],
             [(70,48,122,48,0)]],
         ladders=[(56,1,0),(154,1,0),(38,2,1),(122,2,1),(190,2,1),
                  (48,3,2),(90,3,2),(180,3,2),(106,4,3),(174,4,3),
                  (80,5,4),(144,5,4),(96,6,5)],
         hammers=[(2,152),(3,128),(1,202)], sparks=[(2,68),(4,122),(1,168),(3,94),(5,50)],
         boss=(5,188),bdir=-1,core=(6,96)),
])


# Four hand-placed key sites per large map, one each on floors 3 through 6.
# Keep keys away from the core, lifts, brittle tiles and hammer pickups.
KEY_SITES = {
    "SWITCHBACK": (56, 246, 170, 260),
    "TWIN SPIRES": (74, 100, 252, 95),
    "ROLLER MILL": (268, 90, 278, 126),
    "GLASSWORKS": (156, 96, 52, 148),
    "FROSTLINE": (249, 152, 292, 184),
    "ORBIT YARD": (72, 168, 88, 172),
    "MAGMA RUN": (268, 146, 86, 250),
    "DRY DOCK": (190, 282, 104, 234),
    "CANOPY": (58, 83, 80, 118),
    "TIDAL LOCK": (144, 208, 290, 304),
}


class Stage:
    def __init__(self, idx):
        d = LEVELS[idx]
        self.idx = idx
        self.width, self.height = d.get("size", (W, H))
        self.d = d
        self.name, self.music, self.attacks = d["name"], d["music"], d["attacks"]
        self.spark_base = d.get("spark_base", 2)
        self.extra_sparks = d.get("extra_sparks", 0)
        self.spawn = d.get("spawn", 24)
        self.bdir = d.get("bdir", 1)
        self.theme = THEMES[d["theme"]]
        self.rows, self.segs = [], []
        for r, row in enumerate(d["rows"]):
            lst = []
            for t in row:
                fl = t[5] if len(t) > 5 else ""
                if r in d.get("ice_rows", ()):
                    fl = (fl + ",i") if fl else "i"
                s = Seg(r, t[0], t[1], t[2], t[3], t[4], fl)
                lst.append(s)
                self.segs.append(s)
            self.rows.append(lst)
        self.ladders = [Ladder(self, x, rt, rb) for (x, rt, rb) in d["ladders"]]
        self.clock = 0.0
        self.bg = self._build_bg()
        self.last_key = None
        self.beacons = set()
        self.portals = {}
        for pair in d.get("portals", ()):
            a,b = pair
            self.portals[a],self.portals[b] = b,a
        self.reset()

    def sticky(self, row, x):
        return any(r==row and left<=x<=right for r,left,right in self.d.get("honey", ()))

    def activate_beacon(self, game, player):
        for row,x in self.beacons:
            if player.seg.row==row and abs(player.x-x)<8:
                targets = [gear for gear in game.gears if gear.kind!="bomb" and not gear.dead]
                if not targets:
                    return
                self.beacons.remove((row,x))
                for gear in targets:
                    gear.dead = True
                    game.burst(gear.x,gear.y,8,(101,246,254))
                game.audio.play("smash")
                game.popup(x,player.y-24,"PULSE!",(132,255,221))
                game.burst(x,player.y-8,18,(123,255,200),115)
                return

    def place_key(self):
        if self.d.get("size") != LARGE_SIZE:
            return None
        sites = list(enumerate(KEY_SITES[self.name], start=2))
        row, x = random.choice([site for site in sites if site != self.last_key])
        self.last_key = (row, x)
        return x, self.seg_at(row, x).y_at(x) - 10

    # -- geometry queries -------------------------------------------------------
    def seg_at(self, row, x):
        for s in self.rows[row]:
            if not s.mover and s.x1 <= x <= s.x2:
                return s
        return None

    def landing(self, x, y0, y1, row=None, min_y=None):
        best, by = None, 0
        for s in self.segs:
            if s.alive and s.x1 <= x <= s.x2 and (row is None or s.row == row):
                sy = s.y_at(x)
                if min_y is not None and sy < min_y:
                    continue
                if y0 <= sy + 1.5 and y1 >= sy and (best is None or sy < by):
                    best, by = s, sy
        return best, by

    def ceiling(self, x, h0, h1):
        """head moving up from h0 to h1 (screen y): return the underside y of a platform it would pass through"""
        for s in self.segs:
            if s.alive and s.x1 <= x <= s.x2:
                under = s.y_at(x) + 7
                if h0 >= under > h1:
                    return under
        return None

    def neighbor(self, seg, x, y):
        for s in self.segs:
            if s is seg or not s.alive:
                continue
            lift = s.lift or seg.lift
            if s.row != seg.row and not lift:
                continue
            if s.x1 - 1.5 <= x <= s.x2 + 1.5 and abs(s.y_at(min(max(x, s.x1), s.x2)) - y) <= (9 if lift else 4):
                return s
        return None

    # -- dynamic state ----------------------------------------------------------
    def reset(self):
        self.clock = 0.0
        self.beacons = set(self.d.get("pulses", ()))
        for s in self.segs:
            s.reset()

    def update(self, dt, occupied):
        if occupied is None:
            occupied = ()
        elif isinstance(occupied, Seg):
            occupied = (occupied,)
        self.clock += dt
        period = self.d.get("reverse_period")
        if period:
            direction = -1 if int(self.clock / period)%2 else 1
            for s in self.segs:
                s.conv = s.base_conv * direction
        broke = []
        for s in self.segs:
            if s.mover:
                amp, per = s.mover
                off = amp * math.sin(math.tau * self.clock / per)
                nx1 = s.bx1 + off
                s.dx = nx1 - s.x1
                s.x1, s.x2 = nx1, s.bx2 + off
            elif s.lift:
                amp, per, ph = s.lift
                k = max(-1.0, min(1.0, 1.5 * math.sin(math.tau * (self.clock / per + ph))))   # dwells at each end
                s.voff = amp * k
                s.y1, s.y2 = s.by1 + s.voff, s.by2 + s.voff
            elif s.crumble:
                if s.alive:
                    if s in occupied:
                        s.timer += dt
                        if s.timer > 0.75:
                            s.alive = False
                            s.respawn = 3.0
                            broke.append(s)
                    else:
                        s.timer = max(0.0, s.timer - dt * 0.6)
                else:
                    s.respawn -= dt
                    if s.respawn <= 0:
                        s.alive = True
                        s.timer = 0.0
        return broke

    # -- art ---------------------------------------------------------------------
    def _build_bg(self):
        surf = pygame.Surface((W, H))
        self.theme["bg"](surf, random.Random(7 + self.idx))
        if surf.get_size() != (self.width, self.height):
            # Scale the distant scenery once. Draw the geometry at world resolution.
            surf = pygame.transform.scale(surf, (self.width, self.height))
        for seg in self.segs:
            if seg.lift:                      # guide rails for the lift shaft
                ya, yb = int(seg.by1 - seg.lift[0]) - 3, int(seg.by1 + seg.lift[0]) + 9
                for x in (int(seg.x1) + 1, int(seg.x2) - 1):
                    surf.fill(self.theme["dark"], (x, ya, 1, yb - ya))
                    surf.fill(self.theme["body"], (x, ya, 1, 2))
        for seg in self.segs:
            if seg.dynamic:
                oy = int(min(seg.y1, seg.y2))
                img = pygame.Surface((int(seg.x2) - int(seg.x1) + 1, int(abs(seg.y2 - seg.y1)) + 8), pygame.SRCALPHA)
                self._draw_seg(img, seg, int(seg.x1), oy, brittle=seg.crumble)
                seg.img, seg.img_oy = img, oy
            else:
                self._draw_seg(surf, seg, 0, 0)
        for lad in self.ladders:
            self._draw_ladder(surf, lad)
        return surf

    def _draw_seg(self, surf, seg, ox, oy, brittle=False):
        col = self.theme
        top, body, dark, bot = col["top"], col["body"], col["dark"], col["bot"]
        if brittle:
            top, body = lerp_col(top, (255, 240, 200), 0.4), lerp_col(body, (214, 186, 140), 0.45)
        if seg.ice:
            top = (250, 255, 255)
        pat = col["pat"]
        for x in range(int(seg.x1), int(seg.x2) + 1):
            y = int(seg.y_at(x))
            sx, sy = x - ox, y - oy
            surf.set_at((sx, sy), top)
            surf.fill(body, (sx, sy + 1, 1, 5))
            surf.set_at((sx, sy + 6), bot)
            k = sx % 8
            if pat == "girder":
                if k < 5:
                    surf.set_at((sx, sy + 1 + k), dark)
                if k >= 3 and 7 - k < 5:
                    surf.set_at((sx, sy + 1 + (7 - k)), dark)
            elif pat == "studs":
                if k == 0:
                    surf.fill(dark, (sx, sy + 1, 1, 5))
                if k in (3, 4):
                    surf.set_at((sx, sy + 3), top)
            elif pat == "stone":
                if sx % 14 == 0:
                    surf.fill(dark, (sx, sy + 1, 1, 5))
                if sx % 14 < 7:
                    surf.set_at((sx, sy + 3), dark)
            elif pat == "stripe":
                for yy in range(1, 6):
                    if ((sx + yy) // 3) % 2:
                        surf.set_at((sx, sy + yy), dark)
            else:
                if k == 0:
                    surf.set_at((sx, sy + 2), dark)
                    surf.set_at((sx, sy + 4), dark)
            if seg.ice and k in (2, 3):
                surf.set_at((sx, sy + 2), (255, 255, 255))
            if seg.lift:
                hot = (sx // 4) % 2 == 0
                surf.set_at((sx, sy + 2), (250, 205, 50) if hot else (30, 26, 40))
                surf.set_at((sx, sy + 3), (250, 205, 50) if hot else (30, 26, 40))
            if brittle and sx % 9 in (3, 4):
                surf.set_at((sx, sy + 2 + sx % 9 - 3), (60, 40, 30))
        for yy in range(int(seg.y1), int(seg.y1) + 7):
            surf.set_at((int(seg.x1) - ox, yy - oy), dark)
        for yy in range(int(seg.y2), int(seg.y2) + 7):
            surf.set_at((int(seg.x2) - ox, yy - oy), dark)

    def _draw_ladder(self, surf, lad):
        yt, yb = int(lad.y_top), int(lad.y_bot)
        x = int(lad.x)
        for y in range(yt, yb):
            surf.set_at((x - 3, y), (130, 225, 255))
            surf.set_at((x + 3, y), (130, 225, 255))
            surf.set_at((x - 4, y), (40, 90, 130))
            surf.set_at((x + 4, y), (40, 90, 130))
        for y in range(yt + 3, yb, 4):
            pygame.draw.line(surf, (200, 245, 255), (x - 3, y), (x + 3, y))

    def draw_dynamic(self, surf, t):
        clock = self.clock
        period = self.d.get("reverse_period")
        if period:
            for speed,length in ((math.pi/period,33),(math.pi/(period*6),22)):
                angle = speed*clock
                pygame.draw.line(surf,(230,163,87),(112,128),
                                 (112+length*math.sin(angle),128-length*math.cos(angle)),2)
            pygame.draw.circle(surf,(255,223,141),(112,128),4)
        for seg in self.segs:
            if seg.dynamic and seg.alive and seg.img is not None:
                jig = 0
                if seg.crumble and seg.timer > 0.25:
                    jig = int(t * 40) % 3 - 1
                surf.blit(seg.img, (int(seg.x1), seg.img_oy + jig + int(round(seg.voff))))
            if seg.conv and seg.alive:
                if period:
                    # A triangular time curve reverses the stripes without jumping.
                    off = int((period-abs(clock%(2*period)-period))*seg.base_conv*.8)
                else:
                    off = int(t * seg.conv * 0.8)
                y = int(seg.y1)
                for x in range(int(seg.x1) + 2, int(seg.x2) - 1):
                    if ((x - off) // 3) % 3 == 0:
                        surf.set_at((x, y + 3), (250, 205, 50))
                        surf.set_at((x, y + 4), (190, 140, 20))
                if period:
                    col = (255,106,81) if period-clock%period<.65 else (255,246,170)
                    for x in range(int(seg.x1)+14,int(seg.x2)-7,30):
                        pygame.draw.lines(surf,col,False,[(x,y+1),(x+sign(seg.conv)*4,y+3),(x,y+5)])
        for row,x in self.d.get("springs",()):
            y = int(self.seg_at(row,x).y_at(x))
            h = 5+round(math.sin(clock*6))
            pygame.draw.lines(surf,(255,203,85),False,[(x-5,y),(x+5,y-2),(x-5,y-3),(x+5,y-h)])
            surf.fill((62,255,213),(x-9,y-h-2,19,3))
            pygame.draw.lines(surf,(255,241,155),False,[(x-3,y-11),(x,y-14),(x+3,y-11)],2)
        for pair,col in zip(self.d.get("portals",()),((91,255,231),(255,109,219))):
            for row,x in pair:
                y = int(self.seg_at(row,x).y_at(x))-10
                rect = (x-8,y-11,17,22)
                pygame.draw.ellipse(surf,(18,9,45),rect)
                pygame.draw.ellipse(surf,col,rect,2)
                pygame.draw.arc(surf,(255,255,255),rect,clock*4,clock*4+1,2)
                pygame.draw.lines(surf,col,False,[(x-3,y+1),(x,y-3),(x+3,y+1)])
        for row,left,right in self.d.get("honey",()):
            seg = self.seg_at(row,left)
            for x in range(left,right+1):
                y = int(seg.y_at(x))
                surf.fill((237,135,22),(x,y-2,1,5+(x%9==3)*4))
                surf.set_at((x,y-2),(255,242,116))
                if x%9==3:
                    pygame.draw.circle(surf,(255,179,33),(x,y+6),1)
        for row,x in self.beacons:
            y = int(self.seg_at(row,x).y_at(x))-9
            surf.fill((39,116,145),(x-2,y,5,9))
            pygame.draw.circle(surf,(133,255,208),(x,y),4)
            r = 6+int(clock*8)%5
            for a in (-.8, math.pi-.8):
                pygame.draw.arc(surf,(123,255,241),(x-r,y-r,2*r,2*r),a,a+1.6)


# ----------------------------------------------------------------------------
#  Run / upgrades
# ----------------------------------------------------------------------------
# kind: "stat" = permanent level that stacks (small steps, high caps), "stock" = a stored charge you spend later,
# "instant" = happens when you pick it.   w = how often it shows up (3 rare ... 8 common).
UPGRADES = [
    # -- everyday stat boosts: small steps, many levels ------------------------------------------------------
    dict(id="leap", name="LEAP BOOTS", desc="Jump 8% farther in the air - same height, so you still duck under trouble but sail over gaps.", color=(80, 200, 120), icon="->", max=8, w=8),
    dict(id="turbo", name="TURBO SHOES", desc="Run 5% faster across girders.", color=(250, 190, 50), icon=">>", max=10, w=8),
    dict(id="grip", name="GRIP GLOVES", desc="Climb ladders 10% faster.", color=(120, 180, 255), icon="||", max=8, w=8),
    dict(id="clock", name="SLOW CLOCK", desc="The bonus timer ticks down 8% slower.", color=(240, 240, 120), icon="()", max=8, w=6),
    dict(id="score", name="SCORE BOOST", desc="Earn 5% more points from everything.", color=(255, 130, 200), icon="$", max=12, w=6),
    dict(id="grease", name="RUSTY GEARS", desc="Enemy gears and sparks move 6% slower.", color=(190, 130, 80), icon="*", max=10, w=6),
    dict(id="beltgrip", name="BELT GRIP", desc="Conveyor belts push you 10% less.", color=(150, 150, 170), icon="=>", max=6, w=6),
    dict(id="grippy", name="GRIPPY SHOES", desc="Much better traction on ice - each pick makes you slide less.", color=(150, 225, 255), icon="::", max=3, w=4),
    dict(id="lucky", name="LUCKY CHARM", desc="Every hit has a 4% extra chance to miss you. Stacks.", color=(120, 235, 120), icon="7", max=6, w=5),
    dict(id="bighammer", name="BIG HAMMER", desc="Hammers last 2 seconds longer and swing a little wider.", color=(200, 205, 225), icon="T", max=6, w=6),
    dict(id="stash", name="HAMMER STASH", desc="One more hammer appears on every level.", color=(230, 160, 60), icon="+T", max=3, w=5),
    dict(id="nohammer", name="NO HAMMERS", desc="Hammers vanish from every level for you. No more slow-downs or bomb magnets.", color=(240, 110, 110), icon="XT", max=1, w=3),
    # -- the strong ones: rare ----------------------------------------------------------------------------------
    dict(id="shield", name="BUBBLE SHIELD", desc="Absorb one hit at the start of every level.", color=(90, 230, 240), icon="O", max=2, w=2),
    dict(id="djump", name="DOUBLE JUMP", desc="One extra mid-air hop per jump. Each pick adds another hop. Hops are weaker than a full jump.", color=(190, 120, 250), icon="2J", max=3, w=2),
    # -- stored charges: use them once, when you need them -------------------------------------------------------
    dict(id="fallguard", name="FALL GUARD", desc="Survive one fatal fall. Used up automatically. You can hold 3.", color=(180, 230, 140), icon="v", max=3, w=6, kind="stock", tag="ONE USE"),
    dict(id="warp", name="SIDE WARP", desc="Run off one edge of the screen and come out the other side - once. For emergencies.", color=(255, 160, 255), icon="<>", max=2, w=5, kind="stock", tag="ONE USE"),
    dict(id="grace", name="GRACE PERIOD", desc="3 seconds of invincibility at the start of next round. Picks stack up to 5 seconds.", color=(255, 235, 150), icon="!!", max=2, w=6, kind="stock", tag="NEXT ROUND"),
    dict(id="nobomb", name="BOMB BREAK", desc="No bombs fall during the next round.", color=(255, 120, 90), icon="XB", max=3, w=6, kind="stock", tag="NEXT ROUND"),
    dict(id="headstart", name="HAMMER START", desc="Begin the next round already swinging a hammer.", color=(235, 190, 90), icon="!T", max=3, w=5, kind="stock", tag="NEXT ROUND"),
    # -- instant ----------------------------------------------------------------------------------------------------
    dict(id="life", name="EXTRA LIFE", desc="Gain one extra life right now.", color=(235, 70, 90), icon="+1", max=99, w=3, kind="instant", tag="+1 LIFE"),
    dict(id="points", name="POINT STASH", desc="Cash in 1500 bonus points right now. Might even earn a 1UP.", color=(255, 210, 90), icon="$$", max=99, w=5, kind="instant", tag="+1500 PTS"),
    dict(id="banish", name="BANISH LEVEL", desc="Pick one level and never see it again this run. You can do this up to 5 times.", color=(210, 90, 220), icon="X", max=5, w=3, kind="instant", tag="PICK ONE"),
]
UPG = {u["id"]: u for u in UPGRADES}


LIQUIDS = {
    "lava": dict(delay=4.0, speed=5.0, cap=70, why="BURNED", label="LAVA RISING!", glow=(255, 130, 40),
                 top=(255, 235, 120), mid=(255, 150, 40), bands=[(226, 74, 20), (184, 50, 18), (136, 34, 16)]),
    "water": dict(delay=4.0, speed=4.6, cap=70, why="DROWNED", label="WATER RISING!", glow=(90, 210, 245),
                  top=(235, 255, 255), mid=(120, 220, 240), bands=[(30, 124, 192), (22, 92, 160), (14, 62, 122)]),
}


REVIVE_LIVES = 2            # lives a co-op player comes back with when their partner revives them


class Profile:
    """One player's roguelike state: lives, score and the upgrades they picked."""

    def __init__(self, idx=0):
        self.idx = idx
        self.lives = TUNE["lives"]
        self.score = 0
        self.up = {}
        self.next_life = TUNE["life_every"]
        self.fx = {}            # one-round effects (grace, hammer start, no bombs) for the round being played

    def n(self, k):
        return self.up.get(k, 0)

    speed = property(lambda s: 56.0 * (1 + 0.05 * s.n("turbo")))
    jump_v = 162.0
    air = property(lambda s: 1 + 0.08 * s.n("leap"))
    climb = property(lambda s: 34.0 * (1 + 0.10 * s.n("grip")))
    hammer_time = property(lambda s: 8.0 + 2.0 * s.n("bighammer"))
    shields = property(lambda s: s.n("shield"))
    timer_mult = property(lambda s: 0.92 ** s.n("clock"))
    score_mult = property(lambda s: 1 + 0.05 * s.n("score"))
    slow = property(lambda s: 0.94 ** s.n("grease"))
    belt_mult = property(lambda s: 0.9 ** s.n("beltgrip"))
    ice_grip = property(lambda s: 1.6 + 1.2 * s.n("grippy"))
    luck = property(lambda s: 0.04 * s.n("lucky"))

    def choices(self, k=3, skip=()):
        """Draw k different cards, rarer ones less often."""
        pool = [u for u in UPGRADES if self.n(u["id"]) < u["max"] and u["id"] not in skip]
        if self.n("nohammer"):                      # hammer perks are pointless once hammers are banned
            pool = [u for u in pool if u["id"] not in ("stash", "bighammer", "headstart")]
        out = []
        while pool and len(out) < k:
            r = random.uniform(0, sum(u["w"] for u in pool))
            pick = pool[-1]
            for u in pool:
                r -= u["w"]
                if r <= 0:
                    pick = u
                    break
            out.append(pick)
            pool.remove(pick)
        return out


def _first(name):
    return property(lambda s: getattr(s.profiles[0], name), lambda s, v: setattr(s.profiles[0], name, v))


class Run:
    def __init__(self, coop=False):
        self.coop = coop
        self.profiles = [Profile(i) for i in range(2 if coop else 1)]
        self.round = 0
        self.bag = []
        self.last = -1
        self.banned = set()
        self.fx_round = -1
        self.level = self.next_level()

    # single-player conveniences (player 1's state)
    lives, score, up, next_life = _first("lives"), _first("score"), _first("up"), _first("next_life")

    def n(self, k):
        return self.profiles[0].n(k)

    def active(self):
        return [p for p in self.profiles if p.lives > 0] or self.profiles[:1]

    def next_level(self):
        """Shuffled bag: every level is played once before any level repeats."""
        if not self.bag:
            self.bag = [i for i in range(len(LEVELS)) if i not in self.banned]
            random.shuffle(self.bag)
            if len(self.bag) > 1 and self.bag[-1] == self.last:
                self.bag[0], self.bag[-1] = self.bag[-1], self.bag[0]
        self.last = self.bag.pop()
        return self.last

    def ban(self, idx):
        self.banned.add(idx)
        self.bag = [i for i in self.bag if i != idx]

    def advance(self):
        self.round += 1
        self.level = self.next_level()

    @property
    def total(self):
        return sum(p.score for p in self.profiles)

    timer_mult = property(lambda s: sum(p.timer_mult for p in s.active()) / len(s.active()))
    slow = property(lambda s: sum(p.slow for p in s.active()) / len(s.active()))
    @property
    def hammer_count(self):
        act = self.active()
        if all(p.n("nohammer") for p in act):
            return 0
        return 2 + sum(p.n("stash") for p in act if not p.n("nohammer"))


# ----------------------------------------------------------------------------
#  Entities
# ----------------------------------------------------------------------------
class Player:
    def __init__(self, stage, run, idx=0, sx=None):
        self.stage, self.run = stage, run       # 'run' is this player's Profile
        self.idx = idx
        self.prof = run
        if sx is None:
            sx = stage.spawn
        seg = stage.seg_at(0, sx)
        if seg is None:
            sx = stage.spawn
            seg = stage.seg_at(0, sx)
        self.x, self.y = float(sx), seg.y_at(sx)
        self.seg = seg
        self.vx = self.vy = 0.0
        self.face = -1 if sx > self.stage.width / 2 else 1
        self.state = "ground"
        self.anim = 0.0
        self.ladder = None
        self.hammer = 0.0
        self.swing = 0.0
        self.air_start = self.y
        self.air_jumps = 0
        self.take_y = self.y
        self.no_grab = None     # 'up'/'down': ladder re-grab is blocked until that key is released
        self.shield = run.shields
        self.invuln = 0.0
        self.dead_t = 0.0
        self.step_t = 0.0

    def rect(self):
        return pygame.Rect(int(self.x - 4), int(self.y - 14), 8, 14)

    @property
    def hammer_raised(self):
        return int(self.swing * 8) % 2 == 0

    def hammer_rect(self):
        wide = self.run.n("bighammer")
        if self.hammer_raised:
            return pygame.Rect(int(self.x + self.face * 2 - 6 - wide // 2), int(self.y - 28 - wide), 12 + wide, 13 + wide)
        x0 = self.x + 4 if self.face > 0 else self.x - 4 - 14 - wide
        return pygame.Rect(int(x0), int(self.y - 17), 14 + wide, 14)

    def _fall(self):
        self.state = "air"
        self.vy = 0.0
        self.air_start = self.y
        self.take_y = self.y
        self.air_jumps = 0

    def update(self, game, dt):
        held, pressed = game.player_input(self.idx)
        run, st = self.run, self.stage
        d = (1 if "right" in held else 0) - (1 if "left" in held else 0)
        up, down = "up" in held, "down" in held
        jump = "jump" in pressed
        if self.invuln > 0:
            self.invuln -= dt
        if self.hammer > 0:
            self.hammer -= dt
            self.swing += dt
            if int(self.swing * 8) != int((self.swing - dt) * 8):
                game.audio.play("swing")
        if self.state == "ground":
            if self.seg.mover:
                self.x += self.seg.dx
            if not self.seg.alive:          # the floor crumbled away
                self._fall()
                return
            spd = run.speed * (0.82 if self.hammer > 0 else 1.0)
            if st.beacons:
                st.activate_beacon(game,self)
            if "honey" in st.d and st.sticky(self.seg.row,self.x):
                spd *= .65
            tgt = d * spd
            if self.seg.ice:
                self.vx += (tgt - self.vx) * min(1.0, run.ice_grip * dt)
            else:
                self.vx = tgt
            if d:
                self.face = d
            if abs(self.vx) > 8:
                self.anim += dt * 9
                self.step_t -= dt
                if self.step_t <= 0:
                    self.step_t = 0.22
                    game.audio.play("step")
            if self.no_grab == "up" and not up:
                self.no_grab = None
            if self.no_grab == "down" and not down:
                self.no_grab = None
            if up and self.no_grab != "up" and self.hammer<=0:
                for (row,x),(target,exit_x) in st.portals.items():
                    if self.seg.row==row and abs(self.x-x)<=7:
                        game.burst(self.x,self.y-8,12,(160,125,255))
                        self.x = float(exit_x)
                        dest = st.seg_at(target,exit_x)
                        self._leave(dest,dest.y_at(exit_x),"up")
                        game.burst(self.x,self.y-8,12,(121,244,255))
                        game.audio.play("pickup")
                        return
            if self.hammer <= 0:
                for l in st.ladders:
                    if abs(self.x - l.x) <= 4:
                        if up and self.no_grab != "up" and self.seg.row == l.row_bot:
                            self._grab(l, l.y_bot - 1)
                            break
                        if down and self.no_grab != "down" and self.seg.row == l.row_top:
                            self._grab(l, l.y_top + 2)
                            break
            if self.state == "ground":
                if jump:
                    spring = any(self.seg.row==r and abs(self.x-x)<=9 for r,x in st.d.get("springs",()))
                    self.vy = -238.0 if spring else -run.jump_v
                    if spring:
                        game.burst(self.x,self.y,10,(108,255,211))
                    self.state = "air"
                    self.air_start = self.y
                    self.take_y = self.y
                    self.air_jumps = 0
                    game.audio.play("jump")
                else:
                    conv = self.seg.conv * run.belt_mult
                    if conv and self.vx * conv < 0:          # walking against a belt: it grips you less
                        conv *= TUNE["belt_resist"]
                    nx = self.x + (self.vx + conv) * dt
                    if run.n("warp") > 0 and ((nx < 5 and d < 0) or (nx > self.stage.width - 5 and d > 0)):
                        tx = self.stage.width - 7.0 if nx < 5 else 7.0              # SIDE WARP: out one edge, in the other
                        wseg = st.seg_at(self.seg.row, tx)
                        if wseg is not None and wseg.alive:
                            run.up["warp"] -= 1
                            game.burst(self.x, self.y - 6, 10, (255, 160, 255))
                            self.seg, self.x = wseg, tx
                            self.y = wseg.y_at(tx)
                            game.burst(self.x, self.y - 6, 10, (255, 160, 255))
                            game.popup(self.x, self.y - 26, "WARP!", (255, 160, 255))
                            game.audio.play("jump")
                            nx = tx
                    self.x = max(5.0, min(self.stage.width - 5.0, nx))
                    if self.x < self.seg.x1 or self.x > self.seg.x2:
                        nb = st.neighbor(self.seg, self.x, self.y)
                        if nb:
                            self.seg = nb
                            self.y = nb.y_at(self.x)
                        else:
                            self.vx += self.seg.conv
                            self._fall()
                    else:
                        self.y = self.seg.y_at(self.x)
        elif self.state == "air":
            if d:
                self.face = d
                self.vx = d * run.speed * 0.85 * run.air
            else:
                self.vx *= max(0.0, 1 - 3 * dt)
            if jump and self.air_jumps < run.n("djump"):
                self.air_jumps += 1
                self.vy = -run.jump_v * 0.65
                self.air_start = min(self.air_start, self.y)
                game.audio.play("jump")
                game.burst(self.x, self.y, 6, (190, 120, 250))
            prev = self.y
            self.vy += G * dt
            self.y += self.vy * dt
            self.x = max(5.0, min(self.stage.width - 5.0, self.x + self.vx * dt))
            if self.vy > 0:
                seg, sy = st.landing(self.x, prev, self.y)
                if seg:
                    self.y, self.seg = sy, seg
                    if sy - self.air_start > 46:
                        if run.n("fallguard") > 0:                  # FALL GUARD soaks up the landing
                            run.up["fallguard"] -= 1
                            game.burst(self.x, self.y - 4, 12, (180, 230, 140))
                            game.popup(self.x, self.y - 26, "SAFE!", (180, 230, 140))
                            game.audio.play("shield")
                        else:
                            game.kill_player("SPLAT", self)
                            return
                    self.state = "ground"
                    self.vy = 0
                    game.audio.play("land")
            if self.y > self.stage.height + 30:
                game.kill_player("FELL", self)
        elif self.state == "climb":
            l = self.ladder
            dy = (1 if down else 0) - (1 if up else 0)
            self.y += dy * run.climb * dt
            if dy:
                self.anim += dt * 10
                self.step_t -= dt
                if self.step_t <= 0:
                    self.step_t = 0.12
                    game.audio.play("climb")
            if d:       # step off sideways whenever you're level with any floor
                for s2 in st.segs:
                    if s2.alive and s2.x1 <= self.x <= s2.x2 and abs(s2.y_at(self.x) - self.y) <= 6:
                        # pushing into the ladder's own end (up at the bottom, down at the top) means "climb", not "step off"
                        if (s2 is l.seg_bot and up and not down) or (s2 is l.seg_top and down and not up):
                            continue
                        self.face = d
                        self._leave(s2, s2.y_at(self.x), "up" if up else "down" if down else None)
                        return
            if self.y <= l.y_top:
                self._leave(l.seg_top, l.y_top, "up")
            elif self.y >= l.y_bot:
                self._leave(l.seg_bot, l.y_bot, "down")

    def _grab(self, l, y):
        self.state = "climb"
        self.ladder = l
        self.x = float(l.x)
        self.y = y
        self.vx = 0

    def _leave(self, seg, y, lock=None):
        self.state = "ground"
        self.seg = seg
        self.y = y
        self.ladder = None
        self.no_grab = lock

    def sprite(self, hero):
        if self.state == "climb":
            img = hero["climb"][int(self.anim) % 2]
        elif self.state == "air":
            img = hero["jump"]
        elif abs(self.vx) > 8 and self.state == "ground":
            img = hero["walk"][int(self.anim) % 2]
        else:
            img = hero["idle"]
        if self.face < 0 and self.state != "climb":
            img = pygame.transform.flip(img, True, False)
        return img


class Gear:
    """kind: roll (rolls along girders), bounce (hops along), bomb (falls from the sky after a warning)."""

    def __init__(self, x, y, kind, speed, dir_=1):
        self.x, self.y = float(x), float(y)    # y = centre
        self.kind = kind
        self.speed = speed
        self.dir = dir_
        self.state = "roll" if kind == "roll" else "fall"
        self.seg = None
        self.vy = 0.0
        self.vx = dir_ * speed * (0.8 if kind == "bounce" else 0.0)
        self.row = -1
        self.ladder = None
        self.rot = 0.0
        self.scored = False
        self.cool = 0.0
        self.dead = False
        self.warn = self.boom = 0.0
        self.target_row = None
        self.floor_y = 0.0
        if kind == "bounce":
            self.vy = -70.0
        if kind == "bomb":
            self.state = "warn"

    def update(self, game, dt):
        st = game.stage
        self.rot += dt * 14
        self.cool -= dt
        if self.kind == "bomb":
            self.update_bomb(game, dt)
            return
        if self.state == "roll":
            seg = self.seg
            if seg is None:
                self.seg, _ = st.landing(self.x, self.y + 1, self.y + 16)
                if self.seg is None:
                    self.state = "fall"
                    return
                seg = self.seg
            if not seg.alive:
                self.state = "fall"
                self.vx = self.dir * self.speed * 0.6
                self.vy = 0
                self.row = seg.row
                self.seg = None
                return
            if seg.downhill:
                self.dir = seg.downhill
            drag = .38 if "honey" in st.d and st.sticky(seg.row,self.x) else 1.0
            self.x += (self.dir * self.speed * drag + seg.conv) * dt
            if seg.mover:
                self.x += seg.dx
            if self.x < seg.x1 or self.x > seg.x2:
                nb = st.neighbor(seg, self.x, self.y + 5)
                if nb:
                    self.seg = seg = nb
                else:
                    self.state = "fall"
                    self.vx = self.dir * self.speed * 0.6
                    self.vy = 0
                    self.row = seg.row
                    self.seg = None
                    return
            self.y = seg.y_at(self.x) - 5
            if self.cool <= 0:
                for l in st.ladders:
                    if l.row_top == seg.row and abs(self.x - l.x) < 2.0:
                        self.cool = 0.8
                        if random.random() < game.ladder_chance:
                            self.state = "ladder"
                            self.ladder = l
                            self.x = float(l.x)
                        break
        elif self.state == "ladder":
            l = self.ladder
            self.y += 46 * dt
            if self.y + 5 >= l.y_bot:
                self.seg = l.seg_bot
                self.row = self.seg.row
                self.state = "roll"
                self.dir = self.seg.downhill or -self.dir
                self.y = l.y_bot - 5
        else:  # fall / bounce
            prev = self.y + 5
            self.vy += G * 0.8 * dt
            self.y += self.vy * dt
            self.x += self.vx * dt
            if self.vy > 0:
                seg, sy = st.landing(self.x, prev, self.y + 5)
                if seg:
                    if self.kind == "roll":
                        self.state = "roll"
                        self.seg = seg
                        self.dir = seg.downhill or -self.dir
                        self.y = sy - 5
                        self.row = seg.row
                    else:
                        self.y = sy - 5
                        self.vy = -150.0
                        if seg.row != self.row and self.row != -1:
                            self.dir = -self.dir
                        self.row = seg.row
                        self.vx = self.dir * self.speed * 0.9
        if self.y > st.height + 20 or self.x < -12 or self.x > st.width + 12:
            self.dead = True

    def update_bomb(self, game, dt):
        st = game.stage
        if self.state == "warn":
            self.warn -= dt
            if self.warn <= 0:
                self.state = "fall"
                self.vy = 0.0
        elif self.state == "fall":
            prev = self.y + 5
            self.vy += G * 0.9 * dt
            self.y += self.vy * dt
            seg, sy = st.landing(self.x, prev, self.y + 5, self.target_row)
            if seg:
                self.y = sy - 5
                self.state = "boom"
                self.boom = 0.3
                game.audio.play("hit")
                game.burst(self.x, self.y, 14, (255, 190, 60), 80)
            elif self.y > st.height + 20:
                self.dead = True
        else:
            self.boom -= dt
            if self.boom <= 0:
                self.dead = True


class Spark:
    def __init__(self, stage, row, x, speed):
        self.stage = stage
        self.seg = stage.seg_at(row, x)
        self.x = float(x)
        self.y = self.seg.y_at(x)
        self.dir = random.choice((-1, 1))
        self.speed = speed
        self.state = "walk"
        self.cool = random.uniform(0.5, 1.5)
        self.turn_t = random.uniform(1.5, 3)
        self.ladder = None
        self.target = None
        self.up = False
        self.anim = random.random() * 4
        self.dead = False

    def update(self, game, dt):
        self.anim += dt * 8
        self.cool -= dt
        p = game.target(self.x)
        if self.state == "walk":
            seg = self.seg
            if not seg.alive:
                self.dead = True
                game.burst(self.x, self.y - 6, 8, (255, 140, 40))
                return
            self.turn_t -= dt
            if self.turn_t <= 0:
                self.turn_t = random.uniform(1.5, 3.5)
                if random.random() < 0.6:
                    self.dir = 1 if p.x > self.x else -1
                else:
                    self.dir = -self.dir
            self.x += self.dir * self.speed * dt
            if seg.mover:
                self.x += seg.dx
            if self.x < seg.x1 or self.x > seg.x2:
                nb = self.stage.neighbor(seg, self.x, self.y)
                if nb:
                    self.seg = seg = nb
                else:
                    self.x = max(seg.x1 + 1, min(seg.x2 - 1, self.x))
                    self.dir = -self.dir
            self.y = seg.y_at(self.x)
            if self.cool <= 0:
                for l in self.stage.ladders:
                    if abs(self.x - l.x) < 1.6:
                        goes_up = l.row_bot == seg.row
                        goes_down = l.row_top == seg.row
                        want_up = p.y < self.y - 12
                        want_down = p.y > self.y + 12
                        if (goes_up and want_up and random.random() < 0.7) or (goes_down and want_down and random.random() < 0.7) \
                                or ((goes_up or goes_down) and random.random() < 0.15):
                            self.state = "climb"
                            self.ladder = l
                            self.x = float(l.x)
                            if goes_up and not goes_down:
                                self.up = True
                            elif goes_down and not goes_up:
                                self.up = False
                            else:
                                self.up = want_up or not want_down
                            self.target = l.seg_top if self.up else l.seg_bot
                        self.cool = 1.2
                        break
        else:
            l = self.ladder
            self.y += (-1 if self.up else 1) * 24 * game.diff_speed * dt
            if (self.up and self.y <= l.y_top) or (not self.up and self.y >= l.y_bot):
                self.seg = self.target
                self.y = self.seg.y_at(self.x)
                self.state = "walk"
                self.cool = 1.5


class Boss:
    def __init__(self, seg, x, dir_=1):
        self.seg = seg
        self.x = x
        self.y = seg.y_at(x)
        self.dir = dir_
        self.pose = 0
        self.t = 0.0
        self.next = 2.0
        self.state = "idle"
        self.wind = 0.0
        self.queue = 0
        self.spin = 0.0
        self.arrive = 0.0

    def rect(self):
        return pygame.Rect(int(self.x - 10), int(self.y - 38), 20, 38)


# ----------------------------------------------------------------------------
#  The game
# ----------------------------------------------------------------------------
class Game:
    def __init__(self, headless=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.store = Store()
        try:
            self.audio = Audio()
        except Exception:
            self.audio = Audio.__new__(Audio)
            self.audio.ok = False
            self.audio.muted = False
        self.audio.muted = bool(self.store.settings["muted"])
        self.font = Font()
        self.screen = self.base_screen = pygame.Surface((W, H))
        self.world_canvas = pygame.Surface(LARGE_SIZE)
        self.overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        self.fullscreen = False
        dw, dh = (1280, 800)
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except Exception:
            pass
        sc = max(2, min(dw // W, (dh - 120) // H))
        self.win_size = (W * sc, H * sc)
        self.window = pygame.display.set_mode(self.win_size, pygame.RESIZABLE)
        self.crt = bool(self.store.settings["crt"])
        self._scan_cache = {}
        self.clock = pygame.time.Clock()
        self.inp = Input()
        self.heroes = [build_hero(), build_hero(HERO_PAL2)]
        self.hero = self.heroes[0]
        self.boss_img = [make_boss(i) for i in range(4)]
        self.boss_img_f = [pygame.transform.flip(i, True, False) for i in self.boss_img]
        self.bomb_img = make_bomb()
        self.boss_round = False
        self.gear_img = [make_gear(k) for k in range(4)]
        self.spark_img = [make_spark(0), make_spark(1)]
        self.hammer_sprites = [hammer_poses(hero, pal) for hero, pal in
                               zip(self.heroes, (HERO_PAL, HERO_PAL2))]
        self.hammer_pick = make_hammer_pickup()
        self.heads = [h["idle"].subsurface((0, 0, 12, 8)).copy() for h in self.heroes]
        self.head = self.heads[0]
        self.players = []
        icon = pygame.transform.scale(self.hero["idle"], (24, 32))
        pygame.display.set_icon(icon)
        self.stages = {}
        self.running = True
        self.scene = "title"
        self.t = 0.0
        self.menu = 0
        self.paused = False
        self.pmenu = 0
        self.particles = []
        self.popups = []
        self.run = None
        self.playlog = PlayLog()
        self.rlog = None
        self.log_runs = True
        self.now = time.monotonic
        self.stats = None
        self.stats_page = 0
        self.stats_scroll = 0
        self.attract = dict(gears=[], spawn=1.0, hy=0.0, hvy=0.0, air=False, beat=0.0)
        if self.store.settings["fullscreen"] and not headless:
            self.set_fullscreen(True)
        self.audio.music("title")

    # -- display --------------------------------------------------------------
    def set_fullscreen(self, on):
        self.fullscreen = on
        was_scaled = getattr(self, "gpu_scaled", False)
        self.gpu_scaled = False
        if on:
            # Draw into a small 2x surface and let the graphics chip do the final stretch to the screen.
            # Scaling to a full 1080p/4K window in software is far too slow for a Raspberry Pi (the game
            # slows down below 30 fps), and this makes the cost independent of the screen resolution.
            try:
                self.reset_video()          # an already-open window can't be switched to SCALED
                self.window = pygame.display.set_mode((W * 2, H * 2), pygame.FULLSCREEN | pygame.SCALED)
                self.gpu_scaled = True
            except pygame.error:
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            if was_scaled:
                self.reset_video()
            self.window = pygame.display.set_mode(self.win_size, pygame.RESIZABLE)
        self.store.settings["fullscreen"] = on
        self.store.save()

    def reset_video(self):
        pygame.display.quit()
        pygame.display.init()
        pygame.display.set_caption(TITLE)

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    def scanlines(self, dw, dh, sc):
        key = (dw, dh, sc)
        s = self._scan_cache.get(key)
        if s is None:
            s = pygame.Surface((dw, dh), pygame.SRCALPHA)
            thick = max(1, sc // 3)
            alpha = 90 if sc >= 3 else 60          # at 2x the lines are denser, so make them gentler
            for y in range(0, dh, sc):
                s.fill((0, 0, 0, alpha), (0, y + sc - thick, dw, thick))
            self._scan_cache = {key: s}
        return s

    def present(self):
        ww, wh = self.window.get_size()
        sc = min(ww / W, wh / H)
        sc = int(sc) if sc >= 1 else sc
        dw, dh = int(W * sc), int(H * sc)
        # Fit both world sizes to the same cabinet viewport. Scale the large
        # playfield directly to the display so its small sprites keep their detail.
        if self.screen is self.overlay:
            scaled = pygame.transform.scale(self.world_canvas, (dw, dh))
            scaled.blit(pygame.transform.scale(self.overlay, (dw, dh)), (0, 0))
        else:
            scaled = pygame.transform.scale(self.screen, (dw, dh))
        if self.crt and isinstance(sc, int) and sc >= (2 if getattr(self, "gpu_scaled", False) else 3):
            scaled.blit(self.scanlines(dw, dh, sc), (0, 0))
        if (dw, dh) != (ww, wh):
            self.window.fill((0, 0, 0))
        self.window.blit(scaled, ((ww - dw) // 2, (wh - dh) // 2))
        pygame.display.flip()

    # -- text -----------------------------------------------------------------
    def txt(self, s, x, y, color=(255, 255, 255), scale=1, center=False, right=False, shadow=(20, 10, 40)):
        self.font.draw(self.screen, s, x, y, color, scale, shadow, center, right)

    # -- particles / popups ---------------------------------------------------
    def burst(self, x, y, n, color, speed=60):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(0.3, 1.0) * speed
            self.particles.append([x, y, math.cos(a) * v, math.sin(a) * v - 20, random.uniform(0.3, 0.7), color])

    def popup(self, x, y, text, color=(255, 255, 255)):
        self.popups.append([x, y, text, 0.9, color])

    def update_fx(self, dt):
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 200 * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]
        for q in self.popups:
            q[1] -= 18 * dt
            q[3] -= dt
        self.popups = [q for q in self.popups if q[3] > 0]

    def draw_fx(self):
        for p in self.particles:
            self.screen.fill(p[5], (int(p[0]), int(p[1]), 2, 2))
        for q in self.popups:
            self.txt(q[2], q[0], q[1], q[4], center=True)

    # -- main loop --------------------------------------------------------------
    def main_loop(self):
        while self.running:
            dt = min(self.clock.tick(60) / 1000.0, 1 / 30)
            self.frame(dt, pygame.event.get())
        self.finish_log("closed")
        pygame.quit()

    def frame(self, dt, events):
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.WINDOWFOCUSLOST:
                if self.scene == "play" and getattr(self, "pstate", "") in ("run", "intro"):
                    self.paused = True
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                    self.toggle_fullscreen()
                elif e.key == pygame.K_m:
                    self.toggle_mute()
                elif e.key == pygame.K_F10:
                    self.toggle_crt()
                elif e.key == pygame.K_F9 and self.scene in ("title", "stats"):
                    self.toggle_stats()
        self.inp.start_confirms = self.scene != "play"
        self.inp.poll(events)
        if "pause" in self.inp.pressed and e_alt_return(events):
            self.inp.pressed.discard("pause")
            self.inp.pressed.discard("confirm")
        self.t += dt
        if self.rlog and self.scene == "play" and self.paused:
            self.rlog.add_pause(dt)
        getattr(self, "update_" + self.scene)(dt)
        if self.scene == "play":
            self.update_fx(dt)
        self.screen = self.base_screen
        getattr(self, "draw_" + self.scene)()
        if self.scene == "play" and self.paused:
            self.draw_pause()
        self.present()

    def toggle_mute(self):
        self.audio.set_muted(not self.audio.muted)
        self.store.settings["muted"] = self.audio.muted
        self.store.save()

    def toggle_crt(self):
        self.crt = not self.crt
        self.store.settings["crt"] = self.crt
        self.store.save()

    # ==========================================================================
    #  TITLE
    # ==========================================================================
    MENU = ["1 PLAYER", "2 PLAYER CO-OP", "HIGH SCORES", "CO-OP SCORES", "FULLSCREEN", "SOUND", "CRT LOOK", "QUIT"]

    def menu_label(self, i):
        m = self.MENU[i]
        if m == "FULLSCREEN":
            return "FULLSCREEN: " + ("ON" if self.fullscreen else "OFF")
        if m == "SOUND":
            return "SOUND: " + ("OFF" if self.audio.muted else "ON")
        if m == "CRT LOOK":
            return "CRT LOOK: " + ("ON" if self.crt else "OFF")
        return m

    def update_title(self, dt):
        p = self.inp.pressed
        if "up" in p:
            self.menu = (self.menu - 1) % len(self.MENU)
            self.audio.play("select")
        if "down" in p:
            self.menu = (self.menu + 1) % len(self.MENU)
            self.audio.play("select")
        if "confirm" in p:
            m = self.MENU[self.menu]
            self.audio.play("confirm")
            if m == "1 PLAYER":
                self.start_run()
            elif m == "2 PLAYER CO-OP":
                self.start_run(coop=True)
            elif m in ("HIGH SCORES", "CO-OP SCORES"):
                self.scene = "scores"
                self.scores_mode = "coop" if m == "CO-OP SCORES" else "solo"
                self.scores_t = 0
            elif m == "FULLSCREEN":
                self.toggle_fullscreen()
            elif m == "SOUND":
                self.toggle_mute()
            elif m == "CRT LOOK":
                self.toggle_crt()
            elif m == "QUIT":
                self.running = False
        # attract-mode scene
        a = self.attract
        a["beat"] += dt
        a["spawn"] -= dt
        if a["spawn"] <= 0:
            a["spawn"] = random.uniform(2.2, 3.4)
            a["gears"].append([62.0, 0.0])
        for g in a["gears"]:
            g[0] += 52 * dt
            g[1] += dt
        a["gears"] = [g for g in a["gears"] if g[0] < W + 10]
        hx = 164
        if not a["air"]:
            for g in a["gears"]:
                if 0 < hx - g[0] < 22:
                    a["air"] = True
                    a["hvy"] = -170.0
                    a["hy"] = 0.0
                    break
        else:
            a["hvy"] += G * dt
            a["hy"] += a["hvy"] * dt
            if a["hy"] >= 0:
                a["hy"] = 0
                a["air"] = False

    def draw_stars(self, t):
        rnd = random.Random(3)
        for i in range(60):
            x, y = rnd.randrange(W), rnd.randrange(0, 190)
            tw = (math.sin(t * 2 + i) + 1) / 2
            c = lerp_col((50, 40, 90), (255, 255, 255), tw)
            self.screen.set_at((x, y), c)

    def draw_logo(self, t):
        scr = self.screen
        words = (("WONKY", 22, (1, 5, -3, 4, -1)), ("KONG", 70, (3, -2, 5, -3)))
        sc = 6
        adv = 6 * sc
        for word, y, offs in words:
            total = len(word) * adv - sc
            x0 = (W - total) // 2
            for i, ch in enumerate(word):
                yy = y + offs[i] + int(math.sin(t * 2.6 + i * 0.9 + (3 if word == "KONG" else 0)) * 2.5)
                xx = x0 + i * adv
                for k in range(6, 0, -1):
                    scr.blit(self.font.glyph(ch, lerp_col((140, 40, 150), (50, 14, 84), k / 6), sc), (xx + k, yy + k))
                blk = self.font.glyph(ch, (12, 6, 24), sc)
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (1, -1), (-1, 1)):
                    scr.blit(blk, (xx + dx, yy + dy))
                scr.blit(self.font.glyph(ch, ((255, 244, 140), (255, 96, 30)), sc), (xx, yy))
        self.txt("THE CLIMBING ROGUELIKE", W // 2, 118, lerp_col((90, 220, 255), (255, 255, 255), (math.sin(t * 4) + 1) / 2), center=True)

    def draw_title(self):
        scr = self.screen
        for y in range(0, H, 4):
            scr.fill(lerp_col((8, 6, 30), (110, 40, 120), (y / H) ** 1.6), (0, y, W, 4))
        self.draw_stars(self.t)
        pygame.draw.circle(scr, (245, 236, 200), (190, 150), 9)
        pygame.draw.circle(scr, (60, 30, 100), (194, 147), 8)
        rnd = random.Random(11)
        x = 0
        while x < W:
            bw, bh = rnd.randrange(14, 26), rnd.randrange(24, 60)
            pygame.draw.rect(scr, (22, 12, 50), (x, 232 - bh, bw, bh))
            x += bw
        self.draw_logo(self.t)
        # menu
        for i in range(len(self.MENU)):
            sel = i == self.menu
            y = 134 + i * 10
            lbl = self.menu_label(i)
            col = (255, 240, 120) if sel else (170, 160, 210)
            if sel and int(self.t * 4) % 2 == 0:
                col = (255, 255, 255)
            self.txt(lbl, W // 2, y, col, center=True)
            if sel:
                self.txt(">", W // 2 - self.font.width(lbl) // 2 - 10, y, (255, 120, 60))
                self.txt("<", W // 2 + self.font.width(lbl) // 2 + 6, y, (255, 120, 60))
        # attract
        gy = 236
        pygame.draw.rect(scr, (205, 55, 75), (0, gy, W, 6))
        pygame.draw.rect(scr, (255, 140, 120), (0, gy, W, 1))
        for x in range(0, W, 8):
            for k in range(5):
                scr.set_at((x + k, gy + 1 + k), (120, 22, 44))
        pygame.draw.rect(scr, (80, 14, 36), (0, gy + 6, W, 20))
        beat = int(self.attract["beat"] * 3) % 3
        pose = (0, 1, 2)[beat]
        if int(self.attract["spawn"] * 10) % 7 == 0 and self.attract["spawn"] < 0.6:
            pose = 3
        b = self.boss_img[pose]
        scr.blit(b, (36 - b.get_width() // 2, gy - b.get_height() + 1))
        for g in self.attract["gears"]:
            img = self.gear_img[int(g[1] * 14) % 4]
            scr.blit(img, (int(g[0]) - 7, gy - 12))
        a = self.attract
        hero = self.hero["jump"] if a["air"] else self.hero["idle"]
        hero = pygame.transform.flip(hero, True, False)
        scr.blit(hero, (164 - 6, int(gy + a["hy"]) - 16))
        # marquee
        msg = "   ARROWS / D-PAD: MOVE & CLIMB    SPACE / Z / A: JUMP    2 PLAYER CO-OP: P1 WASD + SPACE, P2 ARROWS + R-CTRL (OR TWO PADS)    GRAB HAMMERS TO SMASH    REACH THE POWER CORE    PICK AN UPGRADE    HOW FAR CAN YOU GO?    F11: FULLSCREEN    M: MUTE   "
        w = self.font.width(msg)
        off = int(self.t * 40) % (w + W)
        self.txt(msg, W - off, 246, (255, 210, 120))
        self.txt("HI " + f"{self.store.hi:07d}", 4, 3, (255, 120, 120))
        self.txt("CO-OP " + f"{self.store.hi_for(True):07d}", 4, 12, (120, 220, 255))
        if self.inp.pad_connected:
            self.txt("PAD OK", W - 4, 3, (120, 255, 160), right=True)

    # ==========================================================================
    #  HIGH SCORES
    # ==========================================================================
    scores_t = 0.0
    scores_mode = "solo"

    def update_scores(self, dt):
        self.scores_t += dt
        p = self.inp.pressed
        if {"left", "right"} & p:
            self.scores_mode = "coop" if self.scores_mode == "solo" else "solo"
            self.audio.play("select")
        elif {"confirm", "back"} & p:
            self.audio.play("confirm")
            self.scene = "title"

    def draw_scores(self):
        scr = self.screen
        coop = self.scores_mode == "coop"
        for y in range(0, H, 4):
            scr.fill(lerp_col((8, 6, 30), (20, 40, 90) if coop else (60, 20, 80), y / H), (0, y, W, 4))
        self.draw_stars(self.t)
        self.txt("CO-OP HALL" if coop else "HALL OF FAME", W // 2, 14,
                 ((150, 240, 255), (60, 140, 255)) if coop else ((255, 244, 140), (255, 96, 30)),
                 2, center=True, shadow=(60, 14, 20))
        self.txt("2 PLAYER TEAM SCORES" if coop else "1 PLAYER SCORES", W // 2, 36, (255, 210, 120), center=True)
        if coop:
            self.txt("RANK  TEAM      SCORE  RND", W // 2, 50, (120, 220, 255), center=True)
        else:
            self.txt("RANK  NAME    SCORE  RND", W // 2, 50, (120, 220, 255), center=True)
        table = self.store.coop_scores if coop else self.store.scores
        for i, s in enumerate(table):
            y = 66 + i * 16
            col = lerp_col((255, 230, 90), (190, 170, 240), i / 9)
            if i == 0 and int(self.t * 3) % 2:
                col = (255, 255, 255)
            if coop:
                self.txt(f"{i + 1:>2}.", 14, y, col)
                self.txt(s["name"], 44, y, col)
                self.txt(f"{s['score']:07d}", 100, y, col)
                self.txt(f"{s['round']:>2}", 172, y, col)
            else:
                self.txt(f"{i + 1:>2}.", 24, y, col)
                self.txt(s["name"], 56, y, col)
                self.txt(f"{s['score']:07d}", 96, y, col)
                self.txt(f"{s['round']:>2}", 176, y, col)
        self.txt("< LEFT / RIGHT: OTHER TABLE >", W // 2, 226, (150, 140, 200), center=True)
        self.txt("PRESS ANY BUTTON", W // 2, 238, (255, 255, 255) if int(self.t * 2) % 2 else (130, 120, 170), center=True)

    # ==========================================================================
    #  PLAY LOG + HIDDEN STATS PAGE  (F9 on the title screen)
    # ==========================================================================
    def finish_log(self, why):
        if self.rlog and not self.rlog.done and self.run is not None:
            rec = self.rlog.finish(why)
            if rec:
                self.playlog.add(rec)

    def toggle_stats(self):
        self.audio.play("select")
        if self.scene == "stats":
            self.scene = "title"
            return
        self.playlog.save()                     # also refreshes play_stats.txt
        self.stats = analyse(self.playlog.runs)
        self.stats_page = 0
        self.stats_scroll = 0
        self.scene = "stats"

    def update_stats(self, dt):
        p = self.inp.pressed
        if "left" in p:
            self.stats_page = (self.stats_page - 1) % 3
            self.stats_scroll = 0
            self.audio.play("select")
        if "right" in p:
            self.stats_page = (self.stats_page + 1) % 3
            self.stats_scroll = 0
            self.audio.play("select")
        if "up" in p:
            self.stats_scroll = max(0, self.stats_scroll - 1)
        if "down" in p:
            self.stats_scroll += 1
        if {"confirm", "back", "pause"} & p:
            self.audio.play("confirm")
            self.scene = "title"

    def draw_stats(self):
        scr = self.screen
        for y in range(0, H, 4):
            scr.fill(lerp_col((6, 10, 24), (14, 30, 50), y / H), (0, y, W, 4))
        A = self.stats
        titles = ["SUMMARY", "LEVELS", "RECENT RUNS"]
        self.txt("PLAY STATS - " + titles[self.stats_page], W // 2, 8, (255, 230, 120), center=True)
        if not A:
            self.txt("NO RUNS RECORDED YET", W // 2, 110, (200, 200, 220), center=True)
            self.txt("PLAY A RUN FIRST", W // 2, 124, (150, 150, 180), center=True)
        elif self.stats_page == 0:
            kill = A["kill"]
            tot = sum(v for _, v in kill) or 1
            last = A["last"]
            rows = [
                ("RUNS", "%d  (%d CO-OP)" % (A["n"], A["coop"])),
                ("AVG RUN TIME", fmt_time(A["wall_avg"])),
                ("MEDIAN", fmt_time(A["wall_med"])),
                ("SHORTEST / LONGEST", "%s / %s" % (fmt_time(A["wall_min"]), fmt_time(A["wall_max"]))),
                ("IN LEVELS (AVG)", fmt_time(A["play_avg"])),
                ("UPGRADE SCREENS", fmt_time(A["upg_avg"])),
                ("PAUSED (AVG)", fmt_time(A["pause_avg"])),
                ("AVG ROUNDS / BEST", "%.1f / %d" % (A["rounds_avg"], A["rounds_best"])),
                ("AVG SCORE", "{:,}".format(int(A["score_avg"]))),
                ("BEST SCORE", "{:,}".format(A["score_best"])),
                ("LEVELS WON", "%.0f%% OF %d" % (A["win_pct"], A["tries"])),
            ]
            y = 26
            for k, v in rows:
                self.txt(k, 10, y, (150, 170, 210))
                self.txt(v, W - 10, y, (255, 255, 255), right=True)
                y += 12
            self.txt("KILLED BY", 10, y + 4, (150, 170, 210))
            self.txt("  ".join("%s %d%%" % (k.upper(), 100 * v // tot) for k, v in kill[:3]), 10, y + 16, (255, 190, 140))
            self.txt("LAST RUN  %s  ROUND %d  %s" % (fmt_time(last["wall"]), last["rounds"], "{:,}".format(last["score"])),
                     10, y + 34, (140, 255, 170))
            self.txt("BALANCE V%d" % A["bal"], 10, y + 48, (110, 120, 150))
        elif self.stats_page == 1:
            self.txt("LEVEL        TRIES WON% KILLER", 8, 24, (150, 170, 210))
            items = sorted(A["levels"].items(), key=lambda kv: kv[1]["clears"] / max(1, kv[1]["tries"]))
            vis = 17
            self.stats_scroll = min(self.stats_scroll, max(0, len(items) - vis))
            for i, (name, d) in enumerate(items[self.stats_scroll:self.stats_scroll + vis]):
                y = 36 + i * 11
                pct = 100.0 * d["clears"] / d["tries"]
                col = (255, 120, 120) if pct < 25 else (255, 230, 120) if pct < 55 else (140, 255, 170)
                top = d["cause"].most_common(1)
                self.txt(name[:11], 8, y, (255, 255, 255))
                self.txt("%d" % d["tries"], 118, y, (200, 200, 220), right=True)
                self.txt("%.0f" % pct, 148, y, col, right=True)
                self.txt(top[0][0].upper()[:6] if top else "-", 158, y, (255, 190, 140))
            if len(items) > vis:
                self.txt("UP/DOWN: SCROLL", W // 2, 228, (110, 120, 150), center=True)
        else:
            self.txt("TIME  RND  SCORE    ENDED", 8, 24, (150, 170, 210))
            for i, r in enumerate(A["recent"]):
                y = 36 + i * 12
                self.txt(fmt_time(r["wall"]) + ("*" if r.get("coop") else ""), 8, y, (255, 255, 255))
                self.txt("%d" % r["rounds"], 58, y, (140, 255, 170))
                self.txt("{:,}".format(r["score"]), 82, y, (255, 230, 120))
                self.txt(r.get("end", "")[:6].upper(), 150, y, (150, 160, 190))
            self.txt("* = CO-OP", 8, 214, (110, 120, 150))
        self.txt("< LEFT / RIGHT >   ANY BUTTON: EXIT", W // 2, 240, (150, 140, 200), center=True)

    # ==========================================================================
    #  RUN CONTROL
    # ==========================================================================
    def start_run(self, coop=False):
        self.run = Run(coop)
        self.rlog = RunTracker(self, coop) if self.log_runs else None
        self.load_stage()

    def player_input(self, idx):
        if self.run.coop:
            return self.inp.held_p[idx], self.inp.pressed_p[idx]
        return self.inp.held, self.inp.pressed

    def alive_players(self):
        return [p for p in self.players if p.state not in ("dead", "done")]   # "done" = at the core, waiting

    @property
    def player(self):
        al = self.alive_players()
        return al[0] if al else self.players[0]

    def target(self, x):
        pool = self.alive_players() or self.players
        return min(pool, key=lambda p: abs(p.x - x))

    def get_stage(self, idx):
        if idx not in self.stages:
            self.stages[idx] = Stage(idx)
        return self.stages[idx]

    def load_stage(self):
        run = self.run
        self.stage = st = self.get_stage(run.level)
        st.reset()
        r = run.round
        self.boss_round = (r % 3 == 2)
        T = TUNE
        self.diff_speed = min(T["gear_cap"], 1 + T["gear_ramp"] * r) * run.slow
        self.throw_interval = max(T["throw_min"], T["throw_start"] - T["throw_ramp"] * r) * (T["boss_throw"] if self.boss_round else 1.0)
        self.ladder_chance = min(T["ladder_cap"], T["ladder0"] + T["ladder_ramp"] * r)
        self.double_chance = 0.0 if r < T["double_start"] else min(T["double_cap"], T["double_ramp"] * (r - T["double_start"] + 1))
        if self.boss_round:
            self.double_chance = max(self.double_chance, T["boss_double"])
        self.bonus = int(round(max(T["bonus_min"], T["bonus0"] - T["bonus_ramp"] * r) / 100.0)) * 100
        ez = LEVEL_EASE.get(st.name, st.d.get("ease", 1.0))
        self.diff_speed *= 0.5 + 0.5 * ez
        self.throw_interval /= ez
        self.bonus_start = self.bonus
        self.bonus_acc = 0.0
        if run.fx_round != r:               # spend the "next round" items once, on the first try of a round
            run.fx_round = r
            for pr in run.profiles:
                pr.fx = {}
                if pr.lives <= 0:
                    continue
                if pr.n("grace"):
                    pr.fx["grace"] = min(5.0, 3.0 * pr.n("grace"))
                    pr.up["grace"] = 0
                if pr.n("headstart") and not pr.n("nohammer"):
                    pr.fx["hammer"] = True
                    pr.up["headstart"] -= 1
                if pr.n("nobomb"):
                    pr.fx["nobomb"] = True
                    pr.up["nobomb"] -= 1
        self.no_bombs = any(pr.fx.get("nobomb") for pr in run.profiles if pr.lives > 0)
        self.players = []
        for pr in run.profiles:
            if pr.lives > 0:
                off = 16 * pr.idx * (1 if st.spawn < st.width / 2 else -1)
                pl = Player(st, pr, pr.idx, st.spawn + off)
                if pr.fx.get("grace"):
                    pl.invuln = pr.fx["grace"] + 2.4        # the intro doesn't count against it
                if pr.fx.get("hammer"):
                    pl.hammer = pr.hammer_time
                self.players.append(pl)
        self.run_t = 0.0
        self.gears, self.sparks = [], []
        n_sparks = min(T["spark_max"], st.spark_base + r // T["spark_every"] + st.extra_sparks)
        n_sparks = max(1, min(n_sparks - (1 if ez < 0.8 else 0), len(st.d["sparks"])))
        for row, x in st.d["sparks"][:n_sparks]:
            self.sparks.append(Spark(st, row, x, (T["spark_speed0"] + T["spark_ramp"] * r) * run.slow * (0.5 + 0.5 * ez)))
        brow, bx = st.d["boss"]
        self.boss = Boss(st.seg_at(brow, bx), bx, st.bdir)
        self.boss.next = 2.8
        if r % 3 != 0:                       # the Wonk followed you here
            self.boss.arrive = 0.7
        crow, cx = st.d["core"]
        cseg = st.seg_at(crow, cx)
        self.core = [cx, cseg.y_at(cx) - 10]
        self.level_key = st.place_key()
        self.lock_notice = 0
        self.hammers = []
        for row, x in st.d["hammers"][: run.hammer_count]:
            seg = st.seg_at(row, x)
            self.hammers.append([x, seg.y_at(x) - 6])
        self.particles, self.popups = [], []
        self.liquid = LIQUIDS.get(st.d.get("liquid"))
        self.liq_y = self.stage.height + 6.0
        self.liq_t = 0.0
        self.pstate = "intro"
        self.st_t = 2.4
        self.scene = "play"
        self.paused = False
        self.pmenu = 0
        self.tally = 0
        self.core_t = 0.0
        self.audio.music(None)
        if self.rlog:
            self.rlog.begin_attempt(st.name, run.round, self.boss_round)

    # ==========================================================================
    #  PLAY
    # ==========================================================================
    def add_score(self, n, x=None, y=None, color=(255, 255, 255), pl=None):
        pr = pl.prof if pl is not None else self.run.profiles[0]
        n = int(n * pr.score_mult)
        pr.score += n
        if x is not None:
            self.popup(x, y, str(n), color)
        self.check_1up(pr)

    def check_1up(self, pr):
        if pr.score >= pr.next_life:
            pr.next_life += TUNE["life_every"]
            pr.lives += 1
            self.audio.play("oneup")
            self.popup(self.stage.width // 2, 40, ("P%d " % (pr.idx + 1) if self.run.coop else "") + "1UP!", (120, 255, 120))

    def kill_player(self, why="", p=None):
        p = p or self.player
        if p.state in ("dead", "done") or self.pstate != "run":
            return
        p.state = "dead"
        p.dead_t = 0.0
        p.vy = -150.0
        self.death_why = why
        self.death_cause = getattr(self, "last_hit", "hit") if why == "HIT" else why.lower()
        self.audio.play("die")
        self.burst(p.x, p.y - 8, 14, (255, 200, 80), 90)
        p.prof.lives -= 1
        if any(q.state != "dead" for q in self.players):
            # Their partner is still playing or waiting at the core, so this player jumps back in
            # (if they have a life left) instead of the level restarting.
            word = "DOWN!" if p.prof.lives > 0 else "OUT!"
            self.popup(max(24, min(self.stage.width - 24, p.x)), max(40, p.y - 30), "P%d %s" % (p.idx + 1, word), (255, 110, 110))
            self.check_clear()
        else:
            self.pstate = "dying"
            self.st_t = 2.2
            self.audio.music(None)
            if self.rlog:
                self.rlog.end_attempt("death", self.death_cause, len(self.players))

    def respawn_player(self, p):
        """Put a downed co-op player back at the bottom of the level that is still being played."""
        st = self.stage
        sx = st.spawn + 16 * p.idx * (1 if st.spawn < st.width / 2 else -1)
        new = Player(st, p.prof, p.idx, sx)
        new.invuln = 2.5
        new.shield = 0                          # bubble shields are handed out once per attempt
        self.players[self.players.index(p)] = new
        self.gears = [g for g in self.gears if math.hypot(g.x - new.x, g.y - new.y) > 40]
        if self.liquid:                         # or they would come back underwater
            self.liq_y = st.height + 6.0
            self.liq_t = 0.0
        self.bonus = max(self.bonus, self.bonus_start // 2)     # or a time-out would kill them again at once
        self.audio.play("pickup")
        self.burst(new.x, new.y - 8, 12, self.PCOL[p.idx], 70)

    def check_clear(self):
        """The level is won once everybody who still has a life is standing at the core."""
        done = [q for q in self.players if q.state == "done"]
        if not done or any(q.state != "done" and q.prof.lives > 0 for q in self.players):
            return
        self.pstate = "clear"
        if self.rlog:
            self.rlog.end_attempt("clear", "", sum(1 for z in self.players if z.state == "dead"))
        self.st_t = 0.0
        self.core_t = 0.0
        self.audio.music(None)
        self.audio.play("core")
        self.burst(self.core[0], self.core[1], 30, (255, 240, 120), 110)
        for g in self.gears:
            self.burst(g.x, g.y, 4, (200, 200, 220))
        for s in self.sparks:
            self.burst(s.x, s.y - 6, 4, (255, 120, 40))
        self.gears, self.sparks = [], []
        self.boss.spin = 0.0

    def hit_player(self, p):
        if p.invuln > 0:
            return False
        if p.prof.luck > 0 and random.random() < p.prof.luck:      # LUCKY CHARM: it just missed
            p.invuln = 0.6
            self.popup(p.x, p.y - 26, "LUCKY!", (120, 235, 120))
            self.burst(p.x, p.y - 8, 8, (120, 235, 120), 60)
            return False
        if p.shield > 0:
            p.shield -= 1
            p.invuln = 1.6
            self.audio.play("shield")
            self.burst(p.x, p.y - 8, 12, (90, 230, 240), 80)
            self.popup(p.x, p.y - 26, "BLOCKED", (90, 230, 240))
            return True
        self.kill_player("HIT", p)
        return True

    def spawn_gear(self):
        b, st = self.boss, self.stage
        kinds = [k for k in st.attacks if not (self.no_bombs and k == "bomb")] or ["roll"]
        kind = random.choice(kinds)
        if kind == "bomb":
            self.spawn_bomb()
            return
        sp = (44 if kind == "roll" else 50) * self.diff_speed * st.d.get("gear_speed", 1.0)
        x = b.x + b.dir * 22
        if kind == "roll":
            g = Gear(x, b.seg.y_at(x) - 5, "roll", sp, b.dir)
            g.seg, g.row = b.seg, b.seg.row
        else:
            g = Gear(x, b.seg.y_at(x) - 18, "bounce", sp, b.dir)
            g.row = b.seg.row
            g.vy = -80
        self.gears.append(g)
        self.audio.play("throw")

    def spawn_bomb(self):
        p, st = random.choice(self.alive_players() or self.players), self.stage
        row = p.ladder.row_bot if (p.state == "climb" and p.ladder) else p.seg.row
        seg, x = None, p.x
        for _ in range(8):
            x = max(12.0, min(self.stage.width - 12.0, p.x + random.uniform(-36, 36)))
            seg = st.seg_at(row, x)
            if seg and seg.alive:
                break
            seg = None
        if seg is None:
            seg, x = p.seg, p.x
        sy = seg.y_at(x)
        g = Gear(x, max(30.0, sy - 90), "bomb", 0, 1)
        g.warn = max(0.55, 0.95 - 0.03 * self.run.round)
        g.target_row = seg.row
        g.floor_y = sy
        self.gears.append(g)
        self.audio.play("warn")

    def update_play(self, dt):
        inp = self.inp
        if self.paused:
            self.update_pause()
            return
        if "pause" in inp.pressed and self.pstate in ("run", "intro"):
            self.paused = True
            self.pmenu = 0
            self.audio.play("select")
            return
        st = self.pstate
        b = self.boss
        if st == "intro":
            self.st_t -= dt
            if b.arrive > 0:
                b.arrive -= dt
                b.pose = 3
                if b.arrive <= 0:
                    self.audio.play("stomp")
                    self.burst(b.x, b.y, 12, (220, 200, 255), 70)
            else:
                b.pose = 1 if int(self.t * 4) % 2 else 2
            if self.st_t <= 0:
                self.pstate = "run"
                if self.rlog:
                    self.rlog.mark_run()
                self.audio.music("s5" if self.boss_round else self.stage.music)
            return
        if st == "run":
            self.run_t += dt
            self.bonus_acc += dt * self.run.timer_mult * H / self.stage.height
            if self.bonus_acc >= 1.6:
                self.bonus_acc -= 1.6
                self.bonus = max(0, self.bonus - 100)
                if 0 < self.bonus <= 800 and self.bonus % 200 == 0:
                    self.audio.play("warn")
                if self.bonus == 0:
                    for q in self.alive_players():
                        self.kill_player("TIME", q)
            occ = {q.seg for q in self.alive_players() if q.state == "ground"}
            for seg in self.stage.update(dt, occ):
                self.audio.play("stomp")
                self.burst((seg.x1 + seg.x2) / 2, seg.y_at((seg.x1 + seg.x2) / 2), 16, (214, 186, 140), 70)
            for q in self.players:
                if q.state == "dead":
                    q.dead_t += dt
                    q.vy += G * dt
                    q.y += q.vy * dt
                    if q.dead_t >= 2.0 and q.prof.lives > 0:
                        self.respawn_player(q)
                elif q.state != "done":
                    q.update(self, dt)
            self.update_boss(dt)
            if self.pstate != "run":
                return
            for g in self.gears:
                g.update(self, dt)
                for q in self.alive_players():
                    if not g.dead:
                        self.check_gear(g, q)
            for s in self.sparks:
                s.update(self, dt)
                for q in self.alive_players():
                    if not s.dead:
                        self.check_spark(s, q)
            self.gears = [g for g in self.gears if not g.dead]
            self.sparks = [s for s in self.sparks if not s.dead]
            self.update_liquid(dt)
            if self.pstate != "run":
                return
            for q in self.alive_players():
                if q.y <= b.y + 3 and q.rect().colliderect(b.rect()):      # harmless from below
                    self.last_hit = "boss"
                    self.hit_player(q)
            for q in self.alive_players():
                for h in self.hammers[:]:
                    if q.prof.n("nohammer"):
                        continue
                    if abs(h[0] - q.x) < 8 and abs(h[1] - (q.y - 6)) < 10 and q.hammer <= 0 and q.state != "climb":
                        self.hammers.remove(h)
                        q.hammer = q.prof.hammer_time
                        q.swing = 0
                        self.audio.play("pickup")
                        self.burst(h[0], h[1], 10, (255, 230, 90))
                        self.popup(q.x, q.y - 28, "HAMMER!", (255, 230, 90))
            # Pick up the shared key before checking either player's core contact.
            if self.level_key:
                kx, ky = self.level_key
                if any(abs(q.x-kx)<12 and abs(q.y-8-ky)<11 for q in self.alive_players()):
                    self.level_key = None
                    self.audio.play("pickup")
                    self.burst(kx, ky, 16, (255, 222, 58))
                    self.burst(*self.core, 16, (255, 242, 100))
                    self.popup(kx, ky-12, "UNLOCKED!", (255, 244, 120))
            for q in self.alive_players():
                if abs(q.x - self.core[0]) < 9 and abs((q.y - 8) - self.core[1]) < 12:
                    if self.level_key:
                        if self.run_t >= self.lock_notice:
                            self.popup(self.core[0], self.core[1]-10, "NEED KEY!", (255, 108, 98))
                            self.audio.play("warn")
                            self.lock_notice = self.run_t + 2
                        continue
                    if not any(z.state == "done" for z in self.players):
                        self.winner = q          # first one up gets the time bonus
                    q.state = "done"
                    q.vx = q.vy = 0.0
                    q.hammer = 0.0
                    self.audio.play("pickup")
                    self.check_clear()
                    if self.pstate != "run":
                        break
            return
        if st == "dying":
            for q in self.players:
                if q.state == "dead":
                    q.dead_t += dt
                    q.vy += G * dt
                    q.y += q.vy * dt
            self.st_t -= dt
            if self.st_t <= 0:
                if all(pr.lives <= 0 for pr in self.run.profiles):
                    self.finish_log("gameover")
                    self.scene = "gameover"
                    self.go_t = 0.0
                    self.audio.play("over")
                else:
                    self.load_stage()
            return
        if st == "clear":
            for q in self.players:
                if q.state == "dead":
                    q.dead_t += dt
                    q.vy += G * dt
                    q.y += q.vy * dt
            self.core_t += dt
            b.spin += dt
            if self.core_t < 2.0:
                if self.boss_round and random.random() < 0.4:
                    self.burst(b.x, b.y - 20, 2, (255, 240, 120), 50)
                return
            if self.bonus > 0:            # bonus tally goes to whoever grabbed the core
                take = min(self.bonus, 100)
                self.bonus -= take
                self.add_score(take, pl=getattr(self, "winner", None))
                self.audio.play("tick")
            else:
                self.tally += 1
                if self.tally == 1:
                    self.audio.play("clear")
                if self.tally > 70:
                    self.finish_stage()

    def update_liquid(self, dt):
        lq = self.liquid
        if not lq:
            return
        self.liq_t += dt
        if self.liq_t > lq["delay"]:
            self.liq_y = max(lq["cap"], self.liq_y - lq["speed"] * min(1.6, 1 + 0.03 * self.run.round) * dt)
        # Never submerge a required pickup. The hazard resumes on collection.
        if self.level_key:
            self.liq_y = max(self.liq_y, self.level_key[1] + 18)
        y = self.liq_y
        for p in self.alive_players():
            if p.y - 2 > y:
                self.kill_player(lq["why"], p)
        for g in self.gears:
            if g.kind != "bomb" and not g.dead and g.y + 4 > y:
                g.dead = True
                self.burst(g.x, y, 5, lq["glow"], 50)
        for s in self.sparks:
            if not s.dead and s.y - 4 > y:
                s.dead = True
                self.burst(s.x, y, 6, lq["glow"], 50)
        self.hammers = [h for h in self.hammers if h[1] < y]

    def draw_liquid(self):
        width, height = self.stage.width, self.stage.height
        lq = self.liquid
        y = int(self.liq_y)
        scr = self.screen
        if self.pstate == "run" and self.liq_t < lq["delay"] + 1.5 and int(self.t * 4) % 2 == 0:
            self.txt(lq["label"], width // 2, height // 2, lq["glow"], center=True)
        if y >= height:
            return
        for i in range(10):                      # glow above the surface
            a = int(70 * (1 - i / 10) ** 2)
            glow = pygame.Surface((width, 1), pygame.SRCALPHA)
            glow.fill((*lq["glow"], a))
            scr.blit(glow, (0, y - 1 - i))
        for x in range(0, width, 2):
            top = y + int(2.2 * math.sin(x * 0.12 + self.t * 3.0))
            scr.fill(lq["top"], (x, top, 2, 2))
            scr.fill(lq["mid"], (x, top + 2, 2, 3))
        for i, c in enumerate(lq["bands"]):
            y0 = y + 5 + i * 14
            scr.fill(c, (0, y0, width, (height - y0) if i == len(lq["bands"]) - 1 else 14))
        depth = max(10, height - y - 10)
        for i in range(7):                       # bubbles
            by = height - int((self.t * (16 + i * 3) + i * 37) % depth)
            if by > y + 8:
                bx = (i * 61 + 13) % width + int(math.sin(self.t * 2 + i) * 3)
                pygame.draw.circle(scr, lq["top"], (bx, by), 1 + i % 2, 1)

    def finish_stage(self):
        if self.boss_round:
            self.start_upgrade()          # the Wonk is down: pick an upgrade
        else:
            self.run.advance()            # he's still on your tail: next level
            self.load_stage()

    def update_boss(self, dt):
        b = self.boss
        if b.state == "idle":
            b.t += dt
            b.pose = 1 if int(b.t * 3.3) % 2 == 0 else 2
            if int(b.t * 3.3) != int((b.t - dt) * 3.3):
                self.audio.play("stomp")
            b.next -= dt
            if b.next <= 0:
                b.state = "wind"
                b.wind = 0.5
        elif b.state == "wind":
            b.pose = 3
            b.wind -= dt
            if b.wind <= 0:
                self.spawn_gear()
                if b.queue > 0:
                    b.queue -= 1
                    b.wind = 0.4
                else:
                    b.state = "idle"
                    b.next = self.throw_interval * random.uniform(0.75, 1.3)
                    if random.random() < self.double_chance:
                        b.queue = 1

    def check_gear(self, g, p):
        if g.kind == "bomb":
            if g.state == "warn":
                return
            rad2 = 200 if g.state == "boom" else 30
        else:
            rad2 = 25
            if (p.state == "air" and not g.scored and abs(g.x - p.x) < 9 and g.y - 26 < p.y < g.y - 4):
                g.scored = True        # hopped right over it
                self.add_score(100, p.x, p.y - 16, (120, 255, 160), pl=p)
                self.audio.play("score")
        if p.hammer > 0 and g.state != "boom":
            hr = p.hammer_rect().inflate(6, 6)
            if hr.collidepoint(g.x, g.y):
                g.dead = True
                self.add_score(300, g.x, g.y - 8, (255, 230, 90), pl=p)
                self.burst(g.x, g.y, 12, (220, 220, 240))
                self.audio.play("smash")
                return
        cx = max(p.x - 4, min(g.x, p.x + 4))
        cy = max(p.y - 14, min(g.y, p.y))
        if (cx - g.x) ** 2 + (cy - g.y) ** 2 < rad2:
            self.last_hit = "bomb" if g.kind == "bomb" else "gear"
            if self.hit_player(p) and g.kind != "bomb":
                g.dead = True

    def check_spark(self, s, p):
        sy = s.y - 6
        if p.hammer > 0:
            hr = p.hammer_rect()
            if hr.inflate(6, 6).collidepoint(s.x, sy):
                s.dead = True
                self.add_score(500, s.x, sy - 8, (255, 160, 60), pl=p)
                self.burst(s.x, sy, 14, (255, 140, 40))
                self.audio.play("smash")
                return
        cx = max(p.x - 4, min(s.x, p.x + 4))
        cy = max(p.y - 14, min(sy, p.y))
        if (cx - s.x) ** 2 + (cy - sy) ** 2 < 28:
            self.last_hit = "spark"
            if self.hit_player(p):
                s.dead = True

    # -- pause menu -------------------------------------------------------------
    PMENU = ["RESUME", "FULLSCREEN", "SOUND", "CRT LOOK", "QUIT TO TITLE"]

    def update_pause(self):
        p = self.inp.pressed
        if "up" in p:
            self.pmenu = (self.pmenu - 1) % len(self.PMENU)
            self.audio.play("select")
        if "down" in p:
            self.pmenu = (self.pmenu + 1) % len(self.PMENU)
            self.audio.play("select")
        if "pause" in p and "confirm" not in p or "back" in p:
            self.paused = False
            return
        if "confirm" in p:
            m = self.PMENU[self.pmenu]
            self.audio.play("confirm")
            if m == "RESUME":
                self.paused = False
            elif m == "FULLSCREEN":
                self.toggle_fullscreen()
            elif m == "SOUND":
                self.toggle_mute()
            elif m == "CRT LOOK":
                self.toggle_crt()
            elif m == "QUIT TO TITLE":
                self.paused = False
                self.finish_log("quit")
                self.scene = "title"
                self.audio.music("title")

    def draw_pause(self):
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((0, 0, 20, 190))
        self.screen.blit(ov, (0, 0))
        self.txt("PAUSED", W // 2, 40, (255, 240, 120), 2, center=True)
        for i, m in enumerate(self.PMENU):
            lbl = m
            if m == "FULLSCREEN":
                lbl += ": " + ("ON" if self.fullscreen else "OFF")
            if m == "SOUND":
                lbl += ": " + ("OFF" if self.audio.muted else "ON")
            if m == "CRT LOOK":
                lbl += ": " + ("ON" if self.crt else "OFF")
            sel = i == self.pmenu
            self.txt(("> " if sel else "  ") + lbl, W // 2, 76 + i * 12, (255, 255, 255) if sel else (160, 150, 200), center=True)
        y = 150
        profs = self.run.profiles
        for k, pr in enumerate(profs):
            cx = W // 2 if len(profs) == 1 else (W // 4 if k == 0 else 3 * W // 4)
            head = "YOUR UPGRADES" if len(profs) == 1 else f"P{k + 1} UPGRADES"
            self.txt(head, cx, y, (120, 220, 255) if k == 0 else (255, 150, 150), center=True)
            ups = [(a, v) for a, v in pr.up.items() if v]
            if not ups:
                self.txt("NONE YET", cx, y + 14, (140, 130, 180), center=True)
            for i, (a, v) in enumerate(ups):
                self.txt(f"{UPG[a]['name']} x{v}", cx, y + 14 + i * 9, UPG[a]["color"], center=True)

    # -- drawing ------------------------------------------------------------------
    def draw_hud(self):
        scr = self.screen
        run = self.run
        pygame.draw.rect(scr, (6, 4, 18), (0, 0, W, 24))
        pygame.draw.line(scr, (60, 40, 110), (0, 24), (W, 24))
        if run.coop:
            self.draw_hud_coop()
            return
        self.txt("1UP", 6, 2, (255, 90, 90) if int(self.t * 3) % 2 else (255, 255, 255))
        self.txt(f"{run.score:07d}", 6, 11, (255, 255, 255))
        self.txt("HI SCORE", W // 2, 2, (255, 90, 90), center=True)
        self.txt(f"{max(self.store.hi, run.score):07d}", W // 2, 11, (255, 255, 255), center=True)
        low = self.bonus <= 1000 and int(self.t * 4) % 2
        self.txt("BONUS", W - 6, 2, (120, 220, 255), right=True)
        self.txt(f"{self.bonus:04d}", W - 6, 11, (255, 70, 70) if low else (255, 220, 100), right=True)
        self.txt(f"RND {run.round + 1:02d}", 34, 2, (200, 190, 255))
        if self.boss_round:
            self.txt("BOSS!", 56, 11, (255, 80, 80) if int(self.t * 4) % 2 else (255, 200, 120))
        n = max(0, run.lives - 1)
        for i in range(min(n, 3)):
            scr.blit(self.head, (142 + i * 13, 12))
        if n > 3:
            self.txt(f"+{n - 3}", 142 + 3 * 13, 14, (255, 255, 255))
        if self.player.shield > 0:
            self.txt(f"SHIELD x{self.player.shield}", W // 2, 27, (90, 230, 240), center=True, shadow=(0, 0, 0))
        sl = self.stock_line(self.player.prof)
        if sl:
            self.txt(sl, W // 2, 36, (200, 255, 190), center=True, shadow=(0, 0, 0))

    @staticmethod
    def stock_line(pr):
        bits = []
        if pr.n("fallguard"):
            bits.append("FALL" + ("" if pr.n("fallguard") == 1 else f" x{pr.n('fallguard')}"))
        if pr.n("warp"):
            bits.append("WARP" + ("" if pr.n("warp") == 1 else f" x{pr.n('warp')}"))
        return "  ".join(bits)

    PCOL = [(90, 230, 240), (255, 120, 120)]

    def draw_hud_coop(self):
        scr, run = self.screen, self.run
        for k, pr in enumerate(run.profiles):
            col = self.PCOL[k]
            pl = next((q for q in self.players if q.idx == pr.idx), None)
            down = pl is None or pl.state == "dead"
            out = pr.lives <= 0
            lc = (110, 100, 140) if (out or down) else (col if int(self.t * 3) % 2 else (255, 255, 255))
            right = k == 1
            ax = W - 6 if right else 6
            self.txt(f"{k + 1}UP", ax, 2, lc, right=right)
            self.txt(f"{pr.score:07d}", ax, 11, (255, 255, 255), right=right)
            spare = max(0, pr.lives - (0 if down else 1))     # a death is paid for straight away
            if out:
                self.txt("OUT", 172 if right else 28, 3, (255, 90, 90))
            elif spare <= 3:
                for i in range(spare):
                    scr.blit(self.heads[k], ((184 - i * 13) if right else (28 + i * 13), 1))
            else:
                scr.blit(self.heads[k], (184 if right else 28, 1))
                self.txt(f"x{spare}", 171 if right else 41, 3, (255, 255, 255))
            if pl is not None and pl.shield > 0:
                self.txt(f"SHIELD x{pl.shield}", ax, 27, (90, 230, 240), right=right, shadow=(0, 0, 0))
            sl = self.stock_line(pr)
            if sl and not out:
                self.txt(sl, ax, 36, (200, 255, 190), right=right, shadow=(0, 0, 0))
        head = f"RND {run.round + 1:02d}" + (" BOSS!" if self.boss_round else "")
        hc = ((255, 80, 80) if int(self.t * 4) % 2 else (255, 200, 120)) if self.boss_round else (200, 190, 255)
        self.txt(head, W // 2, 2, hc, center=True)
        low = self.bonus <= 1000 and int(self.t * 4) % 2
        self.txt(f"BONUS {self.bonus:04d}", W // 2, 11, (255, 70, 70) if low else (255, 220, 100), center=True)

    def draw_world(self):
        st = self.stage
        large = st.width != W
        self.screen = self.world_canvas if large else self.base_screen
        self.draw_field(st)
        if large:
            self.overlay.fill((0, 0, 0, 0))
            self.screen = self.overlay

    def draw_field(self, st):
        scr = self.screen
        scr.blit(st.bg, (0, 0))
        st.draw_dynamic(scr, self.t)
        # core
        cx, cy = self.core
        pulse = (math.sin(self.t * 6) + 1) / 2
        if self.level_key:
            x, y = self.level_key
            y = round(y + 1.5 * math.sin(self.t * 4))
            ink = (37, 16, 41)
            gold = (255, 215, 46)
            # A dark silhouette separates the key from bright sky and ice.
            for color, pad in ((ink, 2), (gold, 0)):
                pygame.draw.circle(scr, color, (x-5, y), 5+pad)
                scr.fill(color, (x-pad, y-1-pad, 11+2*pad, 3+2*pad))
                for tooth in (4, 9):
                    scr.fill(color, (x+tooth-pad, y-pad, 2+2*pad, 5+2*pad))
            pygame.draw.circle(scr, ink, (x-5, y), 2)
            scr.fill((255, 255, 205), (x-7, y-4, 4, 1))
            self.txt("v", x, y-16, (255, 248, 115), center=True, shadow=ink)
            rings = ((10, (100, 8, 26)), (8, (194, 14, 35)), (6, (255, 38, 45)), (3, (255, 117, 94)))
        else:
            rings = ((10, (90, 60, 10)), (8, (180, 130, 20)), (6, (250, 200, 50)), (3, (255, 250, 200)))
        for r, c in rings:
            pygame.draw.circle(scr, lerp_col(c, (255, 255, 255), pulse * 0.25), (int(cx), int(cy + math.sin(self.t * 3) * 1.5)), r)
        for i in range(4):
            a = self.t * 2 + i * math.pi / 2
            scr.fill((255, 255, 200), (int(cx + math.cos(a) * 12), int(cy + math.sin(a) * 12), 2, 2))
        for h in self.hammers:
            bob = math.sin(self.t * 5 + h[0]) * 1.5
            scr.blit(self.hammer_pick, (int(h[0]) - 5, int(h[1] - 5 + bob)))
        # boss
        b = self.boss
        imgs = self.boss_img if b.dir > 0 else self.boss_img_f
        if self.pstate == "clear":
            t = b.spin
            if self.boss_round:      # defeated: flung into the sky
                img = pygame.transform.rotate(self.boss_img[0], t * 540)
                bx = b.x + t * 40 * b.dir
                by = b.y - 20 - t * 110 + (t ** 2) * 50
            else:                    # not defeated: he leaps after you
                img = imgs[3]
                bx = b.x + t * 80 * b.dir
                by = b.y - 20 - t * 70 + (t ** 2) * 150
            scr.blit(img, (int(bx - img.get_width() / 2), int(by - img.get_height() / 2)))
        else:
            img = imgs[b.pose]
            by = b.y
            if b.arrive > 0:
                by = b.y - (b.arrive / 0.7) * (b.y + 70)
            scr.blit(img, (int(b.x - img.get_width() / 2), int(by - img.get_height() + 2)))
        # enemies
        for g in self.gears:
            self.draw_gear(g)
        for s in self.sparks:
            scr.blit(self.spark_img[int(s.anim) % 2], (int(s.x) - 6, int(s.y) - 14))
        for q in self.players:
            self.draw_player(q)
        if self.liquid:
            self.draw_liquid()
        self.draw_fx()

    def draw_gear(self, g):
        scr = self.screen
        if g.kind != "bomb":
            scr.blit(self.gear_img[int(g.rot) % 4], (int(g.x) - 7, int(g.y) - 7))
            return
        if g.state == "warn":
            blink = int(self.t * 12) % 2 == 0
            col = (255, 70, 70) if blink else (255, 190, 80)
            for y in range(int(g.y) + 8, int(g.floor_y) - 2, 5):
                scr.fill(col, (int(g.x), y, 1, 2))
            pygame.draw.line(scr, col, (int(g.x) - 6, int(g.floor_y) - 1), (int(g.x) + 6, int(g.floor_y) - 1))
            scr.blit(self.bomb_img, (int(g.x) - 7, int(g.y) - 7))
            if blink:
                self.txt("!", g.x, g.y - 18, (255, 90, 90), center=True)
        elif g.state == "fall":
            scr.blit(self.bomb_img, (int(g.x) - 7, int(g.y) - 7))
        else:
            k = 1 - g.boom / 0.3
            r = int(4 + k * 12)
            pygame.draw.circle(scr, (255, 120, 30), (int(g.x), int(g.y)), r)
            pygame.draw.circle(scr, (255, 220, 90), (int(g.x), int(g.y)), max(2, r - 4))
            pygame.draw.circle(scr, (255, 255, 230), (int(g.x), int(g.y)), max(1, r - 8))

    def draw_player(self, p):
        scr = self.screen
        hero = self.heroes[p.idx]
        if p.state == "dead":
            if p.y < self.stage.height + 40:
                ang = p.dead_t * 360
                img = pygame.transform.rotate(hero["jump"], ang)
                scr.blit(img, (int(p.x - img.get_width() / 2), int(p.y - 8 - img.get_height() / 2)))
            return
        if p.state == "done" and self.pstate == "run":
            side = 42 if p.x < self.stage.width - 75 else -42     # beside them: above the top floor is the HUD
            self.txt("P%d WAITING" % (p.idx + 1), p.x + side, p.y - 12, self.PCOL[p.idx], center=True)
        if self.run.coop and (self.pstate == "intro" or self.run_t < 3.0):
            self.txt(f"P{p.idx + 1}", p.x, p.y - 34, self.PCOL[p.idx], center=True)
        if p.invuln > 0 and int(self.t * 20) % 2:
            return
        if p.hammer > 0 and (p.hammer > 2 or int(self.t * 12) % 2):
            pose = "jump" if p.state=="air" else "walk" if abs(p.vx)>8 else "idle"
            step = int(p.anim) % 2 if pose=="walk" else 0
            img = self.hammer_sprites[p.idx][pose, step, p.hammer_raised, p.face]
            scr.blit(img, (int(p.x)-18, int(p.y)-30))
        else:
            scr.blit(p.sprite(hero), (int(p.x - 6), int(p.y - 16)))
        if p.shield > 0:
            r = 11 + int(math.sin(self.t * 6))
            ring = pygame.Surface((26, 26), pygame.SRCALPHA)
            pygame.draw.circle(ring, (90, 230, 240, 60), (13, 13), r)
            pygame.draw.circle(ring, (150, 245, 255, 160), (13, 13), r, 1)
            scr.blit(ring, (int(p.x - 13), int(p.y - 21)))

    def draw_play(self):
        self.draw_world()
        self.draw_hud()
        scr = self.screen
        st = self.pstate
        if st == "intro" and self.stage.d.get("tip"):
            self.txt(self.stage.d["tip"], W // 2, 84, (255, 229, 84), center=True)
        if st == "intro" and self.stage.width != W:
            self.txt("FIND THE KEY TO UNLOCK THE CORE", W // 2, 84, (255, 229, 84), center=True)
        if st == "intro":
            ov = pygame.Surface((W, 64), pygame.SRCALPHA)
            ov.fill((0, 0, 20, 190))
            scr.blit(ov, (0, 98))
            run = self.run
            r3 = run.round % 3
            if self.boss_round:
                col = (255, 80, 80) if int(self.t * 5) % 2 else (255, 210, 120)
                self.txt("BOSS ROUND!", W // 2, 104, col, 2, center=True)
                self.txt(self.stage.name, W // 2, 124, (120, 220, 255), center=True)
                self.txt("DEFEAT THE WONK!", W // 2, 138, (255, 255, 255), center=True)
            else:
                self.txt(f"ROUND {run.round + 1}", W // 2, 104, (255, 240, 120), 2, center=True)
                self.txt(self.stage.name, W // 2, 124, (120, 220, 255), center=True)
                more = "BOSS ROUND NEXT!" if r3 == 1 else "BOSS ROUND IN 2 LEVELS"
                self.txt(more, W // 2, 138, (255, 150, 120), center=True)
                if r3 != 0:
                    self.txt("THE WONK FOLLOWED YOU!", W // 2, 150, (255, 255, 255), center=True)
            if run.coop and run.round == 0:
                ov2 = pygame.Surface((W, 34), pygame.SRCALPHA)
                ov2.fill((0, 0, 20, 200))
                scr.blit(ov2, (0, 166))
                self.txt("P1: WASD + SPACE", 6, 172, self.PCOL[0])
                self.txt("P2: ARROWS + R-CTRL", W - 6, 172, self.PCOL[1], right=True)
                self.txt("OR USE TWO GAMEPADS", W // 2, 186, (200, 190, 255), center=True)
        elif st == "dying" and self.st_t < 1.6:
            why = {"TIME": "TIME'S UP!", "SPLAT": "TOO FAR TO FALL!", "BURNED": "TOO HOT!", "DROWNED": "GLUB GLUB!"}.get(getattr(self, "death_why", ""), "OUCH!")
            self.txt(why, W // 2, 120, (255, 100, 100), 2, center=True)
        elif st == "clear":
            if self.core_t >= 0.3:
                if self.boss_round:
                    self.txt("WONK DEFEATED!", W // 2, 112, (255, 240, 120), 2, center=True)
                else:
                    self.txt("HE'S ON YOUR TAIL!", W // 2, 112, (255, 150, 90), 2, center=True)
            self.txt(f"BONUS {self.bonus:04d}", W // 2, 136, (120, 220, 255), center=True)

    # ==========================================================================
    #  UPGRADE SELECT
    # ==========================================================================
    def start_upgrade(self):
        self.up_queue = [pr.idx for pr in self.run.profiles if pr.lives > 0] or [0]
        self.begin_pick()

    def begin_pick(self):
        self.up_who = self.run.profiles[self.up_queue[0]]
        left = len(LEVELS) - len(self.run.banned)
        self.choices = self.up_who.choices(3, skip=("banish",) if left <= 10 else ())
        out = self.partner_out()
        if out:                                  # a third card: bring them back instead of upgrading
            self.choices = self.choices[:2] + [dict(
                id="revive", name="Revive P%d" % (out.idx + 1), icon="+", color=self.PCOL[out.idx], max=99,
                kind="instant", tag="PARTNER",
                desc="Bring player %d back with %d lives instead of taking an upgrade." % (out.idx + 1, REVIVE_LIVES))]
        self.ban_mode = False
        self.sel = 0
        self.up_t = 0.0
        if self.rlog:
            self.rlog.pick_start()
        self.scene = "upgrade"
        self.audio.music("upgrade")

    def partner_out(self):
        """The other co-op player's profile if they have no lives left, else None."""
        if not self.run.coop:
            return None
        return next((p for p in self.run.profiles if p is not self.up_who and p.lives <= 0), None)

    def update_upgrade(self, dt):
        self.up_t += dt
        who = self.up_who
        if self.run.coop:                     # each player chooses with their own controls
            p = self.inp.pressed_p[who.idx]
            take = "jump" in p
        else:
            p = self.inp.pressed
            take = "confirm" in p
        if self.ban_mode:
            self.update_ban(p, take)
            return
        if "left" in p:
            self.sel = (self.sel - 1) % len(self.choices)
            self.audio.play("select")
        if "right" in p:
            self.sel = (self.sel + 1) % len(self.choices)
            self.audio.play("select")
        if take and self.up_t > 0.4:
            u = self.choices[self.sel]
            if u["id"] == "banish":
                self.audio.play("confirm")
                self.ban_mode = True
                self.ban_list = [i for i in range(len(LEVELS)) if i not in self.run.banned]
                self.ban_list.sort(key=lambda i: LEVELS[i]["name"])
                self.ban_sel = 0
                self.ban_t = 0.0
                return
            self.finish_pick(u)

    def finish_pick(self, u):
        who = self.up_who
        if u["id"] != "revive":                  # not an upgrade: the pause screen lists everything in .up
            who.up[u["id"]] = who.n(u["id"]) + 1
        if self.rlog:
            self.rlog.pick_end()
        if u["id"] == "revive":
            self.partner_out().lives = REVIVE_LIVES
        elif u["id"] == "life":
            who.lives += 1
        elif u["id"] == "points":
            who.score += 1500
            self.check_1up(who)
        self.audio.play("confirm")
        self.up_queue.pop(0)
        if self.up_queue:
            self.begin_pick()
        else:
            self.run.advance()
            self.load_stage()

    def update_ban(self, p, take):
        """Second screen of BANISH LEVEL: choose which level never comes back (the last row backs out)."""
        self.ban_t += 1 / 60.0
        n = len(self.ban_list) + 1
        if "up" in p:
            self.ban_sel = (self.ban_sel - 1) % n
            self.audio.play("select")
        if "down" in p:
            self.ban_sel = (self.ban_sel + 1) % n
            self.audio.play("select")
        if take and self.ban_t > 0.3:
            if self.ban_sel >= len(self.ban_list):
                self.ban_mode = False
                self.audio.play("select")
                return
            self.run.ban(self.ban_list[self.ban_sel])
            self.ban_mode = False
            self.finish_pick(next(u for u in UPGRADES if u["id"] == "banish"))

    def draw_ban(self):
        scr = self.screen
        for y in range(0, H, 4):
            scr.fill(lerp_col((8, 6, 30), (70, 24, 96), y / H), (0, y, W, 4))
        self.draw_stars(self.t)
        self.txt("BANISH A LEVEL", W // 2, 10, ((255, 190, 255), (210, 90, 220)), 2, center=True, shadow=(60, 14, 60))
        self.txt("IT WILL NOT COME BACK THIS RUN", W // 2, 30, (255, 240, 200), center=True)
        self.txt(f"{len(self.ban_list)} LEVELS LEFT", W // 2, 40, (150, 140, 200), center=True)
        rows = 15
        total = len(self.ban_list) + 1
        top = max(0, min(self.ban_sel - rows // 2, total - rows))
        for k in range(rows):
            i = top + k
            if i >= total:
                break
            y = 56 + k * 12
            back = i == len(self.ban_list)
            name = "<- BACK" if back else LEVELS[self.ban_list[i]]["name"]
            sel = i == self.ban_sel
            if sel:
                pygame.draw.rect(scr, (90, 40, 110), (50, y - 2, W - 100, 11))
            self.txt(("> " if sel else "  ") + name, W // 2, y, (255, 255, 255) if sel else (170, 160, 215), center=True)
        self.txt("UP / DOWN: CHOOSE    JUMP: BANISH", W // 2, 240, (150, 140, 200), center=True)

    def draw_upgrade(self):
        if getattr(self, "ban_mode", False):
            self.draw_ban()
            return
        scr = self.screen
        who = self.up_who
        coop = self.run.coop
        for y in range(0, H, 4):
            scr.fill(lerp_col((8, 6, 30), (70, 24, 96), y / H), (0, y, W, 4))
        self.draw_stars(self.t)
        self.txt("CHOOSE AN UPGRADE", W // 2, 12 if coop else 20, ((255, 244, 140), (255, 120, 40)), 2, center=True, shadow=(60, 14, 20))
        if coop:
            self.txt(f"PLAYER {who.idx + 1}", W // 2, 31, self.PCOL[who.idx], center=True)
        self.txt(f"WONK DEFEATED! ROUND {self.run.round + 1} DONE", W // 2, 44 if coop else 42, (120, 220, 255), center=True)
        cw, ch = 66, 100
        for i, u in enumerate(self.choices):
            x = 6 + i * (cw + 7)
            y = 64
            sel = i == self.sel
            if sel:
                y -= 4 + int(math.sin(self.t * 8) * 1.5)
            pygame.draw.rect(scr, (16, 10, 40), (x, y, cw, ch))
            pygame.draw.rect(scr, (255, 240, 120) if sel else (90, 70, 150), (x, y, cw, ch), 2)
            ic = pygame.Rect(x + cw // 2 - 14, y + 8, 28, 28)
            pygame.draw.rect(scr, lerp_col(u["color"], (0, 0, 0), 0.55), ic)
            pygame.draw.rect(scr, u["color"], ic, 2)
            self.txt(u["icon"], ic.centerx, ic.centery - 7 + 0, u["color"], 2, center=True)
            lines = wrap_text(u["name"], 10)
            for k, ln in enumerate(lines[:2]):
                self.txt(ln, x + cw // 2, y + 46 + k * 9, (255, 255, 255) if sel else (190, 180, 230), center=True)
            lv = who.n(u["id"])
            kind = u.get("kind", "stat")
            if kind == "instant":
                self.txt(u["tag"], x + cw // 2, y + 76, (255, 140, 160), center=True)
            elif kind == "stock":
                self.txt(f"HAVE {lv} > {lv + 1}", x + cw // 2, y + 76, (140, 255, 170), center=True)
                self.txt(u["tag"], x + cw // 2, y + 87, (255, 220, 120), center=True)
            else:
                self.txt(f"LV {lv} > {lv + 1}", x + cw // 2, y + 76, (140, 255, 170), center=True)
            if kind != "stock":
                self.txt(f"MAX {u['max']}" if u["max"] < 90 else "", x + cw // 2, y + 87, (120, 110, 160), center=True)
        u = self.choices[self.sel]
        for k, ln in enumerate(wrap_text(u["desc"], 34)):
            self.txt(ln, W // 2, 182 + k * 10, (255, 240, 200), center=True)
        self.txt("LEFT / RIGHT: CHOOSE    JUMP: TAKE IT", W // 2, 226, (150, 140, 200), center=True)
        self.txt(f"LIVES {who.lives}   SCORE {who.score:07d}", W // 2, 240, (255, 255, 255), center=True)

    # ==========================================================================
    #  GAME OVER + NAME ENTRY
    # ==========================================================================
    go_t = 0.0

    def update_gameover(self, dt):
        self.go_t += dt
        if self.go_t > 3.2 or (self.go_t > 1.0 and "confirm" in self.inp.pressed):
            if self.store.qualifies(self.run.total, self.run.coop):
                self.scene = "name"
                self.name = [0, 0, 0]
                self.cursor = 0
                self.name_who = 0
                self.names = []
                self.audio.music("title")
            else:
                self.scene = "title"
                self.audio.music("title")

    def draw_gameover(self):
        self.draw_world()
        self.draw_hud()
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((20, 0, 10, min(200, int(self.go_t * 200))))
        self.screen.blit(ov, (0, 0))
        self.txt("GAME OVER", W // 2, 100, (255, 80, 80), 3, center=True, shadow=(60, 0, 0))
        self.txt(f"YOU REACHED ROUND {self.run.round + 1}", W // 2, 130, (255, 255, 255), center=True)
        if self.run.coop:
            for k, pr in enumerate(self.run.profiles):
                self.txt(f"P{k + 1} {pr.score:07d}", W // 2, 144 + k * 11, self.PCOL[k], center=True)
            self.txt(f"TEAM {self.run.total:07d}", W // 2, 170, (255, 220, 100), center=True)
        else:
            self.txt(f"SCORE {self.run.score:07d}", W // 2, 144, (255, 220, 100), center=True)

    ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"

    def update_name(self, dt):
        p = self.inp.pressed
        if "up" in p:
            self.name[self.cursor] = (self.name[self.cursor] + 1) % len(self.ALPHA)
            self.audio.play("select")
        if "down" in p:
            self.name[self.cursor] = (self.name[self.cursor] - 1) % len(self.ALPHA)
            self.audio.play("select")
        if "left" in p and self.cursor > 0:
            self.cursor -= 1
            self.audio.play("select")
        if "right" in p and self.cursor < 2:
            self.cursor += 1
            self.audio.play("select")
        for ch in self.inp.typed:
            if ch in self.ALPHA:
                self.name[self.cursor] = self.ALPHA.index(ch)
                if self.cursor < 2:
                    self.cursor += 1
                self.audio.play("select")
        if "back" in p and self.cursor > 0:
            self.cursor -= 1
        elif "confirm" in p or "jump" in p:
            if self.cursor < 2:
                self.cursor += 1
                self.audio.play("select")
            else:
                nm = "".join(self.ALPHA[i] for i in self.name)
                if self.run.coop and self.name_who == 0:      # now player 2's initials
                    self.names = [nm]
                    self.name_who = 1
                    self.name = [0, 0, 0]
                    self.cursor = 0
                    self.audio.play("confirm")
                    return
                if self.run.coop:
                    self.store.add(self.names[0] + "+" + nm, self.run.total, self.run.round + 1, coop=True)
                else:
                    self.store.add(nm, self.run.score, self.run.round + 1)
                self.audio.play("clear")
                self.scene = "scores"
                self.scores_mode = "coop" if self.run.coop else "solo"
                self.scores_t = 0

    def draw_name(self):
        scr = self.screen
        for y in range(0, H, 4):
            scr.fill(lerp_col((8, 6, 30), (70, 24, 96), y / H), (0, y, W, 4))
        self.draw_stars(self.t)
        coop = self.run.coop
        self.txt("CO-OP HIGH SCORE!" if coop else "NEW HIGH SCORE!", W // 2, 30, ((255, 244, 140), (255, 120, 40)), 2, center=True, shadow=(60, 14, 20))
        self.txt(f"{self.run.total:07d}", W // 2, 60, (255, 255, 255), 2, center=True)
        self.txt(f"ROUND {self.run.round + 1}", W // 2, 82, (120, 220, 255), center=True)
        if coop:
            self.txt(f"PLAYER {self.name_who + 1}: ENTER INITIALS", W // 2, 110, self.PCOL[self.name_who], center=True)
        else:
            self.txt("ENTER YOUR INITIALS", W // 2, 110, (255, 255, 255), center=True)
        for i in range(3):
            x = W // 2 - 42 + i * 30
            sel = i == self.cursor
            col = (255, 240, 120) if sel and int(self.t * 4) % 2 == 0 else (255, 255, 255)
            self.txt(self.ALPHA[self.name[i]], x, 134, col, 3)
            if sel:
                pygame.draw.rect(scr, (255, 120, 60), (x, 160, 15, 3))
                self.txt("^", x + 5, 122, (255, 120, 60))
                self.txt("v", x + 5, 166, (255, 120, 60))
        self.txt("UP/DOWN: LETTER   JUMP: OK", W // 2, 210, (150, 140, 200), center=True)
        self.txt("OR JUST TYPE ON THE KEYBOARD", W // 2, 222, (150, 140, 200), center=True)


def e_alt_return(events):
    for e in events:
        if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT:
            return True
    return False


def main():
    game = Game()
    game.main_loop()


if __name__ == "__main__":
    main()
