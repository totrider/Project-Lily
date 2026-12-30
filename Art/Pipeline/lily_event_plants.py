"""Event plants for the taskbar garden (review sheet): tiberium, the cow plant, the mandrake, after the user's reference pictures
and beside her at her own scale. Drawn with lily_relief.py (six tones, one light, texture).
Usage: python -I lily_event_plants.py <out_dir>   -> event_plants_sheet.png
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

from lily_relief import Relief, grown, noise, ramp

GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")

#            line      dark ...                                        light
ramp("tib", "0a3010", "12601c", "1f9428", "3cc838", "74ec4c", "b4fc7c", "f0ffd0")
ramp("ash", "2c302c", "484e48", "646a62", "848a7e", "a4aa9a", "c4c8b8", "e4e6d8")
ramp("wood", "1e120c", "3a241a", "583828", "7a5038", "9c6c4a", "c09066", "e0bc90")
ramp("glow", "0c2c10", "14501a", "208428", "38b838", "68e450", "a8ff78", "e8ffc8")
ramp("earth", "1a100a", "2e1c12", "44291a", "5c3a24", "744c30", "8e6442", "ac8460")
ramp("twig", "1c1a1c", "343034", "504a4c", "6c6464", "8a8280", "aaa29c", "ccc4bc")
ramp("vine", "1c2410", "344020", "4e5e2c", "6c7e3a", "8ea04c", "b2c068", "d8e098")
ramp("leaf", "10280e", "1c4818", "2e6c24", "48923a", "6cb44c", "98d468", "c8f098")
ramp("dark leaf", "0e2014", "18361e", "26502a", "3a6e38", "568c48", "7cac60", "acd088")
ramp("hide", "2a2430", "6c6474", "948c98", "bab4ba", "dcd8d8", "f2f0ec", "ffffff")
ramp("spot", "0c0a12", "16141e", "221f2c", "302c3c", "444054", "5e5a70", "848094")
ramp("pink", "4a1c2c", "88384c", "b05468", "d47888", "ec9ca4", "fcc0c0", "ffe4e0")
ramp("maw", "1e0612", "380c20", "541430", "742040", "963454", "b85068", "d87888")
ramp("tooth", "3c3024", "8c7a5c", "b4a480", "d6caa6", "ece4c8", "faf6e4", "ffffff")
ramp("horn", "2c1a0c", "54341a", "805428", "ac7a3c", "d0a45c", "ecca88", "fff0c4")
ramp("bell", "2a2410", "50461e", "7a6c30", "a49444", "c8b85e", "e6da88", "fff8c4")
ramp("root", "2c1a10", "583820", "805634", "a87a4c", "cca06c", "e8c492", "fce4bc")
ramp("cheek", "6c2820", "984030", "c05c48", "dc7c64", "ec9880", "f8b8a0", "fcd4c0")
ramp("berry", "4c1c08", "843408", "b45414", "dc7c24", "f4a040", "fcc468", "ffe8a8")
ramp("cake", "4a2c14", "885828", "b07c3c", "d4a458", "ecc67c", "fae0a4", "fff4d0")
ramp("icing", "6c2c44", "b06080", "d484a0", "f0a8c0", "fcc8d8", "ffe0ea", "ffffff")
ramp("cherry", "3c0410", "780c1c", "a81828", "d42c38", "f05858", "ff9890", "ffe0dc")
ramp("lily", "6a1c1c", "962622", "b2332a", "d9432e", "e5573c", "ee6a4d", "f88c6c")


def bumps(scale, amount, seed=0):
    return lambda t, u, x, y: (noise(x / scale, y / scale, seed) - 0.5) * amount


def soil(r, x0, x1, base, high=5, seed=1):
    """A low heap of crumbly earth; the base row is its bottom."""
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    edge = np.clip(1 - ((r.xx - mid) / half) ** 2, 0, 1) ** 0.6 * high + (noise(r.xx / 2.5, r.xx * 0, seed) - 0.5) * 1.6
    m = (r.yy > base - edge) & (r.yy <= base) & (np.abs(r.xx - mid) <= half)
    depth = (r.yy - (base - edge)) / np.maximum(edge, 1)
    v = 0.78 - 0.55 * depth + (noise(r.xx / 1.7, r.yy / 1.3, seed) - 0.5) * 0.45 - 0.12 * (r.xx - mid) / half
    r.lay(m, "earth", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int), inner=None)


# ---- tiberium -------------------------------------------------------------------------------------------------------------------

# each: along the mouth (-1..1), lean in degrees, length and width in pod widths, whether it stands at the back
CROWNS = {
    "big": ((-0.42, -14, 0.62, 0.22, 1), (0.10, 3, 1.12, 0.30, 1), (0.52, 22, 0.66, 0.26, 1), (-0.2, -8, 0.74, 0.28, 0), (0.42, 12, 0.46, 0.22, 0), (-0.56, -30, 0.46, 0.22, 0)),
    "mid": ((-0.4, -36, 0.76, 0.27, 1), (0.36, 14, 0.80, 0.24, 1), (0.0, -6, 0.66, 0.30, 0), (0.55, 26, 0.46, 0.22, 0), (-0.45, -18, 0.42, 0.26, 0)),
    "small": ((0.08, 8, 0.86, 0.32, 1), (0.5, 38, 0.6, 0.26, 0), (-0.38, -22, 0.52, 0.28, 0)),
}


def tib_pod(r, x, base, half, high, crown, mat="tib", seed=0, k=1.0):
    """A round pod of ringed wood, open at the top, with crystals standing in it. k: how far they have grown."""
    lip = base - high
    ry = half * 0.27
    e = (r.xx - x) / half
    # the inside
    mouth = (e / 0.92) ** 2 + ((r.yy - lip) / ry) ** 2 <= 1
    r.lay(mouth, "wood", np.where(r.yy < lip, 1, 2), shadow=0)
    inside = (e / 0.8) ** 2 + ((r.yy - lip - 0.5) / (ry * 0.72)) ** 2 <= 1
    if mat == "tib":
        r.lay(inside, "glow", 2 + (noise(r.xx / 1.4, r.yy / 1.2, seed) * 3.6).astype(int), line=False, shadow=0)
    for back in (1, 0):
        for i, (at, lean, long, wide, behind) in enumerate(CROWNS[crown]):
            if behind == back:
                r.crystal(x + at * half * 0.8, lip + (0 if back else ry * 0.6), lean, long * half * 2 * k, max(3.4, wide * half * 1.7 * (0.55 + 0.45 * k)), mat, seed + i)
    # the wall in front: bulging, in worn rings that follow the round of the mouth
    front = np.sqrt(np.clip(1 - e ** 2, 0, 1)) * ry
    depth = (r.yy - lip - front) / high
    belly = 1 + 0.10 * np.sin(np.clip(depth, 0, 1) * np.pi)
    es = (r.xx - x) / (half * belly)
    wall = (np.abs(es) <= 1) & (depth >= -0.02) & (r.yy <= base + np.sqrt(np.clip(1 - es ** 2, 0, 1)) * ry * 0.6 - 1)
    turned = np.sqrt(np.clip(1 - es ** 2, 0, 1))
    wave = (noise(r.xx / 9.0 + seed, r.yy * 0, seed) - 0.5) * 2.4
    ring = ((r.yy - lip - front + wave) / (4.6 if half > 12 else 3.6)) % 1.0
    v = 0.22 + 0.42 * turned - 0.2 * es - 0.1 * depth + np.where(ring < 0.3, 0.2, np.where(ring > 0.78, -0.34, 0)) + (noise(r.xx / 6.0, r.yy / 1.6, seed + 5) - 0.5) * 0.12
    r.lay(wall, "wood", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int), inner=1)
    rim = wall & (depth < 0.09)
    r.tone[rim] = np.clip(np.where(es < 0.35, 6, 4)[rim], 1, 6)
    if mat == "tib":                                              # its light on the inner edge
        r.swap(rim & (np.abs(es + 0.1) < 0.5) & (r.yy <= lip + front + 0.4), "wood", "glow", 5)


def specks(r, x0, x1, base, seed=0, every=1.0, fade=True):
    """Dust of it over the ground: denser near the middle."""
    rng = np.random.default_rng(seed)
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    for _ in range(int((x1 - x0) * every)):
        x = mid + half * np.clip(rng.normal(0, 0.5), -1, 1)
        r.dot("glow", int(rng.integers(2, 6)), (x, base - int(rng.integers(0, 3))))


def moss(r, x0, x1, base, seed=0):
    """What it does to the ground: a crust along it with green glowing cracks."""
    edge = 1.2 + noise(r.xx / 4.0, r.xx * 0, seed) * 2.6
    fade = np.clip(np.minimum(r.xx - x0, x1 - r.xx) / 12, 0, 1)
    m = (r.yy > base - edge * fade) & (r.yy <= base) & (r.xx >= x0) & (r.xx <= x1)
    r.lay(m, "earth", 1 + (noise(r.xx / 1.8, r.yy / 1.2, seed) * 4).astype(int), inner=None, shadow=0)
    lit = m & (noise(r.xx / 2.6, r.yy / 1.1, seed + 9) > 0.55)
    r.swap(lit, "earth", "glow")
    r.tone[lit] = np.clip(r.tone[lit] + 1, 2, 5)


def twigs(r, x, base, seed=0, k=1.0):
    rng = np.random.default_rng(seed)
    for a in np.linspace(-0.9, 0.9, 6):
        a += rng.normal(0, 0.12)
        long = k * rng.uniform(12, 22)
        ex, ey = x + np.sin(a) * long, base - np.cos(a) * long
        r.stroke([(x, base), (x + np.sin(a * 0.6) * long * 0.5, base - np.cos(a) * long * 0.5), (ex, ey)], "twig", int(rng.integers(4, 6)))
        r.dot("twig", 6, (ex, ey))


def motes(r, pts):
    for x, y, big in pts:
        r.dot("glow", 6, (x, y))
        if big:
            r.dot("glow", 4, (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))


def tiberium(what):
    if what == "field":
        r = Relief(236, 78)
        b = 75
        moss(r, 4, 232, b, 2)
        twigs(r, 88, b, 3), twigs(r, 158, b, 6, 0.9), twigs(r, 40, b, 11, 0.6)
        for x, half, high, crown, seed in ((28, 9, 7, "small", 4), (59, 15, 11, "mid", 1), (137, 11, 8, "small", 9), (180, 16, 12, "mid", 13), (212, 9, 6, "small", 17)):
            soil(r, x - half - 5, x + half + 5, b, 4, seed), tib_pod(r, x, b - 2, half, high, crown, seed=seed)
        soil(r, 80, 134, b, 5, 5)
        tib_pod(r, 107, b - 2, 21, 17, "big", seed=2)
        specks(r, 6, 230, b, 3, 0.5)
        motes(r, ((18, 48, 0), (46, 34, 1), (84, 22, 0), (131, 18, 1), (150, 46, 0), (199, 32, 1), (222, 52, 0)))
        return r
    r = Relief(76, 78)
    b, x = 75, 38
    if what == "seedling":
        soil(r, 20, 56, b, 5, 5), tib_pod(r, x, b - 2, 10, 7, "small", seed=4, k=0.55), specks(r, 18, 58, b, 1, 0.3)
    elif what == "grown":
        moss(r, 4, 72, b, 4), soil(r, 11, 65, b, 5, 5), tib_pod(r, x, b - 2, 21, 17, "big", seed=2), specks(r, 6, 70, b, 2, 0.4)
        motes(r, ((12, 30, 1), (64, 22, 0), (60, 44, 1)))
    elif what == "chopped":
        moss(r, 8, 68, b, 4), soil(r, 18, 58, b, 4, 5), tib_pod(r, x, b - 2, 15, 11, "mid", seed=1, k=0.28)
        for i, (dx, dy, a, l) in enumerate(((-17, 34, -50, 9), (-7, 45, -15, 11), (6, 38, 25, 8), (15, 47, 50, 10), (20, 29, 80, 7), (-22, 22, -85, 6))):
            r.crystal(x + dx, b - dy, a, l, 4.2, "tib", i)
        motes(r, ((26, 24, 1), (48, 20, 0), (38, 40, 1)))
    else:
        soil(r, 11, 65, b, 5, 5), tib_pod(r, x, b - 2, 21, 17, "big", "ash", seed=2, k=0.82)
        for px, py in ((20, 30), (54, 26), (60, 40), (15, 44), (48, 16)):
            r.dot("ash", 5, (px, py), (px + 1, py)), r.dot("ash", 3, (px, py + 1))
    return r


# ---- the cow plant -------------------------------------------------------------------------------------------------------------

CW, CH = 128, 122
CB = 119


def thorn(r, x, y, dx, dy):
    r.tube([(x, y, 1.7), (x + dx * 0.6, y + dy * 0.6, 1.1), (x + dx, y + dy, 0.4)], "vine", lift=0.12, shadow=0)


def cow_stem(r, neck, sag=0.0):
    """Claw roots, a thorny stem in an S, over the top and down to the back of its head."""
    bark = lambda t, u, x, y: (noise(u * 2.2, t / 9.0, 4) - 0.5) * 0.34
    for pts in ([(74, 108, 4), (62, 113, 3), (50, 116, 2), (45, 113, 1.3), (47, 110, 0.7)], [(78, 108, 4), (92, 113, 3), (104, 116, 2.2), (111, 113, 1.4), (109, 109, 0.7)],
                [(75, 108, 4), (69, 115, 2.8), (62, 118, 1.8), (57, 117, 0.8)], [(77, 108, 4), (84, 116, 2.6), (90, 118, 1.6), (94, 116, 0.7)]):
        r.tube(pts, "vine", bark)
    r.tube([(76, 113, 6), (74, 101, 5), (77, 88, 4), (90, 74 + sag, 3.6), (103, 58 + sag, 3.5), (104, 40 + sag, 3.4), (94, 27 + sag, 3.4), neck], "vine", bark)
    for x, y, dx, dy in ((70, 100, -6, -2), (79, 94, 6, 1), (74, 86, -5, -4), (92, 77 + sag, 4, 5), (106, 52 + sag, 6, -1), (100, 47 + sag, -5, 0), (105, 36 + sag, 5, -3)):
        thorn(r, x, y, dx, dy)
    r.leaf([(104, 34 + sag), (113, 27 + sag), (126, 27 + sag)], 7, "leaf", seed=3)
    # the bell on its strap
    r.stroke([(91, 28 + sag), (90, 38 + sag)], "spot", 3), r.stroke([(94, 29 + sag), (91, 38 + sag)], "spot", 2)


def bell(r, x, y):
    m = r.poly([(x - 2.5, y), (x + 2.5, y), (x + 5, y + 11), (x - 5, y + 11)])
    v = 0.62 - 0.09 * (r.xx - x) + (noise(r.xx / 2, r.yy / 3, 3) - 0.5) * 0.2
    r.lay(m, "bell", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int))
    r.stroke([(x - 5, y + 10), (x + 5, y + 10)], "bell", 6)
    r.tube([(x, y + 13, 1.6)], "bell")


def spots(r, mask, blots, seed=2):
    """Its black patches: blots with a wandering edge, wherever its hide is."""
    for x, y, rx, ry in blots:
        d = ((r.xx - x) / rx) ** 2 + ((r.yy - y) / ry) ** 2 + (noise(r.xx / 3.2, r.yy / 3.2, seed) - 0.5) * 0.9
        m = mask & (d < 1) & (r.mat == r.id("hide")) & (r.tone > 0)
        r.mat[m], r.tone[m] = r.id("spot"), np.clip(r.tone[m] - 2, 1, 4)


def fangs(r, pts, up=True):
    for x, y, h, w in pts:
        s = -1 if up else 1
        r.tube([(x, y, w), (x - 0.3, y + s * h * 0.6, w * 0.7), (x - 0.8, y + s * h, 0.4)], "tooth", lift=0.14, shadow=0)


def muzzle(r, mask, x, y, k=1.0, tilt=0.0):
    """The pink end of its snout, following the hide's own light, with two nostrils in it."""
    dx, dy = r.xx - x, r.yy - y - (r.xx - x) * tilt
    m = mask & ((dx / (10.5 * k)) ** 2 + (dy / (6.5 * k)) ** 2 + (noise(r.xx / 3.0, r.yy / 3.0, 8) - 0.5) * 0.3 < 1) & (r.tone > 0)
    m &= (r.mat == r.id("hide")) | (r.mat == r.id("spot"))
    was = r.mat == r.id("spot")
    r.tone[m] = np.clip(r.tone[m] - 1 + 2 * was[m], 2, 5)
    r.mat[m] = r.id("pink")
    for nx, w in ((-4.6, 1.5), (3.6, 1.9)):
        cx, cy = x + nx * k, y + nx * k * tilt - 0.5
        hole = ((r.xx - cx) / (w * k)) ** 2 + ((r.yy - cy - (r.xx - cx) * 0.35) / (1.25 * k)) ** 2 <= 1
        r.lay(hole & (r.mat > 0), "maw", 1, line=False, shadow=0)
        rim = np.roll(hole, 1, 0) & ~hole & (r.mat == r.id("pink"))
        r.tone[rim] = 6


def udder(r, x, y, k=1.0):
    for dx, h in ((-5, 6), (4, 6), (-1, 8)):
        r.tube([(x + dx * k, y, 2.4 * k), (x + dx * k, y + h * k, 1.7 * k), (x + dx * k - 0.4, y + (h + 1.8) * k, 1.4 * k)], "pink")
    r.tube([(x - 5 * k, y - 1, 4 * k), (x + 1, y, 5.2 * k), (x + 6 * k, y - 2, 4 * k)], "pink")


def horns(r, near, far, back=True):
    """One of its horns: the far one goes behind its head (back), the near one in front."""
    ring = lambda t, u, x, y: np.where((t % 3.2) < 1, -0.12, 0.0)
    if back:
        p, q = far
        r.tube([(p, q, 3.6), (p + 7, q - 1, 3), (p + 12, q - 7, 2.1), (p + 12, q - 15, 0.6)], "horn", ring)
    else:
        x, y = near
        r.tube([(x, y, 3.6), (x - 8, y - 1, 3), (x - 13, y - 7, 2.1), (x - 13, y - 16, 0.6)], "horn", ring)


def mop(r, x, y, k=1.0, lift=0):
    """The leaves on its head, falling over where its eyes would be."""
    for i, (dx, dy, w) in enumerate(((17, -9, 6), (6, -17, 6.5), (-8, -15, 6), (19, 3, 6), (14, 12, 5.5), (-17, -3, 6), (-15, 9, 6), (4, 13, 6.5), (-6, 13, 6))):
        up = -4 if dy < 8 else -2
        r.leaf([(x, y), (x + dx * 0.55 * k, y + (dy * 0.45 + up) * k), (x + dx * k * 1.15, y + (dy * 1.1 - lift) * k)], w * k, "leaf", torn=1.6, seed=i, vein=3.6)
    r.leaf([(x + 2, y - 3), (x + 1, y + 3), (x - 1, y + 9)], 4 * k, "leaf", torn=1.0, seed=20, vein=3.6)


def cake(r, x, y):
    """The bait: two layers, icing running down, a cherry. x, y: the middle of its bottom edge."""
    side = r.poly([(x - 8, y - 9), (x + 7, y - 9), (x + 7, y), (x - 8, y)])
    v = 0.66 + (noise(r.xx / 1.4, r.yy / 1.4, 7) - 0.5) * 0.3 - 0.02 * (r.xx - x) - 0.03 * (r.yy - y + 9)
    r.lay(side, "cake", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int))
    r.stroke([(x - 8, y - 4), (x + 7, y - 4)], "icing", 5), r.stroke([(x - 8, y - 3), (x + 7, y - 3)], "icing", 3)
    top = r.poly([(x - 9, y - 10), (x - 1, y - 14), (x + 8, y - 10), (x + 8, y - 8), (x - 9, y - 8)])
    r.lay(top, "icing", np.where(r.yy < y - 9, 5, 4))
    for dx, h in ((-8, 3), (-5, 1), (-2, 3), (2, 1), (5, 2)):
        r.stroke([(x + dx, y - 8), (x + dx, y - 8 + h)], "icing", 4), r.dot("icing", 6, (x + dx, y - 9))
    r.tube([(x - 1, y - 15.5, 2.4)], "cherry")
    r.dot("cherry", 6, (x - 2, y - 17)), r.stroke([(x, y - 18), (x + 2, y - 21)], "vine", 3)


HIDE = bumps(6.0, 0.14, 3)


def cow_plant(how):
    r = Relief(CW, CH)
    if how == "bud":
        soil(r, 56, 98, CB, 5, 2)
        for pts in ([(76, 115, 2.4), (66, 117, 1.5), (61, 115, 0.6)], [(78, 115, 2.4), (88, 117, 1.5), (93, 114, 0.6)]):
            r.tube(pts, "vine")
        r.tube([(77, 116, 3), (75, 106, 2.6), (80, 96, 2.3), (83, 86, 2.2), (77, 80, 2.4)], "vine")
        thorn(r, 74, 107, -4, -1), thorn(r, 83, 93, 4, 0)
        r.leaf([(82, 90), (90, 84), (99, 87)], 4.5, "leaf", seed=2)
        r.tube([(79, 78, 2.2), (84, 73, 1.4), (84, 68, 0.5)], "horn")
        h = r.tube([(75, 83, 7), (68, 87, 5.6), (62, 90, 4.6)], "hide", HIDE)
        spots(r, h, ((72, 88, 4, 3), (79, 81, 3, 4)))
        muzzle(r, h, 61, 87, 0.5, 0.0)
        r.stroke([(58, 92), (63, 93), (69, 91), (74, 89)], "hide", 0)
        fangs(r, ((62, 92, 3, 1.0), (67, 92, 3, 1.0)))
        r.tube([(71, 78, 2.2), (65, 76, 1.5), (64, 71, 0.5)], "horn")
        mop(r, 75, 79, 0.52)
        return r
    soil(r, 46, 110, CB, 5, 2)
    if how == "full":
        # she is in there: its whole head is stretched round her, the stem bows under the weight
        cow_stem(r, (84, 42, 4.4), 10)
        bell(r, 95, 50)
        horns(r, None, (76, 40))
        udder(r, 60, 98, 1.15)
        h = r.tube([[(66, 62, 27), (46, 70, 25), (30, 74, 17)], [(24, 78, 13)]], "hide", HIDE)
        spots(r, h, ((76, 62, 13, 12), (52, 92, 14, 6), (46, 58, 9, 8)))
        r.stroke([(11, 81), (16, 85), (26, 88), (40, 87), (54, 82), (66, 75), (72, 68)], "hide", 0)
        r.stroke([(17, 86), (26, 89), (40, 88), (54, 83), (66, 76)], "pink", 3)
        fangs(r, ((17, 86, 6, 1.6), (26, 88, 7, 1.7), (36, 88, 6, 1.6), (46, 86, 6, 1.5), (56, 81, 5, 1.3)))
        muzzle(r, h, 22, 70, 1.15, -0.35)
        r.tube([(14, 84, 3.2), (8, 90, 3), (3, 88, 2.2), (2, 81, 0.8)], "lily")          # the end of her tail
        horns(r, (52, 41), None, False)
        mop(r, 65, 38, 1.0)
        return r
    if how in ("bait", "spit"):
        wide = 1 if how == "spit" else 0
        cow_stem(r, (78, 26, 4.4))
        bell(r, 91, 38)
        horns(r, None, (72, 28 - wide))
        udder(r, 56, 78 + wide * 2)
        r.lay(r.poly([(70, 42), (50, 38 - wide), (28, 44 - wide * 2), (22, 54), (26, 66 + wide), (46, 70 + wide), (68, 60)]), "maw", np.where(r.xx > 56, 1, np.where(r.yy > 58, 3, 2)))
        jaw = r.tube([(68, 58, 10), (52, 68 + wide, 8.5), (34, 71 + wide * 2, 7), (22, 69 + wide * 3, 6)], "hide", HIDE)
        spots(r, jaw, ((54, 74 + wide, 9, 4), (22, 73 + wide * 3, 7, 5)))
        r.tube([(58, 60, 2.2), (44, 64 + wide, 1.9), (30, 65 + wide * 2, 1.9), (19, 63 + wide * 3, 1.8)], "pink", shadow=0)
        if how == "bait":
            r.tube([(62, 55, 6), (48, 58, 5.4), (32, 57.5, 5), (16, 56.5, 4.4), (8, 55, 3)], "pink", lambda t, u, x, y: np.where(np.abs(u + 0.15) < 0.16, -0.16, 0.0))
        else:
            r.tube([(62, 56, 6), (46, 60, 5), (32, 56, 4.4), (20, 48, 3.8), (10, 49, 3), (5, 54, 1.9)], "pink", lambda t, u, x, y: np.where(np.abs(u + 0.15) < 0.16, -0.16, 0.0))
        fangs(r, ((22, 66 + wide * 3, 8, 1.8), (30, 68 + wide * 2, 7, 1.7), (38, 68 + wide * 2, 8, 1.7), (47, 66 + wide, 6, 1.5)))
        up = -4 * wide
        skull = r.tube([(70, 38, 15), (54, 34 + up * 0.5, 13.5), (38, 35 + up, 10.5), (25, 36 + up, 8.5)], "hide", HIDE)
        spots(r, skull, ((74, 44, 8, 9), (47, 33 + up, 7, 7)))
        r.tube([(56, 47 + up * 0.5, 2), (42, 46 + up, 1.8), (28, 45 + up, 1.8), (19, 43 + up, 1.6)], "pink", shadow=0)
        fangs(r, ((23, 45 + up, 6, 1.5), (32, 46 + up, 7, 1.7), (42, 47 + up, 6, 1.6), (51, 48 + up * 0.7, 5, 1.4)), False)
        muzzle(r, skull, 24, 35 + up, 0.95, -0.1)
        horns(r, (52, 24 + up * 0.5), None, False)
        mop(r, 63, 25 + up * 0.3, 1.0, 4 * wide)
        if how == "bait":
            cake(r, 15, 52)
        else:
            for x, y, k in ((8, 40, 1.2), (14, 60, 1.6), (4, 58, 1), (12, 34, 0.9), (2, 46, 0.8)):
                r.tube([(x, y, k)], "pink", lift=0.2)
        return r
    # quiet: head hanging, a lick round its mouth
    cow_stem(r, (80, 26, 4.4))
    bell(r, 91, 38)
    horns(r, None, (74, 32))
    udder(r, 54, 74, 0.95)
    jaw = r.tube([(66, 54, 11), (50, 63, 9), (34, 69, 7.5), (22, 70, 6.5)], "hide", HIDE)
    spots(r, jaw, ((24, 73, 10, 5), (56, 66, 8, 5)))
    skull = r.tube([(70, 42, 15), (56, 45, 14), (40, 53, 11), (27, 58, 9)], "hide", HIDE)
    spots(r, skull, ((72, 50, 9, 9), (46, 48, 7, 6)))
    r.stroke([(17, 65), (26, 67), (38, 65), (52, 60), (62, 56)], "pink", 2)
    fangs(r, ((20, 67, 7, 1.7), (28, 68, 8, 1.8), (37, 67, 8, 1.8), (46, 64, 7, 1.7), (55, 60, 6, 1.5)))
    muzzle(r, skull, 26, 56, 0.95, -0.4)
    r.tube([(24, 68, 2.4), (16, 68, 2.9), (12, 62, 2.6), (14, 56, 1.8), (17, 53, 1)], "pink")
    horns(r, (54, 32), None, False)
    mop(r, 64, 31)
    return r


# ---- the mandrake --------------------------------------------------------------------------------------------------------------

MW, MH = 84, 100


def wrinkled(seed):
    """Rings of skin round it, not quite level, deeper in places."""
    def tex(t, u, x, y):
        ring = ((y + (noise(x / 6.0, y / 9.0, seed) - 0.5) * 4) / 3.3) % 1.0
        deep = noise(x / 5.0, y / 3.3, seed + 3)
        return np.where((ring < 0.32) & (deep > 0.42), -0.17, np.where((ring > 0.32) & (ring < 0.6) & (deep > 0.42), 0.07, 0)) + (deep - 0.5) * 0.1
    return tex


def limb(r, pts, tips, seed=0):
    """An arm or leg that ends in roots: each tip starts on the limb and wanders off, curling."""
    for t in tips:
        r.tube(t, "root", shadow=0)
    r.tube(pts, "root", wrinkled(seed))


def crown(r, x, y, k=1.0, droop=0.0):
    # each leaf: the points it runs through from the crown, and how broad it is; the hindmost first
    leaves = (([(-9, -14), (-15, -30), (-13, -38)], 4.6), ([(9, -14), (13, -29), (20, -39)], 4.6), ([(-14, -6), (-28, -4), (-35, 6)], 4.2), ([(14, -6), (28, -5), (36, 5)], 4.2),
              ([(-12, -12), (-26, -20), (-37, -19)], 5.2), ([(12, -12), (25, -22), (37, -23)], 5.2), ([(-1, -12), (-4, -26), (1, -36)], 5.6), ([(-6, -9), (-13, -17), (-24, -29)], 5.0), ([(6, -9), (13, -18), (25, -31)], 5.0))
    for i, (pts, w) in enumerate(leaves):
        r.leaf([(x, y)] + [(x + dx * k, y + dy * k + droop * (abs(dx) / 14) ** 1.6) for dx, dy in pts], w * k, "dark leaf", torn=3.0 * k, seed=i * 3 + 2, vein=4.4, peak=0.45, lift=-0.1 if i < 4 else 0.04)
    r.tube([(x, y - 3, 2.4), (x, y + 1, 3.6)], "dark leaf", shadow=0)
    for dx, dy in ((-4, -3), (4, -4), (0, -6)):
        r.tube([(x + dx * k, y + dy * k, 1.5)], "berry", shadow=0)


def mandrake(how):
    r = Relief(MW, MH)
    x = 42
    if how == "planted":
        b = MH - 3
        r.tube([(x, b - 9, 9), (x, b - 13, 7.6), (x, b - 17, 5)], "root", wrinkled(2))
        for sx in (-4, 4):                                         # two eyes just over the edge of the soil, looking at her
            r.tube([(x + sx, b - 10, 2.2)], "tooth", lift=0.2, shadow=0)
            r.dot("spot", 1, (x + sx - 1, b - 10), (x + sx - 1, b - 9), (x + sx, b - 10), (x + sx, b - 9))
            r.stroke([(x + sx - 2, b - 13), (x + sx + 2, b - 13)], "root", 1)
        crown(r, x, b - 20, 0.9)
        soil(r, x - 21, x + 21, b, 8, 4)
        return r
    loud = how == "scream"
    y = 50                                                        # its crown sits here
    legs = (([(36, y + 25, 5.4), (30, y + 32, 3.8), (27, y + 37, 2.6)], ([(27, y + 36, 2.2), (22, y + 40, 1.3), (17, y + 40, 0.9), (15, y + 37, 0.5)], [(28, y + 36, 2), (27, y + 42, 1.1), (23, y + 44, 0.6)], [(29, y + 35, 1.8), (33, y + 41, 1), (32, y + 44, 0.5)])),
            ([(48, y + 25, 5.4), (54, y + 32, 3.8), (57, y + 37, 2.6)], ([(57, y + 36, 2.2), (62, y + 40, 1.3), (67, y + 40, 0.9), (69, y + 37, 0.5)], [(56, y + 36, 2), (57, y + 42, 1.1), (61, y + 44, 0.6)], [(55, y + 35, 1.8), (51, y + 41, 1), (52, y + 44, 0.5)])))
    if loud:
        arms = (([(35, y + 14, 3.8), (26, y + 11, 3), (19, y + 5, 2.2)], ([(19, y + 6, 1.8), (13, y + 5, 1.2), (8, y + 1, 0.8), (9, y - 3, 0.5)], [(20, y + 5, 1.7), (17, y - 1, 1.1), (18, y - 6, 0.6)], [(22, y + 8, 1.5), (16, y + 11, 0.9), (11, y + 10, 0.5)])),
                ([(49, y + 14, 3.8), (58, y + 11, 3), (65, y + 5, 2.2)], ([(65, y + 6, 1.8), (71, y + 5, 1.2), (76, y + 1, 0.8), (75, y - 3, 0.5)], [(64, y + 5, 1.7), (67, y - 1, 1.1), (66, y - 6, 0.6)], [(62, y + 8, 1.5), (68, y + 11, 0.9), (73, y + 10, 0.5)])))
    else:
        arms = (([(35, y + 15, 3.8), (28, y + 20, 3), (24, y + 26, 2)], ([(24, y + 25, 1.7), (19, y + 29, 1.1), (15, y + 28, 0.6)], [(25, y + 26, 1.6), (23, y + 32, 0.9), (20, y + 33, 0.5)])),
                ([(49, y + 15, 3.8), (56, y + 20, 3), (60, y + 26, 2)], ([(60, y + 25, 1.7), (65, y + 29, 1.1), (69, y + 28, 0.6)], [(59, y + 26, 1.6), (61, y + 32, 0.9), (64, y + 33, 0.5)])))
    for i, (pts, tips) in enumerate((*legs, *arms)):
        limb(r, pts, tips, i)
    r.tube([(x, y + 14, 8.5), (x, y + 20, 10.5), (x, y + 25, 9.5)], "root", wrinkled(1))
    r.tube([(x, y + 1, 6), (x, y + 6, 9), (x, y + 10, 8.6)], "root", wrinkled(6))
    crown(r, x, y - 5, 1.0, droop=0 if loud else 1.6)
    fy = y + 6
    if loud:
        m = ((r.xx - x) / 4.6) ** 2 + ((r.yy - fy - 4) / 5.4) ** 2 <= 1
        r.lay(m, "maw", np.where(r.yy < fy + 1, 1, 2), inner=0, shadow=0)
        r.lay(m & (((r.xx - x) / 3.4) ** 2 + ((r.yy - fy - 9) / 3.4) ** 2 <= 1), "pink", np.where(r.yy < fy + 7, 5, 4), line=False, shadow=0)
        r.dot("tooth", 5, (x - 2, fy), (x + 2, fy))
        for s in (-1, 1):
            r.stroke([(x + s * 7, fy - 5), (x + s * 4, fy - 3)], "root", 0), r.stroke([(x + s * 7, fy - 1), (x + s * 4, fy - 3)], "root", 0)
    else:
        for s in (-1, 1):
            r.stroke([(x + s * 6, fy), (x + s * 5, fy + 1), (x + s * 3, fy + 1), (x + s * 2, fy)], "root", 0)
        r.stroke([(x - 1, fy + 5), (x + 1, fy + 5)], "root", 0), r.dot("root", 0, (x - 2, fy + 4)), r.dot("root", 0, (x + 2, fy + 4))
    for s in (-1, 1):
        r.dot("cheek", 4, (x + s * 6, fy + 3), (x + s * 7, fy + 3), (x + s * 6, fy + 4))
    return r


# ---- the sheet -----------------------------------------------------------------------------------------------------------------

INFO = json.load(open(os.path.join(GAME, "animations.json"), encoding="utf-8"))
FEET = INFO["feet_row"]
BAR = 12


def lily(name, flip=False):
    px = np.array(Image.open(os.path.join(GAME, name + ".png")).convert("RGBA"))
    return px[:, ::-1] if flip else px


def scene(w, high, *parts):
    """A stretch of desktop, art px: (picture, x, y of its bottom row); y None = on the ground, "her" = her feet on it."""
    im = Image.new("RGBA", (w, high + BAR), (74, 92, 112, 255))
    ImageDraw.Draw(im).rectangle([0, high, w, high + BAR], (32, 36, 46, 255))
    for px, x, y in parts:
        if isinstance(px, Relief):
            px.tidy()
            px = px.picture()
        rows = np.where(px[..., 3].any(1))[0]
        p = Image.fromarray(np.ascontiguousarray(px))
        layer = Image.new("RGBA", im.size)
        layer.paste(p, (int(x), int(high - 1 - FEET if y == "her" else (high - 1 if y is None else y) - rows[-1])))
        im.alpha_composite(layer)
    return im


def build(out):
    side, held = lily("walk_side_00", True), INFO["present"]["hold"]
    thrown = np.array(Image.fromarray(lily("fall_plain_00")).rotate(70, Image.NEAREST, expand=True))
    low, tall = 126, 204
    rows = [
        ("Tiberium: 1 seedling   2 full grown   3 chopped   4 burnt out", [scene(84, 88, (tiberium(k), 4, None)) for k in ("seedling", "grown", "chopped", "burnt")]),
        ("Tiberium: the field at its widest", [scene(336, low, (side, -10, "her"), (tiberium("field"), 98, None))]),
        ("Cow plant: 1 bud   2 the bait   3 gulp", [scene(76, low, (cow_plant("bud"), -40, None)), scene(224, low, (side, -14, "her"), (cow_plant("bait"), 92, None)), scene(134, low, (cow_plant("full"), 3, None))]),
        ("Cow plant: 4 out she comes   5 content", [scene(250, low, (thrown, -14, 92), (cow_plant("spit"), 118, None)), scene(134, low, (cow_plant("quiet"), 3, None))]),
        ("Mandrake: 1 planted   2 pulled   3 the find", [scene(182, tall, (side, -10, "her"), (mandrake("planted"), 92, None)),
            scene(126, tall, (lily("present_00"), 6, "her"), (mandrake("scream"), 6 + held[0] - MW / 2, tall - 1 - FEET + held[1] + 6)), scene(90, tall, (mandrake("asleep"), 3, None))]),
    ]
    z, gap = 3, 14
    width = max(sum(s.width * z + gap for s in r) for _, r in rows) + gap
    im = Image.new("RGB", (width, sum(r[0].height * z + 40 for _, r in rows) + gap), (240, 236, 226))
    d = ImageDraw.Draw(im)
    y = gap
    for title, row in rows:
        d.text((gap, y), title, (40, 30, 24), font_size=18)
        x = gap
        for s in row:
            im.paste(s.resize((s.width * z, s.height * z), Image.NEAREST).convert("RGB"), (x, y + 26))
            x += s.width * z + gap
        y += row[0].height * z + 40
    os.makedirs(out, exist_ok=True)
    im.save(os.path.join(out, "event_plants_sheet.png"))


if __name__ == "__main__":
    build(sys.argv[1])
