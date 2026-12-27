"""The full-width crossing and co-op delivery contract."""
import random
import unittest
from unittest.mock import patch
import game
import campaign


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(37)
        g = self.g = game.Game(2, seed=37)
        g.plan = dict(planet="VERDANT", missions=["bridge","power","rescue"], secret=False, god=False)
        g.next_planet()
        self.job = g.objs[0]
        g.secrets.target = None
        for p in g.players:
            p.pod = 0

    def test_banks_and_deck(self):
        g, o = self.g, self.job
        x,y = o.start
        self.assertLess(g.start[0], o.anchor[0])
        self.assertGreater(g.ex[0], x+115)
        self.assertFalse(g.in_rock(*o.anchor, 20))
        for p in g.players:
            for v in (14, y, g.H-14):
                p.x, p.y = x-111, v
                campaign.block(g,p,(x-116,v))
                self.assertEqual(p.x, x-116)
                self.assertTrue(g.in_rock(x,v))
        o.done = True
        self.assertFalse(g.in_rock(x,y,10))
        self.assertTrue(g.in_rock(x,y+70))
        p.x,p.y = x,y+32
        campaign.block(g,p,(x,y+28))
        self.assertEqual(p.y,y+28)

    def test_team_defense(self):
        g, o = self.g, self.job
        a,b = g.players
        a.x,a.y = b.x,b.y = o.anchor
        with patch.object(g,"spawn_wave") as wave:
            for n in range(3):
                o.interact(a,True,False,.1)
                self.assertTrue(o.usable())
                o.interact(a,True,True,.1)
                o.update(1)
                o.interact(b,True,True,.1)
                a.x,a.y = b.x,b.y = g.start
                o.update(20)
                self.assertTrue(o.paused)
                self.assertEqual(o.timer,o.WAIT-1)
                b.x,b.y = o.anchor
                for _ in range(22):
                    o.update(.5)
                self.assertEqual(len(o.fixed),n+1)
                self.assertEqual(g.crossing_open(), n==2)
                a.x,a.y = o.anchor
            self.assertEqual(wave.call_count,6)
            self.assertTrue(o.done)

    def test_cpu_crosses_after_construction(self):
        g, o = self.g, self.job
        g.phase = "play"
        g.enemies.clear()
        o.done = True
        lead, buddy = g.players
        buddy.cpu = True
        lead.x,lead.y = o.x+280,o.y+80
        buddy.x,buddy.y = o.x-250,o.y+310
        for _ in range(240):
            g.upd_player(buddy,g.ai_input(buddy,1/30),1/30)
            if abs(buddy.x-o.x)<115:
                self.assertLess(abs(buddy.y-o.y),31)
        self.assertGreater(buddy.x,o.x+115)

    def test_secret_waits_for_the_deck(self):
        g, o = self.g, self.job
        g.secrets.target, g.secrets.key = o, "bridge"
        p = g.players[0]
        p.x,p.y = o.anchor
        for i in range(3):
            o.interact(p,True,True,.1)
            o.update(o.WAIT)
            self.assertEqual(g.secrets.waiting,i==2)
        self.assertTrue(g.crossing_open())
        self.assertFalse(o.done)
        self.assertEqual(g.secrets.site,o.start)
