import unittest
from pathlib import Path
from unittest.mock import patch

import pygame
import game
import render


class CameraTests(unittest.TestCase):
    def test_landing(self):
        pygame.font.init()
        renderer = render.Renderer(str(Path(__file__).parent / "assets" / "font.ttf"))
        canvas = pygame.Surface((render.CW, render.CH))
        for count, cpu in [(1, False), (2, True), (2, False)]:
            g = game.Game(count, cpu=cpu, seed=78)
            positions = [(p.x, p.y) for p in g.players]
            sounds = []
            g.snd_cb = lambda name, volume: sounds.append(name)
            for frame in range(64):
                self.assertEqual(g.phase, "intro")
                renderer.draw(canvas, g, frame/20)
                g.update(.05, [])
            self.assertEqual(g.phase, "play")
            self.assertEqual(sounds, ["descent"] + ["boom"]*count + ["hatch"]*count)
            self.assertEqual(positions, [(p.x, p.y) for p in g.players])
            self.assertTrue(all(p.pod == 0 for p in g.players))
            renderer.draw(canvas, g, 3.2)

    def test_departure(self):
        pygame.font.init()
        renderer = render.Renderer(str(Path(__file__).parent / "assets" / "font.ttf"))
        canvas = pygame.Surface((render.CW, render.CH))
        for count, cpu in [(1, False), (2, True), (2, False)]:
            g = game.Game(count, cpu=cpu, seed=78)
            g.phase = "play"
            g.ex_state = "open"
            g.ex_wave = 10
            for i, p in enumerate(g.players):
                p.x, p.y = g.ex[0]+(70 if i else -70), g.ex[1]-45
            g.upd_extraction(.91)
            self.assertEqual(g.phase, "complete")
            sounds = []
            g.snd_cb = lambda name, volume: sounds.append(name)
            for frame in range(92):
                renderer.draw(canvas, g, frame/20)
                g.update(.05, [])
            self.assertEqual(sounds, ["hatch", "launch", "win"])
            self.assertEqual(g.planets, 1)

    def test_view_sizes_and_edges(self):
        pygame.font.init()
        renderer = render.Renderer(str(Path(__file__).parent / "assets" / "font.ttf"))
        canvas = pygame.Surface((render.CW, render.CH))
        w, h = render.SINGLE_SIZE
        self.assertEqual((w, h), (640, 360))
        self.assertGreater(w, render.VW)
        for count, cpu in [(1, False), (2, True), (2, False)]:
            g = game.Game(count, cpu=cpu, seed=78)
            g.phase = "play"
            p = g.players[0]
            solo = count == 1 or cpu
            size = render.SINGLE_SIZE if solo else (render.VW, render.CH)
            for p.x in (15, g.W // 2, g.W - 15):
                for p.y in (15, g.H // 2, g.H - 15):
                    with patch.object(renderer, "draw_world", wraps=renderer.draw_world) as world, \
                         patch.object(renderer, "hud_card", wraps=renderer.hud_card) as cards:
                        renderer.draw(canvas, g, 2)
                        self.assertEqual([call.args[0].get_size() for call in world.call_args_list],
                                         [size] * (1 if solo else 2))
                        if solo:
                            x, y = renderer.camera(g, p)
                            player = ((p.x-x)*render.CW/w, (p.y-y)*render.CH/h)
                            for call in cards.call_args_list:
                                self.assertFalse(pygame.Rect(call.args[1:5]).collidepoint(player))
