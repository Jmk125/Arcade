"""Synthesised chimes and an original background tune (no audio files)."""
import array
import math

import pygame

RATE = 22050


def freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


class Audio:
    def __init__(self):
        self.ok = False
        self.sounds = {}
        self.tune = None
        self.channel = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512)
            self.rate, _, self.ch = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(12)
            pygame.mixer.set_reserved(1)
            self.channel = pygame.mixer.Channel(0)
            self._build()
            self.ok = True
        except Exception:
            pass

    def _sound(self, samples):
        buf = array.array("h")
        for v in samples:
            iv = int(max(-1.0, min(1.0, v)) * 30000)
            buf.extend([iv] * self.ch)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _note(self, midi, dur, wave="tri", vol=0.4, decay=3.0):
        n = int(self.rate * dur)
        f = freq(midi) / self.rate
        out = [0.0] * n
        for i in range(n):
            p = (i * f) % 1.0
            if wave == "square":
                s = 1.0 if p < 0.5 else -1.0
            elif wave == "tri":
                s = 4 * abs(p - 0.5) - 1
            else:
                s = math.sin(p * 6.2832)
            out[i] = s * vol * math.exp(-decay * i / n) * min(1.0, i / 60, (n - i) / 120)
        return out

    def _run(self, notes, step, **kw):
        out = []
        for m in notes:
            out += self._note(m, step, **kw)
        return out

    def _build(self):
        s = self._sound
        self.sounds = {
            "move": s(self._note(76, 0.025, "square", 0.12)),
            "cycle": s(self._run((79, 86), 0.025, wave="square", vol=0.14)),
            "land": s(self._note(45, 0.09, "tri", 0.6, 5)),
            "select": s(self._run((72, 79, 84), 0.05, vol=0.4)),
            "menu": s(self._note(84, 0.03, "square", 0.12)),
            "level": s(self._run((72, 76, 79, 84, 88), 0.07, wave="square", vol=0.2)),
            "rise": s(self._run((43, 41, 38), 0.07, vol=0.6)),
            "prism": s(self._run((72, 76, 79, 83, 88, 91, 95, 100), 0.045, wave="sine", vol=0.4)),
            "dead": s(self._run((67, 62, 58, 51), 0.2, vol=0.45)),
            "cleared": s(self._run((72, 76, 79, 76, 79, 84), 0.1, wave="square", vol=0.22)),
        }
        for chain in range(1, 7):                  # chimes climb with each step of a chain
            base = 72 + chain * 2
            self.sounds["match%d" % chain] = s(self._run((base, base + 4, base + 7, base + 12), 0.055, wave="sine", vol=0.45, decay=1.5))
        self.tune = s(self._tune())

    def _tune(self):
        """Eight bars, D minor, a slow arpeggio under a simple melody."""
        beat = 0.25
        chords = ((50, 57, 62, 65), (46, 53, 58, 62), (48, 55, 60, 64), (45, 52, 57, 61)) * 2
        melody = (74, 0, 77, 76, 74, 0, 69, 0, 70, 0, 74, 72, 70, 0, 65, 0, 72, 0, 76, 74, 72, 0, 67, 0, 69, 73, 76, 0, 81, 0, 79, 76,
                  77, 0, 81, 79, 77, 76, 74, 0, 74, 0, 77, 74, 70, 0, 69, 0, 72, 74, 76, 0, 79, 76, 72, 0, 73, 0, 76, 0, 69, 0, 0, 0)
        step = int(self.rate * beat)
        mix = [0.0] * (step * len(melody))

        def add(at, samples, ):
            for i, v in enumerate(samples):
                if at + i < len(mix):
                    mix[at + i] += v

        for i, m in enumerate(melody):
            chord = chords[i // 8]
            add(i * step, self._note(chord[(0, 2, 3, 2, 1, 2, 3, 2)[i % 8]], beat, "tri", 0.22, 2.0))
            if i % 8 == 0:
                add(i * step, self._note(chord[0] - 12, beat * 8, "sine", 0.22, 1.2))
            if m:
                add(i * step, self._note(m, beat * 1.6, "square", 0.07, 2.5))
        return mix

    def play(self, name, volume):
        if self.ok and name in self.sounds:
            s = self.sounds[name]
            s.set_volume(volume)
            s.play()

    def music(self, on, volume):
        if not self.ok:
            return
        if on and volume > 0:
            if not self.channel.get_busy():
                self.channel.play(self.tune, loops=-1)
            self.channel.set_volume(volume * 0.7)
        else:
            self.channel.stop()
