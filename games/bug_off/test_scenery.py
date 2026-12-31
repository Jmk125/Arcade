import unittest

import ecology
import game


class RainmireTests(unittest.TestCase):
    def test_ponds_and_cover(self):
        g = game.Game(2, seed=42)
        g.theme_bag.append(next(t for t in game.THEMES if t["name"]=="RAINMIRE"))
        g.next_planet()
        self.assertTrue(g.ponds)
        for p in g.players:
            self.assertFalse(ecology.wading(g,p))
            p.x,p.y = g.ponds[0][:2]
            self.assertTrue(ecology.wading(g,p))
        for x,y,r,_ in g.rock_list:
            self.assertFalse(ecology.in_pond(g,x,y,r))
        g.forecast = g.theme
        g.begin_upgrades()
        for choices in g.up_choices:
            self.assertIn("fins",choices)


class ScenerySpacingTests(unittest.TestCase):
    def test_prop_bounds_on_every_planet(self):
        for theme in game.THEMES:
            with self.subTest(planet=theme["name"]):
                g = game.Game(1, seed=42)
                g.plan = dict(planet=theme["name"], missions=["hunt"], god=False, secret=False)
                g.next_planet()
                self.assertEqual(g.theme["name"], theme["name"])
                props = [(x,y,r+6) for x,y,r,_ in g.rock_list]
                props.extend((x,y,29) for x,y,_,_ in g.plants)
                for i,(x,y,r) in enumerate(props):
                    for u,v,size in props[:i]:
                        self.assertGreaterEqual(max(abs(x-u),abs(y-v)), r+size+4)
