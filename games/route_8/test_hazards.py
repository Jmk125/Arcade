import unittest

import hazards
from rules import Route, Thing
from traffic import Traffic


class DistrictTests(unittest.TestCase):
    def test_rotation_and_mix(self):
        for town in range(1,11):
            for players in (1,2):
                for seed in range(10):
                    route = Route(players, seed, town)
                    kinds = [th.kind for th in route.things if th.kind != "bundle"]
                    local = [k for k in kinds if k in hazards.SIZE]
                    expected = set(hazards.SETS[(town-1)%5])
                    self.assertEqual(set(local), expected)
                    self.assertLess(len(local),len(kinds))
                    self.assertTrue(all(a!=b for a,b in zip(local,local[1:])))
                    for i in range(0,len(local)-2,3):
                        self.assertEqual(set(local[i:i+3]),expected)
            self.assertFalse(any(t.kind in hazards.SIZE for t in Traffic(1,1,town).things))

    def setUp(self):
        self.g = Route(2,1)
        self.r,self.other = self.g.riders
        self.r.safe = self.other.safe = 0

    def place(self,kind):
        th = Thing(kind,self.r.u,self.r.lead)
        self.g.things = [th]
        return th

    def test_surfaces(self):
        for kind in hazards.SURFACE:
            self.place(kind)
            self.r.z = 14
            self.g._move_things(.01)
            self.assertEqual(self.r.effect_time,0)
            self.r.z = 0
            self.g._move_things(.01)
            self.assertEqual(self.r.effect,kind)
            self.assertNotEqual(hazards.steer(self.r,1,.01),1)
            self.assertEqual(self.other.effect_time,0)
            self.g.things.clear()
            for _ in range(60):self.g._ride(self.r,.01,0,0)
            self.assertEqual(self.r.effect_time,0)
            self.assertEqual(self.g.spares,5)

    def test_van_unloads_once_after_warning(self):
        van = Thing("van",54,180)
        self.g.things = [van]
        for _ in range(5):self.g._move_things(.1)
        self.assertIsNotNone(van.trigger)
        self.assertEqual(len(self.g.things),1)
        for _ in range(20):self.g._move_things(.1)
        self.assertEqual(len(self.g.things),2)
        parcel = self.g.things[1]
        self.assertEqual(parcel.kind,"parcel")
        self.assertLess(abs(parcel.u),25)

    def test_crab_flees_bell(self):
        crab = self.place("crab")
        self.g.ring(self.r)
        self.g._move_things(.01)
        self.assertTrue(crab.scared)
        self.assertLess(crab.u,self.r.u)
        self.assertEqual(self.g.spares,5)

    def test_snowman_breaks_on_paper(self):
        th = self.place("snowman")
        self.g.throw(self.r,1)
        self.g.papers[0].z = 12
        self.g._move_papers(.001)
        self.assertTrue(th.gone)
        self.assertEqual(self.r.score,20)
