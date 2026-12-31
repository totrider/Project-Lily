"""The bomb flower (an event plant): plant_bomb_flower_00..04 = mound, sprouts, in bud, ripe, plucked;
bombbit_ripe_00..02 = the ripe one, its blossom nodding left, not at all, right;
bombbit_bomb_00..07 = the bomb alone, turned an eighth further to the right each time (the light stays where it is), bombbit_warm / hot / white_00..07 = flushed, more and more
(all of them without the wick: the game draws that, as it burns down), bombbit_spark_00..05 = the fire at its end;
bombbit_blast_00..08 = the blast (its middle bottom is the ground), bombbit_crater_00 = what it leaves, bombbit_clod_00..02 = earth it throws up,
bombbit_shard_00..03 = bits of gem.
Usage: python -I lily_bomb.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import RAMPS, Relief, grown, noise, ramp

W, H = 76, 64
BASE = H - 3
MIDDLE = W // 2
ROUND = 13                                      # the bomb's radius
CELL = 52                                       # the bomb alone: a square, the bomb in its middle
CURL = ((0, 12.5), (3.0, 18), (1.8, 24), (-3.0, 28), (-1.0, 34))      # the wick: aside, and along from the bomb's middle (BombWindow.cs has the same)
ramp("shell", "080a1c", "121834", "1c2850", "2a3c74", "4058a0", "6c8ad0", "c4dcff")
ramp("warm", "14041c", "340a30", "601440", "94204c", "c83c54", "f07868", "ffd0b8")
ramp("hot", "3c0408", "7c0c10", "b81c14", "e4401c", "fc7c30", "ffb860", "fff0c0")
ramp("white", "c04818", "f08830", "ffc058", "ffe48c", "fff4c0", "fffce8", "ffffff")
ramp("petal", "5a1208", "98240c", "cc4010", "ec6418", "fc9030", "ffbc58", "ffe8a0")
ramp("heart", "4a2404", "845008", "b8800c", "e0ac1c", "f8d040", "ffec80", "fffcd0")
ramp("wick", "2c2010", "5c4828", "84704a", "a89468", "c8b88c", "e4d8b4", "fcf8e4")
ramp("fire", "7a1c04", "b43408", "e05c10", "f88c1c", "ffbc34", "ffe470", "fffce0")
ramp("smoke", "3a3444", "5a5262", "7c7482", "9c96a0", "bcb6bc", "d8d4d6", "f2f0ee")
ramp("dust", "4a3626", "78603f", "9a8058", "b89e74", "d0ba92", "e4d4b2", "f6ecd4")
ramp("soot", "0a080a", "161216", "241c20", "34282a", "463634", "5c4840", "786050")
ramp("ruby shard", "4c0416", "8c0c28", "c41c3c", "ec4058", "ff7c88", "ffb8bc", "fff0f0")
ramp("sky shard", "0a2850", "14508c", "2080c4", "40b0ec", "80d8ff", "bcf0ff", "f4ffff")
ramp("moss shard", "0a3c1c", "14682c", "209844", "3cc864", "7cec94", "b8fcc0", "f2fff2")
ramp("sun shard", "5a3004", "985c08", "d08c10", "f4bc28", "ffdc60", "fff0a4", "fffce8")


def bomb(r, x, y, turn=0.0, nod=0.0, skin="shell", wick=True):
    """A round, heavy fruit in ribs, a blossom for a cap, and out of it a long curled stamen: the wick. turn, nod: radians."""
    out = lambda along, side: (x + along * np.sin(turn) + side * np.cos(turn), y - along * np.cos(turn) + side * np.sin(turn))
    ribs = lambda t, u, a, b: _ribs(a - x, b - y, turn)
    r.tube([(x, y, ROUND)], skin, ribs, gain=1.0, lift=-0.06)
    if skin == "shell":                                  # the shine of a polished shell
        for dx, dy, tone in ((-6, -6, 6), (-5, -7, 6), (-7, -5, 6), (-6, -7, 5), (-7, -6, 5), (-4, -7, 5), (-7, -4, 5), (5, 8, 4), (6, 7, 4), (7, 6, 4)):
            r.dot("shell", tone, (x + dx, y + dy))
    n = turn + nod
    for k in (-2.0, 2.0, -1.25, 1.25, -0.5, 0.5):            # the petals, lying over its shoulder
        ax, ay = out(ROUND - 2.5, k * 1.2)
        a = turn + k * 0.86 + nod * 0.5
        r.leaf([(ax, ay), (ax + 5 * np.sin(a) , ay - 5 * np.cos(a)), (ax + 9.5 * np.sin(a + k * 0.16), ay - 9.5 * np.cos(a + k * 0.16) + 0.8)],
               3.3, "petal", vein=9, peak=0.55, lift=0.06 - 0.03 * abs(k))
    ax, ay = out(ROUND - 0.5, 0)
    r.tube([(ax, ay, 2.6)], "heart", lambda t, u, a, b: np.where((np.floor(a) + np.floor(b)) % 2 == 0, -0.12, 0.08), lift=0.1)
    if not wick:
        return
    line = []
    for side, along in CURL:                     # it nods from the blossom up
        e = along - CURL[0][1]
        px, py = out(CURL[0][1], 0)
        line.append((px + e * np.sin(n) + side * np.cos(n), py - e * np.cos(n) + side * np.sin(n), 1.2))
    r.tube(line, "wick", lambda t, u, a, b: np.where(np.floor(t) % 3 == 0, -0.25, 0.08))
    r.dot("heart", 5, line[-1][:2])


def _ribs(dx, dy, turn):
    a = dx * np.cos(turn) + dy * np.sin(turn)               # across, along its own axis
    b = -dx * np.sin(turn) + dy * np.cos(turn)
    wide = np.sqrt(np.maximum(ROUND ** 2 - b * b, 1))
    lon = np.arcsin(np.clip(a / wide, -1, 1))
    v = np.where(np.abs(((lon + 0.42) / 0.84) % 1 - 0.5) > 0.42, -0.2, 0.02)
    return v + (noise(dx / 3 + 9, dy / 3 + 9, 6) - 0.5) * 0.1


def leaves(r, much=1.0):
    """Broad, thick leaves lying round it like a nest; the front ones are drawn by nest()."""
    for x, tip, high, seed in ((-3, -30, 18, 3), (4, 31, 17, 5), (-2, -20, 27, 7), (3, 21, 26, 9)):
        r.leaf([(MIDDLE + x, BASE - 1), (MIDDLE + x + tip * 0.55 * much, BASE - high * much), (MIDDLE + tip * much, BASE - high * 0.45 * much)],
               7.0 * much + 0.4, "dark leaf", torn=2.0, seed=seed, vein=4.6, peak=0.55)


def nest(r, much=1.0):
    for x, tip, high, seed in ((-4, -25, 8, 13), (5, 26, 7, 15), (-1, -11, 6, 17), (3, 12, 6, 19)):
        r.leaf([(MIDDLE + x, BASE - 1), (MIDDLE + x + tip * 0.5 * much, BASE - high * much), (MIDDLE + tip * much, BASE - high * 0.35 * much)],
               5.2 * much + 0.4, "leaf", torn=1.8, seed=seed, vein=4.2, peak=0.5)


def plant(k, nod=0.0):
    r = Relief(W, H)
    if k == 0:
        ep.soil(r, MIDDLE - 15, MIDDLE + 15, BASE, 6, 21)
        for x in (-6, 1, 8):                     # seeds like little cannonballs
            r.tube([(MIDDLE + x, BASE - 6 + abs(x) // 5, 1.6)], "shell", lift=0.15)
        return r.ground(BASE)
    much = (0.55, 0.85, 1, 1)[k - 1]
    leaves(r, much)
    if k == 1:
        r.tube([(MIDDLE, BASE - 4, 3.2), (MIDDLE, BASE - 10, 2.6), (MIDDLE + 1, BASE - 14, 1.0)], "leaf")
        r.dot("petal", 4, (MIDDLE + 1, BASE - 15), (MIDDLE + 1, BASE - 16))
    elif k == 2:                                 # still small, its blossom shut
        r.tube([(MIDDLE, BASE - 11, 8.5)], "shell", lambda t, u, a, b: _ribs((a - MIDDLE) * 1.5, (b - BASE + 11) * 1.5, 0), lift=-0.02)
        for q in (-1, 1, 0):
            r.tube([(MIDDLE + q * 2.6, BASE - 18, 2.6), (MIDDLE + q * 2.4, BASE - 22, 2.4), (MIDDLE, BASE - 27, 0.8)], "petal", lift=-0.04 * abs(q))
    elif k == 3:
        bomb(r, MIDDLE, BASE - 15, 0, nod)
    else:                                        # the place where it sat, and the torn stalk
        r.tube([(MIDDLE, BASE - 2, 3.4), (MIDDLE + 1, BASE - 8, 2.6), (MIDDLE + 1, BASE - 11, 2.4)], "vine")
        r.dot("vine", 6, (MIDDLE, BASE - 13), (MIDDLE + 2, BASE - 14), (MIDDLE + 1, BASE - 13))
    nest(r, much)
    ep.soil(r, MIDDLE - 15, MIDDLE + 15, BASE, 3 if k > 1 else 5, 21)
    return r.ground(BASE)


def alone(k, skin):
    r = Relief(CELL, CELL)
    bomb(r, CELL / 2 - 0.5, CELL / 2 - 0.5, k * np.pi / 4, 0, skin, wick=False)
    return r


def spark(k):
    """The fire at the end of the wick: a white heart, rays that jump about, a faint glow round it."""
    n, rng = 21, np.random.default_rng(40 + k)
    yy, xx = np.mgrid[0:n, 0:n] - n // 2
    d, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    first = rng.uniform(0, np.pi)
    reach = 2.6 + 0 * d
    for i in range(6):
        off = np.angle(np.exp(1j * (a - first - i * np.pi / 3 - rng.uniform(-0.3, 0.3))))
        long = (8.6 if i % 2 == k % 2 else 5.2) * rng.uniform(0.8, 1.05)
        reach = np.maximum(reach, np.where(np.abs(off) * d < 0.75, long, 0))
    px = np.zeros((n, n, 4), np.uint8)
    px[d < 9.5] = (255, 170, 50, 34)
    px[d < 6.2] = (255, 200, 80, 70)
    for share, colour in ((1.0, (248, 124, 24)), (0.78, (255, 190, 48)), (0.55, (255, 236, 130)), (0.36, (255, 255, 246))):
        px[d <= reach * share] = (*colour, 255)
    px[d < 1.9] = (255, 255, 255, 255)
    return px


# ---- the blast -----------------------------------------------------------------------------------------------------------------

BW, BH, STEPS = 148, 118, 9
_rng = np.random.default_rng(12)
# puffs: which way, how far they get, how big they grow, how early they are gone
PUFFS = [(a + _rng.uniform(-0.1, 0.1), _rng.uniform(0.78, 1.05), _rng.uniform(0.7, 1.05), _rng.uniform(0, 0.3)) for a in np.linspace(0.0, np.pi, 11)]
PUFFS += [(a + _rng.uniform(-0.1, 0.1), _rng.uniform(0.42, 0.62), _rng.uniform(0.9, 1.2), _rng.uniform(0.1, 0.4)) for a in np.linspace(0.25, np.pi - 0.25, 7)]
PUFFS += [(a, 0.16, 1.15, 0.45) for a in (0.7, 2.4)]


# the same in the air (a chest that goes off over her head): puffs all the way round, no dust
AIR = [(a + 0.17, PUFFS[(i * 4) % 11][1] * (0.82, 1.0, 0.9)[i % 3], PUFFS[(i * 7) % 11][2] * (1.05, 0.8, 0.95)[i % 3], PUFFS[(i * 3) % 11][3]) for i, a in enumerate(np.linspace(0.0, 2 * np.pi, 14)[:-1])]
AIR += [(a, 0.46 + 0.08 * (i % 2), 1.0 - 0.12 * (i % 2), 0.12 * (i % 3)) for i, a in enumerate(np.linspace(0.5, 0.5 + 2 * np.pi, 7)[:-1])] + [(0.0, 0.0, 1.15, 0.0)]


def puff(r, x, y, size, heat, mat="smoke"):
    """A round, soft billow: lit from the upper left, its middle still burning as far as the heat reaches. heat: per pixel."""
    dx, dy = (r.xx - x) / size, (r.yy - y) / size
    d = np.hypot(dx, dy)
    m = (d < 1) & (r.yy <= BH - 1)
    if not m.any():
        return
    nz = np.sqrt(np.maximum(1 - d * d, 0))
    v = 0.60 - 0.34 * dx - 0.44 * dy - 0.10 * (1 - nz)
    v = v + (noise(r.xx / 3.5, r.yy / 3.5 + size, 9) - 0.5) * 0.16
    fire = heat > 0
    v = np.where(fire, 0.12 + 0.55 * nz + 0.75 * heat, v)
    r.lay(m, mat, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), shadow=0, inner=None)
    # where it lies on another: a crease only on its lower right, so that the cloud holds together
    crease = m & (d > 1 - 1.1 / size) & (dx + dy > 0.35)
    tone = np.maximum(1, r.tone - 1)
    r.tone[crease] = tone[crease]
    r.swap(m & fire, mat, "fire")


def cloud(r, balls, heat, thin):
    """The smoke when the fire has gone out of it: the puffs run together into one soft cloud that frays and tears as it thins (0..1)."""
    field = np.zeros(r.xx.shape)
    for x, y, size in balls:
        field += np.maximum(0, 1 - ((r.xx - x) ** 2 + (r.yy - y) ** 2) / (size * 1.45) ** 2) ** 2
    fray = noise(r.xx / 7 + 40, r.yy / 5 + thin * 2, 21) * 0.65 + noise(r.xx / 3.2, r.yy / 2.6 + thin * 3, 22) * 0.35
    body = field - 0.24 - thin * 0.9 * fray
    m = (body > 0) & (r.yy <= BH - 1)
    if not m.any():
        return
    high = np.minimum(np.maximum(body, 0), 1.2) + 0.5 * fray
    for _ in range(3):                           # soft: a cloud has no creases
        high = (high + np.roll(high, 1, 0) + np.roll(high, -1, 0) + np.roll(high, 1, 1) + np.roll(high, -1, 1)) / 5
    gy, gx = np.gradient(high)
    v = 0.60 + 1.5 * (gx + 1.25 * gy) + 0.10 * thin
    fire = heat > 0
    r.lay(m, "smoke", 1 + np.floor(np.clip(np.where(fire, 0.35 + 0.75 * heat, v), 0.2, 0.999) * 6).astype(int), shadow=0, inner=None)
    r.swap(m & fire, "smoke", "fire")


def blast(k, air=False):
    """A ball of fire that bulges and breaks into puffs; it cools from the outside, rises as smoke, and the puffs shrink away.
    Dust rolls along the ground to both sides."""
    t = (k + 0.6) / STEPS
    up = 0 if air else 1                         # how far above the point its middle is
    r = Relief(BW, 128 if air else BH)
    x0, y0 = BW / 2, 64 if air else BH - 1
    if k == 0:                                   # the flash: a star of light
        a = np.arctan2(r.yy - y0 + 12 * up, r.xx - x0)
        d = np.hypot(r.xx - x0, (r.yy - y0 + 12 * up))
        spikes = 23 + 13 * np.abs(np.cos(a * 4.5 + 0.4)) ** 5 + 5 * (noise(a * 3 + 20, a * 0, 3) - 0.5)
        r.lay(d < spikes, "fire", np.clip(8.6 - 5.2 * d / spikes, 2, 6).astype(int))
        return cut(r)
    out = 1 - (1 - min(1, t * 1.7)) ** 2.4
    from_middle = np.hypot(r.xx - x0, (r.yy - y0 + 14 * up) * 1.05)
    warm = (0.80 - t) * 1.9 - from_middle / 46 + (noise(r.xx / 6 + 3, r.yy / 6 + t * 9, 6) - 0.5) * 0.35
    order = []
    for i, (a, far, big, early) in enumerate(AIR if air else PUFFS):
        age = max(0, t - 0.42 + early * 0.3) / 0.62
        size = 17 * big * (0.5 + 0.6 * out) * (1 - age ** 1.5)
        reach = 45 * out * far * (1 + 0.16 * age)
        x, y = x0 + np.cos(a) * reach * 1.1, y0 - 11 * up - np.sin(a) * reach * 0.95 - 20 * age * (0.5 + 0.5 * np.sin(a))
        order.append((far, i, x, y, size))
    if t > 0.55:
        cloud(r, [(x, y, size) for _, _, x, y, size in order if size > 1.4], warm, (t - 0.55) / 0.45)
    else:
        for far, i, x, y, size in sorted(order, reverse=True):      # the outer ones behind
            puff(r, x, y, size, warm)
    if air:
        return cut(r)
    run = 68 * (1 - (1 - min(1, t * 1.25)) ** 2)
    cold = np.full(r.xx.shape, -1.0)
    for side in (-1, 1):
        for j in (4, 3, 2, 1, 0):
            s = (8.5 - j * 0.8) * min(1, 0.5 + t * 2) * (1 - max(0, t - 0.4) * (1.5 - j * 0.06))
            if s > 1.4:
                puff(r, x0 + side * (run - j * 6.0 - 5), y0 - s * 0.35 - (j % 2) * 1.5, s, cold, "dust")
    return cut(r)


def cut(r):
    px = np.array(r.picture())
    # crumbs of a pixel or two that hang about by themselves go
    m = px[..., 3] > 0
    near = sum(np.roll(m, d, (0, 1)).astype(int) for d in ((0, 1), (0, -1), (1, 0), (-1, 0)))
    px[m & (near < 2)] = 0
    return px


def crater():
    w, h = 58, 13
    r = Relief(w, h)
    b, m = h - 1, w / 2
    ep.soil(r, 2, w - 2, b, 8, 31)
    d = ((r.xx - m) / 17) ** 2 + ((r.yy - (b - 6.4)) / 3.0) ** 2
    dip = (d < 1) & (r.mat > 0) | (d < 0.85)
    r.lay(dip, "soot", np.where(r.yy > b - 6, 3, 1) + (noise(r.xx / 2, r.yy, 2) > 0.62), line=False, shadow=0)
    for x, y, s in ((8, 2, 2.2), (15, 1.6, 1.6), (44, 1.7, 1.8), (51, 2.2, 2.4), (30, 1.2, 1.5)):
        r.tube([(x, b - y, s)], "earth", lift=0.08)
    soot = (noise(r.xx / 3.4, r.yy / 2.4, 14) > 0.60) & (np.abs(r.xx - m) < 23)
    r.swap(soot, "earth", "soot")
    return np.array(r.ground(b).picture())


def clod(k):
    r = Relief(9, 9)
    s = (3.1, 2.4, 1.7)[k]
    r.tube([(4, 4, s), (4 + 0.8, 4 - 0.4, s * 0.8)], "earth", ep.bumps(1.6, 0.7, k), lift=0.05)
    return np.array(r.picture())


def shard(k):
    r = Relief(15, 15)
    name = ("ruby shard", "sky shard", "moss shard", "sun shard")[k]
    lean = (18, -14, 8, -22)[k]
    r.crystal(8 - lean * 0.05, 13.4, -lean, 8, 4.6, name, seed=k + 3)
    r.crystal(7 + lean * 0.04, 13.4, lean, 12, 6.2, name, seed=k)
    return np.array(r.ground(13).picture())[:14]


def pictures():
    whole = lambda r: np.array(r.picture())[:BASE + 1]
    for k in range(5):
        yield f"plant_bomb_flower_{k:02d}", whole(plant(k))
    for i, nod in enumerate((-0.38, 0, 0.38)):
        yield f"bombbit_ripe_{i:02d}", whole(plant(3, nod))
    for k in range(8):
        yield f"bombbit_bomb_{k:02d}", np.array(alone(k, "shell").picture())
        for skin in ("warm", "hot", "white"):
            yield f"bombbit_{skin}_{k:02d}", np.array(alone(k, skin).picture())
    for k in range(6):
        yield f"bombbit_spark_{k:02d}", spark(k)
    for k in range(STEPS):
        yield f"bombbit_blast_{k:02d}", blast(k)
        yield f"bombbit_airblast_{k:02d}", blast(k, True)
    yield "bombbit_crater_00", crater()
    for k in range(3):
        yield f"bombbit_clod_{k:02d}", clod(k)
    for k in range(4):
        yield f"bombbit_shard_{k:02d}", shard(k)


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 3, {n: Image.fromarray(np.ascontiguousarray(p)) for n, p in pictures()}
    rows = [[n for n in pics if n.startswith("plant_")] + ["bombbit_ripe_00", "bombbit_ripe_02"],
            [n for n in pics if "_bomb_0" in n and n.startswith("bombbit")] + ["bombbit_warm_00", "bombbit_hot_00", "bombbit_white_00"] + [f"bombbit_spark_{k:02d}" for k in range(6)],
            [f"bombbit_blast_{k:02d}" for k in range(4)], [f"bombbit_blast_{k:02d}" for k in range(4, 8)],
            ["bombbit_blast_08", "bombbit_crater_00"] + [n for n in pics if "clod" in n or "shard" in n]]
    high = [max(pics[n].height for n in row) + 6 for row in rows]
    im = Image.new("RGBA", (max(sum(pics[n].width + 6 for n in row) for row in rows) * z, sum(high) * z), (74, 92, 112, 255))
    y = 0
    for row, h in zip(rows, high):
        x = 0
        for n in row:
            p = pics[n]
            im.alpha_composite(p.resize((p.width * z, p.height * z), Image.NEAREST), (x, (y + h - 3 - p.height) * z))
            x += (p.width + 6) * z
        y += h
    im.convert("RGB").save(os.path.join(out, "bomb_flower.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
