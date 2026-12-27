"""Small, two-pixel wildlife sprites shared by the field and the Academy."""
from functools import lru_cache
from math import cos, sin, tau
import pygame as pg

D = pg.draw
INK = (15, 14, 34)
BONE = (255, 230, 172)
WHITE = (255, 255, 234)
# Hide, shadow, highlight and luminous markings.
HERDS = (
    ((63,147,135), (36,77,92), (131,220,169), (247,204,95)),
    ((198,119,69), (115,63,64), (249,179,102), (255,238,156)),
    ((114,158,192), (57,83,132), (194,227,235), (108,254,240)),
    ((142,104,178), (81,63,122), (227,165,217), (181,245,159)),
)
HUNTERS = (
    ((160,85,144), (95,55,112), (252,150,185), (255,190,87)),
    ((157,76,60), (86,46,62), (244,134,64), (253,238,146)),
    ((73,99,149), (45,49,96), (123,170,219), (119,255,243)),
    ((59,118,125), (33,62,85), (81,182,163), (245,233,118)),
)
FLIES = ((209,255,103), (255,179,61), (89,242,255), (246,151,255))


def climate(name):
    if name in ("RUSTBALL","CALDERA","SUNDRIFT","BONEYARD","FERRUM"):
        return 1
    if name in ("FROSTBITE","THE SHARD","OCEANIC","TEMPEST","CORALLIA","ZEPHYR"):
        return 2
    if name in ("VIOLET","PRISM","ABYSS","MYCELIA","ECLIPSE","THE HOLLOW","NEON CITY"):
        return 3
    return 0


def limb(s, pts, color, width):
    D.lines(s, INK, False, pts, width+2)
    D.lines(s, color, False, pts, width)


def ridgeback(s, coat, form, beat, fast):
    hide, shade, light, mark = HERDS[coat]
    lift = round(abs(sin(beat)) * (2 if fast else 1))
    # A heavy, low belly, staggered hind legs and broad split hooves.
    for back in (True, False):
        for hind in (True, False):
            stride = sin(beat + (3.14 if back != hind else 0))
            u = (14 if hind else 31) + (3 if back else 0)
            foot = u + round(stride*(4 if fast else 2))
            v = 26 - (1 if stride > .6 else 0)
            limb(s, [(u,17-lift),(u-2 if hind else u+1,21),(foot,v)], shade if back else hide, 3)
            D.rect(s, INK, (foot-2,v-1,6,3))
            D.rect(s, shade if back else BONE,(foot,v-1,3,1))
        if not back:
            break
        ty = 13+round(3*sin(beat))
        limb(s, [(12,15-lift),(7,17),(4,ty)], shade, 2)
        D.polygon(s, INK, [(1,ty-3),(6,ty),(4,ty+3),(1,ty+1)])
        D.rect(s, mark,(2,ty-1,2,2))
        D.ellipse(s, INK, (8,8-lift,31,16))
        D.ellipse(s, shade,(9,9-lift,29,14))
        D.ellipse(s, hide,(10,9-lift,27,11))
        D.ellipse(s, light,(12,10-lift,21,5))
        for j in range(5):
            u = 11+j*5
            v = 13-lift - (2 if j in (1,2,3) else 0)
            tip = v - ((3,5,6,5,3),(4,6,8,6,4),(3,4,4,4,3))[form][j]
            D.polygon(s, INK,[(u-2,v+1),(u-2,tip),(u+2,tip-1),(u+5,v)])
            D.polygon(s, shade,[(u-1,v),(u-1,tip+1),(u+2,tip),(u+3,v)])
            D.line(s,mark,(u-1,tip+1),(u+1,tip),1)
            D.rect(s, shade,(u+1,v+2,2,3+j%2))
            D.rect(s, mark,(u+2,v+6,2,1 if form!=2 else 2))
    # Independent neck motion and three horn profiles.
    v = 12-lift + (0 if fast else round(1.4*sin(beat)))
    D.ellipse(s, INK,(30,v-3,16,14))
    D.ellipse(s, hide,(31,v-2,14,12))
    D.polygon(s,light,[(32,v),(40,v-2),(44,v+3),(37,v+2)])
    for u,side in ((41,1),(35,-1)):
        length = (6,4,3)[form]
        end = u+side*(3,5,2)[form]
        limb(s, [(u,v),(end,v-length+2),(end+side,v-length-1)], BONE, 2)
        if form==1:
            limb(s,[(end,v-2),(end-side,v-6)], BONE,1)
    D.rect(s, INK,(37,v+5,11,6),0,2)
    D.rect(s, shade,(38,v+6,9,4))
    D.rect(s, light,(39,v+6,7,1))
    D.rect(s, INK,(44,v+7,2,1))
    D.rect(s, INK,(38,v+1,5,4),0,1)
    D.rect(s, BONE,(39,v+2,2,2))
    D.rect(s, WHITE,(39,v+2,1,1))
    D.line(s, mark,(32,v+4),(35,v+6),2)


def dusk_jaw(s, coat, form, beat, fast):
    hide, shade, light, mark = HUNTERS[coat]
    y = 15-round(abs(sin(beat))*(3 if fast else 1))
    # Raised, counterbalancing tail, and a low running stance.
    tail = 8+round(sin(beat)*3)
    limb(s,[(17,y+3),(11,17),(6,14),(4,tail),(7,tail-2)],hide,2)
    D.rect(s, INK,(5,tail-4,6,5),0,2)
    D.rect(s, mark,(6,tail-3,4,2))
    for j in range(4):
        u = (16,30,19,33)[j]
        reach = round(sin(beat+j*2.3)*(5 if fast else 2))
        foot = u+reach+(2 if j%2 else -2)
        v = 26-int(cos(beat+j*2.3)>.45)*2
        limb(s,[(u,y+2),(u+(-3 if j%2 else 2),21),(foot,v)],shade if j<2 else hide,2)
        D.rect(s,INK,(foot-1,v-1,5,3))
        D.rect(s,light,(foot+1,v-1,2,1))
    D.ellipse(s,INK,(12,y-3,24,11))
    D.ellipse(s,shade,(13,y-2,22,9))
    D.ellipse(s,hide,(13,y-2,22,7))
    for u in (17,30):
        D.ellipse(s,INK,(u-5,y-5,12,11))
        D.ellipse(s,hide,(u-4,y-4,10,9))
        D.line(s,light,(u-3,y-2),(u+2,y-3),2)
    for j in range(4):
        u=16+j*4
        D.line(s,shade,(u,y),(u+2,y+3),2)
        D.rect(s,mark,(u+1,y+1,1,1))
    # A pale flank stripe reads against the dark backs of the hostile bugs.
    D.lines(s,light,False,[(17,y+3),(21,y+1),(26,y+2),(30,y)],1)
    if form == 1:
        D.polygon(s,INK,[(31,y),(25,y-5),(26,y+3),(30,y+7),(35,y+2)])
        D.lines(s,mark,False,[(27,y-2),(29,y+3),(33,y+4)],2)
    elif form == 2:
        for u in (16,20,24):
            D.line(s,mark,(u,y-2),(u+2,y),1)
    for j in range(form+1):
        u=29-j*4
        D.polygon(s,INK,[(u,y-3),(u-5,y-9+j),(u+4,y-4)])
        D.line(s,light,(u-2,y-6+j),(u+1,y-4),1)
    D.polygon(s,INK,[(30,y-4),(29,y-11),(36,y-7),(40,y-8),(43,y-1),
                     (46,y),(45,y+5),(36,y+6),(31,y+2)])
    D.polygon(s,hide,[(32,y-3),(31,y-8),(36,y-5),(39,y-6),(42,y),(34,y+3)])
    D.line(s,light,(33,y+2),(36,y+1),2)
    D.line(s,light,(34,y-4),(40,y-5),2)
    D.rect(s,shade,(38,y+1,6,3))
    D.rect(s,INK,(36,y-3,6,3))
    D.rect(s,mark,(38,y-3,3,2))
    D.rect(s,WHITE,(40,y-3,1,1))
    for u in (38,42):
        D.polygon(s,BONE,[(u,y+3),(u+2,y+3),(u,y+7+form)])


@lru_cache(maxsize=384)
def animal(kind, coat, form, frame, fast, left):
    img = pg.Surface((50,32),pg.SRCALPHA)
    paint = ridgeback if kind=="grazer" else dusk_jaw
    paint(img,coat,form,frame*tau/8,fast)
    if left:
        img = pg.transform.flip(img,True,False)
    size = ((88,56),(94,60),(76,49)) if kind=="grazer" else ((72,46),(78,50),(68,44))
    return pg.transform.scale(img,size[form])


@lru_cache(maxsize=12)
def lantern(coat, form):
    img = pg.Surface((24,24),pg.SRCALPHA)
    col = FLIES[coat]
    for radius,alpha in ((11,14),(7,35),(4,100)):
        D.circle(img,(*col,alpha),(12,12),radius)
    for side in (-1,1):
        D.line(img,(*col,205),(12,11),(12+side*(6-form),10-2*form),2)
    D.rect(img,col,(10,10,5,5),0,2)
    D.rect(img,WHITE,(11,10,2,3))
    return img


def wildlife(s,k,x,y,t,panic=0,angle=0,coat=0,form=0,hunting=False):
    if k=="lights":
        for j in range(11):
            a = j*2.4+t*(1+j%3*.2)
            radius = 9+j*1.8+panic*24
            u = x+radius*cos(a)
            v = y+radius*.68*sin(a*(1+form*.5))+sin(t*4+j)*4
            img = lantern(coat,(int(t*13)+j)%3)
            s.blit(img,(round(u)-12,round(v)-12))
        return
    fast = bool(panic or hunting)
    img = animal(k,coat,form,int(t*(13 if fast else 5))%8,fast,cos(angle)<0)
    w,h = img.get_size()
    D.ellipse(s,(21,21,36),(x-w*.33,y-3,w*.66,11))
    s.blit(img,(round(x-w/2),round(y+6-h*.875)))
