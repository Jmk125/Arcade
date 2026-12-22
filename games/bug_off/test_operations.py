import math
import random
import unittest
from unittest.mock import patch
from pathlib import Path
import pygame
import game as G
import render
import operations as ops
import drills


def visit(g,name):
    g.theme_bag[-1] = next(t for t in G.THEMES if t["name"]==name)
    g.next_planet()
    g.phase = "play"
    for p in g.players:
        p.pod = 0
    return g.players[0]


class Fields(unittest.TestCase):
    def setUp(self):
        self.g = G.Game(1,seed=25)
        self.p = visit(self.g,"OCEANIC")
        self.g.rocks.clear()

    def make(self,k):
        g = self.g
        g.enemies.clear()
        g.ex_state = "locked"
        g.objs = [G.OBJ_CLASS[k](g,900,1000)]
        return g.objs[0]

    def test_all_jobs(self):
        g,p = self.g,self.p
        for k in ops.MISSIONS:
            with self.subTest(kind=k):
                o = self.make(k)
                if k in ("eggs","roots","specimen"):
                    for e in o.parts:
                        g.dmg_enemy(e,99999)
                if k=="artillery":
                    o.elapsed = .5
                for _ in range(16):
                    if not o.targets():
                        break
                    p.x,p.y = o.targets()[0]
                    self.assertIs(g.interact_target(p),o)
                    o.interact(p,True,True,2)
                    if k=="artillery" and not o.remaining() and (p.x,p.y)==o.start:
                        self.assertFalse(o.done)
                        o.elapsed = 0
                        o.interact(p,True,True,2)
                if k=="recorder":
                    self.assertIs(p.carry,o)
                    p.carry.drop()
                    self.assertIsNone(p.carry)
                    o.interact(p,True,True,2)
                if k in ("scientists","recorder"):
                    p.x,p.y = g.ex
                if k in ("drill","rover"):
                    g.enemies.clear()
                for _ in range(250):
                    if o.done:break
                    if k in ("rover","drill"):
                        p.x,p.y=o.x,o.y
                        if not o.active:o.interact(p,True,True,.1)
                    elif o.phase=="finale":
                        p.x,p.y=o.anchor
                    o.update(.5)
                self.assertTrue(o.done)
                self.assertEqual(g.ex_state,"ready")

    def test_retries(self):
        g,p = self.g,self.p
        for k in ("reactor","pumps"):
            o = self.make(k)
            p.x,p.y = o.sites[0]
            o.interact(p,True,True,2)
            o.update(25)
            self.assertFalse(o.fixed)
            self.assertEqual(len(o.targets()),3)
        o = self.make("eggs")
        p.x,p.y = o.start
        o.update(21)
        self.assertEqual(len(o.points()),6)
        for e in o.parts:
            g.dmg_enemy(e,1000)
        o.update(.1)
        self.assertTrue(o.done)
        o = self.make("rover")
        p.x,p.y = o.x,o.y
        o.interact(p,True,True,.1)
        g.add_enemy("crawler",o.x,o.y,None)
        p.x += 300
        o.update(11)
        self.assertFalse(o.active)
        self.assertTrue(o.usable())

    def test_water_and_throw(self):
        g,p = self.g,self.p
        g.objs = []
        for phase,fins,mult in [("clear",0,.55),("active",0,.42),("active",1,1)]:
            g.weather.phase = phase
            p.x,p.y = 540,540
            p.up["fins"] = fins
            g.upd_player(p,{"mx":1},.1)
            self.assertAlmostEqual(p.vx,168*mult)
        p.face = (1,0)
        p.grenades = 3
        for secs,dist in [(0,115),(.55,207.5),(2,300)]:
            g.upd_player(p,{"actp":True,"act":True},.01)
            g.upd_player(p,{"act":True},secs)
            self.assertIsNotNone(p.charge)
            g.upd_player(p,{},.01)
            self.assertAlmostEqual(g.nades[-1][2]-p.x,dist)
        self.assertEqual(p.grenades,0)
        o = self.make("pipeline")
        p.grenades = 1
        p.x,p.y = o.sites[0]
        g.upd_player(p,{"actp":True,"act":True},.1)
        self.assertIsNone(p.charge)

    def test_hive(self):
        g = self.g
        p = visit(g,"THE HIVE")
        h = g.hive
        self.assertEqual(len(h.points()),3)
        for e in h.organs.values():
            g.dmg_enemy(e,9999)
        h.update(.1)
        self.assertEqual(h.phase,"sealed")
        for o in g.objs[:-1]:
            o.done = True
        h.update(.1)
        h.update(2.1)
        self.assertEqual(g.ex_state,"locked")
        p.x,p.y = h.x-120,h.y
        for _ in range(31):
            h.update(.1)
        self.assertTrue(h.rings and h.tendrils and g.bullets)
        g.dmg_enemy(h.heart,9999)
        h.update(.1)
        self.assertTrue(h.done)
        self.assertEqual(g.hive_wins,1)
        p.x,p.y = g.start
        for i in range(900):
            h.update(.1)
            g.upd_extraction(.1)
            if i==599:
                self.assertEqual(g.ex_state,"open")
            if i<899:
                self.assertEqual(g.phase,"play")
        self.assertEqual(g.phase,"gameover")
        visit(g,"THE HIVE")
        self.assertEqual(len(g.hive.points()),4)
        self.assertGreater(next(iter(g.hive.organs.values())).hp,e.mhp)

    def test_render(self):
        pygame.font.init()
        r = render.Renderer(str(Path(__file__).parent/"assets"/"font.ttf"))
        s = pygame.Surface((render.CW,render.CH))
        for n,cpu in [(1,False),(2,True),(2,False)]:
            g = self.g = G.Game(n,cpu=cpu,seed=42)
            p = visit(g,"OCEANIC")
            for k in ops.MISSIONS:
                o = self.make(k)
                p.x,p.y = o.start
                g.update(.016,[])
                r.draw(s,g,1)
            p = visit(g,"THE HIVE")
            p.x,p.y = g.hive.points()[0]
            p.charge = .8
            with patch.object(r,"prompt") as prompt:
                r.draw(s,g,2)
                self.assertIn("RELEASE ACTION TO THROW",[c.args[1] for c in prompt.call_args_list])

    def test_flip_from_visible_board(self):
        # Row reduction over GF(2). Derive each switch from grid geometry only.
        rng = random.Random(7)
        for level in (1,3,6):
            for trial in range(100):
                b = drills.Drill("flip",level)
                n = b.n
                for _ in range(trial%12):
                    b.flip(rng.randrange(n*n))
                basis = {}
                for i in range(n*n):
                    move = 1<<i
                    mask = sum(1<<j for j in range(n*n)
                               if abs(i//n-j//n)+abs(i%n-j%n)<=1)
                    while mask:
                        bit = mask.bit_length()
                        if bit not in basis:
                            basis[bit] = mask,move
                            break
                        row,choice = basis[bit]
                        mask ^= row
                        move ^= choice
                lights = sum(1<<i for i in b.marked)
                answer = 0
                while lights:
                    row,choice = basis[lights.bit_length()]
                    lights ^= row
                    answer ^= choice
                for i in range(n*n):
                    if answer>>i&1:
                        b.cursor = i
                        b.input({"fp":["d"]},.01)
                self.assertTrue(b.input({"fp":["r"]},.01))
