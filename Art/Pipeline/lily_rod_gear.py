"""Looks for Lily's fishing rod, as parts that mix: a rod, a line and a bobber. Review sheets.
  a rod     its grip (her fist) and its tip (where the line leaves it); any length up to about 58 px
  a line    a STRIP as for bowstrings (lily_gear.py): a small picture that repeats along its length
  a bobber  where the line is tied and the row the water comes to; three looks: in the air (whole), sitting on the water, a bite
All point left (she faces left; the game mirrors her).
Usage: python -I lily_rod_gear.py <out_dir> [rods] [bobbers] [lines] [sets] [moving]   -> those sheets (default all); sets.png and sets.gif = her at
the pond with whole sets
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_fishing as lf_
import lily_gear as lg
import lily_hook as lh
from lily_gear import FR, Strip
from lily_hook import Art

lh.MAT.update({
    "r_bamboo": ("eef0a0", "c4c65a", "8c9038", "3e4416"), "r_cork": ("f0c890", "cc9458", "94622e", "472a10"),
    "r_duck": ("fff6a0", "ffd838", "dc9c14", "6a4404"), "r_beak": ("ffc070", "f88428", "bc5410", "5c2404"),
    "r_red": ("ff8a70", "e23c30", "a4221c", "4c0a08"), "r_frog": ("c8f07c", "74c83c", "3c8c2c", "173f16"),
    "r_night": ("6c7cc8", "3a4688", "262e60", "10142e"), "r_glow": ("ffffff", "fff2a0", "ffc84a", "8a5410"),
    "r_paper": ("ffffff", "eef2fa", "b4c0d8", "485470"), "r_tent": ("d49cf0", "9450c0", "5e2c88", "28103e"),
    "r_sucker": ("ffe0ea", "f4a8c4", "c06c94", "28103e"), "r_scale": ("ee6a4d", "d9432e", "b2332a", "6a1c1c"),
    "r_belly": ("fff0c4", "f0cc88", "c89c58", "6a1c1c"), "r_kelp": ("a8d86c", "5c9c40", "356828", "14341a"),
})

# ---- rods -----------------------------------------------------------------------------------------------------------------------

W, H, GX, GY = 92, 52, 74, 32             # the canvas and her fist in it; points below are from her fist, x < 0 = toward the tip
RF = 24                                   # frames of a moving rod
BEND = [(-54, -10.6), (-51, -10), (-32, -8), (-14, -4), (0, 0), (14, 4)]       # the curve of the rod she has now


def bend(x):
    return float(np.interp(x, [p[0] for p in BEND], [p[1] for p in BEND]))


class Rod:
    def __init__(self):
        self.a = Art(W, H)
        self.tip = (-51, -10)

    def m(self, kind, pts, width=1):
        if kind in ("rect", "ellipse"):
            return self.a.mask(kind, [GX + pts[0], GY + pts[1], GX + pts[2], GY + pts[3]])
        return self.a.mask(kind, [(GX + x, GY + y) for x, y in pts], width)

    def fill(self, kind, pts, mat, flat=None, width=1):
        self.a.fill(self.m(kind, pts, width), mat, flat)

    def dot(self, x, y, mat, tone):
        self.a.put(GX + x, GY + y, mat, tone)

    def shaft(self, x0, x1, width, mat, path=bend):
        """Column by column from x0 (tip side) to x1: width and mat are values or functions of x."""
        for x in range(x0, x1 + 1):
            w = int(round(width(x) if callable(width) else width))
            top = int(round(path(x) - (w - 1) / 2))
            for k in range(w):
                m = mat(x, k) if callable(mat) else mat
                self.dot(x, top + k, m, 1 if w == 1 else 0 if k == 0 else 2 if k == w - 1 else 1)

    def band(self, x, w, mat, path=bend):
        top = int(round(path(x) - (w - 1) / 2))
        for k in range(w):
            self.dot(x, top + k, mat, 0 if k == 0 else 2 if k == w - 1 else 1)

    def wound(self, x0, x1, mat="cord", w=4):
        for x in range(x0, x1 + 1):
            top = int(round(bend(x) - (w - 1) / 2))
            for k in range(w):
                self.dot(x, top + k, mat, 2 if (x + k) % 3 == 0 else 0 if k == 0 else 1)

    def reel(self, x, r, mat, hub):
        y = int(round(bend(x))) + r + 1
        self.fill("ellipse", (x - r, y - r, x + r, y + r), mat)
        self.dot(x, y, hub, 0), self.dot(x + 1, y, hub, 1), self.dot(x, y + 1, hub, 1), self.dot(x + 1, y + 1, hub, 2)
        return y


def taper(big, small, x0=-52, x1=8):
    return lambda x: small + (big - small) * (x - x0) / (x1 - x0)


def r_bamboo(f):
    r = Rod()
    r.shaft(-51, 11, taper(3.4, 1.4), "r_bamboo")
    for x in (-43, -34, -25, -16, -7, 9):
        r.band(x, 4 if x > -30 else 3, "r_bamboo")
        for k in (-1, 0, 1):
            r.dot(x - 1, int(round(bend(x))) + k, "r_bamboo", 3 if k < 1 or x > -30 else 2)
    r.wound(-3, 4)
    for dx, dy, l in ((-25, -1, 1), (-34, 0, -1)):                                 # two long leaves at the joints
        y = int(bend(dx))
        r.fill("poly", [(dx, y - l), (dx - 4, y - 5 * l), (dx - 10, y - 6 * l), (dx - 5, y - 3 * l)], "g_leaf")
    r.fill("line", [(-51, -10), (-51, -8)], "cord", 1)
    r.tip = (-51, -8)
    return r


def r_branch(f):
    r = Rod()
    knee = [(-50, -13), (-43, -9), (-34, -11), (-25, -5), (-16, -6), (-8, -1), (0, 0), (10, 5)]
    path = lambda x: float(np.interp(x, [k[0] for k in knee], [k[1] for k in knee]))
    r.fill("line", [(-34, -10), (-39, -16), (-44, -17)], "g_wood", 1)
    r.fill("line", [(-16, -6), (-20, -12)], "g_wood", 1)
    r.fill("line", [(-25, -5), (-30, 0)], "g_wood", 1)
    r.shaft(-50, 10, taper(4.2, 1.2), "g_wood", path)
    for x in (-22, -12, 6):
        r.dot(x, int(round(path(x))), "g_wood", 3)
    sway = 1 if f % RF in range(6, 14) else 0
    for i, (x, y, d) in enumerate(((-44, -17, -1), (-20, -13, 1), (-30, 1, -1), (-39, -16, 1))):
        s = sway if i % 2 else -sway
        r.fill("poly", [(x, y), (x + d * 2, y - 3), (x + d * 5 + s, y - 3), (x + d * 3 + s, y)], "g_leaf")
    for x, y in ((-26, -8), (-41, -12), (-10, -5)):                                # blossoms
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r.dot(x + dx, y + dy, "g_petal", 0 if dy < 0 else 1)
        r.dot(x, y, "g_gold", 1)
    r.tip = (-50, -13)
    return r


def stripes(x, k):
    return "g_candy" if (x + k) % 7 < 3 else "g_white"


def r_candy(f):
    r = Rod()
    crook = r.m("ellipse", (-55, -16, -43, -4)) & ~r.m("ellipse", (-52, -13, -46, -7)) & ~r.m("rect", (-49, -9, -40, 4))
    ys, xs = np.nonzero(crook)                                                     # the crook, striped across its bend
    for y, x in zip(ys, xs):
        dx, dy = x - (GX - 49), y - (GY - 10)
        k = int((math.atan2(dy, dx) + math.pi) * 6 / 2.2)
        r.a.put(x, y, "g_candy" if k % 3 == 0 else "g_white", 0 if dy < -4 or dx > 3 and dy < 0 else 2 if math.hypot(dx, dy) < 4.6 else 1)
    r.shaft(-44, 11, 3, stripes)
    r.fill("ellipse", (-15, 0, -5, 10), "g_white")                                 # a peppermint for a reel
    for k in range(5):
        a = 2 * math.pi * (k / 5 + f / RF)
        for q in np.linspace(1, 4.6, 9):
            t = a + q * 0.28
            r.dot(int(round(-10 + q * math.cos(t))), int(round(5 + q * math.sin(t))), "g_candy", 1)
    r.fill("poly", [(-26, -7), (-31, -11), (-31, -4)], "g_leaf"), r.fill("poly", [(-26, -7), (-21, -11), (-21, -4)], "g_leaf")
    r.dot(-26, -7, "g_leaf", 0), r.dot(-26, -6, "g_leaf", 2)
    r.tip = (-54, -7)
    return r


def r_bone(f):
    r = Rod()
    for x in range(-38, -7, 5):                                                    # fine bones, shorter toward her hand
        l = 2 + (-x) // 8
        y = int(round(bend(x)))
        r.fill("line", [(x, y - 1), (x + 2, y - 1 - l)], "bone", 0), r.fill("line", [(x, y + 1), (x + 2, y + 1 + l)], "bone", 2)
    r.shaft(-43, 5, 2, "bone")
    for x in range(-36, 0, 5):
        r.dot(x + 2, int(round(bend(x + 2))), "bone", 3)
    r.wound(-3, 3, "leather")
    r.fill("poly", [(5, 1), (12, -3), (10, 3), (13, 9)], "bone")                   # the tail behind her hand
    r.fill("poly", [(-41, -15), (-47, -15), (-55, -10), (-54, -8), (-49, -7), (-41, -4)], "bone")      # the skull at the tip
    r.fill("poly", [(-44, -6), (-51, -5), (-50, -3), (-43, -3)], "bone", 2)
    r.fill("line", [(-52, -7), (-46, -6)], "g_dark", 1)
    for x in (-51, -49, -47):
        r.dot(x, -7, "bone", 0)
    r.fill("rect", (-47, -12, -45, -10), "g_dark", 1), r.dot(-46, -11, "g_ember", 0)
    r.fill("line", [(-42, -13), (-42, -6)], "bone", 3)                             # the gill
    r.tip = (-52, -6)
    return r


def r_crystal(f):
    r = Rod()
    r.shaft(-42, 10, taper(3.0, 1.6), "g_silver")
    for x, l, d in ((-36, 6, -1), (-29, 8, 1), (-20, 7, -1)):
        y = int(round(bend(x)))
        r.fill("poly", [(x + 2, y + d), (x - 2, y + d * (l - 2)), (x - 5, y + d * l), (x - 3, y + d)], "gem", 0 if d < 0 else 2)
        r.dot(x - 2, y + d * 3, "gem", 1)
    r.fill("poly", [(-41, -8), (-44, -13), (-53, -11), (-45, -7)], "gem")
    r.wound(-3, 4, "teal")
    y = int(bend(-10))
    r.fill("poly", [(-13, y + 2), (-7, y + 2), (-5, y + 5), (-7, y + 9), (-13, y + 9), (-15, y + 5)], "gem")
    r.dot(-11, y + 4, "white", 0), r.dot(-12, y + 5, "gem", 0)
    r.fill("poly", [(9, 1), (14, 2), (13, 6), (9, 5)], "gem")
    at = 20 - f * 4.4                                                              # a glint runs up it
    for yy, xx in zip(*np.nonzero(r.a.mat != "")):
        d = abs((xx - GX) + (yy - GY) * 0.6 - at)
        if d < 2.2:
            r.a.put(xx, yy, "white" if d < 1.2 and r.a.mat[yy, xx] == "gem" else r.a.mat[yy, xx], 0)
    r.tip = (-53, -11)
    return r


def wheel(r, x, y, rad, teeth, turn, mat):
    for k in range(teeth):
        a = 2 * math.pi * k / teeth + turn
        cx, cy = x + (rad + 1.3) * math.cos(a), y + (rad + 1.3) * math.sin(a)
        r.fill("rect", (round(cx - 0.5), round(cy - 0.5), round(cx + 0.5), round(cy + 0.5)), mat, 0 if cy < y - 1 else 2 if cy > y + 1 else 1)
    r.fill("ellipse", (x - rad, y - rad, x + rad, y + rad), mat)
    if rad > 3:
        r.a.fill(r.m("ellipse", (x - rad + 2, y - rad + 2, x + rad - 2, y + rad - 2)), "g_dark", 1)
        for k in range(3):                                                         # spokes
            a = 2 * math.pi * k / 3 + turn
            r.fill("line", [(x, y), (round(x + (rad - 1) * math.cos(a)), round(y + (rad - 1) * math.sin(a)))], mat, 1)
    r.dot(x, y, mat, 0 if rad > 3 else 3)


def r_clock(f):
    r = Rod()
    for x0, x1, w in ((-51, -40, 1), (-40, -26, 2), (-26, -10, 3), (-10, 10, 4)):  # it slides out in pieces
        r.shaft(x0, x1, w, "g_brass")
    for x, w in ((-40, 4), (-26, 5), (-10, 6), (-9, 6), (10, 6)):
        r.band(x, w, "bronze")
    r.wound(-3, 4, "leather", 4)
    turn = 2 * math.pi * f / RF
    wheel(r, -13, 6, 5, 7, turn / 7 * 2, "g_brass")
    wheel(r, -24, 3, 2, 4, -turn / 4 * 2, "bronze")
    r.fill("ellipse", (-24, -14, -16, -6), "g_brass"), r.fill("ellipse", (-22, -12, -18, -8), "g_white", 0)   # a gauge
    a = math.pi * (1.2 + 0.5 * math.sin(turn))
    r.fill("line", [(-20, -10), (round(-20 + 2 * math.cos(a)), round(-10 + 2 * math.sin(a)))], "g_candy", 1)
    ring = r.m("ellipse", (-55, -12, -51, -8)) & ~r.m("ellipse", (-54, -11, -52, -9))
    r.a.fill(ring, "bronze", 1)
    r.tip = (-53, -8)
    return r


def r_dragon(f):
    r = Rod()
    for x in range(-39, 0, 6):                                                     # spines down the neck
        y = int(round(bend(x)))
        r.fill("poly", [(x - 2, y - 1), (x + 2, y - 5), (x + 2, y - 1)], "r_belly", 1)
    r.shaft(-45, 9, taper(5.0, 3.0), "r_scale")
    for x in range(-44, 9):
        w = int(round(taper(5.0, 3.0)(x)))
        r.dot(x, int(round(bend(x) - (w - 1) / 2)) + w - 1, "r_belly", 1 if x % 3 else 2)
    for x in range(-40, -5, 5):
        r.dot(x, int(round(bend(x))) - 1, "r_scale", 0), r.dot(x + 1, int(round(bend(x))), "r_scale", 2)
    r.fill("line", [(9, 3), (13, 5), (15, 9), (12, 11)], "r_scale", 1, 2)          # the tail curls behind her hand
    r.fill("poly", [(13, 9), (8, 10), (11, 14)], "r_belly", 1)
    r.wound(-3, 4, "leather", 5)
    r.fill("line", [(-43, -13), (-37, -17), (-34, -17)], "r_belly", 1, 2)          # a horn
    r.fill("poly", [(-41, -14), (-46, -15), (-54, -11), (-54, -9), (-46, -8), (-41, -6)], "r_scale")
    r.fill("poly", [(-44, -7), (-52, -5), (-51, -4), (-43, -4), (-41, -6)], "r_belly", 2)     # the jaw
    r.fill("line", [(-52, -7), (-46, -7)], "g_dark", 1)
    r.dot(-51, -8, "g_white", 0), r.dot(-48, -8, "g_white", 0)
    if f in (11, 12):
        r.dot(-47, -12, "r_scale", 3), r.dot(-46, -12, "r_scale", 3)
    else:
        r.dot(-47, -12, "r_glow", 1), r.dot(-46, -12, "g_dark", 1), r.dot(-47, -13, "r_glow", 1), r.dot(-46, -13, "r_glow", 2)
    r.dot(-53, -10, "r_scale", 3)
    r.reel(-10, 4, "g_gold", "g_dark")
    r.tip = (-52, -6)
    return r


def r_moon(f):
    r = Rod()
    r.shaft(-44, 11, taper(3.0, 1.6), "r_night")
    for x in (-33, -22, -11, -5, 6):
        r.band(x, 4 if x > -20 else 3, "g_silver")
    moon = r.m("ellipse", (-59, -22, -42, -5)) & ~r.m("ellipse", (-63, -23, -49, -9))
    r.a.fill(moon, "g_moon")
    for x, y in ((-45, -12), (-47, -8), (-44, -15)):
        r.dot(x, y, "g_moon", 2)
    for i, (x, y) in enumerate(((-54, -17), (-28, -13), (-37, -15), (-17, -10))):  # stars that keep it company
        big = (f // 3 + 2 * i) % 8 < 3
        r.dot(x, y, "white", 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if big else ():
            r.dot(x + dx, y + dy, "r_glow", 1)
    r.wound(-3, 4, "g_moon", 3)
    r.reel(-12, 3, "g_silver", "r_night")
    r.tip = (-55, -6)
    return r


def r_deep(f):
    r = Rod()
    for x in (-50, -39, -28, -17):                                                 # rings on top, larger toward the reel
        y, s = int(round(bend(x))), 2 if x < -30 else 3
        r.a.fill(r.m("ellipse", (x - s + 1, y - 2 * s, x + s - 1, y - 1)) & ~r.m("ellipse", (x - s + 2, y - 2 * s + 1, x + s - 2, y - 2)), "g_gold", 1)
    r.shaft(-52, 12, taper(4.0, 1.8), "g_lacquer")
    for x in (-50, -39, -28, -17):
        r.band(x - 1, 3, "g_gold"), r.band(x + 1, 3, "g_gold")
    r.shaft(-13, 12, 4, lambda x, k: "g_candy" if x > 5 else "g_lacquer")
    r.band(-6, 5, "g_gold"), r.band(6, 5, "g_gold"), r.band(12, 5, "g_gold")
    r.fill("rect", (-12, -6, -10, -4), "g_gold", 2)                                # a big reel on top, for big fish
    r.fill("ellipse", (-18, -18, -4, -5), "g_gold")
    r.fill("ellipse", (-16, -16, -6, -7), "g_candy")
    for y in range(-14, -7, 2):                                                    # the line wound on it
        r.fill("line", [(-14, y), (-8, y)], "g_candy", 2)
    a = 2 * math.pi * f / RF
    hx, hy = round(-11 + 4 * math.cos(a)), round(-11.5 + 3.5 * math.sin(a))
    r.fill("line", [(-11, -12), (hx, hy)], "g_silver", 1), r.fill("rect", (hx, hy, hx + 1, hy + 1), "g_white", 0)
    r.tip = (-52, -12)
    return r


def r_tentacle(f):
    r = Rod()
    def path(x):
        q = max(0.0, min(1.0, -x / 45))
        return bend(x) + 2.6 * math.sin(math.pi * q) * math.sin(2 * math.pi * (-x / 26 + f / RF))
    width = taper(6.4, 2.4, -46, 10)
    for x in range(-41, -3, 4):                                                    # suckers along the underside
        y = int(round(path(x) + width(x) / 2))
        r.fill("rect", (x, y, x + (1 if x > -30 else 0), y + 1), "r_sucker", 1)
    r.shaft(-46, 11, width, "r_tent", path)
    for x in range(-38, 8, 6):
        r.dot(x, int(round(path(x))) - 1, "r_tent", 0), r.dot(x + 2, int(round(path(x))), "r_tent", 2)
    curl = [(-46, -10), (-50, -12), (-54, -11), (-56, -8), (-54, -5), (-51, -5), (-50, -7)]
    r.fill("line", curl, "r_tent", 1, 2)
    for x, y in curl[1:4]:
        r.dot(x, y - 1, "r_tent", 0)
    r.dot(-52, -7, "r_sucker", 0)
    r.wound(-4, 4, "g_gold", 6)
    r.fill("poly", [(11, 1), (15, 2), (17, 6), (13, 8), (10, 6)], "g_gold")
    r.dot(13, 4, "gem", 0), r.dot(14, 5, "gem", 1)
    r.tip = (-54, -5)
    return r


def r_quill(f):
    r = Rod()
    top = [(-10, -4), (-15, -11), (-20, -11), (-22, -14), (-31, -17), (-34, -15), (-36, -18), (-45, -17), (-53, -11)]
    low = [(-53, -11), (-46, -5), (-40, -4), (-37, -6), (-31, -1), (-22, 1), (-19, -2), (-14, 1), (-10, -3)]
    r.fill("poly", top + low, "g_white")
    for x in range(-48, -12, 5):                                                   # barbs, slanting to the tip
        y = int(round(bend(x)))
        r.fill("line", [(x, y), (x - 4, y - 5)], "g_white", 2), r.fill("line", [(x, y), (x - 4, y + 3)], "g_white", 2)
    outside = ~(r.m("poly", top + low) | r.m("rect", (-9, -9, 30, 20)))
    r.a.mat[outside] = ""
    gold = r.m("poly", [(-53, -11), (-46, -17), (-45, -14), (-42, -13), (-45, -11), (-41, -8), (-46, -8), (-45, -4)]) & (r.a.mat != "")
    r.a.fill(gold, "g_gold")
    r.shaft(-52, 8, taper(2.6, 1.0), "bone")
    r.wound(-4, 4, "g_gold", 3)
    r.fill("poly", [(8, 0), (12, 1), (18, 6), (11, 5), (8, 4)], "g_gold")          # the nib
    r.dot(12, 3, "g_dark", 1), r.dot(14, 4, "g_dark", 1)
    r.tip = (-53, -11)
    return r


RODS = [
    ("nail", "Stick and nail (hers now)", None), ("bamboo", "Bamboo", r_bamboo), ("branch", "Living branch", r_branch),
    ("candy", "Candy cane", r_candy), ("bone", "Fish bone", r_bone), ("quill", "Great quill", r_quill),
    ("crystal", "Crystal", r_crystal), ("clock", "Clockwork", r_clock), ("deep", "Deep sea", r_deep),
    ("dragon", "Little dragon", r_dragon), ("moon", "Moon", r_moon), ("tentacle", "Tentacle", r_tentacle),
]
MOVING = ("branch", "candy", "crystal", "clock", "deep", "dragon", "moon", "tentacle")


def rod(id, frame=0):
    """(picture, grip, tip)."""
    make = next(m for i, _, m in RODS if i == id)
    if make is None:
        return lf_.cut(lf_.rod, 60, 16), lf_.ROD_GRIP, lf_.ROD_TIP
    r = make(frame if id in MOVING else 0)
    return r.a.render(), (GX + 0.5, GY + 0.5), (GX + r.tip[0] + 0.5, GY + r.tip[1] + 0.5)


# ---- bobbers -------------------------------------------------------------------------------------------------------------------

BW, BH, BX, WATER = 19, 22, 9, 14          # the canvas, its middle column, and the row the water comes to
BITE = 4                                   # how far a bite pulls it down


class Bob(Rod):
    """Points are from the middle of the bobber at the water: y < 0 is above it."""
    def __init__(self):
        self.a = Art(BW, BH)
        self.tie = -8
        self.halo = None

    def m(self, kind, pts, width=1):
        if kind in ("rect", "ellipse"):
            return self.a.mask(kind, [BX + pts[0], WATER + pts[1], BX + pts[2], WATER + pts[3]])
        return self.a.mask(kind, [(BX + x, WATER + y) for x, y in pts], width)

    def dot(self, x, y, mat, tone):
        self.a.put(BX + x, WATER + y, mat, tone)


def b_classic(f, bite):
    b = Bob()
    b.fill("line", [(0, -9), (0, -6)], "g_wood", 1)
    b.fill("ellipse", (-3, -6, 3, 2), "g_white")
    b.a.fill(b.m("ellipse", (-3, -6, 3, 2)) & b.m("rect", (-9, -9, 9, -3)), "r_red")
    b.dot(-1, -5, "white", 0)
    b.tie = -9
    return b


def b_cork(f, bite):
    b = Bob()
    b.fill("poly", [(2, -5), (2, -9), (5, -13), (7, -13), (7, -10), (4, -6)], "g_steel")     # a grey feather stuck in it
    b.fill("line", [(2, -5), (6, -12)], "g_white", 0), b.dot(6, -8, "", 0)
    b.fill("poly", [(-4, -5), (3, -5), (2, 3), (-3, 3)], "r_cork")
    for x, y in ((-2, -2), (1, -3), (0, 0)):
        b.dot(x, y, "r_cork", 3)
    b.fill("rect", (-4, -4, 3, -4), "g_candy", 1)
    b.tie = -6
    return b


def b_duck(f, bite):
    b = Bob()
    b.fill("poly", [(-4, -3), (5, -3), (7, -6), (7, -1), (4, 3), (-3, 3), (-6, 0)], "r_duck")
    b.fill("ellipse", (-6, -10, 0, -3), "r_duck")
    b.fill("poly", [(-6, -7), (-9, -6), (-9, -5), (-5, -5)], "r_beak", 1)
    if bite:
        b.fill("poly", [(-6, -5), (-9, -3), (-5, -3)], "r_beak", 2)                # it quacks
    b.dot(-4, -8, "g_dark", 1), b.dot(-4, -7, "g_dark", 1)
    if bite:
        b.dot(-3, -8, "white", 0), b.dot(-3, -7, "white", 0)
    b.fill("line", [(1, -1), (4, -1)], "r_duck", 2), b.dot(4, -2, "r_duck", 2)
    b.tie = -11
    return b


def b_mushroom(f, bite):
    b = Bob()
    b.fill("rect", (-2, -4, 2, 3), "r_belly", None)
    b.fill("poly", [(-7, -4), (-5, -8), (-2, -10), (2, -10), (5, -8), (7, -4)], "r_red")
    for x, y in ((-4, -7), (-3, -7), (1, -9), (4, -6), (4, -5), (0, -5), (-1, -5)):
        b.dot(x, y, "white", 0)
    b.dot(-1, -2, "g_dark", 1), b.dot(1, -2, "g_dark", 1)
    if bite:
        b.dot(-1, -3, "g_dark", 1), b.dot(1, -3, "g_dark", 1), b.dot(0, -1, "g_dark", 1)
    b.tie = -11
    return b


def b_boat(f, bite):
    b = Bob()
    b.fill("poly", [(0, -11), (-5, -4), (5, -4)], "r_paper", 0)
    b.fill("poly", [(1, -10), (1, -4), (5, -4)], "r_paper", 2)
    b.fill("poly", [(-8, -6), (-4, -3), (4, -3), (8, -6), (5, 1), (-5, 1)], "r_paper")
    b.fill("line", [(-6, -2), (6, -2)], "r_night", 0)
    b.tie = -12
    return b


def b_lily(f, bite):
    b = Bob()
    b.fill("ellipse", (-8, -2, 8, 1), "g_leaf")
    b.fill("poly", [(4, 0), (9, -1), (9, 2)], "", 0)
    if bite:                                                                       # it shuts
        b.fill("poly", [(-3, -2), (-3, -6), (0, -11), (3, -6), (3, -2)], "g_petal")
        b.fill("line", [(0, -9), (0, -3)], "g_petal", 2)
    else:
        for pts, t in (([(-1, -2), (-7, -7), (-6, -3)], 2), ([(1, -2), (7, -7), (6, -3)], 2), ([(-2, -2), (-5, -9), (-1, -5)], 1), ([(2, -2), (5, -9), (1, -5)], 1),
                       ([(-2, -2), (0, -10), (2, -2)], 0)):
            b.fill("poly", pts, "g_petal", t)
        b.fill("rect", (-1, -4, 1, -3), "g_gold", 0)
    b.tie = -11
    return b


def b_frog(f, bite):
    b = Bob()
    b.fill("ellipse", (-7, -6, 7, 3), "r_frog")
    b.fill("ellipse", (-6, -9, -2, -5), "r_frog"), b.fill("ellipse", (2, -9, 6, -5), "r_frog")
    shut = not bite and f in (9, 10)
    for x in (-4, 4):
        if shut:
            b.fill("line", [(x - 1, -7), (x + 1, -7)], "r_frog", 3)
        else:
            b.fill("rect", (x - 1, -8, x + 1, -6), "g_white", 0)
            b.fill("rect", (x, -8, x, -7) if not bite else (x, -7, x, -7), "g_dark", 1)
    if bite:
        b.fill("ellipse", (-2, -4, 2, 0), "g_dark", 1), b.dot(0, -1, "g_pink", 1)
    else:
        b.fill("line", [(-4, -3), (-2, -2), (2, -2), (4, -3)], "r_frog", 3)
    b.tie = -7
    return b


def b_skull(f, bite):
    b = Bob()
    b.fill("ellipse", (-5, -10, 5, -1), "bone")
    d = 2 if bite else 0
    b.fill("rect", (-3, -2 + d, 3, 1 + d), "bone", 1)
    if bite:
        b.fill("rect", (-2, -2, 2, -1), "g_dark", 1)
    for x in (-3, 2):
        b.fill("rect", (x, -6, x + 1, -4), "g_dark", 1)
        if bite or f % 12 < 8:
            b.dot(x + (0 if bite else 1), -5, "g_ember", 0)
    b.dot(0, -3, "bone", 3)
    for x in (-2, 0, 2):
        b.dot(x, 0 + d, "bone", 3)
    b.tie = -11
    return b


def b_bomb(f, bite):
    b = Bob()
    b.fill("line", [(1, -8), (2, -11), (4, -12)], "cord", 1)
    b.fill("rect", (-1, -9, 2, -8), "g_steel", 1)
    hot = bite and f % 4 < 2
    b.fill("ellipse", (-6, -8, 6, 3), "r_red" if hot else "g_iron")
    b.dot(-3, -6, "white", 0), b.dot(-2, -6, "white", 0), b.dot(-3, -5, "white", 0)
    if bite or f % 6 < 4:
        b.dot(5, -13, "r_glow", 0), b.dot(6, -12, "r_glow", 1), b.dot(4, -13, "g_ember", 1), b.dot(5, -11, "g_ember", 1)
    b.tie = -9
    return b


def b_lantern(f, bite):
    b = Bob()
    b.fill("line", [(-2, -9), (0, -11), (2, -9)], "bronze", 1)
    b.fill("poly", [(-4, -7), (-2, -9), (2, -9), (4, -7)], "bronze")
    b.fill("rect", (-3, -6, 3, 0), "r_glow", 1)
    t = f % 8 < 4
    b.fill("poly", [(-1, -1), (-1, -3), (0 if t else 1, -5), (1, -3), (1, -1)], "g_ember", 0 if not bite else 1)
    b.dot(0, -2, "white", 0)
    for x in (-4, 4):
        b.fill("line", [(x, -6), (x, 0)], "bronze", 1 if x < 0 else 2)
    b.fill("rect", (-5, 1, 5, 2), "bronze", None)
    b.halo = ("ffc84a", 4 if t or bite else 3, 0.5 if bite else 0.34)
    b.tie = -12
    return b


def b_star(f, bite):
    b = Bob()
    pts = [(math.sin(math.pi * k / 5) * (8 if k % 2 == 0 else 3.6), -4 - math.cos(math.pi * k / 5) * (8 if k % 2 == 0 else 3.6)) for k in range(10)]
    b.fill("poly", [(round(x), round(y)) for x, y in pts], "r_duck")
    b.fill("line", [(0, -10), (-1, -6), (-5, -6)], "white", 0)
    for x in (-2, 2):
        b.dot(x, -4, "g_dark", 1)
        b.dot(x, -5, "g_dark", 1)
    b.dot(0, -2, "g_dark", 1) if bite else [b.dot(x, -2, "r_duck", 3) for x in (-1, 0, 1)]
    b.halo = ("fff2a0", 3 if f % 12 < 6 or bite else 2, 0.36)
    b.tie = -12
    return b


def b_heart(f, bite):
    b = Bob()
    s = 1 if bite or f % 12 in (0, 1, 4, 5) else 0                                 # it beats, and jumps at a bite
    b.a.fill(b.m("ellipse", (-6 - s, -10 - s, 0, -3)) | b.m("ellipse", (0, -10 - s, 6 + s, -3)) | b.m("poly", [(-6 - s, -5), (6 + s, -5), (0, 3)]), "g_pink")
    b.fill("line", [(-4, -8 - s), (-3, -8 - s)], "white", 0), b.dot(-4, -7 - s, "white", 0)
    b.tie = -8 - s
    return b


BOBBERS = [
    ("classic", "Red and white (hers now)", b_classic), ("cork", "Cork and feather", b_cork), ("duck", "Rubber duck", b_duck),
    ("mushroom", "Mushroom", b_mushroom), ("boat", "Paper boat", b_boat), ("lily", "Water lily", b_lily),
    ("frog", "Frog", b_frog), ("heart", "Heart", b_heart), ("skull", "Skull", b_skull),
    ("bomb", "Bomb", b_bomb), ("lantern", "Lantern", b_lantern), ("star", "Little star", b_star),
]


def bobber(id, look="sit", frame=0):
    """(picture, where the line is tied, the point on the water's surface). look: air, sit, bite."""
    b = next(m for i, _, m in BOBBERS if i == id)(frame, look == "bite")
    px = b.a.render()
    if b.halo:
        px = lg.halo(px, *b.halo)
    down = BITE if look == "bite" else 0
    if down:
        px = np.concatenate([np.zeros_like(px[:down]), px[:-down]])
    if look != "air":
        px[WATER + 1:] = 0
    return px, (BX + 0.5, WATER + b.tie + down + 0.5), (BX + 0.5, WATER + 0.5)


# ---- lines ---------------------------------------------------------------------------------------------------------------------

def s_twine(f):
    s = Strip(4, 0)
    for x in range(4):
        s.put(x, 0, "f2e2b4")
    return s


def s_pearls(f):
    s = Strip(7, 1)
    for x in range(7):
        s.put(x, 0, "b9a98c")
    for x, up, mid, low in ((1, "ffffff", "ffffff", "d8c8d8"), (2, "fff4f4", "f0e0ea", "b4a0b8")):
        s.put(x, -1, up), s.put(x, 0, mid), s.put(x, 1, low)
    s.put(0, 0, "fff4f4"), s.put(3, 0, "b4a0b8")
    return s


def s_lights(f):
    s = Strip(28, 3)
    for x in range(28):
        s.put(x, 0, "5fa868")
    for i, (c, l) in enumerate((("ff5a4a", "ffd0c0"), ("ffd23c", "fff6c0"), ("4ab8ff", "d0f0ff"), ("6ade5a", "dcffd0"))):
        x, d, lit = i * 7 + 2, 1 if i % 2 == 0 else -1, (f + 2 * i) % FR < 4
        s.put(x, d, "3c7a48"), s.put(x + 1, d, "3c7a48")
        for k in (2, 3):
            s.put(x, d * k, l if lit and k == 2 else c), s.put(x + 1, d * k, c)
        if lit:
            for dx, k in ((-1, 2), (2, 2), (-1, 3), (2, 3)):
                s.put(x + dx, d * k, c, 0.4)
    return s


def s_kelp(f):
    s = Strip(20, 4)
    for x in range(20):
        s.put(x, 0, "5c9c40"), s.put(x, 1, "356828")
    for i, (x, d) in enumerate(((1, -1), (11, 1))):
        sway = 1 if (f + 3 * i) % FR < 3 else 0
        for k, (a, b) in enumerate(((0, 4), (1, 6), (3 + sway, 7 + sway), (5 + sway, 7 + sway)), 1):
            for q in range(a, b):
                s.put(x + q, d * k + (1 if d > 0 and k < 4 else 0), "a8d86c" if q == a else "5c9c40" if q < b - 1 else "356828")
    for dx, dy, c in ((0, -1, "d8c050"), (1, -1, "a08828"), (0, -2, "f4e890"), (1, -2, "d8c050")):       # an air bladder
        s.put(17 + dx, dy, c)
    return s


LINES = [
    ("twine", "Twine (hers now)", s_twine), ("candy", "Candy", lg.s_candy), ("chain", "Iron chain", lg.s_chain),
    ("silk", "Spider silk, dew", lg.s_silk), ("pearls", "Pearls", s_pearls), ("kelp", "Kelp", s_kelp),
    ("lights", "Fairy lights", s_lights), ("rainbow", "Rainbow", lg.s_rainbow), ("spine", "Bone spine", lg.s_spine),
    ("fire", "Flame", lg.s_fire), ("bolt", "Lightning", lg.s_bolt), ("star", "Starlight", lg.s_star),
]


def strip(id, f=0):
    return next(m for i, _, m in LINES if i == id)(f % FR)


# ---- her at the pond -----------------------------------------------------------------------------------------------------------

SETS = [  # name, rod, line, bobber, water
    ("hers now", "nail", "twine", "classic", "lake"), ("sweets", "candy", "candy", "heart", "lake"), ("garden", "branch", "kelp", "frog", "river"),
    ("old bones", "bone", "spine", "skull", "swamp"), ("deep", "tentacle", "pearls", "lantern", "deepwater"), ("night sky", "moon", "star", "star", "ocean"),
    ("workshop", "clock", "chain", "bomb", "lake"), ("dragon", "dragon", "fire", "lantern", "lava"), ("ice", "crystal", "silk", "boat", "ice"),
    ("bath time", "bamboo", "rainbow", "duck", "lake"), ("writer", "quill", "lights", "lily", "oasis"), ("big game", "deep", "bolt", "cork", "ocean"),
]


def scene(set_, f=0, look="sit", caught=None):
    import lily_ponds
    _, r, l, b, water = set_
    return lf_.scene(f // 4 % 3, look == "bite", caught, lily_ponds.draw(water, f // 4 % 3), gear=(rod(r, f % RF), strip(l, f), bobber(b, look, f % 24)))


def sheet_rods(out):
    cells = [(name, lg.tile(lg.crop(rod(i, 4)[0], 1), 5)) for i, name, _ in RODS]
    lg.page(lg.rows_of(cells, 3), os.path.join(out, "rods.png"))


def sheet_bobbers(out):
    cells = [(name, lg.tile(np.concatenate([bobber(i, look, 0)[0] for look in ("air", "sit", "bite")], axis=1), 6)) for i, name, _ in BOBBERS]
    lg.page(lg.rows_of(cells, 4), os.path.join(out, "bobbers.png"))


def sheet_lines(out):
    cells = []
    for i, name, _ in LINES:
        px = np.zeros((26, 60, 4), dtype=float)
        lg.lay(px, [(3, 21), (57, 5)], strip(i, 1))
        cells.append((name, lg.tile(np.clip(px, 0, 255).astype(np.uint8), 5)))
    lg.page(lg.rows_of(cells, 4), os.path.join(out, "lines.png"))


def sheet_sets(out):
    looks = ("sit", "sit", "bite")
    cells = [(s[0], lg.tile(scene(s, 4, looks[k % 3], None if k % 4 != 1 else "perch"), 3)) for k, s in enumerate(SETS)]
    lg.page(lg.rows_of(cells, 2), os.path.join(out, "sets.png"))


def moving_row(set_):
    return [lg.tile(scene(set_, f, "bite" if f >= 16 else "sit"), 2) for f in range(24)]


def sheet_moving(out):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:
        sets = list(pool.map(moving_row, SETS))
    shots = [Image.fromarray(np.concatenate([np.concatenate([s[f] for s in row], axis=1) for row in lg.rows_of(sets, 3)], axis=0)).convert("RGB") for f in range(24)]
    shots[0].save(os.path.join(out, "sets.gif"), save_all=True, append_images=shots[1:], duration=110, loop=0)


SHEETS = {"rods": sheet_rods, "bobbers": sheet_bobbers, "lines": sheet_lines, "sets": sheet_sets, "moving": sheet_moving}

if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for name in sys.argv[2:] or SHEETS:
        SHEETS[name](sys.argv[1])
    print("wrote", sys.argv[1])
