"""Articulated arena sprites. Local coordinates are two-pixel units."""
import math
from math import sin, cos, pi
from functools import lru_cache
import pygame as pg

INK=(11,7,27)
BONE=(255,228,170)
WHITE=(255,252,224)
FIRE=(255,101,43)
GOLD=(255,204,56)
CYAN=(65,251,244)
RED=(255,46,84)
LIME=(179,255,74)
STEEL=(89,108,145)
d=pg.draw


def shade(col,v):
    return tuple(min(255,int(k*v)) for k in col)


class Rig:
    def __init__(self,w,h,x,y):
        self.s=pg.Surface((w,h),pg.SRCALPHA)
        self.x,self.y=x,y

    def show(self,s,x,y,face=1,hit=False):
        img=self.s
        if face<0:
            img=pg.transform.flip(img,True,False)
        if hit:
            img.fill((115,105,110,0),special_flags=pg.BLEND_RGB_ADD)
        s.blit(pg.transform.scale(img,(img.get_width()*2,img.get_height()*2)),
               (round(x)-2*self.x,round(y)-2*self.y))

    def plate(self,c,*pts):
        d.polygon(self.s,c,pts)
        d.lines(self.s,INK,True,pts,2)
        d.lines(self.s,shade(c,1.55),False,pts[:3],1)

    def joint(self,c,x,y,r):
        d.circle(self.s,INK,(x,y),r+1)
        d.circle(self.s,shade(c,.49),(x,y),r)
        d.circle(self.s,c,(x,y-r*.18),max(1,int(.8*r)))
        d.line(self.s,shade(c,1.65),(x-.4*r,y-.6*r),(x+.18*r,y-.6*r),2)

    def eye(self,c,x,y,r):
        self.joint(c,x,y,r)
        d.ellipse(self.s,INK,(x-r*.24,y-r*.66,max(1,r*.5),r*1.3))
        d.circle(self.s,WHITE,(x-r*.32,y-r*.45),max(1,r//4))

    def limb(self,c,points,w):
        d.lines(self.s,INK,False,points,w+3)
        d.lines(self.s,shade(c,.54),False,points,w)
        d.lines(self.s,c,False,[(x,y-1) for x,y in points],max(1,w//2))
        for u,v in points[1:-1]:
            self.joint(c,u,v,w//2+1)


def worm_pose(root,age,floor):
    # Both collision and rendering sample this same spine.
    def smooth(u):
        u=max(0,min(1,u))
        return u*u*(3-2*u)
    rise=smooth(age/.38)
    retreat=smooth((age-1.77)/.56)
    flex=smooth((age-.25)/.46)*(1-retreat)
    phase=age*5.1+root*.017
    height=(346+flex*16*sin(phase*1.4))*rise*(1-retreat)-68
    count=max(1,math.ceil(height/18))
    return [(root+flex*48*(j/count)**2*sin(phase+j/count*1.48),
             floor-height*j/count) for j in range(count+1)]


@lru_cache(None)
def carapace(i,hot):
    a=Rig(50,20,25,10)
    c=(138,78,186) if i else (101,58,148)
    for side in (-1,1):
        u=25+side*14
        a.plate((194,148,201),(u,5),(u+side*9,13),(u+side*3,11),(u,15))
    a.plate(c,(5,4),(25,0),(44,4),(41,12),(25,18),(8,12))
    a.plate((61,32,107),(11,7),(25,10),(39,7),(34,13),(25,16),(16,13))
    d.lines(a.s,CYAN if hot else (255,104,178),False,[(18,8),(25,11),(32,8)],2)
    return a


@lru_cache(None)
def maw(opening,hot):
    a=Rig(66,65,33,32)
    c=(148,78,175)
    a.joint(c,33,32,23)
    for i in range(6):
        ang=i*pi/3-pi/2
        def pt(r,offset=0):
            return 33+r*cos(ang+offset),32+r*sin(ang+offset)
        a.plate(c,pt(15,-.46),pt(29,-.14),pt(23,.34),pt(14,.4))
        a.plate(BONE,pt(23,-.17),pt(31,.1),pt(23,.15),pt(20,0))
        a.eye(CYAN if hot else LIME,*pt(20),3)
    r=10+opening
    a.joint((162,24,79),33,32,r+2)
    d.circle(a.s,INK,(33,32),r)
    for i in range(12):
        ang=i*pi/6
        d.polygon(a.s,BONE,[pt(r+1,-.16),pt(r-4-i%2),pt(r+1,.16)])
    a.eye(CYAN if hot else FIRE,33,32,3+opening//2)
    return a


def worm(b,s,cx,cy,t):
    floor=b.floor-cy
    old=s.get_clip()
    s.set_clip(old.clip((0,0,s.get_width(),max(0,int(floor)))))
    for root,age,state in b.cols:
        if state=="up":
            spine=worm_pose(root,age,b.floor)
            for i,(x,y) in enumerate(spine[:-1] if spine[-1][1]<b.floor else []):
                carapace(i%2,b.exposed>0).show(s,x-cx,y-cy,hit=b.flash())
            x,y=spine[-1]
            maw(round(2+2*sin(9*age)),b.exposed>0).show(s,x-cx,y-cy,hit=b.flash())
        for i in range(14):
            u=(t*2.5+i*.23)%1
            x=root-cx+(-1)**i*(8+i*3+u*18)
            y=floor-4-u*(1-u)*(45 if state=="warn" else 115)
            d.rect(s,(189,115,130) if i%2 else (107,65,100),(x,y,8-i%5,7-i%4))
    s.set_clip(old)


def walker(b,s,cx,cy,t,scorpion=False):
    a=Rig(162,115,81,114)
    c=(196,88,38) if scorpion else (51,148,107)
    lit=CYAN if b.exposed else GOLD if scorpion else LIME
    step=t*(22 if b.state=="charge" else 9)
    y=87+round(2*sin(step))
    if b.state=="windup": y-=7
    if b.state=="stun": y+=7
    if scorpion and b.hidden:
        for i in range(14):
            a.joint((183,100,56),81+int(35*sin(i*3+t*6)),113-i%5,3)
        a.show(s,b.x-cx,b.floor-cy)
        return
    if scorpion:
        reach=b.tail if b.st<1.1 else max(0,(1.4-b.st)/.3)*b.tail
        u=48+89*reach
        pts=[(48+(u-48)*j/10-23*sin(j*pi/10),y-70*sin(j*pi/20)) for j in range(11)]
        if b.state=="strike" and .6<=b.st<1.1:
            pts += [(137,43),(137,66),(137,87),(137,104)]
        a.limb(c,pts,7)
        x,v=pts[-1]
        a.plate(BONE,(x-7,v-4),(x+5,v-6),(x+9,v+8),(x,v+3))
        a.eye(RED,x,v,4)
    for j in range(6):
        x=49+j*11
        u=x+(j-2)*6
        v=112-int(4*max(0,sin(step+j*pi)))
        a.limb(c,[(x,y+7),(u,y+1),(u+6,v-5),(u+4,v)],5)
        d.line(a.s,BONE,(u+5,v-5),(u+3,v),2)
    for i in range(5):
        x=40+i*12
        h=(12,18,21,19,16)[i]-(6 if scorpion else 0)
        a.plate(c,(x-5,y-5),(x+3,y-h),(x+16,y-h+3),(x+21,y+8),(x+10,y+17),(x-4,y+10))
        a.plate(shade(c,.56),(x,y+1),(x+10,y+5),(x+16,y+2),(x+10,y+14))
        a.plate(BONE,(x,y-h+7),(x-5,y-h-7),(x+9,y-h+2),(x+7,y-h+5))
        d.line(a.s,lit,(x+2,y-4),(x+9,y),2)
    a.plate(shade(c,.68),(91,y-12),(107,y-20),(123,y-11),(126,y+4),(114,y+13),(99,y+8))
    a.eye(lit,113,y-5,6)
    a.plate(c,(95,y-15),(109,y-23),(131,y-20),(116,y-12),(105,y-9))
    gap=round(3*sin(t*7)) if b.state!="spit" else 8
    for side in (-1,1):
        v=y+4+side*(6+gap)
        a.plate(BONE,(116,v),(133,v+side*6),(145,v-side*3),(139,v+side*10),(122,v+side*8))
    if scorpion:
        a.limb(c,[(91,y+9),(113,y+18),(132,y+14)],7)
        a.plate(c,(123,y+11),(139,y+5),(151,y+12),(135,y+11),(145,y+19),(127,y+20))
    else:
        a.plate((104,193,136),(104,y-14),(129,y-30),(134,y-44),(136,y-22),(118,y-10))
    a.show(s,b.x-cx,b.floor-cy,b.face,b.flash())


def bloom(b,s,cx,cy,t):
    a=Rig(114,128,57,57)
    color=(207,54,128)
    for i in range(5):
        a.limb((67,163,104),[(57+(i-2)*9+sin(j*.8+t*4+i)*6,64+j*8) for j in range(7)],3)
    for i in range(10):
        angle=i*pi/5+b.rot*.45
        def pt(radius,offset=0):
            return 57+radius*cos(angle+offset),57+radius*sin(angle+offset)
        r=44+int(3*sin(5*t+i))+(6 if b.cool<.75 else 0)
        a.plate(color,pt(13,-.4),pt(36,-.28),pt(r),pt(37,.24),pt(16,.32))
        a.plate((255,131,149),pt(20,-.11),pt(r-6),pt(26,.18),pt(16,.21))
        a.eye(LIME if b.next_spore==2 else GOLD,*pt(33),3)
    a.joint((55,162,101),57,57,25)
    a.eye(CYAN if b.exposed else GOLD,57,57,17)
    for i in range(8):
        angle=i*pi/4-b.rot
        a.plate(BONE,pt(22,-.14),pt(14),pt(22,.14))
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())


def moth(b,s,cx,cy,t):
    a=Rig(160,114,80,57)
    for j in (-1,1):
        flap=round(14*sin(t*10))
        def at(x,y): return 80+j*x,57+y
        for u in (1,-1):
            v=flap-36 if u<0 else 38-flap//2
            w=72 if u<0 else 53
            a.plate((47,83,174),at(5,0),at(w,v),at(w-5,v*.34),at(w-16,v*.28),at(w-20,0),at(7,12))
            for i in range(3):
                a.plate((73,197,230),at(9,i*3),at(w-9-i*12,v*(.82-i*.06)),at(w-12-i*12,v*.38))
            a.eye((255,95,157),*at(w-28,v*.42),7)
        a.limb((134,231,255),[at(3,-15),at(9,-28),at(21,-33)],2)
    for i in range(5):
        a.joint((123,192,249),80,80-i*6,5+i)
    a.joint((201,245,255),80,46,11)
    for i in (-5,5):
        a.eye(CYAN if b.exposed else RED,80+i,45,4)
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())

def colossus(b,s,cx,cy,t):
    a=Rig(200,205,100,204)
    rock=(94,56,72)
    heat=CYAN if b.exposed else GOLD
    a.plate((162,40,24),(43,202),(46,91),(96,23),(154,76),(158,204))
    for side in (-1,1):
        for j in range(6):
            u=100+side*(23+j*3)
            v=88+j*21
            a.plate(rock,(u-19,v),(u+9,v-8),(u+22,v+11),(u+15,v+26),(u-13,v+20))
            d.lines(a.s,FIRE,False,[(u+4,v),(u-6,v+10),(u,v+17)],3)
        x=100+side*41
        a.plate(rock,(x-23,77),(x+side*23,26),(x+27,80),(x,108))
        a.plate((199,69,38),(x-8,66),(x+side*17,37),(x+4,72))
    for j in range(4):
        v=110+22*j
        a.plate(rock,(74,v-6),(100,v),(128,v-6),(116,v+12),(100,v+18),(81,v+10))
        d.line(a.s,FIRE,(93,v+5),(106,v+5),3)
    a.eye(heat,100,109,14+round(sin(t*5)))
    a.plate(rock,(61,36),(84,13),(122,16),(135,37),(116,74),(81,71))
    for side in (-1,1):
        x=100+side*17
        a.plate(rock,(x-side*12,31),(x+side*19,5),(x+side*16,32),(x-side*12,45))
        d.line(a.s,heat,(x-side*10,48),(x+side*7,38),5)
    a.s.fill(INK,(83,55,34,13))
    for i in range(6):
        a.s.fill(heat,(86+i*5,57,3,6+int(b.mouth*6)))
    v=204+(b.fist_y()-b.floor)//2
    a.limb(rock,[(55,85),(21,70),(22,v)],22)
    a.joint(rock,22,v,20)
    if b.next_attack=="slam" and b.cool<1:
        a.eye(CYAN,22,v,10)
    for i in range(4):
        a.joint(FIRE,9+i*8,v+10,5)
    a.show(s,b.x-cx,b.floor-cy,hit=b.flash())


def cannon(a,x,y,aim,length,charge):
    u,v=cos(aim),sin(aim)
    a.joint(STEEL,x,y,14)
    a.eye(RED if charge else GOLD,x,y,9)
    for z,w,c in [(length,9,INK),(length-3,6,STEEL),(length-6,2,CYAN)]:
        d.line(a.s,c,(x+u*7,y+v*7),(x+u*z,y+v*z),w)
    a.joint(FIRE if charge else STEEL,x+u*length,y+v*length,4)


def tank(b,s,cx,cy,t):
    a=Rig(130,82,65,81)
    body=(111,78,156)
    for j in range(6):
        x=18+j*18
        a.limb(STEEL,[(x+6,49),(x,60),(x+6*sin(t*8+j),78)],6)
    a.plate(body,(12,45),(31,35),(98,35),(119,46),(110,65),(89,70),(26,68))
    for i in range(7):
        x=23+i*14
        a.plate(STEEL,(x-6,45),(x+5,43),(x+7,56),(x,65),(x-6,56))
        for y in (48,52,56):
            d.line(a.s,CYAN if b.exposed else FIRE if b.state=="fire" else INK,(x-3,y),(x+3,y),2)
    a.joint((207,59,94),65,31,19)
    cannon(a,65,31,b.aim,25,b.state=="fire")
    for side in (-1,1):
        u=65+side*28
        a.plate(body,(u-6,40),(u,19),(u+7,26),(u+10,40))
    a.show(s,b.x-cx,b.floor-cy,hit=b.flash())


def wall(b,s,cx,cy,t):
    a=Rig(94,235,47,234)
    a.s.fill(INK,(11,4,72,231))
    for i in range(10):
        v=6+23*i
        a.plate((61,73,110),(13,v),(79,v),(81,v+17),(73,v+22),(13,v+22))
        for j in range(3):
            a.s.fill((25,32,58),(19,v+4+j*5,54,3))
        for x in (16,75):
            a.s.fill(CYAN if b.open() else GOLD,(x,v+6,3,10))
    if b.open():
        a.joint((170,48,99),47,114,25)
        a.eye(CYAN if b.exposed else RED,47,114,14+round(2*sin(t*7)))
    for c in b.cn:
        if b.open() and c is b.cn[1]:continue
        v=234+(c['y']-b.floor)/2
        if c['hp']<=0:
            a.joint((58,34,59),47,v,14)
            for j in range(4):
                a.s.fill(FIRE,(39+j*4,v-6-(t*22+7*j)%21,2,4))
        else:
            a.joint(WHITE if c['hurt'] else (144,77,174),47,v,18)
            cannon(a,47,v,c['aim'],21,c['cool']<.48)
    a.show(s,b.x-cx,b.floor-cy,hit=b.flash())


def tentacle(s,x,floor,height,t,color):
    a=Rig(44,height//2+3,22,height//2+2)
    for i in range(0,height//2,9):
        u=22+int(3*sin(t*5+i*.1))
        v=height//2-i
        a.joint(color,u,v,16-i//22)
        a.joint(BONE,u-4,v,4)
    a.show(s,x,floor)


def leviathan(b,s,cx,cy,t):
    for u,age,state in b.slam:
        if state=="up":
            tentacle(s,u-cx,b.floor-cy,280,t,(28,155,151))
    a=Rig(210,128,105,64)
    blue=(28,119,155)
    for i in reversed(range(6)):
        x=139+i*11
        v=64+int(12*sin(t*4+i*.9))
        a.joint(blue,x,v,21-2*i)
    for side in (-1,1):
        for i in range(4):
            x=86+i*16
            a.plate((33,172,171),(x,64),(x+18,64+side*54),(x+20,64+side*22))
    a.plate(blue,(56,49),(85,23),(122,22),(152,46),(145,83),(101,103),(62,94))
    for j in range(3):
        x=115+j*10
        d.lines(a.s,INK,False,[(x,42),(x+6,64),(x,82)],6)
        d.lines(a.s,CYAN,False,[(x,42),(x+6,64),(x,82)],2)
    a.limb(blue,[(91,42),(75,14),(49,11),(39,30)],3)
    a.joint(CYAN,39,30,6)
    a.eye(CYAN if b.exposed else GOLD,84,48,10)
    gap=9+int(b.mouth*34)
    a.plate(INK,(54,60),(104,65),(99,78),(60,65+gap))
    a.plate(blue,(51,65+gap),(100,72),(98,86),(66,77+gap))
    for j in range(6):
        x=57+7*j
        v=65+gap*(1-j/6)
        a.plate(BONE,(x,60+j),(x+6,60+j),(x+4,70+j))
        a.plate(BONE,(x,v+4),(x+4,v-4),(x+6,v+4))
    a.show(s,b.x-cx,b.y-cy,hit=b.flash())
