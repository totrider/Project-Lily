"""The four core blades drawn again after the user's pictures (2026-12-31): fire, light, the two as one, dark. A review drawing so far:
lily_finds still has the old ones. Every shape was measured on the pictures, straightened (point left) with a grid of our pixels over them:
the line-up of the models, the concept sheet and the character art and the official pictures of fire and light burning (NOT the enamel pins, picture 38: a jeweller's version).

Each is a still plus what glows: "energy" pixels (the crystal and the lines that carry its light), which brighten in waves from the crystal
to the point, and what comes off the blade. Fire and light also open when they wake.

    python -I Art/Pipeline/lily_core_blades.py <out.png>      the four stills, asleep and lit, enlarged
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

PAD, FRAMES = 32, 12                                                                     # room before the point; steps of one loop

MATS = {                                                                                # light, base, shade, line
    "red": ("f4707a", "cc2f42", "8c1a30", "38081a"), "deep": ("a83046", "7a1a30", "521022", "2a0614"),
    "gold": ("fff0b4", "e2b75c", "a5762e", "46280c"), "dull": ("c99a4c", "96682a", "664218", "36200c"),
    "white": ("ffffff", "e6e8ee", "aeb6c8", "343a50"), "dark": ("5c5468", "332e3c", "201c28", "100e16"),
    "teal": ("a4fff0", "35d2c0", "178e8c", "0a3c44"), "brown": ("8c6e66", "5c423e", "3c2a2a", "1e1416"),
    "black": ("565468", "2c2a38", "1a1824", "0a0910"), "silver": ("ffffff", "ccd2da", "8f98a8", "2c3644"), "navy": ("54788c", "2a4656", "182c38", "0a141c"), "mint": ("c4f6e6", "80cfbc", "4a9484", "1c3c3c"),
    "crystal": ("a8fff0", "38ecd8", "1cc8ba", "0c8880"), "dusk": ("d4f4f0", "8fb4bc", "527884", "1c4450"),
    "slate": ("7a8290", "444a58", "2a2e3a", "14161e"), "amber": ("ffc070", "e08a34", "a45a1c", "4a240a"), "bronze": ("d8a07c", "8e5a4c", "5a3438", "20101a"), "steel": ("a6a8ba", "6c6e82", "454658", "14141e"),
}
# what glows: asleep, low, bright, brightest
GLOWS = {"vein": ("d8a07c", "c88c84", "a468f8", "f0dcff"), "seam": ("2f8a5c", "22b468", "4ce08c", "a8ffc4"), "edge": ("3c5c6c", "38ecd8", "8cfff0", "f0fffc"), "ember": ("a2502c", "f07020", "ffc04c", "fff4c8"), "core": ("2a8c8a", "38d4c8", "9cfff0", "ffffff"), "cyan": ("4a9a9c", "3cc8e0", "a8f6ff", "ffffff"),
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
    def __init__(self, length, half, both, flip=False, pad=PAD):
        self.pad = pad                                                                  # room before the point
        self.w, self.h, self.c = length + pad + 4, half * 2 + 1, half
        self.both, self.flip = both, flip
        self.px = np.zeros((self.h, self.w, 3))
        self.on = np.zeros((self.h, self.w), bool)
        self.line = np.zeros((self.h, self.w, 3))
        self.glow = np.full((self.h, self.w), "", dtype=object)
        self.edge = np.zeros((self.h, self.w), bool)                                    # the part the aura comes from

    def at(self, x, y):
        return x + self.pad, self.c + (-y if self.flip else y)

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
            u, v = X - self.pad, Y - self.c
            if x0 <= u <= x1 and (u + v * lean // 2) % step == 0 and abs(v) <= 7:
                self.px[Y, X] = rgb(MATS[mat][2])


def fire(open_):
    """All red metal. A long smooth cutting side, three fins swept back on the other, grey blades over gold scales between them. Open, its front parts like a
    beak, the fins lift, green light runs along the red, and the fire (flames()) roars out of the mouth and back between the fins."""
    b = Blade(109, 34, False, pad=78)
    o = 1.0 if open_ else 0.0
    up = lambda pts: [(x, y - o * 4.6 * max(0, 1 - x / 62)) for x, y in pts]            # the two jaws, hinged at the works
    dn = lambda pts: [(x, y + o * 4.2 * max(0, 1 - x / 62)) for x, y in pts]

    def fin(pts, k):
        """Open, a fin turns up about its root."""
        (rx, ry), a = pts[0], -math.radians(o * k)
        return [(rx + (x - rx) * math.cos(a) - (y - ry) * math.sin(a), ry + (x - rx) * math.sin(a) + (y - ry) * math.cos(a)) for x, y in pts]

    b.shape([(82, 0.2), (106, 0), (106, 3.8), (82, 3.8)], "gold")
    b.braid(85, 103, 3, "gold")
    b.shape([(79, 8.4), (90, 6.8), (98, 4), (104, 1.4), (105.6, 3.4), (98, 7.4), (90, 10), (80, 12)], "red")    # the guard round her hand
    b.shape([(95.6, 8), (99, 5.6), (103, 5.4), (98, 10.4)], "deep")
    b.shape([(101.6, -0.6), (105, -2.4), (109, -2), (107.6, 3), (103, 6.2), (104.6, 2.6)], "deep")
    b.shape([(27, 0) if open_ else (34, 0.6), (36, -2.6), (52, -4.6), (72, -5), (77, -2), (75, 2), (60, 4), (40, 3.6)], "gold")
    if open_:                                                                           # the scales
        for x in range(38, 74, 5):
            b.run([(x, 3.4), (x + 2, 1.6), (x, 0)], "gold", 2), b.run([(x + 2.4, -0.6), (x + 4.4, -2.2), (x + 2.4, -4)], "gold", 2)
    else:
        b.run([(40, 0.6), (56, -1.4), (72, -2)], "gold", 2)
    for pts, k in (([(68, -5), (73, -4), (79, -6.4), (89, -11), (77, -8.8)], 2), ([(57, -5), (62, -4.4), (69, -7), (80, -12), (67, -9.6)], 10),
                   ([(46, -4.4), (51, -4), (58, -7), (69, -12), (56, -9.2)], 18)):
        b.shape(fin(pts, k), "red", aura=True)
    b.shape(up([(-0.6, -0.8), (10, -2.9), (25, -6), (54, -10.6), (45, -4), (46, -1.4), (42, -0.8), (37, 0.2), (33, -1.8), (27, 0.3), (20, -0.6), (0, -0.2)]), "red", aura=True)
    b.run(up([(20, -3.4), (40, -5.6), (47, -6.4)]), "red", 0, "seam" if open_ else None)
    b.shape(dn([(-0.6, 0.2), (20, 0.2), (27, 1.5), (33, -0.4), (37, 1.4), (44, 2.2), (60, 2.7), (66, 3.6), (74, 6), (77.6, 12), (66, 11.8), (63.4, 10.4), (67, 9.8), (66, 8.4), (62, 8.6), (58, 10.6),
                (40, 8.8), (20, 5.6), (10, 3.4)]), "red", aura=True)
    b.run(dn([(14, 2.4), (30, 4.4)] if open_ else [(14, 2.4), (30, 4.4), (56, 6)]), "red", 0)                                # a long sheen, a groove beside the works
    b.run(dn([(10, 2.6), (20, 4.4), (40, 7.4), (57, 8.9), (61, 7), (67, 6.8), (73, 9.6)] if open_ else [(30, 5.4), (54, 7.4)]), "red", 0, "seam" if open_ else None)
    b.run(dn([(42, 4), (60, 5), (68, 7)]), "deep", 2)
    if not open_:
        b.run([(20, -0.2), (27, 1), (33, -1), (37, 0.8), (42, 0.6)], "gold", 1), b.run([(0, 0), (20, 0)], "deep", 2)
    for x in (37, 49, 61):                                                             # the grey blades over the works
        b.shape([(x, 3 - o * 3), (x + 8.6, -1 - o * 3), (x + 12.6, -1.6 - o * 3), (x + 7, 1.6 - o * 3)], "silver")
        b.run([(x + 8, 2.4 - o * 3), (x + 11, 1.4 - o * 3)], "deep", 1)
    if open_:
        b.run([(36, 0.4), (50, 1.4), (67, 2.4)], "gold", 2, "seam")                     # what feeds the fire, from the crystal to the mouth
    b.shape([(71, 5), (79, 4), (81, 7), (84.4, 14.4), (76, 10.4)], "deep")              # the horn over the guard
    b.run([(78, 8), (82, 12.4)], "teal", 1, "core")
    b.shape([(73, -4), (76.6, -4.6), (80, -2), (82.4, -2.4), (85.6, 0), (84.6, 4.8), (79, 5.6), (76, 4), (74.4, 0)], "red")
    b.run([(77, -2.6), (80, 1), (79, 4)], "deep", 2), b.run([(82, -1), (83, 3)], "deep", 2)
    b.light([(67, 1.6), (69, 1.6), (69, 0.6), (74.6, 0.4), (74.6, 4.4), (69, 4.4), (69, 3.4), (67, 3.4)], "core", "deep")
    b.fist, b.heart = (94, 2), 70
    return b


_NOISE = np.random.default_rng(11).random((8, 64, 64, 8))                                # (which, along, across, time)


def noise(which, a, c, t, la, lc, period, turns, steps=4):
    """Smooth noise from 0 to 1, streaked along the flow: a = along, c = across, la / lc = the size of its blobs. In one loop it runs `turns` periods
    along the flow and changes meanwhile, and ends as it began."""
    n = period // la
    p, q, r = (a / la - t * turns * n), c / lc + 20, t * steps
    out = 0.0
    P, Q, Z = np.floor(p), np.floor(q), math.floor(r)
    e = lambda f: f * f * (3 - 2 * f)
    fp, fq, fr = e(p - P), e(q - Q), e(r - Z)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                g = _NOISE[which, (P + i).astype(int) % n, (Q + j).astype(int) % 64, (Z + k) % steps]
                out = out + g * (fp if i else 1 - fp) * (fq if j else 1 - fq) * (fr if k else 1 - fr)
    return out


FIRE = ("b8300a", "ec5a10", "ff8a1c", "ffc030", "fff060", "b8f448", "5ce45c", "98fc84")      # red, orange-red, orange, amber, yellow, lime, and the green at its heart


def flames(b, t, power, u, yy):
    """The fire itself: how hot every pixel is (0 = none, else 1 to 8 = a tone of FIRE), and the same for what
    licks over the metal. Three streams of the same torn, running noise: out of the mouth far
    past the point, along both edges, and back out between the fins."""
    v = (yy - b.c).astype(float)
    hot, over = np.zeros(u.shape), np.zeros(u.shape)

    def stream(along, across, width, tear, heat, seed, la=12, lc=2.6):
        """across = away from its middle, width = half of it there, tear = how ragged, heat = how hot its middle is."""
        big = noise(seed, along, across, t, la * 2, lc * 2.2, la * 12, 1)
        mid = noise(seed + 1, along, across + 3 * (big - 0.5), t, la, lc, la * 8, 1)
        fine = noise(seed + 2, along, across, t, 5, 1.5, 90, 1, 6)
        n = (0.5 * big + 0.75 * mid + 0.4 * fine) / 1.65
        with np.errstate(divide="ignore", invalid="ignore"):
            i = 1 - np.abs(across) / np.maximum(width, 0.01) + tear * (n - 0.52) * 3.4
        i = np.where(width > 0.3, i, -1)
        k = np.where(i > 0, 1 + np.floor(np.clip(i * 1.15, 0, 1) * heat + 0.8 * (n - 0.45)), 0)
        np.maximum(hot, np.where(i > 0, np.clip(k, 1, 8), 0), out=hot)

    # out of the mouth: 38 = deep in the jaws, it ends about 72 px before the point
    a = 38 - u
    far = np.clip(-u / 72, 0, 1)                                                        # 0 at the point, 1 at the fire's end
    bend = far * (3.4 * np.sin((a / 62 - t) * math.tau) + 1.2 * np.sin((a / 31 - 2 * t + 0.3) * math.tau)) - 3 * far ** 2
    reach = 1 + 0.10 * math.sin(t * math.tau) + 0.05 * math.sin(2 * t * math.tau + 1)
    w = np.where(u > 4, 9.0, (9 + 4.5 * np.clip((4 - u) / 16, 0, 1)) * np.clip(1 - far / min(1, 0.92 * reach), 0, 1) ** 0.9) * np.clip(a / 8, 0, 1) * power
    stream(a, v - bend, w, 0.42 + 0.62 * far, np.interp(far, (0, 0.3, 0.55, 1), (8.6, 7.6, 5.4, 2.6)), 0, 14, 2.3)

    # along the edges, toward the point: the bare blade's outline is the middle, so half of it shows
    for side, seed in ((-1, 3), (1, 4)):
        edge = b.edge.copy()
        edge[:, u[0] > (52 if side < 0 else 74)] = False
        edge[b.c:] &= side > 0                                                          # (each jaw its own side)
        edge[:b.c + 1] &= side < 0
        some = edge.any(0)
        rim = np.where(some, edge.argmax(0) if side < 0 else b.h - 1 - edge[::-1].argmax(0), 0).astype(float)
        first = int(np.argmax(some))
        last = b.w - 1 - int(np.argmax(some[::-1]))
        rim[:first], rim[last:] = rim[first], rim[last]
        d = (yy - rim) * side
        end = 54 if side < 0 else 73
        w = np.where((u > -10) & (u < end), 3.4, 0) * np.clip((u + 10) / 10, 0, 1) * np.clip((end - u) / 14, 0, 1) ** 0.6 * power
        stream(a, np.where(d > -1, d, 99), w, 0.5, 3.4, seed, 10, 2.2)                  # a low bed of fire, and out of it
        rnd = np.random.default_rng(20 + seed)
        count = 11
        for k in range(count):                                                          # the tongues: each is born on the edge, rears up, curls over and tears off
            life = (t + (k * 0.618) % 1) % 1
            root = (k + rnd.uniform(0.1, 0.9)) / count * (end + 4) + 6 - rnd.uniform(16, 26) * life
            tall = rnd.choice((8, 10, 12, 15)) * math.sin(math.pi * min(1, life * 1.1 + 0.05)) ** 0.8 * min(1, (end + 4 - root) / 12) * min(1, (root + 14) / 14) * power
            fat, lean, curl = rnd.uniform(4.5, 7.5), rnd.uniform(0.9, 1.5), rnd.uniform(2, 5) * math.sin((life + rnd.random()) * math.tau)
            if tall < 1.5:
                continue
            e = np.clip(d / tall, 0, 1)
            mid = root - lean * np.maximum(d, 0) - curl * np.sin(e * math.pi) - 5 * e ** 3
            half = fat * (1 - e ** 1.3) ** 0.9 * (1 + 0.25 * np.sin((e * 1.3 - 2 * t + k * 0.3) * math.tau)) * (1 - 0.35 * life)
            half = np.where(d < 0, half * 0.7 * np.clip(1 + d / 3.0, 0, 1), half)              # below the edge it wraps round the metal
            i = np.where((d > -3.4) & (d <= tall), 1 - np.abs(u - mid) / np.maximum(half, 0.01), -1)
            tone = np.where(i > 0, np.clip(1 + np.floor(np.clip(i * 1.5, 0, 1) * 2.2 + 2.4 * (1 - e) - 1.0 * life + 0.8 * (noise(5, u, v, t, 6, 3, 96, 1) - 0.5)), 1, 5), 0)
            np.maximum(hot, np.where(d > 0, tone, 0), out=hot)
            np.maximum(over, np.where(d <= 1.5, tone, 0), out=over)

    # back between the fins: narrow at the root, fanning up and back
    for k, (x0, y0, long, lean) in enumerate(((50, -7, 38, 0.46), (59, -6.4, 34, 0.38), (68, -6.4, 25, 0.3))):
        a2 = u - x0
        f = np.clip(a2 / long, 0, 1)
        mid = y0 - lean * a2 + 0.9 * f * np.sin((a2 / 24 - t + k / 3) * math.tau)
        w = 4.6 * np.clip(a2 / 5, 0, 1) * np.clip(1 - f, 0, 1) ** 0.6 * (a2 > 0) * power
        stream(a2 + 17 * k, v - mid, w, 0.3 + 0.55 * f, 7.6 - 5.0 * f, 1 + k, 9, 2.0)

    # scraps torn off, flying on and burning out
    rnd = np.random.default_rng(5)
    for i in range(30):
        life = (t + rnd.random()) % 1
        x0, side, run, out, ln = rnd.uniform(-46, 30), rnd.choice((-1, 1)), rnd.uniform(20, 40), rnd.uniform(1, 6), rnd.integers(3, 10)
        X, Y = x0 - run * life, side * (9.5 * (1 - max(0, -x0) / 90) + out * life) + rnd.uniform(-1, 1)
        for j in range(int(round(ln * (1 - life * 0.8)))):
            px, py = int(round(X + b.pad + j)), int(round(Y + b.c + side * -0.22 * j))
            if 0.08 < life < 0.9 and 0 <= px < b.w and 0 <= py < b.h and power > 0.6:
                hot[py, px] = max(hot[py, px], 3 if life < 0.5 else 2)
    return hot, over


ENERGY = ("14d890", "22e8cc", "5cf8ea", "a4fff6", "ffffff")                                 # green at its feathered rim, turquoise, white down the middle


def energy(b, t, power, u, yy):
    """The light round the slim blade, as levels of ENERGY: a straight beam that wraps the blade and runs as far again past the point, combed into fine
    streaks at its rim, which breaks up into grains; and a short spear of light off every spike."""
    v = (yy - b.c).astype(float)
    x = u[0]
    w = np.interp(x, (-76, -66, -48, -20, 0, 30, 52, 62, 70), (0, 3.6, 8.4, 9.8, 10, 11.8, 14.4, 12, 0)) * power
    comb = noise(0, -u, v, t, 14, 1.4, 112, 1)                                          # long thin streaks, running to the point
    grain = noise(2, -u, v, t, 3, 1.0, 96, 1, 6)
    swell = 0.5 + 0.5 * np.sin(((-x) / 48 - t) * math.tau)
    i = 1 - np.abs(v) / np.maximum(w, 0.01) + 0.62 * (comb - 0.5) + 0.5 * (grain - 0.5)
    i = np.where((w > 0.4) & (np.abs(v) < w + 4), i, -1)
    hot = np.where(i > 0, 1 + np.floor(np.clip(0.55 * (i > 0.16) + i * 2.3, 0, 2.99)), 0)
    thin = np.clip((x + 76) / 40, 0, 1)
    hot = np.where((hot > 0) & (x < 4) & (np.abs(v) < (1.7 + 0.9 * swell) * thin + 1.4 * (comb - 0.5)), 4, hot)
    hot = np.where((hot > 0) & (x < 4) & (np.abs(v) < 0.6 + 1.0 * (thin > 0.55)), 5, hot)
    for k, ((x0, y0), (x1, y1)) in enumerate((((78, 9), (83, 16.6)), ((76, 14), (82.6, 20.4)), ((66, 14), (73, 18.4)))):      # the spears
        n = math.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) / n, (y1 - y0) / n
        long = n + 5 + 2.5 * math.sin((t + k / 3) * math.tau)
        for s in (-1, 1):
            a = (u - x0) * dx + (v * s - y0) * dy
            c = np.abs(-(u - x0) * dy + (v * s - y0) * dx)
            q = 1 - c / np.maximum(2.6 * (1 - a / long), 0.01) + 0.5 * (grain - 0.5)
            np.maximum(hot, np.where((a > 0) & (a < long) & (q > 0), 2 + np.clip(np.floor(q * 2), 0, 1), 0), out=hot)
    rnd = np.random.default_rng(9)                                                      # grains that come loose and drift off
    for k in range(46):
        life = (t + rnd.random()) % 1
        x0, side, run, out = rnd.uniform(-62, 58), rnd.choice((-1, 1)), rnd.uniform(4, 16), rnd.uniform(1, 5)
        X, Y = x0 - run * life, side * (np.interp(x0, x, w) - 1 + out * life)
        px, py = int(round(X + b.pad)), int(round(Y + b.c))
        if life < 0.85 and power > 0.6 and 0 <= px < b.w and 0 <= py < b.h:
            hot[py, px] = max(hot[py, px], 3 if life < 0.4 else 2)
    return hot


GLEAM = ("44dc84", "7cf4a8", "b0ffce", "e4fff0", "ffffff")                                  # from its green breath of a rim to white


def gleam(b, t, power, u, yy):
    """The light round the open blade, as levels of GLEAM: pure light, no edge and no surface. It pours out from behind the panels and out of the mouth in
    long fine streams that draw together to a point as far again past the sword's own; its rim frays and fades. A smaller flare on each front wing."""
    v = (yy - b.c).astype(float)
    hot = np.zeros(u.shape)

    def flare(along, across, long, width, seed, bright):
        """along = from its root (0) to its point (long); the streams keep their place in the narrowing width, so they run together."""
        w = np.maximum(width * power, 0.01)
        r = np.abs(across) / w
        lane = across / w * 7
        thread = noise(seed, -along, lane, t, 16, 0.9, 112, 1)
        fine = noise(seed + 1, -along, lane, t, 7, 0.6, 112, 1, 6)
        fray = noise(seed + 2, -along, across, t, 5, 1.3, 90, 1, 6)
        i = 1.12 - r + 0.95 * (thread - 0.5) + 0.45 * (fine - 0.5) + 0.5 * (fray - 0.5) * np.clip(r, 0.3, 1)
        k = np.floor(np.clip(i * bright, 0, 1) * 4.99) + (i > 0.05)
        np.maximum(hot, np.where((along > -1) & (along < long) & (r < 1.5) & (i > 0.05), np.clip(k, 1, 5), 0), out=hot)

    tip = -76 + 2.5 * math.sin(t * math.tau) + 1.5 * math.sin(2 * t * math.tau + 1)
    x = u
    bright = np.interp(x, (-76, -45, -14, 4, 30, 60), (0.5, 0.66, 0.9, 1.12, 0.78, 0.6))         # whitest in the mouth
    flare(62 - x, v, 62 - tip, np.interp(x, (tip, -2, 50, 62), (0.5, 11.4, 15.6, 3)), 0, bright)
    for s in (-1, 1):                                                                   # the flares on the wings
        (x0, y0), (x1, y1) = (65, 6), (52.4, 30 + 1.5 * math.sin((t + 0.2 * s) * math.tau))
        n = math.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) / n, (y1 - y0) / n
        a = (u - x0) * dx + (v * s - y0) * dy
        flare(a, -(u - x0) * dy + (v * s - y0) * dx, n, 6.4 * np.clip(1 - a / n, 0, 1) ** 0.8 * np.clip((a + 2) / 6, 0, 1), 3, 0.95)
    return hot


def light(open_):
    """White panels between gold rails, a gold wedge with a teal star, a dark joint, two pairs of wings. Open, the two halves part, the front wings swing
    forward, the orange core shows and a long blade of light pours out round it all (gleam())."""
    b = Blade(113, 32, True, pad=78)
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
    """Slim and silver between dark edges: a dark V over the silver, three pairs of dark spikes swept back, an open loop behind the crystal. Awake, the
    dark edges and spikes are solid turquoise light (never outlines), the silver darkens against it, and a feathered beam wraps it (energy())."""
    b = Blade(113, 28, True, pad=78)
    dark_, pale = ("crystal", "dusk") if open_ else ("navy", "silver")
    b.shape([(94, 4.8), (100, 3.8), (102, 2), (97, 1.6)], dark_)
    b.shape([(81, 1.4), (97, 1.4), (103, 3.7), (113, 0), (81, 0)], "silver")
    b.run([(84, 0), (97, 0), (104, 0)], "mint", 1), b.run([(100, 1.6), (108, 0.8)], "silver", 2)
    b.shape([(72, 8), (77, 7.2), (83, 2.2), (86, 1.4), (86, 0), (82.4, 0), (79, 4), (74, 5.8)], "mint")      # the loop; one sees through it
    edges = []
    for pts, mid in (([(68, 3.4), (74, 4.6), (78.4, 8.4), (83, 16.6), (75, 10.6), (71, 7)], [(73, 6.4), (77, 9.4), (81, 14)]),
                     ([(65, 8), (70, 12), (76, 16), (82.6, 20.4), (76, 11.6), (71, 8.6)], [(70, 10.4), (75, 13.4), (80, 17.6)]),
                     ([(55, 7.4), (57, 12), (64, 14.6), (73, 18.4), (66.6, 11.4), (61, 8)], [(59, 10.6), (64, 12.6), (70, 16)])):
        b.shape(pts, dark_)
        edges.append(mid)
    b.shape([(49, 6.4), (54, 7.8), (60, 7.6), (66, 11), (68.6, 8.4), (74, 7), (72, 4.6), (62, 5)], pale)
    b.run([(55, 6.6), (62, 6.8), (67, 8.4)], pale, 2)
    b.shape([(-0.6, 0), (8, 3), (16, 5), (30, 6.4), (44, 9), (55, 11.6), (50, 7.4), (47, 4.6), (30, 4), (30, 0)], dark_, aura=True)
    edges += [[(3, 1), (9, 2.4), (16, 4.2), (30, 5.4), (46, 7.8)]]
    b.shape([(6, 0), (11, 1.9), (17, 3.4), (25, 4.2), (35, 4.4), (43, 3), (36, 0)], pale)
    b.run([(19, 1.8), (26, 2.4), (35, 2.2)], pale, 2), b.run([(20, 0), (31, 0)], pale, 2)
    b.shape([(31, 0), (38, 2.2), (45, 4), (61, 7), (63, 5), (50, 2), (41, 0)], dark_)
    edges += [[(35, 0.6), (44, 2.6), (58, 5.4)]]
    b.shape([(39.6, 0), (50, 1.7), (57, 3.7), (65, 5.2), (75, 4.8), (71, 1.8), (71, 0)], pale)
    b.run([(48, 0), (64, 0)], pale, 2), b.run([(54, 1.8), (62, 2.4), (72, 3.6)], pale, 2)
    for p in edges:
        b.run(p, dark_, 0, "edge" if open_ else None)
    b.light([(12, 0), (14.6, 1.5), (17.4, 0)], "core")
    b.shape([(65, 0), (66, 1.7), (73, 2.4), (76, 1), (76, 0)], "mint")
    b.light([(66.6, 0), (67.6, 1.3), (73.6, 1.3), (73.6, 0)], "core", dark_)
    if open_:                                                                           # light in the turns of the loop and the grip
        for x, y in ((74, 6.8), (77, 5.8), (79.6, 3.4), (82.4, 1), (86, 0), (89, 0), (92, 0), (95, 0)):
            b.run([(x, y), (x + 0.6, y)], "mint", 0, "core")
    b.fist, b.heart = (90, 0), 70
    return b


GLOOM = (("170c48", "30107c"), ("2c18b4", "4a18ac"), ("3f26e4", "6a20d8"), ("6a40fa", "9c38f0"), ("ae74ff", "cc6cff"), ("ecccff", "f4c4ff"))
#        its tones from black smoke to a lavender flare: near the blade, and at the plume's far end


def gloom(b, t, power, u, yy):
    """The dark one's plume, as levels of GLOOM: heavy smoke that wells up behind the blade and between its prongs, churns far past the point and tears
    into rags there; threads of violet light twist in it. Coils of it wind round the metal and creep over its edges (over = what lies in front)."""
    v = (yy - b.c).astype(float)
    a = 58 - u
    far = np.clip(-u / 76, 0, 1)
    roll = noise(0, a, v, t, 14, 7, 56, 1)                                              # big slow billows push everything about
    push = noise(1, a, v, t, 12, 6, 60, 1)
    v2 = v + (roll - 0.5) * (8 + 9 * far) - 2.2 * np.sin((a / 56 - t) * math.tau) * (0.3 + far)
    a2 = a + (push - 0.5) * 16
    puff = noise(2, a2, v2, t, 10, 4.4, 60, 1)
    fine = noise(3, a2, v2, t, 6, 2.0, 60, 1)
    curl = noise(4, a2, v2, t, 15, 4.2, 60, 1)
    surge = 1 + 0.12 * math.sin(t * math.tau) + 0.06 * math.sin(2 * t * math.tau + 2)
    x = u[0]
    some = b.edge.any(0) & (x < 62)                                                     # the blade's own outline, evened out: the smoke hugs it
    top = np.interp(x, x[some], b.edge.argmax(0)[some] - b.c)
    low = np.interp(x, x[some], b.h - 1 - b.edge[::-1].argmax(0)[some] - b.c)
    even = lambda q: np.convolve(np.pad(q, 6, "edge"), np.ones(13) / 13, "valid")
    top, low = even(top), even(low)
    middle, girth = (top + low) / 2, (low - top) / 2
    near = np.clip((x + 14) / 20, 0, 1)                                                 # 1 along the metal, 0 out past the point
    w = np.interp(x, (-78 * min(1, 0.95 * surge), -56, -26, 0, 70), (0, 5.6, 12.5, 13.5, 13.5)) * (1 - near) + (girth + 5.5) * near
    w = w * np.clip((66 - x) / 12, 0, 1) ** 0.5 * power
    v2 = v2 - middle * near
    n = 0.62 * puff + 0.38 * fine
    with np.errstate(divide="ignore", invalid="ignore"):
        i = 1 - np.abs(v2 - 1.0) / np.maximum(w, 0.01) + (n - 0.5) * (1.3 + 0.7 * far)
    i = np.where(w > 0.5, i, -1)
    k = np.where(i > 0, 1 + (i > 0.13) + (i > 0.36) + 0.0, 0)
    vein = np.abs(curl - 0.5)                                                           # where the churning folds: threads of light
    k = np.where((i > 0.34) & (vein < 0.075), 4, k)
    k = np.where((i > 0.5) & (vein < 0.034), 5, k)
    k = np.where((i > 0.3) & (n < 0.33), 2, k)                                          # and deep hollows
    heat = 1 - np.hypot((u + 13) / 21, (v2 - 0.5) / 4.6) + 0.9 * (fine - 0.5)           # the flare off the point
    k = np.where((i > 0) & (heat > 0.12), np.maximum(k, 4), k)
    k = np.where((i > 0) & (heat > 0.42), np.maximum(k, 5), k)
    k = np.where((i > 0) & (heat > 0.72), 6, k)
    rnd = np.random.default_rng(3)                                                      # rags torn off, and motes
    for _ in range(26):
        life = (t + rnd.random()) % 1
        x0, side, run, out = rnd.uniform(-58, 40), rnd.choice((-1, 1)), rnd.uniform(10, 26), rnd.uniform(2, 7)
        X, Y = x0 - run * life, side * (np.interp(x0, (-76, -26, 40), (3, 12, 14)) + out * life)
        for j in range(int(round(rnd.integers(1, 5) * (1 - 0.7 * life)))):
            px, py = int(round(X + b.pad + j)), int(round(Y + b.c - side * 0.4 * j))
            if life < 0.88 and power > 0.6 and 0 <= px < b.w and 0 <= py < b.h:
                k[py, px] = max(k[py, px], 4 if life < 0.45 else 3)
    over = np.zeros(u.shape)
    metal = b.on | around(b.on)
    lick = noise(5, a2, v + 0.35 * a, t, 7, 2.4, 56, 1)
    for period, start in ((74, 0.0), (47, 0.45)):                                       # the coils: in front on the way down, behind on the way back up
        turn = ((a + 22 * (push - 0.5) + 10 * (roll - 0.5)) / period - t + start) * math.tau
        reach = girth + 4.5
        ring = reach * np.sin(turn) + 5 * (roll - 0.5)
        thick = (1.2 + 7.5 * np.clip(puff - 0.22, 0, 1)) * np.clip((66 - u) / 10, 0, 1) * np.clip((u + 16) / 12, 0, 1) * power
        d = np.abs(v - middle - ring) / np.sqrt(1 + (reach * np.cos(turn) * math.tau / period) ** 2)
        c = 1 - d / np.maximum(thick, 0.01) + 1.5 * (lick - 0.5) + 0.7 * (fine - 0.5)
        tone = np.where((c > 0) & (thick > 0.8) & (d < thick * 1.8), 2 + (c > 0.2) + (c > 0.55) + (c > 0.95), 0)
        front = np.cos(turn) > -0.12
        np.maximum(over, np.where(front & metal, tone, 0), out=over)
        k = np.where(~metal, np.maximum(k, np.where(front, tone, np.minimum(tone, 3))), k)
    rim = np.clip(soft(~metal, 1) * 2, 0, 1) * (u < 60) * (u > -4) * power                  # and it creeps in over the edges
    creep = rim + 1.5 * (puff - 0.5) + 1.2 * (lick - 0.5)
    np.maximum(over, np.where(metal & (rim > 0.2) & (creep > 0.7), 2 + (creep > 0.9) + (creep > 1.2), 0), out=over)
    return k, over, far


def dark(open_):
    """The counter to the other three: a black blade split in two round a bronze core, two crescents one side, a fan of bronze blades the other, a wheel with a violet crystal."""
    b = Blade(114, 34, False, flip=True, pad=78)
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
    b.run([(29, 7.4), (31.6, 6.8), (32, 8.6), (31, 9.4)], "bronze", 0, "vein")
    for x in (38, 43, 48):
        b.run([(x, 7.8), (x + 1.6, 6.2)], "bronze", 0, "vein")
    b.shape([(-1, 0), (8, -5), (16, -8.4), (24, -9.4), (32, -8.8), (40, -7.4), (48, -7.2), (52, -8.4), (54.8, -10.4), (56.6, -7.8), (62, -7), (66, -3), (60, -1.4), (34, -1.4), (28, -0.8),
             (26, 0.6), (23, -0.8), (14, -0.8), (11, 3), (7, -0.2)], "black", "dark", aura=True)
    b.run([(9, -4.4), (16, -6.8), (24, -7.8), (32, -7.2), (42, -5.8), (54, -6.6)], "steel", 2)
    b.run([(8, -2), (13, -2.6), (17, -4.4), (22, -6), (27, -5.4), (25, -4)], "bronze", 0, "vein"), b.run([(14, -2), (19, -3), (24, -3), (30, -4.4)], "bronze", 1, "vein")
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
    u = (xx - b.pad).astype(float)
    out = np.zeros((b.h, b.w, 4))

    def lay(m, colour, alpha):
        colour, a = np.broadcast_to(colour, out[..., :3].shape), np.where(m, np.broadcast_to(np.asarray(alpha, float), m.shape) / 255, 0)[..., None]
        old = out[..., 3:] / 255
        now = a + old * (1 - a)
        out[..., :3] = np.where(now > 0, (colour * a + out[..., :3] * old * (1 - a)) / np.maximum(now, 1e-6), 0)
        out[..., 3:] = now * 255

    if power > 0:
        hot = aura(id_, b, t, power, u, yy, lay)
    lay(around(b.on), _line(b), 255)
    lay(b.on, b.px, 255)
    if power <= 0:
        return np.round(out).astype(np.uint8)
    def front():
        """What burns lights the metal beside it, and some of it lies in front."""
        fire_ = id_ == "w_core_fire"
        lay(b.on | around(b.on), rgb("ff7a20" if fire_ else "5a34ff"), (95 if fire_ else 80) * np.clip(soft((hot[0] > 2) & ~b.on, 2) * 1.3 - 0.15, 0, 1) * power)
        for k, c in enumerate(FIRE if fire_ else [q[0] for q in GLOOM]):
            lay((hot[1] == k + 1) & (b.on | around(b.on)), rgb(c), ((150, 200, 235, 250, 250, 255, 255, 255) if fire_ else (150, 190, 215, 235, 245, 255))[k] * power)

    dark_ = id_ == "w_core_dark"
    if hot is not None and not dark_:
        front()
    # the light runs from the crystal outward: a slow wave along the energy lines, and it falls on what is beside them
    wave = 0.5 + 0.5 * np.sin((np.abs(u - b.heart) / 26 - t) * math.tau)
    if dark_:                                                                           # the dark one's run with its smoke: bright heads with a tail, off the wheel to the point
        run = (np.abs(u - b.heart) + 0.5 * np.abs(yy - b.c)) / 52
        wave = np.maximum(((run - t) % 1) ** 2.2, 0.8 * ((run - t + 0.55) % 1) ** 3)
        calm = 0.56 + 0.07 * np.sin((np.hypot(u - b.heart, yy - b.c) / 40 - t) * math.tau)   # wheel, crescents, crystal and pommel are too short for that: it would
        wave = np.where(u > 64, calm + 0.2 * (b.glow == "violet"), wave)                       # only blink there, so they glow steadily and barely breathe
    for name in sorted(set(b.glow[b.glow != ""])):
        m = b.glow == name
        ramp = [rgb(c) for c in GLOWS[name]]
        spill = np.clip(soft(m, 2) * 1.5, 0, 0.5) * (0.7 + 0.3 * wave) * power
        lay(b.on & ~m, ramp[1], 255 * spill)
        k = (wave if dark_ else 0.35 + 0.65 * wave)[..., None]
        col = np.where(k < 0.7, ramp[1] + (ramp[2] - ramp[1]) * (k / 0.7), ramp[2] + (ramp[3] - ramp[2]) * ((k - 0.7) / 0.3))
        lay(m, col, 255 * min(1, power))
    if dark_:
        front()
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def _line(b):
    """The outline: the line colour of the plate beside it."""
    out = np.zeros_like(b.px)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near = np.roll(b.on, (dy, dx), (0, 1))
        out[near] = np.roll(b.line, (dy, dx), (0, 1))[near]
    return out


def aura(id_, b, t, power, u, yy, lay):
    """What comes off the blade: fire (flames()), flowing light (gleam()), a combed beam (energy()), dark smoke (gloom())."""
    if id_ == "w_core_fire":
        hot, over = flames(b, t, power, u, yy)
        near = np.clip(soft(hot > 0, 4) * 1.2, 0, 1)
        lay((hot == 0) & (near > 0.06), rgb("ff5a14"), 90 * near * power)
        for k, c in enumerate(FIRE):
            lay(hot == k + 1, rgb(c), (215, 240, 255, 255, 255, 255, 255, 255)[k])
        return hot, over
    elif id_ == "w_core_light":
        hot = gleam(b, t, power, u, yy)
        near = np.clip(soft(hot > 0, 4) * 1.2, 0, 1)
        lay((hot == 0) & (near > 0.05), rgb("6cf0a8"), 95 * near * power)
        for k, c in enumerate(GLEAM):
            lay(hot == k + 1, rgb(c), (115, 170, 210, 235, 252)[k])
    elif id_ == "w_core_true":
        hot = energy(b, t, power, u, yy)
        near = np.clip(soft((hot > 0) | b.on & (u < 84), 4) * 1.25, 0, 1)
        lay((hot == 0) & (near > 0.05), rgb("10e09a"), 120 * near * power)
        for k, c in enumerate(ENERGY):
            lay(hot == k + 1, rgb(c), (150, 200, 225, 245, 255)[k])
    else:
        hot, over, far = gloom(b, t, power, u, yy)
        near = np.clip(soft(hot > 0, 4) * 1.2, 0, 1)
        lay((hot == 0) & (near > 0.05), rgb("4420e0"), 100 * near * power)
        f = np.clip(far * 1.5 - 0.25, 0, 1)[..., None]
        for k, (c, end) in enumerate(GLOOM):
            lay(hot == k + 1, rgb(c) * (1 - f) + rgb(end) * f, (185, 205, 220, 235, 245, 255)[k])
        return hot, over


if __name__ == "__main__":
    k = 4
    o = Image.new("RGBA", (194 * k * 2, 70 * k * 4), (60, 66, 84, 255))
    for i, id_ in enumerate(BLADES):
        for j, p in enumerate((0, 1)):
            im = Image.fromarray(frame(id_, 2, p), "RGBA")
            o.alpha_composite(im.resize((im.width * k, im.height * k), 0), ((j * 194 + 78 - made(id_).pad) * k, i * 70 * k))
    o.convert("RGB").save(sys.argv[1])
