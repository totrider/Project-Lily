"""Review sheet: the Japanese weapon set (Design/weapon-sets.md): one of every type and two extras, in black and red lacquer, brass and pale paper.
Same rules as lily_arsenals: points left, grip on the middle row, three pixels thick where she holds it, a cutting edge on the underside.
Usage: python -I lily_arsenals3.py <out_dir>  -> japanese.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import lily_arsenals as ar
import lily_hook as lh
from lily_arsenals import curve, path, shape
from lily_arsenals2 import collar, relief, tube
from lily_weapons2 import disc, line, poly, rect, shaft

lh.MAT.update({
    "jp_lac": ("66729c", "363f60", "232a44", "0e1122"),        # black lacquer
    "jp_red": ("ff8a64", "d63a2a", "96201f", "470c12"),        # red lacquer
    "jp_pink": ("ffe4ee", "ff9ebc", "d9648c", "7c2a48"),
    "jp_paper": ("ffffff", "f4ead2", "cdb993", "6b5636"),
    "jp_cord": ("86a6ec", "4464b8", "2a4080", "121c40"),
    "jp_fox": ("f0ffff", "8ce8ff", "4a9cf0", "1c4080"),        # fox fire
    "jp_pale": ("f8dca0", "dcae62", "a87a3a", "4c3214"),       # pale wood
})


def wrap(a, x0, x1, mat="jp_cord"):
    """A grip wound crosswise over pale ray skin: a diamond of it shows between the turns."""
    c = a.h // 2
    shaft(a, x0, x1, c, 1, mat)
    for x in range(x0, x1 + 1):
        k = (x - x0) % 4
        if k == 2:
            a.put(x, c, "jp_paper", 1)
        elif k == 0:
            a.put(x, c - 1, mat, 3), a.put(x, c + 1, mat, 3)


def sabre(a, x0, x1, w, bend, tip, temper, mat="ar_steel"):
    """A blade that rises toward its point: ridge above, the edge below; temper(x) = how many rows above the edge are polished bright there."""
    c, tops = a.h // 2, {}
    for x in range(x0, x1 + 1):
        t = (x1 - x) / (x1 - x0)
        top = round(c - (w - 1) / 2 - bend * t * t)
        low = top + w - 1 if x - x0 >= tip else top + round((w - 1) * math.sqrt((x - x0) / tip))
        tops[x] = top, low
        n = temper(x)
        for y in range(top, low + 1):
            up = low - y
            if up == 0:
                a.put(x, y, "ar_edge", 0)
            elif up < n:
                a.put(x, y, "ar_edge", 1)
            elif up < n + 1:
                a.put(x, y, "ar_edge", 2)
            else:
                a.put(x, y, mat, 0 if y == top else 2 if y == top + max(2, (w - n) // 2) else 1)
    return tops


def blossom(a, x, y, big=True):
    """A cherry blossom: five petals and a gold heart."""
    for k in range(5):
        t = -math.pi / 2 + k * 2 * math.pi / 5
        if big:
            disc(a, x + 2.2 * math.cos(t), y + 2.2 * math.sin(t), 1, "jp_pink", 0 if k in (0, 4) else 1)
        else:
            a.put(round(x + 1.2 * math.cos(t)), round(y + 1.2 * math.sin(t)), "jp_pink", 0 if k in (0, 4) else 1)
    a.put(round(x), round(y), "ar_gold", 1)


def swirl(a, x, y, r, mat, tone):
    """Three commas chasing each other in a ring."""
    for k in range(3):
        t0 = k * 2 * math.pi / 3 - 0.5
        disc(a, x + r * 0.5 * math.cos(t0), y + r * 0.5 * math.sin(t0), r * 0.27, mat, tone)
        path(a, [(x + r * (0.55 + 0.4 * n / 8) * math.cos(t0 + n * 0.2), y + r * (0.55 + 0.4 * n / 8) * math.sin(t0 + n * 0.2)) for n in range(9)], mat, tone)


# ---- one hand ------------------------------------------------------------------------------------------------------------------------
def j_prongs(a):
    """The three-pronged dagger: a long round spike, two short ones curling up beside it."""
    c = a.h // 2
    for x in range(1, 37):
        h = 0 if x < 9 else 1
        for d in range(-h, h + 1):
            a.put(x, c + d, "ar_steel", 0 if d < 0 or h == 0 else 1 if d == 0 else 2)
    for x in range(1, 7):
        a.put(x, c, "ar_edge", 0)
    for s in (-1, 1):
        pts = curve((36, c + s), (35, c + 11 * s), (25, c + 6 * s), 16) + curve((25, c + 6 * s), (20, c + 5 * s), (17, c + 9 * s), 12)
        relief(a, tube(a, pts, (3, 1.6)), "ar_steel")
        a.put(17, c + 9 * s, "ar_edge", 0)
    rect(a, [34, c - 3, 38, c + 3], "ar_brass", 1), line(a, [(34, c - 3), (38, c - 3)], "ar_brass", 0), line(a, [(34, c + 3), (38, c + 3)], "ar_brass", 2)
    rect(a, [35, c - 1, 37, c + 1], "jp_lac", 1), a.put(35, c - 1, "jp_lac", 0), a.put(37, c + 1, "jp_lac", 2)
    wrap(a, 39, 52, "jp_red")
    disc(a, 55, c, 2.4, "ar_brass"), a.put(54, c - 1, "ar_brass", 0)


def j_sword(a):
    """The blossom sword: a curved blade with a wavy temper line and petals drifting down it, a flower for a guard."""
    c = a.h // 2
    tops = sabre(a, 1, 57, 6, 6, 6, lambda x: 2 + (math.sin(x * 0.75) > 0.2))
    for x in (22, 36, 50):                                                       # blossoms, petals between them
        y = tops[x][0] + 2
        for dx, dy, tone in ((0, -1, 1), (-1, 0, 1), (1, 0, 2), (0, 1, 2), (0, 0, 0)):
            a.put(x + dx, y + dy, "jp_pink", tone)
    for x in (13, 29, 43):
        a.put(x, tops[x][0] + 2, "jp_pink", 2), a.put(x + 1, tops[x][0] + 1, "jp_pink", 1)
    rect(a, [56, c - 3, 58, c + 3], "ar_gold", 1), line(a, [(56, c - 3), (58, c - 3)], "ar_gold", 0)
    a.fill(a.mask("ellipse", [59, c - 7, 62, c + 7]), "ar_dark", 1)
    for y in (-6, -3, 0, 3, 6):
        a.put(59, c + y, "ar_gold", 0), a.put(60, c + y, "ar_gold", 1), a.put(61, c + y, "ar_gold", 2)
    wrap(a, 63, 80)
    a.fill(shape(a, [(81, c - 2), (84, c - 2), (85, c), (84, c + 2), (81, c + 2)]), "ar_gold")


def j_axe(a):
    """The temple axe: a long narrow neck, then a wide plain blade with three grooves, a heart cut through it."""
    c = a.h // 2
    shaft(a, 5, 60, c, 1, "jp_pale")
    m = shape(a, [(9, c - 4), (19, c - 4), (20, c + 6)] + curve((20, c + 6), (21, c + 12), (31, c + 17)) + curve((31, c + 17), (16, c + 24), (1, c + 18)) + curve((1, c + 18), (8, c + 10), (9, c - 4)))
    a.fill(m, "ar_dark", 1)
    rim = curve((31, c + 17), (16, c + 24), (1, c + 18), 60)
    for y, x in zip(*np.nonzero(m)):
        d = min(math.hypot(x - p[0], y - p[1]) for p in rim)
        if d < 5:
            a.put(x, y, "ar_edge", 0 if d < 1.2 else 1 if d < 3 + math.sin(x * 0.8) else 2)
    path(a, [(9, c - 4), (9, c + 2)] + curve((9, c + 2), (8, c + 11), (3, c + 16)), "ar_dark", 0)
    path(a, [(19, c - 3), (20, c + 6), (23, c + 12)], "ar_dark", 2)
    line(a, [(9, c - 4), (19, c - 4)], "ar_steel", 1)
    for x in (12, 14, 16):
        line(a, [(x, c + 3), (x, c + 7)], "ar_dark", 3), line(a, [(x + 1, c + 3), (x + 1, c + 7)], "ar_dark", 0)
    for x, y in ((13, 10), (15, 10), (12, 11), (13, 11), (14, 11), (15, 11), (16, 11), (13, 12), (14, 12), (15, 12), (14, 13)):
        a.put(x, c + y, "ar_gold", 0 if y == 10 or x == 12 else 1)
    rect(a, [9, c - 1, 19, c + 1], "ar_dark", 2), a.put(11, c, "ar_gold", 0), a.put(17, c, "ar_gold", 0)
    collar(a, 5, 7, c, 2, "ar_gold"), collar(a, 21, 22, c, 2, "ar_gold")
    for x in (25, 28):
        line(a, [(x, c - 1), (x, c + 1)], "jp_red", 1), a.put(x, c - 1, "jp_red", 0)
    wrap(a, 34, 56, "jp_lac")
    collar(a, 58, 61, c, 2, "ar_gold")


def j_club(a):
    """The demon's club: eight-sided iron, thicker toward its end, rows of blunt studs."""
    c = a.h // 2
    half = lambda x: 6.4 - 3.2 * max(0, x - 4) / 34
    for x in range(2, 39):
        h = round(half(x)) - (2 if x == 2 else 1 if x == 3 else 0)
        for d in range(-h, h + 1):
            f = d / max(1, h)
            a.put(x, c + d, "ar_dark", 0 if f < -0.45 else 1 if f < 0.4 else 2)
    for i, x in enumerate(range(6, 36, 5)):                                       # studs, every other row between the others
        h = round(half(x))
        rows = (-h - 1, 0, h + 1) if i % 2 == 0 else (-round(h * 0.55), round(h * 0.55))
        for d in rows:
            for u in (0, 1):
                for v in (0, 1):
                    a.put(x + u, c + d + (v if d <= 0 else -v), "ar_steel", 0 if u + v == 0 else 1 if u + v == 1 else 2)
    collar(a, 1, 2, c, 4, "ar_gold"), collar(a, 38, 40, c, 4, "ar_gold"), a.put(39, c, "jp_red", 0)
    wrap(a, 41, 58, "jp_red")
    disc(a, 61, c, 2.6, "ar_dark"), a.put(60, c - 1, "ar_steel", 0), a.put(62, c, "ar_gold", 1)


def j_wand(a):
    """The shrine wand: a white fox's head with red markings on a lacquered stick; folded paper hangs from its neck (STREAMERS)."""
    c = a.h // 2
    shaft(a, 14, 29, c, 1, "jp_red")
    m = shape(a, [(1, c + 3), (4, c), (7, c - 3), (10, c - 5), (16, c - 5), (18, c - 1), (17, c + 3), (12, c + 5), (6, c + 5), (2, c + 5)])
    a.fill(shape(a, [(10, c - 4), (13, c - 11), (15, c - 4)]), "jp_paper", 1), a.fill(shape(a, [(14, c - 4), (19, c - 10), (18, c - 2)]), "jp_paper", 2)
    line(a, [(12, c - 5), (13, c - 8)], "jp_red", 1), line(a, [(17, c - 5), (18, c - 7)], "jp_red", 1)
    a.fill(m, "jp_paper", 1)
    path(a, [(3, c + 1), (7, c - 3), (10, c - 5), (15, c - 5)], "jp_paper", 0), path(a, [(3, c + 5), (11, c + 5), (16, c + 3)], "jp_paper", 2)
    a.put(1, c + 3, "ar_dark", 3), a.put(2, c + 3, "ar_dark", 3), line(a, [(3, c + 4), (7, c + 3)], "jp_paper", 3)
    path(a, [(8, c), (10, c - 2), (12, c - 2)], "ar_dark", 3), path(a, [(9, c - 3), (12, c - 4)], "jp_red", 1), path(a, [(12, c), (15, c - 1)], "jp_red", 1), path(a, [(11, c + 2), (14, c + 2)], "jp_red", 1)
    a.put(9, c, "jp_fox", 1), a.put(10, c - 1, "jp_fox", 0)
    collar(a, 19, 21, c, 3, "ar_gold"), a.put(20, c, "jp_red", 0)
    wrap(a, 29, 42, "jp_lac")
    disc(a, 45, c, 2, "ar_gold"), a.put(44, c - 1, "ar_gold", 0)


def j_fan(a):
    """The iron war fan, spread: black ribs, red leaf with a gold sun."""
    c, px = a.h // 2, 38
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    r, t = np.hypot(xx - px, yy - c), np.degrees(np.arctan2(yy - c, px - xx))
    fan = (r <= 36.5) & (np.abs(t) <= 52)
    for y, x in zip(*np.nonzero(fan)):
        k = (t[y, x] + 52) / 13
        fold = k - math.floor(k)
        if r[y, x] < 15:
            if fold < 0.3 or fold > 0.72 or r[y, x] < 8:                        # bare ribs below the leaf
                a.put(x, y, "ar_dark", 0 if fold > 0.72 else 2)
        elif r[y, x] > 34.6:
            a.put(x, y, "ar_steel", 0 if t[y, x] < 10 else 1)                    # the sharpened rim
        else:
            a.put(x, y, "jp_red", 1 if fold < 0.5 else 2)
            if fold < 0.12:
                a.put(x, y, "ar_dark", 1)
    for y, x in zip(*np.nonzero(fan & (np.hypot(xx - (px - 25), yy - c) <= 7.2))):
        fold = (t[y, x] + 52) / 13 % 1
        a.put(x, y, "ar_gold", 1 if fold < 0.5 else 2)
        if fold < 0.12:
            a.put(x, y, "ar_gold", 0)
    rect(a, [37, c - 2, 41, c + 2], "ar_dark", 1), line(a, [(37, c - 2), (41, c - 2)], "ar_dark", 0)
    disc(a, 39, c, 1.4, "ar_gold", 1), a.put(38, c - 1, "ar_gold", 0)
    wrap(a, 42, 53, "jp_lac"), collar(a, 54, 56, c, 2, "ar_gold")


def j_sickle(a):
    """The chain sickle: a hooked blade across the end of a short haft; the chain and its weight hang from the butt (WEIGHT)."""
    c = a.h // 2
    shaft(a, 5, 55, c, 1, "jp_lac")
    outer = curve((9, c - 3), (11, c + 14), (33, c + 21), 24)
    inner = curve((33, c + 21), (18, c + 11), (17, c - 3), 24)
    m = shape(a, outer + inner)
    a.fill(m, "ar_steel", 1)
    for y, x in zip(*np.nonzero(m)):                                             # the inside of the hook is the edge
        d = min(math.hypot(x - p[0], y - p[1]) for p in inner)
        if d < 2.6 and y > c + 1:
            a.put(x, y, "ar_edge", 0 if d < 1.1 else 1)
    path(a, outer, "ar_steel", 2)
    for x, y in ((13, 5), (15, 9)):
        disc(a, x, c + y, 0.6, "ar_steel", 3)
    collar(a, 8, 18, c, 2, "ar_brass"), a.put(10, c, "jp_red", 0), a.put(16, c, "jp_red", 0), rect(a, [4, c - 1, 6, c + 1], "ar_brass", 1)
    for x in (22, 25, 28):
        line(a, [(x, c - 1), (x, c + 1)], "jp_red", 1), a.put(x, c - 1, "jp_red", 0)
    wrap(a, 32, 51, "jp_lac")
    collar(a, 53, 56, c, 2, "ar_brass")


# ---- two hands -----------------------------------------------------------------------------------------------------------------------
def j_wave_sword(a):
    """The breaking wave sword: a grip nearly as long as its blade, and a temper line like breaking waves, foam and all."""
    c = a.h // 2
    tops = sabre(a, 1, 72, 8, 7, 8, lambda x: 3)
    for x in range(7, 72):
        top, low = tops[x]
        k = (x % 11) / 11
        h = 3 + round(2.4 * math.sin(math.pi * k ** 1.7))
        for y in range(low - h, low):
            a.put(x, y, "jp_fox", 2 if y > low - 2 else 1)
        a.put(x, low - h, "jp_fox", 0)
        if k > 0.55 and k < 0.75:
            a.put(x, low - h - 1, "jp_paper", 0)
        a.put(x, low, "ar_edge", 0)
    collar(a, 73, 75, c, 4, "ar_gold")
    a.fill(a.mask("ellipse", [76, c - 6, 79, c + 6]), "ar_dark", 1), line(a, [(76, c - 3), (76, c + 3)], "ar_gold", 1)
    for y in (-5, 5):
        a.put(77, c + y, "ar_gold", 0), a.put(78, c + y, "ar_gold", 1)
    wrap(a, 80, 117)
    for x in (98,):
        collar(a, x, x + 1, c, 2, "ar_gold")
    a.fill(shape(a, [(118, c - 2), (121, c - 2), (122, c), (121, c + 2), (118, c + 2)]), "ar_gold")


def j_glaive(a):
    """The sweeping glaive: a broad curved blade with a hooked back on a long red shaft; a horsehair tuft hangs at its neck (TUFT)."""
    c = a.h // 2
    shaft(a, 38, 121, c, 1, "jp_red")
    tops = sabre(a, 1, 37, 8, 8, 9, lambda x: 3 + (math.sin(x * 0.7) > 0))
    top = tops[24][0]
    a.fill(shape(a, [(20, top + 1), (17, top - 5), (24, top - 2), (30, top + 1)]), "ar_steel", 1), path(a, [(17, top - 5), (24, top - 2), (30, top)], "ar_steel", 0)
    line(a, [(14, tops[14][0] + 3), (32, tops[32][0] + 3)], "ar_dark", 1)
    a.fill(a.mask("ellipse", [38, c - 6, 41, c + 6]), "ar_gold"), line(a, [(39, c - 3), (39, c + 3)], "ar_gold", 0)
    for x in (43, 47, 51):
        collar(a, x, x + 1, c, 2, "ar_gold")
    for x in range(55, 68, 3):
        line(a, [(x, c - 1), (x + 1, c + 1)], "jp_lac", 1)
    wrap(a, 70, 90, "jp_lac")
    collar(a, 68, 69, c, 2, "ar_gold"), collar(a, 91, 92, c, 2, "ar_gold")
    a.fill(shape(a, [(118, c - 2), (121, c - 2), (125, c), (121, c + 2), (118, c + 2)]), "ar_dark")


def j_ring_staff(a):
    """The pilgrim's ringed staff: a gold loop with a lantern of fox fire in it, loose rings on both sides; a paper charm hangs below (CHARM)."""
    c = a.h // 2
    shaft(a, 32, 110, c, 1, "jp_lac")
    for s in (-1, 1):
        for x, y in ((12, 11), (19, 12), (26, 9)):                               # the loose rings
            ring = [(x + 3.4 * math.cos(k * math.pi / 8), c + s * y + 3.4 * math.sin(k * math.pi / 8)) for k in range(17)]
            path(a, ring, "ar_brass", 1), path(a, ring[8:13], "ar_brass", 0), path(a, ring[0:5], "ar_brass", 2)
        loop = curve((4, c), (9, c + 13 * s), (20, c + 9 * s), 16) + curve((20, c + 9 * s), (28, c + 6 * s), (31, c), 16)
        relief(a, tube(a, loop, 2.6), "ar_gold")
    a.fill(shape(a, [(1, c), (4, c - 3), (8, c - 1), (8, c + 1), (4, c + 3)]), "ar_gold")
    a.fill(shape(a, [(10, c), (15, c - 4), (20, c - 4), (25, c), (20, c + 4), (15, c + 4)]), "jp_fox", 1)                 # the flame
    a.fill(shape(a, [(12, c), (16, c - 2), (20, c), (16, c + 2)]), "jp_fox", 0), path(a, [(15, c + 4), (20, c + 4), (25, c)], "jp_fox", 2)
    rect(a, [26, c - 1, 30, c + 1], "ar_gold", 1), line(a, [(26, c - 1), (30, c - 1)], "ar_gold", 0)
    for x, h in ((31, 3), (36, 2), (40, 2), (62, 2), (84, 2)):
        collar(a, x, x + 1, c, h, "ar_gold")
    for x in range(44, 60, 4):
        line(a, [(x, c - 1), (x, c + 1)], "jp_red", 1), a.put(x, c - 1, "jp_red", 0)
    wrap(a, 64, 83, "jp_red")
    a.fill(shape(a, [(108, c - 2), (112, c - 1), (114, c), (112, c + 1), (108, c + 2)]), "ar_gold")


def j_catcher(a):
    """The catching fork: two wide horns to pin a runaway by the middle, thorns along the neck so nobody grabs it."""
    c = a.h // 2
    shaft(a, 26, 118, c, 1, "jp_pale")
    for s in (-1, 1):
        horn = curve((27, c), (24, c + 14 * s), (12, c + 13 * s), 16) + curve((12, c + 13 * s), (4, c + 13 * s), (2, c + 20 * s), 14)
        relief(a, tube(a, horn, (5, 2)), "ar_dark")
        a.put(2, c + 20 * s, "ar_steel", 0), a.put(3, c + 18 * s, "ar_steel", 0)
        for x in range(33, 55, 4):
            a.put(x, c + 2 * s, "ar_steel", 1), a.put(x, c + 3 * s, "ar_steel", 0 if s < 0 else 1)
    rect(a, [26, c - 2, 31, c + 2], "ar_dark", 1), line(a, [(26, c - 2), (31, c - 2)], "ar_dark", 0), a.put(28, c, "ar_gold", 0)
    shaft(a, 32, 55, c, 1, "ar_dark")
    collar(a, 56, 58, c, 2, "ar_gold")
    for x in range(61, 72, 3):
        line(a, [(x, c - 1), (x, c + 1)], "jp_red", 1), a.put(x, c - 1, "jp_red", 0)
    wrap(a, 74, 96, "jp_lac"), collar(a, 97, 98, c, 2, "ar_gold"), collar(a, 116, 119, c, 2, "ar_dark")


# ---- great ---------------------------------------------------------------------------------------------------------------------------
def j_field_sword(a):
    """The mountain field sword: a blade like a painted screen, a gold moon and clouds in a night sky over snowy peaks. A paper charm on a straw rope (CHARM) at its base."""
    c = a.h // 2
    peaks = [(0, 3), (9, 6), (16, 3), (25, 7), (33, 3), (42, 3), (47, 6), (52, 3), (66, 9), (77, 4), (86, 6), (96, 3), (120, 4)]
    height = lambda x: next(h0 + (h1 - h0) * (x - x0) / (x1 - x0) for (x0, h0), (x1, h1) in zip(peaks, peaks[1:]) if x <= x1)
    tops = sabre(a, 1, 98, 14, 10, 14, height, "jp_lac")
    for x in range(12, 98):
        top, low = tops[x]
        n = height(x)
        for y in range(top + 2, low - 1):
            if low - y < n - 2.6 - (x % 3 == 0):                                 # rock below the snow
                a.put(x, y, "ar_steel", 1 if (x + y) % 5 else 2)
        a.put(x, top + 1, "jp_lac", 1)
    y = tops[37][0] + 5
    for dy, row in enumerate(("..11", ".11.", "01..", "01..", "01..", ".11.", "..12")):                                      # the moon
        for dx, ch in enumerate(row):
            if ch != ".":
                a.put(35 + dx, y - 3 + dy, "ar_gold", int(ch))
    for x0, n, d in ((14, 7, 5), (44, 9, 4), (56, 7, 5), (76, 11, 3), (90, 5, 5)):                                              # clouds
        for x in range(x0, x0 + n):
            a.put(x, tops[x][0] + d, "ar_gold", 1 if x < x0 + n - 2 else 2)
            if x0 + 1 < x < x0 + n - 2:
                a.put(x, tops[x][0] + d - 1, "ar_gold", 0)
    for x, d in ((22, 4), (49, 6), (70, 4), (86, 3)):
        a.put(x, tops[x][0] + d, "jp_paper", 0)
    rect(a, [96, c - 7, 101, c + 7], "ar_gold", 1), line(a, [(96, c - 7), (101, c - 7)], "ar_gold", 0), line(a, [(96, c + 7), (101, c + 7)], "ar_gold", 2)
    for k in range(-7, 8, 3):                                                    # straw rope round the base
        line(a, [(97, c + k), (100, c + k - 2)], "jp_paper", 1), line(a, [(97, c + k + 1), (100, c + k - 1)], "jp_paper", 2)
    a.fill(a.mask("ellipse", [102, c - 11, 106, c + 11]), "ar_dark", 1)
    line(a, [(102, c - 7), (102, c + 7)], "ar_dark", 0)
    for y in (-10, -6, 6, 10):
        a.put(103, c + y, "ar_gold", 0), a.put(104, c + y, "ar_gold", 1)
    blossom(a, 104, c - 3, False), blossom(a, 104, c + 3, False)
    wrap(a, 107, 137, "jp_red"), collar(a, 121, 122, c, 2, "ar_gold")
    a.fill(shape(a, [(138, c - 3), (142, c - 3), (144, c), (142, c + 3), (138, c + 3)]), "ar_gold")


def j_drum(a):
    """The festival drum hammer: a whole drum on a pole, both skins ready to go BONNG."""
    c = a.h // 2
    shaft(a, 5, 112, c, 1, "jp_pale")
    x0, x1, H = 9, 37, 22
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    mid = (x0 + x1) / 2
    bulge = 11 + 4 * np.sqrt(np.clip(1 - ((yy - c) / (H + 5)) ** 2, 0, 1))
    m = (np.abs(yy - c) <= H - 2) & (np.abs(xx - mid) <= bulge)
    for y, x in zip(*np.nonzero(m)):
        f = (x - mid) / bulge[y, x]
        a.put(x, y, "jp_red", 0 if -0.72 < f < -0.45 else 2 if f > 0.5 or f < -0.92 else 1)
    for s in (-1, 1):                                                            # skins, and the nails that hold them
        a.fill(m & (np.abs(yy - (c + s * (H - 4))) <= 2), "jp_paper", 1)
        a.fill(a.mask("rect", [int(mid - 12), min(c + s * (H - 1), c + s * (H + 1)), int(mid + 13), max(c + s * (H - 1), c + s * (H + 1))]), "jp_paper", 0 if s < 0 else 2)
        for x in range(int(mid - 11), int(mid + 13), 4):
            a.put(x, c + s * (H - 4), "ar_dark", 2), a.put(x + 1, c + s * (H - 4), "ar_dark", 1), a.put(x, c + s * (H - 4) - 1, "ar_steel", 0)
    disc(a, mid, c, 9, "ar_gold", 1), disc(a, mid, c, 7.6, "jp_lac", 2)
    swirl(a, mid, c, 7, "ar_gold", 0)
    for x in (4, 40):
        collar(a, x, x + 3, c, 3, "ar_gold")
    for x in range(46, 58, 3):
        line(a, [(x, c - 1), (x, c + 1)], "jp_red", 1), a.put(x, c - 1, "jp_red", 0)
    wrap(a, 62, 98, "jp_lac"), collar(a, 60, 61, c, 2, "ar_gold"), collar(a, 99, 100, c, 2, "ar_gold")
    disc(a, 113, c, 3, "ar_gold"), a.put(112, c - 1, "ar_gold", 0)


def j_umbrella(a):
    """The iron umbrella: it looks like oiled paper, red with a pale ring and blossoms; it is not."""
    c = a.h // 2
    R, n = c - 1, 16
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    r, t = np.hypot(xx - c, yy - c), np.arctan2(yy - c, xx - c)
    edge = R - 1.6 * (1 - np.abs(np.cos(t * n / 2)))                                # scalloped between the ribs
    for y, x in zip(*np.nonzero(r <= edge + 0.3)):
        k = (t[y, x] / (2 * math.pi) * n) % 1
        light = -(math.cos(t[y, x]) + math.sin(t[y, x]))                          # from the upper left
        side = 1 if 0.02 < k < 0.52 else 2
        tone = max(0, side - 1) if light > 0.9 else side if light > -0.7 else 2
        ring = 0.76 * R < r[y, x] < 0.9 * R
        a.put(x, y, "jp_paper" if ring else "jp_red", tone)
        if r[y, x] > edge[y, x] - 1.4:
            a.put(x, y, "ar_dark", 0 if light > 0.3 else 1)
    for k in range(n):                                                           # the ribs
        u = k * 2 * math.pi / n
        path(a, [(c + 5 * math.cos(u), c + 5 * math.sin(u)), (c + (R - 1) * math.cos(u), c + (R - 1) * math.sin(u))], "jp_red", 3)
        a.put(round(c + R * math.cos(u)), round(c + R * math.sin(u)), "ar_gold", 0)
    for u, f in ((-2.2, 0.5), (-0.95, 0.52), (0.3, 0.5), (1.55, 0.52), (2.85, 0.5)):
        blossom(a, round(c + f * R * math.cos(u)), round(c + f * R * math.sin(u)))
    disc(a, c, c, 5, "ar_dark", 1), disc(a, c, c, 3.4, "ar_gold", 1), a.put(c - 1, c - 2, "ar_gold", 0), a.put(c - 2, c - 1, "ar_gold", 0), disc(a, c, c, 1, "ar_dark", 2)


def held_umbrella(a):
    """The umbrella on her arm, from the side: the canopy bulging away from her, the ribs running from its point to the rim, the handle toward her hand."""
    c, tip, rim, R, n = a.h // 2, 4, 21, a.h // 2 - 1, 6
    shaft(a, rim - 1, a.w - 4, c, 1, "ar_dark")
    wrap(a, rim + 3, a.w - 5, "jp_lac"), collar(a, a.w - 4, a.w - 3, c, 2, "ar_gold")
    for y in range(a.h):
        for x in range(tip, rim + 1):
            r = ((x - tip + 0.6) / (rim - tip + 0.6)) ** 0.5
            s = (y - c) / (R * r)
            if abs(s) > 1:
                continue
            u = math.asin(s)                                                      # where round the canopy this is: up, toward us, down
            k = (u / math.pi + 0.5) * n
            fold = k - math.floor(k)
            if x > rim - 1.8 * math.sin(math.pi * fold):
                continue                                                         # scalloped between the ribs
            light = -u + (0.25 if fold < 0.5 else -0.25)
            tone = 0 if light > 0.75 else 1 if light > -0.45 else 2
            a.put(x, y, "jp_paper" if 0.78 < r < 0.92 else "jp_red", tone)
            if x > rim - 1.8 * math.sin(math.pi * fold) - 1:
                a.put(x, y, "ar_dark", 0 if light > 0.2 else 1)
    for k in range(1, n):
        u = (k / n - 0.5) * math.pi
        path(a, [(tip + (rim - tip) * (i / 12) ** 2, c + R * (i / 12) * math.sin(u)) for i in range(2, 13)], "jp_red", 3)
    for k in range(n + 1):
        a.put(rim, round(c + R * math.sin((k / n - 0.5) * math.pi)), "ar_gold", 0)
    for y in (-12, 1, 13):
        blossom(a, 14 if y != 1 else 12, c + y, True)
    rect(a, [1, c - 1, tip + 1, c + 1], "ar_gold", 1), line(a, [(1, c - 1), (tip + 1, c - 1)], "ar_gold", 0), line(a, [(2, c + 1), (tip + 1, c + 1)], "ar_gold", 2)


# ---- what hangs from them ------------------------------------------------------------------------------------------------------------
def streamers(a):
    """Two strips of folded white paper."""
    for x, y0, tone in ((8, 2, 1), (4, 1, 0)):
        for k in range(4):
            d = -1 if k % 2 else 1
            a.fill(shape(a, [(x + d - 1, y0 + k * 4), (x + d + 2, y0 + k * 4), (x + d + 2, y0 + k * 4 + 3), (x + d - 1, y0 + k * 4 + 3)]), "jp_paper", tone if k % 2 == 0 else min(2, tone + 1))
    rect(a, [5, 1, 8, 1], "jp_red", 1)


def tuft(a):
    """A tuft of red horsehair under a gold cap."""
    a.fill(shape(a, [(4, 3), (6, 3), (9, 12), (8, 17), (5, 19), (2, 17), (1, 12)]), "jp_red", 1)
    for x, y in ((2, 15), (4, 17), (6, 18), (8, 15)):
        line(a, [(5, 4), (x, y)], "jp_red", 0 if x < 5 else 2)
    rect(a, [4, 1, 6, 3], "ar_gold", 1), a.put(4, 1, "ar_gold", 0)


def charm(a):
    """A slip of paper with a red seal and a line of writing."""
    rect(a, [1, 2, 7, 17], "jp_paper", 1), line(a, [(1, 2), (1, 17)], "jp_paper", 0), line(a, [(7, 2), (7, 17)], "jp_paper", 2)
    rect(a, [3, 4, 5, 6], "jp_red", 1), a.put(4, 5, "jp_paper", 0)
    for x, y in ((4, 8), (3, 9), (4, 9), (5, 9), (4, 10), (4, 12), (3, 13), (5, 13), (4, 14), (3, 15), (5, 15)):
        a.put(x, y, "ar_dark", 2)
    line(a, [(4, 1), (4, 2)], "jp_red", 1)


def iron_weight(a):
    """The weight alone, as it hangs in the game (there the chain is drawn link by link)."""
    a.fill(shape(a, [(3, 1), (5, 1), (7, 5), (7, 9), (5, 11), (3, 11), (1, 9), (1, 5)]), "ar_dark"), line(a, [(2, 4), (2, 8)], "ar_steel", 0)


def weight(a):
    """A length of chain and the iron weight at its end."""
    for y in range(1, 25):
        k = y % 4
        for x in ((4,) if k == 0 else (3, 5) if k in (1, 3) else (3, 5)):
            a.put(x, y, "ar_steel", 0 if x == 3 else 1 if x == 4 else 2)
    a.fill(shape(a, [(3, 25), (5, 25), (7, 29), (7, 33), (5, 35), (3, 35), (1, 33), (1, 29)]), "ar_dark"), line(a, [(2, 28), (2, 32)], "ar_steel", 0)


ar.HANGS.update({"j_wand": ((20, 14), streamers, (13, 19), (6, 1)), "j_glaive": ((45, 18), tuft, (11, 21), (5, 1)), "j_ring_staff": ((38, 20), charm, (9, 19), (4, 1)),
                 "j_field_sword": ((98, 31), charm, (9, 19), (4, 1)), "j_sickle": ((55, 24), weight, (9, 37), (4, 1))})

JAPANESE = [
    ("J1  three-pronged dagger", j_prongs, (59, 25), (45, 12), 30, "one hand, dagger"),
    ("J2  blossom sword", j_sword, (87, 27), (69, 13), 35, "one hand, sword"),
    ("J3  temple axe", j_axe, (63, 47), (42, 23), 35, "one hand, axe"),
    ("J4  studded demon club", j_club, (65, 19), (47, 9), 35, "one hand, mace"),
    ("J5  fox shrine wand", j_wand, (49, 25), (34, 12), 30, "one hand, wand (casts)"),
    ("J6  iron umbrella", j_umbrella, (55, 55), (27, 27), 0, "far arm, shield"),
    ("J7  breaking wave sword", j_wave_sword, (124, 31), (88, 15), 35, "two hands, long sword"),
    ("J8  sweeping glaive", j_glaive, (127, 33), (80, 16), 25, "two hands, spear"),
    ("J9  pilgrim's ringed staff", j_ring_staff, (116, 37), (73, 18), 55, "two hands, staff (casts)"),
    ("J10  mountain field sword", j_field_sword, (146, 47), (113, 23), 35, "great sword"),
    ("J11  festival drum hammer", j_drum, (118, 51), (82, 25), 40, "great hammer"),
    ("J12  chain sickle (extra)", j_sickle, (59, 47), (41, 23), 35, "one hand, axe"),
    ("J13  iron war fan (extra)", j_fan, (58, 61), (47, 30), 25, "one hand"),
    ("J14  catching fork (extra)", j_catcher, (121, 45), (84, 22), 25, "two hands, spear"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    im = ar.panel("JAPANESE ARSENAL, draft  (four times art size, then in her hand)", JAPANESE)
    im.save(os.path.join(out, "japanese.png"))
    print(im.size)


if __name__ == "__main__":
    main(sys.argv[1])
