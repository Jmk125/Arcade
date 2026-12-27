"""Cinder Station: an indoor planet. Explore, open the locks, deal with the reactor, get back to the pad.

Test-only for now (F9 on the title screen). Nothing here spawns bugs yet."""
import math
import random

import debrief
import meltdown
import operations
import station_foes
import station_map as M
from station_map import TILE
from weather import Weather

NAME = "CINDER STATION"
THEME = dict(name=NAME, ground=(52, 46, 58), g2=(60, 53, 66), rock=(112, 100, 116),
             edge=(28, 10, 12), glow=(255, 150, 60))
debrief.BIOMES[NAME] = ((40, 12, 14), (112, 100, 116), (255, 104, 30), (255, 214, 190), (255, 150, 60))

CONSOLES = {"map": "DOWNLOAD THE STATION MAP", "power": "RESTORE POWER",
            "bridge": "EXTEND THE BRIDGE", "shortcut": "OPEN THE SHORTCUT"}
HOLD = 1.2
PAD_R = 130


class Console:
    use_r = 56

    def __init__(self, station, kind, x, y):
        self.s, self.kind, self.x, self.y = station, kind, x, y
        self.done = False
        self.progress = 0.0
        self.held = False

    def prompt(self):
        return "HOLD ACTION: " + CONSOLES[self.kind]

    def interact(self, p, held, pressed, dt):
        if self.done or p.cpu or not held:
            return
        self.held = True
        self.progress += dt / HOLD
        if self.progress >= 1.0 - 1e-9:
            self.done = True
            self.s.used(self)


class CoreReactor(meltdown.Reactor):
    """The meltdown job, with the station's stakes: a second overheat means run."""

    def update(self, dt):
        self.raid = 99.0            # no bugs on the station yet
        super().update(dt)

    def status(self):
        if self.phase == "run" and not self.done:
            return "%d%% %dC" % (100 * self.charge, self.temp)
        return super().status()

    def meltdown(self):
        super().meltdown()
        if self.melted == 1:
            self.g.banner("MELTDOWN! ONE MORE AND THE CORE GOES", 3)
        else:
            self.g.station.critical(self)

    def finish(self):
        super().finish()
        self.g.station.stable()


class Station:
    def __init__(self, g, seed):
        self.g = g
        self.rng = random.Random(seed ^ 0x51A7)
        self.map = M.Layout(seed)
        self.doors = self.map.doors
        self.rooms = self.map.rooms
        self.sealed = set()             # doorways closed while a fight is on
        self.shut = self.map.shut()
        self.card = self.power = False
        self.phase = "explore"          # explore / stable / critical
        self.left = 0.0                 # seconds before the station goes
        self.aboard = 0.0
        self.flares = []                # [x, y, seconds to burst]
        self.flare_in = 2.5             # a moment to get moving before the floor goes
        self.turn = 0
        self.seen = set()
        self.mapped = False
        self.room_now = {}
        self.fields = {}

        by = {room.kind: room for room in self.rooms.values()}
        self.by = by
        self.pad = by["pad"]
        ctrl, gen, works = by["control"], by["generator"], by["bridgeworks"]
        self.consoles = [Console(self, "map", ctrl.x, ctrl.y - 118),
                         Console(self, "power", gen.x, gen.y - 74),
                         Console(self, "bridge", works.x, works.y - 74)]
        cut = next(d for d in self.doors if d.kind == "shortcut")
        i, j = self.map.cut
        deep = self.map.path[j]
        near = self.map.path[i]
        step = (deep[0] - near[0], deep[1] - near[1])
        # The lever stands on the far side, just inside the deeper room's wall.
        room = self.rooms[deep]
        if step[0]:
            x = room.tx * TILE + 40 if step[0] > 0 else (room.tx + room.w) * TILE - 40
            y = cut.y + 100
        else:
            x = cut.x + 100
            y = room.ty * TILE + 40 if step[1] > 0 else (room.ty + room.h) * TILE - 40
        self.consoles.append(Console(self, "shortcut", x, y))
        self.lever_room = room
        card = by["cardroom"]
        self.card_at = (card.x, card.y)
        self.fights = station_foes.Fights(self)

    def seal(self, tiles):
        self.sealed = tiles
        self.shut = self.map.shut() | tiles
        self.fields = {}

    # ---- walls ---------------------------------------------------------------------------------------------
    def block(self, tx, ty, ground=True):
        kind = self.map.tile(tx, ty)
        return kind == M.WALL or (ground and kind == M.LAVA) or (tx, ty) in self.shut

    def solid(self, x, y, r=0, ground=True):
        for ty in range(int((y - r) // TILE), int((y + r) // TILE) + 1):
            for tx in range(int((x - r) // TILE), int((x + r) // TILE) + 1):
                if self.block(tx, ty, ground):
                    u = min(max(x, tx * TILE), (tx + 1) * TILE)
                    v = min(max(y, ty * TILE), (ty + 1) * TILE)
                    if (x - u) ** 2 + (y - v) ** 2 <= r * r:
                        return True
        return False

    def push(self, x, y, r):
        for _ in range(2):
            for ty in range(int((y - r) // TILE), int((y + r) // TILE) + 1):
                for tx in range(int((x - r) // TILE), int((x + r) // TILE) + 1):
                    if not self.block(tx, ty):
                        continue
                    u = min(max(x, tx * TILE), (tx + 1) * TILE)
                    v = min(max(y, ty * TILE), (ty + 1) * TILE)
                    dx, dy = x - u, y - v
                    d = math.hypot(dx, dy)
                    if 0 < d < r:
                        x += dx / d * (r - d)
                        y += dy / d * (r - d)
                    elif d == 0:            # centre inside the tile: leave by the nearest open side
                        outs = [(x - tx * TILE, -1, 0), ((tx + 1) * TILE - x, 1, 0),
                                (y - ty * TILE, 0, -1), ((ty + 1) * TILE - y, 0, 1)]
                        for gap, ox, oy in sorted(outs):
                            if not self.block(tx + ox, ty + oy):
                                x += ox * (gap + r)
                                y += oy * (gap + r)
                                break
        return x, y

    # ---- what happens ----------------------------------------------------------------------------------------
    def used(self, console):
        g = self.g
        g.sfx("success", 1)
        if console.kind == "map":
            self.mapped = True
            g.banner("STATION MAP DOWNLOADED", 2.5)
        elif console.kind == "power":
            self.power = True
            self.fields = {}
            g.banner("POWER RESTORED - BLUE DOORS LIVE", 3)
        elif console.kind == "bridge":
            for d in self.doors:
                if d.kind == "bridge":
                    self.open(d)
            g.banner("BRIDGE EXTENDED", 2.5)
        else:
            for d in self.doors:
                if d.kind == "shortcut":
                    self.open(d)
            g.banner("SHORTCUT OPEN", 2.5)

    def open(self, door):
        if door.open:
            return
        door.open = True
        if door.kind == "bridge":
            for x, y in door.tiles:
                self.map.grid[y * M.TW + x] = M.BRIDGE
        self.shut = self.map.shut() | self.sealed
        self.fields = {}
        self.g.snd("hatch", door.x, door.y, 1.0)

    def stable(self):
        g = self.g
        self.phase = "stable"
        g.ex_state = "escape"
        g.banner("CORE STABLE - RETURN TO THE PAD", 4)

    def critical(self, reactor):
        g = self.g
        self.phase = "critical"
        reactor.done, reactor.active = True, False
        for p in g.players:
            if p.carry is not None:
                p.carry.drop()
        self.left = self.escape_time()
        g.ex_state = "escape"
        g.banner("CORE CRITICAL! GET TO THE PAD!", 4)
        g.sfx("alarm", 1)

    def escape_time(self):
        far = self.route(self.pad.x, self.pad.y).get(self.cell_at(self.by["core"].x, self.by["core"].y), 200)
        return round(25 + far * TILE / 168.0 * 1.7)

    @staticmethod
    def cell_at(x, y):
        return int(x // TILE), int(y // TILE)

    def route(self, x, y):
        key = self.cell_at(x, y)
        if key not in self.fields:
            if len(self.fields) > 6:
                self.fields = {}
            # A door the crew can already open is a way through.
            have = {"card": self.card, "power": self.power}
            walls = {t for d in self.doors if not d.open and d.kind != "bridge" and not have.get(d.kind)
                     for t in d.tiles}
            self.fields[key] = self.map.field(key, walls | self.sealed)
        return self.fields[key]

    def toward(self, x, y, goal_x, goal_y, ahead=4):
        """A point a few tiles along the walk from (x, y) to the goal, or None if there is no way."""
        dist = self.route(goal_x, goal_y)
        cur = self.cell_at(x, y)
        if cur not in dist:
            return None
        for _ in range(ahead):
            if dist[cur] == 0:
                return goal_x, goal_y
            cur = min(((cur[0] + dx, cur[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))),
                      key=lambda c: dist.get(c, 1e9))
        return (cur[0] + .5) * TILE, (cur[1] + .5) * TILE

    def room_at(self, x, y):
        for room in self.rooms.values():
            if room.tx <= x / TILE < room.tx + room.w and room.ty <= y / TILE < room.ty + room.h:
                return room
        return None

    def update(self, dt):
        g = self.g
        live = g.alive_players()
        for p in live:
            room = self.room_at(p.x, p.y)
            if room:
                self.seen.add(room.cell)
                if self.room_now.get(p.i) is not room:
                    self.room_now[p.i] = room
                    if room.name:
                        g.popup(room.name, p.x, p.y - 34, (255, 214, 120))
        if not self.card and any(math.dist((p.x, p.y), self.card_at) < 30 for p in live if not p.cpu):
            self.card = True
            self.fields = {}
            g.banner("RED KEYCARD FOUND", 2.5)
            g.sfx("pickup", 1)
        for d in self.doors:
            if d.open:
                d.glide = min(1.0, d.glide + dt * 2.5)
                continue
            have = {"card": self.card, "power": self.power}.get(d.kind)
            if have is None:
                continue
            if any(math.hypot(p.x - d.x, p.y - d.y) < 96 for p in live):
                if have:
                    self.open(d)
        for d in self.doors:
            if d.kind == "crack" and not d.open:
                if any(math.hypot(x - d.x, y - d.y) < r + 20 for x, y, r, _ in g.booms):
                    self.open(d)
                    g.banner("SECRET FOUND!", 2.5)
        for c in self.consoles:
            if not c.held and not c.done:
                c.progress = max(0.0, c.progress - dt)
            c.held = False
        if g.phase == "play":
            self.fights.update(dt, live)
        if self.phase != "explore" and g.phase == "play":
            self.escape(dt, live)

    def escape(self, dt, live):
        g = self.g
        inside = tuple(p.i for p in live if math.hypot(p.x - self.pad.x, p.y - self.pad.y) < PAD_R)
        ready = live and len(inside) == len(live) and not any(p.respawn or p.revive for p in g.players)
        self.aboard = self.aboard + dt if ready else 0.0
        if self.phase == "critical":
            before = int(self.left)
            self.left = max(0.0, self.left - dt)
            if int(self.left) != before and int(self.left) in (30, 10, 5, 4, 3, 2, 1):
                g.sfx("beep", .9)
            self.burn(dt, live)
        if self.aboard >= 1.0 or (self.phase == "critical" and self.left <= 0):
            self.depart(inside)

    def burn(self, dt, live):
        """While the core is critical the floor keeps blowing open around the crew."""
        g = self.g
        self.flare_in -= dt
        if self.flare_in <= 0 and live:
            self.flare_in = .8
            self.turn += 1
            for p in live[self.turn % len(live):][:1]:     # one crack at a time, taking turns
                if math.hypot(p.x - self.pad.x, p.y - self.pad.y) < 420:
                    continue
                for _ in range(8):
                    x = p.x + self.rng.uniform(-170, 170) + p.vx * .7
                    y = p.y + self.rng.uniform(-170, 170) + p.vy * .7
                    if not self.solid(x, y, 20):
                        self.flares.append([x, y, 1.15])
                        break
            g.shake = [max(s, .12) for s in g.shake]
        for f in self.flares:
            f[2] -= dt
            if f[2] <= 0:
                g.booms.append([f[0], f[1], 46, 0.0])
                g.snd("boom", f[0], f[1], .5)
                for p in live:
                    if math.hypot(p.x - f[0], p.y - f[1]) < 52:
                        g.hurt_player(p, 12, hazard=True)
        self.flares = [f for f in self.flares if f[2] > 0]

    def depart(self, inside):
        g = self.g
        g.ex_state = "liftoff"
        g.ex_clock = 0.0
        if inside:
            g.finish_mission(inside)
        else:
            g.phase = "gameover"
            g.go_t = 0.0
            g.sfx("lose", 1)

    # ---- the rest of the game asks ----------------------------------------------------------------------------
    def console_for(self, p):
        if p.cpu:
            return None
        for c in self.consoles:
            if not c.done and math.hypot(p.x - c.x, p.y - c.y) < c.use_r:
                return c
        return None

    def hint(self):
        if self.phase == "critical":
            return "RUN FOR THE PAD!"
        if self.phase == "stable":
            return "RETURN TO THE LANDING PAD"
        return "FIND THE REACTOR CORE"

    def ai_input(self, p, inp):
        """The CPU buddy walks the corridors after a human, revives, and leaves the consoles alone."""
        g = self.g
        foes = sorted((math.hypot(e.x - p.x, e.y - p.y), id(e), e) for e in g.enemies
                      if not e.dead and not getattr(e, "under", False))
        for d, _, e in foes[:4]:
            if d < 330 and station_foes.clear_line(self, p.x, p.y, e.x, e.y, ground=False):
                a = round(math.atan2(e.y - p.y, e.x - p.x) / (math.pi / 4)) * math.pi / 4
                inp["fx"], inp["fy"] = int(round(math.cos(a))), int(round(math.sin(a)))
                break
        lead = next((q for q in g.players if q is not p and not q.cpu), None)
        if lead is None:
            return inp
        gap = math.hypot(lead.x - p.x, lead.y - p.y)
        if g.can_revive(lead) and gap < 40:
            inp["act"] = True
            return inp
        near = 16 if self.phase != "explore" and math.hypot(lead.x - self.pad.x, lead.y - self.pad.y) < PAD_R else 62
        if gap < near:
            return inp
        spot = self.toward(p.x, p.y, lead.x, lead.y, 2) or (lead.x, lead.y)
        dx, dy = spot[0] - p.x, spot[1] - p.y
        d = math.hypot(dx, dy) or 1.0
        inp["mx"], inp["my"] = dx / d, dy / d
        return inp


def install(g):
    """Turn the planet next_planet() just built into the station."""
    seed = g.seed
    s = Station(g, seed)
    g.station = s
    g.cut = None
    g.theme = THEME
    g.weather = Weather(THEME, seed)
    g.pname = NAME
    g.W, g.H = M.TW * TILE, M.TH * TILE
    g.enemies, g.packs, g.pickups, g.splats, g.parts, g.popups = [], [], [], [], [], []
    g.rocks, g.rock_list = {}, []
    g.salvage.pods = []
    g.plants, g.ponds, g.sky_gaps, g.gorges, g.restored_gaps = [], [], [], [], []
    g.changes, g.tracers, g.exclude = [], [], []
    g.vintage = g.hive = None
    g.world = dict(name=NAME, sites=[])          # nothing here is remembered between visits
    g.wild, g.zones = [], []
    g.secrets.key = g.secrets.target = None
    g.start = (s.pad.x, s.pad.y + 40)
    g.ex = (s.pad.x, s.pad.y)
    for p in g.players:
        p.reset_pos(g.start[0] + (p.i - (g.n - 1) / 2) * 60, g.start[1])
        p.pod = 1.0
    core = s.by["core"]
    g.objs = [CoreReactor(g, core.x, core.y - 20)]
    g.enemies, g.packs = [], []
    for kind, items in (("medbay", ("health", "health")), ("armory", ("laser", "rocket", "grenade"))):
        room = s.by.get(kind)
        if not room:
            continue
        for i, item in enumerate(items):
            x = room.x + (i - (len(items) - 1) / 2) * 62
            entry = dict(x=x, y=room.y - 40, age=0.0, crate=False, w="spread")
            if item in ("health", "grenade"):
                entry["kind"] = item
            else:
                entry.update(kind="weapon", w=item)
            g.pickups.append(entry)
