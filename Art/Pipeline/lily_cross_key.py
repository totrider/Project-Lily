"""The crossed key sword drawn again after the user's own pictures (2026-12-31). A review drawing only: lily_finds still has the old one.

Two whole key swords crossed at a shallow angle, their guards leaning together; a fan of swept crystal feathers round the crossing, yellow toward
the blade and green toward the hand; and between the teeth a long blade of golden light in two bars that run together in a white point.
She holds it by the bar the two guards share. The light and the fan live: 12 steps in a loop.

    python -I Art/Pipeline/lily_cross_key.py <out.png>
"""
import functools
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_core_blades as cb
from lily_core_blades import Blade, around, noise, rgb, soft

FRAMES = cb.FRAMES
X0 = 98                                                                                 # where the keys cross; each climbs one pixel in four
cb.MATS.update({
    "keysteel": ("f2f5fa", "aab4c4", "6c778c", "262e3e"), "keygold": ("fff0a0", "f0b428", "b06f14", "4a2a08"),
    "keyblue": ("7ca8ff", "2c62e0", "173a96", "0c1c4c"), "keygrip": ("5a5c6c", "2a2b36", "17181f", "08090d"),
})
BEAM = ("c8981c", "f0cc3c", "ffec78", "fffac4", "ffffff")                               # gold to white
FAN = (("e8dc3c", "fff890", "a89a1c"), ("28c464", "9cffb0", "107a40"))                    # base, light, line: toward the blade, toward the hand
FEATHERS = ((42, 32), (57, 34), (72, 33), (87, 30), (102, 27), (117, 24.5), (132, 21))         # angle from the grip, length


# the teeth, outward at the top, the tip of the key at the left: a crown is cut out of them, two knobbed points between two posts. Each of these
# five parts is four wide, the length of one step of the slope, so the steps fall between them and never through one.
TEETH = ("###..............###",
         "###..............###",
         "###..###....###..###",
         "###..###....###..###",
         "###...#......#...###",
         "###..###....###..###",
         "###.#####..#####.###",
         "####################",
         "####################",
         "####################",
         "####################",
         "####################")
G = 1.14                                                                                # the guards, a little larger than measured so their windows stay open


def put(b, x, y, mat, tone):
    X, Y = x + b.pad, y + b.c
    b.px[Y, X], b.line[Y, X], b.on[Y, X] = rgb(cb.MATS[mat][tone]), rgb(cb.MATS[mat][3]), True


def key(b, s):
    """One key, everything of it on the same steps, so that teeth, shaft and grip lie in one line. s = the side its guard is on."""
    new = np.zeros((b.h, b.w), bool)

    def dot(x, r, mat, tone):
        """x = from the crossing toward the guard, r = across: -2..1 is the shaft, less is the side the teeth look to."""
        y = s * (math.floor(x / 4 + 0.5) + r) - (0 if s > 0 else 1)
        put(b, X0 + x, y, mat, tone)
        new[y + b.c, X0 + x + b.pad] = True

    down = lambda r: r + 2 if s > 0 else 1 - r                                          # its row counted from above: 0 lit .. 3 shaded
    for k, row in enumerate(reversed(TEETH)):
        for i, ch in enumerate(row):
            if ch == "#":
                open_ = k + 1 < len(TEETH) and TEETH[len(TEETH) - 2 - k][i] == "."
                dot(-34 + i, -3 - k, "keysteel", 0 if i == 0 or (open_ and s > 0) else 2 if i == 19 or k == 0 or (open_ and s < 0) else 1)
    for x in range(-34, 54):
        for r in range(-2, 2):
            tone = (0, 1, 1, 2)[down(r)]
            if x < 25:
                dot(x, r, "keysteel", 2 if x in (21, 24) else tone)
            elif x < 30:
                dot(x, r, "keyblue", tone)
            elif 34 <= x < 49:
                dot(x, r, "keygrip", (0, 1, 1, 2)[down(r)])
        if 30 <= x < 34 or x >= 49:                                                     # the sleeves that hold the grip, a pixel thicker
            for r in range(-3, 3):
                dot(x, r, "keygold", 2 if x in (33, 49) else (0, 0, 1, 1, 1, 2)[r + 3 if s > 0 else 2 - r])
    under = around(new) & b.on & (np.arange(b.w)[None] < X0 + b.pad + 25)                 # a dark line where it crosses the other
    b.px[under] = rgb(cb.MATS["keysteel"][3])


def guards(b):
    """Both guards in one piece: they share the bar down the middle, which is the one she holds."""
    yy, xx = np.mgrid[0:b.h, 0:b.w].astype(float)
    u, v = (xx - b.pad - X0) / G, np.abs(yy - b.c) / G

    def bar(x0, y0, x1, y1, w):
        n = (x1 - x0) ** 2 + (y1 - y0) ** 2
        k = np.clip(((u - x0) * (x1 - x0) + (v - y0) * (y1 - y0)) / n, 0, 1)
        return np.hypot(u - x0 - k * (x1 - x0), v - y0 - k * (y1 - y0)) * G <= w

    m = bar(30.5, 0, 28, 7.5, 1.6) | bar(28, 7.5, 27.4, 17.4, 1.6) | bar(27.4, 17.4, 41, 22.6, 1.6) | bar(41, 22.6, 45.2, 12, 1.7) | bar(45.2, 12, 46.6, 0, 1.7)
    m |= bar(30.5, 0, 46.6, 0, 2.2)
    for x, y, r in ((41.4, 23, 2.9), (47.2, 0, 3.2)):                                    # the eyes the chain hangs in
        m |= np.hypot(u - x, v - y) * G <= r
    b.paint(m, "keygold", 1)
    b.paint(m & ~np.pad(m, ((0, 1), (0, 0)))[1:], "keygold", 2)
    b.paint(m & ~np.pad(m, ((1, 0), (0, 0)))[:-1], "keygold", 0)
    for x, y in ((41.4, 23), (41.4, -23), (47.4, 0)):
        put(b, int(round(X0 + x * G)), int(round(y * G)), "keygold", 3)


@functools.lru_cache(None)
def made():
    b = Blade(154, 40, False, pad=10)
    guards(b)
    key(b, -1)
    key(b, 1)
    b.fist = (X0 + 44, 0)
    return b


def frame(n=0):
    """One step of its light."""
    b, t = made(), n / FRAMES
    yy, xx = np.mgrid[0:b.h, 0:b.w].astype(float)
    u, v = xx - b.pad, yy - b.c
    out = np.zeros((b.h, b.w, 4))

    def lay(m, colour, alpha):
        colour, a = np.broadcast_to(colour, out[..., :3].shape), np.where(m, np.broadcast_to(np.asarray(alpha, float), m.shape) / 255, 0)[..., None]
        old = out[..., 3:] / 255
        now = a + old * (1 - a)
        out[..., :3] = np.where(now > 0, (colour * a + out[..., :3] * old * (1 - a)) / np.maximum(now, 1e-6), 0)
        out[..., 3:] = now * 255

    # the fan
    r, ang = np.hypot(u - X0, v), np.degrees(np.arctan2(np.abs(v), u - X0))
    feather, lead = np.zeros(u.shape, bool), np.zeros(u.shape, bool)
    for a0, long in FEATHERS:
        mid = a0 - 8 * np.clip((r - 13) / 18, 0, 1.3)                                    # swept toward the hand
        d = np.radians(ang - mid) * r
        half = np.interp(r, (3, 12.4, 13.4, long * 0.8, long + 3), (0.55, 0.55, 0.9, 2.05, 1.5))
        here = (r > (3 if a0 % 30 == 27 else 12.4)) & (r < long + 2.2 * d) & (np.abs(d) < half)
        feather |= here
        lead |= here & (d < -half + 1.15)
    for q, w in ((7.4, 0.6), (13, 0.8)):
        arc = (np.abs(r - q) < w) & (ang > 34) & (ang < 137)
        feather |= arc
        lead |= arc & (q > 9)
    g = np.clip((118 - ang) / 62, 0, 1)[..., None]
    tone = [rgb(FAN[0][i]) * (1 - g) + rgb(FAN[1][i]) * g for i in range(3)]
    near = np.clip(soft(feather, 3) * 1.1, 0, 1)
    pulse = 0.5 + 0.5 * np.cos((r / 34 - t) * math.tau)                                  # it breathes outward
    lay(~feather & (near > 0.05), tone[0], 85 * near)
    lay(around(feather) & ~feather, tone[2], 200)
    lay(feather, tone[0], 235)
    lay(feather & lead, tone[1], 235)
    lay(feather & ~lead, tone[1], 150 * pulse ** 3)
    lay(feather & (r > 12) & (pulse > 0.965), rgb("ffffff"), 170)

    # the blade of light: two bars that meet in a point, and a small one between them
    outer = np.interp(u, (-0.5, 20, 60, 84, 96), (0, 9.4, 8.6, 6.6, 1.5))
    slit = np.interp(u, (24, 56, 80, 92), (0, 3.4, 3.7, 0.6))
    small = np.interp(u, (52, 62, 84, 94), (0, 1.2, 1.7, 0.6))
    av = np.abs(v)
    beam = (u > -0.5) & (u < 95) & (((av < outer) & (av >= slit)) | (av < np.where(u > 56, small, 0)))
    flow = noise(0, -u, v, t, 16, 1.6, 112, 1)
    fine = noise(1, -u, v, t, 7, 1.1, 112, 1)
    bright = np.interp(u, (0, 16, 40, 95), (1.0, 0.92, 0.56, 0.3)) + 0.42 * (flow - 0.5) + 0.22 * (fine - 0.5)
    edge = beam & around(~beam)
    level = np.clip(np.floor(bright * 5), 0, 4)
    up = beam & ~np.roll(beam, 1, 0)                                                     # its edges: the upper ones catch the light, the lower ones are deep gold
    level = np.where(edge & ~up & (u > 26), np.minimum(level, 1), level)
    level = np.where(up, 4, level)
    halo = np.clip(soft(beam, 4) * 1.3, 0, 1)
    lay(~beam & (halo > 0.05), rgb("ffe050"), 120 * halo * np.interp(u, (-12, 20, 95), (1, 1, 0.4)))
    lay(around(beam) & ~beam, rgb("8a5c0c"), np.where((av < slit) & (u < 95), 90, 210) * np.clip((u + 4) / 30, 0.35, 1))
    for k, c in enumerate(BEAM):
        lay(beam & (level == k), rgb(c), (215, 225, 235, 245, 255)[k])
    rnd = np.random.default_rng(5)                                                      # glitter in it and coming off it
    for _ in range(34):
        x, y, start = rnd.uniform(6, 88), rnd.uniform(-1, 1), rnd.random()
        life = (t + start) % 1
        X = int(round(x - 9 * life + b.pad))
        Y = int(round(b.c + y * (np.interp(x, (0, 20, 88), (1, 10.5, 7)) + 3 * life)))
        if life < 0.55 and 0 <= X < b.w and 0 <= Y < b.h:
            star = np.zeros(u.shape, bool)
            star[Y, X] = True
            lay(star, rgb("ffffff"), 255 if beam[Y, X] else 220 * (1 - life))
            if 0.18 < life < 0.3 and beam[Y, X]:
                lay(around(star), rgb("ffffff"), 130)

    lay(around(b.on), cb._line(b), 255)
    lay(b.on, b.px, 255)
    for m, c in ((beam, "ffe050"), (feather, "50e880")):                                  # both throw light on the metal
        lay(b.on & (np.abs(u - X0) < 32), rgb(c), 120 * np.clip(soft(m & ~b.on, 2) - 0.1, 0, 0.6))
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def fist():
    return tuple(int(round(v)) for v in made().at(*made().fist))


if __name__ == "__main__":
    f = Image.fromarray(frame(0), "RGBA")
    f = f.resize((f.width * 8, f.height * 8), 0)
    o = Image.new("RGBA", f.size, (60, 66, 84, 255))
    o.alpha_composite(f)
    o.convert("RGB").save(sys.argv[1])
