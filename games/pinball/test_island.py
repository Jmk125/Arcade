import unittest

from game import Game
from tables import DinosaurIsland


class IslandTest(unittest.TestCase):
    def setUp(self):
        self.g = Game(DinosaurIsland(),{})
        self.g.rnd.seed(17)
        self.g.charge = 1
        self.g.launch()
        self.b = self.g.balls[0]
        self.s = self.g.island

    def shoot(self,x,y):
        b = self.b
        b.x,b.y,b.vx,b.vy = x,y,0,-1300
        self.g.update(.02)

    def test_jaws_and_frenzy(self):
        self.s.tags = self.s.summon_hits
        self.g.time = 3.4
        self.g.update(.01)
        self.shoot(self.s.mouth["x"],490)
        self.assertEqual(self.s.feeds,0)
        self.assertGreater(self.b.vy,0)
        for i in range(1,4):
            if i>1:
                self.g.time += .6
                for hit in range(2):
                    self.g.update(.01)
                    x,y,_ = self.s.runners[0]
                    self.shoot(x,y+48)
                    self.assertEqual(self.s.awake,hit==1)
                    self.g.time += .4
            else:
                self.g.time = 4
            self.g.update(.01)
            self.shoot(self.s.mouth["x"],490)
            self.assertEqual(self.b.state,"swallowed")
            self.assertEqual(self.s.feeds,i)
            for _ in range(70):
                self.g.update(1/60)
            self.assertEqual(self.b.state,"play")
            self.assertGreater(self.b.vy,900)
            self.assertFalse(self.s.awake)
            self.assertFalse(self.s.open)
            self.assertEqual(self.s.rows(self.g)[1][2],f"{i}/3")
        self.assertTrue(self.g.multiball)
        self.assertEqual(len(self.g.balls),3)
        for _ in range(66):
            self.g.update(1/60)
        self.assertFalse(any(b.state=="saucer" for b in self.g.balls))

    def test_wake_rex(self):
        for n in range(2):
            self.g.update(.01)
            self.shoot(self.s.mouth["x"],490)
            self.assertEqual(self.b.state,"play")
            self.assertLess(self.b.vy,0)
            self.assertFalse(self.s.awake)
            x,y,_ = self.s.runners[n]
            self.shoot(x,y+48)
            self.assertEqual(self.s.tags,n+1)
            self.g.time += .4
        self.assertTrue(self.s.awake)
        self.g.update(.01)
        self.shoot(self.s.mouth["x"],490)
        self.assertEqual(self.b.state,"swallowed")

    def test_stampede(self):
        self.g.update(.01)
        x,y,_ = self.s.runners[0]
        self.shoot(x,y+48)
        self.assertEqual(self.s.tags,1)
        self.assertGreater(self.b.vy,0)

    def test_fence_cave_and_ramp(self):
        for x in (400,445,490):
            self.shoot(x,613)
        self.assertFalse(self.g.table.cave_gate.active)
        self.g.save_left = 0
        self.shoot(134,570)
        self.assertEqual(self.g.save_left,10)
        self.shoot(446,570)
        self.assertEqual(self.b.state,"ramp")
        self.s.feeds,self.s.tags = 3,0
        for _ in range(80):
            self.g.update(1/60)
            if self.s.final:
                break
        self.assertEqual(self.s.rides,1)
        self.assertEqual(self.s.final,45)
        self.assertEqual(len(self.g.balls),3)
        self.s.final = .01
        self.g.update(.02)
        self.assertEqual(self.g.loop,2)
        self.assertFalse(self.s.awake)
        self.assertTrue(self.g.table.cave_gate.active)
        self.assertTrue(all(p.active for p in self.g.table.drops))

    def test_extinction_during_frenzy(self):
        self.g.start_multiball(self.s.mouth)
        self.s.feeds,self.s.tags,self.s.rides = 3,2,1
        self.s.check_final(self.g)
        self.assertEqual(len(self.g.balls),3)
        self.s.swallow(self.g,self.b)
        self.assertEqual(self.g.score,100000)
        self.assertEqual(self.s.jackpot,125000)

    def test_perimeter_return(self):
        for _ in range(180):
            self.g.update(1/60)
            if self.b.y>800 and self.b.vy>0:
                break
        self.assertTrue(65<self.b.x<519)
