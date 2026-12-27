"""Review sheet of wish dragons (original designs): a long serpent with crossing coils, plated belly, back fins, clawed
arms and a horned head, in several colours and shapes. The one picked goes into lily_dragon.py's place.
Usage: python -I lily_dragon_designs.py <out_dir>   -> dragons.png (all, labelled) and dragon_<key>.png (art size 192 x 160)
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

W, H = 192, 160
LIGHT = np.array([-0.5, -0.75])


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def pal(line, *tones):
    return [rgb(line)] + [rgb(t) for t in tones]


def catmull(pts, step=0.6):
    """A smooth path through (x, y, z) points; z = which coil lies over which."""
    p = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = (np.array(q, float) for q in p[i - 1:i + 3])
        n = max(2, int(np.linalg.norm((c - b)[:2]) / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(np.array(pts[-1], float))
    return np.array(out)


class Body:
    def __init__(self, path, thick, belly_side, look):
        self.s = catmull(path)
        xy = self.s[:, :2]
        d = np.gradient(xy, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        self.dir, self.nor = d, np.stack([-d[:, 1], d[:, 0]], 1)
        self.arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
        t = self.arc / self.arc[-1]
        self.r = 1.0 + (thick - 1.0) * np.clip(t / 0.45, 0, 1) ** 0.8 - thick * 0.18 * np.clip((t - 0.85) / 0.15, 0, 1)
        self.belly, self.look = belly_side, look

    def paint(self, im):
        n = len(self.s)
        z = np.full((H, W), -1e9)
        at = np.full((H, W), -1)
        dist = np.full((H, W), 9.0)
        yy, xx = np.mgrid[0:H, 0:W]
        for i in np.argsort(self.s[:, 2], kind="stable"):
            cx, cy, cz = self.s[i]
            r = self.r[i]
            x0, x1, y0, y1 = max(0, int(cx - r - 1)), min(W, int(cx + r + 2)), max(0, int(cy - r - 1)), min(H, int(cy + r + 2))
            if x0 >= x1 or y0 >= y1:
                continue
            d = np.hypot(xx[y0:y1, x0:x1] - cx, yy[y0:y1, x0:x1] - cy) / r
            old = at[y0:y1, x0:x1]
            same = (old >= 0) & (np.abs(self.arc[old] - self.arc[i]) < 2.6 * r)
            take = (d <= 1.0) & np.where(same, d < dist[y0:y1, x0:x1], cz >= z[y0:y1, x0:x1])
            at[y0:y1, x0:x1][take] = i
            dist[y0:y1, x0:x1][take] = d[take]
            z[y0:y1, x0:x1][take] = cz
        L = LIGHT / np.linalg.norm(LIGHT)
        px = im.load()
        k = self.look
        for y in range(H):
            for x in range(W):
                i = at[y, x]
                if i < 0:
                    continue
                r = self.r[i]
                off = np.array([x, y]) - self.s[i, :2]
                v = float(off @ self.nor[i]) / r                      # -1 .. 1 across the body
                light = float(off @ L) / r
                tone = 3 if light > 0.38 else 2 if light > -0.25 else 1
                along = self.arc[i]
                if v * self.belly > 0.1 and r > 2.2:                  # the belly: plates with a seam between them
                    colours = k["belly"]
                    tone = 1 if (along + abs(v) * 2.5) % 6.0 < 1.1 else max(tone, 2)
                    if v * self.belly < 0.1 + 1.8 / r:                # the stripe where hide meets belly
                        px[x, y] = k["stripe"]
                        continue
                else:
                    colours = k["hide"]
                    row = math.floor((v * r + 40) / 3.0)
                    u = (along + (row % 2) * 2.5) % 5.0
                    w = (v * r + 40) % 3.0
                    if r > 3.5 and abs(v) < 0.8 and w < 1.0 and 1.0 < u < 3.6:      # rows of small scales
                        tone = max(1, tone - 1)
                px[x, y] = colours[tone]
        # outlines: against the sky and against a coil further back
        for y in range(H):
            for x in range(W):
                i = at[y, x]
                if i < 0:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    a, b = x + dx, y + dy
                    j = at[b, a] if 0 <= a < W and 0 <= b < H else -1
                    if j < 0 or (abs(self.arc[j] - self.arc[i]) > 2.6 * self.r[i] and z[y, x] >= z[b, a]):
                        px[x, y] = k["hide"][0]
                        break

    def fins(self, d, every=7.0, height=5.0):
        nxt = 14.0
        for i in range(len(self.s)):
            if self.arc[i] < nxt or self.r[i] < 2.5:
                continue
            nxt = self.arc[i] + every
            c, t, out = self.s[i, :2], self.dir[i], -self.belly * self.nor[i]
            base = c + out * (self.r[i] - 1.5)
            h = height * min(1.0, self.r[i] / 7.0)
            tip = base + out * (h + 1.5) - t * h * 0.8
            d.polygon([tuple(base - t * 3.5), tuple(tip), tuple(base + t * 3.5)], fill=self.look["fin"], outline=self.look["hide"][0])


def outline(im, colour):
    a = np.array(im)
    on = a[..., 3] > 0
    near = np.zeros_like(on)
    near[1:] |= on[:-1]
    near[:-1] |= on[1:]
    near[:, 1:] |= on[:, :-1]
    near[:, :-1] |= on[:, 1:]
    a[near & ~on] = colour
    return Image.fromarray(a)


def stroke(d, pts, colour, widths):
    p = catmull([(x, y, 0) for x, y in pts], 0.5)
    for i, (x, y, _) in enumerate(p):
        t = i / (len(p) - 1)
        r = (widths[0] + (widths[1] - widths[0]) * t) / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=colour)


def layer():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def horns(d, kind, k, base, side):
    """One horn or antler from 'base', to the side given (-1 left, 1 right)."""
    x, y = base
    P = lambda pts: [(x + side * a, y + b) for a, b in pts]
    if kind == "antler":
        stroke(d, P([(0, 0), (6, -8), (9, -17), (14, -23)]), k["horn"][2], (5, 2))
        stroke(d, P([(7, -11), (15, -13), (19, -18)]), k["horn"][2], (3, 1.5))
        stroke(d, P([(9, -18), (7, -26)]), k["horn"][2], (3, 1.5))
        stroke(d, P([(1, -1), (6, -9), (9, -17)]), k["horn"][3], (1.5, 1))
    elif kind == "ridged":                                           # swept-back ridged horns, like hers
        path = [(0, 0), (8, -9), (19, -14), (30, -13)]
        stroke(d, P(path), k["horn"][2], (7, 1.5))
        stroke(d, P(path), k["horn"][3], (2, 1))
        for a, b in ((4, -4), (9, -9), (14, -12), (20, -13)):
            d.line(P([(a - 1, b - 3), (a + 2, b + 2)]), fill=k["horn"][1])
    else:                                                            # crescent
        d.polygon(P([(-2, 1), (7, -6), (13, -18), (11, -27), (18, -17), (16, -6), (6, 4)]), fill=k["horn"][2])
        d.line(P([(5, -3), (13, -13), (13, -23)]), fill=k["horn"][3], width=2)


def lock(d, k, root, tip, col, width=9):
    """A lock of mane: thick at the root, bending, its end curling up."""
    (x0, y0), (x1, y1) = root, tip
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2 + 5
    stroke(d, [(x0, y0), (mx, my), (x1, y1 + 1), (x1 + (x1 - x0) * 0.08, y1 - 5)], col, (width, 1))
    stroke(d, [(x0, y0 - 1), (mx, my - 2), (x1, y1)], k["mane"][3], (1.5, 1))


def head_front(k, horn, mouth_open=True):
    """Facing the viewer, lowered a little, glaring: drawn about (32, 34) of a 64 x 76 patch."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    line, dark, base, lit = k["hide"]
    m = k["mane"]
    cx, cy = 40, 40
    M = lambda pts, s: [(cx + s * a, cy + b) for a, b in pts]
    for s in (-1, 1):                                                # mane: swept tufts behind the head
        for tip, root, col in (((30, -20), (9, -12), m[1]), ((34, -9), (11, -8), m[2]), ((36, 4), (11, -1), m[1]), ((31, 16), (10, 4), m[2]), ((21, 24), (8, 8), m[1])):
            lock(d, k, M([root], s)[0], M([tip], s)[0], col)
        horns(d, horn, k, (cx + s * 7, cy - 14), s)
    if mouth_open:
        d.polygon(M([(-13, 10), (13, 10), (11, 25), (5, 31), (-5, 31), (-11, 25)], 1), fill=base)     # lower jaw
        d.polygon(M([(-10, 12), (10, 12), (8, 23), (0, 27), (-8, 23)], 1), fill=rgb("3a0a1c"))        # the throat
        d.polygon(M([(-5, 19), (5, 19), (4, 25), (0, 27), (-4, 25)], 1), fill=rgb("d8486c"))          # tongue
        d.line(M([(0, 20), (0, 25)], 1), fill=rgb("962444"))
        for s in (-1, 1):
            d.polygon(M([(8, 24), (6, 19), (5, 25)], s), fill=rgb("fff6e0"))
            d.polygon(M([(3, 27), (2, 23), (1, 27)], s), fill=rgb("fff6e0"))
    # skull, brow and long snout
    d.polygon(M([(-12, -16), (12, -16), (17, -6), (13, 4), (11, 13), (-11, 13), (-13, 4), (-17, -6)], 1), fill=base)
    d.polygon(M([(-6, -15), (6, -15), (4, -6), (5, 5), (8, 9), (-8, 9), (-5, 5), (-4, -6)], 1), fill=lit)
    for s in (-1, 1):
        d.polygon(M([(13, -7), (17, -6), (13, 4), (11, 13), (8, 11), (9, 2)], s), fill=dark)
        d.polygon(M([(2, -6), (6, -11), (15, -13), (14, -7), (5, -3)], s), fill=line)                # heavy brow, angled
        d.polygon(M([(4, -5), (13, -9), (12, -5), (6, -2)], s), fill=k["eye"])                       # the eye
        d.point(M([(8, -5), (9, -5)], s), fill=rgb("ffffff"))
        d.ellipse([cx + s * 5 - 2, cy + 6, cx + s * 5 + 2, cy + 9], fill=lit)                        # nostril bumps
        d.point((cx + s * 5, cy + 8), fill=line)
        d.line(M([(3, 10), (10, 11)], s), fill=line)
        d.polygon(M([(9, 11), (7, 18), (5, 12)], s), fill=rgb("fff6e0"))                             # fangs
        d.polygon(M([(4, 12), (3, 15), (2, 12)], s), fill=rgb("fff6e0"))
    for row, w in ((-13, 3), (-9, 2), (-4, 1)):
        d.line(M([(-w, row), (0, row + 2), (w, row)], 1), fill=dark)
    d.line(M([(-11, 12), (11, 12)], 1), fill=line)
    im = outline(im, line)
    d = ImageDraw.Draw(im)
    for s in (-1, 1):                                                # whiskers, last: they float over everything
        stroke(d, M([(9, 7), (20, 8), (27, 16), (37, 15), (39, 6)], s), k["whisker"], (2, 1))
    stroke(d, M([(-3, 30), (-6, 37), (-2, 42)], 1), m[2], (2.5, 1))
    stroke(d, M([(3, 30), (7, 36), (5, 41)], 1), m[2], (2.5, 1))
    return im, (cx, cy)


def head_side(k, horn):
    """In profile, looking left and down, jaws apart. Drawn about (40, 40)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    line, dark, base, lit = k["hide"]
    m = k["mane"]
    cx, cy = 40, 40
    P = lambda pts: [(cx + a, cy + b) for a, b in pts]
    for tip, root, col in (((26, -24), (6, -12), m[2]), ((34, -13), (8, -9), m[1]), ((38, 1), (9, -2), m[2]), ((32, 15), (8, 4), m[1]), ((20, 24), (4, 8), m[2])):
        lock(d, k, P([root])[0], P([tip])[0], col)
    horns(d, horn, k, (cx + 3, cy - 12), 1)
    horns(d, horn, k, (cx + 10, cy - 10), 1)
    d.polygon(P([(-28, 9), (2, 8), (8, 4), (8, 14), (-4, 19), (-22, 17)]), fill=dark)                 # lower jaw
    d.polygon(P([(-25, 8), (2, 8), (-2, 13), (-21, 13)]), fill=rgb("3a0a1c"))
    d.polygon(P([(-18, 12), (-6, 10), (-3, 13), (-16, 14)]), fill=rgb("d8486c"))
    d.polygon(P([(12, -8), (8, -15), (-4, -14), (-9, -8), (-24, -6), (-31, -2), (-30, 6), (-4, 7), (6, 10), (13, 4)]), fill=base)
    d.polygon(P([(-29, -3), (-10, -7), (-4, -12), (6, -13), (8, -9), (-6, -6), (-27, 0)]), fill=lit)
    d.polygon(P([(2, 7), (6, 10), (13, 4), (12, -4), (7, 3)]), fill=dark)
    d.polygon(P([(-12, -9), (4, -14), (5, -9), (-7, -5)]), fill=line)
    d.polygon(P([(-7, -6), (3, -10), (1, -5), (-5, -3)]), fill=k["eye"])
    d.point(P([(-2, -7), (-1, -7)]), fill=rgb("ffffff"))
    d.ellipse([cx - 30, cy - 6, cx - 24, cy - 1], fill=lit)
    d.point(P([(-28, -3), (-27, -3)]), fill=line)
    for x in (-27, -20, -14, -8):
        d.polygon(P([(x, 6), (x + 2, 11), (x + 4, 6)]), fill=rgb("fff6e0"))
    for x in (-21, -12):
        d.polygon(P([(x, 13), (x + 2, 9), (x + 4, 13)]), fill=rgb("fff6e0"))
    im = outline(im, line)
    d = ImageDraw.Draw(im)
    stroke(d, P([(-26, 2), (-36, 8), (-33, 22), (-22, 26), (-25, 36)]), k["whisker"], (2, 1))
    stroke(d, P([(-18, 3), (-14, 20), (2, 25), (18, 36), (34, 32)]), k["whisker"], (2, 1))
    stroke(d, P([(-12, 18), (-15, 27), (-9, 33)]), m[2], (2.5, 1))
    return im, (cx, cy)


def arm(k, shoulder, elbow, hand, orb=False):
    """A short arm with a three-clawed hand; with 'orb' it clutches one of the orbs."""
    im, d = layer()
    line, dark, base, lit = k["hide"]
    bx, by = shoulder[0] - elbow[0], shoulder[1] - elbow[1]
    stroke(d, [shoulder, elbow], base, (12, 7))
    stroke(d, [elbow, hand], base, (7, 5))
    stroke(d, [(shoulder[0] - 1, shoulder[1] - 2), (elbow[0] - 1, elbow[1] - 2)], lit, (3, 2))
    x, y = hand
    fx, fy = hand[0] - elbow[0], hand[1] - elbow[1]
    a = math.atan2(fy, fx)
    if orb:
        ox, oy = x + math.cos(a) * 11, y + math.sin(a) * 11
        d.ellipse([ox - 8, oy - 8, ox + 8, oy + 8], fill=rgb("f7a21c"), outline=rgb("6e3204"))
        d.ellipse([ox - 6, oy - 7, ox, oy - 2], fill=rgb("ffe08a"))
        for sx, sy in ((-2, 1), (3, 1), (-2, 5), (3, 5)):
            d.point([(ox + sx, oy + sy), (ox + sx - 1, oy + sy), (ox + sx + 1, oy + sy), (ox + sx, oy + sy - 1), (ox + sx, oy + sy + 1)], fill=rgb("d81c14"))
    for turn in (-1.0, 0.0, 1.0):
        reach = 9
        kx, ky = x + math.cos(a + turn) * 6, y + math.sin(a + turn) * 6
        tx, ty = x + math.cos(a + turn * (1.1 if orb else 0.9)) * (reach + 2), y + math.sin(a + turn * (1.1 if orb else 0.9)) * (reach + 2)
        stroke(d, [(x, y), (kx, ky)], base, (4.5, 3))
        stroke(d, [(kx, ky), (tx, ty)], k["horn"][3], (2.5, 1))
    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=base)
    im = outline(im, line)
    d = ImageDraw.Draw(im)
    away = math.atan2(elbow[1] - hand[1], elbow[0] - hand[0])                    # a tuft of flame at the elbow
    for turn, long in ((-0.5, 11), (0.0, 15), (0.5, 10)):
        stroke(d, [elbow, (elbow[0] + math.cos(away + turn) * long * 0.6, elbow[1] + math.sin(away + turn) * long * 0.6),
                   (elbow[0] + math.cos(away + turn * 0.6) * long, elbow[1] + math.sin(away + turn * 0.6) * long - 3)], k["mane"][2], (4, 1))
    sx, sy = shoulder                                                             # the haunch, melting into the body
    d.ellipse([sx - 8, sy - 7, sx + 8, sy + 7], fill=base)
    d.arc([sx - 8, sy - 7, sx + 8, sy + 7], 20, 160, fill=dark, width=2)
    d.arc([sx - 6, sy - 5, sx + 4, sy + 3], 190, 300, fill=lit, width=2)
    return im


# ---- the designs --------------------------------------------------------------------------------------------------------------

def look(line, h1, h2, h3, b1, b2, b3, stripe, fin, horn, mane, eye, whisker):
    return {"hide": pal(line, h1, h2, h3), "belly": pal(line, b1, b2, b3), "stripe": rgb(stripe), "fin": rgb(fin),
            "horn": pal(line, *horn), "mane": pal(line, *mane), "eye": rgb(eye), "whisker": rgb(whisker)}


CRIMSON = look("32060c", "7e141c", "bc2a28", "e85438", "c0822a", "f2ba48", "ffe08c", "5a0c14", "f2902c",
               ("b89a70", "e8d4a8", "fff6dc"), ("8a2408", "e8641c", "ffb03c"), "4cff9a", "ffc24a")
PEARL = look("2a2244", "8c86b8", "c8c6e4", "f4f4fc", "5a3c8c", "8a62bc", "bc94e0", "3c2666", "5c7ce0",
             ("7c8ca8", "bcccdc", "f0f8ff"), ("2c3c8c", "4c6cd0", "8cb4f4"), "ffb020", "9cc4ff")
STORM = look("04061c", "101a48", "1e3278", "3658a8", "a87818", "e0ac30", "fcdc70", "070c2c", "30d0e8",
             ("a8781c", "e8b838", "fff09c"), ("0c5c80", "18a8cc", "84ecfc"), "e0ffff", "70e8ff")
SUNGOLD = look("3c1a04", "a45c08", "dc9410", "ffc834", "c8a878", "f4e0bc", "fffaec", "a01c10", "d82c18",
               ("7a1008", "b82414", "f05c3c"), ("8c0c10", "d42420", "ff6c48"), "3cd8ff", "ff5030")

DESIGNS = [
    {"key": "A", "name": "A  Ancestor: crimson, ridged horns, a figure of eight", "look": CRIMSON, "thick": 11, "horn": "ridged",
     "path": [(104, 158, 0), (80, 150, 0), (84, 134, 0), (112, 126, 1), (150, 130, 2), (170, 108, 3), (148, 88, 3), (104, 92, 4),
              (58, 100, 4), (22, 86, 3), (20, 54, 3), (46, 36, 2), (78, 48, 2), (110, 74, 1), (144, 70, 2), (168, 46, 3),
              (154, 18, 4), (120, 14, 5), (100, 30, 6), (96, 52, 7)],
     "belly": -1, "head": "front", "at": (96, 56),
     "arms": [((54, 100), (44, 118), (56, 128), False), ((144, 92), (158, 76), (146, 64), False)]},
    {"key": "B", "name": "B  Moon serpent: pearl and violet, antlers, holds an orb", "look": PEARL, "thick": 11, "horn": "antler",
     "path": [(40, 156, 0), (68, 154, 0), (80, 138, 0), (60, 126, 0), (44, 138, 1), (58, 152, 2), (100, 150, 2), (146, 136, 2),
              (152, 108, 2), (118, 94, 3), (84, 82, 3), (80, 56, 2), (102, 30, 2), (140, 18, 3), (170, 34, 3), (172, 64, 4),
              (148, 76, 5), (122, 66, 6), (100, 52, 7), (84, 46, 8)],
     "belly": 1, "head": "side", "at": (72, 46),
     "arms": [((120, 96), (100, 112), (84, 108), True), ((166, 40), (182, 56), (176, 74), False)]},
    {"key": "C", "name": "C  Storm lord: midnight and gold, crescent horns, a great ring", "look": STORM, "thick": 12, "horn": "crescent",
     "path": [(58, 156, 0), (84, 152, 0), (114, 142, 0), (148, 126, 1), (172, 94, 1), (170, 56, 1), (144, 24, 1), (102, 12, 1),
              (58, 20, 1), (26, 46, 2), (18, 84, 2), (34, 116, 2), (68, 132, 3), (108, 128, 3), (136, 108, 3), (136, 86, 4),
              (118, 72, 5), (100, 66, 6), (94, 56, 7)],
     "belly": -1, "head": "front", "at": (94, 62),
     "arms": [((28, 100), (46, 98), (52, 82), False), ((168, 100), (150, 90), (146, 72), False)]},
    {"key": "D", "name": "D  Sun dragon: gold and cream, red mane, two tall coils", "look": SUNGOLD, "thick": 11, "horn": "antler",
     "path": [(92, 158, 0), (116, 148, 0), (106, 134, 0), (72, 134, 0), (50, 122, 1), (58, 102, 2), (100, 96, 2), (146, 102, 2),
              (168, 86, 3), (156, 66, 3), (112, 62, 2), (60, 66, 2), (28, 54, 3), (30, 30, 3), (58, 16, 3), (100, 18, 3),
              (134, 24, 4), (140, 44, 5), (122, 56, 6), (104, 58, 7)],
     "belly": 1, "head": "front", "at": (100, 62),
     "arms": [((62, 100), (44, 90), (48, 76), False), ((150, 100), (158, 120), (142, 126), True)]},
]


def dragon(design):
    k = design["look"]
    im, d = layer()
    body = Body(design["path"], design["thick"], design["belly"], k)
    body.fins(d)
    hide = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    body.paint(hide)
    im.alpha_composite(hide)
    for shoulder, elbow, hand, orb in design["arms"]:
        im.alpha_composite(arm(k, shoulder, elbow, hand, orb))
    head, (hx, hy) = head_front(k, design["horn"]) if design["head"] == "front" else head_side(k, design["horn"])
    moved = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    moved.paste(head, (design["at"][0] - hx, design["at"][1] - hy), head)
    im.alpha_composite(moved)
    return im


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    scale = 4
    sheet = Image.new("RGBA", (2 * W * scale, 2 * (H * scale + 40)), (36, 40, 62, 255))
    d = ImageDraw.Draw(sheet)
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("arial.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    for i, design in enumerate(DESIGNS):
        im = dragon(design)
        im.save(os.path.join(out, f"dragon_{design['key']}.png"))
        x, y = (i % 2) * W * scale, (i // 2) * (H * scale + 40)
        sheet.alpha_composite(im.resize((W * scale, H * scale), Image.NEAREST), (x, y + 40))
        d.text((x + 14, y + 8), design["name"], fill=(255, 240, 200, 255), font=font)
    sheet.save(os.path.join(out, "dragons.png"))
