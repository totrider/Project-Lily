"""The squirrel that comes for her acorn instead of the magpie: a long snout with two long teeth, eyes that have seen too much, and
a tail bigger than the rest of it. Drawn facing left; it runs, so its fly1-3 are the steps of a gallop.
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
W, H = 56, 40                 # feet on the bottom row, about its middle column
POSES = ("stand", "peck", "fly1", "fly2", "fly3")
MAT.update({"fur_": ("d0a27c", "a06f4c", "70462f", "2c1912"), "furfar": ("8a5e42", "70462f", "56331f", "2c1912"),
            "furtail": ("c09474", "8a5c40", "5c3826", "2c1912"), "furbelly": ("fff2dc", "ecd2ac", "c09c74", "2c1912"),
            "furear": ("f0b0a0", "d88878", "a85c54", "2c1912")})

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
    """Bushy: tufts of hair stand off it on both sides, lying back along the way it grows."""
    c = smooth(pts)
    tufts = []
    for i in range(12, len(c) - 9, 9):
        (x, y, r), (nx, ny, _) = c[i], c[i + 5]
        gx, gy = nx - x, ny - y
        n = max(0.1, np.hypot(gx, gy))
        gx, gy = gx / n, gy / n
        for side in (1, -1):
            ox, oy = -gy * side, gx * side
            tufts.append([(x + ox * r * 0.6, y + oy * r * 0.6, 1.6), (x + ox * (r + 0.8) + gx * 3, y + oy * (r + 0.8) + gy * 3, 0.4)])
    form(cv, [pts] + tufts, "furtail")
    ends = [(x + 0.0, y + 0.0) for x, y, r in c]
    dark = [(int(round(x)), int(round(y))) for x, y in ends[14:-10]]          # a dark stripe down the middle, broken into hairs
    for i, (x, y) in enumerate(dark):
        if i % 9 < 6 and 0 <= x < W and 0 <= y < H:
            cv.px[y, x] = col("furtail", 2)


def head(cv, x, y, down):
    form(cv, [(x + 4, y - 4, 1.7), (x + 6.5, y - 7.5, 1.2)], "furfar")                                   # the far ear
    form(cv, [(x - 4.4, y - 5, 2.7)], "bobwhite", edge="fur_", hi=0.2)                                  # the far eye bulges over the brow
    dots(cv, [(x - 6, y - 6), (x - 6, y - 5)], "fur_", 3)
    form(cv, [[(x, y, 5.2), (x - 5, y + 1.5 + down * 0.5, 3.4), (x - 11, y + 2 + down, 1.9)]], "fur_")
    jaw = [[(x - 1, y + 4, 2), (x - 6, y + 3.6 + down * 0.6, 1.6), (x - 10, y + 3.4 + down, 1)]]
    form(cv, jaw, "furbelly", outline=False)
    form(cv, [(x + 2, y - 4, 2.2), (x + 4.5, y - 8, 1.3)], "fur_")                                       # the near one
    dots(cv, [(x + 3, y - 5), (x + 3, y - 6), (x + 4, y - 7)], "furear", 1)
    form(cv, [(x - 12.5, y + 1.2 + down, 1.3)], "fur_", outline=False)                                   # nose
    nx, ny = x - 13, y + int(round(down))
    dots(cv, [(nx, ny), (nx + 1, ny), (nx - 1, ny + 1), (nx, ny + 1), (nx + 1, ny + 1), (nx, ny + 2)], "fur_", 3)
    dots(cv, [(nx, ny)], "furbelly", 2)
    ty = y + 5 + int(round(down * 0.8))                                                                  # the teeth
    for tx in (x - 9, x - 6):
        for i, tone in enumerate((0, 0, 0, 1, 1)):
            for k in (0, 1):
                if i < 4 or k == 1:
                    dots(cv, [(tx + k, ty + i)], "bobwhite", tone if k == 0 else tone + 1)
            dots(cv, [(tx - 1, ty + i), (tx + 2, ty + i)], "fur_", 3)
        dots(cv, [(tx, ty + 4), (tx + 1, ty + 5)], "fur_", 3)
    form(cv, [(x, y - 2, 3.3)], "bobwhite", edge="fur_", hi=-0.3, lo=-0.75)                                           # the near one, far too wide
    dots(cv, [(x - 2, y - 2), (x - 1, y - 2), (x - 2, y - 1), (x - 1, y - 1)], "fur_", 3)


def draw(cv, pose):
    look = LOOK[pose]
    tail(cv, look["tail"])
    form(cv, look["arm2"], "furfar")
    form(cv, look["far"], "furfar")
    body = look["body"]
    form(cv, body, "fur_")
    if pose in ("stand", "peck"):
        front = [(x - r * 0.45, y + r * 0.1, r * 0.55) for x, y, r in body]
    else:
        front = [(x, y + r * 0.55, r * 0.45) for x, y, r in body]
    form(cv, front, "furbelly", outline=False)
    form(cv, look["near"], "fur_", seam="fur_")
    x, y, down = look["head"]
    form(cv, look["arm"], "fur_", seam="fur_")
    head(cv, x, y, down)


def picture(pose):
    cv = Canvas()
    draw(cv, pose)
    return np.ascontiguousarray(cv.px[:H, :W])


def beak(pose):
    """Where its teeth are: art px from the middle of the bottom row, as for the birds."""
    x, y, down = LOOK[pose]["head"]
    return [x - 7 - W // 2, y + 8 + down - H]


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
