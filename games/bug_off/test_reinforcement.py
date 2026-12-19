import unittest
import game as G


def mission(n=2, cpu=False):
    g = G.Game(n, seed=78, cpu=cpu)
    g.phase = "play"
    for p in g.players:
        p.inv = p.pod = 0
    return g


class ReinforcementTests(unittest.TestCase):
    def test_hold_and_live_drop(self):
        g = mission()
        caller, mate = g.players
        mate.suit = 5
        g.down(mate)
        for _ in range(110):
            g.update(.05, [])
        self.assertFalse(mate.alive)
        self.assertFalse(mate.respawn)
        caller.x = mate.x - 30
        for _ in range(15):
            g.update(.05, [dict(act=True, actp=True)])
        self.assertGreater(mate.revive, 0)
        self.assertEqual(caller.grenades, 2)
        g.update(.05, [])
        self.assertEqual(mate.revive, 0)
        for _ in range(30):
            g.update(.05, [dict(act=True)])
        self.assertGreater(mate.respawn, 0)
        self.assertEqual(g.reinf, 3)
        start = caller.x
        for _ in range(60):
            g.update(.05, [dict(mx=-1)])
        self.assertLess(caller.x, start-100)
        self.assertTrue(mate.alive)
        self.assertEqual(mate.suit, 5)

    def test_cpu_shares_lives(self):
        g = mission(cpu=True)
        human, cpu = g.players
        g.reinf = 2
        g.down(human)
        for _ in range(110):
            g.update(.05, [])
        self.assertTrue(human.alive)
        self.assertEqual(g.reinf, 1)
        g.down(cpu)
        human.x, human.y = cpu.x, cpu.y
        for _ in range(92):
            g.update(.05, [dict(act=True)])
        self.assertTrue(cpu.alive)
        self.assertEqual(g.reinf, 0)

    def test_committed_pod_survives_caller_death(self):
        g = mission()
        mate, caller = g.players
        g.reinf = 1
        g.down(mate)
        caller.x = mate.x
        for _ in range(30):
            g.update(.05, [{},dict(act=True)])
        g.down(caller)
        for _ in range(61):
            g.update(.05, [])
        self.assertEqual(g.phase, "play")
        self.assertTrue(mate.alive)
        self.assertFalse(g.can_revive(caller))

    def test_solo(self):
        g = mission(1)
        p = g.players[0]
        g.reinf = 1
        g.down(p)
        for _ in range(60):
            g.update(.05, [])
        self.assertTrue(p.alive)
        self.assertEqual(g.reinf, 0)
        g.down(p)
        g.update(.05, [])
        self.assertEqual(g.phase, "gameover")
