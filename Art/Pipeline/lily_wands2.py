"""The eight special wands drawn again after pictures (2027-01-01). All point left, one hand. In the game since the same day
(lily_wands.py hands them on).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_band import grid
from lily_oddments import curve

lf.M.update({                                                                           # light, base, shade, line
    "waelder": ("a88468", "66493a", "412c25", "1a0e0c"),
    "wabone": ("fff6dc", "e2d0a4", "aa9468", "453620"),
    "waholly": ("b07850", "70432c", "46281e", "1a0d0a"),
    "waember": ("fff2a0", "ff9c38", "d0481c", "4c1608"),
    "wavine": ("e8b880", "b07c48", "74492a", "2e1a0e"),
    "wavdark": ("a06c44", "74482c", "4e2e1e", "24130c"),
    "waleaf": ("c0f088", "62b040", "34743a", "123018"),
    "waash": ("c48a60", "8a5638", "5a3424", "22110b"),
    "watape": ("fffbe8", "e8dfc0", "b4a684", "4c4430"),
    "wayew": ("fff8e4", "e6d6b0", "ae9a74", "463a28"),
    "wapink": ("ffc4dc", "f06ea4", "b43c78", "4c1434"),
    "wagold": ("fff4a8", "f2c238", "b47c1c", "4a2c08"),
    "wared": ("ff9a88", "e0303c", "981a2c", "3e0812"),
    "wawhite": ("ffffff", "eceef6", "b4bacc", "3c4258"),
    "wagreen": ("a8f0a0", "3cb058", "1e7444", "0c3020"),
    "wablack": ("8c8aa0", "2c2a36", "1a1820", "08070b"),
    "walilac": ("f2dcff", "bc88ec", "7c4cb4", "2e1650"),
})


def turned(a, mid, prof, mat):
    """Something turned on a lathe: mid and prof are (x, y) and (x, half-height) points; lit along its top, shaded along its foot. -> its mask."""
    xx, yy = grid(a)
    xs = np.arange(a.w)
    m, h = np.interp(xs, *zip(*mid)), np.interp(xs, *zip(*prof))
    v = yy - np.floor(m[xx] + 0.5)
    n = np.floor(h[xx] + 0.5)
    got = (xx >= prof[0][0]) & (xx <= prof[-1][0]) & (abs(v) <= n)
    a.fill(got, mat, 1), a.fill(got & (v <= -n * 0.5) & ((n > 0) | (v < 0)), mat, 0), a.fill(got & (v >= n * 0.5) & (n > 0), mat, 2)
    return got


def node(a, x, c, r, mat):
    """A knot of carved berries round the stick: three round bumps across it, each lit on its own, dark between them."""
    xx, yy = grid(a)
    got = np.hypot((xx - x) / (r * 0.85 + 0.5), (yy - c) / (r + 0.3)) <= 1
    a.fill(got, mat, 1)
    a.fill(got & (yy - c < -r * 0.35), mat, 0), a.fill(got & (yy - c > r * 0.4), mat, 2)
    if r >= 2:
        a.put(x, c, mat, 3), a.put(x - 1, c - 1, mat, 0), a.put(x + 1, c + 1, mat, 1)
        a.put(x + 1, c - 1, mat, 2)
    if r >= 3:
        a.put(x - 2, c + 1, mat, 3), a.put(x + 2, c - 1, mat, 3), a.put(x - 2, c, mat, 0), a.put(x + 2, c + 1, mat, 0)


def elder_wand(a):
    """Dark old elder: a long thin stick with knots of carved berries at even steps, each a little bigger than the last; before her hand a length of bone
    let into it with worn runes; a knobbed grip that spreads at its end."""
    c = 7
    turned(a, [(0, c)], [(2, 0), (20, 0), (21, 1), (47, 1), (48, 2), (56, 2), (58, 2), (60, 3), (62, 4), (63, 3)], "waelder")
    L(a, [(10, c + 1), (20, c + 1)], "waelder", 2)
    for x, r in ((9, 1.0), (16, 2.0), (24, 2.0), (32, 3.0), (43, 3.0), (56, 3.0)):
        node(a, x, c, r, "waelder")
    R(a, [35, c - 1, 40, c + 1], "wabone", 1), L(a, [(35, c - 1), (40, c - 1)], "wabone", 0), L(a, [(35, c + 1), (40, c + 1)], "wabone", 2)
    for x, y in ((36, 0), (38, 0), (39, 0)):
        a.put(x, c + y, "wabone", 3)
    for x in (59, 61):
        L(a, [(x, c - 1), (x, c + 2)], "waelder", 2)
    a.put(63, c, "waelder", 3)


def feather_wand(a):
    """Dark holly: a plain smooth stick drawn out fine, and behind a ragged edge of bark a rough grip with long ridges and a knuckled end. The feather inside
    glows through a crack where the two meet."""
    c = 7
    turned(a, [(0, c)], [(2, 0), (12, 0), (13, 1), (30, 1), (34, 2), (37, 2)], "waholly")
    turned(a, [(0, c)], [(37, 3), (41, 3), (44, 2), (53, 2), (56, 3), (58, 4), (61, 4), (62, 3)], "waholly")
    for x, y in ((35, -2), (36, -3), (34, 1), (36, 3), (35, 2)):                             # the ragged edge of the bark
        a.put(x, c + y, "waholly", 0 if y < 0 else 2)
    for pts in ([(39, -1), (43, -1)], [(42, 1), (49, 1)], [(47, -1), (54, -1)], [(53, 1), (56, 2)], [(57, -2), (57, 0)], [(60, -2), (60, 1)]):
        L(a, [(x, c + y) for x, y in pts], "waholly", 3)
    for x, y in ((58, -3), (61, -2), (55, -2)):
        a.put(x, c + y, "waholly", 0)
    crack = [(27, 0), (29, 0), (30, -1), (32, -1), (33, 0), (36, 0), (38, 1), (40, 1)]
    L(a, [(x, c + y) for x, y in crack], "waember", 2), L(a, [(x, c + y) for x, y in crack[1:-1]], "waember", 1), L(a, [(x, c + y) for x, y in crack[3:6]], "waember", 0)


def vine_wand(a):
    """Warm vine wood, one thick tendril carved out of the same wood winding along it from her hand to the tip, with carved leaves lying flat on it, and one
    green leaf that is not carved."""
    c = 9
    turned(a, [(0, c)], [(2, 0), (7, 0), (8, 1), (24, 1), (25, 2), (60, 2), (62, 3), (63, 2)], "wavdark")
    for x in range(7, 62):                                                              # the tendril: over the front going down, hidden going up
        t = (x - 7) / 9.5 * 2 * math.pi
        amp = 1.6 if x < 24 else 3.0
        y = -math.cos(t) * amp
        if math.sin(t) > -0.35:
            y = int(round(c + y))
            a.put(x, y, "wavine", 0), a.put(x, y + 1, "wavine", 1)
    for x, s in ((18, -1), (31, 1), (40, -1), (59, 1)):                                          # carved leaves
        P(a, [(x, c + s), (x - 2, c + 3 * s), (x - 6, c + 3 * s), (x - 4, c + s)], "wavine", 0 if s < 0 else 1), L(a, [(x - 1, c + 2 * s), (x - 5, c + 2 * s)], "wavine", 2 if s < 0 else 3)
    P(a, [(27, c - 2), (26, c - 5), (21, c - 7), (22, c - 4)], "waleaf", 1), L(a, [(21, c - 7), (25, c - 6), (26, c - 4)], "waleaf", 0), L(a, [(23, c - 5), (26, c - 3)], "waleaf", 2)


def mended_wand(a):
    """Snapped in the middle and put together with far too much sticky tape: the front half points too high, splinters stick out either side of the
    bandage, one end of the tape hangs loose. The back half is well turned: a ring, and a grip that widens to a flat end."""
    c = 13
    turned(a, [(2, 4), (26, 10)], [(2, 0), (8, 0), (9, 1), (26, 1)], "waash")
    turned(a, [(0, c)], [(29, 1), (38, 1), (39, 2), (40, 3), (41, 2), (43, 2), (54, 2), (58, 3), (62, 3)], "waash")
    L(a, [(40, c - 2), (40, c + 2)], "waash", 2), L(a, [(61, c - 3), (61, c + 3)], "waash", 2), L(a, [(62, c - 3), (62, c + 2)], "waash", 0), L(a, [(45, c), (52, c)], "waash", 2), L(a, [(31, c), (36, c)], "waash", 2)
    for x0, y0, x1, y1 in ((20, 5, 24, 8), (20, 13, 24, 12), (37, 16, 33, 14), (36, 9, 32, 11)):                                         # splinters
        L(a, [(x0, y0), (x1, y1)], "waash", 0 if y0 < 12 else 1)
    P(a, [(22, 7), (26, 7), (34, 10), (34, 15), (30, 16), (22, 12)], "watape", 1)                     # the bandage
    L(a, [(22, 7), (26, 7), (34, 10)], "watape", 0), L(a, [(22, 12), (30, 16), (34, 15)], "watape", 2)
    for p in ([(25, 8), (23, 12)], [(28, 9), (26, 13)], [(31, 10), (28, 14)], [(25, 13), (32, 10)]):
        L(a, p, "watape", 2)
    P(a, [(27, 15), (30, 16), (29, 20), (30, 22), (27, 21), (26, 18)], "watape", 1), L(a, [(27, 15), (26, 18), (27, 21)], "watape", 0), L(a, [(28, 22), (30, 22)], "watape", 2)


def claw_wand(a):
    """Pale yew, straight and thin; then a length carved like a spine with dark gaps; then a grip of bone that flares like a knuckle on either side and ends
    in a hooked talon."""
    c = 9
    turned(a, [(0, c)], [(2, 0), (9, 0), (10, 1), (24, 1), (25, 2), (38, 2), (41, 4), (42, 4), (45, 2), (53, 2), (56, 4)], "wayew")
    for k, x in enumerate(range(25, 38, 3)):                                             # the gaps
        L(a, [(x, c - 1), (x + 1, c)], "wayew", 3), a.put(x + 2, c + 1, "wayew", 3)
    L(a, [(40, c - 2), (42, c + 2)], "wayew", 2), L(a, [(46, c), (52, c)], "wayew", 2)
    xx, yy = grid(a)
    pts = curve([(56, c - 1), (60, c - 1), (63, c + 2), (63, c + 6), (60, c + 10)], 12)                # the talon
    got = np.zeros((a.h, a.w), bool)
    for k, (x, y) in enumerate(pts):
        got |= np.hypot(xx - x, yy - y) <= 4.3 * (1 - k / (len(pts) - 1)) ** 0.75 + 0.3
    a.fill(got, "wayew", 1)
    up, left = np.roll(got, 1, 0), np.roll(got, 1, 1)
    down, right = np.roll(got, -1, 0), np.roll(got, -1, 1)
    a.fill(got & ~up, "wayew", 0), a.fill(got & (~down | ~right), "wayew", 2)
    L(a, [(58, c - 1), (61, c + 1)], "wayew", 3), a.put(56, c - 4, "wayew", 0), a.put(57, c - 5, "wayew", 0), L(a, [(60, c + 9), (61, c + 8)], "wablack", 1)


def star_wand(a):
    """A pink rod with a ring on it, a gold star folded into facets standing in the ring, two small white wings on the ring's sides, a red stone in a gold
    setting under it, a gold foot with a red point. (Its ribbon hangs from the setting: lily_wands.ribbon.)"""
    c, cx = 17, 14
    xx, yy = grid(a)
    for s in (-1, 1):                                                                   # wings: three feathers each, swept toward the tip
        for k, (x0, y0, x1, y1) in enumerate(((18, 11, 2, 17), (20, 11, 7, 16), (22, 10, 13, 14))):
            P(a, [(x0, c + s * y0), (x0 - 4, c + s * (y0 - 1)), (x1, c + s * y1), (x1 + 4, c + s * y1)], "wawhite", 0 if s < 0 else 1)
            L(a, [(x0, c + s * y0), (x1 + 4, c + s * y1)], "wawhite", 2)
    d = np.hypot(xx - cx, yy - c)
    for m in (d <= 9.4,):                                                               # (nothing of them inside the ring)
        a.mat[m] = ""
    ring = (d <= 12.2) & (d > 9.4)
    a.fill(ring, "wapink", 1), a.fill(ring & ((xx - cx) + (yy - c) < -6) & (d > 10.6), "wapink", 0), a.fill(ring & ((xx - cx) + (yy - c) > 6) & (d > 10.8), "wapink", 2), a.fill(ring & ((xx - cx) + (yy - c) > 6) & (d <= 10.2), "wapink", 0)
    tip = lambda k, r: (cx + r * math.cos(math.pi + k * math.pi / 5), c + r * math.sin(math.pi + k * math.pi / 5))
    P(a, [tip(k, 9.8 if k % 2 == 0 else 4.6) for k in range(10)], "wagold", 1)
    for k in range(0, 10, 2):                                                           # each arm folded: one side in the light
        for s in (-1, 1):
            m = a.mask("poly", [tip(0, 0), tip(k, 9.8), tip(k + s, 4.6)])
            light = math.cos(math.pi + (k + s * 0.5) * math.pi / 5 - math.radians(225))
            a.fill(m, "wagold", 0 if light > 0.45 else 2 if light < -0.35 else 1)
    turned(a, [(0, c)], [(26, 2), (28, 3), (32, 3), (34, 2)], "wagold")
    a.fill(np.hypot(xx - 30, yy - c) < 2.6, "wared", 1), a.put(29, c - 1, "wared", 0), a.put(31, c + 1, "wared", 2), a.put(30, c + 2, "wared", 2)
    turned(a, [(0, c)], [(35, 1), (57, 1)], "wapink"), turned(a, [(0, c)], [(56, 2), (60, 2), (61, 1)], "wagold"), turned(a, [(0, c)], [(61, 1), (62, 1), (64, 0)], "wared")
    L(a, [(58, c - 1), (58, c + 2)], "wagold", 2)


def mint_wand(a):
    """A candy cane licked to a point: broad red stripes with a thin one beside each, winding round it, its crook behind her hand, a green ribbon tied in
    front of it."""
    c = 9
    xx, yy = grid(a)
    line = [(x, c) for x in range(2, 52)] + curve([(52, c), (58, c + 1), (62, c + 6), (60, c + 12), (54, c + 13), (51, c + 9)], 8)
    best, at, off = np.full((a.h, a.w), 99.0), np.zeros((a.h, a.w)), np.zeros((a.h, a.w))
    run = 0.0
    for k, (x, y) in enumerate(line):
        if k:
            run += math.hypot(x - line[k - 1][0], y - line[k - 1][1])
        x1, y1 = line[min(k + 1, len(line) - 1)]
        x0, y0 = line[max(k - 1, 0)]
        n = math.hypot(x1 - x0, y1 - y0) + 1e-6
        d = np.hypot(xx - x, yy - y)
        m = d < best
        best[m], at[m] = d[m], run
        off[m] = (((yy - y) * (x1 - x0) - (xx - x) * (y1 - y0)) / n)[m]
    wide = np.clip(0.4 + at * 0.16, 0, 2.5)
    got = best <= wide
    shade = np.where(off < -wide * 0.45, 0, np.where(off > wide * 0.45, 2, 1))
    for y, x in zip(*np.nonzero(got)):
        q = (at[y, x] + off[y, x] * 1.1) % 9
        a.put(x, y, "wared" if q < 4 or 5.6 <= q < 6.5 else "wawhite", int(shade[y, x]))
    for s in (-1, 1):                                                                   # the ribbon
        P(a, [(37, c + s * 2), (32, c + s * 5), (33, c + s * 8), (36, c + s * 8), (38, c + s * 4)], "wagreen", 1)
        P(a, [(39, c + s * 2), (42, c + s * 4), (43, c + s * 7), (40, c + s * 6)], "wagreen", 2)                                                       # a tail
        R(a, [34, min(c + s * 6, c + s * 7), 35, max(c + s * 6, c + s * 7)], "wagreen", 3), L(a, [(37, c + s * 2), (32, c + s * 5), (32, c + s * 6)], "wagreen", 0)
    R(a, [37, c - 2, 39, c + 2], "wagreen", 1), L(a, [(37, c - 2), (37, c + 2)], "wagreen", 0), L(a, [(39, c - 2), (39, c + 2)], "wagreen", 2)


def bloom(a, x, y, mat, eye, r=4.6):
    """A flower of five broad petals with a notch in each, turned toward us."""
    xx, yy = grid(a)
    d, q = np.hypot(xx - x, yy - y), np.arctan2(yy - y, xx - x)
    wave = np.abs(np.cos((q + 0.3) * 2.5))
    got = d <= r * (0.72 + 0.34 * wave)
    a.fill(got, mat, 1), a.fill(got & ((xx - x) + (yy - y) < -r * 0.55), mat, 0), a.fill(got & ((xx - x) + (yy - y) > r * 0.6), mat, 2)
    a.fill(got & (wave < 0.22) & (d > 1.5), mat, 2)
    a.fill(d < 1.6, eye, 1), a.put(x, y, eye, 0)


def conjurer_wand(a):
    """A glossy black rod with white ends, and out of its front end a whole bunch of flowers that was not there a moment ago: a red one, a yellow one, a
    lilac one, feathery leaves between."""
    c = 14
    turned(a, [(0, c)], [(20, 2), (62, 2)], "wablack")
    L(a, [(27, c - 1), (55, c - 1)], "wablack", 0), L(a, [(27, c - 2), (55, c - 2)], "wablack", 1)
    for x0, x1 in ((20, 26), (56, 62)):
        turned(a, [(0, c)], [(x0, 2), (x1, 2)], "wawhite")
    for pts in ([(21, c - 1), (19, c - 6), (21, c - 11), (24, c - 8), (23, c - 3)], [(21, c + 1), (19, c + 6), (21, c + 11), (24, c + 8), (23, c + 3)], [(19, c - 1), (10, c - 5), (3, c - 7), (7, c - 2)], [(19, c + 1), (10, c + 5), (3, c + 7), (7, c + 2)]):
        up = pts[2][1] < c
        P(a, pts, "waleaf", 1 if up else 2), L(a, [pts[0], pts[1], pts[2]], "waleaf", 0 if up else 1), L(a, [((pts[0][0] + pts[-1][0]) // 2, (pts[0][1] + pts[-1][1]) // 2), pts[2]], "waleaf", 2 if up else 3)
    bloom(a, 14, c - 8, "wared", "wagold"), bloom(a, 14, c + 8, "walilac", "wagold"), bloom(a, 7, c, "wagold", "wared", 5)
    P(a, [(13, c - 2), (20, c - 2), (20, c + 2), (13, c + 2)], "wagreen", 1), L(a, [(13, c - 2), (20, c - 2)], "wagreen", 0), L(a, [(13, c + 2), (20, c + 2)], "wagreen", 2), L(a, [(13, c), (19, c)], "wagreen", 2)


NEW = {"w_elder_wand": (elder_wand, (66, 15), (49, 7)), "w_feather_wand": (feather_wand, (65, 15), (48, 7)), "w_vine_wand": (vine_wand, (66, 19), (49, 9)),
       "w_mended_wand": (mended_wand, (65, 25), (48, 13)), "w_claw_wand": (claw_wand, (69, 22), (49, 9)), "w_star_wand": (star_wand, (67, 35), (48, 17)),
       "w_mint_wand": (mint_wand, (67, 26), (46, 9)), "w_conjurer_wand": (conjurer_wand, (65, 29), (46, 14))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
