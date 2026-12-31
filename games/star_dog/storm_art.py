"""Low-poly maritime skies, spray, ships and the Admiral."""
import math, random
from functools import lru_cache
import pygame as pg
import terrain
from view import FAR
from view import box,gem,flat,ring,mix,Camera,draw_model as draw,ship
from catharsis import RADIUS,pos,aim,clamp
from tempest import NAMES,DURATION
import flight_art
from twilight import oval

D=pg.draw
INK=(12,19,42)
STEEL=(97,130,157)
DECK=(41,63,90)
ICE=(97,240,248)
FOAM=(202,244,255)
GOLD=(255,209,56)
ORANGE=(255,112,19)
RED=(255,58,70)
WHITE=(255,252,235)


@lru_cache(None)
def bank(storm):
    s=pg.Surface((960,240))
    rng=random.Random(16)
    for y in range(240):
        s.fill(mix(INK if storm else (48,97,186),(136,181,199) if storm else (255,206,153),y/240),(0,y,960,1))
    if not storm:
        D.circle(s,WHITE,(302,177),42)
    for j in range(78):
        x=rng.randrange(960)
        y=rng.randrange(148,235) if storm else rng.randrange(204,248)
        r=rng.randrange(23,77)
        for dx in (-960,0,960):
            for k,col in enumerate(((81,104,141),(47,59,94),(30,42,72)) if storm else ((255,235,188),(199,207,234),(129,156,202))):
                D.ellipse(s,col,(x+dx-r,y-r//2+6*k,2*r,r))
    return s


def ocean(s,yaw,h,t,storm=False):
    height=s.get_height()
    s.fill(INK if storm else (48,97,186))
    shift=int(yaw*960/math.tau+t*5)%960
    for x in (-shift,960-shift):
        s.blit(bank(storm),(x,h-240))
    if h>=height:
        return
    s.fill((10,47,77),(0,max(0,h),480,height))
    # Staggered perspective strips, ordered back to front.
    for j in range(12):
        f=(j+(t*1.4)%1)/12
        y=h+int(f*f*max(170,height-h+25))
        if y< -22 or y>height+19:
            continue
        w=34+int(82*f)
        row=j-int(t*1.4)
        x0=-w+int((-yaw*88+t*18+row*67)%w)
        for x in range(x0,480,w):
            crest=y-(2+f*9)*(1+.65*math.sin(x*.03+t*2+row))
            a=(x,y)
            b=(x+w*.57,crest)
            c=(x+w,y)
            d=(x+w*.47,y+4+f*15)
            col=(28,101,133) if (x//w+j)%2 else (26,77,115)
            D.polygon(s,col,[a,b,d])
            D.polygon(s,(15,61,94),[b,c,d])
            if (j+x//w)%3==0:
                D.line(s,FOAM if f>.55 else STEEL,b,(b[0]+w*.24,crest+2),1+int(f*2))


def rain(s,t):
    drift=6+int(9*math.sin(t*.76))
    for j in range(90):
        x=(j*173-t*drift*21)%495-10
        y=(j*j*73+t*(211+j%4*42))%s.get_height()
        D.line(s,STEEL if j%4 else FOAM,(x,y),(x-drift,y+9))
    if t%7<.14:
        s.fill((62,65,80),special_flags=pg.BLEND_RGB_ADD)
        D.lines(s,WHITE,False,[(347,0),(308,57),(324,54),(280,124)],3)


@lru_cache(None)
def hull():
    m=box(0,4,0,69,11,155,DECK)+box(0,11,0,77,3,166,STEEL)
    m+=box(19,23,31,14,22,18,DECK)+box(19,33,31,21,5,20,STEEL)
    for side in (-1,1):
        m+=box(side*36,13,0,2,1,161,GOLD)
        m+=box(side*35,2,0,2,3,144,RED)
        for j in range(7):
            m+=box(side*32,14,j*22-66,3,2,6,FOAM)
    return m


@lru_cache(None)
def turret():
    return box(0,0,0,12,9,12,DECK)+box(0,3,0,11,4,11,STEEL)+sum(
        (box(i*3,3,7,2,2,16,INK) for i in (-1,1)),[])


def destroyer(s,c,x,z,t,age):
    y=4+math.sin(t*2+z)*1.7-age*9
    draw(s,c,hull(),x,y-6,z,yaw=.6,roll=age*.24,scale=.56)
    if not age:
        draw(s,c,turret(),x,y+5,z,yaw=math.pi)
    else:
        draw(s,c,gem(0,0,0,9,14,10,ORANGE),x,y+7,z,roll=t*4)


@lru_cache(None)
def submarine():
    return gem(0,0,0,68,15,19,DECK,10)+box(0,14,0,15,15,9,STEEL)+box(3,25,0,2,12,2,INK)+box(3,30,0,7,3,3,RED)


def route(app,queue):
    w,s,c=app.world,app.screen,app.cam
    m=w.mission
    for shot in w.foe_shots:
        end=c.project(shot.x,shot.y,shot.z)
        tail=c.project(shot.x-shot.vx*.14,shot.y-shot.vy*.14,shot.z-shot.vz*.14)
        if end and tail:
            D.line(s,ORANGE,tail[:2],end[:2],3)
            D.line(s,WHITE,tail[:2],end[:2])
    for x,z,start in m.sinking:
        if w.time-start<1.9:
            queue.append((z,lambda x=x,z=z,start=start:destroyer(s,c,x,z,w.time,w.time-start)))
    if 1900<w.z<2650:
        # A shadow glides under the chop.
        draw(s,c,gem(0,0,0,24,2,68,(11,42,63)),(w.z-2250)*.34,0,w.z+132,yaw=1.25)
    for z,x in m.subs:
        if 10<z-c.z<FAR:
            queue.append((z,lambda z=z,x=x:draw(s,c,submarine(),x,-2,z,scale=.48)))
    for z,x in m.spouts:
        if 10<z-c.z<FAR:
            def funnel(z=z,x=x):
                for j in range(13):
                    r=6+j*1.8
                    draw(s,c,gem(0,0,0,r,8,r,STEEL if j%2 else FOAM),x+math.sin(j*.36+w.time*4)*5,j*8,z,yaw=w.time*5+j)
            queue.append((z,funnel))
    for z in m.bridges:
        if 10<z-c.z<FAR:
            def bridge(z=z):
                draw(s,c,box(0,0,0,180,10,15,DECK),0,40,z)
                for side in (-1,1):
                    draw(s,c,box(0,0,0,24,60,21,STEEL),side*61,21,z)
                    draw(s,c,box(0,0,0,3,36,4,ICE),side*48,17,z-11)
                draw(s,c,box(0,0,0,98,2,3,RED),0,35,z-9)
            queue.append((z,bridge))
    for p in w.players:
        if p.y<11 and p.lives:
            for side in (-1,1):
                for j in range(6):
                    u=c.project(p.x+side*(5+j*1.2),2+3*math.sin(j+w.time*9),p.z-j*3)
                    if u:D.circle(s,FOAM,u[:2],j+1)


@lru_cache(None)
def duck(jaw):
    m=oval(0,0,0,31,23,34,GOLD)+oval(0,21,10,22,23,22,GOLD)
    m+=gem(0,12,28,14,3+jaw,6,INK)
    m+=gem(0,15+jaw,29,15,4,13,ORANGE)+gem(0,10-jaw,29,15,4,13,ORANGE)
    m+=box(0,41,10,28,6,24,INK)+box(0,45,10,34,6,26,WHITE)+box(0,42,23,8,6,2,GOLD)
    m+=box(0,-1,-35,7,7,9,STEEL)
    for side in (-1,1):
        m+=gem(side*10,25,27,6,6,5,INK)+gem(side*10,25,31,4,4,2,RED)
        m+=box(side*26,0,-4,12,15,18,DECK)
        for j in range(3):
            m+=flat([(side*28,6-j*4,9),(side*(57-j*6),10-j*6,-15),(side*28,-2-j*5,-22)],(ICE,STEEL,FOAM)[j])
    return m


def arena(s,c,p,e,add,line):
    t=e.clock
    h=e.head
    ocean(s,p.heading,round(c.h/2+c.focal*math.tan(p.pitch)),t)
    terrain.draw(s,c,e.stage)
    if p.y<14 and p.speed>35:
        for j in range(16):
            side=(-1)**j
            a=side*(7+j*.57)
            b=-j*1.23
            u=c.project(p.x+a*math.cos(p.heading)+b*math.sin(p.heading),3+3*math.sin(j+t*16),
                        p.z-a*math.sin(p.heading)+b*math.cos(p.heading))
            if u:D.circle(s,FOAM,u[:2],1+j//4)
    for j in range(18):
        a=j*math.tau/18+t*.037
        add(gem(0,0,0,105,51,89,STEEL if j%2 else DECK),(RADIUS+120)*math.sin(a),10,(RADIUS+120)*math.cos(a))
    if e.section==1:
        add(hull(),*pos(h))
        for u in e.parts:
            if u.dead:continue
            if u.role=="runway":
                add(box(0,0,0,21,1,143,INK),*pos(u))
                for j in range(-3,4):
                    add(box(0,0,0,2,1,10,WHITE),u.x,u.y+1,u.z+j*19)
            if u.role=="radar":
                add(gem(0,0,0,12,8,3,FOAM),*pos(u),yaw=t*2)
            if u.role=="gun":
                add(turret(),*pos(u),yaw=math.atan2(p.x-u.x,p.z-u.z))
            if u.role=="battery":
                add(box(0,0,0,10,13,17,RED),*pos(u))
            if u.role=="fighter":
                add(interceptor(),*pos(u),yaw=math.pi-(t-u.born)*.7,scale=1.3)
    elif e.section==2:
        if e.depth>.4:
            add(submarine(),*pos(h))
        else:
            add(gem(0,0,0,50,1,15,(14,44,67)),h.x,1,h.z)
        for j in range(12):
            add(gem(0,0,0,2,2,2,FOAM,4),h.x+33*math.sin(j*4+t),2+5*(j/12+t)%5,h.z+14*math.cos(j))
    else:
        add(duck(round(e.jaw*7)),*pos(h),yaw=e.facing)
        add(box(0,0,0,37,4,3,STEEL),h.x-41*math.sin(e.facing),h.y,h.z-41*math.cos(e.facing),yaw=e.facing,roll=t*12)
        if e.beam and e.parts:
            a=pos(e.parts[0])
            b=tuple(2*y-x for x,y in zip(a,e.beam))
            line(s,c,a,b,RED,12 if t%5>=4.12 else 1)
            if t%5>=4.12:line(s,c,a,b,WHITE,5)
    for u in e.parts:
        if u.radius and not u.dead and u.role!="fighter":
            add(gem(0,0,0,6,6,6,WHITE if u.flash else ICE if u.role=="squeaker" else RED),*pos(u),yaw=t)


@lru_cache(None)
def interceptor():
    return ship(RED,INK)


def hud(s,c,p,e,label,blip):
    label(NAMES[e.section],228,10,GOLD)
    s.fill(DECK,(297,7,106,5))
    s.fill(RED,(297,7,int(106*e.remaining/e.total),5))
    targets=[u for u in e.parts if not u.dead and u.radius]
    for u in targets:
        blip(pos(u),RED,3)
    destination=pos(e.head)
    if e.section==1:
        if not targets:return
        target=min(targets,key=lambda u:sum(abs(v) for v in aim(p,pos(u))[1:]))
        destination=pos(target)
        hint={"gun":"AA TURRET","battery":"MISSILE BAY","runway":"RUNWAY  /  STOP LAUNCHES","radar":"RADAR  /  BREAK LOCK","fighter":"INTERCEPTOR"}[target.role]
    elif e.section==2:
        hint="HATCHES EXPOSED" if targets else "SONAR   /   WATCH FOR BUBBLES"
        r=int(30*(1-e.ping/1.45))
        center=(159,c.h-81) if c.split else (39,c.h-41)
        x,y=center
        D.circle(s,(10,65,76),center,31,2)
        D.circle(s,(35,100,101),center,16,1)
        D.line(s,(35,100,101),(x-30,y),(x+30,y))
        D.circle(s,ICE,center,max(1,r),1)
        D.polygon(s,WHITE,[(x,y-4),(x-3,y+3),(x+3,y+3)])
        if e.echo and e.ping>.57:
            blip(e.echo,ICE,4)
        if not targets:
            destination=e.echo if e.ping>.57 else None
    else:
        hint="ROLL!" if e.beam else "HIT THE SQUEAKER" if targets else "WAIT FOR THE BEAK"
    label(hint,240,31,GOLD)
    if e.clock<2:label("CHECKPOINT",240,c.h-11,ICE)
    if destination:
        d,a,b=aim(p,destination)
        u=c.project(*destination)
        if not u or not ((130 if c.split else 10)<u[0]<(350 if c.split else 470) and 18<u[1]<c.h):
            label(">>" if a>0 else "<<",462 if a>0 else 18,clamp(c.h/2-b*80,34,c.h-15),GOLD,22)


def admiral(s):
    D.rect(s,INK,(12,175,76,75))
    D.rect(s,GOLD,(12,175,76,75),2)
    D.ellipse(s,WHITE,(27,191,45,47))
    D.polygon(s,ORANGE,[(28,224),(51,218),(79,226),(64,237),(37,235)])
    D.line(s,INK,(32,229),(74,228),2)
    D.line(s,INK,(53,221),(58,230),2)
    D.circle(s,INK,(57,212),4)
    D.circle(s,INK,(39,211),9)
    D.line(s,INK,(27,219),(64,194),3)
    D.ellipse(s,WHITE,(19,178,59,21))
    D.rect(s,INK,(25,191,52,8))
    D.circle(s,GOLD,(50,191),5)


def wake(s,t):
    # Reuse Lucy's title-screen sprite, scaled in whole pixels.
    s.fill((46,31,60))
    for j in range(12):
        s.fill((88,54,64),(0,115+j*14,480,12))
    D.rect(s,(25,23,52),(287,14,116,90))
    D.circle(s,(255,231,174),(359,47),19)
    for j in range(20):
        D.circle(s,WHITE,(293+j*31%100,22+j*13%74),1)
    D.line(s,(97,58,63),(342,14),(342,104),6)
    D.line(s,(97,58,63),(287,59),(403,59),6)
    bed=pg.Surface((150,270),pg.SRCALPHA)
    flight_art.sleeping(bed,t)
    if t>8.25:
        bed.fill((0,0,0,0),(120,165,30,64))
        D.ellipse(bed,WHITE,(51,224,11,7))
        D.circle(bed,INK,(59,227),3)
        D.circle(bed,WHITE,(60,226),1)
    s.blit(pg.transform.scale(bed.subsurface((10,172,140,90)),(420,270)),(49,-3))
    press=clamp(1-abs(t-8.1)*3,0,1)
    x,y=93,216
    D.ellipse(s,GOLD,(x-32,y-34+press*12,65,36-press*12))
    D.circle(s,GOLD,(x-17,y-39+press*11),18)
    D.circle(s,INK,(x-22,y-43+press*11),4)
    D.ellipse(s,ORANGE,(x-47,y-37+press*11,23,9))
    D.ellipse(s,(253,221,156),(91,151+press*25,76,26))
    for j in range(3):
        D.line(s,(194,132,78),(101+8*j,171+press*25),(101+8*j,176+press*25),2)


def cinema(app):
    w=app.world
    m=w.mission
    s=app.screen
    n,t=m.section,m.scene
    f=min(1,t/DURATION[n])
    c=Camera()
    c.x,c.y,c.z=0,42,-185
    ocean(s,0,132,t,n==0 and t>3)
    if n==0:
        if t<3:
            import cloud_art
            cloud_art.backdrop(s,.03*t,148-int(22*t))
        else:
            rain(s,t)
        draw(s,c,app.ships[w.who],0,24-16*math.sin(f*math.pi),-99+f*76,roll=.35*math.sin(t),pitch=-.3,scale=2)
        if abs(t-3)<.55:
            s.fill((int(230*(1-abs(t-3)/.55)),)*3,special_flags=pg.BLEND_RGB_ADD)
        msg="TEMPEST    /    INTO THE STORM" if t<2 else "MAYDAY!   HOSTILE FLEET BELOW!"
    elif n==1:
        for j in range(12):
            a=j*.26+t*.21
            draw(s,c,gem(0,0,0,105,93,77,STEEL if j%2 else DECK),330*math.cos(a),45,178+90*math.sin(a))
        c.z=-320+f*152
        draw(s,c,hull(),0,5,0,yaw=1.15)
        draw(s,c,turret(),-40,23,-4,yaw=math.pi)
        admiral(s)
        msg="ADMIRAL QUACKERS   /   YOU SHALL NOT PASS!"
    elif n==2:
        if t<3:
            draw(s,c,hull(),0,6-17*t,0,yaw=1.25,roll=t*.35)
            msg="BAXTER   /   THAT'S IT! SHE'S GOING DOWN!"
        else:
            draw(s,c,submarine(),0,2+14*math.sin(t-3),0,yaw=.28)
            admiral(s)
            msg="YOU FOOLS!  DUCKS FLOAT!"
    elif n==3:
        if t<2:
            draw(s,c,submarine(),0,3,0)
        if t>1:
            draw(s,c,duck(3),0,28+17*math.sin(f*math.pi),0,yaw=math.pi+.65*math.sin(t),roll=.13*math.sin(t*5))
        if t<3:
            for j in range(10):
                draw(s,c,gem(0,0,0,11,14,12,GOLD if j%2 else RED),t*32*math.cos(j*4),t*26*math.sin(j*4),-30)
        msg="ESCAPE CRAFT DETECTED" if t<2 else "LUCY   /   THAT'S MY DUCK!"
    elif t<5:
        for j,col in enumerate((RED,ORANGE,GOLD,(83,237,167),ICE,(167,103,252))):
            D.arc(s,col,(82+j*4,34+j*4,316-j*8,222-j*8),0,math.pi,5)
        for j,who in enumerate([p.who for p in w.players]+list(w.wingmen)):
            draw(s,c,app.ships[who],(j-1.5)*31,31+8*math.sin(j+t),-89+t*23+j*9,roll=.25*math.sin(t+j))
        msg="STORM BREAK    /    SKY CLEAR"
    else:
        wake(s,t)
        msg="SQUEAK!" if 8.1<t<9 else ""
    s.fill(INK,(0,0,480,18))
    s.fill(INK,(0,251,480,19))
    app.text(msg,18,GOLD,(240,260))
    if n==4 and t>9:
        s.fill((int(255*min(1,t-9)),)*3,special_flags=pg.BLEND_RGB_SUB)
