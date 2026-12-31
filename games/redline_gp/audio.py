"""Redline GP's engine note, sounds and menu tune, all made from scratch in code."""
import array
import math
import random

import pygame

NOTES = 20          # steps of engine pitch from idle to the top of a gear


def freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


class Audio:
    def __init__(self):
        self.sounds, self.engines, self.tune = {}, [], None
        self.note, self.playing = [None, None], False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _, self.ch = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(12)
            pygame.mixer.set_reserved(5)
            self.motors = [(pygame.mixer.Channel(k), pygame.mixer.Channel(k + 1)) for k in (0, 2)]
            self.music_channel = pygame.mixer.Channel(4)
            self.turn = [0, 0]
            self._build()
        except Exception:                      # silence is better than not starting
            self.sounds, self.engines, self.tune = {}, [], None

    def _sound(self, samples):
        buf = array.array("h")
        for v in samples:
            buf.extend([int(max(-1.0, min(1.0, v)) * 30000)] * self.ch)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _engine(self, hz):
        """A loop of whole cycles, so it repeats without a click."""
        period = max(2, int(round(self.rate / hz)))
        one = []
        for i in range(period):
            p = i / period
            one.append(0.55 * (2 * p - 1) + 0.3 * (1.0 if (p * 2) % 1 < 0.35 else -1.0)
                       + 0.15 * math.sin(2 * math.pi * p * 4))
        cycles = max(4, int(self.rate * 0.25 / period)) // 2 * 2
        return [v * 0.17 * (1.0 if c % 2 else 0.82) for c in range(cycles) for v in one]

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
        self.engines = [s(self._engine(55 * 2 ** (k / 9.0))) for k in range(NOTES)]
        self.sounds = {
            "light": s(self._note(69, 0.22, "square", 0.22, 1.0)),
            "go": s(self._note(81, 0.55, "square", 0.25, 1.5)),
            "shutter": s(self._noise(.065,.45,2)),
            "pass": s(self._engine(178) + self._engine(212)),
            "bump": s(self._noise(0.18, 0.6, 12)),
            "rough": s(self._noise(0.3, 0.3, 30)),
            "lap": s(self._run((79, 86), 0.08, wave="square", vol=0.18)),
            "final": s(self._run((79, 86, 79, 86, 91), 0.08, wave="square", vol=0.2)),
            "flag": s(self._run((72, 76, 79, 84, 0 + 79, 84), 0.11, wave="square", vol=0.2)),
            "menu": s(self._note(84, 0.03, "square", 0.12)),
        }
        # an original driving loop for the menus: eighth notes over a pumping bass
        lead = [69, 0, 72, 76, 0, 74, 72, 0, 67, 0, 71, 74, 0, 72, 71, 0,
                65, 0, 69, 72, 76, 0, 74, 72, 71, 72, 74, 0, 76, 0, 0, 0]
        roots = (45, 43, 41, 40)
        mix = []
        for i, note in enumerate(lead):
            bass = roots[i // 8] + (0 if i % 2 == 0 else 12)
            a = self._note(note, 0.15, "square", 0.08, 2.0) if note else [0.0] * int(self.rate * 0.15)
            b = self._note(bass, 0.15, "tri", 0.22, 2.0)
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
            self.music_channel.play(self.tune, loops=-1)
        else:
            self.music_channel.stop()

    def engine(self, revs, who=0, volume=1.0):
        """Follow one player's revs (0 to 1), crossfading between two channels; None switches it off."""
        if not self.engines:
            return
        if revs is None:
            if self.note[who] is not None:
                for m in self.motors[who]:
                    m.stop()
                self.note[who] = None
            return
        note = max(0, min(NOTES - 1, int(revs * NOTES)))
        if note != self.note[who]:
            self.motors[who][self.turn[who]].fadeout(60)
            self.turn[who] = 1 - self.turn[who]
            channel = self.motors[who][self.turn[who]]
            channel.play(self.engines[note], loops=-1, fade_ms=40)
            channel.set_volume(volume)
            self.note[who] = note
