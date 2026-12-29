"""Route 8's sounds and tune, all made from scratch in code."""
import array
import math
import random

import pygame


def freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


class Audio:
    def __init__(self):
        self.sounds, self.tune, self.playing = {}, None, False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _, self.ch = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(12)
            pygame.mixer.set_reserved(1)
            self.channel = pygame.mixer.Channel(0)
            self._build()
        except Exception:                      # silence is better than not starting
            self.sounds, self.tune = {}, None

    def _sound(self, samples):
        buf = array.array("h")
        for v in samples:
            buf.extend([int(max(-1.0, min(1.0, v)) * 30000)] * self.ch)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _note(self, midi, dur, wave="tri", vol=0.4, decay=3.0):
        n, step = int(self.rate * dur), freq(midi) / self.rate
        out = []
        for i in range(n):
            p = (i * step) % 1.0
            s = (1.0 if p < 0.5 else -1.0) if wave == "square" else 4 * abs(p - 0.5) - 1
            out.append(s * vol * math.exp(-decay * i / n) * min(1.0, i / 60, (n - i) / 120))
        return out

    def _run(self, notes, step, **kw):
        return [v for m in notes for v in self._note(m, step, **kw)]

    def _noise(self, dur, vol, smooth=1):
        rng, n, out, v = random.Random(5), int(self.rate * dur), [], 0.0
        for i in range(n):
            if i % smooth == 0:
                v = rng.uniform(-1, 1)
            out.append(v * vol * (1 - i / n) ** 2)
        return out

    def _build(self):
        s = self._sound
        glass = [a + b for a, b in zip(self._noise(0.24, 0.4), self._run((96, 91, 99, 93), 0.06, vol=0.2))]
        self.sounds = {
            "throw": s(self._noise(0.09, 0.25, 3)),
            "thud": s(self._note(40, 0.08, "tri", 0.6, 4)),
            "deliver": s(self._run((76, 83, 88), 0.055, wave="square", vol=0.16)),
            "smash": s(glass),
            "crash": s(self._noise(0.45, 0.6, 9) + self._run((43, 36), 0.1, vol=0.5)),
            "hop": s(self._run((60, 67), 0.04, vol=0.35)),
            "bell": s(self._run((100, 100, 100), 0.08, wave="square", vol=0.14)),
            "bundle": s(self._run((72, 79, 84), 0.05, vol=0.4)),
            "catch": s(self._run((84, 91), 0.05, vol=0.4)),
            "miss": s(self._run((55, 49), 0.14, wave="square", vol=0.16)),
            "empty": s(self._note(48, 0.07, "square", 0.14)),
            "menu": s(self._note(84, 0.03, "square", 0.12)),
            "cheer": s(self._run((72, 76, 79, 76, 79, 84), 0.11, wave="square", vol=0.2)),
        }
        # an original bouncy loop: melody over a walking bass, eight bars of eighth notes
        lead = [76, 0, 79, 76, 74, 72, 74, 0, 72, 0, 76, 79, 81, 0, 79, 0,
                77, 0, 81, 77, 76, 74, 76, 0, 74, 76, 77, 79, 83, 0, 79, 0,
                76, 0, 79, 76, 74, 72, 74, 0, 72, 0, 76, 79, 84, 0, 83, 81,
                79, 0, 77, 76, 74, 0, 79, 0, 72, 0, 67, 0, 72, 0, 0, 0]
        roots = (48, 45, 41, 43, 48, 45, 43, 48)
        mix = []
        for i, note in enumerate(lead):
            bass = roots[i // 8] + (0, 7, 12, 7)[i % 4]
            a = self._note(note, 0.17, "square", 0.07, 2.0) if note else [0.0] * int(self.rate * 0.17)
            b = self._note(bass, 0.17, "tri", 0.2, 2.0)
            mix += [x + y for x, y in zip(a, b)]
        self.tune = s(mix)

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()

    def music(self, on):
        if not self.tune or on == self.playing:
            return
        self.playing = on
        if on:
            self.channel.play(self.tune, loops=-1)
        else:
            self.channel.stop()
