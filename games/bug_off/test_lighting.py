import unittest
import pygame as pg
import frontier
import game
import render


class LightingTests(unittest.TestCase):
    def test_blackout_corners(self):
        pg.font.init()
        r = render.Renderer("assets/font.ttf")
        for count,size in ((1,render.SINGLE_SIZE),(2,(render.VW,render.CH))):
            g = game.Game(count, seed=42)
            g.plan = dict(planet="VERDANT", missions=["blackout"], secret=False, god=False)
            g.next_planet()
            g.phase = "play"
            r.theme(g.theme)
            s = pg.Surface(size)
            for p in g.players:
                p.pod = p.inv = 0
                for x in (14,g.W-14):
                    for y in (14,g.H-14):
                        p.x,p.y = x,y
                        cx,cy = r.camera(g,p,size)
                        px,py = int(x-cx),int(y-cy)
                        s.fill("white")
                        r.draw_extras(s,g,p,cx,cy,1)
                        self.assertGreater(s.get_at((px,py)).r,240)
                        self.assertLess(s.get_at((size[0]-1-px,size[1]-1-py)).r,130)

    def test_shafts_are_continuous(self):
        for height in (render.SINGLE_SIZE[1],render.CH):
            s = frontier.sunlight(height)
            for y in range(height):
                row = [s.get_at((x,y)).a for x in range(s.get_width())]
                lit = [i for i,a in enumerate(row) if a]
                self.assertGreater(max(row),40)
                self.assertEqual(len(lit),lit[-1]-lit[0]+1)
