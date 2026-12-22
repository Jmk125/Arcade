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
