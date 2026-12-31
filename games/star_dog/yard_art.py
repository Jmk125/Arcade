"""Polygon wrecks, industrial tunnels and Boneyard set pieces."""
import math, random
from functools import lru_cache
import pygame as pg
import terrain
import fireball
from view import FAR
from view import normal, box, flat, gem, ring, mix, Camera, draw_model as draw
from catharsis import RADIUS,pos,aim,clamp
from boneyard import NAMES,SCENES,PERCH

D=pg.draw
INK=(9,12,30)
DARK=(40,49,74)
STEEL=(109,130,153)
BONE=(229,207,169)
GOLD=(255,180,51)
RED=(255,57,56)
ICE=(67,252,255)
WHITE=(255,250,225)


@lru_cache(None)
def sky():
    s=pg.Surface((960,540))
    rng=random.Random(277)
    s.fill(INK)
    for j in range(340):
        x=rng.randrange(960)
        y=int(244+53*math.sin(x*math.tau/960)+rng.gauss(0,25))
        r=rng.randrange(5,38)
        col=mix(INK,(92,44,83),rng.random()*.28)
        for off in (-960,0,960):
            D.circle(s,col,(x+off,y),r)
    for j in range(1350):
        x,y=rng.randrange(960),rng.randrange(540)
        s.fill(rng.choice((BONE,STEEL,WHITE)),(x,y,2 if j%11==0 else 1,1))
    for x,y,r,c in [(342,217,85,(63,44,65)),(342,217,79,GOLD),(342,217,77,BONE),(322,235,76,(101,86,95)),(310,240,72,(46,43,66))]:
        D.circle(s,c,(x,y),r)
    for j in range(65):
        x,y=rng.randrange(-57,57),rng.randrange(-57,57)
        if x*x+y*y<3600:
            D.circle(s,(58,52,74),(342+x,217+y),rng.randrange(2,10))
    D.polygon(s,INK,[(305,132),(357,191),(339,200),(395,226),(366,225),(428,288),(336,223),(315,210),(338,190)])
    for j in range(27):
        x=rng.randrange(314,443)
        y=x-142+rng.randrange(-28,22)
        D.polygon(s,STEEL,[(x,y),(x+6,y-7),(x+9,y+4)])
    return s


def space(s,yaw,horizon):
    s.fill(INK)
    dx=int(yaw*960/math.tau)%960
    for x in (-dx,960-dx):
        s.blit(sky(),(x,horizon-270))


@lru_cache(None)
def scrap():
    return box(0,0,0,9,6,8,STEEL)+box(0,1,0,12,2,9,GOLD)+box(2,4,0,2,5,3,DARK)


def _outside(poly,planes):
    """Subtract a convex part from one face, keeping the exposed fragments."""
    cuts=[]
    for nx,ny,nz,d in planes:
        distances=[nx*x+ny*y+nz*z-d for x,y,z in poly]
        if min(distances)>1e-7:
            return [poly]
        if max(distances)>1e-7:
            cuts.append((nx,ny,nz,d))
    pieces=[]
    for nx,ny,nz,d in cuts:
        inside=[]
        outside=[]
        a=poly[-1]
        da=nx*a[0]+ny*a[1]+nz*a[2]-d
        for b in poly:
            db=nx*b[0]+ny*b[1]+nz*b[2]-d
            if (da>1e-7 and db<-1e-7) or (db>1e-7 and da<-1e-7):
                t=da/(da-db)
                hit=tuple(u+t*(v-u) for u,v in zip(a,b))
                inside.append(hit)
                outside.append(hit)
            if db<=1e-7:inside.append(b)
            if db>=-1e-7:outside.append(b)
            a,da=b,db
        if len(outside)>=3:pieces.append(outside)
        if len(inside)<3:break
        poly=inside
    return pieces


@lru_cache(None)
def _shell():
    # All wreck variants share the same mesh. Cut away buried faces once,
    # keeping the part indices so the power-up animation can recolour it.
    parts=list(hull_parts(0))
    bounds=[]
    planes=[]
    for part in parts:
        bounds.append([(min(axis),max(axis)) for axis in zip(*(p for face,_,_ in part for p in face))])
        sides=[]
        for face,_,_ in part:
            n=normal(face)
            sides.append((*n,sum(a*b for a,b in zip(n,face[0]))))
        planes.append(sides)
    shell=[]
    for i,part in enumerate(parts):
        neighbours=[planes[j] for j,b in enumerate(bounds) if i!=j and
                    all(lo<=high and hi>=low for (lo,hi),(low,high) in zip(bounds[i],b))]
        for face,_,_ in part:
            # Replace the entire outer side with a continuous panel grid.
            if all(p[0]==37 for p in face) or all(p[0]==-37 for p in face):
                continue
            pieces=[face]
            for sides in neighbours:
                pieces=[fragment for poly in pieces for fragment in _outside(poly,sides)]
            shell.extend((poly,i) for poly in pieces if normal(poly)!=(0,0,0))
    return shell


class Hull(list):
    # A continuous dark backing seals single-pixel cracks between armour
    # panels. It goes behind the whole scene, never over visible details.
    backing=box(0,0,0,42,17,152,DARK)
    for side in (-1,1):
        backing+=box(side*29,0,-5,16,19,146,DARK)


@lru_cache(None)
def hull(lights=0):
    colours=[part[0][1] for part in hull_parts(lights)]
    mesh=[(poly,colours[i],False) for poly,i in _shell()] + _inlays(lights)
    return Hull(mesh)


def _inlays(lights):
    # Windows and running lights share edges with the armour instead of
    # competing with it for draw order at grazing angles.
    panels=[]
    for side in (-1,1):
        x=side*37
        def strip(y0,y1,z0,z1,colour):
            pts=[(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)]
            panels.append((pts[::side],colour,False))
        for j in range(6):
            z=j*24-64
            lo=z-12 if j else -78
            hi=z+12
            strip(-9.5,-4,lo,hi,STEEL)
            strip(-4,-2,lo,z-10,STEEL)
            strip(-4,-2,z-10,z+10,ICE if j<lights else DARK)
            strip(-4,-2,z+10,hi,STEEL)
            strip(-2,1.5,lo,hi,STEEL)
            edges=[lo,z-7,z-3,z-2,z+2,z+3,z+7,hi]
            for k,(a,b) in enumerate(zip(edges,edges[1:])):
                strip(1.5,4.5,a,b,STEEL if k%2==0 else GOLD if j<lights else INK)
            strip(4.5,9.5,lo,hi,STEEL)
    return panels


def hull_parts(lights):
    yield box(0,0,0,42,17,152,DARK)
    yield gem(0,0,32,34,15,88,STEEL,8)
    yield box(0,17,-12,15,24,21,STEEL)
    yield box(0,28,-12,30,6,18,BONE)
    yield box(0,32,-12,3,19,4,DARK)
    yield box(0,29,-2,24,2,2,RED if lights else INK)
    for side in (-1,1):
        yield box(side*29,0,-5,16,19,146,STEEL)
        for j in range(6):
            z=j*24-64
            yield box(side*23,9,z,17,7,19,DARK if j%2 else STEEL)
            yield box(side*24,14,z,10,2,12,RED if j<lights else DARK)
        for x in (10,29):
            yield box(side*x,0,-79,16,16,10,INK)
            yield gem(side*x,0,-85,7,7,3,ICE if lights else (94,50,36),8)



@lru_cache(None)
def bird(opened):
    m=gem(0,0,0,17,18,14,DARK,8)+gem(0,9,5,14,9,15,STEEL,8)
    m+=gem(0,16,12,10,10,10,BONE,7)
    m+=gem(0,13,23,6,6,10,GOLD,5)+gem(0,9,29,3,6,3,GOLD)
    for side in (-1,1):
        m+=gem(side*6,18,19,5,4,4,INK)
        m+=gem(side*6,18,22,3,2,2,GOLD if opened else DARK)
        m+=box(side*7,-16,4,4,11,4,STEEL)
        for j in (-1,1):
            m+=gem(side*7+j*2,-21,8,1.7,2,6,GOLD)
    return m


@lru_cache(None)
def wing(side):
    m=box(side*15,0,0,30,5,11,STEEL)
    for j in range(6):
        x=side*(6+j*6)
        m+=flat([(x,2,6),(x+side*9,3,6),(x+side*18,-6,-23-j),(x+side*3,-3,-13)],(BONE,STEEL,DARK)[j%3])
        m+=box(x,3,0,4,2,13,GOLD if j%3==0 else DARK)
    return m


def vulture(add,center,yaw,t,spread=1,eyes=True):
    x,y,z=center
    add(bird(eyes),x,y,z,yaw=yaw)
    for side in (-1,1):
        add(wing(side),x+side*12*math.cos(yaw),y+3,z-side*12*math.sin(yaw),
            yaw=yaw,roll=side*((1-spread)*1.39+.19*math.sin(t*4)))


@lru_cache(None)
def corridor(danger):
    m=[]
    for side in (-1,1):
        m+=box(side*79,30,0,5,86,72,DARK)
        m+=box(side*74,30,-27,6,86,9,STEEL)
        m+=box(0,30+side*42,0,158,5,72,INK)
        m+=box(0,30+side*38,-25,158,4,6,STEEL)
        for y in (3,56):
            m+=box(side*72,y,0,3,3,64,RED if danger else GOLD)
        m+=box(side*48,-8,0,3,2,71,ICE)
        m+=box(side*34,67,0,6,2,51,RED if danger else BONE)
    return m


def route(s,c,w):
    t=w.time
    if not w.mission.section:
        space(s,t*.008,135)
        for j in reversed(range(8)):
            z=c.z+60+(j*68-c.z)%(FAR-60)
            side=(-1)**j
            draw(s,c,hull(),side*(111+13*(j%3)),(-13,63,32)[j%3],z,yaw=.37*side,roll=j*.52+t*.04)
            draw(s,c,scrap(),side*53,10+j*6,z,roll=t+j,yaw=t*.6)
    else:
        danger=w.mission.section==5
        s.fill((79,25,37) if danger else DARK)
        for j in reversed(range(7)):
            z=(int(c.z//72)+j+1)*72
            draw(s,c,corridor(danger),0,0,z)
        if danger:
            for j in range(8):
                z=c.z+60+(j*69-w.z*1.6)%360
                draw(s,c,scrap(),(-1)**j*60,10+j*6,z,roll=t*3+j)
                draw(s,c,gem(0,0,0,11,16,14,RED if j%2 else GOLD),(-1)**j*70,12+j*6,z+5)


def gate(s,c,w,g):
    z,x,role=g
    t=w.time
    if role=="hull":
        for side in (-1,1):
            draw(s,c,box(0,0,0,178,22,56,DARK),0,29+side*51,z+24)
            draw(s,c,box(0,0,0,150,4,32,STEEL),0,29+side*39,z+18)
            for j in range(4):
                draw(s,c,box(0,0,0,8,6,50,STEEL),x+side*23,5+j*16,z+25)
            draw(s,c,box(0,0,0,6,71,58,STEEL),x+side*25,29,z+26)
            draw(s,c,box(0,0,0,35,2,4,RED if int(t*5)%2 else GOLD),x,29+side*34,z)
    if role=="arc":
        for a,b in [(-76,x-21),(x+21,76)]:
            pts=[c.project(a+(b-a)*j/12,29+math.sin(t*36+j*7)*9,z) for j in range(13)]
            D.lines(s,(101,97,255),False,[u[:2] for u in pts],6)
            D.lines(s,WHITE,False,[u[:2] for u in pts],2)
    else:
        gap=21+clamp((z-w.z-10)/9,0,31) if role in ("collapse","door") else 21
        for side in (-1,1):
            edge=x+gap*side
            mid=(edge+side*88)/2
            width=abs(edge-side*88)
            if role=="fan":
                for j in range(4):
                    a=t*3+j*math.pi/2
                    draw(s,c,box(0,0,0,width*.46,7,4,STEEL),mid+width*.23*math.cos(a),29-width*.23*math.sin(a),z,roll=a)
                draw(s,c,gem(0,0,0,7,7,6,RED),mid,29,z)
            else:
                draw(s,c,box(0,0,0,width,85,8,DARK),mid,29,z)
                for y in (1,29,57):
                    draw(s,c,box(0,0,0,width,6,3,STEEL),mid,y,z-5)
                draw(s,c,box(0,0,0,3,75,5,RED),edge,29,z-5)
    for side in (-1,1):
        draw(s,c,box(0,0,0,2,64,2,ICE),x+side*21,29,z-8)
    draw(s,c,ring(ICE,7,1),x,29,z-8)


def route_hud(app):
    w=app.world
    gate=next((g for g in w.mission.gates if g[0]>w.z),None)
    if gate:
        z,x,role=gate
        app.text(("<  " if x<w.x else "")+role.upper()+("  >" if x>=w.x else ""),18,ICE,(240,58))
    if w.mission.section and w.mission.elapsed<2:
        app.text("CHECKPOINT",16,GOLD,(240,102))
    if w.mission.section==5:
        app.text("DETONATION   %05.2f"%max(0,w.mission.timer),22,GOLD,(240,81))
    elif w.z<240:
        app.text("FLY BETWEEN BLUE BEACONS",18,ICE,(240,78))


def arena(s,c,p,e,add,line):
    t=e.clock
    h=e.head
    if e.section==4:
        s.fill(INK)
        terrain.draw(s,c,e.stage,reactor=True)
        for j in range(24):
            a=j*math.tau/24
            x,z=(RADIUS+35)*math.sin(a),(RADIUS+35)*math.cos(a)
            col=RED if j%3==0 else STEEL
            for y in (-30,48,126):
                r=(RADIUS+35) if y==48 else RADIUS-2
                line(s,c,(r*math.sin(a),y,r*math.cos(a)),(r*math.sin(a+.262),y,r*math.cos(a+.262)),col,3)
                line(s,c,(r*math.sin(a),y,r*math.cos(a)),(x,48,z),DARK,5)
            add(box(0,0,0,11,65,6,GOLD if j%3==0 else DARK),x,50,z,yaw=a)
        for j in range(12):
            a=j*math.pi/6
            for sign in (-1,1):
                last=((RADIUS+35)*math.sin(a),50,(RADIUS+35)*math.cos(a))
                for k in range(1,6):
                    r=(RADIUS+35)*math.cos(k*math.pi/10)
                    point=(r*math.sin(a),50+sign*170*math.sin(k*math.pi/10),r*math.cos(a))
                    line(s,c,last,point,STEEL,2)
                    last=point
        add(gem(0,0,0,18,18,18,RED if e.core.radius else ICE,9),0,50,0,yaw=t,roll=t*.5)
    else:
        space(s,p.heading,round(c.h/2+c.focal*math.tan(p.pitch)))
        terrain.draw(s,c,e.stage)
        for j in range(9):
            a=j*math.tau/9
            add(hull(1),(RADIUS+75)*math.sin(a),j*17-45,(RADIUS+75)*math.cos(a),yaw=a+.6,roll=j*.75,scale=1.4)
        if e.section==1:
            add(hull(),PERCH[0],PERCH[1]-37,PERCH[2])
            vulture(add,pos(h),e.yaw,t)
            if e.mode=="SALVAGING":
                for side in (-1,1):
                    f=(e.armor-t)/2
                    add(scrap(),h.x+120*side*f,h.y,h.z,roll=t*4,scale=2)
            if e.plating:
                add(box(0,0,0,32,7,20,STEEL),h.x,h.y,h.z,yaw=e.yaw)
            if e.mode=="REPAIR":
                line(s,c,PERCH,pos(h),ICE,4)
        else:
            add(hull(6),0,-33,0,scale=2.9)
    for u in e.parts:
        if u.dead:
            continue
        if u.role=="ring":
            a=t*(.78 if not u.index else -1.1)
            add(ring(GOLD if u.radius else STEEL,57 if not u.index else 37,4,32),0,50,0,pitch=-.9,roll=-a)
        if u.role=="gun":
            add(box(0,0,0,16,10,17,STEEL),u.x,u.y-7,u.z)
            add(box(0,0,0,5,5,25,DARK),u.x,u.y,u.z-10)
        if u.role=="generator":
            add(box(0,0,0,18,58,18,DARK),u.x,8,u.z)
            add(ring(ICE,12,3),*pos(u),yaw=t)
        if u.radius:
            add(gem(0,0,0,8,8,8,WHITE if u.flash else GOLD if u.role=="gun" else RED),*pos(u),yaw=t*2)


def hud(s,c,p,e,label,blip):
    label(NAMES[e.section],228,10,GOLD)
    s.fill(DARK,(302,6,102,7))
    s.fill(RED,(303,7,round(100*e.remaining/e.total),5))
    live=[u for u in e.parts if not u.dead and u.radius]
    if not live:
        return
    for u in live:
        blip(pos(u),GOLD if u.role=="gun" else RED,3)
    target=min(live,key=lambda u:abs(aim(p,pos(u))[1]))
    d,a,b=aim(p,pos(target))
    pt=c.project(*pos(target))
    if not pt or not ((130 if c.split else 10)<pt[0]<(350 if c.split else 470) and 18<pt[1]<c.h):
        label(">>" if a>0 else "<<",462 if a>0 else 18,clamp(c.h/2-b*80,31,c.h-12),GOLD,22)
    hint={"HUNT":"BREAK BOTH WING GENERATORS","REPAIR":"REPAIRING   /   HIT THE WINGS",
          "CHEST":"FIRE INTO THE CHEST","SALVAGING":"ARMOR INCOMING","ARMORED":"BREAK THE SALVAGED PLATES"}[e.mode]
    if e.section==2:
        hint="GUNS %d    SHIELDS %d"%(sum(u.role=="gun" for u in live),sum(u.role=="generator" for u in live))
    if e.section==4:
        hint="DESTROY THE CORE" if e.core.radius else "HIT THE RED RING LOCK"
    label(hint,240,31,ICE)
    if e.clock<2:
        label("CHECKPOINT",240,c.h-11,GOLD)


def cinema(app):
    w=app.world
    s=app.screen
    n=w.mission.section+1
    t=w.mission.scene
    f=min(1,t/SCENES[n])
    c=Camera()
    c.x,c.y,c.z=0,14,-145
    space(s,f*.15,135)
    def add(model,x,y,z,**kw):
        draw(s,c,model,x,y,z,**kw)
    def blast(x,y,z,size):
        for j in range(8):
            a=j*2.4
            age=(t*.94+j*.19)%.7
            reach=size*.48 if j else 0
            fireball.draw(s,c,(x+math.cos(a)*reach,y+math.sin(a)*reach,z-j,age,size/27))
    title=("","UNIDENTIFIED WRECK","DREADNOUGHT ONLINE","HANGAR BREACHED","REACTOR CHAMBER","CORE CRITICAL","CLEAR OF THE BLAST")[n]
    if n==1:
        c.z=-146+f*64
        add(hull(),-67,-33,95,yaw=1.2,roll=.47)
        add(hull(),67,28,123,yaw=-.7,roll=1)
        vulture(add,(0,7,15),math.pi+.28*(1-f),t,clamp((f-.39)*2.3,0,1),f>.26)
        if f>.5:
            title="THE GRAVEKEEPER"
    elif n==2:
        c.z=-110-136*f
        power=int(clamp((f-.48)*15,0,6))
        angle=1.2+.48*f
        add(hull(power),0,0,60,yaw=angle,scale=1.55)
        for j in range(power):
            z=(j*24-64)*1.55
            for k in range(4):
                pt=c.project(58*math.cos(angle)+(z+k*6)*math.sin(angle),5,
                             60+(z+k*6)*math.cos(angle)-58*math.sin(angle))
                if pt:
                    D.circle(s,GOLD,pt[:2],2)
        if t<2:
            add(bird(True),-51+31*t,54-24*t,15,yaw=t*4,roll=t*6)
        elif t<4.4:
            blast(8,7,12,32*math.sin((t-2)*math.pi/2.4))
        lines=(("baxter","That was close. Everybody okay?"),("penguin","Uh... Lucy?"),
               ("lucy","What?"),("ollie","That whole ship just turned on."))
        if 2.4<t<9.4:
            who,msg=lines[min(3,int((t-2.4)/1.75))]
            app.panel((36,182,408,60),226)
            s.blit(pg.transform.scale(app.faces[who][int(t*8)%2],(52,52)),(40,186))
            app.text(who.upper(),18,GOLD,(103,198),"midleft")
            app.text(msg,22,WHITE,(103,220),"midleft")
        if t<5:
            title="GRAVEKEEPER DOWN"
    elif n in (3,5):
        c.z=-215+155*f
        add(hull(6),0,-5,94,yaw=math.pi/2,scale=2.3)
        add(box(0,0,0,92,51,4,INK),0,8,0)
        for side in (-1,1):
            x=side*(22+45*min(1,f*2))
            add(box(0,0,0,44,51,4,STEEL),x,8,-4)
            for j in range(4):
                add(box(0,0,0,38,7,3,DARK),x,-10+j*12,-7)
                add(box(0,0,0,20,2,3,GOLD),x,-10+j*12,-9)
            add(box(0,0,0,3,50,4,ICE),x-side*21,8,-8)
        if n==5:
            blast(0,5,10,15+f*37)
        for j,p in enumerate(w.players):
            add(app.ships[p.who],j*23-10,-7+10*f,-85+78*f,roll=.23*math.sin(t*2))
    elif n==4:
        s.fill(INK)
        c.z=-216+f*90
        add(gem(0,0,0,19,19,19,ICE),0,14,0,yaw=t)
        for j in range(3):
            add(ring(GOLD,34+j*13,4,32),0,14,0,pitch=.6+j,yaw=t*(j+1)*.4)
    else:
        c.z=-235
        add(hull(6),0,0,68,yaw=1.35,roll=.12*t,scale=1.7)
        for j in range(7):
            if t>j*.45:
                blast((j-3)*32,12*math.sin(j*17),-j*6,min(82,9+(t-j*.45)*25))
        for j,who in enumerate([p.who for p in w.players]+list(w.wingmen)):
            add(app.ships[who],(j-1.5)*26,5+12*math.sin(j*3+t),-35-f*151+j*12,yaw=math.pi,roll=.22*math.sin(t+j))
    s.fill(INK,(0,0,480,23))
    s.fill(INK,(0,246,480,24))
    app.text(title,22,GOLD,(240,12))
    app.text("THE BONEYARD    /    "+(NAMES[n] if n<6 else "MISSION COMPLETE"),16,ICE,(240,258))
