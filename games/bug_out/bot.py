"""A simple terrain-crossing bot used by the tests: runs right, jumps walls and pits, climbs ledges, rides lifts."""
from defs import *


def stand_row(lv, col, from_row, lifts=()):
    """First standable row at or below from_row in a column, or None (pit)."""
    for r in range(from_row, min(lv.liquid_row, lv.h - 1)):
        if lv.tile(col, r) in STANDS:
            return r
    return None


def drive(g, p):
    lv = g.lv
    inp = dict(mx=1, my=0, fire=False, jump=False, jumpp=False, lock=False, firep=False)
    col = int(p.x // TILE)
    fr = int(p.y // TILE)
    # standing on a lift: wait, then hop off when the far floor is within a short jump
    if p.rider is not None:
        for d in range(1, 5):
            r = stand_row(lv, int((p.x + 32 * d) // TILE), fr - 1)
            if r is not None and abs(r - fr) <= 1:
                inp["jump"] = inp["jumpp"] = True
                return inp
        inp["mx"] = 0
        return inp
    ahead = stand_row(lv, int((p.x + 22) // TILE), fr - 1)
    if p.ground:
        wall = any(lv.tile(int((p.x + 18) // TILE), fr - k) == SOLID for k in (1, 2))
        if wall:
            inp["jump"] = inp["jumpp"] = True
        over = any(lv.tile(col, fr - k) in ONEWAYS for k in (3, 4))
        if over and not any(lv.tile(col, fr - k) == SOLID for k in (1, 2)):
            inp["jump"] = inp["jumpp"] = True
        if any(lv.tile(int((p.x + 12 + 16 * k) // TILE), fr - 1) == SPIKE for k in range(1, 3)):
            inp["jump"] = inp["jumpp"] = True
        if ahead is None:
            w = 0
            for k in range(1, 8):
                r = stand_row(lv, int((p.x + 22) // TILE) + k, fr - 1)
                if r is not None:
                    w = k
                    break
            if 0 < w <= 4:
                inp["jump"] = inp["jumpp"] = True
            else:
                inp["mx"] = 0
                for L in g.lifts:
                    if abs(L.y - p.y) < 3 and 0 < L.x - p.x < 75:
                        inp["mx"] = 1
                        inp["jump"] = inp["jumpp"] = True
    else:
        inp["jump"] = p.vy < 0
        # steer: stop drifting forward once above something to land on
        if p.vy > 0:
            below = stand_row(lv, int(p.x // TILE), fr)
            on_lift = any(L.x < p.x < L.x + L.w and L.y >= p.y - 4 and L.y - p.y < 120 for L in g.lifts)
            if on_lift or (below is not None and below * TILE - p.y < 140 and below * TILE >= p.y - 4):
                inp["mx"] = 0
    return inp


def drive_climb(g, p):
    """Vertical stages: follow the generator's intended path, tier by tier."""
    lv = g.lv
    inp = dict(mx=0, my=0, fire=False, jump=False, jumpp=False, lock=False, firep=False)
    if p.ground or not hasattr(p, "_row"):
        p._row = int(round(p.y / TILE))
    tr = p._row - 3
    nxt = None
    for row, ivl, is_lift in lv.path:
        if row == tr:
            nxt = (ivl, is_lift)
    if nxt is None:                                   # last tier: the arena entrance
        ivl, is_lift = lv.door, False
    else:
        ivl, is_lift = nxt
    if is_lift:
        Ls = [L for L in g.lifts if abs(L.y - tr * TILE) < 3]
        tx = Ls[0].x + Ls[0].w / 2 + Ls[0].dir * 30 if Ls else (ivl[0] + ivl[1]) * TILE / 2
    else:
        tx = min(max(p.x, ivl[0] * TILE + 12), ivl[1] * TILE - 12)
    dx = tx - p.x
    inp["mx"] = 0 if abs(dx) < 8 else (1 if dx > 0 else -1)
    if p.ground:
        fr = int(round(p.y / TILE))
        front = int((p.x + (14 if inp["mx"] > 0 else -14)) // TILE)
        edge = inp["mx"] != 0 and lv.tile(front, fr) not in STANDS and not any(L.x <= p.x + 14 * inp["mx"] <= L.x + L.w and abs(L.y - p.y) < 3 for L in g.lifts)
        if abs(dx) < 30 or edge:
            inp["jump"] = inp["jumpp"] = True
    else:
        inp["jump"] = p.vy < 0
        if p.vy > 0 and abs(dx) < 10:
            inp["mx"] = 0
    return inp


def cross(lv_game, max_seconds=400, dt=1 / 60):
    """Run player 0 across the level with the bot. Returns (reached_arena, seconds, reason)."""
    g = lv_game
    g.lv.spawns = []
    p = g.players[0]
    n = 0
    stuck_x, stuck_y, stuck_t = p.x, p.y, 0.0
    while g.t < max_seconds:
        inp = [(drive_climb if g.vertical else drive)(g, p), dict(mx=0, my=0, fire=False, jump=False, jumpp=False, lock=False, firep=False)]
        g.update(dt, inp)
        p.armor = p.maxarmor
        p.inv = max(p.inv, .5)
        if not p.alive:
            return False, g.t, "died at x=%d y=%d" % (p.x, p.y)
        if g.state in ("warn", "boss"):
            return True, g.t, "arena"
        if abs(p.x - stuck_x) > 40 or abs(p.y - stuck_y) > 40:
            stuck_x, stuck_y, stuck_t = p.x, p.y, g.t
        elif g.t - stuck_t > 20:
            return False, g.t, "stuck at x=%d (col %d) y=%d" % (p.x, p.x // TILE, p.y)
    return False, g.t, "timeout"
