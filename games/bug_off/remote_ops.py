"""Remote vehicle cartridges. Each frame uses a 192 by 144 pixel framebuffer."""
import math
from math import sin, cos, hypot
import random
import pygame as pg

# Title, field tag, objective, controls
ROMS={
"bombing":("BOMBING RUN","BOMBER","Destroy the flashing bunkers.","Fire drops bombs. Up/down adjusts altitude."),
"botrun":("INFILTRATION BOT","BOT","Reach the base and detonate your bot.","Move sideways. Fire jumps or detonates inside."),
"lander":("LUNAR LANDER","LANDER","Touch down upright on the lit pad.","Turn left or right. Hold Fire for thrust."),
"torpedo":("TORPEDO COMMAND","SUB","Torpedo submerged generators. Avoid mines.","Move freely. Fire shoots right. Watch oxygen."),
"intercept":("DRONE INTERCEPTOR","FIGHTER","Clear the formation and its mothership.","Dodge fire. Hold Fire to shoot. Catch boosts."),
"dig":("EXCAVATION ROVER","DIG","Collect crystals and get back to the surface.","Move to dig. Fire clears adjacent rocks."),
"defense":("MISSILE DEFENSE","DEFENSE","Keep a colony alive through three waves.","Aim and fire ahead of incoming missiles."),
"crane":("CARGO CRANE","CRANE","Move the crates onto the moving truck.","Fire grabs or drops. Move the trolley sideways."),
"breaker":("REACTOR BREAKER","BREAKER","Break the shield and hit the red core.","Move paddle. Fire launches. Catch wide boosts."),
"tunnel":("TUNNEL RUNNER","TUNNEL","Reach the far end of the electric cave.","Move up or down. Avoid the walls and arcs."),
"dock":("ORBITAL DOCKING","DOCK","Match the rotating port and dock slowly.","Move to thrust. Fire rotates. Stop near the green port."),
"tank":("MICRO TANK","TANK","Destroy patrols and occupy the command post.","Move to aim. Fire blasts through walls."),
"salvor":("SATELLITE SALVAGE","SALVAGE","Collect the fragments and return to base.","Turn. Up thrusts. Fire breaks asteroids."),
"cart":("MINE CART ESCAPE","CART","Escape the mine before it collapses.","Fire jumps gaps. Down ducks. Up changes rail."),
"serpent":("CYBER SERPENT","SERPENT","Eat packets then enter the central server.","Steer. Avoid the firewall and your tail."),
"cable":("POWER LINE","CABLE","Climb to the transmitter. Avoid surges.","Switch cables sideways. Fire jumps breaks."),
}
CATALOG={k:(a,b,1,c,d) for k,(a,b,c,d) in ROMS.items()}
RARE="vintage"
VAULT=("GHOST FREQUENCY","RELIC",1,"Catch every lost transmission.","Move the receiver. Fire swaps polarity.")
SKY=(8,13,32)
BLUE=(34,53,93)
ROCK=(81,98,146)
ICE=(67,235,255)
HOT=(255,79,100)
SUN=(255,208,77)
OK=(117,255,139)
WHITE=(237,250,255)
VIOLET=(183,119,255)
D=pg.draw

def clamp(x,a,b):return max(a,min(b,x))

def sprite(s,x,y,rows,col):
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            if v!=".":s.fill(col if v=="#" else WHITE if v=="+" else SUN,(int(x)+i-len(row)//2,int(y)+j-len(rows)//2,1,1))

JET=("....##....","#...####..","##.##++##.","##########",".##...##..")
BUG=(".#...#.","#######","#.###.#","#######",".#...#.","#.....#")
BOT=("..###..",".#+++#.","..###..","#######","#.#.#.#")
SHIP=("...#...","..###..","..#+#..",".##+##.","#######",".#.*.#.")
GEM=("..#..",".#+#.","##++#",".###.","..#..")

class Screen(pg.Surface):
    """pygame's fill keeps a rect's full width when it starts off the left or top edge,
    so scenery that had scrolled away stayed stuck to the side of the screen."""
    def fill(self,color,rect=None,special_flags=0):
        if rect is None:return super().fill(color,None,special_flags)
        r=pg.Rect(rect).clip(self.get_rect())
        return super().fill(color,r,special_flags) if r else r

class Remote:
    def __init__(self,kind,level):
        self.kind=kind
        self.rank=int(level>=3)+int(level>=6)
        self.r=random.Random(random.getrandbits(32))
        self.screen=Screen((192,144))
        self.stars=[(self.r.randrange(192),self.r.randrange(144)) for _ in range(58)]
        self.sound=lambda name,vol:None
        self.checkpoint=0
        self.ready=False
        self.wait=self.end=0
        self.reset()

    def reset(self):
        self.x,self.y=96.,112.
        self.vx=self.vy=self.angle=self.time=self.cd=self.clock=0.
        self.shots=[]
        self.targets=[]
        self.threats=[]
        self.sparks=[]
        self.count=self.power=0
        self.status=""
        self.fuel=100.
        self.facing=(1,0)
        self.fresh=True
        self.last=(0,0)
        self.scroll=0
        self.frame(0,0,0,False,False)

    def input(self,inp,dt):
        if self.wait or self.end:return
        tap=bool(inp.get("fp"))
        if not self.ready:
            if tap:
                self.ready=True
                self.sound("beep",.75)
            return
        fire=tap or bool(inp.get("fx") or inp.get("fy"))
        mx,my=(round(inp.get(k,0)) for k in ("mx","my"))
        if tap:self.sound("menu",.42)
        steps=max(1,math.ceil(dt*60))
        for i in range(steps):
            self.frame(dt/steps,mx,my,tap and i==0,fire)
            if self.end:return "guess"
            if self.wait:return False

    def tick(self,dt):
        if self.end:
            self.end=max(0,self.end-dt)
            if not self.end:return True
        if self.wait:
            self.wait=max(0,self.wait-dt)
            if not self.wait:
                self.reset()
                self.ready=False

    def frame(self,dt,m,n,tap,fire):
        self.time+=dt
        self.clock-=dt
        self.cd-=dt
        self.power=max(0,self.power-dt)
        s=self.screen
        s.fill(SKY)
        for i,(x,y) in enumerate(self.stars):
            s.set_at((int(x-self.time*(i%4))%192,y),ROCK if i%5 else WHITE)
        getattr(self,self.kind)(dt,m,n,tap,fire)
        self.last=m,n
        self.fresh=False
        for p in self.sparks[:]:
            p[2]+=dt*31
            if p[2]>14:self.sparks.remove(p)
            else:
                for i in range(10):
                    s.fill(SUN,(p[0]+cos(i*5)*p[2],p[1]+sin(i*5)*p[2],2,2))

    def hit(self,x,y):
        self.sound("boom",.38)
        self.sparks.append([x,y,0])
    def lose(self):self.wait=1.2
    def win(self):
        self.wait=0
        self.end=1
    def move(self,m,n,dt,speed=74):
        self.x=clamp(self.x+speed*m*dt,5,186)
        self.y=clamp(self.y+speed*n*dt,6,137)
    def repeat(self,m,n,delay=.15):
        if (m or n) and ((m,n)!=self.last or self.clock<=0):
            self.clock=delay
            return True
        return False

    def bombing(self,dt,m,n,tap,fire):
        s=self.screen
        speed=42+self.rank*10
        if self.fresh:
            self.wind=self.r.randint(-6,6)*self.rank
            self.targets=[[60+30*i+self.r.randint(-4,4),0] for i in range(3+self.rank)]
            self.x=0
            self.y=21
        if self.fresh or self.x+speed*dt>=198:self.ammo=3
        self.x=(self.x+speed*dt)%198
        self.move_alt(n,dt,15,58)
        for i in range(0,205,16):
            x=(i-int(self.time*6))%208-8
            D.polygon(s,BLUE,[(x-22,122),(x,65+i%39),(x+22,122)])
        s.fill(ROCK,(0,121,192,23))
        s.fill(SUN,(0,121,192,2))
        for a in self.targets:
            a[1]=a[0]+self.rank*4*sin(self.time+a[0])
            x=a[1]
            s.fill(HOT,(x-8,111,17,10))
            s.fill(WHITE,(x-5,108,11,4))
            s.fill(SKY,(x-3,115,7,6))
            if int(self.time*5)%2:D.circle(s,SUN,(x,104),2)
        sprite(s,self.x,self.y,JET,ICE)
        if tap and self.cd<=0 and self.ammo:
            self.ammo-=1
            self.shots.append([self.x,self.y+4,0])
            self.cd=.29
        for b in self.shots[:]:
            b[2]+=158*dt
            b[0]+=(speed+self.wind)*dt
            b[1]+=b[2]*dt
            s.fill(SUN,(b[0],b[1],3,4))
            if b[1]>=111:
                self.shots.remove(b)
                self.hit(*b[:2])
                self.targets=[a for a in self.targets if abs(a[1]-b[0])>10]
        if self.rank and self.clock<=0 and self.targets:
            self.clock=2.7
            self.threats.append([self.r.choice(self.targets)[1],106])
        for a in self.threats[:]:
            a[1]-=53*dt
            s.fill(HOT,(*a,2,6))
            if hypot(a[0]-self.x,a[1]-self.y)<5:
                self.hit(self.x,self.y)
                self.x=0
            if a[1]<0:self.threats.remove(a)
        self.status=f"BOMB {self.ammo}  BASE {len(self.targets)}  WIND {self.wind:+}"
        if not self.targets:self.win()

    def move_alt(self,n,dt,low,high):
        self.y=clamp(self.y+n*dt*62,low,high)

    def botrun(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.x,self.y=18,111
            self.track=[(0,70,115)]
            for i in range(8+3*self.rank):
                _,x,h=self.track[-1]
                x+=self.r.randint(16,27)
                self.track.append((x,x+self.r.randint(51,78),self.r.choice([101,115,127])))
            if self.checkpoint:
                self.track=self.saved_track
                start,_,floor=self.track[self.checkpoint]
                self.x,self.y=start+7,floor-4
            self.stomped=set()
            self.finish=self.track[-1][1]-14
        if self.x>=self.finish-12 and tap:
            self.hit(self.x-self.scroll,self.y)
            self.win()
        self.x=clamp(self.x+74*m*dt,4,self.finish)
        if tap and self.vy==0:self.vy=-167
        prev=self.y
        self.vy+=388*dt
        self.y+=self.vy*dt
        self.scroll=max(0,self.x-63)
        for j in range(10):
            u=(j*24-int(self.scroll*.3))%240-24
            v=76+int(17*sin(j*7))
            s.fill((20,32,63),(u,v,22,144-v))
            for z in range(3):s.fill(BLUE,(u+4+5*z,v+5,3,5))
        for i,(a,b,h) in enumerate(self.track):
            x=a-self.scroll
            s.fill(BLUE,(x,h,b-a,144-h))
            s.fill(OK,(x,h,b-a,3))
            for j in range(0,b-a,9):s.fill(ROCK,(x+j,h+6,5,3))
            if a-2<=self.x<=b+2 and prev<=h-4<=self.y:
                self.y=h-4
                self.vy=0
                if i and i%4==0 and i>self.checkpoint:
                    self.checkpoint=i
                    self.saved_track=self.track
                    self.sound("pickup",.6)
            if i and i%4==0 and b<self.finish:
                s.fill(WHITE,(x+6,h-19,1,19))
                s.fill(OK if i<=self.checkpoint else SUN,(x+7,h-19,9,6))
            if i and i%2 and b<self.finish and i not in self.stomped:
                u=(a+b)/2+12*sin(self.time*2)
                sprite(s,u-self.scroll,h-4,BUG,HOT)
                if abs(u-self.x)<6 and h-12<=self.y<h+1:
                    if self.vy>=0 and prev<h-5:
                        self.stomped.add(i)
                        self.hit(u-self.scroll,h-4)
                    else:self.lose()
        x=self.finish-self.scroll
        s.fill(ROCK,(x-14,h-31,27,31))
        s.fill(HOT,(x-16,h-33,31,4))
        s.fill(SKY,(x-7,h-16,14,16))
        sprite(s,self.x-self.scroll,self.y,BOT,ICE)
        if self.y>150:self.lose()
        self.status="FIRE TO DETONATE" if self.x>=self.finish-12 else f"BASE  {int(self.finish-self.x)} M"

    def lander(self,dt,m,n,tap,fire):
        if self.fresh:
            self.x,self.y=96,16
            self.pad=self.r.choice([46,146])+self.r.randint(-10,10)
        self.angle=clamp(self.angle+m*dt*1.85,-1.2,1.2)
        self.vy+=17*dt
        if fire and self.fuel>0:
            self.fuel-=dt*9
            self.vx+=sin(self.angle)*43*dt
            self.vy-=cos(self.angle)*43*dt
        self.x+=self.vx*dt
        self.y+=self.vy*dt
        w=24-self.rank*4
        for x in range(192):
            h=128 if abs(x-self.pad)<=w else 116+int(6*sin(x*.22)+4*sin(x))
            self.screen.fill(ROCK,(x,h,1,144-h))
            if abs(x-self.x)<4 and self.y+4>=h and h!=128:self.lose()
        self.screen.fill(OK,(self.pad-w,128,w*2,4))
        self.arrow(fire)
        if self.y>=124:
            if abs(self.x-self.pad)<w-3 and abs(self.angle)<.3 and abs(self.vx)<14 and self.vy<21:self.win()
            else:self.lose()
        if not (3<self.x<189 and self.y>2):self.lose()
        self.status=f"FUEL {int(self.fuel)}   VX {int(self.vx)}   VY {int(self.vy)}"

    def arrow(self,fire):
        def p(a,d):return self.x+sin(a)*d,self.y-cos(a)*d
        D.polygon(self.screen,ICE,[p(self.angle,7),p(self.angle+2.5,6),p(self.angle-2.5,6)])
        if fire:D.circle(self.screen,SUN,p(self.angle+math.pi,7),2)

    def torpedo(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.x,self.y=22,76
            self.targets=[[125+114*i,self.r.randint(46,94)] for i in range(4+self.rank)]
            self.threats=[[a-45,self.r.choice([39,104])] for a,b in self.targets]
        self.move(m,n,dt)
        self.x=min(self.x,92)
        self.scroll+=dt*32
        self.fuel-=dt*2.15
        length=(4+self.rank)*114+90
        for i in range(192):
            h=int(14+8*sin((i+self.scroll)*.06))
            s.fill(BLUE,(i,0,1,h))
            s.fill(BLUE,(i,144-h,1,h))
            if abs(i-self.x)<4 and min(self.y,144-self.y)<h+3:self.lose()
        for group,col in [(self.targets,HOT),(self.threats,VIOLET)]:
            for a in group:
                x,y=(a[0]-self.scroll+30)%length-30,a[1]
                sprite(s,x,y,BUG if col==HOT else GEM,col)
                if hypot(x-self.x,y-self.y)<7:self.lose()
        if fire and self.cd<=0:
            self.shots.append([self.x,self.y])
            self.cd=.28
        for b in self.shots[:]:
            b[0]+=145*dt
            s.fill(SUN,(*b,6,2))
            if b[0]>192:self.shots.remove(b)
            else:
                for a in self.targets:
                    if hypot((a[0]-self.scroll+30)%length-30-b[0],a[1]-b[1])<7:
                        self.hit(*b)
                        self.targets.remove(a)
                        self.shots.remove(b)
                        break
        if self.fuel<=0:self.lose()
        for i in range(9):
            D.circle(s,BLUE,(int(179-i*23-self.scroll)%192,int(i*21-self.time*17)%144),2,1)
        sprite(s,self.x,self.y,("...###....","..#####...","#.#######.","##########","#.#######.","..#######."),ICE)
        self.status=f"OXYGEN {int(self.fuel)}   GENERATORS {len(self.targets)}"
        if not self.targets:self.win()

    def intercept(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.targets=[[32+i*31,19+j*17] for i in range(5) for j in range(2+self.rank)]
            self.hp=10+self.rank*4
        self.move(m,n,dt,99)
        self.y=max(80,self.y)
        dx=16*sin(self.time*2)
        boss=96+61*sin(self.time*1.3)
        for x,y in self.targets:sprite(s,x+dx,y,BUG,HOT)
        if not self.targets:
            s.fill(VIOLET,(boss-21,21,42,9))
            s.fill(HOT,(boss-11,13,22,15))
            s.fill(WHITE,(boss-9,24,self.hp,2))
        if self.clock<=0:
            self.clock=.85-.13*self.rank
            if self.targets:
                x,y=self.r.choice(self.targets)
                self.threats.append([x+dx,y,0])
            else:
                for a in (-20,0,20):self.threats.append([boss,28,a])
        for b in self.threats[:]:
            b[0]+=b[2]*dt
            b[1]+=68*dt
            s.fill(HOT,(*b[:2],2,5))
            if b[1]>144:self.threats.remove(b)
            if hypot(self.x-b[0],self.y-b[1])<5:self.lose()
        if fire and self.cd<=0:
            self.cd=.08 if self.power else .17
            self.shots.append([self.x,self.y])
        for b in self.shots[:]:
            b[1]-=180*dt
            s.fill(ICE,(*b,2,5))
            if b[1]<0:self.shots.remove(b)
            elif not self.targets and abs(boss-b[0])<22 and 13<b[1]<32:
                self.shots.remove(b)
                self.hit(*b)
                self.hp-=1
            else:
                for a in self.targets:
                    if hypot(a[0]+dx-b[0],a[1]-b[1])<6:
                        self.hit(*b)
                        if len(self.targets)%4==0:self.drop=b[:]
                        self.targets.remove(a)
                        self.shots.remove(b)
                        break
        self.boost(dt)
        sprite(s,self.x,self.y,SHIP,ICE)
        self.status=f"FIGHTERS {len(self.targets)}   FLAGSHIP {self.hp}"
        if self.hp<=0:self.win()

    def boost(self,dt):
        if self.fresh:self.drop=None
        if self.drop:
            self.drop[1]+=42*dt
            sprite(self.screen,*self.drop,GEM,OK)
            if hypot(self.x-self.drop[0],self.y-self.drop[1])<10:
                self.power=6
                self.drop=None

    def dig(self,dt,m,n,tap,fire):
        if self.fresh:
            self.x,self.y=9,0
            self.soil={(i,j) for i in range(19) for j in range(1,14)}
            spots=self.r.sample(sorted(self.soil),22)
            self.targets=spots[:4+self.rank]
            self.threats=spots[7:]
        if tap:
            self.threats=[a for a in self.threats if hypot(self.x-a[0],self.y-a[1])>1.5]
        if self.repeat(m,n,.108):
            x,y=clamp(self.x+m,0,18),clamp(self.y+(0 if m else n),0,13)
            if (x,y) not in self.threats:
                self.x,self.y=x,y
                self.soil.discard((x,y))
                if (x,y) in self.targets:self.targets.remove((x,y))
                self.fuel-=.65
        if self.cd<=0:
            self.cd=.36
            for x,y in self.threats[:]:
                below=(x,y+1)
                if y<13 and below not in self.soil and below not in self.threats:
                    self.threats.remove((x,y))
                    self.threats.append(below)
                    if below==(self.x,self.y):self.lose()
        for x,y in self.soil:
            self.screen.fill((99,55,63),(x*10+1,y*10+1,10,10))
            self.screen.fill((154,82,66),(x*10+3,y*10+2,4,2))
        for x,y in self.threats:D.circle(self.screen,ROCK,(x*10+6,y*10+6),5)
        for x,y in self.targets:sprite(self.screen,x*10+6,y*10+6,GEM,SUN)
        sprite(self.screen,self.x*10+6,self.y*10+6,BOT,ICE)
        self.status=f"FUEL {int(self.fuel)}   ORE {len(self.targets)}" if self.targets else "RETURN TO SURFACE"
        if not self.targets and not self.y:self.win()
        if self.fuel<=0:self.lose()

    def defense(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.targets=[19,57,95,133,171]
            self.y=72
        self.move(m,n,dt,103)
        if self.clock<=0 and self.count<3 and self.targets:
            self.clock=5
            self.count+=1
            for i in range(3+self.rank):
                self.threats.append([self.r.randrange(192),self.r.choice(self.targets),-i*.24])
        if fire and self.cd<=0:
            self.shots.append([self.x,self.y,-.19])
            self.cd=.49
        for b in self.shots[:]:
            b[2]+=dt
            if b[2]<0:D.line(s,ICE,(96,140),b[:2])
            elif b[2]>.85:self.shots.remove(b)
            else:D.circle(s,SUN,b[:2],int(23*sin(b[2]*3.69)),2)
        for a in self.threats[:]:
            a[2]+=dt*(.22+self.rank*.03)
            if a[2]<0:continue
            x,y=a[0]+(a[1]-a[0])*a[2],128*a[2]
            D.line(s,HOT,(a[0],0),(x,y))
            D.circle(s,WHITE,(x,y),2)
            if any(t>0 and hypot(u-x,v-y)<23*sin(t*3.69)+2 for u,v,t in self.shots):
                self.threats.remove(a)
                self.hit(x,y)
            elif y>=128:
                if a[1] in self.targets:self.targets.remove(a[1])
                self.threats.remove(a)
                self.hit(x,y)
        for x in self.targets:
            s.fill(ICE,(x-8,130,17,14))
            s.fill(WHITE,(x-4,125,8,6))
        D.circle(s,OK,(self.x,self.y),6,1)
        D.line(s,OK,(self.x-9,self.y),(self.x+9,self.y))
        self.status=f"WAVE {self.count}/3    CITIES {len(self.targets)}"
        if not self.targets:self.lose()
        elif self.count==3 and not self.threats:self.win()

    def crane(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.targets=[15,37,59,81][:2+self.rank]
            self.carry=False
            self.x=39
        truck=140+25*sin(self.time*1.6)
        self.x=clamp(self.x+m*dt*61,12,179)
        u=self.x+12*sin(self.time*2.4)
        self.cd=max(0,self.cd)
        if tap and not self.cd:
            if self.carry:
                self.shots.append([u,44])
                self.carry=False
            elif not self.shots:self.cd=1.2
        v=40+72*sin(self.cd*math.pi/1.2)
        if v>109 and not self.carry:
            for x in self.targets:
                if abs(u-x)<10:
                    self.targets.remove(x)
                    self.carry=True
                    break
        s.fill(ROCK,(0,7,192,6))
        s.fill(ICE,(self.x-9,6,18,9))
        D.line(s,WHITE,(self.x,13),(u,v))
        s.fill(ICE,(u-6,v,12,3))
        for x in self.targets:s.fill(SUN,(x-8,116,16,14))
        if self.carry:s.fill(SUN,(u-8,v+3,16,14))
        s.fill(BLUE,(0,130,192,14))
        s.fill(OK,(truck-18,121,36,6))
        for i in (-12,12):D.circle(s,ROCK,(truck+i,129),5)
        for a in self.shots[:]:
            a[1]+=dt*97
            s.fill(SUN,(a[0]-8,a[1],16,14))
            if a[1]>=107:
                self.shots.remove(a)
                if abs(truck-a[0])<17:self.count+=1
                else:self.carry=True
        self.status=f"LOADED {self.count}/{2+self.rank}    "+("DROP" if self.carry else "GRAB")
        if self.count==2+self.rank:self.win()

    def breaker(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.y=134
            self.targets=[(x,y) for x in range(6,187,15) for y in range(38,53+8*self.rank,8)]
        self.move(m,0,dt,126)
        w=23 if self.power else 15
        if not self.shots:self.shots=[[self.x,128]]
        b=self.shots[0]
        if not self.vy:
            b[0]=self.x
            if tap:self.vx,self.vy=39,-101
        b[0]+=self.vx*dt
        b[1]+=self.vy*dt
        if not 3<b[0]<189:
            self.vx*=-1
            b[0]=clamp(b[0],4,188)
        if b[1]<3:self.vy=abs(self.vy)
        if b[1]>=130 and self.vy>0 and abs(b[0]-self.x)<w+2:
            self.vx=clamp(99*(b[0]-self.x)/w,-94,94)
            self.vy=-104
        if b[1]>146:self.lose()
        D.circle(s,HOT,(96,18),13)
        D.circle(s,SUN,(96,18),8)
        for x,y in self.targets[:]:
            s.fill(VIOLET if y%16==6 else ICE,(x-6,y-3,13,6))
            if abs(x-b[0])<8 and abs(y-b[1])<5:
                self.targets.remove((x,y))
                self.hit(x,y)
                self.vy*=-1
                if len(self.targets)%5==0:self.drop=[x,y]
                break
        self.boost(dt)
        s.fill(OK,(self.x-w,134,2*w,5))
        D.circle(s,WHITE,b,3)
        self.status="FIRE TO LAUNCH" if not self.vy else "HIT THE RED CORE"
        if hypot(96-b[0],18-b[1])<16:self.win()

    def tunnel(self,dt,m,n,tap,fire):
        self.scroll+=dt*(48+self.rank*7+self.time*1.4)
        if self.fresh:
            self.x,self.y=28,100
            self.seed=self.r.random()
        self.y=clamp(self.y+n*dt*109,2,142)
        for x in range(192):
            a=x+self.scroll
            mid=72+28*sin(a*.024)+12*sin(a*.044+self.seed)
            w=38-self.rank*4
            gap=w-14 if a%186<9 and a>110 else w
            col=HOT if gap<w else BLUE
            self.screen.fill(col,(x,0,1,mid-gap))
            self.screen.fill(col,(x,mid+gap,1,144))
            self.screen.fill(ICE,(x,mid-gap,1,1))
            if abs(x-28)<4 and abs(self.y-mid)>gap-3:self.lose()
        sprite(self.screen,28,self.y,JET,SUN)
        self.status=f"LINK {int(self.scroll/10)}%"
        if self.scroll>=1000:self.win()

    def dock(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.x,self.y=23,117
            self.phase=self.r.random()*6
        self.vx+=(m*57-self.vx*1.55)*dt
        self.vy+=(n*57-self.vy*1.55)*dt
        self.x=clamp(self.x+self.vx*dt,5,187)
        self.y=clamp(self.y+self.vy*dt,6,137)
        self.angle=(self.angle+fire*dt*2.4)%(2*math.pi)
        a=self.phase+self.time*(.42+self.rank*.14)
        D.circle(s,BLUE,(115,68),31,8)
        for j in range(4):
            u,v=115+32*cos(a+j*1.57),68+32*sin(a+j*1.57)
            s.fill(ICE,(u-4,v-4,9,9))
        x,y=115+32*sin(a),68-32*cos(a)
        D.circle(s,OK,(x,y),11,2)
        D.line(s,OK,(x,y),(x+14*sin(a),y-14*cos(a)),2)
        for j in range(3):
            u,v=95+73*sin(a+j*2),72+60*cos(a+j*2)
            D.circle(s,ROCK,(u,v),4)
            if hypot(self.x-u,self.y-v)<7:self.lose()
        self.arrow(False)
        speed=hypot(self.vx,self.vy)
        self.status=f"SPEED {int(speed)} / 23   ALIGN ARROWS"
        if hypot(self.x-x,self.y-y)<11 and speed<23 and cos(self.angle-a)>.91:self.win()

    def tank(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.x,self.y=16,126
            self.targets=[[28+40*i,32+30*(i%2)] for i in range(3+self.rank)]
            self.walls={(x,y) for x in range(12,182,12) for y in (46,82,100) if self.r.random()<.68}
        if m or n:self.facing=(m,0) if m else (0,n)
        old=self.x,self.y
        self.move(m,n,dt,60)
        if any(abs(x-self.x)<10 and abs(y-self.y)<9 for x,y in self.walls):self.x,self.y=old
        for x,y in self.walls:
            s.fill(ROCK,(x-5,y-4,11,8))
            s.fill(BLUE,(x-4,y,8,1))
        if fire and self.cd<=0:
            self.cd=.23
            self.shots.append([self.x,self.y,*self.facing,True])
        if self.targets and self.clock<=0:
            self.clock=1.7-.25*self.rank
            x,y=self.r.choice(self.targets)
            dist=max(1,hypot(self.x-x,self.y-y))
            self.shots.append([x,y,(self.x-x)/dist,(self.y-y)/dist,False])
        for p in self.targets:
            p[0]=clamp(p[0]+dt*14*sin(self.time*1.4+p[1]),6,186)
            sprite(s,*p,BUG,HOT)
        for b in self.shots[:]:
            x,y,u,v,mine=b
            b[0]+=u*dt*(141 if mine else 54)
            b[1]+=v*dt*(141 if mine else 54)
            s.fill(SUN if mine else HOT,(x-1,y-1,3,3))
            wall=next((pt for pt in self.walls if abs(pt[0]-x)<6 and abs(pt[1]-y)<5),None)
            if wall:
                self.walls.remove(wall)
                self.shots.remove(b)
            elif not (0<x<192 and 0<y<144):self.shots.remove(b)
            elif mine:
                for p in self.targets:
                    if hypot(x-p[0],y-p[1])<7:
                        self.hit(*p)
                        self.targets.remove(p)
                        self.shots.remove(b)
                        break
            elif hypot(x-self.x,y-self.y)<5:self.lose()
        sprite(s,self.x,self.y,BOT,ICE)
        D.line(s,ICE,(self.x,self.y),(self.x+8*self.facing[0],self.y+8*self.facing[1]),2)
        D.rect(s,HOT if self.targets else OK,(160,6,22,18),2)
        self.status=f"PATROLS {len(self.targets)}" if self.targets else "OCCUPY GREEN BASE"
        if not self.targets and hypot(self.x-171,self.y-15)<12:self.win()

    def salvor(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.x,self.y=96,72
            self.targets=[(x,y) for x,y in [(26,23),(158,30),(43,119),(160,109),(93,12)][:3+self.rank]]
            self.threats=[[self.r.randrange(192),15+110*(i%2),9*(-1)**i,8] for i in range(4+self.rank)]
        self.angle+=m*dt*3
        self.vx+=(sin(self.angle)*(-n)*89-self.vx*1.45)*dt
        self.vy+=(-cos(self.angle)*(-n)*89-self.vy*1.45)*dt
        self.x=(self.x+self.vx*dt)%192
        self.y=(self.y+self.vy*dt)%144
        self.arrow(n<0)
        D.circle(s,OK,(96,72),12,2)
        if fire and self.cd<=0:
            self.cd=.21
            self.shots.append([self.x,self.y,self.angle])
        for b in self.shots[:]:
            b[0]+=145*dt*sin(b[2])
            b[1]-=145*dt*cos(b[2])
            s.fill(WHITE,(*b[:2],2,2))
            if not (0<b[0]<192 and 0<b[1]<144):self.shots.remove(b)
        for a in self.threats[:]:
            a[0]=(a[0]+a[2]*dt)%192
            x,y,dx,r=a
            D.circle(s,ROCK,(x,y),r)
            D.circle(s,BLUE,(x-1,y+2),r//3)
            if hypot(x-self.x,y-self.y)<r+3:self.lose()
            for b in self.shots:
                if hypot(x-b[0],y-b[1])<r:
                    self.shots.remove(b)
                    self.threats.remove(a)
                    if r>5:
                        for h in (-1,1):self.threats.append([x,y+h*6,h*18,4])
                    break
        for a in self.targets[:]:
            sprite(s,*a,GEM,SUN)
            if hypot(self.x-a[0],self.y-a[1])<9:self.targets.remove(a)
        self.status=f"FRAGMENTS {len(self.targets)}" if self.targets else "RETURN TO BASE"
        if not self.targets and hypot(self.x-96,self.y-72)<13:self.win()

    def cart(self,dt,m,n,tap,fire):
        s=self.screen
        if self.fresh:
            self.track=[(130+i*111,self.r.choice(["gap","roof","rail"])) for i in range(8+self.rank)]
            self.lane=0
            self.y=0
        self.scroll+=dt*(58+9*self.rank)
        if n<0 and self.last[1]>=0:self.lane=1-self.lane
        if tap and not self.y:self.vy=-149
        self.vy+=388*dt
        self.y=min(0,self.y+self.vy*dt)
        for j in range(2):
            v=116-j*44
            s.fill(ROCK,(0,v,192,5))
            for x in range(0,210,14):s.fill(BLUE,(x-self.scroll%14,v+4,4,14))
            for a,k in self.track:
                x=a-self.scroll
                if k=="gap":s.fill(SKY,(x,v,22,18))
                if k=="roof":s.fill(HOT,(x,v-39,19,27))
                if k=="rail" and j==(a%2):s.fill(HOT,(x,v-38,16,38))
                if j==self.lane and x-4<35<x+21:
                    if (k=="gap" and self.y>=0) or (k=="roof" and (n<=0 or self.y<0)) or (k=="rail" and j==a%2):self.lose()
        v=116-44*self.lane+self.y
        if n<=0:sprite(s,35,v-14,BOT,WHITE)
        s.fill(SUN,(29,v-10,13,8))
        for x in (31,39):D.circle(s,ICE,(x,v-2),2)
        self.status=f"EXIT {max(0,int(self.track[-1][0]-self.scroll))} M"
        if self.scroll>self.track[-1][0]+6:self.win()

    def serpent(self,dt,m,n,tap,fire):
        if self.fresh:
            self.body=[(7,9),(6,9),(5,9)]
            self.walls=self.r.sample([(x,y) for x in range(2,23,3) for y in (3,6,12,15)],8+4*self.rank)
            self.clock=.4
            self.food=None
            self.next=(1,0)
        if m or n:
            face=(m,0) if m else (0,n)
            if face!=tuple(-v for v in self.facing):self.next=face
        if self.clock<=0:
            self.clock=.21-.034*self.rank
            self.facing=self.next
            pt=tuple((v+d)%size for v,d,size in zip(self.body[0],self.facing,(24,18)))
            if pt in self.body[:-1] or pt in self.walls:self.lose()
            self.body.insert(0,pt)
            if pt==self.food:
                self.count+=1
                self.food=None
                if pt==(12,9):self.win()
            else:self.body.pop()
        if not self.food:
            self.food=(12,9) if self.count>=4+self.rank else self.r.choice([(x,y) for x in range(24) for y in range(18)
                     if (x,y) not in self.body+self.walls+[(12,9)]])
        for x,y in self.body+self.walls:
            self.screen.fill(HOT if (x,y) in self.walls else ICE,(8*x,8*y,7,7))
        sprite(self.screen,self.food[0]*8+4,self.food[1]*8+4,GEM,SUN)
        self.status="ENTER SERVER" if self.food==(12,9) else f"DATA {self.count}/{4+self.rank}"

    def cable(self,dt,m,n,tap,fire):
        if self.fresh:
            self.x=2
            self.targets=[(145+i*78,self.r.randrange(5),self.r.randrange(2)) for i in range(10+self.rank*2)]
        if self.repeat(m,0,.2):self.x=clamp(self.x+m,0,4)
        if tap and self.cd<=0:self.cd=1.02
        self.scroll+=dt*(51+9*self.rank)
        for j in range(5):
            x=28+34*j
            self.screen.fill(ROCK,(x,0,3,144))
            for a,lane,mode in self.targets:
                y=108+self.scroll-a
                if (mode and j!=lane) or (not mode and j==lane):
                    self.screen.fill(HOT if mode else SKY,(x-9,y-10,21,20))
                    if not mode:
                        for h in (-10,9):self.screen.fill(SUN,(x-5,y+h,13,2))
                    if j==self.x and abs(108-y)<12 and (mode or self.cd<.22):self.lose()
        sprite(self.screen,29+self.x*34,108-max(0,self.cd-.22)*25,BOT,ICE)
        self.status="RED  SWITCH    GAP  JUMP"
        if self.scroll>self.targets[-1][0]+32:self.win()

    def vintage(self,dt,m,n,tap,fire):
        if self.fresh:self.phase=0
        for j in range(11):
            x=96+(j-5)*27
            D.line(self.screen,BLUE,(96+(j-5)*5,72),(x,144))
        for j in range(10):
            v=72+int(((self.time*.6+j/10)%1)**2*72)
            D.line(self.screen,BLUE,(0,v),(192,v))
        if tap:self.phase=1-self.phase
        self.move(m,0,dt,119)
        if self.clock<=0:
            self.clock=1.65
            self.targets.append([self.r.randint(22,169),0,self.r.randrange(2)])
        for a in self.targets[:]:
            a[1]+=dt*(42+self.rank*6)
            sprite(self.screen,*a[:2],GEM,(ICE,SUN)[a[2]])
            if a[1]>=121:
                if abs(a[0]-self.x)>14 or self.phase!=a[2]:self.lose()
                else:self.count+=1
                self.targets.remove(a)
        self.screen.fill((ICE,SUN)[self.phase],(self.x-14,122,28,6))
        self.status=f"SIGNALS {self.count}/8  FIRE SWAPS COLOR"
        if self.count>=8:self.win()
