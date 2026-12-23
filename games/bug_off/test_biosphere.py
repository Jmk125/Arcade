import unittest, math, random
from unittest.mock import patch
import tempfile
import os
import pygame as pg
import game as G
import main,render,bio_art,biosphere as bio
from test_operations import visit

class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.font.init()
        cls.r=render.Renderer("assets/font.ttf")

    def setUp(self):
        random.seed(81)
        self.s=pg.Surface((960,540))

    def test_all_worlds(self):
        self.assertEqual(len(G.THEMES),25)
        self.assertEqual(set(bio.HOME),{t["name"] for t in G.THEMES})
        self.assertEqual(len(set(bio.HOME.values())),25)
        self.assertFalse(set(G.BOSSES)&set(bio.SPEC))
        g=G.Game(2,seed=201)
        for name,k in bio.HOME.items():
            with self.subTest(planet=name):
                p=visit(g,name)
                self.assertEqual(g.native,k)
                self.assertIn(k,[e.kind for e in g.enemies])
                self.assertFalse(set(bio.SPEC).intersection(e.kind for e in g.enemies)-{k})
                g.enemies.clear()
                g.rocks.clear()
                g.objs=[]
                g.packs.clear()
                g.hive=None
                g.wild=[]
                p.inv=20
                p.x,p.y=g.start
                p.up["visor"]=1
                e=g.add_enemy(k,p.x+86,p.y,None)
                e.cooldown=0
                a=g.add_enemy("crawler",p.x+138,p.y,None)
                a.hp*=.6
                g.carcasses.append((e.x,e.y,0))
                g.rock_list=[(e.x,e.y,30,1)]
                for i in range(30):
                    g.update(.05,[{},{}])
                    if i in (2,13,24):self.r.draw(self.s,g,g.t)
                self.assertIn(k,g.world["seen"])
                g.dmg_enemy(e,2,0)
                e.buried=False
                g.dmg_enemy(e,100000,0)
                self.assertTrue(e.dead)
                g.update(.03,[{},{}])
                self.r.draw(self.s,g,g.t)

    def test_scans(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(main,"SAVE",os.path.join(tmp,"guide.json")):
            store=main.Store()
            g=G.Game(1,seed=63,history=store.worlds,save_world=store.save)
            p=visit(g,"EDEN")
            g.enemies.clear()
            g.wild[0].x,g.wild[0].y=p.x,p.y
            bio.tick(g,.01)
            e=g.add_enemy("flower",p.x+65,p.y,None)
            e.elite=False
            g.upd_enemies(.01,g.build_grid())
            self.assertEqual(main.Store().worlds["EDEN"]["seen"]["flower"],1)
            e.elite=True
            g.upd_enemies(.01,g.build_grid())
            store=main.Store()
            self.assertEqual(store.worlds["EDEN"]["seen"]["flower"],2)
            self.assertIn("lights",store.worlds["EDEN"]["seen"])
            app=main.App.__new__(main.App)
            app.r,app.store,app.t=self.r,store,.5
            app.lesson=len(G.LESSONS)+2
            app.sfx=lambda *a:None
            app.mode="academy"
            app.training_i=0
            app.draw_academy(self.s)
            app.nav_academy("ok")
            self.assertEqual(app.mode,"xenobiology")
            for _ in bio.BOOK:
                bio_art.journal(app,self.s)
                app.nav_xenobiology("down")
            app.nav_xenobiology("back")
            self.assertEqual(app.mode,"academy")

    def test_wildlife(self):
        g=G.Game(1,seed=38)
        p=visit(g,"VERDANT")
        g.enemies.clear()
        g.rocks.clear()
        for a in g.wild:
            a.x,a.y=p.x+90,p.y
        p.firing=True
        prey=g.add_enemy("crawler",p.x+93,p.y,None)
        specimen=g.add_enemy("brute",p.x+91,p.y,None)
        specimen.specimen=True
        bio.tick(g,.05)
        self.assertLess(prey.hp,prey.mhp)
        self.assertEqual(specimen.hp,specimen.mhp)
        self.assertTrue(all(a.panic>0 for a in g.wild if a.kind!="predator"))
        self.assertTrue(set(bio.WILD)<=set(g.world["seen"]))

    def test_telegraph_and_counterplay(self):
        g=G.Game(1,seed=38)
        p=visit(g,"THE HOLLOW")
        p.inv=0
        g.enemies.clear()
        g.rocks.clear()
        e=g.add_enemy("worm",p.x+125,p.y,None)
        e.cooldown=0
        g.upd_enemies(.05,g.build_grid())
        self.assertTrue(e.buried)
        g.dmg_enemy(e,12,0)
        self.assertEqual(e.hp,e.mhp)
        p.x-=95
        for _ in range(22):g.upd_enemies(.05,g.build_grid())
        self.assertFalse(e.buried)
        self.assertEqual(p.hp,p.mhp)
        g.dmg_enemy(e,12,0)
        self.assertLess(e.hp,e.mhp)

    def test_bridge_and_belt(self):
        import frontier
        g=G.Game(1,seed=76)
        p=visit(g,"ZEPHYR")
        self.assertTrue(g.sky_gaps)
        u,v=g.sky_gaps[0]
        self.assertTrue(g.in_rock(u,v-90))
        self.assertFalse(g.in_rock(u,v))
        self.assertFalse(g.in_rock(u,v-90,ground=False))
        self.assertTrue(all(not frontier.void(g,it["x"],it["y"]) for it in g.pickups))
        g.drop(u,v-90)
        self.assertFalse(frontier.void(g,g.pickups[-1]["x"],g.pickups[-1]["y"]))
        visit(g,"FERRUM")
        g.rocks.clear()
        p.x,p.y=800,450
        g.upd_player(p,{},.05)
        self.assertGreater(p.x,800)

    def test_mix(self):
        g=G.Game(2,seed=88)
        for level in [1,12]:
            g.level=level
            bag=g.rand_types(10000)
            self.assertAlmostEqual(bag.count(g.native)/len(bag),.20 if level==1 else .30,delta=.02)
            self.assertTrue(set(bag)<=set(bio.COMMON)|{g.native})
