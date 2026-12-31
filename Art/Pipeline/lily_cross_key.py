"""The crossed key sword drawn again after the user's own pictures (2026-12-31). A review drawing only: lily_finds still has the old one.

Two whole key swords crossed at a shallow angle, their guards leaning together; a fan of swept crystal feathers round the crossing, yellow toward
the blade and green toward the hand; and between the teeth a long blade of golden light in two bars that run together in a white point.
She holds it by the grip of the upper key. The light and the fan live: 12 steps in a loop.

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
X0, LEAN = 98, math.radians(13.5)                                                       # where the keys cross, and how steeply
cb.MATS.update({
    "keysteel": ("f2f5fa", "aab4c4", "6c778c", "262e3e"), "keygold": ("fff0a0", "f0b428", "b06f14", "4a2a08"),
    "keyblue": ("7ca8ff", "2c62e0", "173a96", "0c1c4c"), "keygrip": ("5a5c6c", "2a2b36", "17181f", "08090d"),
})
BEAM = ("c8981c", "f0cc3c", "ffec78", "fffac4", "ffffff")                               # gold to white
FAN = (("e8dc3c", "fff890", "a89a1c"), ("28c464", "9cffb0", "107a40"))                    # base, light, line: toward the blade, toward the hand
FEATHERS = ((42, 32), (57, 34), (72, 33), (87, 30), (102, 27), (117, 24.5), (132, 21))         # angle from the grip, length


def along(s, p, q):
    """A place on one of the keys: p from the crossing toward its guard, q away from the sword's middle there. s = the side its guard is on."""
    return X0 + p * math.cos(LEAN) - q * math.sin(LEAN), s * (p * math.sin(LEAN) + q * math.cos(LEAN))


def key(b, s):
    k = lambda *pts: [along(s, p, q) for p, q in pts]

    def hole(pts):
        m = b.mask(pts)
        b.on[m] = False
        rim = around(m) & b.on
        b.px[rim] = rgb(cb.MATS["keygold"][2])

    # the teeth: a crown on its side, looking away from the blade
    w = lambda *pts: [(X0 + x, -s * y) for x, y in pts]
    b.shape(w((-32, 7), (-32, 20), (-29, 20), (-29, 17), (-26, 17), (-26, 19), (-22, 19), (-22, 17), (-19, 17), (-19, 20), (-16, 20), (-16, 3)), "keysteel")
    b.run(w((-31, 19), (-31, 8)), "keysteel", 0), b.run(w((-17, 19), (-17, 5)), "keysteel", 2)
    for x in (-28, -20):                                                                # cut through it, and a crown's points
        b.run(w((x, 14), (x, 12)), "keysteel", 3)
    b.run(w((-25, 13), (-24, 12), (-23, 13)), "keysteel", 3), b.run(w((-24, 14), (-24, 14)), "keysteel", 3)
    b.shape(k((-32, -2), (23, -2), (23, 2), (-32, 2)), "keysteel")                       # the shaft
    b.run(k((-30.6, -0.6 * s), (22, -0.6 * s)), "keysteel", 0)
    b.shape([(X0 + x, s * y) for x, y in ((25.5, 0.6), (27.4, 4.6), (25, 9), (24, 17.6), (27, 20.4), (34.6, 25), (36, 27), (39, 27), (40.6, 24.6), (48.4, 19.4), (51, 14), (49, 9.6), (50, 0.4), (46, 0), (36, 2), (29, 0))], "keygold")
    hole([(X0 + x, s * y) for x, y in ((29, 12), (29, 16), (37.4, 20.6), (44.6, 15.6), (44.8, 15))])
    hole([(X0 + x, s * y) for x, y in ((30.6, 5.4), (32, 4.4), (45, 4), (45, 9))])
    b.shape(k((21.6, -2.6), (26.6, -2.6), (26.6, 2.6), (21.6, 2.6)), "keyblue")          # collar
    b.shape(k((20.6, -2.6), (22, -2.6), (22, 2.6), (20.6, 2.6)), "keysteel", cut=False)
    b.shape(k((27, -3.2), (29.6, -3.2), (29.6, 3.2), (27, 3.2)), "keygold")
    b.shape(k((29.6, -2.2), (47, -2.2), (47, 2.2), (29.6, 2.2)), "keygrip")
    for p in range(32, 47, 3):
        b.run(k((p, -1.6), (p, 1.6)), "keygrip", 2)
    b.shape(k((46.6, -3.4), (50.4, -3), (50.8, 3), (46.6, 3.4)), "keygold")


@functools.lru_cache(None)
def made():
    b = Blade(149, 38, False, pad=10)
    key(b, -1)
    key(b, 1)
    x, y = b.at(X0, 0)
    m, _ = b.disc(X0, 0, 2.3)
    b.paint(m, "keysteel", 0)
    b.fist = along(-1, 38, 0)                                                            # (the lower one would put it all in front of her face)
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
