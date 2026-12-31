"""The fish she catches, drawn as lit forms (lily_relief): a rounded body with a back, flanks and a belly, scales, a gill cover,
fins with rays and an eye with a colour. All face left, the mouth at about half height: the line holds them there. What comes up
upright (crabs, squid, jellyfin) hangs by its top. The fat-jawed ones are in lily_pirate_sea.py, the creatures that are no fish
in lily_fish_beasts.py. Usage: python -I lily_fish.py <out.png> [name ...]   -> before and after, enlarged and at game size
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

from lily_relief import LIGHT, RAMPS, Relief, curve, grown, noise, ramp

W, H = 72, 56
FISH = {}


def fish(f):
    FISH[f.__name__] = f
    return f


def tones(name, dark, mid, light, line=None):
    """A ramp of seven from three colours."""
    d, m, l = (np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) for c in (dark, mid, light))
    ln = np.array([int(line[i:i + 2], 16) for i in (0, 2, 4)], float) if line else d * 0.42
    ramp(name, *["%02x%02x%02x" % tuple(int(round(v)) for v in np.clip(c, 0, 255)) for c in
                 (ln, d, d * 0.45 + m * 0.55, m, m * 0.45 + l * 0.55, l, l * 0.45 + 255 * 0.55)])
    return name


tones("eye white", "8c90a8", "dcdcec", "ffffff", "181420")
tones("ink", "100c18", "241e30", "4c445c", "08060c")
tones("mouth", "4c1420", "98303c", "d86468", "240a10")
tones("tooth", "a09480", "e8e0cc", "ffffff", "3c3428")


# ---- the parts of a fish -----------------------------------------------------------------------------------------------------

class Body:
    """The body as laid down: where a place along it (k, 0 snout .. 1 tail root) and across it (u, -1 back .. 1 belly) is."""

    def __init__(self, r, prof):
        self.r = r
        top = curve([(x, t, 0) for x, t, _ in prof], 24)
        low = curve([(x, b, 0) for x, _, b in prof], 24)
        self.x0, self.x1 = prof[0][0], prof[-1][0]
        o, p = np.argsort(top[:, 0]), np.argsort(low[:, 0])
        self._t, self._b = (top[o, 0], top[o, 1]), (low[p, 0], low[p, 1])
        t, b = self.edges(r.xx)
        self.half = np.maximum((b - t) / 2, 0.5)
        self.u = (r.yy - (t + b) / 2) / self.half
        self.k = (r.xx - self.x0) / (self.x1 - self.x0)
        self.mask = (self.k >= 0) & (self.k <= 1) & (np.abs(self.u) <= 1)

    def edges(self, x):
        return np.interp(x, *self._t), np.interp(x, *self._b)

    def at(self, k, u):
        x = self.x0 + (self.x1 - self.x0) * k
        t, b = self.edges(x)
        return float(x), float((t + b) / 2 + u * (b - t) / 2)


def body(r, prof, back, flank, belly, split=(-0.25, 0.45), lift=(0.0, 0.0, 0.16), rough=0.12, seed=1, **kw):
    """prof: (x, top, bottom) from the snout to the root of the tail."""
    b = Body(r, prof)
    t0, b0 = b.edges(r.xx - 1)
    t1, b1 = b.edges(r.xx + 1)
    grow = np.clip(((b1 - t1) - (b0 - t0)) / 4, -0.9, 0.9)
    nz = np.sqrt(np.clip(1 - b.u ** 2, 0, 1))
    n = np.sqrt(1 + grow ** 2 * nz)
    v = 0.3 + 0.5 * (-grow * nz * LIGHT[0] + b.u * LIGHT[1] + nz * LIGHT[2]) / n
    wob = rough * 2 * (noise(r.xx / 3.0, r.yy / 2.0, seed) - 0.5)
    zone = np.where(b.u + wob < split[0], 0, np.where(b.u + wob < split[1], 1, 2))
    v = v + np.choose(zone, lift)
    tone = 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int)
    r.lay(b.mask, back, tone, **kw)
    for i, m in ((1, flank), (2, belly)):
        r.mat[b.mask & (zone == i)] = r.id(m)
    b.zone = zone
    return b


def scales(b, frm=0.32, to=0.95, low=0.5, wide=3, step=1):
    """Rows of scales: each a dark root and a lit edge, set like bricks."""
    r = b.r
    row = np.floor(r.yy / 2)
    p = (r.xx + row % 2 * (wide / 2.0)) % wide
    here = b.mask & (b.k > frm) & (b.k < to) & (b.u < low) & (b.u > -0.88) & (r.yy % 2 == 0)
    a, c = here & (p < 1), here & (p >= wide - 1)
    r.tone[a] = np.maximum(r.tone[a] - step, 1)
    r.tone[c] = np.minimum(r.tone[c] + step, 6)


def fin(r, roots, tips, mat, tone=4, notch=0.22, rays=True, **kw):
    """A fin: rays from its roots to its tips, skin between them that is cut in a little at the edge."""
    if len(roots) < len(tips):
        q = np.linspace(0, len(roots) - 1, len(tips))
        roots = [(float(np.interp(a, range(len(roots)), [p[0] for p in roots])), float(np.interp(a, range(len(roots)), [p[1] for p in roots]))) for a in q]
    edge = []
    for i, tip in enumerate(tips):
        edge.append(tip)
        if i + 1 < len(tips):
            m = [(tip[j] + tips[i + 1][j]) / 2 for j in (0, 1)]
            o = [(roots[i][j] + roots[i + 1][j]) / 2 for j in (0, 1)]
            edge.append((m[0] + (o[0] - m[0]) * notch, m[1] + (o[1] - m[1]) * notch))
    mask = r.poly(list(roots) + edge[::-1])
    cx, cy = np.mean([p[0] for p in roots]), np.mean([p[1] for p in roots])
    far = max(math.hypot(x - cx, y - cy) for x, y in tips)
    d = np.hypot(r.xx - cx, r.yy - cy) / max(far, 1)
    t = np.clip(tone - 2 + np.floor(d * 2.4), 1, 6)
    r.lay(mask, mat, t.astype(int), **kw)
    if rays:
        im = np.zeros_like(mask)
        for a, c in zip(roots, tips):
            for q in np.linspace(0.1, 1, 24):
                x, y = int(round(a[0] + (c[0] - a[0]) * q)), int(round(a[1] + (c[1] - a[1]) * q))
                if 0 <= x < r.w and 0 <= y < r.h:
                    im[y, x] = True
        im &= mask
        r.tone[im] = np.minimum(t.astype(int)[im] + 1, 6)
    return mask


def spines(r, roots, tips, mat, bone, **kw):
    """A back fin held up by spikes."""
    m = fin(r, roots, tips, mat, notch=0.5, rays=False, **kw)
    n = len(tips)
    for i, c in enumerate(tips):
        q = i * (len(roots) - 1) / (n - 1)
        a = (np.interp(q, range(len(roots)), [p[0] for p in roots]), np.interp(q, range(len(roots)), [p[1] for p in roots]))
        r.stroke([a, c], bone, 5)
    return m


def eye(r, x, y, size=1, iris="gilded eye", look=(0, 0)):
    """size 0: 2 px and a glint; 1: 3 x 3; 2: 5 x 5; 3: 7 x 7."""
    x, y = int(round(x)), int(round(y))
    if size == 0:
        r.dot("ink", 1, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))
        r.dot("eye white", 6, (x, y))
        return
    rad = (0, 1.5, 2.6, 3.6)[size]
    d = np.hypot(r.xx - x, r.yy - y)
    ring = (d <= rad + 0.9) & (r.mat > 0)
    r.tone[ring] = np.maximum(r.tone[ring] - 1, 1)
    m = d <= rad
    r.mat[m], r.tone[m] = r.id(iris), np.where(r.yy > y, 5, 4)[m]
    if size == 1:
        r.dot("ink", 1, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1), (x, y - 1), (x + 1, y - 1), (x - 1, y + 1))
        r.dot("eye white", 6, (x - 1, y - 1), (x, y - 1))
        r.dot(iris, 5, (x - 1, y), (x - 1, y + 1))
        return
    rim = m & grown(~m)
    r.mat[rim], r.tone[rim] = r.id("ink"), 1
    px, py = x + look[0], y + look[1]
    p = np.hypot(r.xx - px, r.yy - py) <= 1.9 if size == 3 else (r.xx >= px) & (r.xx <= px + 1) & (r.yy >= py) & (r.yy <= py + 1)
    r.mat[p], r.tone[p] = r.id("ink"), 1
    r.dot("eye white", 6, (px - 1, py - 1), *([(px, py - 1), (px - 1, py)] if size == 3 else []))


def gill(b, k, u0=-0.55, u1=0.6, bulge=1.6, mat=None):
    """The edge of the gill cover: a dark bow with a lit rim behind it."""
    r = b.r
    for i in range(25):
        u = u0 + (u1 - u0) * i / 24
        x, y = b.at(k, u)
        x += bulge * math.cos((i / 24 - 0.5) * math.pi)
        for dx, up in ((0, -2), (1, 1)):
            px, py = int(round(x)) + dx, int(round(y))
            if b.mask[py, px] and not (dx and r.tone[py, px] >= 6):
                want = b.zone[py, px]
                r.tone[py, px] = max(1, 1 + int(want == 2)) if dx == 0 else 5


def mouth(r, pts, mat="ink", tone=1):
    r.stroke(pts, mat, tone)


def draw(name):
    r = Relief(W, H)
    after = FISH[name](r)
    out = r.picture()
    if after:
        out = after(out)
    ys, xs = np.nonzero(out[..., 3])
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---- eyes --------------------------------------------------------------------------------------------------------------------
tones("gilded eye", "a06810", "e8b030", "ffec90")
tones("silver eye", "788098", "c0c8d8", "f8fcff")
tones("red eye", "801818", "d83c28", "ff9468")
tones("green eye", "1c6838", "48b058", "b0f090")
tones("blue eye", "1c4c98", "4c9ce0", "b8ecff")

# ---- river -------------------------------------------------------------------------------------------------------------------
tones("minnow back", "2c5474", "4c84a8", "8cc4dc")
tones("minnow side", "7894a8", "b4d0dc", "ecfaff")
tones("minnow fin", "6c90a4", "a4c8d4", "dcf2f8")


@fish
def minnow(r):                                       # little, slim, silver: one dark line along it
    fin(r, [(24, 21), (24, 24)], [(30, 17.5), (28.4, 20), (27.6, 22.6), (28.4, 25), (30, 27.5)], "minnow fin", 5)
    fin(r, [(15, 19), (19, 19.6)], [(17, 15.6), (19, 16), (20.4, 18)], "minnow fin", 5)
    fin(r, [(17, 25.6), (20, 25)], [(19.6, 28), (21.4, 26.8)], "minnow fin", 4)
    b = body(r, [(6, 22, 23), (8, 20, 25), (13, 18.6, 26.6), (19, 19.4, 25.8), (25, 21.2, 24)], "minnow back", "minnow side", "minnow side", (-0.3, 0.3), (0, 0, 0.3))
    r.tidy()
    r.stroke([b.at(0.36, -0.12), b.at(0.98, 0)], "minnow back", 2)
    r.dot("minnow side", 6, b.at(0.5, 0.2), b.at(0.6, 0.2), b.at(0.42, -0.6), b.at(0.55, -0.6))
    gill(b, 0.27, -0.5, 0.6, 0.8)
    eye(r, 9, 21, 0)
    r.dot("minnow side", 5, (11, 22))


tones("trout back", "3c4818", "6c7c2c", "a8b454")
tones("trout side", "7c8450", "b8bc78", "ece8b0")
tones("trout belly", "a89868", "e0d4a4", "fffbe0")
tones("trout pink", "a83c50", "e87884", "ffb8b0")
tones("trout fin", "7c5420", "b8863c", "ecc478")


@fish
def trout(r):                                        # a lean runner: a pink stripe, black speckles, the small fat fin before the tail
    fin(r, [(37, 20), (37, 25)], [(45, 15.6), (43.6, 19), (43, 22.5), (43.6, 26), (45, 29.4)], "trout fin", 4)
    fin(r, [(20, 16.4), (27, 17)], [(22, 11), (25, 11.4), (28, 13), (29.6, 16)], "trout fin", 4)
    fin(r, [(32.4, 19), (34, 19.4)], [(34, 16.8), (36, 17.6)], "trout pink", 4, rays=False)
    fin(r, [(24, 28.4), (28, 27.6)], [(26, 32.4), (28.6, 32), (30.6, 29.4)], "trout pink", 4)
    fin(r, [(31, 26.4), (34, 25.6)], [(33, 30), (35, 29.4), (36.6, 27)], "trout pink", 4)
    b = body(r, [(6, 21, 24.4), (9, 18.8, 26.4), (14, 17, 28), (21, 16, 28.8), (29, 17.4, 27.4), (35, 19.4, 25.4), (38, 20, 25)], "trout back", "trout side", "trout belly", (-0.3, 0.42))
    r.tidy()
    stripe = b.mask & (np.abs(b.u - 0.02) < 0.17 + 0.05 * np.sin(r.xx)) & (b.k > 0.26)
    r.mat[stripe], r.tone[stripe] = r.id("trout pink"), np.where(b.k < 0.6, 5, 4)[stripe]
    cheek = b.mask & (np.hypot(r.xx - 13, r.yy - 24) < 1.7)
    r.mat[cheek], r.tone[cheek] = r.id("trout pink"), 4
    for i, (k, u) in enumerate(((0.3, -0.6), (0.4, -0.72), (0.44, -0.4), (0.54, -0.66), (0.6, -0.36), (0.68, -0.6), (0.76, -0.3), (0.84, -0.5), (0.9, -0.1), (0.5, 0.3), (0.66, 0.3), (0.8, 0.3), (0.21, -0.6))):
        r.dot("ink", 2, b.at(k, u))
    r.dot("ink", 2, (24, 13), (27, 14), (41, 19), (41, 25))
    gill(b, 0.27, -0.45, 0.7, 1.4)
    eye(r, 11, 21, 1)
    mouth(r, [(6, 24), (10, 25)])
    fin(r, [(17, 25.4), (18, 27)], [(23.4, 27), (22.4, 29.4), (20, 30)], "trout fin", 4)


tones("carp gold", "a85c0c", "f0ac20", "ffe868")
tones("carp cream", "c08c3c", "f8d888", "fff8d8")
tones("carp red", "901c14", "e04428", "ff9c5c")
tones("carp horn", "7c4c1c", "d8a858", "fff0c0")


@fish
def golden_carp(r):                                  # half a dragon: branching horns, a flame of a mane, long whiskers, great scales
    fin(r, [(40, 21), (40, 27)], [(53, 11), (51, 16), (47.6, 20), (48.6, 24.6), (52.4, 28.6), (54, 34)], "carp red", 4)
    fin(r, [(24, 14), (37, 19)], [(25, 9), (28, 7.6), (31, 9), (34, 11), (37, 13), (41, 17)], "carp red", 4, notch=0.45)
    fin(r, [(30, 33), (35, 30)], [(33, 39), (36.4, 38), (38.6, 34)], "carp red", 4)
    b = body(r, [(6, 23, 27), (9, 18.6, 29.4), (15, 14.6, 32), (23, 13.4, 34.4), (31, 16, 33), (37, 19.6, 29.6), (41, 21, 27)], "carp gold", "carp gold", "carp cream", (-0.2, 0.5), (0.02, 0.06, 0.14))
    r.tidy()
    row = np.floor((r.yy + 1) / 4)
    q = (r.xx + row % 2 * 2.5) % 5 - 2
    big = b.mask & (b.k > 0.36) & (b.u < 0.62)
    arc = big & (np.abs(np.hypot(q, ((r.yy + 1) % 4) - 0.4) - 2.5) < 0.55)
    r.tone[arc] = np.maximum(r.tone[arc] - 2, 1)
    shine = big & (q == -1) & ((r.yy + 1) % 4 == 1)
    r.tone[shine] = 6
    gill(b, 0.31, -0.6, 0.6, 2.0)
    for pts in ([(15, 15, 1.6), (17.4, 9.6, 1.3), (22, 5.4, 1.0), (27, 4.4, 0.6)], [(18, 9, 1.0), (16.6, 4, 0.6)]):   # horns
        r.tube([p for p in pts], "carp horn", lambda t, u, x, y: -0.16 * (t % 2.4 < 0.8), shadow=0)
    fin(r, [(15, 17), (17, 22)], [(20, 13.6), (22, 17), (22.4, 20.6), (20.6, 23.4)], "carp red", 4, notch=0.5)          # a mane at its cheek
    eye(r, 12, 20, 2, "red eye")
    r.stroke([(9, 17), (12, 16.6), (14, 17.6)], "carp red", 4)
    mouth(r, [(6, 26), (9, 27), (11, 26)])
    for pts in ([(7, 25), (3.6, 28), (4.6, 33), (2.6, 36)], [(9, 28), (8, 32), (10, 36), (8.6, 39)]):                  # whiskers
        r.tube([(x, y, 0.6) for x, y in pts], "carp red", lift=0.1, shadow=0)
    fin(r, [(20, 29), (22, 32)], [(30, 33), (28.6, 37), (25, 39), (21.6, 37)], "carp red", 5)


tones("brass", "7c4c14", "c89438", "ffe48c")
tones("copper", "7c3418", "c86c40", "ffb888")
tones("steel", "4c5468", "98a4b8", "e8f0f8")


@fish
def clockwork_fish(r):                               # riveted plates, a porthole for an eye, wheels showing in its side, a key in its back
    r.tube([(24, 14, 1.0), (24, 8, 1.0)], "steel")
    for dx in (-3.4, 3.4):                                          # the key's two rings
        d = np.hypot(r.xx - 24 - dx, r.yy - 6)
        r.lay((d < 3.4) & (d > 1.4), "steel", np.where(r.yy < 6, 5, 3), shadow=0)
    for i, (y0, y1) in enumerate(((21, 11.4), (22, 16.6), (23.6, 22.6), (25, 28), (26, 33.6))):      # tail: five blades like a fan
        m = r.poly([(37, y0), (48.5 - abs(i - 2), y1 - 1.6), (48.5 - abs(i - 2), y1 + 1.6), (37, y0 + 1.6)])
        r.lay(m, "copper", np.clip(5 - i + (r.xx > 45), 2, 6).astype(int))
    r.tube([(37, 23.6, 2.6)], "brass")
    m = r.poly([(22, 34), (31, 32.6), (33, 38), (28, 39)])
    r.lay(m, "copper", np.where((r.xx - r.yy * 0.4) % 3 < 1, 3, 4).astype(int))
    b = body(r, [(6, 21, 27), (8, 17.4, 30), (14, 13.4, 33.6), (22, 12.4, 35), (30, 14.6, 32.8), (38, 20.4, 27)], "brass", "brass", "copper", (0, 0.55), (0.04, 0.0, 0.1), rough=0)
    r.tidy()
    for k in (0.36, 0.86):                                          # seams of the plates, with rivets
        for u in np.linspace(-0.96, 0.96, 40):
            x, y = b.at(k, u)
            x += 1.6 * math.cos(u * 1.5)
            r.dot("brass", 1, (x, y))
            r.dot("brass", 5, (x + 1, y))
        for u in (-0.7, -0.25, 0.25, 0.7):
            x, y = b.at(k, u)
            r.dot("brass", 6, (x + 3.4 + 1.6 * math.cos(u * 1.5), y))
    hole = np.hypot(r.xx - 26, r.yy - 23.4)                         # the window into its works
    r.lay(hole < 6.2, "steel", np.where(r.yy < 21, 5, 3), inner=1)
    r.lay(hole < 4.9, "ink", 2, line=False, inner=None, shadow=0)
    for x, y, rad, mat in ((24.4, 22, 2.6, "brass"), (28.4, 25.6, 2.0, "copper")):
        a = np.arctan2(r.yy - y, r.xx - x)
        d = np.hypot(r.xx - x, r.yy - y)
        g = (d < rad + 0.7 * (np.cos(a * 6) > 0)) & (hole < 4.9)
        r.lay(g, mat, np.where(r.yy < y, 5, 4), line=False, inner=None, shadow=0)
        r.dot("ink", 1, (x, y))
    d = np.hypot(r.xx - 12, r.yy - 20)                              # its eye: a lens in a ring
    r.lay(d < 4.3, "copper", np.where(r.yy + r.xx < 32, 5, 3), inner=1)
    r.lay(d < 2.9, "eye white", np.where(r.yy < 20, 5, 6), line=False, inner=None, shadow=0)
    r.dot("ink", 1, (11, 20), (12, 20), (11, 21), (12, 21), (12, 19), (13, 20), (13, 21))
    r.dot("eye white", 6, (11, 19))
    mouth(r, [(6, 27), (10, 28), (13, 28)])
    r.dot("brass", 1, (8, 28), (10, 29), (12, 29))
    for u in (0.75,):
        r.dot("copper", 6, b.at(0.5, u), b.at(0.62, u), b.at(0.74, u))


# ---- lake --------------------------------------------------------------------------------------------------------------------
tones("perch back", "2c4414", "5c7c24", "98b440")
tones("perch side", "708028", "acb848", "e4e884")
tones("perch belly", "a89c64", "e4dcac", "fffce4")
tones("perch red", "9c2410", "e85420", "ffa458")
tones("perch dorsal", "4c5830", "88965c", "c8d098")


@fish
def perch(r):                                        # a humped back, dark saddles running down it, a spiky fin and orange ones
    fin(r, [(33, 21), (33, 25.6)], [(41.4, 15), (39.6, 19), (38.6, 23), (39.6, 27), (41.4, 31)], "perch red", 4)
    fin(r, [(27, 16.4), (32, 19)], [(28, 11.4), (31, 12.6), (34, 15.4), (34.6, 18.4)], "perch dorsal", 4)
    spines(r, [(14, 14), (26, 16)], [(14.4, 8), (17.4, 6.4), (20.4, 7), (23.4, 8.8), (26, 11.6), (28, 15)], "perch dorsal", "tooth")
    fin(r, [(26, 31), (30, 28.6)], [(28, 35.6), (31, 34.8), (33, 31)], "perch red", 4)
    b = body(r, [(6, 22.6, 24.4), (9, 19, 27.6), (14, 14, 31), (20, 12.8, 32.4), (27, 16, 30.4), (31, 19.4, 27), (34, 20.4, 26)], "perch back", "perch side", "perch belly", (-0.4, 0.5))
    r.tidy()
    scales(b, 0.36, 0.95, 0.5)
    for i, k in enumerate((0.38, 0.5, 0.62, 0.74, 0.86)):
        s = b.mask & (np.abs(r.xx - b.at(k, 0)[0] - 0.8 * np.sin(r.yy * 0.5)) < 1.2 - 0.5 * (b.u > 0)) & (b.u < 0.42 + 0.12 * (i % 2)) & (b.u > -0.9)
        r.mat[s], r.tone[s] = r.id("perch back"), np.where(b.u < -0.2, 3, 2)[s]
    gill(b, 0.27, -0.6, 0.62, 1.8)
    eye(r, 12, 20, 1)
    mouth(r, [(6, 25), (8, 26), (10, 26)])
    fin(r, [(16, 29), (19, 31)], [(18, 36), (21, 36), (23.4, 33)], "perch red", 4)
    fin(r, [(16.6, 24), (17, 27)], [(23.4, 23.6), (23.4, 26.4), (21, 28.6)], "perch dorsal", 5)


tones("pike back", "1c3c20", "3c6c34", "74a048")
tones("pike side", "4c6c38", "80a050", "c4d47c")
tones("pike belly", "98945c", "dcd8a0", "fffce0")
tones("pike fin", "7c3818", "bc6c30", "eca868")


@fish
def pike(r):                                         # a long ambusher: duck's bill with teeth, pale bean spots, the fins far back
    fin(r, [(49, 21), (49, 26)], [(55.6, 15), (54.4, 19), (53.6, 23.4), (54.4, 27.6), (55.6, 32)], "pike fin", 4)
    fin(r, [(39, 18.6), (46, 20)], [(41, 12), (44, 12), (47, 14), (49, 18)], "pike fin", 4)
    fin(r, [(40, 28.6), (45, 27)], [(42, 34.4), (45, 34), (48, 30)], "pike fin", 4)
    fin(r, [(29, 29.6), (33, 29)], [(31, 33.6), (34, 33), (35.4, 30.6)], "pike fin", 4)
    b = body(r, [(5, 22, 24.6), (10, 21, 26.4), (15, 18.6, 28), (22, 17, 29.6), (32, 17, 29.6), (41, 18.6, 28.4), (47, 20.6, 26.6), (50, 21, 26)], "pike back", "pike side", "pike belly", (-0.35, 0.5))
    r.tidy()
    g = np.random.RandomState(3)
    for i in range(24):                                             # spots in slanting rows
        k, u = 0.36 + (i // 3) * 0.075 + (i % 3) * 0.022, -0.5 + (i % 3) * 0.36
        x, y = b.at(k, u)
        r.dot("pike belly", 5 if u < 0 else 6, (x, y), (x + 1, y))
    jaw = r.poly([(5, 24), (15, 25), (17, 27), (12, 28), (6, 26)])
    r.lay(jaw & (r.yy >= 24), "pike belly", np.where(r.yy < 26, 4, 3), inner=1, shadow=0)
    mouth(r, [(5, 24), (11, 24), (15, 25)])
    for x in (6, 8, 10, 12):
        r.dot("tooth", 6, (x, 24))
    r.dot("pike back", 1, (7, 22))
    gill(b, 0.3, -0.5, 0.6, 1.8)
    eye(r, 14, 20, 1)
    r.stroke([(12, 22), (15, 24)], "pike back", 2)
    fin(r, [(20, 26), (21, 28)], [(26.6, 28), (25.4, 31), (23, 32)], "pike fin", 4)


tones("koi white", "a89ca4", "ece4e4", "ffffff", "54384c")
tones("koi orange", "b43810", "f07420", "ffb860")
tones("koi veil", "c09cac", "f0d8dc", "ffffff", "6c4458")


@fish
def koi(r):                                          # long silk fins; orange like clouds over white
    fin(r, [(35, 20), (35, 25)], [(54, 8), (52, 14), (46, 18.6), (47, 23.6), (52, 29), (55, 36), (49, 34), (43, 30)], "koi veil", 5, notch=0.3)
    fin(r, [(16, 14.4), (30, 17.4)], [(20, 6.6), (25, 6.6), (30, 9), (34, 12.4), (36, 16)], "koi veil", 5)
    fin(r, [(26, 30.4), (31, 27.6)], [(31, 38), (34.6, 37), (36, 32)], "koi veil", 5)
    b = body(r, [(6, 21.4, 25), (9, 18, 28), (15, 14.6, 30.6), (22, 14, 31), (30, 17.4, 28.4), (36, 20, 25.4)], "koi white", "koi white", "koi white", (-0.3, 0.5), (0.06, 0.06, 0.16))
    r.tidy()
    n = noise(r.xx / 3.4, r.yy / 3.0, 7) - 0.5
    for x, y, a, c in ((11.4, 16.6, 5.0, 4.4), (22.6, 16.6, 5.6, 6.6), (32.6, 21, 3.6, 4.4)):
        m = b.mask & (np.hypot((r.xx - x) / a, (r.yy - y) / c) + n * 0.6 < 1)
        r.swap(m, "koi white", "koi orange")
    r.dot("koi orange", 4, (45, 17), (46, 16), (47, 15), (48, 14), (45, 16), (46, 15), (47, 30), (48, 31), (46, 29))
    scales(b, 0.36, 0.95, 0.4)
    gill(b, 0.27, -0.5, 0.6, 1.8)
    eye(r, 11, 20.6, 1, "silver eye")
    mouth(r, [(6, 25), (8, 26)])
    for pts in ([(7, 25), (5.6, 28)], [(9, 27.4), (9, 30)]):
        r.stroke(pts, "koi orange", 4)
    fin(r, [(16, 27), (18, 30)], [(27, 32), (25.6, 36.6), (21, 38.6), (18, 35)], "koi veil", 5)


tones("spirit light", "8c98b8", "dce4f4", "ffffff", "3c4468")
tones("spirit dark", "1c1c34", "3c3c5c", "7478a4", "0c0c1c")
tones("spirit glow", "1c8c90", "54dcd0", "d0fff4")


@fish
def spirit_koi(r):                                   # two of them, white and black, going round a light
    cx, cy = 24, 24
    late = []
    for flip, mat, spot in ((0, "spirit light", "spirit dark"), (math.pi, "spirit dark", "spirit light")):
        def p(a, rad):
            return cx + rad * math.cos(a + flip), cy + rad * math.sin(a + flip)
        a = np.linspace(math.pi * 1.0, math.pi * 1.66, 9)           # head at the left, over the top, tail at the right
        wide = (2.8, 4.4, 5.0, 4.9, 4.4, 3.7, 2.9, 2.1, 1.3)
        end = p(a[-1], 12)
        t = [p(a[-1] + q, rad) for q, rad in ((0.44, 17), (0.5, 14.6), (0.36, 12.2), (0.48, 9.8), (0.36, 7.8))]
        fin(r, [p(a[-1] - 0.05, 13), p(a[-1] - 0.05, 11)], t, mat, 5)
        fin(r, [p(a[2], 15.6), p(a[5], 15.4)], [p(a[3] - 0.1, 20.4), p(a[4] - 0.1, 21), p(a[5], 19.6), p(a[5] + 0.24, 17.4)], mat, 5)
        fin(r, [p(a[2], 8.4), p(a[3], 8.4)], [p(a[3], 4.2), p(a[4] - 0.1, 5), p(a[4] + 0.1, 7)], mat, 5)
        r.tube([(*p(q, 12), w) for q, w in zip(a, wide)], mat, lambda t_, u, x, y: 0.12 * ((t_ + (np.round(u * 3) % 2) * 1.5) % 3 < 1) * (t_ > 11), lift=-0.1 if flip == 0 else 0.0)
        ex, ey = p(a[1] - 0.08, 13)
        late += [(spot, 1 if flip == 0 else 6, (ex, ey), (ex + 1, ey), (ex, ey + 1), (ex + 1, ey + 1)), ("spirit glow", 6, (ex, ey))]
        for q, rad in ((a[4], 14), (a[6], 11.6)):
            x, y = p(q, rad)
            late.append((spot, 3, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1), (x + 2, y)))
    for m_, t_, *pts in late:
        r.dot(m_, t_, *pts)
    for d, tn in ((3, 4), (2, 5), (1, 6)):
        r.dot("spirit glow", tn, *[(cx + i, cy + j) for i in range(-d, d + 1) for j in range(-d, d + 1) if abs(i) + abs(j) == d or (d == 1 and i == j == 0)])


# ---- ocean -------------------------------------------------------------------------------------------------------------------
tones("sardine back", "143c6c", "2c70b0", "6cb4e4")
tones("sardine side", "7c90a8", "c4d4e4", "ffffff")


@fish
def sardine(r):                                      # a slip of silver with a row of dots
    fin(r, [(27, 21.6), (27, 24)], [(33.4, 17.4), (31, 20.4), (30, 22.8), (31, 25.2), (33.4, 28.4)], "sardine back", 4)
    fin(r, [(17, 19), (21, 19.6)], [(18.6, 15.6), (21, 16.4), (22.4, 18.6)], "sardine back", 4)
    fin(r, [(21, 26), (24, 25.4)], [(23, 28), (25, 27)], "sardine side", 4)
    b = body(r, [(6, 22.4, 23.6), (9, 20, 25.6), (14, 18.8, 27), (21, 19.4, 26.4), (28, 21.8, 24)], "sardine back", "sardine side", "sardine side", (-0.2, 0.4), (0, 0.04, 0.26))
    r.tidy()
    for k in (0.36, 0.48, 0.6, 0.72, 0.84):
        r.dot("sardine back", 1, b.at(k, -0.02))
    r.dot("sardine side", 6, *[b.at(k, 0.3) for k in (0.4, 0.44, 0.56, 0.6, 0.72)])
    gill(b, 0.28, -0.5, 0.7, 1.0)
    eye(r, 9, 21.4, 0)


tones("bass back", "2c3c44", "54707c", "94b0b4")
tones("bass side", "74848c", "b0c0c4", "eaf4f4")
tones("bass belly", "a0a4a8", "e4e8e8", "ffffff")
tones("bass fin", "3c4c54", "708890", "acc4c8")


@fish
def sea_bass(r):                                     # sturdy, a big jaw turned down, two back fins, not impressed
    fin(r, [(37, 20.6), (37, 26)], [(46.6, 14), (44.6, 18.4), (43.6, 23), (44.6, 28), (46.6, 32.6)], "bass fin", 4)
    fin(r, [(28, 16), (34, 18.6)], [(29.6, 10.6), (33, 12), (36, 15), (36.6, 18)], "bass fin", 4)
    spines(r, [(16, 14.6), (26, 15.4)], [(17, 8.4), (20, 7.4), (23, 8.6), (26, 11), (28, 14.6)], "bass fin", "tooth")
    fin(r, [(29, 30.6), (33, 28.6)], [(31, 35), (34, 34.4), (36, 31)], "bass fin", 4)
    b = body(r, [(5.6, 23, 26), (9, 19.4, 28.6), (15, 15, 30.8), (22, 14, 31.8), (30, 16.4, 30.2), (35, 19.4, 27.4), (38, 20.4, 26.4)], "bass back", "bass side", "bass belly", (-0.35, 0.4))
    r.tidy()
    scales(b, 0.34, 0.95, 0.35)
    r.stroke([b.at(0.32, -0.35), b.at(0.6, -0.2), b.at(0.98, 0)], "bass back", 1)
    gill(b, 0.29, -0.6, 0.6, 2.2)
    mouth(r, [(5, 25), (8, 25), (12, 27)])
    r.stroke([(6, 27), (10, 28), (12, 28)], "bass belly", 5)
    eye(r, 12, 20.6, 1)
    r.stroke([(10, 18), (14, 19)], "bass back", 1)                   # a heavy brow
    fin(r, [(19, 25.6), (20, 28.6)], [(27, 26), (26.6, 29.4), (23.6, 31.4)], "bass fin", 5)
    fin(r, [(18, 30), (21, 31.4)], [(21, 36), (24, 35), (25, 32.6)], "bass fin", 4)


tones("puffer top", "8c5c14", "dca030", "ffe070")
tones("puffer low", "bca47c", "f8ecc8", "ffffff")
tones("puffer fin", "a84818", "ec8434", "ffc880")


@fish
def pufferfish(r):                                   # blown up like a ball, all prickles, offended
    fin(r, [(31, 22), (31, 26)], [(38, 18.6), (38.6, 22), (38.6, 26), (38, 29.4)], "puffer fin", 4, notch=0.12)
    fin(r, [(26, 13), (30, 16)], [(29.6, 8.4), (32.4, 10.4), (33.4, 14)], "puffer fin", 4)
    fin(r, [(26, 35), (29, 32.6)], [(29.6, 38.6), (31.8, 36)], "puffer fin", 4)
    cx, cy = 19.6, 24
    for i in range(20):                                             # the prickles round its edge
        a = i / 20 * 2 * math.pi + 0.12
        if abs(math.cos(a) - 1) < 0.12 or abs(a - math.pi) < 0.3:
            continue
        x, y = cx + 12.4 * math.cos(a), cy + 11.8 * math.sin(a)
        r.tube([(x - 1.4 * math.cos(a), y - 1.4 * math.sin(a), 1.3), (x + 3.2 * math.cos(a), y + 3.2 * math.sin(a), 0.5)], "puffer top" if math.sin(a) < 0.3 else "puffer low", shadow=0)
    r.tube([(cx, cy, 12.6)], "puffer top", flat=0.95)
    m = (np.hypot(r.xx - cx, r.yy - cy) <= 12.6)
    r.swap(m & (r.yy > cy + 3 + 1.6 * np.sin(r.xx * 0.3)), "puffer top", "puffer low")
    low = m & (r.mat == r.id("puffer low"))
    r.tone[low] = np.minimum(r.tone[low] + 2, 6)
    r.tidy()
    for x, y in ((18, 14), (23, 16), (28, 19), (27, 24), (21, 20), (13, 15), (24, 12)):
        r.dot("puffer top", 1, (x, y), (x + 1, y))
        r.dot("puffer top", 2, (x, y + 1))
    for x, y in ((14, 31), (19, 33), (24, 31), (17, 29), (27, 29), (22, 28)):
        r.dot("puffer low", 2, (x, y))
        r.dot("puffer low", 6, (x, y - 1))
    eye(r, 12.6, 20, 2, "green eye")
    r.stroke([(10, 16), (15, 17)], "puffer top", 1)
    r.lay(np.hypot((r.xx - 7.4) / 1.8, (r.yy - 25.4) / 1.6) < 1, "puffer fin", 5, inner=1)
    r.dot("ink", 1, (6, 25), (7, 25), (8, 26))
    fin(r, [(20, 23), (20.4, 27)], [(26.6, 21.4), (27.6, 24.4), (26.4, 27.6)], "puffer fin", 5)


tones("clown", "a83408", "f07018", "ffb450")
tones("clown white", "a0a8c0", "ecf0f8", "ffffff", "181018")


@fish
def clownfish(r):                                    # round paddles edged in black, three white bands, cheerful
    for roots, tips in (([(31, 21), (31, 26)], [(37, 16.6), (39.6, 19.4), (40, 23.4), (39.6, 27.4), (37, 30)]),
                        ([(14, 14.4), (22, 14.6)], [(15, 9.6), (18.6, 8.6), (22, 10.2), (23, 13)]), ([(23, 14.8), (29, 17.6)], [(25, 9.8), (29, 10.4), (32, 14)]),
                        ([(23, 32), (28, 29.6)], [(25, 37), (29, 36), (31, 31.6)])):
        m = fin(r, roots, tips, "clown", 5, notch=0.06)
        edge = m & grown(r.mat == 0) | (m & grown(grown(r.mat == 0)) & (r.tone >= 5))
        r.mat[edge & m], r.tone[edge & m] = r.id("ink"), 2
    b = body(r, [(6, 21.6, 25.6), (8.6, 18, 28.6), (13, 14.8, 31.4), (19, 13.4, 33), (26, 15.8, 31.4), (32, 20.4, 26.6)], "clown", "clown", "clown", (-0.3, 0.5), (0.04, 0.06, 0.14))
    r.tidy()
    for x0, w, bow in ((14.4, 1.9, 1.6), (22, 2.0, -1.4), (29.6, 1.1, -0.6)):
        d = r.xx - x0 - bow * (1 - b.u ** 2)
        r.mat[b.mask & (np.abs(d) < w + 1.2)] = r.id("ink")
        r.tone[b.mask & (np.abs(d) < w + 1.2)] = 1
        m = b.mask & (np.abs(d) < w)
        r.mat[m], r.tone[m] = r.id("clown white"), np.where(b.u < 0.1, 6, np.where(b.u < 0.6, 5, 4))[m]
    eye(r, 10.4, 20.8, 1, "gilded eye")
    mouth(r, [(6, 25), (8, 26), (10, 25)])
    m = fin(r, [(18, 24), (18.6, 28)], [(24.6, 23), (26, 26), (24.6, 29.4), (21.6, 30.6)], "clown", 5, notch=0.06)
    e = m & grown(~m) & (r.xx > 21)
    r.mat[e], r.tone[e] = r.id("ink"), 2


tones("tang", "142c9c", "2c60e4", "7cb0ff")
tones("tang dark", "080c34", "141c5c", "2c3c94")
tones("tang yellow", "b07408", "f8cc20", "fff48c")


@fish
def blue_tang(r):                                    # a flat disc, a dark hook like a painter's palette along it, a yellow tail
    fin(r, [(34, 20.6), (34, 26.4)], [(43, 14), (41, 18), (40, 23.4), (41, 28.8), (43, 33)], "tang yellow", 5)
    fin(r, [(12, 13), (32, 17)], [(13, 9.4), (17, 7.6), (21, 7.2), (25, 8), (29, 10), (33, 14)], "tang", 4, notch=0.08)
    fin(r, [(18, 34), (32, 29.6)], [(20, 38.4), (24, 39), (28, 37.6), (32.6, 33)], "tang", 4, notch=0.08)
    b = body(r, [(6, 22, 25.4), (8.6, 18, 28.4), (13, 13.4, 32.6), (20, 11.4, 35), (28, 13.6, 33.4), (33, 19, 28), (36, 20.6, 26.4)], "tang", "tang", "tang", (-0.3, 0.5), (0.0, 0.05, 0.14))
    r.tidy()
    hook = b.mask & (b.k > 0.22) & ((np.abs(b.u + 0.52 - 0.3 * np.clip(b.k - 0.6, 0, 1)) < 0.24) | ((np.hypot((r.xx - 24) / 9.6, (r.yy - 24.4) / 5.8) > 0.72) & (np.hypot((r.xx - 24) / 9.6, (r.yy - 24.4) / 5.8) < 1.12) & (r.xx > 15) & (b.u < 0.5)))
    r.mat[hook], r.tone[hook] = r.id("tang dark"), np.where(b.u < -0.4, 4, 2)[hook]
    wedge = b.mask & (b.k > 0.86) & (np.abs(b.u) < 0.5 * (b.k - 0.8) * 7)
    r.mat[wedge], r.tone[wedge] = r.id("tang yellow"), 5
    eye(r, 11.4, 20.4, 1, "gilded eye")
    mouth(r, [(6, 25), (8, 25)])
    r.dot("tang", 6, (13, 16), (14, 15), (9, 19))
    fin(r, [(16, 25), (17, 28.6)], [(23, 25), (24, 28.4), (21, 31)], "tang yellow", 5)


tones("shark top", "3c4c60", "6c8498", "a8c0cc")
tones("shark low", "a4b0bc", "e4ecf0", "ffffff")


@fish
def shy_shark(r):                                    # a pup: big worried eye, blunt nose, holding a fin in front of its mouth
    fin(r, [(42, 21), (42, 25.4)], [(54, 9), (51, 16), (47.4, 21.4), (49, 26), (52, 32)], "shark top", 4, rays=False, notch=0.3)
    m = r.poly([(22, 15), (25, 8), (29, 4.6), (29.6, 10), (33, 17)])
    r.lay(m, "shark top", np.where(r.xx + r.yy * 0.4 < 29, 5, 3).astype(int))
    r.lay(r.poly([(36, 19), (39, 15.6), (40, 20)]), "shark top", 4)
    r.lay(r.poly([(33, 30), (38, 34), (37.6, 28.6)]), "shark low", 3)
    b = body(r, [(5.6, 21, 26), (8, 17.4, 29.4), (14, 14.4, 32), (22, 14.4, 32.6), (32, 17.4, 30.6), (39, 20.2, 26.8), (43, 21, 25.6)], "shark top", "shark top", "shark low", (-0.2, 0.26), (0.02, 0.06, 0.2), rough=0.06)
    r.tidy()
    for i in range(4):                                              # gill slits
        x = 22 + i * 2.2
        r.stroke([(x, 21), (x + 0.8, 23), (x, 25)], "shark top", 1)
    eye(r, 12.6, 20.4, 3, "blue eye", (-1, 0))
    r.stroke([(9, 17), (12, 15.6), (13, 15.6)], "shark top", 1)        # a worried brow
    r.dot("trout pink", 4, (16, 25), (17, 25), (16, 26), (17, 26))
    mouth(r, [(6, 27), (8, 28), (10, 27)])
    f = r.poly([(18, 28), (22, 29), (17, 34), (10, 36.6), (8, 34), (13, 30)])
    r.lay(f, "shark top", np.where(r.yy < 31.5, 5, np.where(r.yy < 34, 4, 3)).astype(int))
    r.stroke([(9, 35), (12, 34)], "shark low", 5)


# ---- swamp -------------------------------------------------------------------------------------------------------------------
tones("skipper", "54401c", "947440", "d0b478")
tones("skipper low", "9c8458", "dcc898", "fff4d4")
tones("skipper blue", "1c6c9c", "50b8e0", "c0f4ff")
tones("skipper sail", "9c3c14", "e8803c", "ffc480")


@fish
def mudskipper(r):                                   # eyes on top like a frog's, a sail with blue dots, standing on its arms
    fin(r, [(33, 24), (33, 28)], [(39.4, 22), (41, 25), (40.6, 28.6), (38.6, 31)], "skipper", 5, notch=0.1)
    fin(r, [(17, 19.6), (25, 21)], [(16.4, 9.6), (20, 8.4), (23.6, 10), (26.6, 13), (28, 18)], "skipper sail", 4, notch=0.2)
    r.dot("skipper blue", 5, (18, 12), (21, 11), (24, 13), (19, 15), (22, 15), (25, 17))
    fin(r, [(27, 21.4), (33, 23.4)], [(28.4, 17), (31, 17.6), (34, 20.6)], "skipper sail", 4, notch=0.2)
    b = body(r, [(6, 22, 28), (8, 19.4, 30), (13, 18.4, 31), (20, 19.4, 31), (28, 22, 30), (34, 24, 28)], "skipper", "skipper", "skipper low", (-0.2, 0.4), (0.02, 0.02, 0.16))
    r.tidy()
    for k in (0.44, 0.58, 0.72, 0.86):
        s = b.mask & (np.abs(r.xx - b.at(k, 0)[0] + r.yy * 0.4 - 10) < 1) & (b.u < 0.3)
        r.tone[s] = np.maximum(r.tone[s] - 1, 1)
    r.dot("skipper blue", 5, b.at(0.3, 0.1), b.at(0.36, 0.3), b.at(0.42, 0), b.at(0.24, 0.3), b.at(0.55, 0.2), b.at(0.68, 0.1))
    mouth(r, [(6, 25), (9, 27), (14, 26)])
    for x, y in ((14.4, 16.4), (9.4, 15.8)):                         # both eyes are looking at you
        r.tube([(x, y + 1.4, 3.2)], "skipper")
        r.lay(np.hypot(r.xx - x, r.yy - y) < 2.3, "eye white", np.where(r.yy < y, 6, 5), inner=1, shadow=0)
        r.dot("ink", 1, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))
        r.dot("eye white", 6, (x, y))
    r.tube([(17, 27, 2.2), (19, 30.6, 2.0)], "skipper", lift=0.05)       # an arm that it stands on
    fin(r, [(18, 31), (20.4, 31.6)], [(14.4, 35), (17.4, 36), (20.6, 36), (23.4, 34.6)], "skipper sail", 5, notch=0.25)


tones("cat top", "34281c", "6c5840", "a8906c")
tones("cat low", "988464", "dccca4", "fff8dc")
tones("cat fin", "44342c", "7c6654", "b8a088")


@fish
def catfish(r):                                      # broad flat head, a wide unimpressed mouth, four whiskers, bare skin
    fin(r, [(39, 22), (39, 27)], [(47.4, 17), (47, 21), (45.4, 24.6), (47, 28), (47.4, 32.4)], "cat fin", 4)
    fin(r, [(19, 16), (23.4, 16.6)], [(21, 8.6), (24, 10), (26, 14.6)], "cat fin", 4)
    fin(r, [(33, 20), (37, 21.4)], [(36, 17), (38.6, 19)], "cat fin", 4, rays=False)
    fin(r, [(25, 31), (37, 27.4)], [(27, 35), (30, 35), (33, 34), (36, 32.4), (38.6, 29)], "cat fin", 4, notch=0.12)
    b = body(r, [(5.4, 22, 28), (7.4, 19.4, 30.4), (12, 16.8, 32.6), (19, 15.6, 32.8), (27, 17.4, 31), (35, 20.4, 28.4), (40, 21.6, 27)], "cat top", "cat top", "cat low", (-0.2, 0.36), (0.02, 0.02, 0.14))
    r.tidy()
    blot = b.mask & (noise(r.xx / 2.6, r.yy / 2.0, 4) > 0.66) & (b.u < 0.3) & (b.k > 0.3)
    r.tone[blot] = np.maximum(r.tone[blot] - 1, 1)
    gill(b, 0.33, -0.4, 0.7, 2.0)
    mouth(r, [(5, 26), (8, 27), (12, 27), (14, 26)])
    r.stroke([(7, 28), (12, 28)], "cat low", 6)
    eye(r, 13, 21.4, 1)
    r.stroke([(11, 19), (14, 20)], "cat top", 1)
    for pts in ([(7, 23), (2, 19), (0, 14), (2, 11)], [(7, 22), (9, 14), (15, 8)], [(8, 29), (4, 34), (5, 38)], [(11, 31), (11, 36), (14, 39)]):
        r.tube([(x + 1, y, 0.55) for x, y in pts], "cat top", lift=0.12, shadow=0)
    fin(r, [(18, 27.6), (20, 30.6)], [(26, 30), (25, 33.4), (21.6, 35)], "cat fin", 5)


tones("eel top", "283814", "54702c", "94ac50")
tones("eel low", "a8841c", "e4c448", "fff0a0")


@fish
def eel(r):                                          # one long wave, a frill along its back, yellow below
    pts = [(6, 19), (11, 16.6), (17, 18), (23, 24), (29, 29.6), (36, 30), (42, 25), (48, 19), (54, 17.6)]
    wide = (2.2, 3.7, 3.9, 3.8, 3.7, 3.4, 2.9, 2.0, 0.9)
    c = curve([(x, y, w) for (x, y), w in zip(pts, wide)], 8)
    up = []
    for i in range(18, len(c) - 1, 3):                              # the frill
        tx, ty = c[i + 1][0] - c[i - 1][0], c[i + 1][1] - c[i - 1][1]
        n = math.hypot(tx, ty)
        up.append(((c[i][0] + ty / n * (c[i][2] - 0.6), c[i][1] - tx / n * (c[i][2] - 0.6)), (c[i][0] + ty / n * (c[i][2] + 2.6) + 1, c[i][1] - tx / n * (c[i][2] + 2.6))))
    fin(r, [p[0] for p in up], [p[1] for p in up], "eel low", 3, notch=0.2)
    split = {}
    def tex(t, u, x, y):
        split["u"], split["t"] = u, t
        return 0.1 * (noise(t / 2.0, u * 3, 3) - 0.5) + 0.2 * (u > 0.35)
    m = r.tube([(x, y, w) for (x, y), w in zip(pts, wide)], "eel top", tex)
    r.swap(m & (split["u"] > 0.4), "eel top", "eel low")
    r.tidy()
    for i in range(14):
        q = c[20 + i * 3]
        r.dot("eel top", 1, (q[0], q[1] - 0.8))
        r.dot("eel top", 5, (q[0], q[1] - 1.8))
    eye(r, 10, 16.4, 1, "gilded eye")
    mouth(r, [(5, 20), (8, 21), (11, 20)])
    r.stroke([(15, 17), (16, 19), (15, 21)], "eel top", 1)
    fin(r, [(16, 20), (17, 22)], [(21, 26), (19, 27), (16.6, 26)], "eel low", 4)


tones("mossback skin", "3c3018", "746040", "b09c70")
tones("moss", "2c5414", "5c9c2c", "a8dc58")
tones("bark", "3c2414", "74482c", "b0805c")
tones("cap red", "8c1818", "dc3c30", "ff9880")


@fish
def mossback(r):                                     # old and broad, with a meadow and a crooked little tree on its back
    r.tube([(24, 17, 2.2), (23, 11, 1.7), (25.6, 7, 1.3)], "bark")
    r.tube([(23.4, 11, 1.0), (20, 8, 0.7)], "bark")
    for x, y, rad in ((20, 7.6, 3.6), (31, 6.6, 4.2), (25.6, 4.4, 4.8), (28, 8.4, 3.6)):
        d = np.hypot(r.xx - x, (r.yy - y) * 1.2)
        n = noise(r.xx / 1.6, r.yy / 1.5, int(x)) - 0.5
        v = 0.62 - 0.07 * (r.yy - y) - 0.04 * (r.xx - x) + 0.4 * n
        r.lay(d < rad * (1 + 0.4 * n), "moss", 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int))
    fin(r, [(40, 24), (40, 31)], [(50, 17), (48.4, 22), (47, 27.4), (48.4, 33), (50, 38)], "mossback skin", 4)
    fin(r, [(29, 37), (35, 34.6)], [(32, 42), (36, 41), (38, 37)], "mossback skin", 4)
    b = body(r, [(5.4, 25, 32), (8, 21, 35), (14, 17, 38), (23, 15.6, 39.4), (32, 18.4, 37.4), (38, 22.6, 33), (41, 24, 31.4)], "mossback skin", "mossback skin", "cat low", (-0.2, 0.56), (0, 0.02, 0.1), rough=0.2)
    r.tidy()
    row = np.floor(r.yy / 3)
    big = b.mask & (b.k > 0.36) & (b.u < 0.5) & ((r.yy % 3 < 1) | ((r.xx + row % 2 * 2) % 4 < 1))
    r.tone[big] = np.maximum(r.tone[big] - 1, 1)
    top = np.interp(r.xx, *b._t)
    fur = b.mask & (b.k > 0.2) & (r.yy - top < 2.4 + 4.6 * noise(r.xx / 2.4, r.yy * 0, 8))
    g = np.random.RandomState(4)
    r.lay(fur | ((np.abs(r.yy - top + 1) < 1) & (r.xx > 13) & (r.xx < 38) & (noise(r.xx / 1.2, r.yy * 0, 5) > 0.45)), "moss", np.where(r.yy - top < 1.2, 5, np.where(noise(r.xx / 1.3, r.yy / 1.3, 6) > 0.5, 4, 3)).astype(int))
    for x, y, s in ((14, 16, 2), (35, 18, 1)):                          # toadstools
        r.stroke([(x, y - 3), (x, y)], "tooth", 5)
        r.lay((np.hypot((r.xx - x) / (s + 1.2), (r.yy - y + 3) / (s + 0.6)) < 1) & (r.yy <= y - 3), "cap red", 5, shadow=0)
        r.dot("tooth", 6, (x, y - 4))
    gill(b, 0.3, -0.3, 0.7, 2.2)
    eye(r, 12, 25, 2, "gilded eye", (0, 1))
    r.stroke([(9, 23), (12, 22), (15, 23)], "mossback skin", 1)
    r.stroke([(10, 24), (14, 24)], "mossback skin", 3)                 # a sleepy lid
    mouth(r, [(5, 31), (9, 32), (13, 31)])
    fin(r, [(18, 32), (20, 36)], [(28, 35), (27, 39.4), (22, 41)], "mossback skin", 5)


# ---- cave, oasis, sand, ice ----------------------------------------------------------------------------------------------------
tones("blind", "9c6878", "e4b4bc", "fff0ec", "54303c")
tones("blind fin", "b07c94", "ecc4d4", "fffafc", "5c3448")


@fish
def cavefish(r):                                     # pale pink skin, veins showing, nothing where the eyes should be, long feelers
    fin(r, [(29, 21), (29, 25)], [(40, 13.6), (38, 18), (35, 22.6), (38, 27.4), (41, 32), (35, 30)], "blind fin", 5)
    fin(r, [(16, 17.6), (24, 18.6)], [(18, 11.6), (22, 11.6), (25.6, 13.6), (27.4, 17.4)], "blind fin", 5)
    fin(r, [(21, 29), (26, 27)], [(24, 34), (27, 33), (29, 29)], "blind fin", 5)
    b = body(r, [(6, 21.6, 25), (9, 18.4, 27.4), (15, 16.8, 29.2), (22, 17.8, 28.8), (30, 21, 25.2)], "blind", "blind", "blind", (-0.3, 0.5), (0.04, 0.1, 0.18))
    r.tidy()
    for pts in ([b.at(0.36, 0), b.at(0.95, 0.05)], [b.at(0.45, 0), b.at(0.54, -0.6)], [b.at(0.6, 0), b.at(0.68, 0.5)], [b.at(0.72, 0), b.at(0.8, -0.5)]):
        r.stroke(pts, "trout pink", 5)
    gill(b, 0.3, -0.5, 0.6, 1.6)
    r.dot("blind", 2, (11, 21), (12, 21), (13, 21))                    # skin has closed over them
    r.dot("blind", 6, (11, 20), (12, 20))
    mouth(r, [(6, 24), (9, 25)], "mouth", 2)
    for pts in ([(8, 20), (4, 15), (5, 10)], [(7, 21), (2, 19), (0, 15)], [(7, 26), (3, 29), (3, 34)], [(9, 27), (8, 32), (10, 36)]):
        r.tube([(x + 1, y, 0.55) for x, y in pts], "blind fin", shadow=0)
    fin(r, [(16, 25), (17, 27)], [(24, 26), (23, 30), (19, 31.6)], "blind fin", 6)


tones("pup", "103c94", "2c80dc", "8cdcff")
tones("pup low", "6ca4cc", "c4ecf8", "ffffff")
tones("pup fin", "a86c14", "ecb838", "fff088")


@fish
def pupfish(r):                                      # tiny and round, electric blue, yellow fins, very pleased
    fin(r, [(21, 21), (21, 24.6)], [(26.4, 17.6), (28, 20.4), (28.2, 23.6), (27.6, 26.6), (26, 28.4)], "pup fin", 5, notch=0.1)
    fin(r, [(13, 16.4), (18.6, 18)], [(15, 12), (18.4, 12.4), (21, 16)], "pup fin", 5, notch=0.1)
    fin(r, [(15, 29), (18.6, 27.4)], [(17.6, 32.4), (20.6, 30)], "pup fin", 5)
    b = body(r, [(6, 21.6, 24.4), (8, 18.4, 27), (12.4, 15.8, 29.4), (18, 17.8, 27.8), (22, 20.6, 25)], "pup", "pup", "pup low", (-0.2, 0.5), (0.02, 0.06, 0.14))
    r.tidy()
    for k in (0.5, 0.66, 0.82):
        r.dot("pup", 2, b.at(k, -0.3), b.at(k, 0), b.at(k, 0.3))
        r.dot("pup", 6, b.at(k + 0.07, -0.4), b.at(k + 0.07, 0.1))
    eye(r, 10, 20.8, 1, "gilded eye")
    mouth(r, [(6, 24), (8, 25), (9, 24)])
    r.dot("trout pink", 5, (11, 24), (12, 24))
    fin(r, [(13, 24), (13.4, 26)], [(17.6, 24.4), (17, 27.4)], "pup fin", 6)


tones("tilapia", "843c48", "cc7c7c", "ffc8b8")
tones("tilapia low", "c08c84", "f4d0c0", "fffaf0")
tones("tilapia fin", "7c3444", "c46468", "ffb09c")


@fish
def tilapia(r):                                      # tall and plump, one long back fin with a ragged edge, faint bars
    fin(r, [(35, 20), (35, 26.6)], [(43, 15.6), (44.4, 19.4), (44.6, 23.6), (44.4, 27.6), (43, 31)], "tilapia fin", 4, notch=0.1)
    spines(r, [(13, 13), (33, 18)], [(13, 8), (16, 5.8), (19, 5), (22, 5.4), (25, 6.6), (28, 8.4), (31.6, 10.6), (35.6, 12.6), (36, 17)], "tilapia fin", "tilapia low")
    fin(r, [(25, 33.6), (32, 29.4)], [(26, 38), (29.4, 38), (33, 37), (36, 33.4)], "tilapia fin", 4)
    b = body(r, [(6, 22.4, 25.4), (9, 18, 28.4), (14, 12.6, 33), (21, 11.4, 35), (28, 14, 33), (33, 18.6, 28.4), (36, 19.8, 27)], "tilapia", "tilapia", "tilapia low", (-0.3, 0.44))
    r.tidy()
    for k in (0.42, 0.55, 0.68, 0.81):
        s = b.mask & (np.abs(r.xx - b.at(k, 0)[0]) < 1) & (b.u < 0.36)
        r.tone[s] = np.maximum(r.tone[s] - 1, 1)
    scales(b, 0.36, 0.96, 0.6)
    gill(b, 0.29, -0.55, 0.6, 2.2)
    r.dot("ink", 1, (18, 22), (19, 22), (18, 23), (19, 23))
    eye(r, 12, 20.4, 1, "red eye")
    mouth(r, [(6, 26), (8, 26), (10, 25)])
    r.stroke([(6, 24), (8, 24)], "tilapia low", 6)
    fin(r, [(18, 26), (19, 29)], [(27.4, 25.4), (27.4, 29), (24, 31.6)], "tilapia low", 5)
    fin(r, [(16, 32.6), (19, 34)], [(18.6, 40), (21.6, 39), (23, 35.6)], "tilapia fin", 4)


tones("mirage", "8c84d0", "c4c8f8", "ffffff", "5c54a0")
tones("mirage two", "70b8c8", "b4ecec", "f8ffff", "4c80a0")
tones("mirage pink", "c088c0", "f4c8ec", "fff8ff", "805090")


@fish
def mirage_fish(r):                                  # long veils, colours of heat haze, and it does not quite line up with itself
    fin(r, [(32, 20), (32, 26)], [(50, 9), (48, 15), (42, 20), (43, 25), (49, 31), (51, 38), (44, 35), (38, 31)], "mirage pink", 5, notch=0.3)
    fin(r, [(13, 15.4), (28, 17.4)], [(18, 6), (23, 5), (28.4, 7), (33, 11), (34.6, 16)], "mirage two", 5, notch=0.2)
    fin(r, [(19, 31), (28, 28)], [(23, 41), (27, 40), (31, 36), (32.4, 31)], "mirage two", 5, notch=0.2)
    b = body(r, [(6, 22, 25), (9, 18.6, 28), (15, 15.6, 31), (22, 15.6, 31), (29, 18.6, 28), (33, 20.4, 26)], "mirage", "mirage", "mirage two", (-0.3, 0.3), (0.08, 0.12, 0.2))
    r.tidy()
    scales(b, 0.36, 0.95, 0.4)
    gill(b, 0.3, -0.5, 0.6, 2.0)
    eye(r, 11.6, 21, 1, "blue eye")
    mouth(r, [(6, 25), (8, 26)], "mirage", 1)
    fin(r, [(16, 26), (17.4, 29)], [(27, 28), (25, 33), (20, 35)], "mirage pink", 6)
    def after(out):
        shift = {8: 1, 9: 1, 14: -1, 21: 1, 22: 1, 27: -1, 28: -1, 34: 1}       # slices that shimmer aside
        new = out.copy()
        for y, d in shift.items():
            new[y] = np.roll(out[y], d * 2, 0)
            on = new[y, :, 3] > 0
            new[y, on, :3] = (new[y, on, :3] * 0.6 + np.array((236, 248, 255)) * 0.4).astype(np.uint8)
        a = new[..., 3].astype(float)
        haze = np.clip(np.interp(np.arange(new.shape[1]), [6, 28, 52], [1.0, 0.92, 0.6]), 0, 1)
        new[..., 3] = (a * haze[None, :]).astype(np.uint8)
        return new
    return after


tones("char top", "243c54", "446884", "84a8b8")
tones("char side", "54748c", "88a8b4", "c4dce0")
tones("char rose", "a42c34", "ec6c54", "ffb890")


@fish
def arctic_char(r):                                  # slate back with pale spots, a belly like a sunset, white edges to its fins
    fin(r, [(37, 20.6), (37, 25.4)], [(46, 14), (44, 18.6), (43, 23), (44, 27.4), (46, 32)], "char top", 4)
    fin(r, [(19, 15.6), (26, 16.4)], [(21, 9.6), (24, 10), (27.4, 12), (28.6, 15.6)], "char top", 4)
    fin(r, [(33, 18.6), (35, 19.4)], [(35, 16), (37, 17.4)], "char top", 4, rays=False)
    for roots, tips in (([(24, 29.6), (28, 28.6)], [(26, 34.6), (29, 34), (31, 30.6)]), ([(31, 27.6), (35, 26)], [(33, 32), (36, 31), (37, 28)])):
        fin(r, roots, tips, "char rose", 4)
        r.stroke([(roots[0][0], roots[0][1] + 1), tips[0]], "tooth", 6)
    b = body(r, [(6, 22, 24), (9, 19, 26.6), (15, 16, 29.4), (22, 15.2, 30.2), (30, 17.4, 28.4), (35, 19.6, 26.2), (38, 20.4, 25.6)], "char top", "char side", "char rose", (-0.2, 0.22), (0, 0.02, 0.2))
    r.tidy()
    for i, (k, u) in enumerate(((0.34, -0.5), (0.42, -0.2), (0.46, -0.65), (0.54, -0.35), (0.6, -0.05), (0.62, -0.65), (0.7, -0.35), (0.78, -0.1), (0.8, -0.6), (0.88, -0.3), (0.5, 0.05), (0.7, 0.1))):
        r.dot("char rose" if i % 4 == 3 else "tooth", 6, b.at(k, u))
    gill(b, 0.28, -0.5, 0.7, 1.8)
    eye(r, 11.4, 20.6, 1)
    mouth(r, [(6, 24), (8, 25), (11, 25)])
    fin(r, [(17, 26), (18, 28)], [(25, 28), (23.6, 31), (20.6, 32)], "char rose", 5)
    r.stroke([(18, 29), (21, 32)], "tooth", 6)


tones("ice skin", "5c9cc0", "a4dcf0", "f0fdff", "28587c")
tones("ice bone", "8cbcd8", "e0f6ff", "ffffff", "4c80a4")


@fish
def icefish(r):                                      # made of window: a long snout, spine and ribs, a small red heart
    fin(r, [(38, 21), (38, 25)], [(47, 15), (45, 19), (44, 23), (45, 27), (47, 31)], "ice skin", 5)
    fin(r, [(19, 17), (24, 17)], [(20, 9), (23, 9.6), (26, 14)], "ice skin", 5)
    fin(r, [(26, 17.4), (36, 20)], [(27, 13), (30, 13), (33, 14), (37, 17)], "ice skin", 5, notch=0.12)
    fin(r, [(26, 29), (35, 26.4)], [(28, 33), (31, 33), (34, 31.6), (37, 28)], "ice skin", 5, notch=0.12)
    b = body(r, [(4, 23, 24.6), (10, 20.6, 26.4), (16, 17.4, 28.6), (22, 16.6, 29.4), (31, 18.4, 27.8), (39, 21, 25.2)], "ice skin", "ice skin", "ice skin", (-0.3, 0.5), (0.1, 0.16, 0.26))
    r.tidy()
    inside = b.mask & ~grown(~b.mask) & (b.k > 0.36)
    r.tone[inside] = np.where(r.tone[inside] > 4, 4, 3)
    r.stroke([b.at(0.36, -0.1), b.at(0.98, 0)], "ice bone", 6)
    for k in np.arange(0.42, 0.95, 0.085):
        x, y = b.at(k, -0.08)
        h = b.half[int(y), int(x)] * 0.62
        r.stroke([(x, y), (x + 1.4, y - h)], "ice bone", 5)
        r.stroke([(x, y), (x + 1.4, y + h)], "ice bone", 5)
    r.dot("cap red", 5, (18, 26), (19, 26), (18, 27))
    r.dot("cap red", 6, (18, 25))
    r.dot("ice skin", 6, (15, 19), (16, 18), (17, 18), (20, 18))
    gill(b, 0.31, -0.5, 0.6, 1.8)
    eye(r, 13, 21.4, 1, "blue eye")
    mouth(r, [(4, 24), (10, 25)])
    r.dot("ice bone", 6, (6, 24), (8, 24))
    fin(r, [(20, 26), (21, 28)], [(27.4, 27), (27, 30.6), (23, 32)], "ice skin", 6)


# ---- old waters ----------------------------------------------------------------------------------------------------------------
tones("coela", "1c2c5c", "3c5c9c", "84a8d8")
tones("coela spot", "90a0c8", "d8e4f8", "ffffff")


@fish
def coelacanth(r):                                   # thick scales, white blotches, fins on stalks like limbs, a three-lobed tail
    fin(r, [(44, 18.6), (44, 22)], [(48, 11), (51, 13), (53, 17), (52.6, 20.6)], "coela", 4, notch=0.12)
    fin(r, [(44, 25), (44, 28.6)], [(52.6, 26.6), (53, 30.4), (51, 34), (48, 36)], "coela", 4, notch=0.12)
    fin(r, [(47, 22), (47, 25)], [(55.6, 21), (56.6, 23.6), (55.6, 26)], "coela", 5, notch=0.1)
    spines(r, [(20, 13.6), (25, 14)], [(20, 6), (23, 5.6), (26, 7.6), (28, 12)], "coela", "coela spot")
    for x0, y0, x1, y1 in ((34, 16, 37, 11.6), (33, 33, 36, 37), (26, 34, 27, 38.6)):   # stalked fins
        r.tube([(x0, y0, 2.4), (x1, y1, 1.7)], "coela")
        s = -1 if y1 < y0 else 1
        fin(r, [(x1 - 1.6, y1), (x1 + 1.6, y1)], [(x1 - 1, y1 + s * 4), (x1 + 2, y1 + s * 5), (x1 + 5, y1 + s * 3.4), (x1 + 5, y1 + s * 0.6)], "coela", 5, notch=0.12)
    b = body(r, [(5.6, 21.6, 28), (8, 18, 30.6), (14, 14.4, 33), (23, 13.4, 34.4), (34, 15.6, 32.6), (42, 18.2, 29.4), (48, 20.4, 26.6)], "coela", "coela", "coela", (-0.3, 0.5), (0, 0.02, 0.08))
    r.tidy()
    scales(b, 0.28, 0.97, 0.85, 4)
    for i, (k, u) in enumerate(((0.3, -0.3), (0.36, 0.4), (0.42, -0.6), (0.48, 0.05), (0.56, 0.55), (0.6, -0.4), (0.68, 0.1), (0.74, -0.6), (0.78, 0.5), (0.86, -0.1), (0.93, 0.4), (0.22, 0.5))):
        x, y = b.at(k, u)
        r.dot("coela spot", 5, (x, y), (x + 1, y))
        r.dot("coela spot", 4, (x, y + 1) if i % 2 else (x + 1, y + 1))
    gill(b, 0.27, -0.6, 0.7, 2.4)
    eye(r, 12, 20, 2, "green eye")
    mouth(r, [(5, 27), (9, 27), (14, 28)])
    r.stroke([(7, 29), (13, 30)], "coela", 5)
    r.tube([(18, 28, 2.0), (22, 31, 1.7)], "coela")
    fin(r, [(22, 30), (22.6, 32.6)], [(29, 30), (29, 34), (25, 36.6)], "coela", 5, notch=0.12)


tones("lung", "3c3820", "746c44", "b4ac78")
tones("lung low", "9c946c", "d4cca0", "fffce0")


@fish
def lungfish(r):                                     # a tired tube with thread fins and one fin right round its tail
    fin(r, [(28, 18.6), (46, 21.4), (52, 23.6)], [(30, 14.4), (34, 13.4), (39, 13.6), (44, 15.4), (49, 18.4), (55, 23.4)], "lung low", 3, notch=0.12)
    fin(r, [(34, 29), (46, 26.4), (52, 24)], [(36, 32.4), (40, 33), (45, 31.4), (50, 28.4), (55, 24)], "lung low", 3, notch=0.12)
    b = body(r, [(5.4, 22, 26), (8, 19.4, 27.8), (14, 17.6, 29.6), (24, 17.4, 30), (36, 19.4, 28.6), (46, 21.8, 26.2), (53, 23.4, 24.4)], "lung", "lung", "lung low", (-0.2, 0.4))
    r.tidy()
    scales(b, 0.26, 0.9, 0.5, 3)
    blot = b.mask & (noise(r.xx / 3.4, r.yy / 2.2, 9) > 0.64) & (b.u < 0.4) & (b.k > 0.25)
    r.tone[blot] = np.maximum(r.tone[blot] - 1, 1)
    gill(b, 0.22, -0.4, 0.7, 1.4)
    eye(r, 11, 21, 1, "gilded eye")
    r.stroke([(9, 19), (13, 20)], "lung", 1)
    r.stroke([(10, 20), (12, 20)], "lung", 3)                          # half shut
    mouth(r, [(5, 25), (9, 26), (13, 26)])
    for pts in ([(18, 28, 1.2), (20, 32, 0.9), (16.6, 36, 0.6), (17, 39, 0.5)], [(31, 28.6, 1.2), (34, 32, 0.9), (32, 36, 0.6), (33, 38.6, 0.5)]):
        r.tube(pts, "lung", lift=0.05)


tones("dunk plate", "343c48", "6c7884", "b4c0c4")
tones("dunk skin", "44382c", "80705c", "c0ac8c")


@fish
def dunkleosteus(r):                                 # a head of bolted bone plates, blades for teeth, a bare tapering body
    fin(r, [(48, 21), (48, 26)], [(55.6, 12), (54, 17), (52.4, 22), (53.4, 27), (54.6, 31.6)], "dunk skin", 4)
    fin(r, [(30, 14), (38, 16)], [(32, 9.4), (36, 9.8), (40, 14)], "dunk skin", 4)
    fin(r, [(33, 34.6), (39, 32)], [(36, 39.6), (40, 38), (41.4, 34)], "dunk skin", 4)
    body(r, [(22, 12, 37), (30, 13.6, 36), (38, 16.4, 32.4), (45, 20, 27.6), (49, 21, 26)], "dunk skin", "dunk skin", "lung low", (-0.2, 0.5), (0, 0, 0.08))
    gap = r.poly([(6, 22), (18, 26), (17, 31), (8, 34), (5, 28)])
    r.lay(gap, "mouth", np.where(r.xx > 12, 1, 2), inner=0)
    b = body(r, [(5, 17, 24), (8, 13.4, 25.6), (14, 10.6, 28), (21, 10, 37), (27, 11.4, 38), (30.6, 13.4, 36)], "dunk plate", "dunk plate", "dunk plate", (-0.3, 0.5), (0.04, 0.04, 0.1), rough=0)
    r.tube([(8, 34.4, 2.0), (13, 35.6, 2.9), (19, 36, 3.2), (23, 34.6, 3.0)], "dunk plate", lift=0.04)          # lower jaw
    r.tidy()
    for pts in ([(14, 11), (16, 16), (22, 18), (30, 17)], [(22, 18), (21, 26), (24, 37)], [(16, 16), (9, 17), (6, 20)], [(21, 26), (30, 27)]):
        r.stroke(pts, "dunk plate", 1)
        r.stroke([(x, y + 1) for x, y in pts], "dunk plate", 5)
    for x, y in ((18, 13), (26, 14), (25, 21), (28, 24), (25, 31), (28, 33), (17, 21), (20, 36)):
        r.dot("dunk plate", 6, (x, y))
        r.dot("dunk plate", 1, (x + 1, y + 1))
    for pts in ([(5, 24), (9, 25), (7.4, 29.6)], [(12, 26), (15, 27), (14, 29)]):                                # shears
        r.lay(r.poly(pts), "tooth", np.where(r.xx % 4 < 2, 6, 5), shadow=0)
    for pts in ([(9, 34), (12.6, 34.4), (10.6, 30)],):
        r.lay(r.poly(pts), "tooth", np.where(r.xx % 4 < 2, 6, 5), shadow=0)
    eye(r, 12.4, 17.6, 2, "gilded eye")
    fin(r, [(31, 27), (32, 31)], [(40, 30), (39, 34.4), (35, 36)], "dunk skin", 5)


tones("pir top", "343c54", "647c98", "a4c4d4")
tones("pir red", "8c1414", "e03420", "ff8c5c")


@fish
def piranha(r):                                      # a blunt disc, an underbite full of triangles, glitter on grey, red below
    fin(r, [(32, 21), (32, 26.6)], [(40.4, 14), (39, 19), (38, 24), (39, 29), (40.4, 34)], "pir top", 3)
    fin(r, [(18, 11.4), (26, 13.4)], [(20, 5), (24, 5.6), (28, 8.6), (29, 12.6)], "pir top", 4)
    fin(r, [(23, 36), (31, 30)], [(26, 40.4), (30, 39), (34, 34.6)], "pir red", 4)
    b = body(r, [(6, 19, 26), (7.4, 15.4, 31), (12, 11.6, 35), (19, 10.4, 37.4), (26, 13, 35), (31, 19, 28.4), (34, 20.6, 27)], "pir top", "pir top", "pir red", (-0.2, 0.2), (0, 0.02, 0.18))
    r.tidy()
    scales(b, 0.38, 0.95, 0.2)
    g = np.random.RandomState(2)
    for _ in range(12):
        r.dot("silver eye", 6, b.at(g.uniform(0.4, 0.9), g.uniform(-0.75, 0.1)))
    gill(b, 0.36, -0.5, 0.5, 2.2)
    gap = r.poly([(5, 24.4), (14, 25), (14, 27.4), (5, 28)])
    r.lay(gap, "mouth", 1, inner=1, shadow=0)
    r.tube([(5, 29.6, 1.7), (9, 30.4, 2.2), (14.6, 28.6, 2.0)], "pir red", lift=0.06)
    for i in range(5):
        x = 4 + i * 2
        r.dot("tooth", 6, (x, 28), (x, 27))
        r.dot("tooth", 5, (x + 1, 28))
        r.dot("tooth", 6, (x + 2, 25), (x + 2, 26) if i % 2 else (x + 2, 25))
    eye(r, 12, 19.6, 2, "red eye")
    r.stroke([(8, 16), (13, 17), (15, 18)], "pir top", 1)
    fin(r, [(18, 27), (19, 31)], [(25.4, 28), (24.6, 32), (21, 34)], "pir red", 5)


# ---- before and after ----------------------------------------------------------------------------------------------------------

def sheet(path, names, old=None, k=4, cols=4):
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
    old = old or here
    cw, ch = 60 * k + 150, 46 * k + 18
    im = Image.new("RGBA", (cols * cw, (len(names) + cols - 1) // cols * ch), (66, 78, 98, 255))
    d = ImageDraw.Draw(im)
    for i, n in enumerate(names):
        x, y = i % cols * cw, i // cols * ch
        a = Image.open(os.path.join(old, f"fish_{n}_00.png")).convert("RGBA")
        b = Image.fromarray(np.ascontiguousarray(draw(n)), "RGBA")
        im.alpha_composite(a.resize((a.width * 3, a.height * 3), 0), (x + 4, y + 18))
        im.alpha_composite(b.resize((b.width * 2, b.height * 2), 0), (x + 4, y + 86))
        im.alpha_composite(b.resize((b.width * k, b.height * k), 0), (x + 140, y + 16))
        d.text((x + 4, y + 3), f"{n}  {b.width}x{b.height}", fill="white")
    im.convert("RGB").save(path)


if __name__ == "__main__":
    try:
        import lily_fish_beasts                                      # noqa: F401  (adds its own to the list)
        FISH.update(sys.modules["lily_fish"].FISH if "lily_fish" in sys.modules else {})
    except ImportError:
        pass
    sheet(sys.argv[1], sys.argv[2:] or list(FISH), os.environ.get("FISH_OLD"))
