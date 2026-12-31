"""The four core blades drawn again after the user's pictures (2026-12-31): fire, light, the two as one, dark. A review drawing so far:
lily_finds still has the old ones. Every shape was measured on the pictures, straightened (point left) with a grid of our pixels over them.

Each is a still plus what glows: "energy" pixels (the crystal and the lines that carry its light), which brighten in waves from the crystal
to the point, and an aura of its own kind outside the blade: flames, a clear blade of light, a broader green one, dark smoke.

    python -I Art/Pipeline/lily_core_blades.py <out.png>      the four stills, asleep and lit, enlarged
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

PAD, FRAMES = 20, 8                                                                     # room before the point; steps of one loop

MATS = {                                                                                # light, base, shade, line
    "red": ("f2503c", "c01c22", "860f1c", "36060e"), "deep": ("c81c24", "a2141e", "720e18", "36060e"),
    "gold": ("fff0b4", "e2b75c", "a5762e", "46280c"), "dull": ("c99a4c", "96682a", "664218", "36200c"),
    "white": ("ffffff", "e6e8ee", "aeb6c8", "343a50"), "dark": ("5c5468", "332e3c", "201c28", "100e16"),
    "teal": ("a4fff0", "35d2c0", "178e8c", "0a3c44"), "brown": ("8c6e66", "5c423e", "3c2a2a", "1e1416"),
    "black": ("565468", "2c2a38", "1a1824", "0a0910"), "bronze": ("dca060", "a4683a", "6c3e26", "24120e"), "steel": ("a6a8ba", "6c6e82", "454658", "14141e"),
}
# what glows: asleep, low, bright, brightest
GLOWS = {"ember": ("a2502c", "f07020", "ffc04c", "fff4c8"), "core": ("2a8c8a", "38d4c8", "9cfff0", "ffffff"), "cyan": ("4a9a9c", "3cc8e0", "a8f6ff", "ffffff"),
         "green": ("3c9a88", "2ce0a8", "a4ffd8", "ffffff"), "pink": ("7c3450", "e8408c", "ff9cc8", "fff0f8"), "violet": ("50347c", "9040f0", "cc9cff", "ffffff")}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def around(m, diagonal=False):
    p = np.pad(m, 1)
    r = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    if diagonal:
        r |= p[:-2, :-2] | p[2:, 2:] | p[:-2, 2:] | p[2:, :-2]
    return r & ~m


class Blade:
    def __init__(self, length, half, both, flip=False):
        self.w, self.h, self.c = length + PAD + 4, half * 2 + 1, half
        self.both, self.flip = both, flip
        self.px = np.zeros((self.h, self.w, 3))
        self.on = np.zeros((self.h, self.w), bool)
        self.line = np.zeros((self.h, self.w, 3))
        self.glow = np.full((self.h, self.w), "", dtype=object)
        self.edge = np.zeros((self.h, self.w), bool)                                    # the part the aura comes from

    def at(self, x, y):
        return x + PAD, self.c + (-y if self.flip else y)

    def mask(self, pts, z=8, width=None):
        im = Image.new("L", (self.w * z, self.h * z), 0)
        d = ImageDraw.Draw(im)
        for s in (1, -1) if self.both else (1,):
            q = [((X + 0.5) * z, (Y + 0.5) * z) for X, Y in (self.at(x, y * s) for x, y in pts)]
            d.polygon(q, fill=255)
        return np.asarray(im, dtype=float).reshape(self.h, z, self.w, z).mean(axis=(1, 3)) > 122

    def paint(self, m, mat, tone):
        self.px[m] = rgb(MATS[mat][tone])
        self.line[m] = rgb(MATS[mat][3])
        self.on |= m
        self.glow[m] = ""

    def shape(self, pts, mat, rim=None, cut=True, aura=False, base=1):
        """A plate: lit where its edge looks up, shaded where it looks down; rim = its edge in another material; cut = a dark line round it
        where it lies on something else."""
        m = self.mask(pts)
        if cut:
            under = around(m) & self.on
            self.px[under] = rgb(MATS[mat][3])
            self.glow[under] = ""
        self.paint(m, mat, base)
        up = m & ~np.pad(m, ((1, 0), (0, 0)))[:-1]
        down = m & ~np.pad(m, ((0, 1), (0, 0)))[1:]
        self.paint(down, rim or mat, 2 if not rim else 1)
        self.paint(up, rim or mat, 0)
        if aura:
            self.edge |= m
        return m

    def run(self, pts, mat, tone=0, glow=None, only=True):
        """A one pixel line through the points (only = never off the blade)."""
        for s in (1, -1) if self.both else (1,):
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                n = max(1, int(math.ceil(max(abs(x1 - x0), abs(y1 - y0)))))
                for i in range(n + 1):
                    X, Y = self.at(x0 + (x1 - x0) * i / n, (y0 + (y1 - y0) * i / n) * s)
                    X, Y = int(math.floor(X + 0.5)), int(math.floor(Y + 0.5))
                    if 0 <= X < self.w and 0 <= Y < self.h and (self.on[Y, X] or not only):
                        self.px[Y, X] = rgb(MATS[mat][tone]) if not glow else rgb(GLOWS[glow][0])
                        self.on[Y, X] = True
                        self.glow[Y, X] = glow or ""

    def light(self, pts, glow, frame=None):
        """A plate that is light itself."""
        m = self.mask(pts)
        if frame:
            f = around(m) & self.on
            self.px[f] = rgb(MATS[frame][1])
            self.glow[f] = ""
        self.px[m] = rgb(GLOWS[glow][0])
        self.line[m] = rgb(MATS["dark"][3])
        self.on |= m
        self.glow[m] = glow

    def disc(self, x, y, r, r_in=0.0):
        X, Y = self.at(x, y)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        d = np.hypot(xx - X, yy - Y)
        return (d <= r) & (d >= r_in), np.degrees(np.arctan2((yy - Y) * (-1 if self.flip else 1), xx - X))

    def ring(self, x, y, r, r_in, mat):
        m, _ = self.disc(x, y, r, r_in)
        self.paint(m, mat, 1)
        self.paint(m & ~np.pad(m, ((1, 0), (0, 0)))[:-1], mat, 0)
        self.paint(m & ~np.pad(m, ((0, 1), (0, 0)))[1:], mat, 2)

    def braid(self, x0, x1, step, mat, lean=2):
        """The turns of a wound grip: slanted dark lines over it."""
        yy, xx = np.nonzero(self.on)
        for Y, X in zip(yy, xx):
            u, v = X - PAD, Y - self.c
            if x0 <= u <= x1 and (u + v * lean // 2) % step == 0 and abs(v) <= 7:
                self.px[Y, X] = rgb(MATS[mat][2])


def fire():
    """Red with gold edges: one long smooth cutting side, three fins swept back on the other, a zigzag seam that is the fire, a guard that bows round her hand."""
    b = Blade(107, 28, False, flip=True)
    bow = [(80, -14.4), (88, -13.5), (95, -11.2), (100, -8), (105, -3.5), (102, -3.2), (96, -7.2), (89, -10), (81, -11.6)]
    b.shape([(80, -4.9), (92, -5), (101, -4.2), (105, -2), (103, -0.6), (92, -0.9), (80, -0.4)], "gold")
    b.braid(82, 101, 3, "gold")
    b.shape(bow, "red", "gold")
    b.shape([(95.5, -12.4), (99, -11.8), (105.6, -4.6), (106.6, 2), (103.6, -0.2), (102.6, -3.2), (99, -7.6)], "red", "gold")
    for x in (0, 13, 24.5):                                                            # the fins
        b.shape([(36 + x, 2.4), (42 + x, 2.4), (52 + x, 6.6), (58.5 + x, 9), (47 + x, 9.6), (45 + x, 7.4)], "red", "gold", aura=True)
    b.shape([(0, -1.4), (20, -5.6), (35, -9), (54, -12.8), (55.6, -11), (58, -9.8), (62, -9.8), (64.4, -11), (64.2, -12.4), (60.6, -12.9), (62, -14.2), (75.5, -15.8), (69, -10.5), (64, -5),
             (40, 1.5), (35, 4), (46, 8.9), (30, 7.8), (15, 5.4), (0, 0.6)], "red", "gold", aura=True)
    m = b.mask([(16, -3.6), (34, -7.4), (52.5, -10.4), (60, -8.4), (66, -9), (60, -4), (36, -3.4), (22, -3.4)])
    b.paint(m & b.on, "deep", 1)                                                        # the hollow side, deeper red, a gold line along it
    b.run([(8, -3), (34, -7.6), (52, -10.6), (54, -11.2)], "gold", 1)
    b.run([(6, 1.6), (18, 4), (38, 6.4)], "gold", 2)
    b.shape([(26, -6), (30, -5.6), (38, -3.8), (60, -3.8), (63, -6), (70, -7.4), (75, -5), (76.5, -1), (74, 3), (69, 3.6), (60, 2), (50, 3), (40, 2.6), (34, -1)], "gold")
    for x in (41, 51):
        b.shape([(x, -3.4), (x + 4, -3), (x + 6.5, -1.2), (x + 2, -1.4)], "red", cut=False)
    b.shape([(59.6, -3.4), (62.4, -5.8), (63.4, -3.4), (62, -0.6)], "red")
    b.shape([(71, -6), (74, -4.6), (76, -5.2), (78.4, -5), (82.6, -0.4), (79, 0.4), (76.6, -1), (73.6, -0.4), (72.4, -3)], "red", "gold")
    b.shape([(70.6, 3.6), (73.4, 0.8), (77.4, 1), (74.6, 4.2)], "red", "gold")
    b.shape([(71, -9.6), (76, -14), (83.4, -16.8), (80.4, -11.4), (78.4, -8.2), (72, -8)], "red", "gold")    # the horn over the guard
    b.run([(3, -0.6), (17, -1.2)], "gold", 1, "ember")                                 # the seam: a channel from the point, a zigzag, three bars up to the crystal
    for d in (0, 1):
        b.run([(17, -1 + d), (20, -1 + d), (23, -4 + d), (29, 0 + d), (33, -2 + d)], "gold", 1, "ember" if d else None)
    for x in (34, 45.5, 56):
        b.light([(x, -2.8), (x + 2.4, -3), (x + 9, 0.6), (x + 7, 1.2)], "ember")
    b.light([(64, -4.9), (70, -5), (71.4, -3), (70, -0.8), (64, -1), (62.8, -2.9)], "core", "gold")
    b.fist, b.heart = (91, -3), 67
    return b


def light():
    """Two narrow gold rails round white panels, a dark channel with a line of light down the middle, a star over a gold wedge, two pairs of swept wings."""
    b = Blade(112, 28, True)
    b.shape([(80, 2.6), (86, 1.9), (103, 1.9), (103, 0), (80, 0)], "gold")
    b.braid(85, 101, 3, "gold")
    b.shape([(101.5, 2.6), (102.4, 6), (105, 4), (109, 3.6), (111.6, 0), (101.5, 0)], "gold")
    b.light([(103.4, 0), (105.8, 1.9), (108.4, 0)], "cyan")
    b.shape([(72, 5), (77, 10), (84, 14.6), (95.6, 18.2), (90, 12), (84, 6.4), (80, 4.6)], "white", "gold")
    b.run([(82, 9), (87, 12.4)], "teal", 1, "cyan")
    b.shape([(66, 7), (69, 12), (84.4, 17.6), (77, 9.6), (72, 5)], "white", "gold")
    b.run([(71, 9.4), (76, 12.6)], "dark", 1)
    b.shape([(2, 0), (20, 4), (40, 7.6), (60, 9.6), (64, 7), (66, 0)], "white", aura=True)
    for p in ([(22, 1.8), (29, 6)], [(34, 6.4), (39, 3)], [(43, 7.4), (47, 3.4)], [(50, 8), (55, 4.6)], [(58, 8), (61, 6.4)]):
        b.run(p, "white", 2)                                                           # the joints between the panels
    b.shape([(-1, 0.6), (10, 3.4), (20, 5.8), (33, 8.4), (50, 10.4), (62.6, 12), (60, 9.6), (50, 8.4), (33, 6.2), (15, 2.8), (3, 0), (-1, 0)], "gold", cut=True, aura=True)
    b.shape([(3, 0), (6, 1.8), (38, 1.8), (38, 0)], "dark", cut=False)
    b.run([(6, 1.6), (38, 1.6)], "gold", 2)
    b.run([(2, 0), (14, 0)], "gold", 1), b.run([(14, 0), (36, 0)], "teal", 1, "cyan")
    b.shape([(34, 0), (41, 2.4), (54, 4.8), (66, 7.6), (68, 0)], "gold")
    b.run([(42, 1.2), (53, 3.4), (64, 5.8)], "dull", 2), b.run([(57, 2.4), (62, 4.4)], "dark", 1)
    b.light([(45, 0), (52.4, 1), (54.4, 3.6), (56.4, 1), (61, 0)], "cyan")
    b.shape([(62, 0), (62, 4), (66, 8), (70, 6.4), (75, 4.6), (80, 5.6), (84, 3), (87, 2), (87, 0)], "white", "gold")
    b.light([(63.6, 4.4), (66.4, 4), (66.8, 5.6), (65, 6.2)], "cyan")
    b.run([(75, 3), (79, 3.4)], "dark", 1), b.run([(77, 0), (80, 0)], "white", 2)
    b.light([(66.6, 0), (66.6, 1.4), (73.6, 1.4), (73.6, 0)], "core", "gold")
    b.fist, b.heart = (95, 0), 70
    return b


def true():
    """What the other two are halves of: a broad teal edge round white plates, a teal V, three pairs of spikes, and an open ring behind the crystal."""
    b = Blade(113, 28, True)
    b.ring(74.5, 0, 12.4, 9.2, "brown")
    b.shape([(85, 2.4), (90, 1.7), (101, 1.7), (101, 0), (85, 0)], "brown")
    for x in range(87, 101, 4):                                                        # teal chevrons along ring and grip
        b.run([(x, 0), (x + 1.6, 1.6)], "teal", 1)
    for deg in range(25, 140, 19):
        t = math.radians(deg)
        b.run([(74.5 + 9.6 * math.cos(t), 9.6 * math.sin(t)), (74.5 + 11.6 * math.cos(t - 0.12), 11.6 * math.sin(t - 0.12))], "teal", 1)
    b.shape([(90, 6.2), (96, 5.8), (99.6, 5), (99.4, 2.8), (96, 3.4)], "teal")
    b.shape([(99, 1.8), (103, 4), (107, 2), (108, 0), (99, 0)], "white")
    b.run([(101, 0), (105, 0)], "white", 2), b.run([(101, 1.6), (103.6, 3)], "white", 2)
    b.shape([(102.4, 5.2), (106.4, 3.6), (112.8, 0), (107.6, 0), (104, 2.6)], "teal")
    b.shape([(74, 7), (77.4, 7), (81, 11), (85.6, 20), (77, 13)], "teal")             # the spikes
    b.shape([(67, 8), (69, 12), (76, 17), (84.8, 23), (79.4, 14), (74, 12), (71, 9)], "teal")
    b.shape([(59.6, 9), (60.4, 14.4), (64, 16.4), (78, 23.2), (68, 13.4), (65, 11)], "teal")
    b.shape([(54, 5), (56, 8), (60, 9.4), (66, 12), (68, 8), (70, 5.4), (72, 4.4), (66, 4)], "white")
    b.shape([(50.4, 7), (53.4, 6.4), (57, 12.8), (52, 10.6)], "teal", aura=True)
    b.shape([(35, 7), (42, 9.4), (49.8, 11.2), (48.4, 6.6), (42, 6)], "teal", aura=True)
    b.shape([(-0.6, 0), (10, 2.8), (20, 4.8), (36, 7.3), (46, 7.3), (56, 6), (56, 0)], "teal", aura=True)
    b.shape([(44, 6), (47, 4.6), (54, 3.8), (62, 5), (67, 6.2), (63, 8.4), (57, 7), (47, 7)], "black")
    b.shape([(13.6, 0), (18, 1.8), (28, 3.9), (42, 5.2), (52, 4), (62, 3.6), (70, 4.4), (79, 5.4), (76.6, 3.2), (80.6, 0)], "white")
    b.run([(28, 3), (33, 2.4), (44, 4)], "brown", 1), b.run([(25, 0), (34, 0)], "white", 2)
    b.light([(18.4, 0), (21.6, 1.5), (24.6, 0)], "green")
    b.shape([(33, 0), (44, 3), (52, 6.8), (55.6, 6), (48.6, 2.4), (43, 0)], "teal")
    b.run([(36, 0), (43, 1.4), (50, 5)], "teal", 1, "green")                           # the light runs out along the V
    b.run([(50, 1.6), (58, 3)], "teal", 1), b.run([(54, 0), (60, 1.2), (66, 1.4)], "teal", 1, "green"), b.run([(66, 3), (76, 3.8)], "white", 2)
    b.shape([(69, 0), (72, 2.4), (77, 2.4), (80, 0)], "dark")
    b.light([(71, 0), (71, 1.2), (73, 1.2), (73, 2), (75, 2), (75, 1.2), (77.4, 1.2), (77.4, 0)], "core")
    b.fist, b.heart = (91, 0), 74
    return b


def dark():
    """The counter to the other three: a black blade split in two round a bronze core, two crescents one side, a fan of bronze blades the other, a wheel with a violet crystal."""
    b = Blade(114, 28, False, flip=True)
    b.shape([(84, -2.6), (103, -2.6), (103, 0.6), (84, 0.6)], "black")
    b.braid(87, 101, 3, "steel")
    b.shape([(102, -3), (102.6, -7), (106, -3.4), (113.6, -1.7), (106, 0), (104.6, 2.6), (102, 0.4)], "bronze")
    b.light([(103, -2.4), (105, -2.4), (105, -0.4), (103, -0.4)], "pink")
    for (x, y), tip in (((63, 7), (54, 9)), ((66, 7.6), (57, 11.6)), ((69.6, 8), (61, 14)), ((73, 8), (65.4, 16)), ((76.6, 8), (70.4, 18)), ((80.6, 7), (76, 19))):       # the fan
        b.shape([(x - 1.6, y - 1.6), tip, (x + 1.4, y + 1.4)], "bronze")
    b.shape([(57, 5.6), (66, 5), (80, 4), (82.6, 8), (76, 8), (66, 7.6), (58, 8)], "bronze")
    b.shape([(76, -8), (78, -11), (80, -10), (79, -7)], "black"), b.shape([(80, -5), (81, -8.6), (83.4, -8.4), (83.6, -4)], "black")
    b.shape([(61, -5), (65.6, -12.6), (72, -16), (80, -16.6), (91, -15.2), (85, -13), (83, -11.2), (78, -12), (71, -10.4), (66, -5)], "steel")      # the crescents
    b.run([(64.6, -7.6), (68, -12), (73, -13.8), (80, -14), (86, -14.4)], "steel", 1, "pink")
    b.shape([(55, -6), (62, -14), (68, -18), (78, -21), (74.4, -16.8), (67, -13.6), (62.6, -7.6), (60, -4)], "black", "dark")
    b.run([(59, -8), (64, -13.6), (69, -16.4), (75, -18.4)], "black", 1, "pink")
    b.shape([(26, 7.6), (29, 4.8), (33.4, 4.6), (35, 6.2), (55, 5.4), (64, 2), (64, 5), (56, 8.4), (37, 9.2), (31.6, 12.2)], "black", "dark", aura=True)    # the lower prong
    b.run([(29, 7.4), (31.6, 6.8), (32, 8.6), (31, 9.4)], "bronze", 0)
    for x in (38, 43, 48):
        b.run([(x, 7.8), (x + 1.6, 6.2)], "bronze", 0)
    b.shape([(-1, 0), (8, -5), (16, -8.4), (24, -9.4), (32, -8.8), (40, -7.4), (48, -7.2), (52, -8.4), (54.8, -10.4), (56.6, -7.8), (62, -7), (66, -3), (60, -1.4), (34, -1.4), (28, -0.8),
             (26, 0.6), (23, -0.8), (14, -0.8), (11, 3), (7, -0.2)], "black", "dark", aura=True)
    b.run([(9, -4.4), (16, -6.8), (24, -7.8), (32, -7.2), (42, -5.8), (54, -6.6)], "steel", 2)
    b.run([(8, -2), (13, -2.6), (17, -4.4), (22, -6), (27, -5.4), (25, -4)], "bronze", 0), b.run([(14, -2), (19, -3), (24, -3), (30, -4.4)], "bronze", 1)
    for x in (35, 40.5, 46, 51.5):
        b.shape([(x - 1.2, -4), (x, -5), (x + 1.2, -4), (x, -2.8)], "bronze", cut=False)
    b.shape([(24.6, 1.6), (33, -2), (66, -3.6), (68, 4), (40, 4.6), (34, 2)], "bronze")
    for x in (40, 47, 54, 61):
        b.run([(x + 1.6, -2.4), (x, 0), (x + 1.6, 3)], "bronze", 2)
    b.run([(27, 0.8), (33, 0), (66, 0)], "bronze", 1, "pink")
    b.ring(74, 0, 9.2, 0, "black")                                                      # the wheel
    b.ring(74, 0, 5.6, 0, "bronze")
    m, ang = b.disc(74, 0, 7.9, 6.9)
    arc = m & ((np.abs(ang) > 25) & (np.abs(ang) < 160))
    b.px[arc], b.glow[arc] = rgb(GLOWS["pink"][0]), "pink"
    b.shape([(80, -3), (83, -4.6), (87, -3), (87, 1), (84, 7), (81, 3)], "black", "steel")
    b.shape([(66, -1.6), (81, -1.6), (81, 1.6), (66, 1.6)], "dark")
    b.light([(69, 0), (71, -1.6), (77, -1.6), (79.4, 0), (77, 1.6), (71, 1.6)], "violet")
    b.fist, b.heart = (94, -1), 74
    return b


BLADES = {"w_core_fire": fire, "w_core_light": light, "w_core_true": true, "w_core_dark": dark}
_MADE = {}


def made(id_):
    if id_ not in _MADE:
        _MADE[id_] = BLADES[id_]()
    return _MADE[id_]


def fist(id_):
    b = made(id_)
    return tuple(int(v) for v in b.at(*b.fist))


def soft(m, r):
    """A mask blurred by a few pixels."""
    k = np.exp(-(np.arange(-3 * r, 3 * r + 1) / r) ** 2 / 2)
    k /= k.sum()
    a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r), k, "same")[3 * r:-3 * r], 0, m.astype(float))
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r), k, "same")[3 * r:-3 * r], 1, a)


def frame(id_, n=0, power=1.0):
    """One step of its light; power 0 = asleep."""
    b, t = made(id_), n / FRAMES
    yy, xx = np.mgrid[0:b.h, 0:b.w]
    u = (xx - PAD).astype(float)
    out = np.zeros((b.h, b.w, 4))

    def lay(m, colour, alpha):
        colour, a = np.broadcast_to(colour, out[..., :3].shape), np.where(m, np.broadcast_to(np.asarray(alpha, float), m.shape) / 255, 0)[..., None]
        old = out[..., 3:] / 255
        now = a + old * (1 - a)
        out[..., :3] = np.where(now > 0, (colour * a + out[..., :3] * old * (1 - a)) / np.maximum(now, 1e-6), 0)
        out[..., 3:] = now * 255

    if power > 0:
        aura(id_, b, t, power, u, yy, lay)
    lay(around(b.on), _line(b), 255)
    lay(b.on, b.px, 255)
    if power <= 0:
        return np.round(out).astype(np.uint8)
    # the light runs from the crystal outward: a slow wave along the energy lines, and it falls on what is beside them
    wave = 0.5 + 0.5 * np.sin((np.abs(u - b.heart) / 26 - t) * math.tau)
    for name in set(b.glow[b.glow != ""]):
        m = b.glow == name
        ramp = [rgb(c) for c in GLOWS[name]]
        spill = np.clip(soft(m, 2) * 1.5, 0, 0.5) * (0.7 + 0.3 * wave) * power
        lay(b.on & ~m, ramp[1], 255 * spill)
        k = (0.35 + 0.65 * wave)[..., None]
        col = np.where(k < 0.7, ramp[1] + (ramp[2] - ramp[1]) * (k / 0.7), ramp[2] + (ramp[3] - ramp[2]) * ((k - 0.7) / 0.3))
        lay(m, col, 255 * min(1, power))
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def _line(b):
    """The outline: the line colour of the plate beside it."""
    out = np.zeros_like(b.px)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near = np.roll(b.on, (dy, dx), (0, 1))
        out[near] = np.roll(b.line, (dy, dx), (0, 1))[near]
    return out


def aura(id_, b, t, power, u, yy, lay):
    edge = b.edge
    outside = ~b.on
    top = np.where(edge.any(0), edge.argmax(0), b.c)
    low = np.where(edge.any(0), b.h - 1 - edge[::-1].argmax(0), b.c)
    s = lambda a, lam, k, ph=0.0: np.sin((a / lam - k * t + ph) * math.tau)
    if id_ in ("w_core_fire", "w_core_dark"):
        smoke = id_ == "w_core_dark"
        tones = [rgb(c) for c in (("5424a8", "8a3cf0", "d884ff") if smoke else ("e0400c", "ff9420", "ffe67c"))]
        for side in (-1, 1):                                                           # tongues swept back from the edge
            rim = top if side < 0 else low
            for reach, tone, al in ((1.0, 0, 175 if smoke else 205), (0.68, 1, 185 if smoke else 230), (0.34, 2, 170 if smoke else 245)):
                for x in range(2, b.w - 1):
                    for d in np.arange(0.5, 12.6, 0.5):
                        x0 = x - d * 1.25                                                # (where this tongue left the edge)
                        q = x0 - PAD
                        if q < 0 or q > (56 if smoke else 60) or not (0 <= int(x0) < b.w):
                            continue
                        h = (4.8 + 2.6 * s(q, 14, -1, 0.2 * side) + 2.0 * s(q, 7, -2, 0.37 * side) + (0.8 * s(q, 4.6, -1, 0.1) if smoke else 0)) * min(1, (q + 3) / 12) * min(1, (64 - q) / 12)
                        y = int(round((rim[int(x0)] * (1 - x0 % 1) + rim[min(b.w - 1, int(x0) + 1)] * (x0 % 1)) + side * d))
                        if d <= h * reach * power and 0 <= y < b.h and outside[y, x]:
                            m = np.zeros_like(outside)
                            m[y, x] = True
                            _PIX.append((y, x, tone, al * (1 - 0.3 * d / max(h, 1))))
        best = {}
        for y, x, tone, al in _PIX:
            if (y, x) not in best or tone > best[y, x][0]:
                best[y, x] = (tone, al)
        _PIX.clear()
        col, alp = np.zeros((b.h, b.w, 3)), np.zeros((b.h, b.w))
        for (y, x), (tone, al) in best.items():
            col[y, x], alp[y, x] = tones[tone], al
        halo = np.clip(soft(edge, 3) * 1.1, 0, 1) * outside
        lay(halo > 0.06, tones[0], 90 * halo * power)
        lay(alp > 0, col, alp)
        return
    wide = id_ == "w_core_true"                                                         # a blade of light round the blade, past its point
    tones = [rgb(c) for c in (("18b890", "5cf0c0", "d8fff0") if wide else ("2ca8d8", "7ce4fa", "e8fdff"))]
    long = 13 if wide else 16
    prof = np.where(edge.any(0), (low - top) / 2 + 0.5, 0.0)
    prof = np.array([np.median(prof[max(0, i - 3):i + 4]) for i in range(b.w)])          # (an even rim: no ticks where a plate begins)
    x = u[0]
    pulse = 0.5 + 0.5 * s(-x, 20, 1)
    base = float(prof[PAD + 8]) + 1.4                                                    # (as wide as the blade 8 pixels in, down to nothing at its point)
    taper = np.clip((x + long + 0.5 * s(0.0, 1, 1)) / (long + 8), 0, 1) ** 0.8
    half = np.where(x < 8, np.maximum(base * taper, np.where(x > 0, prof + 0.6, 0)), prof + 0.6) + 0.9 * pulse * np.clip((x + long) / 10, 0, 1)
    half = np.where(x < -long, -9, half)
    v = np.abs(yy - b.c)
    span = (u >= -long - 1) & (u <= 60)
    fade = np.clip((62 - u) / 18, 0, 1) * power
    lay(outside & span & (v <= half + 2) & (half > -2), tones[0], 55 * fade)
    lay(outside & span & (v <= half + 1) & (half > -2), tones[0], 95 * fade)
    lay(outside & span & (v <= half), tones[1], (150 + 50 * pulse) * fade)
    lay(outside & (u >= -long + 2) & (u < 6) & (v <= half * 0.5) & (x < 6), tones[2], 235 * power)


_PIX = []

if __name__ == "__main__":
    k = 6
    o = Image.new("RGBA", (138 * k * 2, 58 * k * 4), (60, 66, 84, 255))
    for i, id_ in enumerate(BLADES):
        for j, p in enumerate((0, 1)):
            im = Image.fromarray(frame(id_, 2, p), "RGBA")
            o.alpha_composite(im.resize((im.width * k, im.height * k), 0), (j * 138 * k, i * 58 * k))
    o.convert("RGB").save(sys.argv[1])
