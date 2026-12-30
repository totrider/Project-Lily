"""Event plants for the taskbar garden (review sheet): tiberium, the cow plant, the mandrake, after the user's reference pictures
and beside her at her own scale. Drawn with lily_relief.py (six tones, one light, texture).
Usage: python -I lily_event_plants.py <out_dir> [sheet | glow | spread | spread_blue]   -> event_plants_sheet.png, tiberium_glow.gif, tiberium_spread.gif
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

from lily_relief import RAMPS, Relief, noise, ramp

GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")

#            line      dark ...                                        light
ramp("tib", "0a3010", "12601c", "1f9428", "3cc838", "74ec4c", "b4fc7c", "f0ffd0")
ramp("blue", "0a1c48", "10347c", "1c58b4", "2f86e4", "5cb4fc", "a0dcff", "f0fcff")
ramp("blue glow", "0a1838", "102c60", "184c9c", "2c80dc", "5cb8ff", "a4e0ff", "ecfaff")
ramp("bark", "120e10", "221c1e", "362c2c", "4e4040", "6a5852", "8a766a", "b0998a")
ramp("flesh", "22060e", "3c0c18", "581422", "78202c", "943038", "b0484a", "cc6c64")
ramp("sac", "241a08", "40300e", "5e4a16", "7c6420", "988030", "b49c4a", "d0bc74")
ramp("stalk", "2c2818", "4a4428", "6c6440", "8e8458", "b0a674", "ccc498", "e8e2c0")
ramp("blue flesh", "04061a", "0a0e2e", "101844", "1a265e", "26387c", "384e98", "5a74b8")
ramp("blue sac", "061c2c", "0e3048", "164868", "20668a", "3088ac", "52accc", "8cd4e8")
ramp("blue stalk", "0a1022", "141e38", "202e50", "30426c", "465c88", "647ca4", "90a6c4")
ramp("blue bark", "080a12", "121622", "1e2234", "2e344a", "424a62", "5c6580", "8089a2")
ramp("ice", "0c3040", "14566c", "208498", "3cb4c4", "70dce0", "acf4f0", "e8fffc")
ramp("plum", "1c0c28", "34143e", "4e2058", "6a3074", "884a90", "a86cac", "c898c8")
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
    "big": ((-0.5, -20, 0.80, 0.28, 1), (0.16, 7, 1.16, 0.33, 1), (0.66, 26, 0.72, 0.24, 1), (-0.16, -5, 0.70, 0.27, 0), (0.36, 14, 0.42, 0.24, 0), (-0.58, -30, 0.38, 0.22, 0)),
    "mid": ((-0.42, -32, 0.84, 0.29, 1), (0.34, 12, 0.94, 0.30, 1), (0.02, -7, 0.58, 0.27, 0), (0.62, 32, 0.46, 0.22, 0), (-0.5, -20, 0.36, 0.24, 0)),
    "wide": ((0.46, 34, 0.88, 0.30, 1), (-0.22, -7, 1.02, 0.33, 1), (0.14, 10, 0.60, 0.27, 0), (-0.62, -26, 0.50, 0.24, 0)),
    "small": ((0.12, 10, 0.98, 0.38, 1), (0.5, 38, 0.64, 0.30, 0), (-0.34, -20, 0.62, 0.32, 0)),
}
GLOW = {"tib": "glow", "blue": "blue glow"}


def ringed(r, mask, x, half, line, seed, dark=0.0):
    """The hide of a pod: worn rings along `line` (0 at its lip, px), brown above, going to black bark at the bottom."""
    es = np.clip((r.xx - x) / half, -1, 1)
    turned = np.sqrt(1 - es ** 2)
    wave = (noise(r.xx / 9.0 + seed, r.yy * 0, seed) - 0.5) * 2.4
    ring = ((line + wave) / (4.6 if half > 12 else 3.6)) % 1.0
    deep = line / max(1.0, float(line[mask].max()))
    v = 0.24 + 0.42 * turned - 0.2 * es - 0.12 * deep - dark + np.where(ring < 0.3, 0.2, np.where(ring > 0.78, -0.34, 0)) + (noise(r.xx / 6.0, r.yy / 1.6, seed + 5) - 0.5) * 0.14
    r.lay(mask, "wood", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int), inner=1)
    r.swap(mask & (deep + (noise(r.xx / 4.0, r.yy / 2.0, seed + 8) - 0.5) * 0.5 > 0.62), "wood", "bark")


def tib_pod(r, x, base, half, high, crown, mat="tib", seed=0, k=1.0, tilt=0.0):
    """A round pod of ringed bark, open at the top, with crystals standing in it. k: how far they have grown. tilt: px its right
    side hangs lower."""
    lip = base - high
    ry = half * 0.27
    e = (r.xx - x) / half
    yy = r.yy - tilt * e
    glow = GLOW.get(mat)
    mouth = (e / 0.96) ** 2 + ((yy - lip) / ry) ** 2 <= 1
    r.lay(mouth, "wood", np.where(yy < lip - ry * 0.35, 5, 2), shadow=0)            # the far side of its lip
    inside = (e / 0.8) ** 2 + ((yy - lip - 0.5) / (ry * 0.72)) ** 2 <= 1
    r.lay(inside, glow or "bark", (2 + noise(r.xx / 1.4, r.yy / 1.2, seed) * 3.6).astype(int) if glow else 2, line=False, shadow=0)
    for back in (1, 0):
        for i, (at, lean, long, wide, behind) in enumerate(CROWNS[crown]):
            if behind == back:
                r.crystal(x + at * half * 0.78, lip + tilt * at * 0.78 + (0 if back else ry * 0.62), lean + tilt * 1.5, long * half * 2 * k, max(4.0, wide * half * 1.7 * (0.5 + 0.5 * k)), mat, seed + i, off=0.14 if lean >= 0 else -0.1)
    front = np.sqrt(np.clip(1 - e ** 2, 0, 1)) * ry
    line = yy - lip - front
    belly = 1 + 0.10 * np.sin(np.clip(line / high, 0, 1) * np.pi)
    es = (r.xx - x) / (half * belly)
    wall = (np.abs(es) <= 1) & (line >= -0.3) & (r.yy <= base + np.sqrt(np.clip(1 - es ** 2, 0, 1)) * ry * 0.6 - 1)
    ringed(r, wall, x, half * 1.1, line, seed)
    rim = wall & (line < 1.2)
    r.tone[rim] = np.where(es < 0.35, 6, 4)[rim]
    if glow:                                                    # its light on the lip and running down the rings
        r.swap(rim & (np.abs(es + 0.05) < 0.55), "wood", glow, 5)
        spill = wall & (line < 3.4) & (np.abs(es) < 0.8) & (noise(r.xx / 2.0, r.yy / 1.4, seed + 21) > 0.62)
        r.swap(spill, "wood", glow, 3)


def closed_pod(r, x, base, half, high, mat="tib", seed=0, slit=0.4):
    """Before it opens: a dome of bark with light in the slit at its top."""
    e = (r.xx - x) / half
    dome = np.sqrt(np.clip(1 - np.abs(e) ** 2.4, 0, 1)) * high
    m = (np.abs(e) <= 1) & (r.yy > base - dome) & (r.yy <= base + np.sqrt(np.clip(1 - e ** 2, 0, 1)) * 2)
    ringed(r, m, x, half * 1.05, (r.yy - (base - high)) * 1.0 + 2 * e ** 2 * high * 0.3, seed, 0.06)
    hole = (e / slit) ** 2 + ((r.yy - base + high - 2.4) / 2.0) ** 2 <= 1
    r.lay(hole & m, GLOW[mat], np.where(np.abs(e) < slit * 0.55, 6, 4), inner=1, shadow=0)
    for dx in (-0.55, 0.6):
        r.stroke([(x + dx * half * 0.6, base - high * 0.8), (x + dx * half, base - high * 0.45)], GLOW[mat], 3)


def roots(r, x, base, spread, seed=0, mat="tib", k=1.0):
    """Roots that leave a pod, arch over the ground and dive back in, light showing where the bark has split."""
    rng = np.random.default_rng(seed)
    for i, s in enumerate((-1, 1, -1, 1)):
        far = spread * (1.0 if i < 2 else 0.62) * rng.uniform(0.85, 1.1)
        up = rng.uniform(3, 6) * k
        pts = [(x + s * spread * 0.2, base - 3, 2.6 * k), (x + s * far * 0.55, base - up, 2.1 * k), (x + s * far * 0.82, base - 1, 1.6 * k), (x + s * far, base - up * 0.4, 1.2 * k), (x + s * far * 1.16, base + 1, 0.7)]
        m = r.tube(pts, "bark", lambda t, u, xx, yy: (noise(t / 2.4, u * 2, seed + i) - 0.4) * 0.3, lift=0.12, shadow=0)
        lit = m & (noise(r.xx / 2.3, r.yy / 1.3, seed + i + 30) > 0.66)
        r.swap(lit, "bark", GLOW[mat])
        r.tone[lit] = np.clip(r.tone[lit] + 1, 3, 5)


def specks(r, x0, x1, base, seed=0, every=1.0, mat="tib"):
    """Dust of it over the ground: denser near the middle."""
    rng = np.random.default_rng(seed)
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    for _ in range(int((x1 - x0) * every)):
        r.dot(GLOW[mat], int(rng.integers(2, 6)), (mid + half * np.clip(rng.normal(0, 0.5), -1, 1), base - int(rng.integers(0, 3))))


def moss(r, x0, x1, base, seed=0, mat="tib"):
    """What it does to the ground: a crust along it with glowing cracks."""
    edge = 1.2 + noise(r.xx / 4.0, r.xx * 0, seed) * 2.6
    fade = np.clip(np.minimum(r.xx - x0, x1 - r.xx) / 12, 0, 1)
    m = (r.yy > base - edge * fade) & (r.yy <= base) & (r.xx >= x0) & (r.xx <= x1)
    r.lay(m, "earth", 1 + (noise(r.xx / 1.8, r.yy / 1.2, seed) * 4).astype(int), inner=None, shadow=0)
    lit = m & (noise(r.xx / 2.6, r.yy / 1.1, seed + 9) > 0.55)
    r.swap(lit, "earth", GLOW[mat])
    r.tone[lit] = np.clip(r.tone[lit] + 1, 2, 5)


def twigs(r, x, base, seed=0, k=1.0):
    """A dead bush: forked, dark at the foot."""
    rng = np.random.default_rng(seed)
    for a in np.linspace(-0.8, 0.8, 5):
        a += rng.normal(0, 0.1)
        long = k * rng.uniform(13, 20)
        mx, my = x + np.sin(a * 0.7) * long * 0.55, base - np.cos(a) * long * 0.55
        r.stroke([(x, base), (mx, my)], "twig", 2)
        for fork in (-0.35, 0.3):
            r.stroke([(mx, my), (mx + np.sin(a + fork) * long * 0.5, my - np.cos(a + fork) * long * 0.5)], "twig", 4)


def motes(r, pts, mat="tib"):
    for x, y, big in pts:
        r.dot(GLOW[mat], 6, (x, y))
        if big:
            r.dot(GLOW[mat], 4, (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))


FIELD = ((30, 9, 7, "small", 4, -1.5), (62, 15, 11, "mid", 1, 0), (144, 12, 8, "small", 9, 1), (184, 17, 12, "wide", 13, 2.5), (219, 9, 6, "small", 17, 1))


def tiberium(what, mat="tib"):
    if what == "field":
        r = Relief(244, 84)
        b = 81
        moss(r, 2, 242, b, 2, mat)
        twigs(r, 88, b, 3), twigs(r, 163, b, 6, 0.8), twigs(r, 44, b, 11, 0.6), twigs(r, 204, b, 8, 0.7)
        for x, half, *_ in FIELD:
            roots(r, x, b, half + 12, x, mat, 0.8)
        for x, half, high, crown, seed, tilt in FIELD:
            soil(r, x - half - 5, x + half + 5, b, 4, seed), tib_pod(r, x, b - 2, half, high, crown, mat, seed, tilt=tilt)
        roots(r, 110, b, 40, 5, mat, 1.15), soil(r, 86, 134, b, 5, 5)
        tib_pod(r, 110, b - 2, 21, 17, "big", mat, 2)
        specks(r, 6, 238, b, 3, 0.4, mat)
        motes(r, ((18, 50, 0), (46, 34, 1), (84, 26, 0), (136, 20, 1), (154, 48, 0), (205, 30, 1), (232, 54, 0)), mat)
        return r.ground(b)
    r = Relief(84, 84)
    b, x = 81, 42
    if what == "mound":
        soil(r, 20, 64, b, 8, 5)
        for pts in ([(x - 9, b - 4), (x - 4, b - 6), (x, b - 5), (x + 3, b - 7)], [(x, b - 5), (x + 2, b - 2)], [(x + 6, b - 4), (x + 11, b - 3)]):
            r.stroke(pts, GLOW[mat], 4)
        r.dot(GLOW[mat], 6, (x, b - 5))
    elif what == "closed":
        roots(r, x, b, 20, 3, mat, 0.7), soil(r, 20, 64, b, 4, 5), closed_pod(r, x, b - 2, 14, 12, mat, 4)
    elif what == "open":
        moss(r, 10, 74, b, 4, mat), roots(r, x, b, 27, 3, mat, 0.9), soil(r, 18, 66, b, 4, 5), tib_pod(r, x, b - 2, 18, 13, "mid", mat, 1, 0.42)
    elif what == "grown":
        moss(r, 2, 82, b, 4, mat), roots(r, x, b, 34, 5, mat, 1.1), soil(r, 16, 68, b, 5, 5), tib_pod(r, x, b - 2, 21, 17, "big", mat, 2), specks(r, 6, 78, b, 2, 0.3, mat)
        motes(r, ((12, 34, 1), (74, 26, 0), (72, 46, 1)), mat)
    elif what == "chopped":
        moss(r, 8, 76, b, 4, mat), roots(r, x, b, 30, 5, mat), soil(r, 18, 66, b, 4, 5), tib_pod(r, x, b - 2, 18, 13, "mid", mat, 1, 0.24)
        for i, (dx, dy, a, l) in enumerate(((-21, 38, -50, 12), (-8, 50, -15, 14), (7, 41, 25, 10), (18, 51, 50, 13), (25, 32, 80, 10), (-27, 26, -85, 8))):
            r.crystal(x + dx, b - dy, a, l, 5.6, mat, i)
        motes(r, ((28, 24, 1), (54, 22, 0), (42, 42, 1)), mat)
    return r.ground(b)


BLUE = {"flesh": "blue flesh", "sac": "blue sac", "stalk": "blue stalk", "bark": "blue bark", "glow": "blue glow", "plum": "ice"}


def blossom(swell=0.0, spores=True, kind="tib"):
    """The tree the fields come from: a swollen body of ochre sacs in red flesh, a tuft of stalks, splayed roots.
    swell: 0..1, how far the body has drawn breath before it lets its spores go."""
    r = Relief(96, 116)
    b, x = 113, 48
    moss(r, 4, 92, b, 7)
    bark = lambda t, u, xx, yy: (noise(t / 4.0, u * 2.5, 3) - 0.5) * 0.4
    for pts in ([(40, 98, 4), (28, 103, 3.2), (17, 108, 2.2), (6, 111, 0.8)], [(56, 98, 4), (69, 103, 3.2), (79, 107, 2.2), (91, 111, 0.8)], [(20, 107, 1.8), (13, 104, 1.2), (8, 100, 0.5)],
                [(75, 105, 1.8), (82, 101, 1.2), (87, 96, 0.5)], [(44, 100, 4), (38, 108, 3), (31, 113, 1.6)], [(52, 100, 4), (58, 108, 3), (66, 113, 1.6)]):
        r.tube(pts, "bark", bark, lift=0.2)
    trunk = r.tube([(x, 109, 8), (x, 101, 8), (x, 92, 9)], "bark", bark, lift=0.14)
    lit = trunk & (noise(r.xx / 1.8, r.yy / 3.6, 17) > 0.8)
    r.swap(lit, "bark", "glow"), r.tone.__setitem__(lit, 4)
    body = r.tube([(x, 38, 12), (x, 45, 19 + swell), (x, 57, 23 + 2.4 * swell), (x, 72, 21 + 2.4 * swell), (x, 86, 13 + swell), (x, 93, 9)], "flesh", lambda t, u, xx, yy: (noise(xx / 3, yy / 3, 6) - 0.5) * 0.2)
    # the sacs: cells between ridges of flesh, squeezed toward the edges as the body turns away
    wide = np.maximum(1.0, body.sum(1)[:, None] / 2.0)
    u = np.clip((r.xx - x) / wide, -0.999, 0.999)
    ax, ay = np.arcsin(u) * 19, r.yy
    seeds = np.array([(-22, 44), (-9, 41), (7, 43), (22, 47), (-17, 57), (-1, 60), (15, 61), (28, 62), (-26, 68), (-9, 74), (7, 76), (20, 77), (-17, 83), (0, 87), (13, 89)], float)
    ds = np.sort(np.stack([np.hypot((ax - sx) * 1.15, (ay - sy) * 0.9) for sx, sy in seeds]), 0)
    cell = body & (ds[1] - ds[0] > 4.0) & (r.yy > 37) & (r.tone > 0)
    r.swap(cell, "flesh", "sac")
    r.tone[cell] = np.clip(r.tone[cell] + (noise(r.xx / 1.9, r.yy / 1.9, 8)[cell] * 2.6 - 0.8).astype(int), 1, 6)
    under = cell & ~np.roll(cell, 1, 0)
    r.tone[under] = 1                                             # the ridge above throws a shadow into the sac
    flecks = cell & (noise(r.xx / 2.2, r.yy / 2.2, 13) > 0.78)
    r.swap(flecks, "sac", "glow"), r.tone.__setitem__(flecks, 5)
    r.lay(((r.xx - x) / 12.5) ** 2 + ((r.yy - 30) / 3.6) ** 2 <= 1, "flesh", 1, shadow=0)
    rng = np.random.default_rng(4)
    for dx in (-10, -4, 3, 9, -12, -7, 0, 6, 12):
        h = rng.uniform(17, 25)
        r.tube([(x + dx * 0.9, 30, 1.7), (x + dx * 1.05, 30 - h * 0.5, 1.5), (x + dx * 1.3, 30 - h, 1.3)], "stalk", lambda t, u, xx, yy: np.where(t % 3 < 1, -0.16, 0.05), shadow=0)
    r.tube([(x - 12, 30, 2.4), (x - 7, 33, 2.8), (x, 34, 3), (x + 7, 33, 2.8), (x + 12, 30, 2.4)], "flesh", lift=0.16)
    for bx, by in ((x - 7, 104), (x + 6, 101), (x + 1, 108)):      # buds at its foot
        r.tube([(bx, by, 2.2)], "plum", lift=0.1)
    if spores:
        motes(r, ((16, 40, 1), (82, 30, 1), (78, 62, 0), (12, 72, 0), (36, 4, 0), (64, 8, 1)))
    if kind == "blue":
        r.names = [BLUE.get(n, n) for n in r.names]
    return r.ground(b)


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
    r.leaf([(104, 34 + sag), (113, 27 + sag), (126, 27 + sag)], 7, "leaf", seed=3, heart="plum")
    # a second shoot from the root
    r.tube([(84, 108, 2.4), (100, 98, 1.9), (108, 84, 1.6), (112, 70 + sag * 0.3, 1.2)], "vine")
    r.leaf([(112, 71 + sag * 0.3), (116, 62 + sag * 0.3), (124, 56 + sag * 0.3)], 4.5, "leaf", seed=6, heart="plum")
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
        r.leaf([(x, y), (x + dx * 0.55 * k, y + (dy * 0.45 + up) * k), (x + dx * k * 1.15, y + (dy * 1.1 - lift) * k)], w * k, "leaf", torn=1.6, seed=i, vein=3.6, heart="plum")
    r.leaf([(x + 2, y - 3), (x + 1, y + 3), (x - 1, y + 9)], 4 * k, "leaf", torn=1.0, seed=20, vein=3.6, heart="plum")


def cake(r, x, y):
    """The bait: a slice lying on the end of its tongue, its point toward her. x, y: the bottom of its back edge."""
    top = r.poly([(x - 21, y - 9), (x - 3, y - 16), (x + 1, y - 9)])
    side = r.poly([(x - 21, y - 9), (x + 1, y - 9), (x + 1, y), (x - 20, y)])
    v = 0.68 + (noise(r.xx / 1.4, r.yy / 1.4, 7) - 0.5) * 0.3 - 0.03 * (r.yy - y + 9)
    r.lay(side, "cake", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int))
    r.stroke([(x - 20, y - 5), (x + 1, y - 5)], "icing", 6), r.stroke([(x - 20, y - 4), (x + 1, y - 4)], "cherry", 4)
    r.lay(top, "icing", np.where(r.xx < x - 9, 5, 4), inner=2, shadow=0)
    r.stroke([(x - 21, y - 9), (x + 1, y - 9)], "icing", 6), r.stroke([(x - 20, y - 8), (x + 1, y - 8)], "icing", 3)
    for dx, h in ((-17, 2), (-12, 1), (-7, 2), (-2, 1)):
        r.stroke([(x + dx, y - 8), (x + dx, y - 8 + h)], "icing", 4)
    r.tube([(x - 5, y - 12, 2.2), (x - 5, y - 14, 1.7)], "icing", shadow=0)
    r.tube([(x - 5, y - 17, 2.5)], "cherry")
    r.dot("cherry", 6, (x - 6, y - 18)), r.stroke([(x - 4, y - 20), (x - 2, y - 23)], "vine", 3)


HIDE = bumps(6.0, 0.14, 3)


def cow_plant(how):
    r = Relief(CW + 30, CH, 30)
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
        return r.ground(CB)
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
        return r.ground(CB)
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
            r.tube([(62, 55, 6), (48, 58, 5.2), (35, 58, 3.6), (24, 56, 2.4), (12, 54, 2.0), (2, 55, 2.0), (-9, 57, 1.9), (-17, 56, 1.3)], "pink", lambda t, u, x, y: np.where(np.abs(u + 0.15) < 0.16, -0.16, 0.0))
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
            cake(r, 1, 54)
        else:
            for x, y, k in ((8, 40, 1.2), (14, 60, 1.6), (4, 58, 1), (12, 34, 0.9), (2, 46, 0.8)):
                r.tube([(x, y, k)], "pink", lift=0.2)
        return r.ground(CB)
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
    return r.ground(CB)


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


def mandrake(how, eyes="look", swing=0, gape=1.0):
    """how: planted (eyes: look, shut, wide), scream (swing: its arms up or down, px; gape: how far its mouth is open), asleep."""
    r = Relief(MW, MH)
    x = 42
    if how == "planted":
        b = MH - 3
        r.tube([(x, b - 9, 9), (x, b - 13, 7.6), (x, b - 17, 5)], "root", wrinkled(2))
        for sx in (-4, 4):                                         # two eyes just over the edge of the soil, looking at her
            if eyes == "shut":
                r.stroke([(x + sx - 2, b - 10), (x + sx - 1, b - 9), (x + sx + 1, b - 9), (x + sx + 2, b - 10)], "root", 0)
                continue
            r.tube([(x + sx, b - 10, 2.9 if eyes == "wide" else 2.2)], "tooth", lift=0.2, shadow=0)
            r.dot("spot", 1, *([(x + sx, b - 10)] if eyes == "wide" else [(x + sx - 1, b - 10), (x + sx - 1, b - 9), (x + sx, b - 10), (x + sx, b - 9)]))
            r.stroke([(x + sx - 2, b - 13 - (eyes == "wide")), (x + sx + 2, b - 13 - (eyes == "wide"))], "root", 1)
        crown(r, x, b - 20, 0.9)
        soil(r, x - 21, x + 21, b, 8, 4)
        return r.ground(b)
    loud = how == "scream"
    y = 50                                                        # its crown sits here
    legs = (([(36, y + 25, 5.4), (30, y + 32, 3.8), (27, y + 37, 2.6)], ([(27, y + 36, 2.2), (22, y + 40, 1.3), (17, y + 40, 0.9), (15, y + 37, 0.5)], [(28, y + 36, 2), (27, y + 42, 1.1), (23, y + 44, 0.6)], [(29, y + 35, 1.8), (33, y + 41, 1), (32, y + 44, 0.5)])),
            ([(48, y + 25, 5.4), (54, y + 32, 3.8), (57, y + 37, 2.6)], ([(57, y + 36, 2.2), (62, y + 40, 1.3), (67, y + 40, 0.9), (69, y + 37, 0.5)], [(56, y + 36, 2), (57, y + 42, 1.1), (61, y + 44, 0.6)], [(55, y + 35, 1.8), (51, y + 41, 1), (52, y + 44, 0.5)])))
    if loud:
        arms = (([(35, y + 14, 3.8), (26, y + 11, 3), (19, y + 5, 2.2)], ([(19, y + 6, 1.8), (13, y + 5, 1.2), (8, y + 1, 0.8), (9, y - 3, 0.5)], [(20, y + 5, 1.7), (17, y - 1, 1.1), (18, y - 6, 0.6)], [(22, y + 8, 1.5), (16, y + 11, 0.9), (11, y + 10, 0.5)])),
                ([(49, y + 14, 3.8), (58, y + 11, 3), (65, y + 5, 2.2)], ([(65, y + 6, 1.8), (71, y + 5, 1.2), (76, y + 1, 0.8), (75, y - 3, 0.5)], [(64, y + 5, 1.7), (67, y - 1, 1.1), (66, y - 6, 0.6)], [(62, y + 8, 1.5), (68, y + 11, 0.9), (73, y + 10, 0.5)])))
        bent = lambda pts: [(px, py + swing * min(1, abs(px - x) / 24), w) for px, py, w in pts]
        arms = tuple((bent(pts), [bent(t) for t in tips]) for pts, tips in arms)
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
        m = ((r.xx - x) / 4.6) ** 2 + ((r.yy - fy - 4) / (5.4 * gape)) ** 2 <= 1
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


# ---- its light, and how it moves ----------------------------------------------------------------------------------------------

SHINE = {"tib": (70, 255, 90), "blue": (70, 170, 255)}


def soft(m, reach):
    """A mask blurred by running means, reach px each way, three times."""
    for _ in range(3):
        for axis in (0, 1):
            c = np.cumsum(np.pad(m, [(reach + 1, reach) if i == axis else (0, 0) for i in (0, 1)]), axis)
            n = 2 * reach + 1
            m = (np.take(c, range(n, c.shape[axis]), axis) - np.take(c, range(0, c.shape[axis] - n), axis)) / n
    return m


class Glints:
    """When each pod gleams: at moments of its own, with uneven gaps; now and then one runs on through the whole field.
    A gleam: light climbs its deep roots (CLIMB seconds), then the crystals (SHEEN seconds). length: the loop, seconds."""
    CLIMB, SHEEN = 0.9, 1.0

    def __init__(self, places, length, seed=0):
        rng = np.random.default_rng(seed)
        self.places, self.length, self.when = places, length, [[] for _ in places]
        room = length - self.CLIMB - self.SHEEN
        for own in self.when:
            t = rng.uniform(0, 6)
            while t < room:
                own.append((t, rng.uniform(0.55, 1.0)))
                t += rng.uniform(2.4, 10)
        start, first = rng.uniform(0.35, 0.6) * length, rng.integers(len(places))
        for own, x in zip(self.when, places):                    # the one that runs through the field
            t = start + abs(x - places[first]) / 110
            own[:] = [g for g in own if abs(g[0] - t) > 2.2] + ([(t, 1.0)] if t < room else [])
        self.phase = rng.uniform(0, 1, (len(places), 2))

    def at(self, i, now):
        """(how far up its roots the light is, how far up the crystals, how strong); -1 = none there."""
        for t, strong in self.when[i]:
            u = now - t
            if 0 <= u < self.CLIMB:
                return u / self.CLIMB, -1.0, strong
            if self.CLIMB <= u < self.CLIMB + self.SHEEN:
                return -1.0, (u - self.CLIMB) / self.SHEEN, strong
        return -1.0, -1.0, 0.0

    def breath(self, i, now):
        """How bright its halo is: a slow uneven drift, and it swells with a gleam."""
        q = now / self.length
        _, up, strong = self.at(i, now)
        slow = 0.07 * np.sin(2 * np.pi * (3 * q + self.phase[i][0])) + 0.06 * np.sin(2 * np.pi * (5 * q + self.phase[i][1]))
        return 0.92 + slow + (0.42 * strong * np.sin(np.pi * up) if up >= 0 else 0)


def flicker(r, tone, on, now, length, seed, most=6):
    """The light in roots and ground: every patch at its own pace."""
    a, b = noise(r.xx / 6.0, r.yy / 4.0, seed + 3) * 5, noise(r.xx / 5.0, r.yy / 4.0, seed + 7) * 5
    q = now / length
    beat = np.sin(2 * np.pi * (4 * q + a)) * 0.8 + np.sin(2 * np.pi * (7 * q + b)) * 0.6
    r.tone[on] = np.clip(tone + np.round(beat).astype(int), 1, most)[on]


def alight(r, now=None, base=None, seed=0, most=6, glints=None, only=None, x0=0):
    """The picture with its light: a halo in four steps round the crystals. now: seconds (None = still); glints: when its pods
    gleam (only = it is this one pod; x0 = where the picture starts among their places). most: the lightest tone of the flicker."""
    base = base or r.h - 3
    tone = r.tone
    breath = 1.0
    if now is not None:
        r.tone = tone.copy()
        length = glints.length
        pods = range(len(glints.places)) if only is None else [only]
        near = np.argmin([np.abs(r.xx + x0 - glints.places[i]) for i in pods], 0)
        here = [glints.at(i, now) for i in pods]
        up, strong = np.array([h[1] for h in here])[near], np.array([h[2] for h in here])[near]
        order = np.argsort([glints.places[i] for i in pods])
        breath = np.interp(r.xx + x0, [glints.places[pods[k]] for k in order], [glints.breath(pods[k], now) for k in order])
        for kind, glow in GLOW.items():
            if kind in r.names:
                on = (r.mat == r.names.index(kind)) & (tone > 0)
                high = (base - r.yy) / 74 + (r.xx % 14) / 90          # a slanting front, as light slides over a face
                wave = np.where(up >= 0, up * 1.35 - high, -1)
                r.tone[on & (wave > 0) & (wave < 0.17)] += 1
                r.tone[on & (wave > 0.04) & (wave < 0.12) & (strong > 0.75)] += 1
                r.tone[on] = np.clip(r.tone[on], 1, 6)
            if glow in r.names:
                flicker(r, tone, (r.mat == r.names.index(glow)) & (tone > 0), now, length, seed, most)
    px = r.picture()
    r.tone = tone
    out = np.zeros(px.shape, float)
    for kind, rgb in SHINE.items():
        if kind not in r.names and GLOW[kind] not in r.names:
            continue
        lit = sum(((r.mat == r.names.index(n)) * k for n, k in ((kind, 1.0), (GLOW[kind], 0.7)) if n in r.names), np.zeros(r.mat.shape))
        glow = np.clip(soft(lit, 4) * 1.1 + soft(lit, 9) * 0.9, 0, 1) * breath
        a = np.minimum(np.floor(glow * 5) / 5 * 0.55, 0.62)
        a[base + 1:] = 0
        out[..., :3] = np.where(a[..., None] > 0, rgb, out[..., :3])
        out[..., 3] = np.maximum(out[..., 3], a * 255)
    solid = px[..., 3] > 0
    out[solid] = px[solid]
    return out.astype(np.uint8)


# ---- roots in the taskbar: only an extra, where the ground is a taskbar (the roots on top of it are always there) ----------------

DEPTH = 19                                                          # art px; a usual taskbar is 20 high


def deep(w, pods, kind="tib", k=1.0):
    """The roots under a field. Row 0 = the taskbar's top row. pods: (x, half width, seed). k: how far they have grown."""
    r = Relief(w, DEPTH + 1)
    for x, half, seed in pods:
        rng = np.random.default_rng(seed + 50)
        # where it broke through: chips and cracks along the edge
        for dx in np.linspace(-half * 0.8, half * 0.8, max(3, int(half / 3))):
            cx = x + dx + rng.normal(0, 1)
            r.stroke([(cx, 0), (cx + rng.integers(-3, 4), rng.integers(1, 4))], "bark", 0)
        count = 2 if half < 11 else 3 if half < 18 else 4
        for n in range(count):
            side = (n - (count - 1) / 2) / max(1, (count - 1) / 2)
            reach, down = k * (half * 0.55 + rng.uniform(4, 10)), k * (DEPTH - 2 - abs(side) * rng.uniform(2, 7))
            sx, thick = x + side * half * 0.5, 0.75 + half / 14
            ex = sx + side * reach + rng.normal(0, 3)
            pts = [(sx, -2, thick * 1.5), (sx + (ex - sx) * 0.2 + rng.normal(0, 1.5), down * 0.3, thick), (sx + (ex - sx) * 0.65 + rng.normal(0, 2), down * 0.62, thick * 0.75), (ex, down, 0.6)]
            for at, out in ((1, -side or 1), (2, side or -1)):               # side roots
                bx, by, _ = pts[at]
                long = k * rng.uniform(6, 13)
                r.tube([(bx, by, thick * 0.6), (bx + out * long * 0.6, by + long * 0.22, 0.8), (bx + out * long, min(DEPTH - 1, by + long * rng.uniform(0.2, 0.6)), 0.55)], "bark", lift=0.05, inner=None, shadow=0)
            r.tube(pts, "bark", lambda t, u, xx, yy: (noise(t / 3.0, u * 2, seed + n) - 0.5) * 0.3, lift=0.1, inner=1, shadow=0)
    veins = (r.mat == r.id("bark")) & (r.tone > 1) & (noise(r.xx / 2.0, r.yy / 2.6, 40) > 0.62)
    r.swap(veins, "bark", GLOW[kind], 3)
    return r


def deep_alight(r, kind, now=None, glints=None, only=None, x0=0):
    """The deep roots with a pulse of light climbing them before their pod gleams, and a faint light round them."""
    tone, mat = r.tone, r.mat
    root = r.mat > 0
    pulse = np.zeros(r.mat.shape)
    if now is not None:
        r.tone, r.mat = tone.copy(), mat.copy()
        flicker(r, tone, (mat == r.id(GLOW[kind])) & (tone > 0), now, glints.length, 5, 5)
        pods = range(len(glints.places)) if only is None else [only]
        near = np.argmin([np.abs(r.xx + x0 - glints.places[i]) for i in pods], 0)
        up = np.array([glints.at(i, now)[0] for i in pods])[near]
        far = np.abs(r.yy - (DEPTH + 3 - up * (DEPTH + 9)) + (noise(r.xx / 5.0, r.yy / 5.0, 6) - 0.5) * 3)
        pulse = np.where(up >= 0, np.clip(1 - far / 6.5, 0, 1), 0)
    px = r.picture()
    warm = np.floor(pulse * 3.99)[..., None] / 3 * 0.42            # subtle: the bark takes on some of the light, never more
    px[..., :3] = np.where(root[..., None], px[..., :3] * (1 - warm) + np.array(SHINE[kind]) * warm, px[..., :3]).astype(np.uint8)
    lit = soft(np.where(r.mat == r.id(GLOW[kind]), 0.8, 0.0) + root * pulse * 0.5, 2)
    r.tone, r.mat = tone, mat
    out = np.zeros(px.shape, np.uint8)
    a = np.floor(np.clip(lit * 1.3, 0, 1) * 4) / 4 * 0.32
    out[..., :3], out[..., 3] = SHINE[kind], a * 255
    out[root] = px[root]
    return out


def sparks(im, t, places, high, kind="tib", ox=0, base=0):
    """Motes that rise from the pods and go out, and a glint on a crystal now and then. Draws on the picture."""
    c = RAMPS[GLOW[kind]]
    d = ImageDraw.Draw(im)
    for i, x in enumerate(places):
        q = (t * (4 + i % 3) + i * 0.37) % 1.0
        px, py = ox + x + 3 * np.sin(q * 6.3 + i), base - 14 - q * high
        if q < 0.8:
            px, py = int(px), int(py)
            if 0.15 < q < 0.5:
                d.line([px - 1, py, px + 1, py], tuple(int(v) for v in c[4])), d.line([px, py - 1, px, py + 1], tuple(int(v) for v in c[4]))
            d.point([px, py], tuple(int(v) for v in c[6 if q < 0.6 else 4]))


class Spread:
    """The blossom tree seeding a field: it draws breath, lets spores go, and where one lands a mound rises, closes, opens, grows.
    Everything stops at its full size. Times in seconds."""
    W, H = 372, 152
    TREE = 212
    PUFFS = (1.4, 3.8, 6.2)
    # each pod: x, half width, height, crown, seed, tilt, which breath, how long its spore flies
    PODS = ((168, 12, 9, "small", 4, -1, 0, 1.3), (262, 14, 10, "mid", 9, 1, 0, 1.6), (134, 15, 11, "wide", 13, 0, 1, 1.7), (300, 11, 8, "small", 17, 1.5, 1, 2.0), (336, 9, 7, "small", 21, 1, 2, 2.2), (102, 9, 7, "small", 23, -1.5, 2, 2.1))
    LAST = 18.0

    def __init__(self, kind="tib"):
        self.kind, self.glow = kind, GLOW[kind]
        self.kept = {}
        self.sap = Glints([self.TREE], self.LAST)                 # light climbs the tree's roots before each breath
        self.sap.when = [[(p - 1.1, 1.0) for p in self.PUFFS]]
        self.her = lily("walk_side_00", True)
        self.glints = Glints([p[0] for p in self.PODS], self.LAST, 12)
        for i, p in enumerate(self.PODS):                         # none before it has grown
            self.glints.when[i] = [g for g in self.glints.when[i] if g[0] > self.PUFFS[p[6]] + p[7] + 2.4]

    def under_tree(self):
        r = deep(100, [(50, 19, 8)], self.kind)
        if self.kind == "blue":
            r.names = [BLUE["bark"] if n == "bark" else n for n in r.names]
        return r

    def keep(self, key, make):
        if key not in self.kept:
            self.kept[key] = make()
            self.kept[key].tidy()
        return self.kept[key]

    def pod(self, i, age):
        """How the pod looks this long after its spore came down (None = not yet)."""
        if age < 0:
            return None
        x, half, high, crown, seed, tilt = self.PODS[i][:6]
        stage = "mound" if age < 0.6 else "closed" if age < 1.3 else round(min(1.0, 0.3 + (age - 1.3) / 1.8 * 0.7) * 8) / 8

        def make():
            r = Relief(100, 84)
            b, c = 81, 50
            creep = 0.5 if stage == "mound" else 0.75 if stage == "closed" else 0.75 + 0.25 * stage
            if stage != "mound":
                moss(r, c - (half + 20) * creep, c + (half + 20) * creep, b, seed, self.kind), roots(r, c, b, (half + 13) * creep, seed, self.kind, 0.8 * creep)
            soil(r, c - half - 5, c + half + 5, b, 7 if stage == "mound" else 4, seed)
            if stage == "mound":
                r.stroke([(c - 5, b - 3), (c - 1, b - 5), (c + 4, b - 4)], self.glow, 4), r.dot(self.glow, 6, (c, b - 5))
            elif stage == "closed":
                closed_pod(r, c, b - 2, half * 0.8, high, self.kind, seed)
            else:
                tib_pod(r, c, b - 2, half, high, crown, self.kind, seed, stage, tilt)
            return r.ground(b)
        return self.keep((i, stage), make)

    def frame(self, s):
        """The picture s seconds in; None = grown, still."""
        now = 99.0 if s is None else s
        im = Image.new("RGBA", (self.W, self.H + BAR), (74, 92, 112, 255))

        ImageDraw.Draw(im).rectangle([0, self.H, self.W, self.H + BAR], (32, 36, 46, 255))

        def put(px, x, bottom):
            layer = Image.new("RGBA", im.size)
            layer.paste(Image.fromarray(np.ascontiguousarray(px)), (int(x), self.H - 1 - bottom))
            im.alpha_composite(layer)
        put(self.her, -14, FEET)
        swell = 0.0
        for p in self.PUFFS:
            if p - 0.9 < now < p:
                swell = np.sin((now - p + 0.9) / 0.9 * np.pi / 2)
            elif p <= now < p + 0.2:
                swell = -0.4
        step = round(float(swell) * 4) / 4
        put(deep_alight(self.keep("deep tree", self.under_tree), self.kind, s, self.sap, 0, self.TREE - 50), self.TREE - 50, -1)
        put(alight(self.keep(("tree", step), lambda: blossom(step, False, self.kind)), s, 113, 0, 5, Glints([0], self.LAST, 1), None, -999), self.TREE - 48, 113)
        for i, (x, *_rest) in enumerate(self.PODS):
            r = self.pod(i, now - self.PUFFS[self.PODS[i][6]] - self.PODS[i][7])
            if r is not None:
                age = now - self.PUFFS[self.PODS[i][6]] - self.PODS[i][7]
                k = round(min(1.0, max(0.0, age - 0.3) / 2.8) * 10) / 10
                if k > 0:
                    under = self.keep((i, "deep", k), lambda: deep(100, [(50, self.PODS[i][1], self.PODS[i][4])], self.kind, k))
                    put(deep_alight(under, self.kind, s, self.glints, i, x - 50), x - 50, -1)
                put(alight(r, s, 81, i, 6, self.glints, i, x - 50), x - 50, 81)
        d = ImageDraw.Draw(im)
        top = self.H - 1 - 113 + 10
        c = [tuple(int(v) for v in k) for k in RAMPS[self.glow]]
        rng = np.random.default_rng(3)
        for n, p in enumerate(self.PUFFS):
            for i, pod in enumerate(self.PODS):                         # the spores that take root
                q = (now - p) / pod[7]
                if pod[6] == n and 0 <= q < 1:
                    x = self.TREE + (pod[0] - self.TREE) * q ** 0.9
                    y = top - 26 * np.sin(min(1, q * 1.5) * np.pi / 1.5) + (self.H - 6 - top) * q ** 2.2
                    x, y = int(x + 2 * np.sin(q * 14)), int(max(3, y))
                    d.rectangle([x - 1, y - 1, x + 1, y + 1], c[4]), d.point([x, y], c[6]), d.point([(x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)], c[3])
            for _ in range(16):                                      # and those that only drift off
                a, v, life = rng.uniform(-2.6, -0.5), rng.uniform(16, 44), rng.uniform(0.7, 1.5)
                q = now - p - rng.uniform(0, 0.25)
                if 0 <= q < life:
                    x, y = self.TREE + rng.uniform(-10, 10) + np.cos(a) * v * q, top + np.sin(a) * v * q + 6 * q * q
                    d.point([int(x), int(max(0, y))], c[6 if q < life * 0.4 else 5 if q < life * 0.7 else 3])
        if s is not None:
            ripe = [p[0] for p in self.PODS if now - self.PUFFS[p[6]] - p[7] > 2.6]
            sparks(im, s / self.LAST, ripe, 38, self.kind, 0, self.H)
        return im


def save_gif(path, frames, z, ms):
    """One palette for all of it, taken from a few of the pictures."""
    some = [f.convert("RGB") for f in frames[:: max(1, len(frames) // 6)]]
    strip = Image.new("RGB", (some[0].width, some[0].height * len(some)))
    for i, f in enumerate(some):
        strip.paste(f, (0, i * f.height))
    pal = strip.quantize(255, dither=Image.Dither.NONE)
    out = [f.convert("RGB").quantize(palette=pal, dither=Image.Dither.NONE).resize((f.width * z, f.height * z), Image.NEAREST) for f in frames]
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=False)


def under_field(kind):
    return deep(244, [(110, 21, 2)] + [(x, half, seed) for x, half, _, _, seed, _ in FIELD], kind)


def glow_gif(path, length=20.0, fps=10):
    places = [110] + [f[0] for f in FIELD]
    fields = [(k, tiberium("field", k), under_field(k), Glints(places, length, 4 + 5 * i)) for i, k in enumerate(("tib", "blue"))]
    for _, f, _, _ in fields:
        f.tidy()
    frames, high = [], 96
    for j in range(int(length * fps)):
        im = Image.new("RGBA", (252, 2 * (high + BAR)), (74, 92, 112, 255))
        for i, (kind, f, under, glints) in enumerate(fields):
            y = i * (high + BAR)
            ImageDraw.Draw(im).rectangle([0, y + high, im.width, y + high + BAR], (32, 36, 46, 255))
            for px, top in ((deep_alight(under, kind, j / fps, glints), y + high), (alight(f, j / fps, 81, 0, 6, glints), y + high - 82)):
                layer = Image.new("RGBA", im.size)
                layer.paste(Image.fromarray(px), (4, top))
                im.alpha_composite(layer)
            sparks(im, j / fps / length, (24, 60, 100, 122, 150, 190, 224), 44, kind, 4, y + high)
        frames.append(im)
    save_gif(path, frames, 3, int(1000 / fps))


# ---- the sheet -----------------------------------------------------------------------------------------------------------------

INFO = json.load(open(os.path.join(GAME, "animations.json"), encoding="utf-8"))
FEET = INFO["feet_row"]
BAR = 20


def lily(name, flip=False):
    px = np.array(Image.open(os.path.join(GAME, name + ".png")).convert("RGBA"))
    return px[:, ::-1] if flip else px


def scene(w, high, *parts):
    """A stretch of desktop, art px: (picture, x, y of its bottom row); y None = on the ground, "her" = her feet on it."""
    im = Image.new("RGBA", (w, high + BAR), (74, 92, 112, 255))
    ImageDraw.Draw(im).rectangle([0, high, w, high + BAR], (32, 36, 46, 255))
    for px, x, y in parts:
        if y == "in":                                               # roots in the taskbar
            layer = Image.new("RGBA", im.size)
            layer.paste(Image.fromarray(deep_alight(*px)), (int(x), high))
            im.alpha_composite(layer)
            continue
        if isinstance(px, Relief):
            px.tidy()
            solid = px.mat > 0
            foot = np.where(solid.any(1))[0][-1]
            px = alight(px, None, foot)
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
        ("Tiberium: 1 mound   2 closed   3 opening   4 full grown   5 chopped", [scene(86, 84, ((deep(84, [(42, half, 5)], "tib", grown), "tib"), 1, "in"), (tiberium(k), 1, None)) for k, half, grown in (("mound", 6, 0.3), ("closed", 12, 0.5), ("open", 16, 0.75), ("grown", 21, 1), ("chopped", 18, 1))]),
        ("Tiberium: the field at its widest", [scene(336, low, (side, -10, "her"), ((under_field("tib"), "tib"), 90, "in"), (tiberium("field"), 90, None))]),
        ("Blue tiberium, the rare one", [scene(336, low, (side, -10, "her"), ((under_field("blue"), "blue"), 90, "in"), (tiberium("field", "blue"), 90, None))]),
        ("A blossom tree and the field it has seeded", [Spread().frame(None)]),
        ("The same in blue", [Spread("blue").frame(None)]),
        ("Cow plant: 1 bud   2 the bait   3 gulp", [scene(76, low, (cow_plant("bud"), -70, None)), scene(240, low, (side, -20, "her"), (cow_plant("bait"), 80, None)), scene(134, low, (cow_plant("full"), -27, None))]),
        ("Cow plant: 4 out she comes   5 content", [scene(250, low, (thrown, -14, 92), (cow_plant("spit"), 88, None)), scene(134, low, (cow_plant("quiet"), -27, None))]),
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
    folder, which = sys.argv[1], sys.argv[2:] or ["sheet", "glow", "spread", "spread_blue"]
    if "sheet" in which:
        build(folder)
    if "glow" in which:
        glow_gif(os.path.join(folder, "tiberium_glow.gif"))
    for name, kind in (("spread", "tib"), ("spread_blue", "blue")):
        if name in which:
            tree = Spread(kind)
            save_gif(os.path.join(folder, f"tiberium_{name}.gif"), [tree.frame(i / 10) for i in range(int(Spread.LAST * 10))], 3, 100)
