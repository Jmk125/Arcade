"""Synthesised retro sound effects and a small generated chiptune loop per biome (numpy; no audio files)."""
import math
import random

import numpy as np
import pygame

RATE = 22050


def _env(n, decay):
    t = np.linspace(0, 1, n, endpoint=False)
    e = np.exp(-decay * t)
    a = min(n, 40)
    e[:a] *= np.linspace(0, 1, a)
    return e


def tone(f0, f1, dur, wave="square", vol=.5, decay=3.0):
    n = max(1, int(RATE * dur))
    f = np.linspace(f0, f1, n)
    ph = np.cumsum(f) / RATE
    p = ph % 1.0
    if wave == "square":
        s = np.where(p < .5, 1.0, -1.0)
    elif wave == "tri":
        s = 4 * np.abs(p - .5) - 1
    elif wave == "saw":
        s = 2 * p - 1
    else:
        s = np.sin(p * 2 * np.pi)
    return s * vol * _env(n, decay)


def noise(dur, vol=.5, decay=6.0, lp=.5, seed=4):
    n = max(1, int(RATE * dur))
    r = np.random.RandomState(seed).uniform(-1, 1, n)
    out = np.empty(n)
    last = 0.0
    k = max(.02, min(1.0, lp))
    for i in range(n):
        last += (r[i] - last) * k
        out[i] = last
    return out * vol * _env(n, decay)


def mix(*tr):
    n = max(len(t) for t in tr)
    out = np.zeros(n)
    for t in tr:
        out[:len(t)] += t
    return out


def seq(*tr):
    return np.concatenate(tr)


def to_sound(a):
    a = np.clip(a, -1, 1)
    arr = (a * 30000).astype(np.int16)
    init = pygame.mixer.get_init()
    ch = init[2] if init else 1
    if ch == 2:
        arr = np.repeat(arr[:, None], 2, axis=1)
    return pygame.mixer.Sound(buffer=arr.tobytes())


SCALES = {"minor": [0, 2, 3, 5, 7, 8, 10], "phryg": [0, 1, 3, 5, 7, 8, 10], "dorian": [0, 2, 3, 5, 7, 9, 10]}
MUSIC = {  # root midi, scale, bpm, wave
    "hollow": (34,"phryg",118), "rogue": (41,"minor",112), "array": (47,"dorian",162),
    "fracture": (38,"minor",158), "archive": (40,"phryg",138),
    "rainforest": (38, "dorian", 126), "isles": (50, "minor", 158),
    "jungle": (45, "dorian", 150), "cavern": (40, "minor", 132), "frozen": (47, "dorian", 140), "magma": (38, "phryg", 160),
    "hive": (43, "phryg", 146), "wreck": (41, "minor", 154), "ruins": (44, "phryg", 138), "abyss": (36, "minor", 120),
    "core": (39, "phryg", 168), "boss": (38, "phryg", 176), "title": (45, "minor", 128),
}


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def make_music(key, seed=1):
    root, scale, bpm = MUSIC.get(key, MUSIC["jungle"])
    sc = SCALES[scale]
    rng = random.Random(hash(key) % 1000 + seed)
    beat = 60.0 / bpm / 2                     # eighth notes
    steps = 64
    out = np.zeros(int(RATE * beat * steps) + 4000)
    prog = [0, 0, 5, 3] if rng.random() < .5 else [0, 3, 0, 4]

    def put(a, t):
        i = int(t * RATE)
        out[i:i + len(a)] += a[:max(0, len(out) - i)]

    for bar in range(8):
        deg = prog[bar % 4]
        base = root + sc[deg % 7]
        for st in range(8):
            t = (bar * 8 + st) * beat
            if st % 2 == 0:                                    # bass
                put(tone(midi(base - 12 + (7 if st % 4 == 2 and bar % 2 else 0)), midi(base - 12), beat * 1.6, "tri", .3, 3), t)
            if st in (0, 4) or (st == 6 and bar % 2):
                put(noise(.07, .35, 12, .12, st) * 1.0 + tone(150, 50, .12, "tri", .45, 8)[:int(RATE * .07)] * 0, t) if st == 4 else put(tone(130, 45, .14, "tri", .55, 8), t)
            if st % 2 == 1:
                put(noise(.04, .1, 10, .8, st + 9), t)
            if bar >= 2:                                       # arpeggio
                d = deg + [0, 2, 4, 2, 0, 4, 5, 4][st]
                put(tone(midi(root + 12 + sc[d % 7] + 12 * (d // 7)), midi(root + 12 + sc[d % 7] + 12 * (d // 7)), beat * .9, "square", .09, 4), t)
            if bar in (4, 5, 6, 7) and st % 2 == 0 and rng.random() < .8:      # lead
                d = deg + rng.choice((0, 2, 4, 5, 7))
                n = root + 24 + sc[d % 7] + 12 * (d // 7)
                put(tone(midi(n), midi(n), beat * 1.8, "saw", .08, 2.5), t)
    out = np.clip(out, -1, 1) * .8
    return to_sound(out)


class Audio:
    def __init__(self, volume=.7):
        self.ok = False
        self.volume = volume
        self.sounds = {}
        self.last = {}
        self.music = {}
        self.music_vol = .5
        self.cur = None
        self.chan = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(1)
            self.chan = pygame.mixer.Channel(0)
            self.ok = True
        except Exception:
            return
        try:
            self._build()
        except Exception:
            self.ok = False

    def _build(self):
        T, N = tone, noise
        d = {}
        d["menu"] = T(900, 900, .025, "square", .2, 4)
        d["select"] = seq(T(700, 700, .04, "square", .25, 2), T(1100, 1100, .07, "square", .25, 4))
        d["back"] = T(500, 350, .07, "square", .25, 5)
        d["sh_r"] = T(1500, 380, .09, "square", .22, 5)
        d["sh_s"] = mix(T(900, 200, .14, "saw", .25, 5), N(.1, .25, 8, .4))
        d["sh_m"] = T(1300, 600, .05, "square", .18, 6)
        d["sh_l"] = T(2600, 700, .12, "saw", .18, 4)
        d["sh_f"] = N(.07, .3, 4, .35)
        d["sh_h"] = mix(T(300, 90, .22, "saw", .3, 3), N(.18, .3, 5, .3))
        d["sh_b"] = T(600, 1500, .09, "sine", .3, 4)
        d["hit"] = T(700, 300, .04, "square", .15, 8)
        d["boom_s"] = mix(N(.25, .5, 6, .15), T(140, 50, .25, "tri", .5, 5))
        d["boom"] = mix(N(.6, .7, 4, .12), T(110, 35, .6, "tri", .6, 4))
        d["bug_shot"] = T(700, 400, .08, "square", .16, 6)
        d["bug_spit"] = T(500, 1000, .12, "sine", .3, 4)
        d["bug_snipe"] = T(1800, 500, .12, "saw", .2, 5)
        d["bug_roar"] = mix(T(110, 60, .35, "saw", .3, 3), N(.3, .25, 4, .2))
        d["spawn"] = T(120, 300, .2, "saw", .22, 3)
        d["hurt"] = mix(T(300, 80, .2, "saw", .4, 4), N(.1, .3, 8, .4))
        d["death"] = seq(*[T(f, f * .7, .11, "saw", .4, 2) for f in (440, 370, 311, 220, 147)])
        d["respawn"] = seq(*[T(f, f, .06, "square", .25, 2) for f in (330, 392, 523, 659, 784)])
        d["pickup"] = seq(T(880, 880, .05, "square", .25, 2), T(1320, 1320, .09, "square", .25, 4))
        d["capsule"] = seq(T(500, 900, .06, "sine", .3, 2), T(900, 500, .06, "sine", .3, 2))
        d["jump"] = T(300, 650, .09, "square", .12, 5)
        d["splash"] = N(.25, .4, 5, .25)
        d["crumble"] = N(.1, .3, 8, .2)
        d["oneup"] = seq(*[T(f, f, .08, "square", .28, 1.5) for f in (523, 659, 784, 1046, 1318)])
        d["stage"] = seq(*[T(f, f, .1, "square", .25, 2) for f in (392, 392, 523, 659)])
        d["warning"] = seq(*[T(f, f, .16, "saw", .3, 1.5) for f in (700, 500, 700, 500, 700, 500)])
        d["win"] = seq(*[T(f, f, .13, "square", .3, 1.5) for f in (523, 659, 784, 1046, 784, 1046, 1318, 1568)])
        d["lose"] = seq(*[T(f, f, .22, "tri", .45, 2) for f in (392, 349, 330, 262, 196)])
        d["perk"] = seq(*[T(f, f, .07, "square", .25, 2) for f in (659, 784, 988, 1318)])
        for k, v in d.items():
            self.sounds[k] = to_sound(v)

    def play(self, name, vol=1.0):
        if not self.ok:
            return
        s = self.sounds.get(name)
        if not s:
            return
        now = pygame.time.get_ticks()
        gap = 25 if name.startswith("sh_") or name in ("hit", "bug_shot") else 45
        if now - self.last.get(name, -999) < gap:
            return
        self.last[name] = now
        try:
            s.set_volume(max(0.0, min(1.0, self.volume * vol)))
            s.play()
        except Exception:
            pass

    def play_music(self, key):
        if not self.ok or key == self.cur:
            return
        self.cur = key
        try:
            m = self.music.get(key)
            if m is None:
                m = self.music[key] = make_music(key)
            m.set_volume(self.volume * self.music_vol)
            self.chan.play(m, loops=-1)
        except Exception:
            pass

    def stop_music(self):
        self.cur = None
        try:
            if self.chan:
                self.chan.fadeout(300)
        except Exception:
            pass

    def set_volume(self, v):
        self.volume = v
        try:
            if self.cur and self.cur in self.music:
                self.music[self.cur].set_volume(v * self.music_vol)
        except Exception:
            pass
