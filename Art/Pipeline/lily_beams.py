"""Swords of light drawn again (2026-12-31): the five beam swords, each with a hilt of its own, the two-pronged energy sword, and the second plain
key sword (the first one's drawing in other colours, after the user's picture). A blade of light is worked out, not painted: how far a pixel lies from
its core says how white, how coloured and how see-through it is; a slow current runs along it (frame n of FRAMES), and out = 0..1 is how far it has
shot out of the hilt. Drawing only so far: lily_finds and lily_weapons2 still have the old ones.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
import lily_keys
from lily_finds import L, P, R
from lily_keys import lit

lf.M.update({                                                                           # light, base, shade, line
    "lsteel": ("f4f8fc", "b4bcc8", "717a8a", "20242e"),
    "lblack": ("6c6e7a", "30323c", "1c1d24", "08080c"),
    "lbrass": ("ffe9a4", "d6a344", "8a6020", "2c1c08"),
    "lwhite": ("ffffff", "e6dcc8", "aa9c84", "3a3024"),
    "lbrown": ("a87a50", "6e4a2c", "442c18", "180e06"),
    "lred": ("ff8a78", "dc2a24", "8c1414", "2c0606"),
    "lgreen": ("a0ff8c", "3cc83c", "1c7820", "0a2c0c"),
    "lgun": ("8c98b4", "4a5470", "2c3348", "0c0f1a"),
    "lcyan": ("e0ffff", "6cd8ff", "2c90d8", "0c1c40"),
    "dgold": ("fff07c", "e0c41c", "98800c", "3c3004"),
    "dsilver": ("f8f8ff", "c6c6d4", "8a8aa0", "2c2c3c"),
    "dcollar": ("d8605c", "9c2430", "641420", "22060c"),
    "dgrip": ("8c7424", "5c480c", "3c2e06", "161002"),
})
FRAMES, FPS = 24, 12
COLOURS = {                                                                            # the blade: beside the core, its own colour, the haze round it
    "red": ("ffb4a0", "ff3c30", "e01020"), "green": ("d4ffb4", "4cf04c", "10b838"), "blue": ("b8e8ff", "4ca4ff", "2060f0"),
    "yellow": ("fff8b0", "ffd428", "f09c10"), "purple": ("f0c8ff", "b858ff", "7c20e0"), "plasma": ("d8faff", "64c8ff", "2c78f4")}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def ramp(d, colour, stops=((0.9, None, 255), (1.7, 0, 255), (2.5, 1, 225), (3.3, 2, 120), (4.3, 2, 45), (5.0, 2, 0))):
    """The light at distance d from the core: white, then through the blade's colours out to nothing, without a step (colour, alpha)."""
    tones = [np.array([255.0] * 3) if k is None else rgb(COLOURS[colour][k]) for _, k, _ in stops]
    at = [s[0] for s in stops]
    d = np.round(d * 5) / 5                                                             # (few enough tones that it still reads as pixels)
    return np.stack([np.interp(d, at, [v[i] for v in tones]) for i in range(3)], -1), np.interp(d, at, [s[2] for s in stops])


def over(px, colour, alpha, where):
    """Light laid over a drawing."""
    a = (alpha / 255 * where)[..., None]
    b = px[..., 3:] / 255 * (1 - a)
    out = np.concatenate([(colour * a + px[..., :3] * b) / np.maximum(a + b, 1e-6), (a + b) * 255], -1).round()
    px[...] = np.where(a > 0, out, px)


def current(x, n):
    """The slow swell that runs from the hilt to the point; it closes after FRAMES pictures."""
    u = n / FRAMES * math.tau
    return 0.30 * np.sin(x / 6.5 + 2 * u) + 0.20 * np.sin(x / 3.7 + 3 * u + 1.3)


# ---- the hilts: each drawn about row c with the blade's mouth at column x; they return where the pommel ends ---------------------------------------------
def bar(a, x0, x1, c, half, mat, tones=None):
    for x in range(x0, x1 + 1):
        for y in range(-half, half + 1):
            a.put(x, c + y, mat, 0 if y == -half + (half > 1) else 2 if y >= half - (half > 2) else 1)


def ribs(a, x0, x1, c, half, dark="lblack", step=2):
    bar(a, x0, x1, c, half, dark)
    for x in range(x0, x1 + 1, step):
        for y in range(-half, half + 1):
            a.put(x, c + y, dark, 3 if y > -half else 1)


def hilt_red(a, x, c):                                                                  # black and heavy, its mouth cut on the slant
    lit(a, [(x - 3, c - 3), (x + 5, c - 3), (x + 5, c + 3), (x + 1, c + 3)], "lblack"), L(a, [(x - 2, c - 3), (x + 5, c - 3)], "lsteel", 1)
    bar(a, x + 5, x + 7, c, 2, "lsteel"), bar(a, x + 8, x + 13, c, 3, "lblack"), R(a, [x + 9, c - 3, x + 12, c - 3], "lsteel", 0)
    a.put(x + 10, c - 1, "lred", 0), a.put(x + 11, c - 1, "lred", 1), a.put(x + 13, c - 1, "lsteel", 0)
    for y in (-2, 0, 2):                                                                # long rubber grips
        L(a, [(x + 14, c + y), (x + 25, c + y)], "lblack", 0 if y < 0 else 1)
    for y in (-1, 1):
        L(a, [(x + 14, c + y), (x + 25, c + y)], "lsteel", 2)
    bar(a, x + 26, x + 28, c, 3, "lblack"), bar(a, x + 26, x + 26, c, 3, "lsteel")


def hilt_green(a, x, c):                                                                # short and stout, for a small hand
    bar(a, x, x + 1, c, 3, "lsteel"), bar(a, x + 2, x + 3, c, 2, "lblack"), bar(a, x + 4, x + 8, c, 3, "lsteel")
    R(a, [x + 5, c - 1, x + 7, c], "lblack", 2), a.put(x + 6, c - 1, "lgreen", 0)
    ribs(a, x + 9, x + 18, c, 2), bar(a, x + 13, x + 14, c, 3, "lsteel"), bar(a, x + 19, x + 21, c, 3, "lsteel"), bar(a, x + 22, x + 22, c, 1, "lbrass")


def hilt_blue(a, x, c):                                                                 # a camera's flash handle: bright tube, a clamp with a red knob, black fins
    bar(a, x, x + 7, c, 2, "lsteel"), bar(a, x, x, c, 3, "lsteel"), L(a, [(x + 2, c + 1), (x + 5, c + 1)], "lblack", 1)
    bar(a, x + 8, x + 11, c, 3, "lbrass"), R(a, [x + 8, c - 4, x + 11, c - 4], "lsteel", 0), a.put(x + 13, c - 3, "lred", 0), a.put(x + 14, c - 3, "lred", 1)
    bar(a, x + 12, x + 16, c, 2, "lsteel")
    bar(a, x + 17, x + 26, c, 2, "lsteel")
    for y in (-2, 0, 2):
        L(a, [(x + 17, c + y), (x + 25, c + y)], "lblack", 0 if y < 0 else 1)
    bar(a, x + 26, x + 28, c, 3, "lsteel"), a.put(x + 29, c, "lbrass", 1), a.put(x + 29, c + 1, "lbrass", 2)


def hilt_yellow(a, x, c):                                                               # a guard's: long, ivory and brass, alike at both ends
    for s, x0 in ((1, x), (-1, x + 32)):
        T = lambda *p: [(x0 + s * u, c + v) for u, v in p]
        lit(a, T((0, -4), (3, -4), (6, -2), (6, 2), (3, 4), (0, 4)), "lbrass")
        L(a, T((2, -1), (4, -1)), "lblack", 1), L(a, T((2, 1), (4, 1)), "lblack", 1)
    bar(a, x + 7, x + 25, c, 2, "lwhite")
    for k in (7, 12, 20, 25):
        bar(a, x + k, x + k, c, 3, "lbrass")
    ribs(a, x + 13, x + 19, c, 2, "lbrown")
    a.put(x + 9, c - 1, "lbrass", 1), a.put(x + 10, c - 1, "lbrass", 2), a.put(x + 23, c, "lbrass", 1)


def hilt_purple(a, x, c):                                                               # polished silver banded with gold
    bar(a, x, x + 2, c, 3, "lbrass"), bar(a, x + 3, x + 4, c, 2, "lblack"), bar(a, x + 5, x + 12, c, 3, "lsteel"), bar(a, x + 7, x + 7, c, 3, "lbrass"), bar(a, x + 11, x + 11, c, 3, "lbrass")
    R(a, [x + 8, c - 1, x + 10, c], "lblack", 1), a.put(x + 9, c - 1, "lbrass", 0)
    ribs(a, x + 13, x + 23, c, 2, step=3), bar(a, x + 18, x + 18, c, 2, "lbrass"), bar(a, x + 24, x + 27, c, 3, "lbrass"), bar(a, x + 25, x + 25, c, 3, "lsteel")


HILTS = {"red": (hilt_red, 74, 104, 19), "green": (hilt_green, 60, 84, 13), "blue": (hilt_blue, 74, 105, 20), "yellow": (hilt_yellow, 70, 104, 16), "purple": (hilt_purple, 74, 103, 18)}
MID = 8                                                                                # the row of the blade; the canvas is twice that and one


def saber(colour, n=0, out=1.0):
    """One beam sword's finished pixels (out = 0: switched off)."""
    hilt, mouth, wide, _ = HILTS[colour]
    a = lf.Art(wide, 2 * MID + 1)
    hilt(a, mouth, MID)
    px = a.render()
    if out > 0:
        yy, xx = np.mgrid[0:px.shape[0], 0:wide].astype(float)
        tip = mouth - 1 - (mouth - 1 - 7) * min(out, 1)
        d = np.hypot(np.maximum(tip + 3 - xx, 0) * 0.75, yy - MID) - current(xx, n)      # (the last pixels draw in to a point)
        free = xx <= (mouth - 1 + (np.clip(yy - MID, -3, 3) if colour == "red" else 0))    # (the slanted mouth)
        over(px, *ramp(d, colour), free)
    return px


PRONG = [(3, 2.5), (26, 6), (44, 12), (55, 16.5), (63, 17), (68, 13), (68, 9), (60, 9.5), (52, 7), (40, 3.2), (24, 1.6)]


def inside(poly, xx, yy):
    """Distance into a polygon (negative outside)."""
    best, within = np.full(xx.shape, 1e9), np.zeros(xx.shape, bool)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        t = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        best = np.minimum(best, np.hypot(xx - x0 - t * (x1 - x0), yy - y0 - t * (y1 - y0)))
        cross = (y0 > yy) != (y1 > yy)
        within ^= cross & (xx < (x1 - x0) * (yy - y0) / ((y1 - y0) or 1e-9) + x0)
    return np.where(within, best, -best)


def energy(n=0, out=1.0):
    """The two-pronged one: a curved grip held crosswise, a prong of plasma from each of its horns, hot at the edges, clear in the middle."""
    c = 22
    a = lf.Art(84, 2 * c + 1)
    for s in (-1, 1):
        t = 0 if s < 0 else 1
        W = lambda *p: [(x, c + s * y) for x, y in p]
        lit(a, W((66, 17), (70, 17), (76, 14), (79, 8), (79, 4), (74, 4), (73, 8), (70, 9), (66, 9)), "lgun")
        L(a, W((70, 16), (75, 13), (78, 8)), "lgun", t), L(a, W((67, 11), (67, 15)), "lcyan", 1), L(a, W((71, 13), (74, 10)), "lcyan", 1 if s < 0 else 2)
    for y in range(-5, 6):
        for x in range(74, 80):
            a.put(x, c + y, "lblack", 3 if y % 2 else 0 if x == 75 else 1)
    px = a.render()
    if out > 0:
        yy, xx = np.mgrid[0:px.shape[0], 0:84].astype(float)
        for s in (-1, 1):
            poly = [(68 - (68 - x) * out, c + s * y) for x, y in PRONG]
            d = inside(poly, xx, yy)
            flow = 0.5 * np.sin(xx / 5 + yy * s / 3 + 2 * n / FRAMES * math.tau) + 0.35 * np.sin(xx / 2.7 - yy * s / 2 + 3 * n / FRAMES * math.tau)
            free = xx < 67                                                              # edge = the white-hot line just inside the outline
            c1, a1 = ramp(np.where(d < 1.1, 1.1 - d + 0.5, 0.0) - flow * 0.5, "plasma")
            c2, a2 = ramp(np.clip(0.9 + (d - 1.6) * 1.1 - flow * 0.6, 0.9, 2.7), "plasma")
            col, al = np.where((d > 1.1)[..., None], c2, c1), np.where(d > 1.1, a2, a1)
            over(px, col, np.where(d < 0, np.maximum(0, al - px[..., 3] * 0.6), al), free)     # (one prong's haze never piles up on the other's)
    return px


def plain_two(a):
    """The other plain key sword: gold where the first is steel, silver where it is gold."""
    lily_keys.plain(a)
    for old, new in (("ksteel", "dgold"), ("kgold", "dsilver"), ("kblue", "dcollar"), ("kgrip", "dgrip")):
        a.mat[a.mat == old] = new


def done(px):
    def paint(a):
        a.done = px()
    return paint


NEW = {f"w_saber_{c}": (done(lambda c=c: saber(c)), (w, 2 * MID + 1), (m + g, MID)) for c, (_, m, w, g) in HILTS.items()}
OFF = {f"w_saber_{c}": (done(lambda c=c: saber(c, out=0)), (w, 2 * MID + 1), (m + g, MID)) for c, (_, m, w, g) in HILTS.items()}
NEW["w_energy_sword"], OFF["w_energy_sword"] = (done(energy), (84, 45), (76, 22)), (done(lambda: energy(out=0)), (84, 45), (76, 22))
NEW["w_key_gold_d"] = (plain_two, (94, 33), (77, 16))
CHAINS = {"w_key_gold_d": ((91, 18), lf.ch_mouse("dgold"), 8, "gold")}


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
