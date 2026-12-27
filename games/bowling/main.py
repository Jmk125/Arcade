"""BOWLING - ten-pin bowling, 1-4 players plus an optional CPU. Launched by the arcade menu (or: python main.py [--windowed])."""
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

import physics as P
import render
import scoring
from audio import Audio

SAVE = os.path.join(HERE, "bowling_save.json")
FONT = os.path.join(HERE, "assets", "font.ttf")
CW, CH = render.CW, render.CH
DEFAULT_HIGHS = [("ACE", 230), ("PRO", 190), ("KID", 160), ("MAX", 130), ("NEW", 100)]
DEFAULTS = {"players": 1, "cpu": 0, "meters": 1, "volume": 7, "fullscreen": True, "timed": True}
CPU_NAMES = ["", "CPU EZ", "CPU", "CPU PRO"]
METER_NAMES = ["EASY", "NORMAL", "PRO"]
CPU_LABELS = ["OFF", "EASY", "MEDIUM", "PRO"]
POWER_PERIOD = [2.2, 1.5, 0.95]
ACC_PERIOD = [1.9, 1.3, 0.8]
POS_PERIOD = [2.8, 1.9, 1.25]
AIM_PERIOD = [2.6, 1.8, 1.2]
DEADZONE = [0.28, 0.12, 0.03]
DRIFT = [0.0015, 0.003, 0.0055]      # random sideways wobble of every throw (radians)


# =====================================================================================
class Store:
    def __init__(self):
        self.settings = dict(DEFAULTS)
        self.highs = list(DEFAULT_HIGHS)
        try:
            with open(SAVE, "r", encoding="utf-8") as f:
                d = json.load(f)
            for k, v in d.get("settings", {}).items():
                if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
                    self.settings[k] = v
            rows = [(r[0][:3], int(r[1])) for r in d.get("highs", []) if isinstance(r, list) and len(r) == 2 and isinstance(r[0], str)]
            if rows:
                self.highs = sorted(rows, key=lambda r: -r[1])[:5]
        except Exception:
            pass

    def save(self):
        try:
            tmp = SAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"settings": self.settings, "highs": [list(r) for r in self.highs]}, f)
            os.replace(tmp, SAVE)
        except Exception:
            pass

    def qualifies(self, s):
        return s > 0 and (len(self.highs) < 5 or s > self.highs[-1][1])

    def add(self, name, s):
        self.highs = sorted(self.highs + [(name, s)], key=lambda r: -r[1])[:5]
        self.save()


# =====================================================================================
class Pad:
    """Keyboard and every connected gamepad, as simple held / pressed flags."""
    NAMES = ("left", "right", "up", "down", "ok", "hl", "hr")

    def __init__(self):
        self.joys = []
        self.held = {n: False for n in self.NAMES}
        self.pressed = {n: False for n in self.NAMES}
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

    def poll(self):
        k = pygame.key.get_pressed()
        h = {
            "left": k[pygame.K_LEFT] or k[pygame.K_a], "right": k[pygame.K_RIGHT] or k[pygame.K_d],
            "up": k[pygame.K_UP] or k[pygame.K_w], "down": k[pygame.K_DOWN] or k[pygame.K_s],
            "ok": k[pygame.K_SPACE] or k[pygame.K_RETURN], "hl": k[pygame.K_q], "hr": k[pygame.K_e],
        }
        for j in self.joys:
            try:
                for hat in range(j.get_numhats()):
                    x, y = j.get_hat(hat)
                    h["left"] |= x < 0
                    h["right"] |= x > 0
                    h["up"] |= y > 0
                    h["down"] |= y < 0
                if j.get_numaxes() >= 2:
                    ax, ay = j.get_axis(0), j.get_axis(1)
                    h["left"] |= ax < -0.5
                    h["right"] |= ax > 0.5
                    h["up"] |= ay < -0.5
                    h["down"] |= ay > 0.5
                nb = j.get_numbuttons()
                h["ok"] |= bool(nb > 0 and j.get_button(0))
                h["hl"] |= bool(nb > 4 and j.get_button(4))
                h["hr"] |= bool(nb > 5 and j.get_button(5))
            except Exception:
                pass
        h = {n: bool(v) for n, v in h.items()}
        if self.block:
            if not any(h.values()):
                self.block = False
            h = {n: False for n in h}
        self.pressed = {n: h[n] and not self.held[n] for n in h}
        self.held = h
        return self.held, self.pressed


class Nav:
    KEYS = {pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
            pygame.K_w: "up", pygame.K_s: "down", pygame.K_a: "left", pygame.K_d: "right",
            pygame.K_RETURN: "ok", pygame.K_SPACE: "ok", pygame.K_KP_ENTER: "ok",
            pygame.K_ESCAPE: "back", pygame.K_BACKSPACE: "back"}

    def __init__(self):
        self.axis = {}

    def convert(self, ev):
        if ev.type == pygame.KEYDOWN:
            return self.KEYS.get(ev.key)
        if ev.type == pygame.JOYBUTTONDOWN:
            return "ok" if ev.button in (0, 7) else "back" if ev.button in (1, 6) else None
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


# =====================================================================================
class Match:
    def __init__(self, store, sfx, audio):
        s = store.settings
        self.sfx = sfx
        self.audio = audio
        self.meters = s["meters"]
        self.deadzone = DEADZONE[self.meters]
        self.timed = s["timed"]
        self.sweep_t = 0.0
        self.players = [dict(name=f"PLAYER{i + 1}", rolls=[], cpu=0) for i in range(s["players"])]
        if s["cpu"] and len(self.players) < 4:
            self.players.append(dict(name=CPU_NAMES[s["cpu"]], rolls=[], cpu=s["cpu"]))
        self.highs = store.highs
        self.cur = 0
        self.time = 0.0
        self.rng = random.Random()
        self.pins = P.rack()
        self.phase = "pos"
        self.bx = 0.0
        self.angle = 0.0
        self.hook = 0.0
        self.power_val = 0.0
        self.acc_val = 0.0
        self.power_set = None
        self.acc_set = None
        self.roll = None
        self.acc_t = 0.0
        self.msg = ""
        self.msg2 = ""
        self.msg_t = 0.0
        self.frame = 0
        self.ball_idx = 0
        self.hold = 0.0
        self.cpu_plan = None
        self.cpu_t = 0.0
        self.before = 10
        self.crashed = False
        self.accum = 0.0
        self.start_turn(first=True)

    # ---- turn flow -----------------------------------------------------------------
    def start_turn(self, first=False):
        pl = self.players[self.cur]
        info = scoring.next_roll_info(pl["rolls"])
        if info is None:
            return self.advance_player()
        self.frame, self.ball_idx, fresh = info
        if fresh or first and self.ball_idx == 0:
            self.pins = P.rack()
        else:
            self.pins = [p for p in self.pins if p.state == 0]
            for p in self.pins:
                p.vx = p.vy = 0.0
        self.before = len(self.pins)
        self.bx = 0.0
        self.sweep_t = 0.0
        self.power_val = 0.0
        self.acc_val = 0.0
        self.power_set = self.acc_set = None
        self.roll = None
        self.crashed = False
        self.msg_t = 0.0
        if pl["cpu"]:
            self.phase = "cpu"
            self.plan_cpu()
        else:
            self.phase = "pos"
            if self.ball_idx == 0 or fresh:
                self.angle = 0.0
                self.hook = 0.0

    def advance_player(self):
        n = len(self.players)
        for k in range(1, n + 1):
            i = (self.cur + k) % n
            if not scoring.game_over(self.players[i]["rolls"]):
                self.cur = i
                return self.start_turn()
        self.phase = "gameover"

    def standing_nums(self):
        return sorted(p.n for p in self.pins if p.state == 0)

    def help_lines(self):
        ph = self.phase
        if ph == "pos" and self.timed:
            return [("STOP THE BALL", True), ("A / SPACE: SET", False), ("UP/DOWN: HOOK L/R", False), ("Q/E OR LB/RB: HOOK", False)]
        if ph == "aim" and self.timed:
            return [("STOP THE AIM", True), ("A / SPACE: SET", False), ("UP/DOWN: HOOK L/R", False), ("Q/E OR LB/RB: HOOK", False)]
        if ph == "pos":
            return [("MOVE THE BALL", True), ("LEFT/RIGHT: SLIDE", False), ("A / SPACE: SET", False)]
        if ph == "aim":
            return [("AIM AND HOOK", True), ("LEFT/RIGHT: AIM", False), ("UP/DOWN: HOOK L/R", False), ("Q/E OR LB/RB: HOOK", False), ("A / SPACE: SET", False)]
        if ph == "power":
            return [("STOP THE POWER", True), ("A / SPACE WHEN IN", False), ("THE GREEN ZONE", False)]
        if ph == "acc":
            return [("STOP THE ACCURACY", True), ("A / SPACE IN THE", False), ("MIDDLE FOR A", False), ("STRAIGHT THROW", False)]
        if ph == "roll":
            return [("HOLD A / SPACE", False), ("TO FAST FORWARD", False)]
        if ph == "cpu":
            return [("CPU IS BOWLING", True)]
        return [("", False)]

    # ---- input and update ---------------------------------------------------------------
    def update(self, dt, held, pressed):
        self.time += dt
        if self.msg_t > 0:
            self.msg_t -= dt
        ph = self.phase
        dx = (1 if held["right"] else 0) - (1 if held["left"] else 0)
        if ph in ("pos", "aim") and (dx or held["up"] or held["down"]):
            self.hold = min(1.0, self.hold + dt * 1.6)
        elif not dx:
            self.hold = 0.0
        if ph == "pos":
            if self.timed:
                self.sweep_t += dt
                self.bx = (self.tri(self.sweep_t / POS_PERIOD[self.meters]) * 2 - 1) * 17.0
                self.hook_input(pressed)
            else:
                self.bx = max(-17.0, min(17.0, self.bx + dx * dt * (12 + 22 * self.hold)))
            if pressed["ok"]:
                self.phase = "aim"
                self.sweep_t = 0.0
                self.sfx("lock")
        elif ph == "aim":
            if self.timed:
                self.sweep_t += dt
                self.angle = (self.tri(self.sweep_t / AIM_PERIOD[self.meters]) * 2 - 1) * 0.06
                self.hook_input(pressed)
            else:
                self.angle = max(-0.075, min(0.075, self.angle + dx * dt * (0.02 + 0.05 * self.hold)))
            if not self.timed:
                self.hook_input(pressed)
            if pressed["ok"]:
                self.phase = "power"
                self.power_val = 0.0
                self.acc_t = 0.0
                self.sfx("lock")
        elif ph == "power":
            self.acc_t += dt
            self.power_val = self.tri(self.acc_t / POWER_PERIOD[self.meters])
            if pressed["ok"]:
                self.power_set = self.power_val
                self.phase = "acc"
                self.acc_t = 0.0
                self.sfx("lock")
        elif ph == "acc":
            self.acc_t += dt
            self.acc_val = self.tri(self.acc_t / ACC_PERIOD[self.meters]) * 2 - 1
            if pressed["ok"]:
                self.acc_set = self.acc_val
                self.launch(self.power_set, self.acc_set)
        elif ph == "roll":
            self.run_roll(dt * (3.0 if held["ok"] else 1.0))
        elif ph == "cpu":
            self.cpu_t += dt
            plan = self.cpu_plan
            k = min(1.0, self.cpu_t / 1.0)
            self.bx = plan["x"] * k
            self.angle = plan["ang"] * k
            self.hook = plan["hook"] * k
            if 1.0 < self.cpu_t < 1.8:
                self.power_val = min(plan["power"], (self.cpu_t - 1.0) / 0.5)
            if self.cpu_t >= 1.8:
                self.power_val = plan["power"]
                self.launch_raw(self.bx, self.angle + plan["err"], 190 + 200 * plan["power"], self.hook)
        elif ph == "result":
            if self.msg_t <= 0 or pressed["ok"]:
                self.finish_turn_step()

    def hook_input(self, pressed):
        if pressed["up"] or pressed["hl"]:
            self.hook = max(-3.0, self.hook - 0.5)
            self.sfx("tick")
        if pressed["down"] or pressed["hr"]:
            self.hook = min(3.0, self.hook + 0.5)
            self.sfx("tick")

    @staticmethod
    def tri(t):
        t = t % 2.0
        return t if t < 1 else 2 - t

    def launch(self, power, acc):
        dz = self.deadzone
        e = math.copysign(max(0.0, abs(acc) - dz) / (1 - dz), acc)
        ang = self.angle + e * 0.03 + self.rng.gauss(0, DRIFT[self.meters])
        if power > 0.96:                                   # too hard: the ball skids off line
            ang += self.rng.uniform(-0.012, 0.012)
        hook = self.hook * self.rng.uniform(0.8, 1.2) if self.hook else 0.0
        self.launch_raw(self.bx, ang, 190 + 200 * power, hook)

    def launch_raw(self, x, ang, speed, hook):
        self.roll = P.Roll(self.pins, x, ang, speed, hook, seed=self.rng.randrange(1 << 30))
        self.phase = "roll"
        self.accum = 0.0
        self.sfx("release")

    def run_roll(self, dt):
        r = self.roll
        self.accum += dt
        step = 1 / 240.0
        n = 0
        while self.accum >= step and n < 40:
            self.accum -= step
            r.step(step)
            n += 1
            if r.done:
                break
        for kind, strength in r.events:
            if kind == "gutter":
                self.sfx("gutter")
            elif kind == "pin":
                if not self.crashed and strength > 0.3:
                    self.crashed = True
                    self.sfx("crash")
                else:
                    self.sfx("pin1" if strength < 0.35 else "pin2")
        r.events.clear()
        speed = math.hypot(r.vx, r.vy)
        self.audio.roll(r.state == "roll" and r.y > -10, min(1.0, speed / 350))
        if r.done:
            self.audio.roll(False)
            self.finish_roll()

    def finish_roll(self):
        r = self.roll
        pl = self.players[self.cur]
        left = len([p for p in self.pins if p.state == 0])
        down = self.before - left
        pl["rolls"].append(down)
        info_before = (self.frame, self.ball_idx)
        rolls = pl["rolls"]
        strike = down == 10 and (self.before == 10)
        spare = (not strike) and left == 0
        gutter = down == 0 and r.state == "gutter"
        if strike:
            turkey = len(rolls) >= 3 and rolls[-3:] == [10, 10, 10]
            self.msg = "TURKEY!" if turkey else "STRIKE!"
            self.sfx("turkey" if turkey else "strike")
            self.msg2 = ""
        elif spare:
            self.msg, self.msg2 = "SPARE!", ""
            self.sfx("spare")
        elif gutter:
            self.msg, self.msg2 = "GUTTER BALL", ""
        elif down == 0:
            self.msg, self.msg2 = "MISSED ALL", ""
        else:
            self.msg = f"{down} PIN" + ("S" if down != 1 else "")
            nums = " ".join(str(n) for n in sorted(p.n for p in self.pins if p.state == 0))
            self.msg2 = "LEFT: " + nums if left else ""
        self.msg_t = 1.9
        self.phase = "result"

    def finish_turn_step(self):
        self.msg_t = 0
        pl = self.players[self.cur]
        info = scoring.next_roll_info(pl["rolls"])
        same = info is not None and info[0] == self.frame and info[1] > 0
        if same:
            self.start_turn()
        else:
            self.advance_player()

    # ---- CPU ----------------------------------------------------------------------------------
    def plan_cpu(self):
        lvl = self.players[self.cur]["cpu"]
        rng = self.rng
        standing = [p for p in self.pins if p.state == 0]
        xs = set()
        for p in standing:
            for d in (-2.5, 0.0, 2.5):
                xs.add(round(p.x + d, 1))
        if len(standing) == 10:
            xs |= {-3.5, 3.5, -2.0, 2.0}
        cands = sorted(xs)
        if lvl == 1:
            cands = rng.sample(cands, min(3, len(cands)))
        elif lvl == 2:
            cands = rng.sample(cands, min(8, len(cands)))
        best = None
        for tx in cands:
            sx = max(-14.0, min(14.0, tx * 0.6))
            ang = math.atan2(tx - sx, 720.0)
            roll = P.simulate(self.pins, sx, ang, 330.0, 0.0, dt=1 / 150.0, seed=3)
            down = len(roll.knocked())
            score = down + (0.3 if len(standing) == 10 and abs(abs(tx) - 3) < 1 else 0) - abs(tx) * 0.01
            if best is None or score > best[0]:
                best = (score, sx, ang)
        if best is None:
            best = (0, 0.0, 0.0)
        sigma = {1: 0.017, 2: 0.0105, 3: 0.0075}[lvl]
        self.cpu_plan = dict(x=best[1], ang=best[2], hook=0.0, power=min(1.0, max(0.55, 0.72 + rng.uniform(-0.12, 0.2))),
                             err=rng.gauss(0, sigma))
        self.cpu_t = 0.0


# =====================================================================================
class App:
    TITLE_ITEMS = ["PLAY", "HOW TO PLAY", "PLAYERS", "CPU OPPONENT", "METERS", "AIM STYLE", "VOLUME", "EXIT"]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Bowling")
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
        self.pad = Pad()
        self.nav = Nav()
        self.clock = pygame.time.Clock()
        self.mode = "title"
        self.menu_i = 0
        self.pause_i = 0
        self.t = 0.0
        self.m = None
        self.demo = None
        self.demo_t = 0.0
        self.queue = []              # players waiting to enter initials
        self.name = [0, 0, 0]
        self.name_pos = 0
        self.stars = [[random.uniform(0, CW), random.uniform(0, CH), random.choice((0.2, 0.5, 1.0))] for _ in range(70)]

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

    def sfx(self, n):
        self.audio.play(n)

    def quit(self):
        self.audio.roll(False)
        self.store.save()
        pygame.quit()
        sys.exit(0)

    # ---- events --------------------------------------------------------------------------
    def handle(self, ev):
        if ev.type == pygame.QUIT:
            self.quit()
        if ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self.pad.scan()
            return
        if self.mode == "play":
            pause = (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE) or (ev.type == pygame.JOYBUTTONDOWN and ev.button in (7, 6))
            if pause and self.m.phase != "gameover":
                self.mode = "pause"
                self.pause_i = 0
                self.audio.roll(False)
                self.sfx("select")
            elif self.m.phase == "gameover":
                a = self.nav.convert(ev)
                if a in ("ok", "back"):
                    self.after_game()
            return
        a = self.nav.convert(ev)
        if not a:
            if self.mode == "initials" and ev.type == pygame.KEYDOWN and pygame.K_a <= ev.key <= pygame.K_z:
                self.name[self.name_pos] = ev.key - pygame.K_a
                self.name_pos = min(2, self.name_pos + 1)
                self.sfx("menu")
            return
        getattr(self, "nav_" + self.mode)(a)

    # ---- title -----------------------------------------------------------------------------
    def nav_title(self, a):
        s = self.store.settings
        n = len(self.TITLE_ITEMS)
        if a == "up":
            self.menu_i = (self.menu_i - 1) % n
            self.sfx("menu")
        elif a == "down":
            self.menu_i = (self.menu_i + 1) % n
            self.sfx("menu")
        elif a in ("left", "right", "ok"):
            d = -1 if a == "left" else 1
            item = self.TITLE_ITEMS[self.menu_i]
            if item == "PLAY" and a == "ok":
                self.sfx("select")
                self.start_game()
                return
            if item == "HOW TO PLAY":
                if a == "ok":
                    self.mode, self.page = "howto", 0
                    self.sfx("select")
                return
            if item == "EXIT" and a == "ok":
                self.quit()
            if item == "PLAYERS":
                s["players"] = (s["players"] - 1 + d) % 4 + 1
            elif item == "CPU OPPONENT":
                s["cpu"] = (s["cpu"] + d) % 4
            elif item == "METERS":
                s["meters"] = (s["meters"] + d) % 3
            elif item == "AIM STYLE":
                s["timed"] = not s["timed"]
            elif item == "VOLUME":
                s["volume"] = (s["volume"] + 1) % 11 if a == "ok" else max(0, min(10, s["volume"] + d))
                self.audio.volume = s["volume"] / 10.0
            self.sfx("menu")
            self.store.save()
        elif a == "back":
            self.menu_i = n - 1

    # ---- how to play ---------------------------------------------------------------------------
    HOW_TO = [
        ("MAKING A THROW", [
            ("1. PLACE THE BALL", "LEFT/RIGHT SLIDES IT, THEN PRESS A"),
            ("2. AIM AND HOOK", "LEFT/RIGHT AIMS. UP CURVES LEFT, DOWN CURVES RIGHT"),
            ("3. POWER", "PRESS A WHEN THE METER IS IN THE GREEN ZONE"),
            ("4. ACCURACY", "PRESS A IN THE MIDDLE FOR A STRAIGHT THROW"),
            ("WHILE IT ROLLS", "HOLD A TO FAST FORWARD"),
        ]),
        ("BUTTONS AND OPTIONS", [
            ("A / SPACE", "SELECT AND SET"),
            ("LB / RB OR Q / E", "MORE OR LESS CURVE"),
            ("START / ESC", "PAUSE OR QUIT THE MATCH"),
            ("AIM STYLE: TIMED", "THE BALL AND AIM SWEEP BY THEMSELVES. PRESS A TO STOP THEM"),
            ("METERS", "CHANGES HOW FAST THE METERS MOVE"),
        ]),
        ("SCORING", [
            ("10 FRAMES", "TWO BALLS A FRAME. EACH PIN IS ONE POINT"),
            ("STRIKE  X", "ALL 10 ON THE FIRST BALL: 10 PLUS YOUR NEXT TWO BALLS"),
            ("SPARE  /", "ALL 10 WITH TWO BALLS: 10 PLUS YOUR NEXT BALL"),
            ("10TH FRAME", "A STRIKE OR SPARE EARNS A THIRD BALL"),
            ("PERFECT GAME", "12 STRIKES IN A ROW IS 300"),
        ]),
    ]
    page = 0

    def nav_howto(self, a):
        last = len(self.HOW_TO) - 1
        if a == "back" or (a == "ok" and self.page == last):
            self.mode = "title"
        elif a in ("right", "ok", "down"):
            self.page = min(last, self.page + 1)
        elif a in ("left", "up"):
            self.page = max(0, self.page - 1)
        self.sfx("menu")

    def draw_howto(self, c):
        f = self.r.fonts
        c.blit(self.r.static, (0, 0))
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 170))
        c.blit(sh, (0, 0))
        title, rows = self.HOW_TO[self.page]
        if self.page == 0 and self.store.settings["timed"]:      # the first two steps differ by aim style
            rows = [("1. PLACE THE BALL", "IT SLIDES BY ITSELF. PRESS A TO STOP IT"),
                    ("2. AIM AND HOOK", "PRESS A TO STOP THE AIM. UP CURVES LEFT, DOWN CURVES RIGHT")] + rows[2:]
        self.panel(c, title, (100, 40, CW - 200, CH - 80))
        for i, (head, text) in enumerate(rows):
            y = 100 + i * 66
            f.text(c, head, 16, render.CYAN, (CW // 2, y), "tc")
            f.text(c, text, 8, render.WHITE, (CW // 2, y + 28), "tc")
        more = "A: DONE" if self.page == len(self.HOW_TO) - 1 else "A: NEXT"
        f.text(c, "PAGE %d OF %d    LEFT/RIGHT: TURN    %s    B: BACK" % (self.page + 1, len(self.HOW_TO), more),
               8, (150, 160, 210), (CW // 2, CH - 66), "tc")

    def start_game(self):
        self.m = Match(self.store, self.sfx, self.audio)
        self.mode = "play"
        self.pad.block = True

    # ---- pause ---------------------------------------------------------------------------------
    PAUSE_ITEMS = ["RESUME", "QUIT MATCH", "EXIT TO ARCADE"]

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
            elif item == "QUIT MATCH":
                self.mode = "title"
                self.m = None
            else:
                self.quit()

    def resume(self):
        self.mode = "play"
        self.pad.block = True

    # ---- end of game ----------------------------------------------------------------------------
    def after_game(self):
        self.queue = []
        for pl in self.m.players:
            sc = scoring.total(pl["rolls"])
            if not pl["cpu"] and self.store.qualifies(sc):
                self.queue.append((pl["name"], sc))
        self.next_initials()

    def next_initials(self):
        if self.queue:
            self.cur_entry = self.queue.pop(0)
            self.name = [0, 0, 0]
            self.name_pos = 0
            self.mode = "initials"
            self.sfx("spare")
        else:
            self.mode = "title"
            self.m = None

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
        elif a == "back":
            self.name_pos = max(0, p - 1)
        elif a == "ok":
            if p < 2:
                self.name_pos += 1
                self.sfx("menu")
            else:
                self.store.add("".join(chr(65 + n) for n in self.name), self.cur_entry[1])
                self.sfx("select")
                self.next_initials()

    # ---- per frame ---------------------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        for s in self.stars:
            s[1] += s[2] * 14 * dt
            if s[1] > CH:
                s[1] = 0
                s[0] = random.uniform(0, CW)
        if self.mode == "play" and self.m:
            held, pressed = self.pad.poll()
            self.m.update(dt, held, pressed)
            if self.m.phase == "gameover" and not getattr(self.m, "over_sfx", False):
                self.m.over_sfx = True
                self.sfx("win")
        elif self.mode == "title":
            self.demo_t += dt
            if self.demo is None or (self.demo.done and self.demo_t > 2.5):
                self.demo = P.Roll(P.rack(), 2.0, math.atan2(1.0, 720.0), 300.0, 0.0, seed=random.randrange(999))
                self.demo_pins = self.demo.pins
                self.demo_t = 0.0
            elif not self.demo.done:
                for _ in range(4):
                    self.demo.step(1 / 240.0)
                self.demo.events.clear()
                self.demo_t = 0.0

    # ---- drawing ------------------------------------------------------------------------------------
    def draw(self):
        c = self.canvas
        m = self.mode
        if m in ("play", "pause") and self.m:
            self.r.draw(c, self.m)
            if self.m.phase == "gameover":
                self.draw_gameover(c)
            if m == "pause":
                self.draw_pause(c)
        elif m == "title":
            self.draw_title(c)
        elif m == "howto":
            self.draw_howto(c)
        elif m == "initials":
            self.draw_initials(c)
        self.screen.blit(c, (0, 0))
        pygame.display.flip()

    def panel(self, c, title, rect):
        pygame.draw.rect(c, (6, 4, 18), rect)
        pygame.draw.rect(c, render.CYAN, rect, 2)
        self.r.fonts.text(c, title, 16, render.YELLOW, (rect[0] + rect[2] // 2, rect[1] + 14), "tc")

    def draw_title(self, c):
        f = self.r.fonts
        s = self.store.settings
        c.blit(self.r.static, (0, 0))
        dim = pygame.Surface((CW, CH), pygame.SRCALPHA)
        dim.fill((0, 0, 10, 110))
        c.blit(dim, (0, 0))
        demo = self.demo
        if demo:
            for p in sorted(demo.pins, key=lambda q: q.y):
                if p.state != 2:
                    self.r.draw_pin(c, p)
            if demo.state != "pit":
                self.r.draw_ball(c, demo.x, demo.y, demo.spin, render.BALL_COLORS[0])
        pn = pygame.Surface((470, 330), pygame.SRCALPHA)
        pn.fill((4, 2, 14, 200))
        c.blit(pn, (10, 112))
        for i, ch in enumerate("BOWLING"):
            col = [render.MAGENTA, render.YELLOW, render.CYAN, (120, 255, 160)][(i + int(self.t * 3)) % 4]
            f.text(c, ch, 32, col, (24 + i * 38, 24 + int(3 * math.sin(self.t * 3 + i))))
        f.text(c, "TEN-PIN  -  1 TO 4 PLAYERS", 8, (200, 210, 255), (28, 76))
        vals = {"PLAYERS": str(s["players"]), "CPU OPPONENT": CPU_LABELS[s["cpu"]], "METERS": METER_NAMES[s["meters"]], "AIM STYLE": "TIMED" if s["timed"] else "MANUAL",
                "VOLUME": str(s["volume"])}
        for i, item in enumerate(self.TITLE_ITEMS):
            sel = i == self.menu_i
            col = render.YELLOW if sel else (170, 180, 220)
            y = 130 + i * 36
            f.text(c, ("> " if sel else "  ") + item, 16, col, (24, y))
            if item in vals:
                f.text(c, ("< " + vals[item] + " >") if sel else vals[item], 16, col, (470, y), "tr")
        f.text(c, "A/ENTER: SELECT   UP/DOWN: MOVE   LEFT/RIGHT: CHANGE", 8, (150, 160, 210), (24, 420))
        r = pygame.Rect(CW - 290, 130, 276, 190)
        pygame.draw.rect(c, (6, 4, 18), r)
        pygame.draw.rect(c, render.MAGENTA, r, 2)
        f.text(c, "HIGH SCORES", 16, render.MAGENTA, (r.centerx, r.y + 12), "tc")
        for i, (n, sc) in enumerate(self.store.highs):
            f.text(c, f"{i + 1}. {n}", 8, render.WHITE, (r.x + 16, r.y + 52 + i * 24))
            f.text(c, str(sc), 8, render.YELLOW, (r.right - 16, r.y + 52 + i * 24), "tr")

    def draw_pause(self, c):
        f = self.r.fonts
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 170))
        c.blit(sh, (0, 0))
        self.panel(c, "PAUSED", (300, 150, 360, 250))
        for i, item in enumerate(self.PAUSE_ITEMS):
            sel = i == self.pause_i
            f.text(c, ("> " if sel else "  ") + item, 16 if len(item) < 12 else 8, render.YELLOW if sel else (170, 180, 220), (330, 220 + i * 48))

    def draw_gameover(self, c):
        f = self.r.fonts
        m = self.m
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 150))
        c.blit(sh, (0, 0))
        self.panel(c, "GAME OVER", (230, 130, 500, 300))
        order = sorted(range(len(m.players)), key=lambda i: -scoring.total(m.players[i]["rolls"]))
        for rank, i in enumerate(order):
            pl = m.players[i]
            y = 200 + rank * 38
            col = render.PLAYER_COLORS[i % 4]
            f.text(c, f"{rank + 1}. {pl['name']}", 16, col, (270, y))
            f.text(c, str(scoring.total(pl["rolls"])), 16, render.YELLOW if rank == 0 else render.WHITE, (690, y), "tr")
        if len(order) > 1:
            f.text(c, f"{m.players[order[0]]['name']} WINS!", 16, render.YELLOW, (480, 370), "tc")
        f.text(c, "PRESS A / ENTER", 8, (150, 160, 210), (480, 405), "tc")

    def draw_initials(self, c):
        f = self.r.fonts
        self.draw_bg(c)
        self.panel(c, "NEW HIGH SCORE!", (180, 80, 600, 380))
        f.text(c, self.cur_entry[0], 8, (200, 205, 235), (480, 140), "tc")
        f.text(c, str(self.cur_entry[1]), 32, render.WHITE, (480, 180), "tc")
        f.text(c, "ENTER YOUR INITIALS", 8, (170, 180, 220), (480, 250), "tc")
        for i in range(3):
            x = 380 + i * 80
            sel = i == self.name_pos
            col = render.YELLOW if sel else (200, 205, 235)
            if sel:
                f.text(c, "^", 16, col, (x, 290), "mc")
                f.text(c, "v", 16, col, (x, 380), "mc")
            f.text(c, chr(65 + self.name[i]), 32, col, (x, 335), "mc")
        f.text(c, "UP/DOWN LETTER   OK NEXT   OR TYPE", 8, (140, 150, 200), (480, 420), "tc")

    def draw_bg(self, c):
        c.fill((8, 6, 24))
        for x, y, k in self.stars:
            v = int(60 + 150 * k)
            c.set_at((int(x), int(y)), (v, v, min(255, v + 30)))

    # ---- main loop --------------------------------------------------------------------------------------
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
            with open(os.path.join(HERE, "bowling_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.store.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
