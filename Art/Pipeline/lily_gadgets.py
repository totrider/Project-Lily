"""The last five forged weapons drawn again after pictures (2027-01-01): hole gun, junk flinger, red crowbar, sea trident, saw hand. All point left.
Three of them move (lily_lit.py makes the sheets): light runs down the hole gun's tube, the flinger's cell burns unevenly (glow_frame), the saw's
chain runs once she has started it (saw_frame).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_legends import both, roll
from lily_staves import ball, turned

lf.M.update({                                                                           # light, base, shade, line
    "gshell": ("ffffff", "dfe3ea", "a8afbf", "3c4252"),
    "gblack": ("6c7286", "34384a", "1f222e", "0c0d14"),
    "gcyan": ("e8ffff", "5ceaf6", "20a4c8", "0c3c58"),
    "grust": ("b09a84", "786656", "4c4038", "1c1612"),
    "gsteel": ("dce2e8", "98a2ae", "626c7a", "22262e"),
    "giron": ("a4a8ae", "6a6e76", "44474e", "16181c"),
    "gcell": ("fff6a0", "ffc81e", "e88410", "5c2c04"),
    "gred": ("f06a54", "c42c28", "861a20", "38080e"),
    "gsea": ("eefcf4", "8cc8b2", "4c9480", "16382f"),
    "gdeep": ("7cb8a4", "3f7e6c", "2a5a4e", "0e2822"),
    "gwood": ("e8bc78", "b47c40", "7a4c24", "2c180a"),
})


def hole_gun(a):
    """A long white shell tapering to the back, open at the front over a black body with a lit tube in it; a stepped black barrel, a white plate that
    sweeps up under it, and thin jointed claws that reach forward and hook in. Bore: row 15."""
    c = 15
    for s, dy in ((-1, 0), (1, 0)):                                                     # the claws: up, forward, hooked in
        pts = [(19, 5 * s), (16, 11 * s), (6, 12 * s), (2, 8 * s)]
        pts = [(x, c + y) for x, y in pts]
        L(a, pts[:2], "gblack", 1, 2), L(a, pts[1:3], "gblack", 1, 2), L(a, pts[2:], "gblack", 0)
        L(a, [(15, pts[1][1] - 1), (7, pts[2][1] - 1)], "gblack", 0)
    P(a, [(41, c + 5), (46, c + 5), (48, c + 13), (44, c + 13)], "gblack", 1), L(a, [(41, c + 5), (44, c + 13)], "gblack", 0), L(a, [(47, c + 7), (48, c + 13)], "gblack", 2)      # grip
    L(a, [(40, c + 7), (37, c + 9), (39, c + 11), (43, c + 11)], "gblack", 1)                                                                                    # trigger guard
    turned(a, c, [(22, 5), (38, 5)], "gblack")                                          # the body
    turned(a, c, [(8, 4), (11, 4)], "gblack"), turned(a, c, [(12, 5), (16, 5)], "gblack"), turned(a, c, [(17, 6), (21, 6)], "gblack")                           # the barrel's steps
    for x, h in ((8, 4), (12, 5), (17, 6)):
        L(a, [(x, c - h), (x, c + h - 2)], "gblack", 0), L(a, [(x - 1, c - h + 2), (x - 1, c + h)], "gblack", 2)
    R(a, [6, c - 2, 7, c + 2], "gcyan", 1), R(a, [7, c - 3, 7, c + 3], "gcyan", 1)         # light in its mouth (glow_frame paints it and the tube)
    R(a, [23, c - 4, 33, c + 2], "gcyan", 1)                                             # the glass tube
    R(a, [22, c - 5, 22, c + 3], "gsteel", 2), a.put(22, c - 5, "gsteel", 0), a.put(22, c - 4, "gsteel", 1)
    shell = [(31, c - 7), (40, c - 8), (49, c - 7), (55, c - 4), (57, c), (56, c + 2), (50, c + 5), (40, c + 6), (35, c + 6), (34, c - 1)]
    P(a, shell, "gshell", 1), L(a, shell[:4], "gshell", 0), L(a, [(x, y + 1) for x, y in shell[1:4]], "gshell", 0)
    L(a, shell[5:9], "gshell", 2), L(a, [(x, y - 1) for x, y in shell[5:9]], "gshell", 2)
    L(a, [(38, c + 3), (48, c + 2)], "gshell", 2)
    plate = [(12, c + 6), (16, c + 2), (21, c + 2), (25, c + 5), (34, c + 6), (30, c + 8), (18, c + 8)]        # the plate that sweeps up
    P(a, plate, "gshell", 1), L(a, plate[:4], "gshell", 0), L(a, [(30, c + 8), (18, c + 8), (12, c + 6)], "gshell", 2)
    a.put(21, c + 5, "gblack", 1)
    L(a, [(20, c - 7), (24, c - 10), (31, c - 10), (36, c - 8)], "gblack", 1)             # the cable


def junk_flinger(a):
    """Three long jointed claws round a glowing heart, a cage of dark bars over a burning yellow cell, a rusty hexagonal housing, a steel drum and a
    ribbed handle. Bore: row 15."""
    c = 15
    P(a, [(45, c + 5), (50, c + 4), (53, c + 13), (49, c + 14)], "gblack", 1), L(a, [(45, c + 5), (49, c + 14)], "gblack", 0), L(a, [(51, c + 5), (53, c + 13)], "gblack", 2)     # grip
    for y in (8, 10, 12):
        a.put(48, c + y, "gblack", 3), a.put(49, c + y, "gblack", 2)
    L(a, [(44, c + 6), (41, c + 8), (43, c + 11), (47, c + 11)], "gblack", 1)
    for s in (-1, 1):                                                                   # the outer claws: an arm out, a long beam forward, a short hook
        far = s < 0
        L(a, both(c, s, [(20, 7), (14, 11), (11, 13)]), "grust", 0 if far else 1, 2)
        L(a, both(c, s, [(12, 13), (3, 10)]), "gsteel", 1, 2), L(a, both(c, s, [(12, 13), (3, 10)]), "gsteel", 0 if far else 2)
        L(a, both(c, s, [(3, 10), (2, 7)]), "gsteel", 0 if far else 1, 2)
    L(a, [(15, c), (5, c)], "gsteel", 1), L(a, [(5, c), (7, c - 2)], "gsteel", 0)
    turned(a, c, [(15, 4), (18, 6)], "grust")
    ball(a, 16, c, 3.2, "gcell", spark=False), a.put(15, c - 1, "gcell", 0), a.put(16, c - 1, "gcell", 0)                                                           # the heart
    R(a, [20, c - 7, 34, c + 7], "gcell", 1)
    for y, t in ((-7, 2), (-5, 1), (-4, 0), (-3, 1), (-1, 1), (0, 0), (1, 1), (3, 1), (4, 1), (5, 2), (7, 2)):
        R(a, [20, c + y, 34, c + y], "gcell", t)
    for y in (-6, -2, 2, 6):                                                            # the bars of the cage
        R(a, [19, c + y, 35, c + y], "grust", 2 if y > 0 else 1)
    for x in (19, 27):
        R(a, [x, c - 8, x, c + 8], "grust", 1), a.put(x, c - 8, "grust", 0)
    house = [(34, c - 8), (38, c - 10), (43, c - 10), (47, c - 6), (47, c + 6), (43, c + 9), (37, c + 9), (34, c + 8)]
    P(a, house, "grust", 1), P(a, [(34, c - 8), (38, c - 10), (43, c - 10), (47, c - 6), (41, c - 5), (35, c - 5)], "grust", 0), P(a, [(35, c + 4), (47, c + 4), (43, c + 9), (37, c + 9)], "grust", 2)
    L(a, [(35, c - 5), (41, c - 5), (47, c - 6)], "grust", 2), L(a, [(36, c - 7), (36, c + 7)], "grust", 2)
    a.put(39, c - 7, "grust", 2), a.put(43, c - 8, "grust", 2), a.put(39, c + 6, "grust", 3)
    ball(a, 45, c, 5.4, "gsteel", spark=False)                                           # the drum
    ball(a, 45, c, 2.4, "grust", spark=False), a.put(45, c, "gcell", 1)
    turned(a, c, [(50, 3), (52, 3), (53, 2), (56, 2)], "gblack"), L(a, [(50, c - 3), (50, c + 2)], "gsteel", 1)


def bar(a, pts, mat):
    """A bent bar along pts = (x, y, half width): light on the face that looks up or outward, a dark face below it, one crisp edge between them."""
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    best, side, half = np.full(yy.shape, 99.0), np.zeros(yy.shape), np.zeros(yy.shape)
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        n = max(2, int(4 * np.hypot(x1 - x0, y1 - y0)))
        ux, uy = (x1 - x0) / np.hypot(x1 - x0, y1 - y0), (y1 - y0) / np.hypot(x1 - x0, y1 - y0)
        for k in range(n + 1):
            q = k / n
            x, y, w = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, w0 + (w1 - w0) * q
            d = np.hypot(xx - x, yy - y)
            near = d - w < best
            best[near] = (d - w)[near]
            side[near] = ((xx - x) * -uy + (yy - y) * ux)[near]
            half[near] = w
    for y, x in zip(*np.nonzero(best <= 0.05)):
        a.put(x, y, mat, 0 if side[y, x] > 0.55 * half[y, x] else 2 if side[y, x] < -0.55 * half[y, x] else 1)


def red_crowbar(a):
    """A heavy six-sided bar (the user's two pictures): bare dark steel at both ends, red between. The hook is one wide bend that tapers to its tip and
    points forward, away from her; the foot is bent the other way and ground flat."""
    c = 8
    bar(a, [(20, c, 1.5), (11, c, 1.5), (7, c + 1, 1.6), (4.6, c + 3.4, 1.6), (4, c + 6.5, 1.5), (5, c + 9.5, 1.2), (7.4, c + 13.6, 0.5)], "giron")
    bar(a, [(61, c - 5, 0.5), (57, c - 3.4, 1.1), (54, c - 1, 1.5), (51, c, 1.5), (47, c, 1.5)], "giron")
    roll(a, 19, 49, c, 1, "gred")
    L(a, [(19, c - 1), (19, c + 1)], "gred", 2), L(a, [(49, c - 1), (49, c + 1)], "gred", 2)            # where the paint ends


def sea_trident(a):
    """All squares, as where it comes from: three prongs, pale at the tips and deeper green toward the fork, a mottled weathered shaft."""
    c = 11
    def block(x0, x1, y0, y1, mat):
        R(a, [x0, y0, x1, y1], mat, 1), R(a, [x0, y0, x1, y0], mat, 0), R(a, [x0, y1, x1, y1], mat, 2)
    rng = np.random.default_rng(5)
    for x in range(24, 98, 3):                                                          # the shaft, a patch at a time
        mat, t = [("gdeep", 1), ("gdeep", 0), ("gsea", 2), ("gdeep", 1), ("gdeep", 2)][rng.integers(5)]
        R(a, [x, c - 1, x + 2, c + 1], mat, t), R(a, [x, c - 1, x + 2, c - 1], mat, max(t - 1, 0)), R(a, [x, c + 1, x + 2, c + 1], mat, min(t + 1, 2))
    block(98, 101, c - 2, c + 2, "gsea"), block(21, 24, c - 3, c + 3, "gdeep")
    R(a, [18, c - 9, 21, c + 9], "gdeep", 1), R(a, [18, c - 9, 18, c + 9], "gdeep", 0), R(a, [21, c - 9, 21, c + 9], "gdeep", 2)           # the fork
    for y, x0 in ((-8, 5), (0, 1), (8, 5)):
        block(x0 + 9, 18, c + y - 1, c + y + 1, "gdeep"), block(x0 + 4, x0 + 9, c + y - 1, c + y + 1, "gsea")
        R(a, [x0, c + y, x0 + 4, c + y], "gsea", 0), R(a, [x0 + 2, c + y - 1, x0 + 6, c + y + 1], "gsea", 0), R(a, [x0 + 3, c + y + 1, x0 + 6, c + y + 1], "gsea", 1)
        barb = -1 if y < 0 else 1
        for s in ((-1, 1) if y == 0 else (barb,)):                                       # the barb
            R(a, [x0 + 5, c + y + 2 * s, x0 + 7, c + y + 2 * s], "gsea", 0 if s < 0 else 1)
        L(a, [(x0 + 9, c + y), (17, c + y)], "gsea", 2)


def saw_hand(a, n=0):
    """A saw worn instead of a hand (the user's two pictures): a dark steel bar with its chain; a worn red motor, its near side with a ribbed grille and the
    starter's wooden toggle on a knot of string; a thick black hoop at the front; on top a riveted wooden grip on a steel strap, and two caps; behind, a
    clamped steel cuff the arm goes into. n = how far its chain has run (it comes round after 3)."""
    c = 18
    P(a, [(3, c - 2), (6, c - 4), (37, c - 4), (37, c + 4), (6, c + 4), (3, c + 2)], "giron", 1)
    L(a, [(6, c - 2), (36, c - 2)], "giron", 0), L(a, [(6, c + 2), (36, c + 2)], "giron", 2), L(a, [(5, c + 1), (36, c + 1)], "giron", 2)
    a.put(8, c, "giron", 3)
    L(a, [(3, c + 2), (3, c - 2), (6, c - 4), (37, c - 4)], "gblack", 1), L(a, [(3, c + 2), (6, c + 4), (37, c + 4)], "gblack", 1)      # the chain
    for x in range(6, 36):                                                                # its teeth: out along the top, back along the bottom
        top, low = (x + n - 7) % 3, (x - n - 7) % 3
        if top < 2 and x > 6:
            a.put(x, c - 5, "gsteel", top)
        if low < 2 and x > 6:
            a.put(x, c + 5, "gsteel", 2 - low)
    a.put(2, c - 1 + n % 3 - (n % 3 == 2), "gsteel", 0), a.put(2, c + 1 - n % 3 % 2, "gsteel", 1)
    box = [(36, c - 5), (39, c - 8), (50, c - 7), (54, c - 5), (54, c + 5), (50, c + 8), (38, c + 8), (36, c + 6)]
    P(a, box, "gred", 1), P(a, [(36, c - 5), (39, c - 8), (50, c - 7), (54, c - 5), (54, c - 4), (37, c - 4)], "gred", 0), P(a, [(37, c + 6), (53, c + 6), (50, c + 8), (38, c + 8)], "gred", 2)
    L(a, [(51, c - 3), (53, c + 5)], "gred", 2), a.put(52, c + 4, "gred", 3)
    for x, y in ((54, -4), (54, 0), (53, 6), (50, -7), (44, 8)):                           # the paint is off along the edges
        a.put(x, c + y, "giron", 1)
    L(a, [(41, c - 9), (41, c - 13)], "gsteel", 1, 2), L(a, [(53, c - 6), (53, c - 13)], "gsteel", 1, 2), L(a, [(40, c - 9), (40, c - 13)], "gsteel", 0)              # strap and grip
    R(a, [40, c - 13, 54, c - 13], "gsteel", 2)
    R(a, [41, c - 16, 53, c - 14], "gwood", 1), R(a, [41, c - 16, 53, c - 16], "gwood", 0), R(a, [41, c - 14, 53, c - 14], "gwood", 2)
    for x in (44, 50):
        a.put(x, c - 16, "gsteel", 0), a.put(x + 1, c - 16, "gsteel", 1)
    R(a, [44, c - 9, 46, c - 8], "gred", 1), R(a, [44, c - 9, 46, c - 9], "gred", 0), R(a, [48, c - 9, 50, c - 8], "gblack", 1), R(a, [48, c - 9, 50, c - 9], "gblack", 0)   # the caps
    hoop = [(40, c + 3), (36, c + 2), (33, c - 2), (33, c - 9), (35, c - 12), (38, c - 12)]                                                                             # the black hoop
    L(a, hoop, "gblack", 1, 3), L(a, [(35, c + 1), (32, c - 2), (32, c - 9), (34, c - 13), (37, c - 13)], "gblack", 0)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d = np.hypot((xx - 42) * 1.1, yy - (c + 2))
    a.fill(d < 5.3, "gblack", 2), a.fill(d < 4.5, "gsteel", 1)                            # the grille
    for y in (-3, -1, 1, 3):
        for x in range(37, 48):
            if d[c + 2 + y, x] < 4.5:
                a.put(x, c + 2 + y, "gblack", 2)
    for x in range(37, 48):
        if d[c - 2, x] < 4.5:
            a.put(x, c - 2, "gsteel", 0)
    L(a, [(51, c - 3), (48, c + 5)], "gwood", 1, 3), L(a, [(50, c - 3), (47, c + 4)], "gwood", 0), L(a, [(52, c - 2), (49, c + 6)], "gwood", 2)                       # the starter's toggle
    a.put(49, c + 1, "gshell", 0), a.put(49, c + 2, "gshell", 1)
    turned(a, c, [(55, 6), (61, 5)], "giron")                                           # the cuff: ring, band, clamp, rim
    for x, t in ((55, 0), (56, 2), (60, 2), (61, 0)):
        L(a, [(x, c - (6 if x < 57 else 5)), (x, c + (6 if x < 57 else 5))], "gsteel" if t == 0 else "giron", 1 if t == 0 else 2)
    R(a, [56, c - 7, 60, c - 5], "gsteel", 1), R(a, [56, c - 7, 60, c - 7], "gsteel", 0), a.put(58, c - 6, "gsteel", 3)


NEW = {"w_portal_gun": (hole_gun, (59, 31), (45, 23)), "w_gravity_gun": (junk_flinger, (58, 31), (49, 23)), "w_crowbar": (red_crowbar, (63, 24), (43, 8)),
       "w_trident": (sea_trident, (103, 23), (68, 11)),  # (the saw is worn: the middle of her hand is inside the cuff; lily_wield.worn_arm)
       "w_saw_hand": (saw_hand, (63, 28), (59, 18))}
def saw_frame(n):
    a = lf.Art(*NEW["w_saw_hand"][1])
    saw_hand(a, n)
    return a.render()


# light from its dark edge to its white heart: where on the ramp, and the colour there
RAMPS = {"gcyan": ((0, (8, 38, 78)), (0.25, (14, 98, 156)), (0.5, (34, 176, 222)), (0.75, (122, 236, 250)), (1, (244, 255, 255))),
         "gcell": ((0, (214, 122, 20)), (0.25, (246, 160, 32)), (0.5, (255, 196, 62)), (0.75, (255, 230, 132)), (1, (255, 254, 236)))}
STEPS = 9                                                                               # shades of it: enough to be round, few enough to stay pixel art


def _light(mat, v):
    at, rgb = zip(*RAMPS[mat])
    v = np.round(np.clip(v, 0, 1) * STEPS) / STEPS
    return np.stack([np.interp(v, at, [c[k] for c in rgb]) for k in range(3)], -1)


def glow_frame(id_, t):
    """A gun at moment t (0-1) of its light's round. Hole gun: a round glass tube, dark at its edges, with a bright core along its middle and pulses that swell it
    on their way to the mouth. Flinger: behind the bars a clear amber core of light, brightest along its middle, a soft swell running through it to the
    heart, and its shine over its own bars (even and clean: dark rims and hot patches made it lava, the user's word). Both light up the air and what is near."""
    fn, size, _ = NEW[id_]
    a = lf.Art(*size)
    fn(a)
    px = a.render().copy()
    yy, xx = np.mgrid[0:a.h, 0:a.w].astype(float)
    w, c, rgb = t * 2 * np.pi, 15, px[..., :3].astype(float)
    g = lambda d, s: np.exp(-(d / s) ** 2)
    if id_ == "w_portal_gun":
        mat = "gcyan"
        lamp = a.mat == mat
        y = yy - (c - 1)
        run = (0.5 + 0.5 * np.cos(xx * 2 * np.pi / 13 + w)) ** 1.6                          # a pulse on its way to the mouth, the next one behind it
        v = 0.06 + 0.4 * (1 - (y / 4.2) ** 2) + (0.34 + 0.12 * run) * g(y, 0.9 + 0.9 * run) + 0.2 * run * g(y, 2.6)
        v -= 0.2 * g(xx - 22.5, 1.4) + 0.14 * g(xx - 34, 2.0)                             # darker where it goes into its sockets
        v[(y == -3) & (xx >= 24) & (xx <= 28)] += 0.34                                    # a glint on the glass
        beat = 0.5 + 0.5 * np.cos(w + 7 * 2 * np.pi / 13)                                 # the mouth swells as the strand gets there
        mouth = xx < 12
        v[mouth] = (0.5 + 0.16 * beat + 0.5 * g(yy - c, 1.7))[mouth]
        air = 0.5 * (0.65 + 0.35 * beat) * np.exp(-np.hypot((xx - 6) * 1.1, yy - c) / 2.6) * (xx < 7)
        fall = np.maximum(g(np.hypot(np.maximum(np.abs(xx - 28) - 5, 0), np.maximum(np.abs(y) - 3, 0)), 2.2) * 0.34, g(np.hypot(xx - 7, yy - c), 4) * 0.34 * (0.7 + 0.3 * beat))
    else:
        mat = "gcell"
        lamp = a.mat == mat
        y, heart = yy - c, xx < 20
        run = (0.5 + 0.5 * np.cos(xx * 2 * np.pi / 22 + w)) ** 1.5                          # a soft swell of light on its way to the heart
        v = 0.16 + 0.34 * (1 - (y / 8.5) ** 2) + (0.4 + 0.14 * run) * g(y, 2.6 + 0.9 * run) + 0.07 * run
        beat = 0.5 + 0.5 * np.cos(w + 17 * 2 * np.pi / 22)
        d = np.hypot(xx - 15.6, yy - c)
        v[heart] = (1.12 + 0.14 * beat - 0.2 * d)[heart]
        air = 0.6 * (0.6 + 0.4 * beat) * np.exp(-np.maximum(d - 3, 0) / 2.3) * (xx < 19)
        air = np.maximum(air, (0.26 + 0.12 * run) * np.exp(-np.hypot(np.maximum(np.abs(xx - 26.5) - 5, 0), np.maximum(np.abs(y) - 8, 0)) / 2.0) * (xx < 36))
        bars = (xx > 18) & (xx < 36) & (np.abs(y) < 9)
        fall = np.maximum(g(np.maximum(d - 3, 0), 3.4) * 0.45 * (0.7 + 0.3 * beat), bars * (0.16 + (0.5 + 0.12 * run) * g(y, 4.2)))      # it shines over its own bars
        fall = np.maximum(fall, 0.34 * g(np.maximum(xx - 34, 0), 2.2) * g(y, 6.5) * (xx > 33))
    glow = np.array(RAMPS[mat][3][1] if mat == "gcyan" else (255, 206, 104), float)
    solid = (px[..., 3] > 250) & ~lamp
    if mat == "gcell":
        rgb[(a.mat == "grust") & (xx > 18) & (xx < 36) & (np.abs(yy - c) < 8)] *= 0.62     # the bars stand dark against it
    rgb[solid] += ((glow - rgb) * fall[..., None])[solid]                                 # what is near it takes some of it on
    rgb[lamp] = _light(mat, v)[lamp]
    thin = (px[..., 3] == 0) & (air > 0.05)
    rgb[thin] = glow
    px[..., 3][thin] = (np.round(air[thin] * 12) / 12 * 255).astype(np.uint8)              # the air round it
    px[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return px


BORE = {"w_portal_gun": 14, "w_gravity_gun": 15}                                        # rows of the pictures as lily_lit cuts them out


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
