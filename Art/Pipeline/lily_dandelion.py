"""The dandelion (an event plant): plant_dandelion_00..04 = mound, leaves, in flower, the clock full of seeds, blown bare;
clock_SL = the clock: S = 0..3 how many puffs it has had (3 = bare), L = 0..4 how its stalk leans (2 = upright);
clockbit_seed_00..02 = a seed in the air (tilted left, upright, right), clockbit_wish_00..02 the golden one, clockbit_far_00..01 small ones
that are lost in the distance, clockbit_puff_00..02 = a breath of air (blowing to the right).
Usage: python -I lily_dandelion.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import Relief, noise, ramp

W, H = 72, 84
BASE = H - 3
MIDDLE = W // 2
HEAD = 58                                       # the clock's middle above the ground
ROUND = 15                                      # to the tips of its tufts
ramp("silk", "4a5474", "7a88aa", "9dabc8", "bccae0", "d6e1f0", "ecf3fb", "ffffff")
ramp("silk back", "3c4664", "5c6a8e", "7484a6", "8c9cbc", "a4b4d0", "bccae0", "d2deee")
ramp("gold silk", "6a3c08", "a86a14", "d0941e", "f0ba38", "ffd860", "fff0a0", "fffbe0")
ramp("dandy", "5c3004", "9a5a08", "cc8410", "eeb01c", "ffd23c", "ffe878", "fffac8")
ramp("dandy stalk", "1c300e", "385418", "567a26", "7a9c3a", "9cba54", "c0d67c", "e4f0b0")
ramp("core", "2c1c10", "4c3420", "6c4e30", "8e6c44", "b08c5c", "ceb080", "ecd8b0")


def leaves(r, much=1.0):
    """The lion's teeth: long, deeply cut, lying in a rosette."""
    for x, tip, high, seed in ((-4, -27, 12, 3), (5, 28, 10, 5), (-3, -19, 21, 7), (3, 19, 20, 9), (-1, -30, 4, 11), (2, 30, 4, 13)):
        r.leaf([(MIDDLE + x, BASE - 1), (MIDDLE + x + tip * 0.5 * much, BASE - high * much - 1), (MIDDLE + tip * much, BASE - high * 0.6 * much)],
               3.6 * much + 0.6, "leaf", torn=4.2, seed=seed, vein=3.4, peak=0.62)


def stalk(r, lean):
    """Hollow, smooth, paler toward the top. Gives back where the head sits."""
    top = (MIDDLE + 1 + lean * 3.2, BASE - HEAD + abs(lean) * 0.6)
    r.tube([(MIDDLE, BASE, 2.3), (MIDDLE - 1.5 + lean * 0.3, BASE - 20, 2.0), (MIDDLE + lean * 1.4, BASE - 40, 1.8), (top[0], top[1] + 3, 1.7)], "dandy stalk", lift=0.02)
    return top


def sphere(n):
    """n points spread evenly over a ball: right, down, toward us."""
    k = np.arange(n) + 0.5
    z, a = 1 - 2 * k / n, np.pi * (1 + 5 ** 0.5) * k
    q = np.sqrt(1 - z * z)
    return np.stack([q * np.cos(a), q * np.sin(a), z], 1)


COUNT = 58
SEEDS = sphere(COUNT)
# the order they go in: the upper ones first, in patches rather than one here and one there
ORDER = np.argsort([p[1] * 0.75 + (noise(p[0] * 1.6 + 5, p[1] * 1.6 + p[2] + 5, 4) - 0.5) * 1.7 for p in SEEDS])
LEFT = (COUNT, 37, 16, 0)


def light(d):
    return np.clip(0.52 - 0.30 * d[0] - 0.36 * d[1] + 0.10 * d[2], 0, 1)


def tuft(r, x, y, d):
    """One little parachute: seen from the side at the rim a fan of hairs, seen from above a star."""
    tone = int(round(3.2 + 3.2 * light(d) - (1.6 if d[2] < -0.35 else 0)))
    flat = np.hypot(d[0], d[1])
    turn = np.arctan2(d[1], d[0])
    if flat > 0.8:
        for k in (-1.05, -0.52, 0, 0.52, 1.05):
            q = 4.6 - abs(k) * 0.9
            r.stroke([(x, y), (x + q * np.cos(turn + k), y + q * np.sin(turn + k))], "silk", max(1, tone if k in (-1.05, 0, 1.05) else tone - 1))
        return
    for k in range(6):
        a = k * np.pi / 3 + d[0] * 5
        dx, dy = 2.7 * np.cos(a), 2.7 * np.sin(a)
        r.stroke([(x, y), (x + dx, y + dy)], "silk", max(2, tone - 1))
        r.dot("silk", min(6, tone + 1), (x + dx, y + dy))
    r.dot("silk", 6, (x, y))


def clock(r, top, stage):
    x, y = top
    seeds = [SEEDS[i] for i in ORDER[COUNT - LEFT[stage]:]]
    reach = ROUND - 3.6
    place = lambda p: (x + p[0] * reach, y + p[1] * reach)
    # the haze of all their silk: dim, so that one looks into it
    haze = np.zeros((H, W), bool)
    near = np.full((H, W), 99.0)
    val = np.zeros((H, W))
    for p in seeds:
        px, py = place(p)
        d = np.hypot(r.xx - px, r.yy - py)
        haze |= d <= 3.7
        val = np.where(d < near, light(p), val)
        near = np.minimum(near, d)
    if seeds:
        r.lay(haze, "silk back", np.round(1.2 + 3.4 * val - 0.9 * (near > 2.6)).astype(int), shadow=0)
    for p in seeds:                              # the stems, meeting in the middle
        if np.hypot(p[0], p[1]) > 0.45:
            px, py = place(p)
            r.stroke([(x + p[0] * 3, y + p[1] * 3), (px, py)], "silk back", 5 if p[2] > 0 else 3)
    # the little cushion they sit in, pitted where they have gone; under it the turned-down green
    for dx in (-3.6, -1.2, 1.4, 3.8):
        r.tube([(x + dx * 0.5, y + 3, 1.0), (x + dx, y + 6.5, 0.7)], "leaf", lift=0.1)
    r.tube([(x, y, 3.6)], "core", lambda t, u, a, b: np.where((np.floor(a) + np.floor(b) * 2) % 3 == 0, -0.22, 0.04))
    for p in sorted(seeds, key=lambda p: p[2]):
        if p[2] > 0.88:
            continue                             # (right in front: left out, so that the heart shows through)
        tuft(r, *place(p), p)


def flower(r, top):
    """In flower: rows of yellow tongues."""
    x, y = top
    for ring, (n, far, tone) in enumerate(((17, 12.5, 2), (15, 10.0, 3), (12, 7.0, 4), (8, 4.0, 5))):
        for i in range(n):
            a = 2 * np.pi * (i + ring * 0.5) / n
            ex, ey = x + far * np.cos(a), y + far * 0.72 * np.sin(a)
            r.tube([(x + 0.3 * (ex - x), y + 0.3 * (ey - y), 1.2), (ex, ey, 1.5)], "dandy", gain=0.45, lift=(tone - 2.6) * 0.11 - 0.10 * np.sin(a), shadow=0, inner=2 + ring // 2)
    r.tube([(x, y - 0.5, 2.6)], "dandy", lambda t, u, a, b: np.where((np.floor(a) + np.floor(b)) % 2 == 0, -0.25, 0.1), gain=0.5, lift=0.2)


def figure(stage, lean):
    r = Relief(W, H)
    leaves(r)
    clock(r, stalk(r, lean), stage)
    ep.soil(r, MIDDLE - 14, MIDDLE + 14, BASE, 4, 12)
    return r.ground(BASE)


def young(k):
    r = Relief(W, H)
    if k == 0:
        ep.soil(r, MIDDLE - 15, MIDDLE + 15, BASE, 6, 12)
        for x in (-7, 0, 7):                    # seeds with their silk still on
            y = BASE - 7 + abs(x) // 4
            r.dot("core", 2, (MIDDLE + x, y + 1)), r.dot("silk", 6, (MIDDLE + x, y - 1), (MIDDLE + x - 1, y - 2), (MIDDLE + x + 1, y - 2)), r.dot("silk", 4, (MIDDLE + x, y))
        return r.ground(BASE)
    leaves(r, 0.62 if k == 1 else 0.88)
    if k == 1:                                  # a fat bud down in the leaves
        r.tube([(MIDDLE, BASE - 6, 2.2), (MIDDLE, BASE - 11, 3.4), (MIDDLE, BASE - 15, 2.0)], "leaf", lambda t, u, a, b: np.where(np.floor(a) % 2 == 0, 0.12, -0.06))
        r.dot("dandy", 5, (MIDDLE, BASE - 17), (MIDDLE - 1, BASE - 16)), r.dot("dandy", 4, (MIDDLE + 1, BASE - 16))
    else:
        r.tube([(MIDDLE, BASE, 2.2), (MIDDLE - 1, BASE - 18, 1.9), (MIDDLE, BASE - 36, 1.8)], "dandy stalk")
        r.tube([(MIDDLE, BASE - 37, 3.2), (MIDDLE, BASE - 32, 2.2)], "leaf")
        flower(r, (MIDDLE, BASE - 41))
    ep.soil(r, MIDDLE - 14, MIDDLE + 14, BASE, 4 if k > 1 else 5, 12)
    return r.ground(BASE)


def rows(lines, inks):
    px = np.zeros((len(lines), len(lines[0]), 4), np.uint8)
    for y, row in enumerate(lines):
        for x, ch in enumerate(row):
            if ch in inks:
                h = inks[ch]
                px[y, x] = [int(h[k:k + 2], 16) for k in (0, 2, 4)] + [255]
    return px


# a parachute of silk, its stem, the seed under it (tilted right; mirrored for the left)
UPRIGHT = [".o.o.o.o.",
           "owowowowo",
           ".owwwwwo.",
           "..ohwho..",
           "...oho...",
           "....s....",
           "....s....",
           "....s....",
           "....s....",
           "...obo...",
           "...obo...",
           "....o...."]
TILTED = ["...o.o.o..",
          "..owowowo.",
          "...owwwwwo",
          "....ohwwo.",
          ".....hhwo.",
          "....s.oo..",
          "....s.....",
          "...s......",
          "..s.......",
          ".obo......",
          ".bo.......",
          "o........."]
FAR = (["wowow", ".www.", "..s..", "..s..", "..b.."], [".wow.", "..ww.", "..s..", ".s...", ".b..."])
SILK = {"o": "7a88aa", "w": "ffffff", "h": "cddaee", "s": "8c9cbc", "b": "7a5630"}
GOLD = {"o": "a86a14", "w": "fff6c4", "h": "ffd860", "s": "e0a62c", "b": "e88a1c"}
AIR = {"a": "ffffff", "b": "c4d6ec", "c": "8ea4c4"}
PUFF = (["..aab.", ".a...b", "aaab.b", "...bb.", "aab...", "..cb.."],
        ["...aaab..", "..a....b.", ".......b.", "aaaaab.b.", "......bb.", "..cc.....", "aaaaabb..", ".......c.", "....ccc.."],
        ["....aaab...", "...a....b..", ".........b.", "......b..b.", "aa..aaa.b..", "...........", "..b....bb..", "aaaa.bb..c.", ".......c.c.", "...cc..cc.."])


def pictures():
    cut = lambda r: np.array(r.picture())[:BASE + 1]
    clocks = {(s, l): cut(figure(s, l - 2)) for s in range(4) for l in range(5)}
    for i, px in enumerate((cut(young(0)), cut(young(1)), cut(young(2)), clocks[0, 2], clocks[3, 2])):
        yield f"plant_dandelion_{i:02d}", px
    for (s, l), px in clocks.items():
        yield f"clock_{s}{l}", px
    for name, ink in (("seed", SILK), ("wish", GOLD)):
        for i, px in enumerate((rows(TILTED, ink)[:, ::-1], rows(UPRIGHT, ink), rows(TILTED, ink))):
            yield f"clockbit_{name}_{i:02d}", px
    for i in range(2):
        yield f"clockbit_far_{i:02d}", rows(FAR[i], SILK)
    for i in range(3):
        yield f"clockbit_puff_{i:02d}", rows(PUFF[i], AIR)


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 4, {n: Image.fromarray(np.ascontiguousarray(p)) for n, p in pictures()}
    im = Image.new("RGBA", (5 * W * z, 3 * H * z), (74, 92, 112, 255))
    for j, row in enumerate(([f"plant_dandelion_{i:02d}" for i in range(5)], ["clock_00", "clock_04", "clock_12", "clock_22", "clock_31"], [n for n in pics if n.startswith("clockbit")])):
        x = 0
        for n in row:
            p = pics[n]
            im.alpha_composite(p.resize((p.width * z, p.height * z), Image.NEAREST), (x, j * H * z))
            x += (W if j < 2 else p.width + 6) * z
    im.convert("RGB").save(os.path.join(out, "dandelion.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
