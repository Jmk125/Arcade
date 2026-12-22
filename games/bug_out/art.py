"""All sprites, tiles and backgrounds are drawn in code (like Bug Off!): chunky pixel art with a dark outline."""
import math
import random

import pygame

from defs import *

INK = (10, 8, 20)
_cache = {}


def S(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def outline(s, col=INK):
    m = pygame.mask.from_surface(s)
    sil = m.to_surface(setcolor=col + (255,), unsetcolor=(0, 0, 0, 0))
    out = S(s.get_width() + 2, s.get_height() + 2)
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(sil, (dx, dy))
    out.blit(s, (1, 1))
    return out


def up(s, k=2):
    return pygame.transform.scale(s, (s.get_width() * k, s.get_height() * k))


def sh(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def cached(key, fn):
    v = _cache.get(key)
    if v is None:
        v = _cache[key] = fn()
    return v


# ---- the trooper ------------------------------------------------------------------------------------------
Player_COLORS = [(70, 170, 255), (255, 120, 70)]


def quant(ax, ay):
    qx = 0 if abs(ax) < .3 else (1 if ax > 0 else -1)
    qy = 0 if abs(ay) < .3 else (1 if ay > 0 else -1)
    return qx, qy


def hero(pi, frame, aim, face, state, flash=False, suit=0):
    key = ("hero",pi,frame,aim,face,state,flash,suit)
    if key in _cache:
        return _cache[key]
    team = Player_COLORS[pi] if pi<2 else (138,165,191)
    pal = dict(k=INK,t=team,d=sh(team,.53),h=sh(team,1.4),w=(236,249,255),
               m=(62,78,106),s=(150,176,194),v=(68,235,246),g=(255,194,48))
    b = S(24,19)
    def stamp(x,y,rows):
        for j,row in enumerate(rows.split()):
            for i,k in enumerate(row):
                if k!='.':
                    b.set_at((x+i,y+j),pal[k])
    pal.update(r=(255,59,85),l=(166,243,86),e=(46,154,99),a=(255,142,26))
    helmet=(
        '..hhhhh.. .httwttt. ttttktttt dttkkkkkk dtkvwvvvv ddkmkkkkk .mswwwws. ..kmdmk..',
        '...mmm... ..msmmm.. .mkmmkkk. mmkkrrrrr mkkkkrkkk ddtmmkkmk .kkdkmsk. ..kkkkk..',
        '.sssssss. smmwwmmms mtttttttm mkkkkkkkk smkgggggg mmkkmmkkm .smmksksm ..mmmmmm.',
        'g......g. .gggggg.. .gaakgggg kggkkkkkk .gkvvvkvv .akkmmkkk ..kgggkm. ...kmkk..',
        '..wwwww.. .wwrwwww. wwrrrwwww swkrkkkkk sskvvvvvv smkkkkkkk .mwrrwws. ..krrkk..',
        '.l....l.. .ll..ell. .elllllle elkklllll elkgkkgkg eekkkllkk .meellle. ..keekk..'
    )[suit]

    if state=="prone":
        b = S(26,9)
        stamp(0,2,'......mmsssss mm...mktttttd mskmmkkdddddd kkdttwtkkmttt .kkddkkmskkdd')
        stamp(12,0,helmet)
        stamp(7,1,("sst ttd","kkk ddk","ssm ggm","ggk vvk","wrw rrr","lle ele")[suit])
        stamp(16,6,'ksssssssmm mkkmmmmkkg .kkk..kk..')
    else:
        run = state=='run'
        bob = int(run and frame%2)
        for side in (-1,1):
            shift = (3,0,-3,0)[frame]*side if run else 0
            lift = 2 if state=='jump' or (run and frame==(1 if side<0 else 3)) else 0
            x = 10+side*2+shift
            pygame.draw.line(b,pal['m'],(11+side*2,12),(x+1,16-lift),3)
            stamp(x,14-lift,'sst ddt kmk mmms kkkk')
        stamp(4,6+bob,'msm.tttttt. wmkttwwwwts gmkttddddtd mmkssttttts mdkddwddwdm kkkmkkkkkkk ...sgmmgmd.')
        pack=("msm wmk gmk mmk ddk","..r ..k mkk mdk kdd","sssm mgsm mggm mddm mmkm",
              "ggg ksk kvk kvk .v.","www wrw rrr wrw sss","llk lek .le .ke ..l")[suit]
        stamp(3,4+bob,pack)
        if suit==1:
            stamp(1,10+bob,"...kmm ..kmmd .kmmdk kmmdk. kkk...")
        if suit==5:
            stamp(0,10+bob,"l....k el..ke .ellee ..kee.")
        stamp(7,0+bob,helmet)
        ax,ay=aim
        ax=abs(ax)
        if not ax and not ay: ax=1
        length=math.hypot(ax,ay)
        u,v=ax/length,ay/length
        end=(round(12+10*u) if ax else 17,round(9+9*v))
        for width,color in [(5,INK),(3,pal['m'])]:
            pygame.draw.line(b,color,(11,10),end,width)
        pygame.draw.line(b,pal['s'],(12,9),(end[0],max(0,end[1]-1)),1)
        b.fill(pal['g'],(end[0],end[1],2,2))
        stamp(7,7+bob,'khhhk htttt tddtd kdkkk .mmss')
        if suit==2:
            stamp(6,7+bob,"kssssk smggms smmmms kttttk")
        elif suit==3:
            stamp(7,8+bob,"gggt gakt")
        elif suit==4:
            stamp(7,8+bob,"wrw rrr wrw")
        elif suit==5:
            stamp(7,8+bob,"lle ell")
        b.fill(pal['w'],(int(12+4*u),int(9+4*v),2,2))
        if state=='jump':
            b = pygame.transform.rotate(b,-90*frame)
        if face<0:
            b = pygame.transform.flip(b,True,False)
    out = up(outline(b))
    if flash:
        out.fill((150,150,150,0),special_flags=pygame.BLEND_RGB_ADD)
    _cache[key]=out
    return out

# ---- enemies ----------------------------------------------------------------------------------------------
ECOL = {
    "crawler": ((215, 78, 60), (110, 30, 30)), "runner": ((235, 150, 50), (130, 70, 20)), "hopper": ((120, 200, 90), (50, 110, 50)),
    "flyer": ((255, 210, 60), (200, 90, 20)), "gnat": ((255, 100, 160), (130, 30, 80)), "spitter": ((170, 90, 220), (80, 40, 120)),
    "turret": ((120, 70, 150), (60, 30, 90)), "sniper": ((90, 200, 220), (30, 90, 120)), "brute": ((200, 70, 70), (100, 30, 40)),
    "nest": ((150, 70, 60), (80, 30, 40)), "pillbox": ((90, 100, 140), (40, 46, 80)), "carrier": ((100, 220, 200), (30, 110, 120)),
}


def enemy(kind, frame, face, hurt, extra=0):
    key = ("en", kind, frame, face, hurt, extra)
    s = _cache.get(key)
    if s is not None:
        return s
    col,dk = ECOL[kind]
    hi = tuple(int(v*.57+110) for v in col)
    bone,acid,eye = (255,225,175),(175,255,57),(255,244,91)
    d = pygame.draw
    w,h = {"crawler":(17,11),"runner":(15,17),"hopper":(16,13),"brute":(25,22),
           "flyer":(19,13),"gnat":(10,9),"carrier":(21,14),"spitter":(17,16),
           "sniper":(15,18),"turret":(17,15),"pillbox":(18,15),"nest":(25,19)}[kind]
    b = S(w,h)
    def shell(x,y,r):
        d.circle(b,INK,(x,y),r+1)
        d.circle(b,dk,(x,y),r)
        d.circle(b,col,(x,y-1),max(1,r-1))
        b.fill(hi,(x-r//2,y-r+1,max(1,r),1))
    def lens(x,y,c=eye):
        b.fill(INK,(x-2,y-1,5,4))
        b.fill(c,(x-1,y,3,2))
        b.set_at((x,y),(255,255,250))
    if kind in ("flyer","carrier","gnat"):
        y=h-5
        for j in (-1,1):
            x=w//2+j*(w//2-2)
            tip=(x,3*frame)
            d.polygon(b,(101,180,221),[(w//2,y),tip,(x+j,tip[1]+4),(w//2,y+1)])
            d.line(b,(221,255,255),tip,(w//2,y))
        d.line(b,bone,(0,y+3),(w//2,y),2)
        for x in range(4,w-4,3):
            shell(x,y,3 if kind!="gnat" else 2)
        lens(w-4,y-1,acid if kind=="carrier" else eye)
    elif kind in ("turret","pillbox"):
        b.fill(dk,(0,6,w,9))
        b.fill(col,(1,7,w-2,6))
        for x in (1,w-4):
            b.fill(hi,(x,6,3,6))
            b.fill(INK,(x,8,3,2))
        if kind=="turret":
            shell(8,6,6)
            lens(8,5,(255,62,86))
        else:
            b.fill(INK,(3,2,12,8))
            b.fill(hi,(3,1,12,2))
            b.fill(eye if extra else dk,(4,4,10,4))
            for x in (5,9,13):
                b.fill(col,(x,10,1,3))
    elif kind in ("nest","spitter"):
        for j in range(5):
            x=2+j*(w-5)//4
            d.line(b,bone,(x,h-2),(x,3+abs(j-2)*2),2)
            shell(x,h-5,4)
        shell(w//2,h//2,w//2-2)
        if kind=="nest":
            for x,y in [(8,7),(16,7),(12,13),(4,14),(20,14)]:
                d.circle(b,INK,(x,y),3)
                d.circle(b,acid,(x,y),1+frame)
        else:
            for x in (4,12): lens(x,4)
            d.circle(b,INK,(8,10),5)
            d.circle(b,acid,(8,10),4 if extra else 2)
            b.fill(bone,(7,8,2,2))
    else:
        r=h//3 if kind not in ("runner","sniper") else 4
        y=5 if kind in ("runner","sniper") else h-r-3
        for j in range(3):
            x=3+j*(w-6)//3
            off=2 if (j+frame)%2 else -2
            d.lines(b,dk,False,[(w//2,y),(x,y+3),(x+off,h-1)],3)
            b.fill(bone,(x+off,h-2,2,1))
        if kind=="hopper":
            d.lines(b,hi,False,[(0,12),(3,2+frame),(8,9)],2)
        if kind in ("runner","sniper"):
            shell(6,10,3)

        for j in range(3):
            x=r+j*(w-2*r-3)//2
            d.polygon(b,bone,[(x-r,y-r-3),(x+2,y),(x-2,y)])
            shell(x,y+j%2,r)
        x=w-r-3
        lens(x+1,y-1,(255,49,65) if kind=="sniper" else eye)
        d.lines(b,bone,False,[(x,y+3),(w-2,y+3),(w-1,y+1)],2)
        if kind in ("runner","sniper"):
            b.fill(INK,(8,9,7,3))
            b.fill(hi,(9,9,6,1))
            b.fill(eye,(14,10,1,2))
        if kind=="brute":
            d.polygon(b,bone,[(17,6),(24,0),(21,8)])
            shell(7,14,5)
    # Allow space for antennae, wing tips and armor beyond the main shell.
    detailed = S(w+4,h+3)
    detailed.blit(b,(2,3))
    b = detailed
    if kind in ("flyer","carrier","gnat"):
        for side in (-1,1):
            u = (w+4)//2
            v = 1+frame*3
            end = u+side*(u-2)
            d.polygon(b,(94,164,207),[(u,h-3),(end,v),(end,v+4),(u+side*3,h-3)])
            d.line(b,(218,255,255),(u,h-3),(end,v),2)
            d.line(b,(175,229,246),(u,h-3),(end,v+4))
        b.fill(hi,(w-2,h-6,3,1))
        lens(w-1,h-3,acid if kind=="carrier" else eye)
        b.fill(bone,(w+1,h,1,2))
        if kind=="carrier":
            for u in (5,16):
                b.fill(INK,(u,h-4,2,6))
                b.fill(acid,(u,h-3,1,3))
    elif kind in ("runner","sniper"):
        for j in (0,3):
            d.line(b,dk,(6+j,6),(2+j,1+frame),2)
            b.fill(eye,(1+j,frame,2,2))
        b.fill(hi,(7,4,5,1))
        b.fill(dk,(1,9,5,6))
        b.fill(hi,(2,10,3,1))
        if kind=="sniper":
            b.fill(INK,(10,11,9,4))
            b.fill(hi,(11,11,7,1))
            b.fill((255,64,81),(16,12,3,2))
        else:
            b.fill(bone,(14,9,1,2))
    elif kind in ("brute","crawler","hopper"):
        for j in range(3):
            u=3+j*(w//5)
            d.polygon(b,INK,[(u-1,1+j%2),(u+6,7),(u+1,8)])
            d.polygon(b,bone,[(u,2+j%2),(u+4,6),(u+2,7)])
            d.line(b,dk,(u+2,7),(u+4,h-1),1)
            b.fill(hi,(u+3,7,2,1))
        lens(w-r,y+2,eye)
        if kind=="brute":
            d.polygon(b,bone,[(w-6,8),(w+3,0),(w+1,7),(w-4,11)])
            for i in range(3):
                b.fill(eye,(6+i*3,16,2,2))
        if kind=="hopper":
            d.lines(b,dk,False,[(2,h+2),(0,5),(7,h)],3)
            d.line(b,hi,(1,4),(6,h))
    elif kind in ("turret","pillbox"):
        for u in (1,w):
            b.fill(INK,(u,9,3,8))
            b.fill(hi,(u,10,2,3))
            b.fill(eye,(u,14,2,1))
        b.fill(col,(6,3,w-8,2))
        for u in range(6,w-1,3):
            b.fill(INK,(u,h,2,2))
    else:
        for u in (2,w):
            d.line(b,dk,(u,h),(u,3),2)
            b.fill(acid,(u-1,1+frame,3,3))
            b.fill(hi,(u,6,1,3))
        if kind=="nest":
            for u in (7,13,19):
                b.fill(hi,(u,3,4,1))
                b.fill(dk,(u,h,2,3))
    if face<0:
        b = pygame.transform.flip(b,True,False)
    if hurt:
        b.fill((195,195,195,0),special_flags=pygame.BLEND_RGB_ADD)
    # A bright rim separates the carapace from dark, patterned backdrops.
    if kind not in ("carrier","pillbox"):
        for x in range(1,b.get_width()-1):
            for y in range(b.get_height()):
                pixel=b.get_at((x,y))
                if pixel.a:
                    if max(pixel[:3])>45:
                        b.set_at((x,y),sh(pixel[:3],1.28))
                    break
    sprite=outline(b)
    scale=2 if kind in ("carrier","pillbox") else 2.4
    _cache[key]=pygame.transform.scale(sprite,(round(sprite.get_width()*scale),round(sprite.get_height()*scale)))
    return _cache[key]

def capsule(letter, t):
    key = ("cap", letter, int(t * 8) % 2)
    s = _cache.get(key)
    if s is None:
        col = WEAPONS[letter]["cap"] if letter in WEAPONS else {"+": (255, 120, 150), "W": (130, 220, 255), "U": (255, 240, 120)}[letter]
        b = S(34,26)
        for pad,c in [(0,INK),(2,(116,147,178)),(3,(42,56,84)),(5,INK)]:
            pygame.draw.polygon(b,c,[(pad+5,pad),(28-pad,pad),(33-pad,5+pad),
                                     (33-pad,20-pad),(28-pad,25-pad),(5+pad,25-pad),
                                     (pad,20-pad),(pad,pad+5)])
        b.fill(sh(col,.55),(7,4,20,18))
        b.fill(col,(7,4,20,16))
        b.fill(sh(col,1.55),(8,4,18,2))
        for x in (2,29):
            b.fill(INK,(x,7,3,12))
            for j in range(3):
                b.fill((248,254,255) if j==key[-1] else col,(x,8+4*j,3,3))
        # Five-column arcade lettering remains legible when flashing.
        rows = {"R":(30,17,17,30,20,18,17),"S":(15,16,16,14,1,1,30),
                "L":(16,16,16,16,16,16,31),"M":(17,27,21,21,17,17,17),
                "F":(31,16,16,30,16,16,16),"H":(17,17,17,31,17,17,17),
                "B":(30,17,17,30,17,17,30),"W":(17,17,17,21,21,27,17),
                "+":(0,14,14,31,14,14,0),"U":(17,17,17,17,17,17,14)}
        for y,row in enumerate(rows[letter]):
            for x in range(5):
                if row & (16>>x):
                    b.fill(INK,(12+2*x,6+2*y,2,2))
        _cache[key] = s = b

    return s


# ---- tiles ------------------------------------------------------------------------------------------------
def rock_tile(biome, top, var, left, right, below_solid):
    P = BIOMES[biome]
    base, light, dark = P["rock"]
    cap = P["cap"]
    b = pygame.Surface((TILE, TILE))
    rng = random.Random(var*131+int(top))
    b.fill(sh(dark,.8))
    for j in range(2):
        for i in range(2):
            x,y=i*16,j*16
            color=mix(dark,base,rng.uniform(.26,.9))
            a,bend=rng.randrange(2,8),rng.randrange(2,8)
            pts=[(x,y+a),(x+bend,y),(x+15,y),(x+15,y+16-a),(x+16-bend,y+15),(x,y+15)]
            pygame.draw.polygon(b,color,pts)
            pygame.draw.lines(b,mix(color,light,.24),False,pts[:3],2)
            b.fill(dark,(x+rng.randrange(3,11),y+6,4,2))
    if biome=='wreck':
        b.fill(base,(1,1,30,30))
        b.fill(light,(1,1,30,2))
        for j in range(3):
            b.fill(dark,(6,10+j*5,20,3))
    elif biome in ('hive','core','magma'):
        pygame.draw.lines(b,sh(cap,.53),False,[(16,0),(8+var%8,12),(20,24),(16,32)],3)
        pygame.draw.circle(b,dark,(12,12),5)
        pygame.draw.circle(b,cap,(12,12),2)
    elif biome in ('frozen','cavern','abyss') and var%5==2:
        pygame.draw.polygon(b,sh(cap,.75),[(4,26),(8,6),(14,17),(26,10),(18,26)])
    elif biome=='ruins':
        pygame.draw.rect(b,base,(2,2,28,28),4)

    if top:
        b.fill(sh(cap, .55), (0, 0, TILE, 9))
        b.fill(cap, (0, 0, TILE, 7))
        b.fill(sh(cap, 1.25), (0, 0, TILE, 2))
        for x in range(0, TILE, 4):
            h = 7 + (rng.randrange(0, 4))
            b.fill(sh(cap, .7), (x, 7, 3, h - 7))
        if biome in ("jungle","rainforest"):
            for i in range(0,32,4):
                length=rng.randrange(3,17)
                b.fill(sh(cap,.54),(i,6,4,length))
                b.fill(sh(cap,.8),(i,5,2,length-2))
                b.fill(sh(cap,1.45),(i,1,2,3))
        else:
            b.fill(INK,(0,0,TILE,1))
    if not left:
        b.fill(INK, (0, 0, 1, TILE))
    if not right:
        b.fill(INK, (TILE - 1, 0, 1, TILE))
    return b


def platform_tile(biome, kind, var):
    P = BIOMES[biome]
    col = P["plat"]
    b = S(TILE, TILE)
    if kind == ONEWAY and biome not in ("wreck","core"):
        b.fill(INK,(0,0,32,8))
        b.fill(col,(0,2,32,5))
        b.fill(P["cap"],(0,0,32,3))
        for x in (4,14,24):
            b.fill(sh(col,.65),(x,4,6,2))
        return b
    if kind == ONEWAY:
        b.fill(INK, (0, 0, TILE, 12))
        b.fill(col, (0, 1, TILE, 9))
        b.fill(sh(col, 1.3), (0, 1, TILE, 2))
        b.fill(sh(col, .6), (0, 8, TILE, 2))
        b.fill(sh(P["cap"],1.25),(0,1,TILE,2))
        b.fill(INK,(2,4,28,5))
        for x in (4,24):
            b.fill(col,(x,4,4,6))
            b.fill(P["glow"],(x,5,3,2))
        b.fill(sh(col,.85),(11,5,10,3))
    elif kind == BRIDGE:
        b.fill(INK, (0, 0, TILE, 10))
        b.fill(sh(col, .8), (0, 1, TILE, 7))
        b.fill(sh(col, 1.2), (1, 1, TILE - 2, 2))
        b.fill(INK, (2, 10, 3, 6))
        b.fill(INK, (TILE - 5, 10, 3, 6))
        b.fill(P["glow"], (TILE // 2 - 1, 3, 2, 2))
    else:  # CRUMBLE
        pygame.draw.polygon(b, INK, [(0, 0), (TILE, 0), (TILE - 3, 16), (TILE // 2, 22), (3, 16)])
        pygame.draw.polygon(b, sh(col, 1.15), [(1, 1), (TILE - 1, 1), (TILE - 4, 14), (TILE // 2, 20), (4, 14)])
        b.fill(sh(col, 1.5), (1, 1, TILE - 2, 3))
        pygame.draw.line(b, INK, (10, 4), (14, 14), 1)
        pygame.draw.line(b, INK, (22, 4), (18, 12), 1)
    return b


def spike_tile(biome):
    P = BIOMES[biome]
    b = S(TILE, TILE)
    for k in range(4):
        x = k * 8
        pygame.draw.polygon(b, INK, [(x, TILE), (x + 4, 14), (x + 8, TILE)])
        pygame.draw.polygon(b, P["spike"], [(x + 1, TILE), (x + 4, 17), (x + 7, TILE)])
    return b


def liquid_tile(biome, frame):
    P = BIOMES[biome]
    a, c = P["liq"]
    b = pygame.Surface((TILE, TILE))
    b.fill(c)
    for x in range(0, TILE, 2):
        y = int(4 + math.sin((x + frame * 6) * .35) * 2)
        b.fill(a, (x, y, 2, TILE - y))
    b.fill(sh(a, 1.5), (0, 3, TILE, 2))
    return b


# ---- parallax backgrounds -----------------------------------------------------------------------------------
def mix(a,b,u):
    return tuple(round(x+(y-x)*u) for x,y in zip(a,b))


def frond(s, x, y, dx, dy, col, light):
    """Split leaves around a curved rib."""
    d = pygame.draw
    for i in range(10):
        u = i/10
        a, b = x+u*dx, y+dy*u-11*math.sin(u*math.pi)
        for side in (-1,1):
            w = (1-u)*.32
            d.polygon(s,col,[(a,b),(a+dx*.17-side*dy*w,b+dy*.17+side*dx*w),
                             (a+dx*.13,b+dy*.13)])
        if i:
            d.line(s,light,prev,(a,b))
        prev = a,b


def forest(which):
    # Each strip is built once at half resolution. Foreground foliage is opaque.
    s = S(480,270)
    r = random.Random(711+which)
    d = pygame.draw
    dark,mid,lit = [
        ((17,60,73),(23,78,84),(48,117,116)),
        ((6,34,45),(12,55,60),(29,96,82)),
        ((3,15,27),(6,36,41),(18,74,65))][which]
    front = which == 2
    for x in range(12,480,(27,91,291)[which]):
        x += r.randrange(-9,17)
        w = r.randrange(4,11) + which*7
        tilt = r.randint(-26,26)
        path = [(x+int(tilt*y/270+math.sin(y*.026+x)*5),y) for y in range(-15,292,15)]
        for side in (-1,1):
            u,v = path[r.randint(4,7)]
            d.lines(s,dark,False,[(u,v),(u+side*27,v-37),(u+side*83,v-63)],w//2)
        d.lines(s,dark,False,path,w)
        for j in range(4):
            offset = r.randint(-w//2+2,w//2-2)
            d.lines(s,mid,False,[(u+offset,v) for u,v in path],r.randint(1,3))
        for u,v in path[2::3]:
            d.line(s,lit,(u-w//2,v),(u-w//2+1,v+9),2)
            if which and (not front or v<68 or v>220):
                frond(s,u,v,r.choice((-28,27)),r.randint(-14,9),mid,lit)
    for i in range(38):
        x = r.randrange(480)
        y = r.randrange(8,32 if front else 60)
        d.ellipse(s,dark,(x-35,-25,70,y+25))
        end = y+r.randrange(9,44 if front else 87)
        d.line(s,mid,(x,y-8),(x,end),r.choice((1,2)))
        for v in range(y,end,6):
            side = r.choice((-1,1))
            d.polygon(s,mid,[(x,v),(x+side*6,v+3),(x+side*4,v+7)])
        if which:
            frond(s,x,y,r.choice((-32,32)),r.randint(6,23),mid,lit)
    for i in range(56):
        x = r.randrange(480)
        y = 278 if front else r.randint(206,271)
        frond(s,x,y,r.randint(-48,48),-r.randint(14,37),dark,mid)
    if which==1:
        for j in range(96):
            x,y = r.randrange(480),r.randint(153,204)
            frond(s,x,y,r.randint(-36,36),r.randint(-36,0),mid,dark if j%3 else lit)
            if j%5==0:
                d.circle(s,(92,176,117),(x,y-25),1)
    if front:
        for x in (19, 302):
            for side in (-1,1):
                for i in range(5):
                    d.lines(s,dark,False,[(x,188),(x+side*(14+i*4),232),
                            (x+side*(36+i*11),269)],9)
            for y in (64,185,225):
                for i in range(5):
                    frond(s,x,y,r.randint(-54,54),r.randint(-32,20),mid,lit)
        for j in range(90):
            x = r.randrange(480)
            frond(s,x,272,r.randint(-55,55),r.randint(-65,-16),
                  mid if j<42 else dark,lit if j<42 else mid)
    return up(s)


def islands(which,p,rng):
    s = S(480,190)
    col = p["near" if which else "far"]
    for x in range(16,480,106 if which else 63):
        y = rng.randint(65,112) if which else rng.randint(18,98)
        w = rng.randint(24,44) if which else rng.randint(12,24)
        for j in range(4):
            u = x+rng.randint(-w,w)
            s.fill(mix(col,p["glow"],.35),(u,y-6,rng.randint(1,3),rng.randint(10,60)))
        for j in range(-w,w,5):
            h = int((w-abs(j))*1.1)+rng.randrange(6,23)
            s.fill(sh(col,rng.uniform(.78,1.08)),(x+j,y,5,h))
        for j in range(5):
            u = x+rng.randint(-w,w-6)
            h = rng.randrange(4,29)
            s.fill(col,(u,y-h,6,h))
            s.fill(p["glow"],(u,y-h,3,2))
        s.fill(mix(col,p["glow"],.6),(x-w,y,2*w,3))
        for j in range(5):
            s.fill(mix(col,p["glow"],.3),(x-w+rng.randint(-35,26),y+40+j*3,w+20,1))
    return up(s)


def sky(biome):
    def mk():
        p=BIOMES[biome]
        a,b=p['sky']
        if biome=='jungle':
            a,b=(16,25,68),(61,197,167)
        s=S(480,270)
        rng=random.Random(66)
        for y in range(270):
            s.fill(mix(a,b,min(1,y/168)),(0,y,480,1))
        for _ in range(145):
            x,y=rng.randrange(480),rng.randrange(129)
            s.fill(mix(a,p['glow'],rng.uniform(.18,.7)),(x,y,1+rng.randrange(2),1))
        if biome not in ('cavern','abyss','hive','rainforest'):
            gold=(255,190,100) if biome in ('jungle','magma','ruins') else p['glow']
            for j in range(-46,47):
                r=int(math.sqrt(46**2-j*j))
                col=mix(gold,b,(j+46)/123)
                s.fill(col,(367-r,74+j,2*r,1))
                if j in (-20,-19,-13,-12,-11,2,4,5,21,22,23):
                    s.fill(mix(col,a,.23),(367-r,74+j,int(1.6*r),1))
            for j in (0,2,4):
                pts=[(367+78*math.cos(i/30),74+j-22*math.cos(i/30)+9*math.sin(i/30)) for i in range(-19,117)]
                pygame.draw.lines(s,mix(gold,(255,244,232),.55),False,pts,1)
            for _ in range(20):
                x,y=rng.randrange(480),rng.randrange(42,148)
                for i in range(5):
                    s.fill(mix(b,p['glow'],.18),(x+rng.randrange(-22,20),y+rng.randrange(6),rng.randrange(7,43),1))
        return up(s)
    return cached(('sky',biome),mk)


def layer(biome,which):
    def mk():
        p=BIOMES[biome]
        rng=random.Random(biome+str(which))
        if biome=="rainforest":
            return forest(which)
        if biome=="isles":
            return islands(which,p,rng)
        h=130 if which else 165
        s=S(480,h)
        d=pygame.draw
        col=p['near' if which else 'far']
        if biome=='jungle':
            col=(13,63,69) if which else (31,111,112)
        hi=mix(col,p['glow'],.17)
        low=mix(col,INK,.32)
        lamp=mix(col,p['glow'],.62)
        # Faceted ridges behind the silhouettes.
        for x in range(-40,540,36):
            y=rng.randrange(29,90) if not which else rng.randrange(76,121)
            d.polygon(s,col,[(x-70,h),(x-19,y+21),(x,y),(x+65,h)])
            d.polygon(s,hi,[(x,y),(x+12,y+int((h-y)*.185)),(x+5,y+18),(x+7,y+24),(x-3,y+18)])
        for x in range(9,480,23 if which else 37):
            y=rng.randrange(18,89) if which else rng.randrange(42,115)
            if biome=='jungle':
                d.lines(s,low,False,[(x+6,h),(x-2,y+22),(x,y)],7)
                for side in (-1,1):
                    d.line(s,low,(x,y+28),(x+side*17,y+8),3)
                    for j in range(9):
                        u=x+side*rng.randrange(24)
                        v=y+rng.randrange(-8,10)
                        d.ellipse(s,low,(u-10,v,20,11))
                        d.ellipse(s,col,(u-10,v-2,19,9))
                        s.fill(hi,(u-6,v-2,8,2))
                        if rng.random()<.28:
                            s.fill(col,(u,v+3,1,rng.randrange(14,45)))
                            s.fill(lamp,(u+1,v+8,1,2))
            elif biome in ('wreck','ruins'):
                w=rng.randrange(10,25)
                s.fill(low,(x,y,w,h-y))
                s.fill(hi,(x,y,3,h-y))
                if biome=='wreck':
                    d.line(s,hi,(x+6,y-16),(x+6,y))
                    s.fill(lamp,(x+5,y-16,3,2))
                    for j in range(y+4,h,6):
                        for i in range(4,w,4):
                            if rng.randrange(3)==0:s.fill(lamp,(x+i,j,2,2))
                else:
                    for j in range(3):
                        s.fill(col,(x-4+j,y+j*4,w+8-2*j,3))
                    s.fill(hi,(x-4,y,w+8,1))
                    for j in range(y+18,h,16):
                        s.fill(col,(x,j,w,2))
            elif biome in ('hive','core'):
                pts=[(x+int(9*math.sin(j*.16)),j) for j in range(y,h,3)]
                d.lines(s,low,False,pts,9)
                d.lines(s,hi,False,pts,2)
                for u,v in pts[::6]:
                    d.circle(s,col,(u,v),8)
                    d.circle(s,hi,(u,v),6,2)
                    d.circle(s,lamp,(u,v),2)
            elif biome=='abyss':
                for i in (-1,0,1):
                    pts=[(x+i*4+int(6*math.sin(j*.14+i)),j) for j in range(y+abs(i)*11,h,3)]
                    d.lines(s,low,False,pts,4)
                    d.circle(s,lamp,pts[0],2)
                    d.circle(s,hi,(x,y-12),3,1)
            else:
                base=0 if biome=='cavern' else h
                tip=h-y if not base else y
                d.polygon(s,low,[(x-17,base),(x+4,tip),(x+15,base)])
                d.polygon(s,hi,[(x+4,tip),(x+13,base),(x+3,base)])
                d.line(s,lamp,(x+4,tip),(x+5,tip+int((base-tip)*.2)),2)
        return up(s)
    return cached(('layer',biome,which),mk)
