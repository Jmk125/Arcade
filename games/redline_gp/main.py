"""Redline GP: a grand prix racer seen from behind your car."""
import json
import os
import sys
import traceback

import pygame

import art
import race_art as style
import story
import pit_lane
from audio import Audio
from rules import LAPS, Race, Track, clock
from tracks import ORDER, TRACKS

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.join(HERE, "redline_gp_save.json")
W, H = art.W, art.H
INK, WHITE = art.INK, art.WHITE
RED, YELLOW, GREY = (228, 44, 52), (255, 214, 60), (170, 174, 190)
ACTIONS = ("left", "right", "up", "down", "gas", "brake", "start")
KEYS = (        # player 1 on the left of the keyboard, player 2 on the right; one player can use either
    {"left": (pygame.K_a,), "right": (pygame.K_d,), "up": (pygame.K_w,), "down": (pygame.K_s,),
     "gas": (pygame.K_w, pygame.K_SPACE), "brake": (pygame.K_s, pygame.K_LSHIFT), "start": (pygame.K_ESCAPE,)},
    {"left": (pygame.K_LEFT,), "right": (pygame.K_RIGHT,), "up": (pygame.K_UP,), "down": (pygame.K_DOWN,),
     "gas": (pygame.K_UP, pygame.K_RETURN), "brake": (pygame.K_DOWN, pygame.K_RSHIFT), "start": (pygame.K_p,)},
)
# joystick numbering as the launcher's button setup hands it out: 0=A 1=B 2=X 7=Start
RAW = {"gas": (0,), "brake": (1, 2), "start": (7,)}
# the same buttons by name, for controllers SDL already knows (such as an 8BitDo nobody has set up)
NAMED = {"gas": ("A",), "brake": ("B", "X"), "start": ("START",)}


class Pad:
    def __init__(self, index):
        self.stick = pygame.joystick.Joystick(index)
        self.named = None
        try:
            from pygame._sdl2 import controller
            controller.init()
            if controller.is_controller(index):
                self.named = controller.Controller(index)
        except Exception:
            self.named = None

    def read(self, h):
        """Adds what this controller is holding to `h`, and returns how far the stick is over."""
        x = y = 0.0
        try:
            if self.named:
                c = self.named
                get = lambda name: c.get_button(getattr(pygame, "CONTROLLER_BUTTON_" + name))
                x = c.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
                y = c.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
                for action in ("left", "right", "up", "down"):
                    h[action] |= bool(get("DPAD_" + action.upper()))
                for action, names in NAMED.items():
                    h[action] |= any(get(n) for n in names)
                h["gas"] |= c.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) > 8000       # triggers work too
                h["brake"] |= c.get_axis(pygame.CONTROLLER_AXIS_TRIGGERLEFT) > 8000
            else:
                j = self.stick
                if j.get_numaxes() >= 2:
                    x, y = j.get_axis(0), j.get_axis(1)
                if j.get_numhats():
                    hx, hy = j.get_hat(0)
                    x, y = hx or x, -hy or y
                n = j.get_numbuttons()
                for action, buttons in RAW.items():
                    h[action] |= any(b < n and j.get_button(b) for b in buttons)
            h["left"] |= x < -0.4
            h["right"] |= x > 0.4
            h["up"] |= y < -0.5
            h["down"] |= y > 0.5
        except pygame.error:
            return 0.0
        return x if abs(x) > 0.18 else 0.0


class Controls:
    """What each player is doing. The first controller is player 1 (the launcher's setup chooses which)."""

    def __init__(self):
        self.held = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.pressed = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.steer = [0.0, 0.0]
        self.block = True
        self.scan()

    def scan(self):
        self.pads = [Pad(i) for i in range(pygame.joystick.get_count())]

    def poll(self):
        keys = pygame.key.get_pressed()
        now, lean = [], []
        for p in range(2):
            h = {a: any(keys[k] for k in KEYS[p][a]) for a in ACTIONS}
            x = self.pads[p].read(h) if p < len(self.pads) else 0.0
            now.append({a: bool(v) for a, v in h.items()})
            lean.append(x)
        for p in range(2):
            digital = now[p]["right"] - now[p]["left"]
            self.steer[p] = float(digital) if digital else max(-1.0, min(1.0, lean[p]))
        if self.block:                                  # wait for buttons to be let go after a screen change
            if not any(v for h in now for v in h.values()):
                self.block = False
            now = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.pressed = [{a: now[p][a] and not self.held[p][a] for a in ACTIONS} for p in range(2)]
        self.held = now

    def any(self, action):
        return self.pressed[0][action] or self.pressed[1][action]

    def driving(self, p, players):
        """(steer, gas, brake) for player `p`. On your own, everything drives your car."""
        if players == 1:
            steer = max(self.steer, key=abs)
            return steer, any(h["gas"] for h in self.held), any(h["brake"] for h in self.held)
        return self.steer[p], self.held[p]["gas"], self.held[p]["brake"]


class App:
    TITLE = ["STORY", "1 PLAYER RACE", "2 PLAYER RACE", "HOW TO PLAY", "EXIT"]
    PAUSE = ["RESUME", "RESTART", "MAIN MENU", "EXIT TO ARCADE"]
    OVER = ["RACE AGAIN", "MAIN MENU"]
    HELP = [("STICK", "steer"), ("A", "accelerate (right trigger too)"), ("B or X", "brake (left trigger too)"),
            ("START", "pause"), ("", ""), ("", "Quick races: pick a circuit with left and right."),
            ("", "Brake before the tight bends: the 100 and 50"), ("", "boards tell you one is coming."),
            ("", "Tuck in behind a car to catch its slipstream."), ("", "Grass and other cars slow you down.")]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Redline GP")
        flags = pygame.SCALED | (pygame.RESIZABLE if windowed else pygame.FULLSCREEN)
        try:
            self.screen = pygame.display.set_mode((W, H), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((W, H))
        pygame.mouse.set_visible(False)
        self.fonts = {n: pygame.font.Font(None, n) for n in (16, 20, 26, 34, 48, 72)}
        self.audio = Audio()
        self.controls = Controls()
        self.clock = pygame.time.Clock()
        self.best = {"lap": None, "place": None, "story": None}
        try:
            with open(SAVE) as f:
                self.best.update(json.load(f))
        except Exception:
            pass
        self.mode, self.i, self.t, self.wait = "title", 0, 0.0, 0.0
        self.race, self.painter = None, None
        self.players, self.record = 1, False
        self.message = [["", 0.0], ["", 0.0]]
        if not (self.best["story"] and story.valid(self.best["story"])):
            self.best["story"] = None
        self.circuit, self.in_story, self.won = 0, False, False
        self.lines, self.line, self.shown, self.after = [], 0, 0.0, None
        self.show()

    def show(self):
        """A parked grid for the menus to sit on."""
        self.race = Race(seed=1, track=Track(ORDER[self.circuit]))
        self.painter = art.Painter(self.race)

    def save(self):
        try:
            with open(SAVE, "w") as f:
                json.dump(self.best, f)
        except Exception:
            pass

    def go(self, mode):
        self.mode, self.i, self.wait = mode, 0, 0.0
        self.controls.block = True

    def start(self, players):
        """A quick race on the circuit picked on the title screen."""
        self.players, self.in_story = players, False
        self.launch(Race(players=players, track=Track(ORDER[self.circuit])))

    def launch(self, race):
        self.race = race
        self.painter = art.Painter(race)
        self.message, self.record = [["", 0.0], ["", 0.0]], False
        self.go("play")

    def restart(self):
        if self.in_story:
            self.launch(story.race_for(self.best["story"], self.players))
        else:
            self.start(self.players)

    def main_menu(self):
        self.in_story = False
        self.show()
        self.go("title")

    # ---- the story ----------------------------------------------------------------------------------
    def talk(self, lines, after):
        """Show some dialogue, then call `after`."""
        self.lines, self.line, self.shown, self.after = lines, 0, 0.0, after
        self.go("scene")

    def briefing(self):
        """Set up the next race of the story and show what is needed to get through it."""
        self.in_story = True
        self.race = story.race_for(self.best["story"], self.players)
        self.painter = art.Painter(self.race)
        self.go("brief")

    def resume_story(self):
        progress = self.best["story"]
        after = self.restart_story if progress["chapter"] == 0 else self.briefing
        self.talk(story.opening(progress), after)

    def restart_story(self):
        self.in_story = True
        self.launch(story.race_for(self.best["story"], self.players))

    def story_result(self):
        """The race is over and you have chosen to carry on."""
        progress, lines = story.advance(self.best["story"], self.won)
        self.best["story"] = progress
        self.save()
        if progress["chapter"] >= story.CHAMPION:
            self.talk(lines, self.main_menu)
        else:
            self.talk(lines, self.briefing)

    def quit(self):
        self.save()
        pygame.quit()
        raise SystemExit(0)

    # ---- moving things on ---------------------------------------------------------------------------
    def menu(self, items):
        c = self.controls
        step = c.any("down") - c.any("up")
        if step:
            self.i = (self.i + step) % len(items)
            self.audio.play("menu")
        # up also means "accelerate" on the keyboard, so it must not choose a menu item
        chose = any(c.pressed[p]["gas"] and not c.pressed[p]["up"] for p in range(2))
        if chose or (c.any("start") and self.mode != "pause"):
            self.audio.play("menu")
            return items[self.i]
        return None

    def story_items(self):
        progress = self.best["story"]
        going = progress and progress["chapter"] < story.CHAMPION
        return (["CONTINUE"] if going else []) + ["NEW STORY", "BACK"]

    def update(self, dt):
        self.t += dt
        c = self.controls
        c.poll()
        if self.mode == "title":
            turn = c.any("right") - c.any("left")
            if turn and self.TITLE[self.i].endswith("RACE"):
                self.circuit = (self.circuit + turn) % len(ORDER)
                keep = self.i
                self.show()
                self.i = keep
                self.audio.play("menu")
            pick = self.menu(self.TITLE)
            if pick in ("1 PLAYER RACE", "2 PLAYER RACE"):
                self.start(int(pick[0]))
            elif pick == "STORY":
                self.go("story")
            elif pick == "HOW TO PLAY":
                self.go("help")
            elif pick == "EXIT":
                self.quit()
        elif self.mode == "story":
            pick = self.menu(self.story_items())
            if c.any("brake") or pick == "BACK":
                self.go("title")
            elif pick == "CONTINUE":
                self.chosen = "continue"
                self.go("crew")
            elif pick == "NEW STORY":
                self.chosen = "new"
                self.go("confirm" if "CONTINUE" in self.story_items() else "crew")
        elif self.mode == "confirm":
            pick = self.menu(["KEEP MY STORY", "START OVER"])
            if c.any("brake") or pick == "KEEP MY STORY":
                self.go("story")
            elif pick == "START OVER":
                self.go("crew")
        elif self.mode == "crew":
            pick = self.menu(["1 PLAYER", "2 PLAYERS", "BACK"])
            if c.any("brake") or pick == "BACK":
                self.go("story")
            elif pick:
                self.players = int(pick[0])
                if self.chosen == "new":
                    self.best["story"] = story.fresh()
                    self.save()
                self.resume_story()
        elif self.mode == "scene":
            who, words = self.lines[self.line]
            self.shown += dt * 45
            if c.any("start"):
                self.after()
            elif c.any("gas") or c.any("brake"):
                if self.shown < len(words):
                    self.shown = len(words)
                elif self.line + 1 < len(self.lines):
                    self.line, self.shown = self.line + 1, 0.0
                    self.controls.block = True
                else:
                    self.after()
        elif self.mode == "brief":
            if c.any("brake"):
                self.main_menu()
            elif c.any("gas") or c.any("start"):
                self.go("play")
        elif self.mode == "help":
            if c.any("gas") or c.any("start") or c.any("brake"):
                self.go("title")
        elif self.mode == "play":
            self.play(dt)
        elif self.mode == "pause":
            pick = "RESUME" if c.any("start") else self.menu(self.PAUSE)
            if pick == "RESUME":
                self.go("play")
            elif pick == "RESTART":
                self.restart()
            elif pick == "MAIN MENU":
                self.main_menu()
            elif pick == "EXIT TO ARCADE":
                self.quit()
        elif self.mode == "over":
            self.wait += dt
            self.race.step(dt)                          # the rest of the field carries on behind the results
            if self.wait > 1.2:
                pick = self.menu(self.over_items())
                if pick == "RACE AGAIN":
                    self.restart()
                elif pick == "CONTINUE":
                    self.story_result()
                elif pick == "TRY AGAIN":
                    self.best["story"], lines = story.advance(self.best["story"], False)
                    self.save()
                    self.talk(lines, self.briefing)
                elif pick == "MAIN MENU":
                    self.main_menu()
        self.audio.music(self.mode not in ("play", "pause"))
        for p in range(2):
            revs = None
            if self.mode == "play" and p < len(self.race.players):
                revs = self.race.players[p].revs
                if self.race.lights > 0:                # blip the throttle on the grid
                    revs = 0.75 if c.driving(p, self.players)[1] else 0.1
            self.audio.engine(revs, p, 0.65 if self.players == 2 else 1.0)

    def play(self, dt):
        c, race = self.controls, self.race
        if c.any("start"):
            self.go("pause")
            return
        second = c.driving(1, 2) if self.players == 2 else (0.0, False, False)
        race.step(dt, *c.driving(0, self.players), second=second)
        for name, car in race.events:
            self.audio.play({"boom": "bump", "rain": "rough"}.get(name, name))
            if name == "boom":
                self.message = [["ENGINE FAILURE!", 6.0], ["ENGINE FAILURE!", 6.0]]
            elif name == "rain":
                self.message = [["RAIN!", 2.5], ["RAIN!", 2.5]]
            for p, mine in enumerate(race.players):
                if car is not None and car is not mine:
                    continue
                if name == "final":
                    self.message[p] = ["FINAL LAP", 2.5]
                elif name == "lap":
                    self.message[p] = ["LAP %s" % clock(mine.last_lap), 2.5]
                elif name == "go":
                    self.message[p] = ["GO!", 1.2]
        race.events.clear()
        for m in self.message:
            m[1] = max(0.0, m[1] - dt)
        if race.over and self.in_story:
            progress = self.best["story"]
            self.won = story.passed(progress, race)
            if progress["chapter"] == 0:                 # the sabotage: straight on to what follows
                self.story_result()
            else:
                self.go("over")
        elif race.over:
            laps = [c.best_lap for c in race.players if c.best_lap is not None]
            if laps and (self.best["lap"] is None or min(laps) < self.best["lap"]):
                self.best["lap"], self.record = min(laps), True
            place = min(race.place(c) for c in race.players)
            if self.best["place"] is None or place < self.best["place"]:
                self.best["place"] = place
            self.save()
            self.go("over")

    # ---- drawing ------------------------------------------------------------------------------------
    def text(self, s, size, colour, pos, anchor="center"):
        f = self.fonts[size]
        back, front = f.render(s, False, INK), f.render(s, False, colour)
        r = front.get_rect(**{anchor: pos})
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (2, 2)):
            self.screen.blit(back, r.move(dx, dy))
        self.screen.blit(front, r)

    def panel(self, rect, alpha=190):
        self.screen.blit(style.frame(rect[2],rect[3],alpha), rect[:2])

    def hud(self):
        """One player's dashboard over the whole screen."""
        race, me = self.race, self.race.player
        self.panel((6,6,94,47),200)
        pygame.draw.polygon(self.screen,RED,[(6,6),(43,6),(32,52),(6,52)])
        self.text("POS",16,style.ICE,(47,18),"midleft")
        self.text(str(race.place(me)), 34, WHITE, (23, 31))
        self.text("/%d" % len(race.cars), 20, WHITE, (47, 36), "midleft")
        self.panel((W - 122, 6, 116, 56), 170)
        self.text(self.lap_label(me), 20, WHITE, (W - 12, 18), "midright")
        self.text(clock(self.lap_time(me)), 26, YELLOW, (W - 12, 35), "midright")
        self.text("BEST %s" % clock(me.best_lap), 16, GREY, (W - 12, 52), "midright")
        self.dial(me, H)
        self.panel((6, H - 24, 150, 18), 170)
        self.progress(14, H - 14, 134)
        if me.draft and self.message[0][1] <= 0:
            self.text("SLIPSTREAM", 20, (150, 220, 255), (W // 2, 62))
        if race.lights > 0:
            self.lights(52)
        elif self.message[0][1] > 0:
            self.text(self.message[0][0], 48, YELLOW, (W // 2, 70))
        if me.finished is not None:
            self.text("FINISH!", 72, WHITE, (W // 2, 90))

    def split_hud(self):
        """Two dashboards, one over each half, with the progress line between them."""
        race, half = self.race, H // 2
        for p, me in enumerate(race.players):
            top = p * (half + 1)
            self.panel((6, top + 4, 76, 30), 170)
            self.text("P%d" % (p + 1), 20, me.body, (12, top + 19), "midleft")
            self.text(str(race.place(me)), 34, WHITE, (48, top + 20))
            self.text("/%d" % len(race.cars), 16, GREY, (60, top + 23), "midleft")
            self.panel((W - 108, top + 4, 102, 32), 170)
            self.text(self.lap_label(me), 16, WHITE, (W - 12, top + 14), "midright")
            self.text(clock(self.lap_time(me)), 20, YELLOW, (W - 12, top + 28), "midright")
            self.dial(me, top + half)
            text, left = self.message[p]
            if me.finished is not None:
                self.text("FINISH!", 48, WHITE, (W // 2, top + 30))
            elif race.lights <= 0 and left > 0:
                self.text(text, 34, YELLOW, (W // 2, top + 20))
            elif me.draft:
                self.text("SLIPSTREAM", 16, (150, 220, 255), (W // 2, top + 14))
        self.screen.fill(INK, (0, half - 4, W, 9))
        self.progress(10, half, W - 20)
        if race.lights > 0:
            self.lights(half - 15)

    def lap_label(self, me):
        return "LAP %d/%d" % (me.lap + self.race.lap_offset, self.race.laps + self.race.lap_offset)

    def lap_time(self, me):
        if me.finished is not None:
            return me.last_lap
        return self.race.time - me.lap_start if self.race.time else 0.0

    def dial(self, me, bottom):
        """Speed, gear and revs in the bottom right corner of a player's view."""
        style.dashboard(self,me,bottom)

    def progress(self, x0, y, wide):
        """How far round the race everyone who matters is: the leader, your rival and you."""
        race = self.race
        total = race.track.length * race.laps
        pygame.draw.line(self.screen, GREY, (x0, y), (x0 + wide, y), 1)
        for lap in range(1, race.laps):
            x = x0 + wide * lap // race.laps
            pygame.draw.line(self.screen, GREY, (x, y - 3), (x, y + 3), 1)
        marks = [(race.order()[0], WHITE, 2), (race.boss, race.boss.stripe, 3)]
        marks += [(c, YELLOW if len(race.players) == 1 else c.body, 4) for c in race.players]
        for car, colour, r in marks:
            x = x0 + int(wide * max(0.0, min(1.0, car.dist / total)))
            pygame.draw.circle(self.screen, colour, (x, y), r)

    def lights(self, y):
        n = max(0, min(4, 5 - int(self.race.lights + 0.999)))
        self.panel((W // 2 - 62, y, 124, 30), 225)
        for k in range(4):
            pygame.draw.circle(self.screen, (255, 50, 40) if k < n else (70, 40, 44), (W // 2 - 42 + k * 28, y + 16), 10)

    def wrap(self, words, size, wide):
        lines, line = [], ""
        for word in words.split():
            trial = (line + " " + word).strip()
            if line and self.fonts[size].size(trial)[0] > wide:
                lines.append(line)
                trial = word
            line = trial
        return lines + [line]

    def shade(self, alpha=150):
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((10, 8, 22, alpha))
        self.screen.blit(s, (0, 0))

    def scene(self):
        pit_lane.scene(self)

    def brief(self):
        pit_lane.briefing(self)

    def over_items(self):
        if not self.in_story:
            return self.OVER
        return ["CONTINUE"] if self.won else ["TRY AGAIN", "MAIN MENU"]

    def rows(self, items, top, step=22):
        for k, item in enumerate(items):
            y = top + k * step
            if k == self.i:
                pygame.draw.polygon(self.screen,RED,[(149,y+9),(158,y-10),(331,y-10),(322,y+9)])
                for a in (151,157,163):
                    pygame.draw.line(self.screen,YELLOW,(a,y+8),(a+7,y-9),3)
                pygame.draw.line(self.screen,style.WHITE,(163,y-10),(328,y-10))
            self.text(item, 26, WHITE if k == self.i else GREY, (W // 2, y + 1))

    def title(self):
        style.title_backdrop(self.screen,self.t)
        racing = self.TITLE[self.i].endswith("RACE")
        hint = "LEFT / RIGHT   CIRCUIT" if racing else "UP / DOWN   MENU"
        self.text(hint+"      A   SELECT",16,WHITE,(240,259))
        self.panel((161,63,158,19),240)
        caption = TRACKS[ORDER[self.circuit]][0]
        self.text("<   "+caption+"   >" if racing else caption,16,YELLOW,(240,74))
        self.panel((140,88,200,116),230)
        self.rows(self.TITLE,102,22)
        if self.best["lap"] is not None:
            self.text("BEST LAP %s    BEST FINISH %d" % (clock(self.best["lap"]), self.best["place"]),
                      16, WHITE, (W // 2, 218))
        if self.best["story"]:
            done = self.best["story"]["chapter"]
            note = "STORY COMPLETE" if done >= story.CHAMPION else "STORY: CHAPTER %d OF 8" % done
            self.text(note, 16, YELLOW, (W // 2, 236))

    def results(self):
        race = self.race
        self.panel((60, 8, 360, 254), 225)

        def nth(car):
            place = race.place(car)
            return "%d%s" % (place, {1: "ST", 2: "ND", 3: "RD"}.get(place, "TH"))

        if self.in_story:
            progress = self.best["story"]
            head = ("YOU WIN THE DUEL!" if progress["stage"] == "duel" else "YOU'RE THROUGH!") if self.won else (
                "%s WINS" % story.surname(progress["chapter"]) if progress["stage"] == "duel" else "NOT QUITE")
            self.text(head, 48, YELLOW if self.won else WHITE, (W // 2, 30))
        elif self.players == 1:
            me = race.player
            head = "YOU WIN!" if race.place(me) == 1 else "%s PLACE" % nth(me)
            self.text(head, 48, YELLOW if race.place(me) <= 3 else WHITE, (W // 2, 30))
        else:
            one, two = race.players
            winner = next((k + 1 for k, c in enumerate(race.players) if race.place(c) == 1), None)
            head = "PLAYER %d WINS!" % winner if winner else "P1 %s   P2 %s" % (nth(one), nth(two))
            self.text(head, 48, YELLOW if winner else WHITE, (W // 2, 30))
        laps = [c.best_lap for c in race.players if c.best_lap is not None]
        note = "BEST LAP %s%s" % (clock(min(laps) if laps else None), "  NEW RECORD!" if self.record else "")
        if self.in_story and not self.won and self.best["story"]["stage"] == "heat":
            note = "You needed a top three finish"
        self.text(note, 20, YELLOW if self.record else GREY, (W // 2, 52))
        order = race.order()
        for k, car in enumerate(order):
            x, y = 76 if k < 6 else 250, 72 + (k % 6) * 20
            if car.player:
                mark = RED if car is race.players[0] else (70, 130, 30)
                pygame.draw.rect(self.screen, mark, (x - 4, y - 8, 162, 17), border_radius=3)
            self.text("%2d" % (k + 1), 20, WHITE, (x, y), "midleft")
            self.screen.fill(car.body, (x + 20, y - 5, 5, 10))
            self.screen.fill(car.stripe, (x + 25, y - 5, 3, 10))
            self.text(car.name, 20, WHITE, (x + 34, y), "midleft")
        if self.wait > 1.2:
            self.rows(self.over_items(), 214)

    def draw(self):
        if self.mode in ("scene","brief"):
            if self.mode=="scene":self.scene()
            else:self.brief()
            pygame.display.flip()
            return
        race = self.race
        split = len(race.players) == 2 and self.mode in ("play", "pause", "over")
        if split:
            half = H // 2
            for p, car in enumerate(race.players):
                self.painter.road(self.screen.subsurface((0, p * (half + 1), W, half - p)), race, car)
        else:
            self.painter.road(self.screen, race, race.player, grid_only=self.mode=="title")
        if self.mode == "title":
            self.title()
        elif self.mode in ("story", "confirm", "crew"):
            heads = {"story": "STORY", "confirm": "ERASE YOUR PROGRESS?", "crew": "WHO'S DRIVING?"}
            items = {"story": self.story_items(), "confirm": ["KEEP MY STORY", "START OVER"],
                     "crew": ["1 PLAYER", "2 PLAYERS", "BACK"]}[self.mode]
            self.panel((W // 2 - 130, 60, 260, 130), 225)
            self.text(heads[self.mode], 34, YELLOW, (W // 2, 84))
            self.rows(items, 116)
        elif self.mode == "help":
            self.panel((50, 24, 380, 222), 225)
            self.text("HOW TO PLAY", 34, YELLOW, (W // 2, 44))
            for k, (key, what) in enumerate(self.HELP):
                y = 72 + k * 17
                if key:
                    self.text(key, 20, YELLOW, (170, y), "midright")
                    self.text(what, 20, WHITE, (184, y), "midleft")
                else:
                    self.text(what, 20, WHITE, (W // 2, y))
        elif self.mode == "over":
            self.results()
        else:
            self.split_hud() if split else self.hud()
            if self.mode == "pause":
                self.panel((W // 2 - 110, 66, 220, 140), 225)
                self.text("PAUSED", 34, YELLOW, (W // 2, 88))
                self.rows(self.PAUSE, 116)
        pygame.display.flip()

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
            with open(os.path.join(HERE, "redline_gp_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
