'''Chase cameras for the free-flight royal court.'''
import math
from functools import lru_cache
import pygame as pg
import terrain
import view
import dreams
import fireball,flight_art
import laser_art
import cloud_art,edge_art
import neon_art
import yard_art,storm_art,mirage_art
import court_art as art
from catharsis import aim,pos,along,RADIUS,NAMES,TIPS,TURN_TIME,ship_pose
from flight_art import ICE,GOLD,WHITE,INK,STEEL
from twilight import limb

D=pg.draw
PINK=(255,92,125)


class Chase:
    split=False
    def __init__(self,p,height):
        self.h=height
        self.hud_tilt=0.
        self.focal=208 if height==270 else 150
        self.sn,self.cs=math.sin(p.heading),math.cos(p.heading)
        self.sp,self.cp=math.sin(p.pitch),math.cos(p.pitch)
        back=52 if height==270 else 56
        up=14 if height==270 else 11
        if p.edge:
            lift=math.sin(math.pi*p.edge/TURN_TIME)
            back+=19*lift
            up-=10*lift
        x,y,z=along(p,-back)
        self.x=x-up*self.sp*self.sn
        self.y=y+up*self.cp
        self.z=z-up*self.sp*self.cs
        self.up=up
        self.back=back

    def local(self,x,y,z):
        x,y,z=x-self.x,y-self.y,z-self.z
        f=x*self.sn+z*self.cs
        return x*self.cs-z*self.sn,y*self.cp-f*self.sp,f*self.cp+y*self.sp

    def project(self,x,y,z):
        u,v,d=self.local(x,y,z)
        if d<5:
            return None
        k=self.focal/d
        return view.tilt_point((240+u*k,self.h/2-v*k,k),self.hud_tilt,self.h)


def line(s,c,a,b,col,width=1):
    # Clip the beam itself when one end passes behind the chase camera.
    a,b=c.local(*a),c.local(*b)
    if a[2]>b[2]:a,b=b,a
    if b[2]<=4:return
    if a[2]<4:
        t=(4-a[2])/(b[2]-a[2])
        a=(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),4)
    x,y=240+c.focal*a[0]/a[2],c.h/2-c.focal*a[1]/a[2]
    u,v=240+c.focal*b[0]/b[2],c.h/2-c.focal*b[1]/b[2]
    depth=(a[2]+b[2])*.5
    length=math.hypot(u-x,v-y)
    if length<1 or getattr(c,"faces",None) is None:
        view.effect(c,depth,lambda:D.line(s,col,(x,y),(u,v),width))
        return
    dx,dy=(v-y)*width/(2*length),(x-u)*width/(2*length)
    c.faces.append((depth,[(x+dx,y+dy,1/a[2]),(u+dx,v+dy,1/b[2]),
                           (u-dx,v-dy,1/b[2]),(x-dx,y-dy,1/a[2])],col))


def floor(s,c,p,e,add):
    night=e.life==7 and not e.flash
    horizon=round(c.h*.5+c.focal*math.tan(p.pitch))
    s.fill((14,10,39))
    if night:
        if e.w.stage==13:
            for j in range(16):
                a=j*math.pi/8
                line(s,c,(0,0,0),(345*math.sin(a),0,345*math.cos(a)),(58,36,96))
        return
    shift=int(p.heading*480/math.pi)%480
    for x in (-shift,480-shift):
        s.blit(art.sky(),(x,horizon-148))
    if horizon<c.h:
        s.fill((40,22,65),(0,max(0,horizon),480,c.h-max(0,horizon)))
    terrain.draw(s,c,e.stage)
    for j in range(36):
        a=j*math.tau/36
        b=(j+1)*math.tau/36
        u,v=math.sin(a),math.cos(a)
        for r in (55,120,185,255,RADIUS):
            line(s,c,(u*r,0,v*r),(math.sin(b)*r,0,math.cos(b)*r),GOLD if r==RADIUS else art.PURPLE,2)
        if j%3==0:
            line(s,c,(u*30,0,v*30),(u*RADIUS,0,v*RADIUS),STEEL)
        if j%2==0:
            add(art.tower(j%3),u*293,0,v*293,yaw=a)
            col=(ICE,GOLD,PINK)[j//12]
            add(view.gem(0,0,0,7,20,7,col,5),u*293,84,v*293)
        line(s,c,(u*RADIUS,0,v*RADIUS),(u*RADIUS,106,v*RADIUS),art.PURPLE)
        line(s,c,(u*RADIUS,106,v*RADIUS),(math.sin(b)*RADIUS,106,math.cos(b)*RADIUS),PINK)
    add(art.throne(),0,32,289)
    if e.flash>.9 and e.life==7:
        D.lines(s,WHITE,False,[(184,0),(206,34),(191,32),(222,66)],3)


@lru_cache(maxsize=2)
def trail_layer(size):
    return pg.Surface(size,pg.SRCALPHA)


def exhaust(s,c,p,now):
    """Project both engine paths from the pilot's flight history."""
    paths=[[],[]]
    samples=[(now,pos(p),ship_pose(p),p.speed)]
    for sample in reversed(p.wake):
        if now-sample[0]>.58:
            break
        samples.append(sample)
    for stamp,(x,y,z),(yaw,pitch,roll),speed in samples:
        age=now-stamp
        sn,cs=math.sin(yaw),math.cos(yaw)
        sp,cp=math.sin(pitch),math.cos(pitch)
        sr,cr=math.sin(roll),math.cos(roll)
        # A little exhaust velocity keeps the flame visible even at a hover.
        d=-4.5-17*age
        for path,side in zip(paths,(-2.4,2.4)):
            a,b=side*cr-.1*sr,-.1*cr-side*sr
            f=d*cp-b*sp
            u=c.project(x+a*cs+f*sn,y+b*cp+d*sp,z+f*cs-a*sn)
            if not u or u[2]>c.focal/10:
                path.append(None)
                continue
            fade=(1-age/.58)**1.3
            radius=min(7,u[2])*(1.16 if speed>85 else .88)*fade
            path.append((u[:2],radius,fade))
    layer=trail_layer(s.get_size())
    layer.fill((0,0,0,0))
    for scale,color,alpha in ((2.1,(255,14,126),75),(1.1,(255,28,152),246),
                              (.58,(255,135,220),255),(.26,(255,246,255),255)):
        for path in paths:
            last=None
            for node in reversed(path):
                if node:
                    point,r,fade=node
                    width=max(1,round(2*r*scale))
                    tint=(*color,round(alpha*fade))
                    if last:
                        D.line(layer,tint,last,point,width)
                    if width>2:
                        D.circle(layer,tint,point,width//2)
                    last=point
                else:
                    last=None
    s.blit(layer,(0,0))


def scene(app,s,c,p,e):
    h=e.head
    n=e.life
    view.begin_scene(c)
    queue=[]
    def add(model,x,y,z,pilot=None,**kw):
        u,v,d=c.local(x,y,z)
        r=view.radius(model)*abs(kw.get("scale",1))
        sx,sy=240/c.focal,c.h*.5/c.focal
        if (d+r>4 and abs(u)<=d*sx+r*math.hypot(1,sx)
                and abs(v)<=d*sy+r*math.hypot(1,sy)):
            queue.append((d,model,x,y,z,kw,pilot))
    endgame=e.w.stage==13
    duel=endgame and n==9
    if duel:
        edge_art.deep_space(s,c)
        ace=e.weak
        add(edge_art.sabre(),*pos(ace),yaw=ace.heading,pitch=ace.pitch,roll=ace.roll,
            scale=1.65,tint=WHITE if ace.flash else None)
        points=[pos(ace)]+ace.trail
        for j,(a,b) in enumerate(zip(points,points[1:])):
            line(s,c,a,b,PINK if j<12 else (121,57,173),max(1,5-j//6))
        if hasattr(ace,"last_volley"):
            laser_art.muzzle(s,c,ace,*pos(ace),ace.heading,ace.pitch)
    elif endgame and e.w.mission.section in (1,3):
        edge_art.space_fight(s,c,p,e,add,line)
        for a in getattr(e,"allies",[]):
            if a.lives and math.dist(pos(p),pos(a))>15:
                add(app.ships[a.who],*pos(a),pilot=a,yaw=a.heading,pitch=a.pitch,roll=a.roll)
    elif endgame and e.w.mission.section==9:
        edge_art.nightmare(s,c,p,e,add,line)
    elif e.stage==12:
        mirage_art.arena(s,c,p,e,add,line)
    elif e.stage==11:
        storm_art.arena(s,c,p,e,add,line)
    elif e.stage==10:
        yard_art.arena(s,c,p,e,add,line)
    elif e.stage==9:
        neon_art.arena(s,c,p,e,add,line)
    elif getattr(e,"squadron",False):
        if e.stage==7:
            floor(s,c,p,e,add)
            cloud_art.fighters(s,c,e,add,line)
        else:
            cloud_art.arena(s,c,p,e,add,line)
        for a in e.allies:
            if a.lives and math.dist(pos(p),pos(a))>15:
                add(app.ships[a.who],*pos(a),pilot=a,yaw=a.heading,pitch=a.pitch,
                    roll=a.roll,tint=WHITE if a.flash else None,scale=1.22)
    else:
        floor(s,c,p,e,add)
    if n==2:
        for m in e.mines:
            add(view.mine(),*m,yaw=e.clock,scale=2)
        for pilot in e.w.players:
            if not pilot.lives or not pilot.dot:
                continue
            active=pilot is e.w.players[e.focus]
            end=e.lock if active and e.lock else pilot.dot
            line(s,c,pos(pilot),end,art.RED if active else ICE,2)
            add(view.gem(0,0,0,4,4,4,art.RED if active else ICE),*end)
    for i,other in enumerate(e.w.players):
        if other!=p and other.lives and math.dist(pos(p),pos(other))>15:
            yaw,pitch,roll=ship_pose(other)
            add(app.ships[other.who],*pos(other),pilot=other,yaw=yaw,pitch=pitch,roll=roll)
        if other.bomb:
            laser_art.bomb(s,c,other.bomb)
    if getattr(e,"squadron",False):
        for enemy in e.parts:
            if not enemy.dead and hasattr(enemy,"last_volley"):
                laser_art.muzzle(s,c,enemy,*pos(enemy),enemy.heading,enemy.pitch)
    # A pouncing cat can be between the pilot and the chase camera. Keep
    # the attack lane visible but leave the foreground clear of its mesh.
    behind=endgame and n and c.local(*pos(h))[2]<c.back-5
    if endgame and n and not duel and e.phase=="fight":
        if e.rush:
            start,end=e.rush
            for j in range(0,16,2):
                def point(f):
                    return tuple(a+(b-a)*f/16 for a,b in zip(start,end))
                line(s,c,point(j),point(j+1),PINK,3)
            add(view.ring(PINK,29,2),*end,yaw=e.yaw)
        if n in (8,9) and e.rush:
            for j,(_,a) in enumerate(e.trail[:-1]):
                line(s,c,a,e.trail[j+1][1],PINK if n==8 else ICE,j+1)
        for part in e.parts:
            if part.role=="bell" and not behind and (n!=7 or e.flash):
                add(view.gem(0,0,0,7,8,7,GOLD if part.radius else STEEL),*pos(part),yaw=e.clock,
                    tint=WHITE if part.flash else None)
    if e.stage==7 and n and e.phase=="fight" and n!=4 and not duel and not behind:
        if n==7 and not e.flash:
            for sign in (-1,1):
                x=h.x+sign*8*math.cos(e.yaw)
                z=h.z-sign*8*math.sin(e.yaw)
                add(view.gem(0,0,0,4,3,3,art.MINT),x,h.y+10,z)
        else:
            expression="open" if e.open or n==9 else "wide" if n==2 else "normal"
            if endgame:
                form=e.w.mission.section-7
                add(edge_art.emperor(form,expression),*pos(h),yaw=e.yaw,scale=1.55 if form==2 else 1)
                if form==0:add(art.throne(),*e.local(0,-9,17),yaw=e.yaw)
                if form==1:
                    for j in range(4):
                        stride=math.sin(10*e.clock+(j%2+j//2)*math.pi)
                        add(art.paw(),*e.local((-1)**j*12,-17+4*stride,(j//2)*25-8+stride*7),
                            yaw=e.yaw,scale=.75)
            else:add(art.cat(expression,n!=9,False,n==9),*pos(h),yaw=e.yaw)
            prev=pos(h)
            for j in range(6):
                u=17+j*2.4+4*math.sin(4*e.clock+j*.6)
                point=(h.x+u*math.cos(e.yaw)+6*math.sin(e.yaw),h.y-20+j*6,
                       h.z-u*math.sin(e.yaw)+6*math.cos(e.yaw))
                if j:
                    add(limb((0,0,0),tuple(a-b for a,b in zip(point,prev)),3,3,art.RUST if j%2 else art.ORANGE),*prev)
                prev=point
            if n in (1,9):
                for side in (-1,1):
                    if n==1 and not any(t.side==side for t in e.parts):
                        continue
                    tip=e.paw(side)
                    add(limb((0,0,0),tuple(a-b for a,b in zip(tip,pos(h))),7,5,art.ORANGE),*pos(h))
                    add(art.paw(),*tip,yaw=e.yaw)
    for t in e.parts:
        if t.dead:
            continue
        if t.role=="box":
            add(art.cat("wide",False,True) if endgame else art.carton(False),*pos(t),scale=.68 if endgame else 1,
                yaw=math.atan2(t.x,t.z) if endgame else 0,tint=WHITE if t.flash else None)
            if t==e.correct and math.sin(5*e.clock)>-.2:
                for side in (-1,1):
                    add(art.ear(side*6,0,0,art.ORANGE),t.x,t.y+(16 if endgame else 10)+3*math.sin(5*e.clock),t.z,roll=.13*math.sin(12*e.clock))
        elif t.role=="hair":
            add(art.hair(),*pos(t),roll=e.clock*6)
        elif t.role=="knot":
            add(art.mouse() if endgame else art.yarn(),*pos(t),roll=0 if endgame else e.clock,scale=1.65 if endgame else 1)
            line(s,c,pos(t),pos(h),PINK,2)
            a=c.project(*pos(t))
            if a:
                D.circle(s,PINK,a[:2],round(30*a[2]*e.web),1)
    for shot in e.w.foe_shots:
        if getattr(shot,"laser",False):
            end=tuple(a-v*.105 for a,v in zip(pos(shot),shot.velocity))
            a,b=c.project(*pos(shot)),c.project(*end)
            view.effect(c,c.local(*pos(shot))[2],lambda a=a,b=b,l=4 if getattr(shot,"damage",11)>11 else 3:laser_art.hostile(s,a,b,l))
        elif hasattr(shot,"seek") and e.stage==11:
            end=tuple(a-v*.15 for a,v in zip(pos(shot),shot.velocity))
            line(s,c,end,pos(shot),GOLD,3)
            add(view.gem(0,0,0,4,4,5,PINK),*pos(shot))
        elif getattr(shot,'scrap',False):
            add(yard_art.scrap(),*pos(shot),roll=e.clock*5,yaw=e.clock*3)
        else:
            add(view.gem(0,0,0,4,4,4,PINK),*pos(shot))
    for blast in e.w.blasts:
        fireball.draw(s,c,blast)
    for d,model,x,y,z,kw,pilot in queue:
        view.draw_model(s,c,model,x,y,z,**kw)
        if pilot is not None:
            laser_art.muzzle(s,c,pilot,*pos(pilot),kw["yaw"],kw["pitch"])
            view.effect(c,d-5,lambda pilot=pilot:exhaust(s,c,pilot,e.w.time))
    for shot in e.w.shots:
        length=(0,.024,.026,.031,.035)[shot.level]
        end=tuple(a-v*length for a,v in zip(pos(shot),shot.velocity))
        if shot.level==1:
            line(s,c,end,pos(shot),ICE,3)
            line(s,c,end,pos(shot),WHITE)
        else:
            a,b=c.project(*pos(shot)),c.project(*end)
            view.effect(c,c.local(*pos(shot))[2],lambda a=a,b=b,l=shot.level:laser_art.bolt(s,a,b,l))
    view.end_scene(s,c)
    # Draw the craft in camera coordinates so the chase offset stays fixed through a roll.
    k=c.focal/c.back
    shipcam=view.Camera()
    shipcam.x=0
    shipcam.z=-view.FOCAL/k
    shipcam.y=(c.h/2-135)/k+c.up
    if p.edge:
        yaw,pitch,roll=ship_pose(p)
        view.draw_model(s,c,app.ships[p.who],*pos(p),yaw=yaw,pitch=pitch,roll=roll)
        exhaust(s,c,p,e.w.time)
    elif p.safe<1 or int(app.t*12)%2:
        view.draw_model(s,shipcam,app.ships[p.who],0,0,0,roll=p.roll)
        exhaust(s,c,p,e.w.time)
        laser_art.muzzle(s,shipcam,p,0,0,0,0,0)
    if not p.edge:
        flight_art.maneuver(s,p,240,c.h/2+c.up*k,k)
    for t in e.parts:
        if e.stage==9 and (t is not e.owl or not e.found or neon_art.blocked(pos(p),pos(t))):continue
        if not t.dead and t.radius and t.role not in ("box","hair"):
            a=c.project(*pos(t))
            if a:
                D.circle(s,ICE,a[:2],max(5,int(t.radius*a[2])),1)


def overlay(app,s,c,p,e,i,top):
    def label(txt,x,y,col=WHITE,size=16):
        arrow=txt in (">>","<<") or txt.endswith(" M >") or txt.startswith("< ")
        if arrow:y=max(y,58)                     # stay clear of the corner panels
        elif y in (30,31,32,40,49):y+=28 if c.split else 10   # and of the level header
        if c.split:
            if x==39:x,y=159,c.h-81
            if x<120 or x>=360:
                if not arrow and txt!="REAR":return
            half=app.fonts[size].size(txt)[0]//2
            if half>116:
                img=app.fonts[size].render(txt,True,col)
                s.blit(pg.transform.scale(img,(230,img.get_height())),(125,int(y)-img.get_height()//2))
                return
            x=max(124+half,min(356-half,x))
        app.text(txt,size,col,(x,y+top))
    if p.edge:
        label("U-TURN" if p.manual_turn else "RETURN TO BATTLE",240,40,GOLD)
        width=round(100*(1-p.edge/TURN_TIME))
        s.fill(INK,(0,c.h-8,480,8))
        s.fill(ICE,(190,c.h-6,width,2))
        return
    if e.w.state=="fly" and e.phase=="fight" and e.life!=2:
        end,locked=e.firing_line(p)
        distance=max(1,math.dist(pos(p),end))
        for depth,r in ((60,6),(180,4)) if c.h==270 else ((45,4),(195,3)):
            point=tuple(a+(b-a)*depth/distance for a,b in zip(pos(p),end))
            marker=c.project(*point)
            if marker:
                u,v=round(marker[0]),round(marker[1])
                D.rect(s,(90,255,150) if not i else GOLD,(u-r,v-r,2*r+1,2*r+1),1)
                if locked:D.circle(s,art.RED,(u,v),1)
    x,y=(159,c.h-81) if c.split else (39,c.h-41)
    D.circle(s,INK,(x,y),32)
    D.circle(s,STEEL,(x,y),32,1)
    for a in (-.73,.73):
        D.line(s,STEEL,(x,y),(x+30*math.sin(a),y-30*math.cos(a)))
    def blip(point,tone,r):
        d,angle,_=aim(p,point)
        distance=min(29,d*29/getattr(e,"radius",RADIUS))
        D.circle(s,tone,(x+math.sin(angle)*distance,y-math.cos(angle)*distance),r)
    for other in e.w.players:
        if other!=p and other.lives:
            blip(pos(other),(GOLD,ICE)[i],3)
    if e.stage==13:
        for t in e.parts:
            if t.dead:continue
            col=PINK if t.role=="generator" else GOLD
            blip(pos(t),col,4)
            u=c.project(*pos(t))
            if u:
                label(t.role.upper(),u[0],u[1]-15*u[2],col)
        return
    if e.stage==12:
        mirage_art.hud(s,c,p,e,label,blip)
        return
    if e.stage==11:
        storm_art.hud(s,c,p,e,label,blip)
        return
    if e.stage==10:
        yard_art.hud(s,c,p,e,label,blip)
        return
    if e.stage==9:
        neon_art.hud(s,c,p,e,label,blip)
        # Radar is pilot-relative. World north (+Z) rotates opposite the ship.
        nx,ny=round(x-32*math.sin(p.heading)),round(y-32*math.cos(p.heading))
        D.circle(s,INK,(nx,ny),7)
        D.circle(s,ICE,(nx,ny),7,1)
        label("N",nx,ny,WHITE)
        if not c.split and app.radio.now and e.w.state=="fly":
            who,text=app.radio.now
            compact=c.h<200
            app.radio_panel(who,text,app.radio.t,82,top+c.h-(41 if compact else 66),compact)
        return
    if getattr(e,"squadron",False):
        cloud_art.hud(s,c,p,e,label,blip)
        if not c.split and e.remaining and e.transmission and e.clock<e.transmission[2]:
            who,line,_=e.transmission
            compact=c.h<200
            app.radio_panel(who,line,e.clock-e.radio_start,76,top+c.h-(41 if compact else 66),compact)
        return
    if e.w.stage==13 and e.phase=="fight":
        if e.rush:
            blip(e.rush[1],PINK,3)
        for part in e.parts:
            if part.dead or part.role not in ("bell","mouth","paw","knot","fighter") or not part.radius:continue
            q=c.project(*pos(part))
            if q and q[2]<5:
                u,v,k=q
                r=max(6,round(k*part.radius))
                for sign in (-1,1):
                    D.lines(s,WHITE if part.flash else GOLD,False,
                            [(u+sign*r,v-4),(u+sign*(r+3),v),(u+sign*r,v+4)],2)
    for t in e.parts:
        if t.radius and t.role in ("box","knot","hair"):
            blip(pos(t),GOLD,2)
    for m in e.mines:
        blip(m,art.RED,3)
    destination=pos(e.head)
    if e.life==2 and e.mines:
        destination=min(e.mines,key=lambda m:abs(aim(p,m)[1]))
    elif e.life in (4,5) and e.parts:
        destination=pos(min(e.parts,key=lambda t:abs(aim(p,pos(t))[1])))
    if e.w.stage==13 and e.life in (1,3,6,7,8,9):
        live=[t for t in e.parts if t.radius and t.role!="hair" and not t.dead]
        if live:destination=pos(min(live,key=lambda t:abs(aim(p,pos(t))[1])))
    if e.life!=4:
        blip(pos(e.head),PINK,4)
    D.polygon(s,WHITE,[(x,y-4),(x-3,y+3),(x+3,y+3)])
    d,angle,elev=aim(p,destination)
    if abs(angle)>.65 or abs(elev)>.24:
        u=clamp_screen(240+angle*200,88,450)
        v=clamp_screen(c.h/2-elev*150,40,c.h-28)
        label(("< " if angle<-.2 else "")+str(int(d))+" M"+(" >" if angle>.2 else ""),u,v,PINK)
        if abs(elev)>.14:
            sign=-1 if elev>0 else 1
            D.polygon(s,PINK,[(u-4,v+sign*9),(u+4,v+sign*9),(u,v+sign*14)])
    state=e.mode
    if e.life==2:
        state="P%d  %s"%(e.focus+1,"LOCK" if e.lock else "AIM AT RED")
    if e.phase=="shift":
        state="LIFE LOST!"
    if e.w.stage==13 and e.life==9 and state=="ON YOUR SIX" and i!=e.focus:
        state="ON P%d" % (e.focus+1)
    label(state,240,30,PINK if state in ("ROLL NOW","ON YOUR SIX") else GOLD)
    dist,off,_=aim(p,pos(e.head))
    if not c.split and e.phase=="fight" and abs(off)>2.26 and dist<120 and e.life not in (4,7):
        s.set_clip((345,52,127,43))
        s.fill(INK)
        cam=view.Camera()
        cam.y=-5
        cam.x=-65
        cam.z=-116
        scale=.83-min(120,dist)*.004
        rear=edge_art.emperor(e.w.mission.section-7,"wide") if e.w.stage==13 else art.cat("wide")
        if e.w.stage==13 and e.life==9:
            rear=edge_art.sabre()
            scale*=2
            cam.y=-17
        view.draw_model(s,cam,rear,(math.pi-abs(off))*14*(1 if off<0 else -1),14-8*scale,0,scale=scale,yaw=math.pi if e.life==9 and e.w.stage==13 else 0)
        s.set_clip(None)
        label("REAR",367,60,ICE)
    if e.life==1 and e.clock<4:
        label("Y/LT/RT BRAKE   X BOOST   X+BRAKE U-TURN",240,c.h-34,ICE)
    if e.w.stage==13 and e.life==9:
        if not c.split and e.duel_radio:
            start,who,msg=e.duel_radio
            if e.clock-start<2.45:
                compact=c.h<200
                app.radio_panel(who,msg,e.clock-start,76,top+c.h-(40 if compact else 64),compact)
        return
    tip=TIPS[e.life-1]
    if e.w.stage==13:
        tip={1:"Shoot the paws. Roll through the swipe!",
             2:"Point at a mine. Hold it until he leaps!",
             3:"Avoid the wells. Shoot the open mouth!",
             7:"Track the eyes. Shoot the gold bell!",
             8:"Dodge the pink line. Turn and hit the bell!",
             4:"Find the twitching ears. Shoot the real cat!",5:"Destroy all four armored mice!",
             6:"Change altitude. Fire after the sweep!",9:"WHISKERS   /   ROLL THROUGH LASER BURSTS"}.get(e.life,tip)
    if c.h>140:
        s.fill(INK,(74,c.h-21,406,21))
        label(tip,277,c.h-10)
    elif e.clock<3.5:
        label(tip,259,c.h-9)
    if c.h<140 and i==0:
        D.line(s,STEEL,(0,c.h-1),(479,c.h-1))


def clamp_screen(x,a,b):
    return round(max(a,min(b,x)))


def heading(e):
    """The level's name, then either a progress bar (0-1) or a short count."""
    w=e.w
    if e.stage==13:return "SHIELDS  %d / 3"%(3-e.remaining),None,GOLD
    if e.stage in (10,11,12):
        art_module={10:yard_art,11:storm_art,12:mirage_art}[e.stage]
        tone=mirage_art.TEAL if e.stage==12 and e.section>=6 else art.RED
        return art_module.NAMES[e.section],e.remaining/e.total,tone
    if e.stage==9:return "NIGHT OWL",w.boss_health(),PINK
    if getattr(e,"squadron",False):
        if getattr(e,"storm",None):return "THUNDERHEAD","GENERATORS %d/5"%e.storm.down(),GOLD
        if e.wave==2:return "RED COLLAR","%d ACE%s"%(e.remaining,"" if e.remaining==1 else "S"),GOLD
        return "SKY PATROL","%d PATROL"%(e.remaining-4),GOLD
    if e.stage==7 and e.life:
        name={3:"GRAVITY",4:"SHADOWS",5:"MICE",6:"BEAMS",9:"LAST DUEL"}.get(e.life,NAMES[e.life-1]) if w.stage==13 else NAMES[e.life-1]
        return "%d / 9  %s"%(10-e.remaining if w.stage==13 else e.life,name),None,GOLD
    return dreams.STAGES[w.stage][1],w.boss_health(),PINK


def top_display(app,e):
    """The same corner panels as ordinary flying, with the level's progress between them."""
    app.pilot_panels()
    s=app.screen
    title,progress,tone=heading(e)
    img=app.fonts[16].render(title,True,GOLD)
    if img.get_width()>172:img=pg.transform.smoothscale(img,(172,img.get_height()))
    s.blit(img,img.get_rect(center=(240,11)))
    if isinstance(progress,str):
        app.text(progress,16,WHITE,(240,24))
    elif progress is not None:
        pg.draw.rect(s,INK,(180,19,120,8))
        s.fill(tone,(182,21,round(116*max(0,min(1,progress))),4))
    if e.stage==7 and e.life:
        for j in range(9):
            D.circle(s,GOLD if j<e.remaining else STEEL,(200+10*j,23),3)
        if e.w.stage==13 and e.phase=="fight":
            s.fill(STEEL,(188,29,104,3))
            s.fill(GOLD,(188,29,round(104*e.health()/e.capacity),3))


def draw(app):
    e=app.world.encounter
    if e.phase=="eject":return edge_art.ejection(app,e)
    players=[p for p in e.w.players if p.lives] or [e.w]
    if len(players)==2:
        def paint(i,p):
            s=app.screen
            c=Chase(p,270)
            c.split=True
            c.focal=154
            scene(app,s,c,p,e)
            view.tilt_scene(s,p.horizon)
            flight_art.airflow(s,[p])
            c.hud_tilt=p.horizon
            overlay(app,s,c,p,e,i,0)
        app.vertical_views(paint)
        top_display(app,e)
        # One shared radio transmission leaves both radars visible.
        radio=None
        if e.stage==9 and app.radio.now:
            radio=(*app.radio.now,app.radio.t)
        elif getattr(e,"squadron",False) and e.remaining and e.transmission and e.clock<e.transmission[2]:
            radio=(*e.transmission[:2],e.clock-e.radio_start)
        elif e.w.stage==13 and e.life==9 and e.duel_radio:
            start,who,msg=e.duel_radio
            if e.clock-start<2.45:radio=(who,msg,e.clock-start)
        if radio:app.radio_panel(*radio,53,229,True)
        return
    height=270//len(players)
    for j,p in enumerate(players):
        top=j*height
        s=app.screen.subsurface((0,top,480,height))
        c=Chase(p,height)
        scene(app,s,c,p,e)
        view.tilt_scene(s,p.horizon)
        flight_art.airflow(s,[p])
        c.hud_tilt=p.horizon
        overlay(app,s,c,p,e,e.w.players.index(p),top)
    top_display(app,e)
