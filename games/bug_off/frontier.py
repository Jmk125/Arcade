"""Frontier worlds. World-space features are shared by simulation and both cameras."""
import math
from math import sin,cos
import random
import pygame as pg

D=pg.draw
# Surface, grain, cover, shadow, emissive, forecast, hard cover types
PALETTES={
"ABYSS":("09182a","10283a","225276","070a22","39ffee",None,"spires caps coral"),
"MYCELIA":("543457","66375b","ae6774","281e39","ffb368","fog","caps caps stump"),
"TEMPEST":("304759","38536a","7692a5","17253c","8efaff","surge","coil tank coil"),
"GRAVEYARD":("685457","735e61","9d9494","302437","ffc079","wind","wreck ribs wreck"),
"ECLIPSE":("421f32","532032","7a3850","190f27","ff7351",None,"spires vent stump"),
"FERRUM":("414555","4d5361","829196","191e2b","ffab46","surge","tank coil vent"),
"CORALLIA":("83beaf","9ccfb6","dc8077","225562","fff49d","flood","coral coral prism"),
"THE HOLLOW":("29283a","343145","6a6070","141128","ffe2a3",None,"spires skull spires"),
"ZEPHYR":("67886a","779974","8a9a85","244965","ffebad","wind","tree prism stump"),
"EDEN":("638948","779e56","9b9760","253a41","ffb6cf",None,"blossom tree blossom")}
def rgb(s):return tuple(bytes.fromhex(s))
THEMES=[]
BIOMES={}
PROPS={}
for name,(a,b,c,d,e,weather,props) in PALETTES.items():
    theme=dict(name=name,ground=rgb(a),g2=rgb(b),rock=rgb(c),edge=rgb(d),glow=rgb(e))
    if weather:theme["weather"]=weather
    THEMES.append(theme)
    BIOMES[name]=(rgb(d),rgb(c),rgb(b),tuple((v+230)//2 for v in rgb(e)),rgb(e))
    PROPS[name]=tuple(props.split())



def setup(g):
    g.sky_gaps=[]
    if g.theme["name"]!="ZEPHYR":return
    for y in range(215,g.H-190,360):
        for x in range(470,g.W-300,860):
            if any(math.hypot(x-u,y-v)<r+185 for u,v,r in g.exclude):continue
            g.sky_gaps.append((x,y))


def void(g,x,y,r=0):
    return any(abs(x-u)<152+r and 26-r<abs(y-v)<=180+r for u,v in g.sky_gaps)


def belt(y):
    return (1 if int(y//320)%2 else -1) if 114<y%320<172 else 0


def tile(s,th,rng,v):
    name=th["name"]
    ink=th["edge"]
    glow=th["glow"]
    if name in ("FERRUM","GRAVEYARD"):
        if name=="FERRUM" or v==3:
            D.rect(s,ink,(0,0,64,64),1)
            for x in (5,59):
                for y in (5,59):D.circle(s,th["rock"],(x,y),2)
            if v==2:
                for j in range(6):s.fill(ink,(17,13+j*6,30,4))
                for j in range(4):s.fill(glow,(21,19+j*6,19,2))
        else:
            for i in range(3):
                x,y=rng.randrange(50),rng.randrange(50)
                D.line(s,ink,(x,y),(x+11,y+6),4)
                D.line(s,th["rock"],(x,y),(x+11,y+6),2)
    elif name in ("MYCELIA","ABYSS","EDEN"):
        for i in range(5):
            x,y=rng.randrange(64),rng.randrange(64)
            if name=="MYCELIA":
                D.lines(s,th["rock"],False,[(x-6,y+10),(x,y),(x-3,y-8),(x+1,y-15)])
                D.line(s,th["rock"],(x,y),(x+8,y-6))
            elif name=="EDEN" and i==1:
                for a in range(5):D.circle(s,glow,(x+4*cos(a*1.26),y+4*sin(a*1.26)),3)
                D.circle(s,(255,225,102),(x,y),2)
            elif name=="ABYSS":
                D.circle(s,th["g2"],(x,y),5)
                s.fill(glow,(x,y,2,2))
    elif name in ("THE HOLLOW","ECLIPSE"):
        for i in range(4):
            x,y=rng.randrange(64),rng.randrange(64)
            D.polygon(s,ink,[(x-7,y),(x,y-6),(x+12,y),(x+8,y+5)])
            D.line(s,th["rock"],(x-6,y),(x,y-5))
        if name=="ECLIPSE" and v==3:
            D.lines(s,glow,False,[(0,32),(12,29),(24,41),(42,37),(56,50)])
    elif name in ("TEMPEST","CORALLIA"):
        for i in range(3):
            x,y=rng.randrange(58),rng.randrange(58)
            D.arc(s,th["rock"] if name=="TEMPEST" else glow,(x,y,14,5),.2,2.9)


def prop(s,kind,th,var):
    ink=th["edge"]
    c=th["glow"]
    if kind=="coil":
        for x in (14,34):
            s.fill(ink,(x-5,8,11,29))
            for j in range(5):
                s.fill(th["rock"],(x-6,10+j*5,13,3))
                s.fill(c,(x-4,9+j*5,9,1))
        D.lines(s,c,False,[(13,8),(23,4),(20,10),(34,7)],2)
    elif kind=="wreck":
        D.polygon(s,ink,[(1,35),(21,9),(44,4),(32,31),(13,44)])
        D.polygon(s,th["rock"],[(4,32),(23,11),(43,5),(29,29)])
        D.line(s,c,(12,25),(30,13),3)
        for x,y in ((12,34),(24,25)):
            D.circle(s,ink,(x,y),7)
            D.circle(s,(195,203,213),(x,y),6,2)
            D.circle(s,(242,107,62),(x,y),2)
    elif kind=="blossom":
        for i in range(11):
            x,y=24+13*cos(i*2.4),22+13*sin(i*2.4)
            D.circle(s,(43,96,69),(x,y),9)
            D.circle(s,c if i%2 else (235,122,155),(x,y-4),6)
            D.circle(s,(255,240,147),(x,y-4),2)


def ground(s,g,cx,cy):
    w,h=s.get_size()
    name=g.theme["name"]
    if name in ("GRAVEYARD","CORALLIA","MYCELIA"):
        for i in range(cx//155-1,(cx+w)//155+1):
            for j in range(cy//135-1,(cy+h)//135+1):
                seed=(i*5179 ^ j*1877 ^ g.seed)
                x,y=i*155+seed%74-cx,j*135+(seed>>5)%71-cy
                if name=="GRAVEYARD" and seed%3:
                    # Torn hull panels and exposed cables embedded in the soil.
                    for k in range(3):
                        D.lines(s,(48,33,44),False,[(x+8,y+4*k),(x+29,y-6+k*7),(x+39,y+4*k)],3)
                    D.polygon(s,(44,36,47),[(x-38,y-11),(x-9,y-27),(x+22,y-10),(x+15,y+13),(x-27,y+14)])
                    D.polygon(s,(124,120,123),[(x-33,y-9),(x-7,y-25),(x+14,y-10),(x+8,y+7),(x-25,y+11)])
                    D.line(s,(223,151,80),(x-26,y-10),(x+10,y-14),4)
                    for k in range(4):s.fill((66,55,57),(x-21+k*6,y-5,4,9))
                    D.circle(s,(224,104,48),(x+39,y+4),2+int(sin(g.t*9+i)))
                elif name=="CORALLIA":
                    if (x+cx)//64%8==5 or (y+cy)//64%8==5:continue
                    for n in range(5):
                        a=x+n*8
                        b=y+6*sin(n+seed%9)
                        col=((244,121,112),(180,119,198),(249,185,104))[(seed+n//3)%3]
                        D.ellipse(s,(45,118,124),(a-7,b-3,15,8))
                        D.line(s,col,(a,b),(a,b-11),6)
                        D.line(s,col,(a,b-4),(a-6,b-9),3)
                        D.circle(s,(255,233,173),(a,b-11),2)
                elif name=="MYCELIA":
                    for n in range(4):
                        a=x+11*n
                        b=y+9*sin(n+i)
                        c=(228,146,99) if n%2 else (219,104,156)
                        D.line(s,(228,196,167),(a,b),(a,b-8),3)
                        D.ellipse(s,(36,18,41),(a-9,b-16,18,10))
                        D.ellipse(s,c,(a-8,b-16,16,8))
                        D.circle(s,(252,228,186),(a-3,b-14),2)
    if name=="FERRUM":
        for j in range(cy//320,(cy+h)//320+1):
            y=320*j+114-cy
            sign=belt(y+cy+10)
            s.fill((22,28,43),(0,y,w,58))
            for dy in (1,52):s.fill((154,116,69),(0,y+dy,w,4))
            for x in range(-40,w+32,32):
                u=x+int(g.t*42*sign-cx)%32
                D.line(s,(77,80,99),(u,y+5),(u,y+51),3)
                D.lines(s,(199,135,61),False,[(u+14,y+17),(u+14+9*sign,y+29),(u+14,y+40)],3)
    for a,b in g.sky_gaps:
        x,y=a-cx,b-cy
        if not (-160<x<w+160 and -195<y<h+195):continue
        D.rect(s,(34,58,78),(x-157,y-185,314,370),border_radius=18)
        D.rect(s,(90,165,211),(x-152,y-180,304,360),border_radius=12)
        for side in (-1,1):
            for j in range(18):
                u=x+side*154
                v=y-177+20*j
                D.polygon(s,(61,75,82),[(u-side*4,v),(u+side*12,v-5),(u+side*7,v+38),(u-side*7,v+20)])
                D.circle(s,(85,121,75),(u+side*5,v),13)
                D.circle(s,(148,179,103),(u+side*4,v-4),8)
        for i in range(22):
            u=x+110*sin(i*13+g.t*.1)
            v=y+137*cos(i*9)
            D.ellipse(s,(166,215,239),(u-35,v-16,70,43))
            D.ellipse(s,(223,244,247),(u-30,v-19,58,32))
        for i in range(-10,10):
            s.fill((79,50,55),(x+16*i,y-28,16,56))
            s.fill((191,148,86),(x+16*i,y-26,14,52))
        for h1 in (-24,24):
            D.line(s,(255,230,154),(x-163,y+h1),(x+163,y+h1),3)
            for j in range(-3,4):
                u=x+j*52
                D.rect(s,(62,49,42),(u-4,y+h1-8,9,15))
                D.rect(s,(222,211,150),(u-3,y+h1-8,7,5))


def shade_view(s, mask, px, py):
    """Crop a double-size light mask to the viewport even at camera limits."""
    w,h = s.get_size()
    u = max(0, min(w, round(px)))
    v = max(0, min(h, round(py)))
    s.blit(mask, (0,0), (w-u,h-v,w,h))


def sunlight(height):
    """One continuous taper with a soft edge and a brighter center."""
    shaft = pg.Surface((288,height),pg.SRCALPHA)
    for i in range(32):
        f = i/32
        top = round(53*(1-f))
        bottom = round(83*(1-f))
        alpha = round(54*f*f*(3-2*f))
        D.polygon(shaft,(255,226,168,alpha),
                  [(224-top,0),(224+top,0),(84+bottom,height),(84-bottom,height)])
    return shaft


def sky(r,s,g,p,cx,cy):
    name=g.theme["name"]
    w,h=s.get_size()
    t=g.t
    if name in ("ABYSS","THE HOLLOW","ECLIPSE"):
        radius=84 if name=="ABYSS" else 128
        if p.n("visor"):radius+=85
        key=("shade",name,radius,w,h)
        if key not in r.cache:
            a=pg.Surface((w*2,h*2),pg.SRCALPHA)
            alpha={"ABYSS":170,"THE HOLLOW":115,"ECLIPSE":78}[name]
            a.fill((7,3,18,alpha))
            for j in range(15,-1,-1):
                D.circle(a,(7,3,18,alpha*j//16),(w,h),radius+j*8)
            r.cache[key]=a
        shade_view(s,r.cache[key],p.x-cx,p.y-cy)
        if name=="THE HOLLOW":
            key=("sunshaft",h)
            if key not in r.cache:
                r.cache[key]=sunlight(h)
            for j in range(cx//430-1,(cx+w+31)//430+1):
                s.blit(r.cache[key],(j*430-cx+int(31*sin(t*.43+j)),0))
    if name=="TEMPEST":
        if (t%8)<.14:
            D.lines(s,(177,235,254),False,[(w//3,0),(w//3-19,58),(w//3+8,49),(w//3-25,123)],3)
    if name in ("MYCELIA","ECLIPSE","EDEN","THE HOLLOW","ABYSS"):
        for i in range(29):
            x=(i*147+19*sin(t+i)-cx)%(w+21)
            y=(i*67+cos(i+t)*8-t*11-cy)%(h+18)
            s.fill(g.theme["glow"],(x,y,2+(i%4==0),2))
