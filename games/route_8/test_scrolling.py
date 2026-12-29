"""Rendering regressions for the diagonal camera."""
import unittest
import pygame
import art
import towns
import traffic_art
from rules import Route
from traffic import Traffic


class ScrollingTests(unittest.TestCase):
    def test_fixed_scenery_moves_as_one_layer(self):
        for zone in range(len(towns.NAMES)+1):
            highway = zone == len(towns.NAMES)
            route = (Traffic if highway else Route)(1, seed=22, town=zone+1)
            draw = traffic_art.road if highway else art.street
            route.things.clear()
            route.riders.clear()
            for h in route.houses:
                h.subscriber = False
            prev = None
            for frame in (0, 1, 2, 3, 43, 44, 45):
                image = pygame.Surface((art.W, art.H))
                view = draw(image, route, 313+frame*.87, 0)
                if prev is not None:
                    dx = last[0]-view.scroll[0]
                    dy = view.scroll[1]-last[1]
                    area = pygame.Rect(3,3,art.W-6,art.H-6)
                    area = area.clip(area.move(dx,dy))
                    before = prev.subsurface(area.move(-dx,-dy))
                    self.assertTrue(pygame.image.tostring(before,"RGB") ==
                                    pygame.image.tostring(image.subsurface(area),"RGB"),
                                    (zone,frame))
                prev,last = image,view.scroll

    def test_stationary_rider_does_not_bob_with_camera(self):
        rider = Route(1,seed=22).riders[0]
        points = {art.View(None,frame*.63).rider_pos(rider) for frame in range(100)}
        self.assertEqual(len(points),1)
