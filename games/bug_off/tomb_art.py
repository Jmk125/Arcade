"""Art for the buried tomb."""
from functools import lru_cache
import math
import random
import pygame as pg

import tomb as T

d = pg.draw
INK = (14, 11, 20)
STONE = (112, 90, 72)
DARKSTONE = (66, 52, 48)
SAND = (178, 144, 96)
GOLD = (255, 204, 84)
WHITE = (250, 244, 224)
HOT = (255, 90, 60)
LIME = (130, 250, 160)
TEAL = (80, 230, 225)
GLYPH = ((255, 120, 90), (110, 230, 140), (100, 200, 255), (255, 214, 90))
PLAYER = ((90, 200, 255), (255, 170, 60))




def glyph(s, k, x, y, col, r=12):
    if k == 0:                                      # sun
        d.circle(s, col, (x, y), r * 0.55)
        for i in range(8):
            a = i * math.tau / 8
            d.line(s, col, (x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7),
                   (x + math.cos(a) * r * 1.1, y + math.sin(a) * r * 1.1), 3)
    elif k == 1:                                    # eye
        d.polygon(s, col, [(x - r, y), (x, y - r * 0.7), (x + r, y), (x, y + r * 0.7)], 3)
        d.circle(s, col, (x, y), r * 0.3)
    elif k == 2:                                    # wave
        for off in (-r * 0.4, r * 0.4):
            d.lines(s, col, False, [(x - r + i * r / 2, y + off + (-4 if i % 2 else 4)) for i in range(5)], 3)
    else:                                           # pyramid
        d.polygon(s, col, [(x - r, y + r * 0.7), (x, y - r), (x + r, y + r * 0.7)], 3)
        d.line(s, col, (x - r * 0.5, y), (x + r * 0.5, y), 3)


BRASS = (184, 107, 41)
PATINA = (34, 100, 103)
NIGHT = (24, 21, 35)


def jewel(s,x,y,w,h,c):
    d.polygon(s,c,[(x,y-h),(x+w,y),(x,y+h),(x-w,y)])


@lru_cache(maxsize=16)
def bloom(radius,color):
    light = pg.Surface((radius*2,radius*2))
    for i in range(16,0,-1):
        d.circle(light,tuple(int(c*(1-i/17)**2) for c in color),(radius,radius),radius*i//16)
    return light


def glow(s,x,y,r,c):
    s.blit(bloom(r,c),(x-r,y-r),special_flags=pg.BLEND_RGB_ADD)


def winged_sun(s,x,y):
    for side in (-1,1):
        for i in range(6):
            u=x+side*(11+i*9)
            v=y-5-i*2
            d.polygon(s,INK,[(u,v),(u+side*10,v-3),(u+side*5,v+14),(u-side*6,v+24)])
            d.line(s,TEAL if i%2 else BRASS,(u+side*5,v),(u-side*2,v+16),4)
        d.line(s,GOLD,(x,y-3),(x+side*67,y-19),3)
    for radius,c in ((17,INK),(14,BRASS),(11,NIGHT)):
        d.circle(s,c,(x,y),radius)
    glyph(s,0,x,y,GOLD,8)


def guardian(s,x,y):
    for side in (-1,1):
        d.polygon(s,INK,[(x,y-17),(x+side*26,y-33),(x+side*19,y+4),(x,y+22)])
        d.polygon(s,PATINA,[(x,y-14),(x+side*20,y-24),(x+side*13,y+1),(x,y+16)])
        for j in range(3):
            d.line(s,BRASS,(x+side*(8+4*j),y-10-j*3),(x+side*(6+4*j),y+7-j*3),2)
        d.line(s,GOLD,(x+side*4,y-4),(x+side*12,y-8),3)
    jewel(s,x,y+4,6,13,INK)
    jewel(s,x,y-13,5,8,TEAL)


@lru_cache(maxsize=1)
def floor():
    f = pg.Surface((T.W,360))
    f.fill(NIGHT)
    rng = random.Random(8)
    for left,right,low,high,base in (
            (0,760,70,310,(114,82,62)), (760,1240,70,310,(82,75,71)),
            (1240,1880,130,250,(97,67,55)), (1880,2300,70,310,(83,73,80)),
            (2300,T.W,70,310,(117,85,55))):
        # Recessed flagstones, worn edges and sand collected at the seams.
        f.set_clip((left,low-10,right-left,high-low+20))
        for j,y in enumerate(range(low-10,high+10,40)):
            for x in range(left-32*(j%2),right,64):
                n = rng.randint(-8,8)
                c = tuple(v+n for v in base)
                d.rect(f,c,(x+1,y+1,63,39),0,4)
                d.line(f,tuple(v+21 for v in c),(x+4,y+2),(x+59,y+2),2)
                d.line(f,tuple(v-28 for v in c),(x+4,y+38),(x+60,y+38),2)
                for _ in range(6):
                    d.rect(f,rng.choice((base,tuple(v-15 for v in c))),
                           (x+rng.randrange(5,55),y+rng.randrange(6,34),rng.randrange(2,7),2))
                if rng.random()<.35:
                    d.lines(f,(48,38,45),False,[(x+15,y),(x+22,y+11),(x+16,y+14),(x+27,y+28)],2)
        f.set_clip(None)
        for sign,edge in ((-1,low-10),(1,high+10)):
            h = edge if sign<0 else 360-edge
            top = edge-h if sign<0 else edge
            f.set_clip((left,top,right-left,h))
            for x in range(left,right,40):
                d.rect(f,(55,42,49),(x+1,top,38,h))
                for j in range(0,h,28):
                    d.rect(f,(95,65,58),(x+3,top+j+2,34,4))
                glyph(f,(x//40)%4,x+20,edge+sign*21,(147,91,53),8)
            for dist,c,width in ((0,INK,9),(6,BRASS,3),(10,PATINA,3),(33,INK,6),(36,BRASS,2)):
                d.line(f,c,(left,edge+sign*dist),(right,edge+sign*dist),width)
            for x in range(left+14,right,160):
                d.rect(f,INK,(x-14,top,28,h))
                d.rect(f,STONE,(x-10,top,20,h))
                d.rect(f,SAND,(x-8,top,4,h))
                for v in (edge+sign*10,edge+sign*33):
                    d.rect(f,INK,(x-14,v-4,28,9))
                    d.rect(f,BRASS,(x-13,v-3,26,5))
                    jewel(f,x,v,4,4,TEAL)
            f.set_clip(None)
            for j in range((right-left)//3):
                u = rng.randrange(left,right)
                v = edge-sign*rng.randrange(22)
                d.rect(f,(146,103,64),(u,v,rng.randrange(1,5),2))
    for x in range(1320,1880,148):
        winged_sun(f,x,60)
        guardian(f,x,312)
    for x in range(1240,1880,32):
        for y in (141,239):
            d.rect(f,INK,(x,y-4,30,8))
            d.rect(f,BRASS,(x,y-2,28,3))
    for u,v in T.TILES:
        d.lines(f,INK,False,[(u,v),(2050,190),(T.DOOR,190)],7)
        d.lines(f,BRASS,False,[(u,v),(2050,190),(T.DOOR,190)],2)
    for x,y,r in ((2050,190,47),(2500,190,61)):
        for radius,color in ((r,INK),(r-3,BRASS),(r-8,NIGHT),(r-11,PATINA)):
            d.circle(f,color,(x,y),radius,3)
        for j in range(12):
            a=j*math.pi/6
            jewel(f,x+r*math.cos(a),y+r*math.sin(a),4,5,GOLD)
    glyph(f,1,2050,190,BRASS,24)
    for x in (82,2048,2440):
        winged_sun(f,x,33)
    return f


def torch(s,x,y,t,k):
    glow(s,x,y,60,(139,59,13))
    d.rect(s,INK,(x-6,y+3,12,14))
    d.rect(s,BRASS,(x-3,y+4,6,11))
    d.rect(s,INK,(x-11,y+2,22,6))
    d.rect(s,GOLD,(x-9,y+3,18,2))
    for j,c in enumerate(((222,63,17),(255,145,28),(255,243,144))):
        w = 9-j*3
        u = x+round(math.sin(t*8+k+j)*4)
        d.polygon(s,c,[(x-w,y-4),(x-w+2,y-13),(x-2,y-8),(u,y-21+j*6),
                       (x+w,y-6),(x+w-3,y+2),(x-w+3,y+2)])
    for j in range(3):
        a = (t*1.4+j*.33+k)%1
        d.rect(s,GOLD,(x+math.sin(t*5+j)*6,y-12-20*a,2,2))


def spikes(s, o, x0, t):
    for k, left in enumerate(T.BANDS):
        x = left - x0
        if not -70 < x < 660:
            continue
        up, warn = o.spikes_up(k), o.spikes_warning(k)
        d.rect(s, (52, 40, 40), (x, T.TOP - 8, T.BAND, T.BOTTOM - T.TOP + 16), 0, 4)
        d.rect(s, HOT if up else GOLD if warn else DARKSTONE, (x, T.TOP - 8, T.BAND, T.BOTTOM - T.TOP + 16), 2, 4)
        for i in range(3):
            for j in range(9):
                u, v = x + 11 + i * 17, T.TOP + 4 + j * 29
                d.ellipse(s,INK,(u-7,v+2,14,8))
                if up:
                    d.polygon(s, INK, [(u - 7, v + 8), (u, v - 14), (u + 7, v + 8)])
                    d.polygon(s, (208, 218, 226), [(u - 4, v + 6), (u, v - 11), (u + 4, v + 6)])
                    d.polygon(s,(91,110,138),[(u,v-11),(u+4,v+6),(u,v+6)])
                else:
                    d.ellipse(s,GOLD if warn else STONE,(u-4,v+4,8,3))


def door(r, s, o, x0, t):
    x = T.DOOR - x0
    if not -260 < x < 700:
        return
    for k, (u, v) in enumerate(T.TILES):
        u -= x0
        held = k in o.on.values()
        d.rect(s, INK, (u - T.TILE - 3, v - T.TILE - 3, T.TILE * 2 + 6, T.TILE * 2 + 6), 0, 8)
        lit = held or o.showing() == k
        d.rect(s, tuple(c // 2 for c in GLYPH[k]) if lit else STONE, (u - T.TILE, v - T.TILE, T.TILE * 2, T.TILE * 2), 0, 6)
        color = GLYPH[k]
        d.rect(s,color if lit else BRASS,(u-28,v-28,56,56),2,5)
        d.circle(s,NIGHT,(u,v),24)
        d.circle(s,color if lit else STONE,(u,v),23,2)
        for dx in (-22,22):
            for dy in (-22,22):
                jewel(s,u+dx,v+dy,3,3,color)
        if lit:
            glow(s,u,v,50,tuple(c//2 for c in color))
        glyph(s, k, u, v, WHITE if lit else color, 16)
    if o.door:
        for y in (T.TOP - 40, T.BOTTOM - 6):
            d.rect(s, INK, (x-17,y,34,46))
            d.rect(s, STONE, (x-14,y+3,28,40))
            for v in (y+8,y+32):
                d.rect(s,BRASS,(x-14,v,28,4))
            jewel(s,x,y+21,6,8,TEAL)
        return
    d.rect(s, INK, (x - 20, T.TOP - 40, 40, T.BOTTOM - T.TOP + 80))
    d.rect(s, STONE, (x - 15, T.TOP - 36, 30, T.BOTTOM - T.TOP + 72))
    for side in (-1,1):
        d.rect(s,BRASS,(x+side*13-2,34,4,310))
        for v in range(40,344,20):
            jewel(s,x+side*13,v,3,5,PATINA)
    guardian(s,x,62)
    guardian(s,x,295)
    now = o.showing()
    d.rect(s, INK, (x - 76, 26, 66, 66), 0, 10)
    d.rect(s, GLYPH[now] if now is not None else STONE, (x - 76, 26, 66, 66), 3, 10)
    if now is not None:
        glyph(s, now, x - 43, 59, GLYPH[now], 22)
    for i in range(len(o.sequence)):
        jewel(s,x,104+i*40,13,17,INK)
        jewel(s,x,104+i*40,8,11,LIME if i<o.entered else BRASS)


def mummy(s,x,y,age,hp=3,variant=0):
    # Wrapped limbs, separate headdresses and a fractured death mask.
    x,y=round(x),round(y)
    cloth=(221,194,145)
    gem=(TEAL,HOT,GOLD)[variant]
    d.ellipse(s,INK,(x-17,y+7,34,11))
    for side in (-1,1):
        stride=round(math.sin(age*8)*3)*side
        u=x+side*6
        d.rect(s,INK,(u-4,y+3+stride,9,12))
        d.rect(s,cloth,(u-2,y+5+stride,5,7))
        tip = (x+side*19,y-4-stride)
        pts=[(u,y-7),(x+side*14,y+1+stride),tip]
        d.lines(s,INK,False,pts,9)
        d.lines(s,cloth,False,pts,5)
        d.rect(s,BRASS,(tip[0]-3,tip[1]+1,7,3))
        for j in (-1,1):
            d.line(s,WHITE,(tip[0]+j*2,tip[1]),(tip[0]+j*3,tip[1]-5),2)
    d.rect(s,INK,(x-11,y-13,22,24),0,5)
    for i in range(4):
        v=y-5+i*4
        d.line(s,cloth,(x-8,v),(x+8,v-3),3)
    d.line(s,BRASS,(x-8,y+6),(x+8,y+6),3)
    jewel(s,x,y-3,11,10,PATINA)
    jewel(s,x,y-2,5,6,GOLD)
    jewel(s,x,y-2,3,4,gem)
    x+=round(math.sin(age*7)*2)
    if variant==1:
        for side in (-1,1):
            d.polygon(s,INK,[(x+side*3,y-19),(x+side*12,y-32),(x+side*12,y-11)])
            d.line(s,BRASS,(x+side*9,y-17),(x+side*11,y-26),2)
    elif variant==2:
        jewel(s,x,y-21,16,12,INK)
        jewel(s,x,y-21,13,9,BRASS)
    d.rect(s,INK,(x-11,y-23,22,17),0,5)
    d.rect(s,cloth,(x-8,y-21,16,6),0,2)
    d.rect(s,cloth,(x-6,y-11,12,5))
    for side in (-1,1):
        if hp>1:
            d.rect(s,BRASS,(x+side*10-2,y-18,5,13))
            d.rect(s,gem,(x+side*10-2,y-10,5,2))
        d.rect(s,HOT,(x+side*4-2,y-15,5,3))
        d.rect(s,WHITE,(x+side*4,y-15,2,2))
    if hp==3:
        jewel(s,x,y-21,4,5,gem)
    else:
        d.line(s,INK,(x-4,y-22),(x+2,y-17),2)
    glow(s,x,y-14,13,(118,26,8))


def coffin(s,x,y,opened):
    d.ellipse(s,INK,(x-25,y+14,52,20))
    for w,h,c in ((23,31,INK),(20,28,BRASS),(17,25,NIGHT)):
        d.rect(s,c,(x-w,y-h,w*2,h*2),0,12)
    if opened:
        for j in range(3):
            d.line(s,DARKSTONE,(x-10,y+6*j),(x+9,y+6*j-3),2)
        d.rect(s,BRASS,(x+19,y-23,6,47))
        return
    for side in (-1,1):
        for i in range(4):
            d.line(s,TEAL if i%2 else GOLD,(x+side*9,y-19+i*5),(x+side*15,y-16+i*5),3)
        d.line(s,BRASS,(x+side*13,y+2),(x-side*7,y+13),4)
    d.rect(s,GOLD,(x-7,y-20,14,17),0,5)
    d.rect(s,INK,(x-6,y-14,12,4))
    jewel(s,x,y+15,6,8,TEAL)


def roller(s,x,y,spin):
    d.ellipse(s,INK,(x-57,y+28,114,36))
    for radius,col in ((61,INK),(57,DARKSTONE),(53,SAND),(49,STONE),(34,INK),(30,BRASS),(27,NIGHT)):
        d.circle(s,col,(x,y),radius)
    for j in range(12):
        a=spin+j*math.tau/12
        def at(b,r):
            return x+r*math.cos(a+b),y+r*math.sin(a+b)
        d.line(s,INK,at(0,32),at(.12,55),4)
        d.line(s,SAND,at(.08,34),at(.2,51),2)
        jewel(s,*at(.29,42),4,5,GOLD if j%3==0 else DARKSTONE)
        d.line(s,GOLD,at(0,12),at(.24,24),3)
    d.circle(s,BRASS,(x,y),11)
    d.arc(s,(232,191,122),(x-54,y-54,108,108),1.8,3.05,4)
    d.circle(s,GOLD,(x-2,y-2),6)


def draw(r, c, o, t):
    s = pg.Surface((640, 360))
    cam = int(o.camera())
    s.blit(floor(), (0, 0), (cam, 0, 640, 360))
    for k, x in enumerate(range(120, T.W, 220)):
        if -60 < x - cam < 700:
            low, high = T.TIGHT if T.CORRIDOR[0] <= x < T.CORRIDOR[1] else (T.TOP, T.BOTTOM)
            torch(s, x - cam, low - 23, o.time, k)
            torch(s, x - cam, high + 26, o.time, k+3)
    # stairs
    sx, sy = T.STAIRS[0] - cam, T.STAIRS[1]
    d.rect(s,INK,(sx-40,sy-50,74,100),0,7)
    for i in range(7):
        v=sy-44+13*i
        d.rect(s,(64+16*i,52+14*i,50+8*i),(sx-33,v,60,11))
        d.rect(s,SAND,(sx-33,v,60,2))
    for side in (-1,1):
        d.rect(s,BRASS,(sx-6+side*33,sy-49,6,98))
    if o.phase=="out":
        glow(s,sx,sy,64,(26,148,128))
        for j in range(3):
            u=sx+16-j*15
            d.lines(s,TEAL,False,[(u,sy-10),(u-10,sy),(u,sy+10)],4)
    spikes(s, o, cam, o.time)
    for k, x in enumerate(T.DARTS):
        y = T.TOP - 14 if k % 2 == 0 else T.BOTTOM + 10
        if -30 < x - cam < 670:
            u = x-cam
            period = 1.25 if o.phase=="out" else 1.75
            warn = (o.time+k*.37)%period > period-.30
            guardian(s,u,y)
            d.circle(s,INK,(u,y+3),9)
            d.circle(s,HOT if warn else DARKSTONE,(u,y+3),6)
            if warn:
                glow(s,u,y,36,(238,58,9))
            for v in range(T.TOP,T.BOTTOM,15):
                d.rect(s,HOT if warn else DARKSTONE,(u-1,v,3,7))
    for x, y, vy in o.darts:
        u, way = x - cam, 1 if vy > 0 else -1
        d.line(s, INK, (u, y - way * 14), (u, y + way * 5), 6)
        d.line(s, TEAL, (u, y - way * 13), (u, y + way * 3), 2)
        d.polygon(s, WHITE, [(u - 4, y), (u, y + way * 9), (u + 4, y)])
    door(r, s, o, cam, o.time)
    for x, y in T.COFFINS:
        if -40 < x - cam < 680:
            coffin(s,x-cam,y,o.phase!="in")
    # the relic on its plinth
    rx, ry = T.RELIC[0] - cam, T.RELIC[1]
    if -60 < rx < 700:
        d.rect(s, INK, (rx - 27, ry - 6, 54, 34), 0, 6)
        d.rect(s, STONE, (rx - 23, ry - 3, 46, 27), 0, 4)
        if not o.carrier:
            glow(s,rx,ry-20,86,(165,101,20))
            for i in range(10):
                a = i * math.tau / 10 + t
                d.line(s, (130, 104, 56), (rx, ry - 20), (rx + math.cos(a) * 44, ry - 20 + math.sin(a) * 44), 2)
            idol(s, rx, ry - 14 + math.sin(t * 3) * 3)
    for x, y, left in o.rubble:
        u = x - cam
        size = 26 * (1.1 - left)
        d.ellipse(s, INK, (u - size, y - size * 0.6, size * 2, size * 1.2))
        d.ellipse(s, HOT, (u - 26, y - 16, 52, 32), 2)
        for side in (-1,1):
            d.line(s, GOLD, (u+side*32,y),(u+side*20,y),3)
        d.ellipse(s,GOLD,(u-26*left,y-16*left,52*left,32*left),2)
        rock(s,u,y-left*230,14)
    for m in o.mummies:
        mummy(s, m[0] - cam, m[1], m[3], m[2], int(m[3]-o.time)%3)
    for p in sorted(o.crew, key=lambda p: o.pos[p.i][1]):
        x, y = o.pos[p.i]
        u = x - cam
        fx, fy = o.face[p.i]
        way = int(round(math.atan2(fx, -fy) / (math.pi / 4))) % 8
        d.ellipse(s, INK, (u - 12, y + 7, 24, 9))
        if p.inv <= 0 or int(t * 18) % 2:
            img = r.player_sprite(p.i, way, o.step[p.i], p.flash > 0, p.suit)
            s.blit(img, img.get_rect(center=(u, y - 2)))
        if o.carrier is p:
            idol(s, u, y - 28)
    for x, y, vx, vy, life in o.shots:
        d.line(s, GOLD, (x - cam, y), (x - cam - vx * 0.025, y - vy * 0.025), 4)
        d.circle(s, WHITE, (x - cam, y), 2)
    if o.boulder:
        x, spin = o.boulder[0] - cam, o.boulder[2]
        y = (T.TIGHT[0] + T.TIGHT[1]) / 2
        roller(s,x,y,spin)
    for x, y, age in o.dust:
        d.circle(s, (150, 126, 100), (x - cam, y), max(1, 7 * (1 - age)))
    if o.phase == "out" and o.wall - cam < 660:          # the collapse
        x = o.wall - cam
        rng = random.Random(int(o.wall // 9))
        d.rect(s, INK, (x, 0, 660 - x, 360))
        for y in range(10, 360, 26):
            for k in range(3):
                u = x + k * 34 + rng.uniform(-10, 14)
                v = y + rng.uniform(-8, 8)
                rad = rng.uniform(15, 25)
                rock(s,u,v,rad+4,1 if k%2 else -1)
                if k==0:
                    glow(s,u,v,26,(85,26,10))
                    d.rect(s,GOLD,(u-18,v-6,3,2))
    for i in range(44):
        u = (i*271-cam+int(7*math.sin(o.time+i)))%700-30
        v = int((31*i+o.time*(10+i%6))%360)
        d.rect(s,SAND if i%3 else BRASS,(u,v,2,2))
    if o.shake > 0:
        c.fill(INK)
        c.blit(pg.transform.scale(s, c.get_size()), (random.randint(-5, 5), random.randint(-5, 5)))
    else:
        pg.transform.scale(s, c.get_size(), c)
    hud(r, c, o, t)


def idol(s, x, y):
    glow(s,x,y,26,(65,111,89))
    jewel(s,x,y,14,19,INK)
    jewel(s,x,y,11,16,GOLD)
    jewel(s,x,y,8,12,NIGHT)
    jewel(s,x,y,5,9,TEAL)
    jewel(s,x-2,y-3,2,4,WHITE)
    for side in (-1,1):
        d.lines(s,GOLD,False,[(x+side*8,y),(x+side*15,y-7),(x+side*12,y+5)],2)


def rock(s,x,y,r,flip=1):
    def face(color, *pts):
        d.polygon(s,color,[(x+flip*u*r,y+v*r) for u,v in pts])
    face(INK,(-1,-.4),(-.4,-1),(.7,-.8),(1,.2),(.35,1),(-.8,.72))
    face(DARKSTONE,(-.85,-.33),(-.3,-.82),(.6,-.62),(.8,.14),(.3,.8),(-.63,.56))
    face(STONE,(-.85,-.33),(-.3,-.82),(.6,-.62),(.2,.16),(-.63,.56))
    face(SAND,(-.85,-.33),(-.3,-.82),(.6,-.62),(-.1,-.42))


def objective(r,c,o):
    f = r.fonts
    lead = max(o.pos[p.i][0] for p in o.humans())
    escaping = o.phase != "in"
    if escaping:
        lead = o.pos[o.carrier.i][0]
    if lead < 765:
        stage,goal = "SPIKE HALL","CROSS WHEN THE SPIKES RETRACT"
    elif lead < T.CORRIDOR[0]:
        stage,goal = "DART GALLERY","DODGE THE DARTS"
    elif lead < T.CORRIDOR[1]:
        stage,goal = "SUN CORRIDOR","RUN TO THE FAR END"
    elif not o.door:
        stage = "THE FIVE SEALS"
        goal = "STEP ON THE TILES IN ORDER" if o.entered else "WATCH THE DOOR AND REPEAT THE SYMBOLS"
    else:
        stage = "RELIC VAULT" if lead >= T.DOOR else "THE FIVE SEALS"
        close = any(math.dist(o.pos[p.i],T.RELIC)<52 for p in o.humans())
        goal = "PRESS ACTION TO TAKE THE RELIC" if close else "TAKE THE RELIC"
    if escaping:
        goal = "CARRY THE RELIC BACK TO THE STAIRS"
    color = HOT if escaping else GOLD
    d.rect(c,INK,(352,10,256,34),0,6)
    for side in (-1,1):
        jewel(c,480+side*114,27,6,9,color)
    f.text(c,stage,10,WHITE,(480,27),"mc")
    d.rect(c,INK,(254,485,452,48),0,6)
    f.text(c,goal,9,color,(480,500),"mc")
    if not escaping and not o.door and lead >= T.CORRIDOR[1]:
        for j in range(len(o.sequence)):
            jewel(c,420+j*30,519,9,8,LIME if j<o.entered else STONE)
    else:
        d.rect(c,DARKSTONE,(278,517,404,5))
        def pos(x):
            return 278 + int(404*max(0,min(1,(x-90)/(T.RELIC[0]-90))))
        if escaping:
            d.rect(c,HOT,(pos(o.wall),517,682-pos(o.wall),5))
        for x in (90,765,*T.CORRIDOR,T.DOOR,T.RELIC[0]):
            jewel(c,pos(x),519,4,5,SAND)
        jewel(c,pos(lead),519,7,8,TEAL)
        for j in range(2):
            u = 268-j*6 if escaping else 692+j*6
            offset = 5 if escaping else -5
            d.lines(c,color,False,[(u+offset,513),(u,519),(u+offset,525)],2)


def hud(r, c, o, t):
    f = r.fonts
    for k, p in enumerate(o.crew):
        x = 14 if k == 0 else 726
        d.rect(c, INK, (x, 10, 220, 40), 0, 7)
        f.text(c, p.name, 12, PLAYER[p.i], (x + 12, 30), "ml")
        d.rect(c, (70, 30, 44), (x + 56, 22, 150, 16))
        d.rect(c, LIME if p.hp > 35 else HOT, (x + 56, 22, int(150 * max(0, p.hp) / p.mhp), 16))
        for j in range(1,10):
            d.rect(c,INK,(x+56+15*j,22,2,16))
    objective(r,c,o)
    if o.until > 0:
        w = min(948,len(o.message)*12+24)
        d.rect(c,INK,(480-w//2,57,w,30),0,5)
        f.text(c, o.message, 12, HOT if o.phase == "out" else WHITE, (480, 72), "mc")
    if o.clock < 1.0 and o.phase == "in":
        veil = pg.Surface(c.get_size())
        veil.set_alpha(int(255 * (1 - o.clock)))
        c.blit(veil, (0, 0))
    if o.phase == "up":
        veil = pg.Surface(c.get_size())
        veil.set_alpha(int(255 * min(1.0, o.clock / 1.5)))
        c.blit(veil, (0, 0))


def entrance(r, s, o, cx, cy, t):
    """On the surface, once the three ruins are dug: stairs going down."""
    x, y = o.x - cx, o.y - cy
    d.ellipse(s, INK, (x - 66, y - 34, 132, 86))
    d.ellipse(s, STONE, (x - 60, y - 30, 120, 76))
    d.ellipse(s, SAND, (x-56, y-27, 112, 69), 3)
    d.rect(s, INK, (x-36, y-20, 72, 54), 0, 6)
    for side in (-1, 1):
        glyph(s, 1, x+side*45, y+5, GOLD, 6)
    for i in range(5):
        d.rect(s, (150 - i * 30, 122 - i * 25, 84 - i * 17), (x - 34 + i * 4, y - 18 + i * 10, 68 - i * 8, 10))
        d.rect(s, (205-i*40, 167-i*32, 117-i*22), (x-34+i*4, y-18+i*10, 68-i*8, 2))
    for side in (-1, 1):
        d.rect(s, INK, (x + side * 62 - 9, y - 52, 18, 66), 0, 4)
        d.rect(s, SAND, (x + side * 62 - 6, y - 49, 12, 60), 0, 3)
        torch(s, x + side * 62, y - 58, t, side)
    if not o.done:
        r.fonts.text(s, "ENTER THE TOMB", 8, GOLD, (x, y + 66), "mc")
