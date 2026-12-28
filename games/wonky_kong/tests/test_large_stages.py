"""Run with python -m unittest discover -s tests from the Wonky Kong folder."""
import os
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import wonky_kong as wk


# One ladder route per map, from spawn to core. No upgrades required.
routes = {
"SWITCHBACK": [126,218,132,56,106,196,142,225,178],
"TWIN SPIRES": [48,116,42,122,66,134,52,124,168],
"ROLLER MILL": [254,302,222,162,242,174,202,248,144],
"GLASSWORKS": [54,88,126,98,62,110,186,136,210],
"FROSTLINE": [266,191,230,184,222,258,222,274,158],
"ORBIT YARD": [62,110,42,120,60,98,48,130,188],
"MAGMA RUN": [102,168,214,244,210,150,202,258,196],
"DRY DOCK": [216,120,232,256,188,144,246,220,128],
"CANOPY": [168,138,112,48,100,58,84,118,175],
"TIDAL LOCK": [246,288,248,220,268,226,282,242,166],
}


class LargeStages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, APPDATA=folder):
            cls.game = wk.Game(headless=True)
        cls.game.log_runs = False

    def test_shuffle(self):
        run = wk.Run()
        order = [run.level] + [run.next_level() for _ in range(len(wk.LEVELS)-1)]
        self.assertEqual(sorted(order),list(range(len(wk.LEVELS))))
        self.assertNotEqual(run.next_level(),order[-1])
        self.assertEqual({d["name"] for d in wk.LEVELS if d.get("size")==wk.LARGE_SIZE},set(routes))

    def test_key_routes(self):
        g = self.game
        for i,d in enumerate(wk.LEVELS):
            if d["name"] not in routes:
                continue
            for row,x in enumerate(wk.KEY_SITES[d["name"]],2):
                with self.subTest(level=d["name"],row=row):
                    g.run = wk.Run()
                    g.run.level = i
                    st = g.get_stage(i)
                    st.last_key = None
                    with patch.object(wk.random,"choice",return_value=(row,x)):
                        g.load_stage()
                    self.assertFalse(st.seg_at(row,x).dynamic)
                    self.assertGreater(wk.math.dist(g.level_key,g.core),120)
                    self.assertNotEqual(g.level_key,st.place_key())
                    p = g.player
                    # Keep real movement, level hazards and core checks. Isolate
                    # the route from random throws, enemies and hammer delays.
                    path = routes[d["name"]]
                    g.pstate = "run"
                    g.sparks.clear()
                    g.hammers.clear()
                    g.boss.next = 999
                    for _ in range(40*60):
                        if g.pstate != "run":
                            break
                        target = x if g.level_key and p.seg.row==row else path[p.seg.row]
                        dx = target-p.x
                        held = {"up"} if p.state=="climb" or abs(dx)<3.9 else {"right" if dx>0 else "left"}
                        with patch.object(g,"player_input",lambda idx:(held,set())):
                            g.update_play(1/60)
                    self.assertIsNone(g.level_key)
                    self.assertEqual(g.pstate,"clear")

    def test_core_lock_coop_and_stats(self):
        g = self.game
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, APPDATA=folder):
            with patch.object(g,"playlog",wk.PlayLog()), patch.object(g,"rlog",wk.RunTracker(g,True)):
                g.run = wk.Run(coop=True)
                g.run.round = 2
                for i,d in enumerate(wk.LEVELS):
                    if d["name"] not in routes:
                        continue
                    g.run.level = i
                    g.load_stage()
                    g.pstate = "run"
                    g.rlog.mark_run()
                    g.sparks.clear()
                    p1,p2 = g.players
                    p1.x,p1.y = g.core[0],g.core[1]+10
                    p1.seg = g.stage.seg_at(d["core"][0],p1.x)
                    g.update_play(1/60)
                    self.assertEqual(g.pstate,"run")
                    p2.x,p2.y = g.level_key[0],g.level_key[1]+10
                    p2.seg = g.stage.seg_at(g.stage.last_key[0],p2.x)
                    g.update_play(1/60)
                    self.assertEqual((g.pstate,p1.state),("run","done"))     # first one up waits
                    p2.x,p2.y = g.core[0],g.core[1]+8
                    p2.seg = g.stage.seg_at(d["core"][0],p2.x)
                    p2.state = "ground"
                    g.update_play(1/60)
                    self.assertEqual(g.pstate,"clear")
                    self.assertIs(g.winner,p1)
                g.finish_log("quit")
                stats = wk.analyse(wk.PlayLog().runs)
                self.assertEqual(set(stats["levels"]),set(routes))
                report = g.playlog.txt_path.read_text()
                for name in routes:
                    self.assertIn(name,report)
                    self.assertEqual(stats["levels"][name]["clears"],1)

    def coop_level(self):
        g = self.game
        g.run = wk.Run(coop=True)
        g.load_stage()
        g.pstate = "run"
        g.sparks.clear()
        g.boss.next = 999
        return g

    def wait(self, g, seconds):
        for _ in range(int(seconds*60)):
            g.update_play(1/60)

    def test_coop_downed_player_returns_while_partner_waits(self):
        g = self.coop_level()
        p1, p2 = g.players
        p1.state = "done"
        g.kill_player("HIT", p2)
        self.assertEqual((g.pstate, p2.prof.lives, p1.prof.lives), ("run", wk.TUNE["lives"]-1, wk.TUNE["lives"]))
        g.draw_play()
        self.wait(g, 2.2)
        back = g.players[1]
        self.assertIsNot(back, p2)
        self.assertEqual(back.state, "ground")
        g.draw_play()

    def test_coop_both_down_restarts(self):
        g = self.coop_level()
        p1, p2 = g.players
        g.kill_player("HIT", p1)
        g.kill_player("HIT", p2)
        self.assertEqual(g.pstate, "dying")
        self.assertEqual([p.lives for p in g.run.profiles], [wk.TUNE["lives"]-1]*2)

    def test_coop_partner_out_then_revived(self):
        g = self.coop_level()
        p1, p2 = g.players
        p2.prof.lives = 1
        p1.state = "done"
        g.kill_player("HIT", p2)                     # last life: the waiting player clears it
        self.assertEqual((g.pstate, p2.prof.lives), ("clear", 0))
        g.start_upgrade()
        self.assertEqual(g.up_queue, [0])
        card = g.choices[-1]
        self.assertEqual((len(g.choices), card["id"]), (3, "revive"))
        g.sel = 2
        g.draw_upgrade()
        g.finish_pick(card)
        self.assertEqual(g.run.profiles[1].lives, wk.REVIVE_LIVES)
        g.paused = True
        g.draw_play()
        g.draw_pause()                               # lists upgrades; must cope after a revive
        g.paused = False
        self.assertEqual(len(g.players), 2)
        g.start_upgrade()
        self.assertNotIn("revive", [u["id"] for u in g.choices])

    def test_spawns_and_display(self):
        g = self.game
        for i in reversed(range(len(wk.LEVELS))):
            with self.subTest(level=wk.LEVELS[i]["name"]):
                g.run = wk.Run(coop=True)
                g.run.round = 14
                g.run.level = i
                g.load_stage()
                st = g.stage
                if st.name in routes:
                    for row,x in st.d["sparks"]+st.d["hammers"]:
                        self.assertFalse(st.seg_at(row,x).dynamic)
                    for ladder in st.ladders:
                        self.assertFalse(ladder.seg_top.dynamic or ladder.seg_bot.dynamic)
                self.assertEqual(len(g.players),2)
                self.assertEqual(g.level_key is not None,st.name in routes)
                g.draw_play()
                g.pstate = "run"
                g.spawn_bomb()
                for _ in range(90):
                    g.update_play(1/60)
                g.draw_play()
                g.draw_pause()
                g.present()
                self.assertEqual(g.screen.get_size(),(wk.W,wk.H))
                self.assertEqual(st.bg.get_size(),st.d.get("size",(wk.W,wk.H)))
                self.assertEqual(g.screen is g.overlay,st.name in routes)
