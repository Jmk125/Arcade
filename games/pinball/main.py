"""PINBALL - six tables, remappable controls, full screen. Launched by the arcade menu (or: python main.py [--windowed])."""
import json
import math
import os
import random
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)

import pygame

import controls
import render
import tables
from audio import Audio
from game import Game
from controls import Input, ACTIONS, SLOTS

SAVE = os.path.join(HERE, "pinball_save.json")
FONT = os.path.join(HERE, "assets", "font.ttf")
CW, CH = render.CW, render.CH

DEFAULT_SCORES = [("ACE", 120000), ("PRO", 80000), ("KID", 50000), ("MAX", 30000), ("NEW", 15000)]
DEFAULT_SETTINGS = {"balls": 3, "volume": 7, "nudge": True, "shake": True, "fullscreen": True}


# =====================================================================================
class Store:
    def __init__(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self.bindings = controls.default_bindings()
        self.scores = {}
        self.load()

    def load(self):
        try:
            with open(SAVE, "r", encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            d = {}
        if isinstance(d.get("settings"), dict):
            for k, v in d["settings"].items():
                if k in DEFAULT_SETTINGS and type(v) is type(DEFAULT_SETTINGS[k]):
                    self.settings[k] = v
        self.bindings = controls.clean_bindings(d.get("bindings"))
        sc = d.get("scores", {})
        for T in tables.TABLES:
            rows = sc.get(T.key)
            good = []
            if isinstance(rows, list):
                for r in rows:
                    if isinstance(r, list) and len(r) == 2 and isinstance(r[0], str) and isinstance(r[1], int):
                        good.append((r[0][:3], r[1]))
            self.scores[T.key] = sorted(good or DEFAULT_SCORES, key=lambda r: -r[1])[:5]

    def save(self):
        try:
            tmp = SAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"settings": self.settings, "bindings": self.bindings,
                           "scores": {k: [list(r) for r in v] for k, v in self.scores.items()}}, f, indent=1)
            os.replace(tmp, SAVE)
        except Exception:
            pass

    def qualifies(self, key, score):
        rows = self.scores[key]
        return score > 0 and (len(rows) < 5 or score > rows[-1][1])

    def add_score(self, key, name, score):
        rows = self.scores[key] + [(name, score)]
        self.scores[key] = sorted(rows, key=lambda r: -r[1])[:5]
        self.save()


# =====================================================================================
class Nav:
    """Fixed menu navigation, deliberately NOT remappable so nobody can lock themselves out."""

    KEYS = {pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
            pygame.K_w: "up", pygame.K_s: "down", pygame.K_a: "left", pygame.K_d: "right",
            pygame.K_RETURN: "ok", pygame.K_SPACE: "ok", pygame.K_KP_ENTER: "ok",
            pygame.K_ESCAPE: "back", pygame.K_BACKSPACE: "back"}

    def __init__(self):
        self.axis_state = {}

    def convert(self, ev):
        if ev.type == pygame.KEYDOWN:
            return self.KEYS.get(ev.key)
        if ev.type == pygame.JOYBUTTONDOWN:
            if ev.button in (0, 7):
                return "ok"
            if ev.button in (1, 6):
                return "back"
            return None
        if ev.type == pygame.JOYHATMOTION:
            x, y = ev.value
            return "left" if x < 0 else "right" if x > 0 else "up" if y > 0 else "down" if y < 0 else None
        if ev.type == pygame.JOYAXISMOTION and ev.axis in (0, 1):
            key = (ev.instance_id if hasattr(ev, "instance_id") else ev.joy, ev.axis)
            was = self.axis_state.get(key, 0)
            now = 1 if ev.value > 0.6 else -1 if ev.value < -0.6 else 0
            self.axis_state[key] = now
            if now and now != was:
                if ev.axis == 0:
                    return "right" if now > 0 else "left"
                return "down" if now > 0 else "up"
        return None


# =====================================================================================
class App:
    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Pinball")
        try:
            pygame.joystick.init()
        except Exception:
            pass
        self.store = Store()
        self.windowed = windowed
        self.screen = self.make_window()
        pygame.mouse.set_visible(False)
        self.canvas = pygame.Surface((CW, CH))
        self.r = render.Renderer(FONT)
        self.audio = Audio(self.store.settings["volume"] / 10.0)
        self.input = Input(self.store.bindings)
        self.nav = Nav()
        self.clock = pygame.time.Clock()
        self.tables = [T() for T in tables.TABLES]
        self.cove_preview = Game(tables.KrakenCove(),{})
        self.sel_table = 0
        self.mode = "title"
        self.menu_i = 0
        self.t = 0.0
        self.game = None
        self.prev_mode = "title"
        self.stars = [[random.uniform(0, CW), random.uniform(0, CH), random.choice((0.2, 0.5, 1.0))] for _ in range(80)]
        self.capture = None            # (action, slot) while waiting for a button
        self.cap_t = 0.0
        self.ctl_row = 0
        self.ctl_col = 0
        self.opt_i = 0
        self.pause_i = 0
        self.name = [0, 0, 0]
        self.name_pos = 0
        self.after_name = "title"
        self.running = True
        self.shake_off = (0, 0)
        self.flash_msg = None
        self.override = None
        self.screens = ["title", "options", "controls", "pause", "initials", "scores"]
        for t in self.tables:
            self.r.static[t.key] = self.r.build_static(t)

    # ---- window ---------------------------------------------------------------
    def make_window(self):
        fs = self.store.settings["fullscreen"] and not self.windowed
        try:
            if fs:
                return pygame.display.set_mode((CW, CH), pygame.FULLSCREEN | pygame.SCALED)
            return pygame.display.set_mode((CW * 2, CH * 2), pygame.RESIZABLE | pygame.SCALED)
        except Exception:
            try:
                return pygame.display.set_mode((CW, CH))
            except Exception:
                return pygame.display.set_mode((640, 360))

    def apply_fullscreen(self):
        try:
            pygame.display.toggle_fullscreen()
        except Exception:
            self.screen = self.make_window()

    def quit(self):
        self.store.save()
        pygame.quit()
        sys.exit(0)

    def sfx(self, name):
        self.audio.play(name)

    # ---- events -----------------------------------------------------------------
    def handle(self, ev):
        if ev.type == pygame.QUIT:
            self.quit()
        if ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self.input.scan()
            return
        if self.mode == "play":
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                self.open_pause()
            return
        if self.capture:
            self.handle_capture(ev)
            return
        a = self.nav.convert(ev)
        if not a:
            if ev.type == pygame.KEYDOWN and self.mode == "controls" and ev.key in (pygame.K_DELETE, pygame.K_x):
                self.clear_slot()
            if ev.type == pygame.KEYDOWN and self.mode == "initials" and pygame.K_a <= ev.key <= pygame.K_z:
                self.name[self.name_pos] = ev.key - pygame.K_a
                self.name_pos = min(2, self.name_pos + 1)
                self.sfx("menu")
            return
        getattr(self, "nav_" + self.mode)(a)

    # ---- title -----------------------------------------------------------------------
    TITLE_ITEMS = ["PLAY", "OPTIONS", "CONTROLS", "EXIT"]

    def nav_title(self, a):
        n = len(self.TITLE_ITEMS)
        if a == "up":
            self.menu_i = (self.menu_i - 1) % n
            self.sfx("menu")
        elif a == "down":
            self.menu_i = (self.menu_i + 1) % n
            self.sfx("menu")
        elif a in ("left", "right"):
            self.sel_table = (self.sel_table + (1 if a == "right" else -1)) % len(self.tables)
            self.sfx("menu")
        elif a == "ok":
            item = self.TITLE_ITEMS[self.menu_i]
            self.sfx("select")
            if item == "PLAY":
                self.start_game()
            elif item == "OPTIONS":
                self.prev_mode = "title"
                self.mode = "options"
                self.opt_i = 0
            elif item == "CONTROLS":
                self.prev_mode = "title"
                self.mode = "controls"
                self.ctl_row = self.ctl_col = 0
            else:
                self.quit()
        elif a == "back":
            self.menu_i = len(self.TITLE_ITEMS) - 1

    def start_game(self):
        # a fresh table instance each game so drop targets, flash states etc. are clean
        T = tables.TABLES[self.sel_table]
        self.tables[self.sel_table] = T()
        t = self.tables[self.sel_table]
        self.r.static.setdefault(t.key, self.r.build_static(t))
        self.game = Game(t, self.store.settings, self.sfx)
        self.mode = "play"
        self.input.bindings = self.store.bindings
        self.input.scan()

    # ---- options ---------------------------------------------------------------------
    def option_rows(self):
        s = self.store.settings
        return [("BALLS PER GAME", str(s["balls"])), ("SOUND VOLUME", "%d" % s["volume"]),
                ("NUDGING", "ON" if s["nudge"] else "OFF"), ("SCREEN SHAKE", "ON" if s["shake"] else "OFF"),
                ("FULL SCREEN", "ON" if s["fullscreen"] else "OFF"), ("BACK", "")]

    def nav_options(self, a):
        s = self.store.settings
        n = len(self.option_rows())
        if a == "up":
            self.opt_i = (self.opt_i - 1) % n
            self.sfx("menu")
        elif a == "down":
            self.opt_i = (self.opt_i + 1) % n
            self.sfx("menu")
        elif a in ("left", "right", "ok"):
            d = -1 if a == "left" else 1
            i = self.opt_i
            if i == 0:
                s["balls"] = 5 if s["balls"] == 3 else 3
            elif i == 1:
                s["volume"] = (s["volume"] + 1) % 11 if a == "ok" else max(0, min(10, s["volume"] + d))
                self.audio.volume = s["volume"] / 10.0
            elif i == 2:
                s["nudge"] = not s["nudge"]
            elif i == 3:
                s["shake"] = not s["shake"]
            elif i == 4:
                s["fullscreen"] = not s["fullscreen"]
                if not self.windowed:
                    self.apply_fullscreen()
            elif i == 5 and a == "ok":
                self.leave_options()
                return
            self.sfx("select" if a == "ok" else "menu")
        elif a == "back":
            self.leave_options()

    def leave_options(self):
        self.store.save()
        self.mode = self.prev_mode
        self.sfx("back")

    # ---- controls screen ---------------------------------------------------------------
    def nav_controls(self, a):
        rows = len(ACTIONS) + 2
        if a == "up":
            self.ctl_row = (self.ctl_row - 1) % rows
            self.sfx("menu")
        elif a == "down":
            self.ctl_row = (self.ctl_row + 1) % rows
            self.sfx("menu")
        elif a == "left" and self.ctl_row < len(ACTIONS):
            self.ctl_col = (self.ctl_col - 1) % SLOTS
            self.sfx("menu")
        elif a == "right" and self.ctl_row < len(ACTIONS):
            self.ctl_col = (self.ctl_col + 1) % SLOTS
            self.sfx("menu")
        elif a == "ok":
            if self.ctl_row < len(ACTIONS):
                self.capture = (ACTIONS[self.ctl_row][0], self.ctl_col)
                self.cap_t = 0.0
                self.input.scan()
                self.sfx("select")
            elif self.ctl_row == len(ACTIONS):
                self.store.bindings = controls.default_bindings()
                self.input.bindings = self.store.bindings
                self.store.save()
                self.sfx("select")
            else:
                self.leave_controls()
        elif a == "back":
            self.leave_controls()

    def leave_controls(self):
        self.store.save()
        self.mode = self.prev_mode
        self.sfx("back")

    def clear_slot(self):
        if self.ctl_row < len(ACTIONS):
            self.store.bindings[ACTIONS[self.ctl_row][0]][self.ctl_col] = ""
            self.store.save()
            self.sfx("back")

    def handle_capture(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.capture = None
            self.sfx("back")
            return
        b = controls.event_to_binding(ev, self.input.rest_for_events())
        if not b:
            return
        action, slot = self.capture
        bind = self.store.bindings
        for k in bind:                      # a button can only do one thing: take it from the others
            for i in range(SLOTS):
                if bind[k][i] == b:
                    bind[k][i] = ""
        bind[action][slot] = b
        self.capture = None
        self.store.save()
        self.sfx("select")

    # ---- pause -------------------------------------------------------------------------
    PAUSE_ITEMS = ["RESUME", "CONTROLS", "OPTIONS", "QUIT TABLE", "EXIT TO ARCADE"]

    def open_pause(self):
        self.mode = "pause"
        self.pause_i = 0
        self.sfx("select")
        for f in self.game.table.flippers:
            f.pressed = False
        self.game.pressed = {"left": False, "right": False}
        self.game.charging = False
        self.game.charge = 0.0

    def nav_pause(self, a):
        n = len(self.PAUSE_ITEMS)
        if a == "up":
            self.pause_i = (self.pause_i - 1) % n
            self.sfx("menu")
        elif a == "down":
            self.pause_i = (self.pause_i + 1) % n
            self.sfx("menu")
        elif a == "back":
            self.resume()
        elif a == "ok":
            item = self.PAUSE_ITEMS[self.pause_i]
            self.sfx("select")
            if item == "RESUME":
                self.resume()
            elif item == "CONTROLS":
                self.prev_mode = "pause"
                self.mode = "controls"
                self.ctl_row = self.ctl_col = 0
            elif item == "OPTIONS":
                self.prev_mode = "pause"
                self.mode = "options"
                self.opt_i = 0
            elif item == "QUIT TABLE":
                self.mode = "title"
                self.game = None
            else:
                self.quit()

    def resume(self):
        self.mode = "play"
        self.input.bindings = self.store.bindings
        self.game.acc = 0.0
        self.input.held = {a: False for a, _ in ACTIONS}
        self.input.prev = dict(self.input.held)
        self.hold_off = True

    # ---- game over / initials / scores ------------------------------------------------------
    def end_game(self):
        g = self.game
        key = g.table.key
        if self.store.qualifies(key, g.score):
            self.mode = "initials"
            self.name = [0, 0, 0]
            self.name_pos = 0
            self.sfx("extra")
        else:
            self.mode = "scores"

    def nav_initials(self, a):
        p = self.name_pos
        if a == "up":
            self.name[p] = (self.name[p] + 1) % 26
            self.sfx("menu")
        elif a == "down":
            self.name[p] = (self.name[p] - 1) % 26
            self.sfx("menu")
        elif a == "right":
            self.name_pos = min(2, p + 1)
        elif a == "left":
            self.name_pos = max(0, p - 1)
        elif a == "ok":
            if p < 2:
                self.name_pos += 1
                self.sfx("menu")
            else:
                self.store.add_score(self.game.table.key, "".join(chr(65 + n) for n in self.name), self.game.score)
                self.sfx("select")
                self.mode = "scores"
        elif a == "back":
            self.name_pos = max(0, p - 1)

    def nav_scores(self, a):
        if a in ("ok", "back"):
            self.sfx("select")
            self.mode = "title"
            self.game = None

    # ---- per frame ------------------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        for s in self.stars:
            s[1] += s[2] * 20 * dt
            if s[1] > CH:
                s[1] = 0
                s[0] = random.uniform(0, CW)
        if self.capture:
            self.cap_t += dt
            if self.cap_t > 8:
                self.capture = None
        g = self.game
        if self.mode == "play" and g:
            if self.override is not None:
                held = self.override(g, self)
                pressed = {a: held.get(a, False) and not self.input.held.get(a, False) for a in held}
                released = {a: self.input.held.get(a, False) and not held.get(a, False) for a in held}
                self.input.held = dict(held)
            else:
                held, pressed, released = self.input.poll()
            if getattr(self, "hold_off", False):
                # swallow whatever was held when we un-paused until it is released
                if not any(held.values()):
                    self.hold_off = False
                held = {a: False for a in held}
                pressed = {a: False for a in pressed}
                released = {a: False for a in released}
            g.set_flipper("left", held["left"])
            g.set_flipper("right", held["right"])
            if pressed["launch"]:
                g.plunger(True)
            if released["launch"]:
                g.plunger(False)
            if pressed["nudge_l"]:
                g.nudge(-1)
            if pressed["nudge_r"]:
                g.nudge(1)
            if pressed["nudge_u"]:
                g.nudge(0)
            if pressed["pause"]:
                self.open_pause()
                return
            g.update(dt)
            if self.store.settings["shake"] and g.shake > 0:
                m = g.shake * 4
                self.shake_off = (int(random.uniform(-m, m)), int(random.uniform(-m, m)))
            else:
                self.shake_off = (0, 0)
            if g.state == "gameover" and g.state_t > 4.0:
                self.end_game()

    # ---- drawing -----------------------------------------------------------------------------------
    def draw_bg(self, c, color=(8, 6, 24)):
        c.fill(color)
        for x, y, k in self.stars:
            v = int(60 + 150 * k)
            c.set_at((int(x), int(y)), (v, v, min(255, v + 30)))

    def hints(self):
        b = self.store.bindings
        pr = lambda a: controls.pretty(b[a][0]) + ("/" + controls.pretty(b[a][1]) if b[a][1] else "")
        return ["FLIP  " + pr("left"), "      " + pr("right"), "LAUNCH " + pr("launch"), "NUDGE  " + pr("nudge_u")]

    def draw(self):
        c = self.canvas
        m = self.mode
        if m == "play" or (m == "pause"):
            self.draw_play(c)
            if m == "pause":
                self.draw_pause(c)
        elif m == "title":
            self.draw_title(c)
        elif m == "options":
            self.draw_options(c)
        elif m == "controls":
            self.draw_controls(c)
        elif m == "initials":
            self.draw_initials(c)
        elif m == "scores":
            self.draw_scores(c)
        if m != "play" or self.shake_off == (0, 0):
            self.screen.blit(c, (0, 0))
        else:
            self.screen.fill((0, 0, 0))
            self.screen.blit(c, self.shake_off)
        pygame.display.flip()

    def draw_play(self, c):
        g = self.game
        self.r.draw_table(c, g)
        hi = self.store.scores[g.table.key][0][1]
        render.draw_hud(self.r, c, g, hi, self.hints())
        if g.state == "launch" and g.state_t > 0.5 and not g.charging:
            if int(self.t * 2) % 2 == 0:
                self.r.fonts.text(c, "HOLD LAUNCH", 8, (255, 255, 255), (int(render.tx(520)), int(render.ty(900))), "tr")

    def draw_title(self, c):
        r, f = self.r, self.r.fonts
        t = self.tables[self.sel_table]
        pal = t.pal
        self.draw_bg(c)
        # preview of the selected table in the middle
        st = r.static[t.key]
        if t.key == "kraken":
            preview = self.cove_preview
            preview.time = self.t
            preview.kraken.update(preview,0)
            st = st.copy()
            r.draw_kraken(st,preview)
        prev = st.subsurface(pygame.Rect(318, 0, 320, CH)).copy()
        if t.key == "island":
            r.rex(prev,153,214,22 if self.t%4<3.25 else 3,round(2*math.sin(self.t*1.55)))
        c.blit(prev, (318, 0))
        shade = pygame.Surface((320, CH), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 70))
        c.blit(shade, (318, 0))
        # title
        for i, ch in enumerate("PINBALL"):
            col = [(255, 80, 200), (255, 230, 90), (90, 220, 255), (120, 255, 160)][(i + int(self.t * 3)) % 4]
            f.text(c, ch, 32, col, (24 + i * 38, 28 + int(3 * math.sin(self.t * 3 + i))))
        f.text(c, "SIX TABLES  -  ONE BALL", 8, (200, 210, 255), (28, 80))
        for i, item in enumerate(self.TITLE_ITEMS):
            sel = i == self.menu_i
            col = (255, 230, 90) if sel else (160, 170, 210)
            f.text(c, ("> " if sel else "  ") + item, 16, col, (28, 150 + i * 40))
        f.text(c, "LEFT/RIGHT: CHOOSE TABLE", 8, (140, 150, 200), (28, 360))
        f.text(c, "A/ENTER: SELECT", 8, (140, 150, 200), (28, 376))
        # carousel header
        f.text(c, "<", 16, pal["accent2"], (300, 250), "mc")
        f.text(c, ">", 16, pal["accent2"], (660, 250), "mc")
        pygame.draw.rect(c, (0, 0, 0), (318, 478, 324, 62))
        f.text(c, t.name, 16, pal["accent2"], (480, 486), "tc")
        f.text(c, t.tagline, 8, pal["text"], (480, 512), "tc")
        for i in range(len(self.tables)):
            pygame.draw.circle(c, (255, 255, 255) if i == self.sel_table else (70, 70, 100), (480 + (2*i - len(self.tables) + 1) * 8, 470), 4)
        # scores and rules on the right
        x = 680
        f.text(c, "HIGH SCORES", 16, pal["accent"], (x, 28))
        for i, (n, s) in enumerate(self.store.scores[t.key]):
            f.text(c, f"{i + 1}. {n}", 8, pal["text"], (x, 70 + i * 22))
            f.text(c, f"{s:,}", 8, (255, 230, 90) if i == 0 else pal["text"], (930, 70 + i * 22), "tr")
        f.text(c, "HOW TO SCORE", 8, pal["accent"], (x, 210))
        y = 230
        for line in t.rules_text:
            for k, part in enumerate(render.wrap_text(line, 34)):
                f.text(c, part, 8, (210, 215, 240), (x + (0 if k == 0 else 8), y))
                y += 12
            y += 6
        f.text(c, f"{self.store.settings['balls']} BALLS PER GAME", 8, (140, 150, 200), (x, 400))

    def panel(self, c, title, rect=(130, 40, 700, 460)):
        pygame.draw.rect(c, (6, 4, 18), rect)
        pygame.draw.rect(c, (90, 220, 255), rect, 2)
        self.r.fonts.text(c, title, 16, (255, 230, 90), (rect[0] + rect[2] // 2, rect[1] + 16), "tc")

    def draw_options(self, c):
        f = self.r.fonts
        self.draw_bg(c)
        self.panel(c, "OPTIONS", (180, 60, 600, 420))
        for i, (k, v) in enumerate(self.option_rows()):
            sel = i == self.opt_i
            col = (255, 230, 90) if sel else (170, 180, 220)
            y = 140 + i * 48
            f.text(c, ("> " if sel else "  ") + k, 16, col, (220, y))
            if v:
                f.text(c, ("< " + v + " >") if sel else v, 16, col, (740, y), "tr")
        f.text(c, "UP/DOWN MOVE   LEFT/RIGHT CHANGE   BACK EXIT", 8, (140, 150, 200), (480, 440), "tc")

    def draw_controls(self, c):
        f = self.r.fonts
        self.draw_bg(c)
        self.panel(c, "CONTROLS", (60, 24, 840, 492))
        b = self.store.bindings
        f.text(c, "EACH ACTION HAS 3 SLOTS: KEYBOARD, GAMEPAD BUTTONS, DPAD OR STICK", 8, (170, 180, 220), (480, 62), "tc")
        for i, (a, label) in enumerate(ACTIONS):
            y = 96 + i * 46
            row_sel = i == self.ctl_row
            f.text(c, label, 8, (255, 230, 90) if row_sel else (200, 205, 235), (84, y + 10))
            for s in range(SLOTS):
                rect = pygame.Rect(330 + s * 190, y, 178, 34)
                sel = row_sel and s == self.ctl_col
                cap = self.capture == (a, s)
                pygame.draw.rect(c, (40, 30, 70) if not sel else (80, 60, 20), rect)
                pygame.draw.rect(c, (255, 230, 90) if sel else (70, 80, 130), rect, 2)
                txt = "PRESS..." if cap else controls.pretty(b[a][s])
                if cap and int(self.t * 4) % 2:
                    txt = ""
                f.text(c, txt[:14], 8, (255, 255, 255) if not cap else (255, 120, 120), rect.center, "mc")
        for j, label in enumerate(("RESET TO DEFAULTS", "BACK")):
            i = len(ACTIONS) + j
            sel = self.ctl_row == i
            f.text(c, ("> " if sel else "  ") + label, 16, (255, 230, 90) if sel else (170, 180, 220), (84, 96 + len(ACTIONS) * 46 + 6 + j * 28))
        if self.capture:
            f.text(c, "PRESS A KEY OR GAMEPAD BUTTON  -  ESC CANCELS", 8, (255, 120, 120), (480, 494), "tc")
        else:
            f.text(c, "OK: REBIND   DEL/X: CLEAR SLOT   BACK: EXIT", 8, (140, 150, 200), (480, 494), "tc")

    def draw_pause(self, c):
        f = self.r.fonts
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 170))
        c.blit(sh, (0, 0))
        self.panel(c, "PAUSED", (300, 110, 360, 320))
        for i, item in enumerate(self.PAUSE_ITEMS):
            sel = i == self.pause_i
            f.text(c, ("> " if sel else "  ") + item, 16 if len(item) < 12 else 8, (255, 230, 90) if sel else (170, 180, 220), (330, 180 + i * 46))

    def draw_initials(self, c):
        f = self.r.fonts
        g = self.game
        self.draw_bg(c)
        self.panel(c, "NEW HIGH SCORE!", (180, 80, 600, 380))
        f.text(c, g.table.name, 8, g.table.pal["accent2"], (480, 140), "tc")
        f.text(c, f"{g.score:,}", 32, (255, 255, 255), (480, 180), "tc")
        f.text(c, "ENTER YOUR INITIALS", 8, (170, 180, 220), (480, 250), "tc")
        for i in range(3):
            x = 380 + i * 80
            sel = i == self.name_pos
            col = (255, 230, 90) if sel else (200, 205, 235)
            if sel:
                f.text(c, "^", 16, col, (x, 290), "mc")
                f.text(c, "v", 16, col, (x, 380), "mc")
            f.text(c, chr(65 + self.name[i]), 32, col, (x, 335), "mc")
        f.text(c, "UP/DOWN LETTER   OK NEXT   OR TYPE", 8, (140, 150, 200), (480, 420), "tc")

    def draw_scores(self, c):
        f = self.r.fonts
        g = self.game
        t = g.table
        self.draw_bg(c)
        self.panel(c, t.name + " HIGH SCORES", (180, 60, 600, 420))
        for i, (n, s) in enumerate(self.store.scores[t.key]):
            y = 140 + i * 50
            f.text(c, f"{i + 1}.", 16, t.pal["accent"], (240, y))
            f.text(c, n, 16, (255, 255, 255), (320, y))
            f.text(c, f"{s:,}", 16, (255, 230, 90), (720, y), "tr")
        f.text(c, f"YOUR SCORE {g.score:,}", 8, (200, 205, 235), (480, 410), "tc")
        f.text(c, "PRESS OK TO CONTINUE", 8, (140, 150, 200), (480, 440), "tc")

    # ---- main loop --------------------------------------------------------------------------------------
    def run(self):
        while True:
            dt = self.clock.tick(60) / 1000.0
            for ev in pygame.event.get():
                self.handle(ev)
            self.update(dt)
            self.draw()


def main():
    windowed = "--windowed" in sys.argv
    app = App(windowed)
    try:
        app.run()
    except SystemExit:
        raise
    except Exception:
        try:
            with open(os.path.join(HERE, "pinball_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.store.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
