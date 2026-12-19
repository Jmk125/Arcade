"""POOL - 8-ball for one or two players, with a CPU opponent. Launched by the arcade menu (or: python main.py [--windowed])."""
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
import physics as P
import render
from audio import Audio

SAVE = os.path.join(HERE, "pool_save.json")
FONT = os.path.join(HERE, "assets", "font.ttf")
CW, CH = render.CW, render.CH
DEFAULTS = {"cpu": 2, "diff": 1, "cloth": 0, "aid": 0, "volume": 7, "fullscreen": True}
STAT_DEFAULTS = {"cpu_w": 0, "cpu_l": 0, "two_p": 0}
CPU_LABELS = ["PLAYER 2", "CPU EASY", "CPU MEDIUM", "CPU PRO"]
DIFF_LABELS = ["EASY", "NORMAL", "PRO"]
GUIDE_LABELS = ["EASY", "MEDIUM", "HARD", "OFF"]


class Store:
    def __init__(self):
        self.settings = dict(DEFAULTS)
        self.stats = dict(STAT_DEFAULTS)
        try:
            with open(SAVE, "r", encoding="utf-8") as f:
                d = json.load(f)
            for k, v in d.get("settings", {}).items():
                if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
                    self.settings[k] = v
            for k, v in d.get("stats", {}).items():
                if k in STAT_DEFAULTS and isinstance(v, int):
                    self.stats[k] = v
        except Exception:
            pass

    def save(self):
        try:
            tmp = SAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"settings": self.settings, "stats": self.stats}, f)
            os.replace(tmp, SAVE)
        except Exception:
            pass


class Pad:
    """Keyboard and every connected gamepad, as simple held / pressed flags."""
    NAMES = ("left", "right", "up", "down", "ok", "hl", "hr", "spin")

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
            "spin": k[pygame.K_TAB] or k[pygame.K_c],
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
                h["spin"] |= bool(nb > 3 and j.get_button(3))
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


NO = {n: False for n in Pad.NAMES}


class App:
    TITLE_ITEMS = ["PLAY", "OPPONENT", "DIFFICULTY", "TABLE", "GUIDE LINE", "VOLUME", "EXIT"]
    PAUSE_ITEMS = ["RESUME", "QUIT MATCH", "EXIT TO ARCADE"]
    OVER_ITEMS = ["REMATCH", "MAIN MENU"]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Pool")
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
        self.menu_i = self.pause_i = self.over_i = 0
        self.t = 0.0
        self.m = None
        self.demo = None
        self.demo_t = 0.0
        self.over_t = 0.0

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

    def sfx(self, n, v=1.0):
        self.audio.play(n, v)

    def quit(self):
        self.store.save()
        pygame.quit()
        sys.exit(0)

    # ---- events ------------------------------------------------------------------------------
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
            if item == "OPPONENT":
                s["cpu"] = (s["cpu"] + d) % 4
            elif item == "DIFFICULTY":
                s["diff"] = (s["diff"] + d) % 3
            elif item == "TABLE":
                s["cloth"] = (s["cloth"] + d) % len(render.CLOTHS)
            elif item == "GUIDE LINE":
                s["aid"] = (s["aid"] + d) % 4
            elif item == "VOLUME":
                s["volume"] = (s["volume"] + 1) % 11 if a == "ok" else max(0, min(10, s["volume"] + d))
                self.audio.volume = s["volume"] / 10.0
            self.sfx("menu")
            self.store.save()
        elif a == "back":
            self.menu_i = n - 1

    def start_game(self):
        self.m = G.Match(self.store.settings, self.sfx)
        self.mode = "play"
        self.over_t = 0.0
        self.over_done = False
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
            elif item == "QUIT MATCH":
                self.mode = "title"
                self.m = None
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
                self.m = None

    def record(self):
        s = self.store.settings
        st = self.store.stats
        if s["cpu"]:
            st["cpu_w" if self.m.winner == 0 else "cpu_l"] += 1
        else:
            st["two_p"] += 1
        self.store.save()

    # ---- per frame ---------------------------------------------------------------------------------
    def new_demo(self):
        m = G.Match(dict(diff=1, cpu=1), lambda *a: None)
        m.players[0]["cpu"] = 1
        m.players[0]["name"] = "CPU EZ"
        m.begin_turn(first=True)
        self.demo = m
        self.demo_t = 0.0

    def update(self, dt):
        self.t += dt
        if self.mode == "play" and self.m:
            held, pressed = self.pad.poll()
            self.m.update(dt, held, pressed)
            if self.m.phase == "gameover":
                if not self.over_done:
                    self.over_done = True
                    self.over_t = 0.0
                    self.record()
                self.over_t += dt
                if self.over_t > 1.6:
                    self.mode = "over"
                    self.over_i = 0
        elif self.mode == "title":
            if self.demo is None:
                self.new_demo()
            d = self.demo
            if d.phase == "gameover":
                self.demo_t += dt
                if self.demo_t > 3.0:
                    self.new_demo()
            else:
                pr = dict(NO)
                if d.phase == "result":
                    pr["ok"] = d.msg_t < 0.6
                d.update(dt, dict(NO), pr)

    # ---- drawing -------------------------------------------------------------------------------------
    def draw(self):
        c = self.canvas
        s = self.store.settings
        m = self.mode
        if m in ("play", "pause", "over") and self.m:
            self.r.draw(c, self.m, s["cloth"], s["aid"], self.t)
            if m == "pause":
                self.draw_pause(c)
            elif m == "over":
                self.draw_over(c)
        elif m == "title":
            self.draw_title(c)
        self.screen.blit(c, (0, 0))
        pygame.display.flip()

    def panel(self, c, title, rect, col=render.CYAN):
        pygame.draw.rect(c, (6, 4, 18), rect)
        pygame.draw.rect(c, col, rect, 2)
        self.r.fonts.text(c, title, 16, render.YELLOW, (rect[0] + rect[2] // 2, rect[1] + 14), "tc")

    def draw_title(self, c):
        f = self.r.fonts
        s = self.store.settings
        if self.demo:
            self.r.draw(c, self.demo, s["cloth"], 0, self.t, hud=False)
        shade = pygame.Surface((CW, CH), pygame.SRCALPHA)
        shade.fill((0, 0, 10, 170))
        c.blit(shade, (0, 0))
        pn = pygame.Surface((470, 340), pygame.SRCALPHA)
        pn.fill((4, 2, 14, 215))
        c.blit(pn, (10, 112))
        for i, ch in enumerate("POOL"):
            col = [render.MAGENTA, render.YELLOW, render.CYAN, (120, 255, 160)][(i + int(self.t * 3)) % 4]
            f.text(c, ch, 48, col, (24 + i * 56, 20 + int(3 * math.sin(self.t * 3 + i))))
        f.text(c, "8-BALL  -  1 OR 2 PLAYERS", 8, (200, 210, 255), (28, 86))
        vals = {"OPPONENT": CPU_LABELS[s["cpu"]], "DIFFICULTY": DIFF_LABELS[s["diff"]], "TABLE": render.CLOTHS[s["cloth"]][0],
                "GUIDE LINE": GUIDE_LABELS[s["aid"]], "VOLUME": str(s["volume"])}
        for i, item in enumerate(self.TITLE_ITEMS):
            sel = i == self.menu_i
            col = render.YELLOW if sel else (170, 180, 220)
            y = 128 + i * 40
            f.text(c, ("> " if sel else "  ") + item, 16, col, (24, y))
            if item in vals:
                f.text(c, ("< " + vals[item] + " >") if sel else vals[item], 16, col, (470, y), "tr")
        f.text(c, "A/ENTER: SELECT   UP/DOWN: MOVE   LEFT/RIGHT: CHANGE", 8, (150, 160, 210), (24, 462))
        r = pygame.Rect(CW - 290, 130, 276, 190)
        pygame.draw.rect(c, (6, 4, 18), r)
        pygame.draw.rect(c, render.MAGENTA, r, 2)
        f.text(c, "RECORD", 16, render.MAGENTA, (r.centerx, r.y + 12), "tc")
        st = self.store.stats
        f.text(c, "VS CPU", 8, render.CYAN, (r.x + 16, r.y + 56))
        f.text(c, f"WON  {st['cpu_w']}", 8, render.WHITE, (r.x + 16, r.y + 82))
        f.text(c, f"LOST {st['cpu_l']}", 8, render.WHITE, (r.x + 16, r.y + 106))
        f.text(c, "2 PLAYER GAMES", 8, render.CYAN, (r.x + 16, r.y + 140))
        f.text(c, str(st["two_p"]), 8, render.WHITE, (r.x + 16, r.y + 164))

    def draw_pause(self, c):
        f = self.r.fonts
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 170))
        c.blit(sh, (0, 0))
        self.panel(c, "PAUSED", (300, 150, 360, 250))
        for i, item in enumerate(self.PAUSE_ITEMS):
            sel = i == self.pause_i
            f.text(c, ("> " if sel else "  ") + item, 16 if len(item) < 12 else 8, render.YELLOW if sel else (170, 180, 220), (330, 220 + i * 48))

    def draw_over(self, c):
        f = self.r.fonts
        m = self.m
        sh = pygame.Surface((CW, CH), pygame.SRCALPHA)
        sh.fill((0, 0, 10, 160))
        c.blit(sh, (0, 0))
        self.panel(c, "GAME OVER", (230, 140, 500, 280))
        w = m.players[m.winner]
        f.text(c, f"{w['name']} WINS!", 16, render.PLAYER_COLORS[m.winner], (480, 210), "tc")
        f.text(c, m.win_reason, 8, render.WHITE, (480, 250), "tc")
        f.text(c, f"SHOTS {m.shots}   FOULS {m.fouls[0]}-{m.fouls[1]}", 8, (170, 180, 220), (480, 280), "tc")
        for i, item in enumerate(self.OVER_ITEMS):
            sel = i == self.over_i
            f.text(c, ("> " if sel else "  ") + item, 16, render.YELLOW if sel else (170, 180, 220), (480, 330 + i * 40), "tc")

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
            with open(os.path.join(HERE, "pool_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.store.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
