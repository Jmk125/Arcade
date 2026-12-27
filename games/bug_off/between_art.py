"""Carved stone, shrine lights and creatures of the Dark Between."""
import math
import random
from functools import lru_cache
import pygame as pg
import nightgate as N

d = pg.draw
INK = (9, 7, 23)
SHADE = (48, 36, 73)
STONE = (100, 86, 136)
EDGE = (161, 146, 185)
IVORY = (246, 228, 201)
BRASS = (191, 123, 64)
GOLD = (255, 212, 117)
VIOLET = (169, 95, 255)
ICE = (211, 195, 255)
RED = (248, 64, 92)


def diamond(s, x, y, w, h, color, width=0):
    d.polygon(s, color, [(x,y-h),(x+w,y),(x,y+h),(x-w,y)], width)


def sigil(s, x, y, i, color):
    diamond(s,x,y,6,9,color,2)
    for side in (-1,1):
        if i == 0:
            d.line(s,color,(x+side*5,y),(x+side*10,y-7),2)
        elif i == 1:
            d.line(s,color,(x+side*6,y),(x+side*10,y+7),2)
        else:
            d.line(s,color,(x+side*10,y-5),(x+side*10,y+5),2)
    d.rect(s,color,(x-1,y-2,3,5))


@lru_cache(maxsize=1)
def floor():
    rng = random.Random(31)
    s = pg.Surface((N.W, N.H))
    s.fill((28,22,48))
    # Bevelled paving, chipped corners and a branching seam of amethyst.
    for row,y in enumerate(range(0,N.H,48)):
        for x in range(-44*(row%2),N.W,88):
            value = rng.randrange(-8,9)
            c = (74+value,67+value,99+value)
            cut = rng.choice((4,5,6,12))
            pts = [(x+2,y+cut),(x+cut,y+2),(x+81,y+2),(x+86,y+8),
                   (x+86,y+42),(x+80,y+46),(x+8,y+46),(x+2,y+40)]
            d.polygon(s,c,pts)
            d.lines(s,(102,93,131),False,pts[:3],2)
            d.lines(s,(49,42,75),False,pts[3:],3)
            for _ in range(9):
                d.rect(s,rng.choice(((58,51,84),(92,83,117))),
                       (x+rng.randint(9,74),y+rng.randint(6,38),rng.randint(2,7),2))
            if rng.random()<.32:
                u = x+rng.randrange(22,60)
                d.lines(s,(30,24,51),False,[(u,y),(u+8,y+13),(u-4,y+18),(u+5,y+31)],2)
    for _ in range(70):
        x,y = rng.randrange(N.W),rng.randrange(N.H)
        for j in range(rng.randrange(5,15)):
            u,v = x+rng.randrange(-28,29),y+rng.randrange(6,25)
            d.line(s,INK,(x,y),(u,v),rng.randrange(4,10))
            d.line(s,(109,61,165) if j%4 else (165,95,218),(x,y),(u,v),2)
            x,y=u,v
    for i,(x,y) in enumerate((*N.BEACONS,N.ENTRY,(900,650))):
        scale = 2 if i==4 else 1
        for radius in (110,94,68):
            a,b = radius*scale,round(radius*.75*scale)
            rect = (x-a,y-b,2*a,2*b)
            d.ellipse(s,INK,rect,9)
            d.ellipse(s,(114,87,116),rect,4)
        for j in range(24):
            a = j*math.tau/24
            u,v = x+scale*101*math.cos(a),y+scale*76*math.sin(a)
            if j%3:
                diamond(s,u,v,4,4,BRASS)
            else:
                diamond(s,u,v,14,15,INK)
                sigil(s,u,v,i%3,(157,126,168))
    for _ in range(100):
        x,y = rng.randrange(20,N.W-20),rng.randrange(20,N.H-20)
        if any(math.dist((x,y),pt)<130 for pt in N.BEACONS):
            continue
        for j in range(rng.randrange(2,6)):
            u,v = x+rng.randrange(-18,19),y+rng.randrange(-13,14)
            diamond(s,u,v,8,5,INK)
            diamond(s,u-1,v-2,6,4,STONE)
        if rng.random()<.32:
            d.rect(s,INK,(x-10,y-10,20,18),0,6)
            d.rect(s,EDGE,(x-8,y-9,16,14),0,5)
            for side in (-1,1):
                d.rect(s,INK,(x+side*4-2,y-4,5,5))
            for j in (-4,0,4):
                d.rect(s,EDGE,(x+j,y+4,3,5))
    # Fractured boundary wall with illuminated niches.
    for y in range(0,N.H,80):
        for x in (14,N.W-14):
            d.rect(s,INK,(x-14,y,28,80))
            d.rect(s,STONE,(x-10,y+3,20,72))
            diamond(s,x,y+40,10,20,SHADE)
            diamond(s,x,y+40,5,10,VIOLET)
    for y in (10,N.H-12):
        for x in range(28,N.W-28,72):
            d.rect(s,INK,(x,y-10,72,22))
            d.rect(s,STONE,(x+3,y-7,66,15))
            d.rect(s,EDGE,(x+3,y-7,66,3))
    # Fallen arcades frame the former processional aisles.
    for u in (122, 488, 1312, 1678):
        for v in range(156,N.H,236):
            if any(math.dist((u,v),pt)<172 for pt in (*N.BEACONS,N.ENTRY)):
                continue
            d.ellipse(s,INK,(u-31,v-8,75,25))
            for j in range(rng.randrange(2,6)):
                a,b = u+rng.randint(-3,3),v-j*16
                d.rect(s,INK,(a-21,b-22,42,25),0,4)
                d.rect(s,STONE,(a-18,b-20,36,17))
                d.rect(s,SHADE,(a+6,b-20,12,17))
                d.rect(s,EDGE,(a-15,b-20,4,15))
                d.rect(s,BRASS,(a-19,b-6,38,3))
            diamond(s,a,b-21,22,10,INK)
            diamond(s,a,b-21,18,7,EDGE)
            diamond(s,a,b-21,11,4,SHADE)
            d.line(s,INK,(a,b-21),(a+11,b-12),3)
    return s


@lru_cache(maxsize=16)
def halo(radius, color):
    s = pg.Surface((2*radius,2*radius))
    for i in range(16,0,-1):
        d.circle(s,tuple(round(c*(1-i/17)**2) for c in color),(radius,radius),radius*i//16)
    return s


def glow(s,x,y,r,c):
    s.blit(halo(r,c),(x-r,y-r),special_flags=pg.BLEND_RGB_ADD)


def altar(s,x,y,i,live,spent):
    d.ellipse(s,INK,(x-44,y-10,88,32))
    for j in range(3):
        w = 39-j*7
        v = y+8-j*7
        d.rect(s,INK,(x-w,v-6,w*2,13))
        d.rect(s,STONE,(x-w+3,v-5,w*2-6,6))
        d.rect(s,BRASS,(x-w+5,v-5,w*2-10,2))
    for side in (-1,1):
        reach = (32,40,29)[i]
        height = (65,49,75)[i]
        pts = [(x+side*u,y-v) for u,v in ((10,5),(10,30),(reach,height),(reach-5,24),(22,7))]
        d.polygon(s,INK,pts)
        d.lines(s,BRASS,False,pts[1:4],4)
        d.line(s,GOLD,pts[1],pts[2],2)
        diamond(s,x+side*21,y-28,3,6,VIOLET if live else STONE)
    diamond(s,x,y-22,20,28,INK)
    diamond(s,x,y-22,16,24,STONE)
    diamond(s,x,y-22,14,20,SHADE)
    sigil(s,x,y-22,i,STONE if spent else ICE if live else GOLD)


def spark(s,x,y,t):
    y += round(3*math.sin(t*4))
    glow(s,x,y,34,(96,44,155))
    diamond(s,x,y,9,13,VIOLET)
    diamond(s,x,y,4,8,(248,240,255))


def fire(s,x,y,t):
    glow(s,x,y,62,(119,45,193))
    for j,col in enumerate(((108,52,212),VIOLET,ICE,(255,250,255))):
        w = 17-j*4
        wave = round(5*math.sin(t*6+j))
        d.polygon(s,col,[(x,y+13),(x-w,y+1),(x-w+3,y-16),(x-4,y-8),
                         (x+wave,y-40+j*9),(x+w,y-10),(x+w,y+4)])
    for j in range(9):
        f=(t*.72+j*.13)%1
        d.rect(s,ICE if j%2 else VIOLET,(x+18*math.sin(j*5+t*3),y-9-49*f,3,3))


def bone(s,a,b,col,width):
    d.line(s,INK,a,b,width+4)
    d.line(s,col,a,b,width)
    d.line(s,IVORY,a,b,1)


def stalker(s,x,y,t,flash):
    shell = (255,255,255) if flash else EDGE
    d.ellipse(s,INK,(x-27,y+17,54,15))
    for side in (-1,1):
        step = round(5*math.sin(t*8)*side)
        for u,v,b,c in ((18,6+step,25,27+step),(26,-21+step,36,4-step)):
            joint=(x+side*u,y+v)
            bone(s,(x,y-10),joint,shell,6)
            bone(s,joint,(x+side*b,y+c),shell,4)
            diamond(s,*joint,5,7,INK)
            diamond(s,*joint,3,4,RED)
            d.polygon(s,IVORY,[(x+side*(b-2),y+c),(x+side*(b+3),y+c),(x+side*(b-4),y+c+8)])
    diamond(s,x,y-3,18,26,INK)
    for side in (-1,1):
        for j in range(4):
            u,v = 15-j*2,y-15+7*j
            d.lines(s,shell,False,[(x+side*4,v),(x+side*u,v-3),(x+side*(u-4),v+4)],3)
        d.polygon(s,INK,[(x,y-16),(x+side*20,y-45),(x+side*7,y-38)])
    diamond(s,x,y-3,4,10,RED)
    diamond(s,x,y-4,2,5,GOLD)
    d.polygon(s,INK,[(x-13,y-38),(x,y-47),(x+13,y-38),(x+9,y-21),(x,y-13),(x-9,y-21)])
    for side in (-1,1):
        d.polygon(s,IVORY if side<0 or flash else shell,
                  [(x,y-44),(x+side*10,y-37),(x+side*9,y-33),(x,y-36)])
        d.lines(s,shell,False,[(x+side*10,y-31),(x+side*6,y-24),(x+side*3,y-19)],3)


def hand(s,x,y,t,flash):
    for i in range(5):
        a = -.25+i*.91
        flex = math.sin(t*10+i*1.6)
        u,v=x+math.cos(a)*17,y+math.sin(a)*13-8+flex*4
        b,c=x+math.cos(a)*29,y+math.sin(a)*20+flex*4
        bone(s,(x,y),(u,v),EDGE,6)
        bone(s,(u,v),(b,c),IVORY if flash else STONE,4)
        d.circle(s,INK,(u,v),4)
        d.circle(s,IVORY,(u,v),2)
        d.polygon(s,IVORY,[(b-3,c),(b+3,c),(b-4*math.cos(a),c+8)])
    diamond(s,x,y-4,18,21,INK)
    diamond(s,x,y-4,14,17,IVORY if flash else EDGE)
    diamond(s,x,y-4,13,9,INK)
    d.circle(s,RED,(x,y-4),6)
    d.rect(s,INK,(x-1,y-9,3,10))
    d.circle(s,IVORY,(x-2,y-6),2)


def mimic(s,x,y,t,flash):
    gape = 8+round(3*math.sin(8*t))
    for side in (-1,1):
        for j in range(3):
            v=y-20+j*14+math.sin(t*12+j)*5
            u=x+side*(26+j*6)
            bone(s,(x,y-6),(u,v),RED,5)
            bone(s,(u,v),(x+side*(35+j*5),y+j*13),STONE,3)
            diamond(s,u,v,4,6,BRASS)
    d.ellipse(s,INK,(x-23,y-32,46,52))
    d.ellipse(s,IVORY if flash else (156,52,85),(x-20,y-29,40,46))
    d.ellipse(s,INK,(x-17,y-4-gape,34,2*gape+5))
    for side in (-1,1):
        for j in range(-2,3):
            u = x+j*6
            v = y-2+side*(gape-abs(j))
            d.polygon(s,IVORY,[(u-3,v),(u+3,v),(u,v-side*(7-j%2*3))])
        diamond(s,x+side*9,y-21,6,4,INK)
        diamond(s,x+side*9,y-21,3,2,GOLD)


def mask(s,x,y,t,size=1.,flash=False,tendrils=True):
    def at(u,v):
        return round(x+u*size),round(y+v*size)

    def facet(points,color):
        d.polygon(s,color,[at(u*side,v) for u,v in points])

    if tendrils:
        for i in range(-4,5):
            last=at(i*9,22)
            for j in range(1,10):
                u=i*(9+j)+math.sin(t*3+i+j*.6)*j*1.55
                v=22+j*(14-abs(i)*.9)
                point=at(u,v)
                width=16-j
                d.line(s,INK,last,point,width+5)
                d.line(s,SHADE,last,point,width)
                d.line(s,STONE,last,point,2)
                d.circle(s,INK,point,width//2)
                d.circle(s,VIOLET if j%3==0 else STONE,point,max(1,width//4))
                last=point
    for side in (-1,1):
        base = (255,255,255) if flash else IVORY if side<0 else (195,167,179)
        facet([(0,-55),(46,-52),(63,-24),(44,38),(0,79)],INK)
        # Gilded crown split down the centre.
        facet([(8,-41),(48,-89),(41,-113),(67,-82),(56,-42),(72,-58),(57,-15)],INK)
        facet([(19,-46),(52,-81),(47,-102),(62,-81),(50,-42),(65,-50),(52,-24)],BRASS)
        facet([(24,-46),(52,-81),(47,-102),(58,-81),(38,-42)],GOLD)
        facet([(0,-51),(40,-46),(53,-26),(35,31),(0,68)],base)
        facet([(0,-51),(42,-46),(53,-26),(36,-31),(0,-18)],BRASS)
        facet([(0,-47),(39,-43),(26,-34),(0,-23)],GOLD)
        facet([(7,-17),(42,-27),(34,7),(17,26)],INK)
        facet([(43,-12),(34,14),(11,43),(38,25)],STONE)
        facet([(4,13),(16,32),(33,19),(18,46),(1,66)],INK)
        for j in range(3):
            u=5+7*j
            facet([(u,29-j),(u+5,26-j),(u+1,52-6*j)],base)
        facet([(0,-10),(10,23),(0,17)],STONE)
        facet([(0,-43),(13,-68),(0,-86)],GOLD)
    diamond(s,x,y-41*size,17*size,23*size,INK)
    diamond(s,x,y-41*size,11*size,16*size,VIOLET)
    diamond(s,x,y-41*size,4*size,10*size,ICE)


def lantern(s,x,y,t):
    glow(s,x,y,33,(178,123,48))
    d.rect(s,INK,(x-5,y-15,10,12),2,4)
    d.rect(s,INK,(x-10,y-9,20,20),0,4)
    d.rect(s,BRASS,(x-8,y-7,16,16))
    d.rect(s,GOLD,(x-6,y-5,12,11))
    d.rect(s,IVORY,(x-3,y-4,6,8))
    d.rect(s,INK,(x-9,y+5,18,2))
    d.circle(s,GOLD,(x,y),int(16+2*math.sin(t*5)),1)


def dust(s,cx,cy,t):
    for j in range(124):
        x = (j*761)%N.W - cx + 11*math.sin(j+t*.6)
        y = (j*277-t*(6+j%7))%N.H - cy
        if 0<x<960 and 0<y<540:
            f = (1+math.sin(t*1.9+j))*.5
            d.rect(s,(int(33+80*f),int(24+45*f),int(61+99*f)),(x,y,2,3))
