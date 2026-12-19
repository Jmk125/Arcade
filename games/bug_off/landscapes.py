"""Pixel terrain details shared by the field, approach and orbital views."""
import math
import random
import pygame as pg


def sand(tile,rng):
    # Short crescent ridges, with a lit crest and a shallow lee slope.
    for i in range(rng.randrange(1,4)):
        x,y = rng.randrange(6,26),rng.randrange(9,49)
        w = rng.randrange(14,36)
        for j in range(w):
            z = math.sin(j*math.pi/w)
            v = y+int(4*z)-j//5
            tile.fill((220,185,131),(x+j,v,1,int(3*z)+1))
            tile.fill((255,234,186),(x+j,v-1,1,1))


def crater(surface,x,y,r):
    for offset,scale,color in [(1,1,(102,112,130)),(0,.96,(38,41,58)),
                               (2,.77,(49,55,74)),(3,.51,(57,63,80))]:
        w = max(2,int(r*scale))
        pg.draw.ellipse(surface,color,(x-w,y-w//2+offset,2*w,w))


def basalt(tile,rng,variant):
    if variant%4==1:
        crater(tile,rng.randrange(25,38),rng.randrange(20,44),rng.randrange(14,25))
    for _ in range(rng.randint(1,3)):
        crater(tile,rng.randrange(8,56),rng.randrange(8,56),rng.randrange(4,9))
    if variant%8==6:
        path = [(8,45),(19,36),(31,35),(35,24),(46,20),(53,10)]
        pg.draw.lines(tile,(23,41,55),False,path,5)
        pg.draw.lines(tile,(49,148,162),False,path,2)
        for x,y in path[1:-1]:
            tile.fill((116,231,225),(x-2,y-1,5,2))


def cliff(s,g,cx,cy,stars):
    # Position the jagged outer cliff just beyond the walkable rectangle.
    w,h = s.get_size()
    world = pg.Rect(-cx,-cy,g.W,g.H)
    if world.contains(s.get_rect()):
        return
    for x,y,size in stars:
        u,v = int(x*w),int(y*h)
        if not world.collidepoint(u,v):
            s.fill((184,197,229),(u,v,size,size))
    for horizontal,edge,sign in [(True,-cy,-1),(True,g.H-cy,1),
                                 (False,-cx,-1),(False,g.W-cx,1)]:
        if not 0<=edge<=(h if horizontal else w):
            continue
        offset = cx if horizontal else cy
        length = g.W if horizontal else g.H
        view = w if horizontal else h
        pts = []
        for i in range(max(0,offset//18),min(length//18+1,(offset+view)//18+2)+1):
            u = min(length,i*18)-offset
            v = edge+sign*(4+((i*3181 ^ g.seed) % 13))
            pts.append((u,v))
        if len(pts)<2:
            continue
        for depth,color in [(12,(25,25,44)),(5,(42,47,67)),(0,(82,90,110))]:
            poly = [(pts[0][0],edge),*((u,v+sign*depth) for u,v in pts),(pts[-1][0],edge)]
            pg.draw.polygon(s,color,poly if horizontal else [(v,u) for u,v in poly])


def asteroid(theme,seed):
    """An asymmetric, faceted silhouette with crater basins and small satellites."""
    rng = random.Random(seed)
    rock = pg.Surface((108,108),pg.SRCALPHA)
    d = pg.draw
    contour = []
    for i in range(24):
        a = i*math.tau/24
        r = rng.uniform(42,51)
        contour.append((round(54+r*math.cos(a)),round(54+.78*r*math.sin(a)-.22*r*math.cos(a))))
    d.polygon(rock,(28,30,47),contour)
    top = [(round(x*.92),round(y*.88)) for x,y in contour]
    d.polygon(rock,theme["ground"],top)
    for i,(x,y) in enumerate(top):
        color = rng.choice([theme["g2"],theme["ground"],(88,96,114),(54,60,78)])
        d.polygon(rock,color,[(x,y),top[i-1],(rng.randint(37,59),rng.randint(36,58))])
        if x+y<86:
            d.line(rock,theme["rock"],(x,y),top[i-1],2)
    for _ in range(170):
        x,y = rng.randrange(108),rng.randrange(108)
        if rock.get_at((x,y)).a:
            rock.set_at((x,y),rng.choice([theme["rock"],(39,41,59)]))
    for x,y,r in [(29,43,11),(45,27,7),(67,54,14),(32,66,6),(70,33,5),(49,60,4)]:
        crater(rock,x,y,r)
    d.lines(rock,(30,46,61),False,[(24,56),(36,52),(43,53),(51,41),(61,39)],3)
    d.lines(rock,theme["glow"],False,[(26,56),(36,52),(43,53),(51,41),(60,39)])
    for x,y in [(14,22),(96,69),(83,87),(11,76),(93,9),(70,90)]:
        d.polygon(rock,theme["g2"],[(x-3,y),(x,y-3),(x+4,y),(x+2,y+3),(x-2,y+2)])
        d.line(rock,theme["rock"],(x-3,y),(x,y-3))
    return rock


def leaves(tile,x,y,r):
    for j in range(7):
        a = math.tau*j/7
        u,v = math.cos(a),math.sin(a)
        tip = (x+r*u,y+r*v)
        mid = (x+.52*r*u,y+.52*r*v)
        for side,color in [(-1,(12,45,43)),(1,(48,134,72))]:
            pg.draw.polygon(tile,color,[(x,y),tip,(mid[0]+side*r*.38*v,mid[1]-side*r*.38*u)])
        pg.draw.line(tile,(82,154,68),(x,y),tip)


def jungle(tile,rng):
    for j in range(3):
        leaves(tile,rng.randint(11,53),rng.randint(11,53),rng.randint(6,17))
    if rng.random()<.4:
        for i in range(5):
            tile.fill((148,226,88),(rng.randrange(8,54),rng.randrange(8,54),3,2))
    if rng.random()<.25:
        x,y = rng.randint(10,54),rng.randint(10,54)
        for a in range(5):
            pg.draw.circle(tile,(194,68,157),(x+5*math.cos(a*1.26),y+5*math.sin(a*1.26)),3)
        pg.draw.circle(tile,(248,193,65),(x,y),3)


def street(s,tx,ty,x,y):
    if tx%6==2:
        s.fill((17,21,44),(x,y,64,64))
        for u,col in [(3,(32,150,199)),(59,(206,51,154))]:
            s.fill(col,(x+u,y,2,64))
        for v in (7,39):
            s.fill((130,126,155),(x+31,y+v,2,15))
    if ty%5==3:
        s.fill((17,21,44),(x,y,64,64))
        if tx%6!=2:
            for v in (3,59):
                s.fill((88,77,152),(x,y+v,64,2))
            for u in (7,39):
                s.fill((240,176,64),(x+u,y+31,15,2))
        else:
            for v in range(8,60,10):
                s.fill((118,135,168),(x+5,y+v,54,4))


def city(tile,rng,v):
    d = pg.draw
    tile.fill((35,38,63))
    d.rect(tile,(16,20,39),tile.get_rect(),2)
    d.line(tile,(69,69,104),(2,2),(61,2))
    for x in (6,55):
        for y in (6,55):
            tile.fill((17,21,40),(x,y,3,3))
    if v%4==0:
        for j in range(6):
            tile.fill((17,21,40),(15,19+4*j,35,2))
    if v%3==1:
        d.lines(tile,(69,77,109),False,[(1,31),(19,31),(32,18),(62,18)],2)
        tile.fill((63,187,220) if v%2 else (200,60,163),(24,52,17,2))


def tower(s,c,r):
    d = pg.draw
    lights = (49,234,255) if r%2 else (255,75,192)
    w = int(r*.83)
    for shift,col in [(4,(12,14,30)),(0,(61,70,112)),(-8,(18,24,56))]:
        d.rect(s,col,(c-w,c-w+shift,2*w,2*w),border_radius=4)
    for x in range(c-w+3,c+w-3,6):
        s.fill(lights,(x,c+w-4,3,3))
    d.rect(s,lights,(c-w+2,c-w-4,2*w-4,2*w-4),1)
    d.rect(s,(53,62,98),(c-w//2,c-w//2-5,w,w))
    for j in range(3):
        s.fill((13,19,44),(c-w//2+2,c-w//2-3+j*4,w-4,2))


def tissue(tile,variant,beat):
    # Branches meet the center of each tile edge, creating continuous vessels.
    d = pg.draw
    base = (79+5*beat,20+beat,43+2*beat)
    tile.fill(base)
    rng = random.Random(variant*131)
    x,y = rng.randint(13,51),rng.randint(13,51)
    for j in range(14):
        pos = (rng.randrange(64),rng.randrange(64))
        d.circle(tile,(92+beat*5,23,45+beat*2),pos,rng.randint(3,9))
    for i,(u,v) in enumerate([(0,32),(32,0),(63,32),(32,63)]):
        mid = ((u+x)//2+rng.randint(-8,8),(v+y)//2+rng.randint(-8,8))
        path = [(u,v),mid,(x,y)]
        for color,w in [((57,15,38),6+beat),((130+beat*12,33,59),4+beat),
                        ((165+beat*16,40+beat*12,69+beat*9),1+beat//2)]:
            d.lines(tile,color,False,path,w)
        d.line(tile,(134,36,56),mid,(mid[0]+rng.randint(-14,14),mid[1]+rng.randint(-14,14)),2)
    r = 3+variant%6+beat
    d.circle(tile,(51,9,33),(x,y),r+2)
    d.circle(tile,(145+beat*12,41,68),(x,y),r)
    d.circle(tile,(214+beat*8,77+beat*14,93),(x-1,y-2),max(2,r//2))
    if variant%4==0:
        d.circle(tile,(255,181,99),(x,y),3+beat//2)
        tile.fill((66,12,39),(x-1,y-3,3,6))


def hive_frame(t):
    phase = t%1.48
    return round(4*max(0,1-abs(phase-.21)/.19,.72-abs(phase-.49)/.21))


def ocean_tile(cell,frame):
    tile = pg.Surface((64,64))
    tile.fill((21,147,181))
    for i in range(9):
        x,y = (i*37+frame*3)%64,i*7
        tile.fill((60,195,208),(x,y,13,2))
        tile.fill((136,234,227),(x+4,y-2,6,2))
    if cell!="water":
        for x in range(0,64,8):
            tile.fill((95,52,40),(x,7,8,50))
            tile.fill((176,112,64),(x,9,7,46))
            tile.fill((215,158,84),(x,11,2,42))
        for y in (6,54):
            tile.fill((72,50,43),(0,y,64,4))
            for x in (3,35):
                tile.fill((244,190,94),(x,y-1,6,6))
        if cell=="vertical":
            return pg.transform.rotate(tile,90)
    return tile


def flytrap(s,x,y,state,left,t):
    d = pg.draw
    leaves(s,x,y,28)
    if state=="warning":
        from ecology import BITE_RADIUS
        d.circle(s,(255,60,77),(x,y),BITE_RADIUS,3)
        d.circle(s,(255,217,99),(x,y),int(left*BITE_RADIUS),1)
    gap = 0 if state=="closed" else 12 if state=="warning" else 5+round(2*math.sin(t*3))
    d.circle(s,(40,8,41),(x,y),15)
    for side in (-1,1):
        u = y+side*gap
        d.ellipse(s,(232,55,91),(x-15,u-7,30,14))
        for j in (-9,-3,3,9):
            d.polygon(s,(255,236,186),[(x+j-2,u),(x+j+2,u),(x+j,u-side*5)])
    if state=="closed":
        d.line(s,(49,16,47),(x-12,y),(x+12,y),2)
