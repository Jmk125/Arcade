"""Synthesised retro sound effects (no audio files needed)."""
import array
import math
import random

import pygame

RATE = 22050


class Audio:
    def __init__(self, volume=0.7):
        self.ok = False
        self.volume = volume
        self.sounds = {}
        self.last = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512)
            self.freq, _, self.ch = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(28)
            self.ok = True
        except Exception:
            return
        self._build()

    # ---- synthesis helpers ---------------------------------------------------
    def _make(self, samples):
        ch = self.ch
        buf = array.array("h")
        for v in samples:
            v = max(-1.0, min(1.0, v))
            iv = int(v * 30000)
            for _ in range(ch):
                buf.append(iv)
        try:
            return pygame.mixer.Sound(buffer=buf.tobytes())
        except Exception:
            return None

    def _tone(self, f0, f1, dur, wave="square", vol=0.5, decay=3.0, vib=0.0):
        n = int(self.freq * dur)
        out = []
        ph = 0.0
        for i in range(n):
            t = i / n
            f = f0 + (f1 - f0) * t
            if vib:
                f *= 1 + vib * math.sin(i * 0.01)
            ph += f / self.freq
            p = ph % 1.0
            if wave == "square":
                s = 1.0 if p < 0.5 else -1.0
            elif wave == "tri":
                s = 4 * abs(p - 0.5) - 1
            elif wave == "saw":
                s = 2 * p - 1
            else:
                s = math.sin(p * 6.2832)
            out.append(s * vol * math.exp(-decay * t) * min(1.0, i / 40))
        return out

    def _noise(self, dur, vol=0.5, decay=6.0, lp=0.5, seed=4):
        n = int(self.freq * dur)
        rnd = random.Random(seed)
        out, last = [], 0.0
        for i in range(n):
            last += (rnd.uniform(-1, 1) - last) * lp
            out.append(last * vol * math.exp(-decay * i / n))
        return out

    @staticmethod
    def _mix(*tracks):
        n = max(len(t) for t in tracks)
        return [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]

    @staticmethod
    def _seq(*tracks):
        out = []
        for t in tracks:
            out.extend(t)
        return out

    def _build(self):
        T, N = self._tone, self._noise
        d = {}
        d["menu"] = T(900, 900, 0.025, "square", 0.2, 4)
        d["select"] = self._seq(T(700, 700, 0.04, "square", 0.25, 2), T(1100, 1100, 0.07, "square", 0.25, 4))
        d["back"] = T(500, 350, 0.07, "square", 0.25, 5)
        d["shot"] = T(1700, 420, 0.09, "square", 0.2, 5)
        d["shot2"] = self._mix(T(1400, 300, 0.11, "saw", 0.2, 5), N(0.06, 0.18, 8, 0.4))
        d["laser"] = T(2600, 900, 0.1, "saw", 0.16, 4)
        d["drone"] = T(1100, 1500, 0.05, "sine", 0.18, 5)
        d["hit"] = T(600, 260, 0.04, "square", 0.14, 8)
        d["boom_s"] = self._mix(N(0.16, 0.45, 8, 0.3), T(180, 70, 0.14, "tri", 0.3, 6))
        d["boom_m"] = self._mix(N(0.26, 0.55, 6, 0.22), T(140, 50, 0.25, "tri", 0.4, 5))
        d["boom_l"] = self._mix(N(0.42, 0.65, 4.5, 0.15), T(100, 35, 0.42, "tri", 0.5, 4))
        d["nuke"] = self._mix(N(1.1, 0.8, 2.2, 0.1), T(70, 25, 1.1, "tri", 0.7, 2.5), T(900, 60, 0.7, "saw", 0.2, 3))
        d["death"] = self._mix(N(0.7, 0.6, 3, 0.2), self._seq(*[T(f, f * 0.6, 0.1, "saw", 0.35, 2) for f in (440, 330, 220, 150)]))
        d["respawn"] = self._seq(*[T(f, f, 0.05, "square", 0.22, 2) for f in (330, 440, 587, 784)])
        d["warp"] = self._mix(T(300, 1800, 0.25, "sine", 0.3, 2), N(0.2, 0.2, 5, 0.5))
        d["pickup"] = self._seq(T(880, 880, 0.05, "square", 0.25, 2), T(1320, 1320, 0.09, "square", 0.25, 4))
        d["powerup"] = self._seq(*[T(f, f, 0.07, "square", 0.25, 2) for f in (523, 659, 784, 1046)])
        d["life"] = self._seq(*[T(f, f, 0.09, "square", 0.28, 1.5) for f in (659, 784, 988, 1318, 1568)])
        d["ufo"] = T(520, 760, 0.12, "sine", 0.22, 1.5, 0.08)
        d["ufo_shot"] = T(900, 400, 0.12, "saw", 0.18, 4)
        d["ufo_die"] = self._mix(N(0.4, 0.5, 4, 0.25), T(800, 100, 0.4, "saw", 0.3, 3))
        d["boss_die"] = self._mix(N(1.6, 0.8, 1.6, 0.12), T(120, 30, 1.6, "tri", 0.6, 1.5))
        d["ring"] = T(200, 900, 0.3, "saw", 0.25, 2)
        d["alarm"] = self._seq(*[T(f, f, 0.14, "saw", 0.3, 1.5) for f in (700, 500, 700, 500, 700, 500)])
        d["wave"] = self._seq(*[T(f, f, 0.08, "square", 0.25, 2) for f in (392, 523, 659)])
        d["clear"] = self._seq(*[T(f, f, 0.1, "square", 0.28, 2) for f in (523, 659, 784, 1046)])
        d["beat0"] = T(110, 100, 0.09, "square", 0.3, 4)
        d["beat1"] = T(92, 84, 0.09, "square", 0.3, 4)
        d["win"] = self._seq(*[T(f, f, 0.13, "square", 0.3, 1.5) for f in (523, 659, 784, 1046, 784, 1046, 1318, 1568)])
        d["lose"] = self._seq(*[T(f, f, 0.22, "tri", 0.45, 2) for f in (392, 349, 330, 262, 196)])
        for k, v in d.items():
            s = v if isinstance(v, pygame.mixer.Sound) else self._make(v)
            if s:
                self.sounds[k] = s

    def play(self, name, vol=1.0):
        if not self.ok:
            return
        s = self.sounds.get(name)
        if not s:
            return
        now = pygame.time.get_ticks()
        gap = 22 if name in ("shot", "shot2", "hit", "laser", "drone") else 40
        if now - self.last.get(name, -999) < gap:      # don't machine-gun the same effect
            return
        self.last[name] = now
        try:
            s.set_volume(max(0.0, min(1.0, self.volume * vol)))
            s.play()
        except Exception:
            pass
