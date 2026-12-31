"""The four foam blasters drawn again (2027-01-01) after the user's own pictures: the revolver, the marksman's rifle, the burst rifle and the pump
shotgun. No maker's marks.
All four wear the burst rifle's colours (the user's wish): blue body, white panels, black grips with a grey inset, orange only on working parts. Muzzle left (the pictures mirrored); the game fires along the bore row (BORE). Sized against her body: the revolver a
handgun, the marksman's rifle about as long as she is tall. Drawing only so far: lily_finds has its own older ones.
"""
import os
import sys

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

BORE = {"w_foam_pistol": 7, "w_foam_burst": 8, "w_foam_dmr": 14, "w_foam_shotgun": 6}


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


def pistol(a):
    """The drum sits in a window of a long boxy frame; a white band runs along the top and down across the side, a grey slide on the back."""
    tube(a, 2, 5, 5, 9, "forange", True), R(a, [3, 15, 5, 16], "forange", 1)
    body(a, [(5, 3), (28, 3), (42, 8), (42, 11), (34, 13), (28, 14), (25, 18), (5, 18)])
    R(a, [6, 5, 19, 15], "fgrip", 3)                                                    # the window
    for y in range(5, 16):                                                              # the drum, darts looking out of its front
        for x in range(9, 19):
            if y in (5, 15) and x in (9, 18):
                continue
            a.put(x, y, "forange", 3 if x < 13 and y in (8, 12) else 0 if y in (6, 9) and x < 17 else 2 if y > 13 or x > 16 else 1)
    for y in (6, 7, 10, 11, 14):
        a.put(8, y, "fdart", 0 if y in (6, 10) else 1), a.put(7, y, "fdart", 1)
    L(a, [(6, 5), (6, 15)], "fslide", 1)
    L(a, [(6, 3), (24, 3)], "fwhite", 0), L(a, [(7, 4), (23, 4)], "fwhite", 2)
    P(a, [(21, 3), (26, 3), (32, 12), (28, 13)], "fwhite", 1), L(a, [(21, 3), (28, 13)], "fwhite", 0)
    L(a, [(21, 9), (23, 9)], "forange", 0), L(a, [(21, 10), (23, 10)], "forange", 1)    # the latch
    L(a, [(8, 17), (18, 17)], "fgrip", 3), L(a, [(10, 17), (16, 17)], "fwhite", 2)      # the name plate, blank
    P(a, [(26, 2), (42, 2), (43, 4), (43, 7), (30, 7)], "fslide", 1)                    # the slide
    L(a, [(27, 2), (42, 2)], "fslide", 0), L(a, [(31, 7), (43, 7)], "fslide", 2), L(a, [(33, 5), (36, 5), (37, 4), (41, 4)], "fslide", 3)
    for x in (29, 33, 37, 41):
        a.put(x, 1, "fslide", 0)
    P(a, [(32, 12), (41, 11), (41, 16), (44, 26), (37, 26), (33, 18)], "fgrip", 1)      # the grip with its white cheek
    L(a, [(32, 13), (33, 18), (37, 25)], "fgrip", 0), L(a, [(41, 12), (41, 16), (44, 25)], "fgrip", 2)
    P(a, [(36, 15), (39, 15), (41, 23), (38, 23)], "fslide", 1), a.put(38, 18, "fgrip", 2), a.put(39, 20, "fgrip", 2), a.put(39, 19, "fgrip", 2)
    L(a, [(37, 26), (44, 26)], "fslide", 2)
    L(a, [(26, 18), (27, 20), (34, 20)], "fgrip", 0), R(a, [29, 14, 30, 17], "forange", 1), L(a, [(30, 14), (30, 17)], "forange", 2)


def burst(a):
    """A slotted shroud under a white band, a black and orange foregrip, a big see-through orange magazine, a stock on an orange strut."""
    P(a, [(3, 1), (6, 1), (6, 4), (3, 4)], "forange", 1), a.put(3, 1, "forange", 0), a.put(4, 1, "forange", 0), a.put(4, 3, "forange", 3)
    tube(a, 2, 7, 4, 11, "forange", True), L(a, [(6, 5), (6, 10)], "forange", 2)
    body(a, [(7, 4), (28, 3), (28, 12), (7, 12)])                                        # the shroud
    P(a, [(7, 5), (26, 4), (24, 6), (7, 7)], "fwhite", 1), L(a, [(7, 5), (26, 4)], "fwhite", 0)
    for x in (10, 14, 18, 22):
        L(a, [(x, 6), (x + 1, 6)], "fgrip", 3)
    for y in (8, 10):
        for x in (10, 16, 22):
            L(a, [(x, y), (x + 3, y)], "fblue", 3)
    for x in range(8, 40, 4):                                                           # the toothed top
        L(a, [(x, 3 if x < 28 else 2), (x + 1, 3 if x < 28 else 2)], "fblue", 1)
    P(a, [(10, 13), (21, 13), (21, 14), (17, 16), (12, 16)], "forange", 1), L(a, [(10, 13), (21, 13)], "forange", 0)
    for y in range(15, 25):
        for x in range(13, 18):
            a.put(x, y, "forange" if x < 15 or y > 22 else "fgrip", 0 if x == 13 else 1 if x < 17 else 2)
    body(a, [(28, 2), (54, 2), (57, 4), (57, 9), (44, 10), (42, 15), (28, 15)])          # the receiver
    L(a, [(28, 3), (28, 14)], "fblue", 3), L(a, [(41, 3), (41, 8)], "fblue", 3)
    P(a, [(29, 4), (39, 4), (37, 6), (29, 6)], "fwhite", 1), L(a, [(29, 4), (39, 4)], "fwhite", 0)
    for x in (31, 34, 37):                                                              # three slanted bars
        a.put(x + 1, 7, "fgrip", 1), a.put(x, 8, "fgrip", 1), a.put(x + 1, 8, "fgrip", 1)
    P(a, [(29, 10), (42, 10), (45, 14), (45, 15), (41, 16), (29, 16)], "fwhite", 1), L(a, [(29, 10), (42, 10)], "fwhite", 0), L(a, [(29, 16), (41, 16)], "fwhite", 2)
    P(a, [(30, 12), (39, 12), (41, 14), (30, 14)], "fblue", 1), L(a, [(30, 12), (39, 12)], "fblue", 0)
    R(a, [29, 13, 29, 15], "forange", 1), L(a, [(43, 11), (44, 11)], "forange", 1)
    for y in range(17, 29):                                                             # the magazine: orange, see-through, the darts a shadow in it
        for x in range(32, 41):
            a.put(x, y, "forange", 0 if x == 32 or (y in (20, 24) and x < 39) else 2 if x == 40 or (y in (19, 23, 27) and x < 39) else 1)
    L(a, [(31, 28), (40, 28)], "forange", 2)
    P(a, [(52, 4), (59, 3), (60, 8), (54, 9)], "fgrip", 1), L(a, [(53, 4), (59, 3)], "fgrip", 0)      # the vented collar
    for x, y in ((55, 6), (57, 6), (56, 7), (58, 7)):
        a.put(x, y, "fgrip", 3)
    L(a, [(53, 6), (53, 8)], "forange", 1)
    P(a, [(48, 10), (55, 10), (55, 14), (58, 24), (52, 24), (49, 17)], "fgrip", 1), L(a, [(48, 11), (49, 17), (52, 23)], "fgrip", 0), L(a, [(55, 14), (58, 23)], "fgrip", 2)      # the grip
    P(a, [(52, 14), (54, 14), (56, 20), (54, 21)], "fslide", 1)
    L(a, [(43, 17), (44, 19), (49, 19)], "fgrip", 0), R(a, [46, 12, 47, 16], "forange", 1), L(a, [(47, 12), (47, 16)], "forange", 2)
    body(a, [(60, 5), (71, 6), (71, 10), (60, 9)], low=1), L(a, [(62, 6), (69, 6)], "fslide", 0), L(a, [(61, 9), (63, 7)], "fwhite", 1)      # the stock
    R(a, [69, 9, 71, 20], "fblue", 1), L(a, [(69, 10), (69, 20)], "fblue", 0)
    L(a, [(59, 10), (68, 18)], "forange", 1), L(a, [(59, 11), (68, 19)], "forange", 2)
    R(a, [72, 5, 72, 20], "fgrip", 1)


def dmr(a):
    """The long one: a second blaster hangs under the front, orange slides show in the slots, a scope over a carrying bar, a hooked black stock."""
    tube(a, 2, 6, 11, 16, "forange", True), a.put(4, 13, "forange", 3), a.put(4, 14, "forange", 3)
    body(a, [(6, 10), (40, 10), (40, 19), (6, 19)], low=2)                                # the front half
    R(a, [9, 15, 37, 16], "forange", 1), L(a, [(9, 15), (37, 15)], "forange", 0)         # the orange slide in its slot
    for x in (15, 22, 29):
        R(a, [x, 15, x + 1, 16], "fblue", 1)
    P(a, [(18, 11), (34, 11), (32, 13), (18, 13)], "fwhite", 1), L(a, [(18, 11), (34, 11)], "fwhite", 0)
    for x in (9, 12, 15):
        L(a, [(x + 1, 12), (x, 13)], "fblue", 3)
    P(a, [(5, 18), (14, 18), (15, 20), (13, 23), (6, 23)], "fgrip", 1), L(a, [(5, 18), (14, 18)], "fgrip", 0), L(a, [(6, 23), (13, 23)], "fgrip", 2), L(a, [(8, 21), (11, 21)], "fgrip", 3)      # the folded bipod
    P(a, [(26, 20), (33, 20), (32, 23), (31, 28), (26, 28), (27, 23)], "forange", 1), L(a, [(26, 20), (33, 20)], "forange", 0), L(a, [(26, 24), (26, 28)], "forange", 0), R(a, [29, 23, 31, 27], "fgrip", 1), L(a, [(31, 23), (31, 27)], "fgrip", 2)      # the lower one's own grip
    L(a, [(24, 20), (24, 22)], "forange", 1)
    body(a, [(39, 8), (84, 8), (88, 10), (88, 17), (82, 20), (39, 20)])                   # the receiver
    L(a, [(39, 9), (39, 19)], "fblue", 3), L(a, [(42, 8), (68, 8)], "forange", 1), L(a, [(68, 10), (68, 18)], "fblue", 3)
    for x in (42, 45, 48):
        L(a, [(x + 1, 11), (x, 13)], "fblue", 3)
    P(a, [(51, 11), (66, 11), (66, 14), (53, 14)], "fwhite", 1), L(a, [(51, 11), (66, 11)], "fwhite", 0), L(a, [(53, 14), (66, 14)], "fwhite", 2), L(a, [(56, 12), (62, 12)], "fgrip", 1)
    P(a, [(41, 18), (57, 18), (55, 22), (44, 22)], "fgrip", 1), L(a, [(41, 18), (57, 18)], "fgrip", 0), L(a, [(44, 22), (55, 22)], "fgrip", 2)      # the hand rest
    P(a, [(59, 21), (67, 21), (66, 27), (58, 27)], "forange", 1), L(a, [(59, 21), (58, 27)], "forange", 0), L(a, [(67, 21), (66, 27)], "forange", 2), L(a, [(60, 23), (64, 23)], "forange", 3), L(a, [(60, 25), (64, 25)], "forange", 3)
    R(a, [71, 11, 74, 14], "forange", 1), L(a, [(71, 11), (74, 11)], "forange", 0), L(a, [(71, 14), (74, 14)], "forange", 2)      # the bolt's knob
    L(a, [(50, 7), (52, 6), (72, 6), (74, 7)], "fgrip", 1)                                # the bar, and the scope on it
    tube(a, 55, 70, 2, 5, "fblue"), tube(a, 51, 56, 1, 6, "forange", True), tube(a, 69, 72, 1, 5, "forange", True), R(a, [62, 1, 64, 2], "forange", 1), L(a, [(51, 2), (51, 5)], "fclear", 0)
    P(a, [(78, 19), (85, 18), (86, 22), (88, 30), (82, 30), (79, 24)], "fgrip", 1), L(a, [(78, 20), (79, 24), (82, 29)], "fgrip", 0), L(a, [(86, 22), (88, 29)], "fgrip", 2)      # the grip
    P(a, [(82, 21), (84, 21), (86, 27), (84, 28)], "fslide", 1)
    L(a, [(71, 21), (72, 25), (79, 25)], "fgrip", 0), R(a, [75, 21, 76, 23], "forange", 1), L(a, [(76, 21), (76, 23)], "forange", 2)
    P(a, [(87, 9), (104, 7), (105, 8), (105, 25), (100, 25), (98, 17), (88, 17)], "fgrip", 1)      # the stock, hooking down
    L(a, [(87, 9), (104, 7)], "fgrip", 0), L(a, [(88, 17), (98, 17), (100, 25)], "fgrip", 2), L(a, [(105, 9), (105, 24)], "fgrip", 2), L(a, [(101, 11), (101, 21)], "fgrip", 3)
    R(a, [90, 10, 98, 12], "forange", 1), L(a, [(90, 10), (98, 10)], "forange", 0), L(a, [(90, 12), (98, 12)], "forange", 2)


def shotgun(a):
    """A toothed rail, a white tube under the barrel with an orange pump on it, white collars, a silver port. (The real one is mostly orange.)"""
    for x in range(5, 26):
        a.put(x, 2, "fblue", 1)
        if x % 2:
            a.put(x, 1, "fblue", 1)
    tube(a, 2, 6, 3, 9, "forange", True), a.put(3, 6, "forange", 3)
    tube(a, 6, 38, 10, 13, "fwhite")                                                    # the tube
    body(a, [(6, 3), (38, 3), (38, 8), (6, 8)], low=2), L(a, [(7, 9), (37, 9)], "fslide", 2)
    R(a, [6, 3, 8, 15], "fblue", 1), L(a, [(6, 4), (6, 15)], "fblue", 0), L(a, [(8, 9), (8, 15)], "fblue", 2)      # the front post
    P(a, [(13, 9), (24, 9), (26, 10), (26, 15), (13, 15)], "forange", 1), L(a, [(13, 9), (24, 9)], "forange", 0), L(a, [(13, 15), (26, 15)], "forange", 2), L(a, [(26, 11), (26, 15)], "forange", 2)      # the pump
    for x in (14, 18, 22):                                                              # three white chevrons
        for y, q in ((10, 2), (11, 1), (12, 0), (13, 1), (14, 2)):
            a.put(x + q, y, "fwhite", 0)
    body(a, [(38, 3), (60, 3), (60, 15), (38, 15)])                                      # the receiver
    P(a, [(31, 3), (39, 3), (39, 15), (36, 15), (36, 10), (31, 9)], "fwhite", 1), L(a, [(31, 3), (39, 3)], "fwhite", 0), L(a, [(39, 4), (39, 15)], "fwhite", 2)      # the collar
    R(a, [42, 5, 51, 10], "fgrip", 3), tube(a, 44, 51, 6, 8, "fslide"), R(a, [42, 7, 43, 9], "forange", 1), L(a, [(44, 9), (51, 9)], "fslide", 2)      # the port
    a.put(42, 13, "fslide", 0), a.put(55, 12, "fslide", 0), a.put(55, 6, "fgrip", 3), a.put(58, 5, "fgrip", 3)
    P(a, [(60, 3), (65, 3), (65, 14), (60, 14)], "fwhite", 1), L(a, [(60, 3), (65, 3)], "fwhite", 0), L(a, [(60, 14), (65, 14)], "fwhite", 2)
    body(a, [(66, 2), (76, 2), (76, 20), (73, 20), (73, 14), (66, 14)], low=2), L(a, [(66, 3), (66, 13)], "fblue", 3), L(a, [(73, 15), (73, 20)], "fblue", 2)      # the stock
    R(a, [69, 5, 70, 7], "forange", 1), R(a, [72, 5, 73, 7], "forange", 1), a.put(69, 5, "forange", 0), a.put(72, 5, "forange", 0)
    R(a, [77, 2, 77, 20], "fgrip", 1)
    P(a, [(54, 14), (61, 14), (61, 17), (64, 26), (58, 26), (56, 19)], "fgrip", 1), L(a, [(55, 16), (56, 19), (58, 25)], "fgrip", 0), L(a, [(61, 17), (64, 26)], "fgrip", 2)      # the grip
    P(a, [(58, 17), (60, 17), (62, 23), (60, 24)], "fslide", 1)
    L(a, [(47, 16), (48, 19), (49, 20), (56, 20)], "fgrip", 0), R(a, [52, 16, 52, 18], "forange", 1)


NEW = {"w_foam_pistol": (pistol, (47, 29), (36, 17)), "w_foam_burst": (burst, (75, 31), (52, 16)), "w_foam_dmr": (dmr, (108, 33), (82, 23)),
       "w_foam_shotgun": (shotgun, (80, 29), (59, 18))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, fist = NEW[id_]
    return (id_, label, fn, size, fist, tilt)
