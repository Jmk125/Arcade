"""Xenobiology sprites shared by combat and the Academy."""
from math import sin,cos,pi
import pygame as pg
import biosphere as bio

D=pg.draw
INK=(12,12,31)
LIGHT=(242,251,240)
GOLD=(255,201,77)
ICE=(75,236,252)
HOT=(255,92,79)
MINT=(95,248,168)


def dim(c,f):return tuple(int(v*f) for v in c)


def specimen(r,key,angle,t,elite=False,flash=False):
    direction=round(angle*8/pi)%16
    frame=int(t*7)%4
    token=("bio",key,direction,frame,elite,flash)
    if token in r.cache:return r.cache[token]
    s=pg.Surface((52,52),pg.SRCALPHA)
    c=LIGHT if flash else bio.SPEC[key].col
    mid=dim(c,.59)
    dark=dim(c,.32)
    wave=(0,3,0,-3)[frame]
    def oval(x,y,a,b,col):
        D.ellipse(s,INK,(25+x-a,25+y-b,2*a+3,2*b+3))
        D.ellipse(s,col,(26+x-a,26+y-b,2*a+1,2*b+1))
    def line(pts,col,n=2):
        pts=[(26+x,26+y) for x,y in pts]
        D.lines(s,INK,False,pts,n+2)
        D.lines(s,col,False,pts,n)
    def fin(pts,col):
        pts=[(26+x,26+y) for x,y in pts]
        D.polygon(s,col,pts)
        D.lines(s,INK,True,pts,2)
    for h in (-1,1):
        if key in ("wing","ghost","fin","rift","drone"):
            fin([(8,h*4),(-8,h*(19+wave)),(-15,h*14),(-6,h*3)],mid)
            line([(4,h*6),(-8,h*(17+wave))],c)
            if key=="drone":oval(-6,h*14,5,5,ICE)
        elif key in ("worm","leech","coil","slime"):
            for j in range(4,0,-1):
                oval(-j*4,h*int(wave*j*.42),7-j,9-j,mid if j%2 else c)
        elif key=="flower":
            for j in range(4):
                oval(int(11*cos(j)),int(h*11*sin(j)),6,6,c if j%2 else mid)
        else:
            for j in range(3):
                x=j*6-7
                v=wave if j%2 else -wave
                line([(x,h*3),(x-3+v,h*12),(x+3+v,h*15)],mid)
            if key in ("stalker","vine","scorpion","welder","scrap"):
                line([(4,5*h),(9,13*h),(17,h*(10+wave))],c,3)
                if key=="vine":line([(17,h*(10+wave)),(21,h*6),(19,h*3)],MINT)
                else:oval(16,h*(10+wave),4,3,GOLD if key=="welder" else mid)
            if key in ("thorn","mite","prism","mirror","coilbug"):
                for j in range(3):
                    fin([(j*6-11,h*5),(j*6-14,h*(17-j)),(j*6-4,h*6)],LIGHT if key=="mite" else c)
            if key=="hopper":oval(-8,h*(11+wave),9,5,mid)
            if key=="nurse":oval(-4,h*12,7,5,c)
        if key=="scorpion":
            line([(-5,0),(-18,0),(-21,-10),(-15,-17),(-8,-16+wave)],GOLD,4)
        if key=="bone":line([(4,h*5),(10,h*10),(18,h*7)],LIGHT,3)
    oval(-2,0,12,9,dark)
    oval(-4,-1,9,7,mid)
    oval(-6,-3,5,3,c)
    if key=="slime":
        oval(0,0,14+wave//2,12-wave//2,c)
        oval(-5,-5,3,2,LIGHT)
    if key in ("beetle","shell","scrap","bone"):
        for x in (-9,-4,1):
            line([(x-3,-7),(x,0),(x-3,7)],HOT if key=="beetle" else c,3)
    if key=="shell":oval(8,0,6,14,mid)
    if key=="cap":
        oval(-3,0,12,15,c)
        for x,y in [(-7,-6),(1,8),(3,-6),(-4,4)]:oval(x,y,2,2,LIGHT)
    if key=="mirror":fin([(-15,0),(-4,-12),(6,0),(-4,12)],LIGHT)
    if key in ("coilbug","drone","coil","rift","ghost"):
        D.circle(s,c,(23,26),6+wave//2,2)
        D.circle(s,LIGHT,(23,26),3)
    if key in ("welder","scrap","drone"):
        D.rect(s,INK,(14,20,15,13))
        for j in range(3):s.fill(c,(16+4*j,22,2,9))
    if key=="nurse":
        s.fill(LIGHT,(17,25,12,3))
        s.fill(LIGHT,(21,21,4,11))
    oval(8,0,6,6,INK)
    for h in (-1,1):
        s.fill(c,(34,25+h*3,5,3))
        s.fill(LIGHT,(36,25+h*3,2,2))
        if key in ("worm","leech","stalker","thorn","bone"):line([(10,h*5),(16,h*5),(18,h*2)],LIGHT)
    if key=="fin":
        fin([(-10,0),(-22,-9-wave),(-19,0),(-22,9+wave)],c)
        line([(-8,-4),(-1,0),(-8,4)],LIGHT)
    if key=="wing":
        for h in (-1,1):
            fin([(14,0),(-12,h*(22+wave)),(-8,h*8),(-17,h*6)],mid)
            line([(10,h*2),(-10,h*(20+wave))],c)
    if key=="ghost":
        for j in (-1,0,1):
            line([(-6,j*6),(-14,j*5+wave),(-23,j*7-wave)],c if j==0 else mid,3)
    if key=="coilbug":
        for h in (-1,1):
            line([(4,h*6),(13,h*13),(11,h*18),(18,h*19)],LIGHT)
            oval(18,h*18,3,3,c)
    if key=="coil":
        for j in range(3):
            oval(-8-j*4,j*2-2,5,13-j*3,c)
            line([(-8-j*4,-9+j*4),(-8-j*4,8-j)],mid,2)
    if key=="mite":
        for h in (-1,1):
            fin([(-6,h*5),(-13,h*20),(4,h*9)],LIGHT)
        fin([(-4,-6),(-15,0),(-5,6),(3,0)],c)
    if key=="shell":
        for h in (-1,1):
            fin([(-4,h*6),(3,h*17),(13,h*15),(17,h*3)],mid)
            line([(1,h*11),(12,h*14),(16,h*6)],c)
    if key=="worm":
        for h in (-1,1):
            line([(-7,h*5),(-13,h*(5+wave)),(-22,h*(10+wave))],mid,4)
            fin([(9,h*4),(19,h*9),(15,0)],c)
    if key=="scrap":
        for h in (-1,1):
            oval(-8,h*11,7,6,mid)
            oval(-8,h*11,3,3,INK)
    if key=="leech":
        oval(11,0,5,6,c)
        oval(12,0,3,4,INK)
    if elite:
        for h in (-1,1):line([(-12,0),(-15,h*8),(-20,h*12)],GOLD,3)
    s=pg.transform.rotate(s,-direction*22.5)
    if elite:s=pg.transform.scale_by(s,1.26)
    r.cache[token]=s
    return s


def wildlife(s,k,x,y,t,panic=0,angle=0):
    if k=="lights":
        for j in range(11):
            radius=12+j+panic*27
            u,v=x+radius*sin(j*1.9+t),y+radius*.65*cos(j*5+t*2)
            D.circle(s,(47,138,130),(u,v),3)
            D.circle(s,(235,255,135),(u,v),2 if j%2 else 1)
        return
    h=1 if cos(angle)>0 else -1
    big=k=="grazer"
    c=(108,171,151) if big else (176,93,153)
    w=30 if big else 19
    D.ellipse(s,INK,(x-w,y-6,w*2,17))
    for j in (-1,1):
        for i in (-1,1):
            u=x+i*w*.55+j*4
            D.line(s,INK,(u,y-8),(u+4*sin(7*t+i*j),y+7),6)
    D.line(s,INK,(x-h*w/2,y-8),(x-h*(w+12),y-12+6*sin(t*4)),5)
    D.ellipse(s,INK,(x-w,y-27,w*2,27))
    D.ellipse(s,c,(x-w+2,y-25,w*2-4,23))
    for j in range(5):
        u=x+(j-2)*w*.31
        D.polygon(s,dim(c,.48),[(u-5,y-19),(u,y-33+j%2*5),(u+5,y-18)])
    u=x+h*w
    D.circle(s,INK,(u,y-13),12)
    D.circle(s,c,(u,y-14),10)
    D.circle(s,GOLD,(u+h*5,y-16),2)
    if big:
        for i in (-1,1):D.line(s,(238,221,174),(u+i*5,y-20),(u+i*12,y-34),4)
    else:D.line(s,LIGHT,(u+h*6,y-10),(u+h*4,y-2),3)


def creature(r,s,e,x,y):
    k=e.kind
    c=bio.SPEC[k].col
    if e.buried:return
    if e.hidden and not e.hurt:
        if k=="flower":
            for j in range(8):
                u,v=x+11*sin(j*2.4),y+11*cos(j*2.4)
                D.circle(s,(40,94,64),(u,v),10)
                D.circle(s,c,(u,v-5),6)
                D.circle(s,GOLD,(u,v-5),2)
        if int(e.anim*3)%5:
            for i in (-1,1):s.fill(c if k=="stalker" else INK,(x+4*i,y-3,3,2))
        return
    if k=="mirror" and e.blink:
        for i in (-1,1):
            image=specimen(r,k,e.face,e.anim)
            s.blit(image,image.get_rect(center=(x+i*34,y+19*sin(e.anim*5+i))))
    shadow_y=y
    if e.windup and k in bio.LEAP:shadow_y+=46*sin(e.windup/e.duration*pi)
    D.ellipse(s,INK,(x-e.r,shadow_y-2,e.r*2,10))


    if k=="ghost" and e.blink and int(e.anim*12)%2:return
    image=specimen(r,k,e.face,e.anim,e.elite,e.hurt>0)
    s.blit(image,image.get_rect(center=(x,y-4)))
    for j in range(e.plates):s.fill(LIGHT,(x-9+j*7,y-22,5,3))
    if e.elite:
        D.lines(s,GOLD,False,[(x-7,y-31),(x,y-27),(x+7,y-31)],3)
        s.fill(INK,(x-17,y+19,34,5))
        s.fill(GOLD,(x-16,y+20,32*e.hp/e.mhp,3))


def ground(r,s,g,cx,cy):
    w,h=s.get_size()
    for a in g.wild:
        x,y=a.x-cx,a.y-cy
        if -80<x<w+80 and -80<y<h+80:wildlife(s,a.kind,x,y,g.t+a.seed,a.panic,a.angle)
    for z in g.zones:
        k,x,y,left,total,*_=z
        x-=cx
        y-=cy
        if not (-85<x<w+85 and -85<y<h+85):continue
        c={"hot":HOT,"gas":MINT,"ice":ICE,"wind":GOLD,"flash":LIGHT}[k]
        size=int(bio.radius(z))
        if k in ("ice","hot"):
            D.ellipse(s,dim(c,.46),(x-size,y-size,size*2,size*2))
        D.circle(s,c,(x,y),size,1)
        for i in range(12):
            a=g.t*5+i*2.4
            u=x+sin(a)*size*(i/12)
            v=y+cos(a)*size*(i/12)
            if k=="wind":v-=34*i/12
            D.circle(s,c,(u,v),3 if k=="gas" else 2)
    for k,u,v,when,angle,elite in g.fallen:
        x,y=u-cx,v-cy
        q=(g.t-when)/.58
        if not (-66<x<w+66 and -66<y<h+66):continue
        c=bio.SPEC[k].col
        if k in ("wing","ghost","stalker","fin","hopper"):
            for j in range(7):
                u=x+cos(14*j)*q*46
                v=y+sin(14*j)*q*46
                D.line(s,c,(u,v),(u-7*(1-q),v+7*(1-q)),2)
        if k in ("thorn","flower","vine","nurse","cap","slime"):
            for j in range(8):
                u=x+cos(j*pi/4)*q*32
                v=y+sin(j*pi/4)*q*30-19*sin(q*pi)
                D.circle(s,c,(u,v),int(5*(1-q)))
        if k in ("mirror","mite","coilbug","drone","ghost","rift"):
            D.circle(s,c,(x,y),round(40*q),2)
        image=specimen(r,k,angle,g.t,elite)
        half=image.get_width()//2
        for i in (-1,1):
            piece=image.subsurface((0 if i<0 else half,0,half,image.get_height()))
            piece=pg.transform.rotozoom(piece,i*q*155,max(.02,1-q))
            s.blit(piece,piece.get_rect(center=(x+i*(7+q*23),y-24*sin(q*pi))))


def warnings(s,g,cx,cy):
    for e in g.enemies:
        if not getattr(e,"windup",0):continue
        x,y=e.x-cx,e.y-cy
        u,v=e.cast[0]-cx,e.cast[1]-cy
        q=1-e.windup/e.duration
        k=e.kind
        c=HOT if int(q*10)%2 else GOLD
        if k in bio.LEAP or k in ("vine","drone","leech"):
            rad=bio.attack_radius(e)
            D.circle(s,c,(u,v),rad,2)
            D.circle(s,c,(u,v),round(rad*(1-q)),1)
            if e.buried:
                for j in range(9):
                    f=max(0,q-j*.04)
                    D.circle(s,(202,153,93),(x+(u-x)*f,y+(v-y)*f+sin(j*4)*4),7-j//2)
            if k=="vine":D.line(s,MINT,(x,y),(x+(u-x)*q,y+(v-y)*q),3)
        elif k in bio.SUPPORT and e.ally and not e.ally.dead:
            a,b=e.ally.x-cx,e.ally.y-cy
            D.lines(s,c if k=="coilbug" else MINT,False,[(x,y),((x+a)/2,(y+b)/2+4*sin(q*35)),(a,b)],2)
        elif k in ("thorn","coil"):
            for off in ((-.26,0,.26) if k=="thorn" else (0,)):
                D.line(s,c,(x,y),(x+94*cos(e.attack_face+off),y+94*sin(e.attack_face+off)),1)
        else:D.circle(s,c,(x,y),int(24-7*q),2)
    for p in g.alive_players():
        if p.snared or p.emp or p.slide:
            D.circle(s,MINT if p.snared else GOLD if p.emp else ICE,(p.x-cx,p.y-cy),19,2)

def field_portrait(r,k,t):
    from types import SimpleNamespace
    import game as G
    if k in bio.anomalies.DATA:
        from secret_art import portrait
        return portrait(r,k,t)
    if k=="warden":
        from guardian_art import beast
        image=pg.Surface((400,280),pg.SRCALPHA)
        beast(image,SimpleNamespace(x=200,y=125,t=2+t,flash=0,death=0,hp=1,max_hp=1))
        return pg.transform.scale(image,(232,162))
    kind="organ" if k.isupper() else "brute" if k=="beast" else k
    e=SimpleNamespace(portrait=True,kind=kind,x=96,y=106,face=.6*sin(t*1.5),anim=t,t=t+1,
                      r=G.ENEMY[kind]["r"],hurt=0,hp=1,mhp=1,state="idle",
                      warning=None,wob=0,generation=0)
    if kind=="organ":e.organ=k
    if kind=="abyss":e.face=t*1.8
    image=pg.Surface((192,192),pg.SRCALPHA)
    r.draw_enemy(image,e,0,0,t)
    box=image.get_bounding_rect()
    scale=min(5,138/max(1,box.w,box.h))
    return pg.transform.scale_by(image.subsurface(box),scale)


def journal(app,s):
    from render import WHITE,GREY
    f=app.r.fonts
    index=app.bio_index
    found,kills=bio.guide(app.store)
    book=tuple(found)

    def category(k):
        if k in bio.anomalies.FRIENDS:return "CONTACT"
        if k in ("eclipse","drill","derelict","rover","doubles"):return "HOSTILE"
        if k in bio.CHIEFS or k in bio.SECRET_CHIEFS:return "BOSS"
        if k in bio.FIELD:return "HIVE ORGAN" if k.isupper() else "COMMON" if k in bio.COMMON else "FIELD TARGET"
        return "WILDLIFE" if k in bio.WILD else bio.SPEC[k].home
    def text(msg,x,y,size=10,c=WHITE,anchor="tl"):
        f.text(s,msg,size,c,(x,y),anchor,shadow=False)
    s.fill((6,9,23))
    app.panel(s,"XENOBIOLOGY",(18,16,355,504),ICE)
    text(f"SCANS  {sum(bool(n) for n in found.values()):02d} / {len(found)}",40,64,10,MINT)
    text(f"PAGE {index//7+1}/{(len(book)+6)//7}",350,64,10,ICE,"tr")
    first=(index//7)*7
    for j,k in enumerate(book[first:first+7]):
        y=92+j*52
        wild=k in bio.WILD
        title=bio.RECORDS[k][0] if k in bio.RECORDS else bio.WILD[k][0] if wild else bio.SPEC[k].name
        world=category(k)
        chosen=index==first+j
        s.fill((28,58,79) if chosen else (14,22,43),(32,y,326,47))
        if chosen:s.fill(ICE,(32,y,4,47))
        text(f"{first+j+1:02d}",46,y+18,10,ICE if chosen else GREY)
        text(title if found[k] else "UNKNOWN",86,y+8,12,WHITE if found[k] else GREY)
        text(world,86,y+29,8,MINT if wild else ICE)
        if found[k] and not wild:
            text(("ELITE  " if found[k]==2 else "")+f"{kills[k]:,}",344,y+29,8,GOLD,"tr")
    text("UP / DOWN   SPECIES",46,474,8,WHITE)
    text("LEFT / RIGHT   PAGE     B / ESC   BACK",46,493,8,GREY)
    k=book[index]
    wild=k in bio.WILD
    if k in bio.RECORDS:
        title,habit,tip=bio.RECORDS[k]
        c=GOLD if k in bio.CHIEFS or k in bio.SECRET_CHIEFS else ICE
        world=category(k)
    elif wild:
        title,habit,tip=bio.WILD[k]
        c=MINT
        world="FREE ROAMING"
    else:
        entry=bio.SPEC[k]
        title,habit,tip,c,world=entry.name,entry.habit,entry.tip,entry.col,entry.home
    rank=found[k]
    app.panel(s,title if rank else "UNIDENTIFIED",(390,16,552,504),c if rank else GREY)
    rect=pg.Rect(409,66,514,209)
    s.fill((10,23,41),rect)
    for x in range(410,921,19):D.line(s,(20,45,63),(x,66),(x,274))
    for y in range(66,275,19):D.line(s,(20,45,63),(409,y),(922,y))
    for radius in (65,89):D.circle(s,(29,69,90),(666,170),radius,1)
    text(world,421,78,10,ICE)
    if not rank:
        text("?",666,165,32,GREY,"mc")
        text("NO SCAN",666,244,10,GREY,"mc")
        text("OBSERVE THIS CREATURE IN THE FIELD",666,354,12,WHITE,"mc")
        text("APPROACH IT TO RECORD A SCAN.",666,389,10,ICE,"mc")
        return
    t=app.t
    if k in bio.RECORDS:
        img=field_portrait(app.r,k,t)
    elif wild:
        img=pg.Surface((100,76),pg.SRCALPHA)
        wildlife(img,k,50,45,t,0,0)
        img=pg.transform.scale(img,(240,182))
    else:
        img=specimen(app.r,k,.48*sin(t*1.6),t,rank==2)
        img=pg.transform.scale_by(img,3)
    s.blit(img,img.get_rect(center=(666,170)))
    if k not in bio.RECORDS:
        text("WILDLIFE" if wild else "ELITE SIGHTING" if rank==2 else "NATIVE",909,78,8,GOLD if rank==2 else c,"tr")
    if not wild and k!="visitor":
        label="VICTORIES" if k in bio.CHIEFS or k in bio.SECRET_CHIEFS else "KILLS"
        if k in ("eclipse","drill","derelict","rover","doubles"):label="KILLS"
        if k=="satellite":label="RESCUES"
        text(f"LIFETIME {label}  {kills[k]:,}",910,250,10,GOLD,"tr")
    text("SCAN RECORDED",421,252,8,MINT)
    for label,body,y in [("BEHAVIOR",habit,300),("FIELD NOTES" if wild or k in bio.anomalies.FRIENDS else "COUNTERPLAY",tip,395)]:
        text(label,421,y,10,c)
        for i,line in enumerate(app.r.wrap(body.upper(),40)):text(line,421,y+24+i*19,12)
