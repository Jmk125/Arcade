#!/usr/bin/env python3
"""
Retro arcade launcher (EmulationStation-style) for Raspberry Pi, written in pygame.

Drop each game in its own folder under  games/  -- the launcher finds it automatically.
  games/space_blaster/main.py          <- required (or set "entry" in game.json)
  games/space_blaster/game.json        <- optional: {"title": "...", "description": "...", "cover": "cover.png"}
  games/space_blaster/cover.png        <- optional box art (any size, shown at ~2:1)

Controls: arrows/WASD + Enter/Space, or a gamepad (D-pad/stick + A).  Esc / B = system menu (themes live there).
"""
import colorsys
import json
import math
import os
import random
import subprocess
import sys
import threading
import time
import traceback
import zlib
from array import array
from pathlib import Path

os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")      # stay put (not minimized) while a game is in front
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")   # gamepad still readable while a game is in front

import pygame

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import updater
import padmap
import padsetup
import modern
import skins
GAMES_DIR = Path(os.environ.get("ARCADE_GAMES", ROOT / "games"))
LOG_DIR = ROOT / "logs"
STATS_FILE = ROOT / "stats.json"
SETTINGS_FILE = ROOT / "settings.json"  # saved theme choice
CONFIG_FILE = ROOT / "config.json"      # optional: {"title": "DAD'S ARCADE"}

W, H = 480, 270                         # internal resolution, scaled up chunky
FPS = 30

# gamepad buttons (SDL numbering for most pads: 0=A 1=B 2=X 3=Y 6=Select 7=Start)
BTN_SELECT = {0, 2, 7}
BTN_MENU = {1, 3, 6}

# ----------------------------------------------------------------------------- themes
# kind: "synth" (neon grid), "win98" (bevelled windows + taskbar), "flat" (plain framed panels),
#       "modern" (smooth rounded cards, drawn at full resolution: see modern.py),
#       "console" (a light grey 16-bit game console with purple buttons),
#       "cart" (a grey and black 8-bit console with red buttons),
#       "wood", "vector", "marquee", "black16" (see skins.py)
THEMES = {
    "synth": dict(
        name="SYNTHWAVE", kind="synth", bg1=(6, 2, 24), bg2=(40, 8, 70), panel=(14, 8, 40, 215),
        border=(64, 224, 255), bw=2, text=(190, 170, 240), text_sel=(255, 224, 64), dim=(120, 105, 170),
        hint=(190, 170, 240), title=(255, 224, 64), accent=(64, 224, 255), sel_fill=(120, 20, 90),
        sel_border=(255, 64, 160), warn=(255, 64, 160), new=(255, 64, 160), body=(245, 240, 255),
        scan=55, shadow=True, upper=True, tint=None),
    "win98": dict(
        name="WINDOWS 98", kind="win98", bg1=(0, 128, 128), bg2=(0, 128, 128), panel=(192, 192, 192, 255),
        border=(0, 0, 0), bw=1, text=(0, 0, 0), text_sel=(255, 255, 255), dim=(128, 128, 128),
        hint=(0, 0, 0), title=(255, 255, 255), accent=(0, 0, 128), sel_fill=(0, 0, 128),
        sel_border=(0, 0, 128), warn=(200, 0, 0), new=(200, 0, 0), body=(0, 0, 0),
        scan=0, shadow=False, upper=False, tint=None),
    "terminal": dict(
        name="GREEN TERMINAL", kind="flat", bg1=(0, 6, 0), bg2=(0, 18, 0), panel=(0, 8, 0, 255),
        border=(40, 200, 40), bw=1, text=(51, 255, 51), text_sel=(0, 12, 0), dim=(30, 120, 30),
        hint=(40, 200, 40), title=(80, 255, 80), accent=(51, 255, 51), sel_fill=(51, 255, 51),
        sel_border=(51, 255, 51), warn=(255, 255, 255), new=(255, 255, 255), body=(40, 220, 40),
        scan=95, shadow=False, upper=True, tint=((0, 14, 0), (70, 255, 70))),
    "gameboy": dict(
        name="GAME BOY", kind="flat", bg1=(155, 188, 15), bg2=(155, 188, 15), panel=(139, 172, 15, 255),
        border=(15, 56, 15), bw=2, text=(15, 56, 15), text_sel=(155, 188, 15), dim=(48, 98, 48),
        hint=(15, 56, 15), title=(15, 56, 15), accent=(15, 56, 15), sel_fill=(15, 56, 15),
        sel_border=(15, 56, 15), warn=(15, 56, 15), new=(15, 56, 15), body=(15, 56, 15),
        scan=0, shadow=False, upper=True, tint=((15, 56, 15), (155, 188, 15))),
    "c64": dict(
        name="COMMODORE 64", kind="flat", bg1=(120, 105, 196), bg2=(120, 105, 196), panel=(64, 49, 141, 255),
        border=(120, 105, 196), bw=1, text=(150, 138, 224), text_sel=(64, 49, 141), dim=(104, 90, 180),
        hint=(150, 138, 224), title=(190, 180, 250), accent=(150, 138, 224), sel_fill=(150, 138, 224),
        sel_border=(190, 180, 250), warn=(255, 255, 255), new=(255, 255, 255), body=(190, 180, 250),
        scan=35, shadow=False, upper=True, tint=((40, 28, 110), (200, 190, 255))),
    "eightbit": dict(
        name="8-BIT CLASSIC", kind="cart", bg1=(78, 76, 78), bg2=(78, 76, 78), panel=(14, 13, 15, 255),
        border=(150, 148, 146), bw=2, text=(214, 212, 208), text_sel=(255, 255, 255), dim=(132, 130, 128),
        hint=(206, 204, 200), title=(196, 30, 40), accent=(236, 66, 70), sel_fill=(188, 28, 40),
        sel_border=(240, 90, 90), warn=(255, 120, 100), new=(255, 196, 80), body=(190, 188, 184),
        scan=0, shadow=False, upper=True, tint=None),
    "super16": dict(
        name="SUPER 16-BIT", kind="console", bg1=(216, 214, 224), bg2=(184, 181, 196), panel=(238, 237, 243, 255),
        border=(122, 117, 138), bw=2, text=(66, 58, 96), text_sel=(255, 255, 255), dim=(114, 108, 138),
        hint=(70, 58, 112), title=(82, 58, 146), accent=(104, 78, 176), sel_fill=(104, 78, 176),
        sel_border=(68, 48, 124), warn=(172, 36, 84), new=(166, 52, 144), body=(72, 66, 94),
        scan=0, shadow=False, upper=True, tint=None),
    "black16": dict(
        name="BLACK 16-BIT", kind="black16", bg1=(8, 8, 11), bg2=(8, 8, 11), panel=(20, 20, 26, 255),
        border=(96, 98, 110), bw=1, text=(208, 210, 222), text_sel=(255, 255, 255), dim=(120, 122, 136),
        hint=(176, 178, 190), title=(236, 238, 246), accent=(96, 150, 255), sel_fill=(36, 92, 214),
        sel_border=(110, 160, 255), warn=(255, 92, 100), new=(255, 92, 100), body=(186, 188, 200),
        scan=0, shadow=False, upper=True, tint=None),
    "woodgrain": dict(
        name="WOODGRAIN 1977", kind="wood", bg1=(112, 68, 36), bg2=(112, 68, 36), panel=(24, 18, 14, 255),
        border=(196, 160, 96), bw=1, text=(240, 222, 184), text_sel=(24, 14, 8), dim=(150, 122, 90),
        hint=(240, 214, 160), title=(246, 226, 180), accent=(244, 160, 48), sel_fill=(232, 112, 32),
        sel_border=(246, 214, 80), warn=(255, 110, 80), new=(246, 214, 80), body=(214, 196, 160),
        scan=0, shadow=False, upper=True, tint=None),
    "vector": dict(
        name="VECTOR", kind="vector", bg1=(0, 2, 6), bg2=(0, 2, 6), panel=(0, 6, 14, 255),
        border=(170, 236, 255), bw=1, text=(140, 214, 246), text_sel=(255, 255, 255), dim=(70, 118, 150),
        hint=(120, 190, 226), title=(232, 250, 255), accent=(170, 236, 255), sel_fill=(10, 46, 72),
        sel_border=(255, 255, 255), warn=(255, 150, 120), new=(150, 255, 190), body=(176, 222, 240),
        scan=0, shadow=False, upper=True, tint=None),
    "marquee": dict(
        name="ARCADE MARQUEE", kind="marquee", bg1=(46, 8, 22), bg2=(46, 8, 22), panel=(20, 14, 40, 255),
        border=(250, 206, 90), bw=1, text=(236, 224, 250), text_sel=(40, 10, 20), dim=(140, 120, 170),
        hint=(252, 222, 140), title=(196, 24, 48), accent=(250, 196, 60), sel_fill=(250, 196, 60),
        sel_border=(255, 244, 190), warn=(255, 110, 120), new=(120, 232, 200), body=(212, 200, 232),
        scan=0, shadow=False, upper=True, tint=None),
    "modern_dark": dict(
        name="MODERN DARK", kind="modern", bg1=(13, 15, 21), bg2=(23, 27, 38), panel=(29, 33, 45),
        border=(48, 54, 72), bw=1, text=(200, 206, 220), text_sel=(255, 255, 255), dim=(126, 135, 158),
        hint=(126, 135, 158), title=(246, 248, 253), accent=(112, 150, 255), sel_fill=(79, 112, 235),
        sel_border=(79, 112, 235), warn=(255, 112, 112), new=(74, 208, 162), body=(168, 176, 196),
        scan=0, shadow=False, upper=False, tint=None, drop=70, shade=165),
    "modern_light": dict(
        name="MODERN LIGHT", kind="modern", bg1=(246, 247, 251), bg2=(229, 233, 242), panel=(255, 255, 255),
        border=(218, 223, 234), bw=1, text=(52, 59, 76), text_sel=(255, 255, 255), dim=(122, 131, 152),
        hint=(122, 131, 152), title=(20, 24, 36), accent=(48, 94, 226), sel_fill=(48, 94, 226),
        sel_border=(48, 94, 226), warn=(204, 46, 58), new=(10, 134, 92), body=(82, 90, 110),
        scan=0, shadow=False, upper=False, tint=None, drop=26, shade=110),
}
THEME_ORDER = ["synth", "win98", "terminal", "gameboy", "c64", "eightbit", "super16", "black16",
               "woodgrain", "vector", "marquee", "modern_dark", "modern_light"]

COVER_W, COVER_H = 208, 96


# ----------------------------------------------------------------------------- data
def find_entry(folder: Path):
    """Pick the file that starts a game: main.py, <foldername>.py, the only .py, or the biggest runnable one."""
    pys = [p for p in folder.glob("*.py") if p.name != "__init__.py"]
    names = {p.name.lower(): p.name for p in pys}
    for n in ("main.py", "__main__.py", folder.name.lower() + ".py", "game.py", "run.py", "start.py"):
        if n in names:
            return names[n]
    if len(pys) == 1:
        return pys[0].name
    runnable = []
    for p in pys:
        try:
            src = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "__main__" in src and "pygame" in src:
            runnable.append((len(src), p.name))
    return max(runnable)[1] if runnable else None


class Game:
    def __init__(self, folder: Path):
        self.path = folder
        self.key = folder.name
        meta = {}
        mj = folder / "game.json"
        if mj.exists():
            try:
                meta = json.loads(mj.read_text(encoding="utf-8"))
            except Exception:
                pass
        self.entry = meta.get("entry") or find_entry(folder)
        self.title = meta.get("title") or folder.name.replace("_", " ").replace("-", " ").title()
        self.desc = meta.get("description", "")
        cover = meta.get("cover")
        if not cover:
            for n in ("cover.png", "cover.jpg", "cover.jpeg"):
                if (folder / n).exists():
                    cover = n
                    break
        self.cover_file = folder / cover if cover else None
        self.base_cover = None      # untinted cover, built once a display exists
        self.covers = {}            # per-theme (tinted) cache


def discover():
    games = []
    if GAMES_DIR.is_dir():
        for d in sorted(GAMES_DIR.iterdir(), key=lambda p: p.name.lower()):
            if d.is_dir() and not d.name.startswith((".", "_")):
                g = Game(d)
                if g.entry and (d / g.entry).exists():
                    games.append(g)
    return games


def games_signature():
    """Cheap fingerprint of the games folder, so the menu can notice games being added or changed."""
    sig = []
    try:
        for d in GAMES_DIR.iterdir():
            if d.is_dir() and not d.name.startswith((".", "_")):
                parts = [d.name]
                for n in ("game.json", "cover.png", "cover.jpg", "cover.jpeg", "main.py"):
                    try:
                        parts.append(str((d / n).stat().st_mtime_ns))
                    except OSError:
                        parts.append("-")
                sig.append("|".join(parts))
    except OSError:
        pass
    return tuple(sorted(sig))


def load_json(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def grayscale(surf):
    if hasattr(pygame.transform, "grayscale"):      # pygame >= 2.1.4
        return pygame.transform.grayscale(surf)
    out = surf.copy()
    for y in range(surf.get_height()):
        for x in range(surf.get_width()):
            r, g, b, *_ = surf.get_at((x, y))
            v = (r * 30 + g * 59 + b * 11) // 100
            out.set_at((x, y), (v, v, v))
    return out


def tint(surf, dark, light):
    """Map a picture onto a two-colour ramp (dark -> light)."""
    out = pygame.Surface(surf.get_size())
    out.fill([light[i] - dark[i] for i in range(3)])
    out.blit(grayscale(surf), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    out.fill(dark, special_flags=pygame.BLEND_RGB_ADD)
    return out


class Fnt:
    """A font whose sizes are measured in canvas units but rendered at the screen's real resolution."""
    def __init__(self, app, key):
        self.app, self.key = app, key

    def _hi(self):
        return self.app.hifont(self.key)

    def size(self, s):
        w, h = self._hi().size(s)
        return w / self.app.S, h / self.app.S

    def get_height(self):
        return self._hi().get_height() / self.app.S

    def get_linesize(self):
        return self._hi().get_linesize() / self.app.S


# ----------------------------------------------------------------------------- app
class App:
    def __init__(self):
        self.games = discover()
        self.games_sig = games_signature()
        self.next_scan = time.time() + 4
        self.upd = dict(state="idle")          # game updates from GitHub (see updater.py)
        self.upd_sel = 0
        self.upd_busy = False
        self.upd_ok = updater.enabled(ROOT)[0]
        self.upd_next = time.time() + 25      # first quiet check shortly after boot, once the network is up
        self.restart_after = False
        self.stats = load_json(STATS_FILE, {})
        self.settings = load_json(SETTINGS_FILE, {})
        self.title_raw = load_json(CONFIG_FILE, {}).get("title", "Arcade")
        self.theme_key = self.settings.get("theme", "synth")
        if self.theme_key not in THEMES:
            self.theme_key = "synth"
        last = self.stats.get("_last")
        self.sel = next((i for i, g in enumerate(self.games) if g.key == last), 0)
        self.top = 0
        self.mode = "list"            # list | menu | themes | update | pad | pick | setup
        self.pad_sel = 0
        self.setup_run = None         # the controller picking screen or walk-through, while one is open
        self.held_since = None        # a button held a long time opens controller setup (rescue for bad wiring)
        self.menu_sel = 0
        self.theme_sel = 0
        self.theme_prev = self.theme_key
        self.notice = ("", 0.0)
        self.axis_state = {}
        self.joys = {}
        self.running = True
        self.after_exit = None        # command to run once we've shut the display down
        self.just_launched = False
        self.setup()

    @property
    def th(self):
        return THEMES[self.theme_key]

    # ---- lifecycle -------------------------------------------------------
    def setup(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.mouse.set_visible(False)
        if os.environ.get("ARCADE_WINDOWED"):                       # handy for testing on a PC
            w, h = (int(v) for v in os.environ.get("ARCADE_SIZE", "1280x720").split("x"))
            self.display = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        else:
            self.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.canvas = self.screen = pygame.Surface((W, H))         # all the pixel art is drawn here, then scaled up
        pygame.display.set_caption("Arcade")
        self.window = None          # SDL window handle, made after the first game (see launch)
        pygame.key.set_repeat(320, 90)
        self.update_scale()

        font = ROOT / "assets" / "font.ttf"          # optional: drop in a pixel font such as "Press Start 2P"
        self.font_path = str(font) if font.exists() else None
        self.sizes = dict(big=16, med=10, small=8, tiny=8) if self.font_path else dict(big=44, med=26, small=21, tiny=17)
        self.f_big, self.f_med, self.f_small, self.f_tiny = (Fnt(self, k) for k in ("big", "med", "small", "tiny"))
        self.hi_fonts, self.text_cache, self.texts = {}, {}, []

        self.reload_audio()

        rnd = random.Random(7)
        self.stars = [(rnd.randrange(W), rnd.randrange(0, 150), rnd.random() * 6) for _ in range(70)]
        self.panel = pygame.Surface((10, 10), pygame.SRCALPHA)
        self.apply_theme(self.theme_key)
        self.joys = {}
        for i in range(pygame.joystick.get_count()):
            self._add_joy(i)

    def reload_audio(self):
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.sounds = {
                "move": self._tone([880], 35, 0.12),
                "start": self._tone([523, 659, 784, 1047], 280, 0.2),
                "back": self._tone([392, 330], 120, 0.15),
            }
        except Exception:                 # no sound is better than no launcher
            self.sounds = {}

    def update_scale(self):
        dw, dh = self.display.get_size()
        self.S = min(dw / W, dh / H)

    def hifont(self, key):
        smooth = self.th["kind"] == "modern"
        px = max(6, round((modern.SIZES if smooth else self.sizes)[key] * self.S))
        f = self.hi_fonts.get((smooth, key, px))
        if f is None:
            f = self.hi_fonts[(smooth, key, px)] = modern.font(key, px) if smooth else pygame.font.Font(self.font_path, px)
        return f

    def render_text(self, key, s, color):
        smooth = self.th["kind"] == "modern"
        ck = (smooth, key, self.S, s, color)
        img = self.text_cache.get(ck)
        if img is None:
            if len(self.text_cache) > 600:
                self.text_cache.clear()
            img = self.text_cache[ck] = self.hifont(key).render(s, smooth or not self.font_path, color)
        return img

    def present(self):
        """Scale the canvas up to the real screen, then draw all queued text sharply on top."""
        d = self.display
        dw, dh = d.get_size()
        S = self.S = min(dw / W, dh / H)
        sw, sh = int(W * S), int(H * S)
        ox, oy = (dw - sw) // 2, (dh - sh) // 2
        d.fill((0, 0, 0))
        pygame.transform.scale(self.canvas, (sw, sh), d.subsurface((ox, oy, sw, sh)))
        off = max(1, int(S * 0.6))
        for item in self.texts:
            if item[0] is None:                      # a shape from modern.py
                item[1](d, ox, oy, S)
                continue
            fnt, s, col, (x, y), shadow = item
            px, py = int(ox + x * S), int(oy + y * S)
            if shadow:
                d.blit(self.render_text(fnt.key, s, (0, 0, 0)), (px + off, py + off))
            d.blit(self.render_text(fnt.key, s, col), (px, py))
        self.texts = []
        pygame.display.flip()

    @staticmethod
    def _trect(t):
        f, s, _, (x, y), _ = t
        w, h = f.size(s)
        return pygame.Rect(int(x), int(y), int(w), int(h))

    def apply_theme(self, key):
        self.theme_key = key
        th = self.th
        self.bg = pygame.Surface((W, H))
        for y in range(H):
            t = y / H
            pygame.draw.line(self.bg, [int(th["bg1"][i] + (th["bg2"][i] - th["bg1"][i]) * t) for i in range(3)], (0, y), (W, y))
        self.scan = pygame.Surface((W, H), pygame.SRCALPHA)
        if th["scan"]:
            for y in range(0, H, 2):
                pygame.draw.line(self.scan, (0, 0, 0, th["scan"]), (0, y), (W, y))

    def teardown(self):
        pygame.quit()

    def _tone(self, freqs, ms, vol):
        rate = 22050
        n = int(rate * ms / 1000)
        init = pygame.mixer.get_init()
        ch = init[2] if init else 1
        buf = array("h")
        for i in range(n):
            f = freqs[min(len(freqs) - 1, i * len(freqs) // n)]
            v = 1 if (i * f / rate) % 1 < 0.5 else -1
            sample = int(v * vol * (1 - i / n) * 32767)
            buf.extend([sample] * ch)                  # match however many channels the device gave us
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def snd(self, name):
        s = self.sounds.get(name)
        if s:
            try:
                s.play()
            except Exception:
                self.sounds = {}

    def _add_joy(self, index):
        try:
            j = pygame.joystick.Joystick(index)
            self.joys[j.get_instance_id()] = j
            padmap.view(j)                  # remember its button mapping, if it has one
        except pygame.error:
            pass

    # ---- input -----------------------------------------------------------
    def poll(self):
        acts = []
        events = []
        for e in pygame.event.get():
            if self.mode in ("pick", "setup") and e.type not in (pygame.QUIT, pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                self.setup_run.event(e, time.time())       # the walk-through needs the untranslated controls
            else:
                events += padmap.translate(e)
        for e in events:
            if e.type == pygame.QUIT:
                acts.append("menu")
            elif e.type == pygame.KEYDOWN:
                k = e.key
                if k in (pygame.K_UP, pygame.K_w):
                    acts.append("up")
                elif k in (pygame.K_DOWN, pygame.K_s):
                    acts.append("down")
                elif k in (pygame.K_LEFT, pygame.K_a):
                    acts.append("pgup")
                elif k in (pygame.K_RIGHT, pygame.K_d):
                    acts.append("pgdn")
                elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_z):
                    acts.append("select")
                elif k == pygame.K_ESCAPE:
                    acts.append("menu")
            elif e.type == pygame.JOYDEVICEADDED:
                self._add_joy(e.device_index)
            elif e.type == pygame.JOYDEVICEREMOVED:
                self.joys.pop(e.instance_id, None)
            elif e.type == pygame.JOYHATMOTION:
                x, y = e.value
                acts += [a for a, c in (("up", y == 1), ("down", y == -1), ("pgup", x == -1), ("pgdn", x == 1)) if c]
            elif e.type == pygame.JOYAXISMOTION and e.axis in (0, 1):
                key = (e.instance_id, e.axis)
                prev = self.axis_state.get(key, 0)
                cur = -1 if e.value < -0.6 else 1 if e.value > 0.6 else 0
                self.axis_state[key] = cur
                if cur and cur != prev:
                    if e.axis == 1:
                        acts.append("up" if cur < 0 else "down")
                    else:
                        acts.append("pgup" if cur < 0 else "pgdn")
            elif e.type == pygame.JOYBUTTONDOWN:
                if e.button in BTN_SELECT:
                    acts.append("select")
                elif e.button in BTN_MENU:
                    acts.append("menu")
        return acts

    def handle(self, act):
        n = len(self.games)
        if self.mode in ("pick", "setup"):
            return
        if self.mode == "pad":
            items = self.pad_items()
            if act in ("up", "down"):
                self.pad_sel = (self.pad_sel + (-1 if act == "up" else 1)) % len(items)
                self.snd("move")
            elif act == "menu":
                self.mode = "menu"
                self.snd("back")
            elif act == "select":
                items[self.pad_sel][1]()
            return
        if self.mode == "themes":
            if act in ("up", "down", "pgup", "pgdn"):
                self.theme_sel = (self.theme_sel + (-1 if act in ("up", "pgup") else 1)) % len(THEME_ORDER)
                self.apply_theme(THEME_ORDER[self.theme_sel])      # live preview
                self.snd("move")
            elif act == "select":
                self.settings["theme"] = self.theme_key
                self.save(SETTINGS_FILE, self.settings)
                self.mode = "list"
                self.snd("start")
            elif act == "menu":                                   # cancel -> put the old theme back
                self.apply_theme(self.theme_prev)
                self.mode = "menu"
                self.snd("back")
            return
        if self.mode == "update":
            labels = self.upd_labels()
            if act in ("up", "down") and labels:
                self.upd_sel = (self.upd_sel + (-1 if act == "up" else 1)) % len(labels)
                self.snd("move")
            elif act == "select":
                self.upd_activate()
            elif act == "menu" and not self.upd_busy:
                if self.upd.get("state") in ("done", "undone"):
                    self.upd_finish()
                else:
                    self.mode = "menu"
                    self.snd("back")
            return
        if self.mode == "menu":
            items = self.menu_items()
            if act == "up":
                self.menu_sel = (self.menu_sel - 1) % len(items)
                self.snd("move")
            elif act == "down":
                self.menu_sel = (self.menu_sel + 1) % len(items)
                self.snd("move")
            elif act == "menu":
                self.mode = "list"
                self.snd("back")
            elif act == "select":
                items[self.menu_sel][1]()
            return
        if act == "menu":
            self.mode, self.menu_sel = "menu", 0
            self.snd("back")
        elif not n:
            return
        elif act in ("up", "down", "pgup", "pgdn"):
            step = {"up": -1, "down": 1, "pgup": -6, "pgdn": 6}[act]
            new = self.sel + step
            if abs(step) == 1:
                new %= n
            else:
                new = max(0, min(n - 1, new))
            if new != self.sel:
                self.sel = new
                self.snd("move")
        elif act == "select":
            self.launch(self.games[self.sel])

    def save(self, path, data):
        try:
            path.write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass

    def menu_items(self):
        def resume():
            self.mode = "list"

        def themes():
            self.mode = "themes"
            self.theme_prev = self.theme_key
            self.theme_sel = THEME_ORDER.index(self.theme_key)
            self.snd("start")

        def controller():
            self.mode, self.pad_sel = "pad", 0
            self.snd("start")

        def quit_to(cmd):
            def f():
                self.after_exit = cmd
                self.running = False
            return f

        return [
            ("RESUME", resume),
            ("THEME...", themes),
            ("CONTROLLER...", controller),
            ("UPDATE GAMES" + (" *" if self.upd.get("state") == "available" else ""), self.open_updates),
            ("EXIT TO DESKTOP", quit_to(None)),
            ("RESTART", quit_to(["systemctl", "reboot"])),
            ("SHUT DOWN", quit_to(["systemctl", "poweroff"])),
        ]

    # ---- arcade controller -----------------------------------------------
    def pad_items(self):
        def back():
            self.mode = "menu"
            self.snd("back")

        def reset():
            padmap.clear()
            self.notice = ("CONTROLLER IS BACK TO NORMAL", time.time() + 4)
            self.mode = "list"
            self.snd("start")

        items = [("SET UP BUTTONS", self.open_picker),
                 ("CHOOSE PLAYER 1", lambda: self.open_picker("player1"))]
        if padmap.load() or padmap.chosen():
            items.append(("RESET TO NORMAL", reset))
        return items + [("BACK", back)]

    def open_picker(self, purpose="setup"):
        if not self.joys:
            self.notice = ("NO CONTROLLER FOUND", time.time() + 4)
            self.mode = "list"
            self.snd("back")
            return
        self.setup_run = padsetup.Picker(self.joys, time.time(), purpose)
        self.mode = "pick"
        self.snd("start")

    def open_setup(self, iid):
        self.setup_run = padsetup.Setup(self.joys, time.time(), iid)
        self.mode = "setup"
        self.snd("start")

    def tick_picker(self, now):
        run = self.setup_run
        run.tick(now)
        if not run.result:
            return
        what, iid = run.result
        if what == "setup" and run.purpose == "player1":
            padmap.set_player1(padmap.device_key(self.joys[iid]))
            number = padsetup.order(self.joys).index(iid) + 1
            self.notice = ("CONTROLLER %d IS PLAYER 1" % number, now + 4)
            self.axis_state, self.held_since = {}, None
            self.setup_run, self.mode = None, "list"
            self.snd("start")
        elif what == "setup":
            self.open_setup(iid)
        else:
            self.axis_state, self.held_since = {}, None
            self.setup_run, self.mode = None, "list"
            self.snd("back")

    def tick_setup(self):
        now = time.time()
        if self.mode == "pick":
            self.tick_picker(now)
            return
        if self.mode != "setup":
            down = any(j.get_button(b) for j in self.joys.values() for b in range(j.get_numbuttons()))
            self.held_since = (self.held_since or now) if down else None
            if self.held_since and now - self.held_since > 6 and self.mode in ("list", "menu", "pad"):
                self.held_since = None
                self.open_picker()
            return
        run = self.setup_run
        step = run.step
        run.tick(now)
        if run.step != step:
            self.snd("move")
        if run.done:
            for j in self.joys.values():
                padmap.view(j)
            padmap.reset_state()
            self.axis_state = {}
            self.held_since = None
            self.notice = ("CONTROLLER SAVED" if run.done == "saved" else "CONTROLLER SETUP CANCELLED", now + 4)
            self.setup_run, self.mode = None, "list"
            self.snd("start" if run.done == "saved" else "back")

    def draw_picker(self):
        th, win, run, now = self.th, self.th["kind"] == "win98", self.setup_run, time.time()
        d = pygame.Surface((W, H), pygame.SRCALPHA)
        d.fill((0, 0, 0, 170))
        if th["kind"] != "modern":               # there the card sits straight on the background
            self.screen.blit(d, (0, 0))
        self.texts = []
        rect = pygame.Rect(30, 24, W - 60, H - 48)
        self.box(rect, th["sel_border"] if th["kind"] == "synth" else None, title="Controller setup" if win else None)
        ink = th["text"]
        strong = ink if win else th["accent"]
        player1 = run.purpose == "player1"
        self.centered("WHO IS PLAYER 1?" if player1 else "WHICH CONTROLLER?", self.f_med, strong, 42 if win else 36)
        self.centered("PRESS SOMETHING AND ITS LINE LIGHTS UP", self.f_small, ink, 60)
        ids, saved = padsetup.order(self.joys), padmap.load()
        leader = ids[padmap.first([self.joys[i] for i in ids])] if ids else None
        first = 0
        lit = [n for n, i in enumerate(ids) if i in run.last]
        if len(ids) > 4 and lit:                       # keep the one being pressed on screen
            latest = max(lit, key=lambda n: run.last[ids[n]][1])
            first = max(0, min(latest - 1, len(ids) - 4))
        for row, iid in enumerate(ids[first:first + 4]):
            joy, y = self.joys[iid], 78 + row * 31
            label, when = run.last.get(iid, ("", 0.0))
            on = now - when < 0.4
            r = pygame.Rect(44, y, W - 88, 30)
            if th["kind"] == "modern":
                modern.rect(self, r.inflate(0, -2), th["sel_fill"] if on else th["panel"], 6,
                            th["sel_border"] if on else th["border"])
            else:
                if on:
                    pygame.draw.rect(self.screen, th["sel_fill"], r)
                pygame.draw.rect(self.screen, th["sel_border"] if on else th["dim"], r, 1)
            col = th["text_sel"] if on else ink
            key = padmap.device_key(joy)
            state = "SET UP" if key in saved else "SAME AS ITS TWIN" if key.rsplit("#", 1)[0] + "#0" in saved else "NOT SET UP"
            tag = "  (PLAYER 1)" if iid == leader else ""
            self.text("CONTROLLER %d%s" % (first + row + 1, tag), self.f_med, col, (52, y + 2))
            self.text(self.fit(self.label(joy.get_name()), self.f_tiny, 190), self.f_tiny, col, (52, y + 17))
            right = label if on else state
            self.text(right, self.f_small, col, (W - 52 - self.f_small.size(right)[0], y + 8))
            done = run.progress(iid, now)
            if done:
                if th["kind"] == "modern":
                    modern.rect(self, (r.x + 4, r.bottom - 4, int((r.w - 8) * done), 2), col, 1)
                else:
                    pygame.draw.rect(self.screen, col, (r.x + 1, r.bottom - 3, int((r.w - 2) * done), 2))
        ask = "HOLD A BUTTON ON PLAYER 1'S CONTROLLER" if player1 else "HOLD A BUTTON TO SET THAT ONE UP"
        self.centered(ask, self.f_small, strong, 205)
        self.centered("HOLD THE STICK TO GO BACK", self.f_small, ink, 220)

    def draw_setup(self):
        th, win, run = self.th, self.th["kind"] == "win98", self.setup_run
        d = pygame.Surface((W, H), pygame.SRCALPHA)
        d.fill((0, 0, 0, 170))
        if th["kind"] != "modern":               # there the card sits straight on the background
            self.screen.blit(d, (0, 0))
        self.texts = []
        rect = pygame.Rect(30, 24, W - 60, H - 48)
        self.box(rect, th["sel_border"] if th["kind"] == "synth" else None, title="Controller setup" if win else None)
        ink = th["text"]
        strong = ink if win else th["accent"]
        head = th["accent"] if win else th["title"]
        left = max(0, int(run.deadline - time.time()) + 1)
        if not run.reviewing:
            _, ask, hint = padmap.TARGETS[run.step]
            number = padsetup.order(self.joys).index(run.iid) + 1 if run.iid in self.joys else 0
            self.centered("CONTROLLER %d SETUP  %d OF %d" % (number, run.step + 1, len(padmap.TARGETS)), self.f_small, strong, 46)
            self.centered("PRESS THE ONE YOU WANT FOR", self.f_small, ink, 74)
            self.centered(ask, self.f_big, head, 92)
            self.centered(self.label(hint), self.f_small, ink, 130)
            if run.message:
                self.centered(run.message, self.f_small, strong, 152)
            if not run.touched:
                self.centered("WAITING FOR THE CONTROLLER... %d" % left, self.f_small, ink, 184)
            else:
                self.centered("DON'T HAVE ONE? PRESS A BUTTON YOU ALREADY SET", self.f_small, ink, 178)
                self.centered("OR WAIT %d SECONDS TO SKIP" % left, self.f_small, ink, 193)
            self.centered("KEYBOARD: S SKIP, BACKSPACE REDO, ESC CANCEL", self.f_tiny, th["dim"], 224)
            return
        self.centered("HERE IS WHAT YOU SET", self.f_med, strong, 42 if win else 36)
        shown = [t for t in padmap.TARGETS if t[0] not in padsetup.DPAD[1:]]
        for i, (name, ask, _) in enumerate(shown):
            x, y = (52, 250)[i // 8], 60 + (i % 8) * 15
            s = run.mapping.get(name)
            what = "-" if not s else "#%d" % (s[1] + 1) if s[0] == "b" else "STICK"
            if name == "dup":
                ask, what = "D-PAD", "SET" if all(d in run.mapping for d in padsetup.DPAD) else "PARTLY" if s else "-"
            self.text("%s: %s" % (ask, what), self.f_small, ink if s else th["dim"], (x, y))
        keep = [n for n in ("a", "start") if n in run.mapping]
        yes = " OR ".join({"a": "A", "start": "START"}[n] for n in keep)
        self.centered("PRESS %s TO SAVE" % yes if keep else "PRESS ANY BUTTON TO SAVE", self.f_med, head, 186)
        if keep:
            self.centered("ANY OTHER BUTTON STARTS OVER  (%d)" % left, self.f_small, ink, 214)

    # ---- game updates ----------------------------------------------------
    def upd_start(self, fn, busy_state):
        """Run a (slow) updater step in the background so the menu keeps animating."""
        if self.upd_busy:
            return
        self.upd_busy = True
        self.upd = dict(state=busy_state)
        self.upd_sel = 0

        def work():
            try:
                res = fn(ROOT)
                if res.get("state") == "current":
                    res["ver"] = updater.version(ROOT)
            except Exception as ex:
                res = dict(state="error", msg=str(ex)[:80])
            if res.get("state") in ("offline", "error"):
                self.upd_next = time.time() + 600
            self.upd = res
            self.upd_busy = False
            if res.get("state") == "available" and self.mode == "list":     # found by the quiet background check
                self.notice = ("NEW GAMES AVAILABLE - SEE SYSTEM MENU", time.time() + 8)
        threading.Thread(target=work, daemon=True).start()

    def open_updates(self):
        self.mode = "update"
        self.upd_sel = 0
        self.snd("start")
        if not self.upd_busy:                  # always look again: an earlier answer may be out of date
            self.upd_start(updater.check, "checking")

    def upd_labels(self):
        s = self.upd.get("state")
        if s in ("checking", "applying", "undoing", "idle"):
            return []
        if s == "available":
            return ["UPDATE NOW", "NOT NOW"]
        if s in ("done", "undone"):
            return ["OK"]
        if s == "current":
            return (["UNDO LAST UPDATE"] if updater.can_undo(ROOT) else []) + ["OK"]
        if s in ("offline", "error"):
            return ["TRY AGAIN", "BACK"]
        return ["BACK"]

    def upd_finish(self):
        """Leave the update screen after an update or undo: restart if the launcher itself changed."""
        restart = self.upd.get("restart")
        self.upd = dict(state="idle")
        if restart:
            self.restart_after = True
            self.running = False
        else:
            self.games_sig = None                 # force a rescan: new games appear right away
            self.refresh_games()
            self.mode = "list"
        self.snd("start")

    def upd_activate(self):
        labels = self.upd_labels()
        if not labels:
            return
        lab = labels[min(self.upd_sel, len(labels) - 1)]
        s = self.upd.get("state")
        if lab == "UPDATE NOW":
            self.upd_start(updater.apply, "applying")
        elif lab == "UNDO LAST UPDATE":
            self.upd_start(updater.undo, "undoing")
        elif lab == "TRY AGAIN":
            self.upd_start(updater.check, "checking")
        elif lab == "OK" and s in ("done", "undone"):
            self.upd_finish()
        else:                                      # NOT NOW / BACK / OK
            if s == "available":
                self.upd = dict(state="available", **{k: v for k, v in self.upd.items() if k != "state"})
            self.mode = "menu"
            self.snd("back")

    def draw_update_box(self, t):
        th, win = self.th, self.th["kind"] == "win98"
        u, s, f = self.upd, self.upd.get("state", "idle"), self.f_small
        dots = "." * (1 + int(t * 3) % 3)
        lines = []                                  # (text, theme colour key)
        if s == "checking" or s == "idle":
            lines = [("CHECKING FOR NEW GAMES" + dots, "text")]
        elif s == "applying":
            lines = [("INSTALLING THE UPDATE" + dots, "text"), ("DON'T TURN THE ARCADE OFF", "dim")]
        elif s == "undoing":
            lines = [("GOING BACK A VERSION" + dots, "text")]
        elif s == "available":
            lines = [("NEW UPDATE READY!", "accent")]
            for l in u.get("log", [])[:5]:
                lines.append(("- " + self.fit(l.upper(), f, 340), "text"))
            extra = u.get("behind", 0) - len(u.get("log", [])[:5])
            if extra > 0:
                lines.append(("...AND %d MORE" % extra, "dim"))
        elif s == "current":
            lines = [("YOU HAVE THE LATEST GAMES", "accent"), ("VERSION " + u.get("ver", ""), "dim")]
        elif s == "done":
            lines = [("UPDATED!", "accent"), ("%d FILES CHANGED" % u.get("changed", 0), "text")]
            lines.append(("THE ARCADE WILL RESTART" if u.get("restart") else "NEW GAMES ARE IN THE LIST", "dim"))
            if not u.get("post_ok", True):
                lines.append(("(SOME EXTRAS COULD NOT INSTALL)", "warn"))
        elif s == "undone":
            lines = [("PREVIOUS VERSION RESTORED", "accent")]
            if u.get("restart"):
                lines.append(("THE ARCADE WILL RESTART", "dim"))
        else:
            for l in self.wrap(u.get("msg", "SOMETHING WENT WRONG").upper(), f, 340, 3):
                lines.append((l, "warn"))
        labels = self.upd_labels()
        h = 38 + len(lines) * 15 + (len(labels) * 24 + 8 if labels else 4)
        top = H // 2 - h // 2 - 4
        rect = pygame.Rect(W // 2 - 190, top, 380, h)
        self.behind_popup(rect, True)
        self.box(rect, th["sel_border"] if th["kind"] == "synth" else None, title="Update games" if win else "UPDATE GAMES")
        if win:
            self.bevel((rect.x + 6, rect.y + 22, rect.w - 12, rect.h - 28), False, (255, 255, 255))
        else:
            self.centered("Update games" if th["kind"] == "modern" else "UPDATE GAMES", self.f_med, th["accent"], top + 8)
        y = top + 32
        for text, key in lines:
            self.centered(text.capitalize() if win or th["kind"] == "modern" else text, f, th[key], y)
            y += 15
        y += 6
        for i, lab in enumerate(labels):
            r = (W // 2 - 88, y - 2, 176, 21)
            if i == min(self.upd_sel, len(labels) - 1):
                self.sel_bar(r, t, arrow=False)
            self.centered(lab.capitalize() if win or th["kind"] == "modern" else lab, self.f_med, th["text_sel"] if i == min(self.upd_sel, len(labels) - 1) else th["text"],
                          self.mid_y(self.f_med, self.bar_mid(y - 2, 21)))
            y += 24

    # ---- launching a game ------------------------------------------------
    def refresh_games(self):
        """Pick up games that were added, removed or edited (e.g. copied over the network share)."""
        self.next_scan = time.time() + 4
        sig = games_signature()
        if sig == self.games_sig:
            return
        self.games_sig = sig
        keep = self.games[self.sel].key if self.games and self.sel < len(self.games) else None
        self.games = discover()
        self.sel = next((i for i, g in enumerate(self.games) if g.key == keep), 0)
        self.top = 0

    def launch(self, g):
        self.snd("start")
        self.draw_frame(time.time())
        if self.th["kind"] == "modern":
            self.behind_popup((150, 112, 180, 44), True)
            self.box((150, 112, 180, 44))
        self.centered("Loading..." if self.th["kind"] == "modern" else "LOADING...", self.f_big, self.th["warn"] if self.th["kind"] != "win98" else (0, 0, 128), H // 2 - 10)
        self.present()
        pygame.time.wait(350)

        st = self.stats.setdefault(g.key, {"plays": 0})
        st["plays"] += 1
        self.stats["_last"] = g.key
        self.save(STATS_FILE, self.stats)

        # Keep our window open underneath the game (so the OS hands focus straight back to us when the
        # game quits). Only the audio device is released, so the game can have it.
        pygame.mixer.quit()
        self.sounds = {}
        LOG_DIR.mkdir(exist_ok=True)
        rc = 0
        try:
            with open(LOG_DIR / f"{g.key}.log", "w") as log:
                cmd = [sys.executable, g.entry]
                if padmap.load() or padmap.chosen():  # through padmap: mapped buttons, and player 1 first
                    cmd = [sys.executable, str(ROOT / "padmap.py"), g.entry]
                proc = subprocess.Popen(cmd, cwd=g.path, stdout=log, stderr=subprocess.STDOUT)
                clock = pygame.time.Clock()
                held = None
                while proc.poll() is None:
                    pygame.event.pump()                   # keep our window "responsive" for the OS
                    pygame.event.clear()
                    # escape hatch: hold Select + Start on a gamepad for 2 seconds to force-quit a stuck game
                    both = any(j.get_numbuttons() > 7 and j.get_button(6) and j.get_button(7)
                               for j in map(padmap.view, self.joys.values()))
                    held = (held or time.time()) if both else None
                    if held and time.time() - held > 2:
                        proc.terminate()
                        try:
                            proc.wait(3)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                    clock.tick(15)
                rc = proc.returncode
        except Exception as ex:
            rc = -1
            (LOG_DIR / f"{g.key}.log").write_text(str(ex))
        self.reload_audio()
        self.axis_state = {}
        padmap.reset_state()
        self.just_launched = True
        try:                                              # make sure we have keyboard focus again
            from pygame._sdl2.video import Window
            # Keep this object for good: pygame's window only borrows it, and attaches it to later key and window
            # events. Letting Python free it caused random crashes (usually when pressing Esc) after a game.
            if self.window is None:
                self.window = Window.from_display_module()
            self.window.restore()
            self.window.focus()
        except Exception:
            pass
        pygame.event.clear()
        if rc != 0:
            self.notice = (f"{g.title} CRASHED - SEE LOGS", time.time() + 4)

    # ---- drawing helpers -------------------------------------------------
    def text(self, s, font, color, pos, shadow=True, center=False):
        w, h = font.size(s)
        x, y = pos
        if center:
            x -= w / 2
        self.texts.append((font, s, tuple(color), (x, y), shadow and self.th["shadow"]))
        return pygame.Rect(int(x), int(y), int(w), int(h))

    def centered(self, s, font, color, y):
        return self.text(s, font, color, (W // 2, y), center=True)

    def centered_at(self, s, font, color, x, y):
        return self.text(s, font, color, (x, y), center=True)

    def mid_y(self, font, mid):
        """Where to put a line of text so its capital letters sit centred on canvas height `mid`.
        Going by the font's own line height leaves them off centre, by a different amount in each font."""
        ink = self.render_text(font.key, "EH", (255, 255, 255)).get_bounding_rect()
        return mid - (ink.top + ink.bottom) / 2 / self.S

    def bar_mid(self, y, h):
        """The middle of the face of a highlight bar drawn at height y."""
        return y + h / 2 - (1 if self.th["kind"] == "console" else 0)     # that one has a lip underneath

    def behind_popup(self, area, dim):
        """Fade the screen behind a pop-up, and drop any text it would cover."""
        if self.th["kind"] == "modern":              # its shapes cover what is under them by themselves
            if dim:
                modern.shade(self)
            return
        if dim:
            d = pygame.Surface((W, H), pygame.SRCALPHA)
            d.fill((0, 0, 0, 150))
            self.screen.blit(d, (0, 0))
            self.texts = [(f, s_, tuple(int(c * 0.4) for c in col), p, sh) for f, s_, col, p, sh in self.texts]
        self.texts = [x for x in self.texts if not self._trect(x).colliderect(area)]

    def label(self, s):
        return s.upper() if self.th["upper"] else s

    def bevel(self, rect, raised=True, fill=None):
        r = pygame.Rect(rect)
        if fill:
            pygame.draw.rect(self.screen, fill, r)
        hi, lo = ((255, 255, 255), (0, 0, 0)) if raised else ((0, 0, 0), (255, 255, 255))
        hi2, lo2 = ((223, 223, 223), (128, 128, 128)) if raised else ((128, 128, 128), (223, 223, 223))
        x0, y0, x1, y1 = r.left, r.top, r.right - 1, r.bottom - 1
        pygame.draw.line(self.screen, hi, (x0, y0), (x1 - 1, y0))
        pygame.draw.line(self.screen, hi, (x0, y0), (x0, y1 - 1))
        pygame.draw.line(self.screen, lo, (x0, y1), (x1, y1))
        pygame.draw.line(self.screen, lo, (x1, y0), (x1, y1))
        pygame.draw.line(self.screen, hi2, (x0 + 1, y0 + 1), (x1 - 2, y0 + 1))
        pygame.draw.line(self.screen, hi2, (x0 + 1, y0 + 1), (x0 + 1, y1 - 2))
        pygame.draw.line(self.screen, lo2, (x0 + 1, y1 - 1), (x1 - 1, y1 - 1))
        pygame.draw.line(self.screen, lo2, (x1 - 1, y0 + 1), (x1 - 1, y1 - 1))

    def titlebar(self, rect, label):
        r = pygame.Rect(rect)
        for x in range(r.w):                         # navy -> light blue gradient
            t = x / max(1, r.w - 1)
            c = (int(0 + 16 * t), int(0 + 132 * t), int(128 + 80 * t))
            pygame.draw.line(self.screen, c, (r.x + x, r.y), (r.x + x, r.bottom - 1))
        if label:
            self.text(label, self.f_tiny, (255, 255, 255), (r.x + 4, r.y + (r.h - self.f_tiny.get_height()) / 2), shadow=False)

    def box(self, rect, border=None, title=None):
        th, r = self.th, pygame.Rect(rect)
        if th["kind"] == "modern":
            modern.card(self, r)
            return
        if th["kind"] in skins.KINDS:
            skins.panel(self, th["kind"], r, border)
            return
        if th["kind"] == "cart":                     # a black recess in grey plastic
            pygame.draw.rect(self.screen, (176, 174, 170), r.inflate(4, 4))
            pygame.draw.rect(self.screen, (40, 38, 40), r.inflate(4, 4), 1)
            pygame.draw.rect(self.screen, th["panel"][:3], r)
            pygame.draw.rect(self.screen, border or (52, 50, 54), r, 1)
            return
        if th["kind"] == "console":                  # a raised grey plastic panel
            pygame.draw.rect(self.screen, (150, 146, 164), r.move(0, 3), border_radius=9)
            pygame.draw.rect(self.screen, th["panel"][:3], r, border_radius=9)
            pygame.draw.rect(self.screen, th["border"], r, 2, border_radius=9)
            pygame.draw.line(self.screen, (255, 255, 255), (r.x + 9, r.y + 2), (r.right - 10, r.y + 2))
            return
        if th["kind"] == "win98":
            self.bevel(r, True, (192, 192, 192))
            if title is not None:
                self.titlebar((r.x + 3, r.y + 3, r.w - 6, 13), title)
            return
        if self.panel.get_size() != r.size:
            self.panel = pygame.Surface(r.size, pygame.SRCALPHA)
        self.panel.fill(th["panel"])
        self.screen.blit(self.panel, r)
        pygame.draw.rect(self.screen, border or th["border"], r, th["bw"])
        if th["kind"] == "synth":
            pygame.draw.rect(self.screen, (0, 0, 0), r.inflate(4, 4), 1)

    def sel_bar(self, rect, t, arrow=True):
        th, r = self.th, pygame.Rect(rect)
        if th["kind"] == "modern":
            modern.rect(self, r, th["sel_fill"], 6)
            return
        if th["kind"] in skins.KINDS:
            skins.select(self, th["kind"], r, t, arrow)
            return
        if th["kind"] == "console":                  # a purple button, pressed into its socket
            pygame.draw.rect(self.screen, th["sel_border"], r, border_radius=8)
            pygame.draw.rect(self.screen, th["sel_fill"], (r.x + 1, r.y + 1, r.w - 2, r.h - 4), border_radius=7)
            pygame.draw.line(self.screen, (156, 136, 214), (r.x + 7, r.y + 2), (r.right - 8, r.y + 2))
            if arrow:
                pygame.draw.circle(self.screen, (206, 194, 240), (r.x + 9, r.centery - 1), 3)
            return
        pygame.draw.rect(self.screen, th["sel_fill"], r)
        if th["kind"] != "win98":
            pygame.draw.rect(self.screen, th["sel_border"], r, 1)
            if arrow:
                a = int(math.sin(t * 8) * 2) if th["kind"] == "synth" else 0
                col = th["text_sel"]
                pygame.draw.polygon(self.screen, col, [(r.x + 5 + a, r.y + 4), (r.x + 5 + a, r.y + 14), (r.x + 12 + a, r.y + 9)])

    def fit(self, s, font, width):
        if font.size(s)[0] <= width:
            return s
        while s and font.size(s + "..")[0] > width:
            s = s[:-1]
        return s + ".."

    def wrap(self, s, font, width, max_lines):
        lines, cur = [], ""
        for word in s.split():
            test = (cur + " " + word).strip()
            if font.size(test)[0] <= width:
                cur = test
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
        lines = [l for l in lines if l]
        if len(lines) > max_lines:                 # too long: cut and add "..."
            lines = lines[:max_lines]
            lines[-1] = self.fit(lines[-1] + " ...", font, width)
        return lines

    # ---- cover art -------------------------------------------------------
    def build_cover(self, g):
        if self.theme_key in g.covers:
            return g.covers[self.theme_key]
        if g.base_cover is None:
            g.base_cover = self._make_base_cover(g)
        th = self.th
        c = tint(g.base_cover, *th["tint"]) if th["tint"] else g.base_cover
        g.covers[self.theme_key] = c
        return c

    def _make_base_cover(self, g):
        if g.cover_file:
            try:
                img = pygame.image.load(str(g.cover_file)).convert()
                iw, ih = img.get_size()
                s = min(COVER_W / iw, COVER_H / ih)
                img = pygame.transform.scale(img, (max(1, int(iw * s)), max(1, int(ih * s))))
                surf = pygame.Surface((COVER_W, COVER_H))
                surf.fill((0, 0, 0))
                surf.blit(img, img.get_rect(center=(COVER_W // 2, COVER_H // 2)))
                return surf
            except Exception:
                g.cover_file = None
        surf = pygame.Surface((COVER_W, COVER_H))
        seed = zlib.crc32(g.key.encode())
        h1 = (seed % 360) / 360
        h2 = (h1 + 0.25 + (seed >> 9) % 20 / 100) % 1
        c1 = [int(v * 255) for v in colorsys.hsv_to_rgb(h1, 0.8, 0.55)]
        c2 = [int(v * 255) for v in colorsys.hsv_to_rgb(h2, 0.9, 0.9)]
        for y in range(COVER_H):
            t = y / COVER_H
            pygame.draw.line(surf, [int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)], (0, y), (COVER_W, y))
        for x in range(-COVER_H, COVER_W, 16):
            pygame.draw.line(surf, (255, 255, 255), (x, COVER_H), (x + COVER_H, 0), 1)
        dark = pygame.Surface((COVER_W, COVER_H), pygame.SRCALPHA)
        dark.fill((0, 0, 0, 90))
        surf.blit(dark, (0, 0))
        f = pygame.font.Font(None, 110)
        ch = g.title[:1].upper()
        r = f.render(ch, False, WHITE).get_rect(center=(COVER_W // 2, COVER_H // 2))
        surf.blit(f.render(ch, False, (0, 0, 0)), r.move(4, 4))
        surf.blit(f.render(ch, False, WHITE), r)
        return surf

    # ---- scenes ----------------------------------------------------------
    def draw_background(self, t):
        th, k = self.th, self.th["kind"]
        self.screen.blit(self.bg, (0, 0))
        if k in skins.KINDS:
            skins.background(self, k, t)
        elif k == "synth":
            for x, y, ph in self.stars:
                b = 120 + int(120 * (0.5 + 0.5 * math.sin(t * 2 + ph)))
                self.screen.set_at((x, y), (b, b, min(255, b + 40)))
            hz = 150
            pygame.draw.line(self.screen, (255, 64, 160), (0, hz), (W, hz), 1)
            for kx in range(-14, 15):                     # converging verticals
                pygame.draw.line(self.screen, (150, 30, 140), (W // 2, hz), (W // 2 + kx * 70, H), 1)
            for i in range(10):                           # scrolling horizontals
                p = ((i + (t * 0.6) % 1) / 10) ** 2.2
                y = int(hz + p * (H - hz))
                pygame.draw.line(self.screen, (150, 30, 140), (0, y), (W, y), 1)
        elif self.theme_key == "terminal":                # slow rolling refresh band
            band = pygame.Surface((W, 36), pygame.SRCALPHA)
            band.fill((60, 255, 60, 14))
            self.screen.blit(band, (0, int((t * 45) % (H + 36)) - 36))
        elif self.theme_key == "c64":
            pygame.draw.rect(self.screen, th["panel"][:3], (8, 4, W - 16, H - 8))
        elif k == "cart":                                 # light grey lid, dark base, a red pinstripe on each
            pygame.draw.rect(self.screen, (190, 188, 182), (0, 0, W, 34))
            pygame.draw.rect(self.screen, (40, 38, 40), (0, 34, W, 2))
            pygame.draw.rect(self.screen, (40, 38, 40), (0, 240, W, H - 240))
            pygame.draw.line(self.screen, (188, 28, 40), (0, 239), (W, 239))
            for x in range(6, W, 12):                             # ribs
                pygame.draw.rect(self.screen, (58, 56, 58), (x, 263, 6, 7))
        elif k == "console":                              # moulded ribs along the bottom edge
            for y in (262, 265, 268):
                pygame.draw.line(self.screen, (160, 157, 174), (0, y), (W, y))
                pygame.draw.line(self.screen, (226, 224, 233), (0, y + 1), (W, y + 1))

    def draw_title(self, t):
        th, k = self.th, self.th["kind"]
        if k == "modern":
            modern.draw_title(self)
            return
        if k in skins.KINDS:
            skins.title(self, k, t)
            return
        if k == "cart":
            title = self.title_raw.upper()
            self.text(title, self.f_big, (70, 20, 26), (18, 6))
            self.text(title, self.f_big, th["title"], (17, 5))
            x = 26 + int(self.f_big.size(title)[0])
            for y in (12, 17, 22):                                   # vent slots, up to the controller
                if x < 340:
                    pygame.draw.rect(self.screen, (86, 84, 86), (x, y, 340 - x, 3))
            for rect in ((358, 14, 24, 8), (366, 6, 8, 24)):         # direction pad
                pygame.draw.rect(self.screen, (24, 22, 24), rect)
            pygame.draw.circle(self.screen, (70, 68, 72), (370, 18), 2)
            for bx in (392, 408):                                    # select and start
                pygame.draw.rect(self.screen, (24, 22, 24), (bx, 20, 12, 5), border_radius=3)
            for bx in (436, 456):                                    # two red buttons
                pygame.draw.rect(self.screen, (222, 220, 214), (bx - 9, 9, 18, 18))
                pygame.draw.circle(self.screen, (110, 14, 22), (bx, 19), 7)
                pygame.draw.circle(self.screen, (204, 34, 44), (bx, 18), 7)
                pygame.draw.circle(self.screen, (250, 150, 150), (bx - 2, 16), 1)
            return
        if k == "console":
            title = self.title_raw.upper()
            w = self.f_big.size(title)[0]
            self.text(title, self.f_big, (168, 150, 214), (19, 5))
            self.text(title, self.f_big, th["title"], (18, 4))
            x = 30 + int(w)
            for i, c in enumerate(((188, 172, 232), (146, 124, 204), (104, 78, 176), (74, 52, 132))):    # speed stripes
                left = x + i * 9
                pygame.draw.polygon(self.screen, c, [(left + 9, 9), (left + 16, 9), (left + 7, 27), (left, 27)])
            # four face buttons in a diamond, on their two tilted plates
            for a, b in (((418, 20), (436, 9)), ((438, 29), (456, 18))):
                pygame.draw.line(self.screen, (168, 165, 180), a, b, 15)
                pygame.draw.circle(self.screen, (168, 165, 180), a, 8)
                pygame.draw.circle(self.screen, (168, 165, 180), b, 8)
            for pos, c in (((418, 20), (176, 158, 226)), ((436, 9), (176, 158, 226)),
                           ((438, 29), (90, 66, 158)), ((456, 18), (90, 66, 158))):
                pygame.draw.circle(self.screen, (66, 56, 98), (pos[0], pos[1] + 1), 6)
                pygame.draw.circle(self.screen, c, pos, 6)
                pygame.draw.circle(self.screen, (232, 226, 250), (pos[0] - 2, pos[1] - 2), 1)
            return
        if k == "win98":
            self.bevel((12, 4, W - 24, 28), True, (192, 192, 192))
            self.titlebar((15, 7, W - 30, 18), "")
            for i, c in enumerate(((255, 0, 0), (0, 200, 0), (0, 0, 255), (255, 220, 0))):   # little flag logo
                pygame.draw.rect(self.screen, c, (19 + (i % 2) * 6, 10 + (i // 2) * 6, 5, 5))
            self.text(self.title_raw, self.f_med, (255, 255, 255), (35, 7), shadow=False)
            for i, glyph in enumerate("_#x"):                      # minimise / maximise / close
                bx = W - 66 + i * 16 + (i == 2) * 2
                self.bevel((bx, 9, 14, 14), True, (192, 192, 192))
                if glyph == "_":
                    pygame.draw.line(self.screen, (0, 0, 0), (bx + 3, 19), (bx + 9, 19), 2)
                elif glyph == "#":
                    pygame.draw.rect(self.screen, (0, 0, 0), (bx + 3, 12, 8, 7), 1)
                    pygame.draw.line(self.screen, (0, 0, 0), (bx + 3, 12), (bx + 10, 12), 2)
                else:
                    pygame.draw.line(self.screen, (0, 0, 0), (bx + 4, 12), (bx + 9, 18), 2)
                    pygame.draw.line(self.screen, (0, 0, 0), (bx + 9, 12), (bx + 4, 18), 2)
            return
        title = self.title_raw.upper()
        if k == "synth":
            x = W // 2 - sum(self.f_big.size(c)[0] for c in title) // 2
            for i, c in enumerate(title):
                col = [int(v * 255) for v in colorsys.hsv_to_rgb((t * 0.15 + i * 0.07) % 1, 0.55, 1)]
                bob = int(math.sin(t * 3 + i * 0.6) * 1.5)
                w = self.f_big.size(c)[0]
                self.text(c, self.f_big, (70, 0, 90), (x + 2, 7 + bob), shadow=False)
                self.text(c, self.f_big, (255, 64, 160), (x + 1, 6 + bob), shadow=False)
                self.text(c, self.f_big, col, (x, 5 + bob), shadow=False)
                x += w
            pygame.draw.line(self.screen, (64, 224, 255), (12, 33), (W - 12, 33), 1)
            pygame.draw.line(self.screen, (255, 64, 160), (12, 35), (W - 12, 35), 1)
            return
        if self.theme_key == "terminal":
            title = "> " + title + ("_" if int(t * 2) % 2 == 0 else " ")
            self.text(title, self.f_big, th["title"], (14, 4), shadow=False)
        elif self.theme_key == "c64":
            self.centered("**** " + title + " ****", self.f_big, th["title"], 3)
        else:
            self.centered(title, self.f_big, th["title"], 3)
        pygame.draw.line(self.screen, th["border"], (12, 34), (W - 12, 34), th["bw"])

    def draw_list(self, t):
        th, win = self.th, self.th["kind"] == "win98"
        if th["kind"] == "modern":
            modern.draw_list(self)
            return
        self.box((12, 40, 224, 194), title="Games")
        n = len(self.games)
        if win:
            self.bevel((16, 58, 216, 172), False, (255, 255, 255))
            x0, bw, y0, rh, bh = 18, 198, 60, 20, 20
        else:
            x0, bw, y0, rh, bh = 18, 212, 46, 22, 19
        if not n:
            self.text("NO GAMES FOUND", self.f_med, th["text_sel"] if not win else th["text"], (124, 100), center=True)
            self.text("ADD FOLDERS TO:", self.f_small, th["text"], (124, 124), center=True)
            self.text(self.fit(str(GAMES_DIR), self.f_small, 190), self.f_small, th["body"], (124, 138), center=True)
            return
        vis = 8
        self.top = max(0, min(self.top, n - vis))
        if self.sel < self.top:
            self.top = self.sel
        if self.sel >= self.top + vis:
            self.top = self.sel - vis + 1
        for row in range(min(vis, n)):
            i = self.top + row
            g = self.games[i]
            y = y0 + row * rh
            if i == self.sel:
                self.sel_bar((x0, y, bw, bh), t)
                col = th["text_sel"]
            else:
                col = th["text"]
            tx = 22 if win else 36
            ty = self.mid_y(self.f_med, self.bar_mid(y, bh))
            self.text(self.fit(self.label(g.title), self.f_med, bw - (tx - x0) - 4), self.f_med, col, (tx, ty))
        if win:                                            # scrollbar
            self.bevel((216, 58, 16, 172), True, (223, 223, 223))
            if n > vis:
                th_h = max(16, int(168 * vis / n))
                ty = 60 + int((168 - th_h) * self.top / (n - vis))
                self.bevel((216, ty, 16, th_h), True, (192, 192, 192))
        else:
            if self.top > 0:
                pygame.draw.polygon(self.screen, th["accent"], [(223, 43), (219, 49), (227, 49)])
            if self.top + vis < n:
                pygame.draw.polygon(self.screen, th["accent"], [(223, 231), (219, 225), (227, 225)])

    def draw_details(self, t):
        th, k = self.th, self.th["kind"]
        win = k == "win98"
        if k == "modern":
            modern.draw_details(self, lambda g: self.stats.get(g.key, {}).get("plays", 0))
            return
        self.box((244, 40, 224, 194), title="Properties")
        if not self.games:
            return
        g = self.games[self.sel]
        cy = 62 if win else 47
        self.screen.blit(self.build_cover(g), (252, cy))
        if win:
            self.bevel((249, cy - 3, COVER_W + 6, COVER_H + 6), False)
        elif k in skins.KINDS:
            skins.frame(self, k, (252, cy, COVER_W, COVER_H))
        elif k == "console":                               # a dark bezel, like a little television
            pygame.draw.rect(self.screen, (84, 76, 110), (248, cy - 4, COVER_W + 8, COVER_H + 8), 4, border_radius=6)
        elif k == "synth":
            pygame.draw.rect(self.screen, (0, 0, 0), (251, cy - 1, COVER_W + 2, COVER_H + 2), 1)
            pygame.draw.rect(self.screen, (255, 64, 160), (250, cy - 2, COVER_W + 4, COVER_H + 4), 1)
        else:
            pygame.draw.rect(self.screen, th["border"], (250, cy - 2, COVER_W + 4, COVER_H + 4), th["bw"])
        y = cy + COVER_H + 8
        self.text(self.fit(self.label(g.title), self.f_med, 208), self.f_med, th["title"] if k == "synth" else th["text"], (252, y))
        y += self.f_med.get_linesize() + 2
        lh = self.f_small.get_linesize()
        desc = g.desc or "No description."
        for line in self.wrap(self.label(desc), self.f_small, 208, 2 if win else 3):
            self.text(line, self.f_small, th["body"], (252, y))
            y += lh
        plays = self.stats.get(g.key, {}).get("plays", 0)
        s = self.label(f"Played {plays}x" if plays else "New!")
        self.text(s, self.f_small, th["accent"] if plays else th["new"], (252, 218))

    def draw_footer(self, t):
        th, k = self.th, self.th["kind"]
        n = len(self.games)
        hint = self.label("Up/Down choose  Enter play  Esc menu") if self.mode == "list" else self.label("Up/Down choose  Enter ok")
        if self.mode == "themes":
            hint = self.label("Up/Down preview  Enter save  Esc cancel")
        counter = f"{self.sel + 1}/{n}" if n else ""
        if k == "modern":
            modern.draw_footer(self, hint.replace("  ", "     "))
            return
        if k == "win98":                                   # taskbar
            self.bevel((0, 250, W, 20), True, (192, 192, 192))
            self.bevel((3, 253, 56, 15), True)
            for i, c in enumerate(((255, 0, 0), (0, 200, 0), (0, 0, 255), (255, 220, 0))):
                pygame.draw.rect(self.screen, c, (7 + (i % 2) * 4, 256 + (i // 2) * 4, 3, 3))
            self.text("Start", self.f_tiny, (0, 0, 0), (21, 254), shadow=False)
            self.bevel((64, 253, 338, 15), False)
            if self.notice[1] > time.time():
                self.text(self.fit(self.notice[0], self.f_tiny, 326), self.f_tiny, th["warn"], (70, 254))
            else:
                self.text(hint, self.f_tiny, (0, 0, 0), (70, 254))
            self.bevel((W - 74, 253, 70, 15), False)
            self.text(time.strftime("%I:%M %p").lstrip("0"), self.f_tiny, (0, 0, 0), (W - 70, 254))
            return
        if self.notice[1] > time.time():
            self.centered(self.fit(self.label(self.notice[0]), self.f_small, 450), self.f_small, th["warn"], 246)
            return
        if k == "synth" and int(t * 1.8) % 2:
            hint = ""
        self.centered(hint, self.f_small, th["hint"], 246)
        if counter:
            self.text(counter, self.f_small, th["dim"], (W - 16 - self.f_small.size(counter)[0], 246))
        if self.theme_key == "c64":
            r = self.text("READY.", self.f_tiny, th["hint"], (16, 248))
            if int(t * 2) % 2 == 0:
                pygame.draw.rect(self.screen, th["hint"], (r.right + 3, 249, 6, 10))

    def draw_choice_box(self, title, labels, sel, t, dim=True):
        th, win = self.th, self.th["kind"] == "win98"
        if len(labels) > 8:
            first = max(0, min(sel - 4, len(labels) - 8))
            title = "%s %d/%d" % (title, sel + 1, len(labels))
            labels, sel = labels[first:first + 8], sel - first
        h = 46 + len(labels) * 24
        top = H // 2 - h // 2 - 6
        brect = pygame.Rect(W // 2 - 100, top, 200, h)
        self.behind_popup(brect, dim)
        self.box((W // 2 - 100, top, 200, h), th["sel_border"] if self.th["kind"] == "synth" else None, title=title)
        if win:
            self.bevel((W // 2 - 94, top + 22, 188, h - 28), False, (255, 255, 255))
        else:
            self.centered(title.capitalize() if th["kind"] == "modern" else title, self.f_med, th["accent"], top + 10)
        for i, label in enumerate(labels):
            y = top + 34 + i * 24 - (6 if win else 0)
            if win:
                y = top + 25 + i * 24
            rect = (W // 2 - 88, y - 2, 176, 21)
            if i == sel:
                self.sel_bar(rect, t, arrow=False)
            if th["kind"] == "modern":
                label = label.capitalize()
            self.centered(self.label(label) if not win else label, self.f_med, th["text_sel"] if i == sel else th["text"],
                          self.mid_y(self.f_med, self.bar_mid(y - 2, 21)))

    def draw_frame(self, t):
        self.texts = []
        self.update_scale()
        self.draw_background(t)
        self.draw_title(t)
        self.draw_list(t)
        self.draw_details(t)
        self.draw_footer(t)
        if self.mode == "menu":
            self.draw_choice_box("System" if self.th["kind"] == "win98" else "SYSTEM", [l for l, _ in self.menu_items()], self.menu_sel, t)
        elif self.mode == "update":
            self.draw_update_box(t)
        elif self.mode == "pad":
            self.draw_choice_box("Controller" if self.th["kind"] == "win98" else "CONTROLLER", [l for l, _ in self.pad_items()], self.pad_sel, t)
        elif self.mode == "pick":
            self.draw_picker()
        elif self.mode == "setup":
            self.draw_setup()
        elif self.mode == "themes":
            self.draw_choice_box("Theme" if self.th["kind"] == "win98" else "THEME", [THEMES[k]["name"].title() if self.th["kind"] == "win98" else THEMES[k]["name"] for k in THEME_ORDER], self.theme_sel, t, dim=False)
        if self.th["scan"]:
            self.screen.blit(self.scan, (0, 0))

    # ---- main loop -------------------------------------------------------
    def run(self, shot=None):
        clock = pygame.time.Clock()
        start = time.time()
        errors = 0
        while self.running:
            try:
                for a in self.poll():
                    self.handle(a)
                    if self.just_launched:                # drop any input that queued up while the game ran
                        self.just_launched = False
                        break
                self.tick_setup()
                if self.mode == "list" and time.time() > self.next_scan:
                    self.refresh_games()
                if self.mode == "list" and self.upd_ok and not self.upd_busy and time.time() > self.upd_next:
                    self.upd_next = time.time() + 6 * 3600       # quiet check; offline retries sooner (see upd_start)
                    self.upd_start(updater.check, "checking")
                self.draw_frame(time.time() - start)
                self.present()
            except Exception:
                # never let one bad frame kill the launcher: write it to logs/launcher.log and carry on
                errors += 1
                try:
                    LOG_DIR.mkdir(exist_ok=True)
                    with open(LOG_DIR / "launcher.log", "a") as f:
                        f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + traceback.format_exc() + "\n")
                except OSError:
                    pass
                self.mode, self.setup_run = "list", None
                if errors > 50:
                    raise
            clock.tick(FPS)
            if shot and time.time() - start > 1.2:
                pygame.image.save(self.display, shot)
                break
        self.teardown()
        if self.restart_after:                    # the launcher itself was updated: start the new one in this process
            try:
                os.execv(sys.executable, [sys.executable, str(ROOT / "launcher.py")])
            except OSError:
                pass
        if self.after_exit:
            subprocess.run(self.after_exit)


WHITE = (245, 240, 255)

def single_instance():
    """Only one launcher at a time (the installer sets up two ways to start at boot; a second copy just exits)."""
    try:
        import fcntl                                   # Linux / Raspberry Pi only
    except ImportError:
        return True
    try:
        LOG_DIR.mkdir(exist_ok=True)
        lock = open(LOG_DIR / ".lock", "w")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock                                    # keep a reference so the lock lasts as long as we run
    except BlockingIOError:
        return None
    except OSError:
        return True


def supervise():
    """Run the launcher as a child process. If it dies from a native crash (segfault), start it again, so the
    arcade never drops to the desktop. A normal exit (Exit to desktop, restart, shut down) is passed through."""
    env = dict(os.environ, ARCADE_CHILD="1")
    crashes = []
    while True:
        rc = subprocess.call([sys.executable, str(ROOT / "launcher.py")] + sys.argv[1:], env=env)
        # Windows reports a native crash as a large positive code: access violation, heap corruption, stack faults
        if rc >= 0 and rc not in (134, 139, 0xC0000005, 0xC00000FD, 0xC0000374, 0xC0000409):
            return rc
        print("Arcade launcher crashed (exit code %s), restarting. Details: logs/launcher_crash.log" % rc, file=sys.stderr)
        now = time.time()
        crashes = [t for t in crashes if now - t < 120] + [now]
        try:
            LOG_DIR.mkdir(exist_ok=True)
            with open(LOG_DIR / "launcher_crash.log", "a") as f:
                f.write("%s  launcher crashed (exit code %s) - restarting (%d in the last 2 min)\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), rc, len(crashes)))
        except OSError:
            pass
        if len(crashes) >= 6:                         # crashing in a loop: stop, rather than flicker forever
            return rc
        time.sleep(1.5)


if __name__ == "__main__":
    if "--shot" not in sys.argv and not os.environ.get("ARCADE_CHILD") and not os.environ.get("ARCADE_NO_SUPERVISE"):
        sys.exit(supervise() or 0)
    try:                                              # a native crash prints the Python stack here, so it can be traced
        import faulthandler
        LOG_DIR.mkdir(exist_ok=True)
        _crash_log = open(LOG_DIR / "launcher_crash.log", "a")
        _crash_log.write("--- launcher started %s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
        _crash_log.flush()
        faulthandler.enable(file=_crash_log, all_threads=True)
    except Exception:
        pass
    _lock = single_instance()
    if _lock is None:
        sys.exit(0)
    shot = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else None
    App().run(shot)
