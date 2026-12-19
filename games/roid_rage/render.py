"""ROID RAGE - drawing. Glowing vector-style line art on black; everything is generated in code."""
import math
import os
import random

import pygame

import game as G

CW, CH = G.W, G.H

CYAN = (70, 235, 255)
MAGENTA = (255, 80, 210)
YELLOW = (255, 230, 80)
WHITE = (255, 255, 255)
GREY = (150, 156, 180)
RED = (255, 90, 90)
GREEN = (110, 255, 130)
ORANGE = (255, 170, 60)
DARK = (8, 6, 22)
PCOL = G.Player.COLORS

ROCK_COL = (205, 228, 255)
GOLD_COL = (255, 215, 60)
FIRE_COL = (255, 115, 60)

PU_COL = {"shield": (140, 130, 255), "rapid": (255, 95, 95), "spread": (95, 255, 145), "laser": (255, 255, 95),
          "nuke": (255, 165, 60), "drone": (95, 225, 255), "life": (255, 255, 255)}
PU_ICON = {"shield": "S", "rapid": "R", "spread": "3", "laser": "L", "nuke": "N", "drone": "D", "life": "+"}
TIMED = [("t_shield", "shield", "SHD"), ("t_rapid", "rapid", "RPD"), ("t_spread", "spread", "SPR"),
         ("t_laser", "laser", "LSR"), ("t_drone", "drone", "DRN")]


_DIM = {}


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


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
            if len(self.txt) > 700:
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


def offsets(x, y, r):
    xs, ys = [0], [0]
    if x < r:
        xs.append(CW)
    elif x > CW - r:
        xs.append(-CW)
    if y < r:
        ys.append(CH)
    elif y > CH - r:
        ys.append(-CH)
    return [(ox, oy) for ox in xs for oy in ys]


def rot_pts(pts, ang, x, y, scale=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(x + (px * ca - py * sa) * scale, y + (px * sa + py * ca) * scale) for px, py in pts]


SHIP = [(14, 0), (-10, -9), (-5, 0), (-10, 9)]
SAUCER_HULL = [(-1.0, 0.1), (-0.55, 0.42), (0.55, 0.42), (1.0, 0.1), (0.6, -0.2), (-0.6, -0.2)]
SAUCER_DOME = [(-0.45, -0.2), (-0.3, -0.62), (0.0, -0.8), (0.3, -0.62), (0.45, -0.2)]


class Renderer:
    def __init__(self, font_path):
        self.fonts = Fonts(font_path)
        rng = random.Random(7)
        self.bg = pygame.Surface((CW, CH))
        self.bg.fill((3, 3, 12))
        for _ in range(130):
            v = rng.choice((40, 60, 90, 130))
            x, y = rng.randrange(CW), rng.randrange(CH)
            self.bg.fill((v, v, min(255, v + 30)), (x, y, 1, 1))
        for _ in range(8):
            self.bg.fill((170, 180, 230), (rng.randrange(CW), rng.randrange(CH), 2, 2))

    # ------------------------------------------------------------------ vector helpers
    @staticmethod
    def vpoly(c, col, pts, closed=True, fill=None, w=1):
        if fill is not None:
            pygame.draw.polygon(c, fill, pts)
        dim = _DIM.get(col)
        if dim is None:
            dim = _DIM[col] = shade(col, 0.4)
        pygame.draw.lines(c, dim, closed, pts, w + 3)
        pygame.draw.lines(c, col, closed, pts, w)

    @staticmethod
    def vcircle(c, col, x, y, r, w=1):
        pygame.draw.circle(c, shade(col, 0.34), (int(x), int(y)), int(r), w + 2)
        pygame.draw.circle(c, col, (int(x), int(y)), int(r), w)

    def rock_pts(self, r, x, y):
        out = []
        for a, f in r.verts:
            aa = a + r.ang
            out.append((x + math.cos(aa) * r.r * f, y + math.sin(aa) * r.r * f))
        return out

    def draw_rock(self, c, r, t):
        col = ROCK_COL
        if r.kind == "gold":
            col = shade(GOLD_COL, 0.75 + 0.25 * math.sin(t * 7))
        elif r.kind == "fire":
            col = shade(FIRE_COL, 0.75 + 0.25 * math.sin(t * 9 + r.ang))
        if r.flash > 0:
            col = WHITE
        for ox, oy in offsets(r.x, r.y, r.r * 1.2):
            pts = self.rock_pts(r, r.x + ox, r.y + oy)
            self.vpoly(c, col, pts, True, (6, 8, 20), 2)
            if r.kind == "fire" and r.size == 2:
                pygame.draw.circle(c, shade(FIRE_COL, 0.6), (int(r.x + ox), int(r.y + oy)), 5)

    def draw_ship(self, c, p, t):
        col = PCOL[p.i]
        blink = p.inv > 0 and p.t_shield <= 0 and int(t * 14) % 2 == 0
        for ox, oy in offsets(p.x, p.y, 30):
            x, y = p.x + ox, p.y + oy
            if not blink:
                pts = rot_pts(SHIP, p.ang, x, y)
                self.vpoly(c, col, pts, True, (6, 8, 20), 2)
                if p.thrusting:
                    f = 9 + random.random() * 8
                    fl = rot_pts([(-6, -4), (-6 - f, 0), (-6, 4)], p.ang, x, y)
                    pygame.draw.lines(c, ORANGE, False, fl, 2)
            if p.t_shield > 0 and (p.t_shield > 2 or int(t * 10) % 2 == 0):
                self.vcircle(c, PU_COL["shield"], x, y, 20 + math.sin(t * 8) * 1.5, 2)
            if p.warp_fx > 0:
                self.vcircle(c, WHITE, x, y, 10 + (0.5 - p.warp_fx) * 90, 1)
            for k in range(p.drones()):
                a = p.dang + k * math.tau / max(1, p.drones())
                dx, dy = x + math.cos(a) * 36, y + math.sin(a) * 36
                self.vpoly(c, PU_COL["drone"], [(dx, dy - 5), (dx + 4, dy), (dx, dy + 5), (dx - 4, dy)], True, (6, 8, 20))
        if p.beam:
            ca, sa = math.cos(p.ang), math.sin(p.ang)
            x0, y0 = p.x + ca * 14, p.y + sa * 14
            x1, y1 = p.x + ca * 560, p.y + sa * 560
            wob = 1 + random.random()
            for ox in (-CW, 0, CW):
                for oy in (-CH, 0, CH):
                    a, b = (x0 + ox, y0 + oy), (x1 + ox, y1 + oy)
                    if max(a[0], b[0]) < 0 or min(a[0], b[0]) > CW or max(a[1], b[1]) < 0 or min(a[1], b[1]) > CH:
                        continue
                    pygame.draw.line(c, shade(PU_COL["laser"], 0.35), a, b, int(7 * wob))
                    pygame.draw.line(c, PU_COL["laser"], a, b, 3)
                    pygame.draw.line(c, WHITE, a, b, 1)

    def draw_saucer(self, c, x, y, size, col, t, flash=False, core=False):
        col = WHITE if flash else col
        for ox, oy in offsets(x, y, size * 1.2):
            hull = [(x + ox + px * size, y + oy + py * size) for px, py in SAUCER_HULL]
            dome = [(x + ox + px * size, y + oy + py * size) for px, py in SAUCER_DOME]
            self.vpoly(c, col, hull, True, (6, 8, 20), 2)
            self.vpoly(c, col, dome, False, None, 2)
            if core:
                pygame.draw.circle(c, shade(RED, 0.7 + 0.3 * math.sin(t * 6)), (int(x + ox), int(y + oy - size * 0.35)), int(size * 0.16))
            for k in (-0.55, 0.0, 0.55):
                pygame.draw.circle(c, shade(col, 0.8), (int(x + ox + k * size), int(y + oy + 0.22 * size)), 2)

    def draw_pickup(self, c, it, t):
        if it.life < 3 and int(t * 8) % 2 == 0:
            return
        col = PU_COL[it.kind]
        for ox, oy in offsets(it.x, it.y, 40):
            x, y = it.x + ox, it.y + oy
            pts = [(x + math.cos(it.t * 2 + k * math.tau / 6) * 13, y + math.sin(it.t * 2 + k * math.tau / 6) * 13) for k in range(6)]
            self.vpoly(c, col, pts, True, (10, 10, 30))
            self.fonts.text(c, PU_ICON[it.kind], 12, col, (int(x), int(y) + 1), "mc", False)
            self.fonts.text(c, G.POWERUPS[it.kind][0], 8, col, (int(x), int(y) + 22), "mc")

    # ------------------------------------------------------------------ the playfield
    def draw(self, c, g, t):
        c.blit(self.bg, (0, 0))
        for r in g.rocks:
            self.draw_rock(c, r, t)
        for it in g.pickups:
            self.draw_pickup(c, it, t)
        for u in g.ufos:
            self.draw_saucer(c, u.x, u.y, u.r, (255, 120, 210) if not u.big else (255, 140, 140), t, u.flash > 0)
        b = g.boss
        if b:
            self.draw_saucer(c, b.x, b.y, b.r, (255, 90, 190), t, b.flash > 0, True)
        for bl in g.blasts:
            col = WHITE if bl.kind == "nuke" else FIRE_COL
            self.vcircle(c, col, bl.x, bl.y, bl.r, 4 if bl.kind == "nuke" else 2)
            if bl.kind == "nuke":
                self.vcircle(c, ORANGE, bl.x, bl.y, bl.r * 0.8, 2)
        for p in g.players:
            if p.alive:
                self.draw_ship(c, p, t)
        for bu in g.bullets:
            col = PCOL[bu.owner] if 0 <= bu.owner < len(PCOL) else WHITE
            for ox, oy in offsets(bu.x, bu.y, 8):
                x, y = bu.x + ox, bu.y + oy
                pygame.draw.line(c, shade(col, 0.5), (x, y), (x - bu.vx * 0.025, y - bu.vy * 0.025), 3)
                pygame.draw.circle(c, WHITE, (int(x), int(y)), max(2, int(bu.r - 0.5)))
        for e in g.ebullets:
            for ox, oy in offsets(e.x, e.y, 8):
                pygame.draw.circle(c, shade(RED, 0.4), (int(e.x + ox), int(e.y + oy)), 6)
                pygame.draw.circle(c, (255, 200, 200), (int(e.x + ox), int(e.y + oy)), 3)
        for pt in g.parts:
            k = pt.life / pt.max
            col = shade(pt.col, 0.3 + 0.7 * k)
            if pt.kind == "line":
                pygame.draw.line(c, col, (pt.x, pt.y), (pt.x - pt.vx * 0.06, pt.y - pt.vy * 0.06), 2)
            else:
                c.fill(col, (int(pt.x), int(pt.y), 2 if k > 0.4 else 1, 2 if k > 0.4 else 1))
        for q in g.popups:
            self.fonts.text(c, q[2], 8, q[4], (int(q[0]), int(q[1])), "mc")
        self.draw_hud(c, g, t)

    # ------------------------------------------------------------------ HUD
    def ship_icon(self, c, x, y, col, s=0.7):
        self.vpoly(c, col, rot_pts(SHIP, -math.pi / 2, x, y, s), True)

    def draw_hud(self, c, g, t):
        f = self.fonts
        for p in g.players:
            left = p.i == 0
            x = 14 if left else CW - 14
            anchor = "tl" if left else "tr"
            col = PCOL[p.i]
            f.text(c, p.name, 10, col, (x, 10), anchor)
            f.text(c, "%07d" % p.score, 14, WHITE, (x, 26), anchor)
            # bombs
            for k in range(p.bomb_max()):
                bx = x + k * 14 + 5 if left else x - k * 14 - 5
                full = k < p.bombs
                pygame.draw.circle(c, ORANGE if full else (70, 60, 50), (int(bx), 56), 5, 0 if full else 1)
            # warp charge
            wx = x if left else x - 60
            cd = 6.5 / (1 + 0.3 * p.n("warp"))
            frac = 1.0 if p.warp_cd <= 0 else 1 - p.warp_cd / cd
            pygame.draw.rect(c, (40, 44, 70), (wx, 68, 60, 4))
            pygame.draw.rect(c, WHITE if frac >= 1 else CYAN, (wx, 68, int(60 * frac), 4))
            f.text(c, "WARP", 8, GREY, (x, 75), anchor)
            # timed powerups
            yy = 90
            for attr, kind, label in TIMED:
                v = getattr(p, attr)
                if v > 0:
                    full = G.POWERUPS[kind][2] + (3 * p.n("shield") if kind == "shield" else 0)
                    bw = int(60 * min(1.0, v / full))
                    pygame.draw.rect(c, shade(PU_COL[kind], 0.25), (wx, yy, 60, 8))
                    pygame.draw.rect(c, PU_COL[kind], (wx, yy, bw, 8))
                    f.text(c, label, 8, WHITE, (wx + (3 if left else 57), yy), "tl" if left else "tr")
                    yy += 11
            if not p.alive:
                msg = "OUT" if p.dead_for_good else "RESPAWN %.0f" % max(0, p.respawn + 0.49)
                f.text(c, msg, 8, RED, (x, yy + 4), anchor)
        # centre block
        f.text(c, "WAVE %d" % g.wave, 12, GREY, (CW // 2, 8), "tc")
        f.text(c, "%08d" % g.score, 16, YELLOW, (CW // 2, 26), "tc")
        n = max(0, g.reserve)
        for k in range(min(n, 8)):
            self.ship_icon(c, CW // 2 - min(n, 8) * 9 + k * 18 + 9, 58, GREY, 0.55)
        if n > 8:
            f.text(c, "+%d" % (n - 8), 8, GREY, (CW // 2 + 82, 54), "tl")
        if g.mult > 1:
            f.text(c, "COMBO x%d" % g.mult, 10, ORANGE, (CW // 2, 70), "tc")
            pygame.draw.rect(c, ORANGE, (CW // 2 - 40, 84, int(80 * max(0, min(1, g.combo_t / 2.4))), 3))
        b = g.boss
        if b and not b.enter:
            w = 300
            x0 = CW // 2 - w // 2
            pygame.draw.rect(c, (60, 20, 50), (x0, 100, w, 8))
            pygame.draw.rect(c, MAGENTA, (x0, 100, int(w * max(0, b.hp) / b.mhp), 8))
            pygame.draw.rect(c, WHITE, (x0, 100, w, 8), 1)
            f.text(c, "MOTHERSHIP", 8, MAGENTA, (CW // 2, 112), "tc")
        # upgrade chips along the bottom
        for p in g.players:
            left = p.i == 0
            items = [(k, v) for k, v in p.up.items() if v > 0]
            for j, (k, v) in enumerate(items):
                x = 14 + j * 44 if left else CW - 14 - 44 - j * 44
                pygame.draw.rect(c, (20, 22, 44), (x, CH - 24, 40, 16))
                pygame.draw.rect(c, shade(PCOL[p.i], 0.6), (x, CH - 24, 40, 16), 1)
                f.text(c, "%s%d" % (G.UPGRADES[k][2], v), 8, WHITE, (x + 20, CH - 16), "mc", False)
        # banners
        if g.banner_t > 0 and g.banner_text:
            col = WHITE if "WARNING" not in g.banner_text else RED
            if int(t * 6) % 2 == 0 and "WARNING" in g.banner_text:
                col = YELLOW
            f.text(c, g.banner_text, 20, col, (CW // 2, 190), "mc")
            if g.summary and g.phase == "clear":
                s = g.summary
                f.text(c, "BONUS +%d" % s["bonus"], 12, YELLOW, (CW // 2, 224), "mc")

    # ------------------------------------------------------------------ upgrade screen
    @staticmethod
    def wrap(text, width):
        words, lines, cur = text.split(), [], ""
        for w in words:
            if len(cur) + len(w) + (1 if cur else 0) > width:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w) if cur else w
        if cur:
            lines.append(cur)
        return lines

    def draw_upgrade(self, c, g, cur, t):
        f = self.fonts
        c.blit(self.bg, (0, 0))
        f.text(c, "WAVE %d CLEARED - CHOOSE AN UPGRADE" % g.wave, 16, YELLOW, (CW // 2, 28), "tc")
        humans = [p for p in g.players if not p.cpu]
        for p in humans:
            i = p.i
            two = len(humans) == 2
            cw = 144 if two else 256
            gap = 8 if two else 24
            x0 = (i * 480 + (480 - (3 * cw + 2 * gap)) // 2) if two else (CW - (3 * cw + 2 * gap)) // 2
            col = PCOL[i]
            f.text(c, "%s PICK ONE" % p.name, 12, col, (x0 + (3 * cw + 2 * gap) // 2, 78), "tc")
            done = g.up_done[i]
            for k, key in enumerate(g.up_choices[i]):
                name, desc, icon, mx = G.UPGRADES[key]
                x = x0 + k * (cw + gap)
                y = 116
                h = 300
                sel = (k == cur[i]) and not done
                bgc = (30, 34, 70) if sel else (14, 16, 36)
                if done:
                    bgc = (10, 10, 22)
                pygame.draw.rect(c, bgc, (x, y, cw, h))
                pygame.draw.rect(c, col if sel else (70, 76, 120), (x, y, cw, h), 3 if sel else 1)
                ic = col if not done else (60, 64, 90)
                self.vcircle(c, ic, x + cw // 2, y + 56, 34, 2)
                f.text(c, icon, 14 if two else 18, ic, (x + cw // 2, y + 56), "mc")
                for j, line in enumerate(self.wrap(name, 10 if two else 16)):
                    f.text(c, line, 10, WHITE if not done else GREY, (x + cw // 2, y + 112 + j * 16), "tc")
                for j, line in enumerate(self.wrap(desc, 14 if two else 24)):
                    f.text(c, line, 8, (200, 206, 230) if not done else GREY, (x + cw // 2, y + 166 + j * 14), "tc")
                have = p.n(key)
                f.text(c, ("OWNED x%d" % have) if have else "NEW", 8, GREEN if not have else YELLOW, (x + cw // 2, y + h - 38), "tc")
                f.text(c, "MAX %d" % mx, 8, GREY, (x + cw // 2, y + h - 20), "tc")
            if done:
                f.text(c, "READY!", 16, GREEN, (x0 + (3 * cw + 2 * gap) // 2, 440), "tc")
            else:
                f.text(c, "LEFT / RIGHT  CHOOSE     FIRE  PICK", 8, GREY, (x0 + (3 * cw + 2 * gap) // 2, 440), "tc")
        if any(p.cpu for p in g.players):
            f.text(c, "THE CPU WINGMAN PICKED ITS OWN UPGRADE", 8, GREY, (CW // 2, 490), "tc")

    # ------------------------------------------------------------------ title backdrop
    def title_bg(self, c, rocks, t):
        c.blit(self.bg, (0, 0))
        for r in rocks:
            self.draw_rock(c, r, t)
