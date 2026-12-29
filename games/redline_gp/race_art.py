'''Native pixel art for Redline GP. Build the scenery once per circuit.'''
import math
import random
from functools import lru_cache
import pygame as pg

D=pg.draw
INK=(12,11,29)
WHITE=(255,248,222)
PINK=(255,57,119)
ICE=(87,232,255)
RED=(245,38,55)
GOLD=(255,201,61)


def tile(w,h):
    return pg.Surface((w,h),pg.SRCALPHA)


def mix(a,b,k):
    return tuple(round(i+(j-i)*k) for i,j in zip(a,b))


def car(body,stripe,lean=0):
    s=tile(100,56)
    dark=mix(body,INK,.52)
    shine=mix(body,WHITE,.42)
    steel=(138,157,189)
    def box(c,x,y,w,h):
        D.rect(s,c,(x,y,w,h))
    def line(c,x,y,u,v,n=1):
        D.line(s,c,(x,y),(u,v),n)
    def panel(c,points):
        D.polygon(s,c,points)
        D.polygon(s,INK,points,1)
    z=lean*8
    m=50+z
    D.ellipse(s,(5,6,28,135),(1,43,98,13))
    D.ellipse(s,(4,5,17,205),(8,46,84,9))
    for side in (-1,1):
        x=m+side*29
        D.rect(s,INK,(x-8,13,16,24),border_radius=4)
        box((47,48,67),x-6,15,12,6)
        box(steel,x-5,15,9,1)
        line(INK,x,28,50,25,4)
        line(steel,x,27,50,24)
        line(INK,m+side*9,21,m+side*18,14,2)
        box(INK,m+side*18-4,11,9,5)
        box(body,m+side*18-3,12,7,3)
        box(stripe,m+side*18-2,12,5,1)
    panel(dark,[(m-12,15),(m+12,15),(81,29),(77,44),(23,44),(19,29)])
    panel(body,[(m-9,14),(m+9,14),(69,34),(61,43),(39,43),(31,34)])
    D.circle(s,INK,(m,11),10)
    D.circle(s,stripe,(m,10),8)
    D.circle(s,WHITE,(m-2,8),5)
    box(INK,m-8,9,16,5)
    box((42,108,158),m-7,9,11,3)
    box(ICE,m-5,9,5,2)
    box(body,m-6,15,12,2)
    box(INK,m-3,0,7,3)
    box(RED,m-2,0,5,1)
    for side in (-1,1):
        line(shine,50+side*17,34,m+side*11,17,2)
        for y in (32,37,42):
            line(INK,50+side*27,y-4,50+side*5,44,3)
            line(steel,50+side*26,y-5,50+side*6,43)
        x=1 if side==-1 else 74
        D.rect(s,INK,(x,23,25,31),border_radius=5)
        D.rect(s,(35,35,54),(x+2,25,21,25),border_radius=4)
        box((54,55,74),x+3,26,19,9)
        box((98,101,122),x+5,26,15,2)
        for a in (6,12,18):
            line(INK,x+a,26,x+a,51,2)
            line((69,74,94),x+a+1,29,x+a+1,41)
        box((196,125,39),x+2,30,1,11)
        box((90,86,109),x+21,28,1,16)
        line(INK,50+side*16,28,50+side*11,43,4)
        line(steel,50+side*16,29,50+side*11,41)
    panel(INK,[(27,43),(73,43),(70,51),(30,51)])
    for x in range(31,72,5):box((76,78,96),x,44,2,6)
    for x in (40,60):
        D.circle(s,steel,(x,38),4)
        D.circle(s,INK,(x,38),3)
        D.circle(s,(150,53,35),(x,39),1)
    box(INK,45,34,10,12)
    box((185,19,52),46,36,8,8)
    box((255,76,42),47,37,6,5)
    box(WHITE,48,37,4,2)
    # Rear aerofoil and livery.
    panel(INK,[(14,16),(85,16),(82,31),(17,31)])
    box(dark,17,19,66,10)
    box(body,18,18,64,9)
    box(shine,18,18,64,2)
    for x in (14,80):
        box(INK,x,14,6,19)
        box(body,x+1,15,4,15)
        box(stripe,x+1,16,4,5)
    for sign in (-1,1):
        for w in range(3):
            x=50+sign*(13+w*6)
            line(stripe,x,22,x-sign*4,26,3)
        box(stripe,21 if sign<0 else 75,22,4,5)
    box(INK,43,21,14,7)
    for x in (44,48,52):
        line(WHITE,x,26,x+3,22,2)
    box(steel,25,30,50,1)
    return s


def palm():
    s=tile(82,110)
    for i in range(17):
        x=37+i*i//29
        y=105-i*5
        D.rect(s,(66,39,50),(x-4,y,9,6))
        D.rect(s,(181,103,65),(x-3,y,5,5))
        D.rect(s,(251,171,82),(x-3,y,3,2))
    for dx,dy in [(-32,-22),(26,-18),(-45,9),(35,7),(-30,34),(23,28),(-10,36)]:
        a,b=46+dx,26+dy
        u,v=46+dx//2,26+dy//2-13
        D.polygon(s,(12,64,57),[(45,26),(u,v-6),(a,b),(u,v+11)])
        D.polygon(s,(29,137,75),[(45,26),(u,v-5),(a,b),(u,v+5)])
        D.lines(s,(161,221,85),False,[(45,26),(u,v-5),(a,b)],2)
        for j in range(3):
            x=u+(a-u)*j//4
            y=v+(b-v)*j//4
            D.line(s,(13,89,67),(x,y+3),(x-3,y+11),2)
    for x,y in [(44,28),(49,28),(46,33)]:D.circle(s,(109,62,47),(x,y),4)
    return s


def pine():
    s=tile(62,112)
    D.rect(s,(71,46,49),(27,74,8,38))
    for y,w in ((95,31),(78,28),(61,24),(45,19),(29,13)):
        for h,c in [(0,(12,45,53)),(-5,(17,87,73)),(-12,(51,133,103)),(-18,(128,185,142))]:
            D.polygon(s,c,[(31,max(0,y-47)),(31+w,y+h),(40,y-6+h),(36,y+3+h),
                           (27,y-2+h),(18,y+2+h),(19,y-7+h),(31-w,y+h)])
    return s


def mesa():
    s=tile(106,82)
    pts=[(0,82),(8,60),(23,51),(29,16),(36,16),(38,5),(76,5),(80,32),(86,32),(90,61),(106,82)]
    D.polygon(s,(103,45,61),pts)
    D.polygon(s,(197,79,46),pts[:7]+[(64,11),(62,48),(47,55),(36,81)])
    D.polygon(s,(255,149,65),[(0,82),(12,62),(30,55),(36,17),(41,8),(57,6),(49,56)])
    for j in range(7):
        D.rect(s,(143,57,47),(35-j,21+5*j,20+j*2,2))
    return s


def tower():
    s=tile(64,145)
    for x,y,w,c in [(9,21,44,(46,31,76)),(20,7,34,(30,22,52)),(0,63,62,(28,24,57))]:
        D.rect(s,c,(x,y,w,145-y))
        D.rect(s,PINK,(x,y,w,2))
        D.rect(s,ICE,(x,y,2,145-y))
        for j in range(y+6,141,7):
            for i in range(x+5,x+w-4,7):
                D.rect(s,((96,78,151),GOLD,ICE,(43,40,81))[(i*7+j//4)%4],(i,j,4,3))
    D.line(s,PINK,(32,0),(32,9))
    return s


def lamp():
    s=tile(50,119)
    D.rect(s,(20,19,41),(22,22,7,97))
    D.rect(s,(102,105,148),(23,27,2,92))
    for r in range(24,4,-1):D.circle(s,(255,83,178,180-r*7),(25,24),r)
    D.rect(s,PINK,(12,19,26,9))
    D.rect(s,WHITE,(15,21,20,5))
    return s



class Panorama:
    '''Three seamless parallax strips, with the horizon aligned in split screen.'''
    def __init__(self,key):
        self.key=key
        self.sky=pg.Surface((480,160))
        hi,mid,lo={
            "harbour":((21,73,180),(39,166,235),(255,234,172)),
            "dust":((85,42,131),(240,90,64),(255,214,104)),
            "pines":((45,74,141),(95,170,219),(253,237,207)),
            "neon":((8,6,32),(51,22,103),(254,67,145))}[key]
        for y in range(160):
            c=mix(hi,mid,y/96) if y<96 else mix(mid,lo,(y-96)/64)
            self.sky.fill(c,(0,y,480,1))
        rng=random.Random(83)
        night=key=="neon"
        if night:
            for i in range(140):
                self.sky.set_at((rng.randrange(480),rng.randrange(120)),rng.choice((WHITE,ICE,(137,102,205))))
        cx=136 if key in ("dust","harbour") else 322
        cy=101 if key=="dust" else 91
        sun=(255,240,141) if not night else (240,205,255)
        radius=29 if key=="dust" else 15
        for r in range(radius+17,radius,-1):
            D.circle(self.sky,mix(self.sky.get_at((cx,cy))[:3],sun,(radius+17-r)/40),(cx,cy),r)
        for j in range(-radius,radius+1):
            w=int(math.sqrt(radius**2-j*j))
            if key!="dust" or j<4 or j%5<4:
                D.line(self.sky,mix(WHITE,sun,(j+radius)/(2*radius)),(cx-w,cy+j),(cx+w,cy+j))
        self.layers=[tile(960,128) for _ in range(3)]
        clouds,far,near=self.layers
        if not night:
            for i in range(15):
                x=i*64+14
                y=rng.randrange(24,68)
                for j in range(5):
                    r=rng.randrange(4,13)
                    for off,c in [(3,mix(mid,lo,.65)),(0,mix(lo,WHITE,.7))]:
                        D.ellipse(clouds,c,(x+9*j-r,y-r+off,r*2,r+4))
                D.line(clouds,lo,(x-12,y+6),(x+50,y+6),2)
        if key in ("pines","harbour"):
            for i in range(16):
                x=i*60+30+rng.randint(-15,15)
                y=rng.randint(42,84) if key=="pines" else rng.randint(83,107)
                for a in (x,x-960,x+960):
                    D.polygon(far,(76,107,153),[(a-90,128),(a,y),(a+83,128)])
                    D.polygon(far,(122,157,186),[(a-90,128),(a,y),(a-15,y+34),(a-8,y+32),(a-30,128)])
                    if key=="pines":
                        D.polygon(far,(195,223,242),[(a-31,y+30),(a,y),(a+23,y+23),(a+9,y+18),(a+10,y+31),(a-5,y+18)])
                        D.polygon(far,WHITE,[(a-25,y+24),(a,y),(a-4,y+15),(a-15,y+18)])
            if key=="pines":
                for x in range(0,961,4):
                    y=int(102+8*math.sin(x*math.tau/240))+rng.randint(-6,6)
                    D.polygon(near,(27,75,83),[(x-10,128),(x,y),(x+10,128)])
        if key=="dust":
            for i in range(12):
                x=i*80+rng.randint(0,9)
                h=rng.randint(20,65)
                far.blit(pg.transform.scale(mesa(),(75,h)),(x,128-h))
            for i in range(0,960,4):
                y=113+int(8*math.cos(i*math.tau/160))
                D.line(near,(145,60,55),(i,128),(i,y),5)
        if night or key=="harbour":
            for layer in (far,near) if night else (near,):
                x=0
                while x<960:
                    w=rng.randrange(9,27)
                    h=rng.randint(18,75 if layer is far else 50) if night else rng.randint(10,36)
                    y=128-h
                    c=rng.choice(((40,31,92),(60,35,107))) if layer is far else (20,18,51)
                    if not night:c=rng.choice(((144,171,194),(255,220,183),(233,242,226)))
                    D.rect(layer,c,(x,y,w,h))
                    D.rect(layer,mix(c,INK,.32),(x+w-5,y,5,h))
                    accent=rng.choice((PINK,ICE,GOLD)) if night else (101,107,148)
                    D.line(layer,accent,(x,y),(x+w-1,y))
                    if h>44:
                        D.line(layer,c,(x+5,y-10),(x+5,y))
                        D.circle(layer,RED,(x+5,y-10),1)
                    for j in range(y+4,126,5):
                        for i in range(x+2,x+w-4,5):
                            if rng.random()<.67:D.rect(layer,accent,(i,j,3,2))
                    x+=w+rng.randrange(1,6)
            if not night:
                near.fill((21,125,180),(0,117,960,11))
                for _ in range(200):
                    D.rect(near,(98,209,227),(rng.randrange(960),rng.randrange(118,128),rng.randrange(3,20),1))
                for x in range(48,960,120):
                    D.polygon(near,WHITE,[(x,97),(x,119),(x-14,119)])
                    D.polygon(near,RED,[(x+2,103),(x+2,119),(x+12,119)])
                    D.line(near,INK,(x-14,121),(x+12,121),2)
        self.small=[pg.transform.scale(s,(960,80)) for s in self.layers]

    def draw(self,s,horizon,swing):
        s.blit(self.sky,(0,horizon-160))
        for layer,speed in zip(self.small if s.get_height()<200 else self.layers,(.22,.53,1)):
            x=-int(swing*speed)%960
            for pos in (x-960,x):
                s.blit(layer,(pos,horizon-layer.get_height()))


@lru_cache(1)
def logo():
    s=tile(384,63)
    # Forward slant, cut corners and two-tone enamel on the face of each letter.
    glyphs={
        "R": (32,[(0,0),(26,0),(32,6),(32,21),(25,26),(32,40),(20,40),(13,27),(10,27),(10,40),(0,40)],
              [(10,8),(21,8),(22,10),(22,16),(20,18),(10,18)]),
        "E": (30,[(0,0),(30,0),(30,9),(10,9),(10,16),(27,16),(27,24),(10,24),(10,31),(30,31),(30,40),(0,40)],[]),
        "D": (33,[(0,0),(25,0),(33,8),(33,32),(25,40),(0,40)],
              [(10,9),(20,9),(23,12),(23,28),(20,31),(10,31)]),
        "L": (26,[(0,0),(10,0),(10,30),(26,30),(26,40),(0,40)],[]),
        "I": (11,[(0,0),(11,0),(11,40),(0,40)],[]),
        "N": (34,[(0,0),(11,0),(24,21),(24,0),(34,0),(34,40),(23,40),(10,19),(10,40),(0,40)],[]),
        "G": (35,[(7,0),(35,0),(35,9),(12,9),(10,12),(10,29),(12,31),(25,31),(25,24),(19,24),(19,16),
                  (35,16),(35,40),(7,40),(0,33),(0,7)],[]),
        "P": (33,[(0,0),(27,0),(33,6),(33,21),(26,28),(10,28),(10,40),(0,40)],
              [(10,9),(21,9),(23,11),(23,17),(21,19),(10,19)])}
    for i in range(4):
        x=5+i*9
        y=10+10*i
        D.polygon(s,INK,[(x,y-2),(374,y-2),(370,y+9),(x+8,y+9)])
        D.polygon(s,(WHITE,GOLD,RED,(165,20,60))[i],[(x+5,y),(370,y),(368,y+6),(x+10,y+6)])
    for layer in range(2):
        x=55
        for ch in "REDLINEGP":
            w,outer,hole=glyphs[ch]
            if ch=="G":x+=8
            def skew(points):
                return [(x+a-b//3,7+b) for a,b in points]
            pts=skew(outer)
            if not layer:
                for off,c,n in [(6,INK,8),(4,(59,47,97),6),(0,INK,7)]:
                    shape=[(u,v+off) for u,v in pts]
                    D.polygon(s,c,shape)
                    D.lines(s,c,True,shape,n)
            else:
                colors=((255,211,68),(255,115,36),(211,16,47),(255,44,41)) if ch in "GP" else (
                    (255,254,241),(194,229,255),(104,151,206),(175,211,252))
                for y,c in zip((7,17,27,36),colors):
                    s.set_clip((0,y,384,10))
                    D.polygon(s,c,pts)
                s.set_clip(None)
                D.lines(s,WHITE if ch not in "GP" else GOLD,True,pts)
                if hole:D.polygon(s,INK,skew(hole))
            x+=w+4
    return s


@lru_cache(40)
def frame(w,h,alpha):
    s=tile(w,h)
    cut=min(9,h//3)
    D.polygon(s,(*INK,max(alpha,211)),[(0,0),(w-1,0),(w-1,h-cut),(w-cut,h-1),(0,h-1)])
    D.lines(s,(82,98,136),False,[(0,h-1),(w-cut,h-1),(w-1,h-cut),(w-1,1)])
    D.rect(s,RED,(0,0,w-2,2))
    D.rect(s,(255,136,81),(0,0,w//3,1))
    if h>25:
        for i in (5,11,17):
            D.line(s,RED,(w-i,2),(w-i-3,6),3)
    return s


def dashboard(app,me,bottom):
    s=app.screen
    x,y=354,bottom-44
    app.panel((x,y,120,39),211)
    D.polygon(s,RED,[(x+3,y+4),(x+33,y+4),(x+26,y+28),(x+3,y+28)])
    app.text(str(me.gear),26,WHITE,(x+16,y+17))
    app.text(str(int(me.v*3.6)),34,WHITE,(x+79,y+17),"midright")
    app.text("KM/H",16,ICE,(x+81,y+20),"midleft")
    lit=round(me.revs*16) if me.v>1 else 0
    for i in range(16):
        c=(64,238,177) if i<10 else GOLD if i<14 else RED
        a=x+5+i*6.7
        D.polygon(s,c if i<lit else (52,56,85),[(a,y+35),(a+2,y+30),(a+7,y+30),(a+5,y+35)])


@lru_cache(1)
def grid_pair():
    return [pg.transform.scale(car(c,trim,lean),(144,81)) for c,trim,lean in
            [((237,32,48),GOLD,1),((35,105,228),ICE,-1)]]


def title_backdrop(s,t):
    for j,img in enumerate(grid_pair()):
        x=3+j*330
        s.blit(img,(x,158))
        D.rect(s,(255,90,31) if int(t*3)%2 else (151,24,41),(x+68,211,9,7))
    s.blit(logo(),(48,1))
    for i in range(3):
        radius=int(6*max(0,math.sin(t*2+i*2))**14)
        if radius:
            x,y=((110,9),(268,47),(369,11))[i]
            D.line(s,WHITE,(x-radius,y),(x+radius,y))
            D.line(s,WHITE,(x,y-radius),(x,y+radius))
    s.fill(INK,(0,247,480,23))
    s.fill(RED,(0,247,480,2))
    for dx in (-4,420):
        for i in range(8):
            for j in range(3):
                if (i+j)%2:D.rect(s,WHITE,(dx+i*8,250+j*8,8,8))
