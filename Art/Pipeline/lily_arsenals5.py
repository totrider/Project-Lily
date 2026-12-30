"""Review sheet: the dwarven weapon set (Design/weapon-sets.md): one of every type and two extras. Straight cuts, steps and diamonds with a square hole,
dark steel with brass lines let into it, oxblood leather, green glass.
Same rules as lily_arsenals: points left, grip on the middle row, three pixels thick where she holds it, a cutting edge on the underside.
Usage: python -I lily_arsenals5.py <out_dir>  -> dwarven.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import lily_arsenals as ar
import lily_hook as lh
from lily_arsenals import path, shape
from lily_arsenals2 import collar
from lily_basic_magic import edge
from lily_weapons2 import disc, line, rect, shaft

lh.MAT.update({
    "dw_steel": ("b4bcc8", "6e7888", "485060", "181c26"),
    "dw_dark": ("747c8c", "464e5e", "2e3442", "10131a"),
    "dw_edge": ("ffffff", "dce4ee", "a4b0c0", "181c26"),
    "dw_brass": ("ffe89a", "d8a03c", "946420", "3a2408"),
    "dw_ox": ("b45048", "822a2c", "56181e", "24080c"),
    "dw_glass": ("b8ffc4", "36b868", "17703e", "06301a"),
    "dw_stone": ("b8b4ac", "8a867e", "625e58", "2a2824"),
    "dw_lamp": ("fffbd8", "ffd45a", "f0922a", "5a2c08"),
    "dw_hum": ("f4ffff", "8ce8ff", "3c9cd8", "103450"),
    "dw_patina": ("a4d8b4", "5c9c7c", "3a6e5a", "10281e"),
    "dw_beard": ("f4a860", "cc6c2c", "8c4018", "3c1808"),
})


def facet(a, pts, mat="dw_steel", bevel=2.0, keen=(), base=1, keen_width=3.0):
    """A plate with bevelled sides, lit from the upper left: each side's bevel is light or dark by the way it faces. keen = the sides (by number)
    that are ground sharp. Returns its mask."""
    m = shape(a, pts)
    p = [np.array(q, dtype=float) for q in pts]
    turn = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    sides = []
    for i in range(len(p)):
        u = p[(i + 1) % len(p)] - p[i]
        n = np.array([u[1], -u[0]]) * (1 if turn > 0 else -1)
        n = n / (np.hypot(*n) + 1e-9)
        sides.append((p[i], u, float(n @ np.array([-0.55, -0.83]))))
    for y, x in zip(*np.nonzero(m)):
        q, best = np.array([x, y], dtype=float), (9e9, 0)
        for i, (s, u, _) in enumerate(sides):
            t = min(1, max(0, ((q - s) @ u) / (u @ u + 1e-9)))
            best = min(best, (float(np.hypot(*(q - s - u * t))), i))
        d, i = best
        if i in keen and d < keen_width:
            a.put(x, y, "dw_edge", 0 if d < 1.1 else 1 if d < 2.1 else 2)
        elif d < bevel:
            light = sides[i][2]
            a.put(x, y, mat, 0 if light > 0.25 else 2 if light < -0.25 else base)
        else:
            a.put(x, y, mat, base)
    return m


def hole(a, x, y, r=1):
    """A small diamond cut right through."""
    for dy in range(-r, r + 1):
        for dx in range(-(r - abs(dy)), r - abs(dy) + 1):
            a.mat[y + dy, x + dx] = ""


def diamond(a, x, y, r=6, cut=1, mat="dw_steel", ring="dw_brass"):
    """The set's mark: a square stood on its corner, a brass line round it, and a hole in the middle (cut = 0: a brass stud)."""
    facet(a, [(x - r, y), (x, y - r), (x + r, y), (x, y + r)], mat, 1.6)
    k = r - 2
    if k > 1:
        path(a, [(x - k, y), (x, y - k), (x + k, y)], ring, 0), path(a, [(x + k, y), (x, y + k), (x - k, y)], ring, 1)
    if cut:
        hole(a, x, y, cut)
    else:
        a.put(x, y, ring, 0)


def grip(a, x0, x1, c, studs=6):
    """Leather woven crosswise round the grip, three pixels thick, with small brass studs."""
    for x in range(x0, x1 + 1):
        for d in (-1, 0, 1):
            weave = (x + d) % 4 == 0 or (x - d) % 4 == 2
            a.put(x, c + d, "dw_ox", 2 if weave else (0, 1, 1)[d + 1])
        if studs and (x - x0) % studs == studs // 2 and x < x1:
            a.put(x, c, "dw_brass", 0)


def cap(a, x, c, r=3):
    """The end of a grip: a small diamond."""
    diamond(a, x, c, r + 1, 0)


def haft(a, x0, x1, c, mat="dw_steel"):
    """A square steel shaft with a brass line along it."""
    shaft(a, x0, x1, c, 1, mat)
    for x in range(x0 + 1, x1):
        a.put(x, c, "dw_brass", 1 if x % 5 else 2)


def key(a, x0, x1, y, mat="dw_brass", up=1):
    """A stepped line: two along, up, two along, down."""
    for x in range(x0, x1 + 1):
        k = (x - x0) % 6
        a.put(x, y - (up if k in (3, 4) else 0), mat, 0 if k in (3, 4) else 1)
        if k in (2, 5) and x < x1:
            for d in range(1, up):
                a.put(x, y - d, mat, 1)


# ---- one hand ------------------------------------------------------------------------------------------------------------------------
def d_dagger(a):
    """One of the glass daggers: a broad wedge of green glass held in a brass V, with a window at its root."""
    c = a.h // 2
    facet(a, [(1, c), (31, c - 6), (31, c + 6)], "dw_glass", 1.8, keen=(2,), keen_width=1.6)
    line(a, [(6, c), (22, c)], "dw_glass", 0), line(a, [(8, c + 1), (22, c + 1)], "dw_glass", 2)
    for s in (-1, 1):
        a.fill(shape(a, [(13, c), (31, c + 4 * s), (34, c + 4 * s), (34, c + s), (30, c + s)]), "dw_brass", 0 if s < 0 else 1)
        path(a, [(18, c + s), (31, c + 4 * s)], "dw_brass", 2)
    a.fill(shape(a, [(23, c), (30, c - 2), (30, c + 2)]), "dw_dark", 1)
    for x, h in ((26, 0), (27, 0), (28, 1), (29, 1)):
        for d in range(-h, h + 1):
            a.mat[c + d, x] = ""
    facet(a, [(32, c - 8), (35, c - 9), (37, c - 5), (37, c + 5), (35, c + 9), (32, c + 8)], "dw_brass", 1.4)
    line(a, [(34, c - 5), (34, c + 5)], "dw_dark", 1)
    for x0, mat in ((38, "dw_glass"), (43, "dw_ox"), (48, "dw_glass")):                 # the grip: three cut stones
        shaft(a, x0, x0 + 3, c, 1, mat), a.put(x0, c - 1, mat, 1), a.put(x0 + 3, c - 1, mat, 1)
    for x in (42, 47, 52):
        collar(a, x, x, c, 1, "dw_brass")
    facet(a, [(53, c - 1), (56, c - 4), (58, c - 2), (58, c + 2), (56, c + 4), (53, c + 1)], "dw_brass", 1.3), a.put(56, c, "dw_glass", 0), a.put(57, c, "dw_glass", 1)


def d_sword(a):
    """The square sword: as broad at the end as at the hilt, cut off straight, a channel of brass steps along it."""
    c = a.h // 2
    facet(a, [(1, c + 4), (5, c - 5), (43, c - 5), (43, c + 5), (2, c + 5)], "dw_steel", 2, keen=(3,))
    rect(a, [9, c - 2, 42, c + 1], "dw_dark", 1), line(a, [(9, c - 2), (42, c - 2)], "dw_dark", 2)
    key(a, 11, 40, c + 1, up=2)
    line(a, [(2, c + 3), (5, c - 4)], "dw_edge", 0)
    facet(a, [(43, c - 7), (45, c - 7), (45, c - 9), (49, c - 9), (49, c - 5), (51, c - 5), (51, c + 5), (49, c + 5), (49, c + 9), (45, c + 9), (45, c + 7), (43, c + 7)], "dw_brass", 1.4)
    diamond(a, 47, c, 4, 1, "dw_dark")
    grip(a, 52, 64, c, 0)
    facet(a, [(65, c - 2), (67, c - 2), (67, c - 4), (71, c - 4), (71, c + 4), (67, c + 4), (67, c + 2), (65, c + 2)], "dw_brass", 1.3), a.put(69, c, "dw_glass", 0), a.put(69, c + 1, "dw_glass", 1)


def d_axe(a):
    """The slab axe: a great slant of black steel below, a spiked block above for whoever is behind her."""
    c = a.h // 2
    facet(a, [(10, c + 2), (19, c + 2), (20, c + 8), (27, c + 11), (32, c + 15), (32, c + 20), (29, c + 24), (1, c + 24)], "dw_dark", 1.8, keen=(6,))
    for x, y in ((8, 19), (12, 19), (16, 19), (20, 19), (10, 17), (14, 17), (18, 17), (12, 15), (16, 15)):          # little squares punched in it
        a.put(x, c + y, "dw_brass", 1 if y < 19 else 0)
    haft(a, 4, 46, c)
    facet(a, [(14, c - 17), (17, c - 13), (11, c - 13)], "dw_steel", 1.2)
    facet(a, [(4, c - 9), (8, c - 12), (8, c - 6)], "dw_steel", 1.2), facet(a, [(24, c - 9), (20, c - 6), (20, c - 12)], "dw_steel", 1.2)
    facet(a, [(8, c - 14), (20, c - 14), (20, c - 3), (8, c - 3)], "dw_steel", 2)
    diamond(a, 14, c - 9, 5, 1, "dw_dark")
    facet(a, [(7, c - 3), (21, c - 3), (21, c + 4), (7, c + 4)], "dw_steel", 1.5)
    diamond(a, 14, c, 4, 1, "dw_dark"), diamond(a, 14, c + 9, 5, 1, "dw_steel")
    facet(a, [(2, c), (5, c - 3), (7, c - 3), (7, c + 3), (5, c + 3)], "dw_steel", 1.2)
    diamond(a, 47, c, 4, 1)
    grip(a, 52, 67, c), cap(a, 70, c)


def d_mace(a):
    """The block mace: a cube on a stick, every side of it a stepped pyramid."""
    c = a.h // 2
    for s in (-1, 1):                                                              # the pyramids above and below
        for k, w in enumerate((7, 5, 3, 1)):
            y0 = c + s * (9 + k * 2)
            rect(a, [14 - w, min(y0, y0 + s), 14 + w, max(y0, y0 + s)], "dw_steel", 1)
            line(a, [(14 - w, y0 if s > 0 else y0 - 1), (14 + w, y0 if s > 0 else y0 - 1)], "dw_steel", 0 if s < 0 else 2), a.put(14 - w, y0, "dw_steel", 0), a.put(14 + w, y0, "dw_steel", 2)
    for k, w in enumerate((6, 4, 2)):                                               # and the one in front
        rect(a, [5 - k * 2, c - w, 6 - k * 2, c + w], "dw_steel", 1), line(a, [(5 - k * 2, c - w), (6 - k * 2, c - w)], "dw_steel", 0), line(a, [(5 - k * 2, c + w), (6 - k * 2, c + w)], "dw_steel", 2)
    facet(a, [(6, c - 9), (23, c - 9), (23, c + 9), (6, c + 9)], "dw_dark", 2)
    for r, mat in ((6, "dw_brass"), (4, "dw_steel")):
        rect(a, [14 - r, c - r, 14 + r, c + r], mat, 1), line(a, [(14 - r, c - r), (14 + r, c - r)], mat, 0), line(a, [(14 - r, c - r), (14 - r, c + r)], mat, 0)
        line(a, [(14 - r, c + r), (14 + r, c + r)], mat, 2), line(a, [(14 + r, c - r), (14 + r, c + r)], mat, 2)
    diamond(a, 14, c, 3, 0, "dw_glass", "dw_glass")
    facet(a, [(24, c - 6), (27, c - 6), (27, c - 4), (30, c - 4), (30, c + 4), (27, c + 4), (27, c + 6), (24, c + 6)], "dw_brass", 1.3)
    haft(a, 31, 46, c), collar(a, 38, 39, c, 2, "dw_brass"), collar(a, 46, 47, c, 2, "dw_brass")
    grip(a, 48, 61, c), cap(a, 64, c)


def d_wand(a):
    """The tuning fork: struck on a stone it hums, and the hum (a light between its prongs) does the rest."""
    c = a.h // 2
    for s in (-1, 1):
        y = c + 6 * s
        facet(a, [(2, y - 2), (22, y - 2), (22, y + 2), (2, y + 2)], "dw_steel", 1.3)
        facet(a, [(1, y - 3), (6, y - 3), (6, y + 3), (1, y + 3)], "dw_brass", 1.3)
        line(a, [(9, y), (19, y)], "dw_brass", 1)
    facet(a, [(20, c - 8), (24, c - 8), (28, c - 4), (28, c + 4), (24, c + 8), (20, c + 8), (20, c + 3), (23, c), (20, c - 3)], "dw_steel", 1.6)
    diamond(a, 26, c, 3, 0, "dw_dark")
    for x, tone in ((4, 1), (9, 0), (14, 1)):                                        # the hum
        path(a, [(x + 2, c - 3), (x, c - 1), (x, c + 1), (x + 2, c + 3)], "dw_hum", tone)
    disc(a, 18, c, 1.5, "dw_hum", 0), a.put(19, c + 1, "dw_hum", 1)
    collar(a, 29, 30, c, 2, "dw_brass")
    grip(a, 31, 43, c, 0)
    collar(a, 44, 45, c, 2, "dw_brass"), facet(a, [(46, c - 2), (49, c), (46, c + 2)], "dw_steel", 1.0)


def d_shield(a):
    """The gate: the door of a hall under the mountain, shut, with the fire inside shining through the crack."""
    w, h, cx = a.w - 2, a.h - 2, a.w // 2
    outer = [(8, 1), (w - 7, 1), (w - 7, 4), (w - 3, 4), (w - 3, 8), (w, 8), (w, h - 5), (w - 4, h), (5, h), (1, h - 5), (1, 8), (4, 8), (4, 4), (8, 4)]
    facet(a, outer, "dw_steel", 2.2)
    inner = [(10, 6), (w - 9, 6), (w - 9, 10), (w - 5, 10), (w - 5, h - 7), (w - 8, h - 4), (9, h - 4), (6, h - 7), (6, 10), (10, 10)]
    a.fill(shape(a, inner), "dw_stone", 1)
    path(a, inner + inner[:1], "dw_brass", 1), path(a, inner[:1] + inner[:1] + [inner[1]], "dw_brass", 0)
    m = ar.shrunk(shape(a, inner), 1)
    for y, x in zip(*np.nonzero(m)):
        if x < cx and x == cx - 1 or x > cx and x == cx + 1:
            a.put(x, y, "dw_lamp", 2)
        elif x == cx:
            a.put(x, y, "dw_lamp", 0 if 14 < y < h - 12 else 1)
        elif (x * 5 + y * 11) % 37 == 0:
            a.put(x, y, "dw_stone", 2)
        elif (x * 3 + y * 7) % 41 == 0:
            a.put(x, y, "dw_stone", 0)
    for s in (-1, 1):                                                              # on each leaf: a stepped frame, a hammer, a ring
        X = lambda n: cx + s * n
        path(a, [(X(4), 14), (X(8), 14), (X(8), 18), (X(12), 18), (X(12), h - 13), (X(8), h - 13), (X(8), h - 9), (X(4), h - 9), (X(4), 14)], "dw_brass", 1)
        path(a, [(X(4), 14), (X(8), 14), (X(8), 18), (X(12), 18)], "dw_brass", 0)
        for y0 in (21, 48):
            diamond(a, X(8), y0, 3, 0, "dw_dark")
        rect(a, sorted_box(X(5), 26, X(11), 30), "dw_dark", 1), line(a, [(X(5), 26), (X(11), 26)], "dw_edge", 1), line(a, [(X(5), 30), (X(11), 30)], "dw_dark", 3)     # hammers
        for y0 in range(31, 44):
            a.put(cx + s * 8 - 1, y0, "dw_ox", 0), a.put(cx + s * 8, y0, "dw_ox", 1), a.put(cx + s * 8 + 1, y0, "dw_ox", 2)
        for x, y in ((0, 0), (1, 1), (1, 2), (0, 3), (-1, 2), (-1, 1)):
            a.put(X(3) + x, 36 + y, "dw_brass", 0 if y < 2 else 2)
    diamond(a, cx, 9, 5, 0, "dw_glass", "dw_brass")                                    # a keystone of green glass
    for x, y in ((3, 12), (3, 30), (3, h - 9), (w - 2, 12), (w - 2, 30), (w - 2, h - 9)):
        a.put(x, y, "dw_brass", 0)


def sorted_box(x0, y0, x1, y1):
    return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]


def d_anvil(a):
    """The chained anvil: a short steel handle; the anvil itself swings from it (ANVIL)."""
    c = a.h // 2
    haft(a, 6, 30, c)
    facet(a, [(1, c - 3), (6, c - 3), (6, c + 5), (4, c + 7), (1, c + 5)], "dw_brass", 1.3), a.put(4, c + 4, "dw_dark", 2), a.put(3, c + 4, "dw_dark", 2)
    for x in (12, 22):
        diamond(a, x, c, 3, 0, "dw_dark")
    collar(a, 31, 32, c, 2, "dw_brass"), grip(a, 33, 47, c), cap(a, 50, c)


# ---- two hands -----------------------------------------------------------------------------------------------------------------------
def d_long(a):
    """The stair sword: its blade goes down to the point in steps, and up again in steps to the guard."""
    c = a.h // 2
    low = [(1, c + 1), (10, c + 3), (26, c + 3), (26, c + 4), (46, c + 4), (46, c + 5), (70, c + 5), (70, c + 6), (74, c + 6)]
    top = [(74, c - 6), (70, c - 6), (70, c - 5), (46, c - 5), (46, c - 4), (26, c - 4), (26, c - 3), (9, c - 3)]
    facet(a, low + top, "dw_steel", 1.7, keen=(0, 1, 3, 5), keen_width=2.4)
    for x0, x1 in ((28, 44), (48, 72)):
        rect(a, [x0, c - 1, x1, c + 1], "dw_dark", 1), line(a, [(x0, c - 1), (x1, c - 1)], "dw_dark", 2)
    for x in range(30, 73, 5):
        if x != 45:
            path(a, [(x - 1, c), (x, c - 1), (x + 1, c), (x, c + 1), (x - 1, c)], "dw_brass", 1), a.put(x, c - 1, "dw_brass", 0)
    line(a, [(8, c), (25, c)], "dw_steel", 0), line(a, [(8, c + 1), (25, c + 1)], "dw_steel", 2)
    for k, (x0, x1, r) in enumerate(((74, 77, 8), (78, 81, 11), (82, 84, 7))):              # the guard: three steps
        facet(a, [(x0, c - r), (x1, c - r), (x1, c + r), (x0, c + r)], "dw_brass" if k != 1 else "dw_steel", 1.3)
    diamond(a, 79, c, 5, 1, "dw_dark")
    grip(a, 85, 99, c), collar(a, 100, 101, c, 2, "dw_brass"), grip(a, 102, 111, c)
    facet(a, [(112, c - 2), (114, c - 4), (118, c - 4), (118, c + 4), (114, c + 4), (112, c + 2)], "dw_brass", 1.3), a.put(116, c, "dw_glass", 0), a.put(116, c + 1, "dw_glass", 1)


def d_pike(a):
    """The hooked pike: a square spike in front, below it a hook to pull with, above it a lug to push with."""
    c = a.h // 2
    haft(a, 30, 60, c), shaft(a, 60, 124, c, 1, "dw_ox")
    facet(a, [(1, c), (20, c - 4), (24, c - 4), (24, c + 4), (20, c + 4)], "dw_steel", 1.6, keen=(4,), keen_width=1.4)
    line(a, [(4, c), (23, c)], "dw_steel", 0), line(a, [(6, c + 1), (23, c + 1)], "dw_steel", 2)
    facet(a, [(30, c + 2), (38, c + 2), (38, c + 6), (34, c + 9), (34, c + 13), (40, c + 17), (52, c + 17), (46, c + 21), (34, c + 21), (27, c + 14), (27, c + 6)], "dw_dark", 1.6, keen=(7, 8, 9), keen_width=2.4)
    facet(a, [(29, c - 2), (29, c - 7), (27, c - 7), (27, c - 12), (38, c - 12), (38, c - 7), (36, c - 7), (36, c - 2)], "dw_dark", 1.6)
    line(a, [(29, c - 10), (36, c - 10)], "dw_brass", 1)
    facet(a, [(24, c - 5), (41, c - 5), (41, c + 5), (24, c + 5)], "dw_steel", 1.6)
    diamond(a, 32, c, 5, 1, "dw_dark"), a.put(30, c + 12, "dw_brass", 0), a.put(30, c + 9, "dw_brass", 0)
    collar(a, 42, 43, c, 2, "dw_brass"), collar(a, 59, 61, c, 2, "dw_brass")
    grip(a, 72, 91, c), collar(a, 70, 71, c, 2, "dw_brass"), collar(a, 92, 93, c, 2, "dw_brass")
    for x in (104, 113):
        collar(a, x, x + 1, c, 2, "dw_brass")
    facet(a, [(120, c - 3), (124, c - 3), (127, c), (124, c + 3), (120, c + 3)], "dw_steel", 1.3)


def d_staff(a):
    """The miner's pillar: a small stone column with runes that glow, and a square iron arm for a lamp (LAMP)."""
    c = a.h // 2
    shaft(a, 34, 112, c, 1, "dw_dark")
    facet(a, [(6, c - 5), (30, c - 5), (30, c + 5), (6, c + 5)], "dw_stone", 1.8)                # the column
    for x0, x1, r in ((3, 6, 7), (1, 2, 5), (30, 33, 7), (34, 36, 4)):
        facet(a, [(x0, c - r), (x1, c - r), (x1, c + r), (x0, c + r)], "dw_steel" if r != 5 else "dw_brass", 1.3)
    for k, bits in enumerate((((0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (1, -1), (2, 0)), ((0, -2), (1, -1), (2, 0), (1, 1), (0, 2)), ((0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (2, -2), (1, -1), (1, 1), (2, 2)), ((0, 0), (1, -1), (2, -2), (1, 1), (2, 2)))):
        for dx, dy in bits:
            a.put(9 + k * 5 + dx, c + dy, "dw_lamp", 0 if (dx + dy) % 2 else 1)
    path(a, [(4, c + 7), (4, c + 12), (15, c + 12)], "dw_steel", 1), path(a, [(5, c + 7), (5, c + 11), (15, c + 11)], "dw_steel", 0)      # the arm
    rect(a, [14, c + 11, 17, c + 13], "dw_brass", 1), a.put(14, c + 11, "dw_brass", 0)
    for x in (42, 50):
        diamond(a, x, c, 3, 0, "dw_dark")
    collar(a, 60, 61, c, 2, "dw_brass"), grip(a, 62, 81, c), collar(a, 82, 83, c, 2, "dw_brass"), diamond(a, 94, c, 3, 0, "dw_dark")
    facet(a, [(110, c - 2), (112, c - 2), (112, c - 4), (116, c - 4), (116, c + 4), (112, c + 4), (112, c + 2), (110, c + 2)], "dw_brass", 1.3)


# ---- great ---------------------------------------------------------------------------------------------------------------------------
def d_slab(a):
    """The mountain slab: a sword the size of a door, cut to a chisel at the end, three windows in it."""
    c = a.h // 2
    facet(a, [(2, c + 9), (13, c - 9), (84, c - 9), (84, c - 7), (96, c - 7), (96, c + 7), (90, c + 7), (90, c + 10), (3, c + 10)], "dw_steel", 2.4, keen=(7, 8), keen_width=3.4)
    line(a, [(4, c + 8), (13, c - 7)], "dw_edge", 0), line(a, [(5, c + 8), (14, c - 7)], "dw_edge", 1)
    channel = shape(a, [(19, c - 4), (92, c - 4), (92, c + 4), (14, c + 4)])
    a.fill(channel, "dw_dark", 1)
    line(a, [(19, c - 5), (92, c - 5)], "dw_brass", 1), line(a, [(14, c + 5), (92, c + 5)], "dw_brass", 0)
    for x in range(27, 88, 20):
        diamond(a, x, c, 4, 2, "dw_steel")
        for n in range(2):                                                          # knots between the windows: squares through squares
            x0 = x + 6 + n * 4
            if x0 < 84:
                path(a, [(x0, c), (x0 + 2, c - 2), (x0 + 4, c), (x0 + 2, c + 2), (x0, c)], "dw_brass", n), a.put(x0 + 2, c, "dw_glass", 0)
    for x, y in ((24, -7), (44, -7), (64, -7), (24, 0), (0, 0)):
        if y:
            line(a, [(x, c + y), (x + 7, c + y)], "dw_steel", 2)
    facet(a, [(96, c - 11), (99, c - 11), (99, c - 14), (104, c - 14), (104, c - 6), (107, c - 6), (107, c + 6), (104, c + 6), (104, c + 14), (99, c + 14), (99, c + 11), (96, c + 11)], "dw_brass", 1.6)
    diamond(a, 101, c, 5, 1, "dw_dark")
    for s in (-1, 1):
        a.put(101, c + 10 * s, "dw_glass", 0), a.put(102, c + 10 * s, "dw_glass", 1)
    grip(a, 108, 122, c), collar(a, 123, 124, c, 2, "dw_brass"), grip(a, 125, 136, c), cap(a, 140, c, 4)


def d_hammer(a):
    """The king's block: one squared lump of the mountain's own steel with a golden ram on it; both its faces are for hitting."""
    c = a.h // 2
    haft(a, 3, 60, c)
    facet(a, [(9, c - 25), (31, c - 25), (31, c + 25), (9, c + 25)], "dw_dark", 2.4)
    for s in (-1, 1):                                                              # the faces: a step wider, bright from use
        facet(a, [(6, c + 20 * s), (34, c + 20 * s), (34, c + 27 * s), (31, c + 29 * s), (9, c + 29 * s), (6, c + 27 * s)], "dw_steel", 2)
        line(a, [(10, c + 28 * s), (30, c + 28 * s)], "dw_edge", 0 if s < 0 else 1)
        rect(a, sorted_box(12, c + 7 * s, 28, c + 18 * s), "dw_dark", 2)
        box = [(12, c + 7 * s), (28, c + 7 * s), (28, c + 18 * s), (12, c + 18 * s), (12, c + 7 * s)]
        path(a, box, "dw_brass", 1), path(a, box[:2] if s > 0 else box[2:4], "dw_brass", 0)
        # a ram's head in straight lines, its horns stepped spirals
        y = lambda n: c + 12 * s + n + (0 if s > 0 else 1)
        for n, w in enumerate((1, 2, 2, 2, 1, 1, 1, 1)):                             # brow, eyes, a long narrow nose
            line(a, [(20 - w, y(n - 4)), (20 + w, y(n - 4))], "dw_brass", 1), a.put(20 - w, y(n - 4), "dw_brass", 0), a.put(20 + w, y(n - 4), "dw_brass", 2)
        a.put(18, y(-1), "dw_glass", 0), a.put(22, y(-1), "dw_glass", 0), a.put(20, y(3), "dw_brass", 3)
        for t in (-1, 1):
            path(a, [(20 + t, y(-4)), (20 + 7 * t, y(-4)), (20 + 7 * t, y(3)), (20 + 3 * t, y(3)), (20 + 3 * t, y(1))], "dw_brass", 0 if t < 0 else 1), a.put(20 + 5 * t, y(-1), "dw_brass", 1)
            path(a, [(20 + 5 * t, y(-1)), (20 + 5 * t, y(1)), (20 + 4 * t, y(1))], "dw_brass", 2)
    facet(a, [(5, c - 5), (35, c - 5), (35, c + 5), (5, c + 5)], "dw_brass", 1.5)
    diamond(a, 20, c, 5, 1, "dw_dark"), diamond(a, 11, c, 3, 0, "dw_dark"), diamond(a, 29, c, 3, 0, "dw_dark")
    facet(a, [(1, c), (4, c - 3), (5, c - 3), (5, c + 3), (4, c + 3)], "dw_steel", 1.2)
    diamond(a, 40, c, 4, 1), collar(a, 59, 61, c, 2, "dw_brass")
    grip(a, 62, 105, c), cap(a, 109, c, 4)


def d_great_axe(a):
    """The diamond axe: a frame of brass with a hole you can see her through, a blade of green old bronze on either side of it, a spike in front."""
    c = a.h // 2
    haft(a, 14, 60, c)
    facet(a, [(1, c), (12, c - 2), (16, c - 4), (16, c + 4), (12, c + 2)], "dw_steel", 1.4)
    for s in (-1, 1):
        Y = lambda n: c + s * n
        pts = [(20, Y(6)), (20, Y(10)), (16, Y(10)), (16, Y(14)), (8, Y(14)), (8, Y(18)), (3, Y(18)), (3, Y(21)), (29, Y(30)), (55, Y(21)), (55, Y(18)), (50, Y(18)), (50, Y(14)), (42, Y(14)), (42, Y(10)), (38, Y(10)), (38, Y(6))]
        m = facet(a, pts, "dw_patina", 1.8, keen=(7, 8), keen_width=3)                    # one broad plate each side, stepped at the back, its edge a shallow point
        for x, y, r in ((12, 18, 2.6), (45, 17, 2.2), (39, 22, 2.4), (19, 23, 1.8)):        # where the green is thicker
            for yy in range(a.h):
                for xx in range(a.w):
                    if m[yy, xx] and a.mat[yy, xx] == "dw_patina" and a.tone[yy, xx] == 1 and math.hypot((xx - x) / 1.7, yy - Y(y)) + 0.5 * math.sin(xx * 2.1 + yy) < r:
                        a.put(xx, yy, "dw_patina", 2)
        path(a, [(10, Y(19)), (29, Y(26)), (48, Y(19))], "dw_brass", 1)
    for y in range(a.h):                                                            # (nothing of the blades inside the frame)
        for x in range(a.w):
            if abs(x - 29) + abs(y - c) < 16:
                a.mat[y, x] = ""
    for (p, q) in (((13, 0), (29, -16)), ((29, -16), (45, 0)), ((45, 0), (29, 16)), ((29, 16), (13, 0))):              # the frame
        for w, mat, tone in ((2.4, "dw_brass", 1), (0.6, "dw_dark", 2)):
            for k in range(60):
                x, y = p[0] + (q[0] - p[0]) * k / 59, c + p[1] + (q[1] - p[1]) * k / 59
                disc(a, x, y, w, mat, tone)
    path(a, [(11, c), (29, c - 18), (47, c)], "dw_brass", 0), path(a, [(12, c + 2), (29, c + 19), (46, c + 2)], "dw_brass", 2)
    for s in (-1, 1):
        diamond(a, 29, c + 18 * s, 6, 0, "dw_dark"), diamond(a, 29, c + 18 * s, 2, 0, "dw_brass")
    haft(a, 14, 60, c), diamond(a, 29, c, 4, 1), diamond(a, 14, c, 3, 0), diamond(a, 45, c, 4, 0)
    collar(a, 58, 60, c, 2, "dw_brass"), grip(a, 61, 104, c), cap(a, 108, c, 4)


# ---- the shield on her arm (as lily_sets.held_tall) --------------------------------------------------------------------------------------
def held_gate(a):
    """The gate from the side: the door foreshortened, its far leaf narrower, the thickness of it toward her."""
    W, h, cx = 19, a.h - 2, 9
    m = shape(a, [(4, 1), (W - 3, 1), (W - 3, 4), (W - 1, 4), (W - 1, 8), (W, 8), (W, h - 5), (W - 2, h), (3, h), (1, h - 5), (1, 8), (2, 8), (2, 4), (4, 4)])
    edge(a, m, "dw_dark", 4)
    inner = ar.shrunk(m, 3)
    for y, x in zip(*np.nonzero(m)):
        a.put(x, y, "dw_steel", 0 if x < 3 or y < 3 else 2 if x > W - 2 or y > h - 2 else 1)
    for y, x in zip(*np.nonzero(inner)):
        a.put(x, y, "dw_stone", 0 if (x * 3 + y * 7) % 41 == 0 else 2 if (x * 5 + y * 11) % 37 == 0 or x > W - 5 else 1)
    for y, x in zip(*np.nonzero(inner & ~ar.shrunk(inner))):
        a.put(x, y, "dw_brass", 0 if x < cx and y < 20 else 1)
    core = ar.shrunk(inner)
    for y in range(a.h):                                                            # the crack, and the fire behind it
        for x, tone in ((cx - 1, 2), (cx, 0 if 14 < y < h - 12 else 1), (cx + 1, 2)):
            if core[y, x]:
                a.put(x, y, "dw_lamp", tone)
    for x in (6, 12):                                                              # on each leaf a hammer between two studs
        for y0 in (17, h - 11):
            a.put(x, y0, "dw_brass", 0), a.put(x, y0 - 1, "dw_dark", 1), a.put(x, y0 + 1, "dw_dark", 2), a.put(x - 1, y0, "dw_dark", 1), a.put(x + 1, y0, "dw_dark", 2)
        rect(a, [x - 1, 22, x + 1, 26], "dw_dark", 1), line(a, [(x - 1, 22), (x + 1, 22)], "dw_edge", 1), line(a, [(x - 1, 26), (x + 1, 26)], "dw_dark", 3)
        for y in range(27, 41):
            a.put(x, y, "dw_ox", 0 if x == 6 else 1)
    diamond(a, cx, 9, 3, 0, "dw_glass", "dw_brass")                                    # the keystone
    for y in (12, 30, h - 9):
        a.put(2, y, "dw_brass", 0), a.put(W - 1, y, "dw_brass", 1)


# ---- what hangs from them ------------------------------------------------------------------------------------------------------------
def lamp(a):
    """A square miner's lamp, lit."""
    rect(a, [5, 0, 7, 1], "dw_brass", 1)
    facet(a, [(3, 4), (5, 2), (7, 2), (9, 4)], "dw_brass", 1.0), rect(a, [1, 4, 11, 5], "dw_brass", 1), line(a, [(1, 4), (11, 4)], "dw_brass", 0)
    rect(a, [2, 6, 10, 13], "dw_lamp", 1), rect(a, [4, 8, 8, 12], "dw_lamp", 0), a.put(6, 11, "dw_lamp", 2), a.put(6, 12, "dw_lamp", 2)
    for x in (2, 6, 10):
        line(a, [(x, 6), (x, 13)], "dw_dark", 1 if x != 6 else 2)
    a.put(6, 9, "dw_lamp", 0), a.put(6, 10, "dw_lamp", 0), a.put(6, 11, "dw_lamp", 1)
    rect(a, [1, 14, 11, 15], "dw_brass", 1), line(a, [(1, 15), (11, 15)], "dw_brass", 2), rect(a, [5, 16, 7, 16], "dw_brass", 2)


def braid(a):
    """A braid out of somebody's beard, two brass rings on it."""
    for y in range(1, 22):
        k = y % 4
        for d in range(-1, 2):
            a.put(3 + d + (0 if k in (0, 2) else 0), y, "dw_beard", 2 if (d == 0 and k == 3) or (d == -1 and k == 1) or (d == 1 and k == 0) else 0 if d == -1 else 1)
    for y in (5, 16):
        rect(a, [1, y, 5, y + 1], "dw_brass", 1), a.put(1, y, "dw_brass", 0), a.put(2, y, "dw_brass", 0), a.put(5, y + 1, "dw_brass", 2)
    for x, y in ((1, 19), (1, 20), (2, 22), (3, 23), (4, 22), (5, 20), (5, 19), (3, 22)):
        a.put(x, y, "dw_beard", 0 if x < 3 else 2)


def anvil_only(a, y=0):
    """The anvil: face, horn, waist and foot, all square."""
    facet(a, [(1, y + 4), (6, y + 2), (21, y + 2), (21, y + 7), (7, y + 7)], "dw_steel", 1.6)
    line(a, [(6, y + 2), (21, y + 2)], "dw_edge", 0)
    facet(a, [(9, y + 7), (18, y + 7), (16, y + 10), (16, y + 12), (11, y + 12), (11, y + 10)], "dw_dark", 1.4)
    facet(a, [(7, y + 12), (20, y + 12), (22, y + 16), (5, y + 16)], "dw_steel", 1.6)
    diamond(a, 14, y + 5, 2, 0, "dw_brass"), rect(a, [12, y, 14, y + 1], "dw_brass", 1)


def anvil_end(a):
    """The anvil as it hangs in the game (there the chain is drawn link by link)."""
    anvil_only(a, 1)


def anvil(a):
    """The same at the end of its chain, for the sheet."""
    for y in range(1, 13):
        k = y % 4
        for x in ((13,) if k in (0, 1) else (12, 14)):
            a.put(x, y, "dw_steel", 0 if x < 14 else 2)
    anvil_only(a, 13)


ar.HANGS.update({"d_staff": ((16, 36), lamp, (13, 18), (6, 0)), "d_long": ((115, 19), braid, (7, 25), (3, 1)), "d_anvil": ((3, 15), anvil, (24, 31), (13, 1))})

DWARVEN = [
    ("D1  glass daggers (one of the pair)", d_dagger, (60, 21), (45, 10), 30, "one in each hand, dagger"),
    ("D2  square sword", d_sword, (74, 21), (58, 10), 35, "one hand, sword"),
    ("D3  slab axe", d_axe, (76, 53), (59, 26), 35, "one hand, axe"),
    ("D4  block mace", d_mace, (70, 35), (55, 17), 35, "one hand, mace"),
    ("D5  tuning fork", d_wand, (51, 23), (37, 11), 30, "one hand, wand (casts)"),
    ("D6  hall gate", d_shield, (43, 61), (21, 30), 0, "far arm, shield"),
    ("D7  stair sword", d_long, (120, 31), (92, 15), 35, "two hands, long sword"),
    ("D8  hooked pike", d_pike, (130, 45), (82, 22), 25, "two hands, spear"),
    ("D9  miner's pillar", d_staff, (118, 47), (72, 23), 55, "two hands, staff (casts)"),
    ("D10  mountain slab", d_slab, (147, 33), (115, 16), 35, "great sword"),
    ("D11  king's block hammer", d_hammer, (116, 63), (80, 31), 40, "great hammer"),
    ("D12  diamond axe (extra)", d_great_axe, (115, 63), (78, 31), 40, "great axe"),
    ("D13  chained anvil (extra)", d_anvil, (56, 21), (40, 10), 35, "one hand, flail"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    im = ar.panel("DWARVEN ARSENAL, draft  (four times art size, then in her hand)", DWARVEN)
    im.save(os.path.join(out, "dwarven.png"))
    print(im.size)


if __name__ == "__main__":
    main(sys.argv[1])
