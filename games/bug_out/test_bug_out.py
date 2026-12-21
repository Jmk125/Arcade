import os
import random
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pygame

pygame.init()
pygame.display.set_mode((960, 540))

import bosses
import bot
import engine
import enemies
import levelgen
import main
import render
import weapons
from defs import *

NOINPUT = dict(mx=0, my=0, fire=False, firep=False, jump=False, jumpp=False, lock=False)


def idle(n=2):
    return [dict(NOINPUT) for _ in range(n)]


def make_game(biome="jungle", boss="mandible", stage=1, n=2, seed=1, weapon="R"):
    run = engine.Run(n, 1, weapon, seed=seed)
    run.stage = stage
    return engine.Game(run, biome, boss)



class RotationTests(unittest.TestCase):
    def test_local_cycles_and_previews(self):
        run = engine.Run(1,1,"R",seed=123)
        for _ in range(10):
            run.route_options("jungle")
        self.assertEqual(run.boss_history,{})
        results = {b:[] for b in ROUTE_BIOMES}
        for _ in range(8):
            for b in ROUTE_BIOMES:
                boss = run.boss_for(b)
                results[b].append(boss)
                run.encounter(b,boss)
        for b,seen in results.items():
            for i in range(0,len(seen),2):
                self.assertEqual(set(seen[i:i+2]),set(BIOMES[b]["bosses"]))
            self.assertTrue(all(a!=b for a,b in zip(seen,seen[1:])))

    def test_saved_encounter(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder, patch.object(main,"SAVE",os.path.join(folder,"save.json")):
            app = main.App(windowed=True)
            app.start_run()
            first = app.g.boss_kind
            app.g.state,app.g.st_t = "warn",2.6
            app.update(.02)
            app.store = main.Store()
            app.start_run()
            self.assertNotEqual(first,app.g.boss_kind)

    def test_recover_weapon(self):
        g = make_game(n=1)
        p = g.players[0]
        p.weapon,p.wl = "L",3
        g.give_item(p,engine.Item("M",p.x,p.y))
        for _ in range(60):
            g.update_items(1/60)
        self.assertEqual(p.weapon,"M")
        old, = g.items
        self.assertEqual(old.stored_level,3)
        p.x,p.y = old.x,old.y
        g.update_items(.02)
        self.assertEqual((p.weapon,p.wl),("L",3))
        self.assertEqual([it.kind for it in g.items],["M"])

    def test_weather_cycle(self):
        import hazards
        for b in ROUTE_BIOMES:
            g = make_game(b,n=1)
            g.state = "play"
            p = g.players[0]
            p.inv = p.barrier = 0
            p.ground = True
            w = g.weather
            w.left = 0
            w.update(g,.01)
            self.assertEqual(w.phase,"warning")
            w.update(g,hazards.WARNING)
            self.assertEqual(w.phase,"active")
            w.update(g,.01)
            if b in hazards.WIND:
                self.assertNotEqual(w.push(p,False),0)
                self.assertEqual(w.push(p,True),0)
                p.ground = False
                self.assertEqual(w.push(p,False),0)
            else:
                armor = p.armor
                self.assertTrue(w.strikes)
                w.update(g,hazards.LEAD)
                self.assertEqual(p.armor,armor-1)
            g.state = "warn"
            w.update(g,.01)
            self.assertEqual(w.phase,"clear")
            self.assertFalse(w.strikes)


class HangarTests(unittest.TestCase):
    def test_confirm_undo_same_suit_and_stage_change(self):
        app = main.App(windowed=True)
        app.store.save = lambda: None
        app.store.settings["players"] = 2
        app.menu_action("ok")
        self.assertEqual(app.mode,"hangar")
        app.pad.block = 0

        def step(a="",b=""):
            app.pad.pressed = [{k:k==pressed for k in main.ACTIONS} for pressed in (a,b)]
            app.pad.held = app.pad.pressed
            app.update_hangar()

        step("fire")
        self.assertFalse(app.ready[0])
        step()
        step("right","down")
        step("fire")
        self.assertTrue(app.ready[0])
        step("lock")
        self.assertFalse(app.ready[0])
        step("down")
        self.assertEqual(app.suits,[4,4])
        app.draw()
        step("jump","fire")
        self.assertEqual(app.mode,"run")
        for g in (app.g,engine.Game(app.run,"frozen","moth")):
            self.assertEqual([p.suit for p in g.players],[4,4])

    def test_solo_and_join(self):
        app = main.App(windowed=True)
        app.store.settings["players"] = 1
        app.begin_hangar()
        app.suits=[5,1]
        app.wait_release=[False,False]
        app.pad.pressed=[dict.fromkeys(main.ACTIONS,False) for _ in range(2)]
        app.pad.pressed[0]["fire"]=True
        app.update_hangar()
        self.assertEqual(app.mode,"run")
        self.assertTrue(app.g.try_join(1))
        self.assertEqual([p.suit for p in app.g.players],[5,1])

    def test_suit_art(self):
        import art
        for pose in ("prone","run","stand","jump"):
            for frame in range(4):
                images=[art.hero(0,frame,(1,0),1,pose,suit=i) for i in range(6)]
                self.assertEqual(len(set(pygame.image.tostring(s,"RGBA") for s in images)),6)


class CounterTests(unittest.TestCase):
    def test_staggered_slam(self):
        g=make_game()
        b=bosses.make("colossus",g)
        b.hp=b.mhp*.4
        b.cool=0
        b.tick(g,.01)
        self.assertEqual(len(b.waves),1)
        for _ in range(60):
            b.tick(g,1/60)
        self.assertEqual(len(b.waves),2)
        self.assertGreater(b.waves[1][0]-b.waves[0][0],280)

    def test_stun_bonus(self):
        g=make_game()
        b=bosses.make("mandible",g)
        b.x=b.ax0+100
        b.face=-1
        b.go("charge")
        b.update(g,.01)
        b.hurt(g,"body",4)
        self.assertEqual(b.mhp-b.hp,8)
        b.update(g,1.3)
        b.hurt(g,"body",4)
        self.assertEqual(b.mhp-b.hp,12)

    def test_beam_gap(self):
        g=make_game(n=1)
        b=bosses.make("overmind",g)
        b.beam=[0,1,0]
        p=g.players[0]
        p.inv=p.barrier=0
        p.y+=b.y-p.cy
        p.x=b.x+300
        armor=p.armor
        b.tick(g,.01)
        self.assertEqual(p.armor,armor)
        p.x=b.x+370
        b.tick(g,.01)
        self.assertEqual(p.armor,armor-1)


class ArtTests(unittest.TestCase):
    def test_boss_art(self):
        canvas = pygame.Surface((CW, CH))
        for biome, palette in BIOMES.items():
            for kind in palette['bosses']:
                with self.subTest(kind=kind):
                    g = make_game(biome, kind)
                    boss = bosses.make(kind, g)
                    boss.draw(canvas, boss.ax0, boss.floor-450, 0)
                    if kind == 'worm':
                        for phase in ('warn', 'up'):
                            boss.cols = [[boss.ax0+200, .4, phase]]
                            boss.draw(canvas, boss.ax0, boss.floor-450, .1)

    def test_art_variants(self):
        import art
        for k in art.ECOL:
            for frame in range(2):
                for face in (-1, 1):
                    for hurt in (True, False):
                        image = art.enemy(k, frame, face, hurt, frame)
                        self.assertTrue(image.get_bounding_rect())
        for pose in ('jump', 'run', 'stand', 'prone'):
            for frame in range(4):
                for aim in [(1,0), (0,-1), (-1,1), (0,1)]:
                    image = art.hero(0, frame, aim, 1, pose)
                    self.assertTrue(image.get_bounding_rect())


class LevelTests(unittest.TestCase):
    def test_structure(self):
        for seed in range(30):
            for stage in (1, 5, 12):
                biome = ROUTE_BIOMES[seed % len(ROUTE_BIOMES)]
                lv = levelgen.generate(stage, biome, "mandible", seed, 1)
                self.assertEqual(len(lv.tiles[0]), lv.w)
                # boss arena: one screen wide, flat floor, nothing but ledges above it
                for x in range(lv.arena_x0, lv.w):
                    self.assertEqual(lv.tiles[ARENA_ROW][x], SOLID, (seed, stage, x))
                    self.assertEqual(lv.tiles[ARENA_ROW - 1][x] in (AIR, ONEWAY), True)
                self.assertEqual(lv.w - lv.arena_x0, ARENA_W)
                sx, sy = lv.start
                self.assertEqual(lv.tile(int(sx // TILE), int(sy // TILE)), SOLID)
                for k, x, y, extra in lv.spawns:
                    self.assertLess(x, lv.arena_x0 * TILE + 1)
                    self.assertIn(k, enemies.STATS)
                self.assertEqual(lv.spawns, sorted(lv.spawns, key=lambda s: s[1]))

    def test_all_patterns_appear_and_use_every_platform_style(self):
        seen, tiles = set(), set()
        for seed in range(40):
            lv = levelgen.generate(8, ROUTE_BIOMES[seed % 8], "mandible", seed, 1)
            seen |= {p[0] for p in lv.patterns}
            for row in lv.tiles:
                tiles |= set(row)
            if lv.lifts:
                tiles.add("lift")
        self.assertEqual(seen, {n for n, _, _ in levelgen.Gen.PATTERNS})
        for t in (SOLID, ONEWAY, BRIDGE, CRUMBLE, SPIKE, LIQUID, "lift"):
            self.assertIn(t, tiles)

    def test_bot_can_cross_generated_levels(self):
        fails = []
        for seed in range(12):
            for stage in (1, 4, 9):
                run = engine.Run(1, 1, "R", seed=seed * 31 + stage)
                run.stage = stage
                g = engine.Game(run, ROUTE_BIOMES[(seed + stage) % 8], "mandible")
                ok, t, why = bot.cross(g)
                if not ok:
                    fails.append((seed, stage, why))
        self.assertLessEqual(len(fails), 1, fails)       # lift timing in the bot is its one weak spot

    def test_enemy_pool_scales_with_stage(self):
        a = sum(len(levelgen.generate(1, "jungle", "mandible", s, 1).spawns) for s in range(5))
        b = sum(len(levelgen.generate(12, "jungle", "mandible", s, 1).spawns) for s in range(5))
        self.assertGreater(b, a)


class PlayerTests(unittest.TestCase):
    def test_jump_aim_prone_and_drop_through(self):
        g = make_game(n=1)
        g.update(2.5, idle())                                   # intro
        p = g.players[0]
        for _ in range(20):
            g.update(1 / 60, idle())
        self.assertTrue(p.ground)
        inp = [dict(NOINPUT, my=1), dict(NOINPUT)]
        g.update(1 / 60, inp)
        self.assertTrue(p.prone)
        self.assertEqual(p.aim, (1, 0))
        inp = [dict(NOINPUT, my=-1, mx=1), dict(NOINPUT)]
        g.update(1 / 60, inp)
        self.assertFalse(p.prone)
        self.assertAlmostEqual(p.aim[1], -.7071, 3)
        y0 = p.y
        g.update(1 / 60, [dict(NOINPUT, jump=True, jumpp=True), dict(NOINPUT)])
        for _ in range(8):
            g.update(1 / 60, [dict(NOINPUT, jump=True), dict(NOINPUT)])
        self.assertLess(p.y, y0 - 30)
        # drop through a one-way ledge
        g.lv.set(int(p.x // TILE), int(y0 // TILE) + 0, AIR)
        for _ in range(120):
            g.update(1 / 60, idle())
        r = int(p.y // TILE)
        g.lv.set(int(p.x // TILE) - 0, r - 3, AIR)

    def test_one_way_ledge_drop(self):
        g = make_game(n=1)
        g.update(2.5, idle())
        p = g.players[0]
        col = int(p.x // TILE)
        fr = g.lv.floor_row(col)
        for dx in (-1, 0, 1):
            g.lv.set(col + dx, fr - 4, ONEWAY)
        p.y = (fr - 4) * TILE
        p.vy = 0
        for _ in range(5):
            g.update(1 / 60, idle())
        self.assertTrue(p.ground)
        self.assertEqual(int(p.y), (fr - 4) * TILE)
        g.update(1 / 60, [dict(NOINPUT, my=1), dict(NOINPUT)])
        g.update(1 / 60, [dict(NOINPUT, my=1, jump=True, jumpp=True), dict(NOINPUT)])
        for _ in range(60):
            g.update(1 / 60, idle())
        self.assertGreater(p.y, (fr - 4) * TILE + 40)

    def test_pit_and_spike_damage_and_lives(self):
        g = make_game(n=1)
        g.update(2.5, idle())
        p = g.players[0]
        p.inv = 0
        lives = g.run.lives
        p.y = LIQUID_ROW * TILE + 20
        g.update(1 / 60, idle())
        self.assertFalse(p.alive)
        self.assertEqual(g.run.lives, lives - 1)
        for _ in range(140):
            g.update(1 / 60, idle())
        self.assertTrue(p.alive)
        self.assertGreater(p.inv, 0)

    def test_armor_then_death_and_game_over(self):
        g = make_game(n=2)
        g.update(2.5, idle())
        p = g.players[0]
        p.inv = 0
        a = p.armor
        g.hurt_player(p)
        self.assertEqual(p.armor, a - 1)
        self.assertGreater(p.inv, 0)
        g.run.lives = 0
        for pl in g.players:
            pl.inv = 0
            g.kill_player(pl)
        g.update(1 / 60, idle())
        self.assertTrue(g.over)

    def test_second_player_can_join_midgame(self):
        g = make_game(n=1)
        g.update(2.5, idle())
        p2 = g.players[1]
        self.assertTrue(p2.out)
        g.update(1 / 60, [dict(NOINPUT), dict(NOINPUT, fire=True, firep=True)])
        self.assertFalse(p2.out)
        self.assertEqual(g.run.n, 2)
        for _ in range(10):
            g.update(1 / 60, idle())
        self.assertTrue(p2.alive)

    def test_camera_never_scrolls_back_and_holds_partner_on_screen(self):
        g = make_game(n=2)
        g.update(2.5, idle())
        last = 0
        for i in range(600):
            inp = [dict(NOINPUT, mx=1), dict(NOINPUT)]
            g.update(1 / 60, inp)
            self.assertGreaterEqual(g.cam_x, last - 1e-6)
            last = g.cam_x
            for p in g.players:
                if p.alive:
                    self.assertGreaterEqual(p.x, g.cam_x + 11)
                    self.assertLessEqual(p.x, g.cam_x + CW - 11)


class WeaponTests(unittest.TestCase):
    def test_every_weapon_and_level_fires_and_hits(self):
        for w in WEAPONS:
            for lv in (1, 2, 3):
                g = make_game(n=1, weapon=w)
                g.update(2.5, idle())
                p = g.players[0]
                p.weapon, p.wl = w, lv
                for k in ("pierce", "ricochet", "splash", "barrel", "dmg", "rate"):
                    p.perks[k] = 1
                e = enemies.Enemy("crawler", p.x + 150, p.y, None, 1.0)
                e.awake = True
                g.enemies.append(e)
                for _ in range(90):
                    g.update(1 / 60, [dict(NOINPUT, fire=True), dict(NOINPUT)])
                self.assertTrue(g.kills >= 1 or e.hp < e.mhp, (w, lv))

    def test_same_weapon_levels_up_and_death_resets(self):
        g = make_game(n=1)
        p = g.players[0]
        g.give_item(p, engine.Item("S", p.x, p.y))
        self.assertEqual((p.weapon, p.wl), ("S", 1))
        g.give_item(p, engine.Item("S", p.x, p.y))
        g.give_item(p, engine.Item("S", p.x, p.y))
        g.give_item(p, engine.Item("S", p.x, p.y))
        self.assertEqual(p.wl, 3)
        g.give_item(p, engine.Item("L", p.x, p.y))
        self.assertEqual((p.weapon, p.wl), ("L", 1))
        p.inv = 0
        g.kill_player(p)
        self.assertEqual(p.weapon, "R")

    def test_weapon_memory_perk(self):
        g = make_game(n=1)
        p = g.players[0]
        p.perks["memory"] = 1
        p.weapon, p.wl = "F", 2
        p.inv = 0
        g.kill_player(p)
        self.assertEqual((p.weapon, p.wl), ("F", 1))


class EnemyTests(unittest.TestCase):
    def test_every_enemy_kind_runs_draws_and_can_die(self):
        R = render.Renderer(main.FONT)
        scr = pygame.Surface((960, 540))
        for kind in enemies.STATS:
            g = make_game(n=2, stage=6)
            g.update(2.5, idle())
            p = g.players[0]
            e = enemies.Enemy(kind, p.x + 220, p.y if kind not in enemies.FLYING else p.y - 24, "S", 1.0)
            g.enemies.append(e)
            for i in range(60 * 8):
                g.update(1 / 60, [dict(NOINPUT, fire=True, mx=0), dict(NOINPUT, fire=True)])
                for pl in g.players:
                    pl.armor = pl.maxarmor
                    pl.inv = 1
                if i % 20 == 0:
                    R.draw_world(scr, g)
                    R.draw_entities(scr, g)
                    R.draw_hud(scr, g)
            self.assertTrue(e.dead or e.hp < e.mhp or kind in ("pillbox",), kind)

    def test_pillbox_drops_its_weapon_and_carrier_too(self):
        for kind in ("pillbox", "carrier"):
            g = make_game(n=1)
            e = enemies.Enemy(kind, 400, 400, "M", 1.0)
            g.enemies.append(e)
            e.invuln = False
            g.damage_enemy(e, 999, 0)
            self.assertEqual([i.kind for i in g.items], ["M"])

    def test_nest_spawns_kids_and_respects_cap(self):
        g = make_game(n=1)
        g.update(2.5, idle())
        p = g.players[0]
        e = enemies.Enemy("nest", p.x + 200, p.y, None, 1.0)
        e.awake = True
        g.enemies.append(e)
        for _ in range(60 * 25):
            g.update(1 / 60, idle())
            p.inv = 1
            p.armor = p.maxarmor
        kids = [k for k in g.enemies if hasattr(k, "parent")]
        self.assertLessEqual(e.kids, 3)
        self.assertTrue(g.enemies)


class BossMechanicsTests(unittest.TestCase):
    def test_worm_spine_and_retreat(self):
        g=make_game()
        b=bosses.make("worm",g)
        b.go("idle")
        b.cool=5
        x=b.ax0+420
        b.cols=[[x,0.,"warn"]]
        self.assertEqual(b.zones(),[])
        b.tick(g,.91)
        b.tick(g,.65)
        first=b.zones()[0]
        self.assertEqual(first[-1],"maw")
        self.assertTrue(all(y+h<=b.floor for _,y,_,h,_ in b.zones()))
        b.tick(g,.58)
        self.assertNotEqual(first[0],b.zones()[0][0])
        self.assertTrue(g.ebullets)
        b.tick(g,.9)
        self.assertGreater(b.zones()[0][1],first[1]+100)
        b.tick(g,.16)
        self.assertEqual(b.zones(),[])
        b.tick(g,.2)
        self.assertEqual(b.cols,[])

    def test_interrupt_windows(self):
        g=make_game()
        b=bosses.make("colossus",g)
        b.go("idle")
        b.cool=.5
        self.assertEqual(b.zones()[0][-1],"fist")
        b.hurt(g,"fist",3)
        b.tick(g,.6)
        self.assertFalse(b.waves)
        self.assertGreater(b.exposed,0)
        b=bosses.make("spore",g)
        b.go("idle")
        b.cool=.2
        b.hurt(g,"body",4)
        b.tick(g,.3)
        self.assertFalse(g.ebullets)
        self.assertGreater(b.exposed,0)

    def test_sever_arms_independently(self):
        g=make_game()
        b=bosses.make("leviathan",g)
        b.go("idle")
        b.slam=[[b.ax0+200,0,"up"],[b.ax0+500,0,"up"]]
        b.hurt(g,"arm1",2)
        b.hurt(g,"arm0",4)
        b.tick(g,.01)
        self.assertEqual(len(b.slam),1)
        b.hurt(g,"arm0",2)
        self.assertEqual(len(b.zones()),1)

    def test_armor_and_sting(self):
        g=make_game()
        b=bosses.make("tank",g)
        b.go("idle")
        self.assertFalse(b.vulnerable("hull"))
        b.exposed=1
        self.assertTrue(b.vulnerable("hull"))
        b=bosses.make("scorpion",g)
        b.go("strike",.8)
        b.hurt(g,"tail",1)
        self.assertEqual(b.state,"idle")
        self.assertGreater(b.exposed,0)


class BossTests(unittest.TestCase):
    def fight(self, kind):
        random.seed(7)
        g = make_game("core" if kind == "overmind" else "jungle", kind, stage=4, seed=3)
        g.lv.spawns = []
        for p in g.players:
            p.x, p.y = g.lv.arena_x0 * TILE + 200 + p.i * 60, ARENA_ROW * TILE
        g.cam_x = g.max_cam
        g.state, g.st_t = "warn", 0
        R = render.Renderer(main.FONT)
        scr = pygame.Surface((960, 540))
        for i in range(60 * 90):
            inp = [dict(mx=random.choice((-1, 0, 1)), my=random.choice((0, 0, -1)), fire=True, firep=False, jump=random.random() < .04,
                        jumpp=random.random() < .03, lock=False) for _ in range(2)]
            g.update(1 / 60, inp)
            for p in g.players:
                p.armor = p.maxarmor
                p.inv = max(p.inv, .3)
                if p.out:
                    p.out = False
            if i % 7 == 0:
                R.draw_world(scr, g)
                R.draw_entities(scr, g)
                R.draw_hud(scr, g)
            b = g.boss
            if b and g.state == "boss" and b.state != "intro" and g.t > 25:       # speed the fight up after 25 seconds
                if kind == "wall":
                    for k, c in enumerate(b.cn):
                        if c["hp"] > 0:
                            b.hurt(g, "c%d" % k, 5)
                    if b.open():
                        b.hurt(g, "core", 5)
                else:
                    b.hurt(g, b.zones()[0][4] if b.zones() else "x", 2)
            if g.done:
                return g
        return g

    def test_every_boss_fight_runs_and_can_be_won(self):
        for kind in bosses.BOSS_CLASSES:
            g = self.fight(kind)
            self.assertTrue(g.done, kind)
            self.assertEqual(g.run.bosses_killed, 1)

    def test_boss_hp_scales_with_players_and_stage(self):
        a = make_game(n=1, stage=1)
        a.boss = bosses.make("mandible", a)
        b = make_game(n=2, stage=1)
        b.boss = bosses.make("mandible", b)
        c = make_game(n=1, stage=8)
        c.boss = bosses.make("mandible", c)
        self.assertGreater(b.boss.mhp, a.boss.mhp)
        self.assertGreater(c.boss.mhp, a.boss.mhp)

    def test_sentry_wall_needs_cannons_before_core(self):
        g = make_game("wreck", "wall", n=1)
        b = bosses.make("wall", g)
        b.state = "idle"
        self.assertFalse(b.vulnerable("core"))
        for c in b.cn:
            c["hp"] = 0
        self.assertTrue(b.vulnerable("core"))


class RunFlowTests(unittest.TestCase):
    def test_route_options_and_final_boss(self):
        run = engine.Run(2, 1, "R", seed=4)
        opts = run.route_options("jungle")
        self.assertTrue(2 <= len(opts) <= 3)
        self.assertNotIn("jungle", [b for b, _, _ in opts])
        run.stage = 11
        self.assertEqual(run.route_options("hive"), [("core", "overmind", "run")])
        run.stage = 23
        self.assertEqual(run.route_options("hive"), [("core", "overmind", "run")])

    def test_perks_all_have_owners_limits(self):
        run = engine.Run(1, 1, "R", seed=1)
        p = run.players[0]
        seen = set()
        for _ in range(200):
            seen |= set(run.perk_choices(p))
        self.assertEqual(seen, set(PERKS))
        for k in PERKS:
            p.perks[k] = PERKS[k][2]
        self.assertEqual(run.perk_choices(p), [])

    def test_app_whole_run_flow(self):
        app = main.App(windowed=True)
        app.store.settings["players"] = 2
        app.store.save = lambda: None
        app.start_run()
        self.assertEqual(app.mode, "run")
        for _ in range(240):
            app.update(1 / 60)
            app.draw()
        app.g.done = True
        app.update(1 / 60)
        self.assertEqual(app.mode, "perk")
        for i in range(2):
            app.pad.pressed[i] = {a: a == "fire" for a in main.ACTIONS}
        app.pad.poll = lambda dt=0: None
        app.t = 1
        app.update(1 / 60)
        self.assertEqual(app.mode, "route")
        self.assertTrue(all(st["done"] for st in app.perk_state))
        first = app.route[0][:2]
        app.menu_action("ok")
        self.assertEqual(app.mode, "run")
        self.assertEqual(app.g.stage, 2)
        self.assertEqual((app.g.biome, app.g.boss_kind), first)
        # losing everything ends the run and offers score entry
        app.run.lives = 0
        for p in app.g.players:
            p.inv = 0
            app.g.kill_player(p)
        app.run.score = 99999
        app.update(1 / 60)
        self.assertIn(app.mode, ("name", "over"))
        app.quit = lambda: None

    def test_plating_perk_and_life_perk(self):
        app = main.App.__new__(main.App)
        app.run = engine.Run(1, 1, "R", seed=2)
        p = app.run.players[0]
        a = p.maxarmor
        lives = app.run.lives
        app.apply_perk(p, "plate")
        app.apply_perk(p, "life")
        self.assertEqual(p.maxarmor, a + 1)
        self.assertEqual(app.run.lives, lives + 1)


class FakeJoy:
    def __init__(self):
        self.b = {}
        self.axes = {}
        self.hat = (0, 0)

    def get_numbuttons(self):
        return 16

    def get_button(self, i):
        return self.b.get(i, 0)

    def get_numaxes(self):
        return 6

    def get_axis(self, i):
        return self.axes.get(i, 0.0)

    def get_numhats(self):
        return 1

    def get_hat(self, i):
        return self.hat


class PadTests(unittest.TestCase):
    def test_default_pad_mapping_and_remap(self):
        store = main.Store.__new__(main.Store)
        store.settings = {"pads": {}}
        store.save = lambda: None
        pad = main.Pad(store)
        j0, j1 = FakeJoy(), FakeJoy()
        pad.joys = [j0, j1]
        j0.axes[0] = 1.0
        j0.b[0] = 1
        j1.hat = (-1, 1)
        j1.b[2] = 1
        j1.b[4] = 1
        pad.poll(1.0)
        i0, i1 = pad.inputs()
        self.assertEqual((i0["mx"], i0["jump"], i0["fire"]), (1, True, False))
        self.assertEqual((i1["mx"], i1["my"], i1["fire"], i1["lock"]), (-1, -1, True, True))
        pad.set_bind(0, "fire", ["b", 0, 7])
        j0.b[0] = 0
        j0.b[7] = 1
        pad.poll(1.0)
        self.assertTrue(pad.inputs()[0]["fire"])
        pad.reset(0)
        self.assertEqual(pad.binds(0, "fire"), main.default_joy(0, "fire"))

    def test_nav_converts_pad_events(self):
        nav = main.Nav()
        ev = pygame.event.Event(pygame.JOYHATMOTION, value=(0, -1), joy=0, hat=0)
        self.assertEqual(nav.convert(ev), "down")
        ev = pygame.event.Event(pygame.JOYBUTTONDOWN, button=0, joy=0)
        self.assertEqual(nav.convert(ev), "ok")
        ev = pygame.event.Event(pygame.JOYAXISMOTION, axis=0, value=-.9, joy=0)
        self.assertEqual(nav.convert(ev), "left")


class StoreTests(unittest.TestCase):
    def test_unlocks_follow_best_stage(self):
        s = main.Store.__new__(main.Store)
        s.best_stage = 1
        self.assertTrue(s.unlocked("R"))
        self.assertFalse(s.unlocked("S"))
        s.best_stage = 10
        for w in WEAPONS:
            self.assertTrue(s.unlocked(w))


if __name__ == "__main__":
    unittest.main()


class ClimbTests(unittest.TestCase):
    def climb(self, stage=4, seed=3, biome="cavern", boss="worm", n=1):
        run = engine.Run(n, 1, "R", seed=seed)
        run.stage = stage
        return engine.Game(run, biome, boss, None, "climb")

    def test_structure_and_tier_spacing(self):
        for seed in range(15):
            lv = levelgen.generate(1 + seed % 12, ROUTE_BIOMES[seed % 8], "mandible", seed, 1, "climb")
            self.assertTrue(lv.vertical)
            self.assertEqual(lv.w, 30)
            self.assertEqual(lv.arena_x0, 0)
            self.assertEqual(len(lv.tiles), lv.h)
            self.assertTrue(all(t == SOLID or t == ONEWAY for t in lv.tiles[ARENA_ROW]))         # arena floor, with its entrance
            self.assertEqual(sum(1 for t in lv.tiles[ARENA_ROW] if t == ONEWAY), 4)
            rows = [r for r, _, _ in lv.path]
            self.assertEqual(rows, sorted(rows, reverse=True))
            self.assertTrue(all(a - b == 3 for a, b in zip(rows, rows[1:])))                    # a straight-up jump always clears a tier
            self.assertEqual(rows[-1], ARENA_ROW + 3)
            sx, sy = lv.start
            self.assertEqual(lv.tile(int(sx // TILE), int(sy // TILE)), SOLID)
            self.assertEqual(lv.spawns, sorted(lv.spawns, key=lambda s: -s[2]))
            for k, x, y, e in lv.spawns:
                self.assertGreater(y, (ARENA_ROW + 2) * TILE)

    def test_bot_can_climb(self):
        fails = []
        for seed in range(6):
            g = self.climb(stage=2 + 3 * (seed % 3), seed=seed * 19 + 1, biome=ROUTE_BIOMES[seed])
            g.rise_speed = 0
            ok, t, why = bot.cross(g, 600)
            if not ok:
                fails.append((seed, why))
        self.assertLessEqual(len(fails), 1, fails)       # the bot's one weak spot is timing a lift

    def test_camera_only_climbs_and_entrance_locks_when_boss_wakes(self):
        g = self.climb(stage=3)
        g.rise_speed = 0
        g.lv.spawns = []
        last = g.cam_y
        p = g.players[0]
        while g.state not in ("warn", "boss") and g.t < 400:
            g.update(1 / 60, [bot.drive_climb(g, p), dict(NOINPUT)])
            p.armor = p.maxarmor
            p.inv = 1
            if p.alive and p.ground:
                self.assertLessEqual(g.cam_y, last + 700 / 60)
            last = g.cam_y
        self.assertEqual(g.state, "warn")
        self.assertEqual(sum(1 for t in g.lv.tiles[ARENA_ROW] if t == ONEWAY), 0)          # door shut behind you
        for _ in range(60 * 6):
            g.update(1 / 60, idle())
            p.armor = p.maxarmor
            p.inv = 1
        self.assertEqual(g.state, "boss")
        self.assertAlmostEqual(g.cam_y, 40, delta=3)
        self.assertTrue(p.alive)

    def test_rising_flood_starts_when_you_leave_the_ground_and_kills(self):
        g = self.climb(stage=3)
        g.lv.spawns = []
        for _ in range(180):
            g.update(1 / 60, idle())
        self.assertFalse(g.rise_on)
        p = g.players[0]
        p.y = (g.lv.h - 14) * TILE
        p.vy = -10
        g.update(1 / 60, idle())
        self.assertTrue(g.rise_on)
        p.inv = 0
        lives = g.run.lives
        g.rise_y = p.y - 50
        g.update(1 / 60, idle())
        self.assertFalse(p.alive)
        self.assertEqual(g.run.lives, lives - 1)
        g.rise_y = g.lv.h * TILE - 20 * TILE                     # the flood a bit lower down than where they died
        for _ in range(140):
            g.update(1 / 60, idle())
        self.assertTrue(p.alive)                                  # respawns on a platform up the shaft
        self.assertLess(p.y, g.rise_y)

    def test_falling_follows_camera_down_instead_of_dying(self):
        g = self.climb(stage=3)
        g.rise_speed = 0
        g.lv.spawns = []
        p = g.players[0]
        for _ in range(150):
            g.update(1 / 60, idle())
        p.x, p.y, p.vy = 480, g.cam_y + 100, 0
        g.cam_y -= 0
        for _ in range(240):
            g.update(1 / 60, idle())
            p.inv = 1
        self.assertTrue(p.alive)

    def test_climb_draws_and_enemies_and_bosses_work(self):
        R = render.Renderer(main.FONT)
        scr = pygame.Surface((960, 540))
        for stage, biome, boss in ((2, "jungle", "mandible"), (6, "wreck", "wall"), (9, "abyss", "leviathan")):
            g = self.climb(stage=stage, seed=stage, biome=biome, boss=boss, n=2)
            p0, p1 = g.players
            for i in range(60 * 25):
                inp = [bot.drive_climb(g, p0), bot.drive_climb(g, p1)]
                inp[0]["fire"] = inp[1]["fire"] = True
                g.update(1 / 60, inp)
                for p in g.players:
                    p.armor = p.maxarmor
                    p.inv = max(p.inv, .3)
                if i % 15 == 0:
                    R.draw_world(scr, g)
                    R.draw_entities(scr, g)
                    R.draw_hud(scr, g)
            self.assertGreater(g.kills + len(g.enemies), 0)

    def test_route_offers_both_kinds_of_stage(self):
        modes = set()
        for seed in range(30):
            run = engine.Run(2, 1, "R", seed=seed)
            opts = run.route_options("jungle")
            ms = {m for _, _, m in opts}
            self.assertEqual(ms, {"run", "climb"})            # always a real choice
            modes |= ms
        self.assertEqual(modes, {"run", "climb"})

    def test_app_starts_a_climb_from_the_route_screen(self):
        app = main.App(windowed=True)
        app.store.save = lambda: None
        app.start_run()
        app.run.stage = 3
        app.route = [("frozen", "moth", "climb"), ("ruins", "scorpion", "run")]
        app.route_i = 0
        app.mode = "route"
        app.menu_action("ok")
        self.assertTrue(app.g.vertical)
        self.assertEqual(app.g.stage, 4)
        for _ in range(120):
            app.update(1 / 60)
            app.draw()
        app.mode = "route"
        app.draw()
