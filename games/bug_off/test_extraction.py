import os
import tempfile
import unittest
from unittest.mock import patch

import game as G
import main


class ShipCallTests(unittest.TestCase):
    def on_pad(self,cpu=False):
        g = G.Game(2,cpu=cpu,seed=27)
        g.phase = "play"
        g.ex_state = "ready"
        g.enemies.clear()
        g.packs.clear()
        for p in g.players:
            p.reset_pos(*g.ex)
        return g

    def test_one_shared_hold(self):
        for cpu,buttons in [(True,(True,False)),(False,(False,True)),
                            (False,(True,False)),(False,(True,True))]:
            with self.subTest(cpu=cpu,buttons=buttons):
                g = self.on_pad(cpu)
                for frame in range(28):
                    g.update(.05,[dict(act=held) for held in buttons])
                    self.assertAlmostEqual(g.ex_hold,(frame+1)/28)
                self.assertEqual(g.ex_state,"countdown")

    def test_release_or_leave(self):
        for leave in (True,False):
            g = self.on_pad(True)
            for _ in range(10):
                g.update(.05,[dict(act=True)])
            progress = g.ex_hold
            if leave:
                g.players[0].x += 200
            g.update(.05,[dict(act=leave)])
            self.assertAlmostEqual(g.ex_hold,progress-.075)

    def test_penalty_only_for_not_boarding(self):
        for cpu in (True,False):
            for revived in (True,False):
                g = self.on_pad(cpu)
                g.level = 4
                mate = g.players[1]
                g.down(mate)
                if revived:
                    g.call_pod(mate)
                    g.upd_dead(mate,G.REDEPLOY_TIME)
                g.ex_state = "open"
                g.ex_wave = 5
                start = g.score
                g.upd_extraction(.91)
                self.assertEqual(g.phase,"complete")
                penalties = [(label,points) for label,points in g.summary["lines"] if points<0]
                self.assertEqual(penalties,[] if revived else [(mate.name+" LEFT BEHIND",-4000)])
                self.assertEqual(g.score-start,sum(value for _,value in g.summary["lines"]))


class RotationTests(unittest.TestCase):
    def test_puzzles_across_restarts(self):
        with tempfile.TemporaryDirectory(dir=".") as folder:
            with patch.object(main,"SAVE",os.path.join(folder,"save.json")):
                dealt = []
                for i in range(2*len(G.LESSONS)):
                    store = main.Store()
                    g = G.Game(1,seed=i,puzzle_bag=store.puzzle_bag)
                    dealt.extend(o.kind for o in g.objs if o.kind in G.PUZZLES)
                    store.save()
                self.assertCountEqual(dealt[:len(G.LESSONS)],G.LESSONS)
                self.assertCountEqual(dealt[len(G.LESSONS):],G.LESSONS)
                self.assertNotEqual(dealt[len(G.LESSONS)-1],dealt[len(G.LESSONS)])
