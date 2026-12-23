"""Small supply cases and their pickup animation. Pixel art is cached per item."""
import math
import pygame as pg
from game import WEAPONS

INK=(10,13,27)
STEEL=(103,127,153)
WHITE=(242,252,255)
RED=(255,80,105)
LIME=(171,245,91)
D=pg.draw
ART={
"health":(
"....ssssss....",
"....s....s....",
".wwwwwwwwwwww.",
"wwwwwwrrwwwwww",
"wwwwwwrrwwwwww",
"wswwrrrrrrwwsw",
"wswwrrrrrrwwsw",
"wwwwwwrrwwwwww",
"ssssssrrssssss",
"swwwwwwwwwwwws",
".ssssssssssss."),
"grenade":(
"......wwww...",
"....ss...w...",
"....sssssw...",
"...yyyyyy.w..",
"..gggggggg.w.",
".gwgg.ggggg..",
".gggg.ggggg..",
".ssssssssss..",
".gggg.ggggs..",
".sggg.ggggs..",
"..ssssssss..."),
"blaster":(
"....ss.........",
"..wwwwwwwwwwss.",
".scccccccccc.ss",
".sssssssssss...",
"...ss...s......",
"..ss.sss.......",
"..ss..........."),
"spread":(
"......ss........",
"......wwwwwwwwww",
"....ssssssssssss",
"cccssscccccccccc",
"csssss.wwwwww...",
"ss..ss..cccc....",
"s..ss..........."),
"laser":(
"......cccc......",
".......ss.......",
"ss..wwwwwww..ss.",
"swwsssssssswwccw",
".ssccccccccccss.",
"...ss..sss......",
"..ss....cc......"),
"rocket":(
".......ww.......",
"......ssss......",
"cc..wwwwwwwww.cc",
"ssccsssssssssccc",
"ssccswwwwwwssccc",
"cc..sssssssss.cc",
"....ss...ss.....",
"...ss....cc....."),
"flame":(
"..wwww..........",
".sccccs......ss.",
".scwwcs.wwwwsccw",
".sccccsssssssccw",
".ssssss.cccc.ss.",
"...s..ss..s.....",
"...ssss..ss.....")
}


def color(kind,w):
    if kind=="health":return RED
    if kind=="grenade":return LIME
    return WEAPONS[w]["col"]


def icon(kind,w):
    rows=ART[w if kind=="weapon" else kind]
    palette=dict(s=STEEL,w=WHITE,r=RED,g=LIME,y=(255,203,60),c=color(kind,w))
    pic=pg.Surface((36,28),pg.SRCALPHA)
    for border in (True,False):
        for j,row in enumerate(rows):
            for i,ch in enumerate(row):
                if ch==".":continue
                x,y=18-len(row)+2*i,14-len(rows)+2*j
                if border:pic.fill(INK,(x-2,y-2,6,6))
                else:pic.fill(palette[ch],(x,y,2,2))
    return pic


def base(s,x,y,c,spread=0):
    D.ellipse(s,INK,(x-20,y+3,40,12))
    for h in (-1,1):
        u=x+h*(10+spread)
        s.fill(INK,(u-11,y+2,22,11))
        s.fill(STEEL,(u-9,y+4,18,5))
        s.fill(c,(u-7,y+8,14,3))
        s.fill(WHITE,(u-8+h*2,y+3,14,1))


def idle(r,s,item,p,x,y):
    k,w=item["kind"],item.get("w")
    c=color(k,w)
    t=item["age"]
    if item.get("crate"):
        base(s,x,y,c)
        for h in (-1,1):
            u=x+17*h
            for j in range(2):
                q=(t*1.3+j*.5)%1
                s.fill(c,(u,y+2-19*q,2,3))
    else:
        D.ellipse(s,INK,(x-13,y+4,26,8))
        D.ellipse(s,c,(x-13,y+4,26,8),1)
    v=y-9+math.sin(t*4)*2
    s.blit(r.crate_sprite(k,w),(x-18,v-14))
    if math.hypot(item["x"]-p.x,item["y"]-p.y)<190:
        label=WEAPONS[w]["name"] if k=="weapon" else "HEALTH" if k=="health" else "GRENADES"
        if (k=="health" and p.hp>=p.mhp) or (k=="grenade" and p.grenades>=p.gcap()):
            label+=" FULL"
        width=len(label)*8+8
        s.fill(INK,(x-width/2,v-31,width,13))
        r.fonts.text(s,label,8,c,(x,v-29),"tc",shadow=False)


def collect(r,s,g,cx,cy):
    rows={}
    for when,px,py,kind,w,crate,owner,label in g.supply_fx:
        age=g.t-when
        x,y=px-cx,py-cy
        if not (-180<x<s.get_width()+180 and -180<y<s.get_height()+180):continue
        c=color(kind,w)
        p=g.players[owner]
        dx,dy=p.x-px,p.y-py
        if math.hypot(dx,dy)>190:dx=dy=0
        if age<.48:
            q=age/.48
            if crate and q<.68:base(s,x,y,c,round(13*q))
            D.ellipse(s,c,(x-37*q,y+6-17*q,74*q,34*q),1)
            for j in range(10):
                a=j*2.4
                u=x+math.cos(a)*q*(32+j%3*7)
                v=y-7+math.sin(a)*q*30-15*math.sin(q*math.pi)
                size=1+int((1-q)*3)
                col=WHITE if j%3==0 else c
                s.fill(col,(u-size,v-1,size*2,2))
                if kind=="health":s.fill(col,(u-1,v-size,2,size*2))
        if age<.36:
            for j in range(5,-1,-1):
                f=max(0,min(1,(age-j*.012)/.3))
                u=x+dx*f
                v=y-10+dy*f-32*math.sin(f*math.pi)
                if j:D.circle(s,c,(u,v),max(1,4-j//2))
                elif f<1:
                    size=1-max(0,f-.52)*2
                    img=r.crate_sprite(kind,w)
                    if size<1:img=pg.transform.scale(img,(max(1,int(36*size)),max(1,int(28*size))))
                    s.blit(img,img.get_rect(center=(u,v)))
        if .27<age<.6:
            D.circle(s,c,(x+dx,y+dy),int(12+52*(age-.27)),2)
        if age>.12:
            row=rows.get(owner,0)
            rows[owner]=row+1
            u,v=x+dx,y+dy-57-min(9,age*12)-18*row
            width=len(label)*8+12
            s.fill(INK,(u-width/2,v-8,width,16))
            s.fill(c,(u-width/2,v-8,3,16))
            r.fonts.text(s,label,8,c,(u,v),"mc",shadow=False)
