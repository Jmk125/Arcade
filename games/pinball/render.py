"""Drawing: everything is drawn on a 960x540 canvas that the app scales up (nearest neighbour) to the TV."""
import math
import os
import random

import pygame

from tables import TW, TH, LANE_X, LANE_FLOOR

CW, CH = 960, 540
S = 0.47                       # table units -> canvas pixels
OX, OY = 334, 12               # where table (0, 0) sits on the canvas
R_BALL = 15

DMD_W, DMD_H = 96, 24          # dots
DMD_PITCH = 3
DMD_X, DMD_Y = 20, 22

AMBER = (255, 150, 24)
AMBER_DIM = (46, 18, 2)
WHITE = (240, 240, 250)
BLACK = (0, 0, 0)


def tx(x):
    return OX + x * S


def ty(y):
    return OY + y * S


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


class Fonts:
    def __init__(self, path):
        self.path = path if os.path.exists(path) else None
        self.cache = {}

    def get(self, size):
        f = self.cache.get(size)
        if f is None:
            f = self.cache[size] = pygame.font.Font(self.path, size)
        return f

    def text(self, surf, s, size, color, pos, anchor="tl", shadow=True):
        f = self.get(size)
        img = f.render(s, False, color)
        r = img.get_rect()
        setattr(r, {"tl": "topleft", "tc": "midtop", "tr": "topright", "mc": "center", "ml": "midleft"}[anchor], pos)
        if shadow:
            sh = f.render(s, False, (0, 0, 0))
            surf.blit(sh, r.move(1, 1))
        surf.blit(img, r)
        return r


def lane_color(pal, name):
    return {"a": pal["accent"], "b": pal["accent2"], "c": (120, 255, 160)}.get(name, pal["accent"])


# ---------------------------------------------------------------------------------------
class Renderer:
    def __init__(self, font_path):
        self.fonts = Fonts(font_path)
        self.static = {}            # table key -> prerendered Surface
        self.dot_mask = self._make_dot_mask()
        self.dmd_base = self._make_dmd_base()
        self.dmd_small = pygame.Surface((DMD_W, DMD_H))
        self.t = 0.0

    # ---- DMD -------------------------------------------------------------
    def _make_dot_mask(self):
        m = pygame.Surface((DMD_W * DMD_PITCH, DMD_H * DMD_PITCH))
        m.fill((0, 0, 0))
        for y in range(DMD_H):
            for x in range(DMD_W):
                pygame.draw.rect(m, (255, 255, 255), (x * DMD_PITCH, y * DMD_PITCH, DMD_PITCH - 1, DMD_PITCH - 1))
        return m

    def _make_dmd_base(self):
        b = pygame.Surface(self.dot_mask.get_size())
        b.fill((0, 0, 0))
        b.blit(self.dot_mask, (0, 0), special_flags=pygame.BLEND_ADD)
        b.fill(AMBER_DIM, special_flags=pygame.BLEND_MULT)
        return b

    def draw_dmd(self, canvas, lines, color=AMBER):
        """lines: list of (text, row_y_in_dots, x_offset_in_dots or None for centered)."""
        small = self.dmd_small
        small.fill((0, 0, 0))
        f = self.fonts.get(8)
        for text, y, x in lines:
            img = f.render(text, False, (255, 255, 255))
            px = (DMD_W - img.get_width()) // 2 if x is None else x
            small.blit(img, (px, y))
        big = pygame.transform.scale(small, self.dot_mask.get_size())
        big.blit(self.dot_mask, (0, 0), special_flags=pygame.BLEND_MULT)
        big.fill(color, special_flags=pygame.BLEND_MULT)
        out = self.dmd_base.copy()
        out.blit(big, (0, 0), special_flags=pygame.BLEND_ADD)
        canvas.blit(out, (DMD_X, DMD_Y))

    # ---- static art ------------------------------------------------------
    def table_outline(self):
        pts = []
        for i in range(41):
            a = math.radians(180 + 180 * i / 40)
            pts.append((tx(312 + 300 * math.cos(a)), ty(312 + 300 * math.sin(a))))
        pts += [(tx(612), ty(1100)), (tx(12), ty(1100))]
        return pts

    def build_static(self, table):
        pal = table.pal
        surf = pygame.Surface((CW, CH))
        # backdrop behind everything
        for y in range(CH):
            c = mix(shade(pal["bg1"], 0.55), shade(pal["bg2"], 0.45), y / CH)
            pygame.draw.line(surf, c, (0, y), (CW, y))
        rnd = random.Random(hash(table.key) & 0xFFFF)
        for _ in range(120):
            x, y = rnd.randrange(CW), rnd.randrange(CH)
            surf.set_at((x, y), shade(pal["text"], rnd.uniform(0.15, 0.5)))
        # playfield
        field = pygame.Surface((CW, CH), pygame.SRCALPHA)
        poly = self.table_outline()
        play = pygame.Surface((CW, CH))
        for y in range(CH):
            c = mix(pal["bg1"], pal["bg2"], max(0.0, min(1.0, (y - OY) / (TH * S))))
            pygame.draw.line(play, c, (0, y), (CW, y))
        art = getattr(self, "art_" + table.key, None)
        if art:
            art(play, table)
        mask = pygame.Surface((CW, CH))
        mask.fill((0, 0, 0))
        pygame.draw.polygon(mask, (255, 255, 255), poly)
        play.blit(mask, (0, 0), special_flags=pygame.BLEND_MULT)
        surf.blit(play, (0, 0), special_flags=pygame.BLEND_ADD)
        # table frame
        pygame.draw.polygon(surf, shade(pal["wall"], 0.5), poly, 5)
        pygame.draw.polygon(surf, pal["wall"], poly, 2)
        # plunger lane shading
        lane = pygame.Rect(int(tx(572)), int(ty(170)), int((612 - 572) * S), int((TH - 170) * S))
        shade_s = pygame.Surface(lane.size, pygame.SRCALPHA)
        shade_s.fill((0, 0, 0, 90))
        surf.blit(shade_s, lane.topleft)
        # walls
        w = table.world
        for s in w.segs:
            if not s.visible or s.kind in ("drop", "target", "sling"):
                continue
            a, b = (tx(s.a[0]), ty(s.a[1])), (tx(s.b[0]), ty(s.b[1]))
            col = pal["wall"] if s.kind != "rubber" else pal["accent"]
            pygame.draw.line(surf, shade(col, 0.45), a, b, 5)
            pygame.draw.line(surf, col, a, b, 2)
        for p in w.posts:
            if p.kind == "post":
                c = (int(tx(p.x)), int(ty(p.y)))
                pygame.draw.circle(surf, shade(pal["accent"], 0.5), c, int(p.r * S) + 2)
                pygame.draw.circle(surf, pal["accent"], c, int(p.r * S))
                pygame.draw.circle(surf, (255, 255, 255), (c[0] - 1, c[1] - 1), max(1, int(p.r * S) // 3))
        # saucers (the hole itself; the ring is animated)
        for sc in table.saucers:
            c = (int(tx(sc["x"])), int(ty(sc["y"])))
            pygame.draw.circle(surf, (0, 0, 0), c, int(21 * S) + 2)
        if table.key == "turbo":
            self.draw_bridge(surf,table)
        # Mirrored sling plastics and raised lane guides.
        for side in (-1, 1):
            def point(x, y):
                return int(tx(292 + side*x)), int(ty(y))
            poly = [point(188,680),point(188,796),point(136,831)]
            pygame.draw.polygon(surf, shade(pal["accent"],.28), poly)
            pygame.draw.polygon(surf, pal["wall"], poly, 1)
            for i in range(4):
                pygame.draw.line(surf, pal["accent"], point(183,746+i*14),
                                 point(173-i*4,754+i*14), 2)
            for y in (712,790):
                pygame.draw.circle(surf, WHITE, point(183,y), 2)
        for i, x in enumerate((215,292,369)):
            self.fonts.text(surf, "ABC"[i], 8, pal["wall"], (tx(x),ty(130)), "mc")
        # table name painted low on the playfield
        self.fonts.text(surf, table.name, 8, shade(pal["wall"], 0.6), (int(tx(292)), int(ty(1010))), "tc", shadow=False)
        self.side_panels(surf, table)
        return surf

    def side_panels(self, surf, table):
        pal = table.pal
        # DMD housing
        r = pygame.Rect(DMD_X - 8, DMD_Y - 8, DMD_W * DMD_PITCH + 16, DMD_H * DMD_PITCH + 16)
        pygame.draw.rect(surf, (8, 6, 10), r)
        pygame.draw.rect(surf, shade(pal["wall"], 0.5), r, 3)
        pygame.draw.rect(surf, pal["wall"], r.inflate(-6, -6), 1)
        # objectives box
        r2 = pygame.Rect(12, 126, 302, 172)
        pygame.draw.rect(surf, (8, 6, 12), r2)
        pygame.draw.rect(surf, shade(pal["accent"], 0.6), r2, 2)
        self.fonts.text(surf, "BOX SCORE" if table.key=="stadium" else "MISSIONS", 8, pal["accent2"], (22, 134))
        # right marquee
        r3 = pygame.Rect(640, 12, 308, 150)
        pygame.draw.rect(surf, (8, 6, 12), r3)
        pygame.draw.rect(surf, shade(pal["accent2"], 0.6), r3, 2)
        mar = getattr(self, "marquee_" + table.key, None)
        if mar:
            mar(surf, table, r3)
        self.fonts.text(surf, table.name, 16 if len(table.name) < 16 else 8, pal["accent2"], (r3.centerx, r3.y + 14), "tc")
        self.fonts.text(surf, table.tagline, 8, pal["text"], (r3.centerx, r3.bottom - 22), "tc")

    # ---- per-table playfield art ------------------------------------------
    def art_kraken(self,c,table):
        d = pygame.draw
        rng = random.Random(17)
        # Copper sunset, silhouetted cliffs and moonlight on the water.
        for y in range(12,168):
            d.line(c,mix((31,14,63),(233,87,74),y/168),(330,y),(630,y))
        for r,col in [(46,(237,101,72)),(38,(255,165,73)),(32,(255,219,130))]:
            d.circle(c,col,(471,104),r)
        for i in range(68):
            c.set_at((rng.randrange(345,610),rng.randrange(20,97)),WHITE)
        for sign in (-1,1):
            d.polygon(c,(27,19,51),[(471+sign*x,y) for x,y in
                       [(144,69),(120,89),(108,80),(103,121),(91,112),(80,143),
                        (54,155),(41,168),(144,168)]])
        for y in range(168,495):
            d.line(c,mix((20,67,100),(4,21,42),(y-168)/327),(330,y),(630,y))
        for i in range(370):
            x,y = rng.randrange(338,600),rng.randrange(168,440)
            color = (42,109,139) if i%4 else (16,44,77)
            if abs(x-470)<33 and y<210:
                color = (206,109,98)
            d.line(c,color,(x,y),(x+rng.randint(2,12),y))
        for r in range(26,95,12):
            d.ellipse(c,(19,82,106),(471-r,254-r//2,2*r,r),1)
        # Brig with a black pennant and a bow gun.
        d.polygon(c,(28,15,31),[(419,387),(520,387),(504,412),(441,412)])
        for y in (390,397,405):
            d.line(c,(149,76,42),(422+(y-390),y),(518-(y-390),y),3)
        for x in (445,458,471,484,497):
            d.circle(c,(255,189,62),(x,397),3)
        for x,h in [(443,350),(472,333),(498,353)]:
            d.line(c,(207,152,86),(x,h),(x,388),3)
            w = 13 if x==472 else 10
            d.polygon(c,(252,215,147),[(x-w,h+8),(x+w,h+8),(x+w-3,371),(x+w,383),(x-w,383),(x-w-4,366)])
            d.line(c,(80,46,38),(x-w-3,h+7),(x+w+3,h+7),2)
        d.polygon(c,BLACK,[(472,329),(495,329),(488,333),(495,338),(472,338)])
        d.circle(c,WHITE,(481,333),3)
        for x in (480,482):
            c.set_at((x,333),BLACK)
        self.fonts.text(c,"BLACK TIDE",8,table.pal["accent2"],(471,422),"mc")

    def marquee_kraken(self,c,table,r):
        x,y = r.centerx,r.centery+3
        for side in (-1,1):
            for i in range(3):
                u = x+side*(68+i*15)
                pygame.draw.circle(c,(157,78,33),(u,y+8-i*5),9)
                pygame.draw.circle(c,(255,211,78),(u,y+6-i*5),8,2)
        self.fonts.text(c,"KRAKEN",12,table.pal["wall"],(x,y-15),"mc")

    def draw_kraken(self,c,g):
        s,t = g.kraken,g.time
        d = pygame.draw
        gold = g.table.pal["accent2"]
        pink = (255,108,150)
        dark = (35,11,52)
        x,y = int(tx(s.center[0])),int(ty(s.center[1]))
        if s.phase=="arms":
            for i in sorted(s.live):
                a,b = s.tips[i]
                u,v = int(tx(a)),int(ty(b))
                sign = 1 if i%2 else -1
                # Tapered arms wave from the water to the solid tip.
                root = u+sign*39
                d.ellipse(c,(92,220,219),(root-16,v+15,32,9),2)
                for j in range(13):
                    k = j/12
                    px = round(root-sign*39*k)
                    py = round(v+19*(1-k)+math.sin(k*math.pi)*(10*math.sin(t*3+i)-10))
                    r = 11-j//2
                    d.circle(c,dark,(px,py),r+1)
                    d.circle(c,(160,48,125),(px,py),r)
                    d.circle(c,pink,(px,py-3),r//2)
                    if j%3==0:
                        d.circle(c,(255,183,148),(px,py+4),2)
                d.circle(c,dark,(u,v),13)
                d.circle(c,gold,(u,v),11,2)
                d.circle(c,pink,(u,v),7)
                d.circle(c,WHITE if math.sin(6*t+i)>0 else gold,(u,v),4)
            # Draw after all eight arms so the moving curls never hide a bar.
            for i in s.live:
                a,b = s.tips[i]
                u,v = int(tx(a)),int(ty(b))-20
                fraction = s.arm_hp[i] / s.max_arm_hp
                color = (85,242,165) if fraction > .5 else gold if fraction > .25 else (255,72,84)
                d.rect(c,dark,(u-13,v,26,6))
                d.rect(c,WHITE if t<s.arm_flash[i] else color,(u-12,v+1,max(1,round(24*fraction)),4))
                if s.max_arm_hp<=6:
                    for tick in range(1,s.max_arm_hp):
                        d.line(c,dark,(u-12+round(24*tick/s.max_arm_hp),v+1),
                               (u-12+round(24*tick/s.max_arm_hp),v+4))
        elif s.phase=="head":
            col = WHITE if t<s.flash else (198,55,139)
            d.ellipse(c,(61,191,212),(x-50,y+12,100,22),3)
            for sign in (-1,1):
                for i in range(4):
                    u = x+sign*(6+8*i)
                    d.arc(c,pink,(u-9,y+8+i*2,19,21),math.pi,math.tau,5)
                for j in range(18):
                    a = j*.29
                    u = x+sign*(18+2*j+7*math.sin(a))
                    v = y+9+11*math.sin(a+t*3)+j*.42
                    d.circle(c,col,(u,v),8-j//3)
                    if j%3==0:
                        d.circle(c,(255,162,145),(u,v+2),2)
            d.ellipse(c,dark,(x-34,y-39,68,67))
            d.ellipse(c,col,(x-31,y-36,62,60))
            d.ellipse(c,(249,105,153),(x-20,y-32,35,12))
            for sign in (-1,1):
                u = x+sign*15
                d.circle(c,dark,(u,y-2),13)
                d.circle(c,gold,(u,y-2),10)
                d.ellipse(c,BLACK,(u-3,y-10,6,16))
                d.circle(c,WHITE,(u+3,y-6),2)
                d.line(c,dark,(u+sign*12,y-14),(u-sign*10,y-6),5)
            d.polygon(c,gold,[(x-7,y+11),(x+7,y+11),(x,y+23)])
            fraction = s.hp / s.max_hp
            color = (85,242,165) if fraction > .5 else gold if fraction > .25 else (255,72,84)
            d.rect(c,dark,(x-43,y-53,86,10))
            d.rect(c,WHITE,(x-43,y-53,86,10),1)
            d.rect(c,color,(x-41,y-51,max(1,round(82*fraction)),6))
            self.fonts.text(c,f"{math.ceil(s.left)}s",12,WHITE,(x,y+47),"mc")
        else:
            d.rect(c,(86,37,19),(x-23,y-16,46,34),border_radius=7)
            d.rect(c,gold,(x-23,y-16,46,34),3,border_radius=7)
            for dx in (-14,14):
                d.line(c,gold,(x+dx,y-15),(x+dx,y+16),3)
            d.line(c,gold,(x-21,y-2),(x+21,y-2),3)
            d.rect(c,gold,(x-5,y-6,10,12))
            d.circle(c,BLACK,(x,y),2)
            self.fonts.text(c,"LOOT",8,WHITE,(x,y+29),"mc")
        if 0<s.splash-t<.52:
            w = int((.65+t-s.splash)*85)+14
            d.ellipse(c,(160,255,246),(x-w,y-w//2,w*2,w),2)
        text = f"{len(s.live)} ARMS" if s.live else (f"{math.ceil(s.left)} SEC" if s.phase=="head" else "BOOTY!")
        self.fonts.text(c,text,12,WHITE,(794,99),"mc")
        target = s.shot[1] if s.shot else (min(s.live) if s.live else s.phase)
        a,b = s.position(target)
        dx,dy = tx(a)-471,ty(b)-364
        length = max(1,math.hypot(dx,dy))
        end = (471+dx*19/length,364+dy*19/length)
        d.line(c,dark,(471,364),end,10)
        d.line(c,(87,107,124),(471,364),end,6)
        d.circle(c,BLACK,end,4)
        if s.shot:
            k = 1-max(0,s.shot[0]-t)/.42
            pos = (int(471+dx*k),int(364+dy*k))
            d.circle(c,gold,pos,7)
            d.circle(c,BLACK,pos,5)

    def art_island(self, c, table):
        d = pygame.draw
        rng = random.Random(52)
        for y in range(10,210):
            d.line(c,mix((29,26,72),(220,77,37),y/210),(334,y),(625,y))
        for r,col in [(46,(176,69,47)),(38,(255,128,44)),(32,(255,204,80))]:
            d.circle(c,col,(471,92),r)
        for y in range(92,130,6):
            d.line(c,(219,90,35),(433,y),(509,y),2)
        for y,col in [(138,(77,40,65)),(164,(17,61,56)),(189,(9,39,38))]:
            pts = [(x,y-rng.randrange(8,54)) for x in range(330,636,13)]
            d.polygon(c,col,pts+[(640,243),(330,243)])
        # Dark fern borders, fossil cave and lava cone.
        for side in (-1,1):
            for y in range(120,440,11):
                x = 471 + side*rng.randint(105,138)
                for k in (-1,1):
                    d.polygon(c,rng.choice([(13,66,51),(18,92,64),(36,120,62)]),
                              [(x,y),(x-side*12,y-7),(x-side*rng.randint(18,39),y+k*13)])
        d.polygon(c,(60,41,44),[(506,165),(527,126),(548,126),(569,165)])
        d.polygon(c,(131,56,34),[(527,126),(548,126),(556,159),(540,144),(534,152)])
        d.polygon(c,(255,88,24),[(526,126),(548,126),(552,150),(542,138),(538,143),(533,132),(519,153)])
        d.ellipse(c,(255,220,70),(525,123,24,6))
        path = [(tx(a),ty(b)) for a,b in table.ramp]
        for width,col in [(16,(37,26,23)),(13,(217,156,82)),(9,(65,44,39))]:
            d.lines(c,col,False,path,width)
            for pt in path[1:-1]:
                d.circle(c,col,pt,width//2)
        for a,b in zip(path,path[1:]):
            d.line(c,(255,199,121),a,((a[0]+b[0])/2,(a[1]+b[1])/2),1)
        for r,col in [(26,(68,77,64)),(20,(34,48,43)),(16,(6,12,19))]:
            d.circle(c,col,(397,258),r)
        for x,y,label in [(397,258,"CAVE"),(544,249,"RAMP")]:
            self.fonts.text(c,label,8,table.pal["accent2"],(x,y),"mc")
        for y in range(360,418,14):
            for sign in (-1,1):
                x = 471+sign*(22+(y-360)//3)
                for dx,dy in [(0,0),(-4,-5),(0,-7),(4,-5)]:
                    d.circle(c,(58,100,63),(x+dx,y+dy),3 if dy==0 else 2)


    def rex(self,c,x,y,gap,look):
        d = pygame.draw
        dark,green,lime = (13,40,31),(71,167,66),(177,224,84)
        def poly(col, points):
            d.polygon(c,col,[(x+a,y+b) for a,b in points])
        # Lower jaw pivots down as the skull rises.
        d.ellipse(c,dark,(x-32,y-38-gap//2,64,58+gap))
        d.ellipse(c,(81,15,29),(x-26,y-9-gap//2,52,19+gap))
        d.ellipse(c,(213,58,55),(x-16,y+gap//2-5,32,10))
        for side in (-1,1):
            poly(green,[(side*27,-8),(side*39,-20),(side*29,-22),(side*32,-37),(side*12,-28)])
        y -= gap//2
        poly(green,[(-29,-15),(-26,-35),(-15,-41),(0,-37),(15,-41),(26,-35),(29,-15),(23,-3),(-23,-3)])
        for side in (-1,1):
            u = x+side*17
            d.circle(c,dark,(u,y-24),10)
            d.circle(c,(255,179,21),(u,y-24),7)
            d.ellipse(c,BLACK,(u-2+look,y-29,4,11))
            d.circle(c,WHITE,(u+2,y-26),1)
            d.line(c,lime,(u+side*10,y-34),(u-side*8,y-27),5)
        poly(lime,[(-26,-6),(-17,-17),(17,-17),(26,-6),(23,0),(-23,0)])
        for k in (-9,9):
            d.ellipse(c,dark,(x+k-3,y-12,6,7))
        for j in range(-21,22,7):
            poly((255,246,208),[(j-3,0),(j+3,0),(j,9 if abs(j)==21 else 5)])
        y += gap+5
        poly(green,[(-26,-2),(26,-2),(20,9),(10,12),(-10,12),(-20,9)])
        d.line(c,lime,(x-21,y),(x+21,y),3)
        for j in range(-18,19,7):
            poly(WHITE,[(j-3,0),(j+3,0),(j,-5)])

    def marquee_island(self,c,table,r):
        # The marquee portrait appears with the playfield head.
        for sign in (-1,1):
            for i in range(3):
                x = r.centerx+sign*(74+14*i)
                pygame.draw.polygon(c,(199,72,30),[(x,r.y+49),(x+7,r.y+56),(x-13,r.y+103)])

    def draw_island(self,c,g):
        s,t = g.island,g.time
        d = pygame.draw
        x,y = int(tx(s.mouth["x"])),int(ty(s.mouth["y"]))
        gap = 22 if s.open else 3
        if s.chew:
            gap = int(3+17*max(0,1-s.chew*4))
        if s.awake:
            self.rex(c,794,95,18,0)
            self.rex(c,x,y,gap,round(2*math.sin(t*1.55)))
            self.fonts.text(c,"FEED REX",8,(212,185,96),(471,398),"mc")
        else:
            self.fonts.text(c,"REX ASLEEP",8,g.table.pal["accent2"],(794,78),"mc")
            self.fonts.text(c,f"{s.tags}/{s.summon_hits} HITS",8,WHITE,(794,97),"mc")
            self.fonts.text(c,"WAKE REX",8,(212,185,96),(471,398),"mc")
            for i in range(s.summon_hits):
                u = 471 + (2*i-s.summon_hits+1)*16
                col = (255,222,84) if i<s.tags else (85,131,89)
                for dx,dy in [(0,0),(-8,-10),(0,-14),(8,-10)]:
                    d.circle(c,col,(u+dx,234+dy),6 if dy==0 else 3)
        if s.awake and s.chew and s.chew<.24:
            d.circle(c,WHITE,(x,y),5)
        if s.open:
            for j in range(3):
                v = y+31+j*10
                d.lines(c,WHITE if int(t*6)%3==2-j else g.table.pal["accent2"],False,
                        [(x-7,v+4),(x,v),(x+7,v+4)],2)
        if g.table.cave_gate.active:
            for panel in g.table.drops:
                if panel.active:
                    u = int(tx(panel.a[0]))
                    d.rect(c,(181,54,26),(u,279,18,14))
                    for j in range(3):
                        d.line(c,(255,192,53),(u+j*6,292),(u+5+j*6,280),2)
            for a,b in [(68,201)]+[(p.a[0],p.b[0]) for p in g.table.drops if p.active]:
                pts = [(tx(a+(b-a)*i/8),ty(582-(29*i/8 if a==68 else 0))+(0 if i%2==0 else 4*math.sin(t*19+i))) for i in range(9)]
                d.lines(c,(44,148,245),False,pts,4)
                d.lines(c,WHITE,False,pts,1)
        else:
            for a in (134,446):
                col = (103,255,131) if a==446 or t>=s.cave_ready else (116,97,88)
                self.fonts.text(c,"UP",8,col,(tx(a),ty(591)),"mc")
        for i,(a,b,vel) in enumerate(s.runners):
            u,v = int(tx(a)),int(ty(b))
            sign = 1 if vel>0 else -1
            col = [(255,152,60),(109,217,237)][i]
            for k in (-1,1):
                d.line(c,col,(u+k*3,v),(u+k*int(4*math.sin(t*17)),v+8),3)
            d.polygon(c,col,[(u-sign*16,v-5),(u,v),(u+sign*8,v-9),(u+sign*5,v+3),(u-sign*5,v+3)])
            d.ellipse(c,col,(u-8,v-5,16,10))
            d.circle(c,col,(u+sign*8,v-7),5)
            d.circle(c,BLACK,(u+sign*9,v-8),1)
            for j in (-5,0,5):
                d.circle(c,(200,68,33),(u+j,v-5),2)
        count = 3 if s.awake else s.summon_hits
        lit = (3 if g.multiball else s.feeds%3) if s.awake else s.tags
        for i in range(count):
            d.circle(c,(255,206,43) if i<lit else (56,94,72),(471+(2*i-count+1)*8,377),5)
        if s.final or t<s.eruption:
            for i in range(16):
                h = int(6+5*math.sin(i+t*10))
                d.line(c,(255,92,21),(425+i*6,420),(425+i*6,420-h),6)
                d.circle(c,(255,209,49),(425+i*6,420-h),2)

    def art_stadium(self, play, table):
        d = pygame.draw
        rnd = random.Random(42)
        # Grandstands, banks of floodlights and striped outfield grass.
        for row in range(8):
            for i in range(50):
                a = math.pi*(1+i/49)
                rad = 138-row*4
                col = rnd.choice([(82,107,155),(170,85,85),(216,206,151),(34,59,104)])
                d.circle(play,col,(int(tx(312)+rad*math.cos(a)),int(ty(312)+rad*math.sin(a))),1)
        for cx in (124,474):
            x,y = int(tx(cx)),int(ty(207))
            d.line(play,(78,103,146),(x,y),(x,y+29),4)
            for i in range(5):
                for j in range(3):
                    d.rect(play,(255,247,198),(x-12+i*5,y+j*5,4,4))
        x,y = int(tx(292)),int(ty(770))
        for k in range(14):
            rad = 248-k*15
            d.polygon(play, (8,81,58) if k%2 else (10,98,65),
                      [(x,y)]+[(x+rad*math.sin(i*.05),y-rad*math.cos(i*.05)) for i in range(-17,18)])
        diamond = [(tx(a),ty(b)) for a,b in table.bases+[(292,770)]]
        d.polygon(play,(159,86,49),diamond,14)
        d.polygon(play,(255,224,177),diamond,2)
        for side in (-1,1):
            d.line(play,WHITE,(x,y),(x+side*133,y-133),1)
        d.polygon(play,WHITE,[(x-8,y-5),(x+8,y-5),(x+8,y+2),(x,y+9),(x-8,y+2)])
        for a,b in table.bases:
            u,v = int(tx(a)),int(ty(b))
            d.polygon(play,(255,243,219),[(u,v-10),(u+10,v),(u,v+10),(u-10,v)])
        d.circle(play,(156,92,51),(x,int(ty(610))),23)
        for width,col in [(17,(188,225,250)),(13,(16,41,65)),(2,(98,149,183))]:
            d.lines(play,col,False,[(tx(a),ty(b)) for a,b in table.ramp[:8]],width)
        for a,b,label in [(101,453,"1B"),(483,453,"2B"),(150,491,"3B"),(292,266,"HR")]:
            u,v = int(tx(a)),int(ty(b))
            d.rect(play,(9,21,45),(u-12,v-8,25,16))
            d.rect(play,table.pal["accent2"],(u-12,v-8,25,16),1)
            self.fonts.text(play,label,8,WHITE,(u,v),"mc")
        self.fonts.text(play,"PLAY BALL",8,(255,230,155),(x,ty(860)),"mc")

    def marquee_stadium(self, surf, table, r):
        for i in range(9):
            x = r.x+21+i*30
            pygame.draw.rect(surf,(13,44,51),(x,r.y+40,27,58))
            self.fonts.text(surf,str(i+1),8,table.pal["text"],(x+13,r.y+52),"mc")
            pygame.draw.line(surf,(86,150,145),(x,r.y+63),(x+26,r.y+63))

    def draw_stadium(self,c,g):
        d = pygame.draw
        s = g.stadium
        for i in range(9):
            x = 674+i*30
            label = str(s.by_inning[i]) if i<len(s.by_inning) else "-"
            color = (255,220,88) if i<=s.innings else (83,121,133)
            self.fonts.text(c,label,16,color,(x,94),"mc")
            if i == s.innings:
                d.rect(c,color,(x-13,52,27,58),1)
        for i,(a,b) in enumerate(g.table.bases):
            u,v = int(tx(a)),int(ty(b))
            on = s.bases & (1<<i)
            if on:
                d.circle(c,(255,212,54),(u,v),13+int(2*math.sin(g.time*8)),2)
            d.polygon(c,(255,215,33) if on else (36,56,65),
                      [(u,v-9),(u+9,v),(u,v+9),(u-9,v)])
            if on:
                d.circle(c,BLACK,(u,v-3),2)
                d.line(c,BLACK,(u-3,v+2),(u+3,v+2),3)
        x,y = int(tx(292)),int(ty(610))
        # Articulated pitcher. The ball rides in the hand through the windup.
        held = next((b for b in g.balls if b.state=="pitch"),None)
        phase = 1-held.pitch_time/1.05 if held else 0
        angle = .5-2.2*min(1,phase*1.5)+3.2*max(0,(phase-.72)/.28)
        side = -s.pitch_side
        hand = (int(x+side*(7+15*math.cos(angle))),int(y+15*math.sin(angle)))
        for k in (-1,1):
            d.line(c,(24,44,83),(x,y+4),(x+k*8,y+17),6)
            d.line(c,WHITE,(x,y+4),(x+k*8,y+16),3)
        d.rect(c,WHITE,(x-7,y-5,15,15))
        d.rect(c,(220,58,56),(x-7,y+7,15,3))
        d.line(c,WHITE,(x+side*6,y),hand,5)
        d.circle(c,(185,104,51),(x-side*10,y+2),6)
        d.circle(c,(245,171,109),(x,y-9),7)
        d.circle(c,(215,45,49),(x,y-13),7)
        d.line(c,(255,89,73),(x-8,y-10),(x+8,y-10),3)
        for k in (-1,1):
            d.circle(c,BLACK,(x+3*k,y-7),1)
        if held:
            d.circle(c,WHITE,hand,5)
            d.arc(c,(220,50,50),(hand[0]-4,hand[1]-4,8,8),1,4,1)
            self.fonts.text(c,"<" if side<0 else ">",16,(255,228,60),(x+side*35,y+21),"mc")
        for i in range(3):
            v = int(ty(390))-i*12
            color = WHITE if int(g.time*6)%3==i else g.table.pal["accent2"]
            d.lines(c,color,False,[(x-6,v+4),(x,v),(x+6,v+4)],2)

    def art_starlight(self, play, table):
        pal = table.pal
        rnd = random.Random(5)
        for _ in range(160):
            x, y = tx(rnd.uniform(0, TW)), ty(rnd.uniform(0, TH))
            c = shade(pal["text"], rnd.uniform(0.2, 0.7))
            play.set_at((int(x), int(y)), c)
            if rnd.random() < 0.15:
                pygame.draw.circle(play, c, (int(x), int(y)), 1)
        # ringed planet
        c = (int(tx(450)), int(ty(760)))
        pygame.draw.circle(play, (60, 30, 110), c, 34)
        pygame.draw.circle(play, (90, 50, 150), c, 34, 2)
        pygame.draw.ellipse(play, (200, 120, 255), pygame.Rect(c[0] - 52, c[1] - 12, 104, 24), 2)
        # nebula blobs
        for cx, cy, r, col in ((150, 640, 70, (50, 20, 90)), (460, 280, 60, (20, 40, 100)), (200, 850, 50, (70, 20, 70))):
            pygame.draw.circle(play, col, (int(tx(cx)), int(ty(cy))), int(r * S))
        # comet
        pygame.draw.line(play, (110, 150, 220), (int(tx(380)), int(ty(180))), (int(tx(300)), int(ty(250))), 2)
        # black hole (gravity well)
        for wx, wy, rad, _ in table.wells:
            c = (int(tx(wx)), int(ty(wy)))
            for k in range(6, 0, -1):
                pygame.draw.circle(play, (20 + k * 6, 8 + k * 3, 40 + k * 10), c, int(rad * S * k / 6))
            pygame.draw.circle(play, (0, 0, 0), c, 7)
            for k, r in enumerate((14, 22, 30)):
                pygame.draw.arc(play, (150, 110, 255), pygame.Rect(c[0] - r, c[1] - r, 2 * r, 2 * r), k * 2.1, k * 2.1 + 2.2, 1)

    def art_haunted(self, play, table):
        pal = table.pal
        # wallpaper stripes
        for i in range(0, TW, 40):
            pygame.draw.rect(play, shade(pal["bg2"], 0.8), (int(tx(i)), 0, int(20 * S), CH))
        # moon
        c = (int(tx(292)), int(ty(250)))
        pygame.draw.circle(play, (90, 80, 120), c, 46)
        pygame.draw.circle(play, (50, 44, 80), (c[0] + 10, c[1] - 6), 40)
        # arched windows
        for cx in (110, 474):
            x, y = int(tx(cx)), int(ty(620))
            pygame.draw.rect(play, (24, 10, 34), (x - 16, y - 10, 32, 56))
            pygame.draw.circle(play, (24, 10, 34), (x, y - 10), 16)
            pygame.draw.rect(play, (120, 80, 40), (x - 16, y - 10, 32, 56), 1)
            pygame.draw.line(play, (120, 80, 40), (x, y - 26), (x, y + 46), 1)
        # cobwebs in the top corners
        for (ox, oy, d) in ((tx(30), ty(330), 1), (tx(556), ty(330), -1)):
            for k in range(1, 5):
                pygame.draw.line(play, (80, 70, 110), (ox, oy), (ox + d * k * 12, oy + 56 - k * 6), 1)
            for r in (14, 28, 42):
                pygame.draw.arc(play, (80, 70, 110), pygame.Rect(ox - r if d > 0 else ox - r, oy - r, r * 2, r * 2),
                                -math.pi / 2 if d > 0 else math.pi, 0 if d > 0 else 3 * math.pi / 2, 1)

    def draw_bridge(self, surf, table):
        pal = table.pal
        # Raised switchback with steel rails and red/white curbing.
        path = [(int(tx(x)),int(ty(y))) for x,y in table.ramp]
        for width,color in ((25,(8,8,14)),(22,(184,196,210)),(18,(55,58,68))):
            pygame.draw.lines(surf,color,False,path,width)
            for point in path[1:-1]:
                pygame.draw.circle(surf,color,point,width//2)
        for a,b in zip(path,path[1:]):
            pygame.draw.line(surf,WHITE,a,((a[0]+b[0])/2,(a[1]+b[1])/2),1)
        x,y = path[0]
        for i in range(6):
            for j in range(2):
                pygame.draw.rect(surf,WHITE if (i+j)%2 else BLACK,(x-12+i*4,y-6+j*4,4,4))
        for side in (-1,1):
            for i in range(7):
                pygame.draw.rect(surf,WHITE if i%2 else pal["accent"],(x+side*10-2,y-12-i*8,4,8))

    def art_turbo(self, play, table):
        pal = table.pal
        # asphalt track around the island
        for off, col in ((30, (34, 34, 30)), (18, (40, 40, 36))):
            pts = [(tx(x), ty(y)) for x, y in table.island]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            big = [(cx + (px - cx) * (1 + off * S / 60), cy + (py - cy) * (1 + off * S / 60)) for px, py in pts]
            pygame.draw.polygon(play, col, big)
        # checkered infield
        pts = [(tx(x), ty(y)) for x, y in table.island]
        pygame.draw.polygon(play, (20, 40, 20), pts)
        cs = 8
        x0, y0 = int(tx(190)), int(ty(450))
        for i in range(0, 30):
            for j in range(0, 30):
                if (i + j) % 2 == 0:
                    px, py = x0 + i * cs, y0 + j * cs
                    if self._in_poly(pts, px + cs // 2, py + cs // 2):
                        pygame.draw.rect(play, (30, 62, 30), (px, py, cs, cs))
        # dashed centre line round the track
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        ring = [(cx + (px - cx) * 1.55, cy + (py - cy) * 1.28) for px, py in pts]
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            n = int(math.dist(a, b) // 8)
            for k in range(0, n, 2):
                p1 = (a[0] + (b[0] - a[0]) * k / max(1, n), a[1] + (b[1] - a[1]) * k / max(1, n))
                p2 = (a[0] + (b[0] - a[0]) * (k + 1) / max(1, n), a[1] + (b[1] - a[1]) * (k + 1) / max(1, n))
                pygame.draw.line(play, (110, 100, 40), p1, p2, 1)
        for pd in table.pads:
            c = (int(tx(pd["x"])), int(ty(pd["y"])))
            pygame.draw.circle(play, (90, 70, 10), c, int(pd["r"] * S) + 3)
            pygame.draw.circle(play, (255, 220, 60), c, int(pd["r"] * S) + 3, 2)
            for dy in (-7, 0, 7):
                pygame.draw.lines(play, (255, 220, 60), False, [(c[0] - 5, c[1] + dy + 3), (c[0], c[1] + dy - 2), (c[0] + 5, c[1] + dy + 3)], 2)
        # tyre stacks
        for x, y in ((60, 860), (524, 860), (60, 880), (524, 880)):
            pygame.draw.circle(play, (10, 10, 10), (int(tx(x)), int(ty(y))), 6)
            pygame.draw.circle(play, (120, 40, 30), (int(tx(x)), int(ty(y))), 6, 1)

    @staticmethod
    def _in_poly(pts, x, y):
        c = False
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c

    # ---- marquee art -----------------------------------------------------
    def marquee_starlight(self, surf, table, r):
        rnd = random.Random(2)
        for _ in range(40):
            surf.set_at((rnd.randrange(r.x + 4, r.right - 4), rnd.randrange(r.y + 4, r.bottom - 4)), (200, 210, 255))
        c = (r.centerx, r.centery + 8)
        pygame.draw.circle(surf, (70, 40, 130), c, 26)
        pygame.draw.ellipse(surf, (255, 90, 200), pygame.Rect(c[0] - 46, c[1] - 9, 92, 18), 2)
        pygame.draw.polygon(surf, (255, 230, 90), [(r.x + 40, r.bottom - 40), (r.x + 80, r.bottom - 60), (r.x + 52, r.bottom - 30)])

    def marquee_haunted(self, surf, table, r):
        pygame.draw.circle(surf, (70, 60, 100), (r.centerx + 70, r.centery + 6), 22)
        for x in (r.x + 40, r.x + 90, r.x + 140):
            pygame.draw.rect(surf, (30, 14, 44), (x, r.y + 56, 22, 40))
            pygame.draw.rect(surf, (255, 150, 40), (x + 6, r.y + 66, 10, 14))
        pygame.draw.polygon(surf, (24, 8, 32), [(r.x + 30, r.y + 56), (r.x + 80, r.y + 36), (r.x + 170, r.y + 56)])

    def marquee_turbo(self, surf, table, r):
        for i in range(8):
            for j in range(2):
                if (i + j) % 2 == 0:
                    pygame.draw.rect(surf, (230, 230, 230), (r.x + 12 + i * 10, r.y + 50 + j * 10, 10, 10))
        pygame.draw.polygon(surf, (255, 70, 50), [(r.x + 140, r.y + 90), (r.x + 220, r.y + 90), (r.x + 240, r.y + 74),
                                                  (r.x + 200, r.y + 62), (r.x + 160, r.y + 62)])
        pygame.draw.circle(surf, (20, 20, 20), (r.x + 164, r.y + 92), 8)
        pygame.draw.circle(surf, (20, 20, 20), (r.x + 220, r.y + 92), 8)

    # ---- dynamic -----------------------------------------------------------
    def draw_table(self, canvas, game, shake=(0, 0)):
        table = game.table
        pal = table.pal
        key = table.key
        if key not in self.static:
            self.static[key] = self.build_static(table)
        canvas.blit(self.static[key], (0, 0))
        ox, oy = shake
        t = game.time
        f = self.fonts
        if not game.stadium and not game.island and not game.kraken:
            self.draw_feature(canvas, game)
        # lights
        for L in table.lights:
            state = game.lights.get(L["key"], 0)
            col = lane_color(pal, L["color"])
            c = (int(tx(L["x"]) + ox), int(ty(L["y"]) + oy))
            r = max(3, int(L["r"] * S * 1.5))
            on = state == 1 or (state == 2 and int(t * 4) % 2 == 0)
            if on:
                pygame.draw.circle(canvas, shade(col, 0.35), c, r + 3)
                pygame.draw.circle(canvas, col, c, r)
                pygame.draw.circle(canvas, (255, 255, 255), (c[0] - 1, c[1] - 1), 1)
            else:
                pygame.draw.circle(canvas, shade(col, 0.25), c, r, 1)
        # rollover lane arrows
        # drop targets and stand-up targets
        for s in table.drops:
            a, b = (tx(s.a[0]) + ox, ty(s.a[1]) + oy), (tx(s.b[0]) + ox, ty(s.b[1]) + oy)
            if s.active:
                pygame.draw.line(canvas, shade(pal["accent2"], 0.4), a, b, 7)
                pygame.draw.line(canvas, pal["accent2"] if s.flash <= 0 else WHITE, a, b, 4)
            else:
                m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                pygame.draw.circle(canvas, shade(pal["accent2"], 0.3), (int(m[0]), int(m[1])), 2)
        for s in table.targets:
            a, b = (tx(s.a[0]) + ox, ty(s.a[1]) + oy), (tx(s.b[0]) + ox, ty(s.b[1]) + oy)
            lit = s.flash > 0 or game.target_lit.get(id(s))
            pygame.draw.line(canvas, shade(pal["accent"], 0.4), a, b, 7)
            pygame.draw.line(canvas, WHITE if s.flash > 0 else (pal["accent2"] if lit else pal["accent"]), a, b, 4)
        # slingshots
        for s in table.world.segs:
            if s.kind == "sling":
                a, b = (tx(s.a[0]) + ox, ty(s.a[1]) + oy), (tx(s.b[0]) + ox, ty(s.b[1]) + oy)
                col = WHITE if s.flash > 0 else pal["accent2"]
                pygame.draw.line(canvas, shade(pal["accent2"], 0.4), a, b, 7)
                pygame.draw.line(canvas, col, a, b, 4)
        # spinners
        for sp in table.spinners:
            a, b = sp["a"], sp["b"]
            mxp, myp = (tx((a[0] + b[0]) / 2) + ox, ty((a[1] + b[1]) / 2) + oy)
            half = math.dist(a, b) / 2 * S
            k = abs(math.cos(game.spin_angle.get(sp["tag"], 0.0)))
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            ex, ey = math.cos(ang) * half, math.sin(ang) * half
            pygame.draw.line(canvas, pal["wall"], (mxp - ex, myp - ey), (mxp + ex, myp + ey), 1)
            nx, ny = -math.sin(ang) * half * 0.5 * (1 - k * 0.7), math.cos(ang) * half * 0.5 * (1 - k * 0.7)
            pygame.draw.line(canvas, pal["accent2"], (mxp - ex + nx, myp - ey + ny), (mxp + ex - nx, myp + ey - ny), 3)
        # saucers
        for sc in table.saucers:
            c = (int(tx(sc["x"]) + ox), int(ty(sc["y"]) + oy))
            lit = game.lights.get(sc["light"], 0)
            on = lit == 1 or (lit == 2 and int(t * 5) % 2 == 0)
            pygame.draw.circle(canvas, pal["accent2"] if on else shade(pal["wall"], 0.8), c, int(21 * S) + 2, 2)
        if game.kraken:
            self.draw_kraken(canvas,game)
        elif game.island:
            self.draw_island(canvas,game)
        elif game.stadium:
            self.draw_stadium(canvas,game)
        else:
            self.draw_mechanism(canvas, game)
        # bumpers
        for p in table.bumpers:
            c = (int(tx(p.x) + ox), int(ty(p.y) + oy))
            r = int(p.r * S)
            hot = p.flash > 0
            col = pal["accent"]
            pygame.draw.circle(canvas, shade(col, 0.35), c, r + 3)
            pygame.draw.circle(canvas, WHITE if hot else col, c, r)
            pygame.draw.circle(canvas, shade(col, 0.5), c, max(2, r - 4), 2)
            pygame.draw.circle(canvas, WHITE if hot else pal["accent2"], c, max(2, r // 2))
            if hot:
                pygame.draw.circle(canvas, pal["accent2"], c, r + 6, 1)
        # plunger
        pull = game.plunger_pull * 30
        px = int(tx(LANE_X) + ox)
        top = int(ty(LANE_FLOOR + pull) + oy)
        pygame.draw.rect(canvas, (150, 150, 160), (px - 5, top, 10, 3))
        for k in range(6):
            y = top + 4 + k * 3
            pygame.draw.line(canvas, (110, 110, 120), (px - 5, y), (px + 5, y + 1), 1)
        # flippers
        for fl in table.flippers:
            self.draw_flipper(canvas, fl, pal, (ox, oy))
        # balls
        for b in game.balls:
            if b.state not in ('waiting','pitch','swallowed') and not ((game.island or game.kraken) and b.state=='saucer'):
                self.draw_ball(canvas, b, (ox, oy))
        # sparks and popups
        for p in game.sparks:
            c = (int(tx(p[0]) + ox), int(ty(p[1]) + oy))
            canvas.set_at(c, p[5]) if 0 <= c[0] < CW and 0 <= c[1] < CH else None
            pygame.draw.circle(canvas, p[5], c, 1)
        for pop in game.popups:
            f.text(canvas, pop[3], 8, pop[4], (int(tx(pop[0]) + ox), int(ty(pop[1] - (0.9 - pop[2]) * 40) + oy)), "tc")

    def draw_mechanism(self, c, g):
        draw = pygame.draw
        p = g.table.pal
        x,y = int(tx(292)),int(ty(615))
        t = g.time
        opened = g.open_until > t
        if g.table.key == "starlight":
            # Three independently breakable shield sectors around the core.
            for i in range(3):
                start = t*1.5+i*math.tau/3
                color = p["wall"] if i < g.armor else (57,35,85)
                if g.hit_after>t and i<g.armor:
                    color = WHITE
                draw.arc(c,color,(x-20,y-20,40,40),start,start+1.88,4)
            pulse = int(2*math.sin(t*10))
            draw.circle(c,(255,65,25) if opened else p["accent"],(x,y),11+pulse)
            draw.circle(c,WHITE if opened else p["accent2"],(x,y),6+pulse)
            if opened:
                for i in range(8):
                    a = math.pi*i/4
                    r = 25 + pulse
                    draw.line(c,WHITE,(x+r*math.cos(a),y+r*math.sin(a)),
                              (x+17*math.cos(a),y+17*math.sin(a)),2)
        elif g.table.key == "haunted":
            y = int(ty(600))
            # Brass arch, paneled sliding doors and two lit handles.
            draw.arc(c,(215,160,72),(x-25,y-30,50,39),0,math.pi,3)
            offset = int(24*min(1,(15-g.open_until+t)*4)) if opened else 0
            for side in (-1,1):
                draw.rect(c,(194,124,52),(x+side*25-2,y-12,4,34))
                a = x + side*offset - (23 if side<0 else 0)
                draw.rect(c,(68,28,49),(a,y-15,23,36))
                draw.rect(c,(243,174,77),(a,y-15,23,36),2)
                for dy in (-11,6):
                    draw.rect(c,(147,78,64),(a+5,y+dy,13,11),1)
                draw.circle(c,WHITE,(a+(18 if side<0 else 5),y+3),2)
            if not opened:
                self.fonts.text(c,"13",8,p["accent"],(x,y-21),"mc")
        else:
            x,y = int(tx(292)),int(ty(680))
            for i in range(4):
                h = y-i*13
                color = WHITE if int(t*7)%4==i else p["accent2"]
                draw.lines(c,color,False,[(x-6,h+4),(x,h-2),(x+6,h+4)],3)

    def draw_feature(self, canvas, g):
        p = g.table.pal
        x, y = int(tx(292)), int(ty(815))
        ink, gold = p["accent"], p["accent2"]
        draw = pygame.draw
        phase = g.time * 5
        hot = g.lock_lit or g.multiball
        col = WHITE if hot and math.sin(phase) > 0 else gold
        # Mark relevant switches, leaving their collision faces visible.
        table = g.table
        event = ("drop" if g.multiball and not g.super_lit and not g.wizard
                 else g.mission["event"] if g.mission and not g.multiball
                 else g.lock_event if not hot else None)
        marks = []
        if event == "bumper":
            marks = [(b.x, b.y+48) for b in table.bumpers]
        elif event in ("drop", "target", "sling"):
            for seg in table.world.segs:
                if seg.kind == event and seg.active:
                    mx = (seg.a[0]+seg.b[0])/2
                    my = (seg.a[1]+seg.b[1])/2
                    if abs(seg.a[0]-seg.b[0]) > 30 and event == "drop":
                        marks.append((mx,my+22))
                    else:
                        marks.append((mx+(22 if mx<292 else -22),my))
        elif event in ("pad", "lap"):
            marks = [(a["x"],a["y"]+41) for a in table.pads]
        elif event == "lanes":
            marks = [(a["x"],170) for a in table.rollovers
                     if a["light"] and not g.lights.get(a["light"])]
        elif event == "spin":
            marks = [((a["a"][0]+a["b"][0])/2,(a["a"][1]+a["b"][1])/2+24)
                     for a in table.spinners]
        for mx, my in marks:
            u, v = int(tx(mx)), int(ty(my))
            draw.polygon(canvas, gold if math.sin(phase)>0 else WHITE,
                         [(u,v-4),(u+4,v),(u,v+4),(u-4,v)])
        # Animated inserts sit beneath the ball, above the flipper gap.
        if g.table.key == "starlight":
            for i in range(3):
                a = phase / 2 + i * math.tau / 3
                draw.arc(canvas, ink, (x-21,y-21,42,42), a, a+1.6, 3)
            draw.circle(canvas, col, (x,y), 8 + int(3*math.sin(phase)))
            draw.circle(canvas, WHITE, (x-2,y-2), 3)
        elif g.table.key == "haunted":
            h = y + int(3*math.sin(phase))
            draw.circle(canvas, ink, (x,h-4), 14)
            draw.polygon(canvas, ink, [(x-14,h-4),(x+14,h-4),(x+14,h+14),
                (x+7,h+8),(x,h+14),(x-7,h+8),(x-14,h+14)])
            for dx in (-6,6):
                draw.circle(canvas, BLACK, (x+dx,h-5), 4)
                draw.circle(canvas, col, (x+dx+int(2*math.sin(phase)),h-5), 2)
            draw.ellipse(canvas, BLACK, (x-3,h,6,7))
        else:
            for i in range(3):
                h = y + 10 - i*10
                draw.lines(canvas, col if i == int(phase)%3 else ink, False,
                           [(x-16,h+5),(x,h-3),(x+16,h+5)], 4)
        for side in (-1,1):
            for i in range(g.lock_goal):
                c = (x+side*(30+i*8),y)
                draw.circle(canvas, col if hot or i < g.charge_hits else shade(ink,.4), c, 3)
        sc = g.table.saucers[0]
        cx, cy = int(tx(sc["x"])), int(ty(sc["y"]))
        label = "MODE"
        if g.multiball:
            label = "SUPER" if g.super_lit or g.wizard else "JACK"
        elif g.pending_mb or all(g.mdone):
            label = "MULTI"
        elif g.lock_lit:
            label = "LOCK"
        elif g.mission:
            label = ""
        if label:
            self.fonts.text(canvas, label, 8, col, (cx,cy+16), "mc")
            for i in range(3):
                a = phase+i*math.tau/3
                draw.arc(canvas,col,(cx-14,cy-14,28,28),a,a+1,2)

    def draw_flipper(self, canvas, fl, pal, off):
        ox, oy = off
        dx, dy = fl.direction()
        x0, y0 = tx(fl.x) + ox, ty(fl.y) + oy
        x1, y1 = x0 + dx * fl.length * S, y0 + dy * fl.length * S
        r0, r1 = fl.r0 * S, fl.r1 * S
        nx, ny = -dy, dx
        pts = [(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1), (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)]
        base = (235, 235, 245) if fl.pressed else (200, 200, 215)
        pygame.draw.polygon(canvas, shade(pal["accent"], 0.7), [(p[0] + 1, p[1] + 1) for p in pts])
        pygame.draw.circle(canvas, shade(pal["accent"], 0.7), (int(x0) + 1, int(y0) + 1), int(r0) + 1)
        pygame.draw.circle(canvas, shade(pal["accent"], 0.7), (int(x1) + 1, int(y1) + 1), int(r1) + 1)
        pygame.draw.polygon(canvas, base, pts)
        pygame.draw.circle(canvas, base, (int(x0), int(y0)), int(r0))
        pygame.draw.circle(canvas, base, (int(x1), int(y1)), int(r1))
        pygame.draw.circle(canvas, pal["accent"], (int(x0), int(y0)), max(2, int(r0) // 2))
        pygame.draw.line(canvas, WHITE, (x0 + nx * r0 * 0.4, y0 + ny * r0 * 0.4), (x1 + nx * r1 * 0.4, y1 + ny * r1 * 0.4), 1)

    def draw_ball(self, canvas, b, off):
        ox, oy = off
        if b.state == "dead":
            return
        c = (int(tx(b.x) + ox), int(ty(b.y) + oy))
        r = int(R_BALL * S)
        for i, (px, py) in enumerate(b.trail):
            k = (i + 1) / (len(b.trail) + 1)
            pygame.draw.circle(canvas, (int(40 + 60 * k),) * 3, (int(tx(px) + ox), int(ty(py) + oy)), max(1, int(r * k * 0.8)))
        pygame.draw.circle(canvas, (0, 0, 0), (c[0] + 2, c[1] + 2), r)
        pygame.draw.circle(canvas, (150, 155, 170), c, r)
        pygame.draw.circle(canvas, (205, 210, 225), (c[0] - 1, c[1] - 1), r - 2)
        a = b.angle
        pygame.draw.circle(canvas, (255, 255, 255), (int(c[0] - 2 + math.cos(a) * 1.5), int(c[1] - 2 + math.sin(a) * 1.5)), 2)
        pygame.draw.circle(canvas, (90, 95, 110), c, r, 1)


def wrap_text(s, width):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= width:
            cur = (cur + " " + w) if cur else w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_hud(r, canvas, game, hi_score, hints):
    """Side panels: DMD, objectives, score, ball info and button hints."""
    table = game.table
    pal = table.pal
    f = r.fonts
    r.draw_dmd(canvas, game.dmd_lines())
    # missions panel
    loop = f"ROUND {game.loop}"
    f.text(canvas, loop, 8, pal["text"], (304, 134), "tr")
    for i, (name, st, det) in enumerate(game.mission_rows()):
        y = 152 + i * 17
        if st == "done":
            col, mark = (110, 255, 150), "+"
        elif st == "active":
            col, mark = (255, 255, 255), ">"
            if int(game.time * 3) % 2 == 0:
                col = pal["accent2"]
        elif st == "next":
            col, mark = pal["accent2"], "*"
        else:
            col, mark = shade(pal["text"], 0.45), "-"
        f.text(canvas, mark, 8, col, (24, y))
        f.text(canvas, name, 8, col, (40, y))
        if det:
            f.text(canvas, det, 8, col, (304, y), "tr")
    head, frac = game.objective_text()
    lit = game.wizard or game.multiball
    hcol = (255, 255, 255) if (lit and int(game.time * 4) % 2 == 0) else pal["accent2"]
    f.text(canvas, head[:34], 8, hcol, (22, 244))
    pygame.draw.rect(canvas, (30, 30, 44), (22, 262, 282, 8))
    if frac is not None:
        pygame.draw.rect(canvas, pal["accent"] if not game.wizard else (255, 80, 80), (22, 262, int(282 * max(0.0, min(1.0, frac))), 8))
    pygame.draw.rect(canvas, shade(pal["text"], 0.5), (22, 262, 282, 8), 1)
    if game.kraken:
        status = f"CANNON  ABC     KRAKENS SUNK  {game.kraken.wins}"
    elif game.island:
        status = "FENCE LIVE" if table.cave_gate.active else "RAMP OPEN"
        status += f"   FEEDS {game.island.feeds}   TAGS {game.island.tags}"
    elif game.stadium:
        status = "WORLD CHAMPIONSHIP" if game.stadium.final else (
            "GRAND SLAM MULTIBALL  2X" if game.multiball else "LOAD BASES FOR GRAND SLAM MULTI")
    elif game.multiball:
        hint = "SUPER LIT" if game.super_lit or game.wizard else "CLEAR DROPS FOR SUPER"
        status = f"{len(game.balls)} BALLS  {hint}"
    else:
        hint = "LOCK LIT" if game.lock_lit else f"{game.lock_hint} {game.charge_hits}/{game.lock_goal}"
        status = f"{game.feature}  {hint}  LOCK {len(game.locked)}/2"
    f.text(canvas, status, 8, pal["accent2"], (22, 280))
    # score and rules
    f.text(canvas, "SCORE", 8, pal["accent"], (22, 306))
    f.text(canvas, fmt_score(game.score), 16, WHITE, (22, 320))
    y = 352
    f.text(canvas, "HOW TO PLAY", 8, pal["accent"], (22, y))
    y += 16
    for line in table.rules_text:
        for k, part in enumerate(wrap_text(line, 36)):
            f.text(canvas, part, 8, shade(pal["text"], 0.85), (22 + (0 if k == 0 else 8), y))
            y += 12
        y += 4
    # right side
    x0 = 650
    f.text(canvas, "BALL", 8, pal["accent"], (x0, 176))
    f.text(canvas, f"{game.ball_no} / {game.balls_total}", 16, WHITE, (x0, 190))
    f.text(canvas, "BONUS", 8, pal["accent"], (x0 + 150, 176))
    f.text(canvas, f"X{game.mult}", 16, WHITE, (x0 + 150, 190))
    f.text(canvas, "HIGH SCORE", 8, pal["accent"], (x0, 224))
    f.text(canvas, fmt_score(max(hi_score, game.score)), 16, pal["accent2"], (x0, 238))
    f.text(canvas, game.feature_hint(), 8, pal["accent2"], (650, 374))
    # status chips
    chips = []
    if game.save_left > 0:
        chips.append(("BALL SAVE", pal["accent2"]))
    if game.mode:
        chips.append((game.mode["name"] + " X%d" % game.mode["mult"], pal["accent"]))
    if game.multiball:
        chips.append(("MULTIBALL", (120, 255, 160)))
    for i, (txt, col) in enumerate(chips[:3]):
        yy = 280 + i * 22
        if int(game.time * 3) % 2 == 0 or i:
            pygame.draw.rect(canvas, shade(col, 0.35), (x0 - 4, yy - 4, 300, 18))
        f.text(canvas, txt, 8, col, (x0, yy))
    # tilt bar
    f.text(canvas, "TILT", 8, pal["text"], (x0, 350))
    pygame.draw.rect(canvas, (30, 30, 40), (x0 + 50, 350, 150, 8))
    k = min(1.0, game.tilt_meter / 3.2)
    pygame.draw.rect(canvas, (255, 60, 60) if k > 0.6 else (255, 200, 60), (x0 + 50, 350, int(150 * k), 8))
    # button hints
    y = 400
    for h in hints:
        f.text(canvas, h, 8, shade(pal["text"], 0.8), (x0, y))
        y += 14


def fmt_score(n):
    return f"{int(n):,}"
