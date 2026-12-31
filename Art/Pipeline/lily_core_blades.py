"""The four core blades drawn again after the user's pictures (2026-12-31): fire, light, the two as one, dark. A review drawing so far:
lily_finds still has the old ones. Every shape was measured on the pictures, straightened (point left) with a grid of our pixels over them:
the line-up of the models, the concept sheet and the character art (NOT the enamel pins, picture 38: a jeweller's version).

Each is a still plus what glows: "energy" pixels (the crystal and the lines that carry its light), which brighten in waves from the crystal
to the point, and what comes off the blade. Fire and light also open when they wake.

    python -I Art/Pipeline/lily_core_blades.py <out.png>      the four stills, asleep and lit, enlarged
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

PAD, FRAMES = 32, 8                                                                     # room before the point; steps of one loop

MATS = {                                                                                # light, base, shade, line
    "red": ("f4707a", "cc2f42", "8c1a30", "38081a"), "deep": ("a83046", "7a1a30", "521022", "2a0614"),
    "gold": ("fff0b4", "e2b75c", "a5762e", "46280c"), "dull": ("c99a4c", "96682a", "664218", "36200c"),
    "white": ("ffffff", "e6e8ee", "aeb6c8", "343a50"), "dark": ("5c5468", "332e3c", "201c28", "100e16"),
    "teal": ("a4fff0", "35d2c0", "178e8c", "0a3c44"), "brown": ("8c6e66", "5c423e", "3c2a2a", "1e1416"),
    "black": ("565468", "2c2a38", "1a1824", "0a0910"), "silver": ("ffffff", "ccd2da", "8f98a8", "2c3644"), "navy": ("54788c", "2a4656", "182c38", "0a141c"), "mint": ("c4f6e6", "80cfbc", "4a9484", "1c3c3c"),
    "slate": ("7a8290", "444a58", "2a2e3a", "14161e"), "amber": ("ffc070", "e08a34", "a45a1c", "4a240a"), "bronze": ("d8a07c", "8e5a4c", "5a3438", "20101a"), "steel": ("a6a8ba", "6c6e82", "454658", "14141e"),
}
# what glows: asleep, low, bright, brightest
GLOWS = {"blaze": ("a2502c", "ffb038", "fff0b0", "ffffff"), "edge": ("3c5c6c", "22c0b4", "74f4e4", "e8fffc"), "ember": ("a2502c", "f07020", "ffc04c", "fff4c8"), "core": ("2a8c8a", "38d4c8", "9cfff0", "ffffff"), "cyan": ("4a9a9c", "3cc8e0", "a8f6ff", "ffffff"),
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


def fire(open_):
    """All red metal. A long smooth cutting side, three fins swept back on the other, grey blades over gold works between them, gold only there and on the
    grip. Open, it parts along its zigzag seam and the fire in it shows."""
    b = Blade(109, 28, False)
    o = 1.6 if open_ else 0
    up = lambda pts, k=1.0: [(x, y - o * k) for x, y in pts]
    dn = lambda pts, k=1.0: [(x, y + o * k * 0.8) for x, y in pts]
    b.shape([(82, 0.2), (106, 0), (106, 3.8), (82, 3.8)], "gold")
    b.braid(85, 103, 3, "gold")
    b.shape([(79, 8.4), (90, 6.8), (98, 4), (104, 1.4), (105.6, 3.4), (98, 7.4), (90, 10), (80, 12)], "red")    # the guard round her hand
    b.shape([(95.6, 8), (99, 5.6), (103, 5.4), (98, 10.4)], "deep")
    b.shape([(101.6, -0.6), (105, -2.4), (109, -2), (107.6, 3), (103, 6.2), (104.6, 2.6)], "deep")
    if open_:
        b.light([(-1, -1.4), (20, -2.6), (40, -5), (50, -4), (40, 3), (20, 2.6), (-1, 1.6)], "blaze")
    b.shape([(24, 0) if open_ else (34, 0.6), (34, -2.4), (52, -4.6), (72, -5), (77, -2), (75, 2), (60, 4), (40, 3.6)], "gold")
    b.run([(40, 0.6), (56, -1.4), (72, -2)], "gold", 2)
    if open_:                                                                           # fire under the lifted fins
        for x in (47, 57, 68):
            b.light([(x, -3.4), (x + 7, -5.4), (x + 9, -5), (x + 4, -2.6)], "blaze")
    for pts in ([(67, -4.4), (76, -9.6), (88, -10.6), (79, -5.6), (73, -3.4)], [(56, -4), (65, -9.8), (78, -11.4), (69, -6), (62, -3.4)],
                [(45, -3), (54, -9.4), (67.4, -11.4), (58, -5.6), (51, -2.8)]):
        b.shape(up(pts, 0.9), "red", aura=True)
    b.shape(up([(-0.6, -0.8), (10, -2.9), (25, -6), (54, -10.6), (45, -4), (46, -1.4), (42, -0.8), (37, 0.2), (33, -1.8), (27, 0.3), (20, -0.6), (0, -0.2)]), "red", aura=True)
    b.run(up([(20, -3.4), (40, -5.6), (47, -6.4)]), "red", 0)
    b.shape(dn([(-0.6, 0.2), (20, 0.2), (27, 1.5), (33, -0.4), (37, 1.4), (44, 2.2), (60, 2.7), (66, 3.6), (74, 6), (77.6, 12), (66, 11.8), (63.4, 10.4), (67, 9.8), (66, 8.4), (62, 8.6), (58, 10.6),
                (40, 8.8), (20, 5.6), (10, 3.4)]), "red", aura=True)
    b.run(dn([(14, 2.4), (30, 4.4), (56, 6)]), "red", 0), b.run(dn([(30, 5.4), (54, 7.4)]), "red", 0)      # a long sheen, a groove beside the works
    b.run(dn([(42, 4), (60, 5), (68, 7)]), "deep", 2)
    if not open_:
        b.run([(20, -0.2), (27, 1), (33, -1), (37, 0.8), (42, 0.6)], "gold", 1), b.run([(0, 0), (20, 0)], "deep", 2)
    for x in (37, 49, 61):                                                             # the grey blades over the works
        b.shape([(x, 3), (x + 8.6, -1), (x + 12.6, -1.6), (x + 7, 1.6)], "silver")
        b.run([(x + 8, 2.4), (x + 11, 1.4)], "deep", 1)
    b.shape([(71, 5), (79, 4), (81, 7), (84.4, 14.4), (76, 10.4)], "deep")              # the horn over the guard
    b.run([(78, 8), (82, 12.4)], "teal", 1, "core")
    b.shape([(73, -4), (76.6, -4.6), (80, -2), (82.4, -2.4), (85.6, 0), (84.6, 4.8), (79, 5.6), (76, 4), (74.4, 0)], "red")
    b.run([(77, -2.6), (80, 1), (79, 4)], "deep", 2), b.run([(82, -1), (83, 3)], "deep", 2)
    b.light([(67, 1.6), (69, 1.6), (69, 0.6), (74.6, 0.4), (74.6, 4.4), (69, 4.4), (69, 3.4), (67, 3.4)], "core", "deep")
    b.fist, b.heart = (94, 2), 70
    return b


def light(open_):
    """White panels between gold rails, a gold wedge with a teal star, a dark joint, two pairs of wings. Open, the two halves part, the front wings swing
    forward, the orange core shows and the beam comes out between the rails."""
    b = Blade(113, 28, True)
    o = 3.0 if open_ else 0
    out = lambda pts, k=1.0: [(x, y + o * k) for x, y in pts]
    b.shape([(74, 1.4), (80, 2.7), (90, 2), (103, 2), (103, 0), (74, 0)], "gold")
    b.braid(82, 101, 3, "gold")
    b.shape([(101, 1.4), (105, 2.4), (103, 5), (107, 3.4), (111.6, 4.6), (110, 1.6), (112.6, 0), (101, 0)], "white", "gold")
    b.light([(103.6, 0), (106, 1.6), (108.6, 0)], "cyan")
    b.shape([(69.6, 6.2), (76, 4.4), (79, 7), (83, 10), (90, 15), (84, 13.6), (74, 9)], "white", "gold")
    b.run([(77, 7.4), (83, 11.2)], "teal", 1, "cyan")
    wing = [(63.6, 5), (68.6, 5.4), (67, 9), (56.6, 21), (59.6, 11)] if open_ else [(61.6, 9), (66, 4.8), (79.4, 16), (71, 13)]
    b.shape(wing, "white", "gold")
    b.run([(64, 7.6), (60.6, 14)] if open_ else [(66.6, 8), (73, 12.4)], "teal", 1, "cyan")
    if open_:
        b.shape([(16, 0), (22, 2.2), (34, 4), (46, 6.4), (60, 7), (60, 0)], "amber")
        for x in (26, 32, 38):
            b.run([(x, 0.6), (x + 4, 3.4)], "amber", 2)
        b.light([(18, 0), (24, 0.9), (30, 0)], "cyan")
    b.shape(out([(4, 0), (20, 3.6), (40, 7), (57, 8.4), (60, 5), (50, 2), (30, 0.4)]), "white", aura=True)
    b.light(out([(9, 0.9), (16, 2.9), (27, 4.4), (20, 0.9)]), "cyan")
    for p in ([(29, 4.4), (33.6, 1.6)], [(37.6, 6), (42.6, 3)], [(47, 7), (51, 4.2)], [(54, 7), (58, 5)]):
        b.run(out(p), "slate", 1)                                                      # the joints between the panels
    b.shape(out([(-1, 0), (10, 2.7), (26, 5.6), (40, 7.9), (55, 9.4), (60, 10.6), (57, 7.4), (40, 5.9), (26, 3.8), (8, 0.7), (3, 0)]), "gold", aura=True)
    if not open_:
        b.run([(2, 0), (32, 0)], "gold", 2)
    b.shape([(48, 2.4), (42.4, 8.2 + o), (53, 4)], "gold")                              # the spur over the panels
    b.shape([(30, 0), (36, 2), (46, 3.6), (62, 6.2), (67, 4), (67, 0)], "gold")
    b.shape([(55, 0), (56, 2.4), (61, 3.6), (62, 0)], "amber", cut=False)
    b.shape([(39, 0), (49, 2.4), (55.6, 0)], "slate")
    b.light([(43, 0), (48.2, 0.9), (49.4, 3), (50.8, 0.9), (54.6, 0)], "cyan")
    b.shape([(67, 0), (67, 3), (74, 3.6), (76, 0)], "slate")                             # the dark joint, a white box each side
    b.shape([(66, 4), (70, 6), (74.4, 3.8), (70, 2.6)], "white")
    b.shape([(58.6, 0), (61, 3), (66, 3.6), (70.6, 2.6), (72, 0)], "white", "gold")
    b.light([(61.6, 0), (64, 1.4), (68, 1.4), (70, 0)], "core")
    b.shape([(72, 0), (73, 2.6), (77.6, 4), (80, 2), (76, 0)], "white")
    b.fist, b.heart = (92, 0), 66
    return b


def true(open_):
    """Slim and silver between dark edges: a dark V over the silver, three pairs of dark spikes swept back, an open loop behind the crystal. Lit, the dark
    edges fill with teal light."""
    b = Blade(113, 28, True)
    b.shape([(94, 4.8), (100, 3.8), (102, 2), (97, 1.6)], "navy")
    b.shape([(81, 1.4), (97, 1.4), (103, 3.7), (113, 0), (81, 0)], "silver")
    b.run([(84, 0), (97, 0), (104, 0)], "mint", 1), b.run([(100, 1.6), (108, 0.8)], "silver", 2)
    b.shape([(72, 8), (77, 7.2), (83, 2.2), (86, 1.4), (86, 0), (82.4, 0), (79, 4), (74, 5.8)], "mint")      # the loop; one sees through it
    edges = []
    for pts, mid in (([(68, 3.4), (74, 4.6), (78.4, 8.4), (83, 16.6), (75, 10.6), (71, 7)], [(73, 6.4), (77, 9.4), (81, 14)]),
                     ([(65, 8), (70, 12), (76, 16), (82.6, 20.4), (76, 11.6), (71, 8.6)], [(70, 10.4), (75, 13.4), (80, 17.6)]),
                     ([(55, 7.4), (57, 12), (64, 14.6), (73, 18.4), (66.6, 11.4), (61, 8)], [(59, 10.6), (64, 12.6), (70, 16)])):
        b.shape(pts, "navy")
        edges.append(mid)
    b.shape([(49, 6.4), (54, 7.8), (60, 7.6), (66, 11), (68.6, 8.4), (74, 7), (72, 4.6), (62, 5)], "silver")
    b.run([(55, 6.6), (62, 6.8), (67, 8.4)], "silver", 2)
    b.shape([(-0.6, 0), (8, 3), (16, 5), (30, 6.4), (44, 9), (55, 11.6), (50, 7.4), (47, 4.6), (30, 4), (30, 0)], "navy", aura=True)
    edges += [[(3, 1), (9, 2.4), (16, 4.2), (30, 5.4), (46, 7.8)]]
    b.shape([(6, 0), (11, 1.9), (17, 3.4), (25, 4.2), (35, 4.4), (43, 3), (36, 0)], "silver")
    b.run([(19, 1.8), (26, 2.4), (35, 2.2)], "silver", 2), b.run([(20, 0), (31, 0)], "silver", 2)
    b.shape([(31, 0), (38, 2.2), (45, 4), (61, 7), (63, 5), (50, 2), (41, 0)], "navy")
    edges += [[(35, 0.6), (44, 2.6), (58, 5.4)]]
    b.shape([(39.6, 0), (50, 1.7), (57, 3.7), (65, 5.2), (75, 4.8), (71, 1.8), (71, 0)], "silver")
    b.run([(48, 0), (64, 0)], "silver", 2), b.run([(54, 1.8), (62, 2.4), (72, 3.6)], "silver", 2)
    for p in edges:
        b.run(p, "navy", 0, "edge")
    b.light([(12, 0), (14.6, 1.5), (17.4, 0)], "core")
    b.shape([(65, 0), (66, 1.7), (73, 2.4), (76, 1), (76, 0)], "mint")
    b.light([(66.6, 0), (67.6, 1.3), (73.6, 1.3), (73.6, 0)], "core", "navy")
    b.fist, b.heart = (90, 0), 70
    return b


def dark(open_):
    """The counter to the other three: a black blade split in two round a bronze core, two crescents one side, a fan of bronze blades the other, a wheel with a violet crystal."""
    b = Blade(114, 28, False, flip=True)
    b.shape([(84, -2.6), (103, -2.6), (103, 0.6), (84, 0.6)], "black")
    b.braid(87, 101, 3, "steel")
    b.shape([(102, -3), (102.6, -7), (106, -3.4), (113.6, -1.7), (106, 0), (104.6, 2.6), (102, 0.4)], "bronze")
    b.light([(103, -2.4), (105, -2.4), (105, -0.4), (103, -0.4)], "pink")
    for (x, y), tip in (((63, 7), (54, 9)), ((66, 7.6), (57, 11.6)), ((69.6, 8), (61, 14)), ((73, 8), (65.4, 16)), ((76.6, 8), (70.4, 18)), ((80.6, 7), (76, 19))):       # the fan
        b.shape([(x - 1.6, y - 1.6), tip, (x + 1.4, y + 1.4)], "gold")
    b.shape([(57, 5.6), (66, 5), (80, 4), (82.6, 8), (76, 8), (66, 7.6), (58, 8)], "dull")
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


def made(id_, open_=False):
    if (id_, open_) not in _MADE:
        _MADE[id_, open_] = BLADES[id_](open_)
    return _MADE[id_, open_]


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
    b, t = made(id_, power > 0), n / FRAMES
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
    lay(around(b.on & (b.glow != "blaze")) & ~b.on, _line(b), 255)                       # (no outline round bare fire)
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
    """What comes off the blade: flames; a beam out of the open rails; a thin light round the slim one; a plume that streams past the point."""
    edge, outside = b.edge, ~b.on & ~(around(b.on & (b.glow != "blaze")))
    top = np.where(edge.any(0), edge.argmax(0), b.c)
    low = np.where(edge.any(0), b.h - 1 - edge[::-1].argmax(0), b.c)
    s = lambda a, lam, k, ph=0.0: np.sin((a / lam - k * t + ph) * math.tau)
    x, v = u[0], (yy - b.c).astype(float)
    halo = np.clip(soft(edge, 3) * 1.1, 0, 1) * outside

    def plume(tones, long, wide, start, rag, alphas, middle=0.0):
        """From start (behind the point) to long before it, widest near the point; rag = how torn its edge is."""
        k = np.clip((x + long) / (long + 6), 0, 1) ** 0.75
        for side in (-1, 1):
            h = wide * k * np.clip((start - x) / 10, 0, 1) ** 0.5 + rag * k * (0.6 * s(x, 17, -1, 0.3 * side) + 0.5 * s(x, 9, -2, 0.4 * side))
            h = np.where((x < -long) | (x > start), -9, h)
            w = v * side - middle * side
            for grow, tone, al in alphas:
                lay(outside & (w >= (0 if side > 0 else 0.5)) & (w <= h * grow) & (h > 0.4), rgb(tones[tone]), al * power)

    if id_ == "w_core_fire":
        tones = ("e4400c", "ff9420", "ffec9c")
        lay(halo > 0.05, rgb("ff5a14"), 110 * halo * power)
        best = {}
        for side in (-1, 1):                                                           # tongues swept back from the edge
            rim = top if side < 0 else low
            for reach, tone, al in ((1.0, 0, 205), (0.68, 1, 230), (0.34, 2, 245)):
                for X in range(2, b.w - 1):
                    for d in np.arange(0.5, 12.6, 0.5):
                        x0 = X - d * 1.25                                               # (where this tongue left the edge)
                        q = x0 - PAD
                        if q < 0 or q > 58:
                            continue
                        h = (4.8 + 2.6 * s(q, 14, -1, 0.2 * side) + 2.0 * s(q, 7, -2, 0.37 * side)) * min(1, (q + 3) / 12) * min(1, (64 - q) / 12)
                        y = int(round((rim[int(x0)] * (1 - x0 % 1) + rim[min(b.w - 1, int(x0) + 1)] * (x0 % 1)) + side * d))
                        if d <= h * reach * power and 0 <= y < b.h and outside[y, X] and ((y, X) not in best or tone > best[y, X][0]):
                            best[y, X] = (tone, al * (1 - 0.3 * d / max(h, 1)))
        col, alp = np.zeros((b.h, b.w, 3)), np.zeros((b.h, b.w))
        for (y, X), (tone, al) in best.items():
            col[y, X], alp[y, X] = rgb(tones[tone]), al
        lay(alp > 0, col, alp)
        plume(tones, 13, 3.6, 6, 1.1, ((1.0, 0, 215), (0.72, 1, 235), (0.42, 2, 250)))      # and the fire that comes out at the point
    elif id_ == "w_core_light":
        lay(halo > 0.05, rgb("9cf060"), 70 * halo * power)
        pulse = 0.5 + 0.5 * s(-x, 20, 1)
        plume(("7cd838", "ccff84", "ffffff"), 30, 5.4, 19, 0.7, ((1.35, 0, 60), (1.0, 0, 150), (0.8, 1, 225), (0.52, 2, 255)))
    elif id_ == "w_core_true":
        lay(halo > 0.04, rgb("30e0cc"), (130 + 40 * math.sin(t * math.tau)) * halo * power)
        plume(("18b8a8", "6cf4e4", "f0fffc"), 14, 2.6, 5, 0.4, ((1.4, 0, 60), (1.0, 0, 130), (0.7, 1, 210), (0.4, 2, 245)))
    else:
        lay(halo > 0.05, rgb("4a28d8"), 150 * halo * power)
        plume(("3420c4", "6a38f4", "b87cff"), 30, 7.0, 34, 2.6, ((1.25, 0, 60), (1.0, 0, 140), (0.68, 1, 160), (0.32, 2, 170)), 1.5)


if __name__ == "__main__":
    k = 5
    o = Image.new("RGBA", (150 * k * 2, 58 * k * 4), (60, 66, 84, 255))
    for i, id_ in enumerate(BLADES):
        for j, p in enumerate((0, 1)):
            im = Image.fromarray(frame(id_, 2, p), "RGBA")
            o.alpha_composite(im.resize((im.width * k, im.height * k), 0), (j * 150 * k, i * 58 * k))
    o.convert("RGB").save(sys.argv[1])
