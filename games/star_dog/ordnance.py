"""Bark bombs share one flight and detonation model across both cameras."""
import math

TARGETS={"boulder","target","drone","mine","chaser","turret","boss","paw"}
REACH=88


def point(t):
    return t.x,t.y,t.z


class Bomb:
    def __init__(self,p,arena):
        self.arena=arena
        self.passage=getattr(p,'passage',None)
        self.age=0
        self.ray=None
        if arena:
            end,_=arena.firing_line(p)
            length=max(.01,math.dist(point(p),end))
            self.velocity=tuple((b-a)*255/length for a,b in zip(point(p),end))
            self.xyz=tuple(a+v*.036 for a,v in zip(point(p),self.velocity))
        else:
            self.ray=p.laser_path(0,p.aim_at())
            self.velocity=(0,0,230+p.speed)
            self.xyz=self.ray.at_z(self.ray.z)
        self.tail=self.xyz

    def targets(self,w):
        candidates=self.arena.parts if self.arena else w.things
        return [t for t in candidates if getattr(t,'passage',self.passage)==self.passage and not t.dead and not getattr(t,'rift',False) and t.radius>0 and
                (self.arena or t.kind in TARGETS)]

    def blocked(self,a,b):
        if self.arena and getattr(self.arena,"islands",()):
            from cloudbreak import blocked
            return blocked(a,b,self.arena.islands)
        if self.arena and self.arena.stage==9:
            from neon import blocked
            return blocked(a,b)
        return False

    def step(self,p,dt,events):
        w=p.world
        if w.stage==2 and w.encounter and w.encounter.pull:
            w.encounter.swallow(p,dt,events)
            return
        self.age+=dt
        start=self.xyz
        end=tuple(a+dt*v for a,v in zip(start,self.velocity))
        if self.ray:
            end=self.ray.at_z(end[2])
        wall=self.ray.canyon.obstruction(self.ray,start[2],end[2]) if self.ray and self.ray.canyon else None
        if w.stage==2:
            import crumb
            if crumb.blocked(w,*end):wall=end
        if w.stage==1:
            import tundra
            if tundra.obstruction(start[2],end[2],end[0],end[1]):wall=end
        if w.stage==3:
            import caldera
            if caldera.blocked(end[0],end[2]):wall=end
        if wall:end=wall
        self.tail=start
        delta=tuple(b-a for a,b in zip(start,end))
        length=max(.0001,sum(v*v for v in delta))
        # Sweep the entire frame so a close target can't be skipped at low FPS.
        first=None
        candidates=self.targets(w)
        if self.ray:candidates.extend(t for t in w.things if t.kind=="tree" and not t.dead)
        for t in candidates:
            offset=tuple(x-y for x,y in zip(point(t),start))
            f=max(0,min(1,sum(a*b for a,b in zip(offset,delta))/length))
            hit=tuple(a+v*f for a,v in zip(start,delta))
            if t.kind=="tree":
                contact=math.hypot(hit[0]-t.x,hit[2]-t.z)<6 and hit[1]<t.tall
            else:
                contact=math.dist(hit,point(t))<=t.radius+2.4
            if contact and (first is None or f<first):first=f
        self.xyz=end if first is None else tuple(a+first*v for a,v in zip(start,delta))
        if (first is not None or wall or self.blocked(start,self.xyz) or self.age>=1.35
                or self.xyz[1]<=(-30 if w.stage==2 and crumb.expansion(w.z) else 0) or (self.ray and self.xyz[2]-p.z>=390)):
            self.explode(p,events)

    def explode(self,p,events):
        w=p.world
        p.bomb=None
        w.blasts.append([*self.xyz,0,3.6,"bomb"])
        events.append(("bomb_blast",None))
        events.append(("bark",None))
        w.foe_shots=[s for s in w.foe_shots if getattr(s,'passage',self.passage)!=self.passage or math.dist(self.xyz,point(s))>REACH]
        for t in self.targets(w):
            if w.state!="fly" or w.retreat:break
            if math.dist(self.xyz,point(t))>REACH or self.blocked(self.xyz,point(t)):continue
            if self.arena:
                if self.arena.phase!="fight":break
                self.arena.hit(t,8,events)
            else:w.strike(t,8,events)
