"""Prism Fall rules: a well of gems, falling stacks of three, lines of three or more burst.  No pygame here."""
import random

COLS, ROWS, HIDDEN = 6, 13, 3
H = ROWS + HIDDEN                    # grid rows; the first HIDDEN of them are above the well
SPAWN_COL, SPAWN_ROW = 2, HIDDEN     # where the bottom gem of a new stack appears
PRISM = 9                            # the rare wild stack: bursts every gem of the colour it lands on
DIRECTIONS = ((1, 0), (0, 1), (1, 1), (1, -1))
FLASH_TIME, SETTLE_TIME, LOCK_TIME = 0.34, 0.16, 0.35


def new_grid():
    return [[0] * COLS for _ in range(H)]


def matches(grid):
    """Every cell that belongs to a straight line of 3+ equal gems (across, down or diagonal)."""
    found = set()
    for r in range(H):
        for c in range(COLS):
            v = grid[r][c]
            if not v or v == PRISM:
                continue
            for dc, dr in DIRECTIONS:
                line = [(r, c)]
                rr, cc = r + dr, c + dc
                while 0 <= rr < H and 0 <= cc < COLS and grid[rr][cc] == v:
                    line.append((rr, cc))
                    rr, cc = rr + dr, cc + dc
                if len(line) >= 3:
                    found.update(line)
    return found


def collapse(grid):
    """Let gems fall into gaps.  Returns {(new_row, col): rows_fallen} for the drop animation."""
    moved = {}
    for c in range(COLS):
        write = H - 1
        for r in range(H - 1, -1, -1):
            v = grid[r][c]
            if v:
                grid[r][c] = 0
                grid[write][c] = v
                if write != r:
                    moved[(write, c)] = write - r
                write -= 1
    return moved


def landing_row(grid, col):
    """Row the bottom gem of a stack would come to rest on in this column (-1 if full)."""
    for r in range(H - 1, -1, -1):
        if not grid[r][col]:
            return r
    return -1


def prism_targets(grid, col, row):
    """Cells a prism stack bursts when its bottom gem rests at (row, col): that colour, and itself."""
    below = grid[row + 1][col] if row + 1 < H else 0
    cells = {(r, col) for r in range(max(0, row - 2), row + 1) if grid[r][col] == PRISM}
    if below and below != PRISM:
        cells |= {(r, c) for r in range(H) for c in range(COLS) if grid[r][c] == below}
    return cells, below


def filler_row(grid, row, colours, rng):
    """Fill one row with random gems without completing any line."""
    for c in range(COLS):
        choices = list(range(1, colours + 1))
        rng.shuffle(choices)
        for v in choices:
            grid[row][c] = v
            if (row, c) not in matches(grid):
                break


class Stack:
    def __init__(self, gems):
        self.gems = list(gems)       # top to bottom
        self.col, self.row = SPAWN_COL, SPAWN_ROW


class Board:
    """One player's well.  mode is 'endless' or 'dig' (burst the marked gem to finish the round)."""

    def __init__(self, colours=5, level=1, mode="endless", seed=None, dig_round=1):
        self.rng = random.Random(seed)
        self.colours = colours
        self.start_level = self.level = level
        self.mode = mode
        self.grid = new_grid()
        self.score = 0
        self.burst_count = 0
        self.pieces = 0
        self.chain = 0
        self.best_chain = 0
        self.attack = 0              # garbage rows earned, waiting to be sent to the opponent
        self.incoming = 0            # garbage rows waiting to rise under this well
        self.dead = False
        self.cleared = False         # dig round finished
        self.target = None
        self.phase = "fall"
        self.timer = 0.0
        self.fall = 0.0
        self.lock = 0.0
        self.flashing = set()
        self.moved = {}
        self.events = []
        if mode == "dig":
            rows = min(8, 2 + dig_round)
            for r in range(H - 1, H - 1 - rows, -1):
                filler_row(self.grid, r, colours, self.rng)
            self.target = (H - 1, self.rng.randrange(COLS))
        self.next = self._roll()
        self.stack = None
        self._spawn()

    # ---- pieces --------------------------------------------------------------------------------
    def _roll(self):
        if self.pieces >= 12 and self.rng.random() < 0.025:
            return [PRISM] * 3
        return [self.rng.randint(1, self.colours) for _ in range(3)]

    def _spawn(self):
        if self.grid[SPAWN_ROW][SPAWN_COL]:
            self._die()
            return
        self.stack = Stack(self.next)
        self.pieces += 1
        self.next = self._roll()
        self.phase = "fall"
        self.fall = self.lock = 0.0
        self.chain = 0

    def _die(self):
        self.dead = True
        self.phase = "over"
        self.stack = None
        self.events.append("dead")

    def free(self, col, row):
        """Can a stack sit with its bottom gem at (row, col)?"""
        if not 0 <= col < COLS or row >= H:
            return False
        return all(not self.grid[r][col] for r in range(max(0, row - 2), row + 1))

    def move(self, d):
        s = self.stack
        if self.phase == "fall" and s and self.free(s.col + d, s.row):
            s.col += d
            self.events.append("move")
            return True
        return False

    def cycle(self, d=1):
        s = self.stack
        if self.phase == "fall" and s and len(set(s.gems)) > 1:
            d = 1 if d > 0 else -1
            s.gems = s.gems[-d:] + s.gems[:-d]
            self.events.append("cycle")

    def hard_drop(self):
        s = self.stack
        if self.phase != "fall" or not s:
            return
        while self.free(s.col, s.row + 1):
            s.row += 1
            self.score += 2
        self._land()

    def fall_time(self):
        return max(0.07, 0.85 * 0.86 ** (self.level - 1))

    # ---- time ----------------------------------------------------------------------------------
    def update(self, dt, soft=False):
        if self.phase == "over":
            return
        if self.phase == "fall":
            self._update_fall(dt, soft)
        elif self.phase == "flash":
            self.timer -= dt
            if self.timer <= 0:
                self._burst()
        elif self.phase == "settle":
            self.timer -= dt
            if self.timer <= 0:
                self.moved = {}
                self._check()

    def _update_fall(self, dt, soft):
        s = self.stack
        if not self.free(s.col, s.row + 1):
            self.fall = 0.0
            self.lock += dt * (5 if soft else 1)
            if self.lock >= LOCK_TIME:
                self._land()
            return
        self.lock = 0.0
        step = min(0.045, self.fall_time()) if soft else self.fall_time()
        self.fall += dt
        while self.fall >= step and self.free(s.col, s.row + 1):
            self.fall -= step
            s.row += 1
            if soft:
                self.score += 1

    def _land(self):
        s = self.stack
        for i, v in enumerate(s.gems):
            r = s.row - 2 + i
            if r >= 0:
                self.grid[r][s.col] = v
        self.stack = None
        self.events.append("land")
        self.chain = 0
        if s.gems[0] == PRISM:
            cells, colour = prism_targets(self.grid, s.col, s.row)
            if not colour:                       # landed on the floor: a points bonus instead
                self.score += 5000
            self._flash(cells)
            self.events.append("prism")
        else:
            self._check()

    def _flash(self, cells):
        self.chain += 1
        self.best_chain = max(self.best_chain, self.chain)
        self.flashing = cells
        self.phase = "flash"
        self.timer = FLASH_TIME

    def _check(self):
        cells = matches(self.grid)
        if cells:
            self._flash(cells)
            self.events.append("match")
        else:
            self._finish_turn()

    def _burst(self):
        n = len(self.flashing)
        self.score += (10 * n + 20 * max(0, n - 3)) * self.chain * self.level
        self.burst_count += n
        if self.chain >= 2:
            self.attack += 1
        if n >= 5:
            self.attack += (n - 3) // 2
        level = self.start_level + self.burst_count // 30
        if level > self.level:
            self.level = level
            self.events.append("level")
        if self.target in self.flashing:
            self.cleared = True
            self.target = None
        for r, c in self.flashing:
            self.grid[r][c] = 0
        self.flashing = set()
        self.moved = collapse(self.grid)
        self.phase = "settle"
        self.timer = SETTLE_TIME

    def _finish_turn(self):
        if self.cleared:
            self.phase = "over"
            self.events.append("cleared")
            return
        if any(self.grid[r][c] for r in range(HIDDEN) for c in range(COLS)):
            self._die()
            return
        if self.incoming:
            self._raise(min(self.incoming, 3))
            self.incoming = max(0, self.incoming - 3)
            if self.dead:
                return
        self._spawn()

    def _raise(self, rows):
        """Push garbage in from the bottom."""
        for _ in range(rows):
            if any(self.grid[0]):
                self._die()
                return
            del self.grid[0]
            self.grid.append([0] * COLS)
            filler_row(self.grid, H - 1, self.colours, self.rng)
        self.events.append("rise")
        if any(self.grid[r][c] for r in range(HIDDEN) for c in range(COLS)):
            self._die()

    def height(self):
        for r in range(H):
            if any(self.grid[r]):
                return H - r
        return 0


# ---- computer player ----------------------------------------------------------------------------
def simulate(grid, col, gems):
    """Drop a stack into a copy of the grid.  Returns (gems burst, chain length, final grid) or None."""
    row = landing_row(grid, col)
    if row < 0:
        return None
    g = [line[:] for line in grid]
    for i, v in enumerate(gems):
        r = row - 2 + i
        if r >= 0:
            g[r][col] = v
    burst = chain = 0
    cells = prism_targets(g, col, row)[0] if gems[0] == PRISM else matches(g)
    while cells:
        chain += 1
        burst += len(cells)
        for r, c in cells:
            g[r][c] = 0
        collapse(g)
        cells = matches(g)
    return burst, chain, g


def _pairs(g):
    n = 0
    for r in range(H):
        for c in range(COLS):
            v = g[r][c]
            if v:
                for dc, dr in DIRECTIONS:
                    if r + dr < H and 0 <= c + dc < COLS and g[r + dr][c + dc] == v:
                        n += 1
    return n


def plan(board, noise=0.0, rng=random):
    """Best (column, gem order) for the current stack."""
    s = board.stack
    best = None
    order = list(s.gems)
    for turn in range(3):
        gems = order[-turn:] + order[:-turn] if turn else order
        for col in range(COLS):
            step = 1 if col > s.col else -1
            if any(not board.free(c, s.row) for c in range(s.col + step, col + step, step)):
                continue                          # can't actually slide there
            result = simulate(board.grid, col, gems)
            if not result:
                continue
            burst, chain, g = result
            heights = [next((H - r for r in range(H) if g[r][c]), 0) for c in range(COLS)]
            score = burst * 12 + chain * 8 + _pairs(g) * 1.2 - sum(h * h for h in heights) * 0.18
            if max(heights) >= ROWS - 1 or heights[SPAWN_COL] >= ROWS - 3:
                score -= 150
            score += rng.uniform(-noise, noise)
            if best is None or score > best[0]:
                best = (score, col, list(gems))
    return (best[1], best[2]) if best else (s.col, order)
