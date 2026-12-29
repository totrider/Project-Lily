"""Her instruments: weapons that are played, not swung (the guitar is with lily_weapons2). WEAPONS is what lily_finds adds to
its own. Strummed and blown ones point LEFT with the grip on the canvas's middle row, as every weapon does; the ones that are
set down and played by hand (harp, bongos, triangle) are drawn upright, facing left."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lily_hook as lh
from lily_weapons2 import disc, line, poly, rect, shaft

lh.MAT.update({
    "in_clay": ("9cc4ff", "4a7ad8", "2c4c9e", "14244e"),
    "in_wood": ("e8b478", "b87838", "7e4c22", "40240e"),
    "in_pale": ("fff0d0", "e8cc92", "b0905c", "5c4626"),
    "in_dark": ("7a5a48", "503628", "32201a", "180e0a"),
    "in_gold": ("fff6ae", "f5c832", "bf8614", "664006"),
    "in_bone": ("fffdf0", "e6e0c6", "aaa288", "4c4838"),
    "in_steel": ("ffffff", "c4ccd8", "808a9c", "343c4c"),
    "in_red": ("ff8a78", "d83c34", "942224", "4c0e12"),
    "in_black": ("6a707e", "3a404c", "23262e", "0e1014"),
    "in_horn": ("f4e4c0", "c8a870", "8e7044", "46341c"),
})


def ocarina(a):
    """The blue clay ocarina: a fat egg with a mouthpiece on top, a silver band with its gold sign, four holes."""
    c = a.h // 2
    poly(a, [(1, c), (3, c - 3), (7, c - 5), (13, c - 5), (17, c - 3), (19, c), (17, c + 3), (13, c + 4), (7, c + 4), (3, c + 2)], "in_clay", 1)
    line(a, [(3, c - 3), (7, c - 5), (13, c - 5)], "in_clay", 0)
    line(a, [(3, c + 2), (7, c + 4), (13, c + 4), (17, c + 3)], "in_clay", 2)
    poly(a, [(11, c - 5), (12, c - 8), (15, c - 8), (15, c - 4)], "in_clay", 1)        # the mouthpiece
    rect(a, [15, c - 4, 16, c + 3], "in_steel", 1)                                     # the band and its three little triangles
    a.put(15, c - 1, "in_gold", 0), a.put(15, c, "in_gold", 1), a.put(16, c, "in_gold", 1)
    for x, y in ((5, -1), (8, -2), (8, 2), (11, 0)):
        a.put(x, c + y, "in_clay", 3)


def pan_flute(a):
    """The sleepy flute of a certain sleeping giant: brown, plain, flared at the far end, ringed."""
    c = a.h // 2
    shaft(a, 5, 30, c, 2, "in_wood")
    poly(a, [(1, c - 3), (6, c - 2), (6, c + 2), (1, c + 3)], "in_wood", 0)
    for x in (8, 26):
        rect(a, [x, c - 2, x + 1, c + 2], "in_gold", 1)
    for x in (13, 16, 19, 22):
        a.put(x, c - 1, "in_wood", 3)


def war_horn(a):
    """A great curved ox horn: a wide silver-bound mouth ahead and low, the thin end by her lips, two bronze bands."""
    c = a.h // 2
    p0, p1, p2 = (41.0, c), (22.0, c - 11.0), (7.0, c + 4.0)

    def at(t):
        return tuple((1 - t) ** 2 * p0[i] + 2 * t * (1 - t) * p1[i] + t * t * p2[i] for i in (0, 1))

    def width(t):
        return 1.4 + 5.6 * t ** 1.3

    def side(t, f):                                                  # a point f of the half-width off the middle (f < 0 = the upper side)
        (x0, y0), (x1, y1) = at(max(0.0, t - 0.01)), at(min(1.0, t + 0.01))
        d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        nx, ny = (y1 - y0) / d, -(x1 - x0) / d
        if ny < 0:
            nx, ny = -nx, -ny
        x, y = at(t)
        return (round(x + nx * f * width(t)), round(y + ny * f * width(t)))

    ts = [i / 20 for i in range(21)]
    poly(a, [side(t, -1) for t in ts] + [side(t, 1) for t in reversed(ts)], "in_horn", 1)
    line(a, [side(t, -0.7) for t in ts], "in_horn", 0)
    line(a, [side(t, 0.7) for t in ts], "in_horn", 2)
    for t in (0.3, 0.62):
        line(a, [side(t, -1), side(t, 1)], "bronze", 1, 2)
    line(a, [side(1.0, -1.1), side(1.0, 1.1)], "in_steel", 1, 3)
    line(a, [side(1.0, -0.5), side(1.0, 0.5)], "in_dark", 3)
    line(a, [side(0.05, -1.3), side(0.05, 1.3)], "in_gold", 1, 2)


def skull_trumpet(a):
    """A brass trumpet with a bell, three valves, and a small grinning skull riding on it."""
    c = a.h // 2
    shaft(a, 9, 38, c, 1, "in_gold")
    poly(a, [(1, c - 6), (6, c - 3), (11, c - 1), (11, c + 1), (6, c + 3), (1, c + 6)], "in_gold", 1)
    line(a, [(1, c - 6), (1, c + 6)], "in_gold", 0)
    for x in (17, 21, 25):
        rect(a, [x, c - 3, x + 1, c + 4], "in_gold", 2), rect(a, [x, c - 5, x + 1, c - 4], "in_steel", 0)
    line(a, [(14, c + 4), (30, c + 4)], "in_gold", 2)
    rect(a, [38, c - 2, 40, c + 2], "in_gold", 0)
    disc(a, 32, c - 5, 3.5, "in_bone", 1), rect(a, [30, c - 3, 34, c - 2], "in_bone", 2)      # the skull
    a.put(30, c - 6, "in_black", 3), a.put(31, c - 6, "in_black", 3), a.put(34, c - 6, "in_black", 3), a.put(32, c - 4, "in_black", 3)


def baton(a):
    """The wind's conducting stick: thin and white, a gold grip with a green knob."""
    c = a.h // 2
    line(a, [(1, c), (25, c)], "in_bone", 0)
    line(a, [(8, c + 1), (25, c + 1)], "in_bone", 2)
    shaft(a, 26, 34, c, 1, "in_gold")
    disc(a, 36, c, 2, "w2_jade", 1), a.put(35, c - 1, "w2_jade", 0)


def banjo(a):
    """A banjo: a round drum with a steel rim and a pale skin, a long wooden neck, a flat head with pegs."""
    c = a.h // 2
    shaft(a, 12, 40, c, 2, "in_wood")
    for x in range(15, 40, 3):
        line(a, [(x, c - 2), (x, c + 1)], "in_steel", 1)
    poly(a, [(1, c - 3), (11, c - 3), (13, c - 1), (13, c + 1), (11, c + 3), (1, c + 3)], "in_wood", 1)
    for x in (3, 7):
        for s in (-1, 1):
            rect(a, [x, c + min(s * 4, s * 5), x + 1, c + max(s * 4, s * 5)], "in_steel", 0)
    disc(a, 51, c, 12, "in_steel", 1), disc(a, 51, c, 10, "in_pale", 0), disc(a, 51, c, 10, "in_pale", 1)
    for x, y in ((51, -11), (61, -6), (61, 6), (51, 11), (42, 7), (42, -7)):
        a.put(x, c + y, "in_gold", 0)
    rect(a, [53, c - 3, 54, c + 3], "in_dark", 1)
    for y in (-1, 1):
        line(a, [(5, c + y), (59, c + y)], "in_dark", 2)


def lute(a):
    """A bard's lute: a pear-shaped pale belly with a rose hole, a short neck, the peg head bent back."""
    c = a.h // 2
    poly(a, [(29, c - 2), (36, c - 8), (45, c - 11), (54, c - 10), (60, c - 5), (61, c), (60, c + 5), (54, c + 10), (45, c + 11), (36, c + 8),
             (29, c + 2)], "in_pale", 1)
    line(a, [(29, c - 2), (36, c - 8), (45, c - 11), (54, c - 10), (60, c - 5)], "in_pale", 0)
    line(a, [(60, c + 5), (54, c + 10), (45, c + 11), (36, c + 8), (29, c + 2)], "in_wood", 2, 2)
    disc(a, 42, c, 4, "in_wood", 1), disc(a, 42, c, 2.5, "in_dark", 2)
    shaft(a, 11, 33, c, 2, "in_dark")
    for x in range(14, 33, 3):
        line(a, [(x, c - 2), (x, c + 1)], "in_steel", 2)
    poly(a, [(11, c - 2), (11, c + 2), (3, c + 8), (1, c + 6), (7, c - 1)], "in_wood", 1)
    for x, y in ((2, 3), (5, 1), (6, 7), (9, 5)):
        a.put(x, c + y, "in_gold", 0)
    rect(a, [53, c - 4, 54, c + 4], "in_dark", 1)
    for y in (-1, 1):
        line(a, [(9, c + y), (53, c + y)], "in_bone", 1)


def keytar(a):
    """A red keytar: a slanted body full of keys, a short black neck with two wheels."""
    c = a.h // 2
    shaft(a, 1, 20, c, 3, "in_black")
    disc(a, 6, c - 1, 1, "in_steel", 0), disc(a, 11, c - 1, 1, "in_steel", 0)
    rect(a, [3, c + 1, 16, c + 1], "in_red", 1)
    poly(a, [(18, c - 6), (50, c - 9), (62, c - 4), (60, c + 8), (52, c + 10), (48, c + 5), (20, c + 6)], "in_red", 1)
    line(a, [(18, c - 6), (50, c - 9), (62, c - 4)], "in_red", 0)
    line(a, [(20, c + 6), (48, c + 5), (52, c + 10), (60, c + 8)], "in_red", 2)
    rect(a, [23, c - 3, 49, c + 3], "in_bone", 0)
    for x in range(25, 49, 3):
        line(a, [(x, c - 3), (x, c + 3)], "in_bone", 3)
        if x % 9 != 1:
            rect(a, [x - 1, c - 3, x, c], "in_black", 3)
    for x, y in ((53, -5), (56, -3), (54, 1)):
        disc(a, x, c + y, 1, "in_gold", 0)


def harp(a):
    """A small golden harp: a curled neck, a straight pillar ahead, a slanting sound box, pale strings, a blue stone."""
    c = a.h // 2
    for x in range(8, 23, 3):
        line(a, [(x, c - 12 + (x - 8) // 5), (x, c + 15 - (x - 8))], "in_bone", 0)
    line(a, [(4, c - 14), (4, c + 14)], "in_gold", 1, 3)                                  # the pillar
    line(a, [(3, c - 14), (3, c + 14)], "in_gold", 0)
    line(a, [(5, c + 16), (26, c - 8)], "in_gold", 2, 4)                                  # the sound box
    line(a, [(5, c + 14), (24, c - 8)], "in_gold", 1, 2)
    line(a, [(4, c - 14), (10, c - 16), (16, c - 12), (22, c - 10), (27, c - 13), (26, c - 17), (23, c - 16)], "in_gold", 1, 2)   # the neck
    line(a, [(4, c - 15), (10, c - 17), (16, c - 13), (22, c - 11)], "in_gold", 0)
    disc(a, 4, c - 14, 2.5, "in_clay", 1), a.put(3, c - 15, "in_clay", 0)
    rect(a, [2, c + 14, 9, c + 17], "in_gold", 1), line(a, [(2, c + 14), (9, c + 14)], "in_gold", 0)


def bongos(a):
    """Two small drums side by side, one a little bigger, pale skins, steel rims, red shells."""
    c = a.h // 2
    for x0, x1, top in ((1, 14, -5), (16, 33, -7)):
        poly(a, [(x0, c + top), (x1, c + top), (x1 - 2, c + 9), (x0 + 2, c + 9)], "in_red", 1)
        line(a, [(x0 + 1, c + top + 1), (x0 + 2, c + 8)], "in_red", 0)
        line(a, [(x1 - 1, c + top + 1), (x1 - 3, c + 8)], "in_red", 2)
        rect(a, [x0, c + top - 2, x1, c + top], "in_pale", 0)
        line(a, [(x0, c + top + 1), (x1, c + top + 1)], "in_steel", 1)
        for x in (x0 + 3, (x0 + x1) // 2, x1 - 3):
            line(a, [(x, c + top + 2), (x, c + top + 5)], "in_steel", 2)
        line(a, [(x0 + 2, c + 9), (x1 - 2, c + 9)], "in_steel", 1)
    rect(a, [13, c, 17, c + 2], "in_dark", 1)
    for x0, x1 in ((6, 3), (26, 30)):                                      # the stand they sit on
        line(a, [(x0, c + 10), (x1, c + 23)], "in_steel", 1, 2)
        line(a, [(x1 - 2, c + 23), (x1 + 2, c + 23)], "in_dark", 1)
    line(a, [(6, c + 16), (26, c + 16)], "in_steel", 2)


def triangle(a):
    """One steel triangle on a loop of string, open at a corner."""
    c = a.h // 2
    line(a, [(10, c - 6), (2, c + 8), (18, c + 8)], "in_steel", 1, 2)
    line(a, [(11, c - 6), (17, c + 5)], "in_steel", 1, 2)
    line(a, [(10, c - 7), (2, c + 7)], "in_steel", 0)
    line(a, [(10, c - 9), (10, c - 7)], "in_red", 1)
    disc(a, 10, c - 10, 1.5, "in_red", 1)


def beater(a):
    c = a.h // 2
    line(a, [(1, c), (12, c)], "in_steel", 1)
    line(a, [(1, c), (12, c)], "in_steel", 0)
    shaft(a, 12, 16, c, 1, "in_dark")


# id, label, drawing, canvas, where her hand (or, set down, the picture) is, how far it is tipped up on the sheet
WEAPONS = [
    ("w_ocarina", "Ocarina", ocarina, (21, 19), (13, 9), 0),
    ("w_dream_flute", "Sleepy flute", pan_flute, (32, 11), (26, 5), 0),
    ("w_war_horn", "War horn", war_horn, (45, 25), (37, 12), 0),
    ("w_skull_trumpet", "Skull trumpet", skull_trumpet, (42, 21), (36, 10), 0),
    ("w_wind_baton", "Wind baton", baton, (40, 9), (30, 4), 30),
    ("w_banjo", "Banjo", banjo, (65, 27), (48, 13), 25),
    ("w_lute", "Lute", lute, (63, 25), (46, 12), 25),
    ("w_keytar", "Keytar", keytar, (64, 23), (42, 11), 20),
    ("w_harp", "Golden harp", harp, (30, 39), (15, 19), 0),
    ("w_bongos", "Bongos", bongos, (35, 49), (17, 24), 0),
    ("w_triangle", "Triangle", triangle, (21, 27), (10, 13), 0),
    ("w_beater", "Triangle beater", beater, (18, 5), (14, 2), 0),
]
# the beater is not a find of its own: it is what her hand holds while the triangle hangs from the other
PARTS = {"w_beater"}
WEAPONS, PARTS_DRAWN = [w for w in WEAPONS if w[0] not in PARTS], [w for w in WEAPONS if w[0] in PARTS]
# every instrument she plays (the guitar is drawn with lily_weapons2), and where in its picture the notes leave it
MUZZLE = {
    "w_ocarina": (3, 9), "w_dream_flute": (1, 5), "w_war_horn": (7, 16), "w_skull_trumpet": (1, 10), "w_wind_baton": (1, 4), "w_banjo": (51, 13),
    "w_lute": (45, 12), "w_keytar": (35, 11), "w_harp": (15, 16), "w_bongos": (17, 17), "w_triangle": (10, 13),
}
IDS = set(MUZZLE) | {"w_metal_guitar"}
