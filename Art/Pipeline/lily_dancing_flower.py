"""The dancing flower in its pot (an event plant): plant_dancing_flower_00..04 = mound, sprout in the rim, bud with shades, full grown,
danced out; groove_00..07 = swaying to its own beat, groove_08..15 = leaves up, groove_16..17 = its bow; groove_note_00..03 = notes.
Eight pictures are two beats, as her own dance is (lily_dance.py).
Usage: python -I lily_dancing_flower.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import RAMPS, Relief, noise, ramp

W, H = 84, 84
BASE = H - 3
N = 8
POT = 17                                       # the pot's rim above the ground
ramp("bloom", "4a0c3c", "8c1c60", "bc2c78", "e44890", "f870a8", "ffa0c4", "ffd4e4")
ramp("bloom back", "360a34", "641450", "882064", "b03078", "cc488c", "e470a4", "f8a4c4")
ramp("bloom tired", "38182c", "5c2c48", "7c4060", "9c5878", "b47490", "cc98ac", "e4c0cc")
ramp("face", "6c3408", "a86410", "d89420", "f4bc34", "fcd458", "ffe88c", "fff8cc")
ramp("pot", "3c140c", "6c2818", "943c22", "bc5830", "d87848", "f0a070", "fcd0a8")
ramp("shades", "08080c", "101018", "1c1c28", "34344c", "5c6488", "a8b4d8", "ffffff")
ramp("dirt", "140a08", "24140e", "342016", "4c3020", "64422e", "7c5840", "987458")


def pot(r, x, high=POT):
    top = BASE - high
    def band(y0, y1, half0, half1, mat="pot", more=0):
        t = np.clip((r.yy - y0) / max(1, y1 - y0), 0, 1)
        half = half0 + (half1 - half0) * t
        bow = 2.0 * np.sqrt(np.clip(1 - ((r.xx - x) / (half + 0.5)) ** 2, 0, 1))
        u = (r.xx - x) / half
        tone = np.select([u < -0.8, u < -0.55, u < -0.3, u < 0.15, u < 0.5, u < 0.8], [3, 5, 5, 4, 3, 2], 1) + more
        r.lay((np.abs(r.xx - x) <= half) & (r.yy >= y0 + bow) & (r.yy <= y1 + bow), mat, np.clip(tone, 1, 6))
    if high > 6:
        band(top + 4, BASE, 11, 8)
        for k in range(-9, 10, 6):             # a painted zigzag round it
            for d in range(4):
                y = top + 9 + abs(d - 2) + round(2 * np.sqrt(max(0, 1 - (k / 11) ** 2)))
                r.dot("face", 5 if k < 2 else 3, (x + k + d - 1, y))
    band(top, top + 4, 13, 13)


def shades(r, at, slip=0):
    """at(dx, dy) -> pixel. Each glass is one unturned block, so that it stays whole however the head leans."""
    L, R = at(-4.6, -2 + slip), at(4.6, -2 + slip)
    n = max(abs(R[0] - L[0]), abs(R[1] - L[1]), 1)
    for k in range(-4, n + 5):                 # the bar across, and a little past both
        q = (L[0] + (R[0] - L[0]) * k / n, L[1] + (R[1] - L[1]) * k / n - 2)
        r.dot("shades", 1, q)
    for side, (cx, cy) in ((-1, L), (1, R)):
        for dy, half in ((-2, 3), (-1, 3), (0, 3), (1, 3), (2, 2)):
            r.dot("shades", 3 if dy > 0 else 2, *[(cx + dx, cy + dy) for dx in range(-half, half + 1)])
        r.dot("shades", 1, *[(cx + dx, cy - 2) for dx in range(-3, 4)])
        r.dot("shades", 6, (cx - 1, cy - 1), (cx - 2, cy))
        r.dot("shades", 5, (cx, cy - 1), (cx - 1, cy), (cx - 2, cy + 1))


def head(r, x, y, lean, mouth="grin", mat="bloom", slip=0, size=1.0):
    a0 = np.radians(lean)
    c, s = np.cos(a0), np.sin(a0)
    tired = mat != "bloom"
    for ring, (n, far, big, m) in enumerate(((8, 12.6, 4.9, mat if tired else "bloom back"), (8, 11.2, 4.7, mat))):
        for i in sorted(range(n), key=lambda i: -np.cos(2 * np.pi * (i + 0.5 * ring) / n)):
            a = 2 * np.pi * (i + 0.5 * ring) / n + a0
            u, v = np.sin(a), -np.cos(a)
            f, sag = far * size, 2.5 * abs(u) if tired else 0
            r.tube([(x + u * 5, y + v * 5, 3.0), (x + u * f * 0.7, y + v * f * 0.7 + sag * 0.5, big * 0.85), (x + u * f, y + v * f + sag, big * (0.8 if tired else 1))],
                   m, lift=0.06 if ring else -0.04, gain=0.85, inner=1)
    r.tube([(x, y, 9.4 * size)], "face", lambda t, u, xx, yy: 0.08 + (noise(xx / 2.5, yy / 2.5, 3) - 0.5) * 0.06, gain=0.75, inner=1)

    def at(dx, dy):
        return round(x + dx * c - dy * s), round(y + dx * s + dy * c)
    if slip:                                   # its eyes shut, the shades slid down its nose
        for side in (-1, 1):
            ex, ey = at(side * 4, -4)
            r.dot("shades", 1, (ex - 1, ey), (ex, ey + 1), (ex + 1, ey + 1), (ex + 2, ey))
        shades(r, at, slip)
        return
    shades(r, at)
    mx, my = at(0, 4)
    if mouth == "grin":
        tilt = lambda dx: round(dx * s * 0.8)
        for dx in range(-4, 5):
            r.dot("shades", 1, (mx + dx, my - 1 + tilt(dx) - (abs(dx) == 4)))
            if abs(dx) < 4:
                r.dot("shades", 6, (mx + dx, my + tilt(dx)))
                r.dot("bloom" if abs(dx) < 3 else "shades", 3 if abs(dx) < 3 else 1, (mx + dx, my + 1 + tilt(dx)))
            if abs(dx) < 3:
                r.dot("shades", 1, (mx + dx, my + 2 + tilt(dx)))
    else:                                      # singing
        for dy in range(-1, 4):
            half = 1 if dy in (-1, 3) else 2
            r.dot("shades", 1, *[(mx + dx, my + dy) for dx in range(-half, half + 1)])
        r.dot("bloom", 4, (mx - 1, my + 2), (mx, my + 2), (mx + 1, my + 2))


def figure(f=None, up=False, bow=0, tired=False):
    r = Relief(W, H)
    x = W // 2
    foot = BASE - POT + 2
    p = 2 * np.pi * ((f or 0) + 0.5) / N if f is not None else 0
    side = np.sin(p) if f is not None else 0
    side = np.sign(side) * abs(side) ** 0.7
    dip = [0, 1, 2, 1][f % 4] if f is not None else 0
    if tired:
        hx, hy, lean = x + 17, foot - 7, 38
        path = [(x, foot, 2.4), (x - 1, foot - 15, 2.3), (x + 6, foot - 21, 2.2), (hx - 4, hy - 9, 2.2)]
    elif bow:
        hx, hy, lean = x + 5 * bow, foot - 36 + 7 * bow, 18 * bow
        path = [(x, foot, 2.4), (x - 3 * bow, foot - 12, 2.3), (x - 2 * bow, foot - 22 + 2 * bow, 2.3), (hx, hy + 5, 2.3)]
    else:
        hx, hy, lean = x + 8 * side, foot - (39 if up else 37) + dip, 13 * side
        path = [(x, foot, 2.4), (x - 6.5 * side, foot - 11 + dip, 2.3), (x - 1.5 * side, foot - 24 + dip, 2.3), (hx, hy + 6, 2.3)]
    r.lay(((r.xx - x) / 11.5) ** 2 + ((r.yy - (BASE - POT + 1)) / 2.4) ** 2 <= 1, "dirt", 3, shadow=0)
    r.tube(path, "leaf", lambda t, u, a, b: np.where(np.floor(t) % 6 == 0, -0.12, 0))
    mx, my = path[1][0] + 1.0 * side, path[1][1] + (0 if tired else 1)
    for s in (-1, 1):                          # its leaves are its arms
        if tired:
            way = [(mx, my + 4), (mx + s * 8, my + 5), (mx + s * 15, my + 12)]
        elif bow:
            way = [(mx, my), (mx + s * 9, my + (2 if s > 0 else -4)), (mx + s * 15, my + (3 if s > 0 else -9))]
        elif up:
            way = [(mx, my), (mx + s * 14, my - 2), (mx + s * 23 + 3 * side, my - 13 - 3 * s * side)]
        else:
            k = s * side                       # the arm on its side goes up, the other down
            way = [(mx, my), (mx + s * 11, my - 1 - 1 * k), (mx + s * 21, my - 2 - 8 * k)]
        r.leaf(way, 4.4, "leaf", torn=0.4, seed=4 + s)
    if tired:
        pot(r, x)
        head(r, hx, hy, lean, mat="bloom tired", slip=4)
    else:
        head(r, hx, hy, lean, "sing" if up or (f is not None and f % 4 == 2) else "grin")
        pot(r, x)
    ep.soil(r, x - 13, x + 13, BASE, 3, 7)
    return r.ground(BASE)


def young(k):
    r = Relief(W, H)
    x = W // 2
    if k == 0:
        ep.soil(r, x - 14, x + 14, BASE, 7, 7)
        r.tube([(x, BASE - 8, 2.4)], "bloom")
        return r.ground(BASE)
    high = (0, 9, POT)[k]
    foot = BASE - high + 2
    r.lay(((r.xx - x) / 11.5) ** 2 + ((r.yy - (BASE - high + 1)) / 2.4) ** 2 <= 1, "dirt", 3, shadow=0)
    if k == 1:
        r.tube([(x, foot, 1.6), (x - 1, foot - 7, 1.5), (x + 1, foot - 11, 1.2)], "leaf")
        for s in (-1, 1):
            r.leaf([(x, foot - 8), (x + s * 5, foot - 13), (x + s * 9, foot - 12)], 3, "leaf", seed=2 + s)
    else:
        r.tube([(x, foot, 2.1), (x + 2, foot - 10, 2.0), (x, foot - 20, 2.0)], "leaf")
        for s in (-1, 1):
            r.leaf([(x + 1, foot - 9), (x + s * 7, foot - 14), (x + s * 13, foot - 11)], 3.6, "leaf", torn=0.4, seed=2 + s)
        for i, u in enumerate((-1, 1, 0)):     # a shut bud with its shades on already
            r.leaf([(x + u * 3, foot - 20), (x + u * 6.5, foot - 27), (x + u * 1.5, foot - 36)], 6, "bloom" if u == 0 else "bloom back", vein=99, peak=0.45, seed=i)
        for s in (-1, 1):
            r.leaf([(x + s, foot - 18), (x + s * 6, foot - 22), (x + s * 6, foot - 27)], 2.6, "leaf", seed=6 + s)
        shades(r, lambda dx, dy: (round(x + dx), round(foot - 25 + dy)))
    pot(r, x, high)
    ep.soil(r, x - 15, x + 15, BASE, 4, 7)
    return r.ground(BASE)


NOTES = (["..KKK..", ".KcwK..", ".KcKcK.", ".KcKKK.", ".KcK...", "KccK...", "KcwK...", ".KK...."],
         [".KKKKKK", ".KcccwK", ".KcKKcK", ".KcK.cK", "KccKccK", "KcwKcwK", ".KK.KK."])
INKS = (("f870a8", "ffd4e4"), ("fcc834", "fff6b0"), ("58c8f0", "d0f4ff"), ("7cdc6c", "dcffd0"))


def notes():
    for i, (mid, light) in enumerate(INKS):
        rows = NOTES[i % 2]
        px = np.zeros((len(rows), 7, 4), np.uint8)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    h = {"K": "1c1428", "c": mid, "w": light}[ch]
                    px[y, x] = [int(h[k:k + 2], 16) for k in (0, 2, 4)] + [255]
        yield f"groove_note_{i:02d}", px


def pictures():
    cut = lambda r: np.array(r.picture())[:BASE + 1]
    for i, r in enumerate((young(0), young(1), young(2), figure(0), figure(tired=True))):
        yield f"plant_dancing_flower_{i:02d}", cut(r)
    for f in range(2 * N):
        yield f"groove_{f:02d}", cut(figure(f % N, f >= N))
    for k in (1, 2):
        yield f"groove_{2 * N + k - 1:02d}", cut(figure(bow=k))
    yield from notes()


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 3, dict(pictures())
    names = [f"plant_dancing_flower_{i:02d}" for i in range(5)] + ["groove_16", "groove_17"], [f"groove_{i:02d}" for i in range(8)], [f"groove_{i:02d}" for i in range(8, 16)]
    im = Image.new("RGBA", (8 * W * z, 3 * H * z), (74, 92, 112, 255))
    for j, row in enumerate(names):
        for i, n in enumerate(row):
            p = Image.fromarray(np.ascontiguousarray(pics[n]))
            im.alpha_composite(p.resize((p.width * z, p.height * z), Image.NEAREST), (i * W * z, j * H * z))
    for i in range(4):
        p = Image.fromarray(pics[f"groove_note_{i:02d}"])
        im.alpha_composite(p.resize((p.width * z, p.height * z), Image.NEAREST), (7 * W * z + 40 + i * 40, 80 + 20 * (i % 2)))
    im.convert("RGB").save(os.path.join(out, "dancing_flower.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
