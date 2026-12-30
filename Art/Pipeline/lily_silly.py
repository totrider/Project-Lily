"""Her silly walk (April Fools): a 16-frame side walk after an old civil service. Upper body stiff and dignified; the near leg is
flung up straight in front and held there, the far leg kicks her own behind and pumps its knee, and she drops into a squat in between.
Legs are keyed as angles (degrees from straight down, positive = forward/left); feet on the ground are solved from where they stand,
so they do not slide at SPEED.
Usage: python -I lily_silly.py <out_dir>   -> silly_strip.png, silly_walk.gif (review)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_side as ls
import side_lighting as sl
from lily_base2 import MAT
from lily_pixels import rgb, stamp

N, FPS = 16, 12
STEP = 2.4                                   # art px she covers per frame
SPEED = round(2 * STEP * FPS, 1)             # window px/s
PAD = 16
HIPX = ls.CX + 0.5

# how far her hips are lowered, how she leans (forward +), the near and far arm, per key frame
DIP = [(0, 0), (4, 0), (5, 1), (6, 5), (7, 7), (8, 6), (10, 2), (12, 1), (13, 2), (14, 4), (15, 2), (16, 0)]
LEAN = [(0, -0.6), (1, -2.0), (4, -2.0), (6, 1.8), (8, 2.2), (11, 0.4), (14, 1.2), (16, -0.6)]
NEAR_ARM = [(0, 0), (2, -26), (4, -26), (7, 14), (11, -4), (16, 0)]
FAR_ARM = [(0, 6), (2, 34), (4, 34), (7, -12), (11, 20), (16, 6)]
# plant frame, frames on the ground, toe column where it is planted (from the hips); swing keys (frame, thigh, shin, foot, toes)
NEAR = dict(plant=6, stay=8, at=-12.0, swing=[(15.0, 66, -58, 0, 60), (16.3, 104, 34, 84, 130), (17.2, 92, 96, 170, 180), (18.4, 98, 102, 174, 184),
                                             (19.6, 92, 93, 168, 178), (20.8, 56, 22, 92, 104)])
FAR = dict(plant=14, stay=8, at=-10.0, swing=[(7.0, -8, -72, -14, 30), (8.0, 4, -112, -98, -50), (9.0, 14, -140, -150, -100), (10.0, 60, -60, -10, 40),
                                            (11.0, 112, -14, 14, 70), (12.0, 62, -24, 4, 60), (13.0, 114, -6, 26, 84)])


def curve(keys, f):
    ks = [(k - N, v) for k, v in keys if k != N] + list(keys) + [(k + N, v) for k, v in keys if k]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if a <= f <= b and b > a:
            u = (f - a) / (b - a)
            return va + (vb - va) * u * u * (3 - 2 * u)
    return ks[-1][1]


def direction(a, b):
    return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))


def on_ground(leg, k, dip, dx):
    """The leg standing, k frames after it was planted."""
    late = max(0.0, (k / leg["stay"] - 0.55) / 0.45) ** 2
    hip = (HIPX + dx, 97.0 + dip)
    j = ls.leg_joints(hip, (HIPX + leg["at"] + STEP * k, ls.GROUND - 1.0 - 1.5 * late), 46.0 + 30.0 * late)
    return j


def angles(j):
    return [direction(j[0], j[1]), direction(j[1], j[2]), direction(j[2], j[3]), 90.0]


def leg_at(leg, f, dx):
    k = (f - leg["plant"]) % N
    dip = curve(DIP, f % N)
    if k <= leg["stay"]:
        return on_ground(leg, k, dip, dx), 90.0
    # in the air: from how it left the ground, over the keys, to how it will stand
    lift, land = leg["plant"] + leg["stay"], leg["plant"] + N
    t = leg["plant"] + k
    keys = [(lift, *angles(on_ground(leg, leg["stay"], curve(DIP, lift % N), dx)))]
    keys += [((a[0] + N if a[0] < leg["plant"] else a[0]), *a[1:]) for a in leg["swing"]]
    keys += [(land, *angles(on_ground(leg, 0, curve(DIP, land % N), dx)))]
    keys.sort()
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = u * u * (3 - 2 * u)
            th, sh, fo, toes = (p + (q - p) * u for p, q in zip(a[1:], b[1:]))
            break

    def go(p, ang, length):
        r = math.radians(ang)
        return p[0] - length * math.sin(r), p[1] + length * math.cos(r)
    hip = (HIPX + dx, 97.0 + dip)
    knee = go(hip, th, ls.LT)
    hock = go(knee, sh, ls.LS)
    toe = go(hock, fo, ls.LF)
    if toe[1] > ls.GROUND - 1.5:                    # it would go through the ground: the knee bends to clear it
        return ls.leg_joints(hip, (toe[0], ls.GROUND - 1.5), max(20.0, 90.0 - fo)), 90.0
    return (hip, knee, hock, toe), toes


TOES = {}           # leg (its toe point) -> which way its toes point


def leg_mask(j):
    toes = TOES.get(j[3], 90.0)
    if abs(toes - 90.0) < 4:
        return _mask(j)
    hip, knee, hock, toe = j
    r = math.radians(toes)
    fx, fy = -math.sin(r), math.cos(r)
    ux, uy = fy, -fx                                          # the top of the foot
    cx, cy = toe[0] + ux * 2.2, toe[1] + uy * 2.2
    block = stamp([(cx + fx * d, cy + fy * d, w) for d, w in ((-1.0, 2.8), (1.0, 2.9), (3.0, 2.8), (5.0, 2.5), (6.4, 2.0))])
    return ls.seg(hip, knee, 6.4, 4.4) | ls.seg(knee, hock, 4.4, 2.6) | ls.seg(hock, toe, 2.8, 3.2) | block


def leg_details(cv, j, far):
    toes = TOES.get(j[3], 90.0)
    if abs(toes - 90.0) < 4:
        return _details(cv, j, far)
    r = math.radians(toes)
    fx, fy = -math.sin(r), math.cos(r)
    x, y = j[3][0] + fy * 1.4 + fx * 8.0, j[3][1] - fx * 1.4 + fy * 8.0
    cv.px[stamp([(x, y, 1.6), (x + fx * 1.4, y + fy * 1.4, 1.1)])] = (*rgb(MAT["claw"][1]), 255)
    if 0 < y < ls.H and 0 <= x < ls.W - 1:
        cv.px[int(round(y - 1)), int(round(x))] = (*rgb(MAT["claw"][0]), 255)


_mask, _details = ls.leg_mask, ls.leg_details


def frame(f, pouch=False, eyes="half"):
    """One frame, lit, as canvas pixels. A dip is two drawings joined at the hips, as in lily_swing.body_frame."""
    ls.POUCH = pouch
    ls.use_variant("U6")
    c = int(round(curve(DIP, f)))
    near, nt = leg_at(NEAR, f, 0.0)
    far, ft = leg_at(FAR, f, 0.5)
    TOES.clear()
    TOES[near[3]], TOES[far[3]] = nt, ft
    sway = 2.0 * math.sin(2 * math.pi * f / N)
    tail = (sway - 0.45 * c, -0.12 * c, float(c))
    pose = dict(lean=curve(LEAN, f), near_arm_a=curve(NEAR_ARM, f), far_arm_a=curve(FAR_ARM, f), near_bend=6.0, far_bend=6.0,
                flap_dx=2.0 * math.sin(2 * math.pi * (f - 2) / N))
    up_legs = tuple(tuple((x, y - c) for x, y in j) for j in (near, far))
    ls.leg_mask, ls.leg_details = leg_mask, leg_details
    try:
        for j, t in zip(up_legs, (nt, ft)):
            TOES[j[3]] = t
        px = ls.draw_side(None, eyes, dict(pose, legs=up_legs, tail=(*tail, -float(c)))).px.copy()
        masks = {k: v.copy() for k, v in ls.LAST.items() if isinstance(v, np.ndarray)}
        if c:
            low = ls.draw_side(None, eyes, dict(pose, legs=(near, far), bob=float(c), tail=(*tail, 0.0)))
            cut = 97 + c

            def join(a, b):
                out = b.copy()
                out[:cut] = 0
                out[c:cut] = a[:cut - c]
                return out
            px = join(px, low.px)
            masks = {k: join(v, ls.LAST[k]) for k, v in masks.items()}
    finally:
        ls.leg_mask, ls.leg_details = _mask, _details
    return sl.light_pass(px, masks, **sl.VARIANTS["L1 front-like"])


def silly_side(pouch=False, eyes="half"):
    return [Image.fromarray(np.pad(frame(f, pouch, eyes), ((0, 0), (PAD, PAD), (0, 0))), "RGBA") for f in range(N)]


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    fr = silly_side()
    w, h = fr[0].size
    y0 = 24
    k = 3
    strip = Image.new("RGBA", (8 * w * k // 1, 2 * (h - y0) * k), (96, 112, 104, 255))
    for i, im in enumerate(fr):
        im = im.crop((0, y0, w, h)).resize((w * k, (h - y0) * k), 0)
        strip.alpha_composite(im, ((i % 8) * w * k, (i // 8) * (h - y0) * k))
    strip.save(os.path.join(out, "silly_strip.png"))
    gif = []
    k, wide = 3, 300
    for i in range(N * 5):
        bg = Image.new("RGBA", (wide, h - y0 + 6), (96, 112, 104, 255))
        bg.paste((70, 84, 78, 255), (0, ls.GROUND + 1 - y0, wide, h - y0 + 6))
        for x in range(-20, wide, 20):
            bg.paste((82, 98, 90, 255), (x, ls.GROUND + 3 - y0, x + 8, ls.GROUND + 4 - y0))
        bg.alpha_composite(fr[i % N].crop((0, y0, w, h)), (int(round(wide - w - STEP * i)), 0))
        gif.append(bg.convert("RGB").resize((wide * k, (h - y0 + 6) * k), 0))
    gif[0].save(os.path.join(out, "silly_walk.gif"), save_all=True, append_images=gif[1:], duration=1000 // FPS, loop=0)
