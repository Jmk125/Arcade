'''Route 8 highway events and bike shop artwork.'''
import math
from functools import lru_cache
import pygame as pg
import art
import road_events as events
from rules import Rider

D=pg.draw
INK=art.INK
GOLD=(255,210,47)
WHITE=art.CREAM
MINT=(82,244,190)
PINK=(255,81,148)
SKY=(81,204,255)


def gold(view,th,t):
    x,y=view.p(th.u,th.v,13+round(3*math.sin(t*5)))
    s=view.s
    D.rect(s,INK,(x-11,y-8,22,16))
    D.rect(s,GOLD,(x-10,y-7,20,14))
    D.rect(s,(164,73,16),(x-8,y-5,16,3))
    for i in range(3):D.line(s,WHITE,(x-8,y+i*2),(x+6,y+i*2))
    for dx in (-13,13):
        dy=round(math.sin(t*6)*7)
        D.line(s,GOLD,(x+dx,y+dy-4),(x+dx,y+dy+4))
        D.line(s,WHITE,(x+dx-3,y+dy),(x+dx+3,y+dy))


def gem(s,x,y):
    for r,c in [(9,INK),(8,(235,69,154)),(6,(255,147,231))]:
        D.polygon(s,c,[(x-r,y-3),(x-r//2,y-r),(x+r//2,y-r),(x+r,y-3),(x,y+r)])
    D.polygon(s,WHITE,[(x-4,y-2),(x,y-6),(x+1,y-2)])
    D.line(s,(160,49,134),(x-5,y),(x+5,y))


def item(view,th,t):
    import arcade_ui as ui
    s=view.s
    x,y=view.p(th.u,th.v)
    if th.kind=="gold":gold(view,th,t)
    elif th.kind=="skycoin":
        D.ellipse(s,INK,(x-5,y-2,10,4))
        D.circle(s,INK,(x,y-38),7)
        D.circle(s,GOLD,(x,y-38),6)
        D.circle(s,(178,76,18),(x,y-38),4,1)
        D.line(s,WHITE,(x,y-41),(x,y-35),2)
    elif th.kind=="fragile":
        ui.panel(s,(x-25,y-40,50,15),GOLD)
        ui.label(s,"FRAGILE",x,y-33)
        D.rect(s,INK,(x-10,y-21,21,21))
        D.rect(s,(225,135,56),(x-9,y-20,19,18))
        D.rect(s,WHITE,(x-3,y-20,6,18))
        D.rect(s,(197,48,54),(x-7,y-14,15,8))
        ui.label(s,"!",x,y-10)
    elif th.kind=="ramp":
        for a,b,c in [(-18,18,INK),(-16,16,(21,137,155)),(-13,13,(26,53,91))]:
            view.poly(c,[(th.u+a,th.v-15),(th.u+b,th.v-15),
                         (th.u+b,th.v+14,10),(th.u+a,th.v+14,10)])
        for h in (-2,7,16):
            D.lines(s,MINT,False,[(x-10+h//2,y-h),(x+h//2,y-h-6),(x+10+h//2,y-h)],3)
    elif th.kind=="exit":
        view.strip((39,153,142),80,108,th.v-26,th.v+26)
        view.poly((37,110,123),[(105,th.v-24),(108,th.v+26),(275,th.v+143),(275,th.v+48)])
        for a,b in [((105,th.v-24),(275,th.v+48)),((108,th.v+26),(275,th.v+143))]:
            D.line(s,INK,view.p(*a),view.p(*b),5)
            D.line(s,MINT,view.p(*a),view.p(*b),2)
        for i in range(6):
            a=x+16*i
            b=y-8*i
            D.lines(s,GOLD,False,[(a-6,b-6),(a+3,b-4),(a-2,b+5)],3)
        ui.panel(s,(x-20,y-53,90,23),MINT)
        ui.label(s,"SECRET EXIT",x+25,y-42,GOLD)


def rider(view,r,t):
    x,y=view.rider_pos(r)
    if r.boost:
        for i in range(4):
            a=x-8+4*i
            D.line(view.s,MINT,(a,y),(a-12,y+18+i%2*6),2)
    if r.draft:
        D.rect(view.s,INK,(x-12,y+11,25,5))
        D.rect(view.s,SKY,(x-11,y+12,int(23*r.draft/.42),3))
    if r.launch and r.trick:
        tile=pg.Surface((56,60),pg.SRCALPHA)
        proxy=art.View(tile,0)
        proxy.rider_pos=lambda _: (28,44+round(r.z))
        art.rider(proxy,r,t)
        img=pg.transform.rotate(tile,360*(1-r.air/r.duration))
        if r.z<15:D.ellipse(view.s,INK,(x-10,y-3,21,6))
        view.s.blit(img,img.get_rect(center=(x,y-14-round(r.z))))
    else:art.rider(view,r,t)


@lru_cache(2)
def tint(size):
    s=pg.Surface(size,pg.SRCALPHA)
    s.fill((12,7,52,123))
    return s


@lru_cache(None)
def glow(color,radius):
    tile=pg.Surface((radius*2,radius*2),pg.SRCALPHA)
    for i in range(radius,0,-1):
        D.circle(tile,(*color,int(125*(1-i/radius)**2)),(radius,radius),i)
    return tile


def lights(view,g):
    s=view.s
    s.blit(tint(s.get_size()),(0,0))
    for i in range(int(g.cam//112)-1,int(g.cam//112)+6):
        for side in (-1,1):
            x,y=view.p(side*119,i*112)
            D.line(s,INK,(x,y),(x,y-40),3)
            D.line(s,SKY,(x,y-40),(x-side*15,y-40),2)
            s.blit(glow(GOLD,23),(x-side*15-23,y-63))
            D.rect(s,WHITE,(x-side*15-4,y-41,9,4))
            s.blit(glow((246,180,102),35),(x-side*23-35,y-35))
    for th in g.things:
        if th.kind not in events.CARS or not -70<th.v-g.cam<440:continue
        x,y=view.p(th.u,th.v)
        if th.kind in ("car","police","runner"):
            for dx in (-22,-2):
                D.polygon(s,(109,107,121),[(x+dx-2,y+10),(x+dx+3,y+10),
                          (x+dx-8,y+37),(x+dx-29,y+37)])
                D.rect(s,WHITE,(x+dx-3,y+5,7,5))
        else:
            for dx in (-25,-6):D.rect(s,(255,47,78),(x+dx,y+5,7,4))


def bonus(s,g,t):
    import arcade_ui as ui
    v=art.View(s,g.detour)
    s.fill((30,18,68))
    for i in range(90):
        x=(i*97)%480
        y=(i*53+int(g.detour*.16))%270
        D.rect(s,(153,119,213),(x,y,2,2))
    v.strip((41,48,110),-110,110)
    for a in range(-100,101,25):v.strip((59,79,146),a,a+1)
    for side in (-1,1):
        v.strip(PINK,side*108,side*112)
        v.strip(SKY,side*102,side*104)
    for i in range(int(g.detour//36)-2,int(g.detour//36)+13):
        v.strip((75,91,165),-102,102,i*36,i*36+2)
        for side in (-1,1):
            x,y=v.p(side*126,i*36)
            D.polygon(s,PINK if i%2 else SKY,[(x,y),(x+9,y-12),(x,y-23),(x-9,y-12)])
    for th in g.gems:
        if th.gone:continue
        if th.kind=="gold":gold(v,th,t)
        else:gem(s,*v.p(th.u,th.v,7))
    for r in g.riders:rider(v,r,t)
    ui.panel(s,(95,6,290,43),PINK)
    ui.label(s,"STARLIGHT DETOUR",240,21,GOLD,2)
    ui.label(s,"20 FOR A BIKE   %02d / 31   %02d SEC"%(g.detour_count,math.ceil((events.BONUS_LENGTH-g.detour)/139)),240,38)
    return v


def shop(app):
    import arcade_ui as ui
    s,g=app.screen,app.route
    s.fill((34,27,64))
    for j in range(23):
        for i in range(17):
            D.rect(s,(69,44,79) if (i+j)%3 else (79,48,80),(i*32-j%2*16,j*12,31,11))
    for i in range(30):
        for j in range(3):
            D.rect(s,(44,45,81) if (i+j)%2 else (133,119,153),(i*16,225+j*16,16,16))
    ui.panel(s,(18,10,444,44),PINK)
    ui.label(s,"ROUTE 8",89,32,SKY,2)
    ui.label(s,"BIKE SHOP",235,32,GOLD,2)
    ui.label(s,"%03d COINS"%g.wallet,385,32,MINT,2)
    ui.panel(s,(18,63,239,156))
    for i,name in enumerate(events.SHOP):
        y=81+24*i
        c=WHITE
        if app.i==i:
            ui.shape(s,(25,y-10,225,20),GOLD)
            c=INK
        ui.label(s,name,32,y,c,2,"midleft")
        if i<4:
            price="FITTED" if i in g.mods else "%d C"%events.PRICES[i]
            ui.label(s,price,242,y,c if i==app.i else MINT,1,"midright")
        if i==4:ui.label(s,events.PAINT[g.paint],242,y,c,1,"midright")
    ui.panel(s,(267,63,195,156),MINT)
    ui.label(s,"THE CREW",365,81,SKY)
    for i in range(g.players):
        r=Rider(i,0)
        r.paint=g.paint
        r.safe=0
        tile=pg.Surface((44,56),pg.SRCALPHA)
        proxy=art.View(tile,0)
        proxy.rider_pos=lambda _: (22,44)
        art.rider(proxy,r,app.t)
        img=pg.transform.scale(tile,(88,112))
        s.blit(pg.transform.flip(img,bool(i),False),(321+(i*2-1)*42 if g.players==2 else 321,86))
    ui.label(s,"BIKES %d   GOLD PAPERS %d"%(g.spares,g.gold),365,203,GOLD)
    ui.panel(s,(18,228,444,32),GOLD)
    ui.label(s,app.notice if app.notice_time>0 else events.DESCRIPTIONS[app.i],240,240,WHITE)
    ui.label(s,"UP / DOWN   SELECT     A   CONFIRM",240,251,SKY)
