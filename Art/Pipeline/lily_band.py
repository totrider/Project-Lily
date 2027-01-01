"""Her eleven instruments drawn again after pictures (2027-01-01). Blown and strummed ones point left; the ones that are set down and played by hand (harp,
bongos, triangle) stand upright. Drawing only so far: the game still shows lily_instruments.py.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P, R
from lily_legends import roll
from lily_oddments import curve

lf.M.update({                                                                           # light, base, shade, line
    "bnclay": ("a8ccff", "3f74dc", "284ea6", "10204e"),
    "bnsilver": ("ffffff", "c2cad6", "808a9a", "2a303c"),
    "bngold": ("fff2a8", "ecbc3c", "b07a1c", "4e2e08"),
    "bnflute": ("fff0a0", "f0c850", "b88a2c", "4a300c"),
    "bnred": ("ff8a78", "dc2c30", "981a26", "40080e"),
    "bnwhite": ("ffffff", "e6ebf2", "aeb9ca", "3c465a"),
    "bnink": ("50525e", "26272f", "18191f", "08080b"),
    "bnhorn": ("ffffff", "ece8de", "b4afa6", "4a4038"),
    "bntip": ("8a8690", "3c3840", "242128", "0c0a0e"),
    "bnbrass": ("fff4a6", "f2c52e", "b57e18", "4c2c06"),
    "bnbone": ("fffbe6", "e4dbb8", "a89c78", "3c3424"),
    "bnwood": ("b0684c", "783a2c", "50241e", "220e0a"),
    "bnrimw": ("d08a54", "96542c", "64341a", "2a1408"),
    "bnskin": ("fff8e6", "f0e0bc", "c8ae82", "4c3820"),
    "bnlute": ("80604e", "3a2a28", "261a1a", "0e0808"),
})


def grid(a):
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    return xx, yy


def tube(a, pts, wide, mat, n=14):
    """Something round along a curve, its half-width given by wide(t): lit on its upper side, shaded below. -> (t of each pixel, mask)."""
    line = np.array(curve(pts, n))
    xx, yy = grid(a)
    best, where, off = np.full((a.h, a.w), 99.0), np.zeros((a.h, a.w)), np.zeros((a.h, a.w))
    for k, (x, y) in enumerate(line):
        t = k / (len(line) - 1)
        d = np.hypot(xx - x, yy - y) / max(0.6, wide(t))
        x0, y0 = line[max(0, k - 1)]
        x1, y1 = line[min(len(line) - 1, k + 1)]
        nx, ny = y1 - y0, -(x1 - x0)
        if ny < 0:
            nx, ny = -nx, -ny
        side = ((xx - x) * nx + (yy - y) * ny) / (math.hypot(nx, ny) + 1e-6) / max(0.6, wide(t))
        m = d < best
        best[m], where[m], off[m] = d[m], t, side[m]
    got = best <= 1.0
    a.fill(got, mat, 1), a.fill(got & (off < -0.45), mat, 0), a.fill(got & (off > 0.4), mat, 2)
    return where, got, off


def stamp(a, x0, y0, rows, mat, dark="bnink"):
    """Pixels written out: H light, B base, S shade, K dark."""
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c in "HBS":
                a.put(x0 + x, y0 + y, mat, "HBS".index(c))
            elif c == "K":
                a.put(x0 + x, y0 + y, dark, 2)


def ocarina(a):
    """Glazed blue clay: fat by the mouthpiece and drawn out to a blunt point, holes of several sizes, a long gleam; the mouthpiece stands up out of its back
    with a silver band round its foot, and three gold triangles on that."""
    xx, yy = grid(a)
    xs = [2, 4, 8, 13, 19, 24, 28, 31, 32]
    mid, half = np.interp(np.arange(a.w), [2, 14, 32], [14, 17, 18]), np.interp(np.arange(a.w), xs, [0.8, 2.0, 3.6, 5.2, 6.2, 6.0, 4.8, 2.6, 1])
    v = (yy - mid[xx]) / half[xx]
    body = (xx >= 2) & (xx <= 32) & (abs(v) <= 1)
    a.fill(body, "bnclay", 1), a.fill(body & (v < -0.72), "bnclay", 0), a.fill(body & (v > 0.5), "bnclay", 2)
    for x, y in ((11, 14), (12, 14), (13, 13), (14, 13), (26, 15), (27, 15)):                                                                # the gleam
        a.put(x, y, "bnclay", 0)
    P(a, [(19, 12), (21, 2), (25, 2), (27, 13)], "bnclay", 1), L(a, [(20, 9), (21, 2), (24, 2)], "bnclay", 0), L(a, [(25, 3), (26, 12)], "bnclay", 2)
    P(a, [(20, 7), (26, 7), (27, 11), (19, 11)], "bnsilver", 1), L(a, [(20, 7), (26, 7)], "bnsilver", 0), L(a, [(19, 11), (27, 11)], "bnsilver", 2)
    for x, y in ((23, 8), (22, 9), (24, 9), (21, 10), (23, 10), (25, 10)):
        a.put(x, y, "bngold", 1 if y < 10 else 2)
    for x, y, q in ((6, 15, 0), (9, 16, 0), (11, 18, 1), (15, 16, 1), (17, 20, 0), (29, 18, 0)):                                                      # the holes: dark, their lower edge lit
        R(a, [x, y, x + q, y + q], "bnclay", 3), L(a, [(x, y + q + 1), (x + q, y + q + 1)], "bnclay", 0)


def dream_flute(a):
    """A yellow flute with red rings and a red and white ball run through by it near its far end; the end flares."""
    c = 7
    roll(a, 15, 45, c, 2, "bnflute")
    P(a, [(1, c - 3), (5, c - 2), (5, c + 2), (1, c + 3)], "bnflute", 1), L(a, [(1, c - 3), (5, c - 2)], "bnflute", 0), L(a, [(1, c + 3), (5, c + 2)], "bnflute", 2)
    L(a, [(1, c - 2), (1, c + 2)], "bnflute", 2)
    xx, yy = grid(a)
    dx, dy = xx - 11, yy - c
    ball = np.hypot(dx, dy) < 6.6
    seam = dx * 1.0                                                                     # the seam lies across the flute
    for half, mat in ((seam > 0, "bnred"), (seam <= 0, "bnwhite")):
        a.fill(ball & half, mat, 1), a.fill(ball & half & (np.hypot(dx - 3, dy - 3.5) > 8.0), mat, 0), a.fill(ball & half & (np.hypot(dx + 2, dy + 3) > 7.6), mat, 2)
    a.fill(ball & (abs(seam) < 0.9), "bnink", 1)
    knob = np.hypot(dx, dy)
    a.fill(knob < 2.6, "bnink", 1), a.fill(knob < 1.5, "bnwhite", 0)
    for x in (21, 35, 41):
        R(a, [x, c - 2, x, c + 2], "bnred", 1), a.put(x, c - 2, "bnred", 0), a.put(x, c + 2, "bnred", 2)
    for x in (24, 27, 30, 33):
        a.put(x, c - 1, "bnflute", 3)
    P(a, [(44, c - 2), (48, c - 1), (48, c + 1), (44, c + 2)], "bnflute", 1), L(a, [(44, c - 2), (48, c - 1)], "bnflute", 0), a.put(43, c - 1, "bnflute", 3)


def war_horn(a):
    """A great white ox horn that hangs in a deep curve from her lips and lifts its mouth ahead of her: black toward the tip, a silver mouthpiece, a wide
    gold collar with a knotted line round the mouth, a second gold band where white turns to black."""
    pts = [(50, 7), (42, 14), (31, 20), (20, 20), (10, 13)]
    where, got, off = tube(a, pts, lambda t: 1.3 + 6.2 * t ** 1.15, "bnhorn", 18)
    tone = lambda m, mat: (a.fill(got & m, mat, 1), a.fill(got & m & (off < -0.4), mat, 0), a.fill(got & m & (off > 0.4), mat, 2))
    tone(where < 0.38, "bntip")
    for t in (0.39, 0.42):                                                              # the black runs out into the white in streaks
        a.fill(got & (abs(where - t) < 0.02) & (np.round(off * 4) % 2 == 0), "bntip", 0)
    tone((where > 0.43) & (where < 0.51), "bngold"), tone(where > 0.83, "bngold"), tone(where < 0.07, "bnsilver")
    for t in (0.43, 0.51, 0.83):
        a.fill(got & (abs(where - t) < 0.012), "bngold", 3)
    a.fill(got & (where > 0.85) & (where < 0.97) & (abs(abs(off) - abs((where - 0.91) * 11)) < 0.16), "bngold", 3)                                 # the knot
    xx, yy = grid(a)                                                                    # the mouth, seen a little from in front
    ang = math.atan2(13 - 20, 10 - 20)
    u, v = (xx - 8) * math.cos(ang) + (yy - 11.6) * math.sin(ang), -(xx - 8) * math.sin(ang) + (yy - 11.6) * math.cos(ang)
    e = np.hypot(u / 3.4, v / 8.0)
    a.fill(e < 1, "bngold", 0), a.fill((e < 1) & (v < 0) & (u > -1), "bngold", 1), a.fill(e < 0.72, "bnrimw", 2), a.fill((e < 0.72) & (u > -0.6), "bnrimw", 3)


SKULL = ["....HHHHH....", "..HHHHHHHBB..", ".HHHHHHBBBBB.", ".HHHHBBBBBBBS", "HHHBBBBBBBBBS", "HKKBBKKKBBBBS", "HKKKBKKKKBBSS", "BKKKBKKKKBBSS", "BBBKBBKKBBBS.",
         ".BKKBBBBBSS..", ".BBBBBBBBS...", ".BKBKBKBKS...", "..KKKKKKSSS..", "..KKKKKKSS...", "..BKBKBKBS...", "...BBBBSS...."]


def skull_trumpet(a):
    """A trumpet that is being played already: a skull sits on its pipe and blows; three valves, a loop under them. She
    blows in behind it."""
    c = 14
    roll(a, 9, 27, c, 1, "bnbrass"), roll(a, 36, 50, c, 1, "bnbrass")
    for x in range(1, 13):                                                              # the bell
        h = int(round(1.4 + 6.4 * ((13 - x) / 12) ** 2.3))
        for y in range(-h, h + 1):
            a.put(x, c + y, "bnbrass", 0 if y < -h * 0.45 else 2 if y > h * 0.45 else 1)
    L(a, [(1, c - 7), (1, c + 7)], "bnbrass", 0), L(a, [(2, c - 5), (2, c + 5)], "bnbrass", 3)
    L(a, [(14, c + 5), (25, c + 5)], "bnbrass", 1), L(a, [(14, c + 6), (25, c + 6)], "bnbrass", 2), a.put(13, c + 4, "bnbrass", 1), L(a, [(12, c + 2), (12, c + 4)], "bnbrass", 1)                 # the lower loop
    for x in (15, 19, 23):                                                              # valves
        R(a, [x, c - 3, x + 1, c + 7], "bnbrass", 1), L(a, [(x, c - 3), (x, c + 7)], "bnbrass", 0), L(a, [(x + 1, c - 2), (x + 1, c + 7)], "bnbrass", 2)
        a.put(x, c - 5, "bnsilver", 0), a.put(x + 1, c - 5, "bnsilver", 1)
    stamp(a, 27, c - 12, SKULL, "bnbone")
    R(a, [26, c - 1, 30, c + 1], "bnbrass", 1), L(a, [(26, c - 1), (30, c - 1)], "bnbrass", 0), L(a, [(26, c + 1), (30, c + 1)], "bnbrass", 2)          # between its teeth
    R(a, [27, c - 2, 28, c + 2], "bnsilver", 1), L(a, [(27, c - 2), (28, c - 2)], "bnsilver", 0), L(a, [(27, c + 2), (28, c + 2)], "bnsilver", 2)
    R(a, [50, c - 2, 51, c + 2], "bnsilver", 1), L(a, [(50, c - 2), (51, c - 2)], "bnsilver", 0)


def wind_baton(a):
    """A white stick like a gust of wind: long and straight to a fine point, two curls breaking away from it half way, a third at the end of the grip."""
    c = 12

    def curl(cx, cy, r, start, turn, n=40, turns=1.45):
        pts = []
        for k in range(n + 1):
            t = k / n
            q = math.radians(start) + turn * t * 2 * math.pi * turns
            pts.append((cx + math.cos(q) * r * (1 - 0.86 * t), cy + math.sin(q) * r * (1 - 0.86 * t)))
        return pts

    def draw(pts):
        for k, (x, y) in enumerate(pts):
            x, y = int(round(x)), int(round(y))
            a.put(x, y, "bnwhite", 0), a.put(x, y + 1, "bnwhite", 2 if not (0 <= y + 1 < a.h and a.mat[y + 1, x]) else a.tone[y + 1, x])
    for pts in (curve([(36, c), (31, c - 1), (28, c - 4)], 10) + curl(31.5, c - 5.5, 4.2, 160, 1), curve([(40, c), (35, c + 2), (33, c + 4)], 10) + curl(36.8, c + 6, 4.2, 200, -1)):
        draw(pts)
    draw(curve([(50, c), (55, c), (58, c - 2)], 10) + curl(55.2, c - 4.2, 3.6, 40, -1))
    for x in range(1, 54):
        h = 0 if x < 24 else 1
        a.put(x, c, "bnwhite", 0 if h == 0 else 1)
        if h:
            a.put(x, c - 1, "bnwhite", 0), a.put(x, c + 1, "bnwhite", 2)
    for x in range(9, 24):
        a.put(x, c + 1, "bnwhite", 2)


def banjo(a):
    """A banjo: pale skin in a broad wooden hoop with brass hooks all round it, a red-brown neck with pale frets and dots, a slotted head with white pegs, a
    bridge on three feet."""
    c, mx, r = 13, 52, 12.4
    xx, yy = grid(a)
    d = np.hypot(xx - mx, yy - c)
    lean = (xx - mx + yy - c) / (d + 0.01)
    a.fill(d < r, "bnrimw", 1), a.fill((d < r) & (lean < -0.7), "bnrimw", 0), a.fill((d < r) & (lean > 0.7), "bnrimw", 2)
    a.fill(d < r - 2.4, "bngold", 1), a.fill((d < r - 2.4) & (lean > 0.3), "bngold", 2)
    a.fill(d < r - 3.3, "bnskin", 1), a.fill((d < r - 3.3) & (np.hypot(xx - mx + 2, yy - c + 2) < 6), "bnskin", 0), a.fill((d < r - 3.3) & (d > r - 4.6) & (lean < -0.5), "bnskin", 2)
    for k in range(12):
        q = math.radians(k * 30 + 15)
        x, y = int(round(mx + math.cos(q) * (r - 1.6))), int(round(c + math.sin(q) * (r - 1.6)))
        a.put(x, y, "bngold", 0)
    roll(a, 11, 43, c, 2, "bnwood")
    for x in range(14, 43, 4):
        L(a, [(x, c - 2), (x, c + 2)], "bnskin", 2)
    for x in (20, 28, 36):
        a.put(x, c, "bnskin", 0)
    P(a, [(1, c - 2), (3, c - 4), (9, c - 4), (12, c - 2), (12, c + 2), (9, c + 4), (3, c + 4), (1, c + 2)], "bnwood", 1)
    L(a, [(1, c - 2), (3, c - 4), (9, c - 4), (12, c - 2)], "bnwood", 0), L(a, [(3, c + 4), (9, c + 4), (12, c + 2)], "bnwood", 2)
    for y in (-2, 2):
        L(a, [(4, c + y), (9, c + y)], "bnwood", 3)
    for x in (4, 8):
        for s in (-1, 1):
            a.put(x, c + s * 5, "bnskin", 2), R(a, [x - 1, c + s * 6, x, c + s * 7] if s > 0 else [x - 1, c - 7, x, c - 6], "bnskin", 0)
    L(a, [(13, c - 2), (13, c + 2)], "bnskin", 0)
    for y in (-1, 1):
        L(a, [(5, c + y), (58, c + y)], "bnsilver", 1)
    L(a, [(57, c - 3), (57, c + 3)], "bnrimw", 2), L(a, [(56, c - 3), (56, c + 3)], "bnrimw", 1)


def lute(a):
    """An elven lute: a slender pear of nearly black wood, polished, with a pierced gold rose and gold knotwork winding down from it to the bridge; a short
    fretted neck of the same wood and a peg head bent sharply back."""
    c = 16
    xx, yy = grid(a)
    prof = np.interp(np.arange(a.w), [25, 31, 38, 46, 53, 59, 63, 65, 66], [2, 4.2, 7.6, 10.2, 11, 9.6, 6.6, 3.5, 0])
    prof = np.floor(prof + 0.5) + 0.2
    inb = (xx >= 25) & (xx <= 65) & (abs(yy - c) < prof[xx])
    a.fill(inb, "bnlute", 1), a.fill(inb & (yy - c < -prof[xx] + 1.2), "bnlute", 0), a.fill(inb & (yy - c > prof[xx] - 2), "bnrimw", 1), a.fill(inb & (yy - c > prof[xx] - 1), "bnrimw", 2)
    for x in range(34, 50):                                                             # the polish: a pale streak along the upper side
        y = c - int(round(prof[x] * 0.68))
        a.put(x, y, "bnlute", 0)
    d = np.hypot(xx - 42, yy - c)
    a.fill(d < 4.6, "bngold", 1), a.fill((d < 4.6) & (xx - 42 + yy - c < -2), "bngold", 0), a.fill((d < 3.4) & ((xx + yy) % 2 == 0), "bngold", 3)
    for s in (-1, 1):                                                                   # knotwork
        for k in range(0, 26):
            x = 48 + k * 0.42
            y = c + s * (4.2 + 2.2 * math.sin(k * 0.62)) * (1 - k * 0.006)
            a.put(int(round(x)), int(round(y)), "bngold", 1 if k % 5 else 0)
    R(a, [60, c - 4, 61, c + 4], "bnlute", 3), L(a, [(60, c - 4), (60, c + 4)], "bngold", 2)
    roll(a, 10, 30, c, 2, "bnlute")
    for x in range(13, 30, 4):
        L(a, [(x, c - 2), (x, c + 2)], "bngold", 2)
    P(a, [(11, c - 2), (11, c + 2), (4, c + 12), (1, c + 10), (7, c - 1)], "bnlute", 1), L(a, [(11, c - 2), (7, c - 1), (1, c + 10)], "bnlute", 0)
    for x, y in ((5, 1), (3, 4), (1, 7), (10, 6), (8, 9), (6, 12)):
        a.put(x, c + y, "bngold", 0), a.put(x + (-1 if x < 6 and y < 8 else 1), c + y, "bngold", 1)
    for y in (-1, 1):
        L(a, [(9, c + y), (59, c + y)], "bnsilver", 1 if y < 0 else 2)


def keytar(a):
    """A red keytar: a long slanting body, half of it keys, over them a strip with buttons and a small screen; its upper side runs on into a curved neck with
    a black grip and a wheel; the far end is cut on a slant."""
    c = 11
    P(a, [(15, c - 8), (57, c - 8), (62, c + 7), (19, c + 7), (15, c + 2)], "bnred", 1)
    P(a, [(1, c - 7), (4, c - 10), (18, c - 8), (20, c - 2), (15, c - 3), (11, c - 5), (3, c - 5)], "bnred", 1)                                       # the neck
    L(a, [(1, c - 7), (4, c - 10), (18, c - 8), (57, c - 8)], "bnred", 0), L(a, [(58, c - 7), (62, c + 6)], "bnred", 2), L(a, [(19, c + 7), (62, c + 7)], "bnred", 2)
    L(a, [(3, c - 5), (11, c - 5), (15, c - 2), (15, c + 2), (19, c + 7)], "bnred", 2)
    P(a, [(3, c - 7), (5, c - 8), (13, c - 7), (12, c - 6), (4, c - 6)], "bnink", 1), a.put(6, c - 7, "bnsilver", 0), a.put(10, c - 7, "bnred", 0)
    R(a, [21, c - 6, 55, c - 4], "bnink", 1)
    L(a, [(23, c - 5), (28, c - 5)], "bnclay", 0)                                       # the screen
    for x in range(32, 54, 3):
        a.put(x, c - 5, "bngold" if x % 2 else "bnsilver", 0)
    R(a, [19, c - 2, 57, c + 5], "bnwhite", 0), L(a, [(19, c + 5), (57, c + 5)], "bnwhite", 2)
    for i, x in enumerate(range(22, 57, 4)):                                            # the keys
        L(a, [(x, c - 2), (x, c + 5)], "bnwhite", 3)
        if i % 7 not in (2, 6):
            R(a, [x - 1, c - 2, x + 1, c + 1], "bnink", 2), L(a, [(x - 1, c - 2), (x - 1, c)], "bnink", 0)


def harp(a):
    """A golden lyre: one thick crescent, widest at its foot and carved with leaves there, whose two arms end in birds' heads looking outward; a round bar
    across under the heads, and the strings down from it."""
    xx, yy = grid(a)
    cx, cy = 18, 17
    out, hole = np.hypot((xx - cx) / 14.5, (yy - cy) / 17.0), np.hypot((xx - cx) / 10.4, (yy - cy + 3.6) / 14.6)
    body = (out < 1) & (hole >= 1) & (yy > 7)
    for x in range(11, 26, 2):
        L(a, [(x, 8), (x, 28)], "bnbone", 0 if x % 4 == 3 else 1)
    a.fill((out < 1) & (hole >= 0.985) & (yy > 7), "bngold", 1)
    a.fill(body & (out > 0.9) & (xx < cx + 3), "bngold", 0), a.fill(body & (hole < 1.1) & (xx > cx), "bngold", 0), a.fill(body & (out > 0.88) & (xx > cx + 3), "bngold", 2), a.fill(body & (hole < 1.09) & (xx < cx), "bngold", 2)
    for s in (-1, 1):                                                                   # leaves, tip to tip up the arms
        for leaf in ([(2, 32), (5, 30), (8, 29)], [(7, 30), (10, 27), (11, 24)], [(11, 26), (13, 22), (13, 19)]):
            L(a, [(cx + s * x, y) for x, y in leaf], "bngold", 2 if s < 0 else 3)
            a.put(cx + s * leaf[-1][0], leaf[-1][1], "bngold", 3), a.put(cx + s * leaf[1][0], leaf[1][1] - 1, "bngold", 0)
    head = ["..HHHBB.", ".HHHHBBB", "HHBKBBBB", "HB.BBBB.", "B...BBB."]                 # looks left
    for y, row in enumerate(head):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            m, t = ("bngold", "HBS".index(ch)) if ch in "HBS" else ("bngold", 3)
            a.put(1 + x, 2 + y, m, t), a.put(2 * cx - 1 - x, 2 + y, m, t if t != 0 or x > 3 else 1)
    R(a, [4, 6, 7, 9], "bngold", 1), R(a, [29, 6, 32, 9], "bngold", 1), L(a, [(4, 7), (4, 9)], "bngold", 0), L(a, [(32, 7), (32, 9)], "bngold", 2)
    roll(a, 8, 28, 6, 1, "bngold")
    for x in range(11, 26, 2):
        a.put(x, 7, "bngold", 3)


def bongos(a):
    """A pair of red lacquered drums, one wider: pale skins seen a little from above, black hoops, chrome hooks down to a black ring at the foot, a block
    between them, on a chrome stand with three legs."""
    xx, yy = grid(a)
    L(a, [(20, 24), (20, 30)], "bnsilver", 1, 2), L(a, [(19, 24), (19, 30)], "bnsilver", 0)                                                         # the stand
    for x in (7, 20, 33):
        L(a, [(20, 28), (x, 37)], "bnsilver", 2 if x == 20 else 1, 2), L(a, [(x - 2, 38), (x + 2, 38)], "bnink", 1)
    L(a, [(12, 24), (28, 24)], "bnsilver", 2), L(a, [(12, 23), (28, 23)], "bnsilver", 0)
    R(a, [16, 13, 21, 18], "bnink", 1), L(a, [(16, 13), (21, 13)], "bnink", 0)
    for x0, x1, top, foot in ((1, 17, 8, 21), (20, 40, 6, 22)):
        mx, hw = (x0 + x1) / 2, (x1 - x0) / 2
        w = hw - 0.5 - (yy - top) * 2.6 / (foot - top)
        m = (yy >= top) & (yy <= foot + 1.5 * np.sqrt(np.clip(1 - ((xx - mx) / (w + 0.01)) ** 2, 0, 1))) & (abs(xx - mx) <= w)
        u = (xx - mx) / (w + 0.01)
        a.fill(m, "bnred", 1), a.fill(m & (u < -0.35) & (u > -0.7), "bnred", 0), a.fill(m & (u > 0.35), "bnred", 2), a.fill(m & (u > 0.75), "bnred", 3)
        a.fill(m & (yy >= foot - 1), "bnink", 1), a.fill(m & (yy >= foot - 1) & (u < -0.3), "bnink", 0)
        rim = np.hypot((xx - mx) / (hw + 0.4), (yy - top - 1) / 4.0) < 1
        a.fill(rim | ((yy >= top - 1) & (yy <= top + 1) & (abs(xx - mx) <= hw)), "bnink", 1), a.fill(rim & (yy > top + 2) & (u < 0), "bnink", 0)
        for f in (-0.8, -0.05, 0.72):                                                   # the hooks
            x = int(round(mx + f * (hw - 1)))
            L(a, [(x, top + 4), (x - (1 if f > 0.5 else -1 if f < -0.5 else 0), foot - 2)], "bnsilver", 1), a.put(x, top + 4, "bnsilver", 0)
            x -= 1 if f > 0.5 else -1 if f < -0.5 else 0
            R(a, [x, foot - 3, x + 1, foot - 2], "bnsilver", 1)
        skin = np.hypot((xx - mx) / (hw - 1), (yy - top) / 3.0) < 1
        a.fill(skin, "bnskin", 1), a.fill(skin & (yy < top) & (xx < mx + 3), "bnskin", 0), a.fill(skin & (yy > top + 1), "bnskin", 2)


def triangle(a):
    """One bright steel rod bent twice, its corners round, the third corner left open; a loop of cord over the top with a red ball to hold it by."""
    def rod(pts):
        for k, (x, y) in enumerate(pts):
            pass
        L(a, pts, "bnsilver", 1, 2)
    L(a, [(13, 2), (11, 6), (13, 8), (15, 6), (13, 2)], "bnink", 1)
    left, foot, right = [(13, 7), (11, 9), (2, 26), (2, 28)], [(3, 29), (20, 29)], [(14, 7), (16, 10), (24, 25)]
    for p, t in ((right, 1), (left, 1), (foot, 1)):
        L(a, p, "bnsilver", t), L(a, [(x + (1 if p is not foot else 0), y + (1 if p is foot else 0)) for x, y in p], "bnsilver", 2 if p is not left else 1)
    L(a, left, "bnsilver", 0), L(a, foot, "bnsilver", 0), L(a, [(16, 9), (23, 24)], "bnsilver", 0)
    xx, yy = grid(a)
    b = np.hypot(xx - 13, yy - 2)
    a.fill(b < 2.4, "bnred", 1), a.put(12, 1, "bnred", 0), a.put(14, 3, "bnred", 2), a.put(13, 4, "bnred", 2)


def beater(a):
    """Its steel stick, with a red wooden handle that swells to the end."""
    c = 3
    L(a, [(1, c), (12, c)], "bnsilver", 0), L(a, [(2, c + 1), (12, c + 1)], "bnsilver", 2)
    for x in range(12, 21):
        h = 1 if x < 15 else 2
        for y in range(-h, h + 1):
            a.put(x, c + y, "bnred", 0 if y == -h else 2 if y == h else 1)


NEW = {"w_ocarina": (ocarina, (35, 27), (28, 16)), "w_dream_flute": (dream_flute, (51, 15), (43, 7)), "w_war_horn": (war_horn, (54, 32), (45, 11)),
       "w_skull_trumpet": (skull_trumpet, (54, 24), (47, 14)), "w_wind_baton": (wind_baton, (61, 25), (47, 12)), "w_banjo": (banjo, (67, 27), (58, 15)),
       "w_lute": (lute, (69, 31), (56, 18)), "w_keytar": (keytar, (65, 21), (45, 13)), "w_harp": (harp, (37, 36), (18, 18)), "w_bongos": (bongos, (42, 40), (20, 20)),
       "w_triangle": (triangle, (27, 32), (13, 15)), "w_beater": (beater, (23, 7), (17, 3))}


def preview(w):
    """How four of them are to be held once they are in the game (lily_wield as it is now would put the ocarina and the triangle before her face)."""
    def moved(keys, dx, dy, free=None):
        return [dict(k, at=[k["at"][0] + dx, k["at"][1] + dy], **({"free_at": list(free)} if free else {})) for k in keys]
    for name in ("tootle", "storm"):
        w.ATTACKS[name] = moved(w.ATTACKS[name], 1, 9)
    w.STANCES["ocarina_hold"] = moved([w.STANCES["ocarina_hold"]], 1, 9)[0]
    w.ATTACKS["ting"] = moved(w.ATTACKS["ting"], 3, 13, (-22, 1))
    w.STANCES["triangle_ready"] = moved([w.STANCES["triangle_ready"]], 3, 13, (-22, 1))[0]
    w.BY_WEAPON["w_triangle"]["planted"] = (-25, 16)
    w.BY_WEAPON["w_harp"]["planted"] = (-25, 10)


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
