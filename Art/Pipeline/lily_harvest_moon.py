"""The harvest moon (an event on the taskbar, Brain.HarvestMoon.cs): a big moon that climbs from behind the taskbar while a whole row of
ordinary crops grows under it.   python -I lily_harvest_moon.py <assets/ui> <assets/sprites/lily>   or   <dir> --sheet

moon_low.png / moon_high.png = the same moon deep orange near the ground and pale gold up high (the game fades from one to the other);
moon_halo.png = the light round it in steps; moon_cloud_0/1.png = thin clouds that drift across it. plant_harvest_moon_00/04 = its seeds
(they shine) and the bare earth. The crops are the ordinary ones (lily_plants.py)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
SIZE, R = 96, 46.0
HALO = 156
LOW = ["8a2c1c", "a83c1e", "c65224", "de6c2c", "ee8838", "f8a44c", "fcbe68"]      # from the shaded rim to the light
HIGH = ["b87830", "d09440", "e2ae54", "f0c66c", "f8da88", "fceaa8", "fff6cc"]
# the dark plains: x, y, half width, half height, depth (in parts of the radius, from the middle)
SEAS = [(-0.40, -0.36, 0.30, 0.22, 1.0), (-0.62, 0.02, 0.17, 0.32, 0.9), (0.02, -0.40, 0.20, 0.17, 0.95), (0.27, -0.22, 0.20, 0.17, 1.0), (0.47, -0.02, 0.17, 0.15, 0.9),
        (0.62, -0.30, 0.10, 0.09, 0.9), (0.42, 0.22, 0.12, 0.13, 0.7), (-0.22, 0.24, 0.24, 0.15, 0.8), (-0.42, 0.42, 0.12, 0.10, 0.7)]
# craters: x, y, radius in px, with rays or not
PITS = [(-0.10, 0.70, 4.2, True), (-0.30, -0.04, 2.6, True), (0.16, 0.42, 3.0, False), (0.36, 0.60, 2.4, False), (0.70, 0.18, 2.2, False), (-0.62, 0.52, 2.6, False),
        (0.22, -0.68, 2.4, False), (-0.16, -0.76, 2.0, False), (0.06, 0.06, 1.8, False)]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def soft(x, y, seed, scale):
    """Smooth noise, 0..1."""
    rng = np.random.default_rng(seed)
    g = rng.random((40, 40))
    u, v = x / scale + 9, y / scale + 9
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    at = lambda a, b: g[b % 40, a % 40]
    return (at(i, j) * (1 - fu) + at(i + 1, j) * fu) * (1 - fv) + (at(i, j + 1) * (1 - fu) + at(i + 1, j + 1) * fu) * fv


def moon(ramp):
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    x, y = xx - (SIZE - 1) / 2, yy - (SIZE - 1) / 2
    d = np.hypot(x, y)
    u, v = x / R, y / R
    nz = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
    light = 0.60 + 0.24 * nz - 0.15 * u - 0.21 * v                       # from above left; the rim falls into the deep tones
    wob = 0.34 * (soft(x, y, 3, 9) - 0.5) + 0.16 * (soft(x, y, 8, 4) - 0.5)
    sea = np.zeros_like(light)
    for cx, cy, a, b, deep in SEAS:
        q = np.hypot((u - cx) / a, (v - cy) / b) + wob
        sea = np.maximum(sea, deep * np.clip((1.12 - q) / 0.3, 0, 1))
    light -= 0.21 * sea
    light += 0.05 * (soft(x, y, 21, 6) - 0.5)
    for cx, cy, r, rays in PITS:
        px, py = x - cx * R, y - cy * R
        q = np.hypot(px, py)
        if rays:                                                         # pale streaks from the young ones
            a = np.arctan2(py, px)
            streak = np.maximum(0, np.cos(a * 7 + cx * 9)) ** 6 * np.clip(1 - (q - r) / (r * 4.2), 0, 1) * (q > r)
            light += 0.12 * streak
        side = (px * 0.6 + py * 0.8) / np.maximum(q, 0.5)                # the wall away from the light is lit, the near one dark
        light += np.where(q < r - 0.9, -0.09 - 0.05 * side * -1, 0)
        light += np.where((q >= r - 0.9) & (q <= r + 0.7), 0.13 * side + 0.05, 0)
    tone = np.clip(np.floor(light * 7), 0, 6).astype(int)
    for _ in range(2):                                                   # no lone pixels
        same = sum((np.roll(tone, s, a) == tone).astype(int) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
        near = np.round(sum(np.roll(tone, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4).astype(int)
        tone = np.where(same == 0, near, tone)
    out = np.zeros((SIZE, SIZE, 4), np.uint8)
    inside = d <= R
    out[inside, :3] = np.array([rgb(h) for h in ramp])[tone[inside]]
    out[inside, 3] = 255
    return Image.fromarray(out)


def halo():
    yy, xx = np.mgrid[0:HALO, 0:HALO]
    d = np.hypot(xx - (HALO - 1) / 2, yy - (HALO - 1) / 2) - R
    out = np.zeros((HALO, HALO, 4), np.uint8)
    out[..., :3] = rgb("ffdc90")
    for far, alpha in ((31, 9), (22, 18), (14, 30), (7, 46), (2.5, 80)):
        out[d <= far, 3] = alpha
    return Image.fromarray(out)


def cloud(seed, wide, high):
    """A long thin bank, its upper edge lit."""
    yy, xx = np.mgrid[0:high, 0:wide]
    top, low = np.full(wide, 99.0), np.full(wide, -1.0)
    rng = np.random.default_rng(seed)
    for _ in range(9):
        c, r = rng.uniform(0.16, 0.84) * wide, rng.uniform(0.10, 0.2) * wide
        t = rng.uniform(0.34, 0.75) * high * (0.55 + 0.45 * np.sin(np.pi * c / wide))
        s = np.sqrt(np.clip(1 - ((np.arange(wide) - c) / r) ** 2, 0, 1))
        on = s > 0
        top = np.where(on, np.minimum(top, high * 0.62 - t * s * 0.8), top)
        low = np.where(on, np.maximum(low, high * 0.62 + s * high * 0.24), low)
    mask = (yy >= top) & (yy <= low)
    out = np.zeros((high, wide, 4), np.uint8)
    edge = yy - top
    out[mask] = (*rgb("8c5468"), 205)
    out[mask & (edge < 4.5)] = (*rgb("b87472"), 215)
    out[mask & (edge < 2)] = (*rgb("eab088"), 225)
    return Image.fromarray(out)


def seeds(plants):
    """The ordinary patch, but what lies in it shines."""
    im = Image.open(plants / "plant_corn_00.png").convert("RGBA")
    px = im.load()
    w, h = im.size
    for x, y in ((5, h - 5), (10, h - 6), (15, h - 5)):
        for dx, dy, c in ((0, 0, "fffbe0"), (1, 0, "ffe48c"), (0, 1, "f8c050"), (1, 1, "d88c30")):
            px[x + dx, y + dy] = (*rgb(c), 255)
    for x, y in ((10, h - 11), (4, h - 9), (17, h - 10)):                # glints over them
        px[x, y] = (*rgb("fffbe0"), 255)
        if x == 10:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px[x + dx, y + dy] = (*rgb("ffe48c"), 255)
    return im


def pictures():
    yield "moon_low", moon(LOW)
    yield "moon_high", moon(HIGH)
    yield "moon_halo", halo()
    yield "moon_cloud_0", cloud(4, 86, 15)
    yield "moon_cloud_1", cloud(11, 62, 12)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    root = Path(__file__).resolve().parents[2] / "assets" / "sprites" / "lily"
    if "--sheet" in sys.argv:
        p = dict(pictures())
        sheet = Image.new("RGBA", (400, 190), (58, 70, 98, 255))
        for i, name in enumerate(("moon_low", "moon_high")):
            sheet.alpha_composite(p["moon_halo"], (10 + i * 170, 8))
            sheet.alpha_composite(p[name], (10 + i * 170 + 30, 38))
        sheet.alpha_composite(p["moon_cloud_0"], (22, 98))
        sheet.alpha_composite(p["moon_cloud_1"], (260, 60))
        sheet.alpha_composite(seeds(root), (352, 150))
        out.mkdir(parents=True, exist_ok=True)
        sheet.resize((1600, 760), Image.NEAREST).convert("RGB").save(out / "harvest_moon.png")
    else:
        plants = Path(sys.argv[2])
        for name, im in pictures():
            im.save(out / f"{name}.png")
        seeds(plants).save(plants / "plant_harvest_moon_00.png")
        Image.open(plants / "plant_corn_04.png").save(plants / "plant_harvest_moon_04.png")
