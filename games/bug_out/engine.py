"""BUG OUT! simulation: players, physics, camera, spawning, items, the stage state machine. No drawing in here."""
import math
import random

import bosses
import hazards
import enemies
import levelgen
import weapons
from defs import *
from enemies import Enemy

GRAV = 2000.0
JUMP_V = -720.0
RUN = 215.0
PW = 8                       # player half width
PH = 34


class Player:
    COLORS = [(70, 170, 255), (255, 120, 70)]

    def __init__(self, i):
        self.i = i
        self.suit = i
        self.reset_run()

    def reset_run(self, weapon="R"):
        self.weapon, self.wl = weapon, 1
        self.perks = {}
        self.score = 0
        self.kills = 0
        self.maxarmor = 2
        self.armor = 2
        self.alive = False
        self.out = True
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.face = 1
        self.aim = (1, 0)
        self.ground = False
        self.prone = False
        self.rolling = False
        self.cool = 0.0
        self.inv = 0.0
        self.barrier = 0.0
        self.rapid = 0.0
        self.flash = 0.0
        self.coyote = 0.0
        self.jbuf = 0.0
        self.airjumps = 0
        self.drop = 0.0
        self.rider = None
        self.wall = 0
        self.respawn_t = 0.0
        self.step = 0.0
        self.last_ground_t = 0.0
        self.fire_anim = 0.0
        self.kill_ctr = 0
        self.death_weapon = None

    @property
    def cy(self):
        return self.y - (14 if self.prone else 24)

    def hurtbox(self):
        h = 16 if self.prone else PH - 8
        return (self.x - 7, self.y - h - (0 if self.prone else 3), 14, h)


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max", "col", "size", "grav", "kind")

    def __init__(self, x, y, vx, vy, life, col, size=3, grav=0.0, kind="sq"):
        self.x, self.y, self.vx, self.vy, self.life, self.max = x, y, vx, vy, life, life
        self.col, self.size, self.grav, self.kind = col, size, grav, kind


class Item:
    def __init__(self, kind, x, y):
        self.kind, self.x, self.y = kind, x, y
        self.vx = random.uniform(-40, 40)
        self.vy = -380.0
        self.t = 0.0
        self.life = 14.0
        self.stored_level = 0
        self.source = None
        self.separated = False
        self.ground = False
        self.wall = 0
        self.rider = None
        self.w, self.h = 22, 18


class Run:
    """Everything that survives between stages."""

    def __init__(self, n, diff, start_weapon, seed=None):
        self.n = n
        self.diff = diff
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        self.players = [Player(0), Player(1)]
        self.lives = 3
        self.stage = 1
        self.score = 0
        self.next_life = 20000
        self.boss_history = {}
        self.recent = []
        self.bosses_killed = 0
        self.deepest = 1
        for i, p in enumerate(self.players):
            p.reset_run(start_weapon)
            p.maxarmor = p.armor = DIFF_ARMOR[diff]
            p.out = i >= n

    def boss_for(self, biome):
        pool = BIOMES[biome]["bosses"]
        seen = self.boss_history.get(biome, [])
        available = [k for k in pool if k not in seen]
        if not available:
            available = [k for k in pool if k != seen[-1]] or pool
        fresh = [k for k in available if k not in self.recent]
        return self.rng.choice(fresh) if fresh else min(available,key=self.recent.index)

    def encounter(self, biome, boss):
        seen = self.boss_history.setdefault(biome, [])
        if set(seen) >= set(BIOMES[biome]["bosses"]):
            seen.clear()
        if boss not in seen:
            seen.append(boss)
        if boss in self.recent:
            self.recent.remove(boss)
        self.recent.append(boss)

    def route_options(self, last_biome):
        """Two or three biomes to choose from for the next stage, with what to expect."""
        nxt = self.stage + 1
        if nxt % 12 == 0:
            return [("core", "overmind", "run")]
        pool = [b for b in ROUTE_BIOMES if b != last_biome]
        self.rng.shuffle(pool)
        out = []
        for b in pool:
            out.append((b, self.boss_for(b), "climb" if self.rng.random() < .4 else "run"))
            if len(out) == 3:
                break
        if len(out) >= 2 and len({m for _, _, m in out}) == 1:
            b, bs, m = out[-1]
            out[-1] = (b, bs, "climb" if m == "run" else "run")
        return out

    def perk_choices(self, p, n=3):
        owned = p.perks
        opts = [k for k, v in PERKS.items() if owned.get(k, 0) < v[2]]
        self.rng.shuffle(opts)
        return opts[:n]


class Game:
    def __init__(self, run, biome, boss, audio=None, mode="run"):
        self.run = run
        self.audio = audio
        self.stage = run.stage
        self.biome, self.boss_kind = biome, boss
        self.scale = (1 + .11 * (self.stage - 1)) * DIFF_ENEMY[run.diff]
        self.mode = mode
        self.lv = levelgen.generate(self.stage, biome, boss, run.rng.randrange(1 << 30), run.diff, mode)
        self.vertical = self.lv.vertical
        self.weather = hazards.Weather(biome,run.seed,self.stage)
        self.players = run.players
        self.lifts = self.lv.lifts
        self.bullets, self.ebullets, self.enemies, self.items = [], [], [], []
        self.parts, self.floaters = [], []
        self.timers = {}                  # (tx,ty) -> [kind, t]
        self.tile_dirty = set()
        self.si = 0
        self.t = 0.0
        self.shake = 0.0
        self.state, self.st_t = "intro", 0.0
        self.boss = None
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.max_cam = (self.lv.w * TILE) - CW
        self.max_cam_y = max(0, self.lv.h * TILE - CH)
        self.over = False
        self.done = False
        self.kills = 0
        self.banner = None
        sx, sy = self.lv.start
        for i, p in enumerate(self.players):
            p.x, p.y = sx + i * 40, sy
            p.vx = p.vy = 0
            p.alive = not p.out
            p.armor = p.maxarmor
            p.inv = 1.5
            p.barrier = (4.0 + 2 * p.perks.get("ward", 0)) if p.perks.get("ward") else 0
            p.respawn_t = 0
            p.cool = 0
            p.rapid = 0
            p.rider = None
            p.ground = False
            p.face = 1
            p.aim = (1, 0)
        self.cam_y = self.max_cam_y if self.vertical else self.target_cam_y(snap=True)
        self.rise_y = self.lv.h * TILE + 400.0                     # surface of the rising liquid in climb stages (starts once you leave the ground)
        self.rise_on = False
        self.rise_speed = min(24, 8 + .9 * self.stage)
        self.sfx("stage")

    # ---- small helpers ----
    def sfx(self, name, vol=1.0):
        if self.audio:
            self.audio.play(name, vol)

    def alive_players(self):
        return [p for p in self.players if p.alive]

    def nearest(self, x, y):
        best, bd = None, 1e18
        for p in self.players:
            if p.alive:
                d = (p.x - x) ** 2 + (p.cy - y) ** 2
                if d < bd:
                    best, bd = p, d
        return best

    def nearest_enemy(self, x, y, rng):
        best, bd = None, rng * rng
        for e in self.enemies:
            if e.dead or e.invuln or not (self.cam_x - 20 < e.x < self.cam_x + CW + 20):
                continue
            d = (e.x - x) ** 2 + (e.cy - y) ** 2
            if d < bd:
                best, bd = e, d
        if self.boss and self.boss.alive:
            for (zx, zy, zw, zh, tag) in self.boss.zones():
                d = (zx + zw / 2 - x) ** 2 + (zy + zh / 2 - y) ** 2
                if d < bd and self.boss.vulnerable(tag):
                    bd = d

                    class _T:
                        pass
                    t = _T()
                    t.x, t.cy = zx + zw / 2, zy + zh / 2
                    best = t
        return best

    def ebullet(self, x, y, vx, vy, kind="bolt", grav=0.0, dmg=1, r=5, life=5.0):
        b = weapons.Bullet(x, y, vx, vy, dmg, life, -1, kind, (255, 120, 80), r)
        b.grav = grav
        self.ebullets.append(b)
        return b

    def spark(self, x, y, col, n=4):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(40, 160)
            self.parts.append(Particle(x, y, math.cos(a) * s, math.sin(a) * s, random.uniform(.15, .4), col, 2))

    def boom(self, x, y, size=1.0, col=(255, 200, 80)):
        n = int(10 * size) + 4
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(40, 260) * size ** .5
            c = random.choice((col, (255, 255, 220), (255, 110, 50)))
            self.parts.append(Particle(x, y, math.cos(a) * s, math.sin(a) * s - 40, random.uniform(.3, .8), c, random.choice((3, 4, 5)), 200))
        self.parts.append(Particle(x, y, 0, 0, .3, (255, 255, 230), int(14 * size) + 6, 0, "ring"))
        self.sfx("boom_s" if size < 1.6 else "boom", .8)

    def float_text(self, x, y, s, col=(255, 255, 255)):
        self.floaters.append([x, y, s, col, 1.0])

    def onscreen(self, x, y, m=0):
        return self.cam_x - m < x < self.cam_x + CW + m and self.cam_y - m < y < self.cam_y + CH + m

    # ---- physics shared by players, ground enemies and items ----
    def phys_move(self, o, dt, hw, h, drop=False):
        lv = self.lv
        if o.rider is not None:
            L = o.rider
            o.x += L.dx
            o.y = L.y
        nx = o.x + o.vx * dt
        r0, r1 = int((o.y - h + 2) // TILE), int((o.y - 2) // TILE)
        o.wall = 0
        if o.vx > 0:
            tx = int((nx + hw) // TILE)
            for r in range(r0, r1 + 1):
                if lv.tile(tx, r) == SOLID:
                    nx = tx * TILE - hw - .01
                    o.wall = 1
                    break
        elif o.vx < 0:
            tx = int((nx - hw) // TILE)
            for r in range(r0, r1 + 1):
                if lv.tile(tx, r) == SOLID:
                    nx = (tx + 1) * TILE + hw + .01
                    o.wall = -1
                    break
        o.x = nx
        y0 = o.y
        ny = y0 + o.vy * dt
        o.ground = False
        o.rider = None
        x0, x1 = int((o.x - hw + 1) // TILE), int((o.x + hw - 1) // TILE)
        if o.vy >= 0:
            landed = False
            for r in range(int(y0 // TILE), int(ny // TILE) + 1):
                top = r * TILE
                if top < y0 - .01 or top > ny + .001:
                    continue
                for tx in range(x0, x1 + 1):
                    t = lv.tile(tx, r)
                    if t == SOLID or (t in ONEWAYS and not drop):
                        ny, landed = top, True
                        if t in (BRIDGE, CRUMBLE) and (tx, r) not in self.timers:
                            self.timers[(tx, r)] = [t, 0.0]
                        break
                if landed:
                    break
            if not landed:
                for L in self.lifts:
                    if L.x - hw < o.x < L.x + L.w + hw and y0 <= L.py + 4 and ny >= L.y - .5 and not drop:
                        ny, landed = L.y, True
                        o.rider = L
                        break
            if landed:
                o.vy = 0.0
                o.ground = True
        else:
            hr = int((ny - h) // TILE)
            for tx in range(x0, x1 + 1):
                if lv.tile(tx, hr) == SOLID:
                    ny = (hr + 1) * TILE + h
                    o.vy = 0.0
                    break
        o.y = ny

    # ---- spawning ----
    def spawn_due(self):
        sp = self.lv.spawns
        if self.vertical:                       # climbs: things come into play as the top edge of the screen reaches them
            while self.si < len(sp) and sp[self.si][2] >= self.cam_y - 70:
                kind, x, y, extra = sp[self.si]
                self.si += 1
                if kind in ("flyer", "carrier"):
                    e = Enemy(kind, self.cam_x + random.choice((-30, CW + 30)), y, extra, self.scale)
                    e.base_y = y
                else:
                    e = Enemy(kind, x, y, extra, self.scale)
                self.enemies.append(e)
            return
        edge = self.cam_x + CW + 40
        while self.si < len(sp) and sp[self.si][1] <= edge:
            kind, x, y, extra = sp[self.si]
            self.si += 1
            if kind == "flyer" or kind == "carrier":
                e = Enemy(kind, self.cam_x + CW + 30, y, extra, self.scale)
                e.base_y = y
            else:
                e = Enemy(kind, x, y, extra, self.scale)
            self.enemies.append(e)

    def drop_item(self, kind, x, y):
        self.items.append(Item(kind, x, y))

    def kill_enemy(self, e, killer=None):
        e.dead = True
        pts = int(e.score)
        if killer is not None:
            killer.score += pts
            killer.kills += 1
            killer.kill_ctr += 1
            self.add_score(pts)
            if killer.perks.get("medic") and killer.kill_ctr >= 30:
                killer.kill_ctr = 0
                killer.armor = min(killer.maxarmor, killer.armor + 1)
                self.float_text(killer.x, killer.y - 50, "+ARMOR", (120, 255, 140))
        self.kills += 1
        self.boom(e.x, e.cy, 1.5 if e.kind in ("brute", "nest") else .8, (255, 200, 90))
        if hasattr(e, "parent"):
            e.parent.kids = max(0, e.parent.kids - 1)
        if e.kind in ("carrier", "pillbox"):
            self.drop_item(e.drop or random.choice(DROP_WEAPONS), e.x, e.cy)
            self.sfx("capsule")
        elif e.kind != "gnat":
            luck = 1 + .6 * (killer.perks.get("scav", 0) if killer else 0)
            if random.random() < .045 * luck:
                self.drop_item(random.choice(DROP_WEAPONS + "W+"), e.x, e.cy)

    def add_score(self, pts):
        run = self.run
        run.score += pts
        if run.score >= run.next_life:
            run.next_life += 20000
            run.lives += 1
            self.sfx("oneup")
            self.banner = ("1UP", 1.4)

    def damage_enemy(self, e, dmg, owner=None):
        if e.invuln or e.dead:
            return False
        e.hp -= dmg
        e.hurt = .07
        if e.hp <= 0:
            self.kill_enemy(e, self.players[owner] if owner is not None and owner >= 0 else None)
        else:
            self.sfx("hit", .4)
        return True

    # ---- players ----
    def hurt_player(self, p, pit=False):
        if not p.alive or (not pit and (p.inv > 0 or p.barrier > 0)):
            return
        if not pit:
            p.armor -= 1
        if pit or p.armor <= 0:
            self.kill_player(p)
        else:
            p.inv = 1.4
            p.flash = .3
            p.vy = -300
            p.ground = False
            self.sfx("hurt")
            self.shake = .15

    def kill_player(self, p):
        p.alive = False
        p.respawn_t = 1.6
        self.boom(p.x, p.cy, 1.2, Player.COLORS[p.i])
        self.sfx("death")
        self.shake = .3
        if not p.perks.get("memory"):
            p.weapon, p.wl = "R", 1
        elif p.wl > 1:
            p.wl -= 1
        if self.run.lives > 0:
            self.run.lives -= 1
        else:
            p.out = True

    def respawn(self, p):
        if self.vertical:
            lv = self.lv
            r0 = int(self.cam_y // TILE) + 2
            sp = [s for s in levelgen.stands(lv, 2, lv.w - 2, r0, r0 + 11)]
            if self.rise_on:                      # never respawn in the flood
                dry = [s for s in sp if s[1] * TILE < self.rise_y - 70]
                if not dry:
                    top = int(self.rise_y // TILE)
                    dry = [s for s in levelgen.stands(lv, 2, lv.w - 2, max(2, top - 16), top - 2)
                           if s[1] * TILE < self.rise_y - 70]
                sp = dry
            if sp:
                sp.sort(key=lambda s: s[1])
                x, r, t = random.choice(sp[:8])
                p.x, p.y = x * TILE + 16, r * TILE
                if p.y < self.cam_y + 60:         # landed above the view: bring the camera along
                    self.cam_y = max(0.0, p.y - CH * .6)
            else:
                p.x, p.y = CW / 2, self.cam_y + 40
            p.vx = p.vy = 0
            p.alive = True
            p.armor = p.maxarmor
            p.inv = 2.6
            p.flash = 0
            p.rider = None
            self.sfx("respawn")
            return
        x = self.cam_x + 150
        lv = self.lv
        col = int(x // TILE)
        for k in range(0, 24):
            c = col + k
            r = lv.floor_row(min(lv.w - 1, c))
            if r is not None and all(lv.tile(c, rr) != SPIKE for rr in range(r - 1, r)) and lv.tile(c, r) == SOLID or (r is not None and lv.tile(c, r) == ONEWAY):
                col = c
                break
        p.x, p.y = col * TILE + 16, self.cam_y - 30
        p.vx = p.vy = 0
        p.alive = True
        p.armor = p.maxarmor
        p.inv = 2.6
        p.flash = 0
        p.rider = None
        self.sfx("respawn")

    def try_join(self, i):
        p = self.players[i]
        if self.run.n < 2 and i == 1 and p.out:
            self.run.n = 2
            p.out = False
            p.maxarmor = p.armor = DIFF_ARMOR[self.run.diff]
            self.respawn(p)
            p.score = 0
            return True
        return False

    def give_item(self, p, it):
        k = it.kind
        if k in WEAPONS:
            if p.weapon == k:
                p.wl = max(p.wl,it.stored_level) if it.stored_level else min(3,p.wl+1)
            else:
                old = Item(p.weapon,p.x,p.y-12)
                old.stored_level,old.source = p.wl,p
                # Prefer a landing behind the player, then try the other side.
                old.vx = -p.face*104
                for offset in (-p.face*48,p.face*48,-p.face*30,p.face*30):
                    target = p.x+offset
                    row = int(p.y//TILE)
                    if self.cam_x+15<=target<=self.cam_x+CW-15 and any(
                            self.lv.tile(int(target//TILE),r) in STANDS for r in range(row,row+3)):
                        old.vx = offset*2
                        break
                old.vy = -300
                old.life = 10.
                self.items.append(old)
                p.weapon, p.wl = k, it.stored_level or 1
            self.float_text(p.x, p.y - 56, WEAPONS[k]["name"] + (" L%d" % p.wl if p.wl > 1 else ""), WEAPONS[k]["cap"])
        elif k == "+":
            if p.armor < p.maxarmor:
                p.armor += 1
                self.float_text(p.x, p.y - 56, "+ARMOR", (120, 255, 140))
            else:
                p.score += 500
                self.add_score(500)
        elif k == "W":
            p.barrier = 7.0 + 3 * p.perks.get("ward", 0)
            self.float_text(p.x, p.y - 56, "BARRIER", (130, 220, 255))
        elif k == "U":
            self.run.lives += 1
            self.float_text(p.x, p.y - 56, "1UP", (255, 255, 120))
        self.sfx("pickup")

    def update_player(self, p, inp, dt):
        if not p.alive:
            if not p.out and self.state in ("play", "boss", "warn"):
                p.respawn_t -= dt
                if p.respawn_t <= 0:
                    self.respawn(p)
            elif p.out and p.i < self.run.n and self.run.lives > 0 and self.state in ("play", "boss", "warn"):
                p.out = False
                p.respawn_t = .4
            return
        perks = p.perks
        p.inv = max(0, p.inv - dt)
        p.barrier = max(0, p.barrier - dt)
        p.rapid = max(0, p.rapid - dt)
        p.flash = max(0, p.flash - dt)
        p.cool = max(0, p.cool - dt)
        p.drop = max(0, p.drop - dt)
        p.coyote = max(0, p.coyote - dt)
        p.jbuf = max(0, p.jbuf - dt)
        frozen = self.state in ("intro", "clear")
        if frozen:
            inp = dict(mx=0, my=0, fire=False, jump=False, jumpp=False, lock=False)
        mx, my, lock = inp["mx"], inp["my"], inp["lock"]
        spd = RUN * (1 + .12 * perks.get("boots", 0))
        # stance
        prone = p.ground and my > 0 and mx == 0
        if prone and not p.prone:
            p.prone = True
        elif not prone and p.prone:
            if not self.solid_above(p, PH):
                p.prone = False
        if mx:
            p.face = 1 if mx > 0 else -1
        # aim
        if p.prone:
            p.aim = (p.face, 0)
        elif my < 0:
            p.aim = (0, -1) if mx == 0 else (p.face * .7071, -.7071)
        elif my > 0:
            p.aim = (0, 1) if mx == 0 else (p.face * .7071, .7071)
        else:
            p.aim = (p.face, 0)
        # horizontal
        move = 0 if (lock or p.prone) else mx
        if p.ground:
            p.vx = move * spd
        else:
            p.vx = move * spd if move else p.vx * (1 - min(1, 7 * dt))
        # jump
        if inp["jumpp"]:
            if p.prone and my > 0 and (self.on_oneway(p) or p.rider):
                p.drop = .3
                p.ground = False
                p.y += 2
                p.prone = False
            else:
                p.jbuf = .11
        if p.ground:
            p.coyote = .09
            p.airjumps = 1 if perks.get("djump") else 0
            p.rolling = False
        if p.jbuf > 0 and not p.prone:
            if p.coyote > 0:
                p.vy = JUMP_V
                p.ground = False
                p.rider = None
                p.coyote = p.jbuf = 0
                p.rolling = True
                self.sfx("jump", .5)
            elif p.airjumps > 0 and inp["jumpp"]:
                p.airjumps -= 1
                p.vy = JUMP_V * .92
                p.jbuf = 0
                p.rolling = True
                self.spark(p.x, p.y, (200, 230, 255), 6)
                self.sfx("jump", .5)
        if not inp["jump"] and p.vy < -260 and p.rolling:
            p.vy = -260
        p.vy = min(900, p.vy + GRAV * dt)
        wind = self.weather.push(p,lock)
        p.vx += wind
        self.phys_move(p, dt, PW, 18 if p.prone else PH, p.drop > 0)
        p.vx -= wind
        if p.ground:
            p.rolling = False
        p.step += abs(p.vx) * dt / 22
        # keep inside the scrolling screen
        if p.x < self.cam_x + 12:
            p.x = self.cam_x + 12
            if p.vx < 0:
                p.vx = 0
        lim = self.cam_x + CW - 12
        if self.boss and self.boss.alive and self.boss.right_limit:
            lim = min(lim, self.boss.right_limit)
        if p.x > lim:
            p.x = lim
        # fire
        p.fire_anim = max(0, p.fire_anim - dt)
        if inp["fire"] and p.cool <= 0 and not frozen:
            snd = weapons.fire(self, p)
            p.cool = weapons.cooldown(p)
            p.fire_anim = .12
            self.sfx(snd, .5)
        # hazards
        if self.vertical:
            if p.y - PH < self.cam_y + 6:                     # can't climb off the top of the screen
                p.y = self.cam_y + 6 + PH
                p.vy = max(0, p.vy)
            if p.y > self.rise_y + 6 or p.y > self.cam_y + CH + 200:  # caught by the rising liquid
                self.spark(p.x, self.rise_y, BIOMES[self.biome]["liq"][0], 10)
                self.sfx("splash")
                self.hurt_player(p, pit=True)
                return
        elif p.y > self.lv.liquid_row * TILE + 8:
            self.spark(p.x, self.lv.liquid_row * TILE, BIOMES[self.biome]["liq"][0], 10)
            self.sfx("splash")
            self.hurt_player(p, pit=True)
            return
        hb = p.hurtbox()
        cx0, cx1 = int(hb[0] // TILE), int((hb[0] + hb[2]) // TILE)
        cy0, cy1 = int(hb[1] // TILE), int((hb[1] + hb[3]) // TILE)
        for tx in range(cx0, cx1 + 1):
            for ty in range(cy0, cy1 + 1):
                if self.lv.tile(tx, ty) == SPIKE:
                    self.hurt_player(p)

    def solid_above(self, p, h):
        for dx in (-PW + 1, PW - 1):
            for yy in (p.y - h + 2, p.y - h // 2):
                if self.lv.tile(int((p.x + dx) // TILE), int(yy // TILE)) == SOLID:
                    return True
        return False

    def on_oneway(self, p):
        r = int((p.y + 2) // TILE)
        return self.lv.tile(int(p.x // TILE), r) in ONEWAYS

    # ---- camera ----
    def target_cam_y(self, snap=False):
        al = self.alive_players() or [p for p in self.players if not p.out]
        if self.state in ("boss", "warn", "clear") and self.cam_x >= self.max_cam - 2:
            return 40.0
        if self.vertical:
            return self.cam_y
        if not al:
            return self.cam_y
        ys = [p.y for p in al]
        ty = sum(ys) / len(ys) - CH * .62
        return clamp(ty, 0, self.max_cam_y)

    def update_camera(self, dt):
        al = self.alive_players()
        if self.vertical and al and self.state in ("play", "intro"):
            lead = min(p.y for p in al)
            trail = max(p.y for p in al)
            need = trail - CH + 90                                    # the partner stays on screen, even when they fall
            want = max(lead - CH * .55, need, 0)                      # the leader sets the pace upward
            if want < self.cam_y:
                self.cam_y = max(want, self.cam_y - 340 * dt)
            elif need > self.cam_y:
                self.cam_y = min(need, self.cam_y + 1100 * dt)
            self.cam_y = clamp(self.cam_y, 0, self.max_cam_y)
            return
        if al and self.state in ("play", "intro"):
            lead = max(p.x for p in al)
            trail = min(p.x for p in al)
            want = lead - CW * .42
            want = min(want, trail - 40)
            want = max(self.cam_x, want)
            self.cam_x = min(self.max_cam, min(want, self.cam_x + 340 * dt))
        elif self.state in ("warn", "boss", "clear"):
            self.cam_x = min(self.max_cam, self.cam_x + 300 * dt)
        ty = self.target_cam_y()
        self.cam_y += (ty - self.cam_y) * min(1, 5 * dt)

    # ---- tiles that change ----
    def update_tiles(self, dt):
        for key in list(self.timers):
            kind, t = self.timers[key]
            t += dt
            lim = .55 if kind == CRUMBLE else .3
            if t >= lim and kind != "gone":
                tx, ty = key
                self.lv.set(tx, ty, AIR)
                self.tile_dirty.add(key)
                self.spark(tx * TILE + 16, ty * TILE + 8, BIOMES[self.biome]["rock"][1], 6)
                self.sfx("crumble", .3)
                if kind == CRUMBLE:
                    self.timers[key] = ["gone", 0.0]
                else:
                    del self.timers[key]
                continue
            if kind == "gone":
                if t >= 3.2:
                    tx, ty = key
                    blocked = any(p.alive and abs(p.x - (tx * TILE + 16)) < 24 and abs(p.y - ty * TILE) < 40 for p in self.players)
                    if not blocked:
                        self.lv.set(tx, ty, CRUMBLE)
                        self.tile_dirty.add(key)
                        del self.timers[key]
                        continue
            self.timers[key][1] = t

    # ---- main step ----
    def update(self, dt, inputs):
        self.t += dt
        self.st_t += dt
        self.shake = max(0, self.shake - dt)
        if self.state == "intro":
            if self.st_t > 2.4:
                self.state, self.st_t = "play", 0
        for L in self.lifts:
            L.update(dt)
        if self.vertical and self.state == "play":
            if not self.rise_on:
                if any(p.alive and p.y < self.lv.h * TILE - 4 * TILE - 7 * TILE for p in self.players):
                    self.rise_on = True
                    self.rise_y = self.lv.h * TILE - 4 * TILE + 90.0
                    self.banner = ("THE FLOOD IS RISING", 2.0)
                    self.sfx("warning", .5)
            else:
                self.rise_y = max(self.rise_y - self.rise_speed * dt, 0.0)
        for i, p in enumerate(self.players):
            inp = inputs[i]
            if p.out and not p.alive and inp.get("firep") and self.try_join(i):
                continue
            self.update_player(p, inp, dt)
        self.update_camera(dt)
        if self.state == "play":
            self.spawn_due()
            if self.vertical:
                al = self.alive_players()
                if al and max(p.y for p in al) <= ARENA_ROW * TILE + 3:
                    self.state, self.st_t = "warn", 0
                    self.sfx("warning")
                    for x in range(self.lv.w):                     # lock the entrance behind you
                        if self.lv.tiles[ARENA_ROW][x] == ONEWAY:
                            self.lv.tiles[ARENA_ROW][x] = SOLID
                            self.tile_dirty.add((x, ARENA_ROW))
            elif self.cam_x >= self.max_cam - 1:
                al = self.alive_players()
                if al and min(p.x for p in al) > self.lv.arena_x0 * TILE - 10:
                    self.state, self.st_t = "warn", 0
                    self.sfx("warning")
        elif self.state == "warn":
            if self.st_t > 2.6:
                self.state, self.st_t = "boss", 0
                self.boss = bosses.make(self.boss_kind, self)
                self.boss_start = True
                self.run.encounter(self.biome,self.boss_kind)
        self.weather.update(self,dt)
        self.update_tiles(dt)
        self.update_enemies(dt)
        if self.boss:
            self.boss.update(self, dt)
            if self.state == "boss" and self.boss.dead:
                self.state, self.st_t = "clear", 0
                self.run.bosses_killed += 1
                self.ebullets.clear()
                for e in self.enemies:
                    if not e.dead:
                        self.boom(e.x, e.cy, .8)
                        e.dead = True
                self.sfx("boom")
        self.update_bullets(dt)
        self.update_items(dt)
        self.update_contacts()
        for pt in self.parts:
            pt.life -= dt
            pt.x += pt.vx * dt
            pt.y += pt.vy * dt
            pt.vy += pt.grav * dt
        self.parts = [p for p in self.parts if p.life > 0]
        for f in self.floaters:
            f[4] -= dt
            f[1] -= 30 * dt
        self.floaters = [f for f in self.floaters if f[4] > 0]
        if self.banner:
            self.banner = (self.banner[0], self.banner[1] - dt) if self.banner[1] > dt else None
        if self.state == "clear" and self.st_t < 3.0 and random.random() < .5 and self.boss:
            x, y, w, h = self.boss.rect()
            self.boom(x + random.random() * w, y + random.random() * h, 1.4)
        if self.state == "clear" and self.st_t > 4.2:
            self.done = True
        if all(p.out for p in self.players) and not self.done:
            self.over = True

    def update_enemies(self, dt):
        cx0, cx1 = self.cam_x - 60, self.cam_x + CW + 60
        for e in self.enemies:
            if e.dead:
                continue
            e.hurt = max(0, e.hurt - dt)
            if not e.awake:
                if cx0 < e.x < cx1 or e.kind in enemies.FLYING:
                    e.awake = True
                else:
                    continue
            enemies.THINK[e.kind](self, e, dt)
            if e.y > (self.cam_y + CH + 260 if self.vertical else self.lv.liquid_row * TILE + 40) or e.x < self.cam_x - 260:
                e.dead = True
                if hasattr(e, "parent"):
                    e.parent.kids = max(0, e.parent.kids - 1)
        self.enemies = [e for e in self.enemies if not e.dead]

    def update_bullets(self, dt):
        keep = []
        boss = self.boss if (self.boss and self.boss.alive) else None
        zones = boss.zones() if boss else []
        for b in self.bullets:
            if not weapons.step_bullet(self, b, dt):
                continue
            dead = False
            for e in self.enemies:
                if e.dead or not e.awake:
                    continue
                if abs(e.x - b.x) > e.w / 2 + 14 or abs(e.cy - b.y) > e.h / 2 + 14:
                    continue
                rx, ry, rw, rh = e.rect()
                rr = b.r * b.size
                if rx - rr < b.x < rx + rw + rr and ry - rr < b.y < ry + rh + rr:
                    if e.invuln:
                        if b.kind != "flame":
                            self.spark(b.x, b.y, (200, 200, 220), 3)
                            dead = True
                            break
                        continue
                    nxt = b.hit.get(id(e), -1)
                    if self.t < nxt:
                        continue
                    b.hit[id(e)] = self.t + (.12 if b.kind == "flame" else 99)
                    self.damage_enemy(e, b.dmg, b.owner)
                    if b.splash:
                        self.splash(b.x, b.y, b.splash, b.dmg * .5, b.owner, e)
                    if b.pierce > 0:
                        b.pierce -= 1
                    else:
                        dead = True
                        break
            if not dead and zones:
                for (zx, zy, zw, zh, tag) in zones:
                    rr = b.r * b.size
                    if zx - rr < b.x < zx + zw + rr and zy - rr < b.y < zy + zh + rr:
                        key = ("b", tag)
                        if self.t < b.hit.get(key, -1):
                            continue
                        b.hit[key] = self.t + (.12 if b.kind == "flame" else 99)
                        if boss.vulnerable(tag):
                            boss.hurt(self, tag, b.dmg, b.owner)
                        else:
                            self.spark(b.x, b.y, (200, 200, 220), 3)
                        if b.splash:
                            self.splash(b.x, b.y, b.splash, b.dmg * .5, b.owner, None)
                        if b.pierce > 0 and b.kind in ("laser", "flame"):
                            continue
                        dead = True
                        break
            if not dead:
                keep.append(b)
            elif b.kind == "missile":
                self.boom(b.x, b.y, .5, (190, 255, 140))
        self.bullets = keep
        ek = []
        for b in self.ebullets:
            b.life -= dt
            if b.grav:
                b.vy += b.grav * dt
            b.x += b.vx * dt
            b.y += b.vy * dt
            b.age += dt
            if b.life <= 0 or b.x < self.cam_x - 80 or b.x > self.cam_x + CW + 80 or b.y > self.cam_y + CH + 100 or b.y < self.cam_y - 160:
                continue
            if self.lv.tile(int(b.x // TILE), int(b.y // TILE)) == SOLID:
                self.spark(b.x, b.y, (255, 160, 100), 3)
                continue
            hit = False
            for p in self.players:
                if p.alive:
                    hx, hy, hw, hh = p.hurtbox()
                    if hx - b.r < b.x < hx + hw + b.r and hy - b.r < b.y < hy + hh + b.r:
                        if p.inv <= 0 and p.barrier <= 0:
                            self.hurt_player(p)
                        elif p.barrier > 0:
                            self.spark(b.x, b.y, (130, 220, 255), 5)
                        hit = True
                        break
            if not hit:
                ek.append(b)
        self.ebullets = ek

    def splash(self, x, y, rad, dmg, owner, skip):
        for e in self.enemies:
            if e is not skip and not e.dead and (e.x - x) ** 2 + (e.cy - y) ** 2 < (rad + e.w / 2) ** 2:
                self.damage_enemy(e, dmg, owner)
        self.parts.append(Particle(x, y, 0, 0, .25, (255, 220, 150), rad, 0, "ring"))

    def update_items(self, dt):
        for it in self.items[:]:
            it.t += dt
            it.life -= dt
            it.vy = min(700, it.vy + 1300 * dt)
            if it.ground:
                it.vx = 0
            self.phys_move(it, dt, 10, 18)
            if it.wall:
                it.vx = -it.vx
            if it.source:
                if not it.ground:
                    it.x = clamp(it.x,self.cam_x+16,self.cam_x+CW-16)
                if abs(it.source.x-it.x)>24 or (it.ground and abs(it.source.cy-it.y)>36):
                    it.separated = True
            if it.ground and it.vy == 0 and it.t < .6 and not it.source:
                it.vy = -220
            if it.x < self.cam_x - 40 or it.y > (self.cam_y + CH + 200 if self.vertical else self.lv.liquid_row * TILE + 60):
                it.life = 0
            if it.life<=0 or (it.source and it.t<.38):
                continue
            for p in self.players:
                if p is it.source and not it.separated:
                    continue
                if p.alive and abs(p.x - it.x) < 24 and abs(p.cy - (it.y-10)) < 29:
                    self.give_item(p, it)
                    it.life = 0
                    break
        self.items = [i for i in self.items if i.life > 0]

    def update_contacts(self):
        for p in self.players:
            if not p.alive or p.inv > 0 or p.barrier > 0:
                continue
            hx, hy, hw, hh = p.hurtbox()
            for e in self.enemies:
                if e.dead or not e.awake or not e.contact:
                    continue
                if abs(e.x - (hx + hw / 2)) < e.w / 2 + hw / 2 - 2 and abs(e.cy - (hy + hh / 2)) < e.h / 2 + hh / 2 - 2:
                    self.hurt_player(p)
                    break
            if p.alive and p.inv <= 0 and self.boss and self.boss.alive and self.boss.contact_on():
                for (zx, zy, zw, zh, tag) in self.boss.zones():
                    if zx < hx + hw and hx < zx + zw and zy < hy + hh and hy < zy + zh and self.boss.hurts_touch(tag):
                        self.hurt_player(p)
                        break
