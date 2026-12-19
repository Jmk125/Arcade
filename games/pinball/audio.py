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
        d["flipper"] = self._mix(N(0.05, 0.5, 18, 0.15), T(140, 90, 0.06, "square", 0.25, 10))
        d["flip_hit"] = T(300, 220, 0.04, "tri", 0.3, 8)
        d["bumper"] = self._mix(T(880, 300, 0.12, "square", 0.35, 5), T(220, 110, 0.12, "tri", 0.4, 6))
        d["sling"] = self._mix(T(500, 180, 0.07, "saw", 0.3, 7), N(0.05, 0.3, 12, 0.3))
        d["target"] = self._seq(T(1200, 1200, 0.04, "square", 0.3, 2), T(1800, 1800, 0.06, "square", 0.3, 4))
        d["post"] = T(420, 380, 0.04, "tri", 0.3, 8)
        d["wall"] = N(0.04, 0.25, 14, 0.25)
        d["lane"] = self._seq(T(660, 660, 0.05, "square", 0.3, 2), T(990, 990, 0.08, "square", 0.3, 4))
        d["lane_dup"] = T(500, 500, 0.05, "square", 0.2, 4)
        d["spin"] = T(1500, 1400, 0.025, "square", 0.15, 3)
        d["launch"] = self._mix(T(90, 260, 0.3, "saw", 0.4, 3), N(0.3, 0.3, 4, 0.3))
        d["nudge"] = N(0.15, 0.5, 6, 0.1)
        d["warn"] = self._seq(T(200, 200, 0.12, "square", 0.4, 1), T(150, 150, 0.2, "square", 0.4, 3))
        d["tilt"] = self._seq(*[T(300 - i * 20, 300 - i * 20, 0.1, "square", 0.4, 1.5) for i in range(8)])
        d["drain"] = T(400, 60, 0.7, "saw", 0.4, 3)
        d["saved"] = self._seq(T(600, 600, 0.08, "square", 0.3, 1.5), T(800, 800, 0.08, "square", 0.3, 1.5), T(1000, 1000, 0.15, "square", 0.3, 3))
        d["saucer"] = T(900, 120, 0.3, "sine", 0.5, 4)
        d["eject"] = self._mix(T(150, 700, 0.18, "saw", 0.35, 5), N(0.1, 0.3, 8, 0.4))
        d["lock"] = self._seq(T(500, 500, 0.08, "square", 0.3, 1), T(700, 700, 0.08, "square", 0.3, 1), T(500, 500, 0.12, "square", 0.3, 4))
        d["bank"] = self._seq(*[T(500 + i * 120, 500 + i * 120, 0.07, "square", 0.3, 2) for i in range(6)])
        d["bonus_x"] = self._seq(T(523, 523, 0.07, "square", 0.3, 1.5), T(659, 659, 0.07, "square", 0.3, 1.5), T(784, 784, 0.14, "square", 0.3, 3))
        d["mode"] = self._seq(*[T(f, f, 0.09, "square", 0.3, 1.5) for f in (392, 523, 659, 784, 1046)])
        d["multiball"] = self._seq(*[T(f, f, 0.08, "saw", 0.32, 1.5) for f in (262, 330, 392, 523, 392, 523, 659, 784)])
        d["jackpot"] = self._seq(*[T(f, f, 0.06, "square", 0.3, 1.2) for f in (784, 988, 1175, 1568, 784, 988, 1175, 1568, 2093)])
        d["extra"] = self._seq(*[T(f, f, 0.08, "tri", 0.45, 2) for f in (523, 659, 784, 1046)])
        d["special"] = d["jackpot"]
        d["lap"] = self._seq(T(700, 700, 0.05, "square", 0.3, 1), T(1050, 1050, 0.1, "square", 0.3, 3))
        d["cannon"] = self._mix(N(.48,.8,5,.32),T(118,26,.55,"tri",.7,4))
        d["surf"] = self._mix(N(.8,.5,2,.24),T(340,80,.44,"sine",.25,3,.05))
        d["kraken"] = self._mix(T(57,145,.85,"saw",.32,1.9,.13),
                                T(110,42,1.1,"tri",.55,1.8,.11),N(.85,.46,2,.12))
        d["roar"] = self._mix(T(139,44,.84,"saw",.28,1.5,.085),
                              T(76,31,.9,"tri",.5,1.3,.09),N(.88,.65,1.6,.09))
        d["lava"] = self._mix(N(1.15,.8,2,.08),T(82,27,1,"tri",.55,2))
        d["zap"] = self._mix(T(1230,55,.23,"saw",.32,3,.12),N(.15,.4,2,.45))
        d["pitch"] = self._mix(T(740,95,.22,"saw",.22,3), N(.18,.23,4,.25))
        d["crowd"] = self._mix(N(1.4,.58,1.8,.38), N(1.1,.38,1,.1),
                               T(1250,1730,.7,"sine",.055,2,.009))
        d["organ"] = self._seq(*[T(f,f,dur,"tri",.45,1.8) for f,dur in
                                 ((330,.13),(415,.13),(494,.13),(659,.28),(494,.12),(659,.45))])
        d["gameover"] = self._seq(*[T(f, f, 0.22, "tri", 0.45, 2) for f in (392, 349, 330, 262)])
        d["menu"] = T(900, 900, 0.025, "square", 0.2, 4)
        d["select"] = self._seq(T(700, 700, 0.04, "square", 0.25, 2), T(1100, 1100, 0.07, "square", 0.25, 4))
        d["back"] = T(500, 350, 0.07, "square", 0.25, 5)
        d["tick"] = T(2000, 2000, 0.012, "square", 0.2, 6)
        d["bonus"] = T(1400, 1400, 0.03, "square", 0.2, 5)
        d["bonus_total"] = self._seq(T(1000, 1000, 0.05, "square", 0.25, 2), T(1500, 1500, 0.1, "square", 0.25, 4))
        for k, v in d.items():
            s = self._make(v)
            if s:
                self.sounds[k] = s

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
