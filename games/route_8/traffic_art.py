"""The highway between towns, drawn with the same view and riders as the street."""
import math
import pygame
from functools import lru_cache
import towns
import road_events as events
import ride_art

import art
from traffic import HIGHWAY, LANES, LOCAL, PATCHES

D = pygame.draw
TRAILERS = [(232, 230, 222), (214, 96, 62), (74, 150, 170), (226, 180, 70)]


def roadside(view,first):
    zone=view.zone
    s=view.s
    s.fill(towns.LAWN[zone][0])
    for i in range(first,first+11):
        v=i*56
        if zone==1 and 27<=i<64:
            view.strip((27,134,181) if i%2 else (23,128,178),-380,380,v,v+56)
            for side in (-1,1):
                for j in range(28):
                    x,y=view.p(side*(125+(j*67+i*13)%229),v+(j*23)%56)
                    D.rect(s,((67,196,212),(136,232,222),(34,154,199))[j%3],
                           (x,y,3+(j*7+i)%17,1+j%2))
        else:
            if i%2:view.strip(towns.LAWN[zone][1],-380,380,v,v+56)
            for j in range(18):
                x,y=view.p((-1 if j%2 else 1)*(128+(j*43+i*17)%180),v+(j*17)%56)
                D.lines(s,towns.ACCENT[zone],False,[(x-3,y-2),(x,y),(x+2,y-3)])
    if zone==1:
        for v in (27*56,64*56):
            if view.cam-60<v<view.cam+420:
                view.strip((239,191,120),-380,380,v-10,v+10)
                view.strip((255,239,175),-380,380,v-3,v+3)
    elif zone==3:
        for side in (-1,1):
            for a in range(130,330,13):
                view.strip((139,87,48),a*side,(a+5)*side)
                view.strip((240,183,71),(a+6)*side,(a+9)*side)
    elif zone==2:
        for side in (-1,1):
            for a,col in [(129,art.INK),(133,(252,80,168)),(138,(54,231,239))]:
                view.strip(col,side*a,side*(a+3))


def ground(view, length):
    first = int(view.cam // 56) - 2
    roadside(view,first)
    view.strip((39,37,69),-126,126)
    view.strip((115,111,133),-120,120)
    road=[(71,72,102),(76,83,109),(47,46,76),(92,71,74),(103,119,150)][view.zone]
    view.strip(road,-HIGHWAY,HIGHWAY)
    for u in LANES:
        for dx in (-12,12):
            view.strip(art.shade(road,.92),u+dx-5,u+dx+5)
    for side in (-1,1):
        view.strip((255,233,197),side*104,side*107)
        view.strip((255,197,53),side*2,side*4)
        view.strip((28,31,62),side*118,side*123)
    for i in range(first,first+11):
        v=i*56
        for side in (-1,1):
            view.strip((222,219,218),side*53,side*55,v,v+25)
            for j in range(4):
                a=v+j*14
                view.strip((225,90,56) if j%2 else (248,224,175),side*109,side*115,a,a+14)
            for j in range(18):
                x,y=view.p(side*(7+(i*23+j*43)%94),v+(j*13)%56)
                D.rect(view.s,(90,90,120) if j%2 else (54,55,85),(x,y,2+j%4,1))
        if i%7==3:
            for u in LANES:
                sign=1 if u>0 else -1
                view.poly((146,147,161),[(u+dx,v+sign*dy) for dx,dy in
                    [(-2,-11),(2,-11),(2,2),(7,2),(0,14),(-7,2),(-2,2)]])
    for v in (150,length):
        if view.cam-60<v<view.cam+420:
            for i in range(-12,12):
                for j in range(2):
                    view.strip(art.CREAM if (i+j)%2 else art.INK,i*HIGHWAY/12,(i+1)*HIGHWAY/12,
                               v+j*8,v+j*8+8)


def scenery(view):
    s=view.s
    first=int(view.cam//90)-2
    for i in range(first+7,first-1,-1):
        for side in (-1,1):
            for n,u in enumerate((278,232,190)):
                v=i*90+(i*37+n*41+side*13)%80
                x,y=view.p(side*u,v)
                if view.zone==2:
                    s.blit(towns.block((i+n)%3),(x-32,y-110))
                    if n==2:towns.lamp(view,x-side*36,y)
                elif view.zone==0:
                    if n==1 and i%2==0:
                        s.blit(art.home(i%5,True,True,()),(x-44,y-110))
                    elif n!=1:s.blit(art.tree(i%2),(x-32,y-74))
                elif view.zone==3:
                    if n==2:towns.harvest(s,x-side*34,y)
                    if (i+n)%2==0:s.blit(art.tree(2),(x-32,y-74))
                elif view.zone==4 or not (1470<v<3600):
                    s.blit(towns.plant(view.zone,i%2),(x-32,y-74))
                elif n==1 and i%3==0:
                    a,b=round(x),round(y)
                    D.ellipse(s,(36,173,196),(a-14,b-3,30,7))
                    D.polygon(s,art.INK,[(a-12,b-4),(a+13,b-4),(a+8,b+1),(a-8,b+1)])
                    D.line(s,(249,89,64),(a-10,b-3),(a+11,b-3),2)
                    D.polygon(s,art.CREAM,[(a,b-27),(a,b-6),(a-10,b-6)])
                    D.polygon(s,(255,181,63),[(a+2,b-23),(a+2,b-6),(a+10,b-6)])
    for side in (-1,1):
        for i in range(int(view.cam//40)-1,int(view.cam//40)+12):
            v=i*40
            x,y=map(round,view.p(side*121,v))
            D.rect(s,art.INK,(x-3,y-13,6,14))
            D.rect(s,(147,160,188),(x-2,y-13,3,12))
            D.rect(s,(255,178,37),(x-2,y-13,4,4))
        for z,c,w in [(6,art.INK,6),(7,(119,133,166),4),(9,(223,231,217),2)]:
            view.strip(c,side*121-w//2,side*121+w//2,z=z)
        # Cantilevered signs are mounted outside the travel lanes.
        for i in range(int(view.cam//360)-1,int(view.cam//360)+3):
            x,y=map(round,view.p(side*126,i*360+side*45))
            D.rect(s,art.INK,(x-3,y-27,6,27))
            D.rect(s,(168,184,197),(x-2,y-27,2,26))
            D.line(s,art.INK,(x,y-24),(x+side*15,y-24),4)
            x+=side*15
            D.rect(s,art.INK,(x-16,y-40,32,24))
            D.rect(s,art.CREAM,(x-15,y-39,30,22))
            D.rect(s,(13,116,93),(x-14,y-38,28,20))
            D.rect(s,(27,66,121),(x-11,y-36,13,16))
            D.rect(s,(250,63,61),(x-11,y-36,13,4))
            for dy in (0,5):
                D.rect(s,art.CREAM,(x-8,y-31+dy,7,6),2)
            for j in range(5):
                for dx in (-j,j):
                    D.rect(s,art.CREAM,(x+8+dx,y-30+j,2,2))
            D.line(s,art.CREAM,(x+8,y-30),(x+8,y-22),2)


def coin(view,th,t):
    art.shadow(view,th.u,th.v,5)
    x,y=map(round,view.p(th.u,th.v,11))
    w=2+abs(round(((t*5+th.v/40)%2-1)*9))
    for extra,c in [(2,art.INK),(1,(234,121,25)),(0,(255,219,43))]:
        D.ellipse(view.s,c,(x-w//2-extra,y-6-extra,w+extra*2,12+extra*2))
    if w>7:
        D.ellipse(view.s,(200,96,28),(x-3,y-4,7,9),1)
        D.line(view.s,art.CREAM,(x,y-2),(x,y+2),2)
    if w>=10:
        D.line(view.s,art.CREAM,(x+3,y-9),(x+3,y-3))
        D.line(view.s,art.CREAM,(x,y-6),(x+6,y-6))


def wheel(s,x,y):
    for w,h,c in [(10,15,art.INK),(6,10,(113,124,154)),(4,7,(217,226,223)),(2,4,art.DARK)]:
        D.ellipse(s,c,(x-w//2,y-h//2,w,h))


def truck(view,th):
    s,u,v=view.s,th.u,th.v
    c=TRAILERS[th.colour]
    cab=art.CARS[(th.colour+1)%4]
    def block(a,b,h,color):
        view.poly(art.shade(color,.64),[(u+17,v+a,7),(u+17,v+b,7),(u+17,v+b,h),(u+17,v+a,h)],art.INK)
        view.poly(color,[(u-17,v+a,7),(u+17,v+a,7),(u+17,v+a,h),(u-17,v+a,h)],art.INK)
        view.poly(art.shade(color,1.13),[(u-17,v+a,h),(u+17,v+a,h),(u+17,v+b,h),(u-17,v+b,h)],art.INK)
    view.strip((37,35,63),u-19,u+19,v-50,v+49)
    block(21,48,31,cab)
    view.poly(art.DARK,[(u+17,v+a,z) for a,z in [(28,17),(45,17),(45,29),(28,29)]],art.INK)
    D.line(s,(111,216,244),view.p(u+17,v+31,20),view.p(u+17,v+41,27),2)
    block(-46,20,46,c)
    for dv in range(-41,20,6):
        D.line(s,art.shade(c,.48),view.p(u+17,v+dv,10),view.p(u+17,v+dv,44))
        D.line(s,art.shade(c,.86),view.p(u+17,v+dv+2,10),view.p(u+17,v+dv+2,44))
    for z,col in [(24,art.DARK),(28,(255,167,39)),(32,art.CREAM)]:
        D.line(s,col,view.p(u+17,v-45,z),view.p(u+17,v+19,z),3)
    for dv in (-35,-20,34):
        wheel(s,*map(round,view.p(u+17,v+dv,6)))
    for dv in (-42,15):
        D.line(s,art.shade(c,.77),view.p(u-16,v+dv,46),view.p(u+16,v+dv,46),2)
    for du in (-9,-4,1):
        view.strip(art.DARK if du!=1 else (247,86,48),u+du,u+du+3,v-40,v+13,46)
    x,y=map(round,view.p(u,v-46,46))
    for dx in (-15,1):
        D.rect(s,art.shade(c,.62),(x+dx,y+3,15,25))
        D.rect(s,c,(x+dx+1,y+4,13,22))
        D.rect(s,art.DARK,(x+dx+7,y+4,2,23))
        D.rect(s,art.CREAM,(x+dx+7,y+4,1,22))
        D.rect(s,art.INK,(x+dx+4,y+20,7,2))
    D.rect(s,art.INK,(x-17,y+30,35,9))
    for dx in (-14,8):
        D.rect(s,(255,37,59),(x+dx,y+31,7,4))
        D.rect(s,(255,180,77),(x+dx,y+31,3,2))
    D.rect(s,art.CREAM,(x-3,y+32,7,3))
    D.rect(s,(155,170,193),(x-17,y+37,35,2))


def car(view,th):
    # Front ends have bright lamps and long hoods. Same-direction traffic
    # shows the rear glass, a spoiler, and paired red brake lights.
    s=view.s
    x,y=map(round,view.p(th.u,th.v))
    c=art.CARS[th.colour]
    incoming=th.kind in ("car","police","runner")
    if th.kind=="police":c=(231,238,245)
    def panel(color,pts):
        points=[(x+a,y+b) for a,b in pts]
        D.polygon(s,color,points)
        D.polygon(s,art.INK,points,1)
    def bar(color,a,b,w,h):
        D.rect(s,color,(x+a,y+b,w,h))
    view.strip((40,38,64),th.u-17,th.u+17,th.v-29,th.v+26)
    panel(art.shade(c,.59),[(3,15),(27,-22),(27,-34),(3,3)])
    panel(c,[(-27,3),(-3,-34),(27,-34),(3,3)])
    for a,b in ((7,8),(23,-17)):wheel(s,x+a,y+b)
    panel(art.shade(c,.72),[(-27,3),(3,3),(3,15),(-27,15)])
    panel(art.shade(c,.7),[(7,-4),(23,-29),(16,-35),(4,-18)])
    panel(art.DARK,[(9,-10),(21,-29),(16,-32),(6,-18)])
    D.line(s,(124,197,219),(x+10,y-15),(x+17,y-26))
    panel(art.shade(c,1.23),[(-19,-18),(-8,-35),(16,-35),(5,-18)])
    panel((41,51,98),[(-21,-5),(-19,-18),(5,-18),(8,-5)])
    panel((70,157,204) if incoming else (60,91,152),[(-19,-8),(-17,-17),(3,-17),(5,-8)])
    D.line(s,(184,243,252),(x-14,y-9),(x-9,y-16),2)
    bar(art.INK,7,-10,5,3)
    if th.colour in (0,1):
        for a in (-11,-6):
            D.line(s,art.CREAM,(x+a,y-20),(x+a+8,y-33),2)
            if incoming:D.line(s,art.CREAM,(x+a-11,y+1),(x+a-8,y-4),2)
    bar(art.INK,-26,5,29,7)
    bar((171,183,208),-26,13,29,2)
    bar(art.CREAM,-15,11,7,3)
    if incoming:
        for a in (-25,-5):
            bar((255,177,50),a,5,7,6)
            bar((255,255,198),a,5,6,4)
        bar((122,126,150),-16,7,9,1)
        bar((122,126,150),-16,9,9,1)
    else:
        bar(art.INK,-26,-3,31,4)
        bar(art.shade(c,1.25),-25,-3,29,2)
        for a in (-25,-6):
            bar((255,32,54),a,6,8,5)
            bar((255,149,84),a,6,7,2)


def local_hazard(view,th,t):
    s=view.s
    x,y=view.p(th.u,th.v)
    k=th.kind
    ink=art.INK
    if k in PATCHES:
        rim,fill,glint={
            "wash":((37,111,167),(42,193,218),(211,255,248)),
            "oil":((17,16,40),(39,30,74),(185,90,195)),
            "slush":((75,135,186),(154,205,232),(248,252,255)),
            "mud":((77,43,43),(147,81,47),(223,137,60)),
            "leaves":((115,51,36),(192,87,33),(253,190,51))}[k]
        for a,b,w in [(-9,1,12),(6,-3,15),(3,4,11)]:
            D.ellipse(s,rim,(x+a-w,y+b-7,w*2,15))
            D.ellipse(s,fill,(x+a-w+1,y+b-6,w*2-2,12))
        for i in range(7):
            a,b=x-15+i*4,y+(i*7)%10-4
            if k=="leaves":
                D.polygon(s,glint,[(a-3,b),(a,b-4),(a+4,b),(a+1,b+3)])
            else:
                D.line(s,glint,(a,b),(a+5,b-2),2)
                if k=="oil":D.line(s,(57,181,192),(a,b+2),(a+4,b+1))
        return
    D.ellipse(s,(36,30,58),(x-13,y-4,26,8))
    if th.phase<1:
        c=(255,188,40) if int(t*7)%2 else (255,80,45)
        D.ellipse(s,c,(x-14,y-6,28,12),2)
        D.polygon(s,ink,[(x,y-43),(x-10,y-25),(x+10,y-25)])
        D.polygon(s,c,[(x,y-40),(x-8,y-26),(x+8,y-26)])
        D.rect(s,ink,(x-1,y-35,3,5))
        D.rect(s,ink,(x-1,y-29,3,2))
    if k=="rock":
        if th.phase==0:return
        y-=round(72*(1-th.phase**2))
        s.blit(rock(),(x-12,y-21))
    elif k=="bollard":
        h=round(22*th.phase)
        D.rect(s,ink,(x-9,y-h-2,18,h+3))
        for j in range(0,h,4):
            D.rect(s,(255,174,26) if j%8==0 else (52,48,72),(x-7,y-j-3,14,4))
        D.ellipse(s,(255,69,71),(x-7,y-h-3,14,5))
        D.line(s,art.CREAM,(x-4,y-h-2),(x+3,y-h-2))
    elif k=="buoy":
        y-=round(abs(math.sin(t*6))*5)
        D.polygon(s,ink,[(x-11,y),(x-5,y-20),(x+5,y-20),(x+11,y)])
        D.polygon(s,(250,79,39),[(x-9,y-1),(x-4,y-19),(x+4,y-19),(x+9,y-1)])
        D.rect(s,art.CREAM,(x-6,y-12,13,5))
        D.circle(s,ink,(x,y-22),4)
        D.circle(s,(255,212,45),(x,y-22),2)
    else:
        barrel=k=="barrel"
        for r,c in [(11,ink),(9,(211,129,57) if barrel else (85,86,117)),
                    (7,(138,65,37) if barrel else ink),(4,(239,173,66) if barrel else (88,86,112))]:
            D.circle(s,c,(x,y-10),r)
        for i in range(4):
            a=th.u/10+i*math.pi/2
            D.circle(s,art.CREAM,(x+round(8*math.cos(a)),y-10+round(8*math.sin(a))),1)


@lru_cache(1)
def rock():
    s=pygame.Surface((24,22),pygame.SRCALPHA)
    D.polygon(s,art.INK,[(0,14),(4,4),(14,0),(22,7),(23,17),(17,21),(4,21)])
    D.polygon(s,(99,90,117),[(2,14),(6,5),(14,2),(21,8),(20,17),(16,19),(5,18)])
    D.polygon(s,(160,165,196),[(2,14),(6,5),(14,2),(18,8),(9,9)])
    D.polygon(s,towns.SNOW,[(4,8),(6,4),(14,1),(20,6),(13,5),(9,8)])
    return s


def draw_thing(view,th,t):
    if th.kind in events.SPECIAL:ride_art.item(view,th,t)
    elif th.kind in ("runner","police"):
        car(view,th)
        if th.kind=="police":
            x,y=view.p(th.u,th.v)
            for i in range(2):
                D.rect(view.s,((255,44,57),(48,164,255))[(int(t*9)+i)%2],(x-10+i*9,y-29,9,5))
    elif th.kind in LOCAL:local_hazard(view,th,t)
    elif th.kind=="coin":coin(view,th,t)
    elif th.kind=="truck":truck(view,th)
    elif th.kind in ("parked","car"):car(view,th)
    else:art.thing(view,th,t)


def road(surface, route, cam, t):
    if route.detour is not None:
        if route.stage.index:
            import bonus_art
            return bonus_art.draw(surface,route)
        return ride_art.bonus(surface,route,t)
    view = art.View(surface, cam)
    view.zone=route.destination
    ground(view, route.length)
    scenery(view)
    items = []
    if route.night:ride_art.lights(view,route)
    if route.riders and route.rival and not route.race_result:
        import arcade_ui as ui
        rival=route.rival
        def competitor():
            art.rider(view,rival,t)
            x,y=view.rider_pos(rival)
            ui.label(surface,"RIVAL",x,y-47,ui.GOLD)
        items.append((route.rival_v,3,competitor))
    for th in route.things:
        if not th.gone and cam - 90 < th.v < cam + 450:
            depth = 10 ** 9 if th.kind in PATCHES or th.kind in ("pothole","ramp","exit") else th.v
            if th.kind=="skycoin":depth=th.v-60
            items.append((depth, 2, lambda th=th: draw_thing(view, th, t)))
    for r in route.riders:
        items.append((cam + r.lead - (100 if r.launch else 0), 3, lambda r=r: ride_art.rider(view, r, t)))
    for _, _, draw in sorted(items, key=lambda i: (-i[0], i[1])):
        draw()
    return view
