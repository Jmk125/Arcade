"""Controller-based terminal exercises shared by missions and Academy."""
import math
import random
from itertools import combinations
from collections import Counter

# Title, short map label, first planet, goal, practice tip.
CATALOG = {
    "grid": ("POWER GRID","BATTERIES",1,"Match the voltage using the exact number of cells.","Series voltages add. A reversed cell subtracts."),
    "alien": ("ALIEN ID","SPECIMEN",1,"Match the specimen to a species in the field guide.","Count pairs of legs, then check the eyes and wings."),
    "radar": ("RADAR RECALL","RADAR",1,"Remember the radar blips and mark their positions.","Try grouping nearby blips into a familiar shape."),
    "pipe": ("PIPE DREAM","COOLANT",1,"Rotate the pipes to connect IN to OUT.","Follow the blue coolant from the left inlet."),
    "binary": ("BINARY OVERRIDE","BINARY",1,"Turn on switches whose values add to the target.","Start with the largest value that still fits."),
    "cargo": ("BALANCE THE CARGO","CARGO",1,"Move the crates between bays to level the beam.","Torque is weight times distance from the pivot."),
    "laser": ("SECURITY LASER","LASER",1,"Turn mirrors until the beam reaches the receiver.","Each mirror turns the beam through a right angle."),
    "mines": ("MINEFIELD SCANNER","SCANNER",1,"Flag every hidden mine using the numbered cells.","Count all eight neighbors, including diagonals."),
    "drone": ("PROGRAM THE DRONE","DRONE",1,"Queue a route from the robot to the green socket.","Plan one turn at a time. A crash leaves your program editable."),
    "code": ("ALIEN CODEBREAKER","CODE",1,"Deduce the hidden code from the feedback.","Exact means right place. Misplaced means a correct digit in the wrong slot."),
    "shape": ("SHAPE MATCH","SHAPES",1,"Fit the matching piece into the outline.","Fire Left / Right changes pieces. Move with the stick. Close fits snap into place."),
    "flip": ("CIRCUIT FLIP","SWITCHES",1,"Turn off every light.","Fire Down flips a light and its four neighbors. Fire Right checks your work."),
    "sequence": ("SEQUENCE LOCK","PATTERN",1,"Find the next number in the pattern.","Look at the gaps between numbers. Move to choose. Fire Right checks your answer."),
}

SHAPES = (
    ("11111","11111","01110","01110","00100"),
    ("01110","11111","11011","11011","11011"),
    ("11000","11000","11000","11111","11111"),
    ("00100","01110","11111","01110","00100"),
    ("00100","00100","11111","00100","00100"),
    ("11111","11111","01110","01110","01110"),
    ("10001","11011","01110","11011","10001"),
    ("00100","01110","11111","11011","10001"),
)

DIR = {"u":(0,-1),"r":(1,0),"d":(0,1),"l":(-1,0)}
VECTORS = list(DIR.values())
SPECIES = ("MITE","STINGER","MANTIS","SKITTER","SCARAB","TICK","GLIDER","WEAVER")
TRAITS = [(legs,eyes,wings) for legs in (4,6) for eyes in (2,3) for wings in (False,True)]


def neighbors(i,n):
    return {j for j in range(n*n) if i!=j and abs(i%n-j%n)<=1 and abs(i//n-j//n)<=1}


def grade(secret, guess):
    exact = sum(a==b for a,b in zip(secret,guess))
    return exact, sum((Counter(secret)&Counter(guess)).values())-exact


class Drill:
    """All cursor movement uses the stick. Fire buttons edit or submit."""
    def __init__(self,kind,level):
        self.kind = kind
        self.tier = int(level>=3)+int(level>=6)
        self.n = 4 + self.tier
        self.cursor = 0
        self.marked = set()
        self.note = ""
        self.preview = self.step_time = 0
        self.running = False
        self.last = None
        self.delay = 0
        self.cols = self.rows = 1
        self.start()

    def start(self):
        k,t = self.kind,self.tier
        if k=="shape":
            self.round = 1
            self.rounds = 1+t
            self.tolerance = 15-2*t
            self.targets = random.sample(range(len(SHAPES)),self.rounds)
            self.new_shape()
        elif k=="flip":
            self.n = self.cols = self.rows = 3+t
            # Each toggle is reversible, so every scramble has a solution.
            while not self.marked:
                self.scramble = random.sample(range(self.n**2),2+t*2)
                for i in self.scramble:
                    self.flip(i)
        elif k=="sequence":
            self.cols = 4
            a,step = random.randint(2,15),random.randint(2,9)
            increments = ([step]*5 if t==0 else
                          [step+i for i in range(5)] if t==1 else
                          [step,step+3,step,step+3,step])
            self.series = [a]
            for inc in increments:
                self.series.append(self.series[-1]+inc)
            self.answer = self.series.pop()
            self.choices = [self.answer+x for x in random.sample([-3,-2,-1,1,2,3],3)+[0]]
            random.shuffle(self.choices)
        elif k in ("grid","binary"):
            self.cols = 6 if k=="grid" else 5+t
            self.values = [1<<i for i in reversed(range(self.cols))]
            if k=="grid":
                self.submitted = None
                self.values = random.sample(range(2,14+t*5),6)
                if t==2:
                    self.values[0] = -random.randint(1,4)
                self.need = 2+t
                self.target = sum(random.sample(self.values,self.need))
            else:
                self.target = random.randint(3,sum(self.values)-1)
        elif k=="cargo":
            self.cols = 4+t
            self.arms = [1,1+t]
            # Generate equal torque first, then scramble the loading order.
            right = random.sample(range(1,8),2)
            total = sum(right)*self.arms[1]
            cuts = sorted(random.sample(range(1,total),self.cols-3))
            self.values = [b-a for a,b in zip([0]+cuts,cuts+[total])] + right
            random.shuffle(self.values)
        elif k=="alien":
            self.rows = 4+t
            self.choices = random.sample(range(8),self.rows)
            self.species = random.choice(self.choices)
        elif k=="code":
            self.cols = 3+(t==2)
            self.symbols = 4+t
            self.secret = random.sample(range(1,self.symbols+1),self.cols)
            self.guess = [1]*self.cols
            self.history = []
        else:
            self.cols = self.rows = self.n
            cells = range(self.n**2)
            if k=="radar":
                self.blips = set(random.sample(cells,3+t))
                self.preview = 3
            elif k=="mines":
                self.make_mines()
            elif k=="laser":
                self.make_laser()
            elif k=="drone":
                self.program = []
                self.pos = 0
                self.limit = 2*(self.n-1)
                path = list("rd"*(self.n-1))
                random.shuffle(path)
                free = {0}
                i = 0
                for d in path:
                    i += 1 if d=="r" else self.n
                    free.add(i)
                self.walls = set(random.sample(sorted(set(cells)-free),self.n+t+1))
            elif k=="pipe":
                self.make_pipes()

    def flip(self,i):
        self.marked.symmetric_difference_update({i}|{j for j in neighbors(i,self.n)
            if i//self.n==j//self.n or i%self.n==j%self.n})

    def new_shape(self):
        self.target = self.targets[self.round-1]
        self.choices = random.sample([i for i in range(len(SHAPES)) if i!=self.target],
                                     2 if not self.tier else 3)
        self.choices.insert(random.randrange(len(self.choices)+1),self.target)
        self.cursor = 0
        self.x,self.y = 89,237
        self.goal = (random.randint(219,331),random.randint(165,307))

    def align(self,inp,dt):
        for key in inp.get("fp",()):
            if key in ("l","r"):
                self.cursor = (self.cursor+(1 if key=="r" else -1))%len(self.choices)
        dx,dy = inp.get("mx",0),inp.get("my",0)
        step = 144*dt/max(1,math.hypot(dx,dy))
        self.x = min(355,max(65,self.x+step*dx))
        self.y = min(314,max(160,self.y+step*dy))
        nearby = math.dist((self.x,self.y),self.goal)<=self.tolerance
        self.note = "TRY ANOTHER SHAPE" if nearby else ""
        if nearby and self.choices[self.cursor]==self.target:
            self.x,self.y = self.goal
            self.note = "PERFECT FIT"
            self.preview = .38

    def make_mines(self):
        n = self.n
        cells = set(range(n*n))
        adjacent = [neighbors(i,n) for i in range(n*n)]
        # Reject ambiguous boards, so no guess is needed.
        while True:
            self.hidden = set(random.sample(sorted(cells),6+self.tier*2))
            self.mines = set(random.sample(sorted(self.hidden),2+self.tier))
            self.clues = {i:len(adjacent[i]&self.mines) for i in cells-self.hidden}
            if not any(set(c)!=self.mines and all(len(adjacent[i].intersection(c))==v
                       for i,v in self.clues.items()) for c in combinations(self.hidden,len(self.mines))):
                self.cursor = min(self.hidden)
                return

    def make_pipes(self):
        n = self.n
        self.entry,self.exit = random.sample(range(n),2)
        # Build a continuous path across columns, then rotate every tile.
        y = self.entry
        path = [y*n]
        for x in range(n):
            dest = self.exit if x==n-1 else random.randrange(n)
            while y!=dest:
                y += 1 if dest>y else -1
                path.append(y*n+x)
            if x<n-1:
                path.append(y*n+x+1)
        self.pipes = [random.choice([3,5,6,9,10,12]) for _ in range(n*n)]
        for a,b,c in zip([-1]+path,path,path[1:]+[-1]):
            incoming = 3 if a==-1 or a==b-1 else 0 if a<b else 2
            outgoing = 1 if c==-1 or c==b+1 else 2 if c>b else 0
            self.pipes[b] = (1<<incoming)|(1<<outgoing)
        for i in random.sample(path,max(2,len(path)//2)):
            self.rotate(i)
        self.cursor = path[0]

    def rotate(self,i):
        v = self.pipes[i]
        self.pipes[i] = (v>>3)|((v<<1)&15)

    def water(self):
        n = self.n
        x,y,d = 0,self.entry,1
        wet = set()
        while 0<=x<n and 0<=y<n:
            i = y*n+x
            inlet = 1<<((d+2)%4)
            if i in wet or not self.pipes[i]&inlet:
                break
            wet.add(i)
            d = (self.pipes[i]^inlet).bit_length()-1
            dx,dy = VECTORS[d]
            x,y = x+dx,y+dy
        return wet,(x,y)==(n,self.exit)

    def make_laser(self):
        n = self.n
        turns = 1+self.tier
        xs = sorted(random.sample(range(n),turns))
        ys = random.sample(range(n),turns+1)
        self.entry,self.exit = ys[0],ys[-1]
        self.mirrors = {}
        for x,y,z in zip(xs,ys,ys[1:]):
            self.mirrors[y*n+x] = z>y
            self.mirrors[z*n+x] = z>y
        self.cursor = next(iter(self.mirrors))
        for i in random.sample(list(self.mirrors),turns):
            self.mirrors[i] = not self.mirrors[i]

    def beam(self):
        n = self.n
        x,y,dx,dy = -1,self.entry,1,0
        points = [(x,y)]
        seen = set()
        while (x,y,dx,dy) not in seen:
            seen.add((x,y,dx,dy))
            x,y = x+dx,y+dy
            points.append((x,y))
            if not (0<=x<n and 0<=y<n):
                break
            i = y*n+x
            if i in self.mirrors:
                dx,dy = (dy,dx) if self.mirrors[i] else (-dy,-dx)
        return points,(x,y)==(n,self.exit)

    def sums(self):
        right = sum(self.values[i] for i in self.marked)
        return sum(self.values)-right,right

    def move(self,d):
        dx,dy = DIR[d]
        if self.kind=="code" and dy:
            i = self.cursor
            self.guess[i] = (self.guess[i]-1-dy)%self.symbols+1
        else:
            x,y = self.cursor%self.cols,self.cursor//self.cols
            self.cursor = ((y+dy)%self.rows)*self.cols+(x+dx)%self.cols

    def input(self,inp,dt):
        if self.preview or self.running:
            return
        k = self.kind
        if k=="shape":
            return self.align(inp,dt)
        mx,my = inp.get("mx",0),inp.get("my",0)
        d = ("r" if mx>0 else "l") if mx else ("d" if my>0 else "u") if my else None
        self.delay -= dt
        if d and (d!=self.last or self.delay<=0):
            self.delay = .30 if d!=self.last else .15
            if k=="drone":
                if d=="l" and self.program:
                    self.program.pop()
                    self.pos = 0
                if d=="r" and d!=self.last and self.program:
                    self.running = True
                    self.pos = self.step_time = self.index = 0
            else:
                self.move(d)
            self.note = ""
        self.last = d
        for button in inp.get("fp",()):
            if k=="drone":
                if len(self.program)<self.limit and not self.running:
                    self.program.append(button)
                    self.pos = 0
                    self.note = ""
                continue
            if button=="r" or (button=="d" and k in ("alien","code")):
                return self.check()
            if button!="d":
                continue
            i = self.cursor
            self.note = ""
            if k=="flip":
                self.flip(i)
            elif k=="sequence":
                return self.check()
            elif k=="pipe":
                self.rotate(i)
            elif k=="laser":
                if i in self.mirrors:
                    self.mirrors[i] = not self.mirrors[i]
            elif k!="mines" or i in self.hidden:
                self.marked.symmetric_difference_update({i})
                if k=="grid":
                    self.submitted = None

    def check(self):
        k = self.kind
        if k=="flip":
            ok = not self.marked
            self.note = "TURN OFF ALL LIGHTS"
        elif k=="sequence":
            ok = self.choices[self.cursor]==self.answer
            self.note = "CHECK THE DIFFERENCES"
        elif k=="alien":
            ok = self.choices[self.cursor]==self.species
            self.note = "CHECK LEGS, EYES AND WINGS"
        elif k=="code":
            a,b = grade(self.secret,self.guess)
            self.history = (self.history+[(self.guess[:],a,b)])[-5:]
            self.note = "USE EACH DIGIT ONCE IN THE SOLUTION"
            return True if a==self.cols else "guess"
        elif k=="cargo":
            l,r = self.sums()
            ok = l*self.arms[0]==r*self.arms[1]
            self.note = "MATCH WEIGHT X DISTANCE ON BOTH SIDES"
        elif k in ("grid","binary"):
            total = self.sums()[1]
            if k=="grid":
                self.submitted = total
            ok = total==self.target
            self.note = "TOO HIGH" if total>self.target else "TOO LOW"
            if k=="grid" and len(self.marked)!=self.need:
                ok = False
                self.note = f"USE EXACTLY {self.need} CELLS"
        elif k=="mines":
            ok = self.marked==self.mines
            self.note = "CHECK FLAGS AGAINST NEIGHBOR COUNTS"
        elif k=="radar":
            ok = self.marked==self.blips
            self.note = "WATCH AGAIN"
            if not ok:
                self.marked.clear()
                self.preview = 3
        elif k=="pipe":
            ok = self.water()[1]
            self.note = "FOLLOW THE FLOW FROM IN"
        elif k=="laser":
            ok = self.beam()[1]
            self.note = "BEAM MISSED THE RECEIVER"
        if ok:
            self.note = "LINK ESTABLISHED"
        return ok

    def tick(self,dt):
        if self.kind=="shape" and 0<self.preview<=dt:
            self.preview = 0
            if self.round==self.rounds:
                return True
            self.round += 1
            self.new_shape()
            self.note = ""
            return
        self.preview = max(0,self.preview-dt)
        if self.running:
            self.step_time -= dt
            if self.step_time>0:
                return
            self.step_time = .19
            dx,dy = DIR[self.program[self.index]]
            x,y = self.pos%self.n+dx,self.pos//self.n+dy
            self.index += 1
            if not (0<=x<self.n and 0<=y<self.n) or y*self.n+x in self.walls:
                self.note = f"BLOCKED AT STEP {self.index}"
                self.running = False
                return False
            self.pos = y*self.n+x
            if self.index==len(self.program):
                self.running = False
                self.note = "ROUTE ENDED SHORT"
                return self.pos==self.n*self.n-1
