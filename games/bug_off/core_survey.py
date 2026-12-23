"""Planetary core survey. Cave coordinates are independent of the frozen surface."""
from collections import deque
import math
import random
from core_guardian import Guardian

START = (1, 1)
STEP = 40
RIDE = 1.85
DIRS = ((1,0), (-1,0), (0,1), (0,-1))


def distances(floor, start):
    result = {start: 0}
    queue = deque([start])
    while queue:
        x,y = queue.popleft()
        for dx,dy in DIRS:
            cell = x+dx,y+dy
            if cell in floor and cell not in result:
                result[cell] = result[x,y]+1
                queue.append(cell)
    return result


def carve(seed):
    rng = random.Random(seed)
    floor = {START}
    stack = [START]
    while stack:
        x,y = stack[-1]
        choices = [(x+2*u,y+2*v) for u,v in DIRS
                   if 0<x+2*u<22 and 0<y+2*v<10 and (x+2*u,y+2*v) not in floor]
        if not choices:
            stack.pop()
            continue
        a,b = rng.choice(choices)
        floor.update([((a+x)//2,(b+y)//2),(a,b)])
        stack.append((a,b))
    # A few cross passages give the return trip alternate routes.
    walls = [(x,y) for x in range(1,22) for y in range(1,10)
             if (x,y) not in floor and (x+y)%2]
    floor.update(rng.sample(walls,4))
    depth = distances(floor,START)
    return floor,max(depth,key=depth.get)


class Walker:
    def __init__(self):
        self.cell = self.target = START
        self.fraction = 0
        self.face = 4
        self.steps = 0

    def move(self, floor, dx, dy, dt):
        if self.cell == self.target:
            x,y = self.cell
            for u,v in sorted(DIRS,key=lambda d: -(d[0]*dx+d[1]*dy)):
                if u*dx+v*dy>.25 and (x+u,y+v) in floor:
                    self.target = x+u,y+v
                    self.face = {(1,0):2,(-1,0):6,(0,1):4,(0,-1):0}[u,v]
                    break
        if self.cell != self.target:
            self.fraction += dt*5
            self.steps += dt*11
            if self.fraction>=.99999:
                self.cell = self.target
                self.fraction = 0


class Survey:
    kind = "core"
    use_r = 74

    def __init__(self,g,x,y):
        super().__init__(g,x,y)
        self.floor,self.sample = carve(g.seed ^ 0xC0DE)
        self.encountered = False
        self.guardian = None
        self.loaded = False
        self.collected_at = None
        self.stage = "sealed"
        self.clock = 0

    def usable(self):
        return self.stage == "sealed" and not self.done

    def status(self):
        return {"sealed":"CALL","raising":"LIFT","ready":"BOARD","done":"DONE"}.get(self.stage,"DIVE")

    def interact(self,p,held,pressed,dt):
        if pressed and not p.cpu and self.usable():
            self.stage = "raising"
            self.clock = 0
            self.g.sfx("hatch",.8)
            self.g.banner("GATHER IN THE LIFT CIRCLE",2)

    def update(self,dt):
        if self.stage == "raising":
            self.clock += dt
            if self.clock>=1:
                self.stage = "ready"
        if self.stage != "ready":
            return
        crew = self.g.alive_players()
        humans = [p for p in crew if not p.cpu]
        if not humans or any(p.hack or math.hypot(p.x-self.x,p.y-self.y)>66 for p in humans):
            return
        if any(p.respawn>0 for p in self.g.players):
            return
        if not self.encountered:
            self.encountered = True
            progress = self.g.core_progress
            progress["visits"] = min(4,progress["visits"]+1)
            if progress["visits"]==4:
                self.guardian = Guardian(self.g)
            self.g.save_world()
        self.crew = crew
        self.walkers = {p.i:Walker() for p in crew}
        self.origins = {p.i:((62,0) if p.cpu else (p.x-self.x,p.y-self.y)) for p in crew}
        self.g.dive = self
        self.stage = "down"
        self.clock = 0
        self.g.sfx("descent",.8)

    def tick(self,dt,inputs):
        self.clock += dt
        if self.stage=="arena":
            self.guardian.tick(self,dt,inputs)
            return
        if self.stage != "cave":
            if self.clock<RIDE:
                return
            self.g.sfx("hatch",.8)
            self.clock = 0
            if self.stage=="down":
                self.stage = "cave"
                return
            self.g.dive = None
            self.stage = "done" if self.loaded else "sealed"
            for p in self.crew:
                p.inv = max(p.inv,1.5)
                p.release_action = True
                p.charge = None
            if self.loaded:
                self.finish()
            else:
                self.g.banner("SURVEY SAVED  /  ACTION TO RETURN",2)
            return

        humans = [p for p in self.crew if not p.cpu]
        call = False
        for p in humans:
            inp = (inputs[p.i] or {}) if p.i<len(inputs) else {}
            w = self.walkers[p.i]
            w.move(self.floor,inp.get("mx",0),inp.get("my",0),dt)
            if w.cell==self.sample and not self.loaded:
                if self.guardian:
                    self.stage = "arena"
                    self.guardian.enter(self)
                    return
                self.loaded = True
                self.collected_at = self.clock
                self.g.sfx("success",.8)
            if w.cell==START and w.target==START and inp.get("actp"):
                call = True
        for p in self.crew:
            if p.cpu:
                w = self.walkers[p.i]
                lead = self.walkers[humans[0].i]
                if w.cell!=lead.cell:
                    x,y = w.cell
                    w.move(self.floor,lead.cell[0]-x,lead.cell[1]-y,dt)
                elif w.target!=w.cell:
                    w.move(self.floor,0,0,dt)
        if call and all(self.walkers[p.i].cell==self.walkers[p.i].target==START for p in humans):
            self.stage = "up"
            self.clock = 0
            self.g.sfx("launch",.7)
