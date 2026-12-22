"""Expedition science terminals. All generated challenges have a known solution."""
import json
import math
import random
from pathlib import Path
from fractions import Fraction
from itertools import product

LESSONS = {
"archive":("RESTORE THE ARCHIVE","ARCHIVE","Recover lost Earth records.","Fire toward the answer. Read the fact and press Fire to continue."),
"gears":("GEAR FACTORY","GEARS","Fit gears for the target RPM and direction.","A larger output turns slower. An idler reverses the output direction."),
"orbit":("ORBITAL MECHANICS","ORBIT","Launch a probe through the satellite.","Gravity bends the flight path. Tune angle and speed, then launch."),
"dna":("DNA REPAIR","DNA","Complete the complementary strand.","A pairs with T. C pairs with G."),
"triangulate":("TRIANGULATION","SIGNAL","Locate the source using three ranges.","The transmitter lies on all three rings."),
"atom":("ATOMIC ASSEMBLY","ATOM","Build a neutral atom of the isotope shown.","Protons equal electrons. Mass number is protons plus neutrons."),
"fossil":("FOSSIL RESTORATION","FOSSIL","Rotate the broken fossil sections.","Match the spine and point the ribs down."),
"fractions":("FRACTION REACTOR","FRACTIONS","Fill the reactor exactly.","Add fractions using a common denominator."),
"timeline":("HISTORICAL TIMELINE","TIMELINE","Put events in chronological order.","Select the earliest first. Undo with Fire Up."),
"stars":("STAR NAVIGATOR","STARS","Match visible stars to a constellation.","Compare the bright stars to the reference maps."),
"gates":("LOGIC GATES","LOGIC","Route the input bits to the target output.","AND needs both. OR needs either. NOT inverts."),
"translate":("ALIEN TRANSLATOR","LANGUAGE","Decode a message from the examples.","Compare repeated words across transmissions."),
"diagnose":("CIRCUIT DIAGNOSIS","PROBE","Find the break in the circuit.","Test the output of each link. Find the first one with no signal."),
"logistics":("SUPPLY LOGISTICS","CARGO","Load the exact payload within the volume limit.","Check both mass and cargo space."),
"ecosystem":("ECOSYSTEM BALANCE","HABITAT","Stabilize all three populations.","Plants feed grazers. Grazers feed hunters. Keep both ratios stable."),
"chem":("CHEMICAL BALANCE","CHEMISTRY","Balance the equation with whole numbers.","Count atoms on each side. Use the smallest whole numbers."),
"shadow":("SHADOW CHAMBER","SHADOW","Rotate a block model to match its shadow.","Turn around two axes. Match the front view to the silhouette."),
"seismic":("SEISMIC SCANNER","SEISMIC","Match the reference wave in noisy signals.","Compare spacing and height of the peaks."),
"atlas":("WORLD ATLAS","ATLAS","Name the highlighted landmass or ocean.","North is up. Use the surrounding coastlines."),
"trajectory":("TRAJECTORY CONTROL","POD","Land the pod in a crosswind.","Horizontal drift equals wind speed times time. Offset it at release."),
}
CATALOG={k:(title,label,1,goal,tip) for k,(title,label,goal,tip) in LESSONS.items()}
BANK=json.loads(Path(__file__).with_name("archive.json").read_text(encoding="utf8"))
CATEGORIES=["Mixed"]+sorted({q["category"] for q in BANK})
DECK={}
EVENTS=[(1066,"Battle of Hastings"),(1215,"Magna Carta sealed"),(1776,"US declares independence"),
(1789,"French Revolution begins"),(1804,"Napoleon crowned emperor"),(1865,"US Civil War ends"),
(1903,"Wright brothers fly"),(1912,"Titanic sinks"),(1945,"United Nations founded"),
(1957,"Sputnik 1 launches"),(1969,"Apollo 11 Moon landing"),(1989,"Berlin Wall opens"),
(1998,"ISS assembly begins"),(2012,"Curiosity lands on Mars")]
STARS={"ORION":[(0,0),(5,1),(1,4),(2,3),(3,2),(1,6),(5,6)],
"CASSIOPEIA":[(0,1),(1,5),(3,2),(5,5),(6,0)],
"BIG DIPPER":[(0,0),(1,1),(2,1),(3,2),(6,2),(5,5),(3,5)],
"CRUX":[(3,0),(0,3),(5,3),(3,6),(2,4)]}
LAND={"NORTH AMERICA": [(0,2),(2,1),(6,1),(7,2),(5,3),(4,5),(5,6),(3,5),(2,3)],
"SOUTH AMERICA":[(5,6),(7,6),(8,7),(6,10),(5,11),(5,9),(4,7)],
"AFRICA":[(9,4),(12,4),(13,6),(14,6),(12,9),(11,9),(10,7),(8,6)],
"EUROPE":[(9,4),(9,3),(11,1),(13,2),(12,4)],
"ASIA":[(12,4),(13,1),(19,1),(20,2),(18,3),(17,5),(17,6),(15,4),(14,6)],
"AUSTRALIA":[(17,8),(19,7),(20,9),(19,10),(17,10)]}
OCEANS={"PACIFIC OCEAN":(2,7),"ATLANTIC OCEAN":(7,4),"INDIAN OCEAN":(15,8),"ARCTIC OCEAN":(10,0)}
ATLAS=list(LAND)+list(OCEANS)
CHEM=[("H2","O2","H2O",[2,1,2]),("N2","H2","NH3",[1,3,2]),("Na","Cl2","NaCl",[2,1,2]),
("Al","O2","Al2O3",[4,3,2]),("Fe","O2","Fe2O3",[4,3,2]),("Mg","O2","MgO",[2,1,2]),
("P4","O2","P2O5",[1,5,2])]
PICK={"archive","stars","translate","seismic","atlas"}
SELECT={"timeline","logistics","fractions","diagnose"}


def turn(blocks,axis):
    return [(-z,y,x) if axis==0 else (x,-z,y) for x,y,z in blocks]


def silhouette(blocks):
    return {(x,y) for x,y,z in blocks}


def orbit(angle,speed):
    x,y=23.,118.
    vx,vy=speed*math.cos(math.radians(angle)),-speed*math.sin(math.radians(angle))
    pts=[]
    for _ in range(160):
        pts.append((round(x),round(y)))
        dx,dy=180-x,93-y
        r=math.hypot(dx,dy)
        if r<21 or not (0<x<370 and 0<y<170):break
        vx+=200*dx/r**3
        vy+=200*dy/r**3
        x+=vx
        y+=vy
    return pts


class Lab:
    def __init__(self,kind,level,category="Mixed"):
        self.kind,self.category=kind,category
        self.tier=int(level>=3)+int(level>=6)
        self.round=1
        self.rounds=3+self.tier if kind=="archive" else 1+self.tier if kind in PICK else 1
        self.last=None
        self.delay=0
        self.preview=self.running=False
        self.start()

    def setup(self,labels,options,answer):
        self.labels,self.options,self.answer=labels,options,answer
        self.values=[random.choice(row) for row in options]
        if self.values==answer:
            self.values[0]=options[0][(options[0].index(answer[0])+1)%len(options[0])]

    def quiz(self,prompt,choices,answer,fact):
        self.prompt,self.choices,self.answer,self.fact=prompt,list(choices),answer,fact
        random.shuffle(self.choices)

    def start(self):
        k,t=self.kind,self.tier
        self.cursor=0
        self.marked=[]
        self.note=""
        self.solved=False
        self.flight=0
        self.prompt=LESSONS[k][2]
        self.values=[]
        if k=="archive":
            bag=DECK.setdefault(self.category,[])
            if not bag:
                bag.extend(q for q in BANK if self.category in ("Mixed",q["category"]))
                random.shuffle(bag)
            q=bag.pop()
            self.subject=q["category"]
            self.quiz(q["question"],q["choices"],q["answer"],q["explanation"])
        elif k=="gears":
            teeth=[8,12,16,24,32,48]
            a,b=random.sample(teeth,2)
            self.rpm=random.choice([60,120,180])
            self.teeth=a
            self.setup(["OUTPUT TEETH","DIRECTION GEAR"],[teeth,["NONE","IDLER"]],[b,random.choice(["NONE","IDLER"])])
        elif k=="dna":
            self.chain="".join(random.choices("ATCG",k=4+t))
            self.setup(list(self.chain),["ATCG"]*len(self.chain),list(self.chain.translate(str.maketrans("ATCG","TAGC"))))
        elif k=="atom":
            name,z,m=random.choice([("CARBON",6,12),("HELIUM",2,4),("LITHIUM",3,7),("OXYGEN",8,16),
                ("BORON",5,11),("NEON",10,20),("NITROGEN",7,14),("SODIUM",11,23)])
            self.prompt=f"{name}-{m}   /   ATOMIC NUMBER {z}"
            self.setup(["PROTONS","NEUTRONS","ELECTRONS"],[range(14)]*3,[z,m-z,z])
        elif k=="triangulate":
            self.n=6+t
            self.answer=[random.randrange(self.n) for _ in range(2)]
            self.values=[0,0] if self.answer!=[0,0] else [1,1]
        elif k=="fossil":
            self.setup(list("ABCDE"),[range(4)]*5,[0]*5)
        elif k in ("fractions","logistics"):
            self.items=random.sample([Fraction(i,j) for i,j in [(1,2),(1,3),(1,4),(1,6),(1,8),(1,12),(3,8),(2,3),(5,12)]],6)
            self.volume=random.sample(range(1,10),6)
            self.answer=random.sample(range(6),2+t)
            if k=="logistics":self.items=random.sample(range(2,19),6)
            self.target=sum(self.items[i] for i in self.answer)
            self.limit=sum(self.volume[i] for i in self.answer)
        elif k=="timeline":
            self.events=random.sample(EVENTS,4+t)
            self.items=[s for y,s in self.events]
            self.answer=sorted(range(len(self.items)),key=lambda i:self.events[i][0])
        elif k=="stars":
            a=random.choice(list(STARS))
            self.points=random.sample(STARS[a],len(STARS[a])-t)
            self.quiz("Identify the star pattern.",list(STARS),a,"Compare the visible stars with the full pattern.")
        elif k=="gates":
            self.bits=random.choices([0,1],k=3)
            self.setup(["A + B","RESULT + C","OUTPUT"],[["OR","AND"],["AND","OR"],["PASS","NOT"]],
                       [random.choice(["OR","AND"]),random.choice(["OR","AND"]),random.choice(["PASS","NOT"])])
            self.target=self.logic(self.answer)
            if self.logic(self.values)==self.target:self.shift(2,1)
        elif k=="translate":
            nouns=random.sample(["STAR","BUG","WATER","MOON","SHIP","ROCK"],3)
            words=random.sample(["RED","BIG","COLD","BLUE","NEW"],3)
            self.clues=["KAI NO = "+words[0]+" "+nouns[0],"ZUN NO = "+words[1]+" "+nouns[0],
                        "KAI RA = "+words[0]+" "+nouns[1],"VEX MI = "+words[2]+" "+nouns[2]]
            a=words[1]+" "+nouns[1]
            self.quiz("What does ZUN RA mean?",[a,words[0]+" "+nouns[2],words[1]+" "+nouns[0],words[2]+" "+nouns[1]],a,
                "ZUN means "+words[1]+". RA means "+nouns[1]+".")
        elif k=="diagnose":
            self.items=list("ABCDEFG"[:5+t])
            self.answer=random.randrange(len(self.items))
        elif k=="ecosystem":
            h=random.randint(1,3)
            self.ratios=(random.randint(2,3),random.randint(2,3))
            g=h*self.ratios[1]
            self.setup(["PLANTS","GRAZERS","HUNTERS"],[range(1,28),range(1,10),range(1,4)],[g*self.ratios[0],g,h])
            self.total=sum(self.answer)
        elif k=="chem":
            a,b,c,solution=random.choice(CHEM[:3+2*t])
            self.setup([a,b,c],[range(1,6)]*3,solution)
        elif k=="shadow":
            self.blocks=[(0,0,0),(1,0,0),(1,1,0),(1,1,1),(0,0,-1),(-1,0,-1)]
            variants=[(i,j) for i,j in product(range(4),repeat=2) if silhouette(self.rotated(i,j))!=silhouette(self.blocks)]
            self.answer=random.choice(variants)
            self.target=silhouette(self.rotated(*self.answer))
            self.values=[0,0]
        elif k=="seismic":
            a=random.randrange(4)
            self.waves=random.sample(range(2,9),4)
            self.quiz("Match the reference signal.",list(range(4)),a,"The matching signal has the same cycle count.")
        elif k=="atlas":
            a=random.choice(ATLAS)
            self.quiz("Identify the highlighted region.",[a]+random.sample([x for x in ATLAS if x!=a],3),a,a+" highlighted on a schematic map.")
        elif k=="trajectory":
            self.wind=random.choice([-5,-4,-3,2,3,4,5])
            self.seconds=random.randint(3,6)
            self.target=random.randrange(35,66)
            self.setup(["RELEASE X"],[range(101)],[self.target-self.wind*self.seconds])
            self.values=[self.target]
        elif k=="orbit":
            angles=[5,10,15,20,25,30,35]
            speeds=[2,3,4,5,6]
            candidates=[(a,v) for a in angles for v in speeds if orbit(a,v)[-1][0]>330]
            a,v=random.choice(candidates)
            self.setup(["ANGLE","SPEED"],[angles,speeds],[a,v])
            self.target=next(p for p in orbit(a,v) if p[0]>300)
            self.path=orbit(*self.values)

    def rotated(self,i,j):
        blocks=self.blocks
        for axis,count in enumerate((i,j)):
            for _ in range(count):blocks=turn(blocks,axis)
        return blocks

    def logic(self,values):
        a,b,c=self.bits
        for op,v in zip(values,[b,c]):
            a=(a & v) if op=="AND" else (a | v)
        return a^int(values[2]=="NOT")

    def shift(self,i,n):
        row=self.options[i]
        self.values[i]=row[(row.index(self.values[i])+n)%len(row)]

    def valid(self):
        k=self.kind
        if k=="timeline":return self.marked==self.answer
        if k=="diagnose":return self.cursor==self.answer
        if k in ("fractions","logistics"):
            return sum(self.items[i] for i in self.marked)==self.target and (
                k=="fractions" or sum(self.volume[i] for i in self.marked)<=self.limit)
        if k=="shadow":return silhouette(self.rotated(*self.values))==self.target
        if k=="gates":return self.logic(self.values)==self.target
        if k=="orbit":return any(math.dist(p,self.target)<7 for p in self.path)
        return self.values==self.answer

    def input(self,inp,dt):
        k=self.kind
        fp=inp.get("fp",[])
        if self.flight:return
        if self.solved:
            if not fp or self.delay>0:return
            if self.round==self.rounds:return True
            self.round+=1
            self.start()
            return "guess"
        if k in PICK:
            if not fp:return
            i="ulrd".index(fp[0])
            if i in self.marked:return
            if self.choices[i]!=self.answer:
                self.marked.append(i)
                return False
            self.solved=True
            self.delay=.3
            return "guess"
        mx,my=int(inp.get("mx",0)),int(inp.get("my",0))
        direction=(mx,my)
        if (mx or my) and (direction!=self.last or self.delay<=0):
            self.delay=.27 if direction!=self.last else .095
            if k in ("shadow","triangulate"):
                n=4 if k=="shadow" else self.n
                self.values=[(a+b)%n for a,b in zip(self.values,direction)]
            elif k in SELECT:
                self.cursor=(self.cursor+(mx or my))%len(self.items)
            elif k=="trajectory":
                self.values[0]=max(0,min(100,self.values[0]+(mx or -my)))
            else:
                self.cursor=(self.cursor+mx)%len(self.values)
                if my:self.shift(self.cursor,-my)
        self.last=direction
        if "d" in fp and k in SELECT:
            if self.cursor in self.marked:
                if k!="diagnose":self.marked.remove(self.cursor)
            else:self.marked.append(self.cursor)
        if "u" in fp and self.marked and k=="timeline":self.marked.pop()
        if "r" in fp:
            if k in ("orbit","trajectory"):
                if k=="orbit":self.path=orbit(*self.values)
                self.flight=.95
                return
            if self.valid():return True
            self.note="TRY AGAIN"
            return False

    def tick(self,dt):
        self.delay-=dt
        if self.flight:
            self.flight=max(0,self.flight-dt)
            if not self.flight:
                if self.valid():return True
                self.note="MISSED   ADJUST AND RETRY"
                return False
