"""The beanstalk (an event plant): magic beans, a stalk that shoots up to a cloud, and the golden egg from up there.
beanstalk_00 = the stalk (repeats every TALL rows), _01 its tip, _02 its foot, _03 the cloud; plant_beanstalk_00..04 = seeds, two
stages, the coiled stalk that waits, what is left; find_golden_egg_00. Her climb itself is lily_climb.py.
Usage: python -I lily_beanstalk.py <out_dir> [--sheet]   (--sheet: beanstalk_game.png, with her on it if <out_dir>/climb_NN.png are there)
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import Relief, noise, ramp

ramp("bean", "0c2a14", "17502a", "24763a", "389c46", "5cc254", "94e06c", "d0f8a0")
ramp("beanleaf", "0c3012", "186020", "28862c", "46ac38", "74d04c", "ace870", "e0fcac")
ramp("magic", "2a1450", "482482", "6a3cb4", "8c5cdc", "b088f4", "d4b8ff", "f6ecff")
ramp("cloud", "8098c0", "98b0d4", "b4c8e4", "ccdcf0", "e2ecf8", "f2f8ff", "ffffff")
ramp("gold", "5a3408", "8c5810", "bc8018", "e0a828", "f8d048", "ffec84", "fffcd8")
ramp("blossom", "7a4a78", "a878a8", "cc9cc8", "e6bede", "f6dcf0", "fdf0fa", "ffffff")

WIDE, TALL, MID = 64, 96, 32


def fibre(t, u, x, y):
    """Long fibres and a knuckle now and then."""
    return 0.2 * (noise(u * 4.5, t / 9.0, 3) - 0.5) - np.where(np.abs((t % 24) - 3) < 0.7, 0.12, 0)


def strand(y0, y1, phase, r, amp, step=3):
    ys = np.arange(y0, y1 + 0.01, step)
    return [(MID + amp * np.sin(2 * np.pi * y / TALL + phase), y, r) for y in ys]


def bean_leaf(r, x, y, way, size=1.0, droop=3):
    r.tube([(x, y, 0.9), (x + way * 5 * size, y - 3 * size, 0.8)], "bean", shadow=0)
    r.leaf([(x + way * 4 * size, y - 3 * size), (x + way * 11 * size, y - 5 * size), (x + way * 19 * size, y + droop * size)], 5.4 * size, "beanleaf", vein=3.4, peak=0.32)


def tendril(r, x, y, way):
    a = np.linspace(0, 1, 26)
    pts = [(x + way * (9 * t + 3.2 * np.sin(t * 9) * t), y - 8 * t + 3.2 * (1 - np.cos(t * 9)) * t) for t in a]
    r.stroke(pts, "bean", 4)


def pod(r, x, y, k=1.0):
    r.tube([(x, y, 0.8), (x + 1, y + 4 * k, 2.2 * k), (x + 2, y + 9 * k, 2.5 * k), (x + 1, y + 14 * k, 2.0 * k), (x - 1, y + 18 * k, 0.7)], "beanleaf", lambda t, u, a, b: 0.22 * np.cos(t * 1.35))


def flower(r, x, y):
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 1.6)):
        r.tube([(x + dx, y + dy, 1.7)], "blossom", shadow=0)
    r.dot("gold", 5, (x, y), (x + 1, y))


def stalk_part(r, tops):
    """One turn of the stalk at every offset in tops: three strands wound round each other, the nearest last."""
    bits = []
    for k, (rad, amp) in enumerate(((5.6, 7.0), (5.2, 7.4), (4.0, 8.0))):
        phase = 2 * np.pi * k / 3
        for q in range(8):
            y0 = q * TALL / 8
            near = np.cos(2 * np.pi * (y0 + TALL / 16) / TALL + phase)
            bits.append((near, y0, phase, rad, amp))
    for near, y0, phase, rad, amp in sorted(bits):
        for top in tops:
            r.tube([(x, y + top, w) for x, y, w in strand(y0 - 2, y0 + TALL / 8 + 2, phase, rad, amp)], "bean", fibre, lift=0.09 * near, shadow=1, inner=1)
    for top in tops:
        bean_leaf(r, MID + 9, top + 14, 1, 1.0)
        bean_leaf(r, MID - 9, top + 37, -1, 1.1)
        bean_leaf(r, MID + 10, top + 66, 1, 0.8, 5)
        bean_leaf(r, MID - 8, top + 82, -1, 0.75, 1)
        tendril(r, MID + 10, top + 46, 1)
        tendril(r, MID - 10, top + 62, -1)
        pod(r, MID + 13, top + 26, 0.85)
        flower(r, MID - 6, top + 22)
        flower(r, MID + 5, top + 78)


def trunk():
    r = Relief(WIDE, TALL * 3)
    stalk_part(r, (-TALL, 0, TALL, 2 * TALL))
    r.tidy()
    return r.picture()[TALL:2 * TALL]


def tip():
    """Where it grows: the strands run together and curl over. Its last row meets the first row of the stalk."""
    r = Relief(WIDE, TALL)
    for k, (rad, amp) in enumerate(((5.6, 7.0), (5.2, 7.4), (4.0, 8.0))):
        phase = 2 * np.pi * k / 3
        pts = []
        for y in np.arange(22, TALL + 4, 3):
            f = np.clip((y - 18) / 60, 0, 1)
            pts.append((MID + amp * f ** 0.7 * np.sin(2 * np.pi * y / TALL + phase), y, max(1.2, rad * f ** 0.6)))
        r.tube(pts, "bean", fibre, lift=0.04 * k)
    r.tube([(MID, 26, 2.6), (MID + 3, 16, 2.4), (MID + 10, 10, 2.0), (MID + 15, 15, 1.6), (MID + 12, 20, 1.2), (MID + 9, 17, 0.8)], "bean", fibre)
    bean_leaf(r, MID - 2, 30, -1, 0.7)
    bean_leaf(r, MID + 3, 38, 1, 0.75)
    bean_leaf(r, MID - 5, 58, -1, 0.95)
    bean_leaf(r, MID + 8, 74, 1, 0.95)
    r.tidy()
    return r.picture()


def foot():
    """Roots and broken earth over the lowest part."""
    r = Relief(96, 26)
    base = 24
    ep.soil(r, 14, 82, base, 6, 4)
    for x, way, k in ((40, -1, 1.0), (56, 1, 1.0), (45, -1, 0.6), (51, 1, 0.6)):
        r.tube([(x, 6, 4.4 * k), (x + way * 5, 14, 3.8 * k), (x + way * 14 * k, 20, 2.8 * k), (x + way * 26 * k, 23, 1.2)], "bean", fibre)
    r.ground(base)
    r.tidy()
    return r.picture()[:base + 1]


CLOUD = [(24, 40, 15), (46, 30, 20), (72, 24, 24), (100, 28, 22), (124, 36, 17), (146, 44, 12), (60, 46, 14), (88, 48, 15), (112, 50, 12), (34, 52, 9), (134, 53, 9)]


def cloud():
    r = Relief(168, 66)
    r.lay(r.poly([(10, 46), (30, 20), (72, 6), (120, 14), (158, 46), (130, 58), (40, 58)]), "cloud", 5)
    for x, y, k in sorted(CLOUD, key=lambda c: c[1]):
        r.tube([(x, y, k)], "cloud", lift=0.24, gain=0.62, inner=3, shadow=0)
    for x, y in ((58, 34), (96, 38), (124, 44), (40, 44), (78, 54)):               # curls
        a = np.linspace(0.4, 4.4, 22)
        r.stroke([(x + (6 - t) * np.cos(t), y + (6 - t) * 0.8 * np.sin(t)) for t in a], "cloud", 3)
    r.tidy()
    return r.picture()


def seeds():
    r = Relief(40, 14)
    ep.soil(r, 4, 36, 12, 4, 7)
    for x, y in ((12, 7), (20, 5), (28, 7)):
        r.tube([(x - 1.6, y, 2.1), (x + 1.6, y - 1, 2.2)], "magic", shadow=0)
    r.ground(12)
    return r.picture()[:13]


def sprout():
    r = Relief(44, 34)
    ep.soil(r, 6, 38, 32, 4, 7)
    r.tube([(22, 32, 2.4), (20, 24, 2.2), (24, 16, 1.8), (20, 9, 1.2)], "bean", fibre)
    r.leaf([(20, 10), (13, 5), (5, 9)], 4.6, "beanleaf", vein=3.2)
    r.leaf([(21, 9), (28, 3), (37, 7)], 4.8, "beanleaf", vein=3.2)
    r.ground(32)
    r.tidy()
    return r.picture()[:33]


def coil(high, turns, ready):
    """Wound up like a spring, waiting to go."""
    w = 60
    r = Relief(w, high)
    base = high - 2
    ep.soil(r, 8, 52, base, 5, 7)
    top = 24
    n = turns * 24
    pts = []
    for i in range(n + 1):
        f = i / n
        a = 2 * np.pi * turns * f
        pts.append((30 + (13 - 6 * f) * np.sin(a), base - 4 - (base - top - 4) * f, 4.4 - 2.2 * f, np.cos(a)))
    seg = 6
    parts = [(np.mean([p[3] for p in pts[i:i + seg + 1]]), i, pts[i:i + seg + 2]) for i in range(0, n, seg)]
    for near, i, part in sorted(parts, key=lambda p: (p[0] > 0, p[1])):
        r.tube([p[:3] for p in part], "bean", fibre, lift=0.08 * near)
    x, y = pts[-1][:2]
    r.tube([(x, y, 2.2), (x + 2, y - 7, 2.0), (x + 9, y - 12, 1.7), (x + 14, y - 7, 1.3), (x + 11, y - 3, 0.9)], "bean", fibre)
    bean_leaf(r, x - 1, y + 1, -1, 0.75)
    bean_leaf(r, 40, base - 16, 1, 0.7)
    bean_leaf(r, 19, base - 9, -1, 0.7)
    if ready:
        pod(r, 44, base - 32, 0.7)
        flower(r, 21, base - 27)
        for a, b in ((8, 14), (50, 22), (14, 40), (46, 6)):                          # it hums with magic
            r.dot("magic", 5, (a, b), (a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1))
            r.dot("magic", 6, (a, b))
    r.ground(base)
    r.tidy()
    return r.picture()[:base + 1]


def stump():
    r = Relief(44, 18)
    ep.soil(r, 4, 40, 16, 4, 7)
    r.tube([(18, 15, 3.4), (17, 9, 3.2)], "bean", fibre)
    r.tube([(26, 15, 3.0), (27, 8, 2.8), (31, 5, 1.6)], "bean", fibre)
    r.leaf([(16, 12), (9, 9), (3, 13)], 3.0, "beanleaf")
    r.ground(16)
    return r.picture()[:17]


def egg():
    """The golden egg: a goose up there is missing it."""
    r = Relief(18, 20)
    r.tube([(8.5, 11.5, 6.3), (8.5, 8.5, 5.2), (8.5, 6.4, 3.9)], "gold", gain=1.1, inner=0, shadow=0)
    r.dot("gold", 6, (6, 6), (6, 7), (5, 8), (7, 5))
    a = r.picture()
    ys, xs = np.nonzero(a[..., 3])
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def pictures():
    for i, make in enumerate((trunk, tip, foot, cloud)):
        yield f"beanstalk_{i:02d}", make()
    for i, make in enumerate((seeds, sprout, lambda: coil(58, 3, False), lambda: coil(82, 4, True), stump)):
        yield f"plant_beanstalk_{i:02d}", make()
    yield "find_golden_egg_00", egg()


def sheet(out, pics):
    im = Image.new("RGBA", (1500, 900), (74, 92, 112, 255))

    def put(a, x, y, z=2, foot=False):
        p = a if isinstance(a, Image.Image) else Image.fromarray(a, "RGBA")
        p = p.resize((p.width * z, p.height * z), Image.NEAREST)
        im.alpha_composite(p, (int(x), int(y - (p.height if foot else 0))))
    ground = 880
    x = 20
    for i in range(5):
        a = pics[f"plant_beanstalk_{i:02d}"]
        put(a, x, ground, 3, True)
        x += a.shape[1] * 3 + 16
    put(pics["find_golden_egg_00"], 60, 480, 4)
    put(pics["beanstalk_03"], 20, 260, 3)
    put(pics["beanstalk_01"], 560, 120, 3)
    put(pics["beanstalk_00"], 560, 120 + 96 * 3, 3)
    # the scene at the size of the game
    for left, climbers in ((860, (0,)), (1180, (3, 8))):
        y = 40
        for k in range(5):
            put(pics["beanstalk_00"], left + 100, y + k * TALL * 2)
        put(pics["beanstalk_02"], left + 100 - 32, ground, 2, True)
        for n, at in zip(climbers, (560, 210)):
            f = os.path.join(out, f"climb_{n:02d}.png")
            if os.path.exists(f):
                c = Image.open(f).convert("RGBA")
                put(c, left + 100 + MID * 2 - c.width, at, 2)
        put(pics["beanstalk_03"], left - 4, 0)
    im.save(os.path.join(out, "beanstalk_game.png"))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    pics = dict(pictures())
    if "--sheet" in sys.argv:
        sheet(out, pics)
    else:
        for name, a in pics.items():
            Image.fromarray(a, "RGBA").save(os.path.join(out, name + ".png"))
