"""BUG OUT! simulation: players, physics, camera, spawning, items, the stage state machine. No drawing in here."""
import math
import random

import bosses
import hazards
import enemies
import landforms
import deep
import levelgen
import weapons
import sorties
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

    def equip_special(self, gun, level):
        if self.weapon=="R":
            self.reserve = ("R",self.wl)
        elif not self.reserve:
            self.reserve = ("R",1)
        self.weapon,self.wl = gun,level

    def switch_gun(self):
        if self.reserve:
            (self.weapon,self.wl),self.reserve = self.reserve,(self.weapon,self.wl)

    def reset_run(self, weapon="R"):
        self.weapon, self.wl = weapon, 1
        self.reserve = ("R",1) if weapon!="R" else None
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
        modes = ["run", "gauntlet", self.rng.choice(("run", "gauntlet"))]
        self.rng.shuffle(modes)
        return [(b, self.boss_for(b), mode) for b, mode in zip(pool, modes)]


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
        self.mode = "gauntlet" if mode=="gauntlet" else "run"
        self.lv = levelgen.generate(self.stage, biome, boss, run.rng.randrange(1 << 30), run.diff, mode, run.seed)
        self.sections=[sorties.Section(*spec) for spec in self.lv.sections]
        self.rover=next((s.rover for s in self.sections if s.rover),None)
        self.vertical = self.lv.vertical
        self.weather = hazards.Weather(biome,run.seed,self.stage)
        self.players = run.players
        self.lifts = self.lv.lifts
        self.bullets, self.ebullets, self.enemies, self.items = [], [], [], []
        self.parts, self.floaters = [], []
        self.timers = {}                  # unstable tile -> [kind, elapsed]
        self.relay_down = False
        self.rebuilding = {}              # missing tile -> (original kind, time left)
        self.tile_dirty = set()
        self.si = 0
        self.t = 0.0
        self.shake = 0.0
        self.state, self.st_t = "intro", 0.0
        self.site = None
        self.boss = None
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.max_cam = (self.lv.w * TILE) - CW
        self.max_cam_y = max(0, self.lv.h * TILE - CH)
        self.over = False
        self.done = False
        self.kills = 0
        self.stats = [dict(kills=0,damage=0,taken=0,shots=0,hits=0,boss=0,pickups=0,deaths=0,start=p.score) for p in self.players]
        self.crystals = {}
        if biome=="cavern":
            for x in range(17,self.lv.arena_x0-6,21):
                row=self.lv.floor_row(x)
                if row and row>6 and all(self.lv.tile(i,row-3)==AIR for i in range(x+1,x+5)):
                    self.crystals[x,row-3]=(x*TILE+16,row*TILE-24,0)
        deep.setup(self)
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
        self.cam_y = self.target_cam_y(snap=True)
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
    def sink_depth(self,x,y):
        return min(24,self.timers.get((x,y),(None,0))[1]*28)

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
                for tx in range(x0,x1+1):
                    t=lv.tile(tx,r)
                    top=r*TILE
                    sinking=self.biome=="magma" and t==CRUMBLE
                    if sinking:
                        top+=self.sink_depth(tx,r)
                    # A sinking slab may have moved down since the last tick.
                    if top<y0-.01 or top>ny+(.01 if not sinking else 2):
                        continue
                    if t==SOLID or (t in ONEWAYS and not drop):
                        ny,landed=top,True
                        if t in (BRIDGE,CRUMBLE) and (tx,r) not in self.timers:
                            self.timers[tx,r]=[t,0.]
                            if sinking:
                                for adj in (tx-1,tx+1):
                                    if lv.tile(adj,r)==CRUMBLE:self.timers.setdefault((adj,r),[t,0.])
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
        edge = self.cam_x + CW + 40
        while self.si < len(sp) and sp[self.si][1] <= edge:
            kind, x, y, extra = sp[self.si]
            self.si += 1
            if extra=="linked" and self.relay_down:
                continue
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
            self.stats[killer.i]['kills']+=1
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
        if e.field and e.field.killed(self,e):
            return
        if e.extra=="relay":
            self.relay_down = True
            for gun in self.enemies:
                if gun.extra=="linked" and not gun.dead:
                    gun.dead=True
                    self.boom(gun.x,gun.cy,1.25)
            self.float_text(e.x,e.y-58,"GRID OFFLINE  +500",(100,245,255))
            self.add_score(500)
            self.drop_item("+",e.x,e.cy)
            self.sfx("capsule")
        elif e.kind in ("carrier", "pillbox"):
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
        if owner in (0,1):self.stats[owner]['damage']+=min(max(0,e.hp),dmg)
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
        if self.rover and p in self.rover.crew:
            self.rover.damage(self)
            return
        if not pit:
            self.stats[p.i]['taken']+=1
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
        self.stats[p.i]['deaths']+=1
        if isinstance(self.boss,bosses.Encounter):
            self.boss.trapped.pop(p.i,None)
        p.alive = False
        p.respawn_t = 1.6
        self.boom(p.x, p.cy, 1.2, Player.COLORS[p.i])
        self.sfx("death")
        self.shake = .3
        if not p.perks.get("memory"):
            p.weapon, p.wl = "R", 1
            p.reserve = None
        else:
            p.wl = max(1,p.wl-1)
            if p.reserve:
                p.reserve = (p.reserve[0],max(1,p.reserve[1]-1))
        if self.run.lives > 0:
            self.run.lives -= 1
        else:
            p.out = True

    def respawn(self, p):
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
        self.stats[p.i]['pickups']+=1
        k = it.kind
        if k in WEAPONS:
            if p.reserve and p.reserve[0]==k:
                p.switch_gun()
            if p.weapon == k:
                p.wl = max(p.wl,it.stored_level) if it.stored_level else min(3,p.wl+1)
            elif k=="R":
                p.reserve = (p.weapon,p.wl)
                p.weapon,p.wl = "R",it.stored_level or 1
            else:
                if p.weapon=="R" and p.reserve:
                    p.switch_gun()
                if p.weapon!="R":
                    # Throw opposite actual travel, even when aiming backwards.
                    back = -p.face if abs(p.vx)<10 else (-1 if p.vx>0 else 1)
                    old = Item(p.weapon,p.x,p.y-12)
                    old.stored_level,old.source = p.wl,p
                    old.vx,old.vy = back*150,-300
                    for distance in (72,48,32):
                        target = p.x+back*distance
                        row = int(p.y//TILE)
                        if self.cam_x+15<=target<=self.cam_x+CW-15 and any(
                                self.lv.tile(int(target//TILE),r) in STANDS for r in range(row,row+3)):
                            old.vx = back*distance*2
                            break
                    old.life = 10.
                    self.items.append(old)
                p.equip_special(k,it.stored_level or 1)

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
        if inp.get("swap") and p.reserve:
            p.switch_gun()
            self.sfx("pickup")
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
                p.vy = JUMP_V * (1.13 if self.biome=='jungle' and self.on_oneway(p) else 1)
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
        gravity = GRAV
        if self.biome=="hollow":gravity*=.83
        if self.biome=="fracture" and self.weather.phase=="active":gravity*=.76+.2*math.sin(self.t*3)
        wind = self.weather.push(p,lock)
        if self.state=="boss" and isinstance(self.boss,bosses.WildBoss) and self.boss.state!="intro" and not self.boss.dead:
            wind += self.boss.force(p)
            if isinstance(self.boss,bosses.Architect) and abs(p.x-self.boss.field)<92:
                gravity *= .62
        p.vy = min(900, p.vy + gravity * dt)
        p.vx += wind
        self.phys_move(p, dt, PW, 18 if p.prone else PH, p.drop > 0)
        p.vx -= wind
        if p.ground:
            p.rolling = False
        if p.ground and self.biome in ("wreck","frozen"):
            col,row=int(p.x//TILE),int(p.y//TILE)
            if self.lv.tile(col,row)==ONEWAY:
                if self.biome=="wreck":
                    while col>0 and self.lv.tile(col-1,row)==ONEWAY:col-=1
                    if landforms.live(self,col,row) and (self.t+col*.4+row)%9>8.65:self.hurt_player(p)
                elif (self.state=="play" and col<self.lv.arena_x0 and
                      not (self.lv.relay and self.lv.relay[0][0]//TILE-10<=col<self.lv.relay[0][0]//TILE+10)):
                    self.lv.set(col,row,CRUMBLE)
                    self.tile_dirty.add((col,row))
                    self.timers[col,row]=[CRUMBLE,0]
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
        if p.y > self.lv.liquid_row * TILE + 8:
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
        if not al:
            return self.cam_y
        ys = [p.y for p in al]
        ty = sum(ys) / len(ys) - CH * .62
        return clamp(ty, 0, self.max_cam_y)

    def update_camera(self, dt):
        al = self.alive_players()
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
        for key,(x,y,until) in list(self.crystals.items()):
            if until and self.t>=until:
                self.crystals[key]=(x,y,0)
                for col in range(key[0]+1,key[0]+5):
                    self.lv.set(col,key[1],AIR)
                    self.tile_dirty.add((col,key[1]))
        for key,(kind,left) in list(self.rebuilding.items()):
            left -= dt
            if left>0:
                self.rebuilding[key] = (kind,left)
                continue
            # Both tile types are one-way. Restoring beneath a jumping player
            # is safe, and waiting at the edge must not block the next tile.
            self.lv.set(*key,kind)
            self.tile_dirty.add(key)
            del self.rebuilding[key]
        for key,(kind,t) in list(self.timers.items()):
            t += dt
            limit = .3 if kind==BRIDGE else (.85 if self.biome=="magma" else .55)
            if t < limit:
                self.timers[key][1] = t
                continue
            tx,ty = key
            self.lv.set(tx,ty,AIR)
            self.tile_dirty.add(key)
            self.spark(tx*TILE+16,ty*TILE+8,BIOMES[self.biome]["rock"][1],6)
            self.sfx("crumble",.3)
            self.rebuilding[key] = (kind,2.5 if kind==BRIDGE else 3.2)
            del self.timers[key]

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
        if self.state=="play" and not self.site:
            for section in self.sections:
                section.update(self,dt,inputs)
        for i, p in enumerate(self.players):
            if self.rover and p in self.rover.crew:
                continue
            inp = inputs[i]
            if p.out and not p.alive and inp.get("firep") and self.try_join(i):
                continue
            if p.alive and self.state=="boss" and isinstance(self.boss,bosses.Encounter):
                inp=self.boss.control(self,p,inp,dt)
            self.update_player(p, inp, dt)
        self.update_camera(dt)
        if self.state == "play":
            self.spawn_due()
            if self.site:
                self.site.update(self,dt)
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
        if self.bridges:deep.shift(self)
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
        if self.state=="clear" and self.st_t-dt<1.12<=self.st_t:
            self.sfx("boom")
            self.shake=.25
        if self.state == "clear" and self.st_t > 4.2:
            self.done = True
        if all(p.out for p in self.players) and (self.site is not None or not self.done):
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
            if self.biome=="rogue" and e.kind in ("crawler","runner","hopper") and not getattr(e,"thawed",False):
                if not any(abs(p.x-e.x)<255 for p in self.alive_players()):
                    e.frozen=True
                    continue
                e.frozen=False
                e.thawed=True
                self.spark(e.x,e.cy,(117,218,250),13)
            if e.role=="warden":
                e.field.guard(self,e,dt)
                continue
            if e.role in ("node","battery") and e.x>cx1:
                continue
            if e.role=="node" or e.extra=="relay":
                # The power cell is fixed to its mount and always vulnerable.
                continue
            enemies.THINK[e.kind](self, e, dt)
            if self.shafts and e.kind in ("crawler","runner","hopper","flyer") and deep.lit(self,e.x):
                x=min((u for u in self.shafts if self.shafts[u]),key=lambda u:abs(e.x-u))
                e.vx=math.copysign(151,e.x-x)
                e.x+=e.vx*dt
            if e.y > (self.lv.liquid_row * TILE + 40) or e.x < self.cam_x - 260:
                e.dead = True
                if hasattr(e, "parent"):
                    e.parent.kids = max(0, e.parent.kids - 1)
        self.enemies = [e for e in self.enemies if not e.dead]

    def credit_hit(self,b):
        if b.owner in (0,1) and "scored" not in b.hit:
            self.stats[b.owner]["hits"]+=1
            b.hit["scored"]=True

    def update_bullets(self, dt):
        keep = []
        boss = self.boss if (self.boss and self.boss.alive) else None
        zones = boss.zones() if boss else []
        for b in self.bullets:
            if not weapons.step_bullet(self, b, dt):
                continue
            if self.site and self.site.hit(self,b):continue
            if self.shafts and deep.shoot(self,b):continue
            dead = False
            for key,(x,y,until) in self.crystals.items():
                if not until and abs(x-b.x)<20 and abs(y-b.y)<23:
                    self.crystals[key]=(x,y,self.t+5)
                    for col in range(key[0]+1,key[0]+5):
                        self.lv.set(col,key[1],ONEWAY)
                        self.tile_dirty.add((col,key[1]))
                    self.spark(x,y,(99,241,255),10)
            for e in self.enemies:
                if e.dead or not e.awake:
                    continue
                # Let shots catch the enlarged armor without increasing contact damage.
                rr = b.r * b.size
                pad = 0 if e.kind in ("pillbox","carrier") or e.role=="warden" else 4
                if abs(e.x-b.x)>e.w/2+pad+rr or abs(e.cy-b.y)>e.h/2+2*pad+rr:
                    continue
                rx, ry, rw, rh = e.rect()
                rx -= pad
                ry -= pad if e.kind in enemies.FLYING else 2*pad
                rw += 2*pad
                rh += 2*pad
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
                    self.credit_hit(b)
                    self.damage_enemy(e, b.dmg, b.owner)
                    if b.splash:
                        self.splash(b.x, b.y, b.splash, b.dmg * .5, b.owner, e)
                    if b.pierce > 0:
                        b.pierce -= 1
                    else:
                        dead = True
                        break
            if not dead and isinstance(boss,bosses.Cryo):
                for i in list(boss.trapped):
                    p=self.players[i]
                    if i!=b.owner and abs(p.x-b.x)<25 and abs(p.cy-b.y)<32:
                        boss.release(self,i)
                        dead=True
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
                            before=boss.frac()*boss.mhp
                            parts=getattr(boss,"parts",{})
                            part=max(0,parts.get(tag,0))
                            boss.hurt(self, tag, b.dmg, b.owner)
                            amount=max(0,before-boss.frac()*boss.mhp)+max(0,part-max(0,parts.get(tag,0)))
                            self.credit_hit(b)
                            if b.owner in (0,1):
                                self.stats[b.owner]["boss"]+=amount
                                self.stats[b.owner]["damage"]+=amount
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
            if b.homing>0:
                b.homing-=dt
                target=self.nearest(b.x,b.y)
                if target:
                    a=math.atan2(target.cy-b.y,target.x-b.x)
                    b.vx+=(222*math.cos(a)-b.vx)*dt*2
                    b.vy+=(222*math.sin(a)-b.vy)*dt*2
            if b.grav:
                b.vy += b.grav * dt
            b.x += b.vx * dt
            b.y += b.vy * dt
            b.age += dt
            if b.life <= 0 or b.x < self.cam_x - 80 or b.x > self.cam_x + CW + 80 or b.y > self.cam_y + CH + 100 or b.y < self.cam_y - 160:
                continue
            if b.bounce and b.y>=ARENA_ROW*TILE-b.r and self.state=="boss":
                b.y=ARENA_ROW*TILE-b.r-1
                b.vy=-max(160,abs(b.vy))
                b.grav=490
                b.bounce-=1
            if self.lv.tile(int(b.x // TILE), int(b.y // TILE)) == SOLID:
                self.spark(b.x, b.y, (255, 160, 100), 3)
                continue
            if self.rover and self.rover.crew and abs(b.x-self.rover.x)<57 and abs(b.y-self.rover.y+28)<29:
                self.rover.damage(self)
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
                it.vx = 0 if it.source else -it.vx
            if it.source:
                if not it.ground:
                    it.x = clamp(it.x,self.cam_x+16,self.cam_x+CW-16)
                if it.ground and (abs(it.source.x-it.x)>24 or abs(it.source.cy-it.y)>36):
                    it.separated = True
            if it.ground and it.vy == 0 and it.t < .6 and not it.source:
                it.vy = -220
            if it.x < self.cam_x - 40 or it.y > (self.lv.liquid_row * TILE + 60):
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
