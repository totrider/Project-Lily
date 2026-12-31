"""The four foam blasters drawn again (2026-12-31): moulded toy shells instead of flat boxes. A shell is rounded (tube), sits on a darker frame,
has seams, screws and vents, and the darts in it are the ones that fly (dark blue foam, orange tip). Original toys, no maker's mark. Sized for
her (the revolver no wider than her body, the long ones well under her height): a first, half as big again, looked like furniture in her hands. Muzzle left;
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

BORE = {"w_foam_pistol": 10, "w_foam_burst": 12, "w_foam_dmr": 13, "w_foam_shotgun": 8}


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


def rail(a, x0, x1, y):
    """A toothed rail on top of the shell."""
    for x in range(x0, x1 + 1):
        a.put(x, y, "fgrey", 1)
        if (x - x0) % 3 == 0:
            a.put(x, y - 1, "fgrey", 0)


def grip(a, x, y, h=7):
    """The pistol grip: leaning back, ribbed, an orange foot. x, y = its upper left corner."""
    P(a, [(x, y), (x + 5, y), (x + 7, y + h), (x + 2, y + h), (x + 1, y + 3)], "fgrip", 1)
    L(a, [(x, y), (x + 1, y + 3), (x + 2, y + h - 1)], "fgrip", 0), L(a, [(x + 5, y), (x + 7, y + h - 1)], "fgrip", 2)
    for q in (2, 4):
        L(a, [(x + 3, y + q), (x + 5, y + q)], "fgrip", 3)
    L(a, [(x + 2, y + h), (x + 7, y + h)], "forange", 1)


def trigger(a, x, y):
    """A guard loop with an orange trigger in it, up against the grip. x, y = where it leaves the shell in front."""
    L(a, [(x, y), (x + 1, y + 2), (x + 4, y + 2)], "fgrey", 1), a.put(x + 3, y, "forange", 1)


def pistol(a):
    """A revolver: a fluted drum with a dart in every chamber, a stubby barrel under a white rib, a spur of a hammer."""
    B = BORE["w_foam_pistol"]
    tube(a, 5, 12, B - 2, B + 2, "fblue"), L(a, [(7, B + 3), (12, B + 3)], "fnavy", 1)
    tube(a, 2, 5, B - 3, B + 2, "forange", True)
    L(a, [(6, B - 4), (12, B - 4)], "fwhite", 0), L(a, [(6, B - 3), (12, B - 3)], "fwhite", 2), a.put(6, B - 5, "forange", 0)
    L(a, [(12, B - 7), (24, B - 7)], "fblue", 0), L(a, [(12, B - 6), (24, B - 6)], "fblue", 1)      # the strap over the drum
    L(a, [(13, B + 5), (24, B + 5)], "fnavy", 1)
    for k in range(3):                                                                  # the drum: three chambers face us
        for q in range(4):
            y = B - 6 + 4 * k + q
            for x in range(12, 22):
                if not (x in (12, 21) and (k, q) in ((0, 0), (2, 3))):
                    a.put(x, y, "forange", (0, 1, 1, 3 if k < 2 else 2)[q] if x < 20 else 2)
        dart(a, 14, B - 5 + 4 * k, 5)
    body(a, [(22, B - 6), (25, B - 6), (29, B - 2), (30, B + 1), (30, B + 5), (22, B + 5)], low=2)
    L(a, [(22, B - 5), (22, B + 4)], "fblue", 3)
    P(a, [(24, B - 3), (25, B - 3), (28, B), (28, B + 2), (25, B + 2)], "fwhite", 1), a.put(24, B - 3, "fwhite", 0), a.put(25, B - 3, "fwhite", 0), a.put(26, B, "forange", 1)
    a.put(26, B - 7, "forange", 1), a.put(27, B - 7, "forange", 1), a.put(27, B - 8, "forange", 0), a.put(28, B - 8, "forange", 0), a.put(27, B - 6, "forange", 2)      # the hammer
    trigger(a, 20, B + 6), grip(a, 25, B + 5)


def burst(a):
    """A burst rifle: a vented shroud over an orange barrel, a small sight on a rail, a clear curved magazine full of darts, a skeleton stock."""
    B = BORE["w_foam_burst"]
    tube(a, 2, 7, B - 3, B + 2, "forange", True), L(a, [(4, B - 1), (4, B)], "forange", 3)
    tube(a, 7, 10, B - 1, B + 1, "forange")
    P(a, [(8, B - 2), (10, B - 4), (29, B - 4), (29, B + 4), (12, B + 4), (8, B + 1)], "fblue", 1), L(a, [(10, B - 3), (28, B - 3)], "fblue", 0)      # the shroud
    for x in (12, 17, 22):                                                              # slanted vents: the barrel shows orange in them
        L(a, [(x + 1, B - 1), (x + 3, B - 1)], "forange", 3), L(a, [(x, B), (x + 2, B)], "forange", 1)
    P(a, [(10, B + 2), (28, B + 2), (28, B + 4), (12, B + 4)], "fwhite", 1), L(a, [(10, B + 2), (28, B + 2)], "fwhite", 0), L(a, [(12, B + 4), (28, B + 4)], "fwhite", 2)
    for y in range(B + 5, B + 11):                                                      # the foregrip
        for x in range(17, 22 - (y > B + 7)):
            a.put(x, y, "forange", 0 if x == 17 else 2 if x > 20 - (y > B + 7) or (y % 2 and x > 18) else 1)
    body(a, [(28, B - 5), (43, B - 5), (46, B - 3), (46, B + 3), (44, B + 5), (28, B + 5)], low=2), L(a, [(28, B - 4), (28, B + 4)], "fblue", 3)
    P(a, [(31, B - 2), (39, B - 2), (43, B + 2), (35, B + 2)], "fwhite", 1), L(a, [(31, B - 2), (39, B - 2)], "fwhite", 0), L(a, [(35, B + 2), (43, B + 2)], "fwhite", 2)
    for q in range(3):                                                                  # three bars for three darts
        a.put(34 + 3 * q, B - 1, "forange", 1), a.put(35 + 3 * q, B, "forange", 1), a.put(36 + 3 * q, B + 1, "forange", 2)
    rail(a, 11, 41, B - 5), a.put(13, B - 7, "forange", 0)
    R(a, [30, B - 9, 37, B - 7], "fgrey", 1), L(a, [(30, B - 9), (36, B - 9)], "fgrey", 0), L(a, [(30, B - 9), (30, B - 8)], "forange", 0), L(a, [(33, B - 8), (35, B - 8)], "fgrey", 3)
    for y in range(8):                                                                  # the magazine, bending forward
        x = 32 - (y > 3) - (y > 6)
        for q in range(7):
            a.put(x + q, B + 6 + y, "fclear", 0 if q == 0 else 2 if q == 6 else 1)
        if y % 2:
            dart(a, x + 1, B + 6 + y, 5)
    L(a, [(29, B + 14), (37, B + 14)], "forange", 1)
    tube(a, 46, 51, B - 2, B, "fnavy")
    body(a, [(50, B - 3), (59, B - 3), (59, B + 8), (57, B + 8), (50, B + 2)], low=1), lf.clear(a, [53, B - 1, 57, B + 2])
    R(a, [59, B - 4, 60, B + 9], "fgrey", 1), a.put(59, B - 4, "fgrey", 0), a.put(60, B - 4, "fgrey", 0)
    trigger(a, 39, B + 6), grip(a, 44, B + 5)


def dmr(a):
    """A marksman's rifle: a long barrel with a slotted brake, a folded bipod, a peep sight, a bolt, a thumbhole stock with a cheek rest."""
    B = BORE["w_foam_dmr"]
    tube(a, 8, 24, B - 1, B + 1, "fnavy")
    tube(a, 2, 8, B - 3, B + 2, "forange", True), L(a, [(4, B - 1), (4, B)], "forange", 3), L(a, [(6, B - 1), (6, B)], "forange", 3)
    R(a, [14, B - 2, 15, B + 5], "fgrey", 1), L(a, [(14, B - 2), (14, B + 5)], "fgrey", 0), a.put(14, B - 5, "forange", 0), a.put(14, B - 4, "forange", 1), a.put(14, B - 3, "forange", 1), a.put(15, B - 3, "forange", 2)
    L(a, [(16, B + 5), (31, B + 5)], "fgrey", 0), L(a, [(32, B + 5), (34, B + 5)], "forange", 1)      # the bipod, folded back
    P(a, [(20, B - 2), (23, B - 4), (42, B - 4), (42, B + 3), (24, B + 3), (20, B + 1)], "fblue", 1), L(a, [(22, B - 3), (41, B - 3)], "fblue", 0), L(a, [(24, B + 3), (41, B + 3)], "fblue", 2)
    for x in (25, 29, 33, 37):
        L(a, [(x, B - 1), (x + 1, B - 1)], "fblue", 3), L(a, [(x, B), (x + 1, B)], "fblue", 0)
    body(a, [(41, B - 5), (57, B - 5), (61, B - 3), (61, B + 4), (41, B + 4)], low=2), L(a, [(41, B - 4), (41, B + 3)], "fblue", 3), L(a, [(61, B - 2), (61, B + 3)], "fblue", 3)
    P(a, [(44, B - 2), (54, B - 2), (57, B + 1), (47, B + 1)], "fwhite", 1), L(a, [(44, B - 2), (54, B - 2)], "fwhite", 0)
    for x in (48, 52):                                                                  # two yellow chevrons, pointing where it shoots
        for y, q in ((-1, 1), (0, 0), (1, 1)):
            a.put(x + q, B + y, "fyellow", 1 + (y == 1)), a.put(x + q + 1, B + y, "fyellow", 1 + (y == 1))
    rail(a, 24, 55, B - 5)
    for x, y, q in ((51, -10, 0), (50, -9, 0), (52, -9, 1), (51, -8, 2)):                # the peep sight
        a.put(x, B + y, "forange", q)
    L(a, [(51, B - 7), (51, B - 6)], "fgrey", 1)
    a.put(59, B - 5, "fgrey", 0), a.put(59, B - 6, "fgrey", 0), a.put(59, B - 7, "forange", 1), a.put(60, B - 7, "forange", 2), a.put(59, B - 8, "forange", 0), a.put(60, B - 8, "forange", 0)      # the bolt
    P(a, [(44, B + 5), (50, B + 5), (50, B + 9), (44, B + 9)], "fclear", 1), L(a, [(44, B + 5), (44, B + 9)], "fclear", 0), L(a, [(50, B + 5), (50, B + 9)], "fclear", 2)
    dart(a, 45, B + 6, 5), dart(a, 45, B + 8, 5), L(a, [(43, B + 10), (50, B + 10)], "forange", 1)
    body(a, [(62, B - 2), (76, B - 3), (76, B + 8), (72, B + 8), (66, B + 4), (62, B + 4)], low=1)
    L(a, [(66, B - 4), (74, B - 4)], "fwhite", 0), L(a, [(65, B - 3), (75, B - 3)], "fwhite", 2), lf.clear(a, [66, B, 70, B + 1])
    R(a, [76, B - 4, 77, B + 9], "fgrey", 1), a.put(76, B - 4, "fgrey", 0), a.put(77, B - 4, "fgrey", 0)
    trigger(a, 51, B + 5), grip(a, 56, B + 4)


def shotgun(a):
    """A pump shotgun: a fat barrel under a pierced white shield, a tube below, a ribbed pump, red shells in a holder on its side."""
    B = BORE["w_foam_shotgun"]
    tube(a, 5, 42, B - 2, B + 2, "fblue"), L(a, [(5, B + 3), (41, B + 3)], "fnavy", 3), tube(a, 5, 41, B + 4, B + 6, "fnavy")
    tube(a, 2, 6, B - 3, B + 3, "forange", True), a.put(3, B, "forange", 3), tube(a, 3, 5, B + 4, B + 6, "forange")
    for y, q in ((-5, 0), (-4, 1), (-3, 2)):                                            # the shield
        L(a, [(9 + (y > -5), B + y), (40, B + y)], "fwhite", q)
    for x in range(12, 39, 5):
        L(a, [(x, B - 4), (x + 1, B - 4)], "fgrey", 3)
    a.put(9, B - 6, "forange", 0)
    P(a, [(17, B + 2), (31, B + 2), (32, B + 3), (32, B + 7), (31, B + 8), (18, B + 8), (17, B + 7)], "forange", 1)      # the pump
    L(a, [(17, B + 2), (31, B + 2)], "forange", 0), L(a, [(18, B + 8), (31, B + 8)], "forange", 2)
    for x in range(19, 31, 3):
        L(a, [(x, B + 4), (x, B + 6)], "forange", 3), L(a, [(x + 1, B + 4), (x + 1, B + 6)], "forange", 0)
    body(a, [(40, B - 5), (51, B - 5), (56, B - 2), (56, B + 4), (54, B + 6), (40, B + 6)], low=2), L(a, [(40, B - 4), (40, B + 5)], "fblue", 3), L(a, [(56, B - 1), (56, B + 4)], "fblue", 3)
    L(a, [(42, B - 2), (47, B - 2)], "fgrey", 3), L(a, [(43, B - 2), (45, B - 2)], "fshell", 1), a.put(46, B - 2, "fyellow", 1)      # a shell in the port
    for x in (42, 45, 48, 51):                                                          # the holder
        for y, m in ((0, "fyellow"), (1, "fshell"), (2, "fshell"), (3, "fshell")):
            a.put(x, B + y, m, 0 if y < 2 else 1), a.put(x + 1, B + y, m, 1 if y < 2 else 2)
    body(a, [(57, B - 2), (67, B - 3), (67, B + 9), (63, B + 9), (57, B + 5)], low=1)
    P(a, [(60, B + 1), (64, B + 1), (64, B + 5), (62, B + 5)], "fwhite", 1), L(a, [(60, B + 1), (64, B + 1)], "fwhite", 0)
    R(a, [67, B - 4, 68, B + 10], "forange", 1), a.put(67, B - 4, "forange", 0), a.put(68, B - 4, "forange", 0), L(a, [(68, B - 2), (68, B + 10)], "forange", 2)
    trigger(a, 46, B + 7), grip(a, 51, B + 6)


NEW = {"w_foam_pistol": (pistol, (36, 26), (28, 18)), "w_foam_burst": (burst, (64, 30), (48, 20)), "w_foam_dmr": (dmr, (81, 27), (60, 20)),
       "w_foam_shotgun": (shotgun, (72, 25), (55, 17))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, fist = NEW[id_]
    return (id_, label, fn, size, fist, tilt)
