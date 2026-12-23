"""A lit geode chamber and its buried sentinel."""
import math
import random
import pygame as pg
from core_art import INK, GOLD, WHITE, ICE

D = pg.draw
RED = (255,72,86)
VIOLET = (154,93,235)
SHELL = (69,48,104)


def geode(g):
    s = pg.Surface((960,540))
    rng = random.Random(g.seed)
    s.fill(INK)
    tint = g.theme["glow"]
    for i in range(20):
        col = tuple(17+int(c*(.06+i*.006)) for c in tint)
        D.rect(s,col,(30+i*14,56+i*8,900-28*i,449-16*i),border_radius=54)
    for _ in range(650):
        x,y = rng.randrange(60,900),rng.randrange(79,485)
        s.fill((39,37,56),(x,y,rng.randrange(2,9),3))
    for radius in (94,102,188,195,288,295):
        D.circle(s,(53,58,80),(480,200),radius,2)
    for i in range(34):
        a = i*math.tau/34
        D.line(s,(63,56,80),(480+104*math.cos(a),200+104*math.sin(a)),
               (480+185*math.cos(a),200+185*math.sin(a)),3)
    for x,y in ([(x,y) for x in range(14,965,29) for y in (49,514)] +
                [(x,y) for x in (23,938) for y in range(61,530,32)]):
        if y==514 and abs(x-480)<60:continue
        D.circle(s,INK,(x,y),32)
        D.circle(s,SHELL,(x,y),24)
        D.circle(s,(42,34,67),(x-4,y+6),21)
        if rng.random()<.56:
            h = rng.randrange(20,57)
            D.polygon(s,tint,[(x-12,y+9),(x+7,y-h),(x+10,y+13)])
            D.polygon(s,WHITE,[(x-9,y+7),(x+7,y-h),(x,y-4)])
            D.polygon(s,VIOLET,[(x+2,y+10),(x+7,y-h),(x+10,y+13)])
    D.arc(s,ICE,(439,452,82,78),0,math.pi,4)
    return s


def beast(s,b):
    x,y = round(b.x),round(b.y)
    t = b.t
    scale = max(.01,min(1,t/.95,1-b.death))
    hot = RED if b.hp<b.max_hp/2 else GOLD
    D.ellipse(s,INK,(x-115,y-45,230,121))
    for sign in (-1,1):
        def plate(col,*pts):
            poly = [(x+round(sign*u*scale),y+round(v*scale)) for u,v in pts]
            D.polygon(s,col,poly)
        for j in range(3):
            a = 51+23*j
            v = 12*math.sin(t*3+j)
            plate(INK,(26,-30+j*15),(a+42,-98+35*j+v),(a+80,-35+55*j),(a+49,10+55*j),(a+55,-32+55*j),(20,36))
            plate(SHELL,(28,-26+j*15),(a+42,-90+35*j+v),(a+73,-34+55*j),(a+36,-62+38*j),(32,25))
            plate(VIOLET,(36,-26+j*15),(a+42,-90+35*j+v),(a+35,-65+38*j))
            plate(hot,(a+57,-12+55*j),(a+68,-22+55*j),(a+52,3+55*j))
        plate(INK,(0,-59),(78,-93),(69,8),(29,71),(0,61))
        plate(SHELL,(0,-50),(71,-82),(59,8),(25,57),(0,44))
        plate(VIOLET,(8,-37),(71,-82),(55,-37),(24,-22))
        plate((213,182,255),(8,-37),(71,-82),(45,-54))
        plate(INK,(25,7),(74,-9),(64,55),(10,88),(37,44))
        plate(WHITE,(46,24),(65,10),(56,52),(15,81),(43,44))
        plate((142,110,190),(46,24),(44,47),(15,81),(37,44))
        for j in range(3):
            u = 39+7*j
            v = -12+13*j
            plate(hot,(u-7,v),(u+10,v-7),(u+1,v+5))
    for rad,col in [(37,INK),(31,hot),(24,(243,86,59)),(17,WHITE),(12,INK),(6,hot)]:
        D.circle(s,WHITE if b.flash and rad==31 else col,(x,y),round(rad*scale))
    if b.death:
        for i in range(38):
            a = i*2.4
            u = b.death*(95+i%7*21)
            D.circle(s,(GOLD,WHITE,VIOLET)[i%3],(x+u*math.cos(a),y+u*math.sin(a)),max(1,round(11*(1-b.death))))


def chamber(r,s,o,t):
    b = o.guardian
    if not hasattr(b,"background"):b.background = geode(o.g)
    s.blit(b.background,(0,0))
    for x,y,start in b.rifts:
        D.circle(s,RED,(x,y),60,3)
        D.circle(s,GOLD,(x,y),round(60*(b.t-start)),3)
        D.line(s,RED,(x-11,y),(x+11,y),3)
        D.line(s,RED,(x,y-11),(x,y+11),3)
    beast(s,b)
    for q in b.shots:D.circle(s,q.col,(q.x,q.y),q.r+1)
    for x,y,_,_ in b.orbs:
        for rad,col in [(11,INK),(9,RED),(5,GOLD),(3,WHITE)]:D.circle(s,col,(x,y),rad)
    f = r.fonts.text
    for p in o.crew:
        if not p.alive:continue
        x,y = b.pos[p.i]
        face = round(math.atan2(p.face[0],-p.face[1])*4/math.pi)%8
        img = r.player_sprite(p.i,face,t*7,p.flash>0,p.suit)
        s.blit(img,img.get_rect(center=(x,y)))
        s.fill(INK,(x-23,y-31,46,8))
        s.fill(p.COLORS[p.i],(x-21,y-29,int(42*p.hp/p.mhp),4))
        f(s,p.name,9,WHITE,(x,y+24),"mc")
    s.fill(INK,(0,0,960,54))
    f(s,"THE GEODE WARDEN",16,GOLD,(480,17),"mc")
    s.fill(SHELL,(190,34,580,10))
    s.fill(RED,(190,34,int(580*b.hp/b.max_hp),10))
    s.fill(INK,(0,505,960,35))
    msg = "ACTION AT SOUTH GATE  /  RETREAT" if b.hp else "CORE RELEASED"
    f(s,msg,10,ICE,(480,523),"mc")
    if b.t<1.45:
        s.fill(INK,(290,303,380,52))
        f(s,"SEISMIC CONTACT",18,GOLD,(480,329),"mc")
