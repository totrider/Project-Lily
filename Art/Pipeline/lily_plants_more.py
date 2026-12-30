"""The other taskbar plants: fifteen crops, what she picks from each, their dishes, the jug and the drinks. Same sizes and
helpers as lily_plants.py (which has the first four).
Usage: python -I lily_plants_more.py <out_dir> [--sheet]   -> the game's pictures; with --sheet only the review sheet
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_cooking as lc
import lily_finds as lf
import lily_fish_more                               # noqa: F401  (the acorn's colours)
import lily_plants as lp
import lily_swing as lsw
from lily_plants import BASE, PH, PW, Small, col, cut, dots, mound, stem
from lily_pixels import MAT, ell, line, poly, rect, rgb

MAT.update({
    "dough": ("fffaf0", "f2e2c4", "cba878", "6b4a2c"),
    "flower_": ("e8ccff", "b684ec", "8050b8", "3a1c5c"),
    "bud": ("c060a0", "8c3474", "5c1c50", "2e0a28"),
    "paddy": ("c0e4f4", "6cb0d8", "3c7ca8", "143450"),
    "sack": ("ecd0a0", "c29c66", "8e6c40", "442e14"),
    "spud": ("f0d49a", "cba066", "9a7040", "4a3010"),
    "carrot": ("ffb060", "f07c1c", "b85408", "5a2602"),
    "onion": ("eeb0d8", "b44c94", "7c2468", "3a0a30"),
    "pumpkin": ("ffb050", "ea7410", "ac4c04", "541e00"),
    "chili": ("ff8060", "d8241c", "94100c", "440402"),
    "berry": ("ff7a90", "e42448", "a40c2c", "4a0212"),
    "cap": ("e89060", "b4542c", "7c3014", "3a1204"),
    "cream_": ("fffaec", "f0e0c0", "c8b088", "6a5434"),
    "petal": ("fff890", "fcd41c", "cc9400", "5c3c00"),
    "rhub": ("ff8aa0", "d03458", "901838", "440418"),
    "dleaf": ("70c058", "3c8c34", "226024", "0c2e0e"),
    "orange": ("ffc460", "fc9408", "c46800", "603000"),
    "bark": ("b08860", "80582e", "58381a", "281606"),
    "melon": ("b4e878", "6cb83c", "3c7c24", "143a0a"),
    "oat": ("fdf4d0", "e4d498", "b0a060", "54481c"),
    "gold": ("fffcd0", "ffd838", "d89800", "704800"),
    "glow": ("ffffff", "fff6b0", "ffe060", "c09000"),
    "glass": ("ffffff", "cfeaf4", "96c4d8", "42687c"),
    "juice": ("ffd070", "fca414", "cc7800", "603400"),
    "shake": ("ffd4dc", "f88ca0", "d05870", "602030"),
    "bmilk": ("fff8c8", "f8e47c", "ccb440", "60500c"),
    "cooler": ("d8ffb0", "a0e060", "68ac38", "24500e"),
    "cordial": ("ffb0c0", "e85878", "ac2848", "500c1c"),
})


def leaves(cv, mat, *boxes):
    for box in boxes:
        cv.paint(ell(*box), mat)


def lines(cv, mat, tone, *paths):
    for path in paths:
        cv.px[line(path)] = col(mat, tone)


def blade(cv, base, tip, wide, mat):
    """One pointed leaf from base to tip, with a lighter rib."""
    (ax, ay), (bx, by) = base, tip
    dx, dy = bx - ax, by - ay
    n = max((dx * dx + dy * dy) ** 0.5, 1.0)
    px, py = -dy / n * wide, dx / n * wide
    mx, my = ax + dx * 0.55, ay + dy * 0.55
    cv.paint(poly((ax, ay), (round(mx + px), round(my + py)), (bx, by), (round(mx - px), round(my - py))), mat)
    lines(cv, mat, 0, [(ax, ay), (round(mx), round(my))])


# ---- ripe plants (20 x 20, stood on the mound) --------------------------------------------------------------------------------

def potato(cv):                                   # an open sprawl: thin stems with pointed leaflets in pairs, purple flowers
    for path in ([(9, 15), (6, 9), (2, 7)], [(10, 15), (10, 8), (9, 3)], [(11, 15), (14, 9), (17, 8)]):
        cv.paint(line(path), "stem", shade=False)
    for x, y, dx in ((3, 6, -1), (4, 11, -1), (7, 6, -1), (7, 2, -1), (12, 3, 1), (13, 7, 1), (16, 11, 1), (16, 5, 1)):
        cv.paint(poly((x - 2 * dx, y + 1), (x, y - 1), (x + 2 * dx, y - 1), (x, y + 1)), "leaf")
    for x, y in ((10, 1), (2, 3)):
        dots(cv, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], "flower_", 1)
        dots(cv, [(x, y)], "petal", 1)
    mound(cv)
    leaves(cv, "spud", (2, 14, 7, 18), (12, 14, 18, 18), (7, 15, 12, 19))


def carrot(cv):
    mound(cv)
    for path in ([(9, 12), (5, 5), (3, 4)], [(10, 12), (9, 2)], [(11, 12), (14, 4), (17, 3)], [(6, 7), (3, 8)], [(13, 6), (16, 8)], [(9, 6), (6, 2)], [(10, 5), (13, 1)]):
        cv.paint(line(path), "stem", shade=False)
    cv.paint(poly((6, 13), (8, 11), (12, 11), (14, 13), (12, 18), (8, 18)), "carrot")
    lines(cv, "carrot", 2, [(8, 14), (10, 14)], [(10, 16), (11, 16)])


def onion(cv):                                    # a red onion: a round bulb on the soil, a pinched neck, bent tubes
    mound(cv)
    for path in ([(9, 8), (7, 4), (4, 2), (2, 4)], [(10, 8), (10, 1)], [(11, 8), (13, 4), (16, 3), (18, 5)]):
        cv.paint(line(path, 2), "stem")
    body = poly((8, 7), (11, 7), (11, 9), (14, 10), (16, 12), (16, 15), (14, 17), (11, 18), (8, 18), (5, 17), (3, 15), (3, 12), (5, 10), (8, 9))
    cv.paint(body, "onion")
    for path in ([(8, 9), (6, 12), (6, 15), (8, 17)], [(11, 9), (13, 12), (13, 14)]):       # skin lines run into the neck
        cv.px[line(path) & body] = col("onion", 2)
    lines(cv, "onion", 0, [(5, 12), (5, 14)])

def pumpkin(cv):
    mound(cv)
    lines(cv, "stem", 2, [(14, 8), (17, 6), (18, 8), (16, 9)])
    leaves(cv, "leaf", (1, 7, 7, 11))
    for box in ((1, 9, 9, 18), (10, 9, 18, 18), (5, 8, 14, 18)):
        cv.paint(ell(*box), "pumpkin")
    cv.paint(rect(9, 5, 10, 8), "stem")


def strawberry(cv):
    mound(cv)
    lines(cv, "stem", 1, [(9, 16), (9, 7)], [(9, 16), (5, 8), (4, 7)], [(10, 16), (14, 8), (15, 7)], [(9, 14), (3, 10)], [(10, 14), (16, 10)])
    for bx, by, tips in ((4, 7, ((0, 6), (2, 2), (6, 3))), (15, 7, ((19, 6), (17, 2), (13, 3))), (9, 6, ((5, 3), (9, 0), (13, 2)))):
        for tip in tips:                                  # leaves in threes, as a strawberry has them
            blade(cv, (bx, by), tip, 1.6, "leaf")
    for x, y in ((3, 10), (16, 10)):
        cv.paint(poly((x - 2, y), (x + 2, y), (x + 2, y + 2), (x, y + 5), (x - 2, y + 2)), "berry")
        dots(cv, [(x - 1, y + 1), (x + 1, y + 2)], "petal", 0)
    dots(cv, [(9, 10), (10, 10), (9, 11), (10, 11)], "cream_", 0)
    dots(cv, [(9, 10)], "petal", 1)

def chili(cv):
    stem(cv, 9, 5)
    lines(cv, "stem", 1, [(9, 9), (4, 6)], [(10, 8), (15, 6)], [(10, 12), (13, 10)])
    for base, tip in (((5, 7), (0, 4)), ((6, 6), (4, 1)), ((9, 6), (9, 0)), ((13, 7), (19, 4)), ((12, 6), (15, 1)), ((9, 11), (5, 12))):
        blade(cv, base, tip, 1.7, "dleaf")
    for x, y, lean in ((3, 8, -1), (16, 8, 1), (12, 11, 1)):            # three long pods, each on its own
        lines(cv, "stem", 1, [(x, y - 2), (x, y - 1)])
        cv.paint(line([(x, y), (x, y + 3), (x + lean, y + 6)], 2), "chili")
    mound(cv)

def mushroom(cv):
    mound(cv)
    for x, top, w in ((5, 9, 4), (15, 11, 3), (10, 3, 6)):
        cv.paint(rect(x - 1, top + 3, x + 1, BASE), "cream_")
        cv.paint(ell(x - w, top, x + w, top + 8) & rect(0, 0, PW - 1, top + 4), "cap")
        dots(cv, [(x - 1, top + 1), (x + 2, top + 2)], "cream_", 0)


def sunflower(cv):
    stem(cv, 9, 8)
    leaves(cv, "leaf", (3, 11, 9, 14), (10, 9, 16, 12))
    for x, y in ((9, 1), (13, 2), (15, 6), (13, 10), (9, 11), (5, 10), (3, 6), (5, 2)):
        cv.paint(ell(x - 2, y - 1, x + 2, y + 2) if y not in (6,) else ell(x - 2, y - 2, x + 2, y + 2), "petal")
    cv.paint(ell(5, 2, 13, 10), "bark")
    for x, y in ((7, 4), (10, 4), (8, 6), (11, 6), (7, 8), (10, 8)):
        dots(cv, [(x, y)], "bark", 3)
    mound(cv)


def golden(cv):
    lines(cv, "gold", 2, [(9, 16), (11, 13), (8, 10), (10, 7)], [(10, 16), (12, 13), (9, 10), (11, 7)])
    cv.paint(poly((8, 12), (2, 9), (4, 14)), "gold")
    cv.paint(poly((12, 11), (18, 8), (16, 13)), "gold")
    cv.paint(poly((10, 0), (15, 4), (10, 9), (5, 4)), "gold")
    cv.paint(poly((10, 2), (12, 4), (10, 6), (8, 4)), "glow", outline=False)
    for x, y in ((2, 3), (17, 2), (16, 16)):
        dots(cv, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], "gold", 1)
        dots(cv, [(x, y)], "glow", 0)
    mound(cv)


def rhubarb(cv):
    mound(cv)
    for path in ([(8, 16), (6, 12), (3, 7)], [(10, 16), (10, 5)], [(11, 16), (13, 12), (16, 8)]):
        cv.paint(line(path, 2), "rhub")
    for leaf, veins in (                                 # three wavy leaves with sky between them, each on its stalk
            (((0, 3), (2, 4), (3, 2), (5, 3), (7, 2), (6, 6), (7, 8), (4, 8), (3, 10), (0, 8), (1, 6)), ([(3, 8), (3, 4)], [(3, 7), (5, 5)])),
            (((19, 4), (17, 5), (16, 3), (14, 4), (12, 3), (13, 7), (12, 9), (15, 9), (16, 11), (19, 9), (18, 7)), ([(16, 9), (16, 5)], [(16, 8), (14, 6)])),
            (((7, 0), (9, 1), (10, 0), (11, 1), (13, 0), (12, 3), (13, 4), (10, 6), (7, 4), (8, 3)), ([(10, 5), (10, 2)],))):
        cv.paint(poly(*leaf), "dleaf")
        lines(cv, "rhub", 0, *veins)


def orange(cv):
    cv.paint(rect(8, 11, 11, BASE), "bark")
    cv.paint(ell(2, 1, 17, 13), "dleaf")
    for x, y in ((6, 5), (13, 4), (10, 10), (5, 10), (14, 9)):
        cv.paint(ell(x - 2, y - 2, x + 1, y + 1), "orange")
        dots(cv, [(x - 1, y - 1)], "orange", 0)
    mound(cv)


# pixel by pixel: paddle leaves with pale ribs and torn gaps, the trunk, tiers of small bananas, the purple bud
BANANA_KEY = {"o": ("leaf", 3), "L": ("leaf", 0), "l": ("leaf", 1), "d": ("leaf", 2), "r": ("stem", 0),
              "k": ("husk", 3), "T": ("husk", 0), "t": ("husk", 2), "b": ("bark", 1), "B": ("bark", 3),
              "e": ("petal", 3), "Y": ("petal", 0), "y": ("petal", 1), "s": ("petal", 2), "P": ("bud", 1), "p": ("bud", 3)}
BANANA = (
    "........oooo........",
    "..oooo.oLLlLo.oooo..",
    ".oLLLLooLLrlooLLLLo.",
    "oLLrrrlLLrlloLrrrLlo",
    "oLrllllrLrldrrllldro",
    "oLllodddrrrrrdddollo",
    "olloooooorrrrooooolo",
    "olo....okTtrkdo..odo",
    ".o.....kTtk.dd....o.",
    ".......kTtk.eeeeee..",
    ".......kTtkeYsYsYse.",
    "......bkTtkeysysyse.",
    ".....bbkTtkesssssse.",
    ".....bBkTtk.eYsYsYe.",
    ".....bBkTtk.eysyse..",
    "......BkTtk..eeePee.",
    "......BkTtk...pPPPp.",
    ".......kTtk....pPp..",
)


def banana(cv):
    mound(cv)
    for y, row in enumerate(BANANA):
        for x, c in enumerate(row):
            if c != ".":
                mat, tone = BANANA_KEY[c]
                cv.px[y, x] = col(mat, tone)


def melon(cv):
    mound(cv)
    lines(cv, "stem", 2, [(9, 7), (9, 4), (13, 3), (15, 5), (13, 6)])
    leaves(cv, "leaf", (2, 3, 8, 8))
    body = ell(2, 6, 17, 18)
    cv.paint(body, "melon")
    for path in ([(6, 8), (5, 11), (5, 14), (7, 17)], [(10, 7), (9, 10), (10, 13), (9, 17)], [(13, 8), (15, 11), (14, 14), (13, 16)]):
        cv.px[line(path, 2) & body] = col("melon", 3)


def oats(cv):
    for path in ([(9, 16), (8, 7), (5, 3), (2, 3)], [(10, 16), (11, 5), (13, 1), (16, 2)], [(11, 16), (13, 10), (17, 8)]):
        cv.paint(line(path), "husk", shade=False)
    for x, y in ((2, 4), (6, 6), (16, 3), (13, 6), (17, 10)):          # a few big heads, each hanging on its own
        cv.paint(poly((x, y), (x + 1, y + 2), (x, y + 4), (x - 1, y + 2)), "oat")
    mound(cv)

def rice(cv):                                     # in its own little paddy: a fan of thin blades, two heads of grain bowing out
    cv.paint(ell(2, 14, 17, 19), "paddy")
    lines(cv, "paddy", 0, [(4, 16), (6, 16)], [(13, 17), (15, 17)])
    for path in ([(8, 16), (5, 9), (1, 7)], [(11, 16), (14, 9), (19, 7)], [(9, 16), (7, 7), (7, 1)], [(10, 16), (12, 6), (12, 1)], [(9, 16), (10, 4)]):
        cv.paint(line(path), "stem", shade=False)
    for path, grains in (([(8, 15), (7, 7), (4, 4), (2, 5)], ((2, 6), (1, 9), (3, 8), (4, 5))),
                         ([(11, 15), (13, 6), (16, 4), (18, 5)], ((17, 6), (18, 9), (16, 8), (15, 4)))):
        cv.paint(line(path), "oat", shade=False)
        for x, y in grains:
            dots(cv, [(x, y), (x, y + 1)], "gold", 1)
            dots(cv, [(x, y)], "gold", 0)
            dots(cv, [(x, y + 2)], "gold", 3)


# ---- what she picks (16 x 16) -------------------------------------------------------------------------------------------------

def p_potato(cv):
    cv.paint(ell(1, 6, 10, 14), "spud")
    cv.paint(ell(6, 2, 14, 10), "spud")
    dots(cv, [(4, 9), (6, 12), (10, 4), (11, 8)], "spud", 3)


def p_carrot(cv):
    for path in ([(10, 5), (9, 1)], [(11, 5), (14, 1)], [(11, 6), (15, 5)]):
        cv.paint(line(path), "stem", shade=False)
    cv.paint(poly((8, 3), (13, 7), (11, 10), (2, 15), (1, 14), (5, 6)), "carrot")
    lines(cv, "carrot", 2, [(7, 7), (9, 8)], [(5, 10), (6, 11)])


def p_onion(cv):
    lines(cv, "cream_", 2, [(6, 14), (5, 15)], [(8, 14), (8, 15)], [(9, 14), (11, 15)])        # its roots
    body = poly((7, 2), (9, 2), (9, 4), (12, 5), (14, 7), (14, 10), (12, 12), (9, 13), (6, 13), (3, 12), (1, 10), (1, 7), (3, 5), (7, 4))
    cv.paint(body, "onion")
    for path in ([(7, 4), (4, 7), (4, 10), (6, 12)], [(9, 4), (11, 7), (11, 9), (10, 11)]):
        cv.px[line(path) & body] = col("onion", 2)
    lines(cv, "onion", 0, [(3, 7), (3, 9)])
    lines(cv, "husk", 1, [(7, 1), (6, 0)], [(8, 1), (10, 0)])                                   # the dry tip

def p_pumpkin(cv):
    for box in ((1, 4, 8, 14), (7, 4, 14, 14), (4, 3, 11, 14)):
        cv.paint(ell(*box), "pumpkin")
    cv.paint(rect(7, 1, 8, 3), "stem")


def p_strawberry(cv):
    cv.paint(poly((3, 4), (12, 4), (14, 7), (8, 15), (7, 15), (1, 7)), "berry")
    for x, y in ((5, 6), (9, 7), (12, 6), (7, 9), (4, 8), (10, 10), (8, 12)):
        dots(cv, [(x, y)], "petal", 0)
    cv.paint(poly((3, 4), (6, 4), (7, 1), (9, 4), (12, 4), (9, 6), (7, 5), (5, 6)), "leaf")


def p_chili(cv):
    cv.paint(poly((5, 4), (10, 3), (11, 7), (9, 11), (3, 15), (6, 9), (5, 7)), "chili")
    cv.paint(line([(8, 3), (9, 1), (12, 1)], 2), "stem")


def p_mushroom(cv):
    cv.paint(rect(6, 8, 9, 14), "cream_")
    cv.paint(ell(1, 2, 14, 16) & rect(0, 0, 15, 8), "cap")
    for x, y in ((5, 4), (10, 5), (8, 3), (3, 6)):
        dots(cv, [(x, y)], "cream_", 0)


def p_sunflower(cv):                              # its seeds
    for x, y in ((5, 9), (10, 11), (9, 5)):
        cv.paint(poly((x, y - 4), (x + 3, y), (x + 1, y + 3), (x - 1, y + 3), (x - 3, y)), "bark")
        lines(cv, "cream_", 1, [(x, y - 2), (x, y + 1)])


def p_golden(cv):
    cv.paint(poly((7, 1), (13, 6), (7, 14), (2, 6)), "gold")
    cv.paint(poly((7, 4), (10, 6), (7, 10), (5, 6)), "glow", outline=False)
    dots(cv, [(13, 1), (13, 3), (12, 2), (14, 2)], "gold", 1)


def p_rhubarb(cv):                                # one thick curved stalk, like the other produce: a wavy leaf, a pale foot
    cv.paint(poly((8, 6), (6, 3), (8, 3), (8, 0), (10, 2), (12, 0), (13, 2), (15, 2), (14, 4), (15, 7), (13, 7), (12, 9), (11, 8)), "dleaf")
    stalk = poly((8, 5), (11, 8), (8, 11), (5, 14), (3, 15), (1, 13), (2, 11), (5, 9))
    cv.paint(stalk, "rhub")
    cv.px[line([(8, 7), (5, 11), (2, 13)]) & stalk] = col("rhub", 0)
    cv.px[line([(10, 8), (6, 12), (4, 14)]) & stalk] = col("rhub", 2)
    cv.px[line([(1, 13), (3, 15)]) & stalk] = col("cream_", 1)
    lines(cv, "rhub", 0, [(9, 6), (11, 4)])                                                     # its vein into the leaf


def p_orange(cv):
    cv.paint(ell(2, 3, 13, 14), "orange")
    dots(cv, [(5, 6), (4, 7)], "orange", 0)
    cv.paint(poly((8, 3), (10, 0), (13, 1), (11, 3)), "dleaf")


def p_banana(cv):
    cv.paint(poly((3, 2), (6, 2), (7, 7), (10, 10), (15, 11), (12, 14), (7, 14), (3, 10), (2, 5)), "petal")
    lines(cv, "petal", 2, [(4, 5), (5, 9), (8, 12), (12, 12)])
    dots(cv, [(3, 2), (4, 2), (14, 11)], "bark", 2)


def p_melon(cv):
    body = ell(1, 2, 14, 15)
    cv.paint(body, "melon")
    for path in ([(5, 3), (3, 7), (4, 11), (6, 14)], [(8, 2), (7, 7), (9, 10), (8, 15)], [(11, 4), (12, 8), (11, 13)]):
        cv.px[line(path, 2) & body] = col("melon", 3)


def p_oats(cv):                                   # a small sheaf, drooping heads
    for path in ([(7, 14), (7, 6), (3, 2)], [(8, 14), (9, 2), (12, 1)], [(9, 14), (10, 9), (13, 6)]):
        cv.paint(line(path), "husk", shade=False)
    for x, y in ((3, 4), (12, 3), (13, 8)):
        cv.paint(poly((x, y), (x + 2, y + 3), (x, y + 6), (x - 2, y + 3)), "oat")
    cv.paint(rect(6, 11, 10, 12), "soil")

def p_rice(cv):                                   # a small sack, open at the top and heaped with white grains
    cv.paint(poly((3, 7), (12, 7), (14, 12), (13, 15), (2, 15), (1, 12)), "sack")
    cv.paint(ell(3, 2, 12, 10) & rect(0, 0, 15, 7), "cream_")
    cv.paint(rect(2, 7, 13, 8), "sack")
    for x, y in ((6, 4), (9, 3), (8, 5), (11, 6), (4, 6)):
        dots(cv, [(x, y)], "cream_", 2)
    lines(cv, "sack", 2, [(5, 11), (5, 13)], [(10, 10), (11, 12)])
    dots(cv, [(0, 15), (15, 14), (15, 15)], "cream_", 0)


def oak(cv):                                      # a very small oak, with everything on it an oak needs
    cv.paint(rect(8, 9, 11, BASE), "bark")
    lines(cv, "bark", 1, [(9, 11), (5, 8)], [(10, 10), (14, 7)])
    for box in ((0, 4, 9, 12), (10, 3, 19, 11), (4, 0, 14, 8)):
        cv.paint(ell(*box), "dleaf")
    dots(cv, [(6, 2), (8, 1), (13, 5), (3, 6), (11, 3), (16, 5)], "dleaf", 0)
    for x, y in ((3, 9), (9, 7), (15, 8)):
        cv.paint(rect(x - 1, y, x + 1, y), "acorncap", shade=False)
        cv.paint(poly((x - 1, y + 1), (x + 1, y + 1), (x, y + 3)), "acorn", outline=False)
    mound(cv)


def h_oak(cv):
    cv.paint(rect(9, 9, 10, BASE), "bark")
    leafy(cv, (((9, 12), (4, 8)), ((10, 11), (15, 7)), ((9, 9), (9, 3))), "dleaf", 2.6)


CROPS = (  # name, ripe painter, produce painter, what it is for
    ("potato", potato, p_potato, "fries, mash, chips"), ("carrot", carrot, p_carrot, "vegetable stew"),
    ("onion", onion, p_onion, "onion soup, fry-up"), ("pumpkin", pumpkin, p_pumpkin, "soup, pie"),
    ("strawberry", strawberry, p_strawberry, "shake, porridge, jam"), ("chili", chili, p_chili, "spicy stew"),
    ("mushroom", mushroom, p_mushroom, "omelette"), ("rhubarb", rhubarb, p_rhubarb, "cordial, compote, crumble"),
    ("orange", orange, p_orange, "juice, marmalade"), ("banana", banana, p_banana, "banana milk, porridge"),
    ("melon", melon, p_melon, "cooler, fruit salad"), ("oats", oats, p_oats, "porridge"),
    ("rice", rice, p_rice, "rice porridge, fried rice"), ("sunflower", sunflower, p_sunflower, "seeds to snack on"), ("acorn", oak, lily_fish_more.acorn, "roasted, porridge"), ("golden plant", golden, p_golden, "rare: a find"),
)


# ---- the jug and the drinks ----------------------------------------------------------------------------------------------------

def jug(cv, fill="juice"):                        # 16 x 16: a glass jug with a wooden lid; she holds its handle on the right
    cv.paint(line([(11, 6), (14, 6), (14, 11), (11, 12)], 2), "bark")
    cv.paint(poly((1, 4), (3, 4), (11, 4), (11, 13), (9, 15), (4, 15), (3, 13), (3, 6)), "glass")
    cv.paint(rect(4, 8, 10, 13), fill, outline=False)
    cv.paint(rect(3, 2, 11, 3), "bark")
    lines(cv, "glass", 0, [(5, 5), (5, 12)])


def cup(cv, fill, straw):                         # 16 x 16: a glass of it
    cv.paint(poly((3, 4), (12, 4), (10, 15), (5, 15)), "glass")
    cv.paint(poly((4, 6), (11, 6), (10, 14), (5, 14)), fill, outline=False)
    lines(cv, "glass", 0, [(5, 7), (6, 12)])
    if straw:
        cv.paint(line([(9, 9), (12, 1), (14, 1)]), "chili", shade=False)


DRINKS = (("orange juice", "juice"), ("strawberry shake", "shake"), ("banana milk", "bmilk"), ("melon cooler", "cooler"), ("rhubarb cordial", "cordial"))


def her(pose, step=0):
    """Her side view with the drinks: shaking the jug, pouring a glass, drinking it."""
    out = lp.desk()
    s = lsw.shoulder(0)
    sn = (s[0] + lp.OX, s[1] + lp.OY)
    body = lsw.body_frame(0, False)
    if pose == "shake":
        hand = (sn[0] - 13, sn[1] + 4 + (3 if step else -3))
        lp.arms(out, body, 0, hand, cut(jug, 16, 16, "shake"), (14.0, 8.0), -0.2 if step else 0.2)
    elif pose == "pour":
        hand = (sn[0] - 12, sn[1] + 1)
        lf.over(out, cut(cup, 16, 16, "shake", False), int(sn[0]) - 38, int(sn[1]) + 8)
        lp.arms(out, body, 0, hand, cut(jug, 16, 16, "shake"), (14.0, 8.0), -0.9)
    else:
        hand = (sn[0] - 17, sn[1] - 1)
        lp.arms(out, body, 0, hand, cut(cup, 16, 16, "shake", True), (9.0, 11.0), 0.25)
    return out[:lp.GY + 8, 30:120]


# ---- half grown (stage 2) -----------------------------------------------------------------------------------------------------

def leafy(cv, pairs, mat="leaf", wide=1.6, mound_=True):
    for base, tip in pairs:
        blade(cv, base, tip, wide, mat)
    if mound_:
        mound(cv)


def h_potato(cv):
    stem(cv, 9, 10)
    leafy(cv, (((9, 12), (4, 9)), ((10, 12), (15, 9)), ((9, 10), (6, 5)), ((10, 10), (13, 5))))


def h_carrot(cv):
    mound(cv)
    for path in ([(9, 16), (6, 10), (4, 9)], [(10, 16), (10, 7)], [(11, 16), (14, 10), (16, 9)], [(7, 12), (5, 13)], [(13, 12), (15, 13)]):
        cv.paint(line(path), "stem", shade=False)


def h_onion(cv):
    mound(cv)
    for path in ([(9, 16), (7, 9), (5, 8)], [(10, 16), (10, 6)], [(11, 16), (13, 10), (15, 9)]):
        cv.paint(line(path, 2), "stem")


def h_pumpkin(cv):
    mound(cv)
    lines(cv, "stem", 2, [(9, 16), (5, 12)], [(10, 16), (14, 11), (16, 12)])
    leafy(cv, (((6, 14), (1, 9)), ((12, 13), (17, 8)), ((9, 15), (9, 8))), wide=2.6, mound_=False)
    cv.paint(ell(11, 13, 16, 17), "leaf")


def h_strawberry(cv):
    stem(cv, 9, 12)
    leafy(cv, (((9, 13), (4, 10)), ((10, 13), (15, 10)), ((9, 12), (7, 7)), ((10, 12), (12, 7))))
    dots(cv, [(9, 9), (10, 9), (9, 10), (10, 10)], "cream_", 0)


def h_chili(cv):
    stem(cv, 9, 8)
    leafy(cv, (((9, 13), (3, 11)), ((10, 12), (16, 10)), ((9, 9), (5, 5)), ((10, 9), (14, 5)), ((9, 8), (10, 3))), "dleaf")
    dots(cv, [(5, 9), (14, 8)], "cream_", 0)


def h_mushroom(cv):
    mound(cv)
    for x, top, w in ((6, 12, 3), (13, 13, 2)):
        cv.paint(rect(x - 1, top + 2, x, BASE), "cream_")
        cv.paint(ell(x - w, top, x + w - 1, top + 5) & rect(0, 0, PW - 1, top + 2), "cap")


def h_rhubarb(cv):
    mound(cv)
    for path in ([(9, 16), (6, 11)], [(11, 16), (14, 11)]):
        cv.paint(line(path, 2), "rhub")
    leafy(cv, (((6, 11), (2, 6)), ((14, 11), (18, 6))), "dleaf", 3.0, False)


def h_orange(cv):
    cv.paint(rect(9, 12, 10, BASE), "bark")
    cv.paint(ell(5, 5, 14, 14), "dleaf")
    dots(cv, [(8, 8), (11, 10)], "cream_", 0)
    mound(cv)


def h_banana(cv):
    cv.paint(rect(8, 11, 10, BASE), "husk")
    leafy(cv, (((9, 12), (2, 7)), ((10, 12), (17, 7)), ((9, 11), (9, 2))), wide=2.4)


def h_melon(cv):
    mound(cv)
    lines(cv, "stem", 2, [(9, 16), (5, 12), (3, 13)], [(10, 16), (13, 12)])
    leafy(cv, (((5, 13), (2, 8)), ((11, 13), (9, 7))), wide=2.4, mound_=False)
    cv.paint(ell(11, 11, 17, 17), "melon")


def h_oats(cv):
    mound(cv)
    for path in ([(9, 16), (7, 9), (4, 7)], [(10, 16), (10, 6)], [(11, 16), (13, 9), (16, 8)]):
        cv.paint(line(path), "stem", shade=False)


def paddy(cv):
    cv.paint(ell(2, 14, 17, 19), "paddy")
    lines(cv, "paddy", 0, [(4, 16), (6, 16)], [(13, 17), (15, 17)])


def h_rice(cv):
    paddy(cv)
    for path in ([(8, 16), (6, 10), (3, 9)], [(9, 16), (8, 6)], [(10, 16), (11, 7)], [(11, 16), (13, 10), (16, 9)]):
        cv.paint(line(path), "stem", shade=False)


def h_sunflower(cv):
    stem(cv, 9, 7)
    leafy(cv, (((9, 13), (3, 10)), ((10, 11), (16, 8))), wide=2.0, mound_=False)
    cv.paint(ell(6, 3, 13, 9), "leaf")
    dots(cv, [(9, 4), (10, 4)], "petal", 1)
    mound(cv)


def h_golden(cv):
    lines(cv, "gold", 2, [(9, 16), (9, 9)], [(10, 16), (10, 9)])
    cv.paint(poly((9, 13), (4, 10), (6, 14)), "gold")
    cv.paint(poly((10, 12), (15, 9), (13, 13)), "gold")
    cv.paint(poly((9, 5), (12, 8), (9, 11), (7, 8)), "gold")
    dots(cv, [(14, 4), (13, 5), (15, 5), (14, 6)], "gold", 1)
    mound(cv)


HALF = dict(potato=h_potato, carrot=h_carrot, onion=h_onion, pumpkin=h_pumpkin, strawberry=h_strawberry, chili=h_chili,
            mushroom=h_mushroom, rhubarb=h_rhubarb, orange=h_orange, banana=h_banana, melon=h_melon, oats=h_oats,
            rice=h_rice, sunflower=h_sunflower, golden=h_golden, acorn=h_oak)


def stage_px(name, ripe_draw, stage):
    """0 = seeds, 1 = shoot, 2 = half grown, 3 = ripe, 4 = picked. Rice stands in water the whole time."""
    cv = Small()
    wet = name == "rice"
    if stage == 0:
        if wet:
            paddy(cv)
            dots(cv, [(6, 16), (10, 17), (13, 16)], "seed", 1)
        else:
            lp.patch(cv)
    elif stage == 1:
        if wet:
            paddy(cv)
            for path in ([(9, 16), (8, 11)], [(10, 16), (12, 12)]):
                cv.paint(line(path), "stem", shade=False)
        else:
            lp.shoot(cv)
            mound(cv)
    elif stage == 2:
        HALF[name](cv)
    elif stage == 3:
        ripe_draw(cv)
    else:
        if wet:
            paddy(cv)
        else:
            mound(cv)
        cv.paint(rect(9, 14, 10, 16), "stem")
    return np.array(cv.px[:PH, :PW])


# ---- dishes (17 x 17), what lies in the pan (16 x 6), the jug --------------------------------------------------------------------

def bits(cv, pts):
    for x, y, mat in pts:
        cv.paint(rect(x, y, x + 1, y + 1), mat, outline=False, shade=False)


def bowl_dish(fill, spots=(), bowl="tin", steam=True):
    def draw(cv):
        if steam:
            for x, y in ((5, 1), (5, 2), (6, 3), (11, 0), (10, 1), (10, 2), (11, 3)):
                dots(cv, [(x, y)], "tin", 0)
        lp.bowl(cv, bowl, fill)
        bits(cv, spots)
    return draw


def heap_dish(fill, spots, bowl="tin"):
    """A bowl with something heaped over its rim."""
    def draw(cv):
        lp.bowl(cv, bowl, fill)
        cv.paint(ell(3, 2, 13, 10) & rect(0, 0, 16, 7), fill)
        bits(cv, spots)
    return draw


def on_top(base, spots):
    def draw(cv):
        base(cv)
        bits(cv, spots)
    return draw


def pie(cv):
    cv.paint(poly((1, 8), (15, 8), (13, 14), (3, 14)), "husk")
    cv.paint(ell(1, 5, 15, 11), "pumpkin")
    for x in range(2, 15, 3):
        cv.paint(ell(x - 1, 9, x + 1, 11), "cake")


def crumble(cv):
    cv.paint(poly((1, 8), (15, 8), (13, 14), (3, 14)), "brass")
    cv.paint(ell(1, 5, 15, 11), "cake")
    for x, y in ((4, 7), (7, 6), (10, 8), (12, 7), (6, 9)):
        dots(cv, [(x, y), (x + 1, y)], "cake", 0)
    for x, y in ((3, 9), (9, 7), (12, 9)):
        dots(cv, [(x, y)], "rhub", 1)


def omelette(cv):
    cv.paint(ell(0, 9, 16, 15), "tin")
    cv.paint(poly((1, 11), (3, 7), (8, 5), (13, 7), (15, 11)), "petal")
    for x, y in ((5, 8), (10, 8), (8, 10)):
        cv.paint(rect(x, y, x + 2, y), "cap", outline=False, shade=False)
        dots(cv, [(x + 1, y + 1)], "cream_", 0)


def fry_up(cv):
    cv.paint(ell(0, 9, 16, 15), "tin")
    cv.paint(ell(1, 6, 9, 12), "cream_")
    cv.paint(ell(4, 7, 7, 10), "petal")
    for box in ((9, 8, 12, 11), (12, 9, 15, 12), (8, 11, 11, 13)):
        cv.paint(ell(*box), "spud")
    dots(cv, [(10, 7), (11, 7), (6, 12)], "onion", 1)


def dumpling(cv, x, y):
    """A plump half moon of dough, 8 wide: pleats along the top, the bottom fried golden."""
    cv.paint(poly((x, y + 4), (x + 1, y + 2), (x + 3, y), (x + 5, y), (x + 7, y + 2), (x + 8, y + 4), (x + 6, y + 5), (x + 2, y + 5)), "dough")
    dots(cv, [(x + 2, y + 1), (x + 4, y), (x + 6, y + 1), (x + 4, y + 1)], "dough", 2)
    dots(cv, [(x + 3, y + 1), (x + 5, y + 1), (x + 2, y + 2)], "dough", 0)
    dots(cv, [(x + i, y + 5) for i in range(2, 7)], "cake", 1)


def dumplings(cv):
    cv.paint(ell(0, 9, 16, 15), "tin")
    dumpling(cv, 4, 3)
    dumpling(cv, 0, 7)
    dumpling(cv, 8, 7)


def dumplings_in_pan(cv, frame):
    for x in (0, 5, 10):
        cv.paint(ell(x, 1, x + 5, 5), "dough")
        dots(cv, [(x + 2, 1), (x + 4, 2)], "dough", 2)
        if frame:
            dots(cv, [(x + 1, 4), (x + 2, 4), (x + 3, 4), (x + 4, 4)], "cake", 1)


def glass_of(fill, straw):
    return lambda cv: cup(cv, fill, straw)


DISHES = {
    "roasted_acorns": heap_dish("acorn", ((5, 6, "acorncap"), (9, 5, "acorncap"), (11, 7, "acorncap"))),
    "acorn_porridge": bowl_dish("cream_", ((5, 6, "acorn"), (8, 7, "acorn"), (11, 6, "acorn")), "soil"),
    "mash": heap_dish("cream_", ((7, 3, "petal"),)),
    "vegetable_stew": bowl_dish("cake", ((4, 6, "carrot"), (9, 7, "spud"), (11, 6, "carrot"), (7, 7, "stem")), "soil"),
    "onion_soup": bowl_dish("cake", ((4, 6, "onion"), (8, 7, "cream_"), (11, 6, "onion"))),
    "fry_up": fry_up,
    "dumplings": dumplings,
    "pumpkin_soup": bowl_dish("pumpkin", ((6, 7, "cream_"), (8, 6, "cream_"))),
    "pumpkin_pie": pie,
    "porridge": bowl_dish("cream_", ((7, 7, "cake"),), "soil"),
    "strawberry_porridge": bowl_dish("cream_", ((5, 6, "berry"), (9, 7, "berry"), (11, 6, "berry")), "soil"),
    "banana_porridge": bowl_dish("cream_", ((4, 6, "petal"), (8, 7, "petal"), (11, 6, "petal")), "soil"),
    "rhubarb_porridge": bowl_dish("cream_", ((6, 6, "rhub"), (8, 7, "rhub"), (10, 6, "rhub")), "soil"),
    "rice_porridge": bowl_dish("cream_", ((5, 7, "bark"), (10, 6, "bark"), (7, 6, "petal"))),
    "spicy_stew": bowl_dish("chili", ((5, 6, "carrot"), (9, 7, "stem"), (11, 6, "carrot")), "soil"),
    "omelette": omelette,
    "rhubarb_crumble": crumble,
    "banana_pancakes": on_top(lc.stack, ((3, 6, "petal"), (11, 5, "petal"), (7, 3, "petal"))),
    "marmalade_pancakes": on_top(lc.stack, ((4, 5, "orange"), (7, 4, "orange"), (10, 5, "orange"))),
    "strawberry_waffles": on_top(lc.waffles, ((3, 3, "berry"), (11, 3, "berry"), (7, 9, "berry"))),
    "fried_rice": heap_dish("cream_", ((5, 4, "carrot"), (9, 3, "stem"), (10, 6, "petal"), (6, 6, "stem")), "soil"),
    "orange_juice": glass_of("juice", False), "strawberry_shake": glass_of("shake", True), "banana_milk": glass_of("bmilk", False),
    "melon_cooler": glass_of("cooler", True), "rhubarb_cordial": glass_of("cordial", False),
}


def in_pan(fill, spots):
    def draw(cv, frame):
        cv.paint(ell(1, 1, 14, 5), fill)
        for i, mat in enumerate(spots):
            x = 3 + i * 3 + frame
            dots(cv, [(x, 2 + (i + frame) % 2), (x + 1, 2 + (i + frame) % 2)], mat, 1)
    return draw


PANS = {
    "acorns": in_pan("cake", ("acorn", "acorncap", "acorn", "acorn")),
    "porridge_acorn": in_pan("cream_", ("acorn", "acorn", "acorn")),
    "dumplings": dumplings_in_pan,
    "chips": in_pan("petal", ("spud", "spud", "spud")),
    "mash": in_pan("cream_", ("spud", "petal")),
    "veg": in_pan("cake", ("carrot", "spud", "stem", "carrot")),
    "onion": in_pan("cake", ("onion", "cream_", "onion")),
    "fryup": in_pan("cake", ("cream_", "spud", "onion", "petal")),
    "pumpkin": in_pan("pumpkin", ("cream_", "petal")),
    "porridge": in_pan("cream_", ("cake",)),
    "porridge_red": in_pan("cream_", ("berry", "berry", "berry")),
    "porridge_yellow": in_pan("cream_", ("petal", "petal", "petal")),
    "porridge_pink": in_pan("cream_", ("rhub", "rhub", "rhub")),
    "spicy": in_pan("chili", ("carrot", "stem", "carrot")),
    "omelette": in_pan("petal", ("cap", "cream_", "cap")),
    "rice": in_pan("cream_", ("carrot", "stem", "petal")),
}


def write_parts(out):
    def save(name, px):
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))

    for name, ripe_draw, pick, _ in CROPS:
        name = name.split()[0]
        for stage in range(5):
            save(f"plant_{name}_{stage:02d}", stage_px(name, ripe_draw, stage))
        if name == "sunflower":
            save("food_sunflower_seeds_00", cut(pick, 17, 17))
        elif name != "golden":
            save(f"ingredient_{name}_00", cut(pick, 16, 16))
    for name, draw in DISHES.items():
        save(f"food_{name}_00", cut(draw, 17, 17))
    for name, draw in PANS.items():
        for f in range(2):
            save(f"cook_{name}_{f:02d}", cut(draw, 16, 6, f))
    save("cook_jug_00", cut(jug, 16, 16, "glass"))                # empty, then full: she holds it by the handle (14, 8)
    save("cook_jug_01", cut(jug, 16, 16, "juice"))
    save("find_jug_00", cut(jug, 16, 16, "cooler"))


# ---- the sheet -------------------------------------------------------------------------------------------------------------------

def ripe(draw):
    cv = Small()
    draw(cv)
    return np.array(cv.px[:PH, :PW])


def sheet(path):
    BG, INK, BAR = "3b4354", (236, 226, 207, 255), "1e222b"
    W = 1960
    pics, words = [], []

    def put(px, x, y, k):
        pics.append((x, y, lf.big(np.ascontiguousarray(px), k)))

    words.append((16, 8, "THE NEW PLANTS: ripe / what she picks"))
    for i, (name, plant_, pick, use) in enumerate(CROPS):
        x, y = 16 + (i % 5) * 388, 28 + (i // 5) * 176
        put(ripe(plant_), x, y, 7)
        put(cut(pick, 16, 16), x + 158, y + 26, 7)
        words.append((x, y + 144, f"{name}: {use}"))

    y = 28 + 3 * 176 + 10
    words.append((16, y, "at game size on a 40 px taskbar (the first four are the ones already in the game)"))
    old = [(n, lp.plant(n, 3)) for n, _ in lp.CROPS]
    row = old + [(n.split()[0], ripe(d)) for n, d, _, _ in CROPS]
    strip = np.zeros((20, 19 * 34, 4), dtype=np.uint8)
    strip[...] = (*rgb(BAR), 255)
    for i, (_, px) in enumerate(row):
        lf.over(strip, px, i * 34 + 7, 0)
    put(strip, 16, y + 20, 2)
    for i, (name, _) in enumerate(row):
        words.append((16 + i * 68 + 14, y + 64 + (i % 2) * 12, name))

    y += 100
    words.append((16, y, "the jug (forged) and the drinks"))
    put(cut(jug, 16, 16, "juice"), 16, y + 20, 7)
    words.append((16, y + 138, "jug"))
    for i, (name, fill) in enumerate(DRINKS):
        x = 190 + i * 170
        put(cut(cup, 16, 16, fill, i % 2 == 1), x, y + 20, 7)
        words.append((x, y + 138, name))

    y += 170
    words.append((16, y, "making one: shake / shake / pour / drink"))
    x = 16
    for label, px in (("shake", her("shake", 0)), ("shake", her("shake", 1)), ("pour", her("pour")), ("drink", her("drink"))):
        put(px, x, y + 20, 3)
        words.append((x, y + 24 + px.shape[0] * 3, label))
        x += px.shape[1] * 3 + 24
    H = y + 44 + her("drink").shape[0] * 3

    img = np.zeros((H, W, 4), dtype=np.uint8)
    img[...] = (*rgb(BG), 255)
    for x, y_, pic in pics:
        lf.over(img, pic, x, y_)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, y_, text in words:
        d.text((x, y_), text, fill=INK)
    im.save(path)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    if "--sheet" in sys.argv:
        sheet(os.path.join(out_dir, "plants_more_sheet.png"))
        print("wrote", os.path.join(out_dir, "plants_more_sheet.png"))
    else:
        write_parts(out_dir)
