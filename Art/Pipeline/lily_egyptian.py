"""Five Egyptian weapons drawn again after pictures (2027-01-01): both sickle swords with a straight shank, a hard step at the shoulder, one broad even bow
with lines along it and a barbed tip; the two-eyed axe with a deep plate; the star-iron dagger with a grained gold grip; the lotus spear. Names, lines and
fist points as in lily_arsenals4. In the game since the same day (`lily_finds`)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_arsenals4 import GLYPHS
from lily_band import grid
from lily_finds import L, P, R
from lily_plainblades import bar

BZ, ED, GO, LA, TU, CA, LI, WO, IR, EB = "eg_bronze", "eg_edge", "eg_gold", "eg_lapis", "eg_turq", "eg_carn", "eg_linen", "eg_hide", "eg_star", "eg_ebony"


def smooth(pts, n=14):
    """A soft curve through the points."""
    p = [np.array(q, float) for q in pts]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(p[-2])]


def away(a, line):
    """How far every pixel is from a line of points."""
    xx, yy = grid(a)
    best = np.full(xx.shape, 1e9)
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        best = np.minimum(best, np.hypot(xx - x0 - t * dx, yy - y0 - t * dy))
    return best


def bow(a, keen, back, blunt, lines=(3.0,), stop=None):
    """A bronze blade between its edge (keen: shoulder to tip) and its back (barb to shoulder), closed at the hilt by blunt; grooves run along the back."""
    m = a.mask("poly", keen + back + blunt)
    e, b = away(a, keen), away(a, back)
    shank = away(a, blunt)
    a.fill(m, BZ, 1), a.fill(m & (b > e), BZ, 2)
    for d in lines:
        a.fill(m & (abs(b - d) < 0.5) & (e > 3.2), BZ, 2 if d > 4 else 3), a.fill(m & (abs(b - d - 1) < 0.5) & (e > 3.2), BZ, 0)
    a.fill(m & (b < 1.0), BZ, 0)
    a.fill(m & (e < 2.3), ED, 1), a.fill(m & (e < 1.15), ED, 0)
    return m, e, b, shank


def grip(a, x0, x1, c, half=2, mat=WO):
    """Two cheeks of wood on a flat tang, gold rivets through them."""
    bar(a, x0, x1, c, half, mat)
    L(a, [(x0, c), (x1, c)], mat, 1)
    for x in range(x0 + 3, x1 - 1, 6):
        R(a, [x, c - 1, x + 1, c], GO, 0), a.put(x + 1, c, GO, 2)


def horn(a, x, c, r=4):
    """The end of a grip flaring out wide, capped with gold."""
    P(a, [(x - 4, c - 2), (x, c - r), (x, c + r), (x - 4, c + 2)], WO, 1), L(a, [(x - 4, c - 2), (x, c - r)], WO, 0), L(a, [(x - 4, c + 2), (x, c + r)], WO, 2)
    R(a, [x + 1, c - r, x + 3, c + r], GO, 1), L(a, [(x + 1, c - r), (x + 1, c + r)], GO, 0), L(a, [(x + 3, c - r + 1), (x + 3, c + r)], GO, 2), a.put(x + 3, c - r, "", 0)


def collar(a, x0, x1, c, h, stone=None):
    bar(a, x0, x1, c, h, GO)
    if stone:
        for d in range(-h + 2, h - 1, 2):
            a.put((x0 + x1) // 2, c + d, stone, 0 if d < 0 else 1)


def step(a, x0, y0, x1, y1):
    """The hard ridge across the shoulder, where the shank ends and the bow begins."""
    L(a, [(x0, y0), (x1, y1)], BZ, 3), L(a, [(x0 - 1, y0), (x1 - 1, y1)], BZ, 0)


def e_sword(a):
    """The sickle sword."""
    c = 16
    keen = [(56, c + 3), (46, c + 3), (44, c + 9)] + smooth([(44, c + 9), (35, 28.6), (26, 30.3), (20, 30.3), (11, 27), (4, 18), (1, 4)])
    back = [(1, 4), (16, 7), (11.5, 11)] + smooth([(11.5, 11), (14, 17), (22, 20.4), (31, 18), (38, c - 3.6), (43, c - 5)]) + [(46, c - 3), (56, c - 3)]
    bow(a, keen, back[1:], [(56, c - 3), (56, c + 3)], (2.4,))
    L(a, [(2, 5), (15, 7)], BZ, 0), step(a, 45, c - 3, 43, c + 7)
    for x in (47, 51):
        R(a, [x, c, x + 1, c + 1], TU, 1), a.put(x, c, TU, 0)
    collar(a, 56, 58, c, 4, CA), grip(a, 59, 72, c), horn(a, 76, c)


def write(a, where, order, mat=LA, tone=2):
    for (x, y), k in zip(where, order):
        for dy, row in enumerate(GLYPHS[k].split("|")):
            for dx, ch in enumerate(row):
                if ch == "#":
                    a.put(x + dx - 2, y + dy - 2, mat, tone)


def e_long(a):
    """The long sickle sword: the same, drawn out, with a story written all the way down it."""
    c = 17
    keen = [(81, c + 4), (65, c + 4), (63, c + 8)] + smooth([(63, c + 8), (53, 28.6), (42, 31.2), (31, 31.2), (17, 27.4), (6, 18), (1, 3)])
    back = [(1, 3), (19, 7), (13, 11.5)] + smooth([(13, 11.5), (18, 17.6), (29, 20.4), (38, 20.4), (47, 17.4), (55, c - 4), (61, c - 6)]) + [(65, c - 4), (81, c - 4)]
    bow(a, keen, back[1:], [(81, c - 4), (81, c + 4)], ())
    L(a, [(2, 4), (18, 7)], BZ, 0), step(a, 64, c - 5, 62, c + 7)
    write(a, [(77, c), (70, c), (57, c + 1), (49, 22), (41, 25), (33, 26), (25, 25), (17, 21), (10, 14)], (3, 1, 3, 5, 0, 4, 1, 5, 3))
    collar(a, 81, 84, c, 6, CA)
    grip(a, 85, 96, c), collar(a, 97, 98, c, 3), grip(a, 99, 108, c), horn(a, 112, c, 5)


def lash(a, x0, x1, y0, y1):
    """Cord wound round and round, every turn with its own light."""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            k = (x - x0) % 3
            a.put(x, y, LI, 3 if k == 2 and y > y0 else 0 if k == 0 and y < (y0 + y1) / 2 else 1 if y < y1 - 1 else 2)


def e_axe(a):
    """The two-eyed axe: a deep crescent plate with two round windows against the haft, tied on in three places."""
    c, x = 23, 24
    rim = smooth([(1, c + 1), (4, 33), (12, 41), (x - 4, 44.3), (x + 4, 44.3), (36, 41), (44, 33), (47, c + 1)])
    m = a.mask("poly", rim)
    e = away(a, rim)
    xx, yy = grid(a)
    a.fill(m, BZ, 1), a.fill(m & (xx + yy > x + 42), BZ, 2), a.fill(m & (abs(e - 5) < 0.5), BZ, 2), a.fill(m & (abs(e - 6) < 0.5), BZ, 0)
    a.fill(m & (e < 3.2), ED, 2), a.fill(m & (e < 2.2), ED, 1), a.fill(m & (e < 1.2), ED, 0)
    for s in (-1, 1):
        d = np.hypot((xx - x - 9.7 * s) / 6.0, (yy - c - 4) / 6.6)
        a.fill((d < 1.28) & m, BZ, 0 if s < 0 else 1), a.fill((d < 1.28) & m & (xx + yy > x + 9.7 * s + c + 9), BZ, 0)
        a.mat[d < 1.05] = ""
    R(a, [x - 2, c + 6, x + 2, c + 12], BZ, 1)
    for q in (x,):                                                                          # a wedjat's tear: one stone between the eyes
        P(a, [(q, c + 7), (q + 2, c + 10), (q, c + 14), (q - 2, c + 10)], LA, 1), L(a, [(q, c + 7), (q - 2, c + 10)], LA, 0), L(a, [(q + 2, c + 10), (q, c + 14)], LA, 2)
    bar(a, 1, 64, c, 2, WO)
    for q in (9, 17, 31, 39):
        a.put(q, c, WO, 2), a.put(q + 1, c, WO, 2)
    lash(a, 2, 6, c - 3, c + 4), lash(a, x - 4, x + 3, c - 3, c + 5), lash(a, 42, 46, c - 3, c + 4)
    lash(a, 50, 63, c - 2, c + 2), bar(a, 64, 67, c, 3, GO)


def e_dagger(a):
    """The star-iron dagger: leaf of sky iron with a ridge, gold palm leaves over its root, a grip of grained gold between rings of stone, a flat cap."""
    c = 7
    for x in range(1, 35):
        h = min(4.2, 0.2 + (x - 1) * 0.28) if x < 22 else 4.2 if x < 30 else 4.6
        h = int(round(h))
        for d in range(-h, h + 1):
            a.put(x, c + d, IR, 1 if d < 0 else 2)
        a.put(x, c, IR, 0)
        a.put(x, c - h, ED if x > 3 else IR, 1 if x > 3 else 0), a.put(x, c + h, "ar_edge", 0)
    for x, d in ((15, -1), (20, 2), (25, -2), (29, 2)):
        a.put(x, c + d, "ar_edge", 0)
    P(a, [(26, c), (31, c - 4), (34, c - 6), (37, c - 6), (37, c + 6), (34, c + 6), (31, c + 4)], GO, 1)
    L(a, [(26, c), (31, c - 4), (34, c - 6), (37, c - 6)], GO, 0), L(a, [(31, c + 4), (34, c + 6), (37, c + 6)], GO, 2)
    P(a, [(30, c), (33, c - 2), (35, c), (33, c + 2)], LA, 1), L(a, [(30, c), (33, c - 2)], LA, 0)
    for x in range(38, 50):
        for d in range(-2, 3):
            a.put(x, c + d, GO, 2 if (x + d) % 2 else 0 if d < 1 else 1)
    for x, mt in ((38, LA), (43, CA), (48, LA)):
        R(a, [x, c - 2, x + 1, c + 2], mt, 1), L(a, [(x, c - 2), (x + 1, c - 2)], mt, 0), L(a, [(x, c + 2), (x + 1, c + 2)], mt, 2)
    P(a, [(50, c - 2), (54, c - 5), (57, c - 5), (57, c + 5), (54, c + 5), (50, c + 2)], GO, 1), P(a, [(51, c + 1), (57, c + 1), (57, c + 5), (54, c + 5)], GO, 2)
    L(a, [(50, c - 2), (54, c - 5), (57, c - 5)], GO, 0), R(a, [54, c - 2, 55, c + 2], TU, 1), L(a, [(54, c - 2), (55, c - 2)], TU, 0), L(a, [(54, c + 2), (55, c + 2)], TU, 2)


def e_spear(a):
    """The lotus spear: a long ribbed leaf of bronze coming out of an open blue flower, three gold beads for its stalk."""
    c = 15
    half = [(1, 0), (8, 1.6), (16, 3.6), (24, 5.4), (29, 5.6), (34, 4.2), (40, 2)]
    top, low = smooth([(x, c - h) for x, h in half]), smooth([(x, c + h) for x, h in half])
    m = a.mask("poly", top + low[::-1])
    t, l = away(a, top), away(a, low)
    xx, yy = grid(a)
    a.fill(m, BZ, 1), a.fill(m & (yy > c), BZ, 2)
    a.fill(m & (t < 1.1), ED, 1), a.fill(m & (l < 1.1), ED, 0)
    L(a, [(5, c), (40, c)], BZ, 0), L(a, [(12, c + 1), (40, c + 1)], BZ, 3)
    for s in (-1, 1):                                                                       # the flower: outer leaves, then petals
        for (x0, y0), (x1, y1), w, mat, tone in (((48, 2), (37, 11), 2.6, TU, 1), ((47, 1), (33, 8), 2.6, LA, 1), ((46, 1), (35, 4), 2.0, LA, 0)):
            P(a, [(x0, c + s * (y0 - 1)), (x1 + 4, c + s * (y1 - w)), (x1, c + s * y1), (x1 + 5, c + s * (y1 + 0.6)), (x0 + 1, c + s * (y0 + w))], mat, tone if s < 0 else min(2, tone + 1))
            L(a, [(x0, c + s * (y0 + w - 1)), (x1 + 4, c + s * y1), (x1, c + s * y1)], mat, 0 if s < 0 else 1)
    bar(a, 46, 49, c, 3, GO), L(a, [(47, c - 2), (47, c + 2)], CA, 1)
    bar(a, 50, 70, c, 1, WO)
    for x in (53, 60, 67):
        d = np.hypot(xx - x, yy - c)
        a.fill(d < 3.3, GO, 1), a.fill((d < 3.3) & (xx - x + yy - c > 1.5), GO, 2), a.put(x - 1, c - 1, GO, 0), a.put(x, c - 2, GO, 0), a.put(x - 1, c - 2, GO, 0)
    bar(a, 71, 118, c, 1, WO), bar(a, 73, 74, c, 3, GO)
    for k, x in enumerate(range(75, 90)):                                                     # where she holds it: bands of cloth in the colours of the flower
        mt = (LA, LI, TU, LI)[(k // 2) % 4]
        for d in range(-2, 3):
            a.put(x, c + d, mt, 0 if d == -2 else 2 if d == 2 else 1)
    bar(a, 90, 91, c, 3, GO), bar(a, 104, 105, c, 2, GO), bar(a, 117, 118, c, 2, GO)
    P(a, [(119, c - 2), (123, c - 1), (126, c), (123, c + 1), (119, c + 2)], GO, 1), L(a, [(119, c - 2), (123, c - 1), (126, c)], GO, 0)


NEW = {"w_egyptian_sword": (e_sword, (83, 33), (65, 16)), "w_egyptian_longsword": (e_long, (120, 35), (92, 17)), "w_egyptian_axe": (e_axe, (70, 47), (56, 23)),
       "w_egyptian_dagger": (e_dagger, (59, 15), (44, 7)), "w_egyptian_spear": (e_spear, (128, 31), (81, 15))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, fist = NEW[id_]
    return (id_, label, fn, size, fist, tilt)
