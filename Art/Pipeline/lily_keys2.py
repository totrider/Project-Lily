"""The other six key swords drawn again after the user's pictures (2026-12-31): white, flame, pumpkin, twin, honey, eye. Point left, teeth up.
Each is measured on its picture turned level; G() puts such a point (0,0 = the point end on the shaft's line) on the canvas. lily_finds takes them from
here (entry, CHAINS); the honey one's bees fly in the game through lily_lit.py.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import E, L, P, R
from lily_keys import lit, stamp

lf.M.update({                                                                           # light, base, shade, line
    "wsteel": ("fbfffa", "cfdcd2", "93a59c", "3a4844"),
    "wfeather": ("ffffff", "e2ecdc", "a9bcae", "46564e"),
    "wshell": ("fff0e0", "f6c4a4", "cc8c74", "5c342c"),
    "wdark": ("a8b0b4", "70797e", "484f55", "1e2226"),
    "wgold": ("fff0a4", "e8c45c", "b08430", "4e3410"),
    "wblue": ("8ce8ff", "1ea4d4", "14689e", "10284c"),
    "wviolet": ("d4b8f4", "9070cc", "5c4494", "241a48"),
    "fred": ("f88878", "c83c3c", "84202c", "34080e"),
    "fblack": ("5a4a50", "2c2226", "1a1316", "080506"),
    "fsteel": ("f4f8f8", "b4bec2", "77838a", "262e34"),
    "pblack": ("66626e", "322f38", "1f1d24", "08070a"),
    "pwing": ("8c8a92", "4c4a54", "2c2a32", "0c0b0e"),
    "pskull": ("fafaf2", "cfcfc6", "8e8e88", "1a1a1c"),
    "tpale": ("ffffff", "c8d2dc", "8c9aaa", "2a323e"),
    "tblack": ("62626e", "2a2a32", "18181e", "050507"),
    "tteal": ("5c9ca4", "2c6470", "183c48", "08161c"),
    "hbark": ("d88c44", "a4581c", "6c340e", "2c1204"),
    "hhoney": ("ffec90", "f4b428", "bc7410", "4c2804"),
    "hred": ("e45c54", "a82430", "6a1020", "26040c"),
    "hrose": ("f4a094", "d06a60", "9c3e40", "3c1014"),
    "esteel": ("d0dade", "7c888e", "464f56", "181c20"),
    "eblack": ("88929a", "3c4248", "22262c", "08090b"),
})


def rod(a, x0, x1, y0, mat, tones):
    """A round bar lying level."""
    for x in range(x0, x1 + 1):
        for k, t in enumerate(tones):
            a.put(x, y0 + k, mat, t)


def ring(a, cx, cy, rx, ry, thick, mat, point=0.0):
    """A hoop lit from above; point > 0 draws its far end out."""
    for y in range(-ry - 1, ry + 2):
        for x in range(-rx - 1, rx + 2 + int(point)):
            sx = x if x < 0 else x * rx / (rx + point * max(0, 1 - abs(y) / (ry * 0.45)))
            out, inn = math.hypot(sx / (rx + 0.3), y / (ry + 0.3)), math.hypot(sx / (rx - thick + 0.3), y / (ry - thick + 0.3))
            if out <= 1 < inn:
                edge = math.hypot(sx / (rx - 0.7), y / (ry - 0.7)) > 1
                a.put(cx + x, cy + y, mat, (0 if edge else 1) if y < -1 else (2 if edge else 1) if y > 1 else 1)


# the white one's golden ribbon and the open heart of dark steel it runs round
RIBBON = ("..####...................",
          ".#YYYY##.................",
          "#YYyyyYY##...............",
          "#YyoooyyYY##kkk..........",
          "#Yo###ooyyYY##DDkkk......",
          "#Yyo# ##ooyyYY##dDDDkk...",
          ".#yo#  k##ooyyYY##xddDDk.",
          "..#k   kDk##ooyyYY##xxxdk",
          ".kDk  kkDk  ##ooyyYYYYYYY",
          ".kDdkkDdk     ##ooyyyyyyy",
          "..kxddxk        ##ooooooo",
          "...kkkk...........#######")

# the pumpkin king's face, its brow toward the point
SKULL = ("...kkkkk...",
         ".kkLLLLLkk.",
         ".kLkkLLbbk.",
         "kLkkkkLbkbk",
         "kLkkkLLbdbk",
         "kLLLLkLbkbk",
         "kLkkkLLbdbk",
         "kLkkkkbbkbk",
         ".kbkkbbbdk.",
         ".kkddddbkk.",
         "...kkkkk...")


def white(a):
    """The promise: two slim pale bars, a golden ribbon crossing from one to the other round an open heart, a star of blue and gold for teeth,
    a winged guard round a steel grip."""
    G = lambda *p: [(x + 1, y + 23) for x, y in p]
    rod(a, 6, 61, 18, "wsteel", (0, 1, 2)), rod(a, 26, 61, 25, "wsteel", (0, 1, 2))
    lit(a, G((0, -7), (3, -5), (7, -5), (7, -3), (4, -3), (2, -4)), "wsteel")
    c = (15, -10)
    for (dx, dy), n in (((-0.55, -0.85), 9), ((0.55, -0.85), 9), ((-0.55, 0.85), 5), ((0.55, 0.85), 5)):      # the slanting arms: blue, violet, steel
        for k in range(1, n + 1):
            x, y = int(round(c[0] + dx * k)) + 1, int(round(c[1] + dy * k)) + 23
            mat = "wblue" if k < 3 else "wviolet" if k < 6 else "wsteel"
            a.put(x, y, mat, 0), a.put(x + 1, y, mat, 1)
    for (dx, dy), n in (((0, -1), 12), ((-1, 0), 15), ((1, 0), 16)):                    # the straight ones end in golden arrowheads
        for k in range(1, n + 1):
            half = 1 if k < n - 8 else 2 if k == n - 5 else 1 if k in (n - 6, n - 4, n - 3) else 0
            for s in range(-half, half + 1):
                a.put(c[0] + dx * k + (s if dx == 0 else 0) + 1, c[1] + dy * k + (s if dx else 0) + 23, "wblue" if k < 4 else "wviolet" if k < n - 8 else "wgold", 0 if s < 0 or half == 0 else 1 if s == 0 else 2)
    R(a, [15, 12, 17, 14], "wblue", 0), a.put(16, 13, "white", 0)
    for s in (-1, 1):
        t = 0 if s < 0 else 2
        W = lambda *p: [(x + 1, 23 + s * y) for x, y in p]
        P(a, W((56, 5), (59, 7), (61, 5), (66, 2), (66, 0), (59, 0), (59, 4)), "wsteel", 1), L(a, W((59, 0), (59, 6)), "wsteel", 2), L(a, W((60, 5), (65, 2)), "wsteel", 0)
        L(a, W((63, 4), (61, 9)), "wsteel", 1), L(a, W((65, 3), (65, 7)), "wsteel", t)
        P(a, W((66, 4), (70, 9), (76, 11), (82, 15), (81, 12), (87, 16), (87, 12), (94, 14), (90, 9), (87, 7), (80, 6), (72, 5)), "wfeather", 1)
        L(a, W((67, 5), (71, 9), (76, 11), (82, 15)), "wfeather", t), L(a, W((74, 8), (81, 11), (87, 16)), "wfeather", t), L(a, W((76, 7), (86, 10), (94, 14)), "wfeather", t)
        L(a, W((73, 9), (79, 12)), "wfeather", 2 if s < 0 else 1), L(a, W((76, 8), (84, 11)), "wfeather", 2 if s < 0 else 1), L(a, W((71, 5), (80, 6), (87, 7)), "wfeather", 2 if s < 0 else 1)
        L(a, W((65, 1), (69, 4)), "wsteel", 0)
        P(a, W((88, 1), (90, 4), (91, 6), (93, 3), (97, 4), (94, 1)), "wsteel", 1), L(a, W((89, 3), (91, 6)), "wsteel", 0)
    lit(a, G((65, -1), (67, -3), (71, -1), (71, 1), (67, 3), (65, 1)), "wdark"), a.put(68, 23, "wsteel", 0), a.put(69, 23, "wsteel", 1)
    rod(a, 72, 94, 22, "wdark", (0, 1, 2)), rod(a, 73, 79, 21, "wdark", (0,)), rod(a, 73, 79, 25, "wdark", (2,))
    lit(a, G((93, -1), (96, -2), (99, 0), (96, 2), (93, 1)), "wsteel"), a.put(101, 23, "wgold", 0), a.put(102, 23, "wgold", 1)
    a.done = a.render()
    stamp(a.done, 8, 17, RIBBON, {"#": ("wgold", 3), "Y": ("wgold", 0), "y": ("wgold", 1), "o": ("wgold", 2), "k": ("wdark", 3), "D": ("wdark", 0), "d": ("wdark", 1), "x": ("wdark", 2)})


def flame(a):
    """The thrown wheel on a shaft: a hoop broken below, linked through three six-sided rings, steel spikes between them and a steel cross within;
    two black wedges meeting point to point; an eight-sided guard linked at both ends. Every ring is red inside a steel rim."""
    ox, oy = 14, 25
    G = lambda *p: [(x + ox, y + oy) for x, y in p]

    def link(pts, mid, wide=1.0):
        """A ring on these corners (the middle of its red band), open inside."""
        far = sum(math.hypot(x - mid[0], y - mid[1]) for x, y in pts) / len(pts)
        size = lambda d: G(*[(mid[0] + (x - mid[0]) * (far + d) / far, mid[1] + (y - mid[1]) * (far + d) / far) for x, y in pts])
        a.fill(a.mask("poly", size(wide + 0.9)), "fsteel", 1), a.fill(a.mask("poly", size(wide - 0.2)), "fred", 1)
        red = a.mask("poly", size(wide - 0.2)) & ~a.mask("poly", size(-wide))
        ys, xs = np.nonzero(red)
        for x, y in zip(xs, ys):                                                       # the far wall is in shade, the near one lit
            a.tone[y, x] = 2 if y - oy < mid[1] - 1 and not red[y + 1, x] else 0 if y - oy > mid[1] + 1 and not red[y - 1, x] else 1
        ys, xs = np.nonzero(a.mat == "fsteel")
        for x, y in zip(xs, ys):
            if abs(x - ox - mid[0]) < far + 3 and y - oy < mid[1] and a.mat[y - 1, x] == "":
                a.tone[y, x] = 0
        a.mat[a.mask("poly", size(-wide))] = ""

    for pts in (((-13, 1), (-6, -1), (-4, 1), (-6, 3)), ((-4, -14), (2, -10), (4, -7), (2, -5), (-1, -9)), ((12, -24), (14, -17), (13, -14), (11, -14), (10, -17)),
                ((28, -14), (22, -10), (20, -7), (22, -5), (25, -9)), ((92, -15), (87, -11), (85, -8), (87, -7), (90, -9)), ((92, 15), (87, 11), (85, 8), (87, 7), (90, 9))):
        lit(a, G(*pts), "fsteel"), L(a, G(pts[0], pts[len(pts) // 2]), "fsteel", 0)
    link(((6, 11), (1, 7), (-1, 1), (1, -5), (6, -9), (12, -11), (18, -9), (23, -5), (25, 1), (23, 7), (18, 11), (12, 13)), (12, 1), 1.5)
    a.mat[a.mask("poly", G((12, 4), (6, 18), (18, 18)))] = ""                           # broken below
    link(((-6, 1), (-4, -3), (1, -3), (4, 1), (1, 5), (-4, 5)), (-1, 1)), link(((30, 1), (28, -3), (23, -3), (20, 1), (23, 5), (28, 5)), (25, 1))
    link(((12, -16), (16, -14), (16, -10), (12, -7), (8, -10), (8, -14)), (12, -12))
    L(a, G((6, 1), (18, 1)), "fsteel", 1), L(a, G((6, 0), (18, 0)), "fsteel", 0), L(a, G((12, -5), (12, 9)), "fsteel", 1), L(a, G((11, -5), (11, 9)), "fsteel", 0)
    lit(a, G((12, 19), (9, 10), (11, 6), (13, 6), (15, 10)), "fsteel"), L(a, G((12, 6), (12, 18)), "fsteel", 0)
    for s in (-1, 1):                                                                  # the two wedges, open inside, red along the opening
        W = lambda *p: [(44 + s * x + ox, y + oy) for x, y in p]
        lit(a, W((0, 0), (13, -5), (15, -5), (15, 7), (13, 7), (0, 2)), "fblack")
        L(a, W((3, 0), (13, -4)), "fblack", 0)
        P(a, W((3, 1), (13, -3), (13, 5)), "fred", 2), L(a, W((4, 1), (13, 4)), "fred", 1)
        a.mat[a.mask("poly", W((6, 1), (12, -1), (12, 3)))] = ""
        lit(a, W((15, -4), (16, -2), (16, 4), (15, 6)), "fsteel")
    link(((78, -12), (86, -9), (90, 0), (86, 9), (78, 12), (70, 9), (66, 0), (70, -9)), (78, 0), 1.5)
    link(((60, 0), (62, -4), (67, -4), (70, 0), (67, 4), (62, 4)), (65, 0)), link(((96, 0), (94, -4), (89, -4), (86, 0), (89, 4), (94, 4)), (91, 0))
    for x in range(72, 85):
        for k, tone in enumerate((0, 1, 2)):
            a.put(x + ox, k - 1 + oy, "fblack", tone if x % 4 else 2)
    lit(a, G((98, -1), (99, -2), (101, 0), (99, 2), (98, 1)), "fsteel")


def pumpkin(a):
    """The pumpkin king's: a long black shaft with a barbed point, a horned imp with two scythe arms for teeth, a pale skull at the guard between
    a bat's wings."""
    ox, oy = 1, 27
    G = lambda *p: [(x + ox, y + oy) for x, y in p]
    rod(a, 8 + ox, 75 + ox, oy - 1, "pblack", (0, 1, 2))
    lit(a, G((0, 0), (4, -4), (7, -3), (12, -1), (12, 1), (7, 3), (4, 4)), "pblack"), L(a, G((1, 0), (11, 0)), "pblack", 0)
    lit(a, G((14, -15), (16, -15), (17, -10), (16, -4), (16, 4), (14, 4), (14, -4), (13, -10)), "pblack"), L(a, G((14, -14), (14, -2)), "pblack", 0)
    L(a, G((15, 4), (15, 7), (13, 9)), "pblack", 1), L(a, G((15, 7), (17, 9)), "pblack", 1)
    for s in (-1, 1):
        t = 0 if s < 0 else 1
        W = lambda *p: [(15 + s * x + ox, y + oy) for x, y in p]
        P(a, W((11, -25), (4, -25), (5, -23), (8, -22), (11, -19), (12, -15), (10, -11), (7, -9), (9, -9), (8, -5), (12, -9), (14, -15), (12, -21), (9, -24)), "pblack", 1)
        L(a, W((5, -25), (9, -24), (12, -20), (13, -15), (11, -10), (8, -6)), "pblack", t)
        P(a, W((5, -24), (4, -20), (6, -18), (8, -21), (7, -24)), "pblack", 1)
        L(a, W((5, -20), (3, -18)), "pblack", 0), L(a, W((7, -19), (8, -16), (6, -13)), "pblack", 1), L(a, W((6, -18), (6, -15), (4, -14)), "pblack", 1)
        L(a, W((1, -19), (1, -23)), "pblack", 1), a.put(15 + s + ox, -23 + oy, "pblack", 0)
    lit(a, G((12, -19), (15, -20), (18, -19), (17, -16), (15, -15), (13, -16)), "pblack"), a.put(14 + ox, -18 + oy, "orange", 0), a.put(16 + ox, -18 + oy, "orange", 0)
    for s in (-1, 1):
        t = 0 if s < 0 else 1
        W = lambda *p: [(x + ox, s * y + oy) for x, y in p]
        P(a, W((76, 3), (72, 8), (76, 6), (74, 11), (79, 8), (82, 16), (83, 11), (93, 16), (87, 10), (95, 9), (102, 5), (105, 3), (101, 4), (95, 7), (86, 7), (82, 5), (80, 3)), "pwing", 1)
        for tip in ((72, 8), (74, 11), (82, 16), (93, 16)):
            L(a, W((78, 3), tip), "pwing", 0)
        L(a, W((80, 5), (83, 11)), "pwing", 2), L(a, W((82, 6), (87, 10)), "pwing", 2)
        L(a, W((88, 9 if s < 0 else 8), (95, 9 if s < 0 else 8), (102, 5)), "pwing", t), L(a, W((101, 5), (99, 3)), "pwing", 1)
        a.put(83 + ox, s * 3 + oy, "pwing", 0), a.put(84 + ox, s * 4 + oy, "pwing", 0)
    for x in range(81, 101):
        for k, t in enumerate((0, 1, 2)):
            a.put(x + ox, oy - 1 + k, "pwing", 2 if (x + k) % 4 == 0 else t)
    lit(a, G((100, -1), (102, -2), (105, 0), (102, 2), (100, 1)), "pblack")
    a.done = a.render()
    stamp(a.done, 72 + ox, oy - 5, SKULL, {"k": ("pskull", 3), "L": ("pskull", 0), "b": ("pskull", 1), "d": ("pskull", 2)})


def twin(a):
    """Two made one: a pale notched sabre with a split barb, a black bow set with black and white thorns for teeth, a cross of steel on dark crystal,
    a black thorned hoop round a chequered grip."""
    ox, oy = 2, 23
    G = lambda *p: [(x + ox, y + oy) for x, y in p]
    # the bow of thorns
    for p, q, m in (((13, -12), (16, -4), "tblack"), ((19, -12), (19, -4), "tpale"), ((25, -11), (21, -3), "tblack"), ((29, -7), (22, -2), "tpale")):
        L(a, G(p, q), m, 1)
    for pts, m in ((((9, -21), (14, -16), (13, -12), (9, -14)), "tblack"), (((19, -22), (22, -16), (20, -12), (18, -12), (16, -16)), "tpale"),
                   (((30, -19), (29, -12), (26, -10), (24, -14)), "tblack"), (((38, -11), (34, -5), (29, -5), (31, -9)), "tpale")):
        lit(a, G(*pts), m), L(a, G(pts[0], ((pts[2][0] + pts[-1][0]) / 2, (pts[2][1] + pts[-1][1]) / 2)), m, 0)
    L(a, G((9, -9), (14, -11), (20, -11), (25, -9)), "tpale", 1)
    L(a, G((0, -9), (8, -10), (14, -13), (20, -13), (26, -11), (29, -6), (35, -5), (41, -4)), "tblack", 1, 2), L(a, G((0, -9), (8, -11), (14, -14), (20, -14), (26, -12)), "tblack", 0)
    # the blade, bowed a little downward, notched along its back
    for x in range(14, 67):
        top = -2.4 + 2.4 * min(1, (x - 14) / 22) - 4.2 * max(0, (x - 52) / 15) ** 1.4
        low = 1 + 3.6 * min(1, (x - 14) / 26) ** 0.8 - (0 if x < 62 else 3)
        y0, y1 = int(round(top)), int(round(low))
        for y in range(y0, y1 + 1):
            a.put(x + ox, y + oy, "tpale", 0 if y == y1 else 2 if y <= y0 + 1 else 1)
    for x in (32, 43, 54):
        P(a, G((x - 3, 0), (x + 1, -3), (x + 3, 0)), "tpale", 1), L(a, G((x - 2, -1), (x + 1, -3)), "tpale", 0), L(a, G((x + 2, 0), (x - 3, 3)), "tpale", 2)
    lit(a, G((-1, -6), (8, -5), (18, -2), (20, 1), (9, -2)), "tpale"), L(a, G((0, -5), (6, 0), (12, 3), (19, 5)), "tpale", 1, 2), L(a, G((0, -5), (6, -1), (12, 2), (19, 4)), "tpale", 0)
    lit(a, G((9, -9), (13, -9), (19, 0), (25, 8), (18, 5), (14, -2)), "tpale"), L(a, G((11, -8), (17, 0), (24, 7)), "tpale", 0)
    # the hub
    for tip, u, v in (((60, -11), (66, -8), (68, -6)), ((67, -16), (68, -9), (71, -9)), ((76, -16), (74, -10), (77, -10)), ((65, 13), (68, 6), (70, 7)), ((73, 15), (72, 8), (75, 8))):
        lit(a, G(tip, u, v), "tpale")
    L(a, G((63, -5), (67, -6), (70, -9), (79, -9)), "tblack", 1, 2), L(a, G((70, -10), (78, -10)), "tblack", 0), L(a, G((64, 5), (69, 6), (72, 8), (79, 8)), "tblack", 1, 2)
    P(a, G((64, 0), (74, -8), (82, 0), (74, 7)), "tteal", 1), L(a, G((66, -2), (73, -8)), "tteal", 0), L(a, G((66, 2), (73, 6)), "tteal", 2)
    lit(a, G((64, -1), (71, -2), (73, -8), (75, -8), (77, -2), (81, -2), (81, 2), (77, 2), (75, 7), (73, 7), (71, 2), (64, 1)), "tpale"), L(a, G((65, 0), (80, 0)), "tpale", 0)
    for x, y in ((71, -2), (71, 2), (77, -2), (77, 2)):
        a.put(x + ox, y + oy, "tblack", 1)
    # the hoop
    lit(a, G((85, -18), (79, -10), (90, -10)), "tblack"), L(a, G((85, -17), (83, -10)), "tblack", 0), lit(a, G((87, 17), (82, 10), (92, 10)), "tblack"), L(a, G((87, 16), (86, 10)), "tblack", 0)
    ring(a, 89 + ox, oy, 13, 11, 3, "tblack")
    for s in (-1, 1):
        L(a, G((98, s * 7), (96, s * 4), (98, s * 3)), "tblack", 0 if s < 0 else 1)
    lit(a, G((79, -3), (81, -3), (82, -2), (82, 2), (81, 3), (79, 3)), "tpale")
    for x in range(83, 93):
        for k in range(3):
            pale = ((x - 83) // 3 + (k == 1)) % 2 == 0
            a.put(x + ox, k - 1 + oy, "tpale" if pale else "tblack", k)
    lit(a, G((92, -2), (100, -1), (100, 1), (92, 2)), "tblack"), lit(a, G((101, -1), (103, -2), (106, 0), (103, 2), (101, 1)), "tblack")


# a bee, flying left: wings up, wings out, and as small as it is in the hole's mouth
BEES = (("..##.##.", ".#ww#wW#", ".#wW#WW#", ".#######", "#yy#y#o#", "#YY#Y#o#", ".######."),
        ("........", "..#####.", ".#wwwWW#", ".#######", "#yy#y#o#", "#YY#Y#o#", ".######."),
        ("........", "........", "..####..", "..#wW#..", "..#y#o#.", "...###..", "........"))
BEE_FRAMES = 36                                                                        # one round of all three: three seconds


def bees(n):
    """Where the three are in picture n: (x, y of the middle, how it looks, flying right, behind the hive), from the point end on the shaft's line."""
    u = n / BEE_FRAMES * math.tau
    out = []
    x, y = 22 + 14 * math.cos(u), -17 + 5 * math.sin(u) - 3 * math.cos(u)                 # one goes round the hive, behind it on the way back
    out.append((x, y + math.sin(3 * u), n % 2, math.sin(u) < 0, math.sin(u) < 0))
    x, y = 23 + 9 * math.cos(u + 0.3), -29.5 + 1.4 * math.sin(2 * u + 2)                      # one sways to and fro above
    out.append((x, y, (n + 1) % 2, math.sin(u + 0.3) < 0, False))
    k = (n - 11) % BEE_FRAMES                                                             # one lives in the hole: out, a loop to the right, in again
    if k < 24:
        v = k / 24
        x, y = 22 + 13 * math.sin(v * math.pi) ** 0.8, -18.5 - 6 * math.sin(v * math.tau)
        out.append((x, y, 2 if k in (0, 1, 23) else n % 2, v < 0.5, False))
    return out


def honey(a, n=8):
    """The bear's: a splintered bough for a shaft, a hive with three bees hung from its twig for teeth, a knot of honey poured over a round red guard. n = which
    picture of the bees' round."""
    ox, oy = 3, 37
    G = lambda *p: [(x + ox, y + oy) for x, y in p]
    lit(a, G((-1, -5), (2, -8), (1, -12), (5, -13), (12, -10), (18, -7), (53, -5), (53, 1), (15, 1), (12, 3), (8, 3), (1, 7), (2, 3), (-2, 2), (1, -1)), "hbark")
    L(a, G((6, -11), (17, -7), (52, -4)), "hbark", 0)
    for p, q in (((3, -4), (22, -4)), ((3, -9), (12, -7)), ((4, 2), (16, -1)), ((16, -1), (48, -1)), ((25, -3), (30, -3)), ((40, -3), (50, -3))):
        L(a, G(p, q), "hbark", 2)
    E(a, [29 + ox, oy - 8, 39 + ox, oy - 3], "hbark", 0), E(a, [31 + ox, oy - 7, 37 + ox, oy - 4], "hbark", 3)      # the hole
    lit(a, G((10, -27), (12, -21), (13, -14), (18, -7), (13, -8), (9, -13), (10, -18)), "hbark"), L(a, G((10, -26), (10, -14), (13, -9)), "hbark", 0), L(a, G((13, -17), (16, -17)), "hhoney", 2)
    for y in range(-23, -9):                                                           # the hive, coil on coil
        half = int(round(math.sqrt(max(0, 1 - ((y + 16) / 7.4) ** 2)) * 7.3))
        for x in range(-half, half + 1):
            a.put(22 + x + ox, y + oy, "hhoney", 2 if x > half - 2 or (y + x // 5) % 3 == 0 and x > -4 else 0 if x < -2 and y < -14 and y % 3 else 1)
    E(a, [19 + ox, oy - 21, 24 + ox, oy - 17], "hbark", 2), E(a, [20 + ox, oy - 20, 24 + ox, oy - 17], "hbark", 3)
    # the poured honey: a round head with two round ears, a neck, a cup that runs down over the guard
    ring(a, 84 + ox, oy, 14, 13, 4, "hred")
    for x in range(75, 96):
        fat = 2 if 80 < x < 89 else 1
        for y in range(-fat, fat + 1):
            a.put(x + ox, y + oy, "hrose", 0 if y == -fat or (y == -1 and fat == 2) else 2 if y == fat else 1)
    cup = G((67, -5), (71, -10), (76, -13), (78, -12), (77, -9), (74, -6), (77, -4), (76, -1), (79, 1), (75, 4), (78, 7), (78, 11), (75, 12), (71, 9), (67, 5))
    lit(a, cup, "hhoney"), L(a, G((68, -5), (72, -10), (76, -12)), "hhoney", 0), L(a, G((69, -4), (73, -8)), "hhoney", 0), L(a, G((71, 5), (76, 10)), "hhoney", 2), L(a, G((69, 3), (74, 3)), "hhoney", 2)
    R(a, [61 + ox, oy - 3, 64 + ox, oy + 3], "hhoney", 2), L(a, G((61, -3), (64, -3)), "hhoney", 1)
    lit(a, G((64, -6), (67, -6), (68, -4), (68, 4), (67, 5), (64, 5)), "hhoney"), L(a, G((65, -5), (65, 4)), "hhoney", 0)
    for x, y, r in ((58, -8, 4), (58, 7, 4), (57, 0, 5)):
        E(a, [x - r + ox, oy + y - r, x + r + ox, oy + y + r], "hhoney", 1)
        for k in range(-r, r + 1):
            for j in range(-r, r + 1):
                far = math.hypot(k, j)
                if r - 1.3 < far <= r + 0.4 and k + j > r * 0.5:
                    a.put(x + k + ox, y + j + oy, "hhoney", 2)
                elif far < r - 1 and k + j < -r * 0.6:
                    a.put(x + k + ox, y + j + oy, "hhoney", 0)
    a.put(55 + ox, oy - 2, "white", 0), a.put(56 + ox, oy - 10, "white", 0)
    L(a, G((98, -2), (101, -1), (101, 1), (98, 2)), "hred", 1)
    a.done = a.render()
    sword = a.done[..., 3] > 0
    for x, y, look, right, behind in bees(n):
        rows = BEES[look]
        px = np.zeros_like(a.done)
        stamp(px, int(round(x)) - 4 + ox, int(round(y)) - 3 + oy, [r[::-1] for r in rows] if right else rows,
              {"#": ("tblack", 3), "w": ("tpale", 0), "W": ("tpale", 1), "y": ("hhoney", 0), "Y": ("hhoney", 1), "o": ("hhoney", 2)})
        show = (px[..., 3] > 0) & ~(sword & behind)
        a.done[show] = px[show]


def eye(a):
    """The watching one: two thorned bars of dark steel, a blue cat's eye in the head they meet in, hooked horns for teeth, a guard of black thorns
    and curls."""
    ox, oy = 2, 26
    G = lambda *p: [(x + ox, y + oy) for x, y in p]
    for y0 in (-8, 1):
        rod(a, 12 + ox, 62 + ox, y0 + oy, "esteel", (0, 1, 1, 2))
        for x in range(16, 60, 1):
            a.put(x + ox, y0 + oy + 2, "esteel", 2 if x % 12 < 7 else 1)
    for x in (22, 34, 45):                                                             # long scratches in the steel
        for y in (-6, 3):
            L(a, G((x - 6, y), (x, y - 1)), "esteel", 3)
    for x in (18, 29, 40):
        for s, y in ((-1, -8), (1, 4)):
            P(a, G((x - 2, y), (x + 2, y + s * 3.4), (x + 2, y)), "esteel", 0 if s < 0 else 2)
    L(a, G((40, -4), (40, 1)), "esteel", 1), L(a, G((41, -4), (41, 1)), "esteel", 2)
    # the horns
    lit(a, G((8, -8), (8, -12), (13, -17), (20, -19), (27, -17), (33, -13), (26, -14), (19, -15), (13, -12), (12, -8)), "esteel"), L(a, G((13, -14), (20, -17), (28, -15)), "esteel", 2)
    lit(a, G((4, -10), (4, -15), (8, -20), (16, -25), (15, -20), (10, -16), (8, -11)), "esteel")
    lit(a, G((-1, -9), (0, -15), (4, -21), (4, -16), (3, -12), (5, -8)), "esteel")
    lit(a, G((3, 4), (4, 8), (8, 10), (15, 9), (11, 7), (9, 5), (12, 3)), "esteel"), lit(a, G((11, -8), (15, -12), (17, -8)), "esteel"), lit(a, G((11, 4), (15, 8), (17, 4)), "esteel")
    lit(a, G((4, -10), (12, -10), (17, -7), (17, 3), (12, 6), (5, 5), (3, -2)), "esteel"), L(a, G((4, -8), (4, 3)), "esteel", 0)
    E(a, [5 + ox, oy - 7, 15 + ox, oy + 2], "eblack", 2), E(a, [6 + ox, oy - 6, 14 + ox, oy + 1], "wblue", 1), E(a, [7 + ox, oy - 6, 12 + ox, oy - 3], "wblue", 0)
    R(a, [10 + ox, oy - 5, 10 + ox, oy], "eblack", 3), R(a, [11 + ox, oy - 3, 11 + ox, oy - 2], "eblack", 3), a.put(8 + ox, oy - 4, "white", 0)
    # where the bars run into the guard: horns swept toward the point, a spray of dark feathers, curls, then a bat's wing drawn out into a thorned arm
    for s in (-1, 1):
        t = 0 if s < 0 else 1
        W = lambda *p: [(x + ox, -2 + s * y + oy) for x, y in p]
        P(a, W((74, 8), (71, 3), (70, 7), (72, 15), (76, 12), (79, 16), (81, 11), (86, 10), (88, 13), (89, 9), (93, 8), (95, 11), (96, 7), (100, 4), (101, 1), (97, 2), (95, 5), (88, 7), (81, 8), (77, 9)), "eblack", 1)
        for p, q in (((72, 15), (72, 7)), ((79, 16), (78, 10)), ((88, 13), (87, 8)), ((95, 11), (94, 7))):
            L(a, W(p, q), "eblack", 0)
        L(a, W((80, 9), (88, 8), (95, 6), (100, 3)), "eblack", t)
        for tip, root in (((60, 9), (64, 2)), ((63, 12), (66, 2)), ((67, 11), (68, 2))):
            lit(a, W(tip, (root[0] - 2, root[1]), (root[0] + 2, root[1])), "eblack"), L(a, W(tip, root), "eblack", 0)
        L(a, W((69, 2), (72, 5), (71, 8), (68, 9), (67, 7), (69, 6)), "eblack", 0 if s < 0 else 1)
        lit(a, W((46, 10), (51, 8), (57, 7), (61, 3), (65, 2), (63, 7), (58, 10), (51, 10)), "esteel")
    lit(a, G((48, -4), (54, -5), (64, -4), (72, -3), (72, -1), (64, 0), (54, 1), (48, 0)), "esteel")
    a.mat[a.mask("poly", G((52, -2), (55, -4), (58, -4), (61, -2), (58, 0), (55, 0)))] = ""
    for x in range(71, 97):
        for k, tone in enumerate((0, 1, 2)):
            a.put(x + ox, oy - 3 + k, "eblack", (0, 1, 2)[(x + k) % 3] if 74 < x < 92 else tone)
    lit(a, G((96, -4), (98, -4), (101, -2), (98, 0), (96, 0)), "esteel")


NEW = {                                                                                # id -> painter, canvas, the point her fist closes round
    "w_key_white": (white, (105, 41), (85, 23)),
    "w_key_flame": (flame, (116, 45), (92, 25)),
    "w_key_pumpkin": (pumpkin, (108, 45), (91, 27)),
    "w_key_twin": (twin, (110, 42), (90, 23)),
    "w_key_honey": (honey, (107, 52), (87, 37)),
    "w_key_eye": (eye, (105, 41), (85, 24)),
}
def ch_shell():
    """The white one's: a lucky star of five pale shells."""
    rows = ("...###...", "...#L#...", "####L####", "#LLLbLLb#", ".#LbGbb#.", "..#bbb#..", ".#LbdbL#.", ".#b###b#.", ".##...##.")
    px = np.zeros((9, 9, 4), np.uint8)
    stamp(px, 0, 0, rows, {"#": ("wshell", 3), "L": ("wshell", 0), "b": ("wshell", 1), "d": ("wshell", 2), "G": ("wgold", 1)})
    return px
ch_shell.raw = True


def ch_four(a):
    """The twin one's: a pale star of four points."""
    P(a, [(4, 0), (5, 3), (8, 4), (5, 5), (4, 8), (3, 5), (0, 4), (3, 3)], "tpale", 1)
    L(a, [(4, 0), (4, 4), (0, 4)], "tpale", 0), a.put(4, 4, "tblack", 1)


def ch_spikes(a):
    """The flame one's: a small steel wheel of spikes."""
    for x, y in ((4, 0), (4, 8), (0, 4), (8, 4), (1, 1), (7, 1), (1, 7), (7, 7)):
        L(a, [(4, 4), (x, y)], "fsteel", 0 if y < 4 else 1)
    R(a, [3, 3, 5, 5], "fsteel", 1), a.put(4, 4, "fred", 1)


CHAINS = {                                                                             # as in lily_keys
    "w_key_white": ((102, 25), ch_shell, 6, "tin"),
    "w_key_flame": ((112, 27), ch_spikes, 6, "tin"),
    "w_key_pumpkin": ((104, 30), lf.ch_pumpkin, 6, "tin"),
    "w_key_twin": ((106, 25), ch_four, 6, "tin"),
    "w_key_honey": ((104, 38), lf.ch_pot, 6, "gold"),
    "w_key_eye": ((101, 26), lf.ch_eye, 6, "tin"),
}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
