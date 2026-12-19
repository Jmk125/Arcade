"""Pool table drawing on a 960x540 canvas (scaled up by the app with nearest-neighbour)."""
import math
import os
import random

import pygame

import physics as P
from physics import R
W, H = int(P.W), int(P.H)

CW, CH = 960, 540
FR = 52                                   # thickness of the wooden frame around the cloth
OX, OY = 130, 118                       # canvas position of the playing surface's top-left corner

WHITE = (240, 240, 250)
YELLOW = (255, 225, 90)
MAGENTA = (255, 80, 200)
CYAN = (90, 225, 255)
DIM = (150, 160, 210)
PLAYER_COLORS = [(110, 160, 255), (255, 120, 120)]

CLOTHS = [("GREEN", (28, 112, 66)), ("BLUE", (28, 86, 150)), ("RED", (140, 38, 52)), ("PURPLE", (92, 48, 128))]
BALL_COL = {1: (245, 205, 40), 2: (40, 80, 200), 3: (220, 50, 40), 4: (110, 50, 150),
            5: (240, 120, 30), 6: (30, 150, 70), 7: (130, 30, 40), 8: (25, 25, 30)}


class Fonts:
    def __init__(self, path):
        self.path = path if os.path.exists(path) else None
        self.cache = {}
        self.txt = {}

    def get(self, size):
        f = self.cache.get(size)
        if f is None:
            f = self.cache[size] = pygame.font.Font(self.path, size)
        return f

    def text(self, surf, s, size, color, pos, anchor="tl", shadow=True):
        key = (s, size, color)
        pair = self.txt.get(key)
        if pair is None:
            if len(self.txt) > 600:
                self.txt.clear()
            f = self.get(size)
            pair = self.txt[key] = (f.render(s, False, color), f.render(s, False, (0, 0, 0)))
        img, dark = pair
        r = img.get_rect()
        setattr(r, {"tl": "topleft", "tc": "midtop", "tr": "topright", "mc": "center", "ml": "midleft"}[anchor], pos)
        if shadow:
            surf.blit(dark, r.move(1, 1))
        surf.blit(img, r)
        return r


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def ball_color(n):
    return BALL_COL[n if n < 9 else n - 8]


class Renderer:
    def __init__(self, font_path):
        self.fonts = Fonts(font_path)
        self.sprites = {}
        self.minis = {}
        self.tables = {}
        self.shadow = pygame.Surface((int(2 * R) + 2, int(2 * R) + 2), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (0, 0, 0, 70), (0, 0, int(2 * R), int(2 * R)))
        self.build_sprites()

    # ---- ball sprites ------------------------------------------------------------------------
    def build_sprites(self):
        S = 34
        for n in range(0, 16):
            big = pygame.Surface((S * 4, S * 4), pygame.SRCALPHA)
            c = S * 2
            r = int(R * 4)
            if n == 0:
                pygame.draw.circle(big, (246, 244, 236), (c, c), r)
            elif n < 9:
                pygame.draw.circle(big, ball_color(n), (c, c), r)
            else:
                pygame.draw.circle(big, (246, 244, 236), (c, c), r)
                band = pygame.Surface((S * 4, S * 4), pygame.SRCALPHA)
                pygame.draw.circle(band, ball_color(n), (c, c), r)
                big.blit(band, (0, c - 34), (0, c - 34, S * 4, 68))
            if n:
                pygame.draw.circle(big, (246, 244, 236), (c, c), 38)
            sm = pygame.transform.smoothscale(big, (S, S))
            # fake sphere lighting, per pixel
            for y in range(S):
                for x in range(S):
                    col = sm.get_at((x, y))
                    if col.a == 0:
                        continue
                    nx = (x + 0.5 - S / 2) / R
                    ny = (y + 0.5 - S / 2) / R
                    d2 = nx * nx + ny * ny
                    nz = math.sqrt(max(0.0, 1 - min(1.0, d2)))
                    lit = nx * -0.45 + ny * -0.55 + nz * 0.70
                    k = 0.50 + 0.62 * max(0.0, lit)
                    spec = max(0.0, lit - 0.82) * 4.2
                    sm.set_at((x, y), (min(255, int(col.r * k + 255 * spec)), min(255, int(col.g * k + 255 * spec)),
                                       min(255, int(col.b * k + 255 * spec)), col.a))
            if n:
                f = self.fonts.get(8)
                img = f.render(str(n), False, (20, 20, 30))
                sm.blit(img, img.get_rect(center=(S // 2, S // 2 + 1)))
            self.sprites[n] = sm
            self.minis[n] = pygame.transform.smoothscale(sm, (14, 14))

    def draw_ball(self, c, b, scale=1.0):
        sp = self.sprites[b.n]
        if scale < 0.99:
            s = max(2, int(34 * scale))
            sp = pygame.transform.scale(sp, (s, s))
        c.blit(sp, sp.get_rect(center=(int(OX + b.x), int(OY + b.y))))

    # ---- the table itself ------------------------------------------------------------------------
    def table(self, idx):
        t = self.tables.get(idx)
        if t:
            return t
        cloth = CLOTHS[idx][1]
        s = pygame.Surface((CW, CH))
        # room
        s.fill((14, 10, 26))
        for y in range(0, CH, 4):
            pygame.draw.line(s, shade((22, 16, 40), 0.7 + 0.5 * y / CH), (0, y), (CW, y), 4)
        rng = random.Random(3)
        for _ in range(60):
            s.set_at((rng.randrange(CW), rng.randrange(CH)), (90, 90, 140))
        # wooden frame
        outer = pygame.Rect(OX - FR, OY - FR, W + 2 * FR, H + 2 * FR)
        pygame.draw.rect(s, (70, 40, 22), outer.move(0, 4), border_radius=14)
        pygame.draw.rect(s, (92, 54, 30), outer, border_radius=14)
        pygame.draw.rect(s, (136, 86, 48), outer.inflate(-6, -6), border_radius=12)
        for k in range(0, FR - 14, 3):                       # wood grain
            pygame.draw.rect(s, (126 - k // 2, 78 - k // 3, 44), outer.inflate(-10 - k * 2, -10 - k * 2), 1, border_radius=10)
        pygame.draw.rect(s, (110, 66, 36), outer.inflate(-2 * FR + 22, -2 * FR + 22), border_radius=6)
        pygame.draw.rect(s, (44, 24, 14), outer, 3, border_radius=14)
        # diamonds
        for i in range(1, 8):
            if i == 4:
                continue
            x = OX + W * i / 8
            for yy in (OY - 31, OY + H + 31):
                pygame.draw.polygon(s, (235, 225, 190), [(x, yy - 4), (x + 3, yy), (x, yy + 4), (x - 3, yy)])
        for i in range(1, 4):
            y = OY + H * i / 4
            for xx in (OX - 31, OX + W + 31):
                pygame.draw.polygon(s, (235, 225, 190), [(xx, y - 4), (xx + 4, y), (xx, y + 3 + 1), (xx - 4, y)])
        # cushions + cloth
        cush = pygame.Rect(OX - 11, OY - 11, W + 22, H + 22)
        pygame.draw.rect(s, shade(cloth, 0.62), cush)
        pygame.draw.rect(s, shade(cloth, 0.45), cush, 2)
        surf = pygame.Rect(OX, OY, W, H)
        pygame.draw.rect(s, cloth, surf)
        for y in range(0, H, 2):                                    # soft light across the cloth
            k = 0.92 + 0.14 * math.sin(math.pi * y / H)
            pygame.draw.line(s, shade(cloth, k), (OX, OY + y), (OX + W - 1, OY + y), 2)
        rng = random.Random(9)
        for _ in range(900):
            x, y = rng.randrange(W), rng.randrange(H)
            s.set_at((OX + x, OY + y), shade(cloth, rng.choice((0.9, 1.1, 1.18))))
        # head string and spot
        pygame.draw.line(s, shade(cloth, 1.25), (OX + P.HEAD_X, OY + 4), (OX + P.HEAD_X, OY + H - 4), 1)
        pygame.draw.circle(s, shade(cloth, 1.35), (int(OX + P.HEAD_X), int(OY + H / 2)), 2)
        pygame.draw.circle(s, shade(cloth, 1.35), (int(OX + P.FOOT[0]), int(OY + H / 2)), 2)
        # pockets
        for px, py, pr in P.POCKETS:
            cx, cy = int(OX + px), int(OY + py)
            vr = int(pr - 8)
            pygame.draw.circle(s, (40, 24, 14), (cx, cy), vr + 6)
            pygame.draw.circle(s, (66, 40, 24), (cx, cy), vr + 4, 2)
            pygame.draw.circle(s, (6, 4, 8), (cx, cy), vr)
            pygame.draw.circle(s, (24, 16, 22), (cx, cy), vr, 2)
        self.tables[idx] = s
        return s

    # ---- the whole play screen ----------------------------------------------------------------------------
    def draw(self, c, m, cloth=0, guide=0, t=0.0, hud=True):
        c.blit(self.table(cloth), (0, 0))
        w = m.world
        balls = [b for b in w.balls if b.state != 2]
        for b in balls:
            if b.state == 0:
                c.blit(self.shadow, (int(OX + b.x - R + 2), int(OY + b.y - R + 4)))
        for b in balls:
            if b.state == 1:
                self.draw_ball(c, b, max(0.15, 1 - b.t / 0.35))
            else:
                self.draw_ball(c, b)
        cue = w.cue
        ph = m.phase
        human_aim = ph in ("aim", "spin", "power")
        if human_aim and cue.state == 0:
            self.draw_guide(c, m, guide)
            self.draw_stick(c, m, ph)
        elif ph == "cpu" and cue.state == 0:
            if m.cpu_t > 0.7 or not m.plan.get("place"):
                self.draw_stick(c, m, ph)
        elif ph == "place" and cue.state == 0:
            r = 22 + int(3 * math.sin(t * 8))
            pygame.draw.circle(c, YELLOW, (int(OX + cue.x), int(OY + cue.y)), r, 2)
            if m.break_shot:
                pygame.draw.line(c, YELLOW, (OX + P.HEAD_X, OY), (OX + P.HEAD_X, OY + H), 1)
        if not hud:
            return
        self.draw_hud(c, m)
        self.draw_side(c, m)
        self.draw_help(c, m)
        if m.msg_t > 0 and ph in ("result", "roll", "place", "aim", "cpu"):
            self.draw_banner(c, m)

    def draw_guide(self, c, m, guide):
        """guide: 0 EASY (ghost ball + both ball paths), 1 MEDIUM (dotted line + ghost ball), 2 HARD (a dashed line that stops short of the contact), 3 OFF."""
        if guide >= 3:
            return
        cue = m.cue
        tt, tb, gx, gy = P.first_contact(cue.x, cue.y, m.angle, m.world.balls)
        dx, dy = math.cos(m.angle), math.sin(m.angle)
        if guide == 2:
            end = max(0.0, tt * 0.6 - 20)
            d = 14.0
            while d < end:
                x0, y0 = OX + cue.x + dx * d, OY + cue.y + dy * d
                pygame.draw.line(c, (255, 255, 255), (int(x0), int(y0)), (int(x0 + dx * 7), int(y0 + dy * 7)), 2)
                d += 15
            return
        for i in range(2, int(tt // 9)):
            pygame.draw.rect(c, (255, 255, 255), (int(OX + cue.x + dx * i * 9) - 1, int(OY + cue.y + dy * i * 9) - 1, 2, 2))
        pygame.draw.circle(c, (255, 255, 255), (int(OX + gx), int(OY + gy)), int(R), 1)
        if guide == 1:
            return
        pygame.draw.circle(c, (255, 255, 255), (int(OX + gx), int(OY + gy)), int(R), 1)
        if tb is not None:
            ux, uy = tb.x - gx, tb.y - gy
            d = math.hypot(ux, uy) or 1
            ux, uy = ux / d, uy / d
            for i in range(1, 9):
                pygame.draw.rect(c, YELLOW, (int(OX + tb.x + ux * i * 8) - 1, int(OY + tb.y + uy * i * 8) - 1, 3, 3))
            dot = dx * ux + dy * uy
            tx, ty = dx - dot * ux, dy - dot * uy
            tl = math.hypot(tx, ty)
            if tl > 0.05:
                tx, ty = tx / tl, ty / tl
                for i in range(1, 5):
                    pygame.draw.rect(c, CYAN, (int(OX + gx + tx * i * 8) - 1, int(OY + gy + ty * i * 8) - 1, 2, 2))

    def draw_stick(self, c, m, ph):
        cue = m.cue
        a = m.angle
        pull = m.power_val * 55 if ph in ("power", "cpu") else 0
        bx, by = -math.cos(a), -math.sin(a)
        x0 = OX + cue.x + bx * (R + 4 + pull)
        y0 = OY + cue.y + by * (R + 4 + pull)
        px, py = -by, bx
        segs = [(0, 8, (240, 240, 250), 3), (8, 22, (60, 160, 220), 5), (22, 200, (214, 164, 96), 6), (200, 215, (30, 30, 40), 7), (215, 300, (60, 36, 24), 8)]
        for s0, s1, col, wd in segs:
            p0 = (x0 + bx * s0, y0 + by * s0)
            p1 = (x0 + bx * s1, y0 + by * s1)
            pts = [(p0[0] + px * wd / 2, p0[1] + py * wd / 2), (p1[0] + px * wd / 2, p1[1] + py * wd / 2),
                   (p1[0] - px * wd / 2, p1[1] - py * wd / 2), (p0[0] - px * wd / 2, p0[1] - py * wd / 2)]
            pygame.draw.polygon(c, col, pts)

    # ---- HUD pieces ------------------------------------------------------------------------------------------
    def draw_hud(self, c, m):
        f = self.fonts
        for i, pl in enumerate(m.players):
            x = 20 + i * 470
            cur = (i == m.cur and m.phase != "gameover")
            r = pygame.Rect(x, 6, 450, 56)
            pygame.draw.rect(c, (6, 4, 18), r)
            pygame.draw.rect(c, PLAYER_COLORS[i] if cur else (60, 60, 100), r, 2 if not cur else 3)
            f.text(c, ("> " if cur else "") + pl["name"], 16, PLAYER_COLORS[i] if cur else (150, 155, 190), (x + 12, 12))
            g = pl["group"]
            lab = "OPEN TABLE" if g is None else g.upper() + "S"
            f.text(c, lab, 8, YELLOW if g else DIM, (x + 438, 14), "tr")
            if g:
                nums = list(range(1, 8)) if g == "solid" else list(range(9, 16))
                nums.append(8)
                on = {b.n for b in m.world.balls if b.state == 0}
                for k, n in enumerate(nums):
                    sp = self.minis[n]
                    if n not in on:
                        sp = sp.copy()
                        sp.fill((255, 255, 255, 50), special_flags=pygame.BLEND_RGBA_MULT)
                    c.blit(sp, (x + 12 + k * 22, 36))
            else:
                f.text(c, "FIRST BALL IN PICKS SIDE" if not m.break_shot else "BREAK THE RACK!", 8, DIM, (x + 12, 38))

    def draw_side(self, c, m):
        f = self.fonts
        # spin dial
        cx, cy, rr = 40, 220, 28
        f.text(c, "SPIN", 8, CYAN, (cx, 160), "tc")
        sp = pygame.transform.scale(self.sprites[0], (rr * 2, rr * 2))
        c.blit(sp, sp.get_rect(center=(cx, cy)))
        pygame.draw.line(c, (170, 170, 180), (cx - rr + 4, cy), (cx + rr - 4, cy), 1)
        pygame.draw.line(c, (170, 170, 180), (cx, cy - rr + 4), (cx, cy + rr - 4), 1)
        dx = int(cx + m.spin_b * (rr - 8))
        dy = int(cy - m.spin_a * (rr - 8))
        pygame.draw.circle(c, (220, 30, 40), (dx, dy), 5)
        pygame.draw.circle(c, (255, 200, 200), (dx - 1, dy - 1), 2)
        lab = []
        if m.spin_a > 0.25:
            lab.append("FOLLOW")
        elif m.spin_a < -0.25:
            lab.append("DRAW")
        if m.spin_b > 0.25:
            lab.append("RIGHT")
        elif m.spin_b < -0.25:
            lab.append("LEFT")
        for i, word in enumerate(lab or ["CENTER"]):
            f.text(c, word, 8, YELLOW if lab else DIM, (cx, cy + rr + 10 + i * 12), "tc")
        if m.phase == "spin":
            pygame.draw.circle(c, YELLOW, (cx, cy), rr + 3, 2)
        # power meter
        x, y0, wd, ht = 898, 140, 32, 300
        f.text(c, "POWER", 8, CYAN, (x + wd // 2, 118), "tc")
        pygame.draw.rect(c, (6, 4, 18), (x - 4, y0 - 4, wd + 8, ht + 8))
        for k in range(ht):
            frac = 1 - k / ht
            col = (int(60 + 195 * min(1, frac * 2)), int(220 - 170 * max(0, frac - 0.5) * 2), 60)
            pygame.draw.line(c, shade(col, 0.30), (x, y0 + k), (x + wd - 1, y0 + k))
        p = m.power_val if m.phase in ("power", "cpu") else (m.last_shot[1] if (m.last_shot and m.phase in ("roll", "result")) else 0.0)
        fill = int(ht * p)
        for k in range(ht - fill, ht):
            frac = 1 - k / ht
            col = (int(60 + 195 * min(1, frac * 2)), int(220 - 170 * max(0, frac - 0.5) * 2), 60)
            pygame.draw.line(c, col, (x, y0 + k), (x + wd - 1, y0 + k))
        pygame.draw.rect(c, WHITE, (x - 4, y0 - 4, wd + 8, ht + 8), 2)
        if m.phase in ("power", "cpu"):
            pygame.draw.rect(c, WHITE, (x - 8, y0 + ht - fill - 2, wd + 16, 4))
        f.text(c, f"{int(p * 100)}%", 8, WHITE, (x + wd // 2, y0 + ht + 14), "tc")

    def draw_help(self, c, m):
        lines = m.help_lines()
        f = self.fonts
        if not lines or not lines[0][0]:
            return
        y = 526
        total = "   ".join(s for s, _ in lines)
        x = CW // 2 - len(total) * 4
        for s, bold in lines:
            r = f.text(c, s, 8, YELLOW if bold else DIM, (x, y))
            x = r.right + 24

    def draw_banner(self, c, m):
        f = self.fonts
        w = 560
        h = 86 if m.msg2 else 56
        r = pygame.Rect(OX + W // 2 - w // 2, OY + H // 2 - h // 2, w, h)
        bg = pygame.Surface(r.size, pygame.SRCALPHA)
        bg.fill((4, 2, 14, 210))
        c.blit(bg, r)
        foul = m.msg.startswith("FOUL")
        pygame.draw.rect(c, (255, 90, 90) if foul else YELLOW, r, 2)
        f.text(c, m.msg, 16, (255, 120, 120) if foul else YELLOW, (r.centerx, r.y + 14), "tc")
        if m.msg2:
            f.text(c, m.msg2, 8, WHITE, (r.centerx, r.y + 52), "tc")
