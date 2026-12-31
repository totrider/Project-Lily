"""Weapons drawn again after the user's own pictures, third lot (2026-12-31): the slab sword, the hunter's bone blade and hammer, the forest sword and
the twin-bladed sword. lily_finds takes them from here (entry,
CHAINS). Point left, grip row in the canvas's middle unless said otherwise.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import E, L, P, R

lf.M.update({                                                                           # light, base, shade, line
    "sflat": ("6a7080", "383c48", "272a34", "0e1016"),
    "sedge": ("f6fafc", "c2cad4", "868e9c", "0e1016"),
    "siron": ("8c92a2", "4c505e", "30333e", "0e1016"),
    "swrap": ("a8603c", "743a24", "4a2218", "1a0c08"),
    "hbone": ("ece0b0", "bca878", "86744c", "3a2e1c"),
    "hedge": ("fbf6e2", "dccfa8", "b09c70", "3a2e1c"),
    "hgreen": ("d8cc80", "a09448", "746a34", "3a2e1c"),
    "hiron": ("8e929c", "565a66", "383b46", "121318"),
    "hwrap": ("5c5e6a", "2e2f38", "1b1c22", "08080c"),
    "hfin": ("f4dc84", "d0ac50", "9c7c34", "4a2410"),
    "hspike": ("ffa050", "d05c20", "8c3812", "3c1408"),
    "hgold": ("f4e0a0", "c49c50", "8a6830", "33220e"),
    "hred": ("b04838", "742620", "4a1614", "200808"),
    "hcord": ("d85840", "a03024", "681c18", "280808"),
    "hblue": ("4c74a0", "24425e", "162a40", "08101c"),
    "dgreen": ("d8f490", "8fc44a", "4f8a24", "1c3a10"),
    "dteal": ("d4eef0", "86b4bc", "4c7a88", "16303a"),
    "kflat": ("a4b0c6", "707c94", "4a5468", "1a2030"),
    "kedge": ("ffffff", "dce6f2", "b4c2d6", "1a2030"),
    "kbrass": ("f8dc90", "c89840", "80581c", "281808"),
    "kwrap": ("4a4e60", "262833", "16171e", "07070a"),
    "fblade": ("f4faff", "b4c8f0", "7c94d0", "2c3a6c"),
    "fguard": ("c4a860", "8a7038", "5c4822", "241a0a"),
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


def slab(a):
    """As wide as a door: a nearly black flat, one bright ground edge that turns up round the slanted point, a plate with two orbs, cut lines."""
    c = 20
    P(a, [(1, c - 10), (104, c - 10), (104, c + 10), (20, c + 10)], "sflat", 1)
    L(a, [(3, c - 10), (104, c - 10)], "sflat", 0), L(a, [(5, c - 9), (104, c - 9)], "sflat", 2)
    for x in range(22, 105):                                                           # the ground edge
        for y, mat, t in ((5, "sflat", 3), (6, "sedge", 2), (7, "sedge", 1), (8, "sedge", 1), (9, "sedge", 0), (10, "sedge", 0)):
            a.put(x, c + y, mat, t)
    for y in range(c - 10, c + 11):                                                    # and round the point: a facet of its own, meeting the other in a corner
        xl = int(round(1 + (y - c + 10) * 19 / 20))
        w = 9 - max(0, y - c - 4) if y < c + 10 else 3
        for k in range(max(w, 2)):
            if a.mat[y, xl + k]:
                a.put(xl + k, y, "sedge", 0 if k < 2 else 1 if k < 6 else 2)
        if y < c + 5:
            a.put(xl + w, y, "sflat", 3)
    for pts in ([(80, c + 3), (66, c + 3), (61, c - 2), (61, c - 7)], [(78, c), (70, c), (66, c - 4), (66, c - 9)], [(80, c - 6), (74, c - 6), (71, c - 9)]):
        L(a, pts, "sflat", 0)                                                          # cut lines, stepping away from the plate
    for x in (84, 88, 92, 96):
        L(a, [(x, c - 6), (x + 3, c - 9)], "sflat", 0)
    R(a, [80, c - 5, 104, c + 3], "siron", 2), L(a, [(80, c - 5), (104, c - 5)], "siron", 0), L(a, [(80, c - 5), (80, c + 3)], "siron", 1), L(a, [(80, c + 4), (104, c + 4)], "sflat", 3)
    for x0, mat in ((86, "green"), (94, "blue")):                                      # two orbs in their sockets
        E(a, [x0 - 2, c - 3, x0 + 2, c + 1], "sflat", 3)
        E(a, [x0 - 1, c - 2, x0 + 1, c], mat, 1)
        a.put(x0 - 1, c - 2, "white", 0), a.put(x0, c - 2, mat, 0), a.put(x0 + 1, c, mat, 2)
    for x, y in ((30, -5), (31, -5), (42, 1), (43, 1), (52, -7), (36, 3), (25, -3)):
        a.put(x, c + y, "sflat", 0 if x % 2 else 2)                                    # scuffs
    P(a, [(104, c - 13), (111, c - 13), (110, c - 10), (110, c + 10), (111, c + 13), (104, c + 13), (105, c + 10), (105, c - 10)], "siron", 1)      # the guard: a riveted block with flared ends
    L(a, [(105, c - 11), (105, c + 11)], "siron", 0), L(a, [(110, c - 11), (110, c + 11)], "siron", 2), L(a, [(104, c - 13), (111, c - 13)], "siron", 0), L(a, [(104, c + 13), (111, c + 13)], "siron", 2)
    for y in (-9, -5, 0, 5, 9):
        a.put(107, c + y, "sedge", 0), a.put(108, c + y, "siron", 0), a.put(107, c + y + 1, "siron", 3)
    R(a, [111, c - 2, 113, c + 2], "siron", 1), L(a, [(111, c - 2), (113, c - 2)], "siron", 0), L(a, [(111, c + 2), (113, c + 2)], "siron", 2)
    for x in range(114, 131):                                                          # the bound grip
        for y, t in zip((-1, 0, 1), (0, 1, 2)):
            a.put(x, c + y, "swrap", 2 if (x + y) % 4 == 0 else t)
    R(a, [131, c - 2, 134, c + 2], "siron", 1), L(a, [(131, c - 2), (134, c - 2)], "siron", 0), L(a, [(131, c + 2), (134, c + 2)], "siron", 2)


def bone(a):
    """A hunter's great sword: one huge bone flared like an axe at the end, lapped plates with thorns down both sides, an iron shoe, and a hand guard
    of fin stretched between orange spines."""
    c = 21
    rail = [(80, c + 5), (85, c + 9), (91, c + 9), (96, c + 6), (99, c + 2)]
    P(a, [(68, c + 11)] + rail + [(108, c + 7), (105, c + 11), (103, c + 13), (98, c + 14), (92, c + 17), (87, c + 15), (82, c + 18), (76, c + 16)], "hfin", 1)
    for (x0, y0), (x1, y1) in (((80, 7), (73, 23)), ((87, 9), (94, 25)), ((94, 8), (106, 17)), ((99, 3), (117, 9))):      # the spines, thick where they start
        P(a, [(x0 - 1, c + y0), (x0 + 2, c + y0), (x1, c + y1)], "hspike", 1), L(a, [(x0, c + y0), (x1, c + y1)], "hspike", 0)
    for (x0, y0), (x1, y1) in (((84, 9), (84, 15)), ((91, 9), (99, 14)), ((97, 5), (106, 9))):
        L(a, [(x0, c + y0), (x1, c + y1)], "hfin", 2)
    blade = [(1, c - 2), (5, c - 12), (10, c - 17), (17, c - 19), (16, c - 14), (20, c - 10), (26, c - 9), (37, c - 10), (48, c - 11), (57, c - 14), (62, c - 10), (74, c - 9),
             (78, c + 8), (68, c + 14), (64, c + 16), (56, c + 13), (48, c + 11), (37, c + 9), (22, c + 9), (17, c + 13), (17, c + 19), (9, c + 16), (4, c + 9)]
    P(a, blade, "hbone", 1)
    m = a.mask("poly", blade)
    for x in range(1, 79):
        ys = np.nonzero(m[:, x])[0]
        if len(ys):
            a.put(x, ys[0], "hbone", 0), a.put(x, ys[-1], "hbone", 2), a.put(x, ys[-1] - 1, "hbone", 2)
    for y in range(c - 19, c + 20):                                                    # the ground, paler edge of the flare, its border ragged
        xs = np.nonzero(m[y, :20])[0]
        if len(xs):
            w = [6, 8, 7, 9, 6, 7, 8][y % 7] - (2 if abs(y - c) < 5 else 0)
            for k, x in enumerate(xs[:w]):
                a.put(x, y, "hedge", 0 if k < 2 else 1)
            if len(xs) > w:
                a.put(xs[w], y, "hbone", 2)
    for x in range(14, 66):                                                            # a greenish keel down the middle
        for y in (-1, 0, 1):
            a.put(x, c + y, "hgreen", 1 + (y > 0) if y else 0)
    for x0 in (14, 25, 36, 47, 58):                                                    # the plates: each laps over the next, ends in a thorn on either side
        for s in (-1, 1):
            for k in range(0, 17):
                x, y = x0 + int(round(k * (1.15 if k > 2 else .6))), c + s * k
                if 0 <= y < a.h and m[y, min(x, 78)]:
                    a.put(x, y, "hbone", 3)
                    if m[y, x + 1]: a.put(x + 1, y, "hbone", 0 if s < 0 else 1)
                    if m[y, x - 1] and k > 1: a.put(x - 1, y, "hbone", 2)
                else:
                    a.put(x, c + s * k, "hbone", 0 if s < 0 else 1) if k > 3 else None
                    break
    lit(a, [(61, c), (66, c - 4), (73, c - 6), (73, c - 11), (79, c - 13), (82, c - 6), (82, c + 5), (78, c + 7), (72, c + 5), (66, c + 3)], "hiron")          # the iron shoe
    L(a, [(73, c - 10), (75, c - 5), (74, c + 4)], "hiron", 2), L(a, [(74, c - 11), (76, c - 5), (75, c + 4)], "hiron", 0)
    for x, y in ((68, -2), (68, 2), (79, -9), (79, -2), (79, 3)):
        a.put(x, c + y, "sedge", 0), a.put(x + 1, c + y + 1, "hiron", 3)
    L(a, rail, "hiron", 1, 2), L(a, rail, "hiron", 0)                                  # the guard's iron rail
    R(a, [83, c - 3, 85, c + 3], "hiron", 1), L(a, [(83, c - 3), (85, c - 3)], "hiron", 0), L(a, [(83, c + 3), (85, c + 3)], "hiron", 2)
    for x in range(86, 113):                                                           # the wound grip
        for y, t in zip((-1, 0, 1), (0, 1, 2)):
            a.put(x, c + y, "hwrap", 3 if (x + y) % 3 == 0 else t)
    R(a, [97, c - 2, 100, c + 2], "hiron", 1), L(a, [(97, c - 2), (100, c - 2)], "hiron", 0), P(a, [(97, c - 3), (100, c - 3), (98, c - 7)], "hiron", 0)
    R(a, [113, c - 3, 115, c + 3], "hiron", 1), L(a, [(113, c - 3), (115, c - 3)], "hiron", 0), L(a, [(113, c + 3), (115, c + 3)], "hiron", 2)
    lit(a, [(116, c - 2), (120, c), (116, c + 2)], "hiron")


def hammer(a):
    """A hunter's hammer: a red drum braced with gold between two great curved claws, a bone spike through its middle, iron neck with rings, and a
    thick red rope from the ring to the knot at the haft's end."""
    c = 23
    lit(a, [(67, c - 1), (102, c - 1), (102, c + 1), (67, c + 1)], "hblue")            # the haft
    P(a, [(23, c - 12), (46, c - 12), (48, c - 9), (48, c + 9), (46, c + 12), (23, c + 12)], "hred", 2)      # the drum
    for s in (-1, 1):
        G = lambda *pts: [(x, c + s * y) for x, y in pts]
        t = 0 if s < 0 else 1
        L(a, G((29, 4), (37, 9)), "hred", 0), L(a, G((29, 9), (37, 4)), "hred", 0), a.put(33, c + s * 6, "hgold", 1)          # bracing
        lit(a, G((14, 3), (17, 8), (23, 12), (23, 3)), "hgold")                        # the scrolls
        L(a, G((22, 5), (20, 4), (18, 6), (19, 8), (21, 8), (21, 7)), "hgold", 3)
        claw = G((1, 9), (6, 11), (12, 14), (18, 17), (21, 20), (28, 22), (35, 21), (40, 17), (45, 16), (49, 17), (50, 10), (41, 10), (37, 12), (33, 16), (27, 16), (22, 14), (17, 7), (14, 5))
        P(a, claw, "hbone", 1)
        m = a.mask("poly", claw)
        for x in range(1, 51):
            ys = np.nonzero(m[:, x])[0]
            if len(ys):
                a.put(x, ys[0], "hbone", 0 if s < 0 else 1), a.put(x, ys[-1], "hbone", 2)
                if s > 0 and len(ys) > 3: a.put(x, ys[-1] - 1, "hbone", 2)
        for x0, y0, x1, y1 in ((13, 10, 19, 14), (20, 15, 26, 19), (28, 18, 33, 20), (35, 17, 39, 16), (42, 13, 46, 14)):      # hair-like cuts and their barbs
            L(a, G((x0, y0), (x1, y1)), "hbone", 2)
        for x, y in ((14, 16), (20, 20), (27, 23), (34, 22), (40, 18)):
            a.put(x, c + s * y, "hbone", t), a.put(x + 1, c + s * y, "hbone", t)
        L(a, G((3, 9), (12, 12)), "hedge", t)
        lit(a, G((24, 3), (24, 14), (27, 14), (27, 3)), "hgold"), L(a, G((24, 3), (24, 14)), "hgold", 0), L(a, G((27, 3), (27, 13)), "hgold", 2)             # the posts
        lit(a, G((41, 3), (41, 10), (43, 10), (43, 3)), "hgold"), L(a, G((41, 3), (41, 10)), "hgold", 0)
        a.put(46, c + s * 7, "hedge", 0), a.put(46, c + s * 4, "hedge", 0)
    spike = [(0, c), (8, c - 2), (18, c - 3), (44, c - 3), (47, c), (44, c + 3), (18, c + 3), (8, c + 2)]
    lit(a, spike, "hbone"), L(a, [(1, c), (46, c)], "hbone", 2)
    L(a, [(1, c - 1), (20, c - 1)], "hedge", 0)
    for x in range(12, 46, 6):                                                         # its grain, swept back
        for s in (-1, 1):
            a.put(x + 1, c + s, "hbone", 3), a.put(x + 2, c + s * 2, "hbone", 3)
    L(a, [(14, c - 4), (46, c - 4)], "hred", 3), L(a, [(14, c + 4), (46, c + 4)], "hred", 3)
    lit(a, [(48, c - 10), (51, c - 9), (53, c - 5), (53, c + 5), (51, c + 9), (48, c + 10)], "hgold"), L(a, [(48, c - 9), (48, c + 9)], "hgold", 0), L(a, [(51, c - 7), (51, c + 7)], "hgold", 2)
    for y, xc in ((-8, 58), (8, 58)):                                                  # rings through the neck
        for i in range(32):
            w = i / 32 * 2 * math.pi
            a.put(int(round(xc + 4 * math.cos(w))), int(round(c + y + 4 * math.sin(w))), "hgold", 0 if math.sin(w) < 0 else 1)
    lit(a, [(53, c - 6), (57, c - 4), (60, c - 6), (62, c - 5), (62, c + 5), (60, c + 6), (57, c + 4), (53, c + 6)], "hiron"), L(a, [(57, c - 3), (57, c + 3)], "hiron", 0), L(a, [(59, c - 4), (59, c + 4)], "hiron", 2)
    lit(a, [(63, c - 4), (65, c - 3), (65, c + 3), (63, c + 4)], "hgold")
    P(a, [(65, c - 3), (69, c - 6), (68, c - 3), (70, c - 2), (68, c), (70, c + 2), (68, c + 3), (69, c + 6), (65, c + 3)], "hspike", 1), L(a, [(66, c - 3), (69, c - 5)], "hspike", 0), L(a, [(66, c), (68, c)], "hspike", 0)      # a tuft
    lit(a, [(75, c - 3), (77, c - 4), (80, c - 3), (80, c + 3), (77, c + 4), (75, c + 3)], "hgold"), a.put(77, c, "hiron", 3), a.put(78, c, "hiron", 3), a.put(77, c - 1, "hgold", 0)
    rope = [(60, 11), (64, 10), (68, 11), (74, 13), (81, 13), (88, 11), (94, 7), (98, 3)]
    a_prev = None
    L(a, [(x, c + y) for x, y in rope], "hcord", 1, 3)                                 # the rope
    m = a.mat == "hcord"
    for y, x in zip(*np.nonzero(m)):
        a.put(x, y, "hcord", 2 if (x + y) % 4 == 0 else 0 if not m[y - 1, x] else 1)
    lit(a, [(95, c - 3), (99, c - 5), (102, c - 3), (102, c + 3), (99, c + 5), (95, c + 3)], "hcord"), L(a, [(96, c + 2), (100, c - 4)], "hcord", 2), L(a, [(98, c + 3), (102, c - 2)], "hcord", 0)      # the knot
    P(a, [(98, c - 5), (101, c - 10), (103, c - 7), (106, c - 8), (102, c - 3)], "hcord", 1), L(a, [(99, c - 5), (101, c - 9)], "hcord", 0)
    lit(a, [(103, c - 3), (106, c - 4), (106, c + 4), (103, c + 3)], "hgold")
    px = a.render()
    for s in (-1, 1):                                                                  # one sees through between drum and claw
        for y, x0, x1 in ((10, 31, 36), (11, 29, 36), (12, 29, 35), (13, 29, 34), (14, 29, 32)):
            px[c + s * y, x0:x1 + 1] = 0
        for y, x0, x1 in ((9, 31, 37), (15, 28, 33)):
            px[c + s * y, x0:x1 + 1] = (0x20, 0x10, 0x0c, 255)
    a.done = px


def forest(a):
    """A child's first sword: a short leaf of pale blue steel, a guard like a stout crescent with a red stone in gold, a scaly grip."""
    c = 11
    lit(a, [(1, c), (3, c - 2), (6, c - 4), (12, c - 4), (27, c - 3), (27, c + 3), (12, c + 4), (6, c + 4), (3, c + 2)], "fblade")
    P(a, [(4, c), (12, c - 2), (27, c - 2), (27, c)], "fblade", 0)                     # facets
    P(a, [(12, c + 1), (27, c + 1), (27, c + 2), (15, c + 2)], "fblade", 2), P(a, [(17, c), (27, c - 2), (27, c + 1)], "fblade", 2)
    L(a, [(3, c), (16, c)], "fblade", 0), L(a, [(6, c - 4), (27, c - 3)], "fblade", 1), L(a, [(5, c + 2), (13, c + 3)], "fblade", 1)
    g = [(26, c - 9), (30, c - 9), (33, c - 6), (34, c - 3), (34, c + 3), (33, c + 6), (30, c + 9), (26, c + 9), (26, c + 5), (28, c + 4), (28, c - 4), (26, c - 5)]
    lit(a, g, "fguard")
    L(a, [(26, c - 8), (26, c - 5)], "fguard", 0), L(a, [(28, c - 4), (28, c + 4)], "fguard", 0), L(a, [(33, c - 5), (34, c - 2)], "fguard", 2), L(a, [(34, c), (33, c + 5), (30, c + 8)], "fguard", 2)
    for x, y in ((29, -7), (31, -5), (29, 7), (31, 5)):
        a.put(x, c + y, "fguard", 3), a.put(x, c + y - 1, "fguard", 0)                 # studs
    L(a, [(31, c - 4), (31, c + 4)], "gold", 1)
    E(a, [29, c - 2, 33, c + 2], "gold", 1), a.put(30, c - 2, "gold", 0), a.put(29, c - 1, "gold", 0)
    R(a, [30, c - 1, 32, c + 1], "ruby", 1), a.put(30, c - 1, "ruby", 0), a.put(32, c + 1, "ruby", 2)
    for x in range(35, 44):                                                            # the grip, scaly
        for y in range(-2, 3):
            a.put(x, c + y, "fguard", 0 if (x + 2 * y) % 4 == 0 and y < 1 else 2 if (x + y) % 2 or y == 2 else 1)
    lit(a, [(43, c - 2), (45, c - 4), (48, c - 3), (49, c), (48, c + 3), (45, c + 4), (43, c + 2)], "fguard")


def twin(a):
    """Two ribbons of steel, one green, one pale teal, that lean apart from a shared point, cross once and stand side by side in a broad guard."""
    c = 13
    teal = [(1, 0), (10, 2.6), (20, 5), (30, 5.6), (39, 3.6), (48, 0), (56, -3.6), (65, -5.4), (77, -5.4)]
    green = [(1, 0), (10, -2.6), (20, -4.8), (30, -4.6), (39, -2.4), (48, 1), (57, 4.4), (66, 6), (77, 6)]
    def ribbon(pts, mat):
        xs, ys = zip(*pts)
        for x in range(1, 78):
            y, slope = float(np.interp(x, xs, ys)), float(np.interp(x + 1, xs, ys) - np.interp(x - 1, xs, ys)) / 2
            h = (0.6 + 2.2 * min(1.0, (x - 1) / 14)) * math.hypot(1, slope)
            for q in range(int(math.ceil(c + y - h)), int(math.floor(c + y + h)) + 1):
                k = (q - c - y) / h
                a.put(x, q, mat, 0 if k < -0.45 else 1 if k < 0.5 else 2)
            if 12 < x < 75:
                a.put(x, int(round(c + y)), mat, 2)                                    # the ridge down its middle
    ribbon(teal, "dteal")
    for x in range(41, 57):                                                            # the shadow of the one that lies on top
        y = float(np.interp(x, *zip(*green)))
        for q in (int(round(c + y - 4)), int(round(c + y + 4))):
            if a.mat[q, x]:
                a.put(x, q, "dteal", 3)
    ribbon(green, "dgreen")
    for x in range(2, 20):                                                             # joined toward the point, a line between them
        lo, hi = np.interp(x, *zip(*green)), np.interp(x, *zip(*teal))
        for q in range(int(round(c + lo)), int(round(c + hi)) + 1):
            if not a.mat[q, x]:
                a.put(x, q, "dgreen" if q < c else "dteal", 2 if q < c else 0)
        a.put(x, c, "dteal", 3 if x > 5 else 0)
    lit(a, [(76, c - 10), (79, c - 9), (85, c - 11), (87, c - 10), (87, c + 10), (85, c + 11), (79, c + 9), (76, c + 10)], "dteal")          # the guard
    L(a, [(77, c - 8), (77, c + 8)], "dteal", 0), L(a, [(78, c - 8), (78, c + 8)], "dteal", 0), L(a, [(86, c - 9), (86, c + 9)], "dteal", 2)
    lit(a, [(83, c - 5), (89, c - 5), (89, c + 5), (83, c + 5)], "dgreen"), L(a, [(83, c - 4), (83, c + 4)], "dgreen", 0), L(a, [(89, c - 4), (89, c + 4)], "dgreen", 2)
    for x in range(90, 109):                                                           # the grip, widening to its end
        h = 1 if x < 102 else 2 if x < 106 else 3
        for y in range(-h, h + 1):
            a.put(x, c + y, "dgreen", 0 if y == -h else 2 if y == h or x == 108 else 1)
        if x % 4 == 0 and x < 102:
            a.put(x, c, "dgreen", 2)


def katana(a):
    """A sword far longer than the one who carries it: one slow curve from guard to point, a dark flat, a bright edge with a waving temper line, a
    long black grip bound over pale ray skin."""
    c, n = 21, 106                                                                     # the grip's row, where the blade ends
    def back(x):                                                                       # the row of its back: nearly straight by the guard, bending toward the point
        return c - 2 - 17.0 * (1 - x / n) ** 1.8
    for x in range(1, n):
        y = int(round(back(x)))
        wave = (x + 2.0 * math.sin(x / 7.0)) % 8 < 4.4                                  # the temper line: slow waves where the dark flat meets the bright edge
        rows = [("kflat", 2), ("kflat", 1), ("kedge", 1) if wave else ("kflat", 0), ("kedge", 0)]
        if x > 58:                                                                     # (a row deeper toward the guard)
            rows = [("kflat", 2), ("kflat", 1), ("kflat", 1) if not wave else ("kedge", 2), ("kedge", 1), ("kedge", 0)]
        if x < 9:                                                                      # the point: the edge sweeps up to the back
            rows = [("kflat", 2), ("kedge", 2), ("kedge", 1), ("kedge", 0)][:max(1, int(round(1 + (x - 1) * 0.42)))]
            rows[-1] = ("kedge", 0)
        for k, (mat, tone) in enumerate(rows):
            a.put(x, y + k, mat, tone)
        if x == 9:                                                                     # where the point's own facet begins
            a.put(x, y + 1, "kflat", 3), a.put(x, y + 2, "kedge", 2)
    R(a, [n - 3, c - 2, n - 1, c + 2], "kbrass", 1), L(a, [(n - 3, c - 2), (n - 1, c - 2)], "kbrass", 0), L(a, [(n - 3, c + 2), (n - 1, c + 2)], "kbrass", 2)     # the collar
    lit(a, [(n, c - 5), (n + 2, c - 5), (n + 2, c + 5), (n, c + 5)], "hiron")          # a small dark guard, rimmed
    L(a, [(n, c - 4), (n, c + 4)], "hiron", 0), a.put(n + 1, c - 5, "kbrass", 0), a.put(n + 1, c + 5, "kbrass", 1), a.put(n + 1, c - 3, "hiron", 3), a.put(n + 1, c + 3, "hiron", 3)
    R(a, [n + 3, c - 1, n + 4, c + 1], "kbrass", 1), a.put(n + 3, c - 1, "kbrass", 0), a.put(n + 4, c - 1, "kbrass", 0)
    for x in range(n + 5, n + 29):                                                     # the grip: crossed cord, a pale diamond in every gap
        for y in (-1, 0, 1):
            k = (x - n - 5) % 4
            a.put(x, c + y, "kwrap", 3 if (k + y) % 4 == 0 else 0 if y < 0 else 1 if y == 0 else 2)
            if y == 0 and k == 2:
                a.put(x, c, "kedge", 2)
    R(a, [n + 29, c - 2, n + 30, c + 2], "kbrass", 1), a.put(n + 29, c - 2, "kbrass", 0), a.put(n + 30, c - 2, "kbrass", 0), a.put(n + 29, c + 2, "kbrass", 2), a.put(n + 30, c + 2, "kbrass", 2)


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)


NEW = {                                                                                # id -> painter, canvas, the point her fist closes round
    "w_slab_sword": (slab, (137, 41), (122, 20)),
    "w_bone_blade": (bone, (122, 48), (105, 21)),
    "w_hunter_hammer": (hammer, (109, 47), (87, 23)),
    "w_long_katana": (katana, (138, 29), (117, 21)),
    "w_deity_sword": (twin, (110, 27), (97, 13)),
    "w_forest_sword": (forest, (51, 23), (39, 11)),
}
CHAINS = {
    "w_hunter_hammer": ((104, 23 + 5), lf.ch_tassel, 4, "red", (7, 12), "cord"),
}
