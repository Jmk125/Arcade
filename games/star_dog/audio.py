"""Sound effects and music, made from scratch with numbers."""
import array
from pathlib import Path
from functools import lru_cache
import math
import random

import pygame

RATE = 22050


def note(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def sweep(start, end, length, volume=0.4, square=True, noise=0.0, seed=1):
    rng = random.Random(seed)
    out, phase = [], 0.0
    total = int(RATE * length)
    for i in range(total):
        k = i / total
        phase += (start + (end - start) * k) / RATE
        v = (1.0 if phase % 1 < 0.5 else -1.0) if square else math.sin(phase * math.tau)
        if noise:
            v = v * (1 - noise) + rng.uniform(-1, 1) * noise
        out.append(v * volume * (1 - k) ** 1.4)
    return out


def blaster(high, low, seconds, gain):
    # A bright attack over two detuned, falling pulses.
    body=sweep(high,low,seconds,gain*.72,False)
    sub=sweep(high*.51,low*.48,seconds,gain*.54,False)
    click=sweep(high*1.7,low,seconds,gain*.39,True,.12)
    return [a+b+c*(1-i/len(body))**4 for i,(a,b,c) in enumerate(zip(body,sub,click))]


def tune():
    """A four-bar heroic loop: bass, lead and a soft drum."""
    beat = 60 / 138 / 2                                  # one eighth note
    bass = [45, 45, 57, 45, 45, 57, 45, 57, 41, 41, 53, 41, 41, 53, 41, 53,
            48, 48, 60, 48, 48, 60, 48, 60, 43, 43, 55, 43, 43, 55, 47, 55]
    lead = [69, 0, 76, 0, 74, 72, 74, 76, 72, 0, 69, 0, 0, 65, 69, 72,
            76, 0, 79, 0, 76, 74, 72, 74, 71, 0, 67, 0, 71, 74, 79, 0]
    step = int(RATE * beat)
    out = [0.0] * (step * len(bass))
    rng = random.Random(5)
    for i, (b, m) in enumerate(zip(bass, lead)):
        for k in range(step):
            t, fade = k / RATE, 1 - k / step
            v = (1 if (note(b) * t) % 1 < 0.5 else -1) * 0.09 * (0.4 + 0.6 * fade)
            if m:
                v += (1 if (note(m) * t) % 1 < 0.25 else -1) * 0.07 * (0.3 + 0.7 * fade)
            if i % 2 == 0 and k < step // 3:
                v += rng.uniform(-1, 1) * 0.08 * (1 - k / (step / 3))
            out[i * step + k] = v
    return out


MUSIC_DIR = Path(__file__).with_name("music")
FLIGHT = ("liftoff", "aurora", "salvage", "afterburn", "relic", "midnight",
          "aurora", "midnight", "liftoff", "midnight", "salvage", "afterburn", "relic", "fracture")


def battle_track(stage):
    return "intercept" if stage in (0, 1, 5, 6, 7, 8, 9) else "colossus"


def score_for(world):
    if world.stage==4 and world.mission.escape and not world.encounter:return 'fracture'
    if world.stage==13:
        from edge import TRACKS
        return "awaken" if world.mission.section==9 and world.encounter.life==9 else TRACKS[world.mission.section]
    if getattr(world,"rift",None) and world.rift.in_undertow:return "undertow"
    if world.encounter is not None or world.boss is not None:
        return battle_track(world.stage)
    return FLIGHT[world.stage]


class Audio:
    def __init__(self):
        self.ok = bool(pygame.mixer.get_init())
        self.sounds, self.track, self.decks = {}, None, ()
        if not self.ok:
            return
        try:
            self.channels = pygame.mixer.get_init()[2]
            pygame.mixer.set_num_channels(12)
            pygame.mixer.set_reserved(1)
            make = self.make
            self.sounds = {
                "flyby": make(sweep(880,290,.14,.085,square=False)),
                "laser": make(sweep(1500, 500, 0.09, 0.18)),
                "twin": make(blaster(1620,530,.105,.16)),
                "super": make(blaster(1280,295,.115,.18)),
                "nova": make(blaster(1830,190,.084,.17)),
                "rupture": make(sweep(350,65,.26,.32,False,.63)),
                "detonate": make(sweep(142,26,1.6,.67,False,.62)),
                "boom": make(sweep(220, 40, 0.45, 0.45, noise=0.75)),
                "chip": make(sweep(420, 260, 0.06, 0.3, noise=0.4)),
                "clink": make(sweep(1900, 1700, 0.08, 0.2, square=False)),
                "hurt": make(sweep(260, 70, 0.3, 0.45, noise=0.3)),
                "roll": make(sweep(300, 900, 0.22, 0.14, noise=0.6)),
                "ring": make(sweep(880, 1760, 0.22, 0.25, square=False)),
                "pickup": make(sweep(520, 1040, 0.2, 0.22)),
                "bark": make(sweep(330, 150, 0.14, 0.55, noise=0.35) + [0.0] * 1500 + sweep(380, 140, 0.2, 0.55, noise=0.35)),
                "radio": make(sweep(900, 900, 0.05, 0.14) + sweep(1200, 1200, 0.05, 0.14)),
                "snore": make(sweep(86,52,.93,.27,False,.11)+sweep(68,112,.48,.13,False,.08)),
                "squeak": make(sweep(760,2150,.056,.36,False)+sweep(1900,640,.11,.37,False)),
                "sonar": make(sweep(1150,1060,.48,.22,False)),
                "thunder": make(sweep(110,23,1.35,.52,False,.63)),
                "menu": make(sweep(660, 660, 0.06, 0.2)),
            }
            self.decks = (pygame.mixer.Channel(0),)
        except pygame.error:
            self.ok = False

    def make(self, samples):
        data = array.array("h")
        for v in samples:
            x = int(max(-1.0, min(1.0, v)) * 32000)
            data.extend([x] * self.channels)
        return pygame.mixer.Sound(buffer=data.tobytes())

    def play(self, name):
        if self.ok and name in self.sounds:
            self.sounds[name].play()

    def echo(self,name):
        if self.ok and name in ("laser","twin","super","nova","boom","rupture"):
            cache=self.__dict__.setdefault("echoes",{})
            if name not in cache:
                src=self.sounds[name].get_raw()
                pad=bytes(int(pygame.mixer.get_init()[0]*.17)*2*pygame.mixer.get_init()[2])
                cache[name]=pygame.mixer.Sound(buffer=pad+src)
                cache[name].set_volume(.24)
            cache[name].play()

    @lru_cache(maxsize=3)
    def load_track(self, name):
        try:
            return pygame.mixer.Sound(str(MUSIC_DIR / (name + ".ogg")))
        except (pygame.error, OSError):
            return self.make(tune())

    def flight_music(self, world, preload=False):
        if not self.ok:
            return
        if preload:
            # Decode both before takeoff, never during the boss reveal.
            self.load_track(FLIGHT[world.stage])
            self.load_track(battle_track(world.stage))
            if world.stage==2:self.load_track("undertow")
        if world.stage in (4,9) and world.mission.silence:
            self.stop_music()
            return
        self.start_music(score_for(world))

    def start_music(self, name="somnia"):
        if not self.ok or self.track == name:
            return
        sound = self.load_track(name)
        # Never layer the flight and combat scores, even on rapid changes.
        deck = self.decks[0]
        deck.stop()
        deck.set_volume(.55)
        deck.play(sound, loops=0 if name=="victory" else -1, fade_ms=80)
        self.track = name

    def pause_music(self, paused):
        for deck in self.decks:
            if paused:
                deck.pause()
            else:
                deck.unpause()

    def stop_music(self):
        for deck in self.decks:
            deck.stop()
        self.track = None
