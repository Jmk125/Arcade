import unittest
import game as G


class HuntTests(unittest.TestCase):
    def encounter(self,kind):
        self.g = g = G.Game(1,seed=19)
        self.p = p = g.players[0]
        g.phase = "play"
        g.enemies.clear()
        p.inv = p.pod = 0
        p.x += 120
        self.obj = obj = G.OBJ_CLASS[kind](g,*g.start)
        g.objs = [obj]
        return obj.parts[0]

    def test_rotation(self):
        g = G.Game(seed=93)
        order = []
        for level in range(3,61,3):
            g.level = level
            order.extend(k for k in g.pick_kinds(5) if k in G.BOSSES)
        self.assertEqual(len(order),20)
        for i in range(0,20,5):
            self.assertEqual(set(order[i:i+5]),set(G.BOSSES))
        self.assertTrue(all(a!=b for a,b in zip(order,order[1:])))

    def test_ironhorn(self):
        e = self.encounter("ironhorn")
        g = self.g
        g.dmg_enemy(e,100,0)
        self.assertAlmostEqual(e.hp,e.mhp-18)
        for _ in range(14):
            g.upd_hunt(e,.05,{})
        self.assertEqual(e.state,"warning")
        self.p.y += 90
        for _ in range(34):
            g.upd_hunt(e,.05,{})
        self.assertEqual(e.state,"stunned")
        self.assertEqual(self.p.hp,self.p.mhp)
        g.dmg_enemy(e,100,0)
        self.assertAlmostEqual(e.hp,e.mhp-118)
        self.p.x,self.p.y = e.x+55,e.y
        for _ in range(50):
            g.upd_hunt(e,.05,{})
        self.assertEqual(e.state,"return")

    def test_prism(self):
        e = self.encounter("prism")
        g = self.g
        self.p.x = e.x+300
        g.dmg_enemy(e,100,0)
        self.assertEqual(e.hp,e.mhp)
        self.p.x = e.x+135
        g.dmg_enemy(e,100,0)
        self.assertEqual(e.hp,e.mhp-100)
        for _ in range(37):
            g.upd_hunt(e,.05,{})
        self.assertEqual(e.state,"sweep")
        e.face = 0
        g.upd_hunt(e,.01,{})
        self.assertLess(self.p.hp,self.p.mhp)
        g.dmg_enemy(e,100,0)
        self.assertEqual(e.hp,e.mhp-130)

    def test_completion_and_species_rank(self):
        for kind in G.HUNTS:
            first = self.encounter(kind)
            g = self.g
            for count in ([1,2,4] if kind=="splitter" else [1]):
                self.assertEqual(len(self.obj.points()),count)
                for part in self.obj.parts:
                    self.assertEqual(g.ex_state,"locked")
                    g.dmg_enemy(part,99999,0)
                    self.obj.update(.05)
            self.obj.update(.05)
            self.assertEqual(g.ex_state,"ready")
            self.assertEqual(g.boss_wins,{k:int(k==kind) for k in G.BOSSES})
            second = G.OBJ_CLASS[kind](g,*g.start).parts[0]
            self.assertGreater(second.mhp,first.mhp)
            self.assertGreater(second.cadence,first.cadence)
