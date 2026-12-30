"""The squirrel that comes for her acorn instead of the magpie: long snout, two long teeth, eyes that have seen too much, a tail
bigger than the rest of it. Drawn facing left; it runs, so its fly1-3 are the steps of a gallop.
Usage: python -I lily_squirrel.py <out_dir>   -> squirrel_sheet.png (for review)
The game's pictures (critter_squirrel_<pose>_00.png) are written by lily_birds.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from lily_fishing import col, dots
from lily_pixels import MAT, Canvas, ell, line, poly

NAME = "squirrel"
W, H = 48, 32                 # feet on the bottom row, about its middle column
POSES = ("stand", "peck", "fly1", "fly2", "fly3")
MAT.update({"fur_": ("c8a888", "967050", "684a34", "2e1e14"), "furtail": ("a88868", "745640", "503828", "2e1e14"), "furbelly": ("f4e4c8", "dcc4a0", "b09470", "2e1e14")})

# per pose: body box, head's corner, tail (curve, thickness), legs near and far
LOOK = {
    "stand": ((20, 13, 31, 30), (10, 3), ([(29, 28), (37, 27), (41, 19), (38, 9), (31, 4)], 8), ([(23, 27), (19, 31)], [(28, 28), (24, 31)]), ([(22, 18), (17, 21)],)),
    "peck": ((19, 16, 33, 30), (6, 13), ([(31, 27), (38, 24), (41, 15), (37, 7)], 8), ([(23, 27), (20, 31)], [(30, 28), (27, 31)]), ([(21, 23), (15, 28)],)),
    "fly1": ((15, 14, 34, 23), (4, 8), ([(32, 18), (38, 15), (45, 13)], 7), ([(18, 21), (12, 25), (8, 24)], [(31, 21), (37, 25), (42, 24)]), ()),
    "fly2": ((17, 11, 32, 24), (6, 9), ([(30, 16), (36, 10), (39, 3)], 7), ([(20, 22), (23, 28), (20, 31)], [(29, 22), (24, 27), (28, 31)]), ()),
    "fly3": ((16, 14, 33, 24), (5, 11), ([(31, 17), (38, 14), (44, 7)], 7), ([(19, 22), (15, 27), (12, 31)], [(30, 22), (34, 26), (38, 28)]), ()),
}


def draw(cv, pose):
    body, (hx, hy), (tail, thick), legs, arms = LOOK[pose]
    cv.paint(line(tail, thick), "furtail")
    for a, b in zip(tail, tail[1:]):                      # lighter hairs down the middle of it
        cv.px[line([((a[0] + b[0]) // 2, (a[1] + b[1]) // 2), b])] = col("furtail", 0)
    for path in legs:
        cv.paint(line(path, 3), "fur_")
    cv.paint(ell(*body), "fur_")
    x0, y0, x1, y1 = body
    if pose in ("stand", "peck"):
        cv.paint(ell(x0, y0 + 4, x0 + 6, y1 - 2), "furbelly", outline=False)
    else:
        cv.paint(ell(x0 + 3, y1 - 4, x1 - 4, y1 - 1), "furbelly", outline=False)
    for path in arms:
        cv.paint(line(path, 3), "fur_")
    cv.paint(poly((hx + 9, hy + 2), (hx + 12, hy - 3), (hx + 14, hy + 3)), "fur_")                       # an ear, laid back
    cv.paint(poly((hx, hy + 6), (hx + 5, hy + 3), (hx + 9, hy), (hx + 14, hy + 2), (hx + 15, hy + 8), (hx + 10, hy + 11), (hx + 2, hy + 9)), "fur_")
    dots(cv, [(hx, hy + 6), (hx, hy + 7), (hx + 1, hy + 6)], "fur_", 3)                                   # nose
    for x in (hx + 3, hx + 5):                                                                            # the teeth
        for y in range(hy + 9, hy + 13):
            dots(cv, [(x, y)], "bobwhite", 0)
    dots(cv, [(hx + 4, hy + 9), (hx + 6, hy + 9), (hx + 7, hy + 9)], "fur_", 3)
    cv.paint(ell(hx + 6, hy + 1, hx + 11, hy + 6), "bobwhite")                                            # too much eye
    dots(cv, [(hx + 7, hy + 3), (hx + 7, hy + 4)], "fur_", 3)


def picture(pose):
    cv = Canvas()
    draw(cv, pose)
    return np.ascontiguousarray(cv.px[:H, :W])


def beak(pose):
    """Where its nose is: art px from the middle of the bottom row, as for the birds."""
    x, y = LOOK[pose][1]
    return [x + 1 - W // 2, y + 8 - H]


def write(out):
    for pose in POSES:
        Image.fromarray(picture(pose), "RGBA").save(os.path.join(out, f"critter_{NAME}_{pose}_00.png"))
    return {pose: beak(pose) for pose in POSES}


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    im = Image.new("RGBA", (5 * W * 6, H * 6 + 60), (59, 67, 84, 255))
    for i, pose in enumerate(POSES):
        p = Image.fromarray(picture(pose), "RGBA")
        im.alpha_composite(p.resize((W * 6, H * 6), 0), (i * W * 6, 0))
        im.alpha_composite(p, (i * W * 6 + 20, H * 6 + 20))
    im.save(os.path.join(sys.argv[1], "squirrel_sheet.png"))
