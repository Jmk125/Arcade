import unittest
from unittest.mock import patch
import pygame as pg
import game as G
import core_art
import render


class RadioAndCameraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.font.init()
        cls.r = render.Renderer("assets/font.ttf")
        cls.screen = pg.Surface((960,540))

    def test_radio_controls(self):
        g = G.Game(2,seed=26)
        g.phase="play"
        p,q=g.players
        p.pod=q.pod=0
        g.secrets.key=None
        g.objs=[]
        for player,kind in zip(g.players,("atom","dna")):
            obj=G.OBJ_CLASS[kind](g,player.x,player.y)
            g.objs.append(obj)
            obj.interact(player,True,True,0)
        original=p.hack.board
        p.queue=[["laser",20,20]]
        g.update(.016,[{"wpnp":True},{}])
        self.assertTrue(p.hack.radio)
        self.assertFalse(q.hack.radio)
        self.assertIs(p.hack.board,original)
        self.assertEqual(p.weapon,"blaster")
        g.update(.016,[{},{"wpnp":True}])
        self.assertTrue(q.hack.radio)
        g.banner("ALARM TRIGGERED!")
        self.r.draw(self.screen,g,1)
        g.update(.016,[{"wpnp":True},{}])
        self.assertFalse(p.hack.radio)
        self.assertTrue(q.hack.radio)
        obj=q.hack
        obj.cancel()
        self.assertFalse(obj.radio)

    def test_every_tip_fits(self):
        for kind in (*G.LESSONS,"vintage"):
            lines=self.r.wrap(G.lesson_info(kind)[1].upper(),31)
            self.assertTrue(0<len(lines)<=3,kind)
            for line in lines:
                self.assertLess(self.r.fonts.get(12).size(line)[0],400,kind)

    def test_camera_ignores_cpu_arrival(self):
        g=G.Game(2,cpu=True,seed=26)
        o=G.CoreObj(g,*g.start)
        o.stage="ready"
        for p in g.players:
            p.x,p.y=g.start
        o.update(.05)
        a,b=o.walkers.values()
        x,y=next(pt for pt in o.floor if 7<pt[0]<16 and 2<pt[1]<8 and (pt[0]-1,pt[1]) in o.floor)
        a.cell=a.target=(x,y)
        b.cell=(x-1,y)
        b.target=a.cell
        scale=pg.transform.scale
        with patch.object(pg.transform,"scale",wraps=scale) as draw:
            for _ in range(6):
                core_art.cave(self.r,self.screen,o,1)
                view=draw.call_args.args[0]
                self.assertEqual(view.get_offset(),(40+x*40-240,70+y*40-135))
                b.move(o.floor,0,0,.05)
        self.assertEqual(a.cell,b.cell)
