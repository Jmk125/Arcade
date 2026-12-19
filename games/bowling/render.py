"""Pseudo-3D lane drawing on a 960x540 canvas (scaled up by the app with nearest-neighbour)."""
import math
import os

import pygame

import physics as P
import scoring

CW, CH = 960, 540
CX = 480
YS = [-100, 0, 300, 650, 720, 790]
SYS = [538, 488, 358, 252, 222, 160]
SCS = [8.6, 7.9, 5.6, 3.6, 3.4, 3.2]

BALL_COLORS = [(70, 110, 255), (235, 60, 90), (70, 210, 110), (245, 190, 50)]
PLAYER_COLORS = [(110, 160, 255), (255, 110, 140), (120, 235, 150), (255, 215, 90)]
WHITE = (240, 240, 250)
YELLOW = (255, 225, 90)
MAGENTA = (255, 80, 200)
CYAN = (90, 225, 255)


def lerp_tab(y, tab):
    if y <= YS[0]:
        y = YS[0]
    if y >= YS[-1]:
        y = YS[-1]
    for i in range(len(YS) - 1):
        if y <= YS[i + 1]:
            t = (y - YS[i]) / (YS[i + 1] - YS[i])
            return tab[i] + (tab[i + 1] - tab[i]) * t
    return tab[-1]


def proj(x, y):
    s = lerp_tab(y, SCS)
    return CX + x * s, lerp_tab(y, SYS), s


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
            surf.blit(f.render(s, False, (0, 0, 0)), r.move(1, 1))
        surf.blit(img, r)
        return r


class Renderer:
    def __init__(self, font_path):
        self.fonts = Fonts(font_path)
        self.static = self.build_static()
        self.pin_cache = {}
        self.path_cache = (None, [])

    # ---- static scenery --------------------------------------------------------
    def build_static(self):
        s = pygame.Surface((CW, CH))
        for y in range(CH):
            k = y / CH
            pygame.draw.line(s, (int(10 + 24 * k), int(6 + 4 * k), int(30 + 30 * k)), (0, y), (CW, y))
        # neon grid on the floor either side of the lane
        for i in range(-14, 15):
            a = proj(i * 7.0, 790)
            b = proj(i * 7.0, -100)
            if abs(i) > 3:
                col = shade(MAGENTA if i % 2 else CYAN, 0.28)
                pygame.draw.line(s, col, (CX + (a[0] - CX) * 3.2, a[1]), (CX + (b[0] - CX) * 3.2, b[1]), 1)
        for y in (150, 170, 195, 225, 265, 320, 390, 480, 536):
            pygame.draw.line(s, shade(MAGENTA, 0.22), (0, y), (CW, y), 1)
        # back wall / masking unit
        pygame.draw.rect(s, (24, 10, 48), (0, 112, CW, 50))
        for x in range(0, CW, 24):
            pygame.draw.line(s, (40, 18, 70), (x, 112), (x, 158), 1)
        pygame.draw.line(s, MAGENTA, (0, 162), (CW, 162), 2)
        pygame.draw.line(s, CYAN, (0, 112), (CW, 112), 1)
        # pit
        a = proj(-HALF_, 790)
        pygame.draw.polygon(s, (4, 2, 10), [(CX - 80, 134), (CX + 80, 134), (CX + 66, 162), (CX - 66, 162)])
        # lane surface
        step = 10
        ys = list(range(-100, 791, step))
        for i in range(len(ys) - 1):
            y1, y2 = ys[i], ys[i + 1]
            x1, sy1, s1 = proj(0, y1)
            x2, sy2, s2 = proj(0, y2)
            deck = y1 >= 700
            approach = y1 < 0
            base = (198, 150, 84) if not approach else (176, 132, 74)
            if deck:
                base = (214, 168, 98)
            k = 0.78 + 0.22 * (i / len(ys))
            col = shade(base, 0.7 + 0.4 * (1 - abs(y1 - 350) / 600.0) * 0.5) if False else shade(base, k + 0.1)
            pg = [(CX - P.HALF * s1, sy1), (CX + P.HALF * s1, sy1), (CX + P.HALF * s2, sy2), (CX - P.HALF * s2, sy2)]
            pygame.draw.polygon(s, col, pg)
            for sign in (-1, 1):
                gx1, gx2 = P.HALF * s1, (P.HALF + P.GUT) * s1
                hx1, hx2 = P.HALF * s2, (P.HALF + P.GUT) * s2
                gp = [(CX + sign * gx1, sy1), (CX + sign * gx2, sy1), (CX + sign * hx2, sy2), (CX + sign * hx1, sy2)]
                pygame.draw.polygon(s, (38, 34, 52) if not deck else (30, 26, 44), gp)
                pygame.draw.line(s, (70, 66, 96), gp[0], gp[3], 1)
        # boards
        for b in range(0, 40):
            x = (b - 19.5) * P.LANE_W / 39.0 * 1.0
            a = proj(x, 790)
            c = proj(x, -100)
            pygame.draw.line(s, (170, 124, 66) if b % 2 else (182, 136, 74), (a[0], a[1]), (c[0], c[1]), 1)
        # approach dots, foul line, arrows
        for b in (5, 10, 15, 20, 25, 30, 35):
            x = (b - 20) * P.LANE_W / 39.0
            for yy in (-40, 72):
                px, py, ps = proj(x, yy)
                pygame.draw.circle(s, (70, 40, 20), (int(px), int(py)), max(1, int(ps * 0.45)))
        for b in (5, 10, 15, 20, 25, 30, 35):
            x = (b - 20) * P.LANE_W / 39.0
            h = 4 - abs(b - 20) / 5.0 * 0.9
            top = proj(x, 180 + 20 + (3 - abs(b - 20) / 5) * 0)
            base_l = proj(x - 1.4, 180)
            base_r = proj(x + 1.4, 180)
            tip = proj(x, 206 - (abs(b - 20) / 5.0) * 4)
            pygame.draw.polygon(s, (110, 64, 30), [(base_l[0], base_l[1]), (base_r[0], base_r[1]), (tip[0], tip[1])])
        a, b = proj(-P.HALF, 0), proj(P.HALF, 0)
        pygame.draw.line(s, (200, 40, 50), (a[0], a[1]), (b[0], b[1]), 3)
        # lane edge neon
        for sign in (-1, 1):
            a = proj(sign * (P.HALF + P.GUT), 790)
            c = proj(sign * (P.HALF + P.GUT), -100)
            pygame.draw.line(s, CYAN, a[:2], c[:2], 2)
            a = proj(sign * P.HALF, 790)
            c = proj(sign * P.HALF, -100)
            pygame.draw.line(s, (255, 255, 255), a[:2], c[:2], 1)
        return s

    # ---- sprites -------------------------------------------------------------------
    def pin_sprite(self, s):
        key = int(s * 4)
        spr = self.pin_cache.get(key)
        if spr is not None:
            return spr
        h = max(12, int(15.0 * s * 0.9))
        w = max(5, int(4.8 * s))
        spr = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
        cx = (w + 2) // 2

        def ell(cy, rw, rh, col):
            pygame.draw.ellipse(spr, col, (cx - rw, cy - rh, rw * 2, rh * 2))

        body = (245, 245, 250)
        ell(int(h * 0.12) + 1, max(2, int(w * 0.28)), max(2, int(h * 0.12)), body)           # head
        pygame.draw.rect(spr, body, (cx - max(1, int(w * 0.16)), int(h * 0.2), max(2, int(w * 0.32)), int(h * 0.24)))  # neck
        pygame.draw.rect(spr, (225, 40, 50), (cx - max(1, int(w * 0.17)), int(h * 0.26), max(2, int(w * 0.34)), max(1, int(h * 0.05))))
        pygame.draw.rect(spr, (225, 40, 50), (cx - max(1, int(w * 0.18)), int(h * 0.34), max(2, int(w * 0.36)), max(1, int(h * 0.05))))
        ell(int(h * 0.62), w // 2, int(h * 0.27), body)                                         # belly
        ell(int(h * 0.88), max(2, int(w * 0.34)), int(h * 0.12), body)                          # base
        ell(int(h * 0.55), max(1, int(w * 0.18)), int(h * 0.15), (210, 214, 232))               # shading
        self.pin_cache[key] = spr
        return spr

    def draw_pin(self, c, p):
        px, py, s = proj(p.x, p.y)
        spr = self.pin_sprite(s)
        if p.state == 0:
            sh = pygame.Surface((int(s * 5), int(s * 2)), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (0, 0, 0, 90), sh.get_rect())
            c.blit(sh, (px - sh.get_width() / 2, py - sh.get_height() / 2))
            c.blit(spr, (px - spr.get_width() / 2, py - spr.get_height() + 2))
        elif p.state == 1:
            k = min(1.0, p.t / 0.22)
            rot = pygame.transform.rotate(spr, -90 * k * p.dir)
            r = rot.get_rect(center=(px, py - spr.get_height() * 0.5 * (1 - k) - spr.get_width() * 0.2 * k))
            c.blit(rot, r)

    def draw_ball(self, c, x, y, spin, color, alpha=255):
        px, py, s = proj(x, y)
        r = P.BALL_R * s
        cy = py - r * 0.62
        sh = pygame.Surface((int(r * 2.6), int(r * 0.9)), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 110), sh.get_rect())
        c.blit(sh, (px - sh.get_width() / 2, py - sh.get_height() * 0.6))
        ri = int(r)
        pygame.draw.circle(c, shade(color, 0.45), (int(px), int(cy)), ri)
        pygame.draw.circle(c, shade(color, 0.85), (int(px - r * 0.08), int(cy - r * 0.08)), max(1, int(r * 0.88)))
        pygame.draw.circle(c, color, (int(px - r * 0.18), int(cy - r * 0.2)), max(1, int(r * 0.62)))
        for k in range(3):
            a = spin + k * 0.9 + 0.5
            hx = px + math.cos(a) * r * 0.3 - r * 0.1
            hy = cy + math.sin(a) * r * 0.22 - r * 0.45
            pygame.draw.circle(c, (10, 10, 20), (int(hx), int(hy)), max(1, int(r * 0.13)))
        pygame.draw.circle(c, (255, 255, 255), (int(px - r * 0.38), int(cy - r * 0.45)), max(1, int(r * 0.13)))

    # ---- aim preview ------------------------------------------------------------------
    def preview_path(self, m):
        key = (round(m.bx, 2), round(m.angle, 4), m.hook)
        if self.path_cache[0] == key:
            return self.path_cache[1]
        r = P.Roll([], m.bx, m.angle, 300.0, m.hook, seed=0)
        pts = []
        i = 0
        while r.state != "pit" and r.t < 6:
            r.step(1 / 60)
            i += 1
            if i % 3 == 0:
                pts.append((r.x, r.y))
        self.path_cache = (key, pts)
        return pts

    # ---- scoreboard --------------------------------------------------------------------
    def draw_scoreboard(self, c, m):
        f = self.fonts
        n = len(m.players)
        h = 22 + n * 24
        pygame.draw.rect(c, (6, 4, 16), (6, 4, CW - 12, h))
        pygame.draw.rect(c, shade(CYAN, 0.7), (6, 4, CW - 12, h), 2)
        x0 = 106
        cw = 76
        for i in range(10):
            f.text(c, str(i + 1), 8, shade(WHITE, 0.7), (x0 + i * cw + cw // 2, 8), "tc", shadow=False)
        f.text(c, "TOTAL", 8, shade(WHITE, 0.7), (CW - 44, 8), "tc", shadow=False)
        for pi, pl in enumerate(m.players):
            y = 20 + pi * 24
            active = pi == m.cur and m.phase != "gameover"
            col = PLAYER_COLORS[pi % 4]
            if active:
                pygame.draw.rect(c, (40, 34, 10), (10, y, CW - 20, 23))
                pygame.draw.rect(c, YELLOW, (10, y, CW - 20, 23), 1)
            f.text(c, pl["name"][:8], 8, col, (14, y + 7))
            fr = scoring.frames(pl["rolls"])
            for i in range(10):
                x = x0 + i * cw
                cell = pygame.Rect(x, y, cw - 2, 22)
                pygame.draw.rect(c, (18, 14, 34), cell)
                pygame.draw.rect(c, (60, 58, 100), cell, 1)
                nb = 3 if i == 9 else 2
                for b in range(nb):
                    bx = cell.right - (nb - b) * 15 - 1
                    pygame.draw.rect(c, (60, 58, 100), (bx, y + 1, 14, 11), 1)
                    if b < len(fr[i]["sym"]):
                        sym = fr[i]["sym"][b]
                        sc_col = YELLOW if sym in "X/" else WHITE
                        f.text(c, sym, 8, sc_col, (bx + 7, y + 3), "tc", shadow=False)
                if fr[i]["cum"] is not None:
                    f.text(c, str(fr[i]["cum"]), 8, WHITE, (cell.x + cell.w // 2 - 6, y + 13), "tc", shadow=False)
            f.text(c, str(scoring.total(pl["rolls"])), 16, YELLOW if active else WHITE, (CW - 44, y + 3), "tc", shadow=False)

    # ---- everything ----------------------------------------------------------------------
    def draw(self, c, m):
        f = self.fonts
        c.blit(self.static, (0, 0))
        pl = m.players[m.cur]
        color = BALL_COLORS[m.cur % 4]
        # aim preview
        if m.phase in ("pos", "aim", "power", "acc"):
            pts = self.preview_path(m)
            for i, (x, y) in enumerate(pts):
                if y < 0:
                    continue
                px, py, s = proj(x, y)
                if i % 2 == 0:
                    pygame.draw.circle(c, YELLOW, (int(px), int(py)), max(1, int(s * 0.5)))
        # pins (far to near)
        for p in sorted(m.pins, key=lambda q: q.y):
            if p.state != 2:
                self.draw_pin(c, p)
        # ball
        if m.phase in ("pos", "aim", "power", "acc"):
            self.draw_ball(c, m.bx, -30 - 40 * 0, m.time * 0.0, color)
        elif m.roll is not None and m.roll.state != "pit":
            self.draw_ball(c, m.roll.x, m.roll.y, m.roll.spin, color)
        self.draw_scoreboard(c, m)
        self.draw_panels(c, m)
        if m.msg and m.msg_t > 0:
            k = min(1.0, m.msg_t / 0.3)
            col = [YELLOW, MAGENTA, CYAN, WHITE][int(m.time * 10) % 4]
            size = 32 if len(m.msg) < 11 else 16
            f.text(c, m.msg, size, col, (CX, 262 + int(math.sin(m.time * 14) * 3)), "mc")
            if m.msg2:
                f.text(c, m.msg2, 8, WHITE, (CX, 292), "mc")

    def draw_panels(self, c, m):
        f = self.fonts
        pl = m.players[m.cur]
        col = PLAYER_COLORS[m.cur % 4]
        top = 4 + 22 + len(m.players) * 24 + 10
        # left panel: whose turn, mini rack
        r = pygame.Rect(10, max(top, 132), 262, 150)
        pygame.draw.rect(c, (6, 4, 16), r)
        pygame.draw.rect(c, shade(col, 0.8), r, 2)
        f.text(c, pl["name"], 16, col, (r.x + 12, r.y + 10))
        f.text(c, f"FRAME {m.frame + 1}", 8, WHITE, (r.x + 12, r.y + 36))
        f.text(c, f"BALL {m.ball_idx + 1}", 8, WHITE, (r.x + 12, r.y + 50))
        f.text(c, "PINS LEFT", 8, shade(WHITE, 0.7), (r.x + 12, r.y + 72))
        standing = {p.n for p in m.pins if p.state == 0}
        n = 1
        for row in range(4):
            for i in range(row + 1):
                x = r.x + 60 + (i - row / 2) * 22 + 60
                y = r.y + 118 - row * 14 + 0
                y = r.y + 94 + row * 14
                pygame.draw.circle(c, WHITE if n in standing else (50, 46, 80), (int(x), int(y)), 5)
                n += 1
        # controls panel
        r2 = pygame.Rect(10, r.bottom + 10, 262, 232)
        pygame.draw.rect(c, (6, 4, 16), r2)
        pygame.draw.rect(c, shade(CYAN, 0.6), r2, 2)
        lines = m.help_lines()
        y = r2.y + 10
        for ln, hot in lines:
            f.text(c, ln, 8, YELLOW if hot else shade(WHITE, 0.8), (r2.x + 12, y))
            y += 14
        # right panel: meters
        r3 = pygame.Rect(CW - 272, max(top, 132), 262, 150)
        pygame.draw.rect(c, (6, 4, 16), r3)
        pygame.draw.rect(c, shade(MAGENTA, 0.7), r3, 2)
        f.text(c, "POWER", 8, WHITE, (r3.x + 12, r3.y + 10))
        self.draw_meter(c, pygame.Rect(r3.x + 12, r3.y + 24, 238, 16), m.power_val, m.phase == "power", "power", m)
        f.text(c, "ACCURACY", 8, WHITE, (r3.x + 12, r3.y + 52))
        self.draw_meter(c, pygame.Rect(r3.x + 12, r3.y + 66, 238, 16), (m.acc_val + 1) / 2, m.phase == "acc", "acc", m)
        f.text(c, "HOOK", 8, WHITE, (r3.x + 12, r3.y + 94))
        hx = r3.x + 12 + 119
        pygame.draw.line(c, (70, 66, 110), (r3.x + 12, r3.y + 120), (r3.x + 250, r3.y + 120), 2)
        pygame.draw.circle(c, YELLOW, (int(hx + m.hook / 3.0 * 110), r3.y + 120), 7)
        f.text(c, "L", 8, shade(WHITE, 0.6), (r3.x + 12, r3.y + 130))
        f.text(c, "R", 8, shade(WHITE, 0.6), (r3.x + 250, r3.y + 130), "tr")
        # scores of last throws
        r4 = pygame.Rect(CW - 272, r3.bottom + 10, 262, 232)
        pygame.draw.rect(c, (6, 4, 16), r4)
        pygame.draw.rect(c, shade(YELLOW, 0.6), r4, 2)
        f.text(c, "BEST SCORES", 8, YELLOW, (r4.x + 12, r4.y + 10))
        for i, (nm, sc) in enumerate(m.highs[:5]):
            f.text(c, f"{i + 1}. {nm}", 8, WHITE, (r4.x + 12, r4.y + 34 + i * 22))
            f.text(c, str(sc), 8, YELLOW, (r4.right - 12, r4.y + 34 + i * 22), "tr")

    def draw_meter(self, c, rect, val, active, kind, m):
        pygame.draw.rect(c, (20, 18, 36), rect)
        w = rect.w
        if kind == "power":
            for i in range(w):
                t = i / w
                col = (60, 200, 90) if 0.72 <= t <= 0.96 else (230, 190, 60) if 0.5 <= t < 0.72 else (200, 70, 60) if t > 0.96 else (90, 100, 160)
                pygame.draw.line(c, shade(col, 0.55 if not active else 0.9), (rect.x + i, rect.y + 2), (rect.x + i, rect.bottom - 3))
        else:
            dz = m.deadzone
            for i in range(w):
                t = (i / w) * 2 - 1
                at = abs(t)
                col = (60, 200, 90) if at <= dz else (230, 190, 60) if at < 0.55 else (200, 70, 60)
                pygame.draw.line(c, shade(col, 0.55 if not active else 0.9), (rect.x + i, rect.y + 2), (rect.x + i, rect.bottom - 3))
        pygame.draw.rect(c, WHITE if active else (90, 90, 130), rect, 1)
        mx = rect.x + int(val * (w - 1))
        pygame.draw.rect(c, (255, 255, 255), (mx - 2, rect.y - 3, 4, rect.h + 6))


HALF_ = P.HALF
