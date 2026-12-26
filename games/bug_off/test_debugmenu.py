import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

import anomalies
import debugmenu as D
import game as G
import main


class DebugMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = main.App(windowed=True)
        cls.app.store.save = lambda: None

    def press(self, *keys):
        for k in keys:
            self.app.handle(pg.event.Event(pg.KEYDOWN, key=k, mod=0, unicode="", scancode=0))

    def open(self):
        self.app.mode, self.app.menu_i, self.app.debug = "title", 0, None
        self.app.store.settings.update(players=2, cpu=0)
        settings = dict(self.app.store.settings)
        self.press(pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT, pg.K_RIGHT, pg.K_LEFT, pg.K_DOWN, pg.K_UP)
        self.assertEqual(self.app.mode, "debug")
        self.assertEqual(dict(self.app.store.settings), settings)
        return self.app.debug

    def start(self):
        self.app.debug.row = 0
        self.press(pg.K_RETURN)
        for i in range(self.app.humans):
            self.app.confirm_trooper(i)
        return self.app.g

    def test_the_code_opens_it_and_changes_no_settings(self):
        self.open()

    def test_it_builds_the_level_planet_and_missions_asked_for(self):
        menu = self.open()
        menu.level, menu.planet = 7, D.PLANETS.index("FROSTBITE")
        menu.picks = ["reactor", "boss"]
        g = self.start()
        self.assertEqual((g.level, g.theme["name"]), (7, "FROSTBITE"))
        self.assertEqual([o.kind for o in g.objs][:2], ["reactor", "boss"])
        self.app.draw()

    def test_every_mission_can_be_loaded_and_run(self):
        menu = self.open()
        for kind in D.KINDS:
            with self.subTest(kind=kind):
                menu.picks, menu.god = [kind], True
                self.app.mode = "debug"
                g = self.start()
                self.assertIn(kind, [o.kind for o in g.objs])
                g.phase = "play"
                for p in g.players:
                    p.pod = 0
                for _ in range(20):
                    g.update(.05, [{}, {}])
                self.app.draw()

    def test_a_secret_boss_can_be_forced(self):
        menu = self.open()
        for kind in anomalies.MISSIONS:
            with self.subTest(kind=kind):
                menu.picks, menu.secret = [kind], True
                self.app.mode = "debug"
                g = self.start()
                self.assertEqual(g.secrets.key, kind)

    def test_the_station_and_invincibility(self):
        menu = self.open()
        menu.planet, menu.god = D.PLANETS.index("CINDER STATION"), True
        g = self.start()
        self.assertIsNotNone(g.station)
        p = g.players[0]
        p.pod = p.inv = 0
        g.hurt_player(p, 500)
        self.assertEqual(p.hp, p.mhp)
        g.next_planet()
        self.assertIsNotNone(g.station)

    def test_a_normal_game_afterwards_is_normal(self):
        self.open()
        self.start()
        self.app.mode = "title"
        self.press(pg.K_RETURN)
        for i in range(self.app.humans):
            self.app.confirm_trooper(i)
        self.assertIsNone(self.app.g.plan)
        self.assertEqual(self.app.g.level, 1)


if __name__ == "__main__":
    unittest.main()
