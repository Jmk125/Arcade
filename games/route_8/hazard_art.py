'''Pixel-art obstacles for the five delivery districts.'''
import math
from pygame import draw as d
import hazards

INK=(25,21,45)
WHITE=(255,249,212)
RED=(237,52,60)
YELLOW=(255,202,50)
BLUE=(52,140,215)
AQUA=(124,238,255)
GREEN=(75,189,88)
METAL=(122,140,176)
WOOD=(164,81,43)
ORANGE=(255,125,24)


def draw(view,th,t):
    s=view.s
    x,y=view.p(th.u,th.v)
    k=th.kind
    side=th.side

    def rect(c,a,b,w,h):
        d.rect(s,c,(x+a,y+b,w,h))

    def dot(c,a,b,r):
        d.circle(s,c,(x+a,y+b),r)

    def oval(c,a,b,w,h):
        d.ellipse(s,c,(x+a-w,y+b-h,2*w,2*h))

    def line(c,a,b,u,v,w=1):
        d.line(s,c,(x+a,y+b),(x+u,y+v),w)

    def poly(c,*pts):
        d.polygon(s,c,[(x+a,y+b) for a,b in pts])

    if k in hazards.CROSS or k=="van":
        if th.trigger is not None and th.age-th.trigger<hazards.DELAY:
            h=49 if k=="van" else 34
            dot(INK,0,-h,8)
            dot(YELLOW if int(t*14)%2 else WHITE,0,-h,7)
            rect(INK,-1,-h-5,3,7)
            rect(INK,-1,-h+3,3,2)
            for a in (15,23):
                line(YELLOW,-side*a,-8,-side*(a+4),-4,2)
                line(YELLOW,-side*a,-1,-side*(a+4),-4,2)

    if k in hazards.SURFACE:
        if k=="apples":
            for a,b in [(-11,2),(-5,-6),(1,4),(6,-3),(12,1)]:
                dot(INK,a,b,5)
                dot(RED,a,b,4)
                dot(YELLOW,a-1,b-1,1)
                rect(GREEN,a,b-6,4,2)
        else:
            ice=k=="ice"
            oval((45,67,116) if ice else WOOD,0,0,21,11)
            oval((69,188,229) if ice else (220,146,63),0,-1,20,10)
            oval((142,229,255) if ice else (253,201,99),-2,-3,16,7)
            for a in (-12,-4,7):
                if ice:
                    line(WHITE,a-3,3,a+4,-6,2)
                    line(WHITE,a+2,2,a+5,-2)
                else:
                    line(WHITE,a-4,-1,a,-4,2)
                    line((184,112,53),a,-4,a+5,-1,2)
        return
    if k=="steam":
        oval(INK,0,0,13,7)
        oval(METAL,0,-1,11,5)
        for a in range(-7,8,4):line(INK,a,-4,a,2,2)
        if th.phase>1.05:
            dot(RED if th.phase>1.65 else YELLOW,0,0,3)
            for i in range(7):
                b=(t*35+i*5)%(33 if th.phase>=1.65 else 9)
                dot(WHITE if i%2 else (166,212,232),int(math.sin(i+t*6)*6),-int(b),2+int(b/8))
        return
    if k=="sprinkler":
        a,b=view.p(side*83,th.v)
        d.rect(s,INK,(a-4,b-9,9,11))
        d.rect(s,GREEN,(a-3,b-8,6,6))
        for i in range(18):
            f=(i/18+t*1.8)%1
            dot(AQUA if i%2 else WHITE,int((a-x)*(1-f)),round(-7*(1-f)-14*math.sin(f*math.pi)),2)
        oval(BLUE,0,0,13,5)
        oval(AQUA,0,-1,11,3)
        for a in range(-10,11,5):line(WHITE,a,0,a*1.3,-4-abs(a)%4,2)
        return

    oval((48,43,71),0,0,11,4)
    if k in ("snowball","beachball","pumpkin"):
        if k=="beachball":y-=round(9*abs(math.sin(t*5)))
        dot(INK,0,-10,11)
        spin=th.u*.1
        if k=="beachball":
            for i,c in enumerate((WHITE,BLUE,YELLOW,RED,WHITE,GREEN)):
                pts=[(round(10*math.cos(spin+j*math.pi/24)),round(10*math.sin(spin+j*math.pi/24))-10)
                     for j in range(i*8,i*8+9)]
                poly(c,(0,-10),*pts)
            dot(WHITE,0,-10,3)
        elif k=="pumpkin":
            oval((198,63,23),0,-10,10,9)
            for a in (-6,0,6):
                oval(ORANGE,a,-10,4,8)
                line(YELLOW,a-1,-15,a-2,-12)
            a,b=round(math.sin(spin)*12),round(math.cos(spin)*12)
            line(GREEN,a*.6,-10+b*.6,a,-10+b,3)
        else:
            dot((133,190,236),0,-10,10)
            dot(WHITE,-1,-12,8)
            dot((184,216,234),round(5*math.cos(spin)),round(5*math.sin(spin))-10,2)
        rect(WHITE,-5,-16,3,2)
    elif k=="snowman":
        for b,r in ((-8,10),(-21,8)):
            dot(INK,0,b,r)
            dot((162,202,246),0,b,r-1)
            dot(WHITE,-1,b-1,r-2)
        rect(RED,-8,-16,16,4)
        rect(RED,3,-14,4,7)
        rect(INK,-9,-28,18,3)
        rect(INK,-6,-35,12,8)
        rect(BLUE,-6,-31,12,3)
        for a in (-3,3):dot(INK,a,-22,1)
        line(ORANGE,0,-20,6,-19,2)
        for b in (-4,-9):dot(INK,0,b,1)
    elif k=="crab":
        for a in (-1,1):
            for j in range(3):
                b=-5+j*2
                line(RED,a*5,b,a*(10+round(math.sin(t*19+j))),b+2,2)
            dot(INK,a*10,-9,4)
            dot(RED,a*10,-9,3)
            dot(WHITE,a*3,-9,3)
            dot(INK,a*3,-9,1)
        oval(INK,0,-4,8,5)
        oval(RED,0,-5,7,4)
        line(ORANGE,-4,-6,4,-6,2)
    elif k in ("parcel","hay"):
        w=9 if k=="parcel" else 14
        rect(INK,-w,-16,2*w,17)
        rect(WOOD,-w+1,-15,2*w-2,14)
        rect((242,174,72),-w+1,-15,2*w-2,5)
        if k=="hay":
            for i in range(5):line(YELLOW,-12,-10+i*2,11,-10+i*2)
            for a in (-8,6):rect(INK,a,-15,2,15)
        else:
            rect(YELLOW,-2,-15,4,14)
            rect(WHITE,2,-9,5,4)
    elif k=="barricade":
        for a in (-10,9):
            rect(INK,a-2,-15,5,16)
            dot(INK,a,-17,4)
            dot(YELLOW if int(t*5)%2 else ORANGE,a,-17,3)
        rect(INK,-15,-14,31,11)
        rect(WHITE,-14,-13,29,9)
        for a in range(-14,11,7):line(ORANGE,a,-5,a+5,-13,4)
    elif k in ("mower","skateboard"):
        rect(INK,-13,-7,26,5)
        rect(RED if k=="mower" else GREEN,-12,-6,24,2)
        if k=="mower":
            line(INK,side*6,-7,side*14,-21,2)
            line(METAL,side*14,-21,side*9,-21,2)
            rect(INK,-8,-15,16,9)
            rect(RED,-7,-14,14,6)
            rect(WHITE,-5,-13,6,2)
        else:
            for a in (-1,1):line(YELLOW,10*a,-6,14*a,-9,2)
        for a in (-8,8):
            dot(INK,a,-3,4)
            dot(METAL if k=="mower" else YELLOW,a,-3,2)
    elif k=="van":
        poly(INK,(-30,17),(5,17),(31,-23),(31,-51),(-3,-51),(-30,-12))
        poly((84,121,168),(4,13),(29,-24),(29,-49),(4,-12))
        poly(WHITE,(-28,-12),(-3,-50),(29,-50),(4,-12))
        for a in (-14,-8):line(RED,a,-14,a+20,-47,4)
        rect(INK,-30,-12,35,29)
        rect((237,226,186),-28,-10,31,23)
        rect((67,65,89),-26,-8,27,18)
        if not th.unloaded:
            for a in (-24,-12):
                rect(WOOD,a,-3,11,12)
                rect(YELLOW,a+4,-3,3,12)
        for a in (-28,-3):rect(RED,a,12,6,3)
        for a,b in [(9,6),(24,-18)]:
            oval(INK,a,b,5,7)
            oval(METAL,a,b,2,4)
        line(WHITE,7,-7,26,-37,5)
        line(RED,7,-8,26,-38,2)
