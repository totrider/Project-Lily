"""Her cube: three of the same find go in, one better find comes out. Designs for review (25 x 25, like the loot boxes).

    python -I Art\\Pipeline\\lily_cube.py Art\\Work\\cube

writes cube_sheet.png (each design closed and open, large and at her size, with a loot box beside it for scale) and one
picture per design and state. CHOSEN names the design the game gets once the user has picked.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # run with -I: the script's folder is not on the path

import numpy as np
from PIL import Image, ImageDraw

import lily_finds as lf
from lily_finds import E, P, R, point
from lily_hook import Art, big, over
from lily_pixels import rgb

W = 25
CHOSEN = "A  Rune box"            # the user's pick (2026-12-05): reads cleanest as a cube, closed and open


def L(a, pts, mat, tone):
    a.fill(a.mask("line", pts), mat, tone)


def glow(a, pts, mat="gem"):
    """Loose pixels of light: the first of each pair white-hot, then the material's highlight."""
    for i, (x, y) in enumerate(pts):
        a.put(x, y, "white" if i % 3 == 0 else mat, 0)


# ---- A: "Rune box" - a bronze casket seen a little from above, bone corner caps, a glowing rune on the front -------------------

def cube_a(a, open_=False):
    top = 8 if not open_ else 11                      # the row the front face begins at
    # front, side, and (closed) the top face
    R(a, [4, top, 16, 21], "bronze", 1)
    P(a, [(17, top), (20, top - 3), (20, 18), (17, 21)], "bronze", 2)
    for y in range(top, 22):
        a.put(4, y, "bronze", 0)
    for x in range(4, 17):
        a.put(x, 21, "bronze", 2)
    if not open_:
        P(a, [(4, 7), (7, 4), (20, 4), (17, 7)], "bronze", 0)
        for x in range(5, 17):                         # the lid's seam, and its shadow on the side
            a.put(x, 11, "bronze", 2)
        a.put(17, 11, "bronze", 3), a.put(18, 10, "bronze", 3), a.put(19, 9, "bronze", 3), a.put(20, 8, "bronze", 3)
        for x, y in ((9, 5), (12, 5), (15, 5), (11, 6), (14, 6)):      # chasing on the lid
            a.put(x, y, "bronze", 1)
    else:
        # the open top: light inside, the lid standing up behind it on its hinge
        P(a, [(4, 10), (7, 7), (20, 7), (17, 10)], "gem", 0)
        for x in range(8, 18):
            a.put(x, 8, "white", 0)
        R(a, [7, 1, 20, 6], "bronze", 2)
        for x in range(7, 21):
            a.put(x, 1, "bronze", 1), a.put(x, 6, "bronze", 3)
        R(a, [9, 3, 18, 4], "bronze", 3)               # the lid's hollow underside
        glow(a, [(4, 6), (3, 3), (5, 1), (23, 5), (22, 2), (2, 8)])               # sparks beside the lid, clear of it
    # bone corner caps
    for x0, y0 in ((4, top), (15, top), (4, 20), (15, 20)):
        for dx in (0, 1):
            for dy in (0, 1):
                a.put(x0 + dx, y0 + dy, "bone", 0 if dy == 0 else 1)
    a.put(17, 20, "bone", 2), a.put(17, 21, "bone", 2), a.put(20, 17, "bone", 2), a.put(20, 18, "bone", 2)
    # the rune: a trunk with two raised arms and a foot
    cy = top + 7 if not open_ else top + 5
    for dy in range(-3, 4):
        a.put(10, cy + dy, "gem", 1)
    for dx, dy in ((-2, -3), (-1, -2), (1, -2), (2, -3), (-1, 3), (1, 3), (-2, 1), (2, 1)):
        a.put(10 + dx, cy + dy, "gem", 1)
    a.put(10, cy, "white", 0), a.put(10, cy - 1, "gem", 0)
    if open_:
        a.put(10, cy - 2, "white", 0), a.put(9, cy - 2, "gem", 0), a.put(11, cy - 2, "gem", 0)


# ---- B: "Crystal heart" - a dark stone block in a brass frame, a crystal behind a round window ---------------------------------

def cube_b(a, open_=False):
    def half(x0, x1, lit):
        R(a, [x0, 5, x1, 21], "slate", 1)
        for x in range(x0, x1 + 1):
            a.put(x, 5, "bronze", 0), a.put(x, 6, "bronze", 1), a.put(x, 21, "bronze", 2), a.put(x, 20, "bronze", 1)
        for y in range(5, 22):
            a.put(x0 if lit else x1, y, "bronze", 0 if lit else 2)
            a.put(x0 + 1 if lit else x1 - 1, y, "bronze", 1)
        for y in (5, 6, 20, 21):                       # corner studs
            a.put(x0 if lit else x1, y, "bone", 0), a.put(x0 + 1 if lit else x1 - 1, y, "bone", 1)

    if not open_:
        half(4, 12, True)
        half(12, 20, False)
        for y in range(7, 20):                         # where the halves meet
            a.put(12, y, "slate", 2)
        E(a, [8, 9, 16, 17], "bronze", 1)              # the window's rim
        E(a, [9, 10, 15, 16], "gem", 1)
        for x, y in ((10, 11), (11, 10), (11, 11), (10, 12), (12, 11)):
            a.put(x, y, "gem", 0)
        for x, y in ((14, 14), (13, 15), (14, 15), (13, 16), (12, 16)):
            a.put(x, y, "gem", 2)
        L(a, [(12, 10), (12, 16)], "gem", 2)           # the crystal's middle edge
        a.put(11, 11, "white", 0)
        for x, y in ((6, 9), (18, 9), (6, 17), (18, 17), (7, 13), (17, 13)):   # chiselled marks
            a.put(x, y, "slate", 0)
    else:
        half(1, 7, True)
        half(17, 23, False)
        for x, y in ((3, 9), (5, 13), (3, 17), (21, 9), (19, 13), (21, 17)):
            a.put(x, y, "slate", 0)
        R(a, [8, 8, 16, 18], "ink", 1)                 # the dark inside
        point(a, "gem", x=12, top=3, bottom=21, half=3)
        a.put(11, 8, "white", 0), a.put(11, 9, "white", 0), a.put(10, 11, "white", 0)
        glow(a, [(12, 1), (9, 3), (15, 3), (8, 6), (16, 6), (12, 23), (9, 22), (15, 22), (8, 12), (16, 14)])


# ---- C: "Scale cube" - red scale hide in brass bands, seen corner-on; a crystal sits where the three bands meet ----------------

def cube_c(a, open_=False):
    top, ur, lr, bot, ll, ul, mid = (12, 3), (20, 7), (20, 16), (12, 22), (4, 16), (4, 7), (12, 11)
    P(a, [ul, mid, bot, ll], "red", 1)
    P(a, [mid, ur, lr, bot], "red", 2)
    if not open_:
        P(a, [top, ur, mid, ul], "red", 0)
    else:
        P(a, [top, ur, mid, ul], "gem", 0)
        P(a, [(12, 5), (17, 7), (12, 9), (7, 7)], "white", 0)
        # the lid's four leaves folded outward
        P(a, [ul, (2, 3), (7, 4)], "red", 0)
        P(a, [ur, (22, 3), (17, 4)], "red", 1)
        P(a, [(9, 4), (15, 4), (16, 0), (8, 0)], "red", 2)
        L(a, [(8, 0), (16, 0)], "bronze", 1)
        glow(a, [(12, 7), (9, 6), (15, 6), (12, 9), (5, 0), (19, 0)])
    # scales on the two side faces
    for x, y in ((6, 11), (8, 14), (6, 15), (9, 17), (7, 18), (10, 19), (8, 12), (10, 15)):
        a.put(x, y, "red", 2)
    for x, y in ((14, 14), (16, 12), (18, 13), (15, 17), (17, 16), (14, 19), (18, 10)):
        a.put(x, y, "red", 3)
    # brass bands along the edges that meet in the middle, and round the rim
    L(a, [mid, bot], "bronze", 1)
    L(a, [ul, mid], "bronze", 0)
    L(a, [mid, ur], "bronze", 1)
    if not open_:
        L(a, [ul, top], "bronze", 0)
        L(a, [top, ur], "bronze", 0)
    L(a, [ll, bot], "bronze", 2)
    L(a, [bot, lr], "bronze", 2)
    for y in range(7, 17):
        a.put(4, y, "bronze", 0), a.put(20, y, "bronze", 2)
    for x, y in (ll, lr, bot, ul, ur):                # rivets at the corners
        a.put(x, y, "bone", 0)
    if not open_:
        a.put(*top, "bone", 0)
        # the crystal where the bands meet
        for dx, dy, t in ((0, -1, 0), (-1, 0, 0), (0, 0, 1), (1, 0, 2), (0, 1, 2)):
            a.put(mid[0] + dx, mid[1] + dy, "gem", t)
        a.put(mid[0], mid[1] - 1, "white", 0)
    else:
        a.put(mid[0], mid[1], "white", 0), a.put(mid[0] - 1, mid[1], "gem", 0), a.put(mid[0] + 1, mid[1], "gem", 0)


CUBES = {"A  Rune box": cube_a, "B  Crystal heart": cube_b, "C  Scale cube": cube_c}


def cube(name, open_=False):
    a = Art(W, W)
    CUBES[name](a, open_)
    return a.render()


def sheet(path):
    K, gap, label = 10, 30, 22
    chest = lf.draw25(lf.chest)
    cell = W * K + 3 * (W * 2) + 60
    img = np.zeros((gap + len(CUBES) * (W * K + label + gap), gap + 2 * cell, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    labels = []
    for r, name in enumerate(CUBES):
        y = gap + r * (W * K + label + gap)
        for c, (state, o) in enumerate((("closed", False), ("open: the three things have gone in", True))):
            x = gap + c * cell
            px = cube(name, o)
            labels.append((x, y, f"{name}, {state}"))
            over(img, big(px, K), x, y + label)
            sx = x + W * K + 12
            over(img, big(px, 2), sx, y + label)
            over(img, big(chest, 2), sx + W * 2 + 8, y + label)
            labels.append((sx, y + label + W * 2 + 4, "her size, beside a loot box"))
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for lx, ly, text in labels:
        d.text((lx, ly), text, fill=(236, 226, 207, 255))
    im.save(path)


def write_cube(out_dir):
    """The game's pictures of the chosen design: find_cube_00.png (closed) and find_cube_open_00.png."""
    Image.fromarray(cube(CHOSEN), "RGBA").save(os.path.join(out_dir, "find_cube_00.png"))
    Image.fromarray(cube(CHOSEN, True), "RGBA").save(os.path.join(out_dir, "find_cube_open_00.png"))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in CUBES:
        for state, o in (("closed", False), ("open", True)):
            Image.fromarray(cube(name, o), "RGBA").save(os.path.join(out, f"cube_{name.split()[0]}_{state}.png"))
    sheet(os.path.join(out, "cube_sheet.png"))
    print("wrote", os.path.join(out, "cube_sheet.png"))
