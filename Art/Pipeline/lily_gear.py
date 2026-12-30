"""Looks for Lily's bow and claw line, as parts that mix: bow + string, and handle + barrel + hook + cord. Review sheets.
Every part carries its own joints, so sizes are free:
  a bow     its grip, and where the string is tied (two points, not mirrored: a bow may be longer above the hand than below)
  a handle  where her hand closes, and how far that is behind the barrel's back
  a barrel  its length, from its back to its muzzle
  a hook    its length, from the muzzle to its tip; closed (in flight) and open (biting)
  a string or cord is a STRIP: a small picture that repeats along its length, any thickness, several frames, real transparency.
            It is laid along a path (string: tie - nock - tie; cord: muzzle - hook), so a vine or a flame bends with the draw.
All point left (she faces left; the game mirrors it).
Usage: python -I lily_gear.py <out_dir> [bows] [moving] [redo] [strings] [claw] [mixes]   -> those sheets (default all), and strings.gif, the strings moving
"""
import functools
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_hook as lh
from lily_hook import Art, big
from lily_pixels import rgb

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SPRITES = os.path.join(ROOT, "assets", "sprites", "lily")

lh.MAT.update({
    "g_wood": ("b98552", "8a5a32", "5f3b20", "2f1b10"), "g_leaf": ("a5dc62", "5fae3c", "35782f", "17401f"),
    "g_petal": ("ffd9ea", "f590bd", "c65a92", "6a2750"), "g_lacquer": ("5d5870", "35323f", "22202b", "0f0e15"),
    "g_gold": ("fff0a0", "f2c23e", "b98320", "5e3c0e"), "g_silver": ("ffffff", "cfd8ea", "8f9bb8", "3b4260"),
    "g_skin": ("f2808f", "c23f5c", "862544", "3f0f28"), "g_white": ("ffffff", "eef0f8", "b9c0d8", "565d7c"), "g_glove": ("ffffff", "e9ecf6", "b4bcd6", "23253a"),
    "g_candy": ("ff7a74", "e2303a", "a5182b", "520a1a"), "g_steel": ("d3dae8", "8e99b0", "626c86", "262b3c"), "g_iron": ("9aa3b5", "5c6478", "3b4154", "191c28"),
    "g_pink": ("ffc4d8", "ff7aa8", "d0447c", "6a1840"), "g_ember": ("ffe08a", "ff9a3c", "d9541e", "5a1a0c"),
    "g_violet": ("e6c6ff", "a96bf0", "6c3bb8", "2c1660"), "g_ice": ("ffffff", "bdeeff", "6fbfe8", "24527e"),
    "g_brass": ("ffe19a", "d9a441", "9a6a24", "4a2e0c"), "g_wing": ("ff8a5c", "d8402f", "982338", "4a0f24"), "g_hide": ("7d6a86", "4a3d56", "2f2638", "150f1c"),
    "g_moon": ("ffffff", "dfe6ff", "a9b2e6", "474f8e"), "g_dark": ("2a2636", "1c1926", "14121c", "0a0910"),
})


# ---- bows ---------------------------------------------------------------------------------------------------------------------

BW, BH, GX, GY = 60, 140, 38, 84          # the canvas, and the grip point in it (the string's column when at rest)
BF = 24                                   # frames of a moving bow (a loop of about 2.6 s); some also change with the draw, 0 to 1
BELLY = 7                                 # every bow's handle is this far in front of the grip point, where her fist is


class Bow:
    def __init__(self, up, down, shape, width, mat, ties=None):
        """up / down: rows above and below the grip. shape: (t, how far in front of the grip point), t = 0 at the grip, 1 at the end;
        width: (t, pixels); mat(t, side) = material."""
        self.a = Art(BW, BH)
        self.up, self.down = up, down
        self.shape, self.width = shape, width
        for row in range(-up, down + 1):
            t = -row / up if row < 0 else row / down
            x0, w = self.at(t)
            for k in range(w):
                tone = 0 if k == 0 else (2 if k == w - 1 and w > 2 else 1)
                self.a.put(x0 + k, GY + row, mat(t, -1 if row < 0 else 1), min(2, tone + (1 if row > 0 else 0)))
        self.ties = ties or ((0, up), (0, down))      # (behind the grip point, rows from it): upper, lower

    def at(self, t):
        f = np.interp(t, [k[0] for k in self.shape], [k[1] for k in self.shape])
        return int(round(GX - f)), int(round(np.interp(t, [k[0] for k in self.width], [k[1] for k in self.width])))

    def put(self, f, r, mat, tone):
        """One pixel: f in front of the grip point, r rows above it."""
        self.a.put(GX - f, GY - r, mat, tone)

    def both(self, pts, mat, top, bot):
        for f, r in pts:
            self.put(f, r, mat, top)
            self.put(f, -r, mat, bot)

    def poly(self, pts, mat, flat=None, mirror=True, bot=None, under=False):
        for s in ((1, -1) if mirror else (1,)):
            m = self.a.mask("poly", [(GX - f, GY - s * r) for f, r in pts])
            if under:
                m &= self.a.mat == ""
            self.a.fill(m, mat, flat if s == 1 or bot is None else bot)

    def band(self, rows, mat):
        for r in rows:
            for s in (1, -1):
                t = r / (self.up if s == 1 else self.down)
                x0, w = self.at(t)
                for k in range(w):
                    self.a.put(x0 + k, GY - s * r, mat, min(2, k + (0 if s == 1 else 1)))


def arc(bulge, end=0.0):
    return [(t, end + (bulge - end) * (1 - t * t)) for t in np.linspace(0, 1, 9)]


def b_horn():
    import lily_bow_designs as lbd
    px, gx, gy = lbd.horn_bow(26, 7.0)
    b = Bow.__new__(Bow)
    b.picture, b.origin, b.ties = px, (gx, gy), ((0, 26), (0, 26))
    return b


def b_crystal(frame=0, pull=1.0):
    b = Bow(24, 24, arc(BELLY), [(0, 3), (0.3, 3), (0.32, 2), (1, 2)], lambda t, s: "bronze" if t < 0.3 or 0.7 < t < 0.78 else "bone")
    b.poly([(7, 4), (10, 2), (10, -2), (7, -4)], "gem", None, False)
    for r in (1, 2):
        b.put(9, r, "white", 0)
    b.poly([(-1, 22), (2, 22), (3, 27), (1, 32), (-1, 27)], "gem", 1, bot=2)
    b.both([(1, 24), (1, 25), (1, 26), (1, 27), (1, 28)], "gem", 0, 1)
    b.poly([(5, 14), (8, 16), (4, 18)], "gem", 0, bot=1)
    at = -38 + frame * 5.5                                                         # a glint runs up the whole bow, then a pause
    ys, xs = np.nonzero(b.a.mat != "")
    for y, x in zip(ys, xs):
        d = abs((GY - y) + (GX - x) * 0.6 - at)
        if d < 2.6:
            if b.a.mat[y, x] == "gem":
                b.a.put(x, y, "white" if d < 1.6 else "gem", 0)
            else:
                b.a.tone[y, x] = 0
    return b


def b_short():
    b = Bow(17, 17, [(0, 7), (0.45, 7), (0.8, 3), (1, 0)], [(0, 3), (0.8, 3), (1, 2)],
            lambda t, s: "leather" if t < 0.18 else ("bronze" if t < 0.28 or 0.72 < t < 0.8 else "red"))
    for r in range(5, 13, 2):
        b.both([(int(round(np.interp(r / 17, [k[0] for k in b.shape], [k[1] for k in b.shape]))) - 1, r)], "red", 2, 3)
    b.both([(1, 18), (2, 19), (3, 19), (4, 18)], "horn", 0, 1)
    b.put(8, 1, "gem", 0), b.put(8, 0, "gem", 1)
    return b


def b_tall():
    """A yumi: taller than she is, held a third of the way up, slim, with ends that bend forward again."""
    UP, DOWN = 74, 37

    def mat(t, s):
        n = t * (UP if s < 0 else DOWN)
        if n < 5:
            return "g_candy"
        if n < 7:
            return "g_gold"
        return "g_white" if n % 12 < 1.3 or 12 < n % 24 < 14.4 and n > 24 else "g_lacquer"      # rattan bindings, single and double
    b = Bow(UP, DOWN, [(0, 7), (0.2, 9), (0.42, 10), (0.62, 8), (0.8, 4), (0.92, 1), (1, 0)], [(0, 3), (0.8, 3), (0.86, 2), (1, 2)], mat)
    for s, end in ((1, UP), (-1, DOWN)):                                          # the tips, bent forward, in gold
        for f, k in ((0, 1), (1, 2), (1, 3), (2, 4), (3, 5)):
            b.put(f, s * (end + k), "g_gold", 0 if s == 1 else 1)
            if k < 4:
                b.put(f - 1, s * (end + k), "g_gold", 1 if s == 1 else 2)
    for k, (f, q) in enumerate([(10, -6), (11, -7), (11, -8), (11, -9)]):           # a cord and tassel under her hand
        b.put(f, q, "g_gold", 0 if k % 2 else 1)
    for q in range(-17, -9):
        for f in ((10, 11, 12) if q < -10 else (11,)):
            b.put(f, q, "g_candy", 0 if f == 12 else 1 if f == 11 else 2)
    return b


def b_branch(frame=0, pull=1.0):
    wob = [(0, 7), (0.18, 8), (0.34, 6), (0.52, 7), (0.7, 4), (0.86, 3), (1, 0)]
    b = Bow(27, 25, wob, [(0, 4), (0.3, 3), (0.8, 3), (1, 2)], lambda t, s: "g_wood")
    for r in (3, 8, 13, 18, -5, -10, -16):
        b.put(5 if abs(r) < 12 else 4, r, "g_wood", 2)
    for f, r in ((8, 13), (9, 14), (10, 15), (10, 16), (8, -9), (9, -10), (10, -10)):                         # twigs
        b.put(f, r, "g_wood", 1)
    for f, r, flip in ((10, 18, 1), (12, 15, 1), (1, 28, 1), (4, 24, 1), (11, -11, -1), (12, -9, 1), (2, -26, -1)):
        sway = math.sin(2 * math.pi * (frame / BF * 2 + f * 0.13 + r * 0.05))         # each leaf in its own time
        lift = 1 if sway > 0.45 else -1 if sway < -0.6 else 0
        for df, dr, tone in ((0, 0, 1), (1, 0, 1), (1, 1, 0), (2, 1, 0), (0, 1, 2)):
            b.put(f + df, r + dr * flip + (lift if df == 2 or df == 1 and dr else 0), "g_leaf", tone)
    for f, r in ((9, 6), (6, -18)):                                                                             # blossoms
        for df, dr in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            b.put(f + df, r + dr, "g_petal", 0 if dr >= 0 else 1)
        b.put(f, r, "g_gold", 1)
    k = frame - 6                                                                  # now and then a petal comes loose and drifts down
    if 0 <= k < 16:
        f, r = 11 + int(round(2.2 * math.sin(k * 0.7))) + k // 5, 5 - int(k * 2.2)
        b.put(f, r, "g_petal", 0), b.put(f + (1 if k % 4 < 2 else 0), r - (0 if k % 4 < 2 else 1), "g_petal", 1)
    return b


def b_wing(frame=0, pull=1.0):
    """Two dragon wings, spread: the arm bone is the limb, fingers fan out from the wrist with skin hung between them."""
    b = Bow(31, 31, [(0, 7), (0.3, 9), (0.6, 10), (0.8, 6), (1, 0)], [(0, 4), (0.6, 4), (0.8, 3), (1, 2)], lambda t, s: "g_hide")
    wrist = (9, 19)
    tips = []
    for i, (f, q) in enumerate([(6, 44), (17, 40), (24, 30), (25, 18), (19, 8)]):       # half folded at rest, spread as she draws
        n, a = math.hypot(f - wrist[0], q - wrist[1]), math.atan2(q - wrist[1], f - wrist[0])
        a += (math.atan2(25, -3) - a) * 0.38 * (1 - pull)
        n *= 0.84 + 0.16 * pull
        tips.append((int(round(wrist[0] + n * math.cos(a))), int(round(wrist[1] + n * math.sin(a)))))
    for s in (1, -1):
        pt = lambda f, q: (GX - f, GY - s * q)
        edge = [wrist, tips[0]]
        for (f0, q0), (f1, q1) in zip(tips, tips[1:] + [(9, 3)]):                    # the skin's edge sags in between two fingers
            mf, mq = (f0 + f1) / 2, (q0 + q1) / 2
            edge += [(mf + (wrist[0] - mf) * 0.3, mq + (wrist[1] - mq) * 0.3), (f1, q1)]
        skin = b.a.mask("poly", [pt(*e) for e in edge]) & (b.a.mat == "")
        ys, xs = np.nonzero(skin)
        for y, x in zip(ys, xs):
            f, q = GX - x, s * (GY - y)
            a = math.atan2(q - wrist[1], f - wrist[0])
            angs = [math.atan2(tq - wrist[1], tf - wrist[0]) for tf, tq in tips]
            near = min((a - k for k in angs if a >= k), default=1.0)                 # just above a finger: lit; under one: in its shadow
            far = min((k - a for k in angs if a < k), default=1.0)
            tone = 2 if far < 0.13 else (0 if near < 0.12 and s == 1 else 1)
            b.a.put(x, y, "g_wing", min(2, tone + (1 if s == -1 and tone == 1 and math.hypot(f - wrist[0], q - wrist[1]) < 8 else 0)))
        for i, tip in enumerate(tips):                                               # the fingers, each with a claw at its end
            b.a.fill(b.a.mask("line", [pt(*wrist), pt(*tip)]), "g_hide", 0 if s == 1 else 1)
            n = math.hypot(tip[0] - wrist[0], tip[1] - wrist[1])
            for k in (1, 2):
                b.a.put(*[int(round(v)) for v in pt(tip[0] + (tip[0] - wrist[0]) / n * k, tip[1] + (tip[1] - wrist[1]) / n * k)], "bone", 0 if s == 1 else 1)
        for q in (8, 11, 14, 23, 26):                                                # plates along the arm bone
            x0, w = b.at(q / 31)
            b.a.put(x0, GY - s * q, "g_hide", 0), b.a.put(x0 + 1, GY - s * q, "g_hide", 3), b.a.put(x0 + 2, GY - s * q, "g_hide", 2)
        for f, q in ((1, 32), (2, 33), (3, 33)):
            b.put(f, s * q, "bone", 0 if s == 1 else 1)
    b.band((4, 5), "g_gold")
    b.poly([(8, 3), (11, 2), (13, 0), (11, -2), (8, -3)], "g_gold", None, False)      # a gold boss before her fist
    # a dragon's eye on each wrist, where the fingers meet, clear of her hand and the arrow
    lid = {17: 1, 18: 0, 19: 0, 20: 1}.get(frame, 3)                                  # how far it is open: it blinks once a loop
    look = -1 if 4 <= frame < 10 else 1 if 10 <= frame < 14 else 0
    hot = 0.5 + 0.5 * math.sin(2 * math.pi * frame / BF)
    wide = {0: 5, 1: 5, 2: 4, 3: 2}
    for s in (1, -1):
        cf, cq = 10, s * 19
        for dq in range(-4, 5):
            for df in range(-7, 8):
                if abs(dq) == 4 and abs(df) <= 3 or abs(dq) < 4 and wide[abs(dq)] < abs(df) <= wide[abs(dq)] + 2:
                    b.put(cf + df, cq + dq, "g_hide", 0 if dq > 1 else 2 if dq < -1 else 1)      # the lids' rim
                elif abs(dq) < 4 and abs(df) <= wide[abs(dq)]:
                    if abs(dq) > lid or lid == 0:
                        b.put(cf + df, cq + dq, "g_hide", 3 if dq == -lid - (1 if lid else 0) else 0 if dq > 0 else 1)
                    elif df == look or abs(df - look) == 1 and abs(dq) == 0 and hot < 0.4:
                        b.put(cf + df, cq + dq, "g_dark", 2)                                      # the slit, wider while the fire is low
                    else:
                        b.put(cf + df, cq + dq, "g_ember", 0 if abs(df - look) <= 2 + (hot > 0.6) else 1)
        if lid > 1:
            b.put(cf + look + 2, cq + 1, "white", 0)
    return b


def b_moon(frame=0, pull=1.0):
    """A whole crescent moon, broad in the middle and running out to two long points, with its own shine."""
    b = Bow(1, 1, [(0, 7), (1, 7)], [(0, 1), (1, 1)], lambda t, s: "g_moon", ties=((7, 30), (7, 30)))
    ys, xs = np.mgrid[0:BH, 0:BW]
    f, q = GX - xs, GY - ys
    outer, inner = np.hypot(f + 20.5, q) <= 34.6, np.hypot(f + 41, q) <= 45
    m = outer & ~inner
    deep = 34.6 - np.hypot(f + 20.5, q)                                              # how far in from the outer rim
    for y, x in zip(*np.nonzero(m)):
        d, up = deep[y, x], q[y, x]
        tone = 0 if d < (2.6 if up > -6 else 1.2) else (1 if d < (6 if up > 4 else 4) else 2)
        b.a.put(x, y, "g_moon", tone)
    round_ = [(df, dq) for df in (-1, 0, 1, 2) for dq in (-1, 0, 1, 2) if (df, dq) not in ((-1, -1), (2, 2), (-1, 2), (2, -1))]
    for cf, cq, pts in ((8, 12, round_), (8, -14, round_), (3, 21, [(0, 0), (1, 0), (0, 1), (1, 1)]), (3, -23, [(0, 0), (1, 0), (0, 1), (1, 1)]), (10, -8, [(0, 0), (0, 1)]), (6, 8, [(0, 0)])):
        for df, dq in pts:                                                            # craters: the bowl dark where the rim shades it, lit across
            low = (df, dq - 1) not in pts
            b.put(cf + df, cq + dq, "g_moon", 0 if low and len(pts) > 2 else 2)
            if (df, dq + 1) not in pts and len(pts) > 4:
                b.put(cf + df, cq + dq, "g_moon", 3)
    for r in range(-5, 6):                                                           # the grip: violet cloth between two gold bands
        for k in range(4, 9):
            b.put(k, r, "g_gold" if abs(r) == 5 else "g_violet", 0 if k == 8 else 1 if (r + k) % 3 else 2)
    star = [(0, 0, 0), (1, 0, 0), (-1, 0, 1), (0, 1, 0), (0, -1, 1), (0, 2, 0), (0, 3, 1), (0, -2, 1), (0, -3, 2), (2, 0, 0), (3, 0, 1), (-2, 0, 1), (-3, 0, 2),
            (1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 2)]
    beat = [0.5 + 0.5 * math.sin(2 * math.pi * (frame / BF * n + k)) for n, k in ((2, 0.0), (3, 0.4), (3, 0.75))]      # the stars twinkle in turn
    for df, dq, tone in star:
        far = abs(df) + abs(dq)
        if far <= 1 + 2.4 * beat[0]:                                                       # a big one before the upper point, two small ones below
            b.put(17 + df, 19 + dq, "g_gold", 0 if beat[0] > 0.85 else tone)
        for (f0, q0), k in (((18, -13), 1), ((12, -24), 2)):
            if far <= (0 if beat[k] < 0.25 else 1 if beat[k] < 0.8 else 2) and (far < 2 or df == 0 or dq == 0):
                b.put(f0 + df, q0 + dq, "g_gold", 0 if far == 0 or beat[k] > 0.85 else 1)
    b.halo = ("b9c8ff", 5, 0.4 + 0.16 * math.sin(2 * math.pi * frame / BF))
    return b


def b_feather():
    b = Bow(25, 25, [(0, 7), (0.3, 8), (0.65, 6), (0.9, 2), (1, 0)], [(0, 3), (1, 2)], lambda t, s: "g_gold")
    # a wing on each limb: broad feathers that lie over each other, the longest outermost
    for a, tip, c in (((3, 24), (6, 35), (7, 20)), ((5, 21), (11, 32), (9, 16)), ((7, 17), (15, 27), (9, 12)), ((8, 13), (17, 21), (9, 8)), ((8, 9), (16, 14), (8, 4))):
        for s, tones in ((1, (0, 1, 2)), (-1, (1, 2, 2))):
            pts = lambda q: [(GX - f, GY - s * r) for f, r in q]
            mid = ((a[0] + tip[0]) / 2 + 1, (a[1] + tip[1]) / 2 - 1)
            low = ((c[0] + tip[0]) / 2 + 2, (c[1] + tip[1]) / 2 - 1)
            m = b.a.mask("poly", pts([a, tip, low, c])) & (b.a.mat != "g_gold")
            b.a.fill(m, "g_white", tones[1])
            edge = b.a.mask("line", pts([a, tip])) & (b.a.mat != "g_gold")
            b.a.fill(edge, "g_white", 3 if s == -1 else 2)
            b.a.fill(b.a.mask("line", pts([mid, tip])) & (b.a.mat != "g_gold"), "g_white", tones[0])
    b.both([(8, 0), (9, 0), (8, 1), (9, 1)], "gem", 0, 1)
    return b


def b_heart():
    b = Bow(14, 14, [(0, 6), (0.12, 7), (0.45, 9), (0.75, 7), (1, 0)], [(0, 3), (0.6, 3), (1, 2)],
            lambda t, s: "g_white" if t < 0.2 else "g_pink")
    b.both([(-1, 15), (-2, 15), (-3, 14)], "g_gold", 0, 1)
    for y, line in enumerate(["01010", "11111", "11111", "01110", "00100"]):
        for x, c in enumerate(line):
            if c == "1":
                b.put(12 - x, 2 - y, "g_candy", 0 if (x, y) in ((1, 0), (1, 1)) else (1 if y < 3 else 2))
    return b


def b_candy():
    b = Bow(22, 22, arc(BELLY), [(0, 3), (1, 3)], lambda t, s: "g_white")
    hook = [(0, 23), (0, 24), (1, 25), (2, 26), (3, 26), (4, 26), (5, 25), (6, 24), (6, 23)]
    for s in (1, -1):
        for i, (f, r) in enumerate(hook):
            for df, dr in ((0, 0), (0, -1), (-1, 0)):
                b.put(f + df, s * (r + dr), "g_candy" if i % 4 < 2 else "g_white", 0 if s == 1 else 1)
    for row in range(-22, 23):
        x0, w = b.at(abs(row) / 22)
        for k in range(w):
            if (row + k) % 6 < 3:
                b.a.put(x0 + k, GY + row, "g_candy", min(2, k))
    for df, dr, tone in ((0, 0, 0), (1, 1, 1), (2, 2, 1), (2, 1, 1), (1, -1, 1), (2, -2, 2), (2, -1, 2), (1, 0, 1)):            # a green bow
        b.put(8 + df, 7 + dr, "g_leaf", tone)
    return b


def b_bone(frame=0, pull=1.0):
    b = Bow(30, 26, [(0, 7), (0.3, 8), (0.6, 7), (0.85, 3), (1, 0)], [(0, 3), (0.7, 3), (1, 2)],
            lambda t, s: "leather" if t < 0.13 else "bone")
    for s, n in ((1, 30), (-1, 26)):
        for r in range(6, n - 3, 4):                                                                             # vertebrae, each with a spine
            x0, w = b.at(r / n)
            f = GX - x0
            glow = 0.5 + 0.5 * math.cos(2 * math.pi * (frame / BF * 2 - r / 22))                # embers between the bones: the glow runs out from her hand
            for k in range(w):
                b.put(f - k, s * r, "g_ember", 0 if glow > 0.8 else 1 if glow > 0.45 else 2 if glow > 0.2 else 3)
            L = max(1, int(round(4 - 3 * r / n)))
            for k in range(1, L + 1):
                b.put(f + k, s * (r + 1 + k // 2), "bone", 0 if s == 1 else 1)
    b.both([(1, 27), (2, 28)], "bone", 0, 1)
    for f, r in ((7, 0), (8, 0), (8, 1), (7, 1)):
        b.put(f, r, "g_ember", 1 if r else 2)
    return b


def b_clock(frame=0, pull=1.0):
    b = Bow(19, 19, [(0, 7), (0.4, 8), (0.42, 8), (1, 3)], [(0, 4), (0.4, 4), (0.42, 2), (1, 2)],
            lambda t, s: "leather" if t < 0.16 else ("g_iron" if t < 0.42 else "g_brass"), ties=((3, 20), (3, 20)))
    for s in (1, -1):                                                                                              # the wheels at the ends
        cx, cy = GX - 2, GY - s * 20
        b.a.fill(b.a.mask("ellipse", [cx - 5, cy - 5, cx + 5, cy + 5]), "g_brass")
        b.a.fill(b.a.mask("ellipse", [cx - 3, cy - 3, cx + 3, cy + 3]), "g_dark", 0)
        for k in range(3):                                                                  # an open wheel: its spokes go round as the string is drawn
            t = s * (pull * 2.6 + 0.5) + k * 2 * math.pi / 3
            for d in (1, 2, 3):
                b.a.put(int(round(cx + d * math.cos(t))), int(round(cy + d * math.sin(t))), "g_brass", 0)
        for k in range(8):                                                                  # and its teeth
            t = s * (pull * 2.6 + 0.2) + k * math.pi / 4
            b.a.put(int(round(cx + 6 * math.cos(t))), int(round(cy + 6 * math.sin(t))), "g_brass", 1 if math.sin(t) < 0 else 2)
        b.a.put(cx, cy, "g_white", 0)
    for f, r in ((9, 4), (10, 4), (11, 4), (11, 5), (11, 6)):                                                      # the sight
        b.put(f, r, "g_iron", 0)
    b.put(11, 7, "gem" if frame % 12 < 9 else "white", 0)
    for r in (-7, 7):
        b.put(6, r, "g_brass", 0)
    return b


MOVING = ("moon", "wing", "branch", "clock", "crystal", "bone")      # the rest are still pictures (and so are these in performance mode: frame 0)
BOWS = [
    ("horn", "Horn recurve (hers now)", b_horn), ("crystal", "Crystal", b_crystal), ("short", "Scale shortbow", b_short),
    ("heart", "Little heart", b_heart), ("clock", "Clockwork", b_clock), ("candy", "Candy cane", b_candy),
    ("moon", "Crescent moon", b_moon), ("feather", "Feathered", b_feather), ("branch", "Living branch", b_branch),
    ("wing", "Dragon wing", b_wing), ("bone", "Bone spine", b_bone), ("tall", "Yumi (taller than she is)", b_tall),
]


def halo(px, colour, reach, strength):
    """A soft shine round a picture, real transparency."""
    solid = px[..., 3] > 0
    out = px.copy()
    ys, xs = np.nonzero(solid)
    for y in range(max(0, ys.min() - reach), min(px.shape[0], ys.max() + reach + 1)):
        for x in range(max(0, xs.min() - reach), min(px.shape[1], xs.max() + reach + 1)):
            if not solid[y, x]:
                d = np.hypot(ys - y, xs - x).min()
                if d <= reach:
                    out[y, x] = (*rgb(colour), int(255 * strength * (1 - (d - 1) / reach)))
    return out


@functools.lru_cache(maxsize=None)
def bow(id, frame=0, pull=1.0):
    """(picture, grip pivot, upper tie, lower tie): the ties as (behind the grip point, up from it)."""
    make = next(f for i, _, f in BOWS if i == id)
    b = make(frame, pull) if id in MOVING else make()
    if hasattr(b, "picture"):
        px, (gx, gy) = b.picture, b.origin
    else:
        px, (gx, gy) = b.a.render(), (GX, GY)
    if hasattr(b, "halo"):
        px = halo(px, *b.halo)
    (ux, ur), (lx, lr) = b.ties
    return px, (gx + 0.5, gy + 0.5), (ux, ur), (lx, -lr)


# ---- strips: strings and cords ------------------------------------------------------------------------------------------------

class Strip:
    """One frame of a strip: x wraps round (it repeats), y = 0 is the middle row."""

    def __init__(self, period, half):
        self.p, self.half = period, half
        self.px = np.zeros((2 * half + 1, period, 4), dtype=float)

    def put(self, x, y, colour, alpha=1.0):
        y += self.half
        if 0 <= y < self.px.shape[0]:
            x = int(x) % self.p
            if alpha >= self.px[y, x, 3] / 255:
                self.px[y, x] = (*rgb(colour), 255 * alpha)

    def glow(self, colour, reach, strength):
        solid = self.px[..., 3] > 200
        ys, xs = np.nonzero(solid)
        c = rgb(colour)
        for y in range(self.px.shape[0]):
            for x in range(self.p):
                if solid[y, x] or len(ys) == 0:
                    continue
                dx = np.abs(xs - x)
                d = np.sqrt(np.minimum(dx, self.p - dx) ** 2 + (ys - y) ** 2).min()
                a = 255 * strength * max(0.0, 1 - (d - 1) / reach)
                if a > self.px[y, x, 3]:
                    self.px[y, x] = (*c, a)
        return self


FR = 6      # frames of a moving strip


def s_linen(f):
    s = Strip(4, 0)
    for x in range(4):
        s.put(x, 0, "ece2cf")
    return s


def s_braid(f):
    s = Strip(3, 1)
    for x in range(3):
        s.put(x, 0, "f6cf72" if x == 0 else "e0a93b")
        s.put(x, 1, "6e4a14")
    return s


def s_vine(f):
    s = Strip(28, 5)
    for x in range(28):                                 # the thin stem winds round behind
        y = -1.9 * math.sin(2 * math.pi * x / 14)
        for yy in (math.floor(y), math.floor(y) + 1):
            s.put(x, yy, "2c6428")
    for x in range(28):                                 # the main stem, two pixels thick
        y = int(round(1.2 * math.sin(2 * math.pi * x / 14)))
        s.put(x, y, "8fd050"), s.put(x, y + 1, "47902f")
    for i, (x, d) in enumerate(((2, -1), (10, 1), (16, -1), (24, 1))):      # leaves: a dark edge and a light heart, so they hold when turned
        sway = 1 if (f + 2 * i) % FR < FR // 2 else 0
        for dx, dy, c in ((0, 2, "35782f"), (1, 2, "5fae3c"), (2, 2, "35782f"), (0, 3, "5fae3c"), (1, 3, "a5dc62"), (2, 3, "5fae3c"),
                          (1 + sway, 4, "a5dc62"), (2 + sway, 4, "5fae3c")):
            s.put(x + dx, d * dy, c)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            s.put(6 + dx, dy, "f2c23e" if dx == dy == 0 else ("ffd9ea" if dx == 0 or dy == 0 else "e277aa"))
    return s


def s_fire(f):
    s = Strip(18, 5)
    for x in range(18):
        s.put(x, 0, "fff3b0")
        for side in (-1, 1):
            h = 1.4 + 1.3 * math.sin(2 * math.pi * (x / 9 - f / FR) + side) + 1.0 * math.sin(2 * math.pi * (x / 6 + f / FR * 2) + 2 * side)
            for k in range(1, 1 + max(0, int(round(h)))):
                s.put(x, side * k, ("ffc94a", "ff8a2a", "d9441e")[min(k - 1, 2)])
    return s.glow("ff7a20", 3, 0.4)


def s_frost(f):
    s = Strip(22, 5)
    for x in range(22):
        s.put(x, 0, "ffffff" if (x - f * 22 // FR) % 22 < 5 else "bdeeff"), s.put(x, 1, "5aaee0")
    for x, h, d in ((2, 4, 1), (8, 3, -1), (13, 4, -1), (18, 3, 1)):        # icicles: broad at the foot, a white point
        for k in range(1, h + 1):
            for w in range(3 if k == 1 else 2 if k < h else 1):
                s.put(x + w, d * k, "ffffff" if w == 0 and k > 1 else "8fd6f5" if w < 2 else "5aaee0")
    return s.glow("5ab8ff", 2, 0.3)


def s_bolt(f):
    s = Strip(24, 5)
    r = np.random.RandomState(11 + f)
    ks = [0] + [int(v) for v in r.randint(-3, 4, 5)] + [0]
    last = 0
    for x in range(24):
        y = int(round(np.interp(x, np.arange(7) * 4, ks)))
        for yy in range(min(last, y), max(last, y) + 1):
            s.put(x, yy, "ffffff" if x % 5 else "d8f0ff")
        last = y
    x0, d = int(r.randint(3, 20)), 1 if f % 2 else -1
    for k in range(1, 4):
        s.put(x0 + k, int(round(np.interp(x0, np.arange(7) * 4, ks))) + d * k, "9fd8ff")
    return s.glow("4aa0ff", 3, 0.5)


def s_star(f):
    s = Strip(24, 4)
    for x in range(24):
        s.put(x, 0, "e6c6ff" if (x + 2 * f) % 6 < 3 else "a96bf0")
    for i, x in enumerate((4, 12, 20)):
        lit = (f + 2 * i) % FR < 3
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) + (((2, 0), (-2, 0), (0, 2), (0, -2)) if lit else ()):
            s.put(x + dx, dy, "ffffff" if (dx, dy) == (0, 0) or lit and abs(dx) + abs(dy) == 1 else "d59bff")
    return s.glow("9a50ff", 3, 0.42)


def s_water(f):
    s = Strip(12, 3)
    for x in range(12):
        y = int(round(1.3 * math.sin(2 * math.pi * (x / 12 - f / FR))))
        s.put(x, y - 1, "dff6ff"), s.put(x, y, "5fb8f0"), s.put(x, y + 1, "2c74c8")
    s.put(3 + 2 * f, -3 if f % 2 else 3, "bfe8ff", 0.9)
    return s


def s_silk(f):
    s = Strip(14, 1)
    for x in range(14):
        s.put(x, 0, "dfe6f2", 0.75)
    for x, w in ((2, 1), (8, 2)):
        for k in range(w + 1):
            s.put(x + k, 0, "ffffff"), s.put(x + k, 1, "8fc4ea")
        s.put(x, -1, "cfeaff")
    s.put((f * 14 // FR), 0, "ffffff")
    return s


def s_helix(f):
    s = Strip(16, 2)
    for x in range(16):
        ph = 2 * math.pi * (x / 16 - f / FR)
        front = math.cos(ph) > 0
        gold, silver = (("ffe27a", "c8902a"), ("8f9bb8", "667092")) if front else (("a8741c", "7a5212"), ("f8faff", "aeb8d2"))
        y = int(round(1.3 * math.sin(ph)))
        for at, (light, dark) in (((-y, silver), (y, gold)) if front else ((y, gold), (-y, silver))):
            s.put(x, at, light), s.put(x, at + 1, dark)
    return s


def s_rainbow(f):
    s = Strip(21, 1)
    c = ("ff5f6a", "ffab4a", "ffe95c", "6fe07a", "58c8ff", "7a86ff", "d884ff")
    for x in range(21):
        k = int((x / 3 - f * 7 / FR) % 7)
        s.put(x, 0, c[k])
        s.put(x, 1, c[k], 0.45), s.put(x, -1, c[k], 0.45)
    s.put(f * 21 // FR, 0, "ffffff")
    return s


def s_candy(f):
    s = Strip(6, 1)
    for x in range(6):
        for y in (-1, 0, 1):
            on = (x + y) % 6 < 3
            s.put(x, y, ("ff7a74", "e2303a", "a5182b")[y + 1] if on else ("ffffff", "eef0f8", "b9c0d8")[y + 1])
    return s


def s_chain(f):
    s = Strip(9, 2)
    for x in range(1, 6):                                # a link seen flat, then one seen on edge
        s.put(x, -1, "d5dbe8"), s.put(x, 1, "6b7488")
    s.put(0, 0, "aab2c4"), s.put(6, 0, "6b7488"), s.put(0, -1, "5a6276", 0.9), s.put(6, 1, "3b4154", 0.9)
    for x in (5, 7, 8, 9, 10):
        s.put(x, 0, "eef2fa" if x < 9 else "aab2c4")
    for x in (7, 8):
        s.put(x, 1, "3b4154")
    return s


def s_spine(f):
    s = Strip(7, 3)
    for x in range(5):
        s.put(x, -1, "fff6e4"), s.put(x, 0, "ecd9b8"), s.put(x, 1, "c2a37f")
    s.put(5, 0, "6b5038"), s.put(6, 0, "6b5038")
    s.put(2, -2, "fff6e4"), s.put(3, -3, "ecd9b8"), s.put(3, -2, "ecd9b8"), s.put(2, 2, "c2a37f")
    return s


def s_bunting(f):
    s = Strip(30, 5)
    for x in range(30):
        s.put(x, -2, "f4ead2")
    for i, c in enumerate(("e2303a", "f2c23e", "3f9fd8")):
        x0 = i * 10 + 2
        lean = 1 if (f + i * 2) % FR < 3 else 0
        for r, w in enumerate((5, 5, 3, 3, 1)):
            for k in range(w):
                s.put(x0 + (5 - w) // 2 + k + (lean if r > 2 else 0), -1 + r, c)
    return s


STRINGS = [
    ("linen", "Linen (hers now)", s_linen), ("braid", "Mustard braid", s_braid), ("silk", "Spider silk, dew", s_silk),
    ("helix", "Gold and silver twist", s_helix), ("candy", "Candy", s_candy), ("rainbow", "Rainbow", s_rainbow),
    ("water", "Running water", s_water), ("vine", "Winding vine", s_vine), ("frost", "Frost", s_frost),
    ("fire", "Flame", s_fire), ("bolt", "Lightning", s_bolt), ("star", "Starlight", s_star),
]
CORDS = [
    ("braid", "Mustard braid (hers now)", s_braid), ("chain", "Iron chain", s_chain), ("spine", "Bone spine", s_spine),
    ("candy", "Candy", s_candy), ("vine", "Winding vine", s_vine), ("bunting", "Bunting", s_bunting),
    ("water", "Running water", s_water), ("fire", "Flame", s_fire), ("bolt", "Lightning", s_bolt), ("star", "Starlight", s_star),
]
STRIPS = {i: f for i, _, f in STRINGS + CORDS}


def blend(dst, y, x, c):
    a = c[3] / 255.0
    if a <= 0:
        return
    da = dst[y, x, 3] / 255.0
    out = a + da * (1 - a)
    dst[y, x, :3] = (np.asarray(c[:3]) * a + dst[y, x, :3] * da * (1 - a)) / out
    dst[y, x, 3] = 255 * out


def lay(dst, path, strip):
    """Lays a strip along a path of points (x, y), nearest pixel, carrying the pattern on round the corners."""
    done = 0.0
    h, w = dst.shape[:2]
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        r = strip.half + 1
        for y in range(max(0, int(min(y0, y1)) - r), min(h, int(max(y0, y1)) + r + 1)):
            for x in range(max(0, int(min(x0, x1)) - r), min(w, int(max(x0, x1)) + r + 1)):
                dx, dy = x + 0.5 - x0, y + 0.5 - y0
                s, n = dx * ux + dy * uy, -dx * uy + dy * ux
                k = int(math.floor(n + 0.5)) + strip.half
                if 0 <= s < L and 0 <= k < strip.px.shape[0]:
                    blend(dst, y, x, strip.px[k, int(done + s) % strip.p])
        done += L


# ---- the claw line: handles, barrels, hooks -------------------------------------------------------------------------------------

CW, CH, CY, X0 = 44, 31, 15, 4       # one part's canvas, the aim line's row, and where a part's front joint is (its left end)


def part():
    return Art(CW, CH)


def R(a, x0, y0, x1, y1, mat, flat=None):
    a.fill(a.mask("rect", [X0 + x0, CY + y0, X0 + x1, CY + y1]), mat, flat)


def L(a, pts, mat, flat, width=1):
    a.fill(a.mask("line", [(X0 + x, CY + y) for x, y in pts], width), mat, flat)


def P(a, pts, mat, flat=None):
    a.fill(a.mask("poly", [(X0 + x, CY + y) for x, y in pts]), mat, flat)


def D(a, x, y, mat, tone):
    a.put(X0 + x, CY + y, mat, tone)


# handles: x = 0 touches the barrel's back; each returns how far behind that her hand closes

def h_horn(a):
    L(a, [(0, -3), (4, -7), (8, -7)], "horn", 0), L(a, [(0, 3), (4, 7), (8, 7)], "horn", 2)
    R(a, 8, -7, 9, 7, "leather")
    for y in range(-5, 6, 2):
        D(a, 8, y, "leather", 2)
    return 8


def h_bronze(a):
    L(a, [(0, -3), (7, -6)], "bronze", 1), L(a, [(0, 3), (7, 6)], "bronze", 2)
    R(a, 7, -6, 8, 6, "leather")
    for y in range(-4, 5, 2):
        D(a, 7, y, "leather", 2), D(a, 8, y, "leather", 0)
    R(a, 7, -7, 8, -6, "bronze", 0), R(a, 7, 6, 8, 7, "bronze", 2)
    return 8


def h_ring(a):
    ring = a.mask("ellipse", [X0, CY - 6, X0 + 10, CY + 6]) & ~a.mask("ellipse", [X0 + 2, CY - 4, X0 + 7, CY + 4])
    a.fill(ring, "leather")
    for y in range(-3, 4, 2):
        D(a, 9, y, "leather", 0)
    return 8


def h_vine(a):
    for i in range(80):
        t = i / 79 * math.pi * 1.0
        x, y = 9.5 * math.sin(t), -6.5 * math.cos(t)
        w = math.sin(i * 0.55)
        D(a, int(round(x)), int(round(y)), "g_wood", 0 if w > 0 else 2)
        D(a, int(round(x - 1)), int(round(y)), "g_leaf" if w > 0 else "g_wood", 1)
    for x, y in ((4, -8), (7, 7), (11, -3)):
        for dx, dy, t in ((0, 0, 1), (1, 0, 0), (1, -1, 0), (2, -1, 1)):
            D(a, x + dx, y + dy, "g_leaf", t)
    return 8


def h_guard(a):
    R(a, 0, -1, 10, 1, "leather")                                 # a sword's hilt, held along the aim line, with a golden basket
    for x in range(1, 10, 2):
        D(a, x, 0, "leather", 2), D(a, x, -1, "leather", 1)
    L(a, [(0, -3), (3, -6), (8, -6), (11, -2)], "g_gold", 0), L(a, [(0, 3), (3, 6), (8, 6), (11, 2)], "g_gold", 2)
    R(a, 0, -4, 1, 4, "g_gold"), R(a, 11, -2, 13, 2, "g_gold")
    D(a, 12, 0, "g_candy", 0), D(a, 12, 1, "g_candy", 1)
    return 7


def h_bone(a):
    for s, t in ((-1, 0), (1, 2)):
        L(a, [(0, 3 * s), (4, 6 * s), (8, 6 * s)], "bone", t, 2)
    R(a, 8, -6, 9, 6, "bone")
    for y in (-7, 7):                                             # knuckle ends
        for x in (7, 10):
            D(a, x, y, "bone", 0 if y < 0 else 2), D(a, x, y - (1 if y > 0 else -1), "bone", 1)
        R(a, 8, y, 9, y, "bone", 1)
    for y in (-2, 1, 3):
        D(a, 8, y, "bone", 2)
    return 8


def h_iron(a):
    R(a, 0, -2, 6, 2, "g_iron")                                    # a T bar with a trigger
    D(a, 3, 0, "g_brass", 0), D(a, 5, 0, "g_brass", 1)
    R(a, 7, -8, 9, 8, "g_dark")
    for y in range(-6, 7, 3):
        R(a, 7, y, 9, y, "g_iron", 1)
    R(a, 6, -9, 10, -8, "g_brass", 0), R(a, 6, 8, 10, 9, "g_brass", 2)
    L(a, [(4, 3), (5, 5), (6, 5)], "g_brass", 1)
    return 8


def h_candy(a):
    pts = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, -1), (6, -2), (7, -3), (8, -4), (9, -3), (10, -2), (10, -1), (10, 0), (10, 1), (10, 2), (10, 3), (9, 4), (8, 5), (7, 5), (6, 4)]
    for i, (x, y) in enumerate(pts):
        for dy in (0, 1):
            D(a, x, y + dy, "g_candy" if i % 4 < 2 else "g_white", dy + (0 if y < 1 else 1))
            D(a, x - 1, y + dy, "g_candy" if i % 4 < 2 else "g_white", dy + (0 if y < 1 else 1))
    R(a, 0, -2, 1, 3, "g_leaf")
    return 9


HANDLES = [("horn", "Horn (hers now)", h_horn), ("bronze", "Bronze stirrup", h_bronze), ("ring", "Leather ring", h_ring),
           ("vine", "Twisted twigs", h_vine), ("guard", "Sword hilt", h_guard), ("bone", "Bones", h_bone), ("iron", "Iron bar", h_iron),
           ("candy", "Candy curl", h_candy)]


# barrels: x = 0 is the muzzle's front; each returns its length

def muzzle(a, mat="bronze", h=2, n=3):
    R(a, 0, -h, n - 1, h, mat)


def r_scale(a):
    R(a, 3, -4, 14, 4, "red")
    for x in range(4, 14):
        for y in range(-3, 4):
            if (x + 2 * y) % 4 == 0:
                D(a, x, y, "red", 2)
            elif (x + 2 * y) % 4 == 1 and y < 0:
                D(a, x, y, "red", 0)
    for x in (3, 13):
        R(a, x, -5, x + 1, 5, "bronze")
    muzzle(a)
    R(a, 8, -5, 9, -4, "gem", 0)
    return 15


def r_drum(a):
    R(a, 3, -4, 14, 4, "teal"), R(a, 4, -5, 13, 5, "teal")
    for x in (5, 12):
        R(a, x, -5, x, 5, "bronze")
    for x in (7, 10):
        for y in range(-2, 4):
            D(a, x, y, "teal", 2)
    R(a, 8, -1, 9, 1, "gem", 1)
    D(a, 8, -1, "gem", 0), D(a, 9, 1, "gem", 2)
    muzzle(a)
    return 15


def r_spool(a, cord="braid"):
    strip = STRIPS[cord](0).px                                        # the cord itself, wound on the spool: it takes the cord's colours
    cols = [tuple(int(v) for v in c[:3]) for c in strip.reshape(-1, 4) if c[3] > 200]
    cols = sorted(set(cols), key=lambda c: -(c[0] * 3 + c[1] * 6 + c[2]))
    pick = [cols[int(q * (len(cols) - 1))] for q in (0, 0.35, 0.7, 1)]
    dark = tuple(int(v * 0.4) for v in pick[3])
    lh.MAT["g_wound_" + cord] = tuple("%02x%02x%02x" % c for c in (pick[0], pick[1], pick[2], dark))
    m = "g_wound_" + cord
    R(a, 5, -4, 12, 4, m)
    for x in range(5, 13):
        for y in range(-4, 5):
            if (x + y) % 3 == 0:
                D(a, x, y, m, 2)
    for x in (3, 13):
        R(a, x, -7, x + 1, 7, "teal")
    muzzle(a)
    D(a, 8, 0, "gem", 0), D(a, 9, 0, "gem", 1)
    return 15


def r_log(a):
    R(a, 1, -5, 16, 5, "g_wood")
    for x0, x1, y in ((3, 8, -2), (10, 15, -1), (5, 12, 1), (2, 6, 3), (11, 14, 3)):
        for x in range(x0, x1):
            D(a, x, y, "g_wood", 2)
    a.fill(a.mask("ellipse", [X0 - 1, CY - 5, X0 + 3, CY + 5]), "g_wood", 0)
    a.fill(a.mask("ellipse", [X0, CY - 3, X0 + 2, CY + 3]), "g_dark", 0)
    for x in (6, 7, 8, 9, 13, 14):
        D(a, x, -5, "g_leaf", 0), D(a, x, -4, "g_leaf", 1)
    D(a, 7, -3, "g_leaf", 2), D(a, 14, -3, "g_leaf", 2)
    R(a, 11, -7, 11, -6, "bone", 1), R(a, 10, -8, 12, -8, "g_candy", 1), D(a, 10, -7, "g_candy", 2), D(a, 12, -7, "g_candy", 2), D(a, 11, -8, "g_white", 0)
    return 17


def r_glass(a):
    R(a, 3, -5, 15, 5, "g_ice")
    R(a, 4, -3, 14, 3, "g_violet")
    for x, y in ((6, -1), (9, 1), (12, -2), (11, 0), (7, 2)):
        D(a, x, y, "g_violet", 0)
    for x in range(5, 11):
        D(a, x, -4, "g_ice", 0)
    for x in (2, 15):
        R(a, x, -6, x + 1, 6, "g_silver")
    muzzle(a, "g_silver")
    return 17


def r_clock(a):
    R(a, 3, -4, 11, 4, "g_brass")
    cx, cy = X0 + 7, CY
    a.fill(a.mask("ellipse", [cx - 5, cy - 5, cx + 5, cy + 5]), "g_brass")
    for k in range(8):
        t = k * math.pi / 4
        x, y = cx + 6 * math.cos(t), cy + 6 * math.sin(t)
        a.put(int(round(x)), int(round(y)), "g_brass", 0 if y < cy else 2)
    a.fill(a.mask("ellipse", [cx - 3, cy - 3, cx + 3, cy + 3]), "g_iron")
    for dx, dy in ((0, 0), (0, -1), (0, -2), (1, 0), (2, 1)):
        a.put(cx + dx, cy + dy, "g_white", 0)
    muzzle(a, "g_iron", 3)
    return 13


def r_cannon(a):
    R(a, 2, -4, 18, 4, "g_iron")
    R(a, 9, -5, 18, 5, "g_iron")
    for x in (0, 8, 17):
        R(a, x, -6 if x else -5, x + 1, 6 if x else 5, "g_dark")
        D(a, x, -4, "g_iron", 0)
    R(a, 13, -8, 13, -6, "g_wood", 1)
    D(a, 13, -9, "g_ember", 1), D(a, 14, -10, "g_ember", 0)
    for x in (11, 15):
        D(a, x, 0, "g_brass", 0)
    return 19


def r_ribs(a):
    R(a, 1, -1, 15, 1, "g_ember")
    R(a, 2, -5, 15, -4, "bone", 0)
    for x in (4, 7, 10, 13):
        L(a, [(x + 1, -4), (x - 1, -1), (x - 1, 2), (x + 1, 5)], "bone", 1)
        D(a, x + 1, 5, "bone", 2), D(a, x - 1, 2, "bone", 2)
        D(a, x + 2, -6, "bone", 0)
    R(a, 14, -5, 15, 5, "bone")
    muzzle(a, "bone")
    return 16


BARRELS = [("scale", "Red scales (hers now)", r_scale), ("drum", "Teal drum", r_drum), ("spool", "Spool (shows cord)", r_spool),
           ("log", "Hollow log", r_log), ("glass", "Star glass", r_glass), ("clock", "Clockwork (short)", r_clock),
           ("cannon", "Iron cannon (long)", r_cannon), ("ribs", "Ribs and ember", r_ribs)]


# hooks: x = 0 is the tip; each returns its length (its back end meets the muzzle)

def o_shard(a, o):
    P(a, [(0, 0), (5, -3), (10, -3), (10, 3), (5, 3)], "gem")
    for x in range(2, 10):
        D(a, x, 0, "gem", 0)
    D(a, 0, 0, "white", 0)
    for s, t in ((-1, 0), (1, 2)):
        L(a, [(8, 4 * s), (11, 8 * s)] if o else [(10, 4 * s), (6, 4 * s)], "bronze", t)
    R(a, 9, -4, 10, 4, "bronze")
    return 11


def finger(a, shut, wide, o, s, mat, w0, w1):
    """One finger of a grabber, from its root to its tip: its points shut and wide open, o = how far it is open (0 to 1), s = -1 the upper
    one, 1 the lower one. The same finger in every step, so what is folded together is what opens (the user's rule)."""
    pts = [((1 - o) * p[0] + o * q[0], (1 - o) * p[1] + o * q[1]) for p, q in zip(shut, wide)]
    done = {}
    for k in range(61):
        t = k / 60 * (len(pts) - 1)
        i = min(int(t), len(pts) - 2)
        x, y = (pts[i][c] + (pts[i + 1][c] - pts[i][c]) * (t - i) for c in (0, 1))
        w = w0 + (w1 - w0) * (k / 60) ** 1.5
        for n in range(max(1, round(w))):                                   # built outward from its inner edge
            done.setdefault((round(x), round(y) + n), n / max(1, round(w) - 1) if w >= 1.5 else 0.5)
    for (x, y), out in done.items():
        D(a, x, y * s, mat, (0 if out > 0.6 else 1) if s < 0 else (2 if out > 0.6 else 1))


def o_talon(a, o):
    """Three bronze claws: folded together round a gap, sprung open when it gets there."""
    for s in (-1, 1):
        finger(a, [(9, 3), (6, 4), (3, 3), (0, 1)], [(9, 2), (7, 6), (3, 7), (0, 5)], o, s, "bronze", 3, 1)
    P(a, [(10, -1), (3 - o, 0), (10, 1)], "bronze", 1)
    R(a, 9, -4, 10, 4, "bronze")
    return 11


def o_fang(a, o):
    """Two fangs, shut like a beak with a seam between them."""
    for s in (-1, 1):
        finger(a, [(9, 1), (6, 1), (3, 1), (0, 1)], [(9, 2), (7, 5), (3, 5), (0, 2)], o, s, "bone", 4, 1)
    R(a, 9, -5, 10, 5, "bronze")
    return 11


def o_claw(a, o):
    """Her own hand, in miniature: red scales, black nails."""
    R(a, 8, -3, 12, 3, "red")
    for x, y in ((9, -1), (11, 1), (10, 2)):
        D(a, x, y, "red", 2)
    fingers = [[(8, -3), (5, -7), (2, -6)], [(8, 0), (4, 0), (2, 0)], [(8, 3), (5, 7), (2, 6)]] if o else \
        [[(8, -2), (5, -3), (3, -2)], [(8, 0), (4, 0), (2, 0)], [(8, 2), (5, 3), (3, 2)]]
    for (p, q, r), t in zip(fingers, (0, 1, 2)):
        L(a, [p, q, r], "red", t, 2)
        s = 0 if r[1] == 0 else (1 if r[1] < 0 else -1)
        for k in range(1, 3):
            D(a, r[0] - k, r[1] + (s * (k - 1) if o else 0), "claw", 0 if k == 1 else 1)
    R(a, 11, -4, 12, 4, "g_gold")
    return 13


def o_skull(a, o):
    gap = 4 if o else 0
    P(a, [(0, -1 - gap), (1, -3 - gap), (6, -4 - gap), (9, -6), (13, -5), (13, 1), (7, 0 - gap // 2)], "bone")
    P(a, [(1, 2 + gap), (7, 1 + gap // 2), (12, 1), (12, 3), (7, 4 + gap // 2), (2, 3 + gap)], "bone", 2)
    D(a, 9, -3, "g_ember", 0), D(a, 10, -3, "g_ember", 1), D(a, 2, -3 - gap, "bone", 3)
    for k, x in enumerate((1, 3, 5)):
        up = -gap + (k * gap) // 6
        D(a, x, up, "g_white", 0)
        if o:
            D(a, x, up + 1, "g_white", 0), D(a, x + 1, 1 + gap - k * gap // 6 - 1, "g_white", 1)
    L(a, [(11, -6), (14, -9)], "horn", 0, 2)
    R(a, 12, -3, 13, 3, "bronze")
    return 14


def o_bloom(a, o):
    if not o:
        P(a, [(0, 0), (4, -3), (8, -3), (9, 0), (8, 3), (4, 3)], "g_petal")
        L(a, [(2, 0), (7, -1)], "g_petal", 2)
        P(a, [(9, -3), (5, -4), (9, 0)], "g_leaf", 0), P(a, [(9, 3), (5, 4), (9, 0)], "g_leaf", 2)
    else:
        for s, t in ((-1, 0), (1, 1)):
            P(a, [(9, 0), (7, 5 * s), (4, 8 * s), (3, 5 * s), (6, 1 * s)], "g_petal", t)
            P(a, [(9, 2 * s), (10, 7 * s), (8, 9 * s), (7, 5 * s)], "g_petal", t + 1)
        P(a, [(8, -2), (2, 0), (8, 2)], "g_gold", 1)
        D(a, 1, 0, "g_gold", 0), D(a, 5, 0, "g_gold", 0)
    R(a, 9, -2, 11, 2, "g_leaf")
    return 12


def o_anchor(a, o):
    R(a, 3, -1, 12, 1, "g_steel")
    P(a, [(0, 0), (4, -3), (4, 3)], "g_steel")
    w = 8 if o else 5
    for s, t in ((-1, 0), (1, 1)):
        P(a, [(2, 0), (2, (w - 3) * s), (6, w * s), (9, w * s), (5, (w - 3) * s), (5, 0)], "g_steel", t)       # the arm
        P(a, [(8, (w - 3) * s), (11, w * s), (7, (w + 1) * s)], "g_steel", t + 1)                                 # its fluke
    R(a, 3, 0, 9, 0, "g_steel", 0)
    R(a, 10, -3, 11, 3, "g_brass")
    return 13


def o_flake(a, o):
    n = 7 if o else 4
    R(a, 1, 0, 11, 0, "g_ice", 0)
    c = 6
    for s in (-1, 1):
        L(a, [(c, 0), (c - n // 2, n * s)], "g_ice", 0 if s < 0 else 1), L(a, [(c, 0), (c + n // 2, n * s)], "g_ice", 1 if s < 0 else 2)
        if o:
            L(a, [(c - 2, 4 * s), (c - 5, 4 * s)], "g_ice", 0), L(a, [(c + 2, 4 * s), (c + 4, 3 * s)], "g_ice", 2)
        L(a, [(2, 0), (0, 2 * s)] if not o else [(3, 0), (0, 3 * s)], "g_ice", 0)
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        D(a, c + dx, dy, "g_ice", 0 if dy <= 0 else 2)
    R(a, 10, -2, 11, 2, "g_silver")
    return 12


# a cartoon glove after the old rubber-hose hands: ink outline, fat round fingers, a rolled cuff. W light, w base, s shade, # ink
GLOVE_FIST = (-6, """
..WWWWWWW..
.WWWWWWWWW.
WWWWWWWWWWW
WWWWW#WWWWW
####WW#WWWW
WWWWWWW#WWw
WWWWWWW#www
####WWW#www
wwwwwww#www
wwwwww#wwws
.wwww#wwwss
..wwwwwsss.
....ssss...""")
GLOVE_GRAB = (-9, """
....WWWWW..
..WWWWWWWW.
.WWWWWWWWWW
WWWWW###WWW
WWWW#WWW#WW
WWW#WWWWWWW
.W.WWWWWWWw
...WWW..Www
...WW...www
........www
........www
...ww..wwww
..Wwwwwwwws
..wwwwwwwss
...wwwwwss.
....wwss...""")


def o_glove(a, o):
    """A fist on the way out, a grabbing hand when it gets there. (Never one finger by itself: the first one gave the middle finger.)"""
    top, rows = GLOVE_GRAB if o else GLOVE_FIST
    for y, row in enumerate(rows.strip("\n").split("\n")):
        for x, c in enumerate(row):
            if c != ".":
                D(a, x, top + y, "g_glove", "Wws#".index(c))
    R(a, 11, -3, 11, 3, "g_glove", 3)
    R(a, 12, -5, 13, 5, "g_glove")                                      # the rolled cuff
    R(a, 14, -4, 14, 4, "g_candy")
    return 15


HOOKS = [("shard", "Shard (hers now)", o_shard), ("talon", "Talon", o_talon), ("fang", "Fang", o_fang), ("claw", "Her claw", o_claw),
         ("skull", "Dragon skull", o_skull), ("bloom", "Bloom", o_bloom), ("anchor", "Anchor", o_anchor), ("flake", "Snowflake", o_flake),
         ("glove", "Cartoon glove", o_glove)]


def get(table, id):
    return next(f for i, _, f in table if i == id)


def draw(table, id, *args):
    a = part()
    n = get(table, id)(a, *args)
    return a.render(), n


def crop(px, pad=0):
    ys, xs = np.nonzero(px[..., 3])
    return px[max(0, ys.min() - pad):ys.max() + 1 + pad, max(0, xs.min() - pad):xs.max() + 1 + pad]


# ---- her, put together like the game does it (BowRig.cs) --------------------------------------------------------------------------

def stamp(dst, src, pivot, at, angle=0.0):
    """Lays a picture with its pivot at a point, turned about it (nearest pixel), see-through pixels blended."""
    h, w = src.shape[:2]
    c, s = math.cos(angle), math.sin(angle)
    r = math.hypot(max(pivot[0], w - pivot[0]), max(pivot[1], h - pivot[1])) + 1
    for y in range(max(0, int(at[1] - r)), min(dst.shape[0], int(at[1] + r) + 1)):
        for x in range(max(0, int(at[0] - r)), min(dst.shape[1], int(at[0] + r) + 1)):
            dx, dy = x + 0.5 - at[0], y + 0.5 - at[1]
            sx, sy = int(math.floor(dx * c + dy * s + pivot[0])), int(math.floor(-dx * s + dy * c + pivot[1]))
            if 0 <= sx < w and 0 <= sy < h and src[sy, sx, 3]:
                blend(dst, y, x, src[sy, sx])


def load(name):
    return np.asarray(Image.open(os.path.join(SPRITES, name)).convert("RGBA")).astype(float)


class Her:
    PAD_L, PAD_T = 70, 34

    def __init__(self):
        self.rig = json.load(open(os.path.join(SPRITES, "animations.json"), encoding="utf-8"))["bow_rig"]
        self.pics = {k: load(f"bowpart_{k}_00.png") for k in ("uppernear", "forenear", "upperfar", "forefar")}
        self.body = load("shootbody_side_00.png")
        self.arrow = load("bowarrow_plain_00.png")

    def start(self, aim):
        g = self.rig
        self.cv = np.zeros((self.body.shape[0] + self.PAD_T, self.body.shape[1] + self.PAD_L, 4))
        off = np.array([self.PAD_L, self.PAD_T], dtype=float)
        self.ns, self.fs = np.array(g["near_shoulder"]) + off, np.array(g["far_shoulder"]) + off
        self.aim = aim
        self.u = np.array([-math.cos(aim), -math.sin(aim)])
        self.grip = self.ns + self.u * (g["upper"] + g["fore"] + g["hand"])

    def far_arm(self, back):
        g = self.rig
        t = self.grip - self.u * back
        d0 = t - self.fs
        d = min(max(np.hypot(*d0), 3), g["upper"] + g["fore"] - 0.3)
        v = d0 / max(np.hypot(*d0), 0.001)
        a = (d * d + g["upper"] ** 2 - g["fore"] ** 2) / (2 * d)
        h = math.sqrt(max(g["upper"] ** 2 - a * a, 0))
        cs = [self.fs + v * a + np.array([-v[1], v[0]]) * h, self.fs + v * a - np.array([-v[1], v[0]]) * h]
        e = max(cs, key=lambda c: c[0] - c[1] * 0.3)
        w = self.fs + v * d
        stamp(self.cv, self.pics["upperfar"], g["pivots"]["upperfar"], self.fs, math.atan2(-(e[0] - self.fs[0]), e[1] - self.fs[1]))
        stamp(self.cv, self.pics["forefar"], g["pivots"]["forefar"], e, math.atan2(-(w[0] - e[0]), w[1] - e[1]))

    def near_arm(self):
        g = self.rig
        a = math.pi / 2 + self.aim
        stamp(self.cv, self.pics["uppernear"], g["pivots"]["uppernear"], self.ns, a)
        stamp(self.cv, self.pics["forenear"], g["pivots"]["forenear"], self.ns + self.u * g["upper"], a)

    def with_body(self):
        off = (self.PAD_L, self.PAD_T)
        stamp(self.cv, self.body, (0, 0), off)

    def shoot(self, bow_id, string_id, pull=1.0, aim=0.0, frame=0, whole=False):
        self.start(aim)
        px, piv, up, lo = bow(bow_id, frame % BF, round(pull * 6) / 6)
        pull = max(pull * self.rig["draw_len"], 0.01 + (up[0] if pull < 0.3 else 0))
        self.far_arm(pull)
        v = np.array([self.u[1], -self.u[0]])
        v = v if v[1] < 0 else -v
        ends = [self.grip - self.u * e[0] + v * e[1] for e in (up, lo)]
        nock = self.grip - self.u * pull
        strip = STRIPS[string_id](frame % FR)
        lay(self.cv, [tuple(ends[0]), tuple(nock)], strip)    # the upper half passes behind her head, so a thick one never covers her eye
        self.with_body()
        lay(self.cv, [tuple(nock), tuple(ends[1])], strip)
        stamp(self.cv, px, piv, self.grip, aim)
        stamp(self.cv, self.arrow, self.rig["arrows"]["plain"]["nock"], nock, math.atan2(self.u[1], self.u[0]))
        self.near_arm()
        return self.cv if whole else crop(self.cv, 2)

    def claw(self, handle, barrel, hook, cord, aim=0.0, out=0, frame=0):
        """The claw line in her hands; out > 0 = the hook has flown that far and bitten."""
        self.start(aim)
        self.far_arm(2)
        self.with_body()
        device(self.cv, self.grip, aim, handle, barrel, hook, cord, out, frame)
        self.near_arm()
        return crop(self.cv, 2)


def device(cv, grip, aim, handle, barrel, hook, cord, out=0, frame=0):
    u = np.array([-math.cos(aim), -math.sin(aim)])
    hp, back = draw(HANDLES, handle)
    bp, n = draw(BARRELS, barrel, *((cord,) if barrel == "spool" else ()))
    op, m = draw(HOOKS, hook, out > 0)
    rear = np.asarray(grip, dtype=float) + u * (back + 0.5)               # where handle and barrel meet
    front = rear + u * n
    stamp(cv, hp, (X0, CY + 0.5), rear, aim)
    if out:
        lay(cv, [tuple(front + u * (out + 1)), tuple(front - u)], STRIPS[cord](frame))
    stamp(cv, bp, (X0, CY + 0.5), front, aim)
    stamp(cv, op, (X0 + m, CY + 0.5), front + u * (out - 0 if out else -1), aim)


# ---- the sheets -------------------------------------------------------------------------------------------------------------------

DARK, LIGHT, PAGE = "3b4354", "f2f2f2", "2a303d"


def tile(px, k, bg=DARK, size=None):
    h, w = px.shape[:2]
    W, H = size or (w, h)
    t = np.zeros((H, W, 4))
    t[...] = (*rgb(bg), 255)
    y, x = (H - h) // 2, (W - w) // 2
    a = px[..., 3:4] / 255.0
    t[y:y + h, x:x + w, :3] = t[y:y + h, x:x + w, :3] * (1 - a) + px[..., :3] * a
    return big(t.astype(np.uint8), k)


def page(rows, path=None, gap=20, label=18):
    """rows: lists of (words, tile)."""
    W = max(sum(t.shape[1] + gap for _, t in r) for r in rows) + gap
    H = sum(max(t.shape[0] for _, t in r) + label + gap for r in rows) + gap
    im = Image.new("RGB", (W, H), rgb(PAGE))
    d = ImageDraw.Draw(im)
    y = gap
    for r in rows:
        x = gap
        for words, t in r:
            d.text((x, y), words, fill=(236, 226, 207))
            im.paste(Image.fromarray(t, "RGBA").convert("RGB"), (x, y + label))
            x += t.shape[1] + gap
        y += max(t.shape[0] for _, t in r) + label + gap
    if path:
        im.save(path)
    return im


def strung(id, string="linen", pull=0, frame=0):
    return strung_frames(id, string, pull)[frame]


@functools.lru_cache(maxsize=None)
def strung_frames(id, string, pull):
    """A bow with its string, every frame. Cut to the room all frames take together, so the bow stays put while the string moves."""
    px, piv, up, lo = bow(id)
    at = (piv[0] + 2, piv[1] + 4)
    a, b = (at[0] + up[0], at[1] - up[1]), (at[0] + lo[0], at[1] - lo[1])
    shots = []
    for f in range(FR):
        cv = np.zeros((px.shape[0] + 8, px.shape[1] + 24, 4))
        stamp(cv, px, piv, at)
        lay(cv, [a, (at[0] + pull, at[1]), b] if pull else [a, b], STRIPS[string](f))
        shots.append(cv)
    ys, xs = np.nonzero(np.max([c[..., 3] for c in shots], axis=0))
    return [c[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for c in shots]


def rows_of(cells, n):
    return [cells[i:i + n] for i in range(0, len(cells), n)]


def sheet_bows(out):
    her = Her()
    shots = [(f"{i + 1}  {name}", tile(strung(id), 4, size=(48, 126))) for i, (id, name, _) in enumerate(BOWS)]
    held = [(f"{i + 1}", tile(her.shoot(id, "linen"), 2, size=(96, 150))) for i, (id, _, _) in enumerate(BOWS)]
    page([shots[:6], held[:6], shots[6:], held[6:]], os.path.join(out, "bows.png"))


def sheet_strings(out):
    def strings_page(frame):
        cells = []
        for i, (id, name, f) in enumerate(STRINGS):
            cells.append((f"{'ABCDEFGHIJKL'[i]}  {name}", np.concatenate([tile(strung("horn", id, 14, frame), 4, size=(40, 70)),
                                                                            tile(strung("horn", id, 14, frame), 4, LIGHT, size=(40, 70))], axis=1)))
        return page(rows_of(cells, 4))
    strings_page(1).save(os.path.join(out, "strings.png"))
    frames = [strings_page(f).quantize(255) for f in range(FR)]
    frames[0].save(os.path.join(out, "strings.gif"), save_all=True, append_images=frames[1:], duration=110, loop=0)


def sheet_claw(out):
    def run(f, n, frame):
        cv = np.zeros((15, n, 4))
        lay(cv, [(0, 7.5), (n, 7.5)], f(frame))
        return cv

    n = lambda t, pre: [f"{pre}{i + 1}  {name}" for i, (_, name, _) in enumerate(t)]
    rows = []
    rows.append([(w, tile(draw(HANDLES, id)[0][3:28, 1:26], 6)) for w, (id, _, _) in zip(n(HANDLES, "handle "), HANDLES)])
    rows.append([(w, tile(draw(BARRELS, id)[0][3:28, 1:28], 6)) for w, (id, _, _) in zip(n(BARRELS, "barrel "), BARRELS)])
    rows.append([(w, np.concatenate([tile(draw(HOOKS, id, o)[0][3:28, 1:22], 5) for o in (False, True)], axis=1)) for w, (id, _, _) in zip(n(HOOKS, "hook "), HOOKS)][:5])
    rows.append([(w, np.concatenate([tile(draw(HOOKS, id, o)[0][3:28, 1:22], 5) for o in (False, True)], axis=1)) for w, (id, _, _) in zip(n(HOOKS, "hook "), HOOKS)][5:])
    rows += rows_of([(f"cord {i + 1}  {name}", np.concatenate([tile(run(f, 56, 1), 4), tile(run(f, 20, 1), 4, LIGHT)], axis=1)) for i, (_, name, f) in enumerate(CORDS)], 5)
    page(rows, os.path.join(out, "claw.png"))


def sheet_mixes(out):
    her = Her()
    mixes = [[(w, tile(her.shoot(b, s, 1, aim, 1), 4, size=(112, 128))) for w, b, s, aim in (
        ("living branch + winding vine", "branch", "vine", 0.0), ("dragon wing + flame", "wing", "fire", 0.35),
        ("crescent moon + starlight", "moon", "star", 0.0), ("little heart + rainbow", "heart", "rainbow", 0.2))]]
    combos = (("twigs, hollow log, bloom, vine", "vine", "log", "bloom", "vine"), ("bones, ribs, dragon skull, spine", "bone", "ribs", "skull", "spine"),
              ("iron bar, cannon, anchor, chain", "iron", "cannon", "anchor", "chain"), ("candy curl, spool, glove, candy", "candy", "spool", "glove", "candy"),
              ("hilt, star glass, snowflake, starlight", "guard", "glass", "flake", "star"), ("horn, scales, her claw, flame", "horn", "scale", "claw", "fire"))
    ready = [(w, tile(her.claw(*c), 3, size=(112, 112))) for w, *c in combos]
    fired = []
    for w, *c in combos:
        cv = np.zeros((31, 116, 4))
        device(cv, (104, 15.5), 0.0, *c, out=46, frame=1)
        fired.append((w + ": fired", tile(cv, 4)))
    page(mixes + rows_of(ready, 3) + rows_of(fired, 2), os.path.join(out, "mixes.png"))


def sheet_redo(out):
    """The bows redrawn last, close up."""
    her = Her()
    rows = [("yumi + twist", "tall", "helix", 0.0), ("crescent moon + starlight", "moon", "star", 0.0), ("dragon wing + flame", "wing", "fire", 0.0), ("dragon wing, aiming up", "wing", "fire", 0.4)]
    page([[(w, tile(strung(b), 6, size=(52, 126))) for w, b, _, _ in rows[:3]], [(w, tile(her.shoot(b, s, 1, a, 1), 3, size=(116, 150))) for w, b, s, a in rows],
          [(w, tile(her.shoot(b, s, 1, a, 1), 2, LIGHT, size=(116, 150))) for w, b, s, a in rows]], os.path.join(out, "bows_redo.png"))


PAIRS = (("moon", "star"), ("wing", "fire"), ("branch", "vine"), ("clock", "braid"), ("crystal", "frost"), ("bone", "bolt"))


def draw_at(f):
    """How far she has drawn at each frame of the moving sheet: at rest, a slow draw, held, let go."""
    return 0.0 if f < 5 or f > 20 else min(1.0, (f - 4) / 6)


def moving(pair):
    """Every frame of one bow alone and in her hands, each cut to the room all its frames take."""
    id, string = pair
    her = Her()
    alone = [bow(id, f, round(draw_at(f) * 6) / 6)[0].astype(float) for f in range(BF)]
    held = [her.shoot(id, string, draw_at(f), 0.0, f, True).copy() for f in range(BF)]
    out = []
    for shots in (alone, held):
        ys, xs = np.nonzero(np.max([c[..., 3] for c in shots], axis=0))
        out.append([c[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for c in shots])
    return out


def sheet_moving(out):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:
        done = list(pool.map(moving, PAIRS))
    names = {i: n for i, n, _ in BOWS}
    size = lambda k: tuple(max(d[k][0].shape[a] for d in done) + 6 for a in (1, 0))
    tiles = lambda k, zoom, f: [(names[p[0]], tile(d[k][f], zoom, size=size(k))) for p, d in zip(PAIRS, done)]
    frames = [page([tiles(0, 3, f), tiles(1, 2, f)]) for f in range(BF)]
    first = Image.new("RGB", (frames[0].width, frames[0].height * 3))               # one palette for all frames, or colours would flicker
    for k, f in enumerate((0, 9, 17)):
        first.paste(frames[f], (0, k * frames[0].height))
    pal = first.quantize(255)
    frames = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(os.path.join(out, "bows_moving.gif"), save_all=True, append_images=frames[1:], duration=110, loop=0)
    page([tiles(0, 3, f) for f in (0, 8, 14, 18)], os.path.join(out, "bows_moving_frames.png"))


SHEETS = {"moving": sheet_moving, "redo": sheet_redo, "bows": sheet_bows, "strings": sheet_strings, "claw": sheet_claw, "mixes": sheet_mixes}


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for name in sys.argv[2:] or SHEETS:
        SHEETS[name](sys.argv[1])
        print("wrote the", name, "sheet to", sys.argv[1])
