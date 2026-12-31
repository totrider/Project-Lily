"""The four foam blasters drawn again (2026-12-31): moulded toy shells instead of flat boxes. A shell is rounded (tube), sits on a darker frame,
has seams, screws and vents, and the darts in it are the ones that fly (dark blue foam, orange tip). Original toys, no maker's mark. Muzzle left;
the game fires along the bore row (BORE). Drawing only so far: lily_finds has its own older ones.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_keys import lit

lf.M.update({                                                                           # light, base, shade, line
    "fblue": ("8cc8ff", "3c8cf0", "2260c4", "12285c"),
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

BORE = {"w_foam_pistol": 13, "w_foam_burst": 15, "w_foam_dmr": 16, "w_foam_shotgun": 14}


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


def dart(a, x, y, n=6):
    """A dart lying in the gun: orange tip, dark blue foam."""
    a.put(x, y, "forange", 0), a.put(x, y + 1, "forange", 1)
    for q in range(1, n):
        a.put(x + q, y, "fdart", 0), a.put(x + q, y + 1, "fdart", 1)


def screw(a, x, y, mat="fgrey"):
    a.put(x, y, mat, 0), a.put(x + 1, y, mat, 2)


def rail(a, x0, x1, y):
    """A toothed rail on top of the shell."""
    for x in range(x0, x1 + 1):
        a.put(x, y, "fgrey", 1), a.put(x, y + 1, "fgrey", 2)
        if (x - x0) % 4 < 2:
            a.put(x, y - 1, "fgrey", 0)


def grip(a, x, y, h=10):
    """The pistol grip: leaning back, a finger groove in front, ribs, an orange foot. x, y = its upper left corner."""
    P(a, [(x, y), (x + 8, y), (x + 9, y + 4), (x + 11, y + h), (x + 3, y + h), (x + 1, y + 6), (x + 1, y + 4)], "fgrip", 1)
    L(a, [(x + 1, y + 1), (x + 1, y + 4), (x + 3, y + h - 1)], "fgrip", 0)
    L(a, [(x + 8, y + 1), (x + 9, y + 4), (x + 11, y + h)], "fgrip", 2)
    for q in range(3, h - 1, 2):
        L(a, [(x + 4 + q // 4, y + q), (x + 7 + q // 4, y + q)], "fgrip", 2 if q % 4 == 1 else 3)
    L(a, [(x + 3, y + h), (x + 11, y + h)], "forange", 1), L(a, [(x + 3, y + h + 1), (x + 11, y + h + 1)], "forange", 2)


def trigger(a, x, y):
    """A guard loop with an orange trigger in it; it ends at the grip. x, y = where it leaves the shell in front."""
    L(a, [(x, y), (x + 1, y + 4), (x + 3, y + 5), (x + 7, y + 5)], "fgrey", 1)
    L(a, [(x + 5, y), (x + 4, y + 2), (x + 4, y + 3)], "forange", 1)


def pistol(a):
    """A revolver: a big fluted drum with a dart in every chamber, a stubby barrel under a white rib, a spur of a hammer."""
    B = BORE["w_foam_pistol"]
    tube(a, 6, 18, B - 3, B + 3, "fblue")
    tube(a, 9, 18, B + 4, B + 6, "fnavy"), a.put(9, B + 6, "fnavy", 3)
    tube(a, 2, 7, B - 4, B + 4, "forange", True), L(a, [(6, B - 3), (6, B + 3)], "forange", 2)
    tube(a, 8, 18, B - 6, B - 4, "fwhite")
    for x in (11, 15):
        a.put(x, B - 5, "fgrey", 2), a.put(x + 1, B - 5, "fgrey", 2)
    L(a, [(8, B - 7), (10, B - 7)], "forange", 0)
    tube(a, 16, 36, B - 10, B - 7, "fblue")                                             # the strap over the drum
    tube(a, 17, 36, B + 6, B + 8, "fnavy")
    for k in range(3):                                                                  # the drum: three chambers face us, it bulges past the frame
        y = B - 9 + 6 * k
        for x in range(18, 34):
            edge = x in (18, 33)
            for q in range(6):
                if not (edge and (k, q) in ((0, 0), (0, 1), (2, 4), (2, 5))) and not (x in (19, 32) and (k, q) in ((0, 0), (2, 5))):
                    a.put(x, y + q, "forange", (0, 0 if x < 20 else 1, 1, 1, 2, 3 if k < 2 else 2)[q] if x < 31 else 2)
        R(a, [21, y + 2, 29, y + 3], "forange", 3), dart(a, 21, y + 2, 8)
    body(a, [(35, B - 9), (39, B - 9), (45, B - 3), (47, B + 1), (47, B + 6), (45, B + 8), (35, B + 8)])                                       # the frame
    L(a, [(47, B + 1), (47, B + 6)], "fblue", 2), L(a, [(35, B - 7), (35, B + 7)], "fblue", 3)
    P(a, [(37, B - 5), (40, B - 5), (44, B - 1), (44, B + 3), (40, B + 3)], "fwhite", 1), L(a, [(37, B - 5), (40, B - 5)], "fwhite", 0), L(a, [(40, B + 3), (44, B + 3)], "fwhite", 2)
    screw(a, 37, B + 5), screw(a, 44, B + 6), a.put(41, B, "forange", 1), a.put(42, B, "forange", 1), a.put(41, B + 1, "forange", 2), a.put(42, B + 1, "forange", 2)
    P(a, [(40, B - 9), (42, B - 11), (45, B - 11), (44, B - 8), (43, B - 6)], "forange", 1), L(a, [(42, B - 11), (45, B - 11)], "forange", 0), L(a, [(43, B - 7), (44, B - 8)], "forange", 2)      # the hammer
    trigger(a, 33, B + 9), grip(a, 39, B + 8)


def burst(a):
    """A burst rifle: a vented shroud over an orange barrel, a small sight on a rail, a clear curved magazine full of darts, a skeleton stock."""
    B = BORE["w_foam_burst"]
    tube(a, 2, 9, B - 4, B + 4, "forange", True)
    for x in (4, 7):
        L(a, [(x, B - 1), (x, B + 1)], "forange", 3)
    tube(a, 9, 14, B - 2, B + 2, "forange")
    P(a, [(12, B - 3), (15, B - 6), (42, B - 6), (42, B + 6), (17, B + 6), (12, B + 2)], "fblue", 1)                             # the shroud
    L(a, [(14, B - 4), (15, B - 5), (42, B - 5)], "fblue", 0), L(a, [(14, B + 2), (42, B + 2)], "fblue", 2)
    for x in range(17, 38, 6):                                                          # slanted vents: the barrel glows orange behind them
        for q in range(3):
            L(a, [(x + 2 - q, B - 2 + q), (x + 5 - q, B - 2 + q)], "forange", (3, 1, 2)[q])
    P(a, [(14, B + 3), (42, B + 3), (42, B + 6), (17, B + 6)], "fwhite", 1), L(a, [(14, B + 3), (42, B + 3)], "fwhite", 0), L(a, [(17, B + 6), (42, B + 6)], "fwhite", 2)
    P(a, [(26, B + 7), (33, B + 7), (31, B + 16), (26, B + 16)], "forange", 1)                                                    # the foregrip
    L(a, [(26, B + 7), (26, B + 16)], "forange", 0), L(a, [(33, B + 7), (31, B + 16)], "forange", 2)
    for y in range(B + 9, B + 15, 2):
        L(a, [(27, y), (30, y)], "forange", 2)
    body(a, [(41, B - 8), (63, B - 8), (68, B - 5), (68, B + 5), (64, B + 7), (41, B + 7)])                                       # the body
    L(a, [(41, B - 7), (41, B + 6)], "fblue", 3), L(a, [(44, B - 5), (44, B + 2), (49, B + 5), (62, B + 5)], "fblue", 3)
    P(a, [(45, B - 4), (57, B - 4), (63, B + 1), (63, B + 3), (51, B + 3)], "fwhite", 1), L(a, [(45, B - 4), (57, B - 4)], "fwhite", 0), L(a, [(51, B + 3), (63, B + 3)], "fwhite", 2)
    for q in range(3):                                                                  # three bars for three darts
        for y in range(3):
            a.put(50 + 4 * q + y, B - 2 + y, "forange", 1), a.put(51 + 4 * q + y, B - 2 + y, "forange", 2 if y == 2 else 1)
    screw(a, 43, B + 5), screw(a, 65, B + 3), L(a, [(60, B - 5), (65, B - 5)], "forange", 1), L(a, [(60, B - 4), (64, B - 4)], "forange", 2)
    rail(a, 16, 60, B - 8)
    P(a, [(43, B - 14), (54, B - 14), (56, B - 12), (56, B - 10), (43, B - 10)], "fgrey", 1), L(a, [(43, B - 14), (54, B - 14)], "fgrey", 0)
    R(a, [42, B - 14, 43, B - 11], "forange", 0), L(a, [(47, B - 12), (51, B - 12)], "fgrey", 3), a.put(20, B - 10, "forange", 0), a.put(20, B - 11, "forange", 0), a.put(21, B - 10, "forange", 2)
    for y in range(12):                                                                 # the magazine: clear, bending forward, darts lying in it
        x = 46 - (y * y) // 40
        for q in range(10):
            a.put(x + q, B + 8 + y, "fclear", 0 if q == 0 else 2 if q == 9 else 1)
        if y % 3 == 1:
            dart(a, x + 2, B + 8 + y, 6)
    R(a, [42, B + 20, 53, B + 21], "forange", 1), L(a, [(42, B + 21), (53, B + 21)], "forange", 2)
    tube(a, 68, 76, B - 3, B, "fnavy")                                                  # the stock: a rod, then a skeleton shoulder piece
    body(a, [(74, B - 5), (87, B - 5), (87, B + 12), (83, B + 12), (74, B + 3)], low=2)
    lf.clear(a, [79, B - 1, 83, B + 3]), lf.clear(a, [81, B + 4, 83, B + 5])
    R(a, [86, B - 6, 88, B + 13], "fgrey", 1), L(a, [(86, B - 6), (88, B - 6)], "fgrey", 0), L(a, [(88, B - 4), (88, B + 13)], "fgrey", 2)
    R(a, [71, B + 1, 73, B + 2], "forange", 1)
    trigger(a, 56, B + 8), grip(a, 62, B + 7)


def dmr(a):
    """A marksman's rifle: a long barrel with a slotted brake, a folded bipod, a peep sight, a bolt, a thumbhole stock with a cheek rest."""
    B = BORE["w_foam_dmr"]
    tube(a, 12, 36, B - 2, B + 2, "fnavy")
    tube(a, 2, 13, B - 4, B + 4, "forange", True)
    for x in (4, 7, 10):
        L(a, [(x, B - 2), (x, B + 1)], "forange", 3)
    tube(a, 22, 24, B - 3, B + 3, "fgrey"), P(a, [(22, B - 4), (24, B - 4), (23, B - 8)], "forange", 1), a.put(23, B - 8, "forange", 0)      # front sight
    R(a, [22, B + 3, 25, B + 8], "fgrey", 1), L(a, [(22, B + 3), (22, B + 8)], "fgrey", 0)      # the bipod, folded back under the barrel
    L(a, [(25, B + 7), (50, B + 7)], "fgrey", 0), L(a, [(25, B + 8), (50, B + 8)], "fgrey", 2)
    R(a, [50, B + 7, 54, B + 8], "forange", 1), L(a, [(50, B + 8), (54, B + 8)], "forange", 2)
    P(a, [(30, B - 3), (34, B - 6), (62, B - 6), (62, B + 5), (36, B + 5), (30, B + 3)], "fblue", 1)
    L(a, [(33, B - 4), (34, B - 5), (62, B - 5)], "fblue", 0), L(a, [(36, B + 5), (62, B + 5)], "fblue", 2), L(a, [(36, B + 4), (62, B + 4)], "fblue", 2)
    for x in range(37, 58, 5):
        R(a, [x, B - 2, x + 2, B - 1], "fblue", 3), L(a, [(x, B), (x + 2, B)], "fblue", 0)
    body(a, [(60, B - 8), (84, B - 8), (90, B - 5), (90, B + 6), (60, B + 6)])
    L(a, [(60, B - 7), (60, B + 5)], "fblue", 3), L(a, [(90, B - 4), (90, B + 4)], "fblue", 3)
    P(a, [(63, B - 4), (80, B - 4), (85, B + 2), (68, B + 2)], "fwhite", 1), L(a, [(63, B - 4), (80, B - 4)], "fwhite", 0), L(a, [(68, B + 2), (85, B + 2)], "fwhite", 2)
    for x in (69, 74):                                                                  # two yellow chevrons, pointing where it shoots
        for y, q in ((-3, 2), (-2, 1), (-1, 0), (0, 1), (1, 2)):
            for k in range(3):
                a.put(x + q + k, B + y, "fyellow", 0 if y == -3 else 2 if y == 1 else 1)
    screw(a, 62, B + 3), screw(a, 87, B + 3)
    rail(a, 36, 82, B - 8)
    L(a, [(77, B - 10), (77, B - 12)], "fgrey", 1)                                      # the peep sight
    for x, y, t in ((76, -16, 0), (77, -16, 0), (78, -16, 0), (75, -15, 0), (79, -15, 1), (75, -14, 1), (79, -14, 2), (76, -13, 2), (77, -13, 2), (78, -13, 2)):
        a.put(x, B + y, "forange", t)
    L(a, [(83, B - 5), (88, B - 5)], "fgrey", 3), L(a, [(86, B - 6), (87, B - 10)], "fgrey", 0), R(a, [86, B - 12, 88, B - 10], "forange", 1), a.put(86, B - 12, "forange", 0)      # the bolt
    P(a, [(65, B + 7), (74, B + 7), (73, B + 15), (64, B + 15)], "fclear", 1), L(a, [(65, B + 7), (64, B + 15)], "fclear", 0), L(a, [(74, B + 7), (73, B + 15)], "fclear", 2)
    for y in (B + 8, B + 11):
        dart(a, 66, y, 7)
    L(a, [(64, B + 14), (73, B + 14)], "forange", 1), L(a, [(64, B + 15), (73, B + 15)], "forange", 2)
    body(a, [(91, B - 4), (113, B - 6), (113, B + 11), (106, B + 11), (97, B + 5), (91, B + 5)], low=2)
    P(a, [(95, B - 8), (109, B - 8), (111, B - 5), (93, B - 4)], "fwhite", 1), L(a, [(95, B - 8), (109, B - 8)], "fwhite", 0), L(a, [(93, B - 4), (111, B - 5)], "fwhite", 2)
    lf.clear(a, [96, B - 1, 103, B + 2]), lf.clear(a, [101, B + 3, 105, B + 4])
    R(a, [112, B - 7, 114, B + 12], "fgrey", 1), L(a, [(112, B - 7), (114, B - 7)], "fgrey", 0), L(a, [(114, B - 5), (114, B + 12)], "fgrey", 2)
    trigger(a, 76, B + 7), grip(a, 82, B + 6)


def shotgun(a):
    """A pump shotgun: a fat barrel under a pierced white shield, a tube below, a chunky ribbed pump, red shells in a holder on its side."""
    B = BORE["w_foam_shotgun"]
    tube(a, 6, 62, B - 4, B + 3, "fblue")
    tube(a, 6, 60, B + 5, B + 9, "fnavy"), L(a, [(6, B + 4), (60, B + 4)], "fnavy", 3)
    tube(a, 2, 8, B - 5, B + 4, "forange", True), L(a, [(7, B - 4), (7, B + 3)], "forange", 2), L(a, [(4, B - 1), (4, B + 1)], "forange", 3)
    tube(a, 3, 7, B + 5, B + 9, "forange", True)
    P(a, [(12, B - 7), (58, B - 7), (58, B - 3), (14, B - 3)], "fwhite", 1), L(a, [(12, B - 7), (58, B - 7)], "fwhite", 0), L(a, [(14, B - 3), (58, B - 3)], "fwhite", 2)      # the shield
    for x in range(16, 56, 6):
        L(a, [(x, B - 5), (x + 2, B - 5)], "fgrey", 3)
    R(a, [12, B - 9, 13, B - 8], "forange", 0)
    P(a, [(24, B + 2), (45, B + 2), (47, B + 4), (47, B + 9), (45, B + 11), (26, B + 11), (24, B + 9)], "forange", 1)            # the pump
    L(a, [(24, B + 3), (45, B + 3)], "forange", 0), L(a, [(26, B + 11), (45, B + 11)], "forange", 2), L(a, [(25, B + 10), (46, B + 10)], "forange", 2)
    for x in range(27, 45, 3):
        L(a, [(x, B + 5), (x, B + 9)], "forange", 3), L(a, [(x + 1, B + 5), (x + 1, B + 9)], "forange", 0)
    body(a, [(58, B - 7), (76, B - 7), (82, B - 3), (82, B + 6), (78, B + 8), (58, B + 8)])
    L(a, [(58, B - 6), (58, B + 7)], "fblue", 3), L(a, [(82, B - 2), (82, B + 5)], "fblue", 3)
    R(a, [61, B - 4, 70, B - 2], "fgrey", 3), tube(a, 63, 69, B - 4, B - 2, "fshell"), L(a, [(68, B - 4), (68, B - 2)], "fyellow", 1), L(a, [(69, B - 4), (69, B - 2)], "fyellow", 2)      # a shell in the port
    R(a, [60, B + 1, 73, B + 1], "fgrey", 1)                                            # the holder: four shells standing in it
    for x in (61, 64, 67, 70):
        for y, m in ((0, "fyellow"), (1, "fgrey"), (2, "fshell"), (3, "fshell"), (4, "fshell"), (5, "fshell")):
            a.put(x, B + y, m, 0), a.put(x + 1, B + y, m, 1 if m != "fgrey" else 2)
    screw(a, 76, B + 5), a.put(75, B - 3, "forange", 1), a.put(76, B - 3, "forange", 1), a.put(77, B - 3, "forange", 2)
    body(a, [(83, B - 3), (98, B - 4), (98, B + 13), (91, B + 12), (83, B + 6)], low=2)
    P(a, [(87, B), (94, B), (94, B + 7), (91, B + 7)], "fwhite", 1), L(a, [(87, B), (94, B)], "fwhite", 0), L(a, [(91, B + 7), (94, B + 7)], "fwhite", 2)
    R(a, [97, B - 5, 99, B + 14], "forange", 1), L(a, [(97, B - 5), (99, B - 5)], "forange", 0), L(a, [(99, B - 3), (99, B + 14)], "forange", 2)
    trigger(a, 67, B + 9), grip(a, 73, B + 8)


NEW = {"w_foam_pistol": (pistol, (54, 37), (43, 23)), "w_foam_burst": (burst, (92, 40), (66, 25)), "w_foam_dmr": (dmr, (118, 36), (86, 26)),
       "w_foam_shotgun": (shotgun, (103, 37), (77, 25))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, fist = NEW[id_]
    return (id_, label, fn, size, fist, tilt)
