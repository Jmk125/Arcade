import unittest
from game import Game
from tables import KrakenCove


class CoveTest(unittest.TestCase):
    def setUp(self):
        self.g = Game(KrakenCove(),{})
        self.g.charge = 1
        self.g.launch()
        self.b = self.g.balls[0]
        self.s = self.g.kraken
        self.g.update(.01)

    def clear_arms(self):
        for i in sorted(self.s.live):
            self.assertEqual(self.s.phase,"arms")
            for hp in range(self.s.arm_hp[i],0,-1):
                x,y = self.s.tips[i]
                self.b.x,self.b.y,self.b.vx,self.b.vy = x,y+45,0,-1100
                self.g.update(.012)
                self.assertEqual(self.s.arm_hp[i],hp-1)
                self.assertEqual(i in self.s.live,hp>1)
            self.assertNotIn(i,self.s.live)
        self.assertEqual(self.s.phase,"head")
        self.assertEqual(self.s.left,30)

    def hit_head(self):
        self.g.time += .4
        self.s.update(self.g,0)
        x,y = self.s.center
        self.b.x,self.b.y,self.b.vx,self.b.vy = x,y+84,0,-1200
        self.g.update(.012)

    def test_timeout_retry(self):
        self.clear_arms()
        self.hit_head()
        self.assertEqual(self.s.hits,1)
        self.s.left = .02
        self.g.update(.03)
        self.assertEqual(self.s.phase,"arms")
        self.assertEqual(len(self.s.live),4)
        self.assertEqual(self.s.hits,0)
        self.clear_arms()

    def test_win_loot_and_reset(self):
        self.clear_arms()
        for i in range(6):
            self.hit_head()
            self.assertEqual(self.s.hits,i+1)
        self.assertEqual(self.g.score,190000)
        self.assertEqual(self.s.phase,"treasure")
        self.assertEqual(len(self.g.balls),3)
        self.assertTrue(self.g.multiball)
        for _ in range(100):
            self.g.update(1/60)
        self.assertTrue(all(b.state=="play" for b in self.g.balls))
        for value in (25000,50000):
            self.g.time += .5
            self.b.x,self.b.y,self.b.vx,self.b.vy = 292,568,0,-800
            before = self.g.score
            self.g.sensors(self.b)
            self.assertEqual(self.g.score-before,value)
        self.g.save_left = 0
        for b in self.g.balls[1:]:
            b.y = 1100
        self.g.check_balls(.01)
        self.assertEqual(self.s.phase,"arms")
        self.assertEqual(len(self.s.live),8)
        self.assertFalse(self.g.multiball)

    def test_progressive_health(self):
        for arm_hp,hp in enumerate((6,8,10,12),2):
            self.assertEqual(self.s.arm_hp,[arm_hp]*8)
            self.clear_arms()
            self.assertEqual(self.s.hp,hp)
            self.s.strike(self.g,"head")
            self.assertAlmostEqual(self.s.objective()[1],(hp-1)/hp)
            self.s.left = .01
            self.s.update(self.g,.02)
            self.assertEqual(sum(self.s.arm_hp),4*arm_hp)
            self.clear_arms()
            self.assertEqual(self.s.hp,hp)
            for _ in range(hp-1):
                self.s.strike(self.g,"head")
            self.assertEqual(self.s.phase,"head")
            self.assertEqual(self.s.hp,1)
            self.s.fire(self.g)
            self.g.time += .5
            self.s.update(self.g,.01)
            self.assertEqual(self.s.hp,0)
            self.assertEqual(self.s.phase,"treasure")
            self.g.save_left = 0
            for ball in self.g.balls[1:]:
                ball.state = "dead"
            self.g.check_balls(.01)
        self.assertEqual(Game(KrakenCove(),{}).kraken.hp,6)

    def test_cannon_retargets(self):
        for lane in self.g.table.rollovers:
            if lane["light"]:
                self.g.on_rollover(lane,self.b)
        self.assertIsNotNone(self.s.shot)
        self.s.strike(self.g,0)
        self.assertEqual(self.s.arm_hp,[1]+[2]*7)
        self.s.strike(self.g,0)
        for _ in range(26):
            self.g.update(1/60)
        self.assertEqual(len(self.s.live),7)
        self.assertEqual(self.s.arm_hp,[0,1]+[2]*6)

    def test_submerged_center_is_clear(self):
        self.b.x,self.b.y,self.b.vx,self.b.vy = 292,550,0,-1300
        self.g.update(.05)
        self.assertLess(self.b.vy,0)
        self.assertEqual(self.s.hits,0)
