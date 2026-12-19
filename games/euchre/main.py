#!/usr/bin/env python3
"""
Euchre - a Windows 98-style Euchre game for the arcade launcher.

  python main.py              fullscreen (the way the arcade runs it)
  python main.py --windowed   in a resizable window (handy on a PC)

Controls: D-pad/arrows move, A/Enter selects, B/Esc goes back, Start/F10 opens the menu bar.
"""
import array
import math
import os
import random
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame

import gfx
import store
import ui
from engine import (SEAT_POS, STYLES, SUIT_NAME, bot_bid_r1, bot_bid_r2, best_discard, choose_card, legal_moves,
                    score_hand, shuffled_deck, sort_hand, trick_winner)
from gfx import BLACK, DKGRAY, GRAY, MAT_COLORS, NAVY, WHITE, CARD_H, CARD_W

CX_MAT, CY_MAT = 480, 272
TRICK_SLOT = {0: (CX_MAT - 33, CY_MAT + 4), 1: (CX_MAT - 105, CY_MAT - 44), 2: (CX_MAT - 33, CY_MAT - 98), 3: (CX_MAT + 39, CY_MAT - 44)}
UPCARD_POS = (CX_MAT - 33, 192)
PLATE_W, PLATE_H = 178, 40
PLATE_POS = {0: (20, 464), 1: (20, 374), 2: (566, 56), 3: (gfx.W - 20 - PLATE_W, 374)}
BOT_DELAY = [1.3, 0.85, 0.45]
TRICK_HOLD = [1.7, 1.15, 0.6]
STATUS_Y = 516


# ====================================================================== sound
class Sound:
    def __init__(self, app):
        self.app, self.s = app, {}
        try:
            pygame.mixer.init(22050, -16, 1, 512)
            self.s = {
                "click": self.tone([1100], 22, 0.10),
                "play": self.tone([520, 380], 70, 0.18),
                "deal": self.tone([300, 360, 300, 360, 300, 360], 150, 0.12),
                "pass": self.tone([330, 262], 110, 0.14),
                "call": self.tone([523, 659, 784], 220, 0.18),
                "trick": self.tone([660, 880], 110, 0.16),
                "win": self.tone([523, 659, 784, 1047, 784, 1047], 650, 0.2),
                "lose": self.tone([392, 330, 262, 196], 650, 0.2),
                "euchre": self.tone([392, 311, 247], 420, 0.2),
            }
        except pygame.error:
            pass

    @staticmethod
    def tone(freqs, ms, vol):
        rate = 22050
        n = int(rate * ms / 1000)
        buf = array.array("h")
        for i in range(n):
            f = freqs[min(len(freqs) - 1, i * len(freqs) // n)]
            seg = n / len(freqs)
            env = min(1.0, (i % seg) / 120.0) * (1 - (i % seg) / seg * 0.6)
            buf.append(int(math.sin(2 * math.pi * f * i / rate) * vol * env * 32767))
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def play(self, name):
        if self.app.settings.get("sound") and name in self.s:
            self.s[name].play()


# ====================================================================== input
class Input:
    DIRS = {pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right"}

    def __init__(self):
        self.joys = {}
        self.axis = {}
        self.text_mode = False
        self.held = None
        self.held_since = self.last_rep = 0

    def _add(self, index):
        try:
            j = pygame.joystick.Joystick(index)
            self.joys[j.get_instance_id()] = j
        except pygame.error:
            pass

    def start(self):
        for i in range(pygame.joystick.get_count()):
            self._add(i)

    def _hold(self, act):
        self.held, self.held_since, self.last_rep = act, time.time(), time.time()

    def poll(self):
        acts = []
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                acts.append("quit")
            elif e.type == pygame.KEYDOWN:
                k = e.key
                if k in self.DIRS:
                    acts.append(self.DIRS[k])
                elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    acts.append("a")
                elif k == pygame.K_SPACE:
                    acts.append("char: " if self.text_mode else "a")
                elif k == pygame.K_ESCAPE:
                    acts.append("esc")
                elif k == pygame.K_F10:
                    acts.append("menu")
                elif k == pygame.K_F11:
                    acts.append("fullscreen")
                elif k in (pygame.K_BACKSPACE, pygame.K_DELETE):
                    acts.append("x")
                elif k == pygame.K_PAGEUP:
                    acts.append("prev")
                elif k == pygame.K_PAGEDOWN:
                    acts.append("next")
                elif self.text_mode and e.unicode and e.unicode.isprintable():
                    acts.append("char:" + e.unicode)
            elif e.type == pygame.JOYDEVICEADDED:
                self._add(e.device_index)
            elif e.type == pygame.JOYDEVICEREMOVED:
                self.joys.pop(e.instance_id, None)
            elif e.type == pygame.JOYHATMOTION:
                x, y = e.value
                act = "up" if y == 1 else "down" if y == -1 else "left" if x == -1 else "right" if x == 1 else None
                if act:
                    acts.append(act)
                    self._hold(act)
                else:
                    self.held = None
            elif e.type == pygame.JOYAXISMOTION and e.axis in (0, 1):
                key = (e.instance_id, e.axis)
                prev = self.axis.get(key, 0)
                cur = -1 if e.value < -0.6 else 1 if e.value > 0.6 else 0
                self.axis[key] = cur
                if cur != prev:
                    if cur:
                        act = ("up" if cur < 0 else "down") if e.axis == 1 else ("left" if cur < 0 else "right")
                        acts.append(act)
                        self._hold(act)
                    else:
                        self.held = None
            elif e.type == pygame.JOYBUTTONDOWN:
                b = e.button
                if b == 0:
                    acts.append("a")
                elif b == 1:
                    acts.append("b")
                elif b == 2:
                    acts.append("x")
                elif b == 4:
                    acts.append("prev")
                elif b == 5:
                    acts.append("next")
                elif b == 7:
                    acts.append("menu")
                elif 11 <= b <= 14:                       # pads that report the D-pad as buttons
                    acts.append(["up", "down", "left", "right"][b - 11])
        if self.held and time.time() - self.held_since > 0.4 and time.time() - self.last_rep > 0.1:
            self.last_rep = time.time()
            acts.append(self.held)
        return acts


# ====================================================================== match state
class Match:
    def __init__(self, target):
        self.target = target
        self.score = [0, 0]
        self.dealer = random.randrange(4)
        self.deal_no = 0
        self.reset_hand()

    def reset_hand(self):
        self.hands = [[], [], [], []]
        self.upcard = None
        self.phase = "deal"            # deal bid1 bid2 discard play trick_wait sweep hand_done
        self.turn = 0
        self.trump = self.maker = self.sitter = None
        self.alone = False
        self.round = 0
        self.trick = []                # [(seat, card)]
        self.tricks = [0, 0]
        self.trick_no = 0
        self.leader = 0
        self.anim = {}                 # seat -> (start time, (x, y) start)
        self.sweep = None              # (winner, start time)
        self.bubbles = {}              # seat -> (text, until)


# ====================================================================== the application
class App:
    def __init__(self, windowed=False, size=(1280, 720)):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Euchre")
        pygame.mouse.set_visible(False)
        pygame.key.set_repeat(380, 90)
        self.settings, self.stats = store.load()
        self.g = gfx.Gfx()
        self.force_windowed = windowed
        self.g.open(not windowed and self.settings["fullscreen"], size)
        self.input = Input()
        self.input.start()
        self.sound = Sound(self)
        self.menu = ui.MenuBar()
        self.dialogs = []
        self.match = None
        self.msg = "Welcome to Euchre."
        self.t_next = 0.0
        self.cursor = 0
        self.bid_idx = 0
        self.bid_alone = False
        self.ai_job = None
        self.running = True
        self.result_shown = False
        self.push(ui.MainMenu(self))

    # ---- helpers ---------------------------------------------------------
    def name(self, seat):
        return self.settings["names"][seat]

    def style(self, seat):
        st = self.settings["styles"][seat]
        return st if st in STYLES else "analyst"

    def team_name(self, team):
        n = self.settings["names"]
        return f"{n[0]} & {n[2]}" if team == 0 else f"{n[1]} & {n[3]}"

    def snd(self, name):
        self.sound.play(name)

    def bubble(self, seat, text, secs=1.6):
        if self.match:
            self.match.bubbles[seat] = (text, time.time() + secs)

    @property
    def speed(self):
        return self.settings["speed"]

    def push(self, d):
        self.dialogs.append(d)

    def close_dialog(self, d):
        if d in self.dialogs:
            self.dialogs.remove(d)
        self.input.text_mode = False

    # ---- menu / dialog actions ------------------------------------------
    def menu_action(self, key):
        if key == "new":
            self.confirm_new_game()
        elif key == "main":
            self.push(ui.MainMenu(self, resume=self.match is not None))
        elif key == "stats":
            self.push(ui.StatsDialog(self))
        elif key == "exit":
            self.confirm_exit()
        elif key == "help":
            self.push(ui.TextDialog(self, "How to Play", ui.HELP_TEXT))
        elif key == "about":
            self.push(ui.TextDialog(self, "About Euchre", ui.ABOUT_TEXT, 440, 300, icon="card"))
        elif isinstance(key, tuple) and key[0] == "settings":
            self.push(ui.SettingsDialog(self, key[1]))

    def main_menu_choice(self, key, dlg):
        if key == "new":                      # the other choices open on top of the main menu
            self.close_dialog(dlg)
            self.confirm_new_game()
        elif key == "settings":
            self.menu_action(("settings", 0))
        else:
            self.menu_action(key)

    def confirm_new_game(self):
        if self.match and not self.match.score == [0, 0]:
            self.push(ui.MsgBox(self, "New Game", "Abandon the game in progress and start a new one?",
                                [("Yes", self.start_game), ("No", None)], default=1, cancel=1, icon="question"))
        else:
            self.start_game()

    def confirm_exit(self):
        self.push(ui.MsgBox(self, "Exit Euchre", "Are you sure you want to exit Euchre?",
                            [("Yes", self.quit), ("No", None)], default=1, cancel=1, icon="question"))

    def confirm_reset_stats(self):
        def go():
            self.stats.update(store.DEFAULT_STATS)
            store.save(self.settings, self.stats)
        self.push(ui.MsgBox(self, "Reset Statistics", "Erase all of your game statistics? This cannot be undone.",
                            [("Yes", go), ("No", None)], default=1, cancel=1, icon="warn"))

    def apply_settings(self, before):
        if self.settings["fullscreen"] != before["fullscreen"] and not self.force_windowed:
            self.g.open(self.settings["fullscreen"])
        if self.match:
            self.match.target = self.settings["points"]
        store.save(self.settings, self.stats)

    def quit(self):
        store.save(self.settings, self.stats)
        self.running = False

    # ---- game flow ------------------------------------------------------
    def start_game(self):
        self.match = Match(self.settings["points"])
        self.deal()

    def deal(self):
        m = self.match
        deck = shuffled_deck()
        m.reset_hand()
        m.deal_no += 1
        m.hands = [sort_hand(deck[i * 5:i * 5 + 5]) for i in range(4)]
        m.upcard = deck[20]
        m.turn = (m.dealer + 1) % 4
        self.cursor, self.bid_idx, self.bid_alone = 0, 0, False
        self.ai_job = None
        self.result_shown = False
        self.t_next = time.time() + 0.9
        self.msg = f"{self.name(m.dealer)} deals."
        self.snd("deal")

    def need(self):
        return 3 if self.match.sitter is not None else 4

    def next_turn(self, seat):
        m = self.match
        t = (seat + 1) % 4
        if t == m.sitter:
            t = (t + 1) % 4
        return t

    def apply_call(self, seat, trump, alone, rnd, forced=False):
        m = self.match
        alone = alone and self.settings["alone"]
        m.trump, m.maker, m.alone, m.round = trump, seat, alone, rnd
        m.sitter = (seat + 2) % 4 if alone else None
        if rnd == 1:
            word = "Pick it up!" if seat == m.dealer else "Order it up!"
        else:
            word = SUIT_NAME[trump] + "!"
        self.bubble(seat, word + (" Alone!" if alone else ""), 2.0)
        self.msg = f"{self.name(seat)} calls {SUIT_NAME[trump]}{' - going alone' if alone else ''}."
        self.snd("call")
        m.hands = [sort_hand(h, trump) for h in m.hands]
        if rnd == 1 and m.sitter != m.dealer:
            d = m.dealer
            m.hands[d] = sort_hand(m.hands[d] + [m.upcard], trump)
            if d == 0:
                m.phase = "discard"
                self.cursor = len(m.hands[0]) - 1
                self.msg = "You picked it up. Choose a card to discard."
                return
            m.hands[d].remove(best_discard(m.hands[d], trump))
        self.begin_play()

    def begin_play(self):
        m = self.match
        leader = (m.dealer + 1) % 4
        if leader == m.sitter:
            leader = (m.dealer + 2) % 4
        m.phase, m.leader, m.turn, m.trick = "play", leader, leader, []
        self.t_next = time.time() + BOT_DELAY[self.speed]
        self.cursor = 0
        self.msg = f"{SUIT_NAME[m.trump]} are trump. {self.name(leader)} leads."

    def human_pass(self):
        m = self.match
        self.bubble(0, "Pass")
        self.snd("pass")
        self.after_pass(0)

    def after_pass(self, seat):
        m = self.match
        self.bid_idx, self.bid_alone = 0, False
        if seat == m.dealer:
            if m.phase == "bid1":
                m.phase, m.turn = "bid2", (m.dealer + 1) % 4
                self.msg = f"Everyone passed. {SUIT_NAME[m.upcard.suit]} is turned down - name a suit."
                self.t_next = time.time() + BOT_DELAY[self.speed]
            else:
                self.msg = "Everyone passed. Redealing."
                m.dealer = (m.dealer + 1) % 4
                self.deal()
                self.msg = "Everyone passed. Redealing."
        else:
            m.turn = (seat + 1) % 4
            self.t_next = time.time() + BOT_DELAY[self.speed]

    def ai_call(self, key, fn):
        """Run fn now (fast bots) or on a thread (the Card Shark); returns the result, or None while it's thinking."""
        job = self.ai_job
        if job and job["key"] == key:
            if job["done"]:
                self.ai_job = None
                return job["result"]
            return None
        if self.style(key[1]) != "shark":
            return fn()
        job = {"key": key, "done": False, "result": None}

        def work():
            job["result"] = fn()
            job["done"] = True
        threading.Thread(target=work, daemon=True).start()
        self.ai_job = job
        return None

    def bot_bid(self):
        m = self.match
        seat = m.turn
        style = self.style(seat)
        alone_ok = self.settings["alone"]
        if m.phase == "bid1":
            res = self.ai_call((m.deal_no, seat, 1), lambda: bot_bid_r1(m.hands[seat], m.upcard, seat, m.dealer, style, alone_ok))
            if res is None:
                self.bubble(seat, "Thinking...", 0.5)
                return
            call, alone = res
            if call:
                self.apply_call(seat, m.upcard.suit, alone, 1)
            else:
                self.bubble(seat, "Pass")
                self.snd("pass")
                self.after_pass(seat)
        else:
            stick = self.settings["stick"]
            res = self.ai_call((m.deal_no, seat, 2), lambda: bot_bid_r2(m.hands[seat], m.upcard.suit, seat, m.dealer, style, stick, m.upcard, alone_ok))
            if res is None:
                self.bubble(seat, "Thinking...", 0.5)
                return
            suit, alone, forced = res
            if suit:
                self.apply_call(seat, suit, alone, 2, forced)
            else:
                self.bubble(seat, "Pass")
                self.snd("pass")
                self.after_pass(seat)

    def hand_slot(self, seat, idx, n=None):
        """Top-left (x, y) in design space of card `idx` in a seat's fan, plus (w, h)."""
        m = self.match
        n = n if n is not None else len(m.hands[seat])
        if seat == 0:
            sp = 80 if n <= 5 else 70
            x0 = CX_MAT - (CARD_W + (n - 1) * sp) / 2
            return x0 + idx * sp, 414, CARD_W, CARD_H
        sp = 26
        total = CARD_W + (n - 1) * sp
        if seat == 2:
            return CX_MAT - total / 2 + idx * sp, 54, CARD_W, CARD_H
        y0 = CY_MAT - total / 2
        return (24 if seat == 1 else gfx.W - 24 - CARD_H), y0 + idx * sp, CARD_H, CARD_W

    def play_card(self, seat, card):
        m = self.match
        reneged = seat == 0 and card not in legal_moves(m.hands[0], m.trick, m.trump)
        idx = m.hands[seat].index(card)
        x, y, _, _ = self.hand_slot(seat, idx)
        if seat == 0 and idx == self.cursor:
            y -= 14
        m.anim[seat] = (time.time(), (x, y))
        m.hands[seat].remove(card)
        m.trick.append((seat, card))
        self.snd("play")
        if reneged:
            self.renege(card)
            return
        if len(m.trick) == self.need():
            m.phase = "trick_wait"
            self.t_next = time.time() + TRICK_HOLD[self.speed]
            w = trick_winner(m.trick, m.trump)
            self.msg = f"{self.name(w)} takes the trick."
        else:
            m.turn = self.next_turn(seat)
            self.t_next = time.time() + BOT_DELAY[self.speed]
            self.msg = f"{self.name(m.turn)} to play." if m.turn != 0 else "Your turn - choose a card."
        self.cursor = 0 if seat == 0 else self.cursor

    def renege(self, card):
        """The human failed to follow suit: the hand ends at once and the other team scores 2."""
        m = self.match
        m.phase = "hand_done"
        m.score[1] += 2
        st = self.stats
        st["hands"] += 1
        st["reneges"] += 1
        self.snd("lose")
        self.msg = "RENEGE! The hand is over."
        res = (f"RENEGE!  You played the {card.rank} of {SUIT_NAME[card.suit]} "
               f"but you could have followed suit.\nThe hand is over and the other team scores 2 points.")
        self.finish_hand_dialog(res)

    def finish_trick(self):
        m = self.match
        w = trick_winner(m.trick, m.trump)
        m.phase, m.sweep = "sweep", (w, time.time())
        self.t_next = time.time() + 0.3

    def resolve_trick(self):
        m = self.match
        w = m.sweep[0]
        m.tricks[w % 2] += 1
        m.trick_no += 1
        m.trick, m.sweep, m.anim = [], None, {}
        self.snd("trick")
        if m.trick_no == 5:
            self.end_hand()
        else:
            m.phase, m.turn, m.leader = "play", w, w
            self.t_next = time.time() + BOT_DELAY[self.speed]
            self.cursor = 0
            self.msg = f"{self.name(w)} leads." if w != 0 else "You lead - choose a card."

    def end_hand(self):
        m = self.match
        win, pts, euchred, sweep = score_hand(m.maker, m.alone, m.tricks)
        m.score[win] += pts
        mt = m.maker % 2
        st = self.stats
        st["hands"] += 1
        st["hands_won"] += win == 0
        if euchred:
            st["euchres_scored" if mt == 1 else "euchred"] += 1
        if sweep and mt == 0:
            st["sweeps"] += 1
        if m.alone and mt == 0:
            st["loners"] += 1
            st["loners_made"] += not euchred
        maker = self.name(m.maker)
        who = "Your team" if win == 0 else "The other team"
        if euchred:
            res = f"EUCHRED!  {maker}'s call goes down.\n{who} scores {pts} points."
            self.snd("euchre")
        elif sweep:
            res = f"{maker} takes all five tricks{' going ALONE' if m.alone else ''}!\n{who} scores {pts} point{'s' * (pts > 1)}."
            self.snd("win" if win == 0 else "lose")
        else:
            res = f"{maker} makes it with {m.tricks[mt]} tricks.\n{who} scores 1 point."
        m.phase = "hand_done"
        self.finish_hand_dialog(res)

    def finish_hand_dialog(self, res):
        m = self.match
        st = self.stats
        title = "Renege!" if res.startswith("RENEGE") else "Hand Over"
        over = max(m.score) >= m.target
        line = f"Score:   Us {m.score[0]}   -   Them {m.score[1]}"
        self.msg = res.split("\n")[0]
        if over:
            st["games"] += 1
            st["wins"] += m.score[0] >= m.target
            store.save(self.settings, self.stats)
            self.push(ui.MsgBox(self, title, f"{res}\n\n{line}", [("OK", self.game_over)], icon="warn" if title == "Renege!" else "info"))
        else:
            self.push(ui.MsgBox(self, title, f"{res}\n\n{line}", [("Next Hand", self.next_hand)], icon="warn" if title == "Renege!" else "info"))
        store.save(self.settings, self.stats)

    def next_hand(self):
        m = self.match
        m.dealer = (m.dealer + 1) % 4
        self.deal()

    def game_over(self):
        m = self.match
        won = m.score[0] >= m.target
        self.snd("win" if won else "lose")
        text = (f"You and {self.name(2)} win!  {m.score[0]} to {m.score[1]}." if won
                else f"{self.team_name(1)} win, {m.score[1]} to {m.score[0]}.  Better luck next time!")
        self.push(ui.MsgBox(self, "Game Over", text, [("New Game", self.start_game), ("Main Menu", lambda: self.push(ui.MainMenu(self)))],
                            icon="card", cancel=1))
        self.match.phase = "over"

    # ---- bid panel (human) ----------------------------------------------
    def bid_items(self):
        m = self.match
        items = []
        if m.phase == "bid1":
            lbl = "Pick it up" if m.dealer == 0 else ("Order partner up" if m.dealer == 2 else "Order it up")
            items.append((lbl, ("call", m.upcard.suit)))
            items.append(("Pass", ("pass", None)))
        else:
            for s in "SHDC":
                if s != m.upcard.suit:
                    items.append((SUIT_NAME[s], ("call", s)))
            if not (self.settings["stick"] and m.dealer == 0):
                items.append(("Pass", ("pass", None)))
        if self.settings["alone"]:
            items.append(("Go alone", ("alone", None)))
        return items

    # ---- table input ----------------------------------------------------
    def legal_idx(self):
        m = self.match
        hand = m.hands[0]
        if m.phase == "play" and m.turn == 0 and self.settings["assist"]:
            legal = legal_moves(hand, m.trick, m.trump)
            return [i for i, c in enumerate(hand) if c in legal]
        return list(range(len(hand)))

    def table_input(self, act):
        m = self.match
        if not m:
            return
        if m.phase in ("bid1", "bid2") and m.turn == 0 and time.time() >= self.t_next - 0.01:
            items = self.bid_items()
            self.bid_idx = min(self.bid_idx, len(items) - 1)
            if act == "left":
                self.bid_idx = (self.bid_idx - 1) % len(items)
                self.snd("click")
            elif act == "right":
                self.bid_idx = (self.bid_idx + 1) % len(items)
                self.snd("click")
            elif act == "a":
                kind, val = items[self.bid_idx][1]
                if kind == "alone":
                    self.bid_alone = not self.bid_alone
                    self.snd("click")
                elif kind == "pass":
                    self.human_pass()
                else:
                    self.apply_call(0, val, self.bid_alone, m.round or (1 if m.phase == "bid1" else 2))
            return
        if m.phase in ("discard", "play") and (m.phase == "discard" or m.turn == 0):
            idxs = self.legal_idx()
            if not idxs:
                return
            if self.cursor not in idxs:
                self.cursor = idxs[0]
            pos = idxs.index(self.cursor)
            if act == "left":
                self.cursor = idxs[(pos - 1) % len(idxs)]
                self.snd("click")
            elif act == "right":
                self.cursor = idxs[(pos + 1) % len(idxs)]
                self.snd("click")
            elif act == "a":
                card = m.hands[0][self.cursor]
                if m.phase == "discard":
                    m.hands[0].remove(card)
                    self.snd("play")
                    self.cursor = 0
                    self.begin_play()
                else:
                    self.play_card(0, card)
            return
        if m.phase == "trick_wait" and act == "a":
            self.t_next = 0

    def handle(self, act):
        if act == "quit":
            if not any(isinstance(d, ui.MsgBox) and d.title == "Exit Euchre" for d in self.dialogs):
                self.confirm_exit()
            return
        if act == "fullscreen":
            self.settings["fullscreen"] = not self.settings["fullscreen"]
            self.g.open(self.settings["fullscreen"])
            return
        if self.dialogs:
            self.dialogs[-1].input(act)
            return
        if self.menu.open:
            self.menu.input(self, act)
            return
        if act in ("menu", "esc"):
            self.menu.show(0)
            self.snd("click")
            return
        self.table_input(act)

    # ---- update ---------------------------------------------------------
    def update(self):
        m = self.match
        if not m or self.dialogs or self.menu.open:
            return
        now = time.time()
        if now < self.t_next and m.phase != "trick_wait":
            return
        ph = m.phase
        if ph == "deal":
            m.phase = "bid1"
            self.t_next = now + (BOT_DELAY[self.speed] * 0.6)
            self.msg = f"The upcard is the {m.upcard.rank} of {SUIT_NAME[m.upcard.suit]}."
        elif ph in ("bid1", "bid2"):
            if m.turn == 0:
                self.msg = "Your bid." if ph == "bid1" else "Name a trump suit."
            else:
                self.bot_bid()
        elif ph == "play":
            if m.turn != 0:
                seat = m.turn
                card = choose_card(m.hands[seat], m.trick, m.trump, seat, m.maker, self.style(seat))
                self.play_card(seat, card)
        elif ph == "trick_wait":
            if now >= self.t_next:
                self.finish_trick()
        elif ph == "sweep":
            if now >= self.t_next:
                self.resolve_trick()

    # ---- drawing: table -------------------------------------------------
    def draw_plate(self, g, seat, now):
        m = self.match
        x, y = PLATE_POS[seat]
        sitting = m and m.sitter == seat
        active = m and m.phase in ("bid1", "bid2", "play") and m.turn == seat and not self.dialogs and not sitting
        if active:
            g.rect(NAVY, (x, y, PLATE_W, PLATE_H))
            g.rect(BLACK, (x, y, PLATE_W, PLATE_H), 1)
            c1, c2 = WHITE, (190, 210, 255)
        else:
            g.bevel((x, y, PLATE_W, PLATE_H), True, GRAY)
            c1, c2 = BLACK, (60, 60, 60)
        g.text(g.fit(self.name(seat), PLATE_W - 40, "uib"), x + 10, y + 5, c1, "uib")
        if sitting:
            sub = "Sitting out"
        elif seat == 0:
            sub = "Player"
        else:
            sub = STYLES[self.style(seat)]["label"] + ("  (partner)" if seat == 2 else "")
        g.text(sub, x + 10, y + 22, c2, "small")
        if m and m.maker == seat and m.trump:
            g.suit_icon(m.trump, x + PLATE_W - 18, y + PLATE_H / 2, 20, None if not active else WHITE if m.trump in "SC" else (255, 120, 120))
        if m and m.dealer == seat:
            g.rect(BLACK, (x + PLATE_W - 15, y - 9, 22, 22))
            g.rect((200, 0, 0), (x + PLATE_W - 14, y - 8, 20, 20))
            g.text("D", x + PLATE_W - 4, y + 2, WHITE, "uib", "mc")
        if m and seat in m.bubbles and m.bubbles[seat][1] > now:
            t = m.bubbles[seat][0]
            bw = g.text_w(t, "uib") + 22
            if seat == 3:
                bx, by = x - bw - 10, y + 7
            elif seat == 2:
                bx, by = x + 10, y + PLATE_H + 10
            else:
                bx, by = x + PLATE_W + 10, y + 7
            g.rect(BLACK, (bx, by, bw, 26), 1)
            g.rect((255, 255, 225), (bx + 1, by + 1, bw - 2, 24))
            g.text(t, bx + bw / 2, by + 13, BLACK, "uib", "mc")

    def draw_hands(self, g, now):
        m = self.match
        for seat in (1, 2, 3):
            if m.sitter == seat:
                continue
            n = len(m.hands[seat])
            for i in range(n):
                x, y, w, h = self.hand_slot(seat, i, n)
                g.blit(g.card_back(self.settings["back"], CARD_W, CARD_H, 90 if seat in (1, 3) else 0), x, y)
        if m.sitter == 0:
            return
        hand = m.hands[0]
        n = len(hand)
        idxs = self.legal_idx() if m.phase in ("play", "discard", "bid1", "bid2") else list(range(n))
        self.cursor = max(0, min(self.cursor, n - 1))
        if self.cursor not in idxs and idxs:
            self.cursor = idxs[0]
        my_turn = (m.phase == "play" and m.turn == 0) or m.phase == "discard"
        for i, c in enumerate(hand):
            x, y, w, h = self.hand_slot(0, i, n)
            sel = my_turn and i == self.cursor and not self.dialogs and not self.menu.open
            if sel:
                y -= 16
                g.rect(NAVY, (x - 3, y - 3, w + 6, h + 6))
                g.rect(WHITE, (x - 3, y - 3, w + 6, h + 6), 1)
            g.blit(g.card_face(c), x, y)
            if self.settings["assist"] and m.phase == "play" and m.turn == 0 and i not in idxs:
                g.blit(g.card_shade(), x, y)

    def draw_trick(self, g, now):
        m = self.match
        for seat, card in m.trick:
            sx, sy = TRICK_SLOT[seat]
            if seat in m.anim:
                t0, (ax, ay) = m.anim[seat]
                t = min(1.0, (now - t0) / 0.22)
                t = t * t * (3 - 2 * t)
                x, y = ax + (sx - ax) * t, ay + (sy - ay) * t
            else:
                x, y = sx, sy
            if m.sweep:
                w, t0 = m.sweep
                t = min(1.0, (now - t0) / 0.3)
                tx, ty = self.hand_slot(w, 0, 1)[:2]
                tx = CX_MAT - 33 if w in (0, 2) else tx
                x, y = x + (tx - x) * t * t, y + (ty - y) * t * t
            g.blit(g.card_face(card), x, y)

    def draw_upcard(self, g):
        m = self.match
        if m.phase in ("bid1", "deal"):
            g.blit(g.card_face(m.upcard), *UPCARD_POS)
        elif m.phase == "bid2":
            g.blit(g.card_back(self.settings["back"]), *UPCARD_POS)
            g.text("turned down", UPCARD_POS[0] + CARD_W / 2, UPCARD_POS[1] - 4, WHITE, "small", "bc")

    def draw_panels(self, g):
        m = self.match
        # score
        g.bevel((12, 52, 184, 112), True, GRAY)
        g.rect(NAVY, (15, 55, 178, 17))
        g.text("Score", 22, 63, WHITE, "uib", "ml")
        g.text(f"First to {m.target if m else self.settings['points']}", 186, 63, (190, 210, 255), "small", "mr")
        for i, (lbl, who) in enumerate((("Us", self.team_name(0)), ("Them", self.team_name(1)))):
            y = 80 + i * 34
            g.text(lbl, 22, y, BLACK, "uib")
            g.text(g.fit(who, 120, "small"), 22, y + 16, (70, 70, 70), "small")
            g.text(str(m.score[i]) if m else "0", 184, y + 15, NAVY, "big", "mr")
        # trump
        g.bevel((gfx.W - 196, 52, 184, 92), True, GRAY)
        g.rect(NAVY, (gfx.W - 193, 55, 178, 17))
        g.text("Trump", gfx.W - 184, 63, WHITE, "uib", "ml")
        if m and m.trump:
            g.suit_icon(m.trump, gfx.W - 168, 104, 34)
            g.text(SUIT_NAME[m.trump], gfx.W - 142, 94, gfx.RED_SUIT if m.trump in "HD" else BLACK, "uib")
            g.text(f"by {self.name(m.maker)}" + (" (alone)" if m.alone else ""), gfx.W - 142, 114, (60, 60, 60), "small")
            g.text(f"Tricks  Us {m.tricks[0]}  Them {m.tricks[1]}", gfx.W - 184, 132, BLACK, "small", "ml")
        elif m:
            g.text("Bidding...", gfx.W - 104, 104, (70, 70, 70), "ui", "mc")
        else:
            g.text("-", gfx.W - 104, 104, (70, 70, 70), "ui", "mc")

    def draw_bid_panel(self, g, now):
        m = self.match
        if not (m and m.phase in ("bid1", "bid2") and m.turn == 0) or self.dialogs or now < self.t_next - 0.01:
            return
        items = self.bid_items()
        self.bid_idx = min(self.bid_idx, len(items) - 1)
        widths = []
        for label, (kind, _) in items:
            extra = 30 if kind == "call" and m.phase == "bid2" else 0
            widths.append(max(92, int(g.text_w(label, "uib") + 28 + extra)) if kind != "alone" else int(g.text_w(label, "uib") + 52))
        total = sum(widths) + 8 * (len(widths) - 1)
        w = max(total + 36, 380)
        x, y = CX_MAT - w / 2, 300
        client = g.dialog((x, y, w, 104), "Your Bid")
        prompt = (f"Order {SUIT_NAME[m.upcard.suit]} up as trump?" if m.phase == "bid1" else "Name the trump suit, or pass.")
        g.text(prompt, x + 16, y + 40, BLACK, "ui", "ml")
        if m.phase == "bid1":
            g.suit_icon(m.upcard.suit, x + 24 + g.text_w(prompt, "ui") + 10, y + 40, 16)
        bx = CX_MAT - total / 2
        by = y + 58
        for i, ((label, (kind, val)), bw) in enumerate(zip(items, widths)):
            focus = i == self.bid_idx
            if kind == "alone":
                if focus:
                    g.rect(NAVY, (bx, by, bw, 30))
                g.checkbox(bx + 8, by + 8, self.bid_alone)
                g.text(label, bx + 30, by + 15, WHITE if focus else BLACK, "uib", "ml")
            else:
                g.button((bx, by, bw, 30), label if kind == "pass" or m.phase == "bid1" else "      " + label, focused=focus)
                if kind == "call" and m.phase == "bid2":
                    g.suit_icon(val, bx + 20, by + 15, 17, WHITE if focus and val in "SC" else (255, 150, 150) if focus else None)
            bx += bw + 8

    def draw_table(self, g, now):
        g.mat((2, 44, gfx.W - 4, STATUS_Y - 44), MAT_COLORS[self.settings["mat"]][1])
        m = self.match
        for seat in range(4):
            self.draw_plate(g, seat, now) if m else None
        if not m:
            return
        self.draw_hands(g, now)
        self.draw_upcard(g)
        self.draw_trick(g, now)
        self.draw_panels(g)
        self.draw_bid_panel(g, now)

    # ---- drawing: chrome ------------------------------------------------
    def draw(self):
        g = self.g
        g.begin()
        now = time.time()
        m = self.match
        title = "Euchre" if not m else f"Euchre - Us {m.score[0]}, Them {m.score[1]}"
        g.rect(GRAY, (0, 0, gfx.W, gfx.H))
        self.draw_table(g, now)
        g.titlebar((0, 0, gfx.W, 22), title, True)
        # status bar
        g.rect(GRAY, (0, STATUS_Y, gfx.W, gfx.H - STATUS_Y))
        g.sunken((3, STATUS_Y + 2, 700, 21), GRAY)
        g.text(g.fit(self.msg, 686), 10, STATUS_Y + 13, BLACK, "ui", "ml")
        g.sunken((707, STATUS_Y + 2, 120, 21), GRAY)
        g.text(f"Dealer: {self.name(m.dealer)}" if m else "", 713, STATUS_Y + 13, BLACK, "small", "ml")
        g.sunken((831, STATUS_Y + 2, gfx.W - 834, 21), GRAY)
        g.text("Start = Menu", 838, STATUS_Y + 13, BLACK, "small", "ml")
        self.menu.draw(g)
        for d in self.dialogs:
            d.draw(g)
        if self.menu.open:                    # dropdown must be on top of everything
            self.menu.draw(g)
        pygame.display.flip()

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            for act in self.input.poll():
                self.handle(act)
            self.update()
            self.draw()
            clock.tick(60)
        pygame.quit()


if __name__ == "__main__":
    App(windowed="--windowed" in sys.argv).run()
