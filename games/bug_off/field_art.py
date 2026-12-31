"""Field machinery, live construction and saved planet landmarks."""
from world_depth import place
import math
from functools import lru_cache
from math import sin,cos
import pygame as pg
from campaign import MISSIONS

d=pg.draw
INK=(13,17,33)
RIM=(52,68,86)
STEEL=(119,151,168)
WHITE=(220,249,247)
GOLD=(255,188,74)
ICE=(76,232,249)
HOT=(255,91,62)
LIME=(115,254,155)


def plate(s,x,y,w,h,c):
    d.rect(s,INK,(x-w/2-3,y-h/2-2,w+6,h+7),4)
    d.rect(s,c,(x-w/2,y-h/2,w,h))
    d.line(s,WHITE,(x-w/2,y-h/2),(x+w/2-1,y-h/2),2)
    d.line(s,RIM,(x-w/2,y+h/2-2),(x+w/2-1,y+h/2-2),3)


def tag(r,s,x,y,text,c):
    w=len(text)*8+12
    d.rect(s,INK,(x-w/2,y-8,w,16))
    d.rect(s,c,(x-w/2,y-8,3,16))
    r.fonts.text(s,text,8,c,(x,y),"mc")


def gorge(s,x,y,f):
    d.rect(s,(10,8,25),(x-115,y-272,230,544))
    for side in (-1,1):
        for j in range(34):
            v=y-272+j*16
            for i,col in enumerate(((28,22,44),(51,41,65),(85,71,88),STEEL)):
                w=55-i*15+int(8*sin(j*328+side*i))
                d.rect(s,col,(x+115-w if side>0 else x-115,v,w,16))
        for v in (-39,39):
            plate(s,x+side*123,y+v,21,17,GOLD)
    for v in (-32,32):
        d.line(s,RIM,(x-118,y+v),(x+118,y+v),5)
    for i in range(int(20*f)):
        u=x-120+i*12
        d.rect(s,INK,(u,y-31,12,63))
        d.rect(s,STEEL,(u+1,y-29,10,59))
        for v in (-28,23):d.rect(s,GOLD if i%2 else INK,(u,y+v,12,6))
        if i%3==1:d.rect(s,WHITE,(u,y,10,2))
    if 0<f<1:
        u=x-120+240*f
        plate(s,u,y,10,82,GOLD)
        for i in range(10):
            d.circle(s,WHITE,(u+i*2,y+27*sin(i*42+f*54)),2)


def ship(s,x,y,t,flame=True):
    import dropship
    for h in (-1,1):
        a=x+h*33
        d.polygon(s,INK,[(x,y-28),(x+h*56,y+10),(x+h*54,y+24),(x,y+13)])
        d.polygon(s,STEEL,[(x,y-22),(x+h*51,y+10),(x+h*51,y+19),(x,y+10)])
        if flame:dropship.plume(s,a,y+21,t,scale=.52)
        plate(s,a,y,15,44,RIM)
        plate(s,a,y+10,16,7,GOLD)
    plate(s,x,y-8,32,59,STEEL)
    plate(s,x,y-19,22,16,ICE)
    d.rect(s,INK,(x-9,y,18,19))
    for j in range(3):d.rect(s,GOLD,(x-6,y+j*6,12,2))


def landmark(r, s, k, x, y, t, c, live=True):
    # Painted landing pads, fossils and pipe runs sit underneath the actors.
    if k in ("lander", "evac", "rescue", "fuel", "scientists", "bones", "hunt", "pipeline", "pumps", "vents"):
        machine(s, k, x, y, t, c, live)
    else:
        place(r, y, machine, s, k, x, y, t, c, live)


def machine(s,k,x,y,t,c,live=True):
    if k=="titan":
        for h in (-1,1):
            a=x+h*31
            v=y+(10*h*sin(t*5) if live else 0)
            plate(s,a,v+25,28,42,RIM)
            plate(s,a,v+40,31,13,STEEL)
            plate(s,x+h*50,y-11,23,48,STEEL)
            for i in (-5,5):plate(s,x+h*50+i,y+12,6,26,RIM)
            plate(s,x+h*41,y-32,32,18,GOLD)
        plate(s,x,y-6,55,58,RIM)
        plate(s,x,y-33,34,22,STEEL)
        d.rect(s,c,(x-12,y-34,24,6))
        for radius,col in ((17,INK),(13,c),(7,WHITE)):d.circle(s,col,(x,y),radius)
    elif k=="rover":
        plate(s,x,y,97,73,STEEL)
        d.rect(s,INK,(x-34,y-22,68,55))
        for i in range(3):plate(s,x,y-22+i*8,64,5,RIM)
        plate(s,x,y+11,46,21,GOLD)
        for i in (-16,16):d.circle(s,c,(x+i,y+22),6)
    elif k=="train":
        for i in range(-2,3):
            u=x+i*62
            plate(s,u,y,53,30,STEEL if i else GOLD)
            for j in (-16,0,16):
                d.rect(s,RIM,(u+j-3,y-10,7,21))
                d.circle(s,INK,(u+j,y+15),7)
                d.circle(s,c,(u+j,y+15),3)
            plate(s,u,y-12,31,10,c)
    elif k in ("portal","temple"):
        for i in range(7):
            d.circle(s,INK if i%2==0 else RIM,(x,y),58-i*6)
        for i in range(12):
            a=i*math.pi/6+t*.3
            plate(s,x+cos(a)*53,y+sin(a)*53,10,10,c)
        if live:
            for i in range(4):d.circle(s,c,(x,y),int((i*11+t*26)%44),2)
        else:d.line(s,GOLD,(x-38,y-38),(x+38,y+38),8)
    elif k in ("bones","hunt"):
        for i in range(-6,7):
            u,v=x+i*14,y+12*sin(i*.5)
            h=38-4*abs(i)
            d.ellipse(s,c,(u-7,v-h,16,2*h),4)
            d.rect(s,WHITE,(u-6,v-5,12,10))
        plate(s,x+103,y,32,30,c)
        for h in (-7,7):d.circle(s,INK,(x+100,y+h),4)
    elif k in ("orbitalgun","demo","blackout","district"):
        for i in (-1,1,0):
            u=x+i*48
            plate(s,u,y-11,40,74-abs(i)*20,RIM)
            for a in range(3):
                for b in range(4):d.rect(s,c,(u-14+11*a,y-29+b*12,6,6))
        if k=="orbitalgun":
            d.line(s,INK,(x,y),(x+38,y-85),22)
            d.line(s,STEEL,(x,y),(x+38,y-85),14)
            d.circle(s,c,(x+38,y-85),8)
    elif k=="terra":
        for i in range(10):
            u,v=x+sin(i*48)*90,y+cos(i*74)*55
            d.line(s,RIM,(u,v),(u,v-33),7)
            for a,b in ((-9,0),(10,0),(0,-15)):
                d.circle(s,(29,105,81),(u+a,v+b-28),15)
                d.circle(s,c,(u+a,v+b-32),9)
    elif k in ("lander","evac","rescue","fuel","scientists"):
        d.circle(s,RIM,(x,y),52)
        d.circle(s,c,(x,y),47,3)
        for h in (-15,15):d.line(s,WHITE,(x+h,y-22),(x+h,y+22),6)
        d.line(s,WHITE,(x-15,y),(x+15,y),6)
    elif k=="drill":
        for i in range(7):
            u=x+i*11-33
            d.polygon(s,c,[(u-10,y),(u,y-25-i*19%50),(u+10,y)])
            d.line(s,WHITE,(u,y-25-i*19%50),(u-7,y),3)
    elif k in ("specimen","samples","heaters"):
        for h in (-22,0,22):
            plate(s,x+h,y,17,42,STEEL)
            d.rect(s,INK,(x+h-8,y-14,16,28))
            d.ellipse(s,LIME if k=="specimen" else GOLD if k=="heaters" else c,(x+h-6,y-12,12,24))
            d.line(s,WHITE,(x+h-3,y-6),(x+h-3,y+5),2)
    elif k in ("pipeline","pumps","vents"):
        for i in range(-4,5):
            plate(s,x+i*23,y+sin(i*.9)*16,23,18,STEEL)
            d.circle(s,c,(x+i*23,y+sin(i*.9)*16),4)
    else:
        plate(s,x,y,46,43,RIM)
        plate(s,x,y-8,24,30,c)
        for j in range(3):d.rect(s,INK,(x-8,y-j*6,16,3))
        if k in ("power","grid","reactor","orbital","dishes","upload"):
            a=t*1.7
            d.line(s,INK,(x,y),(x+34*cos(a),y+34*sin(a)),9)
            d.line(s,STEEL,(x,y),(x+34*cos(a),y+34*sin(a)),5)
            d.circle(s,c,(x,y),11)


@lru_cache(maxsize=128)
def footprint(direction, large, fresh):
    """Three gouges and a split heel. The base print points north."""
    img=pg.Surface((36,40),pg.SRCALPHA)
    rim = (255,186,100) if fresh else (143,106,84)
    clay = (163,71,44) if fresh else (81,56,54)
    hot = (255,110,64) if fresh else (175,116,82)
    pad=[(6,28),(11,21),(18,19),(25,21),(30,28),(25,35),(18,33),(11,35)]
    d.polygon(img,INK,pad)
    d.polygon(img,clay,[(9,28),(14,23),(22,23),(27,28),(25,32),(18,30),(12,32)])
    d.lines(img,rim,False,pad[3:],2)
    for i in (-1,0,1):
        x,y=18+10*i,12+abs(i)*5
        d.polygon(img,INK,[(x-4,y),(x+i*4,y-11),(x+4,y),(x+4,y+4),(x,y+7),(x-4,y+4)])
        d.line(img,hot,(x,y+3),(x+i*2,y-6),3)
        d.line(img,rim,(x,y+2),(x+i*2,y-6),1)
        d.rect(img,rim,(x-2,y+4,4,2))
    if not large:
        img=pg.transform.scale(img,(20,22))
    return pg.transform.rotate(img,-direction*360/32)


def tracks(s,o,cx,cy,t):
    if o.task=="boss":
        return
    seeking = o.task=="track"
    path = o.trail if seeking else o.sites+[o.start]
    width,height=s.get_size()
    stride=0
    for i,(a,b) in enumerate(zip(path,path[1:])):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy) or 1
        count=max(1,round(length/35))
        angle=round(math.atan2(dx,-dy)*16/math.pi)%32
        fresh = i>=o.marker-4 if seeking else i>=o.step
        for j in range(count):
            side=1 if stride%2 else -1
            stride+=1
            f=(j+.5)/count
            u=a[0]-cx+f*dx-side*dy*8/length
            v=a[1]-cy+f*dy+side*dx*8/length
            if not (-24<u<width+24 and -24<v<height+24):
                continue
            if not seeking and min(f,1-f)*length<36:
                continue
            img=footprint(angle,False,fresh)
            s.blit(img,img.get_rect(center=(round(u),round(v))))
        if not seeking:
            u,v=round(a[0]-cx),round(a[1]-cy)
            if -50<u<width+50 and -50<v<height+50:
                d.circle(s,INK,(u,v),27)
                d.circle(s,(61,40,42),(u,v),24)
                img=footprint(angle,True,fresh)
                s.blit(img,img.get_rect(center=(u,v)))
                if i==o.step:
                    scan=round(20*sin(t*4))
                    d.line(s,GOLD,(u-18,v+scan),(u+18,v+scan),2)


def epic(r,s,o,cx,cy,t):
    if o.done:return
    k=o.kind
    c=MISSIONS[k][2]
    x,y=o.x-cx,o.y-cy
    if o.reticle:
        a,b=o.reticle[0]-cx,o.reticle[1]-cy
        d.circle(s,HOT,(a,b),80,3)
        d.circle(s,GOLD,(a,b),max(1,int(o.wave*36)),2)
        tag(r,s,a,b+93,"INCOMING",HOT)
    if k=="train":
        for h in (-14,14):
            d.line(s,INK,(o.start[0]-386-cx,y+h),(o.start[0]+386-cx,y+h),6)
    if k=="hunt":
        tracks(s,o,cx,cy,t)
    elif k!="bones" or o.step==5:
        landmark(r,s,k,x,y,t,c if k not in ("titan","blackout") or o.step>=3 else STEEL,k!="titan")
    if k in ("titan","orbital","portal","blackout","terra","bones","evac"):
        for i,(a,b) in enumerate(o.sites):
            u,v=a-cx,b-cy
            if i in o.fixed:
                if k=="terra":place(r, v, machine, s,k,u,v,t,c)
                else:d.line(s,c,(u,v),(x,y),2)
            plate(s,u,v,24,29,LIME if i in o.fixed else c if i==o.step else RIM)
            r.fonts.text(s,str(i+1),8,INK,(u,v),"mc")
    for u,v in o.followers:place(r, v-cy, s.blit, r.captive_sprite(),(u-cx-11,v-cy-13))
    if o.task=="landing":ship(s,x,y-8*o.timer**2,t)
    if o.task in ("impact","fuse"):
        d.circle(s,HOT,(x,y),225,3)
        d.circle(s,HOT,(x,y),int(o.timer*20),2)
        if o.task=="impact":
            u,v=x+o.timer*32,y-o.timer*58
            d.line(s,HOT,(u,v),(u+60,v-110),14)
            plate(s,u,v,26,32,STEEL)
    for u,v in o.points():
        u-=cx
        v-=cy
        if o.task in ("defend","landing"):d.circle(s,c,(u,v),177,2)
        d.circle(s,c,(u,v),int(37+sin(t*6)*3),2)
        tag(r,s,u,v-62,o.caption(),c)
        if o.charge:d.rect(s,LIME,(u-38,v-51,76*o.charge/1.45,4))


def history(r,s,g,cx,cy,t):
    for k,a,b,start in g.changes:
        age=g.t-start
        x,y=a-cx,b-cy
        if not (-310<x<s.get_width()+310 and -320<y<s.get_height()+320):continue
        if k=="rescue":
            import rescue_art
            rescue_art.cleared(r,s,x,y,t,age)
        elif k=="bridge":
            if start>=0:continue  # Active crossings are rendered along the full map.
            if (a,b) in g.restored_gaps:gorge(s,x,y,1)
            else:
                for i in range(-6,7):plate(s,x+12*i,y,9,49,STEEL)
        elif k in ("botrun","bombing","orbital","demo","orbitalgun","satellite","breach","charges","eggs","roots","nests","towers"):
            for i,col in enumerate(((78,46,52),(51,31,44),INK)):
                d.ellipse(s,col,(x-109+15*i,y-74+12*i,218-30*i,148-24*i))
            for i in range(30):
                u,v=x+cos(i*88)*(75+i%5*8),y+sin(i*88)*(49+i%6*6)
                d.rect(s,HOT if i%3==0 else RIM,(u,v,9,5))
            if k=="towers":
                import tower_art
                tower_art.stump(s,x,y,t)
            if k=="satellite":
                plate(s,x,y,25,28,STEEL)
                for h in (-1,1):
                    for i in range(4):plate(s,x+h*(21+i*12),y,9,25,(68,110,183))
                d.circle(s,ICE,(x,y),8)
            if age<1.2 and k=="orbital":
                for w,col in ((54,ICE),(30,WHITE)):d.line(s,col,(x,y),(x,0),max(1,int(w*(1-age/1.2))))
        else:
            if k=="titan":
                x+=130*sin(age*.36)
                y+=95*sin(age*.72)
            if k=="portal":
                import nightgate_art
                place(r, y, nightgate_art.arch, s,x,y,t,3)
            elif k=="titan":
                import titan_art
                place(r, y, titan_art.walker, s,x,y,t)
            else:
                landmark(r,s,k,x,y,t,MISSIONS[k][2] if k in MISSIONS else ICE, k!="portal")
            if k=="evac" and age<3:ship(s,x,y-age**2*102,t)
        if age<2:
            d.circle(s,GOLD,(x,y),int(age*149),max(1,int(9-4*age)))
            for i in range(24):
                d.circle(s,WHITE,(x+cos(i*43)*age*92,y+sin(i*43)*age*92-age*40),2)
    for x,y,a,b,_ in g.tracers:d.line(s,ICE,(x-cx,y-cy),(a-cx,b-cy),3)


def stage(r,s,o,cx,cy,t):
    k=o.kind
    if o.done:return
    if getattr(o,"phase",None)=="finale":
        x,y=o.anchor
        radius=185 if o.duration>=6 else 0
        left=o.timer
        title="DEFEND" if radius else "STAND CLEAR"
        if k=="artillery":
            d.circle(s,GOLD,(x-cx,y-cy-180*(1-left/3)),9)
        if k=="specimen":place(r, y-cy, machine, s,k,x-cx,y-cy,t,LIME)
    elif k=="samples" and hasattr(o,"analysis"):
        x,y=o.x,o.y
        radius,left,title=95,5-o.analysis,"ANALYSIS"
        place(r, y-cy, machine, s,k,x-cx,y-cy,t,LIME)
    else:return
    if radius:d.circle(s,ICE,(x-cx,y-cy),radius,2)
    tag(r,s,x-cx,y-cy-88,title+" "+str(math.ceil(left))+"s",ICE)
