"""ROID RAGE - co-op asteroid smashing. Launched by the arcade menu (or: python main.py [--windowed])."""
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

import game as G
import render
from audio import Audio

SAVE = os.path.join(HERE, "roidrage_save.json")
FONT = os.path.join(HERE, "assets", "font.ttf")
CW, CH = render.CW, render.CH
DEFAULTS = {"players": 2, "cpu": 0, "diff": 1, "volume": 7, "fullscreen": True, "pads": {}}
DIFF_LABELS = ["EASY", "NORMAL", "HARD"]
ACTIONS = ["left", "right", "thrust", "brake", "fire", "bomb", "warp"]
ACTION_LABEL = {"left": "ROTATE LEFT", "right": "ROTATE RIGHT", "thrust": "THRUST", "brake": "BRAKE", "fire": "FIRE",
                "bomb": "BOMB (NUKE)", "warp": "WARP (ESCAPE)"}

K = pygame
KEYS = [
    {"left": [K.K_a], "right": [K.K_d], "thrust": [K.K_w], "brake": [K.K_s], "fire": [K.K_f, K.K_SPACE],
     "bomb": [K.K_g], "warp": [K.K_h]},
    {"left": [K.K_LEFT], "right": [K.K_RIGHT], "thrust": [K.K_UP], "brake": [K.K_DOWN], "fire": [K.K_RCTRL, K.K_KP0],
     "bomb": [K.K_RSHIFT, K.K_KP1], "warp": [K.K_KP_PERIOD, K.K_KP2]},
]


def default_joy(dev, action):
    """Gamepad defaults: stick or d-pad turns and thrusts; A or the right bumper fires, B bombs, X warps."""
    if action == "left":
        return [["a", dev, 0, -1], ["h", dev, 0, -1, 0]]
    if action == "right":
        return [["a", dev, 0, 1], ["h", dev, 0, 1, 0]]
    if action == "thrust":
        return [["a", dev, 1, -1], ["h", dev, 0, 0, 1]]
    if action == "brake":
        return [["a", dev, 1, 1], ["h", dev, 0, 0, -1]]
    btn = {"fire": [0, 5], "bomb": [1, 3], "warp": [2, 4]}[action]
    return [["b", dev, b] for b in btn]


def bind_label(b):
    if b[0] == "b":
        return "PAD%d BTN %d" % (b[1] + 1, b[2])
    if b[0] == "a":
        return "PAD%d AXIS %d %s" % (b[1] + 1, b[2], "+" if b[3] > 0 else "-")
    if b[0] == "h":
        d = "LEFT" if b[3] < 0 else "RIGHT" if b[3] > 0 else "UP" if b[4] > 0 else "DOWN"
        return "PAD%d HAT %s" % (b[1] + 1, d)
    return "?"


class Store:
    def __init__(self):
        self.settings = json.loads(json.dumps(DEFAULTS))
        self.scores = []
        try:
            with open(SAVE, "r", encoding="utf-8") as f:
                d = json.load(f)
            for k, v in d.get("settings", {}).items():
                if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
                    self.settings[k] = v
            for s in d.get("scores", []):
                if isinstance(s, list) and len(s) == 3:
                    self.scores.append([str(s[0])[:3], int(s[1]), int(s[2])])
        except Exception:
            pass
        if not self.scores:
            self.scores = [["ROK", 400000, 14], ["DAD", 250000, 11], ["SON", 150000, 9], ["ACE", 80000, 7], ["ZAP", 40000, 5]]

    def save(self):
        try:
            tmp = SAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"settings": self.settings, "scores": self.scores}, f)
            os.replace(tmp, SAVE)
        except Exception:
            pass

    def qualifies(self, score):
        return score > 0 and (len(self.scores) < 8 or score > self.scores[-1][1])

    def add_score(self, name, score, wave):
        self.scores.append([name, score, wave])
        self.scores.sort(key=lambda s: -s[1])
        self.scores = self.scores[:8]
        self.save()


class Pad:
    """Keyboard + gamepad bindings for both players, read as held / pressed flags per action."""

    def __init__(self, store):
        self.store = store
        self.joys = []
        self.held = [{a: False for a in ACTIONS} for _ in range(2)]
        self.pressed = [{a: False for a in ACTIONS} for _ in range(2)]
        self.block = True
        self.scan()

    def scan(self):
        self.joys = []
        try:
            for i in range(pygame.joystick.get_count()):
                j = pygame.joystick.Joystick(i)
                try:
                    j.init()
                except Exception:
                    pass
                self.joys.append(j)
        except Exception:
            pass

    def binds(self, p, action):
        custom = self.store.settings["pads"].get(str(p), {}).get(action)
        if custom:
            return custom
        return default_joy(p, action)

    def set_bind(self, p, action, b):
        self.store.settings["pads"].setdefault(str(p), {})[action] = [b]
        self.store.save()

    def reset(self, p):
        self.store.settings["pads"].pop(str(p), None)
        self.store.save()

    def dev_of(self, ev):
        iid = getattr(ev, "instance_id", None)
        for i, j in enumerate(self.joys):
            try:
                if iid is not None and j.get_instance_id() == iid:
                    return i
            except Exception:
                pass
        return getattr(ev, "joy", 0)

    def active(self, b):
        try:
            if b[1] >= len(self.joys):
                return False
            j = self.joys[b[1]]
            if b[0] == "b":
                return b[2] < j.get_numbuttons() and bool(j.get_button(b[2]))
            if b[0] == "a":
                return b[2] < j.get_numaxes() and j.get_axis(b[2]) * b[3] > 0.5
            if b[0] == "h":
                if b[2] >= j.get_numhats():
                    return False
                x, y = j.get_hat(b[2])
                return (b[3] != 0 and x == b[3]) or (b[4] != 0 and y == b[4])
        except Exception:
            pass
        return False

    def bound_buttons(self):
        out = set()
        for p in range(2):
            for a in ACTIONS:
                for b in self.binds(p, a):
                    if b[0] == "b":
                        out.add(b[2])
        return out

    def menu_role(self, button):
        for p in range(2):
            if button in [b[2] for b in self.binds(p, "fire") if b[0] == "b"]:
                return "ok"
            if button in [b[2] for b in self.binds(p, "bomb") if b[0] == "b"]:
                return "back"
        return None

    def poll(self):
        k = pygame.key.get_pressed()
        for p in range(2):
            h = {}
            for a in ACTIONS:
                v = any(k[key] for key in KEYS[p][a])
                if not v:
                    v = any(self.active(b) for b in self.binds(p, a))
                h[a] = bool(v)
            if self.block:
                h = {a: False for a in ACTIONS}
            self.pressed[p] = {a: h[a] and not self.held[p][a] for a in ACTIONS}
            self.held[p] = h
        if self.block and not any(any(self.raw_down(p)) for p in range(2)):
            self.block = False

    def raw_down(self, p):
        k = pygame.key.get_pressed()
        return [any(k[key] for key in KEYS[p][a]) or any(self.active(b) for b in self.binds(p, a)) for a in ACTIONS]

    def inputs(self, n):
        res = []
        for p in range(n):
            h, pr = self.held[p], self.pressed[p]
            res.append(dict(rot=float(h["right"]) - float(h["left"]), thrust=h["thrust"], brake=h["brake"],
                            fire=h["fire"], bombp=pr["bomb"], warpp=pr["warp"]))
        return res


class Nav:
    KEYS = {pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
            pygame.K_w: "up", pygame.K_s: "down", pygame.K_a: "left", pygame.K_d: "right",
            pygame.K_RETURN: "ok", pygame.K_SPACE: "ok", pygame.K_KP_ENTER: "ok",
            pygame.K_ESCAPE: "back", pygame.K_BACKSPACE: "back"}

    def __init__(self, pad):
        self.axis = {}
        self.pad = pad

    def convert(self, ev):
        if ev.type == pygame.KEYDOWN:
            return self.KEYS.get(ev.key)
        if ev.type == pygame.JOYBUTTONDOWN:
            if ev.button in (0, 7):
                return "ok"
            if ev.button in (1, 6):
                return "back"
            return self.pad.menu_role(ev.button)
        if ev.type == pygame.JOYHATMOTION:
            x, y = ev.value
            return "left" if x < 0 else "right" if x > 0 else "up" if y > 0 else "down" if y < 0 else None
        if ev.type == pygame.JOYAXISMOTION and ev.axis in (0, 1):
            key = (getattr(ev, "instance_id", getattr(ev, "joy", 0)), ev.axis)
            was = self.axis.get(key, 0)
            now = 1 if ev.value > 0.6 else -1 if ev.value < -0.6 else 0
            self.axis[key] = now
            if now and now != was:
                if ev.axis == 0:
                    return "right" if now > 0 else "left"
                return "down" if now > 0 else "up"
        return None


NAME_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!? "


class App:
    TITLE_ITEMS = ["PLAY", "PLAYERS", "DIFFICULTY", "CONTROLS", "VOLUME", "EXIT"]
    PAUSE_ITEMS = ["RESUME", "QUIT GAME", "EXIT TO ARCADE"]
    OVER_ITEMS = ["PLAY AGAIN", "MAIN MENU"]
    CTRL_ITEMS = ["PLAYER 1 BUTTONS", "PLAYER 2 BUTTONS", "BUTTON TEST", "BACK"]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Roid Rage")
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
        self.pad = Pad(self.store)
        self.nav = Nav(self.pad)
        self.clock = pygame.time.Clock()
        self.mode = "title"
        self.menu_i = self.pause_i = self.over_i = self.ctrl_i = self.remap_i = 0
        self.remap_p = 0
        self.t = 0.0
        self.g = None
        self.up_cur = [1, 1]
        self.raw = []
        self.name = [0, 0, 0]
        self.name_i = 0
        rng = random.Random(3)
        self.bgrocks = []
        for i in range(9):
            r = G.Rock(rng.uniform(0, CW), rng.uniform(0, CH), rng.uniform(-30, 30), rng.uniform(-30, 30),
                       rng.choice((1, 2, 2)), rng.choice(("rock", "rock", "rock", "gold", "fire")), rng)
            self.bgrocks.append(r)

    def make_window(self):
        fs = self.store.settings["fullscreen"] and not self.windowed
        try:
            if fs:
                return pygame.display.set_mode((CW, CH), pygame.FULLSCREEN | pygame.SCALED)
            return pygame.display.set_mode((CW, CH), pygame.RESIZABLE | pygame.SCALED)
        except Exception:
            try:
                return pygame.display.set_mode((CW, CH))
            except Exception:
                return pygame.display.set_mode((640, 360))

    def sfx(self, n, v=1.0):
        self.audio.play(n, v)

    def quit(self):
        self.store.save()
        pygame.quit()
        sys.exit(0)

    # ---- events ------------------------------------------------------------------------------
    def log_raw(self, ev):
        s = None
        d = self.pad.dev_of(ev) + 1 if ev.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP, pygame.JOYHATMOTION, pygame.JOYAXISMOTION) else 0
        if ev.type == pygame.JOYBUTTONDOWN:
            s = "PAD%d BUTTON %d DOWN" % (d, ev.button)
        elif ev.type == pygame.JOYHATMOTION and ev.value != (0, 0):
            s = "PAD%d HAT %s" % (d, str(ev.value))
        elif ev.type == pygame.JOYAXISMOTION and abs(ev.value) > 0.6:
            s = "PAD%d AXIS %d %s" % (d, ev.axis, "+" if ev.value > 0 else "-")
        if s and (not self.raw or self.raw[-1] != s):
            self.raw.append(s)
            self.raw = self.raw[-9:]

    def handle(self, ev):
        if ev.type == pygame.QUIT:
            self.quit()
        if ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self.pad.scan()
            return
        if self.mode == "capture":
            return self.handle_capture(ev)
        if self.mode == "test":
            self.log_raw(ev)
        if self.mode == "play":
            g = self.g
            used = self.pad.bound_buttons()
            pause = (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_p)) or \
                    (ev.type == pygame.JOYBUTTONDOWN and ev.button in (6, 7) and ev.button not in used)
            if pause and g.phase in ("play", "clear"):
                self.mode = "pause"
                self.pause_i = 0
                self.sfx("select")
            return
        a = self.nav.convert(ev)
        if a:
            getattr(self, "nav_" + self.mode)(a)

    def menu_move(self, a, i, n):
        if a == "up":
            self.sfx("menu")
            return (i - 1) % n
        if a == "down":
            self.sfx("menu")
            return (i + 1) % n
        return i

    def nav_title(self, a):
        s = self.store.settings
        n = len(self.TITLE_ITEMS)
        if a in ("up", "down"):
            self.menu_i = self.menu_move(a, self.menu_i, n)
        elif a in ("left", "right", "ok"):
            d = -1 if a == "left" else 1
            item = self.TITLE_ITEMS[self.menu_i]
            if item == "PLAY" and a == "ok":
                self.sfx("select")
                self.start_game()
                return
            if item == "EXIT" and a == "ok":
                self.quit()
            if item == "CONTROLS":
                if a == "ok":
                    self.sfx("select")
                    self.mode = "controls"
                    self.ctrl_i = 0
                return
            if item == "PLAYERS":
                mode = 2 if s["players"] == 2 else (1 if s["cpu"] else 0)
                mode = (mode + (1 if a != "left" else -1)) % 3
                s["players"] = 2 if mode == 2 else 1
                s["cpu"] = 1 if mode == 1 else 0
            elif item == "DIFFICULTY":
                s["diff"] = (s["diff"] + d) % 3
            elif item == "VOLUME":
                s["volume"] = (s["volume"] + 1) % 11 if a == "ok" else max(0, min(10, s["volume"] + d))
                self.audio.volume = s["volume"] / 10.0
            self.sfx("menu")
            self.store.save()
        elif a == "back":
            self.menu_i = n - 1

    def start_game(self):
        s = self.store.settings
        cpu = s["players"] == 1 and bool(s["cpu"])
        self.g = G.Game(2 if cpu else s["players"], s["diff"], self.sfx, cpu=cpu)
        self.mode = "play"
        self.pad.block = True
        self.up_cur = [1, 1]

    def nav_pause(self, a):
        n = len(self.PAUSE_ITEMS)
        if a in ("up", "down"):
            self.pause_i = self.menu_move(a, self.pause_i, n)
        elif a == "back":
            self.resume()
        elif a == "ok":
            item = self.PAUSE_ITEMS[self.pause_i]
            self.sfx("select")
            if item == "RESUME":
                self.resume()
            elif item == "QUIT GAME":
                self.mode = "title"
                self.g = None
            else:
                self.quit()

    def resume(self):
        self.mode = "play"
        self.pad.block = True

    def nav_over(self, a):
        if a in ("up", "down", "left", "right"):
            self.over_i = self.menu_move("up" if a in ("up", "left") else "down", self.over_i, 2)
        elif a in ("ok", "back"):
            self.sfx("select")
            if a == "ok" and self.over_i == 0:
                self.start_game()
            else:
                self.mode = "title"
                self.g = None

    def nav_name(self, a):
        if a == "up":
            self.name[self.name_i] = (self.name[self.name_i] + 1) % len(NAME_CHARS)
            self.sfx("menu")
        elif a == "down":
            self.name[self.name_i] = (self.name[self.name_i] - 1) % len(NAME_CHARS)
            self.sfx("menu")
        elif a == "left":
            self.name_i = max(0, self.name_i - 1)
        elif a == "right":
            self.name_i = min(2, self.name_i + 1)
        elif a == "ok":
            self.sfx("select")
            if self.name_i < 2:
                self.name_i += 1
            else:
                nm = "".join(NAME_CHARS[i] for i in self.name).strip() or "???"
                self.store.add_score(nm, self.g.score, self.g.wave)
                self.mode = "over"
                self.over_i = 0
        elif a == "back":
            self.name_i = max(0, self.name_i - 1)

    def nav_controls(self, a):
        n = len(self.CTRL_ITEMS)
        if a in ("up", "down"):
            self.ctrl_i = self.menu_move(a, self.ctrl_i, n)
        elif a == "back":
            self.mode = "title"
        elif a == "ok":
            self.sfx("select")
            if self.ctrl_i < 2:
                self.remap_p = self.ctrl_i
                self.remap_i = 0
                self.mode = "remap"
            elif self.ctrl_i == 2:
                self.raw = []
                self.mode = "test"
            else:
                self.mode = "title"

    def nav_test(self, a):
        if a == "back":
            self.mode = "controls"

    def nav_remap(self, a):
        n = len(ACTIONS) + 2
        if a in ("up", "down"):
            self.remap_i = self.menu_move(a, self.remap_i, n)
        elif a == "back":
            self.mode = "controls"
        elif a == "ok":
            self.sfx("select")
            if self.remap_i < len(ACTIONS):
                self.mode = "capture"
            elif self.remap_i == len(ACTIONS):
                self.pad.reset(self.remap_p)
            else:
                self.mode = "controls"

    def handle_capture(self, ev):
        b = None
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.mode = "remap"
            return
        d = self.pad.dev_of(ev)
        if ev.type == pygame.JOYBUTTONDOWN:
            b = ["b", d, ev.button]
        elif ev.type == pygame.JOYHATMOTION and ev.value != (0, 0):
            x, y = ev.value
            b = ["h", d, ev.hat, x if x else 0, y if (y and not x) else 0]
        elif ev.type == pygame.JOYAXISMOTION and abs(ev.value) > 0.7:
            b = ["a", d, ev.axis, 1 if ev.value > 0 else -1]
        if b:
            self.pad.set_bind(self.remap_p, ACTIONS[self.remap_i], b)
            self.sfx("select")
            if self.remap_i < len(ACTIONS) - 1:
                self.remap_i += 1
            self.mode = "remap"
            self.pad.block = True

    # ---- per frame ---------------------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        if self.mode == "play" and self.g:
            g = self.g
            self.pad.poll()
            if g.phase == "upgrade":
                self.update_upgrade(g)
                g.update(dt, [])
                return
            g.update(dt, self.pad.inputs(g.n))
            if g.phase == "gameover" and g.go_t > 2.6:
                if self.store.qualifies(g.score):
                    self.mode = "name"
                    self.name = [0, 0, 0]
                    self.name_i = 0
                else:
                    self.mode = "over"
                    self.over_i = 0
        elif self.mode in ("title", "controls", "remap", "capture", "test"):
            for r in self.bgrocks:
                r.x = (r.x + r.vx * dt) % CW
                r.y = (r.y + r.vy * dt) % CH
                r.ang += r.spin * dt

    def update_upgrade(self, g):
        for p in g.players:
            i = p.i
            if p.cpu or g.up_done[i]:
                continue
            pr = self.pad.pressed[i]
            if pr["left"]:
                self.up_cur[i] = max(0, self.up_cur[i] - 1)
                self.sfx("menu")
            if pr["right"]:
                self.up_cur[i] = min(2, self.up_cur[i] + 1)
                self.sfx("menu")
            if pr["fire"] or pr["bomb"]:
                g.choose(i, self.up_cur[i])
                if g.phase != "upgrade":
                    self.pad.block = True
                    self.up_cur = [1, 1]
                    return

    # ---- drawing -------------------------------------------------------------------------------------
    def draw(self):
        c = self.canvas
        m = self.mode
        if m in ("play", "pause") and self.g:
            if self.g.phase == "upgrade":
                self.r.draw_upgrade(c, self.g, self.up_cur, self.t)
            else:
                self.r.draw(c, self.g, self.t)
            if m == "pause":
                self.draw_pause(c)
        elif m in ("over", "name") and self.g:
            self.r.draw(c, self.g, self.t)
            self.draw_over(c) if m == "over" else self.draw_name(c)
        else:
            self.draw_title(c)
            if m != "title":
                self.draw_controls(c)
        self.screen.blit(c, (0, 0))
        pygame.display.flip()

    def panel(self, c, title, rect, col=render.CYAN):
        pygame.draw.rect(c, (6, 4, 18), rect)
        pygame.draw.rect(c, col, rect, 2)
        self.r.fonts.text(c, title, 16, render.YELLOW, (rect[0] + rect[2] // 2, rect[1] + 14), "tc")

    def draw_title(self, c):
        f = self.r.fonts
        s = self.store.settings
        self.r.title_bg(c, self.bgrocks, self.t)
        # logo
        for dx, dy, col in ((3, 3, (120, 20, 90)), (0, 0, render.MAGENTA)):
            f.text(c, "ROID", 64, col, (60 + dx, 40 + dy), "tl", False)
        for dx, dy, col in ((3, 3, (20, 90, 120)), (0, 0, render.CYAN)):
            f.text(c, "RAGE", 64, col, (60 + dx, 112 + dy), "tl", False)
        f.text(c, "CO-OP ROCK SMASHING", 10, render.YELLOW, (62, 188), "tl")
        items = self.TITLE_ITEMS
        players = "2 PLAYER CO-OP" if s["players"] == 2 else ("1 PLAYER + CPU" if s["cpu"] else "1 PLAYER")
        vals = {"PLAYERS": players, "DIFFICULTY": DIFF_LABELS[s["diff"]], "VOLUME": "%d" % s["volume"]}
        for i, it in enumerate(items):
            sel = i == self.menu_i and self.mode == "title"
            y = 236 + i * 40
            col = render.YELLOW if sel else (170, 180, 220)
            f.text(c, ("> " if sel else "  ") + it, 16, col, (62, y))
            if it in vals:
                f.text(c, "< %s >" % vals[it] if sel else vals[it], 12, col, (360, y + 3), "tl")
        # high scores
        self.panel(c, "HIGH SCORES", (600, 40, 330, 300), render.MAGENTA)
        for i, (nm, sc, wv) in enumerate(self.store.scores):
            y = 88 + i * 30
            col = render.YELLOW if i == 0 else render.WHITE
            f.text(c, "%d" % (i + 1), 10, render.GREY, (622, y))
            f.text(c, nm, 12, col, (656, y))
            f.text(c, "%d" % sc, 12, col, (800, y), "tr")
            f.text(c, "W%d" % wv, 8, render.GREY, (908, y + 2), "tr")
        f.text(c, "STICK TURN + THRUST    A FIRE    B BOMB    X WARP", 8, render.GREY, (CW // 2, CH - 26), "tc")

    def draw_controls(self, c):
        f = self.r.fonts
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 205))
        c.blit(sh, (0, 0))
        m = self.mode
        if m == "controls":
            self.panel(c, "CONTROLS", (250, 130, 460, 290))
            for i, item in enumerate(self.CTRL_ITEMS):
                sel = i == self.ctrl_i
                f.text(c, ("> " if sel else "  ") + item, 16, render.YELLOW if sel else (170, 180, 220), (290, 200 + i * 44))
            f.text(c, "P1 WASD + F FIRE  G BOMB  H WARP", 8, render.GREY, (CW // 2, 380), "tc")
            f.text(c, "P2 ARROWS + RCTRL FIRE  RSHIFT BOMB  NUM. WARP", 8, render.GREY, (CW // 2, 398), "tc")
        elif m == "test":
            self.panel(c, "BUTTON TEST", (200, 80, 560, 380))
            f.text(c, "PRESS ANY BUTTON ON A CONTROLLER", 8, render.WHITE, (CW // 2, 130), "tc")
            f.text(c, "PADS FOUND: %d" % len(self.pad.joys), 8, render.CYAN, (CW // 2, 154), "tc")
            for i, s in enumerate(reversed(self.raw)):
                f.text(c, s, 8, render.YELLOW if i == 0 else render.GREY, (240, 190 + i * 22))
            f.text(c, "ESC / BACK TO EXIT", 8, render.GREY, (CW // 2, 435), "tc")
        else:
            p = self.remap_p
            self.panel(c, "PLAYER %d BUTTONS" % (p + 1), (170, 40, 620, 460))
            for i, a in enumerate(ACTIONS):
                sel = i == self.remap_i
                col = render.YELLOW if sel else (170, 180, 220)
                y = 90 + i * 40
                f.text(c, ("> " if sel else "  ") + ACTION_LABEL[a], 10, col, (200, y))
                b = self.pad.binds(p, a)
                lbl = bind_label(b[0]) + (" +" if len(b) > 1 else "")
                if m == "capture" and sel:
                    lbl = "PRESS A BUTTON..." if int(self.t * 3) % 2 else ""
                f.text(c, lbl, 10, col, (760, y), "tr")
            y = 90 + len(ACTIONS) * 40
            for j, item in enumerate(["RESET TO DEFAULTS", "BACK"]):
                sel = self.remap_i == len(ACTIONS) + j
                f.text(c, ("> " if sel else "  ") + item, 10, render.YELLOW if sel else (170, 180, 220), (200, y + j * 28))
            f.text(c, "PUSH THE STICK TO SET A TURN / THRUST DIRECTION. ESC CANCELS.", 8, render.GREY, (CW // 2, 478), "tc")

    def draw_pause(self, c):
        f = self.r.fonts
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 190))
        c.blit(sh, (0, 0))
        self.panel(c, "PAUSED", (300, 140, 360, 260))
        for i, item in enumerate(self.PAUSE_ITEMS):
            sel = i == self.pause_i
            f.text(c, ("> " if sel else "  ") + item, 16, render.YELLOW if sel else (170, 180, 220), (340, 210 + i * 46))

    def draw_over(self, c):
        f = self.r.fonts
        g = self.g
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 190))
        c.blit(sh, (0, 0))
        self.panel(c, "GAME OVER", (230, 90, 500, 360), render.RED)
        f.text(c, "FINAL SCORE  %d" % g.score, 16, render.YELLOW, (480, 150), "tc")
        f.text(c, "REACHED WAVE %d" % g.wave, 10, render.WHITE, (480, 196), "tc")
        f.text(c, "ROCKS SMASHED %d" % g.stats["rocks"], 10, render.WHITE, (480, 220), "tc")
        f.text(c, "UFOS %d   MOTHERSHIPS %d" % (g.stats["ufos"], g.stats["bosses"]), 10, render.WHITE, (480, 244), "tc")
        for k, p in enumerate(g.players):
            f.text(c, "%s  %d" % (p.name, p.score), 10, render.PCOL[p.i], (480, 276 + k * 22), "tc")
        for i, item in enumerate(self.OVER_ITEMS):
            sel = i == self.over_i
            f.text(c, ("> " if sel else "  ") + item, 16, render.YELLOW if sel else (170, 180, 220), (480, 346 + i * 44), "tc")

    def draw_name(self, c):
        f = self.r.fonts
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 200))
        c.blit(sh, (0, 0))
        self.panel(c, "NEW HIGH SCORE!", (230, 130, 500, 280), render.MAGENTA)
        f.text(c, "%d" % self.g.score, 16, render.YELLOW, (480, 190), "tc")
        f.text(c, "ENTER YOUR INITIALS", 8, render.WHITE, (480, 230), "tc")
        for i in range(3):
            x = 400 + i * 60
            col = render.YELLOW if i == self.name_i else render.WHITE
            f.text(c, NAME_CHARS[self.name[i]], 32, col, (x, 270))
            if i == self.name_i and int(self.t * 3) % 2 == 0:
                pygame.draw.rect(c, render.CYAN, (x - 2, 312, 30, 4))
        f.text(c, "UP/DOWN: LETTER   FIRE: NEXT", 8, render.GREY, (480, 350), "tc")

    # ---- main loop -----------------------------------------------------------------------------------------
    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(60) / 1000.0)
            for ev in pygame.event.get():
                self.handle(ev)
            self.update(dt)
            self.draw()


def main():
    app = App("--windowed" in sys.argv)
    try:
        app.run()
    except SystemExit:
        raise
    except Exception:
        try:
            with open(os.path.join(HERE, "roidrage_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.store.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
