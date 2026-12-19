"""Check shot feel independently of table geometry and random spawns."""
import unittest

from game import Game, STEP
from physics import Ball, World
from tables import StarlightCadet


class BallFeelTest(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.world.build()

    def test_roll_down_open_playfield(self):
        ball = Ball(200, 0)
        for _ in range(480):
            self.world.step(ball, STEP)
        self.assertTrue(525 < ball.y < 585)
        self.assertTrue(1000 < ball.vy < 1150)

    def test_fast_bumper_contact_loses_speed(self):
        self.world.add_post(200, 200, 30, kind="bumper", kick=875)
        self.world.build()
        ball = Ball(200, 152)
        ball.vx, ball.vy = 125, 2200
        self.world.step(ball, STEP, gravity=0)
        self.assertTrue(-1750 < ball.vy < -1350)
        self.assertAlmostEqual(ball.vx, 125, delta=25)

    def test_held_flipper_catches_without_large_rebound(self):
        self.world.add_flipper(100, 250, 1, rest=0, up=0)
        ball = Ball(160, 223)
        ball.vy = 900
        self.world.step(ball, STEP, gravity=0)
        self.assertTrue(-200 < ball.vy < 0)

    def test_full_launch_and_real_time_saver(self):
        game = Game(StarlightCadet(), {})
        game.charge = 1
        game.launch()
        self.assertLess(game.balls[0].speed, 3000)
        game.set_flipper("left", True)
        for _ in range(3):
            game.update(1/60)
        self.assertAlmostEqual(game.table.flip_l.angle, game.table.flip_l.up)
        self.assertAlmostEqual(game.save_left, 9.95)
