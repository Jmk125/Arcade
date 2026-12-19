"""ROID RAGE - game logic only (no pygame). A 960x540 wrap-around arena, one or two ships, an optional CPU wingman.

Rocks split, UFOs and a boss attack, powerups drop, and every couple of waves each pilot picks a stackable upgrade.
"""
import math
import random

TAU = math.tau
W, H = 960, 540

# size index -> radius, hit points, score
ROCK_R = [11, 22, 42]
ROCK_HP = [1, 1, 2]
ROCK_SCORE = [100, 50, 20]

TURN = 4.3
ACCEL = 300.0
DRAG = 0.55
MAX_SPEED = 400.0
BULLET_SPEED = 560.0
EXTRA_SHIP_AT = [25000, 75000, 150000]      # then every 150000

# key: (name, description, icon text, max stacks)
UPGRADES = {
    "engine": ("THRUSTERS", "+12% SPEED AND TURNING", "THR", 6),
    "rate": ("RAPID CELLS", "+14% FIRE RATE", "RPD", 6),
    "power": ("HEAVY SLUGS", "+50% DAMAGE, LONGER RANGE", "PWR", 5),
    "pierce": ("PIERCING ROUNDS", "SHOTS PUNCH THROUGH +1 ROCK", "PRC", 3),
    "twin": ("TWIN CANNONS", "+1 PAIR OF SIDE BARRELS", "TWN", 2),
    "bombs": ("BOMB BAY", "+1 BOMB CAPACITY AND A REFILL", "BMB", 4),
    "shield": ("SHIELD CELLS", "+3S POWERUP SHIELD, LONGER SPAWN SHIELD", "SHD", 4),
    "magnet": ("TRACTOR BEAM", "PULLS IN POWERUPS, MORE DROPS", "MAG", 4),
    "drone": ("DRONE BAY", "+1 PERMANENT WINGMAN DRONE", "DRN", 2),
    "life": ("REPAIR CREW", "+1 SPARE SHIP FOR THE TEAM", "LIF", 3),
    "warp": ("WARP COILS", "WARP RECHARGES 30% FASTER", "WRP", 3),
}
UP_ORDER = list(UPGRADES)

POWERUPS = {
    # kind: (label, weight, seconds)
    "shield": ("SHIELD", 18, 8.0),
    "rapid": ("RAPID FIRE", 22, 9.0),
    "spread": ("SPREAD SHOT", 18, 10.0),
    "laser": ("LASER", 12, 7.0),
    "nuke": ("NUKE", 14, 0.0),
    "drone": ("DRONE", 10, 20.0),
    "life": ("EXTRA SHIP", 2, 0.0),
}
PU_KINDS = list(POWERUPS)

DIFF = [dict(rocks=-1, speed=0.85, ufo=1.3, reserve=1), dict(rocks=0, speed=1.0, ufo=1.0, reserve=0),
        dict(rocks=1, speed=1.2, ufo=0.75, reserve=-1)]


def wdelta(x1, y1, x2, y2):
    """Shortest wrapped vector from (x2,y2) to (x1,y1)."""
    return (x1 - x2 + W / 2) % W - W / 2, (y1 - y2 + H / 2) % H - H / 2


def angdiff(a, b):
    return (a - b + math.pi) % TAU - math.pi


class Rock:
    __slots__ = ("x", "y", "vx", "vy", "size", "r", "hp", "ang", "spin", "verts", "kind", "flash")

    def __init__(self, x, y, vx, vy, size, kind, rng):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.size = size
        self.r = ROCK_R[size]
        self.hp = ROCK_HP[size] + (2 if kind == "gold" and size == 2 else 0)
        self.kind = kind
        self.ang = rng.uniform(0, TAU)
        self.spin = rng.uniform(-1.2, 1.2)
        n = rng.randint(9, 12)
        self.verts = [(i * TAU / n, rng.uniform(0.74, 1.14)) for i in range(n)]
        self.flash = 0.0


class Bullet:
    __slots__ = ("x", "y", "vx", "vy", "life", "owner", "dmg", "pierce", "r", "hit")

    def __init__(self, x, y, vx, vy, life, owner, dmg=1.0, pierce=0, r=3.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life, self.owner, self.dmg, self.pierce, self.r = life, owner, dmg, pierce, r
        self.hit = None


class UFO:
    def __init__(self, big, y, direction, wave, rng):
        self.big = big
        self.r = 20 if big else 12
        self.hp = 3 if big else 1
        self.dir = direction
        self.x = -30.0 if direction > 0 else W + 30.0
        self.base_y = y
        self.y = y
        self.vx = direction * ((75 if big else 125) + wave * 3)
        self.vy = 0.0
        self.t = rng.uniform(0, 6)
        self.cool = rng.uniform(0.6, 1.4)
        self.flash = 0.0


class Boss:
    def __init__(self, wave):
        self.r = 46
        self.mhp = 70 + 28 * (wave // 5 - 1)
        self.hp = float(self.mhp)
        self.x, self.y = W / 2, -60.0
        self.vx = self.vy = 0.0
        self.t = 0.0
        self.cool = 2.0
        self.ring = 4.0
        self.flash = 0.0
        self.enter = True


class Pickup:
    __slots__ = ("x", "y", "vx", "vy", "kind", "life", "t")

    def __init__(self, x, y, kind, rng):
        a = rng.uniform(0, TAU)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * 22, math.sin(a) * 22
        self.kind = kind
        self.life = 13.0
        self.t = 0.0


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max", "col", "kind", "size")

    def __init__(self, x, y, vx, vy, life, col, kind="dot", size=2):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max = life
        self.col, self.kind, self.size = col, kind, size


class Blast:
    def __init__(self, x, y, maxr, speed, owner, kind="nuke"):
        self.x, self.y, self.r, self.maxr, self.speed = x, y, 0.0, maxr, speed
        self.owner, self.kind = owner, kind
        self.done = set()


class Player:
    COLORS = [(70, 235, 255), (255, 190, 60)]

    def __init__(self, idx):
        self.i = idx
        self.cpu = False
        self.name = "P%d" % (idx + 1)
        self.ai = dict(t=0.0, bomb=0.0, sign=1, err=0.0, err_t=0.0, react=0.0)
        self.reset_all()

    def reset_all(self):
        self.up = {}
        self.score = 0
        self.kills = 0
        self.deaths = 0
        self.bombs = 1
        self.alive = True
        self.respawn = 0.0
        self.dead_for_good = False
        self.reset_ship(WIDTH_START[self.i], H / 2)
        self.cool = 0.0
        self.warp_cd = 0.0
        self.bomb_cd = 0.0
        self.drone_cool = 0.0
        self.dang = 0.0
        self.beam = False
        self.beam_tick = 0.0
        self.flame = 0.0

    def reset_ship(self, x, y):
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.ang = -math.pi / 2
        self.inv = 0.0
        self.t_shield = self.t_rapid = self.t_spread = self.t_laser = self.t_drone = 0.0
        self.thrusting = False
        self.warp_fx = 0.0

    def n(self, k):
        return self.up.get(k, 0)

    @property
    def radius(self):
        return 11

    def bomb_max(self):
        return 3 + self.n("bombs")

    def drones(self):
        return min(3, self.n("drone") + (1 if self.t_drone > 0 else 0))

    @property
    def speed(self):
        return math.hypot(self.vx, self.vy)


WIDTH_START = [W * 0.4, W * 0.6]


class Game:
    def __init__(self, nplayers=2, diff=1, sfx=None, seed=None, cpu=False, all_cpu=False):
        self.rng = random.Random(seed)
        self.sfx = sfx or (lambda *a, **k: None)
        self.diff = diff
        self.n = nplayers
        self.players = [Player(i) for i in range(nplayers)]
        self.all_cpu = all_cpu
        if cpu and nplayers == 2:
            self.players[1].cpu = True
            self.players[1].name = "CPU"
        if all_cpu:
            for p in self.players:
                p.cpu = True
                p.name = "CPU%d" % (p.i + 1)
        if nplayers == 1:
            self.players[0].x = W / 2
        self.reserve = (3 if nplayers == 1 or cpu else 4) + DIFF[diff]["reserve"]
        self.wave = 0
        self.bonus = 0
        self.ships_given = 0
        self.next_life = EXTRA_SHIP_AT[0]
        self.rocks, self.bullets, self.ebullets, self.ufos = [], [], [], []
        self.pickups, self.parts, self.blasts, self.popups = [], [], [], []
        self.boss = None
        self.combo = 0
        self.combo_t = 0.0
        self.phase = "play"
        self.t = 0.0
        self.clock = 0.0
        self.go_t = 0.0
        self.clear_t = 0.0
        self.banner_text = ""
        self.banner_t = 0.0
        self.ufo_t = 18.0
        self.beat_t = 0.0
        self.beat_i = 0
        self.up_choices = [[], []]
        self.up_done = [True, True]
        self.wave_deaths = 0
        self.stats = dict(rocks=0, ufos=0, bosses=0, bombs=0)
        self.summary = None
        self.start_wave()

    # ------------------------------------------------------------------ helpers
    @property
    def score(self):
        return sum(p.score for p in self.players) + self.bonus

    @property
    def mult(self):
        return 1 + min(7, self.combo // 4)

    def has_human(self):
        """True while at least one human pilot still has a ship (the CPU wingman never keeps a game alive alone)."""
        return any((not p.cpu) and not p.dead_for_good for p in self.players)

    def banner(self, text, t=2.0):
        self.banner_text, self.banner_t = text, t

    def popup(self, x, y, text, col=(255, 255, 255)):
        self.popups.append([x, y, text, 1.0, col])

    def sparks(self, x, y, n, col, speed=120, life=0.6, kind="dot"):
        rng = self.rng
        for _ in range(n):
            if len(self.parts) > 320:
                return
            a = rng.uniform(0, TAU)
            v = rng.uniform(0.3, 1.0) * speed
            self.parts.append(Particle(x, y, math.cos(a) * v, math.sin(a) * v, rng.uniform(0.5, 1.0) * life, col, kind))

    def alive_players(self):
        return [p for p in self.players if p.alive]

    # ------------------------------------------------------------------ waves
    def start_wave(self):
        self.wave += 1
        n = self.wave
        d = DIFF[self.diff]
        boss = n % 5 == 0
        big = min(10, 2 + (n + 2) // 2) + max(0, (n - 12) // 3) + d["rocks"] + (1 if self.n == 2 else 0)
        big = min(big, 15)
        if boss:
            big = 2
        big = max(2, big)
        sp = min(2.6, 1 + 0.05 * n) * d["speed"]
        alive = self.alive_players()
        for i in range(big):
            for _ in range(30):
                if self.rng.random() < 0.5:
                    x, y = self.rng.uniform(0, W), self.rng.choice((0.0, H))
                else:
                    x, y = self.rng.choice((0.0, W)), self.rng.uniform(0, H)
                if all(math.hypot(*wdelta(x, y, p.x, p.y)) > 190 for p in alive):
                    break
            kind = "rock"
            roll = self.rng.random()
            if n >= 2 and roll < 0.08:
                kind = "gold"
            elif n >= 3 and roll < 0.2:
                kind = "fire"
            self.add_rock(x, y, 2, kind, sp)
        self.ufo_t = max(4.0, (self.rng.uniform(14, 24) - n * 0.9)) * d["ufo"]
        if boss:
            self.boss = Boss(n)
            self.banner("WARNING!  MOTHERSHIP INBOUND", 2.6)
            self.sfx("alarm")
        else:
            self.banner("WAVE %d" % n, 1.8)
            self.sfx("wave")
        for p in alive:
            p.inv = max(p.inv, 2.0)
        self.wave_deaths = 0
        self.phase = "play"

    def add_rock(self, x, y, size, kind, sp, vx=0.0, vy=0.0):
        a = self.rng.uniform(0, TAU)
        v = self.rng.uniform(24, 52) * sp * (1, 1.45, 2.0)[2 - size]
        r = Rock(x, y, vx + math.cos(a) * v, vy + math.sin(a) * v, size, kind, self.rng)
        self.rocks.append(r)
        return r

    def wave_over(self):
        return not self.rocks and not self.ufos and self.boss is None

    def upgrade_due(self):
        return self.wave % 2 == 0 or self.wave % 5 == 0

    def begin_upgrades(self):
        pool = [k for k in UP_ORDER]
        self.up_choices = [[], []]
        self.up_done = [True, True]
        for p in self.players:
            if p.cpu:
                self.cpu_pick(p)
                continue
            avail = [k for k in pool if p.n(k) < UPGRADES[k][3]]
            self.rng.shuffle(avail)
            self.up_choices[p.i] = avail[:3]
            self.up_done[p.i] = False
        self.phase = "upgrade" if not all(self.up_done) else "play"
        if all(self.up_done):
            self.advance()

    def cpu_pick(self, p):
        avail = [k for k in UP_ORDER if p.n(k) < UPGRADES[k][3]]
        self.apply_upgrade(p, self.rng.choice(avail) if avail else "rate")

    def apply_upgrade(self, p, key):
        p.up[key] = p.n(key) + 1
        if key == "bombs":
            p.bombs = p.bomb_max()
        elif key == "life":
            self.reserve += 1

    def choose(self, i, idx):
        if self.phase != "upgrade" or self.up_done[i]:
            return
        ch = self.up_choices[i]
        if not ch:
            self.up_done[i] = True
        else:
            self.apply_upgrade(self.players[i], ch[max(0, min(len(ch) - 1, idx))])
            self.up_done[i] = True
            self.sfx("powerup")
        if all(self.up_done):
            self.advance()

    def advance(self):
        for p in self.players:
            p.bombs = max(p.bombs, 1)
        self.start_wave()

    # ------------------------------------------------------------------ main update
    def update(self, dt, inputs):
        self.clock += dt
        if self.phase == "upgrade":
            self.upd_fx(dt)
            return
        if self.phase == "gameover":
            self.go_t += dt
            self.upd_world(dt, [])
            return
        self.upd_world(dt, inputs)
        if self.banner_t > 0:
            self.banner_t -= dt
        if self.phase == "play" and self.wave_over():
            self.clear_wave()
        elif self.phase == "clear":
            self.clear_t -= dt
            if self.clear_t <= 0:
                if self.upgrade_due():
                    self.begin_upgrades()
                else:
                    self.start_wave()
        if self.phase in ("play", "clear") and not self.has_human_alive_or_coming():
            self.phase = "gameover"
            self.go_t = 0.0
            self.sfx("lose")
        # extra ships
        while self.score >= self.next_life:
            self.ships_given += 1
            self.next_life = EXTRA_SHIP_AT[self.ships_given] if self.ships_given < len(EXTRA_SHIP_AT) else self.next_life + 150000
            self.reserve += 1
            self.banner("EXTRA SHIP!", 1.6)
            self.sfx("life")

    def has_human_alive_or_coming(self):
        for p in self.players:
            if p.cpu and not self.all_cpu:
                continue
            if p.alive or p.respawn > 0:
                return True
        return False

    def clear_wave(self):
        self.phase = "clear"
        self.clear_t = 2.4
        b = 250 * self.wave
        perfect = self.wave_deaths == 0
        if perfect:
            b += 1000
        self.bonus += b
        self.summary = dict(wave=self.wave, bonus=b, perfect=perfect)
        self.banner("WAVE %d CLEARED" % self.wave + ("  PERFECT!" if perfect else ""), 2.2)
        self.sfx("clear")
        for p in self.players:
            if p.alive:
                p.bombs = min(p.bomb_max(), p.bombs + (1 if self.wave % 2 == 0 else 0))

    def upd_world(self, dt, inputs):
        self.t += dt
        for p in self.players:
            if p.cpu and self.phase != "gameover":
                inp = self.ai_input(p, dt)
            else:
                inp = inputs[p.i] if p.i < len(inputs) else {}
            self.upd_player(p, inp, dt)
        self.upd_rocks(dt)
        self.upd_enemies(dt)
        self.upd_bullets(dt)
        self.upd_blasts(dt)
        self.upd_pickups(dt)
        self.upd_fx(dt)
        self.combo_t -= dt
        if self.combo_t <= 0:
            self.combo = 0
        # classic heartbeat: faster as the field empties
        if self.phase == "play":
            left = len(self.rocks)
            self.beat_t -= dt
            if self.beat_t <= 0 and left:
                self.beat_i ^= 1
                self.sfx("beat%d" % self.beat_i, 0.6)
                self.beat_t = max(0.28, 1.0 - left * 0.03)
        # ufos
        if self.phase == "play" and self.rocks and self.boss is None:
            self.ufo_t -= dt
            if self.ufo_t <= 0 and len(self.ufos) < (1 if self.wave < 8 else 2 if self.wave < 20 else 3):
                self.spawn_ufo()
        if self.ufos and int(self.clock * 3) != int((self.clock - dt) * 3):
            self.sfx("ufo", 0.35)

    def spawn_ufo(self):
        d = DIFF[self.diff]
        n = self.wave
        small = n >= 3 and self.rng.random() < min(0.85, 0.2 + 0.07 * n)
        self.ufos.append(UFO(not small, self.rng.uniform(60, H - 60), self.rng.choice((-1, 1)), n, self.rng))
        self.ufo_t = max(4.5, self.rng.uniform(16, 28) - n * 1.1) * d["ufo"]

    # ------------------------------------------------------------------ players
    def safe_spot(self):
        best, bs = (W / 2, H / 2), -1
        cands = [(W / 2, H / 2)] + [(self.rng.uniform(60, W - 60), self.rng.uniform(60, H - 60)) for _ in range(14)]
        for x, y in cands:
            s = 9999.0
            for r in self.rocks:
                s = min(s, math.hypot(*wdelta(x, y, r.x, r.y)) - r.r)
            for u in self.ufos:
                s = min(s, math.hypot(*wdelta(x, y, u.x, u.y)) - 40)
            for p in self.players:
                if p.alive:
                    s = min(s, math.hypot(*wdelta(x, y, p.x, p.y)) * 0.5)
            if s > bs:
                best, bs = (x, y), s
        return best

    def upd_player(self, p, inp, dt):
        if not p.alive:
            self.upd_dead(p, dt)
            return
        for k in ("inv", "t_shield", "t_rapid", "t_spread", "t_laser", "t_drone", "cool", "warp_cd", "bomb_cd",
                  "drone_cool", "warp_fx"):
            v = getattr(p, k)
            if v > 0:
                setattr(p, k, max(0.0, v - dt))
        tm = 1 + 0.12 * p.n("engine")
        p.ang += float(inp.get("rot", 0.0)) * TURN * tm * dt
        p.thrusting = bool(inp.get("thrust"))
        if p.thrusting:
            p.vx += math.cos(p.ang) * ACCEL * tm * dt
            p.vy += math.sin(p.ang) * ACCEL * tm * dt
            p.flame = 1.0
        else:
            p.flame = 0.0
        f = math.exp(-DRAG * dt)
        if inp.get("brake"):
            f *= math.exp(-3.2 * dt)
        p.vx *= f
        p.vy *= f
        sp = math.hypot(p.vx, p.vy)
        cap = MAX_SPEED * tm
        if sp > cap:
            p.vx *= cap / sp
            p.vy *= cap / sp
        p.x = (p.x + p.vx * dt) % W
        p.y = (p.y + p.vy * dt) % H
        p.dang += 2.4 * dt
        # weapons
        p.beam = False
        if inp.get("fire"):
            if p.t_laser > 0:
                p.beam = True
                self.upd_beam(p, dt)
            elif p.cool <= 0:
                self.shoot(p)
        if inp.get("bombp") and p.bombs > 0 and p.bomb_cd <= 0:
            self.nuke(p)
        if inp.get("warpp") and p.warp_cd <= 0:
            self.warp(p)
        self.upd_drones(p, dt)
        self.hit_check(p)

    def upd_dead(self, p, dt):
        if p.dead_for_good or p.respawn <= 0:
            return
        p.respawn -= dt
        if p.respawn > 0:
            return
        x, y = self.safe_spot()
        p.reset_ship(x, y)
        p.alive = True
        p.inv = 2.6 + 0.8 * p.n("shield")
        p.bombs = max(1, p.bombs)
        self.sfx("respawn")
        self.sparks(x, y, 18, Player.COLORS[p.i], 140, 0.7)

    def fire_angles(self, p):
        offs = [0.0]
        if p.t_spread > 0:
            offs = [-0.26, 0.0, 0.26]
        for k in range(1, p.n("twin") + 1):
            for s in (-1, 1):
                a = s * (0.1 * k + (0.04 if p.t_spread > 0 else 0))
                if all(abs(a - o) > 0.02 for o in offs):
                    offs.append(a)
        return sorted(offs)

    def shoot(self, p):
        cd = 0.26 / (1 + 0.14 * p.n("rate"))
        if p.t_rapid > 0:
            cd /= 2.3
        if p.cpu:
            cd *= 1.45                       # the wingman is good, not a machine
        p.cool = cd
        power = p.n("power")
        life = 0.78 * (1 + 0.12 * power)
        dmg = 1.0 + 0.5 * power
        pierce = p.n("pierce")
        spread = len(self.fire_angles(p)) > 1
        for o in self.fire_angles(p):
            a = p.ang + o
            self.bullets.append(Bullet(p.x + math.cos(a) * 13, p.y + math.sin(a) * 13,
                                       math.cos(a) * BULLET_SPEED + p.vx * 0.5, math.sin(a) * BULLET_SPEED + p.vy * 0.5,
                                       life, p.i, dmg, pierce, 3.0 + 0.5 * power))
        self.sfx("shot2" if spread else "shot", 0.8)

    def beam_targets(self, p):
        """Everything the laser beam from this ship touches (wrap aware): (obj, kind)."""
        out = []
        cx, cy = math.cos(p.ang), math.sin(p.ang)
        L = 560.0

        def touch(o):
            dx, dy = wdelta(o.x, o.y, p.x, p.y)
            along = dx * cx + dy * cy
            if 0 < along < L + o.r:
                perp = abs(-dx * cy + dy * cx)
                return perp < o.r + 4
            return False
        for r in self.rocks:
            if touch(r):
                out.append((r, "rock"))
        for u in self.ufos:
            if touch(u):
                out.append((u, "ufo"))
        if self.boss and touch(self.boss):
            out.append((self.boss, "boss"))
        return out

    def upd_beam(self, p, dt):
        p.beam_tick -= dt
        if p.beam_tick > 0:
            return
        p.beam_tick = 0.09
        self.sfx("laser", 0.5)
        dmg = 1.4 * (1 + 0.5 * p.n("power"))
        for o, kind in self.beam_targets(p):
            if kind == "rock":
                self.hit_rock(o, dmg, p.i)
            elif kind == "ufo":
                self.hit_ufo(o, dmg, p.i)
            else:
                self.hit_boss(o, dmg * 0.8, p.i)

    def nuke(self, p):
        p.bombs -= 1
        p.bomb_cd = 0.8
        self.stats["bombs"] += 1
        self.blasts.append(Blast(p.x, p.y, 430, 760, p.i))
        self.sfx("nuke")

    def warp(self, p):
        p.warp_cd = 6.5 / (1 + 0.3 * p.n("warp"))
        self.sparks(p.x, p.y, 14, Player.COLORS[p.i], 150, 0.5)
        p.x, p.y = self.safe_spot()
        p.vx *= 0.3
        p.vy *= 0.3
        p.inv = max(p.inv, 0.7)
        p.warp_fx = 0.5
        self.sparks(p.x, p.y, 14, (255, 255, 255), 130, 0.5)
        self.sfx("warp")

    def upd_drones(self, p, dt):
        n = p.drones()
        if not n:
            return
        if p.drone_cool > 0:
            return
        targets = [(math.hypot(*wdelta(o.x, o.y, p.x, p.y)), o) for o in self.rocks + self.ufos if True]
        if self.boss:
            targets.append((math.hypot(*wdelta(self.boss.x, self.boss.y, p.x, p.y)), self.boss))
        targets = [t for t in targets if t[0] < 300]
        if not targets:
            return
        targets.sort(key=lambda a: a[0])
        p.drone_cool = 0.6 / n
        for k in range(n):
            a = p.dang + k * TAU / n
            dx, dy = p.x + math.cos(a) * 36, p.y + math.sin(a) * 36
            tgt = targets[k % min(len(targets), 3)][1]
            tx, ty = wdelta(tgt.x, tgt.y, dx, dy)
            d = math.hypot(tx, ty) or 1.0
            self.bullets.append(Bullet(dx, dy, tx / d * 470, ty / d * 470, 0.65, p.i, 1.0 + 0.3 * p.n("power"), 0, 2.5))
        self.sfx("drone", 0.4)

    def hit_check(self, p):
        """Ship against rocks, UFOs, the boss and enemy bullets."""
        safe = p.inv > 0 or p.t_shield > 0
        for r in list(self.rocks):
            if math.hypot(*wdelta(r.x, r.y, p.x, p.y)) < r.r * 0.85 + p.radius * 0.8:
                if p.t_shield > 0:
                    self.hit_rock(r, 99, p.i)
                elif not safe:
                    self.kill(p)
                    return
        for u in list(self.ufos):
            if math.hypot(*wdelta(u.x, u.y, p.x, p.y)) < u.r + p.radius * 0.8:
                if p.t_shield > 0:
                    self.hit_ufo(u, 99, p.i)
                elif not safe:
                    self.kill(p)
                    return
        b = self.boss
        if b and not b.enter and math.hypot(*wdelta(b.x, b.y, p.x, p.y)) < b.r * 0.9 + p.radius * 0.8 and not safe:
            self.kill(p)
            return
        for e in list(self.ebullets):
            if math.hypot(*wdelta(e.x, e.y, p.x, p.y)) < p.radius * 0.8 + e.r:
                self.ebullets.remove(e)
                if not safe:
                    self.kill(p)
                    return
                self.sparks(e.x, e.y, 4, (255, 255, 255), 60, 0.3)

    def kill(self, p):
        p.alive = False
        p.deaths += 1
        self.wave_deaths += 1
        self.combo = 0
        self.sparks(p.x, p.y, 30, Player.COLORS[p.i], 220, 1.0)
        self.sparks(p.x, p.y, 8, (255, 255, 255), 260, 0.9, "line")
        self.sfx("death")
        p.thrusting = False
        p.beam = False
        free = p.cpu and not self.all_cpu and self.has_human()
        if free:
            p.respawn = 2.5
        elif self.reserve > 0:
            self.reserve -= 1
            p.respawn = 2.0
        else:
            p.respawn = 0.0
            p.dead_for_good = True

    # ------------------------------------------------------------------ rocks, ufos, boss
    def upd_rocks(self, dt):
        for r in self.rocks:
            r.x = (r.x + r.vx * dt) % W
            r.y = (r.y + r.vy * dt) % H
            r.ang += r.spin * dt
            if r.flash > 0:
                r.flash -= dt

    def hit_rock(self, r, dmg, owner):
        if r not in self.rocks:
            return
        r.hp -= dmg
        r.flash = 0.12
        if r.hp > 0:
            self.sparks(r.x, r.y, 4, (220, 230, 255), 80, 0.3)
            self.sfx("hit", 0.5)
            return
        self.destroy_rock(r, owner, True)

    def destroy_rock(self, r, owner, split):
        if r not in self.rocks:
            return
        self.rocks.remove(r)
        self.stats["rocks"] += 1
        self.combo += 1
        self.combo_t = 2.4
        pts = ROCK_SCORE[r.size] * (3 if r.kind == "gold" else 1) * self.mult
        self.credit(owner, pts, r.x, r.y)
        col = {"gold": (255, 215, 60), "fire": (255, 120, 60)}.get(r.kind, (200, 220, 255))
        self.sparks(r.x, r.y, 6 + r.size * 5, col, 90 + r.size * 40, 0.7)
        self.sfx(("boom_s", "boom_m", "boom_l")[r.size], 0.7)
        if split and r.size > 0:
            sp = min(2.6, 1 + 0.05 * self.wave) * DIFF[self.diff]["speed"]
            for k in range(2):
                a = self.rng.uniform(0, TAU)
                kind = "rock" if r.kind == "gold" else r.kind
                nr = self.add_rock(r.x, r.y, r.size - 1, kind, sp, r.vx * 0.5, r.vy * 0.5)
                nr.vx += math.cos(a) * 30
                nr.vy += math.sin(a) * 30
        if r.kind == "gold" or self.rng.random() < self.drop_rate(owner, 0.05 + (0.03 if r.size == 2 else 0)):
            self.drop(r.x, r.y)
        if r.kind == "fire":
            self.blasts.append(Blast(r.x, r.y, 80 + r.size * 22, 420, owner, "fire"))

    def drop_rate(self, owner, base):
        if 0 <= owner < self.n:
            return base * (1 + 0.3 * self.players[owner].n("magnet"))
        return base

    def drop(self, x, y, kind=None):
        if kind is None:
            kind = self.rng.choices(PU_KINDS, [POWERUPS[k][1] for k in PU_KINDS])[0]
        self.pickups.append(Pickup(x, y, kind, self.rng))

    def credit(self, owner, pts, x, y):
        if 0 <= owner < self.n:
            p = self.players[owner]
            p.score += pts
            p.kills += 1
        if pts >= 200:
            self.popup(x, y, str(pts), (255, 240, 120))

    def hit_ufo(self, u, dmg, owner):
        if u not in self.ufos:
            return
        u.hp -= dmg
        u.flash = 0.12
        if u.hp > 0:
            self.sfx("hit", 0.5)
            return
        self.ufos.remove(u)
        self.stats["ufos"] += 1
        self.combo += 2
        self.combo_t = 2.4
        self.credit(owner, (200 if u.big else 1000) * self.mult, u.x, u.y)
        self.sparks(u.x, u.y, 26, (255, 120, 200), 200, 0.9)
        self.sparks(u.x, u.y, 6, (255, 255, 255), 240, 0.8, "line")
        self.sfx("ufo_die")
        if self.rng.random() < self.drop_rate(owner, 0.4):
            self.drop(u.x, u.y)

    def hit_boss(self, b, dmg, owner):
        if b.enter:
            return
        b.hp -= dmg
        b.flash = 0.1
        self.sfx("hit", 0.4)
        if b.hp > 0:
            return
        self.boss = None
        self.stats["bosses"] += 1
        self.credit(owner, 5000 * self.mult, b.x, b.y)
        self.popup(b.x, b.y - 30, "MOTHERSHIP DOWN", (255, 240, 120))
        for _ in range(5):
            self.sparks(b.x + self.rng.uniform(-30, 30), b.y + self.rng.uniform(-20, 20), 22, (255, 140, 220), 260, 1.2)
        self.sparks(b.x, b.y, 14, (255, 255, 255), 320, 1.2, "line")
        self.sfx("boss_die")
        self.drop(b.x - 24, b.y)
        self.drop(b.x + 24, b.y)
        self.drop(b.x, b.y + 20, "life")
        self.ebullets.clear()

    def upd_enemies(self, dt):
        alive = self.alive_players()
        for u in list(self.ufos):
            u.t += dt
            u.x += u.vx * dt
            u.y = (u.base_y + math.sin(u.t * (1.6 if u.big else 2.6)) * (38 if u.big else 55)) % H
            if u.flash > 0:
                u.flash -= dt
            if u.x < -40 or u.x > W + 40:
                self.ufos.remove(u)
                continue
            u.cool -= dt
            if u.cool <= 0 and alive and 0 < u.x < W:
                u.cool = (1.5 if u.big else 1.05) * self.rng.uniform(0.8, 1.2) / DIFF[self.diff]["ufo"] ** 0.3
                if u.big:
                    a = self.rng.uniform(0, TAU)
                else:
                    tgt = min(alive, key=lambda q: math.hypot(*wdelta(q.x, q.y, u.x, u.y)))
                    dx, dy = wdelta(tgt.x, tgt.y, u.x, u.y)
                    err = max(0.06, 0.6 - 0.04 * self.wave)
                    a = math.atan2(dy, dx) + self.rng.uniform(-err, err)
                bs = min(340, 230 + self.wave * 3)
                self.ebullets.append(Bullet(u.x, u.y, math.cos(a) * bs, math.sin(a) * bs, 1.9, -1, 1, 0, 3.5))
                self.sfx("ufo_shot", 0.5)
        b = self.boss
        if b:
            b.t += dt
            if b.flash > 0:
                b.flash -= dt
            if b.enter:
                b.y += 90 * dt
                if b.y > 200:
                    b.enter = False
            else:
                frac = b.hp / b.mhp
                sp = 1.0 + (1 - frac) * 0.9
                b.x = W / 2 + math.sin(b.t * 0.45 * sp) * (W * 0.38)
                b.y = 215 + math.sin(b.t * 0.8 * sp) * 45
                b.cool -= dt
                if b.cool <= 0 and alive:
                    b.cool = 1.7 - 0.7 * (1 - frac)
                    tgt = min(alive, key=lambda q: math.hypot(*wdelta(q.x, q.y, b.x, b.y)))
                    dx, dy = wdelta(tgt.x, tgt.y, b.x, b.y)
                    a0 = math.atan2(dy, dx)
                    for o in (-0.22, 0.0, 0.22):
                        self.ebullets.append(Bullet(b.x, b.y, math.cos(a0 + o) * 250, math.sin(a0 + o) * 250, 2.2, -1, 1, 0, 4))
                    self.sfx("ufo_shot", 0.6)
                if frac < 0.6:
                    b.ring -= dt
                    if b.ring <= 0:
                        b.ring = 3.6
                        for k in range(10):
                            a = k * TAU / 10 + b.t
                            self.ebullets.append(Bullet(b.x, b.y, math.cos(a) * 170, math.sin(a) * 170, 2.6, -1, 1, 0, 4))
                        if len(self.rocks) < 8:
                            self.add_rock(b.x, b.y, 0, "rock", 1.4)
                            self.add_rock(b.x, b.y, 0, "rock", 1.4)
                        self.sfx("ring")

    # ------------------------------------------------------------------ bullets / blasts / pickups / fx
    def upd_bullets(self, dt):
        for b in list(self.bullets):
            b.x = (b.x + b.vx * dt) % W
            b.y = (b.y + b.vy * dt) % H
            b.life -= dt
            if b.life <= 0:
                self.bullets.remove(b)
                continue
            used = False
            for r in self.rocks:
                if r is b.hit:
                    continue
                if math.hypot(*wdelta(r.x, r.y, b.x, b.y)) < r.r + b.r:
                    self.hit_rock(r, b.dmg, b.owner)
                    if b.pierce > 0:
                        b.pierce -= 1
                        b.hit = r
                    else:
                        used = True
                    break
            if not used:
                for u in self.ufos:
                    if math.hypot(*wdelta(u.x, u.y, b.x, b.y)) < u.r + b.r:
                        self.hit_ufo(u, b.dmg, b.owner)
                        used = True
                        break
            bs = self.boss
            if not used and bs and not bs.enter and math.hypot(*wdelta(bs.x, bs.y, b.x, b.y)) < bs.r + b.r:
                self.hit_boss(bs, b.dmg, b.owner)
                used = True
            if used and b in self.bullets:
                self.bullets.remove(b)
        for e in list(self.ebullets):
            e.x = (e.x + e.vx * dt) % W
            e.y = (e.y + e.vy * dt) % H
            e.life -= dt
            if e.life <= 0:
                self.ebullets.remove(e)

    def upd_blasts(self, dt):
        for bl in list(self.blasts):
            bl.r += bl.speed * dt
            nuke = bl.kind == "nuke"
            for r in list(self.rocks):
                if id(r) in bl.done:
                    continue
                if math.hypot(*wdelta(r.x, r.y, bl.x, bl.y)) < bl.r + r.r:
                    bl.done.add(id(r))
                    self.destroy_rock(r, bl.owner, False if nuke else True)
            for u in list(self.ufos):
                if id(u) not in bl.done and math.hypot(*wdelta(u.x, u.y, bl.x, bl.y)) < bl.r + u.r:
                    bl.done.add(id(u))
                    self.hit_ufo(u, 99 if nuke else 1.0, bl.owner)
            b = self.boss
            if b and id(b) not in bl.done and math.hypot(*wdelta(b.x, b.y, bl.x, bl.y)) < bl.r + b.r:
                bl.done.add(id(b))
                if nuke:
                    self.hit_boss(b, 22, bl.owner)
            if nuke:
                for e in list(self.ebullets):
                    if math.hypot(*wdelta(e.x, e.y, bl.x, bl.y)) < bl.r:
                        self.ebullets.remove(e)
            if bl.r >= bl.maxr:
                self.blasts.remove(bl)

    def upd_pickups(self, dt):
        for it in list(self.pickups):
            it.t += dt
            it.life -= dt
            if it.life <= 0:
                self.pickups.remove(it)
                continue
            for p in self.players:
                if not p.alive:
                    continue
                dx, dy = wdelta(p.x, p.y, it.x, it.y)
                d = math.hypot(dx, dy)
                reach = 55 + 45 * p.n("magnet")
                if p.n("magnet") and d < reach and d > 1:
                    it.vx += dx / d * 520 * dt
                    it.vy += dy / d * 520 * dt
                if d < 24:
                    self.collect(p, it)
                    break
            else:
                it.x = (it.x + it.vx * dt) % W
                it.y = (it.y + it.vy * dt) % H
                continue
            if it in self.pickups:
                it.x = (it.x + it.vx * dt) % W
                it.y = (it.y + it.vy * dt) % H

    def collect(self, p, it):
        if it in self.pickups:
            self.pickups.remove(it)
        k = it.kind
        label = POWERUPS[k][0]
        if k == "shield":
            p.t_shield = max(p.t_shield, POWERUPS[k][2] + 3 * p.n("shield"))
        elif k == "rapid":
            p.t_rapid = max(p.t_rapid, POWERUPS[k][2])
        elif k == "spread":
            p.t_spread = max(p.t_spread, POWERUPS[k][2])
        elif k == "laser":
            p.t_laser = max(p.t_laser, POWERUPS[k][2])
        elif k == "drone":
            p.t_drone = max(p.t_drone, POWERUPS[k][2])
        elif k == "nuke":
            if p.bombs < p.bomb_max():
                p.bombs += 1
            else:
                p.score += 500
                label = "NUKE  +500"
        elif k == "life":
            self.reserve += 1
        self.popup(p.x, p.y - 20, label, (255, 255, 255))
        self.sfx("pickup")

    def upd_fx(self, dt):
        for pt in list(self.parts):
            pt.life -= dt
            if pt.life <= 0:
                self.parts.remove(pt)
                continue
            pt.x = (pt.x + pt.vx * dt) % W
            pt.y = (pt.y + pt.vy * dt) % H
            pt.vx *= 1 - 0.8 * dt
            pt.vy *= 1 - 0.8 * dt
        for q in list(self.popups):
            q[1] -= 22 * dt
            q[3] -= dt
            if q[3] <= 0:
                self.popups.remove(q)

    # ------------------------------------------------------------------ CPU wingman
    def ai_input(self, p, dt):
        inp = dict(rot=0.0, thrust=False, brake=False, fire=False, bombp=False, warpp=False)
        if not p.alive:
            return inp
        st = p.ai
        st["t"] += dt
        st["err_t"] -= dt
        if st["err_t"] <= 0:                      # a wingman that is good, not perfect
            st["err_t"] = self.rng.uniform(0.2, 0.5)
            st["err"] = self.rng.uniform(-0.2, 0.2)
        st["bomb"] = max(0.0, st["bomb"] - dt)
        shielded = p.inv > 0 or p.t_shield > 0
        hz = []

        def consider(o, r):
            dx, dy = wdelta(o.x, o.y, p.x, p.y)
            ovx, ovy = getattr(o, "vx", 0.0) - p.vx, getattr(o, "vy", 0.0) - p.vy
            v2 = ovx * ovx + ovy * ovy
            t = 0.0
            if v2 > 1:
                t = max(0.0, min(1.6, -(dx * ovx + dy * ovy) / v2))
            cx, cy = dx + ovx * t, dy + ovy * t
            gap = math.hypot(cx, cy) - r - 20
            d = math.hypot(dx, dy)
            if gap < 6 and (t < 0.95 or d < r + 45):
                hz.append((t, d - r, dx, dy, ovx, ovy, cx, cy))
        if not shielded:
            for r in self.rocks:
                consider(r, r.r)
            for u in self.ufos:
                consider(u, u.r + 6)
            for e in self.ebullets:
                consider(e, 4)
            if self.boss:
                consider(self.boss, self.boss.r)
        heading = None
        if hz:
            t, gap, dx, dy, ovx, ovy, cx, cy = min(hz, key=lambda h: h[0] + h[1] / 400.0)
            v = math.hypot(ovx, ovy)
            if v > 30:
                px, py = -ovy / v, ovx / v
                if px * -cx + py * -cy < 0:
                    px, py = -px, -py
                heading = math.atan2(py, px)
            else:
                heading = math.atan2(-dy, -dx)
            if t < 0.2 and gap < 14 and p.warp_cd <= 0:
                inp["warpp"] = True
            elif t < 0.25 and gap < 22 and p.bombs > 1 and st["bomb"] <= 0:
                inp["bombp"] = True
                st["bomb"] = 2.0
        # pick a target
        best, bd = None, 1e9
        objs = [(r, r.r) for r in self.rocks] + [(u, u.r) for u in self.ufos]
        if self.boss and not self.boss.enter:
            objs.append((self.boss, self.boss.r))
        for o, r in objs:
            d = math.hypot(*wdelta(o.x, o.y, p.x, p.y))
            score = d - (160 if isinstance(o, (UFO, Boss)) else 0) - (30 if getattr(o, "kind", "") == "gold" else 0)
            if score < bd:
                best, bd = (o, r, d), score
        aim = None
        if best:
            o, r, d = best
            tvx, tvy = getattr(o, "vx", 0.0) - p.vx * 0.5, getattr(o, "vy", 0.0) - p.vy * 0.5
            dx, dy = wdelta(o.x, o.y, p.x, p.y)
            tt = d / BULLET_SPEED
            for _ in range(2):
                tt = math.hypot(dx + tvx * tt, dy + tvy * tt) / BULLET_SPEED
            aim = math.atan2(dy + tvy * tt, dx + tvx * tt) + st["err"]
            tol = math.atan2(r + 5, max(d, 1.0)) + 0.05
            reach = BULLET_SPEED * 0.78 * (1 + 0.12 * p.n("power")) * 0.9
            if p.t_laser > 0:
                reach = 560
            if heading is None and d > reach * 0.9 and p.speed < 120:
                heading_move = aim
            else:
                heading_move = None
        else:
            heading_move = None
        # pickups
        if heading is None:
            near = None
            for it in self.pickups:
                d = math.hypot(*wdelta(it.x, it.y, p.x, p.y))
                if d < 300 and (near is None or d < near[0]):
                    near = (d, it)
            if near:
                dx, dy = wdelta(near[1].x, near[1].y, p.x, p.y)
                heading_move = math.atan2(dy, dx)
        turn_to = heading if heading is not None else (heading_move if heading_move is not None else aim)
        if turn_to is not None:
            diff = angdiff(turn_to, p.ang)
            inp["rot"] = max(-0.72, min(0.72, diff * 4))
            if heading is not None:
                inp["thrust"] = abs(diff) < 0.8
            elif heading_move is not None:
                inp["thrust"] = abs(diff) < 0.5 and p.speed < 170
        if heading is None and best and aim is not None:
            o, r, d = best
            if abs(angdiff(aim, p.ang)) < math.atan2(r + 5, max(d, 1.0)) + 0.05 and d < BULLET_SPEED * 0.72 + (200 if p.t_laser > 0 else 0):
                inp["fire"] = True
        elif heading is not None and best and aim is not None:
            o, r, d = best
            if abs(angdiff(aim, p.ang)) < math.atan2(r + 5, max(d, 1.0)) + 0.05:
                inp["fire"] = True
        if p.speed > 150 and not inp["thrust"]:
            inp["brake"] = True
        # bomb when swamped
        if st["bomb"] <= 0 and p.bombs > 0:
            crowd = sum(1 for r in self.rocks if math.hypot(*wdelta(r.x, r.y, p.x, p.y)) < 230)
            bossnear = self.boss is not None and not self.boss.enter and self.boss.hp / self.boss.mhp < 0.35
            if crowd >= 11 or (bossnear and p.bombs >= 1):
                inp["bombp"] = True
                st["bomb"] = 3.0
        return inp
