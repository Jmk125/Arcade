"""The player fighter: closed solid parts, with the markings built into the surfaces.

x is right, y up, z forward.  ship() returns view.py's face format.  If the engines or cannons move,
move the exhaust (flight_art.jets, all_range.exhaust) and mounts.muzzle_offset with them.
"""
import math

GLASS, GLASS_LIGHT, GLASS_DEEP = (70, 202, 246), (160, 232, 255), (42, 140, 204)
NAVY, NAVY_LIGHT, LAMP, ORANGE = (38, 49, 83), (58, 72, 112), (97, 252, 255), (255, 107, 55)


MUZZLE_X, MUZZLE = 2.6, (0.0, 2.0)        # cannon tips: x, then (y, z)


def _face(points, colour, inside):
    """One face, wound so it points away from `inside`."""
    pts = []
    for p in points:                                    # drop repeated corners (where a ring narrows to a point)
        if not pts or math.dist(p, pts[-1]) > 1e-6:
            pts.append(p)
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) <= 1e-6:
        pts.pop()
    if len(pts) < 3:
        return []
    n, mid = [0.0, 0.0, 0.0], [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    for a, b in zip(pts, pts[1:] + pts[:1]):            # Newell's method, safe for any polygon
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    if sum(n[i] * (mid[i] - inside[i]) for i in range(3)) < 0:
        pts.reverse()
    return [(pts, colour, False)]


def loft(rings, colours, caps=(True, True)):
    """Skin a run of cross-sections.  `colours` has one entry per segment: a colour, or one per side."""
    out, n = [], len(rings[0])
    centre = lambda pts: [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        inside = centre(a + b)
        for i in range(n):
            j = (i + 1) % n
            colour = colours[k][i] if isinstance(colours[k], list) else colours[k]
            out += _face([a[i], a[j], b[j], b[i]], colour, inside)
    first = colours[0][0] if isinstance(colours[0], list) else colours[0]
    last = colours[-1][0] if isinstance(colours[-1], list) else colours[-1]
    if caps[0]:
        out += _face(rings[0], first, centre(rings[1]))
    if caps[1]:
        out += _face(rings[-1], last, centre(rings[-2]))
    return out


def tube(x, y, z, r, sides=8):
    return [(x + r * math.cos((i + .5) * math.tau / sides), y + r * math.sin((i + .5) * math.tau / sides), z)
            for i in range(sides)]


def blade(x, y, lead, trail, thick):
    """A wing or fin cross-section: a flat diamond from leading edge to trailing edge."""
    mid = lead + (trail - lead) * .4
    return [(x, y, lead), (x, y + thick / 2, mid), (x, y, trail), (x, y - thick / 2, mid)]


def diamond(z, w, top, bottom):
    """Fuselage section: the original's four-sided hull with the edges just taken off."""
    return [(0, top, z), (w * .62, top * .55, z), (w, .2, z), (w * .55, -bottom * .7, z),
            (0, -bottom, z), (-w * .55, -bottom * .7, z), (-w, .2, z), (-w * .62, top * .55, z)]


def pod(x, z, grow=1.0):
    """Engine box section, with chamfered corners.  Side 0 is the top."""
    w, h, c, y = .99 * grow, .98 * grow, .2, -.1
    return [(x - w + c, y + h, z), (x + w - c, y + h, z), (x + w, y + h - c, z), (x + w, y - h + c, z),
            (x + w - c, y - h, z), (x - w + c, y - h, z), (x - w, y - h + c, z), (x - w, y + h - c, z)]


def pane(z, w, base, peak):
    """Canopy section: two sloping side windows and a flat roof window."""
    return [(-w, base, z), (-w * .5, peak, z), (w * .5, peak, z), (w, base, z)]


def panel(corners, colour, stripe, thick):
    """A solid fin facing the camera behind.  Corners: inner foot, outer foot, outer tip, inner tip.
    The flash on its back is cut into the face itself, not stuck on top."""
    front = [(x, y, z + thick / 2) for x, y, z in corners]
    a, b, c, d = back = [(x, y, z - thick / 2) for x, y, z in corners]
    inside = [sum(p[i] for p in front + back) / 8 for i in range(3)]
    lerp = lambda p, q, k: tuple(p[i] + (q[i] - p[i]) * k for i in range(3))
    top, high, low = lerp(d, c, .75), lerp(a, d, .74), lerp(a, d, .22)
    out = _face(front, colour, inside)
    for i in range(4):
        j = (i + 1) % 4
        edge = [front[i], front[j], back[j], back[i]]
        out += _face(edge, colour, inside)
    out += _face([high, d, top], colour, inside) + _face([low, high, top], stripe, inside)
    return out + _face([a, b, c, top, low], colour, inside)


def ship(body, trim):
    m = []
    # long pointed nose into a short, deep tail
    m += loft([diamond(7.2, .02, .04, .02), diamond(3.4, .72, .9, .58), diamond(.4, 1.3, 1.65, 1.0),
               diamond(-3.5, 1.5, 1.45, 1.1)], [body, body, body])

    # one canopy: windscreen, roof and the big sloping rear window seen from behind
    m += loft([pane(3.0, .06, .9, .94), pane(.9, .95, 1.15, 2.1), pane(-.9, .95, 1.25, 2.05),
               pane(-3.55, 1.25, .75, 1.05)],
              [[GLASS_DEEP, GLASS_LIGHT, GLASS, NAVY], [GLASS_DEEP, GLASS_LIGHT, GLASS_DEEP, NAVY],
               [NAVY, GLASS, NAVY, NAVY]])

    # tail panel with the orange strip
    m += loft([pane(-3.45, 1.45, -.15, .72), pane(-4.0, 1.4, -.05, .66)], [NAVY])
    m += loft([pane(-3.98, .8, .2, .42), pane(-4.16, .8, .2, .42)], [ORANGE])

    for s in (-1, 1):
        # wide drooping delta wing: red chevron on top, navy underneath
        under = [NAVY, NAVY]
        wing = [blade(s * 1.0, .1, 2.0, -3.4, 1.3), blade(s * 4.1, -.62, -.45, -3.66, .94),
                blade(s * 5.4, -.95, -1.45, -3.8, .8), blade(s * 7.6, -1.5, -2.9, -4.0, .6)]
        tops = [[body, body], [trim, trim], [body, NAVY]]
        if s < 0:                                        # the mirrored side runs its faces the other way
            sides = [[t[0], t[1], *under] for t in tops]
        else:
            sides = [[t[0], t[1], *under] for t in tops]
        m += loft(wing, sides)
        # big red wingtip fin with its light, the same outline as the original's
        m += panel([(s * 5.0, -.85, -2.7), (s * 7.65, -1.6, -3.9), (s * 8.05, 2.6, -4.65), (s * 6.8, 2.6, -4.3)],
                   trim, body, .4)
        m += loft([tube(s * 7.42, 2.72, -4.45, .2, 6), tube(s * 7.42, 2.72, -4.46, .2, 6)], [LAMP])
        m += loft([blade(s * 6.75, 2.72, -4.0, -4.85, .28), blade(s * 8.1, 2.72, -4.25, -5.0, .28)], [LAMP])
        # boxy engine: navy sides, red lid, recessed exhaust
        x = s * 2.4
        lid = [trim, trim, NAVY, NAVY, NAVY, NAVY, NAVY, trim]
        nose = [body, body, NAVY_LIGHT, NAVY_LIGHT, NAVY_LIGHT, NAVY_LIGHT, NAVY_LIGHT, body]
        m += loft([pod(x, -.55, .55), pod(x, -1.3), pod(x, -4.3), pod(x, -4.55, .82),
                   pod(x, -4.55, .58), pod(x, -4.2, .48)],
                  [nose, lid, NAVY_LIGHT, NAVY, (20, 26, 48)], caps=(True, False))
        m += _face(pod(x, -4.2, .48), (90, 130, 190), (x, 0, 0))
        # inner tail fin, swept back and canted out from the engine lid
        m += panel([(s * 1.55, .75, -2.5), (s * 2.95, .75, -3.8), (s * 3.05, 3.25, -4.55), (s * 2.55, 3.25, -4.4)],
                   body, trim, .28)
    # laser cannons, ending where the muzzle flash and twin bolts start (mounts.muzzle_offset)
    for s in (-1, 1):
        x, (flash_y, flash_z) = s * MUZZLE_X, MUZZLE
        m += loft([tube(x, flash_y, -.6, .24, 6), tube(x, flash_y, .9, .2, 6)], [NAVY_LIGHT])
        m += loft([tube(x, flash_y, .9, .11, 6), tube(x, flash_y, flash_z, .11, 6)], [NAVY])
    return m
