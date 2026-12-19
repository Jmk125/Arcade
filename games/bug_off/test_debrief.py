"""Mission-only combat accounting and orbital debrief."""
import unittest
from pathlib import Path
import pygame
import game as G
import render


class DebriefTests(unittest.TestCase):
    def test_run_totals_include_failed_planet(self):
        g = G.Game(2,seed=22)
        p,q = g.players
        g.phase = "play"
        g.update(.05,[])
        g.throw(p)
        first = g.add_enemy("crawler",*g.start,None)
        g.dmg_enemy(first,500,p.i)
        g.finish_mission()
        previous = g.summary["crew"]
        g.update(.05,[])
        g.advance()
        g.phase = "play"
        g.reinf = 0
        for player in g.players:
            player.pod = player.inv = 0
        second = g.add_enemy("crawler",*g.start,None)
        g.dmg_enemy(second,4,p.i)
        g.dmg_enemy(second,500,q.i)
        g.hurt_player(p,500)
        g.hurt_player(q,500)
        g.update(.05,[])
        self.assertEqual(g.phase,"gameover")
        self.assertEqual(g.planets,1)
        self.assertAlmostEqual(g.run_time,.1)
        a,b = g.crew_stats(g.run_stats)
        self.assertEqual((a["kills"],b["kills"]),(1,1))
        self.assertEqual(a["dealt"],first.mhp+4)
        self.assertAlmostEqual(b["dealt"],second.mhp-4)
        self.assertEqual((a["grenades"],b["grenades"]),(1,0))
        self.assertEqual((a["deaths"],b["deaths"]),(1,1))
        self.assertEqual((a["taken"],b["taken"]),(100,100))
        self.assertEqual(previous[0]["deaths"],0)
        self.assertEqual(g.mission_stats[0]["kills"],0)
        self.assertFalse(any(any(row.values()) for row in G.Game(2).run_stats))

    def test_damage_armor_overkill_and_crew(self):
        g = G.Game(2,cpu=True,seed=78)
        p,q = g.players
        p.pod = p.inv = 0
        p.suit = 4
        p.up["armor"] = 1
        g.salvage.timers["shield"] = 1
        g.hurt_player(p,99)
        g.salvage.timers["shield"] = 0
        g.hurt_player(p,10)
        g.hurt_player(p,99)
        g.throw(q)
        target = g.add_enemy("crawler",*g.start,None)
        g.dmg_enemy(target,5,0)
        g.dmg_enemy(target,500,1)
        g.dmg_enemy(target,500,0)
        g.finish_mission()
        a,b = g.summary["crew"]
        self.assertEqual(a["suit"],4)
        self.assertAlmostEqual(a["taken"],9.2)
        self.assertEqual(a["dealt"],5)
        self.assertEqual(b["dealt"],target.mhp-5)
        self.assertEqual((a["kills"],b["kills"]),(0,1))
        self.assertEqual((b["name"],b["grenades"]),("CPU",1))
        self.assertEqual(g.summary["score"],g.score)

    def test_respawn_and_next_mission(self):
        g = G.Game(2,seed=10)
        p,q = g.players
        p.inv = p.pod = q.pod = 0
        q.x = p.x
        g.hurt_player(p,900)
        for _ in range(30):
            g.upd_player(q,dict(act=True),.05)
        for _ in range(61):
            g.upd_dead(p,.05)
            if p.alive:
                break
        self.assertTrue(p.alive)
        g.finish_mission()
        a,b = g.summary["crew"]
        self.assertEqual((a["deaths"],a["taken"],b["revives"]),(1,100,1))
        g.advance()
        self.assertFalse(any(any(s.values()) for s in g.mission_stats))
        self.assertEqual(g.run_stats[1]["revives"],1)
        self.assertEqual(g.run_stats[0]["deaths"],1)
        self.assertEqual(a["deaths"],1)

    def test_orbit_render(self):
        pygame.font.init()
        r = render.Renderer(str(Path(__file__).parent/"assets"/"font.ttf"))
        canvas = pygame.Surface((render.CW,render.CH))
        g = G.Game(1,seed=87)
        g.finish_mission()
        g.ex_clock = G.DEPARTURE_END
        r.draw_summary(canvas,g,0)
        first = pygame.image.tostring(canvas,"RGB")
        sky = r.debrief.sky
        g.ex_clock += 3
        r.draw_summary(canvas,g,3)
        self.assertIs(sky,r.debrief.sky)
        self.assertNotEqual(first,pygame.image.tostring(canvas,"RGB"))
