import unittest
from pathlib import Path
import pygame as pg
import game as G
import core_survey as cs
import render


class CoreTests(unittest.TestCase):
    def test_available_on_every_theme(self):
        g = G.Game(1,seed=53)
        for theme in G.THEMES:
            g.theme = theme
            g.field_bag = ["core"]
            self.assertIn("core",g.pick_kinds(4))

    def test_connected_maps(self):
        maps = set()
        for seed in range(500):
            floor,sample = cs.carve(seed)
            depth = cs.distances(floor,cs.START)
            self.assertEqual(set(depth),floor)
            self.assertEqual(depth[sample],max(depth.values()))
            self.assertEqual((floor,sample),cs.carve(seed))
            maps.add(frozenset(floor))
        self.assertEqual(len(maps),500)

    def setup_lift(self,n,cpu=False,seed=26):
        g = self.g = G.Game(n,cpu=cpu,seed=seed)
        g.phase = "play"
        g.enemies.clear()
        for p in g.players:
            p.pod = 0
            p.x,p.y = g.start
        self.o = G.OBJ_CLASS["core"](g,*g.start)
        g.objs = [self.o]

    def wait_for(self,stage):
        for _ in range(90):
            if self.o.stage==stage:
                return
            self.g.update(.05,[{},{}])
        self.fail((stage,self.o.stage))

    def action(self):
        self.g.update(.05,[dict(actp=True,act=True),{}])

    def walk(self,target):
        depth = cs.distances(self.o.floor,target)
        for _ in range(600):
            inputs = []
            for p in self.o.crew:
                if p.cpu:continue
                w = self.o.walkers[p.i]
                if w.cell==target:
                    return
                x,y = w.cell
                dx,dy = next((a,b) for a,b in cs.DIRS if depth.get((x+a,y+b),999)<depth[w.cell])
                inputs.append(dict(mx=dx,my=dy))
            self.g.update(.05,inputs)
        self.fail("Could not reach destination")

    def test_return_and_resume(self):
        for n,cpu in [(1,False),(2,False),(2,True)]:
            self.setup_lift(n,cpu)
            self.action()
            self.wait_for("cave")
            o = self.o
            near = next(pt for pt in o.floor if sum(pt)==3)
            layout = o.floor.copy()
            self.walk(near)
            self.walk(cs.START)
            self.action()
            self.wait_for("sealed")
            self.assertFalse(o.done)
            self.assertIsNone(self.g.dive)
            self.g.update(.05,[{},{}])
            self.action()
            self.wait_for("cave")
            self.assertEqual(layout,o.floor)
            self.assertEqual(self.g.core_progress["visits"],1)
            self.walk(o.sample)
            self.assertTrue(o.loaded)
            self.assertFalse(o.done)
            self.walk(cs.START)
            self.action()
            self.wait_for("done")
            self.assertTrue(o.done)
            self.assertIsNone(self.g.dive)
            self.assertEqual(self.g.ex_state,"ready")

    def test_rendezvous_and_render(self):
        pg.font.init()
        r = render.Renderer(str(Path(__file__).parent/"assets"/"font.ttf"))
        s = pg.Surface((960,540))
        self.setup_lift(2)
        p = self.g.players[1]
        p.x += 150
        self.action()
        self.wait_for("ready")
        self.assertIsNone(self.g.dive)
        r.draw(s,self.g,0)
        p.x -= 150
        self.wait_for("down")
        r.draw(s,self.g,1)
        self.wait_for("cave")
        r.draw(s,self.g,2)
        self.assertEqual(s.get_at((800,300))[:3],(0,0,0))
        for _ in range(4):
            self.g.update(.05,[{},dict(mx=1,my=1)])
        self.action()
        self.assertEqual(self.o.stage,"cave")

    def test_hidden_cycle_and_save(self):
        import main
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as tmp, patch.object(main,"SAVE",str(Path(tmp)/"profile.json")):
            for i in range(4):
                profile = main.Store()
                self.assertEqual(profile.core_progress["visits"],i)
                self.setup_lift(1)
                self.g.core_progress = profile.core_progress
                self.g.save_world = profile.save
                self.action()
                self.wait_for("cave")
                self.assertEqual(self.o.guardian is not None,i==3)
                self.assertEqual(self.o.kind,"core")
                self.assertNotIn("warden",main.biosphere.guide(main.Store())[0])
            self.walk(self.o.sample)
            self.assertFalse(self.o.loaded)
            self.assertEqual(self.o.stage,"arena")
            found,kills = main.biosphere.guide(main.Store())
            self.assertEqual((found["warden"],kills["warden"]),(1,0))
            b = self.o.guardian
            self.wait_until_active()
            b.pos[0] = 480,470
            self.action()
            self.assertEqual(self.o.stage,"cave")
            self.walk(self.o.sample)
            self.wait_until_active()
            for _ in range(900):
                if self.o.stage!="arena":break
                x,y = b.pos[0]
                dx = b.x-x
                self.g.update(.05,[dict(mx=max(-1,min(1,dx/30)),fy=-1)])
            self.assertTrue(self.o.loaded)
            self.assertEqual(main.Store().core_progress,dict(visits=0,wins=1,encountered=True))
            self.assertEqual(self.g.mission_stats[0]["kills"],1)
            self.walk(cs.START)
            self.action()
            self.wait_for("done")

    def wait_until_active(self):
        for _ in range(32):self.g.update(.05,[{}])

    def test_guardian_defeat_and_retry(self):
        self.setup_lift(1)
        self.g.core_progress["visits"] = 3
        self.action()
        self.wait_for("cave")
        self.walk(self.o.sample)
        self.wait_until_active()
        p = self.g.players[0]
        p.hp,p.inv = 1,0
        b = self.o.guardian
        b.orbs.append((*b.pos[0],0,0))
        self.g.update(.05,[{}])
        self.assertIsNone(self.g.dive)
        self.assertFalse(self.o.done)
        self.assertGreater(p.respawn,0)
        self.assertEqual(self.g.core_progress["visits"],4)

    def test_hidden_navigation_and_previous_wins(self):
        import main
        from types import SimpleNamespace
        app = main.App.__new__(main.App)
        app.sfx = lambda *args: None
        app.store = SimpleNamespace(worlds={},core_progress=dict(visits=4,wins=0))
        app.bio_index = 48
        app.nav_xenobiology("down")
        self.assertEqual(app.bio_index,0)
        app.store.core_progress["wins"] = 2
        app.nav_xenobiology("left")
        self.assertEqual(app.bio_index,49)
        self.assertEqual(main.biosphere.guide(app.store)[1]["warden"],2)
        app.nav_xenobiology("right")
        self.assertEqual(app.bio_index,0)
