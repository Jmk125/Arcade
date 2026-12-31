"""Skippable threat reveals. The flight simulation stays still during camera cuts."""
import math
import pygame as pg
import view, dreams, dream_art, dream_mesh, twilight, neon_art, cloud_art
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


def advance(app,dt):
    t=app.reveal
    end=10.7 if app.stage==8 else 5.2 if app.stage==7 else 4.25
    cues=(1.3,2.7,4.7,6.7,8.7) if app.stage==8 else (1.4,3.1) if app.stage==7 else (1.4,)
    for cue in cues:
        if t<cue<=t+dt:app.audio.play("flyby")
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
        s.blit(pg.transform.scale(cloud_art.badge(k,int(t*9)%2),(93,99)),(370,70))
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


def draw(app):
    s,w,t,n=app.screen,app.world,app.reveal,app.stage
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
