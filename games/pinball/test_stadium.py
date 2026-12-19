import unittest
from game import Game
from tables import GrandSlamStadium


class BaseballTest(unittest.TestCase):
    def setUp(self):
        self.g = Game(GrandSlamStadium(), {})
        self.g.charge = 1
        self.g.launch()
        self.b = self.g.balls[0]
        self.s = self.g.stadium

    def hit(self,n):
        self.g.time += .5
        self.s.hit(self.g,self.b,n)

    def test_runners(self):
        self.hit(1)
        self.hit(2)
        self.assertEqual(self.s.bases,6)
        self.hit(3)
        self.assertEqual((self.s.bases,self.s.runs,self.s.innings),(4,2,1))
        self.g.new_ball()
        self.assertEqual(self.s.bases,4)

    def test_loaded_and_grand_slam(self):
        for _ in range(3):
            self.hit(1)
        self.assertEqual(self.s.bases,7)
        self.assertTrue(self.g.multiball)
        self.assertEqual(len(self.g.balls),3)
        self.hit(4)
        self.assertEqual((self.s.runs,self.s.bases),(4,0))
        self.assertEqual(self.s.by_inning,[4])
        self.assertEqual(self.g.score,313000)

    def test_world(self):
        for _ in range(9):
            self.hit(4)
        self.assertEqual(self.s.final,55)
        self.assertEqual(len(self.g.balls),3)
        before = self.g.score
        self.hit(1)
        self.hit(1)
        self.assertEqual(self.g.score-before,127000)
        self.s.final=.01
        self.g.update(.02)
        self.assertEqual((self.s.innings,self.s.final,self.g.loop),(0,0,2))

    def test_real_launch_and_swing(self):
        for _ in range(180):
            self.g.update(1/60)
            if self.b.state=="pitch":
                break
        self.assertEqual(self.b.state,"pitch")
        self.assertGreater(self.b.pitch_time,1)
        self.b.pitch_time=0
        for frame in range(70):
            if frame==17:
                self.g.set_flipper("left",True)
            self.g.update(1/60)
        self.assertEqual(self.s.runs,1)
        self.assertEqual(self.b.state,"pitch")

    def test_triple_ramp(self):
        self.b.first_pitch=False
        self.b.x,self.b.y,self.b.vy=150,530,-1200
        for _ in range(60):
            self.g.update(1/60)
        self.assertEqual((self.s.bases,self.b.state),(4,"pitch"))
