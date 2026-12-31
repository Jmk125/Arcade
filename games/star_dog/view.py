"""Flat-shaded 3D drawn with plain polygons."""
from itertools import chain
from functools import lru_cache
import math
import random

import pygame
import flight_art
import depth as zbuffer

W, H = 480, 270
FOCAL = 300.0
NEAR = 8.0
FAR = 560
ARENA_FAR = 1010
HAZE = (112, 96, 156)
LIGHT = (-0.45, 0.72, -0.53)


def mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return (int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k), int(a[2] + (b[2] - a[2]) * k))


# ---- models: a list of (points, colour), already facing outward ---------------------------------
def solid(points, faces, colour):
    """A convex solid.  Faces are index tuples; each is wound so its normal points away from the middle."""
    mid = [sum(p[i] for p in points) / len(points) for i in range(3)]
    out = []
    for face in faces:
        pts = [points[i] for i in face]
        n = normal(pts)
        centre = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
        if sum(n[i] * (centre[i] - mid[i]) for i in range(3)) < 0:
            pts.reverse()
        out.append((pts, colour, False))
    return out


def normal(pts):
    a, b, c = pts[0], pts[1], pts[2]
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    size = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
    return (n[0] / size, n[1] / size, n[2] / size)


def box(cx, cy, cz, sx, sy, sz, colour):
    p = [(cx + dx * sx / 2, cy + dy * sy / 2, cz + dz * sz / 2) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    faces = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    return solid(p, faces, colour)


def gem(cx, cy, cz, rx, ry, rz, colour, sides=6):
    """A faceted blob: a ring round the middle and a point at the top and bottom."""
    ring = [(cx + rx * math.cos(i * math.tau / sides), cy, cz + rz * math.sin(i * math.tau / sides))
            for i in range(sides)]
    pts = ring + [(cx, cy + ry, cz), (cx, cy - ry, cz)]
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [(i, j, sides), (i, j, sides + 1)]
    return solid(pts, faces, colour)


def flat(points, colour):
    """A thin panel seen from both sides."""
    return [(list(points), colour, True)]


def ship(body, trim):
    """A Star Dog fighter, nose pointing forward."""
    nose, tail = (0, 0, 7.0), [(-1.5, 0.2, -3.5), (1.5, 0.2, -3.5), (0, 2.0, -3.2), (0, -1.2, -3.2)]
    m = solid([nose] + tail, [(0, 1, 3), (0, 3, 2), (0, 2, 4), (0, 4, 1), (1, 3, 2, 4)], body)
    for s in (-1, 1):
        # thick wings that droop to the tips, so they show from behind
        wing = [(s * 1.0, 0.7, 1.8), (s * 1.0, 0.7, -3.2), (s * 1.0, -0.6, -3.2), (s * 7.6, -1.3, -3.8),
                (s * 7.6, -1.9, -3.8)]
        m += solid(wing, [(0, 1, 3), (1, 2, 4, 3), (2, 0, 4), (0, 3, 4), (0, 1, 2)], body)
        m += flat([(s * 5.0, -0.8, -2.6), (s * 7.6, -1.3, -3.8), (s * 8.0, 2.6, -4.6), (s * 6.8, 2.6, -4.2)], trim)
        m += box(s * 2.4, -0.1, -2.8, 1.6, 1.6, 3.0, (104, 110, 138))
    m += gem(0, 1.4, 0.4, 0.95, 1.1, 2.0, (90, 196, 255), 6)
    m += flat([(-1.12,.82,-3.55),(-.65,2.15,-1.5),(.65,2.15,-1.5),(1.12,.82,-3.55)],(22,53,97))
    m += flat([(-.91,1,-3.65),(-.55,2.05,-1.8),(.55,2.05,-1.8),(.91,1,-3.65)],(70,202,246))
    for sign in (-1,1):
        def panel(col,*points):
            return flat([(sign*a,b,c) for a,b,c in points],col)
        m += panel((46,57,92),(3,.5,-3.5),(7.7,-1.3,-4),(7.7,-2,-4),(3,-.8,-3.6))
        m += panel(trim,(4,.1,-3.8),(5.8,-.67,-4),(5,-1.2,-4),(3.5,-.8,-3.9))
        m += panel(body,(6.6,1.25,-4.7),(8,2.6,-4.7),(7.8,1.45,-4.7),(6.4,.55,-4.7))
        m += box(sign*7.53,2.55,-4.55,.78,.2,.36,(97,252,255))
        m += box(sign*2.4,-.1,-4.28,1.98,1.95,.45,(38,49,83))
        m += box(sign*2.4,.92,-2.7,1.8,.27,3.4,trim)
        m += panel(body,(1.55,.6,-2.5),(2.6,3.25,-4.4),(3,3.25,-4.4),(2.95,.45,-3.8))
        m += panel(trim,(2.35,2.55,-4.4),(3,3.25,-4.6),(2.98,2.39,-4.6),(2.19,2.03,-4.4))
    m += box(0,.28,-3.84,2.5,.63,.45,(40,49,72))
    m += box(0,.32,-4.12,1.55,.22,.16,(255,107,55))
    return m


FUR, FUR_DARK, BELLY, STEEL = (170, 100, 52), (132, 74, 40), (226, 190, 140), (120, 122, 140)


def squirrel_ship():
    m = gem(0, 0, 0, 3.4, 2.6, 4.0, FUR)
    m += gem(0, 2.4, -2.6, 2.0, 2.2, 2.0, FUR_DARK)
    for s in (-1, 1):
        m += flat([(s * 2.8, 0, 1), (s * 8.0, 2.6, -1), (s * 3.0, -0.4, -2.6)], STEEL)
        m += box(s * 1.2, 0.8, -3.6, 1.0, 1.0, 0.6, (255, 90, 70))
        m += flat([(s*2,1,-3),(s*8,2.6,-1),(s*6,-1,-3),(s*3,-2,-3)],(148,38,61))
        m += flat([(s*3,1,-3.2),(s*7.5,2.3,-1.5),(s*4,.1,-3.3)],(255,163,42))
        m += box(s*5,-.2,-2.9,1.2,1.1,3,(52,43,75))
        m += box(s*5,-.2,-4.6,.94,.85,.5,(255,83,65))
        m += flat([(s*.6,3,-3),(s*3,5.1,-3),(s*2,2,-3)],FUR)
    m += box(0, 0.2, -4.0, 2.2, 1.2, 0.8, (255, 214, 90))
    return m


def acorn(r=1.6):
    m = gem(0, -r * 0.3, 0, r, r * 1.2, r, (196, 128, 56))
    m += gem(0, r * 0.55, 0, r * 1.2, r * 0.6, r * 1.2, (112, 72, 40))
    m += box(0, r * 1.3, 0, r * 0.3, r * 0.6, r * 0.3, (90, 58, 32))
    return m


def mine():
    m = acorn(3.2) + ring((255,60,44),4.2,.65,10)
    for i in range(6):
        a = i * math.tau / 6
        m += flat([(math.cos(a) * 3, -1, math.sin(a) * 3), (math.cos(a) * 6.4, 0, math.sin(a) * 6.4),
                   (math.cos(a) * 3, 1, math.sin(a) * 3)], (255, 90, 70))
    return m


def tree(tall):
    m = box(0, tall * 0.4, 0, 5.0, tall * 0.8, 5.0, (112, 80, 66))
    for i, (w, y) in enumerate(((13, tall * 0.68), (11, tall * 0.84), (7.5, tall * 0.98))):
        m += gem(0,y,0,w*.82,7,w*.82,(36+i*19,104+i*31,92+i*7),7)
    for sign in (-1,1):
        m += gem(sign*5,tall*.72,-4,4,6,4,(58,151,102),5)
    return m


def arch():
    stone = (150, 140, 170)
    m = box(-20.5, 17, 0, 9, 34, 6, stone) + box(20.5, 17, 0, 9, 34, 6, stone)
    m += box(0, 35, 0, 52, 8, 6, (172, 160, 190))
    for x in (-20.5, 20.5):
        m += gem(x, 44, 0, 4, 6, 4, FUR, 6)
        m += box(x,17,-3.2,5,29,1,(47,53,89))
        m += box(x,17,-3.9,1,24,.5,(73,241,255))
        for h in (4,27,32):
            m += box(x,h,-4,8,1.8,1,(247,146,70))
    m += box(0,35,-3.5,28,5,1,(46,39,78))
    for x in range(-10,11,5):
        m += flat([(x-2,37,-4.2),(x+2,37,-4.2),(x,33,-4.2)],(87,243,255))
    return m


def turret():
    m = gem(0, -1, 0, 7, 5, 7, STEEL, 8)
    m += gem(0, 4, 0, 3.6, 3.6, 3.6, FUR)
    for side in (-1,1):
        m += box(side*4,1,-3,3,4,3,(67,58,91))
        m += box(side*4,2,-4.7,2,.8,.5,(255,89,41))
    m += box(0,4,-7,2,2,.7,(255,150,53))
    m += box(0, 4, -4, 1.4, 1.4, 6, (70, 70, 86))
    return m


def ring(colour, r=9.0, width=2.0, sides=14):
    m = []
    for i in range(sides):
        a, b = i * math.tau / sides, (i + 1) * math.tau / sides
        m += flat([(math.cos(a) * r, math.sin(a) * r, 0), (math.cos(b) * r, math.sin(b) * r, 0),
                   (math.cos(b) * (r - width), math.sin(b) * (r - width), 0),
                   (math.cos(a) * (r - width), math.sin(a) * (r - width), 0)], mix(colour, (255, 255, 255), (i % 2) * 0.5))
    return m


def collar():
    m=ring((255,67,171),9,2.1,24)
    for j in range(12):
        a=math.tau*j/12
        m+=box(8*math.cos(a),8*math.sin(a),-.4,.8,.8,.6,(255,206,224))
    m+=box(0,-8,-.6,4,2,1,(255,189,45))
    m+=gem(0,-10,-.7,1.8,2,.8,(255,209,59))
    return m


def poop():
    m=[]
    for i,(x,y,r) in enumerate([(0,-2,5),(-.3,.25,3.9),(.45,2.3,2.7),(-.4,4,1.5)]):
        m+=gem(x,y,0,r,2.1,r,(153+i*17,77+i*10,37+i*6),9)
    for x in (-1.45,1.45):
        m+=box(x,.2,-3.8,1.4,1.8,.6,(255,248,219))
        m+=box(x,.1,-4.2,.65,1,.4,(32,17,29))
    return m


def bone():
    white = (246, 240, 214)
    m = box(0, 0, 0, 7, 2.0, 2.0, white)
    for x in (-3.8, 3.8):
        for y in (-1.5, 1.5):
            m += gem(x, y, 0, 1.9, 1.9, 1.9, white, 5)
    return m


def bomb_item():
    return gem(0, 0, 0, 3.4, 3.4, 3.4, (86, 180, 255), 8) + ring((255, 230, 120), 6.0, 1.0, 10)


def boss_head():
    m = gem(0, 0, 0, 14, 13, 9, FUR, 10)
    m += gem(0, -4, -7, 8, 6, 4, BELLY, 8)
    for s in (-1, 1):
        m += solid([(s * 5, 9, -1), (s * 13, 8, -1), (s * 9, 8, 4), (s * 11, 20, 0)],
                   [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], FUR_DARK)
        m += flat([(s*7,9,-2),(s*11,17,-2),(s*11,10,-2)],(247,143,92))
        m += gem(s*5.5,3,-8.5,4.8,4.4,2,(43,28,53),8)
        m += flat([(s*.9,4,-11),(s*11,9,-10.9),(s*9,5,-11),(s*2,2,-11)],(86,42,56))
        m += box(s*5.5,3,-10.75,1,3,.4,(255,220,88))
        m += box(s*12,-1,-6,5,9,6,(63,60,94))
        m += box(s*12,0,-9.2,3,1,.5,(255,102,38))
        m += gem(s * 5.5, 3, -9, 3.0, 3.2, 1.6, (255, 74, 60), 8)
        m += box(s * 1.6, -8.5, -10.5, 2.6, 4.2, 0.8, (250, 250, 236))
    m += gem(0, -2.2, -11, 1.8, 1.5, 1.4, (60, 34, 30), 6)
    m += gem(12, 8, 12, 8, 18, 6, FUR_DARK, 8)          # the tail
    return m


def boss_paw():
    m = gem(0, 0, 0, 8, 7, 6, STEEL, 8)
    m += gem(0, 0, -6, 4.2, 4.2, 3, (255, 214, 90), 8)
    for s in (-1, 0, 1):
        m += box(s*4.4,8,-3.2,2.6,1.6,2.6,(251,165,49))
        m += box(s*4.4,4.4,-4.5,2.5,1.2,1,(55,56,92))
        m += box(s * 4.4, 6.2, -3, 2.4, 5.0, 2.4, FUR)
    return m


@lru_cache(2)
def _overscan(w,h):
    return pygame.Surface((w+28,h+46))


def _margins(w,h,degrees):
    angle=math.radians(abs(degrees))
    cs,sn=math.cos(angle),math.sin(angle)
    return (math.ceil((w*cs+h*sn-w)*.5),math.ceil((h*cs+w*sn-h)*.5))


def tilt_scene(surface,degrees):
    """Roll the playfield before drawing fixed instruments."""
    if abs(degrees)<.06:return
    w,h=surface.get_size()
    padded=_overscan(w,h)
    padded.blit(surface,(14,23))
    # Extend the outer strips into the corners without zooming the aiming area.
    dx,dy=_margins(w,h,degrees)
    for x in (0,w-32):
        dest=14-dx if x==0 else x+14
        pg_size=(32+dx,h)
        pygame.transform.scale(surface.subsurface((x,0,32,h)),pg_size,
                               padded.subsurface((dest,23,*pg_size)))
    for y in (0,h-36):
        dest=23-dy if y==0 else y+23
        strip=padded.subsurface((0,23+y,w+28,36)).copy()
        pg_size=(w+28,36+dy)
        pygame.transform.scale(strip,pg_size,padded.subsurface((0,dest,*pg_size)))
    tilted=pygame.transform.rotate(padded,degrees)
    surface.blit(tilted,tilted.get_rect(center=(w//2,h//2)))


def tilt_point(point,degrees,h=H):
    if not point or abs(degrees)<.06:return point
    x,y,k=point
    a=math.radians(degrees)
    cs,sn=math.cos(a),math.sin(a)
    u,v=x-W/2,y-h/2
    dx,dy=_margins(W,h,degrees)
    u+=math.copysign(max(0,abs(u)-W/2+32)*dx/32,u)
    v+=math.copysign(max(0,abs(v)-h/2+36)*dy/36,v)
    return W/2+u*cs+v*sn,h/2+v*cs-u*sn,k


class Camera:
    bend=None
    def __init__(self):
        self.x, self.y, self.z, self.shake = 0.0, 24.0, -34.0, 0.0

    def project(self, x, y, z):
        d = z - self.z
        if d < NEAR:
            return None
        k = FOCAL / d
        if self.bend:x+=self.bend(z)
        return (W / 2 + (x - self.x) * k, H / 2 - (y - self.y) * k, k)


def begin_scene(cam):
    """One depth order per viewport, including separate parts of long models."""
    cam.faces=[]


def effect(cam,depth,paint):
    if getattr(cam,"faces",None) is None:
        paint()
    else:
        cam.faces.append((depth,None,paint))


def paint_faces(surf,faces):
    faces.sort(key=lambda face:-face[0])
    if not faces:return
    if (zbuffer.raster and surf.get_bytesize()==4 and
            surf.get_masks()[:3]==(0xff0000,0xff00,0xff) and surf.get_clip()==surf.get_rect()):
        return zbuffer.paint(surf,faces)
    for _,screen,colour in faces:
        if screen is None:
            colour()
        else:
            pygame.draw.polygon(surf,colour,[p[:2] for p in screen])


def end_scene(surf,cam):
    faces,cam.faces=cam.faces,None
    paint_faces(surf,faces)


def split_depth(points,plane):
    """Split a convex camera-space face, preserving winding on both sides."""
    near,far=[],[]
    a=points[-1]
    for b in points:
        if (a[2]<plane)!=(b[2]<plane):
            t=(plane-a[2])/(b[2]-a[2])
            hit=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,plane)
            near.append(hit)
            far.append(hit)
        (near if b[2]<plane else far).append(b)
        a=b
    return near,far


def submit(faces,points,col,focal,half,shared):
    lo=min(v[2] for v in points)
    hi=max(v[2] for v in points)
    if hi<=4:return
    if lo<4:
        points=split_depth(points,4)[1]
        lo=4
    # Long decks, tunnel walls and wings can straddle several other models.
    # Keep distant pieces coarse and split in depth only where it matters.
    while len(points)>=3:
        cut=lo+max(8,lo*.17)
        if shared and not zbuffer.raster and hi>cut*1.03:
            piece,points=split_depth(points,cut)
        else:
            piece,points=points,()
        lo=cut
        if len(piece)<3:continue
        screen=[]
        depth=0
        for u,v,d in piece:
            k=focal/d
            screen.append((240+u*k,half-v*k,1/d))
            depth+=d
        if (all(x<0 for x,y,_ in screen) or all(x>=480 for x,y,_ in screen)
                or all(y<0 for x,y,_ in screen) or all(y>=half*2 for x,y,_ in screen)):
            continue
        faces.append((depth/len(screen),screen,col))


_bounds={}
def radius(model):
    if hasattr(model,"radius"):return model.radius
    key=id(model)
    cached=_bounds.get(key)
    if cached and cached[0] is model:return cached[1]
    r=math.sqrt(max((x*x+y*y+z*z for pts,_,_ in model for x,y,z in pts),default=0))
    if len(_bounds)>=256:_bounds.clear()
    _bounds[key]=(model,r)
    return r


def draw_model(surf, cam, model, x, y, z, yaw=0.0, roll=0.0, pitch=0.0, tint=None, scale=1.0):
    local=getattr(cam,"local",None)
    d = local(x,y,z)[2] if local else z-cam.z
    shared=getattr(cam,"faces",None) is not None
    near=-100 if shared else NEAR
    if local:
        near=4-radius(model)*abs(scale)
    if d < near or d > (ARENA_FAR if local else FAR):
        return
    if not local and cam.bend:x+=cam.bend(z)
    cr, sr = math.cos(roll), math.sin(roll)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    haze = max(0.0,(d-250)/(ARENA_FAR-250)) if local else max(0.0,(d-170)/(FAR-170))
    polys = cam.faces if shared else []
    focal,half=(cam.focal,cam.h/2) if local else (FOCAL,H/2)
    backing=() if zbuffer.raster else getattr(model,"backing",())
    for index,(pts, colour, double) in enumerate(chain(backing,model)):
        world = []
        for px, py, pz in pts:
            px, py, pz = px * scale, py * scale, pz * scale
            px, py = px * cr + py * sr, py * cr - px * sr
            py, pz = py * cp + pz * sp, pz * cp - py * sp
            px, pz = px * cy + pz * sy, pz * cy - px * sy
            world.append((px + x, py + y, pz + z))
        n = normal(world)
        facing = n[0] * (world[0][0] - cam.x) + n[1] * (world[0][1] - cam.y) + n[2] * (world[0][2] - cam.z)
        if facing >= 0:
            if not double:
                continue
            n = (-n[0], -n[1], -n[2])
        points=([local(*v) for v in world] if local else
                [(wx-cam.x,wy-cam.y,wz-cam.z) for wx,wy,wz in world])
        lit = 0.55 + 0.55 * max(0.0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2])
        shade = (min(255, int(colour[0] * lit)), min(255, int(colour[1] * lit)), min(255, int(colour[2] * lit)))
        if tint:
            shade = mix(shade, tint, 0.75)
        colour=mix(shade,HAZE,haze)
        if index<len(backing):
            layer=[]
            submit(layer,points,colour,focal,half,False)
            polys.extend((math.inf,screen,col) for _,screen,col in layer)
        else:
            submit(polys,points,colour,focal,half,shared)
    if not shared:
        paint_faces(surf,polys)


class Scenery:
    """Cached dusk panorama above a projected river valley."""

    def __init__(self):
        rng = random.Random(7)
        self.sky = pygame.Surface((W,H))
        flight_art.paint_sky(self.sky,mix)
        self.dots = [(rng.uniform(-260, 260), rng.uniform(0, FAR), rng.choice((0, 1, 2))) for _ in range(320)]

    def draw(self, surf, cam):
        surf.blit(self.sky, (0, 0))
        flight_art.terrain(surf,cam,mix,HAZE)
        for dx, dz, kind in self.dots:
            z = cam.z + (dz - cam.z) % FAR
            x = cam.x + (dx - cam.x + 260) % 520 - 260
            p = cam.project(x, 0.2, z)
            if p and p[2] > 0.9:
                size = max(1, int(p[2] * 0.7))
                colour = ((150, 226, 160), (240, 224, 120), (30, 84, 88))[kind]
                pygame.draw.rect(surf, colour, (int(p[0]), int(p[1]) - size // 2, size, size))
