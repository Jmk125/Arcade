import unittest
from unittest.mock import Mock

import game as G
import main


class BoardingTests(unittest.TestCase):
    def landed(self,n=2,cpu=False):
        g = G.Game(n,cpu=cpu,seed=78)
        g.phase = "play"
        g.ex_state = "landing"
        g.ex_wave = 100
        for p in g.players:
            p.reset_pos(g.ex[0]+200,g.ex[1])
        g.upd_extraction(3)
        self.assertEqual(g.boarding_seconds,30)
        return g

    def test_deadline(self):
        for cpu in (True,False):
            for onboard in (0,1):
                g = self.landed(cpu=cpu)
                g.players[onboard].x = g.ex[0]
                for _ in range(599):
                    g.upd_extraction(.05)
                self.assertEqual(g.ex_state,"open")
                self.assertEqual(g.boarding_seconds,1)
                g.upd_extraction(.05)
                self.assertEqual(g.phase,"complete")
                self.assertEqual(g.boarded,(onboard,))
                self.assertIn((g.players[1-onboard].name+" LEFT BEHIND",-1000),g.summary["lines"])
                self.assertNotIn("NO ONE LEFT BEHIND",dict(g.summary["lines"]))

    def test_empty_departure(self):
        for n in (1,2):
            g = self.landed(n)
            g.ex_clock = 29.98
            g.update(.05,[])
            self.assertEqual(g.phase,"gameover")
            self.assertEqual(g.ex_state,"liftoff")
            self.assertIsNone(g.summary)
            self.assertEqual(g.planets,0)
            self.assertTrue(g.reinf)

    def test_last_instant(self):
        g = self.landed()
        g.ex_clock = 29.98
        for p in g.players:
            p.x = g.ex[0]
        g.upd_extraction(.05)
        self.assertEqual(g.boarded,(0,1))
        self.assertIn("NO ONE LEFT BEHIND",dict(g.summary["lines"]))


class SupplyAndPuzzleTests(unittest.TestCase):
    def test_supplies(self):
        g = G.Game(2,seed=7)
        a,b = g.players
        for kind in ("health","grenade"):
            for p in (a,b):
                p.up.update(health=1,nades=1)
                p.reset_pos(*g.start)
                p.grenades = p.gcap()
            item = dict(kind=kind,x=a.x+60,y=a.y,age=0)
            g.pickups = [item]
            g.upd_pickups(.05)
            self.assertEqual(item["x"],a.x+60)
            item["x"] = a.x
            g.upd_pickups(.05)
            self.assertEqual(g.pickups,[item])
            b.hp -= 1
            b.grenades -= 1
            g.upd_pickups(.05)
            self.assertFalse(g.pickups)
            self.assertEqual(b.hp,b.mhp if kind=="health" else b.mhp-1)
            self.assertEqual(b.grenades,b.gcap() if kind=="grenade" else b.gcap()-1)

    def test_return_to_terminal(self):
        g = G.Game(2,seed=44)
        a,b = g.players
        o = G.SlideObj(g,*g.start)
        o.interact(a,True,True,0)
        o.feed(a,{"fp":[o.sol[0]]},.05)
        snapshot = o.pic,o.tiles[:],o.blank,o.moves
        for _ in range(17):
            o.feed(a,{"act":True},.05)
        self.assertIsNone(o.hacker)
        o.interact(b,True,True,0)
        self.assertEqual(snapshot,(o.pic,o.tiles,o.blank,o.moves))

    def test_academy_resume(self):
        app = main.App.__new__(main.App)
        app.lesson,app.training_i = G.LESSONS.index("slide"),0
        app.saved_slides = {}
        app.sfx = app.pad = Mock()
        app.start_practice()
        board = app.practice.terminal
        board.move(board.sol[0])
        app.leave_practice()
        app.start_practice()
        self.assertIs(app.practice.terminal,board)
        self.assertEqual(board.moves,1)
        self.assertIs(board.hacker,app.practice.player)
