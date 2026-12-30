"""The mandrake's pictures for the game (drawn by lily_event_plants.mandrake): plant_mandrake_00..04 = mound, sprout, leaves, full grown
(asleep), the hole it leaves; mandrake_00.. = POSES below; find_mandrake_root_00 = the small root she keeps.
Usage: python -I lily_mandrake.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import Relief

# out of the ground: 0 and 1 screaming, 2 taking a breath, 3 asleep; still in it: 4 awake, 5 alarmed
POSES = [lambda: ep.mandrake("scream", swing=0, gape=1.0), lambda: ep.mandrake("scream", swing=5, gape=1.2), lambda: ep.mandrake("scream", swing=9, gape=0.45),
         lambda: ep.mandrake("asleep"), lambda: ep.mandrake("planted"), lambda: ep.mandrake("planted", eyes="wide")]


def picture(r):
    r.tidy()
    return np.array(r.picture())


def young(k):
    r = Relief(ep.MW, ep.MH)
    b = ep.MH - 3
    if k:
        ep.crown(r, 42, b - 5 - 8 * k, k)
    else:
        for tip in ((36, b - 13), (43, b - 16), (49, b - 12)):
            r.leaf([(42, b - 4), ((42 + tip[0]) / 2, tip[1] + 5), tip], 2.2, "dark leaf", seed=tip[0])
    ep.soil(r, 21, 63, b, 8, 4)
    return r.ground(b)


def hole():
    r = Relief(ep.MW, ep.MH)
    b = ep.MH - 3
    ep.soil(r, 19, 65, b, 7, 4)
    pit = ((r.xx - 42) / 10.5) ** 2 + ((r.yy - b + 5) / 2.6) ** 2 <= 1
    r.lay(pit, "earth", np.where(r.yy < b - 5, 0, 1), inner=0, shadow=0)
    for x, y, s in ((14, b - 1, 1.4), (69, b - 1, 1.7), (26, b - 8, 1.2)):
        r.tube([(x, y, s)], "earth", shadow=0)
    return r.ground(b)


def find():
    """Small, fast asleep, its leaves a tuft."""
    r = Relief(27, 27)
    x = 13
    for s in (-1, 1):
        r.tube([(x + s * 2.5, 20, 2), (x + s * 5, 23.5, 1.3), (x + s * 7.5, 24, 0.6)], "root", shadow=0)
        r.tube([(x + s * 3.5, 15.5, 1.5), (x + s * 7, 17.5, 1.1), (x + s * 8.5, 20, 0.5)], "root", shadow=0)
    r.tube([(x, 12.5, 4), (x, 16, 4.6), (x, 19.5, 3.8)], "root", ep.wrinkled(3))
    for tip, w in (((4, 4), 2.2), ((22, 3), 2.2), ((2, 10), 2), ((24, 9), 2), ((12, 1), 2.4)):
        r.leaf([(x, 10), ((x + tip[0]) / 2, tip[1] * 0.5 + 3), tip], w, "dark leaf", seed=tip[0])
    r.tube([(x - 1.5, 9, 1.2)], "berry", shadow=0), r.tube([(x + 2, 8.5, 1.2)], "berry", shadow=0)
    for s in (-1, 1):
        r.stroke([(x + s * 3, 14), (x + s, 14)], "root", 0)
    r.dot("root", 0, (x, 17))
    px = picture(r)
    on = px[..., 3] > 0
    ys, xs = np.where(on.any(1))[0], np.where(on.any(0))[0]
    return px[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]


def pictures():
    """(name, pixels): what stands in the ground ends on the ground row."""
    b = ep.MH - 3
    for i, r in enumerate((young(0), young(0.35), young(0.65), ep.mandrake("planted", eyes="shut"), hole())):
        yield f"plant_mandrake_{i:02d}", picture(r)[:b + 1]
    for i, draw in enumerate(POSES):
        yield f"mandrake_{i:02d}", picture(draw())[:b + 1] if i > 3 else picture(draw())
    yield "find_mandrake_root_00", find()


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 3, [px for _, px in pictures()]
    im = Image.new("RGBA", (6 * (ep.MW * z + 8), 2 * (ep.MH * z + 8)), (74, 92, 112, 255))
    for i, px in enumerate(pics):
        k = z
        p = Image.fromarray(np.ascontiguousarray(px)).resize((px.shape[1] * k, px.shape[0] * k), Image.NEAREST)
        im.alpha_composite(p, (i % 6 * (ep.MW * z + 8), i // 6 * (ep.MH * z + 8)))
    im.convert("RGB").save(os.path.join(out, "mandrake_game.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
