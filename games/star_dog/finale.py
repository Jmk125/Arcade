"""Final blows between the simulation and each world's existing epilogue."""
import math
import pygame as pg
import view, flight_art, fireball, dream_art, dream_mesh, twilight
import court_art, cloud_art, neon_art, yard_art, storm_art, mirage_art

DURATION=3.55
IMPACT=1.24
# Subsystem failures walk from the edges to the core.
FUSES=((.03,-64,12),(.26,57,-9),(.51,-30,-26),(.71,37,26),(.89,5,-5))
GOLD=(255,203,75)
ICE=(82,238,255)
WHITE=(255,251,209)


def triggered(w,events):
    # The squid has its own rescue flyby, never show the Vacuum exploding.
    if w.rift and w.rift.phase=="escape":return False
    if w.stage==13:return any(name=="won" for name,_ in events)
    if w.stage<10:
        return any(name=="won" for name,_ in events)
    # Do not rerun the shot on entry to the following checkpoint movie.
    return (w.state=="fly" and not w.mission.scene and w.encounter is not None and w.encounter.remaining<=0
            and w.mission.section in {10:(4,),11:(3,),12:(5,8)}[w.stage])


def advance(app,dt,skip):
    before=app.finale_time
    t=app.finale_time=before+dt
    w=app.world
    for cue,_,_ in FUSES:
        if before<cue<=t:app.audio.play("rupture")
    if before<IMPACT<=t:
        app.audio.play("detonate")
        if w.stage==11:app.audio.play("squeak")
    if before<1.88<=t and w.state=="won":
        app.audio.start_music("victory")
    if t>=DURATION or (skip and t>.45):
        if w.state=="won":
            app.audio.start_music("victory")
        if w.stage==13:
            app.ending_time=0
            app.audio.stop_music()
            app.go("credits")
        elif w.stage<10 and w.stage!=6:
            app.go("over")
        else:
            app.go("play")


def subject(app,t):
    n=app.stage
    if n==13:
        from edge_art import sabre
        return sabre(),4.4,math.pi
    if n==0:return app.models["boss"],2.2,0
    if n<=5:return dream_mesh.hull(n),1,0
    if n==6:return twilight.animal(2,int(t*16)%20,True,False),2.1,2.6
    if n in (7,8):return cloud_art.fighter(app.world.encounter.last_ace),4.1,math.pi
    if n==9:return neon_art.owl(),1.45,0
    if n==10:return view.gem(0,0,0,18,18,18,ICE,9)+view.ring(GOLD,34,4,32),1,0
    if n==11:return storm_art.duck(3),.83,math.pi
    if app.world.mission.section==5:return mirage_art.mouth(),1.3,math.pi
    return mirage_art.jackal(True),1.17,0


def flare(s,x,y,r,warm=True):
    if r<=0:return
    glow=pg.Surface((2*r+1,2*r+1))
    for j in range(12,0,-1):
        a=int(146*(1-j/13)**2)
        pg.draw.circle(glow,(a,a//2,a//6) if warm else (a//4,a//2,a),(r,r),max(1,j*r//12))
    s.blit(glow,(x-r,y-r),special_flags=pg.BLEND_RGB_ADD)


def cascade(s,t,x=240,y=130,magic=False):
    """Burst, debris and expanding pressure fronts in cinematic screen space."""
    for start,dx,dy in FUSES:
        age=t-start
        if 0<=age<.68:
            diameter=round(60+age*89)
            sprite=pg.transform.scale(fireball.burst(int(age*34)),(diameter,diameter))
            s.blit(sprite,sprite.get_rect(center=(x+dx,y+dy)))
    age=t-IMPACT
    if age<0:
        if age>-.34:
            r=round(-age*300)
            pg.draw.circle(s,WHITE,(x,y),r,2)
            flare(s,x,y,105-r,not magic)
        return
    for j in range(3):
        f=age-j*.1
        if 0<f<.89:
            r=round(11+f*410)
            h=round(r*(.68 if j==0 else .24))
            pg.draw.ellipse(s,(ICE if magic else GOLD,WHITE,(250,119,58))[j],
                            (x-r,y-h,r*2,h*2),max(1,int(6-8*f)))
    for i in range(46):
        a=i*2.4
        dx,dy=math.cos(a),math.sin(a)
        travel=(98+i%9*32)*age
        u=x+dx*travel
        v=y+dy*travel*.76+age*age*70
        size=max(1,int((7+i%4)*(1-age*.65)))
        if magic:
            pg.draw.line(s,WHITE,(u-size,v),(u+size,v),2)
            pg.draw.line(s,ICE,(u,v-size),(u,v+size),2)
        else:
            color=(GOLD,(252,101,40),WHITE)[i%3]
            pg.draw.line(s,color,(u-dx*size*3,v-dy*size*2),(u,v),2)
            if i%3==0:
                pg.draw.polygon(s,(51,35,54),[(u-size,v),(u,v+size),(u+size*2,v-size)])
    for j in range(17):
        a=j*2.4
        f=age-(j%5)*.115
        if not 0<=f<1.16:continue
        spread=math.sqrt(f)*(50+j%4*25)
        center=(round(x+math.cos(a)*spread),round(y+math.sin(a)*spread*.52-27*f*f))
        size=int((168-j%4*20)*(1-.23*f))
        sprite=pg.transform.scale(fireball.burst(int(f*20)),(size,size))
        s.blit(sprite,sprite.get_rect(center=center))
    flare(s,x,y,max(0,round(190-age*150)),not magic)
    if age<.22:
        bright=int(224*(1-age/.22)**2)
        s.fill((bright,bright,bright),special_flags=pg.BLEND_RGB_ADD)


def draw(app):
    s,w,t=app.screen,app.world,app.finale_time
    n=w.stage
    c=view.Camera()
    c.y,c.z=28,-120+t*8
    if n==0:app.scenery.draw(s,c)
    elif n==7:s.blit(court_art.sky(),(0,0))
    elif n==8:cloud_art.backdrop(s,t*.07,143)
    elif n==13:
        from edge_art import stars
        s.fill((4,4,19))
        for i,(x,y,z) in enumerate(stars()):
            if z>0:
                s.fill(ICE if i%5==0 else (106,105,162),((240+240*x+t*4)%480,135+135*y,1,1))
    elif n==9:neon_art.backdrop(s,t*.07,162)
    else:dream_art.landscape(s,c,n,w.time+t)
    age=t-IMPACT
    shake=9*max(0,1-abs(age)*2.7)+2*max(0,1-t)
    dx,dy=round(shake*math.sin(t*92)),round(shake*math.cos(t*64))
    if age<.08:
        model,scale,yaw=subject(app,t)
        c.y=0
        c.z=-152+44*math.sin(t*1.16)
        view.draw_model(s,c,model,dx*.4,dy*.4,0,yaw=yaw+.38-.55*t,
                        pitch=.1*math.sin(4*t),roll=.18*math.sin(t*4)*t,
                        scale=scale,tint=WHITE if -.12<age else None)
        if n==4:
            view.draw_model(s,c,dream_mesh.part("orb",4),0,0,-10,scale=1.7,yaw=t*5)
    cascade(s,t,240+dx,131+dy,n in (6,7,10,12,13))
    if age>.54:
        c.y=0
        c.z=-90
        for j,p in enumerate(w.players):
            if not p.lives:continue
            f=age-.54-j*.24
            if f<0:continue
            sign=1 if j else -1
            x=sign*(5+24*f)
            y=-6-10*math.sin(2.6*f)
            z=58-90*f
            flare(s,round(240+300*x/max(1,z-c.z)),round(135-300*y/max(1,z-c.z)),22,False)
            view.draw_model(s,c,app.ships[p.who],x,y,z,yaw=math.pi-sign*.28,
                            roll=sign*(.35+f*2.4),pitch=-.15,scale=1.5)
    bar=round(18*min(1,t*6))
    s.fill(flight_art.INK,(0,0,480,bar))
    s.fill(flight_art.INK,(0,270-bar,480,bar))
    if age>1.1 and w.state=="won":
        app.text("MISSION COMPLETE",22,GOLD,(240,261))
    if t>DURATION-.26:
        a=int(255*min(1,(t-DURATION+.26)/.26))
        s.fill((a,a,a),special_flags=pg.BLEND_RGB_SUB)
