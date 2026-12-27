"""Input-driven checks for remote operations and their field integration."""
import math
import random
import unittest
from unittest.mock import Mock
import pygame
import game as G
import main
import render
import remote_ops as ops


class RemoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        cls.r=render.Renderer("assets/font.ttf")

    def setUp(self):
        random.seed(137)
        self.screen=pygame.Surface((960,540))

    def test_catalog(self):
        self.assertEqual(len(G.LESSONS),54)
        self.assertNotIn(ops.RARE,G.PUZZLES)
        a=main.App.__new__(main.App)
        a.lesson=a.training_i=a.t=0
        a.mode="academy"
        a.sfx=a.pad=Mock()
        a.r=self.r
        a.nav_academy("up")
        a.draw_academy(self.screen)
        a.nav_academy("ok")
        for k in ops.ROMS:
            self.assertEqual(G.LESSONS[a.lesson],k)
            a.draw_academy(self.screen)
            a.nav_academy("ok")
            self.assertEqual(a.practice.terminal.board.kind,k)
            a.draw_academy(self.screen)
            a.leave_practice()
            a.nav_academy("down")

    def test_cartridges(self):
        # Simulate the last approach to each goal through the live Academy input path.
        for k in ops.ROMS:
            for level in (1,3,6):
                with self.subTest(kind=k,level=level):
                    a=G.Academy(k,level,lambda *args:None)
                    b=a.terminal.board
                    a.update(.01,dict(fp=["r"]))
                    for i in range(7):
                        a.update(.02,dict(mx=1,my=-1,fp=["d"] if i==1 else []))
                    self.r.draw_mini(self.screen,a.terminal,1)
                    self.assertFalse(b.wait)
                    if k=="bombing":
                        b.targets=b.targets[:1]
                        b.shots=[[b.targets[0][0],110,140]]
                    elif k=="botrun":
                        b.x=b.finish
                    elif k=="lander":
                        b.x,b.y,b.angle,b.vy=b.pad,123.99,0,3
                    elif k=="torpedo":
                        b.targets=[[81+b.scroll,65]]
                        b.shots=[[79,65]]
                    elif k=="intercept":
                        b.targets=[]
                        b.hp=1
                        b.shots=[[96+61*math.sin(b.time*1.3),25]]
                    elif k=="dig":
                        b.targets=[]
                        b.y=1
                        b.last=(0,0)
                    elif k=="defense":
                        b.count=3
                        b.threats=[[90,90,.5]]
                        b.shots=[[90,64,.4]]
                    elif k=="crane":
                        b.count=1+b.rank
                        b.shots=[[140+25*math.sin(b.time*1.6),106]]
                    elif k=="breaker":
                        b.shots=[[96,18]]
                        b.vy=-100
                    elif k=="tunnel":
                        b.scroll=999.8
                        b.y=72+28*math.sin(1028*.024)+12*math.sin(1028*.044+b.seed)
                    elif k=="dock":
                        b.angle=b.phase+b.time*(.42+b.rank*.14)
                        b.x,b.y=115+32*math.sin(b.angle),68-32*math.cos(b.angle)
                    elif k=="tank":
                        b.targets=[]
                        b.x,b.y=171,15
                    elif k=="salvor":
                        b.targets=[(96,72)]
                        b.x,b.y=96,72
                    elif k=="cart":
                        b.scroll=b.track[-1][0]+6
                    elif k=="serpent":
                        b.body=[(11,9),(10,9)]
                        b.clock=0
                        b.food=(12,9)
                        b.next=(1,0)
                    elif k=="cable":
                        b.scroll=b.targets[-1][0]+32
                    a.update(.02,dict(my=-1) if k=="dig" else dict(fp=["u"]) if k=="botrun" else {})
                    for _ in range(22):a.update(.05,{})
                    self.assertTrue(a.terminal.done)
                    self.assertIsNone(a.player.hack)

    def test_bombing_run(self):
        for level in (1,3,6):
            a=G.Academy("bombing",level,lambda *args:None)
            a.update(.01,dict(fp=["u"]))
            b=a.terminal.board
            for _ in range(1800):
                flight=math.sqrt(2*(107-b.y)/158)
                impact=b.x+flight*(42+10*b.rank+b.wind)
                tap=any(abs(x+8*math.sin(b.time+flight+x)*b.rank/2-impact)<2 for x,_ in b.targets)
                a.update(.02,dict(fp=["r"] if tap else [],my=1))
                if a.terminal.done:break
            self.assertTrue(a.terminal.done)

    def test_retry_resume(self):
        g=G.Game(1,seed=43)
        p=g.players[0]
        o=G.OBJ_CLASS["lander"](g,p.x,p.y)
        o.interact(p,True,True,.01)
        b=o.board
        o.feed(p,dict(fp=["d"]),.01)
        o.feed(p,{},.05)
        old=b.y
        o.cancel()
        o.update(.1)
        o.interact(p,True,True,.01)
        self.assertIs(b,o.board)
        self.assertEqual(b.y,old)
        for _ in range(120):
            o.feed(p,{},.05)
            o.update(.05)
            if b.wait:break
        self.assertTrue(b.wait and o.pen_t)
        for _ in range(26):o.update(.05)
        self.assertFalse(b.ready)
        self.assertTrue(o.usable() is False and p.hack is o)

    def test_vintage(self):
        g=G.Game(2,seed=14)
        p=g.players[0]
        g.phase="play"
        p.pod=0
        old_points=list(g.objective_points())
        o=g.vintage=G.VintageObj(g,p.x,p.y,"vintage")
        self.assertEqual(old_points,list(g.objective_points()))
        self.assertIs(g.interact_target(p),o)
        o.interact(p,True,True,.01)
        self.r.draw(self.screen,g,1)
        b=o.board
        o.feed(p,dict(fp=["r"]),.01)
        for _ in range(900):
            tap=False
            mx=0
            if b.targets:
                x,y,c=b.targets[0]
                mx=int(x>b.x+2)-int(x<b.x-2)
                tap=c!=b.phase
            o.feed(p,dict(mx=mx,fp=["u"] if tap else []),.03)
            o.update(.03)
            if o.done:break
        self.assertTrue(o.done)
        self.assertTrue(g.salvage.ammo)
        self.assertEqual(g.salvage.timers["drone"],90)
        self.assertEqual(g.salvage.timers["shield"],30)
        self.assertEqual(g.ex_state,"locked")
        self.assertNotIn(o,g.objs)


class ScrollingSceneryTests(unittest.TestCase):
    def test_scrolled_off_platforms_leave_the_screen(self):
        screen = ops.Screen((192, 144))
        screen.fill((255, 0, 0), (-40, 0, 70, 10))
        self.assertEqual(screen.get_at((29, 5))[:3], (255, 0, 0))
        self.assertEqual(screen.get_at((30, 5))[:3], (0, 0, 0))
        screen.fill((0, 255, 0), (-90, 20, 70, 10))
        self.assertEqual(screen.get_at((0, 25))[:3], (0, 0, 0))
