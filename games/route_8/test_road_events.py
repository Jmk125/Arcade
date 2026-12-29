import unittest
from unittest.mock import Mock

import main
import road_events as ev
from rules import Route, Thing, Rider
from traffic import Traffic


class HighwayExtras(unittest.TestCase):
    def setUp(self):
        self.g=g=Traffic(2,seed=10)
        g.rival=g.chase_at=None
        g.things=[]
        g.wait=100
        self.r=g.riders[0]
        self.r.safe=0
        self.r.u=-27
        self.steer=[(0,0)]*2

    def test_shop_flow(self):
        g=self.g
        g.wallet=40
        g.over="finished"
        a=main.App.__new__(main.App)
        a.route,a.players,a.mode,a.wait=g,2,"over",2.
        a.controls,a.audio,a.t=Mock(),Mock(),0
        a.menu=Mock(side_effect=["BIKE SHOP",*ev.SHOP[:4],"RIDE ON"])
        a.OVER=a.after(g)
        a.i=a.paint=0
        a.update(.01)
        self.assertEqual(a.mode,"shop")
        for i in range(4):
            a.i=i
            a.update(.01)
        a.update(.01)
        self.assertEqual((a.mode,a.route.wallet,a.route.town),("play",4,2))
        self.assertEqual(a.route.spares,6)
        self.assertEqual(a.route.mods,{0,1,2})
        self.assertTrue(all(r.papers==16 for r in a.route.riders))
        a.route.hop(a.route.riders[0])
        self.assertGreater(a.route.riders[0].air,.5)
        self.assertEqual(ev.buy(a.route,0),"ALREADY FITTED")
        self.assertEqual(ev.buy(a.route,3),"NEED MORE COINS")

    def test_exit_team_and_return(self):
        g=self.g
        self.r.u=94
        g.things=[Thing("exit",94,62)]
        from unittest.mock import patch
        with patch("bonus.choose",return_value=0):
            g.step(.016,self.steer)
        cam=g.cam
        self.assertEqual(g.detour,0)
        for _ in range(600):
            if g.detour is None:break
            target=next((t for t in g.gems if not t.gone and t.v>=g.detour+60),None)
            dx=target.u-self.r.u if target else 0
            g.step(1/60,[(max(-1,min(1,dx)),0),(0,0)])
        self.assertIsNone(g.detour)
        self.assertEqual(g.cam,cam)
        self.assertGreaterEqual(g.detour_count,20)
        self.assertEqual(g.spares,6)
        self.assertGreater(g.wallet,0)

    def test_launch_trick_and_coins(self):
        g=self.g
        g.speed=150
        g.things=[Thing("ramp",-27,61),Thing("skycoin",-27,120),Thing("truck",-27,145)]
        g.step(.01,self.steer)
        g.hop(self.r)
        for _ in range(75):g.step(1/60,self.steer)
        self.assertEqual((self.r.score,g.tricks,g.wallet,g.crashes),(200,1,1,0))

    def test_pass_and_draft(self):
        truck=Thing("truck",-27,135)
        for _ in range(30):ev.passing(self.g,self.r,[truck],.016)
        self.assertGreater(self.r.boost,0)
        car=Thing("car",-5,55)
        ev.passing(self.g,self.r,[car],.016)
        ev.passing(self.g,self.r,[car,Thing("car",-5,55)],.016)
        self.assertEqual((self.r.score,self.r.combo),(150,2))

    def test_cargo_and_gold(self):
        g=self.g
        ev.collect(g,Thing("fragile",-27,60))
        g.crash(g.riders[1])
        self.assertEqual(g.cargo,0)
        ev.golden(g,self.r)
        self.assertEqual((g.gold,g.paint),(1,1))
        g.cam=g.length-.2
        g.step(.02,self.steer)
        self.assertEqual(self.r.score,1250)
        g.crash(self.r)
        self.assertIsNone(g.cargo)

    def test_chase_and_rival(self):
        g=self.g
        g.chase_at=0
        g.rival=Rider(0,0)
        g.rival_v,g.rival_speed=4000,155
        g.cam=g.length-40
        ev.events(g,.01)
        self.assertEqual(g.race_result,"RACE WON +500")
        self.assertEqual([c.kind for c in g.things],["runner","police"])
