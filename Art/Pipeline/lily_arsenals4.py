"""Review sheet: the Egyptian weapon set (Design/weapon-sets.md): one of every type and two extras, in bronze and gold with lapis, turquoise and carnelian.
Same rules as lily_arsenals: points left, grip on the middle row, three pixels thick where she holds it, a cutting edge on the underside.
Usage: python -I lily_arsenals4.py <out_dir>  -> egyptian.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import lily_arsenals as ar
import lily_hook as lh
from lily_arsenals import curve, path, shape
from lily_arsenals2 import collar, relief, tube
from lily_basic_magic import edge
from lily_weapons2 import disc, line, rect, shaft

lh.MAT.update({
    "eg_bronze": ("ffe2a4", "d8a254", "9a6830", "40260e"),
    "eg_edge": ("fffdf0", "fff0c4", "e6c484", "40260e"),
    "eg_gold": ("fff6a8", "fac834", "c08a1a", "583a08"),
    "eg_lapis": ("80a8ff", "2e54cc", "1d368c", "0b1440"),
    "eg_turq": ("c4fff2", "44d2c0", "208c90", "0a3840"),
    "eg_carn": ("ffa078", "dc4e2e", "98301e", "420f0a"),
    "eg_linen": ("ffffff", "f4ecd8", "ccbe9c", "5c4e36"),
    "eg_stone": ("f8e4ba", "d8b680", "a88454", "4c361c"),
    "eg_ebony": ("76626a", "463840", "2c2228", "110b10"),
    "eg_hide": ("bc7e50", "8a5430", "5e3620", "28140a"),
    "eg_star": ("e8f0ff", "8e9cb8", "56627e", "1c2236"),        # iron that fell from the sky
})

GLYPHS = [".###.|#.#.#|.###.|..#..|.##..",                          # the eye
          ".....|#.#.#|.#.#.|.....|#####",                          # water
          "..#..|.###.|.###.|..#..|..#..",                          # a feather
          ".##..|###..|.####|.###.|..#..",                          # a bird
          ".###.|#...#|#.#.#|#...#|.###.",                          # the sun
          "..#..|.#.#.|..#..|#####|..#..",                          # life
          "##...|.#...|.#..#|.####|.#..#",                          # a beast
          "#...#|.#.#.|..#..|.#.#.|#...#"]


def glyphs(a, x, y, order, mat, tone=1, step=(6, 0)):
    for k in order:
        for dy, row in enumerate(GLYPHS[k].split("|")):
            for dx, ch in enumerate(row):
                if ch == "#":
                    a.put(x + dx, y + dy, mat, tone)
        x, y = x + step[0], y + step[1]


def swept(a, pts, width, mat="eg_bronze", keen=1, groove=None):
    """A blade along a curve from hilt to point: width(t) wide, keen = +1 ground along its underside, -1 along its top; a groove runs along
    it between groove = (from, to). Returns its mask."""
    p = np.array(pts, dtype=float)
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.linspace(0, seg[-1], 400)
    q = np.c_[np.interp(t, seg, p[:, 0]), np.interp(t, seg, p[:, 1])]
    d = np.gradient(q, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9
    m = np.zeros((a.h, a.w), dtype=bool)
    for y in range(a.h):
        for x in range(a.w):
            r = np.hypot(q[:, 0] - x, q[:, 1] - y)
            i = int(r.argmin())
            along = (x - q[i, 0]) * d[i, 0] + (y - q[i, 1]) * d[i, 1]
            if i in (0, 399) and abs(along) > 0.6:
                continue
            f, w = i / 399, width(i / 399) / 2
            if r[i] > w + 0.05:
                continue
            m[y, x] = True
            s = -(d[i, 0] * (y - q[i, 1]) - d[i, 1] * (x - q[i, 0])) * keen             # + = the keen side
            if w - s < 1.05:
                a.put(x, y, "eg_edge", 0)
            elif w - s < 2.1 and w > 1.6:
                a.put(x, y, "eg_edge", 2)
            elif w + s < 1.0:
                a.put(x, y, mat, 0 if keen > 0 else 2)
            elif groove and groove[0] < f < groove[1] and abs(s + 0.3) < 0.55:
                a.put(x, y, mat, 3)
            else:
                a.put(x, y, mat, 1 if s < 0.6 else 2)
    return m


def inlay(a, x0, x1, c, h=1, order=("eg_lapis", "eg_gold", "eg_turq", "eg_gold", "eg_carn", "eg_gold")):
    """A grip of gold set with rings of coloured stone, two pixels each, the gold between them one."""
    x, k = x0, 0
    while x <= x1:
        mat = order[k % len(order)]
        w = 1 if mat == "eg_gold" else 2
        shaft(a, x, min(x1, x + w - 1), c, h, mat)
        x, k = x + w, k + 1


def lotus(a, x, c, r=5, mat="eg_turq"):
    """A lotus opening to the left, its stalk at x."""
    for pts, tone in (([(x, c - 1), (x - r + 1, c - r), (x - r - 1, c - r + 1), (x - 2, c)], 0), ([(x, c + 1), (x - r + 1, c + r), (x - r - 1, c + r - 1), (x - 2, c)], 2),
                      ([(x, c - 1), (x - r - 2, c), (x, c + 1)], 1)):
        a.fill(shape(a, pts), mat, tone)
    collar(a, x, x + 1, c, 2, "eg_gold")


def ruby(a, x, y, mat="eg_carn", r=1.4):
    disc(a, x, y, r, mat, 1), a.put(round(x) - 1, round(y) - 1, mat, 0), a.put(round(x) + 1, round(y) + 1, mat, 2)


# ---- one hand ------------------------------------------------------------------------------------------------------------------------
def e_dagger(a):
    """The star-iron dagger: a blade of iron that fell from the sky, tiny stars still in it, and a golden grip set with stones."""
    c = a.h // 2
    for x in range(1, 34):
        h = 0 if x < 3 else 1 if x < 6 else 2 if x < 11 else 3 if x < 28 else 4
        for d in range(-h, h + 1):
            a.put(x, c + d, "eg_star", 1 if d < 0 else 2 if d > 0 else 3 if x > 10 else 1)
        a.put(x, c - h, "eg_star", 0), a.put(x, c + h, "ar_edge", 0)
    for x, d in ((9, -1), (14, 1), (17, -2), (22, 1), (25, -1), (29, 2), (30, -2)):
        a.put(x, c + d, "ar_edge", 0)
    a.fill(shape(a, [(31, c - 4), (36, c - 5), (36, c + 5), (31, c + 4), (33, c)]), "eg_gold")
    ruby(a, 35, c, "eg_lapis", 1)
    inlay(a, 37, 48, c)
    a.fill(shape(a, [(49, c - 3), (52, c - 4), (52, c + 4), (49, c + 3)]), "eg_gold")
    disc(a, 54, c, 2, "ar_rune", 1), a.put(53, c - 1, "ar_rune", 0), a.put(55, c + 1, "ar_rune", 2)


def e_sword(a):
    """The sickle sword: straight at first, then one great bow with the edge on its outside, and a little hook at the end."""
    c = a.h // 2
    way = [(56, c), (41, c)] + curve((41, c), (36, c), (34, c + 5), 8) + curve((34, c + 5), (19, c + 17), (6, c - 1), 40) + [(3, c - 6)]
    swept(a, way, lambda t: 4 if t < 0.3 else 4 + (t - 0.3) * 20 if t < 0.42 else 6.4 if t < 0.9 else 6.4 - (t - 0.9) * 22, groove=(0.1, 0.9))
    a.fill(shape(a, [(34, c - 1), (38, c - 1), (37, c + 5), (32, c + 7)]), "eg_bronze", 1), path(a, [(33, c), (37, c - 2)], "eg_bronze", 0)
    for x in (45, 49):
        ruby(a, x, c, "eg_turq", 0.6)
    collar(a, 55, 58, c, 3, "eg_gold"), a.put(56, c, "eg_carn", 0), a.put(57, c, "eg_carn", 1)
    shaft(a, 59, 73, c, 1, "eg_ebony")
    for x in (62, 66, 70):
        a.put(x, c, "eg_gold", 0)
    a.fill(shape(a, [(74, c - 2), (76, c - 3), (79, c - 1), (80, c + 4), (77, c + 4), (74, c + 2)]), "eg_gold")


def e_axe(a):
    """The two-eyed axe: a crescent tied to the haft at three places, with two holes to look through."""
    c = a.h // 2
    shaft(a, 2, 66, c, 1, "eg_stone")
    outer = curve((1, c + 1), (22, c + 39), (45, c + 1), 40)
    m = shape(a, outer)
    for x in (12, 32):                                                            # (down from the haft, so it stays a crescent on three arms)
        m &= ~(a.mask("ellipse", [x - 6, c - 3, x + 6, c + 11]) & (np.arange(a.h)[:, None] > c + 1))
    a.fill(m, "eg_bronze", 1)
    for y, x in zip(*np.nonzero(m)):
        d = min(math.hypot(x - p[0], y - p[1]) for p in outer)
        if d < 3:
            a.put(x, y, "eg_edge", 0 if d < 1.2 else 1 if d < 2.1 else 2)
        elif not m[min(a.h - 1, y + 1), x] or not m[y, max(0, x - 1)]:
            a.put(x, y, "eg_bronze", 2)
        elif not m[y - 1, x] and y > c + 5:
            a.put(x, y, "eg_bronze", 0)
    ruby(a, 22, c + 9, "eg_lapis", 1.4)
    for x0, x1 in ((3, 7), (18, 24), (38, 43)):                                    # the lashings
        rect(a, [x0, c - 2, x1, c + 2], "eg_linen", 1)
        for x in range(x0, x1 + 1):
            a.put(x, c - 2, "eg_linen", 0), a.put(x, c + 2, "eg_linen", 2)
            if (x - x0) % 2:
                line(a, [(x, c - 1), (x, c + 2)], "eg_linen", 2)
    rect(a, [1, c - 1, 2, c + 1], "eg_gold", 1)
    collar(a, 46, 47, c, 2, "eg_gold")
    ar.bound(a, 49, 63, c, 1), collar(a, 64, 67, c, 2, "eg_gold")


def e_mace(a):
    """The king's stone mace: a pear of white stone with a wide-awake eye painted on it, tied on with gold wire."""
    c = a.h // 2
    m = shape(a, curve((1, c), (2, c - 11), (13, c - 9)) + curve((13, c - 9), (22, c - 7), (26, c - 2)) + curve((26, c + 2), (22, c + 7), (13, c + 9)) + curve((13, c + 9), (2, c + 11), (1, c)))
    relief(a, m, "eg_linen")
    for y, x in zip(*np.nonzero(m)):
        if a.tone[y, x] == 1 and (y - c) > 3 + (x < 6) * -1 and (y - c) * 1.2 + (x - 13) * 0.2 > 5:
            a.tone[y, x] = 2
        if a.tone[y, x] == 1 and (x - 8) ** 2 + (y - c + 5) ** 2 < 5:
            a.tone[y, x] = 0
    path(a, curve((6, c), (12, c - 6), (20, c), 24), "eg_lapis", 2), path(a, curve((6, c), (12, c + 4), (20, c), 24), "eg_lapis", 2)     # the eye
    path(a, [(6, c - 4), (12, c - 6), (19, c - 4)], "eg_lapis", 1)
    disc(a, 12, c - 1, 1.6, "eg_turq", 1), a.put(12, c - 1, "eg_ebony", 3), a.put(11, c - 2, "eg_turq", 0)
    path(a, [(11, c + 3), (10, c + 6), (8, c + 6)], "eg_lapis", 2), path(a, [(14, c + 3), (17, c + 6), (19, c + 5)], "eg_lapis", 2)
    for x in (26, 28, 30):
        collar(a, x, x, c, 3 if x == 26 else 2, "eg_gold")
    shaft(a, 31, 44, c, 1, "eg_ebony"), collar(a, 36, 37, c, 2, "eg_gold")
    inlay(a, 45, 58, c), shaft(a, 59, 60, c, 1, "eg_ebony")
    collar(a, 61, 63, c, 2, "eg_gold")


def e_wand(a):
    """The key of life: a golden loop with a turquoise light in it, two short arms, and the stem to hold it by."""
    c = a.h // 2
    loop = curve((21, c), (13, c - 12), (6, c - 7), 20) + curve((6, c - 7), (-1, c), (6, c + 7), 20) + curve((6, c + 7), (13, c + 12), (21, c), 20)
    relief(a, tube(a, loop, 2.8), "eg_gold")
    a.fill(shape(a, [(6, c), (9, c - 3), (14, c), (9, c + 3)]), "eg_turq", 1), path(a, [(6, c), (9, c - 3)], "eg_turq", 0), path(a, [(9, c + 3), (14, c)], "eg_turq", 2), rect(a, [8, c - 1, 9, c], "eg_linen", 0)
    for s in (-1, 1):
        a.fill(shape(a, [(20, c), (18, c + 11 * s), (24, c + 11 * s), (22, c)]), "eg_gold", 0 if s < 0 else 1)
        line(a, [(18, c + 11 * s), (24, c + 11 * s)], "eg_gold", 0 if s < 0 else 2), line(a, [(22, c + 2 * s), (23, c + 10 * s)], "eg_gold", 2)
        line(a, [(21, c + 6 * s), (21, c + 8 * s)], "eg_lapis", 1)
    ruby(a, 21, c, "eg_carn")
    shaft(a, 23, 28, c, 1, "eg_gold")
    inlay(a, 29, 41, c)
    a.fill(shape(a, [(42, c - 2), (46, c - 3), (46, c + 3), (42, c + 2)]), "eg_gold")


def e_shield(a):
    """The scarab shield: spotted hide on a round-topped board, a winged beetle on it holding up the sun."""
    w, h, cx = a.w - 2, a.h - 2, a.w // 2
    board = a.mask("ellipse", [1, 1, w, 1 + w]) | a.mask("rect", [1, 1 + w // 2, w, h])
    a.fill(board, "eg_gold", 1)
    relief(a, board, "eg_gold")
    inner = ar.shrunk(board, 3)
    a.fill(inner, "eg_linen", 1)
    for x, y, rx, ry in ((9, 12, 6, 4), (31, 9, 5, 5), (12, 46, 7, 5), (32, 50, 6, 4), (22, 55, 3, 2), (36, 42, 3, 3)):      # the cow this was
        for yy in range(a.h):
            for xx in range(a.w):
                r = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 + 0.25 * math.sin(xx * 1.3 + yy)
                if inner[yy, xx] and r < 1:
                    a.put(xx, yy, "eg_hide", 1 if r < 0.7 else 2)
    for y, x in zip(*np.nonzero(inner & ~ar.shrunk(inner))):
        a.put(x, y, "eg_lapis", 2 if x > cx or y > h - 6 else 1)
    cy = 31
    for s in (-1, 1):                                                              # wings: three bands of feathers
        wing = curve((cx + 4 * s, cy - 2), (cx + 11 * s, cy - 6), (cx + 17 * s, cy - 15), 16) + curve((cx + 17 * s, cy - 15), (cx + 18 * s, cy + 6), (cx + 3 * s, cy + 9), 20)
        m = shape(a, wing) & inner
        for y, x in zip(*np.nonzero(m)):
            r = math.hypot(x - (cx + 3 * s), (y - (cy - 3)) * 0.95)
            mat = "eg_gold" if r < 6 else "eg_turq" if r < 10 else "eg_carn" if r < 11.5 else "eg_lapis"
            f = int(math.degrees(math.atan2(y - cy + 4, abs(x - cx))) // 13)
            a.put(x, y, mat, 1 if f % 2 else 2 if mat != "eg_gold" else 1)
        path(a, wing[:17], "eg_gold", 0)
    a.fill(a.mask("ellipse", [cx - 5, cy - 6, cx + 5, cy + 9]), "eg_lapis", 1)             # the beetle
    a.fill(a.mask("ellipse", [cx - 3, cy - 10, cx + 3, cy - 5]), "eg_lapis", 1)
    path(a, [(cx - 4, cy - 2), (cx - 4, cy + 4)], "eg_lapis", 0), path(a, [(cx - 3, cy - 5), (cx - 1, cy - 6)], "eg_lapis", 0)
    line(a, [(cx - 5, cy - 2), (cx + 5, cy - 2)], "eg_gold", 1), line(a, [(cx, cy - 1), (cx, cy + 8)], "eg_gold", 1)
    path(a, [(cx + 4, cy + 1), (cx + 3, cy + 6)], "eg_lapis", 2)
    for s in (-1, 1):
        path(a, [(cx + 2 * s, cy - 9), (cx + 5 * s, cy - 12), (cx + 4 * s, cy - 16)], "eg_gold", 1)
        path(a, [(cx + 4 * s, cy + 7), (cx + 6 * s, cy + 11), (cx + 5 * s, cy + 14)], "eg_gold", 1)
    disc(a, cx, cy - 18, 5, "eg_gold", 1), disc(a, cx, cy - 18, 3.6, "eg_carn", 1), a.put(cx - 1, cy - 20, "eg_carn", 0), a.put(cx - 2, cy - 19, "eg_carn", 0), a.put(cx + 2, cy - 16, "eg_carn", 2)


def e_moon(a):
    """The toothed moon: a hook bent almost into a ring, teeth on its inside, growing out of a golden fist."""
    c = a.h // 2
    arc = lambda t: (22 + 18 * math.cos(t), c - 12 + 18 * math.sin(t))
    way = [arc(math.radians(62 + k * 4)) for k in range(58)]
    swept(a, way, lambda t: 6 if t < 0.55 else 6 * (1 - (t - 0.55) / 0.45) + 0.8, keen=-1)
    for k in (12, 19, 26):                                                       # the teeth
        t = math.radians(62 + k * 4)
        (x0, y0), n = arc(t), (-math.cos(t), -math.sin(t))
        u = (-math.sin(t), math.cos(t))
        a.fill(shape(a, [(x0 + n[0] * 2.4 - u[0] * 2, y0 + n[1] * 2.4 - u[1] * 2), (x0 + n[0] * 6.5 + u[0] * 2, y0 + n[1] * 6.5 + u[1] * 2), (x0 + n[0] * 2.4 + u[0] * 2, y0 + n[1] * 2.4 + u[1] * 2)]), "eg_edge", 1)
    for k in (8, 15, 22, 29, 36):
        x, y = arc(math.radians(62 + k * 4))
        a.put(round(x), round(y), "eg_lapis", 1)
    a.fill(shape(a, [(27, c - 2), (30, c - 5), (36, c - 5), (39, c - 2), (39, c + 3), (36, c + 5), (30, c + 5), (27, c + 3)]), "eg_gold", 1)      # the fist
    for y in (-3, 0, 3):
        line(a, [(28, c + y), (32, c + y)], "eg_gold", 0), line(a, [(28, c + y + 1), (32, c + y + 1)], "eg_gold", 2)
    line(a, [(33, c - 4), (33, c + 4)], "eg_gold", 2), line(a, [(35, c - 4), (37, c - 2)], "eg_gold", 0)
    collar(a, 40, 41, c, 3, "eg_carn"), ar.bound(a, 42, 56, c, 1), collar(a, 57, 58, c, 2, "eg_gold"), disc(a, 60, c, 2, "eg_gold"), a.put(59, c - 1, "eg_gold", 0)


def e_flail(a):
    """The royal flail: a short striped rod; three strings of beads swing from its end (BEADS)."""
    c = a.h // 2
    inlay(a, 7, 52, c, order=("eg_lapis", "eg_lapis", "eg_gold", "eg_gold"))
    rect(a, [2, c - 2, 6, c + 2], "eg_gold", 1), line(a, [(2, c - 2), (6, c - 2)], "eg_gold", 0), line(a, [(2, c + 2), (6, c + 2)], "eg_gold", 2)
    ruby(a, 4, c, "eg_carn", 1)
    a.fill(shape(a, [(1, c), (4, c + 2), (6, c + 5), (3, c + 5)]), "eg_gold", 1)
    ar.bound(a, 34, 48, c, 1), collar(a, 32, 33, c, 2, "eg_gold"), collar(a, 49, 52, c, 2, "eg_gold")


# ---- two hands -----------------------------------------------------------------------------------------------------------------------
def e_long(a):
    """The long sickle sword: a slim bow of a blade with a whole story written along it, thorns on its back, a square hook at the point."""
    c = a.h // 2
    way = [(82, c), (52, c)] + curve((52, c), (22, c + 11), (5, c - 6), 60)
    swept(a, way, lambda t: 5 if t < 0.3 else 5 + (t - 0.3) * 8 if t < 0.55 else 7)
    a.fill(shape(a, [(2, c - 9), (6, c - 13), (13, c - 9), (10, c - 5), (6, c - 7), (5, c - 3)]), "eg_bronze", 1)
    path(a, [(6, c - 13), (13, c - 9)], "eg_bronze", 0), path(a, [(2, c - 9), (6, c - 13)], "eg_edge", 0), path(a, [(2, c - 9), (4, c - 4)], "eg_edge", 0)
    for x, y in ((47, -3), (41, -2)):
        a.fill(shape(a, [(x, c + y), (x - 4, c + y - 5), (x - 4, c + y + 1)]), "eg_edge", 1)
    q = curve((52, c), (22, c + 11), (5, c - 6), 60)
    for n, x in enumerate(range(12, 74, 5)):                                      # the story: small signs along the middle
        y = c if x > 52 else round(min(q, key=lambda p: abs(p[0] - x))[1])
        for dx, dy in (((0, -1), (0, 0), (0, 1), (1, 0)), ((0, 0), (1, -1), (2, 0)), ((0, -1), (1, -1), (0, 1), (1, 1)), ((0, 0), (1, 0), (2, 0), (1, -1)))[n % 4]:
            a.put(x + dx, y + dy, "eg_lapis", 2)
    collar(a, 80, 83, c, 4, "eg_gold"), ruby(a, 81, c, "eg_carn", 1)
    ar.bound(a, 84, 99, c, 1, "eg_ebony"), collar(a, 100, 101, c, 2, "eg_gold"), ar.bound(a, 102, 111, c, 1, "eg_ebony")
    a.fill(shape(a, [(112, c - 2), (116, c - 3), (117, c + 3), (112, c + 2)]), "eg_gold")


def e_spear(a):
    """The lotus spear: a long gilded leaf rising out of a blue flower, three gold beads, a striped ribbon (RIBBON)."""
    c = a.h // 2
    shaft(a, 38, 122, c, 1, "eg_hide")
    m = shape(a, curve((1, c), (18, c - 9), (31, c - 1)) + curve((31, c + 1), (18, c + 9), (1, c)))
    for y, x in zip(*np.nonzero(m)):
        col = np.nonzero(m[:, x])[0]
        a.put(x, y, "eg_bronze", 1 if y < c else 2)
        if y == col.min():
            a.put(x, y, "eg_edge", 1)
        if y == col.max():
            a.put(x, y, "eg_edge", 0)
    line(a, [(5, c), (31, c)], "eg_gold", 0), line(a, [(9, c + 1), (31, c + 1)], "eg_bronze", 3)
    lotus(a, 34, c, 7, "eg_lapis")
    for x in (39, 44, 49):
        disc(a, x, c, 2, "eg_gold", 1), a.put(x - 1, c - 1, "eg_gold", 0), a.put(x, c - 2, "eg_gold", 0), line(a, [(x - 1, c + 2), (x + 1, c + 2)], "eg_gold", 2)
    collar(a, 53, 54, c, 2, "eg_turq")
    inlay(a, 70, 90, c), collar(a, 68, 69, c, 2, "eg_gold"), collar(a, 91, 92, c, 2, "eg_gold")
    a.fill(shape(a, [(119, c - 2), (123, c - 2), (126, c), (123, c + 2), (119, c + 2)]), "eg_gold")


def e_staff(a):
    """The beast-headed staff: a long-snouted, square-eared somebody nobody has ever met, the sun on its brow, a forked foot. A charm hangs below (ANKH)."""
    c = a.h // 2
    shaft(a, 25, 108, c, 1, "eg_ebony")
    a.fill(shape(a, [(23, c - 2), (30, c - 2), (32, c + 1), (24, c + 2)]), "eg_gold", 1)
    head = shape(a, [(26, c - 1), (24, c - 6), (18, c - 8), (13, c - 6), (11, c - 1), (8, c + 6), (5, c + 13), (8, c + 15), (12, c + 13), (15, c + 6), (20, c + 3), (26, c + 2)])
    relief(a, head, "eg_ebony")
    a.fill(shape(a, [(13, c - 6), (3, c - 9), (1, c - 7), (2, c - 5), (12, c - 2)]), "eg_ebony", 1), path(a, [(12, c - 6), (3, c - 9)], "eg_ebony", 0)      # square ears, laid out flat
    a.fill(shape(a, [(4, c - 7), (11, c - 5), (11, c - 4), (4, c - 6)]), "eg_carn", 1)
    path(a, [(9, c + 7), (7, c + 13)], "eg_ebony", 0), a.put(7, c + 14, "eg_gold", 0), path(a, [(11, c + 11), (13, c + 7)], "eg_carn", 2)
    path(a, [(11, c), (13, c - 2), (16, c - 2), (18, c + 1)], "eg_gold", 1), rect(a, [13, c - 1, 15, c], "eg_turq", 0), a.put(14, c, "eg_ebony", 3), a.put(14, c + 1, "eg_turq", 1), a.put(15, c + 1, "eg_turq", 1)
    path(a, [(20, c - 7), (22, c - 1), (21, c + 3)], "eg_gold", 1), path(a, [(23, c - 6), (25, c - 1), (24, c + 2)], "eg_turq", 1)
    disc(a, 17, c - 13, 5, "eg_gold", 1), disc(a, 17, c - 13, 3.8, "eg_carn", 1), disc(a, 16, c - 14, 1.2, "eg_carn", 0), path(a, [(14, c - 11), (17, c - 9), (20, c - 11)], "eg_carn", 2)
    path(a, [(15, c - 8), (19, c - 8)], "eg_gold", 0)
    for x in (33, 39):
        collar(a, x, x + 1, c, 2, "eg_gold")
    inlay(a, 43, 57, c, order=("eg_ebony", "eg_ebony", "eg_gold"))
    collar(a, 60, 61, c, 2, "eg_gold"), inlay(a, 62, 82, c), collar(a, 83, 84, c, 2, "eg_gold")
    for s in (-1, 1):
        relief(a, tube(a, curve((106, c), (110, c + 4 * s), (115, c + 4 * s), 12), 2.4), "eg_gold")


# ---- great ---------------------------------------------------------------------------------------------------------------------------
def e_feather(a):
    """The feather of truth: a giant ostrich plume of a blade, its fringe ground sharp. Hearts are weighed against it."""
    c = a.h // 2
    quill = [(104, c), (80, c)] + curve((80, c), (34, c + 5), (12, c - 8), 60) + curve((12, c - 8), (3, c - 13), (5, c - 5), 10)
    q = np.array(quill)
    half = lambda x: (4 + 8.5 * math.sin(math.pi * min(1, max(0, (100 - x) / 96)) ** 0.85)) * min(1, ((x - 1.5) / 13) ** 0.5)
    m = np.zeros((a.h, a.w), dtype=bool)
    for x in range(3, 98):
        cand = q[np.argmin(np.abs(q[:71, 0] - x))]
        mid, h = cand[1], half(x)
        up, down = h * (0.9 + 0.07 * math.sin(x * 0.9)), h * (1.0 + 0.09 * (x % 9 < 7))
        for y in range(int(round(mid - up)), int(round(mid + down)) + 1):
            m[y, x] = True
            s = y - mid
            barb = (x - abs(s) * 1.1) % 6                                          # the barbs sweep back from the quill
            tone = 1 if barb > 1.2 else 2
            if s > down - 1.6:
                a.put(x, y, "eg_edge", 0)
            elif s > down - 3 and barb > 1.2:
                a.put(x, y, "eg_edge", 1)
            elif s < -up + 1.4:
                a.put(x, y, "eg_linen", 0)
            elif abs(s) > h * 0.55 and x < 60 and abs(s) < h * 0.8:
                a.put(x, y, "eg_turq", tone)
            else:
                a.put(x, y, "eg_linen", tone if s < 0 else 2 if barb <= 1.2 or s > h * 0.6 else 1)
    for x, d in ((22, 1), (41, 1), (58, 1), (33, -1), (50, -1), (70, -1)):               # splits in the plume
        mid = q[np.argmin(np.abs(q[:71, 0] - x))][1]
        for k in range(5):
            y = int(round(mid + d * (half(x) * (1.12 if d > 0 else 0.97) - k)))
            for xx in ((x - k // 2, x - k // 2 + 1) if k < 2 else (x - k // 2,)):
                a.mat[y, xx] = ""
            a.put(x - k // 2 - 1, y, "eg_linen", 2)
    path(a, quill[:62], "eg_gold", 1), path(a, [(x, y - 1) for x, y in quill[2:62]], "eg_gold", 0), path(a, [(x, y + 1) for x, y in quill[2:40]], "eg_gold", 2)
    rect(a, [95, c - 5, 101, c + 5], "eg_gold", 1), line(a, [(95, c - 5), (101, c - 5)], "eg_gold", 0), line(a, [(95, c + 5), (101, c + 5)], "eg_gold", 2)
    for y, mat in ((-3, "eg_lapis"), (0, "eg_carn"), (3, "eg_lapis")):
        rect(a, [97, c + y - 1, 99, c + y + 1], mat, 1), a.put(97, c + y - 1, mat, 0)
    for s in (-1, 1):                                                             # a pair of scales for a guard
        relief(a, tube(a, curve((103, c), (104, c + 9 * s), (99, c + 12 * s), 14), 2.6), "eg_gold")
        disc(a, 98, c + 13 * s, 2, "eg_turq", 1), a.put(97, c + 13 * s - 1, "eg_turq", 0)
    ar.bound(a, 105, 119, c, 1), collar(a, 120, 121, c, 2, "eg_gold"), ar.bound(a, 122, 134, c, 1)
    a.fill(shape(a, [(135, c - 2), (139, c - 4), (142, c), (139, c + 4), (135, c + 2)]), "eg_gold"), ruby(a, 139, c, "eg_carn", 1)


def e_obelisk(a):
    """The obelisk hammer: a whole monument on a pole, turned over so that its golden point comes down first."""
    c = a.h // 2
    shaft(a, 4, 112, c, 1, "eg_hide")
    top, low, x0, x1 = c - 20, c + 17, 9, 33
    m = shape(a, [(x0, top), (x1, top), (x1 - 4, low), (x0 + 4, low)])
    for y, x in zip(*np.nonzero(m)):
        xs = np.nonzero(m[y])[0]
        e0, e1 = xs.min(), xs.max()
        a.put(x, y, "eg_stone", 0 if x - e0 < 2 else 2 if e1 - x < 6 else 1)
        if x == e1 - 6:
            a.put(x, y, "eg_stone", 0)                                            # its corner: we see two of its sides
        elif (x * 7 + y * 13) % 53 == 0 and x - e0 > 2:
            a.put(x, y, "eg_stone", 2)
    a.fill(shape(a, [(x0 + 4, low + 1), (x1 - 4, low + 1), (22, low + 11), (19, low + 11)]), "eg_gold", 1)          # the capstone
    line(a, [(x0 + 4, low + 1), (19, low + 11)], "eg_gold", 0), a.fill(shape(a, [(x1 - 9, low + 2), (x1 - 4, low + 1), (22, low + 11)]), "eg_gold", 2)
    rect(a, [x0 - 2, top - 5, x1 + 2, top - 1], "eg_stone", 1), line(a, [(x0 - 2, top - 5), (x1 + 2, top - 5)], "eg_stone", 0), line(a, [(x0 - 2, top - 1), (x1 + 2, top - 1)], "eg_stone", 2)
    for y, g in ((top + 2, 0), (top + 9, 3), (c + 5, 5), (c + 12, 4)):
        glyphs(a, 16, y, [g], "eg_lapis", 1)
    line(a, [(14, top + 1), (15, c - 4)], "eg_carn", 1), line(a, [(15, c + 4), (15, low - 1)], "eg_carn", 1)
    collar(a, 7, 35, c, 3, "eg_gold")
    for x, mat in ((10, "eg_lapis"), (15, "eg_carn"), (21, "eg_turq"), (27, "eg_carn"), (32, "eg_lapis")):
        ruby(a, x, c, mat, 1)
    collar(a, 3, 6, c, 2, "eg_gold")
    for x in (40, 46):
        collar(a, x, x + 1, c, 2, "eg_gold")
    inlay(a, 48, 58, c), collar(a, 60, 61, c, 2, "eg_gold"), ar.bound(a, 62, 98, c, 1), collar(a, 99, 100, c, 2, "eg_gold")
    lotus(a, 111, c, 4, "eg_turq"), collar(a, 111, 114, c, 3, "eg_gold")


# ---- the shield on her arm (as lily_sets.held_tall) --------------------------------------------------------------------------------------
def held_scarab(a):
    """The scarab shield from the side: the board foreshortened and bent a little round her, the beetle's far wing narrower, its thick edge toward her."""
    W, h, cx = 19, a.h - 2, 9
    m = (a.mask("ellipse", [1, 1, W, 27]) | a.mask("rect", [1, 14, W, h]))
    edge(a, m, "eg_hide", 3)
    a.fill(m, "eg_gold", 1)
    inner = ar.shrunk(m, 2)
    for y, x in zip(*np.nonzero(m)):
        if not inner[y, x]:
            a.put(x, y, "eg_gold", 0 if x < 3 or y < 5 else 2 if x > W - 2 or y > h - 2 else 1)
        else:
            a.put(x, y, "eg_linen", 0 if x < 5 else 2 if x > W - 4 else 1)
    for y, x in zip(*np.nonzero(inner & ~ar.shrunk(inner))):
        a.put(x, y, "eg_lapis", 1 if x < cx else 2)
    core = ar.shrunk(inner)
    for x, y, rx, ry in ((5, 15, 2.2, 3.6), (15, 13, 2, 4.4), (6, 44, 2.6, 4.6), (14, 48, 2.6, 3.6), (9, 54, 1.6, 1.6), (15, 40, 1.4, 2.6)):
        for yy in range(a.h):
            for xx in range(a.w):
                r = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 + 0.25 * math.sin(xx * 1.7 + yy)
                if core[yy, xx] and r < 1:
                    a.put(xx, yy, "eg_hide", 1 if r < 0.7 else 2)
    cy = 30
    for s, reach in ((-1, 6), (1, 8)):
        wing = curve((cx + s, cy - 2), (cx + reach * 0.6 * s, cy - 6), (cx + reach * s, cy - 14), 16) + curve((cx + reach * s, cy - 14), (cx + reach * 1.05 * s, cy + 6), (cx + s, cy + 9), 20)
        for y, x in zip(*np.nonzero(shape(a, wing) & core)):
            r = math.hypot((x - cx) * 17 / reach / 1.05, (y - cy + 3) * 0.95)
            mat = "eg_gold" if r < 6 else "eg_turq" if r < 11 else "eg_carn" if r < 13 else "eg_lapis"
            a.put(x, y, mat, 2 if int(math.degrees(math.atan2(y - cy + 4, abs(x - cx) * 2)) // 13) % 2 == 0 and mat != "eg_gold" else 1)
        path(a, wing[:17], "eg_gold", 0)
    a.fill(a.mask("ellipse", [cx - 3, cy - 6, cx + 3, cy + 9]), "eg_lapis", 1), a.fill(a.mask("ellipse", [cx - 2, cy - 10, cx + 2, cy - 5]), "eg_lapis", 1)
    line(a, [(cx - 2, cy - 1), (cx - 2, cy + 5)], "eg_lapis", 0), line(a, [(cx + 3, cy), (cx + 2, cy + 6)], "eg_lapis", 2)
    line(a, [(cx - 3, cy - 2), (cx + 3, cy - 2)], "eg_gold", 1), line(a, [(cx, cy - 1), (cx, cy + 8)], "eg_gold", 1)
    for s in (-1, 1):
        path(a, [(cx + s, cy - 9), (cx + 3 * s, cy - 12), (cx + 2 * s, cy - 15)], "eg_gold", 1)
        path(a, [(cx + 2 * s, cy + 8), (cx + 3 * s, cy + 11), (cx + 3 * s, cy + 13)], "eg_gold", 1)
    a.fill(a.mask("ellipse", [cx - 3, cy - 23, cx + 3, cy - 14]), "eg_gold", 1), a.fill(a.mask("ellipse", [cx - 2, cy - 22, cx + 2, cy - 15]), "eg_carn", 1)
    a.put(cx - 1, cy - 20, "eg_carn", 0), a.put(cx - 1, cy - 19, "eg_carn", 0), a.put(cx + 1, cy - 16, "eg_carn", 2)


# ---- what hangs from them ------------------------------------------------------------------------------------------------------------
def beads(a):
    """Three strings of beads, each a drop at its end."""
    for x, tilt in ((3, -1), (7, 0), (11, 1)):
        for i, (y, mat) in enumerate(((3, "eg_lapis"), (7, "eg_carn"), (11, "eg_turq"), (15, "eg_lapis"))):
            xx = x + round(tilt * i * 0.4)
            rect(a, [xx - 1, y, xx + 1, y + 2], mat, 1), a.put(xx - 1, y, mat, 0), a.put(xx + 1, y + 2, mat, 2)
            line(a, [(xx - 1, y + 3), (xx + 1, y + 3)], "eg_gold", 1)
        a.fill(shape(a, [(xx - 1, 19), (xx + 1, 19), (xx + 1, 23), (xx, 24), (xx - 1, 23)]), "eg_gold", 1), a.put(xx - 1, 20, "eg_gold", 0)
    rect(a, [2, 1, 12, 2], "eg_gold", 1), line(a, [(2, 1), (12, 1)], "eg_gold", 0)


def linen(a):
    """A long ribbon, red and turquoise, cut like a swallow's tail."""
    for y in range(1, 21):
        x = 3 + round(1.4 * math.sin(y * 0.5))
        for d in range(4):
            if y > 18 and abs(d - 1.5) < y - 18:
                continue                                                          # cut like a swallow's tail
            stripe = y % 6 in (4, 5)
            a.put(x + d, y, "eg_turq" if stripe else "eg_carn", 0 if d == 0 else 2 if d == 3 else 1)


def ankh(a):
    """A small golden charm: the key of life."""
    ring = [(5 + 2.4 * math.cos(k * math.pi / 8), 4 + 3 * math.sin(k * math.pi / 8)) for k in range(17)]
    path(a, ring, "eg_gold", 1), path(a, ring[8:13], "eg_gold", 0)
    rect(a, [1, 7, 9, 8], "eg_gold", 1), line(a, [(1, 7), (9, 7)], "eg_gold", 0), rect(a, [4, 8, 6, 14], "eg_gold", 1), line(a, [(4, 9), (4, 14)], "eg_gold", 0), line(a, [(6, 9), (6, 14)], "eg_gold", 2)
    a.put(5, 8, "eg_carn", 1)


ar.HANGS.update({"e_flail": ((4, 13), beads, (15, 26), (7, 1)), "e_spear": ((54, 17), linen, (9, 24), (4, 1)), "e_staff": ((39, 23), ankh, (11, 16), (5, 1))})

EGYPTIAN = [
    ("E1  star-iron dagger", e_dagger, (59, 15), (43, 7), 30, "one hand, dagger"),
    ("E2  sickle sword", e_sword, (83, 33), (65, 16), 35, "one hand, sword"),
    ("E3  two-eyed axe", e_axe, (70, 47), (56, 23), 35, "one hand, axe"),
    ("E4  painted stone mace", e_mace, (66, 25), (51, 12), 35, "one hand, mace"),
    ("E5  key of life", e_wand, (49, 25), (35, 12), 30, "one hand, wand (casts)"),
    ("E6  scarab shield", e_shield, (43, 63), (21, 31), 0, "far arm, shield"),
    ("E7  long sickle sword", e_long, (120, 35), (91, 17), 35, "two hands, long sword"),
    ("E8  lotus spear", e_spear, (128, 31), (80, 15), 25, "two hands, spear"),
    ("E9  beast-headed staff", e_staff, (118, 43), (72, 21), 55, "two hands, staff (casts)"),
    ("E10  feather of truth", e_feather, (145, 41), (112, 20), 35, "great sword"),
    ("E11  obelisk hammer", e_obelisk, (117, 61), (82, 30), 40, "great hammer"),
    ("E12  toothed moon (extra)", e_moon, (64, 65), (49, 32), 30, "one hand, sickle"),
    ("E13  royal flail (extra)", e_flail, (55, 17), (41, 8), 35, "one hand"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    im = ar.panel("EGYPTIAN ARSENAL, draft  (four times art size, then in her hand)", EGYPTIAN)
    im.save(os.path.join(out, "egyptian.png"))
    print(im.size)


if __name__ == "__main__":
    main(sys.argv[1])
