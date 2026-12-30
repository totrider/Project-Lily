"""The smiling sunflower (an event plant): plant_smiling_sunflower_00..04 = mound, sprout, bud, full grown, spent and asleep; sunny_00.. = POSES
below, sunny_sun_00..03 = one of its suns (its rays turning), sunny_big_00..03 = the last, big one.
Usage: python -I lily_sunflower.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import RAMPS, Relief, noise, ramp

W, H = 64, 78
BASE = H - 3
SWAY = 8                                       # poses of one sway to and fro
ramp("petal", "5c2c08", "a85a0c", "d08414", "f0ac1c", "fcc834", "ffe060", "fff6b0")
ramp("petal back", "4c2408", "844008", "ac600c", "cc7c10", "e09820", "f0b43c", "fcd470")
ramp("petal lit", "8c5410", "e09c20", "f8c030", "ffdc50", "ffec7c", "fff6b0", "ffffe4")
ramp("petal faded", "3c2410", "6c4418", "8c6024", "a87c34", "c0964c", "d4b06c", "e8d09c")
ramp("disc", "24100a", "442010", "643418", "845020", "a46c30", "c08c48", "dcb070")
ramp("disc edge", "1c0c08", "341808", "4c2410", "643418", "7c4820", "94602c", "b08048")
ramp("ink", "140a0a", "1c1010", "281818", "3c2828", "584040", "f4ece0", "ffffff")


def head(r, x, y, lean, eyes="open", mouth="smile", petals="petal", size=1.0, spread=1.0):
    """x, y: the middle of its face. lean: degrees clockwise."""
    turn = np.radians(lean)
    back = {"petal": "petal back", "petal lit": "petal", "petal faded": "petal faded"}[petals]
    for ring, (n, inner, long, wide, mat) in enumerate(((13, 7, 18.5, 3.7, back), (12, 7, 16.0, 3.6, petals))):
        # the lower ones first, so that those at the top lie over their neighbours
        for i in sorted(range(n), key=lambda i: -np.cos(2 * np.pi * (i + 0.5 * ring) / n)):
            a = 2 * np.pi * (i + 0.5 * ring) / n + turn
            far = long * size * spread * (1 + 0.07 * np.sin(i * 2.4 + ring))
            u, v = np.sin(a), -np.cos(a)
            droop = 0 if petals != "petal faded" else 4 * abs(u) + 2
            r.leaf([(x + u * inner * size, y + v * inner * size), (x + u * far * 0.62, y + v * far * 0.62 + droop * 0.4), (x + u * far, y + v * far + droop)],
                   wide * size, mat, vein=99, peak=0.52, lift=0.1 if ring else 0.0, inner=1, seed=i)
    rad = 10.2 * size
    seeds = lambda t, u, xx, yy: np.where((np.floor(xx + yy) % 3 == 0) ^ (np.floor(xx - yy) % 3 == 0), -0.10, 0.04)
    r.tube([(x, y, rad)], "disc edge", seeds, gain=0.8, inner=0)
    r.tube([(x, y + 0.4, rad - 2.2)], "disc", lambda t, u, xx, yy: 0.12 + (noise(xx / 2.0, yy / 2.0, 3) - 0.5) * 0.10, gain=0.7, line=False, shadow=0)
    c, s = np.cos(turn), np.sin(turn)

    def at(dx, dy):
        return x + dx * c - dy * s, y + dx * s + dy * c
    for side in (-1, 1):
        ex, ey = at(side * 3.6, -2.0)
        ex, ey = round(ex), round(ey)
        if eyes == "open":
            for dy in range(-2, 3):
                r.dot("ink", 1, (ex, ey + dy), (ex + 1, ey + dy))
            r.dot("ink", 6, (ex, ey - 2), (ex, ey - 1))
            r.dot("ink", 3, (ex + 1, ey + 2))
        elif eyes == "happy":
            r.dot("ink", 1, (ex - 1, ey), (ex, ey - 1), (ex + 1, ey - 1), (ex + 2, ey))
        else:                                             # shut
            r.dot("ink", 1, (ex - 1, ey), (ex, ey + 1), (ex + 1, ey + 1), (ex + 2, ey))
        cx, cy = at(side * 6.0, 1.9)
        big = 2.3 if mouth == "full" else 1.2
        r.lay((np.hypot(r.xx - round(cx), (r.yy - round(cy)) * 1.1) <= big), "cheek", 4 if mouth != "full" else 5, line=False, shadow=0)
    mx, my = at(0.5, 3.0)
    mx, my = round(mx), round(my)
    if mouth == "smile":
        r.dot("ink", 1, (mx - 3, my - 1), (mx - 2, my), (mx - 1, my + 1), (mx, my + 1), (mx + 1, my + 1), (mx + 2, my), (mx + 3, my - 1))
    elif mouth == "grin":
        for dy, w in ((0, 3), (1, 3), (2, 2), (3, 1)):
            r.dot("maw", 2 if dy < 2 else 5, *[(mx + dx, my + dy) for dx in range(-w, w + 1)])
        r.dot("tooth", 5, *[(mx + dx, my) for dx in range(-2, 3)])
    elif mouth == "full":
        r.dot("ink", 1, (mx - 1, my), (mx, my), (mx + 1, my))
    elif mouth == "oh":
        for dy, w in ((0, 1), (1, 2), (2, 2), (3, 1)):
            r.dot("maw", 2 if dy < 3 else 4, *[(mx + dx, my + dy) for dx in range(-w, w + 1)])
    else:                                                 # asleep
        r.dot("ink", 1, (mx - 1, my), (mx, my + 1), (mx + 1, my))


def leaves(r, x, k=1.0, lift=0.0):
    for tip, mid, w, seed in (((x - 26 * k, BASE - 8 - 5 * lift), (x - 14 * k, BASE - 14 * k - 3 * lift), 5.4, 3), ((x + 26 * k, BASE - 7 - 5 * lift), (x + 14 * k, BASE - 13 * k - 3 * lift), 5.4, 4),
                              ((x - 13 * k, BASE - 1), (x - 8 * k, BASE - 8 * k), 3.8, 5), ((x + 14 * k, BASE - 1), (x + 8 * k, BASE - 7 * k), 3.8, 6)):
        r.leaf([(x, BASE - 4), mid, tip], w * k, "leaf", torn=0.8 * k, seed=seed)


def flower(sway=0.0, bob=0.0, **face):
    """sway: px its head leans to the right."""
    r = Relief(W, H)
    x = W // 2
    hx, hy = x + sway, 25 + bob
    r.tube([(x, BASE - 2, 2.4), (x - 1.5 - sway * 0.2, BASE - 14, 2.0), (x + sway * 0.45, BASE - 26, 1.8), (hx, hy + 6, 1.9)], "leaf", lambda t, u, a, b: np.where(np.floor(t) % 7 == 0, -0.12, 0))
    leaves(r, x, lift=abs(sway) * 0.12)
    ep.soil(r, x - 15, x + 15, BASE, 4, 4)
    head(r, hx, hy, sway * 2.4, **face)
    return r.ground(BASE)


def spent():
    """Its suns are given: it hangs its head and sleeps, petals faded."""
    r = Relief(W, H)
    x = W // 2
    r.tube([(x, BASE - 2, 2.4), (x - 3, BASE - 18, 2.0), (x - 1, BASE - 34, 1.8), (x + 7, BASE - 38, 1.7), (x + 11, BASE - 32, 1.7)], "leaf")
    leaves(r, x, 0.95, -0.8)
    ep.soil(r, x - 15, x + 15, BASE, 4, 4)
    head(r, x + 11, BASE - 24, 14, "shut", "asleep", "petal faded", 0.92, 0.88)
    return r.ground(BASE)


def young(k):
    r = Relief(W, H)
    x = W // 2
    if k == 0:
        ep.soil(r, x - 15, x + 15, BASE, 6, 4)
        for dx, dy in ((-7, 5), (0, 7), (6, 5)):          # its striped seeds
            r.tube([(x + dx, BASE - dy, 1.0), (x + dx + 1, BASE - dy - 2, 1.5), (x + dx + 1.4, BASE - dy - 3.6, 0.6)], "ink", lambda t, u, a, b: -0.3, inner=0)
            r.dot("ink", 5, (x + dx + 1, BASE - dy - 1), (x + dx + 1, BASE - dy - 2))
    elif k == 1:
        r.tube([(x, BASE - 2, 1.6), (x + 1, BASE - 10, 1.3), (x, BASE - 17, 1.2)], "leaf")
        for tip, mid in (((x - 13, BASE - 25), (x - 7, BASE - 23)), ((x + 13, BASE - 24), (x + 7, BASE - 22))):
            r.leaf([(x, BASE - 16), mid, tip], 3.6, "leaf", seed=2)
        ep.soil(r, x - 14, x + 14, BASE, 5, 4)
    else:
        r.tube([(x, BASE - 2, 2.1), (x - 2, BASE - 14, 1.8), (x + 1, BASE - 34, 1.7)], "leaf")
        leaves(r, x, 0.75)
        y = BASE - 40
        for a in (-24, 24, 0):                            # a shut bud with yellow showing at its tip
            u = np.sin(np.radians(a))
            r.leaf([(x + 1, y + 4), (x + 1 + u * 7, y - 4), (x + 1 + u * 6, y - 14)], 3.0, "petal", vein=99, seed=a + 30)
        for a in (-42, 42, -14, 14):
            u = np.sin(np.radians(a))
            r.leaf([(x + 1, y + 7), (x + 1 + u * 9, y), (x + 1 + u * 7, y - 9)], 3.4, "leaf", vein=99, seed=a + 60)
        ep.soil(r, x - 15, x + 15, BASE, 5, 4)
    return r.ground(BASE)


def sway_at(i):
    return 3.2 * np.sin(2 * np.pi * i / SWAY)


# 0-7 swaying, 8-15 the same with its eyes shut (a blink), 16 and 17 cheeks full, 18 a sun comes out, 19 pleased, 20 a yawn
POSES = [lambda i=i: flower(sway_at(i), abs(np.cos(2 * np.pi * i / SWAY)) * -1) for i in range(SWAY)] \
    + [lambda i=i: flower(sway_at(i), abs(np.cos(2 * np.pi * i / SWAY)) * -1, eyes="shut") for i in range(SWAY)] \
    + [lambda: flower(0, 1, eyes="shut", mouth="full", petals="petal lit", spread=0.94), lambda: flower(0, 2, eyes="shut", mouth="full", petals="petal lit", spread=0.88),
       lambda: flower(0, -3, eyes="happy", mouth="oh", petals="petal lit", spread=1.08), lambda: flower(0, -1, eyes="happy", mouth="grin"), lambda: flower(2, 1, eyes="shut", mouth="oh")]


def sun(step, size=1.0):
    """A little sun: a warm ball with a glow in steps, its rays a quarter of the way further with every step."""
    n = int(round(27 * size)) | 1
    m = n // 2
    yy, xx = np.mgrid[0:n, 0:n] - float(m)
    d, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    core = 5.2 * size
    k = 8
    ray = np.cos((a - 2 * np.pi / k * step / 4) * k)
    px = np.zeros((n, n, 4), np.uint8)
    def put(mask, colour, alpha=255):
        px[mask] = (*(int(colour[i:i + 2], 16) for i in (0, 2, 4)), alpha)
    put(d <= m - 0.4, "ffd840", 34)
    put(d <= m * 0.82, "ffdc50", 62)
    reach = core + 1.4 + (3.6 * size) * np.clip(ray, 0, 1) ** 0.8
    put((d <= reach + 0.2) & (ray > 0.15), "f4a81c")
    put((d <= reach - 1.1) & (ray > 0.45), "ffd848")
    put(d <= core + 1, "c87810")
    put(d <= core, "ffc82c")
    put(np.hypot(xx + size, yy + size) <= core * 0.78, "ffe468")
    put(np.hypot(xx + 1.8 * size, yy + 1.9 * size) <= core * 0.38, "fffbd8")
    return px


def picture(r):
    return np.array(r.picture())[:BASE + 1]


def pictures():
    for i, r in enumerate((young(0), young(1), young(2), POSES[0](), spent())):
        yield f"plant_smiling_sunflower_{i:02d}", picture(r)
    for i, draw in enumerate(POSES):
        yield f"sunny_{i:02d}", picture(draw())
    for i in range(4):
        yield f"sunny_sun_{i:02d}", sun(i)
        yield f"sunny_big_{i:02d}", sun(i, 1.5)


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z = 4
    pics = dict(pictures())
    im = Image.new("RGBA", (6 * (W * z + 6), 2 * (H * z + 6) + H * z + 90), (74, 92, 112, 255))
    def put(px, x, y, k=z):
        p = Image.fromarray(np.ascontiguousarray(px))
        im.alpha_composite(p.resize((p.width * k, p.height * k), Image.NEAREST), (x, y))
    show = [f"plant_smiling_sunflower_{i:02d}" for i in range(5)] + ["sunny_02", "sunny_08", "sunny_16", "sunny_17", "sunny_18", "sunny_19", "sunny_20"]
    for i, name in enumerate(show):
        put(pics[name], i % 6 * (W * z + 6), i // 6 * (H * z + 6))
    y = 2 * (H * z + 6)
    for i in range(4):
        put(pics[f"sunny_sun_{i:02d}"], i * 27 * z, y)
        put(pics[f"sunny_big_{i:02d}"], i * 41 * z, y + 27 * z + 8)
    # beside her at the size of the game
    lily = np.array(ep.lily("idle_00"))
    ground = y + 27 * z + 8 + 41 * z
    ground = min(ground, im.height - 8)
    foot = np.where(lily[..., 3].any(1))[0][-1] + 1
    put(lily, 980, ground - foot * 2, 2)
    put(pics["sunny_00"], 1230, ground - (BASE + 1) * 2, 2)
    put(pics["sunny_sun_00"], 1390, ground - 23 * 2, 2)
    put(pics["sunny_big_00"], 1450, ground - 35 * 2, 2)
    im.convert("RGB").save(os.path.join(out, "sunflower_game.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
