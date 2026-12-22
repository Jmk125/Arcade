import math
import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import pygame
import main
import render
import campaign
import game as G
from test_operations import visit


class Campaign(unittest.TestCase):
    def setUp(self):
        self.g=G.Game(1,seed=15)
        self.p=visit(self.g,"OCEANIC")
        self.g.rocks.clear()

    def test_expeditions(self):
        pygame.font.init()
        r=render.Renderer("assets/font.ttf")
        s=pygame.Surface((960,540))
        g,p=self.g,self.p
        for k in campaign.MISSIONS:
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
