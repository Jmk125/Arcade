"""BUG OUT! - 2-player co-op roguelike run-and-gun. Launched by the arcade menu (or: python main.py [--windowed])."""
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

import art
import cabinet
import hangar
import hazards
import bosses
import engine
import render
from audio import Audio
from defs import *

SAVE = os.path.join(HERE, "bugout_save.json")
FONT = os.path.join(HERE, "assets", "font.ttf")
DEFAULTS = {"players": 2, "diff": 1, "volume": 7, "fullscreen": True, "weapon": "R", "pads": {}}
ACTIONS = ["left", "right", "up", "down", "jump", "fire", "lock"]
ACTION_LABEL = {"left": "MOVE LEFT", "right": "MOVE RIGHT", "up": "AIM UP / CLIMB", "down": "DOWN / PRONE", "jump": "JUMP",
                "fire": "FIRE", "lock": "AIM LOCK (HOLD)"}
K = pygame
KEYS = [
    {"left": [K.K_a], "right": [K.K_d], "up": [K.K_w], "down": [K.K_s], "jump": [K.K_k], "fire": [K.K_j], "lock": [K.K_l]},
    {"left": [K.K_LEFT], "right": [K.K_RIGHT], "up": [K.K_UP], "down": [K.K_DOWN], "jump": [K.K_KP2, K.K_PERIOD], "fire": [K.K_KP1, K.K_COMMA],
     "lock": [K.K_KP3, K.K_SLASH]},
]
CW, CH = render.CW, render.CH


def default_joy(dev, action):
    """Stick or d-pad moves/aims; A jumps; X or B fires; a bumper locks your aim."""
    if action == "left":
        return [["a", dev, 0, -1], ["h", dev, 0, -1, 0]]
    if action == "right":
        return [["a", dev, 0, 1], ["h", dev, 0, 1, 0]]
    if action == "up":
        return [["a", dev, 1, -1], ["h", dev, 0, 0, 1]]
    if action == "down":
        return [["a", dev, 1, 1], ["h", dev, 0, 0, -1]]
    btn = {"jump": [0], "fire": [2, 1], "lock": [4, 5]}[action]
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
        self.boss_history = {}
        self.recent = []
        self.best_stage = 1
        try:
            with open(SAVE, "r", encoding="utf-8") as f:
                d = json.load(f)
            for k, v in d.get("settings", {}).items():
                if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
                    self.settings[k] = v
            self.best_stage = int(d.get("best_stage", 1))
            history = d.get("boss_history",{})
            if isinstance(history,dict):
                for biome,seen in history.items():
                    if biome in BIOMES and isinstance(seen,list):
                        self.boss_history[biome] = [k for k in seen if k in BIOMES[biome]["bosses"]]
            recent = d.get("recent",[])
            if isinstance(recent,list):
                self.recent = [k for k in recent if isinstance(k,str) and k in bosses.NAMES]
            for s in d.get("scores", []):
                if isinstance(s, list) and len(s) == 3:
                    self.scores.append([str(s[0])[:3], int(s[1]), int(s[2])])
        except Exception:
            pass
        if not self.scores:
            self.scores = [["BUG", 60000, 6], ["DAD", 40000, 4], ["SON", 25000, 3], ["ACE", 12000, 2], ["JOE", 6000, 1]]
        if not self.unlocked(self.settings["weapon"]):
            self.settings["weapon"] = "R"

    def unlocked(self, w):
        return self.best_stage >= UNLOCKS.get(w, 99)

    def save(self):
        try:
            tmp = SAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"boss_history": self.boss_history, "recent": self.recent, "settings": self.settings, "scores": self.scores, "best_stage": self.best_stage}, f)
            os.replace(tmp, SAVE)
        except Exception:
            pass

    def qualifies(self, score):
        return score > 0 and (len(self.scores) < 8 or score > self.scores[-1][1])

    def add_score(self, name, score, stage):
        self.scores.append([name, score, stage])
        self.scores.sort(key=lambda s: -s[1])
        self.scores = self.scores[:8]
        self.save()


class Pad:
    def __init__(self, store):
        self.store = store
        self.joys = []
        self.held = [{a: False for a in ACTIONS} for _ in range(2)]
        self.pressed = [{a: False for a in ACTIONS} for _ in range(2)]
        self.block = 0.0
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
        return custom if custom else default_joy(p, action)

    def set_bind(self, p, action, b):
        self.store.settings["pads"].setdefault(str(p), {})[action] = [b]
        self.store.save()

    def reset(self, p):
        self.store.settings["pads"].pop(str(p), None)
        self.store.save()

    def active(self, b):
        try:
            if b[1] >= len(self.joys):
                return False
            j = self.joys[b[1]]
            if b[0] == "b":
                return b[2] < j.get_numbuttons() and bool(j.get_button(b[2]))
            if b[0] == "a":
                return b[2] < j.get_numaxes() and j.get_axis(b[2]) * b[3] > .5
            if b[0] == "h":
                if b[2] >= j.get_numhats():
                    return False
                x, y = j.get_hat(b[2])
                return (b[3] != 0 and x == b[3]) or (b[4] != 0 and y == b[4])
        except Exception:
            pass
        return False

    def poll(self, dt=0.0):
        k = pygame.key.get_pressed()
        self.block = max(0, self.block - dt)
        for p in range(2):
            h = {}
            for a in ACTIONS:
                v = any(k[key] for key in KEYS[p][a]) or any(self.active(b) for b in self.binds(p, a))
                h[a] = bool(v) and self.block <= 0
            self.pressed[p] = {a: h[a] and not self.held[p][a] for a in ACTIONS}
            self.held[p] = h

    def inputs(self):
        res = []
        for p in range(2):
            h, pr = self.held[p], self.pressed[p]
            res.append(dict(mx=int(h["right"]) - int(h["left"]), my=int(h["down"]) - int(h["up"]), fire=h["fire"], firep=pr["fire"],
                            jump=h["jump"], jumpp=pr["jump"], lock=h["lock"]))
        return res

    def bound_buttons(self):
        out = set()
        for p in range(2):
            for a in ACTIONS:
                for b in self.binds(p, a):
                    if b[0] == "b":
                        out.add(b[2])
        return out


class Nav:
    KEYS = {pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
            pygame.K_w: "up", pygame.K_s: "down", pygame.K_a: "left", pygame.K_d: "right",
            pygame.K_RETURN: "ok", pygame.K_SPACE: "ok", pygame.K_KP_ENTER: "ok", pygame.K_ESCAPE: "back", pygame.K_BACKSPACE: "back"}

    def __init__(self):
        self.axis = {}

    def convert(self, ev):
        if ev.type == pygame.KEYDOWN:
            return self.KEYS.get(ev.key)
        if ev.type == pygame.JOYBUTTONDOWN:
            if ev.button in (0, 7, 2):
                return "ok"
            if ev.button in (1, 6):
                return "back"
            return None
        if ev.type == pygame.JOYHATMOTION:
            x, y = ev.value
            return "left" if x < 0 else "right" if x > 0 else "up" if y > 0 else "down" if y < 0 else None
        if ev.type == pygame.JOYAXISMOTION and ev.axis in (0, 1):
            key = (getattr(ev, "instance_id", getattr(ev, "joy", 0)), ev.axis)
            was = self.axis.get(key, 0)
            now = 1 if ev.value > .6 else -1 if ev.value < -.6 else 0
            self.axis[key] = now
            if now and now != was:
                if ev.axis == 0:
                    return "right" if now > 0 else "left"
                return "down" if now > 0 else "up"
        return None


NAME_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!? "
PLAYER_LABEL = ["ONE PLAYER", "TWO PLAYERS"]


class App:
    TITLE_ITEMS = ["PLAY", "PLAYERS", "START GUN", "DIFFICULTY", "CONTROLS", "VOLUME", "HIGH SCORES", "EXIT"]
    PAUSE_ITEMS = ["RESUME", "QUIT RUN", "EXIT TO ARCADE"]
    OVER_ITEMS = ["PLAY AGAIN", "MAIN MENU"]
    WIN_ITEMS = ["GO DEEPER", "CASH OUT"]
    CTRL_ITEMS = ["PLAYER 1 BUTTONS", "PLAYER 2 BUTTONS", "BUTTON TEST", "BACK"]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Bug Out!")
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
        self.nav = Nav()
        self.clock = pygame.time.Clock()
        self.mode = "title"
        self.suits = [0,1]
        self.i = 0
        self.t = 0.0
        self.g = None
        self.run = None
        self.pause_i = self.over_i = self.ctrl_i = self.remap_i = self.win_i = 0
        self.remap_p = 0
        self.raw = []
        self.name = [0, 0, 0]
        self.name_i = 0
        self.perk_state = []
        self.route = []
        self.route_i = 0
        self.last_biome = "jungle"
        self.score_after_name = "over"
        self.toast = None
        self.audio.play_music("title")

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

    def goto(self, mode):
        self.mode = mode
        self.pad.block = .3
        self.t = 0.0

    # ---- run flow -------------------------------------------------------------------------------------------
    def begin_hangar(self):
        self.ready = [False,False]
        self.goto("hangar")
        self.wait_release = [True,True]

    def update_hangar(self):
        n = self.store.settings["players"]
        for i in range(n):
            h,pr = self.pad.held[i],self.pad.pressed[i]
            if self.wait_release[i]:
                if self.pad.block<=0 and not (h["fire"] or h["jump"] or h["lock"]):
                    self.wait_release[i]=False
                continue
            if pr["lock"]:
                if not self.ready[i]:
                    self.goto("title")
                    return
                self.ready[i]=False
                self.sfx("menu")
            elif not self.ready[i]:
                step = int(pr["right"])-int(pr["left"])
                if pr["up"] or pr["down"]:
                    step = 3
                if step:
                    self.suits[i]=(self.suits[i]+step)%len(hangar.NAMES)
                    self.sfx("menu")
                if pr["fire"] or pr["jump"]:
                    self.ready[i]=True
                    self.sfx("select")
        if all(self.ready[:n]):
            self.start_run()

    def draw_hangar(self,c):
        hangar.draw_roster(c,self.r,self.suits,self.ready,self.store.settings["players"],self.t)

    def start_run(self):
        s = self.store.settings
        self.run = engine.Run(s["players"], s["diff"], s["weapon"])
        for p in self.run.players:
            p.suit=self.suits[p.i]
        biome = "jungle"
        self.run.boss_history = self.store.boss_history
        self.run.recent = self.store.recent
        boss = self.run.boss_for(biome)
        self.last_biome = biome
        self.start_stage(biome, boss, "run")

    def start_stage(self, biome, boss, mode="run"):
        self.last_biome = biome
        self.g = engine.Game(self.run, biome, boss, self.audio, mode)
        self.r.reset_level()
        self.audio.play_music(biome)
        self.goto("run")

    def stage_cleared(self):
        run = self.run
        run.deepest = max(run.deepest, run.stage)
        if run.stage > self.store.best_stage:
            unlocked = [w for w in UNLOCKS if self.store.best_stage < UNLOCKS[w] <= run.stage]
            self.store.best_stage = run.stage
            self.store.save()
            if unlocked:
                self.toast = ("NEW GUN UNLOCKED: " + ", ".join(WEAPONS[w]["name"] for w in unlocked), 4.0)
        for p in run.players[:2]:
            if p.out and run.n >= (p.i + 1):
                p.out = False
        if run.stage % 12 == 0:
            self.audio.stop_music()
            self.sfx("win")
            self.win_i = 0
            self.goto("win")
            return
        self.begin_perks()

    def begin_perks(self):
        run = self.run
        self.perk_state = []
        for i in range(2):
            if i < run.n:
                p = run.players[i]
                self.perk_state.append(dict(choices=run.perk_choices(p), cur=1, done=False, pick=None))
            else:
                self.perk_state.append(dict(choices=[], cur=0, done=True, pick=None))
        self.goto("perk")

    def apply_perk(self, p, key):
        p.perks[key] = p.perks.get(key, 0) + 1
        if key == "plate":
            p.maxarmor += 1
            p.armor = p.maxarmor
        elif key == "life":
            self.run.lives += 1

    def begin_route(self):
        self.route = self.run.route_options(self.last_biome)
        self.route_i = 0
        self.goto("route")

    def next_stage(self):
        biome, boss, mode = self.route[self.route_i]
        self.run.stage += 1
        self.start_stage(biome, boss, mode)

    def finish_run(self, win=False):
        run = self.run
        self.audio.stop_music()
        self.store.best_stage = max(self.store.best_stage, run.deepest)
        self.store.save()
        if self.store.qualifies(run.score):
            self.name, self.name_i = [0, 0, 0], 0
            self.goto("name")
        else:
            self.goto("over")
            self.over_i = 0

    # ---- events ---------------------------------------------------------------------------------------------
    def handle(self, ev):
        if ev.type == pygame.QUIT:
            self.quit()
        if ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self.pad.scan()
        m = self.mode
        if m == "run":
            if (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE) or (ev.type == pygame.JOYBUTTONDOWN and ev.button in (6, 7) and ev.button not in self.pad.bound_buttons()):
                self.pause_i = 0
                self.goto("pause")
            return
        if m=="hangar":
            if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE:
                self.goto("title")
            return
        if m in ("perk",):
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                pass
            return
        if m == "capture":
            self.capture_event(ev)
            return
        if m == "test":
            if ev.type == pygame.JOYBUTTONDOWN:
                self.raw.append("PAD%d BTN %d" % (self.pad_index(ev) + 1, ev.button))
            elif ev.type == pygame.JOYHATMOTION and ev.value != (0, 0):
                self.raw.append("PAD%d HAT %s" % (self.pad_index(ev) + 1, ev.value))
            elif ev.type == pygame.JOYAXISMOTION and abs(ev.value) > .6:
                self.raw.append("PAD%d AXIS %d %+.1f" % (self.pad_index(ev) + 1, ev.axis, ev.value))
            self.raw = self.raw[-8:]
            if self.nav.convert(ev) == "back" and not (ev.type == pygame.JOYAXISMOTION):
                self.goto("controls")
            return
        a = self.nav.convert(ev)
        if a:
            self.menu_action(a)

    def pad_index(self, ev):
        iid = getattr(ev, "instance_id", None)
        for i, j in enumerate(self.pad.joys):
            try:
                if iid is not None and j.get_instance_id() == iid:
                    return i
            except Exception:
                pass
        return getattr(ev, "joy", 0)

    def capture_event(self, ev):
        b = None
        p, act = self.remap_p, ACTIONS[self.remap_i]
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.goto("remap")
            return
        if ev.type == pygame.JOYBUTTONDOWN:
            b = ["b", self.pad_index(ev), ev.button]
        elif ev.type == pygame.JOYHATMOTION and ev.value != (0, 0):
            x, y = ev.value
            b = ["h", self.pad_index(ev), ev.hat, x, y]
        elif ev.type == pygame.JOYAXISMOTION and abs(ev.value) > .7:
            b = ["a", self.pad_index(ev), ev.axis, 1 if ev.value > 0 else -1]
        if b:
            self.pad.set_bind(p, act, b)
            self.sfx("select")
            self.goto("remap")
            self.pad.block = .4

    def menu_action(self, a):
        m = self.mode
        S = self.store.settings
        if m == "title":
            n = len(self.TITLE_ITEMS)
            if a == "up":
                self.i = (self.i - 1) % n
                self.sfx("menu")
            elif a == "down":
                self.i = (self.i + 1) % n
                self.sfx("menu")
            else:
                item = self.TITLE_ITEMS[self.i]
                d = 1 if a in ("right", "ok") else -1 if a == "left" else 0
                if a == "back":
                    return
                if item == "PLAY" and a == "ok":
                    self.sfx("select")
                    self.begin_hangar()
                elif item == "PLAYERS" and d:
                    S["players"] = 3 - S["players"]
                    self.sfx("menu")
                elif item == "START GUN" and d:
                    order = [w for w in "RSMBLFH"]
                    cur = order.index(S["weapon"])
                    for _ in range(len(order)):
                        cur = (cur + (d if d else 1)) % len(order)
                        if self.store.unlocked(order[cur]):
                            break
                    S["weapon"] = order[cur]
                    self.sfx("menu")
                elif item == "DIFFICULTY" and d:
                    S["diff"] = (S["diff"] + d) % 3
                    self.sfx("menu")
                elif item == "CONTROLS" and a == "ok":
                    self.ctrl_i = 0
                    self.goto("controls")
                elif item == "VOLUME" and d:
                    S["volume"] = max(0, min(10, S["volume"] + (1 if a == "right" else -1 if a == "left" else 1)))
                    self.audio.set_volume(S["volume"] / 10.0)
                    self.sfx("menu")
                elif item == "HIGH SCORES" and a == "ok":
                    self.goto("scores")
                elif item == "EXIT" and a == "ok":
                    self.quit()
                self.store.save() if a != "up" and a != "down" else None
        elif m == "pause":
            n = len(self.PAUSE_ITEMS)
            if a in ("up", "down"):
                self.pause_i = (self.pause_i + (1 if a == "down" else -1)) % n
                self.sfx("menu")
            elif a == "back":
                self.goto("run")
            elif a == "ok":
                it = self.PAUSE_ITEMS[self.pause_i]
                if it == "RESUME":
                    self.goto("run")
                elif it == "QUIT RUN":
                    self.finish_run()
                else:
                    self.quit()
        elif m == "scores":
            if a in ("ok", "back"):
                self.goto("title")
        elif m == "controls":
            n = len(self.CTRL_ITEMS)
            if a in ("up", "down"):
                self.ctrl_i = (self.ctrl_i + (1 if a == "down" else -1)) % n
                self.sfx("menu")
            elif a == "back":
                self.goto("title")
            elif a == "ok":
                it = self.CTRL_ITEMS[self.ctrl_i]
                if it == "BACK":
                    self.goto("title")
                elif it == "BUTTON TEST":
                    self.raw = []
                    self.goto("test")
                else:
                    self.remap_p = self.ctrl_i
                    self.remap_i = 0
                    self.goto("remap")
        elif m == "remap":
            n = len(ACTIONS) + 2
            if a in ("up", "down"):
                self.remap_i = (self.remap_i + (1 if a == "down" else -1)) % n
                self.sfx("menu")
            elif a == "back":
                self.goto("controls")
            elif a == "ok":
                if self.remap_i < len(ACTIONS):
                    self.goto("capture")
                    self.pad.block = .3
                elif self.remap_i == len(ACTIONS):
                    self.pad.reset(self.remap_p)
                    self.sfx("select")
                else:
                    self.goto("controls")
        elif m == "route":
            n = len(self.route)
            if a in ("left", "up"):
                self.route_i = (self.route_i - 1) % n
                self.sfx("menu")
            elif a in ("right", "down"):
                self.route_i = (self.route_i + 1) % n
                self.sfx("menu")
            elif a == "ok":
                self.sfx("select")
                self.next_stage()
        elif m == "win":
            if a in ("up", "down"):
                self.win_i = 1 - self.win_i
                self.sfx("menu")
            elif a == "ok":
                if self.win_i == 0:
                    self.run.stage += 0
                    self.begin_perks()
                else:
                    self.finish_run(True)
        elif m == "over":
            if a in ("up", "down"):
                self.over_i = 1 - self.over_i
                self.sfx("menu")
            elif a == "ok":
                if self.over_i == 0:
                    self.begin_hangar()
                else:
                    self.goto("title")
                    self.audio.play_music("title")
        elif m == "name":
            if a == "up":
                self.name[self.name_i] = (self.name[self.name_i] + 1) % len(NAME_CHARS)
                self.sfx("menu")
            elif a == "down":
                self.name[self.name_i] = (self.name[self.name_i] - 1) % len(NAME_CHARS)
                self.sfx("menu")
            elif a == "left":
                self.name_i = max(0, self.name_i - 1)
            elif a in ("right", "ok"):
                if self.name_i < 2:
                    self.name_i += 1
                    self.sfx("select")
                elif a == "ok":
                    nm = "".join(NAME_CHARS[c] for c in self.name).strip() or "???"
                    self.store.add_score(nm, self.run.score, self.run.deepest)
                    self.over_i = 0
                    self.goto("over")

    # ---- update ---------------------------------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        m = self.mode
        if self.toast:
            self.toast = (self.toast[0], self.toast[1] - dt) if self.toast[1] > dt else None
        if m == "run":
            self.pad.poll(dt)
            g = self.g
            entering = g.state=="warn"
            g.update(dt, self.pad.inputs())
            if entering and g.state=="boss":
                self.store.save()
            if g.state in ("warn", "boss"):
                self.audio.play_music("boss")
            if g.over:
                self.finish_run()
            elif g.done:
                self.stage_cleared()
        elif m=="hangar":
            self.pad.poll(dt)
            self.update_hangar()
        elif m == "perk":
            self.pad.poll(dt)
            self.update_perk()
        else:
            self.pad.poll(dt)

    def update_perk(self):
        for i, st in enumerate(self.perk_state):
            if st["done"]:
                continue
            pr = self.pad.pressed[i]
            n = len(st["choices"])
            if pr["up"] or pr["left"]:
                st["cur"] = (st["cur"] - 1) % n
                self.sfx("menu")
            if pr["down"] or pr["right"]:
                st["cur"] = (st["cur"] + 1) % n
                self.sfx("menu")
            if pr["fire"] or pr["jump"]:
                st["done"] = True
                st["pick"] = st["choices"][st["cur"]]
                self.apply_perk(self.run.players[i], st["pick"])
                self.sfx("perk")
        if all(st["done"] for st in self.perk_state) and self.t > .5:
            self.pad.block = .3
            self.begin_route()

    # ---- drawing --------------------------------------------------------------------------------------------
    def panel(self, c, title, rect):
        x, y, w, h = rect
        cabinet.panel(c,rect)
        c.fill((29,48,78),(x+4,y+4,w-8,36))
        self.r.fonts.text(c,title,16,cabinet.GOLD,(x+w//2,y+22),"mc")

    def menu_list(self,c,items,cur,top,gap=34):
        for i,item in enumerate(items):
            y=top+i*gap
            if i==cur:
                cabinet.stripe(c,314,y-7,332,cabinet.GOLD)
            self.r.fonts.text(c,item,16,cabinet.INK if i==cur else cabinet.WHITE,
                              (480,y),"tc",i!=cur)

    def draw(self):
        c = self.canvas
        m = self.mode
        f = self.r.fonts
        if m in ("run", "pause") and self.g:
            self.r.draw_world(c, self.g)
            self.r.draw_entities(c, self.g)
            self.r.draw_hud(c, self.g)
            if m == "pause":
                ov = pygame.Surface((CW, CH), pygame.SRCALPHA)
                ov.fill((0, 0, 0, 150))
                c.blit(ov, (0, 0))
                self.panel(c, "PAUSED", (300, 150, 360, 220))
                self.menu_list(c, self.PAUSE_ITEMS, self.pause_i, 210)
        else:
            self.draw_backdrop(c)
            getattr(self, "draw_" + m)(c)
        if self.toast:
            f.text(c, self.toast[0], 8, render.YELLOW, (CW // 2, CH - 28), "tc")
        self.screen.blit(c, (0, 0)) if self.screen.get_size() == (CW, CH) else self.screen.blit(pygame.transform.scale(c, self.screen.get_size()), (0, 0))
        pygame.display.flip()

    def draw_backdrop(self,c):
        if self.mode not in ("title","hangar"):
            cabinet.backdrop(self,c)

    def draw_title(self,c):
        cabinet.title(self,c)

    def draw_scores(self, c):
        f = self.r.fonts
        self.panel(c, "HIGH SCORES", (200, 40, 560, 440))
        f.text(c, "RANK  NAME   SCORE     STAGE", 8, render.GREY, (260, 100))
        for k, (n, s, st) in enumerate(self.store.scores):
            f.text(c, "%d     %s    %07d   %d" % (k + 1, n, s, st), 16, render.YELLOW if k == 0 else render.WHITE, (260, 130 + k * 38))
        f.text(c, "PRESS ANY BUTTON", 8, render.GREY, (CW // 2, 445), "tc")

    def draw_controls(self, c):
        f = self.r.fonts
        self.panel(c, "CONTROLS", (240, 70, 480, 300))
        self.menu_list(c, self.CTRL_ITEMS, self.ctrl_i, 130, gap=40)
        f.text(c, "PADS FOUND: %d" % len(self.pad.joys), 8, render.CYAN, (CW // 2, 340), "tc")
        f.text(c, "P1 KEYS: WASD  J FIRE  K JUMP  L LOCK", 8, render.GREY, (CW // 2, 400), "tc")
        f.text(c, "P2 KEYS: ARROWS  NUM1 FIRE  NUM2 JUMP  NUM3 LOCK", 8, render.GREY, (CW // 2, 420), "tc")

    def draw_test(self, c):
        f = self.r.fonts
        self.panel(c, "BUTTON TEST", (200, 80, 560, 380))
        f.text(c, "PRESS ANY BUTTON ON A CONTROLLER", 8, render.WHITE, (CW // 2, 130), "tc")
        f.text(c, "PADS FOUND: %d" % len(self.pad.joys), 8, render.CYAN, (CW // 2, 154), "tc")
        for i, s in enumerate(reversed(self.raw)):
            f.text(c, s, 8, render.YELLOW if i == 0 else render.GREY, (240, 190 + i * 22))
        f.text(c, "ESC / BACK TO EXIT", 8, render.GREY, (CW // 2, 435), "tc")

    def draw_remap(self, c):
        f = self.r.fonts
        p = self.remap_p
        self.panel(c, "PLAYER %d BUTTONS" % (p + 1), (170, 40, 620, 460))
        for i, a in enumerate(ACTIONS):
            sel = i == self.remap_i
            col = render.YELLOW if sel else (170, 180, 220)
            y = 100 + i * 36
            f.text(c, ("> " if sel else "  ") + ACTION_LABEL[a], 8, col, (200, y))
            b = self.pad.binds(p, a)
            lbl = bind_label(b[0]) + (" +" if len(b) > 1 else "")
            f.text(c, lbl, 8, col, (760, y), "tr")
        y = 100 + len(ACTIONS) * 36 + 6
        for j, item in enumerate(["RESET TO DEFAULTS", "BACK"]):
            sel = self.remap_i == len(ACTIONS) + j
            f.text(c, ("> " if sel else "  ") + item, 8, render.YELLOW if sel else (170, 180, 220), (200, y + j * 28))
        f.text(c, "PICK AN ACTION, PRESS OK, THEN PRESS THE NEW BUTTON OR PUSH A STICK", 8, render.GREY, (CW // 2, 470), "tc")

    def draw_capture(self, c):
        self.draw_remap(c)
        pygame.draw.rect(c, (0, 0, 0), (260, 230, 440, 80))
        pygame.draw.rect(c, render.YELLOW, (260, 230, 440, 80), 3)
        self.r.fonts.text(c, "PRESS A BUTTON..." if int(self.t * 3) % 2 else "", 16, render.YELLOW, (CW // 2, 258), "tc")
        self.r.fonts.text(c, "ESC CANCELS", 8, render.GREY, (CW // 2, 286), "tc")

    def draw_perk(self, c):
        f = self.r.fonts
        run = self.run
        f.text(c, "BOSS DOWN - CHOOSE YOUR UPGRADE", 16, render.YELLOW, (CW // 2, 24), "tc")
        n = run.n
        for i in range(2):
            if i >= n:
                continue
            st = self.perk_state[i]
            w = 440 if n == 2 else 520
            x = 30 + i * 460 if n == 2 else (CW - w) // 2
            col = render.PCOL[i]
            f.text(c, "PLAYER %d" % (i + 1), 16, col, (x + w // 2, 70), "tc")
            for k, key in enumerate(st["choices"]):
                name, desc, mx = engine_perk(key)
                y = 110 + k * 112
                sel = k == st["cur"] and not st["done"]
                picked = st["done"] and st["pick"] == key
                accent = cabinet.GOLD if sel else render.GREEN if picked else col
                cabinet.panel(c,(x,y,w,100),accent)
                if sel or picked:
                    c.fill(accent,(x+2,y+2,6,96))
                    pygame.draw.rect(c,accent,(x,y,w,100),2)
                cabinet.badge(c,key,x+42,y+49,accent)
                f.text(c,name,16,accent,(x+79,y+16))
                f.text(c,desc,8,cabinet.WHITE,(x+79,y+48))

                own = run.players[i].perks.get(key, 0)
                f.text(c, "OWNED %d/%d" % (own, mx) if own else "NEW", 8, render.GREY, (x + 79, y + 70))
            if st["done"]:
                f.text(c, "READY", 16, render.GREEN, (x + w // 2, 455), "tc")
            else:
                f.text(c, "UP/DOWN THEN FIRE", 8, render.GREY, (x + w // 2, 455), "tc")

    def draw_route(self, c):
        f = self.r.fonts
        run = self.run
        f.text(c, "STAGE %d COMPLETE" % run.stage, 24, render.YELLOW, (CW // 2, 30), "tc")
        f.text(c, "CHOOSE YOUR NEXT DESTINATION", 16, render.WHITE, (CW // 2, 74), "tc")
        n = len(self.route)
        w = 280
        gap = 20
        x0 = (CW - (n * w + (n - 1) * gap)) // 2
        for k, (biome, boss, mode) in enumerate(self.route):
            x = x0 + k * (w + gap)
            sel = k == self.route_i
            P = BIOMES[biome]
            cabinet.panel(c,(x,130,w,300),cabinet.GOLD if sel else cabinet.ICE)
            pre = pygame.transform.scale(art.sky(biome), (w - 8, 150))
            c.blit(pre, (x + 4, 134))
            lay = pygame.transform.scale(art.layer(biome, 1), (w - 8, 90))
            c.blit(lay, (x + 4, 194))
            pygame.draw.rect(c, P["rock"][0], (x + 4, 270, w - 8, 14))
            pygame.draw.rect(c, P["cap"], (x + 4, 270, w - 8, 4))
            pygame.draw.rect(c, render.YELLOW if sel else (70, 74, 110), (x, 130, w, 300), 4 if sel else 2)
            f.text(c, P["name"], 16, render.YELLOW if sel else render.WHITE, (x + w // 2, 300), "tc")
            f.text(c, "BOSS", 8, render.GREY, (x + w // 2, 340), "tc")
            f.text(c, bosses.NAMES[boss], 16, (255, 120, 160), (x + w // 2, 360), "tc")
            creature = max(P["pool"], key=P["pool"].get)
            c.blit(cabinet.large(creature,int(self.t*6)%2,2),(x+164,193))
            if sel:
                cabinet.stripe(c,x,108,114,cabinet.GOLD)
                f.text(c,"TARGET",10,cabinet.INK,(x+29,118),shadow=False)
            hint = "FINAL BOSS" if boss == "overmind" else hazards.EVENTS[biome][0]
            if mode == "climb":
                f.text(c, "VERTICAL CLIMB", 8, render.CYAN, (x + w // 2, 140), "tc")
                for j in range(3):                      # little ladder of platforms on the card
                    pygame.draw.rect(c, P["plat"], (x + 60 + (j * 70) % 120, 170 + j * 28, 60, 6))
                pygame.draw.polygon(c, render.CYAN, [(x + 15, 218), (x + 27, 188), (x + 39, 218)])
            f.text(c, hint, 10, render.YELLOW, (x + w // 2, 400), "tc")
        f.text(c, "LEFT/RIGHT THEN FIRE", 8, render.GREY, (CW // 2, 470), "tc")

    def draw_win(self, c):
        f = self.r.fonts
        c.blit(art.cached("word",cabinet.logo),(212,38))
        f.text(c, "THE OVERMIND IS DOWN!", 24, render.YELLOW, (CW // 2, 170), "tc")
        f.text(c, "SCORE %07d   STAGE %d" % (self.run.score, self.run.stage), 16, render.WHITE, (CW // 2, 215), "tc")
        self.menu_list(c, self.WIN_ITEMS, self.win_i, 290)
        f.text(c, "GO DEEPER KEEPS YOUR UPGRADES - THE HIVE HITS HARDER", 8, render.GREY, (CW // 2, 400), "tc")

    def draw_over(self, c):
        f = self.r.fonts
        f.text(c, "GAME OVER", 48, render.RED, (CW // 2, 90), "tc")
        run = self.run
        f.text(c, "SCORE %07d" % run.score, 16, render.WHITE, (CW // 2, 170), "tc")
        f.text(c, "REACHED STAGE %d   BOSSES DOWN %d" % (run.deepest, run.bosses_killed), 8, render.GREY, (CW // 2, 205), "tc")
        self.menu_list(c, self.OVER_ITEMS, self.over_i, 270)

    def draw_name(self, c):
        f = self.r.fonts
        f.text(c, "NEW HIGH SCORE!", 32, render.YELLOW, (CW // 2, 90), "tc")
        f.text(c, "%07d" % self.run.score, 16, render.WHITE, (CW // 2, 145), "tc")
        for k in range(3):
            col = render.YELLOW if k == self.name_i else render.WHITE
            f.text(c, NAME_CHARS[self.name[k]], 48, col, (CW // 2 - 80 + k * 80, 220), "tc")
            if k == self.name_i:
                pygame.draw.rect(c, col, (CW // 2 - 96 + k * 80, 285, 48, 4))
        f.text(c, "UP/DOWN LETTER   RIGHT/OK NEXT", 8, render.GREY, (CW // 2, 330), "tc")

    # ---- main loop ------------------------------------------------------------------------------------------
    def run_loop(self):
        while True:
            dt = min(.05, self.clock.tick(60) / 1000.0)
            for ev in pygame.event.get():
                self.handle(ev)
            self.update(dt)
            self.draw()


def engine_perk(key):
    return PERKS[key]


def main():
    app = App("--windowed" in sys.argv)
    try:
        app.run_loop()
    except SystemExit:
        raise
    except Exception:
        try:
            with open(os.path.join(HERE, "bugout_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.store.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
