"""Star Dog: Lucy leads the pack against the Squirrel Armada."""
import json
import math
import os
import sys
import traceback

import pygame

import controls_menu
import crew
import portraits
import view
import fireball
import finale
import flight_debug, biscuit_art, express_art
import edge_art
import entrance
import flight_art
import sortie_art
import laser_art
import dreams
import dream_art
import dream_mesh, caldera, caldera_art, crumb, crumb_art, undertow_art
import temple, temple_art
import twilight, ravine_art, tundra, tundra_art
import court_art
import all_range
import somnia
import boneyard, yard_art, tempest, storm_art, arcade_type
import cloud_art
from audio import Audio
from rules import FULL, World, MISSIONS
import mirage_art

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE = os.path.join(HERE, "star_dog_save.json")
W, H = view.W, view.H
WHITE, YELLOW, RED = (244, 244, 250), (255, 214, 60), (232, 60, 60)
GREY, INK, CYAN = (170, 174, 196), (14, 14, 30), (110, 210, 255)
ACTIONS = ("left", "right", "up", "down", "fire", "bomb", "boost", "brake", "rollL", "rollR", "start")
KEYS = {"left": (pygame.K_LEFT, pygame.K_a), "right": (pygame.K_RIGHT, pygame.K_d),
        "up": (pygame.K_UP, pygame.K_w), "down": (pygame.K_DOWN, pygame.K_s),
        "fire": (pygame.K_SPACE, pygame.K_RETURN), "bomb": (pygame.K_b,), "boost": (pygame.K_LSHIFT,),
        "brake": (pygame.K_LCTRL,), "rollL": (pygame.K_q,), "rollR": (pygame.K_e,),
        "start": (pygame.K_ESCAPE, pygame.K_p)}
P1_KEYS=dict(KEYS,left=(pygame.K_a,),right=(pygame.K_d,),up=(pygame.K_w,),down=(pygame.K_s,),
             fire=(pygame.K_SPACE,),start=(pygame.K_p,))
P2_KEYS=dict(left=(pygame.K_LEFT,),right=(pygame.K_RIGHT,),up=(pygame.K_UP,),down=(pygame.K_DOWN,),
             fire=(pygame.K_RETURN,),bomb=(pygame.K_SLASH,),boost=(pygame.K_RSHIFT,),brake=(pygame.K_RCTRL,),
             rollL=(pygame.K_COMMA,),rollR=(pygame.K_PERIOD,),start=(pygame.K_ESCAPE,))


class Bumpers:
    """One tap window per seat. A roll consumes both presses."""
    WINDOW_MS = 300

    def __init__(self):
        self.last_side = 0
        self.last_time = 0

    def read(self, held, pressed, now):
        side = held["rollR"] - held["rollL"]
        if held["rollR"] and held["rollL"]:
            self.last_side = 0
            return 0, 0
        if side and pressed["rollR" if side > 0 else "rollL"]:
            if side == self.last_side and now-self.last_time <= self.WINDOW_MS:
                self.last_side = 0
                return 0, side
            self.last_side, self.last_time = side, now
        return side, 0


class Controls:
    """Use all devices solo, or one pad and keyboard zone per seat."""

    def __init__(self):
        self.held = dict.fromkeys(ACTIONS, False)
        self.pressed = dict(self.held)
        self.x = self.y = 0.0
        self.block = True
        self.pads = []
        self.binds = controls_menu.DEFAULTS
        self.scan()

    def pads_for(self, seat=None):
        return self.pads if seat is None else self.pads[seat:seat+1]

    def scan(self):
        self.bumpers = Bumpers()
        self.pads = []
        for i in range(pygame.joystick.get_count()):
            stick, named = pygame.joystick.Joystick(i), None
            try:
                from pygame._sdl2 import controller
                controller.init()
                if controller.is_controller(i):
                    named = controller.Controller(i)
            except Exception:
                named = None
            self.pads.append((stick, named))

    def poll(self, seat=None):
        keys = pygame.key.get_pressed()
        mapping=KEYS if seat is None else (P1_KEYS,P2_KEYS)[seat]
        now = {a: any(keys[k] for k in mapping[a]) for a in ACTIONS}
        dx, dy = now["right"] - now["left"], now["down"] - now["up"]
        lx = ly = 0.0
        for stick, named in self.pads_for(seat):
            x = y = 0.0
            try:
                if named:
                    x = named.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
                    y = named.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
                    def direction(name):
                        return int(named.get_button(getattr(pygame,"CONTROLLER_BUTTON_DPAD_"+name)))
                    dx = direction("RIGHT") - direction("LEFT") or dx
                    dy = direction("DOWN") - direction("UP") or dy
                else:
                    if stick.get_numaxes() >= 2:
                        x, y = stick.get_axis(0), stick.get_axis(1)
                    if stick.get_numhats():
                        hx, hy = stick.get_hat(0)
                        x, y = hx or x, -hy or y
                controls_menu.apply(self.binds, controls_menu.down(stick, named), now)
            except pygame.error:
                continue
            now["left"] |= dx < 0 or x < -0.5
            now["right"] |= dx > 0 or x > 0.5
            now["up"] |= dy < 0 or y < -0.5
            now["down"] |= dy > 0 or y > 0.5
            if abs(x) > abs(lx) and abs(x) > 0.18:
                lx = x
            if abs(y) > abs(ly) and abs(y) > 0.18:
                ly = y
        # Menu threshold crossings must never become full-scale analog commands.
        def axis(v):
            return math.copysign(min(1,max(0,(abs(v)-.18)/.82)),v)
        self.x = float(dx) if dx else axis(lx)
        self.y = float(dy) if dy else axis(ly)
        if self.block:                                   # let go of everything after a screen change
            if not any(now.values()):
                self.block = False
            now = dict.fromkeys(ACTIONS, False)
        self.pressed = {a: now[a] and not self.held[a] for a in ACTIONS}
        self.held = now


class Radio:
    """Who is talking.  Messages queue up so nobody talks over anyone."""

    def __init__(self, audio):
        self.audio, self.queue, self.now, self.t = audio, [], None, 0.0

    def say(self, who, text, urgent=False):
        if urgent:
            self.queue.insert(0, (who, text))
            self.now = None
        elif len(self.queue) < 3:
            self.queue.append((who, text))

    def clear(self):
        self.queue, self.now = [], None

    def update(self, dt):
        if self.now:
            self.t += dt
            if self.t > 1.6 + len(self.now[1]) * 0.035:
                self.now = None
        if not self.now and self.queue:
            self.now, self.t = self.queue.pop(0), 0.0
            self.audio.play("radio")


class App:
    TITLE = ["SOLO FLIGHT", "LOCAL CO-OP", "HOW TO PLAY", "CONTROLS", "AIM", "EXIT"]
    PAUSE = ["RESUME", "CONTROLS", "AIM", "RETRY", "MAIN MENU", "EXIT TO ARCADE"]
    SAVE_OPTIONS = {
        "campaign": ["CONTINUE", "NEW GAME", "BACK"],
        "reset": ["CANCEL", "RESET CAMPAIGN"],
        "checkpoint": ["CONTINUE", "FROM START", "SYSTEM MAP"],
    }
    OVER = ["FLY AGAIN", "MAIN MENU"]
    HELP = [("STICK", "fly (buttons and up/down: CONTROLS)"), ("A", "fire (hold it down)"),
            ("B", "launch bomb / press again to detonate"), ("X", "boost"), ("Y / LT / RT", "brake"),
            ("X + BRAKE", "vertical U-turn in free flight"),
            ("LB / RB x2", "double tap to roll and deflect shots"),
            ("HOLD LB / RB", "bank, then steer into a sharper turn"), ("START", "pause"),
            ("", "Pink collars +12   Small bones +20   Big bones +45"),
            ("", "Lasers: single / twin / super / nova."),
            ("", "Shoot the squirrel on a wingman's tail to save them.")]

    def __init__(self, windowed=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("Star Dog")
        flags = pygame.SCALED | (pygame.RESIZABLE if windowed else pygame.FULLSCREEN)
        try:
            self.screen = pygame.display.set_mode((W, H), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((W, H))
        pygame.mouse.set_visible(False)
        self.fonts = {n: arcade_type.Face(n) for n in (16, 18, 22, 28, 40, 64)}
        self.audio = Audio()
        self.controls = Controls()
        self.partner = Controls()
        self.debug=flight_debug.Selector()
        self.code_prefix=()
        self.jump=0
        self.stage = 0
        self.pilots = ["lucy"]
        self.choices = [0,1]
        self.ready = [False,False]
        self.clock = pygame.time.Clock()
        self.save_data = {"best": 0, "flip": False}
        try:
            with open(SAVE) as f:
                self.save_data.update(json.load(f))
        except Exception:
            pass
        self.faces = portraits.make()
        self.scenery = view.Scenery()
        self.cam = view.Camera()
        self.radio = Radio(self.audio)
        self.models = {"drone": view.squirrel_ship(), "mine": view.mine(), "turret": view.turret(),
                       "chaser": view.squirrel_ship(), "arch": view.arch(), "ring": view.collar(), "poop":view.poop(), "smallbone":view.bone(),
                       "bone": view.bone(), "bombs": view.bomb_item(), "boss": view.boss_head(),
                       "paw": view.boss_paw(), "acorn": view.acorn()}
        self.ships = {who: view.ship(c["ship"], c["trim"]) for who, c in crew.CREW.items()}
        for sign in (-1,1):
            self.ships["whiskers"]+=view.gem(sign*3,1.2,-2,1,2.4,1.5,YELLOW)
            self.ships["whiskers"]+=view.box(sign*5,-.5,-1,.6,.7,6,(189,90,255))
        self.trees = {}
        self.mode, self.i, self.t, self.line, self.shown = "title", 0, 0.0, 0, 0.0
        self.world = World()
        self.warning, self.record = 0.0, False
        self.phrase = {}
        self.audio.start_music()

    # ---- moving between screens --------------------------------------------
    def save(self):
        if self.debug.campaign is not None:return
        try:
            with open(SAVE, "w") as f:
                json.dump(self.save_data, f)
        except Exception:
            pass

    def go(self, mode):
        self.code_prefix=()
        self.mode, self.i = mode, 0
        if mode in ("title", "route"):
            self.audio.start_music()
        self.controls.block = self.partner.block = True
        for pad in (self.controls, self.partner):
            pad.bumpers = Bumpers()

    def roster(self):
        return [k for k in crew.CREW if k not in ("whiskers","bogey") or self.save_data.get(k)]

    def brief(self):
        self.lines=dreams.BRIEFS[self.stage] or crew.BRIEFING
        self.line, self.shown = 0, 0.0
        self.go("brief")

    def campaign_menu(self):
        if self.save_data.get("cleared") or self.save_data.get("lasers") or any(
                k.startswith(level.key([])) for level in MISSIONS.values() for k in self.save_data):
            self.go("campaign")
        else:
            self.go("route")

    def select_mission(self):
        if self.stage in MISSIONS and self.checkpoint_key() in self.save_data:
            self.go("checkpoint")
        else:
            self.brief()

    def save_choice(self):
        pick=self.menu(self.SAVE_OPTIONS[self.mode])
        back=self.controls.pressed["bomb"]
        if self.mode=="checkpoint":
            if back or pick=="SYSTEM MAP":
                self.go("route")
                self.i=self.stage
            elif pick=="CONTINUE":
                self.launch()
            elif pick=="FROM START":
                self.save_data.pop(self.checkpoint_key(),None)
                self.save()
                self.brief()
        elif self.mode=="reset":
            if back or pick=="CANCEL":
                self.go("campaign")
            elif pick=="RESET CAMPAIGN":
                prefixes=tuple(level.key([]) for level in MISSIONS.values())
                self.save_data={k:v for k,v in self.save_data.items()
                                if k not in ("cleared","port","lasers","records") and not k.startswith(prefixes)}
                self.save()
                self.stage=0
                self.go("route")
        elif back or pick=="BACK":
            self.go("title")
        elif pick=="NEW GAME":
            self.go("reset")
        elif pick=="CONTINUE":
            self.go("route")
            self.i=next((i for i,m in MISSIONS.items() if m.key(self.pilots) in self.save_data),
                        somnia.next_planet(self))

    def checkpoint_key(self):
        return MISSIONS[self.stage].key(self.pilots)

    reveal=None

    def launch(self, fresh=False):
        self.reveal=None
        self.revealed=False
        import boss_comms
        self.intercept=boss_comms.Channel()
        self.world = World(seed=None if self.stage else 1,pilots=self.pilots,stage=self.stage)
        self.world.aim_assist=self.save_data.get("aim_assist",False)
        cleared=self.save_data.get("cleared",[])
        self.world.rank=len(cleared)
        if self.world.rift:
            self.world.rift.rock_shield=bool(self.save_data.get("bogey"))
        if self.stage in (7,8):
            other_sector=8 if self.stage==7 else 7
            self.world.ace_tier=2 if other_sector in cleared else 1
        for p in self.world.players:
            p.level=self.save_data.get("lasers",{}).get(p.who,1)
        if self.stage in MISSIONS:
            key=self.checkpoint_key()
            if fresh:
                self.save_data.pop(key,None)
                self.save()
            elif key in self.save_data:
                boneyard.restore(self.world,self.save_data[key])
        self.cam = view.Camera()
        self.trees = {}
        self.radio.clear()
        self.warning, self.record = 0.0, False
        if "whiskers" in self.pilots:self.radio.say("whiskers","Fine. I suppose I can save your dream.")
        self.audio.flight_music(self.world, preload=True)
        self.go("play")

    def main_menu(self):
        self.radio.clear()
        self.world = World(pilots=self.pilots,stage=self.stage)
        self.cam = view.Camera()
        self.go("title")

    # ---- update ------------------------------------------------------------
    def speak(self, key):
        if "whiskers" in self.pilots and key in ("praise","down","boss_head","win"):
            self.radio.say("whiskers",{"praise":"Acceptable. For a dog.","down":"Eight more where that came from.",
                "boss_head":"Look at that. No paws.","win":"Naturally. I supervised."}[key])
            return
        lines = crew.LINES.get(key)
        if not lines:
            return
        n = self.phrase.get(key, 0)
        self.phrase[key] = n + 1
        for who, text in (lines if key in ("boss",) else [lines[n % len(lines)]]):
            if who in self.pilots or self.world.wingmen.get(who):
                self.radio.say(who, text)

    def react(self, events):
        for name, detail in events:
            if name=="rescue_bogey":
                if not self.save_data.get("bogey"):
                    self.save_data["bogey"]=True
                    self.save()
                self.audio.play("bark")
            elif name=="laser_reset":
                self.save_data.setdefault("lasers",{})[detail]=1
                if self.stage in MISSIONS:
                    checkpoint=self.save_data.get(self.checkpoint_key())
                    if checkpoint:checkpoint["gear"][detail][0]=1
                self.save()
            elif name=="checkpoint":
                self.save_data[self.checkpoint_key()]=detail
                self.save()
                self.radio.clear()
                self.audio.play("ring")
            elif name=="route_radio":
                self.radio.say(*detail,urgent=True)
            elif name == "say":
                self.speak(detail)
            elif name == "help":
                self.radio.say(detail, crew.HELP[detail][0], urgent=True)
            elif name == "saved":
                self.radio.say(detail, crew.HELP[detail][1], urgent=True)
            elif name == "lost":
                self.radio.say(detail, crew.HELP[detail][2], urgent=True)
            elif name=="bomb_blast":
                self.cam.shake=.55
                self.audio.play("rupture")
            elif name == "hurt":
                self.cam.shake = 0.35
                self.audio.play("hurt")
            elif name=="tip":
                self.radio.say(self.pilots[0],detail,urgent=True)
            elif name == "boss":
                self.warning = .8 if self.stage else 3.0
            elif name == "won":
                if self.stage in MISSIONS:
                    self.save_data.pop(self.checkpoint_key(),None)
                    self.audio.start_music("victory")
                somnia.complete(self)
                if self.world.rift and self.world.rift.phase=="escape":
                    self.audio.start_music("victory")
                else:
                    self.speak("win")
                self.finish()
            elif name == "over":
                self.finish()
            else:
                self.audio.play(name)
                if self.stage==4 and temple.ENTRY<self.world.z<self.world.mission.end:
                    self.audio.echo(name)

    def finish(self):
        self.record = self.world.score > self.save_data["best"]
        if self.record:
            self.save_data["best"] = self.world.score
            self.save()

    def menu(self, items):
        c = self.controls.pressed
        move = c["down"] - c["up"]
        if move:
            self.i = (self.i + move) % len(items)
            self.audio.play("menu")
        if c["fire"] or (c["start"] and self.mode != "pause"):
            self.audio.play("menu")
            return items[self.i]
        return None

    def update(self, dt):
        self.t += dt
        c = self.controls
        paired = (self.mode=="select" and len(self.choices)==2) or (len(self.pilots)==2 and self.mode in ("play","pause"))
        paired = paired or self.mode=="controls"
        # Each player's own buttons apply in flight. Menus always use the standard ones.
        for seat,pad in enumerate((c,self.partner)):
            pad.binds=controls_menu.bindings(self.save_data,seat) if self.mode=="play" else controls_menu.DEFAULTS
        c.poll(0 if paired else None)
        if paired:
            self.partner.poll(1)
            if self.mode=="pause":
                for key in ACTIONS:
                    c.pressed[key] |= self.partner.pressed[key]
        if self.mode=="controls":
            self.setup.update(self,dt)
        elif self.mode=="debug":
            self.debug.update(self,c.pressed)
        elif self.mode == "title":
            self.code_prefix=flight_debug.code(self.code_prefix,c.pressed)
            if self.code_prefix==flight_debug.CODE:
                self.audio.play("ring")
                self.debug.open(self)
                return True
            pick = self.menu(self.TITLE)
            if pick=="LOCAL CO-OP":
                self.choices,self.ready=[0,1],[False,False]
                self.go("select")
            elif pick == "SOLO FLIGHT":
                self.choices,self.ready=[list(crew.CREW).index(crew.LEADER)],[False]
                self.go("select")
            elif pick == "HOW TO PLAY":
                self.go("help")
            elif pick == "CONTROLS":
                self.open_controls()
            elif pick == "AIM":
                self.toggle_aim()
            elif pick == "EXIT":
                return False
        elif self.mode == "select":
            names=self.roster()
            for i,controller in enumerate((c,self.partner) if paired else (c,)):
                hit=controller.pressed
                if hit["bomb"]:
                    if self.ready[i]:
                        self.ready[i]=False
                    else:
                        self.go("title")
                        return True
                elif not self.ready[i]:
                    shift=hit["right"]-hit["left"]
                    if shift:
                        self.choices[i]=(self.choices[i]+shift)%len(names)
                        self.audio.play("menu")
                    if hit["fire"] or hit["start"]:
                        if not paired or not self.ready[1-i] or self.choices[i]!=self.choices[1-i]:
                            self.ready[i]=True
                            self.audio.play("ring")
            if all(self.ready):
                self.pilots=[names[j] for j in self.choices]
                self.campaign_menu()
        elif self.mode in self.SAVE_OPTIONS:
            self.save_choice()
        elif self.mode=="route":
            somnia.update(self,dt)
        elif self.mode == "help":
            if c.pressed["fire"] or c.pressed["bomb"] or c.pressed["start"]:
                self.go("title")
        elif self.mode == "brief":
            self.shown += dt * 38
            text = self.lines[self.line][1]
            if c.pressed["start"]:
                self.launch()
            elif c.pressed["fire"]:
                if self.shown < len(text):
                    self.shown = len(text)
                else:
                    self.line, self.shown = self.line + 1, 0.0
                    if self.line >= len(self.lines):
                        self.line = 0
                        self.launch()
        elif self.mode=="credits":
            edge_art.advance(self,dt,c.pressed["start"])
        elif self.mode=="finale":
            finale.advance(self,dt,c.pressed["start"])
        elif self.mode == "play":
            if (c.pressed["start"] or (paired and self.partner.pressed["start"])) and self.world.state == "fly":
                self.go("pause")
                self.audio.pause_music(True)
                return True
            self.play(dt)
        elif self.mode == "pause":
            pick = self.menu(self.pause_options())
            if c.pressed["start"]:
                pick = "RESUME"
            if pick == "CONTROLS":
                self.open_controls()
            elif pick == "AIM":
                self.toggle_aim()
            elif pick:
                self.audio.pause_music(False)
                if pick == "RESUME":
                    self.go("play")
                elif pick=="PHASE SELECT":
                    self.debug.open(self)
                elif pick == "RETRY":
                    self.audio.stop_music()
                    if self.debug.campaign is not None:self.debug.launch(self)
                    else:self.launch()
                elif pick == "MAIN MENU":
                    self.main_menu()
                else:
                    return False
        elif self.mode == "over":
            self.world.step(dt)
            self.follow(dt)
            pick = self.menu(self.end_options())
            if pick=="PHASE SELECT":
                self.debug.open(self)
            elif pick=="RETRY":
                self.debug.launch(self)
            elif pick=="SYSTEM MAP":
                self.go("route")
                self.i=somnia.next_planet(self) if self.world.state=="won" else self.stage
            elif pick in ("CONTINUE","START OVER"):
                self.audio.stop_music()
                self.launch(fresh=pick=="START OVER")
            elif pick == "FLY AGAIN":
                self.audio.stop_music()
                self.launch()
            elif pick == "MAIN MENU":
                self.main_menu()
        return True

    def pause_options(self):
        if self.debug.campaign is not None:return self.PAUSE[:4]+["PHASE SELECT",self.PAUSE[-1]]
        return self.PAUSE

    def end_options(self):
        if self.debug.campaign is not None:return ["PHASE SELECT","RETRY"]
        if self.stage in MISSIONS and self.checkpoint_key() in self.save_data:
            return ["CONTINUE","SYSTEM MAP","START OVER"]
        return ["SYSTEM MAP"]+self.OVER

    def toggle_aim(self):
        enabled=not self.save_data.get("aim_assist",False)
        self.world.aim_assist=self.save_data["aim_assist"]=enabled
        self.save()

    def open_controls(self):
        self.setup=controls_menu.Screen(self.mode)
        self.go("controls")

    def play(self, dt):
        c, w = self.controls, self.world
        now = pygame.time.get_ticks()
        if self.reveal is not None:
            entrance.advance(self,dt)
            return
        def command(pad,seat):
            bank, roll = pad.bumpers.read(pad.held, pad.pressed, now)
            return dict(steer=pad.x,climb=pad.y if controls_menu.flipped(self.save_data,seat) else -pad.y,
                        bank=bank,roll=roll,fire=pad.held["fire"],
                        bomb=pad.pressed["bomb"],boost=pad.held["boost"],brake=pad.held["brake"])
        if self.stage==13 and w.mission.scene>.45 and c.pressed["fire"]:
            w.mission.scene=100
        events=w.step(dt, **command(c,0),second=command(self.partner,1) if len(w.players)==2 else None)
        if w.stage==7 and w.encounter and w.encounter.phase=="intro" and c.pressed["fire"] and w.encounter.clock>.4:
            w.encounter.clock=8.3
        if w.state=="fly":
            self.audio.flight_music(w)
        self.react(events)
        storm = entrance.storm_ahead(w)
        if storm:
            storm.shown = True
            self.radio.clear()
            self.reveal = 0.
            self.warning = 0.
        if not self.revealed and entrance.ready(w) and not (self.stage==9 and w.mission.parts):
            self.revealed=True
            self.reveal=0.
            self.warning=0.
            self.audio.play("radio")
        if finale.triggered(w,events):
            self.finale_time=0
            self.go("finale")
            return
        self.warning = max(0.0, self.warning - dt)
        self.radio.update(dt)
        self.intercept.update(self,dt)
        self.follow(dt)
        if w.rift and w.rift.phase=="escape":
            if w.end_wait>=4.3 or (w.end_wait>1 and c.pressed["start"]):
                if self.debug.campaign is not None:self.debug.open(self)
                else:
                    self.go("route")
                    self.i=somnia.next_planet(self)
        elif self.stage==6 and w.state=="won":
            if w.end_wait>10 or (w.end_wait>1 and c.pressed["start"]):
                self.go("over")
        elif w.state != "fly" and w.end_wait > (4.0 if w.state == "won" else 1.6):
            self.go("over")

    # Solo chase distance in world units. Co-op frames both ships separately.
    rail_distance=41

    def follow(self, dt):
        w, cam = self.world, self.cam
        cam.shake = max(0.0, cam.shake - dt)
        jolt = math.sin(self.t * 70) * cam.shake * 4
        cam.x = w.x * 0.72 + jolt
        cam.y = w.y * 0.72 + 13 + jolt * 0.5
        cam.z = w.z - self.rail_distance
        if self.stage==1:
            depth=tundra.cold(w.z)
            cam.x+=.17*depth*w.x
            cam.z-=9*depth
        if self.stage==2:
            extra=crumb.expansion(w.z)
            cam.x+=extra*.12*w.x
            cam.y+=extra*.16*(w.y-30)
            cam.z-=extra*12
        # Maintain the ship's vertical framing at the standard cruising height.
        cam.y += (self.rail_distance-34)*.2
        if len(w.players)==2:
            live=[p for p in w.players if p.lives] or w.players
            cam.x=sum(p.x for p in live)/len(live)+jolt
            cam.y=sum(p.y for p in live)/len(live)+7+jolt*.5
            cam.z=w.z-max(55,abs(live[0].x-live[-1].x)*.82+13,abs(live[0].y-live[-1].y)*1.65+30)

        if self.stage==9 and w.mission.section and not w.encounter:
            m=w.mission
            if m.car==0 and m.clock<6:
                f=1-m.clock/6
                f=f*f*(3-2*f)
                cam.z+=f*695
                cam.x+=(65-cam.x)*f
                cam.y+=18*f
        if w.rift and w.rift.phase in ("fight","escape"):
            cam.y+=7*(min(1,w.rift.clock*2) if w.rift.phase=="fight" else max(0,1-w.rift.clock))
        if w.encounter and len(w.players)==1:
            f=1 if w.boss_round>1 else min(1,w.boss.t*1.5)
            cam.y+=(w.y+11.5-cam.y)*f
            cam.z-=6*f

    # ---- drawing -----------------------------------------------------------
    def text(self, s, size, colour, pos, anchor="center"):
        font = self.fonts[size]
        img = font.render(s, True, colour)
        rect = img.get_rect(**{anchor: pos})
        self.screen.blit(font.render(s, True, INK), rect.move(1, 1))
        self.screen.blit(img, rect)

    def panel(self, rect, alpha=170):
        self.screen.blit(flight_art.panel(rect[2],rect[3],alpha),rect[:2])

    def vertical_views(self,paint):
        # Keep projection and depth-buffer coordinates native. Take the centre
        # 240 columns of each view without stretching the artwork or sights.
        screen,cam=self.screen,self.cam
        if not hasattr(self,"viewport"):
            self.viewport=screen.copy()
        try:
            for i,p in enumerate(self.world.players):
                # Only the middle is shown, plus the corners a banking view swings in.
                roll=math.radians(min(30,abs(p.horizon)+6))
                half=math.ceil(120*math.cos(roll)+135*math.sin(roll))+4
                view.WINDOW=(240-half,240+half)
                self.screen=self.viewport
                self.screen.fill(INK)
                paint(i,p)
                screen.blit(self.screen,(i*240,0),(120,0,240,H))
        finally:
            self.screen,self.cam=screen,cam
            view.WINDOW=(0,W)
        screen.fill(INK,(239,0,2,H))

    def split_route(self):
        w=self.world
        if len(w.players)!=2 or not all(p.lives for p in w.players):return False
        if self.stage==6:return True
        if w.encounter:return False
        if self.stage==5:return True
        if self.stage==4:return 3900<w.z<w.mission.end+150
        if self.stage==1:return tundra.START-250<w.z<tundra.END+220
        if self.stage==2:return crumb.START-420<w.z<crumb.END or w.rift.phase=="drift"
        if self.stage==3:return caldera.START-420<w.z<caldera.END
        if self.stage==10:return bool(w.mission.gates)
        if self.stage==11:return bool(w.mission.bridges or w.mission.spouts)
        if self.stage==12:return w.mission.section==1
        if self.stage==13:return any(g[1]=="fork" for g in w.mission.gates)
        return False

    def rail_view(self,i,p):
        cam=self.cam=view.Camera()
        cam.x=p.x*.91
        cam.y=p.y*.83+12
        cam.z=p.z-54
        self.world_view(p)
        self.sights(i,p)

    def world_view(self,pilot=None):
        w, cam, surf = self.world, self.cam, self.screen
        view.begin_scene(cam)
        cam.whiteout=tundra.cold(w.z) if self.stage==1 else 0
        if self.stage==13:
            edge_art.route(self)
        elif self.stage==12:
            mirage_art.background(surf,cam,w)
        elif self.stage==11:
            storm_art.ocean(surf,0,130,w.time,True)
        elif self.stage==10:
            yard_art.route(surf,cam,w)
        elif self.stage==7:
            court_art.kingdom(surf,cam,self.t)
        elif self.stage==6:
            if w.encounter:twilight.landscape(surf,cam,self.t,w.encounter)
            else:ravine_art.draw(surf,cam,w)
        elif self.stage==1 and tundra.START-940<w.z<tundra.END+435:
            tundra_art.scene(surf,cam,w)
        elif self.stage==3 and caldera.START-1600<=w.z<caldera.END+55:
            caldera_art.scene(surf,cam,w)
        elif self.stage==5 and 4020<w.z<25900 and not w.encounter:
            surf.fill(INK)
        elif self.stage==2 and w.rift.in_undertow:
            pass  # The Undertow supplies its own sky and debris.
        elif self.stage:
            dream_art.landscape(surf,cam,self.stage,self.t)
        else:
            self.scenery.draw(surf,cam)

        if self.stage==2:
            crumb_art.draw_field(surf,cam,w)
            undertow_art.scene(self)
        observer=pilot or next((p for p in w.players if p.lives),w)
        if self.stage==4 and not w.encounter:
            temple_art.scene(self,observer)
        if self.stage==9:express_art.scene(self)
        elif self.stage==5:biscuit_art.scene(self,observer)
        elif self.stage!=4 or w.z<3700:sortie_art.broadside(self)
        def visible(obj):
            return not hasattr(obj,"passage") or obj.passage==getattr(observer,'passage',None)
        for t in w.things + w.foe_shots:
            if not visible(t):continue
            p = cam.project(t.x, 0, t.z)
            if self.stage not in (2,5,10) and p and getattr(t, "kind", "shot") not in ("tree", "arch", "turret","target","tracer") and t.z - cam.z < 300:
                size = max(2, int(p[2] * (5 if hasattr(t, "kind") else 2)))
                pygame.draw.ellipse(surf, (30, 64, 70), (p[0] - size, p[1] - size / 4, size * 2, size / 2))

        draw = []                                         # (z, function) so near things cover far ones
        if self.stage==12:
            mirage_art.route(self,draw)
        if self.stage==11:
            storm_art.route(self,draw)
        if self.stage==10:
            for gate in w.mission.gates:
                if 10<gate[0]-cam.z<view.FAR:
                    draw.append((gate[0],lambda g=gate:yard_art.gate(surf,cam,w,g)))
        if w.stage==6 and w.encounter:
            for gate in w.encounter.gates:
                draw.append((gate[0],lambda g=gate:twilight.course(surf,cam,w.encounter,g)))
        for t in w.things:
            if self.stage==9 and hasattr(t,'device'):continue
            if self.stage==5 and (hasattr(t,'device') or t.kind in ('biscuit','ultimate')):continue
            if visible(t) and not hasattr(t,"relic"):draw.append((t.z, lambda t=t: self.draw_thing(t)))
        for s in w.foe_shots:
            if not visible(s):continue
            if getattr(s,"kind",None)=="thrown":
                view.draw_model(surf,cam,dream_mesh.rock(5),s.x,s.y,s.z,roll=w.time*4,scale=9)
                continue
            if hasattr(s,"trash"):
                draw.append((s.z,lambda s=s:view.draw_model(surf,cam,twilight.rubbish(s.trash),s.x,s.y,s.z,
                                                         yaw=self.t*3,roll=self.t*5)))
                continue
            if hasattr(s,"skin"):
                draw.append((s.z,lambda s=s:dream_mesh.projectile(surf,cam,s,self.t)))
                continue
            draw.append((s.z, lambda s=s: view.draw_model(surf, cam, self.models["acorn"], s.x, s.y, s.z,
                                                          yaw=self.t * 7, roll=self.t * 9)))
        for s in w.shots:
            if not visible(getattr(s,'owner',None)):continue
            view.effect(cam,s.z-cam.z,lambda s=s:self.draw_laser(s))
        for b in w.blasts:
            if self.stage==4 and len(b)>6 and b[6]!=getattr(observer,'passage',None):continue
            fireball.draw(surf,cam,b)
        for p in w.players:
            if p.bomb and visible(p.bomb):
                laser_art.bomb(surf,cam,p.bomb)
        def wingman(who,x,y,z):
            view.draw_model(surf,cam,self.ships[who],x,y,z)
            flight_art.jets(surf,cam,x,y,z,0,0,0,self.t)
        for k, who in enumerate(w.wingmen):            # the pack flies beside you at the start
            if w.wingmen[who] and w.z < 320:
                side, drop = ((-17, -2), (17, -2), (-30, 6))[k]
                if len(w.players)==2:
                    side,drop=((-26,5),(26,5))[k]
                z = w.z + 4 - k * 2 + max(0.0, w.z - 190) * 2.4
                draw.append((z, lambda who=who, z=z, side=side, drop=drop: wingman(
                    who, side, 22 + drop + math.sin(self.t * 2 + side), z)))
        if w.state != "over":
            for p in w.players:
                if self.stage==5 and pilot and p.lane!=pilot.lane and 4630<w.z<6090:continue
                if self.stage==4 and pilot and p is not pilot and w.mission.separate():continue
                if p.lives and (pilot is None or p is pilot or abs(p.x-pilot.x)>14 or abs(p.y-pilot.y)>9):
                    draw.append((w.z,lambda p=p:self.draw_player(p)))
        for _, paint in sorted(draw, key=lambda d: -d[0]):
            paint()
        view.end_scene(surf,cam)
        if self.stage==1:tundra_art.snow(surf,w)
        if self.stage==12:
            mirage_art.dust(self)
        if self.stage==11:
            storm_art.rain(surf,w.time)
        live=[pilot] if pilot else [p for p in w.players if p.lives]
        self.rail_tilt=sum(p.horizon for p in live)/max(1,len(live))
        if self.stage==4 and live:self.rail_tilt=max(-5,min(5,self.rail_tilt+5*temple.bank(live[0])))
        view.tilt_scene(surf,self.rail_tilt)
        flight_art.airflow(surf,live)
        if self.stage==4:temple_art.status(self,observer)
        if self.stage==1 and live:tundra_art.glass(surf,live[0],pilot is not None)

    def draw_thing(self, t):
        surf, cam = self.screen, self.cam
        tint = (255, 255, 255) if t.flash > 0.07 and int(self.t * 15) % 2 else None      # a blink, not a whiteout
        if hasattr(t,'style'):
            sortie_art.paint(self,t,tint)
            return
        if self.stage==12 and mirage_art.obstacle(self,t,tint):
            return
        if self.stage==11 and t.kind=="turret":
            storm_art.destroyer(surf,cam,t.x,t.z,self.t,0)
            return
        if t.kind=="boulder":
            caldera_art.boulder(surf,cam,self.world,t)
            return
        if t.kind=="target":
            return
        if self.stage in (8,9) and t.kind=="drone":
            view.draw_model(surf,cam,cloud_art.fighter(1 if self.stage==9 else 4),t.x,t.y,t.z,yaw=math.pi,tint=tint)
            return
        if self.stage==7 and t.kind in ("drone","mine","arch"):
            if t.kind=="arch":
                model=dream_art.obstacle(4,"arch",0)
            elif t.kind=="mine":
                model=court_art.yarn()
            else:
                model=court_art.mouse() if t.home[1]==17 else court_art.fish()
            view.draw_model(surf,cam,model,t.x,t.y,t.z,roll=t.t*3 if t.kind=="mine" else 0,tint=tint)
            return
        if self.stage and t.kind=="boss":
            if self.stage==7:
                return
            elif self.stage==6:
                twilight.quarry(surf,cam,self.world.encounter)
            else:
                dream_mesh.boss(surf,cam,self.world.encounter)
            return
        if self.stage==2 and t.kind=="mine":
            view.draw_model(surf,cam,dream_mesh.rock(int(t.x)%16),t.x,t.y,t.z,
                            yaw=t.t*.65,roll=t.t*.31,scale=6,tint=tint)
            return
        if self.stage and (t.kind in ("arch","tree") or (self.stage==3 and t.kind=="mine")):
            model=dream_art.obstacle(self.stage,t.kind,int(getattr(t,"tall",0)))
            view.draw_model(surf,cam,model,t.x,t.y,t.z,tint=tint)
            return
        if t.kind == "tree":
            key = int(t.tall)
            if key not in self.trees:
                self.trees[key] = view.tree(key)
            view.draw_model(surf, cam, self.trees[key], t.x, 0, t.z, tint=tint)
        elif t.kind == "arch":
            view.draw_model(surf, cam, self.models["arch"], t.x, 0, t.z)
        elif t.kind == "friend":
            view.draw_model(surf, cam, self.ships[t.who], t.x, t.y, t.z, roll=math.sin(t.t * 2.4) * 0.8)
            flight_art.jets(surf,cam,t.x,t.y,t.z,math.sin(t.t*2.4)*.8,0,0,self.t)
            p = cam.project(t.x, t.y + 7, t.z)
            if p:
                self.text(crew.CREW[t.who]["name"], 16, crew.CREW[t.who]["colour"], (p[0], p[1]))
        else:
            yaw = {"smallbone":self.t*3,"poop":math.sin(self.t*3)*.36,"mine": self.t * 2, "bone": self.t * 3, "bombs": self.t * 2}.get(t.kind, 0.0)
            roll = math.sin(t.t * 2) * 0.35 if t.kind == "drone" else 0.0
            view.draw_model(surf, cam, self.models[t.kind], t.x, t.y, t.z, yaw=yaw, roll=roll, tint=tint,
                            scale={"smallbone":.6,"boss": 1.6, "paw": 1.25, "drone": 1.15}.get(t.kind, 1.0))
            if t.kind in ("poop","bone","smallbone","bombs") and 12<t.z-cam.z<195:
                x,y,k=cam.project(t.x,t.y,t.z)
                tag={"poop":"LASER UP","bone":"+45","smallbone":"+20","bombs":"BOMB"}[t.kind]
                self.text(tag,16,YELLOW,(x,y-7*k-6))
                for j in range(3):
                    a=self.t*3+j*2.1
                    u,v=x+math.cos(a)*7*k,y+math.sin(a)*6*k
                    pygame.draw.line(surf,YELLOW,(u-2,v),(u+2,v))
                    pygame.draw.line(surf,WHITE,(u,v-2),(u,v+2))
            if t.kind == "chaser":
                p = cam.project(t.x, t.y, t.z)
                if p and int(self.t * 6) % 2:
                    r = int(10 * p[2])
                    pygame.draw.rect(surf, RED, (p[0] - r, p[1] - r, r * 2, r * 2), 1)

    def draw_player(self,w):
        surf, cam = self.screen, self.cam
        p = cam.project(w.x, 0, w.z)
        if p and self.stage not in (2,5,10):
            pygame.draw.ellipse(surf, (26, 56, 62), (p[0] - 34, p[1] - 5, 68, 10))
        if w.safe > 1.0 and int(self.t * 12) % 2:
            return
        view.draw_model(surf, cam, self.ships[w.who], w.x, w.y, w.z, roll=w.roll,
                        yaw=w.vx / 62 * 0.18, pitch=w.vy / 46 * 0.22)
        if self.stage==1:tundra_art.ice(surf,cam,w)
        laser_art.muzzle(surf,cam,w,w.x,w.y,w.z,w.vx/62*.18,w.vy/46*.22)
        flight_art.jets(surf,cam,w.x,w.y,w.z,w.roll,w.vx/62*.18,w.vy/46*.22,self.t,w.speed>110)
        if len(self.world.players)==2 and not self.split_route():
            i=self.world.players.index(w)
            label=cam.project(w.x,w.y,w.z)
            if label:
                x,y,k=label
                self.text("P%d"%(i+1),16,(CYAN,YELLOW)[i],(x+(i*2-1)*5*k,y-4*k))
        q=cam.project(w.x,w.y,w.z)
        if q:
            view.effect(cam,w.z-cam.z-9,lambda:flight_art.maneuver(surf,w,*q))

    def draw_laser(self, s):
        a = self.cam.project(*s.at_z(s.z))
        length=(0,.022,.026,.031,.035)[s.level]
        b = self.cam.project(*s.at_z(s.z-s.vz*length))
        if s.level>1:
            laser_art.bolt(self.screen,a,b,s.level)
        elif a and b:
            pygame.draw.line(self.screen,laser_art.COLORS[1],a[:2],b[:2],max(2,int(a[2]*.7)))
            pygame.draw.line(self.screen, (230, 255, 240), a[:2], b[:2], 1)

    def sights(self,i,p):
        w,surf=self.world,self.screen
        if p.lives and w.state=="fly" and not (w.stage==7 and w.encounter and w.encounter.life==2):
            for far,(points,assisted) in enumerate(p.range_marks()):
                marks=[view.tilt_point(self.cam.project(*point),self.rail_tilt) for point in points]
                left,right=sorted((marks[0][0],marks[-1][0]))
                x,y=round((left+right)/2),round((marks[0][1]+marks[-1][1])/2)
                r=4 if far else 7
                width=max(r,math.ceil((right-left)/2)+2)
                height=max(r,math.ceil(abs(marks[0][1]-marks[-1][1])/2)+2)
                rect=(x-width,y-height,2*width+1,2*height+1)
                pygame.draw.rect(surf,(90,255,150) if i==0 else YELLOW,rect,1)
                if assisted:
                    pygame.draw.circle(surf,RED,(x,y),1)
    def pilot_panels(self):
        """Each pilot's corner panel and the score."""
        w, surf = self.world, self.screen
        for i,p in enumerate(w.players):
            col=(CYAN,YELLOW)[i]
            x=6 if not i else W-151
            self.panel((x,4,145,45),219)
            self.text("P%d  %s"%(i+1,crew.CREW[p.who]["name"]),16,col,(x+6,14),"midleft")
            if p.lives:laser_art.gauge(surf,x+77,10,p.level)
            self.text("x%d  B%d"%(p.lives,p.bombs) if p.lives else "OUT",16,WHITE,(x+138,14),"midright")
            for j,(label,value,tone) in enumerate([("SHIELD",p.health/FULL,(90,225,120) if p.health>30 else RED),
                                                   ("BOOST",p.boost,RED if p.boost_locked else CYAN)]):
                y=26+j*12
                self.text(label,16,GREY,(x+6,y),"midleft")
                surf.fill((51,52,83),(x+52,y-3,85,6))
                surf.fill(tone,(x+52,y-3,int(85*value),6))
                for k in range(1,10):
                    surf.fill(INK,(x+52+int(8.5*k),y-3,1,6))
            if p.timer>0 and p.lives:
                self.text(p.toast,18,YELLOW,(x+72,60))
        self.text(f"{w.score:06d}",22,WHITE,(240,42) if len(w.players)>1 else (430,18))

    def hud(self,split=False):
        w, surf = self.world, self.screen
        if not split and not (self.stage==9 and w.mission.section and not w.mission.car and w.mission.clock<6):
            for i,p in enumerate(w.players):self.sights(i,p)
        self.pilot_panels()
        if w.boss and not w.boss.dead:
            self.text(dreams.STAGES[self.stage][1], 18, WHITE, (W // 2, 12))
            if self.stage==7:
                return
            pygame.draw.rect(surf, INK, (W // 2 - 80, 20, 160, 9))
            pygame.draw.rect(surf, RED, (W // 2 - 78, 22, int(156 * w.boss_health()), 5))
        else:
            if self.stage==2:crumb_art.hud(self)
            if self.stage==3:caldera_art.hud(self,split)
            if self.stage==6:ravine_art.hud(self)
            if self.stage==13:edge_art.hint(self)
            if self.stage==12:mirage_art.route_hud(self)
            if self.stage!=13 and not (w.rift and w.rift.phase=="fight") and not (w.stage==1 and tundra.START<=w.z<tundra.END):
                self.text(w.mission.name() if self.stage in (4,5) else MISSIONS[self.stage].NAMES[w.mission.section] if self.stage in (10,12) else ("MIDNIGHT EXPRESS" if self.stage==9 and w.mission.section else dreams.STAGES[self.stage][0]),16,WHITE,(240,26))
            if self.stage==10:
                yard_art.route_hud(self)
            if self.stage==11:
                if any(0<z-w.z<400 for z in w.mission.bridges):
                    self.text("FLY UNDER THE BRIDGE",18,YELLOW,(240,60))
                elif any(0<z-w.z<360 for z,x in w.mission.spouts):
                    self.text("WATERSPOUT",18,YELLOW,(240,60))
            if not (w.rift and w.rift.in_undertow) and not (w.stage==1 and tundra.START<=w.z<tundra.END):
                pygame.draw.rect(surf, (60, 60, 90), (W // 2 - 60, 12, 120, 4))
                pygame.draw.rect(surf, YELLOW, (W // 2 - 60, 12, int(120 * (express_art.progress(w) if self.stage==9 else min(1.0,w.z/w.boss_at))), 4))

        if self.stage==9:express_art.hud(self)
        if self.stage==5:biscuit_art.hud(self)
        if self.stage==1:tundra_art.hud(self,split)
        if self.stage==2:undertow_art.hud(self)
        e=w.encounter
        if e and w.state=="fly" and self.stage==6:
            twilight.hud(self,e)
        elif e and w.state=="fly" and self.warning<=0 and not w.retreat:
            hint={"show":"WATCH THE BALL","shuffle":"FOLLOW THE COVER","choose":"BREAK THE COVER",
                  "orb":"SHOOT THE BALL","core":"CORE EXPOSED"}.get(e.phase,"")
            if e.stage==4:
                if e.phase=="show" and e.round==2:hint="ONLY THE REAL BALL PULSES GOLD"
                if e.phase=="shuffle" and e.jump:hint="FOLLOW THE GOLD TRAIL"
                if e.phase=="tennis":hint="CATCH THE TENNIS BALL"
            if e.stage==2:
                hint="SUCTION   /   LAUNCH BOMB" if e.pull else "ARMORED   /   SHOOT JUNK FOR BOMBS"
            if e.stage==3:
                if e.phase=="charge":
                    pygame.draw.rect(surf,INK,(189,32,102,6))
                    pygame.draw.rect(surf,(80,238,255),(190,33,int(100*e.clock/2.25),4))
                hint={"valves":"BREAK THE VALVES","pivot":"PRESSURE RISING","charge":"TRACKING  /  KEEP MOVING",
                      "jet":"DODGE THE JET","guns":"HIT THE ROTATING GUNS"}[e.phase]
            if hint:
                self.text(hint,18,YELLOW,(240,75 if any(p.timer>0 for p in w.players) else 59))
        if self.warning > 0 and int(self.t * 5) % 2:
            self.text("WARNING!", 64, RED, (W // 2, 70))
        self.radio_box()

    def radio_box(self):
        if not self.radio.now:
            return
        who, text = self.radio.now
        if self.world.encounter or (self.stage==2 and (crumb.START-420<self.world.z<crumb.END+250 or self.world.rift.phase=="drift")):
            self.panel((14,246,452,23),218)
            self.text(crew.CREW[who]["name"],16,CYAN,(23,257),"midleft")
            self.text(text,16,WHITE,(86,257),"midleft")
            return
        self.radio_panel(who,text,self.radio.t,6,H-66)

    def radio_panel(self,who,text,elapsed,x,y,compact=False):
        talking=elapsed<len(text)*.03 and int(elapsed*9)%2
        if isinstance(who,str):
            name,tone=crew.CREW[who]["name"],crew.CREW[who]["colour"]
            unmasked=who=="whiskers" and self.stage==13 and getattr(self.world.encounter,"life",0)==9
            face=self.faces["tabby" if unmasked else who][int(talking)]
        else:
            import cloud_art
            name,tone=cloud_art.NAMES[who],cloud_art.RED
            face=cloud_art.badge(who,talking)
        size,width=(30,374) if compact else (52,310)
        self.panel((x,y,width,size+8),225)
        for n in range(26):
            h=round(2+4*abs(math.sin(self.t*10+n*1.7)))
            self.screen.fill(CYAN,(x+width-92+n*3,y+14-h,2,h))
        self.screen.blit(pygame.transform.scale(face,(size,size)),(x+4,y+4))
        pygame.draw.rect(self.screen,tone,(x+4,y+4,size,size),1)
        left=x+size+12
        self.text(name,16 if compact else 18,tone,(left,y+11),"midleft")
        self.wrap(text[:int(elapsed*45)+1],16 if compact else 18,WHITE,
                  left,y+(19 if compact else 24),width-size-18)

    def wrap(self, text, size, colour, x, y, width):
        line, font = "", self.fonts[size]
        for word in text.split():
            trial = (line + " " + word).strip()
            if font.size(trial)[0] > width and line:
                self.text(line, size, colour, (x, y), "topleft")
                line, y = word, y + font.get_linesize()
            else:
                line = trial
        if line:
            self.text(line, size, colour, (x, y), "topleft")

    def options(self, items, top):
        for n, item in enumerate(items):
            if item=="AIM":
                item="AIM ASSIST "+("ON" if self.save_data.get("aim_assist") else "OFF")
            picked = n == self.i
            if picked:
                y=top+n*19
                pygame.draw.polygon(self.screen,(37,77,124),[(152,y+8),(161,y-9),(328,y-9),(319,y+8)])
                pygame.draw.line(self.screen,CYAN,(161,y-9),(328,y-9))
            self.text(("> " if picked else "") + item + (" <" if picked else ""), 22,
                      YELLOW if picked else WHITE, (W // 2, top + n * 19))

    def draw_title(self):
        import orbit_title
        orbit_title.draw(self)

    def draw(self):
        surf = self.screen
        if self.mode=="controls":
            self.setup.draw(self)
        elif self.mode=="debug":
            self.debug.draw(self)
        elif self.mode == "title":
            self.draw_title()
        elif self.mode=="credits":
            edge_art.credits(self)
        elif self.mode=="finale":
            finale.draw(self)
        elif self.mode=="over" and self.world.state=="won":
            somnia.victory(self)
        elif self.mode in self.SAVE_OPTIONS:
            self.scenery.draw(surf,self.cam)
            self.panel((37,33,406,204),240)
            if self.mode=="campaign":
                heading="SOMNIA SYSTEM"
                info=f"{len(self.save_data.get('cleared',[]))} / {len(dreams.STAGES)} PLANETS CLEARED"
                hint="Continue opens the system map."
            elif self.mode=="reset":
                heading="NEW GAME?"
                info="Clears all solo and co-op checkpoints,"
                hint="planet progress and laser upgrades."
            else:
                heading=dreams.STAGES[self.stage][0]
                level=MISSIONS[self.stage]
                info="SAVED  /  "+level.NAMES[self.save_data[self.checkpoint_key()]["section"]]
                hint="From Start clears this crew's checkpoint here."
            self.text(heading,28,YELLOW,(240,59))
            self.text(info,18,CYAN,(240,89))
            self.text(hint,16,WHITE,(240,108))
            self.options(self.SAVE_OPTIONS[self.mode],145)
            self.text("A  SELECT      B  BACK",16,CYAN,(240,216))
        elif self.mode=="route":
            somnia.draw(self)
        elif self.mode=="select":
            self.scenery.draw(surf,self.cam)
            solo=len(self.choices)==1
            self.text("LUCY'S DREAM" if solo else "CHOOSE YOUR PILOTS",40,YELLOW,(240,29))
            self.text("CHOOSE YOUR PILOT" if solo else "LEFT / RIGHT    A  READY    B  BACK",18,WHITE,(240,54))
            roster=self.roster()
            for j,who in enumerate(roster):
                pitch=476//len(roster)
                width=pitch-4
                x=4+j*pitch
                mid=x+width//2
                self.panel((x,72,width,151),230)
                surf.blit(pygame.transform.scale(self.faces[who][int(j in self.choices)],(width-16,)*2),(x+8,79))
                if len(roster)==6:
                    camera=view.Camera()
                    camera.x=(240-mid)/1.7
                    camera.y=(164-135)/1.7
                    camera.z=-view.FOCAL/1.7
                    view.draw_model(surf,camera,self.ships[who],0,0,0,yaw=.5,pitch=.38,roll=.12)
                self.text(crew.CREW[who]["name"],18,WHITE,(mid,188))
                if solo:
                    self.text("PACK LEADER" if who==crew.LEADER else "GUEST" if who=="whiskers" else "WINGMAN",16,
                              YELLOW if who==crew.LEADER else GREY,(mid,206))
                for i,choice in enumerate(self.choices):
                    if j==choice:
                        col=(CYAN,YELLOW)[i]
                        pygame.draw.rect(surf,col,(x+3+i*2,74+i*2,width-6-i*4,146-i*4),2)
                        if not solo:self.text("P%d"%(i+1),18,col,(mid-21+42*i,206))
            if solo:
                self.panel((70,230,340,29),227)
                self.text("LEFT / RIGHT    A  SELECT    B  BACK",18,WHITE,(240,244))
            for i,ready in enumerate(self.ready if not solo else []):
                label="READY" if ready else ("TAKEN" if self.ready[1-i] and self.choices[0]==self.choices[1] else "SELECT")
                self.text("P%d  /  %s"%(i+1,label),22,(CYAN,YELLOW)[i],(120+240*i,244))
        elif self.mode == "help":
            self.scenery.draw(surf, self.cam)
            self.panel((30, 12, W - 60, H - 24), 205)
            self.text("HOW TO PLAY", 40, YELLOW, (W // 2, 32))
            for n, (key, what) in enumerate(self.HELP):
                self.text(key, 18, CYAN, (150, 57 + n * 16), "midright")
                self.text(what, 18, WHITE, (160 if key else 100, 57 + n * 16), "midleft")
            self.text("P1  WASD / SPACE / B / Q E       P2  ARROWS / ENTER / SLASH / , .",16,YELLOW,(240,241))
        elif self.mode == "brief":
            if self.stage:
                dream_art.landscape(surf,self.cam,self.stage,self.t)
            else:
                self.scenery.draw(surf, self.cam)
            who, text = self.lines[self.line]
            self.text("DREAM %02d   /   %s"%(self.stage+1,dreams.STAGES[self.stage][0]), 28, YELLOW, (W // 2, 34))
            self.panel((34, 90, W - 68, 110), 200)
            talking = self.shown < len(text) and int(self.t * 9) % 2
            surf.blit(pygame.transform.scale(self.faces[who][1 if talking else 0], (96, 96)), (42, 97))
            pygame.draw.rect(surf, crew.CREW[who]["colour"], (42, 97, 96, 96), 2)
            self.text(crew.CREW[who]["name"], 28, crew.CREW[who]["colour"], (152, 112), "midleft")
            self.wrap(text[:int(self.shown)], 22, WHITE, 152, 130, W - 68 - 130)
            self.text("A: next      START: skip", 18, GREY, (W // 2, H - 30))
        else:
            if self.stage==7 and self.mode=="play" and self.world.encounter and not getattr(self.world.encounter,'squadron',False):
                if self.world.state=="won":
                    court_art.ending(self)
                    pygame.display.flip()
                    return
                if self.world.encounter.phase=="intro":
                    court_art.intro(self)
                    entrance.story(self)
                    pygame.display.flip()
                    return
            if self.stage==6 and self.world.state=="won" and self.mode=="play":
                twilight.epilogue(self)
                pygame.display.flip()
                return
            if self.stage==13 and self.world.mission.scene:
                edge_art.cinema(self)
            elif self.reveal is not None:
                entrance.draw(self)
            elif self.stage==12 and self.world.mission.scene:
                mirage_art.cinema(self)
                entrance.story(self)
            elif self.stage==11 and self.world.mission.scene:
                storm_art.cinema(self)
                entrance.story(self)
            elif self.stage==9 and self.world.mission.crash and not self.world.encounter:
                express_art.breach(self)
            elif self.stage==10 and self.world.mission.scene:
                yard_art.cinema(self)
                entrance.story(self)
            elif self.stage in (7,8,9,10,11,12,13) and self.world.encounter and self.world.encounter.phase!="intro":
                all_range.draw(self)
            else:
                split=self.split_route()
                if split:self.vertical_views(self.rail_view)
                else:self.world_view()
                self.hud(split)
            if self.mode=="play":self.intercept.draw(self)
            if self.mode == "pause":
                self.panel((0, 0, W, H), 140)
                self.text("PAUSED", 40, YELLOW, (W // 2, 70))
                self.options(self.pause_options(), 112)
            elif self.mode == "over":
                self.draw_over()
        pygame.display.flip()

    def draw_over(self):
        w = self.world
        won = w.state == "won"
        self.panel((90, 30, W - 180, 214), 205)
        self.text("MISSION COMPLETE!" if won else "SHOT DOWN", 40, YELLOW if won else RED, (W // 2, 52))
        self.text(f"SCORE {w.score:06d}" + ("   NEW BEST!" if self.record else ""), 22, WHITE, (W // 2, 80))
        self.text(f"{dreams.STAGES[self.stage][0]}   /   {w.kills} takedowns" if self.stage in (7,8,9,10,11,12,13) else "Dream Shifter caught!" if self.stage==6 and won else "The chase continues..." if self.stage==6 else f"Squirrels knocked out: {w.kills}", 18, GREY, (W // 2, 98))
        for k, who in enumerate(w.wingmen):
            x = W // 2 - 40 + (k-(len(w.wingmen)-1)/2)*90
            face = self.faces[who][0].copy()
            if not w.wingmen[who]:
                face.fill((90, 90, 110), special_flags=pygame.BLEND_MULT)
            self.screen.blit(pygame.transform.scale(face, (40, 40)), (x + 20, 110))
            self.text("FLYING" if w.wingmen[who] else "NAPPING", 16,
                      (130, 230, 150) if w.wingmen[who] else GREY, (x + 40, 160))
        self.text("  /  ".join(crew.CREW[p.who]["name"]+"  x"+str(p.lives) for p in w.players),16,CYAN,(240,177))
        self.options(self.end_options(), 197)

    def run(self, frames=None):
        running = True
        while running:
            dt = min(0.05, self.clock.tick(60) / 1000)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                    self.controls.scan()
                    self.partner.scan()
            running = self.update(dt) and running
            self.draw()
            if frames is not None:
                frames -= 1
                running = running and frames > 0
        pygame.quit()


if __name__ == "__main__":
    try:
        App(windowed="--windowed" in sys.argv).run()
    except Exception:
        with open(os.path.join(HERE, "star_dog_error.log"), "w") as f:
            traceback.print_exc(file=f)
        raise
