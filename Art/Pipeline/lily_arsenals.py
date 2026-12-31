"""Review sheet: two themed weapon sets, Norse and Roman, each with a few invented touches. lily_sets.py puts them in the game.
All point left, the grip on the canvas's middle row, an axe's edge on the underside, as in lily_finds.WEAPONS.
Usage: python -I lily_arsenals.py <out_dir>  -> sheet.png and one picture per set"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_hook as lh
from lily_hook import Art, big, over
from lily_pixels import rgb
from lily_weapons2 import disc, drawn, line, poly, rect, shaft

lh.MAT.update({
    "ar_steel": ("dbe3ec", "97a4b5", "667386", "28303f"),
    "ar_edge": ("ffffff", "e2eaf2", "b2bfcd", "28303f"),
    "ar_dark": ("6f7b8d", "4b5666", "343d4b", "191e28"),
    "ar_rune": ("f2ffff", "96eeff", "3fb8e8", "1b5a80"),
    "ar_wood": ("b87c4c", "8c5732", "633a20", "301a0d"),
    "ar_strap": ("b0603a", "84402a", "5a291c", "2c120c"),
    "ar_brass": ("ffe9a8", "d9a441", "9c6a26", "48300f"),
    "ar_bone": ("fff7e2", "e6d3ae", "b79b72", "57432a"),
    "ar_red": ("f2684c", "c93424", "8f2019", "480d0e"),
    "ar_blue": ("7fb0d8", "42749e", "2c5276", "14283c"),
    "ar_gold": ("fff3a4", "f2c232", "b98216", "5c3c08"),
    "ar_green": ("7cc48a", "3c8a58", "24603e", "0f301f"),
})


def curve(p0, p1, p2, n=14):
    return [tuple((1 - t) ** 2 * p0[i] + 2 * t * (1 - t) * p1[i] + t * t * p2[i] for i in (0, 1)) for t in (k / n for k in range(n + 1))]


def shape(a, pts):
    return a.mask("poly", [(round(x), round(y)) for x, y in pts])


def path(a, pts, mat, tone, width=1):
    line(a, [(round(x), round(y)) for x, y in pts], mat, tone, width)


def shrunk(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m


def blade(a, profile, groove=None, mat="ar_steel"):
    """A level blade from [(x, half width)], point first: a bright ground edge above, a shaded one below, and a groove."""
    c = a.h // 2
    for (x0, h0), (x1, h1) in zip(profile, profile[1:]):
        for x in range(x0, x1 + 1):
            h = int(round(h0 + (h1 - h0) * (x - x0) / max(1, x1 - x0)))
            for d in range(-h, h + 1):
                a.put(x, c + d, mat, 1 if d < 0 else 2)
            a.put(x, c - h, "ar_edge", 0)
            if h > 2:
                a.put(x, c - h + 1, "ar_edge", 2), a.put(x, c + h, mat, 1)
    if groove:
        g0, g1, half = groove
        rect(a, [g0, c - half, g1, c + half], "ar_dark", 1)
        line(a, [(g0, c - half), (g1, c - half)], "ar_dark", 2)
        line(a, [(g0, c + half), (g1, c + half)], mat, 0)


RUNES = ["10|11|10|11|10", "11|10|10|10|10", "101|101|111|101|101", "010|111|010|010|010", "110|101|110|101|110", "10|10|11|01|01",
         "101|010|010|010|101", "100|110|101|100|100"]


def runes(a, x, y, order, mat="ar_rune", tone=1, x_end=999):
    """Letters five rows tall, from x on, their top row y."""
    for k in order:
        rows = RUNES[k].split("|")
        if x + len(rows[0]) > x_end:
            break
        for dy, row in enumerate(rows):
            for dx, bit in enumerate(row):
                if bit == "1":
                    a.put(x + dx, y + dy, mat, 0 if dy == 2 else tone)
        x += len(rows[0]) + 2


def bound(a, x0, x1, c, h, mat="ar_strap", step=3):
    """A strap wound round the grip."""
    shaft(a, x0, x1, c, h, mat)
    for x in range(x0, x1 + 1, step):
        for d in range(-h, h + 1):
            if x + (d > 0) <= x1:
                a.put(x + (d > 0), c + d, mat, 3)


def plait(a, x0, x1, y, amp, along="x", period=10, light=("ar_steel", 0), dark=("ar_steel", 2)):
    """Two bands woven over and under each other between x0 and x1 (or down, along = "y") about the line y."""
    for i in range(x0, x1 + 1):
        ph = 2 * math.pi * (i - x0) / period
        s = amp * math.sin(ph)
        pair = [(s, light), (-s, dark)]
        if math.cos(ph) < 0:
            pair.reverse()
        for d, (mat, tone) in pair:
            v = int(round(y + d))
            for w in (0, 1):
                a.put(*((i, v + w) if along == "x" else (v + w, i)), mat, tone)


def head(a, neck, tips, depth, sides, side=1, edge=3):
    """An axe blade below (side 1) or above (-1) the haft: neck = (left, right) columns, tips = their (x, down) corners,
    depth = how far down the middle of the edge bulges, sides = the control points of the two hollow flanks."""
    c = a.h // 2
    at = lambda p: (p[0], c + side * p[1])
    (l, r), (tl, tr) = neck, tips
    mid = ((tl[0] + tr[0]) / 2, depth * 2 - (tl[1] + tr[1]) / 2)
    pts = curve((l, 0), sides[0], tl) + curve(tl, mid, tr) + curve(tr, sides[1], (r, 0))
    m = shape(a, [at(p) for p in pts])
    a.fill(m, "ar_steel", 1 if side > 0 else 1)
    ys, xs = np.nonzero(m)
    rim = curve(tl, mid, tr, 60)
    for y, x in zip(ys, xs):                                                    # the ground edge follows the curve
        d = min(math.hypot(x - at(p)[0], y - at(p)[1]) for p in rim)
        if d < edge:
            a.put(x, y, "ar_edge", 0 if d < 1.2 else 1)
        elif d < edge + 1:
            a.put(x, y, "ar_steel", 2)
    path(a, [at(p) for p in curve((l, 0), sides[0], tl)], "ar_steel", 0)
    path(a, [at(p) for p in curve((r, 0), sides[1], tr)][:-2], "ar_steel", 2)
    return m


def curl(a, x, y, r, flip=1, tone=3, mat="ar_steel", turns=1.6, start=0.0):
    """An engraved spiral."""
    pts = []
    for k in range(40):
        t = k / 39
        ang = start + flip * turns * 2 * math.pi * t
        pts.append((x + r * (1 - 0.85 * t) * math.cos(ang), y + r * (1 - 0.85 * t) * math.sin(ang)))
    path(a, pts, mat, tone)


# ---- Norse -----------------------------------------------------------------------------------------------------------------------
def n_sword(a):
    """A broad old sword: lettering that glows in its groove, two short bronze bars that curve away from her hand, a three-lobed pommel."""
    c = a.h // 2
    blade(a, [(1, 0), (4, 2), (9, 4), (16, 5), (56, 6)], (13, 55, 2))
    runes(a, 17, c - 2, [0, 5, 2, 7, 3, 4, 1, 6, 0])
    for x0, h, bend in ((57, 9, -1), (72, 6, 1)):
        for d in range(-h, h + 1):
            k = bend * int(round(2.4 * (abs(d) / h) ** 2))
            for w in range(4):
                a.put(x0 + w + k, c + d, "ar_brass", 0 if w == 0 or d == -h else 2 if w == 3 or d > h - 2 else 1)
            if abs(d) < h and d % 2:
                a.put(x0 + 1 + k + (d % 4 == 1), c + d, "ar_brass", 3)
    bound(a, 61, 71, c, 1)
    disc(a, 78, c, 3, "ar_brass", 1)
    for s in (-1, 1):
        disc(a, 77, c + 4 * s, 2, "ar_brass", 1 if s < 0 else 2)
        a.put(79, c + 2 * s, "ar_brass", 3)
    line(a, [(77, c - 5), (78, c - 5)], "ar_brass", 0), line(a, [(78, c - 2), (80, c - 1)], "ar_brass", 0)


def n_seax(a):
    """A broken-backed knife: a straight edge, a back that drops to the point in one slant, an antler grip with a bronze collar."""
    c = a.h // 2
    m = shape(a, [(1, c + 3), (13, c - 4), (35, c - 4), (35, c + 4), (6, c + 4)])
    a.fill(m, "ar_steel", 1)
    line(a, [(2, c + 2), (13, c - 4), (35, c - 4)], "ar_steel", 0)
    line(a, [(1, c + 3), (6, c + 4), (35, c + 4)], "ar_edge", 0), line(a, [(5, c + 3), (35, c + 3)], "ar_edge", 1)
    line(a, [(13, c - 2), (34, c - 2)], "ar_dark", 1)
    for k, x in enumerate(range(12, 34, 2)):                                     # the wave where hard steel meets soft
        a.put(x, c + (1 if k % 2 else 0), "ar_steel", 2), a.put(x + 1, c + (1 if k % 2 else 0), "ar_steel", 2)
    rect(a, [36, c - 4, 38, c + 4], "ar_brass", 1), line(a, [(36, c - 4), (36, c + 4)], "ar_brass", 0), line(a, [(38, c - 3), (38, c + 4)], "ar_brass", 2)
    a.fill(shape(a, [(39, c - 1), (46, c - 1), (53, c - 1), (57, c - 3), (59, c - 2), (58, c + 2), (52, c + 1), (46, c + 1), (39, c + 1)]), "ar_bone")
    for x, d in ((41, 1), (45, 0), (49, 1), (53, 0)):
        line(a, [(x, c + d), (x + 1, c + d)], "ar_bone", 2)
    a.put(57, c - 1, "ar_bone", 3), a.put(57, c, "ar_bone", 3)


def n_axe(a):
    """A bearded hand axe, spirals cut into it, the haft's end carved as a little dragon's head."""
    c = a.h // 2
    shaft(a, 4, 52, c, 1, "ar_wood")
    head(a, (7, 15), ((2, 17), (29, 14)), 22, ((8, 9), (15, 9)))
    rect(a, [6, c - 3, 16, c + 2], "ar_steel", 1), line(a, [(6, c - 3), (16, c - 3)], "ar_steel", 0), line(a, [(6, c + 2), (16, c + 2)], "ar_steel", 2)
    line(a, [(8, c - 1), (14, c - 1)], "ar_steel", 3)
    path(a, [(11, c + 4), (11, c + 8), (9, c + 10), (7, c + 12), (7, c + 14), (9, c + 15), (11, c + 14), (11, c + 13)], "ar_steel", 3)     # one stem, two curls
    path(a, [(12, c + 9), (15, c + 11), (18, c + 11), (20, c + 13), (19, c + 15), (17, c + 15), (16, c + 14)], "ar_steel", 3)
    bound(a, 32, 46, c, 1)
    a.fill(shape(a, [(48, c - 2), (53, c - 3), (57, c - 1), (60, c), (60, c + 1), (55, c + 2), (48, c + 2)]), "ar_wood", 1)     # the dragon
    line(a, [(48, c - 2), (53, c - 3), (57, c - 1)], "ar_wood", 0), line(a, [(56, c + 1), (60, c + 1)], "ar_wood", 3)
    line(a, [(51, c - 4), (49, c - 5)], "ar_bone", 1), a.put(54, c - 1, "ar_rune", 0)


def n_long_axe(a):
    """The long axe: a haft taller than she is and one thin, very broad blade, a plait down its neck and a band of runes behind the edge."""
    c = a.h // 2
    shaft(a, 5, 112, c, 1, "ar_wood")
    m = head(a, (11, 20), ((1, 24), (42, 19)), 31, ((12, 14), (19, 13)), edge=3)
    rect(a, [9, c - 4, 22, c + 3], "ar_steel", 1), line(a, [(9, c - 4), (22, c - 4)], "ar_steel", 0), line(a, [(9, c + 3), (22, c + 3)], "ar_steel", 2)
    for x in (11, 14, 17, 20):
        line(a, [(x, c - 2), (x, c + 1)], "ar_steel", 3 if x in (11, 20) else 2)
    rect(a, [13, c + 5, 18, c + 14], "ar_dark", 2)
    plait(a, c + 5, c + 14, 15, 2, "y", 8, ("ar_steel", 0), ("ar_steel", 1))
    panel = shape(a, [(10, c + 17), (16, c + 16), (23, c + 16), (29, c + 18), (26, c + 23), (18, c + 25), (10, c + 24)])
    a.fill(panel & m, "ar_dark", 2)
    keep = a.mat.copy(), a.tone.copy()
    plait(a, 10, 29, c + 20, 3, "x", 13, ("ar_steel", 0), ("ar_steel", 1))
    out = ~shrunk(panel & m)
    a.mat[out], a.tone[out] = keep[0][out], keep[1][out]
    bound(a, 60, 92, c, 1)
    for x in range(63, 92, 6):
        a.put(x, c, "ar_brass", 0)
    for x in (58, 93):
        rect(a, [x, c - 2, x + 1, c + 2], "ar_brass", 1), a.put(x, c - 2, "ar_brass", 0)
    rect(a, [110, c - 2, 114, c + 2], "ar_steel", 1), line(a, [(110, c - 2), (114, c - 2)], "ar_steel", 0)


def n_great_axe(a):
    """The double axe: two fans of steel with a woven snake sunk into each, straps crossed over the socket, a slim studded haft.
    The head is about half as tall as she is and the haft no thicker than her wrist (the user: the first one dwarfed her)."""
    c = a.h // 2
    shaft(a, 3, 112, c, 1, "ar_steel")
    for s in (-1, 1):
        m = head(a, (15, 26), ((3, 21), (38, 21)), 28, ((14, 10), (27, 10)), s, 3)
        sunk = shape(a, [(16, c + 11 * s), (25, c + 11 * s), (31, c + 18 * s), (27, c + 23 * s), (20, c + 24 * s), (14, c + 23 * s), (10, c + 18 * s)])
        a.fill(sunk & m, "ar_dark", 2)
        keep = a.mat.copy(), a.tone.copy()
        plait(a, 9, 32, c + 17 * s, 4, "x", 15, ("ar_steel", 0), ("ar_steel", 1))
        out = ~shrunk(sunk)
        a.mat[out], a.tone[out] = keep[0][out], keep[1][out]
        a.put(20, c + 7 * s, "ar_steel", 0), a.put(21, c + 7 * s, "ar_steel", 2), a.put(20, c + 7 * s + 1, "ar_steel", 2)
    rect(a, [14, c - 3, 27, c + 3], "ar_steel", 1), line(a, [(14, c - 3), (27, c - 3)], "ar_steel", 0), line(a, [(14, c + 3), (27, c + 3)], "ar_steel", 2)
    for x in (12, 27):
        bound(a, x, x + 2, c, 4, step=2)
    line(a, [(15, c - 3), (27, c + 3)], "ar_strap", 1), line(a, [(15, c + 3), (27, c - 3)], "ar_strap", 0)
    poly(a, [(1, c), (5, c - 2), (11, c - 2), (11, c + 2), (5, c + 2)], "ar_steel", 1), line(a, [(1, c), (5, c - 2), (11, c - 2)], "ar_steel", 0)
    shaft(a, 54, 105, c, 1, "ar_strap")
    for x in range(56, 104, 6):
        line(a, [(x, c - 1), (x + 1, c + 1)], "ar_strap", 3), a.put(x + 3, c, "ar_brass", 0)
    for x in (52, 105):
        rect(a, [x, c - 2, x + 1, c + 2], "ar_strap", 1), a.put(x, c - 2, "ar_strap", 0), line(a, [(x, c + 2), (x + 1, c + 2)], "ar_strap", 2)
    disc(a, 111, c, 2, "ar_steel", 1), line(a, [(110, c), (113, c)], "ar_steel", 3), line(a, [(110, c - 2), (112, c - 2)], "ar_steel", 0)


def n_spear(a):
    """The allfather's sort of spear: a long leaf with a glowing line of runes, two wings on the socket, a pair of raven feathers on a cord (they hang: FEATHERS)."""
    c = a.h // 2
    shaft(a, 32, 114, c, 1, "ar_wood")
    blade(a, [(1, 0), (9, 3), (16, 5), (20, 5), (29, 2)])
    line(a, [(5, c), (28, c)], "ar_dark", 1)
    for x in (9, 12, 13, 16, 18, 19, 22, 25):
        a.put(x, c, "ar_rune", 0 if x % 2 else 1)
    for x in (12, 18):
        a.put(x, c - 1, "ar_rune", 1), a.put(x + 1, c + 1, "ar_rune", 1)
    rect(a, [29, c - 2, 38, c + 2], "ar_steel", 1), line(a, [(29, c - 2), (38, c - 2)], "ar_steel", 0), line(a, [(29, c + 2), (38, c + 2)], "ar_steel", 2)
    for s in (-1, 1):
        poly(a, [(36, c + 2 * s), (33, c + 7 * s), (30, c + 8 * s), (31, c + 4 * s), (32, c + 2 * s)], "ar_brass", 1 if s < 0 else 2)
        line(a, [(36, c + 2 * s), (33, c + 7 * s)], "ar_brass", 0 if s < 0 else 1)
    bound(a, 40, 45, c, 1, "ar_red", 2)
    bound(a, 62, 82, c, 1)
    rect(a, [112, c - 2, 115, c + 2], "ar_brass", 1), a.put(112, c - 2, "ar_brass", 0)


def n_hammer(a):
    """The short-handled hammer: a stubby grip, a heavy head with cut corners, a plait between two bronze bands, a wrist loop, sparks."""
    c = a.h // 2
    m = shape(a, [(3, c - 15), (6, c - 18), (19, c - 18), (22, c - 15), (22, c + 15), (19, c + 18), (6, c + 18), (3, c + 15)])
    a.fill(m, "ar_steel", 1)
    rect(a, [3, c - 14, 5, c + 14], "ar_steel", 0), rect(a, [20, c - 14, 22, c + 14], "ar_steel", 2)
    line(a, [(6, c - 18), (19, c - 18)], "ar_edge", 0), line(a, [(5, c - 17), (20, c - 17)], "ar_edge", 1), line(a, [(6, c + 18), (19, c + 18)], "ar_steel", 2)
    for s in (-1, 1):
        rect(a, [3, c + (11 if s > 0 else -12), 22, c + (12 if s > 0 else -11)], "ar_brass", 1)
        line(a, [(3, c + 11 if s > 0 else c - 12), (22, c + 11 if s > 0 else c - 12)], "ar_brass", 0)
        line(a, [(8, c + 15 * s), (17, c + 15 * s)], "ar_steel", 3)
        a.put(12, c + 14 * s, "ar_rune", 0), a.put(13, c + 14 * s, "ar_rune", 1), a.put(12, c + 16 * s, "ar_rune", 1), a.put(13, c + 16 * s, "ar_rune", 0)
    rect(a, [7, c - 9, 18, c + 9], "ar_dark", 2)
    plait(a, c - 9, c + 9, 12, 4, "y", 12, ("ar_steel", 0), ("ar_steel", 1))
    line(a, [(12, c - 1), (13, c + 1)], "ar_rune", 0)
    bound(a, 23, 43, c, 1)
    rect(a, [23, c - 3, 25, c + 3], "ar_brass", 1), rect(a, [42, c - 2, 45, c + 2], "ar_brass", 1)
    line(a, [(23, c - 3), (25, c - 3)], "ar_brass", 0), line(a, [(42, c - 2), (45, c - 2)], "ar_brass", 0)
    path(a, curve((46, c), (55, c - 4), (54, c + 3)) + curve((54, c + 3), (52, c + 8), (46, c + 1)), "ar_strap", 1)
    for pts in ([(26, c - 14), (29, c - 16), (28, c - 12), (32, c - 13)], [(26, c + 12), (30, c + 11), (29, c + 15), (33, c + 14)]):
        line(a, pts, "ar_rune", 1)


def n_wyrm_sword(a):
    """The invented one: a dragon ship as a great sword. The guard is the ship's dragon, the blade is its breath frozen to ice."""
    c = a.h // 2
    top = [(1, 0), (12, -4), (20, -3), (27, -7), (36, -5), (46, -9), (56, -6), (68, -9), (84, -7)]
    bot = [(84, 7), (70, 8), (60, 6), (50, 8), (40, 5), (30, 7), (22, 4), (12, 4)]
    m = shape(a, [(x, c + y) for x, y in top + bot])
    a.fill(m, "ar_rune", 1)
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        a.put(x, y, "ar_rune", 2 if y > c + 1 else 1)
    for x0, x1, x2, h in ((1, 12, 22, 4), (20, 27, 38, 7), (36, 46, 58, 8), (56, 68, 84, 8)):       # the facets of the ice
        a.fill(shape(a, [(x0, c), (x1, c - h), (x1 + 3, c)]) & m, "ar_rune", 0)
        a.fill(shape(a, [(x1 + 4, c + 1), (x1 + 1, c + h), (x2, c + 1)]) & m, "ar_blue", 1)
        path(a, [(x1, c - h + 1), (x1 + 4, c), (x1 + 1, c + h - 1)], "ar_rune", 2)
    line(a, [(3, c), (80, c)], "ar_edge", 0)
    a.fill(shape(a, [(70, c - 4), (74, c - 9), (82, c - 13), (90, c - 13), (97, c - 9), (100, c - 3), (100, c + 4), (94, c + 7), (88, c + 6), (84, c + 2), (78, c - 1), (71, c - 1)]), "ar_wood", 1)      # the upper jaw and skull
    path(a, [(70, c - 4), (74, c - 9), (82, c - 13), (90, c - 13)], "ar_wood", 0)
    a.fill(shape(a, [(74, c + 6), (82, c + 5), (88, c + 5), (95, c + 6), (92, c + 11), (82, c + 11), (75, c + 9)]), "ar_wood", 2)      # the lower jaw
    path(a, [(75, c + 9), (82, c + 11), (92, c + 11)], "ar_wood", 3)
    for x in (73, 77, 81):
        a.put(x, c - 1, "ar_bone", 0), a.put(x, c, "ar_bone", 1), a.put(x + 2, c + 5, "ar_bone", 0), a.put(x + 2, c + 4, "ar_bone", 1)
    disc(a, 86, c - 7, 2, "ar_brass", 1), a.put(86, c - 7, "ar_rune", 0), a.put(85, c - 7, "ar_rune", 1), line(a, [(83, c - 10), (89, c - 10)], "ar_wood", 3)
    a.put(74, c - 6, "ar_wood", 3), a.put(75, c - 6, "ar_wood", 3)
    curl(a, 94, c, 3.6, 1, 3, "ar_wood")
    for x0, y0, x1, y1 in ((90, -13, 101, -21), (95, -10, 107, -15), (98, -5, 108, -8)):                                            # its crest
        a.fill(shape(a, [(x0, c + y0), (x1, c + y1), (x0 + 4, c + y0 + 5)]), "ar_red", 1)
        path(a, [(x0, c + y0), (x1, c + y1)], "ar_red", 0)
    bound(a, 101, 126, c, 1)
    for x in (101, 113, 126):
        rect(a, [x, c - 2, x + 1, c + 2], "ar_brass", 1), a.put(x, c - 2, "ar_brass", 0)
    path(a, curve((128, c), (138, c - 8), (139, c + 1)) + curve((139, c + 1), (138, c + 7), (133, c + 4)), "ar_wood", 1, 3)       # the ship's curled stern
    path(a, curve((128, c - 1), (137, c - 8), (140, c - 1)), "ar_wood", 0)
    a.put(133, c + 3, "ar_wood", 0)


def round_shield(a):
    """A round shield: blue planks, an iron rim with nails, a boss, a dragon chasing its own tail."""
    c = a.h // 2
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    r = np.hypot(xx - c, yy - c)
    R = c - 1
    a.fill(r <= R + 0.3, "ar_steel", 1)
    for y, x in zip(*np.nonzero(r <= R + 0.3)):
        if r[y, x] > R - 3:
            lit = (c - x) + (c - y)
            a.put(x, y, "ar_steel", 0 if lit > R * 0.7 else 2 if lit < -R * 0.7 else 1)
        else:
            a.put(x, y, "ar_blue", 2 if (y - 3) % 7 == 0 else 1)
            if (y - 3) % 7 == 1 or (x * 7 + y * 13) % 41 == 0:
                a.put(x, y, "ar_blue", 0)
    for k in range(16):
        t = k * math.pi / 8 + 0.2
        a.put(round(c + (R - 1.4) * math.cos(t)), round(c + (R - 1.4) * math.sin(t)), "ar_steel", 3)
    ring = R * 0.63
    for k in range(150):                                                         # the dragon, thick at the neck, thin at the tail
        t = -0.5 + k / 149 * 5.3
        w = 0.4 + 3.2 * min(1, k / 100)
        rr = ring
        disc(a, c + rr * math.cos(t), c + rr * math.sin(t), w * 0.8, "ar_bone", 1)
    for k in range(20, 140, 9):                                                  # its spines
        t = -0.5 + k / 149 * 5.3
        rr = ring
        path(a, [(c + (rr + 2) * math.cos(t), c + (rr + 2) * math.sin(t)), (c + (rr + 4.2) * math.cos(t - 0.12), c + (rr + 4.2) * math.sin(t - 0.12))], "ar_bone", 1)
        a.put(round(c + rr * math.cos(t)), round(c + rr * math.sin(t)), "ar_bone", 2)
    t = -0.5 + 5.3
    hx, hy = c + ring * math.cos(t), c + ring * math.sin(t)
    a.fill(shape(a, [(hx - 3, hy - 3), (hx + 1, hy - 4), (hx + 9, hy - 1), (hx + 9, hy + 1), (hx + 3, hy + 1), (hx + 7, hy + 4), (hx, hy + 4), (hx - 3, hy + 2)]), "ar_bone", 1)
    path(a, [(hx - 1, hy - 4), (hx - 5, hy - 7)], "ar_bone", 1), a.put(round(hx + 1), round(hy - 1), "ar_red", 1), a.put(round(hx + 2), round(hy - 1), "ar_red", 1)
    disc(a, c, c, 6, "ar_steel", 2), disc(a, c, c, 4.5, "ar_steel", 1), disc(a, c - 1, c - 1, 2, "ar_steel", 0), a.put(c - 2, c - 2, "ar_edge", 0)


# ---- Roman -----------------------------------------------------------------------------------------------------------------------
def r_gladius(a):
    """The legion's short sword: broad, waisted, a long point; a half-round wooden guard faced with brass, a ribbed bone grip, a ball."""
    c = a.h // 2
    blade(a, [(1, 0), (13, 6), (20, 6), (30, 5), (42, 6)])
    line(a, [(4, c), (42, c)], "ar_edge", 1), line(a, [(8, c + 1), (42, c + 1)], "ar_dark", 0)
    rect(a, [43, c - 8, 44, c + 8], "ar_gold", 1), line(a, [(43, c - 8), (43, c + 8)], "ar_gold", 0)
    a.fill(shape(a, [(45, c - 8), (47, c - 7), (49, c - 4), (49, c + 4), (47, c + 7), (45, c + 8)]), "ar_strap")
    for x0 in (50, 53, 56, 59):                                                  # the finger ribs
        rect(a, [x0, c - 1, x0 + 2, c + 1], "ar_bone", 1), line(a, [(x0, c - 1), (x0 + 1, c - 1)], "ar_bone", 0), line(a, [(x0, c + 1), (x0 + 2, c + 1)], "ar_bone", 2)
        a.put(x0 + 2, c, "ar_bone", 2)
    disc(a, 66, c, 5, "ar_strap"), a.put(64, c - 3, "ar_bone", 0), a.put(65, c - 3, "ar_strap", 0)
    disc(a, 72, c, 1, "ar_gold", 1), a.put(72, c - 1, "ar_gold", 0)


def r_spatha(a):
    """The rider's long sword: slim, two grooves, an iron ring for a pommel with a red ribbon through it (it hangs: RIBBON)."""
    c = a.h // 2
    blade(a, [(1, 0), (8, 3), (14, 4), (72, 5)])
    for d in (-1, 1):
        line(a, [(14, c + d), (70, c + d)], "ar_dark", 0 if d > 0 else 1)
    line(a, [(12, c), (71, c)], "ar_edge", 1)
    a.fill(shape(a, [(73, c - 9), (76, c - 8), (77, c - 3), (77, c + 3), (76, c + 8), (73, c + 9), (74, c)]), "ar_gold")
    bound(a, 78, 92, c, 1, "ar_red")
    rect(a, [93, c - 2, 94, c + 2], "ar_gold", 1)
    ring = a.mask("ellipse", [95, c - 5, 105, c + 5]) & ~a.mask("ellipse", [97, c - 3, 103, c + 3])
    a.fill(ring, "ar_steel")


def r_pugio(a):
    """The soldier's dagger: a broad leaf pinched at the waist with a strong rib, a riveted iron grip swelling twice."""
    c = a.h // 2
    blade(a, [(1, 0), (6, 3), (13, 5), (17, 5), (24, 3), (29, 5), (33, 7)])
    line(a, [(3, c - 1), (33, c - 1)], "ar_edge", 0), line(a, [(3, c), (33, c)], "ar_edge", 2), line(a, [(5, c + 1), (33, c + 1)], "ar_dark", 0)
    a.fill(shape(a, [(34, c - 8), (37, c - 7), (39, c - 3), (39, c + 3), (37, c + 7), (34, c + 8)]), "ar_dark")
    for d in (-5, 5):
        a.put(36, c + d, "ar_gold", 0)
    shaft(a, 40, 50, c, 1, "ar_dark"), rect(a, [44, c - 2, 46, c + 2], "ar_dark", 1), a.put(45, c, "ar_gold", 0), a.put(45, c + 1, "ar_gold", 2)
    line(a, [(34, c - 8), (34, c + 8)], "ar_gold", 1)
    rect(a, [41, c, 42, c], "ar_red", 1), rect(a, [48, c, 49, c], "ar_red", 1)
    a.fill(shape(a, [(51, c - 5), (54, c - 5), (55, c - 2), (55, c + 2), (54, c + 5), (51, c + 5), (50, c + 2), (50, c - 2)]), "ar_dark")
    a.put(53, c - 3, "ar_gold", 0), a.put(53, c + 3, "ar_gold", 1)


def r_pilum(a):
    """The legion's javelin: a small pyramid point on a long thin iron shank, a pinned wooden block, a lead weight, a plain shaft."""
    c = a.h // 2
    shaft(a, 8, 44, c, 1, "ar_steel")
    a.fill(shape(a, [(1, c), (6, c - 3), (10, c - 2), (10, c + 2), (6, c + 3)]), "ar_steel", 2), a.fill(shape(a, [(1, c), (6, c - 3), (10, c - 2), (10, c)]), "ar_edge", 0)
    disc(a, 53, c, 4, "ar_dark"), rect(a, [51, c - 4, 51, c + 4], "ar_gold", 1), rect(a, [55, c - 4, 55, c + 4], "ar_gold", 1)
    a.fill(shape(a, [(40, c - 2), (48, c - 4), (48, c + 4), (40, c + 2)]), "ar_wood")
    a.put(43, c, "ar_edge", 0), a.put(46, c - 1, "ar_edge", 0), a.put(46, c + 2, "ar_edge", 0)
    shaft(a, 58, 116, c, 1, "ar_wood")
    bound(a, 68, 84, c, 1, "ar_red")
    poly(a, [(116, c - 2), (120, c), (116, c + 2)], "ar_steel", 1)


def r_cleaver(a):
    """The beast-headed cleaver: a wide half-moon belly, a gilded back with a wave on it, a green grip ending in a lion's face."""
    c = a.h // 2
    m = shape(a, [(3, c - 3), (34, c - 3)] + curve((34, c + 14), (16, c + 17), (3, c - 3)))
    a.fill(m, "ar_steel", 1)
    rim = curve((34, c + 14), (16, c + 17), (3, c - 3), 50)
    for y, x in zip(*np.nonzero(m)):
        d = min(math.hypot(x - p[0], y - p[1]) for p in rim)
        if d < 3.4:
            a.put(x, y, "ar_edge", 0 if d < 1.3 else 1)
        elif d < 4.4:
            a.put(x, y, "ar_steel", 2)
    rect(a, [4, c - 4, 36, c], "ar_gold", 1), line(a, [(4, c - 4), (36, c - 4)], "ar_gold", 0), line(a, [(6, c), (36, c)], "ar_gold", 2)
    for x in range(8, 35):
        a.put(x, c - 2 + (1 if x % 6 in (0, 1) else -1 if x % 6 in (3, 4) else 0), "ar_gold", 3)
    rect(a, [35, c - 5, 37, c + 5], "ar_gold", 1), line(a, [(35, c - 5), (35, c + 5)], "ar_gold", 0)
    shaft(a, 38, 50, c, 1, "ar_green")
    for x in (41, 45, 49):
        line(a, [(x, c - 1), (x, c + 1)], "ar_gold", 1), a.put(x, c - 1, "ar_gold", 0)
    for k in range(12):                                                          # the mane in tufts, then the face
        t = k * math.pi / 6
        disc(a, round(57 + 5 * math.cos(t)), round(c + 5 * math.sin(t)), 1, "ar_gold", 2)
        a.put(round(57 + 7 * math.cos(t)), round(c + 7 * math.sin(t)), "ar_gold", 1 if math.sin(t) < 0 else 2)
    disc(a, 57, c, 5, "ar_gold", 2)
    rect(a, [54, c - 3, 60, c + 2], "ar_gold", 1), rect(a, [55, c - 4, 59, c + 3], "ar_gold", 1), line(a, [(55, c - 4), (59, c - 4)], "ar_gold", 0)
    for x in (55, 59):
        a.put(x, c - 1, "ar_gold", 3), a.put(x, c - 2, "ar_gold", 0)
    rect(a, [56, c, 58, c + 1], "ar_gold", 0), a.put(57, c, "ar_gold", 3), line(a, [(56, c + 2), (58, c + 2)], "ar_gold", 3)
    a.put(56, c + 3, "ar_bone", 0), a.put(58, c + 3, "ar_bone", 0)


def r_dolabra(a):
    """The legion's digging axe, which a digger ought to love: an axe blade one way, a long curved pick the other, a brass sheath band."""
    c = a.h // 2
    shaft(a, 4, 98, c, 1, "ar_wood")
    head(a, (8, 17), ((2, 19), (25, 19)), 22, ((10, 10), (16, 10)))
    pick = curve((7, 0), (8, -13), (26, -23)) + curve((26, -23), (18, -12), (18, 0))
    a.fill(shape(a, [(x, c + y) for x, y in pick]), "ar_steel", 1)
    path(a, [(x, c + y) for x, y in curve((7, 0), (8, -13), (26, -23))], "ar_edge", 0)
    path(a, [(x, c + y) for x, y in curve((25, -22), (18, -12), (18, 0))], "ar_steel", 2)
    rect(a, [5, c - 3, 20, c + 3], "ar_steel", 1), line(a, [(5, c - 3), (20, c - 3)], "ar_steel", 0), line(a, [(5, c + 3), (20, c + 3)], "ar_steel", 2)
    for x in (8, 17):
        disc(a, x, c, 1, "ar_gold", 1), a.put(x, c - 1, "ar_gold", 0)
    rect(a, [9, c + 8, 15, c + 9], "ar_gold", 1), line(a, [(9, c + 8), (15, c + 8)], "ar_gold", 0)
    bound(a, 52, 76, c, 1, "ar_red")
    for x in (50, 77):
        rect(a, [x, c - 2, x + 1, c + 2], "ar_gold", 1), a.put(x, c - 2, "ar_gold", 0)
    rect(a, [97, c - 2, 99, c + 2], "ar_steel", 1)


def claw_mark(a, cx, cy, mat):
    """Her claw print (the one from the coins), turned the way the banner hangs when the pole stands upright."""
    from lily_drack import CLAW
    rows = [r for r in CLAW.strip("\n").split("\n")]
    pix = [(x, y, ch) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch not in " ."]
    mx, my = (min(p[0] for p in pix) + max(p[0] for p in pix)) / 2, (min(p[1] for p in pix) + max(p[1] for p in pix)) / 2
    for x, y, _ in pix:
        for u in (0, 1):
            for v in (0, 1):
                a.put(int(cx + 2 * (y - my) + u), int(cy - 2 * (x - mx) + v), mat, 0 if u == 0 else 1)


def lay_cloth(a, b, c, wave):
    """The banner's cloth `b` onto the drawing: flat, or in the wind. It is fast at the crossbar; every row further down (a column of this
    drawing) lies further to the side, blown away from her, with the wave running down it, lit on one side of each swell."""
    x0, x1 = 49, 91
    if wave is None:
        for y, x in zip(*np.nonzero(b.mat != "")):
            a.put(x, y, b.mat[y, x], b.tone[y, x])
        return
    phase, amp = wave
    for x in range(x0, x1):
        d = (x - x0) / (x1 - x0)
        turn = 2 * math.pi * (d * 1.15 - phase)
        side = int(round(amp * d ** 0.7 * (0.45 + 0.75 * math.sin(turn))))
        lit = math.cos(turn) * min(1.0, amp / 3) * min(1.0, d * 3)
        for y in range(b.h):
            lift = d * (0.9 + 0.9 * math.sin(2 * math.pi * (y / 30 + phase))) * min(1.0, amp / 3)          # the hem ripples too
            sx = int(round(x + lift))
            if not (x0 <= sx < x1 and b.mat[y, sx] and 0 <= y + side < a.h):
                continue
            tone = int(b.tone[y, sx])
            if b.mat[y, sx] == "ar_red":                                              # (the gold keeps its own light, or her claw print blurs)
                tone = max(0, tone - 1) if lit > 0.72 else min(2, tone + 1) if lit < -0.72 else tone
            a.put(x, y + side, b.mat[y, sx], tone)


WAVE_FRAMES, WAVE_FPS, WAVE_AMPS = 8, 11, (4.6, 2.4)              # one wave; the two strengths: a gust, then a breeze


def standard_waves():
    """The whole standard with its banner in the wind: a sheet, one wave from left to right, a row per strength (the same size as its picture)."""
    fn, (w, h) = r_standard, (153, 53)
    rows = []
    for amp in WAVE_AMPS:
        row = []
        for k in range(WAVE_FRAMES):
            a = Art(w, h)
            fn(a, (k / WAVE_FRAMES, amp))
            row.append(a.render())
        rows.append(np.concatenate(row, axis=1))
    return np.concatenate(rows, axis=0)


def r_standard(a, wave=None):
    """The legion's standard as a great polearm: a gold dragon with raised wings where the eagle sat, a wreath, a red banner with her claw
    print. The banner's fringe is at the right on this drawing: it hangs down when she carries the pole upright. wave = (how far
    round one wave is, 0-1; how strongly it blows, art px): the cloth in the wind (standard_waves)."""
    c = a.h // 2
    shaft(a, 26, 146, c, 1, "ar_wood")
    for s in (-1, 1):                                                             # the wings, three feathers each
        for k, (x, d) in enumerate(((3, 15), (8, 17), (13, 15))):
            a.fill(shape(a, [(18, c + 2 * s), (x, c + d * s), (x + 5, c + (d - 2) * s), (23, c + 4 * s)]), "ar_gold", (0, 1, 2)[k] if s < 0 else (1, 2, 2)[k])
            path(a, [(18, c + 3 * s), (x + 4, c + (d - 2) * s)], "ar_gold", 3)
    a.fill(shape(a, [(1, c - 1), (5, c - 3), (9, c - 3), (12, c - 2), (18, c - 4), (24, c - 3), (24, c + 3), (18, c + 4), (12, c + 1), (8, c + 1), (4, c + 1), (1, c + 1)]), "ar_gold", 1)
    path(a, [(1, c - 1), (5, c - 3), (9, c - 3), (12, c - 2), (18, c - 4)], "ar_gold", 0), a.put(6, c - 1, "ar_red", 1), a.put(7, c - 1, "ar_red", 1)
    path(a, [(9, c - 3), (13, c - 6)], "ar_gold", 0)
    for x in (15, 18, 21):
        line(a, [(x, c - 1), (x, c + 2)], "ar_gold", 2)
    rect(a, [24, c - 6, 27, c + 6], "ar_gold", 1), line(a, [(24, c - 6), (24, c + 6)], "ar_gold", 0), line(a, [(27, c - 6), (27, c + 6)], "ar_gold", 2)
    ring = a.mask("ellipse", [29, c - 7, 43, c + 7]) & ~a.mask("ellipse", [32, c - 4, 40, c + 4])
    a.fill(ring, "ar_green")
    for k in range(12):
        t = k * math.pi / 6
        a.put(round(36 + 6 * math.cos(t)), round(c + 6 * math.sin(t)), "ar_green", 0)
        a.put(round(36 + 7.6 * math.cos(t + 0.25)), round(c + 7.6 * math.sin(t + 0.25)), "ar_green", 1)
    rect(a, [46, c - 22, 48, c + 22], "ar_wood", 1), line(a, [(46, c - 22), (46, c + 22)], "ar_wood", 0)              # the crossbar
    for s in (-1, 1):
        disc(a, 47, c + 23 * s, 2, "ar_gold", 1), a.put(46, c + 23 * s - 1, "ar_gold", 0)
    b = Art(a.w, a.h)                                                            # the cloth by itself, so that it can wave
    rect(b, [49, c - 19, 84, c + 19], "ar_red", 1)
    for y0, tone in ((-15, 0), (-14, 0), (-6, 2), (-5, 2), (5, 0), (12, 2), (13, 2), (18, 2), (19, 2)):                   # its folds
        line(b, [(49, c + y0), (84, c + y0)], "ar_red", tone)
    for box in ([51, c - 17, 51, c + 17], [81, c - 17, 81, c + 17], [51, c - 17, 81, c - 17], [51, c + 17, 81, c + 17]):
        rect(b, box, "ar_gold", 1)
    claw_mark(b, 66, c, "ar_gold")
    for y in range(-19, 20):                                                     # the fringe
        for x in range(85, 90 + (y % 3 == 0)):
            b.put(x, c + y, "ar_gold", 3 if y % 3 == 1 and x > 86 else 0 if y % 3 == 2 else 1)
    lay_cloth(a, b, c, wave)
    for y in range(-18, 19, 6):
        rect(a, [45, c + y - 1, 49, c + y], "ar_gold", 1), a.put(45, c + y - 1, "ar_gold", 0)
    bound(a, 100, 126, c, 1, "ar_red")
    for x in (98, 127):
        rect(a, [x, c - 2, x + 1, c + 2], "ar_gold", 1), a.put(x, c - 2, "ar_gold", 0)
    poly(a, [(146, c - 2), (151, c), (146, c + 2)], "ar_steel", 1)


def tall_shield(a):
    """The legion's tall curved shield: red, gold wings and lightning about an iron boss."""
    cx, cy, W, H = a.w // 2, a.h // 2, a.w // 2 - 1, a.h // 2 - 1
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    full = (dx <= W) & (dy <= H) & ~((dx > W - 3) & (dy > H - 3) & (np.hypot(dx - (W - 3), dy - (H - 3)) > 3.4))
    a.fill(full, "ar_gold", 1)
    for y, x in zip(*np.nonzero(full)):
        if dx[y, x] <= W - 2 and dy[y, x] <= H - 2:
            f = (x - cx) / W
            a.put(x, y, "ar_red", 0 if -0.62 < f < -0.38 else 2 if f > 0.55 else 1)
        else:
            a.put(x, y, "ar_gold", 0 if x < cx - W + 2 or y < cy - H + 2 else 2 if x > cx + W - 2 or y > cy + H - 2 else 1)
    for s in (-1, 1):
        line(a, [(cx, cy + 7 * s), (cx, cy + (H - 5) * s)], "ar_gold", 1)                                   # the spine
        a.put(cx, cy + (H - 4) * s, "ar_gold", 0)
        for t in (-1, 1):
            for k in range(4):                                                                               # the wings
                tip = (cx + t * (6 + 2 * k), cy + s * (26 - 4 * k))
                path(a, curve((cx + 3 * t, cy + s * (7 + k)), (cx + t * (6 + 2 * k), cy + s * (12 + k)), tip), "ar_gold", (0, 1, 1, 2)[k], 2 if k < 3 else 1)
            path(a, [(cx + 6 * t, cy + s * 2), (cx + 10 * t, cy + s * 5), (cx + 9 * t, cy + s * 2), (cx + 14 * t, cy + s * 5)], "ar_bone", 0)     # lightning
    rect(a, [cx - 5, cy - 6, cx + 5, cy + 6], "ar_steel", 1), line(a, [(cx - 5, cy - 6), (cx + 5, cy - 6)], "ar_steel", 0), line(a, [(cx - 5, cy + 6), (cx + 5, cy + 6)], "ar_steel", 2)
    for sx in (-4, 4):
        for sy in (-5, 5):
            a.put(cx + sx, cy + sy, "ar_steel", 3)
    disc(a, cx, cy, 3.4, "ar_steel", 2), disc(a, cx, cy, 2.2, "ar_steel", 1), a.put(cx - 1, cy - 1, "ar_edge", 0), a.put(cx, cy - 1, "ar_steel", 0), a.put(cx - 1, cy, "ar_steel", 0)


# ---- what hangs from a weapon: a part of its own, for the swinging the key swords' charms already do (lily_finds.HANGING) ------------
def ribbon(a):
    """Two tails of red cloth with gold hems, knotted at the top middle."""
    a.fill(shape(a, [(5, 1), (8, 1), (12, 13), (12, 17), (8, 17), (7, 10)]), "ar_red", 2)
    a.fill(shape(a, [(3, 1), (7, 1), (6, 12), (5, 21), (1, 21), (2, 11)]), "ar_red", 1)
    path(a, [(4, 2), (3, 12), (2, 19)], "ar_red", 0)
    line(a, [(1, 20), (5, 20)], "ar_gold", 1), line(a, [(8, 16), (12, 16)], "ar_gold", 2)
    rect(a, [3, 1, 8, 3], "ar_red", 1), line(a, [(3, 1), (8, 1)], "ar_red", 0)


def feathers(a):
    """Two raven feathers side by side on a red knot."""
    for x, y, tone in ((8, 13, 2), (3, 16, 1)):
        a.fill(shape(a, [(6, 2), (x + 2, 6), (x + 2, y - 2), (x, y), (x - 2, y - 3), (x - 2, 7)]), "ar_dark", tone)
        path(a, [(6, 3), (x, y - 2)], "ar_dark", 0)
    rect(a, [5, 1, 7, 2], "ar_red", 1)


HANGS = {"n_spear": ((44, 14), feathers, (13, 18), (6, 1)), "r_spatha": ((100, 18), ribbon, (15, 23), (5, 1))}


# letter + name, drawing, canvas, where her fist closes, tip up on the sheet, how she would hold it
NORSE = [
    ("N1  rune sword", n_sword, (83, 25), (66, 12), 35, "one hand, sword"),
    ("N2  broken-back knife", n_seax, (61, 13), (47, 6), 35, "one hand, dagger"),
    ("N3  bearded axe", n_axe, (63, 47), (40, 23), 35, "one hand, axe"),
    ("N4  short-handled hammer", n_hammer, (58, 41), (34, 20), 35, "one hand, mace"),
    ("N5  raven spear", n_spear, (118, 25), (72, 12), 25, "two hands, spear"),
    ("N6  long axe", n_long_axe, (117, 67), (76, 33), 40, "two hands"),
    ("N7  knotwork great axe", n_great_axe, (117, 61), (80, 30), 40, "great"),
    ("N8  dragon ship sword (invented)", n_wyrm_sword, (144, 47), (110, 23), 35, "great"),
    ("N9  round shield", round_shield, (55, 55), (27, 27), 0, "NEW KIND: shield"),
]
ROMAN = [
    ("R1  legion sword", r_gladius, (76, 21), (56, 10), 35, "one hand, sword"),
    ("R2  soldier's dagger", r_pugio, (58, 19), (45, 9), 35, "one hand, dagger"),
    ("R3  lion cleaver", r_cleaver, (65, 37), (44, 18), 35, "one hand, axe"),
    ("R4  ring sword", r_spatha, (108, 27), (85, 13), 35, "two hands, long sword"),
    ("R5  legion javelin", r_pilum, (122, 13), (76, 6), 25, "two hands, spear (could be thrown)"),
    ("R6  legion pick-axe", r_dolabra, (101, 49), (64, 24), 40, "two hands"),
    ("R7  dragon standard (invented)", r_standard, (153, 53), (113, 26), 60, "great, or a pole to plant"),
    ("R8  tall shield", tall_shield, (39, 67), (19, 33), 0, "NEW KIND: shield"),
]


def slanted(fn, w, h, k=0.62):
    """A shield as she carries it: turned mostly away from us. Only a stand-in for a drawing of its own."""
    a = lh.Art(w, h)
    fn(a)
    cols = [int((x + 0.5) / k) for x in range(int(w * k))]
    b = lh.Art(len(cols) + 5, h)
    b.mat[:, 1:1 + len(cols)], b.tone[:, 1:1 + len(cols)] = a.mat[:, cols], a.tone[:, cols]
    for y in range(h):                                                           # its thickness, on the side toward her
        xs = np.nonzero(b.mat[y])[0]
        if len(xs):
            for d in (1, 2):
                b.put(xs.max() + d if d == 1 else xs.max() + 1, y, b.mat[y, xs.max()], 2)
    return b.render()


def with_shield(shield, sword=None):
    """Shield on the far arm, held ahead of her, a one-handed weapon in the near hand."""
    import lily_finds as lf
    if sword is None:
        a = lh.Art(58, 27)
        import lily_basic as lba
        lba.sword_steel(a)
        sword = a.render(), (46, 13)
    import lily_bow as lb
    body = lb.body_frame(False)
    keep = lb.body_frame
    wide = np.zeros((body.shape[0], body.shape[1], 4), dtype=np.uint8)
    over(wide, body, 0, 0)
    sh = lb.shoulder()
    over(wide, shield, int(sh[0]) - 24 - shield.shape[1] // 2, int(sh[1]) + 13 - shield.shape[0] // 2)
    lb.body_frame = lambda *_a, **_k: wide
    try:
        return lf.in_hand(sword[0], sword[1], 62)
    finally:
        lb.body_frame = keep


def panel(title, items, wide=1500):
    import lily_finds as lf
    K, KH, gap = 4, 3, 28
    cells = []
    for name, fn, (w, h), at, deg, note in items:
        px, chain = drawn(fn, w, h)(), None
        if fn.__name__ in HANGS:
            where, hang, size, top = HANGS[fn.__name__]
            chain = where, drawn(hang, *size)(), top
        if "shield" in note:
            held = with_shield(slanted(fn, w, h))
        else:
            held = lf.in_hand(px, at, deg, chain)
        if chain:
            cx, cy = chain[0][0] - chain[2][0], chain[0][1] - chain[2][1]
            left = max(0, -cx)
            tall = np.zeros((max(h + 24, cy + chain[1].shape[0]), left + w + 12, 4), dtype=np.uint8)
            over(tall, chain[1], left + cx, cy)
            over(tall, px, left, 0)
            px = tall
        cells.append((name, note, big(px, K), big(held, KH)))
    rows, row, x = [], [], gap
    for cell in cells:
        w = max(cell[2].shape[1] + 12 + cell[3].shape[1], 220)
        if row and x + w + gap > wide:
            rows.append(row)
            row, x = [], gap
        row.append((x, cell))
        x += w + gap
    rows.append(row)
    height = 50 + sum(max(max(c[2].shape[0], c[3].shape[0]) for _, c in r) + 34 + gap for r in rows)
    img = np.zeros((height, wide, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    labels, y = [(gap, 14, title)], 44
    for r in rows:
        tall = max(max(c[2].shape[0], c[3].shape[0]) for _, c in r)
        for x, (name, note, b, held) in r:
            labels += [(x, y, name), (x, y + 13, note)]
            over(img, b, x, y + 32 + (tall - b.shape[0]) // 2)
            over(img, held, x + b.shape[1] + 12, y + 32 + tall - held.shape[0])
        y += tall + 34 + gap
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for lx, ly, text in labels:
        d.text((lx, ly), text, fill=(236, 226, 207, 255))
    return im


def main(out):
    os.makedirs(out, exist_ok=True)
    parts = [panel("NORSE ARSENAL, draft  (four times art size, then in her hand)", NORSE), panel("ROMAN ARSENAL, draft", ROMAN)]
    for name, im in zip(("norse", "roman"), parts):
        im.save(os.path.join(out, name + ".png"))
        print(name, im.size)
    whole = Image.new("RGBA", (parts[0].width, sum(p.height for p in parts)))
    y = 0
    for p in parts:
        whole.paste(p, (0, y))
        y += p.height
    whole.save(os.path.join(out, "sheet.png"))


if __name__ == "__main__":
    main(sys.argv[1])
