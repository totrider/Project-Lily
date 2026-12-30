"""The other three types of basic weapon (Design/weapon-sets.md): wand (one hand, casts), staff (casts) and shield (on her far arm, beside a
one-handed weapon or a wand), each in the five materials with the shapes those have in lily_basic: wood = home-made, bronze = ancient, steel =
soldierly, gold = royal, gem = cut crystal in silver claws. Wands and staffs point left with the grip on the middle row. A shield has two
drawings: the front (its picture as a find) and the one on her arm, turned away from us (HELD). How they are held is in lily_wield.
Usage: python -I lily_basic_magic.py <out_dir>  -> basics.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_hook as lh
from lily_arsenals import curve, path, shape
from lily_basic import _bar, _bound, _line, _poly, _rect, disc, dots, grain, lash
from lily_hook import big, over
from lily_pixels import rgb

lh.MAT.update({
    "bm_glass": ("e8ffd8", "8ed070", "4c8c48", "1e4424"),       # bottle glass
    "bm_turq": ("d0fff4", "4cc8b4", "24867c", "0e4440"),
    "bm_spark": ("f4fcff", "7cc4ff", "3a78d8", "18386c"),
    "bm_paint": ("f08a70", "cc4a38", "962c24", "4a1410"),
    "bm_cloth": ("7c9cd8", "4668b0", "2e4684", "182548"),
})


def star(a, x, y, r, mat, tone, turn=-math.pi / 2, points=5, inner=0.45):
    pts = []
    for k in range(points * 2):
        t = turn + k * math.pi / points
        q = r if k % 2 == 0 else r * inner
        pts.append((x + q * math.cos(t), y + q * math.sin(t)))
    a.fill(shape(a, pts), mat, tone)


# ---- wands -----------------------------------------------------------------------------------------------------------------------
def wand_wood(a):       # a whittled twig with a cut-out star tied to its end: she made it herself
    c = a.h // 2
    _bar(a, 11, 25, c, 1, "haft"), _bar(a, 26, 40, c, 1, "haft")
    dots(a, "haft", 3, (18, c), (19, c), (23, c - 1), (37, c + 1))
    _poly(a, [(20, c - 1), (22, c - 4), (23, c - 3), (23, c - 1)], "haft", 1)
    star(a, 7, c, 6.6, "train", 1, math.pi)
    dots(a, "train", 0, (3, c - 1), (4, c - 1), (6, c - 3), (7, c - 3)), dots(a, "train", 2, (7, c + 2), (8, c + 1), (6, c + 1))
    lash(a, 12, 16, c, 2)
    lash(a, 28, 37, c, 1)


def wand_bronze(a):     # an old rod with a snake wound round it, a turquoise egg in its jaws
    c = a.h // 2
    _bar(a, 9, 41, c, 1, "brz")
    for k in range(27):
        x = 10 + k * 0.75
        y = c + 3 * math.sin(k * 0.78)
        if math.cos(k * 0.78) > -0.2:
            a.put(int(x), int(round(y)), "verd", 0 if y < c else 1), a.put(int(x) + 1, int(round(y)), "verd", 1 if y < c else 2)
    _poly(a, [(4, c - 4), (9, c - 5), (12, c - 2), (10, c), (7, c - 2)], "verd", 1), _poly(a, [(4, c + 4), (9, c + 4), (12, c + 1), (8, c + 1)], "verd", 2)
    dots(a, "brz", 0, (9, c - 3))
    disc(a, 4, c, 3, "bm_turq", 1), dots(a, "bm_turq", 0, (3, c - 1), (3, c - 2), (4, c - 2)), dots(a, "bm_turq", 2, (5, c + 2), (6, c + 1))
    _bound(a, 30, 38, c, 1, "leather"), disc(a, 41, c, 2, "brz", 1), dots(a, "brz", 0, (40, c - 1))


def wand_steel(a):      # a soldier's: a fluted rod, a small three-ribbed cage round a spark
    c = a.h // 2
    _bar(a, 13, 41, c, 1, "stl"), _line(a, [(14, c), (27, c)], "stl", 3)
    disc(a, 7, c, 2, "bm_spark", 1), dots(a, "bm_spark", 0, (6, c - 1), (7, c - 1), (6, c))
    for s in (-1, 1):
        path(a, [(1, c + s), (4, c + 4 * s), (9, c + 5 * s), (13, c + 2 * s)], "stl", 0 if s < 0 else 2, 1)
        path(a, [(2, c + s), (5, c + 3 * s)], "stl", 1)
    dots(a, "stl", 0, (1, c), (2, c)), _rect(a, [12, c - 3, 14, c + 3], "stl", 1), _line(a, [(12, c - 3), (12, c + 3)], "stl", 0)
    _rect(a, [27, c - 2, 28, c + 2], "stl", 1)
    _bound(a, 29, 38, c, 1, "leather"), _poly(a, [(39, c - 2), (42, c), (39, c + 2)], "stl", 2)


def wand_gold(a):       # a court wand: a ruby heart between two small wings, a pearl at the end
    c = a.h // 2
    _bar(a, 12, 41, c, 1, "gld")
    for x in range(15, 27, 4):
        dots(a, "gld", 3, (x, c - 1), (x + 1, c), (x + 2, c + 1))
    for s in (-1, 1):
        _poly(a, [(13, c + s), (9, c + 6 * s), (3, c + 7 * s), (6, c + 5 * s), (4, c + 5 * s), (8, c + 3 * s)], "gld", 0 if s < 0 else 2)
        disc(a, 9, c + 2 * s, 1.8, "ruby", 1)
    _poly(a, [(2, c), (8, c - 3), (10, c), (8, c + 3)], "ruby", 1), dots(a, "ruby", 0, (7, c - 2), (8, c - 2), (6, c - 1)), dots(a, "ruby", 2, (7, c + 2), (9, c + 2))
    _rect(a, [11, c - 2, 13, c + 2], "gld", 1), dots(a, "gld", 0, (11, c - 2), (11, c - 1))
    _rect(a, [27, c - 2, 28, c + 2], "gld", 1), _bound(a, 29, 38, c, 1, "ruby"), disc(a, 41, c, 2, "white", 1), dots(a, "white", 0, (40, c - 1))


def wand_gem(a):        # one long cut crystal in silver claws
    c = a.h // 2
    _poly(a, [(1, c), (10, c - 2), (17, c - 5), (21, c - 2), (21, c + 2), (15, c + 4), (8, c + 2)], "crystal", 1)
    _poly(a, [(1, c), (10, c - 2), (17, c - 5), (15, c - 1)], "crystal", 0), _poly(a, [(4, c + 1), (8, c + 2), (15, c + 4), (14, c + 1)], "crystal", 2)
    _line(a, [(17, c - 4), (15, c), (15, c + 3)], "crystal", 3), _line(a, [(2, c), (14, c)], "crystal", 0)
    for s in (-1, 1):
        _poly(a, [(25, c + 2 * s), (22, c + 5 * s), (18, c + 5 * s), (21, c + 2 * s)], "silver", 0 if s < 0 else 2)
    _rect(a, [20, c - 2, 26, c + 2], "silver", 1), _line(a, [(20, c - 2), (26, c - 2)], "silver", 0), dots(a, "indigo", 1, (23, c), (24, c))
    _bound(a, 27, 37, c, 1, "indigo"), _poly(a, [(38, c - 2), (40, c - 2), (43, c), (40, c + 2), (38, c + 2)], "crystal", 1), dots(a, "crystal", 0, (39, c - 1), (40, c - 1))


# ---- staffs ----------------------------------------------------------------------------------------------------------------------
def staff_wood(a):      # a forked branch with a glass marble tied in the fork, a rag and a bell of tin
    c = a.h // 2
    for x0, x1, d in ((20, 38, 0), (39, 55, 1), (56, 80, 0), (81, 104, 0)):
        _bar(a, x0, x1, c + d, 1, "haft")
    dots(a, "haft", 3, (32, c), (33, c), (47, c + 1), (75, c), (90, c), (91, c))
    for s, pts in ((-1, [(22, c), (17, c - 6), (10, c - 9), (3, c - 7)]), (1, [(22, c), (16, c + 6), (9, c + 8), (5, c + 7)])):
        path(a, pts, "haft", 1, 3), path(a, [(x, y - 1) for x, y in pts], "haft", 0)
    path(a, [(12, c - 9), (10, c - 12)], "haft", 1, 2)
    disc(a, 10, c, 5, "bm_glass", 1), disc(a, 11, c + 1, 3.4, "bm_glass", 2), disc(a, 9, c - 1, 2.6, "bm_glass", 1), dots(a, "bm_glass", 0, (7, c - 3), (8, c - 3), (7, c - 2), (12, c + 3))
    for x, y in ((9, c - 7), (12, c + 7)):
        _rect(a, [x, y - 1, x + 1, y + 1], "sinew", 1)
    _line(a, [(14, c - 6), (14, c + 5)], "sinew", 1)
    lash(a, 21, 27, c, 2), lash(a, 60, 78, c, 1)
    a.fill(shape(a, [(29, c + 1), (33, c + 1), (37, c + 8), (34, c + 12), (31, c + 7)]), "bm_cloth", 1), path(a, [(31, c + 3), (34, c + 10)], "bm_cloth", 2)


def staff_bronze(a):    # an ancient moon and sun: a crescent of old bronze holding a turquoise disc
    c = a.h // 2
    _bar(a, 20, 104, c, 1, "brz")
    outer, inner = a.mask("ellipse", [3, c - 12, 27, c + 12]), a.mask("ellipse", [-5, c - 9, 20, c + 9])
    a.fill(outer & ~inner, "brz")
    dots(a, "verd", 1, (22, c + 6), (23, c + 5), (21, c + 7), (17, c - 10), (18, c - 9), (24, c - 3)), dots(a, "verd", 0, (16, c - 10), (25, c + 2))
    disc(a, 11, c, 5, "brz", 1), disc(a, 11, c, 3.6, "bm_turq", 1), dots(a, "bm_turq", 0, (9, c - 2), (10, c - 2), (9, c - 1)), dots(a, "bm_turq", 2, (12, c + 2), (13, c + 1))
    _bar(a, 16, 21, c, 1, "brz")
    for x in (28, 33, 57, 81):
        _rect(a, [x, c - 2, x + 2, c + 2], "brz", 1), _line(a, [(x, c - 2), (x + 2, c - 2)], "brz", 0), _line(a, [(x, c + 2), (x + 2, c + 2)], "brz", 2)
    for x in range(37, 56, 4):
        dots(a, "brz", 3, (x, c), (x + 1, c - 1), (x + 1, c + 1), (x + 2, c))
    _bound(a, 60, 80, c, 1, "leather"), disc(a, 105, c, 3, "brz")


def staff_steel(a):     # a battle mage's: four blades round a ring, a spark hung in its middle, a spike at the foot
    c = a.h // 2
    _bar(a, 24, 98, c, 1, "stl")
    ring = a.mask("ellipse", [6, c - 8, 22, c + 8]) & ~a.mask("ellipse", [9, c - 5, 19, c + 5])
    for s in (-1, 1):
        _poly(a, [(11, c + 7 * s), (17, c + 7 * s), (15, c + 12 * s), (9, c + 12 * s)], "stl", 0 if s < 0 else 2)
        _poly(a, [(23, c + 2 * s), (27, c + 5 * s), (30, c + 5 * s), (28, c + 2 * s)], "stl", 1 if s < 0 else 2)
    _poly(a, [(1, c), (7, c - 3), (7, c + 3)], "stl", 0)
    a.fill(ring, "stl")
    _poly(a, [(10, c), (14, c - 4), (18, c), (14, c + 4)], "bm_spark", 1), _poly(a, [(10, c), (14, c - 4), (14, c)], "bm_spark", 0), dots(a, "bm_spark", 2, (15, c + 2), (14, c + 3), (16, c + 1))
    _rect(a, [21, c - 3, 26, c + 3], "stl", 1), _line(a, [(21, c - 3), (26, c - 3)], "stl", 0), dots(a, "stl", 3, (23, c), (24, c))
    for x in (52, 81):
        _rect(a, [x, c - 2, x + 2, c + 2], "stl", 1), dots(a, "stl", 0, (x, c - 2), (x + 1, c - 2))
    _bound(a, 55, 80, c, 1, "leather"), _poly(a, [(97, c - 2), (105, c), (97, c + 2)], "stl", 1), _line(a, [(97, c - 1), (103, c)], "stl", 0)


def staff_gold(a):      # a royal sun: a ruby in a ring of rays, two curled arms, engraved all the way down
    c = a.h // 2
    _bar(a, 24, 102, c, 1, "gld")
    star(a, 13, c, 12.6, "gld", 1, math.pi, 12, 0.66)
    for k in range(12):
        t = math.pi + k * math.pi / 6
        path(a, [(13 + 6 * math.cos(t), c + 6 * math.sin(t)), (13 + 11 * math.cos(t), c + 11 * math.sin(t))], "gld", 0 if math.sin(t) < 0.3 else 2)
    disc(a, 13, c, 6, "gld", 2), disc(a, 13, c, 4.4, "ruby", 1), disc(a, 14, c + 1, 2.6, "ruby", 2), disc(a, 12, c - 1, 2, "ruby", 1), dots(a, "ruby", 0, (10, c - 2), (11, c - 3), (11, c - 2), (15, c + 3))
    for s in (-1, 1):
        path(a, curve((30, c), (34, c + 12 * s), (26, c + 9 * s)), "gld", 0 if s < 0 else 1, 2), dots(a, "ruby", 1, (26, c + 8 * s))
    _rect(a, [27, c - 3, 31, c + 3], "gld", 1), _line(a, [(27, c - 3), (31, c - 3)], "gld", 0)
    for x in range(35, 53, 5):
        dots(a, "gld", 3, (x, c), (x + 1, c - 1), (x + 2, c), (x + 1, c + 1))
    for x in (54, 82):
        _rect(a, [x, c - 2, x + 2, c + 2], "gld", 1), dots(a, "gld", 0, (x, c - 2), (x + 1, c - 2)), dots(a, "ruby", 1, (x + 1, c))
    _bound(a, 57, 81, c, 1, "ruby"), disc(a, 103, c, 2.6, "gld", 1), dots(a, "gld", 0, (102, c - 1))


def staff_gem(a):       # a great cut crystal in four silver claws, two small ones floating beside it
    c = a.h // 2
    _bar(a, 26, 102, c, 1, "silver")
    _poly(a, [(1, c), (10, c - 7), (22, c - 5), (26, c), (22, c + 5), (10, c + 7)], "crystal", 1)
    _poly(a, [(1, c), (10, c - 7), (12, c - 1)], "crystal", 0), _poly(a, [(10, c - 7), (22, c - 5), (12, c - 1)], "crystal", 1), _poly(a, [(1, c + 1), (10, c + 7), (12, c + 1)], "crystal", 2)
    _poly(a, [(10, c + 7), (22, c + 5), (13, c + 1)], "crystal", 2), _line(a, [(12, c - 1), (22, c - 5)], "crystal", 0), _line(a, [(12, c + 1), (10, c + 6)], "crystal", 3), _line(a, [(12, c), (25, c)], "crystal", 0)
    for s in (-1, 1):
        path(a, [(31, c + 2 * s), (26, c + 7 * s), (17, c + 8 * s), (14, c + 6 * s)], "silver", 0 if s < 0 else 2, 2)
        _poly(a, [(5, c + 10 * s), (9, c + 12 * s), (13, c + 10 * s), (9, c + 9 * s)], "crystal", 0 if s < 0 else 2)
    _rect(a, [27, c - 3, 33, c + 3], "silver", 1), _line(a, [(27, c - 3), (33, c - 3)], "silver", 0), disc(a, 30, c, 1.4, "indigo", 1)
    for x in (54, 81):
        _rect(a, [x, c - 2, x + 2, c + 2], "silver", 1), dots(a, "silver", 0, (x, c - 2), (x + 1, c - 2))
    _bound(a, 57, 80, c, 1, "indigo"), _poly(a, [(101, c - 2), (105, c), (101, c + 2)], "crystal", 1)


# ---- shields (seen from the front; lit from the upper left) --------------------------------------------------------------------------
def rounded(a, m, mat, rim, rim_mat):
    """A shield's face with a rim of its own: lit at the upper left, shaded at the lower right."""
    ys, xs = np.nonzero(m)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    inner = m.copy()
    for _ in range(rim):
        p = np.pad(inner, 1)
        inner = inner & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    rx, ry = (xs.max() - xs.min()) / 2, (ys.max() - ys.min()) / 2
    for y, x in zip(ys, xs):
        f = (x - cx) / rx + (y - cy) / ry
        if inner[y, x]:
            a.put(x, y, mat, 2 if f > 0.75 else 1)
        else:
            a.put(x, y, rim_mat, 0 if f < -0.45 else 2 if f > 0.45 else 1)
    return inner


def shield_wood(a):     # a barrel lid: planks, a rope round the edge, her claw print painted on it
    c = a.w // 2
    m = a.mask("ellipse", [1, 1, a.w - 2, a.h - 2])
    inner = rounded(a, m, "train", 3, "sinew")
    for y, x in zip(*np.nonzero(m & ~inner)):
        if (x + y) % 4 == 0:
            a.put(x, y, "sinew", 3)
    for y, x in zip(*np.nonzero(inner)):
        if (x - 4) % 8 == 0:
            a.put(x, y, "train", 3)
        elif (x - 4) % 8 == 1:
            a.put(x, y, "train", 0)
        elif (x * 5 + y * 3) % 37 == 0 or (x * 5 + (y - 1) * 3) % 37 == 0:
            a.put(x, y, "train", 2)
    from lily_drack import CLAW
    rows = CLAW.strip("\n").split("\n")
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                for u in range(2):
                    for v in range(2):
                        a.put(c - 9 + 2 * x + u, a.h // 2 - 8 + 2 * y + v, "bm_paint", 1 if (x + y + u) % 5 else 0)
    for x, y in ((8, 9), (33, 32), (9, 33)):
        a.put(x, y, "stl", 1), a.put(x + 1, y + 1, "stl", 2)


def shield_bronze(a):   # an old round shield, one great beaten eye with rays, green in the grooves
    c = a.h // 2
    inner = rounded(a, a.mask("ellipse", [1, 1, a.w - 2, a.h - 2]), "brz", 4, "brz")
    ring = inner & ~a.mask("ellipse", [6, 6, a.w - 7, a.h - 7])
    a.fill(ring, "brz", 3)
    for k in range(16):
        t = k * math.pi / 8 + 0.2
        path(a, [(c + 10 * math.cos(t), c + 10 * math.sin(t)), (c + 14 * math.cos(t), c + 14 * math.sin(t))], "brz", 0 if math.sin(t) + math.cos(t) < 0.3 else 2)
    a.fill(shape(a, curve((c - 10, c), (c, c - 13), (c + 10, c)) + curve((c + 10, c), (c, c + 13), (c - 10, c))), "brz", 3)
    a.fill(shape(a, curve((c - 8, c), (c, c - 10), (c + 8, c)) + curve((c + 8, c), (c, c + 10), (c - 8, c))), "brz", 0)
    disc(a, c, c, 4, "bm_turq", 1), dots(a, "bm_turq", 0, (c - 2, c - 2), (c - 1, c - 3), (c - 2, c - 1)), _rect(a, [c, c - 2, c, c + 2], "bm_turq", 3)
    for x, y in ((7, 28), (8, 30), (10, 32), (30, 34), (32, 32), (34, 12), (12, 8), (36, 24), (5, 22), (28, 36)):
        dots(a, "verd", 1, (x, y), (x + 1, y)), a.put(x, y + 1, "verd", 2)


def shield_steel(a):    # a knight's: a pointed shield with a ridge down the middle, a cross of straps, rivets
    c = a.w // 2
    pts = [(1, 2), (a.w - 2, 2), (a.w - 2, 20)] + curve((a.w - 2, 20), (a.w - 4, 36), (c, a.h - 2)) + curve((c, a.h - 2), (3, 36), (1, 20))
    inner = rounded(a, shape(a, pts), "bm_cloth", 2, "stl")
    for y, x in zip(*np.nonzero(inner)):
        a.put(x, y, "bm_cloth", 1 if x < c else 2)
    for y, x in zip(*np.nonzero(inner)):
        if abs(x - c) <= 2 or 15 <= y <= 19:
            edge = x == c - 2 or y == 15
            a.put(x, y, "stl", 0 if edge else 2 if x == c + 2 or y == 19 else 1)
    _line(a, [(c, 5), (c, a.h - 7)], "stl", 0)
    for x, y in ((c, 9), (c, 30), (c - 10, 17), (c + 10, 17), (4, 3), (a.w - 5, 3)):
        a.put(x, y, "stl", 3)
    disc(a, c, 17, 4.4, "stl", 2), disc(a, c, 17, 3, "stl", 1), dots(a, "stl", 0, (c - 1, 15), (c - 2, 16), (c - 1, 16))


def shield_gold(a):     # a court shield: scalloped shoulders, two spread wings about a ruby
    c = a.w // 2
    pts = curve((1, 6), (6, 8), (9, 1)) + curve((9, 1), (c - 4, 5), (c, 1)) + curve((c, 1), (c + 4, 5), (a.w - 10, 1)) + curve((a.w - 10, 1), (a.w - 7, 8), (a.w - 2, 6)) \
        + curve((a.w - 2, 6), (a.w - 6, 20), (a.w - 3, 27)) + curve((a.w - 3, 27), (a.w - 8, 38), (c, a.h - 2)) + curve((c, a.h - 2), (7, 38), (2, 27)) + curve((2, 27), (5, 20), (1, 6))
    inner = rounded(a, shape(a, pts), "ruby", 3, "gld")
    for s in (-1, 1):                                                                # two gold wings spread over the red field
        for k, (tx, ty) in enumerate(((15, 11), (16, 17), (14, 23), (11, 28))):
            a.fill(shape(a, [(c + 3 * s, 21 + k * 2), (c + (tx - 5) * s, ty - 2), (c + tx * s, ty), (c + (tx - 4) * s, ty + 3), (c + 3 * s, 25 + k * 2)]) & inner, "gld", 0 if s < 0 and k < 2 else 1 if k < 3 else 2)
            path(a, [(c + 4 * s, 25 + k * 2), (c + (tx - 4) * s, ty + 3)], "gld", 3)
    for y in range(33, 40, 3):
        dots(a, "gld", 1, (c, y))
    disc(a, c, 25, 7, "gld", 1), disc(a, c, 25, 5, "gld", 2), disc(a, c, 25, 3.6, "ruby", 1), dots(a, "ruby", 0, (c - 2, 23), (c - 1, 23), (c - 2, 24)), dots(a, "gld", 0, (c - 5, 20), (c - 4, 19), (c - 6, 22))


def shield_gem(a):      # one flat cut crystal, six-sided, in a silver frame with claws
    c, m = a.w // 2, a.h // 2
    outer = [(c, 1), (a.w - 3, 11), (a.w - 3, a.h - 12), (c, a.h - 2), (2, a.h - 12), (2, 11)]
    rounded(a, shape(a, outer), "crystal", 2, "silver")
    o = [(c, 4), (a.w - 6, 13), (a.w - 6, a.h - 14), (c, a.h - 5), (5, a.h - 14), (5, 13)]
    i = [(c, 13), (c + 8, 18), (c + 8, m + 5), (c, m + 10), (c - 8, m + 5), (c - 8, 18)]
    for k, tone in enumerate((1, 2, 3, 2, 1, 0)):
        n = (k + 1) % 6
        _poly(a, [o[k], o[n], i[n], i[k]], "crystal", tone if tone < 3 else 2)
    _poly(a, i, "crystal", 1), _poly(a, [i[5], i[0], i[1], (c - 8, m + 3)], "crystal", 0)
    for k in range(6):
        _line(a, [o[k], i[k]], "crystal", 0 if k in (0, 5, 4) else 3)
    _line(a, i + [i[0]], "crystal", 3), _line(a, [i[5], i[0], i[1]], "white", 0)
    for x, y in (o[0], o[1], o[2], o[3], o[4], o[5]):
        disc(a, x, y, 1.6, "silver", 1), a.put(x - 1, y - 1, "silver", 0)
    dots(a, "indigo", 1, o[0], o[3])


# ---- the shields on her arm: she faces left, so we see the face foreshortened and the thick edge on the side toward her --------------------
def edge(a, m, mat, thick=3):
    """The shield's thickness: its outline moved toward her, dark, with a lit rim."""
    for d in range(thick, 0, -1):
        side = np.zeros_like(m)
        side[:, d:] = m[:, :-d]
        a.fill(side & ~m, mat, 2 if d < thick else 3)


def oval(a, w):
    return a.mask("ellipse", [1, 1, w, a.h - 2])


def held_wood(a):
    m = oval(a, 21)
    edge(a, m, "haft")
    inner = rounded(a, m, "train", 2, "sinew")
    for y, x in zip(*np.nonzero(m & ~inner)):
        if (x + y) % 3 == 0:
            a.put(x, y, "sinew", 3)
    for y, x in zip(*np.nonzero(inner)):
        if x in (6, 11, 16):
            a.put(x, y, "train", 3)
        elif x in (7, 12):
            a.put(x, y, "train", 0)
    from lily_drack import CLAW                                             # her claw print, half as wide as on the front
    rows = CLAW.strip("\n").split("\n")
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                for v in range(2):
                    a.put(11 - max(map(len, rows)) // 2 + x, a.h // 2 - 8 + 2 * y + v, "bm_paint", 1 if (x + y) % 5 else 0)


def held_bronze(a):
    m = oval(a, 21)
    edge(a, m, "brz")
    inner = rounded(a, m, "brz", 3, "brz")
    a.fill(inner & ~a.mask("ellipse", [5, 6, 17, a.h - 7]), "brz", 3)
    c, cx = a.h // 2, 11
    for k in range(12):
        t = k * math.pi / 6 + 0.26
        path(a, [(cx + 4.6 * math.cos(t), c + 9 * math.sin(t)), (cx + 6 * math.cos(t), c + 13 * math.sin(t))], "brz", 0 if math.sin(t) + math.cos(t) < 0.3 else 2)
    a.fill(shape(a, curve((cx - 5, c), (cx, c - 13), (cx + 5, c)) + curve((cx + 5, c), (cx, c + 13), (cx - 5, c))), "brz", 3)
    a.fill(shape(a, curve((cx - 4, c), (cx, c - 10), (cx + 4, c)) + curve((cx + 4, c), (cx, c + 10), (cx - 4, c))), "brz", 0)
    a.fill(a.mask("ellipse", [cx - 2, c - 4, cx + 2, c + 4]), "bm_turq", 1), dots(a, "bm_turq", 0, (cx - 1, c - 2), (cx - 1, c - 1)), _line(a, [(cx, c - 2), (cx, c + 2)], "bm_turq", 3)
    for x, y in ((4, 27), (6, 32), (15, 33), (18, 27), (6, 9)):
        a.put(x, y, "verd", 1), a.put(x, y + 1, "verd", 2)


def held_steel(a):
    pts = [(1, 3), (20, 2), (21, 20)] + curve((21, 20), (20, 35), (12, a.h - 2)) + curve((12, a.h - 2), (2, 35), (1, 20))
    m, r = shape(a, pts), 10
    edge(a, m, "stl")
    inner = rounded(a, m, "bm_cloth", 1, "stl")
    for y, x in zip(*np.nonzero(inner)):
        a.put(x, y, "bm_cloth", 1 if x < r else 2)
        if abs(x - r) <= 1 or 15 <= y <= 18:
            a.put(x, y, "stl", 0 if x == r - 1 or y == 15 else 2 if x == r + 1 or y == 18 else 1)
    for x, y in ((r, 8), (r, 29), (4, 16), (17, 16)):
        a.put(x, y, "stl", 3)
    a.fill(a.mask("ellipse", [r - 3, 12, r + 3, 21]), "stl", 2), a.fill(a.mask("ellipse", [r - 2, 13, r + 1, 19]), "stl", 1), dots(a, "stl", 0, (r - 1, 14), (r - 2, 15), (r - 1, 15))


def held_gold(a):
    pts = curve((1, 6), (3, 8), (5, 1)) + curve((5, 1), (8, 5), (11, 1)) + curve((11, 1), (14, 5), (17, 1)) + curve((17, 1), (19, 8), (21, 6)) \
        + curve((21, 6), (19, 20), (21, 27)) + curve((21, 27), (18, 37), (11, a.h - 2)) + curve((11, a.h - 2), (4, 37), (1, 27)) + curve((1, 27), (3, 20), (1, 6))
    m, r = shape(a, pts), 11
    edge(a, m, "gld")
    inner = rounded(a, m, "ruby", 2, "gld")
    for s in (-1, 1):
        for k, (tx, ty) in enumerate(((7, 11), (8, 17), (7, 23))):
            a.fill(shape(a, [(r + s, 20 + k * 2), (r + (tx - 2) * s, ty - 2), (r + tx * s, ty), (r + (tx - 2) * s, ty + 3), (r + s, 25 + k * 2)]) & inner, "gld", 0 if s < 0 and k < 2 else 1 if k < 2 else 2)
            path(a, [(r + 2 * s, 25 + k * 2), (r + (tx - 2) * s, ty + 3)], "gld", 3)
    a.fill(a.mask("ellipse", [r - 4, 18, r + 4, 32]), "gld", 1), a.fill(a.mask("ellipse", [r - 2, 21, r + 2, 29]), "ruby", 1), dots(a, "ruby", 0, (r - 1, 22), (r - 1, 23)), dots(a, "gld", 0, (r - 3, 21), (r - 2, 19))


def held_gem(a):
    m0 = a.h // 2
    outer = [(11, 1), (21, 11), (21, a.h - 12), (11, a.h - 2), (1, a.h - 12), (1, 11)]
    m = shape(a, outer)
    edge(a, m, "silver")
    rounded(a, m, "crystal", 1, "silver")
    o = [(11, 4), (19, 12), (19, a.h - 13), (11, a.h - 5), (3, a.h - 13), (3, 12)]
    i = [(11, 13), (15, 18), (15, m0 + 5), (11, m0 + 10), (7, m0 + 5), (7, 18)]
    for k, tone in enumerate((1, 2, 2, 2, 1, 0)):
        n = (k + 1) % 6
        _poly(a, [o[k], o[n], i[n], i[k]], "crystal", tone)
    _poly(a, i, "crystal", 1), _poly(a, [i[5], i[0], i[1], (7, m0 + 3)], "crystal", 0)
    for k in range(6):
        _line(a, [o[k], i[k]], "crystal", 0 if k in (0, 4, 5) else 3)
    _line(a, i + [i[0]], "crystal", 3), _line(a, [i[5], i[0], i[1]], "white", 0)
    for x, y in o:
        a.put(x, y, "silver", 1), a.put(x, y + 1, "silver", 2)
    dots(a, "indigo", 1, o[0], o[3])


HELD = {"w_wood_shield": held_wood, "w_bronze_shield": held_bronze, "w_steel_shield": held_steel, "w_gold_shield": held_gold, "w_gem_shield": held_gem}
HELD_SIZE, HELD_GRIP = (27, 43), (14, 21)                                    # its canvas, and where her far hand is behind it


def held(shield):
    """(picture, grip) of a shield on her arm."""
    a = lh.Art(*HELD_SIZE)
    HELD[shield](a)
    return a.render(), (HELD_GRIP[0] + 0.5, HELD_GRIP[1] + 0.5)


TYPES = {       # type -> drawings, canvas, where her fist closes, tip up on the sheet
    "wand": ((wand_wood, wand_bronze, wand_steel, wand_gold, wand_gem), (45, 19), (33, 9), 35),
    "staff": ((staff_wood, staff_bronze, staff_steel, staff_gold, staff_gem), (109, 29), (70, 14), 65),
    "shield": ((shield_wood, shield_bronze, shield_steel, shield_gold, shield_gem), (43, 43), None, None),
}
MATERIALS = ("wood", "bronze", "steel", "gold", "gem")
WEAPONS = [(f"w_{m}_{t}", f"{m} {t}", fn, size, at or (size[0] // 2, size[1] // 2), 35) for t, (fns, size, at, _) in TYPES.items() for m, fn in zip(MATERIALS, fns)]
IDS = {w[0] for w in WEAPONS}
SHIELDS = [w[0] for w in WEAPONS if w[0].endswith("_shield")]
# what casts -> its spell's glow and heart (the same list as DartWindow.Spells)
CASTERS = {"w_wood_wand": ("f0c050", "fff4c0"), "w_bronze_wand": ("3cc8a8", "d0fff4"), "w_steel_wand": ("5aa8ff", "f0f8ff"), "w_gold_wand": ("ff4a6c", "ffe0d8"),
           "w_gem_wand": ("9a80ff", "f0eaff"), "w_wood_staff": ("7cd060", "e8ffd8"), "w_bronze_staff": ("28b0a0", "ffe6b0"), "w_steel_staff": ("3a88f0", "dceeff"),
           "w_gold_staff": ("ffa820", "fff4b0"), "w_gem_staff": ("a8e4ff", "ffffff")}


def type_of(weapon):
    """"wand", "staff" or "shield", or None for any other weapon."""
    return weapon.rsplit("_", 1)[1] if weapon in IDS else None


NAMES = ("training", "bronze", "steel", "gold", "gemstone")


def main(out):
    """basics.png: every piece four times its art size, each shield also as she carries it."""
    K, gap = 4, 26
    rows = []
    for type_, (fns, (w, h), _, _) in TYPES.items():
        row = []
        for m, name, fn in zip(MATERIALS, NAMES, fns):
            a = lh.Art(w, h)
            fn(a)
            row.append((f"{name} {type_}", big(a.render(), K)))
            if type_ == "shield":
                row.append(("on her arm", big(held(f"w_{m}_shield")[0], K)))
        rows.append(row)
    img = np.zeros((sum(max(p.shape[0] for _, p in r) + 18 + gap for r in rows) + gap, max(sum(p.shape[1] + gap for _, p in r) for r in rows) + gap, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    labels, y = [], gap
    for row in rows:
        x = gap
        for text, p in row:
            over(img, p, x, y + 18), labels.append((x, y, text))
            x += p.shape[1] + gap
        y += max(p.shape[0] for _, p in row) + 18 + gap
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for lx, ly, text in labels:
        d.text((lx, ly), text, fill=(236, 226, 207, 255))
    os.makedirs(out, exist_ok=True)
    im.save(os.path.join(out, "basics.png"))
    print("basics", im.size)


if __name__ == "__main__":
    import lily_finds  # noqa: F401  (colours the drawings share)
    main(sys.argv[1])
