import unittest
from unittest.mock import Mock, patch

import pygame
import main
import game


class StickTests(unittest.TestCase):
    def setUp(self):
        with patch.object(pygame.joystick,"get_count",return_value=0):
            self.pad = main.Pad(Mock(settings={"pads":{}}))
        self.pad.block = False

    def test_two_pads_and_buttons(self):
        self.pad.controllers[0] = Mock()
        self.pad.controllers[0].get_axis.side_effect = {
            pygame.CONTROLLER_AXIS_RIGHTX: 16384,
            pygame.CONTROLLER_AXIS_RIGHTY: -8192}.__getitem__
        self.pad.raw_sticks[1] = (3,4)
        self.pad.joys = [None,Mock()]
        self.pad.joys[1].get_axis.side_effect = {3:.1,4:.12}.__getitem__
        a,b = self.pad.inputs(2)
        self.assertEqual((a["fx"],a["fy"],a["fp"]),(.5,-.25,[]))
        self.assertEqual((b["fx"],b["fy"]),(0,0))
        self.pad.held[0]["fd"] = self.pad.pressed[0]["fd"] = True
        self.pad.joys[1].get_axis.side_effect = {3:-.8,4:.3}.__getitem__
        a,b = self.pad.inputs(2)
        self.assertEqual((a["fx"],a["fy"],a["fp"]),(0,1,["d"]))
        self.assertEqual((b["fx"],b["fy"]),(-.8,.3))

    def test_sweeping_aim_fires(self):
        g = game.Game(1,seed=24)
        p = g.players[0]
        for i in range(15):
            g.upd_player(p,dict(fx=.65,fy=.02*i),1/60)
        self.assertTrue(g.bullets)
        self.assertAlmostEqual(p.face[1]/p.face[0],.28/.65)
        g.upd_player(p,{},1/60)
        self.assertFalse(p.firing)


class FacingFireTests(unittest.TestCase):
    def fire(self, **inp):
        p = Mock(i=0, face=(1.0, 0.0))
        g = Mock(players=[p])
        base = dict(mx=0.0, my=0.0, fx=0, fy=0, facing=True)
        return game.Game.facing_fire(g, [dict(base, **inp)])[0]

    def test_any_fire_button_shoots_the_way_you_face(self):
        for button in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            out = self.fire(fx=button[0], fy=button[1])
            self.assertEqual((out["fx"], out["fy"]), (1.0, 0.0))

    def test_the_stick_turns_you_first(self):
        out = self.fire(my=-1.0, fy=1)
        self.assertEqual((out["fx"], out["fy"]), (0.0, -1.0))

    def test_auto_aim_picks_the_closest_reachable_enemy(self):
        g = game.Game(1, seed=24)
        p = g.players[0]
        g.in_rock = lambda *a, **k: False
        g.enemies = [game.Enemy("drone" if "drone" in game.ENEMY else next(iter(game.ENEMY)), p.x + dx, p.y, 1, 1)
                     for dx in (-90, 200, 2000)]
        out = g.facing_fire([dict(mx=0.0, my=-1.0, fx=1, fy=0, auto=True)])[0]
        self.assertEqual((out["fx"], out["fy"]), (-1.0, 0.0))        # nearest, not the way they run
        g.enemies[0].dead = True
        out = g.facing_fire([dict(mx=0.0, my=-1.0, fx=1, fy=0, auto=True)])[0]
        self.assertEqual((out["fx"], out["fy"]), (1.0, 0.0))
        g.enemies = g.enemies[2:]                                    # only one far out of reach
        out = g.facing_fire([dict(mx=0.0, my=-1.0, fx=1, fy=0, auto=True)])[0]
        self.assertEqual((out["fx"], out["fy"]), (0.0, -1.0))
        out = g.facing_fire([dict(mx=0.0, my=-1.0, fx=0, fy=0, auto=True)])[0]
        self.assertEqual((out["fx"], out["fy"]), (0, 0))             # still needs the button

    def test_no_button_no_shot_and_normal_scheme_is_unchanged(self):
        self.assertEqual(self.fire(mx=1.0)["fx"], 0)
        out = self.fire(facing=False, fx=-1)
        self.assertEqual((out["fx"], out["fy"]), (-1, 0))
