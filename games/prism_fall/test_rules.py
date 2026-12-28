"""python -m unittest  (from this folder)"""
import unittest

import rules as R

B = R.H - 1


def board(**kw):
    kw.setdefault("seed", 1)
    return R.Board(**kw)


def settle(b, limit=20.0):
    """Run until the next stack is falling (or the game ends)."""
    t = 0.0
    while b.phase in ("flash", "settle") and t < limit:
        b.update(1 / 60)
        t += 1 / 60


def drop(b, gems, col):
    b.stack.gems = list(gems)
    b.stack.col = col
    b.hard_drop()
    settle(b)


class Lines(unittest.TestCase):
    def test_every_direction(self):
        for cells in ([(B, 0), (B, 1), (B, 2)], [(B, 0), (B - 1, 0), (B - 2, 0)],
                      [(B, 0), (B - 1, 1), (B - 2, 2)], [(B - 2, 0), (B - 1, 1), (B, 2)]):
            g = R.new_grid()
            for r, c in cells:
                g[r][c] = 3
            self.assertEqual(R.matches(g), set(cells))

    def test_two_is_not_a_line(self):
        g = R.new_grid()
        g[B][0] = g[B][1] = 2
        self.assertEqual(R.matches(g), set())


class Play(unittest.TestCase):
    def test_drop_rests_on_floor(self):
        b = board()
        drop(b, (1, 2, 3), 0)
        self.assertEqual([b.grid[r][0] for r in (B - 2, B - 1, B)], [1, 2, 3])
        self.assertEqual(b.phase, "fall")

    def test_burst_and_chain(self):
        b = board()
        b.grid[B][1] = b.grid[B][2] = 2
        b.grid[B][0] = 1
        drop(b, (2, 1, 1), 0)                    # three 1s stand up, then the 2 falls into a row of 2s
        self.assertEqual(b.best_chain, 2)
        self.assertEqual(b.burst_count, 6)
        self.assertEqual(b.attack, 1)
        self.assertEqual(sum(map(sum, b.grid)), 0)

    def test_cycle_and_walls(self):
        b = board()
        b.stack.gems = [1, 2, 3]
        b.cycle(1)
        self.assertEqual(b.stack.gems, [3, 1, 2])
        b.cycle(-1)
        self.assertEqual(b.stack.gems, [1, 2, 3])
        for _ in range(10):
            b.move(-1)
        self.assertEqual(b.stack.col, 0)

    def test_prism_takes_a_colour(self):
        b = board()
        b.grid[B][0] = b.grid[B][3] = 5
        b.grid[B][5] = 2
        drop(b, (R.PRISM,) * 3, 0)
        self.assertEqual(sum(v == 5 for row in b.grid for v in row), 0)
        self.assertEqual(sum(v == R.PRISM for row in b.grid for v in row), 0)
        self.assertEqual(b.grid[B][5], 2)

    def test_full_well_ends_the_game(self):
        b = board()
        for i in range(30):
            if b.dead:
                break
            drop(b, (1, 2, 3) if i % 2 else (4, 5, 6), R.SPAWN_COL)
        self.assertTrue(b.dead)

    def test_garbage_rises_without_free_lines(self):
        b = board()
        b.incoming = 5
        drop(b, (1, 2, 3), 0)
        self.assertEqual(b.incoming, 2)
        self.assertTrue(all(b.grid[B]))
        self.assertEqual(R.matches(b.grid) & {(B, c) for c in range(R.COLS)}, set())

    def test_dig_finishes_when_target_bursts(self):
        b = board(mode="dig")
        b.grid = R.new_grid()
        b.grid[B][3] = b.grid[B][4] = 2
        b.target = (B, 4)
        drop(b, (1, 3, 2), 5)
        self.assertTrue(b.cleared)
        self.assertEqual(b.phase, "over")

    def test_soft_drop_and_gravity(self):
        b = board()
        row = b.stack.row
        for _ in range(30):
            b.update(1 / 60, soft=True)
        self.assertGreater(b.stack.row, row + 5)


class Computer(unittest.TestCase):
    def test_takes_the_match(self):
        b = board()
        b.grid[B][0] = b.grid[B][1] = 4
        b.stack.gems = [1, 2, 4]
        col, gems = R.plan(b)
        self.assertGreaterEqual(R.simulate(b.grid, col, gems)[0], 3)

    def test_survives_a_while(self):
        b = board(colours=4, seed=7)
        for _ in range(80):
            col, gems = R.plan(b)
            drop(b, gems, col)
        self.assertFalse(b.dead)


if __name__ == "__main__":
    unittest.main()
