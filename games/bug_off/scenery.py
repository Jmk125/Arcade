"""Cached field props, drawn on a small pixel grid."""
import ecology
import frontier
import math
import random
import pygame as pg

d = pg.draw
INK = (15,17,33)
KINDS = {
    "RAINMIRE": ("willow","caps","willow"),
    "BONEYARD": ("skull","ribs","ribs"),
    "PRISM": ("spires","prism","spires"),
    "VERDANT": ("tree","stump","tree"),
    "RUSTBALL": ("tank","ribs","tank"),
    "FROSTBITE": ("spires","pine","pine"),
    "VIOLET": ("caps","spires","caps"),
    "SLUDGE": ("tank","caps","tank"),
    "CALDERA": ("vent","spires","vent"),
    "SUNDRIFT": ("cactus","skull","ribs"),
    "THE SHARD": ("prism","spires","prism"),
    "OVERGROWTH": ("tree","caps","stump"),
    "NEON CITY": ("tank","tower","tower"),
    "THE HIVE": ("eggs","vent","eggs"),
    "OCEANIC": ("coral","palm","palm"),
}


KINDS.update(frontier.PROPS)

def tint(c,k):
    return tuple(min(255,int(i*k)) for i in c)


def prop(th,r,var):
    name = th["name"]
    kind = KINDS[name][var%3]
    if kind in ("tower","palm") or (var==5 and name not in ("RAINMIRE","PRISM","BONEYARD")):
        return None
    s = pg.Surface((48,48),pg.SRCALPHA)
    rng = random.Random(r*57+var)
    glow = th["glow"]
    base = th["rock"]
    def oval(x,y,w,h,c):
        d.ellipse(s,c,(x-w,y-h,w*2,h*2))
    def poly(c,pts):
        d.polygon(s,c,pts)
    def line(c,pts,n=1):
        d.lines(s,c,False,pts,n)
    oval(25,28,21,17,(0,0,13,85))
    oval(24,25,20,18,INK)
    oval(24,24,19,17,tint(base,.56))
    oval(23,22,18,15,tint(base,.83))
    if kind in ("tree","willow","stump","pine"):
        leaf = (47,134,77) if kind=="tree" else (32,118,103)
        for i in range(9):
            a = i*.7
            x,y = int(24+19*math.sin(a)),int(24+18*math.cos(a))
            line((54,34,38),[(x,y),(24,23)],5)
            line((149,93,54),[(x,y-1),(24,22)],2)
        if kind=="stump":
            for w,c in enumerate([(54,34,38),(116,69,43),(202,138,70),(248,193,103),(172,98,61),(219,157,79),(152,82,48)]):
                oval(23,19,16-w*2,14-w*2,c)
            line((68,42,42),[(9,14),(16,16),(19,14),(22,19)],2)
        elif kind=="pine":
            for j in range(3):
                y,w = 36-8*j,20-5*j
                for dy,col in [(3,INK),(1,(47,102,118)),(-2,(181,222,236)),(-4,(239,252,255))]:
                    poly(col,[(24,y-16),(24+w,y+dy),(29,y-3+dy),(23,y+2+dy),(18,y-2+dy),(24-w,y+dy)])
        else:
            for x,y,w in [(14,25,11),(32,24,12),(23,29,10),(13,15,10),(34,14,10),(23,12,11)]:
                if kind=="willow":
                    for a in range(x-w+2,x+w,3):
                        s.fill((36,151,121),(a,y,1,rng.randint(9,17)))
                for dy,c in [(3,INK),(1,tint(leaf,.6)),(-1,leaf),(-4,tint(leaf,1.35))]:
                    oval(x,y+dy,w,w-3,c)
                for i in range(6):
                    s.fill(tint(leaf,1.68),(x+rng.randint(-6,4),y-rng.randrange(2,8),3,1))
    elif kind in ("ribs","skull"):
        bone = (248,215,147)
        if kind=="ribs":
            line(INK,[(5,35),(41,12)],8)
            for i in range(5):
                x,y = 9+i*7,32-i*4
                for sign in (-1,1):
                    pts = [(x,y),(x+3*sign,y+5*sign),(x+2*sign,y+10*sign),(x-2*sign,y+12*sign)]
                    for n,col in [(6,INK),(4,(170,114,75)),(2,bone)]:
                        line(col,pts,n)
        else:
            for a in (1,-1):
                pts = [(24+10*a,20),(24+19*a,11),(24+20*a,3)]
                line(INK,pts,7)
                line(bone,pts,4)
            for dy,col in [(3,INK),(1,(168,109,74)),(-1,bone)]:
                poly(col,[(10,12+dy),(24,6+dy),(38,12+dy),(39,24+dy),(31,29+dy),(29,40+dy),(19,40+dy),(17,29+dy),(9,24+dy)])
            for x in (16,32):
                oval(x,21,5,6,INK)
                oval(24+(x-24)//3,33,1,3,INK)
            line((163,97,67),[(22,7),(20,11),(25,13),(23,17)])
    elif kind in ("spires","prism"):
        for x,y,h in ([(24,39,37)] if kind=="prism" else [(13,33,24),(34,34,22),(23,39,36)]):
            w = h//(2 if kind=="prism" else 3)
            pts = [(x-w,y-h//2),(x-2,y-h),(x+w,y-h*2//3),(x+w//2,y-3),(x,y),(x-w+3,y-6)]
            poly(tint(glow,.4),pts)
            poly(tint(glow,.73),[pts[0],pts[1],(x+2,y-h//2),pts[4],pts[5]])
            poly(glow,[pts[0],pts[1],pts[2],(x+2,y-h//2)])
            line((238,255,255),[pts[1],pts[0],(x+2,y-h//2),pts[4]])
            d.polygon(s,INK,pts,2)
            if kind=="prism":
                poly(INK,[(24,13),(31,21),(24,31),(17,21)])
                oval(24,21,3,5,glow)
    elif kind=="tank":
        for x,y in [(15,17),(32,18),(23,29)]:
            for z,c in [(6,INK),(4,tint(base,.54)),(1,glow),(-1,INK),(-3,base),(-5,tint(base,1.3))]:
                oval(x,y+z,10,8,c)
            oval(x+4,y-6,3,2,INK)
            s.fill(glow,(x-6,y-7,4,2))
    elif kind in ("coral","cactus"):
        col = (242,115,93) if kind=="coral" else (85,152,84)
        for x,y in [(14,17),(32,22),(24,9)]:
            pts = [(23,36),(23,30),(x,27),(x,y)]
            for w,c in [(12,INK),(9,col),(3,tint(col,1.4))]:
                line(c,pts,w)
                d.circle(s,c,(x,y),w//2)
            oval(x,y-4,3,2,(255,196,98))
    elif kind=="vent":
        for w,h,y,c in [(19,15,23,INK),(17,13,22,base),(15,11,19,tint(base,.6)),(13,9,18,INK),(10,6,20,glow),(6,4,21,tint(glow,.5))]:
            oval(24,y,w,h,c)
        for x in (11,22,35):
            line(glow,[(x,30),(x+3,34),(x+2,38)],2)
    else:
        for x,y,w in [(14,24,11),(32,27,12),(23,14,13)]:
            egg = kind=="eggs"
            h = w if egg else w*2//3
            oval(x,y+6,6,10,INK)
            oval(x,y+5,4,9,(195,163,124))
            for dy,c in [(2,INK),(0,tint(glow,.47)),(-2,tint(glow,.78))]:
                oval(x,y+dy,w,h,c)
            oval(x-3,y-5,4,2,glow)
            oval(x+5,y-2,2,2,glow)
    frontier.prop(s,kind,th,var)
    if var>=3:
        s = pg.transform.flip(s,True,False)
    return pg.transform.scale(s,(2*r+10,2*r+10))

def pool(a,b):
    s = pg.Surface((2*a+24,2*b+24),pg.SRCALPHA)
    rng = random.Random(a)
    for pad,c in [(7,(41,87,65)),(4,(89,121,77)),(1,(16,50,56)),(0,(54,159,153)),(-4,(29,117,132)),(-14,(22,88,118)),(-30,(21,72,104))]:
        points = []
        for i in range(96):
            angle = i*math.tau/96
            radius = ecology.shoreline(angle,a)
            points.append((12+a+(a*radius+pad)*math.cos(angle),
                           12+b+(b*radius+pad)*math.sin(angle)))
        d.polygon(s,c,points)
    for i in range(95):
        x,y = rng.randint(-a,a),rng.randint(-b,b)
        if (x/a)**2+(y/b)**2<.51:
            s.fill((42,118,143),(a+12+x,b+12+y,rng.randint(3,15),1))
    for i in range(35):
        t = rng.random()*math.tau
        edge = ecology.shoreline(t,a)
        x,y = a+12+int(a*edge*math.cos(t)),b+12+int(b*edge*math.sin(t))
        for j in range(5):
            u = x+rng.randint(-7,7)
            d.line(s,rng.choice([(52,119,73),(140,170,83)]),(u,y),(u+rng.randint(-5,5),y-rng.randint(4,12)),2)
        if i%3==0:
            x,y = a+12+int(a*.78*edge*math.cos(t)),b+12+int(b*.78*edge*math.sin(t))
            d.ellipse(s,(13,54,64),(x-8,y-4,16,12))
            d.ellipse(s,(82,154,84),(x-8,y-6,16,12))
            s.fill((255,176,173),(x-2,y-6,5,4))
    return s


def terrain(s,g,cx,cy,cache):
    w,h = s.get_size()
    th = g.theme
    # Sparse, walkable fragments. Stable across both players' cameras.
    for i in range(cx//96,(cx+w)//96+1):
        for j in range(cy//96,(cy+h)//96+1):
            z = ((i*73856093 ^ j*19349663 ^ g.seed)*2654435761)&0xffffffff
            x,y = i*96+20+z%55,j*96+21+(z>>9)%54
            if not (20<x<g.W-20 and 20<y<g.H-20) or z%5==0:
                continue
            if th["name"] in ("OCEANIC","CORALLIA") and ecology.ocean_cell(x//64,y//64,True)!="island":
                continue
            key = ("debris",z%11)
            if key not in cache:
                rng = random.Random(z%11)
                patch = cache[key] = pg.Surface((40,40),pg.SRCALPHA)
                for k in range(rng.randint(2,6)):
                    u,v = rng.randrange(7,33),rng.randrange(10,33)
                    color = tint(th["rock"],rng.uniform(.72,1.12))
                    d.ellipse(patch,th["edge"],(u-3,v-1,7,4))
                    if th["name"] in ("VERDANT","RAINMIRE","SLUDGE","OVERGROWTH"):
                        for dx in (-4,1,4):
                            d.line(patch,color,(u,v),(u+dx,v-rng.randint(4,10)),2)
                    elif th["name"] in ("OCEANIC","CORALLIA"):
                        d.arc(patch,(255,240,203),(u-4,v-6,9,8),0,math.pi,3)
                    elif th["name"] in ("PRISM","VIOLET","FROSTBITE","CALDERA") and z%11<6:
                        d.polygon(patch,color,[(u-3,v),(u+2,v-8),(u+3,v)])
                        d.line(patch,tint(th["glow"],.72),(u-2,v),(u+2,v-8))
                    else:
                        d.ellipse(patch,color,(u-3,v-3,6,4))
                        patch.fill(tint(color,1.25),(u-2,v-3,3,1))
            s.blit(cache[key],(x-cx-20,y-cy-20))
    for x,y,a,b in g.ponds:
        x,y = x-cx,y-cy
        if -a-12<x<w+a+12 and -b-12<y<h+b+12:
            key = ("pond",a,b)
            if key not in cache:
                cache[key] = pool(a,b)
            s.blit(cache[key],(x-a-12,y-b-12))
            for i in range(20):
                t = g.t*2.2+i*.37
                phase = int(t)*19+i*67
                r = 2+int(t%1*9)
                radius = .68*abs(math.cos(phase*.7))
                u = x+int(radius*a*math.cos(phase))
                v = y+int(radius*b*math.sin(phase))
                d.ellipse(s,(79,162,177),(u-r,v-r//2,2*r,r),1)


def rain(s,t,cx,cy):
    w,h = s.get_size()
    for i in range(w*h//2900):
        speed = 284+i%4*65
        x = ((i*17597 ^ i*313)-cx-int(t*speed*.27))%(w+8)
        y = ((i*7319 ^ i*571)-cy+int(t*speed))%(h+20)-20
        d.line(s,(130,185,198) if i%4==3 else (77,132,149),(x,y),(x-3,y+8+i%7))
