"""Regression coverage for tall structures and both sides of their baseline."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame as pg
import game
import render


class WorldDepthTests(unittest.TestCase):
    def setUp(self):
        pg.font.init()
        self.r = render.Renderer(str(Path(__file__).parent / "assets" / "font.ttf"))
        self.g = game.Game(2, seed=39)
        self.g.phase = "play"
        self.r.theme(self.g.theme)
        self.g.enemies.clear()
        self.g.secrets.waiting = False
        self.r.camera = lambda *args: (900, 1190)

    def check_order(self, kind, callback, completed):
        g, r = self.g, self.r
        job = game.OBJ_CLASS[kind](g, 1100, 1400)
        g.objs = [job]
        job.done = completed
        g.changes = [(kind, 1100, 1400, g.t)] if completed else []
        for i, p in enumerate(g.players):
            p.x, p.y = 1100, 1390 + 20*i
            p.pod = 0
        calls = []
        with patch(callback, side_effect=lambda *args: calls.append(kind)), \
             patch.object(r, "draw_player", side_effect=lambda s, p, *args: calls.append(p.i)):
            for viewer in g.players:
                calls.clear()
                r.draw_world(pg.Surface((400, 360)), g, viewer, 1.0)
                self.assertEqual(calls, [0, kind, 1])

    def test_gate(self):
        for completed in (False, True):
            self.check_order("portal", "nightgate_art.arch", completed)

    def test_titan(self):
        self.check_order("titan", "titan_art._titan", False)
        self.check_order("titan", "titan_art.walker", True)
