"""Four key swords drawn again after the user's own pictures (2026-12-31): the plain one, the dawn, the black and the last one. A review drawing
only: lily_finds still has the old ones. Tip left, teeth up, as the pictures lie when they are turned level. The three richer ones are measured on
the enlarged pictures: at() turns a point there into game pixels.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import E, L, P, R

lf.M.update({                                                                           # light, base, shade, line
    "ksteel": ("eef2f8", "b2bac8", "767f92", "272c3a"),
    "kgold": ("fff0a0", "f4b92c", "b87416", "4a2a08"),
    "kblue": ("7ca8ff", "2c62e0", "173a96", "0c1c4c"),
    "kgrip": ("6a6c7c", "34353f", "1e1f27", "08090d"),
    "dred": ("c42c36", "961622", "641018", "24060e"),
    "dnavy": ("7480b4", "3c4474", "262b50", "0e1024"),
    "dfeather": ("dcecf4", "8fb0c4", "57788e", "1c2c3c"),
    "dviolet": ("8f7ae0", "5440ac", "34276e", "120e2c"),
    "dsky": ("b0d0f0", "6c94cc", "42609a", "141c3c"),
    "dbone": ("fbf4e4", "dccdb2", "a48e70", "3c3024"),
    "dcord": ("ff7a54", "d83a24", "8c1c18", "2a0a10"),
    "deye": ("d8ffff", "38c4f0", "1478b0", "0a1c34"),
    "bblack": ("8c8ca2", "42414f", "292831", "0b0a10"),
    "bsteel2": ("d4dae6", "8a92a6", "565d70", "17181f"),
    "bviolet": ("b49cff", "6a48dc", "3c2690", "140c30"),
    "bgold": ("fff2cc", "d8bc84", "967a48", "2c2212"),
    "ublade": ("f4ffff", "b4e8ee", "78b4c8", "24485c"),
    "ulace": ("fffcc0", "fbdc58", "d09c2c", "a06c1c"),
    "ugold": ("fff09c", "f8c034", "c07c18", "4c2808"),
    "uorange": ("ffd070", "f09824", "b45c14", "481f08"),
    "usea": ("d0fff0", "54e8c0", "22a08c", "0c4444"),
    "unavy": ("6c88d8", "2c4494", "1a2a62", "0a1030"),
})


def lit(a, pts, mat, top=0, low=2):
    """A facet with a lit upper edge and a shaded lower one."""
    m = a.mask("poly", pts)
    a.fill(m, mat, 1)
    ys, xs = np.nonzero(m)
    for x in np.unique(xs):
        col = ys[xs == x]
        if top is not None:
            a.tone[col.min(), x] = top
        if low is not None and len(col) > 2:
            a.tone[col.max(), x] = low


def at(scale, tilt, top, lift):
    """Points on an enlarged picture -> game pixels."""
    return lambda *pts: [(x * scale, (y - top) * scale + x * tilt + lift) for x, y in pts]


TEETH = ("###.............###",                                                         # a crown is cut out of the plate: two knobbed points between two posts
         "###.............###",
         "###..##.....##..###",
         "###.####...####.###",
         "###..##.....##..###",
         "###...#.....#...###",
         "###..###...###..###",
         "#####.###.###.#####",
         "###################",
         "###################",
         "###################")


def stamp(px, x0, y0, rows, tones):
    """Pixels placed by hand over a finished drawing; '.' is left as it is, ' ' is open: one sees through it."""
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == " ":
                px[y0 + y, x0 + x] = 0
            elif ch != ".":
                mat, tone = tones[ch]
                v = lf.M[mat][tone]
                px[y0 + y, x0 + x] = [int(v[i:i + 2], 16) for i in (0, 2, 4)] + [255]


# the black one's crown: two posts that spread at the foot, a spike, two bars with a small winged jewel between them, bat's wings on the stem
CROWN = ("............#............",
         "...........#L#...........",
         "..#........#L#........#..",
         ".#L#......#bLb#......#L#.",
         ".#bL#######bLb#######Lb#.",
         "..#LLLLLLLLbLbLLLLLLLL#..",
         "..#bbbbbbbbbLbbbbbbbbb#..",
         "..#Lb##### bLb #####Lb#..",
         "..#Lb#  #b#bLb#b#  #Lb#..",
         "..#Lb#   #bbLbb#   #Lb#..",
         "..#Lb#    #bLb#    #Lb#..",
         ".#Lb######bbLbb######Lb#.",
         ".#Lb#LLbbbbbLbbbbbLL#Lb#.",
         ".#Lb#b##bb#bLb#bb##b#Lb#.",
         "#Lb#  #   #bLb#   #  #Lb#",
         "#b#       #bLb#       #b#",
         "##       ##bLb##       ##",
         "        #bbbLbbb#        ",
         "       #bbbbLbbbb#       ")

# the last one's crown, and the open heart it sits on
HEART = ("........#........",
         ".......#L#.......",
         ".#.....#L#.....#.",
         "#L#...#LGg#...#L#",
         "#LG#..#LGg#..#Gg#",
         "#LGG##LGGGg##GGg#",
         ".#LGGGLGGGgGGGg#.",
         ".#LGGGLGGGgGGGg#.",
         "..#ooooGGGoooo#..",
         "..#oO##OoO##Ox#..",
         "..#oO  #O#  Ox#..",
         "..#oO   #   Ox#..",
         "...#oO     Ox#...",
         "...#oO#   #Ox#...",
         "....#oO# #Ox#....",
         ".....#oO#Ox#.....",
         "......#oOx#......",
         ".......#O#.......",
         ".......#O#.......",
         "......#oOx#......")


def plain(a):
    """The classic one: a round steel shaft, the crown cut out of its teeth, a blue collar, a square golden guard round a black grip."""
    c = 16
    for row, line in enumerate(TEETH):
        for k, ch in enumerate(line):
            if ch == "#":
                post = k < 3 or k > 15
                a.put(1 + k, c - 13 + row, "ksteel", 0 if k in (0, 16) and row < 8 or row == 0 or (row == 2 and not post) else 2 if k == 18 or (k == 2 and row < 7) else 1)
    for x in range(1, 63):                                                             # the shaft, round: a bright line above its middle
        for y, t in zip(range(-2, 3), (1, 0, 1, 1, 2)):
            a.put(x, c + y, "ksteel", t if x > 1 or abs(y) < 2 else 1)
    for x in (59, 60):
        for y in range(-2, 3):
            a.put(x, c + y, "ksteel", 2 if x == 59 else 0)
    for x in range(62, 66):
        for y, t in zip(range(-2, 3), (0, 1, 1, 1, 2)):
            a.put(x, c + y, "kblue", t)
    out = [(65, -3), (66, -6), (69, -11), (72, -12), (84, -13), (85, -14), (89, -14), (90, -10), (92, -3)]
    P(a, [(x, c + y) for x, y in out] + [(x, c - y) for x, y in reversed(out)], "kgold", 1)
    for s in (-1, 1):
        a.mat[a.mask("poly", [(70, c + s * 9), (83, c + s * 10), (83, c + s * 3), (70, c + s * 3)])] = ""
        t = 0 if s < 0 else 2
        L(a, [(66, c + s * 6), (69, c + s * 11), (72, c + s * 12), (84, c + s * 13), (85, c + s * 14), (89, c + s * 14)], "kgold", t)
        L(a, [(71, c + s * 10), (83, c + s * 11)], "kgold", 2 if s < 0 else 1)
        a.put(87, c + s * 12, "kgold", 3), a.put(87, c + s * 11, "kgold", 0 if s > 0 else 2)      # the rivets
        for x in range(85, 92):                                                        # the bands where the grip runs in
            a.put(x, c + s * 4, "kgold", 2), a.put(x, c + s * 3, "kgold", 0 if s < 0 else 1)
    L(a, [(65, c - 3), (65, c + 3)], "kgold", 0), L(a, [(85, c - 10), (85, c - 5)], "kgold", 0), L(a, [(85, c + 5), (85, c + 10)], "kgold", 0)
    L(a, [(90, c - 10), (91, c - 5)], "kgold", 2), L(a, [(91, c + 5), (90, c + 10)], "kgold", 2)
    for x in range(69, 85):
        for y, t in zip(range(-2, 3), (0, 1, 1, 2, 2)):
            a.put(x, c + y, "kgrip", t)


def dawn(a):
    """The one toward the dawn: a bat's wing for a blade, red skin between dark blue fingers, a pale bird's wing near its point, a blue eye at the
    hub; round the red-corded grip a bat's wing above and a bird's wing below, met by a steel cross."""
    T = at(0.0563, 0.00295, 0, 0.6)
    lit(a, T((80, 455), (340, 430), (375, 400), (480, 408), (810, 390), (850, 360), (1190, 315), (1240, 275), (1320, 440), (1300, 480), (700, 510), (160, 500)), "dred", 0, None)
    for p, q in (((150, 465), (260, 500)), ((400, 425), (520, 495)), ((590, 415), (700, 490)), ((900, 390), (1000, 440)), ((1040, 365), (1180, 460)), ((1170, 345), (1280, 460))):
        L(a, T(p, q), "dred", 2)                                                        # the folds of the skin
    lit(a, T((0, 440), (120, 480), (300, 500), (700, 485), (1200, 455), (1340, 440), (1360, 510), (1290, 530), (900, 535), (430, 545), (180, 520)), "dnavy")
    L(a, T((330, 400), (480, 440), (800, 495)), "dfeather", 2)                          # the bird wing's own bone runs down into the blade
    lit(a, T((1228, 175), (1270, 265), (1345, 360), (1330, 450), (1290, 430), (1240, 290)), "dnavy", 1)      # the upright finger
    L(a, T((1228, 175), (1245, 290), (1300, 430)), "dnavy", 0)
    lit(a, T((740, 300), (860, 360), (1060, 455), (1290, 505), (1390, 480), (1395, 550), (1510, 620), (1370, 612), (1190, 580), (1250, 545), (1000, 470), (850, 390)), "dnavy")      # and the long one across
    lit(a, T((1290, 440), (1358, 360), (1390, 400), (1450, 390), (1545, 380), (1540, 455), (1465, 495), (1400, 465), (1340, 505)), "dnavy")
    # the bird's wing: a body of short feathers, five long ones fanned out of it
    P(a, T((208, 400), (225, 335), (360, 195), (480, 130), (520, 240), (470, 290), (480, 415), (330, 390)), "dfeather", 1)
    for tip, root in (((592, 268), (440, 300)), ((648, 190), (420, 258)), ((640, 82), (395, 215)), ((598, -8), (365, 185))):
        (x0, y0), (x1, y1) = T(root, tip)
        way = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 1.6 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 24)]
        L(a, [(x, y + 2) for x, y in way[:-7]], "dfeather", 2)                          # a feather: a lit edge, its face, the shadow on the next one
        L(a, [(x, y + 1) for x, y in way[:-3]], "dfeather", 1), L(a, way, "dfeather", 0)
    for p, q in (((235, 370), (365, 235)), ((255, 375), (415, 285)), ((290, 380), (430, 340))):
        L(a, T(p, q), "dfeather", 0), L(a, [(x, y + 1) for x, y in T(p, q)], "dfeather", 2)
    L(a, T((208, 400), (225, 335), (360, 195)), "dfeather", 0), L(a, T((475, 300), (478, 410)), "dfeather", 2)
    # the guard: the bat's wing above, violet running into sky blue
    m = a.mask("poly", T((1340, 285), (1420, 230), (1445, 185), (1520, 148), (1650, 162), (1745, 230), (1840, 325), (1800, 335), (1700, 250), (1640, 235), (1650, 262), (1555, 240), (1535, 262), (1570, 300), (1518, 285), (1505, 340), (1450, 345), (1448, 270)))
    a.fill(m, "dviolet", 1)
    a.fill(m & (np.arange(a.w)[None, :] > T((1610, 0))[0][0]), "dsky", 1)
    L(a, T((1340, 285), (1420, 230), (1445, 185), (1520, 148), (1650, 162)), "dsky", 0), L(a, T((1650, 162), (1745, 230), (1840, 325)), "dsky", 0)
    L(a, T((1430, 240), (1500, 210), (1640, 235)), "dviolet", 2), L(a, T((1440, 250), (1490, 250), (1565, 298)), "dviolet", 0)
    # and the bird's wing below
    lit(a, T((1520, 420), (1600, 470), (1700, 505), (1770, 455), (1800, 370), (1850, 370), (1890, 440), (1850, 525), (1750, 582), (1640, 588), (1540, 620), (1560, 575), (1462, 545), (1540, 525), (1475, 485), (1560, 490)), "dbone")
    for p, q in (((1550, 555), (1720, 545)), ((1560, 510), (1690, 530)), ((1770, 490), (1850, 500)), ((1790, 440), (1870, 450)), ((1800, 405), (1860, 405))):
        L(a, T(p, q), "dbone", 2)
    c = 26
    for x in range(86, 104):                                                           # the grip: red cord crossed over blue
        for y, t in zip((-1, 0, 1), (0, 1, 2)):
            a.put(x, c + y, "dnavy" if (x + y) % 4 == 0 else "dcord", 1 if (x + y) % 4 == 0 else t)
    for x, y, t in ((103, 0, 1), (104, -1, 0), (104, 0, 0), (104, 1, 1), (105, -3, 0), (105, -2, 0), (105, -1, 1), (105, 0, 1), (105, 1, 2), (105, 2, 1), (105, 3, 2), (106, -1, 1), (106, 0, 1), (106, 1, 2), (107, 0, 2)):
        a.put(x, c + y, "dbone", t)
    E(a, [81, c - 3, 87, c + 3], "dnavy", 1), L(a, [(82, c - 2), (84, c - 3), (86, c - 2)], "dnavy", 0)
    E(a, [82, c - 2, 86, c + 2], "deye", 1), a.put(83, c - 1, "deye", 0), a.put(84, c - 1, "deye", 0)
    L(a, [(83, c), (85, c)], "deye", 3)


def black(a):
    """The black one: a broad black blade with a chain laid along it, a steel spearpoint, a gothic crown of teeth that one sees through, a violet
    stone in pale gold, and two bat's wings round a ringed steel grip."""
    c = 24
    # the blade
    lit(a, [(18, c - 2), (26, c - 5), (29, c - 3), (38, c - 4), (60, c - 4), (68, c - 6), (72, c - 4), (72, c + 4), (68, c + 6), (60, c + 4), (38, c + 4), (29, c + 3), (26, c + 5), (18, c + 3), (7, c + 2), (7, c - 2)], "bblack")
    for x in range(27, 64):                                                            # the chain in its slot
        a.put(x, c - 1, "bblack", 3), a.put(x, c, "bblack", 3), a.put(x, c + 1, "bblack", 3)
        k = (x - 27) % 6
        if k < 4:
            for y in (-1, 1):
                if k in (1, 2):
                    a.put(x, c + y, "bsteel2", 0 if y < 0 else 2)
            if k in (0, 3):
                a.put(x, c, "bsteel2", 1)
        else:
            a.put(x, c, "bsteel2", 2)
    R(a, [64, c - 3, 67, c + 3], "bsteel2", 1), L(a, [(64, c - 3), (67, c - 3)], "bsteel2", 0), L(a, [(64, c + 3), (67, c + 3)], "bsteel2", 2)
    a.put(65, c - 2, "bblack", 3), a.put(65, c + 2, "bblack", 3)
    # the point: a steel spear with curls behind it and a ridge down to the chain
    L(a, [(7, c), (26, c)], "bsteel2", 1), L(a, [(9, c - 1), (24, c - 1)], "bsteel2", 0), L(a, [(9, c + 1), (24, c + 1)], "bsteel2", 2)
    P(a, [(1, c), (6, c - 3), (8, c), (6, c + 3)], "bsteel2", 1), L(a, [(1, c), (6, c - 3)], "bsteel2", 0), L(a, [(2, c + 1), (6, c + 3)], "bsteel2", 2)
    for s in (-1, 1):
        L(a, [(8, c + s * 2), (9, c + s * 4), (12, c + s * 4)], "bsteel2", 0 if s < 0 else 1), a.put(8, c + s * 5, "bsteel2", 1), a.put(12, c + s * 3, "bsteel2", 2)
        P(a, [(17, c + s * 3), (19, c + s * 6), (21, c + s * 3)], "bblack", 1)
    # the guard: a bat's wing on either side
    for s in (-1, 1):
        t = 0 if s < 0 else 1
        G = lambda *pts: [(x, c + s * y) for x, y in pts]
        P(a, G((75, 3), (72, 6), (74, 7), (73, 11), (77, 13), (83, 14), (89, 13), (95, 9), (99, 4), (101, 2), (98, 2), (94, 7), (90, 10), (86, 11), (87, 9), (81, 9), (81, 6), (78, 6), (79, 3)), "bblack", 1)
        L(a, G((74, 11), (77, 13), (83, 14), (89, 13), (95, 9), (99, 4)), "bblack", t), L(a, G((74, 11), (81, 9)), "bblack", 0), L(a, G((72, 6), (77, 8), (81, 6)), "bblack", 0)
        L(a, G((96, 9), (100, 9)), "bblack", 1)
        P(a, G((99, 0), (100, 3), (102, 5), (102, 2), (105, 0)), "bblack", 1), a.put(102, c + s * 4, "bblack", t)
    for x in range(79, 99):                                                            # the ringed grip
        for y, t in zip((-1, 0, 1), (0, 1, 2)):
            a.put(x, c + y, "bsteel2", 3 if (x + abs(y)) % 5 == 0 else t)
    a.put(100, c, "bblack", 0), a.put(101, c, "bblack", 0)
    P(a, [(68, c), (74, c - 3), (81, c), (74, c + 3)], "bgold", 1), L(a, [(68, c), (74, c - 3), (81, c)], "bgold", 0), L(a, [(69, c + 1), (74, c + 3), (80, c + 1)], "bgold", 2)
    P(a, [(71, c), (74, c - 2), (78, c), (74, c + 2)], "bviolet", 1), L(a, [(72, c - 1), (75, c - 1)], "bviolet", 0), L(a, [(73, c + 1), (76, c + 1)], "bviolet", 2)
    a.done = a.render()
    stamp(a.done, 5, 1, CROWN, {"#": ("bblack", 3), "L": ("bblack", 0), "b": ("bblack", 1)})


def last(a):
    """The last and finest: a blade of pale crystal under a golden lace of feathers, a crown over an open heart at its point, a golden heart and
    half a sun at the hilt, wings of gold wire that turn sea green, a blue grip."""
    T = at(0.0901, 0.00504, 985, 2.4)
    c = 23
    lit(a, T((10, 1205), (60, 1168), (300, 1138), (640, 1115), (680, 1098), (705, 1135), (850, 1130), (850, 1172), (720, 1192), (700, 1245), (560, 1225), (250, 1250), (130, 1250), (45, 1228)), "ublade")
    L(a, T((40, 1200), (250, 1190), (690, 1165)), "ublade", 0)
    for x in range(8, 62, 7):                                                          # light caught inside it
        a.put(x, c + 1, "ublade", 2), a.put(x + 1, c + 1, "ublade", 2)
    # the lace, kept calm: one band laid once round the blade, and along its upper edge five feathers that curve down into it, each lying over
    # the foot of the next, longer toward the hilt
    for k, (x0, y0) in enumerate(((29, 13), (35, 11), (42, 9), (49, 8), (57, 7))):
        n = 18 - y0
        way = [(x0 + (3 + n) * t ** 1.7, y0 + n * math.sin(t * math.pi / 2) ** 0.9) for t in np.linspace(0, 1, 16)]
        way = [(x0 - 1, y0 - 1)] + way
        P(a, way + [(x - 3, y + 1) for x, y in reversed(way[7:])], "ulace", 2)
        L(a, way, "ulace", 1), L(a, way[:8], "ulace", 0)
    band = [(19, 17), (21, 23), (25, 27), (30, 26), (38, 21), (47, 19), (58, 18), (68, 18), (76, 20)]
    L(a, [(x, y + 1) for x, y in band], "ulace", 2), L(a, band, "ulace", 1), L(a, band[3:7], "ulace", 0)
    # beside the crown: two small wings
    for pts in ([(10, 1065), (30, 1115), (75, 1155)], [(8, 1120), (40, 1140), (80, 1175)], [(270, 1055), (245, 1105), (190, 1150)], [(262, 1110), (230, 1130), (190, 1172)]):
        L(a, T(*pts), "ulace", 1), a.put(*[int(round(v)) for v in T(pts[0])[0]], "ulace", 0)
    # the hilt: a golden heart lying on its side, half a sun behind it
    for s in (-1, 1):
        t = 0 if s < 0 else 1
        G = lambda *pts: [(x, c + s * y) for x, y in pts]
        P(a, G((81, 1), (80, 4), (83, 7), (86, 7), (86, 1)), "uorange", 1), L(a, G((80, 4), (83, 7), (86, 7)), "uorange", t)
        L(a, G((83, 6), (85, 2)), "uorange", 2), L(a, G((81, 4), (84, 1)), "uorange", 2)
        L(a, G((75, 0), (76, 3), (78, 3), (84, 0)), "ugold", t)
        # a wing of wire: gold where it leaves the sun, sea green at its far end
        L(a, G((82, 7), (79, 8), (82, 10), (80, 13), (83, 14), (86, 16)), "ugold", t), L(a, G((82, 10), (87, 9)), "ugold", 1), L(a, G((83, 14), (88, 12)), "ugold", 1)
        L(a, G((86, 16), (89, 15), (92, 11), (95, 9), (100, 9), (98, 6), (95, 5), (95, 3)), "usea", t)
        L(a, G((87, 9), (91, 8), (95, 5)), "usea", 1), L(a, G((88, 12), (92, 11)), "usea", 1), L(a, G((90, 14), (89, 9)), "usea", 2)
    for x in range(85, 98):
        for y, t in zip((-1, 0, 1), (0, 1, 2)):
            a.put(x, c + y, "unavy", 0 if (x + y) % 4 == 0 and y < 1 else max(t, 1))
    lf.hbar(a, 98, 102, c, 1, "ugold")
    a.put(98, c - 2, "ugold", 0), a.put(98, c + 2, "ugold", 2)
    a.done = a.render()
    stamp(a.done, 4, 0, HEART, {"#": ("ugold", 3), "L": ("ugold", 0), "G": ("ugold", 1), "g": ("ugold", 2), "o": ("uorange", 0), "O": ("uorange", 1), "x": ("uorange", 2)})


NEW = {                                                                                # id -> painter, canvas, the point her fist closes round
    "w_key_gold": (plain, (94, 33), (77, 16)),
    "w_key_dawn": (dawn, (109, 42), (95, 26)),
    "w_key_black": (black, (107, 41), (89, 24)),
    "w_key_ultima": (last, (105, 43), (91, 23)),
}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)


# where the key chain is fastened, its charm, how many links, their colour (as in lily_finds.KEYCHAINS)
CHAINS = {
    "w_key_gold": ((91, 18), lf.ch_mouse("iron"), 8, "tin"),
    "w_key_dawn": ((105, 29), lf.ch_dark_heart, 6, "tin", (11, 16), "chain"),
    "w_key_black": ((103, 26), lf.ch_crown, 6, "dgrey"),
    "w_key_ultima": ((101, 24), lf.ch_heart("gold", "plush"), 6, "gold"),
}


def low_moves():
    """Swings for a sword whose guard is so wide that it hides her face when the hands go over her head: both hands stay in front of her chest
    and the blade never stands steeper than about 66 degrees, or it hides her face itself. For lily_wield.ATTACKS; WIELD is the sword's row there."""
    from lily_wield import K, SLAM_AT
    return {
        "front_chop": [
            K(3, -18, 12, 66, 0.18, "out", name="lifts it"),
            K(4, -20, 8, 34, 0.06, "in", name="cut", arc=True),
            K(4, -17, 14, "through", 0.05, hit=True, name="through", arc=True),
            K(4, -15, 16, "follow", 0.14, "out", name="held", arc=True),
        ],
        "front_rise": [
            K(3, -8, 17, "low", 0.14, "out", name="low"),
            K(4, -21, 5, 14, 0.06, "in", name="up", arc=True),
            K(5, -19, 12, 60, 0.06, hit=True, name="UP", arc=True),
            K(3, -18, 12, 66, 0.14, "out", name="held", arc=True),
        ],
        "front_thrust": [
            K(5, 5, 12, 4, 0.22, "out", name="draws back"),
            K(4, -21, 5, 2, 0.05, "in", hit=True, name="THRUST"),
            K(4, -21, 5, 2, 0.14, name="held"),
        ],
        "front_leap": [
            K(2, -6, 12, 40, 0.16, "out", name="crouches"),
            K(5, -18, 12, 58, 0.15, "out", up=26, fwd=7, name="leaps"),
            K(3, -18, 12, 66, 0.13, "out", up=36, fwd=14, name="top"),
            K(4, -20, 8, 30, 0.07, "in", up=22, fwd=21, name="comes down", arc=True),
            K(*SLAM_AT, "slam", 0.06, "in", hit=True, fwd=26, name="LANDS", arc=True),
            K(*SLAM_AT, "slam", 0.26, fwd=26, name="held"),
        ],
        "front_lift": [
            K(2, -8, 16, "coil", 0.14, "out", name="coils"),
            K(4, -21, 3, 12, 0.05, "in", up=6, fwd=4, name="cuts up", arc=True),
            K(5, -19, 12, 60, 0.07, hit=True, up=30, fwd=9, name="RISES", arc=True),
            K(3, -18, 12, 66, 0.16, "out", up=36, fwd=11, name="hangs", arc=True),
            K(1, -17, 12, 58, 0.16, "in", fwd=13, name="lands"),
            K(2, -12, 12, 46, 0.1, "out", fwd=13, name="sinks"),
        ],
        "front_circle": [
            K(2, -6, 12, 40, 0.14, "out", name="crouches"),
            K(5, -17, 12, 48, 0.13, "out", up=26, fwd=6, name="leaps"),
            K(3, -22, 3, 5, 0.06, up=36, fwd=11, name="blade out"),
            K(3, -22, 3, 5, 0.14, hit=True, up=40, fwd=22, roll=180, name="ROLLS"),
            K(3, -22, 3, 5, 0.14, hit=True, up=30, fwd=33, roll=360, name="round"),
            K(*SLAM_AT, ("slam", 6), 0.08, "in", fwd=40, roll=360, name="lands", arc=True),
            K(*SLAM_AT, ("slam", 6), 0.24, fwd=40, roll=360, name="held"),
        ],
    }


WIELD = {"w_key_ultima": dict(stance="low_one", attacks=["front_chop", "front_rise", "front_thrust", "front_leap", "front_lift", "front_circle"])}
