"""Four storied swords drawn again (2026-12-31), traced on the user's pictures turned level (their widths measured along the blade; both halves are mirror images): the king's sword, the reforged one, the wizard's and the
little elven blade (plain, and shining). Point left; one of our pixels is about a hundredth of the long ones. The blades are drawn half as broad again as
the real ones, which would be too thin at her size. Drawing only so far: lily_finds takes the old ones from lily_weapons2.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_keys import lit

lf.M.update({                                                                           # light, base, shade, line
    "sblade": ("ffffff", "dfe8f0", "bccad8", "28303e"),                                 # the flat toward the light ...
    "sflat": ("c4d0de", "93a3b8", "6a7a92", "28303e"),                                  # ... and the one away from it
    "gblade": ("ffffff", "c4f2ff", "84d4ff", "1c50b0"),
    "gflat": ("8cdcff", "4cb0f4", "2c80d8", "1c50b0"),
    "ssteel": ("f6f8fa", "b6bfca", "717d8d", "232933"),
    "sbrass": ("fffbdc", "dcd2a0", "9a8c58", "3a3218"),
    "swire": ("a8b8cc", "6c7d94", "44536a", "1c2430"),
    "sblack": ("666c7a", "2e323c", "191b22", "08090c"),
    "sblue": ("6cb0e0", "2c6ea8", "1a4676", "0c2038"),
    "sjewel": ("b4b0ff", "5a4ce0", "30249a", "160f48"),
    "sbrown": ("9a5a48", "64302a", "3e1a18", "1a0a0a"),
})


def blade(a, c, prof, groove, glints=(), mats=("sblade", "sflat")):
    """A blade ground to two bevels: prof = (x, half width), groove = (from, to) of the fuller; glints = where light lies across it."""
    xs, hs = zip(*prof)
    hi, lo = mats
    half = lambda x: int(np.interp(x, xs, hs) + 0.5)
    for x in range(int(xs[0]), int(xs[-1]) + 1):
        h = half(x)
        thin = h > 1 and (half(x - 3) < h or half(x + 3) < h)                            # beside a step the new edge is still faint: it swells instead of jumping
        for y in range(h + 1):                                                          # both sides alike; only the light differs
            near = min([abs(x - g + y) for g in glints] or [99])                         # (light lies slantwise over the flats)
            below = min([abs(x - g - y) for g in glints] or [99])
            edge = y == h and h > 0
            a.put(x, c - y, *((lo, 1) if edge and thin else (hi, 0) if edge or near < 3 else (hi, 1)))
            a.put(x, c + y, *((lo, 2) if edge and thin else (hi, 2) if edge else (lo, 0) if below < 3 else (lo, 1)))
        if h == 0:
            a.put(x, c, hi, 0)
        elif groove[0] <= x <= groove[1]:                                               # the fuller, on the middle row
            a.put(x, c, lo, 2)
        else:
            a.put(x, c, hi, 2)


def even(a, c, x0, x1):
    """Whatever is drawn from column x0 to x1: its lower half takes the outline of the upper one."""
    for x in range(x0, x1 + 1):
        for y in range(1, c + 1):
            up, down = str(a.mat[c - y, x]), str(a.mat[c + y, x])
            if up != down:
                a.mat[c + y, x], a.tone[c + y, x] = a.mat[c - y, x], min(2, int(a.tone[c - y, x]) + 1)


def bar(a, x0, x1, c, half, mat):
    for x in range(x0, x1 + 1):
        for y in range(-half, half + 1):
            a.put(x, c + y, mat, 0 if y == -half + (half > 1) else 2 if y == half else 1)


def king(a):
    """A long plain blade with a deep fuller, a pale brass cross that swells at its middle and ends, a wire-bound grip, a round pommel with a lattice."""
    c = 15
    blade(a, c, [(1, 0), (2, 1), (5, 2), (17, 2.5), (52, 3.5), (86, 4)], (11, 86), (27, 68))
    for s in (-1, 1):
        W = lambda *p: [(x, c + s * y) for x, y in p]
        lit(a, W((86, 0), (86, 5), (87, 9), (86, 12), (89, 12), (88, 9), (89, 5), (89, 0)), "sbrass", None, None)
        L(a, W((86, 0), (86, 5), (87, 6), (87, 11), (86, 12)), "sbrass", 0), L(a, W((89, 0), (89, 5), (88, 6)), "sbrass", 2)
        L(a, W((86, 12), (89, 12)), "sbrass", 0 if s < 0 else 2)
    for x in range(90, 104):
        h = 2 if x < 100 else 1
        for y in range(-h, h + 1):
            a.put(x, c + y, "swire", (0 if y == -h else 2 if y == h else 1) if x % 2 else (1 if y < 1 else 2))
    P(a, [(104, c - 2), (106, c - 4), (110, c - 4), (112, c - 2), (112, c + 2), (110, c + 4), (106, c + 4), (104, c + 2)], "sbrass", 1)
    L(a, [(104, c - 2), (106, c - 4), (110, c - 4)], "sbrass", 0), L(a, [(112, c), (112, c + 2), (110, c + 4), (106, c + 4)], "sbrass", 2)
    for y in range(-2, 3):
        for x in range(-2, 3):
            if abs(x) + abs(y) < 4:
                a.put(108 + x, c + y, "swire" if (x + y) % 2 else "sbrass", 2 if (x + y) % 2 else 1)
    even(a, c, 86, 113)


RUNES = ("#.#", "##.", "#.."), ("##.", "#.#", "#.."), (".#.", "###", "..#"), ("#..", "##.", "#.#"), ("#.#", ".#.", "#.#"), ("##.", ".#.", ".##")


def reforged(a):
    """A long even taper with words cut along it, a tall slim cross that opens into a fan at each end, black leather, then bare steel to a fan-shaped pommel."""
    c = 17
    blade(a, c, [(1, 0), (4, 1), (16, 1.5), (40, 2.5), (68, 3.5), (88, 4)], (8, 38), (20, 60))
    x = 40
    for k in range(11):
        if k not in (2, 5, 8):
            for y, row in enumerate(RUNES[(k * 5 + k // 4) % 6]):
                for q, ch in enumerate(row):
                    if ch == "#":
                        a.put(x + q, c - 1 + y, "swire", 2)
        x += 4
    for s in (-1, 1):
        W = lambda *p: [(x, c + s * y) for x, y in p]
        lit(a, W((89, 0), (90, 5), (91, 7), (91, 10), (89, 12), (88, 14), (90, 15), (93, 15), (95, 14), (94, 12), (92, 10), (92, 7), (93, 5), (94, 0)), "ssteel", None, None)
        L(a, W((90, 5), (91, 7), (91, 10), (89, 12), (88, 14)), "ssteel", 0), L(a, W((93, 5), (92, 8), (92, 10), (94, 12), (95, 14)), "ssteel", 2)
        L(a, W((89, 15), (94, 15)), "ssteel", 0 if s < 0 else 2)
        for x, y in ((91, 12), (90, 13), (92, 13), (93, 14), (91, 14)):
            a.put(x, c + y * s, "sblack", 1)
    P(a, [(86, c), (90, c - 3), (95, c), (90, c + 3)], "ssteel", 1), L(a, [(86, c), (90, c - 3), (94, c - 1)], "ssteel", 0), L(a, [(87, c), (94, c)], "ssteel", 0), L(a, [(88, c + 2), (90, c + 3), (94, c + 1)], "ssteel", 2)
    for x in range(95, 107):
        for y in range(-2, 3):
            a.put(x, c + y, "sblack", 3 if x % 3 == 0 and y > -2 else 0 if y == -1 else 2 if y == 2 else 1)
    bar(a, 107, 108, c, 2, "ssteel")
    bar(a, 109, 114, c, 1, "ssteel"), L(a, [(109, c), (114, c)], "ssteel", 2)
    P(a, [(113, c), (116, c - 2), (117, c - 5), (120, c - 3), (121, c), (120, c + 3), (117, c + 5), (116, c + 2)], "ssteel", 1)
    L(a, [(114, c - 1), (116, c - 2), (117, c - 5), (120, c - 3)], "ssteel", 0), L(a, [(121, c), (120, c + 3), (117, c + 5)], "ssteel", 2)
    for x, y in ((117, -2), (118, 0), (119, -2), (117, 2), (119, 2), (116, 0), (118, -3), (118, 3)):
        a.put(x, c + y, "sblack", 1)
    even(a, c, 86, 122)


def wizard(a):
    """A leaf-shaped blade that narrows and flares again before the hilt, a cross swept forward like a bow with a violet stone, scalloped blue leather, a
    steel neck and a drop for a pommel."""
    c = 14
    blade(a, c, [(1, 0), (4, 1), (11, 2), (20, 3), (32, 3.5), (58, 3.5), (70, 3), (84, 3), (87, 4), (89, 5), (90, 5), (91, 3.4), (95, 3)], (12, 94), (30, 74))
    for s in (-1, 1):
        out = [(92, 12.5), (94.5, 10), (96.6, 6), (97.6, 2), (97.6, 0)]
        inn = [(94, 0), (94.6, 2.4), (94, 6), (92.6, 9), (90.4, 11.4)]
        lit(a, [(x, c + s * y) for x, y in out + inn], "ssteel", None, None)
        L(a, [(x, c + s * y) for x, y in inn], "ssteel", 0), L(a, [(x, c + s * y) for x, y in out[1:]], "ssteel", 2)
    P(a, [(90, c), (94, c - 2), (98, c - 2), (98, c + 2), (94, c + 2)], "ssteel", 1), L(a, [(90, c), (94, c - 2), (98, c - 2)], "ssteel", 0), L(a, [(91, c + 1), (94, c + 2), (98, c + 2)], "ssteel", 2)
    a.put(94, c - 1, "sjewel", 0), a.put(93, c, "sjewel", 0), a.put(94, c, "sjewel", 1), a.put(95, c, "sjewel", 1), a.put(94, c + 1, "sjewel", 2)
    bar(a, 99, 99, c, 2, "ssteel")
    for x in range(100, 113):
        k = (x - 100) % 4
        for y in range(-2, 3):
            if not (abs(y) == 2 and k == 3):
                a.put(x, c + y, "sblue", 2 if (k - y) % 4 == 3 or y == 2 else 0 if y == -2 or (y == -1 and k < 2) else 1)
    bar(a, 113, 113, c, 2, "ssteel"), bar(a, 114, 116, c, 1, "ssteel")
    P(a, [(116, c - 1), (119, c - 3), (122, c - 2), (123, c), (122, c + 2), (119, c + 3), (116, c + 1)], "ssteel", 1)
    L(a, [(117, c - 2), (119, c - 3), (121, c - 2)], "ssteel", 0), a.put(119, c - 1, "ssteel", 0), a.put(120, c - 1, "ssteel", 0), L(a, [(123, c), (122, c + 2), (119, c + 3), (117, c + 2)], "ssteel", 2)
    even(a, c, 88, 99), even(a, c, 113, 124)


def elf(a, glow=False):
    """A short leaf of a blade with a tendril cut into it, flowing out into a small crescent of a guard; dark wood with pale leaves, a flared steel cap."""
    c = 12
    mats = ("gblade", "gflat") if glow else ("sblade", "sflat")
    blade(a, c, [(3, 0), (5, 1), (9, 2), (15, 3), (20, 4), (29, 4), (36, 3.2), (45, 2.8), (47, 3.4), (49, 5)], (9, 26), (16, 40), mats)
    ink = (mats[1], 2)
    for x, y in ((28, 1), (27, 0), (26, 1), (27, 2), (29, 2), (30, 1), (31, 0), (32, 0), (33, -1), (34, -1), (35, -1), (36, -1), (37, 0), (38, 0), (39, 0), (40, 1), (41, 1), (42, 1), (43, 1), (44, 0),
                 (45, 0), (46, 0), (47, -1), (48, -2)):
        a.put(x, c + y, *ink)
    for s in (-1, 1):
        lit(a, [(x, c + s * y) for x, y in ((50, 0), (48.6, 2), (49.6, 4), (49.4, 7), (48, 10), (51, 7.5), (52.4, 4), (52.6, 0))], "ssteel", None, None)
        L(a, [(x, c + s * y) for x, y in ((49, 2), (50, 4), (49.4, 7), (48, 10))], "ssteel", 0)
        L(a, [(x, c + s * y) for x, y in ((51, 7), (52, 4), (52, 1))], "ssteel", 2)
    a.put(51, c - 2, "sblack", 0), a.put(51, c, "sblack", 0), a.put(51, c + 2, "sblack", 0)
    for x in range(53, 66):
        for y in range(-2, 3):
            a.put(x, c + y, "sbrown", 0 if y == -2 else 2 if y == 2 else 1)
        k = (x - 53) % 4                                                                # pale leaves aslant over the wood
        for y in {0: (1, 2), 1: (0,), 2: (-1, -2)}.get(k, ()):
            a.put(x, c + y, "ssteel", 0 if y < 1 else 1)
    P(a, [(65, c - 2), (68, c - 4), (69, c - 2), (69, c + 2), (68, c + 4), (65, c + 2)], "ssteel", 1)
    L(a, [(65, c - 2), (68, c - 4)], "ssteel", 0), L(a, [(66, c - 1), (67, c - 1)], "ssteel", 0), L(a, [(69, c), (69, c + 2), (68, c + 4), (66, c + 2)], "ssteel", 2)
    even(a, c, 48, 52), even(a, c, 66, 70)
    if glow:
        from lily_beams import over
        on = np.isin(a.mat, mats)
        px = a.render()
        ys, xs = np.nonzero(on)
        yy, xx = np.mgrid[0:px.shape[0], 0:px.shape[1]]
        d = np.min(np.hypot(yy[..., None] - ys, xx[..., None] - xs), -1)
        colour = np.broadcast_to(np.array([70.0, 160.0, 255.0]), px.shape[:2] + (3,))
        free = px[..., 3] == 0
        gy, gx = np.nonzero(np.isin(a.mat, ["ssteel"]))
        g = np.min(np.hypot(yy[..., None] - gy, xx[..., None] - gx), -1)                  # (the guard keeps its dark outline)
        px[(d < 1.5) & ~on & (px[..., 3] > 0) & (g > 1.5)] = (52, 132, 238, 255)          # the blade's own is light, not ink
        under = free & (g > 2) & (xx < 50)
        over(px, colour, np.interp(d, [1, 2, 3, 4], [150, 105, 45, 0]), under)
        a.done = px


NEW = {"w_king_sword": (king, (115, 31), (95, 15)), "w_reforged_sword": (reforged, (124, 35), (99, 17)), "w_wizard_sword": (wizard, (126, 29), (104, 14)),
       "w_glow_dagger": (lambda a: elf(a, True), (72, 25), (58, 12)), "w_glow_dagger_off": (elf, (72, 25), (58, 12))}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
