"""One game of pinball on one table: balls, scoring rules, modes, tilt and the DMD messages."""
import math
import random

from kraken import Kraken
from island import Island
from stadium import Stadium
from physics import AUTO_LAUNCH, LAUNCH_MIN, MAX_SPEED, Ball, ball_vs_ball, R
from tables import LANE_X, LANE_FLOOR, SPAWN, DRAIN_Y

STEP = 1.0 / 480.0

# per-table flavour: names and what triggers the table's "mode"
CONFIG = {
    "kraken": dict(trigger=None, multi="TREASURE"),
    "island": dict(trigger=None,multi="FEED FRENZY"),
    "stadium": dict(trigger=None, multi="GRAND SLAM"),
    "starlight": dict(saucer="WORMHOLE", bank="TARGETS", mode="SUPERNOVA", mode_mult=3, trigger="bumpers", goal=30, multi="MEGA MULTIBALL", wizard="MOTHERSHIP"),
    "haunted": dict(saucer="ELEVATOR", bank="GHOSTS", mode="HAUNTING", mode_mult=2, trigger="bumpers", goal=25, multi="GHOST MULTIBALL", wizard="POLTERGEIST"),
    "turbo": dict(saucer="PIT STOP", bank="TIRES", mode="TURBO", mode_mult=3, trigger="laps", goal=5, multi="PIT MULTIBALL", wizard="CHAMPIONSHIP"),
}


# Event, hits per lock, playfield feature, shot hint
LOCKS = {
    "starlight": ("bumper", 5, "REACTOR", "BUMPERS"),
    "haunted": ("drop", 2, "CRYPT", "GHOST DROPS"),
    "turbo": ("pad", 3, "NITRO", "BOOST PADS"),
}


def fmt(n):
    return f"{int(n):,}"


class Game:
    def __init__(self, table, settings, sfx=None):
        self.table = table
        self.world = table.world
        self.kraken = Kraken(table) if table.key=="kraken" else None
        self.island = Island() if table.key=="island" else None
        self.stadium = Stadium() if table.key == "stadium" else None
        self.cfg = CONFIG[table.key]
        self.settings = settings
        self.sfx = sfx or (lambda name: None)
        self.rnd = random.Random()
        self.time = 0.0
        self.score = 0
        self.balls_total = settings.get("balls", 3)
        self.ball_no = 1
        self.balls = []
        self.lights = {}
        self.target_lit = {}
        self.spin_angle = {}
        self.spin_vel = {}
        self.plunger_pull = 0.0
        self.charge = 0.0
        self.charging = False
        self.sparks = []
        self.popups = []
        self.msgs = []                       # DMD message queue: [lines, time_left]
        self.shake = 0.0
        self.tilt_meter = 0.0
        self.tilted = False
        self.state = "launch"                # launch | play | bonus | gameover
        self.state_t = 0.0
        self.mult = 1
        self.bonus = 0
        self.mode = None                     # dict(name, left, mult)
        self.multiball = False
        self.jackpots = 0
        self.lock_event, self.lock_goal, self.feature, self.lock_hint = LOCKS.get(table.key,(None,1,"",""))
        self.charge_hits = 0
        self.locked = []
        self.super_lit = False
        self.missions = table.missions
        self.mission_idx = 0
        self.mission = None
        self.mdone = [False] * len(self.missions)
        self.pending_mb = 0
        self.wizard = None
        self.loop = 1
        self.kick_armed = False
        self.save_left = 0.0
        self.shoot_again = False
        self.extra_balls = 0
        self.bumper_hits = 0
        self.laps = 0
        self.last_lap = None
        self.bank_done = 0
        self.bonus_tally = None
        self.acc = 0.0
        self.idle_t = 0.0
        self.pressed = {"left": False, "right": False}
        self.drop_reset = None
        self.ball_saved = False
        self.armor = 3
        self.open_until = 0
        self.hit_after = 0
        self.combo_until = 0
        self.new_ball(first=True)
        self.reset_lights()

    # ---- setup -----------------------------------------------------------
    def reset_lights(self):
        self.lights = {"lane0": 0, "lane1": 0, "lane2": 0, "extra": 0, "special": 0, "inL": 0, "inR": 0,
                       "saucer0": 0, "spin": 0, "lapL": 0, "lapR": 0}
        self.target_lit = {}

    def new_ball(self, first=False):
        self.open_until = self.combo_until = 0
        self.armor = 3
        for seg in self.table.barrier:
            seg.active = True
        b = Ball(*SPAWN)
        b.state = "lane"
        self.balls = [b]
        self.state = "launch"
        self.state_t = 0.0
        self.charge = 0.0
        self.charging = False
        self.multiball = False
        self.tilted = False
        self.tilt_meter = 0.0
        self.save_left = 0.0
        self.ball_saved = False
        self.mult = 1
        self.bonus = 0
        self.mode = None
        self.mission = None
        self.wizard = None
        self.kick_armed = self.table.kickback
        if not self.island:
            for s in self.table.drops:
                s.active = True
        for k in ("lane0", "lane1", "lane2", "saucer0", "extra"):
            self.lights[k] = 0
        self.say(["BALL %d" % self.ball_no, "SHOOT!"] if not self.shoot_again else ["SHOOT", "AGAIN"], 1.4)
        self.shoot_again = False

    # ---- messages and scoring ----------------------------------------------
    def say(self, lines, secs=1.6, urgent=False):
        if isinstance(lines, str):
            lines = [lines]
        if urgent:
            self.msgs = []
        self.msgs.append([lines, secs])
        if len(self.msgs) > 4:
            self.msgs.pop(0)

    def score_mult(self):
        return self.mode["mult"] if self.mode else 1

    def add(self, pts, x=None, y=None, bonus=0, popup=True):
        pts = int(pts * self.score_mult())
        self.score += pts
        self.bonus += bonus
        if popup and x is not None:
            self.popups.append([x, y, 0.9, fmt(pts), (255, 255, 255)])
            if len(self.popups) > 14:
                self.popups.pop(0)

    def spark(self, x, y, color, n=8, speed=500):
        for _ in range(n):
            a = self.rnd.uniform(0, 6.283)
            v = self.rnd.uniform(0.3, 1.0) * speed
            self.sparks.append([x, y, math.cos(a) * v, math.sin(a) * v, self.rnd.uniform(0.15, 0.4), color])
        if len(self.sparks) > 90:
            del self.sparks[:len(self.sparks) - 90]

    # ---- player input ------------------------------------------------------
    def set_flipper(self, side, down):
        if self.tilted and down:
            return
        f = self.table.flip_l if side == "left" else self.table.flip_r
        was = self.pressed[side]
        self.pressed[side] = down
        f.pressed = down
        if down and not was and self.state in ("play", "launch"):
            self.sfx("flipper")
            self.rotate_lanes(side)

    def rotate_lanes(self, side):
        keys = ["lane0", "lane1", "lane2"]
        vals = [self.lights[k] for k in keys]
        if side == "left":
            vals = vals[1:] + vals[:1]
        else:
            vals = vals[-1:] + vals[:-1]
        for k, v in zip(keys, vals):
            self.lights[k] = v

    def plunger(self, down):
        self.charging = down
        if not down and self.charge > 0.02:
            self.launch()
        if not down:
            self.charge = 0.0

    def launch(self):
        for b in self.balls:
            if b.state == "lane":
                b.vy = -(LAUNCH_MIN + (MAX_SPEED - LAUNCH_MIN) * min(1.0, self.charge))
                b.vx = 0.0
                # Release above the fixed shooter floor, even at full pull.
                b.y = SPAWN[1]
                b.state = "play"
                if self.stadium:
                    b.first_pitch = True
                self.sfx("launch")
                if self.state == "launch":
                    self.state = "play"
                    self.state_t = 0.0
                    if not self.ball_saved:
                        self.save_left = 10.0
                break

    def nudge(self, direction):
        if not self.settings.get("nudge", True) or self.state != "play" or self.tilted:
            return
        for b in self.balls:
            if b.state == "play":
                if direction == 0:
                    b.vy -= 210
                else:
                    b.vx += direction * 265
        self.shake = 1.0
        self.sfx("nudge")
        self.tilt_meter += 1.0
        if self.tilt_meter >= 3.2:
            self.do_tilt()
        elif self.tilt_meter >= 2.2:
            self.say(["DANGER", "DANGER"], 1.0, urgent=True)
            self.sfx("warn")

    def do_tilt(self):
        self.tilted = True
        self.bonus = 0
        self.sfx("tilt")
        self.say(["TILT", ""], 2.5, urgent=True)
        for f in self.table.flippers:
            f.pressed = False
        self.pressed = {"left": False, "right": False}
        self.mode = None

    # ---- the main step -------------------------------------------------------
    def update(self, dt):
        dt = min(dt, 1 / 20)
        self.time += dt
        if self.kraken:
            self.kraken.update(self,dt)
        if self.island:
            self.island.update(self,dt)
        if self.stadium:
            self.stadium.update(self,dt)
        self.state_t += dt
        self.shake = max(0.0, self.shake - dt * 4)
        self.tilt_meter = max(0.0, self.tilt_meter - dt * 0.45)
        if self.charging:
            self.charge = min(1.0, self.charge + dt / 0.9)
        self.plunger_pull += ((self.charge if self.charging else 0.0) - self.plunger_pull) * min(1.0, dt * 25)

        if self.msgs:
            self.msgs[0][1] -= dt
            if self.msgs[0][1] <= 0:
                self.msgs.pop(0)
        if self.mode:
            self.mode["left"] -= dt
            if self.mode["left"] <= 0:
                self.say([self.mode["name"], "OVER"], 1.2)
                self.mode = None
        if self.save_left > 0:
            self.save_left -= dt
        if self.mission and not self.multiball:
            self.mission["left"] -= dt
            if self.mission["left"] <= 0:
                self.say([self.mission["name"][:12], "FAILED"], 1.8, urgent=True)
                self.mission = None
        if self.wizard:
            self.wizard["left"] -= dt
            if self.wizard["left"] <= 0 and self.multiball:
                self.end_wizard()
        self.lights["saucer0"] = 2 if (self.multiball or self.lock_lit or (self.mission is None and self.state != "bonus")) else 0
        self.lights["kick"] = 2 if self.kick_armed else 0
        # spinners wind down
        for k in list(self.spin_vel):
            self.spin_angle[k] = self.spin_angle.get(k, 0.0) + self.spin_vel[k] * dt
            self.spin_vel[k] *= max(0.0, 1.0 - 2.5 * dt)
            if self.spin_vel[k] < 0.5:
                del self.spin_vel[k]
        for s in self.world.segs:
            if s.flash > 0:
                s.flash -= dt
        for p in self.world.posts:
            if p.flash > 0:
                p.flash -= dt
        if self.drop_reset is not None:
            self.drop_reset -= dt
            if self.drop_reset <= 0:
                self.drop_reset = None
                for s in self.table.drops:
                    s.active = True
        for sp in self.sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[3] += 900 * dt
            sp[4] -= dt
        self.sparks = [s for s in self.sparks if s[4] > 0]
        for pop in self.popups:
            pop[2] -= dt
        self.popups = [p for p in self.popups if p[2] > 0]

        if self.state in ("play", "launch"):
            self.acc += dt
            while self.acc >= STEP:
                self.acc -= STEP
                self.physics_step(STEP)
            self.check_balls(dt)
        elif self.state == "bonus":
            self.update_bonus(dt)

    def physics_step(self, dt):
        for f in self.table.flippers:
            f.update(dt)
        if self.table.barrier and not self.table.barrier[0].active and self.time >= self.open_until:
            # Don't rebuild a wall through a live ball.
            if not any(b.state == "play" and math.hypot(b.x-292,b.y-615)<85 for b in self.balls):
                self.open_until = 0
                self.armor = 3
                for seg in self.table.barrier:
                    seg.active = True
        for b in self.balls:
            if b.state == "ramp":
                self.ride_ramp(b, dt)
            elif self.island:
                self.island.move(self,b,dt)
            elif self.stadium:
                self.stadium.move(self,b,dt)
        live = [b for b in self.balls if b.state == "play"]
        for b in live:
            for wx, wy, rad, acc in self.table.wells:
                dx, dy = wx - b.x, wy - b.y
                d = math.hypot(dx, dy)
                if 4 < d < rad:
                    k = acc * (1 - d / rad) * dt / d
                    b.vx += dx * k
                    b.vy += dy * k
            for kind, obj, impact in self.world.step(b, dt):
                self.on_hit(b, kind, obj, impact)
            b.angle += b.vx * dt * 0.02
        if len(live) > 1:
            for i in range(len(live)):
                for j in range(i + 1, len(live)):
                    ball_vs_ball(live[i], live[j])
        for b in live:
            self.sensors(b)

    # ---- hits and sensors ------------------------------------------------------
    def on_hit(self, b, kind, obj, impact):
        if self.tilted:
            return
        if self.stadium:
            if kind == "target":
                self.stadium.hit(self,b,obj.tag)
            elif kind == "gate" and obj.tag == "homer" and impact > 400:
                self.stadium.hit(self,b,4)
            elif kind == "flipper" and impact > 250:
                b.first_pitch = False
        if kind in ("door", "reactor"):
            if self.time < self.hit_after or not obj.active or impact < 220:
                return
            self.hit_after = self.time + .35
            self.spark(b.x,b.y,self.table.pal["accent"],18)
            self.add(2500,b.x,b.y)
            self.sfx("target")
            if kind == "reactor":
                self.armor -= 1
                if self.armor:
                    self.say(["SHIELD HIT", f"{self.armor} LEFT"],1,urgent=True)
                    return
            self.open_barrier()
        elif kind == "bumper":
            self.add(100, obj.x, obj.y - 30, bonus=50)
            self.bumper_hits += 1
            self.event("bumper")
            self.sfx("bumper")
            self.spark(b.x, b.y, self.table.pal["accent2"])
            if self.cfg["trigger"] == "bumpers" and self.bumper_hits % self.cfg["goal"] == 0 and not self.mode:
                self.start_mode()
        elif kind == "sling":
            self.add(10, popup=False)
            self.event("sling")
            self.sfx("sling")
            self.spark(b.x, b.y, (255, 255, 255), 5, 400)
        elif kind == "drop":
            if obj.active:
                obj.active = False
                self.add(500, obj.a[0], obj.a[1], bonus=300)
                self.event("drop")
                if self.island:
                    self.sfx("zap")
                self.sfx("target")
                self.spark(b.x, b.y, self.table.pal["accent2"])
                if not any(s.active for s in self.table.drops):
                    self.bank_complete()
        elif kind == "target":
            obj.flash = 0.2
            self.target_lit[id(obj)] = True
            self.add(750, obj.a[0], obj.a[1], bonus=300)
            self.event("target")
            self.sfx("target")
            self.spark(b.x, b.y, (255, 255, 255))
            if all(self.target_lit.get(id(t)) for t in self.table.targets):
                self.say(["STANDUPS", "SPECIAL LIT"], 1.4)
                self.lights["special"] = 2
                for t in self.table.targets:
                    self.target_lit[id(t)] = False
        elif kind == "post" and impact > 250:
            self.sfx("post")
        elif kind == "flipper" and impact > 500:
            self.sfx("flip_hit")
        elif kind in ("wall", "rubber") and impact > 700:
            self.sfx("wall")

    def bank_complete(self):
        self.bank_done += 1
        self.add(5000, popup=True, x=292, y=600)
        self.sfx("bank")
        if self.island:
            self.table.cave_gate.active = False
            self.say(["FENCE DOWN","RAMP + CAVE"],2,urgent=True)
            return
        self.say([self.cfg["bank"], "COMPLETE"], 1.4)
        if self.multiball and not self.wizard:
            self.super_lit = True
            self.say(["SUPER LIT", self.cfg["saucer"]], 2, urgent=True)
        if self.table.key == "haunted":
            self.open_barrier()
        self.drop_reset = 1.2

    def open_barrier(self):
        for seg in self.table.barrier:
            seg.active = False
        self.open_until = self.time + 15
        self.sfx("bank")
        self.shake = .55
        self.say(["DOORS OPEN" if self.table.key == "haunted" else "CORE EXPOSED",
                  "15 SECONDS"], 1.5, urgent=True)

    def ride_ramp(self, b, dt):
        path = self.table.ramp
        b.distance += dt*b.ramp_speed
        while b.section < len(path)-1:
            a, z = path[b.section:b.section+2]
            length = math.dist(a,z)
            if b.distance < length:
                k = b.distance/length
                b.x = a[0]+k*(z[0]-a[0])
                b.y = a[1]+k*(z[1]-a[1])
                return
            b.distance -= length
            b.section += 1
        b.x,b.y = path[-1]
        if self.island:
            self.island.summit(self,b)
            return
        b.state = "play"
        if self.stadium:
            self.stadium.hit(self,b,3)
            self.stadium.wind_up(self,b)
            return
        b.vx,b.vy = -100,1000
        if not self.tilted:
            combo = self.time < self.combo_until
            self.combo_until = self.time + 10
            self.laps += 1
            self.event("lap")
            self.add(50000 if combo else 15000,292,535)
            self.say(["RAMP COMBO" if combo else "FLYING LAP",
                      "50,000" if combo else "15,000"],1.4,urgent=True)
            self.sfx("lap")
            if int(self.laps) % self.cfg["goal"] == 0 and not self.mode:
                self.start_mode()

    def sensors(self, b):
        if self.tilted:
            return
        t = self.table
        x, y = b.x, b.y
        if self.kraken:
            self.kraken.sensors(self,b)
        if self.island:
            self.island.sensors(self,b)
            if b.state != "play":
                return
        if self.stadium:
            self.stadium.sensors(self,b)
            if b.state != "play":
                return
        if t.key == "turbo" and 700 <= y <= 710 and abs(x-292)<30 and b.vy < -450:
            b.state = "ramp"
            b.distance = b.section = 0
            b.ramp_speed = min(1050, max(650,-b.vy*.55))
            b.trail.clear()
            self.sfx("eject")
            return
        if t.key == "starlight" and self.open_until > self.time and math.hypot(x-292,y-615)<28:
            self.open_until = self.time
            self.shake = 1
            self.spark(x,y,t.pal["accent2"],48,950)
            self.add(50000,x,y)
            self.start_mode()
            self.say(["MELTDOWN","50K + 3X"],2,urgent=True)
            b.vx,b.vy = 740,-1500
        # rollovers
        for ro in t.rollovers:
            key = ("ro", ro["tag"])
            d = (x - ro["x"]) ** 2 + (y - ro["y"]) ** 2
            if d < 22 * 22:
                if key not in b.inside:
                    b.inside.add(key)
                    self.on_rollover(ro, b)
            elif key in b.inside and d > 30 * 30:
                b.inside.discard(key)
        # boost pads
        for i, pd in enumerate(t.pads):
            key = ("pad", i)
            d2 = (x - pd["x"]) ** 2 + (y - pd["y"]) ** 2
            if d2 < pd["r"] ** 2:
                if key not in b.inside:
                    b.inside.add(key)
                    sp = b.speed
                    if sp > 120:
                        k = max(sp, pd["speed"]) / sp
                        b.vx *= k
                        b.vy *= k
                    self.add(500, pd["x"], pd["y"] - 30, popup=False)
                    self.event("pad")
                    self.sfx("eject")
            elif key in b.inside and d2 > (pd["r"] + 12) ** 2:
                b.inside.discard(key)
        # spinners: count a crossing of the line
        for sp in t.spinners:
            ax, ay = sp["a"]
            bx, by = sp["b"]
            side = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
            key = ("sp", sp["tag"])
            prev = getattr(b, "sp_side", {}).get(key)
            if not hasattr(b, "sp_side"):
                b.sp_side = {}
            b.sp_side[key] = side
            if prev is not None and (prev > 0) != (side > 0):
                tpar = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)
                if 0 <= tpar <= 1 and b.speed > 120:
                    self.spin_vel[sp["tag"]] = min(60.0, self.spin_vel.get(sp["tag"], 0.0) + b.speed * 0.02 + 8)
                    self.add(100, popup=False, bonus=20)
                    self.event("spin", max(1, int(b.speed / 300)))
                    self.sfx("spin")
        if t.key == "haunted" and self.open_until <= self.time:
            return
        # saucers
        for sc in t.saucers:
            if b.state == "play" and (x - sc["x"]) ** 2 + (y - sc["y"]) ** 2 < 23 * 23 and b.speed < 2400 \
                    and self.time - sc.get("t_out", -9) > 0.7:
                b.state = "saucer"
                b.saucer = sc
                b.saucer_t = 1.0
                b.x, b.y = sc["x"], sc["y"]
                b.vx = b.vy = 0.0
                self.on_saucer(sc, b)

    def on_rollover(self, ro, b):
        tag = ro["tag"]
        if isinstance(tag, int) and tag < 3:
            if self.lights[f"lane{tag}"] == 0:
                self.lights[f"lane{tag}"] = 1
                self.add(500, ro["x"], ro["y"] + 40, bonus=200)
                self.sfx("lane")
                if all(self.lights[f"lane{i}"] == 1 for i in range(3)):
                    self.lanes_complete()
            else:
                self.add(100, popup=False)
                self.sfx("lane_dup")
        elif tag in ("inL", "inR"):
            self.add(250, popup=False, bonus=100)
            self.lights[tag] = 1
            self.sfx("lane_dup")
        elif tag == "outL" and self.kick_armed and b.vy > -100:
            self.kick_armed = False
            b.vy = -2000.0
            b.vx = 150.0
            self.say(["KICKBACK", ""], 1.2)
            self.sfx("eject")
            self.add(1000, ro["x"], ro["y"] - 30)
        elif tag in ("outL", "outR"):
            if self.lights["special"]:
                self.add(50000, ro["x"], ro["y"] - 30)
                self.lights["special"] = 0
                self.say(["SPECIAL", "50,000"], 1.5)
                self.sfx("special")
            else:
                self.add(500, popup=False)
        elif tag in (10, 11):
            self.lap_sensor(tag)

    def lanes_complete(self):
        reached_five = self.mult == 4
        self.mult = min(5, self.mult + 1)
        self.add(1000)
        for i in range(3):
            self.lights[f"lane{i}"] = 0
        self.sfx("bonus_x")
        self.event("lanes")
        if self.kraken:
            self.kraken.fire(self)
        self.say(["BONUS", "X%d" % self.mult], 1.5)
        if reached_five and not self.table.saucers:
            self.extra_balls += 1
            self.say("EXTRA BALL",1.5)
            self.sfx("extra")
        elif self.table.saucers and self.mult == 5 and not self.lights["extra"]:
            self.lights["extra"] = 2
            self.say(["EXTRA BALL", "IS LIT"], 1.5)

    def lap_sensor(self, tag):
        if self.cfg["trigger"] != "laps":
            return
        side = "L" if tag == 10 else "R"
        self.lights["lapL"] = 1 if side == "L" else 0
        self.lights["lapR"] = 1 if side == "R" else 0
        if self.last_lap and self.last_lap != side:
            self.laps += 0.5
            if self.laps == int(self.laps):
                lap = int(self.laps)
                self.add(1500 * min(lap, 5), 292, 540)
                self.event("lap")
                self.sfx("lap")
                self.say(["LAP %d" % lap, "%d TO GO" % max(0, self.cfg["goal"] - lap)] if lap < self.cfg["goal"] else ["LAP %d" % lap, "TURBO!"], 1.2)
                if lap % self.cfg["goal"] == 0 and not self.mode:
                    self.start_mode()
        self.last_lap = side

    def start_mode(self):
        c = self.cfg
        self.mode = dict(name=c["mode"], left=22.0, mult=c["mode_mult"])
        self.save_left = max(self.save_left, 8.0)
        self.say([c["mode"], "X%d SCORING" % c["mode_mult"]], 2.0, urgent=True)
        self.sfx("mode")

    # ---- saucer / locks / multiball --------------------------------------------
    @property
    def lock_lit(self):
        return self.charge_hits >= self.lock_goal

    def capture_lock(self, sc, b):
        self.charge_hits = 0
        self.add(10000, sc["x"], sc["y"] - 40)
        self.spark(b.x, b.y, self.table.pal["accent"], 24)
        self.sfx("lock")
        if self.locked:
            self.start_multiball(sc)
            return
        # Park this ball off the live field. Serve a fresh one without
        # clearing bonus, mission, lane lights or the player's ball count.
        self.locked.append(b)
        self.balls.remove(b)
        self.auto_serve()
        self.say(["BALL LOCKED", "1 MORE LOCK"], 2, urgent=True)
        self.save_left = max(self.save_left, 8.0)

    def auto_serve(self):
        ball = Ball(*SPAWN)
        ball.state = "play"
        ball.vy = -AUTO_LAUNCH
        self.balls.append(ball)
        self.sfx("launch")

    def on_saucer(self, sc, b):
        if self.table.key == "haunted":
            self.add(20000,292,565)
            self.spark(292,600,self.table.pal["accent"],25)
            self.open_until = self.time
        self.sfx("saucer")
        if self.multiball:
            if self.wizard:
                val = 100000 * self.loop
                self.wizard["total"] += val * self.score_mult()
                self.say(["SUPER", fmt(val)], 1.6, urgent=True)
            elif self.super_lit:
                self.super_lit = False
                val = 150000 * self.loop
                self.shake = 1
                self.say(["SUPER JACK", fmt(val)], 2, urgent=True)
            else:
                self.jackpots += 1
                val = 25000 * self.jackpots
                self.say(["JACKPOT", fmt(val)], 1.8, urgent=True)
            self.add(val, sc["x"], sc["y"] - 40)
            self.sfx("jackpot")
            return
        if self.lights["extra"]:
            self.lights["extra"] = 0
            self.extra_balls += 1
            self.say(["EXTRA BALL", "SHOOT AGAIN"], 2.0, urgent=True)
            self.sfx("extra")
        if self.pending_mb > 0:
            self.pending_mb -= 1
            self.add(2500, sc["x"], sc["y"] - 40)
            self.start_multiball(sc)
        elif all(self.mdone):
            self.add(5000, sc["x"], sc["y"] - 40)
            self.start_wizard(sc)
        elif self.lock_lit:
            self.capture_lock(sc, b)
        elif self.mission is None:
            self.add(2500, sc["x"], sc["y"] - 40)
            self.start_mission()
        else:
            self.add(1000, sc["x"], sc["y"] - 40, bonus=200)

    # ---- missions -------------------------------------------------------------------
    def start_mission(self):
        d = self.missions[self.mission_idx]
        self.mission = dict(d, prog=0, left=float(d["time"]))
        self.save_left = max(self.save_left, 6.0)
        self.say([d["name"][:12], d["short"][:12]], 2.4, urgent=True)
        self.sfx("mode")

    def event(self, name, n=1):
        if self.wizard:
            val = {"bumper": 2500, "target": 10000, "drop": 7500, "spin": 500, "sling": 300,
                   "lap": 15000, "lanes": 20000, "pad": 5000}.get(name, 0) * self.loop
            if val:
                self.score += val
                self.wizard["total"] += val
        if not self.multiball and name == self.lock_event and not self.lock_lit:
            self.charge_hits = min(self.lock_goal, self.charge_hits + n)
            if self.lock_lit:
                self.say(["LOCK LIT", self.cfg["saucer"]], 1.8, urgent=True)
                self.sfx("lock")
        m = self.mission
        if m and m["event"] == name:
            m["prog"] += n
            self.sfx("lane")
            if m["prog"] >= m["goal"]:
                self.mission_done()

    def mission_done(self):
        idx = self.mission_idx
        award = 25000 * (idx + 1) * self.loop
        self.score += award
        self.mdone[idx] = True
        self.mission_idx = min(idx + 1, len(self.missions) - 1)
        self.mission = None
        self.bonus += 2000
        self.sfx("bonus_x")
        self.say(["MISSION DONE", fmt(award)], 2.2, urgent=True)
        self.popups.append([292, 600, 0.9, fmt(award), (255, 255, 100)])
        if self.table.kickback:
            self.kick_armed = True
        n = sum(self.mdone)
        if n < len(self.mdone) and n % 2 == 0:
            self.pending_mb += 1
            self.say([self.cfg["multi"][:12], "IS LIT"], 1.8)
        elif n == len(self.mdone):
            self.say([self.cfg["wizard"][:12], "IS LIT"], 2.0)

    def start_wizard(self, sc):
        self.wizard = dict(left=55.0, total=0)
        self.start_multiball(sc)
        self.say([self.cfg["wizard"][:12], "ALL JACKPOTS"], 2.5, urgent=True)

    def end_wizard(self):
        w = self.wizard
        self.wizard = None
        self.loop += 1
        self.mdone = [False] * len(self.missions)
        self.mission_idx = 0
        self.pending_mb = 0
        self.say(["WIZARD OVER", fmt(w["total"])], 3.0, urgent=True)
        self.add(50000, popup=False)

    def mission_rows(self):
        if self.kraken:
            return self.kraken.rows(self)
        if self.island:
            return self.island.rows(self)
        if self.stadium:
            return self.stadium.rows()
        rows = []
        for i, d in enumerate(self.missions):
            if self.mdone[i]:
                st, det = "done", "DONE"
            elif self.mission and self.mission_idx == i:
                st, det = "active", "%d/%d %2ds" % (self.mission["prog"], d["goal"], max(0, int(self.mission["left"])))
            elif i == self.mission_idx:
                st, det = "next", ""
            else:
                st, det = "todo", ""
            rows.append((d["name"], st, det))
        return rows

    def feature_hint(self):
        if self.kraken:
            return self.kraken.hint()
        if self.island:
            if not self.island.awake:
                return f"REX ASLEEP   DINO HITS {self.island.tags}/{self.island.summon_hits}"
            if self.island.chew:
                return "GET READY FOR THE SPIT!"
            if self.multiball or self.island.final:
                return f"JAWS JACKPOT  {self.island.jackpot:,}"
            return "JAWS OPEN   SHOOT NOW" if self.island.open else "JAWS CLOSED"
        if self.stadium:
            if any(b.state=="pitch" for b in self.balls):
                return "PITCH COMING   GET READY!"
            if self.stadium.final:
                return "WORLD CHAMPIONSHIP"
            return "LOAD ALL BASES FOR MULTIBALL"
        left = math.ceil(self.open_until-self.time)
        if self.table.key == "starlight":
            return f"SHOOT CORE  {left}s  50K + 3X" if left>0 else f"REACTOR SHIELDS  {self.armor}/3"
        if self.table.key == "haunted":
            return f"ENTER HOTEL  {left}s  +20K" if left>0 else "HIT DOORS TO OPEN ELEVATOR"
        if self.combo_until > self.time:
            return f"REPEAT RAMP  {math.ceil(self.combo_until-self.time)}s  50K"
        return "CENTER RAMP   1 LAP + 15K"

    def objective_text(self):
        if self.kraken:
            return self.kraken.objective()
        """(headline, progress 0..1 or None)"""
        if self.island:
            return self.island.objective(self)
        if self.stadium:
            return self.stadium.objective()
        c = self.cfg
        if self.wizard:
            return f"{c['wizard']}! {int(self.wizard['left'])}s", max(0.0, self.wizard["left"] / 55.0)
        if self.multiball:
            if self.super_lit:
                return f"SUPER JACKPOT AT {c['saucer']}", None
            return f"JACKPOT: SHOOT {c['saucer']}", None
        if self.pending_mb:
            return f"MULTIBALL READY: {c['saucer']}", None
        if all(self.mdone):
            return f"FINAL BATTLE: {c['saucer']}", None
        if self.lock_lit:
            return f"SHOOT {c['saucer']} FOR LOCK {len(self.locked)+1}", 1
        if self.mission:
            return self.mission["desc"], self.mission["prog"] / self.mission["goal"]
        return f"SHOOT {c['saucer']}: NEXT MISSION", None

    def start_multiball(self, sc):
        self.multiball = True
        self.jackpots = 0
        self.super_lit = False
        self.save_left = max(self.save_left, 15.0)
        self.say(["MULTIBALL", "3 BALLS"], 2.2, urgent=True)
        self.sfx("multiball")
        self.lights["saucer0"] = 2
        for i in range(3-len(self.balls)):
            nb = self.locked.pop() if self.locked else Ball(sc["x"], sc["y"])
            nb.trail.clear()
            nb.state = "saucer"
            nb.saucer = sc
            nb.saucer_t = (1.1 if self.island else .5) + .55 * (i + 1)
            nb.x, nb.y = sc["x"], sc["y"]
            self.balls.append(nb)

    def eject(self, b):
        if self.island:
            self.island.release(self,b)
            return
        sc = b.saucer
        ox, oy = sc["out"]
        b.state = "play"
        if self.stadium:
            ox = -200 * self.stadium.pitch_side
            self.stadium.pitch_side *= -1
        b.vx = ox + self.rnd.uniform(-60, 60)
        b.vy = oy + self.rnd.uniform(-60, 60)
        b.x, b.y = sc["x"], sc["y"]
        if self.kraken:
            b.y -= 60
            b.vx = 570 if self.kraken.launch_right else -570
            self.kraken.launch_right = not self.kraken.launch_right
            b.chest_safe = self.time+.4
        sc["t_out"] = self.time
        self.sfx("eject")
        self.spark(sc["x"], sc["y"], self.table.pal["accent2"], 10)

    # ---- ball management ----------------------------------------------------------
    def check_balls(self, dt):
        t = self.table
        for b in self.balls[:]:
            if b.state == "waiting":
                if self.time >= b.serve_at:
                    b.state = "play"
                    b.vy = -AUTO_LAUNCH
                    self.sfx("launch")
                continue
            if b.state == "saucer":
                b.saucer_t -= dt
                if b.saucer_t <= 0:
                    self.eject(b)
                continue
            if b.state == "lane":
                b.y = LANE_FLOOR - 16 + self.plunger_pull * 30
                continue
            if b.state != "play":
                continue
            b.trail.append((b.x, b.y))
            if len(b.trail) > 3:
                b.trail.pop(0)
            # settled in the plunger lane again?
            if b.x > 578 and b.y > 1000 and b.speed < 90:
                b.state = "lane"
                b.vx = b.vy = 0
                b.x = LANE_X
                if self.state == "play" and len([x for x in self.balls if x.state != "dead"]) == 1:
                    self.state = "launch"
                continue
            # stuck ball rescue
            if b.speed < 18:
                b.still += dt
                if b.still > 2.5:
                    b.vx += self.rnd.uniform(-300, 300)
                    b.vy += 450 if self.tilted else -380
                    b.still = 0
            else:
                b.still = 0
            if b.y > DRAIN_Y:
                b.state = "dead"
        alive = [b for b in self.balls if b.state != "dead"]
        if len(alive) < len([b for b in self.balls]) and self.state in ("play", "launch"):
            lost = len(self.balls) - len(alive)
            self.balls = alive
            if self.multiball and self.save_left > 0 and not self.tilted:
                # Stagger re-serves so simultaneous drains cannot stack
                # multiple balls at the same point in the shooter lane.
                for i in range(lost):
                    ball = Ball(*SPAWN)
                    ball.state = "waiting"
                    ball.serve_at = self.time + .25 + .45 * i
                    self.balls.append(ball)
                self.sfx("saved")
                return
            if self.kraken and len(alive)<2:
                self.kraken.end_treasure(self)
            if not alive:
                if self.wizard:
                    self.end_wizard()
                self.ball_lost()
            elif len(alive) == 1 and self.multiball:
                self.multiball = False
                self.lights["saucer0"] = 0
                if self.wizard:
                    self.end_wizard()
                else:
                    self.say(["MULTIBALL", "OVER"], 1.4)
            else:
                self.sfx("drain")

    def ball_lost(self):
        self.sfx("drain")
        if self.save_left > 0 and not self.tilted:
            self.say(["BALL SAVED", ""], 1.6, urgent=True)
            self.sfx("saved")
            self.ball_saved = True
            self.save_left = 0.0
            b = Ball(*SPAWN)
            b.state = "lane"
            self.balls = [b]
            self.state = "launch"
            self.charge = 0.0
            self.multiball = False
            return
        self.state = "bonus"
        self.state_t = 0.0
        self.bonus_tally = None
        self.multiball = False
        self.mode = None
        self.mission = None
        self.wizard = None

    # ---- end of ball bonus --------------------------------------------------------
    def update_bonus(self, dt):
        if self.bonus_tally is None:
            self.bonus_tally = dict(phase=0, shown=0, total=0 if self.tilted else self.bonus * self.mult)
            if self.tilted:
                self.say(["NO BONUS", "TILTED"], 1.6, urgent=True)
            else:
                self.say(["BONUS", "%s X%d" % (fmt(self.bonus), self.mult)], 2.0, urgent=True)
        bt = self.bonus_tally
        if self.state_t > 2.6:
            self.score += bt["total"]
            self.finish_ball()

    def finish_ball(self):
        self.bonus_tally = None
        if self.extra_balls > 0:
            self.extra_balls -= 1
            self.shoot_again = True
            self.new_ball()
            return
        if self.ball_no >= self.balls_total:
            self.state = "gameover"
            self.state_t = 0.0
            self.say(["GAME OVER", ""], 5.0, urgent=True)
            self.sfx("gameover")
            return
        self.ball_no += 1
        self.new_ball()

    # ---- what the HUD shows ---------------------------------------------------------
    def dmd_lines(self):
        """Lines for the dot-matrix display: list of (text, y, x)."""
        if self.msgs:
            lines, left = self.msgs[0]
            blink = int(self.time * 6) % 2 == 0 or left > 0.35
            out = []
            ys = (3, 13) if len(lines) <= 2 else (0, 8, 16)
            for text, y in zip(lines, ys):
                if blink:
                    out.append((text[:12], y, None))
            return out
        a = f"BALL {self.ball_no}"
        b = f"X{self.mult}"
        top = a + " " * max(1, 12 - len(a) - len(b)) + b
        ticker = self.ticker()
        return [(top, 0, None), (fmt(self.score).rjust(12) if len(fmt(self.score)) < 12 else fmt(self.score), 8, None), (ticker, 16, None)]

    def ticker(self):
        if self.kraken and self.state=="play":
            if self.kraken.live:
                return f"{len(self.kraken.live)} ARMS LEFT"
            if self.multiball:
                return "TREASURE!"
            return f"HEAD {math.ceil(self.kraken.left)}s"
        if self.state == "launch":
            return "HOLD LAUNCH"
        if self.island:
            if not self.island.awake:
                return f"HITS {self.island.tags}/{self.island.summon_hits}"
            return f"EXTINCT {int(self.island.final)}s" if self.island.final else f"FEED {self.island.feeds%3}/3"
        if self.stadium:
            if self.stadium.final:
                return f"WORLD {int(self.stadium.final)}s"
            return f"IN {min(9,self.stadium.innings+1)} RUNS {self.stadium.runs}"[:12]
        if self.mode:
            return f"{self.mode['name'][:7]} {int(self.mode['left']):2d}"[:12]
        if self.wizard:
            return f"WIZARD {int(self.wizard['left']):2d}"
        if self.multiball:
            return "JACKPOT!"
        if self.mission:
            m = self.mission
            return f"{m['name'][:6]} {m['prog']}/{m['goal']}"[:12]
        return self.table.name[:12]
