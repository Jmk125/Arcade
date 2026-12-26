"""Hidden test menu: jump to any level, planet and set of missions.

Open it on the title screen with: up, down, left, right, right, left, down, up.
A test run saves nothing - no high score, planet history or discoveries."""
import pygame as pg

import game as G
import operations
import station

CODE = ["up", "down", "left", "right", "right", "left", "down", "up"]
MAX_PICKS = 8
RANDOM = "RANDOM"
PLANETS = [RANDOM, station.NAME] + [t["name"] for t in G.THEMES]
ROWS = ["START", "LEVEL", "PLANET", "MISSIONS", "SECRET BOSS", "INVINCIBLE", "CLEAR MISSIONS", "BACK"]
# field jobs, then bosses, then terminal puzzles
FIELD = sorted((k for k in G.OBJ_CLASS if k not in G.PUZZLES and k not in G.BOSSES), key=lambda k: G.OBJ_LABEL[k])
PUZZLES = sorted((k for k in G.OBJ_CLASS if k in G.PUZZLES), key=lambda k: G.OBJ_LABEL[k])
KINDS = FIELD + list(G.BOSSES) + PUZZLES
NAMES = dict(G.OBJ_LABEL, logistics="LOGISTICS", triangulate="TRIANGULATE")   # two pairs share a label
COLS = 6
PER_COL = -(-len(KINDS) // COLS)

BG, INK, WHITE, GREY = (10, 12, 30), (4, 5, 14), (240, 246, 255), (130, 142, 172)
GOLD, CYAN, RED, GREEN = (255, 214, 90), (80, 230, 255), (255, 100, 90), (110, 245, 140)


class Menu:
    def __init__(self):
        self.level = 3
        self.planet = 0
        self.picks = []
        self.secret = False
        self.god = False
        self.row = 0
        self.cursor = 0
        self.typed = []

    def code(self, action):
        """Feed title-screen presses; True once the whole code has been entered."""
        self.typed = (self.typed + [action])[-len(CODE):]
        if self.typed != CODE:
            return False
        self.typed = []
        self.row = 0
        return True

    def plan(self):
        planet = PLANETS[self.planet]
        if planet == RANDOM:
            # A job that belongs to one planet takes you there.
            home = {kind: name for name, kind in operations.LOCAL.items()}
            planet = next((home[k] for k in self.picks if k in home), RANDOM)
        return dict(level=self.level, planet=None if planet == RANDOM else planet,
                    missions=list(self.picks), secret=self.secret, god=self.god)

    # ---- input: returns "start", "back" or None ------------------------------------------------------------
    def nav(self, a):
        if a == "back":
            return "back"
        if a in ("up", "down"):
            self.row = (self.row + (1 if a == "down" else -1)) % len(ROWS)
            return None
        row = ROWS[self.row]
        step = -1 if a == "left" else 1
        if row == "LEVEL":
            self.level = (self.level - 1 + step) % 30 + 1
        elif row == "PLANET":
            self.planet = (self.planet + step) % len(PLANETS)
        elif row == "SECRET BOSS":
            self.secret = not self.secret
        elif row == "INVINCIBLE":
            self.god = not self.god
        elif a == "ok":
            if row == "MISSIONS":
                return "pick"
            if row == "CLEAR MISSIONS":
                self.picks = []
            else:
                return "start" if row == "START" else "back"
        return None

    def nav_pick(self, a):
        """The mission grid. Back returns to the settings."""
        n = len(KINDS)
        if a == "back":
            return "back"
        if a == "up":
            self.cursor = (self.cursor - 1) % n
        elif a == "down":
            self.cursor = (self.cursor + 1) % n
        elif a in ("left", "right"):
            col, row = divmod(self.cursor, PER_COL)
            col = (col + (1 if a == "right" else -1)) % COLS
            self.cursor = min(n - 1, col * PER_COL + row)
        elif a == "ok":
            kind = KINDS[self.cursor]
            if kind in self.picks:
                self.picks.remove(kind)
            elif len(self.picks) < MAX_PICKS:
                self.picks.append(kind)
        return None

    # ---- drawing -----------------------------------------------------------------------------------------
    def chosen(self):
        return ", ".join(NAMES[k] for k in self.picks) or "NORMAL MIX"

    def draw(self, c, fonts):
        c.fill(BG)
        fonts.text(c, "DEBUG MENU", 24, GOLD, (480, 30), "mc")
        fonts.text(c, "TEST RUNS SAVE NOTHING", 8, GREY, (480, 62), "mc")
        values = {"LEVEL": str(self.level), "PLANET": PLANETS[self.planet],
                  "MISSIONS": "%d PICKED" % len(self.picks) if self.picks else "NORMAL MIX",
                  "SECRET BOSS": "FORCE" if self.secret else "NORMAL", "INVINCIBLE": "ON" if self.god else "OFF"}
        for i, row in enumerate(ROWS):
            y = 104 + i * 40
            on = i == self.row
            if on:
                c.fill(GOLD, (200, y - 16, 560, 32))
            fonts.text(c, row, 16, INK if on else WHITE, (220, y), "ml", shadow=False)
            if row in values:
                fonts.text(c, values[row], 12, INK if on else CYAN, (740, y - 6), "tr", shadow=False)
        if PLANETS[self.planet] == station.NAME:
            fonts.text(c, "THE STATION RUNS ITS OWN MELTDOWN MISSION", 8, RED, (480, 440), "mc")
        else:
            line = self.chosen()
            fonts.text(c, line[:90], 8, GREY, (480, 440), "mc")
            fonts.text(c, line[90:180], 8, GREY, (480, 454), "mc")
        fonts.text(c, "UP / DOWN  MOVE     LEFT / RIGHT  CHANGE     A / ENTER  SELECT     B / ESC  BACK",
                   8, GREY, (480, 516), "mc")

    def draw_pick(self, c, fonts):
        c.fill(BG)
        fonts.text(c, "PICK UP TO %d MISSIONS   (%d)" % (MAX_PICKS, len(self.picks)), 12, GOLD, (480, 16), "mc")
        for i, kind in enumerate(KINDS):
            col, row = divmod(i, PER_COL)
            x, y = 8 + col * 158, 34 + row * (468 // PER_COL)
            on = i == self.cursor
            picked = kind in self.picks
            if on:
                c.fill(GOLD, (x, y - 2, 154, 16))
            color = INK if on else GREEN if picked else RED if kind in G.BOSSES else CYAN if kind in G.PUZZLES else WHITE
            if picked:
                c.fill(INK if on else GREEN, (x + 3, y + 2, 7, 7))
            fonts.text(c, NAMES[kind], 8, color, (x + 14, y + 2), "tl", shadow=False)
        fonts.text(c, "WHITE: FIELD JOBS    RED: BOSSES    BLUE: PUZZLES    A / ENTER  PICK    B / ESC  DONE",
                   8, GREY, (480, 524), "mc")
