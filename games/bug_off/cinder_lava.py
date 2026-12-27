"""Cinder Station's molten underfloor. All coordinates are anchored to the map."""
import math
import random
from functools import lru_cache

import pygame as pg

# Non-square pixels stretch the current horizontally.
W, H = 192, 160
SIZE = W * 4, H * 3
RAMP = ((27, 17, 31), (45, 21, 34), (75, 25, 32), (114, 27, 27),
        (167, 31, 19), (211, 43, 12), (242, 63, 8), (255, 89, 9),
        (255, 120, 12), (255, 154, 20), (255, 193, 40), (255, 224, 89),
        (255, 246, 173))


def _noise(rng, n):
    """Smooth periodic value noise, wrapping on both axes."""
    grid = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n)]

    def sample(x, y):
        x, y = x * n / W, y * n / H
        i, j = math.floor(x), math.floor(y)
        u, v = x - i, y - j
        u, v = u*u*(3-2*u), v*v*(3-2*v)
        a, b = grid[j % n], grid[(j+1) % n]
        i, k = i % n, (i+1) % n
        return (a[i]*(1-u) + a[k]*u)*(1-v) + (b[i]*(1-u) + b[k]*u)*v
    return sample


@lru_cache(maxsize=1)
def _field():
    # Encode local heat and pulse phase into one byte. No per-pixel Python
    # work in the frame loop, and both co-op views share the same texture.
    rng = random.Random(971)
    warp, mass, vein, grit = [_noise(rng, n) for n in (6, 12, 25, 58)]
    data = bytearray()
    for y in range(H):
        for x in range(W):
            a = warp(x, y)
            b = warp(x+77, y+40)
            fine = grit(x, y)
            u, v = x + 10*a + 1.3*fine, y + 9*b + fine
            rock = mass(u, v)
            split = vein(u, v)
            heat = 5.3 + 4.8*rock + 2*a + 1.5*split + fine
            # Narrow incandescent seams between cooling plates.
            heat += max(0, 1 - abs(rock + split*.36 + fine*.15)*6) * 5
            heat += rng.uniform(-.48, .48)
            level = max(0, min(15, round(heat + 1)))
            data.append(level*16 + int((b + split*.38)*8) % 16)
    return pg.image.frombytes(bytes(data), (W, H), "P")


@lru_cache(maxsize=1)
def _crust():
    rng = random.Random(471)
    pieces = []
    for _ in range(95):
        i, j = rng.randrange(W), rng.randrange(H)
        if _field().get_at_mapped((i, j)) >= 74:
            continue
        size = rng.randrange(8, 32)
        points = []
        for k in range(10):
            a = k*math.tau/10
            radius = size*rng.uniform(.55, 1.16)
            points.append((round(math.cos(a)*radius), round(math.sin(a)*radius*.58)))
        pieces.append((i*4, j*3, points))
    return pieces


@lru_cache(maxsize=1)
def _sheet():
    return pg.Surface(SIZE)


@lru_cache(maxsize=1)
def _frame(phase):
    field = _field()
    colors = []
    for i in range(256):
        pulse = math.sin((i % 16 + phase) * math.tau / 16)
        index = round(i//16 - 1 + pulse*.9)
        colors.append(RAMP[max(0, min(len(RAMP)-1, index))])
    field.set_palette(colors)
    sheet = pg.transform.scale(field.convert(32), SIZE, _sheet())
    # Scalloped basalt rafts ride the flow. Keep the bright seam along the
    # downstream edge and wrap any fragments crossing a texture boundary.
    for x, y, points in _crust():
        for dx in (0, SIZE[0]) if x < 42 else (0, -SIZE[0]) if x > SIZE[0]-42 else (0,):
            for dy in (0, SIZE[1]) if y < 28 else (0, -SIZE[1]) if y > SIZE[1]-28 else (0,):
                poly = [(x+dx+u, y+dy+v) for u, v in points]
                pg.draw.polygon(sheet, RAMP[8], [(u+2, v+3) for u, v in poly])
                pg.draw.polygon(sheet, RAMP[3], poly)
                pg.draw.polygon(sheet, RAMP[0], [(x+dx+u*.83, y+dy+v*.78) for u, v in points])
                pg.draw.lines(sheet, RAMP[2], False, poly[4:8], 2)
    return sheet


def draw(s, cx, cy, t):
    w, h = s.get_size()
    patch = _frame(int(t*8) % 16)
    for x in range(-((cx-int(t*12)) % SIZE[0]), w, SIZE[0]):
        for y in range(-((cy+int(t*3)) % SIZE[1]), h, SIZE[1]):
            s.blit(patch, (x, y))
    # Bursting gas bubbles and drifting embers, masked by the deck above.
    for j in range(cy//64-1, (cy+h+72)//64+1):
        for i in range(cx//80-1, (cx+w)//80+2):
            seed = (i*73856093 ^ j*19349663) & 65535
            x, y = i*80 + seed % 79 - cx, j*64 + seed//79 % 63 - cy
            f = (t*.43 + seed*.0037) % 1
            if f < .24:
                r = 3 + int(38*f)
                pg.draw.ellipse(s, RAMP[4], (x-r, y-r//2, r*2, r+2))
                pg.draw.ellipse(s, RAMP[11], (x-r, y-r//2, r*2, r+1), 2)
                pg.draw.rect(s, RAMP[12], (x-3, y-r//2, 4, 2))
            elif f < .76:
                for k in range(3):
                    u = x + int((k-1)*f*22 + 6*math.sin(t*4+seed+k))
                    v = y - int((f-.24)*(65+25*k))
                    pg.draw.rect(s, RAMP[12-int(f*5)], (u, v, 3, 4))
