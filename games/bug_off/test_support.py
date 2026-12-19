import unittest
import fieldbook
import game as G
import salvage


class SupportTests(unittest.TestCase):
    def setUp(self):
        self.g = G.Game(2, ff=True, seed=74)
        self.g.phase = "play"
        self.g.enemies.clear()
        self.p, self.q = self.g.players
        for p in self.g.players:
            p.pod = p.inv = 0
        self.gear = self.g.salvage

    def find(self, key):
        self.gear.pods = [(self.p.x,self.p.y,key)]
        self.gear.collect(self.g)
        self.assertEqual(self.gear.timers[key],salvage.TIMED[key])

    def bug(self, dx, kind="brute"):
        return self.g.add_enemy(kind,self.p.x+dx,self.p.y,None)

    def test_shield_before_warp(self):
        self.find("shield")
        self.gear.warp = True
        for p in self.g.players:
            self.g.hurt_player(p,50,hazard=True)
            self.assertEqual(p.hp,p.mhp)
            self.assertEqual(p.warp_cd,0)
        self.gear.tick(self.g,15)
        self.g.hurt_player(self.p,10)
        self.assertGreater(self.p.warp_cd,0)

    def test_drone_without_firing(self):
        self.find("drone")
        bug = self.bug(110)
        self.gear.tick(self.g,.05)
        self.assertEqual(bug.hp,bug.mhp-36)
        self.gear.tick(self.g,.05)
        self.assertEqual(bug.hp,bug.mhp-36)

    def test_decoy(self):
        self.find("decoy")
        self.gear.tick(self.g,.05)
        self.p.x += 100
        self.q.x += 100
        bug = self.bug(-65,"crawler")
        self.g.upd_enemies(.05,self.g.build_grid())
        self.assertLess(bug.vx,0)
        self.gear.tick(self.g,25)
        self.assertIsNone(self.p.decoy)

    def test_cryo(self):
        self.find("cryo")
        self.p.face = (1,0)
        bug = self.bug(50)
        boss = self.g.boss_part("boss","queen",self.p.x+100,self.p.y)
        self.gear.fire(self.g,self.p)
        self.assertGreater(bug.frozen,0)
        self.assertEqual(boss.frozen,0)
        x = bug.x
        self.g.upd_enemies(.05,self.g.build_grid())
        self.assertEqual(bug.x,x)
        self.g.dmg_enemy(bug,500,self.p.i)
        self.assertTrue(bug.dead)

    def test_orbital_telegraph_and_safe_impact(self):
        self.find("orbital")
        bug = self.bug(20)
        self.gear.tick(self.g,.05)
        self.assertEqual(len(self.gear.fields),2)
        self.assertEqual(bug.hp,bug.mhp)
        self.gear.tick(self.g,.8)
        self.assertTrue(bug.dead)
        self.assertEqual(self.p.hp,self.p.mhp)

    def test_gravity_pull_and_carry(self):
        self.find("gravity")
        target = self.bug(60)
        bug = self.bug(150)
        x = bug.x
        self.gear.tick(self.g,.05)
        self.gear.tick(self.g,.05)
        self.assertLess(bug.x,x)
        self.gear.tick(self.g,1.3)
        self.assertTrue(target.dead)
        self.gear.tick(self.g,5)
        self.g.advance()
        self.assertFalse(self.gear.fields)
        self.assertGreater(self.gear.timers["gravity"],0)

    def test_guide_coverage(self):
        self.assertEqual(set(fieldbook.PODS),set(salvage.LABELS))
        self.assertEqual(set(salvage.SHORT),set(salvage.TIMED))
        self.assertEqual(set(fieldbook.SUPPLIES),set(G.WEAPONS)|{"health","grenade"})
        for section,keys in enumerate(fieldbook.GROUPS):
            for key in keys:
                self.assertTrue(all(fieldbook.details(section,key)))
