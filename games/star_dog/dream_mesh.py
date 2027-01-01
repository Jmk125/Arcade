'''Low-poly dream encounters. Coordinates use the same flight units as the hit targets.'''
from functools import lru_cache
import math
import random

from view import FAR
from view import box, gem, flat, mix, draw_model
from flight_art import ICE, GOLD, WHITE, INK, STEEL

RUBBER = (33, 30, 52)
SILVER = (164, 185, 210)
RED = (249, 54, 48)
BRASS = (235, 148, 41)
BERRY = (125, 76, 182)
SAGE = (165, 194, 130)
TEAL = (35, 195, 202)


def lathe(x, y, z, profile, colour, sides=10, upright=False):
    # Rings are (axial position, radius). The winding gives outward normals.
    rings=[]
    for d,r in profile:
        ring=[]
        for i in range(sides):
            a=(i+.5)*math.tau/sides
            u,v=r*math.cos(a),r*math.sin(a)
            ring.append((x+u,y+d,z-v) if upright else (x+u,y+v,z+d))
        rings.append(ring)
    faces=[(rings[0][::-1],colour,False),(rings[-1],colour,False)]
    for a,b in zip(rings,rings[1:]):
        for i in range(sides):
            faces.append(([a[i-1],a[i],b[i],b[i-1]],colour,False))
    return faces


def rim(x,y,z,r,c,depth=2):
    return lathe(x,y,z,[(-depth,r*.82),(-depth*.58,r),(0,r)],c)


def plate(x,y,z,w,h,d,c):
    # Chamfered corners and a bevel on the front lip.
    b=min(w*.18,h*.18,d*.38,1.6)
    rings=[]
    for inset,offset in ((b,0),(0,b),(0,d)):
        u,v=w/2-inset,h/2-inset
        rings.append([(x+i,y+j,z+offset) for i,j in
                      [(-u+b,-v),(u-b,-v),(u,-v+b),(u,v-b),(u-b,v),(-u+b,v),(-u,v-b),(-u,-v+b)]])
    m=[(rings[0][::-1],c,False),(rings[2],c,False)]
    for a,t in zip(rings,rings[1:]):
        for i in range(8):
            m.append(([a[i-1],a[i],t[i],t[i-1]],c,False))
    return m


def truck():
    m=plate(0,2,1,70,48,47,(225,233,248))
    m+=plate(0,2,47,60,37,23,STEEL)
    m+=box(0,1,-.3,40,42,3,RUBBER)
    for i in range(8):
        m+=box(0,-14+4.7*i,-1.8,36,3.5,1.5,SILVER)
    for side in (-1,1):
        x=side*26
        m+=plate(x,-24,3,12,15,18,RUBBER)
        m+=plate(side*38,11,10,8,14,7,STEEL)
        m+=box(side*38,11,9,5,11,1,ICE)
        m+=box(x,10,0,15,6,2,(39,83,168))
        m+=box(x,5,0,15,2,2,RED)
        m+=plate(x,-6,-2,16,18,6,RUBBER)
        for j in range(3):
            m+=box(side*35,7,7+14*j,1,33,1.5,SILVER)
        m+=box(side*35,10,24,1,6,46,(39,83,168))
        m+=box(side*35,5,24,1,2,46,RED)
    m+=plate(0,-20,-5,75,6,9,STEEL)
    for i in range(-32,33,8):
        m+=flat([(i-3,-22,-5.2),(i,-22,-5.2),(i+3,-18,-5.2),(i,-18,-5.2)],GOLD)
    for x in (-25,-13,0,13,25):
        m+=box(x,24,-.3,5,2,2,GOLD)
    for x in (-9,3):
        m+=box(x,-10,-5,11,11,9,(186,107,57))
        m+=box(x,-10,-10,2,11,1,GOLD)
    return m


def vacuum():
    m=plate(0,0,3,49,43,37,BERRY)
    m+=plate(0,24,12,28,12,9,STEEL)
    m+=box(0,24,11,18,5,1,INK)
    m+=plate(0,0,0,32,33,6,(53,44,95))
    m+=rim(0,6,0,12,STEEL)
    m+=rim(0,6,-2,9,INK)
    for side in (-1,1):
        m+=plate(side*29,-4,6,11,39,29,RUBBER)
        m+=plate(side*29,-4,4,6,27,6,BERRY)
        m+=rim(side*25,0,4,10,SILVER,6)
        m+=rim(side*25,0,-2,7,INK,1)
        for i in range(4):
            m+=box(side*24.5,9,10+i*6,1,14,3,STEEL)
    return m


def wing(sign):
    x=sign*32
    return (box(sign*25,0,13,18,19,18,(171,38,32))+
            plate(x,0,0,12,27,26,RED)+rim(x,0,0,10,STEEL,4)+
            lathe(x,0,13,[(10,8),(15,8),(16,6)],BRASS,8,True))


def hydrant(wings=(-1,1)):
    m=lathe(0,0,15,[(-28,17),(-20,19),(15,19),(21,17),(26,12),(29,6)],RED,12,True)
    for y,r in [(-27,25),(-21,22),(16,23),(19,22)]:
        m+=lathe(0,y,15,[(-2,r-1),(-1,r),(1,r),(2,r-1)],(231,63,38),12,True)
    m+=lathe(0,30,15,[(-2,6),(3,6)],BRASS,6,True)
    for sign in wings:
        m+=wing(sign)
    for x in range(-16,17,8):
        m+=rim(x,17,-1,1.7,GOLD)
    for x in range(-10,11,4):
        m+=box(x,-12,-4,1.7,5,2,GOLD)
    m+=rim(0,6,-3,11,(137,29,34))
    return m


def temple():
    m=plate(0,-18,-8,106,8,30,(161,101,69))
    m+=plate(0,-24,-4,93,5,24,(93,56,71))
    for x in range(-45,46,10):
        m+=gem(x,-18,-8,3,3,2,GOLD,4)
    for x in (-48,48):
        m+=lathe(x,0,13,[(-16,5),(14,4),(18,6)],(143,89,65),7,True)
        m+=gem(x,22,13,4,7,4,ICE,5)
    return m


def puzzle():
    m=plate(0,0,2,108,61,12,SAGE)
    m+=plate(0,0,12,102,57,5,(95,120,75))
    for x,y in [(-35,-31),(35,31)]:
        m+=plate(x,y,4,20,14,6,SAGE)
        m+=rim(x,y,4,5,(79,102,64),1)
    for x,y,w,h in [(-25,21,47,11),(-25,8,47,11),(41,12,14,28)]:
        m+=plate(x,y,0,w,h,3,(65,88,55))
        for sign in (-1,1):
            u,v=(x+sign*12,y) if w>h else (x,y+sign*6)
            m+=rim(u,v,0,5.1,(225,191,236),6)
            m+=rim(u,v,-6,1.6,(88,47,98),.5)
    for y in (-9,-21):
        m+=plate(25,y,-2,45,10,5,(255,108,32))
        m+=box(7,y,-3,4,7,2,GOLD)
        m+=rim(41,y,-2,3,(175,53,24),1)
        m+=box(22,y,-2.4,18,1,1,(180,53,27))
    for x,y in [(-36,-12),(-11,-12),(16,12)]:
        m+=plate(x,y-1,0,20,28,3,(137,164,99))
        m+=plate(x,y-5,-1,6,17,2,(51,70,41))
        m+=rim(x,y,-1,7,INK,1)
    return m


@lru_cache(5)
def hull(stage):
    return (truck,vacuum,hydrant,temple,puzzle)[stage-1]()


@lru_cache(32)
def part(role,n):
    if role=="cup":return stone_cup()
    if role=="slider":
        return lathe(0,0,0,[(-6,2),(-5,4),(-3,5.5),(0,6)],(255,233,116),10)
    if role=="treat":
        m=box(0,0,-1,9,3,2,(237,143,52))
        for x in (-4,4):
            for y in (-1.5,1.5):
                m+=gem(x,y,-1,2,2,2,(255,190,79),6)
        return m
    if role=="orb":
        return gem(0,0,0,7,7,7,ICE,10)+rim(0,0,-6,3,WHITE)
    c=GOLD if role in ("core","gun") else (RED if n==1 else ICE)
    m=rim(0,0,1,8,RUBBER,3)+rim(0,0,-2,6,c,3)
    if role=="guard" and n==2:
        for y in range(-4,5,2):
            m+=box(0,y,-5,9,1,1,STEEL)
    elif role=="guard" and n==3:
        for x,y in ((10,1),(1,10)):
            m+=box(0,0,-6,x,y,2,STEEL)
    else:
        m+=rim(0,0,-5,3.5,WHITE if role=="core" else GOLD,2)
    return m


@lru_cache(4)
def nozzle(active):
    m=plate(0,0,0,58,10,12,BERRY)
    m+=box(0,-1,-1,52,5,2,INK)
    for x in range(-24,25,4):
        m+=box(x,-1,-2,2,4,2,ICE if active else STEEL)
    return m


@lru_cache(1)
def hose():
    return rim(0,0,0,6,STEEL,4)+rim(0,0,-4,5,RUBBER,2)


@lru_cache(8)
def nose_down(wings):
    # Rotate about the tank axis first. Screen roll then turns the guns
    # around the nozzle without moving the nozzle away from the player.
    return [([(x,z-15,-y) for x,y,z in pts],col,double)
            for pts,col,double in hydrant(wings)]


@lru_cache(3)
def junk(i):
    m=gem(0,0,0,7,6,6,(BRASS,STEEL,BERRY)[i],6)
    m+=box(0,0,0,11,3,11,RUBBER)
    m+=rim(0,0,-5,4,GOLD)+rim(0,0,-7,2,WHITE)
    m+=box(3,5,0,3,4,4,RED)
    return m


def torrent(e):
    """A continuous foaming water column from the cap to the locked strike point."""
    h=e.head
    dx,dy=e.aim[0]-h.x,e.aim[1]-h.y
    dz=e.w.z-h.z+35
    mesh=[]
    for j in range(17):
        f=j/16
        row=[]
        for k in range(10):
            angle=k*math.tau/10
            r=5+6*f+1.4*math.sin(j*1.4+k*2-h.t*24)
            row.append((dx*f+r*math.cos(angle),dy*f+r*math.sin(angle),dz*f))
        if j:
            for k in range(10):
                shade=(ICE,(40,156,255),(42,196,255),WHITE if j%3==0 else ICE)
                mesh.append(([prev[k-1],prev[k],row[k],row[k-1]],shade[(k+j//3)%4],True))
        prev=row
    return mesh


def water(s,c,e):
    h=e.head
    if e.pitch<math.pi/2:
        draw_model(s,c,hull(3),h.x,h.y-15*math.sin(e.pitch),h.z,pitch=e.pitch)
        return
    wings=tuple(int(t.dx/32) for t in e.parts if t.role=="gun" and not t.dead) if e.phase=="guns" else (-1,1)
    draw_model(s,c,nose_down(wings),h.x,h.y,h.z,roll=e.spin)
    draw_model(s,c,rim(0,0,0,10,STEEL)+rim(0,0,-3,7,INK),h.x,h.y,h.z-30)
    if e.phase not in ("charge","jet"):return
    x,y=e.aim
    charge=e.phase=="charge"
    from view import ring
    if charge:
        power=min(1,e.clock/2.25)
        for j in range(3):
            f=(power*3.6+j/3)%1
            draw_model(s,c,ring(WHITE if f>.7 else ICE,32-23*f,1+power),h.x,h.y,h.z-47+10*f,roll=h.t*4)
        size=2+power*(8+1.4*math.sin(h.t*25))
        draw_model(s,c,gem(0,0,0,size*.7,size*.7,5,WHITE),h.x,h.y,h.z-37-size)
    else:size=9
    draw_model(s,c,gem(0,0,0,size,size,size,ICE),h.x,h.y,h.z-36)
    if not charge:
        draw_model(s,c,torrent(e),h.x,h.y,h.z-35)
    for j in range(18):
        f=(j+((h.t*13)%1))/18
        u=h.x+(x-h.x)*f
        v=h.y+(y-h.y)*f
        z=h.z-35+(e.w.z-h.z+35)*f
        if charge:
            a=j*2.4+h.t*5
            draw_model(s,c,gem(0,0,0,1,1,1,ICE),u+10*math.sin(a),v+10*math.cos(a),z)
        else:
            r=7+3*f+math.sin(j+h.t*18)
            a=j*1.4+h.t*6
            draw_model(s,c,gem(0,0,0,1,1,4,WHITE),u+r*math.cos(a),v+r*math.sin(a),z)
    draw_model(s,c,ring(GOLD if charge else ICE,13,1),x,y,e.w.z+1,roll=h.t*3)


@lru_cache(None)
def tennis():
    # Bend the white seam around a felt sphere, using shared strip vertices.
    mesh=[]
    def vertex(i,j):
        a=i*math.tau/32
        b=j*math.pi/24
        b+=.60*math.cos(2*a)*math.cos(b)
        return 14*math.sin(a)*math.cos(b),14*math.sin(b),14*math.cos(a)*math.cos(b)
    for i in range(32):
        for j in range(-12,12):
            col=WHITE if j in (-1,0) else (179,235,22)
            quad=[vertex(i,j),vertex(i+1,j),vertex(i+1,j+1),vertex(i,j+1)]
            mesh+=flat(quad,col)
    return mesh


@lru_cache(None)
def court():
    m=plate(0,-28,9,114,7,25,(152,89,68))
    for x in (-52,52):
        m+=lathe(x,0,22,[(-27,5),(17,4),(20,7)],(136,86,69),8,True)
        m+=gem(x,27,22,5,8,5,ICE)
    for x in range(-48,49,12):m+=gem(x,-28,6,3,3,3,GOLD,4)
    return m


@lru_cache(None)
def stone_cup():
    m=lathe(0,0,0,[(-11,12),(8,9),(11,7)],(133,95,95),12,True)
    for y,r in ((-10,12),(8,9)):
        m+=lathe(0,y,0,[(-1.5,r),(0,r+1),(1,r)],GOLD,12,True)
    for i in range(10):
        a=i*math.pi/5
        m+=gem(10*math.sin(a),-1,10*math.cos(a),1.55,6,1.55,(210,160,114),4)
    m+=gem(0,0,-11,3,4,2,ICE,4)
    return m


@lru_cache(None)
def spark():
    return gem(0,0,0,1,1,1,(255,217,56),5)


def shuffle_art(s,cam,e):
    h=e.head
    if e.phase=="tennis":
        t=e.secret
        draw_model(s,cam,tennis(),t.x,t.y,t.z,roll=e.clock*2,yaw=e.clock*3,
                   scale=min(1,.48+e.clock),tint=WHITE if t.flash>.06 else None)
        return
    draw_model(s,cam,court() if e.round else hull(4),h.x,h.y,h.z)
    pulse=(1+math.cos(e.clock*6))*.5
    for t in e.parts:
        if t.dead:continue
        showing=e.phase=="show"
        if t.role=="orb" or showing and (t is e.secret or e.round==2):
            draw_model(s,cam,part("orb",4),t.x,t.y,t.z,yaw=h.t*3,
                       tint=WHITE if t.flash else None)
        if t.role=="orb":continue
        lift=22*min(1,(e.reveal-e.clock)*3) if showing else 0
        draw_model(s,cam,stone_cup(),t.x,t.y+lift,t.z,
                   yaw=t.dz*.032,tint=WHITE if t.flash>.05 else None)
        if e.round==2 and t is e.secret and not e.jump and (showing or e.phase=="choose"):
            if pulse>.48:
                for i in range(12):
                    a=math.pi*i/6+h.t
                    r=(7 if showing else 12)+4*pulse
                    draw_model(s,cam,spark(),t.x+r*math.sin(a),t.y+r*math.cos(a),
                               t.z-15,scale=2*pulse,tint=GOLD)
    if e.jump:
        a,b,f=e.jump
        for j in range(22):
            u=max(0,f-.043*j)
            arc=math.sin(u*math.pi)
            x=a.x+(b.x-a.x)*u
            y=a.y+(b.y-a.y)*u+12*arc
            draw_model(s,cam,spark(),x,y,h.z-19-21*arc,
                       scale=6 if not j else 3-j*.115,tint=WHITE if not j else GOLD)


def boss(s,cam,e):
    if e.stage==4:return shuffle_art(s,cam,e)
    if e.stage==5:
        import biscuit_art
        return biscuit_art.trap(s,cam,e)
    h,n=e.head,e.stage
    # Pivot around the front plane. Only the chassis banks, leaving the
    # shooting points at their exact simulation coordinates.
    tilt=.16*math.sin(h.t*1.2) if n<=3 else 0
    if n==3:water(s,cam,e)
    else:draw_model(s,cam,hull(n),h.x,h.y,h.z,yaw=tilt)
    if n==2:
        x,y,z=e.intake()
        for i in range(9):
            f=i/9
            draw_model(s,cam,hose(),h.x+(x-h.x)*f,h.y+(y-h.y)*f,h.z-3.5*i)
        draw_model(s,cam,nozzle(e.pull),x,y,z)
        if e.pull:
            for j in range(26):
                f=1-(h.t*1.6+j*.19)%1
                a=j*2.4+h.t*2
                draw_model(s,cam,whisk(),x+math.cos(a)*47*f,y+math.sin(a)*34*f,z-8-93*f)
    for t in e.parts:
        if t.role=="junk":
            if not t.dead:draw_model(s,cam,junk(t.variant),t.x,t.y,t.z,roll=t.t*4,yaw=.5*math.sin(t.t*4))
            continue
        if t.dead:continue
        roll=h.t*2 if n==3 and t.role=="guard" else 0
        yaw=h.t*2 if t.role=="orb" else 0
        draw_model(s,cam,part(t.role,n),t.x,t.y,t.z,yaw=yaw,roll=roll,
                   tint=WHITE if t.flash>0 else None)
        if t.radius and t.role!="cup":
            for i in range(4):
                a=i*math.pi/2+h.t
                r=t.radius+1+math.sin(6*h.t)
                draw_model(s,cam,marker(),t.x+r*math.cos(a),t.y+r*math.sin(a),t.z-4,roll=-a)


@lru_cache(1)
def marker():
    return flat([(-1,0,0),(1,-1.4,0),(1,1.4,0)],WHITE)


@lru_cache(1)
def whisk():
    return flat([(-.45,0,0),(.45,0,0),(0,2,14)],ICE)


@lru_cache(5)
def missile(n):
    if n==1:
        m=box(0,0,0,8,7,7,(199,121,62))
        m+=box(0,0,-3.6,1.6,7,.2,GOLD)
        m+=box(0,3.6,0,1.6,.2,7,GOLD)
        m+=box(-2,-1,-3.7,2,1.5,.2,WHITE)
        return m
    c=(None,None,BERRY,ICE,GOLD,(254,108,190))[n]
    return gem(0,0,0,2.4,2.4,3,c,6)+gem(0,0,-2,1.4,1.4,2,WHITE,5)


def projectile(s,cam,shot,t):
    draw_model(s,cam,missile(shot.skin),shot.x,shot.y,shot.z,yaw=t*2,roll=t*3,pitch=.55)


@lru_cache(16)
def rock(seed):
    rng=random.Random(seed)
    m=[]
    pts=[]
    for i in range(7):
        a=i*math.tau/7
        r=rng.uniform(.74,1.19)
        pts.append((math.cos(a)*r,math.sin(a)*r,rng.uniform(-.15,.15)))
    for i in range(7):
        for z in (-.94,.9):
            m+=flat([pts[i-1],pts[i],(.18,-.22,z)],mix((89,62,96),(205,156,127),rng.random()))
    return m


@lru_cache(10)
def tower(n,h):
    c=(142,96,75) if n==4 else STEEL
    m=box(0,h/2,0,12,h,12,c)
    m+=box(0,h*.55,-6,2,h*.76,1,GOLD if n==4 else ICE)
    for y in (h,h*.18):
        m+=box(0,y,0,19,4,18,mix(c,WHITE,.25))
    if n==5:
        m+=box(0,h,0,60,2,6,SILVER)
        for x in (-21,21):
            m+=box(x,h,0,22,11,2,(57,74,166))
            m+=box(x,h,-1.2,22,1,.5,ICE)
    return m


@lru_cache(1)
def solar():
    m=plate(0,0,0,28,10,2,STEEL)
    for x in range(-12,13,4):
        m+=box(x,0,-.5,3.3,7,1,(68,106,213))
    m+=box(0,0,-1.1,27,.5,.5,ICE)
    return m


@lru_cache(2)
def crag(snow):
    c=(113,174,219) if snow else (91,49,69)
    m=lathe(0,0,0,[(0,10),(13,4),(23,.6)],c,5,True)
    m+=lathe(0,0,0,[(13,4.6),(24,.5)],WHITE if snow else RED,5,True)
    m+=gem(5,2,-3,5,11,5,c,5)
    return m


@lru_cache(1)
def satellite():
    m=box(0,0,0,13,18,11,STEEL)+box(0,0,0,67,2,2,SILVER)
    m+=box(0,0,-6,10,13,2,BRASS)+rim(0,0,-8,4,INK)+rim(0,0,-10,2,ICE)
    m+=box(0,13,0,2,9,2,WHITE)+gem(0,18,0,2,2,2,RED)
    for sign in (-1,1):
        for pts,col,double in solar():
            m.append(([(x+sign*23,1.65*y,z-2) for x,y,z in pts],col,double))
    return m


def traffic(s,cam,t):
    import sortie_art
    # Seed each stretch independently so the scenery is stable as it passes.
    for j in range(int(cam.z//144),int(cam.z//144)+5):
        rng=random.Random(579+j)
        z=144*j+72+rng.uniform(-27,27)
        if not 45<z-cam.z<FAR:continue
        sign=(-1)**j
        x=sign*rng.uniform(114,143)
        # Keep the approach's advertising gantries clear of passing traffic.
        y=rng.uniform(-18,22) if z<3700 else rng.uniform(-9,88)
        bank=rng.uniform(-.6,.6)
        if rng.random()<.5:
            draw_model(s,cam,satellite(),x,y,z,yaw=.4*sign,roll=bank+t*.12,scale=1.35)
        else:
            draw_model(s,cam,sortie_art.cruiser(),x,y,z,yaw=sign*rng.uniform(.12,.49),
                       roll=bank,scale=rng.uniform(1.05,1.55))


def scenery(s,cam,n,t):
    # Distant scenery is decorative. Keep it outside the navigable corridor.
    if n==5:return traffic(s,cam,t)
    if n==2:
        import crumb
        if crumb.START-550<cam.z<crumb.END+120:return
    items=[]
    for j in range(17):
        d=50+(j*31-cam.z)%(FAR-50)
        x=(-1,1)[j%2]*(84+j%3*13)
        if abs(x-cam.x)*300/d>240+9000/d:
            continue
        if n==2:
            items.append((d,rock(j),x,j*17%65,t*.15+j,t*.12,6+j%13))
        elif n in (1,3):
            items.append((d,crag(n==1),x,0,j,0,1+j%3*.5))
        else:
            items.append((d,tower(n,35+j%4*11),x,0,0,0,1))
    for d,model,x,y,yaw,roll,size in sorted(items,key=lambda row:-row[0]):
        draw_model(s,cam,model,x,y,cam.z+d,yaw=yaw,roll=roll,scale=size)
