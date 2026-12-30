"""The squirrel that comes for her acorn instead of the magpie: golden, a long thin snout with a fat dark nose and two curved
fangs, eyes that have seen too much, and a grey banded tail bigger than the rest of it (after the user's pictures). Drawn facing left; it runs, so its fly1-3 are the steps of a gallop.
Usage: python -I lily_squirrel.py <out_dir>   -> squirrel_sheet.png (for review)
The game's pictures (critter_squirrel_<pose>_00.png) are written by lily_birds.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from lily_fishing import col, dots
from lily_pixels import MAT, Canvas, line
from lily_round import form, smooth

NAME = "squirrel"
OX = 5                        # room left of the poses' own columns for the long snout
W, H = 64, 40                 # feet on the bottom row, about its middle column
POSES = ("stand", "peck", "fly1", "fly2", "fly3")
MAT.update({"fur_": ("f0c070", "cc8a3c", "94562a", "301a10"), "furfar": ("a87038", "885428", "643a20", "301a10"),
            "furtail": ("c8c0b8", "938a84", "5c5452", "28201f"), "furbelly": ("fbf2e0", "dccdb4", "a8947c", "301a10"),
            "furear": ("f0b0a0", "c07868", "8c4c44", "301a10"), "furpaw": ("f8c4b4", "dc9484", "a86058", "301a10"),
            "furnose": ("8c6c60", "50342c", "38221c", "1c100c")})

# per pose: head (middle of the skull, how far the snout points down), body curve, tail curve, near and far legs (hip to toe), arms
LOOK = {
    "stand": dict(head=(19, 13, 1), body=[(23, 22, 4), (25, 27, 5.6), (27, 32, 6)],
                  tail=[(32, 35, 2.5), (40, 33, 4.5), (45, 25, 5.5), (42, 16, 5.8), (43, 8, 4.8), (49, 6, 3), (51, 10, 1)],
                  near=[[(29, 32, 4.2), (27, 36, 2)], [(27, 37.6, 1.3), (20, 37.8, 1.3)]], far=[[(23, 37, 1.3), (17, 37.4, 1.2)]],
                  arm=[(22, 22, 1.8), (19, 26, 1.4), (14, 24, 1.3)], arm2=[(21, 22, 1.6), (16, 22, 1.2)]),
    "peck": dict(head=(14, 22, 3), body=[(20, 27, 4), (26, 28, 5.6), (30, 32, 5.6)],
                 tail=[(35, 35, 2.5), (42, 32, 4.5), (46, 23, 5.4), (43, 15, 5.4), (44, 8, 4.4), (49.5, 7, 2.8), (51, 11, 1)],
                 near=[[(31, 32, 4.2), (29, 36, 2)], [(29, 37.6, 1.3), (22, 37.8, 1.3)]], far=[[(26, 37, 1.3), (20, 37.4, 1.2)]],
                 arm=[(20, 28, 1.8), (17, 33, 1.4), (11, 35.5, 1.3)], arm2=[(18, 28, 1.6), (13, 33, 1.2)]),
    "fly1": dict(head=(15, 16, 1), body=[(20, 21, 4), (27, 21, 4.4), (34, 22, 4.6)],
                 tail=[(37, 21, 2.2), (41, 18, 3.8), (45, 13, 4.8), (50, 12, 3.4), (52, 16, 1)],
                 near=[[(34, 23, 3.4), (39, 27, 2), (43, 28, 1.5), (47, 32, 1.2)]], far=[[(33, 24, 2.6), (37, 29, 1.6), (43, 33, 1.2)]],
                 arm=[(20, 23, 2.2), (15, 28, 1.5), (8, 28, 1.3)], arm2=[(21, 23, 1.8), (18, 30, 1.3), (12, 32, 1.2)]),
    "fly2": dict(head=(17, 15, 2), body=[(22, 20, 4), (27, 18.5, 4.8), (32, 22, 5)],
                 tail=[(36, 21, 2.2), (41, 17, 4), (43, 11, 5), (46, 6, 3.8), (50.5, 6, 2), (51, 9, 0.8)],
                 near=[[(32, 24, 3.8), (27, 29, 2), (30, 32, 1.5), (24, 34.5, 1.3)]], far=[[(30, 25, 2.6), (24, 29, 1.6), (20, 32, 1.2)]],
                 arm=[(22, 23, 2.2), (25, 28, 1.5), (30, 34, 1.3)], arm2=[(22, 23, 1.8), (22, 30, 1.3), (26, 35, 1.2)]),
    "fly3": dict(head=(16, 18, 1), body=[(21, 23, 4), (28, 21, 4.6), (34, 23, 4.8)],
                 tail=[(37, 22, 2.2), (42, 20, 4), (45.5, 13, 5.2), (48, 8, 3.8), (51.5, 9, 2), (52, 12, 0.8)],
                 near=[[(34, 25, 3.8), (35, 31, 2), (39, 33, 1.5), (37, 37.6, 1.3), (33, 37.8, 1.2)]], far=[[(32, 26, 2.6), (31, 32, 1.6), (34, 36.6, 1.2)]],
                 arm=[(21, 25, 2.2), (18, 31, 1.5), (13, 37.4, 1.3)], arm2=[(22, 25, 1.8), (22, 31, 1.3), (18, 36.6, 1.2)]),
}


def tail(cv, pts):
    """Bushy and grey, with dark bands across it and a dark tip: tufts of hair stand off it on both sides, lying back along the way it grows."""
    c = smooth(pts)
    tufts = []
    for i in range(12, len(c) - 9, 8):
        (x, y, r), (nx, ny, _) = c[i], c[i + 5]
        gx, gy = nx - x, ny - y
        n = max(0.1, np.hypot(gx, gy))
        gx, gy = gx / n, gy / n
        for side in (1, -1):
            ox, oy = -gy * side, gx * side
            tufts.append([(x + ox * r * 0.6, y + oy * r * 0.6, 1.6), (x + ox * (r + 0.8) + gx * 3, y + oy * (r + 0.8) + gy * 3, 0.4)])
    mask = form(cv, [pts] + tufts, "furtail")
    yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
    at = np.argmin([np.hypot(xx - x, yy - y) for x, y, _ in c], axis=0) / len(c)
    off = np.min([np.hypot(xx - x, yy - y) for x, y, _ in c], axis=0)
    wave = at + 0.012 * ((xx + yy) % 2) - off * 0.006                    # the bands bend back at the sides, with ragged edges
    for a, b in ((0.3, 0.36), (0.46, 0.52), (0.62, 0.68), (0.8, 1.1)):
        band = mask & (wave > a) & (wave < b)
        cv.px[band] = col("furtail", 2)


def head(cv, x, y, down):
    form(cv, [(x + 2.6, y - 5, 1.6), (x + 3.4, y - 7, 1.5)], "furfar")                                     # the far ear
    form(cv, [(x - 5, y - 5, 2.6)], "bobwhite", edge="fur_", hi=-0.2, lo=-2)                               # the far eye bulges over the brow
    dots(cv, [(x - 6, y - 6), (x - 5, y - 6), (x - 6, y - 5)], "fur_", 2)
    dots(cv, [(x - 5, y - 5)], "furnose", 3)
    tip = y + 1.4 + down
    form(cv, [(x + 0.5, y, 4.8), (x - 4, y + 0.6 + down * 0.3, 2.9), (x - 9, y + 1.2 + down * 0.7, 1.7), (x - 13, tip, 1.5)], "fur_", seam="fur_")
    form(cv, [(x + 2.6, y + 2.6, 2.1), (x - 0.5, y + 3.4, 1.4), (x - 4, y + 2.8 + down * 0.4, 0.8)], "furbelly", outline=False)      # pale cheek and jaw
    cv.px[line([(x - 11, int(round(tip)) + 1), (x - 7, int(round(y + 2.4 + down * 0.6))), (x - 2, int(round(y + 3 + down * 0.3)))])] = col("fur_", 2)      # a long thin mouth
    form(cv, [(x - 14.6, tip - 0.6, 1.9)], "furnose", hi=0.45)                                            # the nose
    for fx, n in ((x - 12, 4), (x - 9, 4)):                                                               # two thin fangs, curving back
        fy = int(round(tip)) + 2
        path = [(fx, fy), (fx, fy + 1), (fx, fy + 2), (fx + 1, fy + 3), (fx + 2, fy + 4)][:n]
        for a, b in path:
            for q in ((a - 1, b), (a + 1, b), (a, b + 1)):
                dots(cv, [q], "fur_", 3)
        for k, q in enumerate(path):
            dots(cv, [q], "bobwhite", 0 if k < 3 else 1)
    form(cv, [(x + 4.6, y - 3.6, 2.3)], "fur_", hi=0.2)                                                   # the near ear, round
    form(cv, [(x + 5, y - 3.4, 1.1)], "furear", outline=False)
    form(cv, [(x, y - 2, 3.5)], "bobwhite", edge="fur_", hi=-0.3, lo=-0.75)                               # the near eye, far too wide
    for i in range(3):
        dots(cv, [(x - 2 + i, y - 4), (x - 2 + i, y - 3), (x - 2 + i, y - 2)], "fur_", 2)                 # a brown iris, a dark pupil, a glint
    dots(cv, [(x - 2, y - 3), (x - 1, y - 3), (x - 2, y - 2), (x - 1, y - 2)], "furnose", 3)
    dots(cv, [(x - 1, y - 4)], "bobwhite", 0)


def draw(cv, pose):
    def moved(v):
        return [moved(q) for q in v] if isinstance(v, list) else (v[0] + OX, *v[1:])

    look = {k: moved(v) if k != "head" else v for k, v in LOOK[pose].items()}
    x, y, down = look["head"]
    x += OX

    def limb(curves, mat, **kw):
        form(cv, curves, mat, **kw)
        px, py, pr = (curves[-1] if isinstance(curves[-1], list) else curves)[-1]
        form(cv, [(px, py, pr + 0.2), (px - 1.4, py + 0.1, pr - 0.1)], "furpaw", outline=True, seam="furpaw", hi=0.3)       # bare pink fingers and toes

    tail(cv, look["tail"])
    limb(look["arm2"], "furfar")
    limb(look["far"], "furfar")
    body = look["body"]
    form(cv, body, "fur_")
    if pose in ("stand", "peck"):
        front = [(x_ - r * 0.42, y_ + r * 0.12, r * 0.62) for x_, y_, r in body]
    else:
        front = [(x_, y_ + r * 0.5, r * 0.5) for x_, y_, r in body]
    form(cv, front, "furbelly", outline=False)
    limb(look["near"], "fur_", seam="fur_")
    head(cv, x, y, down)
    limb(look["arm"], "fur_", seam="fur_")


def picture(pose):
    cv = Canvas()
    draw(cv, pose)
    return np.ascontiguousarray(cv.px[:H, :W])


def beak(pose):
    """Where its teeth are: art px from the middle of the bottom row, as for the birds."""
    x, y, down = LOOK[pose]["head"]
    return [x + OX - 11 - W // 2, y + 6 + down - H]


def write(out):
    for pose in POSES:
        Image.fromarray(picture(pose), "RGBA").save(os.path.join(out, f"critter_{NAME}_{pose}_00.png"))
    return {pose: beak(pose) for pose in POSES}


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    im = Image.new("RGBA", (3 * W * 7, 2 * H * 7 + 60), (59, 67, 84, 255))
    for i, pose in enumerate(POSES):
        p = Image.fromarray(picture(pose), "RGBA")
        im.alpha_composite(p.resize((W * 7, H * 7), 0), (i % 3 * W * 7, i // 3 * H * 7))
        im.alpha_composite(p, (i * 80 + 20, 2 * H * 7 + 10))
    im.save(os.path.join(sys.argv[1], "squirrel_sheet.png"))
