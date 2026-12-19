import json
import os
import tempfile
import unittest
from unittest.mock import patch
import ecology
import drills
import game as G
import main
import landscapes


class NewWorldTests(unittest.TestCase):
    def mission(self,name):
        g = G.Game(1,seed=35)
        g.theme_bag[-1] = next(t for t in G.THEMES if t["name"]==name)
        g.advance()
        g.phase = "play"
        p = g.players[0]
        p.inv = p.pod = 0
        return g,p

    def test_trap_warning_and_escape(self):
        g,p = self.mission("OVERGROWTH")
        plant = g.plants[0]
        p.x,p.y = plant[:2]
        ecology.update_plants(g,.05)
        self.assertEqual(plant[2],"warning")
        self.assertEqual(p.hp,100)
        p.x += 80
        ecology.update_plants(g,1)
        self.assertEqual(p.hp,100)
        p.x -= 80
        ecology.update_plants(g,4)
        ecology.update_plants(g,.05)
        ecology.update_plants(g,1)
        self.assertLess(p.hp,100)

    def test_shock_lane(self):
        g,p = self.mission("NEON CITY")
        w = g.weather
        w.phase,w.left = "active",9
        w.update(g,.05)
        self.assertEqual(p.hp,100)
        w.update(g,1.25)
        self.assertEqual(p.hp,80)
        p.inv = 0
        w.next_arc = 0
        w.update(g,.05)
        p.x += 100
        p.y += 100
        w.update(g,1.25)
        self.assertEqual(p.hp,80)

    def test_bridge_and_tide(self):
        g,p = self.mission("OCEANIC")
        g.rocks = {}
        def speed(x,y,high):
            p.x,p.y,p.vx = 64*x+32,64*y+32,0
            g.weather.phase = "active" if high else "clear"
            g.upd_player(p,dict(mx=1),.05)
            return p.vx
        normal = speed(3,4,False)
        self.assertEqual(speed(5,1,True),normal)
        self.assertLess(speed(2,4,True),speed(2,4,False))
        self.assertLess(speed(1,4,False),normal)

    def test_pulse(self):
        self.assertGreater(landscapes.hive_frame(.21),landscapes.hive_frame(.37))
        self.assertGreater(landscapes.hive_frame(.49),landscapes.hive_frame(.37))

    def test_shape_tolerance_and_wrap(self):
        for level in (1,3,6):
            b = drills.Drill("shape",level)
            b.input(dict(fp=["l"]),.05)
            self.assertEqual(b.cursor,len(b.choices)-1)
            b.input(dict(fp=["r"]),.05)
            self.assertEqual(b.cursor,0)
            b.x,b.y = b.goal
            correct = b.choices.index(b.target)
            b.cursor = (correct+1)%len(b.choices)
            b.input({},.05)
            self.assertFalse(b.preview)
            b.cursor = correct
            b.x += b.tolerance+1
            b.input({},.05)
            self.assertFalse(b.preview)
            b.x -= 2
            b.input({},.05)
            self.assertTrue(b.preview)
            self.assertEqual((b.x,b.y),b.goal)

    def test_upgrade_existing_bag(self):
        with tempfile.TemporaryDirectory(dir=".") as folder:
            with patch.object(main,"SAVE",os.path.join(folder,"save.json")):
                with open(main.SAVE,"w") as f:
                    json.dump({"puzzle_bag":["maze","grid"]},f)
                store = main.Store()
                self.assertCountEqual(store.puzzle_bag,["maze","grid","shape","flip","sequence"])
                store.save()
                self.assertEqual(store.puzzle_bag,main.Store().puzzle_bag)
