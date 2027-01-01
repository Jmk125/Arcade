"""Red Collar radio portraits at the flight crew's native 96px resolution."""
from functools import lru_cache
import pygame as pg
from portraits import flight_frame

D=pg.draw
INK=(13,12,32)
WHITE=(255,252,231)
RUBY=(242,40,65)
STEEL=(58,69,99)
SILVER=(118,145,178)
PINK=(255,110,139)
SIDES=(-1,1)


@lru_cache(None)
def portrait(k,talk):
    s=pg.Surface((96,96))
    accent=(RUBY,(183,117,254),(255,144,37),(255,100,179))[k]
    def oval(col,x,y,w,h):
        D.ellipse(s,col,(x-w,y-h,w*2+1,h*2+1))
    def side(d,c,*pts):
        D.polygon(s,c,[(48+d*x,y) for x,y in pts])
    def line(c,*pts,w=1):
        D.lines(s,c,False,pts,w)
    def eye(x,y,iris,d,tilt=4):
        oval(INK,x,y,9,7)
        oval(WHITE,x,y,7,5)
        oval(INK,x-d,y,5,6)
        oval(iris,x-d,y+1,4,4)
        oval(INK,x-d,y-1,3,4)
        oval(WHITE,x-d-2,y-2,1,1)
        line(INK,(x-8*d,y-3+tilt),(x+7*d,y-4-tilt),(x+10*d,y-3-tilt),w=3)
    def nose(x,y,r):
        oval(INK,x,y,r,r-2)
        oval((55,51,70),x,y-2,r-2,r-5)
        oval((122,126,143),x-2,y-4,r//2,1)
        for d in SIDES:oval(INK,x+d*(r-4),y+1,2,2)
    def jaw(x,y,r):
        oval(INK,x,y,r,9 if talk else 4)
        if talk:
            oval((167,40,68),x,y+5,r-4,4)
            oval(PINK,x,y+6,r-6,2)
            line((149,40,70),(x,y+4),(x,y+6))

    s.fill((31,15,40))
    for y in range(0,96,4):s.fill((74,29,56),(0,y,96,2))
    for r in (36,43,50):D.circle(s,(119,39,63),(48,44),r,1)
    oval(INK,48,98,48,25)
    oval(STEEL,48,98,44,22)
    for d in SIDES:
        side(d,INK,(0,89),(33,68),(32,84),(16,95),(0,95))
        side(d,RUBY,(1,89),(30,72),(29,81),(6,95))
        side(d,accent,(20,89),(30,83),(27,89),(16,95))
        side(d,WHITE,(26,91),(33,86),(29,91),(22,95))

    if k in (0,2):
        # The brothers share their silhouette and brow. Rocket has a long black mask.
        husky=k==0
        coat,mid,lit,cheek,tip=((37,47,76),(73,94,124),(137,168,192),(197,222,238),WHITE) if husky else (
            (48,32,39),(145,73,37),(221,134,56),(248,169,77),(255,214,141))
        for d in SIDES:
            h=6 if husky else 2
            side(d,INK,(6,21),(28,h),(34,h+1),(35,37),(21,45))
            side(d,coat,(9,22),(29,h+2),(32,h+2),(33,35),(18,40))
            side(d,lit,(11,23),(29,h+3),(31,h+5),(29,32))
            side(d,(120,58,71),(14,25),(28,h+8),(29,30))
            side(d,(236,143,129),(18,25),(26,h+13),(25,27))
            side(d,tip,(20,27),(25,20),(24,27),(28,24),(26,33))
        oval(INK,48,45,33,33)
        oval(coat,48,44,31,31)
        oval(mid,48,43,29,29)
        oval(coat,48,33,23,18)
        for d in SIDES:
            side(d,INK,(28,38),(36,52),(32,51),(37,62),(30,61),(31,68),(10,80),(0,85),(0,50))
            side(d,cheek,(25,38),(33,50),(28,49),(34,60),(27,57),(28,66),(8,79),(0,81),(0,46))
            side(d,tip,(28,47),(22,56),(31,54),(18,66),(24,65),(7,77),(0,77),(0,46))
            side(d,mid,(0,16),(10,22),(6,21),(13,31),(0,41))
            if husky:
                side(d,tip,(0,29),(5,39),(14,30),(23,30),(28,39),(18,53),(0,61))
                side(d,coat,(3,41),(15,34),(25,35),(20,45),(9,49))
                side(d,cheek,(0,24),(3,39),(0,48))
            else:
                side(d,lit,(5,39),(12,26),(23,29),(28,38),(22,52),(10,53))
                side(d,coat,(5,41),(19,35),(24,38),(19,48),(7,53))
            side(d,tip,(10,33),(14,29),(21,29),(15,33))
            eye(48+14*d,43,(54,207,255) if husky else (255,152,36),d)
            side(d,mid,(24,47),(19,53),(26,50),(22,57),(14,54))
        oval(INK,48,70,15,14)
        oval(cheek if husky else STEEL,48,71,13,11)
        jaw(48,72,12)
        for d in SIDES:
            side(d,tip if husky else coat,(0,42),(6,48),(16,62),(0,67))
            x=48+d*8
            oval(mid if husky else INK,x,64,10,8)
            oval(tip if husky else (60,49,55),x,62,10,8)
            for u,v in ((4,-1),(6,2),(2,3)):oval(mid if husky else INK,x+d*u,62+v,1,1)
        nose(48,57 if husky else 60,9)
    elif k==1:
        # Folded rose ears, a wrinkled blaze, heavy jowls and an underbite.
        dark,brown,tan,cream=(100,47,42),(172,83,44),(229,149,80),(255,223,172)
        for d in SIDES:
            side(d,INK,(6,24),(22,11),(39,19),(36,38),(16,41))
            side(d,brown,(7,24),(22,14),(37,20),(34,33),(16,41))
            side(d,dark,(24,18),(35,22),(34,31),(20,34))
        oval(INK,48,46,35,34)
        oval(tan,48,45,33,31)
        oval(cream,48,43,29,29)
        oval(brown,30,40,15,22)
        oval(tan,32,32,13,14)
        side(1,WHITE,(-5,16),(4,15),(10,37),(19,51),(-10,51),(-2,31))
        for y in (21,27):
            line(brown,(34,y+3),(43,y),(49,y+2),(54,y),(63,y+3),w=2)
            line(WHITE,(42,y+3),(48,y+5),(54,y+3))
        oval(INK,48,69,27,16)
        oval(cream,48,69,24,14)
        jaw(48,68,20)
        for d in SIDES:
            x=48+16*d
            oval(dark,x,44,11,10)
            eye(x,43,(255,171,60),d,2)
            line(brown,(x-8,50),(x,53),(x+7,50),w=2)
            oval(dark,x,61,17,13)
            oval(tan,x,60,16,12)
            oval(cream,x,58,14,10)
            oval(WHITE,x-d*4,57,9,8)
            for u,v in ((-4,3),(0,1),(3,4)):oval(brown,x+d*u,58+v,1,1)
            side(d,INK,(9,75),(14,63),(18,74))
            side(d,WHITE,(11,74),(14,67),(16,73))
        nose(48,51,12)
        line(tan,(39,79),(48,81),(57,79),w=2)
    else:
        # Champagne curls and a narrow, clipped face.
        dark,rose,pearl=(125,54,103),(215,120,158),(255,210,210)
        def curl(x,y,r):
            oval(dark,x,y,r,r)
            oval(rose,x,y-1,r-1,r-1)
            oval(pearl,x-1,y-2,r-2,r-3)
            oval(WHITE,x-2,y-3,r-4,r-5)
        for d in SIDES:
            for j in range(6):curl(48+d*(24+3*(j%2)),26+j*9,11)
            oval(INK,48+d*28,78,4,6)
            oval((255,197,62),48+d*28,78,3,5)
            oval(WHITE,47+d*28,76,1,2)
        oval(dark,48,45,24,33)
        oval(rose,48,47,22,31)
        oval(pearl,48,44,20,31)
        for d in SIDES:
            x=48+d*12
            eye(x,44,(82,233,209),d,2)
            side(d,INK,(16,42),(25,35),(20,44))
            side(d,dark,(5,36),(13,30),(20,33),(13,33))
            oval(rose,x+2*d,53,5,2)
        oval(dark,48,69,12,13)
        oval(pearl,48,69,10,11)
        jaw(48,70,10)
        oval(WHITE,48,56,7,13)
        for d in SIDES:oval(WHITE,48+d*6,62,8,6)
        nose(48,59,8)
        for x,y,r in ((29,24,11),(67,23,11),(38,18,13),(56,17,14),(48,23,10),(46,13,11)):
            curl(x,y,r)
        for d in SIDES:side(d,RUBY,(19,20),(19+10*d,14),(19+9*d,26))
        oval(INK,67,20,5,5)
        oval((255,201,61),67,20,4,4)
        oval(WHITE,66,19,2,2)
    s.fill((252,182,65),(44,89,9,5))
    return flight_frame(None,s,talk,accent)
