import unittest

from rules import Thing
from traffic import APPROACHES, LOCAL, Traffic


class Approaches(unittest.TestCase):
    def test_destination_rotation(self):
        for town in range(1,11):
            g = Traffic(1,seed=42,town=town)
            kinds = {t.kind for t in g.things}
            self.assertEqual(kinds & LOCAL,set(APPROACHES[town%5][1:]))
            self.assertEqual(len(g.rows)*5,g.coins_out)

    def test_split_sweep_pays_per_coin(self):
        g = Traffic(2,seed=10)
        coins = [t for t in g.things if t.kind=="coin"]
        for i,coin in enumerate(coins[:5]):
            g._collect(g.riders[i%2],coin)
        self.assertEqual([r.score for r in g.riders],[150,100])
        self.assertEqual(g.sweeps,1)
        self.assertEqual(g.row_progress,0)
        g._collect(g.riders[0],coins[5])
        self.assertEqual(g.row_progress,1)
        g.cam = coins[9].v
        self.assertEqual(g.row_progress,0)

    def test_vehicle_clears_obstacle(self):
        g = Traffic(1,seed=1)
        g.things = [Thing("rock",27,180),Thing("parked",27,180)]
        g.step(.01,[(0,0)])
        self.assertEqual([t.kind for t in g.things],["parked"])

    def test_hop_and_contact(self):
        for _,obstacle,patch in APPROACHES:
            for kind in (obstacle,patch):
                g = Traffic(1,seed=5)
                r = g.riders[0]
                r.safe = 0
                t = Thing(kind,r.u,r.lead)
                t.phase = 1
                r.z = 20
                g._local_hit(r,t)
                self.assertEqual((r.effect_time,g.crashes),(0,0))
                r.z = 0
                g._local_hit(r,t)
                self.assertTrue(r.effect_time>0 if kind==patch else g.crashes==1)
