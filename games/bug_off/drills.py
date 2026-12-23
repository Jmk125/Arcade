"""Controller-based terminal exercises shared by missions and Academy."""
import math
import lab
import remote_ops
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
    "shape": ("SHAPE MATCH","SHAPES",1,"Pick the pieces that fill the cutout together.","Fire Left / Right picks, Up turns, Down places or lifts. Some pieces are decoys."),
    "flip": ("CIRCUIT FLIP","SWITCHES",1,"Turn off every light.","Fire Down flips a light and its four neighbors. Fire Right checks your work."),
    "sequence": ("SEQUENCE LOCK","PATTERN",1,"Find the next number in the pattern.","Look at the gaps between numbers. Move to choose. Fire Right checks your answer."),
}

CATALOG.update(lab.CATALOG)
CATALOG.update(remote_ops.CATALOG)

# Shape Match pieces. They can be turned but never mirrored, so L/J and S/Z differ.
SHAPES = tuple(tuple((x,y) for y,row in enumerate(s.split()) for x,v in enumerate(row) if v=="1") for s in (
    "111", "11 10",                                             # 3 squares
    "1111", "11 11", "111 010", "111 100", "111 001", "011 110", "110 011",   # 4
    "11 11 10", "11 11 01", "111 010 010", "101 111", "1111 1000", "100 100 111",   # 5
))
SHAPE_BOARD = 7


def turn(cells):
    """Quarter turn clockwise, shifted back to start at 0,0."""
    out = [(-y,x) for x,y in cells]
    left,top = min(x for x,y in out),min(y for x,y in out)
    return tuple(sorted((x-left,y-top) for x,y in out))


def extent(cells):
    return max(x for x,y in cells)+1,max(y for x,y in cells)+1


def at(cells,x,y):
    return {(x+i,y+j) for i,j in cells}


def make_cutout(count):
    """Pack `count` different pieces tightly together. Returns (shape ids, [(cells,x,y)])."""
    n = SHAPE_BOARD
    while True:
        ids = random.sample(range(len(SHAPES)),count)
        used,spots = set(),[]
        for i in ids:
            cells = tuple(sorted(SHAPES[i]))
            for _ in range(random.randrange(4)):
                cells = turn(cells)
            w,h = extent(cells)
            options = []
            for y in range(n-h+1):
                for x in range(n-w+1):
                    part = at(cells,x,y)
                    if part&used:
                        continue
                    touch = sum((a+dx,b+dy) in used for a,b in part for dx,dy in DIR.values())
                    if used and touch<2:
                        continue
                    # first piece near the middle, later ones hugging what is there
                    score = touch if used else -abs(x+w/2-n/2)-abs(y+h/2-n/2)
                    options.append((score+random.random()*1.5,x,y))
            if not options:
                break
            _,x,y = max(options)
            used |= at(cells,x,y)
            spots.append((cells,x,y))
        if len(spots)==count:
            return ids,spots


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
    def __new__(cls,kind,level,category="Mixed"):
        if kind in remote_ops.ROMS or kind==remote_ops.RARE:
            return remote_ops.Remote(kind,level)
        if kind in lab.LESSONS:
            return lab.Lab(kind,level,category)
        return super().__new__(cls)

    """All cursor movement uses the stick. Fire buttons edit or submit."""
    def __init__(self,kind,level,category="Mixed"):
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
            self.rounds = 1+(t==2)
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
                self.ready = False   # ignore a stick still held from walking up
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
        need,decoys = ((3,2),(4,2),(4,3))[self.tier]
        ids,spots = make_cutout(need)
        self.target = set().union(*(at(*spot) for spot in spots))
        others = random.sample([i for i in range(len(SHAPES)) if i not in ids],decoys)
        tray = [(cells,(x,y)) for cells,x,y in spots]+[(tuple(sorted(SHAPES[i])),None) for i in others]
        random.shuffle(tray)
        self.pieces,self.solution = [],{}
        for index,(cells,spot) in enumerate(tray):
            if spot:
                self.solution[index] = (cells,spot)
            for _ in range(random.randrange(4)):   # every piece starts turned at random
                cells = turn(cells)
            self.pieces.append(cells)
        self.placed = {}
        self.cursor = 0
        self.x = self.y = 1
        self.ready = False
        self.last = None

    def clamp(self):
        w,h = extent(self.pieces[self.cursor])
        self.x = min(SHAPE_BOARD-w,max(0,self.x))
        self.y = min(SHAPE_BOARD-h,max(0,self.y))

    def filled(self):
        return set().union(set(),*(at(self.pieces[i],*spot) for i,spot in self.placed.items()))

    def fits(self):
        part = at(self.pieces[self.cursor],self.x,self.y)
        return part<=self.target and not part&self.filled()

    def align(self,inp,dt):
        """Stick moves square by square. Fire left/right picks, up turns, down drops or lifts."""
        mx,my = inp.get("mx",0),inp.get("my",0)
        d = None
        if max(abs(mx),abs(my))>.3:
            d = ("r" if mx>0 else "l") if abs(mx)>=abs(my) else ("d" if my>0 else "u")
        self.delay -= dt
        if d is None:
            self.ready = True
        elif self.ready and self.cursor not in self.placed and (d!=self.last or self.delay<=0):
            self.delay = .28 if d!=self.last else .12
            self.x += DIR[d][0]
            self.y += DIR[d][1]
            self.clamp()
            self.note = ""
        self.last = d
        result = None
        for key in inp.get("fp",()):
            if key in ("l","r"):
                self.cursor = (self.cursor+(1 if key=="r" else -1))%len(self.pieces)
                self.note = ""
            elif key=="u" and self.cursor not in self.placed:
                w,h = extent(self.pieces[self.cursor])
                self.pieces[self.cursor] = turn(self.pieces[self.cursor])
                self.x += (w-h)//2          # turn about the middle
                self.y += (h-w)//2
                self.note = ""
            elif key=="d" and self.cursor in self.placed:
                self.x,self.y = self.placed.pop(self.cursor)
                self.note = ""
            elif key=="d":
                self.clamp()
                if not self.fits():
                    self.note = "IT DOESN'T FIT THERE"
                    continue
                self.placed[self.cursor] = (self.x,self.y)
                result = "guess"
                if self.filled()==self.target:
                    self.note = "PERFECT FIT"
                    self.preview = .7
                    break
                self.note = ""
                count = len(self.pieces)
                self.cursor = next((self.cursor+i)%count for i in range(1,count+1)
                                   if (self.cursor+i)%count not in self.placed)
            if self.cursor not in self.placed:
                self.clamp()
        return result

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
        if k=="drone":
            return self.steer(inp)
        mx,my = inp.get("mx",0),inp.get("my",0)
        d = ("r" if mx>0 else "l") if mx else ("d" if my>0 else "u") if my else None
        self.delay -= dt
        if d and (d!=self.last or self.delay<=0):
            self.delay = .30 if d!=self.last else .15
            self.move(d)
            self.note = ""
        self.last = d
        for button in inp.get("fp",()):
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

    def steer(self,inp):
        """One movement press queues one step. Fire right runs the route, fire left undoes."""
        mx,my = inp.get("mx",0),inp.get("my",0)
        d = None
        if max(abs(mx),abs(my))>.3:
            d = ("r" if mx>0 else "l") if abs(mx)>=abs(my) else ("d" if my>0 else "u")
        if d is None:
            self.ready = True
        elif self.ready and d!=self.last and len(self.program)<self.limit:
            self.program.append(d)
            self.pos = 0
            self.note = ""
        self.last = d
        for button in inp.get("fp",()):
            if button=="l" and self.program:
                self.program.pop()
                self.pos = 0
                self.note = ""
            elif button=="r" and self.program:
                self.running = True
                self.pos = self.step_time = self.index = 0
                self.note = ""
                return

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
