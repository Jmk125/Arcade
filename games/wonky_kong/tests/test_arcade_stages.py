"""Navigation and stage-specific interactions for the five original-size additions."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import wonky_kong as wk


ROUTES = {
    "CLOCKWORK": [156,196,174,202,150,84],
    "BIG TOP": [184,142,112,148,162,132],
    "MIRROR LAB": [44,24,62,25,74,112],
    "HONEYCOMB": [176,162,112,124,152,128],
    "RADIO TOWER": [154,122,90,106,144,96],
}


class ArcadeStages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, APPDATA=folder):
            cls.game = wk.Game(headless=True)
        cls.game.log_runs = False

    def load(self, name):
        g = self.game
        g.run = wk.Run()
        g.run.level = next(i for i,d in enumerate(wk.LEVELS) if d["name"]==name)
        g.load_stage()
        self.assertIsNone(g.level_key)
        self.assertEqual(g.stage.bg.get_size(), (224,256))
        g.pstate = "run"
        g.sparks.clear()
        g.hammers.clear()
        g.boss.next = 999
        self.held, self.pressed = set(), set()
        g.player_input = lambda idx: (self.held,self.pressed)
        return g.player

    def place(self, row, x):
        p = self.game.player
        p.x = x
        s = self.game.stage.seg_at(row,x)
        p._leave(s,s.y_at(x))

    def test_normal_climbs(self):
        for name,path in ROUTES.items():
            with self.subTest(stage=name):
                p = self.load(name)
                for _ in range(60*35):
                    if self.game.pstate!="run":
                        break
                    dx = path[p.seg.row]-p.x
                    self.held = {"up"} if p.state=="climb" or abs(dx)<3.9 else {"right" if dx>0 else "left"}
                    self.game.update_play(1/60)
                self.assertEqual(self.game.pstate,"clear")

    def test_belts_reverse_and_reset(self):
        self.load("CLOCKWORK")
        stage = self.game.stage
        belt = stage.rows[2][0]
        speed = belt.conv
        self.assertGreater(speed,0)
        stage.update(4.01,set())
        self.assertEqual(belt.conv,-speed)
        stage.reset()
        self.assertEqual(belt.conv,speed)

    def test_springs(self):
        p = self.load("BIG TOP")
        for r,x in self.game.stage.d["springs"]:
            self.place(r,x)
            self.pressed = {"jump"}
            self.game.update_play(1/60)
            self.pressed.clear()
            for _ in range(60):
                self.game.update_play(1/60)
            self.assertEqual((p.state,p.seg.row),("ground",r+1))

    def test_portal_requires_release(self):
        p = self.load("MIRROR LAB")
        for start,finish in self.game.stage.portals.items():
            self.place(*start)
            self.held = {"up"}
            for _ in range(6):
                self.game.update_play(1/60)
            self.assertEqual((p.seg.row,p.x),finish)
            self.held.clear()
            self.game.update_play(1/60)
            self.held.add("up")
            self.game.update_play(1/60)
            self.assertEqual((p.seg.row,p.x),start)

    def test_honey(self):
        p = self.load("HONEYCOMB")
        self.held = {"right"}
        self.place(1,110)
        gear = wk.Gear(124,200,"roll",60)
        gear.seg = p.seg
        gear.update(self.game,1/60)
        self.assertLess(gear.x-124,.5)
        self.game.update_play(1/60)
        self.assertLess(p.vx,p.run.speed)
        self.place(1,88)
        self.game.update_play(1/60)
        self.assertEqual(p.vx,p.run.speed)

    def test_beacon(self):
        self.load("RADIO TOWER")
        self.place(1,26)
        g = self.game
        g.update_play(1/60)
        self.assertIn((1,26),g.stage.beacons)
        g.gears.append(wk.Gear(140,100,"bounce",60))
        g.spawn_bomb()
        g.update_play(1/60)
        self.assertEqual([gear.kind for gear in g.gears],["bomb"])
        self.assertNotIn((1,26),g.stage.beacons)
        g.stage.reset()
        self.assertIn((1,26),g.stage.beacons)
