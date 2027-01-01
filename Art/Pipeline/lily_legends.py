"""The sun sword, the thunder hammer, the wicked knife and the angel blades drawn again after the user's pictures (2027-01-01). All point left.
The sword and the hammer are mirror images above and below the grip's row (only the light differs). lily_finds takes them from here; the light of
the sun's stone and of the hammer's sign swells and sinks (glow_frame; lily_lit.py makes the sheets).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_storied import blade

lf.M.update({                                                                           # light, base, shade, line
    "ugold": ("fff3a0", "f6c22c", "c0801a", "54300a"),
    "usun": ("ffffff", "e6f0d2", "c2d2a4", "3c4a2a"),                                   # the sun sword's pale blade: toward the light and away
    "uflat": ("d4e2b6", "a4b886", "7c9262", "3c4a2a"),
    "ugreen": ("7ed8a4", "2f8a60", "1c6044", "0c3024"),
    "uglow": ("f2fff4", "86ffae", "2ee070", "0c3024"),
    "ustone": ("c6c8c6", "8f9391", "656a69", "2a2d2e"),
    "ubronze": ("d69a5c", "96602e", "633a1a", "2a180a"),
    "uwood": ("d08a4a", "9a5a28", "6a3816", "2a1408"),
    "ublack": ("666c7a", "343842", "1e2128", "0b0c10"),
    "udark": ("d8ccc6", "8a7c7a", "574b4e", "17121a"),                                  # the knife's dark steel, warm in the light
    "udeep": ("8a7a78", "5c4f52", "3a3036", "17121a"),
    "uember": ("ffb060", "c06a30", "7c3e20", "17121a"),
    "ured": ("ff8a70", "f02a20", "a01414", "3a0808"),
    "uleather": ("b07848", "7c4c2a", "523018", "221208"),
    "ublue": ("8cb4ff", "3f68d0", "294a9e", "14245c"),
})


def both(c, s, pts):
    return [(x, c + s * y) for x, y in pts]


def roll(a, x0, x1, c, half, mat, bands=0):
    """Something round along the grip's row; bands = every how many columns a turn of its wrapping lies in shadow."""
    for x in range(x0, x1 + 1):
        for y in range(-half, half + 1):
            t = 0 if y == -half else 2 if y == half else 1
            a.put(x, c + y, mat, min(2, t + 1) if bands and (x - x0) % bands == bands - 1 else t)


def sun_sword(a):
    """A pale blade with a spearhead for a point, gripped by two long gold tongues, out of a sun: sixteen wavy rays round a green disc with a lit
    stone in a six-pointed star."""
    c, sx = a.h // 2, 101
    blade(a, c, [(1, 0), (3, 1), (12, 5.6), (15, 6), (24, 3.6), (28, 3), (90, 4)], (27, 90), (48, 74), ("usun", "uflat"))
    for s in (-1, 1):                                                                   # the spearhead: a lozenge raised in its middle
        P(a, both(c, s, [(6, 0), (14, 3), (26, 0)]), "usun" if s < 0 else "uflat", 0 if s < 0 else 2)
        L(a, both(c, s, [(5, 0), (14, 3), (26, 0)]), "uflat", 0 if s < 0 else 1)
    L(a, [(3, c), (26, c)], "usun", 1)
    for k in range(8):                                                                  # the rays: each leans to and fro on its way out
        t = math.pi * (k + 0.5) / 8
        long = k % 2 == 0
        n = (23 if long else 20) - max(0, k - 4) * 2                                      # (shorter toward her face)
        for s in (-1, 1):
            for i in range(0, 2 * (n - 9)):
                r = 9 + i / 2
                w = 1.35 * math.sin((r - 9) / (n - 9) * math.pi * 1.7) * (1 if k < 4 else -1)
                x, y = sx - r * math.cos(t) + w * math.sin(t), r * math.sin(t) + w * math.cos(t)
                thick = 1 if r > n - 5 else 2
                for q in range(thick):                                                  # (the second row lies on its side away from the light)
                    u = x + (q if abs(math.cos(t)) < 0.7 else 0)
                    v = y + (q if abs(math.cos(t)) >= 0.7 else 0)
                    a.put(int(round(u)), c + s * int(round(v)), "ugold", (0 if s < 0 else 1) if q == 0 else (1 if s < 0 else 2))
    for s in (-1, 1):                                                                   # the tongues along the blade
        P(a, both(c, s, [(66, 3), (74, 2), (90, 1), (92, 6), (84, 5), (76, 5)]), "ugold", 1)
        L(a, both(c, s, [(66, 3), (76, 5), (84, 5), (92, 6)]), "ugold", 0 if s < 0 else 2)
        L(a, both(c, s, [(70, 3), (90, 2)]), "ugold", 2 if s < 0 else 0)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d = np.hypot(xx - sx, yy - c)
    for y, x in zip(*np.nonzero(d < 11.4)):
        up = (x - sx) + (y - c)
        if d[y, x] >= 9.4:
            a.put(x, y, "ugold", 0 if up < -5 else 2 if up > 6 else 1)
        elif d[y, x] >= 8.4:
            a.put(x, y, "ugreen", 3)
        else:
            a.put(x, y, "ugreen", 2 if up < -7 else 1)
    for x, y in ((-7, 0), (-6, 0), (-5, 0), (-5, 1), (-4, 1), (-4, 5), (-3, 5), (-3, 4), (-2, 4), (-2, 3), (-3, 3)):     # the star's points round the stone
        for mx in (1, -1):
            for s in (1, -1):
                a.put(sx + mx * x, c + s * y, "ugreen", 0)
    for x in range(-2, 3):
        for y in range(-2, 3):
            if abs(x) + abs(y) < 4:
                a.put(sx + x, c + y, "uglow", 0 if x + y < -1 else 2 if x + y > 1 else 1)
    roll(a, 112, 117, c, 2, "ugold")                                                    # a gold collar, a slim wrapped grip right behind the sun, a round gold end
    L(a, [(114, c - 2), (114, c + 2)], "ugold", 2)
    roll(a, 118, 134, c, 1, "uleather", 3)
    roll(a, 135, 136, c, 2, "ugold")
    P(a, [(137, c - 1), (138, c - 2), (140, c - 2), (141, c - 1), (141, c + 1), (140, c + 2), (138, c + 2), (137, c + 1)], "ugold", 1)
    L(a, [(138, c - 2), (140, c - 2)], "ugold", 0), L(a, [(138, c + 2), (140, c + 2)], "ugold", 2)


def thunder_hammer(a):
    """A block of cracked stone between two drums that stand wider than it, studded gold bands at the necks, a green sign burning in a bronze
    diamond, a spike on top; a wooden haft with gold collars, a black grip and a gold cage for a pommel."""
    c = a.h // 2
    roll(a, 34, 90, c, 1, "uwood")
    for x in range(40, 70, 7):
        a.put(x, c, "uwood", 2), a.put(x + 1, c, "uwood", 2), a.put(x + 3, c - 1, "uwood", 1)
    for x0 in (34, 58):                                                                 # the collars
        roll(a, x0, x0 + 3, c, 3, "ugold"), roll(a, x0 + 1, x0 + 2, c, 2, "ugold")
        a.put(x0 + 1, c - 3, "ugold", 1), a.put(x0 + 1, c + 3, "ugold", 1)
    roll(a, 71, 87, c, 2, "ublack", 3)
    roll(a, 88, 89, c, 3, "ugold")
    for x, y in ((90, 1), (91, 2), (92, 3), (93, 3), (94, 3), (95, 2), (96, 1), (96, 0), (91, 0), (92, 0), (93, 1), (94, 1), (95, 0)):       # the cage: bars round a hollow
        for s in (-1, 1):
            a.put(x, c + s * y, "ugold", 0 if s < 0 and y else 1 if y < 2 else 2)
    for x, y in ((92, 1), (92, 2), (93, 2), (94, 2), (95, 1), (93, 0), (94, 0)):
        for s in (-1, 1):
            a.put(x, c + s * y, "ugold", 3)
    P(a, [(1, c), (7, c - 2), (7, c + 2)], "ustone", 1), L(a, [(1, c), (7, c - 2)], "ustone", 0), L(a, [(7, c - 3), (7, c + 3)], "ugold", 1)
    R(a, [8, c - 11, 33, c + 11], "ustone", 1)
    L(a, [(8, c - 11), (8, c + 11)], "ustone", 0), L(a, [(33, c - 11), (33, c + 11)], "ustone", 2)
    for s in (-1, 1):
        for x in range(9, 33):                                                          # the neck and its studs
            a.put(x, c + s * 11, "ublack", 1), a.put(x, c + s * 12, "ugold", (0 if s < 0 else 1) if x % 3 else 2), a.put(x, c + s * 13, "ublack", 1)
        P(a, both(c, s, [(7, 14), (34, 14), (36, 16), (36, 20), (35, 22), (6, 22), (5, 20), (5, 16)]), "ustone", 1)      # the drum: a ring, a waist, a face
        L(a, both(c, s, [(6, 14), (35, 14)]), "ustone", 0 if s < 0 else 1)
        L(a, both(c, s, [(5, 17), (36, 17)]), "ustone", 2)
        L(a, both(c, s, [(5, 18), (36, 18)]), "ustone", 0)
        L(a, both(c, s, [(6, 22), (35, 22)]), "ustone", 0 if s < 0 else 2)
        for x in range(8, 35, 5):
            a.put(x, c + s * 15, "ubronze", 0), a.put(x + 1, c + s * 15, "ubronze", 2)
        for x, y in ((9, 20), (10, 20), (17, 21), (24, 20), (25, 20), (31, 21), (14, 19), (29, 19)):
            a.put(x, c + s * y, "ustone", 2)
    for pts in ([(9, -7), (12, -6), (13, -8), (16, -9)], [(12, -6), (12, -4)], [(24, -10), (25, -8), (29, -7), (30, -4), (32, -3)], [(29, -7), (31, -9)],      # cracks, as stone will have them
                [(9, 3), (11, 5), (11, 7), (14, 9)], [(11, 7), (9, 9)], [(32, 2), (30, 4), (31, 7), (28, 8), (26, 10)], [(28, 8), (27, 6)], [(17, 9), (19, 10)]):
        L(a, [(x, c + y) for x, y in pts], "ustone", 2), a.__dict__.setdefault("cracks", []).append([(x, c + y) for x, y in pts])
        for x, y in pts[1:-1]:
            a.put(x + 1, c + y + 1, "ustone", 0)
    m = 20
    for y in range(-10, 11):                                                            # the diamond: a bronze frame round a dark hollow
        w = 10 - abs(y)
        for x in range(-w, w + 1):
            e = w - abs(x)
            a.put(m + x, c + y, "ubronze" if e < 2 else "ugreen", (0 if x + y < 0 else 2 if e == 0 else 1) if e < 2 else 3)
    for x, y, t in ((0, 7, 2), (0, 6, 1), (0, 5, 1), (1, 4, 1), (2, 3, 1), (3, 2, 1), (4, 1, 1), (5, 0, 1), (6, 0, 1), (7, 0, 2), (3, 4, 2), (4, 3, 2), (0, 1, 0), (0, 0, 0), (1, 0, 0), (0, 2, 1), (2, 0, 1)):
        for mx in (1, -1):
            for s in (1, -1):
                a.put(m + mx * x, c + s * y, "uglow", t)


# The dragon's head at its end, small enough to stand clear of her wrist.
HEAD = ("...h..h........",
        "...hh.hh.......",
        ".h.hhhhhhh.....",
        ".hhhbbKKbbhh...",
        "..hbbKRrbbbbhh.",
        "h.hbbbbbbbbbKbh",
        ".hhbbebbbbbbbbb",
        "..bbbebKKKKKKKK",
        "..bbbssshKKKhK.",
        "...bsssssssss..",
        "....dddddddd...")


def wicked_knife(a):
    """A broad dark blade with a barb on each side of its root, a knotted ring for a guard with four thorns, and a ribbed neck with spines down its back
    that bends into a dragon's head."""
    c = 19
    for x in range(1, 33):                                                              # the blade: two flats meeting in a bright ridge
        h = int(np.interp(x, [1, 5, 13, 23, 30, 33], [0, 1.2, 3, 4.6, 4.6, 3.4]) + 0.5)
        for y in range(-h, h + 1):
            a.put(x, c + y, *(("udark", 0) if y == -h or y == 0 else ("udark", 1) if y < 0 else ("udeep", 2) if y == h else ("udeep", 1)))
        if 12 < x < 28 and h > 2:                                                        # embers along the lower edge
            a.put(x, c + h, "uember", 1 if x % 9 < 5 else 2)
    for s in (-1, 1):
        P(a, both(c, s, [(31, 3), (25, 5), (22, 8), (28, 7), (32, 5)]), "udark", 1 if s < 0 else 2), L(a, both(c, s, [(22, 8), (28, 7), (32, 5)]), "udark", 0 if s < 0 else 1)
        P(a, both(c, s, [(36, 4), (33, 9), (31, 14), (37, 10), (40, 4)]), "udark", 1 if s < 0 else 2), L(a, both(c, s, [(31, 14), (33, 9), (36, 5)]), "udark", 0 if s < 0 else 1)
        P(a, both(c, s, [(40, 3), (43, 7), (47, 8), (44, 5), (43, 2)]), "udark", 1 if s < 0 else 2)
    path = [(41, 19), (47, 19), (50, 18), (52, 15.5), (52, 12)]                          # the neck
    for i in range(0, 61):
        f = i / 60 * 4
        k = min(3, int(f))
        x, y = (path[k][j] + (path[k + 1][j] - path[k][j]) * (f - k) for j in (0, 1))
        dx, dy = path[k + 1][0] - path[k][0], path[k + 1][1] - path[k][1]
        n = math.hypot(dx, dy)
        for q in np.arange(-2.6, 2.61, 0.5):
            rib = int(i / 60 * 21) % 3 == 2
            a.put(int(round(x - q * dy / n)), int(round(y + q * dx / n)), "udeep" if rib else "udark", 0 if q < -1.6 else (1 if q < 1.4 else 2))
    for y, row in enumerate(HEAD):
        for x, ch in enumerate(row):
            if ch != ".":
                mat, tone = {"h": ("udark", 0), "b": ("udark", 1), "s": ("udeep", 1), "d": ("udeep", 2), "K": ("udark", 3), "R": ("ured", 1), "r": ("ured", 0), "e": ("uember", 1)}[ch]
                a.put(48 + x, 5 + y, mat, tone)
    for x, y in ((46, 15), (48, 13)):                                                   # spines down the neck
        a.put(x, y, "udark", 0), a.put(x, y + 1, "udark", 0)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    k = 38
    d = np.hypot(xx - k, yy - c)
    for y, x in zip(*np.nonzero(d < 5.5)):
        a.put(x, y, "udark", 3 if 2.4 < d[y, x] < 3.5 else 0 if (x - k) + (y - c) < -2 else 1 if (x - k) + (y - c) < 4 else 2)
    for x, y in ((3, 0), (-3, 0), (0, 3), (0, -3)):                                     # the knot crosses over itself
        a.put(k + x, c + y, "udark", 1)
    a.put(k, c, "udark", 3)


def _wing_blade(a, root, c, way):
    """One blade from the guard at column root, running way (-1 = left): narrow at the guard, broad at the bend, then swept up to its point; gold round a
    blue field with scrolls."""
    W = lambda pts: [(root + way * x, c - y) for x, y in pts]
    P(a, W([(0, 2), (10, 1), (19, -1), (26, -1), (30, 2), (35, 9), (35, 2), (34, -4), (29, -8), (22, -8), (10, -5), (0, -3)]), "ugold", 1)
    L(a, W([(0, 2), (10, 1), (19, -1), (26, -1), (30, 2), (35, 9)]), "ugold", 0)
    L(a, W([(35, 2), (34, -4), (29, -8), (22, -8), (10, -5), (0, -3)]), "ugold", 2)
    P(a, W([(2, 0), (10, -1), (19, -3), (27, -3), (31, 0), (32, 0), (31, -4), (28, -6), (22, -6), (10, -3), (2, -1)]), "ublue", 1)
    L(a, W([(2, -1), (10, -3), (22, -6), (28, -6)]), "ublue", 2)
    for x, y in ((8, -2), (9, -1), (10, -2), (14, -4), (15, -3), (16, -3), (17, -4), (21, -5), (22, -4), (23, -4), (24, -5), (28, -4), (29, -3), (30, -3), (30, -2)):    # scrolls
        a.put(root + way * x, c - y, "ublue", 0)
    P(a, W([(-2, 4), (0, 3), (0, -4), (-2, -5)]), "ugold", 1), L(a, W([(-2, 4), (0, 3)]), "ugold", 0), L(a, W([(-2, -5), (0, -4)]), "ugold", 2)


def angel_blade(a):
    c = 11
    roll(a, 41, 51, c, 1, "uleather", 3)
    _wing_blade(a, 38, c, -1)
    roll(a, 52, 53, c, 2, "ugold")


def angel_joined(a):
    c, m = 11, a.w // 2
    roll(a, m - 8, m + 8, c, 1, "uleather", 3)
    _wing_blade(a, m - 10, c, -1), _wing_blade(a, m + 10, c, 1)


NEW = {"w_sun_sword": (sun_sword, (144, 53), (123, 26)), "w_thunder_hammer": (thunder_hammer, (99, 47), (79, 23)), "w_wicked_knife": (wicked_knife, (66, 37), (46, 19)),
       "w_angel_blades": (angel_blade, (56, 23), (46, 11)), "w_angel_joined": (angel_joined, (97, 23), (48, 11))}


# What glows: its middle on the canvas, how far one swell of light reaches before the next follows, and how far its shine falls on what lies round it.
GLOWS = {"w_sun_sword": ((101, 26), 26, 12), "w_thunder_hammer": ((20, 23), 34, 17)}
DEEP, FULL, WHITE = np.array([20.0, 104, 62]), np.array([70.0, 246, 146]), np.array([236.0, 255, 242])


def glow_frame(id_, t):
    """It at moment t (0-1) of one slow swell of light, which starts in the middle and runs outward: along the star or the sign, and on the hammer
    on into the cracks of the stone."""
    fn, size, _ = NEW[id_]
    (mx, my), reach, shine = GLOWS[id_]
    a = lf.Art(*size)
    fn(a)
    px = a.render()
    cracks = lf.Art(*size)
    for pts in getattr(a, "cracks", []):
        L(cracks, pts, "uglow", 1)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d = np.hypot(xx - mx, yy - my)
    v = 0.5 + 0.5 * np.cos((t - d / reach) * math.tau)                                    # how bright the light is here now
    lamp = a.mat == "uglow"
    if id_ == "w_sun_sword":
        lamp = lamp | ((a.mat == "ugreen") & (a.tone == 0))
    solid = px[..., 3] > 0
    rgb = px[..., :3].astype(float)
    heart = np.clip(1.25 - d / (3.5 if id_ == "w_sun_sword" else 6), 0, 1)
    low = 0.5 if id_ == "w_sun_sword" else 0.3                                           # (the star never goes out)
    k = (low + (1 - low) * v)[..., None]
    light = DEEP + (FULL - DEEP) * k
    light = light + (WHITE - light) * (heart * (0.45 + 0.55 * v))[..., None]
    fall = np.clip(1 - d / shine, 0, 1) * (0.5 + 0.5 * math.cos(t * math.tau - 0.6))      # its shine on the metal and stone
    rgb = rgb + (FULL - rgb) * (0.34 * fall * solid)[..., None]
    vein = (cracks.mat == "uglow") & (a.mat == "ustone")
    rgb[vein] = (rgb + (FULL - rgb) * (0.85 * v ** 2 * np.clip(1.35 - d / shine, 0, 1))[..., None])[vein]
    rgb[lamp] = light[lamp]
    px = px.copy()
    px[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return px


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
