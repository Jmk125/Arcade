"""All of Prism Fall's pictures, drawn in code."""
import math
import os
import random

import pygame

CW, CH = 960, 540
CELL = 38
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "font.ttf")
WHITE, YELLOW, CYAN, MAGENTA, GREY = (245, 245, 255), (255, 224, 90), (90, 230, 250), (255, 100, 200), (150, 155, 200)
#        colour             outline shape (unit square, centre 0,0)
GEMS = {
    1: ((235, 60, 80), [(0, -1), (.82, 0), (0, 1), (-.82, 0)]),                                   # ruby diamond
    2: ((50, 205, 100), [(-.42, -.92), (.42, -.92), (.92, -.42), (.92, .42), (.42, .92), (-.42, .92), (-.92, .42), (-.92, -.42)]),
    3: ((60, 130, 250), [(math.cos(i * math.pi / 8) * .94, math.sin(i * math.pi / 8) * .94) for i in range(16)]),
    4: ((250, 205, 50), [(0, -.98), (.98, .76), (-.98, .76)]),                                    # topaz triangle
    5: ((180, 90, 235), [(math.cos(i * math.pi / 3) * .98, math.sin(i * math.pi / 3) * .98) for i in range(6)]),
    6: ((250, 135, 45), [(-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)]),                            # amber square
}


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def make_gem(colour, shape, size=CELL):
    big = size * 4
    s = pygame.Surface((big, big), pygame.SRCALPHA)
    mid = big / 2
    rad = big * 0.46

    def pts(k, dx=0, dy=0):
        return [(mid + x * rad * k + dx, mid + y * rad * k + dy) for x, y in shape]

    pygame.draw.polygon(s, mix(colour, (0, 0, 0), .6), pts(1.0))
    outer, inner = pts(.88), pts(.48, 0, -big * .02)
    for i in range(len(shape)):                       # facets: lit from the upper left
        j = (i + 1) % len(shape)
        x = (shape[i][0] + shape[j][0]) / 2
        y = (shape[i][1] + shape[j][1]) / 2
        light = max(-1.0, min(1.0, -(x + y) * 0.75))
        face = mix(colour, (255, 255, 255), light * .6) if light > 0 else mix(colour, (0, 0, 0), -light * .45)
        pygame.draw.polygon(s, face, [outer[i], outer[j], inner[j], inner[i]])
    pygame.draw.polygon(s, mix(colour, (255, 255, 255), .22), inner)
    pygame.draw.ellipse(s, (255, 255, 255, 215), (big * .32, big * .27, big * .17, big * .11))
    return pygame.transform.smoothscale(s, (size, size))


class Art:
    def __init__(self):
        self.fonts = {}
        self.gems = {n: make_gem(*g) for n, g in GEMS.items()}
        star = [(math.cos(i * math.pi / 5 - math.pi / 2) * (1 if i % 2 == 0 else .5),
                 math.sin(i * math.pi / 5 - math.pi / 2) * (1 if i % 2 == 0 else .5)) for i in range(10)]
        self.prisms = [make_gem(c, star) for c in
                       ((255, 255, 255), (255, 150, 200), (150, 240, 255), (255, 240, 140))]
        self.background = self._background()

    def gem(self, v, t=0.0):
        return self.prisms[int(t * 10) % 4] if v == 9 else self.gems[v]

    def text(self, surf, msg, size, colour, pos, anchor="tl"):
        f = self.fonts.get(size)
        if f is None:
            f = self.fonts[size] = pygame.font.Font(FONT, size)
        img = f.render(msg, False, colour)
        r = img.get_rect()
        setattr(r, {"tl": "topleft", "tc": "midtop", "tr": "topright", "c": "center"}[anchor], pos)
        surf.blit(f.render(msg, False, (10, 6, 24)), r.move(2, 2))
        surf.blit(img, r)

    def _background(self):
        """A crystal cave: dark gradient, rock teeth and glowing shards."""
        bg = pygame.Surface((CW, CH))
        for y in range(CH):
            pygame.draw.line(bg, mix((14, 10, 40), (52, 20, 66), y / CH), (0, y), (CW, y))
        rnd = random.Random(11)
        for x in range(0, CW + 60, 48):
            w, h = rnd.randrange(50, 90), rnd.randrange(24, 110)
            pygame.draw.polygon(bg, (24, 14, 44), [(x - w // 2, 0), (x + w // 2, 0), (x + rnd.randrange(-10, 10), h)])
            h = rnd.randrange(24, 120)
            pygame.draw.polygon(bg, (30, 16, 48), [(x - w // 2, CH), (x + w // 2, CH), (x + rnd.randrange(-10, 10), CH - h)])
        for _ in range(26):
            x, y = rnd.randrange(CW), rnd.choice((rnd.randrange(CH - 110, CH), rnd.randrange(0, 90)))
            col = GEMS[rnd.randrange(1, 7)][0]
            h = rnd.randrange(10, 30)
            pygame.draw.polygon(bg, mix(col, (20, 12, 40), .55), [(x, y - h), (x + h // 3, y), (x, y + h // 4), (x - h // 3, y)])
            pygame.draw.line(bg, mix(col, (20, 12, 40), .2), (x, y - h), (x, y + h // 4))
        for _ in range(130):
            bg.set_at((rnd.randrange(CW), rnd.randrange(CH)), rnd.choice(((110, 110, 180), (190, 170, 240), (80, 80, 130))))
        return bg

    def cover(self):
        s = pygame.transform.smoothscale(self.background, (640, 360))
        for col, x, gems, y in ((0, 90, (1, 4, 3), 30), (1, 500, (5, 2, 6), 90), (2, 40, (2, 3, 1), 220), (3, 540, (6, 1, 5), 230)):
            for i, v in enumerate(gems):
                s.blit(pygame.transform.smoothscale(self.gems[v], (50, 50)), (x, y + i * 50 - 20))
        for i, v in enumerate((1, 6, 4, 2, 3, 5)):
            s.blit(pygame.transform.smoothscale(self.gems[v], (64, 64)), (128 + i * 64, 262))
        self.text(s, "PRISM", 64, CYAN, (322, 62), "tc")
        self.text(s, "FALL", 64, MAGENTA, (322, 146), "tc")
        return s


if __name__ == "__main__":                      # python art.py  -> rebuild cover.png
    pygame.init()
    pygame.display.set_mode((1, 1))
    pygame.image.save(Art().cover(), os.path.join(os.path.dirname(os.path.abspath(__file__)), "cover.png"))
