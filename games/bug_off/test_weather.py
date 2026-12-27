"""Checks for mission-only environmental hazards and equipment."""
import unittest

from game import Game, THEMES
from weather import Weather, FORECAST, WARNING, IMPACT_TIME


class WeatherTests(unittest.TestCase):
    def setUp(self):
        self.audio = []
        self.g = Game(2,seed=10,sfx=lambda name,volume:self.audio.append(name))
        self.p,self.q = self.g.players
        for p in self.g.players:
            p.inv = p.pod = 0

    def event(self,kind):
        w = self.g.weather = Weather(next(t for t in THEMES if t.get("weather")==kind),12)
        w.left = .01
        w.update(self.g,.02)
        self.assertEqual(w.phase,"warning")
        self.assertEqual(w.left,WARNING)
        self.assertEqual(self.audio[-1],"weather")
        self.assertFalse(w.meteors)
        self.assertEqual(w.drift(self.p),(0,0))
        w.update(self.g,WARNING-.1)
        self.assertEqual(w.phase,"warning")
        w.update(self.g,.11)
        self.assertEqual(w.phase,"active")
        return w

    def test_timing(self):
        for kind in FORECAST:
            w = self.event(kind)
            self.assertTrue(20<=w.duration<=30)
            w.update(self.g,w.left+.1)
            self.assertEqual(w.phase,"clear")
            self.assertTrue(38<=w.left+w.duration/2<=68)
            self.assertFalse(w.meteors)

    def test_calm_planets(self):
        for theme in THEMES:
            if theme["name"] in ("VERDANT","VIOLET","THE SHARD"):
                w = Weather(theme,2)
                w.update(self.g,500)
                self.assertEqual(w.phase,"clear")
                self.assertEqual(w.drift(self.p),(0,0))

    def test_movement_and_terminal(self):
        for kind in ("wind","snow","sand"):
            w = self.event(kind)
            w.direction = (1,0)
            w.update(self.g,2)
            self.q.up["anchors"] = 1
            for p in (self.p,self.q):
                p.vx = 0
                self.g.upd_player(p,{},.05)
            self.assertGreater(self.p.vx,0)
            self.assertAlmostEqual(self.q.vx,self.p.vx*.35)
            self.p.hack = object()
            self.assertEqual(w.drift(self.p),(0,0))
            self.p.hack = None

    def test_meteor_damage_and_dodge(self):
        w = self.event("meteor")
        self.p.x,self.p.y = self.q.x,self.q.y
        self.q.up["plating"] = 1
        w.meteors = [[self.p.x,self.p.y,IMPACT_TIME]]
        w.next_rock = 10
        self.assertNotEqual(w.dodge(self.p,0,0),(0,0))
        w.update(self.g,IMPACT_TIME-.1)
        self.assertEqual(self.p.hp,100)
        w.update(self.g,.11)
        self.assertEqual((self.p.hp,self.q.hp),(76,88))
        self.assertFalse(w.meteors)
        self.p.inv = self.q.inv = 0
        self.p.hack = object()
        self.q.x += 70
        w.meteors = [[self.p.x,self.p.y,.01]]
        w.update(self.g,.02)
        self.assertEqual((self.p.hp,self.q.hp),(76,88))

    def test_extraction_and_reset(self):
        w = self.event("meteor")
        self.g.ex_state = "landing"
        w.update(self.g,.1)
        self.assertEqual(w.phase,"clear")
        self.assertFalse(w.meteors)
        self.g.next_planet()
        self.assertIsNot(w,self.g.weather)
        left = self.g.weather.left
        self.g.update(.05,[{},{}])
        self.assertEqual(left,self.g.weather.left)

    def test_theme_shuffle(self):
        orders = set()
        for seed in range(4):
            g = Game(1,seed=seed)
            order = []
            for _ in range(3):
                cycle = []
                for _ in THEMES:
                    cycle.append(g.theme["name"])
                    forecast = g.forecast
                    g.advance()
                    self.assertIs(g.theme,forecast)
                self.assertCountEqual(cycle,[t["name"] for t in THEMES])
                order.extend(cycle)
            self.assertTrue(all(a!=b for a,b in zip(order,order[1:])))
            orders.add(tuple(order[:len(THEMES)]))
        self.assertGreater(len(orders),1)

    def test_upgrade_rotation(self):
        g = Game(2,cpu=True,seed=11)
        for _ in range(3*len(THEMES)-1):
            g.begin_upgrades()
            self.assertTrue(g.up_done[1])
            theme = g.forecast
            event = theme.get("weather")
            choice = FORECAST[event][1] if event else None
            if choice=="fins" and g.players[0].n("fins"):
                choice="speed"
            if choice=="visor" and g.players[0].n("visor"):
                self.assertNotIn(choice,g.up_choices[0])
                choice = "anchors" if event in ("snow","sand") else None
            g.choose(0,g.up_choices[0].index(choice) if choice else 0)
            self.assertEqual(g.theme,theme)
        self.assertEqual(g.players[0].n("visor"),1)
        self.assertGreaterEqual(g.players[0].n("plating"),2)
