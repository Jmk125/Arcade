"""Cinder Station layouts: landmark rooms joined by plain ones, with locks whose keys always come first."""
import random
from collections import deque

TILE = 32
CELL_W, CELL_H = 24, 20             # tiles each room cell takes up
COLS, ROWS = 5, 5                   # the bottom row holds only the landing pad
TW, TH = COLS * CELL_W, ROWS * CELL_H
WALL, FLOOR, LAVA, BRIDGE = 0, 1, 2, 3
HALL = 4                            # corridor width
PATH = 7                            # rooms from the entrance hall to the core

SIZES = {"pad": (16, 12), "entry": (16, 11), "control": (18, 14), "foundry": (20, 16), "core": (22, 18),
         "armory": (12, 10), "medbay": (12, 10), "cardroom": (14, 11), "generator": (14, 11),
         "bridgeworks": (14, 11)}
PLAIN = ((14, 11), (16, 9), (11, 13), (13, 13), (16, 12))
NAMES = {"pad": "LANDING PAD", "entry": "ENTRY HALL", "control": "CONTROL ROOM", "foundry": "THE FOUNDRY",
         "core": "REACTOR CORE", "armory": "ARMORY", "medbay": "MED BAY", "cardroom": "SECURITY",
         "generator": "GENERATOR", "bridgeworks": "BRIDGE WORKS", "plain": ""}


class Door:
    """A lock across a corridor. `tiles` is what blocks until it opens."""

    def __init__(self, kind, a, b, tiles):
        self.kind, self.a, self.b, self.tiles = kind, a, b, tiles
        self.open = False
        self.glide = 0.0            # 0 shut, 1 fully open (drawing only)
        xs = [t[0] for t in tiles]
        ys = [t[1] for t in tiles]
        self.x = (min(xs) + max(xs) + 1) * TILE / 2
        self.y = (min(ys) + max(ys) + 1) * TILE / 2
        self.across = a[1] == b[1]  # rooms side by side, so the door stands upright


class Room:
    def __init__(self, cell, kind, w, h):
        self.cell, self.kind = cell, kind
        self.tx = cell[0] * CELL_W + (CELL_W - w) // 2
        self.ty = cell[1] * CELL_H + (CELL_H - h) // 2
        self.w, self.h = w, h
        self.x = (self.tx + w / 2) * TILE
        self.y = (self.ty + h / 2) * TILE
        self.links = []

    @property
    def name(self):
        return NAMES[self.kind]


class Layout:
    def __init__(self, seed):
        rng = random.Random(seed)
        for _ in range(400):
            if self.plan(rng):
                break
        else:
            raise RuntimeError("no station layout for seed %r" % seed)
        self.carve(rng)

    # ---- which rooms sit where --------------------------------------------------------------------------
    @staticmethod
    def around(cell):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x, y = cell[0] + dx, cell[1] + dy
            if 0 <= x < COLS and 0 <= y < ROWS - 1:
                yield x, y

    def plan(self, rng):
        path = [(2, ROWS - 2)]
        while len(path) < PATH:
            steps = [c for c in self.around(path[-1]) if c not in path]
            if not steps:
                return False
            path.append(rng.choice(steps))
        used = set(path)
        branches = {}

        def branch(kind, hosts):
            spots = [(h, c) for h in hosts for c in self.around(path[h]) if c not in used]
            if not spots:
                return False
            h, c = rng.choice(spots)
            used.add(c)
            branches[kind] = (path[h], c)
            return True

        # Each key hangs off a room on the near side of its own lock.
        if not (branch("cardroom", (0, 1)) and branch("generator", (2, 3)) and branch("bridgeworks", (4, 5))):
            return False
        branch("armory", range(PATH - 1))
        branch("medbay", range(PATH - 1))
        cuts = [(i, j) for i in range(PATH) for j in range(i + 3, PATH - 1)
                if path[j] in self.around(path[i])]
        if not cuts:
            return False
        self.path, self.branches = path, branches
        self.cut = max(cuts, key=lambda c: (c[1] - c[0], rng.random()))
        return True

    # ---- the tiles --------------------------------------------------------------------------------------
    def carve(self, rng):
        self.grid = bytearray(TW * TH)
        self.rooms = {}
        self.doors = []
        kinds = {1: "control", 3: "foundry", PATH - 1: "core", 0: "entry"}
        for i, cell in enumerate(self.path):
            self.add_room(cell, kinds.get(i, "plain"), rng)
        for kind, (_, cell) in self.branches.items():
            self.add_room(cell, kind, rng)
        pad = (self.path[0][0], ROWS - 1)
        self.add_room(pad, "pad", rng)
        for room in self.rooms.values():
            self.box(room.tx, room.ty, room.w, room.h, FLOOR)

        p = self.path
        self.join(pad, p[0])
        for i in range(PATH - 1):
            self.join(p[i], p[i + 1], {1: "card", 3: "power", PATH - 2: "bridge"}.get(i))
        for kind, (host, cell) in self.branches.items():
            self.join(host, cell, "crack" if kind == "armory" else None)
        i, j = self.cut
        self.join(p[i], p[j], "shortcut")
        self.decorate(rng)

    def add_room(self, cell, kind, rng):
        w, h = SIZES.get(kind) or rng.choice(PLAIN)
        self.rooms[cell] = Room(cell, kind, w, h)

    def box(self, x, y, w, h, value):
        for row in range(y, y + h):
            for col in range(x, x + w):
                self.grid[row * TW + col] = value

    def join(self, a, b, lock=None):
        one, two = self.rooms[a], self.rooms[b]
        one.links.append(b)
        two.links.append(a)
        if a[1] == b[1]:
            left, right = (one, two) if a[0] < b[0] else (two, one)
            x0, x1 = left.tx + left.w, right.tx
            y0 = left.cell[1] * CELL_H + CELL_H // 2 - HALL // 2
            hall = [(x, y) for x in range(x0, x1) for y in range(y0, y0 + HALL)]
            mid = (x0 + x1) // 2
            gate = [(mid, y) for y in range(y0, y0 + HALL)]
        else:
            top, low = (one, two) if a[1] < b[1] else (two, one)
            y0, y1 = top.ty + top.h, low.ty
            x0 = top.cell[0] * CELL_W + CELL_W // 2 - HALL // 2
            hall = [(x, y) for x in range(x0, x0 + HALL) for y in range(y0, y1)]
            mid = (y0 + y1) // 2
            gate = [(x, mid) for x in range(x0, x0 + HALL)]
        for x, y in hall:
            self.grid[y * TW + x] = LAVA if lock == "bridge" else FLOOR
        if lock:
            self.doors.append(Door(lock, a, b, hall if lock == "bridge" else gate))

    def decorate(self, rng):
        """Pillars and pools. They stay out of the cross through the middle, so no doorway is ever blocked."""
        for room in self.rooms.values():
            x, y, w, h = room.tx, room.ty, room.w, room.h
            if room.kind == "foundry":
                for u in (2, w - 8):
                    for v in (2, h - 6):
                        self.box(x + u, y + v, 6, 4, LAVA)
            elif room.kind == "plain" and w >= 13 and h >= 11 and rng.random() < .75:
                fill = LAVA if rng.random() < .55 else WALL
                for u in (2, w - 4):
                    for v in (2, h - 4):
                        self.box(x + u, y + v, 2, 2, fill)

    # ---- queries ----------------------------------------------------------------------------------------
    def tile(self, x, y):
        if 0 <= x < TW and 0 <= y < TH:
            return self.grid[y * TW + x]
        return WALL

    def shut(self):
        """Tiles blocked by a closed door (the bridge gap is lava in the grid itself)."""
        return {t for d in self.doors if not d.open and d.kind != "bridge" for t in d.tiles}

    def field(self, goal, blocked=()):
        """Walking distance in tiles from `goal` to everywhere it can reach."""
        dist = {goal: 0}
        queue = deque([goal])
        while queue:
            x, y = queue.popleft()
            for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if nxt not in dist and nxt not in blocked and self.tile(*nxt) in (FLOOR, BRIDGE):
                    dist[nxt] = dist[(x, y)] + 1
                    queue.append(nxt)
        return dist
