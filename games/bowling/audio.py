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
            pygame.mixer.set_num_channels(16)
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

    def _noise(self, dur, vol=0.5, decay=6.0, lp=0.5):
        n = int(self.freq * dur)
        rnd = random.Random(4)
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
        d["tick"] = T(1800, 1800, 0.015, "square", 0.15, 6)
        d["lock"] = self._seq(T(600, 600, 0.05, "square", 0.3, 2), T(900, 900, 0.08, "square", 0.3, 4))
        d["release"] = self._mix(N(0.12, 0.35, 6, 0.2), T(120, 70, 0.12, "tri", 0.4, 5))
        d["pin1"] = self._mix(N(0.08, 0.5, 9, 0.6), T(1500, 900, 0.05, "square", 0.12, 9))
        d["pin2"] = self._mix(N(0.12, 0.6, 7, 0.5), T(1100, 600, 0.08, "square", 0.15, 8))
        d["crash"] = self._mix(N(0.7, 0.75, 3.2, 0.55), T(200, 90, 0.4, "saw", 0.25, 5))
        d["gutter"] = self._seq(T(200, 90, 0.18, "tri", 0.5, 4), N(0.1, 0.3, 8, 0.2))
        d["strike"] = self._seq(*[T(f, f, 0.09, "square", 0.3, 1.5) for f in (523, 659, 784, 1046, 784, 1046, 1318)])
        d["spare"] = self._seq(*[T(f, f, 0.09, "square", 0.3, 1.5) for f in (523, 659, 784, 1046)])
        d["turkey"] = self._seq(*[T(f, f, 0.07, "square", 0.3, 1.2) for f in (523, 659, 784, 1046, 1318, 1046, 1318, 1568)])
        d["gameover"] = self._seq(*[T(f, f, 0.2, "tri", 0.45, 2) for f in (392, 349, 330, 262)])
        d["win"] = self._seq(*[T(f, f, 0.12, "square", 0.3, 1.5) for f in (523, 659, 784, 1046, 784, 1046, 1318, 1568)])
        d["roll"] = self._loop_noise()
        for k, v in d.items():
            s = v if isinstance(v, pygame.mixer.Sound) else self._make(v)
            if s:
                self.sounds[k] = s
        self.roll_ch = None

    def _loop_noise(self):
        """About one second of low rumble that tiles seamlessly (a few harmonics of 1 Hz)."""
        n = self.freq
        out = []
        rnd = random.Random(8)
        phases = [(f, rnd.uniform(0, 6.283), 1.0 / (1 + f * 0.25)) for f in range(18, 70, 3)]
        for i in range(n):
            t = i / n
            v = sum(a * math.sin(6.2832 * f * t + ph) for f, ph, a in phases)
            out.append(v * 0.12)
        return self._make(out)

    def roll(self, on, speed=1.0):
        if not self.ok:
            return
        s = self.sounds.get("roll")
        if not s:
            return
        try:
            if on:
                if self.roll_ch is None or not self.roll_ch.get_busy():
                    self.roll_ch = s.play(loops=-1)
                if self.roll_ch:
                    self.roll_ch.set_volume(max(0.0, min(1.0, self.volume * 0.8 * speed)))
            elif self.roll_ch is not None:
                self.roll_ch.stop()
                self.roll_ch = None
        except Exception:
            pass

    def play(self, name, vol=1.0):
        if not self.ok:
            return
        s = self.sounds.get(name)
        if not s:
            return
        now = pygame.time.get_ticks()
        if now - self.last.get(name, -999) < 30:      # don't machine-gun the same effect
            return
        self.last[name] = now
        try:
            s.set_volume(max(0.0, min(1.0, self.volume * vol)))
            s.play()
        except Exception:
            pass
