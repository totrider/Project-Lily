"""Landscape for small scenes, on top of lily_relief: tree crowns, willow strands, palm and fern leaves, firs, grass, faceted
rock, turned columns. Nothing here is a flat shape with a bevel: every part is grown (many leaves, tapering limbs) or has faces.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from lily_relief import LIGHT, curve, grown, noise, ramp

ramp("p grass", "14340e", "1f5216", "2f7420", "469a2e", "68be40", "96de5c", "ccf890")
ramp("p willow", "10300e", "1c4c18", "2c6e22", "44922e", "66b43e", "94d45a", "c4f088")
ramp("p palm", "082a14", "0e4420", "17642c", "268a38", "46ae44", "7cd05c", "b8f088")
ramp("p fern", "06281e", "0c4030", "145c40", "228050", "40a45c", "74c870", "b4ec98")
ramp("p fir", "081e14", "0e3020", "16462c", "22603a", "347c48", "529c5c", "84c080")
ramp("p moss", "1c2c08", "304810", "48681a", "668a26", "88ac38", "b0cc58", "dcec94")
ramp("p beard", "2a2c12", "42461e", "5e622c", "7c803e", "9a9c54", "bab874", "dcd8a0")
ramp("p cactus", "0a2a18", "124424", "1c6432", "2c8842", "4cac56", "80cc74", "bcea9c")
ramp("p bark", "22120a", "3a2214", "563520", "764c2e", "966840", "b68a5a", "d8b486")
ramp("p dead", "1c1410", "32261e", "4c3c30", "685444", "86705c", "a68e76", "c8b298")
ramp("p stone", "1c1a28", "34303f", "504c5e", "70697e", "928c9e", "b6b0be", "dcd8de")
ramp("p cobble", "22241e", "3c4036", "585c4e", "787c6a", "9a9e88", "bcc0a8", "e0e2cc")
ramp("p basalt", "0c080a", "1c1618", "2e2628", "443a3c", "5e5253", "7c6e6c", "a09290")
ramp("p sand", "5c4018", "8c682e", "b48c48", "d2ac64", "e8c882", "f6e0a6", "fff4cc")
ramp("p mud", "1c120a", "2e1f12", "45301c", "5f4529", "7b5d3a", "9a7a52", "bc9e76")
ramp("p snow", "5878a8", "88a8d0", "aac6e6", "c8def4", "e2f0fc", "f4faff", "ffffff")
ramp("p bone", "4a3c2c", "857258", "b4a080", "d6c6a4", "ece0c4", "faf4e2", "ffffff")


def rnd(seed):
    return np.random.RandomState(seed)


def cut(v):
    """Light 0..1 to the six tones."""
    return 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int)


LOOP = 12                                    # pictures in one round of a moving scene


def gust(f, x, y=0.0):
    """How hard the wind blows at a place, 0..1: a gust that crosses the picture from left to right once a round."""
    return max(0.0, math.cos(2 * math.pi * (f / LOOP - x / 120.0 - y / 300.0))) ** 2


def wind(f, x, y=0.0, own=0.0):
    """How many pixels a light thing's free end is blown aside: the gust, and a tremble of its own (`own` = which one it is)."""
    return 1.9 * gust(f, x, y) - 0.6 + 0.2 * math.sin(2 * math.pi * (f / LOOP + own * 0.37))


def merge(r, other, dx=0, dy=0):
    """Lays a finished layer on r, moved by whole pixels: a thing that floats keeps its texture, which would swim if drawn anew."""
    dx, dy = int(round(dx)), int(round(dy))
    ys, xs = np.nonzero(other.mat)
    ty, tx = ys + dy, xs + dx
    ok = (ty >= 0) & (ty < r.h) & (tx >= 0) & (tx < r.w)
    ys, xs, ty, tx = ys[ok], xs[ok], ty[ok], tx[ok]
    ids = np.array([0] + [r.id(n) for n in other.names[1:]])
    r.mat[ty, tx], r.tone[ty, tx] = ids[other.mat[ys, xs]], other.tone[ys, xs]


class Bunch:
    """Many thin strokes that belong together: laid down in one go, with one outline round the lot."""

    def __init__(self, r):
        self.r, self.tone = r, np.zeros((r.h, r.w), int)

    def stroke(self, pts, tone, width=1):
        im = Image.new("1", (self.r.w, self.r.h))
        ImageDraw.Draw(im).line([(int(round(x)), int(round(y))) for x, y in pts], 1, width)
        self.tone[np.array(im)] = min(6, max(1, int(tone)))

    def dot(self, x, y, tone):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.r.w and 0 <= y < self.r.h:
            self.tone[y, x] = min(6, max(1, int(tone)))

    def lay(self, mat, **kw):
        return self.r.lay(self.tone > 0, mat, self.tone, **kw)


# ---- wood --------------------------------------------------------------------------------------------------------------------

def bark(seed=0, deep=0.3):
    def tex(t, u, x, y):
        return deep * (noise(u * 3.0 + 9, t / 8.0, seed) - 0.5) - 0.17 * (noise(u * 3.6 + 4, t / 12.0, seed + 3) > 0.7)
    return tex


def rings(every=4.0, deep=0.2):
    def tex(t, u, x, y):
        k = (t + u * u * 1.6) % every
        return np.where(k < 1, -deep, np.where(k < 2, 0.12, 0)) + 0.1 * (noise(u * 4, t / 2, 5) - 0.5)
    return tex


def wood(r, pts, mat="p bark", seed=0, **kw):
    return r.tube(pts, mat, bark(seed), **kw)


# ---- leaves ------------------------------------------------------------------------------------------------------------------

def crown(r, clumps, mat, seed=0, lift=0.0, leafy=0.55, f=None):
    """A tree's crown out of leaf clumps (x, y, radius), the back ones first. Ragged edges, leaves catching the light.
    With a frame `f` the wind goes through it: clump after clump gives way, whole pixels, its leaves moving with it."""
    xs, ys = [c[0] for c in clumps], [c[1] for c in clumps]
    top, high = min(ys), max(1.0, max(ys) - min(ys))
    for i, (x, y, rad) in enumerate(clumps):
        go = 0 if f is None else round(0.9 * wind(f, x, y, i))
        xx = r.xx - go
        dx, dy = xx - x, (r.yy - y) * 1.18
        d = np.hypot(dx, dy)
        rag = noise(xx / 1.9 + i * 7, r.yy / 1.6, seed) - 0.5
        mask = d < rad * (1 + leafy * rag)
        k = np.clip(d / rad, 0, 1)
        light = (dx / rad * LIGHT[0] + dy / rad * LIGHT[1]) + np.sqrt(1 - k * k) * LIGHT[2]
        speck = noise(xx / 1.7 + 3 * i, r.yy / 1.3 + 40, seed + 5)
        v = 0.4 + 0.42 * light + 0.36 * (speck - 0.5) - 0.14 * (y - top) / high + lift
        r.lay(mask, mat, cut(v), inner=1, shadow=1)


def strands(r, starts, mat, f, tone, seed=0, spread=0.25, leaves=2):
    """Hanging willow branches: (x, y, length, way), each a thin line set with narrow leaves, swaying a little at its end."""
    b, g = Bunch(r), rnd(seed)
    for i, (x, y, n, way) in enumerate(starts):
        sway = 1.3 * wind(f, x, y, i)
        t0 = tone + g.choice((-1, 0, 0, 1))
        pts = []
        for s in range(int(n) + 1):
            k = s / n
            pts.append((x + way * spread * n * (1 - (1 - k) ** 2) + sway * k ** 1.6 + 0.5 * k * math.sin(2 * math.pi * (f / LOOP - k * 0.7 + i * 0.3)), y + s))
        for s, (px, py) in enumerate(pts):
            t = t0 + (1 if s < n * 0.3 else 0) - (1 if s > n * 0.75 else 0)
            b.dot(px, py, t)
            if s % leaves == 0 and 1 < s < n - 1:
                side = 1 if (s // leaves + i) % 2 else -1
                b.dot(px + side, py + 1, t + (1 if side < 0 else -1))
    return b.lay(mat, inner=1, shadow=1)


def frond(r, root, tip, sag, mat, tone=4, size=7, feather=2, both=True, line=True):
    """A palm or fern leaf: an arching rib with leaflets on both sides that hang and point to its tip."""
    (ax, ay), (bx, by) = root, tip
    n = max(8, int(math.hypot(bx - ax, by - ay) * 1.15))
    pts = [(ax + (bx - ax) * k, ay + (by - ay) * k - sag * math.sin(math.pi * k ** 0.8)) for k in np.linspace(0, 1, n)]
    b = Bunch(r)
    for i in range(1, n):
        if i % feather:
            continue
        k = i / (n - 1)
        x, y = pts[i]
        tx, ty = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        m = max(1e-6, math.hypot(tx, ty))
        tx, ty = tx / m, ty / m
        long = size * math.sin(math.pi * min(1, 0.2 + 0.74 * k)) ** 0.8
        t = tone - (1 if (i // feather) % 2 else 0)
        dx, dy = tx * 0.55, ty * 0.55 + 0.85                          # the near side hangs
        b.stroke([(x, y), (x + dx * long, y + dy * long)], t - (1 if k < 0.35 else 0))
        if both:
            ux, uy = tx * 0.9 - (ty * -0.55), ty * 0.9 - abs(tx) * 0.55 # the far side stands up, shorter
            b.stroke([(x, y), (x + ux * long * 0.5, y + uy * long * 0.5)], t + 1)
    for a, c, k in zip(pts, pts[1:], np.linspace(0, 1, n)):
        b.stroke([a, c], tone + (2 if k < 0.8 else 1))
    return b.lay(mat, line=line, inner=1, shadow=1)


def tuft(r, x, y, n, high, mat, f=0, seed=0, lean=0.0, tone=4, wide=1.0, line=True):
    """Grass: blades from one root, bending apart."""
    b, g = Bunch(r), rnd(seed)
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
    for i in order:
        s = (i - (n - 1) / 2) / max(1, (n - 1) / 2)
        h = high * (1 - 0.4 * abs(s)) * g.uniform(0.8, 1.1)
        end = x + (s * (high * 0.6 + 1.4) + lean * high) * wide + 0.8 * wind(f, x, y, i) * min(1.4, high / 5)
        root = x + s * n * 0.22
        pts = [(root + (end - root) * k ** 1.9, y - h * k) for k in np.linspace(0, 1, 6)]
        b.stroke(pts, tone + (1 if s < 0 else -1 if s > 0.4 else 0))
        b.dot(*pts[-1], tone + 1)
        b.dot(*pts[0], tone - 1)
    return b.lay(mat, line=line, inner=None, shadow=1)


def fir(r, x, base, high, half, seed=0, snow=True, f=None):
    """A fir: whorls of drooping boughs with needles, the middle ones pointing at the viewer, snow lying on them.
    With a frame `f` it leans in the wind, the top the most, and its boughs nod."""
    blow = 0.0 if f is None else 0.9 * wind(f, x)
    x0 = x
    r.tube([(x, base, 1.7), (x, base - high * 0.5, 1.3)], "p bark", bark(seed))
    g = rnd(seed)
    tiers = max(4, int(high / 6.5))
    for k in range(tiers):
        q = k / (tiers - 1)
        y0 = base - high * (0.13 + 0.82 * q)
        w = half * (1 - q) ** 0.85 + 1.6
        x = x0 + blow * q ** 1.5
        b, lies = Bunch(r), []
        for s in sorted((-1, -0.66, -0.33, 0.0, 0.33, 0.66, 1), key=lambda s: -abs(s)):
            w1 = w * g.uniform(0.86, 1.08)
            drop = 2.4 + w * 0.2 + (1 - abs(s)) * (2 + w * 0.14)
            pts = [(x + s * w1 * j, y0 - 2.5 * (1 - j) + drop * j ** 1.5 - 1.0 * j ** 4) for j in np.linspace(0, 1, 10)]
            if f is not None:                                       # the outer half of a bough gives way
                nod = 0.9 * wind(f, x + s * w1, y0 * 0.6, k + s) - 0.2
                pts = [(px, py + nod * j ** 2 * abs(s)) for (px, py), j in zip(pts, np.linspace(0, 1, 10))]
            tone = 4 if s < -0.2 else 3 if s < 0.4 else 2
            for j, (px, py) in enumerate(pts):
                b.stroke([(px, py), (px + s * 1.4, py + 2.6)], tone - (j % 2))
            b.stroke(pts, tone + 1)
            if s in (-1, -0.33, 0.33, 0.66):
                lies.append(pts[3:9] if w > 4 else pts[4:8])
        b.lay("p fir", inner=1, shadow=1)
        if snow:
            for j, pts in enumerate(lies):
                r.tube([(px, py - 0.5, 0.55 + 0.75 * math.sin(math.pi * (i + 0.7) / (len(pts) + 0.4))) for i, (px, py) in enumerate(pts)],
                       "p snow", line=False, inner=None, shadow=0, lift=0.12 if j < 2 else -0.06)
    if snow:
        r.tube([(x, base - high - 1, 0.6), (x, base - high * 0.93, 1.6)], "p snow", inner=None, shadow=0)


# ---- rock --------------------------------------------------------------------------------------------------------------------

def boulder(r, x, base, w, h, mat="p stone", seed=0, moss=None, sunk=0.3, lift=0.0):
    """A stone with real faces, standing on the row `base`, its lower part (sunk) in the ground or the water."""
    g = rnd(seed)
    full = h / (1 - sunk * 0.5)
    cx, cy = x, base - h + full / 2
    px, py = (r.xx - cx) / (w / 2), (r.yy - cy) / (full / 2)
    z, v = np.full(px.shape, 9.0), np.zeros(px.shape)
    faces = [(a * 60 + g.uniform(-18, 18), g.uniform(0.12, 0.3), g.uniform(0.9, 1.0)) for a in range(6)]
    faces += [(a * 90 + 45 + g.uniform(-30, 30), g.uniform(0.62, 0.8), g.uniform(0.84, 0.96)) for a in range(4)]
    faces += [(g.uniform(230, 280), 0.86, g.uniform(0.84, 0.9))]
    for a, nz, d in faces:
        s = math.sqrt(1 - nz * nz)
        nx, ny = math.cos(math.radians(a)) * s, math.sin(math.radians(a)) * s
        h_ = (d - nx * px - ny * py) / nz
        near = h_ < z
        z = np.where(near, h_, z)
        v = np.where(near, 0.4 + 0.56 * (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]), v)
    mask = (z > 0) & (r.yy <= base)
    v = v + 0.16 * (noise(r.xx / 2.2, r.yy / 1.8, seed) - 0.5) - 0.12 * (r.yy > base - 1.5) + lift
    r.lay(mask, mat, cut(v))
    if moss:
        edge = noise(r.xx / 2.0, r.yy / 3.0, seed + 8) * h * 0.6 - h * 0.04
        tops = np.where(mask.any(0), mask.argmax(0), 999)
        m = mask & (r.yy - tops[None, :] < edge)
        r.lay(m, moss, cut(v - 0.1 + 0.4 * (noise(r.xx / 1.5, r.yy / 1.3, seed) - 0.5)), line=False, inner=None, shadow=1)
    return mask


def crag(r, mask, mat, seed=0, cell=7.0, tall=1.4, soft=5, lift=0.0, deep=0.28, **kw):
    """Any shape as broken rock: rounded off toward its edges, split into faces that each catch the light their own way."""
    d, left = np.zeros(mask.shape), mask.copy()
    for _ in range(soft):
        d += left
        left = left & ~grown(~left)
    hgt = np.sqrt(1 - (1 - np.minimum(d, soft) / soft) ** 2) * soft
    p = np.pad(hgt, 2, mode="edge")
    for _ in range(2):
        p = (p + np.roll(p, 1, 0) + np.roll(p, -1, 0) + np.roll(p, 1, 1) + np.roll(p, -1, 1)) / 5
    gy, gx = np.gradient(p[2:-2, 2:-2])
    m = np.sqrt(gx * gx + gy * gy + 1)
    v = 0.37 + 0.5 * (-gx / m * LIGHT[0] - gy / m * LIGHT[1] + LIGHT[2] / m - 0.3)
    g = rnd(seed)
    near, second, tilt = np.full(mask.shape, 1e9), np.full(mask.shape, 1e9), np.zeros(mask.shape)
    for j in range(-1, int(r.h / (cell * tall)) + 2):
        for i in range(-1, int(r.w / cell) + 2):
            cx, cy = (i + g.uniform(0, 1)) * cell, (j + g.uniform(0, 1)) * cell * tall
            nx, ny = g.uniform(-1, 1), g.uniform(-1, 1)
            dist = np.hypot(r.xx - cx, (r.yy - cy) / tall)
            closer = dist < near
            second = np.where(closer, near, np.minimum(second, dist))
            tilt = np.where(closer, nx * LIGHT[0] + ny * LIGHT[1], tilt)
            near = np.where(closer, dist, near)
    v = v + deep * tilt + 0.14 * (noise(r.xx / 2.0, r.yy / 2.0, seed) - 0.5) + lift
    v = np.where((second - near < 0.8) & (noise(r.xx / 5.0, r.yy / 5.0, seed + 2) > 0.36), v - 0.2, v)
    return r.lay(mask, mat, cut(v), **kw)


def lathe(r, cx, profile, mat, tex=None, lift=0.0, bend=None, clip=None, **kw):
    """A round thing standing upright: half its width at each row, (row, half) from the top down. bend(row) -> sideways."""
    ys, hs = [p[0] for p in profile], [p[1] for p in profile]
    half = np.interp(r.yy, ys, hs)
    x = r.xx - cx - (bend(r.yy) if bend else 0)
    mask = (r.yy >= ys[0]) & (r.yy <= ys[-1]) & (np.abs(x) <= half)
    if clip is not None:
        mask &= clip
    slope = np.interp(r.yy + 0.5, ys, hs) - np.interp(r.yy - 0.5, ys, hs)
    u = np.clip(x / np.maximum(half, 0.5), -1, 1)
    m = np.sqrt(1 + slope * slope)
    v = 0.46 + 0.52 * ((u * LIGHT[0] + np.sqrt(1 - u * u) * LIGHT[2] - slope * LIGHT[1] * 0.9) / m) + lift
    if tex is not None:
        v = v + tex(r.yy - ys[0], u, r.xx, r.yy)
    return r.lay(mask, mat, cut(v), **kw)


def icicle(r, x, y, h, half, mat, seed=0, up=False):
    """A dripstone, hanging or (up) standing: knuckled, tapering to a point."""
    n = 8
    prof = [(y + h * k * (1 if not up else 1), (half * ((1 - k) ** 0.8 if not up else k ** 0.8)) * (1 + 0.16 * math.sin(k * 14 + seed)) + 0.4) for k in np.linspace(0, 1, n)]
    lathe(r, x, prof, mat, lambda t, u, a, b: 0.22 * (noise(u * 2.4 + 5, t / 4.0, seed) - 0.5) - 0.1 * ((t + 1.5 * u * u) % 5 < 1))
