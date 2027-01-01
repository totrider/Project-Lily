"""The other eight Egyptian weapons drawn again (2027-01-01) to stand beside lily_egyptian: clean outlines, grips five pixels thick, every sign big enough
to read. Names, lines, canvases and fist points as in lily_arsenals4. Drawing only so far."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_arsenals4 import GLYPHS
from lily_band import grid
from lily_basic_magic import edge
from lily_egyptian import BZ, CA, EB, ED, GO, LA, LI, TU, WO, away, collar, smooth
from lily_finds import L, P, R
from lily_plainblades import bar

SN = "eg_stone"


def bands(a, x0, x1, c, half=2, order=(LA, GO, TU, GO, CA, GO), wide=3):
    """Rings of coloured stone, a thin gold one between each."""
    x, k = x0, 0
    while x <= x1:
        w = 1 if order[k % len(order)] == GO else wide
        bar(a, x, min(x1, x + w - 1), c, half, order[k % len(order)])
        x, k = x + w, k + 1


def wound(a, x0, x1, c, half=2, mat=WO):
    """Leather wound slantwise, each turn lit."""
    for x in range(x0, x1 + 1):
        for d in range(-half, half + 1):
            k = (x + d) % 4
            a.put(x, c + d, mat, 3 if k == 0 and d > -half else min(2, (0 if k == 1 else 1) + (d > 0)))


def gem(a, x, y, mat, r=2):
    xx, yy = grid(a)
    d = np.hypot(xx - x, yy - y)
    a.fill(d <= r + 0.3, mat, 1), a.fill((d <= r + 0.3) & (xx - x + yy - y >= r), mat, 2), a.put(x - 1, y - 1, mat, 0), a.put(x, y - 1, mat, 0)


def m_mace(a):
    """The king's mace: a smooth pear of white stone, a wide-awake eye painted on it, held by gold wire on a striped handle."""
    c = 12
    top = smooth([(1, c), (3, c - 6.6), (8, c - 10.3), (13, c - 10.3), (19, c - 7.4), (24, c - 4), (29, c - 2.4)])
    m = a.mask("poly", top + [(x, 2 * c - y) for x, y in top[::-1]])
    xx, yy = grid(a)
    a.fill(m, LI, 1), a.fill(m & (np.hypot(xx - 7, yy - c + 5) < 4.5), LI, 0), a.fill(m & (np.hypot((xx - 11) * 0.8, yy - c + 3) > 11), LI, 2)
    a.fill(m & (yy - c > 9.5 - (xx - 10) ** 2 * 0.02), LI, 2)
    for d in (0, 1):
        L(a, [(4, c - 4 - d), (9, c - 7 - d), (14, c - 7 - d), (20, c - 4 - d)], LA, 1 if d else 2)                  # the brow
    P(a, [(3, c + 1), (8, c - 3), (14, c - 3), (22, c), (14, c + 3), (8, c + 3)], LI, 0)
    L(a, [(3, c + 1), (8, c - 3), (14, c - 3), (22, c)], LA, 2), L(a, [(3, c + 1), (8, c + 3), (14, c + 3), (22, c)], LA, 2)
    R(a, [9, c - 2, 13, c + 2], TU, 1), R(a, [10, c - 1, 12, c + 1], EB, 3), a.put(10, c - 1, LI, 0), L(a, [(9, c - 2), (13, c - 2)], TU, 0)
    L(a, [(10, c + 4), (10, c + 7)], LA, 2), L(a, [(9, c + 4), (9, c + 7)], LA, 1), L(a, [(14, c + 4), (16, c + 6), (19, c + 6)], LA, 2), a.put(19, c + 5, LA, 2)
    for x in (27, 29, 31):
        bar(a, x, x, c, 3, GO), a.put(x, c + 3, GO, 3) if x < 31 else None
    for x in (28, 30):
        bar(a, x, x, c, 2, WO)
    bar(a, 32, 60, c, 2, WO), bands(a, 34, 40, c), wound(a, 43, 58, c), collar(a, 41, 42, c, 3), collar(a, 59, 63, c, 3)
    R(a, [60, c - 1, 62, c + 1], LA, 1), a.put(60, c - 1, LA, 0)


def m_wand(a):
    """The key of life: an even golden loop with a light in it, two arms that widen to their ends, a stem set with stones."""
    c = 12
    loop = [(23, c - 1)] + smooth([(21, c - 3), (14, c - 8), (7, c - 7.6), (3, c)])
    loop += [(x, 2 * c - y) for x, y in loop[::-1]]
    xx, yy = grid(a)
    d, out = away(a, loop), a.mask("poly", loop)
    m = d < 2.3
    lit = (xx - 11) + (yy - c) * 1.6 < 0
    a.fill(m, GO, 1), a.fill(m & ~out & (d > 1.2) & lit, GO, 0), a.fill(m & ~out & (d > 1.2) & ~lit, GO, 2), a.fill(m & out & (d > 1.2) & ~lit, GO, 0), a.fill(m & out & (d > 1.2) & lit, GO, 2)
    P(a, [(6, c), (10, c - 4), (15, c), (10, c + 4)], TU, 1), P(a, [(6, c), (10, c - 4), (10, c)], TU, 0), P(a, [(11, c + 1), (15, c), (10, c + 4)], TU, 2), R(a, [9, c - 1, 10, c], LI, 0)
    for s in (-1, 1):
        P(a, [(22, c + 2 * s), (20, c + 11 * s), (28, c + 11 * s), (26, c + 2 * s)], GO, 1)
        L(a, [(22, c + 2 * s), (20, c + 11 * s)], GO, 0), L(a, [(26, c + 2 * s), (28, c + 11 * s)], GO, 2)
        R(a, [20, min(c + 9 * s, c + 10 * s), 28, max(c + 9 * s, c + 10 * s)], LA, 1), L(a, [(20, c + 11 * s), (28, c + 11 * s)], GO, 0 if s < 0 else 2), a.put(20, c + 9 * s, LA, 0), a.put(21, c + 9 * s, LA, 0)
        L(a, [(24, c + 4 * s), (24, c + 7 * s)], GO, 3)
    R(a, [22, c - 2, 27, c + 2], GO, 1), gem(a, 24, c, CA)
    bar(a, 28, 41, c, 2, GO), bands(a, 29, 41, c, order=(GO, LA, GO, TU), wide=3)
    P(a, [(42, c - 2), (45, c - 4), (47, c - 4), (47, c + 4), (45, c + 4), (42, c + 2)], GO, 1), L(a, [(42, c - 2), (45, c - 4), (47, c - 4)], GO, 0), L(a, [(42, c + 2), (45, c + 4), (47, c + 4)], GO, 2)


def scarab(a, m, cx, k, top):
    """What is painted on the shield: spotted hide, and a beetle with its wings up that lifts the sun. cx = its middle, k = how much of its width we see."""
    xx, yy = grid(a)
    dx, s = abs(xx - cx) / k, np.sign(xx - cx)
    cy = top + 32
    a.fill(m, LI, 1)
    for x, y, rx, ry in ((-13, 9, 7, 5), (14, 12, 6, 6), (-12, 48, 8, 6), (12, 52, 9, 5)):                            # the cow this was
        r = np.hypot(((xx - cx) / k - x) / rx, (yy - top - y) / ry) + 0.13 * np.sin(3 * np.arctan2(yy - top - y, (xx - cx) / k - x) + x)
        a.fill(m & (r < 1), WO, 1), a.fill(m & (r < 1) & (r > 0.78) & (yy > top + y), WO, 2)
    u, v = dx - 3, cy - 2 - yy                                                                    # a wing: from the shoulder out and up
    ang, far = np.degrees(np.arctan2(v, u + 1e-6)), np.hypot(u, v)
    reach = 11.5 + np.clip(ang + 20, 0, 90) * 0.15
    wing = m & (dx > 2) & (ang > -24) & (ang < 62) & (far < reach)
    dark = np.floor((ang + 24) / 12).astype(int) % 2 == 1
    for lo, hi, mt in ((0, 4, GO), (4, 8.2, TU), (8.2, 9.2, GO), (9.2, 30, LA)):
        b = wing & (far >= lo) & (far < hi)
        a.fill(b, mt, 1), a.fill(b & dark & (mt in (TU, LA)), mt, 2)
    a.fill(wing & (far > reach - 1.4), CA, 1), a.fill(wing & (ang > 62 - 75 / np.maximum(far, 1)), GO, 0)
    for s in (-1, 1):                                                                             # legs: two lift the sun, two stand
        q = lambda x, y: (cx + s * x * k, cy + y)
        L(a, [q(2, -9), q(5, -11), q(5, -15)], GO, 1), L(a, [q(4, 7), q(7, 9), q(7, 13)], GO, 1), a.put(round(cx + s * 8 * k), cy + 13, GO, 1)
    body, head = np.hypot(dx / 6.2, (yy - cy - 1.5) / 8.5) <= 1, np.hypot(dx / 4.3, (yy - cy + 8) / 3.4) <= 1
    a.fill(body | head, LA, 1), a.fill((body | head) & (xx < cx) & (dx > 2.5) & (dx < 4.6) & (yy < cy + 5), LA, 0), a.fill((body | head) & (xx > cx) & (dx > 3.6), LA, 2)
    a.fill(body & (abs(yy - cy + 4) < 0.6), GO, 1), a.fill(body & (xx == cx) & (yy > cy - 4), GO, 1)
    sun = np.hypot(dx, yy - cy + 19)
    a.fill(sun < 5.7, GO, 1), a.fill((sun < 5.7) & (yy < cy - 20), GO, 0), a.fill(sun < 4.3, CA, 1), a.fill((sun < 4.3) & ((xx - cx) / k + yy - cy + 19 > 3), CA, 2), a.fill((sun < 4.3) & ((xx - cx) / k + yy - cy + 19 < -2.4), CA, 0)


def rim(a, m, n, x1):
    """A gold rim n pixels wide, a blue line inside it. Returns what is left."""
    xx, yy = grid(a)
    cur = m.copy()
    shells = []
    for _ in range(n + 1):
        q = np.pad(cur, 1)
        inner = cur & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
        shells.append(cur & ~inner)
        cur = inner
    for k, sh in enumerate(shells[:-1]):
        a.fill(sh, GO, 1)
    a.fill(shells[0] & ((xx < x1 / 2) | (yy < 8)), GO, 0), a.fill(shells[0] & ((xx > x1 - 2) & (yy > 12) | (yy > a.h - 4)), GO, 2), a.fill(shells[-2] & ((xx > x1 / 2) & (yy > 14)), GO, 0)
    a.fill(shells[-1], LA, 1), a.fill(shells[-1] & (xx > x1 / 2), LA, 2)
    return cur


def m_shield(a):
    m = a.mask("ellipse", [1, 1, 41, 41]) | a.mask("rect", [1, 21, 41, 61])
    scarab(a, rim(a, m, 3, 41), 21, 1.0, 1)
    for x, y in ((3, 58), (39, 58), (3, 24), (39, 24)):
        a.put(x, y, GO, 3)


def held_scarab(a):
    m = a.mask("ellipse", [1, 1, 19, 27]) | a.mask("rect", [1, 14, 19, 59])
    edge(a, m, WO, 3)
    a.fill(m, GO, 1)
    scarab(a, rim(a, m, 2, 19), 10, 0.5, 0)


def m_moon(a):
    """The toothed moon: a broad crescent of bronze, blue studs along its back, a row of even teeth inside it, growing out of a golden fist."""
    c = 32
    xx, yy = grid(a)
    (ox, oy), (ix, iy), R0, r0 = (21, 21), (25.5, 17.5), 19.4, 15.2
    o, i = np.hypot(xx - ox, yy - oy), np.hypot(xx - ix, yy - iy)
    for k in range(5):                                                                    # the teeth
        t = math.radians(112 + k * 25)
        p = lambda r, d: (ix + r * math.cos(t + d), iy + r * math.sin(t + d))
        P(a, [p(16, -0.14), p(10, 0.06), p(16, 0.14)], ED, 1), L(a, [p(15, 0.13), p(10, 0.06)], ED, 0)
    m = (o < R0) & (i > r0) & (xx < 35 + (yy < 12) * 20)
    a.fill(m, BZ, 1), a.fill(m & (o > R0 - 1.2), BZ, 0), a.fill(m & (o > R0 - 1.2) & (yy > 26), BZ, 2), a.fill(m & (abs(o - R0 + 2.4) < 0.5), BZ, 2)
    a.fill(m & (i < r0 + 2.1), ED, 1), a.fill(m & (i < r0 + 1.1), ED, 0)
    for k in range(5):
        t = math.radians(95 + k * 26)
        for q in range(200):                                                              # the middle of the crescent there
            r = 19 - q * 0.05
            if math.hypot(ox + r * math.cos(t) - ix, oy + r * math.sin(t) - iy) - r0 < R0 - r - 1.2:
                break
        x, y = int(ox + (r + .4) * math.cos(t)), int(oy + (r + .4) * math.sin(t))
        if k < 4:
            R(a, [x, y, x + 1, y + 1], LA, 1), a.put(x, y, LA, 0)
    P(a, [(27, c - 4), (29, c - 6), (37, c - 6), (41, c - 3), (41, c + 3), (37, c + 6), (29, c + 6), (27, c + 4)], GO, 1), P(a, [(33, c + 3), (41, c + 1), (41, c + 3), (37, c + 6), (33, c + 6)], GO, 2)
    for y in (-5, -2, 1, 4):
        R(a, [27, c + y, 33, c + y + 1], GO, 1), L(a, [(27, c + y), (32, c + y)], GO, 0), a.put(27, c + y, GO, 1)
    for y in (-3, 0, 3):
        L(a, [(27, c + y), (33, c + y)], GO, 3)
    L(a, [(34, c - 5), (34, c + 5)], GO, 3), P(a, [(31, c - 6), (38, c - 6), (38, c - 4), (31, c - 4)], GO, 1), L(a, [(31, c - 6), (37, c - 6)], GO, 0), L(a, [(31, c - 3), (37, c - 3)], GO, 3)
    bar(a, 41, 43, c, 4, CA), L(a, [(42, c - 4), (42, c + 4)], GO, 1), wound(a, 44, 57, c), collar(a, 58, 61, c, 3)


def m_flail(a):
    """The royal flail: a rod banded blue and gold; an eye of gold under its head holds the strings of beads."""
    c = 8
    bands(a, 9, 30, c, order=(LA, GO), wide=3)
    P(a, [(2, c + 3), (2, c - 2), (4, c - 3), (8, c - 3), (8, c + 3)], GO, 1), L(a, [(2, c + 2), (2, c - 2), (4, c - 3), (8, c - 3)], GO, 0), L(a, [(3, c + 3), (8, c + 3)], GO, 2)
    R(a, [4, c - 1, 6, c + 1], CA, 1), a.put(4, c - 1, CA, 0), a.put(6, c + 1, CA, 2)
    R(a, [2, c + 4, 6, c + 6], GO, 1), L(a, [(6, c + 4), (6, c + 6), (3, c + 6)], GO, 2), a.put(4, c + 5, GO, 3)
    collar(a, 31, 32, c, 3), wound(a, 33, 48, c), collar(a, 49, 53, c, 3), L(a, [(51, c - 2), (51, c + 2)], LA, 1)


def m_staff(a):
    """The beast-headed staff: two tall square ears, a long bent snout, a cross look; the sun on its back, a broad collar, a forked foot."""
    c = 21
    xx, yy = grid(a)
    d = np.hypot(xx - 22, yy - c + 13.5)
    a.fill(d < 6.2, GO, 1), a.fill((d < 6.2) & (xx + yy < c + 5), GO, 0), a.fill((d < 6.2) & (xx + yy > c + 13), GO, 2), a.fill(d < 4.6, CA, 1), a.fill((d < 4.6) & (xx + yy > c + 11), CA, 2), a.fill(np.hypot(xx - 21, yy - c + 15) < 1.6, CA, 0)
    bar(a, 31, 108, c, 1, EB)
    for pts, red in (([(17, c - 6), (4, c - 14), (1, c - 9), (13, c - 2)], [(12, c - 7), (5, c - 11), (4, c - 9), (11, c - 5)]),
                     ([(14, c - 3), (2, c - 5), (1, c + 1), (11, c + 2)], [(10, c - 2), (3, c - 3), (3, c - 1), (9, c)])):                       # the ears: narrow below, square above
        P(a, pts, EB, 1), L(a, pts[:3], EB, 0), L(a, pts[2:], EB, 2), P(a, red, CA, 1), L(a, red[2:], CA, 2)
    head = [(28, c - 5), (23, c - 7), (17, c - 6), (13, c - 3), (10, c + 3), (7, c + 9), (4, c + 14), (3, c + 18), (6, c + 20), (9, c + 18), (12, c + 13), (16, c + 9), (22, c + 6), (28, c + 5)]
    P(a, head, EB, 1), L(a, head[:8], EB, 0), L(a, head[8:], EB, 2), L(a, [(7, c + 11), (5, c + 15)], EB, 0)
    L(a, [(7, c + 17), (11, c + 11), (13, c + 9)], CA, 2), R(a, [4, c + 16, 5, c + 17], GO, 1)                                       # the line of its mouth, a gold nose
    P(a, [(11, c + 4), (14, c - 1), (19, c - 2), (21, c + 2), (16, c + 5)], GO, 1), L(a, [(11, c + 4), (14, c - 1), (19, c - 2)], GO, 0), P(a, [(13, c + 3), (15, c), (18, c), (19, c + 2), (16, c + 3)], LI, 1)
    R(a, [14, c, 16, c + 2], TU, 1), a.put(14, c, LI, 0), a.put(15, c + 1, EB, 3), a.put(16, c + 1, EB, 3)
    for x, h, mt in ((24, 7, GO), (25, 7, LA), (26, 7, LA), (27, 6, GO), (28, 6, TU), (29, 5, TU), (30, 5, GO), (31, 4, CA), (32, 4, CA), (33, 3, GO)):
        bar(a, x, x, c, h, mt)
    for x in (37, 43, 53, 91, 99):
        collar(a, x, x + 1, c, 2)
    collar(a, 59, 60, c, 3), bands(a, 61, 84, c), collar(a, 85, 86, c, 3), collar(a, 104, 107, c, 2)
    for s in (-1, 1):
        q = [(107, c + s)] + smooth([(108, c + 2 * s), (111, c + 4.5 * s), (116, c + 5 * s)])
        d = away(a, q)
        a.fill(d < 1.4, GO, 1), a.fill((d < 1.4) & (d > 0.5) & (yy < c + 4.4 * s), GO, 0), a.fill((d < 1.4) & (d > 0.5) & (yy > c + 4.6 * s), GO, 2)


def m_feather(a):
    """The feather of truth: one great plume of white, its tip bent over, barbs swept back from a golden quill, bands of blue and green near the tip, its
    lower fringe ground sharp. A pair of scales for a guard."""
    c = 20
    low = smooth([(98, c + 7), (84, c + 12), (62, c + 15.3), (42, c + 15), (21, c + 8), (9, c - 2), (2, c - 12)])
    top = smooth([(2, c - 12), (8, c - 18), (18, c - 18.6), (34, c - 15), (58, c - 12), (80, c - 9), (98, c - 6)])
    quill = smooth([(98, c), (76, c + 0.5), (52, c + 1), (34, c - 1.5), (20, c - 7), (9, c - 13)])
    xx, yy = grid(a)
    m = a.mask("poly", low + top[1:])
    e, t, q = away(a, low), away(a, top), away(a, quill)
    qy = np.interp(xx[0], [p[0] for p in quill[::-1]], [p[1] for p in quill[::-1]])[None, :]
    under = yy > qy
    u = xx - q * 1.15                                                                        # where a barb leaves the quill
    n = np.floor(u / 5).astype(int)
    a.fill(m, LI, 1), a.fill(m & under, LI, 1), a.fill(m & (u % 5 < 1), LI, 2), a.fill(m & ((u % 5) >= 1) & ((u % 5) < 2), LI, 0)
    for lo, hi, mt in ((16, 17, GO), (17, 23, LA), (23, 24, GO), (24, 30, TU), (30, 31, GO), (34, 37, LA)):
        b = m & (u >= lo) & (u < hi) & (q > 1.4)
        a.fill(b, mt, 1), a.fill(b & under, mt, 2 if mt != GO else 1), a.fill(b & ((u - lo) < 1) & (mt != GO), mt, 0)
    a.fill(m & (t < 1.1), LI, 0), a.fill(m & (e < 3.1), LI, 2), a.fill(m & (e < 2.3), ED, 1), a.fill(m & (e < 1.2), ED, 0)
    for x, s in ((52, 1), (74, 1), (62, -1)):                                                     # three clean splits
        y = [p for p in (low if s > 0 else top) if abs(p[0] - x) < 1.6][0][1]
        cut = a.mask("poly", [(x - 1.2, y + s * 2), (x + 2.2, y + s * 2), (x + 5.5, y - s * 6)])
        a.mat[cut] = ""
    a.fill(m & (q < 1.5), GO, 1), a.fill(m & (q < 1.5) & (yy < qy - 0.5), GO, 0), a.fill(m & (q < 1.5) & (yy > qy + 0.5), GO, 2)
    R(a, [95, c - 7, 101, c + 7], GO, 1), L(a, [(95, c + 7), (95, c - 7), (101, c - 7)], GO, 0), L(a, [(96, c + 7), (101, c + 7), (101, c - 6)], GO, 2)
    for y, mt in ((-4, LA), (0, CA), (4, LA)):
        gem(a, 98, c + y, mt)
    for s in (-1, 1):                                                                        # the scales: a beam and two pans
        R(a, [102, min(c, c + 11 * s), 104, max(c, c + 11 * s)], GO, 1), L(a, [(102, c), (102, c + 11 * s)], GO, 0), L(a, [(104, c), (104, c + 11 * s)], GO, 2)
        P(a, [(95, c + 8 * s), (104, c + 8 * s), (104, c + 11 * s), (102, c + 12 * s), (98, c + 12 * s)], GO, 1), L(a, [(98, c + 12 * s), (102, c + 12 * s)], GO, 0 if s < 0 else 2)
        gem(a, 100, c + 10 * s, TU)
    wound(a, 105, 119, c), collar(a, 120, 121, c, 3), wound(a, 122, 133, c)
    P(a, [(134, c - 2), (137, c - 5), (140, c - 5), (143, c), (140, c + 5), (137, c + 5), (134, c + 2)], GO, 1), L(a, [(134, c - 2), (137, c - 5), (140, c - 5), (143, c)], GO, 0), L(a, [(134, c + 2), (137, c + 5), (140, c + 5), (142, c + 1)], GO, 2), gem(a, 138, c, CA)


def big(a, x, y, k, mat):
    """A sign cut into the stone, its lower rims lit."""
    rows = GLYPHS[k].split("|")
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == "#":
                a.put(x + dx + 1, y + dy + 1, SN, 0)
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch == "#":
                a.put(x + dx, y + dy, mat, 2 if dy == 0 or rows[dy - 1][dx] != "#" else 1)


def m_obelisk(a):
    """The obelisk hammer: a whole monument on a pole, two of its sides in view, signs cut into the front one, its golden point coming down first."""
    c = 30
    xx, yy = grid(a)
    y0, y1 = 7, 48
    f = (yy - y0) / (y1 - y0)
    lft, rgt, mid = 7 + 4 * f, 35 - 4 * f, 26 - 2 * f
    body = (yy >= y0) & (yy <= y1) & (xx >= lft) & (xx <= rgt)
    a.fill(body, SN, 1), a.fill(body & (xx > mid), SN, 2), a.fill(body & (xx < lft + 1.5), SN, 0), a.fill(body & (abs(xx - mid) < 0.55), SN, 0), a.fill(body & (xx > rgt - 1), SN, 3)
    for s in (2.6, -3.4):
        x = lft + s if s > 0 else mid + s
        a.fill(body & (abs(xx - x) < 0.5), SN, 2)
    for y in (16, 24, 38, 44):
        L(a, [(int(27 - 2 * (y - y0) / 41) + 1, y), (34 - int(4 * (y - y0) / 41), y)], SN, 3) if y in (16, 38) else None
    P(a, [(5, 1), (37, 1), (37, 6), (5, 6)], SN, 1), R(a, [28, 2, 37, 6], SN, 2), L(a, [(5, 6), (5, 1), (37, 1)], SN, 0), L(a, [(6, 6), (37, 6)], SN, 3), L(a, [(27, 2), (27, 5)], SN, 0)
    P(a, [(11, 49), (24, 49), (21, 59)], GO, 1), P(a, [(24, 49), (31, 49), (21, 59)], GO, 2), L(a, [(11, 49), (21, 59)], GO, 0), L(a, [(24, 49), (21, 59)], GO, 0), L(a, [(11, 49), (31, 49)], GO, 0)
    for y, k in ((9, 0), (17, 3), (36, 5), (42, 4)):
        big(a, 15, y, k, LA)
    R(a, [3, c - 5, 38, c + 5], GO, 1), L(a, [(3, c + 5), (3, c - 5), (38, c - 5)], GO, 0), L(a, [(4, c + 5), (38, c + 5), (38, c - 4)], GO, 2), L(a, [(5, c - 3), (36, c - 3)], GO, 3), L(a, [(5, c + 3), (36, c + 3)], GO, 3)
    for x, mt in ((8, LA), (14, CA), (20, TU), (26, CA), (32, LA)):
        gem(a, x, c, mt)
    bar(a, 39, 112, c, 2, WO), collar(a, 39, 41, c, 3), collar(a, 48, 49, c, 3), bands(a, 50, 60, c), collar(a, 61, 62, c, 3), wound(a, 63, 98, c), collar(a, 99, 100, c, 3)
    for s in (-1, 1):                                                                         # a lotus for its foot
        P(a, [(103, c + 2 * s), (109, c + 3 * s), (114, c + 7 * s), (114, c + 2 * s)], TU, 1 if s < 0 else 2), L(a, [(103, c + 2 * s), (109, c + 3 * s), (114, c + 7 * s)], TU, 0 if s < 0 else 1)
    P(a, [(105, c), (112, c - 3), (115, c), (112, c + 3)], LA, 1), L(a, [(105, c), (112, c - 3), (115, c)], LA, 0)


HELD = {"w_egyptian_shield": (held_scarab, (26, 61), (12, 22))}
NEW = {"w_egyptian_mace": (m_mace, (66, 25), (51, 12)), "w_egyptian_wand": (m_wand, (49, 25), (35, 12)), "w_egyptian_shield": (m_shield, (43, 63), (21, 31)),
       "w_egyptian_sickle": (m_moon, (64, 65), (50, 32)), "w_egyptian_flail": (m_flail, (55, 17), (41, 8)), "w_egyptian_staff": (m_staff, (118, 43), (72, 21)),
       "w_egyptian_greatsword": (m_feather, (145, 41), (112, 20)), "w_egyptian_hammer": (m_obelisk, (117, 61), (82, 30))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, fist = NEW[id_]
    return (id_, label, fn, size, fist, tilt)
