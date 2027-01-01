"""The older plushies redrawn to go with the salamander, the frog and the turtle, second half: monsters, dragons, the cube, the turret
(how and why: lily_plush_soft.py, whose helpers these use).
Usage: python -I lily_plush_odd.py <out.png> [find id ...]     (the game's picture above, this one below)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

from lily_plush_soft import C, done, eyes, head, pair, sheet, sit, smile
from lily_relief import Relief, ramp

ramp("p_steel", "20242e", "3c4250", "525a6a", "6c7484", "8a92a2", "acb4c0", "d4dae2")
ramp("p_night", "08060c", "18141e", "282430", "3a3644", "504c5c", "6e6a7c", "9894a8")
ramp("p_violet", "300848", "6c1c98", "9430c4", "bc48ec", "d870ff", "eca8ff", "fbe0ff")
ramp("p_wing", "14121c", "343444", "4a4c60", "62667c", "7e849a", "a0a6ba", "c8cedc")
ramp("p_wood", "34190a", "683c1c", "884e26", "a66632", "c48448", "dca468", "f0c898")
ramp("p_teal", "0c3830", "1a6450", "248468", "34a482", "54c49c", "84dcb8", "bcf0d8")
ramp("p_cactus", "183c0c", "306c1a", "448e26", "5eb034", "80cc4c", "a8e474", "d4f8ac")
ramp("p_goblin", "1e3410", "42641e", "5a822a", "76a43a", "96c052", "b8d87a", "dcf0ac")
ramp("p_sack", "4a341a", "806034", "a07c48", "bc9860", "d4b47e", "e8d0a2", "f8e8c8")
ramp("p_horn", "5c4424", "a08050", "bca070", "d8c094", "ecdab4", "f8ecd2", "fffaec")


def box(r, x0, y0, x1, y1, mat, top=5, face=4, low=3, round_=1):
    """A stuffed box: lit along the top and left, dark along the right and the foot, its corners rounded off."""
    m = (r.xx >= x0) & (r.xx <= x1) & (r.yy >= y0) & (r.yy <= y1)
    for k in range(round_):
        for x in (x0 + k, x1 - k):
            for y in (y0 + round_ - 1 - k, y1 - round_ + 1 + k):
                m &= ~((r.xx == x) & (r.yy == y))
    t = np.full(m.shape, face)
    t[(r.xx >= x1 - 1) | (r.yy >= y1 - 1)] = low
    t[(r.xx <= x0 + 1) & (r.yy < y1 - 1)] = top
    t[(r.yy <= y0 + 1) & (r.xx < x1)] = top
    t[(r.yy == y0) & (r.xx < x1 - 2)] = top + 1
    t[(r.xx == x1) | (r.yy == y1)] = low - 1
    return r.lay(m, mat, t)


def creeper():
    """A sad square green one on four stubby feet."""
    r = Relief(25, 25)
    box(r, 8, 13, 16, 21, "pondgreen", 4, 3, 2)
    for x0, x1, y in ((6, 9, 19), (15, 18, 19), (7, 11, 20), (13, 17, 20)):
        box(r, x0, y, x1, 23, "pondgreen", 5, 4, 3)
    box(r, 4, 1, 20, 14, "pondgreen", 5, 4, 3)
    for x, y, t in ((6, 4, 3), (7, 4, 3), (11, 3, 3), (12, 3, 3), (17, 4, 3), (18, 5, 2), (5, 10, 3), (6, 11, 3), (18, 11, 2), (17, 12, 2), (8, 12, 3), (15, 3, 5), (9, 4, 6), (18, 8, 4),
                    (10, 16, 5), (13, 18, 5), (11, 18, 2), (14, 15, 2)):
        r.dot("pondgreen", t, (x, y))
    for x in (7, 15):
        r.dot("p_ink", 1, *[(x + i, y) for i in (0, 1, 2) for y in (5, 6, 7)]), r.dot("p_ink", 3, (x + 2, 7), (x + 1, 7)), r.dot("p_white", 6, (x, 5))
    r.dot("p_ink", 1, *[(x, y) for x in (11, 12, 13) for y in (8, 9, 10, 11)], *[(x, y) for x in (10, 14) for y in (10, 11, 12)]), r.dot("p_ink", 3, (12, 11), (13, 11))
    r.dot("pondgreen", 1, (12, 16), (12, 18)), r.dot("pondcream", 4, (8, 23), (10, 23), (14, 23), (16, 23))
    return done(r)


def cube():
    """A padded grey cube with a pink heart on a pale round patch, its corners quilted on."""
    r = Relief(25, 25)
    box(r, 3, 3, 21, 21, "p_white", 5, 4, 3)
    for x0 in (2, 15):
        for y0 in (2, 15):
            box(r, x0, y0, x0 + 7, y0 + 7, "p_steel", 5, 4, 3)
            r.dot("p_steel", 2, (x0 + 2, y0 + 2), (x0 + 5, y0 + 2), (x0 + 2, y0 + 5), (x0 + 5, y0 + 5))
    r.tube([(C, 12, 6.2)], "p_white", lift=-0.02, inner=2)
    for x, y in ((12, 3), (12, 21), (3, 12), (21, 12)):
        r.dot("pondpetal", 3, (x, y), (x + (y in (3, 21)), y + (x in (3, 21)))), r.dot("pondpetal", 4, (x - (y in (3, 21)), y - (x in (3, 21))))
    for y, row in enumerate((".ab.bb.", "abbbbbc", "abbbbbc", ".bbbbc.", "..bbc..", "...c...")):
        for x, c in enumerate(row):
            if c != ".":
                r.dot("pondpetal", {"a": 6, "b": 4, "c": 2}[c], (9 + x, 10 + y))
    r.dot("p_white", 1, (9, 8), (12, 7), (15, 8), (7, 11), (17, 11), (7, 14), (17, 14), (10, 17), (14, 17))
    return done(r)


def turret():
    """A white egg on three dark legs, split down the middle, one red eye and an aerial."""
    r = Relief(25, 25)
    r.tube([(16, 5, 0.6), (18.4, 1.4, 0.6)], "p_night"), r.tube([(19, 1.2, 0.9)], "p_red")
    r.tube([(C, 17, 1.2), (C, 23, 1.3)], "p_night", lift=-0.1)
    for s in (-1, 1):
        r.tube([(C + s * 3, 16.4, 1.4), (C + s * 6, 19.4, 1.5), (C + s * 7, 23.2, 1.2)], "p_night", lift=0.02)
    for s in (-1, 1):                                                                              # its sides, a little open
        r.tube([(C + s * 5.2, 8, 2.0), (C + s * 5.8, 11.4, 2.3), (C + s * 5.0, 15, 1.9)], "p_steel", lift=0.0)
    r.tube([(C, 7.2, 4.6), (C, 11, 5.6), (C, 14.6, 4.8)], "p_white", lift=-0.1)
    r.tidy()
    r.dot("p_white", 1, *[(12, y) for y in range(3, 20)])
    r.tube([(C, 10, 2.1)], "p_night", lift=-0.1)
    r.dot("p_red", 4, *[(x, y) for x in (11, 12, 13) for y in (9, 10, 11)]), r.dot("p_red", 2, (13, 11), (12, 11), (13, 10)), r.dot("p_red", 6, (11, 9))
    pair(r, "p_white", 1, (9, 14), (9, 16), (9, 6)), pair(r, "pondpetal", 5, (8, 13), (9, 13))
    return done(r)


def purple_dragon():
    """A little purple dragon, very pleased with himself: golden horns, crest, wings and belly."""
    r = Relief(25, 25)
    r.tube([(15, 22, 1.8), (20.4, 21.8, 1.5), (22.4, 19, 0.9)], "p_purple", lift=-0.1), r.tube([(22.4, 17.4, 1.3), (22.8, 15.4, 0.5)], "p_fox", lift=0.06)
    for s in (-1, 1):
        for x, y in ((9.4, 9.8), (11, 13), (9.6, 16.4)):
            r.tube([(C + s * 4, 15, 1.7), (C + s * 7.4, (y + 13) / 2, 1.5), (C + s * x, y, 0.6)], "p_fox", lift=-0.1, inner=1)
    sit(r, "p_purple", "embbelly", lift=-0.14)
    for s in (-1, 1):
        r.tube([(C + s * 4.4, 5.4, 1.6), (C + s * 6.4, 2.8, 1.1), (C + s * 6, 1.2, 0.5)], "p_fox", lift=0.02)
    r.tube([(12, 5, 1.4), (12, 2.4, 1.1), (12, 1.2, 0.5)], "p_fox", lift=-0.1)
    head(r, "p_purple", y=8.6, high=3.9, lift=-0.14)
    r.tidy()
    r.dot("p_purple", 5, *[(x, 11) for x in range(8, 16)], *[(x, 10) for x in range(9, 14)]), r.dot("p_purple", 4, *[(x, 12) for x in range(8, 17)])
    eyes(r, 6, 17, 8), pair(r, "p_purple", 0, (6, 7), (7, 7), (8, 8))
    r.dot("p_purple", 1, (10, 10), (14, 10)), smile(r, "p_purple", 13, 4), r.dot("p_white", 6, (15, 13))
    r.dot("p_fox", 4, (12, 6), (12, 7)), r.dot("embbelly", 1, *[(x, y) for y in (17, 19, 21) for x in (11, 12, 13)])
    pair(r, "pondcream", 5, (5, 23), (7, 23))
    return done(r)


def night_dragon():
    """The black dragon of the far place: glowing purple eyes, grey back scales, great ragged wings."""
    r = Relief(25, 25)
    r.tube([(15, 22, 1.8), (20.6, 21.6, 1.5), (22.6, 18.6, 0.8)], "p_night", lift=0.04)
    for s in (-1, 1):
        for x, y in ((10.6, 5.6), (11, 10), (10.6, 14), (9, 17.4)):
            r.tube([(C + s * 4, 14, 1.8), (C + s * 7.6, (y + 11) / 2, 1.7), (C + s * x, y, 0.6)], "p_wing", lift=-0.1, inner=1)
    sit(r, "p_night", "p_wing", lift=-0.12)
    for s in (-1, 1):
        r.tube([(C + s * 3.8, 5.6, 1.3), (C + s * 5, 2.6, 0.9), (C + s * 4.4, 1.2, 0.5)], "p_wing", lift=0.08)
    r.tube([(12, 5, 1.2), (12, 2.4, 0.8)], "p_wing", lift=0.0)
    head(r, "p_night", y=8.4, high=3.8, lift=-0.2)
    r.tidy()
    r.dot("p_night", 4, *[(x, 11) for x in range(8, 15)]), r.dot("p_night", 3, *[(x, 12) for x in range(8, 17)])
    for x in (5, 17):
        r.dot("p_violet", 5, *[(x + i, 9) for i in range(3)]), r.dot("p_white", 6, (x + (x < C) * 2, 9)), r.dot("p_violet", 3, *[(x + i, 10) for i in range(3)])
        r.dot("p_night", 1, *[(x + i, 8) for i in range(3)])
    pair(r, "p_night", 0, (8, 9))
    r.dot("p_purple", 3, (10, 11), (14, 11)), smile(r, "p_night", 13, 4), pair(r, "p_white", 5, (10, 13))
    r.dot("p_wing", 4, (12, 6), (12, 7)), r.dot("p_night", 2, *[(x, y) for y in (17, 19, 21) for x in (11, 12, 13)])
    pair(r, "p_horn", 4, (5, 23), (7, 23))
    return done(r)


def imp():
    """A round red floating grump: one green eye, two horns, far too many teeth."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.tube([(C + s * 6, 6, 1.9), (C + s * 8.8, 4, 1.4), (C + s * 9, 1.4, 0.6)], "p_horn", lift=-0.06)
    for x, y in ((8.6, 2.6), (12, 1.6), (15.4, 2.6)):
        r.tube([(x, y + 3, 1.5), (x, y, 0.6)], "p_red", lift=-0.1)
    for s in (-1, 1):
        r.tube([(C + s * 8, 14, 2.0), (C + s * 10.8, 15.4, 0.6)], "p_red", lift=-0.14)
    r.tube([(C, 12.4, 9.0), (C, 13.6, 8.8)], "p_red", lift=-0.16)
    r.tube([(C, 8.6, 3.5)], "p_white", lift=0.06, inner=0)
    r.tidy()
    r.dot("p_lime", 2, *[(x, y) for x in (11, 12, 13) for y in (7, 8, 9, 10)], *[(x, y) for x in (10, 14) for y in (8, 9)]), r.dot("p_lime", 4, (11, 10), (12, 10), (10, 9))
    r.dot("p_ink", 1, *[(x, y) for x in (11, 12, 13) for y in (8, 9)]), r.dot("p_white", 6, (11, 7), (11, 8))
    for y, x0 in ((14, 5), (15, 5), (16, 6), (17, 7), (18, 9)):                                    # the grin
        r.dot("p_ink", 1, *[(x, y) for x in range(x0, 25 - x0)])
    pair(r, "p_red", 0, (4, 13), (4, 14))
    r.dot("p_white", 6, *[(x, 14) for x in range(6, 20, 2)], *[(x, 15) for x in (8, 16)]), r.dot("p_white", 4, (9, 17), (12, 17), (15, 17), (11, 18), (13, 18))
    r.dot("pondpetal", 2, (11, 16), (12, 16), (13, 16))
    pair(r, "p_red", 2, (6, 9), (5, 11), (9, 21)), r.dot("p_red", 1, (12, 20), (12, 22), (10, 21), (14, 21))
    return done(r)


def frogfish():
    """A swamp fellow with enormous yellow eyes, a fin on his head and orange hands and feet."""
    r = Relief(25, 25)
    for pts in ([(12, 5), (12, 1.4)], [(10, 5), (8.6, 2)], [(14, 5), (15.4, 2)]):
        r.tube([(*pts[0], 1.5), (*pts[1], 0.6)], "p_beak", lift=-0.08)
    sit(r, "p_teal", "pondcream", feet="p_beak", lift=-0.1)
    for s in (-1, 1):
        r.tube([(C + s * 4, 15.6, 1.2), (C + s * 7.4, 17.4, 1.2)], "p_teal", lift=0.0), r.tube([(C + s * 8.8, 18, 1.5)], "p_beak")
        r.tube([(C + s * 7.4, 11, 1.4), (C + s * 9.6, 10.4, 0.6)], "p_beak", lift=-0.1)            # ear fins
    head(r, "p_teal", y=8.6, high=3.8, cheek=4.6, low=2.2, full=3.0, lift=-0.14)
    for s in (-1, 1):
        r.tube([(C + s * 4.3, 7, 3.5)], "p_chick", lift=-0.06, inner=0)
    r.tidy()
    for x in (8, 15):
        r.dot("p_ink", 1, *[(x + i, y) for i in (0, 1) for y in (5, 6, 7, 8)]), r.dot("p_white", 6, (x, 5), (x, 6))
    r.dot("p_ink", 1, *[(x, 12) for x in range(7, 18)], (6, 11), (18, 11)), r.dot("p_white", 6, (8, 12), (11, 12), (13, 12), (16, 12)), r.dot("pondpetal", 3, (9, 13), (10, 13))
    r.dot("p_ink", 1, *[(x, 13) for x in range(8, 17)]), r.dot("pondpetal", 3, (11, 13), (12, 13), (13, 13))
    r.dot("pondcream", 1, (12, 17), (12, 19), (12, 21)), pair(r, "p_beak", 1, (5, 23), (7, 23))
    return done(r)


def toothchest():
    """A wooden chest with brass bands, a row of teeth and its tongue out."""
    r = Relief(25, 25)
    box(r, 3, 13, 21, 23, "p_wood", 4, 3, 2)
    r.dot("p_ink", 1, *[(x, y) for x in range(3, 22) for y in (10, 11, 12, 13)])
    top = (r.yy >= 1) & (r.yy <= 9) & (r.xx >= 3) & (r.xx <= 21)
    for x, y in ((3, 1), (3, 2), (4, 1), (5, 1), (3, 3), (4, 2), (21, 1), (21, 2), (20, 1), (19, 1), (21, 3), (20, 2)):
        top &= ~((r.xx == x) & (r.yy == y))
    r.lay(top, "p_wood", np.clip(6 - (r.yy / 2.6).astype(int) - (r.xx > 17), 2, 6), shadow=0)
    for y in (5,):
        r.dot("p_wood", 2, *[(x, y) for x in range(4, 21) if x % 5])
    r.dot("p_wood", 1, *[(x, 18) for x in range(4, 21) if x % 6])
    for x in (6, 18):                                                                              # bands
        r.dot("embflame", 4, *[(x, y) for y in range(2, 10)]), r.dot("embflame", 5, (x, 2), (x, 3)), r.dot("embflame", 3, *[(x, y) for y in range(14, 23)])
        r.dot("embflame", 1, *[(x + 1, y) for y in (*range(2, 10), *range(14, 23))])
    r.dot("embflame", 4, *[(x, 9) for x in range(3, 15)]), r.dot("embflame", 3, *[(x, 9) for x in range(15, 22)]), r.dot("embflame", 3, *[(x, 14) for x in range(3, 22)])
    r.dot("embflame", 1, *[(x, 15) for x in range(4, 21)])
    for x in range(4, 21, 3):
        r.dot("p_white", 6, (x, 10), (x + 1, 10), (x, 11)), r.dot("p_white", 4, (x + 2, 13), (x + 1, 13), (x + 2, 12))
    r.tube([(13, 12, 1.9), (13.4, 16, 2.2), (14.6, 20, 2.0)], "pondpetal", lift=-0.04, inner=0)
    r.dot("pondpetal", 1, (13, 14), (13, 16), (14, 18), (14, 20))
    eyes(r, 8, 15, 5), r.dot("embflame", 5, (8, 17), (9, 17), (8, 18)), r.dot("p_ink", 1, (9, 18), (9, 19)), r.dot("embflame", 3, (8, 19), (10, 17), (10, 18), (10, 19))
    return done(r)


def cavebug():
    """A fat cave bug, leathery plates on its back and a glowing green tummy."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.tube([(C + s * 3.6, 5.4, 0.9), (C + s * 5.6, 2.8, 0.8)], "p_brown"), r.tube([(C + s * 6.4, 2.2, 1.4)], "p_lime", lift=0.06)
        for y, x in ((14, 10.4), (18, 10.6), (21, 9)):
            r.tube([(C + s * 6, y - 1, 1.4), (C + s * x, y + 1.2, 0.9)], "p_brown", lift=-0.06)
    for y, w, q in ((14.6, 4.0, 5.8), (11, 3.2, 5.4)):                                             # plates, one over the other
        r.tube([(C - w, y, q), (C + w, y, q)], "p_fur", lift=-0.1)
    r.tube([(9.4, 18, 4.9), (14.6, 18, 4.9)], "p_lime", lift=-0.1)
    head(r, "p_brown", y=8.8, wide=2.0, high=4.0, cheek=3.4, low=1.8, full=3.0, lift=-0.1)
    r.tidy()
    eyes(r, 7, 16, 8), pair(r, "pondcream", 5, (11, 13)), smile(r, "p_brown", 12, 3)
    pair(r, "pondpetal", 3, (6, 12), (7, 12)), pair(r, "p_fur", 5, (6, 6), (4, 10), (3, 13))
    r.dot("p_lime", 6, (8, 16), (9, 16), (8, 17), (14, 19), (11, 20)), r.dot("p_lime", 1, *[(x, 18) for x in range(7, 19, 2)])
    return done(r)


def cactus():
    """A startled cactus in the middle of running away."""
    r = Relief(25, 25)
    r.tube([(8, 11, 1.7), (5, 11, 1.9), (4.4, 6.6, 1.8)], "p_cactus", lift=-0.1)
    r.tube([(16, 12.4, 1.7), (20, 12.4, 1.9), (20.6, 16.4, 1.8)], "p_cactus", lift=-0.1)
    r.tube([(10, 18, 2.3), (7.4, 19.6, 2.0), (4.4, 19.4, 1.8)], "p_cactus", lift=-0.1)
    r.tube([(14.4, 18, 2.3), (15.6, 21, 2.0), (16, 22.8, 1.8)], "p_cactus", lift=-0.1)
    for x in (10.4, 12, 13.8):
        r.tube([(x, 3, 0.6), (x + (x - 12) * 0.5, 1.2, 0.6)], "embflame")
    r.tube([(12, 6.6, 4.0), (12, 12, 4.4), (12, 17, 4.2)], "p_cactus", lift=-0.08)
    r.tidy()
    for x in (9, 13):
        r.dot("p_ink", 1, *[(x + i, y) for i in (0, 1, 2) for y in (7, 8, 9)]), r.dot("p_white", 6, (x, 7)), r.dot("p_ink", 3, (x + 2, 9), (x + 1, 9))
    r.dot("p_cactus", 4, (12, 7), (12, 8), (12, 9)), r.dot("p_ink", 1, *[(x, y) for x in (11, 12, 13) for y in (11, 12, 13)]), r.dot("p_ink", 3, (12, 13), (13, 13))
    r.dot("pondcream", 5, (10, 4), (14, 5), (9, 12), (15, 12), (10, 16), (14, 15), (12, 18), (4, 7), (5, 10), (20, 13), (21, 16), (6, 19), (16, 21), (15, 18))
    pair(r, "pondpetal", 4, (9, 11), (8, 11)), r.dot("p_cactus", 1, (12, 15), (12, 17), (12, 19))
    return done(r)


def lootimp():
    """A sneaky goblin, big ears, toothy grin, and a sack over his shoulder that leaks gold."""
    r = Relief(25, 25)
    r.tube([(18, 18.4, 5.2), (18.6, 13, 4.4), (19.4, 8.2, 1.7)], "p_sack", lift=-0.1), r.tube([(19.6, 5.6, 1.7), (21.4, 3.4, 1.0)], "p_sack", lift=0.02)
    r.dot("p_red", 3, (17, 7), (18, 7), (19, 7)), r.dot("p_red", 2, (20, 7), (21, 7), (21, 8))
    r.tube([(9.4, 16, 3.0), (9.4, 19, 3.6)], "p_goblin", lift=-0.1)
    r.tube([(7.8, 19.8, 2.0), (11, 19.8, 2.0)], "p_brown", lift=-0.02)
    for x in (6.6, 12.4):
        r.tube([(x, 22.4, 1.7), (x - 0.9, 22.8, 1.4)], "p_brown", lift=-0.08)
    r.tube([(6.4, 15.8, 1.2), (4.8, 18.4, 1.3)], "p_goblin"), r.tube([(12.4, 15.6, 1.2), (15.6, 14, 1.4)], "p_goblin")
    for s in (-1, 1):
        r.tube([(9.4 + s * 4.4, 9, 1.8), (9.4 + s * 6.4, 6.6, 1.4), (9.4 + s * 7.6, 3.6, 0.6)], "p_goblin", lift=-0.06)
    r.tube([(8, 8.4, 3.9), (10.8, 8.4, 3.9)], "p_goblin", lift=-0.12), r.tube([(6.6, 10.4, 2.6), (12.2, 10.4, 2.6)], "p_goblin", lift=-0.08, inner=None)
    r.tidy()
    for x in (6, 11):
        r.dot("p_chick", 5, (x, 7), (x + 1, 7), (x, 8), (x + 1, 8)), r.dot("p_ink", 1, (x + (x > 9) * 0, 8), (x, 9), (x + 1, 9)), r.dot("p_goblin", 0, (x, 6), (x + 1, 6))
    r.dot("p_goblin", 5, (9, 9), (9, 10)), r.dot("p_goblin", 1, (10, 10), (8, 10))
    r.dot("p_ink", 1, *[(x, 12) for x in range(6, 14)], (5, 11), (14, 11)), r.dot("p_white", 6, (7, 12), (10, 12), (12, 12))
    r.dot("embflame", 4, *[(x, 18) for x in range(7, 13)]), r.dot("embflame", 6, (9, 18), (10, 18)), r.dot("embflame", 1, *[(x, 19) for x in range(7, 13)])
    r.dot("p_sack", 1, (17, 15), (19, 15), (21, 15), (17, 19), (19, 20), (21, 19))
    r.dot("embflame", 5, (20, 22), (21, 22), (22, 23)), r.dot("embflame", 3, (21, 23), (20, 23)), r.dot("embflame", 0, (19, 22), (19, 23), (20, 21), (21, 21), (22, 22), (23, 23))
    return done(r)


ODD = {"plush_creeper": creeper, "plush_cube": cube, "plush_turret": turret, "dragon_toy": purple_dragon, "plush_night_dragon": night_dragon, "plush_imp": imp,
       "plush_frogfish": frogfish, "plush_toothchest": toothchest, "plush_cavebug": cavebug, "plush_cactus": cactus, "plush_lootimp": lootimp}

if __name__ == "__main__":
    sheet(sys.argv[1], ODD, sys.argv[2:])
