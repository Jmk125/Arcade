"""BUG OFF! - 2-player co-op top-down alien extermination. Launched by the arcade menu (or: python main.py [--windowed])."""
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
try:
    from pygame._sdl2 import controller
except ImportError:
    controller = None

import game as G
import troopers
import title
import debugmenu
import fieldbook
import drills
import biosphere
import anomalies
import bio_art
import render
from audio import Audio

SAVE = os.path.join(HERE, "bugoff_save.json")
FONT = os.path.join(HERE, "assets", "font.ttf")
CW, CH = render.CW, render.CH
SCHEMES = ["AIMED", "FACING WAY", "AUTO AIM"]
SCHEME_HELP = ["AIMED: EACH FIRE BUTTON SHOOTS ITS OWN WAY",
               "FACING WAY: ANY FIRE BUTTON SHOOTS WHERE YOU FACE",
               "AUTO AIM: ANY FIRE BUTTON SHOOTS THE CLOSEST ENEMY"]
DEFAULTS = {"players": 2, "cpu": 0, "diff": 1, "ff": 0, "volume": 7, "fullscreen": True, "pads": {}, "facing": [0, 0]}
DIFF_LABELS = ["EASY", "NORMAL", "HARD"]
ACTIONS = ["left", "right", "up", "down", "fu", "fd", "fl", "fr", "act", "wpn"]
ACTION_LABEL = {"left": "MOVE LEFT", "right": "MOVE RIGHT", "up": "MOVE UP", "down": "MOVE DOWN", "fu": "FIRE UP",
                "fd": "FIRE DOWN", "fl": "FIRE LEFT", "fr": "FIRE RIGHT", "act": "ACTION BUTTON", "wpn": "SWITCH WEAPON"}
FIRE_LETTER = {"fu": "u", "fd": "d", "fl": "l", "fr": "r"}

K = pygame
KEYS = [
    {"left": [K.K_a], "right": [K.K_d], "up": [K.K_w], "down": [K.K_s], "fu": [K.K_i], "fd": [K.K_k], "fl": [K.K_j], "fr": [K.K_l],
     "act": [K.K_u, K.K_SPACE], "wpn": [K.K_o]},
    {"left": [K.K_LEFT], "right": [K.K_RIGHT], "up": [K.K_UP], "down": [K.K_DOWN], "fu": [K.K_KP8], "fd": [K.K_KP2], "fl": [K.K_KP4],
     "fr": [K.K_KP6], "act": [K.K_KP0, K.K_RCTRL], "wpn": [K.K_KP_PERIOD]},
]


def default_joy(dev, action):
    """Gamepad defaults: stick or d-pad moves, A/B/X/Y fire down/right/left/up, a bumper is the action button."""
    if action == "left":
        return [["a", dev, 0, -1], ["h", dev, 0, -1, 0]]
    if action == "right":
        return [["a", dev, 0, 1], ["h", dev, 0, 1, 0]]
    if action == "up":
        return [["a", dev, 1, -1], ["h", dev, 0, 0, 1]]
    if action == "down":
        return [["a", dev, 1, 1], ["h", dev, 0, 0, -1]]
    btn = {"fd": [0], "fr": [1], "fl": [2], "fu": [3], "act": [5], "wpn": [4]}[action]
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
        self.worlds={}
        self.discoveries={}
        self.core_progress=dict(visits=0,wins=0)
        self.puzzle_bag = []
        try:
            with open(SAVE, "r", encoding="utf-8") as f:
                d = json.load(f)
            for k, v in d.get("settings", {}).items():
                if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
                    self.settings[k] = v
            import campaign
            self.discoveries=anomalies.load(d.get("discoveries"))
            core=d.get("core_progress",{})
            if isinstance(core,dict):
                if core.get("encountered") is True:
                    self.core_progress["encountered"]=True
                for key in ("visits","wins"):
                    if type(core.get(key)) is int and core[key]>=0:
                        self.core_progress[key]=core[key]
            records=d.get("worlds",{})
            for name,world in (records.items() if isinstance(records,dict) else []):
                if not isinstance(world,dict) or not isinstance(world.get("name"),str):continue
                sites=world.get("sites",[])
                if isinstance(sites,list):
                    seen=world.get("seen",{})
                    if not isinstance(seen,dict):seen={}
                    kills=world.get("kills",{})
                    if not isinstance(kills,dict):kills={}
                    self.worlds[name]={"name":world["name"],
                        "kills":{k:n for k,n in kills.items() if k in biosphere.BOOK and type(n) is int and n>0},
                        "seen":{key:rank for key,rank in seen.items() if key in biosphere.BOOK and rank in (1,2)},
                        "sites":[p for p in sites if
                        isinstance(p,list) and len(p)==3 and isinstance(p[0],str) and p[0] in campaign.LANDMARKS
                        and all(isinstance(u,(float,int)) and 0<=u<=1 for u in p[1:])]}
            bag = d.get("puzzle_bag", [])
            if (isinstance(bag,list) and all(k in G.PUZZLES for k in bag)
                    and len(bag)==len(set(bag))):
                if bag:
                    # Merge new lessons into an existing unfinished shuffle.
                    previous = d.get("puzzle_catalog",[k for k in G.PUZZLES if k not in ("shape","flip","sequence",*drills.lab.LESSONS,*drills.remote_ops.ROMS)])
                    if isinstance(previous,list):
                        for k in G.PUZZLES:
                            if k not in previous and k not in bag:
                                bag.insert(random.randrange(len(bag)+1),k)
                self.puzzle_bag = bag
            for s in d.get("scores", []):
                if isinstance(s, list) and len(s) == 3:
                    self.scores.append([str(s[0])[:3], int(s[1]), int(s[2])])
        except Exception:
            pass
        if not self.scores:
            self.scores = [["BUG", 30000, 3], ["DAD", 20000, 2], ["SON", 12000, 2], ["ACE", 8000, 1], ["JOE", 5000, 1]]

    def save(self):
        try:
            tmp = SAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"discoveries":self.discoveries,"core_progress":self.core_progress,"worlds":self.worlds,"settings": self.settings, "scores": self.scores, "puzzle_bag": self.puzzle_bag, "puzzle_catalog": G.PUZZLES}, f)
            os.replace(tmp, SAVE)
        except Exception:
            pass

    def qualifies(self, score):
        return score > 0 and (len(self.scores) < 8 or score > self.scores[-1][1])

    def add_score(self, name, score, level):
        self.scores.append([name, score, level])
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
        for pad in getattr(self, "controllers", {}).values():
            pad.quit()
        self.controllers = {}
        self.raw_sticks = {}
        self.joys = []
        if controller:
            try:
                controller.init()
            except pygame.error:
                pass
        try:
            for i in range(pygame.joystick.get_count()):
                j = pygame.joystick.Joystick(i)
                try:
                    j.init()
                except Exception:
                    pass
                self.joys.append(j)
                try:
                    if controller and controller.get_init() and controller.is_controller(i):
                        self.controllers[i] = controller.Controller(i)
                        continue
                    # Generic USB pads without an SDL mapping. Avoid idle triggers.
                    axes = j.get_numaxes()
                    if axes >= 4:
                        pair = (3,4) if axes >= 6 and j.get_axis(2)<-.85 and j.get_axis(5)<-.85 else (2,3)
                        if all(abs(j.get_axis(a)) < .35 for a in pair):
                            self.raw_sticks[i] = pair
                except pygame.error:
                    continue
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
        """Joystick buttons used by game actions, so pause/menu keys don't fire mid-game."""
        out = set()
        for p in range(2):
            for a in ACTIONS:
                for b in self.binds(p, a):
                    if b[0] == "b":
                        out.add(b[2])
        return out

    def menu_role(self, button):
        for p in range(2):
            if button in [b[2] for a in ("act", "fd") for b in self.binds(p, a) if b[0] == "b"]:
                return "ok"
            if button in [b[2] for b in self.binds(p, "fr") if b[0] == "b"]:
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
        out = []
        for a in ACTIONS:
            out.append(any(k[key] for key in KEYS[p][a]) or any(self.active(b) for b in self.binds(p, a)))
        return out

    def stick_aim(self, p):
        if self.block:
            return 0,0
        # Follow remapped movement controls when players swap pads.
        dev = self.binds(p, "right")[0][1]
        try:
            if dev in self.controllers:
                pad = self.controllers[dev]
                x = pad.get_axis(pygame.CONTROLLER_AXIS_RIGHTX)/32768
                y = pad.get_axis(pygame.CONTROLLER_AXIS_RIGHTY)/32768
            elif dev in self.raw_sticks:
                x,y = (self.joys[dev].get_axis(a) for a in self.raw_sticks[dev])
            else:
                return 0,0
        except pygame.error:
            return 0,0
        return (x,y) if math.hypot(x,y) >= .30 else (0,0)

    def scheme(self, p):
        """This player's shooting option: 0 aimed, 1 the way you face, 2 auto aim."""
        chosen = self.store.settings.get("facing")
        if isinstance(chosen, list) and p < len(chosen) and chosen[p] in (1, 2):
            return int(chosen[p])
        return 0

    def inputs(self, n):
        res = []
        for p in range(n):
            h, pr = self.held[p], self.pressed[p]
            fx,fy = int(h["fr"])-int(h["fl"]), int(h["fd"])-int(h["fu"])
            if not any(h[a] for a in FIRE_LETTER):
                fx,fy = self.stick_aim(p)
            res.append(dict(
                mx=float(h["right"]) - float(h["left"]), my=float(h["down"]) - float(h["up"]),
                fx=fx, fy=fy, facing=self.scheme(p) == 1, auto=self.scheme(p) == 2,
                act=h["act"], actp=pr["act"], fp=[FIRE_LETTER[a] for a in FIRE_LETTER if pr[a]], wpnp=pr["wpn"]))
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
    TITLE_ITEMS = ["PLAY", "ACADEMY", "PLAYERS", "DIFFICULTY", "FRIENDLY FIRE", "CONTROLS", "VOLUME", "EXIT"]
    PAUSE_ITEMS = ["RESUME", "ITEM GUIDE", "QUIT MISSION", "EXIT TO ARCADE"]
    OVER_ITEMS = ["PLAY AGAIN", "MAIN MENU"]
    CTRL_ITEMS = ["PLAYER 1 BUTTONS", "PLAYER 2 BUTTONS", "P1 SHOOTING", "P2 SHOOTING", "BUTTON TEST", "BACK"]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Bug Off!")
        try:
            pygame.joystick.init()
        except Exception:
            pass
        self.store = Store()
        self.archive_topic=0
        self.puzzle_bag = self.store.puzzle_bag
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
        self.lesson = self.training_i = 0
        self.book_section = self.book_index = 0
        self.practice = None
        self.saved_slides = {}
        self.over_t = 0.0
        self.up_cur = [1, 1]
        self.raw = []
        self.name = [0, 0, 0]
        self.name_i = 0
        self.rank = -1
        self.stars = [[random.random() * CW, random.random() * CH, random.choice((20, 40, 70))] for _ in range(80)]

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
        if self.mode == "roster":
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.leave_roster()
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN and not self.pad.block:
                self.confirm_trooper(0)
            return
        if self.mode=="academy" and self.lesson<len(G.LESSONS) and G.LESSONS[self.lesson]=="archive":
            if ((ev.type==pygame.KEYDOWN and ev.key==pygame.K_TAB) or
                (ev.type==pygame.JOYBUTTONDOWN and ev.button==4)):
                self.archive_topic=(self.archive_topic+1)%len(drills.lab.CATEGORIES)
                self.sfx("menu")
                return
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F9:
            if self.mode == "title":
                self.station_test = True
                self.sfx("select")
                self.start_game()
            elif self.mode == "play" and self.g.station:        # a new layout straight away
                self.g.next_planet()
            return
        if self.mode == "capture":
            return self.handle_capture(ev)
        if self.mode == "test":
            self.log_raw(ev)
        if self.mode=="practice":
            # Fire buttons double as menu navigation, so only interpret them
            # as menu actions once the terminal has closed.
            if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE:
                self.leave_practice()
            elif self.practice.terminal.done:
                a = self.nav.convert(ev)
                if a=="ok":
                    self.start_practice()
                elif a=="back":
                    self.leave_practice()
            return
        if self.mode == "play":
            g = self.g
            used = self.pad.bound_buttons()
            pause = (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_p)) or \
                    (ev.type == pygame.JOYBUTTONDOWN and ev.button in (6, 7) and ev.button not in used)
            if pause and g.phase in ("play", "intro"):
                self.mode = "pause"
                self.pause_i = 0
                self.sfx("select")
                return
            if g.phase == "complete" and g.ex_clock > G.DEPARTURE_END + .3:
                a = self.nav.convert(ev)
                if a == "ok" or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_u):
                    self.sfx("select")
                    g.begin_upgrades()
                    self.up_cur = [1, 1]
                    self.pad.block = True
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

    def nav_debug(self, a):
        done = self.debug.nav(a)
        self.sfx("menu")
        if done == "start":
            self.debug_run, self.station_test = True, False
            self.start_game()
        elif done == "pick":
            self.mode = "debugpick"
        elif done == "back":
            self.mode = "title"

    def nav_debugpick(self, a):
        self.sfx("menu")
        if self.debug.nav_pick(a) == "back":
            self.mode = "debug"

    def nav_title(self, a):
        self.station_test = self.debug_run = False
        if self.debug is None:
            self.debug = debugmenu.Menu()
        if self.debug.code(a):
            self.mode = "debug"
            self.sfx("success")
            return
        s = self.store.settings
        n = len(self.TITLE_ITEMS)
        if a in ("up", "down"):
            self.menu_i = self.menu_move(a, self.menu_i, n)
        elif a in ("left", "right", "ok"):
            d = -1 if a == "left" else 1
            item = self.TITLE_ITEMS[self.menu_i]
            if item=="ACADEMY":
                if a=="ok":
                    self.mode = "academy"
                    self.sfx("select")
                return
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
            elif item == "FRIENDLY FIRE":
                s["ff"] = 1 - s["ff"]
            elif item == "VOLUME":
                s["volume"] = (s["volume"] + 1) % 11 if a == "ok" else max(0, min(10, s["volume"] + d))
                self.audio.volume = s["volume"] / 10.0
            self.sfx("menu")
            self.store.save()
        elif a == "back":
            self.menu_i = n - 1

    def open_guide(self):
        self.book_return = self.mode
        self.mode = "guide"

    def nav_guide(self,a):
        if a == "back":
            self.mode = self.book_return
            self.sfx("select")
        elif a in ("left","right"):
            self.book_section = (self.book_section + (1 if a=="right" else -1)) % len(fieldbook.GROUPS)
            self.book_index = 0
            self.sfx("menu")
        elif a in ("up","down"):
            self.book_index = self.menu_move(a,self.book_index,len(fieldbook.GROUPS[self.book_section]))

    def nav_xenobiology(self,a):
        if a=="back":
            self.mode="academy"
            self.sfx("back")
        elif a in ("left","right","up","down"):
            total=len(biosphere.guide(self.store)[0])
            if a in ("left","right"):
                page,row=divmod(self.bio_index,7)
                page=(page+(1 if a=="right" else -1))%((total+6)//7)
                self.bio_index=min(total-1,page*7+row)
            else:
                self.bio_index=(self.bio_index+(1 if a=="down" else -1))%total
            self.sfx("menu")

    def nav_academy(self,a):
        if a in ("up","down"):
            # The guide and the remote operations shortcut sit above the lesson list.
            entries=[len(G.LESSONS),len(G.LESSONS)+2,len(G.LESSONS)+1,*range(len(G.LESSONS))]
            self.lesson=entries[self.menu_move(a,entries.index(self.lesson),len(entries))]
        elif self.lesson==len(G.LESSONS)+2:
            if a=="ok":
                self.bio_index=getattr(self,"bio_index",0)
                self.mode="xenobiology"
                self.sfx("select")
            elif a=="back":self.mode="title"
        elif self.lesson==len(G.LESSONS)+1:
            if a=="ok":
                self.lesson=len(G.STANDARD)
                self.sfx("select")
            elif a=="back":self.mode="title"
        elif self.lesson == len(G.LESSONS):
            if a == "ok":
                self.sfx("select")
                self.open_guide()
            elif a == "back":
                self.mode = "title"
        elif a in ("left","right"):
            self.training_i = (self.training_i+(1 if a=="right" else -1))%3
            self.sfx("menu")
        elif a=="ok":
            self.start_practice()
        elif a=="back":
            self.mode = "title"

    def start_practice(self):
        kind = G.LESSONS[self.lesson]
        level = (1,3,6)[self.training_i]
        if kind=="slide" and level in self.saved_slides:
            self.practice = self.saved_slides.pop(level)
            self.practice.terminal.interact(self.practice.player,False,True,0)
        else:
            self.practice = G.Academy(kind,level,self.sfx,drills.lab.CATEGORIES[getattr(self,"archive_topic",0)])
        self.pad.block = True
        self.mode = "practice"

    def leave_practice(self):
        if self.practice.terminal.kind=="slide" and not self.practice.terminal.done:
            self.practice.terminal.cancel()
            self.saved_slides[self.practice.level] = self.practice
        self.practice = None
        self.mode = "academy"
        self.pad.block = True

    station_test = False       # F9 on the title screen
    debug = None               # the hidden test menu, once opened
    debug_run = False

    def start_game(self):
        self.mode = "roster"
        self.g = None
        self.pad.block = True
        self.humans = self.store.settings["players"]
        self.suits = [0, 1]
        self.ready = [False, False]
        if self.humans == 1 and self.store.settings["cpu"]:
            self.suits[1] = random.randrange(len(troopers.NAMES))
            self.ready[1] = True

    def leave_roster(self):
        self.mode = "title"
        self.pad.block = True
        self.sfx("menu")

    def update_roster(self):
        self.pad.poll()
        for i in range(self.humans):
            pr = self.pad.pressed[i]
            if pr["fr"]:
                if self.ready[i]:
                    self.ready[i] = False
                    self.sfx("menu")
                    continue
                self.leave_roster()
                return
            if self.ready[i]:
                continue
            row, col = divmod(self.suits[i], 3)
            col += int(pr["right"]) - int(pr["left"])
            row += int(pr["down"]) - int(pr["up"])
            choice = (row % 2) * 3 + col % 3
            if choice != self.suits[i]:
                self.suits[i] = choice
                self.sfx("menu")
            if pr["act"] or pr["fd"]:
                self.confirm_trooper(i)
                if self.mode != "roster":
                    return

    def confirm_trooper(self, i):
        self.ready[i] = True
        self.sfx("select")
        if not all(self.ready[:self.humans]):
            return
        s = self.store.settings
        cpu = s["players"] == 1 and bool(s["cpu"])
        # Finished objectives stay built for this run only; names and field notes are kept.
        for world in self.store.worlds.values():
            world["sites"] = []
        # A station test run keeps nothing: no planet history, discoveries or high score.
        keep = dict(puzzle_bag=getattr(self,"puzzle_bag",None),history=self.store.worlds,save_world=self.store.save,
                    core_progress=self.store.core_progress,discoveries=self.store.discoveries)
        plan = self.debug.plan() if self.debug_run else None
        if self.station_test or plan:
            keep = dict(history={},save_world=lambda:None,discoveries={})
        self.g = G.Game(2 if cpu else s["players"], s["diff"], bool(s["ff"]), self.sfx, cpu=cpu, **keep)
        for p in self.g.players:
            p.suit = self.suits[p.i]
        if plan:                                       # build the planet again, to order
            self.g.plan = plan
            self.g.station_mode = plan["planet"] == G.station.NAME
            self.g.level = plan["level"] - 1
            self.g.used_names = []
            self.g.next_planet()
            for p in self.g.players:
                p.suit = self.suits[p.i]
        elif self.station_test:
            self.g.station_mode = True
            G.station.install(self.g)
        self.mode = "play"
        self.over_t = 0.0
        self.pad.block = True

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
            elif item == "ITEM GUIDE":
                self.open_guide()
            elif item == "QUIT MISSION":
                self.store.save()
                self.mode = "title"
                self.g = None
            else:
                self.quit()

    def resume(self):
        for p in self.g.players:
            p.charge = None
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
                self.store.add_score(nm, self.g.score, self.g.level)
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
        elif a in ("left", "right") and self.ctrl_i in (2, 3):
            self.change_scheme(self.ctrl_i - 2, -1 if a == "left" else 1)
        elif a == "ok":
            self.sfx("select")
            if self.ctrl_i in (2, 3):
                self.change_scheme(self.ctrl_i - 2, 1)
            elif self.ctrl_i < 2:
                self.remap_p = self.ctrl_i
                self.remap_i = 0
                self.mode = "remap"
            elif self.ctrl_i == 4:
                self.raw = []
                self.mode = "test"
            else:
                self.mode = "title"

    def change_scheme(self, p, step):
        chosen = [self.pad.scheme(0), self.pad.scheme(1)]
        chosen[p] = (chosen[p] + step) % len(SCHEMES)
        self.store.settings["facing"] = chosen
        self.store.save()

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
                self.cap_t = 0.0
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
            self.remap_i = min(len(ACTIONS), self.remap_i + 1) if self.remap_i < len(ACTIONS) - 1 else self.remap_i
            self.mode = "remap"
            self.pad.block = True

    # ---- per frame ---------------------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        if self.mode == "roster":
            self.update_roster()
        elif self.mode=="practice":
            self.pad.poll()
            self.practice.update(min(.05,dt),self.pad.inputs(1)[0])
            o = self.practice.terminal
            if not o.done and not o.hacker:
                self.leave_practice()
        elif self.mode == "play" and self.g:
            g = self.g
            self.pad.poll()
            if g.phase == "upgrade":
                self.update_upgrade(g)
                g.update(dt, [])
                return
            g.update(dt, self.pad.inputs(g.n))
            if g.phase == "gameover" and g.go_t > 2.2:
                self.store.save()
                self.over_t = 0.0
                self.rank = -1
                if not (g.station_mode or g.plan) and self.store.qualifies(g.score):
                    self.mode = "name"
                    self.name = [0, 0, 0]
                    self.name_i = 0
                else:
                    self.mode = "over"
                    self.over_i = 0
        elif self.mode in ("over","name"):
            self.over_t += dt
        elif self.mode == "title":
            for s in self.stars:
                s[0] -= s[2] * dt
                if s[0] < 0:
                    s[0] = CW
                    s[1] = random.random() * CH

    def update_upgrade(self, g):
        for i in range(g.n):
            if g.up_done[i]:
                continue
            pr = self.pad.pressed[i]
            if pr["left"]:
                self.up_cur[i] = max(0, self.up_cur[i] - 1)
                self.sfx("menu")
            if pr["right"]:
                self.up_cur[i] = min(2, self.up_cur[i] + 1)
                self.sfx("menu")
            if pr["act"] or pr["fd"]:
                g.choose(i, self.up_cur[i])
                if g.phase != "upgrade":
                    self.pad.block = True
                    self.up_cur = [1, 1]
                    return

    # ---- drawing -------------------------------------------------------------------------------------
    def draw(self):
        c = self.canvas
        m = self.mode
        if m == "roster":
            troopers.draw_roster(c, self.r, self.suits, self.ready, self.humans, self.t)
        elif m=="xenobiology":
            bio_art.journal(self,c)
        elif m == "guide":
            fieldbook.draw_guide(self,c)
        elif m in ("academy","practice"):
            self.draw_academy(c)
        elif m == "debug":
            self.debug.draw(c, self.r.fonts)
        elif m == "debugpick":
            self.debug.draw_pick(c, self.r.fonts)
        elif m in ("play", "pause") and self.g:
            if self.g.phase == "complete" and self.g.ex_state == "liftoff" and self.g.ex_clock >= G.DEPARTURE_END:
                self.r.draw_summary(c, self.g, self.t)
            elif self.g.phase == "upgrade":
                self.r.draw_upgrade(c, self.g, self.up_cur, self.t)
            else:
                self.r.draw(c, self.g, self.t)
            if m == "pause":
                self.draw_pause(c)
        elif m in ("over", "name") and self.g:
            initials = "".join(NAME_CHARS[i] for i in self.name) if m == "name" else None
            self.r.debrief.game_over(self.r,c,self.g,self.over_t,self.OVER_ITEMS,
                                     self.over_i,initials,self.name_i)
        elif m in ("title", "controls", "remap", "capture", "test"):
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
        title.draw(self, c, DIFF_LABELS[self.store.settings["diff"]])

    def draw_academy(self,c):
        f = self.r.fonts
        c.fill((6,9,23))
        guide = self.lesson == len(G.LESSONS)
        journal=self.lesson==len(G.LESSONS)+2
        shortcut=self.lesson==len(G.LESSONS)+1
        remote=len(G.STANDARD)<=self.lesson<len(G.LESSONS)
        kind = G.LESSONS[len(G.STANDARD) if shortcut else 0 if guide or journal else self.lesson]
        col = render.KIND_COL[kind]
        title = render.MINI_TITLE[kind]
        goal,tip = G.lesson_info(kind)
        level = ("CADET","FIELD","VETERAN")[self.training_i]
        if self.mode=="academy":
            self.panel(c,"ACADEMY",(24,18,427,500))
            if guide:
                fieldbook.highlight(c,42,58,391,28)
            f.text(c,"ITEM GUIDE",12,render.DARK if guide else render.YELLOW,(96,66),shadow=False)
            if journal:fieldbook.highlight(c,42,85,391,25)
            f.text(c,"XENOBIOLOGY FIELD GUIDE",12,render.DARK if journal else render.GREEN,(96,91),shadow=False)
            if shortcut:fieldbook.highlight(c,42,110,391,25)
            f.text(c,"REMOTE OPERATIONS  >",12,render.DARK if shortcut else render.CYAN,(96,116),shadow=False)
            base=len(G.STANDARD) if remote or shortcut else 0
            keys=G.LESSONS[base:] if base else G.STANDARD
            first=0 if shortcut or guide or journal else max(0,min(self.lesson-base-7,len(keys)-16))
            for i,key in enumerate(keys[first:first+16],first):
                y=148+(i-first)*20
                selected=i+base==self.lesson
                if selected:pygame.draw.rect(c,(35,53,80),(42,y-4,391,20))
                f.text(c,f"{i+1:02d}",8,render.KIND_COL[key],(56,y+4))
                f.text(c,render.MINI_TITLE[key],12,render.WHITE if selected else render.GREY,(96,y))
            section="REMOTE OPS" if base else "TRAINING"
            f.text(c,f"{section}   {first+1}-{first+16} OF {len(keys)}    UP / DOWN",8,render.GREY,(237,486),"mc")
            if journal:
                self.panel(c,"XENOBIOLOGY",(469,18,467,500),render.GREEN)
                found,_=biosphere.guide(self.store)
                count=sum(bool(rank) for rank in found.values())
                f.text(c,f"{count} / {len(found)} SPECIES SCANNED",12,render.WHITE,(702,165),"mc")
                f.text(c,"A / ENTER   OPEN FIELD GUIDE",10,render.YELLOW,(702,300),"mc")
                return
            if shortcut:
                self.panel(c,"REMOTE OPERATIONS",(469,18,467,500),render.CYAN)
                f.text(c,"16 VEHICLE AND ARCADE SIMS",12,render.WHITE,(702,165),"mc")
                f.text(c,"A / ENTER   BROWSE CARTRIDGES",10,render.YELLOW,(702,300),"mc")
                return

            if guide:
                self.panel(c,"ITEM GUIDE",(469,18,467,500))
                box = c.subsurface((469,18,467,500))
                self.r.draw_wreck(box,233,152,self.t,False)
                for j,label in enumerate(fieldbook.SECTIONS):
                    f.text(c,label,14,render.WHITE,(702,273+j*39),"mc")
                f.text(c,"A / ENTER   OPEN     B / ESC   BACK",10,render.YELLOW,(702,477),"mc")
                return
        else:
            box = c.subsurface((24,0,render.VW,render.CH))
            if self.practice.terminal.done:
                self.panel(c,"DRILL COMPLETE",(31,92,404,345),render.GREEN)
                if kind=="grid":
                    f.text(c,f"OUTPUT {self.practice.terminal.board.submitted}V",16,render.GREEN,(233,158),"mc")
                f.text(c,title,16,col,(233,205),"mc")
                f.text(c,"A / ENTER   NEW ROUND",12,render.WHITE,(233,304),"mc")
                f.text(c,"B / ESC     LESSONS",12,render.GREY,(233,341),"mc")
            else:
                self.r.draw_mini(box,self.practice.terminal,self.t)
        self.panel(c,title,(469,18,467,500),col)
        f.text(c,("< "+level+" >") if self.mode=="academy" else level,16,col,(702,85),"mc")
        for y,lab,txt in [(126,"MISSION",goal),(211,"FIELD TIP",tip)]:
            f.text(c,lab,8,col,(498,y))
            for i,line in enumerate(self.r.wrap(txt.upper(),33)):
                f.text(c,line,12,render.WHITE,(498,y+18+i*17))
        f.text(c,"P1 CONTROLS",8,col,(498,302))
        controls=("WASD / STICK       MOVE","ANY FIRE BUTTON    CONNECT","HOLD ACTION OR ESC TO LEAVE") if remote else ("WASD / STICK       MOVE","I J K L            FIRE U L D R",
                                 "K = FIRE DOWN      L = FIRE RIGHT","HOLD ACTION OR ESC TO LEAVE")
        for i,text in enumerate(controls):
            f.text(c,text,8,render.WHITE,(498,324+i*18))
        if kind=="archive" and self.mode=="academy":
            f.text(c,"TAB / LB   "+drills.lab.CATEGORIES[self.archive_topic].upper(),10,col,(702,404),"mc")
        f.text(c,"SIMULATION   /   NO SCORES" if remote else "NO ENEMIES   /   NO SCORES",8,render.GREEN,(702,424),"mc")
        if self.mode=="academy":
            f.text(c,"LEFT / RIGHT   CHANGE DIFFICULTY",8,render.GREY,(702,455),"mc")
            f.text(c,"A / ENTER   START     B / ESC   BACK",8,render.YELLOW,(702,485),"mc")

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
                if i in (2, 3):
                    item += ": " + SCHEMES[self.pad.scheme(i - 2)]
                f.text(c, ("> " if sel else "  ") + item, 16, render.YELLOW if sel else (170, 180, 220), (290, 176 + i * 30))
            shown = self.pad.scheme(self.ctrl_i - 2 if self.ctrl_i in (2, 3) else 0)
            f.text(c, SCHEME_HELP[shown], 8, render.CYAN, (CW // 2, 368), "tc")
            f.text(c, "KEYBOARD: P1 WASD + IJKL + U   P2 ARROWS + NUMPAD", 8, render.GREY, (CW // 2, 395), "tc")
        elif m == "test":
            self.panel(c, "BUTTON TEST", (200, 80, 560, 380))
            f.text(c, "PRESS ANY BUTTON ON A CONTROLLER", 8, render.WHITE, (CW // 2, 130), "tc")
            f.text(c, "PADS FOUND: %d" % len(self.pad.joys), 8, render.CYAN, (CW // 2, 154), "tc")
            for i, s in enumerate(reversed(self.raw)):
                f.text(c, s, 8, render.YELLOW if i == 0 else render.GREY, (240, 190 + i * 22))
            f.text(c, "ESC / BACK TO EXIT", 8, render.GREY, (CW // 2, 435), "tc")
        else:
            p = self.remap_p
            self.panel(c, "PLAYER %d BUTTONS" % (p + 1), (170, 40, 620, 470))
            for i, a in enumerate(ACTIONS):
                sel = i == self.remap_i
                col = render.YELLOW if sel else (170, 180, 220)
                y = 86 + i * 31
                f.text(c, ("> " if sel else "  ") + ACTION_LABEL[a], 8, col, (200, y))
                b = self.pad.binds(p, a)
                lbl = bind_label(b[0]) + (" +" if len(b) > 1 else "")
                if m == "capture" and sel:
                    lbl = "PRESS A BUTTON..." if int(self.t * 3) % 2 else ""
                f.text(c, lbl, 8, col, (760, y), "tr")
            y = 86 + len(ACTIONS) * 31 + 4
            for j, item in enumerate(["RESET TO DEFAULTS", "BACK"]):
                sel = self.remap_i == len(ACTIONS) + j
                f.text(c, ("> " if sel else "  ") + item, 8, render.YELLOW if sel else (170, 180, 220), (200, y + j * 28))
            f.text(c, "RIGHT STICK AIM + FIRE   /   ABXY FIRE - TWO FOR DIAGONALS", 8, render.GREY, (CW // 2, 450), "tc")
            f.text(c, "PUSH THE STICK TO SET A MOVE DIRECTION. ESC CANCELS.", 8, render.GREY, (CW // 2, 470), "tc")

    def draw_pause(self, c):
        fieldbook.draw_pause(self,c)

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
            with open(os.path.join(HERE, "bugoff_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.store.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
