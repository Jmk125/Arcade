"""BUG OFF! - game logic (no drawing, no pygame). Two-player co-op top-down alien extermination."""
import math
import random
from functools import partial

import core_survey
import anomalies
import drills
import ecology
import hive
import operations
import bridge
import flow
import rover
import cannon
import deep_drill
import satlock
import tomb
import meltdown
import station
import station_foes
import arming
import research
import train_chase
import titan
import nightgate
import campaign
import frontier
import biosphere
import remote_ops
import expeditions
from salvage import Salvage
from weather import Weather, FORECAST

TAU = math.pi * 2

THEMES = [
    dict(name="VERDANT", ground=(36, 84, 46), g2=(44, 98, 54), rock=(98, 110, 100), edge=(20, 44, 28), glow=(140, 255, 150)),
    dict(name="RUSTBALL", weather="wind", ground=(128, 70, 42), g2=(142, 80, 48), rock=(120, 90, 80), edge=(60, 30, 20), glow=(255, 190, 120)),
    dict(name="FROSTBITE", weather="snow", ground=(150, 188, 214), g2=(166, 202, 226), rock=(104, 128, 156), edge=(70, 96, 130), glow=(200, 250, 255)),
    dict(name="VIOLET", ground=(72, 44, 104), g2=(84, 52, 120), rock=(120, 96, 150), edge=(36, 20, 56), glow=(255, 150, 255)),
    dict(name="SLUDGE", weather="fog", ground=(92, 98, 42), g2=(104, 112, 48), rock=(110, 108, 80), edge=(46, 50, 20), glow=(230, 255, 110)),
    dict(name="CALDERA", weather="meteor", ground=(57,32,40), g2=(79,44,43), rock=(117,69,58),
         edge=(29,15,29), glow=(255,144,46)),
    dict(name="SUNDRIFT", weather="sand", ground=(238,211,158), g2=(247,222,172),
         rock=(177,111,68), edge=(145,87,54), glow=(255,188,76)),
    dict(name="THE SHARD", ground=(64,70,88), g2=(76,83,101), rock=(122,132,154),
         edge=(6,8,23), glow=(89,235,231)),
    dict(name="OVERGROWTH", ground=(17,62,49), g2=(24,85,59), rock=(71,120,73),
         edge=(9,29,24), glow=(167,249,71)),
    dict(name="NEON CITY", weather="surge", ground=(31,31,60), g2=(46,47,80), rock=(70,76,127),
         edge=(10,8,25), glow=(255,67,204)),
    dict(name="THE HIVE", ground=(79,20,43), g2=(100,28,51), rock=(158,56,76),
         edge=(39,7,29), glow=(255,92,107)),
    dict(name="OCEANIC", weather="flood", ground=(226,208,142), g2=(240,223,159), rock=(90,135,103),
         edge=(12,70,109), glow=(84,240,229)),
    dict(name="RAINMIRE", ground=(24,63,63), g2=(32,78,69), rock=(79,110,83),
         edge=(10,34,47), glow=(108,244,206)),
    dict(name="BONEYARD", weather="wind", ground=(132,86,69), g2=(150,99,78), rock=(196,150,99),
         edge=(70,40,46), glow=(255,218,148)),
    dict(name="PRISM", weather="fog", ground=(31,40,79), g2=(41,52,98), rock=(86,105,176),
         edge=(17,17,51), glow=(109,238,255)),
]
THEMES.extend(frontier.THEMES)
PLANET_NAMES = ["SOLARA","BRONT","NEBULA","ALTAIR","KOI","SILT","ONYX","AURORA","ORPHEUS","VENTUS","GLORP", "BARF-9", "SNOOT", "KRAKTUS", "MOIST", "ZORBLAX", "PLONK", "GRUBBO", "SQUELCH", "NARF",
                "BLORT", "FLUBB", "YEET-7", "GNARLO", "WUMBO", "BOOGERON", "DINGLE", "SPROCKET", "GOOP", "FRUMP"]

WEAPONS = {
    "blaster": dict(name="BLASTER", cd=0.16, dmg=9, spd=640, life=0.85, n=1, arc=0.0, pierce=0, ammo=0, col=(255, 240, 130)),
    "spread": dict(name="SCATTER", cd=0.32, dmg=7, spd=560, life=0.55, n=5, arc=0.62, pierce=0, ammo=70, col=(255, 170, 90)),
    "laser": dict(name="LASER", cd=0.11, dmg=13, spd=950, life=0.8, n=1, arc=0.0, pierce=99, ammo=140, col=(120, 255, 255)),
    "flame": dict(name="FLAMER", cd=0.05, dmg=4.5, spd=400, life=0.32, n=1, arc=0.0, pierce=3, ammo=320, col=(255, 140, 40)),
    "rocket": dict(name="ROCKETS", cd=0.62, dmg=34, spd=430, life=1.4, n=1, arc=0.0, pierce=0, ammo=22, col=(255, 90, 90)),
}
WEAPON_ORDER = ["spread", "laser", "flame", "rocket"]

ENEMY = {
    "heart": dict(hp=1850,spd=0,r=42,dmg=0,pts=6000),
    "organ": dict(hp=340,spd=0,r=28,dmg=0,pts=1100),
    "egg": dict(hp=48,spd=0,r=16,dmg=0,pts=90),
    "root": dict(hp=104,spd=0,r=18,dmg=0,pts=190),
    "ironhorn": dict(hp=1350, spd=440, r=32, dmg=28, pts=3500),
    "prism": dict(hp=1600, spd=0, r=30, dmg=17, pts=3500),
    "splitter": dict(hp=700, spd=60, r=30, dmg=17, pts=600),
    "crawler": dict(hp=14, spd=118, r=9, dmg=8, pts=50),
    "spitter": dict(hp=28, spd=74, r=10, dmg=10, pts=120),
    "brute": dict(hp=170, spd=64, r=17, dmg=24, pts=400),
    "bomber": dict(hp=18, spd=100, r=9, dmg=34, pts=150),
    "tendril": dict(hp=180, spd=0, r=18, dmg=16, pts=350),
    "abyss": dict(hp=1460, spd=0, r=38, dmg=26, pts=3200),
    "queen": dict(hp=1200, spd=58, r=34, dmg=30, pts=3000),
    "nest": dict(hp=230, spd=0, r=26, dmg=0, pts=600),
    "tower": dict(hp=170, spd=0, r=30, dmg=0, pts=500),
    "pod": dict(hp=55, spd=0, r=18, dmg=0, pts=100),
    "seed": dict(hp=22, spd=0, r=15, dmg=0, pts=50),
    "barrier": dict(hp=260, spd=0, r=40, dmg=0, pts=250),
}

ENEMY.update(biosphere.STATS)
ENEMY.update(station_foes.STATS)      # station only: never in a wave

OBJ_KINDS = ["rescue", "upload", "hack", "nests", "samples", "boss", "fuel", "power", "towers", "math", "memory", "maze", "slide"]
OBJ_LABEL = {"rescue": "RESCUE", "upload": "UPLOAD", "hack": "HACK", "nests": "NESTS", "samples": "SAMPLES", "boss": "BOSS",
             "fuel": "FUEL", "power": "POWER", "towers": "TOWERS", "math": "DECRYPT", "memory": "SIGNAL", "maze": "ROUTING", "slide": "PUZZLE"}
OBJ_HINT = {"rescue": "CALL THE DECRYPTOR AT THE PAD", "upload": "UPLOAD DATA", "hack": "HACK THE TERMINAL",
            "nests": "DESTROY THE NESTS", "samples": "COLLECT SAMPLES", "boss": "KILL THE BROOD MOTHER",
            "fuel": "PUSH THE FUEL TANK TO THE SHIP", "power": "DRAG THE LIVE CABLES TO THE PYLONS", "towers": "POP THE PODS TO DROP THE SHIELDS",
            "math": "DECRYPT THE TERMINAL", "memory": "REPEAT THE SIGNAL", "maze": "SOLVE THE POWER MAZE", "slide": "SOLVE THE PUZZLE"}
OBJ_MIN = {"rescue": 1, "samples": 1, "upload": 1, "hack": 1, "nests": 2, "fuel": 2, "boss": 2, "power": 3, "towers": 3, "math": 1, "memory": 1, "maze": 1, "slide": 1}

STANDARD = ("math","memory","maze","slide",*(k for k in drills.CATALOG if k not in remote_ops.ROMS),"hack")
PUZZLES = (*STANDARD,*remote_ops.ROMS)
LESSONS = PUZZLES
BASIC_LESSONS = {
    "hack": ("Enter the displayed sequence in order.","Use the fire directions. A mistake restarts the sequence."),
    "math": ("Solve each equation and build a streak.","Press the fire button pointing toward the answer."),
    "memory": ("Watch the signal and play it back in order.","Use the four fire directions. Each round adds one signal."),
    "maze": ("Lead the power line to the opposite corner.","Use movement or fire directions. Backtrack to undo moves."),
    "slide": ("Rebuild the image by sliding tiles into the gap.","Press the direction a tile should move, not the gap."),
}


def lesson_info(kind):
    if kind in BASIC_LESSONS:return BASIC_LESSONS[kind]
    entry = remote_ops.VAULT if kind=="vintage" else drills.CATALOG[kind]
    return entry[3:]


HUNTS = {"ironhorn": ("IRONHORN", "DODGE THE CHARGE THEN FIRE"),
         "prism": ("PRISM WEAVER", "FIRE FROM INSIDE THE CYAN RING"),
         "splitter": ("SPLITTER", "DESTROY EVERY SPLIT FORM")}
BOSSES = ("ancient","boss",*HUNTS)
for key,(name,hint) in HUNTS.items():
    OBJ_LABEL[key] = name.split()[0]
    OBJ_HINT[key] = hint
    OBJ_MIN[key] = 3
    OBJ_KINDS.append(key)
for key,(title,label,minimum,goal,tip) in drills.CATALOG.items():
    OBJ_LABEL[key] = label
    OBJ_HINT[key] = "SOLVE " + title
    OBJ_MIN[key] = minimum
OBJ_LABEL["ancient"] = "ANCIENT"
OBJ_HINT["ancient"] = "ACTIVATE THE ANCIENT TERMINAL"
OBJ_MIN["ancient"] = 3
OBJ_KINDS.extend([*drills.CATALOG,"ancient",*operations.GENERAL])
OBJ_KINDS.extend(k for k in campaign.MISSIONS if k!="bones")
operations.LOCAL["BONEYARD"]="bones"
for key,(label,hint,color) in {**operations.MISSIONS,**campaign.MISSIONS}.items():
    OBJ_LABEL[key],OBJ_HINT[key],OBJ_MIN[key] = label,hint,1
OBJ_KINDS.append("core")
OBJ_LABEL["core"] = "CORE"
OBJ_HINT["core"] = "RECOVER A CORE SAMPLE"
OBJ_MIN["core"] = 1
OBJ_LABEL["hive"] = "HIVE"
OBJ_HINT["hive"] = "DESTROY THE HIVE ORGANS"

# roguelike upgrades picked between planets (the visor only needs to be unlocked once): key -> (name, description, icon)
UPGRADES = {
    "fins": ("SURF FINS", "FULL SPEED IN WATER AND FLOODS", "FIN"),
    "anchors": ("MAG BOOTS", "65% LESS WIND PUSH PER STACK", "MAG"),
    "visor": ("ECHO VISOR", "MARK ENEMIES IN FOG, SNOW AND SAND", "EYE"),
    "plating": ("HEAT SHIELD", "HALVE METEOR DAMAGE PER STACK", "HT"),
    "speed": ("QUICK BOOTS", "+8% MOVE SPEED", ">>"),
    "health": ("TOUGH SKIN", "+20 MAX HEALTH AND HEAL", "HP"),
    "damage": ("HOT ROUNDS", "+15% DAMAGE", "DMG"),
    "rate": ("TRIGGER HAPPY", "+10% FIRE RATE", "RPM"),
    "ammo": ("BIG MAGS", "+30% AMMO CAPACITY", "AMO"),
    "nades": ("GRENADIER", "+2 GRENADE CAPACITY AND BLAST SIZE", "BOM"),
    "cache": ("WEAPON CACHE", "+1 WEAPON SLOT IN YOUR QUEUE", "SLT"),
    "regen": ("MEDIC DRONE", "REGENERATE 1 HP PER SEC", "REG"),
    "armor": ("BUG ARMOR", "-8% DAMAGE TAKEN", "ARM"),
    "luck": ("SCAVENGER", "+40% MORE DROPS", "LUK"),
    "reinf": ("CALL BACKUP", "+1 TEAM REINFORCEMENT", "+1"),
    "scanner": ("SALVAGE SCAN", "SHOW CRASH PODS ON TEAM MAP", "POD"),
}
GRENADE_CHARGE = 1.1
ZONE_R = 120
BOARD_RADIUS = ZONE_R - 15
BOARD_SECONDS = 30
INTRO_DURATION = 3.2
TOUCHDOWN = 1.22
POD_STAGGER = .18
REVIVE_RADIUS = 48
REVIVE_HOLD = 1.5
REDEPLOY_TIME = 3.0
HATCH_OPEN = .42
HATCH_CLOSE = 1.85
IGNITION = 2.35
DEPARTURE_END = 4.35
DIR_VEC = {"u": (0, -1), "d": (0, 1), "l": (-1, 0), "r": (1, 0)}


AUTO_AIM_RANGE = 440          # how far AUTO AIM looks, roughly what is on screen


class Player:
    COLORS = [(90, 200, 255), (255, 170, 60)]

    def __init__(self, idx):
        self.i = idx
        self.name = "P%d" % (idx + 1)
        self.suit = 0
        self.cpu = False
        self.ai = dict(px=0.0, py=0.0, t=0.0, unstick=0.0, sign=1, gcd=0.0)
        self.reset_all()

    def n(self, k):
        return self.up.get(k, 0)

    def gcap(self):
        return 2 + 2 * self.up.get("nades", 0)

    def slots(self):
        return 1 + self.up.get("cache", 0)

    def used(self):
        return (1 if self.weapon != "blaster" else 0) + len(self.queue)

    def reset_all(self):
        self.up = {}
        self.weapon = "blaster"
        self.ammo = 0
        self.queue = []
        self.grenades = 2
        self.kills = 0
        self.alive = True
        self.respawn = 0.0
        self.deaths = 0
        self.reset_pos(0, 0)

    def reset_pos(self, x, y):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.mhp = 100.0 + 20.0 * self.up.get("health", 0)
        self.hp = self.mhp
        self.carry = None
        self.ride = None
        self.since_hit = 9.0
        self.ammo_max = max(1, getattr(self, "ammo_max", 1))
        self.face = (0.0, -1.0)
        self.fdir = (0, 0)
        self.ft = 0.0
        self.cool = 0.0
        self.inv = 1.5
        self.flash = 0.0
        self.hack = None
        self.pod = 0.0
        self.respawn = 0.0
        self.revive = 0.0
        self.release_action = False
        self.charge = None
        self.step = 0.0
        self.moving = False
        self.firing = False
        self.alive = True


class Enemy:
    def __init__(self, kind, x, y, hpm, spm, pack=None):
        d = ENEMY[kind]
        self.kind = kind
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.kx = self.ky = 0.0
        self.mhp = self.hp = d["hp"] * hpm
        self.r = d["r"]
        self.spd = d["spd"] * spm * random.uniform(0.9, 1.1)
        self.pack = pack
        self.cd = random.uniform(0.3, 1.2)
        self.cd2 = random.uniform(2, 4)
        self.wob = random.uniform(0, TAU)
        self.face = random.uniform(0, TAU)
        self.hurt = 0.0
        self.anim = random.uniform(0, 5)
        self.state = 0
        self.t = 0.0
        self.kids = 0
        self.owner = None
        self.dead = False
        self.rage = False
        self.boss_attack = False
        self.frozen = 0.0


class Pack:
    def __init__(self, x, y, trig_r=330):
        self.x, self.y, self.tr = x, y, trig_r
        self.trig = False
        self.members = []


class Bullet:
    __slots__ = ("x", "y", "vx", "vy", "dmg", "life", "enemy", "pierce", "hit", "splash", "col", "pi", "w", "r", "flame")

    def __init__(self, x, y, vx, vy, dmg, life, enemy=False, pierce=0, splash=0, col=(255, 255, 255), pi=0, w="blaster", r=3):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.dmg, self.life, self.enemy, self.pierce = dmg, life, enemy, pierce
        self.hit = None
        self.splash, self.col, self.pi, self.w, self.r = splash, col, pi, w, r
        self.flame = w == "flame"


# ---------------------------------------------------------------------------------------------------------
class Obj:
    kind = ""
    use_r = 52
    freeze = False

    def __init__(self, g, x, y):
        self.g, self.x, self.y = g, x, y
        self.done = False

    def points(self):
        return [] if self.done else [(self.x, self.y)]

    def status(self):
        return "DONE" if self.done else ""

    def usable(self):
        return False

    def interact(self, p, held, pressed, dt):
        pass

    def update(self, dt):
        pass

    def finish(self):
        if not self.done:
            self.done = True
            self.g.objective_done(self)


class RescueObj(Obj):
    """One squad decryptor, three independent locks and a shared pickup."""
    kind = "rescue"
    DROP, UNLOCK, EVAC = 14., 15., 9.
    RADIUS = 175
    BOARD = 2.8

    def __init__(self, g, x, y):
        super().__init__(g,x,y)
        self.cells = [(x+dx,y-48) for dx in (-108,0,108)]
        self.pad = (x,y+52)
        self.phase = "call"
        self.opened = {}
        self.active = None
        self.left = self.wave = self.clock = 0.
        self.paused = False
        g.make_pack(x,y,3+g.level//2,330,near=(x,y),spread=140)

    @property
    def use_r(self):
        return 126 if self.phase=="call" else 45 if self.phase=="collect" else 64

    def points(self):
        if self.done:return []
        if self.phase=="ready":
            return [pt for i,pt in enumerate(self.cells) if i not in self.opened]
        if self.phase=="decrypt":return [self.cells[self.active]]
        return [self.pad]

    def usable(self):
        return not self.done and self.phase in ("call","collect","ready")

    def status(self):
        if self.done:return "DONE"
        if self.paused:return "PAUSED"
        if self.phase=="ready":return f"{len(self.opened)}/3"
        if self.phase=="decrypt":return f"{int(100*(1-self.left/self.UNLOCK))}%"
        if self.phase=="drop":return f"{math.ceil(self.left)}s"
        return {"call":"CALL","collect":"TAKE","evac":"EVAC","board":"EVAC"}[self.phase]

    def prompt(self):
        return {"call":"ACTION: CALL DECRYPTOR","collect":"ACTION: TAKE DECRYPTOR",
                "ready":"ACTION: DECRYPT CELL"}[self.phase]

    def dispatch(self):
        x,y=self.points()[0]
        self.g.spawn_wave(x,y,3+min(3,self.g.level//3),245,335)
        self.wave=6.5

    def defend(self,phase,seconds):
        self.phase,self.left=phase,seconds
        self.paused=False
        self.dispatch()

    def interact(self,p,held,pressed,dt):
        if p.cpu or not pressed or not self.usable():return
        pt=min(self.points(),key=lambda a:math.dist(a,(p.x,p.y)))
        if math.dist(pt,(p.x,p.y))>=self.use_r:return
        if self.phase=="call":
            self.defend("drop",self.DROP)
            self.g.sfx("beep",1)
            self.g.banner("DECRYPTOR INBOUND - HOLD THE PAD")
        elif self.phase=="collect":
            self.phase="ready"
            self.g.sfx("pickup",1)
            self.g.banner("DECRYPTOR ONLINE - CHOOSE A CELL")
        else:
            self.active=self.cells.index(pt)
            self.defend("decrypt",self.UNLOCK)
            self.g.sfx("beep",1)
            self.g.banner("LOCK ENGAGED - DEFEND THE CELL",1.7)

    def update(self,dt):
        if self.done:return
        self.clock+=dt
        if self.phase in ("call","ready","collect"):return
        if self.phase!="board":
            center=self.points()[0]
            self.paused=not any(not p.cpu and math.dist(center,(p.x,p.y))<=self.RADIUS
                                for p in self.g.alive_players())
            if self.paused:return
            self.wave-=dt
            if self.wave<=0 and self.left>3:self.dispatch()
        self.left=max(0,self.left-dt)
        if self.left>1e-8:return
        if self.phase=="drop":
            self.phase="collect"
            self.g.sfx("hatch",1)
            self.g.banner("DECRYPTOR LANDED - COLLECT IT")
        elif self.phase=="decrypt":
            self.opened[self.active]=self.clock
            self.g.sfx("hatch",1)
            self.active=None
            if len(self.opened)==len(self.cells):
                self.defend("evac",self.EVAC)
                self.g.banner("ALL CELLS OPEN - COVER EVAC")
            else:
                self.phase="ready"
                self.g.banner(f"OFFICER FREE  {len(self.opened)}/3 - NEXT LOCK",1.8)
        elif self.phase=="evac":
            self.phase,self.left="board",self.BOARD
            self.g.sfx("hatch",1)
        elif self.phase=="board":
            self.g.sfx("launch",.7)
            self.finish()


class UploadObj(Obj):
    kind = "upload"

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        self.on = False
        self.prog = 0.0
        self.t = 2.0
        self.near = False
        g.make_pack(x, y, 2 + g.level // 2, 300, near=(x, y), spread=170)

    def usable(self):
        return not self.on and not self.done

    def interact(self, p, held, pressed, dt):
        if pressed and not self.on:
            self.on = True
            self.g.sfx("beep", 1)
            self.g.banner("UPLOAD STARTED - HOLD THE AREA!", 2.5)

    def update(self, dt):
        if not self.on or self.done:
            return
        g = self.g
        self.near = any(p.alive and math.hypot(p.x - self.x, p.y - self.y) < 170 for p in g.players)
        if self.near:
            before=int(self.prog*3)
            self.prog += dt / (24.0 + 2 * g.level)
            if before<int(self.prog*3) and self.prog<1:
                g.explode(self.x,self.y,220,52,safe=True)
                g.banner("PACKET SENT - DEFENSIVE PULSE")
                g.spawn_wave(self.x,self.y,4,252,356)
            if self.prog >= 1.0:
                self.prog = 1.0
                self.finish()
        self.t -= dt
        if self.t <= 0:
            self.t = max(3.4, 5.6 - 0.15 * g.level)
            g.spawn_wave(self.x, self.y, 2 + g.level // 2 + (1 if self.near else 0), 400, 500)

    def status(self):
        return "DONE" if self.done else ("%d%%" % int(self.prog * 100) if self.on else "READY")


class NestObj(Obj):
    kind = "nests"
    ekind = "nest"

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        n = 3 if g.level < 5 else 4
        self.nests = []
        self.broken=set()
        for i in range(n):
            a = TAU * i / n + random.uniform(-0.3, 0.3)
            d = random.uniform(220, 320)
            nx, ny = g.free_point(x + math.cos(a) * d, y + math.sin(a) * d, 40)
            e = g.add_enemy(self.ekind, nx, ny, None)
            self.nests.append(e)
            g.make_pack(nx, ny, 1 + g.level // 3, 300, near=(nx, ny), spread=100)
        self.total = n

    def points(self):
        return [(e.x, e.y) for e in self.nests if not e.dead]

    def update(self, dt):
        if self.done:return
        for i,e in enumerate(self.nests):
            if e.dead and i not in self.broken:
                self.broken.add(i)
                self.g.explode(e.x,e.y,108,40,safe=True)
                if len(self.broken)==self.total-1:self.last_site()
        if len(self.broken)==self.total:self.finish()

    def last_site(self):
        self.g.banner("LAST SITE - REINFORCEMENTS INBOUND")
        for last in self.nests:
            if not last.dead:self.g.spawn_wave(last.x,last.y,5,115,175)

    def status(self):
        left = sum(1 for e in self.nests if not e.dead)
        return "%d/%d" % (self.total - left, self.total)


class SampleObj(Obj):
    kind = "samples"

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        self.items = []
        for i in range(4):
            a = TAU * i / 4 + random.uniform(-0.4, 0.4)
            d = random.uniform(180, 380)
            sx, sy = g.free_point(x + math.cos(a) * d, y + math.sin(a) * d, 30)
            self.items.append([sx, sy, False])
            g.make_pack(sx, sy, 1 + g.level // 3, 280, near=(sx, sy), spread=90)

    def points(self):
        if hasattr(self,"analysis") and not self.done:return [(self.x,self.y)]
        return [(s[0], s[1]) for s in self.items if not s[2]]

    def update(self, dt):
        for s in self.items:
            if s[2]:
                continue
            for p in self.g.players:
                if p.alive and math.hypot(p.x - s[0], p.y - s[1]) < 40:
                    s[2] = True
                    self.g.sfx("pickup", 1)
                    self.g.add_score(150)
                    self.g.popup("SAMPLE!", s[0], s[1] - 20, (255, 255, 120))
                    break
        if not self.done and all(s[2] for s in self.items):
            if not hasattr(self,"analysis"):
                self.analysis=0
                self.g.banner("RETURN SAMPLES TO THE ANALYZER")
            if any(math.hypot(p.x-self.x,p.y-self.y)<95 for p in self.g.alive_players()):
                self.analysis+=dt
                if self.analysis>=5:self.finish()

    def status(self):
        if hasattr(self,"analysis") and not self.done:return "SCAN %ds"%math.ceil(5-self.analysis)
        return "%d/4" % sum(1 for s in self.items if s[2])


class BossObj(Obj):
    kind = "boss"

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        pk = g.make_pack(x, y, 3 + g.level // 2, 420, near=(x, y), spread=200)
        self.rank = g.boss_wins[self.kind]+1
        self.boss = g.boss_part(self.kind,"queen",x,y,pk)
        pk.members.append(self.boss)

    def points(self):
        return [] if self.boss.dead else [(self.boss.x, self.boss.y)]

    def update(self, dt):
        if not self.done and self.boss.dead:
            self.finish()

    def status(self):
        return "DEAD" if self.boss.dead else "R%d %d%%" % (self.rank,max(1, int(100 * self.boss.hp / self.boss.mhp)))


class HuntObj(Obj):
    """One mission objective owns all generations of the encounter."""
    def __init__(self,g,x,y,kind):
        super().__init__(g,x,y)
        self.kind = kind
        self.rank = g.boss_wins[kind]+1
        self.parts = [self.spawn(x,y,0)]
        self.started = False

    def spawn(self,x,y,generation):
        e = self.g.boss_part(self.kind,self.kind,x,y)
        e.generation = generation
        e.r -= generation*7
        e.hp = e.mhp = e.hp*(1,.45,.21)[generation]
        e.home = (self.x,self.y)
        e.state = "idle"
        e.t = .65
        e.beams = 3
        e.block_notice = 0
        e.direction = 1
        return e

    def points(self):
        return [(e.x,e.y) for e in self.parts if not e.dead]

    def status(self):
        if self.done:
            return "SLAIN"
        if self.kind=="splitter" and self.parts[0].generation:
            return f"R{self.rank} x{len(self.points())}"
        e = self.parts[0]
        return f"R{self.rank} {math.ceil(100*max(0,e.hp)/e.mhp)}%"

    def update(self,dt):
        if self.done:
            return
        g = self.g
        if not self.started:
            player,distance = g.nearest(self.x,self.y)
            if player and (distance<345 or self.parts[0].hurt):
                self.started = True
                g.banner(HUNTS[self.kind][0]+" - RANK "+str(self.rank),1.25)
                g.sfx("alarm",.8)
        living = []
        for e in self.parts:
            if not e.dead:
                living.append(e)
                continue
            if self.kind=="splitter" and e.generation<2:
                for sign in (-1,1):
                    a = e.face+sign*math.pi/2
                    x,y = g.free_point(e.x+math.cos(a)*30,e.y+math.sin(a)*30,24)
                    child = self.spawn(x,y,e.generation+1)
                    child.t = .38
                    living.append(child)
                g.snd("spawn",e.x,e.y)
                g.popup("SPLIT!",e.x,e.y-36)
        last = self.parts[-1]
        self.parts = living
        if not living:
            x,y = last.x,last.y
            for _ in range(6):
                g.drop(x+g.rng.uniform(-45,45),y+g.rng.uniform(-45,45),force=True)
            self.finish()


class AncientObj(Obj):
    kind = "ancient"

    def __init__(self,g,x,y):
        super().__init__(g,x,y)
        self.rank = g.boss_wins[self.kind]+1
        self.phase = "sealed"
        self.parts = []
        self.delay = 0

    def usable(self):
        return self.phase=="sealed"

    def interact(self,p,held,pressed,dt):
        if not pressed or not self.usable() or p.cpu:
            return
        self.phase = "rumble"
        self.delay = 1.15
        self.g.sfx("alarm",1)
        self.g.banner("THE DEEP STIRS - MOVE!",1.4)
        self.g.shake = [.45,.45]

    def sites(self):
        count = min(7,3+self.rank)
        for i in range(count):
            a = TAU*(i+.5)/count
            yield self.x+137*math.cos(a), self.y+137*math.sin(a)

    def points(self):
        if self.done:
            return []
        if self.phase=="arms":
            return [(e.x,e.y) for e in self.parts if not e.dead]
        return [(self.x,self.y)]

    def status(self):
        if self.done:
            return "SLAIN"
        if self.phase=="arms":
            return f"{len(self.points())} ARMS"
        if self.phase=="head":
            return f"R{self.rank} {math.ceil(100*self.head.hp/self.head.mhp)}%"
        return f"R{self.rank} " + ("SEALED" if self.usable() else "RISING")

    def update(self,dt):
        if self.done or self.usable():
            return
        g = self.g
        self.delay -= dt
        if self.phase=="rumble" and self.delay<=0:
            self.phase = "arms"
            self.parts = [g.boss_part(self.kind,"tendril",x,y) for x,y in self.sites()]
            g.banner("DESTROY THE TENTACLES!",1.8)
            g.sfx("spawn",1)
        elif self.phase=="arms" and all(e.dead for e in self.parts):
            self.phase = "rising"
            self.delay = 1.1
            g.shake = [.6,.6]
            g.sfx("boom",1)
            g.banner("THE ABYSSAL OPENS ITS EYE!",1.8)
        elif self.phase=="rising" and self.delay<=0:
            self.phase = "head"
            self.head = g.boss_part(self.kind,"abyss",self.x,self.y)
            g.sfx("spawn",1)
        elif self.phase=="head" and self.head.dead:
            self.finish()


class TowerObj(NestObj):
    """The living network: feeder pods shield the towers, which lob seeds; the last one goes berserk."""
    kind = "towers"
    ekind = "tower"
    SEEDS, FLIGHT, FUSE = 2, 1.5, 2.6

    def __init__(self,g,x,y):
        super().__init__(g,x,y)
        self.veins = []                                   # (tower, tower, pod that feeds the link)
        for i,a in enumerate(self.nests):
            b = self.nests[(i+1)%self.total]
            pod = g.add_enemy("pod",*g.free_point((a.x+b.x)/2,(a.y+b.y)/2,20),None)
            self.veins.append((a,b,pod))
        self.flying = []                                  # [from x, from y, to x, to y, seconds left]
        self.seeds = []                                   # landed and waiting to hatch
        self.lob = 3.0
        self.frenzied = False
        self.shield()

    def live_veins(self):
        return [v for v in self.veins if not any(e.dead for e in v)]

    def shield(self):
        fed = {id(e) for a,b,_ in self.live_veins() for e in (a,b)}
        for e in self.nests:
            e.shielded = id(e) in fed

    def wither(self,pod):
        pod.dead = True
        for _ in range(8):
            a = self.g.rng.uniform(0,TAU)
            self.g.parts.append([pod.x,pod.y,math.cos(a)*70,math.sin(a)*70,.5,.5,(120,200,70),3])

    def last_site(self):
        pass                                              # the frenzy replaces the usual reinforcements

    def update(self,dt):
        if self.done:return
        for a,b,pod in self.veins:
            if not pod.dead and (a.dead or b.dead):self.wither(pod)
        super().update(dt)
        if self.done:
            self.flying.clear()
            for e in self.seeds:e.dead = True
            for _,_,pod in self.veins:pod.dead = True
            return
        self.shield()
        living = [e for e in self.nests if not e.dead]
        if len(living)==1 and not self.frenzied:
            self.frenzied = True
            last = living[0]
            last.frenzy,last.cd = True,1.8
            last.gap = None
            self.g.banner("LAST TOWER - IT'S IN A FRENZY!",2.5)
            self.g.sfx("alarm",1)
        self.mortar(dt,living)

    def mortar(self,dt,living):
        g = self.g
        for shot in self.flying[:]:
            shot[4] -= dt
            if shot[4]<=0:
                self.flying.remove(shot)
                seed = g.add_enemy("seed",shot[2],shot[3],None)
                seed.fuse = self.FUSE
                self.seeds.append(seed)
                g.snd("spit",seed.x,seed.y,.8)
        for seed in self.seeds[:]:
            if seed.dead:
                self.seeds.remove(seed)
                continue
            seed.fuse -= dt
            if seed.fuse<=0:
                seed.dead = True
                self.seeds.remove(seed)
                g.spawn_wave(seed.x,seed.y,2+(g.level>=5),8,42)
                g.popup("HATCHED!",seed.x,seed.y-20,(218,255,132))
        self.lob -= dt
        if self.lob>0 or len(self.flying)+len(self.seeds)>=self.SEEDS:return
        near = [(e,p) for e in living for p in g.alive_players() if math.hypot(p.x-e.x,p.y-e.y)<470]
        if not near:return
        e,p = g.rng.choice(near)
        x,y = g.free_point(p.x+p.vx*.8+g.rng.uniform(-60,60),p.y+p.vy*.8+g.rng.uniform(-60,60),16)
        self.flying.append([e.x,e.y-70,x,y,self.FLIGHT])
        self.lob = max(3.6,6.0-.2*g.level)
        g.snd("spawn",e.x,e.y,.7)


class FuelObj(Obj):
    """Push a leaking fuel tank to an allied ship, hook it up, and guard the ship while it fills."""
    kind = "fuel"
    R = 26                      # tank radius
    CELL = 40                   # route-finding grid
    HOOK = 1.5
    FILL_RATE = 100 / 30.0      # an empty ship takes 30 seconds
    LAUNCH = 3.5

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        self.pad = g.free_point(x, y, self.R + 20)
        self.x, self.y = self.pad
        self.depot, self.route = self.find_dock()
        self.length = sum(math.dist(a, b) for a, b in zip(self.route, self.route[1:]))
        self.phase = "ready"    # ready, push, dry, hookup, filling, broken, launch
        self.fuel = 100.0
        self.fill = self.hook = self.clock = 0.0
        self.hull = 100.0
        self.vx = self.vy = 0.0
        self.heading = math.atan2(self.route[1][1] - self.y, self.route[1][0] - self.x)
        self.aim = self.heading  # which way it was last shoved
        self.puddles = []       # [x, y, seconds left burning or None, has spread]
        self.drip = self.wave = 0.0
        self.step = 1           # next point of the route
        self.pushing = 0
        g.make_pack(self.x, self.y, 2 + g.level // 3, 300, near=self.pad, spread=170)
        g.make_pack(self.depot[0], self.depot[1], 2 + g.level // 3, 300, near=self.depot, spread=170)

    # ---- route ----------------------------------------------------------------------------------------------
    def clear(self, x, y, r):
        g = self.g
        if not (70 < x < g.W - 70 and 70 < y < g.H - 70) or g.in_rock(x, y, r):
            return False
        return not any(abs(x - a) < 120 + r and abs(y - b) < 277 + r for a, b in g.gorges)

    def path(self, a, b):
        """Breadth-first route from a to b that the tank fits through, or None."""
        c = self.CELL
        start, goal = (int(a[0]) // c, int(a[1]) // c), (int(b[0]) // c, int(b[1]) // c)
        came, queue = {start: None}, [start]
        for u in queue:
            if u == goal:
                out = []
                while u:
                    out.append((u[0] * c + c / 2, u[1] * c + c / 2))
                    u = came[u]
                out = out[::-1]
                return [tuple(a)] + out[1:-1] + [tuple(b)]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                v = (u[0] + dx, u[1] + dy)
                if v not in came and self.clear(v[0] * c + c / 2, v[1] * c + c / 2, self.R + 4):
                    came[v] = u
                    queue.append(v)
        return None

    def find_dock(self):
        g, (x, y) = self.g, self.pad
        for attempt in range(160):
            a = g.rng.uniform(0, TAU)
            d = g.rng.uniform(1000, 1300) if attempt < 100 else g.rng.uniform(600, 1100)
            u = max(220, min(g.W - 220, x + math.cos(a) * d))
            v = max(300, min(g.H - 300, y + math.sin(a) * d))
            if math.hypot(u - x, v - y) < (900 if attempt < 100 else 550) or not self.clear(u, v, 70):
                continue
            route = self.path((x, y), (u, v))
            if route and sum(math.dist(p, q) for p, q in zip(route, route[1:])) < 1900:
                return (u, v), route
        far = g.free_point(x, y - 800 if y > g.H / 2 else y + 800, 70)
        return far, [(x, y), far]

    # ---- objective interface ------------------------------------------------------------------------------
    @property
    def use_r(self):
        return 74

    def usable(self):
        return not self.done and self.phase in ("hookup", "broken")

    def interact(self, p, held, pressed, dt):
        if not (held and self.usable()):
            return
        self.hook += dt + 0.0001
        self.hooking = True
        if self.hook >= self.HOOK:
            if self.phase == "hookup":
                self.g.banner("PUMPING! GUARD THE SHIP", 3)
            else:
                self.g.banner("SHIP PATCHED - PUMPING AGAIN", 2.5)
            self.g.sfx("success", 1)
            self.phase, self.hook, self.hull, self.wave = "filling", 0.0, 100.0, 1.2

    def points(self):
        if self.done:
            return []
        if self.phase in ("ready", "dry"):
            return [(self.x, self.y)]
        if self.phase == "push":
            near = any(math.hypot(p.x - self.x, p.y - self.y) < 320 for p in self.g.alive_players())
            return [self.depot] if near else [(self.x, self.y)]
        return [(self.x, self.y)] if self.phase in ("hookup", "broken") else [self.depot]

    def status(self):
        if self.done:
            return "DONE"
        return {"ready": "FIND IT", "push": "FUEL %d%%" % math.ceil(self.fuel), "dry": "RAN DRY",
                "hookup": "HOOK UP", "filling": "FILL %d%%" % self.fill, "broken": "REPAIR",
                "launch": "LAUNCH"}[self.phase]

    def update(self, dt):
        if self.done:
            return
        g = self.g
        self.burn(dt)
        if not getattr(self, "hooking", False):
            self.hook = max(0.0, self.hook - dt * 2)
        self.hooking = False
        if self.phase in ("ready", "push"):
            self.roll(dt)
        elif self.phase == "dry":
            self.clock -= dt
            if self.clock <= 0:
                self.phase, self.fuel = "ready", 100.0
                self.x, self.y = self.pad
                self.vx = self.vy = 0.0
                self.step = 1
                g.banner("A FRESH TANK IS ON THE PAD", 2.5)
                g.sfx("pickup", 1)
        elif self.phase == "filling":
            self.pump(dt)
        elif self.phase == "launch":
            self.clock += dt
            if self.clock >= self.LAUNCH:
                self.finish()
                return
        self.shove()

    # ---- the push -----------------------------------------------------------------------------------------
    def pushers(self):
        out = []
        for p in self.g.alive_players():
            dx, dy = self.x - p.x, self.y - p.y
            d, v = math.hypot(dx, dy), math.hypot(p.vx, p.vy)
            if d < self.R + 20 and v > 30 and (p.vx * dx + p.vy * dy) / (v * d or 1) > 0.35:
                out.append((p.vx / v, p.vy / v))
        return out

    def in_the_way(self, ux, uy):
        n = 0
        for e in self.g.enemies:
            dx, dy = e.x - self.x, e.y - self.y
            d = math.hypot(dx, dy)
            if not e.dead and d < self.R + e.r + 8 and (dx * ux + dy * uy) / (d or 1) > 0.4:
                n += 1
        return n

    def advance_step(self):
        """Keep track of the next point on the route, for the guide arrows and the blockers."""
        near = min(range(len(self.route)), key=lambda i: math.dist(self.route[i], (self.x, self.y)))
        self.step = min(len(self.route) - 1, near + 1)

    def roll(self, dt):
        g = self.g
        dirs = self.pushers()
        self.pushing = len(dirs)
        tx = ty = 0.0
        if dirs:
            ux, uy = sum(d[0] for d in dirs), sum(d[1] for d in dirs)
            m = math.hypot(ux, uy)
            if m > 0.3:
                ux, uy = ux / m, uy / m
                speed = 135 if len(dirs) > 1 else 95
                self.aim = math.atan2(uy, ux)
                blocked = self.in_the_way(ux, uy)
                speed *= 1.0 if not blocked else 0.45 if blocked == 1 else 0.1
                tx, ty = ux * speed, uy * speed
                if self.phase == "ready":
                    self.phase, self.wave = "push", 2.5
                    g.banner("IT'S LEAKING! GET IT TO THE SHIP", 3)
                    g.sfx("alarm", 1)
        k = min(1.0, 6 * dt)
        self.vx += (tx - self.vx) * k
        self.vy += (ty - self.vy) * k
        old = self.x, self.y
        x, y = g.push_rocks(self.x + self.vx * dt, self.y + self.vy * dt, self.R)
        x, y = max(70, min(g.W - 70, x)), max(70, min(g.H - 70, y))
        if any(abs(x - a) < 120 + self.R and abs(y - b) < 277 + self.R for a, b in g.gorges) or (
                g.sky_gaps and frontier.void(g, x, y)):
            x, y = old
            self.vx = self.vy = 0.0
        moved = math.dist(old, (x, y))
        self.x, self.y = x, y
        if moved > 0.5:
            self.heading = math.atan2(y - old[1], x - old[0])
        if self.phase != "push":
            return
        self.advance_step()
        duo = len(g.alive_players()) > 1
        # enough fuel for about twice the pushing time the route needs
        self.fuel -= 100.0 / (self.length / 95.0 * (1.9 if duo else 2.0)) * dt
        self.drip += moved + 6 * dt
        if self.drip >= 20:
            self.drip = 0.0
            back = self.R - 4
            self.puddles.append([self.x - math.cos(self.heading) * back, self.y - math.sin(self.heading) * back, None, False])
            del self.puddles[:-160]
        if math.dist(self.depot, (self.x, self.y)) < 105:
            self.phase = "hookup"
            self.vx = self.vy = 0.0
            g.banner("MADE IT! HOLD ACTION AT THE TANK TO HOOK UP", 3.5)
            g.sfx("success", 1)
            g.spawn_wave(*self.depot, 3 + g.level // 3, 300, 420)
        elif self.fuel <= 0:
            self.fuel = 0.0
            self.phase, self.clock = "dry", 2.5
            self.vx = self.vy = 0.0
            g.banner("RAN DRY! BACK TO THE PAD", 3)
            g.sfx("death", 1)
        else:
            self.wave -= dt
            if self.wave <= 0:
                self.wave = 4.5 if duo else 5.5
                self.send_blockers(duo)

    def send_blockers(self, duo):
        g = self.g
        if len(self.raiders()) >= (5 if duo else 3):
            return
        ahead, far = self.route[-1], 0.0
        for a, b in zip(self.route[self.step - 1:], self.route[self.step:]):
            far += math.dist(a, b)
            if far > 270:
                ahead = b
                break
        for _ in range(3 if duo else 2):
            x, y = g.free_point(ahead[0] + g.rng.uniform(-90, 90), ahead[1] + g.rng.uniform(-90, 90), 10)
            g.add_enemy("crawler", x, y, None).chew = (self, 0, g.rng.uniform(-0.6, 0.6))
        g.spawn_wave(self.x, self.y, 1 + g.level // 3, 380, 470)

    def shove(self):
        """The tank is solid to troopers and bugs."""
        solid = [p for p in self.g.alive_players()]
        solid += [e for e in self.g.enemies if not e.dead and ENEMY[e.kind]["spd"] > 0 and e.r < self.R]
        for q in solid:
            dx, dy = q.x - self.x, q.y - self.y
            d = math.hypot(dx, dy)
            gap = self.R + (10 if q in self.g.players else q.r)
            if 0.01 < d < gap:
                q.x, q.y = self.x + dx / d * gap, self.y + dy / d * gap

    # ---- bugs that go for the tank or the ship (see Game.upd_enemies) ----------------------------------------
    def wants(self, line):
        return not self.done and self.phase in ("ready", "push", "filling")

    def bite_spot(self, line, u):
        if self.phase == "filling":
            a = u * 5.2
            return self.depot[0] + math.cos(a) * 52, self.depot[1] - 30 + math.sin(a) * 40
        a = self.aim + u * 0.6          # get in front of wherever it's being shoved
        return self.x + math.cos(a) * (self.R + 9), self.y + math.sin(a) * (self.R + 9)

    def bite(self, line, dt):
        if self.phase != "filling":
            return                      # blockers only get in the way
        self.hull -= 6.0 * dt
        if self.hull <= 0:
            self.hull = 0.0
            self.phase = "broken"
            self.g.banner("SHIP DAMAGED! HOLD ACTION AT THE TANK", 3.5)
            self.g.sfx("alarm", 1)

    def raiders(self):
        return [e for e in self.g.enemies if not e.dead and getattr(e, "chew", None) and e.chew[0] is self]

    def pump(self, dt):
        g = self.g
        duo = len(g.alive_players()) > 1
        if self.fill <= 0:
            self.fill = self.fuel                       # whatever survived the trip is already aboard
        rate = min(self.FILL_RATE, max(1.0, 100 - self.fuel) / 6.0)
        self.fill = min(100.0, self.fill + rate * dt)
        if self.fill >= 100:
            self.phase, self.clock = "launch", 0.0
            g.banner("FULL! SHE'S TAKING OFF", 3)
            g.sfx("launch", 1)
            g.explode(self.depot[0], self.depot[1] - 20, 300, 220, safe=True)
            return
        self.wave -= dt
        if self.wave <= 0:
            self.wave = 3.2 if duo else 4.0
            a = g.rng.uniform(0, TAU)
            for _ in range(min(3 if duo else 2, (7 if duo else 4) - len(self.raiders()))):
                d = g.rng.uniform(320, 400)
                x, y = g.free_point(self.depot[0] + math.cos(a) * d + g.rng.uniform(-40, 40),
                                    self.depot[1] + math.sin(a) * d + g.rng.uniform(-40, 40), 10)
                g.add_enemy("crawler", x, y, None).chew = (self, 0, g.rng.uniform(-0.6, 0.6))

    # ---- the fuel trail: shoot it to set it alight -----------------------------------------------------------
    def burn(self, dt):
        if not self.puddles:
            return
        g = self.g
        safe = 70 if self.phase in ("ready", "push", "hookup", "filling", "broken") else 0
        shots = [b for b in g.bullets if not b.enemy]
        for q in self.puddles:
            if q[2] is None:
                if shots and math.hypot(q[0] - self.x, q[1] - self.y) > safe and any(
                        abs(b.x - q[0]) < 16 and abs(b.y - q[1]) < 16 for b in shots):
                    q[2] = 3.0
                    g.snd("boom", q[0], q[1], 0.4)
                continue
            q[2] -= dt
            if not q[3] and q[2] < 2.93:
                q[3] = True
                for o in self.puddles:
                    if (o[2] is None and math.hypot(o[0] - q[0], o[1] - q[1]) < 34
                            and math.hypot(o[0] - self.x, o[1] - self.y) > safe):
                        o[2] = 3.0
        hot = [q for q in self.puddles if q[2] is not None and q[2] > 0]
        if hot:
            for e in list(g.enemies):
                if e.dead or getattr(e, "scorched", 0) > g.t:
                    continue
                if any(math.hypot(e.x - q[0], e.y - q[1]) < e.r + 14 for q in hot):
                    e.scorched = g.t + 0.4
                    g.dmg_enemy(e, 16, -1)
        self.puddles = [q for q in self.puddles if q[2] is None or q[2] > 0]


class Cable:
    """A live cable from the generator to one trooper's hands."""
    kind = "cable"
    SEGS, SEG = 24, 14.0

    def __init__(self, obj, p):
        self.obj, self.p = obj, p
        self.nodes = [[obj.x, obj.y] for _ in range(self.SEGS + 1)]
        self.integrity = 100.0

    def drop(self, wait=1.0):
        if self.p.carry is self:
            self.p.carry = None
        self.obj.cables.pop(self.p.i, None)
        self.obj.wait[self.p.i] = wait

    def reel(self, dt):
        """The generator keeps light tension on the line, so it sweeps as the trooper runs."""
        n, k = self.nodes, min(1.0, 7 * dt)
        n[0] = [self.obj.x, self.obj.y]
        n[-1] = [self.p.x, self.p.y]
        for i in range(1, self.SEGS):
            n[i][0] += ((n[i-1][0] + n[i+1][0]) / 2 - n[i][0]) * k
            n[i][1] += ((n[i-1][1] + n[i+1][1]) / 2 - n[i][1]) * k
        for order, step in ((range(self.SEGS - 1, 0, -1), 1), (range(1, self.SEGS), -1)):
            for i in order:
                a, b = n[i], n[i + step]
                d = math.hypot(a[0] - b[0], a[1] - b[1])
                if d > self.SEG:
                    a[0] = b[0] + (a[0] - b[0]) * self.SEG / d
                    a[1] = b[1] + (a[1] - b[1]) * self.SEG / d

    def touching(self, x, y, r):
        """The closest point of the cable within r of (x, y), or None."""
        for (ax, ay), (bx, by) in zip(self.nodes, self.nodes[1:]):
            dx, dy = bx - ax, by - ay
            u = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1.0)))
            px, py = ax + dx * u, ay + dy * u
            if math.hypot(x - px, y - py) < r:
                return px, py
        return None


class PowerObj(Obj):
    """Live Wire: drag electrified cables from the generator out to three tesla pylons."""
    kind = "power"
    REACH = Cable.SEGS * Cable.SEG
    SURGE = 1.4
    CHARGE = 20.0               # seconds with all three lines up

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        self.center = (x, y)
        turn = g.rng.uniform(0, TAU / 3)
        self.pylons = []
        for i in range(3):
            a = turn + i * TAU / 3
            want = x + math.cos(a) * 225, y + math.sin(a) * 225
            at = g.free_point(*want, 24)
            self.pylons.append(at if math.hypot(at[0] - x, at[1] - y) < self.REACH - 30 else want)
        self.linked = {}            # pylon index -> the player who plugged it in
        self.cables = {}            # player index -> Cable
        self.wait = {}
        self.zap = [0.0, 0.0, 0.0]
        self.bolts = []             # [x0, y0, x1, y1, seconds left]
        self.on = False
        self.wave = 3.0
        self.surge = None
        self.charge = None          # seconds charged, once all three pylons have been plugged in
        self.line = [100.0, 100.0, 100.0]
        self.raid = 0.0
        g.make_pack(x, y, 2 + g.level // 2, 330, near=(x, y), spread=190)

    def open_pylons(self):
        return [i for i in range(3) if i not in self.linked]

    def points(self):
        if self.done:
            return []
        if self.cables:
            return [self.pylons[i] for i in self.open_pylons()]
        return [(self.x, self.y)]

    def status(self):
        if self.done:
            return "DONE"
        if self.charge is not None and self.surge is None:
            return "%d%%" % (100 * self.charge / self.CHARGE) if len(self.linked) == 3 else "LINE CUT"
        return "%d/3" % len(self.linked) if self.on else "READY"

    def update(self, dt):
        if self.done:
            return
        g = self.g
        self.bolts = [b[:4] + [b[4] - dt] for b in self.bolts if b[4] > dt]
        if self.surge is not None:
            self.surge -= dt
            if self.surge <= 0:
                self.finish()
            return
        self.wait = {i: t - dt for i, t in self.wait.items() if t > dt}
        for p in g.players:
            if (p.alive and not p.cpu and p.carry is None and p.i not in self.wait
                    and len(self.cables) < len(self.open_pylons())
                    and math.hypot(p.x - self.x, p.y - self.y) < 40):
                self.cables[p.i] = p.carry = Cable(self, p)
                g.sfx("pickup", 1)
                if not self.on:
                    self.on = True
                    g.banner("LIVE CABLE! DRAG IT TO A PYLON", 3)
        for cable in list(self.cables.values()):
            self.run_cable(cable, dt)
        if self.cables:
            self.wave -= dt
            if self.wave <= 0:
                self.wave = max(4.0, 6.5 - 0.2 * g.level)
                g.spawn_wave(self.x, self.y, 2 + g.level // 2, 380, 470)
        for i, pi in self.linked.items():
            self.tesla(i, pi, dt)
        if self.charge is None and len(self.linked) == 3:
            self.charge = 0.0
            self.raid = 1.5
            g.banner("CHARGING! GUARD THE LINES", 3)
            g.sfx("alarm", 1)
        if self.charge is None:
            return
        self.send_raiders(dt)
        if len(self.linked) == 3:
            self.charge = min(self.CHARGE, self.charge + dt)
            if self.charge >= self.CHARGE:
                self.surge = self.SURGE
                g.banner("POWER SURGE!", 2.5)
                g.explode(self.x, self.y, 520, 320, safe=True)

    def raiders(self):
        return [e for e in self.g.enemies if not e.dead and getattr(e, "chew", None) and e.chew[0] is self]

    def wants(self, line):
        return not self.done and self.surge is None and line in self.linked

    def send_raiders(self, dt):
        """Crawlers that go for the plugged-in lines instead of the troopers."""
        self.raid -= dt
        if self.raid > 0 or not self.linked:
            return
        g = self.g
        duo = len(g.alive_players()) > 1
        self.raid = 3.0 if duo else 3.8
        room = (7 if duo else 4) - len(self.raiders())
        i = min(self.linked, key=lambda k: (self.line[k], g.rng.random()))    # gang up on the weakest
        px, py = self.pylons[i]
        aim = math.atan2(py - self.y, px - self.x) + g.rng.choice((-1, 1)) * g.rng.uniform(0.75, 1.05)
        for _ in range(min(room, 3 if duo else 2)):
            far = g.rng.uniform(330, 390)
            x, y = g.free_point(self.x + math.cos(aim) * far + g.rng.uniform(-30, 30),
                                self.y + math.sin(aim) * far + g.rng.uniform(-30, 30), 10)
            e = g.add_enemy("crawler", x, y, None)
            # they bite near the generator end, mostly out of the tesla coil's reach
            e.chew = (self, i, g.rng.uniform(0.15, 0.27))

    def bite_spot(self, i, u):
        px, py = self.pylons[i]
        return self.x + (px - self.x) * u, self.y + (py - self.y) * u

    def bite(self, i, dt):
        g = self.g
        self.line[i] -= 12.0 * dt
        if self.line[i] > 0:
            return
        x, y = self.bite_spot(i, 0.22)
        del self.linked[i]
        for _ in range(5):
            self.bolts.append([x, y, x + g.rng.uniform(-50, 50), y + g.rng.uniform(-50, 50), 0.35])
        g.popup("LINE CUT!", x, y - 24, (255, 110, 80))
        g.banner("LINE CUT! RUN A NEW CABLE", 3)
        g.sfx("alarm", 1)

    def run_cable(self, cable, dt):
        g, p = self.g, cable.p
        if not p.alive or p.carry is not cable:
            cable.drop()
            return
        if math.hypot(p.x - self.x, p.y - self.y) > self.REACH + 18:
            g.popup("CABLE PULLED LOOSE", p.x, p.y - 26, (255, 190, 90))
            cable.drop()
            return
        cable.reel(dt)
        for i in self.open_pylons():
            px, py = self.pylons[i]
            if math.hypot(p.x - px, p.y - py) < 34:
                self.linked[i] = p.i
                self.line[i] = 100.0
                cable.drop(0.5)
                g.sfx("success", 1)
                g.popup("PYLON ONLINE", px, py - 70, (150, 240, 255))
                if self.charge is not None:
                    g.banner("LINE RESTORED - GUARD IT", 2.5)
                elif len(self.linked) < 3:
                    g.banner("PYLON %d OF 3 ONLINE" % len(self.linked), 2.5)
                    g.spawn_wave(px, py, 2 + g.level // 2, 260, 360)
                return
        bitten = False
        for e in list(g.enemies):
            if e.dead or getattr(e, "zapped", 0) > g.t:
                continue
            hit = cable.touching(e.x, e.y, e.r + 7)
            if hit is None:
                continue
            bitten = True
            big = e.mhp >= 60
            e.zapped = g.t + (0.6 if big else 0.35)
            cable.integrity -= 10 if big else 4
            self.bolts.append([hit[0], hit[1], e.x, e.y, 0.12])
            g.dmg_enemy(e, 18, p.i, kb=(e.x - hit[0], e.y - hit[1], 230))
        if cable.integrity <= 0:
            g.popup("CABLE CHEWED THROUGH!", p.x, p.y - 26, (255, 110, 80))
            g.sfx("death", 0.5)
            for a, b in zip(cable.nodes[::3], cable.nodes[3::3]):
                self.bolts.append([a[0], a[1], b[0], b[1], 0.3])
            cable.drop(2.0)
        elif not bitten:
            cable.integrity = min(100.0, cable.integrity + 7 * dt)

    def tesla(self, i, pi, dt):
        self.zap[i] -= dt
        if self.zap[i] > 0:
            return
        g, (x, y) = self.g, self.pylons[i]
        near = [e for e in g.enemies if not e.dead and math.hypot(e.x - x, e.y - y) < 150 + e.r]
        if near:
            e = min(near, key=lambda e: math.hypot(e.x - x, e.y - y))
            self.zap[i] = 0.9
            self.bolts.append([x, y - 46, e.x, e.y, 0.16])
            g.dmg_enemy(e, 30, pi)


# ---- pop-up puzzle terminals: the player is locked at the terminal (partner must cover them) -----------------
class MiniObj(Obj):
    freeze = True

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        self.hacker = None
        self.radio = False
        self.alarm = 0.0
        self.alarmed = False
        self.bail = 0.0
        self.armed = False
        self.pen_t = 0.0
        self.flash = 0.0
        self.good = 0.0
        g.make_pack(x, y, 2 + g.level // 2, 300, near=(x, y), spread=180)

    def usable(self):
        return self.hacker is None and not self.done

    def interact(self, p, held, pressed, dt):
        if pressed and self.hacker is None:
            self.hacker = p
            p.hack = self
            self.bail = 0.0
            self.armed = False
            self.begin()
            self.g.sfx("beep", 1)
            if not self.alarmed:
                self.alarmed = True
                self.alarm = 2.0

    def cancel(self):
        if self.hacker:
            self.hacker.hack = None
        self.hacker = None
        self.radio = False

    def feed(self, p, inp, dt):
        if inp.get("wpnp") and not isinstance(self.g,Academy):
            self.radio = not self.radio
            self.g.sfx("beep" if self.radio else "back",.8)
        if inp.get("act"):
            if self.armed:
                self.bail += dt
                if self.bail >= 0.8:
                    self.cancel()
                    return
        else:
            self.armed = True
            self.bail = 0.0
        self.run(p, inp, dt)

    def wrong(self):
        self.flash = 0.5
        self.g.sfx("wrong", 1)
        if self.pen_t <= 0:
            self.pen_t = 6.0
            self.g.spawn_wave(self.x, self.y, 1 + self.g.level // 3, 330, 430)

    def right(self):
        self.good = 0.3
        self.g.sfx("beep", 0.9)

    def complete(self):
        self.cancel()
        self.finish()

    def update(self, dt):
        self.flash = max(0.0, self.flash - dt)
        self.good = max(0.0, self.good - dt)
        self.pen_t = max(0.0, self.pen_t - dt)
        if self.alarm > 0:
            self.alarm -= dt
            if self.alarm <= 0:
                self.g.banner("ALARM TRIGGERED!", 2.0)
                self.g.spawn_wave(self.x, self.y, 3 + self.g.level // 2, 380, 480)
        h = self.hacker
        if h and not h.alive:
            self.cancel()
        elif h and not self.done:
            self.tick(dt)

    def begin(self):
        pass

    def run(self, p, inp, dt):
        pass

    def tick(self, dt):
        pass


class MathObj(MiniObj):
    kind = "math"

    def begin(self):
        self.streak = 0
        self.need = 3 if self.g.level < 5 else 4
        self.newq()

    def newq(self):
        L = self.g.level
        r = random
        if L <= 2:
            if r.random() < 0.7:
                a, b = r.randint(1, 9), r.randint(1, 9)
                self.q, self.ans = "%d + %d" % (a, b), a + b
            else:
                a, b = r.randint(5, 15), r.randint(1, 9)
                self.q, self.ans = "%d - %d" % (a, b), a - b
        elif L <= 4:
            if r.random() < 0.55:
                a, b = r.randint(10, 40), r.randint(5, 30)
                self.q, self.ans = "%d + %d" % (a, b), a + b
            else:
                a, b = r.randint(25, 60), r.randint(5, 24)
                self.q, self.ans = "%d - %d" % (a, b), a - b
        else:
            k = r.random()
            if k < 0.45:
                a, b = r.randint(3, 12), r.randint(3, 12)
                self.q, self.ans = "%d x %d" % (a, b), a * b
            elif k < 0.75:
                a, b = r.randint(20, 90), r.randint(10, 60)
                self.q, self.ans = "%d + %d" % (a, b), a + b
            else:
                a, b = r.randint(40, 99), r.randint(10, 39)
                self.q, self.ans = "%d - %d" % (a, b), a - b
        cands = [self.ans + d for d in (1, -1, 2, -2, 10, -10, 3, -3) if self.ans + d >= 0]
        random.shuffle(cands)
        opts = [self.ans] + cands[:3]
        random.shuffle(opts)
        self.choices = dict(zip("udlr", opts))
        self.t = self.tmax = max(6.0, 12.0 - 0.4 * L)

    def run(self, p, inp, dt):
        for d in inp.get("fp", ()):
            if self.choices[d] == self.ans:
                self.streak += 1
                self.right()
                if self.streak >= self.need:
                    self.complete()
                    return
                self.newq()
            else:
                self.streak = 0
                self.wrong()
                self.newq()

    def tick(self, dt):
        self.t -= dt
        if self.t <= 0:
            self.streak = 0
            self.wrong()
            self.newq()

    def status(self):
        return "DONE" if self.done else ("%d/%d" % (self.streak, self.need) if self.hacker else "LOCKED")


class HackObj(MiniObj):
    kind = "hack"

    def __init__(self, g, x, y):
        super().__init__(g, x, y)
        self.seq = []
        self.idx = 0
        self.fail_t = 0.0

    def begin(self):
        n = min(8, 4 + self.g.level // 2)
        self.seq = [random.choice("udlr") for _ in range(n)]
        self.idx = 0

    def key(self, d):
        if not self.hacker:
            return
        if d == self.seq[self.idx]:
            self.idx += 1
            self.g.sfx("beep", 0.8)
            if self.idx >= len(self.seq):
                self.complete()
        else:
            self.idx = 0
            self.fail_t = 0.4
            self.g.sfx("wrong", 1)

    def run(self, p, inp, dt):
        for d in inp.get("fp", ()):
            self.key(d)

    def tick(self, dt):
        self.fail_t = max(0.0, self.fail_t - dt)

    def status(self):
        return "DONE" if self.done else ("%d/%d" % (self.idx, len(self.seq)) if self.hacker else "LOCKED")


class MemoryObj(MiniObj):
    kind = "memory"
    NOTE = {"u": "n2", "d": "n0", "l": "n1", "r": "n3"}

    def begin(self):
        L = self.g.level
        self.rounds = 3 if L < 4 else 4
        self.round = 0
        self.seq = [random.choice("udlr") for _ in range(3 + L // 4)]
        self.start_show()

    def start_show(self):
        self.state = "show"
        self.si = 0
        self.st = 0.7
        self.lit = None
        self.idx = 0

    def light(self, d, t=0.25):
        self.lit = d
        self.lit_t = t
        self.g.sfx(self.NOTE[d], 0.8)

    def tick(self, dt):
        if self.lit is not None:
            self.lit_t -= dt
            if self.lit_t <= 0:
                self.lit = None
        if self.state == "show":
            self.st -= dt
            if self.st <= 0:
                if self.si >= len(self.seq):
                    self.state = "input"
                    self.idx = 0
                else:
                    self.light(self.seq[self.si], 0.4)
                    self.si += 1
                    self.st = 0.62
        elif self.state in ("ok", "fail"):
            self.st -= dt
            if self.st <= 0:
                if self.state == "ok":
                    self.seq.append(random.choice("udlr"))
                self.start_show()

    def run(self, p, inp, dt):
        if self.state != "input":
            return
        for d in inp.get("fp", ()):
            if self.state != "input":
                break
            if d == self.seq[self.idx]:
                self.light(d, 0.2)
                self.idx += 1
                if self.idx >= len(self.seq):
                    self.round += 1
                    if self.round >= self.rounds:
                        self.complete()
                        return
                    self.state, self.st = "ok", 0.9
                    self.good = 0.5
            else:
                self.wrong()
                self.state, self.st = "fail", 1.2

    def status(self):
        return "DONE" if self.done else ("%d/%d" % (self.round, self.rounds) if self.hacker else "LOCKED")


class MazeObj(MiniObj):
    kind = "maze"

    def begin(self):
        L = self.g.level
        self.cols = min(11, 7 + L // 3)
        self.rows = min(13, self.cols + 2)
        self.limit = max(24.0, 52.0 - 2 * L)
        self.gen()

    def gen(self):
        c, r = self.cols, self.rows
        self.open = {}
        for y in range(r):
            for x in range(c):
                self.open[(x, y)] = set()
        seen = {(0, 0)}
        stack = [(0, 0)]
        while stack:
            x, y = stack[-1]
            nb = [(x + dx, y + dy, d, o) for dx, dy, d, o in ((1, 0, "r", "l"), (-1, 0, "l", "r"), (0, 1, "d", "u"), (0, -1, "u", "d"))
                  if 0 <= x + dx < c and 0 <= y + dy < r and (x + dx, y + dy) not in seen]
            if not nb:
                stack.pop()
                continue
            nx, ny, d, o = random.choice(nb)
            self.open[(x, y)].add(d)
            self.open[(nx, ny)].add(o)
            seen.add((nx, ny))
            stack.append((nx, ny))
        self.path = [(0, 0)]
        self.t = self.limit
        self.last = None
        self.rep = 0.0
        self.won = 0.0

    def step(self, d):
        x, y = self.path[-1]
        if d not in self.open[(x, y)]:
            return
        dx, dy = DIR_VEC[d]
        nxt = (x + dx, y + dy)
        if len(self.path) >= 2 and self.path[-2] == nxt:
            self.path.pop()
        else:
            self.path.append(nxt)
        self.g.sfx("menu", 0.5)
        if nxt == (self.cols - 1, self.rows - 1):
            self.won = 0.5
            self.g.sfx("success", 0.8)

    def run(self, p, inp, dt):
        if self.won > 0:
            return
        for d in inp.get("fp", ()):
            self.step(d)
        mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
        d = None
        if abs(mx) >= abs(my) and abs(mx) > 0.3:
            d = "r" if mx > 0 else "l"
        elif abs(my) > 0.3:
            d = "d" if my > 0 else "u"
        if d is None:
            self.last = None
            return
        if d != self.last:
            self.last = d
            self.rep = 0.26
            self.step(d)
        else:
            self.rep -= dt
            if self.rep <= 0:
                self.rep = 0.1
                self.step(d)

    def tick(self, dt):
        if self.won > 0:
            self.won -= dt
            if self.won <= 0:
                self.complete()
            return
        self.t -= dt
        if self.t <= 0:
            self.wrong()
            self.gen()

    def status(self):
        return "DONE" if self.done else ("%d" % max(0, int(self.t)) if self.hacker else "LOCKED")


class SlideObj(MiniObj):
    """3x3 sliding picture puzzle. Pressing a direction slides the tile next to the gap that way."""
    kind = "slide"

    def begin(self):
        self.last = None
        self.rep = 0.0
        if hasattr(self,"tiles"):
            return
        self.pic = random.randrange(4)
        self.won = 0.0
        self.moves = 0
        while True:
            self.tiles = list(range(9))
            b = 8
            prev = None
            trail = [8]
            for _ in range(22 + min(self.g.level, 12) * 3):
                nb = [n for n in self.neighbors(b) if n != prev]
                n = random.choice(nb)
                self.tiles[b], self.tiles[n] = self.tiles[n], self.tiles[b]
                prev, b = b, n
                trail.append(b)
            self.blank = b
            if self.tiles != list(range(9)):
                break
        # the presses that undo the shuffle (used by tests / hints)
        self.sol = []
        for i in range(len(trail) - 1, 0, -1):
            ax, ay = trail[i] % 3, trail[i] // 3
            bx, by = trail[i - 1] % 3, trail[i - 1] // 3
            vx, vy = ax - bx, ay - by
            self.sol.append({(1, 0): "r", (-1, 0): "l", (0, 1): "d", (0, -1): "u"}[(vx, vy)])

    @staticmethod
    def neighbors(i):
        x, y = i % 3, i // 3
        return [ny * 3 + nx for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if 0 <= nx < 3 and 0 <= ny < 3]

    def move(self, d):
        dx, dy = DIR_VEC[d]
        bx, by = self.blank % 3, self.blank // 3
        tx, ty = bx - dx, by - dy
        if not (0 <= tx < 3 and 0 <= ty < 3):
            return
        t = ty * 3 + tx
        self.tiles[self.blank], self.tiles[t] = self.tiles[t], self.tiles[self.blank]
        self.blank = t
        self.moves += 1
        self.g.sfx("menu", 0.6)
        if self.tiles == list(range(9)):
            self.won = 0.9
            self.g.sfx("success", 0.9)

    def run(self, p, inp, dt):
        if self.won > 0:
            return
        for d in inp.get("fp", ()):
            self.move(d)
        mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
        d = None
        if abs(mx) >= abs(my) and abs(mx) > 0.3:
            d = "r" if mx > 0 else "l"
        elif abs(my) > 0.3:
            d = "d" if my > 0 else "u"
        if d is None:
            self.last = None
            return
        if d != self.last:
            self.last = d
            self.rep = 0.3
            self.move(d)
        else:
            self.rep -= dt
            if self.rep <= 0:
                self.rep = 0.16
                self.move(d)

    def tick(self, dt):
        if self.won > 0:
            self.won -= dt
            if self.won <= 0:
                self.complete()

    def status(self):
        return "DONE" if self.done else ("%d MOVES" % self.moves if self.hacker else "LOCKED")


class DrillObj(MiniObj):
    def __init__(self,g,x,y,kind):
        self.kind = kind
        super().__init__(g,x,y)

    def begin(self):
        if not hasattr(self,"board") or self.kind not in drills.lab.LESSONS and not isinstance(self.board,remote_ops.Remote):
            self.board = drills.Drill(self.kind,self.g.level,getattr(self.g,"category","Mixed"))
            if isinstance(self.board,remote_ops.Remote):
                self.board.sound=self.g.sfx

    def result(self,ok):
        if ok is True:
            self.complete()
        elif ok is False:
            self.wrong()
        elif ok=="guess":
            self.right()

    def run(self,p,inp,dt):
        self.result(self.board.input(inp,dt))

    def tick(self,dt):
        self.result(self.board.tick(dt))

    def status(self):
        return "DONE" if self.done else "BUSY" if self.hacker else "LOCKED"


class CoreObj(core_survey.Survey, Obj):
    pass


OBJ_CLASS = {"slide": SlideObj, "math": MathObj, "memory": MemoryObj, "maze": MazeObj, "fuel": FuelObj, "power": PowerObj, "towers": TowerObj, "rescue": RescueObj, "upload": UploadObj, "hack": HackObj, "nests": NestObj, "samples": SampleObj, "boss": BossObj}


# ---------------------------------------------------------------------------------------------------------
OBJ_CLASS.update({k:partial(DrillObj,kind=k) for k in drills.CATALOG})
OBJ_CLASS["ancient"] = AncientObj
for key in campaign.MISSIONS:
    OBJ_CLASS[key]=partial(expeditions.Expedition,kind=key)
OBJ_CLASS["core"] = CoreObj
for key in operations.MISSIONS:
    OBJ_CLASS[key] = partial(operations.Operation,kind=key)
OBJ_CLASS["bridge"] = bridge.Bridge
OBJ_CLASS["pipeline"] = flow.FlowRace
OBJ_CLASS["rover"] = rover.Rover
OBJ_CLASS["artillery"] = cannon.Cannon
OBJ_CLASS["drill"] = deep_drill.Drill
OBJ_CLASS["dishes"] = satlock.SatelliteLock
OBJ_CLASS["temple"] = tomb.Temple
OBJ_CLASS["reactor"] = meltdown.Reactor
OBJ_CLASS["charges"] = arming.Charges
OBJ_CLASS["scientists"] = research.Research
OBJ_CLASS["train"] = train_chase.TrainJob
OBJ_CLASS["titan"] = titan.Titan
OBJ_CLASS["portal"] = nightgate.NightGate
for key in HUNTS:
    OBJ_CLASS[key] = partial(HuntObj,kind=key)


class VintageObj(DrillObj):
    """Optional, unmarked cabinet. Never occupies an extraction objective slot."""
    def finish(self):
        if self.done:return
        self.done=True
        g=self.g
        g.salvage.timers["shield"]+=30
        g.salvage.timers["drone"]+=90
        g.salvage.ammo=True
        g.banner("RELIC CACHE - SHIELDS + DRONES + INFINITE AMMO",4)
        g.sfx("pickup",1)


class Academy:
    """Minimal terminal host. No planet, enemy list, scoring or save file."""
    def __init__(self,kind,level,sfx,category="Mixed"):
        self.category=category
        self.level,self.sfx = level,sfx
        self.player = Player(0)
        self.terminal = OBJ_CLASS[kind](self,0,0)
        self.terminal.interact(self.player,False,True,0)
        self.terminal.alarm = 0
        self.terminal.bail = 0

    def make_pack(self,*args,**kwargs):
        pass

    def spawn_wave(self,*args,**kwargs):
        pass

    def objective_done(self,o):
        self.sfx("success",1)

    def update(self,dt,inp):
        o = self.terminal
        if not o.hacker:
            return
        o.feed(self.player,inp,dt)
        o.update(dt)


class Game:
    GUARD = True

    def __init__(self, nplayers=2, diff=1, ff=False, sfx=None, seed=None, cpu=False, puzzle_bag=None, history=None, save_world=None, core_progress=None, discoveries=None):
        self.discoveries=discoveries if isinstance(discoveries,dict) else {}
        self.core_progress=core_progress if core_progress is not None else dict(visits=0,wins=0)
        self.history={} if history is None else history
        self.save_world=save_world or (lambda:None)
        self.n = nplayers
        self.solo = nplayers == 1
        self.diff = diff
        self.ff = ff
        self.snd_cb = sfx or (lambda *a: None)
        self.players = [Player(i) for i in range(nplayers)]
        self.run_stats = self.empty_stats()
        self.run_time = 0.0
        self.salvage = Salvage(self.players)
        if cpu and nplayers == 2:
            self.players[1].cpu = True
            self.players[1].name = "CPU"
        self.level = 0
        self.score = 0
        self.kills = 0
        self.reinf = {0: 5, 1: 4, 2: 3}[diff]
        self.planets = 0
        self.phase = "intro"
        self.go_t = 0.0
        self.rng = random.Random(seed)
        self.theme_rng = random.Random(seed)
        self.theme_bag = THEMES.copy()
        self.theme_rng.shuffle(self.theme_bag)
        self.next_seed = random.randint(1,10**6)
        self.boss_wins = dict.fromkeys(BOSSES,0)
        self.hive_wins = 0
        self.field_bag = []
        self.boss_bag = []
        self.last_boss = None
        self.puzzle_bag = puzzle_bag if puzzle_bag is not None else []
        if not self.puzzle_bag:
            self.puzzle_bag.extend(PUZZLES)
            self.rng.shuffle(self.puzzle_bag)
        self.used_names = []
        self.next_planet()

    # ---- helpers --------------------------------------------------------------------------------------
    def sfx(self, name, v=1.0):
        self.snd_cb(name, v)

    def snd(self, name, x, y, v=1.0):
        best = 9999
        for p in self.players:
            if p.alive:
                d = math.hypot(p.x - x, p.y - y)
                if d < best:
                    best = d
        if best < 800:
            self.snd_cb(name, v * max(0.2, 1 - best / 800))

    def banner(self, text, t=2.5, col=None):
        self.banner_t = [text, t, t]

    def popup(self, text, x, y, col=(255, 255, 255)):
        if len(self.popups) < 30:
            self.popups.append([text, x, y, 1.0, col])

    def add_score(self, pts, mult=True):
        self.score += int(pts * (self.mult if mult else 1))

    @property
    def mult(self):
        return 1 + min(7, self.combo // 6)

    def alive_players(self):
        return [p for p in self.players if p.alive]

    def empty_stats(self):
        return [dict(kills=0, dealt=0., taken=0., grenades=0, revives=0, deaths=0)
                for _ in self.players]

    def record_stat(self, player_index, key, value=1):
        self.mission_stats[player_index][key] += value
        self.run_stats[player_index][key] += value

    def crew_stats(self, stats):
        return [dict(stats[p.i], name=p.name, suit=p.suit, index=p.i)
                for p in self.players]

    # ---- planet setup -----------------------------------------------------------------------------------
    station_mode = False       # test flag: every planet is a fresh Cinder Station
    plan = None                # debug menu choices: level, planet, missions, secret, god

    def next_planet(self):
        if self.level:biosphere.flush(self)
        L = self.level = self.level + 1
        r = random
        # Reserve the next environment before offering weather upgrades.
        self.theme = self.theme_bag.pop()
        if not self.theme_bag:
            self.theme_bag = THEMES.copy()
            self.theme_rng.shuffle(self.theme_bag)
            if self.theme_bag[-1] is self.theme:
                self.theme_bag[0],self.theme_bag[-1] = self.theme_bag[-1],self.theme_bag[0]
        if self.plan and self.plan["planet"]:
            self.theme = next((t for t in THEMES if t["name"] == self.plan["planet"]), self.theme)
        self.forecast = self.theme_bag[-1]
        left = [n for n in PLANET_NAMES if n not in self.used_names and n not in [v["name"] for v in self.history.values()]] or PLANET_NAMES
        self.pname = r.choice(left)

        self.W = 1900 + 160 * min(L, 10)
        self.H = 2700 + 240 * min(L, 10)
        campaign.setup(self)
        self.used_names.append(self.pname)
        self.seed = self.next_seed
        self.next_seed = r.randint(1,10**6)
        self.hpm = (1 + 0.2 * (L - 1)) * {0: 0.85, 1: 1.0, 2: 1.2}[self.diff]
        self.spm = 1 + 0.02 * min(L - 1, 10)
        self.weather = Weather(self.theme,self.seed)
        self.enemies, self.bullets, self.parts, self.splats, self.pickups, self.popups = [], [], [], [], [], []
        self.cine = None                        # a cutscene that holds the game while it plays
        self.nades, self.booms, self.packs = [], [], []
        self.rocks = {}
        self.rock_list = []
        self.combo = 0
        self.combo_t = 0.0
        self.t = 0.0
        self.banner_t = None
        self.shake = [0.0, 0.0]
        self.dive = None
        self.objs = []
        self.station = None
        self.summary = None
        self.msg_all_done = False
        self.mission_kills = 0
        self.mission_deaths = 0
        self.mission_stats = self.empty_stats()
        # layout
        self.start = (self.W / 2, self.H - 260)
        self.ex = (r.uniform(500, self.W - 500), r.uniform(320, self.H * 0.22))
        wanted = self.plan["missions"] if self.plan else []
        pts = self.place_points(len(wanted) or min(8, 1 + (L + 2) // 2), 600)
        kinds = list(wanted[:len(pts)]) if wanted else self.pick_kinds(len(pts))
        bridge.layout(self, kinds, pts)
        self.exclude = [(self.start[0], self.start[1], 260), (self.ex[0], self.ex[1], 220)] + [(x, y, 360) for x, y in pts]
        if self.cut:
            self.exclude.extend((self.cut[0], y, 180) for y in range(0, self.H+100, 100))
            self.exclude.append((self.cut[0]-211, self.cut[1], 250))
        self.gorges=[pt for k,pt in zip(kinds,pts) if k=="bridge"]
        # Reopen historic crossings where the new deployment leaves both banks free.
        self.restored_gaps=[]
        for k,x,y,_ in self.changes:
            if k=="bridge" and (not self.cut or abs(x-self.cut[0])>420) and all(math.dist((x,y),pt)>570 for pt in [self.ex,self.start,*pts,*self.restored_gaps]):
                self.restored_gaps.append((x,y))
        self.gorges.extend(self.restored_gaps)
        self.exclude.extend((a,b,310 if k=="bridge" else 69) for k,a,b,_ in self.changes)
        frontier.setup(self)
        biosphere.setup(self)
        self.hive = hive.Hive(self) if self.theme["name"]=="THE HIVE" else None
        self.ponds = ecology.ponds(self) if self.theme["name"] in ("RAINMIRE","TEMPEST") else []
        self.make_rocks()
        biosphere.wildlife(self)
        for k, (x, y) in zip(kinds, pts):
            self.objs.append(OBJ_CLASS[k](self, x, y))
        if self.hive:
            self.objs.append(self.hive)
        for o in self.objs:
            if o.kind=="rover":
                o.plan_route()
        self.plants = ecology.plants(self)
        self.make_wild_packs()
        self.make_crates()
        self.supply_fx=[]
        self.salvage.scatter(self)
        self.vintage=None
        relic_rng=random.Random(self.seed^0xCA81)
        if relic_rng.random()<.02:
            for _ in range(120):
                x,y=relic_rng.randrange(150,self.W-150),relic_rng.randrange(150,self.H-150)
                if self.in_rock(x,y,65) or any(math.hypot(x-a,y-b)<r+70 for a,b,r in self.exclude):continue
                if any(math.hypot(x-a,y-b)<180 for a,b,_ in self.salvage.pods):continue
                self.vintage=VintageObj(self,x,y,"vintage")
                break
        # players
        for i, p in enumerate(self.players):
            p.reset_pos(self.start[0] + (i - (self.n - 1) / 2) * 60, self.start[1])
            p.pod = 1.0
            p.hp = p.mhp
            p.alive = True
            p.respawn = 0
            p.hack = None
            p.carry = None
            p.ride = None
            p.grenades = max(p.grenades, 2)
            if p.weapon != "blaster" and p.ammo <= 0:
                p.weapon = "blaster"
        self.ex_state = "locked"
        self.ex_hold = 0.0
        self.ex_t = 0.0
        self.ex_wave = 3.0
        self.ex_board = 0.0
        self.boarded = ()
        self.ex_clock = 0.0
        self.phase = "intro"
        self.intro_t = INTRO_DURATION
        self.secrets = anomalies.Director(self)
        if self.plan and self.plan["secret"]:
            self.secrets.force()
        if self.station_mode:
            station.install(self)

    def place_points(self, n, sep):
        pts = []
        tries = 0
        while len(pts) < n and tries < 2000:
            tries += 1
            x = self.rng.uniform(380, self.W - 380)
            y = self.rng.uniform(420, self.H - 1000)
            if math.hypot(x - self.start[0], y - self.start[1]) < 1000:
                continue
            if math.hypot(x - self.ex[0], y - self.ex[1]) < 800:
                continue
            if tries<700 and any(math.hypot(x-a,y-b)<(420 if k=="bridge" else 160)
                                 for k,a,b,_ in self.changes):
                continue
            if any(math.hypot(x - a, y - b) < sep for a, b in pts):
                continue
            pts.append((x, y))
        while len(pts) < n:
            pts.append((self.rng.uniform(380, self.W - 380), self.rng.uniform(900, self.H - 1000)))
        return pts

    def pick_kinds(self, n):
        # Puzzles scale their own difficulty. Deal the full catalog before repeating.
        action = [k for k in OBJ_KINDS if OBJ_MIN[k]<=self.level and k not in PUZZLES+BOSSES]
        out = []
        if n and self.level%3==0:
            if not self.boss_bag:
                self.boss_bag = list(BOSSES)
                self.rng.shuffle(self.boss_bag)
                if self.boss_bag[-1] == self.last_boss:
                    self.boss_bag[0],self.boss_bag[-1] = self.boss_bag[-1],self.boss_bag[0]
            self.last_boss = self.boss_bag.pop()
            out.append(self.last_boss)
        count = min(n//2, max(1,(n+1)//3)) if n else 0
        for _ in range(count):
            idx = next(i for i,k in enumerate(self.puzzle_bag) if k not in out)
            out.append(self.puzzle_bag.pop(idx))
            if not self.puzzle_bag:
                # Queue the next cycle now so even a new run avoids an immediate repeat.
                self.puzzle_bag.extend(PUZZLES)
                self.rng.shuffle(self.puzzle_bag)
                self.puzzle_bag.sort(key=lambda k: k in out)
        # Local jobs occupy an action slot, never a puzzle or scheduled boss.
        local = operations.LOCAL.get(self.theme["name"])
        if local and len(out)<n and self.rng.random()<.65:
            out.append(local)
        while len(out)<n:
            if not self.field_bag:
                self.field_bag = [k for k in OBJ_KINDS if k not in PUZZLES+BOSSES]
                self.rng.shuffle(self.field_bag)
            major=any(k in campaign.MISSIONS for k in out)
            eligible=[k for k in action if k not in out and not (major and k in campaign.MISSIONS)]
            pick = next((k for k in self.field_bag if k in eligible),None)
            if pick is None:
                # Leave locked and duplicate jobs for a later mission.
                pick = self.rng.choice(eligible)
            else:
                self.field_bag.remove(pick)
            out.append(pick)
        self.rng.shuffle(out)
        return out

    def boss_part(self,boss,kind,x,y,pack=None):
        # Boss strength depends on this species' victories, never the planet
        # number or the other boss. Ordinary bugs retain planet scaling.
        wins = self.boss_wins[boss]
        base = 1.82 if kind=="queen" else 1.0
        hp = base*(.85,1,1.2)[self.diff]*(1+.35*wins)
        e = Enemy(kind,x,y,hp,1.04+.05*wins,pack)
        e.boss_attack = True
        e.rank = wins+1
        e.cadence = 1 + .1*min(wins,8)
        e.warning = None
        self.enemies.append(e)
        return e

    def scenery_clear(self, x, y, half_size):
        # The largest prop sprite is 2*r+12 including its shadow. Reserve
        # the whole square plus four pixels between adjacent sprites.
        # Even two largest props span only 104px center to center, so
        # the neighboring 128px buckets cover every possible overlap.
        cx, cy = int(x) >> 7, int(y) >> 7
        for gx in range(cx-1, cx+2):
            for gy in range(cy-1, cy+2):
                for rx, ry, rr, _ in self.rocks.get((gx, gy), ()):
                    gap = half_size + rr + 6 + 4
                    if abs(x-rx) < gap and abs(y-ry) < gap:
                        return False
        return True

    def make_rocks(self):
        n = int(self.W * self.H / 80000)
        tries = 0
        cnt = 0
        while cnt < n and tries < n * 6:
            tries += 1
            x = self.rng.uniform(40, self.W - 40)
            y = self.rng.uniform(40, self.H - 40)
            r = self.rng.choice([18, 22, 26, 30, 36, 44])
            if not self.scenery_clear(x,y,r+6):
                continue
            if self.sky_gaps and frontier.void(self,x,y,r+18):continue
            if self.ponds and ecology.in_pond(self,x,y,r):
                continue
            if self.theme["name"] in ("OCEANIC","CORALLIA") and any(
                ecology.ocean_cell(int(x+dx)//64,int(y+dy)//64,True)!="island"
                for dx in (-r,0,r) for dy in (-r,0,r)):
                continue
            if any(math.hypot(x - a, y - b) < c + r for a, b, c in self.exclude):
                continue
            rock = (x, y, r, self.rng.randint(0, 5))
            self.rocks.setdefault((int(x) >> 7, int(y) >> 7), []).append(rock)
            self.rock_list.append(rock)
            cnt += 1

    def crossing_open(self):
        return any(o.kind=="bridge" and (o.done or o.phase=="built") for o in self.objs)

    def in_rock(self, x, y, r=0,ground=True):
        if self.station:return self.station.solid(x,y,r,ground)
        if ground and self.cut and abs(x-self.cut[0]) < bridge.EDGE+r:
            if abs(y-self.cut[1])+r >= bridge.LANE or not self.crossing_open():
                return True
        if ground and self.sky_gaps and frontier.void(self,x,y,r):return True
        cx, cy = int(x) >> 7, int(y) >> 7
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for rx, ry, rr, _ in self.rocks.get((gx, gy), ()):
                    if (x - rx) ** 2 + (y - ry) ** 2 < (rr + r) ** 2:
                        return True
        return False

    def free_point(self, x, y, r):
        x = max(60, min(self.W - 60, x))
        y = max(60, min(self.H - 60, y))
        for i in range(30):
            if self.sky_gaps and frontier.void(self,x,y,r):
                for u,v in self.sky_gaps:
                    if abs(x-u)<152+r and abs(y-v)<=180+r:
                        if r<25:y=v
                        else:x=u+(154+r)*(1 if x>u else -1)
                        break
            for a,b in self.gorges:
                if abs(x-a)<120+r and (self.cut==(a,b) or abs(y-b)<277+r):
                    x=a+(125+r if x>=a else -125-r)
            if not self.in_rock(x, y, r):
                return x, y
            x += self.rng.uniform(-60, 60)
            y += self.rng.uniform(-60, 60)
            x = max(60, min(self.W - 60, x))
            y = max(60, min(self.H - 60, y))
        return x, y

    def rand_types(self, n):
        L = self.level
        out = []
        for _ in range(n):
            r = self.rng.random()
            if self.next_native or self.bio_rng.random()<min(.30,.19+.011*L):
                out.append(self.native)
                self.next_native=False
            elif L >= 3 and r < 0.10:
                out.append("bomber")
            elif L >= 2 and r < 0.10 + min(0.14, 0.04 * L):
                out.append("brute")
            elif r < 0.30 + min(0.12, 0.02 * L):
                out.append("spitter")
            else:
                out.append("crawler")
        return out

    def enemy_shot(self, x, y, vx, vy, dmg, life, col):
        return Bullet(x, y, vx, vy, dmg, life, True, col=col, r=5)

    def make_bullet(self, x, y, vx, vy, dmg, life, pi):
        return Bullet(x, y, vx, vy, dmg, life, False, 1, 0, (255, 214, 120), pi, "blaster", 5)

    def add_enemy(self, kind, x, y, pack, hp_mult_extra=1.0):
        e = Enemy(kind, x, y, self.hpm * hp_mult_extra, self.spm, pack)
        if kind in biosphere.SPEC:biosphere.prepare(self,e)
        self.enemies.append(e)
        return e

    def make_pack(self, x, y, n, trig_r=330, near=None, spread=140):
        pk = Pack(x, y, trig_r)
        self.packs.append(pk)
        for k in self.rand_types(n):
            a = self.rng.uniform(0, TAU)
            d = self.rng.uniform(40, spread)
            px, py = self.free_point(x + math.cos(a) * d, y + math.sin(a) * d, 14)
            pk.members.append(self.add_enemy(k, px, py, pk))
        return pk

    def make_wild_packs(self):
        n = min(30, 4 + 2 * self.level)
        tries = 0
        made = 0
        while made < n and tries < 400:
            tries += 1
            x = self.rng.uniform(300, self.W - 300)
            y = self.rng.uniform(300, self.H - 300)
            if math.hypot(x - self.start[0], y - self.start[1]) < 700:
                continue
            if math.hypot(x - self.ex[0], y - self.ex[1]) < 300:
                continue
            self.make_pack(x, y, self.rng.randint(2, 3 + self.level // 2), 300, spread=120)
            made += 1

    def make_crates(self):
        for _ in range(7 + self.level):
            x, y = self.free_point(self.rng.uniform(200, self.W - 200), self.rng.uniform(300, self.H - 300), 16)
            r = self.rng.random()
            kind = "weapon" if r < 0.5 else "health" if r < 0.8 else "grenade"
            self.pickups.append(dict(x=x, y=y, kind=kind, w=self.rng.choice(WEAPON_ORDER), age=self.rng.random() * 3, crate=True))

    # ---- waves ------------------------------------------------------------------------------------------------
    def spawn_wave(self, cx, cy, n, rmin, rmax, extraction=False):
        if self.station:
            return
        L = self.level
        alive_n = len(self.enemies)
        if alive_n > 120:
            return
        for k in self.rand_types(n):
            for _ in range(8):
                a = self.rng.uniform(0, TAU)
                d = self.rng.uniform(rmin, rmax)
                x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
                if 40 < x < self.W - 40 and 40 < y < self.H - 40 and not self.in_rock(x, y, 12):
                    self.add_enemy(k, x, y, None)
                    break
        self.sfx("alert", 0.6)

    # ---- scoring / kill -----------------------------------------------------------------------------------------
    def objective_done(self, o):
        if o.kind=="splitter":biosphere.tally(self,"splitter")
        campaign.complete(self,o)
        if o.kind=="lander":
            x,y=self.free_point(o.x+88,o.y,28)
            self.salvage.pods.append((x,y,"shield"))
            self.popup("SUPPLY POD",x,y-22)
        if o.kind in ("bombing","botrun"):
            self.explode(o.x,o.y,175,180,safe=True)
        if o.kind == "grid":
            self.popup(f"OUTPUT {o.board.submitted}V",o.x,o.y-30,(92,246,163))
        if o.kind in BOSSES:
            self.boss_wins[o.kind] += 1
        L = self.level
        self.add_score(1000 * L, mult=False)
        self.sfx("success", 1)
        self.banner("OBJECTIVE COMPLETE: " + OBJ_LABEL[o.kind], 2.5)
        if o.kind == "rescue":
            self.popup("THANKS!", o.x, o.y - 30, (255, 255, 120))
        if o.kind!="hive" and all(x.done for x in self.objs):
            self.ex_state = "ready"
            self.msg_all_done = True
            self.banner("ALL DONE! GET TO EXTRACTION!", 3.5)
            self.sfx("alarm", 1)

    def kill(self, e, by=None):
        if e.dead:
            return
        e.dead = True
        key=biosphere.identify(e)
        if key not in ("splitter","pod","seed","barrier",*station_foes.KINDS) and (key in biosphere.CHIEFS or by in range(len(self.players))):
            biosphere.tally(self,key)
        biosphere.death(self,e)
        d = ENEMY[e.kind]
        self.add_score(d["pts"] * (1 + 0.1 * (self.level - 1)))
        self.kills += 1
        self.mission_kills += 1
        if by is not None and 0 <= by < len(self.players):
            self.players[by].kills += 1
            self.record_stat(by,"kills")
        self.combo += 1
        self.combo_t = 3.4
        col = (140,244,255) if e.frozen else (110, 200, 70) if e.kind != "bomber" else (255, 150, 60)
        if e.kind in biosphere.SPEC:col=biosphere.SPEC[e.kind].col
        n = 6 if e.kind in ("crawler", "spitter", "bomber") else 18
        if e.kind == "nest":
            n = 30
        for _ in range(n):
            a = self.rng.uniform(0, TAU)
            s = self.rng.uniform(40, 200)
            self.parts.append([e.x, e.y, math.cos(a) * s, math.sin(a) * s, 0.5, 0.5, col, self.rng.choice((2, 3, 4))])
        self.splats.append((e.x, e.y, e.r * self.rng.uniform(0.8, 1.4), col, self.t))
        if len(self.splats) > 140:
            self.splats.pop(0)
        if e.kind == "bomber":
            self.explode(e.x, e.y, 60, 34, False, True)
        elif e.kind in ("brute", "queen", "nest", "tower"):
            self.explode(e.x, e.y, 70, 0, False, False)
            if e.kind != "nest":
                self.sfx("boom", 1)
        self.snd("squish" if e.kind not in ("brute", "queen", "nest") else "boom", e.x, e.y)
        if e.kind=="organ":
            self.shake = [.35,.35]
            self.banner(e.organ+" DESTROYED!",1.6)
            self.sfx("boom",.9)
        elif e.kind in ("queen","abyss","heart"):
            self.banner({"queen":"BROOD MOTHER DOWN!","abyss":"ABYSSAL DOWN!","heart":"HEART DESTROYED!"}[e.kind],2.5)
            for _ in range(6):
                self.drop(e.x + self.rng.uniform(-50, 50), e.y + self.rng.uniform(-50, 50), force=True)
        elif self.rng.random() < (0.07 if e.kind in ("crawler","cindermite") else 0.22) * (1 + 0.4 * max(p.n("luck") for p in self.players)):
            self.drop(e.x, e.y)
        elif e.kind == "nest":
            self.drop(e.x, e.y, force=True)
        if e.pack and e in e.pack.members:
            e.pack.members.remove(e)

    def drop(self, x, y, force=False):
        if self.sky_gaps and frontier.void(self,x,y):x,y=self.free_point(x,y,12)
        r = self.rng.random()
        kind = "health" if r < 0.45 else "weapon" if r < 0.8 else "grenade"
        self.pickups.append(dict(x=x, y=y, kind=kind, w=self.rng.choice(WEAPON_ORDER), age=0.0, crate=False))

    def hurt_player(self, p, dmg, kx=0.0, ky=0.0, boss_attack=False, hazard=False):
        if not p.alive or p.inv > 0 or p.pod > 0:
            return
        if self.plan and self.plan["god"]:
            return
        if self.salvage.timers["shield"] or (not self.dive and self.salvage.evade(self, p)):
            return
        scale = 1.0 if boss_attack or hazard else 1 + .06*(self.level-1)
        dmg *= (.75,1.0,1.3)[self.diff] * scale * (.92 ** p.n("armor"))
        p.since_hit = 0.0
        if p.cpu:
            dmg *= 0.7
        self.record_stat(p.i,"taken",min(p.hp, dmg))
        p.hp -= dmg
        p.inv = 0.45
        p.flash = 0.2
        p.vx += kx
        p.vy += ky
        self.shake[p.i] = 0.2
        self.sfx("hurt", 0.9)
        self.combo = max(0, self.combo - 4)
        if p.hp <= 0:
            self.down(p)

    def down(self, p):
        p.alive = False
        p.hp = 0
        p.charge = None
        p.revive = 0.0
        if self.solo and self.reinf:
            self.call_pod(p)
        p.deaths += 1
        self.record_stat(p.i,"deaths")
        self.mission_deaths += 1
        if p.hack:
            p.hack.cancel()
        if p.carry:
            p.carry.drop()
        for _ in range(16):
            a = self.rng.uniform(0, TAU)
            s = self.rng.uniform(40, 220)
            self.parts.append([p.x, p.y, math.cos(a) * s, math.sin(a) * s, 0.7, 0.7, Player.COLORS[p.i], 3])
        self.sfx("death", 1)
        self.banner("%s IS DOWN!" % p.name, 2.0)
        self.combo = 0

    def explode(self, x, y, r, dmg, by_player=True, hurt_players=False, pi=-1, safe=False):
        self.booms.append([x, y, r, 0.0])
        self.shake = [max(s, 0.18 if r > 50 else 0) for s in self.shake]
        if dmg > 0:
            for e in self.enemies:
                if e.dead:
                    continue
                d = math.hypot(e.x - x, e.y - y)
                if d < r + e.r:
                    f = 1 - 0.5 * min(1.0, d / (r + e.r))
                    self.dmg_enemy(e, dmg * f, pi, kb=(e.x - x, e.y - y, 260))
        if not safe and (hurt_players or self.ff):
            for p in self.players:
                if p.alive:
                    d = math.hypot(p.x - x, p.y - y)
                    if d < r + 10:
                        self.hurt_player(p, dmg * 0.9 if not by_player else dmg * 0.35, (p.x - x) * 2, (p.y - y) * 2)
        self.snd("boom", x, y)

    def dmg_enemy(self, e, dmg, pi=-1, kb=None):
        if e.dead or (e.kind in ("tendril","abyss") and e.t < .6):
            return
        if e.kind in station_foes.KINDS:
            if getattr(e,"under",False):
                return
            dmg=station_foes.hit(self,e,dmg,kb)
        elif e.kind in biosphere.SPEC:
            dmg=biosphere.hit(self,e,dmg,pi)
            if dmg<=0:return
        elif pi in range(len(self.players)) and e.kind not in ("pod","seed","barrier"):
            biosphere.discover(self,biosphere.identify(e))
        if getattr(e,"shielded",False):
            if 0<=pi<len(self.players) and getattr(e,"block_notice",0)<=self.t:
                self.popup("SHIELDED - POP THE PODS",e.x,e.y-96,(150,240,255))
                e.block_notice = self.t+1.5
            return
        if getattr(e,"specimen",False):
            if e.hp<=e.mhp*.3:
                return
            dmg = min(dmg,max(0,e.hp-1))
        if e.kind=="prism" and 0<=pi<len(self.players):
            p = self.players[pi]
            if math.hypot(p.x-e.x,p.y-e.y)>=284:
                if e.block_notice<=self.t:
                    self.popup("ENTER CYAN RING",p.x,p.y-22,(100,244,255))
                    e.block_notice = self.t+1.5
                return
        if e.kind=="ironhorn" and e.state!="stunned":
            dmg *= .18
        elif e.kind=="prism" and e.state=="sweep":
            dmg *= .3
        # Even a single heavy hit must leave the hunt beast alive to retreat.
        if getattr(e, "retreat_hp", 0):
            dmg = min(dmg, e.hp-e.retreat_hp)
            if dmg <= 0:
                return
        if 0 <= pi < len(self.players):
            self.record_stat(pi,"dealt",min(e.hp, dmg))
        e.hp -= dmg
        e.hurt = 0.09
        if e.pack and not e.pack.trig:
            e.pack.trig = True
        if kb and e.kind not in ("heart","organ","egg","root","barrier"):
            d = math.hypot(kb[0], kb[1]) or 1.0
            m = 1.0 if e.kind in ("crawler", "spitter", "bomber") else 0.15
            e.kx += kb[0] / d * kb[2] * m
            e.ky += kb[1] / d * kb[2] * m
        if e.hp <= 0:
            self.kill(e, pi)

    # ---- per frame ---------------------------------------------------------------------------------------------------
    def facing_fire(self, inputs):
        """For the easier schemes, turn any fire button into "shoot the way I face" (FACING WAY)
        or "shoot the closest enemy" (AUTO AIM; with nothing in reach it shoots the way you face).

        The movement stick sets the facing even when the player cannot walk (turrets, vehicles),
        so it also does the aiming there."""
        out = list(inputs)
        for p in self.players:
            inp = out[p.i] if p.i < len(out) else {}
            if not (inp.get("facing") or inp.get("auto")):
                continue
            mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
            n = math.hypot(mx, my)
            if n > 0.5:
                p.face = (mx / n, my / n)
            if inp.get("fx") or inp.get("fy"):
                aim = (self.auto_aim(p) if inp.get("auto") else None) or p.face
                out[p.i] = dict(inp, fx=aim[0], fy=aim[1])
        return out

    def auto_aim(self, p):
        """Direction to the closest enemy this player's gun can reach, or None."""
        w = WEAPONS[p.weapon]
        reach = min(AUTO_AIM_RANGE, w["spd"] * w["life"])
        near = []
        for e in self.enemies:
            if e.dead or getattr(e, "under", False) or (e.kind in ("tendril", "abyss") and e.t < .6):
                continue                                  # the same things bullets pass straight through
            d = math.hypot(e.x - p.x, e.y - p.y)
            if 0 < d < reach + e.r:
                near.append((d, id(e), e))
        for d, _, e in sorted(near):
            dx, dy = (e.x - p.x) / d, (e.y - p.y) / d
            if not any(self.in_rock(p.x + dx * k, p.y + dy * k, 0, ground=False) for k in range(14, int(d - e.r), 8)):
                return dx, dy                             # first one with a clear shot
        return None

    def update(self, dt, inputs):
        dt = min(dt, 0.05)
        if self.phase == "play":
            inputs = self.facing_fire(inputs)
        if self.banner_t:
            self.banner_t[1] -= dt
            if self.banner_t[1] <= 0:
                self.banner_t = None
        if self.phase == "intro":
            previous = INTRO_DURATION - self.intro_t
            self.intro_t -= dt
            elapsed = INTRO_DURATION - self.intro_t
            if previous == 0 and elapsed > 0:
                self.sfx("descent", .8)
            for p in self.players:
                impact = TOUCHDOWN + p.i * POD_STAGGER
                if previous < impact <= elapsed:
                    self.sfx("boom", .8)
                if previous < impact + HATCH_OPEN <= elapsed:
                    self.sfx("hatch", .6)
                p.pod = max(0.0, self.intro_t / INTRO_DURATION)
            if self.intro_t <= 1e-9:
                self.intro_t = 0.0
                self.phase = "play"
                for p in self.players:
                    p.pod = 0.0
            self.tick_fx(dt)
            return
        if self.phase == "upgrade":
            self.upgrade_time += dt
            self.tick_fx(dt)
            return
        if self.phase in ("complete","gameover"):
            if self.phase == "gameover":
                self.go_t += dt
            self.tick_fx(dt)
            if self.ex_state == "liftoff":
                previous = self.ex_clock
                self.ex_clock += dt
                if previous < HATCH_CLOSE <= self.ex_clock:
                    self.sfx("hatch", .8)
                if previous < IGNITION <= self.ex_clock:
                    self.sfx("launch", 1)
                if self.phase == "complete" and previous < DEPARTURE_END <= self.ex_clock:
                    self.sfx("win", 1)
            return
        self.t += dt
        self.run_time += dt
        if self.dive:
            self.dive.tick(dt,inputs)
            return
        if self.cine:
            self.cine.tick(dt,inputs)
            return
        for s in range(2):
            if self.shake[s] > 0:
                self.shake[s] = max(0.0, self.shake[s] - dt)
        if self.combo_t > 0:
            self.combo_t -= dt
            if self.combo_t <= 0:
                self.combo = 0
        biosphere.tick(self,dt)
        self.salvage.tick(self,dt)
        self.weather.update(self,dt)
        grid = self.build_grid()
        self.call_requested = False
        for p in self.players:
            if p.cpu:
                inp = self.ai_input(p, dt)
            else:
                inp = inputs[p.i] if p.i < len(inputs) else None
            self.upd_player(p, inp or {}, dt)
        self.secrets.field(dt)
        if self.dive:return
        if self.ex_state == "ready":
            self.call_extraction(self.call_requested, dt)
        for o in self.objs:
            if self.secrets.waiting and o is self.secrets.target:continue
            o.update(dt)
            if self.dive:return
        if self.vintage:self.vintage.update(dt)
        campaign.update(self,dt)
        ecology.update_plants(self,dt)
        self.upd_packs()
        self.upd_enemies(dt, grid)
        self.upd_bullets(dt, grid)
        self.upd_nades(dt)
        self.upd_pickups(dt)
        self.salvage.collect(self)
        self.upd_extraction(dt)
        if self.station:
            self.station.update(dt)
        self.tick_fx(dt)
        self.enemies = [e for e in self.enemies if not e.dead]
        # A committed drop can save the squad even if the caller falls.
        human_pending = any(q.respawn > 0 and not q.cpu for q in self.players)
        human_alive = any(q.alive and not q.cpu for q in self.players)
        backup = any(q.cpu and (q.alive or q.respawn > 0) for q in self.players)
        if self.phase == "play" and not (human_alive or human_pending or
                                         (backup and (self.reinf or self.ex_state=="open"))):
            self.phase = "gameover"
            self.go_t = 0.0
            self.sfx("lose", 1)

    def tick_fx(self, dt):
        for q in self.parts:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[2] *= 0.94
            q[3] *= 0.94
            q[4] -= dt
        self.parts = [q for q in self.parts if q[4] > 0][-260:]
        for b in self.booms:
            b[3] += dt
        self.booms = [b for b in self.booms if b[3] < 0.35]
        for q in self.popups:
            q[3] -= dt * 0.8
            q[2] -= 24 * dt
        self.popups = [q for q in self.popups if q[3] > 0]

    def build_grid(self):
        grid = {}
        for e in self.enemies:
            if e.dead:
                continue
            grid.setdefault((int(e.x) // 48, int(e.y) // 48), []).append(e)
        return grid

    # -- players ---
    def upd_player(self, p, inp, dt):
        if not p.alive:
            self.upd_dead(p, dt)
            return
        p.inv = max(0.0, p.inv - dt)
        p.flash = max(0.0, p.flash - dt)
        p.since_hit += dt
        if p.n("regen") and p.since_hit > 2.5 and p.hp < p.mhp:
            p.hp = min(p.mhp, p.hp + p.n("regen") * dt)
        if p.ride is not None:                  # manning a cannon: it takes the controls
            p.ride.ride(p, inp, dt)
            return
        mx, my = inp.get("mx", 0.0), inp.get("my", 0.0)
        h0 = p.hack
        if h0 is not None and h0.freeze:
            h0.feed(p, inp, dt)
            mx = my = 0.0
            inp = {}  # terminal input cannot also fire, throw or interact
        n = math.hypot(mx, my)
        if n > 1:
            mx, my = mx / n, my / n
        fx, fy = inp.get("fx", 0), inp.get("fy", 0)
        if getattr(p.carry, "heavy", False):
            fx = fy = 0                         # both hands full
        spd = 168.0 * (1 + 0.08 * p.n("speed")) * (0.9 if (fx or fy) else 1.0) * (getattr(p.carry, "slow", 0.85) if p.carry else 1.0)
        if ecology.wading(self,p) and not p.n("fins"):
            spd *= .42 if ecology.flood_active(self) else .55
        old_position = p.x,p.y
        if p.snared:spd*=.24
        a = min(1.0, (2.3 if p.slide else 14) * dt)
        wx,wy = self.weather.drift(p)
        if self.theme["name"]=="FERRUM" and not p.hack and not p.pod:
            wx+=frontier.belt(p.y)*42
        p.vx += (mx * spd + wx - p.vx) * a
        p.vy += (my * spd + wy - p.vy) * a
        p.x += p.vx * dt
        p.y += p.vy * dt
        p.x, p.y = self.push_rocks(p.x, p.y, 10)
        if self.sky_gaps and frontier.void(self,p.x,p.y):
            if frontier.void(self,p.x,old_position[1]):p.x=old_position[0]
            if frontier.void(self,p.x,p.y):p.y=old_position[1]
        campaign.block(self,p,old_position)
        p.x = max(14, min(self.W - 14, p.x))
        p.y = max(14, min(self.H - 14, p.y))
        p.moving = n > 0.1
        if p.moving:
            p.step += dt * 9
        # fire / aim
        h = p.hack
        for d in inp.get("fp", ()):
            if h and not h.freeze:
                h.key(d)
        if h:
            fx = fy = 0
        p.firing = bool(fx or fy)
        if fx or fy:
            # Analog samples change every frame. Delay only the start of a burst.
            p.ft = p.ft + dt if p.fdir != (0, 0) else 0.0
            p.fdir = (fx, fy)
            m = math.hypot(fx, fy)
            p.face = (fx / m, fy / m)
        else:
            p.fdir = (0, 0)
            p.ft = 0.0
            if p.moving and n > 0.5:
                p.face = (mx / n, my / n)
        p.cool -= dt
        if p.firing and p.ft >= 0.04 and p.cool <= 0:
            self.shoot(p)
        if p.firing and p.ft >= .04:
            self.salvage.fire(self,p)
        if inp.get("wpnp") and not p.hack:
            self.cycle(p)
        # interact / grenade
        held, pressed = inp.get("act", False), inp.get("actp", False)
        if p.charge is not None:
            if held:
                p.charge = min(GRENADE_CHARGE,p.charge+dt)
            else:
                self.throw(p)
            return
        tgt = self.interact_target(p)
        if p.release_action:
            p.release_action = held
            if held:
                return
        if self.n == 2:
            mate = self.players[1-p.i]
            if tgt == "revive":
                mate.revive = mate.revive + dt if held else 0.0
                if mate.revive >= REVIVE_HOLD - 1e-9:
                    self.call_pod(mate)
                    self.record_stat(p.i,"revives")
                    p.release_action = True
                return
            mate.revive = 0.0
        if pressed and getattr(p.carry, "heavy", False) and tgt != "ex":
            p.carry.drop()                      # set the load down
            p.release_action = True
            return
        if tgt == "ex":
            if held and not p.cpu:
                self.call_requested = True
        elif tgt is not None:
            tgt.interact(p, held, pressed, dt)
        elif pressed and not h:
            sw = self.swap_target(p)
            if sw is not None:
                self.swap(p, sw)
            elif p.grenades > 0:
                if p.cpu:
                    self.throw(p)
                else:
                    p.charge = 0.
                    if not held:
                        self.throw(p)

    def can_revive(self, mate):
        return not mate.alive and not mate.respawn and self.reinf > 0

    def interact_target(self, p):
        if self.n == 2 and p.alive and not p.hack:
            mate = self.players[1-p.i]
            if self.can_revive(mate) and math.hypot(p.x-mate.x, p.y-mate.y) <= REVIVE_RADIUS:
                return "revive"
        if self.ex_state == "ready" and math.hypot(p.x - self.ex[0], p.y - self.ex[1]) < ZONE_R:
            return "ex"
        if p.hack:
            return None
        if self.station:
            console = self.station.console_for(p)
            if console:
                return console
        best, bd = None, 1e9
        if self.vintage and self.vintage.usable() and not p.cpu:
            d=math.hypot(p.x-self.vintage.x,p.y-self.vintage.y)
            if d<self.vintage.use_r:best,bd=self.vintage,d
        for o in self.objs:
            if self.secrets.waiting and o is self.secrets.target:continue
            if o.done or not o.usable():
                continue
            if isinstance(o,RescueObj):
                if p.cpu:continue
                d=min(math.dist((p.x,p.y),pt) for pt in o.points())
            elif isinstance(o,operations.Operation):
                if p.cpu:
                    continue
                d = min(math.dist((p.x,p.y),site) for site in o.targets())
            else:
                d = math.hypot(p.x - o.x,p.y - o.y)
            if d < o.use_r and d < bd:
                best, bd = o, d
        return best

    def call_extraction(self, held, dt):
        if held:
            self.ex_hold += dt / 1.4
            if self.ex_hold >= 1.0 - 1e-9:
                self.ex_hold = 1.0
                self.ex_state = "countdown"
                self.ex_t = min(95, 48 + 5 * self.level)
                self.ex_wave = 1.5
                self.banner("EXTRACTION CALLED! HOLD ON!", 3.0)
                self.sfx("alarm", 1)
        else:
            self.ex_hold = max(0.0, self.ex_hold - dt * 1.5)

    def call_pod(self, p):
        self.reinf -= 1
        p.revive = 0.0
        p.respawn = REDEPLOY_TIME
        self.sfx("descent", .6)

    def upd_dead(self, p, dt):
        if p.respawn <= 0:
            return
        previous = REDEPLOY_TIME - p.respawn
        p.respawn = max(0.0, p.respawn - dt)
        elapsed = REDEPLOY_TIME - p.respawn
        if previous < TOUCHDOWN <= elapsed:
            self.sfx("boom", .55)
        if previous < TOUCHDOWN + HATCH_OPEN <= elapsed:
            self.sfx("hatch", .45)
        if p.respawn <= 1e-9:
            p.reset_pos(p.x, p.y)
            p.inv = 2.2
            p.weapon, p.ammo = "blaster", 0
            p.queue = []
            self.sfx("respawn", 1)

    def shoot(self, p, *, origin=None, shots=None):
        x,y = origin if origin is not None else (p.x,p.y)
        if shots is None:shots=self.bullets
        w = WEAPONS[p.weapon]
        p.cool = w["cd"] / (1 + 0.1 * p.n("rate")) / (1.25 if p.cpu else 1.0)
        ang = math.atan2(p.face[1], p.face[0])
        n = w["n"]
        for i in range(n):
            a = ang
            if n > 1:
                a += (i - (n - 1) / 2) * w["arc"] / (n - 1)
            a += self.rng.uniform(-0.03, 0.03) if p.weapon != "flame" else self.rng.uniform(-0.2, 0.2)
            sp = w["spd"] * (self.rng.uniform(0.85, 1.1) if p.weapon == "flame" else 1.0)
            dx, dy = math.cos(a), math.sin(a)
            b = Bullet(x + dx * 14, y + dy * 14, dx * sp, dy * sp, w["dmg"] * (1 + 0.15 * p.n("damage")) * (1.5 if p.cpu else 1.0), w["life"], False, w["pierce"],
                       70 if p.weapon == "rocket" else 0, w["col"], p.i, p.weapon, 5 if p.weapon == "rocket" else 3)
            shots.append(b)
        self.snd("sh_" + p.weapon, p.x, p.y, 0.7)
        if p.weapon != "blaster" and not self.salvage.ammo:
            p.ammo -= 1
            if p.ammo <= 0:
                self.popup("OUT OF AMMO", p.x, p.y - 24, (255, 120, 120))
                self.promote(p)

    def grenade_target(self,p):
        d = 230 if p.charge is None else 115+185*p.charge/GRENADE_CHARGE
        tx, ty = p.x + p.face[0] * d, p.y + p.face[1] * d
        tx = max(20, min(self.W - 20, tx))
        ty = max(20, min(self.H - 20, ty))
        return tx,ty

    def throw(self,p):
        tx,ty = self.grenade_target(p)
        p.charge = None
        self.record_stat(p.i,"grenades")
        p.grenades -= 1
        self.nades.append([p.x, p.y, tx, ty, 0.0, 0.7, p.i])
        self.sfx("throw", 0.8)

    def push_rocks(self, x, y, r):
        if self.station:
            return self.station.push(x, y, r)
        cx, cy = int(x) >> 7, int(y) >> 7
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                lst = self.rocks.get((gx, gy))
                if not lst:
                    continue
                for rx, ry, rr, _ in lst:
                    dx, dy = x - rx, y - ry
                    m = rr + r
                    d2 = dx * dx + dy * dy
                    if d2 < m * m:
                        d = math.sqrt(d2) or 0.001
                        x += dx / d * (m - d)
                        y += dy / d * (m - d)
        return x, y

    # -- enemies ---
    def upd_packs(self):
        for pk in self.packs:
            if pk.trig:
                continue
            if not pk.members:
                continue
            for p in self.players:
                reach = pk.tr*(1.35 if self.hive and self.hive.active("BRAIN") else 1)
                if p.alive and (p.x - pk.x) ** 2 + (p.y - pk.y) ** 2 < reach ** 2:
                    pk.trig = True
                    self.snd("alert", pk.x, pk.y, 0.7)
                    break
            else:
                for e in pk.members:
                    if e.hurt > 0:
                        pk.trig = True
                        break

    def nearest(self, x, y):
        best, bd = None, 1e12
        for p in self.players:
            if p.alive:
                d = (p.x - x) ** 2 + (p.y - y) ** 2
                if d < bd:
                    best, bd = p, d
        return best, math.sqrt(bd) if best else 0.0

    def upd_enemies(self, dt, grid):
        act = [p for p in self.players if p.alive]
        spawned = []
        defenses = [o for o in self.objs if o.kind in ("rover","drill") and o.active and not o.done]
        for e in self.enemies:
            if e.dead:
                continue
            e.anim += dt
            if e.hurt > 0:
                e.hurt -= dt
            if e.frozen > 0:
                e.frozen = max(0,e.frozen-dt)
                continue
            # active only near players
            if act:
                near = False
                for p in act:
                    if abs(p.x - e.x) < 1000 and abs(p.y - e.y) < 1000:
                        near = True
                        break
                if not near:
                    continue
            else:
                continue
            k = e.kind
            if k in station_foes.KINDS:
                station_foes.update(self,e,dt,grid)
                continue
            if k in ("pod","seed","barrier"):
                continue                                  # rooted: the tower objective runs them
            chew = getattr(e, "chew", None)
            if chew:                                      # an objective raider, unless a trooper gets in its way
                obj, line, u = chew
                if not obj.wants(line):
                    e.chew = None
                elif not any(math.hypot(p.x - e.x, p.y - e.y) < 60 for p in act):
                    tx, ty = obj.bite_spot(line, u)
                    d = math.hypot(tx - e.x, ty - e.y) or 1.0
                    e.face = math.atan2(ty - e.y, tx - e.x)
                    if d > e.r + 4:
                        self.move_enemy(e, (tx - e.x) / d, (ty - e.y) / d, e.spd, dt, grid)
                    else:
                        self.move_enemy(e, 0, 0, 0, dt, grid)
                        obj.bite(line, dt)
                    continue
            if k not in biosphere.SPEC and any(math.hypot(p.x-e.x,p.y-e.y)<185 for p in act):
                biosphere.discover(self,biosphere.identify(e))
            if k in ("organ","heart","egg","root"):
                continue
            if getattr(e,"specimen",False) and e.hp<=e.mhp*.3:
                continue
            if k in HUNTS:
                self.upd_hunt(e,dt,grid)
                continue
            if k in ("tendril","abyss"):
                self.upd_ancient(e,dt)
                continue
            if k == "nest":
                self.upd_nest(e, dt, spawned)
                continue
            if k == "tower":
                self.upd_tower(e, dt)
                continue
            pk = e.pack
            tp, dist = self.nearest(e.x, e.y)
            if tp is None:
                continue
            if pk is not None and not pk.trig:
                # idle shuffle
                e.face += math.sin(e.anim * 0.7 + e.wob) * dt
                continue
            lured = False
            if k in biosphere.COMMON or k in biosphere.SPEC:
                for q in act:
                    if q.decoy and math.hypot(q.decoy[0]-e.x,q.decoy[1]-e.y)<230:
                        tx,ty = q.decoy
                        dist = math.hypot(tx-e.x,ty-e.y)
                        lured = True
                        break
            if not lured and (k=="crawler" or k in biosphere.SPEC):
                for obj in defenses:
                    distance = math.hypot(obj.x-e.x,obj.y-e.y)
                    if distance<min(320,dist+80):
                        lured,tx,ty,dist = True,obj.x,obj.y,distance
                        break
            if not lured:
                tx, ty = tp.x, tp.y
            dx, dy = tx - e.x, ty - e.y
            d = dist or 1.0
            ux, uy = dx / d, dy / d
            if k in biosphere.SPEC:
                if not e.windup and not e.brace:e.face=math.atan2(uy,ux)
                if dist<185 and not lured:biosphere.discover(self,k,e.elite)
                biosphere.update(self,e,tp,d,ux,uy,dt,grid,Bullet,lured)
                continue
            e.face = math.atan2(uy, ux)
            sp = e.spd
            if self.hive and k in ("crawler","brute","spitter","bomber"):
                if self.hive.frenzy:
                    sp *= 1.18
                if self.hive.active("BRAIN"):
                    sp *= 1.06
            move = True
            if k == "crawler":
                if d < e.r + 12:
                    move = False
                    if not lured:
                        self.melee(e, tp, dt, 0.7, 120)
            elif k == "brute":
                if e.state == 0:
                    e.cd2 -= dt
                    if e.cd2 <= 0 and d < 300:
                        e.state, e.t = 1, 0.55
                    if d < e.r + 14:
                        move = False
                        if not lured:
                            self.melee(e, tp, dt, 1.0, 260)
                elif e.state == 1:
                    e.t -= dt
                    move = False
                    if e.t <= 0:
                        e.state, e.t = 2, 0.6
                        e.cx, e.cy = ux, uy
                else:
                    e.t -= dt
                    ux, uy = e.cx, e.cy
                    sp = 330
                    if not lured and d < e.r + 14:
                        self.melee(e, tp, dt, 0.5, 400)
                    if e.t <= 0:
                        e.state, e.cd2 = 0, random.uniform(3.0, 5.0)
            elif k == "spitter":
                if d < 170:
                    ux, uy = -ux, -uy
                elif d < 260:
                    move = False
                e.cd -= dt
                if e.cd <= 0 and d < 480:
                    e.cd = random.uniform(1.6, 2.4)
                    self.bullets.append(Bullet(e.x, e.y, ux * 0 + math.cos(e.face) * 220, math.sin(e.face) * 220, 10 * 1.0, 2.2, True, 0, 0, (150, 255, 90), -1, "acid", 5))
                    self.snd("spit", e.x, e.y, 0.6)
            elif k == "bomber":
                if d < e.r + 16:
                    e.hp = 0
                    self.kill(e)
                    continue
            elif k == "queen":
                self.upd_queen(e, tp, d, ux, uy, dt, spawned)
                move = d > 140
            if move:
                self.move_enemy(e, ux, uy, sp, dt, grid)
            else:
                self.move_enemy(e, 0, 0, 0, dt, grid)
        for s in spawned:
            self.enemies.append(s)

    def melee(self, e, p, dt, cd, kb):
        e.cd -= dt
        if e.cd <= 0:
            e.cd = cd
            d = math.hypot(p.x - e.x, p.y - e.y) or 1.0
            self.hurt_player(p, ENEMY[e.kind]["dmg"], (p.x - e.x) / d * kb, (p.y - e.y) / d * kb, boss_attack=e.boss_attack)
            self.snd("bite", e.x, e.y, 0.5)

    def upd_nest(self, e, dt, spawned):
        e.t += dt
        tp, d = self.nearest(e.x, e.y)
        if tp is None or d > 620:
            return
        e.cd -= dt
        if e.cd <= 0 and len(self.enemies) + len(spawned) < 120:
            e.cd = max(1.8, 4.0 - 0.15 * self.level)
            alive_kids = sum(1 for o in self.enemies if o.owner is e and not o.dead)
            if alive_kids < 5 + self.level // 2:
                a = random.uniform(0, TAU)
                k = "crawler" if random.random() < 0.8 else "spitter"
                c = Enemy(k, e.x + math.cos(a) * 36, e.y + math.sin(a) * 36, self.hpm, self.spm, None)
                c.owner = e
                spawned.append(c)
                self.snd("spawn", e.x, e.y, 0.6)


    # -- CPU buddy ---
    def ai_input(self, p, dt):
        inp = dict(mx=0.0, my=0.0, fx=0, fy=0, act=False, actp=False, fp=[], wpnp=False)
        if not p.alive or self.phase != "play":
            return inp
        if self.station:
            return self.station.ai_input(p, inp)
        st = p.ai
        humans = [q for q in self.players if q is not p and q.alive and not q.cpu]
        lead = min(humans, key=lambda q: (q.x - p.x) ** 2 + (q.y - p.y) ** 2) if humans else None
        if lead is None:
            dead = [q for q in self.players if q is not p and not q.cpu]
            lead = dead[0] if dead else None
        st["t"] += dt
        st["gcd"] = max(0.0, st["gcd"] - dt)
        # nearby enemies (awake)
        foes = []
        for e in self.enemies:
            if getattr(e,"specimen",False) and e.hp<=.3*e.mhp or getattr(e,"shielded",False):
                continue
            if e.dead or abs(e.x - p.x) > 520 or abs(e.y - p.y) > 520:
                continue
            if e.pack is not None and not e.pack.trig:
                continue
            d = math.hypot(e.x - p.x, e.y - p.y)
            if d < 480:
                foes.append((d, e))
        foes.sort(key=lambda a: a[0])
        # --- movement goal
        goal, hold, act_goal, task = None, False, None, False
        ex_d = math.hypot(p.x - self.ex[0], p.y - self.ex[1])
        rescue = lead is not None and self.can_revive(lead)
        if rescue:
            goal, task = (lead.x, lead.y), True
            hold = math.hypot(p.x-lead.x, p.y-lead.y) < REVIVE_RADIUS * .55
        elif self.ex_state == "open":
            goal, hold, task = self.ex, ex_d < ZONE_R - 30, True
        # guard mode: the leader is frozen at a puzzle terminal, so stand between them and the nearest bug and shoot
        if goal is None and self.GUARD and lead is not None and lead.alive and lead.hack is not None and lead.hack.freeze:
            thr = []
            for e in self.enemies:
                if e.dead or abs(e.x - lead.x) > 520 or abs(e.y - lead.y) > 520:
                    continue
                if e.pack is not None and not e.pack.trig:
                    continue
                thr.append((math.hypot(e.x - lead.x, e.y - lead.y), e))
            thr.sort(key=lambda a: a[0])
            if thr and thr[0][0] < 460:
                e = thr[0][1]
                dd = thr[0][0] or 1.0
                ux, uy = (e.x - lead.x) / dd, (e.y - lead.y) / dd
                reach = min(70.0, dd * 0.5 + 25)
                goal = (lead.x + ux * reach, lead.y + uy * reach)
            else:
                goal = (lead.x + 50, lead.y + 36)
            task = True
            hold = math.hypot(p.x - goal[0], p.y - goal[1]) < 16
        if goal is None:
            for o in self.objs:
                if o.done or lead is None:
                    continue
                if o.kind == "fuel" and o.phase == "push":
                    if math.hypot(lead.x - o.x, lead.y - o.y) < 90:      # put a shoulder into it too
                        ux, uy = math.cos(o.heading), math.sin(o.heading)
                        side = 20 if (p.x - o.x) * -uy + (p.y - o.y) * ux > 0 else -20
                        goal = (o.x - ux * 34 - uy * side, o.y - uy * 34 + ux * side)
                        task = True
                        hold = False
                        break
                elif o.kind == "upload" and o.on:
                    if math.hypot(lead.x - o.x, lead.y - o.y) < 600:
                        goal = (o.x, o.y + 40)
                        task = True
                        hold = math.hypot(p.x - o.x, p.y - o.y) < 110
                        break
                elif o.kind=="upload" and o.usable() and math.hypot(lead.x - o.x, lead.y - o.y) < 260:
                    calm = not foes or foes[0][0] > 190
                    if calm:
                        goal = (o.x, o.y)
                        task = True
                        act_goal = o
                        hold = math.hypot(p.x - o.x, p.y - o.y) < o.use_r - 8
                        break
        # low health: grab a health pickup
        if not rescue and self.ex_state!="open" and p.hp < p.mhp * 0.45:
            best = None
            for it in self.pickups:
                if it["kind"] == "health":
                    d = math.hypot(it["x"] - p.x, it["y"] - p.y)
                    if d < 280 and (best is None or d < best[0]):
                        best = (d, it)
            if best:
                goal, hold, act_goal = (best[1]["x"], best[1]["y"]), False, None
        if goal is None and lead is not None:
            # stay close behind the leader, off to one side
            ang = math.atan2(-lead.face[1], -lead.face[0]) + 0.9
            goal = (lead.x + math.cos(ang) * 70, lead.y + math.sin(ang) * 70)
            d = math.hypot(lead.x - p.x, lead.y - p.y)
            hold = d < 110
        mx = my = 0.0
        if goal is not None and not hold:
            gx, gy = goal[0] - p.x, goal[1] - p.y
            for u,v in self.sky_gaps:
                if abs(p.x-u)<185 and abs(p.y-v)<180 and (p.x-u)*(goal[0]-u)<0:
                    if abs(p.y-v)>16:gx,gy=0,v-p.y
                    else:gy=0
                    break
            gd = math.hypot(gx, gy) or 1.0
            mx, my = gx / gd, gy / gd
        # keep away from close enemies (unless holding a pad / terminal)
        if foes and foes[0][0] < 85 and not hold and not task:
            e = foes[0][1]
            dx, dy = p.x - e.x, p.y - e.y
            dd = math.hypot(dx, dy) or 1.0
            mx, my = mx * 0.4 + dx / dd, my * 0.4 + dy / dd
        # --- shooting: pick the enemy best lined up with one of the 8 fire directions
        w = WEAPONS[p.weapon]
        rng = w["spd"] * w["life"] * 0.9
        pick, pick_d = None, 1e9
        guarding = bool(self.GUARD and lead is not None and lead.hack is not None and lead.hack.freeze)
        for d, e in foes:
            if d > min(rng, 380):
                continue
            ang = math.atan2(e.y - p.y, e.x - p.x)
            q = round(ang / (math.pi / 4)) * (math.pi / 4)
            err = abs((ang - q + math.pi) % TAU - math.pi)
            tol = math.atan2(e.r + 6, max(d, 1.0)) + 0.06
            if err <= tol * (1.5 if guarding else 1.0) and d < pick_d:
                pick, pick_d = (q, e), d
        if pick:
            q = pick[0]
            inp["fx"], inp["fy"] = int(round(math.cos(q))), int(round(math.sin(q)))
        elif foes and not hold and not task:
            e = foes[0][1]
            dx, dy = e.x - p.x, e.y - p.y
            dd = math.hypot(dx, dy) or 1.0
            sgn = 1 if int(st["t"] / 1.3) % 2 == 0 else -1
            mx += -dy / dd * 0.9 * sgn
            my += dx / dd * 0.9 * sgn
        # --- interaction
        tgt = self.interact_target(p)
        if tgt == "revive":
            inp["act"] = True
        elif act_goal is not None and tgt is act_goal:
            inp["act"] = True
            inp["actp"] = act_goal.kind == "upload"
        elif tgt == "ex" and False:
            pass
        elif tgt is None and p.grenades > 0 and st["gcd"] <= 0 and foes:
            fx_, fy_ = p.x + p.face[0] * 230, p.y + p.face[1] * 230
            n = sum(1 for d, e in foes if math.hypot(e.x - fx_, e.y - fy_) < 110)
            if n >= (3 if guarding else 5) or any(e.kind in ("queen", "brute") and math.hypot(e.x - fx_, e.y - fy_) < 100 for d, e in foes):
                inp["actp"] = True
                st["gcd"] = 3.5
        # --- unstick from rocks
        if st["unstick"] > 0:
            st["unstick"] -= dt
            mx, my = -my * st["sign"], mx * st["sign"]
        if st["t"] % 0.8 < dt:
            moved = math.hypot(p.x - st["px"], p.y - st["py"])
            if moved < 8 and (mx or my) and not hold and (rescue or not foes):
                st["unstick"] = 0.9
                st["sign"] = random.choice((-1, 1))
            st["px"], st["py"] = p.x, p.y
        if self.weather.meteors:
            mx,my = self.weather.dodge(p,mx,my)
        if self.cut and lead and self.crossing_open() and not p.hack:
            x,y = self.cut
            if abs(p.x-x)<bridge.EDGE or (p.x-x)*(lead.x-x)<0:
                # Line up on the bank before steering down the deck.
                side = 1 if p.x>x else -1
                if abs(p.y-y)>14 and abs(p.x-x)>=bridge.EDGE:
                    mx,my = x+side*165-p.x, y-p.y
                else:
                    mx,my = lead.x-p.x, y-p.y

        n = math.hypot(mx, my)
        if n > 1:
            mx, my = mx / n, my / n
        inp["mx"], inp["my"] = mx, my
        return inp

    def upd_tower(self, e, dt):
        e.t += dt
        tp, d = self.nearest(e.x, e.y)
        if tp is None or d > 470:
            return
        if getattr(e,"frenzy",False):
            self.tower_frenzy(e,tp,dt)
            return
        lead = d / 250.0
        ang = math.atan2(tp.y + tp.vy * lead - e.y, tp.x + tp.vx * lead - e.x)
        e.face = ang
        e.cd -= dt
        if e.cd <= 0:
            e.cd = max(1.2, 2.3 - 0.08 * self.level)
            shots = (0,) if self.level < 4 else (-0.14, 0.14)
            for off in shots:
                a = ang + off
                self.bullets.append(Bullet(e.x, e.y, math.cos(a) * 250, math.sin(a) * 250, 11, 2.3, True, 0, 0, (150, 255, 90), -1, "acid", 5))
            self.snd("spit", e.x, e.y, 0.8)

    def tower_frenzy(self,e,tp,dt):
        """Rings of acid with one gap that walks round the tower: move with it."""
        aim = math.atan2(tp.y-e.y,tp.x-e.x)
        e.face = aim
        e.cd -= dt
        if e.cd>0:
            return
        e.cd = 1.35
        e.gap = aim+1.1 if e.gap is None else e.gap+.55
        for i in range(22):
            a = TAU*i/22
            if abs(math.atan2(math.sin(a-e.gap),math.cos(a-e.gap)))<.8:
                continue
            self.bullets.append(Bullet(e.x,e.y,math.cos(a)*165,math.sin(a)*165,11,3.0,True,0,0,(150,255,90),-1,"acid",5))
        self.snd("spit",e.x,e.y,1.0)

    def upd_hunt(self,e,dt,grid):
        target,dist = self.nearest(e.x,e.y)
        if target is None or dist>600 or (e.state=="idle" and dist>345):
            return
        aim = math.atan2(target.y-e.y,target.x-e.x)
        rage = e.hp < .5*e.mhp
        e.t -= dt
        if e.kind=="ironhorn":
            if e.state in ("idle","stunned"):
                if e.state=="idle":
                    e.face = aim
                if e.t<=0:
                    e.state,e.t,e.face = "warning",.92/e.cadence,aim
                    # Lock the charge to a chord of the rock-free arena.
                    dx,dy = e.x-e.home[0],e.y-e.home[1]
                    proj = dx*math.cos(aim)+dy*math.sin(aim)
                    e.run = max(0,math.sqrt(max(0,proj*proj+242**2-dx*dx-dy*dy))-proj)
                    if e.run<115:
                        # Re-enter the arena before winding up another pass.
                        e.face = math.atan2(-dy,-dx)
                        e.run = math.hypot(dx,dy)
                        e.state = "return"
                    self.snd("alert",e.x,e.y)
            elif e.state=="return":
                step = min(e.run,185*dt)
                e.x += step*math.cos(e.face)
                e.y += step*math.sin(e.face)
                e.run -= step
                if e.run<=0:
                    e.state,e.t = "idle",.25
            elif e.state=="warning":
                if e.t<=0:
                    e.state = "charge"
                    e.struck = set()
            elif e.state=="charge":
                step = min(e.run,e.spd*dt*e.cadence*(1.2 if rage else 1))
                e.run -= step
                e.x += step*math.cos(e.face)
                e.y += step*math.sin(e.face)
                for p in self.alive_players():
                    if p.i not in e.struck and math.hypot(p.x-e.x,p.y-e.y)<e.r+12:
                        self.hurt_player(p,28,310*math.cos(e.face),310*math.sin(e.face),boss_attack=True)
                        e.struck.add(p.i)
                if e.run<=0:
                    e.state,e.t = "stunned",1.85 if rage else 2.3
                    self.explode(e.x,e.y,52,0,False,safe=True)
                    self.popup("EXPOSED!",e.x,e.y-50)
        elif e.kind=="prism":
            if e.state=="idle" and e.t<=0:
                e.beams = 4 if rage else 3
                e.face = aim+math.pi/e.beams
                e.state,e.t = "warning",1.1
                self.snd("alert",e.x,e.y)
            elif e.state=="warning" and e.t<=0:
                e.state,e.t = "sweep",3.2
                self.snd("sh_laser",e.x,e.y)
            elif e.state=="sweep":
                e.face += dt*e.direction*e.cadence*(.94 if rage else .72)
                for p in self.alive_players():
                    dx,dy = p.x-e.x,p.y-e.y
                    angle = math.remainder(math.atan2(dy,dx)-e.face,TAU/e.beams)
                    radius = math.hypot(dx,dy)
                    if radius<284 and (radius<36 or abs(math.sin(angle))*radius<10):
                        self.hurt_player(p,17,boss_attack=True)
                if e.t<=0:
                    e.direction *= -1
                    e.state,e.t = "idle",2.25/e.cadence
        else:
            if e.t>0:
                return
            e.state = "chase"
            e.face = aim
            if dist<e.r+12:
                self.melee(e,target,dt,.8,140)
            speed = (60+e.generation*32)*e.cadence if dist>=e.r+10 else 0
            self.move_enemy(e,math.cos(aim),math.sin(aim),speed,dt,grid)

    def upd_ancient(self,e,dt):
        p,d = self.nearest(e.x,e.y)
        if not p or d>650:
            e.warning = None
            return
        e.t += dt
        if e.t<.6:
            return
        e.cd -= dt*e.cadence
        e.face = math.atan2(p.y-e.y,p.x-e.x)
        if e.kind=="tendril":
            if e.warning:
                x,y,left = e.warning
                if left>dt:
                    e.warning = (x,y,left-dt)
                else:
                    e.warning = None
                    self.explode(x,y,45,0,False,False)
                    for q in self.alive_players():
                        if math.hypot(q.x-x,q.y-y)<45:
                            self.hurt_player(q,ENEMY[e.kind]["dmg"],boss_attack=True)
                    e.cd = 2.8
            elif e.cd<=0 and d<320:
                e.warning = (p.x,p.y,.95)
                self.snd("spit",e.x,e.y,.6)
        elif e.cd<=0:
            angry = e.hp < e.mhp/2
            e.cd = 1.35 if angry else 2.1
            count = 14 if angry else 10
            for i in range(count):
                a = e.face + i*TAU/count
                self.bullets.append(Bullet(e.x,e.y,185*math.cos(a),185*math.sin(a),13,3.4,
                                           True,0,0,(245,112,255),-1,"boss_acid",5))
            self.snd("spit",e.x,e.y)
        if d<e.r+9:
            self.hurt_player(p,ENEMY[e.kind]["dmg"],boss_attack=True)

    def upd_queen(self, e, tp, d, ux, uy, dt, spawned):
        e.cd -= dt*e.cadence
        e.cd2 -= dt*e.cadence
        rage = e.hp < e.mhp * 0.5
        if rage and not e.rage:
            e.rage = True
            self.banner("THE MOTHER IS ENRAGED!", 2.0)
        if e.cd <= 0:
            e.cd = 2.4 if not rage else 1.5
            base = math.atan2(uy, ux)
            n = 7 if not rage else 11
            for i in range(n):
                a = base + (i - (n - 1) / 2) * 0.22
                self.bullets.append(Bullet(e.x, e.y, math.cos(a) * 230, math.sin(a) * 230, 12, 2.4, True, 0, 0, (150, 255, 90), -1, "boss_acid", 5))
            self.snd("spit", e.x, e.y, 1.0)
        if e.cd2 <= 0:
            e.cd2 = 4.5 if not rage else 3.0
            for _ in range(3 + (2 if rage else 0)):
                a = random.uniform(0, TAU)
                c = Enemy("crawler", e.x + math.cos(a) * 50, e.y + math.sin(a) * 50, (1+.25*(e.rank-1))*(.85,1,1.2)[self.diff], 1+.05*(e.rank-1), None)
                c.boss_attack = True
                spawned.append(c)
            self.snd("spawn", e.x, e.y, 1.0)
        if d < e.r + 20:
            self.melee(e, tp, dt, 0.8, 380)

    def move_enemy(self, e, ux, uy, sp, dt, grid):
        # wobble for organic swarming
        if sp > 0:
            wob = math.sin(e.anim * 3 + e.wob) * 0.35
            if e.kind not in ("brute", "queen"):
                ux, uy = ux - uy * wob, uy + ux * wob
        tvx, tvy = ux * sp, uy * sp
        a = min(1.0, 8 * dt)
        e.vx += (tvx - e.vx) * a
        e.vy += (tvy - e.vy) * a
        # separation
        sx = sy = 0.0
        cx, cy = int(e.x) // 48, int(e.y) // 48
        cnt = 0
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for o in grid.get((gx, gy), ()):
                    if o is e or o.dead:
                        continue
                    dx, dy = e.x - o.x, e.y - o.y
                    m = e.r + o.r
                    d2 = dx * dx + dy * dy
                    if d2 < m * m and d2 > 0.01:
                        d = math.sqrt(d2)
                        f = (m - d) / m
                        sx += dx / d * f
                        sy += dy / d * f
                        cnt += 1
                        if cnt > 8:
                            break
        e.x += (e.vx + sx * 140 + e.kx) * dt
        e.y += (e.vy + sy * 140 + e.ky) * dt
        e.kx *= max(0.0, 1 - 9 * dt)
        e.ky *= max(0.0, 1 - 9 * dt)
        e.x, e.y = self.push_rocks(e.x, e.y, e.r * 0.8)
        e.x = max(10, min(self.W - 10, e.x))
        e.y = max(10, min(self.H - 10, e.y))

    # -- bullets ---
    def upd_bullets(self, dt, grid):
        keep = []
        for b in self.bullets:
            steps = 2 if (abs(b.vx) + abs(b.vy)) * dt > 12 else 1
            sdt = dt / steps
            dead = False
            for _ in range(steps):
                b.x += b.vx * sdt
                b.y += b.vy * sdt
                b.life -= sdt
                if b.life <= 0 or not (0 < b.x < self.W and 0 < b.y < self.H):
                    dead = True
                    break
                if self.in_rock(b.x, b.y, 0 if b.w != "flame" else -4,ground=False):
                    dead = True
                    break
                if b.enemy:
                    for p in self.players:
                        if p.alive and (p.x - b.x) ** 2 + (p.y - b.y) ** 2 < (b.r + 10) ** 2:
                            self.hurt_player(p, b.dmg, b.vx * 0.2, b.vy * 0.2, boss_attack=b.w=="boss_acid")
                            dead = True
                            break
                    if dead:
                        break
                else:
                    cx, cy = int(b.x) // 48, int(b.y) // 48
                    hit = None
                    for gx in (cx - 1, cx, cx + 1):
                        for gy in (cy - 1, cy, cy + 1):
                            for e in grid.get((gx, gy), ()):
                                if e.dead or (e.kind in ("tendril","abyss") and e.t<.6) or getattr(e,"under",False):
                                    continue
                                if (e.x - b.x) ** 2 + (e.y - b.y) ** 2 < (e.r + b.r) ** 2:
                                    if b.hit is not None and id(e) in b.hit:
                                        continue
                                    hit = e
                                    break
                            if hit:
                                break
                        if hit:
                            break
                    if hit:
                        if b.splash:
                            dead = True
                            self.explode(b.x, b.y, b.splash, b.dmg * 1.6, True, False, b.pi)
                            break
                        self.dmg_enemy(hit, b.dmg, b.pi, kb=(b.vx, b.vy, 70))
                        self.snd("hit", hit.x, hit.y, 0.35)
                        if len(self.parts) < 200:
                            self.parts.append([b.x, b.y, -b.vx * 0.1 + random.uniform(-40, 40), -b.vy * 0.1 + random.uniform(-40, 40), 0.25, 0.25, (190, 255, 120), 2])
                        if b.pierce > 0:
                            if b.hit is None:
                                b.hit = set()
                            b.hit.add(id(hit))
                            if b.w != "laser":
                                b.pierce -= 1
                        else:
                            dead = True
                            break
            if dead:
                if b.splash and not b.enemy:
                    self.explode(b.x, b.y, b.splash, b.dmg * 1.6, True, False, b.pi)
                continue
            keep.append(b)
        self.bullets = keep

    def upd_nades(self, dt):
        keep = []
        for g in self.nades:
            g[4] += dt
            if g[4] >= g[5]:
                pl = self.players[g[6]]
                self.explode(g[2], g[3], 100 * (1 + 0.15 * pl.n("nades")), 95 * (1 + 0.15 * pl.n("damage")), True, False, g[6])
            else:
                keep.append(g)
        self.nades = keep

    def supply_event(self,p,it,label):
        kind=it["kind"]
        self.supply_fx.append((self.t,it["x"],it["y"],kind,it.get("w"),
                               it.get("crate",False),p.i,label))
        self.sfx("take_"+kind,.9)

    def upd_pickups(self, dt):
        self.supply_fx=[event for event in self.supply_fx if self.t-event[0]<.94]
        keep = []
        for it in self.pickups:
            it["age"] += dt
            took = False
            for p in self.players:
                if not p.alive:
                    continue
                d = math.hypot(p.x - it["x"], p.y - it["y"])
                if d < 26:
                    if self.take(p, it):
                        took = True
                        break
                elif d < 80 and not it.get("crate") and self.can_take(p,it):
                    it["x"] += (p.x - it["x"]) * 4 * dt
                    it["y"] += (p.y - it["y"]) * 4 * dt
            if not took:
                keep.append(it)
        self.pickups = keep

    def ammo_cap(self, p, w):
        return int(WEAPONS[w]["ammo"] * (1 + 0.3 * p.n("ammo")))

    def can_take(self, p, it):
        if it["kind"] == "health":
            return p.hp < p.mhp
        if it["kind"] == "grenade":
            return p.grenades < p.gcap()
        if it["kind"] != "weapon":
            return True
        w = it["w"]
        if p.weapon in ("blaster", w) or any(e[0] == w for e in p.queue):
            return True
        return p.used() < p.slots()

    def swap_target(self, p):
        if p.weapon == "blaster":
            return None
        for it in self.pickups:
            if it["kind"] == "weapon" and math.hypot(p.x - it["x"], p.y - it["y"]) < 34 and not self.can_take(p, it):
                return it
        return None

    def promote(self, p):
        if p.queue:
            p.weapon, p.ammo, p.ammo_max = p.queue.pop(0)
            self.popup(WEAPONS[p.weapon]["name"] + "!", p.x, p.y - 22, WEAPONS[p.weapon]["col"])
        else:
            p.weapon, p.ammo = "blaster", 0

    def cycle(self, p):
        if not p.queue:
            return
        p.queue.append([p.weapon, p.ammo, p.ammo_max])
        p.weapon, p.ammo, p.ammo_max = p.queue.pop(0)
        p.cool = max(p.cool, 0.15)
        self.sfx("menu", 0.8)
        self.popup(WEAPONS[p.weapon]["name"], p.x, p.y - 22, WEAPONS[p.weapon]["col"])

    def swap(self, p, it):
        old_w, old_ammo = p.weapon, p.ammo
        self.pickups.remove(it)
        w = it["w"]
        cap = self.ammo_cap(p, w)
        p.weapon = w
        p.ammo = it.get("ammo") or cap
        p.ammo_max = max(cap, p.ammo)
        self.pickups.append(dict(x=p.x, y=p.y, kind="weapon", w=old_w, ammo=old_ammo, age=0.0, crate=False))
        self.supply_event(p,it,WEAPONS[w]["name"]+" SWAP")

    def take(self, p, it):
        if not self.can_take(p,it):
            return False
        k = it["kind"]
        if k == "health":
            before=p.hp
            p.hp = min(p.mhp, p.hp + 40)
            label=f"+{math.ceil(p.hp-before)} HP"
        elif k == "grenade":
            before=p.grenades
            p.grenades = min(p.gcap(), p.grenades + 2)
            label=f"+{p.grenades-before} GRENADE"+("S" if p.grenades-before>1 else "")
        else:
            w = it["w"]
            cap = self.ammo_cap(p, w)
            am = it.get("ammo") or cap
            q = next((e for e in p.queue if e[0] == w), None)
            if p.weapon == w:
                p.ammo = max(p.ammo, am)
                p.ammo_max = max(cap, p.ammo)
                label=WEAPONS[w]["name"]+" REFILL"
            elif q:
                q[1] = max(q[1], am)
                q[2] = max(cap, q[1])
                label=WEAPONS[w]["name"]+" REFILL"
            elif p.weapon == "blaster":
                p.weapon, p.ammo, p.ammo_max = w, am, max(cap, am)
                label=WEAPONS[w]["name"]+"!"
            else:
                p.queue.append([w, am, max(cap, am)])
                label=WEAPONS[w]["name"]+" QUEUED"
        self.supply_event(p,it,label)
        return True

    # -- roguelike upgrades between planets ---
    def begin_upgrades(self):
        # Give each player one relevant countermeasure alongside two regular offers.
        event = self.forecast.get("weather")
        gear = FORECAST[event][1] if event else None
        if self.forecast["name"]=="RAINMIRE":
            gear = "fins"
        if self.forecast["name"] in ("ABYSS","THE HOLLOW"):gear="visor"
        ordinary = [k for k in UPGRADES if k not in ("anchors","visor","plating","fins")
                    and not (k=="scanner" and any(q.n("scanner") for q in self.players))
                    and not (k=="reinf" and self.reinf>=9)]
        self.up_choices = []
        for p in self.players:
            offer = gear
            if gear=="fins" and p.n("fins"):
                offer = "speed"
            if gear=="visor" and (p.n("visor") or p.cpu):
                offer = "anchors" if event in ("snow","sand") else None
            choices = self.rng.sample([k for k in ordinary if k!=offer],2 if offer else 3)
            if self.forecast["name"]=="TEMPEST" and not p.n("fins"):choices[0]="fins"
            # Don't offer both players the same one-time team unlock.
            if "scanner" in choices:
                ordinary.remove("scanner")
            if self.reinf == 8 and "reinf" in choices:
                ordinary.remove("reinf")
            if offer:
                choices.insert(self.rng.randrange(3),offer)
            self.up_choices.append(choices)
        self.up_done = [False] * len(self.players)
        self.up_selected = [None] * len(self.players)
        self.upgrade_time = 0.
        self.phase = "upgrade"
        prio = ["damage", "health", "fins", "plating", "anchors", "rate", "armor", "speed", "ammo", "cache", "nades", "regen", "luck", "scanner", "reinf"]
        for i, p in enumerate(self.players):
            if p.cpu:
                ch = self.up_choices[i]
                self.choose(i, min(range(3), key=lambda k: prio.index(ch[k])))

    def choose(self, i, idx):
        if self.phase != "upgrade" or i >= len(self.players) or self.up_done[i]:
            return
        k = self.up_choices[i][idx]
        self.up_selected[i] = idx
        p = self.players[i]
        p.up[k] = p.up.get(k, 0) + 1
        if k == "health":
            p.mhp += 20
            p.hp = p.mhp
        elif k == "nades":
            p.grenades = min(p.gcap(), p.grenades + 2)
        elif k == "reinf":
            self.reinf = min(9, self.reinf + 1)
        self.up_done[i] = True
        self.sfx("success", 0.7)
        if all(self.up_done):
            self.advance()

    # -- extraction ---
    @property
    def boarding_seconds(self):
        return max(0, math.ceil(BOARD_SECONDS-self.ex_clock-1e-9))

    def on_boarding_pad(self,p):
        return p.alive and math.hypot(p.x-self.ex[0],p.y-self.ex[1]) <= BOARD_RADIUS

    def upd_extraction(self, dt):
        s = self.ex_state
        L = self.level
        if s == "countdown":
            self.ex_t -= dt
            self.ex_wave -= dt
            if self.ex_wave <= 0:
                self.ex_wave = max(3.2, 7.0 - 0.3 * L)
                elapsed = 1 - self.ex_t / (57 if self.hive and self.hive.done else min(95, 48 + 5 * L))
                n = int(3 + 0.6 * L + elapsed * 4)
                self.spawn_wave(self.ex[0], self.ex[1], n, 420, 560, True)
                if L >= 2 and self.rng.random() < 0.35:
                    self.spawn_wave(self.ex[0], self.ex[1], 1, 420, 520)
            if self.ex_t <= 1e-9:
                self.ex_state = "landing"
                self.ex_clock = 0.0
                self.banner("SHIP INBOUND!", 2.5)
                self.sfx("ship", 1)
        elif s == "landing":
            self.ex_clock += dt
            self.ex_wave -= dt
            if self.ex_wave <= 0:
                self.ex_wave = 3.5
                self.spawn_wave(self.ex[0], self.ex[1], 2 + L // 2, 420, 560)
            if self.ex_clock >= 3.0-1e-9:
                self.ex_state = "open"
                self.ex_clock = 0.0
                self.banner("GET INSIDE THE GREEN RING!", 2.5)
        elif s == "open":
            previous = self.boarding_seconds
            self.ex_clock += dt
            left = self.boarding_seconds
            if left != previous and left in (10,5,4,3,2,1):
                self.sfx("alarm" if left==10 else "beep",.85)
            self.ex_wave -= dt
            if self.ex_wave <= 0:
                self.ex_wave = 5.0
                self.spawn_wave(self.ex[0], self.ex[1], 2 + L // 3, 420, 560)
            live = self.alive_players()
            inside = tuple(p.i for p in live if self.on_boarding_pad(p))
            if live and len(inside)==len(live) and not any(p.respawn or p.revive for p in self.players):
                self.ex_board += dt
            else:
                self.ex_board = 0.0
            if not left or self.ex_board >= .9:
                self.ex_state = "liftoff"
                self.ex_clock = 0.0
                if inside:
                    self.finish_mission(inside)
                else:
                    self.phase = "gameover"
                    self.go_t = 0.0
                    self.ex_clock = HATCH_CLOSE
                    self.sfx("hatch",.8)
                    self.sfx("lose",1)

    def finish_mission(self,boarded=None):
        self.boarded = tuple(p.i for p in self.alive_players()) if boarded is None else boarded
        L = self.level
        t = self.t
        par = 150 + 55 * len(self.objs)
        lines = []
        lines.append(("EXTRACTION", 2000 * L))
        lines.append(("OBJECTIVES x%d" % len(self.objs), 1000 * L * len(self.objs)))
        tb = int(max(0, par - t) * 5 * L)
        lines.append(("TIME BONUS", tb))
        missed = [p.name for p in self.players if p.i not in self.boarded]
        if missed:
            for name in missed:
                lines.append((name+" LEFT BEHIND", -1000 * L))
        elif self.mission_deaths == 0:
            lines.append(("NO ONE LEFT BEHIND", 1500 * L))
        total = sum(v for _, v in lines)
        self.score += total
        crew = self.crew_stats(self.mission_stats)
        self.summary = dict(lines=lines, total=total, time=t, kills=self.mission_kills,
                            planet=self.pname, level=L, crew=crew, theme=self.theme["name"],
                            score=self.score)
        self.phase = "complete"
        self.planets += 1
        self.banner("MISSION COMPLETE!", 3.0)

    def advance(self):
        self.next_planet()

    # -- misc queries for the HUD/map ---
    def objective_points(self):
        out = []
        if self.station:
            return out          # no arrows through walls: explore
        for o in self.objs:
            points = [self.secrets.site] if self.secrets.waiting and o is self.secrets.target else o.points()
            for pt in points:
                out.append((o.kind, pt[0], pt[1]))
        return out

    def hint(self):
        if self.station:
            return self.station.hint()
        if self.secrets.waiting:return "REGROUP AT THE OBJECTIVE"
        if self.hive and not self.hive.done and self.hive.phase!="sealed":
            return self.hive.hint()
        if self.ex_state == "ready":
            return "GO TO EXTRACTION AND HOLD ACTION"
        if self.ex_state == "countdown":
            return "SURVIVE! SHIP IN %d" % max(0, int(self.ex_t + 0.99))
        if self.ex_state == "landing":
            return "SHIP LANDING!"
        if self.ex_state == "open":
            return f"BOARD NOW! LIFTOFF IN {self.boarding_seconds}s"
        left = [o for o in self.objs if not o.done]
        for o in left:
            if o.kind=="bridge" and o.phase=="inbound":
                return "RETURN TO THE DROP ZONE" if o.paused else f"DEFEND THE BEACON  /  BEAM {len(o.fixed)+1}/3  /  {math.ceil(o.timer)}s"
            if o.kind=="rescue" and o.phase!="call":
                if o.paused:return "RETURN TO THE DEFENSE ZONE"
                return {"drop":"DEFEND THE DROP ZONE","collect":"COLLECT THE DECRYPTOR",
                        "ready":"USE DECRYPTOR ON A LOCKED CELL","decrypt":"DEFEND THE ACTIVE LOCK",
                        "evac":"DEFEND THE RESCUE SHUTTLE","board":"OFFICERS BOARDING"}[o.phase]
            if isinstance(o,expeditions.Expedition) and any(math.dist((p.x,p.y),pt)<400 for p in self.alive_players() for pt in o.points()):
                return o.caption()
            if o.kind=="ancient" and not o.usable():
                return "SHOOT THE EXPOSED HEAD" if o.phase=="head" else "DODGE THE RINGS AND DESTROY THE ARMS"
        return OBJ_HINT[left[0].kind] if left else ""
