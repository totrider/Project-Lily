"""The waters she can fish: river, lake, ocean, swamp, cave, deepwater, lava and slime. A pond, fish and a fillet for each.
The fish, ponds and fillets the game uses come from here (the rod, float, bucket and dishes: lily_fishing.py).
Usage: python -I lily_waters.py <out_dir> [--sheet]   -> fish_<id>_00, fish_pond_<water>_00..02, ingredient_fillet_<water>_00;
with --sheet also the review sheets
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_finds as lf
import lily_fish_more as more
import lily_fishing as fish
from lily_fishing import col, cut, dots, eye
from lily_pixels import MAT, ell, line, poly, rect, rgb

MAT.update({
    "grass": ("a8e46c", "68b83c", "428428", "1c440e"),
    "sand": ("fff0c0", "ecd08c", "c4a460", "685020"),
    "deep": ("7cc4f0", "2c78c0", "1c508c", "0a2448"),
    "bog": ("b8bc60", "7c8834", "545e20", "262c0a"),
    "mud": ("a88660", "7c5c3c", "543c26", "281a0e"),
    "trout": ("c8c890", "969c54", "646c30", "30360e"),
    "trouthue": ("ffb8c0", "ec7c90", "b8485c", "601c2a"),
    "pike": ("8cb470", "54804c", "345832", "142a14"),
    "sardine": ("f4f8ff", "c4d0e4", "8694b0", "36425c"),
    "bass": ("d4dcd8", "8c9ca0", "5c6c78", "242e3c"),
    "clown": ("ffb050", "f47c1c", "c04c10", "4c1808"),
    "tang": ("6ca4ff", "2c60e4", "1c3ca4", "0c1444"),
    "tangtail": ("fff080", "f8cc2c", "c08c14", "5c3c08"),
    "crab": ("ffa070", "e85430", "ac2c18", "560c04"),
    "skipper": ("d0b488", "a08058", "705438", "36240f"),
    "eel": ("8c9458", "5a6434", "3a421c", "181c06"),
    "lakeflesh": ("fffaf0", "fbe4d0", "d8b8a0", "80584a"),
    "riverflesh": ("ffc090", "f8884c", "c85c24", "6c2808"),
    "swampflesh": ("e8d8c0", "c4ac90", "948068", "483828"),
})


# ---- the ponds, 56 x 16 like the first one, three frames each ----------------------------------------------------------------


# ---- the new fish, facing left ------------------------------------------------------------------------------------------------

def trout(cv):                                    # 22 x 11: a lean runner, a pink stripe, speckles
    cv.paint(poly((14, 5), (21, 1), (19, 5), (21, 9)), "trout")
    cv.paint(poly((8, 3), (11, 0), (13, 3)), "trout")
    cv.paint(poly((8, 7), (10, 10), (12, 7)), "trouthue")
    body = poly((1, 6), (4, 3), (9, 2), (13, 3), (17, 5), (13, 7), (9, 8), (4, 8))
    cv.paint(body, "trout")
    cv.px[line([(4, 6), (15, 5)])] = col("trouthue", 1)
    cv.px[7, 4:13][body[7, 4:13]] = col("belly", 1)
    for x, y in ((8, 3), (11, 4), (13, 4), (9, 4), (14, 6), (19, 3), (19, 7)):
        dots(cv, [(x, y)], "trout", 3)
    eye(cv, 4, 4)


def pike(cv):                                     # 30 x 10: a long ambusher, a flat duck snout, fins set far back
    cv.paint(poly((22, 4), (29, 0), (27, 4), (29, 8), (22, 6)), "pike")
    cv.paint(poly((17, 3), (21, 0), (23, 4)), "perchfin")
    cv.paint(poly((17, 6), (20, 9), (23, 6)), "perchfin")
    cv.paint(poly((0, 5), (7, 3), (12, 2), (21, 3), (25, 5), (21, 7), (10, 8), (5, 7), (0, 7)), "pike")
    cv.px[line([(0, 6), (6, 6)])] = col("pike", 3)                  # the long mouth
    for x in (2, 4):
        dots(cv, [(x, 5)], "bobwhite", 0)                           # teeth
    for x, y in ((10, 4), (13, 5), (14, 3), (17, 5), (19, 4), (11, 6), (16, 6), (22, 5)):
        dots(cv, [(x, y)], "lemon", 2)
    eye(cv, 7, 4)


def sardine(cv):                                  # 18 x 7: slim and bright, a blue back, a sharp forked tail
    cv.paint(poly((11, 3), (17, 0), (14, 3), (17, 6)), "sardine")
    body = poly((1, 3), (4, 1), (9, 1), (13, 3), (9, 5), (4, 5))
    cv.paint(body, "sardine")
    cv.px[2, 4:11][body[2, 4:11]] = col("deep", 1)
    for x in (7, 9, 11):
        dots(cv, [(x, 3)], "deep", 2)
    eye(cv, 3, 3)


def sea_bass(cv):                                 # 26 x 13: a sturdy grey fish, a big jaw, two back fins, a pale belly, an unimpressed look
    cv.paint(poly((19, 6), (25, 1), (23, 6), (25, 11)), "bass")
    cv.paint(poly((7, 4), (9, 0), (11, 1), (13, 4)), "bass")        # the spiny fin
    cv.paint(poly((14, 4), (16, 1), (19, 5)), "bass")               # and the soft one
    cv.paint(poly((14, 8), (16, 12), (18, 8)), "bass")
    body = poly((0, 7), (3, 4), (8, 3), (14, 3), (20, 5), (20, 7), (14, 9), (7, 10), (3, 9))
    cv.paint(body, "bass")
    cv.px[8, 5:15][body[8, 5:15]] = col("sardine", 0)               # the pale belly
    cv.px[line([(9, 5), (19, 6)])] = col("bass", 2)                 # the line along its side
    cv.px[line([(1, 7), (4, 8)])] = col("bass", 3)                  # the mouth, turned down
    cv.px[line([(8, 7), (11, 7)])] = col("bass", 2)                 # the near fin
    cv.px[8, 10:12] = col("bass", 2)
    eye(cv, 4, 5)


def clownfish(cv):                                # 20 x 13: small and round, three white bands edged in dark, rounded fins
    cv.paint(ell(14, 3, 19, 9), "clown")
    cv.paint(ell(5, 0, 10, 5) | ell(9, 1, 14, 6), "clown")
    cv.paint(ell(8, 8, 12, 12), "clown")
    body = ell(0, 2, 15, 10)
    cv.paint(body, "clown")
    inner = np.zeros_like(body)
    inner[3:10, 1:15] = body[3:10, 1:15]
    for x, w in ((5, 2), (10, 2), (14, 1)):
        for k in range(-1, w + 1):
            column = [y for y in range(3, 10) if inner[y, x + k]] if x + k < 15 else []
            for y in column:
                cv.px[y, x + k] = col("clown", 3) if k in (-1, w) else col("bobwhite", 0)
    cv.px[line([(1, 7), (2, 7)])] = col("clown", 3)                 # the mouth
    eye(cv, 3, 5)


def blue_tang(cv):                                # 22 x 14: a flat blue oval, a dark hook along its side, a yellow tail
    cv.paint(poly((16, 6), (21, 1), (20, 6), (21, 12), (16, 8)), "tangtail")
    cv.paint(poly((5, 3), (9, 0), (15, 2), (17, 5)), "tang")
    cv.paint(poly((6, 10), (9, 13), (15, 12), (17, 8)), "tang")
    cv.paint(ell(0, 2, 17, 12), "tang")
    dark = line([(6, 4), (10, 4), (14, 5), (15, 7)], 2) | line([(14, 8), (11, 9), (9, 8), (8, 6)])
    cv.px[dark] = col("tang", 3)
    cv.paint(poly((6, 8), (8, 8), (8, 10)), "tangtail", outline=False)
    cv.px[line([(1, 8), (2, 8)])] = col("tang", 3)
    eye(cv, 3, 6)


def crab(cv):                                     # 22 x 15: wide shell, two raised claws, eyes on stalks
    for path in ([(6, 10), (2, 11), (1, 14)], [(7, 11), (5, 14)], [(15, 10), (19, 11), (20, 14)], [(14, 11), (16, 14)]):
        cv.paint(line(path, 2), "crab")
    for claw, notch in (((0, 1, 6, 7), [(3, 1), (3, 2), (3, 3)]), ((15, 1, 21, 7), [(18, 1), (18, 2), (18, 3)])):
        cv.paint(ell(*claw), "crab")
        for x, y in notch:
            cv.px[y, x] = 0
    cv.paint(line([(4, 7), (6, 9)], 2) | line([(17, 7), (15, 9)], 2), "crab")
    cv.paint(ell(5, 6, 16, 13), "crab")
    for x in (8, 13):
        cv.px[line([(x, 4), (x, 7)])] = col("crab", 2)
        cv.paint(ell(x - 1, 2, x + 1, 5), "bobwhite")
        cv.px[3, x] = (20, 16, 24, 255)
    cv.px[line([(9, 10), (10, 11), (12, 10)])] = col("crab", 3)


def mudskipper(cv):                               # 23 x 13: eyes bulging on top, a tall spotted fin, stubby arm fins
    cv.paint(poly((10, 6), (11, 1), (13, 2), (15, 0), (17, 7)), "perchfin")
    for x, y in ((12, 3), (15, 3), (14, 5)):
        dots(cv, [(x, y)], "deep", 0)
    cv.paint(poly((17, 8), (22, 5), (22, 11), (18, 10)), "skipper")
    cv.paint(ell(1, 5, 9, 11) | poly((5, 5), (13, 6), (19, 8), (19, 10), (7, 11)), "skipper")
    cv.paint(poly((8, 10), (6, 12), (11, 12), (11, 10)), "skipper")
    for x in (3, 7):
        cv.paint(ell(x - 2, 1, x + 2, 6), "skipper")
        cv.paint(ell(x - 1, 2, x + 1, 4), "bobwhite")
        cv.px[3, x] = (20, 16, 24, 255)
    cv.px[line([(1, 9), (6, 9)])] = col("skipper", 3)               # a wide mouth
    for x, y in ((10, 8), (13, 9), (16, 9), (8, 7)):
        dots(cv, [(x, y)], "skipper", 2)


def eel(cv):                                      # 30 x 14: one long wave, a yellow belly
    spine = [(3, 5), (7, 4), (11, 6), (14, 9), (18, 10), (22, 8), (25, 5), (29, 3)]
    body = ell(0, 2, 7, 8)
    for i in range(len(spine) - 1):
        (x0, y0), (x1, y1) = spine[i], spine[i + 1]
        for k in range(5):
            x, y, r = x0 + (x1 - x0) * k / 5, y0 + (y1 - y0) * k / 5, 2.8 - 0.32 * i
            body |= ell(int(round(x - r)), int(round(y - r)), int(round(x + r)), int(round(y + r)))
    cv.paint(body, "eel")
    for i in range(len(spine) - 3):
        (x0, y0), (x1, y1) = spine[i], spine[i + 1]
        cv.px[line([(x0, y0 + 2), (x1, y1 + 2 if i < 3 else y1 + 1)])] = col("chip", 2)
    cv.px[line([(0, 6), (3, 6)])] = col("eel", 3)
    eye(cv, 3, 4)


# ---- a fillet per water, each its own cut ---------------------------------------------------------------------------------------

def river_fillet(cv):                             # a round orange steak with its bone
    cv.paint(ell(2, 3, 14, 13), "trout")
    cv.paint(ell(4, 4, 13, 12), "riverflesh", outline=False)
    for a, b in (((6, 6), (8, 8)), ((11, 6), (9, 8)), ((6, 10), (8, 8)), ((11, 10), (9, 8))):
        cv.px[line([a, b])] = col("riverflesh", 0)
    cv.paint(ell(7, 7, 10, 9), "bobwhite")


def lake_fillet(cv):                              # a long pale flaky fillet, tapering
    cv.paint(poly((1, 7), (4, 5), (9, 4), (15, 6), (15, 8), (10, 11), (4, 11), (1, 10)), "lakeflesh")
    for x in (5, 8, 11):
        cv.px[line([(x, 6), (x + 2, 8), (x, 10)])] = col("lakeflesh", 2)
    cv.px[line([(2, 11), (9, 11), (14, 8)])] = col("pike", 1)


def ocean_fillet(cv):                             # white with blue skin (the salt one already in the game)
    fish.fillet(cv, True)


def swamp_fillet(cv):                             # a dusky chunk, skin on top, a sprig of something
    cv.paint(poly((2, 6), (7, 3), (14, 6), (14, 10), (9, 14), (2, 11)), "swampflesh")
    cv.paint(poly((2, 6), (7, 3), (14, 6), (9, 9)), "eel")
    cv.px[line([(9, 9), (9, 14)])] = col("swampflesh", 2)
    for x, y in ((6, 5), (9, 6), (11, 6)):
        dots(cv, [(x, y)], "chip", 2)
    cv.px[line([(11, 4), (14, 1)])] = col("grass", 2)
    dots(cv, [(12, 1), (13, 3), (14, 2), (15, 1)], "grass", 0)


# ---- the strange waters: cave, deepwater, lava, slime -----------------------------------------------------------------------------

MAT.update({
    "stone": ("9a90a8", "6c6280", "48405c", "1e1830"),
    "gloom": ("5c90a0", "28505e", "163440", "061418"),
    "glow": ("d8fff8", "68f0d8", "28b4a8", "0c5860"),
    "pale": ("fff4f4", "f0d0d4", "c89ca8", "6c4454"),
    "abyss": ("3c5490", "1c2c60", "101a40", "04081c"),
    "angler": ("8c6c94", "5c3c68", "3c2448", "180a20"),
    "squid": ("ffb4d4", "e0689c", "a83c70", "541434"),
    "lava": ("ffe860", "ff9018", "d83c08", "601000"),
    "basalt": ("7c6c6c", "4c3c40", "302428", "100a0c"),
    "slime": ("d4ff90", "8ce040", "54a820", "225008"),
    "gel": ("e4c8ff", "b080f0", "7848c0", "34186c"),
})


def cavefish(cv):                                 # 20 x 10: pale, no eyes at all, long feelers and a veil of a tail
    cv.paint(poly((12, 4), (19, 0), (17, 3), (19, 5), (17, 7), (19, 9), (12, 6)), "pale")
    cv.paint(ell(1, 2, 14, 8), "pale")
    cv.px[line([(3, 3), (0, 1)])] = col("pale", 3)
    cv.px[line([(3, 7), (0, 9)])] = col("pale", 3)
    cv.px[line([(6, 4), (6, 6)])] = col("pale", 2)
    dots(cv, [(3, 5), (4, 5)], "squid", 2)


def shrimp(cv):                                   # 24 x 14: an arched back in plates, a fan tail curled under, long feelers
    back = [(6, 7), (10, 4), (15, 4), (19, 6), (20, 9), (18, 11)]
    body = ell(3, 4, 9, 10)
    for i in range(len(back) - 1):
        (x0, y0), (x1, y1) = back[i], back[i + 1]
        for k in range(5):
            x, y, r = x0 + (x1 - x0) * k / 5, y0 + (y1 - y0) * k / 5, 3.2 - 0.4 * i
            body |= ell(int(round(x - r)), int(round(y - r)), int(round(x + r)), int(round(y + r)))
    cv.paint(poly((18, 10), (14, 9), (15, 12), (13, 13), (19, 13)), "glow")          # the fan
    cv.paint(body, "glow")
    for a, b in (((10, 2), (9, 6)), ((13, 2), (13, 6)), ((17, 3), (15, 7))):          # the plates
        cv.px[line([a, b])] = col("glow", 2)
    for a in (((5, 10), (4, 13)), ((8, 10), (7, 13)), ((11, 8), (11, 11))):           # legs
        cv.px[line(list(a))] = col("glow", 2)
    cv.px[line([(3, 5), (6, 1), (14, 0), (23, 1)])] = col("glow", 1)                  # feelers swept back
    cv.px[line([(3, 8), (0, 10), (1, 13)])] = col("glow", 1)
    cv.paint(ell(3, 5, 6, 8), "bobwhite")
    cv.px[6, 4] = (20, 16, 24, 255)


def angler(cv):                                   # 22 x 19: all jaw, needle teeth, a lamp on a stalk
    cv.paint(poly((15, 10), (21, 6), (20, 11), (21, 16), (15, 13)), "angler")
    cv.paint(ell(3, 5, 17, 17), "angler")
    cv.paint(poly((0, 10), (9, 11), (10, 13), (2, 16)), "abyss", shade=False)
    for x in (1, 3, 5, 7):
        dots(cv, [(x, 11)], "bobwhite", 0)
    for x in (3, 5, 7):
        dots(cv, [(x, 14)], "bobwhite", 0)
    cv.px[line([(10, 5), (8, 1), (4, 1), (2, 3)])] = col("angler", 3)
    cv.paint(ell(0, 3, 4, 7), "lemon")
    cv.paint(ell(8, 7, 11, 10), "bobwhite")
    cv.px[8, 9] = (20, 16, 24, 255)


def squid(cv):                                    # 18 x 22: a pointed hood with side fins, big eyes, trailing arms
    cv.paint(poly((9, 0), (14, 7), (13, 12), (5, 12), (4, 7)), "squid")
    cv.paint(poly((6, 3), (1, 7), (5, 8)) | poly((12, 3), (17, 7), (13, 8)), "squid")
    for path in ([(6, 12), (3, 16), (4, 19), (1, 21)], [(8, 12), (7, 17), (8, 21)], [(10, 12), (11, 17), (10, 21)],
                 [(12, 12), (15, 16), (14, 19), (17, 21)]):
        cv.paint(line(path, 2), "squid")
    for x in (7, 11):
        cv.paint(ell(x - 1, 8, x + 1, 11), "bobwhite")
        cv.px[10, x] = (20, 16, 24, 255)
    dots(cv, [(9, 3), (8, 5), (11, 6)], "squid", 0)


def lava_eel(cv):                                 # 28 x 22: reared up in an S, head high, a mane of flame down its back
    spine = [(5, 6), (10, 7), (12, 11), (9, 15), (11, 18), (16, 18), (21, 15), (24, 11)]
    body = ell(1, 3, 10, 10)
    for i in range(len(spine) - 1):
        (x0, y0), (x1, y1) = spine[i], spine[i + 1]
        for k in range(5):
            x, y, r = x0 + (x1 - x0) * k / 5, y0 + (y1 - y0) * k / 5, 3.0 - 0.3 * i
            body |= ell(int(round(x - r)), int(round(y - r)), int(round(x + r)), int(round(y + r)))
    for tri in (((8, 5), (13, 0), (12, 7)), ((12, 7), (19, 5), (14, 11)), ((13, 11), (18, 11), (13, 15)), ((17, 16), (19, 11), (21, 14))):
        cv.paint(poly(*tri), "lava")
    cv.paint(poly((23, 12), (22, 6), (25, 8), (27, 4), (27, 11)), "lava")             # the flame of its tail
    cv.paint(body, "basalt")
    for x, y in ((11, 9), (11, 13), (9, 16), (13, 18), (18, 17), (22, 14)):
        dots(cv, [(x, y), (x, y + 1)], "lava", 1)
    cv.px[line([(1, 9), (3, 10), (6, 9)])] = col("lava", 1)                           # a burning mouth, low on the jaw
    cv.paint(ell(3, 4, 6, 7), "lemon")                                                # one clear eye
    cv.px[5, 4] = (20, 16, 24, 255)
    cv.px[6, 4] = (20, 16, 24, 255)


def ember_crab(cv):                               # 26 x 18: a smoking volcano for a shell, eyes on stalks, one huge pincer
    for path in ([(11, 14), (9, 17)], [(15, 14), (15, 17)], [(20, 14), (22, 17)]):
        cv.paint(line(path, 2), "lava")
    cv.paint(line([(11, 13), (6, 11), (5, 8)], 3), "lava")                            # the arm
    cv.paint(ell(0, 0, 9, 9), "lava")
    for x, y in ((3, 0), (4, 0), (5, 0), (6, 0), (4, 1), (5, 1), (4, 2), (5, 2), (4, 3)):
        cv.px[y, x] = 0                                                               # the gap of the pincer
    cv.paint(poly((10, 15), (12, 11), (16, 5), (20, 5), (23, 12), (25, 15)), "basalt")
    cv.px[line([(16, 5), (19, 5)])] = col("lava", 0)                                  # the crater
    cv.px[line([(18, 6), (18, 9), (20, 12)])] = col("lava", 1)
    dots(cv, [(18, 3), (20, 2), (19, 0), (22, 0)], "tin", 1)
    for x in (9, 14):                                                                 # eyes, well apart, on stalks
        cv.px[line([(x, 8), (x + 1, 12)])] = col("lava", 2)
        cv.paint(ell(x - 1, 5, x + 1, 8), "bobwhite")
        cv.px[7, x] = (20, 16, 24, 255)


def jellyfin(cv):                                 # 18 x 20: a bell of violet jelly with frilled, dangling ribbons
    cv.paint(ell(1, 1, 16, 14) & rect(0, 0, 18, 10), "gel")
    for x in (3, 7, 11, 15):
        cv.paint(ell(x - 2, 8, x + 1, 11), "gel")
    for i, x in enumerate((3, 6, 9, 12, 15)):
        o = 1 if i % 2 else -1
        cv.paint(line([(x, 11), (x + o, 14), (x - o, 17), (x, 19 - i % 2 * 2)], 1), "gel")
    for x in (6, 11):
        cv.px[6:8, x] = (20, 16, 24, 255)
    dots(cv, [(5, 3), (6, 3), (4, 4)], "bobwhite", 0)


def gloopfish(cv):                                # 20 x 15: a melting blob with googly eyes, fins that drip
    cv.paint(poly((13, 6), (19, 2), (18, 8), (19, 11), (13, 10)), "slime")
    cv.paint(ell(2, 2, 15, 12) | ell(4, 8, 8, 14) | ell(10, 9, 13, 13), "slime")
    cv.paint(ell(17, 12, 19, 14), "slime")
    cv.paint(ell(2, 3, 7, 8), "bobwhite")
    cv.paint(ell(8, 1, 12, 5), "bobwhite")
    cv.px[6, 4] = (20, 16, 24, 255)
    cv.px[3, 10] = (20, 16, 24, 255)
    cv.px[line([(3, 10), (6, 11), (9, 9)])] = col("slime", 3)
    dots(cv, [(12, 7), (11, 11)], "bobwhite", 0)


def cave_fillet(cv):                              # a thin ghost-white strip rolled into a coil
    cv.paint(ell(1, 3, 14, 14), "pale")
    cv.px[line([(12, 8), (10, 5), (6, 5), (4, 8), (6, 11), (9, 11), (10, 9), (8, 7), (7, 8)])] = col("pale", 2)
    dots(cv, [(4, 5), (5, 4)], "bobwhite", 0)


def deep_fillet(cv):                              # rings of dark meat on a skewer of bone
    cv.paint(line([(1, 15), (15, 1)], 1), "bobwhite")
    for x, y in ((5, 11), (8, 8), (11, 5)):
        cv.paint(ell(x - 3, y - 3, x + 3, y + 3) & ~ell(x - 1, y - 1, x + 1, y + 1), "squid")
    cv.paint(ell(1, 13, 3, 15), "bobwhite")


def lava_fillet(cv):                              # a black-crusted slab still burning in its cracks
    cv.paint(poly((1, 8), (5, 4), (12, 5), (15, 9), (11, 13), (4, 13)), "basalt")
    cv.px[line([(3, 8), (6, 9), (8, 6), (11, 10), (13, 9)])] = col("lava", 1)
    cv.px[line([(6, 9), (5, 12)])] = col("lava", 2)
    cv.paint(poly((6, 4), (8, 0), (9, 3), (11, 1), (11, 5)), "lava")


def slime_fillet(cv):                             # a wobbly cube of jelly
    cv.paint(poly((2, 6), (7, 3), (14, 5), (14, 12), (9, 15), (2, 13)), "slime")
    cv.paint(poly((2, 6), (7, 3), (14, 5), (9, 8)), "slime", shade=False)
    cv.px[line([(9, 8), (9, 14)])] = col("slime", 2)
    cv.paint(ell(4, 9, 7, 12), "gel")
    dots(cv, [(6, 5), (7, 5), (11, 10)], "bobwhite", 0)


# ---- the desert: quicksand and oasis -------------------------------------------------------------------------------

MAT.update({
    "quick": ("f4d890", "d4a858", "a87c34", "54380c"),
    "palm": ("90e070", "48ac3c", "2c742c", "0e3a14"),
    "oasis": ("b8fff0", "48d8d0", "209ca8", "084854"),
    "skink": ("ffe8a8", "e8b450", "b47c24", "583406"),
    "ray": ("e8c8a0", "bc9064", "886040", "44280e"),
    "worm": ("f0b0a0", "c87868", "945044", "481c18"),
    "pup": ("c0e8ff", "58b0f0", "2874c0", "0c3468"),
    "tilapia": ("f4d0c8", "d89890", "a86864", "54282c"),
    "mirage": ("fff8ff", "d8ecff", "c8b4f0", "7c68b8"),
})


def sandfish(cv):                                 # 24 x 11: a smooth gold skink that swims in sand: stubby legs, a pointed tail
    for path in ([(7, 8), (5, 10), (7, 10)], [(14, 8), (13, 10), (15, 10)]):
        cv.paint(line(path, 2), "skink")
    cv.paint(poly((0, 6), (4, 3), (9, 2), (15, 3), (23, 7), (16, 8), (9, 9), (3, 8)), "skink")
    for x in (8, 11, 14, 17):
        cv.px[line([(x, 3), (x - 1, 6)])] = col("mud", 2)
    cv.px[line([(1, 7), (5, 7)])] = col("skink", 3)
    eye(cv, 4, 5)


def dune_ray(cv):                                 # 26 x 16: a flat diamond of a fish with a whip of a tail
    cv.paint(poly((1, 8), (9, 1), (14, 4), (17, 8), (14, 12), (9, 15)), "ray")
    cv.paint(line([(16, 8), (20, 9), (23, 7), (25, 4)], 1), "ray")
    dots(cv, [(24, 4), (25, 3)], "dragonfin", 1)                    # the barb
    for x, y in ((8, 4), (11, 7), (8, 11), (13, 10), (10, 13)):
        dots(cv, [(x, y)], "sand", 1)
    for y in (6, 10):
        cv.paint(ell(3, y - 1, 6, y + 1), "bobwhite")
        cv.px[y, 4] = (20, 16, 24, 255)


def sandworm(cv):                                 # 24 x 20: a ringed worm rearing up, a round mouth full of teeth
    spine = [(7, 6), (12, 6), (15, 10), (14, 15), (18, 17), (22, 15)]
    body = ell(3, 2, 11, 11)
    for i in range(len(spine) - 1):
        (x0, y0), (x1, y1) = spine[i], spine[i + 1]
        for k in range(5):
            x, y, r = x0 + (x1 - x0) * k / 5, y0 + (y1 - y0) * k / 5, 4.0 - 0.6 * i
            body |= ell(int(round(x - r)), int(round(y - r)), int(round(x + r)), int(round(y + r)))
    cv.paint(body, "worm")
    for a, b in (((10, 3), (10, 10)), ((13, 4), (12, 11)), ((12, 10), (18, 10)), ((11, 13), (17, 14)), ((16, 15), (17, 19))):
        cv.px[line([a, b]) & body] = col("worm", 2)
    cv.paint(ell(0, 2, 7, 11), "mud")
    cv.px[ell(2, 4, 5, 9)] = (30, 10, 16, 255)
    dots(cv, [(2, 4), (5, 4), (1, 6), (6, 7), (2, 9), (5, 9), (4, 3), (3, 10)], "bobwhite", 0)


def pupfish(cv):                                  # 14 x 10: a tiny round blue one with a fan tail
    cv.paint(poly((8, 5), (13, 1), (12, 5), (13, 9)), "pup")
    cv.paint(poly((4, 3), (7, 0), (9, 3)), "pup")
    cv.paint(ell(1, 2, 10, 8), "pup")
    cv.px[line([(7, 3), (7, 7)])] = col("pup", 2)
    eye(cv, 4, 4)


def tilapia(cv):                                  # 22 x 15: a tall rosy fish with a long ragged back fin and a rounded tail
    cv.paint(ell(15, 4, 21, 12), "tilapia")
    cv.paint(poly((5, 4), (7, 1), (9, 3), (11, 0), (13, 3), (15, 1), (17, 6), (10, 5)), "perchfin")
    cv.paint(poly((10, 11), (14, 14), (16, 10)), "perchfin")
    body = ell(1, 3, 17, 12)
    cv.paint(body, "tilapia")
    for x in (8, 11, 14):
        cv.px[line([(x, 5), (x - 1, 10)]) & body] = col("tilapia", 2)
    cv.px[line([(1, 9), (3, 9)])] = col("tilapia", 3)
    eye(cv, 4, 6)


def miragefish(cv):                               # 26 x 18: pale and half there: long veils, broken into shimmering slices
    cv.paint(poly((13, 8), (20, 1), (25, 2), (21, 8), (25, 10), (22, 16), (17, 12)), "mirage")
    cv.paint(poly((6, 5), (11, 0), (15, 2), (14, 6)), "mirage")
    cv.paint(poly((7, 11), (9, 17), (13, 15), (12, 11)), "mirage")
    cv.paint(ell(1, 4, 17, 12), "mirage")
    for y, x0, x1 in ((3, 17, 26), (7, 9, 26), (10, 12, 20), (13, 19, 26)):          # gaps where you see through it
        cv.px[y, x0:x1] = 0
    dots(cv, [(8, 6), (12, 9), (21, 4), (10, 2)], "oasis", 0)
    dots(cv, [(9, 9), (19, 11)], "trouthue", 0)
    eye(cv, 4, 7)


def quicksand_fillet(cv):                         # a crumbed cutlet, sandy all over
    cv.paint(poly((1, 9), (3, 5), (8, 3), (13, 4), (15, 8), (12, 12), (6, 13), (2, 12)), "quick")
    for x, y in ((4, 7), (7, 5), (10, 6), (6, 9), (11, 9), (9, 11), (4, 11), (13, 7)):
        dots(cv, [(x, y)], "quick", 0 if (x + y) % 2 else 2)
    cv.px[line([(3, 12), (12, 11)])] = col("quick", 2)


def oasis_fillet(cv):                             # two bright pieces on a palm leaf, with a date
    cv.paint(poly((0, 13), (6, 8), (16, 6), (11, 13), (4, 15)), "palm")
    cv.px[line([(1, 13), (14, 7)])] = col("palm", 0)
    cv.paint(poly((3, 8), (6, 4), (10, 5), (8, 10), (4, 11)), "tilapia")
    cv.paint(poly((8, 9), (11, 6), (14, 8), (12, 11), (9, 12)), "tilapia")
    cv.paint(ell(10, 2, 13, 6), "mud")


DESERT = (
    ("oasis", "uncommon", oasis_fillet, (("pupfish", "common"), ("tilapia", "uncommon"), ("mirage fish", "epic"))),
    ("quicksand", "rare", quicksand_fillet, (("sandfish", "uncommon"), ("dune ray", "rare"), ("sandworm", "epic"))),
)


# ---- the far-out lakes: void, radiant and crystal ------------------------------------------------------------------

MAT.update({
    "void": ("8c5cd8", "241440", "140a28", "06020e"),
    "voidrim": ("c890ff", "7c40c0", "4c2080", "200840"),
    "radiant": ("ffffff", "fff2b0", "f8d060", "a87810"),
    "halo": ("fffef0", "ffe070", "e0a820", "70480a"),
    "crystal": ("f0ffff", "a0e4f8", "58a8dc", "1c4c80"),
    "prism": ("ffe0fc", "f098e8", "a858c0", "4c1c64"),
})


def nullfish(cv):                                 # 22 x 12: a shape cut out of the dark: only its edge and its eyes show
    body = poly((1, 6), (5, 2), (11, 1), (15, 4), (21, 1), (19, 6), (21, 11), (15, 8), (11, 11), (5, 10))
    cv.paint(body, "voidrim", shade=False)
    inner = body.copy()
    for a, b in ((0, 1), (0, -1), (1, 1), (1, -1)):
        inner &= np.roll(body, b, axis=a)
    cv.px[inner] = col("void", 3)
    for x in (5, 9):
        dots(cv, [(x, 5), (x + 1, 5)], "bobwhite", 0)


def stareater(cv):                                # 20 x 20: mostly a round open mouth with a night sky inside, a wisp of a tail
    cv.paint(poly((12, 7), (19, 3), (17, 9), (19, 16), (12, 13)), "voidrim")
    cv.paint(ell(1, 2, 15, 17), "void")
    cv.paint(ell(1, 5, 10, 15), "voidrim")
    cv.px[ell(2, 6, 9, 14)] = col("void", 3)
    for x, y in ((4, 8), (7, 10), (5, 12), (3, 11), (8, 8)):
        dots(cv, [(x, y)], "bobwhite", 0)
    dots(cv, [(6, 9)], "lemon", 1)
    eye(cv, 11, 5)


def sunfish(cv):                                  # 26 x 20: a round golden fish whose fins and tail are tongues of flame
    for tri in (((6, 6), (8, 0), (11, 4)), ((10, 4), (14, 0), (15, 5)), ((14, 5), (20, 1), (18, 8))):
        cv.paint(poly(*tri), "perchfin")
    cv.paint(poly((16, 9), (25, 2), (22, 9), (25, 11), (22, 13), (25, 19), (16, 13)), "perchfin")
    cv.paint(poly((9, 15), (13, 19), (15, 14)), "perchfin")
    body = ell(1, 4, 18, 17)
    cv.paint(body, "halo")
    cv.paint(ell(2, 10, 14, 16) & body, "radiant", outline=False, shade=False)     # a pale belly
    cv.px[line([(8, 7), (9, 10), (8, 14)])] = col("halo", 3)                        # the gill
    cv.paint(poly((10, 11), (15, 9), (14, 14)), "perchfin")                         # a side fin
    for x, y in ((12, 7), (14, 8), (15, 12), (13, 6)):
        dots(cv, [(x, y)], "radiant", 0)
    cv.px[line([(1, 12), (4, 12)])] = col("halo", 3)
    eye(cv, 5, 8)


def seraphfish(cv):                               # 26 x 20: a white fish with feathered wings and a ring over its head
    cv.paint(ell(3, 0, 11, 4) & ~ell(5, 1, 9, 3), "halo")
    for feather in (((11, 9), (17, 1), (20, 4), (15, 10)), ((13, 10), (22, 4), (23, 8), (16, 11)), ((14, 12), (23, 10), (22, 14), (16, 13))):
        cv.paint(poly(*feather), "bobwhite")
    cv.paint(poly((16, 12), (25, 9), (22, 13), (25, 18), (17, 15)), "radiant")
    cv.paint(ell(1, 7, 18, 16), "radiant")
    cv.paint(poly((7, 15), (9, 19), (13, 16)), "bobwhite")
    eye(cv, 5, 10)


def guppy(cv):                                    # 26 x 18: a faceted crystal fish: spiky back, a broad fan tail of shards
    for i, (tri, mat) in enumerate(((((14, 8), (22, 0), (20, 7)), "prism"), (((15, 9), (25, 6), (25, 11)), "crystal"),
                                    (((14, 10), (22, 17), (20, 11)), "prism"))):
        cv.paint(poly(*tri), mat)
    for tri in (((5, 6), (8, 1), (10, 5)), ((9, 5), (13, 0), (14, 7))):             # shards down its back
        cv.paint(poly(*tri), "prism")
    body = poly((1, 9), (6, 4), (12, 5), (17, 9), (12, 14), (6, 14))
    cv.paint(body, "crystal")
    cv.px[poly((6, 5), (11, 5), (9, 9))] = col("crystal", 0)                         # the facets
    cv.px[poly((9, 9), (16, 9), (12, 13))] = col("crystal", 2)
    for a, b in (((6, 5), (9, 9)), ((9, 9), (12, 5)), ((9, 9), (16, 9)), ((9, 9), (6, 13)), ((9, 9), (12, 13)), ((2, 9), (9, 9))):
        cv.px[line([a, b])] = col("crystal", 3) if a == (2, 9) else col("crystal", 2)
    cv.paint(poly((8, 13), (10, 17), (13, 13)), "prism")
    eye(cv, 4, 8)


def geode_turtle(cv):                             # 30 x 21: side view: a stony shell broken open at the top, crystals growing out
    skin = "leaf"
    for x0, x1 in ((13, 15), (24, 26)):                                             # the far legs, darker
        cv.paint(line([(x0, 15), (x1, 18)], 3), skin)
        cv.px[line([(x0, 15), (x1, 18)], 3)] = col(skin, 2)
    cv.paint(poly((26, 13), (29, 16), (24, 16)), skin)                              # the tail
    for foot in (((8, 14), (13, 14), (12, 19), (6, 19)), ((20, 14), (25, 14), (26, 19), (20, 19))):
        cv.paint(poly(*foot), skin)                                                 # the near legs, stout
    for x in (7, 9, 11, 21, 23, 25):
        dots(cv, [(x, 19)], "belly", 1)                                             # claws
    cv.paint(poly((5, 8), (11, 11), (11, 15), (5, 12)), skin)                       # the neck
    cv.paint(ell(0, 5, 8, 12) | ell(0, 8, 6, 12), skin)                             # the head, a blunt beak
    cv.px[line([(0, 10), (4, 10)])] = col(skin, 3)
    cv.paint(ell(2, 6, 4, 8), "bobwhite")
    cv.px[7, 3] = (20, 16, 24, 255)

    dome = ell(8, 5, 28, 25) & rect(0, 0, 30, 15)
    cv.paint(dome, "mud")
    for a, b in (((12, 14), (13, 10)), ((13, 10), (18, 9)), ((18, 9), (23, 10)), ((23, 10), (24, 14)), ((18, 9), (18, 14)),
                 ((13, 10), (11, 8)), ((23, 10), (26, 9))):                          # the plates of the shell
        cv.px[line([a, b]) & dome] = col("mud", 3)
    cv.paint(poly((6, 14), (10, 13), (27, 13), (29, 15), (9, 16)), "sand")          # the rim
    for x in (13, 17, 21, 25):
        cv.px[14:16, x] = col("sand", 3)

    mouth = ell(12, 4, 25, 9)                                                       # the broken top: white rind, dark hollow
    cv.paint(mouth, "bobwhite")
    cv.px[ell(14, 5, 23, 8)] = col("prism", 3)
    for tri, mat in ((((13, 7), (11, 2), (16, 6)), "prism"), (((15, 7), (17, 0), (19, 7)), "crystal"),
                     (((18, 7), (23, 1), (22, 7)), "prism"), (((21, 8), (26, 5), (23, 8)), "crystal")):
        cv.paint(poly(*tri), mat)
    cv.px[line([(17, 2), (17, 6)])] = col("crystal", 0)


def void_fillet(cv):                              # a fish steak cut across: round back, two belly flaps, violet flesh, night skin
    steak = ell(1, 1, 14, 11) | poly((1, 7), (6, 8), (5, 15), (2, 14)) | poly((9, 8), (14, 7), (13, 14), (10, 15))
    cv.paint(steak, "void", shade=False)
    cv.px[steak] = col("void", 3)                                                    # the skin
    flesh = steak & np.roll(steak, 1, 0) & np.roll(steak, -1, 0) & np.roll(steak, 1, 1) & np.roll(steak, -1, 1)
    cv.px[flesh] = col("voidrim", 1)
    for path in ([(3, 7), (5, 4), (7, 3)], [(12, 7), (10, 4), (8, 3)], [(5, 8), (7, 6)], [(10, 8), (8, 6)], [(3, 10), (4, 12)], [(12, 10), (11, 12)]):
        cv.px[line(path) & flesh] = col("voidrim", 0)                                # the rings of the muscle
    cv.paint(ell(6, 7, 9, 10), "bobwhite")                                           # the backbone
    for x, y in ((4, 1), (12, 3), (13, 13)):
        dots(cv, [(x, y)], "bobwhite", 0)


def radiant_fillet(cv):                           # a golden fillet like salmon: thick, white chevrons, crisp skin underneath
    top = poly((0, 9), (4, 5), (10, 3), (15, 5), (15, 9), (10, 11), (3, 12))
    cv.paint(top, "perchfin", shade=False)
    cv.px[top] = col("halo", 2)
    for x in (6, 11):
        cv.px[line([(x - 3, 5), (x, 8), (x - 3, 12)], 1) & top] = col("radiant", 1)
    cv.paint(poly((0, 10), (3, 13), (10, 12), (15, 9), (15, 11), (10, 15), (3, 15), (0, 12)), "halo")   # the skin side
    cv.px[line([(3, 14), (10, 13), (14, 11)])] = col("halo", 2)
    dots(cv, [(14, 0), (13, 1), (14, 1), (15, 1), (14, 2)], "radiant", 0)


def crystal_fillet(cv):                           # a long ice-pale fillet, flaky, its skin set with little crystals
    cv.paint(poly((0, 11), (3, 7), (8, 5), (14, 5), (15, 8), (12, 12), (6, 13), (2, 13)), "crystal")
    for x in (5, 10):
        cv.px[line([(x + 2, 5), (x - 1, 9), (x + 2, 12)])] = col("pup", 1)
    cv.px[line([(1, 13), (6, 13), (11, 12), (15, 8)], 2)] = col("pup", 2)
    for x, y in ((3, 13), (8, 13), (13, 11)):
        dots(cv, [(x, y)], "prism", 0)


# ---- for the game ---------------------------------------------------------------------------------------------------------------

IDS = {"golden dragon carp": "golden_carp", "blind cavefish": "cavefish", "glow shrimp": "glow_shrimp", "gloop fish": "gloopfish"}


MYSTIC = (
    ("crystal", "rare", crystal_fillet, (("crystal guppy", "uncommon"), ("geode turtle", "rare"))),
    ("void", "epic", void_fillet, (("nullfish", "rare"), ("star eater", "epic"))),
    ("radiant", "epic", radiant_fillet, (("sunfish", "rare"), ("seraph fish", "legendary"))),
)


def write_parts(out):
    """fish_<id>_00 for every fish, fish_pond_<water>_00..11 and ingredient_fillet_<water>_00."""
    def save(name, px):
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))

    import lily_pirate_sea
    import lily_ponds
    lily_pirate_sea.write_parts(out)                 # the fat-jawed fish of every water, and the chests
    for water, _, fillet, kinds in WATERS + STRANGE + DESERT + MYSTIC + ICE + TAR + WRECK:
        for f in range(lily_ponds.LOOP):
            save(f"fish_pond_{water}_{f:02d}", lily_ponds.draw(water, f))
        save(f"ingredient_fillet_{water}_00", cut(fillet, 16, 16))
        for name, _ in kinds:
            draw, size = NEW[name] if name in NEW else OLD[name]
            save(f"fish_{IDS.get(name, name.replace(' ', '_'))}_00", cut(draw, *size))


# ---- the sheet -------------------------------------------------------------------------------------------------------------------

OLD = {name: (draw, size) for name, _, draw, size in fish.FISH}
NEW = {"trout": (trout, (22, 11)), "pike": (pike, (30, 10)), "sardine": (sardine, (18, 7)), "sea_bass": (sea_bass, (26, 13)),
       "clownfish": (clownfish, (20, 13)), "blue tang": (blue_tang, (22, 14)),
       "crab": (crab, (22, 16)), "mudskipper": (mudskipper, (23, 13)), "eel": (eel, (31, 14)),
       "blind cavefish": (cavefish, (20, 10)), "glow shrimp": (shrimp, (24, 14)), "anglerfish": (angler, (22, 19)), "squid": (squid, (18, 22)),
       "lava eel": (lava_eel, (28, 22)), "ember crab": (ember_crab, (26, 18)), "jellyfin": (jellyfin, (18, 20)), "gloop fish": (gloopfish, (20, 15))}

NEW.update({"sandfish": (sandfish, (24, 11)), "dune ray": (dune_ray, (26, 16)), "sandworm": (sandworm, (24, 20)),
            "pupfish": (pupfish, (14, 10)), "tilapia": (tilapia, (22, 15)), "mirage fish": (miragefish, (26, 18))})

NEW.update({"nullfish": (nullfish, (22, 12)), "star eater": (stareater, (20, 20)), "sunfish": (sunfish, (26, 20)),
            "seraph fish": (seraphfish, (26, 20)), "crystal guppy": (guppy, (26, 18)), "geode turtle": (geode_turtle, (30, 21))})

# ---- the ice ---------------------------------------------------------------------------------------------

MAT.update({"snow": ("ffffff", "e8f2fc", "b4cce8", "5c7ca8"), "ice": ("e4f8ff", "a8dcf0", "6cb0d4", "2c5c84"),
            "char": ("8ca0b4", "4c6480", "344660", "101c30"), "rose": ("ffb09c", "e8705c", "b04440", "58181c"),
            "narwhal": ("c4d4e8", "8ca0c0", "62749a", "262e4c")})


def arctic_char(cv):                              # 26 x 13: a dark back with pale spots and a rose belly
    cv.paint(poly((19, 6), (25, 1), (23, 6), (25, 12)), "char")
    cv.paint(poly((9, 3), (13, 0), (16, 3)), "char")
    body = ell(0, 2, 21, 10)
    cv.paint(body, "char")
    cv.paint(body & rect(0, 7, 25, 12), "rose", outline=False, shade=False)
    for x, y in ((8, 4), (11, 5), (13, 3), (15, 5), (17, 4)):
        dots(cv, [(x, y)], "snow", 0)
    for x in (8, 13):
        cv.paint(poly((x, 10), (x + 2, 12), (x + 3, 9)), "rose")
        dots(cv, [(x + 1, 11)], "snow", 0)                                          # the white edge of the fin
    cv.px[line([(6, 4), (7, 6), (6, 8)])] = col("char", 3)
    eye(cv, 3, 4)


def icefish(cv):                                  # 26 x 14: see-through, long snout, its spine showing
    cv.paint(poly((20, 7), (25, 2), (25, 12)), "ice")
    cv.paint(poly((8, 4), (10, 0), (13, 3), (16, 1), (18, 5)), "ice")
    body = poly((0, 8), (6, 4), (13, 3), (21, 6), (21, 9), (13, 11), (6, 11))
    cv.paint(body, "ice")
    cv.px[line([(8, 7), (21, 7)])] = col("snow", 0)
    for x in (10, 13, 16, 19):
        cv.px[line([(x, 7), (x + 1, 5)])] = col("snow", 0)
        cv.px[line([(x, 7), (x + 1, 9)])] = col("snow", 0)
    cv.paint(ell(8, 8, 10, 10), "rose", outline=False)                              # its heart
    cv.px[line([(0, 9), (5, 9)])] = col("ice", 3)
    eye(cv, 5, 6)


def narwhal(cv):                                  # 36 x 22: a baby narwhal with a spiral tusk
    cv.paint(poly((26, 12), (31, 9), (35, 4), (34, 10), (35, 15), (31, 13), (27, 17)), "narwhal")
    body = ell(9, 8, 28, 20)
    cv.paint(body, "narwhal")
    cv.paint(ell(11, 15, 25, 20) & body, "snow", outline=False, shade=False)
    cv.paint(poly((17, 17), (21, 21), (23, 17)), "narwhal")
    cv.paint(line([(11, 11), (1, 2)], 2), "bobwhite")
    for x, y in ((9, 9), (6, 7), (3, 4)):
        dots(cv, [(x, y), (x + 1, y)], "sand", 2)
    for x, y in ((19, 11), (22, 13), (24, 11), (16, 10)):
        dots(cv, [(x, y)], "narwhal", 2)
    eye(cv, 13, 13)
    cv.px[line([(11, 16), (14, 17), (16, 16)])] = col("narwhal", 3)
    dots(cv, [(17, 5), (19, 3), (15, 3), (17, 2)], "snow", 0)                       # it blows


def ice_fillet(cv):                               # a rose-pink char fillet with white bands, on a few chips of ice
    for tri in (((0, 14), (2, 10), (5, 14)), ((10, 15), (13, 11), (15, 14))):
        cv.paint(poly(*tri), "ice")
    meat = poly((1, 9), (5, 5), (11, 4), (15, 6), (14, 9), (9, 12), (3, 12))
    cv.paint(meat, "rose")
    for x in (6, 11):
        cv.px[line([(x + 1, 5), (x - 2, 8), (x, 11)]) & meat] = col("snow", 2)
    cv.px[line([(2, 13), (9, 13), (14, 10)], 2)] = col("char", 1)
    dots(cv, [(13, 2), (12, 3), (13, 3), (14, 3), (13, 4)], "snow", 0)


NEW.update(more.FISH)
NEW.update({"arctic char": (arctic_char, (26, 13)), "icefish": (icefish, (26, 14)), "narwhal": (narwhal, (36, 22))})

ICE = (("ice", "uncommon", ice_fillet, (("arctic char", "uncommon"), ("icefish", "rare"), ("narwhal", "legendary"))),)
TAR = (("tar", "rare", more.tar_fillet, (("tar tadpole", "common"), ("bonefish", "uncommon"), ("oilfin", "rare"), ("skull crab", "rare"), ("pitch drake", "legendary"))),
       ("jungle", "rare", more.jungle_fillet, (("lungfish", "common"), ("piranha", "uncommon"), ("nautiloid", "uncommon"), ("dunkleosteus", "epic"), ("plesiosaur", "legendary"))))


WRECK = (("wreck", "uncommon", lambda cv: __import__("lily_pirate_sea").wreck_fillet(cv), ()),)      # its fish: lily_pirate_sea.py


WATERS = (  # name, how often, pond, fillet, fish as (name, rarity)
    ("river", "common", river_fillet, (("minnow", "common"), ("trout", "uncommon"), ("clockwork fish", "epic"), ("golden dragon carp", "legendary"))),
    ("lake", "common", lake_fillet, (("perch", "common"), ("pike", "rare"), ("koi", "epic"), ("spirit koi", "epic"))),
    ("ocean", "uncommon", ocean_fillet, (("sardine", "common"), ("sea_bass", "common"), ("crab", "uncommon"), ("pufferfish", "rare"), ("clownfish", "rare"), ("blue tang", "rare"), ("shy shark", "epic"))),
    ("swamp", "uncommon", swamp_fillet, (("mudskipper", "common"), ("catfish", "uncommon"), ("eel", "rare"), ("mossback", "epic"))),
)


STRANGE = (
    ("cave", "rare", cave_fillet, (("blind cavefish", "uncommon"), ("glow shrimp", "rare"))),
    ("deepwater", "rare", deep_fillet, (("squid", "rare"), ("coelacanth", "rare"), ("lantern ray", "rare"), ("anglerfish", "epic"))),
    ("lava", "epic", lava_fillet, (("ember crab", "rare"), ("lava eel", "epic"))),
    ("slime", "epic", slime_fillet, (("gloop fish", "uncommon"), ("jellyfin", "rare"))),
)


def sheet(path, waters):
    bg, ink = "3b4354", (236, 226, 207, 255)
    block = 240
    img = np.zeros((block * len(waters), 1100, 4), dtype=np.uint8)
    img[...] = (*rgb(bg), 255)
    words = []
    for i, (water, often, fillet, kinds) in enumerate(waters):
        top = i * block
        img[top:top + 2] = (*rgb("8a93a8"), 255)
        words.append((16, top + 10, f"{water.upper()}  ({often})"))
        lf.over(img, lf.big(cut(fillet, 16, 16), 6), 16, top + 40)
        words.append((16, top + 142, f"{water} fillet"))
        x = 160
        for name, rarity in kinds:
            draw, size = NEW[name] if name in NEW else OLD[name]
            lf.over(img, lf.big(cut(draw, *size), 7), x, top + 40)
            words.append((x, top + 210, f"{name} ({rarity})"))
            x += size[0] * 7 + 60
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, y, text in words:
        d.text((x, y), text, fill=ink)
    im.save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    write_parts(sys.argv[1])
    if "--sheet" in sys.argv:
        for name, waters in (("waters_sheet.png", WATERS), ("waters_strange_sheet.png", STRANGE), ("waters_desert_sheet.png", DESERT), ("waters_mystic_sheet.png", MYSTIC), ("waters_ice_sheet.png", ICE), ("waters_tar_sheet.png", TAR)):
            sheet(os.path.join(sys.argv[1], name), waters)
            print("wrote", os.path.join(sys.argv[1], name))
