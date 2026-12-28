"""8-ball rules, turn flow, and the CPU shot planner."""
import math
import random

import physics as P
from physics import R, W, H, World, Ball

POCKET_SCALE = [1.15, 1.0, 0.9]
POWER_PERIOD = [1.9, 1.35, 0.95]
SHOT_ERR = [0.6, 1.0, 1.6]
CPU_SIGMA = {1: 0.018, 2: 0.008, 3: 0.0035}
CPU_NAMES = {1: "CPU EZ", 2: "CPU", 3: "CPU PRO"}


def kind(n):
    return "solid" if 1 <= n <= 7 else "stripe" if 9 <= n <= 15 else None


def tri(t):
    t = t % 2.0
    return t if t < 1 else 2 - t


def judge(world, group, on_before, break_shot):
    """Apply the 8-ball rules to a finished shot. Returns dict(foul, keep, assign, end, respot8)."""
    pocketed = list(world.pocketed)
    scratch = 0 in pocketed
    pk = [n for n in pocketed if n != 0]
    foul = None
    if world.first is None:
        foul = "NO BALL HIT"
    elif group is None:
        if world.first == 8 and not break_shot:
            foul = "HIT THE 8 FIRST"
    else:
        mine = [n for n in on_before if n != 0 and kind(n) == group]
        allowed = set(mine) or {8}
        if world.first not in allowed:
            foul = "WRONG BALL"
    if scratch:
        foul = "SCRATCH"
    if not foul and not pk and not world.cushion:
        foul = "NO RAIL"
    out = dict(foul=foul, keep=False, assign=None, end=None, respot8=False)
    if 8 in pk:
        if break_shot:
            out["respot8"] = True
        else:
            cleared = group is not None and not [n for n in on_before if n not in (0, 8) and kind(n) == group]
            out["end"] = "win" if (cleared and not foul) else "lose"
            return out
    others = [n for n in pk if n != 8]
    if not foul and others:
        if group is None:
            out["keep"] = True
            if not break_shot:
                out["assign"] = kind(others[0])
        else:
            out["keep"] = any(kind(n) == group for n in others)
    return out


class Match:
    def __init__(self, settings, sfx, rng=None):
        self.sfx = sfx
        self.rng = rng or random.Random()
        self.diff = settings["diff"]
        cpu = settings["cpu"]
        self.players = [dict(name="PLAYER 1", cpu=0, group=None),
                        dict(name=(CPU_NAMES[cpu] if cpu else "PLAYER 2"), cpu=cpu, group=None)]
        self.cur = 0
        self.world = World(P.rack(self.rng), POCKET_SCALE[self.diff], seed=self.rng.randrange(1 << 30))
        self.phase = "place"
        self.time = 0.0
        self.break_shot = True
        self.angle = 0.0
        self.spin_a = 0.0
        self.spin_b = 0.0
        self.power_val = 0.0
        self.sweep_t = 0.0
        self.msg = ""
        self.msg2 = ""
        self.msg_t = 0.0
        self.winner = None
        self.win_reason = ""
        self.hold = 0.0
        self.accum = 0.0
        self.on_before = set()
        self.plan = None
        self.cpu_t = 0.0
        self.last_shot = None
        self.in_hand_anywhere = False
        self.shots = 0
        self.fouls = [0, 0]
        self.begin_turn(first=True)

    # ---- helpers ---------------------------------------------------------------
    @property
    def cue(self):
        return self.world.cue

    @property
    def pl(self):
        return self.players[self.cur]

    def remaining(self, group):
        return [b.n for b in self.world.balls if b.state == 0 and kind(b.n) == group]

    def on_table(self):
        return {b.n for b in self.world.balls if b.state == 0}

    def targets(self):
        grp = self.pl["group"]
        balls = [b for b in self.world.balls if b.state == 0 and b.n != 0]
        if grp is None:
            return [b for b in balls if b.n != 8]
        mine = [b for b in balls if kind(b.n) == grp]
        return mine or [b for b in balls if b.n == 8]

    def free_spot(self, x, y, ignore=None):
        for b in self.world.balls:
            if b is ignore or b.state != 0:
                continue
            if (b.x - x) ** 2 + (b.y - y) ** 2 < (2 * R + 1) ** 2:
                return False
        return True

    # ---- turn flow --------------------------------------------------------------
    def begin_turn(self, first=False):
        cue = self.cue
        if cue.state != 0:
            cue.state = 0
            cue.vx = cue.vy = 0.0
            cue.x, cue.y = P.HEAD_X, H / 2
            if not self.free_spot(cue.x, cue.y, cue):
                cue.x = P.HEAD_X - 40
        self.world.reset_turn()
        self.on_before = self.on_table()
        self.spin_a = self.spin_b = 0.0
        self.sweep_t = 0.0
        self.power_val = 0.0
        if self.break_shot or self.in_hand_anywhere:
            self.phase = "place"
            if self.break_shot:
                cue.x, cue.y = P.HEAD_X, H / 2
        else:
            self.phase = "aim"
            self.aim_at_nearest()
        if self.pl["cpu"]:
            self.phase = "cpu"
            self.cpu_t = 0.0
            self.plan = self.plan_shot()

    def aim_at_nearest(self):
        cue = self.cue
        ts = self.targets()
        if ts:
            t = min(ts, key=lambda b: (b.x - cue.x) ** 2 + (b.y - cue.y) ** 2)
            self.angle = math.atan2(t.y - cue.y, t.x - cue.x)

    def help_lines(self):
        ph = self.phase
        if ph == "place":
            return [("PLACE THE CUE BALL", True), ("D-PAD: MOVE", False), ("A / SPACE: SET", False)]
        if ph == "aim":
            return [("AIM THE SHOT", True), ("LEFT/RIGHT: AIM", False), ("Q/E OR LB/RB: FINE", False), ("Y / TAB: SPIN", False), ("A / SPACE: SHOOT", False)]
        if ph == "spin":
            return [("CHOOSE SPIN", True), ("D-PAD: HIT POINT", False), ("UP: FOLLOW", False), ("DOWN: DRAW", False), ("A / Y: DONE", False)]
        if ph == "power":
            return [("STOP THE POWER", True), ("A / SPACE: SHOOT", False), ("HARDER = WILDER", False)]
        if ph == "cpu":
            return [("CPU IS SHOOTING", True)]
        return [("", False)]

    # ---- per-frame --------------------------------------------------------------------
    def update(self, dt, held, pressed):
        self.time += dt
        if self.msg_t > 0:
            self.msg_t -= dt
        ph = self.phase
        dx = (1 if held["right"] else 0) - (1 if held["left"] else 0)
        dy = (1 if held["down"] else 0) - (1 if held["up"] else 0)
        if dx or dy:
            self.hold = min(1.0, self.hold + dt * 1.5)
        else:
            self.hold = 0.0
        cue = self.cue
        if ph == "place":
            sp = 90 + 220 * self.hold
            nx = cue.x + dx * sp * dt
            ny = cue.y + dy * sp * dt
            maxx = P.HEAD_X if self.break_shot else W - R
            nx = max(R, min(maxx, nx))
            ny = max(R, min(H - R, ny))
            if self.free_spot(nx, ny, cue):
                cue.x, cue.y = nx, ny
            elif self.free_spot(nx, cue.y, cue):
                cue.x = nx
            elif self.free_spot(cue.x, ny, cue):
                cue.y = ny
            if pressed["ok"]:
                self.phase = "aim"
                self.aim_at_nearest() if not self.break_shot else self.aim_break()
                self.sfx("lock")
        elif ph == "aim":
            fine = (1 if held["hr"] else 0) - (1 if held["hl"] else 0)
            self.angle += dx * dt * (0.25 + 1.3 * self.hold) + fine * dt * 0.1
            if pressed["spin"]:
                self.phase = "spin"
                self.sfx("lock")
            elif pressed["ok"]:
                self.phase = "power"
                self.sweep_t = 0.0
                self.sfx("lock")
        elif ph == "spin":
            self.spin_b = max(-1.0, min(1.0, self.spin_b + dx * dt * 1.4))
            self.spin_a = max(-1.0, min(1.0, self.spin_a - dy * dt * 1.4))
            if hypot2(self.spin_a, self.spin_b) > 1.0:
                k = 1.0 / math.sqrt(hypot2(self.spin_a, self.spin_b))
                self.spin_a *= k
                self.spin_b *= k
            if pressed["spin"] or pressed["ok"]:
                self.phase = "aim"
                self.sfx("lock")
        elif ph == "power":
            self.sweep_t += dt
            self.power_val = tri(self.sweep_t / POWER_PERIOD[self.diff])
            if pressed["ok"]:
                self.fire(self.power_val)
        elif ph == "cpu":
            self.update_cpu(dt)
        elif ph == "roll":
            self.run_roll(dt * (2.5 if held["ok"] else 1.0))
        elif ph == "result":
            if self.msg_t <= 0 or pressed["ok"]:
                self.next_turn()

    def aim_break(self):
        c = self.cue
        self.angle = math.atan2(H / 2 - c.y, P.FOOT[0] - c.x)

    def fire(self, power, noise=None):
        speed = 150 + (2850 if self.break_shot else 1350) * power     # the break gets a much bigger hit
        err = self.rng.gauss(0, (0.0012 + 0.011 * power * power) * SHOT_ERR[self.diff]) if noise is None else noise
        off = math.hypot(self.spin_a, self.spin_b)
        if off > 0.8:                                 # miscue
            err += self.rng.uniform(-0.06, 0.06) * (off - 0.8) * 5
        self.last_shot = (self.angle, power)
        self.world.shoot(self.angle + err, speed, self.spin_a, self.spin_b)
        self.on_before = self.on_table()
        self.phase = "roll"
        self.accum = 0.0
        self.sfx("cue", 0.4 + 0.6 * power)

    def run_roll(self, dt):
        w = self.world
        self.accum += dt
        step = 1 / 240.0
        n = 0
        while self.accum >= step and n < 50:
            self.accum -= step
            w.step(step)
            n += 1
            if not w.moving:
                break
        for ev in w.events:
            if ev[0] == "ball":
                self.sfx("click", ev[1])
            elif ev[0] == "cushion":
                self.sfx("cushion", ev[1])
            elif ev[0] == "pocket":
                self.sfx("pocket", 0.6 + 0.4 * ev[2])
        w.events.clear()
        if not w.moving:
            self.resolve()

    # ---- rules after a shot -----------------------------------------------------------------
    def resolve(self):
        w = self.world
        res = judge(w, self.pl["group"], self.on_before, self.break_shot)
        me, other = self.cur, 1 - self.cur
        self.shots += 1
        pk = [n for n in w.pocketed if n != 0]
        if res["respot8"]:
            for b in w.balls:
                if b.n == 8:
                    b.state = 0
                    b.vx = b.vy = 0
                    b.x, b.y = P.FOOT[0], P.FOOT[1]
                    k = 0
                    while not self.free_spot(b.x, b.y, b) and k < 20:
                        b.x += 2 * R + 1
                        k += 1
        if res["end"]:
            self.phase = "gameover"
            if res["end"] == "win":
                self.winner = me
                self.win_reason = "SANK THE 8-BALL"
            else:
                self.winner = other
                self.win_reason = f"{self.pl['name']} " + ("FOULED ON THE 8-BALL" if res["foul"] else "SANK THE 8 TOO EARLY")
            self.sfx("win")
            return
        if res["assign"]:
            self.pl["group"] = res["assign"]
            self.players[other]["group"] = "stripe" if res["assign"] == "solid" else "solid"
            self.msg2 = f"{self.pl['name']} HAS {res['assign'].upper()}S"
        else:
            self.msg2 = ""
        self.break_shot = False
        if res["foul"]:
            self.fouls[me] += 1
            self.msg = "FOUL: " + res["foul"]
            self.msg2 = f"{self.players[other]['name']}: BALL IN HAND"
            self.in_hand_anywhere = True
            self.cur = other
            self.sfx("foul")
        elif res["keep"]:
            self.in_hand_anywhere = False
            self.msg = "NICE SHOT!" if len(pk) < 2 else f"{len(pk)} BALLS DOWN!"
        else:
            self.in_hand_anywhere = False
            self.msg = "NO LUCK"
            self.cur = other
        self.msg_t = 1.8
        self.phase = "result"

    def next_turn(self):
        self.msg_t = 0
        self.begin_turn()

    # ---- CPU --------------------------------------------------------------------------------------
    def update_cpu(self, dt):
        self.cpu_t += dt
        plan = self.plan
        cue = self.cue
        t = self.cpu_t
        if plan.get("place") and t < 0.7:
            k = min(1.0, t / 0.6)
            sx, sy = plan["from"]
            cue.x = sx + (plan["place"][0] - sx) * k
            cue.y = sy + (plan["place"][1] - sy) * k
            return
        t0 = 0.7 if plan.get("place") else 0.0
        if t < t0 + 0.9:
            k = min(1.0, (t - t0) / 0.8)
            self.angle = plan["start_angle"] + (plan["angle"] - plan["start_angle"]) * k
            self.spin_a = plan["spin_a"] * k
            self.spin_b = plan["spin_b"] * k
            self.power_val = 0.0
        elif t < t0 + 1.7:
            self.power_val = plan["power"] * min(1.0, (t - t0 - 0.9) / 0.7)
        else:
            self.angle = plan["angle"]
            self.fire(plan["power"], noise=plan["err"])

    def plan_shot(self):
        cue = self.cue
        rng = self.rng
        lvl = self.pl["cpu"]
        sigma = CPU_SIGMA[lvl]
        plan = dict(place=None, spin_a=0.0, spin_b=0.0, err=rng.gauss(0, sigma))
        plan["from"] = (cue.x, cue.y)
        if self.break_shot:
            cue.y = H / 2 + rng.uniform(-50, 50)
            plan["place"] = (P.HEAD_X - rng.uniform(0, 30), cue.y)
            plan["from"] = (P.HEAD_X, H / 2)
            ang = math.atan2(H / 2 - plan["place"][1], P.FOOT[0] - plan["place"][0])
            plan.update(angle=ang, power=0.97, start_angle=0.0)
            cue.x, cue.y = plan["from"]
            return plan
        targets = self.targets()
        if self.in_hand_anywhere:
            best = None
            for gx in range(1, 9):
                for gy in range(1, 4):
                    px, py = gx * W / 9.0, gy * H / 4.0
                    if not self.free_spot(px, py, cue):
                        continue
                    c = self.candidates((px, py), targets)
                    if c and (best is None or c[0][0] > best[0]):
                        best = (c[0][0], (px, py))
            if best is None:
                best = (0, (W * 0.3, H / 2))
            plan["place"] = best[1]
            cx, cy = best[1]
        else:
            cx, cy = cue.x, cue.y
        cands = self.candidates((cx, cy), targets)
        n_sim = {1: 1, 2: 3, 3: 6}[lvl]
        chosen = None
        grp = self.pl["group"]
        for score, ang, power, tb, pk in cands[:n_sim]:
            ok = self.sim_ok((cx, cy), ang, power, grp)
            if ok:
                chosen = (ang, power)
                break
        if chosen is None and cands and lvl == 1:
            chosen = (cands[0][1], cands[0][2])
        if chosen is None:
            # safety: tap the nearest legal ball
            t = min(targets, key=lambda b: (b.x - cx) ** 2 + (b.y - cy) ** 2)
            ang = math.atan2(t.y - cy, t.x - cx)
            chosen = (ang, 0.42 + rng.uniform(0, 0.15))
        plan["angle"], plan["power"] = chosen
        plan["power"] = max(0.15, min(1.0, plan["power"] * (1 + rng.gauss(0, 0.05))))
        plan["start_angle"] = self.angle
        if plan["place"]:
            plan["from"] = (cue.x, cue.y)
        return plan

    def candidates(self, cue_pos, targets):
        cx, cy = cue_pos
        balls = [b for b in self.world.balls if b.state == 0 and b.n != 0]
        out = []
        pockets = [(px, py) for px, py, _ in P.POCKETS]
        for tb in targets:
            for pi, (px, py) in enumerate(pockets):
                aim_x = px + (W / 2 - px) * 0.0
                aim_y = py + (H / 2 - py) * 0.0
                ux, uy = aim_x - tb.x, aim_y - tb.y
                d2 = math.hypot(ux, uy)
                if d2 < 1:
                    continue
                ux, uy = ux / d2, uy / d2
                gx, gy = tb.x - ux * 2 * R, tb.y - uy * 2 * R
                if not (R <= gx <= W - R and R <= gy <= H - R):
                    continue
                vx, vy = gx - cx, gy - cy
                d1 = math.hypot(vx, vy)
                if d1 < 2 * R:
                    continue
                cos = (vx * ux + vy * uy) / d1
                if cos < 0.3:
                    continue
                if not self.clear((cx, cy), (gx, gy), balls, tb) or not self.clear((tb.x, tb.y), (aim_x, aim_y), balls, tb):
                    continue
                score = cos * 100 - (d1 + d2) * 0.04
                v = 260 + 0.62 * (d1 + d2) + 160 * (1 - cos)
                power = max(0.2, min(1.0, (v - 150) / 1350.0))
                out.append((score, math.atan2(vy, vx), power, tb, pi))
        out.sort(key=lambda c: -c[0])
        return out

    @staticmethod
    def clear(a, b, balls, ignore):
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        for o in balls:
            if o is ignore:
                continue
            if abs(o.x - ax) < 1 and abs(o.y - ay) < 1:
                continue
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((o.x - ax) * dx + (o.y - ay) * dy) / L2))
            px, py = ax + dx * t, ay + dy * t
            if (o.x - px) ** 2 + (o.y - py) ** 2 < (2 * R - 1.0) ** 2:
                return False
        return True

    def sim_ok(self, cue_pos, ang, power, grp):
        balls = [b.copy() for b in self.world.balls]
        w = World(balls, POCKET_SCALE[self.diff], seed=1)
        c = w.cue
        if c.state != 0:
            c.state = 0
        c.x, c.y = cue_pos
        before = {b.n for b in balls if b.state == 0}
        w.shoot(ang, 150 + 1350 * power)
        w.run(dt=1 / 90.0, max_t=14.0)
        res = judge(w, grp, before, False)
        if res["foul"]:
            return False
        if res["end"] == "lose":
            return False
        return res["keep"] or res["end"] == "win"


def hypot2(a, b):
    return a * a + b * b
