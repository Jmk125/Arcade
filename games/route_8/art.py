"""All of Route 8's pictures, drawn with shapes.  The street runs diagonally up and to the right."""
import math
from functools import lru_cache

import pygame
import towns
import hazards
import hazard_art

from rules import HOUSE_IN, HOUSE_OUT, KERB, ROAD

W, H = 480, 270
SLANT, RISE = 0.45, 0.72
INK = (24, 20, 34)
HOUSES = [((236, 196, 92), (168, 62, 50)), ((122, 188, 214), (70, 76, 140)), ((230, 134, 120), (112, 66, 96)),
          ((150, 200, 130), (150, 90, 48)), ((222, 214, 196), (58, 122, 116))]
PLAIN = ((112, 108, 120), (68, 64, 80))                  # houses that do not take the paper
RIDERS = [(224, 62, 58), (58, 120, 232)]
CARS = [(208, 60, 54), (240, 190, 50), (80, 170, 120), (150, 100, 200)]


def shade(c, k):
    return tuple(max(0, min(255, int(x * k))) for x in c)


class View:
    def __init__(self, surface, cam):
        self.s, self.cam = surface, cam
        self.zone = 0
        # Move every fixed object by the exact same whole-pixel offset.
        self.scroll = round(cam*SLANT), round(cam*RISE)

    def p(self, u, v, z=0.0):
        return (round(240 + u + (v-170)*SLANT)-self.scroll[0],
                round(262-v*RISE-z)+self.scroll[1])

    def rider_pos(self,r):
        return round(240+r.u+(r.lead-170)*SLANT),round(262-r.lead*RISE)

    def poly(self, colour, pts, edge=None):
        q = [self.p(*pt) for pt in pts]
        pygame.draw.polygon(self.s, colour, q)
        if edge:
            pygame.draw.polygon(self.s, edge, q, 1)

    def strip(self, colour, u0, u1, v0=None, v1=None, z=0):
        v0 = -200 if v0 is None else v0
        v1 = 6000 if v1 is None else v1
        self.poly(colour, [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)])


def ground(view, length):
    base,stripe=towns.LAWN[view.zone]
    view.s.fill(base)
    first = int(view.cam // 44) - 2
    for i in range(first, first + 13):
        if i % 2:
            view.strip(stripe, -380, 380, i * 44, i * 44 + 44)
    view.strip((198, 185, 175), -KERB, KERB)
    view.strip((76, 77, 111), -ROAD, ROAD)
    for side in (-1, 1):
        view.strip((226, 222, 208), side * ROAD - 2, side * ROAD + 2)
        view.strip((150, 144, 136), side * KERB - 1, side * KERB + 1)
    for i in range(first, first + 13):
        pygame.draw.line(view.s, (162, 156, 146), view.p(-KERB, i * 44), view.p(-ROAD - 2, i * 44))
        pygame.draw.line(view.s, (162, 156, 146), view.p(ROAD + 2, i * 44), view.p(KERB, i * 44))
        view.strip((244, 208, 80), -1.5, 1.5, i * 44 + 8, i * 44 + 30)
        v=i*44
        for side in (-1,1):
            view.strip((48,47,77),side*60,side*58,v,v+44)
            view.strip((136,121,136),side*65,side*68,v,v+44)
            view.strip((246,218,186),side*84,side*86,v,v+44)
            if (i+side)%5==0:
                for j in range(5):
                    view.strip(DARK,side*58,side*51,v+j*3,v+j*3+2)
            for j in range(12):
                x,y=view.p(side*(6+(i*13+j*17)%44),v+(j*19)%44)
                pygame.draw.rect(view.s,(94,95,128) if j%2 else (63,64,96),(x,y,2+j%3,1))
                x,y=view.p(side*(94+(j*37+i*9)%173),v+(j*13)%44)
                pygame.draw.lines(view.s,towns.ACCENT[view.zone],False,[(x-2,y-2),(x,y),(x+2,y-3)])
    if view.zone==1:towns.coast(view,first)
    for v in (150, length):                              # start and finish lines
        if view.cam - 60 < v < view.cam + 420:
            for i in range(-8, 8):
                for j in range(2):
                    view.strip((240, 240, 240) if (i + j) % 2 else INK, i * ROAD / 8, (i + 1) * ROAD / 8,
                               v + j * 7, v + j * 7 + 7)


D = pygame.draw
CREAM = (255,241,198)
DARK = (30,31,63)


def bush(s,x,y,r,kind=0):
    dark,mid,light = [((20,72,66),(35,129,77),(110,197,76)),
                      ((24,67,74),(26,113,97),(61,179,118)),
                      ((100,49,66),(211,83,51),(255,176,57))][kind]
    for dx,dy,size in [(-.48,0,.59),(.46,-.05,.62),(0,-.42,.75)]:
        a,b,n=x+int(dx*r),y+int(dy*r),int(size*r)
        D.circle(s,dark,(a,b),n+1)
        D.circle(s,mid,(a,b-2),n)
        D.circle(s,light,(a-n//4,b-n//2-2),max(2,n*2//3))
        for i in range(5):
            D.rect(s,mid,(a-n//2+i*3,b-n//2+(i*7)%5,3,2))


@lru_cache(None)
def tree(kind):
    s=pygame.Surface((64,80),pygame.SRCALPHA)
    D.ellipse(s,(29,106,73),(3,63,54,15))
    D.polygon(s,INK,[(22,74),(29,65),(27,35),(37,35),(36,65),(42,74)])
    D.rect(s,(124,68,49),(30,39,6,33))
    D.rect(s,(218,125,69),(30,46,2,21))
    for dx in (-12,12):
        D.line(s,(95,52,48),(32,58),(32+dx,43),5)
    for x,y,r in [(31,37,24),(17,33,14),(47,31,14),(31,23,17)]:
        bush(s,x,y,r,kind)
    return s


@lru_cache(160)
def home(style,active,lit,broken,zone=0,sign=0):
    wall,roof=HOUSES[style] if active else PLAIN
    if active and zone==1:wall,roof=towns.WALLS[style]
    if active and zone==3:wall,roof=(227,158,76),(156,45,42)
    if active and zone==4:wall,roof=(189,116,75),(162,202,224)
    s=pygame.Surface((96,126),pygame.SRCALPHA)
    def rect(c,x,y,w,h):
        D.rect(s,c,(x+8,y+110,w,h))
    def poly(c,pts,edge=None):
        pts=[(x+8,y+110) for x,y in pts]
        D.polygon(s,c,pts)
        if edge:D.polygon(s,edge,pts,1)
    def line(c,a,b,n=1):
        D.line(s,c,(a[0]+8,a[1]+110),(b[0]+8,b[1]+110),n)
    trim=CREAM if active else (183,178,190)
    peak=[60,54,64,58,56][style]
    poly([(31,107,70),(202,143,82),(75,67,92),(114,81,42),(127,163,209)][zone],[(-10,5),(51,5),(76,-36),(30,-36)])
    poly(shade(wall,.62),[(50,0),(75,-40),(75,-80),(50,-40)],INK)
    for y in range(-36,0,5):
        line(shade(wall,.51),(51,y),(74,y-37))
    for x in (54,65):
        y=-8-(x-50)*1.6
        for a,b,c in [(0,8,trim),(1,7,DARK),(2,6,(89,163,191) if 2 not in broken else INK)]:
            poly(c,[(x+a,y-a*1.6-a),(x+b,y-b*1.6-a),(x+b,y-b*1.6-17+a),(x+a,y-a*1.6-17+a)])
    rect(wall,0,-40,51,40)
    for y in range(-38,0,5):
        rect(shade(wall,.83),0,y,51,1)
        if style==2:
            for x in range((y%2)*6,50,12):rect(shade(wall,.83),x,y,1,5)
    rect(INK,0,-3,51,4)
    rect(trim,1,-39,2,36)
    rect(trim,48,-39,2,36)
    poly(shade(wall,1.09),[(0,-40),(25,-peak),(50,-40)])
    rect(shade(wall,.65),0,-40,51,3)
    if style in (0,2):
        D.circle(s,INK,(33,63),5)
        D.circle(s,trim,(33,63),4)
        D.circle(s,DARK,(33,63),3)
        rect(trim,25,-50,1,7)
        rect(trim,22,-47,7,1)
    else:
        for i in range(3):rect(shade(roof,.65),21+i,-43-i*2,9-2*i,1)
    # Two roof slopes with staggered courses and a sunlit ridge.
    for x,c in [(-4,shade(roof,.61)),(54,roof)]:
        poly(c,[(x,-38),(25,-peak),(50,-peak-40),(x+25,-78)],INK)
        for j in range(1,6):
            a=25+(x-25)*j/6
            b=-peak+(peak-38)*j/6
            line(shade(c,.75),(a,b),(a+24,b-39))
            for k in range(3):
                d=k*8+2+(j%2)*4
                line(shade(c,1.22),(a+d,b-d*1.6-1),(a+d+3,b-d*1.6-6))
        line(INK,(x,-38),(25,-peak),5)
        line(trim,(x,-39),(25,-peak-1),2)
    line(shade(roof,1.45),(26,-peak),(50,-peak-39),2)
    if style!=1:
        rect(INK,52,-86,10,15)
        rect((151,68,60),53,-85,8,13)
        rect((232,119,78),53,-85,5,12)
        rect(INK,51,-88,12,4)
        rect(trim,52,-88,10,2)
    for i,x in enumerate((3,35)):
        rect(shade(roof,.54),x-2,-29,17,24)
        rect(trim,x-1,-28,15,21)
        rect(DARK,x,-27,13,19)
        if i in broken:
            poly((138,211,234),[(x,-27),(x+7,-27),(x+4,-24),(x+5,-19)])
            poly((138,211,234),[(x+12,-8),(x+6,-8),(x+9,-14)])
        else:
            for dx in (1,7):
                for dy in (-26,-17):
                    rect((255,186,52) if lit else (62,129,174),x+dx,dy,5,7)
                    rect((255,247,147) if lit else (133,217,233),x+dx,dy+2,5,5)
                    rect(CREAM,x+dx,dy+2,2,2)
        rect(trim,x-2,-8,17,2)
    rect(trim,16,-28,19,27)
    rect(INK,18,-26,15,26)
    rect(shade(roof,.79),20,-24,11,23)
    rect(DARK,21,-23,9,9)
    rect((150,220,231),22,-22,7,6)
    rect(roof,21,-12,6,10)
    rect((255,208,56),28,-11,2,2)
    rect(INK,14,-32,23,5)
    rect(roof,15,-33,21,4)
    for x in range(16,36,5):rect(trim,x,-33,2,4)
    for i in range(2):
        rect((104,83,91),15-i*2,i*3,21+i*4,4)
        rect((239,207,160),15-i*2,i*3,21+i*4,2)
    for x in (14,52):
        bush(s,x,111,7)
        for dx,dy in [(-4,-3),(1,-6),(4,0)]:
            D.rect(s,(255,112,133) if style%2 else (255,226,83),(x+dx,111+dy,3,2))

    if zone==2:
        # Flat parapet, upper windows, business sign and full-width valance.
        from arcade_ui import label
        s.fill((0,0,0,0),(0,0,96,71))
        poly(shade(wall,.54),[(50,-39),(75,-79),(75,-108),(50,-68)],INK)
        poly((72,71,96),[(0,-68),(25,-108),(75,-108),(50,-68)],INK)
        poly((98,94,114),[(4,-71),(26,-105),(71,-105),(49,-71)])
        rect(INK,0,-68,51,33)
        rect(wall,1,-66,49,30)
        for x in range(4,48,12):
            rect(DARK,x,-63,8,13)
            rect((94,168,194),x+1,-62,6,9)
            rect((180,236,230),x+1,-62,2,6)
            rect(trim,x-1,-52,10,2)
        rect(INK,-2,-49,55,15)
        rect(roof,-1,-48,53,13)
        rect(DARK,0,-47,51,11)
        label(s,towns.SIGNS[sign],33,68,(255,232,107) if active else trim)
        rect(INK,-1,-35,53,7)
        for j in range(10):rect(trim if j%2 else roof,5*j,-34,5,6)
        rect(INK,35,-94,16,10)
        rect((175,171,176),36,-93,14,8)
        for i in range(4):rect(DARK,38+i*3,-92,1,5)
    elif zone==1:
        for j in range(10):
            rect(trim if j%2 else roof,j*5,-35,5,6)
        rect(INK,0,-29,51,1)
    elif zone==4:
        for x in (-4,54):
            line(towns.SNOW,(x,-40),(25,-peak-2),4)
        for x in (1,34):rect(towns.SNOW,x,-8,16,3)
        for i in range(10):rect((255,96,77) if i%2 else (86,255,203),2+i*5,-38,2,2)
    return s


def house(view,h,t):
    a,b=sorted((h.side*HOUSE_IN,h.side*HOUSE_OUT))
    mid=(a+b)/2
    view.strip((221,190,149),h.side*KERB,mid+h.side*9,h.v-24,h.v-6)
    view.strip((221,190,149),mid-9,mid+9,h.v-22,h.v)
    for i in range(3):
        view.strip((175,145,123),mid-9,mid+9,h.v-7*i-3,h.v-7*i-2)
    active=h.subscriber and h.result not in ("cancelled","missed")
    broken=tuple(sorted(1-i if h.side<0 and i<2 else i for i in h.broken))
    x,y=view.p(a,h.v)
    view.s.blit(home(h.style,active,active and not h.result,broken,view.zone,
                     int((h.v-330)//66)%8 if view.zone==2 else 0),(round(x)-8,round(y)-110))


def mailbox(view, h, t):
    mu, mv = h.mailbox
    pygame.draw.line(view.s, (96, 68, 44), view.p(mu, mv), view.p(mu, mv, 13), 3)
    colour = (232, 60, 60) if h.subscriber and h.result not in ("cancelled", "missed") else (120, 118, 130)
    x,y=map(round,view.p(mu,mv-4,21))
    D.rect(view.s,INK,(x-6,y,15,10))
    D.rect(view.s,colour,(x-5,y+1,11,8))
    D.rect(view.s,shade(colour,.65),(x+6,y,2,9))
    D.rect(view.s,INK,(x-5,y-3,13,4))
    D.rect(view.s,shade(colour,1.35),(x-4,y-2,11,3))
    D.rect(view.s,INK,(x-4,y+2,8,2))
    D.rect(view.s,CREAM,(x-2,y+5,5,2))
    D.line(view.s,INK,(x+7,y+3),(x+7,y-5),2)
    D.rect(view.s,(255,198,48) if h.subscriber else DARK,(x+7,y-6,5,4))
    if h.subscriber and h.result is None:                                    # a bobbing "deliver here" marker
        x, y = view.p(mu, mv, 36 + math.sin(t * 5 + h.v) * 3)
        pygame.draw.polygon(view.s, INK, [(x - 7, y - 7), (x + 7, y - 7), (x, y + 4)])
        pygame.draw.polygon(view.s, (255, 224, 70), [(x - 5, y - 6), (x + 5, y - 6), (x, y + 2)])


def shadow(view, u, v, r):
    x, y = view.p(u, v)
    pygame.draw.ellipse(view.s, (52, 56, 66), (x - r, y - r / 3, r * 2, r * 2 / 3))


def jersey(number,paint):
    return (RIDERS,((39,202,134),(246,109,205)),((255,136,29),(77,215,251)),((164,95,242),(246,199,44)),((106,238,255),(255,122,223)))[paint][number]


@lru_cache(None)
def courier(number,paint=0):
    c=jersey(number,paint)
    palette={'#':INK,'r':c,'d':shade(c,.59),'h':shade(c,1.5),
             'w':(255,249,215),'s':(255,181,109),'b':(103,48,44),
             'j':(47,63,130),'l':(90,139,212),'g':(230,151,52),'a':(160,84,38)}
    rows=[
        '          #######',
        '        ##hhrrrrr##',
        '       #hwwhrrrrrrr#',
        '       #hrrrrrrrddr####',
        '       #rrdddrrrdddddr#',
        '       #ddwwwddd######',
        '       ##bbbbbb#ss#s#',
        '        #bbbbbbs#s#s#',
        '        ##bbbb#sssss#',
        '          #bbbsbs##',
        '        ###dddd##',
        '       #hhrrrrrrr#',
        '      #hrwwwrrrdrr#',
        '     #hrrrwwrrrdrr#',
        '     #rrrrrwwrrdww#',
        '  ## #rrdrrrwwrd#ss#',
        ' #ww##ddrrrrrwwd##ss###',
        ' #w#ww#rrrrrrrwd# #sss#',
        ' #w#ww#ddrrrddd#   ###',
        '#########ddddd#',
        '#gggggggg#jjjj#',
        '#gwwwwwwg#lljj#',
        '#agggggga#ljjj#',
        '#aaaaaaa#jjjj#',
        ' ###########']
    s=pygame.Surface((24,len(rows)),pygame.SRCALPHA)
    for y,row in enumerate(rows):
        for x,k in enumerate(row):
            if k!=' ':s.set_at((x,y),palette[k])
    return s


def rider(view,r,t):
    x,y=view.rider_pos(r)
    D.ellipse(view.s,(52,56,66),(x-13,y-4,26,9))
    if r.down<=0 and 0<r.safe<2 and int(t*12)%2:return
    y-=round(r.z)
    s=view.s
    c=RIDERS[r.number]
    if r.down>0:
        s.blit(pygame.transform.rotate(courier(r.number,r.paint),-90),(x-4,y-17))
        for i in range(3):
            a=t*7+i*2.1
            px,py=int(x+15+math.cos(a)*10),int(y-23+math.sin(a)*4)
            D.rect(s,CREAM,(px-1,py-3,2,7))
            D.rect(s,(255,216,40),(px-3,py-1,7,2))
        for dx in (-16,1):D.ellipse(s,INK,(x+dx-7,y-4,14,8),2)
        D.line(s,c,(x-16,y),(x+1,y),3)
        return
    lean=round(r.lean*3)
    rear,front=(x-6,y+1),(x+8+lean,y-13)
    for a,b in (rear,front):
        D.ellipse(s,INK,(a-6,b-8,13,17),3)
        D.ellipse(s,(167,178,199),(a-4,b-6,9,13),1)
        for i in range(2):
            angle=t*15+i*math.pi/2
            dx,dy=round(3*math.cos(angle)),round(5*math.sin(angle))
            D.line(s,(118,134,168),(a-dx,b-dy),(a+dx,b+dy))
    seat=(x-2,y-15)
    crank=(x+1,y-6)
    bars=(x+10+lean,y-22)
    for col,w in [(INK,4),(((255,179,42),(102,248,217),(232,70,70),(195,126,255),(235,238,255))[r.paint],2)]:
        D.lines(s,col,False,[rear,seat,crank,rear],w)
        D.lines(s,col,False,[seat,bars,crank],w)
        D.line(s,col,bars,front,w)
    D.line(s,INK,(bars[0]-6,y-22),(bars[0]+4,y-24),3)
    pedal=round(math.sin(t*14)*4)
    for side in (-1,1):
        a,b=x+side*4,y-6+side*pedal
        knee=(a+4,b-7)
        for col,w in [(INK,6),((59,87,167),4)]:
            D.lines(s,col,False,[seat,knee,(a,b)],w)
        D.rect(s,INK,(a-2,b-1,9,5))
        D.rect(s,CREAM,(a-1,b,7,2))
    s.blit(courier(r.number,r.paint),(x-11+lean,y-40+abs(pedal)//3))
    if r.paint==4:
        for i in range(3):
            px=x-10-i*4
            py=y-12+round(math.sin(t*7+i)*4)
            D.line(s,(150,99,255),(px-3,py),(px+3,py))
            D.line(s,CREAM,(px,py-2),(px,py+2))


@lru_cache(None)
def obstacle(k,flip=False,step=False):
    colours={'#':INK,'r':(226,44,54),'d':(147,32,60),'h':(255,126,82),
             'y':(255,193,57),'w':CREAM,'b':(118,55,40),'o':(236,125,43),
             'g':(121,142,177),'s':(184,211,222),'n':(63,75,111)}
    if k=='dog':
        rows=[
            '                 ####',
            '             ####yooy##',
            '  ##        #bbbooyyooo#',
            ' #yo#       #bbbooyw#oo#',
            ' #wo#       #bboooow#ow###',
            '  #yo#######bbooooowwww###',
            '   #yoooyyyo#bb#oowwwwww#',
            '    #ooooooo#rrr#ww#####',
            '   #oobbbbooowrrr###r#',
            '   #obbbbbbooowww# ##',
            '   #ooobbbwwwwww#',
            '    #oo########o#']
        rows+=['   #oo#     #b#oo#','  #ww#     #w# #ww#','  ###      ##   ###'] if step else [
               '    #bo#     #oo#','     #ww#   #ww#','      ###   ###']
    elif k=='cone':
        rows=['      ###','     #hyh#','     #hoo#','    #hyoor#','    #hyoor#',
              '    #wwwws#','   #wwwwwss#','   #hyooorr#','  #hyyooorrr#',
              '  #hyyooorrr#',' #############','#hhooooooorrrr#','###############']
    elif k=='can':
        rows=['      ####','     #ssss#','  ############',' #wwssssssssgg#','################',
              ' #ngggggggggnn#']+[' #gsngsngsngnn#']*10+[' #gggggggggnnn#','  ############']
    else:
        rows=['     #####','    #hrrrd#','   #hyrrrrd#','   #hrrrrd#','  ##########',
              '  #hrrrrrdd#','###d#####dd###','#hr#hrrrd#rrd#','#hr#hrgrd#rrd#','#dr#rrrrd#rdd#',
              '###d#####dd###','   #hrrrdd#','   #hrrrdd#','  ##########',' #hrrrrrrrdd#',' ############']
    s=pygame.Surface((max(map(len,rows)),len(rows)),pygame.SRCALPHA)
    for y,row in enumerate(rows):
        for x,c in enumerate(row):
            if c!=' ':s.set_at((x,y),colours[c])
    return pygame.transform.flip(s,flip,False) if flip else s


def thing(view, th, t):
    u, v, k = th.u, th.v, th.kind
    x,y=map(round,view.p(u,v))
    if k=="gold":
        from ride_art import gold
        gold(view,th,t)
    elif k in hazards.SIZE:
        hazard_art.draw(view,th,t)
    elif k == "pothole":
        for a,b in ((-16,-5),(15,4),(5,-8)):
            D.lines(view.s,DARK,False,[(x+a,y+b),(x+a*.6,y+b*.5),(x+a*.7,y),(x,y)])
        D.ellipse(view.s,(139,132,149),(x-13,y-6,26,13))
        D.ellipse(view.s,INK,(x-13,y-6,26,11))
        D.ellipse(view.s,(50,44,73),(x-10,y-3,20,7))
        D.line(view.s,(97,90,117),(x-6,y+1),(x,y+1))
    elif k in ("cone","can","hydrant","dog"):
        shadow(view,u,v,9)
        dog=k=="dog"
        step=dog and bool(int(t*10)%2)
        sprite=obstacle(k,dog and ((u>0)!=bool(th.scared)),step)
        view.s.blit(sprite,sprite.get_rect(midbottom=(x,y-int(step))))
    elif k=="bundle":
        shadow(view,u,v,10)
        y-=round(4+math.sin(t*6)*2)
        D.rect(view.s,INK,(x-9,y-10,18,11))
        for dy in range(-8,0,2):
            D.line(view.s,CREAM,(x-8,y+dy),(x+7,y+dy))
        D.rect(view.s,(219,41,62),(x-2,y-9,4,9))
        top=[(x-9,y-10),(x-4,y-17),(x+13,y-17),(x+8,y-10)]
        D.polygon(view.s,(255,252,225),top)
        D.polygon(view.s,INK,top,1)
        D.line(view.s,(219,41,62),(x,y-10),(x+4,y-16),3)
        D.line(view.s,(60,67,98),(x-5,y-12),(x-2,y-12))
    else:                                                # cars, moving and parked
        c=CARS[th.colour]
        x,y=map(round,view.p(u,v))
        def panel(col,pts):
            pts=[(x+a,y+b) for a,b in pts]
            D.polygon(view.s,col,pts)
            D.polygon(view.s,INK,pts,1)
        def bar(col,a,b,w,h):
            D.rect(view.s,col,(x+a,y+b,w,h))
        view.strip((45,40,66),u-17,u+17,v-28,v+26)
        panel(shade(c,.62),[(3,15),(27,-22),(27,-34),(3,3)])
        for a,b in ((7,8),(23,-17)):
            D.ellipse(view.s,INK,(x+a-4,y+b-6,9,14))
            D.ellipse(view.s,(184,197,211),(x+a-2,y+b-3,5,8))
            bar(DARK,a,b,2,3)
        panel(c,[(-27,3),(-3,-34),(27,-34),(3,3)])
        panel(shade(c,.69),[(-27,3),(3,3),(3,15),(-27,15)])
        bar(shade(c,1.36),-25,1,28,2)
        bar(INK,-26,6,29,5)
        bar((172,185,193),-26,12,29,2)
        bar(CREAM,-15,11,7,3)
        for a in (-25,-4):
            bar((255,238,142) if k=="car" else (255,55,57),a,6,6,4)
            bar(CREAM,a,6,4,2)
        panel(shade(c,.72),[(8,-6),(22,-28),(16,-35),(5,-17)])
        panel(DARK,[(9,-11),(20,-28),(16,-31),(7,-17)])
        panel(shade(c,1.16),[(-19,-17),(-8,-35),(16,-35),(5,-17)])
        panel((46,61,102),[(-20,-6),(-19,-17),(5,-17),(8,-6)])
        panel((91,172,211),[(-18,-9),(-17,-16),(3,-16),(5,-9)])
        D.line(view.s,(194,242,247),(x-13,y-10),(x-9,y-15),2)
        bar(INK,7,-10,5,3)


def paper(view, p):
    if p.z > 0:
        shadow(view, p.u, p.v, 4)
    x, y = view.p(p.u, p.v, p.z)
    a = p.age * 18 if p.z > 0 else 0.5
    dx, dy = math.cos(a) * 5, math.sin(a) * 3
    pygame.draw.line(view.s, INK, (x - dx, y - dy), (x + dx, y + dy), 6)
    pygame.draw.line(view.s, (250, 248, 236), (x - dx, y - dy), (x + dx, y + dy), 4)


def street(surface, route, cam, t):
    """Everything on the route, farthest first so nearer things cover it."""
    view = View(surface, cam)
    view.zone=towns.district(route.town) if route else 0
    ground(view, route.length if route else 10 ** 9)
    items = []
    towns.gardens(view,items,tree)
    if not route:
        for _,_,draw in sorted(items,key=lambda item:-item[0]):draw()
        return view
    for h in route.houses:
        if cam - 170 < h.v < cam + 430:
            items.append((h.v + 4, 0, lambda h=h: house(view, h, t)))
            items.append((h.mailbox[1], 1, lambda h=h: mailbox(view, h, t)))
    for th in route.things:
        if not th.gone and cam - 60 < th.v < cam + 430:
            flat = th.kind in hazards.SURFACE + ("pothole","sprinkler","steam")
            items.append((10 ** 9 if flat else th.v, 2, lambda th=th: thing(view, th, t)))
    for r in route.riders:
        items.append((cam + r.lead, 3, lambda r=r: rider(view, r, t)))
    for p in route.papers:
        items.append((p.v if p.z > 0 else p.v - 30, 4, lambda p=p: paper(view, p)))
    for _, _, draw in sorted(items, key=lambda i: (-i[0], i[1])):
        draw()
    return view
