"""Four swords drawn again after the user's own pictures (2026-12-31), measured on those pictures: the crystal, gun, water and wave sword, and
what hangs from two of them. lily_finds takes them into its list.

    python -I Art/Pipeline/lily_redraws.py <out.png>      each with what hangs from it, enlarged
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import E, L, P, R

lf.M.update({                                                                           # light, base, shade, line
    "rcrystal": ("eef9ff", "a4cdf4", "5b86cf", "1b2550"),
    "rdeep": ("6f93e6", "3a56b4", "232f7a", "10163c"),
    "rglow": ("ffffff", "b9f1ff", "62b9ee", "1b2550"),
    "rsteel": ("f7f9ff", "cfd3e4", "a3a9c2", "3a3f58"),
    "rgun": ("b4b6bf", "7a7c88", "4b4c58", "1b1b26"),
    "rnavy": ("4d5a8c", "2b335c", "1b203f", "0d0f22"),
    "rwater": ("7fd0d8", "2f8a9c", "1f5f7e", "0d2740"),
    "rsea": ("5b8fd8", "2c56a6", "1f3a7c", "0d1c40"),
    "rfoam": ("e4ffff", "9fe0e6", "56a9bc", "12405a"),
    "rpale": ("ffffff", "d3e2e6", "93a9b4", "33434f"),
    "razure": ("4fd0e6", "1f93c4", "14609c", "0b2c50"),
    "rcloth": ("e8623c", "c03a22", "8c2418", "44100c"),
    "rhem": ("f0dc62", "bf9f2e", "866a1a", "40320a"),
    "rgold": ("fff0a0", "ecc02e", "b07a16", "4e300a"),
})


def at(x, keys):
    return float(np.interp(x, [k[0] for k in keys], [k[1] for k in keys]))


def leaf(a, root, tip, wide, bend=0.0, mats=("rcrystal", "rdeep")):
    """One long crystal leaf: a pale rim on its leading side, a rib, the dark of the crystal behind it, its edge torn once."""
    (x0, y0), (x1, y1) = root, tip
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    vx, vy = uy, -ux
    if vx > 0:                                                                         # (v points at the blade's side: there the light falls)
        vx, vy = -vx, -vy
    mid = lambda t: (x0 + ux * n * t + vx * bend * math.sin(t * math.pi), y0 + uy * n * t + vy * bend * math.sin(t * math.pi))
    half = lambda t: wide * math.sin(min(1.0, 0.25 + t * 0.9) * math.pi * 0.98) ** 0.8 if t < 0.9 else 0.3
    for k in range(int(n * 3) + 1):
        t = k / (n * 3)
        mx, my = mid(t)
        h = max(0.35, half(t))
        for j in (np.arange(-h, h + 0.01, 0.4) if t < 0.84 else (0.0,)):
            u = j / h
            mat, tone = (mats[0], 0) if u > 0.62 else (mats[0], 1) if u > 0.2 else (mats[0], 2) if u > -0.15 else (mats[1], 0) if u > -0.6 else (mats[1], 1)
            if t > 0.8:
                mat, tone = mats[0], 0 if u > -0.3 else 1                               # its tip is thin and clear
            a.put(int(round(mx + vx * j)), int(round(my + vy * j)), mat, tone)


def crystal_sword(a):
    """A long slender crystal blade with a dark hollow down its middle, two crests of torn crystal leaves, a glowing orb, a knotted grip."""
    c = a.h // 2
    half = [(1, 0), (5, 1.4), (12, 2.7), (22, 3.7), (27, 4.3), (29, 3.7), (42, 3.7), (50, 4.6), (56, 6), (62, 6)]
    for s in (-1, 1):                                                                  # the crests, from the back to the front
        for root, tip, w, b in (((63, 3), (70, 5.6), 1.0, 0), ((61, 3), (76, 8.6), 2.4, 0.6), ((60, 4), (73, 16), 2.7, 1.2), ((58, 4), (64, 16.5), 2.3, 1.5), ((57, 4.5), (57, 12.6), 1.6, 0.8)):
            leaf(a, (root[0], c + s * root[1]), (tip[0], c + s * tip[1]), w, b)
        L(a, [(48, c + s * 6), (52, c + s * 7), (55, c + s * 9)], "rcrystal", 1)        # a thorn that runs along the blade
        a.put(54, c + s * 8, "rcrystal", 2)
    for x in range(1, 61):
        h = at(x, half)
        n = int(round(h))
        for y in range(-n, n + 1):
            d = n - abs(y)
            if y == 0:
                m = ("rdeep", 2) if x > 9 else ("rcrystal", 1)
            elif d == 0:
                m = ("rcrystal", 0) if y < 0 else ("rcrystal", 1)
            elif d == 1:
                m = ("rcrystal", 1) if y < 0 else ("rcrystal", 2)
            elif abs(y) == 1 and x > 16:
                m = ("rdeep", 1)
            else:
                m = ("rcrystal", 2) if y < 0 else ("rdeep", 0)
            a.put(x, c + y, *m)
    for x in list(range(30, 44)) + [47, 48]:                                           # light caught inside the crystal
        a.put(x, c - 2, "rglow", 1 if x % 5 else 0)
    for x in (12, 13, 14, 20, 24, 25, 36, 37, 38, 39):
        a.put(x, c + 2, "rcrystal", 1)
    for s in (-1, 1):
        a.put(27, c + s * 5, "rcrystal", 0), a.put(26, c + s * 5, "rcrystal", 1)          # the small thorns on the edge
        a.put(53, c + s * 6, "rcrystal", 0), a.put(54, c + s * 7, "rcrystal", 0)
        L(a, [(52, c + s * 4), (57, c + s * 3), (60, c + s * 1)], "rcrystal", 0 if s < 0 else 1)
    E(a, [60, c - 4, 68, c + 4], "rdeep", 1)                                           # the orb
    E(a, [61, c - 3, 66, c + 2], "rglow", 2)
    E(a, [62, c - 2, 65, c + 1], "rglow", 1)
    R(a, [62, c - 1, 63, c], "rglow", 0), a.put(64, c - 2, "rglow", 0), a.put(66, c + 2, "rcrystal", 1)
    for x in range(69, 77):                                                            # the grip, its knots, the crystal at its end
        for y, t in ((-1, 0), (0, 1), (1, 2)):
            a.put(x, c + y, "rdeep" if x not in (69, 76) else "rcrystal", t)
    for x in (77, 80):
        for y in range(-2, 3):
            a.put(x, c + y, "rcrystal", 0 if y < 0 else 1 if y < 1 else 2)
    for x in (78, 79, 81):
        for y, t in ((-1, 0), (0, 1), (1, 2)):
            a.put(x, c + y, "rcrystal", t)
    P(a, [(82, c - 2), (86, c - 2), (90, c), (86, c + 2), (82, c + 2)], "rcrystal", 1)
    L(a, [(82, c - 2), (86, c - 2), (89, c)], "rglow", 0), L(a, [(83, c), (86, c)], "rglow", 2), L(a, [(82, c + 2), (86, c + 2)], "rcrystal", 2)


def gun_sword(a):
    """A very long plain blade that leans up to a hooked point, the back half of a revolver behind it, a beast engraved on the flat."""
    o = 8                                                                              # the row of the barrel
    top = [(1, o - 1), (6, o - 1), (13, o - 2.4), (44, o - 3.6), (72, o - 4.4)]
    low = [(1, o - 1), (4, o + 1), (8, o + 2.4), (22, o + 3.4), (44, o + 4.8), (63, o + 6), (64, o + 5), (66, o + 3), (69, o + 1.6), (73, o + 1)]
    for x in range(1, 74):
        y0, y1 = int(round(at(x, top))), int(round(at(x, low)))
        for y in range(y0, y1 + 1):
            up = y1 - y
            t = 0 if up == 0 else 1 if up == 1 else 2 if up == 2 else 1
            if y == y0:
                t = 2 if x > 13 else 1
            if y == y0 + 1 and x > 16:
                t = 0
            if x > 63:
                t = 1 if y > y0 + 1 else t
            a.put(x, y, "rsteel", t)
    for x in range(17, 60):                                                            # a soft sheen slanting over the flat
        for y in range(int(round(at(x, top))) + 2, int(round(at(x, low))) - 2):
            if (x + y) % 22 in (0, 1, 2, 3, 6) and not 40 < x < 63:
                a.put(x, y, "rsteel", 0)
    beast = ["...##.........###...",                                                # a winged lion striding, one paw raised, its tail curling up
             "..#+###....###.....#",
             ".######...###+....#.",
             "...#+###+###+....#..",
             "#..#############.#..",
             ".####+##########+...",
             "..#..##.+###..###...",
             "....##.......#..##.."]
    for j, row in enumerate(beast):
        for i, ch in enumerate(row):
            if ch != ".":
                a.put(42 + i, o - 3 + j, "rgun", 2 if ch == "#" else 0)
    # the revolver
    R(a, [72, o - 5, 81, o + 3], "rgun", 1)
    L(a, [(72, o - 5), (80, o - 5)], "rgun", 0), L(a, [(72, o + 3), (81, o + 3)], "rgun", 2)
    a.put(72, o - 5, "", 0), a.mat.__setitem__((o - 5, 72), "")
    R(a, [64, o - 1, 72, o + 1], "rgun", 1)                                            # the barrel lies on the blade's end
    L(a, [(64, o - 1), (72, o - 1)], "rgun", 0), L(a, [(64, o + 1), (72, o + 1)], "rgun", 2)
    R(a, [64, o - 1, 65, o + 1], "rnavy", 1), a.put(64, o - 1, "rgun", 0)
    R(a, [74, o - 4, 79, o + 1], "rnavy", 1)                                           # the cylinder
    L(a, [(74, o - 4), (79, o - 4)], "rgun", 0), L(a, [(74, o - 2), (78, o - 2)], "rnavy", 0), L(a, [(74, o), (78, o)], "rnavy", 2)
    a.put(73, o - 3, "rgun", 0), a.put(73, o + 2, "rgun", 0), a.put(80, o + 2, "rgun", 0)
    P(a, [(80, o - 5), (84, o - 6), (85, o - 5), (83, o - 3), (82, o - 1), (80, o - 1)], "rgun", 1)    # the hammer
    a.put(84, o - 6, "rgun", 0), a.put(85, o - 6, "rgun", 0)
    L(a, [(75, o + 4), (75, o + 6), (77, o + 8), (80, o + 8), (82, o + 6), (82, o + 4)], "rgun", 1)     # the trigger and its guard
    L(a, [(76, o + 7), (77, o + 8), (80, o + 8)], "rgun", 0)
    a.put(79, o + 4, "rgun", 0), a.put(79, o + 5, "rgun", 0), a.put(78, o + 6, "rgun", 1)
    # the grip: dark blue, waisted for the fingers
    gt = [(81, o - 2), (84, o - 1), (88, o + 1), (92, o + 3), (96, o + 6), (98, o + 9)]
    gb = [(81, o + 4), (84, o + 4), (87, o + 6), (90, o + 8), (93, o + 11), (96, o + 12), (98, o + 11)]
    for x in range(81, 99):
        y0, y1 = int(round(at(x, gt))), int(round(at(x, gb)))
        for y in range(y0, y1 + 1):
            a.put(x, y, "rnavy", 0 if y <= y0 + 1 and x < 96 else 2 if y >= y1 - 1 else 1)
    P(a, [(97, o + 8), (99, o + 10), (98, o + 14), (95, o + 13), (96, o + 11)], "rgun", 1)            # the butt cap, a lug for the chain
    L(a, [(97, o + 8), (96, o + 11), (95, o + 13)], "rgun", 0), L(a, [(99, o + 10), (98, o + 14)], "rgun", 2)
    a.put(81, o, "rgun", 0), a.put(81, o + 2, "rgun", 1)


def water_sword(a):
    """A long blade of clear water: a white streak along it, bubbles rising in it, foam boiling out of its heel; a sea dragon's head bites it
    from the back; a barbed hook sweeps back from the point."""
    c = 23
    top = [(1, c + 2), (10, c + 0.4), (22, c - 1), (38, c - 2.6), (55, c - 3.6), (70, c - 4.2), (84, c - 4)]
    low = [(1, c + 2), (8, c + 3), (16, c + 3.4), (30, c + 4.6), (46, c + 5.8), (72, c + 6.6), (84, c + 6)]
    P(a, [(3, c + 3), (9, c + 4), (14, c + 7), (22, c + 9), (31, c + 10), (26, c + 6), (30, c + 7), (42, c + 13), (28, c + 13), (16, c + 10), (8, c + 7)], "rwater", 1)      # the hook
    L(a, [(6, c + 4), (10, c + 6), (15, c + 8), (23, c + 10), (31, c + 11)], "rfoam", 0)
    L(a, [(27, c + 8), (34, c + 11), (40, c + 13)], "rfoam", 1)
    L(a, [(9, c + 7), (17, c + 10), (28, c + 12)], "rwater", 2)
    for x in range(1, 85):
        y0, y1 = int(round(at(x, top))), int(round(at(x, low)))
        for y in range(y0, y1 + 1):
            v = (y - y0) / max(1, y1 - y0)
            deep = x > 44 + 10 * abs(v - 0.55)                                         # sea green at the point, deep blue toward the hilt
            mat = "rsea" if deep else "rwater"
            t = 0 if y == y0 else 2 if v > 0.8 else 1
            a.put(x, y, mat, t)
        if 7 < x < 80:
            a.put(x, int(round(at(x, top) + (2 if x > 20 else 1))), "rfoam", 0 if x % 17 else 1)        # the light along it
            if 26 < x < 76:
                a.put(x, int(round(at(x, top) + 3)), "rwater" if x < 50 else "rsea", 0)
        if x > 14:
            a.put(x, y1, "rwater", 0 if x % 7 < 5 else 1)
    rnd = np.random.RandomState(5)                                                     # bubbles, thicker toward the hilt
    for _ in range(64):
        x = int(18 + 58 * rnd.rand() ** 0.8)
        y0, y1 = int(round(at(x, top))) + 4, int(round(at(x, low))) - 1
        if y1 <= y0:
            continue
        y = rnd.randint(y0, y1 + 1)
        a.put(x, y, "rfoam", (0, 1, 1, 2)[rnd.randint(4)])
        if rnd.rand() < 0.25:
            a.put(x + 1, y, "rfoam", 2)
    for x, y, r in ((73, 7, 2), (77, 8, 2), (81, 7, 2), (84, 4, 2), (84, 0, 2), (79, 4, 2)):       # the foam
        E(a, [x - r, c + y - r, x + r, c + y + r], "rfoam", 1)
        a.put(x - 1, c + y - 1, "rfoam", 0), a.put(x, c + y - 1, "rfoam", 0), a.put(x + 1, c + y + 1, "rfoam", 2), a.put(x, c + y + 1, "rfoam", 2)
    for x, y in ((75, 4), (80, 2), (76, 1), (82, 6), (78, 6)):
        a.put(x, c + y, "rsea", 0)
    # the dragon: its snout lies pale along the back, an amber eye under a blue brow that runs out into a horn, dark antlers, gold teeth
    P(a, [(62, c - 4), (68, c - 8), (75, c - 11), (84, c - 12), (90, c - 8), (90, c - 1), (84, c - 1), (74, c - 3)], "rnavy", 1)
    P(a, [(61, c - 4), (67, c - 8), (75, c - 11), (77, c - 9), (73, c - 6), (66, c - 4)], "razure", 0)
    L(a, [(63, c - 5), (68, c - 8), (75, c - 11)], "rfoam", 0)
    L(a, [(67, c - 4), (73, c - 6)], "razure", 1)
    P(a, [(87, c - 9), (90, c - 9), (92, c - 11), (97, c - 13), (92, c - 14), (90, c - 13), (88, c - 12)], "rgun", 2)          # the antlers
    P(a, [(88, c - 13), (91, c - 15), (91, c - 18), (93, c - 20), (97, c - 21), (93, c - 22), (90, c - 21), (88, c - 18)], "rgun", 2)
    L(a, [(88, c - 10), (90, c - 13), (92, c - 13), (96, c - 13)], "rgun", 1), L(a, [(89, c - 15), (90, c - 19), (92, c - 21), (96, c - 21)], "rgun", 1)
    a.put(94, c - 21, "rgun", 0), a.put(95, c - 13, "rgun", 0), a.put(89, c - 12, "rgun", 0)
    P(a, [(75, c - 11), (83, c - 13), (88, c - 21), (88, c - 14), (84, c - 9), (77, c - 8)], "rsea", 0)                # brow and horn
    L(a, [(76, c - 11), (83, c - 13), (86, c - 17), (88, c - 21)], "rpale", 0)
    L(a, [(78, c - 8), (84, c - 9), (87, c - 13)], "rsea", 1)
    R(a, [79, c - 7, 82, c - 5], "rgold", 1), L(a, [(79, c - 7), (81, c - 7)], "rgold", 0), a.put(81, c - 6, "rnavy", 2), a.put(82, c - 5, "rgold", 2)     # the eye
    P(a, [(83, c - 4), (86, c - 7), (92, c - 7), (89, c - 4), (91, c - 2), (86, c - 1), (81, c - 2)], "rsea", 0)       # the frill behind the jaw
    L(a, [(83, c - 4), (86, c - 7), (91, c - 7)], "rpale", 0), L(a, [(84, c - 2), (87, c - 3)], "rsea", 2)
    for x in (69, 73, 77):
        L(a, [(x + 2, c - 4), (x, c - 2), (x - 2, c - 1)], "rgold", 1), a.put(x + 2, c - 4, "rgold", 0), a.put(x + 1, c - 3, "rgold", 0)       # the teeth
        L(a, [(x + 3, c - 4), (x + 1, c - 2), (x, c - 1)], "rnavy", 1)                 # and the dark claws between them
    R(a, [88, c - 2, 91, c + 2], "rnavy", 1), L(a, [(88, c - 2), (91, c - 2)], "rnavy", 0)
    R(a, [88, c, 89, c + 1], "rgold", 1), a.put(88, c, "rgold", 0)
    lf.hbar(a, 92, 105, c, 1, "cord", "rgold", 2)
    R(a, [106, c - 1, 108, c + 1], "rnavy", 1), a.put(106, c - 1, "rnavy", 0), a.put(107, c - 1, "rnavy", 0)
    lf.loop(a, 111, c, 2, 2, "tin", 1)


def wave_sword(a):
    """A great blade that swells and narrows like a wave: bright blue inside a broad pale edge, barbs behind the point, torn fins at the
    hilt, gold work growing up its middle."""
    c = 16
    top = [(1, c + 0.5), (7, c - 3), (18, c - 3.6), (26, c - 6), (33, c - 9.4), (32.9, c - 9)]
    top2 = [(30, c - 3.5), (35, c - 4), (45, c - 6), (52, c - 5.8), (62, c - 4.8), (70, c - 5), (76, c - 6.8), (81, c - 9)]
    low = [(1, c + 0.5), (6, c + 2), (11, c + 3), (12, c + 1.6), (20, c + 3.4), (28, c + 5), (36, c + 3.6), (45, c + 2.4), (54, c + 3.4), (62, c + 5), (70, c + 7.4), (80, c + 10.6), (88, c + 12.6), (94, c + 13.5)]
    for x in range(1, 95):
        y0 = at(x, top) if x <= 31 else at(x, top2) if x <= 78 else c - 5
        y1 = at(x, low) if x <= 72 else 0
        y0, y1 = int(round(y0)), int(round(y1)) if x <= 72 else c + 4
        edge_t, edge_b = (2 if x > 8 else 9), (2 if x > 8 else 9)
        if 18 < x < 31:
            edge_t = int(round(2 + (x - 18) * 0.2))
        for y in range(y0, y1 + 1):
            u, d = y - y0, y1 - y
            if u < edge_t and x <= 78:
                a.put(x, y, "rpale", 0 if u == 0 else 1 if u == 1 else 2)
            elif d < edge_b and x <= 72:
                a.put(x, y, "rpale", 1 if d == 1 else 2 if x > 12 else 1)
            else:
                far = abs(x - 46) / 46
                v = abs(y - c + 1)
                a.put(x, y, "razure", 0 if far < 0.2 + 0.05 * v % 0.1 or (y - y0 == edge_t and x < 64) else 1 if x < 66 - v else 2)
    P(a, [(24, c - 4), (33, c - 10), (34, c - 9), (31, c - 5), (32, c - 3), (29, c - 3)], "rpale", 1)       # the big barb on the back
    L(a, [(20, c - 4), (26, c - 6), (33, c - 10)], "rpale", 0), L(a, [(28, c - 4), (31, c - 6)], "rpale", 2)
    P(a, [(1, c), (7, c - 4), (10, c - 2), (8, c + 1), (11, c + 4), (6, c + 2)], "rpale", 1)            # the point: one pale facet over another
    L(a, [(1, c), (7, c - 4)], "rpale", 0), L(a, [(2, c + 1), (8, c + 1)], "rpale", 2), L(a, [(4, c), (8, c - 1)], "rpale", 0)
    for x in range(9, 25):
        a.put(x, c, "razure", 0)                                                       # the fine groove out of the point
    # the long fin below, split in two
    P(a, [(70, c + 5), (75, c + 4), (78, c + 7), (84, c + 9), (88, c + 11), (96, c + 14), (86, c + 13), (78, c + 11), (71, c + 8)], "rpale", 1)
    L(a, [(70, c + 8), (78, c + 11), (86, c + 13), (95, c + 14)], "rpale", 2), L(a, [(76, c + 5), (80, c + 8), (87, c + 10), (95, c + 13)], "rpale", 0)
    P(a, [(77, c + 4), (84, c + 5), (90, c + 9), (83, c + 8)], "rpale", 1), L(a, [(77, c + 4), (84, c + 5), (90, c + 9)], "rpale", 0)
    # torn fins on the back
    P(a, [(72, c - 5), (78, c - 8), (81, c - 10), (81, c - 7), (86, c - 8), (89, c - 6), (91, c - 11), (95, c - 9), (98, c - 15), (99, c - 9), (96, c - 6), (88, c - 3), (74, c - 3)], "rpale", 1)
    for pts in ([(72, c - 6), (78, c - 8), (81, c - 10)], [(83, c - 8), (86, c - 8)], [(90, c - 9), (91, c - 11)], [(95, c - 9), (98, c - 15)]):
        L(a, pts, "rpale", 0)
    P(a, [(76, c - 4), (84, c - 6), (90, c - 5), (96, c - 6), (95, c - 3), (80, c - 2)], "razure", 2)
    # the crooked blade that hangs behind the hilt
    P(a, [(92, c + 3), (99, c + 3), (99, c + 7), (102, c + 10), (105, c + 8), (104, c + 5), (108, c + 7), (113, c + 8), (115, c + 7), (118, c + 11), (121, c + 17), (113, c + 12), (107, c + 11), (103, c + 13), (100, c + 13), (96, c + 8)], "razure", 1)
    L(a, [(99, c + 3), (99, c + 7), (102, c + 10), (105, c + 8), (104, c + 5), (108, c + 7), (113, c + 9), (115, c + 7)], "rpale", 0)
    L(a, [(116, c + 9), (119, c + 13), (121, c + 17)], "razure", 0), L(a, [(96, c + 8), (100, c + 13), (103, c + 13), (107, c + 11), (113, c + 12)], "razure", 2)
    for pts in ([(74, c + 7), (81, c + 10), (89, c + 12)], [(80, c + 5), (86, c + 8)], [(78, c - 6), (81, c - 7)], [(85, c - 6), (91, c - 8), (95, c - 7)], [(97, c - 9), (98, c - 13)], [(84, c - 7), (87, c - 7)]):
        L(a, pts, "rpale", 2)                                                          # the hollows of the fins
    # the gold: a small flower near the point, a stem that opens into scrolls by the hilt, a green stone
    def gold(pts, tone=1, w=1):
        L(a, pts, "rgold", tone, w)
    gold([(25, c), (36, c)], 0), gold([(26, c + 1), (33, c + 1)], 2)
    gold([(30, c - 3), (28, c - 3)], 1), gold([(31, c - 2), (31, c + 3)], 1), gold([(30, c + 4), (28, c + 3)], 2), a.put(31, c, "white", 0)
    gold([(61, c), (78, c)], 0), gold([(63, c + 1), (78, c + 1)], 2), R(a, [71, c - 1, 73, c + 1], "rgold", 1), a.put(72, c - 2, "rgold", 0), a.put(72, c + 2, "rgold", 2), a.put(72, c - 1, "white", 0)
    for s, t in ((-1, 0), (1, 1)):
        gold([(76, c + s), (79, c + s * 2), (80, c + s * 4), (78, c + s * 5), (76, c + s * 4)], t)              # a scroll curling back
        gold([(80, c + s * 2), (84, c + s * 5), (87, c + s * 6), (88, c + s * 4), (86, c + s * 3)], t)
        gold([(81, c + s * 3), (84, c + s * 6)], t + 1)
        gold([(86, c + s), (90, c + s * 3), (93, c + s * 6), (95, c + s * 7)], t, 2)                             # and the wings against the hilt
        gold([(91, c + s * 2), (95, c + s * 4)], t + 1)
    P(a, [(79, c), (82, c - 3), (85, c), (82, c + 3)], "rgold", 1), P(a, [(86, c), (91, c - 2), (95, c - 4), (95, c + 4), (91, c + 2)], "rgold", 1)
    gold([(80, c - 1), (82, c - 3), (84, c - 1)], 0), gold([(80, c + 1), (82, c + 3), (84, c + 1)], 2), gold([(88, c - 1), (94, c - 3)], 0), gold([(89, c + 1), (94, c + 3)], 2)
    gold([(76, c), (79, c)], 0)
    for x, y in ((82, 0), (83, -1), (84, 0), (83, 1)):
        a.put(x, c + y, "emerald", 0 if y < 0 else 1)
    R(a, [96, c - 2, 98, c + 2], "rgold", 1), L(a, [(96, c - 2), (98, c - 2)], "rgold", 0), L(a, [(96, c + 2), (98, c + 2)], "rgold", 2)
    for x in range(99, 115):                                                           # the grip: red stones in a silver lattice
        k = (x - 99) % 5
        for y in (-1, 0, 1):
            a.put(x, c + y, *(("ruby", 0 if y < 0 else 1) if k in (2, 3) and y != 1 or k == 2 else ("rgun", 0 if y < 0 else 1 if y == 0 else 2)))
    R(a, [113, c - 1, 114, c + 1], "rpale", 1)
    P(a, [(115, c - 1), (118, c - 4), (120, c - 2), (124, c), (120, c + 2), (118, c + 4), (115, c + 1)], "rgold", 1)
    L(a, [(116, c - 2), (118, c - 4), (120, c - 2), (123, c)], "rgold", 0), L(a, [(116, c + 2), (118, c + 4), (120, c + 2)], "rgold", 2), a.put(119, c, "rgold", 2)


def measured(fn, c, along, across):
    """The same drawing with other measures: every point moves before it is drawn, so lines stay one pixel wide. along = (column, new
    column) pairs, across = the same for rows, counted from the grip row c. Nowhere may it grow (gaps between the columns)."""
    def to(v, keys, base=0):
        return int(round(base + float(np.interp(v, [k[0] for k in keys], [k[1] for k in keys]))))

    class Moved:
        def __init__(self, a):
            self.a = a

        def __getattr__(self, name):
            return getattr(self.a, name)

        def xy(self, x, y):
            return to(x, along), to(y - c, across, c)

        def put(self, x, y, *tone):
            self.a.put(*self.xy(x, y), *tone)

        def mask(self, kind, pts, *width):
            if kind in ("poly", "line"):
                pts = [self.xy(x, y) for x, y in pts]
            else:
                pts = [*self.xy(pts[0], pts[1]), *self.xy(pts[2], pts[3])]
            return self.a.mask(kind, pts, *width)

    return lambda a: fn(Moved(a))


# The water and wave swords are one-handed and belong to one hero: as long as each other, about 0.8 of whoever holds them (measured on
# the user's pictures, the grip as the yardstick). They are drawn large above and brought to that length here.
def water_short(a):
    c = 23
    measured(water_sword, c, [(0, 0), (1, 1), (42, 35), (61, 53), (75, 64), (91, 75), (105, 86), (111, 90), (118, 97)],
             [(-23, -16), (-14, -11), (-5, -5), (0, 0), (7, 7), (13, 12), (20, 19)])(a)
    for x, y, mat, tone in ((66, -6, "rgold", 0), (67, -6, "rgold", 0), (68, -6, "rgold", 1), (66, -5, "rgold", 1), (67, -5, "rnavy", 2), (68, -5, "rgold", 2)):
        a.put(x, c + y, mat, tone)                                                     # the eye again, in a dark ring
    for x, y in ((65, -6), (69, -6), (65, -5), (69, -5)):
        a.put(x, c + y, "rnavy", 1)
    for x in (66, 67, 68):
        a.put(x, c - 7, "rnavy", 2)
    a.mat[c - 3:c + 4, 88:] = ""
    lf.loop(a, 90, c, 2, 2, "tin", 1)                                                  # the ring, whole
    for x in range(76, 86):                                                            # the antlers' ends curl up
        for y in range(1, c - 7):
            if a.mat[y, x] != "":
                a.mat[y - 1, x], a.tone[y - 1, x] = a.mat[y, x], a.tone[y, x]
                a.mat[y, x] = ""


def wave_short(a):
    measured(wave_sword, 16, [(0, 0), (1, 1), (11, 9), (34, 26), (61, 43), (78, 56), (98, 71), (113, 81), (124, 89), (128, 93)],
             [(-17, -13), (-6, -5), (-1, -1), (0, 0), (1, 1), (5, 5), (17, 14)])(a)


def ch_spike_beast(a):
    """The beast's head on the gun sword's chain: a long spike of a snout, a jagged mane, claws under the jaw, in dark silver."""
    P(a, [(1, 3), (6, 4), (8, 2), (13, 2), (15, 6), (13, 9), (9, 9), (6, 7)], "rgun", 1)
    L(a, [(1, 3), (6, 4), (8, 2), (9, 1)], "rgun", 0), L(a, [(3, 4), (7, 6)], "rgun", 2)      # the spike runs on into the brow
    for x in (10, 12, 14):
        L(a, [(x, 3), (x + 1, 1)], "rgun", 0)                                          # the mane's points along the skull
    P(a, [(5, 7), (8, 7), (6, 11)], "rgun", 1), P(a, [(9, 9), (11, 9), (10, 12)], "rgun", 1), P(a, [(13, 8), (15, 8), (14, 11)], "rgun", 1)
    for pts in ([(5, 7), (6, 11)], [(9, 9), (10, 12)], [(13, 9), (14, 11)]):
        L(a, pts, "rgun", 0)                                                           # claws under the jaw
    L(a, [(8, 7), (12, 7)], "rgun", 2), L(a, [(11, 5), (14, 6)], "rgun", 2), L(a, [(7, 6), (7, 8)], "rnavy", 1)        # the open mouth, the cheek
    a.put(9, 4, "ruby", 0), a.put(10, 4, "rnavy", 1)


def ch_red_cloth(a):
    """The water sword's cloth: knotted at the ring, folds of red widening to a gold hem, a green cord down it, two little spear tips."""
    P(a, [(5, 0), (7, 0), (8, 3), (12, 17), (0, 17), (4, 3)], "rcloth", 1)
    L(a, [(5, 3), (2, 16)], "rcloth", 0), L(a, [(4, 6), (1, 16)], "rcloth", 1), L(a, [(5, 6), (4, 16)], "rcloth", 2)
    L(a, [(7, 4), (9, 16)], "rcloth", 0), L(a, [(8, 5), (11, 16)], "rcloth", 2)
    L(a, [(6, 2), (6, 15)], "emerald", 2)
    for y in (4, 7, 10, 13):
        a.put(6, y, "emerald", 1)
    R(a, [5, 0, 7, 1], "rcloth", 0), a.put(7, 1, "rcloth", 2), a.put(5, 2, "rcloth", 2)
    for x in range(13):
        a.put(x, 16, "rhem", 0 if x % 4 else 1), a.put(x, 17, "rhem", 1 if x % 4 else 2)
    for x in (4, 8):
        a.put(x, 18, "sapphire" if x == 8 else "rhem", 1), a.put(x, 19, "tin", 0), a.put(x, 20, "tin", 1), a.put(x, 21, "tin", 2)


NEW = {                                                                                # id -> painter, canvas, the point her fist closes round, what hangs
    "w_spirit_sword": (crystal_sword, (94, 41), (73, 20), None),
    "w_gunblade": (gun_sword, (102, 26), (87, 13), ((97, 22), ch_spike_beast, 6, "rgun", (17, 14), "chain")),
    "w_water_sword": (water_short, (97, 40), (80, 23), ((90, 26), ch_red_cloth, 0, "rcloth", (13, 22), "cord")),
    "w_wave_sword": (wave_short, (94, 36), (76, 16), None),
}


HANGING = {i: n[3] for i, n in NEW.items() if n[3]}


def entry(name, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip, _ = NEW[name]
    return (name, label, fn, size, grip, tilt)


def sheet(path, z=6):
    pics = [Image.fromarray(lf.with_chain(lf.weapon(next(w for w in lf.WEAPONS if w[0] == n))[0], n), "RGBA") for n in NEW]
    out = Image.new("RGBA", (max(p.width for p in pics) * z + 24, sum(p.height * z + 16 for p in pics)), (60, 66, 84, 255))
    y = 8
    for p in pics:
        out.alpha_composite(p.resize((p.width * z, p.height * z), 0), (12, y))
        y += p.height * z + 16
    out.save(path)


if __name__ == "__main__":
    sheet(sys.argv[1])
