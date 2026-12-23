import unittest
from types import SimpleNamespace
import pygame as pg
import game as G
import anomalies
import biosphere
import main
import render
import bio_art


class SecretTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.font.init()
        cls.r=render.Renderer("assets/font.ttf")
        cls.screen=pg.Surface((960,540))

    def game(self,key):
        g=G.Game(2,seed=35,cpu=True)
        g.phase="play"
        g.secrets.key=key
        g.secrets.target=None
        g.enemies.clear()
        g.hive=None
        g.weather.phase="calm"
        for p in g.players:
            p.inv=60
            p.pod=0
        return g

    def clear(self,g):
        b=g.dive
        p=g.players[0]
        self.assertEqual(b.stage,"secret")
        self.assertTrue(g.discoveries["seen."+b.key])
        self.r.draw(self.screen,g,0)
        for _ in range(51):g.update(.05,[{}])
        self.r.draw(self.screen,g,2.5)
        for pt in b.locks:
            b.pos[0]=pt
            g.update(.05,[dict(actp=True)])
        if b.key=="rover":
            b.pos[0]=(480,330)
            g.update(.05,[dict(actp=True)])
            self.assertIn(0,b.boarded)
        for _ in range(160):
            if not g.dive:break
            for m in b.mobs:
                if b.key=="blackout":m.x,m.y=(222,230)
                b.shots.append(G.Bullet(m.x,m.y,0,0,5000,.5,pi=0))
            g.update(.05,[{}])
            if b.end:self.r.draw(self.screen,g,b.t)
        self.assertIsNone(g.dive)
        self.assertEqual(g.discoveries["wins."+b.key],1)
        self.assertEqual(g.bullets,[])

    def test_jobs(self):
        for key in anomalies.MISSIONS:
            with self.subTest(key=key):
                g=self.game(key)
                o=G.OBJ_CLASS[key](g,*g.start)
                g.objs=[o]
                d=g.secrets
                d.target=o
                d.roll=.5
                o.finish()
                if o.phase=="finale":o.finish()
                self.assertTrue(d.waiting)
                self.assertNotIn("seen."+key,g.discoveries)
                self.r.draw(self.screen,g,0)
                g.players[0].x,g.players[0].y=d.site
                d.field(.05)
                self.clear(g)
                self.assertTrue(o.done)
                self.assertEqual(g.ex_state,"ready")

    def test_planet_events(self):
        for key in anomalies.RARE:
            with self.subTest(key=key):
                g=self.game(key)
                d=g.secrets
                p=g.players[0]
                if key=="silent":
                    enemy=g.add_enemy("crawler",p.x,p.y,None)
                    d.field(.05)
                    self.assertNotIn(enemy,g.enemies)
                if key=="doubles":g.ex_state="ready"
                if key in ("derelict","visitor"):
                    d.age=10
                    d.field(.05)
                    self.r.draw(self.screen,g,10)
                    p.x,p.y=d.site
                d.age=46
                d.field(.05)
                if key=="visitor":
                    self.assertEqual(g.discoveries["runs.visitor"],1)
                    self.assertTrue(g.discoveries["seen.visitor"])
                else:
                    if key=="silent":self.assertIn(enemy,g.enemies)
                    self.clear(g)

    def test_guide(self):
        app=main.App.__new__(main.App)
        app.r,app.t=self.r,1.
        store=app.store=SimpleNamespace(worlds={},core_progress=dict(wins=0),discoveries={})
        for key in anomalies.DATA:
            self.assertNotIn(key,biosphere.guide(store)[0])
            store.discoveries["seen."+key]=1
            app.bio_index=len(biosphere.guide(store)[0])-1
            bio_art.journal(app,self.screen)
        self.assertEqual(len(biosphere.guide(store)[0]),len(biosphere.BOOK)+17)

    def test_frequency(self):
        from collections import Counter
        g=SimpleNamespace(hive=None,discoveries={},objs=[])
        counts=Counter()
        for seed in range(12000):
            g.seed=seed
            counts[anomalies.Director(g).key]+=1
        for k in anomalies.RARE:
            self.assertTrue(78<counts[k]<172,(k,counts[k]))

    def test_persistent_visitor(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp,patch.object(main,"SAVE",tmp+"/save.json"):
            for n in range(1,4):
                store=main.Store()
                g=self.game("visitor")
                g.discoveries=store.discoveries
                g.save_world=store.save
                d=g.secrets
                d.age=7
                d.field(.05)
                self.assertIn("visitor",biosphere.guide(main.Store())[0])
                g.players[0].x,g.players[0].y=d.site
                d.field(.05)
                self.assertEqual(main.Store().discoveries["runs.visitor"],n)
                self.assertIsNone(d.key)
            self.assertEqual(g.salvage.pods[-1][2],"warp")
            self.assertNotIn("silent",biosphere.guide(main.Store())[0])

    def test_save_kills_and_retry(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp,patch.object(main,"SAVE",tmp+"/save.json"):
            store=main.Store()
            g=self.game("drill")
            g.discoveries=store.discoveries
            g.save_world=store.save
            o=G.OBJ_CLASS["drill"](g,*g.start)
            g.objs=[o]
            d=g.secrets
            d.target=o
            d.roll=.51
            o.finish()
            d.field(.05)
            g.dive.integrity=0
            g.dive.t=3
            g.update(.05,[{}])
            self.assertFalse(o.done)
            self.assertTrue(d.waiting)
            self.assertIsNone(g.dive)
            self.assertEqual(g.ex_state,"locked")
            d.retry=0
            d.field(.05)
            self.clear(g)
            found,kills=biosphere.guide(main.Store())
            self.assertEqual((found["drill"],kills["drill"]),(1,12))

    def test_real_inputs(self):
        g=G.Game(1,seed=31)
        g.phase="play"
        p=g.players[0]
        p.inv=p.pod=0
        d=g.secrets
        d.target=None
        d.key="blackout"
        d.start()
        b=g.dive
        for _ in range(400):
            if not g.dive:break
            inp={}
            if b.mobs:
                m=b.mobs[0]
                x,y=b.pos[0]
                inp=dict(fx=m.x-x,fy=m.y-y,my=max(-1,min(1,(365-y)/35)))
            g.update(.05,[inp])
        self.assertTrue(b.won)
        self.assertIsNone(g.dive)
        self.assertTrue(p.alive)
