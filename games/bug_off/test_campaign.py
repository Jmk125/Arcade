import math
import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import pygame
import main
import render
import campaign
import train_chase
import titan
import nightgate
import game as G
from test_operations import visit


class Campaign(unittest.TestCase):
    def setUp(self):
        self.g=G.Game(1,seed=15)
        self.p=visit(self.g,"OCEANIC")
        self.g.rocks.clear()

    def test_hunt_retreats(self):
        g=G.Game(2,seed=47)
        g.plan=dict(planet="VERDANT",missions=["hunt"],god=False,secret=False)
        g.next_planet()
        g.phase="play"
        g.secrets.target=g.secrets.key=None
        o=g.objs[0]
        p,bot=g.players
        bot.cpu=True
        p.pod=bot.pod=0
        for _ in range(3):
            p.x,p.y=o.targets()[0]
            o.interact(p,True,True,2)
        e=o.beast
        for fraction in (.68,.34):
            g.dmg_enemy(e,99999)
            o.update(.05)
            self.assertEqual(o.task,"track")
            self.assertNotIn(e,g.enemies)
            bot.x,bot.y=o.dens[-1]
            self.assertTrue(all(math.dist(q,o.dens[-1])>500 for q in o.dens[:-1]))
            o.update(.05)
            self.assertEqual(o.task,"track")
            for _ in range(len(o.trail)):
                p.x,p.y=o.points()[0]
                o.update(.05)
                if o.task=="boss":break
            self.assertIn(e,g.enemies)
            self.assertAlmostEqual(e.hp,e.mhp*fraction)
        g.dmg_enemy(e,99999)
        o.update(.05)
        self.assertTrue(o.done)

    def test_expeditions(self):
        pygame.font.init()
        r=render.Renderer("assets/font.ttf")
        s=pygame.Surface((960,540))
        g,p=self.g,self.p
        for k in campaign.MISSIONS:
            if k in ("train","titan","portal"):continue    # tested on their own below
            with self.subTest(kind=k):
                g.enemies.clear()
                g.ex_state="locked"
                o=G.OBJ_CLASS[k](g,1200,1300)
                g.objs=[o]
                phases=set()
                for i in range(400):
                    p.x,p.y=(o.points() or [o.start])[0]
                    if (o.task,o.step) not in phases:
                        r.draw(s,g,i*.25)
                        phases.add((o.task,o.step))
                    if o.targets():
                        self.assertIs(g.interact_target(p),o)
                        o.interact(p,True,True,.25)
                    for e in o.parts:
                        if not e.dead:g.dmg_enemy(e,99999)
                    if o.task in ("impact","fuse"):p.x+=300
                    o.update(.25)
                    if o.done:break
                self.assertTrue(o.done,(o.task,o.step))
                self.assertEqual(g.ex_state,"ready")
                self.assertEqual(g.changes[-1][0],k)
                r.draw(s,g,1)

    def test_train_intercept(self):
        pygame.font.init()
        r=render.Renderer("assets/font.ttf")
        s=pygame.Surface((960,540))
        g,p=self.g,self.p
        g.phase,p.pod,g.ex_state="play",0,"locked"
        g.enemies.clear()
        # This fixture replaces the generated mission, so discard its random
        # encounter too. A Silent ambush can otherwise start after the heist.
        g.secrets.key = g.secrets.target = None
        o=G.OBJ_CLASS["train"](g,1200,1300)
        g.objs=[o]
        p.x,p.y=o.x,o.y
        self.assertIs(g.interact_target(p),o)
        o.interact(p,False,True,.05)
        chase=g.dive
        for _ in range(int(train_chase.INTRO/.05)+2):
            g.update(.05,[{}])
            r.draw(s,g,g.t)
        self.assertEqual(chase.phase,"chase")
        for i,spots in enumerate(chase.spots):
            self.assertEqual(chase.car,i)
            for spot in spots:
                while spot[2]>0:
                    self.assertTrue(chase.strike([spot[0],spot[1]]))
        for _ in range(90):
            g.update(.05,[{}])
        self.assertEqual(chase.phase,"loot")
        r.draw(s,g,g.t)
        chase.bikes[0].x,chase.bikes[0].y=train_chase.CARS[train_chase.CARGO][1]+100,train_chase.TRACK-100
        g.update(.05,[dict(actp=True)])
        for _ in range(40):
            g.update(.05,[{}])
        self.assertIsNone(g.dive)
        self.assertIsNone(p.ride)
        self.assertTrue(o.done)
        self.assertEqual(g.ex_state,"ready")

    def test_titan(self):
        pygame.font.init()
        r=render.Renderer("assets/font.ttf")
        s=pygame.Surface((960,540))
        g,p=self.g,self.p
        g.phase,p.pod,g.ex_state="play",0,"locked"
        g.enemies.clear()
        o=G.OBJ_CLASS["titan"](g,1200,1300)
        g.objs=[o]
        for step in range(3):
            p.x,p.y=o.targets()[0]
            self.assertIs(g.interact_target(p),o)
            o.interact(p,True,False,2)
            r.draw(s,g,step)
        self.assertEqual(o.phase,"rise")
        o.update(titan.RISE)
        p.x,p.y=o.targets()[0]
        o.interact(p,False,True,.05)
        self.assertIs(p.ride,o)
        for i in range(2000):
            if o.done: break
            for e in o.swarm: g.dmg_enemy(e,99999)
            g.update(.05,[dict(mx=1,fx=1)])
            if i%20==0: r.draw(s,g,g.t)
        self.assertTrue(o.done)
        self.assertIsNone(p.ride)
        self.assertEqual(g.ex_state,"ready")
        r.draw(s,g,1)

    def test_dark_between(self):
        pygame.font.init()
        r=render.Renderer("assets/font.ttf")
        s=pygame.Surface((960,540))
        g,p=self.g,self.p
        g.phase,p.pod,g.ex_state="play",0,"locked"
        g.enemies.clear()
        o=G.OBJ_CLASS["portal"](g,1200,1300)
        g.objs=[o]
        for i in range(nightgate.RELICS):
            p.x,p.y=o.relics[i]
            self.assertIs(g.interact_target(p),o)
            o.interact(p,False,True,.05)
            self.assertEqual(p.carry.kind,"relic")
            r.draw(s,g,i)
            p.x,p.y=o.x,o.y
            o.interact(p,False,True,.05)
            self.assertIsNone(p.carry)
        self.assertEqual(o.phase,"opening")
        o.update(nightgate.OPENING)
        self.assertEqual(o.phase,"enter")
        o.interact(p,False,True,.05)
        realm=g.dive
        me=realm.souls[0]
        stalk=nightgate.Thing("stalker",me.x,me.y+55,3)     # behind you, inside the foot glow
        realm.things.append(stalk)
        for _ in range(20):
            g.update(.05,[{}])
        self.assertLess(p.hp,p.mhp)
        realm.things.clear()
        p.hp=p.mhp
        for i in range(3):
            me.x,me.y=nightgate.BEACONS[i]
            me.inv=9
            for _ in range(75):
                g.update(.05,[dict(act=True)])
            self.assertTrue(realm.lit[i])
            r.draw(s,g,i)
        for _ in range(80):
            me.inv=9
            g.update(.05,[{}])
        self.assertEqual(realm.phase,"mask")
        r.draw(s,g,1)
        me.aim=-1.57
        realm.king.x,realm.king.y=me.x,me.y-150
        while realm.phase=="mask":
            self.assertTrue(realm.strike([realm.king.x,realm.king.y]))
        self.assertEqual(realm.phase,"court")
        r.draw(s,g,2)
        while realm.phase=="court":
            self.assertTrue(realm.strike(list(realm.masks[realm.real])))
        self.assertEqual(realm.phase,"night")
        while realm.phase=="night":
            i=realm.spent.index(False)
            realm.king.x,realm.king.y=nightgate.BEACONS[i]
            realm.king.t,realm.king.state=0,"stalk"
            me.x,me.y,me.inv=nightgate.BEACONS[i][0],nightgate.BEACONS[i][1]+60,9
            g.update(.05,[{}])
            self.assertEqual(realm.king.state,"stunned")
            r.draw(s,g,3)
            left=realm.king.hp
            while realm.phase=="night" and realm.king.state=="stunned":
                realm.strike([realm.king.x,realm.king.y])
            self.assertLess(realm.king.hp,left)
        for _ in range(70):
            g.update(.05,[{}])
        self.assertEqual(realm.phase,"run")
        r.draw(s,g,4)
        me.x,me.y=nightgate.ENTRY
        for _ in range(40):
            g.update(.05,[{}])
        self.assertIsNone(g.dive)
        self.assertTrue(o.done or g.secrets.waiting)
        r.draw(s,g,5)

    def test_revisit(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(main,"SAVE",str(Path(folder)/"save.json")):
            store=main.Store()
            g=G.Game(1,seed=45,history=store.worlds,save_world=store.save)
            visit(g,"OCEANIC")
            o=G.OBJ_CLASS["bridge"](g,900,1000)
            g.objs=[o]
            p=g.players[0]
            p.x,p.y=790,1000
            campaign.block(g,p,(780,1000))
            self.assertEqual(p.x,780)
            o.phase="finale"
            o.finish()
            p.x=790
            campaign.block(g,p,(780,1000))
            self.assertEqual(p.x,790)
            again=G.Game(1,seed=8,history=main.Store().worlds)
            visit(again,"OCEANIC")
            self.assertEqual(again.pname,g.pname)
            self.assertEqual(again.changes[0][0],"bridge")
            self.assertAlmostEqual(again.changes[0][1]/again.W,900/g.W)

    def test_archive_retry(self):
        import lab
        self.assertEqual(len(lab.BANK),100)
        for q in lab.BANK:
            self.assertEqual(len(set(q["choices"])),4)
            self.assertIn(q["answer"],q["choices"])
        for category in lab.CATEGORIES[1:]:
            a=G.Academy("archive",1,lambda *args:None,category)
            b=a.terminal.board
            self.assertEqual(b.subject,category)
            correct=b.choices.index(b.answer)
            question=b.prompt
            a.update(.01,{"fp":["ulrd"[(correct+1)%4]]})
            self.assertEqual(b.prompt,question)
            self.assertFalse(b.solved)
            a.update(.01,{"fp":["ulrd"[correct]]})
            self.assertTrue(b.solved)

    def test_rover_route(self):
        g=self.g
        start=(410,520)
        g.gorges=[(1050,1450)]
        path=campaign.route(g,start)
        self.assertGreater(len(path),25)
        self.assertGreater(math.dist(path[-1],start),1800)
        self.assertTrue(all(abs(x-1050)>=148 or abs(y-1450)>=320 for x,y in path))

    def test_defense_survives_revisit(self):
        g=self.g
        self.p.x,self.p.y=900,1000
        g.enemies.clear()
        g.world["sites"]=[["reactor",900/g.W,1000/g.H]]
        campaign.setup(g)
        e=g.add_enemy("brute",990,1090,None)
        old=e.hp
        campaign.update(g,.1)
        self.assertLess(e.hp,old)
        self.assertTrue(g.tracers)
