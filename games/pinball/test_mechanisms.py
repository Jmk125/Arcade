import unittest

from game import Game
from tables import StarlightCadet, HauntedHotel, TurboSpeedway


class Mechanisms(unittest.TestCase):
    def test_reactor(self):
        g = Game(StarlightCadet(), {})
        g.launch()
        b = g.balls[0]
        for remaining in (2, 1, 0):
            b.x,b.y,b.vx,b.vy = 292,675,0,-1200
            g.update(.02)
            self.assertEqual(g.armor, remaining)
            g.time += .5
        self.assertFalse(any(s.active for s in g.table.barrier))
        b.x,b.y,b.vx,b.vy = 292,645,0,-1100
        g.update(.02)
        self.assertEqual(g.score, 57500)
        self.assertEqual(g.score_mult(), 3)
        self.assertFalse(any(s.active for s in g.table.barrier))
        g.update(.05)
        g.update(.03)
        self.assertTrue(all(s.active for s in g.table.barrier))

    def test_doors(self):
        g = Game(HauntedHotel(), {})
        g.launch()
        b = g.balls[0]
        b.x,b.y,b.vx,b.vy = 292,680,0,-1200
        g.update(.03)
        self.assertGreater(b.vy,0)
        self.assertFalse(g.table.barrier[0].active)
        g.time += 16
        g.update(.01)
        self.assertFalse(g.table.barrier[0].active)
        b.y = 740
        g.update(.01)
        self.assertTrue(g.table.barrier[0].active)
        b.y = 600
        g.sensors(b)
        self.assertEqual(b.state,"play")

    def test_ramp_combo(self):
        g = Game(TurboSpeedway(), {})
        g.launch()
        b = g.balls[0]
        for lap in (1,2):
            b.x,b.y,b.vx,b.vy = 292,730,0,-1500
            g.update(.02)
            self.assertEqual(b.state,"ramp")
            for _ in range(60):
                g.update(1/60)
                if b.state == "play":
                    break
            self.assertEqual(b.state,"play")
            self.assertEqual(g.laps,lap)
            self.assertAlmostEqual(b.x,454,delta=5)
        self.assertGreaterEqual(g.score,65000)

    def test_launch_reaches_playfield(self):
        for power in range(3,101):
            g = Game(TurboSpeedway(), {})
            g.charge = power/100
            g.plunger_pull = g.charge
            g.launch()
            b = g.balls[0]
            for _ in range(300):
                g.update(1/60)
                if b.state != "play" or b.y>760 and b.vy>0:
                    break
            self.assertNotEqual(b.state,"dead")
            self.assertTrue(g.score or 65<b.x<519, power)
