"""Top-down ten-pin physics. Units are inches; x across the lane (0 = centre), y down the lane from the foul line."""
import math
import random

LANE_W = 41.5
HALF = LANE_W / 2
GUT = 9.25
PIT_Y = 790.0
HEAD_Y = 720.0
ROW = 10.392
BALL_R = 4.25
PIN_R = 2.4
BALL_M = 16.0
PIN_M = 3.6
PIN_FRICTION = 260.0
FALL_R = 3.3
E_BALL = 0.55
E_PIN = 0.5


class Pin:
    __slots__ = ("n", "x", "y", "vx", "vy", "state", "t", "dir")

    def __init__(self, n, x, y):
        self.n = n
        self.x = x
        self.y = y
        self.vx = self.vy = 0.0
        self.state = 0          # 0 standing, 1 knocked and sliding, 2 gone
        self.t = 0.0
        self.dir = 1

    def copy(self):
        p = Pin(self.n, self.x, self.y)
        p.vx, p.vy, p.state, p.t, p.dir = self.vx, self.vy, self.state, self.t, self.dir
        return p


def rack():
    pins, n = [], 1
    for r in range(4):
        for i in range(r + 1):
            pins.append(Pin(n, (i - r / 2) * 12.0, HEAD_Y + r * ROW))
            n += 1
    return pins


class Roll:
    """One delivery of the ball. Call step(dt) until .done."""

    def __init__(self, pins, x, angle, speed, hook, seed=None):
        self.pins = pins
        self.rng = random.Random(seed)
        self.x = x
        self.y = -30.0
        self.vx = speed * math.sin(angle)
        self.vy = speed * math.cos(angle)
        self.speed0 = speed
        self.hook = hook
        self.state = "roll"     # roll | gutter | pit
        self.t = 0.0
        self.t_end = None
        self.hits = 0
        self.spin = 0.0
        self.events = []        # (kind, strength) for sound effects

    # ---------------------------------------------------------------------
    @property
    def done(self):
        if self.t > 14:
            return True
        if self.t_end is None:
            return False
        moving = any(p.state == 1 for p in self.pins)
        return (not moving) or self.t - self.t_end > 3.5

    def knocked(self):
        return [p for p in self.pins if p.state != 0]

    def _collide(self, a_pos, a_vel, ma, ra, b, mb, rb, knock_limit):
        """Circle-circle impulse. a_pos/a_vel are mutable lists; b is a Pin. Returns approach speed or 0."""
        dx = b.x - a_pos[0]
        dy = b.y - a_pos[1]
        d2 = dx * dx + dy * dy
        rr = ra + rb
        if d2 >= rr * rr or d2 < 1e-9:
            return 0.0
        d = math.sqrt(d2)
        nx, ny = dx / d, dy / d
        vn = (a_vel[0] - b.vx) * nx + (a_vel[1] - b.vy) * ny
        if vn <= 0:
            return 0.0
        if vn < knock_limit and b.state == 0:
            return -1.0               # a gentle touch: the pin just wobbles
        # a little randomness so identical shots are not identical outcomes
        j = self.rng.uniform(-0.06, 0.06)
        cj, sj = math.cos(j), math.sin(j)
        nx, ny = nx * cj - ny * sj, nx * sj + ny * cj
        pen = rr - d
        tot = ma + mb
        a_pos[0] -= nx * pen * mb / tot
        a_pos[1] -= ny * pen * mb / tot
        b.x += nx * pen * ma / tot
        b.y += ny * pen * ma / tot
        e = E_BALL if ma == BALL_M else E_PIN
        imp = -(1 + e) * vn / (1 / ma + 1 / mb)
        a_vel[0] += imp * nx / ma
        a_vel[1] += imp * ny / ma
        b.vx -= imp * nx / mb
        b.vy -= imp * ny / mb
        return vn

    def _knock(self, p):
        if p.state == 0:
            p.state = 1
            p.t = 0.0
        p.dir = 1 if (p.vx + self.rng.uniform(-5, 5)) >= 0 else -1

    # ---------------------------------------------------------------------
    def step(self, dt):
        self.t += dt
        pins = self.pins
        if self.state != "pit":
            if self.state == "roll":
                ramp = min(1.0, max(0.0, (self.y - 120.0) / 300.0))
                sp = max(150.0, math.hypot(self.vx, self.vy))
                self.vx += self.hook * 9.0 * ramp * dt * (300.0 / sp)
                if abs(self.x) > HALF + 0.3 and self.y > 0:
                    self.state = "gutter"
                    self.vx = 0.0
                    self.events.append(("gutter", 1.0))
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.spin += math.hypot(self.vx, self.vy) * dt / BALL_R
            if self.state == "gutter":
                self.x = math.copysign(HALF + GUT * 0.55, self.x)
            if self.y > PIT_Y:
                self.state = "pit"
                self.vx = self.vy = 0.0
                if self.t_end is None:
                    self.t_end = self.t
            elif self.y > 640 and math.hypot(self.vx, self.vy) < 40:
                self.state = "pit"          # ball died on the deck
                self.vx = self.vy = 0.0
                if self.t_end is None:
                    self.t_end = self.t
        # ball vs pins
        if self.state == "roll" and self.y > HEAD_Y - 20:
            pos = [self.x, self.y]
            vel = [self.vx, self.vy]
            for p in pins:
                if p.state == 2:
                    continue
                v = self._collide(pos, vel, BALL_M, BALL_R, p, PIN_M, PIN_R + (FALL_R * min(1.0, p.t / 0.1) if p.state == 1 else 0.0), 0.0)
                if v > 0:
                    self._knock(p)
                    self.hits += 1
                    self.events.append(("pin", min(1.0, v / 300.0)))
            self.x, self.y = pos
            self.vx, self.vy = vel
        # pins moving / pin vs pin
        moving = [p for p in pins if p.state == 1]
        if moving:
            for p in moving:
                p.t += dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                sp = math.hypot(p.vx, p.vy)
                dec = globals()['PIN_FRICTION'] * dt
                if sp <= dec:
                    p.vx = p.vy = 0.0
                    p.state = 2
                else:
                    k = (sp - dec) / sp
                    p.vx *= k
                    p.vy *= k
                if p.y > PIT_Y or abs(p.x) > HALF + GUT or p.y < 400:
                    p.state = 2
            for a in moving:
                if a.state != 1:
                    continue
                for b in pins:
                    if b is a or b.state == 2:
                        continue
                    if b.state == 1 and id(b) < id(a):
                        continue
                    pos = [a.x, a.y]
                    vel = [a.vx, a.vy]
                    ra = PIN_R + FALL_R * min(1.0, a.t / 0.1)
                    rb = PIN_R + (FALL_R * min(1.0, b.t / 0.1) if b.state == 1 else 0.0)
                    v = self._collide(pos, vel, PIN_M, ra, b, PIN_M, rb, 15.0)
                    if v > 0:
                        a.x, a.y = pos
                        a.vx, a.vy = vel
                        self._knock(b)
                        self._knock(a)
                        if v > 60:
                            self.events.append(("pin", min(1.0, v / 300.0) * 0.6))


def simulate(pins, x, angle, speed, hook, dt=1 / 180.0, seed=1):
    """Run a whole delivery on copies of the pins; returns the Roll object (for the CPU)."""
    r = Roll([p.copy() for p in pins], x, angle, speed, hook, seed)
    while not r.done:
        r.step(dt)
    return r
