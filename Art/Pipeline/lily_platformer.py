"""Finds nodding to plumber platformers: coins, a star, a shell, flower, mushroom, leaf, peel, recorder and a loot block. All
original pixel art on lily_hook's Art canvas, in lily_finds' colours. write() exports the game's pictures (lily_anim.py).
Usage: python -I lily_platformer.py <out_dir>   -> platformer_sheet.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_finds as lf
from lily_finds import M, Art, E, P, R, big, over, rgb


def _coin(a, mat):
    """An upright oval coin with a raised rim and a slot down the middle."""
    E(a, [5, 2, 15, 18], mat, 1)
    ring = a.mask("ellipse", [5, 2, 15, 18]) & ~a.mask("ellipse", [6, 3, 14, 17])
    for y, x in zip(*np.nonzero(ring)):
        a.put(int(x), int(y), mat, 0 if (x - 10) + (y - 10) < 0 else 2)
    for y in range(6, 15):
        a.put(9, y, mat, 2), a.put(10, y, mat, 0), a.put(11, y, mat, 0)
    a.put(11, 6, mat, 1), a.put(11, 14, mat, 2), a.put(10, 14, mat, 2)
    a.put(7, 6, "white", 0), a.put(7, 7, "white", 0), a.put(8, 5, "white", 0)


def _shade(a, mat, cx, cy):
    """One light over a thing made of several shapes: lit toward the upper left, shaded toward the lower right."""
    for y, x in zip(*np.nonzero(a.mat == mat)):
        d = (int(x) - cx) + (int(y) - cy)
        a.tone[y, x] = 0 if d < -5 else (2 if d > 4 else 1)


def coin_yellow(a):
    _coin(a, "sulfur")


def coin_red(a):
    _coin(a, "ruby")


def coin_blue(a):
    _coin(a, "blue")


def power_star(a):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = 11.5 if i % 2 == 0 else 5.8
        pts.append((round(12 + r * math.cos(ang)), round(13 + r * math.sin(ang))))
    P(a, pts, "gold", 1)
    m = a.mask("poly", pts)
    for y, x in zip(*np.nonzero(m)):
        d = (x - 12) + (y - 13)
        a.put(int(x), int(y), "gold", 0 if d < -5 else (2 if d > 6 else 1))
    for x, y in ((12, 5), (12, 6), (11, 8), (8, 11), (9, 11)):
        a.put(x, y, "white", 0)
    for x, y in ((3, 3), (21, 6), (20, 21)):                # twinkles beside it
        a.put(x, y, "white", 0)


def green_shell(a):
    P(a, [(2, 14), (3, 9), (6, 5), (10, 4), (14, 5), (17, 9), (18, 14)], "green", 1)
    for x, y in ((5, 8), (6, 7), (7, 6), (8, 5), (9, 5), (4, 10)):
        a.put(x, y, "green", 0)
    for x, y in ((14, 7), (15, 8), (16, 10), (17, 12), (17, 13)):
        a.put(x, y, "green", 2)
    for p, q in (((7, 9), (10, 7)), ((10, 7), (13, 9)), ((13, 9), (13, 12)), ((13, 12), (10, 14)), ((10, 14), (7, 12)),
                 ((7, 12), (7, 9)), ((7, 9), (4, 8)), ((13, 9), (16, 8)), ((7, 12), (3, 14)), ((13, 12), (17, 14)), ((10, 7), (10, 4))):
        a.fill(a.mask("line", [p, q]), "dgreen", 2)
    a.put(9, 9, "white", 0), a.put(8, 10, "white", 0)
    R(a, [2, 15, 18, 16], "cream", 1)                        # the pale rim
    for x in range(2, 19):
        a.put(x, 15, "cream", 0)
    for x in (5, 10, 15):
        a.put(x, 16, "cream", 2)
    R(a, [5, 17, 15, 17], "cream", 2)


def fire_flower(a):
    R(a, [10, 11, 11, 19], "green", 1)
    for y in range(11, 20):
        a.put(11, y, "green", 2)
    P(a, [(10, 18), (7, 17), (3, 13), (7, 13), (10, 16)], "green", 1)      # two leaves
    P(a, [(11, 18), (14, 17), (18, 13), (14, 13), (11, 16)], "green", 1)
    for x, y in ((4, 14), (5, 14), (6, 15), (16, 14), (15, 14)):
        a.put(x, y, "green", 0)
    E(a, [3, 1, 17, 11], "ruby", 1)
    E(a, [5, 3, 15, 9], "orange", 1)
    E(a, [7, 4, 13, 8], "sulfur", 1)
    a.put(8, 5, "white", 0), a.put(9, 5, "white", 0)
    a.put(6, 2, "ruby", 0), a.put(7, 2, "ruby", 0), a.put(5, 3, "ruby", 0)


def big_mushroom(a):
    E(a, [6, 9, 14, 18], "cream", 1)
    for y in range(12, 18):
        a.put(13, y, "cream", 2), a.put(7, y, "cream", 0)
    P(a, [(1, 11), (2, 6), (5, 3), (8, 1), (12, 1), (15, 3), (18, 6), (19, 11), (16, 12), (4, 12)], "ruby", 1)
    for x, y in ((3, 6), (4, 5), (5, 4), (6, 3), (2, 7)):
        a.put(x, y, "ruby", 0)
    for x in range(4, 17):
        a.put(x, 12, "ruby", 2)
    E(a, [7, 3, 12, 8], "cream", 1)                          # the spots
    E(a, [1, 7, 4, 10], "cream", 1)
    E(a, [15, 6, 18, 10], "cream", 1)
    a.put(8, 4, "white", 0), a.put(9, 4, "white", 0)


M.update({"tanleaf": ("e89a48", "bc6420", "8e4512", "4a2004"), "peel": ("fdffa8", "e4ee22", "aeba0e", "5c6604"),
          "peeltip": ("c8583c", "983020", "681a10", "380a06")})


def super_leaf(a):
    """A broad pointed leaf with a bite out of its upper left, banded across, on a short thick stalk."""
    m = a.mask("poly", [(12, 1), (15, 2), (18, 5), (20, 8), (21, 11), (20, 14), (17, 17), (13, 18), (9, 18), (5, 17),
                        (2, 14), (1, 11), (2, 7), (3, 4), (6, 2), (9, 1)])
    m &= ~a.mask("ellipse", [0, 0, 9, 9])
    for y, x in zip(*np.nonzero(m)):
        x, y = int(x), int(y)
        band = int((y + abs(x - 11) * 0.45) // 3.6) % 2                 # bands that sweep up from the midrib
        a.put(x, y, "tanleaf", min(2, band + (1 if x > 14 and y > 9 else 0)))
    for y in range(3, 18):
        a.put(11, y, "tanleaf", 2), a.put(12, y, "tanleaf", 0 if y < 8 else 1)
    R(a, [10, 19, 12, 20], "tanleaf", 1)
    R(a, [9, 21, 13, 21], "tanleaf", 1)
    for y in (19, 20, 21):
        a.put(12, y, "tanleaf", 2)


def banana_peel(a):
    """Standing on its own skin: the tall empty neck with its stalk, and three flaps curling out along the floor."""
    P(a, [(14, 11), (18, 13), (22, 13), (22, 14), (19, 16), (14, 16)], "peel", 2)                    # the flap behind
    P(a, [(10, 4), (13, 4), (14, 8), (15, 13), (15, 16), (8, 16), (8, 11), (9, 7)], "peel", 1)       # the neck
    P(a, [(9, 12), (7, 15), (4, 16), (1, 15), (0, 16), (2, 19), (6, 20), (10, 18), (11, 15)], "peel", 1)
    P(a, [(11, 15), (14, 13), (16, 17), (20, 19), (19, 21), (15, 21), (12, 19)], "peel", 1)
    for x, y in ((10, 5), (10, 6), (10, 7), (9, 8), (9, 9), (9, 10), (9, 11), (9, 12), (8, 14), (7, 16), (6, 17), (4, 17),
                 (13, 15), (13, 16), (14, 18), (15, 19)):
        a.put(x, y, "peel", 0)
    for x, y in ((13, 6), (13, 7), (14, 9), (14, 10), (14, 11), (14, 12), (2, 18), (4, 19), (5, 19), (6, 19), (17, 20),
                 (18, 20), (16, 20)):
        a.put(x, y, "peel", 2)
    for y in range(13, 19):                                                                          # where it split
        a.put(11, y, "peel", 3 if y > 15 else 2)
    R(a, [11, 2, 12, 3], "peel", 2)
    a.put(11, 1, "peeltip", 1), a.put(12, 1, "peeltip", 2)
    for x, y in ((0, 15), (0, 16), (1, 15), (1, 16), (19, 20), (20, 19), (19, 19), (22, 13), (21, 13)):
        a.put(x, y, "peeltip", 1)


def warp_whistle(a):
    """A short upright pipe in orange: a notched mouthpiece, a dark joint, and three square holes down a rounded body."""
    def pipe(y0, y1):
        for y in range(y0, y1 + 1):
            for x, tone in zip(range(7, 14), (0, 0, 1, 1, 1, 2, 2)):
                a.put(x, y, "orange", tone)

    pipe(1, 4)                                                          # the mouthpiece
    for x, y in ((9, 1), (10, 1), (11, 1), (9, 2), (10, 2), (11, 2)):
        a.mat[y, x] = ""                                                # its notch
    for x in range(8, 13):
        a.put(x, 5, "rust", 3)                                          # the joint, drawn in
    pipe(6, 19)
    for x in range(7, 14):
        a.put(x, 6, "sulfur", 1 if x < 10 else 2)                       # the lit top of the body
        a.put(x, 19, "rust", 1)                                         # the rim at its foot
    for y in (8, 12, 16):
        for x in range(9, 12):
            for k in range(2):
                a.put(x, y + k, "ink", 1)
            a.put(x, y + 2, "orange", 0)                                # light catching the hole's lower edge


def block(a, trim="tin", spent=False):
    """The mystery block: a riveted cube with a question mark; dull and dented once it has been emptied."""
    body = "brown" if spent else "orange"
    R(a, [2, 2, 22, 22], body, 1)
    for i in range(2, 23):
        a.put(i, 2, body, 0), a.put(2, i, body, 0), a.put(i, 22, body, 2), a.put(22, i, body, 2)
    for i in range(3, 22):
        a.put(i, 3, trim, 0), a.put(3, i, trim, 0), a.put(i, 21, trim, 2), a.put(21, i, trim, 2)
    for x, y in ((5, 5), (19, 5), (5, 19), (19, 19)):
        a.put(x, y, "white" if not spent else trim, 0), a.put(x + 1, y, body, 2), a.put(x, y + 1, body, 2)
    if spent:
        for p, q in (((9, 8), (12, 12)), ((12, 12), (10, 15)), ((12, 12), (16, 14))):
            a.fill(a.mask("line", [p, q]), body, 3)
        return
    mark = [(9, 7, 15, 8), (8, 8, 10, 10), (14, 8, 16, 12), (12, 11, 14, 13), (11, 13, 13, 15), (11, 17, 13, 19)]
    for x0, y0, x1, y1 in mark:                              # its shadow first, then the mark
        R(a, [x0 + 1, y0 + 1, x1 + 1, y1 + 1], "rust", 2)
    for x0, y0, x1, y1 in mark:
        R(a, [x0, y0, x1, y1], "cream", 0)


ITEMS = [    # label, size, drawing
    ("Yellow coin", 21, coin_yellow), ("Red coin", 21, coin_red), ("Blue coin", 21, coin_blue),
    ("Gold coin (in game, to compare)", 21, lambda a: lf.coin(a)),
    ("Bright star", 25, power_star), ("Green shell", 21, green_shell), ("Ember flower", 21, fire_flower),
    ("Red mushroom", 21, big_mushroom), ("Russet leaf", 23, super_leaf), ("Banana peel", 23, banana_peel),
    ("Little recorder", 21, warp_whistle),
]


FINDS = [    # find id (assets/data/finds.json), size, drawing
    ("coin_yellow", 21, coin_yellow), ("coin_red", 21, coin_red), ("coin_blue", 21, coin_blue), ("bright_star", 25, power_star),
    ("green_shell", 21, green_shell), ("ember_flower", 21, fire_flower), ("red_mushroom", 21, big_mushroom),
    ("russet_leaf", 23, super_leaf), ("banana_peel", 23, banana_peel), ("little_recorder", 21, warp_whistle),
]


def write(out_dir):
    """find_<id>_00.png for each, and the mystery block as a third loot box: closed and spent ("open") per rarity."""
    for id_, n, fn in FINDS:
        Image.fromarray(draw(n, fn), "RGBA").save(os.path.join(out_dir, f"find_{id_}_00.png"))
    for rarity, trim in lf.RARITY_TRIM:
        Image.fromarray(draw(25, block, trim=trim), "RGBA").save(os.path.join(out_dir, f"find_block_{rarity}_00.png"))
        Image.fromarray(draw(25, block, trim=trim, spent=True), "RGBA").save(os.path.join(out_dir, f"find_block_{rarity}_open_00.png"))


def draw(n, fn, **kw):
    a = Art(n, n)
    fn(a, **kw)
    return a.render()


def sheet(path):
    K, cw, ch, cols = 8, 270, 240, 4
    cells = [(label, draw(n, fn)) for label, n, fn in ITEMS]
    cells += [("Mystery block", draw(25, block)), ("Mystery block, emptied", draw(25, block, spent=True))]
    cells += [(f"Block: {r}", draw(25, block, trim=m)) for r, m in lf.RARITY_TRIM]
    rows = (len(cells) + cols - 1) // cols
    img = np.zeros((rows * ch, cols * cw, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    for i, (_, px) in enumerate(cells):
        x, y = i % cols * cw, i // cols * ch
        over(img, big(px, K), x + 10, y + 8)
        over(img, big(px, 2), x + 215, y + 130)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for i, (label, _) in enumerate(cells):
        d.text((i % cols * cw + 12, i // cols * ch + 218), label, fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(os.path.join(sys.argv[1], "platformer_sheet.png"))
