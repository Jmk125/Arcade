"""Pixel panels for the field exercises, in a 420 x 540 player viewport."""
import pygame
import drills
import lab_art

INK = (6,10,18)
CELL = (21,32,52)
EDGE = (56,77,103)
WHITE = (237,245,255)
MUTED = (158,180,207)
GOLD = (255,218,92)
OK = (92,246,163)
BAD = (255,99,114)
BLUE = (76,211,255)
PINK = (255,110,202)
COLORS = dict(zip(drills.CATALOG,(GOLD,OK,BLUE,(78,244,216),PINK,(255,156,84),
                                  BAD,(241,183,109),(120,191,255),(208,143,255),
                                  BLUE,OK,GOLD)))
COLORS.update({k:(BLUE,GOLD,PINK,OK)[i%4] for i,k in enumerate(drills.lab.LESSONS)})
d = pygame.draw


def panel(renderer,surf,o,t):
    b = o.board
    k = b.kind
    if k in drills.lab.LESSONS:
        return lab_art.panel(renderer,surf,b,t)
    col = COLORS[k]

    def label(text,y,color=WHITE,size=8,x=210):
        renderer.fonts.text(surf,str(text),size,color,(x,y),"mc")

    def box(rect,selected=False,lit=False):
        d.rect(surf,(26,70,76) if lit else CELL,rect)
        d.rect(surf,GOLD if selected else col if lit else EDGE,rect,3 if selected else 1)

    controls = "MOVE SELECT   FIRE DOWN EDIT   FIRE RIGHT CHECK"
    if k=="shape":
        tints = (BLUE,PINK,OK,(255,156,84),(208,143,255),(120,191,255),(241,183,109))
        size,left,top = 32,98,116

        def piece(cells,x,y,side,color,edge=None,inset=0):
            for i,j in cells:
                u,v = x+i*side,y+j*side
                surf.fill(color,(u+inset,v+inset,side-inset*2,side-inset*2))
                if edge is None:
                    continue
                for dx,dy in drills.VECTORS:   # outline only the outside of the shape
                    if (i+dx,j+dy) not in cells:
                        surf.fill(edge,(u+(side-3 if dx==1 else 0),v+(side-3 if dy==1 else 0),
                                        3 if dx else side,3 if dy else side))

        label(f"BUILD THE CUTOUT    {b.round} / {b.rounds}",101,WHITE,10)
        box((left-6,top-6,size*7+12,size*7+12))
        for x in range(8):
            for y in range(8):
                surf.fill(EDGE,(left+x*size-1,top+y*size-1,2,2))
        hole = set(b.target)
        piece(hole,left,top,size,INK,WHITE if b.preview else GOLD)
        for i,(x,y) in b.placed.items():
            piece(set(b.pieces[i]),left+x*size,top+y*size,size,tints[i],
                  WHITE if i==b.cursor else INK)
        if b.cursor not in b.placed and not b.preview:
            piece(set(b.pieces[b.cursor]),left+b.x*size,top+b.y*size,size,tints[b.cursor],
                  OK if b.fits() else BAD,5)
        count = len(b.pieces)
        for i,cells in enumerate(b.pieces):
            x = 210+(2*i-count+1)*26
            box((x-24,351,48,50),i==b.cursor,i in b.placed)
            w,h = drills.extent(cells)
            piece(set(cells),x-w*4,376-h*4,8,MUTED if i in b.placed else tints[i])
        label("LIT PIECES ARE IN PLACE",413,MUTED)
        controls = "L/R PICK   UP TURN   DOWN PLACE/LIFT"
    elif k=="sequence":
        label("WHAT COMES NEXT?",131,GOLD,14)
        for i,value in enumerate(b.series+["?"]):
            x = 60+i*60
            box((x-26,177,52,58))
            label(value,206,GOLD if i==5 else WHITE,16,x)
        for i,value in enumerate(b.choices):
            x = 90+i*80
            box((x-34,302,68,64),i==b.cursor)
            label(value,334,GOLD if i==b.cursor else WHITE,16,x)
        controls = "MOVE   SELECT      FIRE RIGHT   CHECK"
    elif k in ("grid","binary","cargo"):
        if k=="cargo":
            l,r = b.sums()
            a,z = b.arms
            label("BALANCE BOTH SIDES   MASS X ARM",112)
            label(f"{l} x {a} = {l*a}",154,BLUE,12,113)
            label(f"{r} x {z} = {r*z}",154,PINK,12,307)
            tilt = max(-22,min(22,(l*a-r*z)*2))
            pivot = 78+round(264*a/(a+z))
            d.polygon(surf,GOLD,[(pivot,206),(pivot-22,239),(pivot+22,239)])
            left_y = 206+round(tilt*a/z)
            d.line(surf,WHITE,(78,left_y),(342,206-tilt),5)
            for x,y,color in [(78,left_y,BLUE),(342,206-tilt,PINK)]:
                d.rect(surf,color,(x-22,y-17,44,15))
                d.line(surf,INK,(x-17,y-15),(x+16,y-4),2)
            label("TOGGLE A CRATE BETWEEN LEFT AND RIGHT",262,MUTED)
        else:
            unit = "V" if k=="grid" else ""
            label("SERIES CIRCUIT" if k=="grid" else "DECIMAL TARGET",117,MUTED)
            label(f"{b.target}{unit}",162,col,32)
            if k=="grid":
                if b.submitted is None:
                    label("CHECK TO REVEAL OUTPUT",213,MUTED,12)
                else:
                    label(f"OUTPUT  {b.submitted}V",213,OK if b.submitted==b.target and len(b.marked)==b.need else BAD,16)
            else:
                r = b.sums()[1]
                label(f"OUTPUT  {r}",213,OK if r==b.target else WHITE,16)
            label(f"CELLS  {len(b.marked)} / {b.need}" if k=="grid" else
                  "ON = 1    OFF = 0",254,GOLD)
        step = 364//b.cols
        for i,v in enumerate(b.values):
            x = 210+(2*i-b.cols+1)*step//2
            on = i in b.marked
            box((x-step//2+3,292,step-6,78),i==b.cursor,on)
            label(v,313,WHITE,12,x)
            if k=="cargo":
                label("R" if on else "L",348,PINK if on else BLUE,12,x)
            elif k=="grid":
                d.rect(surf,OK if on else EDGE,(x-13,341,25,12),2)
                d.rect(surf,OK if on else EDGE,(x+12,344,3,6))
                if on:
                    d.rect(surf,OK,(x-10,344,19,6))
            else:
                label(int(on),348,OK if on else MUTED,16,x)
    elif k=="alien":
        label("MATCH THE SPECIMEN TO THE FIELD GUIDE",108)
        legs,eyes,wings = drills.TRAITS[b.species]
        for side in (-1,1):
            if wings:
                d.ellipse(surf,(121,191,230),(210+side*49-26,137,52,33))
                d.ellipse(surf,WHITE,(210+side*49-26,137,52,33),2)
            for i in range(legs//2):
                y = 162+13*i
                d.lines(surf,GOLD,False,[(210+side*12,y),(210+side*40,y+7),(210+side*53,y+3)],4)
        d.ellipse(surf,(38,145,103),(187,143,46,64))
        for y in (174,184,194):
            d.line(surf,(24,79,64),(196,y),(224,y),3)
        d.ellipse(surf,OK,(181,127,58,42))
        for i in range(eyes):
            x = 210+(2*i-eyes+1)*8
            d.circle(surf,INK,(x,146),7)
            d.circle(surf,WHITE,(x+2,144),2)
        label("SPECIES        LEGS    EYES    WINGS",228,MUTED)
        for i,ident in enumerate(b.choices):
            legs,eyes,wings = drills.TRAITS[ident]
            y = 254+26*i
            box((40,y-11,340,23),i==b.cursor)
            label(drills.SPECIES[ident],y,col,8,103)
            for x,v in zip((208,272,340),(legs,eyes,"YES" if wings else "NO")):
                label(v,y,WHITE,8,x)
        controls = "MOVE UP/DOWN   FIRE DOWN IDENTIFY"
    elif k=="code":
        label(f"DIGITS 1-{b.symbols}    NO REPEATS IN THE SECRET",112)
        for i,v in enumerate(b.guess):
            x = 210+(2*i-b.cols+1)*34
            box((x-26,138,52,54),i==b.cursor)
            label(v,165,col,16,x)
        label("GUESS       EXACT    MISPLACED",220,MUTED)
        for i,(digits,exact,other) in enumerate(b.history):
            y = 248+30*i
            label(" ".join(map(str,digits)),y,WHITE,12,116)
            label(exact,y,OK,12,214)
            label(other,y,GOLD,12,310)
        controls = "L/R SLOT   UP/DOWN DIGIT   FIRE RIGHT TRY"
    else:
        n = b.n
        step = 240//n
        def xy(x,y):
            return 210+(2*x-n+1)*step//2,265+(2*y-n+1)*step//2
        if k=="flip":
            label("SWITCH OFF ALL LIGHTS",106,GOLD,12)
            label("EACH SWITCH ALSO FLIPS ITS FOUR NEIGHBORS",126)
        elif k=="radar":
            label(f"MEMORIZE   {int(b.preview+.99)}" if b.preview else
                  f"MARK THE BLIPS   {len(b.marked)}/{len(b.blips)}",115,OK)
        elif k=="mines":
            label(f"FLAG {len(b.mines)} MINES   NUMBERS COUNT ALL 8 SIDES",115,GOLD)
        elif k=="drone":
            label("TAP MOVE TO PROGRAM THE DRONE",115)
            controls = "FIRE LEFT UNDO   FIRE RIGHT RUN"
        else:
            label("CONNECT THE COOLANT" if k=="pipe" else "REFLECT THE BEAM",115,col)
            label("IN",xy(0,b.entry)[1],BLUE,8,37)
            label("OUT",xy(0,b.exit)[1],OK,8,380)
            controls = "MOVE SELECT   FIRE DOWN TURN   FIRE RIGHT CHECK"
        if k=="pipe":
            wet,connected = b.water()
        for i in range(n*n):
            x,y = xy(i%n,i//n)
            left,top = x-step//2,y-step//2
            selected = i==b.cursor and k!="drone" and not b.preview
            box((left+1,top+1,step-2,step-2),selected,i in b.marked)
            if k=="flip":
                d.circle(surf,OK if i in b.marked else EDGE,(x,y),step//4)
                d.circle(surf,WHITE if i in b.marked else INK,(x,y),step//7)
            elif k=="pipe":
                color = BLUE if i in wet else MUTED
                for j,(dx,dy) in enumerate(drills.VECTORS):
                    if b.pipes[i]&(1<<j):
                        d.line(surf,color,(x,y),(x+dx*step//2,y+dy*step//2),9)
                d.circle(surf,color,(x,y),5)
            elif k=="laser" and i in b.mirrors:
                h = step//3
                a = h if b.mirrors[i] else -h
                d.line(surf,WHITE,(x-h,y-a),(x+h,y+a),5)
            elif k=="mines":
                if i in b.hidden:
                    label("!" if i in b.marked else "?",y,BAD if i in b.marked else GOLD,16,x)
                else:
                    label(b.clues[i],y,BLUE if b.clues[i] else EDGE,12,x)
            elif k=="radar":
                if i in (b.blips if b.preview else b.marked):
                    d.circle(surf,OK,(x,y),9)
                    d.circle(surf,WHITE,(x,y),4)
                else:
                    d.circle(surf,EDGE,(x,y),2)
            elif k=="drone":
                if i in b.walls:
                    d.rect(surf,(123,77,82),(left+4,top+4,step-8,step-8))
                    label("X",y,BAD,12,x)
                if i==n*n-1:
                    d.circle(surf,OK,(x,y),15,4)
                if b.pos==i:
                    d.rect(surf,BLUE,(x-12,y-10,24,20))
                    d.rect(surf,INK,(x-9,y-5,18,7))
                    for a in (-5,5):
                        d.circle(surf,WHITE,(x+a,y-2),2)
        if k=="laser":
            points,connected = b.beam()
            ray = [(max(54,min(360,x)),max(133,min(396,y))) for x,y in (xy(*pt) for pt in points)]
            d.lines(surf,OK if connected else BAD,False,ray,3)
        if k=="drone":
            for i in range(b.limit):
                x = 210+(2*i-b.limit+1)*14
                if i<len(b.program):
                    renderer.arrow(surf,b.program[i],x,408,GOLD if b.running and i<b.index else BLUE)
                else:
                    d.line(surf,EDGE,(x-6,412),(x+6,412),2)
        if k in ("pipe","laser") and connected:
            label("CONNECTED   FIRE RIGHT TO FINISH",404,OK)
    if b.note:
        label(b.note,429,BAD if o.flash else GOLD)
    label(controls,452,WHITE)
