import unittest

from rules import BAG, HOUSE_IN, House, Route
from traffic import Traffic

IDLE = [(0, 0), (0, 0)]


def quiet(players=1):
    route = Route(players, seed=1)
    route.houses, route.things = [], []
    return route


def run(route, seconds, steer=IDLE):
    for _ in range(int(seconds * 60)):
        route.step(1 / 60, steer[:len(route.riders)])


def place(route, subscriber, ahead, side=1):
    house = House(side, route.cam + route.riders[0].lead + ahead, subscriber, 0)
    route.houses = [house]
    return house


class Delivery(unittest.TestCase):
    def test_a_well_timed_throw_delivers(self):
        results = set()
        for side in (-1, 1):
            for ahead in range(10, 120, 6):
                route = quiet()
                house = place(route, True, ahead, side)
                route.throw(route.riders[0], side)
                run(route, 1.0)
                results.add(house.result)
        self.assertTrue(results & {"porch", "door"}, results)

    def test_a_mailbox_can_be_hit(self):
        hits = 0
        for u in range(0, 80, 4):
            for ahead in range(20, 90, 4):
                route = quiet()
                route.riders[0].u = u
                house = place(route, True, ahead)
                route.throw(route.riders[0], 1)
                run(route, 1.0)
                hits += house.result == "mailbox"
        self.assertGreater(hits, 10)

    def test_passing_a_subscriber_loses_them(self):
        route = quiet()
        house = place(route, True, 40)
        run(route, 5)
        self.assertEqual(house.result, "missed")

    def test_a_broken_window_cancels(self):
        outcomes = set()
        for u in range(0, 80, 3):
            for ahead in range(10, 100, 3):
                route = quiet()
                route.riders[0].u = u
                house = place(route, True, ahead)
                route.throw(route.riders[0], 1)
                run(route, 1.0)
                outcomes.add(house.result)
        self.assertIn("cancelled", outcomes)

    def test_bag_runs_out(self):
        route = quiet()
        for _ in range(30):
            route.throw(route.riders[0], 1)
            run(route, 0.25)
        self.assertEqual(route.riders[0].papers, 0)
        self.assertEqual(len([e for e in route.events if e[0] == "throw"]), 10)

    def test_partner_can_catch(self):
        route = quiet(2)
        a, b = route.riders
        a.u, b.u, b.lead = -30, 20, a.lead + 20
        before = b.papers
        route.throw(a, 1)
        run(route, 0.6)
        self.assertEqual(b.papers, min(BAG, before + 1))


class Trouble(unittest.TestCase):
    def test_crashes_use_up_bikes_and_end_the_route(self):
        route = quiet()
        r = route.riders[0]
        for _ in range(4):
            r.safe = r.down = 0
            route.crash(r)
        self.assertEqual(route.over, "wrecked")

    def test_a_whole_route_finishes(self):
        for players in (1, 2):
            route = Route(players, seed=3)
            route.things = []
            run(route, 70, [(0, 0), (0, 0)])
            self.assertEqual(route.over, "finished")


class Highway(unittest.TestCase):
    def test_an_empty_road_gets_you_to_town(self):
        for players in (1, 2):
            road = Traffic(players, seed=2)
            road.things = []
            road._spawn = lambda: None
            run(road, 45)
            self.assertEqual(road.over, "finished")
            self.assertEqual(road.bonus, 1000)

    def test_score_and_bikes_carry_over(self):
        town = quiet()
        town.riders[0].score, town.bonus, town.spares = 500, 2000, 1
        road = Traffic(1, seed=2)
        road.carry_on(town)
        self.assertEqual((road.score, road.spares), (2500, 1))


if __name__ == "__main__":
    unittest.main()
