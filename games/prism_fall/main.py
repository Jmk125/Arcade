"""PRISM FALL - line up falling gems.  Launched by the arcade menu (or: python main.py [--windowed])."""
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

import rules as R
from art import Art, CW, CH, CELL, GEMS, WHITE, YELLOW, CYAN, MAGENTA, GREY
from audio import Audio

SAVE = os.path.join(HERE, "prism_fall_save.json")
DEFAULTS = {"colours": 1, "level": 1, "cpu": 1, "music": True, "volume": 7, "fullscreen": True}
COLOUR_LABELS, COLOUR_COUNTS = ["4 GEMS", "5 GEMS", "6 GEMS"], [4, 5, 6]
CPU_LABELS = ["EASY", "MEDIUM", "HARD"]
CPU_SKILL = [(0.55, 0.20, 22.0), (0.30, 0.11, 7.0), (0.12, 0.06, 0.5)]   # think time, key delay, sloppiness
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "
ACTIONS = ("left", "right", "up", "down", "a", "b", "start", "select")
P_COLOURS = (CYAN, MAGENTA)
KEYS = (
    {"left": [pygame.K_a], "right": [pygame.K_d], "up": [pygame.K_w], "down": [pygame.K_s],
     "a": [pygame.K_f, pygame.K_SPACE], "b": [pygame.K_g], "start": [pygame.K_ESCAPE, pygame.K_p], "select": [pygame.K_TAB]},
    {"left": [pygame.K_LEFT], "right": [pygame.K_RIGHT], "up": [pygame.K_UP], "down": [pygame.K_DOWN],
     "a": [pygame.K_RCTRL, pygame.K_RETURN], "b": [pygame.K_RSHIFT], "start": [], "select": [pygame.K_BACKSPACE]},
)


class Store:
    def __init__(self):
        self.settings = dict(DEFAULTS)
        self.scores = []             # [name, score, level]
        self.dig_best = 0
        try:
            with open(SAVE, "r", encoding="utf-8") as f:
                d = json.load(f)
            for k, v in d.get("settings", {}).items():
                if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
                    self.settings[k] = v
            self.scores = [s for s in d.get("scores", []) if len(s) == 3][:8]
            self.dig_best = int(d.get("dig_best", 0))
        except Exception:
            pass

    def save(self):
        try:
            tmp = SAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"settings": self.settings, "scores": self.scores, "dig_best": self.dig_best}, f)
            os.replace(tmp, SAVE)
        except Exception:
            pass

    def qualifies(self, score):
        return score > 0 and (len(self.scores) < 8 or score > self.scores[-1][1])

    def add_score(self, name, score, level):
        self.scores.append([name, score, level])
        self.scores.sort(key=lambda s: -s[1])
        del self.scores[8:]
        self.save()


class Controls:
    """Two players' worth of held / pressed flags.  Pad 1 and WASD are player 1; pad 2 and arrows are player 2."""

    def __init__(self):
        self.joys = []
        self.held = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.pressed = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.block = True
        self.scan()

    def scan(self):
        self.joys = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]

    def raw(self, p):
        keys = pygame.key.get_pressed()
        h = {a: any(keys[k] for k in KEYS[p][a]) for a in ACTIONS}
        if p < len(self.joys):
            j = self.joys[p]
            try:
                if j.get_numhats():
                    x, y = j.get_hat(0)
                    h["left"] |= x < 0
                    h["right"] |= x > 0
                    h["up"] |= y > 0
                    h["down"] |= y < 0
                if j.get_numaxes() >= 2:
                    ax, ay = j.get_axis(0), j.get_axis(1)
                    h["left"] |= ax < -0.5
                    h["right"] |= ax > 0.5
                    h["up"] |= ay < -0.6
                    h["down"] |= ay > 0.5
                n = j.get_numbuttons()
                for name, buttons in (("a", (0, 2)), ("b", (1, 3)), ("select", (6,)), ("start", (7,))):
                    h[name] |= any(b < n and j.get_button(b) for b in buttons)
            except pygame.error:
                pass
        return {a: bool(v) for a, v in h.items()}

    def poll(self):
        now = [self.raw(0), self.raw(1)]
        if self.block:                                   # wait for buttons to be let go after a screen change
            if not any(v for h in now for v in h.values()):
                self.block = False
            now = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.pressed = [{a: now[p][a] and not self.held[p][a] for a in ACTIONS} for p in range(2)]
        self.held = now

    def any(self, action):
        return self.pressed[0][action] or self.pressed[1][action]


class Seat:
    """A board plus who is steering it: a person (input slot) or the computer."""

    def __init__(self, board, slot, name, cpu=None):
        self.board, self.slot, self.name, self.cpu = board, slot, name, cpu
        self.repeat = 0.0
        self.plan = None
        self.plan_piece = -1
        self.wait = 0.0
        self.popup = ("", 0.0)


class App:
    TITLE = ["1 PLAYER", "VS COMPUTER", "2 PLAYERS", "DIG MODE", "GEMS", "START LEVEL", "CPU SKILL",
             "MUSIC", "VOLUME", "HIGH SCORES", "HOW TO PLAY", "EXIT"]
    PAUSE = ["RESUME", "RESTART", "MAIN MENU", "EXIT TO ARCADE"]
    OVER = ["PLAY AGAIN", "MAIN MENU"]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Prism Fall")
        self.store = Store()
        fs = self.store.settings["fullscreen"] and not windowed
        flags = pygame.SCALED | (pygame.FULLSCREEN if fs else pygame.RESIZABLE)
        try:
            self.screen = pygame.display.set_mode((CW, CH), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((CW, CH))
        pygame.mouse.set_visible(False)
        self.art = Art()
        self.audio = Audio()
        self.controls = Controls()
        self.clock = pygame.time.Clock()
        self.mode = "title"
        self.game = "solo"
        self.seats = []
        self.sparks = []
        self.menu_i = self.pause_i = self.over_i = 0
        self.t = 0.0
        self.hold = {}
        self.dig_round = 1
        self.name = [0, 0, 0]
        self.cursor = 0
        self.title_rain = [[random.randrange(CW), random.randrange(-CH, CH), random.randrange(1, 7), random.uniform(30, 80)]
                           for _ in range(26)]

    # ---- helpers ---------------------------------------------------------------------------------
    @property
    def volume(self):
        return self.store.settings["volume"] / 10.0

    def sfx(self, name):
        self.audio.play(name, self.volume)

    def go(self, mode):
        self.mode = mode
        self.controls.block = True
        self.hold = {}

    def quit(self):
        self.store.save()
        pygame.quit()
        sys.exit(0)

    def repeated(self, action, dt):
        """Menu direction: once on the press, then repeating while held."""
        if self.controls.any(action):
            self.hold[action] = 0.35
            return True
        if any(self.controls.held[p][action] for p in range(2)) and action in self.hold:
            self.hold[action] -= dt
            if self.hold[action] <= 0:
                self.hold[action] = 0.12
                return True
        return False

    # ---- starting games ----------------------------------------------------------------------------
    def start(self, game):
        s = self.store.settings
        colours = COLOUR_COUNTS[s["colours"]]
        seed = random.randrange(1 << 30)
        self.game = game
        self.sparks = []
        if game == "dig":
            self.dig_round = 1
            self.seats = [Seat(R.Board(colours, s["level"], "dig", seed, 1), 0, "PLAYER 1")]
        elif game == "solo":
            self.seats = [Seat(R.Board(colours, s["level"], seed=seed), 0, "PLAYER 1")]
        else:
            cpu = s["cpu"] if game == "cpu" else None
            self.seats = [Seat(R.Board(colours, s["level"], seed=seed), 0, "PLAYER 1"),
                          Seat(R.Board(colours, s["level"], seed=seed), 1,
                               "CPU " + CPU_LABELS[s["cpu"]] if game == "cpu" else "PLAYER 2", cpu)]
        self.go("play")
        self.sfx("select")

    def next_dig_round(self):
        old = self.seats[0].board
        self.dig_round += 1
        board = R.Board(old.colours, old.level, "dig", random.randrange(1 << 30), self.dig_round)
        board.score = old.score
        self.seats = [Seat(board, 0, "PLAYER 1")]
        self.sparks = []
        self.go("play")

    # ---- menus -----------------------------------------------------------------------------------------
    def menu_step(self, index, count, dt):
        if self.repeated("up", dt):
            self.sfx("menu")
            return (index - 1) % count
        if self.repeated("down", dt):
            self.sfx("menu")
            return (index + 1) % count
        return index

    def update_title(self, dt):
        c = self.controls
        s = self.store.settings
        self.menu_i = self.menu_step(self.menu_i, len(self.TITLE), dt)
        item = self.TITLE[self.menu_i]
        ok = c.any("a") or c.any("start")
        d = 1 if (self.repeated("right", dt) or ok) else -1 if (self.repeated("left", dt) or c.any("b")) else 0
        if ok and item in ("1 PLAYER", "VS COMPUTER", "2 PLAYERS", "DIG MODE"):
            self.start({"1 PLAYER": "solo", "VS COMPUTER": "cpu", "2 PLAYERS": "two", "DIG MODE": "dig"}[item])
        elif ok and item == "HIGH SCORES":
            self.sfx("select")
            self.go("scores")
        elif ok and item == "HOW TO PLAY":
            self.sfx("select")
            self.go("help")
        elif ok and item == "EXIT":
            self.quit()
        elif d:
            if item == "GEMS":
                s["colours"] = (s["colours"] + d) % 3
            elif item == "START LEVEL":
                s["level"] = (s["level"] - 1 + d) % 10 + 1
            elif item == "CPU SKILL":
                s["cpu"] = (s["cpu"] + d) % 3
            elif item == "MUSIC":
                s["music"] = not s["music"]
            elif item == "VOLUME":
                s["volume"] = (s["volume"] + d) % 11
            else:
                return
            self.sfx("menu")
            self.store.save()

    def update_back(self, dt):
        """High score and help screens."""
        if self.controls.any("a") or self.controls.any("b") or self.controls.any("start"):
            self.sfx("menu")
            self.go("title")

    def update_pause(self, dt):
        c = self.controls
        self.pause_i = self.menu_step(self.pause_i, len(self.PAUSE), dt)
        if c.any("start") or c.any("b"):
            self.go("play")
        elif c.any("a"):
            self.sfx("select")
            item = self.PAUSE[self.pause_i]
            if item == "RESUME":
                self.go("play")
            elif item == "RESTART":
                self.start(self.game)
            elif item == "MAIN MENU":
                self.go("title")
            else:
                self.quit()

    def update_over(self, dt):
        self.over_i = self.menu_step(self.over_i, 2, dt)
        if self.controls.any("a") or self.controls.any("start"):
            if self.over_i == 0:
                self.start(self.game)
            else:
                self.sfx("select")
                self.go("title")

    def update_name(self, dt):
        c = self.controls
        if self.repeated("up", dt):
            self.name[self.cursor] = (self.name[self.cursor] + 1) % len(LETTERS)
            self.sfx("menu")
        if self.repeated("down", dt):
            self.name[self.cursor] = (self.name[self.cursor] - 1) % len(LETTERS)
            self.sfx("menu")
        if c.any("b") or c.any("left"):
            self.cursor = max(0, self.cursor - 1)
        if c.any("a") or c.any("right") or c.any("start"):
            self.sfx("select")
            if self.cursor < 2:
                self.cursor += 1
            elif c.any("a") or c.any("start"):
                b = self.seats[0].board
                self.store.add_score("".join(LETTERS[i] for i in self.name), b.score, b.level)
                self.go("over")
                self.over_i = 0

    # ---- play --------------------------------------------------------------------------------------
    def drive_person(self, seat, dt):
        c, b = self.controls, seat.board
        # alone, either set of controls works
        slots = (0, 1) if self.game in ("solo", "dig", "cpu") else (seat.slot,)
        pressed = {a: any(c.pressed[p][a] for p in slots) for a in ACTIONS}
        held = {a: any(c.held[p][a] for p in slots) for a in ACTIONS}
        d = held["right"] - held["left"]
        if pressed["left"] or pressed["right"]:
            b.move(-1 if pressed["left"] else 1)
            seat.repeat = 0.17
        elif d:
            seat.repeat -= dt
            if seat.repeat <= 0:
                b.move(d)
                seat.repeat = 0.065
        if pressed["a"]:
            b.cycle(1)
        if pressed["b"]:
            b.cycle(-1)
        if pressed["up"] and not d:
            b.hard_drop()
        return held["down"] and not d

    def drive_cpu(self, seat, dt):
        b = seat.board
        if b.phase != "fall":
            return False
        think, delay, noise = CPU_SKILL[seat.cpu]
        if seat.plan_piece != b.pieces:
            seat.plan_piece = b.pieces
            seat.plan = R.plan(b, noise)
            seat.wait = think
        seat.wait -= dt
        if seat.wait > 0:
            return False
        col, gems = seat.plan
        s = b.stack
        if s.gems != gems:
            b.cycle(1)
        elif s.col != col:
            if not b.move(1 if col > s.col else -1):
                seat.plan = (s.col, gems)
        else:
            return True
        seat.wait = delay
        return False

    def update_play(self, dt):
        if self.controls.any("start"):
            self.pause_i = 0
            self.sfx("menu")
            self.go("pause")
            return
        for seat in self.seats:
            b = seat.board
            soft = self.drive_cpu(seat, dt) if seat.cpu is not None else self.drive_person(seat, dt)
            if b.phase == "flash" and b.timer - dt <= 0:
                self.burst_fx(seat)
            b.update(dt, soft)
            seat.popup = (seat.popup[0], max(0.0, seat.popup[1] - dt))
        for seat in self.seats:
            b = seat.board
            for e in b.events:
                if e == "match":
                    self.sfx("match%d" % min(6, b.chain))
                    if b.chain > 1:
                        seat.popup = ("CHAIN x%d" % b.chain, 1.2)
                elif seat.cpu is None or e in ("rise", "dead", "prism", "cleared"):
                    self.sfx(e)
            b.events.clear()
        if len(self.seats) == 2:
            for i, seat in enumerate(self.seats):
                other = self.seats[1 - i].board
                if seat.board.attack:
                    cancel = min(seat.board.attack, seat.board.incoming)
                    seat.board.incoming -= cancel
                    other.incoming += seat.board.attack - cancel
                    seat.board.attack = 0
        self.check_end()

    def check_end(self):
        boards = [s.board for s in self.seats]
        if self.game == "dig" and boards[0].phase == "over" and boards[0].cleared:
            self.store.dig_best = max(self.store.dig_best, self.dig_round)
            self.store.save()
            self.go("dug")
        elif any(b.dead for b in boards):
            self.over_i = 0
            self.sparks = []
            if self.game == "solo" and self.store.qualifies(boards[0].score):
                self.name, self.cursor = [0, 0, 0], 0
                self.go("name")
            else:
                self.go("over")

    def update_dug(self, dt):
        if self.controls.any("a") or self.controls.any("start"):
            self.next_dig_round()
        elif self.controls.any("b"):
            self.go("title")

    # ---- effects -----------------------------------------------------------------------------------------
    def well_pos(self, i):
        x = (CW - R.COLS * CELL) // 2 if len(self.seats) == 1 else (150, CW - 150 - R.COLS * CELL)[i]
        return x, (CH - R.ROWS * CELL) // 2

    def burst_fx(self, seat):
        x0, y0 = self.well_pos(self.seats.index(seat))
        for r, c in seat.board.flashing:
            v = seat.board.grid[r][c]
            colour = GEMS.get(v, ((255, 255, 255),))[0]
            cx, cy = x0 + c * CELL + CELL / 2, y0 + (r - R.HIDDEN) * CELL + CELL / 2
            for _ in range(7):
                a, sp = random.uniform(0, 6.28), random.uniform(50, 190)
                self.sparks.append([cx, cy, math.cos(a) * sp, math.sin(a) * sp - 40, random.uniform(.3, .65), colour])

    def update_sparks(self, dt):
        for p in self.sparks:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 300 * dt
            p[4] -= dt
        self.sparks = [p for p in self.sparks if p[4] > 0]

    # ---- drawing ----------------------------------------------------------------------------------------
    def box(self, c, rect, edge=CYAN, alpha=220):
        s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        s.fill((8, 4, 22, alpha))
        c.blit(s, rect[:2])
        pygame.draw.rect(c, edge, rect, 2)

    def draw_well(self, c, i, seat):
        b = seat.board
        x0, y0 = self.well_pos(i)
        w, h = R.COLS * CELL, R.ROWS * CELL
        edge = P_COLOURS[i]
        if b.height() >= R.ROWS - 3 and int(self.t * 5) % 2 and not b.dead:
            edge = (255, 70, 70)
        self.box(c, (x0 - 4, y0 - 4, w + 8, h + 8), edge, 190)
        for col in range(1, R.COLS):
            pygame.draw.line(c, (40, 30, 80), (x0 + col * CELL, y0), (x0 + col * CELL, y0 + h - 1))
        slide = max(0.0, b.timer / R.SETTLE_TIME) if b.phase == "settle" else 0.0
        blink = b.phase == "flash" and int(b.timer * 16) % 2 == 0
        for r in range(R.HIDDEN, R.H):
            for col in range(R.COLS):
                v = b.grid[r][col]
                if not v:
                    continue
                y = y0 + (r - R.HIDDEN) * CELL - b.moved.get((r, col), 0) * CELL * slide
                if (r, col) in b.flashing and blink:
                    pygame.draw.circle(c, WHITE, (x0 + col * CELL + CELL // 2, int(y) + CELL // 2), CELL // 2 - 3)
                else:
                    c.blit(self.art.gem(v, self.t), (x0 + col * CELL, y))
        if b.target:
            r, col = b.target
            rect = (x0 + col * CELL, y0 + (r - R.HIDDEN) * CELL, CELL, CELL)
            pygame.draw.rect(c, WHITE if int(self.t * 6) % 2 else YELLOW, rect, 3)
        s = b.stack
        if s:
            ghost = s.row
            while b.free(s.col, ghost + 1):
                ghost += 1
            for k in range(3):
                gr = ghost - 2 + k - R.HIDDEN
                if gr >= 0 and ghost - s.row > 2:
                    pygame.draw.rect(c, (110, 100, 170), (x0 + s.col * CELL + 5, y0 + gr * CELL + 5, CELL - 10, CELL - 10), 1)
            part = min(1.0, b.fall / b.fall_time()) if b.free(s.col, s.row + 1) else 0.0
            for k, v in enumerate(s.gems):
                y = y0 + (s.row - 2 + k - R.HIDDEN + part) * CELL
                if y > y0 - CELL:
                    clip = c.get_clip()
                    c.set_clip((x0, y0, w, h))
                    c.blit(self.art.gem(v, self.t), (x0 + s.col * CELL, y))
                    c.set_clip(clip)
        if b.incoming:
            n = min(b.incoming, 12)
            pygame.draw.rect(c, (255, 80, 80), (x0 - 14, y0 + h - n * CELL // 2, 8, n * CELL // 2))
        if seat.popup[1] > 0:
            self.art.text(c, seat.popup[0], 16, YELLOW, (x0 + w // 2, y0 + 120), "tc")

    def draw_panel(self, c, i, seat):
        b = seat.board
        if len(self.seats) == 1:
            x, width = 96, 200
        else:
            x, width = (8, 128) if i == 0 else (CW - 136, 128)
        cx = x + width // 2
        a = self.art
        a.text(c, seat.name, 8, P_COLOURS[i], (cx, 24), "tc")
        self.box(c, (cx - 30, 44, 60, 3 * CELL + 16), P_COLOURS[i])
        for k, v in enumerate(b.next):
            c.blit(a.gem(v, self.t), (cx - CELL // 2, 52 + k * CELL))
        a.text(c, "NEXT", 8, GREY, (cx, 182), "tc")
        rows = [("SCORE", str(b.score)), ("LEVEL", str(b.level)), ("GEMS", str(b.burst_count)), ("BEST CHAIN", str(b.best_chain))]
        if self.game == "dig":
            rows[2] = ("ROUND", str(self.dig_round))
        for k, (label, value) in enumerate(rows):
            a.text(c, label, 8, GREY, (cx, 214 + k * 52), "tc")
            a.text(c, value, 16, WHITE, (cx, 230 + k * 52), "tc")

    def draw_play(self, c):
        for i, seat in enumerate(self.seats):
            self.draw_well(c, i, seat)
            self.draw_panel(c, i, seat)
        a = self.art
        if len(self.seats) == 2:
            a.text(c, "VS", 32, YELLOW, (CW // 2, 240), "tc")
        else:
            x = 664
            if self.game == "dig":
                a.text(c, "DIG MODE", 16, YELLOW, (x + 100, 60), "tc")
                for k, line in enumerate(("BURST THE", "FLASHING GEM", "AT THE BOTTOM")):
                    a.text(c, line, 8, WHITE, (x + 100, 100 + k * 18), "tc")
                a.text(c, "BEST ROUND %d" % self.store.dig_best, 8, GREY, (x + 100, 170), "tc")
            else:
                a.text(c, "TOP SCORES", 16, YELLOW, (x + 100, 60), "tc")
                for k, (name, score, _) in enumerate(self.store.scores[:5]):
                    a.text(c, name, 8, WHITE, (x + 20, 100 + k * 22))
                    a.text(c, str(score), 8, WHITE, (x + 180, 100 + k * 22), "tr")
            for k, line in enumerate(("STICK: MOVE", "A / B: SHUFFLE", "DOWN: FASTER", "UP: DROP", "START: PAUSE")):
                a.text(c, line, 8, GREY, (x + 100, 380 + k * 20), "tc")
        for p in self.sparks:
            size = max(2, int(p[4] * 9))
            pygame.draw.rect(c, p[5], (p[0], p[1], size, size))

    def draw_title(self, c):
        a = self.art
        for gem in self.title_rain:
            c.blit(a.gems[gem[2]], (gem[0], gem[1]))
        for i, ch in enumerate("PRISM FALL"):
            colour = GEMS[i % 6 + 1][0]
            a.text(c, ch, 48, colour, (CW // 2 - 9 * 26 + i * 52, 28 + int(4 * math.sin(self.t * 3 + i * .6))), "tc")
        self.box(c, (260, 100, 440, 410))
        s = self.store.settings
        values = {"GEMS": COLOUR_LABELS[s["colours"]], "START LEVEL": str(s["level"]), "CPU SKILL": CPU_LABELS[s["cpu"]],
                  "MUSIC": "ON" if s["music"] else "OFF", "VOLUME": str(s["volume"])}
        for i, item in enumerate(self.TITLE):
            sel = i == self.menu_i
            colour = YELLOW if sel else (175, 180, 225)
            y = 115 + i * 32
            a.text(c, ("> " if sel else "  ") + item, 16, colour, (278, y))
            if item in values:
                a.text(c, values[item], 16, colour, (684, y), "tr")
        a.text(c, "A: SELECT    STICK: MOVE / CHANGE", 8, GREY, (CW // 2, 520), "tc")

    def draw_scores(self, c):
        a = self.art
        self.box(c, (220, 50, 520, 440))
        a.text(c, "HIGH SCORES", 32, YELLOW, (CW // 2, 74), "tc")
        if not self.store.scores:
            a.text(c, "NO SCORES YET", 16, WHITE, (CW // 2, 220), "tc")
        for i, (name, score, level) in enumerate(self.store.scores):
            y = 136 + i * 34
            a.text(c, "%d. %s" % (i + 1, name), 16, WHITE, (260, y))
            a.text(c, str(score), 16, CYAN, (590, y), "tr")
            a.text(c, "LV %d" % level, 8, GREY, (700, y + 4), "tr")
        a.text(c, "BEST DIG ROUND: %d" % self.store.dig_best, 16, MAGENTA, (CW // 2, 428), "tc")
        a.text(c, "PRESS A", 8, GREY, (CW // 2, 466), "tc")

    def draw_help(self, c):
        a = self.art
        self.box(c, (90, 30, 780, 480))
        a.text(c, "HOW TO PLAY", 32, YELLOW, (CW // 2, 52), "tc")
        lines = (("Gems fall in stacks of three.", WHITE),
                 ("Line up 3 or more of a kind: across, down or diagonal.", WHITE),
                 ("Gems above a burst fall. New lines make a CHAIN.", WHITE),
                 ("", WHITE),
                 ("STICK LEFT / RIGHT   move the stack", CYAN),
                 ("A or B               shuffle the three gems", CYAN),
                 ("STICK DOWN           fall faster", CYAN),
                 ("STICK UP             drop at once", CYAN),
                 ("START                pause", CYAN),
                 ("", WHITE),
                 ("The star stack bursts every gem of the colour it lands on.", MAGENTA),
                 ("VS: chains and big bursts push rows up under your rival.", WHITE),
                 ("DIG: burst the flashing gem buried at the bottom.", WHITE),
                 ("Keys: P1 WASD + F/G    P2 arrows + right Ctrl/Shift", GREY))
        for i, (line, colour) in enumerate(lines):
            a.text(c, line, 8, colour, (130, 112 + i * 26))
        a.text(c, "PRESS A", 8, GREY, (CW // 2, 486), "tc")

    def menu_box(self, c, title, items, index, sub=()):
        a = self.art
        height = 90 + len(sub) * 24 + len(items) * 40
        top = (CH - height) // 2
        self.box(c, (250, top, 460, height), YELLOW, 235)
        a.text(c, title, 32, YELLOW, (CW // 2, top + 22), "tc")
        for i, line in enumerate(sub):
            a.text(c, line, 16, WHITE, (CW // 2, top + 72 + i * 24), "tc")
        for i, item in enumerate(items):
            sel = i == index
            a.text(c, ("> " if sel else "  ") + item, 16, YELLOW if sel else (175, 180, 225),
                   (CW // 2, top + 82 + len(sub) * 24 + i * 40), "tc")

    def draw(self):
        c = self.screen
        c.blit(self.art.background, (0, 0))
        m = self.mode
        if m == "title":
            self.draw_title(c)
        elif m == "scores":
            self.draw_scores(c)
        elif m == "help":
            self.draw_help(c)
        else:
            self.draw_play(c)
            b = self.seats[0].board
            if m == "pause":
                self.menu_box(c, "PAUSED", self.PAUSE, self.pause_i)
            elif m == "dug":
                self.menu_box(c, "DUG OUT!", ["A: NEXT ROUND", "B: MAIN MENU"], 0, ("ROUND %d CLEARED" % self.dig_round,))
            elif m == "name":
                self.menu_box(c, "HIGH SCORE!", [], 0, (str(b.score), "ENTER YOUR INITIALS", "", ""))
                for i in range(3):
                    colour = YELLOW if i == self.cursor else WHITE
                    x = CW // 2 - 48 + i * 48
                    self.art.text(c, LETTERS[self.name[i]], 32, colour, (x, CH // 2 + 22), "tc")
                    if i == self.cursor:
                        pygame.draw.rect(c, YELLOW, (x - 16, CH // 2 + 60, 32, 4))
            elif m == "over":
                if len(self.seats) == 2:
                    dead = [s.board.dead for s in self.seats]
                    if all(dead):
                        title, sub = "DRAW", ()
                    else:
                        winner = self.seats[0 if dead[1] else 1]
                        title, sub = "WINNER!", (winner.name,)
                else:
                    title, sub = "GAME OVER", ("SCORE %d" % b.score,)
                self.menu_box(c, title, self.OVER, self.over_i, sub)
        pygame.display.flip()

    # ---- main loop ----------------------------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        self.controls.poll()
        if self.mode == "title":
            for gem in self.title_rain:
                gem[1] += gem[3] * dt
                if gem[1] > CH:
                    gem[0], gem[1] = random.randrange(CW), -CELL
        self.update_sparks(dt)
        getattr(self, "update_" + {"scores": "back", "help": "back"}.get(self.mode, self.mode))(dt)
        self.audio.music(self.store.settings["music"] and self.mode != "pause", self.volume)

    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(60) / 1000.0)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.quit()
                elif ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                    self.controls.scan()
                elif ev.type == pygame.WINDOWFOCUSLOST and self.mode == "play":
                    self.go("pause")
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
            with open(os.path.join(HERE, "prism_fall_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.store.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
