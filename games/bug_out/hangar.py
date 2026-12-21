"""Cosmetic trooper sprites and the pre-deployment hangar."""
import math

import pygame as pg
from cabinet import INK, WHITE, GOLD, ICE, MUTED, skyline, panel
import art

NAMES = ("VANGUARD", "WRAITH", "BULWARK", "HORNET", "PATCH", "GECKO")

STEEL = (55,77,104)
LAMP = (142,233,255)
READY = (109,255,167)


def platform(n):
    row,col = divmod(n,3)
    return 480+(col-1)*(256+row*36), 208+row*155


def hangar():
    """Build the deck once at half resolution for chunky, aligned metalwork."""
    s = pg.Surface((480,270))
    d = pg.draw
    s.fill(INK)
    # The bay window looks out over a planet, between two armored bulkheads.
    sky = skyline().subsurface((484,0,476,182))
    s.blit(pg.transform.scale(sky,(220,124)),(107,-13))
    for flip in (False,True):
        wall = pg.Surface((180,65),pg.SRCALPHA)
        for pad,color in [(0,INK),(3,STEEL),(6,(29,45,68)),(11,INK),(14,(21,35,57))]:
            d.polygon(wall,color,[(0,0),(173-pad,0),(150-pad,48),(150-pad,60),(0,60)])
        for y in (4,48):
            wall.fill(STEEL,(0,y,137,2))
            wall.fill(INK,(0,y+2,137,3))
        for x in range(14,140,21):
            wall.fill(LAMP,(x,5,12,2))
        for i in range(6):
            d.line(wall,GOLD,(142+i*3,43-i*6),(148+i*3,43-i*6),3)
        for y in (14,23,32,41):
            wall.fill(STEEL,(4,y,6,5))
        s.blit(pg.transform.flip(wall,flip,False),(300 if flip else 0,0))
    # Threshold, floor panels and recessed guide rails.
    s.fill(INK,(0,55,480,166))
    s.fill(STEEL,(0,57,480,2))
    for x in range(155,322,7):
        d.line(s,(212,138,43),(x,57),(x+3,54),3)
    for i,y in enumerate((60,78,100,127,160,201)):
        bottom = (78,100,127,160,201,224)[i]
        for j in range(-5,5):
            x0,x1 = 240+j*(47+i*5),240+j*(52+i*5)
            color = (30,45,66) if (i+j)%2 else (33,50,72)
            d.polygon(s,color,[(x0+1,y),(x0+46+i*5,y),(x1+51+i*5,bottom-2),(x1+1,bottom-2)])
            d.line(s,STEEL,(x0+3,y),(x0+43+i*5,y))
            for x in (x0+4,x0+41+i*5):
                s.fill(INK,(x,y+3,2,1))
    for side in (-1,1):
        for offset,width,color in [(58,6,INK),(58,2,STEEL),(174,7,INK),(174,2,STEEL)]:
            d.line(s,color,(240+offset*side,60),(240+int(offset*1.32)*side,222),width)
        for i in range(10):
            x = 240+side*(58+i*2)
            s.fill(LAMP,(x-1,64+i*16,2,6))
        # Dockside coolant pipes, lockers and warning stripes.
        x = 0 if side<0 else 446
        s.fill(INK,(x,51,34,170))
        for dx in (5,14,23):
            s.fill(STEEL,(x+dx,54,6,155))
            s.fill((96,117,145),(x+dx+1,54,2,155))
        for y in (54,109,165):
            s.fill(INK,(x,y,34,35))
            s.fill((46,66,89),(x+2,y+2,30,30))
            for j in range(4):
                s.fill(INK,(x+6,y+6+4*j,22,2))
            s.fill(GOLD,(x+6,y+25,6,3))
            s.fill(LAMP,(x+15,y+25,13,3))
    for n in range(6):
        x,y = (v//2 for v in platform(n))
        for w,h,dy,col in [(106,30,5,INK),(102,26,4,STEEL),(102,26,0,INK),
                           (98,24,0,(83,108,136)),(90,20,0,(14,24,41)),(80,16,0,(36,53,76))]:
            d.ellipse(s,col,(x-w//2,y-h//2+dy,w,h))
        for side in (-1,1):
            s.fill(GOLD,(x+side*46-2,y-2,5,4))
            for j in range(3):
                s.fill(INK,(x+side*(32+j*3),y+9-j,2,4))
    return pg.transform.scale(s,(960,540))


def draw_roster(canvas, renderer, suits, ready, humans, t):
    colors = art.Player_COLORS
    count = humans
    f = renderer.fonts.text
    d = pg.draw
    cache = renderer.cache
    if ("ui","hangar") not in cache:
        cache["ui","hangar"] = hangar()


    canvas.blit(cache["ui","hangar"],(0,0))
    old = canvas.get_clip()
    canvas.set_clip((361,0,238,106))
    for i in range(3):
        canvas.blit(art.enemy("flyer",int(t*10+i)%2,-1,False),
                    (610-int(t*52+i*51)%320,32+int(14*math.sin(t*2+i))))
    canvas.set_clip(old)
    f(canvas,"SUIT UP",28,GOLD,(43,29))
    f(canvas,"CHOOSE YOUR TROOPER",12,WHITE,(43,71))
    f(canvas,"HANGAR 01",22,ICE,(914,32),"tr")
    f(canvas,"ALL SUITS HAVE EQUAL STATS",9,MUTED,(914,70),"tr")
    for n,name in enumerate(NAMES):
        x,y = platform(n)
        selected = [i for i in range(count) if suits[i]==n]
        for j,i in enumerate(selected):
            color = READY if ready[i] else colors[i]
            key = ("ui","beam",color)
            if key not in cache:
                beam = pg.Surface((200,112),pg.SRCALPHA)
                for v in range(112):
                    w = 60+v//4
                    beam.fill((*color,10+v//2),(100-w,v,2*w,1))
                cache[key] = beam
            canvas.blit(cache[key],(x-100,y-110))
            d.ellipse(canvas,color,(x-96+j*7,y-23+j*4,192-j*14,46-j*8),3)
            side = -1 if i==0 else 1
            tx = x+side*(102 if len(selected)>1 else 83)
            tag = f"P{i+1}"
            canvas.fill(colors[i],(tx-19,y-80,39,20))
            f(canvas,tag,11,INK,(tx,y-69),"mc",False)
            v = y-51+round(2*math.sin(6*t))
            d.polygon(canvas,colors[i],[(tx-7,v-4),(tx+7,v-4),(tx,v+4)])
        for j,i in enumerate(selected or [None]):
            size = 2 if i is None or len(selected)>1 else 2.4
            face = -1 if i==1 else 1
            key = ("ui","hangar_suit",n,i)
            if key not in cache:
                image = art.hero(i if i is not None else 2,0,(face,0),face,"stand",suit=n)
                cache[key] = pg.transform.scale(image,tuple(round(v*size) for v in image.get_size()))

            u = x if len(selected)<2 else x-42+84*j
            d.ellipse(canvas,INK,(u-35,y-10,70,18))
            lift = int(2*math.sin(t*4+n)) if i is not None else 0
            img = cache[key]
            canvas.blit(img,img.get_rect(midbottom=(u,y+5+lift)))
        plate = GOLD if len(selected)>1 else colors[selected[0]] if selected else (17,26,43)
        d.polygon(canvas,plate,[(x-90,y+25),(x+90,y+25),(x+81,y+51),(x-81,y+51)])
        f(canvas,name,14,INK if selected else WHITE,(x,y+38),"mc",False)

    canvas.fill(INK,(0,427,960,113))
    for x in range(0,960,22):
        d.line(canvas,STEEL,(x,433),(x+7,426),6)
    for i in range(count):
        x = 480 if count==1 else 241+478*i
        tag = f"P{i+1}"
        color = colors[i]
        panel(canvas,(x-221,446,442,42),color)
        f(canvas,tag+"  "+NAMES[suits[i]],14,color,(x-201,467),"ml")
        f(canvas,"READY" if ready[i] else "SELECTING",12,READY if ready[i] else WHITE,(x+200,461),"tr")
    f(canvas,"MOVE   BROWSE     FIRE / JUMP   CONFIRM     LOCK   UNDO / BACK",12,MUTED,(480,513),"mc")
