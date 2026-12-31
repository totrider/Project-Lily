"""The second batch of swords drawn again after the user's own pictures (2026-12-31): the great fairy sword, the hero's sword and the swords
of light. In the game: the fairy sword, the hero's sword, the god's copy (its ring pulses: lily_lit.py) and the joined twins. All were measured on the pictures, turned level (tip left).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
import lily_redraws                                                                    # (its colours)
from lily_finds import E, L, P, R

lf.M.update({                                                                           # light, base, shade, line
    "hblade": ("ffffff", "c9d8e6", "8fa3ba", "2c3850"),
    "hflat": ("bfe2f0", "88bfda", "5590b4", "2c3850"),
    "hblue": ("8880f0", "4a42b4", "2a2474", "120e38"),
    "hwrap": ("8ce0ba", "3c9c78", "1f5e4a", "120e38"),
    "hgold": ("ffe58a", "eda92c", "a9681a", "4a2a0c"),
    "fpurp": ("d79bff", "8c45d6", "4f2390", "220c48"),
    "fpink": ("f6c0ff", "d884f0", "a552c8", "3a1458"),
    "fred": ("f0643a", "cf3418", "8e2412", "3e0c0a"),
    "fgreen": ("b4ffc8", "46dc7c", "1f9a4c", "0a3c20"),
    "frose": ("1c5a34", "0c2c1c", "06160e", "06160e"),
    "fleaf": ("9ac23c", "557c1c", "2f4a12", "142208"),
    "mred": ("ff7a7a", "d42c40", "8c1a2c", "3c0812"),
    "mdark": ("9a5a50", "6a3830", "46231f", "240e10"),
    "mline": ("ffffff", "bdeef2", "7fc0cc", "3c0812"),
    "mgear": ("8a8e98", "4a4c56", "2a2b34", "14141c"),
    "mbeam": ("ffffff", "8fe0ff", "3f9cf0", "2458c8"),
    "mwine": ("d86a68", "a03038", "661c26", "2c0a12"),
    "tice": ("ffffff", "c4eefa", "8cc6e2", "3c78a8"),
    "tedge": ("e2f6ff", "9cc6e8", "6694c4", "2c5488"),
    "zsteel": ("b8bccc", "6c7086", "42445a", "14141e"),
    "zdark": ("5c5a74", "34324a", "201e30", "0c0a14"),
    "zred": ("b04458", "701e34", "46101f", "1c060e"),
    "zbone": ("b9b4b0", "85807f", "575358", "1c1a20"),
    "zcoral": ("c04a50", "86242e", "56141e", "22080e"),
    "zsheen": ("a8c8ff", "5a86d8", "3a4f9c", "141a34"),
    "zcyan": ("e8ffff", "7fe4e4", "3aa0a8", "123c48"),
    "nblade": ("dcd6da", "a49ea6", "726c78", "2a2630"),
    "nred": ("e08aa0", "b0506c", "7c3048", "2a2630"),
    "nteal": ("8fd0c4", "4c8c86", "2c5a5a", "0e2628"),
})


def lit(a, pts, mat, top=0, base=1, low=2):
    """A flat facet with a lit upper edge and a shaded lower one."""
    m = a.mask("poly", pts)
    a.fill(m, mat, base)
    ys, xs = np.nonzero(m)
    for x in np.unique(xs):
        col = ys[xs == x]
        if top is not None:
            a.tone[col.min(), x] = top
        if low is not None and len(col) > 2:
            a.tone[col.max(), x] = low


def sides(c, pts):
    """The points as they are and mirrored about the grip row."""
    return [(s, [(x, c + s * y) for x, y in pts]) for s in (-1, 1)]


def hero_sword(a):
    """The hero's sword: a broad bevelled blade with a flat down its middle, a leaf-shaped point, a heavy block before the guard, wings of three
    long feathers swept forward, a gold stone, a grip bound with a green band. Broader than the original's true proportions: at her size
    those looked thin and weak (the user)."""
    c = 17
    half = lambda x: 0 if x < 3 else 1 if x < 5 else 2 if x < 8 else 3 if x < 52 else 4 if x < 54 else 5 if x < 58 else 4 if x < 59 else 3 if x < 60 else 2
    for x in range(1, 63):
        h = half(x)
        for y in range(-h, h + 1):
            a.put(x, c + y, "hblade", 0 if y < 0 and y <= -h + (1 if h == 5 else 0) else 2 if y == h or (h > 2 and y == h - 1 and x > 8) else 1)
    L(a, [(1, c), (11, c)], "hblade", 0), L(a, [(5, c + 1), (10, c + 1)], "hblade", 2)      # the ridge of the point: lit above, dark below
    for x in range(10, 63):                                                            # the flat, running to a point toward the tip
        for y in (-1, 0, 1):
            if abs(y) <= x - 11:
                a.put(x, c + y, "hflat", 0 if y < 0 else 1)
    for x, y in ((53, 0), (54, -1), (54, 0), (54, 1), (55, -2), (56, -3), (56, -2), (56, -1), (55, 2), (56, 1), (56, 2), (56, 3)):      # three triangles, pointing down the blade
        a.put(x, c + y, "hflat", 2)
    for x in range(63, 77):                                                            # the hilt: two shoulders that close in on the grip
        h = 3 if x < 72 else 2
        for y in range(-h, h + 1):
            a.put(x, c + y, "hblue", 0 if y == -h else 2 if y >= h - 1 else 1)
    wing = ("...o..........",                                                          # traced from the front view, x from 63, from the tip down to the hilt:
            "...oo.........",                                                          # o the outer edge, L a bright ridge, b face, d groove
            "...bboo.......",
            "....bbbo......",
            "....LLbbo.....",
            "....ddLbbo....",
            ".....bdLbbo...",
            ".....LLdLbbooo",
            "......dLdLbbb.",
            ".......ddLbbd.",
            "......Lbbbd...",
            ".....Lbbbdd...")
    for s in (-1, 1):
        up = s < 0
        for row, line in enumerate(wing):
            for k, ch in enumerate(line):
                if ch != ".":
                    a.put(63 + k, c + s * (14 - row), "hblue", {"o": 0 if up else 2, "L": 0, "b": 1, "d": 2}[ch])
        for x in (63, 64):
            for y in (2, 3):
                a.put(x, c + s * y, "hgold", (0 if x == 63 else 1) if up else (1 if x == 63 else 2))
    R(a, [63, c - 1, 64, c + 1], "hflat", 1), a.put(65, c, "hflat", 1)                    # the blade's round end between the shoulders
    for y, x0, x1 in ((-2, 69, 70), (-1, 68, 71), (0, 66, 72), (1, 68, 71), (2, 69, 70)):        # the stone, cut to a ridge
        for x in range(x0, x1 + 1):
            a.put(x, c + y, "hgold", 0 if y < 0 and x < 71 else 2 if y > 0 and x > 68 else 1)
    for x, h in ((76, 3), (77, 4), (78, 4), (79, 3), (93, 2), (94, 3), (95, 3), (96, 2), (97, 1), (98, 1), (99, 1)):      # the collar and the pommel
        for y in range(-h, h + 1):
            a.put(x, c + y, "hblue", 0 if y <= -h + (1 if h > 3 else 0) else 2 if y >= h - 1 or x in (79, 96) else 1)
    for x in range(80, 93):                                                            # the grip, a green band wound round it
        for y in (-1, 0, 1):
            a.put(x, c + y, "hwrap" if (x + y) % 4 < 2 else "hblue", 0 if y < 0 else 1 if y == 0 else 2)


def cut(a, pts, kind="line"):
    """An opening: one sees through the drawing here."""
    a.mat[a.mask(kind, pts)] = ""


def rose(a, x, y):
    """A black rose, seen from above."""
    for row, s in enumerate((".###.", "#o#o#", "##o##", "#o##.", ".##..")):
        for k, ch in enumerate(s):
            if ch != ".":
                a.put(x + k - 2, y + row - 2, "frose", 0 if ch == "o" else 1)


def fairy_sword(a):
    """A great blade cut like a jewel: a violet point, red flanks broadest before the middle, a green pane with black roses, violet running
    down into a waist, petals and leaves for a guard, a square stalk for a grip."""
    c = 14
    out = [(1, 0), (10, 5), (36, 7), (66, 5.4), (72, 3), (82, 4)]
    top = [(x, c - y) for x, y in out]
    low = [(x, c + y) for x, y in reversed(out)]
    P(a, top + low, "fpurp", 1)
    for x in range(16, 60):                                                            # the red flanks, lit before the ridge and darker behind it
        h = int(round(float(np.interp(x, [10, 36, 66], [5, 7, 5]))))
        for y in range(-h - 1, h + 2):
            if abs(y) > h:
                a.mat[c + y, x] = ""
            elif abs(y) > 3:
                a.put(x, c + y, "fred", (0 if x < 37 or y == -h else 1) if y < 0 else (1 if x < 37 and y < h else 2))
    P(a, [(1, c), (10, c - 5), (17, c - 5), (15, c)], "fpurp", 1), P(a, [(1, c), (10, c + 5), (17, c + 5), (15, c)], "fpink", 2)
    P(a, [(1, c), (10, c - 5), (12, c - 1)], "fpurp", 2), P(a, [(1, c), (10, c + 5), (12, c + 1)], "fpurp", 1)
    L(a, [(3, c - 1), (10, c - 5), (17, c - 5)], "fpurp", 0), L(a, [(8, c), (15, c)], "fpink", 0)
    P(a, [(15, c), (18, c - 3), (57, c - 3), (60, c), (57, c + 3), (18, c + 3)], "fgreen", 1)          # the pane
    L(a, [(18, c - 3), (57, c - 3)], "fgreen", 0), L(a, [(18, c + 3), (57, c + 3)], "fgreen", 2), L(a, [(15, c), (18, c - 3)], "fgreen", 0), L(a, [(57, c - 3), (60, c)], "fgreen", 0)
    for x in range(28, 48):                                                            # it is dark in the middle, with a ring of thorns
        for y in range(-3, 4):
            if abs(x - 38) + abs(y) * 0.8 < 9 and (abs(x - 38) < 5 or (x + y) % 2):
                a.put(x, c + y, "fgreen", 2)
    for pts in ([(35, c - 2), (37, c - 3), (40, c - 3), (42, c - 2)], [(35, c + 2), (37, c + 3), (40, c + 3), (42, c + 2)]):
        L(a, pts, "frose", 1)
    R(a, [37, c - 1, 40, c + 1], "frose", 0), a.put(37, c, "frose", 1), a.put(40, c, "frose", 1)
    for x, y in ((28, -2), (30, 1), (32, -1), (45, 1), (47, -1), (49, 2)):               # tendrils
        a.put(x, c + y, "frose", 0)
    rose(a, 23, c), rose(a, 53, c)
    P(a, [(58, c - 5), (66, c - 5), (71, c - 3), (71, c), (62, c), (59, c - 3)], "fpink", 1), P(a, [(58, c + 5), (66, c + 5), (71, c + 3), (71, c), (62, c), (59, c + 3)], "fpurp", 1)
    L(a, [(58, c - 5), (66, c - 5), (71, c - 3)], "fpink", 0), L(a, [(62, c), (70, c)], "fpink", 0), L(a, [(60, c + 4), (66, c + 5), (71, c + 3)], "fpurp", 2)
    P(a, [(71, c - 2), (82, c - 4), (85, c), (82, c + 4), (71, c + 2)], "fpurp", 1), L(a, [(71, c - 2), (82, c - 4)], "fpurp", 0), L(a, [(73, c), (83, c)], "fpink", 0), L(a, [(71, c + 2), (82, c + 4)], "fpurp", 2)
    for s in (-1, 1):
        t = 0 if s < 0 else 1
        P(a, [(84, c + s), (89, c + s), (87, c + s * 4), (87, c + s * 7), (85, c + s * 6), (84, c + s * 3)], "fleaf", 1)       # a leaf, its end turned red
        L(a, [(85, c + s * 6), (85, c + s * 8), (91, c + s * 10)], "fleaf", t), L(a, [(87, c + s * 7), (89, c + s * 9)], "fleaf", 1), a.put(91, c + s * 10, "fred", 1), a.put(90, c + s * 10, "fred", 0), L(a, [(83, c + s * 5), (83, c + s * 12)], "fpurp", 3)
        P(a, [(79, c + s * 3), (76, c + s * 8), (78, c + s * 8), (82, c + s * 13), (82, c + s * 3)], "fpurp", 1)                   # a petal
        L(a, [(78, c + s * 4), (76, c + s * 8)], "fpink", t), L(a, [(79, c + s * 9), (82, c + s * 13)], "fpurp", 0), L(a, [(82, c + s * 4), (82, c + s * 11)], "fpurp", 2)
    P(a, [(82, c), (86, c - 2), (88, c), (86, c + 2)], "fleaf", 2)
    R(a, [88, c - 1, 107, c + 1], "fleaf", 1), L(a, [(88, c - 1), (107, c - 1)], "fleaf", 0), L(a, [(88, c + 1), (107, c + 1)], "fleaf", 2)
    for x in (91, 96, 101, 105):
        a.put(x, c, "fleaf", 2), a.put(x + 1, c - 1, "fleaf", 1)
    P(a, [(107, c - 2), (109, c - 2), (112, c), (109, c + 2), (107, c + 2)], "fleaf", 2), L(a, [(107, c - 2), (109, c - 2), (111, c)], "fleaf", 1)


def ring(a, x, y, r, w, mat, light="mline", hole=True):
    """The ring of glass: a band of the sword's own colour with a bright line inside it. hole = one looks through it."""
    E(a, [x - r, y - r, x + r, y + r], mat, 1)
    for k in range(80):
        t = k / 80 * math.tau
        px, py = x + math.cos(t) * r, y + math.sin(t) * r
        a.put(int(round(px)), int(round(py)), mat, 0 if math.sin(t) < -0.3 else 2 if math.sin(t) > 0.4 else 1)
    E(a, [x - r + 1, y - r + 1, x + r - 1, y + r - 1], light, 1)
    for k in range(60):
        t = k / 60 * math.tau
        if math.cos(t + 2.4) > 0.3:
            a.put(int(round(x + math.cos(t) * (r - 1))), int(round(y + math.sin(t) * (r - 1))), light, 0)
    E(a, [x - r + w, y - r + w, x + r - w, y + r - w], mat, 2)
    m = a.mask("ellipse", [x - r + w + 1, y - r + w + 1, x + r - w - 1, y + r - w - 1])
    a.mat[m] = ""
    if not hole:
        a.fill(m, "mbeam", 1)
        ys, xs = np.nonzero(m)
        for yy, xx in zip(ys, xs):
            a.tone[yy, xx] = 0 if (xx - x) + (yy - y) < -2 else 1


def light_grip(a, x0, x1, c):
    """The long bar of the grip with its bright line, a trigger under it, a small ring at its end."""
    R(a, [x0, c - 1, x1, c + 1], "mred", 1)
    L(a, [(x0, c - 1), (x1, c - 1)], "mred", 0), L(a, [(x0, c), (x1, c)], "mline", 1), L(a, [(x0, c + 1), (x1, c + 1)], "mred", 2)
    P(a, [(x0 + 1, c + 2), (x0 + 3, c + 2), (x0 + 3, c + 4)], "mred", 2)
    P(a, [(x1 - 1, c - 1), (x1 + 2, c - 1), (x1 + 4, c + 2), (x1 + 2, c + 5), (x1, c + 5), (x1 - 1, c + 3)], "mred", 1)
    L(a, [(x1 - 1, c - 1), (x1 + 2, c - 1), (x1 + 4, c + 2)], "mred", 0), L(a, [(x1, c + 5), (x1 + 2, c + 5)], "mred", 2)
    for x, y in ((0, 1), (1, 0), (2, 1), (2, 2), (2, 3), (1, 4), (0, 3)):
        a.put(x1 + x, c + y, "mline", 1)
    a.mat[c + 1:c + 4, x1 + 1] = ""


def light_off(a):
    """Shut: a long curved keel closed over the slim back of the sword, dark gear showing in two gaps, bright lines, the ring, the grip off the
    blade's own line."""
    c = 9                                                                              # the row of the reference's level line
    P(a, [(1, c), (4, c - 1), (32, c - 1), (34, c - 2), (46, c - 2), (50, c - 4), (54, c - 6), (59, c - 6), (64, c - 5), (64, c + 5), (50, c + 5), (46, c + 4), (8, c + 4), (3, c + 3)], "mred", 1)
    L(a, [(4, c - 1), (32, c - 1), (34, c - 2), (46, c - 2), (50, c - 4)], "mred", 0)
    L(a, [(6, c + 1), (32, c + 1)], "mred", 2), L(a, [(34, c), (46, c)], "mred", 2)
    P(a, [(1, c), (4, c), (7, c + 4), (12, c + 5), (43, c + 5), (49, c + 8), (54, c + 10), (58, c + 10), (62, c + 7), (64, c + 9), (61, c + 12), (55, c + 13), (50, c + 11), (43, c + 7), (10, c + 7), (5, c + 5)], "mdark", 1)     # the keel
    L(a, [(4, c + 3), (8, c + 5), (12, c + 6), (43, c + 6), (49, c + 9), (54, c + 11), (59, c + 11)], "mred", 1)
    L(a, [(10, c + 7), (43, c + 7), (50, c + 11), (55, c + 13)], "mdark", 2)
    L(a, [(1, c), (3, c + 2)], "mgear", 1), a.put(2, c, "mgear", 2)
    L(a, [(5, c), (6, c + 2), (9, c + 4), (43, c + 4), (48, c + 7), (52, c + 9)], "mline", 1), L(a, [(12, c + 4), (30, c + 4)], "mline", 0)      # the long bright line over the keel
    L(a, [(12, c - 1), (13, c + 1), (16, c + 2), (19, c + 2)], "mline", 1), L(a, [(29, c), (33, c), (34, c - 1)], "mline", 1), L(a, [(42, c - 1), (48, c - 1)], "mline", 0)
    for x0, x1 in ((20, 26), (39, 45)):                                                # the gaps with the gear in them
        P(a, [(x0, c + 2), (x0 + 2, c + 1), (x1 - 1, c + 1), (x1, c + 2), (x1 - 2, c + 3), (x0 + 1, c + 3)], "mgear", 2)
        for x in range(x0 + 2, x1 - 1, 2):
            a.put(x, c + 2, "mgear", 0), a.put(x, c + 1, "mgear", 1)
    ring(a, 55, c + 2, 7, 2, "mred")
    P(a, [(61, c - 5), (66, c - 5), (68, c - 4), (66, c + 1), (64, c + 4), (62, c + 3), (63, c - 1)], "mred", 1), L(a, [(61, c - 5), (66, c - 5)], "mred", 0), L(a, [(66, c), (64, c + 4)], "mred", 2)
    L(a, [(62, c - 3), (68, c - 3)], "mline", 1)
    light_grip(a, 67, 81, c - 3)


def light_on(a):
    """Awake: keel and back sprung apart like jaws, a beam of light between them."""
    c = 16
    top = lambda x: 4.5 * min(1.0, math.sqrt(max(0.0, (x - 1) / 22)))
    for x in range(1, 88):                                                             # the beam, brightest along its middle
        h = top(x)
        for y in range(-int(round(h)), int(round(h)) + 1):
            v = abs(y) / max(1.0, h)
            a.put(x, c + y, "mbeam", 2 if v > 0.78 else 1 if v > 0.34 or x < 6 else 0)
    # the back, below... above the beam lies the slim half with the grip's side, under it the heavy keel
    P(a, [(56, c - 5), (59, c - 7), (73, c - 7), (75, c - 8), (86, c - 8), (90, c - 6), (90, c - 4), (86, c - 4), (80, c - 5), (74, c - 4), (69, c - 5), (60, c - 5)], "mred", 1)
    L(a, [(59, c - 7), (73, c - 7), (75, c - 8), (86, c - 8)], "mred", 0), L(a, [(60, c - 5), (69, c - 5)], "mline", 1), L(a, [(76, c - 6), (86, c - 6)], "mline", 1)
    P(a, [(60, c + 5), (62, c + 8), (66, c + 10), (71, c + 11), (90, c + 11), (96, c + 14), (101, c + 16), (106, c + 15), (109, c + 12), (107, c + 11), (103, c + 12), (99, c + 11), (94, c + 8), (90, c + 7), (74, c + 7), (68, c + 5)], "mred", 1)
    L(a, [(62, c + 8), (66, c + 10), (71, c + 11), (90, c + 11), (96, c + 14), (101, c + 16), (105, c + 15)], "mdark", 1), L(a, [(63, c + 7), (67, c + 9), (90, c + 9), (96, c + 12), (102, c + 14)], "mline", 1)
    L(a, [(60, c + 5), (68, c + 5)], "mred", 0)
    for x in (64, 70, 79, 84):                                                         # the gear that held them
        R(a, [x, c - 4, x + 1, c - 4], "mgear", 1)
    for x in (73, 78, 84):
        R(a, [x, c + 6, x + 2, c + 6], "mgear", 1), a.put(x, c + 6, "mgear", 0)
    P(a, [(88, c - 6), (92, c - 8), (98, c - 8), (104, c - 7), (106, c - 6), (103, c), (99, c + 6), (90, c + 6)], "mred", 1), L(a, [(92, c - 8), (98, c - 8), (105, c - 7)], "mred", 0)
    P(a, [(84, c - 8), (88, c - 10), (92, c - 11), (97, c - 11), (97, c - 10), (92, c - 9), (88, c - 7)], "mred", 1), L(a, [(84, c - 8), (88, c - 10), (92, c - 11), (97, c - 11)], "mred", 0)
    ring(a, 94, c, 7, 2, "mred", hole=False)
    P(a, [(101, c - 5), (106, c - 6), (104, c), (102, c + 4), (101, c + 2)], "mred", 1), L(a, [(104, c), (102, c + 4)], "mred", 2), L(a, [(100, c - 5), (106, c - 5)], "mline", 1)
    light_grip(a, 105, 119, c - 5)


def light_two(a):
    """The second stage: a deep red leaf split along its length, the keel a hooked sickle that ends in a fin under the grip, another fin over
    the ring, panes of light down the middle."""
    c = 11
    P(a, [(11, c - 1), (16, c - 3), (45, c - 3), (54, c - 5), (62, c - 9), (72, c - 9), (74, c + 6), (60, c + 6), (50, c + 3), (32, c + 3), (18, c + 2)], "mwine", 1)
    P(a, [(1, c), (9, c), (12, c + 2), (18, c + 4), (32, c + 4), (36, c + 3), (46, c + 5), (56, c + 9), (66, c + 10), (76, c + 10), (81, c + 8), (86, c + 10), (76, c + 14), (67, c + 15), (58, c + 13), (48, c + 9), (38, c + 7), (14, c + 6), (6, c + 4)], "mwine", 1)      # the keel
    L(a, [(1, c), (9, c), (12, c + 2), (18, c + 4), (32, c + 4)], "mwine", 0), L(a, [(6, c + 4), (14, c + 6), (38, c + 7), (48, c + 9), (58, c + 13), (67, c + 15), (76, c + 14), (85, c + 10)], "mwine", 2)
    L(a, [(16, c - 3), (45, c - 3), (54, c - 5)], "mwine", 0), L(a, [(16, c + 1), (30, c + 2)], "mwine", 2)
    P(a, [(45, c - 4), (56, c - 7), (66, c - 9), (74, c - 9), (71, c - 5), (62, c - 5), (52, c - 2), (47, c - 2)], "mwine", 1)      # the fin over the ring
    L(a, [(45, c - 4), (56, c - 7), (66, c - 9), (74, c - 9)], "mwine", 0), L(a, [(47, c - 2), (52, c - 2), (60, c - 5)], "mwine", 2)
    cut(a, [(9, c - 1), (12, c + 1), (17, c + 3), (31, c + 3)]), cut(a, [(4, c - 1), (10, c - 1)])
    L(a, [(17, c), (56, c)], "mgear", 1)                                               # the dark slot, three panes of light in it
    for x0, x1 in ((22, 28), (36, 41), (49, 55)):
        P(a, [(x0, c), (x0 + 1, c - 1), (x1 - 1, c - 1), (x1, c), (x1 - 1, c + 1), (x0 + 1, c + 1)], "mline", 1), L(a, [(x0 + 1, c - 1), (x1 - 2, c - 1)], "mline", 0)
    L(a, [(40, c + 4), (48, c + 5), (56, c + 8), (62, c + 9), (67, c + 9)], "mline", 1), L(a, [(56, c + 1), (58, c + 5), (61, c + 9)], "mline", 2)
    ring(a, 66, c + 1, 7, 2, "mwine")
    P(a, [(71, c - 6), (76, c - 6), (78, c - 4), (76, c), (75, c + 4), (73, c + 3), (74, c - 1)], "mwine", 1), L(a, [(71, c - 6), (76, c - 6)], "mwine", 0), L(a, [(76, c), (75, c + 4)], "mwine", 2)
    lf.hbar(a, 77, 99, c - 3, 1, "mwine")
    P(a, [(78, c - 1), (80, c - 1), (79, c + 1)], "mwine", 2)
    E(a, [99, c - 4, 105, c + 2], "mwine", 1), L(a, [(100, c - 4), (103, c - 4)], "mwine", 0), L(a, [(101, c + 2), (103, c + 2)], "mwine", 2)
    for x, y in ((101, -2), (102, -2), (103, -1), (102, 0), (101, 0), (101, -1)):
        a.put(x, c + y, "mline", 1)
    a.put(102, c - 1, "mgear", 2)


def light_true(a):
    """The third stage: all light. A long leaf with barbs down both sides, a hollow point, a clear ring between two great swept fins, an
    anchor of light at the grip's end. The same on both sides of its line."""
    c = 14
    out = [(1, 0), (6, 3), (13, 5), (16, 5), (17, 4), (28, 4), (40, 4), (50, 6), (56, 5), (66, 6), (70, 7), (80, 6), (84, 3), (92, 1)]
    P(a, [(x, c - y) for x, y in out] + [(x, c + y) for x, y in reversed(out)], "tice", 1)
    for s in (-1, 1):
        t = 0 if s < 0 else 2
        L(a, [(x, c + s * y) for x, y in out[:7]], "tedge", 1 if s < 0 else 2), L(a, [(2, c + s), (6, c + s * 3), (13, c + s * 5)], "tedge", 0 if s < 0 else 1)
        P(a, [(22, c + s * 4), (30, c + s * 7), (30, c + s * 5), (28, c + s * 3)], "tedge", 1), L(a, [(22, c + s * 4), (30, c + s * 7)], "tedge", 0 if s < 0 else 2)      # the small barb
        P(a, [(36, c + s * 4), (46, c + s * 7), (54, c + s * 10), (54, c + s * 8), (51, c + s * 7), (54, c + s * 6), (44, c + s * 4)], "tedge", 1)      # the long one
        L(a, [(36, c + s * 4), (46, c + s * 7), (54, c + s * 10)], "tedge", 0 if s < 0 else 2)
        P(a, [(56, c + s * 6), (66, c + s * 10), (66, c + s * 6), (62, c + s * 5)], "tedge", 1), L(a, [(56, c + s * 6), (66, c + s * 10)], "tedge", 0 if s < 0 else 2)
        # the great fin: over the ring and back along the grip
        P(a, [(67, c + s * 11), (74, c + s * 12), (75, c + s * 13), (81, c + s * 12), (87, c + s * 9), (92, c + s * 8), (97, c + s * 10), (97, c + s * 6), (90, c + s * 6), (84, c + s * 7), (79, c + s * 8), (72, c + s * 8)], "tedge", 1)
        L(a, [(67, c + s * 11), (74, c + s * 12), (75, c + s * 13), (81, c + s * 12), (87, c + s * 9), (92, c + s * 8), (97, c + s * 10)], "tedge", 0 if s < 0 else 1)
        L(a, [(72, c + s * 8), (79, c + s * 8), (84, c + s * 7), (90, c + s * 6), (97, c + s * 6)], "tedge", 2)
        L(a, [(20, c + s * 2), (36, c + s * 2), (50, c + s * 4), (62, c + s * 4)], "tice", 0), L(a, [(40, c + s), (58, c + s * 2)], "tedge", 0)
    L(a, [(10, c), (66, c)], "tice", 0)
    P(a, [(5, c), (7, c - 1), (9, c), (7, c + 1)], "tedge", 2)                         # the hollow in the point
    ring(a, 77, c, 7, 1, "tedge", light="tice")
    for s in (-1, 1):
        cut(a, [(84, c + s * 6), (86, c + s * 6), (86, c + s * 4), (84, c + s * 4)], "poly"), cut(a, [(67, c + s * 7), (69, c + s * 7), (67, c + s * 10)], "poly")
        for x in (72, 77, 82):
            cut(a, [(x, c + s * 8), (x + 1, c + s * 8)])
        cut(a, [(52, c + s * 7), (54, c + s * 7)]), cut(a, [(29, c + s * 5), (30, c + s * 5)])
    cut(a, [(6, c), (8, c)])
    m = a.mask("ellipse", [73, c - 4, 81, c + 4])
    a.fill(m, "tice", 0)
    for x, y in ((74, 2), (75, 3), (76, 3), (80, 1), (79, 2)):
        a.put(x, c + y, "tice", 1)
    P(a, [(84, c - 3), (94, c - 1), (94, c + 1), (84, c + 3)], "tedge", 1), L(a, [(84, c - 3), (94, c - 1)], "tedge", 0), L(a, [(84, c + 3), (94, c + 1)], "tedge", 2), L(a, [(85, c), (93, c)], "tedge", 2)
    R(a, [94, c - 2, 95, c + 2], "tedge", 2), a.put(94, c - 2, "tedge", 0)
    R(a, [96, c - 2, 99, c + 2], "tedge", 1), L(a, [(96, c - 2), (99, c - 2)], "tedge", 0)
    lf.hbar(a, 99, 113, c, 1, "tedge")
    P(a, [(112, c - 5), (114, c - 6), (120, c - 3), (123, c), (120, c + 3), (114, c + 6), (112, c + 5), (114, c + 2), (112, c), (114, c - 2)], "tedge", 1)
    L(a, [(112, c - 5), (114, c - 6), (120, c - 3), (122, c)], "tedge", 0), L(a, [(112, c + 5), (114, c + 6), (120, c + 3)], "tedge", 2)
    a.put(116, c, "tice", 0), a.put(117, c, "tice", 0), a.put(116, c - 1, "tice", 1), a.put(116, c + 1, "tice", 1)


def stroke(px, pts, r0, r1, mat, knots=()):
    """A limb that grows out of something: a smooth curve through pts, r0 thick at its root and r1 at its tip, lit from above. Where it is thick
    it has a dark edge of its own colour, where it runs thin it has none, so a fine end stays fine. knots = (where 0-1, how much thicker)."""
    light, base, shade, line = [np.array([int(v[i:i + 2], 16) for i in (0, 2, 4)] + [255], np.uint8) for v in lf.M[mat]]
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    way = []
    for i in range(1, len(p) - 2):                                                     # a curve through every point
        for t in np.linspace(0, 1, 24, endpoint=False):
            way.append(0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t
                              + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    way = np.array(way + [p[-1]])
    u = np.linspace(0, 1, len(way))
    r = r0 + (r1 - r0) * u
    for at, more in knots:
        r = r + more * np.exp(-((u - at) / 0.07) ** 2)
    x0, y0 = np.floor(way.min(0) - 3).astype(int)
    x1, y1 = np.ceil(way.max(0) + 4).astype(int)
    for y in range(max(0, y0), min(px.shape[0], y1)):
        for x in range(max(0, x0), min(px.shape[1], x1)):
            d = np.hypot(way[:, 0] - x, way[:, 1] - y) - r
            k = int(d.argmin())
            if d[k] <= 0:
                n = y - way[k, 1]
                px[y, x] = light if n < -0.25 * r[k] or (r[k] < 0.8 and u[k] < 0.8) else shade if n > 0.45 * r[k] else base
            elif d[k] <= 0.95 and r[k] > 0.72 and px[y, x, 3] == 0:
                px[y, x] = line


def light_dark(a, glow=0.5):
    """A god's copy: black steel with a dark red core, a barbed spearhead set with sea-green light, bone ribs curving out of the blade under two
    hooked wings, red coral growing along the steel wings, and the ring, full of pale light, held by red thorns. glow 0-1 = how strong that light
    is: its white heart widens and it shines a little on the metal round it."""
    c = 29
    at = lambda s, pts: [(x, c + s * y) for x, y in pts]
    back = np.zeros((a.h, a.w, 4), np.uint8)                                           # what grows out from under the blade
    for s in (-1, 1):
        # the ribs: a bow and two that branch away over it, each growing out of the blade
        stroke(back, at(s, [(51, 3), (50, 8), (46, 12), (41, 13.5)]), 0.95, 0.7, "zbone")
        stroke(back, at(s, [(42, 3), (46, 6.5), (51.5, 8.8), (57.5, 13.5)]), 0.95, 0.45, "zbone")
        stroke(back, at(s, [(47.5, 11), (50, 14), (51.5, 18)]), 0.7, 0.45, "zbone")
        # the stem, the long barbs and the hooked wing over them
        stroke(back, at(s, [(41, 3), (39.5, 6.5), (37, 10)]), 1.1, 1.0, "zdark")
        stroke(back, at(s, [(37, 13), (32, 19.5), (27, 26)]), 0.7, 0.45, "zred", [(0.86, 0.45)])
        stroke(back, at(s, [(39.5, 16), (38, 21), (36, 26)]), 0.65, 0.45, "zred")
    wings = lf.Art(a.w, a.h)
    for s in (-1, 1):
        lt = 0 if s < 0 else 1
        P(wings, at(s, [(35, 9), (36, 14), (39, 16.5), (42, 19), (44, 25), (47, 28), (48, 25), (46, 19), (43, 15), (39, 12.5), (37, 9)]), "zdark", 1)
        L(wings, at(s, [(35, 9), (36, 14), (39, 16), (42, 19), (44, 25), (47, 28)]), "zsteel", 1 if s < 0 else 2)
        L(wings, at(s, [(38, 13), (42, 16), (45, 20), (46, 25)]), "zdark", lt)
    px = wings.render()
    back = np.where(px[..., 3:] > 0, px, back)
    for s in (-1, 1):
        # coral: one long bough beside the steel wing, its twigs growing out of it, its roots in the wing
        for pts in ([(68, 7.5), (67.5, 10)], [(74, 10), (72.5, 13.5)], [(80, 13), (78.5, 17)]):
            stroke(back, at(s, pts), 0.8, 0.8, "zcoral")
        stroke(back, at(s, [(67, 11), (64, 12.8), (62, 15.5), (59.5, 17.5)]), 0.95, 0.45, "zcoral", [(0.72, 0.3)])
        stroke(back, at(s, [(72.5, 14), (71, 16.5), (70.5, 20)]), 0.95, 0.45, "zcoral")
        stroke(back, at(s, [(78, 17), (79, 20.5), (78.5, 25.5)]), 0.95, 0.45, "zcoral", [(0.6, 0.3)])
        stroke(back, at(s, [(63.5, 8.5), (67.5, 11.3), (73, 14.2), (78, 17), (83, 18.5)]), 1.2, 0.8, "zcoral")
    for s in (-1, 1):
        lt = 0 if s < 0 else 1
        P(a, at(s, [(60, 4), (65, 5), (70, 9), (76, 12), (88, 17), (88, 14), (83, 10), (77, 9), (72, 7), (70, 3)]), "zsteel", 1)       # the steel wing at the ring
        L(a, at(s, [(60, 5), (65, 6), (70, 9), (76, 12), (88, 17)]), "zsteel", 0 if s < 0 else 2)
        for x, y in ((79, 10), (82, 11), (85, 13)):                                      # its feathers
            L(a, at(s, [(x, y), (x + 2, y + 2)]), "zsteel", 2 if s < 0 else 1)
        L(a, at(s, [(71, 7), (74, 9), (78, 9), (81, 7)]), "zsheen", 1), L(a, at(s, [(74, 8), (78, 8)]), "zsheen", 0), a.put(80, c + s * 7, "zsheen", 0)
    P(a, [(24, c - 3), (59, c - 4), (70, c - 4), (70, c + 4), (59, c + 4), (24, c + 3)], "zdark", 1), L(a, [(24, c - 3), (59, c - 4), (70, c - 4)], "zsteel", 1), L(a, [(24, c + 3), (59, c + 4), (70, c + 4)], "zdark", 2)
    R(a, [28, c - 1, 70, c + 1], "zred", 1), L(a, [(28, c - 1), (70, c - 1)], "zred", 0), L(a, [(28, c + 1), (70, c + 1)], "zred", 2)
    for x in range(39, 57, 2):
        a.put(x, c, "zcyan", 0)
    for s in (-1, 1):
        for x, h in ((29, 5), (59, 8)):                                                  # spikes, and the pins at their feet
            P(a, at(s, [(x - 2, 3), (x, h), (x + 2, 3)]), "zdark", 0 if s < 0 else 1)
        a.put(59, c + s * 3, "zsteel", 0), a.put(48, c + s * 2, "zsteel", 1)
    P(a, [(1, c), (7, c - 4), (18, c - 7), (27, c - 12), (25, c - 7), (21, c - 6), (23, c - 3), (25, c), (23, c + 3), (21, c + 6), (25, c + 7), (27, c + 12), (18, c + 7), (7, c + 4)], "zdark", 1)       # the head
    L(a, [(1, c), (7, c - 4), (18, c - 7), (27, c - 12)], "zsteel", 0), L(a, [(7, c + 4), (18, c + 7), (27, c + 12)], "zsteel", 2)
    P(a, [(7, c), (11, c - 3), (18, c - 4), (21, c), (18, c + 4), (11, c + 3)], "zred", 1)
    for s in (-1, 1):
        P(a, [(9, c + s), (14, c + s * 3), (17, c + s * 3), (14, c + s)], "zcyan", 1), L(a, [(10, c + s), (14, c + s * 2)], "zcyan", 0 if s < 0 else 2)
    L(a, [(3, c), (19, c)], "zsteel", 1), E(a, [20, c - 1, 22, c + 1], "zsteel", 1), a.put(21, c - 1, "zsteel", 0)
    for s in (-1, 1):                                                                  # the thorns that hold the ring
        P(a, at(s, [(82, 5), (84, 6), (90, 10), (87, 5), (87, 1), (84, 1)]), "zcoral", 1), L(a, at(s, [(83, 5), (90, 10)]), "zcoral", 0 if s < 0 else 1), a.put(86, c + s * 4, "zcoral", 2)
    P(a, [(84, c - 2), (88, c - 1), (88, c + 1), (84, c + 2)], "zcoral", 1)
    lf.hbar(a, 87, 104, c, 1, "zcoral")
    for s in (-1, 1):                                                                  # the crown at the end
        L(a, at(s, [(103, 3), (106, 3), (109, 1)]), "zsteel", 0 if s < 0 else 1)
        stroke(back, at(s, [(106, 3), (105.5, 7)]), 0.6, 0.45, "zbone"), stroke(back, at(s, [(107, 3), (110, 6)]), 0.6, 0.45, "zbone")
    L(a, [(105, c), (112, c)], "zsteel", 0)
    rx, r = 77, 7                                                                      # the ring: a dark band, a sea-green rim, and light in it
    E(a, [rx - r, c - r, rx + r, c + r], "zdark", 1)
    front = a.render()
    px = np.where(front[..., 3:] > 0, front, back)
    way = np.array([(58, 160, 168), (127, 228, 228), (168, 232, 250), (212, 246, 255), (255, 255, 255)], float)      # from its rim to its heart
    for y in range(c - r - 3, c + r + 4):
        for x in range(rx - r - 3, rx + r + 4):
            d = math.hypot(x - rx, y - c)
            if d < 6.4:
                k = 1 if d > 5.5 else np.clip((6.6 + 2.2 * glow - d) * 0.85, 1.4, 4)
                k -= 0.8 * (1 - glow) if d > 5.5 and y > c + 1 else 0
                px[y, x, :3] = [np.interp(k, range(5), way[:, q]) for q in range(3)]
                px[y, x, 3] = 255
            elif px[y, x, 3] and d < 9.5:
                px[y, x, :3] = px[y, x, :3] + (way[1] - px[y, x, :3]) * (9.5 - d) / 3.1 * (0.12 + 0.33 * glow)
    a.done = px


def light_twin(a):
    """The two swords joined: two grey prongs with a red vein, apart right up to their points, three long barbs hooked forward off the back of
    each, a bronze-green guard like folded wings, an open bright triangle where they are locked together, a trident at the grip's end."""
    c = 19
    for s in (-1, 1):
        t, u = (0, 2) if s < 0 else (2, 0)                                             # (lit from above)
        Y = lambda pts: [(x, c + s * y) for x, y in pts]
        for x0 in (14, 29, 44):                                                        # a barb: out of the back, then forward to a hooked point
            P(a, Y([(x0, 17), (x0 + 3, 16), (x0 + 8, 15), (x0 + 11, 13), (x0 + 14, 9), (x0 + 10, 9), (x0 + 8, 12), (x0 + 2, 13)]), "nblade", 1)
            L(a, Y([(x0, 17), (x0 + 3, 16), (x0 + 8, 15), (x0 + 11, 13), (x0 + 13, 10)]), "nblade", t)
            L(a, Y([(x0 + 2, 13), (x0 + 7, 13)]), "nblade", u), L(a, Y([(x0 + 4, 14), (x0 + 8, 14), (x0 + 11, 11), (x0 + 11, 8)]), "nred", 1)
        P(a, Y([(1, 2), (5, 6), (10, 9), (60, 9), (60, 6), (41, 6), (37, 5), (28, 5), (26, 4), (24, 5), (14, 5), (9, 3), (4, 3)]), "nblade", 1)
        L(a, Y([(1, 2), (5, 6), (10, 9), (60, 9)]), "nblade", t)
        L(a, Y([(2, 3), (9, 3), (14, 5), (24, 5), (26, 4), (28, 5), (33, 5)]), "nblade", u), L(a, Y([(43, 6), (50, 6)]), "nblade", u)
        L(a, Y([(5, 4), (11, 7), (57, 7)]), "nred", 1), L(a, Y([(32, 6), (35, 5), (39, 4), (42, 3)]), "nred", 2)
        P(a, Y([(32, 5), (36, 4), (39, 3), (45, 3), (41, 4), (37, 5)]), "nblade", 1), L(a, Y([(33, 5), (36, 4), (39, 3), (43, 3)]), "nblade", u)      # a branch leaves the prong and closes on the spike
        for x in (18, 33, 48):
            L(a, Y([(x, 7), (x + 3, 7)]), "nred", 0)
        P(a, Y([(61, 1), (64, 1), (70, 7), (66, 10), (59, 4)]), "nteal", 2), L(a, Y([(61, 3), (66, 8)]), "nteal", 0), L(a, Y([(63, 2), (68, 7)]), "nteal", 1)      # the arm
        P(a, Y([(62, 9), (59, 17), (67, 15), (72, 11), (70, 7), (66, 7)]), "nteal", 1)                                  # and the folded wing on it
        L(a, Y([(59, 17), (67, 15), (72, 11)]), "nteal", t), L(a, Y([(63, 11), (68, 8)]), "nteal", 2), L(a, Y([(62, 13), (68, 11)]), "nteal", u), L(a, Y([(61, 15), (64, 14)]), "nteal", 2)
        E(a, [67, c + s * 8 - 1, 69, c + s * 8 + 1], "mgear", 1), a.put(68, c + s * 8, "nteal", 0), a.put(73, c + s * 11, "nblade", 0), a.put(73, c + s * 9, "nblade", 1)
    P(a, [(36, c), (39, c - 2), (51, c - 2), (51, c + 2), (39, c + 2)], "nteal", 1)    # the spike between them
    L(a, [(37, c), (50, c)], "nteal", 0), L(a, [(39, c - 2), (42, c - 2)], "nteal", 0), L(a, [(39, c + 2), (50, c + 2)], "nteal", 2), L(a, [(43, c - 2), (50, c - 2)], "nteal", 2)
    P(a, [(50, c - 8), (53, c - 8), (62, c), (53, c + 8), (50, c + 8)], "mgear", 2)    # the triangle: a dark frame, bright bars inside it
    P(a, [(53, c - 5), (58, c), (53, c + 5)], "nteal", 2)
    L(a, [(51, c - 6), (51, c + 6)], "nblade", 0), L(a, [(52, c - 5), (52, c + 5)], "mgear", 2)
    L(a, [(53, c - 6), (59, c)], "nblade", 0), L(a, [(53, c + 6), (59, c)], "nblade", 1), a.put(59, c, "nblade", 0)
    for x, h in ((54, 2), (55, 2), (56, 1), (57, 0)):
        a.mat[c - h:c + h + 1, x] = ""                                                 # (one looks through the middle)
    for s in (-1, 1):
        E(a, [50, c + s * 7 - 1, 52, c + s * 7 + 1], "mgear", 1), a.put(51, c + s * 7, "nblade", 0 if s < 0 else 1)      # the pins at its corners
    R(a, [61, c - 1, 62, c + 1], "nred", 2), a.put(61, c, "nred", 1)
    P(a, [(63, c - 1), (65, c - 2), (67, c - 1), (69, c - 3), (71, c - 1), (73, c - 1), (73, c + 1), (71, c + 1), (69, c + 3), (67, c + 1), (65, c + 2), (63, c + 1)], "nteal", 1)      # the turned collar
    L(a, [(63, c - 1), (65, c - 2), (67, c - 1), (69, c - 3), (71, c - 1), (73, c - 1)], "nteal", 0), L(a, [(63, c + 1), (65, c + 2), (67, c + 1), (69, c + 3), (71, c + 1), (73, c + 1)], "nteal", 2)
    lf.hbar(a, 73, 88, c, 1, "nteal")
    R(a, [84, c - 2, 86, c + 2], "nteal", 1), L(a, [(84, c - 2), (86, c - 2)], "nteal", 0), L(a, [(84, c + 2), (86, c + 2)], "nteal", 2)
    for s in (-1, 1):
        L(a, [(88, c + s), (91, c + s * 4), (96, c + s * 4)], "nblade", 0 if s < 0 else 1), a.put(92, c + s * 5, "nblade", 1)
    L(a, [(88, c), (98, c)], "nblade", 0), L(a, [(91, c + 1), (95, c + 1)], "nblade", 1)
    px = a.render()                                                                    # the openings stay open: no outline inside them
    for s in (-1, 1):
        px[[c + s * 4, c + s * 5], 45:49] = 0
    px[c - 1:c + 2, 54:57] = 0
    px[c, 57] = 0
    a.done = px


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)


NEW = {                                                                                # id -> painter, canvas, the point her fist closes round
    "w_fairy_sword": (fairy_sword, (114, 29), (96, 14)),
    "w_hero_sword": (hero_sword, (101, 35), (85, 17)),
    "w_light_off": (light_off, (87, 24), (74, 6)),
    "w_light_on": (light_on, (125, 34), (112, 11)),
    "w_light_two": (light_two, (107, 28), (87, 8)),
    "w_light_true": (light_true, (125, 29), (105, 14)),
    "w_light_dark": (light_dark, (114, 59), (95, 29)),
    "w_light_twin": (light_twin, (100, 39), (79, 19)),
}
