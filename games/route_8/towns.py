'''Route districts. All scenery uses world coordinates, including the beach foam.'''
from functools import lru_cache
import pygame as pg

D = pg.draw
INK = (26,22,46)
SNOW = (245,253,255)
NAMES = ("MAPLE PARK","SURF BAY","DOWNTOWN","CIDER HILL","PINE PASS")
LAWN = [((68,162,75),(78,172,78)), ((238,185,104),(248,200,123)),
        ((126,119,144),(142,133,153)), ((176,137,53),(189,149,59)),
        ((178,211,238),(193,224,248))]
ACCENT = [(142,206,77),(255,227,155),(98,91,119),(245,188,76),SNOW]
WALLS = [
    ((255,164,145),(13,157,158)), ((142,235,206),(219,78,96)),
    ((255,219,125),(48,132,194)), ((243,178,214),(115,73,173)), ((255,240,196),(242,119,49))]
SIGNS = ("PIZZA","RECORDS","CAFE","ARCADE","BIKES","BOOKS","DINER","MARKET")


def district(town):
    return (town-1)%len(NAMES)


def coast(view,first):
    for side in (-1,1):
        for a,b,c in [(193,370,(249,226,155)),(204,370,SNOW),(209,370,(96,225,208)),
                      (222,370,(42,188,199)),(251,370,(32,141,196))]:
            view.strip(c,a*side,b*side)
        for i in range(first,first+13):
            for j in range(10):
                v=i*44+j*4
                u=205+(i*3+j*7)%6
                x,y=view.p(side*u,v)
                D.ellipse(view.s,SNOW,(x-5,y-2,10,5))
                x,y=view.p(side*(221+(j*37+i*19)%128),v)
                D.rect(view.s,(129,234,222),(x,y,4+(i+j)%10,1+j%2))


@lru_cache(None)
def plant(kind,variant):
    s=pg.Surface((64,80),pg.SRCALPHA)
    D.ellipse(s,(188,139,86) if kind==1 else (127,163,209),(9,67,46,10))
    if kind==1:
        for i in range(12):
            x,y=30+i*i//19,69-i*4
            D.rect(s,(110,59,55),(x-4,y,8,5))
            D.rect(s,(216,120,63),(x-3,y,4,4))
            D.line(s,(255,188,92),(x-3,y),(x+1,y))
        for dx,dy in [(-21,-18),(18,-19),(-32,4),(25,6),(-25,22),(15,24),(-7,27)]:
            a,b=37+dx,23+dy
            mid=37+dx//2,23+dy//2-10
            D.polygon(s,(18,83,72),[(36,23),(mid[0],mid[1]-5),(a,b),(mid[0],mid[1]+8)])
            D.polygon(s,(34,163,92),[(36,23),(mid[0],mid[1]-4),(a,b),(mid[0],mid[1]+3)])
            D.lines(s,(147,223,76),False,[(36,23),mid,(a,b)])
        for p in [(34,24),(39,23),(37,28)]:D.circle(s,(104,57,45),p,3)
    elif kind==4:
        D.rect(s,(83,58,69),(28,45,9,27))
        for y,w in [(64,26),(50,21),(36,17),(23,11)]:
            for off,c in [(3,INK),(1,(23,87,98)),(-5,(54,134,141)),(-10,SNOW)]:
                D.polygon(s,c,[(32,max(0,y-32)),(32+w,y+off),(37,y-6+off),(29,y+off),(23,y-5+off),(32-w,y+off)])
    return pg.transform.flip(s,bool(variant),False)


@lru_cache(None)
def block(variant):
    s=pg.Surface((64,113),pg.SRCALPHA)
    y=variant*11+6
    D.rect(s,INK,(1,y,61,112-y))
    D.rect(s,[(69,69,120),(110,75,110),(66,96,139)][variant],(3,y+2,57,108-y))
    for j in range(y+8,101,16):
        D.rect(s,(38,40,74),(3,j+10,57,4))
        for i in range(7,55,11):
            D.rect(s,INK,(i,j,8,10))
            D.rect(s,(255,185,78) if (i+j)%4==0 else (105,176,208),(i,j,6,8))
    D.rect(s,(202,181,184),(1,y,61,3))
    D.rect(s,INK,(12,y-6,20,6))
    return s


def fence(view,side,v):
    if view.zone==3:
        for z in (4,10):view.strip((127,69,40),side*108,side*181,v-1,v+2,z)
        for u in range(108,182,18):
            x,y=view.p(side*u,v)
            D.rect(view.s,(92,51,43),(x-2,y-14,5,15))
            D.rect(view.s,(231,149,77),(x-2,y-14,3,13))
    else:
        for z in (3,8):view.strip((225,192,139),side*108,side*181,v-1,v+2,z)
        for u in range(108,182,8):
            x,y=view.p(side*u,v)
            D.rect(view.s,(115,75,65),(x-2,y-11,5,12))
            D.rect(view.s,(255,241,198),(x-2,y-13,4,12))
            D.line(view.s,(255,241,198),(x-1,y-14),(x,y-14))


def lamp(view,x,y):
    D.ellipse(view.s,(74,69,95),(x-6,y-3,13,5))
    D.rect(view.s,INK,(x-2,y-40,5,40))
    D.rect(view.s,(132,144,169),(x-1,y-40,2,38))
    D.rect(view.s,INK,(x-6,y-46,13,12))
    D.rect(view.s,(255,199,83),(x-4,y-44,9,8))
    D.rect(view.s,SNOW,(x-3,y-43,6,5))
    D.polygon(view.s,INK,[(x-8,y-45),(x,y-51),(x+8,y-45)])


def harvest(s,x,y):
    for dx,dy in [(-6,-9),(1,-11),(6,-9),(-2,-8)]:
        D.circle(s,INK,(x+dx,y+dy),4)
        D.circle(s,(219,37,40),(x+dx,y+dy),3)
        D.rect(s,(253,190,74),(x+dx-1,y+dy-2,2,2))
        D.rect(s,(71,143,54),(x+dx,y+dy-5,3,2))
    D.rect(s,INK,(x-10,y-8,21,10))
    for j in (-7,-3):
        D.rect(s,(229,159,81),(x-9,y+j,19,3))
    for j in (-8,6):D.rect(s,(146,77,45),(x+j,y-7,3,8))


def gardens(view,items,tree):
    zone=view.zone
    first=int((view.cam-330)//132)-3
    for i in range(first,first+9):
        for side in (-1,1):
            v=330+i*132+(66 if side>0 else 0)
            if zone==2:
                for j in range(3):
                    x,y=view.p(side*(215+j*62),v)
                    if -40<x<520 and -4<y<385:
                        items.append((v,0,lambda x=x,y=y,k=(i+j)%3:view.s.blit(block(k),(x-32,y-110))))
                x,y=view.p(side*102,v-46)
                items.append((v-46,0,lambda x=x,y=y:lamp(view,x,y)))
            else:
                for j,u in enumerate((191,) if zone==1 else (311,272,235)):
                    base=v+((i*37+j*53)%104) if zone!=1 else v+118
                    x,y=view.p(side*u,base)
                    if not (-35<x<515 and -6<y<351):continue
                    if zone in (1,4):sprite=plant(zone,i%2)
                    else:sprite=tree(2 if zone==3 and (i+j)%4 or i%5==0 else (i+j)%2)
                    items.append((base,0,lambda x=x,y=y,s=sprite:view.s.blit(s,(x-32,y-74))))
                if zone==3 and (i+side)%3:
                    x,y=view.p(side*173,v-56)
                    items.append((v-56,0,lambda x=x,y=y:harvest(view.s,x,y)))
                if zone in (0,3) and view.cam-60<v-42<view.cam+420:
                    items.append((v-42,0,lambda a=side,b=v-42:fence(view,a,b)))
