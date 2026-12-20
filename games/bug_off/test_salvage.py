import unittest
from pathlib import Path

import pygame
import game as G
import render


class SalvageTests(unittest.TestCase):
    def setUp(self):
        self.g = G.Game(2, seed=42)
        self.g.phase = "play"
        self.a, self.b = self.g.players
        for p in self.g.players:
            p.inv = p.pod = 0

    def find(self, kind):
        self.g.salvage.pods = [(self.b.x,self.b.y,kind)]
        self.g.salvage.collect(self.g)

    def test_shared_lives(self):
        g = self.g
        g.reinf = 0
        g.advance()
        self.assertEqual(g.reinf,0)
        self.find("life")
        self.assertEqual(g.reinf,1)
        g.begin_upgrades()
        g.up_choices = [["reinf"],["health"]]
        g.choose(0,0)
        g.choose(1,0)
        self.assertEqual(g.reinf,2)
        g.reinf = 9
        self.find("life")
        self.assertEqual(g.reinf,9)
        self.assertTrue(g.salvage.pods)

    def test_map_growth(self):
        g = self.g
        for level in range(1,14):
            self.assertEqual((g.W,g.H),(1900+160*min(level,10),2700+240*min(level,10)))
            self.assertEqual(len(g.objs),min(8,2+level//2)+int(g.hive is not None))
            self.assertEqual(len(g.salvage.pods),2+min(level,10)//2)
            self.assertEqual(sum(k=="life" for x,y,k in g.salvage.pods),1)
            for x,y,k in g.salvage.pods:
                self.assertFalse(g.in_rock(x,y,50))
            g.advance()

    def test_hidden_until_scanned(self):
        pygame.font.init()
        r = render.Renderer(str(Path(__file__).parent / "assets" / "font.ttf"))
        g = self.g
        def draw():
            surf = pygame.Surface((120,180))
            r.draw_map(surf,g,0,0,0)
            return pygame.image.tostring(surf,"RGB")
        pods = g.salvage.pods
        g.salvage.pods = []
        baseline = draw()
        g.salvage.pods = pods
        self.assertEqual(draw(),baseline)
        self.b.up["scanner"] = 1
        self.assertNotEqual(draw(),baseline)
        g.begin_upgrades()
        for choices in g.up_choices:
            self.assertNotIn("scanner",choices)

    def test_ammo_and_timers(self):
        g = self.g
        self.find("ammo")
        for p in g.players:
            for weapon in G.WEAPON_ORDER:
                p.weapon,p.ammo = weapon,5
                g.shoot(p)
                self.assertEqual(p.ammo,5)
        for k in ("arc","blade","repair"):
            self.find(k)
        g.salvage.tick(g,3)
        g.advance()
        g.update(.05,[])
        self.assertEqual({k:v for k,v in g.salvage.timers.items() if v},dict(arc=37,blade=42,repair=27))
        for p in g.players:
            g.shoot(p)
            self.assertEqual(p.ammo,4)
        g.salvage.tick(g,45)
        self.assertFalse(any(g.salvage.timers.values()))

    def test_automatic_warp_per_player(self):
        g = self.g
        self.find("warp")
        for p in g.players:
            before = p.x,p.y
            g.hurt_player(p,10)
            self.assertNotEqual(before,(p.x,p.y))
            self.assertFalse(g.in_rock(p.x,p.y,10))
            self.assertEqual(p.hp,p.mhp)
            p.inv = 0
            g.hurt_player(p,10)
            self.assertLess(p.hp,p.mhp)
        g.advance()
        self.assertTrue(g.salvage.warp)
        self.assertEqual(self.a.warp_cd,15)

    def test_extra_attacks_and_repair(self):
        g = self.g
        self.find("blade")
        self.find("repair")
        self.a.hp = 10
        g.salvage.tick(g,1)
        self.assertEqual(self.a.hp,13)
        e = g.add_enemy("brute",self.a.x,self.a.y-50,None)
        hp = e.hp
        g.salvage.fire(g,self.a)
        self.assertEqual(e.hp,hp-48)
        self.find("arc")
        g.salvage.fire(g,self.b)
        # P2 also got the sword, so the second attack stacks both hits.
        self.assertEqual(e.hp,hp-48-48-34)
