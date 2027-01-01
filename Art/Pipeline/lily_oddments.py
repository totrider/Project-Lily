"""The last five special weapons drawn again after pictures (2027-01-01): the heavy metal axe and guitar, the battle frying pan, the stretching pole and
the hidden blade. All point left. NEW and entry() are what lily_finds takes.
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
    "obraid": ("d86a5c", "9c3434", "641c24", "26080c"),
    "oblack": ("5a5864", "26242e", "18161e", "08070b"),
    "otread": ("eef2f0", "a8b2b0", "828e8c", "16181c"),
    "oneck": ("8a5650", "5e3634", "3e2224", "160a0c"),
    "opink": ("ff8a70", "ee2c30", "a8161e", "3c060a"),
    "obrass": ("ffe89a", "d8a83c", "946a1c", "3c2608"),
    "oiron": ("74747c", "3e3e46", "2a2a31", "0e0e12"),
    "orim": ("a6aab4", "7c808a", "5a5d66", "0e0e12"),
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
    """A one-handed axe with two straight-cut blades that are each other's opposite: the upper one is scooped out toward the haft, the lower one toward the
    spike. Broad ground edges; from the scoop of either blade a dark field burns across the pale steel: dark flames running out to thin points, small
    licks between them. A spike in a collar, a ringed head block, a red leather haft, a steel butt."""
    c, mid = 24, 39                                                                      # the lower blade is the upper one turned half round: x -> mid - x
    half = [(37, 10), (27, 20), (18, 21), (15, 21), (11, 17), (3, 6), (9, 6), (14, 3), (23, 3), (24, 6), (26, 9), (30, 11)]
    field = [(22, 3), (26, 10), (30, 13), (34, 12), (30, 16), (26, 17), (22, 13), (19, 8), (17, 4)]
    flames = [([(20, 6), (15, 5), (11, 7), (7, 6)], 1.6), ([(22, 11), (17, 10), (13, 12), (8, 10)], 1.8), ([(26, 15), (20, 15), (16, 17), (11, 15)], 1.7)]
    licks = [([(19, 8), (16, 8), (14, 9)], 0.7), ([(23, 14), (19, 13), (16, 14)], 0.7)]              # small ones between the great ones
    for s in (-1, 1):
        at = lambda ps: [(x if s < 0 else mid - x, c + s * y) for x, y in ps]
        blade = a.mask("poly", at(half))
        flat = inner(blade, 2)
        edge, steel = (0, 1) if s < 0 else (1, 2)
        a.fill(blade, "osteel", edge), a.fill(flat, "osteel", steel)
        a.fill(a.mask("poly", at(field)) & flat, "ofield", 1)
        for f, wide in flames + licks:
            tongue(a, at(f), wide, flat, "ofield", 1)
    R(a, [13, c - 3, 24, c + 3], "osteel", 1), L(a, [(13, c - 3), (24, c - 3)], "osteel", 0), R(a, [13, c + 2, 24, c + 3], "osteel", 2)         # the head block
    P(a, [(1, c), (10, c - 2), (10, c + 2)], "osteel", 1), L(a, [(1, c), (10, c - 2)], "osteel", 0), L(a, [(4, c + 1), (10, c + 2)], "osteel", 2)     # the spike
    for x, w in ((10, 2), (17, 1), (23, 2)):                                             # its rings
        R(a, [x, c - 4, x + w, c + 4], "osteel", 1), R(a, [x, c - 4, x + w, c - 3], "osteel", 0), R(a, [x, c + 3, x + w, c + 4], "osteel", 2)
        L(a, [(x + w + 1, c - 3), (x + w + 1, c + 3)], "ofield", 1)
    roll(a, 27, 62, c, 1, "obraid")
    for x in range(28, 62, 4):                                                          # leather wound on a slant
        a.put(x, c + 1, "obraid", 2), a.put(x + 1, c, "obraid", 2), a.put(x + 1, c - 1, "obraid", 1), a.put(x + 2, c, "obraid", 0)
    for x0, x1, h in ((62, 65, 2), (66, 71, 3)):                                         # the butt
        R(a, [x0, c - h, x1, c + h], "osteel", 1), L(a, [(x0, c - h), (x1, c - h)], "osteel", 0), L(a, [(x0, c + h), (x1, c + h)], "osteel", 2)
    L(a, [(66, c - 2), (66, c + 3)], "osteel", 2)


def metal_guitar(a):
    """A black flying V, its wings cut off on a slant and painted with curling red flames. A steel tread plate lies over its front and runs far out on the
    upper wing, where the four knobs are. Two black pickups, a black bridge; a dark neck with white dots; a round-topped black head with a
    red mark and chrome pegs."""
    c = 21
    body = [(41, c - 5), (45, c - 8), (72, c - 20), (78, c - 13), (60, c - 3), (60, c + 3), (78, c + 13), (72, c + 20), (45, c + 8), (41, c + 5)]
    P(a, body, "oblack", 1)
    P(a, [(45, c + 6), (70, c + 17), (75, c + 16), (72, c + 20), (45, c + 8)], "oblack", 2)
    L(a, [(41, c - 5), (45, c - 8), (72, c - 20)], "oblack", 0), L(a, [(72, c - 20), (78, c - 13)], "oblack", 0), L(a, [(60, c + 3), (78, c + 13)], "oblack", 0)
    plate = [(43, c - 4), (46, c - 6), (67, c - 15), (66, c - 9), (56, c - 3), (56, c + 3), (58, c + 9), (57, c + 10), (46, c + 6), (43, c + 4)]
    P(a, plate, "otread", 1)
    inside = inner(a.mask("poly", plate), 1)
    for y in range(a.h):                                                                # the tread: short bars, every other row shifted
        for x in range(42 + (y // 2 % 2) * 2, 69, 4):
            if y % 2 == 0 and inside[y, x]:
                a.put(x, y, "otread", 0)
                if inside[y, x + 1]:
                    a.put(x + 1, y, "otread", 2)
    L(a, [(46, c - 6), (67, c - 15)], "otread", 0), L(a, [(43, c + 4), (46, c + 6), (57, c + 10)], "otread", 2)
    for s, x0 in ((-1, 1), (1, -3)):                                                    # a flame down each wing: a long stem that splits and curls back
        for f in ([(74, 14), (71, 13), (69, 10), (66, 9), (63, 6)], [(73, 17), (70, 16), (69, 14)]) if s < 0 else \
                 ([(74, 14), (70, 15), (67, 12), (63, 11), (61, 7)], [(72, 17), (68, 17), (65, 14), (62, 13)], [(75, 13), (71, 11), (68, 9), (65, 8)]):
            L(a, [(int(round(x)), c + s * int(round(y))) for x, y in curve(f, 6)], "opink", 1)
        for x, y in ((74, 14), (70, 12), (66, 9)) if s < 0 else ((74, 14), (67, 12), (71, 11)):
            a.put(x, c + s * y, "opink", 0)
    for x in (45, 51):                                                                  # pickups
        R(a, [x, c - 3, x + 2, c + 3], "oblack", 2)
        for y in (-2, 2):
            a.put(x + 1, c + y, "otread", 0)
    R(a, [56, c - 4, 57, c + 4], "oblack", 1), L(a, [(56, c - 4), (56, c + 4)], "oblack", 0)           # the bridge
    for x, y in ((59, -8), (62, -9), (61, -11), (64, -12)):                                  # the knobs
        a.put(x, c + y, "oblack", 2), a.put(x + 1, c + y, "oblack", 0)
    roll(a, 13, 43, c, 2, "oneck")
    for x in range(15, 43, 3):
        a.put(x, c - 2, "otread", 2), a.put(x, c, "otread", 2)
    for x in (19, 25, 31, 37):
        a.put(x + 1, c, "otread", 0)
    P(a, [(1, c - 1), (3, c - 4), (6, c - 5), (10, c - 5), (13, c - 2), (13, c + 2), (10, c + 5), (6, c + 5), (3, c + 4), (1, c + 1)], "oblack", 1)          # the head
    L(a, [(1, c - 1), (3, c - 4), (6, c - 5), (10, c - 5), (13, c - 2)], "oblack", 0), L(a, [(3, c + 4), (6, c + 5), (10, c + 5)], "oblack", 2)
    for x, y in ((3, 0), (4, -1), (4, 1), (5, -2), (5, 2), (6, 0)):
        a.put(x, c + y, "opink", 1)
    for x in (5, 8, 11):                                                                # the pegs
        for s in (-1, 1):
            y = 7 if x < 11 else 6
            a.put(x, c + s * y, "otread", 0), a.put(x, c + s * (y - 1), "otread", 1)
    L(a, [(13, c - 2), (13, c + 2)], "otread", 0)
    for y in (-1, 1):                                                                   # the strings
        L(a, [(8, c + y), (55, c + y)], "otread", 0 if y < 0 else 2)
        L(a, [(14, c + y), (42, c + y)], "otread", 1) if y < 0 else L(a, [(14, c + y), (42, c + y)], "oneck", 0)


def frying_pan(a):
    """A deep pan of plain black iron, a little turned toward us: a raised rim with the light running all the way round it, under it the inside wall, black
    where it faces away from the light and lit across from there, and a flat, worn floor with an edge of its own; the outside shows below the rim. A thin neck,
    then a black grip that swells toward its round end with a hole to hang it by."""
    c, mx, my, r = 13, 13, 12, 11.4
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d = np.hypot(xx - mx, yy - my)
    lean = ((xx - mx) + (yy - my)) / (d + 0.01) / 1.414                                   # -1 = faces the light (upper left), 1 = away from it
    a.fill(np.hypot(xx - mx - 0.5, yy - my - 2) < r, "oiron", 2)                           # its outside
    rim = (d < r) & (d >= r - 1.5)
    a.fill(d < r, "orim", 1), a.fill(rim & (lean < -0.35), "orim", 0), a.fill(rim & (lean > 0.55), "orim", 2)
    wall = d < r - 1.5
    a.fill(wall, "oiron", 3), a.fill(wall & (lean > -0.1), "oiron", 2), a.fill(wall & (lean > 0.45), "oiron", 1), a.fill(wall & (lean > 0.8), "oiron", 0)
    fx, fy, fr = mx + 0.3, my + 0.3, r - 4.1
    fd = np.hypot(xx - fx, yy - fy)
    floor = fd < fr
    a.fill(floor, "oiron", 1)
    a.fill(floor & (fd >= fr - 1) & (lean > 0.2), "oiron", 2)                              # where the floor meets the lit wall
    a.fill(floor & (fd >= fr - 1) & (lean < -0.3), "oiron", 0)                             # and its near edge, catching light
    for x0, x1, y in ((8, 10, 15), (9, 13, 16), (12, 14, 17)):                              # worn dull where things were fried: no shine, or it reads as glass
        L(a, [(x0, y), (x1, y)], "oiron", 2)
    R(a, [24, c - 1, 29, c + 1], "oiron", 1), L(a, [(24, c - 1), (29, c - 1)], "oiron", 0), L(a, [(24, c + 1), (29, c + 1)], "oiron", 2)         # the neck
    for x in range(29, 48):                                                             # the grip
        h = 1 if x < 31 else 2 if x < 42 or x > 46 else 3
        for y in range(-h, h + 1):
            a.put(x, c + y, "oblack", 0 if y == -h else 2 if y == h else 1)
    a.put(47, c - 2, "", 0), a.put(47, c + 2, "", 0)
    for x in (43, 44):
        a.mat[c, x] = ""                                                                # the hole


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


NEW = {"w_metal_axe": (metal_axe, (74, 49), (53, 24)), "w_metal_guitar": (metal_guitar, (80, 43), (52, 21)), "w_battle_pan": (frying_pan, (49, 27), (36, 13)),
       "w_stretch_pole": (stretch_pole, (98, 9), (62, 4)), "w_hidden_blade": (hidden_blade, (48, 14), (30, 7)), "w_hidden_blade_off": (bracer, (48, 14), (30, 7))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
