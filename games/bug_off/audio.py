"""Synthesised retro sound effects and a tiny chiptune loop (no audio files needed)."""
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
            pygame.mixer.set_num_channels(24)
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
        d["sh_blaster"] = T(1500, 380, 0.09, "square", 0.22, 5)
        d["sh_spread"] = self._mix(T(900, 200, 0.14, "saw", 0.25, 5), N(0.1, 0.25, 8, 0.4))
        d["sh_laser"] = T(2400, 700, 0.1, "saw", 0.18, 4)
        d["sh_flame"] = N(0.07, 0.3, 4, 0.35)
        d["sh_rocket"] = self._mix(T(300, 90, 0.25, "saw", 0.3, 3), N(0.2, 0.3, 5, 0.3))
        d["hit"] = T(700, 300, 0.04, "square", 0.15, 8)
        d["squish"] = self._mix(N(0.12, 0.4, 7, 0.2), T(220, 70, 0.1, "tri", 0.4, 6))
        d["boom"] = self._mix(N(0.5, 0.7, 4, 0.12), T(110, 35, 0.5, "tri", 0.6, 4))
        d["bite"] = self._mix(N(0.05, 0.4, 10, 0.5), T(300, 160, 0.05, "square", 0.2, 6))
        d["spit"] = T(500, 1100, 0.12, "sine", 0.3, 4)
        d["spawn"] = T(120, 300, 0.2, "saw", 0.22, 3, 0.02)
        d["hurt"] = self._mix(T(300, 80, 0.2, "saw", 0.4, 4), N(0.1, 0.3, 8, 0.4))
        d["death"] = self._seq(*[T(f, f * 0.7, 0.12, "saw", 0.4, 2) for f in (440, 370, 311, 220, 147)])
        d["respawn"] = self._seq(*[T(f, f, 0.06, "square", 0.25, 2) for f in (330, 392, 523, 659, 784)])
        d["take_health"] = self._seq(*[T(f,f,.055,"sine",.38,2) for f in (660,880,1320)])
        d["take_grenade"] = self._seq(N(.035,.28,4),T(420,360,.055,"square",.2,3),T(840,840,.07,"square",.17,3))
        d["take_weapon"] = self._seq(N(.055,.32,5),T(275,620,.07,"saw",.19,4),T(1100,1100,.08,"square",.18,3))
        d["pickup"] = self._seq(T(880, 880, 0.05, "square", 0.25, 2), T(1320, 1320, 0.09, "square", 0.25, 4))
        d["throw"] = T(300, 600, 0.12, "sine", 0.3, 4)
        d["beep"] = T(1200, 1200, 0.05, "square", 0.22, 3)
        d["wrong"] = self._seq(T(200, 200, 0.1, "square", 0.3, 2), T(150, 150, 0.15, "square", 0.3, 3))
        for i, fq in enumerate((392, 523, 659, 784)):
            d["n%d" % i] = T(fq, fq, 0.3, "square", 0.3, 3)
        d["alert"] = self._seq(T(500, 500, 0.06, "square", 0.2, 3), T(700, 700, 0.08, "square", 0.2, 3))
        d["success"] = self._seq(*[T(f, f, 0.09, "square", 0.28, 2) for f in (523, 659, 784, 1046)])
        d["weather"] = self._seq(*[T(f,f,.13,"square",.24,2) for f in (440,660,880,440)])
        d["gust"] = self._mix(N(1.5,.48,1.6,.12), T(205,83,1.4,"tri",.2,1.5))
        d["heartbeat"] = self._seq(T(104,43,.17,"tri",.65,3), T(50,50,.11,"tri",0),
                                   T(92,39,.19,"tri",.48,4))
        d["whisper"] = self._mix(N(1.5, .2, 2.2, .75, seed=9), N(1.1, .14, 1.5, .4, seed=12), T(148, 96, 1.4, "sine", .1, 2.4, .5))
        d["impact"] = self._mix(N(.55,.72,3,.17), T(102,24,.62,"tri",.55,3))
        d["alarm"] = self._seq(*[T(f, f, 0.14, "saw", 0.3, 1.5) for f in (700, 500, 700, 500)])
        d["hatch"] = self._mix(N(.4, .22, .6, .02), T(330, 65, .4, "saw", .14, .6, .02))
        d["launch"] = self._mix(N(1.95, .48, .8, .32), T(48, 175, 1.95, "saw", .28, .7, .28))
        d["descent"] = self._mix(N(1.32, .44, .55, .45), T(860, 72, 1.25, "tri", .23, .5, .25))
        d["ship"] = self._mix(N(1.6, 0.35, 1.2, 0.05), T(70, 45, 1.6, "saw", 0.3, 1.0, 0.03))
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
        gap = 18 if name.startswith("sh_") or name in ("hit", "squish") else 40
        if now - self.last.get(name, -999) < gap:      # don't machine-gun the same effect
            return
        self.last[name] = now
        try:
            s.set_volume(max(0.0, min(1.0, self.volume * vol)))
            s.play()
        except Exception:
            pass

