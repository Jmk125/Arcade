import random
import unittest

import bonus
import road_events
from traffic import Traffic


class Secrets(unittest.TestCase):
    def test_weights_and_no_repeat(self):
        self.assertEqual(bonus.WEIGHTS,(15,13,13,12,12,10,9,8,6,2))
        rng=random.Random(42)
        for last in range(10):
            seen={bonus.choose(rng,last) for _ in range(2000)}
            self.assertEqual(seen,set(range(10))-{last})

    def test_each_stage_restores_the_highway(self):
        for players in (1,2):
            for index in range(10):
                with self.subTest(index=index,players=players):
                    g=Traffic(players,seed=12)
                    g.cam=702
                    lives=g.spares
                    positions=[(r.u,r.lead) for r in g.riders]
                    road_events.enter_detour(g,index)
                    for frame in range(700):
                        if frame%40==0:g.hop(g.riders[0])
                        if frame%13==0:g.throw(g.riders[0],-1)
                        if frame%96==0:g.ring(g.riders[0])
                        g.step(1/30,[(0,0)]*players)
                        if g.detour is None:break
                    self.assertIsNone(g.detour)
                    self.assertEqual(g.cam,702)
                    self.assertGreaterEqual(g.spares,lives)
                    self.assertEqual([(r.u,r.lead) for r in g.riders],positions)
                    self.assertEqual(g.stage.result,sum(r.score for r in g.riders))

    def test_galaxy_unlock_and_practice(self):
        g=Traffic(seed=34)
        g.parts=7
        for practice in (True,False):
            road_events.enter_detour(g,9,practice)
            g.stage.hit(g,next(a for a in g.stage.items if a.kind=="part"),0)
            self.assertEqual((g.parts,g.paint),(7,0) if practice else (8,4))
            g.stage.finish(g)
        self.assertEqual(road_events.buy(g,4),"CLASSIC")
        self.assertEqual(road_events.buy(g,4),"GALAXY")

    def test_letters_activate_multiball(self):
        g=Traffic(seed=6)
        road_events.enter_detour(g,8)
        for a in [a for a in g.stage.items if a.kind=="letter"][:8]:
            g.stage.hit(g,a,0)
        self.assertEqual(len(g.stage.letters),8)
        self.assertTrue(any(a.kind=="silver" for a in g.stage.items))

    def test_infinite_papers_and_spirit_vision(self):
        g=Traffic(seed=4)
        r=g.riders[0]
        r.papers=0
        road_events.enter_detour(g,6)
        g.ring(r)
        g.throw(r,1)
        self.assertTrue(g.stage.reveal)
        self.assertEqual(len(g.stage.shots),1)
        self.assertEqual(r.papers,0)
