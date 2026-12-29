"""Route 8: deliver the morning paper, alone or side by side."""
import json
import os
import sys
import traceback

import pygame

import art
import arcade_ui
import traffic_art
import ride_art
import bonus
import bonus_art
import road_events
from audio import Audio
from rules import Route
from traffic import Traffic

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.join(HERE, "route_8_save.json")
W, H = art.W, art.H
INK, WHITE, YELLOW = art.INK, (250, 248, 236), (255, 220, 70)
ACTIONS = ("left", "right", "up", "down", "hop", "bell", "throw_l", "throw_r", "start")
KEYS = (
    {"left": (pygame.K_a,), "right": (pygame.K_d,), "up": (pygame.K_w,), "down": (pygame.K_s,),
     "throw_l": (pygame.K_q,), "throw_r": (pygame.K_e,), "hop": (pygame.K_SPACE, pygame.K_RETURN),
     "bell": (pygame.K_r,), "start": (pygame.K_ESCAPE,)},
    {"left": (pygame.K_LEFT,), "right": (pygame.K_RIGHT,), "up": (pygame.K_UP,), "down": (pygame.K_DOWN,),
     "throw_l": (pygame.K_COMMA,), "throw_r": (pygame.K_PERIOD,), "hop": (pygame.K_RSHIFT, pygame.K_KP0),
     "bell": (pygame.K_SLASH,), "start": (pygame.K_p,)},
)
# joystick numbering as the launcher's button setup hands it out: 0=A 1=B 2=X 3=Y 4=LB 5=RB 7=Start
RAW = {"hop": (0,), "throw_r": (1, 5), "throw_l": (2, 4), "bell": (3,), "start": (7,)}
# the same buttons by name, for controllers SDL already knows (such as an 8BitDo nobody has set up)
NAMED = {"hop": ("A",), "throw_r": ("B", "RIGHTSHOULDER"), "throw_l": ("X", "LEFTSHOULDER"), "bell": ("Y",),
         "start": ("START",)}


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
        try:
            if self.named:
                c = self.named
                get = lambda name: c.get_button(getattr(pygame, "CONTROLLER_BUTTON_" + name))
                x = c.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
                y = c.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
                h["left"] |= bool(get("DPAD_LEFT"))
                h["right"] |= bool(get("DPAD_RIGHT"))
                h["up"] |= bool(get("DPAD_UP"))
                h["down"] |= bool(get("DPAD_DOWN"))
                for action, names in NAMED.items():
                    h[action] |= any(get(n) for n in names)
            else:
                j = self.stick
                x = j.get_axis(0) if j.get_numaxes() >= 2 else 0
                y = j.get_axis(1) if j.get_numaxes() >= 2 else 0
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
            pass


class Controls:
    def __init__(self):
        self.held = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.pressed = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.block = True
        self.scan()

    def scan(self):
        self.pads = [Pad(i) for i in range(pygame.joystick.get_count())]

    def poll(self):
        keys = pygame.key.get_pressed()
        now = []
        for p in range(2):
            h = {a: any(keys[k] for k in KEYS[p][a]) for a in ACTIONS}
            if p < len(self.pads):
                self.pads[p].read(h)
            now.append({a: bool(v) for a, v in h.items()})
        if self.block:                                  # wait for buttons to be let go after a screen change
            if not any(v for h in now for v in h.values()):
                self.block = False
            now = [dict.fromkeys(ACTIONS, False) for _ in range(2)]
        self.pressed = [{a: now[p][a] and not self.held[p][a] for a in ACTIONS} for p in range(2)]
        self.held = now

    def any(self, action):
        return self.pressed[0][action] or self.pressed[1][action]


class App:
    TITLE = ["1 RIDER", "2 RIDERS", "BONUS STAGES", "HOW TO PLAY", "EXIT"]
    PAUSE = ["RESUME", "RESTART", "MAIN MENU", "EXIT TO ARCADE"]
    OVER = ["RIDE AGAIN", "MAIN MENU"]
    HELP = [("STICK", "steer, pedal faster, brake"), ("X or LEFT SIDE", "throw a paper left"),
            ("B or RIGHT SIDE", "throw a paper right"), ("A", "hop over low things"), ("Y", "ring bell to scare dogs and crabs"),
            ("", ""), ("", "Houses with a yellow arrow take the paper."), ("", "Hit the mailbox, door or path."),
            ("", "Miss one or break its window and you lose it."), ("", "Grey houses: their windows are fair game."),
            ("", "Throw at your partner to pass a paper.")]

    ROAD_HELP = [
        ("RAMP","ride on. press A in air for a trick"),
        ("DRAFT","ride behind a truck for a boost"),
        ("CLOSE CALL","pass close to cars. chain up to x5"),
        ("RIVAL","beat the rival to town for 500"),
        ("FRAGILE","keep the parcel safe for 750"),
        ("EXIT","take the far right lane at the sign"),
        ("DETOUR","beat the stage goal for a bike"),
        ("CHASE","dodge the runner and police car"),
        ("BIKE SHOP","spend shared coins after highways"),
        ("GOLD PAPER","unlock permanent colors in the shop"),
        ("UPGRADES","shared until the end of the run")]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Route 8")
        flags = pygame.SCALED | (pygame.RESIZABLE if windowed else pygame.FULLSCREEN)
        try:
            self.screen = pygame.display.set_mode((W, H), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((W, H))
        pygame.mouse.set_visible(False)
        self.fonts = {n: pygame.font.Font(None, n) for n in (16, 20, 26, 40, 84)}
        self.audio = Audio()
        self.controls = Controls()
        self.clock = pygame.time.Clock()
        self.best = {"1": 0, "2": 0}
        self.gold = self.paint = self.parts = 0
        self.records = {}
        self.last_stage = -1
        self.practice_players = 1
        try:
            with open(SAVE) as f:
                data = json.load(f)
                self.best.update(data["best"])
                self.gold = max(0,int(data.get("gold",0)))
                self.parts = max(0,min(8,int(data.get("parts",0))))
                self.records = {k:max(0,int(v)) for k,v in data.get("records",{}).items() if k in bonus.NAMES}
                self.last_stage = int(data.get("last_stage",-1))
                paint = int(data.get("paint",0))
                self.paint = 4 if paint==4 and self.parts==8 else max(0,min(3,self.gold,paint))
        except Exception:
            pass
        self.mode, self.i, self.t = "title", 0, 0.0
        self.route, self.players, self.pops, self.wait = None, 1, [], 0.0
        self.new_best = False

    def save(self):
        try:
            with open(SAVE, "w") as f:
                json.dump({"best": self.best, "gold": self.gold, "paint": self.paint, "parts":self.parts,
                           "records":self.records,"last_stage":self.last_stage}, f)
        except Exception:
            pass

    def go(self, mode):
        self.mode, self.i, self.wait = mode, 0, 0.0
        self.controls.block = True

    def start(self, players):
        self.players = players
        g = Route(players)
        g.gold,g.paint = self.gold,self.paint
        g.parts,g.last_stage=self.parts,self.last_stage
        for r in g.riders:r.paint=self.paint
        self.begin(g)

    def begin(self, route):
        self.route, self.pops, self.new_best = route, [], False
        self.OVER = self.after(route)
        self.go("play")

    def after(self, route):
        """What the results screen offers next."""
        if route.over == "wrecked":
            return ["RIDE AGAIN", "MAIN MENU"]
        return ["BIKE SHOP" if isinstance(route, Traffic) else "HIT THE ROAD", "MAIN MENU"]

    def next_leg(self):
        """Delivery, then the highway, then deliveries in the next town."""
        old = self.route
        if isinstance(old, Traffic):
            new = Route(self.players, town=old.town + 1)
        else:
            new = Traffic(self.players, town=old.town)
        new.carry_on(old)
        if not isinstance(new, Traffic):
            if new.spares < (3 if self.players==1 else 5):new.spares += 1
        self.begin(new)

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
        if c.any("hop") or c.any("start") and self.mode != "pause":
            self.audio.play("menu")
            return items[self.i]
        return None

    def open_collection(self, index=0):
        self.route=None
        self.go("collection")
        self.i=index

    def practice_stage(self):
        index=self.i
        self.players=self.practice_players
        g=Traffic(self.players)
        g.paint,g.gold,g.parts=self.paint,self.gold,self.parts
        for r in g.riders:r.paint=self.paint
        road_events.enter_detour(g,index,True)
        self.begin(g)

    def update(self, dt):
        self.t += dt
        c = self.controls
        c.poll()
        if self.mode == "title":
            pick = self.menu(self.TITLE)
            if pick in ("1 RIDER", "2 RIDERS"):
                self.start(int(pick[0]))
            elif pick == "BONUS STAGES":
                self.open_collection()
            elif pick == "HOW TO PLAY":
                self.highway_help=False
                self.go("help")
            elif pick == "EXIT":
                self.quit()
        elif self.mode=="collection":
            self.i=(self.i+c.any("right")-c.any("left")+5*(c.any("down")-c.any("up")))%10
            if c.any("throw_r") or c.any("start"):self.go("title")
            elif c.any("bell"):self.practice_players=3-self.practice_players
            elif c.any("hop") and bonus.NAMES[self.i] in self.records:self.practice_stage()
        elif self.mode=="practice_done":
            if c.any("start") or c.any("throw_r"):self.open_collection(self.i)
            elif c.any("hop"):self.practice_stage()
        elif self.mode == "help":
            if c.any("left") or c.any("right"):
                self.highway_help=not self.highway_help
            elif any(c.any(a) for a in ("hop", "start", "throw_l", "throw_r")):
                self.go("title")
        elif self.mode == "play":
            self.play(dt)
        elif self.mode == "pause":
            pick = "RESUME" if c.any("start") else self.menu(self.PAUSE)
            if pick == "RESUME":
                self.go("play")
            elif pick == "RESTART":
                self.start(self.players)
            elif pick == "MAIN MENU":
                self.go("title")
            elif pick == "EXIT TO ARCADE":
                self.quit()
        elif self.mode == "shop":
            self.notice_time -= dt
            pick = self.menu(road_events.SHOP)
            if pick == "RIDE ON":
                self.next_leg()
            elif pick:
                self.notice = road_events.buy(self.route,self.i)
                self.notice_time = 1.2
                if self.paint != self.route.paint:
                    self.paint = self.route.paint
                    self.save()
        elif self.mode == "over":
            self.wait += dt
            if self.wait > 1.0:                        # so a throw in flight does not skip the results
                pick = self.menu(self.OVER)
                if pick == "RIDE AGAIN":
                    self.start(self.players)
                elif pick=="BIKE SHOP":
                    self.notice_time=0
                    self.go("shop")
                elif pick=="HIT THE ROAD":
                    self.next_leg()
                elif pick == "MAIN MENU":
                    self.go("title")
        self.audio.music(self.mode == "play")

    def play(self, dt):
        c, route = self.controls, self.route
        if c.any("start"):
            if route.practice:
                self.open_collection(route.stage.index)
                return
            self.go("pause")
            return
        steer = []
        for r in route.riders:
            sources = (0, 1) if self.players == 1 else (r.number,)
            held = {a: any(c.held[p][a] for p in sources) for a in ACTIONS}
            pressed = {a: any(c.pressed[p][a] for p in sources) for a in ACTIONS}
            steer.append((held["right"] - held["left"], held["up"] - held["down"]))
            if pressed["throw_l"]:
                route.throw(r, -1)
            if pressed["throw_r"]:
                route.throw(r, 1)
            if pressed["hop"]:
                route.hop(r)
            if pressed["bell"]:
                route.ring(r)
        before_bonus=getattr(route,"detour",None) is not None
        route.step(dt, steer)
        if before_bonus != (getattr(route,"detour",None) is not None):
            self.pops.clear()
        after_bonus=getattr(route,"detour",None) is not None
        if after_bonus and not before_bonus:
            self.last_stage=route.stage.index
            self.records.setdefault(bonus.NAMES[self.last_stage],0)
            self.save()
        if before_bonus and not after_bonus:
            name=bonus.NAMES[route.stage.index]
            self.records[name]=max(self.records.get(name,0),route.stage.result)
            self.save()
            if route.practice:
                self.go("practice_done")
                self.i=route.stage.index
                return
        if not route.practice and (route.gold != self.gold or route.parts!=self.parts):
            self.parts=route.parts
            self.gold,self.paint=route.gold,route.paint
            self.save()
        for name, u, v, text in route.events:
            self.audio.play(name)
            if text:
                self.pops.append([u, v, text, 1.1])
        route.events.clear()
        for p in self.pops:
            p[3] -= dt
        self.pops = [p for p in self.pops if p[3] > 0]
        if route.over:
            key = str(self.players)
            self.new_best = route.score > self.best[key]
            if self.new_best:
                self.best[key] = route.score
                self.save()
            self.OVER = self.after(route)
            self.go("over")

    # ---- drawing ------------------------------------------------------------------------------------
    def text(self, s, size, colour, pos, anchor="center"):
        f = self.fonts[size]
        back, front = f.render(s, False, INK), f.render(s, False, colour)
        r = front.get_rect(**{anchor: pos})
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (2, 2)):
            self.screen.blit(back, r.move(dx, dy))
        self.screen.blit(front, r)

    def draw(self):
        if self.mode in ("collection","practice_done"):
            if self.mode=="collection":bonus_art.collection(self)
            else:bonus_art.practice_result(self)
            pygame.display.flip()
            return
        if self.mode=="shop":
            ride_art.shop(self)
            pygame.display.flip()
            return
        if self.route and self.mode != "title":
            scene = traffic_art.road if isinstance(self.route, Traffic) else art.street
            view = scene(self.screen, self.route, self.route.cam, self.route.t)
            for u, v, text, left in self.pops:
                x, y = view.p(u, v, 46 + (1.1 - left) * 22)
                self.text(text, 20, YELLOW, (max(60, min(W - 60, x)), max(48, y)))
            if getattr(self.route,"detour",None) is None:arcade_ui.hud(self)
        if self.mode == "title":
            arcade_ui.title(self)
        elif self.mode != "play":
            if not self.route:
                self.screen.blit(arcade_ui.skyline(), (0, 0))
            arcade_ui.overlay(self)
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
                    if self.route.practice:self.open_collection(self.route.stage.index)
                    else:self.go("pause")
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
            with open(os.path.join(HERE, "route_8_error.log"), "w") as f:
                f.write(traceback.format_exc())
        except Exception:
            pass
        app.save()
        pygame.quit()
        raise


if __name__ == "__main__":
    main()
