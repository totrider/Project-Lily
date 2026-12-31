"""Her hunting trap (Design/cooking.md): a crate propped on a stick, the bush she hides behind, the shadows that come for the
bait, the meat, raw and cooked, and the loose foods that get tossed in the pan. Usage: python -I lily_hunt.py <out_dir> writes the game's pictures; with --sheet the review sheets"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_pixels as lp
import lily_round as rf
import lily_salads as sal
from lily_pixels import MAT, Canvas, ell, grow, poly, rect, rgb

SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
MAT.update({
    "h_plank": ("e8b878", "c48c4c", "94602e", "3e2410"),
    "h_batten": ("f4cc90", "d8a05c", "a8703a", "3e2410"),
    "h_leaf": ("9cdc58", "58a838", "2f7430", "123818"),
    "h_card": ("dcb484", "b88c5c", "8c6640", "40280f"),
    "h_steak": ("ff9488", "d83c3c", "a02030", "4c0a16"),
    "h_fat": ("fffaf0", "fce4cc", "e0b09c", "6a3428"),
    "h_seared": ("c47c48", "8c4c28", "5c2c18", "28100a"),
    "h_crisp": ("e88050", "b84428", "7c2418", "380c08"),
    "h_pink": ("ffc4b0", "f49484", "c8605c", "5c1c20"),
    "h_link": ("f8a07c", "cc5c44", "94342c", "40100e"),
    "h_brown": ("f4b064", "c0702c", "844418", "381808"),
    "h_fowl": ("ffdcc4", "f4b49c", "cc8074", "643430"),
    "h_gold": ("ffd070", "e09030", "a45c18", "4c2408"),
    "h_mince": ("ff9c90", "e05c5c", "ac3444", "500e1c"),
    "h_bun": ("ffdc90", "e8a848", "b06c24", "542c0c"),
    "h_yolk": ("fff0a0", "ffc830", "dc8c10", "6a3c04"),
    "h_white": ("ffffff", "f8f6ee", "d4d4d0", "686868"),
    "h_plate": ("ffffff", "dce4ec", "a4b0c0", "3c4654"),
    "h_string": ("fff0c8", "e0c088", "a88450", "50381c"),
    "h_paper": ("fff4dc", "e8d4ac", "bca47c", "5c4a30"),
    "h_fry": ("fff0a0", "f8cc48", "cc9420", "6a4408"),
    "h_kernel": ("fffcc8", "fcec84", "d8bc48", "786018"),
    "h_grain": ("fff4cc", "f0d898", "c89c54", "6c4a1c"),
    "h_nut": ("f0b068", "c87c38", "8c4c1c", "3c1c08"),
    "h_acorn": ("d89858", "a4642c", "703c18", "301808"),
    "h_cap": ("a88860", "78583c", "503824", "281808"),
})


def line(a, b, w=0):
    return lp.line([a, b], w + 1)


dots, flat, col = sal.dots, sal.flat, sal.col


# ---- the crate -------------------------------------------------------------------------------------------------------------------
CW, CH = 40, 25


def crate(cv, x, y, deg=0.0, eyes=False):
    """A crate, open side down. (x, y) = its lower right corner, the hinge; deg = how far its left side is lifted."""
    a = math.radians(deg)

    def at(u, v):                                                           # u from the hinge to the left, v up
        return x - u * math.cos(a) + v * math.sin(a), y - u * math.sin(a) - v * math.cos(a)

    def board(u0, v0, u1, v1):
        return poly(at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1))
    cv.paint(poly(at(0, CH), at(CW, CH), at(CW - 5, CH + 5), at(5, CH + 5)), "h_batten", shade=False)            # its bottom, seen from above
    for u in (12, 21, 30):
        cv.px[line(at(u, CH), at(5 + (u - 5) * .92, CH + 4), 0) & board(3, CH, CW - 3, CH + 5)] = col("h_plank", 2)
    cv.paint(board(0, 0, CW, CH), "h_plank", shade=False)
    for i in range(3):                                                      # three planks: a lit edge, a dark joint
        lo, hi = i * CH / 3, (i + 1) * CH / 3
        flat(cv, board(1, hi - 1.6, CW - 1, hi - .8), "h_plank", 0)
        flat(cv, board(1, lo + .2, CW - 1, lo + 1.1), "h_plank", 2)
        if i:
            flat(cv, board(0, lo - .5, CW, lo + .3), "h_plank", 3)
        for u, l in ((9 + i * 7, 5), (27 - i * 6, 4)):                         # the grain
            flat(cv, board(u, lo + 3.6, u + l, lo + 4.3), "h_plank", 2)
    brace = poly(at(5, 1), at(9, 1), at(CW - 5, CH - 1), at(CW - 9, CH - 1))
    cv.paint(brace, "h_batten", rim=1)
    for u in (0, CW - 6):
        cv.paint(board(u, 0, u + 6, CH), "h_batten", rim=1)
        for v in (3.5, CH / 2, CH - 3.5):
            px, py = at(u + 3, v)
            cv.dots([(int(round(px)), int(round(py)))], "h_plank", 3)
    if eyes:                                                                # something looks out through the joint
        flat(cv, board(13, 7.4, 27, 11), "h_plank", 3)
        for u in (16, 23):
            px, py = at(u, 9)
            for dx in (0, 1):
                cv.px[int(py), int(px) + dx] = (255, 220, 70, 255)
    return at


def trap(cv, x, y, sprung=False, bait="carrot"):
    """Set: the crate tipped up on a stick, the bait under it, the string off to the right."""
    if sprung:
        crate(cv, x, y)
        return
    dark = poly((x, y), (x - CW + 3, y), (x - CW + 5, y - 17))
    at = crate(cv, x, y, 27)
    lx, ly = at(CW - 3, 0)
    cv.px[dark & (cv.px[..., 3] == 0)] = (24, 18, 30, 150)
    if bait == "carrot":
        cx = x - 27
        cv.paint(poly((cx - 6, y - 2), (cx + 3, y - 5), (cx + 4, y - 1)), "s_car", rim=1)
        cv.paint(poly((cx + 5, y - 4), (cx + 9, y - 7), (cx + 10, y - 4), (cx + 8, y - 2)), "s_leaf", rim=1)
    cv.paint(line((lx, y - 1), (lx + 1, ly + 1), 1), "s_wood", rim=1)         # the stick, forked at its top
    cv.px[line((lx + 3, y - 3), (x + 14, y), 0)] = col("h_string", 1)          # the string
    dots(cv, "h_string", 0, (int(lx) + 2, y - 3), (int(lx) + 2, y - 4))


FONT = {"F": ("111", "100", "110", "100", "100"), "R": ("110", "101", "110", "101", "101"), "E": ("111", "100", "110", "100", "111")}


def sign(cv, x, y):
    cv.paint(rect(x + 8, y - 10, x + 9, y), "s_wood", rim=1)
    cv.paint(rect(x, y - 19, x + 18, y - 10), "h_batten", rim=1)
    for n, letter in enumerate("FREE"):
        for r, row in enumerate(FONT[letter]):
            for c, on in enumerate(row):
                if on == "1":
                    cv.px[y - 17 + r, x + 2 + n * 4 + c] = col("h_plank", 3)


# ---- the bush --------------------------------------------------------------------------------------------------------------------
def bush(cv, x, y, balls, berries=None, seed=4):
    """Leaves in clumps over a few balls ((dx, dy, r) from the middle of its foot), lit from the upper left."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
    body = np.zeros(xx.shape, bool)
    for dx, dy, r in balls:
        body |= (xx - x - dx) ** 2 + ((yy - y - dy) * 1.08) ** 2 <= r * r
    body &= yy <= y
    cv.paint(body, "h_leaf", shade=False)
    flat(cv, body, "h_leaf", 2)
    clumps = []
    for dx, dy, r in balls:
        for _ in range(int(r * r * .42)):
            a, d = rng.uniform(0, math.tau), r * math.sqrt(rng.uniform(0, 1))
            lx, ly = dx + d * math.cos(a), dy + d * math.sin(a)
            light = (-.55 * (lx - dx) - .85 * (ly - dy)) / r + rng.normal(0, .16)
            if y + ly < y - 1:
                clumps.append((light, x + lx, y + ly))
    for light, lx, ly in sorted(clumps):                                    # the lit ones last
        tone = 0 if light > .52 else 1 if light > -.05 else 2
        side = rng.choice((-1, 1))
        leaf = [(0, 0), (side, 0), (side * 2, 1), (0, 1), (side, 1), (-side, 0)]
        for i, (a, b) in enumerate(leaf):
            px, py = int(lx) + a, int(ly) + b
            if 0 <= px < xx.shape[1] and 0 <= py < y:
                cv.px[py, px] = col("h_leaf", tone)
        px, py = int(lx) + side, int(ly) + 2
        if 0 <= px < xx.shape[1] and 0 <= py < y and body[py, px] and tone < 2:
            cv.px[py, px] = col("h_leaf", tone + 1 if tone else 2)
    ring = grow(cv.px[..., 3] > 0) & (cv.px[..., 3] == 0) & (yy <= y)
    cv.px[ring & grow(grow(body))] = col("h_leaf", 3)
    for bx, by in berries or ():
        cv.paint(ell(x + bx, y + by, x + bx + 2, y + by + 2), "s_tom", shade=False)
        dots(cv, "s_tom", 0, (x + bx, y + by))


ROUND_BUSH = [(-16, -12, 13), (15, -12, 14), (0, -20, 17), (-5, -9, 12), (8, -8, 12)]
BERRY_BUSH = [(-18, -10, 11), (-8, -19, 14), (9, -22, 15), (18, -11, 12), (0, -8, 13)]


def bush_round(cv, x, y):
    bush(cv, x, y, ROUND_BUSH)


def bush_berry(cv, x, y):
    bush(cv, x, y, BERRY_BUSH, ((-20, -14), (-12, -24), (-3, -12), (5, -28), (12, -17), (20, -14), (-10, -6), (9, -6)), seed=9)


def bush_card(cv, x, y):
    """The joke: a bush she cut out of cardboard and painted."""
    cv.paint(line((x + 13, y - 17), (x + 25, y), 1), "s_wood", rim=1)
    edge = [(-25, 0), (-27, -9), (-22, -12), (-24, -20), (-15, -22), (-14, -31), (-5, -30), (0, -38), (7, -31), (15, -32), (16, -23), (24, -21), (22, -12), (27, -8), (25, 0)]
    cv.paint(poly(*[(x + a, y + b) for a, b in edge]), "h_card", rim=2)
    inner = poly(*[(x + a * .86, y + b * .88 - 2) for a, b in edge])
    flat(cv, inner, "h_leaf", 1)
    for a, b in ((-14, -9), (-8, -22), (3, -13), (10, -24), (15, -10), (1, -30), (-17, -17)):       # brush strokes, not leaves
        for i in range(3):
            dots(cv, "h_leaf", 0 if (a + b) % 2 else 2, (x + a + i, y + b - (i == 1)), (x + a + i + 3, y + b - (i == 1)))
    for a, b in ((-10, -14), (9, -17)):
        cv.paint(ell(x + a, y + b, x + a + 4, y + b + 4), "s_tom", outline=False, rim=1)
    cv.px[poly((x + 17, y - 22), (x + 21, y - 25), (x + 24, y - 21), (x + 20, y - 18))] = (240, 228, 190, 235)       # tape
    flat(cv, rect(x - 2, y - 6, x + 9, y - 6), "h_card", 2)


# ---- what comes for the bait -------------------------------------------------------------------------------------------------------
def shadow(curves, eyes, extra=None):
    def draw(cv, frame=0):
        t = rf.tones(curves(frame), *cv.px.shape[:2], hi=.62)
        mask = t >= 0
        if extra is not None:
            mask |= extra(frame)
        yy, xx = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
        halo = grow(grow(mask)) & ~mask
        cv.px[halo & ((xx + yy + frame) % 2 == 0)] = (40, 30, 62, 110)       # it has no clear edge
        cv.px[grow(mask) & ~mask] = (34, 26, 52, 190)
        cv.px[mask] = (24, 18, 38, 255)
        cv.px[mask & (t == 0) & ((xx + yy) % 2 == 0)] = (52, 40, 78, 255)
        for x, y in eyes:
            y += frame % 2
            cv.px[y, x:x + 2] = (255, 226, 90, 255)
            cv.px[y + 1, x:x + 2] = (255, 160, 40, 255)
    return draw


def legs(xs, top, foot, r, frame, stride=3):
    out = []
    for i, x in enumerate(xs):
        d = stride * (1 if (i + frame) % 2 else -1)
        out.append([(x, top, r + 1), (x + d * .3, (top + foot) / 2, r), (x + d, foot, r), (x + d + 1.5, foot, r * .8)])
    return out


# all of them come from the left and look right
SHADOWS = [
    ("something small and round", 30, 28, shadow(lambda f: [[(12, 15 + f, 6.5), (16, 14 + f, 6)], [(17, 11 + f, 3), (21, 6 + f, 3.4)], [(24, 7 + f, 1.2), (27, 8 + f, .4)],
        [(8, 13 + f, 3), (3, 8 + f, 1.6), (2, 5 + f, .8)], [(20, 3 + f, 1), (19, 1 + f, .6)], *legs((12, 17), 20, 26, .5, f, 2)], ((21, 5),))),
    ("something with a snout", 44, 30, shadow(lambda f: [[(11, 14 + f, 8), (21, 13 + f, 9)], [(28, 13 + f, 6.5), (34, 15 + f, 4.6), (39, 17 + f, 2.8)], [(29, 8 + f, 2), (31, 3 + f, .6)],
        [(3, 11 + f, .7), (1, 8 + f, .8), (3, 6 + f, .6)], *legs((9, 13, 22, 26), 20, 27, 1.5, f, 2)], ((32, 11), (36, 12)))),
    ("something big with horns", 62, 44, shadow(lambda f: [[(14, 22 + f, 11), (27, 18 + f, 14), (34, 20 + f, 12)], [(42, 20 + f, 8), (50, 23 + f, 6), (54, 26 + f, 4.5)],
        [(44, 12 + f, 2), (47, 6 + f, 1.8), (53, 3 + f, .6)], [(50, 16 + f, 2), (56, 12 + f, 1.7), (59, 7 + f, .6)], [(4, 18 + f, 1), (1, 25 + f, .8), (2, 31 + f, 1.6)],
        *legs((13, 19, 32, 38), 31, 41, 2.4, f, 3)], ((47, 18), (52, 19)))),
    ("something long that steals bait", 46, 24, shadow(lambda f: [[(12, 15 - f, 4), (20, 12 + f, 4.6), (29, 15 - f, 4.2)], [(32, 12, 3.4), (37, 11, 3.2), (41, 13, 1.4)], [(35, 8, 1.4), (35, 6, .8)],
        [(9, 15 - f, 2.6), (4, 11, 2.8), (1, 6, 1)], *legs((12, 15, 27, 31), 17, 21, .9, f, 2)], ((37, 9),))),
]


# ---- meat: raw to keep (16 x 16), in the pan (16 x 8: foot row 7) raw and done, the dish (17 x 17) -----------------------------------------
def string(cv, *lines):
    for a, b in lines:
        cv.px[line(a, b, 0)] = col("h_string", 0)


def bow(cv, x, y):
    dots(cv, "h_string", 0, (x - 2, y - 1), (x - 1, y), (x + 1, y), (x + 2, y - 1), (x - 2, y), (x + 2, y))
    dots(cv, "h_string", 2, (x, y), (x - 1, y + 1), (x + 1, y + 1))


def r_steak(cv):
    m = poly((1, 4), (5, 1), (11, 1), (15, 4), (15, 8), (12, 11), (9, 15), (5, 14), (3, 10), (1, 8))      # broad at the top, a narrow end
    cv.paint(m, "h_fat", rim=1)
    cv.paint(poly((3, 5), (6, 3), (7, 3), (7, 12), (5, 11), (4, 9), (3, 7)), "h_steak", outline=False, rim=1)
    cv.paint(poly((10, 3), (12, 3), (13, 5), (13, 7), (10, 10)), "h_steak", outline=False, rim=1)
    bone = rect(8, 3, 9, 12) | rect(6, 2, 11, 3)                             # the T
    flat(cv, bone, "h_white", 1)
    flat(cv, rect(9, 4, 9, 12), "h_fat", 2)
    dots(cv, "h_fat", 1, (5, 6), (6, 8), (5, 9), (12, 6), (11, 5))


def r_bacon(cv):
    for y in (2, 7):
        for x in range(1, 15):
            w = y + (0, 0, 1, 1, 2, 1, 1, 0)[x % 8]
            for i, (mat, tone) in enumerate((("h_fat", 0), ("h_steak", 1), ("h_steak", 0), ("h_fat", 1), ("h_steak", 2))):
                cv.px[w + i, x] = col(mat, tone)
    ring = grow(cv.px[..., 3] > 0) & (cv.px[..., 3] == 0)
    cv.px[ring] = col("h_steak", 3)


def r_sausage(cv):
    rf.form(cv, [[(3, 4, 2.2), (7, 6, 2.6), (12, 4, 2.2)]], "h_pink")
    rf.form(cv, [[(3, 11, 2.2), (7, 13, 2.4), (12, 11, 2.2)]], "h_pink")
    string(cv, ((14, 5), (14, 10)))
    dots(cv, "h_string", 1, (13, 4), (13, 10), (1, 3), (1, 12))


def r_mince(cv):
    cv.paint(poly((0, 10), (4, 7), (12, 7), (15, 10), (12, 14), (3, 14)), "h_paper", rim=1)
    cv.paint(ell(3, 2, 12, 11), "h_mince")
    for x, y in ((5, 5), (8, 4), (10, 7), (6, 8), (9, 9), (4, 7), (7, 6)):
        dots(cv, "h_mince", 0, (x, y))
        dots(cv, "h_mince", 2, (x + 1, y + 1))


def drumstick(cv, x, y, mat, k=1.0, bone=1):
    """Meat at the upper left, its bone to the lower right."""
    rf.form(cv, [[(x + 6 * k, y + 6 * k, .9), (x + 9 * k, y + 9 * k, .9)], [(x + 9.4 * k, y + 8.4 * k, 1.2)], [(x + 8.4 * k, y + 9.6 * k, 1.2)]], "s_bone")
    rf.form(cv, [[(x + 2.5 * k, y + 2.5 * k, 3.4 * k), (x + 5.5 * k, y + 5.5 * k, 1.8 * k)]], mat)


def r_drum(cv):
    drumstick(cv, 2, 2, "h_fowl", 1.15)
    string(cv, ((7, 11), (11, 7)))


def p_steak(done):
    def draw(cv):
        cv.paint(poly((1, 4), (4, 1), (11, 1), (15, 3), (14, 5), (9, 6), (3, 6)), "h_fat" if not done else "h_brown", rim=1)
        cv.paint(poly((3, 4), (5, 2), (11, 2), (13, 3), (12, 4), (8, 5), (4, 5)), "h_seared" if done else "h_steak", outline=False, rim=1)
        if done:
            for x in (5, 8, 11):
                dots(cv, "h_seared", 3, (x, 3), (x - 1, 4))
        else:
            dots(cv, "h_fat", 1, (6, 3), (9, 4), (11, 3))
    return draw


def p_bacon(done):
    def draw(cv):
        a, b, f = ("h_crisp", 1, "h_brown") if done else ("h_steak", 1, "h_fat")
        for n, y in enumerate((1, 4)):
            for x in range(1 + n + (1 if done else 0), 14 + n - (1 if done else 0)):
                w = y + ((0, 1, 1, 0, -1, 0)[x % 6] if done else (0, 0, 1, 1)[(x // 2) % 4])
                cv.px[w, x], cv.px[w + 1, x], cv.px[w + 2, x] = col(f, 0), col(a, b), col(a if x % 3 else f, 2 if x % 3 else 1)
        ring = grow(cv.px[..., 3] > 0) & (cv.px[..., 3] == 0)
        cv.px[ring] = col(a, 3)
    return draw


def p_sausage(done, turned=0):
    def draw(cv):
        mat = "h_brown" if done else "h_pink"
        rf.form(cv, [[(5, 2, 1.7), (12, 2, 1.7)]], mat)
        rf.form(cv, [[(3, 5, 1.7), (10, 5, 1.7)]], mat)
        if done:
            for x, y in ((5, 2), (8, 2), (11, 2), (3, 5), (6, 5), (9, 5)) if turned else ((6, 2), (9, 2), (4, 5), (7, 5)):
                dots(cv, mat, 3, (x, y), (x + 1, y - 1))
    return draw


def p_patty(done):
    def draw(cv):
        mat = "h_seared" if done else "h_mince"
        cv.paint(ell(2, 1, 14, 6) | rect(3, 3, 13, 5), mat)
        for x, y in ((5, 2), (8, 3), (11, 2), (7, 5), (10, 5)):
            dots(cv, mat, 0 if y < 4 else 3, (x, y))
        if done:
            dots(cv, "h_crisp", 0, (6, 3), (9, 2), (12, 3))
    return draw


def p_drum(done):
    def draw(cv):
        mat = "h_gold" if done else "h_fowl"
        for x, y in ((3, 2), (6, 5)):
            rf.form(cv, [[(x + 4, y, .7), (x + 8, y, .8)], [(x + 8.5, y - .8, .9)], [(x + 8.5, y + .8, .9)]], "s_bone")
            rf.form(cv, [[(x, y, 2.3), (x + 3.5, y, 1.3)]], mat)
            if done:
                dots(cv, "h_seared", 1, (x, y + 1), (x + 2, y))
    return draw


def plate(cv):
    cv.paint(ell(0, 9, 16, 15), "h_plate", rim=1)
    cv.paint(ell(3, 10, 13, 13), "h_plate", outline=False, shade=False)


def d_steak(cv):
    plate(cv)
    cv.paint(poly((1, 9), (4, 6), (12, 6), (15, 9), (12, 12), (4, 12)), "h_fat", rim=1)
    cv.paint(poly((3, 9), (5, 7), (12, 7), (14, 9), (11, 11), (5, 11)), "h_seared", outline=False, rim=1)
    for x in (6, 9, 12):
        dots(cv, "h_seared", 3, (x, 8), (x - 1, 9), (x - 2, 10))
    cv.paint(rect(7, 6, 9, 7), "h_yolk", rim=1)                                 # butter
    dots(cv, "s_leaf", 1, (2, 13), (3, 13), (3, 14), (13, 13), (14, 13))


def d_bacon(cv):
    plate(cv)
    cv.paint(ell(1, 8, 9, 13), "h_white", rim=1)
    cv.paint(ell(3, 8, 6, 11), "h_yolk", rim=1)
    for n, y in enumerate((5, 8)):
        for x in range(7 + n, 15 + n):
            w = y + (0, 1, 1, 0, -1, 0)[x % 6]
            cv.px[w, x], cv.px[w + 1, x], cv.px[w + 2, x] = col("h_brown", 0), col("h_crisp", 1), col("h_crisp", 2)
            for q in (w - 1, w + 3):
                if tuple(cv.px[q, x, :3]) not in (rgb(MAT["h_crisp"][1]), rgb(MAT["h_brown"][0])):
                    cv.px[q, x] = col("h_crisp", 3)


def d_sausage(cv):
    plate(cv)
    cv.paint(ell(1, 5, 9, 13), "s_spud")
    dots(cv, "h_white", 0, (4, 6), (5, 6), (3, 8))
    rf.form(cv, [[(8, 7, 1.8), (13, 5, 1.8)]], "h_brown")
    rf.form(cv, [[(8, 12, 1.8), (13, 10, 1.8)]], "h_brown")
    for x, y in ((9, 6), (12, 5), (9, 11), (12, 10)):
        dots(cv, "h_brown", 3, (x, y), (x + 1, y + 1))


def d_burger(cv):
    cv.paint(poly((2, 12), (14, 12), (13, 15), (3, 15)), "h_bun", rim=1)
    cv.paint(rect(1, 10, 15, 12), "h_seared", rim=1)
    cv.paint(poly((1, 9), (15, 9), (12, 11), (10, 10), (7, 12), (5, 10)), "h_yolk", outline=False, shade=False)
    for x in range(1, 16):
        dots(cv, "s_leaf", x % 3 == 0 and 0 or 1, (x, 8))
        dots(cv, "s_leaf", 2, (x, 9)) if x % 4 < 2 else None
    dots(cv, "s_tom", 1, *[(x, 7) for x in range(3, 14)])
    cv.paint(ell(1, 0, 15, 11) & rect(0, 0, 16, 6), "h_bun")
    dots(cv, "h_white", 0, (5, 2), (8, 1), (11, 3), (7, 4), (10, 5), (4, 4))


def d_drum(cv):
    plate(cv)
    drumstick(cv, 6, 3, "h_gold", .85)
    drumstick(cv, 1, 4, "h_gold", .95)
    dots(cv, "h_seared", 1, (3, 8), (5, 9), (4, 6), (9, 6))
    dots(cv, "s_leaf", 1, (12, 13), (13, 13), (3, 13))


def on_stick(kind, done, turned=0):
    def draw(cv):
        sal.flat_stick(cv)
        if kind == "sausage":
            mat = "h_brown" if done else "h_pink"
            rf.form(cv, [[(4, 5, 2.4), (15, 5, 2.4)]], mat)
            if done:
                for x in (6, 9, 12):
                    dots(cv, mat, 3, *(((x + 1, 6), (x + 2, 5)) if turned else ((x, 5), (x + 1, 4))))
        else:
            for x in (2, 8, 14):
                cv.paint(rect(x, 3, x + 3, 7), "h_seared" if done else "h_steak", rim=1)
                dots(cv, "h_seared" if done else "h_fat", 3 if done else 1, *(((x + 1, 4), (x + 2, 6)) if turned else ((x + 1, 5), (x + 2, 4))))
            for x in (6, 12):
                cv.paint(ell(x, 3, x + 1, 7), "s_oni", rim=1)
    return draw


MEATS = [
    ("steak", r_steak, p_steak, d_steak), ("bacon", r_bacon, p_bacon, d_bacon), ("sausages", r_sausage, p_sausage, d_sausage),
    ("burger", r_mince, p_patty, d_burger), ("drumsticks", r_drum, p_drum, d_drum),
]


# ---- loose food: a heap of single bits, so that it can leave the pan as bits -------------------------------------------------------------
def b_fry(done, n):
    def draw(cv, x, y, turn):
        mat = "h_fry" if done else "s_spud"
        dx, dy = ((3, 0), (2, 2), (0, 3), (2, -2))[turn % 4]
        cv.paint(line((x - dx // 2, y - dy // 2), (x - dx // 2 + dx, y - dy // 2 + dy), 0) | line((x - dx // 2, y - dy // 2 + 1), (x - dx // 2 + dx, y - dy // 2 + dy + 1), 0), mat, shade=False)
        dots(cv, mat, 0, (x - dx // 2, y - dy // 2))
        if done and n % 2:
            dots(cv, mat, 2, (x - dx // 2 + dx, y - dy // 2 + dy))
    return draw


def b_dot(mats, big=False):
    def make(done, n):
        def draw(cv, x, y, turn):
            mat = mats(done, n)
            if big:
                cv.paint(ell(x - 1, y - 1, x + 1, y + 1), mat, shade=False)
                dots(cv, mat, 0, (x - 1, y - 1), (x, y - 1))
                if done and n % 2:
                    dots(cv, "h_seared", 1, (x + 1, y + 1))
            else:
                cv.paint(rect(x, y, x + 1, y), mat, shade=False)
                dots(cv, mat, 0, (x, y))
        return draw
    return make


def b_acorn(done, n):
    def draw(cv, x, y, turn):
        cv.paint(ell(x - 1, y - 1, x + 2, y + 1), "h_nut" if done else "h_acorn", shade=False)
        dots(cv, "h_nut" if done else "h_acorn", 0, (x, y - 1))
        side = x - 1 if turn % 2 else x + 2
        dots(cv, "h_cap", 1, (side, y - 1), (side, y), (side, y + 1))
        if done and n % 2:
            dots(cv, "h_seared", 2, (x, y + 1))
    return draw


def b_cube(done, n):
    def draw(cv, x, y, turn):
        mat = ("s_spud", "h_white", "s_oni", "h_yolk")[n % 4] if not done else ("h_gold", "h_white", "s_oni", "h_yolk")[n % 4]
        cv.paint(rect(x - 1, y - 1, x + 1, y + 1), mat, shade=False)
        dots(cv, mat, 0, (x - 1, y - 1), (x, y - 1))
        dots(cv, mat, 2, (x + 1, y + 1))
    return draw


LOOSE = [
    ("fries", b_fry, 13), ("fried rice", b_dot(lambda d, n: (("h_grain", "h_grain", "s_car", "h_grain", "h_yolk", "h_grain", "s_leaf") if d else ("h_white", "h_white", "s_car", "h_white", "h_white", "h_white", "s_leaf"))[n % 7]), 30),
    ("buttered corn", b_dot(lambda d, n: "h_fry" if d else "h_kernel", big=True), 14), ("roasted acorns", b_acorn, 10), ("fry-up", b_cube, 12),
]
HEAP = [(x, y) for y, xs in ((6, (3, 6, 9, 12)), (4, (2, 5, 8, 11, 13)), (2, (4, 7, 10)), (1, (6, 8))) for x in xs]


def heap(kind, count, done):
    def draw(cv):
        rng = np.random.default_rng(3)
        small = count > 20
        spots = [(x, y) for y in (6, 5, 4, 3, 2) for x in range(2 + abs(4 - y) // 2, 14 - (6 - y), 2)][:count] if small else HEAP[:count]
        for n, (x, y) in sorted(enumerate(spots), key=lambda s: s[1][1]):
            kind(done, n)(cv, x + int(rng.integers(0, 2)), y, int(rng.integers(0, 4)))
        on = cv.px[..., 3] > 0
        inner = on & ~grow(~on)
        for tones in MAT.values():                                          # inside the heap the dark lines are only shade
            cv.px[inner & (cv.px[..., :3] == rgb(tones[3])).all(-1), :3] = rgb(tones[2])
    return draw


def tossed(kind, count, t, foot=40, done=True):
    """The bits in the air: t 0 = leaving the pan, .5 = at the top, 1 = raining back in. The pan's food line is at (8, foot)."""
    def draw(cv):
        rng = np.random.default_rng(8)
        for n in range(count):
            lag, high, wide = rng.uniform(0, .16), rng.uniform(17, 31), rng.uniform(-7, 7)
            f = min(1, max(0, (t - lag) / (1 - .16)))
            x = 8 + wide * (.55 + .45 * math.sin(f * math.pi))
            y = foot - 3 - high * math.sin(f * math.pi)
            kind(done, n)(cv, int(round(x)) + 6, int(round(y)), int(n + f * 8))
    return draw


# ---- the sheets ---------------------------------------------------------------------------------------------------------------------
FEET = json.load(open(os.path.join(SPRITES, "animations.json"), encoding="utf-8"))["feet_row"]      # the row she stands or sits on
BACK, INK, FAINT = (59, 67, 84, 255), (255, 240, 210), (178, 188, 206)


def pic(name):
    return Image.open(os.path.join(SPRITES, name + ".png")).convert("RGBA")


def shot(draw, w, h, *args):
    cv = Canvas()
    draw(cv, *args)
    return Image.fromarray(np.ascontiguousarray(cv.px[:h, :w]), "RGBA")


class Sheet:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), BACK)
        self.d = ImageDraw.Draw(self.im)
        self.big, self.small = ImageFont.truetype("arialbd.ttf", 19), ImageFont.truetype("arial.ttf", 14)

    def put(self, image, x, y, k):
        self.im.alpha_composite(image.resize((image.width * k, image.height * k), 0), (x, y))

    def head(self, y, text):
        self.d.text((20, y), text, font=self.big, fill=INK)

    def note(self, x, y, text):
        self.d.text((x, y), text, font=self.small, fill=FAINT)

    def save(self, path):
        self.im.convert("RGB").save(path)


def layer(w, h, ground):
    im = Image.new("RGBA", (w, h))
    ImageDraw.Draw(im).rectangle((0, ground + 1, w, h), fill=(44, 51, 66, 255))
    return im


def onto(im, image, x, foot, mirror=False):
    """image's lowest drawn row on foot, its middle at x."""
    image = image.crop(image.getbbox())
    if mirror:
        image = image.transpose(Image.FLIP_LEFT_RIGHT)
    im.alpha_composite(image, (max(0, int(x - image.width / 2)), max(0, foot - image.height + 1)))
    return image


def hidden(im, x, foot, sink, which):
    """Her behind the bush: her crouched body sunk behind it, nothing of her below the ground."""
    her = pic("walk_side_00")
    her = her.crop(her.getbbox())
    her = her.crop((0, 0, her.width, her.height - max(sink, 3)))
    im.alpha_composite(her, (int(x - her.width / 2) + 4, foot - her.height - 2))
    onto(im, shot(lambda cv: which(cv, 31, 45), 64, 48), x, foot)


def scene_sheet(path):
    s = Sheet(1500, 1500)
    s.head(14, "The crate trap")
    k = 4
    for i, (draw, text) in enumerate(((lambda cv: trap(cv, 46, 60), "set: a stick, a string, a carrot"), (lambda cv: trap(cv, 50, 60, True), "sprung"),
                                      (lambda cv: crate(cv, 50, 56, -5, True), "it shakes and hops, and looks out"))):
        s.put(shot(draw, 64, 66).crop((0, 14, 64, 66)), 20 + i * 290, 40, k)
        s.note(20 + i * 290, 252, text)
    s.put(shot(lambda cv: sign(cv, 1, 40), 22, 42), 900, 82, 4)
    s.note(900, 252, "her sign beside it")
    s.head(290, "Her bush: pick one")
    for i, (which, text) in enumerate(((bush_round, "B1 round and leafy"), (bush_berry, "B2 with berries"), (bush_card, "B3 cardboard, painted by herself"))):
        im = Image.new("RGBA", (70, 100))
        hidden(im, 35, 96, 0, which)
        low = Image.new("RGBA", (70, 100))
        hidden(low, 35, 96, 46, which)
        s.put(im.crop((0, 0, 70, 100)), 10 + i * 490, 310, 3)
        s.put(low.crop((0, 0, 70, 100)), 220 + i * 490, 310, 3)
        s.note(30 + i * 490, 616, text + ": standing, and ducked down")
    s.head(650, "What comes for the bait (two steps each; you never see more of it than this)")
    x = 20
    for name, w, h, draw in SHADOWS:
        for f in (0, 1):
            s.put(shot(draw, w + 2, h, f), x + f * (w + 4) * 3, 680 + (44 - h) * 3, 3)
        s.note(x, 822, name)
        x += (w * 2 + 14) * 3 + (30 if w < 40 else 0)
    s.head(862, "How it goes")
    P = 2
    w, h, g = 240, 135, 128
    steps = []
    walk, lean, sit, show = pic("walk_side_00"), pic("swingbody_side_06"), pic("sitA_00"), pic("present_00")
    t_set, t_shut = shot(lambda cv: trap(cv, 46, 60), 64, 64), shot(lambda cv: crate(cv, 46, 60), 64, 64)
    im = layer(w, h, g); onto(im, t_set, 80, g); onto(im, shot(lambda cv: sign(cv, 2, 40), 30, 44), 30, g); onto(im, walk, 165, g, True); steps.append((im, "1. she sets it and hurries off"))
    im = layer(w, h, g); onto(im, t_set, 80, g); hidden(im, 195, g, 40, bush_round); steps.append((im, "2. a bush pops up; she ducks behind it"))
    im = layer(w, h, g); onto(im, shot(SHADOWS[1][3], 46, 30, 0), 34, g); onto(im, t_set, 92, g); hidden(im, 200, g, 46, bush_round); steps.append((im, "3. something comes for the bait"))
    im = layer(w, h, g)
    c = shot(lambda cv: crate(cv, 50, 56, -6, True), 64, 66); onto(im, c, 80, g - 2); onto(im, walk, 165, g); steps.append((im, "4. it is caught, and the crate hops about"))
    im = layer(w, h, g); onto(im, t_shut, 110, g)
    her, box = sit.crop(sit.getbbox()), sit.getbbox()
    im.alpha_composite(her, (110 - her.width // 2, g - CH - 3 - (FEET - box[1])))
    steps.append((im, "5. she sits on it until it gives up"))
    im = layer(w, h, g); onto(im, shot(lambda cv: crate(cv, 36, 60, 60), 64, 66), 62, g); onto(im, show, 150, g)
    top = show.getbbox()[1]; bacon = shot(r_steak, 17, 16).crop(shot(r_steak, 17, 16).getbbox())
    body = show.crop(show.getbbox()); im.alpha_composite(bacon, (150 - bacon.width // 2, max(0, g - body.height - 14)))
    steps.append((im, "6. nobody inside, only dinner"))
    for i, (im, text) in enumerate(steps):
        x, y = 20 + (i % 3) * 492, 892 + (i // 3) * 300
        s.put(im, x, y, P)
        s.note(x + 4, y + 274, text)
    s.save(path)


def panned(food, tall=8):
    """A picture with its bottom row on the food line, in the pan (its bowl is 15 wide and starts at column 0)."""
    im = Image.new("RGBA", (30, 18))
    im.alpha_composite(pic("cook_pan_00"), (1, 9))
    im.alpha_composite(food, (1, 11 - tall))
    return im


TILTS = (0, 6, 14, 27, 38, 48)
PAN_NAMES = {"fries": "chips", "fried rice": "rice", "buttered corn": "corn", "roasted acorns": "acorns", "fry-up": "fryup"}
TOSS = 8                                                                    # pictures of the bits in the air: 30 x 42, their pan line at (15, 40)
DISH = {"steak": "steak_dinner", "bacon": "bacon_and_eggs", "sausages": "sausage_and_mash", "burger": "burger", "drumsticks": "fried_drumsticks"}
RAW = {"steak": "steak", "bacon": "bacon", "sausages": "sausage", "burger": "mince", "drumsticks": "drumstick"}
PAN_OF = {"steak": "steak", "bacon": "bacon", "sausages": "sausage", "burger": "patty", "drumsticks": "drums"}
NAMES = ("small", "medium", "large", "sly")


def export(out):
    def save(name, image, trim=False):
        (image.crop(image.getbbox()) if trim else image).save(os.path.join(out, name + ".png"))
    # the crate's pictures are 64 x 64, its lower right corner (the hinge, toward the bush) at (41, 60)
    for i, deg in enumerate(TILTS):
        save(f"hunt_crate_{i:02d}", shot(lambda cv: crate(cv, 41, 60, deg), 64, 64))
    for i, deg in enumerate((0, 6)):
        save(f"hunt_eyes_{i:02d}", shot(lambda cv: crate(cv, 41, 60, deg, True), 64, 64))
    save("hunt_set_00", shot(lambda cv: trap(cv, 41, 60, bait=""), 64, 64))
    save("hunt_sign_00", shot(lambda cv: sign(cv, 1, 40), 22, 42), True)
    save("hunt_bush_00", shot(lambda cv: bush(cv, 31, 45, ROUND_BUSH), 64, 48))
    save("hunt_bush_01", shot(lambda cv: bush(cv, 31, 45, [(x + (1 if y < -10 else 0), y, r) for x, y, r in ROUND_BUSH]), 64, 48))
    for name, (_, w, h, draw) in zip(NAMES, SHADOWS):
        for f in (0, 1):
            save(f"hunt_shadow_{name}_{f:02d}", shot(draw, w + 2, h, f))
    save("find_hunting_trap_00", small_trap(), True)
    for name, raw, pan, dish in MEATS:
        save(f"ingredient_{RAW[name]}_00", shot(raw, 17, 17))
        save(f"food_{DISH[name]}_00", shot(dish, 17, 17))
        for d in (0, 1):
            save(f"cook_{PAN_OF[name]}_{d:02d}", shot(pan(bool(d)), 17, 8), True)
    save("cook_sausage_02", shot(p_sausage(True, 1), 17, 8), True)
    for name, kind in (("campfire_sausage", "sausage"), ("steak_skewer", "bites")):
        for i in range(4):
            save(f"roast_{name}_{i:02d}", shot(on_stick(kind, i > 1, i % 2), 30, 11))
        save(f"food_{name}_00", shot(standing(kind), 17, 17))
    for name, kind, count in LOOSE:
        pan = PAN_NAMES[name]
        for d in (0, 1):
            save(f"cook_{pan}_{d:02d}", shot(heap(kind, count, bool(d)), 17, 8), True)
        for i in range(TOSS):
            save(f"toss_{pan}_{i:02d}", shot(tossed(kind, count, (i + .5) / TOSS), 30, 42))
            save(f"toss_{pan}_raw_{i:02d}", shot(tossed(kind, count, (i + .5) / TOSS, done=False), 30, 42))


def small_trap():
    """The trap as a thing of its own, for her collection: the same crate, small, tipped up on its stick."""
    def draw(cv):
        a = math.radians(24)

        def board(u0, v0, u1, v1):
            return poly(*((21 - u * math.cos(a) + v * math.sin(a), 21 - u * math.sin(a) - v * math.cos(a)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))))
        cv.paint(line((4, 14), (4, 21), 0), "s_wood", shade=False)
        cv.paint(board(0, 0, 18, 11), "h_plank", shade=False)
        flat(cv, board(1, 5, 17, 5.6), "h_plank", 3)
        flat(cv, board(1, 9.6, 17, 10.4), "h_plank", 0)
        for u in (0, 15):
            cv.paint(board(u, 0, u + 3, 11), "h_batten", rim=1)
        cv.px[line((5, 21), (13, 21))] = col("h_string", 1)
        dots(cv, "h_string", 0, (5, 20), (5, 19))
    return shot(draw, 30, 24)


def standing(kind):
    """On its stick, leaning, as she keeps it."""
    def draw(cv):
        cv.paint(line((3, 14), (13, 3), 0), "s_wood", shade=False)
        if kind == "sausage":
            rf.form(cv, [[(7, 10, 2.5), (13, 3.5, 2.5)]], "h_brown")
            for x, y in ((8, 8), (10, 6), (12, 4)):
                dots(cv, "h_brown", 3, (x, y), (x + 1, y + 1))
        else:
            for i, mat in enumerate(("h_seared", "s_oni", "h_seared", "s_oni", "h_seared")):
                x, y = 6 + i * 2, 11 - i * 2.2
                cv.paint(poly((x - 2, y - 1), (x + 1, y - 2), (x + 2, y + 1), (x - 1, y + 2)), mat, rim=1)
    return draw


def food_sheet(path):
    s = Sheet(1500, 1330)
    s.head(14, "Meat: what she keeps, raw in the pan, done, and the dish")
    k = 5
    for i, (name, raw, pan, dish) in enumerate(MEATS):
        x, y = 20 + (i % 3) * 495, 44 + (i // 3) * 215
        s.put(shot(raw, 17, 16), x, y + 5, k)
        s.put(panned(shot(pan(False), 17, 8)), x + 88, y, k)
        s.put(panned(shot(pan(True), 17, 8)), x + 236, y, k)
        s.put(shot(dish, 18, 17), x + 385, y + 5, k)
        s.note(x, y + 100, name)
        for n, im in enumerate((shot(raw, 17, 16), panned(shot(pan(False), 17, 8)), panned(shot(pan(True), 17, 8)), shot(dish, 18, 17))):
            s.put(im, x + (0, 88, 236, 385)[n], y + 125, 2)
    x, y = 20 + 2 * 495, 44 + 215
    for n, kind in enumerate(("sausage", "bites")):
        for d in (0, 1):
            s.put(shot(on_stick(kind, bool(d)), 30, 11), x + d * 200, y + n * 62, k)
    s.note(x, y + 125, "on her campfire sticks: sausage; steak and onion")
    s.head(490, "Loose food: raw, done, and tossed (the bits leave the pan and rain back in)")
    for i, (name, kind, count) in enumerate(LOOSE):
        y = 520 + i * 158
        s.note(20, y + 60, name)
        s.put(panned(shot(heap(kind, count, False), 17, 8)), 330, y + 20, 4)
        s.put(panned(shot(heap(kind, count, True), 17, 8)), 470, y + 20, 4)
        for j, t in enumerate((.12, .3, .5, .72, .92)):
            im = Image.new("RGBA", (32, 50))
            im.alpha_composite(pic("cook_pan_00"), (6, 41))
            im.alpha_composite(shot(tossed(kind, count, t), 32, 44), (0, 0))
            s.put(im, 640 + j * 165, y, 3)
    s.note(330, 1308, "raw")
    s.note(470, 1308, "done")
    s.save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    if "--sheet" not in sys.argv:
        export(sys.argv[1])
        sys.exit()
    scene_sheet(os.path.join(sys.argv[1], "trap_sheet.png"))
    food_sheet(os.path.join(sys.argv[1], "meat_sheet.png"))
