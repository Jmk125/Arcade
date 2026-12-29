'''Route 8's low-resolution arcade lettering, attract screen and overlays.'''
from functools import lru_cache
import math
import random

import pygame as pg

import art
import towns
from rules import BAG, Rider
from traffic import Traffic

D = pg.draw
NAVY = (13, 13, 44)
BLUE = (36, 44, 103)
SKY = (81, 204, 255)
WHITE = (255, 250, 221)
GOLD = (255, 210, 47)
RED = (255, 81, 74)
MINT = (82, 244, 190)

# Five vertical strips per glyph, low bit at the top.
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 /:!+-.'", (
    "7e0909097e","7f49494936","3e41414122","7f4141221c","7f49494941","7f09090901",
    "3e41415172","7f0808087f","41417f4141","2040413f01","7f08142241","7f40404040",
    "7f020c027f","7f0408107f","3e4141413e","7f09090906","3e4151215e","7f09192946",
    "2649494932","01017f0101","3f4040403f","1f2040201f","7f2018207f","6314081463",
    "0304780403","6151494543","3e5149453e","00427f4000","6251494946","2241494936",
    "1814127f10","2745454539","3e49494930","0161090503","3649494936","064949493e",
    "0000000000","6010080403","0000360000","00005f0000","08083e0808","0808080808",
    "0000600000","0000030000")))
FONT["?"]="0201510906"
FONT[","]="0040300000"


@lru_cache(256)
def lettering(text, color, scale):
    s = pg.Surface((len(text)*6*scale, 7*scale), pg.SRCALPHA)
    for i, char in enumerate(text):
        for x, bits in enumerate(bytes.fromhex(FONT[char])):
            for y in range(7):
                if bits & (1 << y):
                    D.rect(s, color, ((i*6+x)*scale, y*scale, scale+(scale>1), scale))
    return s


def label(s, text, x, y, color=WHITE, scale=1, anchor="center"):
    img = lettering(str(text).upper(), color, scale)
    s.blit(img, img.get_rect(**{anchor:(x,y)}))


def shape(s, rect, color, cut=4):
    x,y,w,h = rect
    a,b = x+w-1,y+h-1
    D.polygon(s,color,[(x+cut,y),(a-cut,y),(a,y+cut),(a,b-cut),
                       (a-cut,b),(x+cut,b),(x,b-cut),(x,y+cut)])


def panel(s, rect, color=SKY):
    r = pg.Rect(rect)
    shape(s,r.move(2,3),NAVY)
    shape(s,r,NAVY)
    shape(s,r.inflate(-2,-2),color)
    shape(s,r.inflate(-4,-4),BLUE)
    shape(s,r.inflate(-8,-8),(20,22,60))
    D.line(s,WHITE,(r.x+6,r.y+1),(r.x+r.w//3,r.y+1))


def options(app, items, y):
    s=app.screen
    for i, item in enumerate(items):
        cy=y+(22 if len(items)==5 else 23)*i
        if app.i==i:
            shape(s,(144,cy-10,192,21),(216,70,41))
            shape(s,(144,cy-10,192,19),GOLD)
            D.line(s,WHITE,(149,cy-9),(330,cy-9))
            for side in (-1,1):
                x=240+side*(87+round(2*math.sin(app.t*9)))
                D.polygon(s,NAVY,[(x,cy-6),(x-side*6,cy),(x,cy+5)])
            label(s,item,240,cy,NAVY,2)
        else:
            label(s,item,240,cy,WHITE,2)


# Outlined, forward-slanted chrome letters. Cutouts use the same shear.
LETTERS = [
    (0, [(0,0),(32,0),(40,7),(40,22),(32,29),(42,48),(26,48),(17,31),(13,31),(13,48),(0,48)],
     [[(13,10),(25,10),(27,12),(27,18),(25,20),(13,20)]]),
    (45, [(8,0),(34,0),(42,8),(42,40),(34,48),(8,48),(0,40),(0,8)],
     [[(15,11),(27,11),(29,13),(29,35),(27,37),(15,37),(13,35),(13,13)]]),
    (92, [(0,0),(13,0),(13,35),(15,37),(26,37),(28,35),(28,0),(41,0),(41,40),(33,48),(8,48),(0,40)], []),
    (137, [(0,0),(40,0),(40,12),(27,12),(27,48),(13,48),(13,12),(0,12)], []),
    (181, [(0,0),(39,0),(39,11),(13,11),(13,19),(35,19),(35,29),(13,29),(13,37),(39,37),(39,48),(0,48)], []),
    (239, [(9,-7),(40,-7),(49,2),(49,17),(42,24),(49,30),(49,46),(40,55),(9,55),(0,46),(0,30),(7,24),(0,17),(0,2)],
     [[(15,y),(18,y-3),(31,y-3),(34,y),(34,y+7),(31,y+10),(18,y+10),(15,y+7)] for y in (8,35)])]


@lru_cache(1)
def logo():
    s=pg.Surface((416,96),pg.SRCALPHA)
    for side in (-1,1):
        for j in range(3):
            a=208+side*(204-j*13)
            b=208+side*108
            y=28+j*13
            D.polygon(s,NAVY,[(a,y),(b,y),(b,y+12),(a-side*12,y+12)])
            D.polygon(s,(WHITE,GOLD,RED)[j],[(a-side*6,y+2),(b,y+2),(b,y+9),(a-side*13,y+9)])
    for c,w,h in [(NAVY,86,92),(WHITE,80,86),(RED,76,82),((166,24,63),70,76)]:
        shape(s,(327-w//2,46-h//2,w,h),c,14)
    for width,dy,color in [(9,6,NAVY),(7,4,(61,51,133)),(7,0,NAVY)]:
        for x,outer,holes in LETTERS:
            pts=[(69+x+u-v//4,21+v+dy) for u,v in outer]
            D.polygon(s,color,pts)
            D.lines(s,color,True,pts,width)
    for x,outer,holes in LETTERS:
        ramp = ([WHITE,(255,247,130),GOLD,(248,99,33),(255,143,34),GOLD,WHITE] if holes and x>220
                else [WHITE,(192,244,255),(96,196,255),(49,78,198),(68,137,246),SKY,WHITE])
        tile=pg.Surface((80,72),pg.SRCALPHA)
        def path(points):
            return [(16+u-v//4,9+v) for u,v in points]
        D.polygon(tile,WHITE,path(outer))
        lo,hi=(-7,55) if x>220 else (0,48)
        for y in range(lo,hi+1):
            idx=sum((y-lo)/(hi-lo)>=threshold for threshold in (.1,.32,.48,.55,.73,.96))
            tile.fill(ramp[idx],(0,y+9,80,1),pg.BLEND_RGB_MULT)
        D.lines(tile,WHITE,True,path(outer))
        for hole in holes:
            D.polygon(tile,NAVY,path(hole))
        s.blit(tile,(53+x,12))
    return s


@lru_cache(1)
def skyline():
    s=pg.Surface((480,270))
    rng=random.Random(82)
    colors=[(40,32,103),(70,54,146),(127,74,165),(199,87,152),
            (255,121,112),(255,178,99),(255,220,139)]
    for y in range(0,156,4):
        j=min(5,y//26)
        D.rect(s,[a+(b-a)*(y%26)//26 for a,b in zip(colors[j],colors[j+1])],(0,y,480,4))
    for _ in range(52):
        s.set_at((rng.randrange(480),rng.randrange(67)),WHITE)
    for y in range(-38,38):
        dx=int(math.sqrt(38**2-y*y))
        if y<0 or y%6<4:
            D.line(s,(255,250,170),(74-dx,126+y),(74+dx,126+y))
    for _ in range(26):
        D.rect(s,(255,170,139),(rng.randrange(480),rng.randrange(87,145),rng.randrange(12,57),2))
    for row,col in enumerate([(147,74,137),(76,54,119),(36,36,87)]):
        x=-5
        while x<480:
            w=rng.randrange(9,28)
            y=rng.randrange(109+row*15,151+row*9)
            D.rect(s,col,(x,y,w,95))
            if w>18:
                D.rect(s,col,(x+3,y-5,w-7,6))
                D.line(s,col,(x+6,y),(x+6,y-16))
            for a in range(x+3,x+w-2,5):
                for b in range(y+4,176,6):
                    if rng.randrange(4)==0:D.rect(s,(255,178,107),(a,b,2,3))
            x+=w+1
    D.rect(s,(45,107,84),(0,182,480,88))
    for x in (0,89,138,344,423,477):
        s.blit(art.tree(x%2),(x-32,120))
    for x,style in [(-12,0),(69,4),(317,2),(401,1)]:
        s.blit(art.home(style,True,True,()),(x,99))
    for y,h,c in [(213,5,WHITE),(218,4,(127,120,155)),(222,48,(55,53,98))]:
        D.rect(s,c,(0,y,480,h))
    return s


@lru_cache(48)
def title_rider(i,frame):
    sprite=pg.Surface((46,54),pg.SRCALPHA)
    rider=Rider(i,0)
    rider.safe=0
    view=art.View(sprite,0)
    view.rider_pos=lambda r: (22,44)
    art.rider(view,rider,frame*math.tau/(14*24))
    sprite=pg.transform.scale(sprite,(92,108))
    return pg.transform.flip(sprite,True,False) if i else sprite


def title(app):
    s,t=app.screen,app.t
    s.blit(skyline(),(0,0))
    s.blit(logo(),(32,3))
    for x,y,phase in ((107,24,0),(374,17,1),(261,71,2)):
        n=round(6*max(0,math.sin(t*3+phase*2))**8)
        if n:
            D.line(s,WHITE,(x-n,y),(x+n,y))
            D.line(s,WHITE,(x,y-n),(x,y+n))
    shape(s,(104,91,272,17),NAVY)
    label(s,"THE MORNING PAPER WON'T THROW ITSELF",240,99,GOLD)
    panel(s,(134,111,212,119))
    options(app,app.TITLE,126)
    for i in range(10):
        D.rect(s,(116,110,161),(i*60-int(t*85)%60,229,35,3))
    for i,x in enumerate((69,403)):
        frame=int((t+i)*14*24/math.tau)%24
        s.blit(title_rider(i,frame),(x-44,135))
    D.rect(s,NAVY,(0,242,480,28))
    D.line(s,SKY,(0,242),(480,242))
    if len(app.controls.pads)<2 and app.i==1:
        label(s,"RIDER 2 USES THE ARROW KEYS",240,256,GOLD)
    else:
        for x,key in [(119,"1"),(361,"2")]:
            label(s,key+"P BEST",x-50,256,RED if key=="1" else SKY)
            label(s,"%06d"%app.best[key],x+25,256,WHITE,2)


def hud(app):
    s,g=app.screen,app.route
    for r in g.riders:
        x,color=(5,RED) if not r.number else (355,SKY)
        panel(s,(x,4,120,35),color)
        shape(s,(x+5,8,24,16),color,2)
        label(s,"P%d"%(r.number+1),x+17,16,NAVY)
        label(s,"%06d"%r.score,x+112,16,WHITE,2,"midright")
        road=isinstance(g,Traffic)
        if road:
            if r.number==0:
                label(s,"TO "+towns.NAMES[g.destination],x+60,30,GOLD)
            else:
                label(s,g.highway,x+60,30,SKY)
        for j in range(0 if road else g.capacity):
            a=x+7+j*(6 if g.capacity>12 else 9)
            D.rect(s,BLUE,(a,27,5 if g.capacity>12 else 7,7))
            if j<r.papers:
                D.rect(s,WHITE,(a,27,5 if g.capacity>12 else 7,6))
                D.rect(s,color,(a+2,27,2,6))
                D.line(s,(131,138,181),(a,33),(a+6,33))
    if road:
        if g.cam<260:
            panel(s,(145,48,190,43),GOLD)
            label(s,g.highway,240,63,WHITE,2)
            label(s,"5 COIN SWEEP  +125",240,80,GOLD)
        panel(s,(346,239,128,26),SKY)
        label(s,"SWEEPS %02d"%g.sweeps,381,252,GOLD)
        panel(s,(5,239,97,26),GOLD)
        label(s,"%03d COINS"%g.wallet,54,252,GOLD)
        if g.cam>=260:
            msg=""
            if g.rival:
                msg=g.race_result or "RIVAL %+d"%round(g.rival.lead-max(r.lead for r in g.riders))
            if g.cargo is not None:msg+="  P%d CARGO"%(g.cargo+1)
            if g.alert:msg="POLICE CHASE!"
            if any(q.kind=="exit" and not q.gone and 60<q.v-g.cam<495 for q in g.things):
                msg="SECRET EXIT  RIGHT"
            if msg:
                panel(s,(149,43,182,19),GOLD)
                label(s,msg,240,52,GOLD)
        progress=g.row_progress
        for i in range(5):
            c=GOLD if i<progress else BLUE
            D.circle(s,c,(419+10*i,252),4)
    if not road and g.cam<150:
        panel(s,(156,48,168,30),GOLD)
        label(s,towns.NAMES[towns.district(g.town)],240,63,WHITE,2)
    done,total=g.tally()
    panel(s,(158,4,164,35),GOLD)
    label(s,"COINS" if isinstance(g,Traffic) else "DELIVERED",195,13,GOLD)
    label(s,"%02d/%02d"%(done,total),195,25)
    label(s,"BIKES",276,13,SKY)
    slots=max(g.spares,3 if len(g.riders)==1 else 5)
    for i in range(slots):
        x=248+(5-slots)*6+i*13 if slots<=5 else 240+i*10
        c=MINT if i<g.spares else BLUE
        for dx in (0,6):D.circle(s,c,(x+dx,26),2,1)
        D.lines(s,c,False,[(x,26),(x+2,23),(x+5,23),(x+6,26)])
        D.line(s,c,(x+4,21),(x+6,21))
    D.rect(s,BLUE,(165,32,150,3))
    D.rect(s,GOLD,(165,32,int(150*min(1,g.cam/g.length)),3))
    for i in range(10):D.line(s,NAVY,(165+i*15,32),(165+i*15,34))


def overlay(app):
    s=app.screen
    dim=pg.Surface(s.get_size(),pg.SRCALPHA)
    dim.fill((6,6,36,135))
    s.blit(dim,(0,0))
    if app.mode=="help":
        panel(s,(32,10,416,250))
        road=getattr(app,"highway_help",False)
        label(s,"HIGHWAY TIPS" if road else "HOW TO PLAY",240,32,GOLD,2)
        for n,(key,what) in enumerate(app.ROAD_HELP if road else app.HELP):
            y=57+n*16
            if key:
                shape(s,(57,y-6,111,13),BLUE,2)
                label(s,key,112,y,SKY)
                label(s,what,180,y,WHITE,1,"midleft")
            elif what:
                label(s,what,240,y)
            else:
                D.line(s,BLUE,(60,y),(420,y))
        label(s,"LEFT / RIGHT   PAGES      A / START   BACK",240,242,GOLD)
    elif app.mode=="pause":
        panel(s,(128,60,224,150))
        label(s,"PAUSED",240,83,GOLD,2)
        D.line(s,BLUE,(145,99),(335,99))
        options(app,app.PAUSE,119)
    elif app.mode=="over":
        g=app.route
        panel(s,(109,44,262,194),GOLD)
        road=isinstance(g,Traffic)
        won="MADE IT TO TOWN!" if road else "TOWN %d COMPLETE!"%g.town
        label(s,won if g.over=="finished" else "OUT OF BIKES",240,66,GOLD,2)
        label(s,("COINS %d/%d   SWEEPS "+str(g.sweeps) if road else "DELIVERED %d OF %d SUBSCRIBERS")%g.tally(),240,88)
        if g.bonus:label(s,("NO CRASHES  +%d" if road else "PERFECT ROUTE  +%d")%g.bonus,240,102,MINT)
        if app.players==2:
            for i,r in enumerate(g.riders):
                label(s,"P%d %06d"%(i+1,r.score),191+i*98,118,SKY if i else RED)
        label(s,"SCORE %06d"%g.score,240,140,WHITE,2)
        if app.new_best:label(s,"NEW BEST!",240,158,GOLD)
        if road:
            info="TRICKS %d   CLOSE %d"%(g.tricks,g.passes)
            if g.cargo is not None and g.over=="finished":info+="  CARGO +750"
            label(s,info,240,168,SKY)
        if app.wait>1:options(app,app.OVER,184)
