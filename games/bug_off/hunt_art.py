"""World-space attack warnings and animated boss sprites."""
import math
import pygame as pg

INK = (21, 12, 39)
GOLD = (255, 211, 74)
WHITE = (255, 250, 217)
RED = (255, 67, 63)
ICE = (106, 247, 255)
COLORS = {"ironhorn": (255,137,49), "prism": (194,133,255), "splitter": (163,244,78)}


def warnings(s,g,cx,cy):
    d = pg.draw
    for o in g.objs:
        if o.kind not in COLORS or o.done:
            continue
        x,y = o.x-cx,o.y-cy
        if o.kind=="ironhorn":
            for i in range(48):
                a = i*math.tau/48
                u,v = x+242*math.cos(a),y+242*math.sin(a)
                d.circle(s,INK,(u,v),4)
                d.circle(s,COLORS[o.kind],(u,v),2)
        for e in o.parts:
            if e.dead:
                continue
            x,y = e.x-cx,e.y-cy
            if e.kind=="prism":
                for i in range(64):
                    a = i*math.tau/64
                    d.circle(s,ICE,(x+284*math.cos(a),y+284*math.sin(a)),2)
                if e.state in ("sweep","warning"):
                    for i in range(e.beams):
                        a = e.face+i*math.tau/e.beams
                        u,v = math.cos(a),math.sin(a)
                        if e.state=="warning":
                            for r in range(34,284,16):
                                d.line(s,GOLD,(x+r*u,y+r*v),(x+(r+9)*u,y+(r+9)*v),3)
                        else:
                            for col,w in [((90,13,123),9),((255,64,192),6),(WHITE,2)]:
                                d.line(s,col,(x,y),(x+284*u,y+284*v),w)
            if e.kind=="ironhorn" and e.state in ("warning","charge"):
                u,v = math.cos(e.face),math.sin(e.face)
                for side in (-1,1):
                    a,b = x+side*43*v,y-side*43*u
                    d.line(s,RED,(a,b),(a+e.run*u,b+e.run*v),3)
                for r in range(36,int(e.run),34):
                    a,b = x+r*u,y+r*v
                    d.lines(s,GOLD,False,[(a+13*v,b-13*u),(a+12*u,b+12*v),(a-13*v,b+13*u)],4)


def draw(renderer,s,e,x,y,t):
    d = pg.draw
    color = COLORS[e.kind]
    r = e.r
    d.ellipse(s,(38,23,43),(x-r-5,y-10,2*r+10,r))
    u,v = math.cos(e.face),math.sin(e.face)

    def pt(a,b):
        return x+a*u-b*v,y+a*v+b*u

    if e.kind=="ironhorn":
        exposed = e.state=="stunned"
        for side in (-1,1):
            for i in (-1,0,1):
                a = i*17+3*math.sin(t*10+i)
                leg = [pt(a,side*17),pt(a+7,side*35),pt(a-6,side*41)]
                d.lines(s,INK,False,leg,9)
                d.lines(s,(181,68,43),False,leg,4)
            horn = [pt(12,side*7),pt(21,side*24),pt(47,side*14),pt(29,side*13)]
            d.polygon(s,WHITE,horn)
            d.polygon(s,INK,horn,3)
        d.circle(s,INK,(x,y),33)
        for j in (-16,-5,7):
            for side in (-1,1):
                shell = [pt(j-13,0),pt(j-6,side*23),pt(j+8,side*29),pt(j+12,side*5)]
                d.polygon(s,WHITE if e.hurt else color,shell)
                d.polygon(s,INK,shell,3)
        d.circle(s,INK,pt(20,0),15)
        for side in (-1,1):
            d.circle(s,RED if e.state=="warning" else GOLD,pt(25,side*7),4)
        d.circle(s,INK,pt(-6,0),15)
        d.circle(s,ICE if exposed else (132,56,54),pt(-6,0),11)
        if exposed:
            d.circle(s,WHITE,pt(-6,0),6)
            renderer.fonts.text(s,"EXPOSED",8,ICE,(x,y+49),"mc")
    elif e.kind=="prism":
        for i in range(8):
            a = i*math.pi/4+t*.4
            def radial(dist,offset):
                return x+dist*math.cos(a+offset),y+dist*math.sin(a+offset)
            leg = [radial(14,0),radial(39,.18),radial(47,.4)]
            d.lines(s,INK,False,leg,8)
            d.lines(s,color,False,leg,3)
        for j in range(6):
            a = t*.8+j*math.pi/3
            pts = [(x+dist*math.cos(a+b),y+dist*math.sin(a+b))
                   for dist,b in [(13,0),(25,-.47),(37,0),(25,.47)]]
            d.polygon(s,WHITE if e.hurt else color,pts)
            d.polygon(s,INK,pts,3)
            d.line(s,ICE,pts[1],pts[2],3)
        d.circle(s,INK,(x,y),20)
        d.circle(s,RED if e.state=="sweep" else ICE,(x,y),15)
        d.circle(s,WHITE,(x-3,y-4),8)
        d.circle(s,INK,(x,y),5)
    else:
        for i in range(9):
            a = i*math.tau/9+t*.8
            dist = r*(.78+.12*math.sin(t*7+i))
            pos = (x+dist*math.cos(a),y+dist*math.sin(a))
            d.circle(s,INK,pos,r//3+3)
            d.circle(s,(72,168,103),pos,r//3)
        d.circle(s,WHITE if e.hurt else color,(x,y),r-2)
        for i in (-1,1):
            pos = pt(r*.24,i*r*.4)
            d.circle(s,INK,pos,int(r*.35))
            d.circle(s,(255,85,149),pos,int(r*.24))
            d.circle(s,WHITE,pt(r*.32,i*r*.45),2)
        for j in range(2-e.generation):
            d.circle(s,(30,110,82),pt(-12,j*15-7),6)
            d.circle(s,GOLD,pt(-12,j*15-7),3)
    if getattr(e,"portrait",False):return
    w = 3*r
    top = y-r-24
    s.fill(INK,(x-w//2-2,top-2,w+4,10))
    s.fill(color,(x-w//2,top,max(1,int(w*e.hp/e.mhp)),6))
