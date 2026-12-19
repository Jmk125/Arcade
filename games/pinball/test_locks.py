import unittest
from game import Game
from tables import TABLES


class LockTest(unittest.TestCase):
    def test_lock_cycle(self):
        for table in TABLES:
            if not table().saucers:  # Stadium and Island have their own multiball rules.
                continue
            with self.subTest(table=table.key):
                g = Game(table(), {})
                g.rnd.seed(7)
                g.launch()
                sc = g.table.saucers[0]

                def shoot():
                    ball = g.balls[0]
                    if g.table.key == "haunted" and not g.open_until:
                        ball.x, ball.y = 292, 660
                        ball.vx, ball.vy = 0, -900
                        g.physics_step(1/480)
                        self.assertGreater(g.open_until, g.time)
                    ball.x, ball.y = sc["x"], sc["y"]
                    ball.vx = ball.vy = 0
                    g.sensors(ball)

                for n in range(2):
                    for _ in range(g.lock_goal):
                        g.event(g.lock_event)
                    self.assertTrue(g.lock_lit)
                    shoot()
                    if not n:
                        self.assertEqual(len(g.locked), 1)
                        self.assertEqual(g.ball_no, 1)
                        for _ in range(36):
                            g.update(1/60)
                        self.assertLess(g.balls[0].y, 500)
                self.assertTrue(g.multiball)
                self.assertEqual(len(g.balls), 3)
                self.assertFalse(g.locked)
                for _ in range(105):
                    g.update(1/60)
                self.assertTrue(all(b.state == "play" for b in g.balls))
                g.time += 1
                g.bank_complete()
                score = g.score
                shoot()
                self.assertEqual(g.score - score, 170000 if g.table.key == "haunted" else 150000)
                g.balls[-1].y = 1100
                g.check_balls(.01)
                self.assertEqual(len(g.balls), 3)
                g.check_balls(.01)
                g.time += .5
                g.check_balls(.01)
                g.save_left = 0
                for ball in g.balls[1:]:
                    ball.y = 1100
                g.check_balls(.01)
                self.assertFalse(g.multiball)
                self.assertEqual(len(g.balls), 1)
