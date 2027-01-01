"""The ten basic daggers and swords drawn again after pictures of real ones (2027-01-01): practice wood, bronze age, a knight's steel, royal gold, cut
crystal. All point left, the grip on the middle row. Drawing only so far: the game still shows lily_basic.py.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_band import grid
from lily_oddments import curve


def edge(a, c, prof, mat, ridge=True, mid=None):
    """A double-edged blade: prof = (x, half-height) points. Its upper bevel in the light with a bright edge, its lower one in the shade with a thin glint."""
    xx, yy = grid(a)
    xs = np.arange(a.w)
    h = np.floor(np.interp(xs, *zip(*prof)) + 0.5)
    m = np.floor(np.interp(xs, *zip(*mid)) + 0.5) if mid else np.full(a.w, float(c))
    v, n = yy - m[xx], h[xx]
    got = (xx >= prof[0][0]) & (xx <= prof[-1][0]) & (abs(v) <= n)
    a.fill(got, mat, 1), a.fill(got & (v > 0), mat, 2), a.fill(got & (v == -n), mat, 0), a.fill(got & (v == n) & (n > 2), mat, 1)
    if ridge:
        a.fill(got & (v == 0) & (n > 1), mat, 0)
    return got


def bar(a, x0, x1, c, half, mat):
    R(a, [x0, c - half, x1, c + half], mat, 1), L(a, [(x0, c - half), (x1, c - half)], mat, 0), L(a, [(x0, c + half), (x1, c + half)], mat, 2)


def ball(a, x, y, r, mat):
    xx, yy = grid(a)
    d = np.hypot(xx - x, yy - y)
    a.fill(d <= r + 0.3, mat, 1), a.fill((d <= r + 0.3) & ((xx - x) + (yy - y) > r * 0.7), mat, 2), a.fill((d <= r + 0.3) & ((xx - x) + (yy - y) < -r * 0.7), mat, 0)


def cord(a, x0, x1, c, half, mat, over=None):
    """A grip wound slantwise: one dark turn in three (or turns of a second colour)."""
    bar(a, x0, x1, c, half, mat)
    for y in range(c - half, c + half + 1):
        for x in range(x0, x1 + 1):
            if (x - x0 + (y - c)) % 3 == 0:
                a.put(x, y, over or mat, (0 if y < c else 1 if y == c else 2) if over else 3 if y != c - half else 2)


def rope(a, x0, x1, c, half):
    bar(a, x0, x1, c, half, "sinew")
    for x in range(x0 + 1, x1 + 1, 2):
        L(a, [(x, c - half), (x - 1, c + half)], "sinew", 2), a.put(x - 1, c + half, "sinew", 3)


def crystal(a, c, tip, top, cuts, end, table=2):
    """A blade cut from one stone: bevels above and below a flat middle, broken by slanted cuts; no two neighbouring faces have the same light."""
    xx, yy = grid(a)
    xs = np.arange(a.w)
    h = np.floor(np.interp(xs, *zip(*top)) + 0.5)[xx]
    v = yy - c
    got = (xx >= tip) & (xx <= end) & (abs(v) <= h)
    flat = np.minimum(table, np.maximum(0, h - 2))
    k = np.zeros((a.h, a.w), int)
    for q in cuts:
        k += xx + (v * 1) >= q
    up, low = np.array([1, 0, 1, 0, 1, 0])[k], np.array([2, 3, 2, 3, 2, 3])[k]
    a.fill(got, "crystal", 1)
    for t in (0, 1):
        a.fill(got & (v < -flat) & (up == t), "crystal", t)
    a.fill(got & (v > flat) & (low == 2), "crystal", 2), a.fill(got & (v > flat) & (low == 3), "crystal", 1)
    a.fill(got & (v > 0) & (v <= flat) & (k % 2 == 1), "crystal", 2)
    a.fill(got & (v == -flat) & (h > 2), "crystal", 0), a.fill(got & (v == flat) & (h > 2), "crystal", 2)
    a.fill(got & (v == h) & (h > 2), "crystal", 3)
    for q in cuts:                                                                       # the edge of each cut catches the light
        for y in range(c - 8, c + 9):
            x = q - (y - c)
            if 0 <= x < a.w and 0 <= y < a.h and got[y, x]:
                a.put(x, y, "crystal", 0)


def sword_wood(a):
    """A practice sword: one plank with a rounded tip and a worn groove, a shaped crosspiece of darker wood tied on with cord, a wooden knob."""
    c = 14
    edge(a, c, [(2, 2), (4, 3), (42, 3)], "train", ridge=False)
    L(a, [(9, c), (36, c)], "train", 3), L(a, [(9, c + 1), (36, c + 1)], "train", 0)
    for x0, x1, y in ((6, 13, -2), (20, 28, -2), (15, 23, 2), (30, 37, 2)):
        L(a, [(x0, c + y), (x1, c + y)], "train", 2 if y < 0 else 3)
    for x, s in ((17, -1), (18, -1), (27, 1)):                                            # dents
        a.mat[c + 3 * s, x] = ""
    P(a, [(41, c - 4), (39, c - 8), (40, c - 10), (45, c - 10), (46, c - 8), (45, c - 4), (45, c + 4), (46, c + 8), (45, c + 10), (40, c + 10), (39, c + 8), (41, c + 4)], "haft", 1)
    L(a, [(41, c - 4), (39, c - 8), (40, c - 10), (45, c - 10)], "haft", 0), L(a, [(41, c + 4), (41, c - 3)], "haft", 0), L(a, [(45, c - 4), (45, c + 4), (46, c + 8), (45, c + 10), (41, c + 10)], "haft", 2)
    for s in (-1, 1):
        L(a, [(40, c - 3 * s), (46, c + 3 * s)], "sinew", 1 if s > 0 else 0)
        L(a, [(40, c - 3 * s + 1), (46, c + 3 * s + 1)], "sinew", 2)
    rope(a, 47, 55, c, 2)
    ball(a, 59, c, 3.4, "haft"), a.put(59, c, "haft", 2), a.put(60, c - 1, "haft", 2)


def sword_bronze(a):
    """Bronze age: a leaf blade, widest past its middle, with a round rib and a line cut beside each edge, notched shoulders, horned hilt plates with
    rivets, a mushroom pommel; green where nobody polished."""
    c = 14
    edge(a, c, [(1, 0), (5, 2), (11, 4), (14, 5), (20, 5), (23, 4), (29, 3), (37, 3), (39, 4), (42, 5)], "brz")
    L(a, [(5, c - 1), (40, c - 1)], "brz", 0), L(a, [(5, c), (41, c)], "brz", 1), L(a, [(5, c + 1), (40, c + 1)], "brz", 3)
    L(a, [(11, c - 3), (22, c - 3)], "brz", 2), L(a, [(11, c + 3), (22, c + 3)], "brz", 3)
    P(a, [(39, c - 6), (43, c - 7), (47, c - 3), (47, c + 3), (43, c + 7), (39, c + 6), (43, c + 3), (41, c), (43, c - 3)], "haft", 1)
    L(a, [(39, c - 6), (43, c - 7), (47, c - 3)], "haft", 0), L(a, [(47, c + 3), (43, c + 7), (39, c + 6)], "haft", 2)
    for x, y in ((43, -5), (44, 0), (43, 5)):
        a.put(x, c + y, "brz", 0), a.put(x + 1, c + y, "brz", 1), a.put(x, c + y + 1, "brz", 2)
    bar(a, 47, 55, c, 2, "haft"), L(a, [(47, c), (55, c)], "haft", 2)
    for x in (49, 53):
        a.put(x, c, "brz", 0)
    P(a, [(55, c - 2), (57, c - 5), (60, c - 4), (62, c - 1), (62, c + 1), (60, c + 4), (57, c + 5), (55, c + 2)], "brz", 1)
    L(a, [(55, c - 2), (57, c - 5), (60, c - 4)], "brz", 0), L(a, [(57, c + 5), (60, c + 4), (62, c + 1)], "brz", 2), L(a, [(58, c - 3), (58, c + 4)], "brz", 2)
    for x, y, t in ((24, 2, 1), (25, 2, 1), (26, 2, 2), (25, 3, 2), (34, -2, 1), (35, -2, 1), (59, 3, 1), (60, 3, 2)):
        a.put(x, c + y, "verd", t)


def sword_steel(a):
    """A knight's arming sword: broad at the hilt and tapering evenly to a sharp point, a deep groove down half of it, a cross that bends toward the
    blade with spread ends, a leather grip with raised bands, a wheel for a pommel."""
    c = 14
    edge(a, c, [(0, 0), (4, 1), (16, 2.6), (30, 3.6), (43, 4.4)], "stl")
    R(a, [20, c - 1, 42, c + 1], "stl", 2), L(a, [(20, c - 1), (42, c - 1)], "stl", 3), L(a, [(21, c + 1), (42, c + 1)], "stl", 0)
    for s in (-1, 1):
        P(a, [(43, c + s), (43, c + 6 * s), (41, c + 11 * s), (40, c + 12 * s), (43, c + 13 * s), (45, c + 12 * s), (46, c + 6 * s), (46, c + s)], "stl", 1)
        L(a, [(43, c), (43, c + 6 * s), (41, c + 11 * s)], "stl", 0), L(a, [(46, c), (46, c + 6 * s), (45, c + 12 * s)], "stl", 2)
    bar(a, 42, 47, c, 2, "stl"), a.put(42, c - 2, "stl", 3), a.put(42, c + 2, "stl", 3)
    bar(a, 47, 55, c, 2, "leather")
    for x in (48, 51, 54):
        L(a, [(x, c - 2), (x, c + 2)], "leather", 3), a.put(x + 1, c - 2, "leather", 0)
    ball(a, 59, c, 4, "stl")
    xx, yy = grid(a)
    a.fill(np.hypot(xx - 59, yy - c) < 2.4, "stl", 2), L(a, [(59, c - 1), (59, c + 1)], "stl", 0), L(a, [(58, c), (60, c)], "stl", 0)


def sword_gold(a):
    """A king's sword: a gold blade with cut diamonds and small rubies down its groove, a great ruby in a pointed star for a heart, arms that droop toward the blade
    and end in small rubies, a grip twisted of red and gold, three gold balls and a ruby for a pommel."""
    c = 14
    edge(a, c, [(0, 0), (3, 1), (9, 3), (14, 3), (40, 3.4)], "gld", ridge=False)
    L(a, [(8, c), (36, c)], "gld", 3), L(a, [(8, c + 1), (36, c + 1)], "gld", 1)
    for x in (13, 20, 27, 34):                                                           # cut diamonds along the groove
        P(a, [(x - 2, c), (x, c - 2), (x + 2, c), (x, c + 2)], "gld", 3), L(a, [(x - 1, c), (x + 1, c)], "gld", 0), a.put(x, c, "ruby", 1)
    for s in (-1, 1):
        P(a, [(42, c + 2 * s), (41, c + 7 * s), (37, c + 10 * s), (36, c + 12 * s), (40, c + 12 * s), (45, c + 9 * s), (47, c + 4 * s), (47, c + 2 * s)], "gld", 1)
        L(a, [(42, c + 3 * s), (41, c + 7 * s), (37, c + 10 * s)], "gld", 0), L(a, [(47, c + 4 * s), (45, c + 9 * s), (40, c + 12 * s)], "gld", 2 if s > 0 else 1)
        L(a, [(44, c + 5 * s), (42, c + 9 * s)], "gld", 2)
        ball(a, 37, c + 12 * s, 1.5, "ruby"), a.put(36, c + 12 * s - 1, "ruby", 0)
    star = [(36, c), (40, c - 2), (41, c - 5), (44, c - 3), (48, c - 4), (48, c), (48, c + 4), (44, c + 3), (41, c + 5), (40, c + 2)]
    P(a, star, "gld", 1), L(a, star[:5], "gld", 0), L(a, star[6:], "gld", 2)
    ball(a, 44, c, 2.5, "ruby"), a.put(43, c - 1, "ruby", 0), a.put(43, c - 2, "ruby", 0)
    cord(a, 48, 55, c, 2, "ruby", "gld")
    bar(a, 55, 57, c, 3, "gld")
    for y in (-3, 3):
        ball(a, 59, c + y, 1.7, "gld")
    ball(a, 61, c, 1.7, "gld"), R(a, [57, c - 1, 59, c + 1], "gld", 1), ball(a, 58, c, 1, "ruby"), a.put(58, c - 1, "ruby", 0)


def sword_gem(a):
    """Cut from one crystal: long bevels, a flat middle, slanted cuts that break the light, stepped out twice toward its foot; silver horns hold it,
    a dark blue stone between them, a cut stone for a pommel."""
    c = 14
    crystal(a, c, 0, [(0, 0), (9, 4), (19, 3), (20, 5), (30, 4), (31, 6), (41, 5)], (9, 20, 31), 41)
    for s in (-1, 1):
        P(a, [(41, c + 2 * s), (41, c + 7 * s), (38, c + 10 * s), (32, c + 11 * s), (36, c + 12 * s), (41, c + 12 * s), (45, c + 8 * s), (46, c + 2 * s)], "stl", 1)
        L(a, [(41, c + 7 * s), (38, c + 10 * s), (32, c + 11 * s)], "stl", 0), L(a, [(41, c + 12 * s), (45, c + 8 * s), (46, c + 2 * s)], "stl", 2), L(a, [(43, c + 4 * s), (42, c + 9 * s)], "stl", 2 if s < 0 else 3)
    bar(a, 41, 47, c, 3, "stl"), ball(a, 44, c, 2, "indigo"), a.put(43, c - 1, "indigo", 0)
    cord(a, 48, 55, c, 2, "indigo")
    bar(a, 55, 56, c, 3, "stl")
    P(a, [(57, c - 3), (60, c - 4), (63, c), (60, c + 4), (57, c + 3)], "crystal", 1), P(a, [(57, c - 3), (60, c - 4), (63, c), (59, c)], "crystal", 0), L(a, [(57, c + 3), (60, c + 4), (63, c)], "crystal", 3), P(a, [(58, c + 1), (62, c + 1), (60, c + 3), (58, c + 3)], "crystal", 2)


def dagger_wood(a):
    """Whittled: a short stub with the knife's flat cuts still on it, a stick tied across, the bark left on the handle."""
    c = 11
    edge(a, c, [(2, 1.6), (4, 3), (24, 3)], "train", ridge=False)
    for p in ([(6, -3), (8, 0), (7, 3)], [(13, -3), (15, 0), (13, 3)], [(20, -3), (21, 0), (20, 3)]):
        L(a, [(x, c + y) for x, y in p], "train", 2)
    L(a, [(8, c), (14, c)], "train", 0), L(a, [(15, c), (20, c)], "train", 0)
    R(a, [24, c - 6, 27, c + 6], "haft", 1), L(a, [(24, c - 6), (24, c + 6)], "haft", 0), L(a, [(27, c - 6), (27, c + 6)], "haft", 2)
    for y in (-6, 6):
        L(a, [(24, c + y), (27, c + y)], "train", 1)
    for s in (-1, 1):
        L(a, [(23, c - 3 * s), (28, c + 2 * s)], "sinew", 1 if s > 0 else 0), L(a, [(23, c - 3 * s + 1), (28, c + 2 * s + 1)], "sinew", 2)
    bar(a, 29, 38, c, 2, "haft"), L(a, [(31, c), (34, c)], "haft", 3), L(a, [(35, c - 1), (37, c - 1)], "haft", 2), a.put(33, c + 1, "haft", 3)
    R(a, [38, c - 2, 40, c + 2], "train", 1), L(a, [(38, c - 2), (40, c - 2)], "train", 0), L(a, [(39, c - 1), (39, c + 1)], "train", 2)


def dagger_bronze(a):
    """Bronze age: a broad triangle with a rib down its middle and its edges hollowed, held in a round-shouldered wooden hilt by a row of bronze rivets;
    a waisted grip with a bronze end."""
    c = 11
    edge(a, c, [(0, 0), (3, 1), (9, 2), (15, 3), (21, 4), (27, 5)], "brz")
    L(a, [(3, c + 1), (26, c + 1)], "brz", 3), L(a, [(3, c), (26, c)], "brz", 0)
    P(a, [(21, c - 6), (26, c - 7), (30, c - 4), (30, c + 4), (26, c + 7), (21, c + 6), (25, c + 3), (26, c), (25, c - 3)], "haft", 1)
    L(a, [(21, c - 6), (26, c - 7), (30, c - 4)], "haft", 0), L(a, [(30, c + 4), (26, c + 7), (21, c + 6)], "haft", 2), L(a, [(25, c - 3), (26, c), (25, c + 3)], "haft", 3)
    for x, y in ((25, -5), (28, 0), (25, 5)):
        a.put(x, c + y, "brz", 0), a.put(x + 1, c + y, "brz", 1), a.put(x, c + y + 1, "brz", 2), a.put(x + 1, c + y + 1, "brz", 2)
    edge(a, c, [(30, 2), (36, 2), (39, 3), (40, 3)], "haft", ridge=False), L(a, [(31, c), (37, c)], "haft", 2)
    R(a, [40, c - 4, 42, c + 4], "brz", 1), L(a, [(40, c - 4), (42, c - 4)], "brz", 0), L(a, [(40, c - 4), (40, c + 3)], "brz", 0), L(a, [(40, c + 4), (42, c + 4), (42, c - 2)], "brz", 2)
    for x, y, t in ((16, 2, 1), (17, 2, 1), (18, 3, 2), (17, 3, 1), (22, -3, 1), (41, 2, 1), (41, 3, 2)):
        a.put(x, c + y, "verd", t)


def dagger_steel(a):
    """A rondel dagger: a stiff narrow spike of a blade between two round plates seen from the side, a plain dark wood grip."""
    c = 11
    edge(a, c, [(0, 0), (5, 1), (26, 3)], "stl")
    L(a, [(5, c), (25, c)], "stl", 3), L(a, [(5, c - 1), (25, c - 1)], "stl", 0)
    for x, h in ((26, 6), (40, 5)):
        R(a, [x, c - h, x + 2, c + h], "stl", 1), L(a, [(x, c - h), (x, c + h)], "stl", 0), L(a, [(x + 2, c - h), (x + 2, c + h)], "stl", 2)
        L(a, [(x, c - h), (x + 2, c - h)], "stl", 0), L(a, [(x, c + h), (x + 2, c + h)], "stl", 2), L(a, [(x + 1, c + 1), (x + 1, c + h - 1)], "stl", 2)
    bar(a, 29, 39, c, 2, "haft"), L(a, [(30, c), (34, c)], "haft", 2), L(a, [(35, c - 1), (38, c - 1)], "haft", 2)
    for x in (29, 39):
        L(a, [(x, c - 2), (x, c + 2)], "stl", 2), a.put(x, c - 2, "stl", 1)


def dagger_gold(a):
    """A sultan's dagger: a broad gold blade that bends like a claw, a deep line along its bend, a collar of two scrolls round its foot, a red grip with
    gold bands, its end bent down and set with a ruby."""
    c = 11
    xx, yy = grid(a)
    back, belly = curve([(26, c - 4), (17, c - 5), (7, c - 1), (0, c + 8)], 12), curve([(0, c + 8), (9, c + 5), (17, c + 5), (26, c + 4)], 12)
    got = a.mask("poly", [(round(x), round(y)) for x, y in back + belly])
    a.fill(got, "gld", 1)
    mid = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - 0.5) for p, q in zip(back, belly[::-1])]
    line = np.interp(np.arange(a.w), [p[0] for p in mid[::-1]], [p[1] for p in mid[::-1]])
    a.fill(got & (yy > line[xx]), "gld", 2)
    a.fill(got & ~np.roll(got, 1, 0), "gld", 0), a.fill(got & ~np.roll(got, -1, 0) & (xx > 5), "gld", 1)
    L(a, [(round(x), round(y)) for x, y in mid[:-3]], "gld", 3)
    for s in (-1, 1):
        P(a, [(25, c + s), (24, c + 5 * s), (21, c + 7 * s), (22, c + 8 * s), (27, c + 8 * s), (30, c + 5 * s), (30, c + s)], "gld", 1)
        L(a, [(21, c + 7 * s), (24, c + 5 * s), (25, c + s)], "gld", 0), L(a, [(30, c + 3 * s), (30, c + 5 * s), (27, c + 8 * s)], "gld", 2 if s > 0 else 1), a.put(27, c + 5 * s, "gld", 3)
    R(a, [25, c - 2, 30, c + 2], "gld", 1), ball(a, 27, c, 1.7, "ruby"), a.put(26, c - 1, "ruby", 0)
    bar(a, 31, 39, c, 2, "ruby")
    for x in (31, 35, 39):
        L(a, [(x, c - 2), (x, c + 2)], "gld", 1), a.put(x, c - 2, "gld", 0), a.put(x, c + 2, "gld", 2)
    P(a, [(40, c - 3), (43, c - 2), (44, c + 1), (43, c + 5), (41, c + 5), (40, c + 3)], "gld", 1), L(a, [(40, c - 3), (43, c - 2)], "gld", 0), L(a, [(44, c + 1), (43, c + 5), (41, c + 5)], "gld", 2)
    a.put(42, c, "ruby", 0), a.put(42, c + 1, "ruby", 1), a.put(41, c + 1, "ruby", 1), a.put(42, c + 2, "ruby", 2)


def dagger_gem(a):
    """One crystal point, broad and short, in three silver claws; a dark blue grip, a small cut stone at its end."""
    c = 11
    crystal(a, c, 0, [(0, 0), (11, 5), (17, 4), (18, 5), (25, 4)], (11, 18), 25)
    for s in (-1, 1):
        P(a, [(25, c + 2 * s), (24, c + 4 * s), (20, c + 6 * s), (20, c + 7 * s), (26, c + 8 * s), (29, c + 5 * s), (29, c + 2 * s)], "stl", 1), L(a, [(24, c + 4 * s), (20, c + 6 * s)], "stl", 0), L(a, [(22, c + 7 * s), (26, c + 8 * s), (29, c + 5 * s)], "stl", 0 if s < 0 else 2)
    P(a, [(20, c), (25, c - 2), (25, c + 2)], "stl", 1), L(a, [(20, c), (25, c - 2)], "stl", 0)
    bar(a, 25, 29, c, 3, "stl"), ball(a, 27, c, 1.5, "indigo"), a.put(26, c - 1, "indigo", 0)
    cord(a, 30, 38, c, 2, "indigo")
    bar(a, 38, 39, c, 3, "stl")
    P(a, [(40, c - 2), (42, c - 2), (44, c), (42, c + 2), (40, c + 2)], "crystal", 1), L(a, [(40, c - 2), (42, c - 2), (44, c)], "crystal", 0), L(a, [(40, c + 2), (42, c + 2)], "crystal", 3)


NEW = {"w_wood_dagger": (dagger_wood, (43, 23), (33, 11)), "w_bronze_dagger": (dagger_bronze, (45, 23), (34, 11)), "w_steel_dagger": (dagger_steel, (46, 23), (34, 11)),
       "w_gold_dagger": (dagger_gold, (46, 23), (35, 11)), "w_gem_dagger": (dagger_gem, (46, 23), (34, 11)),
       "w_wood_sword": (sword_wood, (64, 29), (51, 14)), "w_bronze_sword": (sword_bronze, (65, 29), (51, 14)), "w_steel_sword": (sword_steel, (65, 29), (51, 14)),
       "w_gold_sword": (sword_gold, (65, 29), (51, 14)), "w_gem_sword": (sword_gem, (65, 29), (51, 14))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
