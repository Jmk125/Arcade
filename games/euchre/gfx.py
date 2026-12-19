"""
Windows 98-style drawing toolkit and procedural card art.

Everything is laid out in a 960x540 "design space" and drawn straight onto the real screen
at its native resolution (so text and cards are razor sharp on a TV).  No image files needed.
"""
import math
import os

import pygame

W, H = 960, 540

GRAY, WHITE, BLACK = (192, 192, 192), (255, 255, 255), (0, 0, 0)
DKGRAY, LTGRAY = (128, 128, 128), (223, 223, 223)
NAVY, SKY = (0, 0, 128), (16, 132, 208)
TEAL = (0, 128, 128)
RED_SUIT, BLACK_SUIT = (200, 0, 0), (20, 20, 20)

CARD_W, CARD_H = 66, 92

MAT_COLORS = [
    ("Classic Green", (0, 112, 48)),
    ("Casino Blue", (16, 72, 136)),
    ("Burgundy", (120, 24, 40)),
    ("Royal Purple", (80, 40, 120)),
    ("Win98 Teal", (0, 128, 128)),
    ("Midnight", (24, 24, 40)),
    ("Walnut", (112, 68, 36)),
    ("Slate", (84, 96, 108)),
]
CARD_BACKS = ["Blue Weave", "Red Weave", "Green Dots", "Sunburst", "Checkers", "Purple Diamonds", "Spade Pattern"]

_FONT_DEFS = {          # name: (bold, design-space size)
    "ui": (False, 13), "uib": (True, 13), "small": (False, 11), "smallb": (True, 11),
    "big": (True, 24), "huge": (True, 40), "mid": (True, 17),
}


def _find_font(bold):
    for name in ("tahoma", "dejavusans", "liberationsans", "freesans", "arial", "segoeui"):
        p = pygame.font.match_font(name, bold=bold)
        if p:
            return p
    return None


class Gfx:
    def __init__(self):
        self.display = None
        self.S = 1.0
        self.ox = self.oy = 0
        self.fullscreen = True
        self._fonts, self._texts, self._misc = {}, {}, {}
        self._font_path = {True: _find_font(True), False: _find_font(False)}

    # ------------------------------------------------------------------ window
    def open(self, fullscreen=True, windowed_size=(1280, 720)):
        self.fullscreen = fullscreen
        if fullscreen:
            self.display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.display = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
        self.update_scale()

    def update_scale(self):
        dw, dh = self.display.get_size()
        self.S = min(dw / W, dh / H)
        self.ox = (dw - int(W * self.S)) // 2
        self.oy = (dh - int(H * self.S)) // 2

    def begin(self):
        self.update_scale()
        self.display.fill((0, 0, 0))

    # ------------------------------------------------------------------ geometry
    def px(self, x, y):
        return int(round(self.ox + x * self.S)), int(round(self.oy + y * self.S))

    def drect(self, r):
        x, y, w, h = r
        x0, y0 = self.px(x, y)
        x1, y1 = self.px(x + w, y + h)
        return pygame.Rect(x0, y0, max(1, x1 - x0), max(1, y1 - y0))

    def rect(self, color, r, width=0):
        if width:
            d = self.drect(r)
            pygame.draw.rect(self.display, color, d, max(1, int(round(width * self.S))))
        else:
            self.display.fill(color, self.drect(r))

    def line(self, color, p1, p2, width=1):
        pygame.draw.line(self.display, color, self.px(*p1), self.px(*p2), max(1, int(round(width * self.S))))

    def clip(self, r):
        self.display.set_clip(self.drect(r) if r else None)

    # ------------------------------------------------------------------ text
    def font(self, name, scale=1.0):
        bold, size = _FONT_DEFS[name]
        path = self._font_path[bold]
        px = max(6, int(round(size * self.S * scale * (1.0 if path else 1.5))))
        key = (path, px)
        f = self._fonts.get(key)
        if f is None:
            f = self._fonts[key] = pygame.font.Font(path, px)
        return f

    def _render(self, s, name, color, scale=1.0):
        key = (s, name, color, round(self.S, 3), scale)
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) > 700:
                self._texts.clear()
            img = self._texts[key] = self.font(name, scale).render(s, True, color)
        return img

    def text_w(self, s, name="ui", scale=1.0):
        return self.font(name, scale).size(s)[0] / self.S

    def text_h(self, name="ui", scale=1.0):
        return self.font(name, scale).get_linesize() / self.S

    def text(self, s, x, y, color=BLACK, font="ui", anchor="tl", scale=1.0):
        if not s:
            return
        img = self._render(s, font, color, scale)
        w, h = img.get_size()
        px, py = self.px(x, y)
        if anchor[1] == "c":
            px -= w // 2
        elif anchor[1] == "r":
            px -= w
        if anchor[0] == "m":
            py -= h // 2
        elif anchor[0] == "b":
            py -= h
        self.display.blit(img, (px, py))

    def fit(self, s, width, font="ui"):
        if self.text_w(s, font) <= width:
            return s
        while s and self.text_w(s + "..", font) > width:
            s = s[:-1]
        return s + ".."

    def wrap(self, s, width, font="ui"):
        out = []
        for para in s.split("\n"):
            cur = ""
            for word in para.split(" "):
                t = (cur + " " + word).strip()
                if self.text_w(t, font) <= width or not cur:
                    cur = t
                else:
                    out.append(cur)
                    cur = word
            out.append(cur)
        return out

    # ------------------------------------------------------------------ cached device-resolution surfaces
    def cached(self, key, make):
        key = key + (round(self.S, 3),)
        s = self._misc.get(key)
        if s is None:
            s = self._misc[key] = make()
        return s

    def blit(self, surf, x, y):
        self.display.blit(surf, self.px(x, y))

    def dsize(self, w, h):
        return self.drect((0, 0, w, h)).size

    # ------------------------------------------------------------------ Windows 98 chrome
    def bevel(self, r, raised=True, fill=None):
        x, y, w, h = r
        if fill is not None:
            self.rect(fill, r)
        hi, lo = (WHITE, BLACK) if raised else (BLACK, WHITE)
        hi2, lo2 = (LTGRAY, DKGRAY) if raised else (DKGRAY, LTGRAY)
        if not raised:                                   # sunken: gray inside, white outside (classic)
            hi, lo, hi2, lo2 = DKGRAY, WHITE, BLACK, LTGRAY
        self.rect(hi, (x, y, w - 1, 1))
        self.rect(hi, (x, y, 1, h - 1))
        self.rect(lo, (x, y + h - 1, w, 1))
        self.rect(lo, (x + w - 1, y, 1, h))
        self.rect(hi2, (x + 1, y + 1, w - 3, 1))
        self.rect(hi2, (x + 1, y + 1, 1, h - 3))
        self.rect(lo2, (x + 1, y + h - 2, w - 2, 1))
        self.rect(lo2, (x + w - 2, y + 1, 1, h - 2))

    def sunken(self, r, fill=WHITE):
        self.bevel(r, False, fill)

    def etched(self, r):
        x, y, w, h = r
        self.rect(DKGRAY, (x, y, w, h), 1)
        self.rect(WHITE, (x + 1, y + 1, w, h), 1)

    def hgrad(self, r, c1, c2):
        d = self.drect(r)

        def make():
            s = pygame.Surface(d.size)
            for i in range(d.w):
                t = i / max(1, d.w - 1)
                pygame.draw.line(s, [int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3)], (i, 0), (i, d.h))
            return s
        surf = self.cached(("grad", d.w, d.h, c1, c2), make)
        self.display.blit(surf, d.topleft)

    def titlebar(self, r, text, active=True, icon=True, buttons=True):
        x, y, w, h = r
        if active:
            self.hgrad(r, NAVY, SKY)
        else:
            self.hgrad(r, DKGRAY, (176, 176, 176))
        tx = x + 4
        if icon:
            self.mini_icon(x + 3, y + (h - 14) / 2)
            tx = x + 22
        self.text(text, tx, y + h / 2, WHITE, "uib", "ml")
        if buttons:
            bs = h - 6
            close_x = x + w - 3 - bs
            max_x = close_x - 2 - bs
            for g, bx in (("_", max_x - bs), ("#", max_x), ("x", close_x)):
                self.bevel((bx, y + 3, bs, bs), True, GRAY)
                cx, cy = bx + bs / 2, y + 3 + bs / 2
                if g == "_":
                    self.rect(BLACK, (cx - 4, cy + 3, 7, 2))
                elif g == "#":
                    self.rect(BLACK, (cx - 4, cy - 4, 8, 8), 1)
                    self.rect(BLACK, (cx - 4, cy - 4, 8, 2))
                else:
                    self.line(BLACK, (cx - 4, cy - 4), (cx + 3, cy + 3), 2)
                    self.line(BLACK, (cx + 3, cy - 4), (cx - 4, cy + 3), 2)

    def mini_icon(self, x, y):
        """Tiny playing-card app icon."""
        self.rect(BLACK, (x, y, 12, 14))
        self.rect(WHITE, (x + 1, y + 1, 10, 12))
        self.suit_icon("H", x + 6, y + 7.5, 8, RED_SUIT)

    def button(self, r, label, focused=False, enabled=True, font="uib"):
        x, y, w, h = r
        if focused:
            self.rect(NAVY, r)
            self.rect(BLACK, r, 1)
            self.dotted((x + 3, y + 3, w - 6, h - 6), WHITE)
            col = WHITE
        else:
            self.bevel(r, True, GRAY)
            col = BLACK if enabled else DKGRAY
        if not enabled and not focused:
            self.text(label, x + w / 2 + 1, y + h / 2 + 1, WHITE, font, "mc")
        self.text(label, x + w / 2, y + h / 2, col, font, "mc")

    def dotted(self, r, color):
        d = self.drect(r)
        step = max(2, int(round(self.S)))
        for xx in range(d.left, d.right, step * 2):
            self.display.fill(color, (xx, d.top, step, step))
            self.display.fill(color, (xx, d.bottom - step, step, step))
        for yy in range(d.top, d.bottom, step * 2):
            self.display.fill(color, (d.left, yy, step, step))
            self.display.fill(color, (d.right - step, yy, step, step))

    def dialog(self, r, title, active=True):
        x, y, w, h = r
        self.rect(BLACK, (x + 4, y + 4, w, h))            # drop shadow keeps it readable over the mat
        self.bevel(r, True, GRAY)
        self.titlebar((x + 3, y + 3, w - 6, 20), title, active)
        return (x + 6, y + 26, w - 12, h - 32)

    def checkbox(self, x, y, checked, focused=False):
        self.sunken((x, y, 14, 14))
        if checked:
            pts = [(x + 3, y + 7), (x + 6, y + 10), (x + 11, y + 4)]
            pygame.draw.lines(self.display, BLACK, False, [self.px(*p) for p in pts], max(2, int(round(self.S * 1.5))))
        if focused:
            self.dotted((x - 3, y - 3, 20, 20), BLACK)

    def arrow(self, cx, cy, direction, size=5, color=BLACK):
        s = size
        if direction == "l":
            pts = [(cx + s / 2, cy - s), (cx + s / 2, cy + s), (cx - s / 2, cy)]
        elif direction == "r":
            pts = [(cx - s / 2, cy - s), (cx - s / 2, cy + s), (cx + s / 2, cy)]
        elif direction == "u":
            pts = [(cx - s, cy + s / 2), (cx + s, cy + s / 2), (cx, cy - s / 2)]
        else:
            pts = [(cx - s, cy - s / 2), (cx + s, cy - s / 2), (cx, cy + s / 2)]
        pygame.draw.polygon(self.display, color, [self.px(*p) for p in pts])

    def tabs(self, r, labels, selected, focused):
        """Property-sheet tab strip.  r is the strip's rectangle; returns the y where the page starts."""
        x, y, w, h = r
        tx = x + 2
        for i, label in enumerate(labels):
            tw = self.text_w(label, "uib") + 24
            sel = i == selected
            ty, th = (y, h + 2) if sel else (y + 3, h - 1)
            self.rect(GRAY, (tx, ty, tw, th + 2))
            self.rect(WHITE, (tx, ty + 2, 1, th), 1)
            self.rect(WHITE, (tx + 1, ty, tw - 3, 1))
            self.rect(WHITE, (tx, ty + 1, 1, th))
            self.rect(BLACK, (tx + tw - 1, ty + 2, 1, th))
            self.rect(DKGRAY, (tx + tw - 2, ty + 1, 1, th))
            self.rect(LTGRAY, (tx + 1, ty + 1, tw - 3, 1))
            if sel and focused:
                self.rect(NAVY, (tx + 3, ty + 3, tw - 7, th - 3))
                self.text(label, tx + tw / 2, ty + th / 2 + 1, WHITE, "uib", "mc")
                self.dotted((tx + 4, ty + 4, tw - 9, th - 5), WHITE)
            else:
                self.text(label, tx + tw / 2, ty + th / 2 + 1, BLACK, "uib" if sel else "ui", "mc")
            tx += tw - 1
        return y + h

    # ------------------------------------------------------------------ suits and cards
    def suit_surface(self, suit, px, color):
        px = max(4, int(px))

        def make():
            big = px * 4
            s = pygame.Surface((big, big), pygame.SRCALPHA)
            _draw_suit(s, suit, color)
            return pygame.transform.smoothscale(s, (px, px))
        return self.cached(("suit", suit, px, color), make)

    def suit_icon(self, suit, cx, cy, size, color=None):
        color = color or (RED_SUIT if suit in "HD" else BLACK_SUIT)
        px = int(round(size * self.S))
        s = self.suit_surface(suit, px, color)
        x, y = self.px(cx, cy)
        self.display.blit(s, (x - s.get_width() // 2, y - s.get_height() // 2))

    def card_face(self, card, w=CARD_W, h=CARD_H):
        dw, dh = self.dsize(w, h)
        return self.cached(("face", card.rank, card.suit, dw, dh), lambda: self._make_face(card, dw, dh))

    def card_back(self, style, w=CARD_W, h=CARD_H, rotate=0):
        dw, dh = self.dsize(w, h)

        def make():
            s = self._make_back(style, dw, dh)
            return pygame.transform.rotate(s, rotate) if rotate else s
        return self.cached(("back", style, dw, dh, rotate), make)

    def card_shade(self, w=CARD_W, h=CARD_H, alpha=110):
        dw, dh = self.dsize(w, h)

        def make():
            s = pygame.Surface((dw, dh), pygame.SRCALPHA)
            pygame.draw.rect(s, (0, 0, 0, alpha), (0, 0, dw, dh), border_radius=int(5 * dw / CARD_W))
            return s
        return self.cached(("shade", dw, dh, alpha), make)

    def _px_font(self, bold, px):
        key = (self._font_path[bold], px, "px")
        f = self._fonts.get(key)
        if f is None:
            f = self._fonts[key] = pygame.font.Font(self._font_path[bold], int(px * (1.0 if self._font_path[bold] else 1.5)))
        return f

    def _make_face(self, card, dw, dh):
        f = dw / CARD_W
        s = pygame.Surface((dw, dh), pygame.SRCALPHA)
        rad = int(5 * f)
        pygame.draw.rect(s, (60, 60, 60), (0, 0, dw, dh), border_radius=rad)
        pygame.draw.rect(s, (255, 255, 252), (max(1, int(f)), max(1, int(f)), dw - 2 * max(1, int(f)), dh - 2 * max(1, int(f))), border_radius=rad)
        col = RED_SUIT if card.suit in "HD" else BLACK_SUIT

        def suit_at(cx, cy, size, flip=False):
            sf = pygame.transform.smoothscale(self._suit_big(card.suit, col), (int(size * f), int(size * f)))
            if flip:
                sf = pygame.transform.rotate(sf, 180)
            s.blit(sf, (int(cx * f - sf.get_width() / 2), int(cy * f - sf.get_height() / 2)))

        # corner indices (top-left, and the same rotated 180 degrees at bottom-right)
        corner = pygame.Surface((int(20 * f), int(34 * f)), pygame.SRCALPHA)
        rf = self._px_font(True, int(17 * f))
        img = rf.render(card.rank, True, col)
        corner.blit(img, (int(10 * f - img.get_width() / 2), 0))
        sf = pygame.transform.smoothscale(self._suit_big(card.suit, col), (int(12 * f), int(12 * f)))
        corner.blit(sf, (int(10 * f - sf.get_width() / 2), int(20 * f)))
        s.blit(corner, (int(2 * f), int(3 * f)))
        s.blit(pygame.transform.rotate(corner, 180), (dw - int(2 * f) - corner.get_width(), dh - int(3 * f) - corner.get_height()))

        r = card.rank
        if r == "A":
            suit_at(33, 46, 34)
        elif r in ("9", "10"):
            ys = [26, 40, 52, 66]
            for i, y in enumerate(ys):
                for x in (23, 43):
                    suit_at(x, y, 11, flip=i >= 2)
            if r == "10":
                suit_at(33, 33, 11)
                suit_at(33, 59, 11, flip=True)
            else:
                suit_at(33, 46, 11)
        else:                                                      # J Q K: framed court card
            fx, fy, fw, fh = int(22 * f), int(15 * f), int(24 * f), int(62 * f)
            pygame.draw.rect(s, (250, 236, 190), (fx, fy, fw, fh))
            pygame.draw.rect(s, col, (fx, fy, fw, fh), max(1, int(f)))
            pygame.draw.rect(s, col, (fx + int(2 * f), fy + int(2 * f), fw - int(4 * f), fh - int(4 * f)), max(1, int(f * 0.6)))
            suit_at(34, 28, 14)
            big = self._px_font(True, int(22 * f)).render(r, True, col)
            s.blit(big, (int(34 * f - big.get_width() / 2), int(35 * f)))
            suit_at(34, 68, 10, flip=True)
        return s

    def _suit_big(self, suit, color):
        def make():
            s = pygame.Surface((256, 256), pygame.SRCALPHA)
            _draw_suit(s, suit, color)
            return s
        return self._misc.setdefault(("suitbig", suit, color), make())

    def _make_back(self, style, dw, dh):
        f = dw / CARD_W
        s = pygame.Surface((dw, dh), pygame.SRCALPHA)
        rad = int(5 * f)
        pygame.draw.rect(s, (60, 60, 60), (0, 0, dw, dh), border_radius=rad)
        pygame.draw.rect(s, (255, 255, 252), (max(1, int(f)), max(1, int(f)), dw - 2 * max(1, int(f)), dh - 2 * max(1, int(f))), border_radius=rad)
        m = int(4 * f)
        inner = pygame.Surface((dw - 2 * m, dh - 2 * m))
        iw, ih = inner.get_size()
        _draw_back_pattern(inner, style % len(CARD_BACKS), f)
        mask = pygame.Surface((iw, ih), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, iw, ih), border_radius=max(1, int(2 * f)))
        inner = inner.convert_alpha()
        inner.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        s.blit(inner, (m, m))
        return s

    def mat(self, r, color):
        d = self.drect(r)

        def make():
            s = pygame.Surface(d.size)
            s.fill(color)
            dark = tuple(max(0, c - 22) for c in color)
            light = tuple(min(255, c + 14) for c in color)
            step = max(3, int(self.S * 3))
            for yy in range(0, d.h, step):                  # faint felt weave
                for xx in range((yy // step % 2) * step, d.w, step * 2):
                    s.fill(light, (xx, yy, max(1, step // 3), max(1, step // 3)))
            inset = int(14 * self.S)
            pygame.draw.rect(s, dark, (inset, inset, d.w - 2 * inset, d.h - 2 * inset), max(1, int(2 * self.S)), border_radius=int(24 * self.S))
            return s
        self.display.blit(self.cached(("mat", d.w, d.h, color), make), d.topleft)

    def mat_swatch(self, r, color):
        self.sunken(r, color)


# ---------------------------------------------------------------------- vector suit shapes (unit box drawn at 256px)
def _heart_pts(scale_w=0.84, top=0.1, bottom=0.92, flip=False):
    pts = []
    for i in range(64):
        t = 2 * math.pi * i / 64
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((x, y))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    out = []
    for x, y in pts:
        u = 0.5 + (x - (x0 + x1) / 2) / (x1 - x0) * scale_w
        v = top + (y - y0) / (y1 - y0) * (bottom - top)
        out.append((u, 1 - v if flip else v))
    return out


def _draw_suit(surf, suit, color):
    n = surf.get_width()
    P = lambda pts: [(u * n, v * n) for u, v in pts]
    if suit == "H":
        pygame.draw.polygon(surf, color, P(_heart_pts(0.9, 0.08, 0.94)))
    elif suit == "D":
        pygame.draw.polygon(surf, color, P([(0.5, 0.02), (0.86, 0.5), (0.5, 0.98), (0.14, 0.5)]))
    elif suit == "S":
        pygame.draw.polygon(surf, color, P(_heart_pts(0.9, 0.06, 0.8, flip=True)))
        pygame.draw.polygon(surf, color, P([(0.5, 0.55), (0.34, 0.97), (0.66, 0.97)]))
    else:                                                       # clubs
        for cx, cy in ((0.5, 0.27), (0.27, 0.56), (0.73, 0.56)):
            pygame.draw.circle(surf, color, (cx * n, cy * n), 0.215 * n)
        pygame.draw.circle(surf, color, (0.5 * n, 0.5 * n), 0.18 * n)
        pygame.draw.polygon(surf, color, P([(0.5, 0.5), (0.35, 0.97), (0.65, 0.97)]))


def _draw_back_pattern(s, style, f):
    w, h = s.get_size()
    st = max(2, int(6 * f))
    if style in (0, 1):                                         # weave
        base, line = ((0, 0, 120), (110, 130, 230)) if style == 0 else ((130, 0, 20), (235, 120, 120))
        s.fill(base)
        for k in range(-h, w, st):
            pygame.draw.line(s, line, (k, 0), (k + h, h), max(1, int(f)))
            pygame.draw.line(s, line, (k + h, 0), (k, h), max(1, int(f)))
    elif style == 2:                                            # dots
        s.fill((0, 70, 40))
        for yy in range(st // 2, h, st * 2):
            for xx in range(st // 2 + (yy // (st * 2) % 2) * st, w, st * 2):
                pygame.draw.circle(s, (120, 220, 140), (xx, yy), max(1, int(1.6 * f)))
    elif style == 3:                                            # sunburst
        s.fill((40, 10, 60))
        cx, cy = w / 2, h / 2
        for i in range(24):
            a = i * math.pi / 12
            b = a + math.pi / 24
            pts = [(cx, cy), (cx + math.cos(a) * w * 2, cy + math.sin(a) * w * 2), (cx + math.cos(b) * w * 2, cy + math.sin(b) * w * 2)]
            pygame.draw.polygon(s, (255, 170, 30) if i % 2 == 0 else (200, 60, 20), pts)
        pygame.draw.circle(s, (255, 230, 120), (cx, cy), int(9 * f))
        pygame.draw.circle(s, (40, 10, 60), (cx, cy), int(9 * f), max(1, int(f)))
    elif style == 4:                                            # checkers
        sq = max(3, int(8 * f))
        for yy in range(0, h, sq):
            for xx in range(0, w, sq):
                s.fill((20, 20, 20) if (xx // sq + yy // sq) % 2 else (190, 30, 30), (xx, yy, sq, sq))
    elif style == 5:                                            # diamond lattice
        s.fill((70, 30, 110))
        sq = max(4, int(10 * f))
        for yy in range(0, h + sq, sq):
            for xx in range(0, w + sq, sq):
                ox = sq // 2 if (yy // sq) % 2 else 0
                pygame.draw.polygon(s, (190, 150, 240), [(xx + ox, yy - sq // 3), (xx + ox + sq // 3, yy), (xx + ox, yy + sq // 3), (xx + ox - sq // 3, yy)])
        pygame.draw.polygon(s, (255, 230, 120), [(w / 2, h / 2 - 14 * f), (w / 2 + 9 * f, h / 2), (w / 2, h / 2 + 14 * f), (w / 2 - 9 * f, h / 2)])
    else:                                                       # little spades
        s.fill((10, 30, 70))
        sq = max(6, int(11 * f))
        big = pygame.Surface((256, 256), pygame.SRCALPHA)
        _draw_suit(big, "S", (110, 160, 240))
        tile = pygame.transform.smoothscale(big, (int(sq * 0.7), int(sq * 0.7)))
        for yy in range(0, h, sq):
            for xx in range((yy // sq % 2) * sq // 2, w, sq):
                s.blit(tile, (xx, yy))
