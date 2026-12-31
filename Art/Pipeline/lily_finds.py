"""Lily's digging: the pickaxe (three design variants for review) and what she digs up (gems after real gemstones, and duds:
junk, bones and a few homages, all original pixel art). Everything is drawn with lily_hook's small Art canvas.
The pickaxe lies along the row CY with its head at the left end (she faces left; the game mirrors it) and is one picture the
game turns about her hands; the strike point is the head's lower tip.
Usage: python -I lily_finds.py <out_dir>   -> sheet.png (the review sheet) and one png per pickaxe and find
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_basic
import lily_basic_magic
import lily_evil
import lily_zodiac
import lily_weapons2
import lily_hook as lh
from lily_hook import Art, big, over
from lily_pixels import rgb

M = lh.MAT          # Art.render looks its colours up here: highlight, base, shade, line
M.update({
    "iron": ("e6edf4", "9aa7b6", "63707f", "2c3440"),
    "stone": ("b9b3ad", "8d8780", "625d58", "34302d"),
    "amethyst": ("e3c2ff", "a765e0", "7039a8", "3d1c63"),
    "citrine": ("fff2a8", "f5c838", "c98f1e", "7a5210"),
    "garnet": ("e8606a", "a81c34", "6e0f24", "3a0714"),
    "peridot": ("e4f58a", "a6cf3a", "6f9620", "3c5410"),
    "topaz": ("e2f6ff", "7cc4f2", "3f88c4", "1f4a78"),
    "turquoise": ("9af0e0", "38c2b4", "1f8a86", "0f4c50"),
    "opal": ("ffffff", "e8eef8", "b9c6e0", "6a7494"),
    "emerald": ("9af5b4", "1fb86a", "0f7a48", "064428"),
    "sapphire": ("9db8ff", "2f58d8", "1c3496", "0e1a54"),
    "ruby": ("ff9aa8", "e8243e", "a0102c", "560618"),
    "diamond": ("ffffff", "d8f2ff", "9ccdea", "4f7fa6"),
    "quartz": ("ffffff", "efeaf2", "c3bccc", "7a7388"),
    "tin": ("e4e8ea", "aab2b8", "747e86", "3a4248"),
    "rust": ("d98a5a", "a8552e", "733418", "3a180a"),
    "purple": ("c69af0", "8a4fd0", "5c2f98", "2e1552"),
    "orange": ("ffd27a", "f59a2a", "c26a14", "6e3a08"),
    "shell": ("f3dcb0", "d6ac74", "a67a4a", "5a3c20"),
    # more crystals and gems
    "rose": ("fff0f4", "f4b3c8", "c97c9a", "7d4160"),
    "smoky": ("d8cabb", "8f7b69", "5d4b3d", "2e231a"),
    "fluorite": ("9cf0c4", "22a870", "0f6c4c", "053426"),
    "aqua": ("e3fcff", "9aeaf2", "54b6c8", "286c80"),
    "tourm_p": ("ff9ad4", "ec2c94", "b01468", "4a0428"),
    "tourm_g": ("b8f5c8", "35b872", "1f7a4c", "0c4028"),
    "moonstone": ("fafcff", "d6e0f4", "a2b4d8", "5a6a94"),
    "lapis": ("7f9bff", "2a3fb5", "182a80", "0a1448"),
    "amber": ("ffe9a0", "f2aa2e", "b96f12", "6b3a07"),
    "tanzanite": ("d6ccff", "6e56dc", "412c9c", "1e1464"),
    "alexandrite": ("c8f5e8", "35a08e", "1f6a66", "0b3034"),
    "painite": ("ffb08a", "b8361c", "7c2012", "3e0b06"),
    # ores and minerals
    "coal": ("6c7079", "373a41", "1f2126", "0a0a0c"),
    "pyrite": ("fffad0", "d4c478", "8e7c3c", "2e260c"),
    "hematite": ("aaa2ac", "6c626c", "40383f", "1b161b"),
    "salt": ("ffffff", "dedbe0", "aaa5b0", "6a6470"),
    "copper": ("ffc89e", "dc8650", "a35429", "5a2610"),
    "malachite": ("aaf2c8", "30ba74", "1b7c4c", "0b4128"),
    "sulfur": ("fffda6", "f2e232", "c2aa1a", "6c5e0a"),
    "obsidian": ("8d8fac", "2c2c3d", "15151f", "05050a"),
    "magnetite": ("9c9ea6", "54565e", "30313a", "131318"),
    "cinnabar": ("ff9e8c", "da3c2c", "92201a", "4c0a0a"),
    "silver": ("ffffff", "e1e7ee", "a8b2be", "5c6674"),
    "meteor": ("8c8078", "4c4642", "2c2724", "100d0c"),
    "pitch": ("585b5d", "2d3032", "191b1c", "070808"),
    "uranium": ("ccff80", "70e23a", "2c8c1e", "0e3c0a"),
    "dgreen": ("a8f5c6", "27b070", "13795a", "06302a"),
    "dpurple": ("e0a8f5", "9a46b0", "632478", "2e0f3a"),
    "nugget": ("fff3a2", "ffd23f", "d39512", "7c4c08"),
    "tinore": ("e8e6d0", "a6a284", "6c684e", "302e20"),
    "cobalt": ("9cc4ff", "2a62d0", "173c92", "081440"),
    "orich": ("ffb0f0", "d83cc0", "8a1c84", "300828"),
    "redstone": ("ff8070", "e01c10", "8a0c06", "300402"),
    "kyber": ("ffd0d0", "f0304c", "a80c2c", "42020c"),
    "tablet": ("e8c49a", "c49266", "94653e", "46290f"),
    "platinum": ("ffffff", "d2dae2", "98a4b4", "465064"),
    "titanium": ("dfe4ee", "8c94a8", "585e74", "22263a"),
    "leadore": ("b4bccb", "6a7386", "454c5e", "191d28"),
    "tungsten": ("a8b4a4", "56645c", "333e3a", "101614"),
    "demonite": ("b8a0e8", "6a4cb0", "3e2a72", "160c30"),
    "crimtane": ("e8787c", "9c1c2c", "5e0c1a", "240208"),
    "nitra": ("ff9080", "d22018", "800a10", "1c0408"),
    "sugar": ("ff7060", "e8180c", "8c0804", "1c0202"),
    "unobt": ("e4e8f4", "969cb4", "565c7c", "181c30"),
    "dark_plate": ("9098a8", "4a5060", "2c303c", "0e1016"),
    "krypt": ("eaffb0", "7cf23a", "2eac1e", "0a4a10"),
    "soul": ("d8c8ff", "8c70e0", "5440a4", "1e1448"),
    "soultip": ("e8ffff", "8ce4ee", "58a8d0", "143c58"),
    "starlight": ("fffef0", "fff2bc", "ecca6c", "8a6c24"),
    "rosetta": ("7c7a84", "4e4c58", "34323e", "141218"),
    "pod": ("b09a5c", "6e5c34", "463a22", "1a140a"),
    "brownq": ("e6d6c6", "94786a", "5a4236", "261a14"),
    "bi_gold": ("fff6a0", "f0cc30", "c08c10", "4a3404"),
    "bi_pink": ("ffc0f0", "f050c0", "a82490", "3c0838"),
    "bi_teal": ("b0fff0", "20d8b0", "0c8c8c", "043034"),
    "imperial": ("ffe8a0", "f8a830", "c46810", "5a2804"),
    "mica": ("fffce0", "dcd69c", "a8a074", "4a4428"),
    "morkite": ("2ee8dc", "08aab0", "066474", "0c1c24"),
    "mithril": ("d4deec", "636e8c", "353a52", "0e101c"),
    "adamant": ("ff8fa8", "d42a58", "8a1436", "2a0a18"),
})


def P(a, pts, mat, tone=None):
    a.fill(a.mask("poly", pts), mat, tone)


# ---- the pickaxe ---------------------------------------------------------------------------------------------------------------

PW, PH = 58, 31
CY = 15
HX = 3                              # the head's leftmost column
HAFT_END = 54                       # the haft's last column (long enough for the tip to reach the ground from her hands)
GRIP_NEAR, GRIP_FAR = (HAFT_END - 5, CY), (HAFT_END - 18, CY)     # where her two hands hold the haft (near hand at the end)
STRIKE = (HX + 11, CY + 13)         # the head's lower tip: what meets the ground

OUTER = [(10, -13), (6, -11), (3, -7), (1, -3), (0, 0), (1, 3), (3, 7), (6, 11), (10, 13)]
INNER = [(10, 12), (8, 9), (6, 5), (5, 0), (6, -5), (8, -9), (10, -12)]


def crescent(a, mat, tip_mat=None, tip_rows=5):
    """The double-pointed head: lit along its upper outer edge, shaded along the lower inner one."""
    m = a.mask("poly", [(HX + x, CY + y) for x, y in OUTER + INNER])
    a.fill(m, mat, 1)
    for y in range(a.h):
        xs = np.nonzero(m[y])[0]
        if len(xs) == 0:
            continue
        tip = tip_mat if tip_mat and abs(y - CY) > 13 - tip_rows else None
        if tip:
            for x in xs:
                a.put(x, y, tip, 1)
        mm = tip or mat
        if y < CY:
            a.put(xs[0], y, mm, 0)
        elif len(xs) > 1:
            a.put(xs[-1], y, mm, 2)


def haft(a, mat, x0=HX - 2, x1=HAFT_END):
    a.fill(a.mask("rect", [x0, CY - 1, x1, CY + 1]), mat, 1)
    for x in range(x0, x1 + 1):
        a.put(x, CY - 1, mat, 0), a.put(x, CY + 1, mat, 2)
    a.put(x0, CY - 1, "", 0), a.put(x0, CY + 1, "", 0)          # the top end is rounded off
    a.put(x0, CY, mat, 0)


def wrap(a, mat, x0, x1):
    """A cord or cloth wrap round the haft."""
    for x in range(x0, x1 + 1):
        for y, t in ((CY - 1, 0), (CY, 1), (CY + 1, 2)):
            a.put(x, y, mat, 3 if (x - x0) % 3 == 2 and y != CY - 1 else t)


def pick_a(a):
    """Delver: a plain miner's pick. Iron head, wooden haft, cord grip, bronze collar and pommel."""
    haft(a, "leather")
    crescent(a, "iron")
    a.fill(a.mask("rect", [HX + 3, CY - 2, HX + 8, CY + 2]), "bronze")
    wrap(a, "cord", HAFT_END - 18, HAFT_END - 3)
    a.fill(a.mask("rect", [HAFT_END, CY - 2, HAFT_END + 1, CY + 2]), "bronze")


def pick_b(a):
    """Horn pick: matches her bow. One ridged red horn tine with a bone tip, a blunt bronze hammer on the back."""
    haft(a, "leather")
    tine = [(3, 0), (9, 0), (9, 4), (10, 8), (11, 13), (7, 10), (4, 6)]
    m = a.mask("poly", [(HX + x, CY + y) for x, y in tine])
    a.fill(m, "horn", 1)
    for y in range(CY, a.h):
        xs = np.nonzero(m[y])[0]
        if len(xs) == 0:
            continue
        mat = "bone" if y >= CY + 10 else "horn"
        for x in xs:
            a.put(x, y, mat, 2 if (y - CY) % 3 == 2 and mat == "horn" else 1)
        a.put(xs[0], y, mat, 0)
    a.fill(a.mask("rect", [HX + 3, CY - 7, HX + 9, CY - 3]), "bronze")         # the hammer
    a.fill(a.mask("rect", [HX + 2, CY - 9, HX + 10, CY - 8]), "bronze", 0)
    a.fill(a.mask("rect", [HX + 3, CY - 2, HX + 9, CY + 2]), "bronze")         # the collar
    a.put(HX + 6, CY, "bronze", 3)
    wrap(a, "cord", HAFT_END - 18, HAFT_END - 3)
    for x in (HAFT_END - 20, HAFT_END - 1):                                                         # brass bands
        a.fill(a.mask("rect", [x, CY - 2, x, CY + 2]), "bronze")


def pick_c(a):
    """Crystal pick: matches the claw line. Bronze head with crystal points, teal-wrapped haft."""
    haft(a, "leather")
    crescent(a, "bronze", "gem", 6)
    a.put(HX + 10, CY - 13, "white", 0), a.put(HX + 10, CY + 13, "white", 0)
    a.fill(a.mask("rect", [HX + 3, CY - 2, HX + 8, CY + 2]), "bronze")
    a.put(HX + 5, CY, "gem", 0), a.put(HX + 6, CY, "gem", 1)
    wrap(a, "teal", HAFT_END - 18, HAFT_END - 3)
    a.fill(a.mask("rect", [HAFT_END, CY - 2, HAFT_END + 1, CY + 2]), "bronze")
    a.put(HAFT_END + 2, CY, "gem", 1)


PICKS = {"A  Delver": pick_a, "B  Horn pick": pick_b, "C  Crystal pick": pick_c}
CHOSEN = "C  Crystal pick"          # the user's pick (2026-12-05)


def pickaxe(name):
    a = Art(PW, PH)
    PICKS[name](a)
    return a.render()


# ---- gems (17 x 17) -------------------------------------------------------------------------------------------------------------

def brilliant(a, m):
    """Side view of a brilliant cut: crown, girdle, pavilion down to the culet."""
    P(a, [(4, 3), (12, 3), (12, 6), (4, 6)], m, 0)
    P(a, [(4, 3), (1, 6), (4, 6)], m, 1)
    P(a, [(12, 3), (15, 6), (12, 6)], m, 2)
    for k in range(8):                                  # the pavilion: one pixel in per row, so both edges run dead straight
        side = 5 + round(k * 3 / 7)
        for x in range(1 + k, 16 - k):
            a.put(x, 7 + k, m, 1 if x < side else 0 if x < 8 else 1 if x <= 16 - side else 2)
    for x in range(1, 16):
        a.put(x, 6, m, 1 if x < 12 else 2)
    a.put(6, 4, "white", 0), a.put(7, 4, "white", 0)


def step_cut(a, m):
    """Top view of an emerald (step) cut."""
    P(a, [(4, 2), (12, 2), (14, 4), (14, 12), (12, 14), (4, 14), (2, 12), (2, 4)], m, 2)
    P(a, [(2, 4), (4, 2), (12, 2), (10, 5), (6, 5), (6, 11), (4, 14), (2, 12)], m, 0)
    P(a, [(6, 5), (10, 5), (10, 11), (6, 11)], m, 1)
    a.put(7, 6, m, 0), a.put(8, 7, m, 0), a.put(9, 10, m, 2)


def point(a, m, x=8, top=1, bottom=15, half=4):
    """One six-sided crystal point: three faces, lit from the left."""
    s = top + half
    P(a, [(x, top), (x - half, s), (x - half, bottom - 1), (x - half + 1, bottom), (x - 1, bottom), (x - 1, s)], m, 0)
    P(a, [(x, top), (x + half, s), (x + half, bottom - 1), (x + half - 1, bottom), (x + 1, bottom), (x + 1, s)], m, 2)
    P(a, [(x, top), (x - 1, s), (x - 1, bottom), (x + 1, bottom), (x + 1, s)], m, 1)


def cluster(a, m):
    """A geode crust with three points growing out of it."""
    P(a, [(1, 7), (3, 4), (5, 8), (6, 13), (2, 13)], m, 0)
    P(a, [(3, 4), (5, 8), (6, 13), (4, 13)], m, 1)
    P(a, [(15, 8), (13, 5), (11, 9), (10, 13), (14, 13)], m, 2)
    P(a, [(13, 5), (11, 9), (10, 13), (12, 13)], m, 1)
    point(a, m, 8, 1, 13, 3)
    a.fill(a.mask("ellipse", [1, 11, 15, 15]), "stone")
    a.put(7, 3, "white", 0)


def octa(a, m):
    """An octahedron seen corner-on (fluorite, magnetite)."""
    P(a, [(8, 1), (14, 8), (8, 15), (2, 8)], m, 1)
    P(a, [(8, 1), (2, 8), (8, 8)], m, 0)
    P(a, [(14, 8), (8, 15), (8, 8)], m, 2)
    a.put(6, 5, "white", 0), a.put(7, 4, "white", 0)


def lapis(a, m):
    """Deep blue with flecks of gold pyrite and white calcite veins."""
    a.fill(a.mask("poly", [(4, 3), (10, 2), (14, 5), (15, 10), (11, 14), (5, 14), (1, 10), (2, 5)]), m)
    for x, y in ((5, 6), (6, 7), (7, 7), (11, 5), (10, 6), (4, 10), (5, 11), (6, 11), (12, 10)):
        a.put(x, y, "quartz", 1)
    for x, y in ((4, 5), (8, 4), (9, 9), (7, 10), (12, 8), (6, 12), (10, 12)):
        a.put(x, y, "nugget", 0)


def lump(a, m, pts):
    """A rough, dark lump lit from the upper left."""
    a.fill(a.mask("poly", pts), m, 1)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    mk = a.mask("poly", pts)
    for y in range(a.h):
        for x in range(a.w):
            if mk[y, x]:
                d = (x - cx) + (y - cy)
                a.put(x, y, m, 0 if d < -3.5 else (2 if d > 3.5 else 1))


def cube(a, m, cx, top, w, h, d):
    """An isometric cube: (cx, top) is the top corner, w the half width, h the slope, d the height of its sides."""
    P(a, [(cx, top), (cx + w, top + h), (cx, top + 2 * h), (cx - w, top + h)], m, 0)
    P(a, [(cx - w, top + h), (cx, top + 2 * h), (cx, top + 2 * h + d), (cx - w, top + h + d)], m, 1)
    P(a, [(cx + w, top + h), (cx, top + 2 * h), (cx, top + 2 * h + d), (cx + w, top + h + d)], m, 2)


def salt(a, m):
    """Rock salt: two clear cubes, one leaning on the other."""
    cube(a, m, 12, 2, 3, 1, 4)
    cube(a, m, 6, 5, 5, 2, 6)
    for x in range(1, 12):                                                          # the edges of the big cube, so the two stay apart
        a.put(x, 7 + (x - 1) // 2 if x < 6 else 9 - (x - 6) // 2, m, 3)
    for y in range(9, 15):
        a.put(6, y, m, 3)
    a.put(5, 6, "white", 0), a.put(6, 6, "white", 0), a.put(12, 3, "white", 0)


def malachite(a, m):
    """Banded green: rings like a tree's, round a middle."""
    mk = a.mask("poly", [(4, 3), (10, 2), (14, 5), (15, 10), (11, 14), (5, 14), (1, 10), (2, 5)])
    for y in range(a.h):
        for x in range(a.w):
            if mk[y, x]:
                d = math.hypot(x - 8.5, y - 8)
                a.put(x, y, m, (0, 1, 2)[int(d * 0.9) % 3])
    a.put(5, 5, "white", 0)


def sulfur(a, m):
    a.fill(a.mask("ellipse", [1, 11, 15, 15]), "stone")
    point(a, m, 4, 6, 13, 2)
    point(a, m, 12, 5, 13, 2)
    point(a, m, 8, 2, 13, 3)


def obsidian(a, m):
    """Volcanic glass: black, with a curved fracture and a bright glint."""
    P(a, [(6, 1), (11, 3), (14, 8), (12, 15), (7, 14), (3, 9), (4, 4)], m, 1)
    P(a, [(6, 1), (11, 3), (8, 7), (4, 4)], m, 0)
    P(a, [(14, 8), (12, 15), (7, 14), (9, 10)], m, 2)
    a.put(7, 3, "white", 0), a.put(8, 3, "white", 0), a.put(6, 4, "white", 0)
    for x, y in ((6, 9), (7, 10), (8, 11), (9, 12)):
        a.put(x, y, m, 3)


def magnetite(a, m):
    """Lodestone: a dark octahedron with iron filings clinging to it."""
    octa(a, m)
    for x, y in ((1, 13), (2, 14), (3, 15), (14, 14), (15, 13), (13, 15), (8, 0)):
        a.put(x, y, "tin", 1)


def cinnabar(a, m):
    a.fill(a.mask("ellipse", [1, 8, 15, 15]), "stone")
    for box in ([3, 4, 8, 11], [7, 2, 13, 9], [9, 7, 14, 12]):
        a.fill(a.mask("ellipse", box), m)
    a.put(5, 6, "white", 0), a.put(9, 4, "white", 0), a.put(11, 9, "white", 0)


def silver(a, m):
    """Native silver after the user's photos: a matted knot of striated wire, browned on one side, with curls escaping."""
    a.fill(a.mask("ellipse", [2, 2, 13, 12]), m, 2)
    for pts in ([(3, 8), (4, 4), (8, 2), (11, 4)], [(4, 11), (6, 6), (10, 5), (12, 8)], [(7, 12), (8, 9), (11, 9), (12, 11)]):
        a.fill(a.mask("line", [(x, y + 2) for x, y in pts], 1), m, 3)                 # the dark gap under each ribbon
        a.fill(a.mask("line", pts, 2), m, 1)                                          # thick ribbons of wire across the knot
        a.fill(a.mask("line", pts, 1), m, 0)
    for x, y in ((3, 5), (2, 7), (2, 8), (3, 10), (4, 9), (5, 12), (6, 3)):           # the tarnished side
        a.put(x, y, "leather", 1)
    for pts in ([(7, 11), (5, 14), (2, 15), (1, 13)], [(12, 7), (15, 6), (16, 3), (14, 2)], [(11, 11), (13, 14), (16, 13)]):
        a.fill(a.mask("line", pts, 1), m, 1)                                          # the loose curls
        x, y = pts[-1]
        a.put(x, y, "leather", 1)
    for x, y in ((8, 2), (6, 6), (8, 9), (2, 15), (15, 6)):
        a.put(x, y, "white", 0)


def gold_nugget(a, m):
    """A heavy nugget: a lopsided, water-worn lump with deep dimples and hot highlights."""
    P(a, [(5, 3), (9, 4), (11, 2), (14, 4), (13, 7), (16, 9), (15, 13), (11, 14), (9, 12), (6, 14), (2, 13), (1, 9), (3, 8), (2, 5)], m, 1)
    for x0, y0, x1, y1 in ((3, 3, 7, 7), (10, 3, 13, 6), (2, 9, 6, 12), (7, 6, 11, 9), (11, 9, 14, 12)):      # the raised knobs
        a.fill(a.mask("ellipse", [x0, y0, x1, y1]), m, 1)
        for x, y in ((x0 + 1, y0), (x0 + 2, y0), (x0, y0 + 1), (x0 + 1, y0 + 1)):
            a.put(x, y, m, 0)
        for x, y in ((x1, y1 - 1), (x1 - 1, y1), (x1 - 2, y1)):
            a.put(x, y, m, 2)
    for x, y in ((8, 5), (9, 10), (10, 11), (7, 11), (13, 8), (4, 8)):                # the dimples
        a.put(x, y, m, 3)
        a.put(x + 1, y, m, 2)
    for x, y in ((2, 13), (3, 13), (5, 13), (6, 14), (12, 14), (13, 13), (14, 13), (15, 12), (16, 10), (9, 12)):
        a.put(x, y, m, 2)
    for x, y in ((4, 4), (11, 4), (8, 7)):
        a.put(x, y, "white", 0)


def morkite(a, m):
    """A cluster of sharp teal crystals fanning out of one root, after the user's reference pictures: flat faces, one lit, one dark."""
    def shard(tip, left, foot_l, foot_r, right):
        ridge = ((foot_l[0] + foot_r[0]) // 2, foot_r[1])
        P(a, [tip, right, foot_r, ridge], m, 2)                                      # the far face
        P(a, [tip, left, foot_l, ridge], m, 1)                                       # the near face
        a.fill(a.mask("line", [tip, left], 1), m, 0)
        a.fill(a.mask("line", [tip, ridge], 1), m, 3)                                # the dark edge between them
    shard((8, 1), (7, 4), (7, 13), (10, 13), (10, 4))                                # the tall one in the middle
    shard((2, 4), (1, 7), (6, 14), (8, 14), (4, 5))                                  # leaning left
    shard((14, 3), (12, 4), (9, 14), (11, 14), (15, 6))                              # leaning right
    shard((1, 11), (1, 13), (3, 15), (5, 15), (3, 11))                               # the two stubs at the sides
    shard((15, 11), (13, 11), (11, 15), (13, 15), (15, 13))


def knobbly(a, m, glints, pits):
    """A knobbly lump of ore (after the user's reference sprites): round knobs grown together, each lit on its own."""
    for x0, y0, x1, y1 in ((5, 1, 11, 7), (1, 4, 8, 11), (9, 4, 15, 10), (3, 8, 10, 15), (8, 8, 14, 14), (4, 4, 12, 12)):
        a.fill(a.mask("ellipse", [x0, y0, x1, y1]), m, 1)
        for x, y in ((x0 + 2, y0 + 1), (x0 + 1, y0 + 2), (x0 + 3, y0 + 1)):
            a.put(x, y, m, 0)
        for x, y in ((x1 - 1, y1 - 2), (x1 - 2, y1 - 1), (x1 - 3, y1 - 1)):
            a.put(x, y, m, 2)
    for x, y in pits:
        a.put(x, y, m, 3), a.put(x + 1, y, m, 2)
    for x, y in glints:
        a.put(x, y, "white", 0)


def mithril(a, m):
    """Tolkien's (the user's reference): an upright shard of raw ore, dark and glassy, with a bright silver streak and a lit edge."""
    P(a, [(8, 0), (10, 1), (12, 4), (12, 10), (14, 14), (12, 16), (5, 16), (2, 14), (3, 12), (5, 11), (5, 5), (6, 2)], m, 2)
    P(a, [(8, 1), (10, 2), (10, 10), (8, 12), (6, 10), (6, 4)], m, 1)                  # the broad front face
    a.fill(a.mask("line", [(8, 4), (7, 9)], 2), "white", 1)                          # the streak of light
    a.fill(a.mask("line", [(9, 2), (8, 5)], 1), m, 0)
    a.fill(a.mask("line", [(11, 3), (11, 10), (13, 14)], 1), m, 0)                   # the lit right edge
    for x, y in ((7, 10), (7, 4), (4, 13), (3, 14), (8, 14), (11, 8)):
        a.put(x, y, m, 0)
    for x, y in ((6, 13), (9, 12), (10, 15), (7, 15), (9, 8), (5, 8)):                # broken facets
        a.put(x, y, m, 3)


def adamantite(a, m):
    """Crimson ore, speckled pink."""
    knobbly(a, m, ((7, 2), (11, 6)), ((5, 6), (9, 8), (12, 11), (6, 11), (10, 4)))
    for x, y in ((4, 6), (8, 5), (12, 8), (7, 10), (9, 12), (5, 13)):
        a.put(x, y, m, 0)


def tin(a, m):
    """Three round river pebbles of tin, stacked."""
    for x0, y0, x1, y1 in ((1, 8, 8, 14), (8, 9, 15, 15), (4, 3, 11, 9)):
        a.fill(a.mask("ellipse", [x0, y0, x1, y1]), m)
        a.put(x0 + 2, y0 + 1, "white", 0), a.put(x0 + 3, y0 + 1, m, 0)
        a.put(x1 - 2, y1 - 2, m, 3)


def cobalt(a, m):
    """A bunch of round bubbles, like grapes, deep blue."""
    for x, y in ((5, 1), (9, 2), (2, 4), (7, 5), (11, 5), (4, 8), (9, 9), (6, 11)):
        a.fill(a.mask("ellipse", [x, y, x + 4, y + 4]), m, 1)
        a.put(x + 1, y + 1, m, 0), a.put(x + 2, y + 1, m, 0), a.put(x + 1, y + 1, "white", 0)
        a.put(x + 3, y + 3, m, 2), a.put(x + 2, y + 4, m, 2), a.put(x + 4, y + 2, m, 2)


def orichalcum(a, m):
    """Flames of metal rising out of dark rock: the old stories say it flashed like fire."""
    P(a, [(8, 0), (11, 4), (10, 7), (12, 12), (5, 12), (6, 7), (8, 4)], m, 1)
    P(a, [(1, 4), (4, 6), (6, 12), (3, 12), (2, 9)], m, 1)
    P(a, [(15, 3), (14, 8), (14, 12), (10, 12), (12, 7)], m, 2)
    a.fill(a.mask("line", [(8, 3), (8, 6), (7, 10)], 1), m, 0)
    a.fill(a.mask("line", [(2, 5), (3, 10)], 1), m, 0)
    P(a, [(2, 11), (7, 10), (12, 11), (15, 13), (12, 15), (4, 15), (1, 13)], "obsidian", 1)
    a.put(8, 4, "white", 0), a.put(2, 6, "white", 0), a.put(5, 13, "obsidian", 0)


def platinum(a, m):
    """A flat, water-worn nugget, wide and low, pitted."""
    a.fill(a.mask("poly", [(1, 9), (4, 6), (10, 5), (14, 7), (16, 10), (13, 13), (7, 14), (2, 12)]), m, 1)
    a.fill(a.mask("line", [(3, 8), (5, 7), (10, 6), (13, 7)], 1), m, 0)
    a.fill(a.mask("line", [(3, 12), (7, 13), (12, 12), (15, 10)], 1), m, 2)
    for x, y in ((6, 9), (11, 8), (9, 11), (13, 10), (4, 10)):
        a.put(x, y, m, 3), a.put(x, y + 1, m, 0)
    a.put(5, 7, "white", 0), a.put(6, 7, "white", 0), a.put(10, 7, "white", 0)


def titanium(a, m):
    """Thin angular plates standing on edge, with a coloured sheen."""
    for pts, tone in (([(2, 6), (6, 2), (8, 13), (4, 15)], 0), ([(7, 3), (11, 0), (12, 13), (9, 15)], 1), ([(11, 6), (15, 3), (15, 12), (12, 15)], 2)):
        P(a, pts, m, tone)
        a.fill(a.mask("line", [pts[1], pts[2]], 1), m, 3)
        a.fill(a.mask("line", [pts[0], pts[1]], 1), m, 0)
    for x, y, c in ((5, 7, "amethyst"), (10, 9, "topaz"), (13, 7, "amethyst"), (6, 11, "topaz")):
        a.put(x, y, c, 1), a.put(x, y - 1, c, 0)


def lead(a, m):
    """Lead ore as it grows: dull heavy cubes stuck together."""
    cube(a, m, 5, 6, 4, 4, 2)
    cube(a, m, 11, 8, 3, 4, 2)
    cube(a, m, 8, 1, 3, 3, 2)


def tungsten(a, m):
    """Two long dark blades of crystal crossed in pale quartz."""
    P(a, [(1, 3), (4, 1), (14, 11), (12, 14)], m, 1)
    a.fill(a.mask("line", [(3, 2), (13, 12)], 1), m, 0)
    P(a, [(13, 1), (15, 4), (6, 14), (3, 12)], m, 2)
    a.fill(a.mask("line", [(13, 2), (4, 12)], 1), m, 0)
    P(a, [(3, 13), (8, 11), (14, 12), (13, 15), (5, 16)], "quartz", 1)
    a.put(5, 14, "quartz", 0), a.put(8, 12, "quartz", 0), a.put(11, 15, "quartz", 2)


def demonite(a, m):
    """A wicked hooked growth of dark purple ore."""
    P(a, [(3, 15), (1, 10), (2, 5), (6, 1), (12, 1), (9, 4), (7, 6), (8, 9), (12, 9), (15, 5), (16, 10), (14, 14), (9, 16)], m, 1)
    a.fill(a.mask("line", [(2, 9), (3, 5), (6, 2), (10, 1)], 1), m, 0)
    a.fill(a.mask("line", [(4, 15), (9, 15), (14, 13), (15, 10)], 1), m, 2)
    for x, y in ((5, 10), (8, 12), (11, 13), (4, 7), (13, 11)):
        a.put(x, y, m, 3), a.put(x, y - 1, m, 0)


def crimtane(a, m):
    """Fleshy dark red bulbs strung on black veins."""
    for x0, y0, x1, y1 in ((2, 2, 7, 7), (9, 4, 15, 10), (3, 9, 10, 15)):
        a.fill(a.mask("ellipse", [x0, y0, x1, y1]), m)
        a.put(x0 + 2, y0 + 1, "white", 0)
    for pts in ([(5, 7), (6, 10)], [(7, 4), (11, 5)], [(10, 12), (13, 10)]):
        a.fill(a.mask("line", pts, 2), "obsidian", 1)
    for pts in ([(2, 8), (1, 12)], [(12, 3), (15, 1)], [(10, 14), (14, 15)]):
        a.fill(a.mask("line", pts, 1), m, 2)


def nitra(a, m):
    """Flat-faced red pyramids after the user's reference: a tall one leaning, a lower one beside it, a small one in front."""
    P(a, [(5, 4), (0, 12), (6, 13)], m, 1)                                           # the low one on the left
    P(a, [(5, 4), (6, 13), (9, 11), (8, 6)], m, 2)
    a.fill(a.mask("line", [(5, 4), (0, 12)], 1), m, 0)
    a.fill(a.mask("poly", [(4, 7), (3, 10), (5, 9)]), m, 0)
    P(a, [(12, 0), (14, 1), (16, 13), (11, 9), (6, 13)], m, 1)                        # the tall one
    P(a, [(12, 0), (11, 9), (6, 13)], m, 1)
    P(a, [(14, 1), (16, 13), (11, 9)], m, 2)
    a.fill(a.mask("line", [(12, 0), (6, 13)], 1), m, 0)
    a.fill(a.mask("line", [(12, 1), (11, 9), (16, 13)], 1), m, 3)
    a.fill(a.mask("poly", [(12, 3), (10, 7), (11, 7)]), m, 0)
    a.fill(a.mask("poly", [(8, 9), (13, 14), (9, 16), (4, 14)]), m, 3)               # a dark gap round the front piece
    P(a, [(8, 10), (12, 14), (9, 16), (5, 14)], m, 1)
    P(a, [(8, 10), (5, 14), (8, 13)], m, 0)
    P(a, [(8, 10), (12, 14), (8, 13)], m, 2)


def red_sugar(a, m):
    """After the user's reference: a big faceted chunk, dark in its middle, with square stubs poking out and one pale facet."""
    for pts in ([(10, 4), (14, 1), (16, 3), (12, 7)],                                 # square stubs at odd angles
                [(11, 8), (16, 8), (16, 11), (11, 11)],
                [(5, 4), (1, 3), (0, 6), (4, 8)],
                [(4, 11), (1, 13), (3, 16), (7, 14)]):
        P(a, pts, m, 0)
        a.fill(a.mask("line", [pts[2], pts[3]], 1), m, 1)
    body = [(8, 0), (11, 3), (12, 9), (11, 14), (8, 16), (4, 12), (3, 9), (4, 5)]
    edge = a.mask("line", body + [body[0]], 3)                                       # a dark seam parts it from the stubs
    a.mat[edge & (a.mat == m)] = m
    a.fill(edge & (a.mat == m), m, 3)
    P(a, body, m, 2)
    P(a, [(8, 0), (4, 5), (3, 9), (8, 8)], m, 1)
    P(a, [(8, 0), (11, 3), (12, 9), (8, 8)], m, 1)
    a.fill(a.mask("line", [(8, 0), (4, 5)], 1), m, 0)
    P(a, [(3, 9), (8, 8), (6, 11)], "white", 2)                                      # the pale facet
    a.put(5, 9, "white", 0), a.put(4, 9, "white", 0)


def unobtainium(a, m):
    """After the user's reference: a flat rough slab of grey rock, lit blue from below, floating over its ringed plate."""
    P(a, [(0, 2), (3, 2), (5, 0), (9, 1), (12, 0), (16, 2), (15, 5), (13, 5), (12, 7), (10, 6), (6, 8), (5, 6), (2, 6), (2, 4)], m, 2)
    P(a, [(0, 2), (3, 2), (5, 0), (9, 1), (12, 0), (16, 2), (12, 3), (8, 2), (4, 3)], m, 1)   # the silvery top
    a.fill(a.mask("line", [(1, 2), (3, 2), (5, 1)], 1), m, 0)
    P(a, [(3, 6), (6, 5), (9, 6), (14, 4), (12, 7), (10, 6), (6, 8), (5, 6)], "sapphire", 1)   # the blue underside
    for x, y in ((3, 3), (7, 4), (11, 3), (13, 3), (9, 3)):                              # pits and glints
        a.put(x, y, m, 3), a.put(x, y + 1, m, 0)
    a.put(6, 7, "sapphire", 0), a.put(12, 6, "sapphire", 0)
    a.fill(a.mask("ellipse", [2, 13, 14, 16]), "dark_plate", 1)                          # the plate
    a.fill(a.mask("line", [(4, 14), (12, 14)], 1), "sapphire", 0)                        # its glowing ring


def kryptonite(a, m):
    """After the user's reference: a bunch of green crystals all slanting up and to the left out of a lump of dark rock."""
    for tip, left, right in (((8, 0), (8, 8), (12, 8)), ((14, 2), (11, 9), (14, 9)), ((2, 2), (6, 10), (9, 8)),
                             ((0, 7), (5, 13), (7, 10)), ((1, 13), (6, 15), (7, 12))):
        P(a, [tip, (right[0] - 1 if tip[0] < right[0] else right[0], (tip[1] + right[1]) // 2 - 1), right, left], m, 1)
        a.fill(a.mask("line", [tip, left], 1), m, 0)                                    # the lit edge
        a.fill(a.mask("line", [tip, (right[0] - 1, right[1])], 1), m, 3)                # the dark seam to the next one
    P(a, [(8, 9), (12, 5), (13, 11), (8, 13)], m, 1)                                    # the short ones at the root
    a.fill(a.mask("line", [(12, 5), (9, 11)], 1), m, 0)
    P(a, [(5, 12), (9, 11), (13, 8), (16, 11), (16, 14), (13, 16), (7, 16)], "stone", 2)  # the rock
    a.fill(a.mask("line", [(9, 12), (13, 9), (15, 11)], 1), "stone", 1)
    for x, y in ((10, 14), (14, 13), (8, 15)):
        a.put(x, y, "stone", 0)
    for x, y in ((8, 1), (2, 3), (1, 8)):                                               # glints
        a.put(x, y, "white", 0)


def redstone(a, m):
    """The ore as a block: grey rock set with glowing red specks."""
    a.fill(a.mask("rect", [2, 2, 14, 14]), "stone", 1)
    a.fill(a.mask("rect", [2, 2, 14, 2]), "stone", 0)
    a.fill(a.mask("rect", [2, 14, 14, 14]), "stone", 2)
    for x, y in ((4, 4), (10, 3), (7, 7), (12, 8), (4, 10), (9, 12)):
        a.put(x, y, m, 0), a.put(x + 1, y, m, 1), a.put(x, y + 1, m, 1), a.put(x + 1, y + 1, m, 2)
    for x, y in ((12, 4), (3, 7), (7, 11), (12, 12), (9, 6)):
        a.put(x, y, m, 2)


def kyber(a, m):
    """After the user's reference: a rugged glowing column with a shorter prism on each side, icy edges over a cyan core."""
    P(a, [(8, 0), (11, 3), (11, 13), (9, 16), (7, 16), (5, 13), (5, 3)], m, 1)            # the column
    a.fill(a.mask("line", [(8, 0), (5, 3), (5, 13), (7, 16)], 1), m, 0)                    # frosted edges
    a.fill(a.mask("line", [(8, 1), (8, 7), (7, 10), (8, 15)], 2), m, 2)                    # the deeper core
    P(a, [(2, 7), (3, 6), (5, 8), (5, 14), (3, 13), (2, 11)], m, 1)                        # the shorter prisms, lower than the tip
    P(a, [(13, 5), (14, 6), (14, 11), (11, 13), (11, 7)], m, 1)
    a.fill(a.mask("line", [(2, 11), (2, 7), (3, 6), (4, 7)], 1), m, 0)
    a.fill(a.mask("line", [(11, 7), (13, 5), (14, 6)], 1), m, 0)
    a.fill(a.mask("line", [(5, 8), (5, 14)], 1), m, 3)                                     # the dark seams between them
    a.fill(a.mask("line", [(11, 7), (11, 13)], 1), m, 3)
    a.fill(a.mask("line", [(3, 9), (3, 11)], 1), m, 2), a.fill(a.mask("line", [(13, 8), (13, 10)], 1), m, 2)
    for x, y in ((9, 3), (9, 4), (7, 6), (8, 10), (10, 11), (6, 14), (9, 14)):             # veins and flecks of light
        a.put(x, y, "white", 0)
    for x, y in ((2, 2), (14, 3), (15, 13), (2, 14)):
        a.put(x, y, m, 1)


def clay_tablet(a):
    P(a, [(4, 1), (16, 2), (18, 5), (17, 16), (15, 19), (5, 18), (3, 15), (2, 4)], "tablet", 1)
    stroke(a, [(4, 2), (15, 3)], "tablet", 0)
    stroke(a, [(3, 4), (4, 15)], "tablet", 0)
    stroke(a, [(17, 6), (16, 16), (14, 18), (6, 17)], "tablet", 2)
    for y in (7, 12):                                                                # ruled lines between the rows of writing
        stroke(a, [(4, y), (16, y)], "tablet", 2)
    for x, y, kind in ((5, 4, 0), (9, 3, 1), (13, 4, 0), (6, 9, 1), (10, 9, 0), (14, 8, 1), (5, 14, 0), (9, 14, 1), (13, 15, 0)):
        dx = 1 if kind else -1                                                        # a wedge: a fat head and a thin tail, slanted either way
        for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (-dx + (1 if kind else 0), 3)):
            a.put(x + ox, y + oy, "tablet", 3)
        a.put(x + 2 if kind else x - 1, y, "tablet", 3)


def soul_gem(a, m):
    """After the user's reference: a cluster of six-sided crystals, violet at the root, going pale teal toward the tips."""
    P(a, [(1, 4), (3, 4), (8, 11), (8, 15), (5, 15), (1, 8)], m, 1)                  # the arm leaning left
    P(a, [(1, 4), (3, 4), (4, 7), (2, 7)], "soultip", 0)
    a.fill(a.mask("line", [(2, 6), (6, 14)], 1), m, 0)
    P(a, [(12, 0), (15, 1), (15, 4), (11, 14), (7, 16), (6, 12), (10, 2)], m, 1)     # the tall one leaning right
    P(a, [(12, 0), (15, 1), (15, 4), (13, 9), (8, 8), (10, 2)], "soultip", 1)
    P(a, [(12, 0), (10, 2), (8, 8), (10, 8), (12, 3)], "soultip", 0)
    a.fill(a.mask("line", [(12, 3), (9, 14)], 1), "soultip", 0)
    a.fill(a.mask("line", [(15, 4), (11, 14)], 1), m, 2)
    P(a, [(14, 9), (16, 10), (13, 14), (10, 15), (10, 13)], "soultip", 2)            # a small point low on the right
    a.fill(a.mask("line", [(14, 10), (11, 13)], 1), "soultip", 1)
    P(a, [(4, 14), (7, 12), (11, 13), (12, 16), (5, 16)], m, 2)                      # the root
    a.put(12, 1, "white", 0), a.put(2, 5, "white", 0)
    for x, y in ((6, 3), (16, 6), (3, 13)):                                          # the glow of what is inside
        a.put(x, y, "soultip", 0)


def star_shard(a, m):
    """A star fragment after the user's reference: a glowing burr of chunky blunt prongs going every way."""
    import math
    at = lambda r, deg: (round(8 + r * math.cos(math.radians(deg))), round(8 + r * math.sin(math.radians(deg))))
    turn, step = -75, 360 / 7
    for k in range(7):                                                                # one prong at a time, each with a shaded side
        d = turn + k * step
        P(a, [at(3.6, d - 55), at(8.6, d - 9), at(8.6, d + 9), at(3.6, d + 55)], m, 1)
        a.fill(a.mask("line", [(8, 8), at(8.0, d - 9)], 1), m, 0)
        a.fill(a.mask("line", [at(3.4, d + step / 2), at(7.6, d + 9)], 1), m, 3)      # the dark edge that parts it from the next
        a.fill(a.mask("line", [(8, 8), at(3.4, d + step / 2)], 1), m, 2)
    a.fill(a.mask("ellipse", [6, 6, 10, 10]), m, 0)
    a.fill(a.mask("ellipse", [7, 7, 9, 9]), "white", 0)


def rune_stone(a):
    P(a, [(5, 3), (8, 1), (13, 1), (16, 4), (17, 18), (4, 18), (3, 8)], "stone", 1)
    stroke(a, [(5, 4), (8, 2), (12, 2)], "stone", 0)
    stroke(a, [(4, 8), (5, 17)], "stone", 0)
    stroke(a, [(15, 4), (16, 17)], "stone", 2)
    for pts in ([(7, 5), (7, 10)], [(7, 5), (9, 7), (7, 8)], [(12, 5), (12, 10)], [(10, 6), (14, 9)], [(7, 12), (7, 16)],
                [(7, 12), (9, 14)], [(12, 12), (12, 16)], [(10, 14), (12, 12), (14, 14)]):
        stroke(a, pts, "topaz", 1)
    E(a, [1, 17, 19, 20], "dscale", 2)                                                # stood in the grass


def amphora(a):
    P(a, [(8, 4), (12, 4), (12, 6), (16, 9), (16, 12), (13, 17), (11, 19), (9, 19), (7, 17), (4, 12), (4, 9), (8, 6)], "clay", 1)
    R(a, [7, 2, 13, 3], "clay", 0)
    R(a, [9, 0, 11, 1], "wood", 1)                                                    # the stopper
    for dx in (-1, 1):
        stroke(a, [(10 + 3 * dx, 3), (10 + 7 * dx, 5), (10 + 6 * dx, 9)], "clay", 2, 1)
    stroke(a, [(5, 9), (8, 7)], "clay", 0)
    R(a, [5, 10, 15, 13], "ink", 1)                                                   # the painted band
    for x in (6, 9, 12):
        a.put(x, 11, "clay", 0), a.put(x + 1, 12, "clay", 0), a.put(x + 2, 11, "clay", 0)
    R(a, [8, 19, 12, 19], "clay", 2)


def oil_lamp(a):
    E(a, [5, 10, 16, 16], "gold", 1)
    P(a, [(1, 8), (3, 7), (7, 12), (6, 15)], "gold", 1)                               # the spout
    R(a, [9, 17, 13, 18], "gold", 2), R(a, [7, 19, 15, 19], "gold", 1)
    E(a, [8, 8, 13, 11], "gold", 0), R(a, [10, 6, 11, 7], "gold", 1)                 # the lid
    stroke(a, [(15, 11), (19, 9), (19, 13), (16, 15)], "gold", 1, 1)
    stroke(a, [(7, 11), (11, 10), (14, 11)], "gold", 0)
    stroke(a, [(7, 15), (11, 16), (14, 15)], "gold", 2)
    a.put(11, 13, "ruby", 1), a.put(10, 13, "ruby", 0)
    stroke(a, [(2, 6), (4, 4), (2, 2), (5, 0)], "violet", 0)                           # a curl of smoke


def gold_mask(a):
    P(a, [(4, 2), (10, 1), (16, 2), (18, 7), (16, 14), (13, 18), (10, 20), (7, 18), (4, 14), (2, 7)], "gold", 1)
    stroke(a, [(4, 3), (10, 2), (15, 3)], "gold", 0)
    stroke(a, [(16, 14), (13, 18), (10, 19)], "gold", 2)
    for y in (4, 6):
        stroke(a, [(5, y), (15, y)], "turquoise", 1)
    for x in (6, 12):
        R(a, [x, 9, x + 2, 10], "ink", 1)
        stroke(a, [(x - 1, 8), (x + 3, 8)], "turquoise", 2)
    stroke(a, [(10, 10), (10, 13)], "gold", 0)
    stroke(a, [(7, 15), (10, 16), (13, 15)], "gold", 3)
    a.put(10, 4, "ruby", 0), a.put(10, 5, "ruby", 1)


def cave_painting(a):
    P(a, [(2, 3), (7, 1), (15, 2), (19, 6), (18, 16), (14, 19), (5, 18), (1, 13)], "slab", 1)
    stroke(a, [(3, 4), (7, 2), (14, 3)], "slab", 0)
    # a small ochre kobold: horns, head, body, legs and a tail, holding a pick
    stroke(a, [(6, 6), (7, 8)], "rust", 2), stroke(a, [(11, 6), (10, 8)], "rust", 2)
    E(a, [7, 7, 10, 10], "rust", 1)
    stroke(a, [(8, 10), (8, 14)], "rust", 1, 2)
    stroke(a, [(8, 14), (6, 17)], "rust", 1), stroke(a, [(9, 14), (11, 17)], "rust", 1)
    stroke(a, [(9, 13), (13, 15), (15, 13)], "rust", 1)
    stroke(a, [(8, 11), (5, 12)], "rust", 1)
    stroke(a, [(5, 14), (4, 10)], "fdark", 2), stroke(a, [(2, 11), (4, 9), (6, 10)], "fdark", 2)
    for x, y in ((14, 6), (16, 5), (15, 8), (17, 7), (13, 8)):                        # a handprint beside it
        stroke(a, [(15, 10), (x, y)], "red", 1)
    E(a, [13, 9, 16, 11], "red", 1)


def rosetta(a):
    P(a, [(3, 4), (8, 4), (10, 1), (17, 1), (18, 19), (3, 19), (2, 12)], "rosetta", 1)  # the corner broken off
    stroke(a, [(3, 5), (8, 5), (10, 2), (16, 2)], "rosetta", 0)
    for y in (4, 6):                                                                   # pictures
        for x in range(11, 17, 2):
            a.put(x, y, "quartz", 1), a.put(x, y + (0 if x % 4 else -1), "quartz", 2)
    for y in (9, 11):                                                                  # running script
        stroke(a, [(4, y), (7, y - 1), (9, y), (12, y - 1), (16, y)], "quartz", 2)
    for y in (14, 16):                                                                 # letters
        for x in (4, 6, 7, 9, 11, 12, 14, 16):
            a.put(x, y, "quartz", 1)


def doubloon(a):
    E(a, [2, 2, 18, 18], "gold", 1)
    for x, y in ((2, 9), (2, 10), (18, 10), (10, 2), (9, 18)):                          # hammered, not quite round
        a.put(x, y, "", 0)
    arc(a, 10, 10, 7, 180, 290, "gold", tone=0)
    arc(a, 10, 10, 7, 0, 110, "gold", tone=2)
    E(a, [6, 5, 14, 12], "gold", 0), R(a, [8, 12, 12, 15], "gold", 0)                  # the skull struck on it
    R(a, [7, 8, 8, 9], "ink", 1), R(a, [12, 8, 13, 9], "ink", 1)
    a.put(10, 11, "ink", 1)
    for x in (9, 11):
        a.put(x, 14, "gold", 3), a.put(x, 15, "gold", 3)
    for x, y in ((10, 3), (3, 10), (17, 10), (10, 17)):
        a.put(x, y, "gold", 3)
    a.put(5, 4, "white", 0), a.put(4, 5, "white", 0)


def tiberium(kind):
    """Drawn with the event plants it grows on (lily_tiberium.py), as finished pixels."""
    def draw(a, m):
        import lily_tiberium
        return lily_tiberium.find(kind)
    return draw


# ---- second pass over the older gems and minerals: each its own silhouette, after how the real stone grows or is cut ----------
def seam(a, m, pts):
    a.fill(a.mask("line", pts, 1), m, 3)


def light(a, m, pts, tone=0):
    a.fill(a.mask("line", pts, 1), m, tone)


def glint(a, *pts):
    for x, y in pts:
        a.put(x, y, "white", 0)


def g_quartz(a, m):
    """A clear crystal with a point at both ends, lying slantwise."""
    P(a, [(16, 0), (16, 5), (6, 15), (1, 16), (1, 11), (11, 1)], m, 1)
    P(a, [(16, 0), (11, 1), (1, 11), (4, 12), (13, 3)], m, 0)
    P(a, [(16, 0), (16, 5), (6, 15), (4, 12), (13, 3)], m, 2)
    light(a, m, [(13, 3), (4, 12)])
    light(a, m, [(11, 1), (13, 3), (16, 5)], 3), light(a, m, [(1, 11), (4, 12), (6, 15)], 3)
    glint(a, (12, 2), (5, 10))


def g_citrine(a, m):
    """Three golden points fanning out of one root."""
    for pts, lit, cut in (([(1, 2), (4, 3), (9, 13), (5, 15), (1, 6)], [(1, 3), (6, 13)], [(4, 3), (9, 13)]),
                          ([(15, 3), (15, 7), (11, 15), (7, 13), (12, 4)], [(12, 5), (8, 13)], [(15, 7), (11, 15)]),
                          ([(8, 0), (11, 4), (10, 15), (6, 15), (5, 4)], [(6, 4), (7, 14)], [(5, 4), (6, 14)])):
        P(a, pts, m, 1)
        light(a, m, lit)
        seam(a, m, cut)
    light(a, m, [(10, 5), (9, 14)], 2)
    P(a, [(4, 14), (8, 12), (12, 14), (10, 16), (6, 16)], m, 2)
    glint(a, (8, 2), (2, 3), (14, 4))


def g_smoky(a, m):
    """After the user's references: a tall smoky point, dark inside, with little clear ones round its foot."""
    P(a, [(8, 0), (12, 4), (12, 13), (10, 15), (6, 15), (4, 13), (4, 4)], "brownq", 1)
    P(a, [(8, 0), (4, 4), (7, 6)], "brownq", 0), P(a, [(8, 0), (7, 6), (10, 6)], "brownq", 2), P(a, [(8, 0), (10, 6), (12, 4)], "brownq", 3)
    R(a, [4, 5, 5, 13], "brownq", 0)
    R(a, [11, 5, 12, 13], "brownq", 2)
    P(a, [(7, 7), (10, 9), (10, 15), (6, 15), (6, 11)], "brownq", 2)                       # the dark cloud rising inside it
    P(a, [(8, 11), (10, 12), (9, 15), (7, 15)], "brownq", 3)
    light(a, "brownq", [(4, 4), (7, 6), (10, 6), (12, 4)])
    light(a, "brownq", [(7, 6), (6, 10)])
    for pts in ([(0, 8), (2, 9), (5, 15), (2, 16), (0, 11)], [(16, 10), (16, 13), (13, 16), (11, 14), (14, 10)]):
        P(a, pts, "quartz", 1)
    light(a, "quartz", [(1, 9), (3, 15)]), light(a, "quartz", [(15, 11), (13, 15)], 2)
    P(a, [(3, 15), (6, 14), (10, 14), (13, 15), (11, 16), (5, 16)], "stone", 2)
    glint(a, (5, 6), (5, 7), (8, 2))


def g_painite(a, m):
    """A six-sided column with a flat slanting top."""
    P(a, [(3, 4), (6, 1), (11, 0), (13, 3), (10, 6), (5, 6)], m, 0)
    P(a, [(3, 4), (5, 6), (5, 16), (3, 14)], m, 1)
    P(a, [(5, 6), (10, 6), (10, 16), (5, 16)], m, 1)
    P(a, [(10, 6), (13, 3), (13, 13), (10, 16)], m, 2)
    light(a, m, [(5, 6), (10, 6)], 3), light(a, m, [(5, 7), (5, 15)]), light(a, m, [(10, 6), (10, 15)], 3)
    light(a, m, [(6, 2), (10, 1)], 1)
    glint(a, (7, 3), (7, 8), (7, 9))


def g_emerald(a, m):
    """The tall step cut named after it: stepped frames round a flat table."""
    P(a, [(5, 0), (11, 0), (14, 3), (14, 13), (11, 16), (5, 16), (2, 13), (2, 3)], m, 1)
    P(a, [(5, 0), (11, 0), (14, 3), (11, 4), (5, 4), (2, 3)], m, 0)
    P(a, [(14, 3), (14, 13), (11, 16), (5, 16), (2, 13), (5, 12), (11, 12), (11, 4)], m, 2)
    P(a, [(6, 3), (10, 3), (12, 5), (12, 11), (10, 13), (6, 13), (4, 11), (4, 5)], m, 3)
    P(a, [(6, 4), (10, 4), (11, 5), (11, 11), (10, 12), (6, 12), (5, 11), (5, 5)], m, 1)
    R(a, [6, 6, 10, 10], m, 2)
    light(a, m, [(5, 11), (5, 5), (6, 4), (9, 4)])
    glint(a, (4, 2), (5, 2), (6, 7), (7, 6))


def g_alexandrite(a, m):
    """A cushion cut showing both its colours at once: green by one light, purple-red by another."""
    P(a, [(4, 1), (12, 1), (15, 4), (15, 12), (12, 15), (4, 15), (1, 12), (1, 4)], m, 1)
    P(a, [(15, 4), (15, 12), (12, 15), (4, 15), (1, 12)], "dpurple", 1)
    P(a, [(4, 1), (12, 1), (11, 5), (5, 5)], m, 0)
    P(a, [(4, 15), (12, 15), (11, 11), (5, 11)], "dpurple", 2)
    P(a, [(15, 4), (15, 12), (11, 11), (11, 5)], "dpurple", 2)
    P(a, [(1, 4), (1, 12), (5, 11), (5, 5)], m, 0)
    P(a, [(5, 5), (11, 5), (5, 11)], m, 0)
    P(a, [(11, 5), (11, 11), (5, 11)], "dpurple", 0)
    glint(a, (6, 6), (7, 6), (6, 7), (3, 3))


def g_peridot(a, m):
    """Glassy green grains set in black lava rock, the way it comes up."""
    P(a, [(1, 7), (4, 3), (9, 2), (14, 5), (16, 10), (13, 15), (6, 16), (1, 12)], "coal", 1)
    light(a, "coal", [(2, 7), (4, 4), (9, 3), (13, 5)])
    for pts, lit in (([(3, 6), (7, 4), (9, 8), (6, 10), (3, 9)], (5, 6)), ([(10, 6), (13, 7), (13, 10), (10, 11), (9, 9)], (11, 7)),
                     ([(5, 11), (9, 11), (11, 14), (7, 15)], (6, 12))):
        P(a, pts, m, 1)
        light(a, m, [pts[0], pts[1]])
        light(a, m, [pts[-1], pts[-2]], 2)
        glint(a, lit)
    for x, y in ((12, 13), (3, 12), (11, 4), (14, 11)):
        a.put(x, y, m, 0)


def g_tanzanite(a, m):
    """A three-cornered cut with bowed sides, point down."""
    P(a, [(1, 3), (4, 1), (8, 0), (12, 1), (15, 3), (14, 8), (11, 13), (8, 16), (5, 13), (2, 8)], m, 1)
    P(a, [(1, 3), (5, 5), (8, 12), (8, 16), (5, 13), (2, 8)], m, 0)
    P(a, [(15, 3), (11, 5), (8, 12), (8, 16), (11, 13), (14, 8)], m, 2)
    P(a, [(5, 5), (11, 5), (8, 12)], m, 1)
    P(a, [(5, 5), (8, 5), (7, 9)], m, 0)
    light(a, m, [(1, 3), (5, 5), (11, 5), (15, 3)]), light(a, m, [(5, 5), (8, 1), (11, 5)])
    light(a, m, [(11, 6), (8, 12)], 3)
    glint(a, (6, 6), (4, 2))


def g_ruby(a, m):
    """An oval cut: a flat table ringed with facets."""
    out = [(5, 0), (11, 0), (14, 3), (15, 8), (14, 13), (11, 16), (5, 16), (2, 13), (1, 8), (2, 3)]
    P(a, out, m, 1)
    top = [(6, 4), (10, 4), (12, 8), (10, 12), (6, 12), (4, 8)]
    P(a, [(5, 0), (11, 0), (10, 4), (6, 4)], m, 0), P(a, [(2, 3), (5, 0), (6, 4), (4, 8)], m, 0)
    P(a, [(1, 8), (4, 8), (6, 12), (2, 13)], m, 1), P(a, [(14, 3), (15, 8), (12, 8), (10, 4)], m, 1)
    P(a, [(15, 8), (14, 13), (10, 12), (12, 8)], m, 2), P(a, [(6, 12), (10, 12), (11, 16), (5, 16)], m, 2)
    P(a, [(10, 12), (14, 13), (11, 16)], m, 2)
    P(a, top, m, 1)
    P(a, [(6, 4), (10, 4), (4, 8)], m, 0)
    for u, v in ((top[0], (5, 0)), (top[1], (11, 0)), (top[2], (15, 8)), (top[3], (11, 16)), (top[4], (5, 16)), (top[5], (1, 8))):
        light(a, m, [u, v], 0 if v[0] + v[1] < 14 else 3)
    light(a, m, [top[1], top[2], top[3], top[4]], 3), light(a, m, [top[4], top[5], top[0], top[1]], 0)
    glint(a, (6, 6), (7, 5), (7, 6), (4, 2))


def g_rose(a, m):
    """A raw broken chunk, all uneven faces."""
    P(a, [(2, 6), (5, 2), (10, 1), (12, 4), (15, 6), (15, 11), (10, 15), (4, 15), (1, 11)], m, 1)
    P(a, [(2, 6), (5, 2), (10, 1), (7, 6)], m, 0)
    P(a, [(10, 1), (12, 4), (15, 6), (10, 8), (7, 6)], m, 1)
    P(a, [(15, 6), (15, 11), (10, 15), (10, 8)], m, 2)
    P(a, [(1, 11), (7, 10), (10, 15), (4, 15)], m, 2)
    P(a, [(2, 6), (7, 6), (7, 10), (1, 11)], m, 0)
    light(a, m, [(7, 6), (10, 8), (7, 10), (7, 6)])
    light(a, m, [(10, 8), (10, 15)], 3)
    glint(a, (5, 4), (6, 3), (4, 8), (12, 11))


def g_garnet(a, m):
    """Garnet's own twelve-sided crystal: a diamond-shaped face toward you, more of them turning away all round."""
    P(a, [(5, 0), (11, 0), (16, 5), (16, 11), (11, 16), (5, 16), (0, 11), (0, 5)], m, 1)
    P(a, [(8, 3), (5, 0), (11, 0)], m, 0), P(a, [(8, 3), (3, 8), (0, 5), (5, 0)], m, 0)
    P(a, [(8, 3), (13, 8), (16, 5), (11, 0)], m, 1)
    P(a, [(3, 8), (8, 13), (5, 16), (0, 11)], m, 1)
    P(a, [(13, 8), (16, 11), (11, 16), (8, 13)], m, 2), P(a, [(8, 13), (11, 16), (5, 16)], m, 2)
    P(a, [(8, 3), (13, 8), (8, 13), (3, 8)], m, 1)                                    # the face toward you
    P(a, [(8, 3), (8, 8), (3, 8)], m, 0)
    light(a, m, [(5, 0), (8, 3), (11, 0)]), light(a, m, [(0, 5), (3, 8), (0, 11)]), light(a, m, [(3, 8), (8, 3)])
    light(a, m, [(8, 3), (13, 8), (8, 13), (3, 8)], 3), light(a, m, [(16, 5), (13, 8), (16, 11)], 3), light(a, m, [(5, 16), (8, 13), (11, 16)], 3)
    glint(a, (6, 6), (7, 5), (3, 3))


def g_sapphire(a, m):
    """A marquise cut: long, with a point at each end."""
    P(a, [(0, 8), (3, 5), (8, 3), (13, 5), (16, 8), (13, 11), (8, 13), (3, 11)], m, 1)
    P(a, [(0, 8), (3, 5), (8, 3), (13, 5), (16, 8), (11, 7), (8, 6), (5, 7)], m, 0)
    P(a, [(0, 8), (5, 9), (8, 10), (11, 9), (16, 8), (13, 11), (8, 13), (3, 11)], m, 2)
    P(a, [(3, 8), (5, 7), (8, 6), (11, 7), (13, 8), (11, 9), (8, 10), (5, 9)], m, 1)
    light(a, m, [(8, 3), (8, 6)], 1), light(a, m, [(3, 5), (5, 7)], 1), light(a, m, [(13, 5), (11, 7)], 1)
    light(a, m, [(8, 10), (8, 13)], 3), light(a, m, [(5, 9), (3, 11)], 3), light(a, m, [(11, 9), (13, 11)], 3)
    glint(a, (6, 7), (7, 7), (6, 4))


def g_opal(a, m):
    """A seam of opal flashing colours in a piece of brown ironstone."""
    P(a, [(1, 8), (4, 3), (10, 1), (15, 5), (16, 11), (11, 16), (4, 15), (1, 12)], "leather", 1)
    light(a, "leather", [(2, 8), (4, 4), (10, 2), (14, 5)])
    light(a, "leather", [(4, 14), (11, 15), (15, 11)], 2)
    P(a, [(3, 9), (5, 6), (10, 4), (13, 6), (13, 9), (9, 12), (5, 12)], m, 1)
    light(a, m, [(4, 8), (6, 6), (10, 5)])
    for x, y, c in ((5, 8, "emerald"), (8, 6, "ruby"), (10, 8, "sapphire"), (7, 10, "citrine"), (12, 7, "emerald"), (9, 10, "ruby"),
                    (6, 11, "sapphire"), (11, 6, "citrine")):
        a.put(x, y, c, 1), a.put(x + 1, y, c, 0)
    glint(a, (7, 7))


def g_moonstone(a, m):
    """The smooth domed cut it is known by, with a blue light floating inside."""
    E(a, [2, 0, 14, 16], m, 1)
    arc(a, 8, 8, 5, 20, 150, m, width=2, tone=2)
    a.fill(a.mask("poly", [(5, 9), (7, 4), (10, 2), (12, 4), (9, 6), (8, 10), (6, 12)]), "topaz", 0)   # the floating sheen
    a.fill(a.mask("line", [(6, 10), (8, 5), (11, 3)], 2), "topaz", 1)
    a.fill(a.mask("line", [(7, 8), (9, 4)], 1), "white", 0)
    glint(a, (5, 3), (6, 2), (4, 4), (4, 5), (11, 13))


def g_amber(a, m):
    """A drop of old resin with a little fly caught in it."""
    P(a, [(9, 0), (10, 4), (13, 8), (14, 12), (11, 16), (5, 16), (2, 12), (3, 9), (7, 4)], m, 1)
    light(a, m, [(8, 2), (7, 5), (3, 10), (3, 12), (5, 14)])
    light(a, m, [(10, 4), (13, 9), (13, 12), (11, 15), (7, 15)], 2)
    for x, y in ((8, 9), (8, 10), (8, 11), (8, 12), (7, 10), (9, 10)):                 # the fly: a body with a fat middle
        a.put(x, y, "obsidian", 2)
    for x, y in ((6, 9), (5, 8), (5, 9), (10, 9), (11, 8), (11, 9)):                    # its two pale wings, raised
        a.put(x, y, "quartz", 1)
    for x, y in ((6, 12), (10, 12), (7, 13), (9, 13)):                                  # legs
        a.put(x, y, "obsidian", 2)
    glint(a, (4, 11), (4, 12), (7, 6))


def g_coal(a, m):
    """Broken angular blocks, shiny on their flat breaks."""
    for top, left, right in (([(2, 4), (7, 1), (12, 4), (7, 7)], [(2, 4), (7, 7), (7, 15), (1, 11)], [(7, 7), (12, 4), (12, 11), (7, 15)]),
                             ([(9, 10), (13, 8), (16, 10), (12, 12)], [(9, 10), (12, 12), (12, 16), (9, 14)], [(12, 12), (16, 10), (15, 14), (12, 16)])):
        P(a, top, m, 0), P(a, left, m, 1), P(a, right, m, 2)
        seam(a, m, [left[0], left[1], left[2]])
    light(a, m, [(3, 4), (7, 2)])
    glint(a, (6, 3), (3, 7), (13, 9))


def g_iron(a, m):
    """A slab of banded iron: grey metal and rust laid down in stripes."""
    P(a, [(1, 4), (10, 1), (16, 4), (15, 12), (6, 16), (1, 12)], m, 1)
    inside = a.mask("poly", [(1, 4), (10, 1), (16, 4), (15, 12), (6, 16), (1, 12)])
    for y in range(a.h):
        for x in range(a.w):
            if inside[y, x]:
                band = (y + x // 3) % 5
                if band in (1, 2):
                    a.put(x, y, "rust", 1 if x < 10 else 2)
                elif band == 4:
                    a.put(x, y, m, 0 if x < 10 else 1)
    light(a, m, [(2, 4), (10, 2), (15, 4)])
    glint(a, (5, 5), (12, 8))


def g_meteorite(a, m):
    """A pitted rock still trailing the fire it fell with."""
    P(a, [(4, 7), (10, 3), (16, 0), (13, 6), (16, 5), (12, 12)], "orange", 1)
    P(a, [(6, 8), (14, 2), (11, 8), (10, 11)], "citrine", 1)
    light(a, "citrine", [(8, 8), (13, 3)])
    P(a, [(1, 9), (4, 7), (8, 6), (11, 9), (12, 13), (9, 16), (4, 16), (1, 13)], m, 1)
    light(a, m, [(2, 9), (4, 8), (8, 7)])
    light(a, m, [(11, 10), (11, 13), (9, 15), (5, 15)], 2)
    for x, y in ((4, 10), (7, 12), (5, 13), (9, 10)):
        a.put(x, y, m, 3), a.put(x + 1, y, m, 3), a.put(x, y + 1, m, 0)


def g_uraninite(a, m):
    """Black rounded knobs under a bright yellow-green crust, and it glows."""
    for box in ([1, 7, 9, 15], [7, 8, 15, 16], [4, 3, 12, 11]):
        E(a, box, m, 1)
        a.put(box[0] + 2, box[1] + 2, m, 0), a.put(box[0] + 3, box[1] + 1, m, 0)
    arc(a, 11, 12, 3, 10, 120, m, tone=3), arc(a, 5, 11, 3, -80, 30, m, tone=3)
    P(a, [(5, 4), (8, 2), (11, 4), (11, 6), (9, 5), (8, 7), (7, 5), (5, 7)], "uranium", 1)
    light(a, "uranium", [(5, 4), (8, 3), (10, 4)])
    for x, y in ((3, 9), (4, 9), (12, 10), (13, 11), (10, 13)):
        a.put(x, y, "uranium", 1)
    for x, y in ((2, 3), (14, 4), (15, 8), (1, 5), (13, 1)):
        a.put(x, y, "uranium", 0)


def g_pyrite(a, m):
    """After the user's references: brassy cubes grown into one another, their faces finely striped."""
    for cx, top, w, h, d in ((11, 0, 4, 2, 5), (4, 3, 4, 2, 4), (10, 7, 5, 2, 5), (4, 10, 3, 2, 3)):
        pts = [(cx, top - 1), (cx + w + 1, top + h), (cx + w + 1, top + h + d), (cx, top + 2 * h + d + 1),
               (cx - w - 1, top + h + d), (cx - w - 1, top + h)]
        inside = a.mask("poly", pts)
        for y in range(a.h):
            for x in range(a.w):
                if inside[y, x] and a.mat[y, x] == m:
                    a.put(x, y, m, 3)                                                     # a dark rim against the cubes behind
        cube(a, m, cx, top, w, h, d)
        light(a, m, [(cx - w, top + h), (cx, top + 2 * h), (cx + w, top + h)], 0)
        for k in range(2, d, 2):
            light(a, m, [(cx - w + 1, top + h + k), (cx - 1, top + 2 * h + k - 1)], 2)
        for k in range(2, w, 2):
            light(a, m, [(cx + k, top + 2 * h - 1), (cx + k, top + 2 * h + d - 2)], 3)
    glint(a, (11, 1), (4, 4), (10, 8), (9, 8))


def g_bismuth(a, m):
    """After the user's references: stepped square frames stacked over one another, hooked at the corners, every colour."""
    def frame(x0, y0, size, colours):
        R(a, [x0 - 1, y0 - 1, x0 + size + 1, y0 + size + 1], "obsidian", 2)
        for k, c in enumerate(colours):                                                    # step inside step, each its own colour
            R(a, [x0 + k, y0 + k, x0 + size - k, y0 + size - k], c, 0)
            R(a, [x0 + k + 1, y0 + k + 1, x0 + size - k, y0 + size - k], c, 2)
        n = len(colours)
        R(a, [x0 + n, y0 + n, x0 + size - n, y0 + size - n], "obsidian", 1)                  # the hollow middle
        R(a, [x0 + size - n, y0 + size - n - 1, x0 + size - 1, y0 + size - n - 1], colours[0], 1)   # the hook
    frame(8, 1, 7, ("bi_gold", "bi_pink"))
    frame(1, 2, 8, ("bi_teal", "bi_gold", "bi_pink"))
    frame(5, 7, 9, ("bi_pink", "bi_teal", "bi_gold"))
    glint(a, (2, 2), (9, 1), (6, 7))


def g_copper(a, m):
    """Native copper grows like the silver does: a matted knot of metal wire, gone green here and there."""
    a.fill(a.mask("poly", [(3, 9), (7, 5), (11, 8), (13, 12), (8, 13), (4, 12)]), m, 3)
    for pts in ([(1, 12), (4, 8), (7, 9), (10, 5), (13, 4)], [(3, 5), (6, 7), (9, 11), (13, 11), (16, 8)], [(2, 14), (6, 11), (10, 13), (13, 15)],
                [(5, 2), (8, 4), (7, 9), (5, 13)]):
        a.fill(a.mask("line", pts, 2), m, 1)
        a.fill(a.mask("line", pts, 1), m, 0)
    for pts in ([(13, 4), (15, 2), (16, 4), (14, 5)], [(3, 5), (1, 3), (0, 6)], [(1, 12), (0, 15), (3, 16)], [(10, 5), (9, 1), (12, 0)],
                [(13, 15), (16, 14), (15, 12)]):
        a.fill(a.mask("line", pts, 1), m, 1)                                              # loose curls
    for x, y in ((4, 9), (8, 8), (9, 12), (13, 11), (6, 4)):
        a.put(x, y, "emerald", 1)
    glint(a, (10, 5), (3, 5), (6, 11))


def g_fluorite(a, m):
    """After the user's references: a big green crystal with its corners cut off, sitting on pale flaky rock."""
    P(a, [(6, 0), (10, 0), (15, 5), (15, 9), (11, 13), (5, 13), (1, 9), (1, 6)], m, 1)
    P(a, [(6, 0), (10, 0), (10, 2), (6, 2)], m, 0)                                       # the little flat top
    P(a, [(6, 2), (10, 2), (12, 7), (9, 11), (4, 11), (2, 7)], m, 1)                     # the face toward you
    P(a, [(6, 2), (10, 2), (7, 5), (4, 8), (2, 7)], m, 0)
    P(a, [(10, 0), (15, 5), (15, 9), (12, 7), (10, 2)], m, 2)
    P(a, [(12, 7), (15, 9), (11, 13), (9, 11)], m, 3)
    P(a, [(4, 11), (9, 11), (11, 13), (5, 13)], m, 0)
    a.fill(a.mask("ellipse", [6, 5, 9, 8]), m, 2)                                         # the darker heart seen through it
    light(a, m, [(6, 2), (10, 2), (12, 7), (9, 11), (4, 11), (2, 7), (6, 2)], 0)
    P(a, [(0, 12), (3, 11), (5, 13), (8, 12), (11, 13), (14, 11), (16, 13), (13, 16), (4, 16), (1, 15)], "mica", 1)
    for x, y in ((1, 13), (3, 12), (7, 14), (11, 14), (14, 12), (5, 15)):                  # the flakes
        a.put(x, y, "mica", 0), a.put(x + 1, y, "mica", 0)
    for x, y in ((3, 14), (9, 15), (13, 14), (6, 13), (10, 13)):
        a.put(x, y, "mica", 2)
    glint(a, (5, 3), (4, 4), (7, 1))


def g_aquamarine(a, m):
    """Long six-sided columns with flat tops, standing on a bit of pale rock."""
    for x0, top, w, bottom in ((10, 3, 5, 13), (3, 0, 6, 14)):
        mid = x0 + w // 2
        P(a, [(x0, top + 1), (x0 + 2, top), (x0 + w - 2, top), (x0 + w, top + 1), (x0 + w, bottom), (x0, bottom)], m, 1)
        R(a, [x0, top + 2, x0 + 1, bottom], m, 0)
        R(a, [x0 + w - 1, top + 2, x0 + w, bottom], m, 2)
        P(a, [(x0, top + 1), (x0 + 2, top), (x0 + w - 2, top), (x0 + w, top + 1), (x0 + w - 2, top + 2), (x0 + 2, top + 2)], m, 0)
        light(a, m, [(x0, top + 2), (x0 + 2, top + 3), (x0 + w - 2, top + 3), (x0 + w, top + 2)], 2)
        light(a, m, [(mid, top + 4), (mid, bottom - 1)], 2)                               # the fine lines up its sides
        glint(a, (x0 + 2, top + 5), (x0 + 2, top + 6))
    light(a, m, [(9, 6), (9, 13)], 3)
    P(a, [(0, 14), (3, 12), (7, 13), (10, 12), (15, 13), (16, 15), (12, 16), (3, 16)], "salt", 1)
    light(a, "salt", [(1, 14), (3, 13), (7, 14), (10, 13), (14, 13)])
    for x, y in ((5, 15), (12, 15), (9, 15)):
        a.put(x, y, "salt", 2)


def g_tourmaline(a, m):
    """After the user's references: a watermelon slice, a rounded triangle with its striped side showing."""
    P(a, [(6, 0), (9, 0), (13, 3), (16, 9), (16, 12), (13, 14), (4, 14), (1, 12), (1, 8), (3, 3)], "tourm_g", 3)   # the side of the slice
    for x, y in ((11, 2), (13, 4), (14, 6), (15, 8), (16, 10), (4, 2), (2, 5)):
        a.put(x, y, "tourm_g", 2)
    light(a, "tourm_g", [(3, 3), (6, 0), (9, 0), (13, 3)], 2)
    P(a, [(6, 2), (8, 2), (11, 5), (14, 11), (14, 13), (11, 16), (3, 16), (0, 14), (0, 11), (3, 6)], "tourm_g", 2)   # the rind
    P(a, [(6, 3), (8, 3), (11, 7), (13, 11), (12, 14), (10, 15), (4, 15), (1, 13), (1, 11), (4, 6)], "tourm_g", 1)
    P(a, [(6, 5), (8, 5), (11, 10), (12, 12), (10, 14), (4, 14), (2, 12), (4, 8)], "quartz", 1)                      # the pale ring
    P(a, [(6, 6), (8, 6), (10, 10), (11, 12), (9, 13), (5, 13), (3, 12), (4, 10)], m, 1)                             # the pink heart
    P(a, [(6, 6), (8, 6), (6, 10), (3, 12), (4, 10)], m, 0)
    P(a, [(11, 12), (9, 13), (5, 13), (6, 12), (9, 12)], m, 2)
    glint(a, (6, 7), (5, 9), (5, 10), (7, 3))


def g_topaz(a, m):
    """After the user's references: a tall golden column, finely lined, with a slanting roof."""
    P(a, [(3, 6), (10, 0), (13, 3), (13, 15), (11, 16), (5, 16), (3, 15)], m, 1)
    R(a, [6, 7, 9, 15], m, 2)                                                            # the deeper colour seen through the front
    R(a, [3, 7, 4, 15], m, 0)
    R(a, [11, 5, 11, 15], m, 0)
    R(a, [13, 4, 13, 15], m, 2)
    P(a, [(3, 6), (10, 0), (13, 3), (8, 6)], m, 0)                                       # the roof
    light(a, m, [(3, 7), (8, 6), (13, 3)], 3)
    light(a, m, [(6, 7), (6, 15)], 3), light(a, m, [(9, 7), (9, 13)], 1)
    for x, y in ((7, 12), (8, 13), (7, 14), (8, 10), (5, 13), (5, 14)):                    # the flaws that catch the light
        a.put(x, y, m, 1)
    glint(a, (10, 1), (9, 2), (4, 9), (4, 10), (11, 7), (7, 13))


def g_turquoise(a, m):
    """A polished piece of the stone itself, with its brown spider's web running through it."""
    out = [(4, 2), (9, 0), (13, 3), (16, 8), (14, 13), (9, 16), (4, 14), (1, 10), (1, 5)]
    P(a, out, m, 1)
    P(a, [(1, 5), (4, 2), (9, 0), (13, 3), (8, 4), (4, 7)], m, 0)
    P(a, [(16, 8), (14, 13), (9, 16), (4, 14), (9, 13), (13, 10)], m, 2)
    stone = a.mask("poly", out)
    for pts in ([(1, 7), (4, 6), (7, 7), (9, 4), (9, 0)], [(7, 7), (9, 10), (13, 9), (16, 8)], [(9, 10), (7, 13), (9, 16)],
                [(4, 6), (3, 10), (7, 13)], [(9, 4), (13, 6), (13, 9)], [(3, 10), (1, 11)], [(13, 9), (14, 13)]):
        veins = a.mask("line", pts, 1) & stone
        a.fill(veins, "leather", 2)
    for x, y in ((12, 4), (12, 3), (5, 12), (4, 12)):                                      # patches of the mother rock
        a.put(x, y, "leather", 1)
    glint(a, (5, 3), (6, 3), (5, 4), (3, 5))


GEMS = [    # id, name, shape, material (the crystals and gems first, then the ores and minerals; all drawn alike, 17 x 17)
    ("quartz", "Quartz", g_quartz, "quartz"),
    ("amethyst", "Amethyst", cluster, "amethyst"),
    ("citrine", "Citrine", g_citrine, "citrine"),
    ("garnet", "Garnet", g_garnet, "garnet"),
    ("peridot", "Peridot", g_peridot, "peridot"),
    ("topaz", "Topaz", g_topaz, "imperial"),
    ("turquoise", "Turquoise", g_turquoise, "turquoise"),
    ("opal", "Opal", g_opal, "opal"),
    ("emerald", "Emerald", g_emerald, "emerald"),
    ("sapphire", "Sapphire", g_sapphire, "sapphire"),
    ("ruby", "Ruby", g_ruby, "ruby"),
    ("diamond", "Diamond", brilliant, "diamond"),
    ("rose_quartz", "Rose quartz", g_rose, "rose"),
    ("smoky_quartz", "Smoky quartz", g_smoky, "smoky"),
    ("fluorite", "Fluorite", g_fluorite, "fluorite"),
    ("aquamarine", "Aquamarine", g_aquamarine, "aqua"),
    ("tourmaline", "Tourmaline", g_tourmaline, "tourm_p"),
    ("moonstone", "Moonstone", g_moonstone, "moonstone"),
    ("lapis", "Lapis lazuli", lapis, "lapis"),
    ("amber", "Amber", g_amber, "amber"),
    ("tanzanite", "Tanzanite", g_tanzanite, "tanzanite"),
    ("alexandrite", "Alexandrite", g_alexandrite, "alexandrite"),
    ("painite", "Painite", g_painite, "painite"),
    ("coal", "Coal", g_coal, "coal"),
    ("pyrite", "Pyrite", g_pyrite, "pyrite"),
    ("iron_ore", "Iron ore", g_iron, "hematite"),
    ("rock_salt", "Rock salt", salt, "salt"),
    ("copper", "Native copper", g_copper, "copper"),
    ("malachite", "Malachite", malachite, "malachite"),
    ("sulfur", "Sulfur", sulfur, "sulfur"),
    ("obsidian", "Obsidian", obsidian, "obsidian"),
    ("magnetite", "Magnetite", magnetite, "magnetite"),
    ("cinnabar", "Cinnabar", cinnabar, "cinnabar"),
    ("bismuth", "Bismuth", g_bismuth, "bismuth"),
    ("silver", "Silver", silver, "silver"),
    ("meteorite", "Meteorite", g_meteorite, "meteor"),
    ("uraninite", "Uraninite", g_uraninite, "pitch"),
    ("gold_nugget", "Gold nugget", gold_nugget, "nugget"),
    ("morkite", "Morkite", morkite, "morkite"),
    ("mithril", "Mithril", mithril, "mithril"),
    ("adamantite", "Adamantite", adamantite, "adamant"),
    ("tin", "Tin", tin, "tinore"),
    ("cobalt", "Cobalt", cobalt, "cobalt"),
    ("orichalcum", "Orichalcum", orichalcum, "orich"),
    ("redstone", "Redstone", redstone, "redstone"),
    ("kyber", "Kyber crystal", kyber, "kyber"),
    ("platinum", "Platinum", platinum, "platinum"),
    ("titanium", "Titanium", titanium, "titanium"),
    ("lead", "Lead", lead, "leadore"),
    ("tungsten", "Tungsten", tungsten, "tungsten"),
    ("demonite", "Demonite", demonite, "demonite"),
    ("crimtane", "Crimtane", crimtane, "crimtane"),
    ("nitra", "Nitra", nitra, "nitra"),
    ("red_sugar", "Red sugar", red_sugar, "sugar"),
    ("unobtainium", "Unobtainium", unobtainium, "unobt"),
    ("kryptonite", "Kryptonite", kryptonite, "krypt"),
    ("tiberium", "Tiberium crystal", tiberium("tib"), ""),
    ("tiberium_blue", "Blue tiberium crystal", tiberium("blue"), ""),
    ("soul_gem", "Soul gem", soul_gem, "soul"),
    ("star_shard", "Star fragment", star_shard, "starlight"),
]


# ---- duds (21 x 21) -------------------------------------------------------------------------------------------------------------

def boot(a):
    a.fill(a.mask("rect", [6, 2, 12, 12]), "leather")
    a.fill(a.mask("poly", [(6, 11), (12, 11), (16, 13), (18, 15), (18, 17), (6, 17)]), "leather")
    a.fill(a.mask("rect", [5, 18, 18, 19]), "leather", 3)
    for x in range(6, 13):
        a.put(x, 2, "leather", 0)
    for y in (6, 8, 10):
        a.put(11, y, "mustard", 1), a.put(12, y, "mustard", 0)
    a.put(16, 15, "ink", 1), a.put(17, 15, "ink", 1), a.put(17, 16, "ink", 1)       # the hole at the toe
    a.put(8, 4, "leather", 2), a.put(9, 9, "leather", 2)


def tin_can(a):
    a.fill(a.mask("rect", [5, 6, 15, 18]), "tin", 1)
    for y in range(6, 19):
        a.put(5, y, "tin", 0), a.put(6, y, "tin", 0), a.put(14, y, "tin", 2), a.put(15, y, "tin", 2)
    a.fill(a.mask("rect", [5, 10, 15, 15]), "rust", 1)
    for y in range(10, 16):
        a.put(6, y, "rust", 0), a.put(15, y, "rust", 2)
    a.fill(a.mask("ellipse", [5, 4, 15, 8]), "tin", 2)
    a.fill(a.mask("ellipse", [7, 5, 13, 7]), "ink", 1)
    P(a, [(13, 5), (16, 1), (18, 2), (17, 4), (15, 6)], "tin", 0)                  # the lid, bent open
    a.put(17, 1, "tin", 1), a.put(18, 3, "tin", 2)


def bone(a):
    a.fill(a.mask("rect", [5, 9, 15, 11]), "bone")
    for box in ([2, 6, 6, 10], [2, 10, 6, 14], [14, 6, 18, 10], [14, 10, 18, 14]):
        a.fill(a.mask("ellipse", box), "bone")
    a.put(9, 10, "bone", 2), a.put(12, 9, "bone", 2)


def skull(a):
    a.fill(a.mask("ellipse", [3, 2, 17, 14]), "bone")
    a.fill(a.mask("rect", [7, 13, 13, 17]), "bone", 1)
    a.fill(a.mask("ellipse", [5, 7, 9, 11]), "ink", 1)
    a.fill(a.mask("ellipse", [11, 7, 15, 11]), "ink", 1)
    a.put(10, 12, "ink", 1), a.put(10, 13, "ink", 1)
    for x in (8, 10, 12):
        a.put(x, 16, "bone", 3), a.put(x, 17, "bone", 3)
    for x in range(7, 14):
        a.put(x, 15, "bone", 2)
    a.put(15, 4, "bone", 3), a.put(14, 3, "bone", 3)                                # a crack


def ammonite(a):
    a.fill(a.mask("ellipse", [2, 2, 18, 18]), "shell")
    for i in range(160):                                                            # the coil
        t = i / 160 * 2.6 * 2 * math.pi
        r = 7.6 * (1 - i / 175)
        a.put(int(round(10 + r * math.cos(t))), int(round(10 + r * math.sin(t))), "shell", 3)
    for k in range(14):                                                             # ribs on the outer whorl
        t = k / 14 * 2 * math.pi
        a.put(int(round(10 + 6.3 * math.cos(t))), int(round(10 + 6.3 * math.sin(t))), "shell", 2)


def crowbar(a):
    for (x0, y0), (x1, y1) in (((9, 6), (9, 19)), ((9, 6), (10, 3)), ((10, 3), (13, 2)), ((13, 2), (15, 4))):
        a.fill(a.mask("line", [(x0, y0), (x1, y1)], 2), "red", 1)
    for y in range(6, 19):
        a.put(8, y, "red", 0)
    a.fill(a.mask("line", [(15, 4), (15, 6)], 2), "tin", 1)                         # the worn claw
    a.put(16, 6, "tin", 0)
    a.fill(a.mask("poly", [(8, 18), (10, 18), (7, 20), (6, 20)]), "tin", 1)         # the flat end, bent a little
    a.put(9, 12, "red", 2), a.put(9, 9, "red", 2)


def ore_block(a):
    P(a, [(10, 2), (18, 6), (10, 10), (2, 6)], "stone", 0)
    P(a, [(2, 6), (10, 10), (10, 19), (2, 15)], "stone", 1)
    P(a, [(18, 6), (18, 15), (10, 19), (10, 10)], "stone", 2)
    for x, y, t in ((8, 4, 0), (12, 6, 0), (4, 9, 1), (7, 14, 1), (5, 13, 1), (13, 11, 2), (15, 14, 2), (12, 15, 2)):
        a.put(x, y, "gem", t), a.put(x + 1, y, "gem", t), a.put(x, y + 1, "gem", min(t + 1, 2)), a.put(x + 1, y + 1, "gem", min(t + 1, 2))


def dragon_toy(a):
    """A little carved purple dragon."""
    a.fill(a.mask("line", [(13, 17), (17, 18), (19, 15)], 2), "purple", 1)          # tail
    a.put(19, 14, "orange", 1), a.put(20, 13, "orange", 0)
    P(a, [(13, 10), (18, 5), (19, 9), (18, 13), (14, 13)], "orange")                # wing
    a.fill(a.mask("ellipse", [7, 10, 15, 19]), "purple")
    a.fill(a.mask("ellipse", [8, 12, 12, 18]), "orange", 1)
    P(a, [(11, 3), (12, 0), (13, 4)], "orange", 0)                                  # horns
    P(a, [(13, 5), (16, 2), (15, 7)], "orange", 1)
    a.fill(a.mask("ellipse", [5, 3, 14, 10]), "purple")
    a.fill(a.mask("ellipse", [2, 6, 8, 10]), "purple", 1)
    a.put(8, 5, "white", 0), a.put(8, 6, "ink", 1), a.put(3, 7, "purple", 3)
    a.fill(a.mask("rect", [7, 19, 9, 19]), "purple", 2), a.fill(a.mask("rect", [12, 19, 14, 19]), "purple", 2)


def crate(a):
    a.fill(a.mask("rect", [3, 3, 17, 17]), "leather", 1)
    for y in (7, 10, 13):                                                           # slats
        for x in range(5, 16):
            a.put(x, y, "leather", 2)
    for i in range(3, 18):                                                          # the frame
        a.put(i, 3, "mustard", 0), a.put(i, 4, "mustard", 1), a.put(i, 16, "mustard", 1), a.put(i, 17, "mustard", 2)
        a.put(3, i, "mustard", 0), a.put(4, i, "mustard", 1), a.put(16, i, "mustard", 1), a.put(17, i, "mustard", 2)
    for x, y in ((4, 4), (16, 4), (4, 16), (16, 16)):
        a.put(x, y, "ink", 1)


def coin_gem(a):
    P(a, [(10, 1), (15, 5), (15, 15), (10, 19), (5, 15), (5, 5)], "emerald", 1)
    P(a, [(10, 1), (15, 5), (15, 15), (10, 19)], "emerald", 2)
    P(a, [(10, 4), (13, 6), (13, 14), (10, 16), (7, 14), (7, 6)], "emerald", 0)
    P(a, [(10, 4), (13, 6), (13, 14), (10, 16)], "emerald", 1)
    a.put(8, 7, "white", 0), a.put(8, 8, "white", 0)


DUDS = [    # id, name, drawing
    ("boot", "Old boot", boot),
    ("tin_can", "Tin can", tin_can),
    ("bone", "Bone", bone),
    ("skull", "Small skull", skull),
    ("ammonite", "Ammonite fossil", ammonite),
    ("ore_block", "Blocky ore", ore_block),
    ("crate", "Wooden crate", crate),
    ("coin_gem", "Green coin gem", coin_gem),
]


def gem(i):
    _, _, shape, mat = GEMS[i]
    a = Art(17, 17)
    done = shape(a, mat)
    return a.render() if done is None else done


def dud(i):
    a = Art(21, 21)
    DUDS[i][2](a)
    return a.render()


def write_finds(out_dir):
    """The game's pictures: find_<id>_00.png, one per gem and dud (what each one is and says: assets/data/finds.json)."""
    import os
    from PIL import Image
    for i, g in enumerate(GEMS):
        Image.fromarray(gem(i), "RGBA").save(os.path.join(out_dir, f"find_{g[0]}_00.png"))
    for i, d in enumerate(DUDS):
        Image.fromarray(dud(i), "RGBA").save(os.path.join(out_dir, f"find_{d[0]}_00.png"))
    for id_, _, fn in PLUSH:
        Image.fromarray(draw25(fn), "RGBA").save(os.path.join(out_dir, f"find_{id_}_00.png"))
    for id_, _, fn in TREASURE + DICE + JUNK2 + RESOURCES + QUEST + BANJO + FOSSILS + NODS + lily_evil.FINDS:
        Image.fromarray(draw_find(fn), "RGBA").save(os.path.join(out_dir, f"find_{id_}_00.png"))
    # the loot boxes: find_<chest|coffer>_<rarity>_00.png closed, find_<...>_<rarity>_open_00.png open
    for kind, fn in (("chest", chest), ("coffer", coffer)):
        for rarity, trim in RARITY_TRIM:
            Image.fromarray(draw25(fn, trim=trim), "RGBA").save(os.path.join(out_dir, f"find_{kind}_{rarity}_00.png"))
            Image.fromarray(draw25(fn, trim=trim, open_=True), "RGBA").save(os.path.join(out_dir, f"find_{kind}_{rarity}_open_00.png"))
    # the weapons she forges in her cube: find_<id>_00.png (pointing left, the grip row in the middle). What hangs from one
    # swings in the game, so it is not one picture: findhang_<id>_00.png is only the thing at the end (the charm, the tassel,
    # the strip of cloth), and the links or the cord are drawn by the game. Returned: id -> "at" = where it is fastened in the
    # weapon's picture, "top" = the point of the end thing that hangs on the last link, "links" (each two pixels long),
    # "kind" (chain / cord / cloth = no links, the thing itself bends), "tones" = the links' four colours (animations.json
    # "find_hang").
    hang = {}
    for entry in WEAPONS:
        if entry[0] in NOT_IN_GAME:
            continue
        px, _ = weapon(entry)
        Image.fromarray(px, "RGBA").save(os.path.join(out_dir, f"find_{entry[0]}_00.png"))
        k = hanging_parts(entry[0])
        if k:
            at, ch, info = k
            Image.fromarray(ch, "RGBA").save(os.path.join(out_dir, f"findhang_{entry[0]}_00.png"))
            hang[entry[0]] = {"at": [int(at[0]), int(at[1])], **info}
    return hang


# ---- second set, for review (not in the game until the user has picked): plushies, treasure, more junk, the loot box ----------
M.update({
    "plush": ("f6f6f8", "d9dbe2", "a9adb8", "5a5e6c"),
    "dgrey": ("a4aab6", "727886", "4b505c", "24272f"),
    "pink": ("ffc9dc", "f58ab0", "c2577e", "6e2440"),
    "green": ("b9ee90", "6cc24a", "3f8a2c", "1e4a14"),
    "black": ("5c5a6c", "383642", "201e28", "0c0b10"),
    "gold": ("fff3a0", "f5c832", "c48a16", "6e4808"),
    "cream": ("fffaf0", "f4e2c0", "d2b488", "7a5f3c"),
    "blue": ("a4ccff", "3f7fe0", "2752a4", "122a5c"),
    "brown": ("c89868", "8e5c34", "5e3a1e", "2e1a0c"),
    "glass": ("dcf7e6", "8ed0aa", "4f9a78", "245040"),
    "violet": ("f6c4ff", "d060f4", "8a2cb4", "471060"),
    "slate": ("9aa1b0", "6c7282", "494e5c", "22252d"),
    "apple": ("f6f0c8", "e4d890", "b4a258", "5e5224"),
})
PLW = 25                            # the plushies' canvas; its middle column
PC = 12


def E(a, box, mat, tone=None):
    a.fill(a.mask("ellipse", box), mat, tone)


def R(a, box, mat, tone=None):
    a.fill(a.mask("rect", box), mat, tone)


def both(fn):
    """Draws a thing and its mirror image about the middle column: fn(sx) with sx(x) = the column to use."""
    fn(lambda x: x)
    fn(lambda x: 2 * PC - x)


def button_eye(a, x, y, mat="ink"):
    """A sewn-on button eye, 2 x 2 with a glint."""
    for dx in (0, 1):
        for dy in (0, 1):
            a.put(x + dx, y + dy, mat, 1 if mat == "ink" else 1)
    a.put(x, y, "white", 0)


def stitches(a, pts, mat, tone=3):
    """A dashed seam: every other pixel along the points."""
    for i, (x, y) in enumerate(pts):
        if i % 2 == 0:
            a.put(x, y, mat, tone)


def RB(a, x0, y0, x1, y1, mat, tone=None):
    """A rectangle and its mirror image about the middle column."""
    R(a, [x0, y0, x1, y1], mat, tone)
    R(a, [2 * PC - x1, y0, 2 * PC - x0, y1], mat, tone)


def plush_cube(a):
    """A soft grey cube with a heart on it."""
    R(a, [3, 3, 21, 21], "plush", 1)
    for x in range(3, 22):
        a.put(x, 3, "plush", 0), a.put(x, 21, "plush", 2)
    for y in range(3, 22):
        a.put(3, y, "plush", 0), a.put(21, y, "plush", 2)
    for x0, y0 in ((3, 3), (16, 3), (3, 16), (16, 16)):                 # padded corners
        R(a, [x0, y0, x0 + 5, y0 + 5], "dgrey", 1)
        for i in range(6):
            a.put(x0 + i, y0, "dgrey", 0), a.put(x0 + i, y0 + 5, "dgrey", 2)
    for x0, y0, x1, y1 in ((10, 3, 14, 5), (10, 19, 14, 21), (3, 10, 5, 14), (19, 10, 21, 14)):     # edge bars
        R(a, [x0, y0, x1, y1], "dgrey", 1)
    for i in (6, 7, 17, 18):                                            # pink piping
        a.put(i, 12, "pink", 1), a.put(12, i, "pink", 1)
    E(a, [7, 7, 17, 17], "white", 0)
    for x, y in ((10, 10), (11, 10), (13, 10), (14, 10), (9, 11), (10, 11), (11, 11), (12, 11), (13, 11), (14, 11), (15, 11),
                 (9, 12), (10, 12), (11, 12), (12, 12), (13, 12), (14, 12), (15, 12), (10, 13), (11, 13), (12, 13), (13, 13), (14, 13),
                 (11, 14), (12, 14), (13, 14), (12, 15)):
        a.put(x, y, "pink", 1)
    a.put(10, 10, "pink", 0), a.put(10, 11, "pink", 0)
    a.put(15, 12, "pink", 2), a.put(14, 13, "pink", 2), a.put(13, 14, "pink", 2)
    for x, y in ((3, 3), (21, 3), (3, 21), (21, 21)):                   # soft corners
        a.mat[y, x] = ""
    for x, y in ((9, 5), (15, 5), (9, 19), (15, 19), (5, 9), (5, 15), (19, 9), (19, 15)):          # a stitch at each pad's corner
        a.put(x, y, "dgrey", 3)


def plush_turret(a):
    """A white egg on three legs with one red eye."""
    for x0, y0, x1, y1 in ((9, 18, 5, 24), (15, 18, 19, 24), (12, 19, 12, 24)):
        a.fill(a.mask("line", [(x0, y0), (x1, y1)], 2), "black", 1)
    E(a, [6, 1, 18, 20], "plush")
    for y in range(3, 19):                                              # the side shells
        a.put(8, y, "plush", 2), a.put(16, y, "plush", 2)
    for y in range(2, 20):                                              # the dark seam down the middle
        a.put(12, y, "black", 1)
    E(a, [10, 8, 14, 12], "black", 2)
    both(lambda sx: [a.put(sx(9), y, "plush", 2) for y in (9, 10, 11)])
    a.put(12, 10, "red", 1), a.put(11, 10, "red", 0), a.put(13, 10, "red", 2), a.put(12, 9, "red", 0), a.put(12, 11, "red", 2)
    a.fill(a.mask("line", [(15, 3), (19, 0)], 1), "black", 1)           # the aerial
    stitches(a, [(7, y) for y in range(5, 17)], "plush", 2)
    stitches(a, [(17, y) for y in range(6, 16)], "plush", 3)


def plush_dragon(a):
    """A chubby purple dragon with orange horns, wings and belly."""
    both(lambda sx: P(a, [(sx(7), 15), (sx(1), 10), (sx(2), 18), (sx(6), 19)], "orange"))          # wings
    a.fill(a.mask("line", [(17, 21), (22, 20), (23, 17)], 2), "purple", 1)                         # tail
    P(a, [(22, 17), (24, 14), (24, 18)], "orange", 0)
    E(a, [7, 13, 17, 23], "purple")
    E(a, [9, 15, 15, 22], "orange", 0)
    for y in (17, 19, 21):
        for x in range(10, 15):
            a.put(x, y, "orange", 1)
    both(lambda sx: E(a, sorted([sx(5), sx(10)])[:1] + [21] + sorted([sx(5), sx(10)])[1:] + [24], "purple", 2))      # feet
    both(lambda sx: P(a, [(sx(7), 5), (sx(4), 0), (sx(10), 3)], "orange"))                         # horns
    for y in range(0, 4):
        a.put(12, y, "orange", 1)                                                                  # crest
    E(a, [4, 3, 20, 14], "purple")
    E(a, [8, 9, 16, 14], "purple", 0)                                                              # snout
    a.put(10, 11, "purple", 3), a.put(14, 11, "purple", 3)
    for x in range(10, 15):
        a.put(x, 13, "purple", 2)
    button_eye(a, 7, 7), button_eye(a, 16, 7)
    stitches(a, [(12, y) for y in range(4, 9)], "purple", 3)
    stitches(a, [(x, 16) for x in range(9, 16)], "orange", 3)
    both(lambda sx: stitches(a, [(sx(3), y) for y in range(12, 18)], "orange", 3))


def plush_bandicoot(a):
    """An orange marsupial with a big goofy grin, blue shorts and a tuft of hair."""
    both(lambda sx: P(a, [(sx(6), 8), (sx(2), 1), (sx(10), 5)], "orange"))                         # ears
    both(lambda sx: [a.put(sx(x), y, "pink", 1) for x, y in ((4, 4), (5, 5), (4, 5))])
    P(a, [(10, 5), (11, 0), (12, 3), (13, 0), (14, 5)], "rust", 1)                                  # the tuft
    both(lambda sx: a.fill(a.mask("line", [(sx(8), 16), (sx(4), 19)], 2), "orange", 1))            # arms
    both(lambda sx: a.put(sx(4), 19, "cream", 1))
    E(a, [8, 14, 16, 21], "orange")
    stitches(a, [(12, y) for y in range(16, 19)], "orange", 3)
    R(a, [8, 19, 16, 21], "blue", 1)
    for x in range(8, 17):
        a.put(x, 19, "blue", 0)
    RB(a, 7, 22, 10, 24, "brown", 1)                                                               # shoes
    both(lambda sx: a.put(sx(8), 22, "white", 0))
    E(a, [3, 4, 21, 16], "orange")
    E(a, [6, 11, 18, 17], "cream")                                                                 # muzzle
    for x in range(8, 17):                                                                         # the grin, wide open
        a.put(x, 14, "ink", 1), a.put(x, 15, "white", 0)
    a.put(7, 13, "ink", 1), a.put(17, 13, "ink", 1)
    for x in (10, 12, 14):
        a.put(x, 15, "cream", 2)
    for x in range(9, 16):
        a.put(x, 16, "red", 2)
    R(a, [11, 11, 13, 12], "ink", 1)                                                               # nose
    a.put(11, 11, "white", 0)
    RB(a, 7, 6, 9, 9, "white", 0)                                                                  # big round eyes
    both(lambda sx: [a.put(sx(9), y, "ink", 1) for y in (8, 9)])                                    # looking at his own nose
    both(lambda sx: [a.put(sx(8), y, "green", 2) for y in (8, 9)])
    both(lambda sx: [a.put(sx(x), y, "ink", 1) for x, y in ((6, 4), (7, 4), (8, 5), (9, 5))])        # eyebrows up at the outside


def plush_creeper(a):
    """A blocky green thing with a long face."""
    both(lambda sx: R(a, sorted([sx(6), sx(11)])[:1] + [20] + sorted([sx(6), sx(11)])[1:] + [24], "green", 2))       # feet
    both(lambda sx: [a.put(sx(x), 24, "ink", 1) for x in (7, 9)])
    R(a, [9, 13, 15, 20], "green", 1)
    R(a, [5, 0, 19, 13], "green", 1)
    for x in range(5, 20):
        a.put(x, 0, "green", 0), a.put(x, 13, "green", 2)
    for i, (x, y) in enumerate(((6, 2), (9, 1), (13, 2), (17, 1), (18, 5), (6, 7), (7, 11), (17, 10), (12, 3), (10, 15), (14, 17), (11, 19), (15, 11), (8, 9))):
        a.put(x, y, "green", 0 if i % 2 == 0 else 2)                                                 # the mottling
    both(lambda sx: R(a, sorted([sx(7), sx(9)])[:1] + [4] + sorted([sx(7), sx(9)])[1:] + [6], "ink", 1))              # eyes
    R(a, [11, 7, 13, 10], "ink", 1)                                                                # the mouth
    both(lambda sx: R(a, sorted([sx(10), sx(10)])[:1] + [9] + sorted([sx(10), sx(10)])[1:] + [11], "ink", 1))
    both(lambda sx: a.put(sx(7), 4, "black", 0))
    for x, y in ((5, 0), (19, 0), (5, 13), (19, 13)):                                              # soft corners
        a.mat[y, x] = ""
    stitches(a, [(12, y) for y in range(14, 20)], "green", 3)
    stitches(a, [(x, 1) for x in range(7, 18)], "green", 2)


def plush_night_dragon(a):
    """A black dragon with grey horns, bat wings and violet eyes."""
    def wing(sx):
        P(a, [(sx(8), 12), (sx(2), 3), (sx(0), 10), (sx(2), 11), (sx(0), 16), (sx(3), 16), (sx(4), 19), (sx(7), 17)], "dgrey", 1)
        a.fill(a.mask("line", [(sx(8), 12), (sx(2), 3)], 2), "black", 1)                            # the arm along the top
        a.fill(a.mask("line", [(sx(6), 11), (sx(1), 15)], 1), "dgrey", 2)                           # one finger through the membrane
        a.put(sx(2), 3, "dgrey", 0), a.put(sx(2), 2, "dgrey", 0)                                    # the claw at the tip
    both(wing)
    a.fill(a.mask("line", [(16, 21), (21, 22), (23, 19)], 2), "black", 1)                          # tail
    a.put(23, 18, "dgrey", 0), a.put(24, 17, "dgrey", 0)
    E(a, [7, 12, 17, 23], "black")
    for y in (15, 17, 19, 21):
        for x in range(10, 15):
            a.put(x, y, "dgrey", 2)
    RB(a, 6, 22, 10, 24, "black", 2)
    both(lambda sx: [a.put(sx(x), 24, "dgrey", 0) for x in (6, 8)])                                  # claws
    both(lambda sx: P(a, [(sx(8), 4), (sx(5), 0), (sx(10), 3)], "dgrey", 0))                         # horns
    E(a, [5, 2, 19, 13], "black")
    R(a, [8, 9, 16, 13], "black", 0)                                                               # the square snout
    a.put(9, 10, "ink", 1), a.put(15, 10, "ink", 1)
    for x in range(9, 16):
        a.put(x, 12, "black", 2)
    both(lambda sx: [a.put(sx(x), 7, "violet", 1) for x in (7, 8, 9)])                               # eyes
    both(lambda sx: [a.put(sx(x), 6, "violet", 0) for x in (7, 8)])
    for y in (1, 2):
        a.put(12, y, "dgrey", 0)                                                                   # back spikes
    stitches(a, [(12, y) for y in range(3, 9)], "dgrey", 2)


def plush_cat(a):
    """A cream cat on two legs with a little acorn cap and a bone club on a stick: a hunter's helper."""
    a.fill(a.mask("line", [(16, 20), (21, 19), (22, 15), (20, 13)], 2), "cream", 1)                # tail
    a.put(20, 13, "brown", 1), a.put(21, 13, "brown", 1), a.put(21, 14, "brown", 1)
    a.fill(a.mask("line", [(5, 20), (2, 12)], 1), "brown", 1)                                      # the club's stick
    E(a, [0, 7, 3, 11], "bone")                                                                    # and its bone head
    a.put(1, 8, "white", 0), a.put(0, 12, "bone", 1), a.put(3, 12, "bone", 1)
    both(lambda sx: P(a, [(sx(7), 9), (sx(5), 2), (sx(11), 5)], "cream"))                            # ears
    both(lambda sx: [a.put(sx(x), y, "pink", 1) for x, y in ((6, 5), (7, 5), (7, 6))])
    both(lambda sx: a.put(sx(5), 2, "brown", 1))
    both(lambda sx: a.fill(a.mask("line", [(sx(8), 16), (sx(5), 19)], 2), "cream", 1))             # arms
    E(a, [8, 14, 16, 22], "cream")
    E(a, [10, 17, 14, 21], "white", 0)
    a.fill(a.mask("line", [(8, 15), (16, 15)], 1), "red", 1)                                       # a collar
    a.put(12, 16, "gold", 0), a.put(12, 17, "gold", 2)                                             # with a bell
    RB(a, 7, 22, 10, 24, "cream", 1)                                                               # feet
    both(lambda sx: a.put(sx(8), 24, "cream", 3))
    E(a, [5, 4, 19, 15], "cream")
    E(a, [9, 1, 15, 5], "brown")                                                                   # the acorn cap, perched between the ears
    for x, y in ((10, 2), (12, 3), (14, 2), (11, 4), (13, 4)):
        a.put(x, y, "brown", 2)
    for x in range(9, 16):
        a.put(x, 5, "brown", 3)
    a.put(12, 0, "brown", 1)
    RB(a, 7, 8, 9, 10, "blue", 1)                                                                  # big eyes
    both(lambda sx: [a.put(sx(7), 8, "white", 0), a.put(sx(8), 9, "ink", 1), a.put(sx(9), 9, "ink", 1), a.put(sx(9), 10, "blue", 2)])
    both(lambda sx: a.put(sx(6), 12, "pink", 0))                                                    # rosy cheeks
    a.put(12, 11, "pink", 1)                                                                       # nose and mouth
    a.put(11, 12, "cream", 3), a.put(12, 12, "cream", 2), a.put(13, 12, "cream", 3), a.put(10, 13, "cream", 3), a.put(14, 13, "cream", 3)
    stitches(a, [(12, y) for y in range(18, 22)], "cream", 2)


PLUSH = [    # id, label, drawing
    ("plush_cube", "Cube with a heart", plush_cube),
    ("plush_turret", "White turret", plush_turret),
    ("dragon_toy", "Purple dragon", plush_dragon),          # (keeps the id of the carved figurine it replaced)
    ("plush_bandicoot", "Orange bandicoot", plush_bandicoot),
    ("plush_creeper", "Green creeper", plush_creeper),
    ("plush_night_dragon", "Black end dragon", plush_night_dragon),
    ("plush_cat", "Hunter's cat", plush_cat),
]


# ---- an original starter trio (fire, grass, water), sewn like the plushies above: shaded by itself, button eyes, seams ----
M["ember"] = ("ffa066", "ee5422", "bc3a12", "6e2208")


def sewn_on(a, mask, mat, tone=None):
    """A part sewn on top of what is there (a leg, a head): a soft seam (the shade tone, as the others have) where it lies on something."""
    for y in range(mask.shape[0]):
        for x in range(mask.shape[1]):
            if mask[y, x] or not a.mat[y, x]:
                continue
            if any(0 <= y + dy < mask.shape[0] and 0 <= x + dx < mask.shape[1] and mask[y + dy, x + dx]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                a.put(x, y, mat, 2)
    a.fill(mask, mat, tone)


def side(sx, x0, y0, x1, y1):
    """A box on one side, for both()."""
    xa, xb = sorted((sx(x0), sx(x1)))
    return [xa, y0, xb, y1]


def plush_ember_salamander(a):
    """Fire: an orange-red salamander with yellow spots, a felt flame for a crest and another on its tail."""
    E(a, [7, 13, 17, 23], "ember")                                                                 # body
    E(a, [9, 16, 15, 22], "gold", 0)                                                               # felt belly
    both(lambda sx: sewn_on(a, a.mask("line", [(sx(8), 16), (sx(6), 19)], 2), "ember", 0))          # arms
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 4, 21, 10, 24)), "ember", 1))             # feet
    both(lambda sx: [a.put(sx(x), 24, "gold", 0) for x in (5, 7)])                                  # toes
    sewn_on(a, a.mask("ellipse", [4, 3, 20, 15]), "ember")                                         # big round head
    c = Art(a.w, a.h)                                                                              # the flame crest: behind the
    P(c, [(8, 5), (8, 1), (10, 3), (11, 2), (12, 0), (13, 2), (14, 3), (16, 1), (16, 5)], "gold", 1)                # head, so it
    P(c, [(11, 4), (12, 2), (13, 4)], "gold", 0)                                                    # grows out of it
    behind = (a.mat == "") & (c.mat != "")
    a.mat[behind], a.tone[behind] = c.mat[behind], c.tone[behind]
    for x, y in ((11, 3), (12, 3), (13, 3), (12, 4)):                                               # and one tongue onto the brow
        a.put(x, y, "gold", 1)
    button_eye(a, 7, 8), button_eye(a, 16, 8)
    both(lambda sx: [a.put(sx(x), 12, "gold", 1) for x in (6, 7)])                                  # spots on the cheeks
    for x, y in ((10, 12), (11, 13), (12, 13), (13, 13), (14, 12)):
        a.put(x, y, "ember", 3)
    stitches(a, [(12, y) for y in range(8, 11)], "ember", 3)
    stitches(a, [(x, 17) for x in range(10, 15)], "gold", 3)
    a.mat[:, :-2], a.tone[:, :-2] = a.mat[:, 2:].copy(), a.tone[:, 2:].copy()                     # make room for the tail
    a.mat[:, -2:] = ""
    t = Art(a.w, a.h)                                                                              # the tail, behind her
    t.fill(t.mask("line", [(13, 21), (19, 22), (21, 20), (21, 18)], 3), "ember", 1)
    P(t, [(21, 18), (19, 16), (19, 13), (20, 14), (21, 8), (23, 12), (24, 11), (24, 16), (23, 18)], "orange", 1)    # its flame
    P(t, [(21, 17), (20, 15), (21, 12), (22, 14), (23, 15), (22, 17)], "gold", 0)
    behind = (a.mat == "") & (t.mat != "")
    a.mat[behind], a.tone[behind] = t.mat[behind], t.tone[behind]


def plush_clover_frog(a):
    """Grass: a wide little frog crouched on all fours, wearing a felt pink blossom."""
    E(a, [6, 13, 18, 21], "green", 2)                                                              # body, low and back
    E(a, [9, 15, 15, 21], "cream", 1)                                                              # felt chest
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 0, 14, 7, 22)), "green"))                 # haunches
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 0, 21, 5, 24)), "green", 1))              # hind feet, out wide
    both(lambda sx: sewn_on(a, a.mask("rect", side(sx, 7, 16, 9, 23)), "green", 1))                 # front legs
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 6, 22, 10, 24)), "green", 1))             # front feet
    both(lambda sx: [a.put(sx(x), 24, "orange", 0) for x in (1, 3, 7, 9)])                          # toes
    for y in (23, 24):
        a.mat[y, 11:14] = ""                                                                       # floor between the front feet
    both(lambda sx: E(a, side(sx, 3, 6, 9, 13), "green"))                                          # eye domes
    sewn_on(a, a.mask("ellipse", [2, 8, 22, 17]), "green")                                         # wide flat head
    button_eye(a, 5, 9), button_eye(a, 18, 9)
    both(lambda sx: [a.put(sx(x), 13, "pink", 0) for x in (4, 5)])
    for x, y in ((6, 12), (7, 13), (8, 14), (9, 14), (10, 14), (11, 14), (12, 14), (13, 14), (14, 14), (15, 14), (16, 14), (17, 13), (18, 12)):
        a.put(x, y, "green", 3)                                                                    # the long mouth
    f = Art(a.w, a.h)                                                                              # an open felt blossom
    for petal in ([(0, 9), (3, 8), (7, 9), (7, 13), (1, 14)], [(24, 9), (21, 8), (17, 9), (17, 13), (23, 14)],     # behind the
                  [(2, 1), (7, 2), (10, 6), (7, 10), (3, 6)], [(22, 1), (17, 2), (14, 6), (17, 10), (21, 6)],   # head, like a
                  [(12, 0), (15, 3), (14, 8), (10, 8), (9, 3)]):                                                # sun hat
        sewn_on(f, f.mask("poly", petal), "pink", 1)
    for x, y in ((12, 2), (12, 3), (5, 4), (6, 5), (19, 4), (18, 5), (2, 11), (3, 11), (22, 11), (21, 11)):    # petal creases
        f.put(x, y, "pink", 0)
    for x, y in ((11, 6), (13, 6), (12, 5)):                                                       # stamens
        f.put(x, y, "nugget", 0)
    behind = (a.mat == "") & (f.mat != "")
    a.mat[behind], a.tone[behind] = f.mat[behind], f.tone[behind]
    stitches(a, [(x, 19) for x in range(11, 14)], "cream", 3)


def plush_tide_turtle(a):
    """Water: a round baby sea turtle, a small panelled deep blue shell round its middle, felt flippers."""
    E(a, [3, 10, 21, 23], "sapphire")                                                              # shell, a rim round the body
    stitches(a, [(x, 16) for x in (4, 5, 6, 18, 19, 20)], "sapphire", 3)                            # panel seams
    sewn_on(a, a.mask("ellipse", [8, 13, 16, 23]), "teal")                                         # body
    E(a, [9, 15, 15, 22], "shell", 1)                                                              # felt under side
    both(lambda sx: sewn_on(a, a.mask("poly", [(sx(9), 16), (sx(7), 16), (sx(5), 18), (sx(6), 19), (sx(9), 18)]), "teal", 0))   # front flippers
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 4, 21, 10, 24)), "teal", 1))              # back flippers
    sewn_on(a, a.mask("ellipse", [4, 2, 20, 14]), "teal")                                          # big round head
    button_eye(a, 7, 7), button_eye(a, 16, 7)
    both(lambda sx: [a.put(sx(x), 11, "pink", 0) for x in (6, 7)])
    for x, y in ((10, 11), (11, 12), (12, 12), (13, 12), (14, 11)):
        a.put(x, y, "teal", 3)
    stitches(a, [(12, y) for y in range(3, 9)], "teal", 3)
    stitches(a, [(x, 17) for x in range(10, 15)], "shell", 3)
    stitches(a, [(x, 20) for x in range(10, 15)], "shell", 3)


PLUSH += [    # id, label, drawing
    ("plush_ember_salamander", "Ember salamander (fire)", plush_ember_salamander),
    ("plush_clover_frog", "Blossom frog (grass)", plush_clover_frog),
    ("plush_tide_turtle", "Tide turtle (water)", plush_tide_turtle),
]


# ---- fourteen more soft toys, each an original of hers --------------------------------------------------------------------------
M.update({
    "diverbrass": ("f0c878", "b8803c", "7c4e24", "38200e"),
    "diverwood": ("c89458", "8c5c30", "5c381c", "281408"),
    "diverred": ("a85858", "783038", "501c28", "280c14"),
    "divertank": ("a8d8f0", "3c5c9c", "283c70", "101a3c"),
    "p_bow": ("ffc8d8", "f07898", "b84868", "5c1c34"),
    "leadboot": ("8c8a94", "5c5a68", "3e3c4a", "1c1a26"),
    "p_red": ("ff8a70", "e03a30", "a81c22", "550a12"),
    "p_fish": ("a8f0c8", "3cc08c", "238064", "0c3e34"),
    "p_fin": ("ffc078", "f07c2c", "b4501a", "5c2408"),
    "p_yellow": ("fff7a8", "fcd832", "d8a414", "6e4c06"),
    "p_white": ("ffffff", "f0eef2", "c4c0cc", "625e70"),
    "p_wood": ("d8a066", "a86c38", "744420", "3a200c"),
    "p_bug": ("e0b070", "b07838", "7c4c22", "3c220c"),
    "p_glow": ("f0ffb0", "a8f040", "58b418", "265406"),
    "p_hug": ("f4d8b4", "dcae82", "ac7c58", "5a3822"),
    "p_cactus": ("c4f07c", "7cc43c", "4c8c24", "1e460c"),
    "p_gob": ("c8e880", "8cb448", "5c7c2c", "2a3a10"),
    "p_sack": ("e8cc98", "c09c60", "8c6c3a", "483416"),
    "p_fur": ("c8905c", "925a30", "643818", "321a08"),
    "p_claw": ("b8f090", "68bc48", "3c8028", "163c0c"),
    "p_grey": ("dce4ee", "a8b4c4", "707c90", "353e4e"),
    "p_wing": ("c8a0f0", "8c58c8", "5c3490", "2a1248"),
    "p_fry": ("fffbd0", "ffe070", "c88420", "5c3404"),
})


def toy_paste(a, layer, behind=False):
    m = (layer.mat != "") & ((a.mat == "") if behind else True)
    a.mat[m], a.tone[m] = layer.mat[m], layer.tone[m]


def toy_puts(a, pts, mat, tone=1):
    for x, y in pts:
        a.put(x, y, mat, tone)


def toy_line(a, pts, mat, tone=None, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


def plush_imp(a):
    """A round red floating imp: one big eye, stubby horns, a wide grin."""
    both(lambda sx: P(a, [(sx(7), 6), (sx(3), 0), (sx(4), 4), (sx(5), 9)], "cream", 1))     # horns
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 1, 13, 5, 17)), "p_red", 2))      # little hands
    sewn_on(a, a.mask("ellipse", [3, 3, 21, 23]), "p_red")
    for x in (8, 12, 16):                                                                   # bumps on top
        a.put(x, 3, "p_red", 0), a.put(x, 2, "p_red", 0)
    E(a, [8, 5, 16, 13], "p_white", 0)
    E(a, [10, 7, 14, 11], "green", 1)
    R(a, [11, 8, 13, 10], "ink", 1)
    a.put(11, 8, "p_white", 0)
    R(a, [6, 15, 18, 19], "ink", 1)                                                         # the grin
    a.mat[15, 6], a.mat[15, 18], a.mat[19, 6], a.mat[19, 18] = "p_red", "p_red", "p_red", "p_red"
    for x in (7, 9, 11, 13, 15, 17):
        a.put(x, 15, "p_white", 0)
    for x in (8, 10, 12, 14, 16):
        a.put(x, 19, "p_white", 1)
    toy_puts(a, [(11, 18), (12, 18), (13, 18)], "pink", 1)
    stitches(a, [(x, 21) for x in range(9, 16)], "p_red", 3)


def plush_frogfish(a):
    """A little fish-frog: huge yellow eyes, an orange back fin, webbed feet."""
    P(a, [(8, 7), (9, 1), (11, 4), (12, 0), (13, 4), (15, 1), (16, 7)], "p_fin", 1)         # crest
    E(a, [8, 13, 16, 21], "p_fish")
    E(a, [10, 15, 14, 20], "cream", 1)
    both(lambda sx: toy_line(a, [(sx(8), 15), (sx(4), 19)], "p_fish", 1, 2))                    # arms
    both(lambda sx: toy_puts(a, [(sx(x), y) for x, y in ((2, 20), (3, 20), (4, 20), (2, 21), (4, 21))], "p_fin", 1))
    both(lambda sx: toy_line(a, [(sx(9), 20), (sx(8), 23)], "p_fish", 1, 2))                    # legs
    both(lambda sx: P(a, [(sx(9), 23), (sx(4), 24), (sx(10), 24)], "p_fin", 1))
    sewn_on(a, a.mask("ellipse", [3, 5, 21, 15]), "p_fish")
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 3, 3, 10, 10)), "p_yellow", 1))
    both(lambda sx: R(a, side(sx, 6, 5, 7, 8), "ink", 1))
    both(lambda sx: a.put(sx(6), 5, "p_white", 0))
    R(a, [6, 12, 18, 13], "ink", 1)                                                         # wide open mouth
    toy_puts(a, [(x, 12) for x in (8, 11, 14, 17)], "p_white", 0)
    toy_puts(a, [(11, 13), (12, 13), (13, 13)], "pink", 1)


def plush_toothchest(a):
    """A soft chest that bites: felt teeth, a long tongue, two button eyes on the lid."""
    E(a, [3, 1, 21, 13], "p_wood")                                                          # domed lid
    R(a, [3, 7, 21, 10], "p_wood", 1)
    for x in (6, 18):
        toy_line(a, [(x, 2), (x, 10)], "gold", 1)
    button_eye(a, 8, 4), button_eye(a, 15, 4)
    R(a, [4, 11, 20, 16], "ink", 1)                                                         # the maw
    R(a, [3, 16, 21, 23], "p_wood", 1)
    R(a, [3, 16, 21, 16], "gold", 0)
    R(a, [3, 23, 21, 23], "p_wood", 2)
    for x in (6, 18):
        toy_line(a, [(x, 17), (x, 23)], "gold", 1)
    R(a, [3, 10, 21, 10], "gold", 2)
    for x in (4, 7, 10, 13, 16, 19):                                                        # felt teeth
        toy_puts(a, [(x, 11), (x + 1, 11), (x, 12)], "p_white", 0)
        toy_puts(a, [(x, 15), (x + 1, 15), (x + 1, 14)], "p_white", 1)
    t = Art(a.w, a.h)
    t.fill(t.mask("poly", [(9, 13), (15, 13), (15, 17), (17, 20), (16, 23), (12, 23), (11, 19), (9, 16)]), "pink", 1)
    toy_paste(a, t)
    stitches(a, [(13, y) for y in range(14, 22)], "pink", 3)
    R(a, [7, 18, 9, 20], "gold", 1)
    a.put(8, 19, "ink", 1)


def plush_cavebug(a):
    """A fat cave bug: a brown plated shell and a belly that glows."""
    both(lambda sx: [toy_line(a, [(sx(5), y), (sx(1), y + 3)], "p_fur", 1, 2) for y in (13, 18)])
    E(a, [3, 4, 21, 22], "p_bug")
    for y in (8, 12):                                                                       # plates
        stitches(a, [(x, y - (1 if 8 < x < 16 else 0)) for x in range(5, 20)], "p_bug", 3)
    sewn_on(a, a.mask("ellipse", [6, 13, 18, 23]), "p_glow")
    toy_puts(a, [(8, 15), (9, 15), (8, 16)], "p_white", 0)
    stitches(a, [(x, 18) for x in range(8, 17)], "p_glow", 2)
    stitches(a, [(x, 21) for x in range(9, 16)], "p_glow", 2)
    sewn_on(a, a.mask("ellipse", [7, 7, 17, 15]), "p_fur", 1)                               # head
    button_eye(a, 9, 9), button_eye(a, 14, 9)
    toy_puts(a, [(11, 13), (13, 13)], "cream", 1)
    both(lambda sx: toy_line(a, [(sx(9), 7), (sx(6), 2)], "p_fur", 2))
    both(lambda sx: toy_puts(a, [(sx(5), 1), (sx(6), 1), (sx(5), 2)], "p_glow", 1))


def plush_hen(a):
    """An indignant white hen seen from the side: a round breast, a tail fan, a red comb and a cross eye."""
    for tip in ([(15, 15), (18, 4), (20, 6), (19, 14)], [(16, 16), (22, 6), (23, 9), (20, 16)],     # tail fan
                [(17, 17), (24, 11), (24, 14), (20, 19)]):
        sewn_on(a, a.mask("poly", tip), "p_white", 1)
    sewn_on(a, a.mask("ellipse", [4, 11, 21, 22]), "p_white")                                # body
    toy_line(a, [(8, 8), (8, 15)], "p_white", 1, 7)                                              # neck into the breast
    E(a, [4, 3, 12, 11], "p_white")                                                          # head
    for x0, y0 in ((5, 2), (7, 0), (10, 2)):                                                 # comb: three round bumps
        E(a, [x0, y0, x0 + 2, y0 + 2], "p_red", 1)
    P(a, [(4, 6), (0, 8), (4, 9)], "p_fin", 1)                                               # beak
    E(a, [3, 10, 5, 13], "p_red", 1)                                                         # wattle
    R(a, [6, 6, 7, 7], "ink", 1)
    a.put(6, 6, "p_white", 0)
    toy_puts(a, [(5, 4), (6, 4), (7, 5), (8, 5)], "ink")                                         # a cross brow
    sewn_on(a, a.mask("poly", [(10, 13), (17, 13), (20, 16), (17, 16), (18, 18), (14, 18), (11, 17)]), "p_white", 0)   # wing
    stitches(a, [(x, 15) for x in range(11, 17)], "p_white", 3)
    for x in (10, 15):
        toy_line(a, [(x, 22), (x, 23)], "p_fin", 1)
        toy_puts(a, [(x - 2, 24), (x - 1, 24), (x, 24), (x + 1, 24)], "p_fin", 1)


def plush_fangbunny(a):
    """A small white rabbit with red eyes and two neat fangs."""
    both(lambda sx: E(a, side(sx, 6, 0, 10, 10), "p_white"))
    both(lambda sx: toy_line(a, [(sx(8), 2), (sx(8), 7)], "pink", 1))
    E(a, [7, 16, 17, 23], "p_white")
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 5, 21, 10, 24)), "p_white", 1))
    sewn_on(a, a.mask("ellipse", [4, 6, 20, 19]), "p_white")
    both(lambda sx: R(a, side(sx, 7, 10, 9, 11), "p_red", 1))
    both(lambda sx: a.put(sx(7), 10, "p_white", 0))
    both(lambda sx: toy_puts(a, [(sx(6), 8), (sx(7), 8), (sx(8), 9), (sx(9), 9)], "ink"))      # a mean brow
    toy_puts(a, [(11, 12), (12, 12), (13, 12), (12, 13)], "pink", 1)
    toy_puts(a, [(12, 14), (8, 14), (16, 14)] + [(x, 15) for x in range(9, 16)], "ink")        # the mouth line
    both(lambda sx: toy_puts(a, [(sx(8), 16), (sx(11), 16), (sx(8), 17), (sx(10), 17), (sx(9), 18)], "p_white", 3))     # two fangs, well apart
    both(lambda sx: toy_puts(a, [(sx(9), 16), (sx(10), 16), (sx(9), 17)], "p_white", 0))
    toy_puts(a, [(19, 20), (20, 20), (19, 21), (20, 21)], "p_white", 0)                         # scut

def plush_hugger(a):
    """A head-hugger: a lumpy tan body, two long hooked front legs, two short back ones, no eyes."""
    both(lambda sx: toy_line(a, [(sx(7), 12), (sx(2), 7), (sx(1), 4)], "p_hug", 2, 2))          # back legs
    E(a, [5, 4, 19, 17], "p_hug")
    E(a, [8, 2, 16, 9], "p_hug", 0)
    stitches(a, [(12, y) for y in range(3, 11)], "p_hug", 3)
    for x, y in ((8, 8), (15, 7), (16, 12), (9, 5)):
        a.put(x, y, "p_hug", 2)
    E(a, [8, 12, 16, 19], "p_red", 2)                                                       # the mouth underneath
    E(a, [10, 13, 14, 18], "ink", 1)
    toy_puts(a, [(10, 13), (14, 13), (10, 18), (14, 18)], "cream", 0)
    both(lambda sx: sewn_on(a, a.mask("poly", [(sx(7), 13), (sx(3), 15), (sx(2), 20), (sx(5), 24), (sx(5), 19), (sx(9), 17)]), "p_hug", 1))
    both(lambda sx: toy_puts(a, [(sx(5), 24), (sx(6), 24)], "cream", 1))


def plush_shyghost(a):
    """A shy round ghost hiding its eyes behind two stubby hands."""
    P(a, [(16, 16), (24, 14), (21, 19), (17, 21)], "p_white", 1)                            # tail wisp
    E(a, [3, 1, 20, 21], "p_white")
    R(a, [9, 16, 14, 18], "ink", 1)                                                         # sheepish mouth
    toy_puts(a, [(9, 18), (14, 18)], "p_white", 1)
    toy_puts(a, [(11, 18), (12, 18)], "pink", 1)
    rows = [".....##...",                                                                   # a mitten hand raised from the side,
            "..##.#o##.",                                                                   # fingers up, its arm sticking out
            "..#o##o#o#",                                                                   # past the body
            "..#o##o#o#",
            "..#ooooooo#",
            "..#oooooo#",
            ".#oooooo#",
            "#ooooo##",
            "#oooo#",
            "#ooo#",
            ".###"]
    for mirrored in (False, True):
        for dy, row in enumerate(rows):
            for dx, c in enumerate(row):
                if c != ".":
                    x = dx
                    a.put(23 - x if mirrored else x, 5 + dy, "p_white", 3 if c == "#" else 1)
    both_brow = [(6, 3), (7, 3), (8, 4)]
    toy_puts(a, both_brow + [(23 - x, y) for x, y in both_brow], "p_white", 3)
    both(lambda sx: toy_puts(a, [(sx(5), 17), (sx(6), 17)], "pink", 0))


def plush_cactus(a):
    """A startled little cactus, mid-run: bent arms, one leg up, a face of three holes."""
    toy_line(a, [(10, 16), (7, 19), (4, 19)], "p_cactus", 1, 3)                                 # legs
    toy_line(a, [(14, 16), (16, 20), (15, 24)], "p_cactus", 1, 3)
    toy_line(a, [(9, 12), (5, 12), (4, 6)], "p_cactus", 1, 3)                                   # arms: one up, one down
    toy_line(a, [(15, 12), (19, 12), (20, 17)], "p_cactus", 1, 3)
    R(a, [8, 3, 16, 17], "p_cactus")
    E(a, [8, 1, 16, 7], "p_cactus", 0)
    for x, y in ((10, 0), (12, 0), (14, 0), (13, 1), (11, 1)):
        a.put(x, y, "p_yellow", 1)
    both(lambda sx: E(a, side(sx, 9, 6, 11, 9), "ink", 1))
    E(a, [11, 11, 13, 14], "ink", 1)
    toy_puts(a, [(9, 15), (15, 4), (6, 11), (18, 12), (14, 16), (9, 4), (16, 20)], "p_yellow", 0)
    stitches(a, [(15, y) for y in range(8, 16)], "p_cactus", 3)


def plush_lootimp(a):
    """A little green sneak with long ears, hugging a sack of coins bigger than itself."""
    E(a, [9, 6, 24, 21], "p_sack")                                                          # the sack on its back
    P(a, [(17, 7), (19, 2), (22, 3), (21, 8)], "p_sack", 1)
    toy_line(a, [(17, 6), (22, 7)], "p_red", 1)
    stitches(a, [(x, 14) for x in range(15, 23)], "p_sack", 3)
    toy_puts(a, [(19, 1), (20, 1), (21, 2), (23, 22), (22, 23), (23, 23)], "gold", 0)
    E(a, [5, 14, 13, 21], "p_wood", 1)                                                      # tunic
    toy_line(a, [(5, 18), (13, 18)], "gold", 1)
    toy_line(a, [(7, 20), (6, 23)], "p_gob", 1, 2), toy_line(a, [(11, 20), (12, 23)], "p_gob", 1, 2)
    R(a, [3, 23, 7, 24], "p_fur", 1), R(a, [11, 23, 15, 24], "p_fur", 1)
    P(a, [(5, 8), (0, 4), (2, 11), (5, 12)], "p_gob", 1), P(a, [(13, 8), (18, 4), (16, 11), (13, 12)], "p_gob", 1)
    sewn_on(a, a.mask("ellipse", [4, 5, 14, 15]), "p_gob")
    R(a, [6, 8, 7, 9], "p_yellow", 0), R(a, [11, 8, 12, 9], "p_yellow", 0)
    toy_puts(a, [(7, 9), (11, 9)], "ink")
    toy_puts(a, [(9, 10), (9, 11), (8, 11)], "p_gob", 2)
    toy_puts(a, [(x, 13) for x in range(7, 12)], "ink")
    a.put(8, 13, "p_white", 0)
    toy_line(a, [(12, 15), (15, 12)], "p_gob", 1, 2)                                            # the arm over its shoulder


def plush_fluffball(a):
    """A brown fluffball with big eyes and little green claws."""
    both(lambda sx: toy_line(a, [(sx(5), 15), (sx(2), 18)], "p_claw", 1, 3))
    both(lambda sx: toy_puts(a, [(sx(1), 20), (sx(3), 21), (sx(0), 18)], "cream", 1))
    E(a, [4, 4, 20, 21], "p_fur")
    for x, y in ((12, 2), (8, 3), (16, 3), (5, 6), (19, 6), (3, 10), (21, 10), (3, 15), (21, 15), (5, 19), (19, 19), (9, 22), (15, 22), (12, 22)):
        E(a, [x - 2, y - 1, x + 2, y + 2], "p_fur", 1)                                      # tufts round the edge
    both(lambda sx: E(a, side(sx, 6, 7, 10, 13), "p_white", 0))
    both(lambda sx: E(a, side(sx, 7, 9, 10, 13), "violet", 2))
    both(lambda sx: toy_puts(a, [(sx(8), 10), (sx(8), 11), (sx(9), 11)], "ink"))
    both(lambda sx: a.put(sx(8), 9, "p_white", 0))
    toy_puts(a, [(11, 15), (12, 16), (13, 15)], "ink")
    both(lambda sx: E(a, side(sx, 5, 21, 10, 24), "p_claw", 1))
    both(lambda sx: toy_puts(a, [(sx(5), 24), (sx(7), 24)], "cream", 1))
    for x, y in ((8, 5), (15, 6), (10, 18), (15, 18), (6, 16), (18, 13)):
        toy_puts(a, [(x, y), (x + 1, y + 1)], "p_fur", 2)


def plush_gull(a):
    """A seagull with folded-down grey wings and a big stolen fry sticking out of its beak."""
    both(lambda sx: P(a, [(sx(8), 13), (sx(4), 15), (sx(2), 20), (sx(3), 21), (sx(8), 19)], "p_grey", 1))
    both(lambda sx: toy_puts(a, [(sx(2), 20), (sx(3), 20), (sx(3), 21)], "black", 1))
    both(lambda sx: stitches(a, [(sx(x), 17) for x in range(3, 8)], "p_grey", 3))
    E(a, [7, 11, 17, 21], "p_white")
    sewn_on(a, a.mask("ellipse", [7, 2, 17, 13]), "p_white")
    both(lambda sx: toy_puts(a, [(sx(9), 6), (sx(9), 7)], "ink"))
    both(lambda sx: toy_puts(a, [(sx(8), 4), (sx(9), 5), (sx(10), 5)], "p_grey", 3))             # a shifty brow
    P(a, [(10, 8), (14, 8), (12, 13)], "p_fin", 1)                                           # beak, orange so the fry stands out
    f = Art(a.w, a.h)                                                                        # the fry: a thick square-cut stick
    f.fill(f.mask("poly", [(0, 9), (1, 8), (15, 11), (15, 12), (14, 13), (0, 10)]), "p_fry", 1)
    for x, y in ((2, 9), (3, 9), (4, 9), (5, 10), (6, 10), (7, 10), (8, 10), (9, 11), (10, 11), (11, 11), (12, 11)):
        f.put(x, y, "p_fry", 0)
    toy_puts(f, [(0, 9), (0, 10), (1, 8), (1, 9), (1, 10)], "p_fry", 2)                          # its crisp end
    for y in range(a.h):                                                                     # a dark edge where it lies on the toy
        for x in range(a.w):
            if not f.mat[y, x] and a.mat[y, x] and any(0 <= x + dx < a.w and 0 <= y + dy < a.h and f.mat[y + dy, x + dx]
                                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                a.put(x, y, "p_fry", 3)
    toy_paste(a, f)
    both(lambda sx: toy_line(a, [(sx(10), 21), (sx(10), 23)], "p_fin", 1))
    both(lambda sx: toy_puts(a, [(sx(x), 24) for x in (8, 9, 10, 11)], "p_fin", 1))
    stitches(a, [(12, y) for y in range(15, 20)], "p_white", 3)


def plush_moogle(a):
    """A round white helper: a red bobble on a stalk, small purple bat wings, eyes squeezed shut."""
    toy_line(a, [(12, 8), (13, 5), (16, 4)], "black", 2)
    E(a, [15, 0, 21, 6], "p_red")
    a.put(17, 1, "p_white", 0)
    both(lambda sx: P(a, [(sx(7), 15), (sx(1), 10), (sx(0), 15), (sx(2), 15), (sx(2), 18), (sx(4), 17), (sx(5), 20), (sx(8), 18)], "p_wing", 1))
    E(a, [8, 16, 16, 23], "p_white")
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 7, 21, 11, 24)), "p_white", 1))
    both(lambda sx: P(a, [(sx(5), 11), (sx(5), 5), (sx(10), 8)], "p_white", 1))             # ears
    both(lambda sx: toy_puts(a, [(sx(6), 8), (sx(6), 9), (sx(7), 9)], "pink", 1))
    sewn_on(a, a.mask("ellipse", [4, 7, 20, 18]), "p_white")
    both(lambda sx: toy_puts(a, [(sx(6), 12), (sx(7), 11), (sx(8), 11), (sx(9), 12)], "ink"))
    E(a, [10, 12, 14, 15], "pink", 1)
    a.put(11, 13, "pink", 0)
    toy_puts(a, [(11, 17), (12, 16), (13, 17)], "p_white", 3)
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 7, 17, 10, 20)), "p_white", 0))   # paws


def plush_bigbird(a):
    """A chibi riding-bird chick, sitting and chirping: a big round head, shiny blue eyes, an open beak, rosy cheeks."""
    both(lambda sx: P(a, [(sx(8), 16), (sx(3), 17), (sx(5), 18), (sx(4), 20), (sx(9), 21)], "p_yellow", 1))   # tiny wings
    E(a, [7, 14, 17, 23], "p_yellow", 1)                                                     # a small round body
    E(a, [9, 17, 15, 22], "p_yellow", 0)                                                     # pale tummy
    head = a.mask("ellipse", [3, 3, 21, 17])
    sewn_on(a, head, "p_yellow", 1)
    for x in range(a.w):                                                                     # lit from above, a line under the chin
        ys = [y for y in range(a.h) if head[y, x]]
        if not ys:
            continue
        for y in ys[:3]:
            a.put(x, y, "p_yellow", 0)
        if ys[-1] >= 13:
            a.put(x, ys[-1], "p_yellow", 3)
    sewn_on(a, a.mask("poly", [(10, 4), (10, 1), (12, 2), (13, 0), (15, 0), (14, 2), (17, 1), (15, 4)]), "p_yellow", 0)   # one tuft
    for x0 in (6, 15):                                                                       # tall shiny eyes
        for dy, row in enumerate([".kk.", "kwwk", "kwkk", "bkkb", "bbwb", ".bb."]):
            for dx, c in enumerate(row):
                if c != ".":
                    a.put(x0 + dx, 7 + dy, *{"k": ("ink", 1), "w": ("p_white", 0), "b": ("blue", 1)}[c])
    P(a, [(10, 12), (12, 10), (14, 12)], "p_fin", 1)                                         # the open beak
    R(a, [10, 13, 14, 14], "p_red", 2)
    toy_puts(a, [(11, 14), (12, 14), (13, 14)], "pink", 1)
    toy_puts(a, [(11, 15), (12, 15), (13, 15)], "p_fin", 2)
    both(lambda sx: toy_puts(a, [(sx(x), 13) for x in (5, 6, 7)], "pink", 0))                    # rosy cheeks
    for x0 in (5, 15):                                                                       # orange feet out in front, cream toes
        sewn_on(a, a.mask("ellipse", [x0, 20, x0 + 4, 24]), "p_fin", 1)
        toy_puts(a, [(x0 + 1, 21), (x0 + 3, 21), (x0 + 1, 22), (x0 + 3, 22)], "cream", 0)


def round_part(a, curves, mat, tone=None, seam=True, **kw):
    """A round, stuffed part (see lily_round.py) sewn on with a dark seam where it lies on something."""
    import lily_round
    t = lily_round.tones(curves, *a.mat.shape, **kw)
    m = np.pad(t >= 0, 1)
    ring = (m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]) & (t < 0)
    for y, x in zip(*ring.nonzero()):
        if seam and a.mat[y, x]:
            a.put(x, y, mat, 3)
    for y, x in zip(*(t >= 0).nonzero()):
        a.put(x, y, mat, int(t[y, x]) if tone is None else tone)


def port(a, x, y, r, seat, glow="p_yellow", metal="diverbrass"):
    """A lit window in a dark seat."""
    round_part(a, [[(x, y, seat)]], metal, 3, seam=False)
    round_part(a, [[(x, y, r)]], glow, seam=False, hi=0.35, lo=-0.5)


def plush_diver(a):
    """The big one: a wooden-brown dome full of round lit windows with a cage of bars over it, a drill for a hand and one great fist."""
    round_part(a, [[(8, 22, 2.1), (6.4, 22.6, 1.7)], [(16, 22, 2.1), (17.6, 22.6, 1.7)]], "leadboot")
    round_part(a, [[(9, 18.4, 3.9), (15, 18.4, 3.9)]], "p_fur", hi=0.7)                                   # suit
    toy_line(a, [(8, 20), (17, 20)], "leadboot", 2)                                                       # belt
    toy_puts(a, [(12, 20), (13, 20)], "diverbrass", 0)
    stitches(a, [(12, y) for y in range(17, 20)], "p_sack", 0)
    round_part(a, [[(19, 17, 2), (21, 17.6, 2)]], "leadboot")                                             # an arm, and the fist
    round_part(a, [[(21.4, 19.4, 2.5)]], "p_hug")
    toy_puts(a, [(20, 20), (22, 20), (20, 21), (22, 21)], "p_hug", 3)
    round_part(a, [[(5.4, 16.8, 2)]], "leadboot")                                                         # the other, and the drill with its thread
    for y in range(16, 25):                                                                               # (row by row: every third is the thread)
        thread = (y - 16) % 3 == 0
        half, mid = 2.9 * (24.6 - y) / 8.6 + (0.9 if thread else 0), 4.4 - (y - 16) * 0.3
        for x in range(int(round(mid - half)), int(round(mid + half)) + 1):
            a.put(max(0, x), y, "p_grey", (0 if x < mid else 1) if thread else 1 if x < mid - 0.5 else 2 if x < mid + 1 else 3)
    for i in range(0, 181, 3):                                                                            # the cage stands off the dome
        t = np.radians(i)
        a.put(int(round(12 - 9.4 * np.cos(t))), int(round(9.6 - 9.3 * np.sin(t))), "p_grey", 1 if i < 100 else 2)
    round_part(a, [[(10, 8.8, 6.6), (14, 8.8, 6.6)]], "diverwood", hi=0.62)                           # dome
    toy_line(a, [(6, 15), (18, 15)], "p_grey", 1)                                                         # its rim
    toy_puts(a, [(8, 15), (12, 15), (16, 15)], "p_grey", 3)
    for x, y in ((9, 5), (15, 5), (6, 9), (12, 8), (18, 9), (9, 12), (15, 12)):
        for i in range(-2, 3):                                                                            # a steel ring, and light in it
            for k in range(-2, 3):
                if abs(i) + abs(k) < 4:
                    a.put(x + i, y + k, "p_grey", 3 if i + k > 0 else 2)
        for i in range(-1, 2):
            for k in range(-1, 2):
                a.put(x + i, y + k, "p_yellow", 0 if i + k < 0 else 2 if i + k == 2 else 1)
    toy_line(a, [(12, 0), (12, 6)], "p_grey", 1)                                                          # the bars: one down the middle, one across
    toy_line(a, [(12, 11), (12, 14)], "p_grey", 1)
    toy_puts(a, [(11, 0), (13, 0), (11, 1), (13, 1)], "p_grey", 0)


def plush_diver_welder(a):
    """The one that mends leaks: a riveted helmet with a single large window behind two bars, hoses down the front, a tank on its back."""
    round_part(a, [[(17, 11, 2.6), (20, 14, 2.6)], [(20, 9, 1.2), (21, 7.5, 1)]], "p_grey")
    round_part(a, [[(8, 21.6, 2.2), (6.5, 22, 1.8)], [(16, 21.6, 2.2), (17.5, 22, 1.8)]], "leadboot")
    round_part(a, [[(5, 16, 2.2), (3, 19, 2.2)], [(19, 16, 2.2), (21, 19, 2.2)]], "p_fur")
    round_part(a, [[(2.8, 20.6, 1.8)], [(21.2, 20.6, 1.8)]], "p_cactus", 2)                               # green gloves
    round_part(a, [[(9, 17.4, 4.4), (15, 17.4, 4.4)]], "p_fur", hi=0.7)
    for x in (8, 10, 14, 16):                                                                             # quilted
        stitches(a, [(x, y) for y in range(16, 22)], "p_fur", 3)
    toy_line(a, [(6, 19), (18, 19)], "leadboot", 2)
    toy_puts(a, [(11, 19), (12, 19), (13, 19)], "p_grey", 0)
    round_part(a, [[(6.5, 13.4, 1.6), (12, 14.4, 1.7), (17.5, 13.4, 1.6)]], "diverbrass", hi=0.2)
    round_part(a, [[(10.2, 7.2, 6.8), (13.8, 7.2, 6.8)]], "p_grey", hi=0.6)
    port(a, 12, 7, 3.25, 4.25, metal="leadboot")
    for y in (6, 9):
        toy_line(a, [(7, y), (17, y)], "diverbrass", 1)
        toy_puts(a, [(7, y), (17, y)], "diverbrass", 0)
    for x, end in ((8, 6), (16, 18)):                                                                     # hoses
        toy_line(a, [(x, 13), (x, 15), (end, 17)], "p_red", 2)
        toy_puts(a, [(x, 12), (x, 13)], "diverbrass", 0)
    toy_puts(a, [(12, 1), (12, 13), (6, 3), (18, 3)], "p_grey", 3)


def plush_diver_sister(a):
    """The tall thin one: a steel helmet with one red eye, a basket on her back tied with pink bows, a blue tank, a long needle."""
    for i in range(-80, 91, 4):                                                                           # the basket's hoops
        t = np.radians(i)
        a.put(int(round(15 + 7.4 * np.cos(t))), int(round(8 + 7.2 * np.sin(t))), "diverred", 1)
    toy_line(a, [(17, 4), (21, 4)], "diverred", 1)
    toy_line(a, [(17, 11), (22, 11)], "diverred", 1)
    round_part(a, [[(4.4, 6, 2.4), (5, 14, 2.4)]], "divertank")                                           # tank, bands and the wheel on top
    for y in (6, 11):
        toy_line(a, [(2, y), (7, y)], "p_grey", 2)
    toy_line(a, [(2, 2), (7, 2)], "p_red", 1)
    toy_puts(a, [(4, 3), (5, 3)], "p_grey", 2)
    for sx in (-1, 1):                                                                                    # long legs in straps and braces
        round_part(a, [[(12 + sx * 2, 18, 1.4), (12 + sx * 3.6, 21, 1.1), (12 + sx * 4, 23.4, 1.3)]], "p_white")
        round_part(a, [[(12 + sx * 4.4, 23.6, 1.3)]], "p_fur")
        toy_line(a, [(12 + sx * 2 - 1, 19), (12 + sx * 2 + 2 * (sx > 0) + (sx < 0), 19)], "p_fur", 2)
        toy_puts(a, [(12 + sx * 4 - 1, 22), (12 + sx * 4, 22), (12 + sx * 4 + 1, 22)], "p_fur", 2)
    round_part(a, [[(8.4, 14.4, 1.3), (7, 17, 1.2)]], "p_white")                                          # arms: white sleeves, a leather glove, the needle
    round_part(a, [[(6.6, 18.8, 1.5)]], "p_fur")
    round_part(a, [[(15.6, 14.4, 1.3), (17.4, 16.4, 1.2)]], "p_white")
    round_part(a, [[(18, 18, 1.6)]], "p_fur")
    toy_line(a, [(19, 19), (21, 24)], "p_grey", 0)
    toy_puts(a, [(19, 17), (20, 18)], "p_fish", 0)
    round_part(a, [[(12, 15, 2.6), (12, 17.6, 2)]], "p_fur", hi=0.7)                                      # corset
    for y in (15, 17):
        toy_line(a, [(10, y), (14, y)], "p_fur", 3)
        toy_puts(a, [(12, y)], "p_white", 1)
    round_part(a, [[(8.6, 12.2, 1.1), (12, 13, 1.2), (15.4, 12.2, 1.1)]], "diverbrass", hi=0.2)           # collar
    round_part(a, [[(17, 12, 1.7)]], "p_grey")                                                            # one shoulder plate
    round_part(a, [[(12, 6.6, 5.7)]], "leadboot", hi=0.55)                                                # helmet
    round_part(a, [[(15.6, 1.8, 1.4)]], "divertank", 0)                                                   # a lamp on it
    round_part(a, [[(11, 7, 3.3)]], "diverbrass", hi=0.3, lo=-0.3)
    round_part(a, [[(11, 7, 2.3)]], "p_red", seam=False, hi=0.4, lo=-0.5)
    toy_puts(a, [(11, 5), (11, 9), (9, 7), (13, 7)], "diverbrass", 3)
    toy_puts(a, [(10, 6)], "p_white", 0)
    for x, y in ((20, 2), (22, 8), (20, 13)):                                                             # the bows somebody tied
        toy_puts(a, [(x - 1, y - 1), (x + 1, y - 1), (x - 1, y), (x + 1, y)], "p_bow", 0)
        toy_puts(a, [(x, y), (x - 1, y + 1), (x + 1, y + 1)], "p_bow", 1)


PLUSH += [    # id, label, drawing
    ("plush_diver", "Big diver", plush_diver),
    ("plush_diver_welder", "Diver, welder", plush_diver_welder),
    ("plush_diver_sister", "Tall diver", plush_diver_sister),
    ("plush_imp", "One-eyed imp", plush_imp),
    ("plush_frogfish", "Frog-fish", plush_frogfish),
    ("plush_toothchest", "Biting chest", plush_toothchest),
    ("plush_cavebug", "Glow cave bug", plush_cavebug),
    ("plush_hen", "Cross hen", plush_hen),
    ("plush_fangbunny", "Fanged rabbit", plush_fangbunny),
    ("plush_hugger", "Head-hugger", plush_hugger),
    ("plush_shyghost", "Shy ghost", plush_shyghost),
    ("plush_cactus", "Startled cactus", plush_cactus),
    ("plush_lootimp", "Sack sneak", plush_lootimp),
    ("plush_fluffball", "Clawed fluffball", plush_fluffball),
    ("plush_gull", "Gull with a fry", plush_gull),
    ("plush_moogle", "Bobble helper", plush_moogle),
    ("plush_bigbird", "Big yellow chick", plush_bigbird),
]


# ---- treasure (21 x 21) --------------------------------------------------------------------------------------------------------
def coin(a, cx=10, cy=10, r=7):
    E(a, [cx - r, cy - r, cx + r, cy + r], "gold", 1)
    for i in range(80):                                                 # lit rim above, shaded rim below
        t = i / 80 * 2 * math.pi
        x, y = int(round(cx + r * math.cos(t))), int(round(cy + r * math.sin(t)))
        a.put(x, y, "gold", 0 if y < cy - 1 else 2)
        a.put(int(round(cx + (r - 2) * math.cos(t))), int(round(cy + (r - 2) * math.sin(t))), "gold", 2 if y < cy else 0)
    for x, y in ((-2, -2), (0, -3), (2, -2), (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0),
                 (-2, 2), (-1, 2), (0, 2), (1, 2), (2, 2)):
        a.put(cx + x, cy + y, "gold", 0)                                # a little crown
    a.put(cx - 4, cy - 4, "white", 0), a.put(cx - 5, cy - 3, "white", 0)


def coin_pile(a):
    for cx, y in ((6, 17), (14, 17), (10, 14), (5, 12), (15, 12), (10, 9)):
        E(a, [cx - 4, y - 1, cx + 4, y + 2], "gold", 2)
        E(a, [cx - 4, y - 2, cx + 4, y + 1], "gold", 1)
        for x in range(cx - 2, cx + 2):
            a.put(x, y - 2, "gold", 0)
    a.put(8, 7, "white", 0)


def ring(a):
    E(a, [4, 8, 16, 20], "gold")
    E(a, [7, 11, 13, 17], "gold", 3)
    m = a.mask("ellipse", [8, 12, 12, 16])
    a.mat[m] = ""
    P(a, [(10, 1), (14, 5), (10, 9), (6, 5)], "ruby", 1)
    P(a, [(10, 1), (14, 5), (10, 5)], "ruby", 0)
    P(a, [(10, 5), (14, 5), (10, 9)], "ruby", 2)
    a.put(9, 3, "white", 0)


def goblet(a):
    P(a, [(4, 2), (16, 2), (14, 10), (11, 12), (9, 12), (6, 10)], "gold")
    E(a, [4, 1, 16, 4], "gold", 2)
    E(a, [6, 2, 14, 3], "red", 2)
    R(a, [9, 12, 11, 16], "gold", 1)
    E(a, [5, 16, 15, 19], "gold")
    a.put(10, 14, "gold", 0), a.put(9, 13, "gold", 2), a.put(11, 15, "gold", 2)
    P(a, [(10, 6), (12, 8), (10, 10), (8, 8)], "sapphire", 1)
    a.put(9, 7, "sapphire", 0), a.put(6, 5, "white", 0), a.put(6, 6, "gold", 0)


def crown(a):
    P(a, [(2, 16), (2, 6), (6, 11), (10, 3), (14, 11), (18, 6), (18, 16)], "gold")
    R(a, [2, 14, 18, 17], "gold", 1)
    for x in range(2, 19):
        a.put(x, 14, "gold", 0), a.put(x, 17, "gold", 2)
    for x, y in ((2, 5), (10, 2), (18, 5)):
        a.put(x, y, "gold", 0), a.put(x, y - 1, "white", 0)
    P(a, [(10, 7), (12, 10), (10, 12), (8, 10)], "ruby", 1)
    a.put(9, 9, "ruby", 0)
    for x, mat in ((5, "sapphire"), (15, "emerald")):
        a.put(x, 15, mat, 0), a.put(x + 1, 15, mat, 1), a.put(x, 16, mat, 1), a.put(x + 1, 16, mat, 2)
    a.put(10, 15, "white", 0), a.put(10, 16, "gold", 0)


IDOL = [    # H highlight, G gold, S shade, L dark line, E / e emerald eye, R / r ruby, W glint
    ".........................",
    "..............HH.........",
    "............HHGS.........",
    ".........HHHGS..HH.......",
    ".......HHHHGGHHGS........",
    "......HGLLGGGGGS.........",
    "..HHHHHEeGGGGGGSS........",
    ".HWGGGGGGGGGLGGS.........",
    ".GLGGGGGGGGGGGSSS........",
    "..LLLLLLLGGGGGS..........",
    "...SSSSSSSGGGS...........",
    ".........HGGGGS..........",
    "........HGGGGGGS.........",
    "......HHGLGGGGGGS........",
    ".....HGGLHGGGGGGGS.....H.",
    ".....SrRLGGGLLGGGS....HG.",
    "......SSLGGLHGGLGGS...HG.",
    "........GGLHGGGLGGS..HGS.",
    ".......HGSLGGGGGLGGHHGGS.",
    "....HHHGGSLHHHGGLGGGGGS..",
    "....SSSSSSLSSSSSLSSSSS...",
    "...LLLLLLLLLLLLLLLLLLL...",
    "..HHHHHHHHHHHHHHHHHHHHH..",
    "..SSSSSSSSSSSSSSSSSSSSS..",
    ".........................",
]


def idol(a):
    """A golden kobold sitting side-on: snout, swept-back horns, a ruby in its hands, its tail curled up behind."""
    key = {"H": ("gold", 0), "G": ("gold", 1), "S": ("gold", 2), "L": ("gold", 3),
           "E": ("emerald", 0), "e": ("emerald", 2), "R": ("ruby", 0), "r": ("ruby", 1), "W": ("white", 0)}
    for y, row in enumerate(IDOL):
        for x, c in enumerate(row):
            if c in key:
                a.put(x, y, *key[c])


idol.size = 25


def _die(a, pts, shade, edges, marks):
    """One polyhedral die, green swirled with purple like the ones in the shops: its outline, the part in purple shade, the
    facet edges (dark lines) and the numbers as white specks."""
    P(a, pts, "dgreen")
    P(a, shade, "dpurple", 2)
    for x0, y0, x1, y1 in edges:
        a.fill(a.mask("line", [(x0, y0), (x1, y1)], 1), "dgreen", 3)
    for x, y in marks:
        a.put(x, y, "white", 0)


def die_d4(a):
    _die(a, [(10, 2), (19, 17), (1, 17)], [(10, 2), (19, 17), (10, 17)], [(10, 2, 10, 17)], [(7, 12), (7, 13), (13, 12), (13, 13), (13, 14)])


def die_d6(a):
    _die(a, [(3, 7), (7, 3), (17, 3), (17, 13), (13, 17), (3, 17)], [(13, 7), (17, 3), (17, 13), (13, 17)],
         [(3, 7, 13, 7), (13, 7, 13, 17), (13, 7, 17, 3)], [(5, 9), (11, 9), (8, 12), (5, 15), (11, 15), (10, 5), (14, 5)])


def die_d8(a):
    _die(a, [(10, 1), (18, 10), (10, 19), (2, 10)], [(18, 10), (10, 19), (10, 10)], [(2, 10, 18, 10), (10, 1, 10, 19)], [(7, 6), (7, 7), (13, 13), (13, 14), (11, 15)])


def die_d10(a, marks=((10, 13), (10, 14), (9, 6), (11, 6))):
    _die(a, [(10, 1), (17, 7), (16, 15), (10, 19), (4, 15), (3, 7)], [(17, 7), (16, 15), (10, 19), (10, 10)],
         [(3, 7, 10, 10), (17, 7, 10, 10), (10, 10, 10, 19), (10, 1, 10, 10)], marks)


def die_d12(a):
    _die(a, [(10, 1), (18, 7), (15, 17), (5, 17), (2, 7)], [(18, 7), (15, 17), (10, 17), (14, 9)],
         [(10, 6, 14, 9), (14, 9, 12, 13), (12, 13, 8, 13), (8, 13, 6, 9), (6, 9, 10, 6), (10, 6, 10, 1), (14, 9, 18, 7), (12, 13, 15, 17), (8, 13, 5, 17), (6, 9, 2, 7)],
         [(10, 9), (9, 10), (11, 10), (10, 11)])


def die_d20(a):
    _die(a, [(10, 1), (18, 5), (18, 15), (10, 19), (2, 15), (2, 5)], [(18, 5), (18, 15), (10, 19), (14, 13)],
         [(10, 6, 14, 13), (14, 13, 6, 13), (6, 13, 10, 6), (10, 6, 10, 1), (14, 13, 18, 15), (6, 13, 2, 15), (10, 6, 18, 5), (10, 6, 2, 5), (14, 13, 10, 19), (6, 13, 10, 19)],
         [(9, 9), (10, 9), (10, 10), (10, 11), (11, 11)])


def die_d100(a):
    die_d10(a, marks=((8, 8), (9, 8), (8, 9), (9, 9), (11, 8), (12, 8), (11, 9), (12, 9)))


DICE = [    # id, label, drawing (all 21 x 21)
    ("die_d4", "d4", die_d4),
    ("die_d6", "d6", die_d6),
    ("die_d8", "d8", die_d8),
    ("die_d10", "d10", die_d10),
    ("die_d12", "d12", die_d12),
    ("die_d20", "d20", die_d20),
    ("die_d100", "d100", die_d100),
]


TREASURE = [
    ("gold_coin", "Ancient coin", lambda a: coin(a)),
    ("coin_pile", "Heap of ancient coins", coin_pile),
    ("gold_ring", "Ruby ring", ring),
    ("goblet", "Golden goblet", goblet),
    ("crown", "Crown", crown),
    ("idol", "Golden idol", idol),
]


# ---- more junk (21 x 21) -------------------------------------------------------------------------------------------------------
def fish_bone(a):
    a.fill(a.mask("line", [(5, 10), (15, 10)], 1), "bone", 1)
    for x in (7, 9, 11, 13):
        a.fill(a.mask("line", [(x, 6 + (x - 7) // 3), (x, 14 - (x - 7) // 3)], 1), "bone", 1)
        a.put(x, 10, "bone", 0)
    P(a, [(15, 10), (19, 6), (18, 10), (19, 14)], "bone", 1)             # tail
    E(a, [1, 7, 6, 13], "bone")
    a.put(3, 9, "ink", 1)


def bottle(a):
    R(a, [7, 9, 13, 19], "glass", 1)
    for y in range(9, 20):
        a.put(7, y, "glass", 0), a.put(13, y, "glass", 2)
    P(a, [(7, 9), (9, 6), (11, 6), (13, 9)], "glass", 1)
    P(a, [(9, 6), (9, 3), (10, 1), (11, 4), (11, 6)], "glass", 0)        # the broken neck
    a.put(12, 2, "glass", 1)
    R(a, [8, 12, 12, 16], "cream", 1)                                    # what is left of the label
    a.put(9, 13, "cream", 3), a.put(10, 13, "cream", 3), a.put(9, 15, "cream", 3)
    a.put(16, 18, "glass", 0), a.put(17, 19, "glass", 1), a.put(4, 19, "glass", 1)      # shards


def sock(a):
    R(a, [6, 2, 12, 12], "cream", 1)
    P(a, [(6, 11), (12, 11), (17, 14), (18, 17), (15, 19), (6, 18)], "cream", 1)
    for x in range(6, 13):
        a.put(x, 2, "red", 1), a.put(x, 4, "red", 1), a.put(x, 3, "cream", 0)
    for y in range(5, 18):
        a.put(6, y, "cream", 0)
    E(a, [14, 15, 17, 18], "pink", 1)                                    # the hole, a toe's worth
    a.put(8, 16, "cream", 2), a.put(9, 17, "cream", 2), a.put(11, 8, "cream", 2)


def apple_core(a):
    P(a, [(6, 4), (14, 4), (12, 8), (12, 13), (14, 17), (6, 17), (8, 13), (8, 8)], "apple")
    P(a, [(5, 3), (15, 3), (14, 5), (6, 5)], "red", 1)
    P(a, [(6, 16), (14, 16), (15, 18), (5, 18)], "red", 2)
    a.fill(a.mask("line", [(10, 3), (11, 0)], 1), "brown", 1)
    a.put(10, 10, "brown", 2), a.put(10, 12, "brown", 2)


def fork(a):
    a.fill(a.mask("line", [(10, 20), (10, 11), (12, 8)], 2), "tin", 1)
    for x, y1 in ((9, 1), (11, 2), (13, 1), (15, 3)):
        a.fill(a.mask("line", [(x, 8), (x + (1 if x > 12 else 0), y1)], 1), "tin", 0)
    R(a, [9, 7, 15, 8], "tin", 1)
    a.put(10, 15, "rust", 1), a.put(11, 17, "rust", 1), a.put(10, 18, "rust", 2)


def gear(a):
    for k in range(8):
        t = k / 8 * 2 * math.pi
        cx, cy = 10 + 7.5 * math.cos(t), 10 + 7.5 * math.sin(t)
        E(a, [int(round(cx - 1.5)), int(round(cy - 1.5)), int(round(cx + 1.5)), int(round(cy + 1.5))], "rust", 1)
    E(a, [3, 3, 17, 17], "rust")
    E(a, [7, 7, 13, 13], "rust", 3)
    m = a.mask("ellipse", [8, 8, 12, 12])
    a.mat[m] = ""
    a.put(5, 6, "tin", 1), a.put(14, 5, "rust", 0), a.put(6, 14, "rust", 2), a.put(15, 13, "tin", 2)


JUNK2 = [
    ("fish_bone", "Fish bone", fish_bone),
    ("bottle", "Broken bottle", bottle),
    ("sock", "Old sock", sock),
    ("apple_core", "Apple core", apple_core),
    ("fork", "Bent fork", fork),
    ("gear", "Rusty cog", gear),
]


# ---- keepsakes after a well-loved adventure game (21 x 21, original pixel art, nothing traced): three stones, six medallions
# and the things found in its dungeons. Names in the game stay neutral; see Docs/References - Finds.md -------------
def mirror_pts(pts):
    return [(20 - x, y) for x, y in pts]


def shade_gem(a, cx, cy, r, mat, hl=True):
    E(a, [cx - r, cy - r, cx + r, cy + r], mat)
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if 0 <= x < 21 and 0 <= y < 21 and a.mat[y, x] == mat:
                d = (x - cx) + (y - cy)
                a.tone[y, x] = 0 if d < -r * 0.9 else (2 if d > r * 0.3 else 1)
    if hl:
        hx, hy = int(round(cx - r * 0.45)), int(round(cy - r * 0.45))
        a.put(hx, hy, "white", 0), a.put(hx + 1, hy, "white", 0), a.put(hx, hy + 1, "white", 0)

def arc(a, cx, cy, r, a0, a1, mat, width=1, tone=None):
    """Pixels on a circle from angle a0 to a1 (degrees, y down)."""
    n = int(abs(a1 - a0) * 2)
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / max(n, 1))
        for w in range(width):
            x, y = int(round(cx + (r + w) * math.cos(t))), int(round(cy + (r + w) * math.sin(t)))
            tn = tone if tone is not None else (0 if (x - cx) + (y - cy) < -r * 0.5 else (2 if (x - cx) + (y - cy) > r * 0.5 else 1))
            a.put(x, y, mat, tn)


def stone_forest(a):
    """A round emerald in a gold band that runs round its left, bottom and right, hooks over the top right and trails off in a tail."""
    shade_gem(a, 9, 8, 7, "emerald")
    arc(a, 9, 8, 7.6, 80, 250, "gold", 2)                                     # left and bottom, thick
    arc(a, 9, 8, 7.6, -60, 80, "gold", 2)                                     # up the right side
    arc(a, 9, 8, 7.6, 250, 300, "gold", 1)                                    # a thin lip along the top
    for p in ((15, 3), (14, 2), (13, 2), (12, 3), (12, 4), (13, 5), (14, 5)):  # the hook curling over the gem
        a.put(p[0], p[1], "gold", 0 if p[1] < 4 else 1)
    a.put(15, 4, "gold", 1), a.put(15, 5, "gold", 2)
    P(a, [(8, 14), (3, 15), (0, 20), (6, 18), (12, 16)], "gold", 1)           # the tail
    P(a, [(8, 14), (3, 15), (1, 18)], "gold", 0)
    P(a, [(3, 18), (0, 20), (6, 18), (12, 16), (8, 17)], "gold", 2)
    a.put(5, 16, "gold", 0)


def stone_fire(a):
    """A pentagon ruby, the lower part of it held in a V-shaped gold cradle whose wings flare up at the sides."""
    P(a, [(0, 3), (4, 8), (7, 10), (13, 10), (16, 8), (20, 3), (16, 15), (10, 20), (4, 15)], "gold", 1)
    P(a, [(0, 3), (4, 8), (7, 10), (7, 12), (3, 11)], "gold", 0)
    P(a, [(20, 3), (16, 8), (13, 10), (13, 12), (17, 11)], "gold", 2)
    pent = [(10, 0), (15, 3), (14, 12), (6, 12), (5, 3)]
    P(a, pent, "ruby", 1)
    P(a, [(10, 0), (15, 3), (10, 5), (5, 3)], "ruby", 0)
    P(a, [(10, 5), (15, 3), (14, 12), (10, 12)], "ruby", 2)
    P(a, [(10, 5), (5, 3), (6, 12), (10, 12)], "ruby", 1)
    P(a, [(4, 11), (10, 14), (16, 11), (15, 15), (10, 19), (5, 15)], "gold", 1)  # the cradle's front
    P(a, [(4, 11), (10, 14), (10, 19), (5, 15)], "gold", 0)
    P(a, [(16, 11), (10, 14), (10, 19), (15, 15)], "gold", 2)
    a.put(10, 14, "gold", 0)
    a.put(7, 3, "white", 0), a.put(8, 2, "white", 0), a.put(7, 4, "white", 0)


def stone_water(a):
    """Three round sapphires in gold rings, with a gold hub and a spike between each pair."""
    gems = ((10, 5), (5, 14.5), (15, 14.5))
    for cx, cy in gems:
        E(a, [cx - 5, cy - 5, cx + 5, cy + 5], "gold")
    P(a, [(10, 10), (0, 4), (6, 11)], "gold", 0)
    P(a, [(10, 10), (20, 4), (14, 11)], "gold", 2)
    P(a, [(7, 13), (13, 13), (10, 20)], "gold", 1)
    for cx, cy in gems:
        shade_gem(a, cx, cy, 3.6, "sapphire")
    P(a, [(10, 8), (13, 12), (7, 12)], "gold", 1)
    P(a, [(10, 8), (11, 10), (9, 10)], "gold", 0)


def disc(a, face, r=8):
    """A round medal: gold rim lit from above, a dark seam, then the face."""
    E(a, [10 - r, 10 - r, 10 + r, 10 + r], "gold", 1)
    for i in range(96):
        t = i / 96 * 2 * math.pi
        x, y = int(round(10 + r * math.cos(t))), int(round(10 + r * math.sin(t)))
        a.put(x, y, "gold", 0 if y < 9 else 2)
        a.put(int(round(10 + (r - 2) * math.cos(t))), int(round(10 + (r - 2) * math.sin(t))), "gold", 2 if y < 10 else 0)
    E(a, [10 - r + 3, 10 - r + 3, 10 + r - 3, 10 + r - 3], face)


def medal_forest(a):
    disc(a, "emerald")
    P(a, [(10, 6), (14, 10), (10, 14), (6, 10)], "cream")
    for y in range(7, 14):
        a.put(10, y, "emerald", 2)
    a.put(10, 14, "emerald", 1), a.put(10, 15, "emerald", 1)


def medal_fire(a):
    disc(a, "ruby")
    P(a, [(10, 5), (13, 8), (14, 11), (12, 14), (8, 14), (6, 11), (7, 8), (9, 9)], "orange")
    P(a, [(10, 9), (12, 11), (11, 13), (9, 13), (8, 11)], "citrine")


def medal_water(a):
    disc(a, "sapphire")
    P(a, [(10, 5), (13, 10), (13, 12), (11, 14), (9, 14), (7, 12), (7, 10)], "ice")
    a.put(9, 11, "white", 0), a.put(9, 12, "white", 0)


def medal_spirit(a):
    disc(a, "orange")
    E(a, [6, 6, 14, 14], "cream")
    E(a, [8, 8, 12, 12], "orange")
    R(a, [9, 9, 11, 11], "cream", 1)


def medal_shadow(a):
    disc(a, "violet")
    P(a, [(5, 10), (8, 7), (12, 7), (15, 10), (12, 13), (8, 13)], "cream")
    E(a, [8, 8, 12, 12], "black")
    R(a, [9, 9, 10, 11], "ink", 3)
    a.put(9, 9, "white", 0)


def medal_light(a):
    disc(a, "citrine")
    P(a, [(10, 4), (11, 9), (16, 10), (11, 11), (10, 16), (9, 11), (4, 10), (9, 9)], "white")
    a.put(10, 10, "citrine", 0)


def heart_polys(k=1.0, cx=10.0, cy=9.0):
    """A low-poly heart (outer shell, inner heart), scaled about (10, 9) and moved to (cx, cy)."""
    outer = [(10, 19), (1, 10), (1, 5), (4, 1), (8, 1), (10, 4), (12, 1), (16, 1), (19, 5), (19, 10)]
    inner = [(10, 15), (4, 9), (4, 6), (6, 4), (8, 4), (10, 6), (12, 4), (14, 4), (16, 6), (16, 9)]
    f = lambda pts: [(cx + (x - 10) * k, cy + (y - 9) * k) for x, y in pts]
    return f(outer), f(inner)


BIG_INNER = [(10, 16), (3, 9), (3, 6), (5, 3), (8, 3), (10, 5), (12, 3), (15, 3), (17, 6), (17, 9)]


def crystal_heart(a, inner=None):
    """A faceted crystal shell with a red heart in it (inner = the red heart's corners; default: the small one of the heart piece).
    Both masks are mirrored so everything is exactly centred."""
    outer, small = heart_polys()
    inn = inner or [(10 + (x - 10) * 0.55, 9.5 + (y - 9.5) * 0.55) for x, y in small]
    sym = lambda m: m & m[:, ::-1]
    mo, mi = sym(a.mask("poly", outer)), sym(a.mask("poly", inn))
    a.fill(mo, "ice", 1)
    for y, x in zip(*np.nonzero(mo & ~mi)):                      # the shell's facets: lit from the upper left
        d = (x - 10) + (y - 9)
        a.put(x, y, "ice", 0 if d < -4 else (2 if d > 4 else 1))
    for y, x in zip(*np.nonzero(mi)):                            # the red heart: left half lit, right half in shade, a pale ridge between
        a.put(x, y, "ruby", 1 if x < 10 else (0 if x == 10 else 2))
    a.put(4, 3, "white", 0), a.put(3, 4, "white", 0), a.put(5, 3, "white", 0)


def heart_container(a):
    crystal_heart(a, BIG_INNER)


def heart_piece(a):
    """The same crystal heart with only a small red heart in it: a quarter of the way to a container."""
    crystal_heart(a)


SPIDER_TOKEN = [    # the left half and the middle column, mirrored: h / g / s / d = gold from highlight to line, k = the hollows
    ".......hhhh",
    ".....hhhhhh",
    "...hhhddddd",
    "..hhddggggg",
    "..hdggggggg",
    ".hhdggggggg",
    ".hdggssssgg",
    ".hdgskkkksg",
    ".hdgskkkksg",
    ".hdgskkkksg",
    ".hdggskkshg",
    ".sgdgghhggg",
    "..sgdggggkg",
    "...sgdgggkk",
    "....sgdgggg",
    "....shdhdhd",
    "....sgdgdgd",
    ".....sddddd",
    "......sssss",
]


def spider_token(a):
    """A gold skull struck like a medal: a full raised rim with a dark groove inside it, deep sockets, a small nose and a row of teeth."""
    for y, row in enumerate(SPIDER_TOKEN):
        for x, c in enumerate(row):
            if c == ".":
                continue
            mat, tone = ("ink", 1) if c == "k" else ("gold", "hgsd".index(c))
            a.put(x, y, mat, tone)
            a.put(20 - x, y, mat, 2 if tone == 0 and x < 5 and y > 4 else tone)       # the lit left rim is in shade on the right


def boss_key(a):
    P(a, [(3, 6), (5, 0), (8, 3)], "gold", 1)                                        # the horns
    P(a, [(17, 6), (15, 0), (12, 3)], "gold", 1)
    E(a, [4, 2, 16, 10], "gold")
    P(a, [(10, 3), (13, 6), (10, 9), (7, 6)], "ruby", 1)
    a.put(9, 5, "ruby", 0), a.put(10, 4, "white", 0)
    R(a, [9, 10, 11, 19], "gold", 1)
    for y in range(11, 19):
        a.put(9, y, "gold", 0), a.put(11, y, "gold", 2)
    R(a, [8, 12, 12, 13], "bronze", 1)
    R(a, [11, 15, 14, 16], "gold", 1), R(a, [11, 18, 13, 19], "gold", 2)


def small_key(a):
    E(a, [6, 1, 14, 9], "tin")
    a.mat[a.mask("ellipse", [8, 3, 12, 7])] = ""
    R(a, [9, 9, 11, 18], "tin", 1)
    for y in range(10, 18):
        a.put(9, y, "tin", 0), a.put(11, y, "tin", 2)
    R(a, [11, 13, 13, 14], "tin", 1), R(a, [11, 16, 13, 17], "tin", 2)
    a.put(8, 3, "white", 0)


def compass(a):
    E(a, [8, 0, 12, 4], "bronze")
    a.mat[a.mask("ellipse", [9, 1, 11, 3])] = ""
    E(a, [2, 3, 18, 19], "bronze")
    E(a, [4, 5, 16, 17], "cream")
    for x, y in ((10, 6), (10, 16), (5, 11), (15, 11)):
        a.put(x, y, "ink", 1)
    P(a, [(9, 10), (14, 6), (11, 12)], "red", 1)
    P(a, [(9, 10), (6, 15), (11, 12)], "slate", 1)
    a.put(10, 11, "gold", 0)


def dungeon_map(a):
    R(a, [3, 4, 17, 16], "cream", 1)
    E(a, [1, 2, 19, 5], "shell")
    E(a, [1, 15, 19, 18], "shell")
    a.put(2, 3, "shell", 3), a.put(18, 16, "shell", 3)
    for x0, y0, x1, y1 in ((5, 7, 8, 10), (11, 6, 15, 9), (11, 11, 15, 14)):
        for x in range(x0, x1 + 1):
            a.put(x, y0, "brown", 1), a.put(x, y1, "brown", 1)
        for y in range(y0, y1 + 1):
            a.put(x0, y, "brown", 1), a.put(x1, y, "brown", 1)
    for x in (9, 10):
        a.put(x, 8, "brown", 2)
    for x, y in ((5, 12), (7, 12), (6, 13), (5, 14), (7, 14)):
        a.put(x, y, "red", 1)


QUEST = [    # id, label, drawing
    ("stone_forest", "Forest stone", stone_forest),
    ("stone_fire", "Ember stone", stone_fire),
    ("stone_water", "Tide stone", stone_water),
    ("medal_forest", "Leaf medallion", medal_forest),
    ("medal_fire", "Flame medallion", medal_fire),
    ("medal_water", "Drop medallion", medal_water),
    ("medal_spirit", "Sun-ring medallion", medal_spirit),
    ("medal_shadow", "Eye medallion", medal_shadow),
    ("medal_light", "Star medallion", medal_light),
    ("heart_container", "Heart container", heart_container),
    ("heart_piece", "Heart quarter", heart_piece),
    ("spider_token", "Spider token", spider_token),
    ("boss_key", "Horned key", boss_key),
    ("small_key", "Small key", small_key),
    ("compass", "Compass", compass),
    ("dungeon_map", "Dungeon map", dungeon_map),
]


# ---- collectibles of a bear-and-bird platformer (original pixel art, 21 x 21; origins in Docs/References - Finds.md) ----------
M.update({
    "honey": ("ffe08a", "f6a823", "c26a0e", "6a3406"),
    "sky": ("d6f4ff", "7cd0f2", "3f9ad0", "1c5688"),
    "bonegrey": ("d8dce6", "a4aab8", "6c7282", "30343e"),
})


def note_gold(a):
    """A double eighth note: two heads, two stems, one beam."""
    for x0, y0, y1 in ((6, 5, 15), (15, 3, 13)):
        R(a, [x0, y0, x0 + 1, y1], "gold", 1)
        for y in range(y0, y1 + 1):
            a.put(x0, y, "gold", 0), a.put(x0 + 1, y, "gold", 2)
    P(a, [(6, 3), (16, 0), (16, 4), (6, 8)], "gold", 1)
    for x in range(6, 17):
        a.put(x, 3 - round((x - 6) * 0.3), "gold", 0)
    E(a, [1, 12, 8, 18], "gold")
    E(a, [10, 10, 17, 16], "gold")
    a.put(3, 13, "white", 0), a.put(12, 11, "white", 0)


JIG = {    # after the user's reference picture; drawn on a 25 px canvas (the hollows need room to read as round bites). name: half = half the body's width, rk = knob radius, rh = hollow radius, edge = how far in from the body's edge a hollow's middle lies
    "A": dict(half=9, rk=3.3, rh=3.2, edge=2.2),
    "B": dict(half=9, rk=3.0, rh=3.0, edge=2.0),
    "C": dict(half=9, rk=3.5, rh=3.4, edge=2.4),
    "D": dict(half=8, rk=3.2, rh=3.0, edge=2.0),
}
JIG_CHOSEN = "A"


def puzzle_piece(a, variant=None):
    """A jigsaw piece after the classic shape: round knobs on narrow necks (top, left) and matching round bites with narrower mouths (right, bottom),
    all in the middle of their edges. 25 x 25 (puzzle_piece.size)."""
    v = JIG[variant or JIG_CHOSEN]
    half, rk, rh = v["half"], v["rk"], v["rh"]
    inset = half - v["edge"]
    sx = sy = 0
    kc, x0 = 3, 6                                                    # a knob's middle and the body's first column and row, from the piece's outer edge
    cx = x0 + half                                                   # the body's middle
    ox = oy = (a.w - (x0 + 2 * half + 1)) // 2
    solid = np.zeros((a.h, a.w), dtype=bool)
    for y in range(a.h):
        for x in range(a.w):
            X, Y = x - ox, y - oy
            body = x0 <= X <= x0 + 2 * half and x0 <= Y <= x0 + 2 * half
            top = (X - cx - sx) ** 2 + (Y - kc) ** 2 <= rk ** 2 or (abs(X - cx - sx) <= 1.5 and kc <= Y <= x0)
            left = (X - kc) ** 2 + (Y - cx - sy) ** 2 <= rk ** 2 or (abs(Y - cx - sy) <= 1.5 and kc <= X <= x0)
            hc = cx + inset
            hollow_r = (X - hc) ** 2 + (Y - cx - sy) ** 2 <= rh ** 2
            hollow_b = (X - cx - sx) ** 2 + (Y - hc) ** 2 <= rh ** 2
            solid[y, x] = (body or top or left) and not (hollow_r or hollow_b)
    a.fill(solid, "citrine", 1)
    for y, x in zip(*np.nonzero(a.mat != "")):
        up = a.mat[y - 1, x] == "" if y > 0 else True
        dn = a.mat[y + 1, x] == "" if y < a.h - 1 else True
        lf_ = a.mat[y, x - 1] == "" if x > 0 else True
        rt = a.mat[y, x + 1] == "" if x < a.w - 1 else True
        a.tone[y, x] = 0 if (up or lf_) and not (dn or rt) else (2 if (dn or rt) else 1)
    for gx, gy in ((x0 + 1, x0 + 1), (round(cx + sx) - 1, round(kc)), (round(kc), round(cx + sy) - 1)):   # glints: body corner, top knob, left knob
        if a.mat[gy + oy, gx + ox]:
            a.put(gx + ox, gy + oy, "white", 0)


def hexagon(r, cx=10, cy=10):
    return [(cx, cy - r), (cx + r * 0.87, cy - r / 2), (cx + r * 0.87, cy + r / 2), (cx, cy + r), (cx - r * 0.87, cy + r / 2), (cx - r * 0.87, cy - r / 2)]


def comb(a, full):
    """A honeycomb cell: a wax hexagon with its hollow, empty (dark) or brimming with honey."""
    P(a, hexagon(9.6), "citrine", 1)
    m = a.mask("poly", hexagon(9.6))
    for y, x in zip(*np.nonzero(m)):
        a.tone[y, x] = 0 if (y < 7 and x < 10) else (2 if (y > 12 or x > 15) else 1)
    inner = a.mask("poly", hexagon(6.4))
    if full:
        a.fill(inner, "honey", 1)
        for y, x in zip(*np.nonzero(inner)):
            a.tone[y, x] = 0 if (x + y) < 15 else (2 if (x + y) > 24 else 1)
        a.put(7, 8, "white", 0), a.put(7, 9, "white", 0), a.put(8, 7, "white", 0)
        for x, y in ((13, 13), (12, 14)):
            a.put(x, y, "honey", 2)
    else:
        a.fill(inner, "brown", 3)
        for y, x in zip(*np.nonzero(inner)):
            a.tone[y, x] = 3 if (x + y) < 17 else 2
        a.put(7, 12, "brown", 1), a.put(8, 14, "brown", 1)


def comb_empty(a):
    comb(a, False)


def comb_full(a):
    comb(a, True)


def skull_token(a):
    """A skull cut from grey crystal: facets lit from the upper left, a brow ridge, cheek planes, hollow sockets, a row of teeth."""
    half = [(10, 0), (6, 1), (3, 4), (2, 8), (4, 12), (6, 14), (6, 17), (8, 19), (10, 20)]
    outline = half + [(20 - x, y) for x, y in reversed(half[:-1])]
    P(a, outline, "bonegrey", 1)
    for poly, tone in (
        ([(10, 1), (6, 2), (4, 5), (7, 5), (10, 3)], 0),                  # forehead, left
        ([(10, 1), (10, 3), (13, 5), (16, 4), (14, 2)], 1),
        ([(14, 2), (16, 4), (18, 8), (17, 11), (15, 7)], 2),             # right temple in shade
        ([(3, 6), (4, 5), (5, 9), (4, 11), (3, 9)], 0),                  # left temple glint
        ([(4, 12), (7, 11), (8, 14), (6, 14)], 0),                       # left cheek plane
        ([(16, 12), (13, 11), (12, 14), (14, 14)], 2),                   # right cheek plane
        ([(6, 14), (14, 14), (14, 17), (6, 17)], 1),                     # the upper jaw
        ([(6, 17), (14, 17), (12, 19), (8, 19)], 2),                     # lower jaw plane
    ):
        P(a, poly, "bonegrey", tone)
    for x in range(5, 16):                                               # the brow ridge: a light edge over a shaded row
        a.put(x, 5, "bonegrey", 0 if x < 10 else 1), a.put(x, 6, "bonegrey", 2)
    for x0 in (5, 11):                                                   # the sockets, faceted: dark with a lit lower rim
        E(a, [x0, 6, x0 + 4, 11], "ink", 1)
        for x in range(x0 + 1, x0 + 4):
            a.put(x, 11, "bonegrey", 0)
        a.put(x0 + 1, 7, "bonegrey", 3), a.put(x0 + 3, 9, "bonegrey", 3)
    P(a, [(10, 11), (8, 13), (12, 13)], "ink", 1)                        # the nose
    a.put(10, 12, "bonegrey", 3)
    for x in range(7, 14):                                               # the teeth: a bright row split by dark gaps
        a.put(x, 15, "bonegrey", 0), a.put(x, 16, "bonegrey", 1)
    for x in (8, 10, 12):
        a.put(x, 15, "bonegrey", 3), a.put(x, 16, "bonegrey", 3)
    for x in range(7, 14):
        a.put(x, 17, "bonegrey", 3)
    for x, y in ((9, 2), (5, 4), (3, 7), (5, 12)):                       # glints where the crystal catches the light
        a.put(x, y, "white", 0)
    a.put(9, 3, "white", 0)


def feather(a, mat):
    """A slanted quill feather: lit above its spine, in shade below, a few barbs notched into the edge."""
    spine = [(3, 19), (18, 0)]
    shape = [(18, 0), (17, 5), (14, 10), (9, 15), (3, 19), (5, 13), (8, 8), (12, 3), (15, 1)]
    m = a.mask("poly", shape)
    a.fill(m, mat, 1)
    (x0, y0), (x1, y1) = spine
    for y, x in zip(*np.nonzero(m)):
        side = (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)     # > 0 below / right of the spine
        a.tone[y, x] = 2 if side > 6 else (1 if side > 0 else (0 if side < -5 else 1))
    for t in range(0, 20):
        f = t / 19
        a.put(round(x0 + (x1 - x0) * f), round(y0 + (y1 - y0) * f), mat, 0)    # the quill, a lit line
    for x, y in ((14, 6), (11, 10), (7, 14)):                  # notches in the lower edge
        if a.mat[y, x]:
            a.mat[y, x] = ""
    for x, y in ((11, 4), (8, 9)):                             # and the upper one
        if a.mat[y, x]:
            a.mat[y, x] = ""
    L(a, [(3, 19), (2, 20)], mat, 2)


def feather_gold(a):
    feather(a, "gold")


def feather_red(a):
    feather(a, "red")


def blue_egg(a):
    """A pale blue egg with darker speckles."""
    E(a, [4, 5, 16, 19], "sky")
    E(a, [5, 1, 15, 12], "sky")
    m = a.mat != ""
    for y, x in zip(*np.nonzero(m)):
        a.tone[y, x] = 0 if (x + y) < 12 else (2 if (x + y) > 25 or y > 16 else 1)
    for x, y in ((9, 5), (13, 8), (7, 10), (11, 12), (14, 14), (6, 15), (10, 16), (12, 3)):
        a.put(x, y, "sky", 2), a.put(x + 1, y, "sky", 2)
    a.put(7, 4, "white", 0), a.put(6, 5, "white", 0), a.put(6, 6, "white", 0)


def gold_statue(a):
    """A golden statuette of a round-eared figure with a small bird peeking out of its backpack, on a plinth."""
    R(a, [2, 17, 18, 19], "gold", 1)
    for x in range(2, 19):
        a.put(x, 17, "gold", 0), a.put(x, 19, "gold", 2)
    R(a, [4, 15, 16, 16], "gold", 2)
    E(a, [10, 10, 18, 17], "gold", 2)                             # the backpack
    E(a, [13, 6, 18, 11], "gold", 1)                              # the bird's head over its rim
    P(a, [(18, 8), (20, 9), (18, 10)], "gold", 0)
    P(a, [(14, 6), (15, 3), (17, 6)], "gold", 0)                  # its crest
    a.put(16, 8, "ink", 1)
    P(a, [(17, 14), (20, 13), (20, 17), (17, 16)], "gold", 1)      # tail feathers
    E(a, [3, 9, 13, 17], "gold")                                  # the figure's body
    E(a, [4, 2, 12, 10], "gold")                                  # head
    E(a, [2, 1, 6, 5], "gold", 1)                                 # ears
    E(a, [10, 1, 14, 5], "gold", 1)
    E(a, [6, 6, 10, 9], "gold", 0)                                # snout
    a.put(8, 7, "ink", 1), a.put(5, 5, "ink", 1), a.put(11, 5, "ink", 1)
    a.put(4, 3, "gold", 0), a.put(6, 4, "white", 0), a.put(5, 11, "white", 0)


puzzle_piece.size = 25                                           # the jigsaw piece is drawn on a bigger canvas than the rest


# ---- nods she can dig up (21 x 21): seven star orbs and a handful of other homages, all original art ----------------------
M.update({
    "orb": ("ffe08a", "f7a21c", "c8670c", "6e3204"),
    "orbstar": ("ff6a58", "d81c14", "a00c08", "600404"),
})

ORB_STARS = {1: [(10, 11)], 2: [(8, 9), (12, 13)], 3: [(10, 8), (7, 13), (13, 13)], 4: [(8, 8), (12, 8), (8, 13), (12, 13)],
             5: [(7, 8), (13, 8), (10, 11), (7, 14), (13, 14)], 6: [(8, 7), (12, 7), (6, 11), (14, 11), (8, 15), (12, 15)],
             7: [(8, 7), (12, 7), (6, 11), (10, 11), (14, 11), (8, 15), (12, 15)]}


def star_orb(n):
    def draw(a):
        E(a, [2, 3, 18, 19], "orb")
        a.put(6, 6, "white", 0), a.put(5, 7, "white", 0), a.put(5, 8, "orb", 0)
        arms = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))          # each star a little cross: it reads as a star at this size
        for x, y in ORB_STARS[n]:
            for dx, dy in arms:
                a.put(x + dx, y + dy, "orbstar", 1)
    return draw


def capture_ball(a):
    """A brass-banded catching ball, teal over cream, with a round clasp."""
    E(a, [2, 3, 18, 19], "cream")
    top = a.mask("ellipse", [2, 3, 18, 19])
    top[11:] = False
    a.fill(top, "teal")
    for x in range(2, 19):
        a.put(x, 11, "bronze", 1), a.put(x, 12, "bronze", 2)
    E(a, [8, 9, 12, 14], "bronze")
    a.put(10, 11, "white", 0), a.put(10, 12, "white", 0)
    a.put(6, 6, "white", 0), a.put(5, 7, "white", 0)


def plain_ring(a):
    """A thick plain gold band, seen a little from above, with a faint line of glowing script."""
    E(a, [2, 5, 18, 17], "gold")
    hole = a.mask("ellipse", [5, 7, 15, 13])
    a.mat[hole] = ""
    for x in (5, 7, 8, 10, 12, 14, 15):
        a.put(x, 15 if 6 < x < 14 else 14, "orange", 0)
    a.put(5, 7, "white", 0), a.put(6, 6, "white", 0)


def coconuts(a):
    """Two empty coconut halves: one open towards you, one tipped on its back."""
    E(a, [1, 8, 11, 18], "brown")
    E(a, [2, 9, 10, 14], "cream", 1)
    E(a, [4, 10, 8, 13], "cream", 2)
    cup = a.mask("ellipse", [9, 6, 19, 18])
    cup[:11] = False
    a.fill(cup, "brown")
    E(a, [9, 8, 19, 13], "cream", 1)
    E(a, [11, 9, 17, 12], "cream", 2)
    for x, y in ((3, 16), (6, 17), (13, 15), (16, 16), (11, 14)):
        a.put(x, y, "brown", 2)


def healing_flask(a):
    """A round flask of red stuff with a cork."""
    E(a, [3, 7, 17, 19], "glass")
    red = a.mask("ellipse", [4, 8, 16, 18])
    red[:11] = False
    a.fill(red, "red")
    R(a, [8, 3, 12, 8], "glass", 1)
    R(a, [7, 7, 13, 8], "bronze", 1)
    R(a, [8, 1, 12, 3], "brown", 1)
    a.put(6, 11, "white", 0), a.put(5, 12, "white", 0), a.put(5, 13, "white", 0), a.put(12, 14, "red", 0), a.put(10, 16, "red", 0)


def sweet_roll(a):
    """A coiled bun with icing running down it."""
    E(a, [2, 7, 18, 18], "shell")
    E(a, [3, 5, 17, 13], "cream", 0)
    for x, y1 in ((4, 14), (8, 13), (13, 15), (16, 13)):
        for y in range(11, y1 + 1):
            a.put(x, y, "cream", 0)
    for x, y in ((7, 9), (8, 8), (9, 7), (11, 7), (12, 8), (13, 9), (12, 10), (11, 11), (9, 11), (9, 10), (9, 9), (10, 9), (11, 9)):
        a.put(x, y, "shell", 2)


def cake_slice(a):
    """A wedge of dark cake with white icing, a cherry and one candle."""
    P(a, [(2, 10), (13, 7), (18, 11), (18, 17), (7, 19), (2, 17)], "brown")
    P(a, [(2, 10), (13, 7), (18, 11), (7, 13)], "cream", 0)
    for x in range(2, 8):
        a.put(x, 14 + (x - 2) // 3, "cream", 1)
    for x in range(8, 19):
        a.put(x, 16 - (x - 8) // 5, "cream", 1)
    E(a, [11, 8, 14, 11], "red")
    R(a, [6, 5, 7, 10], "cream", 1)
    a.put(6, 6, "red", 1), a.put(7, 8, "red", 1), a.put(6, 3, "orange", 1), a.put(6, 4, "gold", 0), a.put(7, 4, "orange", 1)


def bottle_cap(a):
    """A crimped drink cap, a star pressed into it."""
    E(a, [3, 5, 17, 18], "tin")
    for k in range(14):
        t = k / 14 * 2 * math.pi
        a.put(int(round(10 + 8 * math.cos(t))), int(round(11.5 + 7.5 * math.sin(t))), "tin", 2)
    E(a, [5, 7, 15, 16], "red")
    for x, y in ((10, 9), (10, 10), (10, 11), (8, 11), (9, 11), (11, 11), (12, 11), (9, 12), (11, 12), (9, 13), (11, 13)):
        a.put(x, y, "white", 0)
    a.put(5, 12, "rust", 1), a.put(14, 15, "rust", 2)


def void_pearl(a):
    """A dark green pearl with a slit of light in it, and motes coming off."""
    E(a, [3, 4, 17, 18], "dgreen")
    E(a, [7, 7, 13, 15], "dpurple", 2)
    for y in range(8, 15):
        a.put(10, y, "emerald", 0)
    a.put(9, 11, "emerald", 0), a.put(11, 11, "emerald", 0)
    a.put(6, 7, "white", 0), a.put(7, 6, "white", 0)
    for x, y in ((2, 3), (18, 6), (17, 19), (3, 18)):
        a.put(x, y, "violet", 0)


def cheese_wheel(a):
    """A whole wheel of cheese with a wedge cut out of the front."""
    E(a, [1, 9, 19, 19], "orange")
    R(a, [1, 9, 19, 14], "orange", 1)
    E(a, [1, 4, 19, 14], "nugget")
    P(a, [(10, 9), (6, 14), (15, 14)], "cream", 1)                  # the cut: the pale faces inside
    R(a, [6, 14, 15, 19], "cream", 2)
    for x, y in ((5, 8), (8, 6), (13, 6), (16, 10), (3, 14), (17, 15), (9, 16), (12, 17)):
        a.put(x, y, "orange", 2)


NODS = [(f"star_orb_{n}", f"Star orb, {n}", star_orb(n)) for n in range(1, 8)] + [
    ("capture_ball", "Catching ball", capture_ball),
    ("plain_ring", "Plain gold ring", plain_ring),
    ("coconuts", "Coconut halves", coconuts),
    ("red_flask", "Red flask", healing_flask),
    ("sweet_roll", "Sweet roll", sweet_roll),
    ("cake_slice", "Slice of cake", cake_slice),
    ("bottle_cap", "Bottle cap", bottle_cap),
    ("void_pearl", "Wandering pearl", void_pearl),
    ("cheese_wheel", "Cheese wheel", cheese_wheel),
]


def draw_find(fn):
    n = getattr(fn, "size", 21)
    a = Art(n, n)
    fn(a)
    return a.render()


BANJO = [    # id, label, drawing
    ("gold_note", "Golden note", note_gold),
    ("puzzle_piece", "Golden puzzle piece", puzzle_piece),
    ("comb_empty", "Empty honeycomb", comb_empty),
    ("comb_full", "Full honeycomb", comb_full),
    ("skull_token", "Skull token", skull_token),
    ("feather_gold", "Gold feather", feather_gold),
    ("feather_red", "Red feather", feather_red),
    ("blue_egg", "Blue egg", blue_egg),
    ("gold_statue", "Golden statuette", gold_statue),
]


# ---- the loot box (25 x 25): two designs, and how the rarity shows on it --------------------------------------------------------
RARITY_TRIM = [("common", "tin"), ("uncommon", "green"), ("rare", "blue"), ("epic", "purple"), ("legendary", "gold")]


def chest(a, trim="bronze", open_=False):
    """A wooden chest with a rounded lid, iron-bound; the straps, corners and lock take the rarity's colour."""
    # the body: three planks, darker toward the floor
    R(a, [3, 13, 21, 22], "brown", 1)
    for x in range(3, 22):
        a.put(x, 13, "brown", 3 if not open_ else 2), a.put(x, 16, "brown", 2), a.put(x, 19, "brown", 2), a.put(x, 22, "brown", 2)
        a.put(x, 14, "brown", 0)
    for x, y in ((9, 15), (15, 18), (8, 21), (14, 20), (10, 18)):        # grain
        a.put(x, y, "brown", 2)
    if open_:
        # the lid thrown back: its inside, with the straps running over it
        P(a, [(3, 12), (4, 4), (6, 2), (18, 2), (20, 4), (21, 12)], "brown", 2)
        P(a, [(5, 12), (6, 5), (7, 4), (17, 4), (18, 5), (19, 12)], "brown", 3)
        for x in (6, 7, 17, 18):
            for y in range(2, 13):
                a.put(x, y, trim, 2 if x in (7, 18) else 1)
        # what is inside: a heap that shines
        P(a, [(4, 13), (6, 10), (10, 8), (14, 9), (18, 10), (20, 13)], "gold", 1)
        for x, y in ((7, 10), (10, 8), (11, 8), (14, 9), (17, 11), (9, 11), (13, 11)):
            a.put(x, y, "gold", 0)
        for x, y in ((6, 12), (11, 12), (16, 12), (12, 10)):
            a.put(x, y, "gold", 2)
        a.put(9, 9, "white", 0), a.put(15, 10, "white", 0), a.put(12, 7, "white", 0)
        a.put(8, 9, "ruby", 1), a.put(16, 11, "emerald", 1), a.put(13, 9, "sapphire", 1)
    else:
        # the lid: a barrel top that overhangs the body by a pixel
        P(a, [(2, 12), (2, 8), (4, 5), (7, 4), (17, 4), (20, 5), (22, 8), (22, 12)], "brown", 1)
        for x in range(4, 21):
            a.put(x, 5, "brown", 0)
        for x in range(3, 22):
            a.put(x, 8, "brown", 2), a.put(x, 6, "brown", 0 if x % 5 else 1)
        for x in range(2, 23):
            a.put(x, 11, trim, 1), a.put(x, 12, trim, 2)                # the lid's rim
        a.put(2, 11, trim, 0)
    # the straps, over lid and body, with rivets
    for x in (6, 7, 17, 18):
        for y in range(4 if not open_ else 13, 23):
            a.put(x, y, trim, 0 if x in (6, 17) else 2)
    for x in (6, 17):
        for y in ((7, 15, 20) if not open_ else (15, 20)):
            a.put(x, y, "white", 0)
    # corner irons and little feet
    for x0, sx in ((3, 1), (21, -1)):
        for k in range(3):
            a.put(x0 + sx * k, 22, trim, 2), a.put(x0, 22 - k, trim, 1)
        a.put(x0, 23, "brown", 3), a.put(x0 + sx, 23, "brown", 3)
    if not open_:
        R(a, [10, 10, 14, 15], trim, 1)                                 # the lock plate
        for y in range(10, 16):
            a.put(10, y, trim, 0), a.put(14, y, trim, 2)
        a.put(12, 12, "ink", 1), a.put(12, 13, "ink", 1), a.put(12, 14, "ink", 1), a.put(11, 12, "ink", 1), a.put(13, 12, "ink", 1)
    else:
        R(a, [11, 13, 13, 15], trim, 1)                                 # the open hasp
        a.put(12, 14, "ink", 1)


def coffer(a, trim="bronze", open_=False):
    """A dark stone casket that crystals have grown out of; its binding and clasp take the rarity's colour."""
    R(a, [3, 14, 21, 22], "slate", 1)
    for x in range(3, 22):
        a.put(x, 14, "slate", 0), a.put(x, 22, "slate", 2), a.put(x, 21, "slate", 2)
    for x in range(6, 19):                                              # a chiselled panel
        a.put(x, 16, "slate", 2), a.put(x, 20, "slate", 0)
    for y in range(16, 21):
        a.put(6, y, "slate", 2), a.put(18, y, "slate", 0)
    for x, y in ((8, 18), (15, 19), (10, 21), (17, 17), (4, 19)):       # speckles in the stone
        a.put(x, y, "slate", 0)
    for x0, sx in ((3, 1), (21, -1)):                                   # bound corners
        for y in range(14, 23):
            a.put(x0, y, trim, 0 if sx == 1 else 2), a.put(x0 + sx, y, trim, 1)
    P(a, [(12, 16), (14, 18), (12, 20), (10, 18)], trim, 1)             # the clasp, a gem in a setting
    a.put(12, 18, "gem", 0), a.put(12, 17, "gem", 0), a.put(13, 18, "gem", 1), a.put(12, 19, "gem", 2), a.put(11, 18, "gem", 1)
    if open_:
        # the slab pushed back; inside, gems of every colour
        P(a, [(4, 9), (20, 9), (22, 5), (6, 5)], "slate", 1)
        for x in range(6, 23):
            a.put(x, 5, "slate", 0)
        for x in range(4, 21):
            a.put(x, 9, trim, 1)
        point(a, "gem", x=11, top=0, bottom=5, half=2)
        point(a, "gem", x=17, top=1, bottom=5, half=2)
        R(a, [4, 10, 20, 13], "ink", 1)
        for cx, cy, mat in ((6, 12, "ruby"), (9, 11, "emerald"), (12, 12, "amethyst"), (15, 11, "sapphire"), (18, 12, "citrine"), (11, 10, "diamond"), (16, 13, "gem")):
            a.put(cx, cy - 1, mat, 0), a.put(cx - 1, cy, mat, 1), a.put(cx, cy, mat, 1), a.put(cx + 1, cy, mat, 2), a.put(cx, cy + 1, mat, 2)
        a.put(9, 10, "white", 0), a.put(15, 10, "white", 0)
    else:
        R(a, [2, 11, 22, 13], "slate", 1)                               # the lid slab, overhanging
        for x in range(2, 23):
            a.put(x, 11, "slate", 0), a.put(x, 13, trim, 1)
        # the crystals grown out of it, tallest in the middle
        point(a, "gem", x=5, top=6, bottom=11, half=2)
        point(a, "gem", x=19, top=7, bottom=11, half=2)
        point(a, "gem", x=8, top=3, bottom=11, half=2)
        point(a, "gem", x=16, top=4, bottom=11, half=2)
        point(a, "gem", x=12, top=0, bottom=11, half=3)
        a.put(11, 3, "white", 0), a.put(7, 5, "white", 0)


BOXES = {"Banded chest (anything but gems)": chest, "Crystal coffer (crystals and gems)": coffer}


def draw25(fn, *args, **kw):
    a = Art(PLW, PLW)
    fn(a, *args, **kw)
    return a.render()


def draw21(fn):
    a = Art(21, 21)
    fn(a)
    return a.render()


# ---- resources: the plain stuff she picks up for making things (21 x 21, original pixel art) ------------------------------------
M.update({
    "wood": ("e6c48e", "b88a52", "7e5430", "3a2210"),
    "flint": ("dfe8ee", "8d9aa6", "55606c", "1c2229"),
    "scrap": ("eef1f3", "a3adb4", "69737a", "262b30"),
    "twine": ("f6e8bc", "d9bc7c", "a07f44", "5a4420"),
    "grey_feather": ("f7f7f9", "cfd2da", "9499a8", "4a4f5e"),
    "clay": ("f0b898", "cf7c58", "94492f", "47200f"),
    "wire": ("ffdcb4", "e8964f", "ac5a2c", "5c260c"),
})


def lit(a, m, mat, cx, cy, r, soft=True):
    """Paints a mask like a lump lit from the upper left: highlight on that side, shade on the other, base between."""
    for y, x in zip(*np.nonzero(m)):
        d = ((x - cx) + (y - cy)) / (1.41 * r)
        a.mat[y, x] = mat
        a.tone[y, x] = 0 if d < -0.5 else (2 if d > 0.3 else 1)


def poly_tone(a, pts, mat, tone):
    a.fill(a.mask("poly", pts), mat, tone)


def stick(a):
    m = a.mask("line", [(3, 18), (16, 5)], 3) | a.mask("line", [(9, 12), (14, 17)], 2)
    for y, x in zip(*np.nonzero(a.mask("line", [(3, 18), (16, 5)], 3))):
        off = (x + y) - 21
        a.mat[y, x] = "wood"
        a.tone[y, x] = 0 if off < -1 else (1 if off < 1 else 2)
    for y, x in zip(*np.nonzero(a.mask("line", [(9, 12), (14, 17)], 2))):
        if not a.mat[y, x]:
            a.mat[y, x] = "wood"
            a.tone[y, x] = 1 if (x - y) < -3 else 2
    for x, y in ((6, 13), (10, 9), (13, 6), (8, 15), (11, 12)):                   # cracks along the bark
        if a.mat[y, x]:
            a.tone[y, x] = 2
    for x, y in ((5, 14), (9, 10), (12, 7), (4, 17)):
        if a.mat[y, x]:
            a.tone[y, x] = 0
    a.put(17, 4, "wood", 0), a.put(16, 4, "wood", 0), a.put(17, 5, "wood", 1)      # the cut end, pale wood with a ring
    a.put(16, 5, "wood", 2), a.put(15, 5, "wood", 0)
    a.put(15, 18, "wood", 1), a.put(14, 18, "wood", 2)                             # the twig's snapped end
    a.put(3, 19, "wood", 2), a.put(2, 18, "wood", 2)


def flint(a):
    P(a, [(2, 13), (5, 6), (11, 2), (17, 5), (19, 12), (15, 18), (8, 19), (4, 17)], "flint", 1)
    poly_tone(a, [(5, 6), (11, 2), (13, 7), (8, 10), (4, 11)], "flint", 0)         # the big chipped face, lit
    poly_tone(a, [(11, 2), (17, 5), (15, 9), (13, 7)], "flint", 1)
    poly_tone(a, [(8, 10), (13, 7), (15, 9), (19, 12), (15, 18), (9, 14)], "flint", 1)
    poly_tone(a, [(9, 14), (15, 18), (8, 19), (4, 17), (5, 13)], "flint", 2)       # the underside
    poly_tone(a, [(15, 9), (19, 12), (15, 18), (14, 13)], "flint", 2)
    for x, y in ((8, 10), (9, 9), (10, 8), (11, 7), (12, 6)):                      # the sharp edge between two chips
        a.put(x, y, "flint", 0)
    for x, y in ((8, 11), (9, 10), (10, 9), (11, 8), (12, 7), (13, 8)):
        a.put(x, y, "flint", 2)
    for x, y in ((9, 14), (10, 15), (11, 16)):
        a.put(x, y, "flint", 3)
    a.put(7, 5, "flint", 0), a.put(6, 6, "flint", 0), a.put(16, 6, "flint", 0)
    a.put(12, 12, "flint", 0), a.put(7, 15, "flint", 1)


def scrap(a):
    P(a, [(2, 6), (13, 2), (18, 7), (16, 10), (19, 13), (15, 18), (4, 17)], "scrap", 1)
    poly_tone(a, [(2, 6), (13, 2), (18, 7), (12, 8), (3, 10)], "scrap", 0)          # the flat plate, lit
    poly_tone(a, [(3, 10), (12, 8), (18, 7), (16, 10), (19, 13), (15, 18), (4, 17), (3, 13)], "scrap", 1)
    poly_tone(a, [(3, 13), (4, 17), (15, 18), (19, 13), (12, 13), (7, 12)], "scrap", 2)   # the corner folded over
    for x, y in ((3, 10), (4, 10), (5, 10), (6, 10), (7, 10), (8, 9), (9, 9), (10, 9), (11, 8), (12, 8), (13, 8)):
        a.put(x, y, "scrap", 3)                                                      # the fold
    for x, y in ((14, 3), (13, 3), (9, 3), (8, 4), (4, 6)):
        a.put(x, y, "scrap", 0)
    a.put(5, 6, "scrap", 3), a.put(6, 6, "scrap", 3), a.put(6, 7, "scrap", 2)        # a punched hole, with its lit lip
    a.put(5, 7, "scrap", 3), a.put(7, 7, "scrap", 0)
    for x, y in ((10, 5), (11, 4), (12, 6)):                                         # scratches
        a.put(x, y, "scrap", 2)
    for x, y in ((17, 8), (18, 8), (17, 9), (6, 16), (7, 16), (8, 15), (8, 16), (16, 15), (15, 16), (16, 16), (14, 17)):   # rust
        a.put(x, y, "rust", 1)
    for x, y in ((7, 17), (15, 17), (9, 16), (17, 10)):
        a.put(x, y, "rust", 2)
    for x, y in ((12, 14), (13, 15)):
        a.put(x, y, "scrap", 0)                                                      # a lit edge of the fold


def twine(a):
    m = a.mask("ellipse", [2, 3, 16, 17])
    lit(a, m, "twine", 9, 10, 7)
    for y, x in zip(*np.nonzero(m)):                                                # the turns of the string, a slanted weave
        k = (x * 2 + y) % 6
        if k in (0, 1) and a.tone[y, x] != 0:
            a.tone[y, x] = 2
        elif k == 3 and a.tone[y, x] == 1:
            a.tone[y, x] = 0
    for x, y in ((6, 6), (7, 5), (5, 8)):
        a.put(x, y, "twine", 0)
    for x, y in ((14, 14), (13, 15), (15, 11)):
        a.put(x, y, "twine", 2)
    for x, y in ((14, 15), (15, 16), (16, 16), (17, 17), (17, 18), (16, 19), (15, 19)):   # the loose end, curling
        a.put(x, y, "twine", 1)
    a.put(15, 19, "twine", 2), a.put(14, 16, "twine", 2)


def grey_feather(a):
    spine = [(3, 19), (6, 14), (10, 9), (14, 5), (18, 1)]
    vane = [(3, 19), (4, 12), (7, 7), (11, 3), (16, 1), (19, 0), (18, 4), (16, 9), (12, 14), (7, 18)]
    m = a.mask("poly", vane)
    for y, x in zip(*np.nonzero(m)):
        a.mat[y, x] = "grey_feather"
        side = (x - 3) * 18 - (y - 19) * 15                                          # < 0 left of the spine
        if side < 0:
            a.tone[y, x] = 0 if x % 3 else 1                                         # barbs slant up from the spine on this side
        else:
            a.tone[y, x] = 1 if y % 3 else 2                                         # and across on the other
    for y, x in zip(*np.nonzero(m)):                                                 # the outer rim is darker
        if any(not (0 <= x + dx < 21 and 0 <= y + dy < 21) or not m[y + dy, x + dx] for dx, dy in ((1, 0), (0, 1))) and a.tone[y, x] < 2:
            a.tone[y, x] += 1
    for (x0, y0), (x1, y1) in zip(spine, spine[1:]):
        for t in range(0, 6):
            f = t / 5
            a.put(round(x0 + (x1 - x0) * f), round(y0 + (y1 - y0) * f), "grey_feather", 3)   # the shaft
    for x, y in ((9, 12), (13, 8)):                                                  # a split in the vane
        if a.mat[y, x]:
            a.mat[y, x] = ""
    a.put(2, 20, "grey_feather", 3), a.put(3, 20, "grey_feather", 2)


def clay(a):
    m = a.mask("ellipse", [2, 7, 13, 18]) | a.mask("ellipse", [8, 4, 18, 14]) | a.mask("ellipse", [9, 11, 19, 18])
    lit(a, m, "clay", 10, 11, 8)
    for x, y in ((7, 12), (8, 13), (9, 13), (10, 13)):                              # a thumb dent
        a.put(x, y, "clay", 2)
    a.put(7, 11, "clay", 2)
    for x, y in ((6, 11), (7, 10)):
        a.put(x, y, "clay", 0)
    for x, y in ((14, 8), (15, 9), (13, 6)):
        a.put(x, y, "clay", 0)
    for x, y in ((15, 15), (13, 17), (12, 16), (17, 14)):
        a.put(x, y, "clay", 2)
    a.put(11, 7, "white", 0)                                                         # wet shine
    a.put(5, 14, "clay", 0)


def wire(a):
    cx, cy = 9.5, 10
    for k, (rx, ry) in enumerate(((8.6, 7.4), (6.2, 5.2), (3.8, 3.0))):             # three turns, one inside the other
        for t in range(0, 360, 4):
            r = math.radians(t)
            x, y = round(cx + rx * math.cos(r)), round(cy + ry * math.sin(r))
            light = -(math.cos(r) + math.sin(r))                                      # > 0 on the upper left
            a.put(x, y, "wire", 0 if light > 0.7 else (2 if light < -0.7 else 1))
    a.fill(a.mask("ellipse", [8, 8, 12, 12]), "ink", 1)                              # the hole in the middle
    for x, y in ((17, 16), (18, 17), (18, 18), (19, 18), (19, 19)):                  # the end, left sticking out
        a.put(x, y, "wire", 1)
    a.put(19, 19, "wire", 0)
    for x, y in ((4, 6), (5, 5), (7, 3)):
        a.put(x, y, "wire", 0)


def nail(a):
    for y in range(6, 12):                                                           # the shaft, straight then kinked
        a.put(8, y, "scrap", 1), a.put(9, y, "scrap", 2)
    for i, y in enumerate(range(12, 19)):
        a.put(9 + i // 2, y, "scrap", 1), a.put(10 + i // 2, y, "scrap", 2)
    a.put(12, 19, "scrap", 2)
    for x in range(4, 14):                                                           # the flat head
        a.put(x, 3, "scrap", 0), a.put(x, 4, "scrap", 1), a.put(x, 5, "scrap", 2)
    a.put(4, 4, "scrap", 0), a.put(13, 4, "scrap", 2), a.put(5, 3, "scrap", 0)
    for x, y in ((8, 7), (8, 8), (9, 10), (9, 12), (10, 13), (11, 15), (10, 14)):    # rust, thickest at the bend
        a.put(x, y, "rust", 1)
    for x, y in ((9, 11), (10, 15), (12, 17)):
        a.put(x, y, "rust", 2)
    a.put(11, 4, "rust", 1), a.put(6, 5, "rust", 2)


RESOURCES = [
    ("stick", "Stick", stick),
    ("flint", "Flint", flint),
    ("scrap", "Scrap metal", scrap),
    ("twine", "Twine", twine),
    ("grey_feather", "Grey feather", grey_feather),
    ("clay", "Clay", clay),
    ("wire", "Copper wire", wire),
    ("nail", "Bent nail", nail),
]


# ---- fossils and relics (21 x 21, original pixel art) ---------------------------------------------------------------------------
M.update({
    "fbone": ("fff6e4", "ecd9b8", "c2a37f", "6b5038"),
    "slab": ("d6cbb4", "b4a68a", "857760", "453b2c"),
    "fdark": ("8f8272", "5f5348", "423930", "1f1a15"),
    "enamel": ("fdfbf2", "e6e0cc", "b6ae96", "5c5642"),
    "rot": ("e8dc9a", "c4b060", "8c7a38", "463c16"),
    "dung": ("c4a07a", "96724e", "6a4e34", "332416"),
    "egg": ("f4ecd6", "dccca4", "ac9a70", "5a4c32"),
    "scale_a": ("b8fff0", "3fd0c0", "1f8a94", "0c3c4c"),
    "scale_b": ("e0d0ff", "9c86e8", "5e4cb0", "281e58"),
    "ivory": ("fffbea", "f2e2ba", "c4a878", "665234"),
    "uni": ("ffffff", "f6e8fa", "c8aede", "65507e"),
    "golem": ("b4b8bc", "83878e", "595d66", "26282e"),
    "ember": ("ffe6b0", "ff8a3c", "d8341c", "5c1008"),
    "venom": ("e8ff9a", "9ad83c", "5a8c1c", "23400a"),
    "resin": ("ffe08a", "eea02c", "b86a10", "5e3004"),
    "wing": ("fffce8", "ffdf96", "dba050", "7a5018"),
    "dred": ("ff9a84", "d0463a", "8e2028", "430a14"),
    "dscale": ("8ee0a0", "34a05c", "1c6c44", "08321e"),
})


def dots(a, pts, mat, tone):
    for x, y in pts:
        a.put(x, y, mat, tone)


def stroke(a, pts, mat, tone, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


def trilobite(a):
    E(a, [3, 1, 17, 19], "fdark", 1)
    E(a, [4, 2, 16, 8], "fdark", 0)                                                 # the head shield
    stroke(a, [(4, 8), (16, 8)], "fdark", 3)
    for y in (10, 12, 14, 16):                                                      # the segments, bowed
        stroke(a, [(3, y - 1), (7, y), (13, y), (17, y - 1)], "fdark", 3)
    for x in (7, 13):                                                               # the three lobes
        stroke(a, [(x, 9), (x + (1 if x < 10 else -1), 17)], "fdark", 2)
    E(a, [8, 3, 12, 7], "fdark", 1)
    dots(a, [(6, 5), (14, 5)], "ink", 1)
    dots(a, [(6, 4), (14, 4), (9, 4), (10, 9), (10, 11), (10, 13), (10, 15)], "fdark", 0)


def shark_tooth(a):
    P(a, [(3, 2), (10, 4), (17, 2), (18, 7), (13, 7), (7, 7), (2, 7)], "fdark", 1)   # the root, two lobes
    stroke(a, [(4, 3), (9, 5)], "fdark", 0)
    stroke(a, [(12, 5), (16, 3)], "fdark", 0)
    P(a, [(4, 7), (16, 7), (14, 11), (12, 15), (10, 18), (8, 15), (6, 11)], "slab", 1)
    P(a, [(5, 8), (10, 8), (10, 16), (8, 13)], "slab", 0)
    stroke(a, [(4, 7), (16, 7)], "slab", 3)
    dots(a, [(5, 10), (7, 14), (15, 10), (13, 14)], "slab", 3)                      # the sawn edge


def fern_print(a):
    P(a, [(4, 1), (15, 2), (19, 7), (18, 16), (13, 19), (4, 18), (1, 12), (2, 4)], "slab", 1)
    P(a, [(4, 1), (15, 2), (19, 7), (12, 4), (4, 4), (2, 9), (2, 4)], "slab", 0)
    stroke(a, [(5, 17), (9, 12), (12, 8), (15, 4)], "fdark", 1)                     # the stem
    for x, y, n in ((7, 15, 4), (9, 12, 4), (11, 10, 3), (13, 7, 2)):                # leaflets on both sides, shorter to the tip
        stroke(a, [(x, y), (x - n, y - 1)], "fdark", 1)
        stroke(a, [(x, y), (x + 1, y + n - 1)], "fdark", 1)
        dots(a, [(x - n + 1, y - 2), (x + 2, y + n - 2)], "fdark", 2)


def dino_tooth(a):
    P(a, [(4, 13), (11, 11), (15, 16), (12, 19), (6, 19), (4, 16)], "fdark", 1)      # the long root
    P(a, [(4, 13), (5, 8), (8, 4), (13, 2), (18, 1), (15, 5), (13, 9), (11, 11), (8, 13)], "ivory", 1)
    P(a, [(5, 9), (8, 5), (13, 3), (17, 2), (12, 5), (8, 8), (6, 12)], "ivory", 0)
    stroke(a, [(4, 13), (11, 11)], "ivory", 3)
    dots(a, [(14, 8), (12, 10), (16, 5)], "ivory", 3)                               # serrations
    dots(a, [(7, 16), (8, 17), (10, 15)], "fdark", 2)


def coprolite(a):
    E(a, [2, 11, 18, 18], "dung", 1)
    E(a, [4, 7, 15, 14], "dung", 1)
    E(a, [7, 3, 13, 10], "dung", 1)
    P(a, [(9, 4), (12, 1), (12, 5)], "dung", 0)
    for pts in ([(5, 12), (9, 13), (14, 11)], [(7, 9), (10, 9), (13, 8)], [(3, 16), (8, 18), (15, 16)]):
        stroke(a, pts, "dung", 2 if pts[0][1] > 15 else 3)
    dots(a, [(9, 4), (8, 5), (6, 9), (5, 14), (6, 13)], "dung", 0)
    dots(a, [(11, 6), (13, 15), (8, 16)], "fbone", 1)                               # something it ate


def troll_tooth(a):
    P(a, [(4, 10), (16, 10), (17, 13), (16, 18), (13, 19), (11, 14), (9, 14), (8, 19), (5, 18), (3, 13)], "rot", 2)  # two fat roots
    P(a, [(3, 4), (5, 2), (8, 4), (11, 1), (14, 4), (17, 3), (18, 7), (16, 11), (4, 11), (2, 8)], "rot", 1)
    P(a, [(4, 4), (5, 3), (8, 5), (10, 3), (8, 7), (4, 8)], "rot", 0)
    E(a, [11, 5, 14, 8], "fdark", 2)                                                # a hole in it
    dots(a, [(12, 6), (13, 6)], "ink", 1)
    stroke(a, [(7, 6), (8, 9), (7, 11)], "rot", 3)                                  # a crack
    dots(a, [(3, 10), (4, 10), (5, 11), (15, 10), (14, 11)], "venom", 2)             # moss at the gum line


def raptor_claw(a):
    P(a, [(2, 12), (7, 8), (10, 13), (8, 19), (3, 18)], "fdark", 1)                  # the toe bone
    P(a, [(5, 9), (8, 4), (13, 2), (17, 4), (19, 9), (18, 14), (16, 9), (13, 7), (11, 9), (10, 13)], "slab", 1)
    stroke(a, [(6, 9), (9, 5), (13, 3), (16, 4)], "slab", 0)
    stroke(a, [(10, 12), (11, 9), (13, 7), (16, 9)], "slab", 2)
    stroke(a, [(9, 9), (13, 5), (17, 7)], "slab", 3)                                # the groove
    dots(a, [(4, 14), (5, 13), (6, 16)], "fdark", 0)


def dino_egg(a):
    for y in range(1, 17):                                                          # an egg: narrower at the top
        t = (y - 9.5) / 8.5
        w = 6.6 * math.sqrt(max(0, 1 - t * t)) * (1 + 0.13 * t)
        a.fill(a.mask("rect", [int(round(10 - w)), y, int(round(10 + w)), y]), "egg", 1)
    lit(a, a.mat == "egg", "egg", 10, 9, 7)
    for x, y in ((7, 6), (12, 4), (13, 9), (6, 11), (10, 13), (14, 13), (9, 8)):
        a.put(x, y, "dung", 1), a.put(x + 1, y, "dung", 1)
    E(a, [2, 15, 18, 19], "slab", 1)                                                # half sunk in its rock
    stroke(a, [(3, 16), (7, 15), (10, 17), (14, 15), (17, 16)], "slab", 3)


def kraken_beak(a):
    P(a, [(3, 3), (10, 1), (16, 4), (18, 9), (16, 14), (14, 10), (11, 8), (6, 9), (3, 7)], "fdark", 1)   # the upper beak, hooked
    P(a, [(3, 11), (8, 11), (12, 13), (15, 12), (13, 17), (8, 19), (4, 16)], "fdark", 1)                 # the lower
    stroke(a, [(4, 4), (10, 2), (15, 5), (17, 9)], "scale_b", 2)
    stroke(a, [(5, 4), (9, 3)], "scale_b", 1)
    stroke(a, [(3, 7), (8, 8), (13, 9)], "fdark", 0)
    stroke(a, [(4, 12), (9, 13), (12, 14)], "fdark", 0)
    dots(a, [(6, 17), (7, 18), (9, 17)], "scale_b", 2)


def griffin_claw(a):
    P(a, [(2, 2), (8, 1), (11, 6), (7, 10), (2, 8)], "orange", 1)                    # the scaled toe
    dots(a, [(4, 4), (7, 3), (5, 6), (8, 6), (3, 6)], "orange", 2)
    P(a, [(7, 10), (11, 6), (15, 8), (17, 12), (16, 16), (12, 19), (14, 14), (12, 11), (9, 11)], "gold", 1)
    stroke(a, [(11, 7), (15, 9), (16, 12)], "gold", 0)
    stroke(a, [(14, 15), (13, 17)], "gold", 2)
    stroke(a, [(7, 10), (11, 6)], "gold", 3)
    P(a, [(1, 9), (5, 10), (3, 16)], "fbone", 1)                                     # a tuft of feather
    dots(a, [(2, 12), (3, 14)], "fbone", 2)


def mermaid_scale(a):
    P(a, [(10, 19), (6, 16), (3, 11), (2, 6), (4, 3), (7, 1), (10, 3), (13, 1), (16, 3), (18, 6), (17, 11), (14, 16)], "scale_a", 1)
    P(a, [(3, 6), (5, 3), (7, 2), (10, 4), (7, 8), (4, 9)], "scale_a", 0)
    P(a, [(17, 7), (17, 11), (14, 16), (10, 18), (12, 13), (15, 9)], "scale_b", 1)
    for r in (5, 9, 13):                                                            # growth rings from the root
        arc(a, 10, 19, r, 225, 315, "scale_a", tone=2)
    dots(a, [(6, 5), (7, 5), (6, 6)], "white", 0)
    dots(a, [(13, 5), (14, 8), (15, 6)], "scale_b", 0)
    dots(a, [(10, 18), (10, 17)], "scale_b", 2)


def serpent_spine(a):
    for i, (x, y) in enumerate(((3, 14), (7, 11), (11, 10), (15, 12))):              # four joined vertebrae in an arch
        P(a, [(x - 1, y - 2), (x, y - 7 + abs(i - 1)), (x + 2, y - 2)], "fbone", 2)   # the back spines
        E(a, [x - 2, y - 2, x + 2, y + 3], "fbone", 1)
        dots(a, [(x - 1, y - 1), (x, y - 1)], "fbone", 0)
        a.put(x, y + 1, "fbone", 3)
        stroke(a, [(x, y + 3), (x - 1, y + 5)], "fbone", 2)                          # a rib
    dots(a, [(5, 13), (9, 11), (13, 11)], "scale_a", 2)


def giant_knuckle(a):
    P(a, [(2, 4), (5, 2), (8, 3), (10, 5), (12, 3), (15, 2), (18, 4), (18, 8), (15, 10), (15, 12), (19, 14), (18, 18), (14, 19), (10, 17),
          (6, 19), (2, 18), (1, 14), (5, 12), (5, 10), (2, 8)], "fbone", 1)          # a waisted block with four knobs
    lit(a, a.mat == "fbone", "fbone", 10, 11, 9)
    stroke(a, [(10, 6), (10, 8)], "fbone", 3)
    stroke(a, [(10, 14), (10, 16)], "fbone", 3)
    E(a, [8, 9, 12, 13], "fbone", 2)                                                 # the hollow in the middle
    dots(a, [(9, 10), (10, 10)], "fbone", 3)
    dots(a, [(4, 4), (5, 4), (13, 4), (3, 15), (4, 5)], "fbone", 0)


def wishing_paw(a):
    R(a, [7, 14, 13, 19], "brown", 1)                                               # the wrist
    R(a, [6, 14, 14, 15], "mustard", 1)                                             # bound with a cord and a bead
    dots(a, [(7, 14), (10, 14), (13, 14)], "mustard", 0)
    E(a, [5, 7, 15, 14], "brown", 1)
    for x, y in ((3, 4), (7, 2), (11, 2), (15, 4)):                                  # four fingers, one already curled down
        stroke(a, [(x + 1, y + 1), (8 if x < 9 else 12, 10)], "brown", 1, 3)
        a.put(x + 1, y - 1, "fbone", 1)
    stroke(a, [(14, 11), (17, 13), (16, 15)], "brown", 2, 2)
    dots(a, [(8, 10), (9, 9), (7, 11), (8, 16)], "brown", 0)
    dots(a, [(10, 16), (10, 17)], "red", 1)
    dots(a, [(1, 1), (18, 1), (19, 9), (1, 12)], "violet", 0)                        # it hums


def mammoth_tusk(a):
    P(a, [(1, 12), (5, 10), (8, 14), (11, 14), (14, 11), (15, 7), (13, 3), (9, 1), (14, 1), (18, 5), (19, 10), (17, 15), (13, 18), (8, 19), (4, 17)], "ivory", 1)
    stroke(a, [(4, 13), (8, 16), (12, 16), (16, 12), (17, 8), (15, 4), (12, 2)], "ivory", 0)
    stroke(a, [(5, 18), (9, 19), (13, 17), (17, 14), (18, 10)], "ivory", 2)
    P(a, [(1, 12), (5, 10), (8, 14), (4, 17)], "ivory", 2)                            # the broken root end
    P(a, [(3, 13), (5, 12), (6, 14), (4, 15)], "fdark", 1)
    for pts in ([(10, 14), (11, 18)], [(14, 11), (17, 14)], [(15, 7), (18, 7)]):      # growth rings
        stroke(a, pts, "ivory", 3)


def unicorn_horn(a):
    P(a, [(3, 16), (7, 19), (18, 1)], "uni", 1)
    for x, y, n in ((5, 15, 3), (7, 12, 3), (9, 9, 2), (12, 6, 2), (14, 4, 1)):      # the spiral
        stroke(a, [(x - 1, y - 1), (x + n, y + 1)], "uni", 2)
    stroke(a, [(4, 15), (10, 7), (17, 2)], "uni", 0)
    stroke(a, [(2, 16), (7, 19)], "gold", 1, 2)                                      # a gold collar at the root
    dots(a, [(2, 15), (3, 16)], "gold", 0)
    dots(a, [(5, 4), (4, 4), (6, 4), (5, 3), (5, 5), (15, 13), (14, 13), (16, 13), (15, 12), (15, 14)], "white", 0)


def golem_heart(a):
    P(a, [(10, 5), (13, 2), (17, 3), (19, 7), (17, 12), (10, 19), (3, 12), (1, 7), (3, 3), (7, 2)], "golem", 1)
    P(a, [(3, 3), (7, 2), (10, 5), (5, 8), (2, 7)], "golem", 0)
    P(a, [(17, 6), (19, 7), (17, 12), (10, 19), (11, 15), (15, 11)], "golem", 2)
    stroke(a, [(10, 5), (9, 8), (11, 10), (9, 13), (10, 18)], "ember", 2)             # the crack, lit from inside
    stroke(a, [(9, 8), (6, 10), (4, 9)], "ember", 2)
    stroke(a, [(11, 10), (14, 9), (15, 6)], "ember", 2)
    stroke(a, [(10, 7), (10, 11)], "ember", 1, 3)                                  # the light in it, seen through the widest part
    dots(a, [(10, 9), (10, 12), (9, 12), (9, 8)], "ember", 1)
    dots(a, [(10, 8), (10, 9), (10, 10)], "ember", 0)
    dots(a, [(5, 5), (13, 14), (15, 4)], "golem", 3)


def megalodon_tooth(a):
    P(a, [(1, 3), (6, 1), (10, 3), (14, 1), (19, 3), (19, 7), (1, 7)], "fdark", 1)
    stroke(a, [(2, 3), (6, 2)], "fdark", 0)
    stroke(a, [(14, 2), (18, 3)], "fdark", 0)
    P(a, [(1, 8), (19, 8), (16, 12), (13, 16), (10, 19), (7, 16), (4, 12)], "golem", 1)
    P(a, [(3, 9), (10, 9), (10, 17), (7, 14)], "golem", 0)
    P(a, [(1, 7), (10, 9), (19, 7), (19, 8), (10, 11), (1, 8)], "fdark", 0)           # the band under the root
    for x, y in ((2, 10), (4, 13), (6, 15), (8, 17)):
        a.put(x, y, "golem", 3), a.put(20 - x, y, "golem", 3)


def basilisk_fang(a):
    P(a, [(3, 2), (10, 1), (13, 5), (6, 8), (2, 6)], "dscale", 1)                    # a scrap of jaw
    dots(a, [(4, 3), (7, 3), (9, 4), (5, 5), (11, 4)], "dscale", 0)
    P(a, [(5, 7), (13, 5), (16, 9), (17, 13), (15, 17), (15, 12), (12, 9), (8, 9)], "ivory", 1)
    stroke(a, [(7, 8), (12, 7), (15, 10), (16, 14)], "ivory", 0)
    stroke(a, [(5, 7), (13, 5)], "ivory", 3)
    stroke(a, [(11, 9), (14, 11), (15, 15)], "venom", 2)                             # the venom groove
    E(a, [14, 17, 16, 19], "venom", 1)                                              # and a drop of it
    a.put(14, 17, "venom", 0)


def fairy_amber(a):
    """A fantasy cousin of the amber, so it is listed with the gems and drawn at their size (17 x 17)."""
    E(a, [1, 1, 15, 15], "resin", 1)
    lit(a, a.mat == "resin", "resin", 8, 8, 8)
    for dx in (-1, 1):                                                              # two pairs of wings, pale
        P(a, [(8 + 2 * dx, 6), (8 + 6 * dx, 3), (8 + 6 * dx, 6), (8 + 4 * dx, 8)], "wing", 0)
        P(a, [(8 + 2 * dx, 9), (8 + 5 * dx, 10), (8 + 3 * dx, 12)], "wing", 0)
    E(a, [6, 2, 10, 6], "fdark", 3)                                                 # skull
    dots(a, [(7, 3), (8, 3), (9, 3), (8, 4)], "fbone", 0)
    stroke(a, [(8, 6), (8, 10)], "fdark", 3)                                         # spine, ribs, legs
    stroke(a, [(6, 8), (10, 8)], "fdark", 3)
    stroke(a, [(8, 10), (6, 14)], "fdark", 3)
    stroke(a, [(8, 10), (10, 13), (9, 14)], "fdark", 3)
    dots(a, [(3, 5), (4, 4)], "white", 0)


fairy_amber.size = 17


def horned_skull(a):
    P(a, [(4, 7), (5, 2), (10, 1), (15, 2), (16, 7), (13, 9), (7, 9)], "fbone", 2)     # the frill
    dots(a, [(6, 3), (10, 2), (14, 3)], "fbone", 3)
    P(a, [(6, 6), (14, 6), (14, 11), (12, 16), (10, 19), (8, 16), (6, 11)], "fbone", 1)
    for dx in (-1, 1):                                                              # the two long horns
        stroke(a, [(10 + 3 * dx, 9), (10 + 7 * dx, 6), (10 + 8 * dx, 2)], "ivory", 1, 2)
        a.put(10 + 8 * dx, 1, "ivory", 0)
        E(a, [10 + 3 * dx - 1, 9, 10 + 3 * dx + 1, 11], "ink", 1)
    P(a, [(9, 15), (10, 11), (11, 15)], "ivory", 0)                                  # the nose horn
    dots(a, [(9, 17), (11, 17)], "ink", 1)
    stroke(a, [(8, 8), (12, 8)], "fbone", 0)


def dragon_egg(a):
    for y in range(1, 18):
        t = (y - 10) / 9.0
        w = 7.0 * math.sqrt(max(0, 1 - t * t)) * (1 + 0.14 * t)
        a.fill(a.mask("rect", [int(round(10 - w)), y, int(round(10 + w)), y]), "dred", 1)
    lit(a, a.mat == "dred", "dred", 10, 10, 8)
    for j, y in enumerate((5, 8, 11, 14)):                                           # overlapping scales
        for x in range(2 + (j % 2) * 2, 19, 4):
            for ox, oy in ((0, 0), (1, 1), (2, 0)):
                if 0 <= x + ox < 21 and a.mat[y + oy, x + ox] == "dred":
                    a.tone[y + oy, x + ox] = 3 if y > 9 or x > 9 else 2
    dots(a, [(7, 4), (8, 3), (6, 6)], "gold", 0)
    E(a, [3, 16, 17, 19], "gold", 2)                                                # it rests on a few coins
    dots(a, [(4, 17), (5, 17), (8, 18), (9, 18), (13, 17), (14, 17)], "gold", 0)


def dragon_skull(a):
    for pts in ([(12, 6), (16, 2), (20, 2)], [(9, 5), (11, 2), (15, 0)]):            # horns swept back
        stroke(a, pts, "fdark", 1, 2)
    P(a, [(1, 11), (5, 8), (9, 4), (15, 5), (18, 9), (17, 13), (12, 13), (1, 14)], "fbone", 1)   # snout to the left, as she faces
    P(a, [(3, 17), (11, 15), (16, 13), (18, 15), (14, 19), (6, 19)], "fbone", 2)       # the jaw
    stroke(a, [(2, 11), (6, 8), (10, 5), (14, 5)], "fbone", 0)
    E(a, [10, 7, 14, 11], "ink", 1)                                                 # the eye socket
    dots(a, [(3, 11), (4, 11), (4, 10)], "ink", 1)                                   # the nostril
    for x in (3, 6, 9):                                                             # teeth, top and bottom
        P(a, [(x, 14), (x + 2, 14), (x + 1, 16)], "enamel", 0)
    for x in (5, 8, 11):
        a.put(x, 16, "enamel", 0)
    stroke(a, [(13, 12), (17, 11)], "fbone", 3)
    dots(a, [(17, 7), (18, 7), (19, 8)], "fdark", 1)


FOSSILS = [     # id, label, drawing
    ("trilobite", "Trilobite", trilobite),
    ("shark_tooth", "Shark tooth", shark_tooth),
    ("fern_print", "Fern print", fern_print),
    ("dino_tooth", "Dinosaur tooth", dino_tooth),
    ("coprolite", "Coprolite", coprolite),
    ("troll_tooth", "Troll tooth", troll_tooth),
    ("mermaid_scale", "Mermaid scale", mermaid_scale),
    ("raptor_claw", "Raptor claw", raptor_claw),
    ("dino_egg", "Dinosaur egg", dino_egg),
    ("kraken_beak", "Kraken beak", kraken_beak),
    ("griffin_claw", "Griffin claw", griffin_claw),
    ("serpent_spine", "Sea serpent backbone", serpent_spine),
    ("giant_knuckle", "Giant's knucklebone", giant_knuckle),
    ("wishing_paw", "Wishing paw", wishing_paw),
    ("mammoth_tusk", "Mammoth tusk", mammoth_tusk),
    ("unicorn_horn", "Unicorn horn", unicorn_horn),
    ("golem_heart", "Golem heart", golem_heart),
    ("megalodon_tooth", "Megalodon tooth", megalodon_tooth),
    ("basilisk_fang", "Basilisk fang", basilisk_fang),
    ("fairy_amber", "Fairy in amber", fairy_amber),
    ("horned_skull", "Horned dinosaur skull", horned_skull),
    ("dragon_egg", "Dragon egg", dragon_egg),
    ("dragon_skull", "Dragon skull", dragon_skull),
    ("clay_tablet", "Clay tablet", clay_tablet),
    ("rune_stone", "Rune stone", rune_stone),
    ("amphora", "Amphora", amphora),
    ("oil_lamp", "Oil lamp", oil_lamp),
    ("gold_mask", "Golden mask", gold_mask),
    ("cave_painting", "Cave painting", cave_painting),
    ("rosetta", "Rosetta Stone", rosetta),
    ("doubloon", "Cursed doubloon", doubloon),
]


def fossil_sheet(path):
    """The review sheet of every fossil, the three old ones first: enlarged, and at the game's size beside it."""
    old = [("Bone", draw_of("bone")), ("Small skull", draw_of("skull")), ("Ammonite", draw_of("ammonite"))]
    rows = old + [(label, draw_find(fn)) for _, label, fn in FOSSILS]
    cols, cw, ch = 6, 200, 170
    im = Image.new("RGBA", (cols * cw, (len(rows) + cols - 1) // cols * ch), (*rgb("3b4354"), 255))
    d = ImageDraw.Draw(im)
    for i, (label, px) in enumerate(rows):
        x, y = i % cols * cw, i // cols * ch
        im.alpha_composite(Image.fromarray(big(px, 6), "RGBA"), (x + 10, y + 8))
        im.alpha_composite(Image.fromarray(big(px, 2), "RGBA"), (x + 148, y + 92))
        d.text((x + 12, y + 146), label, fill=(240, 240, 240, 255))
    im.save(path)


def draw_of(id_):
    return dud([d[0] for d in DUDS].index(id_))


def sheet2(path):
    """The second review sheet: each thing large and at her size."""
    K, gap, label = 8, 28, 22
    blocks, labels = [], []
    y, width = gap, 0

    def row(title, items, per_row):
        nonlocal y, width
        labels.append((gap, y, title))
        y += label
        h = 0
        for i, (name, px) in enumerate(items):
            cell = px.shape[1] * K + 64
            cx = gap + (i % per_row) * cell
            cy = y + (i // per_row) * (px.shape[0] * K + label + 14)
            labels.append((cx, cy, name))
            blocks.append((big(px, K), cx, cy + label))
            blocks.append((big(px, 2), cx + px.shape[1] * K + 6, cy + label))
            width = max(width, cx + cell)
            h = px.shape[0] * K + label + 14
        y += ((len(items) + per_row - 1) // per_row) * h + gap

    row("PLUSHIES   (large, and at her size)", [(n, draw25(f)) for _, n, f in PLUSH], 4)
    row("TREASURE", [(n, draw21(f)) for _, n, f in TREASURE], 6)
    row("MORE JUNK", [(n, draw21(f)) for _, n, f in JUNK2], 6)
    row("RESOURCES", [(n, draw21(f)) for _, n, f in RESOURCES], 8)
    row("KEEPSAKES: stones, medallions, dungeon things", [(n, draw21(f)) for _, n, f in QUEST], 5)
    row("KEEPSAKES: platformer collectibles", [(n, draw_find(f)) for _, n, f in BANJO], 5)
    row("LOOT BOXES: closed and open", [(f"{n}{s}", draw25(f, open_=o)) for n, f in BOXES.items() for s, o in (("", False), (", open", True))], 4)
    for n, f in BOXES.items():
        row(f"{n}: the rarity shows on its trim", [(r, draw25(f, trim=m)) for r, m in RARITY_TRIM], 5)
    img = np.zeros((y, width + gap, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    for b, bx, by in blocks:
        over(img, b, bx, by)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for lx, ly, text in labels:
        d.text((lx, ly), text, fill=(236, 226, 207, 255))
    im.save(path)



# ---- weapons, for review (58 x 31, like the pickaxe: the point at the left, her hand at GRIP_NEAR, so each can be held) --------
M.update({
    "teal": ("b4fff4", "3cd8cc", "1f8a8c", "0f4a50"),
    "flesh": ("f0a090", "c45a4c", "7e2c2c", "3e1010"),
    "ice": ("f4fcff", "bfe6fa", "7ab6de", "3a6a9a"),
})


def L(a, pts, mat, tone=None, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


def clear(a, box):
    a.mat[a.mask("rect", box)] = ""


def flip(pts):
    """The same points mirrored about the grip row."""
    return [(x, 2 * CY - y) for x, y in pts]


def grip(a, mat="leather", x0=45, x1=53, wrap=None):
    R(a, [x0, CY - 1, x1, CY + 1], mat, 1)
    for x in range(x0, x1 + 1):
        a.put(x, CY - 1, mat, 0), a.put(x, CY + 1, mat, 2)
    if wrap:
        for x in range(x0 + 1, x1, 2):
            a.put(x, CY, wrap, 1), a.put(x, CY - 1, wrap, 0)


def w_crowbar(a):
    L(a, [(13, CY), (53, CY)], "red", 1, 3)
    for x in range(13, 54):
        a.put(x, CY - 1, "red", 0), a.put(x, CY + 1, "red", 2)
    L(a, [(13, CY), (8, CY - 2), (6, CY - 7), (9, CY - 11)], "red", 1, 3)             # the hook
    P(a, [(9, CY - 12), (14, CY - 13), (14, CY - 11), (10, CY - 9)], "tin", 1)         # its split claw, worn bright
    a.put(12, CY - 12, "ink", 1), a.put(14, CY - 13, "tin", 0)
    P(a, [(53, CY - 1), (57, CY + 1), (57, CY + 2), (53, CY + 1)], "tin", 1)           # the chisel end
    for x in (22, 31, 40):
        a.put(x, CY, "red", 2)


def w_portal_gun(a):
    """The hole gun, after the handheld portal device: a white egg of a shell behind, a glass tube glowing blue, a black stepped
    barrel with two jointed black prongs hooked toward the front, a black cable looping over the top. The bore is the row CY."""
    R(a, [24, CY - 3, 32, CY + 2], "glass")                                            # the tube between barrel and shell
    R(a, [25, CY - 2, 32, CY + 1], "blue", 0)                                          # its blue glow
    for x in range(25, 32):
        a.put(x, CY, "white", 0)
    P(a, [(44, CY + 4), (50, CY + 4), (52, CY + 11), (47, CY + 11)], "black", 1)       # the hand grip
    E(a, [31, CY - 8, 55, CY + 7], "plush")                                            # the white egg of a shell
    R(a, [31, CY - 4, 32, CY + 3], "black", 2)                                         # the dark socket the tube goes into
    a.put(36, CY - 7, "white", 0), a.put(37, CY - 7, "white", 0)                       # a glint on the shell
    P(a, [(18, CY + 4), (31, CY + 4), (32, CY + 9), (25, CY + 9)], "plush")            # the white plate under the barrel
    a.put(25, CY + 6, "black", 1), a.put(26, CY + 6, "black", 2), a.put(25, CY + 7, "black", 2)   # its little ring mark
    R(a, [19, CY - 6, 26, CY + 5], "black", 1)                                         # the wide ring of the barrel
    R(a, [12, CY - 5, 18, CY + 4], "black", 1)                                         # the narrower front step
    for x in range(12, 27):
        a.put(x, CY - 5 if x < 19 else CY - 6, "black", 0)
    for y in range(CY - 6, CY + 6):
        a.put(19, y, "black", 2)                                                       # the seam between the steps
    E(a, [11, CY - 3, 15, CY + 2], "blue", 0)                                          # the glow in the barrel's mouth
    a.put(12, CY - 1, "white", 0), a.put(12, CY, "white", 0)
    for pts, hook in (([(23, CY - 7), (20, CY - 12), (11, CY - 13)], [(11, CY - 13), (8, CY - 10)]),
                      ([(23, CY + 6), (20, CY + 10), (10, CY + 11)], [(10, CY + 11), (7, CY + 8)])):
        L(a, pts, "black", 1)                                                          # a jointed prong
        L(a, hook, "black", 1)                                                         # and its hooked end
        a.put(pts[0][0], pts[0][1], "black", 3)                                        # the pivot where it is fastened
    L(a, [(27, CY - 7), (28, CY - 11), (33, CY - 12), (36, CY - 8)], "black", 2)       # the cable over the top


def w_gravity_gun(a):
    """The junk flinger, after the zero-point energy field manipulator: a ring with a glowing core at the front, three long
    claws with brass tips splayed round it, the barred orange cell, the dark hex housing, the grey drum and black handle behind.
    The bore is the row CY (the middle claw's tip is the muzzle)."""
    P(a, [(45, CY + 4), (51, CY + 4), (53, CY + 11), (48, CY + 11)], "black", 1)       # the hand grip
    R(a, [50, CY - 3, 56, CY + 2], "black", 1)                                         # the black barrel pointing back
    for x in range(50, 57):
        a.put(x, CY - 3, "black", 0)
    R(a, [44, CY - 6, 51, CY + 5], "tin", 1)                                           # the grey drum
    for y in range(CY - 6, CY + 6):
        a.put(44, y, "tin", 2)
    P(a, [(35, CY - 9), (45, CY - 9), (47, CY - 6), (47, CY + 6), (45, CY + 9), (35, CY + 9)], "dgrey", 1)   # the dark hex housing
    for x in range(35, 46):
        a.put(x, CY - 9, "dgrey", 0), a.put(x, CY + 9, "dgrey", 3)
    R(a, [22, CY - 7, 37, CY + 7], "orange")                                           # the glowing cell
    for y in (CY - 5, CY - 2, CY + 1, CY + 4):
        R(a, [22, y, 37, y], "black", 1)                                               # its bars
    for y in (CY - 4, CY - 1, CY + 2):
        R(a, [23, y, 36, y], "gold", 0)                                                # the glow between them
        R(a, [23, y + 1, 36, y + 1], "orange", 1)
    R(a, [21, CY - 8, 22, CY + 8], "black", 1)                                         # the cell's end caps
    R(a, [37, CY - 8, 38, CY + 8], "dgrey", 2)
    E(a, [12, CY - 9, 25, CY + 9], "dgrey", 1)                                         # the front ring
    E(a, [14, CY - 7, 23, CY + 7], "black", 1)
    E(a, [15, CY - 5, 22, CY + 5], "orange")                                           # the glowing core
    E(a, [16, CY - 3, 21, CY + 3], "gold", 0)
    a.put(17, CY - 1, "white", 0), a.put(18, CY - 1, "white", 0)
    for pts, tip in (([(17, CY - 9), (13, CY - 13), (6, CY - 11)], [(3, CY - 9), (4, CY - 10), (5, CY - 11)]),
                     ([(17, CY + 9), (13, CY + 13), (6, CY + 11)], [(3, CY + 9), (4, CY + 10), (5, CY + 11)]),
                     ([(14, CY), (8, CY)], [(5, CY), (6, CY), (7, CY)])):
        L(a, pts, "dgrey", 1)                                                          # a long claw
        for x, y in tip:
            a.put(x, y, "gold", 1)                                                     # with its brass tip


# ---- the foam guns: blue shells, orange tips, the grip below and the bore along the row GUN_BORE (the game fires along it) ----

GUN_BORE = {"w_portal_gun": CY, "w_gravity_gun": CY, "w_foam_pistol": 11, "w_foam_burst": 13, "w_foam_dmr": 15, "w_foam_shotgun": 14}


def w_foam_pistol(a):
    B = GUN_BORE["w_foam_pistol"]
    R(a, [2, B - 3, 5, B + 2], "orange")                                               # the muzzle tip
    R(a, [6, B - 3, 15, B + 2], "blue")                                                # the short barrel
    R(a, [8, B + 3, 15, B + 4], "blue")                                                # and the lug under it
    R(a, [15, B - 7, 28, B + 6], "orange")                                             # the drum
    for x in (18, 22, 26):
        for y in range(B - 6, B + 6):
            a.put(x, y, "orange", 2)
    for y in (B - 4, B - 1, B + 2):
        a.put(16, y, "plush", 0), a.put(17, y, "orange", 3)                            # darts waiting in the chambers
    R(a, [28, B - 5, 42, B + 4], "blue")                                               # the body
    for x in range(29, 41):
        a.put(x, B - 1, "plush", 1)                                                    # the white stripe
    R(a, [40, B - 7, 44, B - 5], "blue")                                               # the hammer
    L(a, [(30, B + 5), (33, B + 9), (37, B + 9), (37, B + 5)], "dgrey", 1, 1)          # trigger guard
    P(a, [(36, B + 4), (44, B + 4), (46, B + 13), (38, B + 13)], "black", 1)           # the grip
    for y in range(B + 6, B + 12):
        a.put(41, y, "dgrey", 1), a.put(42, y, "dgrey", 1)
    a.put(41, B + 5, "plush", 0), a.put(42, B + 5, "plush", 0)                         # the little crest on the grip


def w_foam_burst(a):
    B = GUN_BORE["w_foam_burst"]
    R(a, [2, B - 5, 7, B + 3], "orange")                                               # the muzzle cap
    R(a, [7, B - 4, 40, B + 3], "blue")                                                # the shroud
    for x in range(12, 38, 5):
        R(a, [x, B - 3, x + 2, B - 2], "blue", 3)                                      # vents
    for x in range(9, 39):
        a.put(x, B + 1, "plush", 1)                                                    # the white lower stripe
    R(a, [27, B + 4, 31, B + 12], "orange")                                            # the foregrip
    for y in range(B + 6, B + 12, 2):
        for x in (28, 29, 30):
            a.put(x, y, "orange", 2)
    R(a, [40, B - 6, 64, B + 5], "blue")                                               # the body
    R(a, [40, B - 8, 58, B - 7], "dgrey")                                              # the top rail
    P(a, [(52, B - 3), (60, B - 3), (60, B + 2), (55, B + 2)], "plush", 1)             # the white panel
    R(a, [45, B - 10, 48, B - 8], "orange")                                            # the charging knob
    R(a, [46, B + 5, 53, B + 17], "orange", 0)                                         # the clear magazine
    for y in range(B + 7, B + 16, 3):
        R(a, [47, y, 52, y + 1], "plush", 1)                                           # darts stacked in it
    L(a, [(55, B + 6), (57, B + 10), (60, B + 10), (60, B + 6)], "dgrey", 1, 1)        # trigger guard
    P(a, [(58, B + 5), (65, B + 5), (68, B + 16), (60, B + 16)], "black", 1)           # the pistol grip
    a.put(63, B + 6, "plush", 0), a.put(64, B + 6, "plush", 0)
    R(a, [64, B - 4, 82, B - 2], "blue")                                               # the stock: a bar over
    L(a, [(65, B + 4), (81, B + 11)], "orange", 1, 1)                                  # and a strut under
    R(a, [81, B - 4, 83, B + 12], "dgrey")                                             # the butt pad


def w_foam_dmr(a):
    B = GUN_BORE["w_foam_dmr"]
    R(a, [2, B - 4, 12, B + 3], "orange")                                              # the muzzle cap
    for y in (B - 2, B + 1):
        a.put(5, y, "orange", 3), a.put(8, y, "orange", 3)                             # its slots
    R(a, [12, B - 3, 58, B + 2], "blue")                                               # the long barrel shroud
    R(a, [20, B - 5, 34, B - 4], "orange")                                             # rail pieces
    R(a, [40, B + 3, 52, B + 4], "orange")
    for x in range(14, 56):
        if x % 6 < 3:
            a.put(x, B, "plush", 1)                                                    # a dashed white line
    R(a, [56, B - 5, 86, B + 5], "blue")                                               # the receiver
    P(a, [(60, B - 3), (68, B - 3), (72, B + 1), (64, B + 1)], "citrine", 1)           # the yellow chevron panel
    R(a, [62, B - 9, 67, B - 6], "orange")                                             # the cocking knob
    L(a, [(75, B - 6), (75, B - 10)], "orange", 1, 1)                                  # the peep sight
    R(a, [73, B - 12, 77, B - 10], "orange")
    R(a, [64, B + 5, 72, B + 13], "orange")                                            # the magazine
    for y in range(B + 7, B + 13, 3):
        R(a, [65, y, 71, y], "orange", 3)
    L(a, [(77, B + 6), (79, B + 10), (83, B + 10), (83, B + 6)], "dgrey", 1, 1)        # trigger guard
    P(a, [(78, B + 5), (85, B + 5), (88, B + 16), (80, B + 16)], "black", 1)           # the grip
    P(a, [(86, B - 4), (112, B - 4), (112, B + 9), (104, B + 9), (94, B + 4), (86, B + 4)], "blue", 1)   # the thumbhole stock
    for x in range(87, 112):
        a.put(x, B - 4, "blue", 0)
    clear(a, [92, B - 1, 100, B + 2])                                                  # the thumbhole
    R(a, [110, B - 5, 112, B + 10], "dgrey")                                           # the butt pad


def w_foam_shotgun(a):
    B = GUN_BORE["w_foam_shotgun"]
    R(a, [2, B - 4, 6, B + 2], "orange")                                               # the muzzle ring
    a.put(7, B - 5, "orange", 0), a.put(8, B - 5, "orange", 1)                         # the bead sight
    R(a, [6, B - 3, 60, B + 1], "blue")                                                # the barrel
    R(a, [6, B + 2, 56, B + 4], "dgrey")                                               # the tube under it
    R(a, [26, B + 2, 46, B + 8], "orange")                                             # the pump slide
    for x in range(28, 46, 3):
        for y in range(B + 3, B + 8):
            a.put(x, y, "orange", 2)
    R(a, [58, B - 5, 76, B + 5], "blue")                                               # the receiver
    for x in range(59, 75):
        if x % 4:
            a.put(x, B - 1, "plush", 1)                                                # a white dashed stripe
    R(a, [64, B - 4, 70, B - 3], "black", 1)                                           # the ejection port
    R(a, [60, B + 6, 74, B + 9], "orange")                                             # the shell carrier
    for x in (62, 66, 70):
        a.put(x, B + 7, "garnet", 1), a.put(x + 1, B + 7, "plush", 0)                  # three red shells
    L(a, [(66, B + 6), (68, B + 10), (71, B + 10), (71, B + 6)], "dgrey", 1, 1)        # trigger guard
    P(a, [(70, B + 5), (77, B + 5), (79, B + 15), (72, B + 15)], "black", 1)           # the pistol grip
    P(a, [(76, B - 4), (92, B - 3), (92, B + 9), (76, B + 3)], "blue", 1)              # the stock
    for x in range(77, 92):
        a.put(x, B - 3, "blue", 0)
    R(a, [90, B - 4, 92, B + 10], "dgrey")                                             # the butt pad


M.update({
    "indigo": ("a99cf4", "5f50c4", "3b3090", "1a144a"),
    "esteel": ("d8cdbb", "a09280", "5e5344", "2e2620"),               # the living sword: steel a half step darker, sinew, what is between it, horn, eye
    "gore": ("f28a78", "c6463e", "8c2432", "420c1e"),
    "hollow": ("6a3560", "46203f", "2e142e", "1a0a1c"),
    "hornplate": ("cdb894", "8c745a", "5a463a", "281c18"),
    "eyeball": ("fff4d0", "d8b488", "a87858", "420c1e"),
    "wsteel": ("f4ecdc", "bcae98", "80735f", "3a3228"),
    "bsteel": ("dcefff", "7fa2d8", "46639c", "1c2a52"),
    "olive": ("c4ae64", "8f7a3a", "5e4e22", "2e2610"),
    "light": ("ffffff", "c4ecff", "5fb4ff", "2a62c8"),
})


def hbar(a, x0, x1, c, half, mat, wrap=None, every=2):
    """A level bar (a grip, a shaft): lit along the top, shaded along the bottom; wrap = the colour of a binding wound round it."""
    R(a, [x0, c - half, x1, c + half], mat, 1)
    for x in range(x0, x1 + 1):
        a.put(x, c - half, mat, 0), a.put(x, c + half, mat, 2)
    if wrap:
        for x in range(x0 + 1, x1, every):
            a.put(x, c, wrap, 1), a.put(x, c - half, wrap, 0)


def vflip(pts, c):
    return [(x, 2 * c - y) for x, y in pts]


def w_key_eye(a):
    """The watching one, in grey steel and black: two flat barbed shafts with a slot between them, a blue cat's eye at the
    tip under two upswept horns, three hooked claws for teeth, a head of curling horns above the grip, a long guard of
    spiked wings."""
    c = a.h // 2
    for s in (-1, 1):
        for x0 in (22, 31, 40):
            P(a, [(x0, c + s * 5), (x0 + 3, c + s * 8), (x0 + 4, c + s * 5)], "dgrey", 0 if s < 0 else 2)     # the barbs, raked back
        R(a, [13, c + s * 4 - 1, 47, c + s * 4 + 1], "dgrey", 1)                       # a shaft
        for x in range(13, 48):
            a.put(x, c + s * 4 - 1, "tin", 0 if s < 0 else 1), a.put(x, c + s * 4 + 1, "black", 1)
            if x % 6 < 2:
                a.put(x, c + s * 4, "tin", 1)                                          # the silver twisting along it
    for x0 in (3, 10, 17):
        P(a, [(x0, c + 6), (x0, c + 11), (x0 + 4, c + 15), (x0 + 2, c + 10), (x0 + 3, c + 6)], "dgrey", 1)   # the claws
        a.put(x0 + 4, c + 15, "tin", 0), a.put(x0, c + 8, "tin", 0)
    for pts in ([(7, c - 6), (4, c - 13), (11, c - 7)], [(13, c - 6), (19, c - 12), (17, c - 5)]):
        P(a, pts, "dgrey", 0)                                                          # the horns over the eye
        L(a, [pts[0], pts[1]], "tin", 0)
    P(a, [(2, c), (6, c - 6), (16, c - 6), (20, c + 5), (20, c + 7), (3, c + 7), (5, c + 3)], "dgrey", 1)     # the head
    L(a, [(4, c + 5), (19, c + 5)], "tin", 1)
    E(a, [6, c - 4, 14, c + 4], "tin")                                                 # the eye in its ring
    E(a, [7, c - 3, 13, c + 3], "topaz")
    for y in range(c - 2, c + 3):
        a.put(10, y, "black", 1)
    a.put(8, c - 1, "white", 0)
    E(a, [52, c - 8, 73, c + 8], "black")                                              # the guard: a long loop of spiked wings
    for pts in ([(56, c - 6), (53, c - 12), (60, c - 7)], [(63, c - 7), (67, c - 13), (68, c - 6)], [(70, c - 4), (76, c - 8), (72, c - 1)]):
        P(a, pts, "black", 1), P(a, vflip(pts, c), "black", 1)
        a.put(pts[1][0], pts[1][1], "tin", 0), a.put(pts[1][0], 2 * c - pts[1][1], "tin", 1)
    a.mat[a.mask("ellipse", [55, c - 5, 70, c + 5])] = ""
    for i in range(40):
        t = i / 40 * 2 * math.pi
        if abs(math.sin(t)) > 0.3:
            a.put(int(round(62.5 + 9.3 * math.cos(t))), int(round(c + 6.6 * math.sin(t))), "dgrey", 0 if math.sin(t) < 0 else 1)
    hbar(a, 52, 72, c, 1, "black", "tin", 2)                                           # the striped grip
    for pts in ([(48, c - 3), (45, c - 8), (41, c - 10)], [(50, c - 3), (51, c - 9), (55, c - 12)], [(47, c - 2), (43, c - 5), (40, c - 5)]):
        L(a, pts, "tin", 0), L(a, vflip(pts, c), "tin", 1)                             # the curling horns
    R(a, [46, c - 3, 51, c + 3], "dgrey", 1)                                           # and the face they grow from
    P(a, [(46, c - 2), (43, c), (46, c + 2)], "dgrey", 0)
    a.put(48, c - 1, "topaz", 0), a.put(48, c + 1, "topaz", 0)


def key_guard(a, c, guard):
    """The key swords' hand guard: a small frame right round the grip, hardly taller than her fist."""
    R(a, [45, c - 5, 56, c + 5], guard, 1)
    for x in range(45, 57):
        a.put(x, c - 5, guard, 0), a.put(x, c + 5, guard, 2), a.put(x, c + 4, guard, 2)
    clear(a, [47, c - 3, 54, c + 3])
    for x, y in ((45, c - 5), (56, c - 5), (45, c + 5), (56, c + 5)):
        a.mat[y, x] = ""


def w_key_gold(a):
    """The plain one: silver shaft, golden guard, a crown for its teeth."""
    c = CY
    hbar(a, 5, 44, c, 1, "iron")
    R(a, [43, c - 2, 44, c + 2], "blue", 1)
    a.put(43, c - 2, "blue", 0), a.put(44, c - 2, "blue", 0)
    key_guard(a, c, "gold")
    hbar(a, 47, 54, c, 1, "black")
    R(a, [5, c + 2, 12, c + 7], "iron", 1)                                             # the teeth: a block with a crown cut into it
    for x in (7, 10):
        clear(a, [x, c + 6, x, c + 7])
    a.put(8, c + 4, "iron", 2), a.put(9, c + 4, "iron", 2)
    for y in range(c + 2, c + 8):
        a.put(5, y, "iron", 0)


def w_key_white(a):
    """The white one: wings for a guard, a star at the tip."""
    c = CY
    hbar(a, 11, 44, c, 1, "ice")
    for x in range(14, 42, 4):
        a.put(x, c, "blue", 0)
    wing = [(45, c - 1), (44, c - 6), (48, c - 4), (51, c - 7), (54, c - 4), (56, c - 2), (56, c - 1)]
    P(a, wing, "plush")
    P(a, vflip(wing, c), "plush")
    for x, y in ((47, c - 4), (51, c - 5), (54, c - 3)):
        a.put(x, y, "plush", 2), a.put(x, 2 * c - y, "plush", 2)
    clear(a, [47, c - 3, 54, c + 3])
    hbar(a, 46, 55, c, 1, "blue")
    R(a, [55, c - 3, 56, c + 3], "plush", 1)
    P(a, [(3, c), (7, c - 2), (8, c - 6), (10, c - 2), (14, c), (10, c + 2), (8, c + 6), (7, c + 2)], "gold")       # the star
    a.put(8, c, "white", 0), a.put(8, c - 1, "white", 0)
    P(a, [(9, c + 3), (13, c + 3), (13, c + 8), (11, c + 6), (9, c + 8)], "ice", 1)                                 # its tooth


def w_key_black(a):
    """The black one: a broad flat blade with a chain running down a slot in it, a spiked finial, a square frame with a
    crown in it for teeth, a purple stone set in gold above the grip, a guard of two bat's wings."""
    c = a.h // 2
    R(a, [6, c + 3, 22, c + 19], "black", 1)                                           # the teeth: a square frame,
    for cx, cy, dx, dy in ((6, c + 19, -1, 1), (22, c + 19, 1, 1), (6, c + 4, -1, -0.4), (22, c + 6, 1, -0.2)):
        P(a, [(cx - dx * 3, cy), (cx + dx * 5, cy + dy * 5), (cx, cy - dy * 3 if dy > 0 else cy + 3)], "black", 1)      # a long thorn on each corner,
        a.put(int(cx + dx * 5), int(cy + dy * 5), "dgrey", 0)
    for pts in ([(12, c + 19), (14, c + 22), (16, c + 19)], [(6, c + 9), (2, c + 11), (6, c + 13)], [(22, c + 10), (26, c + 12), (22, c + 14)]):
        P(a, pts, "black", 2)                                                          # a short one on each side,
    clear(a, [9, c + 11, 19, c + 16])                                                  # and a crown cut right through it
    for x0, top in ((9, c + 7), (13, c + 6), (17, c + 7)):
        clear(a, [x0, top, x0 + 2, c + 11])
    for x in range(6, 23):
        a.put(x, c + 3, "dgrey", 0)
    P(a, [(1, c), (6, c - 4), (10, c - 3), (10, c + 3), (6, c + 4)], "dgrey", 1)       # the finial
    a.put(2, c, "tin", 0), a.put(5, c - 5, "tin", 0), a.put(5, c + 5, "tin", 1), a.put(6, c - 2, "tin", 0)
    P(a, [(9, c - 3), (50, c - 5), (50, c + 5), (9, c + 3)], "black", 1)               # the blade
    for x in range(9, 51):
        ys = column(a, x, "black")
        ys = [y for y in ys if abs(y - c) <= 5]
        a.put(x, ys[0], "dgrey", 0), a.put(x, ys[-1], "black", 2)
    for x in range(13, 48):
        a.put(x, c - 1, "black", 2), a.put(x, c + 1, "black", 2)                       # the slot
        k = (x - 13) % 5
        a.put(x, c, "tin" if k in (1, 2, 3) else "dgrey", 0 if k == 2 else 1)          # and the chain in it
        if k in (1, 3):
            a.put(x, c - 1, "dgrey", 0), a.put(x, c + 1, "dgrey", 1)
    P(a, [(48, c), (53, c - 5), (58, c), (53, c + 5)], "gold")                         # the stone in its setting
    P(a, [(50, c), (53, c - 3), (56, c), (53, c + 3)], "amethyst")
    a.put(52, c - 1, "white", 0)
    arc = [(57, c - 3), (60, c - 9), (66, c - 10), (72, c - 7), (75, c - 2)]
    for s in (1, -1):
        pts = arc if s > 0 else vflip(arc, c)
        L(a, pts, "black", 1, 2)                                                       # the guard: a wing's arm,
        for base, tip in (((60, 9), (57, 14)), ((68, 9), (73, 14))):
            P(a, [(base[0] - 1, c - s * base[1]), (tip[0], c - s * tip[1]), (base[0] + 3, c - s * base[1])], "black", 1)   # its claws outward
        for x0 in (63, 69):
            P(a, [(x0 - 2, c - s * 8), (x0, c - s * 5), (x0 + 2, c - s * 8)], "black", 2)        # and its skin's points inward
        L(a, [(61, c - s * 10), (66, c - s * 11)], "dgrey", 0)
    hbar(a, 58, 75, c, 1, "dgrey", "tin", 3)
    R(a, [76, c - 1, 77, c + 1], "black", 1)


def w_hero_sword(a):
    """The sword that waits in a stone: a long slim blade with a wider base, a winged guard, a grip bound in green."""
    c = a.h // 2
    P(a, [(2, c), (7, c - 2), (34, c - 2), (34, c + 2), (7, c + 2)], "iron", 1)
    for x in range(7, 35):
        a.put(x, c - 2, "white", 0), a.put(x, c - 1, "iron", 0), a.put(x, c, "iron", 1), a.put(x, c + 1, "iron", 2), a.put(x, c + 2, "iron", 1)
    for x in range(3, 7):
        a.put(x, c, "iron", 0)
    P(a, [(32, c - 2), (34, c - 3), (40, c - 3), (40, c + 3), (34, c + 3), (32, c + 2)], "iron", 1)      # the wider base
    for x in range(34, 41):
        a.put(x, c - 3, "white", 0), a.put(x, c + 3, "iron", 2)
    for x, y in ((36, c - 1), (37, c), (36, c + 1), (38, c - 1), (38, c + 1)):
        a.put(x, y, "iron", 2)                                                         # the mark cut into it
    a.put(40, c - 3, "gold", 1), a.put(40, c + 3, "gold", 2), a.put(39, c - 3, "gold", 0), a.put(39, c + 3, "gold", 1)
    wing = [(41, c - 3), (46, c - 3), (46, c - 7), (43, c - 10), (38, c - 11), (41, c - 7)]
    P(a, wing, "indigo", 1)
    P(a, vflip(wing, c), "indigo", 1)
    for x, y in ((39, c - 11), (40, c - 10), (41, c - 9), (42, c - 7)):
        a.put(x, y, "indigo", 0), a.put(x, 2 * c - y, "indigo", 0)
    for x, y in ((44, c - 8), (44, c - 6), (45, c - 5), (43, c - 5)):
        a.put(x, y, "indigo", 2), a.put(x, 2 * c - y, "indigo", 2)                     # feathers
    R(a, [41, c - 3, 46, c + 3], "indigo", 1)
    for x in range(41, 47):
        a.put(x, c - 3, "indigo", 0), a.put(x, c + 3, "indigo", 2)
    a.put(43, c - 1, "gold", 0), a.put(42, c, "gold", 1), a.put(43, c, "gold", 0), a.put(44, c, "gold", 1), a.put(43, c + 1, "gold", 2)
    hbar(a, 47, 57, c, 1, "indigo")
    for x in range(48, 57):
        a.put(x, c - 1 + (x % 3), "green", 0 if x % 3 == 0 else 1)                     # the criss-cross binding
    R(a, [58, c - 2, 59, c + 2], "indigo", 1)
    P(a, [(60, c - 2), (63, c), (60, c + 2)], "indigo")


def w_spirit_sword(a):
    """Its opposite: a blade of blue crystal steel, a crest of crystal feathers round a round gem."""
    c = a.h // 2
    P(a, [(2, c), (8, c - 3), (38, c - 5), (42, c - 5), (42, c + 5), (38, c + 5), (8, c + 3)], "bsteel", 1)
    for x in range(3, 43):
        ys = [y for y in range(a.h) if a.mat[y, x] == "bsteel"]
        a.put(x, min(ys), "white", 0), a.put(x, max(ys), "ice", 1)
        if len(ys) > 4:
            a.put(x, min(ys) + 1, "bsteel", 0), a.put(x, max(ys) - 1, "bsteel", 2)
    for x in range(9, 41):
        a.put(x, c, "bsteel", 2)                                                       # the fuller
    for x in (16, 17, 27, 28):
        a.put(x, c - 2, "white", 0)
    for pts, tone in (([(42, c - 3), (40, c - 9), (44, c - 6)], 0), ([(43, c - 3), (45, c - 12), (47, c - 6)], 1), ([(45, c - 3), (50, c - 13), (50, c - 5)], 0)):
        P(a, pts, "ice", tone)                                                         # the feathers
        P(a, vflip(pts, c), "ice", min(2, tone + 1))
    for pts in ([(41, c - 5), (37, c - 8), (40, c - 4)],):
        P(a, pts, "ice", 1)
        P(a, vflip(pts, c), "ice", 2)
    E(a, [41, c - 3, 47, c + 3], "sapphire")
    a.put(43, c - 2, "white", 0), a.put(42, c - 1, "white", 0)
    hbar(a, 48, 58, c, 1, "bsteel")
    for x in (51, 55):
        R(a, [x, c - 2, x, c + 2], "ice", 1)
    P(a, [(59, c - 3), (64, c), (59, c + 3)], "ice")


def sword_of_light(a, on):
    """A red frame with a ring of glass in it, its grip in line with its back. Asleep it is a blunt red slab; awake the frame
    opens and a blade of light stands out of it."""
    c, o = a.h // 2 - 4, 50
    q = c + 4                                                                          # the frame's middle row; the grip is above it
    d = 2 if on else 0
    P(a, [(o + 9, q - 6 - d), (o + 36, q - 6 - d), (o + 36, q - d), (o + 5, q - d)], "red", 1)
    P(a, [(o + 5, q + 1 + d), (o + 36, q + 1 + d), (o + 36, q + 6 + d), (o + 2, q + 6 + d)], "red", 1)
    for x in range(o + 9, o + 37):
        a.put(x, q - 6 - d, "red", 0), a.put(x, q - 5 - d, "ice", 0)                    # the pale trim
        a.put(x, q + 5 + d, "ice", 0), a.put(x, q + 6 + d, "red", 2)
    for x0 in (o + 13, o + 23):
        R(a, [x0, q - 3 - d, x0 + 5, q - 2 - d], "dgrey", 2)                           # the slits
        a.put(x0, q - 3 - d, "dgrey", 0)
    L(a, [(o + 20, q + 1 + d), (o + 22, q + 4 + d)], "red", 2)
    if on:
        P(a, [(1, q), (8, q - 3), (22, q - 5), (o - 8, q - 6), (o + 2, q - 4), (o + 6, q - 1), (o + 36, q - 1), (o + 36, q + 2), (o + 6, q + 2), (o + 2, q + 5), (o - 8, q + 7), (22, q + 6), (8, q + 4)], "light", 1)
        for x in range(1, o + 37):
            ys = [y for y in range(a.h) if a.mat[y, x] == "light"]
            a.put(x, min(ys), "light", 2), a.put(x, max(ys), "light", 2)
            if len(ys) > 6:
                a.put(x, ys[1], "light", 2), a.put(x, ys[-2], "light", 2)             # the flame's blue rim
            for y in ys[1:-1]:
                if abs(y - (q + 0.5)) < (1 if x > o else max(1, len(ys) / 2 - 3)):
                    a.put(x, y, "white", 0)
    E(a, [o + 34, q - 8, o + 50, q + 8], "red")                                        # the ring
    E(a, [o + 37, q - 5, o + 47, q + 5], "light" if on else "black", 1)
    for i in range(36):
        t = i / 36 * 2 * math.pi
        a.put(int(round(o + 42 + 5.6 * math.cos(t))), int(round(q + 5.6 * math.sin(t))), "white" if on else "ice", 0)
    if on:
        for x, y in ((o + 41, q - 1), (o + 43, q - 1), (o + 42, q), (o + 41, q + 1), (o + 43, q + 1)):
            a.put(x, y, "light", 2)                                                    # the sign in the glass
    else:
        a.put(o + 39, q - 2, "dgrey", 0), a.put(o + 40, q - 3, "dgrey", 0), a.put(o + 41, q - 3, "dgrey", 1)
    P(a, [(o + 46, q + 4), (o + 58, q + 4), (o + 62, q), (o + 63, q + 1), (o + 59, q + 6), (o + 46, q + 6)], "red", 1)      # the bar below the grip
    for x in range(o + 50, o + 59):
        a.put(x, q + 4, "ice", 0)
    hbar(a, o + 48, o + 65, c, 1, "red")
    for x in range(o + 52, o + 64, 3):
        a.put(x, c, "red", 2)
    E(a, [o + 63, c - 3, o + 69, c + 3], "red")                                        # the ring at the end
    clear(a, [o + 65, c - 1, o + 67, c + 1])


def w_light_off(a):
    sword_of_light(a, False)


def w_light_on(a):
    sword_of_light(a, True)


def w_gunblade(a):
    """A sword with a revolver for a hilt: a long single edge with a swept-up point, a cylinder, a pistol grip."""
    c = a.h // 2
    P(a, [(1, c - 6), (4, c - 3), (9, c), (17, c + 2), (46, c + 2), (46, c - 4), (12, c - 4), (7, c - 5)], "iron", 1)
    for x in range(12, 47):
        a.put(x, c - 4, "iron", 2)
    for x in range(17, 47):
        a.put(x, c + 1, "iron", 0), a.put(x, c + 2, "white", 0)
    L(a, [(1, c - 6), (4, c - 3), (9, c), (17, c + 2)], "white", 0)                    # the edge sweeps up to the point
    L(a, [(3, c - 5), (7, c - 2), (12, c)], "iron", 0)
    for x in range(12, 44):
        a.put(x, c - 2, "iron", 0)                                                     # the fuller
    for x, y in ((30, c - 1), (31, c - 2), (32, c - 1), (33, c - 2), (34, c - 1), (35, c - 1), (32, c), (34, c), (36, c - 2)):
        a.put(x, y, "iron", 2)                                                         # the beast engraved on it
    R(a, [46, c - 5, 58, c + 3], "dgrey", 1)                                           # the frame
    for x in range(46, 59):
        a.put(x, c - 5, "dgrey", 0), a.put(x, c + 3, "dgrey", 2)
    E(a, [47, c - 4, 55, c + 4], "tin")                                                # the cylinder
    for y in (c - 2, c + 1):
        R(a, [49, y, 53, y], "tin", 2)
    P(a, [(57, c - 5), (60, c - 8), (60, c - 4)], "dgrey", 0)                          # the hammer
    L(a, [(50, c + 5), (51, c + 8), (56, c + 8), (57, c + 4)], "tin", 1)               # the trigger guard
    a.put(54, c + 5, "black", 1), a.put(54, c + 6, "black", 1)
    P(a, [(57, c + 1), (63, c + 1), (68, c + 11), (63, c + 12)], "black", 1)           # the grip
    for k in range(5):
        a.put(59 + k, c + 3 + 2 * k, "black", 0)
    R(a, [64, c + 12, 68, c + 12], "tin", 1)                                           # the butt cap; a chain hangs from it (HANGING)
    a.put(64, c + 12, "tin", 0)


def w_forest_sword(a):
    """A child's first sword: a short pale blade, a broad curved guard with a red stone, a thick woven grip."""
    c = a.h // 2
    P(a, [(2, c), (6, c - 3), (22, c - 3), (22, c + 3), (6, c + 3)], "ice", 1)
    for x in range(6, 23):
        a.put(x, c - 3, "white", 0), a.put(x, c - 2, "ice", 0), a.put(x, c + 2, "ice", 2), a.put(x, c + 3, "ice", 2)
    L(a, [(3, c), (21, c)], "white", 0)
    guard = [(22, c - 8), (26, c - 7), (28, c - 3), (28, c + 3), (26, c + 7), (22, c + 8), (24, c + 3), (24, c - 3)]
    P(a, guard, "olive")
    for x, y in ((23, c - 6), (25, c - 4), (23, c + 6), (25, c + 4)):
        a.put(x, y, "olive", 2)                                                        # studs
    a.put(26, c - 1, "gold", 0), a.put(26, c + 1, "gold", 1), a.put(25, c, "gold", 1), a.put(27, c, "gold", 1), a.put(26, c, "ruby", 0)
    R(a, [29, c - 2, 38, c + 2], "olive", 1)
    for x in range(29, 39):
        for y in range(c - 2, c + 3):
            a.put(x, y, "olive", 0 if (x + y) % 2 == 0 and y < c + 1 else (2 if (x + y) % 2 else 1))     # woven
    P(a, [(38, c - 2), (42, c - 4), (43, c), (42, c + 4), (38, c + 2)], "olive")


def w_gilded_sword(a):
    """A blade in gold and white diamonds, a guard of curled silver."""
    c = a.h // 2
    P(a, [(2, c), (9, c - 3), (40, c - 3), (40, c + 3), (9, c + 3)], "gold", 1)
    for x in range(2, 41):
        for y in range(c - 3, c + 4):
            if a.mat[y, x]:
                white = ((x + 2 * abs(y - c)) // 7) % 2 == 0
                a.put(x, y, "plush" if white else "gold", (0 if white else 1) if y <= c else (1 if white else 2))
    for x in range(9, 41):
        a.put(x, c - 3, "white" if ((x + 6) // 7) % 2 == 0 else "gold", 0)
    for s in (-1, 1):
        P(a, [(41, c + s * 2), (44, c + s * 2), (44, c + s * 6), (40, c + s * 10), (36, c + s * 11), (40, c + s * 6)], "tin", 1 if s < 0 else 2)      # a horn of the guard
        L(a, [(41, c + s * 3), (40, c + s * 7), (37, c + s * 10)], "white", 0)
        a.put(36, c + s * 11, "plush", 0)
    R(a, [41, c - 2, 42, c + 2], "tin", 1)
    hbar(a, 43, 53, c, 1, "ruby")
    for x in range(44, 53, 3):
        a.put(x, c, "plush", 0)
    P(a, [(54, c - 2), (58, c), (54, c + 2)], "plush")


# ---- great weapons: a size class of their own, about one and a half times the others (as long as she is tall) ------------------

def grown(hx0, c0, hx, c, k=1.5, kx=None):
    """Maps a point of a normal-sized drawing (hilt column hx0, grip row c0) to the great one (hilt column hx, grip row c);
    kx = a different factor along the blade."""
    return lambda x, y: (hx - int(round((hx0 - x) * (kx or k))), c + int(round((y - c0) * k)))


def column(a, x, mat):
    return [y for y in range(a.h) if a.mat[y, x] == mat]


def w_slab_sword(a):
    """A sword as wide as a door: a dark flat, a broad ground edge that runs round the slanted point, two orbs by the guard."""
    c, H, x1 = a.h // 2, 10, 104
    d = x1 - 74                                                                        # everything by the guard moves with it
    P(a, [(2, c - H), (x1, c - H), (x1, c + H), (20, c + H)], "slate", 1)
    for x in range(3, x1 + 1):
        a.put(x, c - H, "slate", 2), a.put(x, c - H + 1, "slate", 2)                   # the thick back
    for y in range(c - H, c + H + 1):                                                  # the bevel round the point
        xl = int(round(2 + (y - c + H) * 18 / (2 * H)))
        for k in range(8):
            if a.mat[y, xl + k]:
                a.put(xl + k, y, "iron", 0 if k < 3 else 1)
    for x in range(14, x1 + 1):                                                        # and along the edge
        for i, (mat, tone) in enumerate((("iron", 2), ("iron", 1), ("iron", 1), ("iron", 1), ("iron", 0), ("white", 0))):
            if a.mat[c + H - 5 + i, x]:
                a.put(x, c + H - 5 + i, mat, tone)
    R(a, [52 + d, c - 8, x1, c + 2], "dgrey", 2)                                           # the plate let into the flat
    for x in range(52 + d, x1 + 1):
        a.put(x, c - 8, "slate", 3), a.put(x, c + 2, "slate", 3)
    for y in range(c - 8, c + 3):
        a.put(52 + d, y, "slate", 3)
    for x0, mat in ((60 + d, "green"), (66 + d, "blue")):                                      # the two orbs
        E(a, [x0, c - 6, x0 + 2, c - 4], mat, 1)
        a.put(x0, c - 6, mat, 0), a.put(x0 + 1, c - 6, "white", 0), a.put(x0 + 2, c - 4, mat, 2)
    L(a, [(55 + d, c - 1), (70 + d, c - 1)], "slate", 0)
    for pts in ([(52, c - 5), (38, c - 5), (35, c - 2), (14, c - 2)], [(52, c - 1), (44, c - 1), (41, c + 2), (20, c + 2)], [(40, c - 8), (30, c - 8), (28, c - 6)]):
        L(a, [(x + d, y) for x, y in pts], "slate", 2)                                                          # engraved steps toward the point
    for x, y in ((18, c - 6), (19, c - 6), (30, c - 7), (45, c + 3), (24, c + 2), (25, c + 2), (52, c - 7), (53, c - 7), (60, c + 3)):
        a.put(x, y, "slate", 0)                                                        # scuffs
    R(a, [75 + d, c - 13, 79 + d, c + 13], "dgrey", 1)                                         # the guard: a riveted block
    for y in range(c - 13, c + 14):
        a.put(75 + d, y, "dgrey", 0), a.put(79 + d, y, "dgrey", 2)
    for y in range(c - 12, c + 13, 6):
        a.put(77 + d, y, "white", 0)
    R(a, [80 + d, c - 2, 81 + d, c + 2], "dgrey", 2)
    hbar(a, 82 + d, 99 + d, c, 1, "brown", "rust", 2)
    R(a, [100 + d, c - 2, 102 + d, c + 2], "dgrey", 1)
    a.put(100 + d, c - 2, "dgrey", 0), a.put(101 + d, c - 2, "dgrey", 0)


# the living sword's eye in her hands: which ways it looks (the pupil's shift; the first is straight ahead, then round from the point's
# end by way of the edge) and how far it is open
EYE_LOOKS = [(0, 0), (-4, 1), (-3, 2), (0, 2), (3, 1), (4, -1), (3, -2), (0, -2), (-3, -1)]
EYE_LIDS = ["open", "wide", "half", "shut"]


def evil_eyes():
    """Every look (left to right) of every lid (top to bottom), cut to the pixels that ever change: the sheet, and where a cell lies on the
    sword's picture. A pixel that is the sword's own stays empty."""
    entry = next(w for w in WEAPONS if w[0] == "w_evil_sword")
    own, _ = weapon(entry)
    all_ = [[weapon((entry[0], entry[1], lambda a, g=g, l=l: w_evil_sword(a, g, l)) + tuple(entry[3:]))[0] for g in EYE_LOOKS] for l in EYE_LIDS]
    ys, xs = np.nonzero(np.any([(px != own).any(axis=-1) for row in all_ for px in row], axis=0))
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    def cell(px):
        c = px[y0:y1, x0:x1].copy()
        c[(px == own).all(axis=-1)[y0:y1, x0:x1]] = 0
        return c
    return np.vstack([np.hstack([cell(px) for px in row]) for row in all_]), (int(x0), int(y0)), (int(x1 - x0), int(y1 - y0))


def w_evil_sword(a, look=(0, 0), lid="open"):
    """A sword that is alive (redrawn 2026-12-31 after the user's picture): a cleaver of worn steel that sweeps down to a broad heel hanging
    free under the grip, a mass of red sinew along its back with dark hollows between the strands, a lidded eye in the middle of it, a
    shard and a torn horn plate standing out of the back, and the same sinew wound into the grip."""
    c = a.h // 2                                                                       # 25: the row of the grip and of the point
    at = lambda x, keys: float(np.interp(x, [k[0] for k in keys], [k[1] for k in keys]))
    # light to dark: two steels a half step apart
    STEEL = [("white", 0), ("wsteel", 0), ("esteel", 0), ("wsteel", 1), ("esteel", 1), ("wsteel", 2), ("esteel", 2), ("esteel", 3)]
    step = lambda x, y, n: a.put(x, y, *STEEL[max(0, min(len(STEEL) - 1, int(n)))])
    # (measured on the picture: slim for two thirds of its length, then it widens to the heel)
    edge = [(2, 26), (12, 30.5), (26, 35), (42, 38), (58, 39.7), (72, 40.5), (84, 41.3), (96, 43.2), (108, 46.4), (118, 49.4)]
    back = [(2, 25), (12, 22), (26, 19), (40, 16.5)]
    top = [(27, 22.5), (36, 19), (46, 17.5), (58, 17), (70, 15), (80, 13.5), (92, 14), (102, 16), (110, 19), (116, 22), (121, 24)]
    low = [(27, 24.5), (36, 27), (48, 28.5), (62, 29.5), (76, 31.5), (90, 32), (100, 31), (108, 29), (114, 27), (121, 26)]

    # the steel: dark and sooty by the sinew, a broad sheen, the bevel, a bright ground edge
    for x in range(2, 122):
        lo = at(x, edge) if x <= 118 else 49.4 - (x - 118) * 5.0
        hi = c if x < 28 else (at(x, low) - 2 if x < 101 else 32.2 - (x - 101) * 0.06)
        y0, y1 = int(round(hi)), int(round(lo))
        for y in range(y0, y1 + 1):
            up = y1 - y
            v = (y - y0) / max(1, y1 - y0)
            n = 6 if v < 0.18 else 5 if v < 0.34 else 4 if v < 0.52 else 3
            if 0.5 < v < 0.5 + (x - 40) * 0.004 and x > 60:
                n = 2                                                 # the light lies on the hollow of the heel
            ground = [0, 1, 1, 2, 2, 5] if x > 78 else [0, 1, 2, 5]                    # the ground edge is broader toward the heel
            if up < len(ground):
                n = ground[up]                                                # the edge, and the line where the grinding starts
            step(x, y, n)
    for x, y in ((120, 31), (119, 31), (118, 31), (117, 31), (116, 31), (120, 32), (121, 32), (120, 33)):
        step(x, y, 2)                                                                  # the heel's upper corner catches the light
    for pts in ([(116, 34), (112, 37), (113, 39), (110, 41)], [(108, 35), (105, 36)], [(70, 34), (66, 35)], [(52, 31), (47, 32)], [(98, 35), (94, 37), (94, 39)]):
        L(a, pts, "esteel", 2)                                                         # cracks and old nicks
    for x in (24, 57, 58, 91):
        y = int(round(at(x, edge)))
        a.mat[y, x] = ""                                                               # notches in the edge
        a.put(x, y - 1, "wsteel", 1)

    # the point's back plate, ending in a shard that stands up out of it
    for x in range(3, 43):
        y0 = int(round(at(x, back)))
        for y in range(y0, c + 1):
            step(x, y, 1 if y == y0 else 2 if y == y0 + 1 else 3 if y < c - 1 else 5)
    P(a, [(24, 20), (34, 16), (42, 13), (50, 8), (49, 12), (45, 17), (34, 21)], "wsteel", 2)
    L(a, [(24, 20), (34, 16), (42, 13), (49, 9)], "wsteel", 0)
    L(a, [(29, 20), (36, 17), (44, 14)], "esteel", 1)
    L(a, [(34, 20), (42, 17), (47, 13)], "esteel", 2)

    # the torn horn plate over the sinew's shoulder
    P(a, [(80, 15), (88, 12), (96, 10), (103, 7), (107, 8), (107, 11), (111, 13), (111, 18), (104, 18), (90, 17)], "hornplate", 1)
    L(a, [(82, 14), (88, 12), (96, 10), (103, 7)], "hornplate", 0)
    for pts in ([(89, 14), (97, 12), (105, 10)], [(95, 16), (102, 14), (108, 14)]):
        L(a, pts, "hornplate", 2)
    for x, y in ((104, 7), (106, 8), (106, 10), (108, 12), (110, 13), (110, 15), (110, 17)):
        a.put(x, y, "hornplate", 0)                                                    # its broken end
        a.put(x - 1, y + 1, "hornplate", 2)

    # the sinew: hollows first, then the strands winding over each other
    for x in range(27, 122):
        y0, y1 = int(round(at(x, top) + (3.5 if 80 < x < 106 else 0))), int(round(at(x, low)))
        for y in range(y0, y1 + 1):
            a.put(x, y, "hollow", 1 if y > y0 + (y1 - y0) * 0.6 else 2)
    def strand(x0, x1, base, swing, wave, phase, thick=2, shift=0):
        for x in range(x0, x1 + 1):
            u = base + swing * math.sin(x * wave + phase)
            hi, lo = at(x, top) + (2 if 80 < x < 106 else 0), at(x, low)
            y = int(round(hi + max(0.0, min(1.0, u)) * (lo - hi - thick + 1)))
            for k in range(thick):
                a.put(x, y + k, "gore", 1)
            a.put(x, y, "gore", 0 if math.cos(x * wave * 1.7 + phase) > -0.2 else 1)
            a.put(x, y + thick, "gore", 2 if y + thick <= lo else 1)
    strand(28, 121, 0.50, 0.42, 0.105, 0.4)
    strand(30, 121, 0.50, 0.46, 0.105, 3.5)
    strand(34, 121, 0.52, 0.44, 0.160, 1.9, 1)
    strand(38, 118, 0.45, 0.40, 0.130, 5.2, 1)
    strand(27, 121, 0.96, 0.05, 0.300, 0.0)
    strand(30, 121, 0.03, 0.06, 0.260, 1.0)

    # it creeps out over the steel and the horn, and into the air
    for pts in ([(38, 27), (36, 29), (32, 31)], [(50, 28), (51, 31), (48, 34)], [(62, 29), (64, 32), (62, 35)], [(73, 31), (71, 35)],
                [(91, 32), (95, 34), (94, 37), (96, 40)], [(100, 31), (105, 33), (111, 34)], [(88, 16), (93, 14), (98, 13)], [(98, 16), (102, 12), (103, 10)],
                [(30, 23), (24, 24), (18, 24)], [(38, 20), (42, 16), (45, 13)]):
        L(a, pts, "gore", 1)
        a.put(*pts[0], "gore", 0)
        a.put(*pts[-1], "gore", 2)
    for pts in ([(61, 17), (59, 14), (56, 13)], [(75, 15), (71, 12)]):
        L(a, pts, "gore", 1)

    # the eye: a swollen lid, the eye itself a little tilted, a slit pupil
    ex, ey = 82, 24
    P(a, [(ex - 15, ey + 5), (ex - 9, ey - 4), (ex - 2, ey - 7), (ex + 6, ey - 7), (ex + 14, ey - 4), (ex + 10, ey + 3), (ex + 3, ey + 7), (ex - 7, ey + 8)], "gore", 1)
    L(a, [(ex - 13, ey + 2), (ex - 9, ey - 4), (ex - 2, ey - 7), (ex + 6, ey - 7), (ex + 13, ey - 4)], "gore", 0)
    L(a, [(ex - 10, ey + 1), (ex - 6, ey - 4), (ex, ey - 6), (ex + 7, ey - 5)], "gore", 2)
    L(a, [(ex - 13, ey + 6), (ex - 7, ey + 8), (ex + 3, ey + 7), (ex + 10, ey + 3)], "gore", 2)
    for x in range(-8, 10):
        h = (5.0 if lid == "wide" else 4.0) * (1 - (abs(x - 0.5) / 8.8) ** 1.7)
        mid = ey + 0.5 - x * 0.2
        y0, y1 = int(round(mid - h)), int(round(mid + h))
        if lid in ("half", "shut"):                                                    # the upper lid comes down over it
            down = int(round(mid + (0.0 if lid == "half" else h * 0.55)))
            for y in range(y0 - 1, y1 + 2):
                a.put(ex + x, y, "gore", 0 if y == down - 3 else 2 if y >= down - 1 else 1)
            y0 = down + 1 if lid == "half" else y1 + 1
            if lid == "shut":
                a.put(ex + x, down, "gore", 3)
        for y in range(y0, y1 + 1):
            a.put(ex + x, y, "eyeball", 1 if y == y0 or abs(x) > 6 else 0)
        if lid != "shut":
            a.put(ex + x, y0 - 1, "gore", 3), a.put(ex + x, y1 + 1, "gore", 3 if x % 5 else 2)
    ix, iy = ex + look[0], ey + look[1]
    on = lambda x, y: a.mat[y, x] == "eyeball"
    white = [[on(ix + x, iy + y) for x in range(-4, 5)] for y in range(-4, 5)]
    size = 3.0 if lid == "wide" else 3.5                                               # (startled: a small iris, the slit a hair)
    for y in range(-4, 5):
        for x in range(-4, 5):
            r = math.hypot(x, y)
            if r < size and white[y + 4][x + 4]:
                a.put(ix + x, iy + y, *(("gold", 3) if r > size - 0.8 else ("orange", 1) if y > 0 else ("gold", 1)))
    for y in range(-2, 3):
        if white[y + 4][4]:
            a.put(ix, iy + y, "ink", 2)
        if abs(y) < 2 and lid != "wide" and white[y + 4][5]:
            a.put(ix + 1, iy + y, "ink", 2)
    for x, y in ((-2, -2), (-1, -2), (-2, -1)):
        if white[y + 4][x + 4]:
            a.put(ix + x, iy + y, "white", 0)
    for pts in ([(ex - 7, ey + 2), (ex - 5, ey + 1)], [(ex + 6, ey - 1), (ex + 7, ey - 1)]):
        for x in range(pts[0][0], pts[1][0] + 1):
            y = pts[0][1] if x == pts[0][0] else pts[1][1]
            if on(x, y):
                a.put(x, y, "gore", 0)                                                 # bloodshot

    # the grip: the same sinew wound tight, and a torn metal flare for a pommel
    for x in range(121, 141):
        for y in (c - 1, c, c + 1):
            k = (x + (y - c) * 2) % 6
            a.put(x, y, *(("hollow", 1) if k == 0 else ("gore", 2 if y > c or k == 1 else 0 if y < c else 1)))
    P(a, [(139, c - 2), (143, c - 3), (145, c - 4), (144, c - 1), (145, c + 1), (144, c + 3), (139, c + 2)], "hornplate", 1)
    L(a, [(139, c - 2), (143, c - 3), (145, c - 4)], "hornplate", 0)
    L(a, [(140, c + 2), (144, c + 3)], "hornplate", 2)
    a.put(141, c, "gore", 1), a.put(142, c - 1, "gore", 0), a.put(140, c, "gore", 1)


def w_fairy_sword(a):
    """A great sword in purple and red with a green heart, black roses down the middle."""
    c, hx = a.h // 2, 72
    g = grown(48, 0, hx, c)
    G = lambda pts: [g(x, y) for x, y in pts]
    P(a, G([(2, 0), (15, -6), (44, -6), (48, -3), (48, 3), (44, 6), (15, 6)]), "purple", 1)
    for x in range(a.w):
        ys = column(a, x, "purple")
        if not ys:
            continue
        o = 48 - (hx - x) / 1.5
        mat = "purple" if o < 14 or o > 42 else ("ruby" if 20 < o < 37 else "garnet")
        for y in ys:
            a.put(x, y, mat, 0 if y <= ys[0] + (1 if len(ys) > 8 else 0) else (2 if y >= ys[-1] - 2 else 1))
    for x in range(g(4, 0)[0], g(14, 0)[0]):
        a.put(x, c, "violet", 0)
    P(a, G([(13, 0), (17, -2.6), (40, -2.6), (43, 0), (40, 2.6), (17, 2.6)]), "green", 1)
    for x in range(g(17, 0)[0], g(40, 0)[0] + 1):
        a.put(x, c - 4, "green", 0), a.put(x, c + 4, "green", 2)
    for o in (21, 28, 35):
        x0 = g(o, 0)[0]
        E(a, [x0 - 2, c - 2, x0 + 2, c + 2], "ink", 1)                                 # a black rose
        a.put(x0, c, "dgrey", 1), a.put(x0 - 1, c - 1, "dgrey", 2), a.put(x0 + 1, c, "dgrey", 2), a.put(x0, c + 1, "dgrey", 2)
        a.put(x0 - 3, c + 2, "green", 2), a.put(x0 + 3, c - 2, "green", 2), a.put(x0 + 3, c + 2, "green", 0)      # its leaves
    R(a, [hx, c - 3, hx + 6, c + 3], "purple", 1)
    for pts in ([(hx + 4, c - 3), (hx + 7, c - 12), (hx + 10, c - 3)],):
        P(a, pts, "green", 1)                                                          # the guard: a green star
        P(a, vflip(pts, c), "green", 2)
    P(a, [(hx + 3, c - 4), (hx + 7, c), (hx + 3, c + 4), (hx - 1, c)], "green", 0)
    hbar(a, hx + 10, hx + 28, c, 1, "emerald", "green", 3)
    P(a, [(hx + 29, c - 3), (hx + 33, c), (hx + 29, c + 3)], "purple")


def w_long_katana(a):
    """A sword far longer than the one who carries it."""
    c, n = a.h // 2, 86
    for x in range(0, n):                                                              # one long, gentle curve
        y = int(round(c - 10 * (1 - x / (n - 1)) ** 1.7))
        a.put(x, y - 1, "iron", 0)
        if x > 1:
            a.put(x, y, "iron", 1)
        if x > 6:
            a.put(x, y + 1, "iron", 2)
        if x > 30 and x % 2:
            a.put(x, y, "white", 0)                                                    # the temper line
    R(a, [n, c - 3, n + 1, c + 3], "gold", 1)
    hbar(a, n + 2, n + 19, c, 1, "black")
    for x in range(n + 4, n + 19, 3):
        a.put(x, c, "gold", 0)


def w_key_cross(a):
    """Two whole plain key swords crossed, their guards side by side; a long golden blade grows out of the crossing between
    them, and a wheel of green tracery sits on it. She holds it by the dark grip between the two guards."""
    c, X = a.h // 2, 100                                                               # X: the column where the keys cross
    for k in range(12):                                                                # the wheel: spokes with barbed ends
        t = math.radians(30 * k + 15)
        if abs(math.degrees(math.atan2(math.sin(t), math.cos(t)))) < 45:
            continue                                                                   # (none toward the guards)
        n = 19 if k % 2 else 15
        ex, ey = X + n * math.cos(t), c + n * math.sin(t)
        L(a, [(X, c), (int(round(ex)), int(round(ey)))], "glass", 1)
        a.put(int(round(ex)), int(round(ey)), "glass", 0)
        if k % 2:
            for side in (-1, 1):
                a.put(int(round(ex - 3 * math.cos(t) + side * 2 * math.sin(t))), int(round(ey - 3 * math.sin(t) - side * 2 * math.cos(t))), "glass", 0)
    for r, tone in ((8, 1), (13, 0)):
        for i in range(120):
            t = math.radians(i * 3)
            if abs(math.degrees(math.atan2(math.sin(t), math.cos(t)))) >= 40:
                a.put(int(round(X + r * math.cos(t))), int(round(c + r * math.sin(t))), "glass", tone)
    P(a, [(X - 2, c), (62, c - 4), (30, c - 6), (12, c - 4), (2, c), (12, c + 4), (30, c + 6), (62, c + 4)], "gold", 0)      # the blade
    for x in range(3, X - 2):
        ys = column(a, x, "gold")
        if len(ys) < 3:
            continue
        a.put(x, ys[0], "white", 0), a.put(x, ys[-1], "gold", 2)
        for y in ys[1:-1]:
            a.put(x, y, "cream" if abs(y - c) <= 2 else "gold", 0 if y < c else 1)
    for x in range(16, X - 12):
        for y in range(c - (1 if 26 < x < 64 else 0), c + (1 if 26 < x < 64 else 0) + 1):
            a.mat[y, x] = ""                                                           # the slit between its two prongs
    for x in range(20, 80, 11):
        a.put(x, c - 3, "white", 0), a.put(x + 5, c + 3, "white", 0)                   # glitter
    for s_ in (-1, 1):
        L(a, [(125, c + s_ * 11), (62, c - s_ * 15)], "iron", 1, 3)                     # a key sword's shaft
        L(a, [(124, c + s_ * 11 - 1), (62, c - s_ * 15 - 1)], "iron", 0)
        L(a, [(119, c + s_ * 9), (123, c + s_ * 10)], "blue", 1, 3)                     # its blue collar
        rows = sorted((c - s_ * 14, c - s_ * 21))
        R(a, [56, rows[0], 64, rows[1]], "iron", 1)                                    # its teeth, pointing away from the blade
        for x in range(56, 65):
            a.put(x, rows[0], "iron", 0)
        far = c - s_ * 21
        for x in (58, 59, 62):
            clear(a, [x, far, x, far])
        clear(a, [59, c - s_ * 20, 59, c - s_ * 20])
        a.put(60, c - s_ * 17, "iron", 2), a.put(61, c - s_ * 17, "iron", 2)
        rows = sorted((c + s_ * 4, c + s_ * 18))
        R(a, [125, rows[0], 139, rows[1]], "gold", 1)                                  # its guard
        for x in range(125, 140):
            a.put(x, rows[0], "gold", 0), a.put(x, rows[0] + 1, "gold", 0), a.put(x, rows[1], "gold", 2)
        clear(a, [127, rows[0] + 2, 137, rows[1] - 2])
        for x, y in ((125, rows[0]), (139, rows[0]), (125, rows[1]), (139, rows[1])):
            a.mat[y, x] = ""
        hbar(a, 127, 137, c + s_ * 11, 1, "black")
    hbar(a, X + 5, 141, c, 1, "black", "dgrey", 3)                                     # the grip between the two guards: where it is held
    R(a, [142, c - 2, 143, c + 2], "gold", 1)


def w_bone_blade(a):
    """A hunter's great sword: a blade of layered bone plates that flares wide at the end, an iron collar, fins at the base."""
    c = a.h // 2
    P(a, [(84, c - 8), (40, c - 11), (20, c - 14), (9, c - 19), (4, c - 11), (2, c), (4, c + 11), (9, c + 19), (20, c + 14), (40, c + 11), (84, c + 8)], "shell", 1)
    for x in range(2, 85):
        ys = column(a, x, "shell")
        a.put(x, ys[0], "shell", 0), a.put(x, ys[0] + 1, "shell", 0), a.put(x, ys[-1], "shell", 2), a.put(x, ys[-1] - 1, "shell", 2)
    for x0 in range(12, 80, 8):                                                        # the plates, lapped like scales
        for y in range(c - 20, c + 21):
            x = x0 + 6 - int(round(abs(y - c) * 0.55))
            if 0 <= x < a.w - 1 and a.mat[y, x] == "shell" and a.mat[y, x + 1] == "shell":
                a.put(x, y, "shell", 3 if abs(y - c) > 2 else 2), a.put(x + 1, y, "shell", 0)
    for x in range(6, 80):
        if a.mat[c, x] == "shell" and a.tone[c, x] == 1:
            a.put(x, c, "shell", 0 if x % 8 > 2 else 2)                                # the ridge down the middle
    for x, y in ((3, c - 6), (3, c + 5), (5, c - 13), (5, c + 14)):
        a.put(x, y, "white", 0)                                                        # the ground edge of the flare
    for i, (tx, ty) in enumerate(((66, c + 22), (75, c + 24), (84, c + 23), (92, c + 19))):      # fins at the base
        P(a, [(78 + i * 3, c + 8), (tx, ty), (82 + i * 3, c + 8)], "rust", 1 if i % 2 else 2)
        L(a, [(79 + i * 3, c + 8), (tx, ty)], "shell", 1)
        a.put(tx, ty, "shell", 0)
    P(a, [(78, c - 10), (90, c - 8), (90, c + 8), (78, c + 10)], "dgrey", 1)           # the iron collar
    for y in range(c - 10, c + 11):
        if a.mat[y, 78] == "dgrey":
            a.put(78, y, "dgrey", 0), a.put(79, y, "dgrey", 0)
    for x, y in ((82, c - 6), (87, c - 5), (82, c + 6), (87, c + 5), (84, c)):
        a.put(x, y, "white", 0), a.put(x + 1, y + 1, "black", 1)
    L(a, [(91, c + 3), (96, c + 7), (93, c + 11)], "dgrey", 1, 2)                      # a hook for a guard
    hbar(a, 91, 112, c, 1, "black", "dgrey", 3)
    R(a, [112, c - 2, 113, c + 2], "dgrey", 1)
    P(a, [(114, c - 3), (119, c), (114, c + 3)], "dgrey", 0)


def w_hunter_hammer(a):
    """A hunter's hammer: a drum of dark iron in gilded plates, three bone prongs in front, crests behind, a red cord at the end."""
    c = a.h // 2
    hbar(a, 34, 96, c, 1, "black")                                                     # the haft
    for x0 in (44, 58, 72, 96):
        R(a, [x0, c - 2, x0 + 1, c + 2], "gold", 1)
        a.put(x0, c - 2, "gold", 0)
    for pts in ([(16, c - 13), (2, c - 12), (16, c - 8)], [(16, c - 3), (0, c), (16, c + 3)], [(16, c + 8), (2, c + 12), (16, c + 13)]):
        P(a, pts, "shell")                                                             # the prongs
        a.put(pts[1][0], pts[1][1], "white", 0)
    for pts in ([(28, c - 14), (36, c - 21), (46, c - 19), (40, c - 15), (36, c - 9)],):
        P(a, pts, "shell", 1)                                                          # the crests
        P(a, vflip(pts, c), "shell", 2)
        L(a, [pts[0], pts[2]], "shell", 0)
    P(a, [(14, c - 13), (17, c - 16), (31, c - 16), (34, c - 13), (34, c + 13), (31, c + 16), (17, c + 16), (14, c + 13)], "dgrey", 1)     # the drum
    for y in range(c - 16, c + 17):
        for x in range(14, 35):
            if a.mat[y, x] == "dgrey":
                a.put(x, y, "dgrey", 0 if x < 17 else (2 if x > 31 or y > c + 11 else 1))
    for y0 in (c - 15, c - 8, c + 7, c + 14):
        for x in range(15, 34):
            if a.mat[y0, x] == "dgrey":
                a.put(x, y0, "gold", 0 if y0 < c else 1), a.put(x, y0 + 1, "gold", 1 if y0 < c else 2)        # gilded bands
    for k in range(-5, 6):                                                             # the cross bracing between them
        a.put(24 + k, c + k, "rust", 1), a.put(24 + k, c - k, "rust", 1)
    a.put(24, c, "gold", 0), a.put(18, c - 4, "white", 0), a.put(30, c - 4, "white", 0), a.put(18, c + 4, "white", 0), a.put(30, c + 4, "white", 0)
    for i in range(24):
        t = i / 24 * 2 * math.pi
        a.put(int(round(38 + 3 * math.cos(t))), int(round(c + 4 * math.sin(t))), "gold", 0 if math.sin(t) < 0 else 2)      # the ring
    for x in range(84, 95, 2):
        R(a, [x, c - 2, x, c + 2], "red", 1)                                           # the cord
    # (its tail and tassel hang from the end: HANGING)


# ---- third batch: more swords after the user's reference pictures -----------------------------------------------------------

def ribbon(a, x0, x1, mid, half, mat, edge=None):
    """A band along the canvas whose middle row and half width change from column to column; edge = a rim of another material."""
    for x in range(x0, x1 + 1):
        m, h = mid(x), half(x)
        y0, y1 = int(round(m - h)), int(round(m + h))
        for y in range(y0, y1 + 1):
            rim = edge and (y == y0 or y == y1)
            a.put(x, y, edge if rim else mat, (0 if y == y0 else 1) if rim else (0 if y <= y0 + 1 else (2 if y >= y1 - 1 else 1)))


def loop(a, cx, cy, rx, ry, mat, hole=2):
    """A ring: a filled ellipse with its middle taken out."""
    E(a, [cx - rx, cy - ry, cx + rx, cy + ry], mat)
    m = a.mask("ellipse", [cx - rx + hole, cy - ry + hole, cx + rx - hole, cy + ry - hole])
    a.mat[m] = ""


def w_deity_sword(a):
    """Two blades wound round each other like a rope, pale green and sea green."""
    c = a.h // 2
    for x in range(4, 70):
        t = x * 0.17
        grow = min(1.0, (x - 2) / 14)
        for k, mat in ((0, "glass"), (1, "turquoise")):
            y = c + (1 if k else -1) * 5.5 * math.sin(t) * grow
            front = (math.cos(t) > 0) == bool(k)
            if not front:
                for d in range(-2, 3):
                    a.put(x, int(round(y)) + d, mat, 0 if d == -2 else (2 if d > 0 else 1))
        for k, mat in ((0, "glass"), (1, "turquoise")):
            y = c + (1 if k else -1) * 5.5 * math.sin(t) * grow
            if (math.cos(t) > 0) == bool(k):
                for d in range(-2, 3):
                    a.put(x, int(round(y)) + d, mat, 0 if d == -2 else (2 if d > 0 else 1))
    P(a, [(1, c), (5, c - 2), (5, c + 2)], "glass", 0)
    R(a, [70, c - 5, 73, c + 5], "glass", 1)                                           # the knot that binds them
    for y in range(c - 5, c + 6):
        a.put(70, y, "glass", 0), a.put(73, y, "turquoise", 2)
    hbar(a, 74, 92, c, 1, "emerald", "glass", 3)
    P(a, [(93, c - 2), (96, c), (93, c + 2)], "turquoise")


def w_water_sword(a):
    """A blade of deep water, bubbles rising in it, foam where it meets the hilt; a barb sweeps back from the point."""
    c = a.h // 2
    top = lambda x: c + 3 - (x - 3) * 10 / 59
    P(a, [(3, c + 3), (62, c - 7), (62, c + 6), (30, c + 5)], "sapphire", 1)
    for x in range(4, 63):
        ys = column(a, x, "sapphire")
        a.put(x, ys[0], "white", 0)
        if len(ys) > 3:
            a.put(x, ys[0] + 1, "topaz", 0), a.put(x, ys[-1], "sapphire", 2)
        if len(ys) > 6:
            a.put(x, ys[len(ys) // 2 - 1], "blue", 0 if x % 9 < 6 else 1)             # light through the water
    for i in range(46):
        x = 16 + (i * 37) % 46
        y = int(round(top(x))) + 3 + (i * 7) % 8
        if a.mat[y, x] == "sapphire":
            a.put(x, y, "ice", 0 if i % 3 else 1)                                      # bubbles
    L(a, [(5, c + 4), (22, c + 11), (38, c + 11)], "turquoise", 1, 2)                  # the barb
    L(a, [(6, c + 4), (22, c + 10), (37, c + 10)], "ice", 0)
    L(a, [(38, c + 11), (30, c + 8)], "turquoise", 2)
    for x0, y0, r in ((52, c - 9, 3), (57, c - 11, 3), (61, c - 10, 2), (48, c - 7, 2)):
        E(a, [x0 - r, y0 - r, x0 + r, y0 + r], "topaz", 0)                             # foam
        a.put(x0, y0, "white", 0), a.put(x0 + 1, y0 + r - 1, "topaz", 1)
    P(a, [(44, c - 6), (62, c - 8), (62, c - 4)], "turquoise", 0)                      # a fin along the back
    P(a, [(61, c - 9), (66, c - 14), (71, c - 12), (68, c - 8), (70, c + 5), (62, c + 8)], "black", 1)        # the guard
    L(a, [(63, c - 7), (67, c - 2), (64, c + 5)], "blue", 0)
    a.put(66, c - 11, "gold", 0), a.put(65, c + 2, "gold", 0), a.put(68, c - 5, "gold", 1)
    L(a, [(66, c - 14), (63, c - 17)], "black", 1), L(a, [(70, c - 12), (73, c - 15)], "black", 1)
    hbar(a, 70, 86, c, 1, "cord", "gold", 2)
    loop(a, 89, c, 3, 3, "tin", 2)
    # (the cloth hangs from the ring: HANGING)


def w_wave_sword(a):
    """A long blade that bends like a wave: blue steel with a pale edge, gold work down its middle, fins by the hilt."""
    c = a.h // 2
    mid = lambda x: c + 3.2 * math.sin((x - 8) * 0.085)
    half = lambda x: 0.4 + 5.1 * min(1.0, (x - 2) / 34)
    ribbon(a, 2, 70, mid, half, "blue", "ice")                                         # it narrows evenly to the point
    P(a, [(9, int(mid(9)) - 2), (14, int(mid(14)) - 8), (16, int(mid(16)) - 3)], "ice", 0)                # one barb behind the point
    for x in range(12, 70):
        y = int(round(mid(x)))
        if (x * 7) % 5 == 0:
            a.put(x, y + 2, "sapphire", 1), a.put(x + 1, y - 2, "sapphire", 1)         # the steel's mottling
        if x > 34:
            a.put(x, y, "gold", 0 if x % 4 else 1)                                     # the gold rib
    for x0 in (18, 56):
        y = int(round(mid(x0)))
        for dx, dy in ((0, 0), (-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)):
            a.put(x0 + dx, y + dy, "gold", 0 if dy <= 0 else 1)                        # gold flowers
    for pts, tone in (([(60, c - 4), (70, c - 14), (68, c - 4)], 0), ([(52, c - 5), (58, c - 11), (58, c - 4)], 1)):
        P(a, pts, "ice", tone)                                                         # fins on the back
    P(a, [(58, c + 6), (66, c + 17), (80, c + 14), (74, c + 9), (72, c + 5)], "ice", 1)                    # the big fin below
    P(a, [(60, c + 7), (67, c + 14), (72, c + 8)], "blue", 1)
    m = a.mask("ellipse", [72, c + 9, 77, c + 14])
    a.mat[m] = ""                                                                      # with a crescent cut out of it
    P(a, [(69, c - 5), (73, c - 6), (75, c), (73, c + 6), (69, c + 5)], "gold")        # the guard
    a.put(71, c, "emerald", 0)
    hbar(a, 75, 92, c, 1, "black", "ruby", 2)
    P(a, [(93, c - 3), (97, c), (93, c + 3), (92, c)], "gold")


# ---- more key swords: the same frame (shaft along the grip row, the guard round her hand at columns 44-57), other shapes -----

def key_ring(a, c, mat, grip_mat="black", spikes=None):
    loop(a, 50, c, 7, 6, mat, 2)
    hbar(a, 45, 55, c, 1, grip_mat)
    if spikes:
        for t in range(0, 360, 60):
            x, y = 50 + 8.5 * math.cos(math.radians(t + 30)), c + 7.5 * math.sin(math.radians(t + 30))
            a.put(int(round(x)), int(round(y)), spikes, 0), a.put(int(round(x + math.cos(math.radians(t + 30)))), int(round(y + math.sin(math.radians(t + 30)))), spikes, 1)


def w_key_flame(a):
    """Red and silver, a wheel of fire for a guard, flames for teeth."""
    c = CY
    hbar(a, 10, 43, c, 1, "tin")
    for x in range(12, 42):
        a.put(x, c - 1 + (x // 2) % 3, "ruby", 0 if x % 2 else 1)                      # fire wound round the shaft
    key_ring(a, c, "ruby", "black", "tin")
    for pts in ([(10, c - 1), (4, c - 4), (7, c - 9), (9, c - 5), (13, c - 10), (14, c - 2)], [(10, c + 1), (3, c + 3), (6, c + 6), (9, c + 4), (12, c + 9), (14, c + 2)]):
        P(a, pts, "ruby")
        a.put(pts[2][0], pts[2][1], "orange", 0), a.put(pts[4][0], pts[4][1], "orange", 0)
    E(a, [8, c - 2, 12, c + 2], "orange", 0)


def w_key_pumpkin(a):
    """A twisted dark stem with a grinning pumpkin at the end."""
    c = CY
    hbar(a, 12, 43, c, 1, "black")
    for x in range(13, 43):
        a.put(x, c - 1 + (x // 2) % 3, "purple", 1)
    key_ring(a, c, "cream", "black")
    E(a, [2, c - 6, 13, c + 5], "orange")                                              # the pumpkin
    for x in (5, 8, 11):
        for y in range(c - 5, c + 5):
            if a.mat[y, x] == "orange":
                a.put(x, y, "orange", 2)
    a.put(5, c - 2, "ink", 1), a.put(6, c - 2, "ink", 1), a.put(9, c - 2, "ink", 1), a.put(10, c - 2, "ink", 1)
    for x in range(5, 11):
        a.put(x, c + 1 + (x % 2), "ink", 1)
    L(a, [(7, c - 7), (9, c - 9)], "green", 2)
    P(a, [(9, c + 5), (11, c + 10), (14, c + 6)], "black", 1)                          # a bat's wing for a tooth


def w_key_twin(a):
    """Black and white in checks: a bat's wing above for teeth, a bird's wing below, thorns round the guard."""
    c = CY
    hbar(a, 12, 43, c, 1, "plush")
    for x in range(12, 44):
        if (x // 3) % 2:
            for y in (c - 1, c, c + 1):
                a.put(x, y, "black", 1 if y < c + 1 else 2)
    key_ring(a, c, "plush", "black", "black")
    P(a, [(13, c - 2), (13, c - 6), (10, c - 13), (9, c - 7), (6, c - 11), (6, c - 5), (2, c - 8), (4, c - 2)], "black", 1)     # the bat's wing
    for pts in ([(13, c - 5), (10, c - 12)], [(12, c - 3), (6, c - 10)], [(11, c - 2), (3, c - 7)]):
        L(a, pts, "dgrey", 0)                                                          # its fingers
    P(a, [(13, c + 2), (13, c + 6), (11, c + 13), (9, c + 9), (7, c + 12), (6, c + 7), (3, c + 9), (4, c + 2)], "plush", 1)     # the bird's wing
    for x, y0, y1 in ((11, c + 5, c + 10), (8, c + 5, c + 9), (5, c + 4, c + 7)):
        L(a, [(x, y0), (x, y1)], "tin", 1)                                             # its feathers
    for x in range(4, 14):
        a.put(x, c + 2, "white", 0)
    R(a, [9, c - 1, 12, c + 1], "tin", 1)
    a.put(10, c, "white", 0)


def w_key_ultima(a):
    """The last and best one: a long pale blue blade under a lattice of gold, a gold crown with a heart cut in it at the
    point, pale feathers sweeping off its back for teeth, a gold heart above the grip, a guard of gold lattice that turns
    sea green below."""
    c = a.h // 2
    for i, x0 in enumerate((15, 21, 27, 33, 39, 45)):
        n = 7 - i
        L(a, [(x0 + 3, c - 3), (x0, c - 4 - n // 2), (x0 - 4, c - 4 - n)], "citrine", 0 if i % 2 else 1)     # the feathers on its back
    P(a, [(2, c + 3), (10, c - 2), (56, c - 3), (56, c + 3), (12, c + 5)], "ice", 1)   # the blade
    for x in range(3, 57):
        ys = [y for y in column(a, x, "ice") if abs(y - c) <= 6]
        if ys:
            a.put(x, ys[0], "white", 0), a.put(x, ys[-1], "teal", 2)
    for x in range(13, 56):
        w = int(round(2.4 * math.sin(x * 0.55)))
        a.put(x, c + w, "gold", 0), a.put(x, c - w, "gold", 1)                         # the lattice
        if x % 6 == 0:
            a.put(x, c, "citrine", 0)
    P(a, [(4, c - 1), (1, c - 8), (6, c - 5), (8, c - 12), (10, c - 5), (15, c - 8), (12, c - 1)], "gold")       # the crown at the point
    for x, y in ((7, c - 6), (9, c - 6), (7, c - 5), (8, c - 5), (9, c - 5), (8, c - 4)):
        a.put(x, y, "plush", 0)                                                        # the heart cut in it
    P(a, [(54, c), (57, c - 5), (60, c - 4), (62, c), (60, c + 4), (57, c + 5)], "gold")        # the heart above the grip
    a.put(57, c - 1, "orange", 0), a.put(58, c, "orange", 0), a.put(57, c + 1, "orange", 1)
    arc = [(61, c - 3), (64, c - 9), (70, c - 10), (76, c - 7), (79, c - 2)]
    before = a.mat.copy()
    for s, mat in ((1, "gold"), (-1, "gold")):
        pts = arc if s > 0 else vflip(arc, c)
        L(a, pts, mat, 1, 2)                                                           # the guard,
        L(a, pts, mat, 0)
        for base, tip in ((64, 61), (72, 77)):
            P(a, [(base - 1, c - s * 9), (tip, c - s * 14), (base + 3, c - s * 9)], mat, 0 if s > 0 else 1)     # its spikes
        for x0 in (65, 68, 71, 74):
            a.put(x0, c - s * 6, mat, 0), a.put(x0 + 1, c - s * 7, mat, 1)             # and its lattice
    for y in range(a.h):                                                               # both wings run from gold at the blade to sea green at the far end
        for x in range(66, a.w):
            if a.mat[y, x] == "gold" and before[y, x] != "gold" and (x > 72 or (x + y) % 2 == 0 or x > 69 and (x + y) % 4 != 1):
                a.put(x, y, "teal", 0 if abs(y - c) > 8 else 1)
    hbar(a, 62, 79, c, 1, "sapphire", "indigo", 3)
    R(a, [80, c - 1, 81, c + 1], "gold", 1)


def w_key_dawn(a):
    """Halfway between dark and light: a blade like a bat's wing (a dark blue spine, red skin, the wing's fingers standing
    out of it as spikes), a pale feathered wing near the point for teeth, a blue cat's eye at the hub, and a guard that is
    a bat's wing on one side and a bird's wing on the other."""
    c = a.h // 2
    P(a, [(9, c - 5), (11, c - 15), (26, c - 17), (21, c - 13), (24, c - 12), (18, c - 10), (20, c - 8), (13, c - 6)], "ice", 1)     # the feathered wing
    for pts in ([(12, c - 13), (23, c - 16)], [(13, c - 10), (21, c - 12)], [(13, c - 8), (18, c - 9)]):
        L(a, pts, "tin", 1)
    L(a, [(10, c - 6), (11, c - 15), (26, c - 17)], "white", 0)
    P(a, [(3, c - 3), (16, c - 8), (22, c - 4), (30, c - 12), (36, c - 5), (43, c - 11), (47, c - 4), (52, c - 2), (52, c + 2), (25, c + 3)], "garnet", 1)   # the skin
    for end in ((23, c - 3), (36, c - 4), (10, c - 3), (46, c - 3)):
        L(a, [(50, c + 1), end], "garnet", 2)                                          # its folds
    for x in range(5, 50):
        ys = column(a, x, "garnet")
        if ys:
            a.put(x, ys[0], "ruby", 0)
    for tip in ((30, c - 14), (43, c - 13), (16, c - 10)):
        L(a, [(51, c), tip], "sapphire", 2)                                            # the fingers
        a.put(tip[0], tip[1], "indigo", 0)
    L(a, [(52, c + 2), (25, c + 3), (2, c - 3)], "sapphire", 2, 2)                     # the spine
    L(a, [(50, c + 1), (25, c + 2), (4, c - 3)], "indigo", 1)
    P(a, [(48, c - 6), (52, c - 3), (57, c - 3), (57, c + 3), (53, c + 3), (48, c + 8), (50, c + 1), (46, c)], "sapphire", 2)     # the hub
    a.put(48, c - 5, "indigo", 0), a.put(48, c + 7, "indigo", 0), a.put(47, c, "indigo", 0)
    E(a, [52, c - 2, 56, c + 2], "topaz")                                              # the eye
    for y in (c - 1, c, c + 1):
        a.put(54, y, "black", 1)
    a.put(53, c - 1, "white", 0)
    arc = [(57, c - 3), (60, c - 8), (66, c - 9), (71, c - 7), (74, c - 2)]
    L(a, arc, "amethyst", 1, 2)                                                        # the guard above: a bat's wing, its arm and three points
    L(a, arc, "ice", 0)
    for x0 in (61, 66, 71):
        P(a, [(x0 - 2, c - 8), (x0, c - 5), (x0 + 2, c - 8)], "amethyst", 2)
    low = vflip(arc, c)
    L(a, low, "shell", 1, 2)                                                           # and below: a bird's wing, feathers hanging from its arm
    for x0, n in ((59, 3), (62, 4), (65, 5), (68, 4), (71, 3)):
        yy = max(y for x, y in low if abs(x - x0) <= 4)
        L(a, [(x0, yy), (x0 - 1, yy + n)], "shell", 0 if x0 % 2 else 2)
    hbar(a, 57, 73, c, 1, "ruby", "black", 3)
    for x, y in ((75, c), (74, c - 1), (74, c + 1), (76, c), (75, c - 2), (75, c + 2), (74, c)):
        a.put(x, y, "tin", 0 if y <= c else 1)                                         # a small star at the end


def w_key_honey(a):
    """A stick, a honey pot and something small and yellow that likes it."""
    c = CY
    hbar(a, 12, 43, c, 1, "brown")
    for x in (20, 30, 38):
        a.put(x, c, "brown", 2)
    key_ring(a, c, "ruby", "brown")
    E(a, [3, c - 5, 12, c + 4], "gold")                                                # the bear's head, more or less
    E(a, [2, c - 7, 5, c - 4], "gold", 1), E(a, [10, c - 7, 13, c - 4], "gold", 1)
    a.put(6, c - 1, "ink", 1), a.put(9, c - 1, "ink", 1), a.put(7, c + 1, "ink", 1), a.put(8, c + 1, "ink", 1)
    R(a, [9, c + 5, 14, c + 10], "shell", 1)                                           # the pot
    for x in range(9, 15):
        a.put(x, c + 5, "citrine", 0), a.put(x, c + 6, "citrine", 1)
    a.put(11, c + 7, "citrine", 1)


def w_key_gold_d(a):
    """The plain one's twin from the other side: a golden shaft, a silver guard."""
    c = CY
    hbar(a, 5, 44, c, 1, "gold")
    R(a, [43, c - 2, 44, c + 2], "ruby", 1)
    key_guard(a, c, "iron")
    hbar(a, 47, 54, c, 1, "black")
    R(a, [5, c + 2, 12, c + 7], "gold", 1)
    for x in (7, 10):
        clear(a, [x, c + 6, x, c + 7])
    a.put(8, c + 4, "gold", 2), a.put(9, c + 4, "gold", 2)


# ---- more swords of light --------------------------------------------------------------------------------------------------

def light_hilt(a, hx, c, mat, trim, glass, r=6):
    """What the swords of light share at her end: the ring of glass, the long grip, the small ring at its end."""
    E(a, [hx - r, c - r, hx + r, c + r], mat)
    E(a, [hx - r + 2, c - r + 2, hx + r - 2, c + r - 2], glass, 1)
    for i in range(24):
        t = i / 24 * 2 * math.pi
        a.put(int(round(hx + (r - 2.4) * math.cos(t))), int(round(c + (r - 2.4) * math.sin(t))), trim, 0)
    a.put(hx, c, "white", 0)
    hbar(a, hx + r, hx + r + 17, c, 1, mat)
    for x in range(hx + r + 3, hx + r + 16, 4):
        a.put(x, c, trim, 0)
    loop(a, hx + r + 20, c, 3, 3, mat, 2)


def light_stage(a, body, edge, trim, slit, glass, grip, last=False):
    """The sword of light in its second and third stage: the same sword as the first (the ring of glass, the long grip in line
    with its back, the small ring at the end), grown broader, pointed, with a horn on its back and a fin below."""
    c, o = a.h // 2 - 4, 26
    q = c + 4
    for pts in ([(o + 30, q - 8), (o + 41, q - 16), (o + 45, q - 8)], [(o + 28, q + 9), (o + 39, q + 15), (o + 45, q + 8)]):
        P(a, pts, body, 1)
        L(a, [pts[0], pts[1]], trim, 0)
    P(a, [(o - 22, q + 3), (o - 6, q - 4), (o + 8, q - 7), (o + 36, q - 8), (o + 36, q + 9), (o + 8, q + 10), (o - 8, q + 8)], body, 1)
    for x in range(o - 21, o + 37):
        ys = column(a, x, body)
        a.put(x, ys[0], edge, 0), a.put(x, ys[-1], edge, 2)
        if len(ys) > 8:
            a.put(x, ys[0] + 1, trim, 0), a.put(x, ys[-1] - 1, trim, 0)
    P(a, [(o - 14, q + 3), (o + 2, q), (o + 32, q - 1), (o + 32, q + 2), (o + 2, q + 4)], slit, 1)       # the long opening
    for x in range(o - 10, o + 32):
        a.put(x, q + 1, "white", 0)
    for x0 in (o + 8, o + 20):
        R(a, [x0, q - 5, x0 + 6, q - 4], slit, 2), R(a, [x0 + 2, q + 6, x0 + 8, q + 7], slit, 2)
    E(a, [o + 34, q - 8, o + 50, q + 8], body)                                         # the ring
    E(a, [o + 37, q - 5, o + 47, q + 5], glass, 1)
    for i in range(36):
        t = i / 36 * 2 * math.pi
        a.put(int(round(o + 42 + 5.6 * math.cos(t))), int(round(q + 5.6 * math.sin(t))), trim, 0)
    a.put(o + 42, q, "white", 0), a.put(o + 41, q - 1, "white", 0)
    P(a, [(o + 46, q + 4), (o + 58, q + 4), (o + 62, q), (o + 63, q + 1), (o + 59, q + 6), (o + 46, q + 6)], body, 1)       # the bar below the grip
    for x in range(o + 50, o + 59):
        a.put(x, q + 4, trim, 0)
    hbar(a, o + 48, o + 65, c, 1, grip)
    for x in range(o + 52, o + 64, 3):
        a.put(x, c, trim, 0)
    E(a, [o + 63, c - 3, o + 69, c + 3], grip)
    clear(a, [o + 65, c - 1, o + 67, c + 1])
    if last:
        clear(a, [o + 68, c - 1, o + 69, c + 1])                                       # in the last stage the end ring has opened


def w_light_two(a):
    """The second stage: the red has darkened, the openings glow blue."""
    light_stage(a, "garnet", "ruby", "ice", "topaz", "topaz", "garnet")


def w_light_dark(a):
    """A god's: black iron, a ring that burns pale blue, red thorns growing out of it on every side."""
    c = a.h // 2
    for pts in ([(50, c - 4), (42, c - 12), (36, c - 10)], [(44, c - 4), (34, c - 15), (30, c - 12)], [(36, c - 3), (26, c - 9)], [(28, c - 3), (20, c - 8)],
                [(58, c - 6), (60, c - 16), (56, c - 18)], [(62, c - 6), (70, c - 15)]):
        L(a, pts, "garnet", 1)                                                         # thorns
        L(a, vflip(pts, c), "garnet", 2)
        a.put(pts[-1][0], pts[-1][1], "ruby", 0)
    P(a, [(2, c), (10, c - 4), (52, c - 5), (52, c + 5), (10, c + 4)], "black", 1)
    for x in range(4, 53):
        ys = column(a, x, "black")
        a.put(x, ys[0], "dgrey", 0), a.put(x, ys[-1], "black", 2)
    for x in range(14, 50, 3):
        a.put(x, c, "tin", 0)                                                          # rivets down the middle
    P(a, [(2, c), (10, c - 4), (14, c), (10, c + 4)], "tin", 1)
    a.put(6, c, "topaz", 0), a.put(7, c, "white", 0)
    for pts in ([(48, c - 5), (54, c - 12), (56, c - 5)],):
        P(a, pts, "tin", 0), P(a, vflip(pts, c), "tin", 2)                             # silver wings
    light_hilt(a, 58, c, "black", "topaz", "light", 7)


def w_light_true(a):
    """The third stage, the true one: no red left, only pale light. A long, straight, two-edged blade, open down its middle
    where the light runs, a broad point, the ring of glass at its base with a wing swept back on either side."""
    c, o = a.h // 2, 40                                                                # symmetric: the grip is on the blade's own line
    q = c
    for pts in ([(o + 36, q - 7), (o + 50, q - 15), (o + 56, q - 14), (o + 46, q - 6)],):
        P(a, pts, "light", 1), P(a, vflip(pts, q), "light", 1)                         # the wings behind the ring
        L(a, [pts[0], pts[1]], "white", 0), L(a, vflip([pts[0], pts[1]], q), "ice", 1)
    P(a, [(o - 38, q), (o - 24, q - 8), (o + 36, q - 8), (o + 36, q + 8), (o - 24, q + 8)], "light", 1)
    for x in range(o - 37, o + 37):
        ys = column(a, x, "light")
        a.put(x, ys[0], "ice", 0), a.put(x, ys[-1], "ice", 2)
        if len(ys) > 8:
            a.put(x, ys[0] + 1, "white", 0), a.put(x, ys[-1] - 1, "white", 0)
    P(a, [(o - 28, q), (o - 20, q - 3), (o + 33, q - 3), (o + 33, q + 3), (o - 20, q + 3)], "topaz", 1)   # the open middle
    for x in range(o - 26, o + 33):
        a.put(x, q, "white", 0)
        if x > o - 20:
            a.put(x, q - 3, "ice", 2), a.put(x, q + 3, "ice", 2)
    for x0 in (o - 12, o + 4, o + 20):
        R(a, [x0, q - 6, x0 + 7, q - 6], "topaz", 1), R(a, [x0, q + 6, x0 + 7, q + 6], "topaz", 1)
        R(a, [x0 + 3, q - 2, x0 + 4, q + 2], "light", 1)                               # bridges across the opening
    E(a, [o + 33, q - 9, o + 51, q + 9], "light")                                      # the ring
    E(a, [o + 36, q - 6, o + 48, q + 6], "topaz", 1)
    for i in range(40):
        t = i / 40 * 2 * math.pi
        a.put(int(round(o + 42 + 6.6 * math.cos(t))), int(round(q + 6.6 * math.sin(t))), "white", 0)
    a.put(o + 42, q, "white", 0), a.put(o + 41, q - 1, "white", 0), a.put(o + 43, q + 1, "ice", 0)
    hbar(a, o + 50, o + 65, c, 1, "ice")
    for x in range(o + 53, o + 64, 3):
        a.put(x, c, "white", 0)
    E(a, [o + 63, c - 3, o + 69, c + 3], "ice")
    clear(a, [o + 65, c - 1, o + 67, c + 1])
    clear(a, [o + 68, c - 1, o + 69, c + 1])                                           # the end ring has opened


def w_light_twin(a):
    """The twin swords locked together: two straight prongs of grey-green metal side by side, saw teeth along the outer edge
    of each, a red vein down each, under a winged hilt with a three-cornered sign."""
    c = a.h // 2
    for s in (-1, 1):
        for x0 in range(13, 52, 7):
            P(a, [(x0, c + s * 6), (x0 - 3, c + s * 9), (x0 + 4, c + s * 6)], "turquoise", 0 if s < 0 else 2)      # the teeth, raked toward the point
        P(a, [(2, c + s * 3), (9, c + s * 2), (54, c + s * 2), (54, c + s * 6), (10, c + s * 6)], "slate", 1)
        for x in range(3, 55):
            ys = column(a, x, "slate")
            ys = [y for y in ys if (y - c) * s > 0]
            if ys:
                a.put(x, ys[0] if s < 0 else ys[-1], "turquoise", 0 if s < 0 else 2)   # the outer edge
                a.put(x, ys[-1] if s < 0 else ys[0], "turquoise", 1)                   # the inner one
        for x in range(10, 54):
            a.put(x, c + s * 4, "garnet", 0 if x % 3 else 1)                           # the vein
    for pts in ([(52, c - 11), (56, c - 15), (66, c - 12), (63, c - 4), (52, c - 3)],):
        P(a, pts, "turquoise", 1), P(a, vflip(pts, c), "turquoise", 2)                 # the wings of the hilt
        L(a, [pts[1], pts[2]], "turquoise", 0)
    for x, y in ((56, c - 10), (60, c - 9), (58, c - 6)):
        a.put(x, y, "slate", 2), a.put(x, 2 * c - y, "slate", 2)
    R(a, [52, c - 3, 63, c + 3], "slate", 1)
    P(a, [(55, c + 2), (58, c - 3), (61, c + 2)], "black", 1)                          # the sign
    a.put(58, c, "garnet", 0), a.put(57, c + 1, "garnet", 0), a.put(59, c + 1, "garnet", 0)
    hbar(a, 64, 78, c, 1, "slate", "turquoise", 3)
    for pts in ([(79, c - 1), (84, c - 4), (82, c)],):
        P(a, pts, "turquoise", 0), P(a, vflip(pts, c), "turquoise", 2)
    a.put(83, c, "turquoise", 1), a.put(84, c, "turquoise", 0)


def core_gem(a, x, y, mat):
    """The crystal at the heart of a core blade: a small cross."""
    R(a, [x - 3, y - 1, x + 3, y + 1], mat, 1)
    R(a, [x - 1, y - 3, x + 1, y + 3], mat, 1)
    a.put(x, y, "white", 0), a.put(x - 1, y - 1, mat, 0), a.put(x + 1, y + 3, mat, 2), a.put(x + 3, y + 1, mat, 2)


def w_core_fire(a):
    """Fire: a red blade with one cutting edge that opens along a jagged golden seam, fins on its back, and a guard that
    curves round under her hand."""
    c = a.h // 2
    P(a, [(2, c - 1), (20, c - 6), (50, c - 9), (62, c - 9), (62, c + 7), (40, c + 7), (16, c + 3)], "ruby", 1)
    for x in range(3, 63):
        ys = column(a, x, "ruby")
        a.put(x, ys[0], "ruby", 0), a.put(x, ys[-1], "white", 0)
        if len(ys) > 5:
            a.put(x, ys[-1] - 1, "ruby", 0)
    seam = [(8, c - 1), (20, c - 2), (23, c + 1), (36, c), (39, c - 3), (52, c - 2), (55, c + 1), (61, c)]
    L(a, [(x, y + 1) for x, y in seam], "garnet", 2)
    L(a, seam, "gold", 0)                                                              # where it opens
    L(a, [(26, c - 6), (48, c - 8)], "turquoise", 0), L(a, [(30, c + 5), (54, c + 5)], "turquoise", 1)
    for pts in ([(50, c - 9), (61, c - 18), (64, c - 9)], [(38, c - 8), (45, c - 14), (48, c - 9)]):
        P(a, pts, "ruby", 1)                                                           # the fins
        L(a, [pts[0], pts[1]], "gold", 0)
    core_gem(a, 57, c - 5, "teal")
    R(a, [62, c - 10, 65, c + 8], "gold", 1)
    for y in range(c - 10, c + 9):
        a.put(62, y, "gold", 0)
    hbar(a, 66, 86, c, 1, "black", "ruby", 3)
    L(a, [(65, c + 7), (72, c + 11), (83, c + 10), (89, c + 3), (88, c)], "gold", 1, 2)                  # the guard round her hand
    for x, y in ((72, c + 10), (78, c + 10), (84, c + 9)):
        a.put(x, y, "turquoise", 0)
    P(a, [(87, c - 3), (92, c - 1), (87, c + 1)], "gold")
    for x, y in ((5, c - 5), (3, c - 7), (9, c - 8), (13, c - 10), (6, c + 4)):
        a.put(x, y, "orange", 0)


def core_blade(a, body, rail, half):
    """What the three related core blades share: a long blade that tapers straight from the hilt to its point, a rail of
    another colour along both edges, a line of light down the middle."""
    c = a.h // 2
    P(a, [(2, c), (62, c - half), (62, c + half)], body, 1)
    for x in range(3, 63):
        ys = column(a, x, body)
        a.put(x, ys[0], rail, 0), a.put(x, ys[-1], rail, 2)
        if len(ys) > 7:
            a.put(x, ys[0] + 1, rail, 1), a.put(x, ys[-1] - 1, rail, 1)
    return c


def w_core_light(a):
    """Light, the fire blade's sister: a broad spearhead in white framed with gold, gold chevrons stacked down its middle
    toward the point, the teal crystal at their root, two pairs of long white-and-gold wings at its base (one pair swept
    forward, one back), a long braided gold grip that ends in a fork."""
    c = a.h // 2
    for pts in ([(55, c - 7), (49, c - 20), (60, c - 8)], [(59, c - 6), (74, c - 16), (64, c - 4)]):
        P(a, pts, "plush", 1), P(a, vflip(pts, c), "plush", 1)                         # the wings
        L(a, [pts[0], pts[1]], "gold", 0), L(a, vflip([pts[0], pts[1]], c), "gold", 1)
        L(a, [pts[1], pts[2]], "gold", 1), L(a, vflip([pts[1], pts[2]], c), "gold", 2)
    P(a, [(2, c), (30, c - 6), (50, c - 9), (59, c - 6), (59, c + 6), (50, c + 9), (30, c + 6)], "plush", 1)     # the spearhead
    for x in range(3, 60):
        ys = column(a, x, "plush")
        ys = [y for y in ys if abs(y - c) <= 9]
        a.put(x, ys[0], "gold", 0), a.put(x, ys[-1], "gold", 2)
        if len(ys) > 6:
            a.put(x, ys[0] + 1, "gold", 1), a.put(x, ys[-1] - 1, "gold", 1)
        if len(ys) > 12 and x < 50:
            a.put(x, ys[0] + 3, "teal", 0 if x % 5 else 1), a.put(x, ys[-1] - 3, "teal", 1)      # lines of light inside the frame
    for x in range(8, 30):
        a.put(x, c, "teal", 0 if x % 4 else 1)
    for x0 in (28, 34, 40, 46):
        L(a, [(x0 + 5, c - 4), (x0, c), (x0 + 5, c + 4)], "gold", 0 if x0 % 4 else 1, 2)     # the chevrons
    for x, y in ((52, c - 6), (56, c - 4), (52, c + 6), (56, c + 4)):
        a.put(x, y, "black", 1), a.put(x + 1, y, "black", 1)
    core_gem(a, 53, c, "teal")
    R(a, [60, c - 5, 63, c + 5], "plush", 1)                                           # the collar
    for y in range(c - 5, c + 6):
        a.put(60, y, "black", 1), a.put(63, y, "gold", 1)
    hbar(a, 64, 89, c, 1, "gold", "brown", 3)                                          # the braided grip
    for pts in ([(90, c - 1), (97, c - 5), (94, c)],):
        P(a, pts, "gold", 0), P(a, vflip(pts, c), "gold", 2)                           # the fork at its end
    a.put(91, c, "teal", 0), a.put(92, c, "teal", 1)


def w_core_true(a):
    """The true one, what the other two are halves of: the same taper, broader, in white and bright cyan, a crown of cyan
    spikes round the hilt, a ring behind it, an arrowhead at the end."""
    c = a.h // 2
    for pts in ([(50, c - 9), (59, c - 22), (61, c - 10)], [(57, c - 10), (73, c - 20), (67, c - 9)], [(61, c - 8), (81, c - 14), (70, c - 6)]):
        P(a, pts, "teal", 0), P(a, vflip(pts, c), "teal", 1)                           # the spikes
        L(a, [pts[0], pts[1]], "white", 0), L(a, vflip([pts[0], pts[1]], c), "plush", 1)
    loop(a, 66, c, 5, 9, "tin", 2)                                                     # the ring
    core_blade(a, "plush", "teal", 10)
    for x in range(20, 62):
        ys = column(a, x, "plush")
        if len(ys) > 6:
            a.put(x, ys[0], "slate", 2), a.put(x, ys[-1], "slate", 2)                  # a dark line inside the cyan
    L(a, [(10, c), (56, c)], "teal", 0)
    for x in (22, 32, 42):
        a.put(x, c - 1, "slate", 1), a.put(x, c + 1, "slate", 1), a.put(x - 1, c, "white", 0)
    P(a, [(40, c - 3), (54, c - 6), (54, c - 2)], "slate", 1), P(a, [(40, c + 3), (54, c + 6), (54, c + 2)], "slate", 2)
    core_gem(a, 57, c, "teal")
    hbar(a, 63, 84, c, 1, "slate", "tin", 2)
    P(a, [(84, c - 7), (95, c), (84, c + 7), (88, c)], "teal")                         # the arrowhead
    P(a, [(86, c - 3), (92, c), (86, c + 3), (89, c)], "plush", 0)


def w_core_dark(a):
    """Dark, the counter to the other three: a black blade curved like a sabre, gold work along it and gold studs on its
    back, a hooked point; at its base a great ring that glows pink round a purple crystal, a fan of gold spikes behind the
    ring, a long black grip with a pink light at its end."""
    c = a.h // 2
    mid = lambda x: c + 3 - 0.0035 * (x - 50) ** 2
    half = lambda x: 1.2 + 5.3 * min(1.0, (x - 3) / 24)
    for ang in (-118, -98, -78, -58, -38):                                             # the fan of spikes
        t = math.radians(ang)
        ux, uy = math.cos(t), math.sin(t)
        P(a, [(62 + ux * 8 - uy * 1.6, c + uy * 8 + ux * 1.6), (62 + ux * 18, c + uy * 18), (62 + ux * 8 + uy * 1.6, c + uy * 8 - ux * 1.6)], "gold", 0)
    ribbon(a, 3, 56, mid, half, "black", "dgrey")
    P(a, [(3, int(mid(3)) + 1), (9, int(mid(9) - half(9)) - 4), (12, int(mid(12) - half(12)))], "black", 1)      # the hook on the point's back
    for x in range(8, 56):
        y0, y1 = int(round(mid(x) - half(x))), int(round(mid(x) + half(x)))
        a.put(x, y1, "tin", 1)                                                         # the cutting edge
        if x > 14:
            a.put(x, int(round(mid(x) + 2 + 1.3 * math.sin(x * 0.55))), "gold", 0 if x % 3 else 1)        # the gold work
        if x > 18 and x % 7 == 0:
            a.put(x, y0 + 2, "gold", 0), a.put(x + 1, y0 + 2, "gold", 1), a.put(x, y0 + 3, "gold", 2)    # studs along the back
    L(a, [(54, c - 3), (40, int(mid(40)) - 1)], "pink", 0), L(a, [(54, c + 1), (44, int(mid(44)))], "pink", 1)   # light running out of the ring
    E(a, [51, c - 11, 73, c + 11], "black")                                            # the ring
    for r, lo, hi, tone in ((9.3, 20, 340, 0), (6.6, 100, 380, 1), (7.9, 200, 300, 0)):
        for d in range(lo, hi, 4):
            t = math.radians(d)
            a.put(int(round(62 + r * math.cos(t))), int(round(c + r * math.sin(t))), "pink", tone)
    core_gem(a, 62, c, "amethyst")
    a.put(53, c - 9, "gold", 0), a.put(71, c + 9, "gold", 1), a.put(53, c + 9, "gold", 1)
    hbar(a, 73, 88, c, 1, "black", "dgrey", 3)
    R(a, [89, c - 2, 92, c + 2], "black", 1)                                           # the fitting at the end, a light in it
    a.put(90, c, "pink", 0), a.put(91, c, "pink", 1), a.put(90, c - 1, "pink", 1)
    P(a, [(93, c - 3), (96, c), (93, c + 3)], "gold")
    for x, y in ((6, c - 9), (11, c - 12), (16, c - 10)):
        a.put(x, y, "violet", 0)


# ---- key chains and other dangling things (HANGING): every key sword has one. It is NOT part of the sword's picture: it hangs from a point on the guard and swings --

def charm(draw, size=(9, 9)):
    a = Art(*size)
    draw(a)
    return a.render()


def ch_mouse(mat):
    def draw(a):
        E(a, [2, 3, 6, 7], mat)
        R(a, [1, 1, 2, 2], mat, 1), R(a, [6, 1, 7, 2], mat, 1)
    return draw


def ch_star(a):
    P(a, [(4, 0), (5, 3), (8, 4), (5, 5), (4, 8), (3, 5), (0, 4), (3, 3)], "gold")
    a.put(4, 4, "white", 0)


def ch_crown(a):
    R(a, [1, 4, 7, 7], "black", 1)
    for x, y0 in ((1, 2), (4, 1), (7, 2)):
        R(a, [x, y0, x, 3], "black", 0)
    a.put(4, 5, "violet", 0), a.put(4, 6, "violet", 2)


def ch_cross(a):
    R(a, [3, 0, 5, 8], "ruby", 1), R(a, [0, 3, 8, 5], "ruby", 1)
    for x, y in ((4, 0), (0, 4), (8, 4), (4, 8)):
        a.put(x, y, "gold", 0)
    a.put(4, 4, "black", 1)


def ch_wheel(a):
    loop(a, 4, 4, 3, 3, "ruby", 2)
    for x, y in ((4, 0), (0, 4), (8, 4), (4, 8)):
        a.put(x, y, "tin", 0)


def ch_pumpkin(a):
    E(a, [1, 2, 7, 8], "orange")
    a.put(3, 4, "ink", 1), a.put(5, 4, "ink", 1), a.put(3, 6, "ink", 1), a.put(4, 6, "ink", 1), a.put(5, 6, "ink", 1), a.put(4, 1, "green", 2)


def ch_twin(a):
    R(a, [3, 0, 5, 8], "black", 1), R(a, [0, 3, 8, 5], "plush", 1)
    a.put(4, 4, "tin", 0)


def ch_heart(mat, dot):
    def draw(a):
        P(a, [(1, 2), (3, 1), (4, 3), (5, 1), (7, 2), (7, 4), (4, 8), (1, 4)], mat)
        a.put(4, 4, dot, 0)
    return draw


def ch_pot(a):
    R(a, [2, 2, 6, 8], "shell", 1)
    R(a, [1, 2, 7, 3], "citrine", 0)
    a.put(3, 5, "shell", 0), a.put(6, 8, "shell", 2)


def ch_dark_heart():
    """A black heart rimmed in red with a red cross over it, drawn out below into a stem, two barbs and a point. Its rim is
    its outline, so it is given as finished pixels (11 x 16), not drawn on an Art canvas."""
    rows = ("..RRR.RRR..",
            ".RBBBRBBBR.",
            "RXBBBBBBBXR",
            "RBXBBBBBXBR",
            "RBBXBBBXBBR",
            ".RBBXBXBBR.",
            ".RBBBXBBBR.",
            "..RBXBXBR..",
            "..RXBBBXR..",
            "...RBBBR...",
            "...RBBBR...",
            "RRRRBBBRRRR",
            "RBBBBBBBBBR",
            ".RRRBBBRRR.",
            "....RBR....",
            ".....R.....")
    tones = {"R": M["ruby"][1], "X": M["ruby"][1], "B": M["black"][2]}
    px = np.zeros((len(rows), len(rows[0]), 4), dtype=np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                px[y, x] = (*rgb(tones[ch]), 255)
    return px
ch_dark_heart.raw = True


def ch_eye(a):
    """A spiked silver star with a blue cat's eye in it."""
    P(a, [(4, 0), (5, 3), (8, 4), (5, 5), (4, 8), (3, 5), (0, 4), (3, 3)], "tin")
    for x, y in ((1, 1), (7, 1), (1, 7), (7, 7)):
        a.put(x, y, "tin", 1)
    R(a, [3, 3, 5, 5], "topaz", 1)
    for y in (3, 4, 5):
        a.put(4, y, "black", 1)


# sword id -> where the chain is fastened (in the sword's picture), its charm, how many links, the links' colour
KEYCHAINS = {
    "w_key_gold": ((56, CY + 4), ch_mouse("gold"), 5, "tin"),
    "w_key_white": ((56, CY + 3), ch_star, 5, "tin"),
    "w_key_black": ((77, 23 + 2), ch_crown, 5, "dgrey"),
    "w_key_cross": ((143, 23 + 2), ch_cross, 8, "tin"),
    "w_key_flame": ((57, CY + 2), ch_wheel, 5, "tin"),
    "w_key_pumpkin": ((57, CY + 2), ch_pumpkin, 5, "dgrey"),
    "w_key_twin": ((57, CY + 2), ch_twin, 5, "tin"),
    "w_key_ultima": ((81, 20 + 2), ch_heart("gold", "plush"), 6, "gold"),
    "w_key_dawn": ((76, 20 + 1), ch_dark_heart, 5, "tin", (11, 16), "chain"),
    "w_key_honey": ((57, CY + 2), ch_pot, 5, "tin"),
    "w_key_eye": ((73, 20 + 2), ch_eye, 5, "tin"),
    "w_key_gold_d": ((56, CY + 4), ch_mouse("iron"), 5, "tin"),
}


def ch_beast(a):
    """A beast's head with a mane, in dull metal."""
    P(a, [(0, 2), (3, 0), (6, 1), (8, 4), (5, 8), (2, 6)], "tin")
    for x, y in ((0, 2), (2, 0), (5, 0), (8, 3)):
        a.put(x, y, "tin", 0)                                                          # the mane's points
    a.put(3, 3, "black", 1), a.put(5, 6, "dgrey", 2), a.put(4, 7, "white", 0)


def ch_tassel(a):
    """A tassel: a gold knot, red threads."""
    R(a, [2, 0, 4, 1], "gold", 0)
    P(a, [(2, 2), (4, 2), (6, 9), (3, 11), (0, 9)], "red")
    for y in range(4, 10, 2):
        a.put(3, y, "red", 2)
    a.put(1, 6, "red", 0)


def ch_cloth(a):
    """A strip of red cloth with a gold hem."""
    P(a, [(2, 0), (6, 0), (8, 14), (0, 14)], "red")
    L(a, [(4, 1), (4, 11)], "red", 2)
    for x in range(0, 9):
        if a.mat[13, x]:
            a.put(x, 13, "gold", 1), a.put(x, 14, "gold", 2)


# The same for other weapons with something dangling: id -> fastening point, the thing, how many links, their colour, the thing's
# size, and "cord" for an unbroken string instead of chain links.
HANGING = dict(KEYCHAINS)
HANGING.update({
    "w_gunblade": ((66, 16 + 13), ch_beast, 5, "tin", (9, 9), "chain"),
    "w_hunter_hammer": ((98, 22 + 2), ch_tassel, 4, "red", (7, 12), "cord"),
    "w_water_sword": ((89, 20 + 4), ch_cloth, 0, "red", (9, 15), "cord"),
})
SHIFT = {}                                                      # id -> (columns cut off at the left, columns added at column 50) by weapon()


def keychain(sword):
    """A key sword's chain hanging straight down: the picture, and the point in it that is fastened to the guard (its top
    middle). In the game it is to be a string of links that swings from that point; here it only hangs."""
    if sword not in HANGING:
        return None
    at, draw, links, mat = HANGING[sword][:4]
    size, kind = (HANGING[sword][4:] + ((9, 9), "chain"))[:2] if len(HANGING[sword]) > 4 else ((9, 9), "chain")
    left, more = SHIFT.get(sword, (0, 0))                                              # the point in the picture as weapon() hands it out
    at = (at[0] + (more if at[0] >= 50 else 0) - left, at[1])
    ch = draw() if getattr(draw, "raw", False) else charm(draw, size)
    mid = size[0] // 2
    px = np.zeros((links * 2 + size[1], size[0], 4), dtype=np.uint8)
    for i in range(links * 2):
        if kind == "cord":
            px[i, mid] = (*rgb(M[mat][1 if i % 3 else 2]), 255)
            continue
        px[i, mid] = (*rgb(M[mat][0 if i % 2 == 0 else 3]), 255)                       # a link, a gap between links
        if i % 4 == 0:
            px[i, mid - 1] = px[i, mid + 1] = (*rgb(M[mat][2]), 255)
    over(px, ch, 0, links * 2)
    return at, px, (mid, 0)


def hanging_parts(sword):
    """The same in parts, for the game, where it swings: the fastening point in the weapon's picture, the thing at the end as
    its own picture, and what the game needs to draw the links itself."""
    if sword not in HANGING:
        return None
    at, draw, links, mat = HANGING[sword][:4]
    size, kind = (HANGING[sword][4:] + ((9, 9), "chain"))[:2] if len(HANGING[sword]) > 4 else ((9, 9), "chain")
    left, more = SHIFT.get(sword, (0, 0))
    at = (at[0] + (more if at[0] >= 50 else 0) - left, at[1])
    ch = draw() if getattr(draw, "raw", False) else charm(draw, size)
    return at, ch, {"top": [size[0] // 2, 0], "links": links, "kind": "cloth" if links == 0 else kind, "tones": list(M[mat])}


def with_chain(px, sword):
    """The sword's picture with its chain hanging from it (for the sheet's large view)."""
    k = keychain(sword)
    if not k:
        return px
    at, ch, top = k
    out = np.zeros((max(px.shape[0], at[1] + ch.shape[0]), max(px.shape[1], at[0] + ch.shape[1]), 4), dtype=np.uint8)
    over(out, px, 0, 0)
    over(out, ch, at[0] - top[0], at[1] - top[1])
    return out


# Weapons on the sheet that the game does not get (none now).
NOT_IN_GAME = set()
GREAT = {"w_deity_sword", "w_wave_sword", "w_hunter_hammer", "w_key_cross", "w_slab_sword", "w_evil_sword", "w_fairy_sword", "w_bone_blade", "w_long_katana"}      # the great size class


# id, label on the sheet, drawing, canvas (width, height), where her fist closes round it, how far it is tipped up in her hand on the sheet
# (and for a few, how many columns longer the grip is made).
# The grip row is the canvas's middle row (the pickaxe's CY on the 58 x 31 ones).
WEAPONS = [
    ("w_crowbar", "Red crowbar", w_crowbar, (PW, PH), (50, CY), 25),
    ("w_portal_gun", "Portal gun", w_portal_gun, (PW, PH), (48, CY + 6), 0),
    ("w_gravity_gun", "Gravity gun", w_gravity_gun, (PW, PH), (48, CY + 6), 0),
    ("w_gunblade", "Gun sword", w_gunblade, (72, 33), (62, 16 + 6), 0),
    ("w_foam_pistol", "Foam revolver", w_foam_pistol, (48, 27), (41, 11 + 9), 0),
    ("w_foam_burst", "Foam burst rifle", w_foam_burst, (86, 34), (62, 13 + 10), 0),
    ("w_foam_dmr", "Foam marksman rifle", w_foam_dmr, (114, 36), (82, 15 + 10), 0),
    ("w_foam_shotgun", "Foam pump shotgun", w_foam_shotgun, (94, 32), (74, 14 + 10), 0),
    ("w_key_gold", "Key sword, the plain one", w_key_gold, (PW, PH), (50, CY), 35),
    ("w_key_white", "Key sword, white", w_key_white, (PW, PH), (50, CY), 35),
    ("w_key_black", "Key sword, black", w_key_black, (80, 47), (67, 23), 35),
    ("w_key_cross", "Crossed key sword", w_key_cross, (148, 47), (132, 23), 35),
    ("w_slab_sword", "Slab sword", w_slab_sword, (134, 41), (120, 20), 35),
    ("w_hero_sword", "Hero's sword", w_hero_sword, (64, 31), (52, 15), 35),
    ("w_forest_sword", "Forest sword", w_forest_sword, (45, 27), (33, 13), 35),
    ("w_gilded_sword", "Gilded sword", w_gilded_sword, (60, 29), (48, 14), 35),
    ("w_fairy_sword", "Great fairy sword", w_fairy_sword, (108, 45), (91, 22), 35),
    ("w_long_katana", "Very long katana", w_long_katana, (108, 31), (96, 15), 35),
    ("w_evil_sword", "Living sword", w_evil_sword, (148, 51), (130, 25), 35),
    ("w_spirit_sword", "Crystal sword", w_spirit_sword, (66, 35), (53, 17), 35),
    ("w_water_sword", "Water sword", w_water_sword, (96, 41), (78, 20), 35),
    ("w_light_off", "Sword of light, asleep", w_light_off, (122, 35), (50 + 57, 13), 35),
    ("w_light_on", "Sword of light, awake", w_light_on, (122, 35), (50 + 57, 13), 35),
    ("w_bone_blade", "Hunter's bone blade", w_bone_blade, (122, 53), (102, 26), 35),
    ("w_hunter_hammer", "Hunter's hammer", w_hunter_hammer, (106, 45), (79, 22), 25),
    ("w_deity_sword", "Twin-bladed sword", w_deity_sword, (98, 33), (83, 16), 35),
    ("w_wave_sword", "Wave sword", w_wave_sword, (100, 41), (83, 20), 35),
    ("w_key_flame", "Key sword, flame", w_key_flame, (PW, PH), (50, CY), 35),
    ("w_key_pumpkin", "Key sword, pumpkin", w_key_pumpkin, (PW, PH), (50, CY), 35),
    ("w_key_twin", "Key sword, black and white", w_key_twin, (PW, PH), (50, CY), 35),
    ("w_key_eye", "Key sword, the watching eye", w_key_eye, (80, 41), (62, 20), 35),
    ("w_key_ultima", "Key sword, the finest", w_key_ultima, (86, 41), (71, 20), 35),
    ("w_key_dawn", "Key sword, toward the dawn", w_key_dawn, (80, 41), (65, 20), 35),
    ("w_key_honey", "Key sword, honey", w_key_honey, (PW, PH), (50, CY), 35),
    ("w_key_gold_d", "Key sword, the golden twin", w_key_gold_d, (PW, PH), (50, CY), 35),
    ("w_light_two", "Sword of light, second stage", w_light_two, (98, 41), (26 + 57, 16), 35),
    ("w_light_dark", "Sword of light, a god's", w_light_dark, (92, 41), (74, 20), 35),
    ("w_light_true", "Sword of light, third stage", w_light_true, (112, 41), (40 + 57, 20), 35),
    ("w_light_twin", "Sword of light, the twins joined", w_light_twin, (88, 35), (71, 17), 35),
    ("w_core_fire", "Core blade, fire", w_core_fire, (96, 45), (76, 22), 35),
    ("w_core_light", "Core blade, light", w_core_light, (100, 47), (76, 23), 35),
    ("w_core_true", "Core blade, the two as one", w_core_true, (98, 51), (75, 25), 35),
    ("w_core_dark", "Core blade, dark", w_core_dark, (98, 45), (80, 22), 35),
]

WEAPONS += lily_basic.WEAPONS                                      # the basic weapons: each type in each material
WEAPONS += [lily_evil.WEAPON]
PLUSH += lily_zodiac.PLUSH                 # the twelve animals of the Chinese calendar
WEAPONS += lily_weapons2.WEAPONS
GREAT |= lily_weapons2.GREAT
WEAPONS += lily_basic_magic.WEAPONS                                # the basic wands, staffs and shields
import lily_sets
WEAPONS += lily_sets.WEAPONS + lily_sets.OFF_ROWS                                       # the themed sets
HANGING.update(lily_sets.HANGING)
import lily_wands
WEAPONS += lily_wands.WEAPONS                                      # the special wands
HANGING.update(lily_wands.HANGING)
CASTERS = {**lily_weapons2.CASTERS, **lily_basic_magic.CASTERS, **lily_sets.CASTERS, **lily_wands.CASTERS}
import lily_instruments
WEAPONS += lily_instruments.WEAPONS
INSTRUMENTS = lily_instruments.IDS
GREAT |= lily_basic.GREAT | lily_sets.GREAT


def weapon(entry):
    """The picture and the point her (near) fist closes round it."""
    fn, (w, h), at = entry[2], entry[3], entry[4]
    a = Art(w, h)
    fn(a)
    px = a.render()
    if len(entry) > 6:                              # an older drawing with a grip only a fist long: two of its columns are repeated
        px = px[:, list(range(0, 50)) + [50, 51] * (entry[6] // 2) + list(range(50, w))]
    left = int(np.nonzero(px[..., 3].any(axis=0))[0].min())
    SHIFT[entry[0]] = (left, (entry[6] // 2) * 2 if len(entry) > 6 else 0)
    return px[:, left:], (at[0] - left, at[1])


def turned(px, at, deg):
    """The picture turned about `at` by deg (the point rises), nearest pixel as the game turns a tool; returns it and where `at` is in it."""
    if not deg:
        return px, at
    h, w = px.shape[:2]
    r = int(math.ceil(max(math.hypot(x - at[0], y - at[1]) for x in (0, w) for y in (0, h)))) + 1
    out = np.zeros((2 * r + 1, 2 * r + 1, 4), dtype=np.uint8)
    co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    for v in range(-r, r + 1):
        for u in range(-r, r + 1):
            sx, sy = int(round(at[0] + u * co + v * si)), int(round(at[1] - u * si + v * co))
            if 0 <= sx < w and 0 <= sy < h:
                out[v + r, u + r] = px[sy, sx]
    return out, (r, r)


def sheet3(path):
    """The weapons' review sheet: each one large, and held out in her hand for its size."""
    K, KH, gap, label, per_row = 4, 3, 28, 22, 4
    blocks, labels = [], []
    y, width = gap, 0
    labels.append((gap, y, "WEAPONS   (large, and in her fist at three times her size on screen)"))
    y += label
    row_h, x = 0, gap
    for i, entry in enumerate(WEAPONS):
        name = entry[1] + ("   (great)" if entry[0] in GREAT else "")
        px, at = weapon(entry)
        b = big(with_chain(px, entry[0]), K)
        try:
            h = big(in_hand(px, at, entry[5], keychain(entry[0])), KH)
        except Exception as e:
            print("in-hand view skipped:", e)
            h = np.zeros((8, 8, 4), dtype=np.uint8)
        labels.append((x, y, name))
        blocks.append((b, x, y + label))
        blocks.append((h, x, y + label + b.shape[0] + 6))
        row_h = max(row_h, label + b.shape[0] + 6 + h.shape[0])
        x += max(b.shape[1], h.shape[1]) + gap
        width = max(width, x)
        if i % per_row == per_row - 1:
            x, y, row_h = gap, y + row_h + gap, 0
    y += row_h + gap
    img = np.zeros((y, width, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    for b, bx, by in blocks:
        over(img, b, bx, by)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for lx, ly, text in labels:
        d.text((lx, ly), text, fill=(236, 226, 207, 255))
    im.save(path)



# ---- the sheet ------------------------------------------------------------------------------------------------------------------

def in_hand(px, grip_at=None, deg=0, chain=None):
    """She holds a tool out in front of her, her fist closed round it at grip_at, the tool tipped up by deg: for its size
    against her and for how the hand sits on it, not a pose of the game."""
    import lily_bow as lb
    import lily_side as ls
    from lily_pixels import Canvas, MAT as LM
    body = lb.body_frame(False)
    sh = lb.shoulder()
    pad, top = 170, 130
    out = np.zeros((body.shape[0] + top, body.shape[1] + pad, 4), dtype=np.uint8)
    far = Canvas()
    far.paint(ls.arm_mask(ls.arm_joints((sh[0] + 0.5, sh[1] + 0.5), 62, 38))[0], "red_far")
    over(out, far.px, pad, top)
    over(out, body, pad, top)
    _, el, wr, b = ls.arm_joints(sh, 62, 22)
    fx, fy = wr[0] - math.sin(b) * 2.2, wr[1] + math.cos(b) * 2.2          # the fist's middle, a little past the wrist
    yy, xx = np.mgrid[0:ls.H, 0:ls.W]
    fist = (xx - fx) ** 2 + (yy - fy) ** 2 <= 2.9 ** 2
    near = Canvas()
    near.paint(ls.seg(sh, el, 3.6, 2.5) | ls.seg(el, wr, 2.5, 2.0) | fist, "red")
    t = math.radians(deg)
    ax, ay = math.cos(t), math.sin(t)                                      # along the handle
    cx, cy = int(round(fx)), int(round(fy))
    for k in (-1, 1):                                                      # the gaps between her fingers, across the handle
        for n in (-1, 0, 1, 2):
            near.dots([(int(round(fx + ax * k * 1.2 - ay * n)), int(round(fy + ay * k * 1.2 + ax * n)))], "red", 3)
    near.dots([(cx - 1, cy + 3), (cx + 1, cy + 3)], "claw", 0)
    pic, (gx, gy) = turned(px, grip_at or GRIP_NEAR, deg)
    over(out, pic, pad + cx - gx, top + cy - gy)
    if chain:                                                              # it hangs straight down however the sword is held
        (kx, ky), ch, ctop = chain
        g = grip_at or GRIP_NEAR
        dx, dy = kx - g[0], ky - g[1]
        hx, hy = dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t)
        over(out, ch, pad + cx + int(round(hx)) - ctop[0], top + cy + int(round(hy)) - ctop[1])
    over(out, near.px, pad, top)
    ys, xs = np.nonzero(out[..., 3])
    return out[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3]


def sheet(path):
    K, KH, gap, label = 8, 3, 28, 22
    blocks, labels = [], []                                     # (array, x, y) and (x, y, text)
    y = gap
    labels.append((gap, y, "PICKAXE: pick one (the lower tip is what strikes the ground)"))
    y += label
    x, row_h = gap, 0
    for name in PICKS:
        px = pickaxe(name)
        b = big(px, 6)
        try:
            h = big(in_hand(px), KH)
        except Exception as e:
            print("in-hand view skipped:", e)
            h = np.zeros((8, 8, 4), dtype=np.uint8)
        labels.append((x, y, name))
        blocks.append((b, x, y + label))
        blocks.append((h, x, y + label + b.shape[0] + 10))
        row_h = max(row_h, label + b.shape[0] + 10 + h.shape[0])
        x += max(b.shape[1], h.shape[1]) + gap
    width = x
    y += row_h + gap
    for title, n, draw, names, per_row in (("GEMS", len(GEMS), gem, [g[1] for g in GEMS], 6),
                                           ("DUDS", len(DUDS), dud, [d[1] for d in DUDS], 5)):
        labels.append((gap, y, title + "   (large, and at her size)"))
        y += label
        for i in range(n):
            px = draw(i)
            cell = px.shape[1] * K + 60
            cx = gap + (i % per_row) * cell
            cy = y + (i // per_row) * (px.shape[0] * K + label + 14)
            labels.append((cx, cy, names[i]))
            blocks.append((big(px, K), cx, cy + label))
            blocks.append((big(px, 2), cx + px.shape[1] * K + 6, cy + label))
            width = max(width, cx + cell)
        y += ((n + per_row - 1) // per_row) * (draw(0).shape[0] * K + label + 14) + gap
    img = np.zeros((y, width + gap, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    for b, bx, by in blocks:
        over(img, b, bx, by)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for lx, ly, text in labels:
        d.text((lx, ly), text, fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in PICKS:
        Image.fromarray(pickaxe(name), "RGBA").save(os.path.join(out, f"pickaxe_{name.split()[0]}.png"))
    for i, g in enumerate(GEMS):
        Image.fromarray(gem(i), "RGBA").save(os.path.join(out, f"gem_{g[0]}.png"))
    for i, d_ in enumerate(DUDS):
        Image.fromarray(dud(i), "RGBA").save(os.path.join(out, f"dud_{d_[0]}.png"))
    sheet(os.path.join(out, "sheet.png"))
    print("wrote", os.path.join(out, "sheet.png"))
    sheet2(os.path.join(out, "sheet2.png"))
    sheet3(os.path.join(out, "sheet3.png"))
    print("wrote", os.path.join(out, "sheet3.png"))
    print("wrote", os.path.join(out, "sheet2.png"))
