"""Menu bar, dialogs and the tabbed Settings window (all Windows 98 style, controller friendly)."""
import copy

import gfx
from gfx import BLACK, DKGRAY, GRAY, NAVY, WHITE, MAT_COLORS, CARD_BACKS
from engine import STYLES, STYLE_ORDER
import store

CX, CY = 480, 285            # where dialogs are centred

HELP_TEXT = """THE BASICS
Four players, two teams: you and your partner (across the table) against the two opponents. The first team to reach the target score (10 points normally) wins.

THE DECK
Only the 9, 10, J, Q, K and A of each suit are used - 24 cards. Everyone gets five. The next card is turned face up: the upcard.

CALLING TRUMP
Round 1: starting on the dealer's left, each player may "order up" the upcard's suit as trump, or pass. If someone does, the dealer picks the upcard up and discards a card.
Round 2: if everyone passed, each player may name any OTHER suit as trump, or pass. With "Stick the dealer" on, the dealer has to name one.
Going alone: the caller plays without their partner for a shot at 4 points.

THE BOWERS
The Jack of trump is the Right Bower, the highest card in the game. The other Jack of the same colour is the Left Bower, second highest - and it counts as trump, not as its printed suit.

PLAYING
The player on the dealer's left leads. You must follow the suit that was led if you can - by default the game does not stop you from reneging, so watch your hand (turn on Follow-suit assist in Settings > Rules for help). The highest trump wins the trick; if no trump was played, the highest card of the suit led wins.

SCORING
The team that called trump needs 3 of the 5 tricks.
  3 or 4 tricks: 1 point
  All 5 tricks (a sweep): 2 points
  A sweep while going alone: 4 points
If the callers win fewer than 3 tricks they are EUCHRED and the other team scores 2 points.

CONTROLS
D-pad or arrow keys: move      A or Enter: select
B or Esc: back                 Start or F10: open the menu bar
LB / RB (or PageUp / PageDown): switch tabs in Settings
Hold Select + Start for two seconds to leave Euchre and return to the arcade."""

ABOUT_TEXT = ("Euchre\nA Windows 98-style card game for the arcade.\n\n"
              "The computer players use the same bidding and card-play logic as the Euchre Lab, "
              "including the simulation-based Card Shark.\n\nMade with pygame.")


# ====================================================================== base
class Dialog:
    def input(self, act):
        pass

    def draw(self, g):
        pass


def _center(w, h):
    return (CX - w / 2, CY - h / 2, w, h)


def draw_icon(g, kind, x, y):
    if kind == "warn":
        pts = [(x + 16, y), (x + 33, y + 30), (x - 1, y + 30)]
        import pygame
        pygame.draw.polygon(g.display, (255, 224, 0), [g.px(*p) for p in pts])
        pygame.draw.polygon(g.display, BLACK, [g.px(*p) for p in pts], max(1, int(g.S)))
        g.text("!", x + 16, y + 22, BLACK, "mid", "mc")
    elif kind in ("info", "question"):
        import pygame
        c = g.px(x + 16, y + 16)
        pygame.draw.circle(g.display, (0, 0, 160), c, int(16 * g.S))
        pygame.draw.circle(g.display, WHITE, c, int(16 * g.S), max(1, int(g.S)))
        g.text("?" if kind == "question" else "i", x + 16, y + 16, WHITE, "big", "mc")
    elif kind == "card":
        g.mini_icon(x + 8, y + 6)
        g.suit_icon("H", x + 16, y + 14, 18, gfx.RED_SUIT)


# ====================================================================== message box
class MsgBox(Dialog):
    def __init__(self, app, title, text, buttons, default=0, cancel=None, icon=None, width=420):
        self.app, self.title, self.text = app, title, text
        self.buttons, self.sel, self.cancel, self.icon, self.width = buttons, default, cancel, icon, width

    def fire(self, i):
        self.app.close_dialog(self)
        cb = self.buttons[i][1]
        if cb:
            cb()

    def input(self, act):
        n = len(self.buttons)
        if act == "left":
            self.sel = (self.sel - 1) % n
        elif act == "right":
            self.sel = (self.sel + 1) % n
        elif act == "a":
            self.fire(self.sel)
        elif act in ("b", "esc") and self.cancel is not None:
            self.fire(self.cancel)

    def draw(self, g):
        iw = 48 if self.icon else 0
        lines = g.wrap(self.text, self.width - 44 - iw, "ui")
        lh = 19
        body = max(len(lines) * lh, 34 if self.icon else 0)
        h = 26 + 18 + body + 20 + 30 + 14
        client = g.dialog(_center(self.width, h), self.title)
        x, y = client[0], client[1]
        if self.icon:
            draw_icon(g, self.icon, x + 14, y + 18)
        for i, ln in enumerate(lines):
            g.text(ln, x + 16 + iw, y + 18 + i * lh, BLACK, "ui")
        bws = [max(92, int(g.text_w(l, "uib") + 30)) for l, _ in self.buttons]
        total = sum(bws) + 10 * (len(bws) - 1)
        bx = CX - total / 2
        by = y + 18 + body + 20
        for i, ((label, _), bw) in enumerate(zip(self.buttons, bws)):
            g.button((bx, by, bw, 30), label, focused=i == self.sel)
            bx += bw + 10


# ====================================================================== start screen
class MainMenu(Dialog):
    def __init__(self, app, resume=False):
        self.app = app
        self.items = ([("Resume Game", "resume")] if resume else []) + [
            ("New Game", "new"), ("Statistics", "stats"), ("Settings", "settings"),
            ("How to Play", "help"), ("Exit", "exit")]
        self.sel = 0
        self.resume = resume

    def input(self, act):
        n = len(self.items)
        if act == "up":
            self.sel = (self.sel - 1) % n
        elif act == "down":
            self.sel = (self.sel + 1) % n
        elif act == "a":
            key = self.items[self.sel][1]
            if key == "resume":
                self.app.close_dialog(self)
            else:
                self.app.main_menu_choice(key, self)
        elif act in ("b", "esc") and self.resume:
            self.app.close_dialog(self)

    def draw(self, g):
        w, h = 440, 150 + len(self.items) * 40 + 24
        client = g.dialog(_center(w, h), "Welcome to Euchre")
        x, y = client[0], client[1]
        g.hgrad((x + 4, y + 4, w - 20, 92), (0, 0, 96), (0, 96, 160))
        g.text("EUCHRE", x + 18, y + 12, WHITE, "huge")
        g.text("A trick-taking card game for four", x + 20, y + 62, (200, 220, 255), "ui")
        for i, s in enumerate("SHDC"):
            g.suit_icon(s, x + w - 30 - 4 - (3 - i) * 30, y + 50, 24, WHITE if False else (gfx.RED_SUIT if s in "HD" else (230, 230, 230)))
        by = y + 112
        for i, (label, _) in enumerate(self.items):
            g.button((CX - 130, by + i * 40, 260, 34), label, focused=i == self.sel)


# ====================================================================== scrolling text (help / about)
class TextDialog(Dialog):
    def __init__(self, app, title, text, width=620, height=440, icon=None):
        self.app, self.title, self.text, self.w, self.h, self.icon = app, title, text, width, height, icon
        self.scroll = 0
        self._lines = None
        self._maxscroll = 0

    def input(self, act):
        if act == "up":
            self.scroll = max(0, self.scroll - 1)
        elif act == "down":
            self.scroll = min(self._maxscroll, self.scroll + 1)
        elif act == "left":
            self.scroll = max(0, self.scroll - 8)
        elif act == "right":
            self.scroll = min(self._maxscroll, self.scroll + 8)
        elif act in ("a", "b", "esc"):
            self.app.close_dialog(self)

    def draw(self, g):
        client = g.dialog(_center(self.w, self.h), self.title)
        x, y, w, h = client
        view = (x + 8, y + 8, w - 16, h - 64)
        g.sunken(view, WHITE)
        lh = 19
        inner_w = view[2] - 30 - (52 if self.icon else 0)
        lines = g.wrap(self.text, inner_w, "ui")
        rows = int((view[3] - 10) // lh)
        self._maxscroll = max(0, len(lines) - rows)
        self.scroll = min(self.scroll, self._maxscroll)
        g.clip((view[0] + 2, view[1] + 2, view[2] - 4, view[3] - 4))
        tx = view[0] + 12 + (52 if self.icon else 0)
        if self.icon:
            draw_icon(g, self.icon, view[0] + 14, view[1] + 14)
        for i, ln in enumerate(lines[self.scroll:self.scroll + rows + 1]):
            bold = ln.isupper() and len(ln) > 3
            g.text(ln, tx, view[1] + 6 + i * lh, NAVY if bold else BLACK, "uib" if bold else "ui")
        g.clip(None)
        if self._maxscroll:                                      # scrollbar
            sx = view[0] + view[2] - 17
            g.bevel((sx, view[1] + 2, 15, view[3] - 4), True, (223, 223, 223))
            th = max(24, (view[3] - 8) * rows / len(lines))
            ty = view[1] + 4 + (view[3] - 8 - th) * self.scroll / self._maxscroll
            g.bevel((sx, ty, 15, th), True, GRAY)
        g.button((CX - 50, y + h - 46, 100, 30), "Close", focused=True)
        if self._maxscroll:
            g.text("Up/Down: scroll", x + 12, y + h - 31, DKGRAY, "small", "ml")


# ====================================================================== statistics
class StatsDialog(Dialog):
    def __init__(self, app):
        self.app, self.sel = app, 0

    def input(self, act):
        if act in ("left", "right"):
            self.sel = 1 - self.sel
        elif act == "a":
            if self.sel == 0:
                self.app.close_dialog(self)
            else:
                self.app.confirm_reset_stats()
        elif act in ("b", "esc"):
            self.app.close_dialog(self)

    def draw(self, g):
        st = self.app.stats
        pct = lambda a, b: f"{100 * a // b}%" if b else "-"
        rows = [
            ("Games played", st["games"]),
            ("Games won", f'{st["wins"]}   ({pct(st["wins"], st["games"])})'),
            ("Hands played", st["hands"]),
            ("Hands won", f'{st["hands_won"]}   ({pct(st["hands_won"], st["hands"])})'),
            ("Opponents euchred", st["euchres_scored"]),
            ("Your team euchred", st["euchred"]),
            ("Sweeps (all 5 tricks)", st["sweeps"]),
            ("Loners attempted by your team", st["loners"]),
            ("Loners made", st["loners_made"]),
            ("Reneges", st["reneges"]),
        ]
        w, h = 460, 70 + len(rows) * 26 + 70
        client = g.dialog(_center(w, h), "Statistics")
        x, y = client[0], client[1]
        g.sunken((x + 10, y + 10, w - 32, len(rows) * 26 + 12), WHITE)
        for i, (k, v) in enumerate(rows):
            g.text(k, x + 24, y + 24 + i * 26, BLACK, "ui")
            g.text(str(v), x + w - 44, y + 24 + i * 26, NAVY, "uib", "tr")
        by = y + len(rows) * 26 + 34
        g.button((CX - 150, by, 140, 30), "Close", focused=self.sel == 0)
        g.button((CX + 10, by, 140, 30), "Reset...", focused=self.sel == 1)


# ====================================================================== menu bar
MENUS = [
    ("File", [("New Game", "new"), ("Main Menu...", "main"), ("Statistics...", "stats"), None, ("Exit", "exit")]),
    ("Settings", [("Table && Cards...", ("settings", 0)), ("Players...", ("settings", 1)),
                  ("Rules...", ("settings", 2)), ("Options...", ("settings", 3))]),
    ("Help", [("How to Play", "help"), ("About Euchre", "about")]),
]
MENU_Y, MENU_H = 22, 22


class MenuBar:
    def __init__(self):
        self.open = False
        self.top = 0
        self.item = 0

    def show(self, top=0):
        self.open, self.top = True, top
        self.item = self._first(top)

    def _first(self, top):
        return next(i for i, it in enumerate(MENUS[top][1]) if it)

    def _move(self, d):
        items = MENUS[self.top][1]
        i = self.item
        while True:
            i = (i + d) % len(items)
            if items[i]:
                self.item = i
                return

    def input(self, app, act):
        if act in ("menu", "b", "esc"):
            self.open = False
        elif act == "up":
            self._move(-1)
        elif act == "down":
            self._move(1)
        elif act == "left":
            self.top = (self.top - 1) % len(MENUS)
            self.item = self._first(self.top)
        elif act == "right":
            self.top = (self.top + 1) % len(MENUS)
            self.item = self._first(self.top)
        elif act == "a":
            key = MENUS[self.top][1][self.item][1]
            self.open = False
            app.menu_action(key)

    def _xs(self, g):
        xs, x = [], 4
        for name, _ in MENUS:
            w = g.text_w(name.replace("&&", "&"), "ui") + 22
            xs.append((x, w))
            x += w
        return xs

    def draw(self, g):
        g.rect(GRAY, (0, MENU_Y, gfx.W, MENU_H))
        g.rect(WHITE, (0, MENU_Y + MENU_H - 2, gfx.W, 1))
        g.rect(DKGRAY, (0, MENU_Y + MENU_H - 1, gfx.W, 1))
        xs = self._xs(g)
        for i, (name, items) in enumerate(MENUS):
            x, w = xs[i]
            active = self.open and i == self.top
            if active:
                g.rect(NAVY, (x, MENU_Y + 1, w, MENU_H - 3))
            g.text(name, x + w / 2, MENU_Y + MENU_H / 2 - 1, WHITE if active else BLACK, "ui", "mc")
        if self.open:
            items = MENUS[self.top][1]
            x = xs[self.top][0]
            labels = [it[0].replace("&&", "&") for it in items if it]
            w = max(g.text_w(l, "ui") for l in labels) + 60
            ih = 24
            h = sum(ih if it else 8 for it in items) + 6
            y0 = MENU_Y + MENU_H - 1
            g.rect(BLACK, (x + 3, y0 + 3, w, h))
            g.bevel((x, y0, w, h), True, GRAY)
            yy = y0 + 3
            for i, it in enumerate(items):
                if it is None:
                    g.rect(DKGRAY, (x + 4, yy + 3, w - 8, 1))
                    g.rect(WHITE, (x + 4, yy + 4, w - 8, 1))
                    yy += 8
                    continue
                sel = i == self.item
                if sel:
                    g.rect(NAVY, (x + 3, yy, w - 6, ih))
                g.text(it[0].replace("&&", "&"), x + 26, yy + ih / 2, WHITE if sel else BLACK, "ui", "ml")
                yy += ih


# ====================================================================== settings (property sheet)
CHARSET = " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-'."
SPEEDS = ["Slow", "Normal", "Fast"]
POINTS = [5, 7, 10]
SEAT_LABEL = {0: "Your name", 1: "West (left)", 2: "Partner (North)", 3: "East (right)"}


class SettingsDialog(Dialog):
    TABS = ["Table", "Players", "Rules", "Options"]

    def __init__(self, app, tab=0):
        self.app = app
        self.snapshot = copy.deepcopy(app.settings)
        self.tab = tab
        self.zone = "rows"
        self.row = 0
        self.btn = 0
        self.edit = None

    # ---- row definitions
    def rows(self):
        a, s = self.app, self.app.settings

        def cycle(key, n):
            def f(d):
                s[key] = (s[key] + d) % n
            return f

        def opt(key, options):
            def f(d):
                s[key] = options[(options.index(s[key]) + d) % len(options)]
            return f

        def style(seat):
            def f(d):
                cur = STYLE_ORDER.index(s["styles"][seat]) if s["styles"][seat] in STYLE_ORDER else 2
                s["styles"][seat] = STYLE_ORDER[(cur + d) % len(STYLE_ORDER)]
            return f

        def name(seat):
            return dict(kind="text", label=SEAT_LABEL[seat], get=lambda: s["names"][seat],
                        set=lambda v: s["names"].__setitem__(seat, v or store.DEFAULT_SETTINGS["names"][seat]))

        def sty(seat, label):
            return dict(kind="choice", label=label, value=lambda: STYLES[s["styles"][seat]]["label"], change=style(seat), style_seat=seat)

        def chk(label, key):
            return dict(kind="check", label=label, get=lambda: s[key], set=lambda v: s.__setitem__(key, v))

        if self.tab == 0:
            return [
                dict(kind="choice", label="Table color", value=lambda: MAT_COLORS[s["mat"]][0], change=cycle("mat", len(MAT_COLORS))),
                dict(kind="choice", label="Card back", value=lambda: CARD_BACKS[s["back"]], change=cycle("back", len(CARD_BACKS))),
            ]
        if self.tab == 1:
            return [name(0), name(2), sty(2, "Partner's style"), name(1), sty(1, "West's style"), name(3), sty(3, "East's style")]
        if self.tab == 2:
            return [
                dict(kind="choice", label="Points to win", value=lambda: str(s["points"]), change=opt("points", POINTS)),
                chk("Stick the dealer", "stick"),
                chk("Allow going alone", "alone"),
                dict(kind="choice", label="Game speed", value=lambda: SPEEDS[s["speed"]], change=cycle("speed", 3)),
                chk("Follow-suit assist", "assist"),
            ]
        return [
            chk("Sound effects", "sound"),
            chk("Fullscreen", "fullscreen"),
            dict(kind="action", label="Reset statistics...", run=a.confirm_reset_stats),
            dict(kind="action", label="Restore default settings...", run=self.confirm_defaults),
        ]

    def confirm_defaults(self):
        def go():
            self.app.settings.clear()
            self.app.settings.update(copy.deepcopy(store.DEFAULT_SETTINGS))
        self.app.push(MsgBox(self.app, "Restore Defaults", "Put every setting back the way it was when the game was installed?",
                             [("Yes", go), ("No", None)], default=1, cancel=1, icon="question"))

    # ---- finishing
    def ok(self):
        self.app.close_dialog(self)
        self.app.apply_settings(self.snapshot)

    def cancel(self):
        self.app.settings.clear()
        self.app.settings.update(self.snapshot)
        self.app.close_dialog(self)

    # ---- input
    def input(self, act):
        if self.edit:
            return self.input_edit(act)
        if act in ("prev", "next"):
            self.tab = (self.tab + (1 if act == "next" else -1)) % len(self.TABS)
            self.row = 0
            return
        rows = self.rows()
        if act in ("b", "esc"):
            return self.cancel()
        if self.zone == "tabs":
            if act == "left":
                self.tab = (self.tab - 1) % len(self.TABS)
            elif act == "right":
                self.tab = (self.tab + 1) % len(self.TABS)
            elif act in ("down", "a"):
                self.zone, self.row = "rows", 0
        elif self.zone == "rows":
            r = rows[min(self.row, len(rows) - 1)]
            if act == "up":
                if self.row == 0:
                    self.zone = "tabs"
                else:
                    self.row -= 1
            elif act == "down":
                if self.row >= len(rows) - 1:
                    self.zone, self.btn = "buttons", 0
                else:
                    self.row += 1
            elif act in ("left", "right"):
                d = 1 if act == "right" else -1
                if r["kind"] == "choice":
                    r["change"](d)
                elif r["kind"] == "check":
                    r["set"](not r["get"]())
            elif act == "a":
                if r["kind"] == "choice":
                    r["change"](1)
                elif r["kind"] == "check":
                    r["set"](not r["get"]())
                elif r["kind"] == "text":
                    buf = list(r["get"]())
                    self.edit = dict(row=r, buf=buf, pos=max(0, len(buf) - 1) if buf else 0)
                    self.app.input.text_mode = True
                elif r["kind"] == "action":
                    r["run"]()
        else:
            if act in ("left", "right"):
                self.btn = 1 - self.btn
            elif act == "up":
                self.zone, self.row = "rows", len(rows) - 1
            elif act == "a":
                self.ok() if self.btn == 0 else self.cancel()

    def input_edit(self, act):
        e = self.edit
        buf, pos = e["buf"], e["pos"]
        if act.startswith("char:"):
            if len(buf) < 12:
                buf.insert(pos, act[5:])
                e["pos"] = pos + 1
        elif act == "x":                                         # delete
            if pos > 0:
                del buf[pos - 1]
                e["pos"] = pos - 1
        elif act == "left":
            e["pos"] = max(0, pos - 1)
        elif act == "right":
            if pos >= len(buf):
                if len(buf) < 12:
                    prev = buf[-1] if buf else " "
                    buf.append("a" if prev.isalpha() else "A")
                    e["pos"] = len(buf) - 1
            else:
                e["pos"] = pos + 1
        elif act in ("up", "down"):
            if pos >= len(buf):
                buf.append("A")
            ch = buf[e["pos"]] if e["pos"] < len(buf) else "A"
            i = CHARSET.index(ch) if ch in CHARSET else 0
            buf[min(e["pos"], len(buf) - 1)] = CHARSET[(i + (1 if act == "up" else -1)) % len(CHARSET)]
        elif act == "a":
            e["row"]["set"]("".join(buf).strip())
            self.edit = None
            self.app.input.text_mode = False
        elif act in ("b", "esc"):
            self.edit = None
            self.app.input.text_mode = False

    # ---- drawing
    def draw(self, g):
        w, h = 600, 430
        x0, y0, _, _ = _center(w, h)
        g.dialog((x0, y0, w, h), "Euchre Options")
        ty = y0 + 34
        py = g.tabs((x0 + 14, ty, w - 28, 24), self.TABS, self.tab, self.zone == "tabs")
        page = (x0 + 14, py, w - 28, 276)
        g.bevel(page, True, GRAY)
        rows = self.rows()
        rh = 30
        for i, r in enumerate(rows):
            yy = py + 14 + i * rh
            focus = self.zone == "rows" and i == self.row
            if focus:
                g.rect(NAVY, (page[0] + 8, yy - 3, page[2] - 16, rh - 2))
            g.text(r["label"], page[0] + 22, yy + 11, WHITE if focus else BLACK, "ui", "ml")
            cx = page[0] + 260
            if r["kind"] == "choice":
                g.sunken((cx, yy, 250, 24))
                g.text(r["value"](), cx + 125, yy + 12, BLACK, "uib", "mc")
                g.arrow(cx - 12, yy + 12, "l", 6, WHITE if focus else BLACK)
                g.arrow(cx + 262, yy + 12, "r", 6, WHITE if focus else BLACK)
            elif r["kind"] == "check":
                g.checkbox(cx, yy + 4, r["get"](), False)
                g.text("On" if r["get"]() else "Off", cx + 24, yy + 12, WHITE if focus else BLACK, "ui", "ml")
            elif r["kind"] == "text":
                g.sunken((cx, yy, 250, 24))
                if self.edit and self.edit["row"]["label"] == r["label"]:
                    self.draw_edit(g, cx, yy)
                else:
                    g.text(r["get"](), cx + 8, yy + 12, BLACK, "ui", "ml")
                    if focus:
                        g.text("A: edit", cx + 262, yy + 12, WHITE, "small", "ml")
            else:
                g.text("(press A)", cx, yy + 12, WHITE if focus else DKGRAY, "ui", "ml")

        # tab-specific extras
        extra_y = py + 14 + len(rows) * rh + 8
        if self.tab == 0:
            s = self.app.settings
            g.text("Preview", page[0] + 22, extra_y + 2, BLACK, "uib", "tl")
            pv = (page[0] + 22, extra_y + 22, 300, 120)
            g.sunken(pv, MAT_COLORS[s["mat"]][1])
            g.clip((pv[0] + 2, pv[1] + 2, pv[2] - 4, pv[3] - 4))
            from engine import Card
            for k, c in enumerate([Card("J", "H"), Card("A", "S"), Card("10", "D")]):
                g.blit(g.card_face(c, 56, 78), pv[0] + 24 + k * 44, pv[1] + 20)
            g.blit(g.card_back(s["back"], 56, 78), pv[0] + 220, pv[1] + 20)
            g.clip(None)
        elif self.tab == 1:
            r = rows[min(self.row, len(rows) - 1)] if self.zone == "rows" else None
            if r and r.get("style_seat"):
                st = STYLES[self.app.settings["styles"][r["style_seat"]]]
                for i, ln in enumerate(g.wrap(f'{st["label"]}: {st["desc"]}', page[2] - 44, "ui")):
                    g.text(ln, page[0] + 22, extra_y + i * 19, BLACK, "ui")
        elif self.tab == 2:
            g.text("Changes apply from the next hand.", page[0] + 22, extra_y + 4, DKGRAY, "ui")

        by = y0 + h - 48
        g.button((x0 + w - 14 - 200, by, 94, 30), "OK", focused=self.zone == "buttons" and self.btn == 0)
        g.button((x0 + w - 14 - 100, by, 94, 30), "Cancel", focused=self.zone == "buttons" and self.btn == 1)
        hint = ("Up/Down: letter   Left/Right: move   X: delete   A: done" if self.edit
                else "Up/Down: choose   Left/Right: change   LB/RB: tabs   B: cancel")
        g.text(hint, x0 + 16, by + 15, DKGRAY, "small", "ml")

    def draw_edit(self, g, cx, yy):
        e = self.edit
        x = cx + 8
        for i in range(len(e["buf"]) + 1):
            ch = e["buf"][i] if i < len(e["buf"]) else " "
            cw = max(g.text_w(ch if ch != " " else "n", "uib"), 9)
            if i == e["pos"]:
                g.rect(NAVY, (x - 1, yy + 3, cw + 2, 18))
                g.text(ch, x, yy + 12, WHITE, "uib", "ml")
            else:
                g.text(ch, x, yy + 12, BLACK, "uib", "ml")
            x += cw + 1
