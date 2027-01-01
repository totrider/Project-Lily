"""The last five special weapons drawn again after pictures (2027-01-01): the heavy metal axe and guitar, the battle frying pan, the stretching pole and
the hidden blade. All point left. Drawing only so far.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_legends import roll

lf.M.update({                                                                           # light, base, shade, line
    "osteel": ("f4f8fc", "b4bcc8", "7c8492", "262a34"),
    "ofield": ("4a4650", "2c2a34", "1e1c26", "0e0c12"),
    "obraid": ("a06848", "6c402c", "44261a", "1c0e08"),
    "oblack": ("5a5864", "26242e", "18161e", "08070b"),
    "otread": ("e8f0ee", "a8b6b4", "748280", "2a3432"),
    "oneck": ("c07850", "8a4a30", "5c2e1e", "200e08"),
    "opink": ("ff8a98", "f02c50", "a8163a", "3c0616"),
    "obrass": ("ffe89a", "d8a83c", "946a1c", "3c2608"),
    "oiron": ("74747c", "3e3e46", "2a2a31", "0e0e12"),
    "orust": ("54463e", "463c3a", "342c2c", "0e0e12"),
    "opole": ("ff8c70", "dc3026", "9c1620", "3e0710"),
    "oblade": ("ffffff", "ccd8e4", "8c9aac", "2c3442"),
    "oplate": ("dce2ea", "9ca6b2", "68727f", "24282f"),
    "ohide": ("b06648", "7c3c2c", "54241e", "1e0c08"),
    "ostrap": ("80604a", "523a2c", "38261c", "160c08"),
})


def inner(mask, n):
    """The mask shrunk by n pixels."""
    for _ in range(n):
        mask = mask & np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1)
    return mask


def curve(pts, n=8):
    """A smooth line through the points."""
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        for t in np.arange(n) / n:
            a0, a1, a2, a3 = p[i - 1:i + 3]
            out.append(tuple(0.5 * (2 * a1 + (a2 - a0) * t + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t * t + (3 * a1 - a0 - 3 * a2 + a3) * t ** 3)))
    return out + [tuple(p[-1])]


def tongue(a, pts, wide, where, mat, tone=1):
    """A flame: fat at its root, one bend, and out to a point."""
    line = curve(pts, 12)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    got = np.zeros((a.h, a.w), bool)
    for k, (x, y) in enumerate(line):
        t = k / (len(line) - 1)
        got |= np.hypot(xx - x, yy - y) < max(0.55, wide * (1 - t) ** 0.8)
    a.fill(got & where, mat, tone)
    return got & where


def metal_axe(a):
    """Two great blades that are each other's opposite: the upper one is scooped out toward the haft, the lower one toward the spike. Broad ground edges,
    and inside them a dark field with pale flames licking up toward the spike. A cone of a spike, a steel head block with collars, a braided haft, a steel
    butt."""
    c = 31
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    up = [(18, 3), (16, 6), (10, 8), (5, 9)] + curve([(5, 9), (8, 17), (15, 25), (25, 29), (36, 27), (43, 21), (49, 13)]) + curve([(49, 13), (41, 17), (33, 16), (28, 11), (28, 3)])
    low = [(28, 3), (30, 6), (38, 8), (45, 9)] + curve([(45, 9), (41, 18), (34, 26), (25, 29), (14, 26), (7, 20), (2, 11)]) + curve([(2, 11), (9, 15), (15, 14), (18, 9), (18, 3)])
    flames = {-1: [([(28, 7), (21, 7), (16, 10), (11, 9)], 2.3), ([(28, 13), (21, 13), (17, 16), (11, 15)], 2.4), ([(33, 19), (26, 18), (21, 21), (15, 20)], 2.3),
                   ([(38, 21), (32, 22), (27, 25), (21, 24)], 1.9)],
              1: [([(37, 10), (30, 8), (26, 11), (21, 9)], 2.3), ([(37, 15), (30, 14), (24, 17), (18, 15)], 2.4), ([(34, 20), (27, 19), (20, 22), (13, 19)], 2.3),
                  ([(29, 25), (25, 24), (20, 26), (16, 25)], 1.6)]}
    for s, pts in ((-1, up), (1, low)):
        at = [(x, c + s * y) for x, y in pts]
        blade = a.mask("poly", at) & (np.abs(yy - c) < 29)
        field = inner(blade, 3)
        a.fill(blade & ~inner(blade, 2), "osteel", 0 if s < 0 else 1)                     # the ground edges
        a.fill(inner(blade, 2) & ~field, "osteel", 1 if s < 0 else 2)
        a.fill(field, "ofield", 1 if s < 0 else 2)
        for f, wide in flames[s]:
            got = tongue(a, [(x, c + s * y) for x, y in f], wide, field, "osteel", 1 if s < 0 else 2)
            a.fill(got & ~np.roll(got, 1, 0), "osteel", 0 if s < 0 else 1)                 # lit along the top
    R(a, [16, c - 4, 31, c + 4], "osteel", 1), R(a, [16, c - 4, 31, c - 3], "osteel", 0), R(a, [16, c + 2, 31, c + 4], "osteel", 2)         # the head block
    R(a, [20, c - 1, 26, c + 1], "osteel", 2), L(a, [(20, c - 1), (26, c - 1)], "ofield", 0), L(a, [(20, c + 1), (26, c + 1)], "osteel", 0)
    P(a, [(1, c), (13, c - 3), (13, c + 3)], "osteel", 1), P(a, [(1, c), (13, c - 3), (13, c - 1)], "osteel", 0), P(a, [(3, c + 1), (13, c + 1), (13, c + 3)], "osteel", 2)     # the spike
    for x, h in ((13, 5), (29, 5)):                                                     # collars
        R(a, [x, c - h, x + 3, c + h], "osteel", 1), R(a, [x, c - h, x + 3, c - h + 1], "osteel", 0), R(a, [x, c + h - 2, x + 3, c + h], "osteel", 2)
        L(a, [(x + 3, c - h), (x + 3, c + h)], "ofield", 0)
    roll(a, 33, 93, c, 2, "obraid")
    for x in range(34, 93, 6):                                                          # the braid: strands crossing over each other
        L(a, [(x, c - 1), (x + 2, c + 1)], "obraid", 0), L(a, [(x + 3, c + 1), (x + 5, c - 1)], "obraid", 0)
        for dx, dy in ((0, 1), (2, -1), (3, -1), (5, 1)):
            a.put(x + dx, c + dy, "obraid", 2)
    for x0, x1, h in ((93, 99, 3), (100, 102, 2), (103, 110, 4)):                       # the butt
        R(a, [x0, c - h, x1, c + h], "osteel", 1), R(a, [x0, c - h, x1, c - h + 1], "osteel", 0), R(a, [x0, c + h - 1, x1, c + h], "osteel", 2)


def metal_guitar(a):
    """A black flying V: a steel tread plate lies across the front of both wings, behind it the wings are black with curling pink-red flames; reddish
    neck with brass dots, a black bat of a head with brass pegs."""
    c = 20
    wings = [(40, c - 3), (46, c - 6), (70, c - 19), (75, c - 18), (75, c - 12), (61, c - 2), (61, c + 2), (75, c + 12), (75, c + 17), (70, c + 18), (46, c + 6), (40, c + 3)]
    P(a, wings, "oblack", 1), P(a, [(46, c + 5), (61, c + 2), (75, c + 12), (75, c + 17), (70, c + 18)], "oblack", 2)
    L(a, [(46, c - 6), (70, c - 19), (75, c - 18)], "oblack", 0), L(a, [(61, c + 2), (75, c + 12)], "oblack", 0)
    plate = [(41, c - 3), (46, c - 5), (66, c - 14), (62, c - 8), (55, c - 3), (55, c + 3), (62, c + 8), (66, c + 14), (46, c + 5), (41, c + 3)]
    P(a, plate, "otread", 1)
    inside = inner(a.mask("poly", plate), 1)
    for y in range(a.h):                                                                # the tread: short slanting bars, each row leaning the other way
        for x in range(42 + (y // 3 % 2) * 2, 68, 4):
            k = 1 if y // 3 % 2 else -1
            for n in (0, 1):
                if y % 3 == n and inside[y, x + k * n]:
                    a.put(x + k * n, y, "otread", 0)
            if y % 3 == 2 and inside[y, x + k]:
                a.put(x + k, y, "otread", 2)
    L(a, [(46, c - 5), (66, c - 14)], "otread", 0), L(a, [(46, c + 5), (66, c + 14)], "otread", 2)
    wing = inner(a.mask("poly", wings), 1) & ~a.mask("poly", plate)
    for s in (-1, 1):                                                                   # the flames on the wings
        for f, wide in (([(74, 15), (70, 13), (68, 9), (64, 7), (60, 3)], 1.1), ([(73, 12), (71, 10), (68, 6)], 0.8), ([(73, 17), (69, 16), (66, 13), (64, 12)], 0.8)):
            tongue(a, [(x, c + s * y) for x, y in f], wide, wing, "opink", 1)
        for x, y in ((72, 14), (69, 12), (67, 9)):
            a.put(x, c + s * y, "opink", 0)
    for x in (43, 51):                                                                  # pickups
        R(a, [x, c - 3, x + 2, c + 3], "oblack", 2), L(a, [(x, c - 3), (x + 2, c - 3)], "oblack", 0)
    R(a, [57, c - 2, 58, c + 2], "obrass", 1), a.put(57, c - 2, "obrass", 0)               # where the strings end
    for x, y in ((57, 6), (60, 8), (58, 8), (62, 11)):                                    # knobs
        a.put(x, c + y, "oblack", 1), a.put(x, c + y - 1, "oblack", 0)
    roll(a, 12, 41, c, 2, "oneck")
    for x in range(14, 41, 3):
        L(a, [(x, c - 2), (x, c + 1)], "obrass" if x % 2 else "obrass", 2)
    for x in (18, 24, 30, 36):
        a.put(x, c, "obrass", 0)
    P(a, [(1, c), (4, c - 2), (3, c - 7), (8, c - 4), (13, c - 3), (13, c + 3), (8, c + 4), (3, c + 7), (4, c + 2)], "oblack", 1)        # the head
    L(a, [(3, c - 7), (8, c - 4), (13, c - 3)], "oblack", 0), L(a, [(3, c + 7), (8, c + 4), (13, c + 3)], "oblack", 2)
    for x in (6, 9, 12):
        for s in (-1, 1):
            a.put(x, c + s * (6 if x < 9 else 5), "obrass", 0 if s < 0 else 1), a.put(x, c + s * (5 if x < 9 else 4), "obrass", 1 if s < 0 else 2)
    R(a, [13, c - 2, 13, c + 2], "otread", 0)
    for y in (-1, 1):                                                                   # the strings
        L(a, [(6, c + y), (57, c + y)], "otread", 0 if y < 0 else 1)


def frying_pan(a):
    """Black cast iron, seen from above: a rim that catches the light, sloping walls, a worn floor with browned patches; a pouring lip on either side; the
    handle grows out of it in a fork and ends in a long loop."""
    c, mx, r = 13, 13, 11.6
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d, lean = np.hypot(xx - mx, yy - c), ((xx - mx) + (yy - c)) / r                       # lean: toward the lower right is away from the light
    lip = (np.abs(xx - mx - 1) < 2.6 - np.maximum(np.abs(yy - c) - 11.5, 0)) & (np.abs(yy - c) < 13.2)
    P(a, [(21, c - 5), (26, c - 2), (30, c - 2), (30, c + 2), (26, c + 2), (21, c + 5)], "oiron", 1), L(a, [(21, c - 5), (26, c - 2), (30, c - 2)], "oiron", 0), L(a, [(21, c + 5), (26, c + 2), (30, c + 2)], "oiron", 2)
    L(a, [(24, c), (29, c)], "oiron", 2)
    whole = (d < r) | lip
    a.fill(whole, "oiron", 1)
    a.fill(whole & ((d > r - 1.3) | (lip & (d > r - 1))) & (lean < 0.25), "oiron", 0)        # the rim
    wall = (d < r - 1.3) & (d > r - 3.6)
    a.fill(wall & (lean < 0.3), "oiron", 2), a.fill(wall & (lean > 0.75), "oiron", 0)
    floor = d < r - 3.6
    a.fill(floor, "oiron", 1)
    for x, y, q in ((15, 3.5, 3.2), (11, 5, 2.0)):                                          # browned where it is hottest
        a.fill((np.hypot(xx - x, (yy - c - y) * 1.4) < q) & floor, "orust", 1)
    a.fill((np.abs((xx - mx) + (yy - c) + 6) < 1.6) & (np.abs((xx - mx) - (yy - c)) < 7) & floor, "oiron", 0)                                   # the gleam
    R(a, [30, c - 2, 46, c + 2], "oiron", 1), R(a, [30, c - 2, 46, c - 2], "oiron", 0), R(a, [30, c + 2, 46, c + 2], "oiron", 2), a.put(47, c - 1, "oiron", 1), a.put(47, c, "oiron", 1), a.put(47, c + 1, "oiron", 2)
    for x in range(41, 46):
        a.mat[c, x] = ""                                                                # the loop's hole
    R(a, [32, c, 38, c], "oiron", 2)


def stretch_pole(a):
    """A plain red pole, the same all the way: lacquered, round, with one long gleam. (The game pulls it longer from the eighth column on: that column
    has to stay plain.)"""
    c = 4
    roll(a, 2, 95, c, 1, "opole")
    for x in (1, 96):                                                                   # its rounded ends
        a.put(x, c, "opole", 1 if x < 9 else 2)
    for x in (5, 92):                                                                   # a turned groove near either end
        L(a, [(x, c - 1), (x, c + 1)], "opole", 2)
    for x0, x1 in ((7, 13), (41, 44), (49, 69), (85, 90)):                              # where the gleam breaks off
        L(a, [(x0, c - 1), (x1, c - 1)], "opole", 1)


def bracer(a):
    """Worn on her forearm, its blade along the inside of her wrist: a red-brown hide sleeve with a raised rim toward the elbow, two buckled straps, and
    under them a steel plate with a round hub. Her hand is at x 30, her arm runs on to the right; row 7 = the middle of her forearm."""
    c = 7
    P(a, [(34, c - 3), (43, c - 4), (45, c - 5), (45, c + 4), (34, c + 3)], "ohide", 1)
    L(a, [(34, c - 3), (43, c - 4), (45, c - 5)], "ohide", 0), L(a, [(45, c - 4), (45, c + 4)], "ohide", 2), L(a, [(34, c - 2), (34, c + 2)], "ohide", 2)
    R(a, [32, c + 1, 41, c + 4], "oplate", 1), R(a, [32, c + 1, 41, c + 1], "oplate", 0), R(a, [32, c + 4, 41, c + 4], "oplate", 2)              # the plate the blade runs in
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    hub = np.hypot(xx - 42, yy - (c + 2))
    a.fill(hub < 2.4, "oplate", 1), a.put(42, c + 2, "ofield", 1), a.put(41, c, "oplate", 0), a.put(42, c, "oplate", 0)
    for x in (35, 39):                                                                  # the straps
        R(a, [x, c - 4, x + 1, c + 4], "ostrap", 1), a.put(x, c - 4, "ostrap", 0), L(a, [(x + 1, c - 3), (x + 1, c + 4)], "ostrap", 2)
        a.put(x, c, "obrass", 0), a.put(x + 1, c, "obrass", 1)


def hidden_blade(a):
    c = 7
    P(a, [(1, c + 3), (9, c + 1), (33, c + 1), (33, c + 4), (9, c + 4)], "oblade", 1)
    L(a, [(1, c + 3), (9, c + 1), (33, c + 1)], "oblade", 0), L(a, [(4, c + 4), (33, c + 4)], "oblade", 2)
    a.put(1, c + 4, "", 0), a.put(2, c + 4, "", 0), a.put(3, c + 4, "", 0)
    L(a, [(12, c + 2), (30, c + 2)], "oblade", 1), L(a, [(12, c + 3), (30, c + 3)], "oblade", 2)                                              # the groove
    bracer(a)


NEW = {"w_metal_axe": (metal_axe, (113, 63), (84, 31)), "w_metal_guitar": (metal_guitar, (77, 41), (52, 20)), "w_battle_pan": (frying_pan, (49, 27), (35, 13)),
       "w_stretch_pole": (stretch_pole, (98, 9), (62, 4)), "w_hidden_blade": (hidden_blade, (48, 14), (30, 7)), "w_hidden_blade_off": (bracer, (48, 14), (30, 7))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
