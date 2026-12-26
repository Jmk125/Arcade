"""Things that only live on Cinder Station, and the room-by-room fights with them.

They sit in g.enemies so weapons, grenades and drops work as usual, but they think for themselves.
Nothing outside the station ever spawns one."""
import math

import station_map as M
from station_map import TILE

STATS = {
    "cindermite": dict(hp=10, spd=146, r=8, dmg=6, pts=40),
    "slagshell": dict(hp=130, spd=54, r=18, dmg=22, pts=350),
    "lurker": dict(hp=42, spd=0, r=15, dmg=10, pts=200),
}
KINDS = tuple(STATS)

FRONT = math.cos(math.radians(62))  # half-width of the slag shell's armoured face
ARMOR = .12                         # how much of a bullet gets through it
WINDUP, CHARGE, STUN = .7, .85, 1.7
CHARGE_SPEED = 330
RISE, UP, SINK = .55, 1.7, .35

# what waits in each kind of room: (mites, slag shells, lurkers, doors seal)
ROOMS = {"control": (5, 0, 0, False), "cardroom": (3, 1, 0, True), "generator": (7, 0, 0, False),
         "foundry": (4, 0, 3, True), "bridgeworks": (0, 2, 0, False), "armory": (3, 1, 0, False)}
PLAIN = ((7, 0, 0, False), (3, 1, 0, False), (3, 0, 2, False))


def turn(angle, goal, step):
    diff = (goal - angle + math.pi) % math.tau - math.pi
    return angle + max(-step, min(step, diff))


def clear_line(s, ax, ay, bx, by, r=0, ground=True):
    """ground: can something walk it. Otherwise: can a shot cross it (shots pass over lava)."""
    n = int(math.hypot(bx - ax, by - ay) // 14) + 1
    return not any(s.solid(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, r, ground) for i in range(1, n + 1))


def heading(s, e, p):
    """Unit vector to walk towards p: straight if nothing is in the way, else through the doorways."""
    x, y = p.x, p.y
    if not clear_line(s, e.x, e.y, x, y, e.r * .6):
        spot = s.toward(e.x, e.y, x, y, 2)
        if spot:
            x, y = spot
    d = math.hypot(x - e.x, y - e.y) or 1.0
    return (x - e.x) / d, (y - e.y) / d


# ---- one enemy, one frame ---------------------------------------------------------------------------------
def update(g, e, dt, grid):
    p, d = g.nearest(e.x, e.y)
    if not p or not g.station:
        return
    {"cindermite": mite, "slagshell": shell, "lurker": lurker}[e.kind](g, e, p, d, dt, grid)


def mite(g, e, p, d, dt, grid):
    ux, uy = heading(g.station, e, p)
    e.face = math.atan2(uy, ux)
    if d > e.r + 10:
        g.move_enemy(e, ux, uy, e.spd, dt, grid)
        e.cd = min(e.cd, .25)
    else:
        g.move_enemy(e, 0, 0, 0, dt, grid)
        g.melee(e, p, dt, .8, 60)


def shell(g, e, p, d, dt, grid):
    s = g.station
    e.t = max(0.0, e.t - dt)
    if e.state == "stun":
        if e.t <= 0:
            e.state = 0
        return
    if e.state == "windup":
        if e.t <= 0:
            e.state, e.t = "charge", CHARGE
            g.snd("alert", e.x, e.y, .5)
        return
    if e.state == "charge":
        dx, dy = math.cos(e.face), math.sin(e.face)
        for _ in range(3):
            x, y = e.x + dx * CHARGE_SPEED * dt / 3, e.y + dy * CHARGE_SPEED * dt / 3
            if s.solid(x, y, e.r * .8):
                e.state, e.t, e.cd2 = "stun", STUN, 2.6
                g.popup("STUNNED", e.x, e.y - 30, (255, 235, 120))
                g.snd("boom", e.x, e.y, .5)
                return
            e.x, e.y = x, y
            for q in g.alive_players():
                if math.hypot(q.x - e.x, q.y - e.y) < e.r + 11:
                    g.hurt_player(q, STATS["slagshell"]["dmg"], dx * 420, dy * 420)
        if e.t <= 0:
            e.state, e.cd2 = 0, 2.2
        return
    sees = clear_line(s, e.x, e.y, p.x, p.y, e.r * .7)
    ux, uy = heading(s, e, p)
    # It swings round slowly: that is the opening for getting behind it.
    e.face = turn(e.face, math.atan2(uy, ux), 1.7 * dt)
    e.cd2 -= dt
    if sees and e.cd2 <= 0 and 70 < d < 300 and math.cos(e.face - math.atan2(uy, ux)) > .95:
        e.state, e.t = "windup", WINDUP
        return
    if d > e.r + 12:
        g.move_enemy(e, ux, uy, e.spd, dt, grid)
    else:
        g.move_enemy(e, 0, 0, 0, dt, grid)
        g.melee(e, p, dt, 1.0, 200)


def lurker(g, e, p, d, dt, grid):
    e.t -= dt
    e.face = math.atan2(p.y - e.y, p.x - e.x)
    if e.state == "rise":
        if e.t <= 0:
            e.state, e.t, e.under, e.spat = "up", UP, False, False
    elif e.state == "up":
        if not e.spat and e.t <= UP - .6:
            e.spat = True
            spit(g, e, p)
        if e.t <= 0:
            e.state, e.t = "sink", SINK
    elif e.state == "sink":
        if e.t <= 0:
            e.state, e.t, e.under = "under", g.station.rng.uniform(1.0, 2.0), True
    elif e.t <= 0:                  # under: surface somewhere with a shot at someone
        taken = [(o.x, o.y) for o in g.enemies if o is not e and o.kind == "lurker" and not o.dead and not o.under]
        spots = [(x, y) for x, y in e.pools if 70 < math.hypot(x - p.x, y - p.y) < 380
                 and all(math.hypot(x - u, y - v) > 70 for u, v in taken)
                 and clear_line(g.station, x, y, p.x, p.y, ground=False)]
        if spots:
            e.x, e.y = g.station.rng.choice(spots)
            e.state, e.t = "rise", RISE
        else:
            e.t = .4


def spit(g, e, p):
    a = math.atan2(p.y - e.y, p.x - e.x)
    for off in (-.17, 0, .17):
        g.bullets.append(g.enemy_shot(e.x, e.y, math.cos(a + off) * 215, math.sin(a + off) * 215,
                                      STATS["lurker"]["dmg"], 2.2, (255, 150, 40)))
    g.snd("sh_spread", e.x, e.y, .4)


def hit(g, e, dmg, kb):
    """Damage that actually lands. A slag shell's face turns most bullets; blasts and its back do not."""
    if e.kind != "slagshell" or e.state == "stun" or not kb or kb[2] > 100:
        return dmg
    length = math.hypot(kb[0], kb[1]) or 1.0
    head_on = -(kb[0] * math.cos(e.face) + kb[1] * math.sin(e.face)) / length
    if head_on < FRONT:
        return dmg
    if e.block_notice <= g.t:
        e.block_notice = g.t + 1.6
        g.popup("ARMORED - GET BEHIND IT", e.x, e.y - 30, (190, 196, 210))
    return dmg * ARMOR


# ---- the rooms ---------------------------------------------------------------------------------------------------
class Fight:
    def __init__(self, room, mites, shells, lurkers, seals):
        self.room = room
        self.mites, self.shells, self.lurkers = mites, shells, lurkers
        self.seals = seals
        self.state = "asleep"       # asleep / awake / cleared
        self.sealed = False
        self.foes = []
        self.queue = []             # [seconds until it appears, kind, x, y]

    def inside(self, p, inset):
        r = self.room
        return ((r.tx + inset) * TILE <= p.x < (r.tx + r.w - inset) * TILE and
                (r.ty + inset) * TILE <= p.y < (r.ty + r.h - inset) * TILE)


class Fights:
    def __init__(self, station):
        self.s = station
        self.rooms = {}
        rng = station.rng
        for cell, room in station.rooms.items():
            mix = ROOMS.get(room.kind)
            if room.kind == "plain":
                mix = rng.choice(PLAIN)
            if mix:
                mites, shells, lurkers, seals = mix
                if lurkers and not self.pools(room):
                    mites, lurkers = mites + 3, 0
                self.rooms[cell] = Fight(room, mites, shells, lurkers, seals)
        self.vents = []             # [x, y, seconds left to show]
        self.trickle = 4.0

    def pools(self, room):
        return [((tx + .5) * TILE, (ty + .5) * TILE)
                for ty in range(room.ty, room.ty + room.h) for tx in range(room.tx, room.tx + room.w)
                if self.s.map.tile(tx, ty) == M.LAVA]

    def doorways(self, room):
        """Floor tiles just outside the room's edge: shutting them closes every way out."""
        m, out = self.s.map, set()
        for x in range(room.tx, room.tx + room.w):
            out |= {(x, room.ty - 1), (x, room.ty + room.h)}
        for y in range(room.ty, room.ty + room.h):
            out |= {(room.tx - 1, y), (room.tx + room.w, y)}
        return {t for t in out if m.tile(*t) in (M.FLOOR, M.BRIDGE)}

    def scale(self, n):
        g = self.s.g
        if not n:
            return 0
        crew = .7 if len(g.players) == 1 else 1.0
        return max(1, int(n * (.7, 1.0, 1.35)[g.diff] * crew + .5))

    def spots(self, room, count):
        """Floor positions in a room, the ones farthest from the crew first."""
        s, rng = self.s, self.s.rng
        found = []
        for _ in range(80):
            x = rng.uniform(room.tx + 1.2, room.tx + room.w - 1.2) * TILE
            y = rng.uniform(room.ty + 1.2, room.ty + room.h - 1.2) * TILE
            if not s.solid(x, y, 22):
                found.append((x, y))
        crew = s.g.alive_players()
        found.sort(key=lambda pt: -min((math.dist(pt, (p.x, p.y)) for p in crew), default=0))
        return found[:max(1, count)]

    def wake(self, fight):
        fight.state = "awake"
        room, rng = fight.room, self.s.rng
        shells, mites = self.scale(fight.shells), self.scale(fight.mites)
        for i, (x, y) in enumerate(self.spots(room, shells)[:shells]):
            fight.queue.append([.9 + i * .8, "slagshell", x, y])
            self.vents.append([x, y, 1.6 + i * .8])
        if mites:
            holes = self.spots(room, 14)[:2]
            for x, y in holes:
                self.vents.append([x, y, .9 + mites * .32])
            for i in range(mites):
                x, y = holes[i % len(holes)]
                fight.queue.append([.7 + i * .32, "cindermite", x + rng.uniform(-6, 6), y + rng.uniform(-6, 6)])
        pools = self.pools(room)
        for i in range(self.scale(fight.lurkers)):
            x, y = rng.choice(pools)
            fight.queue.append([.3, "lurker", x, y])

    def spawn(self, kind, x, y, room=None):
        g = self.s.g
        g.add_enemy(kind, x, y, None)
        e = g.enemies[-1]
        e.block_notice = 0.0
        if kind == "lurker":
            e.state, e.t, e.under = "under", self.s.rng.uniform(.2, 1.4), True
            e.pools, e.spat = self.pools(room), False
        elif kind == "slagshell":
            p, _ = g.nearest(x, y)
            if p:
                e.face = math.atan2(p.y - y, p.x - x)
            e.cd2 = 1.2
        return e

    def update(self, dt, live):
        s, g = self.s, self.s.g
        for v in self.vents:
            v[2] -= dt
        self.vents = [v for v in self.vents if v[2] > 0]
        for fight in self.rooms.values():
            if fight.state == "asleep" and any(fight.inside(p, 1) for p in live):
                self.wake(fight)
            if fight.state != "awake":
                continue
            for q in fight.queue:
                q[0] -= dt
                if q[0] <= 0:
                    fight.foes.append(self.spawn(q[1], q[2], q[3], fight.room))
            fight.queue = [q for q in fight.queue if q[0] > 0]
            if not fight.queue and all(e.dead for e in fight.foes):
                fight.state = "cleared"
                if fight.sealed:
                    fight.sealed = False
                    s.seal(set())
                    g.banner("ROOM CLEARED", 2)
                    g.sfx("success", .8)
            elif fight.seals and not fight.sealed and live and all(fight.inside(p, 1) for p in live):
                # Only once the whole crew is in, so nobody is ever shut outside.
                fight.sealed = True
                s.seal(self.doorways(fight.room))
                g.banner("DOORS SEALED!", 2)
                g.sfx("alarm", .8)
        self.pressure(dt, live)

    def pressure(self, dt, live):
        """Mites keep coming while the reactor is running, and all the way home if it blows."""
        s, g = self.s, self.s.g
        core = g.objs[0]
        critical = s.phase == "critical"
        if not live or not (critical or core.phase == "run" and not core.done):
            return
        self.trickle -= dt
        if self.trickle > 0:
            return
        self.trickle = 3.5 if critical else 7.0
        if sum(not e.dead and e.kind == "cindermite" for e in g.enemies) >= self.scale(12):
            return
        p = live[s.rng.randrange(len(live))]
        room = s.by["core"] if not critical else s.room_at(p.x, p.y)
        if not room or room.kind == "pad":
            return
        x, y = self.spots(room, 10)[0]
        self.vents.append([x, y, 1.4])
        for _ in range(self.scale(3)):
            self.spawn("cindermite", x + s.rng.uniform(-10, 10), y + s.rng.uniform(-10, 10))
