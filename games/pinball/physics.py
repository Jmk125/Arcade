"""Pinball physics: a ball (circle) against line segments, circles and swinging flippers.

Units: the table is 620 x 1100 units, y points DOWN, the ball radius is 15 units.
Nothing here needs pygame, so it can be tested on its own.
"""
import math

R = 15.0                  # ball radius
GRAVITY = 1160.0          # units / s^2 (table tilt)
MAX_SPEED = 2850.0
DRAG = 0.10               # velocity damping per second
SLING_KICK = 900.0
AUTO_LAUNCH = 2450.0
LAUNCH_MIN = 1440.0
CELL = 64


class Seg:
    """A wall. kind: wall | sling | gate (one-way) | target | drop | rubber"""

    def __init__(self, a, b, e=0.45, kind="wall", tag=None, allow=None, visible=True):
        self.a, self.b = a, b
        self.e = e
        self.kind = kind
        self.tag = tag
        self.allow = allow          # gate: direction the ball may pass in (unit vector)
        self.active = True
        self.visible = visible
        self.flash = 0.0
        self.minx, self.maxx = min(a[0], b[0]), max(a[0], b[0])
        self.miny, self.maxy = min(a[1], b[1]), max(a[1], b[1])


class Post:
    """A fixed circle: rubber post or pop bumper."""

    def __init__(self, x, y, r, e=0.55, kind="post", tag=None, kick=0.0):
        self.x, self.y, self.r = x, y, r
        self.e = e
        self.kind = kind            # post | bumper
        self.tag = tag
        self.kick = kick
        self.flash = 0.0


class Flipper:
    def __init__(self, x, y, side, length=104.0, r0=15.0, r1=8.5, rest=0.50, up=-0.50,
                 up_speed=24.0, down_speed=10.0):
        self.x, self.y = x, y
        self.side = side            # +1 = left flipper (points right), -1 = right flipper (points left)
        self.length, self.r0, self.r1 = length, r0, r1
        self.rest, self.up = rest, up
        self.up_speed, self.down_speed = up_speed, down_speed
        self.angle = rest
        self.omega = 0.0            # rad/s of theta
        self.pressed = False

    def direction(self, theta=None):
        t = self.angle if theta is None else theta
        return (self.side * math.cos(t), math.sin(t))

    def tip(self):
        dx, dy = self.direction()
        return (self.x + dx * self.length, self.y + dy * self.length)

    def update(self, dt):
        target = self.up if self.pressed else self.rest
        speed = self.up_speed if self.pressed else self.down_speed
        old = self.angle
        if self.angle < target:
            self.angle = min(target, self.angle + speed * dt)
        elif self.angle > target:
            self.angle = max(target, self.angle - speed * dt)
        self.omega = (self.angle - old) / dt


class Ball:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.state = "play"         # play | lane | saucer | dead
        self.inside = set()         # sensors the ball is currently inside
        self.saucer = None
        self.saucer_t = 0.0
        self.still = 0.0
        self.angle = 0.0            # for the little rolling highlight
        self.trail = []

    @property
    def speed(self):
        return math.hypot(self.vx, self.vy)


class World:
    def __init__(self):
        self.segs = []
        self.posts = []
        self.flippers = []
        self.grid = {}
        self.built = False

    # ---- building --------------------------------------------------------
    def add_seg(self, a, b, **kw):
        s = Seg(a, b, **kw)
        self.segs.append(s)
        return s

    def add_poly(self, pts, closed=False, **kw):
        out = []
        n = len(pts)
        for i in range(n - (0 if closed else 1)):
            out.append(self.add_seg(pts[i], pts[(i + 1) % n], **kw))
        return out

    def add_arc(self, cx, cy, r, a0, a1, steps, **kw):
        """Arc from angle a0 to a1 (degrees, 0 = +x, 90 = +y/down)."""
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        return self.add_poly(pts, **kw)

    def add_post(self, x, y, r, **kw):
        p = Post(x, y, r, **kw)
        self.posts.append(p)
        return p

    def add_flipper(self, *a, **kw):
        f = Flipper(*a, **kw)
        self.flippers.append(f)
        return f

    def build(self):
        self.grid = {}
        m = R + 10
        for s in self.segs:
            for cx in range(int((s.minx - m) // CELL), int((s.maxx + m) // CELL) + 1):
                for cy in range(int((s.miny - m) // CELL), int((s.maxy + m) // CELL) + 1):
                    self.grid.setdefault((cx, cy), []).append(s)
        for p in self.posts:
            rr = p.r + m
            for cx in range(int((p.x - rr) // CELL), int((p.x + rr) // CELL) + 1):
                for cy in range(int((p.y - rr) // CELL), int((p.y + rr) // CELL) + 1):
                    self.grid.setdefault((cx, cy), []).append(p)
        self.built = True

    # ---- simulation ------------------------------------------------------
    def step(self, ball, dt, gravity=GRAVITY):
        """Advance one ball by dt. Returns a list of hit events: (kind, obj, impact_speed)."""
        hits = []
        if ball.state != "play":
            return hits
        ball.vy += gravity * dt
        d = 1.0 - DRAG * dt
        ball.vx *= d
        ball.vy *= d
        sp = math.hypot(ball.vx, ball.vy)
        if sp > MAX_SPEED:
            k = MAX_SPEED / sp
            ball.vx *= k
            ball.vy *= k
        ball.x += ball.vx * dt
        ball.y += ball.vy * dt

        for obj in self.grid.get((int(ball.x // CELL), int(ball.y // CELL)), ()):
            if isinstance(obj, Seg):
                self._seg(ball, obj, hits)
            else:
                self._post(ball, obj, hits)
        for f in self.flippers:
            self._flipper(ball, f, hits)
        return hits

    def _seg(self, ball, s, hits):
        if not s.active:
            return
        px, py = ball.x, ball.y
        if px < s.minx - R or px > s.maxx + R or py < s.miny - R or py > s.maxy + R:
            return
        ax, ay = s.a
        dx, dy = s.b[0] - ax, s.b[1] - ay
        l2 = dx * dx + dy * dy
        t = ((px - ax) * dx + (py - ay) * dy) / l2 if l2 else 0.0
        t = 0.0 if t < 0 else 1.0 if t > 1 else t
        cx, cy = ax + dx * t, ay + dy * t
        nx, ny = px - cx, py - cy
        d2 = nx * nx + ny * ny
        if d2 >= R * R:
            return
        d = math.sqrt(d2)
        if d < 1e-6:                              # exactly on the line: use the line's normal
            ln = math.sqrt(l2) or 1.0
            nx, ny, d = -dy / ln, dx / ln, 0.0
        else:
            nx, ny = nx / d, ny / d
        if s.kind == "gate":
            if ball.vx * s.allow[0] + ball.vy * s.allow[1] >= 0:
                return                            # moving the allowed way: pass straight through
        ball.x += nx * (R - d)
        ball.y += ny * (R - d)
        vn = ball.vx * nx + ball.vy * ny
        if vn < 0:
            impact = -vn
            e = s.e if impact > 90 else 0.0
            if s.kind == "sling" and impact > 160:
                # Glancing contacts get less of the coil's full kick.
                out = max(e * impact, SLING_KICK * min(1.0, .72 + impact / 2000))
                ball.vx += (out - vn) * nx
                ball.vy += (out - vn) * ny
                s.flash = 0.18
                hits.append(("sling", s, impact))
                return
            ball.vx -= (1 + e) * vn * nx
            ball.vy -= (1 + e) * vn * ny
            if impact > 120 and s.kind in ("target", "drop", "wall", "rubber", "gate"):
                hits.append((s.kind, s, impact))
            elif impact > 120:
                hits.append((s.kind, s, impact))

    def _post(self, ball, p, hits):
        dx, dy = ball.x - p.x, ball.y - p.y
        rr = R + p.r
        d2 = dx * dx + dy * dy
        if d2 >= rr * rr:
            return
        d = math.sqrt(d2) or 1e-6
        nx, ny = dx / d, dy / d
        ball.x = p.x + nx * rr
        ball.y = p.y + ny * rr
        vn = ball.vx * nx + ball.vy * ny
        if vn < 0:
            impact = -vn
            if p.kind == "bumper":
                # Replace the incoming normal speed with a damped rebound
                # plus the coil impulse. Preserve momentum along the tangent.
                out = max(p.kick, impact * .50 + p.kick * .55)
                ball.vx += (out - vn) * nx
                ball.vy += (out - vn) * ny
                p.flash = 0.16
                hits.append(("bumper", p, impact))
            else:
                e = p.e if impact > 90 else 0.0
                ball.vx -= (1 + e) * vn * nx
                ball.vy -= (1 + e) * vn * ny
                if impact > 120:
                    hits.append(("post", p, impact))

    def _flipper(self, ball, f, hits):
        dx, dy = f.direction()
        rx, ry = ball.x - f.x, ball.y - f.y
        t = (rx * dx + ry * dy) / f.length
        t = 0.0 if t < 0 else 1.0 if t > 1 else t
        cx, cy = f.x + dx * f.length * t, f.y + dy * f.length * t
        rad = f.r0 + (f.r1 - f.r0) * t
        nx, ny = ball.x - cx, ball.y - cy
        d2 = nx * nx + ny * ny
        lim = R + rad
        if d2 >= lim * lim:
            return
        d = math.sqrt(d2) or 1e-6
        nx, ny = nx / d, ny / d
        ball.x = cx + nx * lim
        ball.y = cy + ny * lim
        # velocity of the flipper surface where the ball touches it
        w = f.omega * f.side
        px, py = cx - f.x, cy - f.y
        fvx, fvy = -w * py, w * px
        rvx, rvy = ball.vx - fvx, ball.vy - fvy
        vn = rvx * nx + rvy * ny
        if vn < 0:
            impact = -vn
            # A held bat absorbs a catch. Retain the quick powered stroke.
            e = .23 if f.omega < 0 else .18
            if impact <= 100:
                e = 0.0
            ball.vx -= (1 + e) * vn * nx
            ball.vy -= (1 + e) * vn * ny
            if impact > 160:
                hits.append(("flipper", f, impact))


def ball_vs_ball(a, b):
    """Elastic collision between two balls of equal mass."""
    dx, dy = b.x - a.x, b.y - a.y
    d2 = dx * dx + dy * dy
    lim = 2 * R
    if d2 >= lim * lim or d2 == 0:
        return False
    d = math.sqrt(d2)
    nx, ny = dx / d, dy / d
    over = (lim - d) / 2
    a.x -= nx * over
    a.y -= ny * over
    b.x += nx * over
    b.y += ny * over
    va = a.vx * nx + a.vy * ny
    vb = b.vx * nx + b.vy * ny
    if va - vb > 0:
        diff = (va - vb) * 0.95
        a.vx -= diff * nx
        a.vy -= diff * ny
        b.vx += diff * nx
        b.vy += diff * ny
    return True
