"""The sleepy poppies (an event plant): plant_poppies_00..04 = mound, sprouts, nodding buds, in bloom, only seed heads left;
drowse_00..07 = in bloom, breathing slowly (closing 0-3, opening 4-7); drowse_dust_00..02 = what drifts from them;
drowse_dream_00 = the cloud of a dream (what is in it is put there by the game), drowse_dream_01..02 = the bubbles that lead up to it.
Usage: python -I lily_poppies.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import Relief, noise, ramp

W, H = 80, 72
BASE = H - 3
N = 8
ramp("poppy", "38040f", "74081c", "a8142a", "d42438", "ee4650", "ff7c74", "ffb8a4")
ramp("poppy back", "28030e", "500618", "7c0e22", "a81a30", "c8303e", "e65a58", "ff948a")
ramp("heart", "0c0614", "160c24", "28143c", "401f5c", "643488", "9458b8", "cc98e8")
ramp("anther", "3a2408", "6c4810", "a07820", "d0a438", "f0cc60", "ffe898", "fffad0")
ramp("poppy stalk", "10240c", "20401a", "346028", "4c8038", "6ca04c", "94c068", "c4e098")
ramp("pod", "26280c", "444818", "687028", "8c9440", "b0b45c", "d0d084", "f0ecb8")
ramp("cloud", "3c3468", "8c84bc", "aca4d8", "c8c4ec", "e0dcf8", "f2f0ff", "ffffff")
MIDDLE = W // 2


def stalk(r, x, end, bend, top=1.4):
    """From the ground up and over; little hairs on it."""
    ex, ey = end
    way = [(x, BASE, 1.9), (x + (ex - x) * 0.25 - bend, (BASE + ey) / 2 + 4, 1.6), (x + (ex - x) * 0.7 - bend * 0.3, ey - 3, top), (ex, ey, top)]
    r.tube(way, "poppy stalk", lambda t, u, a, b: np.where(np.floor(t) % 5 == 0, 0.12, 0))


def bloom(r, x, y, size, lean, wide):
    """Seen a little from above. wide 0..1 = how far it has opened."""
    a0 = np.radians(lean)
    c, s = np.cos(a0), np.sin(a0)

    def at(dx, dy):
        return x + (dx * c - dy * s) * size, y + (dx * s + dy * c) * size
    crease = lambda k: (lambda t, u, a, b: (noise(a / 1.7 + k * 7, b / 3.4, k) - 0.5) * 0.3)
    w = 0.72 + 0.28 * wide
    def petal(points, mat, k, lift=0.0):
        r.tube([(*at(px, py), rad * size) for px, py, rad in points], mat, crease(k), gain=0.85, lift=lift)
    petal([(-5 * w, -5, 5.4), (0, -8.5 + 2 * (1 - wide), 6.2), (5 * w, -5, 5.4)], "poppy back", 1, -0.02)
    petal([(-4, 0, 4), (-10 * w, -3.5, 5.6), (-12.5 * w, -4.5, 4.6)], "poppy", 2, 0.02)
    petal([(4, 0, 4), (10 * w, -3.5, 5.6), (12.5 * w, -4.5, 4.6)], "poppy", 3, -0.08)
    if wide > 0.15:                              # the dark heart, and the ring of gold round it
        hx, hy = at(0, -3.2)
        r.tube([(*at(-3 * w, -3), 3.6 * size * (0.6 + 0.4 * wide)), (*at(3 * w, -3), 3.6 * size * (0.6 + 0.4 * wide))], "heart", gain=0.7, inner=1)
        r.tube([(hx, hy, 1.9 * size)], "poppy stalk", gain=0.9, inner=None, line=False)
        for i in range(9):
            a = 2 * np.pi * i / 9 + a0
            r.dot("anther", 5 if i % 2 else 4, (round(hx + 4.4 * w * size * np.cos(a)), round(hy + 2.9 * size * np.sin(a))))
    front = 2.4 - 5.5 * (1 - wide)
    petal([(-7.5 * w, 1.2 + front * 0.3, 4.0), (0, front + 1.4, 5.0), (7.5 * w, 1.2 + front * 0.3, 4.0)], "poppy", 4, 0.05)


def bud(r, x, y, size):
    """Hanging, a slit of red in its green."""
    r.tube([(x, y, 3.0 * size), (x + 1, y + 5 * size, 3.9 * size), (x, y + 10 * size, 2.0 * size)], "poppy stalk", lambda t, u, a, b: np.where((np.floor(a) + np.floor(b)) % 4 == 0, 0.14, 0))
    r.tube([(x - 1, y + 4 * size, 0.8), (x - 0.5, y + 10 * size, 1.0)], "poppy", line=False, shadow=0)


def pod(r, x, y, size):
    r.tube([(x, y + 4 * size, 1.6 * size), (x, y, 4.2 * size)], "pod", lambda t, u, a, b: np.where(np.floor(a - x) % 3 == 0, -0.12, 0))
    r.tube([(x - 4 * size, y - 4 * size, 1.3), (x, y - 5 * size, 1.5), (x + 4 * size, y - 4 * size, 1.3)], "pod", lift=0.12)


def leaves(r, much=1.0):
    for x, tip, high, seed in ((MIDDLE - 9, -20, 9, 3), (MIDDLE + 9, 21, 7, 5), (MIDDLE - 2, -12, 17, 7), (MIDDLE + 3, 14, 15, 9)):
        r.leaf([(x, BASE - 1), (x + tip * 0.45 * much, BASE - high * much - 3), (x + tip * much, BASE - high * 0.55 * much)], 4.0 * much + 0.6, "leaf", torn=2.6, seed=seed, vein=3.0)


# x at the ground, where the head is (from the middle, above the ground), its size, how it leans, its bend, when it breathes
FLOWERS = ((-5, -20, 34, 0.86, -16, 4, 0.0), (6, 19, 29, 0.8, 18, -4, 0.35), (0, 1, 47, 1.05, 4, 3, 0.15))


def figure(f):
    r = Relief(W, H)
    leaves(r)
    for x, hx, hy, size, lean, bend, late in FLOWERS:
        p = 2 * np.pi * ((f + 0.5) / N - late * 0.5)
        breath = 0.5 + 0.5 * np.cos(p)           # 1 = open, head up
        sink = (1 - breath) * 3.2
        ex, ey = MIDDLE + hx + np.sign(hx) * (1 - breath) * 1.6, BASE - hy + sink
        stalk(r, MIDDLE + x, (ex, ey + 3), bend)
        bloom(r, ex, ey, size, lean + np.sign(lean) * (1 - breath) * 9, 0.35 + 0.65 * breath)
    ep.soil(r, MIDDLE - 18, MIDDLE + 18, BASE, 4, 12)
    return r.ground(BASE)


def young(k):
    r = Relief(W, H)
    if k == 0:
        ep.soil(r, MIDDLE - 16, MIDDLE + 16, BASE, 6, 12)
        for x in (-8, 0, 8):
            r.dot("poppy", 5, (MIDDLE + x, BASE - 6 + abs(x) // 4)), r.dot("poppy", 3, (MIDDLE + x + 1, BASE - 6 + abs(x) // 4), (MIDDLE + x, BASE - 5 + abs(x) // 4))
        return r.ground(BASE)
    if k == 1:
        leaves(r, 0.62)
    elif k == 2:
        leaves(r, 0.9)
        for x, hx, hy, size in ((-5, -17, 27, 0.8), (6, 16, 23, 0.8), (0, 3, 40, 1.0)):
            ex, ey = MIDDLE + hx, BASE - hy
            stalk(r, MIDDLE + x, (ex, ey), 3 if hx < 0 else -3)
            bud(r, ex + np.sign(hx), ey, size)
    else:
        leaves(r, 0.86)
        for x, hx, hy, size in ((-5, -18, 32, 0.85), (6, 17, 27, 0.8), (0, 1, 46, 1.05)):
            stalk(r, MIDDLE + x, (MIDDLE + hx, BASE - hy + 4), 3 if hx < 0 else -3)
            pod(r, MIDDLE + hx, BASE - hy, size)
        for x, y in ((-25, 1), (-14, 2), (12, 1), (24, 2)):       # fallen petals
            r.tube([(MIDDLE + x - 3, BASE - y, 1.4), (MIDDLE + x + 2, BASE - y - 1, 2.0)], "poppy", gain=0.8)
    ep.soil(r, MIDDLE - 18, MIDDLE + 18, BASE, 4 if k > 1 else 5, 12)
    return r.ground(BASE)


def rows(lines, inks):
    px = np.zeros((len(lines), len(lines[0]), 4), np.uint8)
    for y, row in enumerate(lines):
        for x, ch in enumerate(row):
            if ch in inks:
                h = inks[ch]
                px[y, x] = [int(h[k:k + 2], 16) for k in (0, 2, 4)] + [255]
    return px


DUST = ([".v.", "vwv", ".v."], [".gg.", "gwyg", "gyyg", ".gg."], ["vv", "vw"])
INK = {"v": "9458b8", "w": "fff4d8", "g": "c88a30", "y": "ffdc78"}


def dream(k):
    if k:
        r = Relief(11, 11)
        r.tube([(5, 5, (3.4, 2.0)[k - 1])], "cloud", gain=0.6, lift=0.2)
        a = np.array(r.picture())
        ys, xs = np.nonzero(a[..., 3])
        return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    r = Relief(52, 40)
    r.tube([[(x, y, q)] for x, y, q in ((13, 22, 9), (22, 14, 10), (34, 14, 9.5), (41, 22, 8), (33, 28, 8.5), (21, 28, 9), (27, 21, 11))], "cloud", gain=0.5, lift=0.2)
    inside = ((r.xx - 26.5) / 15) ** 2 + ((r.yy - 21) / 11.5) ** 2 <= 1
    r.lay(inside, "cloud", 5, line=False, shadow=0)      # a calm middle for what she dreams of
    a = np.array(r.picture())
    ys, xs = np.nonzero(a[..., 3])
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def pictures():
    cut = lambda r: np.array(r.picture())[:BASE + 1]
    for i, r in enumerate((young(0), young(1), young(2), figure(0), young(4))):
        yield f"plant_poppies_{i:02d}", cut(r)
    for f in range(N):
        yield f"drowse_{f:02d}", cut(figure(f))
    for i, d in enumerate(DUST):
        yield f"drowse_dust_{i:02d}", rows(d, INK)
    for i in range(3):
        yield f"drowse_dream_{i:02d}", dream(i)


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 4, {n: Image.fromarray(np.ascontiguousarray(p)) for n, p in pictures()}
    im = Image.new("RGBA", (5 * W * z, 3 * H * z), (74, 92, 112, 255))
    for j, row in enumerate(([f"plant_poppies_{i:02d}" for i in range(5)], [f"drowse_{i:02d}" for i in (0, 2, 4, 6)] + ["drowse_dream_00"], ["drowse_dream_01", "drowse_dream_02"] + [f"drowse_dust_{i:02d}" for i in range(3)])):
        for i, n in enumerate(row):
            p = pics[n]
            im.alpha_composite(p.resize((p.width * z, p.height * z), Image.NEAREST), (i * W * z, j * H * z))
    im.convert("RGB").save(os.path.join(out, "poppies.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
