"""More for the fishing ponds: fantastical and prehistoric fish, the shy shark, the acorn and the tar pit's fillet.
Painters only; lily_waters.py puts them in the game's lists and writes the pictures.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lily_fishing import col, dots, eye
from lily_pixels import MAT, ell, line, poly, rect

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
    "tarmeat": ("b08890", "745058", "4c343c", "1c1014"),
})


def shy_shark(cv):                                # 32 x 17: a small round shark, big worried eye, a tiny frown, one fin over its mouth
    cv.paint(poly((24, 9), (29, 1), (28, 8), (31, 14), (26, 11)), "sharkskin")
    cv.paint(poly((12, 5), (17, 0), (18, 6)), "sharkskin")
    body = poly((0, 9), (3, 5), (9, 3), (17, 4), (24, 7), (26, 10), (19, 13), (9, 14), (3, 13))
    cv.paint(body, "sharkskin")
    cv.paint(body & poly((1, 11), (12, 11), (24, 10), (20, 16), (2, 16)), "bobwhite", outline=False, shade=False)
    for x in (12, 14):
        cv.px[line([(x, 7), (x, 9)])] = col("sharkskin", 3)         # gills
    cv.paint(ell(4, 5, 9, 10), "bobwhite")
    cv.px[7:10, 6:8] = (20, 16, 24, 255)
    dots(cv, [(6, 7)], "bobwhite", 0)
    cv.px[line([(4, 4), (8, 3)])] = col("sharkskin", 3)             # a worried brow
    cv.px[line([(2, 12), (3, 11), (5, 11), (6, 12)])] = col("sharkskin", 3)
    cv.paint(poly((11, 11), (17, 11), (14, 16)), "sharkskin")


def lungfish(cv):                                 # 28 x 11: a long soft fish with thread fins and a sleepy mouth
    cv.paint(poly((12, 3), (18, 1), (23, 3), (27, 6), (22, 8), (17, 10), (12, 8)), "lung")
    cv.paint(ell(0, 2, 20, 8), "lung")
    for path in ([(7, 8), (9, 10), (12, 10)], [(16, 8), (18, 10), (21, 10)]):
        cv.px[line(path)] = col("lung", 3)
    cv.px[line([(0, 6), (3, 6), (5, 5)])] = col("lung", 3)
    for x, y in ((8, 4), (11, 3), (13, 5), (16, 4), (19, 5), (22, 4), (10, 6), (17, 6)):
        dots(cv, [(x, y)], "lung", 2)
    eye(cv, 4, 4)


def nautiloid(cv):                                # 32 x 13: a long straight striped shell, a squid looking out of the front
    for path in ([(6, 7), (2, 5), (0, 6)], [(6, 8), (2, 9), (0, 8)], [(6, 9), (3, 11), (1, 12)], [(6, 5), (3, 3), (1, 2)]):
        cv.paint(line(path, 2), "nauti")
    cone = poly((10, 1), (31, 6), (31, 7), (10, 12))
    cv.paint(cone, "shell_")
    for x in (13, 18, 23, 27):
        cv.paint(cone & rect(x, 2, x + 1, 11), "shellband", outline=False)
    cv.paint(ell(4, 3, 11, 11), "nauti")
    eye(cv, 7, 6)


def dunkle(cv):                                   # 36 x 19: an armoured head like a helmet, jaws that are two blades, a soft tail
    cv.paint(poly((26, 9), (35, 2), (32, 9), (34, 16), (26, 12)), "plate")
    cv.paint(poly((18, 5), (22, 1), (26, 7)), "plate")
    cv.paint(ell(12, 4, 29, 15), "plate")
    head = poly((1, 8), (3, 4), (8, 1), (14, 1), (19, 4), (19, 14), (14, 17), (6, 17), (3, 15), (7, 12), (4, 11))
    cv.paint(head, "armour")
    cv.px[line([(10, 2), (12, 7), (11, 16)])] = col("armour", 3)    # the seams between its plates
    cv.px[line([(12, 7), (18, 8)])] = col("armour", 3)
    cv.paint(poly((1, 8), (6, 9), (3, 12)), "bobwhite")             # the blades
    cv.paint(poly((3, 15), (7, 14), (6, 11)), "bobwhite")
    cv.paint(poly((16, 13), (22, 13), (20, 18)), "plate")
    cv.paint(ell(5, 3, 9, 7), "lemon")
    cv.px[5, 7] = (20, 16, 24, 255)


def plesiosaur(cv):                               # 34 x 22: a baby with a long curved neck, four paddles, a smile
    cv.paint(poly((25, 14), (33, 11), (28, 18)), "plesio")
    cv.paint(poly((21, 17), (27, 21), (25, 15)), "plesio")
    cv.paint(ell(11, 9, 28, 19), "plesio")
    cv.paint(line([(14, 14), (9, 11), (8, 6), (7, 4)], 4), "plesio")
    cv.paint(ell(0, 1, 9, 7), "plesio")
    # neck, head and body are one animal: no line between them
    for x, y in ((8, 6), (9, 7), (8, 7), (12, 12), (12, 13), (13, 14), (11, 12), (13, 13), (7, 6), (12, 11)):
        dots(cv, [(x, y)], "plesio", 1)
    cv.paint(poly((14, 16), (10, 21), (18, 18)), "plesio")
    cv.px[line([(15, 17), (24, 17)])] = col("belly", 1)
    for x, y in ((17, 11), (20, 10), (23, 12), (19, 13)):
        dots(cv, [(x, y)], "plesio", 2)
    cv.px[line([(1, 5), (3, 6), (5, 5)])] = col("plesio", 3)
    eye(cv, 4, 3)


def coelacanth(cv):                               # 30 x 16: a heavy blue fish, white flecks, fins on stalks, a three-lobed tail
    cv.paint(poly((21, 5), (27, 1), (27, 5), (29, 7), (27, 10), (27, 14), (21, 10)), "coela")
    cv.paint(poly((9, 4), (12, 0), (14, 4)), "coela")
    cv.paint(line([(17, 4), (20, 1)], 2) | line([(16, 11), (19, 14)], 2), "coela")
    cv.paint(line([(9, 11), (11, 14)], 3), "coela")
    cv.paint(poly((0, 8), (3, 4), (9, 3), (18, 4), (23, 6), (23, 9), (17, 12), (8, 13), (3, 12)), "coela")
    for x, y in ((10, 6), (13, 5), (15, 8), (12, 9), (18, 6), (20, 8), (9, 10), (16, 10), (25, 7), (26, 4), (26, 11)):
        dots(cv, [(x, y)], "bobwhite", 1)
    cv.px[line([(0, 9), (4, 9)])] = col("coela", 3)
    cv.px[line([(7, 5), (8, 8), (7, 11)])] = col("coela", 3)
    eye(cv, 4, 6)


def spirit_koi(cv):                               # 26 x 24: two koi circling, one white with a dark spot, one dark with a white one
    cv.paint(poly((21, 7), (25, 12), (22, 13), (18, 10)), "koi")
    cv.paint(ell(4, 1, 21, 9) & ~ell(7, 7, 18, 16) | ell(2, 2, 9, 9), "koi")
    cv.paint(poly((4, 16), (0, 11), (3, 10), (7, 13)), "ink_")
    cv.paint(ell(4, 14, 21, 22) & ~ell(7, 7, 18, 16) | ell(16, 14, 23, 21), "ink_")
    dots(cv, [(5, 3), (6, 3), (5, 4)], "ink_", 1)
    dots(cv, [(20, 20), (19, 20), (20, 19)], "koi", 0)
    dots(cv, [(4, 6), (3, 7)], "ink_", 3)
    dots(cv, [(21, 17), (22, 16)], "koi", 0)
    dots(cv, [(13, 11), (12, 11), (13, 12), (12, 12)], "glowdot", 1)
    dots(cv, [(12, 10), (14, 12), (13, 13), (11, 11)], "glowdot", 2)


def lantern_ray(cv):                              # 32 x 20: wide wings with rows of lights, a whip of a tail
    cv.paint(line([(20, 10), (26, 12), (31, 10)], 2), "glowray")
    cv.paint(poly((1, 10), (8, 7), (12, 0), (18, 5), (22, 10), (18, 14), (13, 19), (8, 13)), "glowray")
    for x, y in ((12, 3), (14, 5), (16, 7), (13, 16), (15, 14), (17, 12), (10, 8), (10, 12), (19, 10), (26, 12), (30, 10), (13, 10)):
        dots(cv, [(x, y)], "glowdot", 0)
    for x, y in ((11, 5), (13, 7), (12, 14), (14, 12), (22, 10), (24, 11)):
        dots(cv, [(x, y)], "glowdot", 2)
    cv.px[line([(1, 11), (4, 12)])] = col("glowray", 3)
    eye(cv, 6, 9)


def mossback(cv):                                 # 28 x 22: a fat fish with a garden on its back: grass, a mushroom, a small tree
    cv.paint(poly((20, 14), (27, 9), (25, 14), (27, 20)), "mossfish")
    cv.paint(ell(1, 8, 22, 20), "mossfish")
    cv.paint(poly((5, 9), (9, 6), (18, 7), (21, 11), (17, 10), (15, 12), (12, 10), (9, 12), (7, 10)), "mossgreen")
    cv.paint(line([(15, 9), (15, 5)], 2), "mossfish", shade=False)
    cv.paint(ell(11, 0, 19, 4), "mossgreen")
    cv.px[5:7, 8] = col("bobwhite", 0)
    cv.px[4, 7:10] = col("bobred", 1)
    cv.px[3, 8] = col("bobred", 0)
    dots(cv, [(18, 9)], "lemon", 0)
    cv.px[line([(2, 16), (5, 17), (7, 16)])] = col("mossfish", 3)
    cv.paint(poly((11, 15), (16, 15), (15, 19)), "mossfish")
    eye(cv, 5, 13)


def clockwork_fish(cv):                           # 28 x 18: brass plates and rivets, a cog in its side, a key on its back
    cv.paint(poly((20, 9), (27, 4), (25, 10), (27, 16), (20, 12)), "copperfin")
    for y in (7, 10, 13):
        cv.px[line([(22, 10), (26, y)])] = col("copperfin", 3)
    cv.paint(rect(11, 2, 12, 5), "tin")
    cv.paint(ell(6, 0, 11, 4), "tin")
    cv.paint(ell(12, 0, 17, 4), "tin")
    cv.px[2, 8:10] = 0
    cv.px[2, 14:16] = 0
    cv.paint(ell(1, 4, 21, 16), "brassfish")
    cv.px[line([(8, 5), (7, 10), (8, 15)])] = col("brassfish", 3)
    cv.paint(ell(11, 7, 17, 13), "copperfin")
    cv.px[9:12, 13:16] = col("brassfish", 3)
    cv.px[10, 14] = col("brassfish", 0)
    for x, y in ((10, 6), (10, 14), (18, 7), (18, 13), (9, 10)):
        dots(cv, [(x, y)], "brassfish", 0)
    cv.px[line([(1, 12), (5, 12)])] = col("brassfish", 3)
    cv.paint(ell(2, 6, 7, 10), "bobwhite")
    cv.px[8, 4] = (20, 16, 24, 255)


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


FISH = {"shy shark": (shy_shark, (32, 17)), "lungfish": (lungfish, (28, 11)), "nautiloid": (nautiloid, (32, 14)), "dunkleosteus": (dunkle, (36, 19)),
        "plesiosaur": (plesiosaur, (34, 22)), "coelacanth": (coelacanth, (30, 16)), "spirit koi": (spirit_koi, (26, 24)),
        "lantern ray": (lantern_ray, (32, 20)), "mossback": (mossback, (28, 22)), "clockwork fish": (clockwork_fish, (28, 18))}
