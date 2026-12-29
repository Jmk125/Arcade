"""Run with: python test_story.py
A computer driver plays every race of the story, to check each one can be won with the car you have then."""
import math
import unittest

import story
from rules import SEG, TOP

DT = 1 / 60


def autopilot(race, me, nerve):
    """Brake as late as the bends allow (`nerve` above 1 runs wide a little), and drive round slower cars."""
    turn, drift, brakes = me.turn, me.drift, me.brakes
    if race.wet:
        turn, drift, brakes = turn * 0.85, drift * 1.15, brakes * 0.78
    brake = False
    for k in range(0, 34, 2):
        bend = abs(race.track.bend(me.dist + k * SEG))
        if bend > 0.01:
            corner = TOP * math.sqrt(turn / (240 * drift * bend)) * nerve
            if me.v ** 2 > corner ** 2 + 2 * brakes * 0.8 * k * SEG:
                brake = True
    want = 0.0
    ahead = [o for o in race.cars if o is not me and 0 < o.dist - me.dist < 45 and o.v < me.v + 3]
    if ahead:
        o = min(ahead, key=lambda o: o.dist)
        if abs(o.x - want) < 3:
            want = o.x - 3.4 if o.x > 0 else o.x + 3.4
    steer = max(-1.0, min(1.0, (want - me.x) / 1.5 + race.track.bend(me.dist) * 12))
    return steer, not brake, brake


def play(progress, nerve, seed=1):
    race = story.race_for(progress, 1, seed)
    me = race.player
    while not race.over and race.time < 600:
        race.step(DT, *autopilot(race, me, nerve))
    return race


def best_of(progress):
    """The finishing places a few styles of driving manage."""
    places = []
    for nerve in (0.95, 1.08, 1.25):
        race = play(progress, nerve)
        places.append(race.place(race.player) if race.player.finished is not None else 12)
    return places


class Story(unittest.TestCase):
    def test_the_prologue_ends_in_sabotage(self):
        race = play(story.fresh(), 1.0)
        self.assertTrue(race.over)
        self.assertIsNotNone(race.boom_at)
        self.assertIsNone(race.player.finished)
        self.assertLess(race.player.v, 50)

    def test_every_race_can_be_won(self):
        for chapter in range(1, 9):
            for stage in ("heat", "duel"):
                progress = {"chapter": chapter, "stage": stage, "losses": 0}
                places = best_of(progress)
                self.assertLessEqual(min(places), story.target(progress), (chapter, stage, places))

    def test_coasting_wins_nothing(self):
        for chapter in (1, 8):
            progress = {"chapter": chapter, "stage": "duel", "losses": 3}
            race = story.race_for(progress, 1, 1)
            while not race.over and race.time < 300:
                race.step(DT)
            self.assertTrue(race.over)
            self.assertFalse(story.passed(progress, race))

    def test_the_story_runs_to_the_end(self):
        progress = story.fresh()
        for _ in range(17):
            progress, lines = story.advance(progress, True)
            self.assertTrue(lines)
            for who, words in lines:
                self.assertTrue(words)
        self.assertEqual(progress["chapter"], story.CHAMPION)

    def test_losing_keeps_your_place_and_eases_off(self):
        progress = {"chapter": 3, "stage": "duel", "losses": 0}
        after, lines = story.advance(progress, False)
        self.assertEqual((after["chapter"], after["stage"], after["losses"]), (3, "duel", 1))
        self.assertLess(story.race_for(after, 1).boss.top, story.race_for(progress, 1).boss.top)

    def test_parts_make_the_car_faster(self):
        tops = [story.car_for(n)["top"] for n in range(1, 9)]
        self.assertEqual(tops, sorted(tops))
        self.assertGreater(tops[-1], tops[0])


if __name__ == "__main__":
    unittest.main()
