"""Seven dwarven weapons drawn again after pictures (2027-01-01): bevelled slabs of dark steel cut only in straight lines, squares stood on their corners
with holes right through them, thin brass knotwork, plaited dark red leather. Same sizes, fist points and names as in lily_arsenals5 (the lines about
them still fit: stairs on the square sword, windows in the slab, gold goats, no diamond in the diamond axe). In the game since the same day (`lily_finds`).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_arsenals5 import facet, hole
from lily_band import grid
from lily_finds import L, P, R
from lily_plainblades import bar

ST, DK, BR, OX, ED = "dw_steel", "dw_dark", "dw_brass", "dw_ox", "dw_edge"


def plait(a, x0, x1, c, half=2):
    """Leather plaited crosswise, a brass stud in every second crossing."""
    for x in range(x0, x1 + 1):
        for d in range(-half, half + 1):
            over = (x + d) % 4 == 0 or (x - d) % 4 == 0
            a.put(x, c + d, OX, 3 if over and d >= 0 else 2 if over else 0 if d < 0 else 1)
        if (x - x0) % 8 == 4 and x < x1 - 1:
            a.put(x, c, BR, 0)


def square(a, x, y, r=6, cut=1, mat=ST):
    """A square stood on its corner: bevelled steel, a brass line, a dark bed, a hole right through (cut 0: a brass stud)."""
    xx, yy = grid(a)
    d = abs(xx - x) + abs(yy - y)
    lit = (xx - x) + (yy - y) < 0
    a.fill(d <= r, mat, 1), a.fill((d == r) & lit, mat, 0), a.fill((d == r) & ~lit, mat, 2)
    if r >= 4:
        a.fill(d == r - 2, BR, 1), a.fill((d == r - 2) & (yy < y), BR, 0), a.fill(d < r - 2, DK, 2)
    elif r == 3:
        a.fill(d < 2, DK, 2)
    if cut:
        hole(a, x, y, cut)
    else:
        a.put(x, y, BR, 0)


def knot(a, x, y, r):
    """A square of brass bands woven over and under each other, on a dark bed."""
    xx, yy = grid(a)
    u, v = (xx - x) + (yy - y), (xx - x) - (yy - y)
    d = abs(xx - x) + abs(yy - y)
    a.fill(d <= r, BR, 1), a.fill((d == r) & (u < 0), BR, 0), a.fill((d == r) & (u > 0), BR, 2)
    a.fill((d < r - 1) & ((u % 2 == 1) | ((u % 4 == 2) & (v % 4 == 2))), BR, 3)
    a.fill((d < r - 1) & (u % 4 == 0) & (v % 4 == 0), BR, 0)


def pommel(a, x, c, r=4):
    square(a, x, c, r, 0)


def steel_haft(a, x0, x1, c):
    """A square steel shaft, a dark groove along it with a brass line in short lengths."""
    bar(a, x0, x1, c, 2, ST), L(a, [(x0 + 1, c), (x1 - 1, c)], DK, 2)
    for x in range(x0 + 2, x1 - 1):
        if (x - x0) % 6 < 4:
            a.put(x, c, BR, 0 if (x - x0) % 6 < 2 else 1)


def d_axe(a):
    """The slab axe: one heavy bar of squared blocks across a thick haft; below, a deep plate whose straight edge slants out into one long corner ahead;
    above, a cube with spikes, for whoever stands behind."""
    c, x = 26, 24
    for s in (-1, 1):                                                                      # the spikes of the cube behind
        P(a, [(x + 7 * s, c - 18), (x + 11 * s, c - 14), (x + 7 * s, c - 10)], DK, 0 if s < 0 else 1)
    P(a, [(x - 4, c - 20), (x, c - 24), (x + 4, c - 20)], DK, 0), L(a, [(x + 4, c - 20), (x + 1, c - 23)], DK, 1)
    facet(a, [(x - 7, c + 3), (x - 13, c + 9), (1, c + 25), (37, c + 25), (45, c + 17), (45, c + 11), (37, c + 11), (x + 10, c + 8), (x + 7, c + 3)], ST, 1.8, keen=(2,), keen_width=4.0)
    L(a, [(2, c + 24), (11, c + 9), (x - 7, c + 3)], ED, 0)                                    # the long corner's other side is ground too
    L(a, [(9, c + 20), (41, c + 20)], DK, 1), L(a, [(10, c + 19), (41, c + 19)], BR, 1)
    for s in (-1, 1):                                                                      # stepped studs beside the square
        for k in range(3):
            for q in range(3 - k):
                px, py = x + s * (8 + q * 2), c + 16 - k * 2
                if px < 37 and a.mat[py, px]:
                    a.put(px, py, BR, 0)
    bar(a, x + 8, 47, c, 3, DK), L(a, [(x + 8, c - 3), (47, c - 3)], ST, 0), L(a, [(x + 9, c), (46, c)], BR, 1)
    for q in range(x + 11, 46, 4):
        a.put(q, c, BR, 0), a.put(q + 1, c, BR, 0)
    facet(a, [(x - 8, c - 5), (x - 13, c), (x - 8, c + 5)], DK, 1.3, base=0)                     # the haft's own blunt end
    R(a, [x - 5, c - 9, x + 5, c - 6], DK, 2), L(a, [(x - 5, c - 9), (x - 5, c - 6)], DK, 1)
    for y0, y1, h in ((c - 20, c - 8, 7), (c - 6, c + 6, 8)):                                   # two dark blocks, bright along their lit sides
        facet(a, [(x - h, y0), (x + h, y0), (x + h, y1), (x - h, y1)], DK, 2.0), L(a, [(x - h, y1), (x - h, y0), (x + h, y0)], ST, 0)
    square(a, x, c - 14, 6), square(a, x, c, 7), square(a, x, c + 12, 6)
    square(a, 49, c, 5), plait(a, 53, 66, c), pommel(a, 70, c)


def d_great_axe(a):
    """The diamond axe: two broad green arrowheads, notched where they meet an open square frame of brass; a small square hangs in its middle and there is
    nothing else in it. A long spike ahead."""
    c, x = 31, 34
    for s in (-1, 1):
        pts = [(x, c + 30 * s), (x - 21, c + 13 * s), (x - 17, c + 8 * s), (x - 13, c + 11 * s), (x - 9, c + 6 * s), (x + 9, c + 6 * s), (x + 13, c + 11 * s), (x + 17, c + 8 * s), (x + 21, c + 13 * s)]
        m = a.mask("poly", pts)
        xx, yy = grid(a)
        out = (yy - c) * s + abs(xx - x) * 17 / 21.0                                            # the distance toward the two cutting sides
        a.fill(m, "dw_patina", 1 if s < 0 else 2), a.fill(m & (xx <= x), "dw_patina", 0 if s < 0 else 1)
        for px, py, r in ((-12, 14, 2.3), (-6, 22, 1.8), (9, 15, 2.6), (4, 23, 1.8), (15, 13, 1.3)):        # where it is greener
            a.fill(m & (np.hypot(xx - x - px, yy - c - py * s) < r), "dw_patina", 1 if px < 0 and s < 0 else 2 if px < 0 or s < 0 else 1)
        a.fill(m & (out > 26.4), "dw_patina", 3), a.fill(m & (out > 27.4), ED, 1 if s < 0 else 2), a.fill(m & (out > 28.8), ED, 0)
    P(a, [(1, c), (9, c - 3), (21, c - 4), (21, c + 4), (9, c + 3)], ST, 1), P(a, [(3, c + 1), (21, c + 1), (21, c + 4), (9, c + 3)], ST, 2), L(a, [(1, c), (9, c - 3), (21, c - 4)], ST, 0), L(a, [(3, c), (21, c)], ST, 0)
    frame = lambda r: [(x - r, c), (x, c - r), (x + r, c), (x, c + r)]
    xx, yy = grid(a)
    d = abs(xx - x) + abs(yy - c)
    ring = (d <= 16) & (d >= 9)
    a.fill(ring, BR, 1), a.fill((d == 16) & (yy < c), BR, 0), a.fill((d == 16) & (yy >= c), BR, 2), a.fill((d == 11) | (d == 14), BR, 3), a.fill((d == 13) & (yy > c), BR, 0), a.fill((d == 9) & (yy > c), BR, 0), a.fill((d == 9) & (yy < c), BR, 2)
    a.mat[d < 9] = ""
    bar(a, x - 9, x + 9, c, 1, BR), square(a, x, c, 4, 0, BR)
    for s in (-1, 1):
        knot(a, x, c + 16 * s, 7)
    bar(a, x + 15, 61, c, 3, BR), L(a, [(x + 16, c), (61, c)], BR, 3)
    for q in range(x + 18, 61, 4):
        a.put(q, c, BR, 0), a.put(q + 1, c, BR, 1)
    square(a, 62, c, 6, 1, BR), plait(a, 67, 104, c), pommel(a, 109, c, 5)


RAM = """
...ooo.......ooo...
..o...o.....o...o..
.o.....o###o.....o.
.o..oo.#####.oo..o.
.o.o..o#####o..o.o.
.o.o...#####...o.o.
.o..ooo#x#x#ooo..o.
..o...#######...o..
...oo..#####..oo...
.......#####.......
........###........
........###........
.......#####.......
.......#x#x#.......
........###........
"""


def ram(a, x, y):
    """A ram's head seen from the front, its horns rolled up on either side; its crown points toward the tip of the weapon."""
    rows = RAM.strip("\n").split("\n")
    for k, row in enumerate(rows):
        for n, ch in enumerate(row):
            if ch != ".":
                a.put(x + k - len(rows) // 2, y + n - len(row) // 2, BR, 3 if ch == "x" else 0 if ch == "#" and k < 5 or ch == "o" and n < 9 else 1)


def d_hammer(a):
    """The king's block: one flat slab with broad bevels all round, a gold ram let into each half, a knotted steel strap over its middle."""
    c = 31
    facet(a, [(7, c - 29), (33, c - 29), (36, c - 26), (36, c + 26), (33, c + 29), (7, c + 29), (4, c + 26), (4, c - 26)], ST, 4.0)
    for s in (-1, 1):
        R(a, [8, min(c + 7 * s, c + 25 * s), 32, max(c + 7 * s, c + 25 * s)], DK, 1)
        y0, y1 = sorted((c + 7 * s, c + 25 * s))
        L(a, [(8, y1), (8, y0), (32, y0)], DK, 3), L(a, [(9, y1), (32, y1), (32, y0 + 1)], ST, 0)
        ram(a, 20, c + 16 * s)
        L(a, [(5, c + 28 * s), (35, c + 28 * s)], ED, 0 if s < 0 else 2)
    facet(a, [(1, c - 5), (39, c - 5), (39, c + 5), (1, c + 5)], ST, 1.8)
    L(a, [(3, c - 3), (37, c - 3)], BR, 0), L(a, [(3, c + 3), (37, c + 3)], BR, 1)
    for x in (8, 32):
        square(a, x, c, 3, 0)
    knot(a, 20, c, 7)
    steel_haft(a, 40, 60, c), square(a, 47, c, 4)
    bar(a, 60, 61, c, 3, BR), plait(a, 62, 104, c), pommel(a, 109, c, 5)


def d_pike(a):
    """The hooked pike: a long broad spike that grows in two steps; under its root a fang cut in straight lines that looks back at her: it pulls; above it a
    short squared lug to push with."""
    c, x = 22, 40
    facet(a, [(x - 5, c + 4), (x - 5, c + 9), (x + 1, c + 20), (x + 19, c + 20), (x + 9, c + 13), (x + 6, c + 9), (x + 6, c + 4)], ST, 1.6, keen=(1, 2), keen_width=3.0)
    facet(a, [(x - 3, c - 4), (x - 3, c - 8), (x - 6, c - 8), (x - 6, c - 13), (x + 6, c - 13), (x + 6, c - 8), (x + 3, c - 8), (x + 3, c - 4)], ST, 1.6)
    L(a, [(x - 3, c - 10), (x + 4, c - 10)], BR, 0)
    for s in (-1, 1):
        P(a, [(0, c), (16, c + 4 * s), (16, c + 6 * s), (31, c + 7 * s), (34, c + 4 * s), (34, c)], ST, 1 if s < 0 else 2)
        L(a, [(0, c), (16, c + 4 * s), (16, c + 6 * s), (31, c + 7 * s)], ED, 0 if s > 0 else 1), L(a, [(31, c + 7 * s), (34, c + 4 * s)], ST, 0 if s < 0 else 2)
        L(a, [(17, c + 4 * s), (30, c + 4 * s)], DK, 2), L(a, [(18, c + 3 * s), (29, c + 3 * s)], BR, 0 if s < 0 else 1)
    L(a, [(2, c), (34, c)], ST, 0)
    P(a, [(x - 7, c - 4), (x + 7, c - 4), (x + 9, c - 2), (x + 9, c + 2), (x + 7, c + 4), (x - 7, c + 4)], ST, 1), L(a, [(x - 7, c - 4), (x + 7, c - 4)], ST, 0), L(a, [(x - 7, c + 4), (x + 7, c + 4), (x + 9, c + 2)], ST, 2)
    square(a, x, c, 8, 3), square(a, x + 1, c + 12, 4)
    steel_haft(a, x + 9, 70, c), bar(a, 71, 126, c, 1, OX), bar(a, 70, 71, c, 3, BR)
    bar(a, 78, 79, c, 3, BR), plait(a, 80, 97, c), bar(a, 98, 99, c, 3, BR)
    for q in (108, 118):
        square(a, q, c, 3, 0)
    P(a, [(125, c - 3), (129, c - 3), (134, c), (129, c + 3), (125, c + 3)], ST, 1), L(a, [(125, c - 3), (129, c - 3), (134, c)], ST, 0), L(a, [(125, c + 3), (129, c + 3), (133, c + 1)], ST, 2)


def d_sword(a):
    """The square sword: short and broad, cut off dead straight, a little wider there than at the hilt; a line of small brass stairs in its channel."""
    c = 10
    facet(a, [(1, c - 7), (10, c - 7), (14, c - 5), (43, c - 5), (43, c + 5), (14, c + 5), (10, c + 7), (1, c + 7)], ST, 1.8, keen=(4, 5, 6, 7), keen_width=2.6)
    R(a, [9, c - 2, 41, c + 2], DK, 1), L(a, [(9, c + 2), (9, c - 2), (41, c - 2)], DK, 3), L(a, [(10, c + 2), (41, c + 2)], DK, 0)
    for x in range(11, 41):                                                                # the stairs: an even line of brass, up two and down two
        y = c + (1, 1, 1, 0, 0, -1, -1, -1, 0, 0)[(x - 11) % 10]
        a.put(x, y, BR, 0 if y < c else 1)
    facet(a, [(42, c - 6), (44, c - 6), (44, c - 9), (50, c - 9), (50, c - 5), (52, c - 5), (52, c + 5), (50, c + 5), (50, c + 9), (44, c + 9), (44, c + 6), (42, c + 6)], ST, 1.6)
    square(a, 47, c, 5)
    for s in (-1, 1):
        L(a, [(46, c + 7 * s), (48, c + 7 * s)], BR, 0 if s < 0 else 1)
    plait(a, 53, 64, c)
    facet(a, [(65, c - 3), (67, c - 3), (67, c - 5), (72, c - 5), (72, c + 5), (67, c + 5), (67, c + 3), (65, c + 3)], BR, 1.4), R(a, [69, c - 1, 70, c + 1], "dw_glass", 1), a.put(69, c - 1, "dw_glass", 0)


def d_long(a):
    """The stair sword: three steps down to the point on either edge, a square in the heart of every step, the biggest nearest the hilt."""
    c = 15
    low = [(1, c), (9, c + 3), (27, c + 3), (29, c + 5), (49, c + 5), (51, c + 7), (74, c + 7)]
    facet(a, low + [(x, 2 * c - y) for x, y in reversed(low[1:])], ST, 1.8, keen=(0, 1, 2, 3, 4, 5), keen_width=2.0)
    L(a, [(4, c), (74, c)], DK, 1), L(a, [(5, c - 1), (26, c - 1)], ST, 0), L(a, [(5, c + 1), (26, c + 1)], ST, 2)
    for x0, x1, h in ((31, 48, 2), (53, 73, 3)):
        R(a, [x0, c - h, x1, c + h], DK, 1), L(a, [(x0, c + h), (x0, c - h), (x1, c - h)], DK, 3), L(a, [(x0 + 1, c + h), (x1, c + h)], ST, 0)
        L(a, [(x0 + 2, c), (x1 - 1, c)], BR, 1)
    for x, r in ((18, 2), (39, 3), (63, 5)):
        square(a, x, c, r, 1 if r > 2 else 0) if r != 3 else square(a, x, c, 4)
    for x in (33, 45, 55, 71):
        L(a, [(x, c - 1), (x, c + 1)], BR, 0)
    for x0, x1, r, m in ((74, 76, 9, ST), (77, 81, 13, ST), (82, 84, 7, ST)):                    # the guard, in steps too
        facet(a, [(x0, c - r), (x1, c - r), (x1, c + r), (x0, c + r)], m, 1.3)
    for s in (-1, 1):
        R(a, [78, min(c + 8 * s, c + 11 * s), 80, max(c + 8 * s, c + 11 * s)], BR, 1), a.put(78, c + (8 if s > 0 else -11), BR, 0), a.put(79, c + (10 if s > 0 else -9), BR, 3)
    square(a, 79, c, 6)
    plait(a, 85, 99, c), bar(a, 100, 101, c, 3, BR), plait(a, 102, 111, c)
    facet(a, [(112, c - 3), (113, c - 5), (118, c - 5), (118, c + 5), (113, c + 5), (112, c + 3)], BR, 1.4), R(a, [115, c - 1, 116, c + 1], "dw_glass", 1), a.put(115, c - 1, "dw_glass", 0)


def d_slab(a):
    """The mountain slab: a mountain laid on its side and sharpened: its back climbs in crags to a peak with snow on it and down again, its foot is the edge;
    three windows right through it."""
    c = 16
    back = [(4, c + 4), (11, c - 4), (20, c - 4), (23, c - 8), (31, c - 8), (38, c - 15), (43, c - 10), (46, c - 11), (50, c - 7), (54, c - 7), (60, c - 13), (66, c - 7), (69, c - 7), (80, c - 7), (82, c - 8), (97, c - 8)]
    pts = back + [(97, c + 9), (90, c + 9), (88, c + 13), (1, c + 13)]
    facet(a, pts, ST, 2.0, keen=(len(pts) - 2,), keen_width=4.2)
    L(a, [(1, c + 12), (4, c + 4), (11, c - 4)], ED, 0), L(a, [(2, c + 12), (5, c + 5), (12, c - 3)], ED, 1)
    xx, yy = grid(a)
    m = a.mask("poly", pts)
    top = np.full(a.w, a.h)
    for x in range(a.w):
        col = np.nonzero(m[:, x])[0]
        top[x] = col[0] if len(col) else a.h
    for x0, x1, deep in ((33, 43, 5), (56, 64, 4)):                                          # snow on the two peaks, its lower rim ragged
        for x in range(x0, x1 + 1):
            n = deep - (x % 3)
            for y in range(top[x], top[x] + max(1, n)):
                if y < c - 8 - (x % 2):
                    a.put(x, y, ED, 0 if x < (x0 + x1) // 2 else 1)
    for x0, y0, x1, y1 in ((39, -8, 43, -4), (26, -6, 24, -4), (61, -7, 64, -4), (76, -5, 78, -4)):            # cracks
        L(a, [(x0, c + y0), (x1, c + y1)], ST, 2)
    P(a, [(17, c - 2), (93, c - 2), (93, c + 6), (11, c + 6)], DK, 1), L(a, [(11, c + 6), (17, c - 2), (93, c - 2)], DK, 3), L(a, [(12, c + 6), (93, c + 6)], ST, 0)
    L(a, [(19, c), (92, c)], BR, 1), L(a, [(15, c + 4), (92, c + 4)], BR, 2)
    for x in (30, 54, 78):
        square(a, x, c + 2, 8, 4)
    for x in (42, 66):
        knot(a, x, c + 2, 5)
    for x0, x1, r in ((96, 98, 10), (99, 104, 11), (105, 107, 6)):
        facet(a, [(x0, c - r), (x1, c - r), (x1, c + r), (x0, c + r)], ST, 1.5)
    for s in (-1, 1):
        L(a, [(100, c + 9 * s), (103, c + 9 * s)], BR, 0 if s < 0 else 1)
    square(a, 101, c, 6)
    plait(a, 108, 122, c), bar(a, 123, 124, c, 3, BR), plait(a, 125, 135, c), pommel(a, 140, c, 5)


NEW = {"w_dwarven_sword": (d_sword, (74, 21), (58, 10)), "w_dwarven_axe": (d_axe, (76, 53), (59, 26)), "w_dwarven_spear": (d_pike, (136, 45), (88, 22)),
       "w_dwarven_longsword": (d_long, (120, 31), (92, 15)), "w_dwarven_greatsword": (d_slab, (147, 33), (114, 16)),
       "w_dwarven_hammer": (d_hammer, (116, 63), (80, 31)), "w_dwarven_greataxe": (d_great_axe, (116, 63), (78, 31))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
