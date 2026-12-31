"""Campaign finale art, using the same meshes and projection as normal flight."""
import math,random,fireball
from functools import lru_cache
import pygame as pg
import view, yard_art, court_art as court, cloud_art, twilight, dream_mesh
import edge, somnia, dreams, dream_art, sortie_art
from catharsis import pos,clamp

D=pg.draw
INK=(17,9,42)
PINK=(255,57,164)
GOLD=(255,197,65)
ICE=(86,244,255)
WHITE=(255,246,230)
VIOLET=(122,48,179)
draw=view.draw_model


@lru_cache(None)
def sky(red):
    s=yard_art.sky().copy()
    w,h=s.get_size()
    rng=random.Random(91)
    for i in range(380):
        x=rng.randrange(w)
        y=int(104+58*math.sin(4*math.pi*x/w)+rng.gauss(0,22))
        r=rng.randrange(6,34)
        col=view.mix(INK,(215,30,79) if red else (128,49,191),rng.uniform(.08,.36))
        for off in (-w,0,w):D.circle(s,col,(x+off,y),r)
    for j in range(520):
        x,y=(137*j+j*j*17)%w,(j*83+j*j*11)%h
        s.fill((ICE,WHITE,PINK)[j%3],(x,y,1+j%2,1))
    for x,y,r in [(102,115,52),(340,84,24)]:
        D.circle(s,GOLD if red else PINK,(x,y),r)
        D.circle(s,INK,(x+7,y-6),r-2)
        for j in range(6):
            D.line(s,INK,(x-r,y+j*7),(x+r,y+j*7-12),2)
    return s


def void(s,yaw,red=False):
    bg=sky(red)
    x=-int(yaw*bg.get_width()/math.tau)%bg.get_width()
    s.fill(INK)
    for offset in (x-bg.get_width(),x):s.blit(bg,(offset,0))


@lru_cache(None)
def guard(k):
    m=view.ship((45,36,57),GOLD)
    for sign in (-1,1):
        m+=view.box(sign*5,0,-2,1,1,7,GOLD)
        m+=view.gem(sign*4,1,-4,1,2+k%2,2,cloud_art.PAINT[k])
    return m


@lru_cache(None)
def emperor(form,expression):
    m=court.cat(expression,form==0,False,form>0)
    if form==0:
        for side in (-1,1):
            m+=view.gem(18*side,0,2,10,7,11,GOLD)
            m+=view.gem(18*side,1,-8,3,3,2,PINK)
            m+=view.flat([(side*12,8,7),(side*35,-25,16),(0,-19,11)],(165,17,57))
    elif form==1:
        m+=view.gem(0,-7,17,15,12,23,court.ORANGE)
    else:
        m=[(pts,(c if c in (court.GOLD,court.ICE) else
                (117,52,199) if c==court.RUST else (46,24,87) if c==court.ORANGE else (209,111,255)),double)
           for pts,c,double in m]
        for side in (-1,1):
            for j in range(5):
                m+=view.gem(side*(13+j),9-j*3,-10,1,3,2,PINK)

    return m


@lru_cache(None)
def somnia_fragment(i):
    # Broken snowfields, lava, grass and pieces of the bedroom.
    color=(WHITE,(251,85,39),(38,194,123),ICE,VIOLET,GOLD)[i]
    m=view.gem(0,0,0,41,15,32,color)
    if i in (0,1):m+=dream_mesh.crag(i==0)
    elif i==2:m+=view.tree(42)
    elif i==3:
        m+=view.box(0,12,0,49,8,64,(186,74,98))
        m+=view.box(0,18,20,35,6,19,WHITE)
    else:m+=court.tower(i%3)
    return m


# Wall stone and luminous trim for each hall.
HUES=(((38,52,111),ICE),((65,35,57),(255,115,42)),((35,54,67),GOLD),
      ((93,32,96),(255,137,225)),((46,28,99),(163,135,255)),((16,66,82),(58,255,176)),((89,20,56),GOLD))


def fleet(s,c,w):
    # Red Collar makes a strafing pass between the two capital ship columns.
    t=w.time
    for i in range(6):
        side=(-1)**i
        draw(s,c,sortie_art.cruiser(),side*(83+42*(i//2)),92+22*math.sin(i+t*.3),
             w.z+370-16*i,yaw=side*.68,roll=side*.24,scale=1.2)
    for j in range(4):
        f=(t*.19-j*.032)%1
        side=(-1)**(j//2)
        x=side*(165-330*f)
        y=65+13*math.sin(5*f+j)
        z=w.z+125+32*j
        draw(s,c,guard(j),x,y,z,yaw=-side*1.75,roll=side*.6,scale=1.35)
        if .25<f<.72:
            a=(t*3+j*.28)%1
            def point(u):
                return c.project(x+(-side*142-x)*u,y+(28-y)*u,z+90*u)
            p,q=point(a),point(a+.15)
            if p and q:view.effect(c,z-c.z,lambda p=p,q=q:D.line(s,ICE,p[:2],q[:2],2))
    for z,kind,x,y in w.mission.gates:
        if kind!="guns" or not -70<z-w.z<view.FAR:continue
        side=1 if x>0 else -1
        draw(s,c,view.box(0,0,0,98,12,18,(57,69,105)),x+side*58,y,z)
        draw(s,c,view.box(0,0,0,94,2,2,PINK),x+side*58,y,z-10)
        draw(s,c,yard_art.hull(5),x+side*116,y,z,yaw=side*.1,scale=1.45)


def descent(s,c,w):
    f=w.z/w.boss_at
    # The limb climbs past the ship and dissolves into bands of cloud.
    horizon=round(236-203*min(1,f*2.25))
    for x in range(0,480,4):
        y=horizon+int((x-240)**2/1500)
        s.fill((94,22,86),(x,y,4,270))
        s.fill((224,44,109),(x,y,4,10))
        s.fill((255,158,95),(x,y,4,2))
    for j in range(24):
        x=int((j*157+w.time*(6+j%7))%660)-90
        y=horizon+14+(j*47)%155
        D.ellipse(s,(132,35,98) if j%2 else (168,43,106),(x-60,y,128,9+j%12))
    if f>.5:
        for i in range(27):
            x=i*19
            h=int((f-.5)*2*(70+(i*59)%102))
            s.fill(INK,(x,230-h,17,105+h))
            D.polygon(s,INK,[(x,230-h),(x+8,216-h),(x+17,230-h)])
            for j in range(h//14):s.fill(GOLD,(x+5,236-h+j*14,3,5))
    for j in range(19):
        u=(w.time*.87+j*.378)%1
        x=240+(-1)**j*(30+u*224)
        y=128+(j*47%230-115)*u
        D.line(s,GOLD if j%3 else WHITE,(x,y),(x+(-1)**j*16*u,y+(y-128)*.08))


def ornament(s,c,room,x,z,t):
    side=1 if x>0 else -1
    if room==0:
        draw(s,c,view.gem(0,0,0,6,32,16,ICE),x,31,z,yaw=t*.5)
    elif room==1:
        draw(s,c,view.ring(GOLD,21,4),x,32,z,yaw=1.57,roll=t)
        for j in range(3):
            draw(s,c,view.box(0,0,0,4,52,3,GOLD),x,32,z,yaw=1.57,roll=t+j*math.pi/3)
    elif room==2:
        for j in range(3):draw(s,c,view.box(0,0,0,10,7,26,GOLD),x,5+j*9,z)
        draw(s,c,view.bone(),x,43,z,roll=t,scale=1.4)
    elif room==3:draw(s,c,court.yarn(),x,32+14*math.sin(t+z),z,roll=t,scale=1.4)
    elif room==4:
        draw(s,c,view.box(0,0,0,2,25,2,GOLD),x,58,z)
        draw(s,c,view.gem(0,0,0,10,15,10,GOLD),x,38,z,roll=.4*math.sin(t*3))
        draw(s,c,view.ring(GOLD,11,3),x,28,z,pitch=1.57)
    elif room==5:draw(s,c,court.fish(),x,29+16*math.sin(t+z),z,roll=.4,scale=1.7)
    else:draw(s,c,court.cat("normal",True,True),x,19,z,yaw=-side*1.2,scale=.52)


def route(app):
    s,c,w=app.screen,app.cam,app.world
    n,t=w.mission.section,w.time
    void(s,t*.08,n==5)
    if n not in edge.ROUTES:return
    beat=w.mission.beat(w.z)
    if n==0:
        memory=edge.MEMORIES[beat][1]
        if memory:dream_art.landscape(s,c,memory,t)
        span=w.boss_at/len(edge.MEMORIES)
        d=span-w.z%span
        if d<view.FAR:
            for j in range(3):
                draw(s,c,view.ring((PINK,ICE,WHITE)[j],82+j*5,2,12),0,30,w.z+d+j*8,roll=t+j*.2)
    elif n==2:fleet(s,c,w)
    elif n==5:descent(s,c,w)
    if n==4:
        for j in range(4 if w.z>w.boss_at-2200 else 2):
            cycle=t*.96+j*.37
            u=cycle%1
            if u<.7:
                fireball.draw(s,c,[(1 if (j+int(cycle))%2 else -1)*62,
                                   14+(j*17)%42,w.z+165-u*115,u,1.8])
    if n==5 and int(t*2)%13==0:
        for j in range(3):
            D.lines(s,WHITE,False,[(140*j+40,0),(140*j+23,55),(140*j+49,52),(140*j+11,134)],2)
    if w.mission.vault_until>w.z:
        for j in range(12):
            a=j*math.pi/6+t
            draw(s,c,view.gem(0,0,0,4,9,4,GOLD),54*math.cos(a),28+27*math.sin(a),w.z+65,yaw=t)
    base=int(w.z//110)
    for i in range(base,base+5):
        z=110*i+55
        side=(-1)**i
        if n==0:
            if i%3==0:
                draw(s,c,somnia_fragment(beat),side*96,48,z,yaw=t*.24,roll=.28)
        elif n==2:
            draw(s,c,sortie_art.cruiser(),side*155,72+18*math.sin(i),z,yaw=.35*side,scale=1.6)
        elif n==5:
            if beat>=2:
                draw(s,c,court.tower(i%3),side*98,-16,z)
                draw(s,c,court.cat("normal",True,True),-side*109,12,z,yaw=-side*.62,scale=1.5)
                draw(s,c,view.box(0,0,0,172,2,110,(200,20,92)),0,-8,z)
                for j in range(6):
                    x=63*math.sin(i*39+j*14)
                    draw(s,c,view.box(0,0,0,2,1,25+12*math.sin(t+j),PINK if j%2 else GOLD),
                         x,-6,z+j*13-36)
            else:
                draw(s,c,yard_art.scrap(),side*102,32,z,roll=t,scale=1.5)
        else:
            room=w.mission.beat(z)
            stone,accent=HUES[room] if n==6 else ((38,52,86),PINK if int(t*3)%2 else GOLD)
            for sign in (-1,1):
                for x,y,sx,sy in [(sign*75,32,8,82),(0,32+sign*40,145,6)]:
                    draw(s,c,view.box(0,0,0,sx,sy,110,stone),x,y,z)
                    draw(s,c,view.box(0,0,0,sx+1,sy+1,4,accent),x,y,z)
                for height in (7,57):
                    draw(s,c,view.box(0,0,0,3,3,106,accent),sign*70,height,z)
                draw(s,c,view.box(0,0,0,1,4,98,accent),sign*47,-6,z)
                if n==6:ornament(s,c,room,sign*68,z,t)
            if n==4 and i%2:draw(s,c,yard_art.scrap(),side*64,14,z,roll=t)
    for z,k,x,y in w.mission.gates:
        if not -5<z-w.z<455:continue
        def bar(a,b,width,h,col,roll=0):
            draw(s,c,view.box(0,0,0,width,h,4,col),a,b,z,roll=roll)
        if k=="mirror":
            x=w.mission.aperture(z,x)
            k="rift"
        if k=="seal":
            if z not in w.mission.opened:
                for dx in (-22,22):bar(x+dx,30,3,78,GOLD)
                for dy in range(0,68,7):bar(x,dy,43,2,PINK)
            else:draw(s,c,view.ring(ICE,19,1),x,y,z)
        elif k in ("door","rift","fork"):
            if k=="fork":
                bar(0,30,26,76,VIOLET)
                for side in (-1,1):
                    bar(side*61,30,20,76,VIOLET)
                    draw(s,c,view.ring(GOLD if side>0 else ICE,17,2),32*side,30,z)
            else:
                for sign in (-1,1):
                    gap=clamp((z-w.z-40)*.12,0,27) if k=="door" else 0
                    center=x+sign*(68+gap)
                    face=(76,42,117) if n!=4 else (43,62,96)
                    trim=GOLD if n==6 else ICE
                    bar(center,y,98,122,face)
                    def detail(dx,dy,width,height,col):
                        draw(s,c,view.box(0,0,0,width,height,1,col),center+sign*dx,y+dy,z-2.7)
                    for dx in (-43,-30,14):
                        detail(dx,0,3,122,INK)
                    detail(-39,0,1,122,trim)
                    for dy in (-41,-16,16,41):
                        detail(0,dy,57,2,INK)
                        detail(-22,dy+2,10,1,trim)
                    for dy in (-6,0,6):
                        detail(-18,dy,11,3,INK)
                    draw(s,c,view.gem(0,0,0,6,12,3,trim),center,y,z-3)
                    draw(s,c,view.gem(0,0,0,3,8,2,PINK),center,y,z-5)
                    bar(x,y+sign*49,38,70,(68,34,103))
                    bar(x+sign*(19+gap),y,2,29,ICE)
                    draw(s,c,view.box(0,0,0,38,2,1,trim),x,y+sign*14,z-3)
                    for dx in (-12,0,12):
                        draw(s,c,view.gem(0,0,0,3,4,1,trim),x+dx,y+sign*22,z-3)
        elif k=="fan":
            bar(x,y,12,165,(94,28,80),-t*2)
            draw(s,c,view.box(0,0,0,4,165,1,PINK),x,y,z-3,roll=-t*2)
            draw(s,c,view.gem(0,0,0,7,7,5,GOLD),x,y,z,yaw=t*3)
        elif k in ("fire","river","stairs"):
            for j in range(4):bar(0,y-5-j*10,148,10,(PINK,GOLD,VIOLET,INK)[j])
        elif k=="yarn":draw(s,c,court.yarn(),38*math.sin(t*2),y,z,scale=1.6,roll=t)
        elif k=="rocks":
            for j in range(3):draw(s,c,dream_mesh.rock(j),x,9+20*j,z,scale=11,yaw=t)
        elif k!="guns":
            bar(x,30,12,90,PINK)
            bar(x,30,3,92,WHITE)


def hint(app):
    m=app.world.mission
    if m.section not in edge.ROUTES:return
    beat=m.beat(app.world.z)
    name=edge.ROUTES[m.section][beat][0]
    if m.section==4:name="ESCAPE  %04.1f"%m.timer
    elif m.section==2:name="CANNONS  %d/6"%min(6,m.cannons)
    elif m.section==6:name="%d/7  "%(beat+1)+name
    app.text(name,16,PINK if m.section==4 and m.timer<12 else ICE,(240,26))
    for z,k,x,y in m.gates:
        if 0<z-app.world.z<310:
            msg={"fork":"GOLD PATH  /  SECRET VAULT" if m.section==6 else "PICK A PASSAGE","door":"FLY THROUGH THE FRAME",
                 "rift":"THREAD THE RIFT","river":"CLIMB","stairs":"CLIMB","fire":"CLIMB",
                 "fan":"DODGE THE ROTOR","laser":"ROLL OR EVADE","lightning":"ROLL OR EVADE"}.get(k)
            if k=="mirror":msg="FOLLOW THE OPENING"
            if k=="seal" and z not in m.opened:msg="SHOOT THE LOCK OR GO AROUND"
            if k=="rocks":msg="DODGE THE DEBRIS"
            if msg:app.text(msg,16,GOLD,(240,59 if len(app.world.players)>1 else 47))
            break


def space_fight(s,c,p,e,add,line):
    void(s,p.heading)
    for j in range(8):
        a=j*math.pi/4
        x,z=365*math.sin(a),365*math.cos(a)
        if j%2:add(yard_art.hull(1),x,12,z,yaw=a,scale=.82)
        else:add(view.gem(0,0,0,9,55,9,VIOLET),x,26,z)
        line(s,c,(x,0,z),(365*math.sin(a+.7854),0,365*math.cos(a+.7854)),PINK,2)
    for t in e.parts:
        if t.dead:continue
        if t.role=="fighter":
            add(guard(t.k) if t.k<4 else cloud_art.fighter(t.k),*pos(t),yaw=t.heading,roll=t.roll,
                scale=1.52,tint=WHITE if t.flash else None)
            continue
        big=t.role=="generator"
        add(view.gem(0,0,0,12,16,12,PINK if big else GOLD),*pos(t),yaw=e.clock,tint=WHITE if t.flash else None)
        add(view.ring(ICE if big else GOLD,20 if big else 13,3),*pos(t),yaw=e.clock*.8)
        if big:line(s,c,pos(t),(0,94,0),PINK,2)
    if e.w.mission.section==3:
        add(yard_art.hull(2),0,112,0,scale=.68)
        for j in range(4):
            a=e.clock*.65+j*1.57
            add(guard(j),190*math.sin(a),61,190*math.cos(a),yaw=a+math.pi/2)


def nightmare(s,c,p,e,add,line):
    h,t=e.head,e.clock
    void(s,p.heading)
    # The fractured court remains a fixed plane beneath the space fight.
    for j in range(24):
        a=j*math.pi/12
        b=a+math.pi/12
        for r in (115,230,345):
            line(s,c,(r*math.sin(a),0,r*math.cos(a)),(r*math.sin(b),0,r*math.cos(b)),VIOLET if r<345 else PINK,2)
        if j%3==0:
            line(s,c,(0,0,0),(345*math.sin(a),0,345*math.cos(a)),VIOLET)
    for j in range(12):
        a=j*math.pi/6
        r=240+25*math.cos(t+j)
        add(yard_art.scrap(),r*math.sin(a),10+15*math.sin(j+t),r*math.cos(a),roll=a+t,scale=2.2)
    for x,y,z in e.gravity:
        add(view.gem(0,0,0,13,13,13,(7,2,22)),x,y,z)
        add(view.ring(PINK,16,3),x,y,z,yaw=t)
    if e.life==6 and e.beam is not None and t%6<=3.4:
        a=e.beam
        for side in (-1,1):
            end=(h.x+550*side*math.sin(a),h.y,h.z+550*side*math.cos(a))
            line(s,c,pos(h),end,PINK,10 if t%6>1 else 1)
            if t%6>1:line(s,c,pos(h),end,WHITE,3)


@lru_cache(None)
def sabre():
    m=view.ship((75,39,132),GOLD)
    # Low smoked canopy with a bright leading edge.
    m+=view.gem(0,1.45,0,1.32,1.33,2.64,(21,34,68),8)
    m+=view.gem(0,1.88,.48,1.17,1.12,2.04,(57,156,212),8)
    for k in (-1,1):
        m+=view.flat([(k*3,0,-3),(k*9,1,3),(k*7,-1,-4)],(135,71,211))
        m+=view.gem(k*8,.1,1,.7,.75,5,GOLD)
        m+=view.gem(k*8,.1,5,.28,.35,1.6,PINK)
        m+=view.box(k*2.4,0,-4.6,1.55,1.55,.55,PINK)
    return m


@lru_cache(None)
def stars():
    rng=random.Random(912)
    return [(rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1)) for _ in range(1750)]


def deep_space(s,c):
    s.fill((4,4,19))
    for i,(x,y,z) in enumerate(stars()):
        u,v,d=c.local(c.x+x*800,c.y+y*800,c.z+z*800)
        if d>0 and abs(u)*c.focal<240*d and abs(v)*c.focal<c.h*.5*d:
            s.fill(((94,103,170),(190,211,255),(124,88,164),WHITE)[i%4],
                   (240+c.focal*u/d,c.h*.5-c.focal*v/d,1+(i%15==0),1+(i%15==0)))


def ejection(app,e):
    s,t=app.screen,e.clock
    c=view.Camera()
    c.y,c.z=0,-154
    void(s,t*.08)
    if t<1.65:
        draw(s,c,emperor(2,"open"),3*math.sin(t*52),0,0,yaw=.18*math.sin(t*6),scale=1.8)
        for j in range(6):
            fireball.draw(s,c,[32*math.sin(j*4),28*math.cos(j*4),-36,(t+j*.21)%.7,1])
    elif t<4.2:
        f=t-1.65
        for j in range(16):
            a=j*2.4
            r=22+f*(32+7*(j%6))
            draw(s,c,yard_art.scrap(),r*math.cos(a),r*math.sin(a),28-30*f,roll=a+f*3,scale=.65)
        if f<.7:fireball.draw(s,c,[0,0,0,f,3.2])
        draw(s,c,sabre(),0,-9,-26-27*f,yaw=math.pi+.38*math.sin(2*f),roll=.2*math.sin(4*f),scale=3.1)
    else:
        f=t-4.2
        s.fill((4,4,19))
        for j in range(155):
            a=j*2.4
            r=12+(j*71+f*210)%280
            D.line(s,ICE if j%3 else PINK,(240+r*math.cos(a),135+r*math.sin(a)),
                   (240+r*1.24*math.cos(a),135+r*1.24*math.sin(a)))
        draw(s,c,sabre(),0,-6,120*f-95,yaw=math.pi,roll=math.tau*min(1,f*.8),scale=2.2)
    s.fill(INK,(0,0,480,27))
    pilot=e.w.players[e.focus].who
    if t<2.4:
        app.radio_panel(pilot,"It was a suit...",t,8,202)
    elif t<4.2:
        app.radio_panel(pilot,"Pack? Come in.",t-2.4,8,202)
    elif t>=4.85:
        app.radio_panel("whiskers","They can't hear you.",t-4.85,8,202)


def cinema(app):
    s,m=app.screen,app.world.mission
    n,t=m.section,m.scene
    void(s,t*.16,n==5)
    c=view.Camera()
    c.y,c.z=13,-155+28*math.sin(t*.9)
    if n>=7:
        if n>7:
            for i in range(22):
                angle=i*2.4
                r=15+t*(12+i%6*4)
                draw(s,c,yard_art.scrap(),r*math.cos(angle),r*math.sin(angle),10-12*t,
                     roll=angle+t*3,scale=.5+i%3*.25)
        if n==7:draw(s,c,court.throne(),0,3,18)
        draw(s,c,emperor(n-7,"open" if int(t*5)%2 else "normal"),0,12,0,yaw=.5*math.sin(t*1.5),scale=1.4)
    elif n in (1,2,3,4):
        draw(s,c,yard_art.hull(1),45,22,94,yaw=t*.3)
        for j in range(4):
            draw(s,c,guard(j),(j-1.5)*32,13+6*math.sin(t+j),35-(t*32)%114,yaw=math.pi,roll=.3*j,scale=1.5)
    elif n==5 and t<2.7:
        from finale import cascade
        if t<1.34:draw(s,c,yard_art.hull(1),0,20,95,yaw=1.1)
        cascade(s,t,240,116,False)
        draw(s,c,app.ships[app.pilots[0]],-28+16*t,5,20-40*t,yaw=math.pi,roll=t*3,scale=2)
    else:
        for side in (-1,1):draw(s,c,court.tower(1),side*78,-33,10)
        for j,who in enumerate(("lucy","ollie","baxter","penguin")):
            x=(j-1.5)*25
            draw(s,c,app.ships[who],x*(1+max(0,t-3)*.5 if n==6 else 1),8+j*4,-23+j*10,roll=.3*math.sin(t+j),scale=1.6)
    s.fill(INK,(0,0,480,27))
    app.text(edge.NAMES[n],22,GOLD,(240,14))
    i=min(len(edge.LINES[n])-1,int(t/2.85))
    who,msg=edge.LINES[n][i]
    app.radio_panel(0 if who=="ace" else who,msg,t-i*2.85,8,202)
    app.text("FIRE / SKIP",16,WHITE,(419,246))


def advance(app,dt,skip):
    old=app.ending_time
    t=app.ending_time=old+dt
    for cue,sound in ((.5,"snore"),(2.1,"snore"),(7.8,"clink"),(9,"bark")):
        if old<cue<=t:app.audio.play(sound)
    if old<10<=t:app.audio.start_music("somnia")
    if t>48 or (skip and t>1):app.go("over")


def room(s,t):
    s.fill((55,34,70))
    for y in range(143,270,12):
        s.fill((124,68,68),(0,y,480,11))
    s.fill(INK,(262,14,117,105))
    D.circle(s,(255,224,143),(341,47),23)
    for x in range(262,380,39):s.fill((129,77,92),(x,13,4,107))
    s.fill((129,77,92),(262,62,117,4))
    for x,y,w,h,c in [(12,54,228,122,(91,43,84)),(20,61,211,85,(161,70,101)),
                      (18,134,217,35,(214,101,108)),(32,64,90,68,(239,146,119))]:
        D.rect(s,c,(x,y,w,h),border_radius=12)
    for x in (283,419):s.fill((58,32,52),(x,168,12,47))
    D.rect(s,(98,48,45),(264,159,185,15),border_radius=6)
    D.line(s,(240,151,81),(267,159),(446,159),3)
    c=view.Camera()
    c.y,c.z=0,-100
    draw(s,c,twilight.dog(),-32,7+.5*math.sin(t*4),0,yaw=-.17)
    for j in range(3):
        kick=math.sin(t*18+j)*max(0,1-t/4)
        draw(s,c,view.gem(0,0,0,2,6,3,twilight.CREAM),-44+j*7,-1+kick,-6,roll=kick*.6)
    if t>4:
        D.circle(s,INK,(180,106),4)
        D.circle(s,WHITE,(181,105),1)
    # Plush co-pilot on the cushion.
    D.ellipse(s,INK,(33,86,40,52))
    D.ellipse(s,WHITE,(38,94,29,36))
    for x in (46,58):D.circle(s,INK,(x,104),2)
    D.polygon(s,GOLD,[(45,109),(59,109),(52,115)])
    draw(s,c,court.cat("wink" if t>7 else "normal",False),47,-1,0,scale=.54,yaw=.47)
    f=min(1,max(0,(t-6.4)*1.3))
    draw(s,c,court.paw(),39-12*f,-5,-7,scale=.4)
    roll=max(0,t-6.75)
    x=round(331-min(125,roll*89))
    y=145+round(min(77,255*max(0,roll-.62)**2))
    D.circle(s,(191,236,64),(x,y),13)
    D.arc(s,WHITE,(x-10,y-12,13,24),-1.5,1.5,2)
    if t<.6:s.fill((int(255*(1-t/.6)),)*3,special_flags=pg.BLEND_RGB_ADD)


def credits(app):
    s,t=app.screen,app.ending_time
    secret=all(app.world.wingmen.values())
    if t<9:
        room(s,t)
        return
    s.fill((0,0,0))
    if t<10:return
    if t<15:
        app.text("STAR DOG",64,GOLD,(240,105))
        app.text("Every good dog deserves a good dream.",22,WHITE,(240,158))
        return
    if t<39:
        j=int((t-15)*14/24)
        void(s,t*.07)
        s.blit(somnia.globe(j,66),(174,52))
        cam=view.Camera()
        cam.z=-88
        cam.y=0
        draw(s,cam,app.ships["lucy"],57*math.sin(t*2),18*math.cos(t*2),0,roll=math.sin(t))
        app.text(dreams.STAGES[j][0],22,GOLD,(240,24))
        app.text(("STARRING   /   LUCY","FLIGHT CREW   /   BAXTER + OLLIE",
                  "NAVIGATION   /   PENGUIN","SPECIAL GUEST   /   SIR WHISKERS")[j//4],18,WHITE,(240,209))
        record=app.save_data.get("records",{}).get(str(j))
        if record:app.text("%06d PTS    %d TAKEDOWNS"%tuple(record),16,ICE,(240,235))
    elif t<43 and secret:
        room(s,8.9)
        app.panel((0,180,480,90),230)
        for j,who in enumerate(("lucy","baxter","penguin","ollie")):
            s.blit(pg.transform.scale(app.faces[who][int(t*5+j)%2],(48,48)),(99+j*77,187))
        app.text("ALL HOME   /   One more dream?",22,GOLD,(240,253))
    else:
        void(s,t*.02)
        app.panel((35,22,410,226),225)
        records=app.save_data.get("records",{})
        app.text("SOMNIA SECURE",40,GOLD,(240,55))
        app.text("%d WORLDS   /   %d TAKEDOWNS"%(len(app.save_data.get("cleared",[])),sum(v[1] for v in records.values())),18,WHITE,(240,99))
        app.text("RECORDED SCORE   %08d"%sum(v[0] for v in records.values()),22,ICE,(240,129))
        app.text("FINAL FLIGHT   %02d:%02d"%divmod(int(app.world.mission.elapsed),60),18,WHITE,(240,156))
        app.text("PILOT UNLOCKED   /   SIR WHISKERS",22,GOLD,(240,209))
