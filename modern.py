"""The MODERN DARK and MODERN LIGHT themes.

The other themes are drawn small and scaled up, which is what makes them chunky. These queue their shapes to be
drawn at the screen's real resolution (in the same queue as the text, so later things cover earlier ones) to
keep corners and letters smooth.  All positions are in the launcher's 480 x 270 canvas units.
"""
import os
import time

import pygame

# (regular, bold, size adjustment): Windows, then what Raspberry Pi OS ships.  Named by file, because asking
# pygame for "segoeui" can hand back the thin variant, which is hard to read across a room.
DEJAVU = "/usr/share/fonts/truetype/dejavu/"
LIBERATION = "/usr/share/fonts/truetype/liberation/"
FONTS = [
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/seguisb.ttf", 1.0),
    (DEJAVU + "DejaVuSans.ttf", DEJAVU + "DejaVuSans-Bold.ttf", 0.86),
    (LIBERATION + "LiberationSans-Regular.ttf", LIBERATION + "LiberationSans-Bold.ttf", 0.92),
]
SIZES = dict(big=20, med=12, small=10, tiny=8.5)
BOLD = {"big"}
ROWS = 8

_shapes = {}


def font(key, px):
    for regular, bold, scale in FONTS:
        path = bold if key in BOLD else regular
        if os.path.exists(path):
            return pygame.font.Font(path, max(6, round(px * scale)))
    return pygame.font.Font(None, round(px * 1.25))


def _solid(w, h, radius, colour):
    """A smooth rounded rectangle of one colour: its outline is drawn three times too big, then shrunk."""
    n = 3
    big = pygame.Surface((w * n, h * n), pygame.SRCALPHA)
    big.fill((255, 255, 255, 0))                 # so shrinking does not drag black into the corners
    pygame.draw.rect(big, (255, 255, 255, 255), big.get_rect(), border_radius=radius * n)
    img = pygame.transform.smoothscale(big, (w, h))
    img.fill((0, 0, 0, 2), special_flags=pygame.BLEND_RGBA_ADD)    # shrinking leaves it a hair see-through
    img.fill(colour, special_flags=pygame.BLEND_RGBA_MULT)
    return img


def _shape(w, h, radius, fill, border):
    key = (w, h, radius, fill, border)
    img = _shapes.get(key)
    if img is None:
        if len(_shapes) > 120:
            _shapes.clear()
        if border:
            edge = max(1, radius // 9)
            img = _solid(w, h, radius, border)
            if w > 2 * edge and h > 2 * edge:
                img.blit(_solid(w - 2 * edge, h - 2 * edge, max(0, radius - edge), fill), (edge, edge))
        else:
            img = _solid(w, h, radius, fill)
        _shapes[key] = img
    return img


def _place(rect, ox, oy, S):
    x, y, w, h = rect
    return int(ox + x * S), int(oy + y * S), max(1, round(w * S)), max(1, round(h * S))


def rect(app, area, fill, radius=4, border=None):
    """Queue a rounded rectangle."""
    area = tuple(area)

    def op(d, ox, oy, S):
        x, y, w, h = _place(area, ox, oy, S)
        d.blit(_shape(w, h, round(radius * S), tuple(fill), tuple(border) if border else None), (x, y))
    app.texts.append((None, op))


def card(app, area, radius=8):
    """A panel with a soft shadow under it."""
    th, r = app.th, pygame.Rect(area)
    rect(app, (r.x - 1, r.y + 1, r.w + 2, r.h + 2), (0, 0, 0, th["drop"] // 2), radius + 1)
    rect(app, (r.x, r.y + 1, r.w, r.h + 1), (0, 0, 0, th["drop"]), radius)
    rect(app, r, th["panel"], radius, th["border"])


def picture(app, surf, area, radius=5):
    """Queue a cover picture with rounded corners.  Its pixel art is kept sharp."""
    area = tuple(area)

    def op(d, ox, oy, S):
        x, y, w, h = _place(area, ox, oy, S)
        key = ("picture", id(surf), w, h)
        img = _shapes.get(key)
        if img is None:
            img = pygame.Surface((w, h), pygame.SRCALPHA)
            img.blit(pygame.transform.scale(surf, (w, h)), (0, 0))
            img.blit(_shape(w, h, round(radius * S), (255, 255, 255, 255), None), (0, 0),
                     special_flags=pygame.BLEND_RGBA_MIN)
            _shapes[key] = img
        d.blit(img, (x, y))
    app.texts.append((None, op))


def shade(app):
    """Fade everything queued so far, behind a pop-up."""
    alpha = app.th["shade"]

    def op(d, ox, oy, S):
        x, y, w, h = _place((0, 0, 480, 270), ox, oy, S)
        veil = pygame.Surface((w, h), pygame.SRCALPHA)
        veil.fill((8, 10, 18, alpha))
        d.blit(veil, (x, y))
    app.texts.append((None, op))


# ----------------------------------------------------------------------------- the main screen
def draw_title(app):
    th = app.th
    rect(app, (14, 11, 4, 19), th["accent"], 2)
    app.text(app.title_raw, app.f_big, th["title"], (25, 20 - app.f_big.get_height() / 2))
    clock = time.strftime("%I:%M %p").lstrip("0")
    app.text(clock, app.f_small, th["dim"], (466 - app.f_small.size(clock)[0], 20 - app.f_small.get_height() / 2))


def draw_list(app):
    th, n = app.th, len(app.games)
    card(app, (12, 38, 190, 200))
    if not n:
        app.centered_at("No games found", app.f_med, th["text"], 107, 125)
        return
    app.top = max(0, min(app.top, n - ROWS))
    app.top = min(app.top, app.sel)
    app.top = max(app.top, app.sel - ROWS + 1)
    for row in range(min(ROWS, n)):
        i = app.top + row
        y = 43 + row * 24
        chosen = i == app.sel
        if chosen:
            rect(app, (17, y, 180, 22), th["sel_fill"], 6)
        name = app.fit(app.games[i].title, app.f_med, 158)
        app.text(name, app.f_med, th["text_sel"] if chosen else th["text"],
                 (27, y + 11 - app.f_med.get_height() / 2))
    if n > ROWS:                                                # thin scroll bar
        length = 190 * ROWS / n
        rect(app, (198, 43 + (190 - length) * app.top / (n - ROWS), 2, length), th["dim"], 1)


def draw_details(app, plays_of):
    th = app.th
    card(app, (210, 38, 258, 200))
    if not app.games:
        return
    g = app.games[app.sel]
    picture(app, app.build_cover(g), (218, 46, 242, 112))
    app.text(app.fit(g.title, app.f_big, 242), app.f_big, th["title"], (219, 162))
    y = 162 + app.f_big.get_linesize()
    for line in app.wrap(g.desc or "No description.", app.f_small, 240, 2):
        app.text(line, app.f_small, th["body"], (219, y))
        y += app.f_small.get_linesize()
    plays = plays_of(g)
    badge = "Played %dx" % plays if plays else "New"
    colour = th["accent"] if plays else th["new"]
    w = app.f_tiny.size(badge)[0] + 12
    rect(app, (219, 217, w, 14), th["panel"], 7, colour)
    app.text(badge, app.f_tiny, colour, (225, 224 - app.f_tiny.get_height() / 2))


def draw_footer(app, hint):
    th, n = app.th, len(app.games)
    y = 254 - app.f_small.get_height() / 2
    if app.notice[1] > time.time():
        app.centered(app.fit(app.notice[0].capitalize(), app.f_small, 450), app.f_small, th["warn"], y)
        return
    app.text(hint, app.f_small, th["dim"], (16, y))
    if n:
        counter = "%d / %d" % (app.sel + 1, n)
        app.text(counter, app.f_small, th["dim"], (464 - app.f_small.size(counter)[0], y))
