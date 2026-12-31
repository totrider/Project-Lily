"""The four foam blasters drawn again (2027-01-01) after the user's own pictures: the revolver, the marksman's rifle, the burst rifle and the pump
shotgun. No maker's marks.
All four wear the burst rifle's colours (the user's wish): blue body, white panels, black grips with a grey inset, orange only on working parts,
as bright as the muzzle: no dark stripes across it, they mix into a dull orange at game size. Muzzle left (the pictures mirrored); the game fires along the bore row (BORE). Sized from her fist (7 px): every grip is 4 px wide and
about a fist tall, the trigger opening a finger, the butt no more than
13 px behind her fist, where her shoulder begins, and no lower than her forearm; the lengths follow from that as on the real ones (the marksman's rifle three revolvers long). lily_finds takes them from here. Two
of them move when a shot leaves (ACTS): the drum turns on by one chamber, the pump slides back and home again.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_keys import lit

lf.M.update({                                                                           # light, base, shade, line
    "fblue": ("7088ff", "2c44d4", "1c2c98", "0c1450"),
    "fslide": ("dce0e8", "a4acba", "70788a", "2c3240"),
    "fnavy": ("5c7cc0", "2e4a90", "1e3064", "0c1434"),
    "forange": ("ffcc80", "ff8e20", "d05c12", "561f08"),
    "fwhite": ("ffffff", "e0e6f0", "a6b0c4", "3a4254"),
    "fgrey": ("98a0b0", "5c6476", "3c4252", "14171f"),
    "fgrip": ("666a7c", "3a3d4c", "262834", "0c0d14"),
    "fyellow": ("fff4a8", "ffd434", "d29412", "5a3806"),
    "fclear": ("ffffff", "d8e6f4", "a0b6d0", "34486a"),
    "fdart": ("6c94f0", "2c54c8", "1a388c", "0c1850"),
    "fshell": ("ff9080", "e03c34", "a01c24", "3c080e"),
})

BORE = {"w_foam_pistol": 6, "w_foam_burst": 6, "w_foam_dmr": 11, "w_foam_shotgun": 5}


def tube(a, x0, x1, y0, y1, mat, ends=False):
    """A round moulding lying along the gun: a gloss line just under its upper edge, shade below."""
    n = y1 - y0
    for y in range(y0, y1 + 1):
        k = y - y0
        t = (0 if k == (1 if n > 5 else 0) else 2 if k >= n - (1 if n > 4 else 0) else 1)
        for x in range(x0, x1 + 1):
            if ends and x in (x0, x1) and k in (0, n):
                continue
            a.put(x, y, mat, t)


def body(a, pts, mat="fblue", low=3):
    """A moulded half shell: gloss along the top, its lower rows turning away from the light."""
    m = a.mask("poly", pts)
    a.fill(m, mat, 1)
    for x in range(m.shape[1]):
        ys = m[:, x].nonzero()[0]
        if len(ys):
            a.tone[ys[0] + (len(ys) > 5), x] = 0
            a.tone[ys[max(0, len(ys) - low):], x] = 2


def dart(a, x, y, n=5):
    """A dart lying in the gun: orange tip, dark blue foam."""
    a.put(x, y, "forange", 0)
    for q in range(1, n):
        a.put(x + q, y, "fdart", 1 if q > 1 else 0)


def grip(a, x, y):
    """The grip her fist closes round: 4 px wide, leaning back, a grey inset. x, y = its upper front corner."""
    P(a, [(x, y), (x + 3, y), (x + 5, y + 7), (x + 2, y + 7)], "fgrip", 1)
    L(a, [(x, y), (x + 2, y + 7)], "fgrip", 0), L(a, [(x + 3, y), (x + 5, y + 7)], "fgrip", 2)
    L(a, [(x + 2, y + 2), (x + 3, y + 5)], "fslide", 1)


def trigger(a, x, y):
    """The guard and the trigger in front of a grip that begins at x + 5. x, y = where the guard leaves the shell."""
    L(a, [(x, y), (x, y + 2), (x + 1, y + 3), (x + 5, y + 3)], "fgrip", 0), L(a, [(x + 3, y), (x + 3, y + 1)], "forange", 1)


def pistol(a, turn=0):
    """turn = how far the drum is between two chambers, 0-2 thirds. The drum sits in a window of a long boxy frame; a white band runs along the top and down across the side, a grey slide on the back."""
    R(a, [2, 4, 3, 7], "forange", 1), a.put(2, 4, "forange", 0), a.put(3, 4, "forange", 0), a.put(3, 11, "forange", 1)
    body(a, [(4, 3), (20, 3), (29, 6), (29, 8), (23, 10), (19, 12), (4, 12)], low=2)
    R(a, [5, 4, 13, 10], "fgrip", 3)                                                    # the window
    for y in range(4, 11):                                                              # the drum, darts looking out of its front
        for x in range(7, 13):
            k = (y - 4 - turn) % 3                                                      # a chamber: its lit back, its side, the groove to the next
            a.put(x, y, "forange", 3 if x < 9 and k == 2 else 2 if x == 12 else 0 if k == 0 else 1)
        if (y - 4 - turn) % 3 < 2:
            a.put(6, y, "fdart", (y - 4 - turn) % 3)
    L(a, [(5, 4), (5, 10)], "fslide", 1)
    L(a, [(5, 3), (16, 3)], "fwhite", 0), P(a, [(15, 3), (18, 3), (22, 9), (19, 9)], "fwhite", 1), L(a, [(15, 3), (19, 9)], "fwhite", 0)
    L(a, [(15, 7), (16, 7)], "forange", 0), L(a, [(15, 8), (16, 8)], "forange", 1)      # the latch
    P(a, [(19, 2), (29, 2), (30, 3), (30, 5), (21, 5)], "fslide", 1), L(a, [(19, 2), (29, 2)], "fslide", 0), L(a, [(21, 5), (30, 5)], "fslide", 2), L(a, [(24, 4), (27, 4)], "fslide", 3)      # the slide
    for x in (21, 24, 27):
        a.put(x, 1, "fslide", 0)
    trigger(a, 18, 12), grip(a, 23, 9)


def burst(a):
    """A slotted shroud under a white band, a black and orange foregrip, a big orange magazine, a stock on an orange strut."""
    R(a, [2, 1, 3, 2], "forange", 0), tube(a, 2, 5, 3, 8, "forange")
    body(a, [(5, 3), (20, 3), (20, 8), (5, 8)], low=2)                                    # the shroud
    L(a, [(6, 4), (18, 4)], "fwhite", 0), L(a, [(6, 5), (17, 5)], "fwhite", 1)
    for x in (7, 11, 15):
        L(a, [(x, 7), (x + 2, 7)], "fblue", 3), a.put(x + 1, 5, "fgrip", 3)
    for x in range(6, 38, 3):                                                           # the toothed top
        a.put(x, 2 if x < 20 else 1, "fblue", 1)
    L(a, [(8, 9), (14, 9)], "forange", 0), R(a, [10, 10, 12, 15], "forange", 1), L(a, [(10, 10), (10, 15)], "forange", 0), L(a, [(12, 11), (12, 14)], "fgrip", 1)      # the foregrip
    body(a, [(20, 2), (38, 2), (40, 3), (40, 6), (33, 7), (31, 10), (20, 10)], low=2)     # the receiver
    L(a, [(20, 3), (20, 9)], "fblue", 3), L(a, [(30, 3), (30, 6)], "fblue", 3)
    L(a, [(21, 4), (28, 4)], "fwhite", 0), L(a, [(21, 5), (27, 5)], "fwhite", 1)
    for x in (23, 25, 27):                                                              # three bars
        a.put(x, 6, "fgrip", 1)
    P(a, [(21, 7), (29, 7), (32, 10), (21, 10)], "fwhite", 1), L(a, [(21, 7), (29, 7)], "fwhite", 0), L(a, [(21, 10), (32, 10)], "fwhite", 2), L(a, [(22, 9), (28, 9)], "fblue", 1), L(a, [(22, 8), (27, 8)], "fblue", 0)
    for y in range(11, 20):                                                             # the magazine
        for x in range(23, 29):
            a.put(x, y, "forange", 0 if x == 23 or (y in (14, 17) and x < 28) else 2 if x == 28 else 1)
    P(a, [(36, 3), (41, 2), (42, 6), (37, 7)], "fgrip", 1), L(a, [(36, 3), (41, 2)], "fgrip", 0), a.put(39, 4, "fgrip", 3), a.put(41, 4, "fgrip", 3), L(a, [(37, 4), (37, 5)], "forange", 1)
    L(a, [(42, 4), (47, 4)], "fslide", 0), L(a, [(42, 5), (48, 5)], "fblue", 1), L(a, [(42, 6), (48, 6)], "fblue", 2)      # the stock
    L(a, [(47, 6), (47, 9)], "fblue", 0), L(a, [(48, 6), (48, 9)], "fblue", 1), L(a, [(49, 3), (49, 10)], "fgrip", 1), a.put(49, 3, "fgrip", 0)
    L(a, [(42, 7), (43, 8), (46, 9)], "forange", 1)
    trigger(a, 30, 11), grip(a, 35, 8)


def dmr(a):
    """The long one: a second blaster hangs under the front, an orange slide shows in the slots, a scope over a carrying bar, a hooked black stock."""
    tube(a, 2, 5, 9, 13, "forange"), a.put(3, 11, "forange", 3)
    body(a, [(5, 8), (44, 8), (44, 14), (5, 14)], low=2)                                  # the front half
    for x in (8, 15, 22, 29, 36):                                                         # the orange slide in its slots
        L(a, [(x, 12), (x + 4, 12)], "forange", 1), L(a, [(x, 11), (x + 4, 11)], "forange", 0)
    L(a, [(17, 9), (36, 9)], "fwhite", 0), L(a, [(17, 10), (35, 10)], "fwhite", 1)
    for x in (8, 10, 12):
        a.put(x, 9, "fblue", 3)
    P(a, [(4, 14), (12, 14), (12, 16), (10, 17), (5, 17)], "fgrip", 1), L(a, [(4, 14), (12, 14)], "fgrip", 0)      # the folded bipod
    P(a, [(21, 15), (26, 15), (25, 21), (22, 21)], "forange", 1), L(a, [(21, 15), (26, 15)], "forange", 0), L(a, [(22, 17), (22, 21)], "forange", 0), L(a, [(24, 17), (24, 20)], "fgrip", 1), L(a, [(19, 15), (19, 16)], "forange", 1)      # the lower one's own grip
    body(a, [(43, 6), (80, 6), (83, 8), (83, 13), (80, 15), (43, 15)], low=2)             # the receiver
    L(a, [(43, 7), (43, 14)], "fblue", 3), L(a, [(46, 6), (68, 6)], "forange", 1), L(a, [(69, 8), (69, 13)], "fblue", 3)
    for x in (46, 49, 52):
        a.put(x + 1, 9, "fblue", 3), a.put(x, 10, "fblue", 3), a.put(x, 11, "fblue", 3)
    P(a, [(55, 9), (67, 9), (67, 11), (56, 11)], "fwhite", 1), L(a, [(55, 9), (67, 9)], "fwhite", 0), L(a, [(59, 10), (63, 10)], "fgrip", 1)
    P(a, [(45, 14), (57, 14), (55, 17), (47, 17)], "fgrip", 1), L(a, [(45, 14), (57, 14)], "fgrip", 0)      # the hand rest
    P(a, [(60, 16), (66, 16), (65, 21), (59, 21)], "forange", 1), L(a, [(60, 16), (59, 21)], "forange", 0), L(a, [(60, 18), (64, 18)], "forange", 0), L(a, [(66, 16), (65, 21)], "forange", 2)
    R(a, [71, 9, 73, 11], "forange", 1), L(a, [(71, 9), (73, 9)], "forange", 0)           # the bolt's knob
    L(a, [(54, 5), (72, 5)], "fgrip", 0)                                                 # the bar, and the scope on it
    tube(a, 59, 69, 2, 4, "fblue"), R(a, [56, 1, 59, 4], "forange", 1), L(a, [(56, 1), (59, 1)], "forange", 0), L(a, [(56, 2), (56, 3)], "fclear", 0), R(a, [69, 1, 71, 4], "forange", 1), L(a, [(69, 1), (71, 1)], "forange", 0), a.put(64, 1, "forange", 1), a.put(65, 1, "forange", 1)
    P(a, [(83, 7), (91, 6), (91, 15), (88, 15), (87, 12), (83, 12)], "fgrip", 1), L(a, [(83, 7), (91, 6)], "fgrip", 0), L(a, [(83, 12), (87, 12), (88, 15)], "fgrip", 2), L(a, [(90, 8), (90, 13)], "fgrip", 3)      # the stock, hooking down
    L(a, [(84, 8), (88, 8)], "forange", 0), L(a, [(84, 9), (88, 9)], "forange", 1)
    trigger(a, 72, 16), grip(a, 77, 15)


def shotgun(a, back=0):
    """back = how far the pump is racked, 0-5. A toothed rail, a white tube under the barrel with an orange pump on it, white collars, a silver port. (The real one is mostly orange.)"""
    for x in range(5, 20):
        a.put(x, 2, "fblue", 1)
        if x % 2:
            a.put(x, 1, "fblue", 1)
    tube(a, 2, 5, 2, 7, "forange"), a.put(3, 5, "forange", 3)
    tube(a, 5, 28, 8, 10, "fwhite")                                                     # the tube
    body(a, [(5, 3), (30, 3), (30, 7), (5, 7)], low=1)
    R(a, [5, 3, 6, 11], "fblue", 1), L(a, [(5, 4), (5, 11)], "fblue", 0)                 # the front post
    q = back
    P(a, [(10 + q, 7), (20 + q, 7), (21 + q, 8), (21 + q, 11), (10 + q, 11)], "forange", 1), L(a, [(10 + q, 7), (20 + q, 7)], "forange", 0), L(a, [(21 + q, 8), (21 + q, 11)], "forange", 2)      # the pump
    for x in (12, 15, 18):                                                              # three white chevrons
        a.put(x + q + 1, 8, "fwhite", 0), a.put(x + q, 9, "fwhite", 0), a.put(x + q + 1, 10, "fwhite", 0)
    body(a, [(30, 3), (46, 3), (46, 11), (30, 11)], low=2)                                # the receiver
    P(a, [(25, 3), (30, 3), (30, 11), (28, 11), (28, 8), (25, 7)], "fwhite", 1), L(a, [(25, 3), (30, 3)], "fwhite", 0), L(a, [(30, 4), (30, 11)], "fwhite", 2)      # the collar
    R(a, [33, 5, 40, 8], "fgrip", 3), L(a, [(34, 6), (39, 6)], "fslide", 0), L(a, [(34, 7), (39, 7)], "fslide", 1), L(a, [(33, 6), (33, 7)], "forange", 1)      # the port
    a.put(43, 5, "fgrip", 3), a.put(33, 10, "fslide", 0)
    R(a, [46, 3, 49, 10], "fwhite", 1), L(a, [(46, 3), (49, 3)], "fwhite", 0), L(a, [(46, 10), (49, 10)], "fwhite", 2)
    body(a, [(50, 2), (55, 2), (55, 12), (53, 12), (53, 11), (50, 11)], low=1), L(a, [(50, 3), (50, 10)], "fblue", 3)      # the stock
    L(a, [(52, 5), (52, 6)], "forange", 1), L(a, [(54, 5), (54, 6)], "forange", 1), L(a, [(56, 2), (56, 12)], "fgrip", 1), a.put(56, 2, "fgrip", 0)
    trigger(a, 37, 12), grip(a, 42, 11)


NEW = {"w_foam_pistol": (pistol, (33, 19), (25, 12)), "w_foam_burst": (burst, (52, 22), (37, 11)), "w_foam_dmr": (dmr, (94, 25), (79, 18)),
       "w_foam_shotgun": (shotgun, (59, 21), (44, 14))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, fist = NEW[id_]
    return (id_, label, fn, size, fist, tilt)


# What moves when a shot leaves: the steps of its drawing, one after the other, once, and how fast. After the last it rests as drawn.
ACTS = {"w_foam_pistol": ([1, 1, 2, 2], 24), "w_foam_shotgun": ([0, 2, 4, 5, 5, 5, 3, 1], 30)}


def act_file(id_):
    return f"wieldpart_{id_[2:]}_act_00.png"


def acts(id_):
    """The sheet of its moving part: whole pictures of the gun, each the size of its own, from left to right."""
    fn, size, fist = NEW[id_]
    return np.concatenate([lf.weapon((id_, "", lambda a, n=n: fn(a, n), size, fist, 0))[0] for n in ACTS[id_][0]], axis=1)


def write(out_dir):
    for id_ in ACTS:
        Image.fromarray(acts(id_), "RGBA").save(os.path.join(out_dir, act_file(id_)))
