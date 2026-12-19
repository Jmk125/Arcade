"""Top-down pool physics. Table units are pixels of the 960x540 canvas: the playing surface is W x H with (0,0) at its top-left."""
import math
import random

W, H = 700.0, 350.0
R = 15.5
C1 = 100.0
C2 = 0.12
E_CUSH = 0.74
E_BALL = 0.96
STOP = 9.0
CORNER_R = 34.0       # capture radius of a corner pocket (the hole is drawn smaller than this)
SIDE_R = 31.0
JAW = 14.0           # extra reach of the open jaw around each pocket
CD, SD = 8.0, 12.0    # how far the pocket centres sit outside the cloth
POCKETS = [(-CD, -CD, CORNER_R), (W / 2, -SD, SIDE_R), (W + CD, -CD, CORNER_R),
           (-CD, H + CD, CORNER_R), (W / 2, H + SD, SIDE_R), (W + CD, H + CD, CORNER_R)]
HEAD_X = W * 0.25
FOOT = (W * 0.72, H / 2)
MAX_SPEED = 1500.0


class Ball:
    __slots__ = ("n", "x", "y", "vx", "vy", "state", "pocket", "t", "spin_a", "spin_b", "roll")

    def __init__(self, n, x, y):
        self.n = n
        self.x = x
        self.y = y
        self.vx = self.vy = 0.0
        self.state = 0          # 0 on table, 1 sinking, 2 gone
        self.pocket = -1
        self.t = 0.0
        self.spin_a = self.spin_b = 0.0
        self.roll = 0.0         # distance rolled, for the sprite animation

    def copy(self):
        b = Ball(self.n, self.x, self.y)
        b.vx, b.vy, b.state, b.pocket, b.t = self.vx, self.vy, self.state, self.pocket, self.t
        b.spin_a, b.spin_b, b.roll = self.spin_a, self.spin_b, self.roll
        return b


def rack(rng=None):
    """Standard 8-ball rack: 1 at the apex, 8 in the middle, a stripe and a solid in the back corners."""
    rng = rng or random.Random()
    others = [n for n in range(2, 16) if n != 8]
    rng.shuffle(others)
    solids = [n for n in others if n < 8]
    stripes = [n for n in others if n > 8]
    corner_a = solids.pop()
    corner_b = stripes.pop()
    if rng.random() < 0.5:
        corner_a, corner_b = corner_b, corner_a
    rest = solids + stripes
    rng.shuffle(rest)
    layout = {(0, 0): 1, (2, 1): 8, (4, 0): corner_a, (4, 4): corner_b}
    balls = []
    dx = 2 * R * math.cos(math.radians(30)) + 0.3
    dy = 2 * R + 0.3
    for row in range(5):
        for i in range(row + 1):
            n = layout.get((row, i))
            if n is None:
                n = rest.pop()
            balls.append(Ball(n, FOOT[0] + row * dx, FOOT[1] + (i - row / 2) * dy))
    cue = Ball(0, HEAD_X, H / 2)
    return [cue] + balls


class World:
    def __init__(self, balls, pocket_scale=1.0, seed=None):
        self.balls = balls
        self.ps = pocket_scale
        self.rng = random.Random(seed)
        self.events = []
        self.reset_turn()

    def reset_turn(self):
        self.first = None          # number of the first ball the cue ball touched
        self.pocketed = []         # numbers in the order they dropped
        self.cushion = False       # a ball touched a cushion after first contact
        self.cue_hit_cushion = False

    @property
    def cue(self):
        for b in self.balls:
            if b.n == 0:
                return b
        return None

    @property
    def moving(self):
        for b in self.balls:
            if b.state == 1 or (b.state == 0 and (b.vx or b.vy)):
                return True
        return False

    def shoot(self, angle, speed, spin_a=0.0, spin_b=0.0):
        c = self.cue
        c.vx = math.cos(angle) * speed
        c.vy = math.sin(angle) * speed
        c.spin_a, c.spin_b = spin_a, spin_b
        self.reset_turn()

    # ---------------------------------------------------------------------------
    def step(self, dt):
        balls = self.balls
        ev = self.events
        for b in balls:
            if b.state == 1:
                b.t += dt
                px, py, _ = POCKETS[b.pocket]
                k = min(1.0, dt * 12)
                b.x += (px - b.x) * k
                b.y += (py - b.y) * k
                if b.t > 0.35:
                    b.state = 2
                continue
            if b.state != 0 or not (b.vx or b.vy):
                continue
            b.x += b.vx * dt
            b.y += b.vy * dt
            sp = math.hypot(b.vx, b.vy)
            b.roll += sp * dt
            sp2 = sp - (C1 + C2 * sp) * dt
            if sp2 <= STOP:
                b.vx = b.vy = 0.0
            else:
                k = sp2 / sp
                b.vx *= k
                b.vy *= k
            # pockets (the jaws are open: near a pocket the cushion doesn't stop a ball that is heading into the hole)
            mouth = False
            outside = not (0 <= b.x <= W and 0 <= b.y <= H)
            for i, (px, py, pr) in enumerate(POCKETS):
                r = pr * self.ps
                d2 = (b.x - px) ** 2 + (b.y - py) ** 2
                if d2 < (r + JAW) ** 2:
                    mouth = True
                if d2 < r * r or (outside and d2 < (r + JAW) ** 2):
                    b.state = 1
                    b.pocket = i
                    b.t = 0.0
                    b.vx = b.vy = 0.0
                    self.pocketed.append(b.n)
                    ev.append(("pocket", b.n, min(1.0, sp / 700.0)))
                    break
            if b.state != 0:
                continue
            # cushions
            hit = 0.0
            if mouth:
                continue
            if b.x < R:
                b.x = R
                if b.vx < 0:
                    hit = -b.vx
                    b.vx = -b.vx * E_CUSH
                    b.vy += self._side(b, hit, 1)
            elif b.x > W - R:
                b.x = W - R
                if b.vx > 0:
                    hit = b.vx
                    b.vx = -b.vx * E_CUSH
                    b.vy += self._side(b, hit, -1)
            if b.y < R:
                b.y = R
                if b.vy < 0:
                    h = -b.vy
                    hit = max(hit, h)
                    b.vy = -b.vy * E_CUSH
                    b.vx += self._side(b, h, 1)
            elif b.y > H - R:
                b.y = H - R
                if b.vy > 0:
                    h = b.vy
                    hit = max(hit, h)
                    b.vy = -b.vy * E_CUSH
                    b.vx += self._side(b, h, -1)
            if hit > 0:
                if self.first is not None:
                    self.cushion = True
                if b.n == 0:
                    self.cue_hit_cushion = True
                if hit > 40:
                    ev.append(("cushion", min(1.0, hit / 800.0)))
        # ball vs ball
        n = len(balls)
        for i in range(n):
            a = balls[i]
            if a.state != 0:
                continue
            for j in range(i + 1, n):
                b = balls[j]
                if b.state != 0:
                    continue
                if not (a.vx or a.vy or b.vx or b.vy):
                    continue
                dx = b.x - a.x
                dy = b.y - a.y
                if abs(dx) > 2 * R or abs(dy) > 2 * R:
                    continue
                d2 = dx * dx + dy * dy
                if d2 >= 4 * R * R or d2 < 1e-9:
                    continue
                d = math.sqrt(d2)
                nx, ny = dx / d, dy / d
                pen = 2 * R - d
                a.x -= nx * pen / 2
                a.y -= ny * pen / 2
                b.x += nx * pen / 2
                b.y += ny * pen / 2
                vn = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
                if vn <= 0:
                    continue
                imp = (1 + E_BALL) / 2 * vn
                a.vx -= imp * nx
                a.vy -= imp * ny
                b.vx += imp * nx
                b.vy += imp * ny
                if a.n == 0 or b.n == 0:
                    cue, obj = (a, b) if a.n == 0 else (b, a)
                    s = 1.0 if a.n == 0 else -1.0
                    if self.first is None:
                        self.first = obj.n
                    # follow / draw: pushes the cue ball along the line of centres
                    if cue.spin_a:
                        cue.vx += s * nx * cue.spin_a * 0.55 * vn
                        cue.vy += s * ny * cue.spin_a * 0.55 * vn
                        cue.spin_a = 0.0
                if vn > 30:
                    ev.append(("ball", min(1.0, vn / 900.0)))

    def _side(self, b, hit, sign):
        """Side English: nudges the cue ball along the cushion the first time it rebounds."""
        if b.n == 0 and b.spin_b:
            v = b.spin_b * 0.30 * hit * sign
            b.spin_b *= 0.3
            return v
        return 0.0

    def run(self, dt=1 / 120.0, max_t=25.0):
        t = 0.0
        while self.moving and t < max_t:
            self.step(dt)
            t += dt
        self.events.clear()
        return t


# ---------------------------------------------------------------------------------
def first_contact(x, y, ang, balls, skip=None):
    """Ray from (x, y) along ang. Returns (t, ball or None, ghost_x, ghost_y) for the first ball or rail the cue ball would touch."""
    dx, dy = math.cos(ang), math.sin(ang)
    best_t = 1e9
    best_b = None
    for b in balls:
        if b.state != 0 or b is skip or b.n == 0:
            continue
        fx, fy = b.x - x, b.y - y
        proj = fx * dx + fy * dy
        if proj <= 0:
            continue
        d2 = fx * fx + fy * fy - proj * proj
        if d2 >= 4 * R * R:
            continue
        t = proj - math.sqrt(4 * R * R - d2)
        if 0 < t < best_t:
            best_t, best_b = t, b
    # rails
    for t in (((R - x) / dx) if dx < -1e-9 else 1e9, ((W - R - x) / dx) if dx > 1e-9 else 1e9,
              ((R - y) / dy) if dy < -1e-9 else 1e9, ((H - R - y) / dy) if dy > 1e-9 else 1e9):
        if 0 < t < best_t:
            best_t, best_b = t, None
    return best_t, best_b, x + dx * best_t, y + dy * best_t
