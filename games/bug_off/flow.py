"""Flow Race: turn the pipe tiles ahead of the fluid, from the pump to the refinery."""
import math

import operations

COLS, ROWS, TILE = 7, 5, 64
N, E, S, W = range(4)
STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))
SHAPES = {"I": (N, S), "L": (N, E)}


def openings(tile):
    kind, rot = tile
    return {(d + rot) % 4 for d in SHAPES[kind]}


def fit(a, b):
    """The (shape, rotation) that joins sides a and b."""
    for kind in SHAPES:
        for rot in range(4):
            if openings((kind, rot)) == {a, b}:
                return kind, rot


class FlowRace(operations.Operation):
    use_r = 34
    COUNT, RECOUNT = 9.0, 5.0
    BURST, GUSH = 2.6, 3.5
    STOMP = 1.3

    def __init__(self, g, x, y, kind="pipeline"):
        super().__init__(g, x, y, kind)
        rng = g.rng
        self.left, self.top = x - COLS * TILE / 2, y - ROWS * TILE / 2
        self.in_row = rng.randrange(ROWS)
        self.out_row = max(0, min(ROWS - 1, self.in_row + rng.randint(-2, 2)))
        self.route = self.make_route(rng)           # one solution: [(col, row), ...]
        self.tiles = [[(rng.choice("IL"), rng.randrange(4)) for _ in range(ROWS)] for _ in range(COLS)]
        self.answer = {}
        came = W
        for i, (c, r) in enumerate(self.route):
            if i + 1 < len(self.route):
                nc, nr = self.route[i + 1]
                out = STEPS.index((nc - c, nr - r))
            else:
                out = E
            kind_, rot = fit(came, out)
            self.answer[c, r] = (kind_, rot)
            self.tiles[c][r] = (kind_, (rot + rng.randrange(1, 4 if kind_ == "L" else 2)) % 4)
            came = (out + 2) % 4
        self.sites = [self.center(c, r) for c, r in self.route]
        self.phase = "waiting"
        self.clock = self.COUNT
        self.filled = []        # [col, row, entry side, exit side] behind the head
        self.head = None        # the tile filling now, same layout
        self.frac = 0.0
        self.stomp = {}
        self.bursts = 0
        self.turned = 0.0
        self.spark = None       # where the burst is spraying from

    def make_route(self, rng):
        """A wandering path, left to right, that never doubles back on itself."""
        route, c, r = [(0, self.in_row)], 0, self.in_row
        while c < COLS - 1:
            goal = max(0, min(ROWS - 1, r + rng.choice((-1, 0, 0, 1, -2, 2) if c % 2 else (0, 0, 1, -1)))) if c < COLS - 2 else self.out_row
            step = 1 if goal > r else -1
            while r != goal:
                r += step
                route.append((c, r))
            c += 1
            route.append((c, r))
        while r != self.out_row:
            r += 1 if self.out_row > r else -1
            route.append((c, r))
        return route

    # ---- geometry -------------------------------------------------------------------------------------------
    def center(self, c, r):
        return self.left + (c + 0.5) * TILE, self.top + (r + 0.5) * TILE

    @property
    def pump(self):
        return self.left - 46, self.top + (self.in_row + 0.5) * TILE

    @property
    def refinery(self):
        return self.left + COLS * TILE + 54, self.top + (self.out_row + 0.5) * TILE

    def locked(self):
        out = {(f[0], f[1]) for f in self.filled}
        if self.head:
            out.add((self.head[0], self.head[1]))
        return out

    def connected(self):
        """Dry tiles the fluid would reach if nothing changed, and whether that gets to the refinery."""
        if self.head:
            c, r, _, out = self.head
        else:
            c, r, out = -1, self.in_row, E
        seen, chain = self.locked(), []
        while True:
            if (c, r) == (COLS - 1, self.out_row) and out == E:
                return chain, True
            c, r, came = c + STEPS[out][0], r + STEPS[out][1], (out + 2) % 4
            if not (0 <= c < COLS and 0 <= r < ROWS) or (c, r) in seen or came not in openings(self.tiles[c][r]):
                return chain, False
            seen.add((c, r))
            chain.append((c, r))
            out = next(d for d in openings(self.tiles[c][r]) if d != came)

    # ---- objective interface ------------------------------------------------------------------------------
    def targets(self):
        if self.done or self.phase in ("burst", "gush", "over"):
            return []
        locked = self.locked()
        return [self.center(c, r) for c in range(COLS) for r in range(ROWS) if (c, r) not in locked]

    def points(self):
        if self.done:
            return []
        if self.phase == "waiting":
            return [self.pump]
        if self.head:
            return [self.center(self.head[0], self.head[1])]
        return [self.pump]

    def status(self):
        if self.done:
            return "DONE"
        return {"waiting": "TURN PIPES", "count": "FLOW IN %d" % math.ceil(self.clock),
                "flow": "FLOWING", "burst": "BURST!", "gush": "PUMPING", "over": "PUMPING"}[self.phase]

    def prompt(self):
        return "ACTION: TURN PIPE"

    def interact(self, p, held, pressed, dt):
        if p.cpu or not pressed or not self.targets():
            return
        c, r = int((p.x - self.left) // TILE), int((p.y - self.top) // TILE)
        if not (0 <= c < COLS and 0 <= r < ROWS):
            c, r = max(0, min(COLS - 1, c)), max(0, min(ROWS - 1, r))
        if (c, r) in self.locked():
            return
        self.turn(c, r)
        self.g.sfx("beep", 0.7)
        if self.phase == "waiting":
            self.phase, self.clock = "count", self.COUNT
            self.g.banner("PUMP STARTING! BUILD A PATH TO THE REFINERY", 3)

    def turn(self, c, r):
        kind, rot = self.tiles[c][r]
        self.tiles[c][r] = (kind, (rot + 1) % 4)

    def step_time(self):
        solo = len(self.g.alive_players()) < 2
        return max(1.7, 2.7 - 0.15 * self.g.level) + (0.35 if solo else 0.0)

    def clear_supplies(self):
        """Crates are scattered after the field is laid; nudge any off the pipes."""
        bottom = self.top + ROWS * TILE
        for it in self.g.pickups:
            if self.left - 20 < it["x"] < self.left + COLS * TILE + 20 and self.top - 20 < it["y"] < bottom + 20:
                it["y"] = bottom + 46

    def update(self, dt):
        if not self.done and self.phase == "waiting":
            self.clear_supplies()
        # a stomp only counts while a bug is actually on the pipe
        busy = {e.chew[1] for e in self.raiders()}
        self.stomp = {k: v for k, v in self.stomp.items() if k in busy and self.phase in ("count", "flow")}
        if self.done or self.phase in ("waiting", "over"):
            return
        g = self.g
        if self.phase == "count":
            self.clock -= dt
            if self.clock <= 0:
                self.open_valve()
        elif self.phase == "flow":
            chain, home = self.connected()
            # once the line is complete the pressure races home
            self.frac += dt / self.step_time() * (7.0 if home else 1.0)
            while self.frac >= 1.0 and self.phase == "flow":
                self.frac -= 1.0
                self.advance()
        elif self.phase == "burst":
            self.clock -= dt
            if self.clock <= 0:
                self.filled, self.head, self.spark, self.frac = [], None, None, 0.0
                self.phase, self.clock = "count", self.RECOUNT
                g.banner("PRESSURE BUILDING AGAIN - YOUR PIPES STAYED PUT", 2.5)
        elif self.phase == "gush":
            self.clock += dt
            if self.clock >= self.GUSH:
                self.phase = "over"
                self.finish()
            return
        if self.phase in ("count", "flow"):
            self.send_bugs(dt)

    def open_valve(self):
        came = W
        c, r = 0, self.in_row
        self.phase, self.frac = "flow", 0.0
        self.g.sfx("alarm", 1)
        if came not in openings(self.tiles[c][r]):
            self.burst(self.pump)
            return
        self.head = [c, r, came, next(d for d in openings(self.tiles[c][r]) if d != came)]

    def advance(self):
        c, r, _, out = self.head
        self.filled.append(self.head)
        self.head = None
        if (c, r) == (COLS - 1, self.out_row) and out == E:
            self.phase, self.clock = "gush", 0.0
            self.g.banner("IT'S THROUGH! STRIKE IT RICH", 3)
            self.g.sfx("success", 1)
            self.g.explode(*self.refinery, 260, 200, safe=True)
            return
        x, y = self.center(c, r)
        edge = x + STEPS[out][0] * TILE / 2, y + STEPS[out][1] * TILE / 2
        c, r, came = c + STEPS[out][0], r + STEPS[out][1], (out + 2) % 4
        if (not (0 <= c < COLS and 0 <= r < ROWS) or (c, r) in self.locked()
                or came not in openings(self.tiles[c][r])):
            self.burst(edge)
            return
        self.head = [c, r, came, next(d for d in openings(self.tiles[c][r]) if d != came)]

    def burst(self, where):
        self.phase, self.clock, self.spark = "burst", self.BURST, where
        self.bursts += 1
        self.g.banner("PIPE BURST!", 2)
        self.g.sfx("boom", 0.8)

    # ---- bugs that knock tiles out of line (see Game.upd_enemies) ----------------------------------------------
    def wants(self, line):
        return not self.done and self.phase in ("count", "flow") and divmod(line, ROWS) not in self.locked()

    def bite_spot(self, line, u):
        x, y = self.center(*divmod(line, ROWS))
        return x + u * 8, y + u * 8

    def bite(self, line, dt):
        self.stomp[line] = self.stomp.get(line, 0.0) + dt
        if self.stomp[line] < self.STOMP:
            return
        del self.stomp[line]
        self.turn(*divmod(line, ROWS))
        self.turned = 0.0
        x, y = self.center(*divmod(line, ROWS))
        self.g.popup("STOMPED!", x, y - 26, (255, 150, 90))
        self.g.sfx("death", 0.4)
        for e in self.raiders():
            if e.chew[1] == line:
                e.chew = None

    def raiders(self):
        return [e for e in self.g.enemies if not e.dead and getattr(e, "chew", None) and e.chew[0] is self]

    def send_bugs(self, dt):
        self.wave -= dt
        if self.wave > 0:
            return
        g = self.g
        duo = len(g.alive_players()) > 1
        self.wave = 4.5 if duo else 6.0
        chain, _ = self.connected()
        if not chain or len(self.raiders()) >= (3 if duo else 2):
            g.spawn_wave(self.x, self.y, 1 + g.level // 3, 390, 480)
            return
        # go for a pipe the trooper has already lined up
        c, r = g.rng.choice(chain[-4:])
        a = g.rng.uniform(0, math.tau)
        x, y = g.free_point(self.x + math.cos(a) * 340, self.y + math.sin(a) * 340, 10)
        g.add_enemy("crawler", x, y, None).chew = (self, c * ROWS + r, g.rng.uniform(-1, 1))
