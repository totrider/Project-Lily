"""More for the fishing ponds: fantastical and prehistoric fish, the shy shark, the acorn and the tar pit's fillet.
Painters only; lily_waters.py puts them in the game's lists and writes the pictures.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lily_fishing import col, dots, eye
from lily_pixels import MAT, ell, line, poly, rect
from lily_round import form

MAT.update({
    "sharkskin": ("b4c8dc", "7c94b0", "546a88", "243044"),
    "lung": ("b0a888", "7c7458", "544e3a", "26221a"),
    "shell_": ("ffe4b8", "e0a868", "a86c38", "50300f"),
    "shellband": ("e89868", "b85c30", "843c1c", "50300f"),
    "nauti": ("ffc4b0", "e08870", "a85848", "50201c"),
    "plate": ("b8b0a0", "887c6c", "5c5248", "28221e"),
    "armour": ("8c9ca4", "5c6c78", "3e4a56", "1a2028"),
    "plesio": ("a4dcc0", "5cac90", "3a7c68", "143830"),
    "coela": ("7c98d8", "44609c", "2e4270", "121c38"),
    "ink_": ("7c7c98", "44445c", "2c2c40", "101018"),
    "glowray": ("88f0ff", "2c9ccc", "1c5c94", "0a2448"),
    "glowdot": ("f4ffff", "a0fff0", "58e0d8", "1c6c80"),
    "mossfish": ("b4a078", "80704c", "584c32", "28200f"),
    "mossgreen": ("c0ec70", "78b840", "4c8428", "1c3c10"),
    "brassfish": ("ffeca0", "dcac44", "a07424", "4c300c"),
    "copperfin": ("ffb890", "d07848", "944c28", "44200c"),
    "acorn": ("f0b468", "c07c34", "8c5420", "40240c"),
    "acorncap": ("b48c60", "80603c", "583e24", "2c1c0c"),
    "pitchtar": ("7c7490", "38323f", "241f2a", "0a080e"),
    "tarfin": ("a48cc8", "6c5890", "483a68", "0a080e"),
    "tarfar": ("4a4454", "28222e", "1a161e", "0a080e"),
    "wingember": ("c85828", "8c3420", "5c2020", "1c0a10"),
    "emberglow": ("fff0a0", "ff9c30", "d8541c", "5c1c08"),
    "slick1": ("90f0e0", "38b0b8", "24748c", "0c2c40"),
    "slick2": ("f0a8f8", "b058d0", "743498", "2c1040"),
    "slick3": ("ffe490", "e0a040", "a86828", "402008"),
    "tarmeat": ("b08890", "745058", "4c343c", "1c1014"),
})


# ---- things of tar ------------------------------------------------------------------------------------------------------------

def tar_tadpole(cv):                              # 28 x 16: a fat drop of tar that has grown two round eyes and a ribbon of a tail
    form(cv, [(12, 7, 3), (17, 9, 3), (21, 7, 3), (24.5, 4.5, 1.8), (26, 3.5, 0.5)], "tarfin", hi=0.2)
    form(cv, [[(8, 7.6, 6.6), (14, 8, 3.8), (18, 8.6, 1.8), (22, 6.4, 0.8)], [(10, 12, 1.8), (11, 14.6, 0.5)]], "pitchtar", hi=0.78)
    for x in (4, 10):
        form(cv, [(x, 7, 2.5)], "emberglow", edge="pitchtar", hi=0.45, lo=-0.62)
        cv.px[6:9, x - 1:x + 1] = (20, 16, 24, 255)
        cv.px[6, x - 1] = (255, 255, 255, 255)
    dots(cv, [(5, 11), (6, 12), (7, 12), (8, 11)], "tarfin", 0)      # pleased with itself


def pitch_drake(cv):                              # 42 x 28: a fish of tar with a dragon's head, wings for fins and a tail that burns
    form(cv, [[(32, 13, 1.6), (36, 8, 2.4), (40, 3, 0.5)], [(32, 13, 1.6), (36, 18, 2.4), (39, 24, 0.5)], [(32, 13, 1.8), (36, 13, 1.4), (39, 13, 0.4)]],
         "emberglow", hi=0.25, lo=-0.45)                                                                  # the tail fin, alight
    # its back fin: a bat's wing laid back
    cv.paint(poly((12, 9), (14, 2), (17, 5), (21, 1), (23, 5), (29, 3), (28, 10)), "wingember")
    for a, b in (((13, 9), (14, 2)), ((18, 9), (21, 1)), ((24, 10), (29, 3))):
        cv.px[line([a, b])] = col("pitchtar", 0)
    cv.paint(poly((23, 17), (28, 22), (29, 17)), "wingember")                                             # a small one under the tail
    form(cv, [(9, 12, 4.6), (15, 13, 5.6), (22, 13.4, 5), (28, 13.2, 2.8), (33, 13, 1.4)], "pitchtar", hi=0.62)
    for x, y in ((18, 11), (22, 11), (26, 12), (20, 14), (24, 14), (18, 17), (22, 16)):                   # it glows between the scales
        dots(cv, [(x, y), (x + 1, y + 1), (x, y + 2)], "emberglow", 1)
    dots(cv, [(18, 12), (22, 12), (20, 15)], "emberglow", 0)
    cv.paint(poly((13, 16), (11, 25), (15, 22), (18, 26), (20, 21), (23, 21), (17, 15)), "wingember")     # the near fin, a wing too
    for b in ((11, 25), (18, 26), (23, 21)):
        cv.px[line([(15, 16), b])] = col("pitchtar", 0)
    form(cv, [[(10, 8, 1.4), (13, 5, 0.9), (16, 4.4, 0.3)]], "bobwhite", edge="pitchtar", hi=0.2)          # a horn, swept back
    form(cv, [(10, 11.4, 4.3), (6, 13, 2.9), (2.6, 13.4, 2)], "pitchtar", hi=0.6, seam="pitchtar")         # a dragon's head
    cv.px[line([(2, 15), (5, 15), (8, 14)])] = col("emberglow", 2)
    dots(cv, [(4, 15), (6, 15)], "bobwhite", 0)
    dots(cv, [(1, 12)], "emberglow", 1)
    form(cv, [(9, 10, 1.5)], "emberglow", hi=0.1, lo=-0.7)
    cv.px[9:12, 8] = (20, 16, 24, 255)
    for path in ([(3, 16), (4, 18), (3, 20)], [(6, 16), (7, 19)]):                                        # barbels, dripping
        cv.px[line(path)] = col("pitchtar", 1)


def jungle_fillet(cv):                            # a steak on a big leaf
    cv.paint(poly((0, 12), (4, 6), (10, 4), (15, 8), (12, 14), (5, 15)), "mossgreen")
    cv.px[line([(1, 12), (14, 8)])] = col("mossgreen", 0)
    cv.paint(poly((3, 9), (6, 4), (11, 3), (13, 6), (11, 10), (6, 12)), "raw")
    for x in (6, 9):
        cv.px[line([(x + 1, 5), (x, 7), (x + 1, 9)])] = col("raw", 0)


def acorn(cv):                                    # 16 x 16: a fat nut under a scaly cap
    cv.paint(poly((3, 6), (12, 6), (12, 10), (9, 14), (8, 15), (7, 14), (3, 10)), "acorn")
    cv.px[line([(5, 8), (5, 10)])] = col("acorn", 0)
    cv.paint(line([(8, 3), (9, 1)], 2), "acorncap")
    cv.paint(ell(1, 2, 14, 8) & rect(0, 0, 15, 6), "acorncap")
    for x, y in ((4, 4), (7, 3), (10, 4), (6, 5), (9, 5), (12, 5), (3, 6)):
        dots(cv, [(x, y)], "acorncap", 0)


def tar_fillet(cv):                               # a dark slab with a bone in it, a string of tar hanging off
    cv.paint(poly((1, 8), (4, 4), (10, 3), (15, 6), (14, 10), (9, 12), (3, 12)), "tarmeat")
    for x in (5, 9):
        cv.px[line([(x + 1, 5), (x, 8), (x + 1, 10)])] = col("tarmeat", 0)
    cv.paint(line([(11, 6), (14, 3)], 2), "bobwhite")               # a bit of bone sticks out
    cv.paint(ell(13, 0, 15, 2) | ell(14, 2, 15, 4), "bobwhite")
    cv.px[line([(3, 12), (3, 15)])] = col("tarmeat", 3)
    cv.px[line([(8, 12), (8, 13)])] = col("tarmeat", 3)


FISH = {"tar tadpole": (tar_tadpole, (28, 16)), "pitch drake": (pitch_drake, (42, 28))}
