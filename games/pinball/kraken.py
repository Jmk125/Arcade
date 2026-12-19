"""Kraken Cove. The renderer and collision checks share the same target centers."""
import math


class Kraken:
    duration = 30
    base_arm_hp = 2
    base_hp = 6
    hp_per_win = 2

    @property
    def hp(self):
        return max(0, self.max_hp - self.hits)

    def __init__(self, table):
        self.max_hp = self.base_hp
        self.anchors = table.tips
        self.tips = list(self.anchors)
        self.wins = 0
        self.raise_arms(range(len(self.tips)))
        self.left = self.hits = 0
        self.center = (292,515)
        self.flash = self.splash = self.cooldown = 0
        self.launch_right = False
        self.shot = None
        self.chest = dict(x=292,y=515,out=(0,-1480))
        self.jackpot = 25000

    def raise_arms(self, indices):
        self.phase = "arms"
        self.live = set(indices)
        self.max_arm_hp = self.base_arm_hp + self.wins
        self.arm_hp = [self.max_arm_hp if i in self.live else 0 for i in range(len(self.tips))]
        self.arm_flash = [0.0] * len(self.tips)

    def update(self,g,dt):
        t = g.time
        self.tips = [(x+22*math.sin(2*t+i*1.9),y+14*math.cos(2.8*t+i))
                     for i,(x,y) in enumerate(self.anchors)]
        if g.state != "play":
            return
        if self.phase == "head":
            self.center = (292+59*math.sin(t*1.9),515+20*math.sin(3*t))
            before = math.ceil(self.left)
            self.left = max(0,self.left-dt)
            if not self.left:
                self.raise_arms((0,1,6,7))
                self.hits = 0
                self.shot = None
                self.splash = t+.65
                g.spark(*self.center,g.table.pal["wall"],36)
                g.say(["KRAKEN DIVES","4 ARMS BACK"],2,urgent=True)
                g.sfx("surf")
            elif math.ceil(self.left)<before and self.left<=5:
                g.sfx("warn")
        if self.shot and t>=self.shot[0]:
            _,target = self.shot
            self.shot = None
            if not g.tilted and (target in self.live or target==self.phase):
                self.strike(g,target)

    def end_treasure(self,g):
        if self.phase == "treasure":
            g.loop += 1
            self.max_hp = self.base_hp + self.hp_per_win * self.wins
            self.raise_arms(range(len(self.tips)))
            self.hits = 0
            self.shot = None

    def fire(self,g):
        if not self.shot:
            target = min(self.live) if self.live else self.phase
            self.shot = (g.time+.42,target)
            g.sfx("cannon")
            g.spark(292,749,(255,186,60),20)
            g.shake = .55

    def position(self,target):
        return self.tips[target] if isinstance(target,int) else self.center

    def strike(self,g,target):
        x,y = self.position(target)
        g.spark(x,y,g.table.pal["wall"],20)
        if target in self.live:
            self.arm_hp[target] -= 1
            self.arm_flash[target] = g.time + .15
            if self.arm_hp[target]:
                g.sfx("target")
                return
            self.live.remove(target)
            if self.shot and self.shot[1]==target:
                self.shot = (self.shot[0],min(self.live) if self.live else "head")
            g.add(5000,x,y,bonus=500)
            g.sfx("surf")
            if self.live:
                g.say(["TENTACLE",f"{len(self.live)} LEFT"],.85)
            else:
                self.phase = "head"
                self.left = self.duration
                self.hits = 0
                self.splash = g.time+.65
                g.shake = 1
                g.sfx("kraken")
                g.say(["KRAKEN RISES",f"{self.max_hp} HP {self.duration}S"],2,urgent=True)
        elif target == "head":
            self.hits += 1
            self.flash = g.time+.22
            g.shake = .7
            g.sfx("cannon")
            if self.hp:
                g.add(10000,x,y)
                g.say(["DIRECT HIT",f"{self.hp} HP LEFT"],1,urgent=True)
            else:
                self.phase = "treasure"
                self.wins += 1
                self.center = (292,515)
                self.shot = None
                self.left = 0
                self.jackpot = 25000
                g.add(100000,x,y)
                g.spark(x,y,(255,213,61),46,850)
                g.start_multiball(self.chest)
                g.say(["KRAKEN SUNK","100K + MULTI"],2.4,urgent=True)
        elif target == "treasure":
            g.add(self.jackpot,x,y)
            g.say(["BOOTY!",f"{self.jackpot:,}"],1.2,urgent=True)
            self.jackpot += 25000
            g.sfx("jackpot")

    def sensors(self,g,b):
        if self.phase == "arms":
            if not 350 < b.y < 710:
                return
            for i in self.live:
                x,y = self.tips[i]
                if (b.x-x)**2+(b.y-y)**2 < 40**2 and b.speed>140:
                    # Only inward contact deals damage, never the departing ball.
                    if self.bounce(b,x,y,40) > 0:
                        self.strike(g,i)
                    return
        else:
            x,y = self.center
            radius = 79 if self.phase == "head" else 55
            if (b.x-x)**2+(b.y-y)**2 < radius**2:
                impact = self.bounce(b,x,y,radius)
                if impact>180 and g.time>=self.cooldown and getattr(b,"chest_safe",0)<=g.time:
                    self.cooldown = g.time+.32
                    self.strike(g,self.phase)

    @staticmethod
    def bounce(b,x,y,radius):
        dx,dy = b.x-x,b.y-y
        dist = math.hypot(dx,dy)
        nx,ny = (dx/dist,dy/dist) if dist else (0,1)
        b.x,b.y = x+nx*(radius+1),y+ny*(radius+1)
        impact = -(b.vx*nx+b.vy*ny)
        if impact>0:
            kick = impact+max(660,impact*.78)
            b.vx += nx*kick
            b.vy += ny*kick
        return impact

    def rows(self,g):
        rows = []
        for label,indices in (("PORT ARMS",range(0,8,2)),("STARBOARD ARMS",range(1,8,2))):
            n = sum(i not in self.live for i in indices)
            rows.append((label,"done" if n==4 else "next",f"{n}/4"))
        lanes = sum(bool(g.lights.get(f"lane{i}")) for i in range(3))
        rows.append(("CANNON","next",f"{lanes}/3"))
        rows.append(("KRAKEN",dict(arms="todo",head="active",treasure="done")[self.phase],
                     "SUBMERGED" if self.live else f"{self.hp}/{self.max_hp} HP"))
        rows.append(("TREASURE MULTIBALL","active" if g.multiball else "todo",f"WINS {self.wins}"))
        return rows

    def objective(self):
        if self.phase=="head":
            return f"KRAKEN HP  {self.hp}/{self.max_hp}    {math.ceil(self.left)}s LEFT",self.hp/self.max_hp
        if self.phase=="treasure":
            return f"CHEST JACKPOT  {self.jackpot:,}",None
        remaining = sum(self.arm_hp)
        total = len(self.tips) * self.max_arm_hp
        return f"{len(self.live)} ARMS LEFT   {remaining} HP", 1-remaining/total

    def hint(self):
        if self.shot:
            return "CANNON FIRED!"
        if self.phase=="head":
            return f"KRAKEN ABOVE WATER   {math.ceil(self.left)}s"
        if self.phase=="treasure":
            return "TREASURE MULTIBALL"
        return "LIGHT ABC TO FIRE THE CANNON"
