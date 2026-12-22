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
