"""The ponds she fishes in, one per water, at her own scale: 112 x 80 art pixels, the bottom row on the ground, three frames.
The water is the lower part; tall things stand on the FAR side (left, away from her), where the rod and line do not cross.
Usage: python -I lily_ponds.py <out_dir>   -> ponds_sheet.png (her fishing at every one, for review)
The game's pictures are written by lily_waters.py (fish_pond_<water>_00..02.png).
"""
import math
import os
import sys
from contextlib import contextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_finds as lf
import lily_fishing as fish
import lily_pixels as lp
import lily_waters                                  # noqa: F401  (its materials)
from lily_pixels import MAT, ell, line, poly, rect, rgb

W, H = 112, 80

MAT.update({"moss": ("b4d860", "789c34", "506c20", "24340c"), "cap": ("fff0c8", "e0c490", "b0905c", "54381c"),
            "lagoon": ("b8f4d0", "3ca48c", "24786c", "0c3c3c"), "straw_": ("f4dc98", "ccA458", "94703c", "4a3214"),
            "tarpit": ("6c6478", "2c2834", "1c1822", "0c0a10")})


@contextmanager
def big_canvas():
    """lily_pixels draws on 64 x 72; a pond needs more room."""
    old = lp.W, lp.H
    lp.W, lp.H = W, H
    try:
        yield
    finally:
        lp.W, lp.H = old


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


def dots(cv, pts, mat, tone=1):
    for x, y in pts:
        if 0 <= x < W and 0 <= y < H:
            cv.px[y, x] = col(mat, tone)


def stroke(cv, pts, mat, tone=1, width=1):
    cv.px[line(pts, width)] = col(mat, tone)


def star(cv, x, y, mat="bobwhite", tone=0):
    dots(cv, [(x, y - 2), (x, y - 1), (x - 2, y), (x - 1, y), (x, y), (x + 1, y), (x + 2, y), (x, y + 1), (x, y + 2)], mat, tone)


# ---- the basin every pond shares ---------------------------------------------------------------------------------------------

def basin(cv, frame, rim, water, glints=True, base_tone=1, deep_tone=2, glint_tone=0):
    """The bank and the water in it, lighter at the back, with glints drifting."""
    cv.paint(ell(1, 54, 110, 79) | ell(8, 52, 60, 70), rim)
    shape = ell(8, 57, 103, 75)
    cv.paint(shape, water, outline=True, shade=False)
    cv.px[shape] = col(water, base_tone)
    cv.px[shape & ~ell(6, 62, 105, 80)] = col(water, deep_tone)
    if glints:
        for i, (x, y, w) in enumerate(((24, 66, 10), (52, 71, 14), (74, 64, 11), (38, 61, 7), (84, 70, 8))):
            o = (frame + i) % 3 * 2 - 2
            stroke(cv, [(x + o, y), (x + w + o, y)], water, glint_tone)
    return shape


def pebbles(cv, mat, spots):
    for x, y, r in spots:
        cv.paint(ell(x - r, y - r // 2 - 1, x + r, y + r // 2 + 1), mat)


def reeds(cv, x, base, heights, mat, frame, heads=None):
    for i, h in enumerate(heights):
        sway = (frame + i) % 3 - 1
        top = (x + i * 4 + sway, base - h)
        stroke(cv, [(x + i * 4, base), (x + i * 4, base - h // 2), top], mat, 1, 2)
        if heads and i % 2 == 0:
            cv.paint(rect(top[0] - 1, top[1], top[0] + 1, top[1] + 8), heads)


def rock(cv, pts, mat="stone", lit=None):
    cv.paint(poly(*pts), mat)
    if lit:
        stroke(cv, lit, mat, 0)


# ---- one per water -----------------------------------------------------------------------------------------------------------

def river(cv, f):
    # a leaning willow on the far bank
    cv.paint(line([(16, 64), (15, 46), (20, 32)], 6), "mud")
    for box in ((2, 14, 26, 34), (16, 8, 42, 28), (28, 18, 48, 36)):
        cv.paint(ell(*box), "leaf")
    for i, x in enumerate((6, 12, 24, 34, 43)):
        stroke(cv, [(x, 30), (x - 1 + (f + i) % 3, 44 + i % 2 * 4)], "leaf", 2)
    water = basin(cv, f, "grass", "water")
    for i in range(6):                                              # the current
        x = (i * 19 + f * 6) % 90 + 10
        stroke(cv, [(x, 63 + i % 3 * 4), (x + 7, 62 + i % 3 * 4)], "water", 0)
    for x, y in ((40, 66), (76, 70)):
        rock(cv, [(x - 7, y + 3), (x - 4, y - 5), (x + 3, y - 6), (x + 8, y + 3)], "bank", [(x - 3, y - 4), (x + 2, y - 5)])
        dots(cv, [(x - 9 - f % 2, y + 3), (x + 10 + f % 2, y + 2), (x - 6, y + 5), (x + 6, y + 5)], "bobwhite", 0)
    pebbles(cv, "bank", ((6, 70, 4), (104, 68, 5), (20, 77, 3), (90, 76, 4)))
    reeds(cv, 100, 64, (16, 11), "grass", f)


def lake(cv, f):
    reeds(cv, 6, 66, (44, 30, 52, 24), "reed", f, heads="mud")
    basin(cv, f, "bank", "deep")
    for x, y, r in ((30, 70, 10), (84, 66, 9), (70, 72, 6), (46, 60, 5)):
        cv.paint(ell(x - r, y - r // 3 - 1, x + r, y + r // 3 + 1), "leaf")
        cv.px[poly((x, y), (x + r + 1, y - 2), (x + r + 1, y + 2))] = col("deep", 2)
    cv.paint(ell(81, 60, 89, 66), "trouthue")
    cv.paint(ell(83, 59, 87, 63), "trouthue")
    dots(cv, [(85, 62), (86, 62)], "chip", 1)
    cv.paint(rect(99, 52, 103, 68), "mud")                          # an old mooring post
    stroke(cv, [(99, 57), (103, 57)], "sand", 2)
    pebbles(cv, "bank", ((6, 72, 4), (104, 72, 4)))


def ocean(cv, f):
    # a little lighthouse on a rock out on the far side
    rock(cv, [(1, 66), (6, 50), (18, 46), (30, 52), (34, 66)], "stone", [(7, 51), (17, 48)])
    cv.paint(poly((11, 48), (13, 18), (21, 18), (23, 48)), "bobwhite")
    for y in (26, 38):
        cv.paint(rect(12, y, 22, y + 5), "bobred")
    cv.paint(rect(12, 11, 22, 18), "lemon" if f != 1 else "sand")
    stroke(cv, [(17, 11), (17, 18)], "stone", 3)
    cv.paint(poly((10, 11), (17, 3), (24, 11)), "bobred")
    if f != 1:
        for a, b in (((8, 14), (2, 12)), ((26, 14), (32, 12))):
            stroke(cv, [a, b], "lemon", 0)
    basin(cv, f, "sand", "deep")
    for i, x in enumerate((30, 50, 70, 88)):
        o = (f + i) % 3 * 2
        y = 62 + i % 2 * 7
        dots(cv, [(x + o, y + 1), (x + 1 + o, y), (x + 2 + o, y - 1), (x + 3 + o, y - 1), (x + 4 + o, y), (x + 5 + o, y + 1)], "bobwhite", 0)
    cv.paint(poly((88, 70), (91, 75), (97, 75), (93, 78), (95, 79), (89, 78), (83, 79), (85, 76), (80, 74), (86, 74)), "crab")
    cv.paint(poly((16, 78), (12, 72), (17, 68), (23, 68), (28, 72), (24, 78)), "trouthue")
    for x in (16, 20, 24):
        stroke(cv, [(20, 77), (x, 70)], "trouthue", 2)
    dots(cv, [(38, 77), (52, 78), (70, 77), (104, 68), (6, 70)], "sand", 3)


def swamp(cv, f):
    # a dead tree, hung with moss
    cv.paint(line([(20, 66), (18, 42), (22, 26), (18, 6)], 7), "mud")
    for path, width in (([(20, 40), (8, 30), (6, 18)], 4), ([(21, 28), (34, 18), (44, 16)], 4), ([(19, 16), (10, 8), (10, 2)], 3),
                        ([(34, 18), (36, 8)], 3)):
        cv.paint(line(path, width), "mud")
    cv.paint(ell(17, 33, 22, 39), "ray")
    cv.px[35:38, 19:21] = (20, 16, 24, 255)
    for i, (x, y, n) in enumerate(((7, 24, 14), (31, 20, 18), (43, 17, 12), (12, 9, 10))):
        stroke(cv, [(x, y), (x + (f + i) % 3 - 1, y + n)], "bog", 0, 2)
    basin(cv, f, "mud", "bog", glints=False)
    for k, (x, y) in enumerate(((30, 64), (44, 72), (62, 62), (80, 70), (90, 64), (54, 68), (36, 60), (72, 73), (18, 68))):
        dots(cv, [(x, y), (x + 1, y), (x + 3, y + 1), (x - 2, y + 1), (x + 1, y - 1)], "grass", 1 if k % 3 else 0)
    for i, (x, y) in enumerate(((50, 63), (86, 68), (40, 69))):
        k = (f + i) % 3
        if k:
            cv.paint(ell(x - k - 1, y - k - 1, x + k + 1, y + 1), "bog")
            dots(cv, [(x - 1, y - k)], "bobwhite", 0)
    for x, y in ((98, 60), (104, 64)):                              # toadstools
        cv.paint(rect(x - 1, y - 4, x + 1, y + 2), "belly")
        cv.paint(ell(x - 5, y - 9, x + 5, y - 2) & rect(0, 0, W, y - 4), "bobred")
        dots(cv, [(x - 2, y - 7), (x + 2, y - 6)], "bobwhite", 0)
    reeds(cv, 3, 72, (20, 14), "bog", f)


def oasis(cv, f):
    # two palms, one tall enough to sit under
    def palm(base, top, size):
        mid = ((base[0] + top[0]) // 2 - 4, (base[1] + top[1]) // 2)
        cv.paint(line([base, mid, top], 6 if size > 1 else 4), "mud")
        for k in range(1, 7):
            x = base[0] + (top[0] - base[0]) * k // 7 - (4 if 2 <= k <= 5 else 2)
            y = base[1] + (top[1] - base[1]) * k // 7
            stroke(cv, [(x - 2, y), (x + 3, y - 1)], "mud", 2)
        s = 1.0 if size > 1 else 0.6
        sway = f % 3 - 1
        for dx, dy, bend in ((-24, 6, -10), (-18, -8, -8), (-2, -13, -4), (16, -9, -9), (23, 5, -10), (9, 14, -6), (-10, 14, -6)):
            tip = (top[0] + int(dx * s) + sway, top[1] + int(dy * s))
            mid_ = (top[0] + int(dx * s * 0.5), top[1] + int((dy * 0.5 + bend * 0.7) * s))
            cv.paint(poly(top, mid_, tip, (mid_[0], mid_[1] + int(7 * s))), "palm")
            stroke(cv, [top, mid_, tip], "palm", 0)
        for dx, dy in ((-4, 3), (3, 4), (0, 0)):
            cv.paint(ell(top[0] + dx - 3, top[1] + dy - 1, top[0] + dx + 2, top[1] + dy + 4), "mud")
    palm((36, 60), (44, 36), 1)
    palm((14, 64), (26, 16), 2)
    basin(cv, f, "sand", "oasis")
    for x, y in ((6, 66), (10, 68), (99, 62), (103, 66), (58, 56)):
        for dx in (-3, 0, 3):
            stroke(cv, [(x, y), (x + dx + (f % 2 if dx else 0), y - 7)], "grass", 1 if dx else 0)
    star(cv, 44 + f * 3, 68)
    pebbles(cv, "sand", ((22, 77, 4), (86, 77, 5)))


def quicksand(cv, f):
    cv.paint(line([(14, 66), (14, 18)], 9), "palm")                 # a tall cactus
    cv.paint(line([(14, 44), (4, 42), (4, 28)], 6), "palm")
    cv.paint(line([(14, 36), (26, 34), (26, 22)], 6), "palm")
    for y in range(22, 64, 6):
        dots(cv, [(12, y), (16, y + 3)], "bobwhite", 0)
    cv.paint(ell(11, 11, 17, 18), "trouthue")
    cv.paint(ell(1, 52, 110, 79) | ell(8, 50, 60, 70), "sand")
    for box, tone in (((8, 56, 103, 77), 1), ((22, 59, 88, 74), 2), ((40, 63, 72, 72), 3)):
        cv.px[ell(*box)] = col("quick", tone)
    cv.px[ell(50, 65, 63, 69)] = (44, 26, 8, 255)
    spiral = []
    for k in range(90):
        turn = k / 90 * 3 * 2 * math.pi + f * 2.1
        r = 1 - k / 100
        spiral.append((int(round(56 + math.cos(turn) * 44 * r)), int(round(67 + math.sin(turn) * 10 * r))))
    for i in range(len(spiral) - 1):
        if i % 9 < 6:
            stroke(cv, [spiral[i], spiral[i + 1]], "quick", 0 if i < 45 else 1)
    cv.paint(ell(78, 56, 93, 68), "bobwhite")                       # a skull going under
    for x in (82, 88):
        cv.paint(ell(x - 2, 60, x + 1, 64), "mud", outline=False)
    stroke(cv, [(74, 68), (96, 68)], "quick", 1, 2)
    for x, h in ((32, 12), (37, 16), (42, 11)):                     # ribs of something that did not get out
        stroke(cv, [(x, 66), (x - 1, 66 - h), (x + 4, 66 - h - 3)], "bobwhite", 1, 2)


def tar(cv, f):                                     # a tar pit: black and shining, slow bubbles, something big that did not get out
    basin(cv, f, "mud", "tarpit", glints=False)
    for x, top in ((19, 30), (28, 20), (37, 22), (46, 33)):         # its ribs, standing in the tar and curving over
        cv.paint(line([(x + 2, 63), (x - 4, 48), (x - 3, (50 + top) // 2), (x + 3, top), (x + 10, top - 3)], 4), "bobwhite")
        stroke(cv, [(x - 3, 64), (x + 7, 64)], "tarpit", 0)
        stroke(cv, [(x - 2, 65), (x + 6, 65)], "tarpit", 1)
    for i, (x, y, w) in enumerate(((20, 69, 14), (58, 61, 14), (44, 71, 22), (80, 68, 12))):      # slow oily shine
        o = (f + i) % 3
        stroke(cv, [(x + o, y), (x + w - o, y)], "tarpit", 0)
    dots(cv, [(27, 70), (28, 70), (64, 62), (65, 62), (55, 72)], "glowray", 1)
    dots(cv, [(30, 70), (67, 62), (57, 72)], "rose", 1)
    for i, (x, y) in enumerate(((38, 69), (72, 71), (60, 66))):     # a bubble swells and bursts
        size = (f + i) % 3
        if size < 2:
            cv.paint(ell(x - 2 - size, y - 2 - size * 2, x + 2 + size, y + 1), "tarpit")
            dots(cv, [(x - 1, y - 1 - size)], "bobwhite", 0)
        else:
            stroke(cv, [(x - 4, y + 1), (x + 4, y + 1)], "tarpit", 0)
    cv.paint(ell(83, 53, 100, 64), "bobwhite")                      # a skull with a long jaw, half under
    cv.paint(poly((84, 58), (75, 61), (75, 65), (93, 65)), "bobwhite")
    cv.paint(ell(89, 56, 93, 60), "tarpit", outline=False)
    for x in (77, 80, 83):
        dots(cv, [(x, 63)], "tarpit", 2)
    stroke(cv, [(72, 66), (101, 66)], "tarpit", 1, 2)
    pebbles(cv, "stone", ((16, 73, 4), (97, 74, 3)))


def frond(cv, root, tip, sag, mat, tone=1):
    """One long arching fern leaf with its leaflets hanging from it."""
    (ax, ay), (bx, by) = root, tip
    pts = [(ax + (bx - ax) * t / 8, ay + (by - ay) * t / 8 - sag * math.sin(t / 8 * math.pi)) for t in range(9)]
    pts = [(int(round(x)), int(round(y))) for x, y in pts]
    for i, (x, y) in enumerate(pts[1:], 1):
        n = 5 - abs(i - 4)
        cv.paint(line([(x, y), (x + (1 if bx > ax else -1), y + n + 1)], 2), mat)
    cv.paint(line(pts, 2), mat)
    stroke(cv, pts, mat, 0)


def jungle(cv, f):                                  # a warm lagoon from long ago: tree ferns, big leaves, a nest nobody is watching
    cv.paint(poly((13, 60), (15, 22), (21, 22), (22, 60)), "mud")    # the trunk of a tree fern, ringed
    for y in range(26, 60, 5):
        stroke(cv, [(15, y), (20, y + 1)], "mud", 2)
        dots(cv, [(16, y + 2), (17, y + 2)], "mud", 0)
    for tip, sag in (((1, 27), 9), ((40, 28), 11), ((4, 14), 7), ((34, 12), 8), ((13, 3), 5), ((26, 2), 5)):
        frond(cv, (18, 21), tip, sag, "palm")
    cv.paint(ell(15, 17, 22, 24), "moss")
    basin(cv, f, "moss", "lagoon")
    for root, tip, sag in (((33, 58), (22, 47), 4), ((34, 58), (47, 46), 5), ((34, 58), (30, 42), 3), ((34, 58), (40, 41), 3)):      # a fern on the bank
        frond(cv, root, tip, sag, "reed")
    cv.paint(ell(78, 53, 98, 60), "straw_")                          # the nest
    for x, y in ((81, 48), (87, 46), (92, 49)):
        cv.paint(ell(x - 3, y, x + 3, y + 8), "cap")
        dots(cv, [(x - 1, y + 3), (x + 1, y + 5), (x, y + 2)], "moss", 2)
    cv.paint(ell(78, 56, 98, 61), "straw_")
    for x in range(80, 97, 4):
        stroke(cv, [(x, 57), (x + 2, 60)], "straw_", 0 if x % 8 else 2)
    for x, y in ((64, 77), (72, 78)):                                # something large has walked here
        dots(cv, [(x, y), (x + 1, y), (x - 1, y - 1), (x + 2, y - 1), (x, y - 2)], "moss", 3)
    if f != 1:                                                       # and something is looking out of the water
        dots(cv, [(29, 65), (30, 65), (34, 65), (35, 65)], "lagoon", 3)
        dots(cv, [(29, 64), (34, 64)], "cap", 0)
        stroke(cv, [(27, 67), (38, 67)], "lagoon", 0)
    pebbles(cv, "stone", ((14, 73, 4), (22, 75, 2), (98, 72, 3)))


def fur(cv, x, y, rx):
    """A ragged patch of moss: a flat crown with tongues hanging from it."""
    cv.paint(poly((x - rx, y), (x - rx + 2, y - 2), (x - 1, y - 3), (x + rx - 2, y - 2), (x + rx, y), (x + rx - 2, y + 1),
                  (x + rx - 3, y + 4), (x + 2, y + 1), (x, y + 6), (x - 2, y + 1), (x - rx + 3, y + 3), (x - rx + 2, y)), "moss")
    dots(cv, [(x - rx // 2, y - 1), (x + 1, y - 2), (x + rx // 2, y - 1)], "moss", 0)


def cave(cv, f):
    # a rock arch at the back, everything furred with moss, and pale mushrooms in the damp
    cv.paint(poly((0, 68), (0, 16), (8, 6), (22, 2), (38, 6), (48, 14), (44, 20), (34, 14), (24, 12), (16, 18), (14, 40), (20, 66)), "stone")
    for x, y, h in ((27, 10, 14), (36, 14, 9), (19, 12, 8)):                        # stalactites under the arch
        cv.paint(poly((x - 3, y), (x + 3, y), (x, y + h)), "stone")
    for x, y, rx in ((9, 10, 8), (23, 4, 9), (39, 9, 7), (5, 30, 4), (10, 52, 6)):     # moss on the rock
        fur(cv, x, y, rx)
    for i, (x, y, n) in enumerate(((6, 12, 13), (16, 8, 7), (32, 9, 11), (44, 12, 8))):   # trailing strands
        stroke(cv, [(x, y), (x + (f + i) % 3 - 1, y + n)], "moss", 1)
        dots(cv, [(x + (f + i) % 3 - 1, y + n + 1)], "moss", 0)
    basin(cv, f, "stone", "gloom", glint_tone=0)
    for x, h, r in ((24, 22, 6), (34, 13, 5), (100, 17, 6)):                        # stalagmites with mossy caps
        cv.paint(poly((x - r, 64), (x - 2, 64 - h), (x + 1, 64 - h - 2), (x + r, 64)), "stone")
        fur(cv, x, 64 - h, 4)
    for x, y, r in ((10, 66, 7), (90, 74, 8), (106, 66, 5), (30, 77, 6)):           # moss along the bank
        fur(cv, x, y - 1, r)
    for x, y, h, w in ((43, 62, 9, 4), (49, 64, 6, 3), (93, 66, 8, 4)):             # cave mushrooms
        cv.paint(rect(x - 1, y - h, x + 1, y), "belly")
        cv.paint(ell(x - w, y - h - w, x + w, y - h + 2) & rect(0, 0, W, y - h), "cap")
        dots(cv, [(x - 1, y - h - 2)], "bobwhite", 0)
    for i, (x, start) in enumerate(((56, 24), (74, 38))):                           # drops
        k = (f + i) % 3
        if k < 2:
            dots(cv, [(x, start + k * 14), (x, start + 1 + k * 14)], "water", 0)
        else:
            stroke(cv, [(x - 4, 66), (x - 1, 64), (x + 1, 64), (x + 4, 66)], "water", 0)


def deepwater(cv, f):
    cv.paint(line([(12, 66), (12, 14)], 5), "mud")                  # a mooring post with a lamp over the drop
    cv.paint(line([(12, 16), (30, 14)], 4), "mud")
    stroke(cv, [(12, 28), (24, 15)], "mud", 2, 2)
    for y in range(17, 27, 3):
        cv.paint(rect(28, y, 29, y + 1), "tin")
    cv.paint(rect(24, 28, 33, 39), "lemon" if f != 2 else "sand")
    cv.paint(poly((22, 28), (28, 23), (35, 28)), "tin")
    cv.paint(rect(24, 39, 33, 41), "tin")
    stroke(cv, [(28, 29), (28, 38)], "tin", 3)
    basin(cv, f, "tin", "abyss", glints=False)
    cv.px[ell(20, 60, 91, 73)] = col("abyss", 2)
    cv.px[ell(36, 63, 76, 71)] = col("abyss", 3)
    for x, y in ((6, 66), (20, 77), (42, 78), (70, 78), (92, 76), (105, 66), (96, 57)):
        cv.paint(ell(x - 1, y - 1, x + 1, y + 1), "tin")
    for i, (x, y) in enumerate(((46, 66), (66, 69), (78, 63))):     # eyes far down
        if (f + i) % 3:
            dots(cv, [(x, y), (x + 1, y), (x + 4, y), (x + 5, y)], "glow", 1)
    for i, x in enumerate((26, 92)):
        for k in range(3):
            y = 62 - ((f + i + k) % 3) * 5 - k * 4
            cv.paint(ell(x + k * 2, y, x + k * 2 + 2, y + 2), "pup")


def crystal(cv, f):
    def shard(x, base, h, r, mat):
        cv.paint(poly((x - r, base), (x - r, base - h + r * 2), (x, base - h), (x + r, base - h + r * 2), (x + r - 1, base)), mat)
        cv.px[poly((x - r + 1, base - h + r * 2), (x, base - h + 2), (x, base - 1), (x - r + 1, base - 1))] = col(mat, 0)
    shard(16, 66, 58, 7, "crystal")
    shard(29, 66, 38, 5, "prism")
    shard(6, 68, 34, 4, "prism")
    shard(40, 62, 18, 3, "crystal")
    basin(cv, f, "stone", "crystal", base_tone=1, deep_tone=2)
    cv.px[poly((40, 58), (58, 58), (44, 74), (28, 74))] = col("crystal", 0)
    shard(9, 76, 16, 3, "crystal")
    shard(99, 68, 22, 4, "prism")
    shard(105, 72, 13, 3, "crystal")
    shard(90, 79, 9, 3, "prism")
    for i, (x, y) in enumerate(((16, 12), (29, 32), (62, 68))):
        if (f + i) % 3 == 0:
            star(cv, x, y)


def lava(cv, f):
    # a basalt cliff of stacked columns on the far side, with the lava falling off its lip
    for x, top, w in ((0, 26, 9), (8, 14, 10), (17, 8, 12), (28, 20, 8)):
        cv.paint(rect(x, top, x + w, 66), "basalt")
        stroke(cv, [(x + 1, top + 1), (x + w - 2, top + 1)], "basalt", 0)
        for y in range(top + 12, 60, 14):
            stroke(cv, [(x + 1, y), (x + w - 1, y)], "basalt", 3)
    cv.paint(poly((16, 8), (38, 12), (38, 18), (18, 17)), "basalt")                 # the lip
    basin(cv, f, "basalt", "lava", glints=False, base_tone=1, deep_tone=2)
    fall = poly((20, 9), (33, 11), (39, 17), (42, 30), (43, 66), (31, 66), (32, 30), (29, 18), (21, 15))
    cv.paint(fall, "lava", shade=False)
    for x, mat_tone, phase in ((33, 0, 0), (36, 2, 5), (39, 0, 9)):                  # streaks running down it
        for y in range(20 + (f * 4 + phase) % 12, 62, 12):
            stroke(cv, [(x, y), (x, y + 6)], "lava", mat_tone, 2 if mat_tone == 0 else 1)
    stroke(cv, [(22, 11), (32, 13), (36, 18)], "lava", 0, 2)
    for i, (x, y, r) in enumerate(((31, 66, 5), (38, 68, 6), (45, 66, 4))):          # where it lands
        k = (f + i) % 3
        cv.paint(ell(x - r, y - r // 2 - k, x + r, y + r // 2), "lava", outline=False)
        dots(cv, [(x, y - r // 2 - k), (x - 1, y - r // 2 - k + 1), (x + 1, y - r // 2 - k + 1)], "lava", 0)
    for i, (x, y) in enumerate(((26, 58), (48, 56), (52, 62), (46, 48))):            # sparks off the splash
        if (f + i) % 3:
            dots(cv, [(x, y - (f + i) % 3 * 3), (x + 1, y - (f + i) % 3 * 3)], "lava", 0)
    for i, (x, y) in enumerate(((58, 63), (80, 70), (66, 72))):
        o = (f + i) % 3 * 2
        cv.paint(poly((x + o, y), (x + 4 + o, y - 2), (x + 11 + o, y), (x + 6 + o, y + 2)), "basalt", outline=False)
    for i, (x, y) in enumerate(((70, 66), (92, 68))):
        k = (f + i) % 3
        if k:
            cv.paint(ell(x - k - 1, y - k - 1, x + k + 1, y + 1), "lava")
    rock(cv, [(97, 70), (100, 56), (106, 60), (109, 72)], "basalt", [(100, 58), (105, 61)])


def slime(cv, f):
    # an old brick wall on the far side, a sewer pipe out of it, and the slime pouring from the pipe
    wall = poly((0, 68), (0, 14), (6, 14), (6, 9), (15, 9), (15, 15), (24, 15), (24, 68))
    cv.paint(wall, "bank")
    for row, y in enumerate(range(19, 64, 8)):
        stroke(cv, [(1, y), (23, y)], "bank", 3)
        for x in range(4 + row % 2 * 6, 24, 12):
            stroke(cv, [(x, y), (x, y + 8)], "bank", 3)
    for x, n in ((3, 9), (19, 6)):                                                  # old stains
        stroke(cv, [(x, 17), (x, 17 + n)], "bog", 1, 2)
    basin(cv, f, "stone", "slime", glints=False, base_tone=2, deep_tone=2)
    cv.paint(rect(12, 24, 32, 44), "tin")                                           # the pipe, its flange and bolts
    cv.paint(rect(12, 22, 16, 46), "tin")
    mouth = ell(26, 23, 40, 45)
    cv.paint(mouth, "tin")
    cv.paint(ell(29, 26, 37, 42), "abyss", outline=False)
    for y in (25, 34, 43):
        dots(cv, [(14, y)], "tin", 3)
    stroke(cv, [(17, 26), (27, 26)], "bobwhite", 0)
    pour = poly((29, 36), (36, 35), (43, 39), (48, 48), (49, 66), (38, 66), (38, 50), (34, 43), (29, 42))
    cv.paint(pour, "slime", shade=False)
    for x, tone, phase in ((41, 0, 0), (45, 2, 6)):
        for y in range(44 + (f * 3 + phase) % 9, 63, 9):
            stroke(cv, [(x, y), (x, y + 4)], "slime", tone, 2 if tone == 0 else 1)
    stroke(cv, [(30, 37), (36, 37), (42, 41)], "slime", 0, 2)
    drip = 46 + (f % 3) * 7                                                          # a drip off the pipe's lip
    cv.paint(ell(28, drip, 31, drip + 4), "slime")
    for i, (x, y, r) in enumerate(((37, 67, 5), (45, 69, 7), (53, 67, 4))):          # where it lands
        k = (f + i) % 3
        cv.paint(ell(x - r, y - r // 2 - k, x + r, y + r // 2), "slime", outline=False)
        dots(cv, [(x - 2, y - r // 2 - k + 1), (x - 1, y - r // 2 - k + 1)], "slime", 0)
    for i, (x, y, r) in enumerate(((66, 70, 4), (84, 66, 5), (74, 62, 2), (96, 70, 3), (22, 70, 3))):
        if (f + i) % 3:
            cv.paint(ell(x - r, y - r, x + r, y + r), "slime")
            dots(cv, [(x - 2, y - 2), (x - 1, y - 2)], "bobwhite", 0)


def void(cv, f):
    for i, (x, y, r) in enumerate(((16, 14, 10), (34, 34, 6), (7, 42, 5), (40, 8, 4), (102, 48, 3))):    # rocks that fell upward
        o = (f + i) % 3 - 1
        cv.paint(poly((x - r, y + o), (x - r // 3, y - r + o), (x + r, y - r // 3 + o), (x + r // 2, y + r // 2 + o),
                      (x, y + r + o), (x - r // 2, y + r // 2 + o)), "voidrim")
    cv.paint(ell(4, 54, 107, 79), "voidrim")
    water = ell(9, 57, 102, 76)
    cv.paint(water, "void", outline=False, shade=False)
    cv.px[water] = col("void", 3)
    cv.px[ell(24, 61, 88, 73)] = col("void", 2)
    for i, (x, y) in enumerate(((20, 66), (34, 61), (48, 71), (60, 63), (72, 72), (86, 64), (95, 69), (42, 65), (66, 68))):
        k = (f + i) % 3
        if k:
            dots(cv, [(x, y)], "bobwhite" if k == 2 else "voidrim", 0)
    star(cv, ((30, 70), (78, 66), (54, 61))[f % 3][0], ((30, 70), (78, 66), (54, 61))[f % 3][1], "voidrim", 0)
    for i, (x, y) in enumerate(((28, 20), (6, 28), (24, 46), (44, 24), (12, 4))):
        if (f + i) % 3:
            dots(cv, [(x, y)], "voidrim", 0)


def radiant(cv, f):
    for x, top in ((8, 12), (32, 34)):                              # white pillars, one of them broken
        cv.paint(rect(x, top, x + 9, 66), "bobwhite")
        cv.paint(rect(x - 2, top, x + 11, top + 4), "halo")
        for dx in (3, 6):
            stroke(cv, [(x + dx, top + 6), (x + dx, 63)], "bobwhite", 2)
    cv.paint(ell(6, 0, 20, 9) & ~ell(9, 2, 17, 7), "halo")          # a ring of light over the tall one
    basin(cv, f, "halo", "radiant")
    for i, (x, h) in enumerate(((46, 30), (62, 42), (80, 26), (96, 34))):
        o = (f + i) % 3 * 3
        for y in range(58 - h + o, 58, 6):
            stroke(cv, [(x + i % 2, y), (x + i % 2, y + 2)], "radiant", 1)
    for i, (x, y) in enumerate(((28, 8), (52, 22), (84, 34), (102, 14), (4, 46))):
        if (f + i) % 3 != 1:
            star(cv, x, y, "radiant", 0 if i % 2 else 1)


def ice(cv, f):                                     # ice fishing: a hole cut in a frozen lake
    for x, base, h in ((14, 60, 44), (30, 56, 30)):                                 # firs under snow
        cv.paint(rect(x - 2, base - 8, x + 2, base), "mud")
        for k, w in enumerate((13, 10, 7)):
            top = base - h + (2 - k) * h // 5 + 2
            y = top + h // 3 + 2
            w = w * h // 44
            cv.paint(poly((x, top), (x + w, y), (x - w, y)), "bog")
            cv.paint(poly((x, top), (x + w // 2 + 1, top + (y - top) // 2), (x, top + (y - top) // 2 - 2), (x - w // 2 - 1, top + (y - top) // 2)), "snow", outline=False)
    cv.paint(ell(1, 54, 110, 79) | ell(8, 52, 60, 70), "snow")                      # the frozen lake
    cv.px[ell(10, 58, 102, 76)] = col("ice", 0)
    for path in ([(16, 68), (30, 66), (36, 70)], [(90, 62), (98, 66)], [(30, 74), (44, 72)]):
        stroke(cv, path, "ice", 1)                                                  # cracks
    hole = ell(52, 62, 84, 74)                                                      # the hole, where her float is
    cv.paint(ell(49, 60, 87, 76), "ice")
    cv.paint(hole, "abyss", shade=False)
    cv.px[ell(56, 65, 80, 72)] = col("abyss", 2)
    stroke(cv, [(60 + f, 70), (70 + f, 70)], "abyss", 0)
    cv.paint(poly((40, 72), (42, 66), (48, 65), (50, 71), (45, 74)), "ice")         # the block she cut out
    stroke(cv, [(42, 67), (47, 66)], "snow", 0)
    cv.paint(line([(24, 70), (20, 52)], 2), "mud")                                  # the ice auger, stood in the snow
    cv.paint(line([(16, 52), (25, 51)], 2), "tin")
    for y in (58, 62, 66):
        stroke(cv, [(19, y), (26, y - 2)], "tin", 1, 2)
    pebbles(cv, "snow", ((8, 66, 7), (102, 64, 7), (96, 75, 6), (14, 76, 6)))
    for i, (x, y) in enumerate(((44, 8), (62, 30), (6, 20), (82, 14), (98, 40), (52, 46), (34, 4), (74, 48))):
        y2 = y + (f * 4 + i) % 12
        dots(cv, [(x, y2)], "snow", 0)
        if i % 2:
            dots(cv, [(x - 1, y2), (x + 1, y2), (x, y2 - 1), (x, y2 + 1)], "snow", 0)


PONDS = {p.__name__: p for p in (river, lake, ocean, swamp, oasis, cave, deepwater, quicksand, crystal, lava, slime, void, radiant, ice, tar, jungle)}


def draw(water, frame):
    """The pond of a water as pixels, 80 rows of 112."""
    with big_canvas():
        cv = lp.Canvas()
        PONDS[water](cv, frame)
        return cv.px.copy()


def sheet(path):
    per_row, scale = 3, 3
    cells = []
    for name in PONDS:
        scene = fish.scene(0, False, pond_px=draw(name, 0))
        cells.append((name, lf.big(np.ascontiguousarray(scene), scale)))
    ch, cw = cells[0][1].shape[0] + 30, cells[0][1].shape[1] + 20
    rows = (len(cells) + per_row - 1) // per_row
    img = np.zeros((rows * ch, per_row * cw, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    for i, (_, pic) in enumerate(cells):
        lf.over(img, pic, i % per_row * cw + 10, i // per_row * ch + 24)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for i, (name, _) in enumerate(cells):
        d.text((i % per_row * cw + 14, i // per_row * ch + 8), name.upper(), fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(os.path.join(sys.argv[1], "ponds_sheet.png"))
    print("wrote", os.path.join(sys.argv[1], "ponds_sheet.png"))
