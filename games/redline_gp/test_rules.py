"""Run with: python test_rules.py"""
import unittest

from rules import HALF, LAPS, SEG, Race, Track, clock

DT = 1 / 60


def run(race, seconds, **held):
    for _ in range(int(seconds / DT)):
        race.step(DT, **held)


def drive(race, careful=True):
    """A simple driver: hold the middle, brake for tight bends."""
    me = race.player
    bend = max(abs(race.track.bend(me.dist + k * SEG)) for k in range(0, 24, 3))
    steer = max(-1.0, min(1.0, -me.x / 2.0 + race.track.bend(me.dist) * 12))
    brake = careful and bend > 0.06 and me.v > 66
    race.step(DT, steer, not brake, brake)


class Rules(unittest.TestCase):
    def test_nothing_moves_until_the_lights_go_out(self):
        race = Race(seed=1)
        run(race, 3, gas=True)
        self.assertEqual(race.player.v, 0)
        run(race, 3, gas=True)
        self.assertGreater(race.player.v, 10)

    def test_lap_joins_up(self):
        track = Track()
        self.assertAlmostEqual(track.height(track.length - 0.01), track.height(track.length + 0.01), delta=0.3)
        self.assertTrue(2000 < track.length < 5000)

    def test_bends_push_you_outwards(self):
        race = Race(seed=1)
        race.lights = 0
        me = race.player
        me.dist = next(i for i, c in enumerate(race.track.curve) if c > 0.1) * SEG
        me.v, me.x = 80, 0
        run(race, 0.5, gas=True)
        self.assertLess(me.x, -1)

    def test_grass_slows_you(self):
        race = Race(seed=1)
        race.lights = 0
        me = race.player
        me.v, me.x = 80, HALF + 3
        run(race, 1.5, gas=True)
        self.assertLess(me.v, 45)

    def test_a_tidy_driver_finishes_and_can_pass_cars(self):
        race = Race(seed=3)
        for _ in range(int(300 / DT)):
            drive(race)
            if race.over:
                break
        me = race.player
        self.assertTrue(race.over)
        self.assertEqual(me.laps_done, LAPS)
        self.assertLess(race.place(me), 9)
        self.assertTrue(25 < me.best_lap < 70, me.best_lap)

    def test_doing_nothing_does_not_win(self):
        race = Race(seed=3)
        run(race, 60)
        self.assertEqual(race.place(race.player), 12)

    def test_two_players_each_drive_their_own_car(self):
        race = Race(seed=1, players=2)
        self.assertEqual(len(race.cars), 12)
        race.lights = 0
        one, two = race.players
        x1, x2 = one.x, two.x
        run(race, 0.5, gas=True, second=(1.0, True, False))
        self.assertAlmostEqual(one.x, x1, delta=1.5)
        self.assertGreater(two.x, x2 + 1)
        run(race, 1.0, second=(0.0, True, False))
        self.assertGreater(two.v, one.v)

    def test_race_waits_for_the_second_driver_but_not_for_ever(self):
        race = Race(seed=1, players=2)
        race.lights = 0
        for _ in range(int(400 / DT)):
            drive(race)
            if race.player.finished is not None:
                break
        run(race, 10)
        self.assertFalse(race.over)
        run(race, 25)
        self.assertTrue(race.over)
        self.assertIsNone(race.players[1].finished)

    def test_clock(self):
        self.assertEqual(clock(65.432), "1:05.43")
        self.assertEqual(clock(None), "-:--.--")


if __name__ == "__main__":
    unittest.main()
