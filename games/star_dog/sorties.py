"""Short, distance-triggered skirmishes on the approach to each boss."""
import math

# Pursuit, dive, bomber, flak, and opposing interceptor sweeps.
PATTERNS = (
    "PHDSRFPBC", "SRDPLBHD", "BCPSHLSD", "FLDPBHSF", "PHFBLSDR", "BCSLPDHR",
    "PRP", "PLSDHPCB", "PHCDPLS", "SLPDHCSR", "PCBSRDL", "FCPBLSDH", "DHPFBRLS","DCLSHFPRB",
)


def schedule(w, thing, events):
    if w.stage==5 or (w.stage==9 and w.z>3990):return
    if w.stage==4 and w.z>3500:return
    if w.stage==1:
        import tundra
        if tundra.START-700<w.z<tundra.END:return
    if w.stage==2:
        import crumb
        if crumb.START-800<w.z<crumb.END or w.rift.phase=='chain':return
    if w.stage==3:
        import caldera
        if caldera.START-650<w.z<caldera.END:return
    section = w.mission.section if w.mission else 0
    # No extra threats inside the dreadnought or during its escape timer.
    if w.stage == 10 and section:
        return
    if w.stage==13 and section in (4,6):
        return
    if w.stage == 6:
        if not w.encounter or w.encounter.phase != "chase":
            return
    elif w.encounter or w.boss or w.z > w.boss_at-610:
        return
    if section != w.wave_section:
        w.wave_section, w.next_wave, w.wave_index = section, 24, 0
    if w.z < w.next_wave:
        return
    i = w.wave_index
    w.wave_index += 1
    pattern = PATTERNS[w.stage]
    role = pattern[(i+section) % len(pattern)]
    side = (-1,1)[(w.stage+i+i//3)%2]
    w.next_wave = w.z + (930 if w.stage==6 else (420,510,465,565)[i%4])
    # Turn crowded approaches into rescue opportunities instead of piling on fire.
    if sum(t.kind in ("turret","drone","mine","chaser") for t in w.things)>=5:
        role = "P"

    def add(style,x,y,d,hp=1,r=6,**extras):
        kind = "escort" if style=="ally" else "turret" if style=="flak" else "drone"
        unit = thing(kind,x,y,w.z+d,style=style,side=side,hp=hp,radius=r,
                     yaw=math.pi,roll=0,fire=0,**extras)
        w.things.append(unit)
        return unit

    if role=="C":
        add("carrier",side*32,37,355,6,14)
        events.append(("tip","Carrier! Hit it before launch!"))
    elif role=="H":
        squad=[]
        for k in range(3):
            squad.append(add("helix",0,28,320+k*12,slot=k,squad=squad))
    elif role=="R":
        add("raider",side*48,24,290,3,9)
        events.append(("tip","They stole our bones! Shoot the hauler!"))
    elif role=="L":
        left=add("link",-48,25,312,2,8,slot=-1)
        right=add("link",48,25,312,2,8,slot=1)
        left.partner,right.partner=right,left
        events.append(("tip","Break the link to stop their volley!"))
    elif role=="P":
        # A second covering fighter is closing from the opposite flank.
        high = 32 + 6*(i%3)
        lead = add("ally",-side*100,high,168,r=0,slot=0)
        hunter = add("hunter",-side*150,high,192,2,7,lead=lead)
        add("ally",side*170,high+14,235,r=0,slot=1,mark=hunter)
    elif role=="D":
        for k in (-1,0,1):
            add("dive",side*66+k*18,68,305+abs(k)*45,slot=k)
    elif role=="B":
        add("bomber",side*43,37,360,4,10)
    elif role=="F":
        add("flak",side*36,8,382,4,9)
    else:
        for k in (-1,1):
            add("sweep",k*94,29+11*k,280+k*24,slot=k)


def destroyed(w,t,events):
    style=getattr(t,"style",None)
    if style=="raider":
        w.spawn("bone",dict(x=t.x,y=min(45,t.y)),events)
        w.things[-1].z=max(t.z,w.z+115)
    elif style=="helix":
        t.shot_down=True
        if all(getattr(unit,"shot_down",False) for unit in t.squad):
            w.score+=400
            events.append(("tip","Spiral squad cleared! +400"))
    elif style=="carrier" and not t.fire:
        w.score+=300
        events.append(("tip","Launch prevented! +300"))


def tracer(w,src,dst,blue):
    w.things.append(type(src)("tracer",src.x,src.y,src.z,style="beam",
                              side=src.side,target=dst,blue=blue,radius=0))


def move(w,t,dt,events):
    if t.dead:
        return
    a,s=t.t,t.side
    d=t.z-w.z
    if t.style=="beam":
        t.dead=a>.26 or t.target.dead
        t.z+=w.speed*dt
        return
    if t.style in ("ally","hunter"):
        t.z+=w.speed*dt
        if t.style=="hunter":
            t.x=s*(59*a-150)
            t.y=t.lead.y+5*math.sin(4*a)
            t.yaw=s*1.88
            t.roll=s*.54*math.cos(a*3)
            if not t.lead.dead and .65<a<3.75 and a>=t.fire:
                tracer(w,t,t.lead,False)
                events.append(("flyby",None))
                t.fire=a+.43
            if a>=3.75 and not t.lead.dead:
                t.lead.dead=True
                w.blasts.append([t.lead.x,t.lead.y,t.lead.z,0,1.5])
                events.append(("boom",None))
        elif t.slot:
            t.x=s*(170-52*a)
            t.y+=dt*8*math.cos(a*1.8)
            t.yaw=-s*1.83
            t.roll=-s*.5
            if not t.mark.dead and 2.8<a<4.4 and a>=t.fire:
                tracer(w,t,t.mark,True)
                events.append(("flyby",None))
                t.fire=a+.38
            if a>=4.4 and not t.mark.dead:
                t.mark.dead=True
                w.blasts.append([t.mark.x,t.mark.y,t.mark.z,0,1.3])
                events.append(("boom",None))
        else:
            t.x=s*(59*a-100)
            t.y+=dt*13*math.cos(2*a)
            t.yaw=s*1.38
            t.roll=s*.66*math.sin(2*a)
            if a>3.7:t.y+=24*dt
        t.dead=t.dead or a>5.4
        return
    if t.style=="lock":
        return
    if t.style=="battery":
        if not t.fire and d<245 and w.mission.cannons<6:
            w.throw(t,0,120)
            t.fire=1
    elif t.style=="carrier":
        t.x=s*(32-22*min(1,a/2))
        t.roll=s*.15*math.sin(3*a)
        t.z+=(w.speed-61)*dt
        if a>=2.15 and not t.fire:
            t.fire=1
            events.append(("flyby",None))
            for k in (-1,1):
                w.things.append(type(t)("drone",t.x+k*14,t.y,t.z-8,style="dart",
                    side=k,origin=t.x,radius=6,yaw=math.pi,roll=0,fire=0))
        if a>2.6:
            t.y+=40*dt
            t.x+=s*50*dt
        t.dead=a>4.6
    elif t.style=="dart":
        t.x=t.origin+s*(14+21*math.sin(a*2.3))
        t.roll=s*.9*math.cos(a*2.3)
        t.y=37-20*min(a,1)
        t.z+=(w.speed-95)*dt
        if not t.fire and a>.65:
            w.throw(t,9)
            t.fire=1
    elif t.style=="helix":
        angle=s*1.85*a+t.slot*math.tau/3
        t.x=31*math.cos(angle)
        t.y=29+19*math.sin(angle)
        t.roll=angle
        t.z+=(w.speed-78)*dt
        if t.slot==0 and not t.fire and d<190:
            w.throw(t,5)
            t.fire=1
    elif t.style=="raider":
        t.x=s*(48-22*a)
        t.y=24+8*math.sin(2*a)
        t.roll=s*.2
        t.z+=(w.speed-52)*dt
        if a>3.5:t.y+=40*(a-3.5)
        t.dead=a>4.25
    elif t.style=="link":
        t.z+=(w.speed-75)*dt
        if t.partner.dead or t.fire:
            t.x+=t.slot*dt*60
            t.roll=t.slot*1.1
            t.dead=abs(t.x)>110
        else:
            t.x=t.slot*max(23,48-16*a)
            t.y=25+9*math.sin(2*a)
            if a>=2.35:
                w.throw(t,0,135)
                for offset in (-24,24):
                    w.throw(t,0,135)
                    w.foe_shots[-1].vx+=offset
                t.fire=1
    elif t.style=="dive":
        t.x=s*(66-32*a)+t.slot*18
        t.y=19+49*(1-min(1,a/2.1))**2+max(0,a-2.4)**2*11
        t.roll=-s*.62*math.sin(2*a)
        t.yaw=math.pi+s*.44
        t.z+=12*dt
        if a>4.1:t.dead=True
        if t.slot==0 and not t.fire and 105<d<205 and .9<a<3.2:
            w.throw(t,6)
            t.fire=1
    elif t.style=="sweep":
        t.x=t.slot*(94-52*a)
        t.yaw=math.pi+t.slot*.95
        t.roll=t.slot*.72*math.cos(2*a)
        t.z+=26*dt
        if a>4.6:t.dead=True
        if not t.fire and 105<d<205 and 1<a<3.4:
            w.throw(t,8)
            t.fire=1
    elif t.style=="bomber":
        t.x=s*43*math.cos(a*.84)
        t.roll=s*.22*math.sin(a*.84)
        if t.fire<2 and d<295-t.fire*74 and d>150:
            w.spawn("mine",dict(x=t.x,y=17+t.fire*10),events)
            w.things[-1].z=t.z-7
            t.fire+=1
    elif t.style=="flak" and not t.fire and 130<d<225:
        w.throw(t,0,110)
        shot=w.foe_shots[-1]
        for sign in (-1,1):
            w.foe_shots.append(type(shot)(shot.x,shot.y,shot.z,shot.vx+sign*16,shot.vy,shot.vz))
        t.fire=1
