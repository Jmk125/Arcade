"""Diagrams for 420-pixel split-screen terminals."""
import math
import textwrap
import pygame as pg
import lab

D=pg.draw
PAPER=(17,32,52)
LINE=(64,91,121)
INK=(6,12,28)
GOLD=(255,216,83)
ICE=(90,219,255)
WHITE=(231,242,255)
GREEN=(99,242,159)
RED=(255,100,103)


def panel(r,s,b,t):
    k=b.kind
    def text(msg,y,color=WHITE,size=10,x=210):
        r.fonts.text(s,str(msg).upper(),size,color,(x,y),"mc",shadow=False)
    def frame(rect,edge=LINE):
        s.fill(PAPER,rect)
        D.rect(s,edge,rect,2)
    def stars(name,x,y,scale):
        for a,c in name:
            D.circle(s,WHITE,(x+a*scale,y+c*scale),max(2,scale//4))
    def wave(n,x,y,w,noise):
        pts=[(x+j,y+int(11*math.sin(j*math.tau*n/w)+noise*math.sin(j*3))) for j in range(w)]
        D.lines(s,ICE,False,pts,2)
    frame((24,96,372,179))
    if k in lab.PICK:
        text(f"{getattr(b,'subject','SCAN')}  {b.round}/{b.rounds}",110,GOLD)
        if k=="archive":
            lines=textwrap.wrap(b.prompt,28)
            for i,line in enumerate(lines):text(line,187+(i-(len(lines)-1)/2)*21,WHITE,12)
        elif k=="stars":
            stars(b.points,152,126,16)
        elif k=="translate":
            for i,c in enumerate(b.clues):text(c,139+23*i,ICE)
        elif k=="atlas":
            for name,pts in lab.LAND.items():
                D.polygon(s,GOLD if name==b.answer else (58,143,119),[(70+x*14,127+y*11) for x,y in pts])
            if b.answer in lab.OCEANS:
                x,y=lab.OCEANS[b.answer]
                D.circle(s,GOLD,(70+x*14,127+y*11),7)
        elif k=="seismic":
            wave(b.waves[b.answer],134,177,152,0)
        if k!="archive":text(b.prompt,261,ICE,8)
        for i,a in enumerate(b.choices):
            x,y=30+(i%2)*183,284+i//2*68
            color=GREEN if b.solved and a==b.answer else RED if i in b.marked else LINE
            frame((x,y,177,62),color)
            r.arrow(s,"ulrd"[i],x+16,y+30,GOLD)
            if k=="seismic":wave(b.waves[a],x+29,y+32,135,3)
            else:
                for j,line in enumerate(textwrap.wrap(a,17)):
                    text(line,y+(14 if k=="stars" else 23)+j*13,WHITE,8,x+100)
                if k=="stars":stars(lab.STARS[a],x+84,y+22,5)
            if i in b.marked:D.line(s,RED,(x+3,y+58),(x+174,y+4),2)
        if b.solved:
            for i,line in enumerate(textwrap.wrap(b.fact,45)):text(line,430+i*12,GREEN,8)
            text("FIRE TO CONTINUE",476,GOLD)
        else:text("FIRE THE DIRECTION BESIDE YOUR ANSWER",460,GOLD,8)
        return
    v=b.values
    tip="LEFT/RIGHT SELECT   UP/DOWN ADJUST"
    if k in lab.SELECT:
        tip="MOVE SELECT   FIRE DOWN TOGGLE"
        if k=="timeline":
            text("EARLIEST TO LATEST",121,GOLD)
            text("FIRE UP TO UNDO",143,ICE,8)
        elif k=="diagnose":
            text("FIND FIRST DEAD OUTPUT",121,GOLD)
            text("SIGNAL FLOWS LEFT TO RIGHT",142)
            tip="MOVE SELECT   FIRE DOWN PROBE"
        else:
            total=sum(b.items[i] for i in b.marked)
            text(f"LOAD {total}    TARGET {b.target}",132,GOLD,13)
            if k=="logistics":
                text(f"VOLUME {sum(b.volume[i] for i in b.marked)} / {b.limit}",170)
        if k in ("diagnose","timeline"):
            for i,a in enumerate(b.items):
                x,y=(210,176+i*38) if k=="timeline" else (210+(i-(len(b.items)-1)/2)*48,212)
                w=330 if k=="timeline" else 44
                frame((x-w//2,y-15,w,32),GOLD if b.cursor==i else LINE)
                if k=="timeline":
                    prefix=str(b.marked.index(i)+1) if i in b.marked else "-"
                    text(prefix+"   "+a,y,GREEN if i in b.marked else WHITE)
                else:
                    text(a,y,WHITE,12,x)
                    text(("ON" if i<b.answer else "OFF") if i in b.marked else "?",y+48,
                         GREEN if i<b.answer and i in b.marked else WHITE,9,x)
            if k=="diagnose":text("A  >  B  >  C  >  ...",324,ICE)
        else:
            for i,a in enumerate(b.items):
                x=62+i*59
                frame((x-26,280,52,77),GOLD if i==b.cursor else LINE)
                text(a,306,GREEN if i in b.marked else WHITE,10,x)
                if k=="logistics":text(f"V{b.volume[i]}",329,ICE,9,x)
                if i in b.marked:s.fill(GREEN,(x-18,346,36,4))
            if k=="fractions":
                for i in range(24*max(1,math.ceil(max(total,b.target)))):
                    c=GREEN if i<total*24 else LINE
                    s.fill(c,(54+i%24*13,186+13*(i//24),11,10))
                text("EACH BAR = 1/24",238,ICE,8)
    elif k=="triangulate":
        tip="MOVE CROSSHAIR TO THE INTERSECTION"
        step=24
        def pt(x,y):return (210+(x-(b.n-1)/2)*step,248+(y-(b.n-1)/2)*step)
        s.set_clip((26,100,368,308))
        for i in range(b.n):
            for j in range(b.n):D.circle(s,LINE,pt(i,j),2)
        for i,(x,y) in enumerate([(0,0),(b.n-1,0),(0,b.n-1)]):
            c=(RED,GREEN,ICE)[i]
            D.circle(s,c,pt(x,y),round(step*math.dist((x,y),b.answer)),2)
            D.circle(s,c,pt(x,y),5)
        D.circle(s,GOLD,pt(*v),10,3)
        s.set_clip(None)
    elif k=="shadow":
        tip="LEFT/RIGHT YAW   UP/DOWN PITCH"
        for x,caption,pts in [(110,"TARGET",b.target),(308,"FRONT",lab.silhouette(b.rotated(*v)))]:
            text(caption,120,ICE,10,x)
            for i,j in pts:frame((x+i*28-14,185+j*28-14,27,27),GOLD)
        cubes=b.rotated(*v)
        for i,j,z in sorted(cubes,key=lambda a:a[0]+a[2]+a[1]):
            x,y=210+25*(i-z),332+20*j+10*(i+z)
            for c,p in [(ICE,[(0,-10),(24,0),(0,10),(-24,0)]),((31,98,157),[(-24,0),(0,10),(0,29),(-24,19)]),
                        ((22,59,116),[(24,0),(0,10),(0,29),(24,19)])]:
                D.polygon(s,c,[(x+a,y+d) for a,d in p])
    else:
        if k=="gears":
            text(f"{b.teeth} TEETH  {b.rpm} RPM CW",115,ICE)
            text(f"GOAL {b.rpm*b.teeth/b.answer[0]:g} RPM "+("CW" if b.answer[1]=="IDLER" else "CCW"),253,GOLD)
            for x,direction in [(119,1),(302,1 if v[1]=="IDLER" else -1),(210,-1)]:
                if x==210 and v[1]=="NONE":continue
                for j in range(12):
                    a=t*direction+j*math.tau/12
                    D.circle(s,LINE,(x+38*math.cos(a),184+38*math.sin(a)),7)
                D.circle(s,ICE,(x,184),36,4)
                D.line(s,GOLD,(x,184),(x+32*math.cos(direction*t),184+32*math.sin(direction*t)),4)
        if k=="dna":
            text("MATCH THE STRAND",132,ICE)
            for i,a in enumerate(b.chain):
                x=210+(i-(len(v)-1)/2)*58
                text(a,187,GOLD,20,x)
                D.line(s,LINE,(x,211),(x,268),3)
        if k=="atom":
            text(b.prompt,119,GOLD)
            for a in (28,44,61):D.circle(s,LINE,(210,199),a,1)
            for i in range(v[2]):
                a=t+math.tau*i/v[2]
                D.circle(s,ICE,(210+61*math.cos(a),199+61*math.sin(a)),4)
            for i in range(v[0]+v[1]):D.circle(s,RED if i<v[0] else WHITE,(186+9*(i%6),182+9*(i//6)),4)
        if k=="chem":
            text("BALANCE THE REACTION",135,ICE)
            text(f"{v[0]} {b.labels[0]} + {v[1]} {b.labels[1]} -> {v[2]} {b.labels[2]}",195,GOLD,13)
        if k=="ecosystem":
            text(f"TOTAL POPULATION {b.total}",132,GOLD)
            text(f"{b.ratios[0]} PLANTS PER GRAZER",170)
            text(f"{b.ratios[1]} GRAZERS PER HUNTER",195)
            text("CURRENT TOTAL "+str(sum(v)),230,ICE)
        if k=="gates":
            text("A = %d   B = %d   C = %d"%tuple(b.bits),130,ICE,13)
            text("((A %s B) %s C)  %s"%tuple(v),177)
            text("TARGET OUTPUT "+str(b.target),222,GOLD,14)
        if k=="fossil":
            text("RESTORE THE SPINE AND RIBS",125,GOLD)
            for i,n in enumerate(v):
                tile=pg.Surface((60,60))
                tile.fill(PAPER)
                D.line(tile,WHITE,(0,19),(59,19),6)
                D.lines(tile,GOLD,False,[(30,19),(22,32),(26,51),(37,56)],4)
                D.circle(tile,WHITE,(31,19),9)
                s.blit(pg.transform.rotate(tile,n*90),(60+i*60,162))
        if k=="trajectory":
            text(f"WIND {b.wind:+} M/S     FALL {b.seconds}s",120,ICE)
            text("LAND AT X = "+str(b.target),144,GOLD)
            f=1-b.flight if b.flight else 0
            x=60+3*(v[0]+b.wind*b.seconds*f)
            D.circle(s,WHITE,(x,166+80*f*f),6)
            s.fill(GREEN,(53+b.target*3,250,14,7))
            tip="LEFT/RIGHT ADJUST RELEASE POSITION"
        if k=="orbit":
            D.circle(s,(33,92,165),(205,192),21)
            D.circle(s,ICE,(205,192),21,2)
            D.circle(s,GOLD,(25+b.target[0],99+b.target[1]),8,2)
            path=b.path[:max(1,int((1-b.flight)*len(b.path)))]
            for x,y in path[::3]:D.circle(s,LINE,(25+x,99+y),2)
            D.circle(s,WHITE,(25+path[-1][0],99+path[-1][1]),5)
        for i,a in enumerate(v):
            w=min(160,348//len(v))
            x=210+(i-(len(v)-1)/2)*w
            frame((x-w//2+2,293,w-4,76),GOLD if i==b.cursor else LINE)
            text(b.labels[i],310,ICE,8,x)
            text(str(a*90)+" DEG" if k=="fossil" else a,342,WHITE,9 if k=="fossil" else 13,x)
    if k not in ("shadow","triangulate"):
        text(lab.LESSONS[k][2],394,WHITE,8)
    text(b.note,420,RED)
    text(tip,450,ICE,8)
    text("FIRE RIGHT   "+("LAUNCH" if k in ("trajectory","orbit") else "CHECK"),474,GOLD,10)
