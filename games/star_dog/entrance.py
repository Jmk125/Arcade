"""Skippable threat reveals. The flight simulation stays still during camera cuts."""
import math
from types import SimpleNamespace
import pygame as pg
import view, dreams, dream_art, dream_mesh, twilight, neon_art, cloud_art, thunder_art
from cloudbreak import NAMES, RADIO

INK=(10,12,34)
RED=(255,57,79)
GOLD=(255,209,89)
WHITE=(255,248,224)
TAGS=("ACORN ARTILLERY","EXPRESS FREIGHT","ORBITAL CLEANER","PRESSURE OVERLOAD",
      "MASTER OF MISDIRECTION","SECURITY PUZZLE","UNKNOWN LIFEFORM",
      "LORD OF THE COURT","FOUR ELITE INTERCEPTORS","NOCTURNAL INTERCEPTOR")


def ready(w):
    if w.state!="fly" or w.stage>=10 or w.boss_round!=1:return False
    if w.stage in (7,8):return bool(w.encounter and w.encounter.wave==2)
    return bool(w.boss and not w.boss.dead)


APPROACH=8.2                    # flying into the Cloudbreak storm
CHATTER=((.3,"baxter","Smooth flying. Not a cloud in our way."),
         (2.5,"ollie","Uh... who turned off the sun?"),
         (4.6,"penguin","That's no weather. Something is making it!"),
         (6.4,"lucy","Hold on tight. We're going in!"))


def storm_ahead(w):
    """The storm about to be flown into, if its approach has not been shown."""
    storm=getattr(w.encounter,"storm",None)
    return storm if w.state=="fly" and storm and not storm.shown else None


def approaching(app):
    return app.stage==8 and getattr(app.world.encounter,"storm",None) is not None


def advance(app,dt):
    t=app.reveal
    if approaching(app):
        for cue,name in ((.2,"flyby"),(3.1,"thunder"),(4.7,"thunder"),(5.9,"thunder"),(6.1,"flyby"),(7.2,"thunder")):
            if t<cue<=t+dt:app.audio.play(name)
        for start,_,_ in CHATTER:
            if t<start<=t+dt:app.audio.play("radio")
        skip=app.controls.pressed["fire"] or (len(app.world.players)>1 and app.partner.pressed["fire"])
        app.reveal=None if t+dt>=APPROACH or (skip and t>.35) else t+dt
        return
    end=10.7 if app.stage==8 else 5.2 if app.stage==7 else 4.25
    cues=(1.3,2.7,4.7,6.7,8.7) if app.stage==8 else (1.4,3.1) if app.stage==7 else (1.4,)
    for cue in cues:
        if t<cue<=t+dt:app.audio.play("flyby")
    if app.stage==4 and t<.63<=t+dt:app.audio.play('rupture')
    skip=app.controls.pressed["fire"] or (len(app.world.players)>1 and app.partner.pressed["fire"])
    app.reveal=None if t+dt>=end or (skip and t>.35) else t+dt


def ease(x):
    x=max(0,min(x,1))
    return x*x*(3-2*x)


def card(app,title,t,y=31):
    s=app.screen
    x=int(14-350*(1-ease(t*3)))
    width=app.fonts[22].render(title,True,WHITE).get_width()+25
    pg.draw.polygon(s,INK,[(x,y),(x+width+12,y),(x+width,y+25),(x,y+25)])
    s.fill(RED,(x,y,4,25))
    app.text(title,22,WHITE,(x+12,y+13),"midleft")
    for j in range(3):
        a=x+width+15+j*7
        pg.draw.line(s,GOLD,(a,y+2),(a-10,y+22),3)


def story(app):
    # Accent the current movie without adding another pause at checkpoints.
    n=app.stage
    if n==7:
        t=app.world.encounter.clock-5.7
        name="SIR WHISKERS"
    else:
        m=app.world.mission
        t=m.scene-{(11,2):3,(11,3):1.6,(12,5):4}.get((n,m.section),.45)
        name={(10,0):"THE GRAVEKEEPER",(10,1):"DREADNOUGHT",
              (11,1):"ADMIRAL QUACKERS",(11,2):"DEEP HUNTER",(11,3):"FINAL FORM",
              (12,2):"SANDWYRM",(12,5):"ANUBARK"}.get((n,m.section))
    if name and 0<t<2.45:card(app,name,t,36)


def squad(app,t):
    s=app.screen
    c=view.Camera()
    c.x=c.y=c.z=0
    cloud_art.backdrop(s,t*.12,146)
    view.begin_scene(c)
    for i in range(3):
        view.draw_model(s,c,cloud_art.island(i),(-100+i*88)-35*t,-39,155+i*38)
    if t<0:
        f=ease((t+1.3)/1.3)
        for i,who in enumerate(("lucy","baxter","ollie","penguin")):
            x=(0,-22,22,0)[i]
            view.draw_model(s,c,app.ships[who],x*(1+.8*f),(2,-4,-4,12)[i]*(1+f),
                            56+f*44+6*i,roll=x*.028*f,pitch=.12)
    elif t<1.4:
        for i,x in enumerate((-12,12,-34,34)):
            view.draw_model(s,c,cloud_art.fighter(i),x,3-i*1.8,240-142*t+i*12,
                            yaw=math.pi,roll=.23*math.sin(t*3+i))
    else:
        k=min(3,int((t-1.4)/2))
        f=(t-1.4-2*k)/2
        d=(-1,1,-1,1)[k]
        z=35+95*(1-ease(f*3))-34*ease((f-.80)*5)
        x=-4+d*(16*(1-ease(f*3))-29*ease((f-.76)*4.2))
        view.draw_model(s,c,cloud_art.fighter(k),x,1+1.6*math.sin(f*6),z,
                        yaw=math.pi+d*(.85-f*.78),pitch=-.28,roll=d*(.36-f*.7))
    view.end_scene(s,c)
    if t<0:
        card(app,"STAR DOG   /   BREAK FORMATION",t+1.3,176)
    elif t<1.4:
        card(app,"RED COLLAR SQUADRON",t,176)
    else:
        s.blit(cloud_art.badge(k,int(t*9)%2),(368,60))
        app.text(NAMES[k],18,GOLD,(416,159))
        card(app,("01   ACE","02   BANDIT","03   ROCKET","04   DUCHESS")[k],f*2,177)
        s.fill(INK,(0,222,480,26))
        app.text(RADIO[k],18,WHITE,(240,234))


def ambush(app,t):
    import court_art
    s=app.screen
    c=view.Camera()
    c.x,c.y,c.z=0,32,-152+14*t
    s.blit(court_art.sky(),(0,0))
    view.begin_scene(c)
    view.draw_model(s,c,court_art.throne(),0,25,30)
    for side in (-1,1):
        view.draw_model(s,c,court_art.tower(1),side*92,-22,28)
    for k in range(4):
        side=1 if k%2 else -1
        f=ease((t-(1.05 if k<2 else 2.65))/1.05)
        x=side*((125 if k<2 else 104)*(1-f)+(14 if k<2 else 32)*f)
        z=32*(1-f)+f*(c.z+(56 if k<2 else 80))-90*ease((t-4.54)/.7)
        view.draw_model(s,c,cloud_art.fighter(k),x,24 if k<2 else 43,z,
                        yaw=math.pi+side*(1-f),roll=side*.8*math.sin(f*math.pi),scale=1.45)
    view.end_scene(s,c)
    if t>1.4:card(app,"RED COLLAR   /   PALACE GUARD",t-1.4,186)
    s.fill(INK,(0,222,480,26))
    app.text("BAXTER   /   The throne's empty..." if t<2.6 else
             "OLLIE   /   Ambush! Two on each side!",18,WHITE,(240,235))


class Shot:
    """A level camera that can also place lightning."""
    focal,h,z=view.FOCAL,view.H,0

    def __init__(self,x=0,y=0):
        self.x,self.y=x,y

    def local(self,x,y,z):
        return x-self.x,y-self.y,z


def jet(s,u,v,r):
    """A small soft engine glow."""
    puff=pg.Surface((r*6,r*6))
    for k,tone in ((3,(44,12,34)),(2,(96,30,74)),(1,(190,80,150))):
        pg.draw.circle(puff,tone,(r*3,r*3),r*k)
    s.blit(puff,(int(u)-r*3,int(v)-r*3),special_flags=pg.BLEND_RGB_ADD)
    pg.draw.circle(s,(255,226,244),(int(u),int(v)),max(1,r//2))


def approach(app,t):
    """Clear skies, gathering cloud, lightning, then swallowed by the storm."""
    s=app.screen
    dark=ease((t-1.4)/4.2)
    strikes=((3.1,-150,430),(4.7,130,300),(5.9,-34,170),(7.2,60,190))
    flash=max([.18-(t-at) for at,_,_ in strikes if 0<=t-at<.18]+[0])
    jolt=max([1-(t-at)/.5 for at,_,_ in strikes[2:] if 0<=t-at<.5]+[0])
    c=Shot(math.sin(t*47)*1.4*jolt,math.cos(t*39)*jolt)
    cloud_art.backdrop(s,.04*t,132)
    thunder_art.sky(s,SimpleNamespace(dark=dark*thunder_art.thunderhead.DARK,flash=flash),.04*t,132,floor=False)
    view.begin_scene(c)
    for i in range(4):
        z=620-((t*62+i*170)%620)+60
        side=1 if i%2 else -1
        view.draw_model(s,c,thunder_art.dim(cloud_art.island,i,round(dark,1)),side*(120+22*i),-46,z)
    # storm banks rush past, more of them the deeper the pack flies
    for i in range(22):
        start=1.5+i*.22
        if t<start:continue
        z=560-(t-start)*175
        if z<30:continue
        side=1 if i%2 else -1
        view.draw_model(s,c,thunder_art.puff(i%3,max(1,round(9*dark))),side*(62+(i*37)%90),-42+(i*53)%110,z)
    for k,(at,x,z) in enumerate(strikes):
        if 0<=t-at<.34:
            thunder_art.glow(s,c,thunder_art.forked((x,190,z),(x*.8,-90,z),int((t-at)*22)+k*31),
                             thunder_art.BOLT,3 if z>200 else 4,1.2)
    for k,x in enumerate((-190,35,215)):
        if t>5.2 and (t*1.7+k*.6)%1.4<.5:
            thunder_art.glow(s,c,[thunder_art.jagged((x,-30,520),(x,260,520),int(t*16)+k,10,9)],thunder_art.CORE,1)
    surge=ease((t-6.3)/1.7)
    pack=("lucy","baxter","ollie","penguin")
    for i,who in enumerate(pack):
        x,y,z=((0,-3,66),(-31,3,86),(32,2,90),(4,16,122))[i]
        bob=math.sin(t*2.3+i*1.9)*1.6
        z+=surge*150
        view.draw_model(s,c,app.ships[who],x,y+bob+jolt*math.sin(t*23+i*2)*3,z,
                        roll=.07*math.sin(t*1.6+i)+jolt*.3*math.sin(t*17+i))
        for side in (-1,1):
            a=c.local(x+side*3,y+bob-1,z-7)
            u,v=240+c.focal*a[0]/a[2],c.h/2-c.focal*a[1]/a[2]
            view.effect(c,a[2],lambda u=u,v=v,r=max(2,round(330/a[2])):jet(s,u,v,r))
    view.end_scene(s,c)
    # the last cloud swallows the camera
    veil=ease((t-7.15)/.9)
    if veil:
        fog=pg.Surface(s.get_size())
        fog.fill((30,26,56))
        fog.set_alpha(int(255*veil))
        s.blit(fog,(0,0))
    flight_status(app)
    said=[line for line in CHATTER if line[0]<=t]
    if said:
        start,who,text=said[-1]
        app.radio_panel(who,text,t-start,6,view.H-66)
    app.text("FIRE  /  SKIP",16,WHITE,(432,259))


def flight_status(app):
    """The usual flying display, so the approach feels like part of the level."""
    w=app.world
    boss,w.boss=w.boss,None
    try:
        app.hud(True)
    finally:
        w.boss=boss
    pg.draw.rect(app.screen,(255,224,90),(view.W//2-60,12,120,4))


def draw(app):
    s,w,t,n=app.screen,app.world,app.reveal,app.stage
    if approaching(app):
        approach(app,t)
        return
    if n==7:
        ambush(app,t)
    elif n==8:
        squad(app,t-1.3)
    else:
        c=view.Camera()
        c.y,c.z=27,-110+18*t
        if n==0:app.scenery.draw(s,c)
        elif n==9:neon_art.backdrop(s,.16*t,145)
        else:dream_art.landscape(s,c,n,w.time+t)
        # Tight tracking shot, then cut wide and settle on the attack angle.
        f=ease((t-1.4)/1.65)
        close=t<1.4
        c.x,c.y,c.z=0,0,0
        x=32-38*t if close else -10+10*f
        z=66 if close else 212-80*f
        yaw=.7-.48*t if close else -.58*(1-f)
        view.begin_scene(c)
        if n==3:
            # The tanker overtakes the player's wing before pitching around.
            u=ease(t/3.45)
            view.draw_model(s,c,app.ships[w.players[0].who],-5,-7,47,roll=.18*math.sin(t*3))
            view.draw_model(s,c,dream_mesh.hull(3),76*(1-u),48*(1-u),-28+186*u,
                            yaw=math.pi*(1-ease((t-1.4)/1.65)),roll=-.48*math.sin(u*math.pi))
        elif n==4:
            # The ruined terrace stays still as the Shuffler breaks through it.
            f=ease((t-.45)/2.65)
            jolt=math.sin(t*53)*1.6*(1-f)
            c.z=-192+54*f
            c.y=13+jolt
            c.x=19*(1-f)
            y=-53+83*f
            view.draw_model(s,c,dream_mesh.hull(4),0,y,0)
            for side in (-1,0,1):
                view.draw_model(s,c,dream_mesh.part("cup",4),32*side,y,-3)
            for i in range(-9,10):
                h=5+5*math.cos(i*2.4)
                view.draw_model(s,c,view.box(0,0,0,19,55,18,(139,86,64)),i*17,h-27,-23)
                a=max(0,t-.63-.043*(i+9))
                view.draw_model(s,c,view.gem(0,0,0,10,7,8,(176,120,89)),i*(11+6*a),
                                h+4+a*(65+21*math.cos(i))-46*a*a,-30-14*a,roll=i+a*3)
            for side in (-1,1):
                for i in range(3):
                    view.draw_model(s,c,view.box(0,0,0,13,70,15,(158,99,69)),side*(68+23*i),i*9,12,roll=side*(.18+i*.14))
        elif 1<=n<=5:
            h=w.encounter.head
            c.x,c.y,c.z=h.x-x,h.y+(6 if close else 0),h.z-z
            dream_mesh.boss(s,c,w.encounter)
        elif n==0:
            view.draw_model(s,c,app.models["boss"],x,0,z,yaw=yaw,scale=1.6)
            for d in (-1,1):
                view.draw_model(s,c,app.models["paw"],x+d*31,-9+6*math.sin(t*5+d),z-10)
        elif n==6:
            model=twilight.animal(0,int(t*16)%20,t>2.7,False)
            view.draw_model(s,c,model,x,2*math.sin(t*10),z,yaw=2.6+yaw,scale=2.1)
        elif n==9:
            for d in (-1,1):
                view.draw_model(s,c,neon_art.tower(91),d*70,-49,215-t*30)
            view.draw_model(s,c,neon_art.owl(),x,5*math.sin(t*3),z,yaw=math.pi+yaw,
                            roll=.44*math.sin(t*2),scale=1.55)
        view.end_scene(s,c)
        if not close:card(app,dreams.STAGES[n][1],t-1.4,182)
        s.fill(INK,(0,222,480,26))
        app.text(TAGS[n] if not close else "SIGNAL DETECTED",18,GOLD,(240,235))
    s.fill(INK,(0,0,480,22))
    s.fill(INK,(0,248,480,22))
    s.fill(RED,(0,247,int(480*t/(10.7 if n==8 else 5.2 if n==7 else 4.25)),2))
    app.text("!!  HOSTILE CONTACT",16,GOLD,(12,11),"midleft")
    app.text(dreams.STAGES[n][0],16,WHITE,(466,11),"midright")
    app.text("FIRE  /  SKIP",16,WHITE,(240,259))
