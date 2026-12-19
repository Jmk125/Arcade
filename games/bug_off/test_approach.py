from pathlib import Path
import unittest
import pygame
import approach
import game as G
import render


class UpgradeTests(unittest.TestCase):
    def test_art_and_labels(self):
        self.assertEqual(set(G.UPGRADES),set(approach.ACCENT))
        icons = set()
        for key,(name,desc,_) in G.UPGRADES.items():
            img = approach.badge(key)
            self.assertTrue(img.get_bounding_rect().width)
            icons.add(pygame.image.tostring(img,"RGBA"))
            self.assertLessEqual(len(render.Renderer.wrap(None,desc,14)),4)
        self.assertEqual(len(icons),len(G.UPGRADES))

    def test_destination_and_ready_state(self):
        pygame.font.init()
        r = render.Renderer(str(Path(__file__).parent/"assets"/"font.ttf"))
        canvas = pygame.Surface((render.CW,render.CH))
        for n,cpu in [(1,False),(2,False),(2,True)]:
            g = G.Game(n,cpu=cpu,seed=26)
            for _ in G.THEMES:
                g.begin_upgrades()
                destination = g.forecast,g.next_seed
                if cpu:
                    self.assertTrue(g.up_done[1])
                    self.assertIn(g.up_selected[1],range(3))
                elif n==2:
                    g.choose(1,2)
                    self.assertEqual(g.up_selected[1],2)
                r.draw_upgrade(canvas,g,[1,1],0)
                self.assertEqual(r.approach.key,(g.forecast["name"],g.next_seed))
                first = pygame.image.tostring(canvas,"RGB")
                clock = g.run_time
                for _ in range(20):
                    g.update(.05,[])
                r.draw_upgrade(canvas,g,[1,1],1)
                self.assertNotEqual(first,pygame.image.tostring(canvas,"RGB"))
                self.assertEqual(clock,g.run_time)
                g.choose(0,1)
                self.assertEqual(g.phase,"intro")
                self.assertEqual((g.theme,g.seed),destination)
