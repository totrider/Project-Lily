"""The other basic weapons drawn again (2027-01-01), to go with lily_plainblades: longswords, greatswords, axes, maces, spears, great hammers, wands and two shields in
practice wood, old bronze, a knight's steel, royal gold and cut crystal. All point left, the grip on the middle row, an axe's edge on the underside.
Drawing only so far: the game still shows lily_basic.py.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
import lily_basic_magic as lm
from lily_finds import L, P, R
from lily_band import grid
from lily_oddments import curve
from lily_plainblades import ball, bar, cord, crystal, edge, rope


def far(a, pts):
    """How far every pixel is from a line through the points."""
    xx, yy = grid(a)
    d = np.full((a.h, a.w), 99.0)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * vx + (yy - y0) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(xx - x0 - t * vx, yy - y0 - t * vy))
    return d


def face(a, pts, cut, mat, bevel=3.0, smooth=True):
    """An axe's blade: pts = its outline, cut = its edge. The ground edge is bright, a dark line where the grinding stops, the cheek plain behind it."""
    m = a.mask("poly", pts)
    m &= (m.sum(axis=1) > 3)[:, None]                                                   # (no lone pixel at the lowest point of a curve)
    d = far(a, curve(cut, 10) if smooth else cut)
    a.fill(m, mat, 1), a.fill(m & (d <= bevel + 1), mat, 2), a.fill(m & (d <= bevel), mat, 1), a.fill(m & (d <= bevel * 0.55), mat, 0)
    return m, d


def horns(a, c, x, deep, up, mat="stl"):
    """Two silver horns that hold a crystal: from x they sweep outward and forward, deep columns along, up rows out."""
    for s in (-1, 1):
        P(a, [(x, c + 2 * s), (x, c + (up - 5) * s), (x - 3, c + (up - 2) * s), (x - deep, c + (up - 1) * s), (x - deep + 4, c + up * s), (x, c + up * s), (x + 4, c + (up - 4) * s), (x + 5, c + 2 * s)], mat, 1)
        L(a, [(x, c + (up - 5) * s), (x - 3, c + (up - 2) * s), (x - deep, c + (up - 1) * s)], mat, 0)
        L(a, [(x, c + up * s), (x + 4, c + (up - 4) * s), (x + 5, c + 2 * s)], mat, 2), L(a, [(x + 2, c + 4 * s), (x + 1, c + (up - 3) * s)], mat, 2 if s < 0 else 3)


def stone(a, x, c, n=3):
    """A cut stone at the end of a grip."""
    P(a, [(x, c - n), (x + 3, c - n - 1), (x + 3 + n, c), (x + 3, c + n + 1), (x, c + n)], "crystal", 1)
    P(a, [(x, c - n), (x + 3, c - n - 1), (x + 3 + n, c), (x + 2, c)], "crystal", 0), L(a, [(x, c + n), (x + 3, c + n + 1), (x + 3 + n, c)], "crystal", 3)
    P(a, [(x + 1, c + 1), (x + 2 + n, c + 1), (x + 3, c + n), (x + 1, c + n)], "crystal", 2)


def leather(a, x0, x1, c, half=2, mat="leather", every=3):
    bar(a, x0, x1, c, half, mat)
    for x in range(x0 + 1, x1, every):
        L(a, [(x, c - half), (x, c + half)], mat, 3), a.put(x + 1, c - half, mat, 0)


def patina(a, c, *spots):
    for x, y in spots:
        if 0 <= c + y < a.h and a.mat[c + y, x] == "brz":
            a.put(x, c + y, "verd", 1)
            if a.mat[c + y, x + 1] == "brz":
                a.put(x + 1, c + y, "verd", 2)


def flame(a, c, x0, x1, half, wave, turns, mat="gld"):
    """A blade whose whole body winds from side to side toward its point, a dark line winding with it (as on the gold dagger)."""
    xx, yy = grid(a)
    xs = np.arange(a.w)
    mid = np.floor(c + wave * np.sin((x1 - 1 - xs) * 2 * np.pi * turns / (x1 - x0)) * np.clip((x1 - xs) / 6, 0, 1) + 0.5)
    h = np.floor(np.interp(xs, *zip(*half)) + 0.5)
    v, n = yy - mid[xx], h[xx]
    got = (xx >= x0) & (xx <= x1) & (abs(v) <= n)
    a.fill(got, mat, 1), a.fill(got & (v > 0), mat, 2), a.fill(got & ~np.roll(got, 1, 0), mat, 0), a.fill(got & ~np.roll(got, -1, 0) & (n > 1), mat, 1)
    a.fill(got & (v == 0) & (n > 1) & (xx > x0 + 7), mat, 3)
    return got


# ---- longswords: 88 x 31, both hands on the grip
def long_wood(a):
    """A practice longsword: a flat stave that flares to a broad shoulder before the cross, its tip wrapped in cloth, rope round a long grip."""
    c = 15
    edge(a, c, [(3, 3), (46, 3), (50, 4), (53, 5), (56, 5)], "train", ridge=False)
    L(a, [(14, c), (50, c)], "train", 3), L(a, [(14, c + 1), (50, c + 1)], "train", 0)
    for x0, x1, y in ((15, 24, -2), (33, 45, -2), (20, 31, 2), (37, 44, 2)):
        L(a, [(x0, c + y), (x1, c + y)], "train", 2 if y < 0 else 3)
    for x, s in ((29, -1), (30, -1), (40, 1)):
        a.mat[c + 3 * s, x] = ""
    P(a, [(3, c - 4), (11, c - 4), (12, c), (11, c + 4), (3, c + 4), (1, c + 2), (1, c - 2)], "sinew", 1), L(a, [(1, c - 2), (3, c - 4), (11, c - 4)], "sinew", 0), L(a, [(2, c + 3), (3, c + 4), (11, c + 4)], "sinew", 2)
    for x in (4, 7, 10):
        L(a, [(x + 1, c - 4), (x - 1, c + 4)], "sinew", 2)
    P(a, [(56, c - 3), (55, c - 10), (56, c - 12), (60, c - 12), (61, c - 10), (60, c - 3), (60, c + 3), (61, c + 10), (60, c + 12), (56, c + 12), (55, c + 10), (56, c + 3)], "haft", 1)
    L(a, [(56, c + 11), (55, c + 10), (56, c), (55, c - 10), (56, c - 12), (60, c - 12)], "haft", 0), L(a, [(60, c - 3), (60, c + 3), (61, c + 10), (60, c + 12), (57, c + 12)], "haft", 2)
    for s in (-1, 1):
        L(a, [(54, c - 4 * s), (62, c + 4 * s)], "sinew", 1 if s > 0 else 0), L(a, [(54, c - 4 * s + 1), (62, c + 4 * s + 1)], "sinew", 2)
    bar(a, 61, 79, c, 2, "haft"), rope(a, 64, 76, c, 2)
    ball(a, 82, c, 3.6, "haft"), a.put(82, c, "haft", 2), a.put(83, c - 1, "haft", 2)


def long_bronze(a):
    """Bronze age, the long slim kind: almost parallel edges, a high round rib with a line on either side, square shoulders with four rivets, a grip with
    inlaid wood between raised edges, a T-shaped end with a dome."""
    c = 15
    edge(a, c, [(1, 0), (4, 1), (10, 2), (18, 3), (38, 3), (50, 4), (57, 5)], "brz")
    L(a, [(6, c - 1), (56, c - 1)], "brz", 0), L(a, [(5, c), (56, c)], "brz", 1), L(a, [(6, c + 1), (56, c + 1)], "brz", 3)
    L(a, [(22, c + 3), (54, c + 3)], "brz", 1)
    P(a, [(53, c - 5), (54, c - 9), (59, c - 10), (62, c - 7), (63, c - 2), (63, c + 2), (62, c + 7), (59, c + 10), (54, c + 9), (53, c + 5), (57, c + 3), (57, c - 3)], "brz", 1)
    L(a, [(53, c - 5), (54, c - 9), (59, c - 10), (62, c - 7)], "brz", 0), L(a, [(63, c + 2), (62, c + 7), (59, c + 10), (54, c + 9)], "brz", 2), L(a, [(57, c - 4), (57, c + 4)], "brz", 3)
    for x, y in ((57, -7), (60, -4), (60, 4), (57, 7)):
        a.put(x, c + y, "brz", 0), a.put(x, c + y + 1, "brz", 3), a.put(x + 1, c + y, "brz", 2)
    bar(a, 63, 77, c, 2, "brz"), R(a, [64, c - 1, 76, c + 1], "haft", 1), L(a, [(64, c + 1), (76, c + 1)], "haft", 2)
    for x in (68, 72):
        L(a, [(x, c - 1), (x, c + 1)], "brz", 1), a.put(x, c - 1, "brz", 0)
    P(a, [(77, c - 2), (78, c - 6), (81, c - 6), (82, c - 3), (85, c - 1), (85, c + 1), (82, c + 3), (81, c + 6), (78, c + 6), (77, c + 2)], "brz", 1)
    L(a, [(77, c - 2), (78, c - 6), (81, c - 6), (82, c - 3)], "brz", 0), L(a, [(78, c + 6), (81, c + 6), (82, c + 3), (85, c + 1)], "brz", 2), L(a, [(81, c - 4), (81, c + 4)], "brz", 2)
    patina(a, c, (30, -2), (32, -2), (44, 2), (46, 2), (47, 3), (59, 8), (80, 4))


def long_steel(a):
    """A hand-and-a-half sword: a long even taper to a stiff point, a groove down a third of it, a long straight cross with flared ends, two rings of leather
    on a waisted grip, a pear-shaped pommel."""
    c = 15
    edge(a, c, [(0, 0), (4, 1), (11, 2.6), (30, 3.6), (58, 5)], "stl")
    L(a, [(6, c), (34, c)], "stl", 0), L(a, [(7, c + 1), (34, c + 1)], "stl", 3)
    R(a, [36, c - 1, 57, c + 1], "stl", 2), L(a, [(35, c - 1), (57, c - 1)], "stl", 3), L(a, [(36, c + 1), (57, c + 1)], "stl", 0)
    for s in (-1, 1):
        P(a, [(58, c), (58, c + 9 * s), (57, c + 14 * s), (62, c + 14 * s), (61, c + 9 * s), (62, c + 3 * s), (62, c)], "stl", 1)
        L(a, [(58, c), (58, c + 9 * s), (57, c + 13 * s)], "stl", 0), L(a, [(62, c), (62, c + 3 * s), (61, c + 9 * s), (62, c + 13 * s)], "stl", 2)
    L(a, [(57, c - 14), (62, c - 14)], "stl", 0), L(a, [(57, c + 14), (62, c + 14)], "stl", 2)
    bar(a, 57, 63, c, 3, "stl"), L(a, [(60, c - 2), (60, c + 2)], "stl", 2)
    leather(a, 64, 78, c)
    L(a, [(71, c - 2), (71, c + 2)], "stl", 1), a.put(71, c - 2, "stl", 0), a.put(71, c + 2, "stl", 2)
    ball(a, 82, c, 3.8, "stl"), R(a, [78, c - 2, 79, c + 2], "stl", 2), L(a, [(82, c - 2), (82, c + 2)], "stl", 2), L(a, [(81, c - 2), (81, c + 1)], "stl", 0)


def wings(a, x, c, reach, up, mat="gld"):
    """A guard of two wings that sweep toward the blade, x = their root."""
    for s in (-1, 1):
        P(a, [(x, c + 2 * s), (x - 1, c + (up - 5) * s), (x - reach + 1, c + (up - 2) * s), (x - reach, c + up * s), (x - 2, c + up * s), (x + 4, c + (up - 2) * s), (x + 6, c + 2 * s)], mat, 1)
        L(a, [(x - 1, c + (up - 5) * s), (x - reach + 1, c + (up - 2) * s), (x - reach, c + up * s)], mat, 0)
        L(a, [(x - reach + 2, c + up * s), (x - 2, c + up * s), (x + 4, c + (up - 2) * s), (x + 6, c + 3 * s)], mat, 0 if s < 0 else 2)
        L(a, [(x - reach + 3, c + (up - 1) * s), (x - 2, c + (up - 1) * s), (x + 3, c + 4 * s)], mat, 2 if s < 0 else 3)
        L(a, [(x - 2, c + (up - 3) * s), (x + 1, c + (up - 5) * s)], mat, 2)


def long_gold(a):
    """The gold dagger's big sister: a long blade that winds like a flame, winged guard with a great ruby, red grip with gold bands, a ruby in the knob."""
    c = 15
    flame(a, c, 0, 57, [(0, 0), (3, 1), (7, 2.5), (14, 3.5), (57, 4)], 1.5, 3.4)
    wings(a, 57, c, 9, 12)
    R(a, [56, c - 3, 63, c + 3], "gld", 1), ball(a, 60, c, 3, "ruby"), a.put(59, c - 2, "ruby", 0), a.put(58, c - 1, "ruby", 0), a.put(59, c - 1, "ruby", 0)
    bar(a, 64, 78, c, 2, "ruby")
    for x in (64, 68, 73, 78):
        L(a, [(x, c - 2), (x, c + 2)], "gld", 1), a.put(x, c - 2, "gld", 0), a.put(x, c + 2, "gld", 2)
    ball(a, 82, c, 3.2, "gld"), ball(a, 82, c, 1, "ruby"), a.put(81, c - 1, "ruby", 0), a.put(83, c + 1, "ruby", 2)


def long_gem(a):
    """One long crystal stepped out three times toward its foot, silver horns and a dark blue stone, a dark blue grip with a silver ring."""
    c = 15
    crystal(a, c, 0, [(0, 0), (10, 4), (22, 3), (23, 5), (37, 4), (38, 6), (57, 5)], (10, 23, 38, 50), 57)
    horns(a, c, 57, 10, 13)
    bar(a, 56, 63, c, 3, "stl"), ball(a, 60, c, 2.3, "indigo"), a.put(59, c - 1, "indigo", 0), a.put(60, c - 2, "indigo", 0)
    cord(a, 64, 77, c, 2, "indigo")
    for x in (71, 78):
        L(a, [(x, c - 2), (x, c + 2)], "stl", 1), a.put(x, c - 2, "stl", 0), a.put(x, c + 2, "stl", 2)
    stone(a, 79, c)


# ---- greatswords: 120 x 43
def great_wood(a):
    """Hewn from a log: the bark left on along its back, the other side cut flat with an adze, rope round it in two places, a branch for a cross."""
    c = 21
    P(a, [(6, c - 8), (82, c - 7), (82, c + 7), (10, c + 9), (4, c + 6), (2, c), (3, c - 5)], "train", 1)
    L(a, [(3, c + 5), (10, c + 9), (82, c + 7)], "train", 2), L(a, [(9, c + 8), (81, c + 6)], "train", 2)
    bark = curve([(3, c - 5), (8, c - 8), (20, c - 8), (34, c - 9), (50, c - 7), (64, c - 9), (82, c - 7)], 6)
    P(a, bark + [(82, c - 3), (70, c - 4), (56, c - 3), (40, c - 4), (24, c - 3), (10, c - 4), (3, c - 3)], "haft", 1)
    L(a, bark, "haft", 0)
    for x0, x1, y in ((9, 18, -6), (24, 33, -5), (38, 47, -6), (54, 62, -5), (68, 78, -6), (14, 20, -4), (44, 52, -4), (72, 76, -4)):
        L(a, [(x0, c + y), (x1, c + y)], "haft", 3 if y != -4 else 2)
    L(a, [(8, c - 3), (82, c - 2)], "train", 0)
    for x, y, n in ((16, 2, 9), (34, 3, 8), (54, 1, 10), (70, 3, 7), (26, 6, 7), (62, 5, 6), (44, -1, 6)):      # the adze's flat cuts
        L(a, [(x - n // 2, c + y), (x + n // 2, c + y - 1)], "train", 2), L(a, [(x - n // 2, c + y + 1), (x + n // 2, c + y)], "train", 0)
    ball(a, 44, c + 3, 2, "haft"), a.put(44, c + 3, "haft", 3), a.put(45, c + 3, "haft", 3)                       # a knot in the wood
    for x in (26, 60):
        R(a, [x - 2, c - 9, x + 3, c + 9], "sinew", 1), L(a, [(x - 2, c - 9), (x + 3, c - 9)], "sinew", 0), L(a, [(x - 2, c + 9), (x + 3, c + 9)], "sinew", 2)
        for k in (-2, 1, 4):
            L(a, [(x + k, c - 9), (x + k - 1, c + 9)], "sinew", 2)
    P(a, [(81, c - 15), (85, c - 16), (87, c - 8), (87, c + 9), (86, c + 15), (82, c + 15), (81, c + 8), (82, c)], "haft", 1)
    L(a, [(82, c + 14), (81, c + 8), (82, c), (81, c - 15), (85, c - 16)], "haft", 0), L(a, [(87, c - 8), (87, c + 9), (86, c + 15), (83, c + 15)], "haft", 2), L(a, [(84, c - 13), (84, c - 7)], "haft", 3), L(a, [(85, c + 6), (84, c + 12)], "haft", 3)
    for s in (-1, 1):
        L(a, [(79, c - 5 * s), (89, c + 5 * s)], "sinew", 1 if s > 0 else 0, 2), L(a, [(79, c - 5 * s + 1), (89, c + 5 * s + 1)], "sinew", 2)
    bar(a, 88, 111, c, 2, "haft"), rope(a, 91, 107, c, 2)
    P(a, [(111, c - 3), (115, c - 4), (117, c - 2), (117, c + 3), (115, c + 4), (111, c + 3)], "haft", 1), L(a, [(111, c - 3), (115, c - 4)], "haft", 0), L(a, [(112, c + 3), (115, c + 4), (117, c + 3)], "haft", 2), ball(a, 115, c, 1, "train")


def spiral(a, x, y, mat, tone, turn=1):
    """A small running spiral, seven pixels wide."""
    L(a, [(x - 3 * turn, y + 2), (x - 3 * turn, y - 2), (x - 2 * turn, y - 3), (x + 2 * turn, y - 3), (x + 3 * turn, y - 2), (x + 3 * turn, y + 1), (x + 2 * turn, y + 2), (x, y + 2), (x - turn, y + 1), (x - turn, y), (x, y - 1), (x + turn, y - 1)], mat, tone)


def great_bronze(a):
    """A giant's leaf blade: widest past its middle, a rib and sunk borders, running spirals beaten into it, horned hilt plates of dark wood with great rivets."""
    c = 21
    edge(a, c, [(1, 0), (4, 2), (12, 6), (22, 10), (30, 11), (40, 10), (54, 7), (66, 6), (74, 7), (82, 10)], "brz")
    xx, yy = grid(a)
    h = np.floor(np.interp(np.arange(a.w), [1, 4, 12, 22, 30, 40, 54, 66, 74, 82], [0, 2, 6, 10, 11, 10, 7, 6, 7, 10]) + 0.5)[xx]
    on = (a.mat == "brz") & (xx > 9) & (xx < 79)
    a.fill(on & (yy - c == -(h - 2)), "brz", 2), a.fill(on & (yy - c == h - 2), "brz", 3)
    L(a, [(5, c - 1), (80, c - 1)], "brz", 0), L(a, [(4, c), (80, c)], "brz", 1), L(a, [(5, c + 1), (80, c + 1)], "brz", 3)
    for x in (21, 29, 37):
        spiral(a, x, c - 5, "brz", 3), spiral(a, x, c + 6, "brz", 3)
    P(a, [(77, c - 12), (83, c - 14), (88, c - 9), (89, c - 3), (89, c + 3), (88, c + 9), (83, c + 14), (77, c + 12), (82, c + 6), (80, c), (82, c - 6)], "haft", 1)
    L(a, [(77, c - 12), (83, c - 14), (88, c - 9)], "haft", 0), L(a, [(89, c + 3), (88, c + 9), (83, c + 14), (77, c + 12)], "haft", 2), L(a, [(82, c - 6), (80, c), (82, c + 6)], "haft", 3)
    for x, y in ((83, -10), (85, -3), (85, 4), (83, 10)):
        ball(a, x, c + y, 1.2, "brz"), a.put(x - 1, c + y, "brz", 0), a.put(x + 1, c + y + 1, "haft", 3)
    bar(a, 89, 108, c, 2, "haft"), L(a, [(90, c), (108, c)], "haft", 2)
    for x in (92, 98, 104):
        L(a, [(x, c - 2), (x, c + 2)], "brz", 1), a.put(x, c - 2, "brz", 0), a.put(x, c + 2, "brz", 2)
    P(a, [(108, c - 2), (110, c - 7), (114, c - 6), (117, c - 2), (117, c + 2), (114, c + 6), (110, c + 7), (108, c + 2)], "brz", 1)
    L(a, [(108, c - 2), (110, c - 7), (114, c - 6), (117, c - 2)], "brz", 0), L(a, [(110, c + 7), (114, c + 6), (117, c + 2)], "brz", 2), L(a, [(111, c - 4), (111, c + 5)], "brz", 2)
    patina(a, c, (46, -4), (48, -4), (47, -3), (58, 4), (60, 4), (61, 3), (27, 9), (70, -4), (112, 4), (15, 3))


def great_steel(a):
    """The two-handed sword of the foot soldiers: a long broad blade, two hooks standing out of it before a leather-bound neck, a wide cross with curled ends
    and a ring on its side, a long grip, a heavy pommel."""
    c = 21
    edge(a, c, [(0, 0), (6, 2), (14, 5), (30, 6), (68, 7)], "stl")
    R(a, [20, c - 1, 62, c + 1], "stl", 2), L(a, [(20, c - 1), (62, c - 1)], "stl", 3), L(a, [(21, c + 1), (62, c + 1)], "stl", 0)
    for s in (-1, 1):                                                                   # the hooks, curved toward the point
        P(a, [(66, c + 5 * s), (62, c + 9 * s), (57, c + 13 * s), (63, c + 13 * s), (69, c + 10 * s), (72, c + 4 * s)], "stl", 1)
        L(a, [(66, c + 6 * s), (62, c + 9 * s), (57, c + 13 * s)], "stl", 0), L(a, [(63, c + 13 * s), (69, c + 10 * s), (72, c + 4 * s)], "stl", 2), L(a, [(62, c + 11 * s), (68, c + 7 * s)], "stl", 2)
    leather(a, 69, 82, c, 4)
    for s in (-1, 1):
        L(a, curve([(84, c), (84, c + 9 * s), (83, c + 14 * s), (80, c + 18 * s), (77, c + 18 * s), (76, c + 15 * s), (78, c + 14 * s)], 8), "stl", 1, 3)
        L(a, curve([(83, c), (83, c + 9 * s), (82, c + 14 * s), (79, c + 17 * s)], 8), "stl", 0), L(a, curve([(86, c + 3 * s), (86, c + 9 * s), (85, c + 14 * s), (81, c + 19 * s)], 8), "stl", 2)
    xx, yy = grid(a)
    d = np.hypot(xx - 85, yy - c)
    bar(a, 82, 88, c, 4, "stl"), a.fill((d <= 5.6) & (d > 3.4), "stl", 1), a.fill((d <= 5.6) & (d > 3.4) & (xx + yy < 85 + c - 4), "stl", 0), a.fill((d <= 5.6) & (d > 3.4) & (xx + yy > 85 + c + 4), "stl", 2), a.fill(d <= 3.4, "stl", 3), ball(a, 85, c, 1, "stl")
    leather(a, 90, 109, c)
    L(a, [(99, c - 2), (99, c + 2)], "stl", 1), a.put(99, c - 2, "stl", 0), a.put(99, c + 2, "stl", 2), L(a, [(110, c - 2), (110, c + 2)], "stl", 2)
    edge(a, c, [(110, 3), (111, 4), (115, 5), (117, 3)], "stl", ridge=False), L(a, [(113, c - 3), (113, c + 3)], "stl", 2), L(a, [(115, c - 3), (115, c + 2)], "stl", 0)


def great_gold(a):
    """The king's great sword: a broad blade that swells toward a pointed arch of a tip, a vine cut down its middle with ruby berries, and behind a great
    ruby half a sun, its rays alternately straight and winding."""
    c = 21
    prof = [(0, 0), (3, 3), (8, 7), (14, 9.4), (22, 9), (40, 7), (78, 6)]
    edge(a, c, prof, "gld", ridge=False)
    xx, yy = grid(a)
    h = np.floor(np.interp(np.arange(a.w), *zip(*prof)) + 0.5)[xx]
    on = (a.mat == "gld") & (xx > 7) & (xx < 74)
    a.fill(on & (abs(yy - c) < h - 2), "gld", 2), a.fill(on & (yy - c == -(h - 2)), "gld", 3), a.fill(on & (yy - c == h - 2), "gld", 0)
    xs = np.arange(11, 74)
    for x in xs:
        y = int(round(c + 2.2 * np.sin((x - 11) * 2 * np.pi / 18)))
        a.put(x, y, "gld", 0), a.put(x, y + 1, "gld", 3)
    for k, x in enumerate(range(15, 72, 9)):                                             # a leaf in every bend, a berry across from it
        s = 1 if k % 2 else -1
        if x > 66:
            continue
        a.put(x + 4, c + 3 * s, "ruby", 1), a.put(x + 5, c + 3 * s, "ruby", 2), a.put(x + 4, c + 3 * s - 1, "ruby", 0), a.put(x + 5, c + 3 * s - 1, "ruby", 1)
    for deg, r, w in ((90, 19, 3), (-90, 19, 3), (58, 16, 2.4), (-58, 16, 2.4), (28, 14, 2.2), (-28, 14, 2.2), (122, 15, 2.4), (-122, 15, 2.4)):
        q = np.radians(deg + 180)
        u, v = np.cos(q), np.sin(q)
        P(a, [(83 - v * w, c + u * w), (83 + u * r, c + v * r), (83 + v * w, c - u * w)], "gld", 1)
        L(a, [(83 + u * 7 - v, c + v * 7 + u), (83 + u * r, c + v * r)], "gld", 0 if v < 0 else 2)
    ball(a, 83, c, 8, "gld"), a.fill(np.hypot(xx - 83, yy - c) < 5.6, "gld", 3), ball(a, 83, c, 4.4, "ruby")
    P(a, [(80, c - 2), (82, c - 4), (84, c - 3), (81, c)], "ruby", 0)
    cord(a, 92, 109, c, 2, "ruby", "gld"), bar(a, 90, 92, c, 3, "gld"), bar(a, 109, 110, c, 3, "gld")
    ball(a, 114, c, 3.8, "gld"), ball(a, 114, c, 1.6, "ruby"), a.put(113, c - 1, "ruby", 0)


def shard(a, root, tip, wide, mat="crystal"):
    """A single crystal from its root to its tip: a lit face, a middle one, a dark one."""
    r, t = np.array(root, float), np.array(tip, float)
    u = (t - r) / np.hypot(*(t - r))
    n = np.array([u[1], -u[0]])
    if n[1] > 0 or (n[1] == 0 and n[0] > 0):
        n = -n
    sh = t - u * wide * 1.5
    p = lambda q: (float(q[0]), float(q[1]))
    P(a, [p(r + n * wide), p(sh + n * wide), p(t), p(sh - n * wide), p(r - n * wide)], mat, 1)
    P(a, [p(r + n * wide), p(sh + n * wide), p(t), p(sh + n * wide * 0.25), p(r + n * wide * 0.25)], mat, 0)
    P(a, [p(r - n * wide), p(sh - n * wide), p(t), p(sh - n * wide * 0.4), p(r - n * wide * 0.4)], mat, 2)
    L(a, [p(r - n * wide), p(sh - n * wide), p(t)], mat, 3)


def great_gem(a):
    """A whole crystal druse: one giant stone with slanted cuts, smaller ones grown out beside its foot, held in great silver horns round a dark blue stone."""
    c = 21
    for s in (-1, 1):
        shard(a, (76, c + 8 * s), (51, c + 16 * s), 2.6)
    crystal(a, c, 0, [(0, 0), (16, 8), (32, 7), (33, 9), (56, 8), (57, 9), (80, 8)], (16, 33, 48, 62), 80, table=3)
    horns(a, c, 80, 7, 15)
    bar(a, 79, 88, c, 4, "stl"), ball(a, 84, c, 3.2, "indigo"), P(a, [(82, c - 1), (84, c - 3), (85, c - 2), (83, c)], "indigo", 0)
    cord(a, 90, 108, c, 2, "indigo")
    for x in (89, 99, 109):
        L(a, [(x, c - 2), (x, c + 2)], "stl", 1), a.put(x, c - 2, "stl", 0), a.put(x, c + 2, "stl", 2)
    stone(a, 110, c, 4)


# ---- axes: 58 x 41, the edge on the underside
def axe_wood(a):
    """A practice axe sawn from one board, its edge wrapped in cloth, tied to a stick with the bark still on."""
    c = 20
    bar(a, 3, 55, c, 1, "haft")
    for x in (26, 33, 50):
        a.put(x, c, "haft", 3), a.put(x + 1, c, "haft", 3)
    pts = [(6, c - 4), (20, c - 4), (20, c + 3), (21, c + 7), (25, c + 11), (25, c + 16), (4, c + 16), (4, c + 9), (6, c + 3)]
    P(a, pts, "train", 1), L(a, [(5, c + 12), (4, c + 9), (6, c + 3), (6, c - 4), (20, c - 4)], "train", 0), L(a, [(20, c - 3), (20, c + 3), (21, c + 7), (25, c + 11)], "train", 2)
    L(a, [(9, c + 5), (8, c + 11)], "train", 2), L(a, [(13, c + 4), (13, c + 11)], "train", 2), L(a, [(17, c + 5), (19, c + 11)], "train", 2), L(a, [(14, c + 5), (14, c + 9)], "train", 0)
    P(a, [(3, c + 12), (26, c + 12), (27, c + 15), (25, c + 18), (5, c + 18), (2, c + 15)], "sinew", 1), L(a, [(3, c + 12), (26, c + 12)], "sinew", 0), L(a, [(3, c + 17), (5, c + 18), (25, c + 18)], "sinew", 2)
    for x in range(6, 26, 4):
        L(a, [(x, c + 12), (x - 1, c + 18)], "sinew", 2)
    for s in (-1, 1):
        L(a, [(9, c - 4 * s), (17, c + 4 * s)], "sinew", 1 if s > 0 else 0), L(a, [(9, c - 4 * s + 1), (17, c + 4 * s + 1)], "sinew", 2)
    rope(a, 38, 48, c, 2)
    bar(a, 53, 56, c, 2, "haft")


def axe_bronze(a):
    """Bronze age: a flaring blade with curled horns to its edge, ribs running down to it from a round socket, three knobs standing on its back."""
    c = 20
    bar(a, 3, 55, c, 1, "haft")
    pts = curve([(9, c + 2), (9, c + 7), (6, c + 11), (2, c + 12)], 6) + curve([(2, c + 13), (7, c + 17), (14, c + 18), (21, c + 17), (26, c + 13)], 6) + curve([(26, c + 12), (22, c + 11), (19, c + 7), (19, c + 2)], 6)
    face(a, pts, [(2, c + 13), (7, c + 17), (14, c + 18), (21, c + 17), (26, c + 13)], "brz", 3.2)
    for x0, x1 in ((11, 9), (14, 14), (17, 19)):
        L(a, [(x0, c + 3), (x1, c + 13)], "brz", 3), L(a, [(x0 - 1, c + 3), (x1 - 1, c + 12)], "brz", 0)
    bar(a, 7, 21, c, 3, "brz"), L(a, [(8, c + 1), (20, c + 1)], "brz", 2)
    for x in (7, 21):
        L(a, [(x, c - 3), (x, c + 3)], "brz", 0 if x == 7 else 2)
    for x in (9, 14, 19):
        L(a, [(x, c - 4), (x, c - 5)], "brz", 1), ball(a, x, c - 6, 1.2, "brz")
    patina(a, c, (4, 12), (8, 9), (18, 9), (15, 1), (22, 13), (12, -2))
    leather(a, 38, 50, c)
    P(a, [(52, c - 2), (54, c - 3), (57, c - 2), (57, c + 2), (54, c + 3), (52, c + 2)], "brz", 1), L(a, [(52, c - 2), (54, c - 3), (57, c - 2)], "brz", 0), L(a, [(53, c + 3), (57, c + 2)], "brz", 2)


def axe_steel(a):
    """A soldier's bearded axe: a deep blade whose lower corner hangs back toward the hand, a square hammer behind it, steel straps down the haft."""
    c = 20
    bar(a, 3, 55, c, 1, "haft")
    cut = [(2, c + 9), (5, c + 15), (12, c + 18), (20, c + 18), (28, c + 15)]
    pts = [(8, c + 2), (6, c + 6)] + curve(cut, 8) + curve([(28, c + 14), (22, c + 12), (18, c + 8), (17, c + 2)], 6)
    face(a, pts, cut, "stl", 3.4)
    L(a, [(8, c + 3), (6, c + 6), (4, c + 9)], "stl", 0)
    ball(a, 12, c + 8, 1.3, "stl"), a.put(12, c + 8, "stl", 3), a.put(11, c + 8, "stl", 3)
    R(a, [7, c - 3, 18, c + 3], "stl", 1), L(a, [(7, c - 3), (18, c - 3)], "stl", 0), L(a, [(7, c - 3), (7, c + 3)], "stl", 0), L(a, [(18, c - 2), (18, c + 3)], "stl", 2), L(a, [(8, c + 3), (18, c + 3)], "stl", 2)
    R(a, [9, c - 6, 16, c - 4], "stl", 2), R(a, [8, c - 9, 17, c - 7], "stl", 1), L(a, [(8, c - 9), (17, c - 9)], "stl", 0), L(a, [(9, c - 6), (9, c - 4)], "stl", 1), L(a, [(17, c - 8), (17, c - 7)], "stl", 2)
    R(a, [19, c - 1, 32, c + 1], "stl", 1), L(a, [(19, c - 1), (32, c - 1)], "stl", 0), L(a, [(19, c + 1), (32, c + 1)], "stl", 2)
    for x in (12, 23, 29):
        a.put(x, c, "stl", 3)
    leather(a, 37, 51, c), bar(a, 53, 56, c, 2, "stl")


def axe_gold(a):
    """A throne-room axe: two thin moons of gold, each with a small ruby and a sunk line behind its edge, a great ruby between them,
    a flame for a tip, a red grip with gold bands."""
    c = 20
    bar(a, 9, 55, c, 1, "gld")
    for s in (-1, 1):
        cut = [(2, c + 10 * s), (7, c + 16 * s), (16, c + 18 * s), (25, c + 16 * s), (30, c + 10 * s)]
        pts = [(12, c + 2 * s)] + curve([(12, c + 5 * s), (8, c + 9 * s), (2, c + 9 * s)], 6) + curve(cut, 8) + curve([(30, c + 9 * s), (24, c + 9 * s), (20, c + 5 * s), (20, c + 2 * s)], 6)
        m, d = face(a, pts, cut, "gld", 3.2)
        a.fill(m & (d > 3.2) & (d <= 4.2), "gld", 3)
        if s > 0:
            a.fill(m & (d <= 3.2) & (d > 1.2), "gld", 1)
        ball(a, 16, c + 9 * s, 1.5, "ruby"), a.put(15, c + 9 * s - 1, "ruby", 0), L(a, [(11, c + 9 * s), (13, c + 9 * s)], "gld", 3), L(a, [(19, c + 9 * s), (21, c + 9 * s)], "gld", 3)
        L(a, [(12, c + 4 * s), (8, c + 9 * s), (3, c + 9 * s)], "gld", 0 if s > 0 else 2)
    P(a, [(1, c), (6, c - 2), (10, c - 3), (10, c + 3), (6, c + 2)], "gld", 1), L(a, [(1, c), (6, c - 2), (10, c - 3)], "gld", 0), L(a, [(3, c + 1), (10, c + 3)], "gld", 2)
    bar(a, 10, 22, c, 4, "gld"), L(a, [(10, c - 3), (10, c + 4)], "gld", 0), L(a, [(22, c - 3), (22, c + 4)], "gld", 2)
    ball(a, 16, c, 3.3, "ruby"), a.put(15, c - 2, "ruby", 0), a.put(14, c - 1, "ruby", 0), a.put(15, c - 1, "ruby", 0)
    for x in (27, 32):
        bar(a, x, x + 1, c, 2, "gld")
    cord(a, 38, 50, c, 2, "ruby", "gld"), bar(a, 36, 37, c, 3, "gld"), bar(a, 51, 52, c, 3, "gld")
    ball(a, 55, c, 2, "gld"), a.put(55, c, "ruby", 1)


def axe_gem(a):
    """A fan of clear crystal cut in long facets to one sharp white edge, a short spike of the same stone behind it, both in a silver clasp with a dark blue
    stone."""
    c = 20
    bar(a, 3, 55, c, 1, "haft")
    shard(a, (13, c - 3), (11, c - 14), 2.6)
    rim = [(3, c + 10), (5, c + 15), (11, c + 17), (20, c + 17), (27, c + 12)]                # five facets that fan out from the clasp
    root = [(9, c + 3), (11, c + 3), (13, c + 3), (15, c + 3), (18, c + 3)]
    for k, tone in enumerate((0, 1, 2, 1)):
        P(a, [root[k], rim[k], rim[k + 1], root[k + 1]], "crystal", tone)
    for k in range(1, 4):
        L(a, [root[k], rim[k]], "crystal", 0 if k < 3 else 2)
    m = a.mat == "crystal"
    d = far(a, rim)
    a.fill(m & (d <= 4.2) & (d > 3.2), "crystal", 2), a.fill(m & (d <= 3.2), "crystal", 0), a.fill(m & (d <= 1), "crystal", 1)
    L(a, [(18, c + 3), (21, c + 8), (27, c + 12)], "crystal", 2)
    R(a, [7, c - 3, 20, c + 3], "stl", 1), L(a, [(7, c - 3), (20, c - 3)], "stl", 0), L(a, [(7, c + 3), (20, c + 3)], "stl", 2)
    for x, d_ in ((7, -1), (20, 1)):
        P(a, [(x, c + 2), (x + d_, c + 7), (x + 2 * d_, c + 9), (x + 2 * d_, c + 2)], "stl", 1 if d_ < 0 else 2)
    for x in (9, 17):
        L(a, [(x, c - 4), (x + (1 if x == 9 else -1), c - 7)], "stl", 0 if x == 9 else 2)
    ball(a, 13, c, 2.3, "indigo"), a.put(12, c - 1, "indigo", 0), a.put(13, c - 2, "indigo", 0)
    bar(a, 23, 25, c, 2, "stl"), cord(a, 37, 50, c, 2, "indigo"), bar(a, 35, 36, c, 2, "stl"), bar(a, 51, 52, c, 2, "stl")
    stone(a, 52, c, 2)


# ---- maces: 56 x 31
def mace_wood(a):
    """A club: a stick that swells to a heavy knotted head, blunt pegs driven into it, rope round its neck and its grip."""
    c = 15
    prof = [(2, 4), (4, 6), (8, 7), (14, 7), (20, 5), (27, 3), (33, 2), (54, 2)]
    for x, y in ((5, -7), (12, -8), (18, -7), (5, 7), (12, 8), (18, 7)):
        s = 1 if y > 0 else -1
        R(a, [x - 1, min(c + y, c + y + 3 * s), x + 1, max(c + y, c + y + 3 * s)], "train", 1), L(a, [(x - 1, c + y), (x - 1, c + y + 3 * s)], "train", 0), L(a, [(x + 1, c + y), (x + 1, c + y + 3 * s)], "train", 2)
    edge(a, c, prof, "haft", ridge=False)
    L(a, curve([(5, c - 3), (12, c - 4), (20, c - 2), (30, c)], 6), "haft", 3), L(a, curve([(7, c + 4), (14, c + 4), (22, c + 2)], 6), "haft", 3), L(a, curve([(5, c - 2), (12, c - 3), (19, c - 1)], 6), "haft", 0)
    for x, y in ((8, 0), (15, 1)):
        ball(a, x, c + y, 1.5, "train"), a.put(x + 1, c + y + 2, "haft", 3)
    rope(a, 27, 31, c, 3), rope(a, 38, 49, c, 2)
    bar(a, 51, 54, c, 3, "haft")


def mace_bronze(a):
    """An old mace: a bronze ball cast in fat ribs like a poppy head, a button on its end, a collar, a dark wood haft."""
    c = 15
    bar(a, 20, 53, c, 1, "haft")
    xx, yy = grid(a)
    got = np.hypot((xx - 12) / 9.5, (yy - c) / 10) <= 1
    a.fill(got, "brz", 1)
    for w, lit, dark in ((-7, 0, 2), (-2.6, 0, 3), (2.6, 1, 3), (7, 1, 3)):                  # the grooves between five ribs, each rib lit on top
        pts = curve([(2, c + w * 0.1), (6, c + w * 0.8), (12, c + w), (18, c + w * 0.8), (22, c + w * 0.1)], 10)
        a.fill(got & a.mask("line", [(x, y + 1) for x, y in pts]), "brz", lit), a.fill(got & a.mask("line", pts), "brz", dark)
    a.fill(got & (yy > c + 7), "brz", 2), a.fill(got & np.roll(~got, 1, 0) & (yy < c), "brz", 0)
    R(a, [0, c - 1, 2, c + 1], "brz", 1), L(a, [(0, c - 1), (2, c - 1)], "brz", 0), L(a, [(0, c + 1), (2, c + 1)], "brz", 2)
    edge(a, c, [(20, 4), (22, 3), (26, 2)], "brz", ridge=False)
    for x in (22, 26):
        bar(a, x, x + 1, c, 3, "brz")
    patina(a, c, (7, 4), (8, 5), (15, -5), (17, 5), (23, 2))
    leather(a, 38, 50, c)
    P(a, [(52, c - 2), (53, c - 3), (55, c - 1), (55, c + 1), (53, c + 3), (52, c + 2)], "brz", 1), L(a, [(52, c - 2), (53, c - 3)], "brz", 0)


def mace_steel(a):
    """A knight's flanged mace: thick steel plates set round a shaft like the fins of an arrow, each drawn out to a blunt point, one of them straight
    toward us; an all-steel haft with rings, a leather grip."""
    c = 15
    bar(a, 3, 53, c, 1, "stl")
    for s in (-1, 1):                                                                     # the plates above and below
        P(a, [(4, c + s), (4, c + 4 * s), (9, c + 7 * s), (13, c + 12 * s), (17, c + 7 * s), (22, c + 4 * s), (22, c + s)], "stl", 1 if s < 0 else 2)
        L(a, [(4, c + s), (4, c + 4 * s), (9, c + 7 * s), (13, c + 12 * s), (17, c + 7 * s), (22, c + 4 * s)], "stl", 0 if s < 0 else 1)
        L(a, [(7, c + 3 * s), (19, c + 3 * s)], "stl", 2 if s < 0 else 3)
        P(a, [(11, c + 5 * s), (13, c + 8 * s), (15, c + 5 * s)], "stl", 2 if s < 0 else 3)
    P(a, [(3, c - 1), (8, c - 2), (13, c - 3), (18, c - 2), (23, c - 1), (23, c + 1), (18, c + 2), (13, c + 3), (8, c + 2), (3, c + 1)], "stl", 1)    # the one that faces us
    L(a, [(3, c - 1), (8, c - 2), (13, c - 3), (18, c - 2), (23, c - 1)], "stl", 0), L(a, [(3, c), (23, c)], "stl", 0), L(a, [(3, c + 1), (8, c + 2), (13, c + 3), (18, c + 2), (23, c + 1)], "stl", 3)
    P(a, [(4, c - 2), (1, c), (4, c + 2)], "stl", 1), L(a, [(1, c), (3, c - 1)], "stl", 0)
    for x in (24, 30, 35):
        bar(a, x, x + 1, c, 3 if x == 24 else 2, "stl"), L(a, [(x + 1, c - 1), (x + 1, c + 2)], "stl", 2)
    leather(a, 38, 50, c), bar(a, 51, 52, c, 3, "stl"), ball(a, 54, c, 1.7, "stl")


def mace_gold(a):
    """A sceptre fit for bonking: a great ruby in a cage of gold bands that close in a small crown, pearls where they meet, a red grip with gold."""
    c = 15
    bar(a, 20, 53, c, 1, "gld")
    ball(a, 13, c, 8.2, "ruby")
    P(a, [(7, c - 3), (10, c - 7), (13, c - 6), (9, c - 1)], "ruby", 0), P(a, [(15, c + 6), (19, c + 2), (20, c + 4), (17, c + 7)], "ruby", 3)
    for w in (-8.6, 8.6, 0):                                                              # the bands
        pts = curve([(5, c), (7, c + w * 0.72), (13, c + w), (19, c + w * 0.72), (22, c)], 10)
        L(a, pts, "gld", 1, 2 if w else 1), L(a, [(x, y - 1) for x, y in pts], "gld", 0)
    L(a, [(6, c + 1), (21, c + 1)], "gld", 3)
    for y in (-8, 8):
        ball(a, 13, c + y, 1.5, "sinew")
    for y0, y1 in ((-4, -6), (0, 0), (4, 6)):                                              # the crown
        P(a, [(6, c + y0 - 2), (1, c + y1), (6, c + y0 + 2)], "gld", 1), L(a, [(6, c + y0 - 2), (1, c + y1)], "gld", 0), L(a, [(2, c + y1 + 1), (6, c + y0 + 2)], "gld", 2)
    R(a, [5, c - 5, 7, c + 5], "gld", 1), L(a, [(5, c - 5), (5, c + 4)], "gld", 0), L(a, [(7, c - 4), (7, c + 5)], "gld", 2)
    edge(a, c, [(21, 5), (23, 4), (26, 2)], "gld", ridge=False), L(a, [(21, c - 5), (21, c + 4)], "gld", 0)
    for x in (27, 33):
        bar(a, x, x + 1, c, 2, "gld")
    cord(a, 38, 50, c, 2, "ruby", "gld"), bar(a, 36, 37, c, 3, "gld"), bar(a, 51, 52, c, 3, "gld"), ball(a, 54, c, 1.5, "gld")


def mace_gem(a):
    """A burst of crystal: pointed stones grown outward from one middle, big and small in turn, in a silver cup."""
    c = 15
    bar(a, 20, 53, c, 1, "haft")
    for deg, r, w in ((50, 12, 1.6), (-50, 12, 1.6), (90, 14, 2.4), (-90, 14, 2.4), (135, 14, 2.4), (-135, 14, 2.4), (180, 14, 2.6)):
        q = np.radians(deg)
        u, v = np.cos(q), np.sin(q)
        shard(a, (14 + u * 3, c + v * 3), (14 + u * r, c + v * r), w)
        for s in (-1, 1):
            if r == 14:
                L(a, [(14 + u * 4 + v * (w + 0.6) * s, c + v * 4 - u * (w + 0.6) * s), (14 + u * 6 + v * (w + 0.6) * s, c + v * 6 - u * (w + 0.6) * s)], "crystal", 3)
    P(a, [(9, c - 1), (12, c - 5), (17, c - 5), (20, c - 1), (19, c + 3), (16, c + 5), (11, c + 4)], "crystal", 1), P(a, [(9, c - 1), (12, c - 5), (17, c - 5), (14, c - 1)], "crystal", 0), P(a, [(14, c), (20, c), (19, c + 3), (16, c + 5)], "crystal", 2), L(a, [(9, c), (14, c - 1), (16, c + 5)], "crystal", 0)
    P(a, [(20, c - 5), (23, c - 5), (26, c - 2), (26, c + 2), (23, c + 5), (20, c + 5), (21, c + 3), (19, c), (21, c - 3)], "stl", 1), L(a, [(20, c - 5), (23, c - 5), (26, c - 2)], "stl", 0), L(a, [(20, c + 5), (23, c + 5), (26, c + 2)], "stl", 2)
    ball(a, 23, c, 1.5, "indigo"), a.put(22, c - 1, "indigo", 0)
    bar(a, 27, 29, c, 2, "stl"), cord(a, 38, 50, c, 2, "indigo"), bar(a, 36, 37, c, 2, "stl"), bar(a, 51, 52, c, 2, "stl"), stone(a, 52, c, 1)


# ---- spears: 104 x 29
def spear_wood(a):
    """A practice spear: a blunt leaf whittled from pale wood, tied into a split pole with rope; a rag for a flag."""
    c = 14
    bar(a, 24, 101, c, 1, "haft")
    for x in (48, 56, 80, 88):
        L(a, [(x, c), (x + 3, c)], "haft", 3)
    edge(a, c, [(2, 2), (4, 3), (9, 5), (15, 5), (21, 3), (26, 2)], "train", ridge=False)
    L(a, [(6, c), (24, c)], "train", 0), L(a, [(6, c + 1), (24, c + 1)], "train", 3)
    for x0, x1, y in ((8, 13, -3), (12, 18, 3)):
        L(a, [(x0, c + y), (x1, c + y)], "train", 2 if y < 0 else 3)
    rope(a, 24, 33, c, 3)
    P(a, [(30, c + 3), (34, c + 3), (37, c + 9), (34, c + 8), (33, c + 11), (30, c + 8)], "sinew", 1), L(a, [(34, c + 3), (37, c + 9)], "sinew", 2), L(a, [(32, c + 4), (33, c + 10)], "sinew", 2), L(a, [(30, c + 3), (30, c + 8)], "sinew", 0)
    rope(a, 60, 72, c, 2)
    bar(a, 99, 102, c, 2, "haft")


def spear_bronze(a):
    """Bronze age: a long leaf with a hollow rib that runs on as the socket, rings cast round it, a bronze spike at the foot."""
    c = 14
    bar(a, 30, 96, c, 1, "haft")
    edge(a, c, [(0, 0), (4, 2), (9, 4), (14, 5), (19, 5), (24, 3), (27, 2), (38, 2)], "brz")
    L(a, [(4, c - 1), (38, c - 1)], "brz", 0), L(a, [(4, c), (38, c)], "brz", 1), L(a, [(4, c + 1), (27, c + 1)], "brz", 3), L(a, [(28, c + 2), (38, c + 2)], "brz", 2)
    for x in (28, 32, 37):
        bar(a, x, x + 1, c, 3, "brz"), L(a, [(x + 1, c - 2), (x + 1, c + 3)], "brz", 2)
    leather(a, 59, 72, c)
    for x in (57, 73):
        bar(a, x, x + 1, c, 2, "brz")
    edge(a, c, [(90, 2), (95, 2), (96, 1), (102, 0)], "brz", ridge=False), bar(a, 90, 91, c, 3, "brz")
    patina(a, c, (10, 3), (12, 3), (17, -3), (21, 2), (34, 1), (93, 1), (97, 0))


def spear_steel(a):
    """A winged spear: a long stiff blade with a ridge, two steel wings on its socket that stop whatever it meets, steel straps and rivets down the pole."""
    c = 14
    bar(a, 30, 100, c, 1, "haft")
    edge(a, c, [(0, 0), (5, 2), (11, 4), (20, 4), (25, 3), (28, 2)], "stl")
    L(a, [(5, c + 1), (26, c + 1)], "stl", 3)
    for s in (-1, 1):
        P(a, [(29, c + 2 * s), (27, c + 6 * s), (23, c + 9 * s), (21, c + 11 * s), (28, c + 11 * s), (33, c + 7 * s), (35, c + 2 * s)], "stl", 1)
        L(a, [(28, c + 4 * s), (27, c + 6 * s), (23, c + 9 * s), (21, c + 11 * s)], "stl", 0), L(a, [(22, c + 11 * s), (28, c + 11 * s), (33, c + 7 * s), (35, c + 2 * s)], "stl", 0 if s < 0 else 2), L(a, [(27, c + 9 * s), (32, c + 4 * s)], "stl", 2 if s < 0 else 3)
    bar(a, 27, 36, c, 2, "stl"), bar(a, 37, 48, c, 1, "stl")
    for x in (40, 45):
        a.put(x, c, "stl", 3)
    bar(a, 36, 37, c, 3, "stl")
    leather(a, 59, 72, c)
    bar(a, 96, 101, c, 2, "stl"), L(a, [(98, c - 1), (98, c + 2)], "stl", 2)


def spear_gold(a):
    """A palace guard's: a broad gold blade with a flame's wavy edge at its foot and two small wings, a ruby in its heart, a red tassel, red grip, gold knob."""
    c = 14
    bar(a, 32, 100, c, 1, "haft")
    wings(a, 27, c, 9, 9)
    edge(a, c, [(0, 0), (4, 1), (10, 3), (15, 4), (18, 3), (21, 5), (25, 4), (29, 5), (32, 3)], "gld")
    L(a, [(5, c + 1), (22, c + 1)], "gld", 3)
    ball(a, 27, c, 2.6, "ruby"), a.put(26, c - 1, "ruby", 0), a.put(26, c - 2, "ruby", 0), a.put(25, c - 1, "ruby", 0)
    bar(a, 33, 38, c, 2, "gld"), bar(a, 33, 34, c, 3, "gld")
    P(a, [(35, c + 2), (39, c + 2), (42, c + 9), (40, c + 12), (36, c + 11), (34, c + 8)], "ruby", 1)
    for x0, x1, q in ((36, 35, 2), (38, 38, 2), (37, 37, 0), (39, 41, 2)):
        L(a, [(x0, c + 4), (x1, c + 11)], "ruby", q)
    L(a, [(35, c + 3), (39, c + 3)], "gld", 1), L(a, [(35, c + 4), (39, c + 4)], "gld", 2)
    cord(a, 60, 72, c, 2, "ruby", "gld")
    for x in (58, 73):
        bar(a, x, x + 1, c, 3, "gld")
    bar(a, 96, 98, c, 2, "gld"), ball(a, 100, c, 2, "gld")


def spear_gem(a):
    """A long splinter of crystal, cut aslant, two smaller ones growing beside it, in silver horns; a dark blue grip, a cut stone at the foot."""
    c = 14
    bar(a, 32, 99, c, 1, "haft")
    for s in (-1, 1):
        shard(a, (29, c + 4 * s), (15, c + 9 * s), 1.8)
    crystal(a, c, 0, [(0, 0), (9, 4), (17, 3), (18, 5), (30, 4)], (9, 18, 26), 30)
    for s in (-1, 1):
        P(a, [(30, c + 2 * s), (29, c + 5 * s), (25, c + 9 * s), (30, c + 9 * s), (34, c + 5 * s), (35, c + 2 * s)], "stl", 1), L(a, [(29, c + 5 * s), (25, c + 9 * s)], "stl", 0), L(a, [(26, c + 9 * s), (30, c + 9 * s), (34, c + 5 * s), (35, c + 2 * s)], "stl", 0 if s < 0 else 2)
    bar(a, 29, 37, c, 3, "stl"), ball(a, 33, c, 2, "indigo"), a.put(32, c - 1, "indigo", 0), bar(a, 38, 42, c, 2, "stl")
    cord(a, 60, 72, c, 2, "indigo")
    for x in (58, 73):
        bar(a, x, x + 1, c, 2, "stl")
    stone(a, 97, c, 2)


# ---- great hammers: 94 x 45
def drum(a, x0, x1, c, h, mat):
    """A head turned like a barrel, standing across the haft: lit on the left, dark on the right."""
    R(a, [x0, c - h, x1, c + h], mat, 1)
    w = x1 - x0
    R(a, [x0, c - h, x0 + w // 7, c + h], mat, 0), R(a, [x0 + w * 2 // 3, c - h, x1, c + h], mat, 2), L(a, [(x1, c - h), (x1, c + h)], mat, 3)


def ham_wood(a):
    """A tent-peg mallet for a giant: a whole log with its bark on, sawn ends that show the rings, two hoops of rope, a stout branch through it."""
    c = 22
    bar(a, 20, 91, c, 1, "haft")
    for x in (32, 44, 52):
        L(a, [(x, c), (x + 3, c)], "haft", 3)
    drum(a, 4, 24, c, 16, "haft")
    for x0, y0, y1 in ((9, -14, -6), (13, -12, -3), (18, -15, -7), (11, 2, 9), (16, -2, 6), (20, 3, 12), (8, 6, 12), (21, -10, -2)):
        L(a, [(x0, c + y0), (x0 + 1, c + (y0 + y1) // 2), (x0, c + y1)], "haft", 3)
    for y in (-16, 16):                                                                   # the sawn ends
        P(a, [(2, c + y), (5, c + y - 3), (23, c + y - 3), (26, c + y), (23, c + y + 3), (5, c + y + 3)], "train", 1)
        L(a, [(2, c + y), (5, c + y - 3), (23, c + y - 3)], "train", 0), L(a, [(5, c + y + 3), (23, c + y + 3), (26, c + y)], "train", 2)
        L(a, [(8, c + y), (10, c + y - 1), (18, c + y - 1), (20, c + y), (18, c + y + 1), (10, c + y + 1), (8, c + y)], "train", 2), L(a, [(13, c + y), (15, c + y)], "train", 3)
    for y in (-9, 9):
        for k in (-1, 1):
            L(a, [(3, c + y + k), (25, c + y + k)], "sinew", 0 if k < 0 else 2, 1), L(a, [(3, c + y), (25, c + y)], "sinew", 1)
        for x in range(4, 26, 3):
            a.put(x, c + y, "sinew", 2), a.put(x + 1, c + y - 1, "sinew", 1)
    R(a, [1, c - 2, 3, c + 2], "haft", 1), L(a, [(1, c - 2), (1, c + 2)], "haft", 0)
    rope(a, 26, 30, c, 3), rope(a, 64, 84, c, 2), bar(a, 88, 92, c, 2, "haft")


def ham_bronze(a):
    """A temple hammer: an old bronze block with flared striking faces, a border of waves, a great spiral on its cheek, rivets, green in the corners."""
    c = 22
    bar(a, 22, 90, c, 1, "haft")
    drum(a, 5, 24, c, 15, "brz")
    for s in (-1, 1):
        P(a, [(5, c + 11 * s), (2, c + 15 * s), (2, c + 19 * s), (27, c + 19 * s), (27, c + 15 * s), (24, c + 11 * s)], "brz", 1)
        R(a, [2, min(c + 16 * s, c + 19 * s), 27, max(c + 16 * s, c + 19 * s)], "brz", 1), L(a, [(2, c + (16 if s > 0 else -19)), (27, c + (16 if s > 0 else -19))], "brz", 0), L(a, [(3, c + (19 if s > 0 else -16)), (27, c + (19 if s > 0 else -16))], "brz", 2)
        L(a, [(4, c + 13 * s), (25, c + 13 * s)], "brz", 3), L(a, [(27, c + 15 * s), (27, c + 19 * s)], "brz", 2)
    R(a, [7, c - 8, 22, c + 8], "brz", 2), L(a, [(7, c - 8), (22, c - 8), (22, c + 8), (7, c + 8), (7, c - 8)], "brz", 3)
    L(a, [(10, c + 6), (19, c + 6), (19, c - 5), (10, c - 5), (10, c + 3), (16, c + 3), (16, c - 2), (13, c - 2), (13, c)], "brz", 0), L(a, [(11, c + 7), (20, c + 7), (20, c - 4)], "brz", 3)
    for x in (4, 25):
        for y in (-10, 10):
            ball(a, x, c + y, 1, "brz")
    R(a, [1, c - 2, 4, c + 2], "brz", 1), L(a, [(1, c - 2), (1, c + 2)], "brz", 0), L(a, [(2, c + 2), (4, c + 2)], "brz", 2)
    edge(a, c, [(25, 4), (29, 3), (34, 2)], "brz", ridge=False), bar(a, 30, 31, c, 3, "brz")
    patina(a, c, (5, 12), (23, -12), (24, 12), (8, 14), (9, -11), (26, 2), (20, 17))
    leather(a, 64, 84, c)
    P(a, [(86, c - 2), (88, c - 4), (92, c - 2), (92, c + 2), (88, c + 4), (86, c + 2)], "brz", 1), L(a, [(86, c - 2), (88, c - 4), (92, c - 2)], "brz", 0), L(a, [(88, c + 4), (92, c + 2)], "brz", 2)


def ham_steel(a):
    """A war maul: a square steel head with a toothed face to strike with, a long curved beak on its other side, a spike ahead, straps down the haft."""
    c = 22
    bar(a, 24, 90, c, 1, "haft")
    P(a, curve([(7, c - 6), (8, c - 13), (13, c - 19), (21, c - 21)], 8) + curve([(21, c - 20), (18, c - 16), (19, c - 11), (21, c - 6)], 8), "stl", 1)
    L(a, curve([(7, c - 6), (8, c - 13), (13, c - 19), (21, c - 21)], 8), "stl", 0), L(a, curve([(20, c - 20), (18, c - 16), (19, c - 11), (21, c - 6)], 8), "stl", 2), L(a, curve([(13, c - 7), (13, c - 13), (17, c - 18)], 8), "stl", 2)
    P(a, [(0, c), (5, c - 3), (5, c + 3)], "stl", 1), L(a, [(0, c), (5, c - 3)], "stl", 0), L(a, [(1, c + 1), (5, c + 3)], "stl", 2)
    R(a, [5, c - 6, 23, c + 7], "stl", 1), L(a, [(5, c - 6), (23, c - 6)], "stl", 0), L(a, [(5, c - 6), (5, c + 7)], "stl", 0), L(a, [(23, c - 5), (23, c + 7)], "stl", 2), R(a, [9, c - 3, 19, c + 4], "stl", 2), L(a, [(9, c - 3), (19, c - 3)], "stl", 3), L(a, [(9, c + 4), (19, c + 4)], "stl", 0)
    P(a, [(14, c - 2), (17, c), (14, c + 3), (11, c)], "stl", 1), a.put(14, c, "stl", 0)
    P(a, [(7, c + 7), (21, c + 7), (24, c + 12), (24, c + 15), (4, c + 15), (4, c + 12)], "stl", 1), L(a, [(7, c + 8), (4, c + 12), (4, c + 15)], "stl", 0), L(a, [(21, c + 8), (24, c + 12), (24, c + 15)], "stl", 2), L(a, [(5, c + 12), (23, c + 12)], "stl", 2)
    for x in (4, 9, 14, 19):
        P(a, [(x, c + 15), (x + 5, c + 15), (x + 2.5, c + 19)], "stl", 1), L(a, [(x, c + 15), (x + 2, c + 19)], "stl", 0), L(a, [(x + 5, c + 16), (x + 3, c + 18)], "stl", 2)
    bar(a, 24, 26, c, 3, "stl"), bar(a, 27, 44, c, 1, "stl")
    for x in (31, 36, 41):
        a.put(x, c, "stl", 3)
    bar(a, 45, 46, c, 2, "stl"), leather(a, 64, 84, c), bar(a, 62, 63, c, 2, "stl"), bar(a, 86, 91, c, 2, "stl"), L(a, [(88, c - 1), (88, c + 2)], "stl", 2)


def ham_gold(a):
    """A king's hammer: an hourglass of gold, either face a crown turned outward, rubies on its band, a great ruby in a ring of rays at its waist."""
    c = 22
    bar(a, 20, 90, c, 1, "haft")
    for s in (-1, 1):
        side = curve([(8, c), (8, c + 5 * s), (5, c + 10 * s), (2, c + 13 * s)], 8)
        other = [(30 - x, y) for x, y in reversed(side)]
        P(a, side + other, "gld", 1), L(a, side, "gld", 0), P(a, [(x, y) for x, y in other] + [(19, c)], "gld", 2)
        R(a, [2, min(c + 12 * s, c + 15 * s), 28, max(c + 12 * s, c + 15 * s)], "gld", 1), L(a, [(2, c + (12 if s > 0 else -15)), (28, c + (12 if s > 0 else -15))], "gld", 0), L(a, [(2, c + (15 if s > 0 else -12)), (28, c + (15 if s > 0 else -12))], "gld", 2)
        for x in (4, 11, 19, 26):                                                         # the crown's points
            P(a, [(x - 3, c + 15 * s), (x - 1, c + 20 * s), (x + 1, c + 20 * s), (x + 3, c + 15 * s)], "gld", 1), L(a, [(x - 3, c + 15 * s), (x - 1, c + 20 * s)], "gld", 0), L(a, [(x + 3, c + 16 * s), (x + 1, c + 20 * s)], "gld", 2)
        for x in (8, 15, 22):
            ball(a, x, c + 13.5 * s, 1.2, "ruby")
        L(a, curve([(12, c + 6 * s), (11, c + 10 * s)], 4), "gld", 2), L(a, curve([(18, c + 6 * s), (19, c + 10 * s)], 4), "gld", 3)
    P(a, [(1, c), (6, c - 3), (6, c + 3)], "gld", 1), L(a, [(1, c), (6, c - 3)], "gld", 0), L(a, [(2, c + 1), (6, c + 3)], "gld", 2)
    xx, yy = grid(a)
    ball(a, 15, c, 7, "gld"), a.fill(np.hypot(xx - 15, yy - c) < 5, "gld", 3), ball(a, 15, c, 3.9, "ruby"), P(a, [(12, c - 2), (14, c - 4), (16, c - 3), (13, c)], "ruby", 0)
    edge(a, c, [(22, 4), (26, 3), (30, 2)], "gld", ridge=False)
    for x in (31, 38, 45):
        bar(a, x, x + 1, c, 2, "gld")
    cord(a, 64, 84, c, 2, "ruby", "gld"), bar(a, 62, 63, c, 3, "gld"), bar(a, 85, 86, c, 3, "gld"), ball(a, 90, c, 2.6, "gld"), a.put(90, c, "ruby", 1), a.put(89, c, "ruby", 0)


def ham_gem(a):
    """A whole crystal column for a head, both ends cut to broad facets, silver belt and claws about its middle with a dark blue stone."""
    c = 22
    bar(a, 20, 90, c, 1, "haft")
    for x0, x1, tone in ((3, 8, 0), (9, 17, 1), (18, 23, 2), (24, 26, 1)):                    # the long faces of the column
        R(a, [x0, c - 15, x1, c + 15], "crystal", tone)
    for s in (-1, 1):
        top = [(8, c + 20 * s), (20, c + 20 * s)]
        P(a, [(3, c + 14 * s), top[0], (9, c + 13 * s)], "crystal", 1 if s < 0 else 2), P(a, [(9, c + 13 * s), top[0], top[1], (18, c + 13 * s)], "crystal", 0 if s < 0 else 1)
        P(a, [(18, c + 13 * s), top[1], (26, c + 14 * s)], "crystal", 2), L(a, [(3, c + 14 * s), (9, c + 13 * s), (18, c + 13 * s), (26, c + 14 * s)], "crystal", 0 if s < 0 else 3)
        L(a, [(9, c + 13 * s), top[0]], "crystal", 0), L(a, [(18, c + 13 * s), top[1]], "crystal", 0)
    L(a, [(8, c - 13), (8, c + 13)], "crystal", 0), L(a, [(18, c - 13), (18, c + 13)], "crystal", 0), L(a, [(26, c - 13), (26, c + 13)], "crystal", 3)
    L(a, [(10, c + 11), (17, c + 7)], "crystal", 0), L(a, [(10, c - 7), (17, c - 11)], "crystal", 0), L(a, [(19, c - 8), (23, c - 10)], "crystal", 1)
    R(a, [1, c - 4, 28, c + 4], "stl", 1), L(a, [(1, c - 4), (28, c - 4)], "stl", 0), L(a, [(1, c + 4), (28, c + 4)], "stl", 2), L(a, [(3, c + 2), (26, c + 2)], "stl", 2)
    for x in (4, 25):
        for s in (-1, 1):
            P(a, [(x - 2, c + 4 * s), (x, c + 9 * s), (x + 2, c + 4 * s)], "stl", 1), L(a, [(x - 2, c + 4 * s), (x, c + 9 * s)], "stl", 0), L(a, [(x + 2, c + 5 * s), (x + 1, c + 7 * s)], "stl", 2)
    ball(a, 14, c, 4, "stl"), ball(a, 14, c, 2.8, "indigo"), a.put(13, c - 1, "indigo", 0), a.put(13, c - 2, "indigo", 0), a.put(12, c - 1, "indigo", 0)
    bar(a, 29, 38, c, 2, "stl"), bar(a, 29, 30, c, 3, "stl")
    cord(a, 64, 84, c, 2, "indigo"), bar(a, 62, 63, c, 2, "stl"), bar(a, 85, 86, c, 2, "stl"), stone(a, 87, c, 2)


# ---- wands: 48 x 23
def wand_wood(a):
    """Her own work: a crooked twig with a stub of a branch, a star sawn from a board tied to its end, rope for a grip."""
    c = 11
    L(a, curve([(12, c), (18, c - 1), (24, c), (30, c)], 8), "haft", 1, 3), L(a, curve([(12, c - 1), (18, c - 2), (24, c - 1), (30, c - 1)], 8), "haft", 0), L(a, curve([(12, c + 1), (18, c), (24, c + 1), (30, c + 1)], 8), "haft", 2)
    P(a, [(21, c - 1), (23, c - 5), (25, c - 5), (25, c - 1)], "haft", 1), L(a, [(21, c - 2), (23, c - 5)], "haft", 0), a.put(24, c - 5, "train", 0), a.put(25, c - 5, "train", 1), L(a, [(20, c), (22, c)], "haft", 3)
    q = [np.pi + k * np.pi / 5 for k in range(10)]
    pts = [(9 + (8.6 if k % 2 == 0 else 4) * np.cos(v), c + (8.6 if k % 2 == 0 else 4) * np.sin(v)) for k, v in enumerate(q)]
    P(a, pts, "train", 1)
    for k in range(0, 10, 2):                                                            # every point of the star has a lit and a shaded side
        for side, tone in ((1, None), (-1, None)):
            o = pts[(k + side) % 10]
            lit = (o[0] - 9) + (o[1] - c) * 2
            P(a, [(9, c), pts[k], o], "train", 0 if lit < -3 else 2 if lit > 3 else 1)
    L(a, [(13, c - 2), (15, c + 2)], "sinew", 0), L(a, [(15, c - 2), (13, c + 2)], "sinew", 1), L(a, [(16, c - 2), (16, c + 2)], "sinew", 1)
    rope(a, 29, 40, c, 2), bar(a, 41, 44, c, 2, "haft"), L(a, [(42, c), (43, c)], "haft", 3)


def wand_bronze(a):
    """An old bronze rod; a green snake winds up it and holds a turquoise egg in its open jaws."""
    c = 11
    bar(a, 10, 30, c, 1, "brz")
    for x in range(13, 30):                                                              # its coils: over the rod going down, behind it going up
        v = (x - 13) * 2 * np.pi / 8
        y = int(round(c + 3 * np.sin(v)))
        if np.cos(v) > -0.1 or abs(y - c) > 1:
            for d, tone in ((-1, 0), (0, 1), (1, 2)):
                a.put(x, y + d, "verd", tone)
    for s in (-1, 1):                                                                    # its jaws, wide open
        P(a, [(15, c), (14, c + 3 * s), (11, c + 5 * s), (6, c + 6 * s), (2, c + 7 * s), (3, c + 5 * s), (8, c + 3 * s), (10, c)], "verd", 1 if s < 0 else 2)
        L(a, [(14, c + 3 * s), (11, c + 5 * s), (6, c + 6 * s), (2, c + 7 * s)], "verd", 0 if s < 0 else 1)
        a.put(3, c + 4 * s, "sinew", 0)
    a.put(10, c - 4, "haft", 3), a.put(11, c - 4, "haft", 3), a.put(10, c - 5, "brz", 0), L(a, [(9, c - 1), (9, c + 1)], "haft", 3)
    ball(a, 5, c, 2.5, "bm_turq"), a.put(4, c - 1, "bm_turq", 0), a.put(4, c - 2, "bm_turq", 0)
    bar(a, 30, 31, c, 3, "brz"), leather(a, 32, 40, c)
    P(a, [(41, c - 2), (43, c - 3), (45, c - 1), (45, c + 1), (43, c + 3), (41, c + 2)], "brz", 1), L(a, [(41, c - 2), (43, c - 3), (45, c - 1)], "brz", 0), L(a, [(43, c + 3), (45, c + 1)], "brz", 2)


def wand_steel(a):
    """A battle mage's: four steel ribs like a small mace's round a spark of blue light, a ringed steel rod, a leather grip."""
    c = 11
    xx, yy = grid(a)
    got = np.hypot((xx - 9) / 7.5, (yy - c) / 6.5) <= 1
    a.fill(got, "stl", 3)
    ball(a, 9, c, 3.4, "bm_spark"), a.fill(np.hypot(xx - 9, yy - c) < 2, "bm_spark", 0)
    for w in (-6, 6):
        pts = curve([(2, c), (4, c + w * 0.75), (9, c + w), (14, c + w * 0.75), (17, c)], 10)
        L(a, pts, "stl", 1 if w < 0 else 2, 2), L(a, [(x, y - 1) for x, y in pts], "stl", 0 if w < 0 else 1)
    L(a, curve([(7, c - 6), (5, c - 3), (5, c + 3), (7, c + 6)], 8), "stl", 1), L(a, curve([(12, c - 6), (14, c - 3), (14, c + 3), (12, c + 6)], 8), "stl", 2)
    P(a, [(0, c), (4, c - 2), (4, c + 2)], "stl", 1), L(a, [(0, c), (4, c - 2)], "stl", 0), L(a, [(1, c + 1), (4, c + 2)], "stl", 2)
    bar(a, 16, 30, c, 1, "stl")
    for x, h in ((17, 3), (22, 2), (27, 2), (30, 3)):
        L(a, [(x, c - h), (x, c + h)], "stl", 1), L(a, [(x, c - h), (x, c - 1)], "stl", 0), L(a, [(x + 1, c - h + 1), (x + 1, c + h)], "stl", 2)
    leather(a, 32, 40, c), bar(a, 41, 42, c, 3, "stl"), ball(a, 44, c, 1.8, "stl")


def wand_gold(a):
    """A court wand: a ruby cut as a heart between two gold wings, a gold rod with a winding line, a red grip, a pearl."""
    c = 11
    for s in (-1, 1):
        P(a, [(16, c + s), (15, c + 5 * s), (11, c + 8 * s), (4, c + 10 * s), (7, c + 7 * s), (3, c + 7 * s), (7, c + 4 * s), (11, c)], "gld", 1)
        L(a, [(14, c + 6 * s), (11, c + 8 * s), (4, c + 10 * s)], "gld", 0 if s < 0 else 2), L(a, [(7, c + 7 * s), (11, c + 6 * s), (14, c + 3 * s)], "gld", 3), L(a, [(4, c + 7 * s), (8, c + 5 * s)], "gld", 0)
    P(a, [(2, c), (7, c - 4), (10, c - 4), (12, c - 2), (11, c), (12, c + 2), (10, c + 4), (7, c + 4)], "ruby", 1)
    P(a, [(3, c), (7, c - 4), (9, c - 4), (7, c - 1)], "ruby", 0), P(a, [(7, c + 4), (10, c + 4), (12, c + 2), (8, c + 2)], "ruby", 2)
    bar(a, 12, 30, c, 1, "gld"), bar(a, 13, 15, c, 3, "gld"), L(a, [(15, c - 2), (15, c + 3)], "gld", 2)
    for x in range(17, 29, 4):
        a.put(x, c + 1, "gld", 3), a.put(x + 1, c, "gld", 3), a.put(x + 2, c - 1, "gld", 3)
    bar(a, 30, 31, c, 3, "gld"), bar(a, 32, 40, c, 2, "ruby")
    L(a, [(36, c - 2), (36, c + 2)], "gld", 1), a.put(36, c - 2, "gld", 0)
    bar(a, 41, 42, c, 3, "gld"), ball(a, 44, c, 2, "sinew")


def wand_gem(a):
    """One long splinter of crystal cut aslant, in three silver claws; a dark blue grip, a cut stone at its end."""
    c = 11
    crystal(a, c, 0, [(0, 0), (8, 3), (15, 3), (16, 4), (24, 3)], (8, 16), 24, table=1)
    for s in (-1, 1):
        P(a, [(24, c + 2 * s), (22, c + 4 * s), (17, c + 6 * s), (23, c + 7 * s), (28, c + 5 * s), (29, c + 2 * s)], "stl", 1), L(a, [(22, c + 4 * s), (17, c + 6 * s)], "stl", 0), L(a, [(19, c + 6 * s), (23, c + 7 * s), (28, c + 5 * s), (29, c + 2 * s)], "stl", 0 if s < 0 else 2)
    P(a, [(18, c), (24, c - 2), (24, c + 2)], "stl", 1), L(a, [(18, c), (24, c - 2)], "stl", 0)
    bar(a, 24, 30, c, 3, "stl"), ball(a, 27, c, 1.6, "indigo"), a.put(26, c - 1, "indigo", 0)
    cord(a, 31, 40, c, 2, "indigo"), bar(a, 41, 41, c, 3, "stl"), stone(a, 42, c, 1)


# ---- two shields with more depth (the other three keep their first drawing): 43 x 43
def shield_steel(a):
    """A knight's shield: a domed blue field that catches the light at its shoulder, a thick steel rim, a raised steel cross that throws a shadow, a boss."""
    lm.shield_steel(a)
    c, xx, yy = a.w // 2, *grid(a)
    on = a.mat == "bm_cloth"
    d = np.hypot((xx - 11) / 17, (yy - 9) / 20)
    a.fill(on, "bm_cloth", 1), a.fill(on & (d < 0.42), "bm_cloth", 0), a.fill(on & (d > 1.15), "bm_cloth", 2)
    steel = a.mat == "stl"
    a.fill(on & (np.roll(steel, 1, 0) | np.roll(steel, 1, 1)), "bm_cloth", 3)                   # the shadow under rim and cross
    L(a, [(c - 2, 5), (c - 2, 13)], "stl", 0), L(a, [(c - 2, 22), (c - 2, 36)], "stl", 0), L(a, [(c + 2, 5), (c + 2, 36)], "stl", 2), L(a, [(c, 5), (c, 37)], "stl", 1), L(a, [(c - 1, 5), (c - 1, 37)], "stl", 1), L(a, [(c + 1, 5), (c + 1, 37)], "stl", 2)
    for x, y in ((c, 8), (c, 30), (9, 17), (33, 17)):
        ball(a, x, y, 1.2, "stl"), a.put(x + 1, y + 1, "stl", 3)
    d = np.hypot(xx - c, yy - 17)
    a.fill(d <= 6.3, "stl", 3), ball(a, c, 17, 5, "stl"), a.fill((d <= 3.4), "stl", 1), a.fill((d <= 3.4) & (xx - c + yy - 17 > 1.5), "stl", 2), a.fill(np.hypot(xx - c + 1.5, yy - 15.5) < 1.5, "stl", 0)


def shield_gem(a):
    """One flat six-sided stone: a broad table that mirrors the sky in two slanted bands, six bevels each with its own light, a silver frame with claws."""
    c, m = a.w // 2, a.h // 2
    outer = [(c, 1), (a.w - 3, 11), (a.w - 3, a.h - 12), (c, a.h - 2), (2, a.h - 12), (2, 11)]
    P(a, outer, "stl", 1)
    L(a, [outer[3], outer[4], outer[5], outer[0]], "stl", 0, 2), L(a, [outer[1], outer[2], outer[3]], "stl", 2, 2), L(a, [outer[0], outer[1]], "stl", 0)
    o = [(c, 5), (a.w - 7, 13), (a.w - 7, a.h - 14), (c, a.h - 6), (6, a.h - 14), (6, 13)]
    i = [(c, 12), (c + 9, 17), (c + 9, m + 5), (c, m + 10), (c - 9, m + 5), (c - 9, 17)]
    P(a, o, "crystal", 1)
    for k, tone in enumerate((1, 2, 3, 2, 1, 0)):
        n = (k + 1) % 6
        P(a, [o[k], o[n], i[n], i[k]], "crystal", tone)
    P(a, i, "crystal", 1)
    xx, yy = grid(a)
    table = a.mask("poly", i)
    q = xx + yy
    a.fill(table & (q > c + m + 7), "crystal", 2), a.fill(table & (q >= c + m - 9) & (q <= c + m - 3), "crystal", 0), a.fill(table & (q >= c + m + 1) & (q <= c + m + 2), "crystal", 0)
    L(a, [i[1], i[2], i[3], i[4]], "crystal", 3), L(a, [i[4], i[5], i[0], i[1]], "crystal", 0)
    for k in range(6):
        L(a, [o[k], i[k]], "crystal", 0)
    L(a, o + [o[0]], "stl", 3)
    for k in range(6):                                                                   # the claws at the corners
        x, y = o[k]
        u = np.array([c - x, m - y], float) / np.hypot(c - x, m - y)
        L(a, [(x - u[0] * 2, y - u[1] * 2), (x + u[0] * 3, y + u[1] * 3)], "stl", 1, 3), a.put(int(round(x + u[0])), int(round(y + u[1])), "stl", 0)
    for x, y in (o[0], o[3]):
        ball(a, x, y, 1, "indigo")


NEW = {}
for m in ("wood", "bronze", "steel", "gold", "gem"):
    NEW[f"w_{m}_longsword"] = (globals()["long_" + m], (88, 31), (66, 15))
    NEW[f"w_{m}_greatsword"] = (globals()["great_" + m], (120, 43), (94, 21))
    NEW[f"w_{m}_axe"] = (globals()["axe_" + m], (59, 41), (44, 20))
    NEW[f"w_{m}_mace"] = (globals()["mace_" + m], (57, 31), (44, 15))
    NEW[f"w_{m}_spear"] = (globals()["spear_" + m], (104, 29), (66, 14))
    NEW[f"w_{m}_hammer"] = (globals()["ham_" + m], (95, 45), (76, 22))
    NEW[f"w_{m}_wand"] = (globals()["wand_" + m], (48, 23), (36, 11))
for m in ("steel", "gem"):
    NEW[f"w_{m}_shield"] = (globals()["shield_" + m], (43, 43), (21, 21))


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
