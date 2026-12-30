"""Second round of special weapons: WEAPONS below is what lily_finds adds to its own; the staffs are only on the sheet so far. All point left, the grip on the
canvas's middle row, as in lily_finds.WEAPONS. Usage: python -I lily_weapons2.py <out_dir>  -> sheet.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_hook as lh
from lily_hook import Art, big, over
from lily_pixels import rgb

lh.MAT.update({
    "w2_hilt": ("eef2f6", "aab4c2", "68748a", "2c3446"),
    "w2_black": ("5a606e", "353a46", "22252e", "101218"),
    "w2_blade": ("ffffff", "dce6f0", "9aaabe", "3c485c"),
    "w2_exgold": ("fff6ae", "f5c832", "bf8614", "664006"),
    "w2_royal": ("7aa0ee", "3c62c0", "274290", "142250"),
    "w2_polered": ("f4705a", "d03a30", "9a2228", "54101a"),
    "w2_prism": ("c4f4e4", "5cc4ac", "2e8678", "123e40"),
    "w2_pan": ("c4cad6", "6c7382", "464c59", "1c1f26"),
})


def poly(a, pts, mat, tone=None):
    a.fill(a.mask("poly", pts), mat, tone)


def rect(a, box, mat, tone=None):
    a.fill(a.mask("rect", box), mat, tone)


def line(a, pts, mat, tone, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


def disc(a, x, y, r, mat, tone=None):
    a.fill(a.mask("ellipse", [x - r, y - r, x + r, y + r]), mat, tone)


def shaft(a, x0, x1, c, h, mat):
    """A level rod: lit along the top, shaded along the bottom."""
    rect(a, [x0, c - h, x1, c + h], mat, 1)
    line(a, [(x0, c - h), (x1, c - h)], mat, 0)
    line(a, [(x0, c + h), (x1, c + h)], mat, 2)


def wrapped(a, x0, x1, c, h, mat):
    shaft(a, x0, x1, c, h, mat)
    for x in range(x0 + 1, x1, 3):
        line(a, [(x, c - h), (x, c + h)], mat, 3)


# ---- beam blades: a white core inside its colour, no dark outline -----------------------------------------------------------------
BEAMS = {                      # name, gem, core, inner, edge
    "red": ("ruby", "fff2f0", "ff8a80", "e02834"),
    "green": ("emerald", "f2fff4", "8cf59a", "22b848"),
    "blue": ("sapphire", "f0f8ff", "8ac8ff", "2a72e8"),
    "yellow": ("topaz", "fffdee", "ffe878", "e8aa14"),
    "purple": ("amethyst", "faf0ff", "d8a0ff", "9038d8"),
}
SW, SH = 66, 21


def saber_hilt(a, colour=None):
    c = a.h // 2
    shaft(a, 46, 60, c, 2, "w2_hilt")
    rect(a, [46, c - 3, 48, c + 3], "w2_hilt", 1), line(a, [(46, c - 3), (46, c + 3)], "w2_hilt", 0)      # the emitter's collar
    wrapped(a, 51, 57, c, 2, "w2_black")
    rect(a, [60, c - 3, 61, c + 3], "w2_hilt", 2)                                                       # the pommel
    a.put(49, c - 1, "w2_kyber_" + (colour or "off"), 1)
    a.put(50, c - 1, "w2_kyber_" + (colour or "off"), 0)


lh.MAT["w2_kyber_off"] = ("c8d0da", "8a94a4", "5c6474", "2c3446")
for _n, (_g, core, inner, edge) in BEAMS.items():
    lh.MAT["w2_kyber_" + _n] = (core, inner, edge, edge)


def beam(a, colour, x0, x1, c):
    """A blade of light: a white core inside its colour. The canvas's own outline is in the colour too, so it gets no dark
    line round it."""
    m = "w2_kyber_" + colour
    for x in range(x0, x1 + 1):
        k = x - x0                                     # the rounded tip
        for dy in range(-2, 3):
            d = abs(dy)
            if k == 0 and d > 1:
                continue
            a.put(x, c + dy, m, 0 if d == 0 or (d == 1 and k > 1) else 1)


def saber(colour):
    def fn(a):
        saber_hilt(a, colour)
        beam(a, colour, 3, 45, a.h // 2)
    return fn


def drawn(fn, w, h):
    def picture():
        a = Art(w, h)
        fn(a)
        return a.render()
    return picture


# ---- swords ------------------------------------------------------------------------------------------------------------------------
def king_sword(a):
    """The king's sword: a long, clean, slowly tapering blade with a groove, a straight gold guard with flared ends, a long
    blue-grey grip and a round pommel with a lattice boss."""
    c = a.h // 2
    bevel(a, [(1, 0), (5, 2), (12, 3), (68, 4)], "w2_blade", ridge=False)
    line(a, [(12, c), (68, c)], "w2_blade", 3)                                # the groove, lit along its upper lip
    line(a, [(13, c - 1), (68, c - 1)], "w2_blade", 0)
    for s in (-1, 1):
        rect(a, [69, c + 1 if s > 0 else c - 11, 71, c + 11 if s > 0 else c - 1], "w2_brass", 1)
        line(a, [(69, c + 1 * s), (69, c + 11 * s)], "w2_brass", 0)
        rect(a, [68, c + 11 if s > 0 else c - 12, 72, c + 12 if s > 0 else c - 11], "w2_brass", 0 if s < 0 else 2)
    rect(a, [69, c - 3, 72, c + 3], "w2_brass", 1)
    shaft(a, 73, 80, c, 2, "w2_wire"), shaft(a, 81, 88, c, 1, "w2_wire")
    for x in range(74, 89, 2):
        a.put(x, c, "w2_wire", 2), a.put(x, c + 1, "w2_wire", 3)
    disc(a, 93, c, 5, "w2_brass", 1), disc(a, 93, c, 3, "w2_brass", 3)
    for x in range(91, 96):
        for y in range(c - 2, c + 3):
            if (x + y) % 2 == 0 and (x - 93) ** 2 + (y - c) ** 2 <= 6:
                a.put(x, y, "w2_brass", 0)


def bevel(a, profile, mat, ridge=True):
    """A level blade from its outline [(x, half width), ...], point first: lit above the midline, shaded below, so it reads
    as two ground faces of steel."""
    c = a.h // 2
    for (x0, h0), (x1, h1) in zip(profile, profile[1:]):
        for x in range(x0, x1 + 1):
            h = int(round(h0 + (h1 - h0) * (x - x0) / max(1, x1 - x0)))
            for d in range(-h, h + 1):
                a.put(x, c + d, mat, 1 if d < 0 else 2)
            a.put(x, c - h, mat, 0)
            if h >= 2 and ridge:
                a.put(x, c, mat, 0)


def reforged_sword(a):
    """The reforged king's blade: very long, slim and tapering, lettering down the middle, a straight guard with fanned
    ends, a black grip and a long silver pommel that opens like a tree."""
    c = a.h // 2
    bevel(a, [(1, 0), (14, 2), (40, 3), (75, 4)], "w2_blade")
    for x in range(16, 72):                                               # the lettering, in the groove
        if x % 9 < 6:
            a.put(x, c, "w2_blade", 3 if x % 2 else 2)
    for s in (-1, 1):                                                      # the straight guard and its fanned ends
        rect(a, [76, c + 1 if s > 0 else c - 11, 77, c + 11 if s > 0 else c - 1], "w2_hilt", 1)
        line(a, [(76, c + 1 * s), (76, c + 11 * s)], "w2_hilt", 0)
        poly(a, [(76, c + 11 * s), (73, c + 14 * s), (80, c + 14 * s), (77, c + 11 * s)], "w2_hilt", 1)
        a.put(76, c + 13 * s, "w2_hilt", 3), a.put(78, c + 13 * s, "w2_hilt", 0)
    poly(a, [(70, c), (75, c - 3), (78, c - 3), (78, c + 3), (75, c + 3)], "w2_hilt", 0)     # the chevron onto the blade
    wrapped(a, 79, 90, c, 2, "w2_black")
    rect(a, [91, c - 2, 92, c + 2], "w2_hilt", 0)
    poly(a, [(93, c - 1), (99, c - 2), (103, c - 5), (106, c - 3), (107, c), (106, c + 3), (103, c + 5), (99, c + 2), (93, c + 1)], "w2_hilt", 1)
    line(a, [(93, c - 1), (99, c - 2), (103, c - 5)], "w2_hilt", 0)
    line(a, [(96, c), (104, c)], "w2_hilt", 3)                                # the tree
    for x, y in ((102, -2), (103, -3), (102, 2), (103, 3), (105, -1), (105, 1), (100, -1), (100, 1)):
        a.put(x, c + y, "w2_hilt", 3)


def elf_blade(glow):
    def fn(a):
        """The small elven blade: a leaf that pinches in and swells again, a curl engraved on it, thin horns reaching
        forward, a dark grip wound with silver vine."""
        c = a.h // 2
        m = "w2_glowblade" if glow else "w2_blade"
        bevel(a, [(1, 0), (6, 2), (14, 4), (19, 4), (27, 3), (33, 4), (36, 5)], m)
        for x in range(17, 34):                                            # the engraving and its curl
            a.put(x, c + (1 if x < 25 else 0), m, 3 if not glow else 2)
        for x, y in ((16, 0), (15, -1), (16, -2), (17, -2), (18, -1)):
            a.put(x, c + y, m, 3 if not glow else 2)
        for s in (-1, 1):                                                  # the horns, sweeping toward the point
            for x, y in ((38, 4), (38, 5), (37, 6), (36, 7), (35, 8), (34, 9), (32, 10), (31, 10)):
                a.put(x, c + y * s, "w2_hilt", 0 if s < 0 else 1)
                if y < 9:
                    a.put(x + 1, c + y * s, "w2_hilt", 1 if s < 0 else 2)
        rect(a, [36, c - 4, 40, c + 4], "w2_hilt", 1), line(a, [(36, c - 4), (36, c + 4)], "w2_hilt", 0)
        shaft(a, 41, 52, c, 2, "leather")
        for x in range(41, 52, 4):                                         # the silver vine
            for dx, dy in ((0, 1), (1, 0), (2, -1), (3, -2), (1, 2)):
                if x + dx <= 52:
                    a.put(x + dx, c + dy, "w2_hilt", 0)
        poly(a, [(53, c - 2), (55, c - 3), (58, c - 3), (59, c), (58, c + 3), (55, c + 3), (53, c + 2)], "w2_hilt", 1)
        line(a, [(53, c - 2), (55, c - 3), (58, c - 3)], "w2_hilt", 0)
    return fn


def wizard_sword(a):
    """The wizard's sword: long, with two small barbs below a guard that curves forward, a blue grip and gem, a long
    silver drop for a pommel."""
    c = a.h // 2
    bevel(a, [(1, 0), (15, 2), (55, 3), (72, 4)], "w2_blade")
    for s in (-1, 1):
        poly(a, [(62, c + 4 * s), (68, c + 7 * s), (69, c + 4 * s)], "w2_blade", 1 if s < 0 else 2)      # the barbs
        for x, y in ((77, 4), (77, 5), (77, 6), (76, 7), (76, 8), (75, 9), (74, 10), (73, 11), (71, 12), (70, 12)):
            a.put(x, c + y * s, "w2_hilt", 0 if s < 0 else 1)
            a.put(x + 1, c + y * s, "w2_hilt", 1 if s < 0 else 2)
    poly(a, [(69, c), (74, c - 3), (80, c - 3), (80, c + 3), (74, c + 3)], "w2_hilt", 1)
    disc(a, 76, c, 1.5, "w2_royal", 1), a.put(75, c - 1, "w2_royal", 0)
    wrapped(a, 81, 93, c, 2, "w2_royal")
    rect(a, [94, c - 2, 95, c + 2], "w2_hilt", 0)
    poly(a, [(96, c - 1), (101, c - 3), (105, c - 3), (107, c), (105, c + 3), (101, c + 3), (96, c + 1)], "w2_hilt", 1)
    line(a, [(96, c - 1), (101, c - 3), (105, c - 3)], "w2_hilt", 0)


# ---- staffs and rods (the casting kind: she casts from the point on the grip's row) ----------------------------------------------
def staff_white(a):
    """Plain white, ending in an open bud of woven ribs."""
    c = a.h // 2
    shaft(a, 27, 104, c, 1, "white")
    for pts in ([(1, c), (8, c - 4), (16, c - 5), (24, c - 2), (28, c)], [(1, c), (8, c + 4), (16, c + 5), (24, c + 2), (28, c)],
                [(1, c), (9, c - 2), (15, c), (22, c + 2), (28, c)], [(1, c), (9, c + 2), (15, c), (22, c - 2), (28, c)]):
        line(a, pts, "white", 1)
    for x in (27, 28, 29, 30):
        a.put(x, c - 3, "cream", 1), a.put(x, c + 3, "cream", 2)
    rect(a, [26, c - 2, 31, c + 2], "white", 1)


def staff_grey(a):
    """A crooked branch whose roots close round a shining stone."""
    c = a.h // 2
    for x0, x1, dy in ((22, 40, 0), (41, 56, 1), (57, 80, 0), (81, 92, -1), (93, 104, 0)):
        shaft(a, x0, x1, c + dy, 1, "leather")
    for x in (33, 47, 66, 74, 88):
        a.put(x, c - 1, "leather", 3), a.put(x + 1, c + 1, "leather", 0)
    disc(a, 11, c, 4, "white", 1), disc(a, 10, c - 1, 2, "white", 0)
    for pts in ([(24, c), (18, c - 5), (12, c - 7), (6, c - 5)], [(24, c), (19, c + 4), (13, c + 7), (7, c + 6), (5, c + 3)],
                [(22, c), (16, c - 1), (15, c + 2)], [(14, c - 7), (11, c - 10)], [(17, c + 6), (15, c + 9)]):
        line(a, pts, "leather", 1, 2)
    for x, y in ((3, -4), (2, -2), (4, -8), (19, -8)):
        a.put(x, c + y, "white", 0)


def staff_black(a):
    """A dark wizard's: a thin black rod swelling into two long blades that pinch a pale orb."""
    c = a.h // 2
    shaft(a, 34, 104, c, 1, "w2_black")
    poly(a, [(20, c - 3), (26, c - 2), (30, c - 4), (36, c - 2), (40, c), (36, c + 2), (30, c + 4), (26, c + 2), (20, c + 3)], "w2_black", 1)
    line(a, [(22, c), (36, c)], "w2_black", 0)
    for s in (-1, 1):
        poly(a, [(1, c + 7 * s), (13, c + 6 * s), (17, c + 4 * s), (21, c + 6 * s), (23, c + 2 * s), (12, c + 3 * s)], "w2_black", 1)
        line(a, [(2, c + 7 * s), (13, c + 6 * s)], "w2_black", 0)
    disc(a, 13, c, 3, "white", 1), a.put(12, c - 1, "white", 0), a.put(14, c + 1, "white", 2)


def sky_staff(a):
    """A blue shaft, a gold collar with two horns curling forward and back, a blue orb held ahead of them."""
    c = a.h // 2
    shaft(a, 24, 100, c, 1, "w2_royal")
    rect(a, [101, c - 2, 103, c + 2], "w2_exgold", 1), poly(a, [(104, c - 1), (109, c), (104, c + 1)], "w2_exgold", 2)
    rect(a, [21, c - 3, 25, c + 3], "w2_exgold", 1), rect(a, [62, c - 2, 64, c + 2], "w2_exgold", 1)
    for s in (-1, 1):
        for pts, tone in (([(22, c + 2 * s), (16, c + 6 * s), (12, c + 9 * s), (15, c + 11 * s), (22, c + 9 * s), (26, c + 6 * s)], 1),):
            poly(a, pts, "w2_exgold", tone)
        line(a, [(13, c + 9 * s), (17, c + 8 * s), (23, c + 5 * s)], "w2_royal", 1)
        line(a, [(15, c + 11 * s), (22, c + 9 * s)], "w2_exgold", 0)
    poly(a, [(14, c - 2), (21, c - 2), (21, c + 2), (14, c + 2)], "w2_exgold", 1)
    disc(a, 8, c, 5.5, "w2_orb_blue", 1), disc(a, 7, c - 2, 2, "w2_orb_blue", 0), disc(a, 9, c + 2, 2, "w2_orb_blue", 2)


def triangle_staff(a):
    """A gold head of three small triangles, upside down: two side by side at the far end, one below them with its point on the
    curled arms; teal in the gap. A dark blue shaft."""
    c = a.h // 2
    shaft(a, 26, 100, c, 1, "w2_royal")
    rect(a, [27, c - 2, 30, c + 2], "w2_jade", 1)
    rect(a, [101, c - 2, 104, c + 2], "w2_exgold", 1)
    poly(a, [(1, c - 10), (1, c + 10), (18, c)], "w2_exgold", 1)
    poly(a, [(2, c), (9, c - 4), (9, c + 4)], "w2_jade", 0)                       # the gap between the three
    line(a, [(1, c - 10), (1, c + 10)], "w2_exgold", 0)
    line(a, [(1, c - 10), (18, c)], "w2_exgold", 0)
    line(a, [(1, c + 10), (18, c)], "w2_exgold", 2)
    for s in (-1, 1):
        line(a, [(18, c + 2 * s), (20, c + 7 * s), (24, c + 8 * s), (26, c + 6 * s), (24, c + 4 * s)], "w2_exgold", 1, 2)
    rect(a, [17, c - 2, 25, c + 2], "w2_exgold", 1), line(a, [(17, c - 2), (25, c - 2)], "w2_exgold", 0)


def puppet_rod(a):
    """A teal-grey rod whose head is a banded drum between two pairs of swept fins."""
    c = a.h // 2
    shaft(a, 30, 76, c, 1, "w2_stone")
    disc(a, 50, c, 3, "w2_dark", 1), disc(a, 40, c, 2, "w2_dark", 1)
    poly(a, [(77, c - 1), (82, c - 4), (83, c), (82, c + 4), (77, c + 1)], "w2_stone", 1)
    for s in (-1, 1):
        poly(a, [(28, c + 2 * s), (20, c + 9 * s), (8, c + 11 * s), (15, c + 7 * s), (13, c + 5 * s), (22, c + 4 * s)], "w2_stone", 1)
        line(a, [(9, c + 11 * s), (20, c + 9 * s), (28, c + 2 * s)], "w2_stone", 0)
        line(a, [(15, c + 8 * s), (22, c + 6 * s)], "w2_dark", 1)
        poly(a, [(36, c + 2 * s), (30, c + 6 * s), (23, c + 7 * s), (28, c + 4 * s), (30, c + 2 * s)], "w2_dark", 1)
    rect(a, [6, c - 3, 30, c + 3], "w2_stone", 1), line(a, [(6, c - 3), (30, c - 3)], "w2_stone", 0)
    for x in (9, 12, 24, 27):
        line(a, [(x, c - 3), (x, c + 3)], "w2_dark", 1)
    rect(a, [2, c - 1, 6, c + 1], "w2_dark", 1), a.put(1, c, "w2_orb_blue", 0)


def fire_rod(a):
    """A short purple rod, silver claws with little red stones round a great red orb."""
    c = a.h // 2
    shaft(a, 24, 74, c, 1, "w2_prism_v")
    rect(a, [75, c - 2, 77, c + 2], "white", 1)
    rect(a, [20, c - 4, 26, c + 4], "white", 1), line(a, [(20, c - 4), (26, c - 4)], "white", 0)
    for s in (-1, 1):
        poly(a, [(24, c + 3 * s), (18, c + 9 * s), (8, c + 9 * s), (13, c + 6 * s), (19, c + 4 * s)], "white", 1 if s < 0 else 2)
        disc(a, 21, c + 4 * s, 1.5, "w2_orb_red", 1)
    disc(a, 10, c, 8, "w2_orb_red", 1), disc(a, 8, c - 3, 3, "w2_orb_red", 0), disc(a, 12, c + 4, 3, "w2_orb_red", 2)
    a.put(6, c - 4, "white", 0), a.put(7, c - 4, "white", 0)


# ---- the angel's blades: a hooked gold blade with a blue inlay; two of them apart, or joined pommel to pommel -----------------------
def _hook_blade(a, root, c, way, flip):
    """One blade from its grip end at column `root`, running `way` (-1 = left) and curving toward `flip`."""
    pts = [(0, -2), (8, -3), (18, -2), (28, 1), (36, 6), (30, 5), (22, 3), (12, 2), (0, 2)]
    at = [(root + way * x, c + flip * y) for x, y in pts]
    poly(a, at, "w2_exgold", 1)
    line(a, at[:5], "w2_exgold", 0)
    line(a, [(root + way * x, c + flip * y) for x, y in ((3, 0), (10, -1), (18, 0), (25, 2))], "w2_royal", 1)


def angel_blade(a):
    c = a.h // 2
    _hook_blade(a, 39, c, -1, 1)
    wrapped(a, 41, 50, c, 1, "leather")
    rect(a, [39, c - 3, 40, c + 3], "w2_exgold", 1), rect(a, [51, c - 2, 52, c + 2], "w2_exgold", 2)


def angel_joined(a):
    c, m = a.h // 2, a.w // 2
    _hook_blade(a, m - 9, c, -1, 1)
    _hook_blade(a, m + 9, c, 1, -1)
    wrapped(a, m - 7, m + 7, c, 1, "leather")
    for x in (m - 9, m + 8):
        rect(a, [x, c - 3, x + 1, c + 3], "w2_exgold", 1)


# ---- the hidden blade: a leather bracer behind her fist; awake, a thin blade stands out past it -------------------------------------
def _bracer(a, c):
    poly(a, [(33, c - 3), (45, c - 4), (45, c + 4), (33, c + 3)], "leather", 1)
    line(a, [(33, c - 3), (45, c - 4)], "leather", 0)
    for x in (37, 42):
        line(a, [(x, c - 4), (x, c + 4)], "w2_hilt", 1)
    rect(a, [29, c - 1, 36, c + 1], "leather", 2)


def hidden_blade(a):
    c = a.h // 2
    _bracer(a, c)
    poly(a, [(4, c), (10, c - 2), (30, c - 2), (30, c + 2), (8, c + 1)], "w2_blade", 1)
    line(a, [(5, c), (30, c)], "w2_blade", 0)
    line(a, [(12, c + 1), (30, c + 1)], "w2_blade", 2)


def hidden_blade_off(a):
    _bracer(a, a.h // 2)


lh.MAT["w2_orb_blue"] = ("d8f4ff", "3c9cf0", "1c58b8", "0c2c6c")
lh.MAT["w2_orb_red"] = ("ffd0c0", "e8303c", "9c1428", "4c0814")
lh.MAT["w2_prism_v"] = ("b894e0", "7a50b0", "503078", "281440")


lh.MAT["w2_glowblade"] = ("ffffff", "a8ecff", "46b4f4", "2a86e0")


# ---- the rest ----------------------------------------------------------------------------------------------------------------------
def energy_hilt(a):
    """A crosswise grip: her fist goes round the bar between its two ends."""
    c = a.h // 2
    shaft(a, 49, 55, c, 2, "w2_black")
    rect(a, [46, c - 12, 56, c - 5], "w2_hilt", 1), rect(a, [46, c + 5, 56, c + 12], "w2_hilt", 1)
    a.put(52, c - 7, "w2_kyber_blue", 1), a.put(52, c + 7, "w2_kyber_blue", 1)
    rect(a, [50, c - 5, 54, c + 5], "w2_black", 1)


def energy_sword(a):
    """Two hooked beams growing out of the two ends of that grip."""
    c = a.h // 2
    energy_hilt(a)
    for s in (-1, 1):
        poly(a, [(1, c + 3 * s), (20, c + 6 * s), (34, c + 9 * s), (44, c + 14 * s), (50, c + 13 * s),
                 (50, c + 8 * s), (46, c + 8 * s), (42, c + 7 * s), (38, c + 4 * s), (24, c + 3 * s)], "w2_beam_h", 1)
        line(a, [(5, c + 3 * s), (22, c + 4 * s), (36, c + 7 * s), (45, c + 11 * s), (50, c + 11 * s)], "w2_beam_h", 0)


lh.MAT["w2_beam_h"] = ("eafaff", "7ac4ff", "3a86f0", "2458d0")


def frying_pan(a):
    c = a.h // 2
    disc(a, 12, c, 11, "w2_pan", 1)
    disc(a, 12, c, 8.5, "w2_pan", 2)
    disc(a, 12, c, 7, "w2_pan", 1)
    for x, y in ((3, c - 4), (4, c - 6), (6, c - 8), (8, c - 9), (10, c - 10), (12, c - 10), (14, c - 10), (2, c - 2), (2, c), (16, c - 9)):
        a.put(x, y, "w2_pan", 0)
    for x, y in ((7, c - 3), (8, c - 4), (9, c - 5), (10, c - 5), (7, c - 2)):
        a.put(x, y, "w2_pan", 0)
    a.put(16, c + 4, "w2_pan", 2), a.put(14, c + 5, "w2_pan", 2)
    rect(a, [22, c - 2, 27, c + 2], "w2_pan", 1), line(a, [(22, c - 2), (27, c - 2)], "w2_pan", 0)
    wrapped(a, 28, 42, c, 1, "w2_black")
    disc(a, 44, c, 2.5, "w2_black", 1), a.put(44, c, "w2_pan", 0)


def pole(length):
    def fn(a):
        """A red staff capped in gold at both ends."""
        c = a.h // 2
        shaft(a, 8, length - 9, c, 2, "w2_polered")
        for x0 in (1, length - 8):
            shaft(a, x0, x0 + 6, c, 2, "w2_exgold")
            line(a, [(x0, c - 3), (x0, c + 3)], "w2_exgold", 1), line(a, [(x0 + 6, c - 3), (x0 + 6, c + 3)], "w2_exgold", 2)
    return fn


def trident(a):
    """The sea's trident, blocky as where it comes from: three barbed prongs, a stepped shaft."""
    c = a.h // 2
    for s in (-1, 1):
        rect(a, [17, c + (4 if s > 0 else -10), 19, c + (10 if s > 0 else -4)], "w2_prism", 1)      # the fork's arms
        rect(a, [6, c + 8 * s - 1, 18, c + 8 * s + 1], "w2_prism", 1)                                 # a side prong
        rect(a, [6, c + 10 * s - (1 if s > 0 else -1) - 1, 9, c + 10 * s], "w2_prism", 2 if s > 0 else 0)
        line(a, [(4, c + 8 * s), (6, c + 8 * s)], "w2_prism", 0)
    shaft(a, 3, 24, c, 1, "w2_prism")
    poly(a, [(1, c), (6, c - 3), (8, c - 3), (8, c + 3), (6, c + 3)], "w2_prism", 0)
    rect(a, [20, c - 4, 25, c + 4], "w2_prism", 2), rect(a, [22, c - 1, 23, c + 1], "gold", 1)
    shaft(a, 26, 92, c, 1, "w2_prism")
    for x in range(30, 92, 8):
        rect(a, [x, c - 1, x + 1, c + 1], "w2_prism", 2)
    rect(a, [93, c - 3, 97, c + 3], "w2_prism", 1), a.put(95, c, "gold", 1)


# ---- the loud ones ----------------------------------------------------------------------------------------------------
lh.MAT.update({
    "w2_brass": ("fbf0c4", "d8c37a", "a08a48", "584820"),
    "w2_wire": ("b8c0cc", "7c8698", "545c6e", "262c3a"),
    "w2_jade": ("b0f0cc", "3f9e74", "23684c", "0e3626"),
    "w2_glowg": ("f0fff4", "7cffa0", "2ce060", "0e8a34"),
    "w2_stone": ("c4c6c4", "8e9290", "636866", "2e3232"),
    "w2_dark": ("b4b4bc", "66626c", "423e48", "17141b"),
    "w2_bolt": ("ffffff", "d8f0ff", "8ac4ff", "4a80d8"),
})


def sun_sword(a):
    """A great sword grown out of a sun: wavy gold rays round a green disc with a six-pointed sign and a lit stone, a pale
    blade ending in a diamond head."""
    import math
    c = a.h // 2
    bevel(a, [(1, 0), (9, 5), (18, 2), (88, 3)], "w2_sunblade")
    sx = 98
    for k in range(14):                                                    # the rays, long and short by turns
        t = k / 14 * math.tau + 0.22
        r = 21 if k % 2 == 0 else 16
        at = lambda rr, d: (int(round(sx + rr * math.cos(t + d))), int(round(c + rr * math.sin(t + d))))
        poly(a, [at(9, -0.22), at(r, 0.07), at(9, 0.22)], "w2_exgold", 0 if math.sin(t) < -0.3 else 2 if math.sin(t) > 0.5 else 1)
    for s in (-1, 1):                                                      # two long tongues down the blade
        poly(a, [(66, c + 4 * s), (86, c + 2 * s), (90, c + 6 * s), (80, c + 5 * s)], "w2_exgold", 1 if s < 0 else 2)
    disc(a, sx, c, 12, "w2_exgold", 1), disc(a, sx, c, 10, "w2_jade", 1)
    for d in (1, -1):                                                      # the two triangles of the sign
        pts = [(sx - 8 * d, c), (sx + 4 * d, c - 7), (sx + 4 * d, c + 7)]
        line(a, pts + [pts[0]], "w2_jade", 0)
    disc(a, sx, c, 2.5, "w2_glowg", 2), disc(a, sx, c, 1, "w2_glowg", 1), a.put(sx - 1, c - 1, "w2_glowg", 0)
    shaft(a, 111, 116, c, 3, "w2_exgold"), wrapped(a, 117, 137, c, 1, "leather")
    disc(a, 141, c, 3.5, "w2_exgold", 1), a.put(140, c - 2, "w2_exgold", 0)


lh.MAT["w2_sunblade"] = ("fdfff4", "dce8c8", "a8bc8c", "50602c")


def thunder_hammer(a):
    """A block of carved stone between two studded drums, a green sign burning in a bronze diamond, a gold-banded haft."""
    c = a.h // 2
    shaft(a, 30, 90, c, 1, "leather")
    for x in (30, 58):
        rect(a, [x, c - 3, x + 3, c + 3], "w2_exgold", 1), line(a, [(x, c - 3), (x + 3, c - 3)], "w2_exgold", 0)
    wrapped(a, 68, 88, c, 1, "w2_black")
    for x, y in ((91, 0), (92, -2), (93, -3), (94, -3), (95, -2), (96, 0), (95, 2), (94, 3), (93, 3), (92, 2), (93, 0), (94, -1), (94, 1)):
        a.put(x, c + y, "w2_exgold", 0 if y < 0 else 1)
    for y0 in (1, a.h - 10):                                               # the drums, above and below the block
        rect(a, [8, y0, 30, y0 + 8], "w2_stone", 1)
        line(a, [(8, y0), (30, y0)], "w2_stone", 0), line(a, [(8, y0 + 8), (30, y0 + 8)], "w2_stone", 2)
        for x in range(10, 30, 4):
            a.put(x, y0 + 4, "w2_stone", 0), a.put(x + 1, y0 + 5, "w2_stone", 3)
    for y in (10, a.h - 11):
        line(a, [(10, y), (28, y)], "w2_exgold", 1)
    rect(a, [6, 11, 32, a.h - 12], "w2_stone", 1)
    for x, y in ((8, 12), (9, 12), (12, 14), (27, 12), (29, 17), (8, 27), (11, 30), (28, 29), (30, 25), (25, 31), (14, 31)):
        a.put(x, y, "w2_stone", 2), a.put(x + 1, y + 1, "w2_stone", 0)
    poly(a, [(19, c - 10), (29, c), (19, c + 10), (9, c)], "bronze", 1)
    poly(a, [(19, c - 8), (27, c), (19, c + 8), (11, c)], "w2_stone", 2)
    line(a, [(19, c - 7), (19, c + 7)], "w2_glowg", 1), line(a, [(13, c), (25, c)], "w2_glowg", 1)
    for x, y in ((17, -3), (16, -2), (16, 2), (17, 3), (21, -3), (22, -2), (22, 2), (21, 3)):
        a.put(x, c + y, "w2_glowg", 2)
    a.put(19, c, "w2_glowg", 0)
    poly(a, [(1, c), (6, c - 3), (6, c + 3)], "w2_stone", 0)                   # the point on top
    for pts in ([(3, 8), (1, 5), (4, 4), (2, 1)], [(33, 36), (37, 38), (35, 40), (39, 42)], [(34, 7), (38, 5), (37, 3), (41, 1)]):
        line(a, pts, "w2_bolt", 1)


def wicked_knife(a):
    """A black dagger with barbs at the root of the blade, a thorny knot for a guard, a bent grip and a dragon's head."""
    c = a.h // 2
    bevel(a, [(1, 0), (8, 2), (20, 4), (31, 4)], "w2_dark")
    for s in (-1, 1):
        poly(a, [(27, c + 4 * s), (26, c + 8 * s), (32, c + 4 * s)], "w2_dark", 0 if s < 0 else 2)
        line(a, [(36, c + 3 * s), (34, c + 9 * s), (30, c + 11 * s)], "w2_dark", 1, 2)          # the thorns of the guard
        line(a, [(40, c + 3 * s), (42, c + 7 * s), (45, c + 8 * s)], "w2_dark", 0 if s < 0 else 2)
    disc(a, 36, c, 5, "w2_dark", 1), disc(a, 36, c, 3, "w2_dark", 3), disc(a, 36, c, 1.5, "w2_jade", 1)
    for x0, x1, dy in ((42, 46, 0), (47, 50, -1), (51, 53, -2)):           # the bent grip
        shaft(a, x0, x1, c + dy, 2, "w2_black")
        for x in range(x0, x1 + 1, 2):
            a.put(x, c + dy, "w2_dark", 1)
    poly(a, [(52, c - 5), (55, c - 8), (60, c - 8), (66, c - 5), (66, c - 2), (60, c - 1), (58, c + 1), (53, c)], "w2_dark", 1)     # the head
    line(a, [(55, c - 8), (60, c - 8), (66, c - 5)], "w2_dark", 0)
    for x, y in ((53, -8), (54, -9), (57, -10), (58, -9), (61, -10), (62, -9)):
        a.put(x, c + y, "w2_dark", 0)
    line(a, [(59, c - 2), (65, c - 2)], "w2_dark", 3)                          # the jaw
    a.put(60, c - 5, "ruby", 1), a.put(61, c - 5, "ruby", 0)


def metal_axe(a):
    """A great double axe: two horned crescent blades with flames engraved in them, a long spike past them, ringed steel collars
    and a haft wrapped in red leather."""
    c = a.h // 2
    for s in (-1, 1):
        at = lambda pts: [(x, c + s * y) for x, y in pts]
        blade = at([(51, 15), (46, 21), (40, 25), (33, 27), (26, 26), (18, 22), (10, 13), (17, 15), (23, 14), (27, 10), (28, 2),
                    (44, 2), (45, 9), (48, 13)])
        poly(a, blade, "w2_wire", 1 if s < 0 else 2)
        line(a, at([(51, 15), (46, 21), (40, 25), (33, 27), (26, 26), (18, 22), (10, 13)]), "w2_blade", 0 if s < 0 else 1, 2)    # the ground edge
        line(a, at([(10, 13), (17, 15), (23, 14), (27, 10), (28, 3)]), "w2_blade", 1 if s < 0 else 2)
        line(a, at([(44, 3), (45, 9), (48, 13), (51, 15)]), "w2_blade", 1 if s < 0 else 2)
        inside = a.mask("poly", blade)                                    # the flames stay off the ground edge
        for dx, dy in ((3, 0), (-3, 0), (0, 3), (2, 2), (-2, 2)):
            inside = inside & np.roll(a.mask("poly", blade), (s * -dy, dx), (0, 1))
        for flame in ([(30, 3), (35, 3), (34, 8), (30, 12), (29, 15), (30, 19), (25, 17), (24, 13), (27, 9), (30, 7)],   # three tongues,
                      [(39, 3), (43, 3), (44, 8), (41, 12), (37, 16), (37, 23), (33, 18), (34, 13), (38, 9)],             # each curling
                      [(45, 6), (47, 9), (46, 13), (43, 17), (44, 21), (40, 18), (41, 13), (44, 10)],                     # to a point
                      [(28, 5), (27, 9), (22, 12), (17, 12), (21, 9), (25, 8)]):
            a.fill(a.mask("poly", at(flame)) & inside, "w2_black", 1 if s < 0 else 2)
    shaft(a, 14, 55, c, 2, "w2_wire")
    poly(a, [(1, c), (10, c - 3), (15, c - 3), (15, c + 3), (10, c + 3)], "w2_blade", 1)      # the spike
    line(a, [(1, c), (15, c)], "w2_blade", 0)
    for x, h in ((16, 4), (27, 4), (40, 4), (53, 3)):                                            # the collars
        rect(a, [x, c - h, x + 3, c + h], "w2_hilt", 1), line(a, [(x, c - h), (x + 3, c - h)], "w2_hilt", 0)
        line(a, [(x, c + h), (x + 3, c + h)], "w2_hilt", 2)
    shaft(a, 57, 102, c, 1, "leather")
    for x in range(58, 102, 5):                                                                   # the red leather, wound on a slant
        for dx in (0, 1):
            line(a, [(x + dx, c + 1), (x + 2 + dx, c - 1)], "w2_polered", dx)
        a.put(x + 2, c + 1, "w2_polered", 2)
    rect(a, [102, c - 3, 109, c + 3], "w2_wire", 1), rect(a, [103, c - 4, 107, c + 4], "w2_wire", 1)        # the pommel
    line(a, [(103, c - 4), (107, c - 4)], "w2_hilt", 0), line(a, [(105, c - 3), (105, c + 3)], "w2_wire", 2)


def metal_guitar(a):
    """A black flying V with red flames on its wings, a tread-plate guard, two black pickups and four knobs, a dark neck and a
    pointed black head with three pegs a side. The head points left."""
    c = a.h // 2
    for s in (-1, 1):
        at = lambda pts: [(x, c + s * y) for x, y in pts]
        poly(a, at([(40, 0), (40, 4), (63, 16), (73, 16), (74, 14), (62, 3), (59, 0)]), "w2_black", 1 if s < 0 else 2)          # a wing
        line(a, at([(40, 4), (63, 16), (73, 16)]), "w2_black", 0 if s < 0 else 1)
        line(a, at([(60, 7), (63, 8), (64, 11), (68, 12), (70, 14)]), "w2_polered", 1)                                         # its flames
        line(a, at([(64, 8), (67, 9), (68, 11)]), "w2_polered", 0)
        line(a, at([(63, 12), (65, 14)]), "w2_polered", 2)
    plate = [(42, c - 3), (47, c - 5), (61, c - 11), (64, c - 9), (56, c - 1), (56, c + 2), (47, c + 4), (42, c + 3)]          # the guard
    poly(a, plate, "w2_wire", 0)
    inside = a.mask("poly", plate)
    for x in range(42, 65, 3):
        for y in range(c - 12, c + 5, 3):
            for dx, dy in ((x, y), (x + 1, y + 1)):
                if inside[dy, dx]:
                    a.put(dx, dy, "w2_wire", 1)
    for x in (44, 52):                                                                                                        # the pickups
        rect(a, [x, c - 4, x + 2, c + 4], "w2_black", 2)
        for y in range(c - 3, c + 4, 2):
            a.put(x + 1, y, "w2_hilt", 0)
    rect(a, [57, c - 3, 58, c + 3], "w2_black", 1)                                                                            # the bridge
    for x, y in ((59, -8), (62, -10), (57, -6), (60, -6)):                                                                    # the knobs
        disc(a, x, c + y, 1, "w2_hilt", 1)
    rect(a, [13, c - 2, 42, c + 2], "w2_black", 2)                                                                            # the neck
    line(a, [(13, c + 2), (41, c + 2)], "w2_exgold", 0)
    for x in range(16, 41, 3):
        line(a, [(x, c - 2), (x, c + 1)], "w2_wire", 1)
    for x in (20, 26, 32):
        a.put(x + 1, c - 1, "w2_hilt", 0)
    line(a, [(13, c - 2), (13, c + 2)], "w2_hilt", 0)
    poly(a, [(1, c), (5, c - 4), (12, c - 4), (13, c - 2), (13, c + 2), (12, c + 4), (5, c + 4)], "w2_black", 1)               # the head
    line(a, [(1, c), (5, c - 4), (12, c - 4)], "w2_black", 0)
    line(a, [(4, c), (7, c - 1), (9, c + 1), (11, c)], "w2_polered", 1)
    for x in (5, 8, 11):
        for s in (-1, 1):
            rect(a, [x, c + s * 6 - (0 if s > 0 else 0), x + 1, c + s * 6], "w2_hilt", 0)
            a.put(x, c + s * 5, "w2_wire", 1)
    for y in (-1, 1):                                                                                                         # the strings
        line(a, [(8, c + y), (57, c + y)], "w2_hilt", 1)


# what the game takes, as lily_finds.WEAPONS: id, label, drawing, canvas, where her fist closes, how far it is tipped up on the
# sheet. The "_off" ones are not weapons of their own: the picture one has before it wakes in her hands (lily_wield.ASLEEP).
WEAPONS = [(f"w_saber_{n}", f"Beam sword, {n}", saber(n), (SW, SH), (54, SH // 2), 35) for n in BEAMS] + [
    ("w_saber_off", "Beam sword, switched off", saber_hilt, (SW, SH), (54, SH // 2), 35),
    ("w_king_sword", "King's sword", king_sword, (101, 27), (80, 13), 35),
    ("w_reforged_sword", "Reforged sword", reforged_sword, (110, 31), (85, 15), 35),
    ("w_wizard_sword", "Wizard's sword", wizard_sword, (110, 29), (87, 14), 35),
    ("w_glow_dagger", "Little elven blade, shining", elf_blade(True), (61, 25), (47, 12), 35),
    ("w_glow_dagger_off", "Little elven blade", elf_blade(False), (61, 25), (47, 12), 35),
    ("w_energy_sword", "Energy sword", energy_sword, (64, 35), (52, 17), 10),
    ("w_energy_off", "Energy sword, switched off", energy_hilt, (64, 35), (52, 17), 10),
    ("w_battle_pan", "Battle frying pan", frying_pan, (48, 25), (36, 12), 35),
    ("w_trident", "Sea trident", trident, (100, 25), (66, 12), 25),
    ("w_stretch_pole", "Stretching pole", pole(96), (98, 9), (62, 4), 25),
    ("w_sun_sword", "Sun sword", sun_sword, (147, 47), (127, 23), 35),
    ("w_thunder_hammer", "Thunder hammer", thunder_hammer, (99, 45), (78, 22), 30),
    ("w_wicked_knife", "Wicked knife", wicked_knife, (69, 25), (47, 12), 35),
    ("w_metal_axe", "Metal axe", metal_axe, (111, 57), (88, 28), 40),
    ("w_metal_guitar", "Metal guitar", metal_guitar, (76, 41), (52, 20), 25),
    ("w_white_staff", "White staff", staff_white, (107, 13), (70, 6), 65),
    ("w_grey_staff", "Grey staff", staff_grey, (107, 23), (70, 11), 65),
    ("w_black_staff", "Black staff", staff_black, (107, 19), (70, 9), 65),
    ("w_sky_staff", "Sky staff", sky_staff, (111, 25), (70, 12), 65),
    ("w_triangle_staff", "Triangle staff", triangle_staff, (107, 23), (68, 11), 65),
    ("w_puppet_rod", "Puppet rod", puppet_rod, (85, 25), (58, 12), 45),
    ("w_fire_rod", "Fire rod", fire_rod, (79, 21), (56, 10), 35),
    ("w_angel_blades", "Angel blades", angel_blade, (55, 17), (45, 8), 35),
    ("w_angel_joined", "Angel blades, joined", angel_joined, (97, 17), (48, 8), 25),
    ("w_hidden_blade", "Hidden blade", hidden_blade, (53, 11), (33, 5), 20),
    ("w_hidden_blade_off", "Hidden blade, drawn in", hidden_blade_off, (53, 11), (33, 5), 20),
]
GREAT = {"w_sun_sword", "w_thunder_hammer", "w_metal_axe"}
# what casts: the bolt's colour (the glow) and its heart
CASTERS = {"w_white_staff": ("fff2b0", "ffffff"), "w_grey_staff": ("8ac8ff", "eaf6ff"), "w_black_staff": ("8a30c8", "e0b0ff"),
           "w_sky_staff": ("3c8cff", "c8e8ff"), "w_triangle_staff": ("f0b818", "fff4b0"), "w_puppet_rod": ("e8e060", "fffef0"),
           "w_fire_rod": ("f0381c", "ffc040"), "w_metal_guitar": ("9a70ff", "f4ecff")}

# title, picture, where her fist closes, tip up on the sheet (None = no hand view), note
ROWS = [
    [(f"{n} beam sword  (kyber + {BEAMS[n][0]})", drawn(saber(n), SW, SH), (54, SH // 2), 35, "") for n in ("red", "green", "blue")],
    [(f"{n} beam sword  (kyber + {BEAMS[n][0]})", drawn(saber(n), SW, SH), (54, SH // 2), 35, "") for n in ("yellow", "purple")]
    + [("any beam sword, switched off", drawn(saber_hilt, SW, SH), (54, SH // 2), 35, "")],
    [("king's sword  (two hands)", drawn(king_sword, 101, 27), (80, 13), 35, ""),
     ("reforged sword  (two hands)", drawn(reforged_sword, 110, 31), (85, 15), 35, "")],
    [("wizard's sword  (two hands)", drawn(wizard_sword, 110, 29), (87, 14), 35, "")],
    [("sun sword  (great)", drawn(sun_sword, 147, 47), (127, 23), 35, ""),
     ("thunder hammer  (great)", drawn(thunder_hammer, 99, 45), (78, 22), 30, "")],
    [("wicked knife  (one hand)", drawn(wicked_knife, 69, 25), (47, 12), 35, "")],
    [("elven blade", drawn(elf_blade(False), 61, 25), (47, 12), 35, ""),
     ("elven blade, shining", drawn(elf_blade(True), 61, 25), (47, 12), 35, ""),
     ("energy sword  (one hand)", drawn(energy_sword, 64, 35), (52, 17), 10, "")],
    [("frying pan  (one hand)", drawn(frying_pan, 48, 25), (36, 12), 35, ""),
     ("trident  (two hands)", drawn(trident, 100, 25), (66, 12), 25, "")],
    [("extending pole  (two hands)", drawn(pole(96), 98, 9), (62, 4), 25, ""),
     ("extending pole, stretching", drawn(pole(190), 192, 9), (170, 4), None, "")],
    [("white staff  (magic)", drawn(staff_white, 107, 13), (70, 6), 65, ""),
     ("grey staff  (magic)", drawn(staff_grey, 107, 23), (70, 11), 65, ""),
     ("black staff  (magic)", drawn(staff_black, 107, 19), (70, 9), 65, "")],
]


def main(out):
    import lily_finds as lf
    K, KH, gap, label = 4, 3, 30, 20
    blocks, labels = [], []
    y, width = gap, 0
    labels.append((gap, y, "NEW SPECIAL WEAPONS, draft  (large, then in her fist at three times her size on screen)"))
    y += label
    for row in ROWS:
        x, row_h = gap, 0
        for title, picture, at, deg, _ in row:
            px = picture()
            b = big(px, K)
            labels.append((x, y, title))
            blocks.append((b, x, y + label))
            h_w, h_h = 0, 0
            if deg is not None:
                h = big(lf.in_hand(px, at, deg), KH)
                blocks.append((h, x, y + label + b.shape[0] + 8))
                h_w, h_h = h.shape[1], h.shape[0] + 8
            row_h = max(row_h, label + b.shape[0] + h_h)
            x += max(b.shape[1], h_w, 230) + gap
        width = max(width, x)
        y += row_h + gap
    img = np.zeros((y, width, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    for b, bx, by in blocks:
        over(img, b, bx, by)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for lx, ly, text in labels:
        d.text((lx, ly), text, fill=(236, 226, 207, 255))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "sheet.png")
    im.save(path)
    print("wrote", path, im.size)


if __name__ == "__main__":
    import lily_finds  # noqa: F401  (the gold, ruby and leather the drawings share)
    main(sys.argv[1])
