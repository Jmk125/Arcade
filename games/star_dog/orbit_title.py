"""Somnia title flyby. Only the original patrol flies this formation."""
from functools import lru_cache
import math
import random
import pygame as pg
import flight_art, view, somnia

D=pg.draw
ICE=(103,231,255)
GOLD=(255,215,92)
WHITE=(241,249,255)


@lru_cache(1)
def sky():
    s=pg.Surface((480,270))
    rng=random.Random(154)
    for y in range(270):
        D.line(s,view.mix((4,5,24),(34,15,66),y/270),(0,y),(479,y))
    mist=pg.Surface((120,68))
    for x in range(120):
        for y in range(68):
            d=y+.52*x-62+5*math.sin(x*.12+y*.2)+2*math.cos(x*.4-y*.7)
            a=math.exp(-d*d/170)*rng.uniform(.6,1)
            mist.set_at((x,y),(int(70*a),int(26*a),int(110*a)))
    s.blit(pg.transform.smoothscale(mist,s.get_size()),(0,0),special_flags=pg.BLEND_ADD)
    for _ in range(670):
        s.set_at((rng.randrange(480),rng.randrange(270)),rng.choice((WHITE,ICE,(68,80,139),(79,64,111))))
    # Oblique cloud bands and a thin sunlit atmosphere.
    for y in range(270):
        for x in range(200,480):
            a,b=(x-458)/207,(y-318)/207
            r=math.hypot(a,b)
            if r>1:
                light=math.exp((1-r)*39)
                s.set_at((x,y),view.mix(s.get_at((x,y))[:3],ICE,light))
                continue
            z=math.sqrt(max(0,1-r*r))
            v=b*.88-a*.44+z*.22
            f=math.sin(43*v+2*math.sin(14*a+v*16))+.42*math.cos(109*v+4*a)
            base=view.mix((32,57,158),(129,105,225),.48+.31*f)
            shade=view.mix((8,10,38),base,max(0,1-z*1.23))
            s.set_at((x,y),view.mix(shade,WHITE,max(0,1-3*z)**2))
    s.blit(somnia.globe(1,20),(404,24))
    return s


def draw(app):
    s,t=app.screen,app.t
    s.blit(sky(),(0,0))
    for j in range(16):
        x,y=(j*137+23)%480,(j*71+15)%270
        r=round(1.5+1.5*math.sin(t*2+j*8))
        D.line(s,ICE,(x-r,y),(x+r,y))
        D.line(s,WHITE,(x,y-r),(x,y+r))
    cam=view.Camera()
    for j,(who,x,y,d) in enumerate((("penguin",225,106,104),("ollie",342,50,92),
                                    ("baxter",415,180,84),("lucy",341,133,24))):
        y+=4*math.sin(t*1.4+j)
        yaw=.98+.11*math.sin(t*.7+j)
        roll=-.47+.15*math.cos(t+j)
        pitch=.46
        pos=((x-240)*d/300,24+(135-y)*d/300,d-34)
        view.draw_model(s,cam,app.ships[who],*pos,yaw=yaw,roll=roll,pitch=pitch)
        flight_art.jets(s,cam,*pos,roll,yaw,pitch,t,True)
    s.blit(flight_art.logo(),(6,9))
    app.text("S O M N I A   /   S Y S T E M",16,ICE,(28,77),"midleft")
    for i,item in enumerate(app.TITLE):
        if item=="STICK":item="STICK UP = "+("DIVE" if app.save_data["flip"] else "CLIMB")
        if item=="AIM":item="AIM ASSIST "+("ON" if app.save_data.get("aim_assist") else "OFF")
        y=102+i*23
        active=i==app.i
        D.polygon(s,(28,68,128) if active else (11,15,44),[(17,y+10),(24,y-10),(194,y-10),(187,y+10)])
        if active:
            D.line(s,ICE,(24,y-10),(194,y-10))
            D.polygon(s,GOLD,[(27,y-5),(34,y),(27,y+5)])
        app.text(item,22,GOLD if active else WHITE,(40,y),"midleft")
    app.text(f"BEST  {app.save_data.get('best',0):06d}",16,ICE,(24,251),"midleft")
    flight_art.sleeping(s.subsurface((326,0,154,270)),t)
