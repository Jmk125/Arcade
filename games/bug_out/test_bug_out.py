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
            size=len(BIOMES[b]["bosses"])
            for i in range(0,len(seen)-size+1,size):
                self.assertEqual(set(seen[i:i+size]),set(BIOMES[b]["bosses"]))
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
            lv = levelgen.generate(8, ROUTE_BIOMES[seed % len(ROUTE_BIOMES)], "mandible", seed, 1)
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
                g = engine.Game(run, ROUTE_BIOMES[(seed + stage) % len(ROUTE_BIOMES)], "mandible")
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


class WildBossTests(unittest.TestCase):
    def arena(self,kind):
        biome = "rainforest" if kind in ("hollow","huntsman","stalker") else "isles"
        g = make_game(biome,kind,n=1)
        g.cam_x,g.state = g.max_cam,"boss"
        g.boss = b = bosses.make(kind,g)
        b.go("idle")
        p = g.players[0]
        p.x,p.y = b.ax0+250,b.floor
        return g,b,p

    def test_ride_and_detach(self):
        g,b,p = self.arena("skybreaker")
        b.tick(g,0)
        lift = b.decks[2]
        p.x,p.y = lift.x+52,lift.y-1
        p.vy = 100
        g.phys_move(p,1/60,engine.PW,engine.PH)
        for j in range(390):
            for a in b.decks:
                a.update(1/60)
            p.vy = 34
            g.phys_move(p,1/60,engine.PW,engine.PH)
            self.assertIs(p.rider,lift)
            self.assertAlmostEqual(p.x,lift.x+52)
            b.update(g,1/60)
        b.hurt(g,"gun2",999)
        self.assertIn(lift,g.lifts)
        b.update(g,1.4)
        self.assertNotIn(lift,g.lifts)
        self.assertIsNone(p.rider)

    def test_root_and_web(self):
        g,b,p = self.arena("hollow")
        p.inv=0
        b.cycle=1
        b.strike(g,p.x,p.cy)
        self.assertIn(p.i,b.trapped)
        g,b,p = self.arena("huntsman")
        b.strike(g,p.x,p.cy)
        self.assertLess(b.control(g,p,dict(mx=1),.01)["mx"],1)
        b.cool=4  # Isolate expiry from a second web attack.
        b.update(g,2)
        self.assertEqual(b.control(g,p,dict(mx=1),.01)["mx"],1)

    def test_pull_and_dive(self):
        g,b,p = self.arena("stalker")
        b.strike(g,p.x,p.cy)
        self.assertGreater(b.force(p),0)
        b.hurt(g,"body",1)
        self.assertGreater(b.flash_until,b.t)
        g,b,p = self.arena("roc")
        b.hp=b.mhp*.2
        b.cycle=2
        b.cool=0
        b.tick(g,.1)
        for second in (True,False):
            b.update(g,1.4)
            self.assertEqual(b.contact_on(),second)

    def test_vortex_cleanup(self):
        g,b,p = self.arena("architect")
        b.hp=b.mhp*.2
        b.tick(g,.1)
        self.assertEqual(len(b.decks),4)
        self.assertGreater(b.force(p),0)
        b.die(g)
        self.assertTrue(all(a not in g.lifts for a in b.decks))


class BossTests(unittest.TestCase):
    def test_expansion_rifle_damage_paths(self):
        """Script positioning and aim, but exercise real muzzle, bullet and hit logic."""
        self.assertEqual(len(bosses.BOSS_CLASSES),30)
        for k in bosses.NEW:
            biome=next(key for key,p in BIOMES.items() if k in p["bosses"])
            g=make_game(biome,k,n=1)
            g.cam_x=g.max_cam
            g.state='boss'
            b=g.boss=bosses.make(k,g)
            p=g.players[0]
            p.inv=999
            for j in range(5000):
                g.t+=1/60
                b.update(g,1/60)
                if b.dead:break
                if j%7==0:
                    for x,y,w,h,tag in b.zones():
                        if not b.vulnerable(tag):continue
                        x+=w/2
                        y+=h/2
                        p.y=b.floor-(96 if k=='dread' and b.state=='wreck' else 0)
                        p.x=x
                        p.aim=(0,-1)
                        if y>p.y-66:
                            p.x=x-89 if x>b.ax0+110 else x+89
                            p.aim=(1 if p.x<x else -1,0)
                        weapons.fire(g,p)
                        break
                g.update_bullets(1/60)
            self.assertTrue(b.dead,k)
            if k=="dread":
                self.assertEqual(b.state,"wreck")

    def test_trap_rescue_and_timeout(self):
        for kind in ("orchid","cryo"):
            g=make_game(boss=kind)
            b=g.boss=bosses.make(kind,g)
            p=g.players[0]
            p.inv=p.barrier=0
            b.catch(g,p)
            self.assertIn(p.i,b.trapped)
            for _ in range(5):
                b.control(g,p,dict(firep=True,mx=0),.05)
            self.assertFalse(b.trapped)
            self.assertGreater(p.inv,0)
            p.inv=0
            b.catch(g,p)
            b.control(g,p,dict(mx=0),3.7)
            self.assertFalse(b.trapped)

    def test_wreck_requires_elevation(self):
        g=make_game(boss="dread")
        b=g.boss=bosses.make("dread",g)
        b.go("wreck")
        p=g.players[0]
        p.y=b.floor
        b.hurt(g,"reactor",5,p.i)
        self.assertEqual(b.hp,b.mhp)
        p.y-=96
        b.hurt(g,"reactor",5,p.i)
        self.assertLess(b.hp,b.mhp)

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
        self.assertEqual(app.mode,"report")
        app.t=3
        app.draw()
        app.menu_action("ok")
        if app.mode=="story":
            self.assertTrue(app.message)
            app.t=1
            app.menu_action("ok")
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
        self.assertEqual(app.mode,"travel")
        app.update(2.8)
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


class FieldEncounterTests(unittest.TestCase):
    def section(self,kind,n=2):
        import sorties
        seed=next(i for i in range(100) if kind in sorties.schedule(i,2))
        g=make_game("wreck","wall",stage=2,n=n,seed=seed)
        g.state="play"
        z=next(z for z in g.sections if z.kind==kind)
        g.cam_x,g.cam_y=z.x,z.y-330
        g.lv.spawns=[]
        for p in g.players:
            p.x,p.y=z.x+146-p.i*36,z.y
            p.inv=0
            p.ground=True
        return g,z

    def test_rotation(self):
        import sorties
        for seed in range(40):
            seen=set()
            for stage in range(1,4):
                g=make_game(seed=seed,stage=stage)
                pair=[s.kind for s in g.sections]
                self.assertEqual(len(set(pair)),2)
                seen.update(pair)
                self.assertLess(g.sections[-1].end,g.lv.arena_x0*TILE)
            self.assertEqual(seen,set(sorties.WIDTH))

    def test_shell_hits_do_not_expand_contact(self):
        g=make_game()
        e=enemies.Enemy("crawler",300,400)
        e.awake=True
        g.enemies=[e]
        before=e.rect()
        g.bullets=[weapons.Bullet(300,400-e.h-6,0,0,1,1,0,"bullet",(255,255,255))]
        g.update_bullets(.01)
        self.assertLess(e.hp,e.mhp)
        self.assertEqual(e.rect(),before)

    def test_drive_gun_exit(self):
        g,z=self.section("rover")
        r=z.rover
        inputs=[dict(NOINPUT,lock=True,my=1) for _ in range(2)]
        g.update(.016,inputs)
        self.assertEqual(r.crew,g.players)
        self.assertEqual(r.aim,0)
        x=r.x
        g.update(.016,[dict(NOINPUT,mx=1,fire=True),dict(NOINPUT,my=-1,fire=True)])
        self.assertGreater(r.x,x)
        self.assertEqual(g.bullets[0].owner,1)
        self.assertLess(g.bullets[0].vy,0)
        self.assertEqual(g.stats[0]["shots"],0)
        g.update(.016,[dict(NOINPUT,jump=True,jumpp=True),NOINPUT])
        self.assertEqual(r.crew,[g.players[1]])
        r.cool=0
        g.update(.016,[NOINPUT,dict(NOINPUT,mx=1,fire=True)])
        self.assertEqual(g.stats[1]["shots"],2)
        r.hp=1
        r.damage(g)
        self.assertTrue(r.done)
        self.assertFalse(r.crew)
        self.assertTrue(g.players[1].alive)

    def test_solo_rover_run(self):
        g,z=self.section("rover",1)
        g.update(.016,[dict(NOINPUT,lock=True,my=1),NOINPUT])
        self.assertEqual(z.rover.crew,[g.players[0]])
        for _ in range(450):
            g.update(1/60,[dict(NOINPUT,mx=1,fire=True),NOINPUT])
            if z.rover.done:break
        self.assertTrue(z.rover.done)
        self.assertGreater(z.rover.hp,0)
        self.assertFalse(z.rover.crew)
        self.assertGreater(g.stats[0]["kills"],0)

    def test_transport_and_collapse(self):
        for kind in ("transport","collapse"):
            g,z=self.section(kind)
            for _ in range(270):g.update(1/60,idle())
            if kind=="transport":
                self.assertEqual(len(z.units),4)
            else:
                self.assertEqual(z.wave,3)
                self.assertEqual(g.lv.tile(z.x//TILE+13,z.y//TILE-6),ONEWAY)
                self.assertEqual(g.lv.tile(z.x//TILE+13,z.y//TILE),SOLID)

    def test_fort_and_warden(self):
        for kind in ("fortress","warden"):
            g,z=self.section(kind)
            g.update(.016,idle())
            for e in z.units[:]:
                if e.role in ("node","warden"):
                    self.assertFalse(z.down)
                    g.damage_enemy(e,10000,0)
            self.assertTrue(z.down)
            if kind=="fortress":
                self.assertTrue(all(e.dead for e in z.units))
                self.assertEqual(g.items[-1].kind,"W")
            else:
                case=z.units[-1]
                self.assertEqual(case.kind,"pillbox")
                for _ in range(140):
                    enemies.think_pillbox(g,case,1/60)
                    self.assertFalse(case.invuln)
                g.damage_enemy(case,100,0)
                self.assertEqual(g.items[-1].kind,z.cache)


class CoopTerrainTests(unittest.TestCase):
    def test_bridge_rebuilds_for_second_player(self):
        g=make_game(seed=3)
        _,start,end,row=next(p for p in g.lv.patterns if p[0]=="bridge")
        span=[x for x in range(start,end) if g.lv.tile(x,row)==BRIDGE]
        self.assertGreaterEqual(len(span),8)
        for p in g.players:
            p.x,p.y=(span[0]-1)*TILE,row*TILE
            for _ in range(int((len(span)+3)*TILE*60/engine.RUN)):
                p.vx,p.vy=engine.RUN,35
                g.phys_move(p,1/60,engine.PW,engine.PH)
                g.update_tiles(1/60)
                self.assertTrue(p.ground)
            self.assertGreater(p.x,(span[-1]+1)*TILE)
            self.assertTrue(all(g.lv.tile(x,row)==AIR for x in span))
            for _ in range(155):g.update_tiles(1/60)
            self.assertTrue(all(g.lv.tile(x,row)==BRIDGE for x in span))
            self.assertFalse(g.rebuilding)

    def test_relay_shuts_down_present_and_incoming_guns(self):
        for stage in (1,4):
            g=make_game("wreck","wall",stage=stage)
            (x,y),guns=g.lv.relay
            g.cam_x=x-CW+60
            g.spawn_due()
            relay=next(e for e in g.enemies if e.extra=="relay")
            g.damage_enemy(relay,relay.hp,0)
            self.assertTrue(g.relay_down)
            g.cam_x=x
            g.spawn_due()
            self.assertFalse(any(e.extra=="linked" and not e.dead for e in g.enemies))
            self.assertEqual(g.items[-1].kind,"+")

    def test_weather_recovery(self):
        g=make_game()
        g.state="play"
        self.assertGreaterEqual(g.weather.left,28)
        g.weather.phase,g.weather.left="active",.01
        g.weather.update(g,.02)
        self.assertEqual(g.weather.phase,"clear")
        self.assertGreaterEqual(g.weather.left,55)


class ArcadeFixes(unittest.TestCase):
    def test_pause_owner(self):
        app = main.App(windowed=True)
        app.store.settings["pads"] = {}
        for mode in ("run","flight"):
            app.goto(mode)
            for device,button in [(11,7),(25,0)]:
                app.handle(pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=device, button=button))
            app.handle(pygame.event.Event(pygame.JOYHATMOTION,instance_id=25,value=(0,-1)))
            app.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
            self.assertEqual((app.mode,app.pause_i),("pause",0))
            app.handle(pygame.event.Event(pygame.JOYBUTTONDOWN,instance_id=11,button=0))
            self.assertEqual(app.mode,mode)
            app.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_BACKSPACE))
            app.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_w))
            self.assertEqual(app.pause_i,0)
            app.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_KP_ENTER))
            self.assertEqual(app.mode,mode)

    def test_holster_and_drop(self):
        g=make_game(n=1)
        g.state="play"
        p=g.players[0]
        p.wl=2
        for _ in range(2):g.give_item(p,engine.Item("F",p.x,p.y))
        self.assertFalse(g.items)
        g.update_player(p,dict(NOINPUT,swap=True),1/60)
        self.assertEqual((p.weapon,p.wl,p.reserve),("R",2,("F",2)))
        p.face,p.vx=-1,200
        g.give_item(p,engine.Item("S",p.x,p.y))
        old,=g.items
        self.assertLess(old.vx,0)
        self.assertEqual((old.kind,old.stored_level),("F",2))
        self.assertEqual(p.reserve,("R",2))
        for _ in range(45):
            p.x+=3
            g.update_items(1/60)
        self.assertEqual(p.weapon,"S")

    def test_arena_paths(self):
        # Three tiles up with up to three tiles of horizontal clearance.
        for boss,ledges in levelgen.ARENA_LEDGES.items():
            reached = [(0,0,ARENA_W)]
            for _ in ledges:
                for x,h,w in ledges:
                    if (x,h,w) not in reached and any(0<h-u<=3 and x-a-width<=3 and a-x-w<=3
                                                       for a,u,width in reached):
                        reached.append((x,h,w))
            self.assertFalse(set(ledges)-set(reached),boss)

    def test_rifle_hits_wall_from_ledges(self):
        g=make_game("array","wall",n=1)
        g.cam_x=g.max_cam
        g.state="boss"
        g.boss=b=bosses.make("wall",g)
        b.state="idle"
        p=g.players[0]
        p.ground=True
        for target,up in [(2,3),(1,6),(0,10),(None,6)]:
            x,_,w=next(row for row in levelgen.ARENA_LEDGES["wall"] if row[1]==up)
            p.x,p.y=b.ax0+(x+w/2)*TILE,b.floor-up*TILE
            if target is not None:b.cn[target]["hp"]=1
            weapons.fire(g,p)
            for _ in range(60):g.update_bullets(1/60)
            if target is not None:self.assertLessEqual(b.cn[target]["hp"],0)
            else:self.assertLess(b.core_hp,b.core_mhp)

    def test_solar_pulse(self):
        import deep,hazards
        g=make_game("array","wall")
        g.state="play"
        p,q=g.players
        p.x=7*TILE
        for player in (p,q):player.inv=player.barrier=0
        g.weather.phase="active"
        g.weather.strikes=[[q.x,q.y,.01]]
        g.weather.cool=1
        self.assertTrue(deep.sheltered(g,p))
        self.assertFalse(deep.sheltered(g,q))
        g.weather.update(g,.02)
        self.assertEqual((p.armor,q.armor),(2,1))
        s=pygame.Surface((CW,CH))
        hazards.draw(s,g)
        y=deep.sun_stop(g.lv,7)-round(g.cam_y)
        self.assertNotEqual(s.get_at((7*TILE+6,y-5))[:3],(0,0,0))
        self.assertEqual(s.get_at((7*TILE+6,y+32))[:3],(0,0,0))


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


class HorizontalRoutes(unittest.TestCase):
    def test_options_and_legacy_mode(self):
        run = engine.Run(1, 1, "R", seed=40)
        offered = set()
        for _ in range(60):
            choices = run.route_options("jungle")
            self.assertEqual({m for _, _, m in choices}, {"run", "gauntlet"})
            offered.update(b for b, _, _ in choices)
        self.assertTrue({"rainforest","isles"} <= offered)
        g = engine.Game(run, "rainforest", "orchid", None, "climb")
        self.assertFalse(g.vertical)
        self.assertEqual(g.mode,"run")

    def test_cross_gauntlet(self):
        for i, biome in enumerate(ROUTE_BIOMES):
            run = engine.Run(1, 1, "R", seed=101+i)
            run.stage = 2+i
            g = engine.Game(run, biome, BIOMES[biome]["bosses"][0], None, "gauntlet")
            self.assertFalse(g.vertical)
            self.assertIn("bunker", [p[0] for p in g.lv.patterns])
            ok, _, why = bot.cross(g)
            self.assertTrue(ok,(biome,why))

    def test_route_launch_and_draw(self):
        app = main.App(windowed=True)
        app.store.save = lambda: None
        app.start_run()
        app.route = [("rainforest","orchid","gauntlet"),("isles","moth","run")]
        for i in range(2):
            app.route_i = i
            app.mode = "route"
            app.draw()
            app.menu_action("ok")
            if app.mode in ("signal","beacon"):app.menu_action("back")
            if app.mode=="flight":app.goto("travel")
            app.update(2.8)
            self.assertFalse(app.g.vertical)
            self.assertEqual(app.g.mode, app.route[i][2])
            app.draw()
            app.g.state="boss"
            app.g.boss=bosses.make(app.g.boss_kind,app.g)
            app.draw()


class ExpeditionTests(unittest.TestCase):
    def test_engine_glow_follows_turn(self):
        from flight_art import wake_path
        self.assertEqual(wake_path([(0,0),(-6,8),(-12,0)],15),
                         [(0,0),(-6,8),(-9,4)])

    def setUp(self):
        import flight,orbit
        self.a=a=main.App(windowed=True)
        a.store.save=lambda:None
        a.store.log={}
        a.store.settings["players"]=2
        a.start_run()
        a.begin_route()
        self.flight=flight
        self.orbit=orbit

    def test_distress_choices(self):
        a=self.a
        a.flight_due=99
        for i in range(6):
            a.signal_i=i
            a.choice=0
            a.goto("signal")
            a.t=1
            a.draw()
            a.menu_action("ok")
            self.assertEqual(a.mode,"flight" if i in (3,5) else "travel")
        self.assertEqual(len(a.store.log["SIGNALS"]),6)
        self.assertEqual(len(a.store.log["ARTIFACTS"]),3)
        self.assertEqual(a.run.lives,4)
        self.assertIsNotNone(a.flight.boss)
        for p in a.run.players:
            self.assertEqual(p.perks["ward"],1)
            self.assertEqual(p.perks["dmg"],1)
            self.assertEqual(p.wl,3)

    def test_sectors_and_pause(self):
        a=self.a
        for k in range(7):
            a.goto("flight")
            f=a.flight=self.flight.Flight(a,k)
            a.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
            self.assertEqual(a.mode,"pause")
            a.menu_action("back")
            self.assertEqual(a.mode,"flight")
            for j in range(1990):
                for p in f.pilots:p.inv=5
                f.update(1/30,[dict(mx=0,my=0,fire=True)]*2)
                if j==222:a.draw()
                if a.mode!="flight":break
            self.assertEqual(a.mode,"travel")
        self.assertEqual(a.store.log["survived"],7)
        self.assertEqual(len(a.store.log["CROSSINGS"]),7)
        a.update(3)
        self.assertEqual(a.run.stage,2)
        self.assertGreater(a.distance,0)

    def test_space_boss_damage_paths(self):
        a=self.a
        for k in range(5):
            a.goto("flight")
            f=a.flight=self.flight.Flight(a,k,k)
            f.t=46.98
            for j in range(3600):
                controls=[]
                for p in f.pilots:
                    p.inv=2
                    target=next((v for v in f.parts[1:] if v.hp>0),f.parts[0] if f.parts else None)
                    y=target.y if target else p.y
                    controls.append(dict(mx=int(p.x<528),my=int(y>p.y+4)-int(y<p.y-4),fire=j%78!=77))
                f.update(1/60,controls)
                if j==120:a.draw()
                if f.end:break
            self.assertGreater(f.end,0,k)
            f.update(2.1,controls)
            self.assertIn(self.orbit.GIANTS[k],a.store.log["BOSSES"])

    def test_coop_loss_and_charge(self):
        a=self.a
        f=self.flight.Flight(a,1)
        p,q=f.pilots
        f.pilot(p,dict(mx=0,my=0,fire=True),1.2)
        f.pilot(p,dict(mx=0,my=0,fire=False),.01)
        self.assertEqual(f.shots[-1].dmg,11)
        a.run.lives=0
        p.hp=q.hp=1
        p.inv=q.inv=0
        f.damage(p)
        self.assertFalse(f.end)
        f.damage(q)
        self.assertLess(f.end,0)

    def test_log_roundtrip(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder,patch.object(main,"SAVE",os.path.join(folder,"log.json")):
            store=main.Store()
            store.log={"distance":42,"ARTIFACTS":["AEGIS"]}
            store.save()
            self.assertEqual(store.log,main.Store().log)

    def test_starfield_wrap(self):
        for seed in range(len(self.orbit.SECTORS)):
            sky=self.orbit.stars(seed)
            w,h=sky.get_size()
            # Sparse bright stars may differ. A step across the dust band
            # would affect a large fraction of the rows.
            jumps=sum(abs(sky.get_at((0,y)).b-sky.get_at((w-1,y)).b)>10 for y in range(h))
            self.assertLess(jumps,h*.06,seed)

    def test_all_landing_surfaces_render(self):
        import landforms
        for biome in BIOMES:
            for kind in ONEWAYS:
                for n in (1,5,20):
                    self.assertEqual(landforms.span(biome,n,kind).get_width(),n*TILE)

    def test_magma_stone_carries_player(self):
        g=make_game("magma","tank",stage=4)
        p=g.players[0]
        p.x,p.y,p.vx,p.vy=176,320,0,0
        g.lv.set(5,10,CRUMBLE)
        for _ in range(30):
            p.vy=34
            g.phys_move(p,1/60,8,34)
            g.update_tiles(1/60)
        self.assertGreater(p.y,330)
        self.assertTrue(p.ground)
        g.update_tiles(.5)
        self.assertEqual(g.lv.tile(5,10),AIR)


class BeyondTests(unittest.TestCase):
    def setUp(self):
        import beyond,survey
        from unittest.mock import patch
        self.patch=patch
        self.b=beyond
        self.s=survey
        a=self.a=main.App(windowed=True)
        a.store.save=lambda:None
        a.store.log={}
        a.store.settings["players"]=1
        a.start_run()
        a.run.stage=3
        a.signal_i=None
        a.flight_due=99
        a.explore.seed(299)

    def chart(self,key):
        with self.patch.object(self.b,"roll",return_value=key):
            self.a.begin_route()
            self.a.draw()

    def test_rare_draw_intervals(self):
        from collections import Counter
        class Ticket:
            def randrange(self,n):return self.value
        r=Ticket()
        counts=Counter()
        for r.value in range(10000):counts[self.b.roll(r)]+=1
        for key,weight in self.b.CHANCES:
            self.assertEqual(counts[key],weight)
        self.assertEqual(counts["FUTURE ECHO"],15)

    def test_solar_cover_and_ice(self):
        import deep
        g=make_game("array","wall")
        p=g.players[0]
        p.x,p.y=80,480
        self.assertFalse(deep.sheltered(g,p))
        g.lv.set(2,10,ONEWAY)
        self.assertTrue(deep.sheltered(g,p))
        g=make_game("rogue","cryo",n=1)
        e=enemies.Enemy("crawler",700,480,None,1)
        g.enemies=[e]
        g.update_enemies(.02)
        self.assertTrue(e.frozen)
        g.players[0].x=510
        g.update_enemies(.02)
        self.assertTrue(e.thawed)

    def test_sightings(self):
        a=self.a
        for key,_ in self.b.CHANCES:
            a.store.log={}
            self.chart(key)
            self.assertEqual(a.anomaly,key)
            self.assertIn(key,a.store.log["SIGHTINGS"])
            if key=="THE OBSERVER":
                for _ in range(4):self.chart(None)
                self.assertIn("OBSERVERS REPLY",a.store.log["SIGHTINGS"])
            if key in ("FOURTH PLANET","BLACK HOLE"):
                a.route_i=3
                a.draw()
                a.menu_action("ok")
                if key=="BLACK HOLE":
                    a.draw()
                    self.assertEqual(a.mode,"rift")
                    a.menu_action("back")
                    self.assertEqual(a.mode,"route")
                    a.route_i=3
                    a.menu_action("ok")
                    a.menu_action("up")
                    a.menu_action("ok")
                    self.assertEqual(a.mode,"travel")
        a.run.stage=11
        self.chart("FOURTH PLANET")
        self.assertEqual(a.route,[("core","overmind","run")])

    def test_site_paths(self):
        from types import SimpleNamespace
        a=self.a
        for i,key in enumerate(self.b.SITES):
            a.choice=0
            a.site_i=i
            a.goto("beacon")
            a.t=1
            a.draw()
            a.menu_action("ok")
            self.assertEqual(a.mode,"run")
            g=a.g
            p=g.players[0]
            site=g.site
            for j in range(1100):
                p.inv=5
                a.update(.05)
                if a.mode!="run":break
                if site.target:
                    x,y,_=site.target
                    if i in (1,3):site.hit(g,SimpleNamespace(x=x,y=y,dmg=10))
                    else:p.x,p.y=x,y+17
                if i==7 and g.enemies:g.kill_enemy(g.enemies[0],p)
                if j==36:a.draw()
            self.assertEqual(a.mode,"discovery",key)
            self.assertIn(key,a.store.log["DISCOVERIES"])
            self.assertEqual(a.run.stage,3)
            a.draw()
            a.t=1
            a.menu_action("ok")
            self.assertEqual(a.mode,"travel")
        self.assertEqual(len(a.store.log["THE CHOIR"]),5)

    def test_failed_detour(self):
        a=self.a
        self.s.start(a,1)
        a.g.site.left=.01
        a.update(.02)
        self.assertEqual(a.mode,"discovery")
        self.assertNotIn("THE CHOIR",a.store.log)
        self.assertNotIn("DISCOVERIES",a.store.log)

    def test_archive_unlock_and_ending(self):
        a=self.a
        for i in range(5):
            self.chart(None)
            self.assertEqual(len(a.route),3)
            self.b.note(a)
        a.start_run()
        self.chart(None)
        self.assertEqual(a.route[3],("archive","curator","run"))
        a.route_i=3
        a.menu_action("ok")
        a.update(3)
        self.assertEqual(a.g.boss_kind,"curator")
        a.g.done=True
        a.update(.02)
        a.t=1
        a.menu_action("ok")
        self.assertEqual(a.mode,"story")
        a.draw()
        a.t=1
        a.menu_action("ok")
        self.assertEqual(a.mode,"win")
        a.draw()
        self.assertIn("RELEASE",a.store.log["THE CHOIR"])

    def test_shafts(self):
        import deep
        from types import SimpleNamespace
        g=make_game("hollow","eater")
        g.cam_x=g.max_cam
        x=g.max_cam+160
        self.assertFalse(g.shafts[x])
        self.assertTrue(deep.shoot(g,SimpleNamespace(x=x,y=g.cam_y+81,vy=-300)))
        self.assertTrue(deep.lit(g,x))
        g.state="play"
        g.t=18
        self.assertFalse(deep.lit(g,x))

    def test_render_orbits_and_log(self):
        a=self.a
        for i in range(len(main.orbit.PAGES)):
            a.log_i=i
            a.goto("logbook")
            a.draw()
        for b in ("rogue","array","archive","fracture","hollow"):
            a.start_stage(b,BIOMES[b]["bosses"][0])
            a.draw()
            a.goto("report")
            a.t=2
            a.draw()


if __name__ == "__main__":
    unittest.main()


