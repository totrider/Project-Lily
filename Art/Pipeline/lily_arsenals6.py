"""Review sheet: the elven weapon set (Design/weapon-sets.md): one of every type and two extras. Pale green silver, leaves and folded wings,
no straight line where a curve will do, tawny braided grips that end in a split tail like a swallow's.
Same rules as lily_arsenals: points left, grip on the middle row, three pixels thick where she holds it, a cutting edge on the underside.
Usage: python -I lily_arsenals6.py <out_dir>  -> elven.png"""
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
    "el_silver": ("f4fae8", "c2cfb6", "889a82", "26332a"),
    "el_dim": ("c2cfb6", "93a58c", "647660", "26332a"),
    "el_edge": ("ffffff", "ecf6ea", "b4c8b8", "26332a"),
    "el_gold": ("fff2b4", "dcbc60", "98783a", "3a2c10"),
    "el_leaf": ("c4f088", "70b44c", "3a763c", "14301c"),
    "el_hide": ("d8a262", "9c6636", "643e22", "28160c"),
    "el_bark": ("d8c8a8", "a08c70", "6a5a48", "2a2018"),
    "el_moon": ("ffffff", "c4e4ff", "80a8e4", "2c4478"),
    "el_bloom": ("ffffff", "e6d6ff", "b090e0", "443068"),
    "el_lily": ("ffffff", "f2f0e0", "c4c8b0", "343c2c"),
    "el_heart": ("fff6b0", "f4c84c", "c48424", "4a2c0c"),
})


def smooth(keys, x):
    """The height at column x of a line through the keys (x, y), eased from key to key so it never has a corner."""
    for (x0, y0), (x1, y1) in zip(keys, keys[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / max(1e-9, x1 - x0)
            return y0 + (y1 - y0) * t * t * (3 - 2 * t)
    return keys[0][1] if x < keys[0][0] else keys[-1][1]


def leaf_blade(a, top, bottom, mid=None, mat="el_silver", keen=2, both=False):
    """A blade between two eased lines: a midrib like a leaf's, lit above it, shaded below, the underside ground white (both = the back too)."""
    for x in range(int(top[0][0]), int(top[-1][0]) + 1):
        y0, y1 = round(smooth(top, x)), round(smooth(bottom, x))
        rib = round(smooth(mid, x)) if mid else (y0 + y1) // 2
        for y in range(y0, y1 + 1):
            deep = y1 - y
            if deep < keen and y >= rib:
                a.put(x, y, "el_edge", deep)
            elif both and y - y0 < 1:
                a.put(x, y, "el_edge", 0)
            elif y == rib:
                a.put(x, y, mat, 0)
            elif y < rib:
                a.put(x, y, mat, 0 if y == y0 else 1)
            else:
                a.put(x, y, mat, 2 if y == rib + 1 else 1)


def feather(a, x, y, angle, length, width, bend=0.0, mat="el_silver"):
    """One feather from its root: round at the tip, a quill along it, its lower side in shadow so the next one stands off. angle in degrees,
    0 = to the right, 90 = up; bend = how far it curls (degrees over its length). Returns its tip."""
    pts, t = [(x, y)], math.radians(angle)
    n = max(6, int(length))
    for k in range(n):
        t += math.radians(bend) / n
        pts.append((pts[-1][0] + math.cos(t) * length / n, pts[-1][1] - math.sin(t) * length / n))
    m = np.zeros((a.h, a.w), dtype=bool)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    for k, (px, py) in enumerate(pts):
        u = k / n
        r = width / 2 * min(1.0, 0.45 + 1.2 * u) * (1.0 if u < 0.8 else math.sqrt(max(0.0, 1 - ((u - 0.8) / 0.22) ** 2)))
        m |= (xx - px) ** 2 + (yy - py) ** 2 <= r * r + 0.15
    p = np.pad(m, 1)
    up, down = ~p[:-2, 1:-1] | ~p[1:-1, :-2], ~p[2:, 1:-1] | ~p[1:-1, 2:]
    for yy_, xx_ in zip(*np.nonzero(m)):
        a.put(xx_, yy_, mat, 2 if down[yy_, xx_] else 0 if up[yy_, xx_] else 1)
    if width >= 4:
        path(a, pts[1:int(n * 0.75)], mat, 2)
    return pts[-1]


def leaf(a, x, y, angle, length=7, width=3.4, mat="el_leaf", bend=20):
    """A leaf on its stalk: pointed at both ends, lit half and shaded half."""
    t = math.radians(angle)
    for k in range(int(length * 2) + 1):
        u = k / (length * 2)
        t2 = t + math.radians(bend) * u
        px, py = x + math.cos(t2) * length * u, y - math.sin(t2) * length * u
        r = width / 2 * math.sin(math.pi * min(1, u * 1.02)) ** 0.8 if 0 < u < 1 else 0
        nx, ny = -math.sin(t2), -math.cos(t2)
        for d in np.arange(-r, r + 0.01, 0.5):
            lit = ny * d < 0 or (abs(ny) < 0.2 and nx * d < 0)
            a.put(round(px + nx * d), round(py + ny * d), mat, 0 if lit and abs(d) > 0.5 else 1 if abs(d) <= 0.5 else 2)


def grip(a, x0, x1, c):
    """Braided leather, three pixels thick."""
    for x in range(x0, x1 + 1):
        k = (x - x0) % 4
        for d in (-1, 0, 1):
            a.put(x, c + d, "el_hide", 2 if k == (d + 1) else 0 if k == (d + 2) % 4 and d < 1 else 1)


def tail(a, x, c, size=5):
    """The end of a grip: it splits in two and curls away, like a swallow's tail."""
    collar(a, x, x + 1, c, 1, "el_silver")
    for s in (-1, 1):
        m = tube(a, curve((x + 1, c), (x + size * 0.7, c + s * 0.5), (x + size, c + s * (size - 1)), 12), (2.6, 1.0))
        relief(a, m, "el_silver")
    a.put(x, c, "el_gold", 0)


def bird(a, x, y, s=1, eye="el_gold", mat="el_silver"):
    """An eagle's head looking left, its neck at (x, y): s = size. Returns nothing."""
    q = lambda pts: [(x + px * s, y + py * s) for px, py in pts]
    m = shape(a, q([(2, -4), (-3, -5), (-7, -4), (-11, -3), (-14, 0), (-14, 4), (-12, 2), (-9, 1), (-6, 3), (-2, 4), (2, 4)]))
    relief(a, m, mat)
    path(a, q([(-13, 1), (-9, 0), (-6, 0)]), mat, 2)
    a.put(round(x - 5 * s), round(y - 2 * s), eye, 0), a.put(round(x - 6 * s), round(y - 2 * s), mat, 3), a.put(round(x - 4 * s), round(y - 3 * s), mat, 2), a.put(round(x - 6 * s), round(y - 3 * s), mat, 2)


# ---- one hand ------------------------------------------------------------------------------------------------------------------------
def v_knife(a):
    """The leaf knife: one long curl of silver, its back breaking up into three small feathers before the grip."""
    c = a.h // 2
    for x, y, ang, n in ((29, c - 2, 146, 10), (34, c - 2, 134, 11), (39, c - 1, 122, 12)):
        leaf(a, x, y, ang, n, 3.6, "el_silver", bend=26)
    leaf_blade(a, [(1, c - 5), (10, c - 5), (24, c - 3), (39, c - 2)], [(1, c - 5), (6, c - 1), (18, c + 4), (30, c + 3), (39, c + 1)], [(1, c - 5), (12, c - 2), (26, c), (39, c)])
    leaf(a, 39, c + 1, 232, 9, 3.4, "el_silver", bend=-30)
    collar(a, 40, 41, c, 2, "el_gold"), grip(a, 42, 52, c), tail(a, 53, c, 4)


def v_sword(a):
    """The leaf sword: broadest a third of the way from its point, a vein along it, two half-opened wings for a guard."""
    c = a.h // 2
    leaf_blade(a, [(1, c), (12, c - 4), (20, c - 5), (36, c - 3), (52, c - 3)], [(1, c), (12, c + 4), (20, c + 5), (36, c + 3), (52, c + 3)], both=True)
    for x in range(14, 46, 6):                                                      # the veins
        path(a, [(x + 3, c), (x, c - 3)], "el_dim", 1), path(a, [(x + 3, c + 1), (x + 1, c + 2)], "el_dim", 2)
    for s in (-1, 1):
        for ang, n, x in ((84, 10, 57), (112, 13, 56), (142, 14, 54)):
            leaf(a, x, c + s * 2, ang if s < 0 else -ang, n, 4, "el_silver", bend=30 * -s)
    relief(a, a.mask("ellipse", [51, c - 3, 58, c + 3]), "el_silver")
    a.fill(a.mask("ellipse", [53, c - 1, 56, c + 1]), "el_moon", 1), a.put(54, c - 1, "el_moon", 0), a.put(56, c + 1, "el_moon", 2)
    grip(a, 59, 71, c), tail(a, 72, c)


def v_axe(a):
    """The wing axe: a swallow's wing for a blade, five feathers from the haft to the edge, with a window under its shoulder."""
    c = a.h // 2
    edge_ = curve((2, c + 11), (10, c + 26), (40, c + 21), 26)
    m = shape(a, edge_ + curve((40, c + 21), (29, c + 14), (26, c + 1), 14) + [(12, c + 1)] + curve((12, c + 1), (11, c + 8), (2, c + 11), 10))
    a.fill(m, "el_silver", 1)
    for x1, y1, x0 in ((8, 17, 14), (14, 21, 17), (22, 22, 20), (30, 21, 23)):                   # where one feather lies over the next
        q = curve((x0, c + 2), ((x0 + x1) / 2 + 1, c + 10), (x1, c + y1), 14)
        path(a, q, "el_silver", 2), path(a, [(x - 1, y) for x, y in q], "el_silver", 0)
    d = shrink_to_edge(m)
    for y, x in zip(*np.nonzero(m)):
        if y > c + 9 and 1 <= d[y, x] <= 3:
            a.put(x, y, "el_edge", (0, 0, 1)[d[y, x] - 1])
    path(a, curve((40, c + 21), (29, c + 14), (26, c + 1), 14), "el_silver", 2)
    path(a, curve((12, c + 1), (11, c + 8), (2, c + 11), 10), "el_silver", 0)
    hole = shape(a, curve((24, c + 5), (27, c + 12), (31, c + 16), 8) + curve((31, c + 16), (23, c + 13), (22, c + 6), 8))
    a.mat[hole] = ""
    shaft(a, 8, 44, c, 1, "el_silver")
    for x in range(28, 44, 7):
        path(a, [(x, c), (x + 3, c), (x + 5, c - 1)], "el_gold", 1)
    for ang, n in ((84, 10), (56, 13), (30, 15)):                                       # the other wing, small and folded
        leaf(a, 14, c - 1, ang, n, 4, "el_silver", bend=-20)
    relief(a, tube(a, curve((9, c), (4, c - 1), (3, c - 6), 10), (3, 1.2)), "el_silver")
    collar(a, 11, 12, c, 2, "el_gold"), collar(a, 25, 26, c, 2, "el_gold")
    collar(a, 45, 46, c, 2, "el_gold"), grip(a, 47, 62, c), tail(a, 63, c)


def shrink_to_edge(m):
    """How deep each pixel of a shape lies under its lower side: 1 = the last one before the open air below, 2 = the next."""
    d = np.zeros(m.shape, dtype=int)
    for x in range(m.shape[1]):
        ys = np.nonzero(m[:, x])[0]
        if len(ys):
            d[ys, x] = ys.max() - ys + 1
    return d


def v_mace(a):
    """The bud mace: a flower that has not opened yet, four silver petals tight round it, and gold where it is about to."""
    c = a.h // 2
    a.fill(a.mask("ellipse", [3, c - 5, 16, c + 5]), "el_heart", 1), a.fill(a.mask("ellipse", [3, c - 4, 11, c + 1]), "el_heart", 0)
    for s, up in ((1, 11), (-1, 11)):                                               # the outer petals, tips standing off
        back = curve((29, c + s * 2), (20, c + s * (up + 5)), (4, c + s * (up + 1)), 18)
        front = curve((4, c + s * (up + 1)), (12, c + s * (up - 4)), (14, c), 14)
        m = shape(a, back + front + [(29, c)])
        relief(a, m, "el_silver")
        path(a, curve((26, c + s * 3), (18, c + s * 10), (9, c + s * 10), 12), "el_silver", 2 if s > 0 else 1)
    m = shape(a, curve((29, c - 4), (14, c - 9), (1, c), 18) + curve((1, c), (14, c + 9), (29, c + 4), 18))          # and the one toward us
    relief(a, m, "el_silver")
    path(a, [(5, c), (27, c)], "el_silver", 0), path(a, [(8, c + 1), (27, c + 1)], "el_silver", 2)
    for x in (12, 18, 24):
        path(a, [(x + 2, c), (x - 1, c - 3)], "el_dim", 1), path(a, [(x + 2, c + 1), (x - 1, c + 4)], "el_dim", 2)
    for s in (-1, 1):                                                              # the green below the flower
        leaf(a, 31, c + s, 150 * -s, 9, 3.6, bend=18 * s)
    relief(a, a.mask("ellipse", [28, c - 3, 33, c + 3]), "el_leaf")
    shaft(a, 33, 47, c, 1, "el_silver"), collar(a, 40, 41, c, 2, "el_gold"), collar(a, 48, 49, c, 2, "el_gold")
    grip(a, 50, 63, c), tail(a, 64, c)


def v_wand(a):
    """The silver twig: it was cut in spring and has never noticed. Three leaves, and a bud with a light in it."""
    c = a.h // 2
    twig = curve((8, c - 3), (16, c + 3), (26, c), 16) + [(48, c)]
    relief(a, tube(a, twig, (2.2, 3)), "el_silver")
    relief(a, tube(a, curve((20, c + 1), (16, c + 5), (12, c + 6), 8), (2, 1)), "el_silver")
    relief(a, tube(a, curve((28, c), (25, c - 4), (22, c - 6), 8), (2, 1)), "el_silver")
    leaf(a, 22, c - 6, 150, 8, 4), leaf(a, 12, c + 6, 190, 7, 3.6, bend=-24), leaf(a, 31, c + 1, 236, 6, 3.4)
    disc(a, 6, c - 4, 2.6, "el_moon", 0)                                              # the bud: a drop of light with three petals round it
    leaf(a, 11, c - 3, 128, 9, 4, "el_bloom", bend=50), leaf(a, 11, c - 2, 216, 9, 4, "el_bloom", bend=-50)
    leaf(a, 12, c - 3, 172, 8, 3, "el_bloom", bend=0), leaf(a, 11, c - 3, 60, 5, 2.6), leaf(a, 11, c - 2, 290, 5, 2.6)
    a.put(4, c - 5, "el_moon", 0), a.put(3, c - 4, "el_moon", 1), a.put(3, c - 5, "el_moon", 0), a.put(4, c - 3, "el_moon", 1)
    shaft(a, 32, 46, c, 1, "el_silver")
    path(a, [(33, c), (45, c)], "el_silver", 1)
    for x in range(34, 46, 4):                                                      # a thread of gold round the end she holds
        path(a, [(x, c - 1), (x + 1, c), (x + 2, c + 1)], "el_gold", 1)
    tail(a, 47, c, 4)


def v_shield(a):
    """The swan shield: two wings folded over one another, their feathers running down to the point, the moon between their shoulders."""
    w, h, cx = a.w - 3, a.h - 2, a.w // 2
    right = curve((cx, 1), (cx + 7, 5), (cx + 13, 6), 10) + curve((cx + 13, 6), (w + 2, 14), (w - 1, 28), 14) + curve((w - 1, 28), (w - 5, 46), (cx, h), 20)
    out = right + [(2 * cx - x, y) for x, y in reversed(right)]
    m = shape(a, out)
    a.fill(m, "el_dim", 1)
    inner = ar.shrunk(m, 1)
    for s in (-1, 1):                                                              # the long feathers, outside in, each lying over the last
        for k in range(6):
            x0, y0 = cx + s * (15 - k * 2.4), 17 + k * 1.2
            L = 26 + k * 5
            pts = curve((x0, y0), (x0 + s * (4 - k * 1.1), y0 + L * 0.55), (cx + s * max(1.6, 13 - k * 2.6), min(h - 4, y0 + L)), 26)
            fm = tube(a, pts, (5.6, 3.4)) & inner
            p = np.pad(fm, 1)
            for y, x in zip(*np.nonzero(fm)):
                near = ~p[y + 1, x + 1 - s] or ~p[y + 2, x + 1]
                a.put(x, y, "el_silver", 2 if not p[y + 1, x + 1 + s] or not p[y + 2, x + 1] else 0 if not p[y + 1, x + 1 - s] else 1)
    for y0, r in ((25, 4), (20, 3), (14, 3), (8, 3)):                                      # short ones over them, scalloped, row over row
        cover = inner & (np.mgrid[0:a.h, 0:a.w][0] <= y0 + 1)
        a.fill(cover, "el_silver", 1 if y0 > 20 else 1)
        w2 = r * 2
        for k in range(-5, 6):
            x0 = cx + k * w2 + (r if (y0 // 5) % 2 else 0)
            for x in range(x0 - r, x0 + r):
                y = y0 + round(math.sqrt(max(0, 1 - ((x + 0.5 - x0) / r) ** 2)) * 2.6) + abs(x0 - cx) // 7
                if inner[min(a.h - 1, y), max(0, min(a.w - 1, x))]:
                    a.fill(np.fromfunction(lambda yy, xx: (xx == x) & (yy <= y) & (yy > y0 - 2), (a.h, a.w)) & inner, "el_silver", 1)
                    a.put(x, y, "el_silver", 2)
                    if y0 <= 20:
                        a.put(x, y - 1, "el_silver", 0)
    edge = m & ~inner
    for y, x in zip(*np.nonzero(edge)):
        a.put(x, y, "el_gold", 0 if x < cx and y < 30 else 1 if y < 34 else 2)
    ridge = shape(a, [(cx, 2), (cx + 3, 12), (cx + 2, 30), (cx, h - 3), (cx - 2, 30), (cx - 3, 12)])
    relief(a, ridge, "el_gold")
    disc(a, cx, 21, 6.6, "el_gold", 2), disc(a, cx, 21, 5.4, "el_gold", 0)
    disc(a, cx, 21, 4.4, "el_moon", 1)
    for y in range(a.h):
        for x in range(a.w):
            if a.mat[y, x] == "el_moon":
                d = math.hypot(x - cx + 1.6, y - 19.6)
                a.put(x, y, "el_moon", 0 if d < 2.2 else 1 if d < 4.4 else 2)


def v_eagle(a):
    """The eagle: a war pick that looks where it is going: its hooked beak is what lands, its hackles stand up at the back."""
    whole, a = a, lh.Art(a.w - 2, a.h)
    c = a.h // 2
    q = lambda pts: [(13 - up, c + fwd) for fwd, up in pts]                               # an eagle's profile (forward, up) turned so that it looks down
    for ang, n, x in ((116, 9, 7), (88, 11, 11), (62, 12, 15), (38, 12, 18)):               # the hackles
        leaf(a, x, c - 4, ang, n, 5, "el_dim" if ang in (88, 38) else "el_silver", bend=-30)
    shaft(a, 18, 48, c, 1, "el_silver")
    for k, (x, ang, n) in enumerate(((24, 10, 22), (24, 20, 17), (24, 34, 12))):               # and a folded wing along the haft
        leaf(a, x, c - 2, ang, n, 4, "el_silver" if k != 1 else "el_dim", bend=-10)
    head = shape(a, q([(-7, 5), (-3, 9), (4, 10), (9, 8), (13, 6), (13, -4), (9, -5), (6, -7), (-1, -9), (-7, -8)]))
    relief(a, head, "el_silver")
    beak = shape(a, q([(11, 6), (16, 6), (21, 3), (24, -2), (26, -9), (21, -6), (17, -3), (11, -4)]))
    relief(a, beak, "el_gold")
    path(a, q([(11, -2), (15, -1), (18, -2)]), "el_gold", 2), path(a, q([(8, -4), (10, -3)]), "el_silver", 3)         # its mouth
    a.put(*[round(v) for v in q([(13, 3)])[0]], "el_gold", 3)
    a.fill(shape(a, q([(5, 3), (8, 3), (8, 1), (5, 0)])), "el_heart", 1), a.put(*q([(7, 2)])[0], "el_heart", 3), a.put(*q([(6, 1)])[0], "el_heart", 0)
    path(a, q([(3, 5), (7, 4), (11, 2)]), "el_silver", 3), path(a, q([(2, 6), (7, 5), (11, 3)]), "el_silver", 0)           # and its brow, never pleased
    for f, u in ((-4, 3), (-4, -2), (-1, 6), (-1, 0), (-1, -5), (2, -3), (-5, 7)):
        path(a, q([(f, u + 1), (f + 1, u), (f, u - 1)]), "el_silver", 2)
    collar(a, 22, 23, c, 2, "el_gold")
    collar(a, 48, 49, c, 2, "el_gold"), grip(a, 50, 64, c), tail(a, 65, c)
    whole.mat[:, 2:], whole.tone[:, 2:] = a.mat, a.tone


def v_whip(a):
    """The willow whip: a silver handle; what is at its end is a branch of the old willow by the water (WILLOW)."""
    c = a.h // 2
    shaft(a, 7, 24, c, 1, "el_silver")
    relief(a, tube(a, curve((9, c), (4, c - 1), (4, c + 5), 12), (3.4, 2)), "el_silver")
    for ang, n in ((58, 8), (28, 11)):
        leaf(a, 9, c - 1, ang, n, 3.2, bend=-16)
    leaf(a, 18, c + 1, 330, 6, 3, bend=16)
    collar(a, 25, 26, c, 2, "el_gold"), grip(a, 27, 41, c), tail(a, 42, c)


# ---- two hands -----------------------------------------------------------------------------------------------------------------------
def v_long(a):
    """The long leaf: slim as a reed, bent the least bit, a vine of gold growing out of the guard toward the point."""
    c = a.h // 2
    low = [(1, c - 8), (8, c - 3), (30, c + 2), (56, c + 4), (80, c + 3)]
    leaf_blade(a, [(1, c - 8), (14, c - 6), (40, c - 2), (80, c - 3)], low, [(1, c - 8), (12, c - 4), (40, c), (80, c)])
    vine = [(x, smooth([(1, c - 8), (12, c - 4), (40, c), (80, c)], x) + 1.0 * math.sin(x * 0.62)) for x in range(34, 80)]
    path(a, vine, "el_gold", 1)
    for x in (38, 48, 58, 68):
        a.put(x, c - 1, "el_gold", 0), a.put(x + 5, c + 1, "el_gold", 0)
    for s in (-1, 1):                                                              # the guard: a pair of leaves, one opening forward, one back
        m = tube(a, curve((83, c), (84, c + 7 * s), (77, c + 11 * s), 14), (4.4, 1.4))
        relief(a, m, "el_silver")
        m = tube(a, curve((84, c), (87, c + 5 * s), (92, c + 6 * s), 12), (3.6, 1.2))
        relief(a, m, "el_silver")
    relief(a, a.mask("ellipse", [79, c - 4, 88, c + 4]), "el_silver")
    a.fill(a.mask("ellipse", [81, c - 2, 86, c + 2]), "el_leaf", 1), a.put(82, c - 1, "el_leaf", 0), a.put(83, c - 1, "el_leaf", 0), a.put(85, c + 1, "el_leaf", 2)
    grip(a, 89, 112, c), collar(a, 100, 101, c, 1, "el_silver"), tail(a, 113, c, 6)


def v_glaive(a):
    """The heron glaive: a long blade like a wing feather at the end of a long shaft, a heron's crest behind it."""
    c = a.h // 2
    shaft(a, 38, 122, c, 1, "el_bark")
    for ang, n in ((14, 17), (36, 15), (62, 11)):
        leaf(a, 40, c - 2, ang, n, 3.6, "el_silver", bend=-18)
    leaf_blade(a, [(1, c - 11), (10, c - 11), (26, c - 6), (44, c - 2)], [(1, c - 11), (8, c - 5), (22, c + 4), (34, c + 5), (44, c + 2)], [(1, c - 11), (12, c - 7), (28, c - 1), (44, c)], keen=3)
    for x in range(14, 40, 5):
        y = smooth([(1, c - 11), (12, c - 7), (28, c - 1), (44, c)], x)
        path(a, [(x + 3, y), (x, y - 2)], "el_dim", 1)
    relief(a, tube(a, curve((44, c + 1), (40, c + 8), (33, c + 10), 12), (3.6, 1.2)), "el_silver")
    collar(a, 44, 45, c, 2, "el_gold"), shaft(a, 46, 56, c, 1, "el_silver"), collar(a, 57, 58, c, 2, "el_gold")
    for x in (64, 104):                                                            # it is still a sapling, here and there
        leaf(a, x, c - 1, 32, 7, 3.4)
    leaf(a, 112, c + 1, 326, 6, 3.2)
    collar(a, 70, 71, c, 2, "el_gold"), grip(a, 72, 92, c), collar(a, 93, 94, c, 2, "el_gold")
    tail(a, 121, c, 6)


def v_staff(a):
    """The living branch: it reaches round the moon and holds it, and flowers for whoever carries it (BLOSSOM)."""
    whole, a = a, lh.Art(a.w - 2, a.h)
    c = a.h // 2
    mx, my = 15, c - 2
    relief(a, tube(a, curve((38, c), (28, c + 3), (22, c + 10), 12) + curve((22, c + 10), (8, c + 14), (3, c + 2), 14) + curve((3, c + 2), (2, c - 8), (9, c - 12), 12), (4.4, 1.6)), "el_bark")
    relief(a, tube(a, curve((36, c), (30, c - 8), (22, c - 12), 12) + curve((22, c - 12), (17, c - 15), (14, c - 14), 8), (4, 1.4)), "el_bark")
    disc(a, mx, my, 7, "el_moon", 1)
    for y in range(a.h):
        for x in range(a.w):
            if a.mat[y, x] == "el_moon":
                d = math.hypot(x - mx + 2.4, y - my + 2.4)
                a.put(x, y, "el_moon", 0 if d < 4 else 1 if d < 7.4 else 2)
    for x, y in ((17, my + 2), (18, my + 2), (12, my + 3), (18, my - 2)):
        a.put(x, y, "el_moon", 2)
    relief(a, tube(a, curve((30, c + 3), (22, c + 3), (18, c + 7), 10), (2.2, 1)), "el_bark")            # a twig across it
    for x, y, ang, n in ((9, c - 13, 160, 7), (23, c - 13, 60, 8), (29, c - 8, 40, 7), (3, c + 5, 230, 6), (20, c + 12, 280, 7), (30, c + 4, 300, 8), (14, c - 14, 110, 6)):
        leaf(a, x, y, ang, n, 4)
    pts = [(36, c)] + [(x, c + (0.7 * math.sin(x * 0.21) if x < 62 or x > 92 else 0)) for x in range(38, 114)]
    relief(a, tube(a, pts, 3.2), "el_bark")
    shaft(a, 64, 92, c, 1, "el_bark")
    for x, y in ((44, 0), (52, 1), (98, 0), (106, 1)):
        a.put(x, c + y, "el_bark", 3), a.put(x + 1, c + y, "el_bark", 2)
    leaf(a, 50, c - 1, 130, 7, 3.4), leaf(a, 102, c + 1, 320, 6, 3.2)
    collar(a, 66, 67, c, 2, "el_gold"), grip(a, 68, 87, c), collar(a, 88, 89, c, 2, "el_gold")
    relief(a, tube(a, curve((112, c), (117, c), (119, c + 3), 8), (3, 1)), "el_bark"), relief(a, tube(a, curve((112, c), (116, c - 1), (118, c - 4), 8), (2.4, 1)), "el_bark")
    whole.mat[:, 2:], whole.tone[:, 2:] = a.mat, a.tone


# ---- great ---------------------------------------------------------------------------------------------------------------------------
def v_wing(a):
    """The great wing: a sword as long as she is tall whose back is a wing, feather over feather, and whose front is one clean edge."""
    c = a.h // 2
    n = 13
    for k in range(n):                                                              # from the hilt outward, each one longer, lying back along the blade
        u = k / (n - 1)
        x = 98 - 76 * u
        feather(a, x, c - 3 - 2 * u, 134 + 28 * u, 13 + 7 * math.sin(math.pi * min(1, u * 1.1)), 6, 16, "el_silver" if k % 2 == 0 else "el_dim")
    top = [(1, c - 10), (14, c - 7), (40, c - 4), (100, c - 3)]
    low = [(1, c - 10), (8, c - 2), (30, c + 6), (62, c + 9), (88, c + 7), (100, c + 3)]
    mid = [(1, c - 10), (12, c - 5), (40, c), (100, c)]
    leaf_blade(a, top, low, mid, keen=4)
    for x in range(1, 101):                                                        # (a wider ground edge)
        y1 = round(smooth(low, x))
        for d, t in ((0, 0), (1, 0), (2, 1), (3, 2)):
            if a.mat[max(0, y1 - d), x] and y1 - d > smooth(mid, x) + 1:
                a.put(x, y1 - d, "el_edge", t)
    vine = [(x, smooth(mid, x) + 2 + 1.4 * math.sin(x * 0.3)) for x in range(30, 96)]
    path(a, vine, "el_gold", 1)
    for k, x in enumerate(range(33, 94, 5)):
        side = 1 if math.sin(x * 0.3) > 0 else -1
        y = round(smooth(mid, x) + 2 + 1.4 * math.sin(x * 0.3))
        a.put(x - 1, y + side, "el_gold", 0), a.put(x - 2, y + 2 * side, "el_gold", 0) if y + 2 * side > smooth(mid, x) + 1 else None
    for s in (-1, 1):                                                              # the guard: a swan's neck up and one down
        neck = curve((103, c), (105, c + 11 * s), (98, c + 13 * s), 16) + curve((98, c + 13 * s), (94, c + 14 * s), (93, c + 11 * s), 6)
        relief(a, tube(a, neck, (5, 2.4)), "el_silver")
        disc(a, 94, c + 12 * s, 1.6, "el_silver", 0), path(a, [(92, c + 12 * s), (90, c + 11 * s)], "el_gold", 1), a.put(94, c + 12 * s, "el_silver", 3)
    relief(a, a.mask("ellipse", [98, c - 5, 109, c + 5]), "el_silver")
    disc(a, 103, c, 3.2, "el_gold", 1), disc(a, 103, c, 2, "el_moon", 1), a.put(102, c - 1, "el_moon", 0), a.put(104, c + 1, "el_moon", 2)
    grip(a, 110, 138, c), collar(a, 123, 124, c, 2, "el_gold"), tail(a, 139, c, 7)


def v_lily(a):
    """The lily maul: two great lilies back to back on one stem. Lilies! Naturally it is the first one she wanted."""
    c = a.h // 2
    shaft(a, 14, 60, c, 1, "el_silver")
    for s in (-1, 1):
        Y = lambda n: c + s * n
        for x0, tip, wide in ((20, 5, 6), (20, 35, 6)):                                  # the petals behind
            t = 1 if tip > 20 else -1
            m = shape(a, curve((20, Y(3)), (20 + t * 5, Y(14)), (tip + t * 1, Y(24)), 14) + curve((tip + t * 1, Y(24)), (20 + t * 2, Y(27)), (20, Y(12)), 14))
            relief(a, m, "el_silver")
        bell = shape(a, curve((17, Y(2)), (12, Y(16)), (3, Y(24)), 16) + [(5, Y(26)), (8, Y(27)), (11, Y(24)), (14, Y(26)), (20, Y(30)), (26, Y(26)), (29, Y(24)), (32, Y(27)), (35, Y(26)), (37, Y(24))] + curve((37, Y(24)), (28, Y(16)), (23, Y(2)), 16))
        relief(a, bell, "el_lily")
        for t in (-1, 1):                                                          # folds, and the petals' edges curling over
            path(a, curve((20 + t, Y(5)), (20 + t * 4, Y(16)), (20 + t * 11, Y(24)), 14), "el_lily", 2)
            path(a, [(20 + 9 * t, Y(24)), (20 + 6 * t, Y(14)), (20 + 3 * t, Y(6))], "el_lily", 2)
            relief(a, tube(a, curve((20 + 13 * t, Y(22)), (20 + 17 * t, Y(22)), (20 + 18 * t, Y(18)), 8), (3, 1)), "el_lily")
        line(a, [(20, Y(8)), (20, Y(27))], "el_lily", 0)
        for t, n in ((-4, 22), (0, 23), (4, 22)):                                        # what is inside, just showing: gold
            a.put(20 + t, Y(n), "el_heart", 1), a.put(20 + t, Y(n + 1), "el_heart", 0), a.put(20 + t, Y(n + 2), "el_heart", 2), a.put(20 + t + 1, Y(n + 2), "el_heart", 1)
        for x, y in ((14, 21), (17, 19), (24, 20), (26, 22), (22, 17)):                      # freckles, like hers
            a.put(x, Y(y), "el_heart", 2)
        leaf(a, 23, Y(4), -40 * s, 14, 5, bend=24 * s), leaf(a, 17, Y(4), 180 + 40 * s, 13, 5, bend=-24 * s)
    relief(a, a.mask("ellipse", [14, c - 5, 26, c + 5]), "el_leaf")
    disc(a, 20, c, 2.6, "el_gold", 1), a.put(19, c - 1, "el_gold", 0), a.put(21, c + 1, "el_gold", 2)
    relief(a, tube(a, curve((14, c), (6, c), (5, c - 5), 10), (3, 1)), "el_leaf")                  # a tendril in front
    for x in range(30, 60, 6):                                                        # a tendril round the stem
        path(a, [(x, c - 1), (x + 2, c), (x + 3, c + 1)], "el_leaf", 1)
    collar(a, 60, 61, c, 2, "el_gold"), grip(a, 62, 102, c), collar(a, 82, 83, c, 2, "el_gold"), tail(a, 103, c, 7)


# ---- the shield on her arm (as lily_sets.held_tall) --------------------------------------------------------------------------------------
def held_swan(a):
    """The swan shield from the side: both wings foreshortened, the far one narrower, its silver thickness toward her."""
    W, h, cx = 20, a.h - 2, 9
    right = curve((cx, 1), (cx + 5, 5), (cx + 8, 6), 8) + curve((cx + 8, 6), (W + 1, 14), (W, 27), 12) + curve((W, 27), (W - 2, 45), (cx, h), 20)
    left = curve((cx, 1), (cx - 3, 5), (cx - 5, 6), 8) + curve((cx - 5, 6), (0, 14), (1, 27), 12) + curve((1, 27), (2, 45), (cx, h), 20)
    m = shape(a, right + left[::-1])
    edge(a, m, "el_dim", 3)
    a.fill(m, "el_silver", 1)
    inner = ar.shrunk(m, 1)
    for s, reach in ((-1, 7), (1, 10)):                                              # the long feathers, their tips running to the point
        n = 3 if s < 0 else 4
        for k in range(1, n + 1):
            x0 = cx + s * reach * k / (n + 0.6)
            q = curve((x0, 26), (x0 + s, 42), (cx + s * k * 0.8, 40 + 14 * (1 - k / (n + 1))), 20)
            for x, y in q:
                x, y = round(x), round(y)
                if inner[y, x]:
                    a.put(x, y, "el_silver", 2)
                    if s < 0 and inner[y, x - 1]:
                        a.put(x - 1, y, "el_silver", 0)
    for r, y0 in enumerate((11, 16, 21, 26)):                                           # the short ones, scalloped, row under row
        for x in range(1, W + 1):
            d = abs(x - cx) * (1.0 if x > cx else 1.4)
            y = y0 + (0, 1, 1, 0)[(int(d) + 2 * (r % 2)) % 4] + int(d) // 5
            if inner[y, x]:
                a.put(x, y, "el_silver", 2)
                if inner[y - 1, x]:
                    a.put(x, y - 1, "el_silver", 0 if x < 15 else 1)
    for y, x in zip(*np.nonzero(m & ~inner)):
        a.put(x, y, "el_gold", 0 if x < cx and y < 30 else 1 if x < 16 else 2)
    ridge = shape(a, [(cx, 2), (cx + 2, 12), (cx + 1, 32), (cx, h - 3), (cx - 1, 32), (cx - 1, 12)])
    relief(a, ridge, "el_gold")
    a.fill(a.mask("ellipse", [cx - 5, 14, cx + 5, 28]), "el_gold", 2), a.fill(a.mask("ellipse", [cx - 5, 14, cx + 4, 27]), "el_gold", 0)
    a.fill(a.mask("ellipse", [cx - 3, 16, cx + 3, 26]), "el_moon", 2), a.fill(a.mask("ellipse", [cx - 3, 16, cx + 2, 25]), "el_moon", 1), a.fill(a.mask("ellipse", [cx - 2, 17, cx, 20]), "el_moon", 0)


# ---- what hangs from them ------------------------------------------------------------------------------------------------------------
def blossom(a):
    """A stalk of bluebells, five of them nodding from it, each with its lip curled up."""
    path(a, curve((6, 0), (7, 8), (5, 19), 20), "el_leaf", 1)
    for x, y, s in ((3, 5, 1), (10, 7, 1), (3, 11, 1), (9, 14, 1), (5, 19, 1)):
        a.put(x, y - 1, "el_leaf", 0), a.put(x + (1 if x < 6 else -1), y - 2, "el_leaf", 1)
        for dy, half in ((0, 0), (1, 1), (2, 1), (3, 2)):
            for d in range(-half, half + 1):
                a.put(x + d, y + dy, "el_bloom", 0 if d == -half and dy else 2 if d == half and dy else 1)
        a.mat[y + 3, x - 1] = a.mat[y + 3, x + 1] = ""
        a.put(x, y + 4, "el_heart", 0)


def leaves(a):
    """Three leaves on a thread."""
    line(a, [(5, 0), (5, 4)], "el_gold", 1)
    leaf(a, 5, 4, 236, 9, 4, bend=30), leaf(a, 5, 4, 304, 9, 4, bend=-30), leaf(a, 5, 4, 270, 13, 4, "el_silver", bend=0)


def willow(a):
    """A willow branch: thin and long, narrow leaves now on one side, now on the other, all the way down."""
    stem = [(8 + 0.9 * math.sin(y * 0.25), y) for y in range(0, 44)]
    path(a, stem, "el_hide", 1)
    for k, y in enumerate(range(3, 43, 4)):
        s = 1 if k % 2 else -1
        leaf(a, stem[y][0], y, 270 + 38 * s, 9 - k * 0.3, 2.4, "el_leaf", bend=-26 * s)
    leaf(a, stem[-1][0], 43, 270, 7, 2.4, bend=0)


ar.HANGS.update({"v_staff": ((13, 40), blossom, (15, 25), (6, 0)), "v_glaive": ((57, 21), leaves, (11, 19), (5, 0)), "v_whip": ((4, 19), willow, (17, 51), (8, 0))})

ELVEN = [
    ("L1  leaf knife", v_knife, (60, 25), (46, 12), 30, "one hand, dagger"),
    ("L2  leaf sword", v_sword, (79, 31), (64, 15), 35, "one hand, sword"),
    ("L3  wing axe", v_axe, (70, 51), (54, 25), 35, "one hand, axe"),
    ("L4  bud mace", v_mace, (71, 35), (56, 17), 35, "one hand, mace"),
    ("L5  silver twig", v_wand, (53, 27), (39, 13), 30, "one hand, wand (casts)"),
    ("L6  swan shield", v_shield, (45, 61), (22, 30), 0, "far arm, shield"),
    ("L7  long leaf", v_long, (121, 31), (95, 15), 35, "two hands, long sword"),
    ("L8  heron glaive", v_glaive, (129, 37), (82, 18), 25, "two hands, spear"),
    ("L9  living branch", v_staff, (124, 51), (79, 25), 55, "two hands, staff (casts)"),
    ("L10  great wing", v_wing, (148, 49), (116, 24), 35, "great sword"),
    ("L11  lily maul", v_lily, (112, 63), (76, 31), 40, "great hammer"),
    ("L12  eagle (extra)", v_eagle, (74, 57), (59, 28), 35, "one hand, war pick"),
    ("L13  willow whip (extra)", v_whip, (49, 27), (34, 13), 35, "one hand, flail"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    im = ar.panel("ELVEN ARSENAL, draft  (four times art size, then in her hand)", ELVEN)
    im.save(os.path.join(out, "elven.png"))
    print(im.size)


if __name__ == "__main__":
    main(sys.argv[1])
