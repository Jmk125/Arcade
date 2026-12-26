import unittest

import game as G
import station
import station_map as M


class FakeGame:
    def snd(self, *a):
        pass


class StationLayoutTests(unittest.TestCase):
    def test_every_visit_can_be_finished(self):
        """Walking only, opening each lock as its key is reached, the core is always reachable."""
        for seed in range(150):
            s = station.Station(FakeGame(), seed)
            cons = {c.kind: c for c in s.consoles}
            pad = s.cell_at(s.pad.x, s.pad.y)

            def reach(x, y):
                return s.cell_at(x, y) in s.map.field(pad, s.shut)

            def unlock(kind):
                for d in s.doors:
                    if d.kind == kind:
                        s.open(d)

            core = s.by["core"]
            self.assertFalse(reach(core.x, core.y), seed)
            self.assertTrue(reach(*s.card_at), seed)
            self.assertFalse(reach(cons["power"].x, cons["power"].y + 30), seed)
            unlock("card")
            self.assertTrue(reach(cons["map"].x, cons["map"].y + 30), seed)
            self.assertTrue(reach(cons["power"].x, cons["power"].y + 30), seed)
            self.assertFalse(reach(cons["bridge"].x, cons["bridge"].y + 30), seed)
            unlock("power")
            self.assertTrue(reach(cons["bridge"].x, cons["bridge"].y + 30), seed)
            self.assertFalse(reach(core.x, core.y), seed)
            unlock("bridge")
            self.assertTrue(reach(core.x, core.y), seed)
            lever = cons["shortcut"]
            self.assertFalse(s.solid(lever.x, lever.y, 10), seed)
            self.assertTrue(reach(lever.x, lever.y), seed)

    def test_nothing_is_built_inside_a_wall(self):
        for seed in range(150):
            s = station.Station(FakeGame(), seed)
            for c in s.consoles:
                self.assertFalse(s.solid(c.x, c.y, 10), (seed, c.kind))
            self.assertFalse(s.solid(*s.card_at, 10), seed)

    def test_walls_push_a_trooper_back_out(self):
        s = station.Station(FakeGame(), 1)
        room = s.pad
        x, y = s.push(room.tx * M.TILE - 2, room.y, 10)
        self.assertFalse(s.solid(x, y, 9))


class StationGameTests(unittest.TestCase):
    def visit(self, players=2):
        g = G.Game(players, 1, False, lambda *a, **k: None, seed=3, history={}, discoveries={})
        g.station_mode = True
        station.install(g)
        g.phase = "play"
        for p in g.players:
            p.pod = 0
        return g

    def test_a_grenade_opens_the_cracked_wall(self):
        g = self.visit()
        door = next((d for d in g.station.doors if d.kind == "crack"), None)
        if door is None:
            self.skipTest("this layout has no armory")
        g.booms.append([door.x, door.y, 100, 0.0])
        g.station.update(.1)
        self.assertTrue(door.open)

    def test_a_downed_trooper_can_be_reinforced_indoors(self):
        g = self.visit()
        p, mate = g.players
        g.down(p)
        x, y = p.x, p.y
        mate.x, mate.y = x, y
        hold = [{}, dict(act=True)]
        for _ in range(400):
            g.update(1 / 30, hold)
            if p.alive:
                break
        self.assertTrue(p.alive)
        self.assertFalse(g.station.solid(p.x, p.y, 8))

    def test_nothing_spawns_and_an_ordinary_game_is_untouched(self):
        g = self.visit()
        g.spawn_wave(g.players[0].x, g.players[0].y, 8, 50, 200)
        self.assertEqual(g.enemies, [])
        plain = G.Game(2, 1, False, lambda *a, **k: None, seed=3, history={}, discoveries={})
        self.assertIsNone(plain.station)

    def room(self, g, kind):
        return next(f for f in g.station.fights.rooms.values() if f.room.kind == kind)

    def run_for(self, g, seconds, inputs=None):
        for _ in range(int(seconds * 30)):
            for p in g.players:
                p.inv = 1.0                     # these tests are about the rooms, not dying
            g.update(1 / 30, inputs or [{}, {}])

    def test_a_sealed_room_waits_for_the_whole_crew_then_opens_when_cleared(self):
        g = self.visit()
        fight = self.room(g, "foundry")
        a, b = g.players
        a.x, a.y = fight.room.x, fight.room.y
        b.x, b.y = g.station.pad.x, g.station.pad.y
        self.run_for(g, 3)
        self.assertEqual(fight.state, "awake")
        self.assertFalse(fight.sealed)
        b.x, b.y = a.x + 30, a.y
        self.run_for(g, .2)
        self.assertTrue(fight.sealed)
        self.assertTrue(g.station.shut >= g.station.fights.doorways(fight.room))
        for e in list(g.enemies):
            e.under = False
            g.kill(e, 0)
        fight.queue = []
        self.run_for(g, .2)
        self.assertEqual(fight.state, "cleared")
        self.assertFalse(g.station.sealed)
        self.run_for(g, 3)
        self.assertEqual([e for e in g.enemies if not e.dead], [])     # it stays cleared

    def test_the_slag_shell_is_only_soft_from_behind(self):
        g = self.visit()
        e = g.station.fights.spawn("slagshell", g.players[0].x, g.players[0].y)
        e.face = 0.0                            # looking right
        before = e.hp
        g.dmg_enemy(e, 20, 0, kb=(-600, 0, 70))         # shot travelling left, into its face
        front = before - e.hp
        before = e.hp
        g.dmg_enemy(e, 20, 0, kb=(600, 0, 70))          # from behind
        self.assertAlmostEqual(before - e.hp, 20)
        self.assertLess(front, 4)
        before = e.hp
        g.dmg_enemy(e, 20, 0, kb=(-1, 0, 260))          # a blast ignores the armour
        self.assertAlmostEqual(before - e.hp, 20)

    def test_a_lurker_cannot_be_hurt_while_under(self):
        g = self.visit()
        room = self.room(g, "foundry").room
        e = g.station.fights.spawn("lurker", room.x, room.y, room)
        before = e.hp
        g.dmg_enemy(e, 100, 0)
        self.assertEqual(e.hp, before)

    def test_every_kind_comes_after_a_trooper(self):
        g = self.visit()
        fight = self.room(g, "foundry")
        for p in g.players:
            p.x, p.y = fight.room.x + p.i * 30, fight.room.y
        hurt = set()
        for _ in range(30 * 20):
            g.update(1 / 30, [{}, {}])
            hurt |= {p.i for p in g.players if p.hp < p.mhp}
        self.assertTrue(hurt)


if __name__ == "__main__":
    unittest.main()
