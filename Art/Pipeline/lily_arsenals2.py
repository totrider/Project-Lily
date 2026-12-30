"""Review sheet: the nine pieces that complete the Norse and Roman sets of lily_arsenals (Design/weapon-sets.md). Nothing here is in the game
yet. All point left, the grip on the canvas's middle row and no thicker than her fist holds (3 px and its outline), what strikes on the underside.
Usage: python -I lily_arsenals2.py <out_dir>  -> missing_norse.png, missing_roman.png and both on missing.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_arsenals as ar
import lily_hook as lh
from lily_arsenals import blade, bound, curl, curve, path, plait, runes, shape
from lily_weapons2 import disc, line, poly, rect, shaft

lh.MAT.update({
    "ar_bronze": ("ffdf9c", "cf8c40", "91542a", "43230f"),
    "ar_hot": ("fff6c0", "ffb63c", "ea6a24", "7c2412"),
    "ar_violet": ("f6d8ff", "b46ae0", "7238a4", "321450"),
})


def relief(a, m, mat):
    """Fills a rounded shape: lit where its upper left is open, shaded where its lower right is."""
    p = np.pad(m, 1)
    lit, dark = ~p[:-2, 1:-1] | ~p[1:-1, :-2], ~p[2:, 1:-1] | ~p[1:-1, 2:]
    for y, x in zip(*np.nonzero(m)):
        a.put(x, y, mat, 2 if dark[y, x] else 0 if lit[y, x] else 1)


def tube(a, pts, width=3):
    """The mask of a thick curve; width may be (at the start, at the end)."""
    w0, w1 = width if isinstance(width, tuple) else (width, width)
    m = np.zeros((a.h, a.w), dtype=bool)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    dense = [(p[0] + (q[0] - p[0]) * k / 4, p[1] + (q[1] - p[1]) * k / 4) for p, q in zip(pts, pts[1:]) for k in range(4)] + [pts[-1]]
    for i, (x, y) in enumerate(dense):
        r = (w0 + (w1 - w0) * i / max(1, len(dense) - 1)) / 2
        m |= (xx - x) ** 2 + (yy - y) ** 2 <= r * r + 0.1
    return m


def spiral(x, y, r0, r1, start, turns, n=60):
    return [(x + (r0 + (r1 - r0) * k / n) * math.cos(start + turns * 2 * math.pi * k / n),
             y + (r0 + (r1 - r0) * k / n) * math.sin(start + turns * 2 * math.pi * k / n)) for k in range(n + 1)]


def collar(a, x0, x1, c, h, mat):
    rect(a, [x0, c - h, x1, c + h], mat, 1), line(a, [(x0, c - h), (x1, c - h)], mat, 0), line(a, [(x0, c + h), (x1, c + h)], mat, 2)


# ---- Norse -----------------------------------------------------------------------------------------------------------------------
def n_long_sword(a):
    """The long rune sword: a slim blade lettered from guard to point, two wolves' heads for a guard, snapping toward the point."""
    c = a.h // 2
    blade(a, [(1, 0), (6, 2), (13, 4), (78, 5)], (13, 77, 2))
    runes(a, 16, c - 2, [3, 1, 6, 0, 5, 2, 4, 7, 3, 0, 1, 6, 5], x_end=77)
    rect(a, [79, c - 5, 83, c + 5], "ar_bronze", 1), line(a, [(79, c - 5), (79, c + 5)], "ar_bronze", 0), line(a, [(83, c - 5), (83, c + 5)], "ar_bronze", 2)
    for s in (-1, 1):
        at = lambda pts: [(x, c + s * y) for x, y in pts]
        a.fill(shape(a, at([(79, 4), (84, 4), (86, 9), (84, 14), (80, 15), (77, 13), (72, 13), (72, 11), (77, 10), (79, 8)])), "ar_bronze", 1)      # skull and upper jaw
        a.fill(shape(a, at([(78, 9), (74, 8), (74, 7), (79, 6)])), "ar_bronze", 2)                                                              # lower jaw
        a.fill(shape(a, at([(83, 13), (88, 14), (85, 10)])), "ar_bronze", 0 if s < 0 else 2)                                                    # ear
        path(a, at([(73, 13), (77, 13), (80, 15), (83, 14)]), "ar_bronze", 0 if s < 0 else 2)
        a.put(80, c + 12 * s, "ar_rune", 0), a.put(79, c + 12 * s, "ar_rune", 1)
        a.put(74, c + 10 * s, "ar_bone", 0), a.put(76, c + 9 * s, "ar_bone", 0)
    disc(a, 81, c, 1.6, "ar_rune", 1), a.put(80, c - 1, "ar_rune", 0)
    bound(a, 84, 104, c, 1)
    for x in (96,):
        collar(a, x, x + 1, c, 2, "ar_bronze")
    a.fill(shape(a, [(105, c - 4), (108, c - 5), (111, c - 2), (111, c + 2), (108, c + 5), (105, c + 4)]), "ar_bronze")
    disc(a, 108, c, 1.4, "ar_rune", 1), a.put(107, c - 1, "ar_rune", 0)


def n_seer_staff(a):
    """The seeress's staff: an iron rod whose end opens into a cage of bent rods, a splinter of northern light caught in it. Bone lots hang below it (LOTS)."""
    c = a.h // 2
    shaft(a, 30, 108, c, 1, "ar_dark")
    poly(a, [(9, c), (18, c - 5), (28, c), (18, c + 5)], "ar_rune", 1), poly(a, [(9, c), (18, c - 5), (18, c)], "ar_rune", 0)
    poly(a, [(18, c + 5), (28, c), (18, c)], "ar_rune", 2), line(a, [(10, c), (27, c)], "ar_edge", 0)
    for s in (-1, 1):
        rod = curve((5, c + s), (18, c + 21 * s), (31, c + s), 24)
        relief(a, tube(a, rod, 2.4), "ar_dark")
        path(a, [p for p in rod], "ar_steel", 1 if s < 0 else 2)
        thin = curve((6, c), (18, c + 11 * s), (30, c), 24)
        path(a, thin, "ar_dark", 0 if s < 0 else 1)
        for x in (12, 18, 24):                                                    # brass beads on the rods
            y = min(rod, key=lambda p: abs(p[0] - x))[1]
            disc(a, x, round(y), 1, "ar_brass", 1), a.put(x, round(y) - 1, "ar_brass", 0)
    a.fill(shape(a, [(1, c), (4, c - 3), (8, c - 2), (8, c + 2), (4, c + 3)]), "ar_brass")
    for x, h in ((29, 3), (35, 2), (39, 2), (60, 2), (86, 2)):
        collar(a, x, x + 2, c, h, "ar_brass"), a.put(x + 1, c, "ar_brass", 3)
    for x in range(43, 59, 3):                                                    # the rod is twisted here
        line(a, [(x, c - 1), (x + 2, c + 1)], "ar_dark", 3), a.put(x + 1, c - 1, "ar_steel", 0)
    bound(a, 63, 85, c, 1)
    poly(a, [(107, c - 2), (113, c), (107, c + 2)], "ar_steel", 1)


def n_bone_wand(a):
    """A carved bone wand: a raven's skull at the tip with a light in its eye, red thread at its neck, a line of runes, a knuckle at the end."""
    c = a.h // 2
    relief(a, tube(a, curve((13, c), (21, c - 2), (30, c), 20), (4.4, 3)), "ar_bone")
    for x in (19, 22, 25):
        line(a, [(x, c - 2), (x + 1, c)], "ar_rune", 2), a.put(x + 1, c - 1, "ar_rune", 0)
    a.fill(shape(a, [(1, c + 3), (4, c - 1), (8, c - 3), (11, c - 5), (15, c - 4), (17, c - 1), (15, c + 2), (11, c + 2), (7, c + 1)]), "ar_bone", 1)      # skull, upper bill
    path(a, [(2, c + 1), (4, c - 1), (8, c - 3), (11, c - 5), (14, c - 5)], "ar_bone", 0)
    path(a, [(1, c + 3), (4, c + 1), (8, c + 1)], "ar_bone", 2)
    a.fill(shape(a, [(5, c + 4), (10, c + 3), (14, c + 3), (11, c + 5), (7, c + 5)]), "ar_bone", 2)                                                # lower bill
    disc(a, 12, c - 2, 1.5, "ar_dark", 3), a.put(12, c - 2, "ar_rune", 0), a.put(11, c - 2, "ar_rune", 1)
    a.put(6, c - 1, "ar_bone", 3), a.put(7, c - 1, "ar_bone", 3)
    bound(a, 15, 18, c, 2, "ar_red", 2)
    bound(a, 29, 40, c, 1)
    disc(a, 43, c - 2, 2, "ar_bone", 1), disc(a, 43, c + 2, 2, "ar_bone", 2), rect(a, [41, c - 1, 42, c + 1], "ar_bone", 1), line(a, [(42, c - 4), (44, c - 4)], "ar_bone", 0)


def n_anvil(a):
    """The anvil hammer: a whole anvil on a haft, horn and all, turned over so that its face comes down first. Its lettering still glows from the forge."""
    c = a.h // 2
    shaft(a, 7, 110, c, 1, "ar_wood")
    m = shape(a, [(17, c - 11), (32, c - 11), (30, c - 6), (30, c + 6), (34, c + 11), (15, c + 11), (19, c + 6), (19, c - 6)])                    # the waist
    a.fill(m, "ar_steel", 1)
    for y in range(c - 11, c + 12):
        xs = np.nonzero(m[y])[0]
        for d in range(3):
            a.put(xs.min() + d, y, "ar_steel", 0 if d < 2 else 1), a.put(xs.max() - d, y, "ar_steel", 2)
    a.fill(shape(a, [(10, c - 18), (18, c - 18), (21, c - 16), (28, c - 16), (31, c - 18), (39, c - 18), (39, c - 13), (35, c - 11), (14, c - 11), (10, c - 13)]), "ar_steel")     # its foot
    a.fill(shape(a, [(1, c + 13), (6, c + 11), (14, c + 10), (42, c + 10), (42, c + 20), (15, c + 20), (13, c + 17), (6, c + 16)]), "ar_steel", 1)        # face and horn
    path(a, [(1, c + 13), (6, c + 11), (14, c + 10), (42, c + 10)], "ar_steel", 0), path(a, [(2, c + 14), (6, c + 16), (13, c + 17)], "ar_steel", 2)
    line(a, [(14, c + 11), (14, c + 17)], "ar_steel", 3), line(a, [(41, c + 11), (41, c + 18)], "ar_steel", 2)
    line(a, [(15, c + 20), (42, c + 20)], "ar_edge", 0), line(a, [(15, c + 19), (42, c + 19)], "ar_edge", 1)
    rect(a, [16, c + 12, 39, c + 17], "ar_dark", 2)
    runes(a, 17, c + 12, [0, 2, 5, 3, 6, 1], "ar_hot", 1, 40)
    collar(a, 16, 33, c, 3, "ar_bronze")
    for x in (18, 24, 31):
        a.put(x, c, "ar_bronze", 3), a.put(x, c - 1, "ar_bronze", 0)
    for y in (-8, 8):
        path(a, [(21, c + y), (24, c + y - 1), (27, c + y)], "ar_steel", 3)
    collar(a, 5, 7, c, 2, "ar_bronze")
    bound(a, 58, 100, c, 1)
    for x in range(61, 100, 6):
        a.put(x, c, "ar_brass", 0)
    for x in (56, 101):
        collar(a, x, x + 1, c, 2, "ar_bronze")
    a.fill(a.mask("ellipse", [110, c - 3, 116, c + 3]) & ~a.mask("ellipse", [112, c - 1, 114, c + 1]), "ar_steel")


# ---- Roman -----------------------------------------------------------------------------------------------------------------------
def r_club(a):
    """The arena club: a knotty club that wears a gladiator's helmet. Held upright the helmet looks the way she hits: a red crest over it from brow
    to nape, a brim, a round grated eye. Iron spikes in the wood below it."""
    c = a.h // 2
    a.fill(shape(a, [(8, c - 6), (24, c - 6), (32, c - 4), (39, c - 1), (39, c + 1), (32, c + 4), (24, c + 6), (8, c + 6)]), "ar_wood")
    path(a, [(29, c - 1), (33, c), (37, c)], "ar_wood", 3), path(a, [(27, c + 2), (31, c + 1)], "ar_wood", 3)
    for x, h in ((25, 7), (31, 5)):                                               # spikes, on both sides
        for s in (-1, 1):
            poly(a, [(x - 1, c + h * s), (x + 1, c + h * s), (x, c + (h + 3) * s)], "ar_steel", 1), a.put(x - 1, c + h * s, "ar_steel", 0)
    crest = shape(a, curve((8, c + 9), (-6, c - 2), (10, c - 13)) + curve((10, c - 13), (16, c - 16), (23, c - 13)) + [(20, c - 8), (12, c - 7), (7, c - 3), (6, c + 3), (9, c + 7)])
    a.fill(crest, "ar_red", 1)
    path(a, curve((7, c + 8), (-6, c - 2), (10, c - 13))[1:] + curve((10, c - 13), (16, c - 16), (23, c - 13)), "ar_red", 0)
    for p, q in (((5, c + 5), (3, c + 6)), ((5, c + 1), (2, c + 1)), ((5, c - 3), (3, c - 5)), ((8, c - 6), (6, c - 9)), ((12, c - 8), (11, c - 12)), ((16, c - 9), (16, c - 13)), ((19, c - 9), (20, c - 12))):
        line(a, [p, q], "ar_red", 2)
    bowl = shape(a, curve((9, c + 7), (3, c - 1), (11, c - 7)) + [(20, c - 8), (23, c - 10), (24, c - 8), (22, c - 5), (22, c + 8), (18, c + 9)])
    a.fill(bowl, "ar_bronze")
    path(a, curve((8, c + 5), (4, c - 1), (11, c - 7)), "ar_gold", 0), path(a, [(11, c - 7), (20, c - 8), (23, c - 10)], "ar_gold", 1)
    poly(a, [(10, c + 6), (13, c + 6), (12, c + 12), (10, c + 12)], "ar_bronze", 1), line(a, [(10, c + 6), (10, c + 12)], "ar_bronze", 0)        # the brim
    disc(a, 16, c + 3, 3, "ar_gold", 1), disc(a, 16, c + 3, 2, "ar_dark", 3)                                                                    # the eye
    a.put(15, c + 2, "ar_hot", 1), a.put(14, c + 1, "ar_gold", 0), a.put(15, c, "ar_gold", 0)
    line(a, [(13, c - 3), (20, c - 3)], "ar_bronze", 3), line(a, [(13, c - 2), (20, c - 2)], "ar_bronze", 0)
    line(a, [(21, c - 5), (21, c + 7)], "ar_gold", 1), line(a, [(22, c - 5), (22, c + 7)], "ar_gold", 2)
    bound(a, 40, 55, c, 1, "ar_red")
    collar(a, 38, 39, c, 2, "ar_bronze"), collar(a, 56, 58, c, 2, "ar_bronze"), a.put(57, c, "ar_bronze", 3)
    path(a, curve((59, c), (66, c - 4), (65, c + 3)) + curve((65, c + 3), (63, c + 6), (59, c + 1)), "ar_strap", 1)


def r_herald(a):
    """The herald's staff: a gold ball, two spread wings, a green snake and a pale one wound about the rod, face to face."""
    c = a.h // 2
    for s in (-1, 1):                                                             # the wings: a bent arm, long feathers swept back from it
        for k, (x0, y0, x1, y1) in enumerate(((17, 5, 27, 7), (16, 8, 29, 11), (15, 11, 29, 15), (12, 14, 27, 19))):
            a.fill(shape(a, [(x0, c + (y0 - 2) * s), (x1 - 3, c + (y1 - 2) * s), (x1, c + y1 * s), (x1 - 4, c + (y1 + 1) * s), (x0 - 2, c + (y0 + 2) * s)]), "ar_gold", 1 if s < 0 else 2)
            path(a, [(x0, c + (y0 + 1) * s), (x1 - 3, c + (y1 + 1) * s)], "ar_gold", 0 if s < 0 else 1)
            path(a, [(x0 + 1, c + (y0 - 2) * s), (x1 - 2, c + (y1 - 2) * s)], "ar_gold", 3)
        arm = curve((14, c + 2 * s), (5, c + 9 * s), (13, c + 16 * s))
        relief(a, tube(a, arm, (5, 3)), "ar_gold")
        for y in (6, 9, 12):
            a.put(11, c + y * s, "ar_gold", 2)
    shaft(a, 10, 106, c, 1, "ar_wood")
    collar(a, 9, 20, c, 2, "ar_gold"), disc(a, 5, c, 4, "ar_gold"), a.put(3, c - 2, "ar_edge", 0), a.put(4, c - 2, "ar_gold", 0)
    x0, x1 = 34, 74
    snake = {}
    for name, s in (("ar_green", -1), ("ar_bone", 1)):
        pts = []
        for k in range(81):
            t = k / 80
            pts.append((x0 + (x1 - x0) * t, c + s * (7.5 - 4 * t) * math.cos(t * 2.5 * 2 * math.pi)))
        snake[name] = pts
    order = [(name, k) for k in range(80) for name in (("ar_green", "ar_bone") if math.sin(k / 80 * 2.5 * 2 * math.pi) > 0 else ("ar_bone", "ar_green"))]
    cross = lambda k: math.sin(k / 80 * 2.5 * 2 * math.pi)
    rod = (a.mat.copy(), a.tone.copy())
    for name, k in order:
        w = 2.8 - 1.4 * k / 80
        relief(a, tube(a, snake[name][k:k + 2], w), name)
        if (name == "ar_green") == (cross(k) > 0):                               # behind the rod on this half turn
            x = int(round(snake[name][k][0]))
            for y in (c - 1, c, c + 1):
                for v in (x - 1, x, x + 1):
                    a.mat[y, v], a.tone[y, v] = rod[0][y, v], rod[1][y, v]
    for name, s in (("ar_green", -1), ("ar_bone", 1)):                           # necks and heads, looking at each other over the rod
        neck = curve((34, c + 7.5 * s), (29, c + 8 * s), (29, c + 6 * s), 8)
        relief(a, tube(a, neck, 2.8), name)
        a.fill(shape(a, [(27, c + 7 * s), (31, c + 7 * s), (31, c + 4 * s), (30, c + 3 * s), (28, c + 3 * s), (27, c + 4 * s)]), name, 1)
        line(a, [(27, c + 7 * s), (27, c + 4 * s)], name, 0), a.put(28, c + 5 * s, "ar_red", 1), a.put(30, c + 5 * s, "ar_red", 1)
    for x in (76, 96):
        collar(a, x, x + 1, c, 2, "ar_gold")
    bound(a, 78, 95, c, 1, "ar_red")
    disc(a, 107, c, 2, "ar_gold")


def r_augur(a):
    """The augur's wand: a bronze rod that rolls up into a curl, and in the curl the violet star they read the birds by."""
    c = a.h // 2
    relief(a, tube(a, spiral(11, c - 1, 9.4, 5.2, 0.12, -1.2), (3.6, 1.6)), "ar_bronze")
    shaft(a, 20, 44, c, 1, "ar_bronze")
    x, y = 11, c - 1
    disc(a, x, y, 1, "ar_violet", 1)
    for d in range(1, 4):
        for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
            a.put(x + dx, y + dy, "ar_violet", 1 if d < 3 else 2)
    a.put(x, y, "ar_violet", 0), a.put(x - 1, y, "ar_violet", 0), a.put(x, y - 1, "ar_violet", 0)
    collar(a, 22, 24, c, 2, "ar_gold"), a.put(23, c, "ar_violet", 1)
    collar(a, 29, 30, c, 2, "ar_gold")
    bound(a, 31, 41, c, 1, "ar_violet")
    disc(a, 44, c, 2, "ar_gold", 1), a.put(43, c - 1, "ar_gold", 0)


def r_hook_blade(a):
    """The arena's great hook blade: one long sweep of steel that bends down to its point, sharp on the inside, a gold laurel along its back, a round
    bronze guard. A red tassel hangs from its end (TASSEL)."""
    c = a.h // 2
    back = curve((98, c - 5), (44, c - 27), (3, c + 21), 40)
    inner = curve((3, c + 21), (45, c - 8), (98, c + 6), 40)
    m = shape(a, back + inner)
    a.fill(m, "ar_steel", 1)
    fine = curve((3, c + 21), (45, c - 8), (98, c + 6), 160)
    spine = curve((98, c - 5), (44, c - 27), (3, c + 21), 160)
    for y, x in zip(*np.nonzero(m)):
        d, b = min(math.hypot(x - p[0], y - p[1]) for p in fine), min(math.hypot(x - p[0], y - p[1]) for p in spine)
        if d < 3.2:
            a.put(x, y, "ar_edge", 0 if d < 1.3 else 1)
        elif d < 4.3:
            a.put(x, y, "ar_steel", 2)
        elif b < 1.2:
            a.put(x, y, "ar_steel", 0)
    stem = []
    for k in range(10, 112):
        (x, y), (u, v) = spine[k], spine[k + 5]
        n = math.hypot(u - x, v - y)
        stem.append((x + 5 * (v - y) / n * (1 if u < x else -1) * -1, y + 5 * abs(u - x) / n))
    path(a, [p for p in stem if m[round(p[1]), round(p[0])]], "ar_gold", 2)
    for k in range(14, 106, 7):                                                   # the laurel
        (x, y), (u, v) = spine[k], spine[k + 5]
        nx, ny = v - y, -(u - x)
        n = -math.hypot(nx, ny) or 1
        q = (x + 3.6 * nx / n, y + 3.6 * ny / n) if (3.6 * ny / n) > 0 else (x - 3.6 * nx / n, y - 3.6 * ny / n)
        e = (q[0] + (u - x) * 0.9, q[1] + (v - y) * 0.9)
        path(a, [q, e], "ar_gold", 1), a.put(round(e[0]), round(e[1]) - 1, "ar_gold", 0), a.put(round(q[0]), round(q[1]) + 1, "ar_gold", 2)
    rect(a, [91, c - 6, 97, c + 6], "ar_bronze", 1)
    line(a, [(91, c - 6), (91, c + 6)], "ar_bronze", 0), line(a, [(97, c - 6), (97, c + 6)], "ar_bronze", 2)
    for y in (-3, 0, 3):
        a.put(94, c + y, "ar_bronze", 3), a.put(94, c + y - 1, "ar_bronze", 0)
    a.fill(a.mask("ellipse", [98, c - 9, 103, c + 9]), "ar_bronze"), line(a, [(99, c - 6), (99, c + 5)], "ar_bronze", 0)
    bound(a, 104, 130, c, 1, "ar_red")
    collar(a, 116, 117, c, 2, "ar_gold"), collar(a, 131, 132, c, 2, "ar_gold")
    a.fill(a.mask("ellipse", [133, c - 3, 139, c + 3]) & ~a.mask("ellipse", [135, c - 1, 137, c + 1]), "ar_gold")


def r_ram(a):
    """The siege ram on a haft: a short beam, roped and banded, with the ram's bronze head at the end that hits."""
    c, m = a.h // 2, 21
    shaft(a, 5, 114, c, 1, "ar_wood")
    rect(a, [m - 8, c - 20, m + 8, c + 8], "ar_wood", 1)
    rect(a, [m - 8, c - 20, m - 6, c + 8], "ar_wood", 0), rect(a, [m + 6, c - 20, m + 8, c + 8], "ar_wood", 2)
    for x, y0, y1 in ((m - 3, -18, -11), (m + 2, -17, -13), (m - 1, -8, -5), (m + 4, -8, -4)):
        line(a, [(x, c + y0), (x, c + y1)], "ar_wood", 2)
    for y in (-21, -11):
        rect(a, [m - 9, c + y, m + 9, c + y + 2], "ar_steel", 1), line(a, [(m - 9, c + y), (m + 9, c + y)], "ar_steel", 0), line(a, [(m - 9, c + y + 2), (m + 9, c + y + 2)], "ar_steel", 2)
        for x in (-6, 0, 6):
            a.put(m + x, c + y + 1, "ar_steel", 3)
    for s in (-1, 1):                                                             # the ropes that hold it to the haft
        line(a, [(m - 8, c - 4 * s), (m + 8, c + 4 * s)], "ar_bone", 1, 2), path(a, [(m - 8, c - 4 * s + 1), (m + 8, c + 4 * s + 1)], "ar_bone", 2)
    collar(a, 5, 7, c, 2, "ar_bronze")
    for s in (-1, 1):                                                             # horns: out, down and round
        hx, hy = m + 12 * s, c + 14
        horn = spiral(hx, hy, 8, 1, -math.pi / 2 - 0.9 * s, 1.6 * s)
        relief(a, tube(a, horn, (4.6, 2)), "ar_gold")
        for k in range(3, 34, 5):                                                 # its rings
            (x, y), n = horn[k], math.hypot(horn[k][0] - hx, horn[k][1] - hy)
            path(a, [(x, y), (x + 2 * (x - hx) / n, y + 2 * (y - hy) / n)], "ar_gold", 2)
        path(a, [(hx + (x - hx) * (1 - 2.4 / max(2.5, math.hypot(x - hx, y - hy))), hy + (y - hy) * (1 - 2.4 / max(2.5, math.hypot(x - hx, y - hy)))) for x, y in horn[:44]], "ar_gold", 3)
    face = shape(a, [(m - 6, c + 6), (m + 6, c + 6), (m + 7, c + 12), (m + 5, c + 17), (m + 5, c + 22), (m + 3, c + 25), (m - 3, c + 25), (m - 5, c + 22), (m - 5, c + 17), (m - 7, c + 12)])
    a.fill(face, "ar_bronze", 1)
    for y in range(c + 6, c + 26):
        xs = np.nonzero(face[y])[0]
        a.put(xs.min(), y, "ar_bronze", 0), a.put(xs.min() + 1, y, "ar_bronze", 0), a.put(xs.max(), y, "ar_bronze", 2), a.put(xs.max() - 1, y, "ar_bronze", 2)
    for x, y in ((-4, 6), (-1, 7), (2, 6), (-2, 9), (1, 9)):                      # wool on the brow
        disc(a, m + x, c + y, 1, "ar_bronze", 2), a.put(m + x, c + y - 1, "ar_bronze", 0)
    for s in (-1, 1):
        rect(a, [m + 4 * s - 1, c + 13, m + 4 * s, c + 14], "ar_bronze", 3), a.put(m + 4 * s, c + 13, "ar_hot", 0)
        a.put(m + 2 * s, c + 22, "ar_bronze", 3), a.put(m + 2 * s, c + 21, "ar_bronze", 3)
    line(a, [(m, c + 12), (m, c + 19)], "ar_bronze", 0), line(a, [(m - 2, c + 24), (m + 2, c + 24)], "ar_bronze", 3)
    bound(a, 58, 100, c, 1, "ar_red")
    for x in (56, 78, 101):
        collar(a, x, x + 1, c, 2, "ar_gold")
    collar(a, 113, 116, c, 2, "ar_bronze")


# ---- what hangs from them --------------------------------------------------------------------------------------------------------
def lots(a):
    """Three bone lots with a rune each, on a red cord."""
    line(a, [(7, 1), (7, 8)], "ar_red", 1), line(a, [(7, 4), (3, 8)], "ar_red", 1), line(a, [(7, 4), (11, 7)], "ar_red", 2)
    for x, y, tone in ((11, 8, 2), (3, 9, 1), (7, 12, 1)):
        rect(a, [x - 1, y, x + 1, y + 6], "ar_bone", tone), line(a, [(x - 1, y), (x - 1, y + 6)], "ar_bone", 0 if tone == 1 else 1)
        a.put(x, y + 2, "ar_rune", 2), a.put(x, y + 3, "ar_rune", 3), a.put(x + 1, y + 4, "ar_rune", 2)


def tassel(a):
    """A red tassel with a gold knot."""
    line(a, [(4, 1), (4, 5)], "ar_gold", 1)
    a.fill(shape(a, [(3, 8), (5, 8), (7, 17), (1, 17)]), "ar_red", 1)
    for x in (2, 4, 6):
        line(a, [(4, 9), (x, 17)], "ar_red", 0 if x == 2 else 2)
    disc(a, 4, 6, 2, "ar_gold", 1), a.put(3, 5, "ar_gold", 0)


ar.HANGS.update({"n_seer_staff": ((37, 18), lots, (15, 21), (7, 1)), "r_hook_blade": ((136, 29), tassel, (9, 20), (4, 1))})

NORSE = [
    ("N10  long rune sword", n_long_sword, (114, 33), (91, 16), 35, "two hands, long sword"),
    ("N11  seeress's staff", n_seer_staff, (115, 31), (74, 15), 55, "two hands, staff (casts)"),
    ("N12  carved bone wand", n_bone_wand, (47, 17), (34, 8), 30, "one hand, wand (casts)"),
    ("N13  anvil hammer", n_anvil, (119, 45), (80, 22), 40, "great"),
]
ROMAN = [
    ("R9  arena club", r_club, (68, 37), (47, 18), 35, "one hand, mace"),
    ("R10  herald's staff", r_herald, (111, 43), (86, 21), 55, "two hands, staff (casts)"),
    ("R11  augur's curled wand", r_augur, (48, 27), (36, 13), 30, "one hand, wand (casts)"),
    ("R12  great hook blade", r_hook_blade, (141, 53), (110, 26), 35, "great"),
    ("R13  siege ram", r_ram, (118, 59), (86, 29), 40, "great"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    parts = []
    for name, title, items in (("missing_norse", "NORSE, the four missing pieces  (four times art size, then in her hand)", NORSE), ("missing_roman", "ROMAN, the five missing pieces", ROMAN)):
        im = ar.panel(title, items)
        im.save(os.path.join(out, name + ".png"))
        print(name, im.size)
        parts.append(im)
    whole = Image.new("RGBA", (parts[0].width, sum(p.height for p in parts)))
    for k, p in enumerate(parts):
        whole.paste(p, (0, k * parts[0].height))
    whole.save(os.path.join(out, "missing.png"))


if __name__ == "__main__":
    main(sys.argv[1])
