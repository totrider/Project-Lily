"""Review sheet for the themed sets the user asked for (mercenary, village adventurer, tomb explorer), static front view only
(painted like the lily_wardrobe2 sets). Nothing here is in the game yet. What each stands for: Docs/References - Outfits.md.
Usage: python -I lily_themed.py <out_dir>  -> sheet_h_themed.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np

import lily_base2 as lb
import lily_capes                                   # noqa: F401  (registers the cloth colours c_*)
import lily_outfits as lo
import lily_skillwear as sk
import lily_wardrobe2 as w2
from lily_pixels import MAT, ell, grow, line, mirror, poly, rect

W, H = lb.W, lb.H
col, put, box = lo.col, lo.put, lo.box
S, arm_mask, boots = w2.S, w2.arm_mask, w2.boots
LEFT, RIGHT = (lambda m: m), mirror                  # as the viewer sees her
BOTH = (LEFT, RIGHT)

MAT.update({
    "th_blue": ("5b6a9e", "3a4674", "272f54", "0e1228"),
    "th_black": ("4b4c5c", "2c2c38", "1c1c26", "08080e"),
    "th_iron": ("b4bccb", "7a8496", "505a6e", "1e2433"),
    "th_hair": ("5b5b78", "28283a", "181824", "06060c"),
    "th_green": ("58cf8c", "1f9c60", "0f7048", "053322"),
    "th_orange": ("ffb35a", "ee8522", "b6580f", "572405"),
    "th_pink": ("fb6cc8", "d3259b", "961572", "44073a"),
    "th_red": ("ee6258", "c62c30", "8c1a22", "3c070d"),
    "th_stock": ("b03a5c", "7e1c40", "56102c", "240412"),
    "th_aqua": ("8edccb", "54aa9a", "36796d", "143c38"),
    "th_brown": ("a67646", "7b512b", "56361a", "26150a"),
    "th_auburn": ("a4623c", "70402a", "4c2818", "200e07"),
    "th_grey": ("b8b6ac", "8b8a82", "63625c", "2a2a28"),
    "th_slate": ("6f94c0", "41668f", "2b4768", "0f1d30"),
    "th_cargo": ("8a7c62", "625741", "443c2c", "1c1810"),
    "th_jade": ("8af0b0", "37b478", "1d7c52", "083a24"),
})


# ------------------------------------------------------------------------------- shared
def trousers(cv, mat, hem=114, baggy=0.0):
    """Trousers on both legs; baggy = pixels of extra cloth, gathered in at the hem."""
    sk.legwear(cv, mat, 85, hem)
    b = baggy
    for side in BOTH:
        cv.paint(side(poly((26, 85), (35.5, 85), (35.2, 98), (34 + b * .4, 104), (33.5 + b * .5, hem - 4), (31.5, hem), (24, hem),
                           (22 - b, hem - 4), (21 - b, 104), (20 - b * .3, 95), (22.5, 89))), mat)
    sk.two_legs(cv, mat, 97, hem)
    for side in BOTH:                                  # folds
        cv.px[side(line([(24, 98), (22.5, 106)])) & lo.is_mat(cv.px, mat)] = col(mat, 2)
        if b:
            cv.px[side(line([(24, hem - 5), (28, hem - 3), (32, hem - 6)]))] = col(mat, 3)
            cv.px[side(line([(25, hem - 6), (28, hem - 4)]))] = col(mat, 0)


def laced_boots(cv, mat, top, cuff=None):
    sk.legwear(cv, mat, top, 117)                       # the whole shin, wider than the plain boot up there
    boots(cv, mat, top=top, cuff=cuff)
    for side in BOTH:
        for y in range(top + 3, 118, 2):
            cv.px[side(box(26, y, 29, y))] = col(mat, 0 if y % 4 else 3)


def wrapped(cv, side, top, bottom):
    m = arm_mask(side, top, bottom)
    cv.paint(m, "c_cream", rim=1)
    yy, xx = np.mgrid[0:H, 0:W]
    cv.px[m & ((yy * 2 + xx) % 6 == 0)] = col("c_cream", 2)


def half_gloves(cv, mat, top=83):
    """Fingerless: wrist and palm, her claws bare."""
    for side in "LR":
        cv.paint((arm_mask(side, top, H) | sk.hands(side)) & box(0, 0, W, 90), mat, rim=1)


# ------------------------------------------------------------------------------- the mercenary
def merc_top(mat):
    def top(cv, body):
        m = poly((30.5, 57), (40.5, 57), (45, 60), (46.5, 66), (44.5, 73), (43.5, 79), (44.5, 86), (26.5, 86), (27.5, 79),
                 (26.5, 73), (24.5, 66), (26, 60))
        cv.paint(m, mat)
        for x in range(28, 45, 3):                          # ribbed knit
            cv.px[line([(x, 62), (x, 78)]) & m] = col(mat, 2)
        cv.paint(rect(30.5, 55, 40.5, 59.5), mat, rim=1)   # the high collar
        for x in (32, 34, 37, 39):
            cv.px[box(x, 56, x, 59)] = col(mat, 2)
        for side in BOTH:                                  # harness
            cv.paint(side(poly((28, 59), (30, 59), (31, 78), (29, 78))), "th_brown", rim=1)
            put(cv, [(x, y) for y, x in zip(*np.nonzero(side(box(29, 69, 30, 70))))], "c_steel", 0)
    return top


def merc_bottom(mat, guard):
    def bottom(cv, body):
        trousers(cv, mat, 114, baggy=2.2)
        cv.paint(poly((26.5, 76), (33, 76), (35.5, 74.5), (38, 76), (44.5, 76), (45.5, 85), (25.5, 85)), guard, rim=1)  # waist guard
        plate = ell(31, 75.5, 40, 84.5)
        cv.paint(plate, guard, rim=1)
        for a, b in (((33, 77), (33, 82)), ((35.5, 77), (35.5, 83)), ((38, 77), (38, 82))):                          # three claw marks
            cv.px[line([a, b])] = col("c_steel", 1)
        for x in (28, 43):
            put(cv, [(x, 78), (x, 82)], "c_steel", 0)
        for y, x in ((85.5, 33.5), (89, 39)):                # two belts, the lower one slung
            tilt = 0 if y < 87 else 1.2
            cv.paint(poly((24.5, y - tilt), (46.5, y + tilt), (46.8, y + tilt + 2), (24.2, y - tilt + 2)), "th_brown", rim=1)
            cv.paint(rect(x, y - .5, x + 3, y + 2), "c_steel", rim=1)
            put(cv, [(int(x) + 2, int(y) + 1)], "th_brown", 3)
    return sk.behind_hands(bottom)


def pauldron(cv, side, mat, bolts=True):
    for dy, x0 in ((7, 17.5), (3.5, 16)):                      # two lames below the cap
        cv.paint(side(poly((x0, 63 + dy), (27, 60 + dy), (27.5, 64 + dy), (x0 + 1, 68 + dy))), mat, rim=1)
    cap = side(poly((14, 67), (14.5, 61), (18, 56.5), (23, 54.5), (28.5, 56), (30.5, 60), (29, 64), (22, 65.5)))
    cv.paint(cap, mat)
    cv.px[side(line([(16, 64.5), (22, 63), (28.5, 61.5)])) & cap] = col(mat, 3)
    if bolts:
        for x, y in ((17, 59), (21.5, 56.5), (26, 57)):
            cv.paint(side(ell(x - 1.5, y - 1.5, x + 1.5, y + 1.5)), "c_steel", rim=1)


def merc_hero_extra(cv, body):
    pauldron(cv, RIGHT, "th_iron")
    sk.gloves(cv, "th_brown", top=81)
    m = arm_mask("R", 74, 84)                                 # the banded bracer on the armoured side
    cv.paint(m, "th_brown", rim=1)
    for y in (75, 81):
        cv.px[arm_mask("R", y, y + 1)] = col("c_steel", 1)
        cv.px[arm_mask("R", y, y)] = col("c_steel", 0)
    boots(cv, "th_brown", top=113, cuff="c_patch", straps="c_steel")


def merc_first_extra(cv, body):
    for side in BOTH:
        pauldron(cv, side, "th_iron", bolts=False)
        put(cv, [(x, y) for y, x in zip(*np.nonzero(side(box(18, 60, 18, 60) | box(24, 58, 24, 58))))], "c_steel", 0)
    sk.gloves(cv, "th_brown", top=81)
    boots(cv, "th_black", top=113, cuff="th_brown", straps="c_steel")


def swept_black(cv, head):
    """Black hair combed straight back, its ends standing out in spikes behind; one lock falls over her brow."""
    edge = [(25.5, 44), (24, 50), (21, 45), (17, 51), (18, 43), (11, 45), (17, 37.5), (8, 35), (18, 32), (13, 24), (24, 27.5), (26, 19),
            (32, 25), (39, 17), (40.5, 25), (50, 20), (47, 28), (60, 28), (51, 33.5), (61, 40), (51, 39.5), (55, 48), (48.5, 43),
            (47, 50), (45.5, 42), (45, 37.5), (42, 35), (38, 34), (36.5, 37), (33, 43), (33.5, 36.5), (30, 35), (26.5, 38)]
    m = poly(*edge)
    cv.paint(m, "th_hair", shade=False)
    inner = m & ~grow(~m)
    for root, ctrl, tip in (((29, 34), (20, 34), (9, 35)), ((30, 32), (22, 30), (14, 25)), ((33, 30), (28, 26), (26, 20)),
                            ((36, 30), (37, 24), (39, 18)), ((39, 30), (44, 26), (49, 21)), ((41, 32), (50, 30), (59, 28)),
                            ((43, 34), (52, 35), (60, 40)), ((45, 36), (50, 40), (54, 47)), ((27, 36), (19, 39), (12, 45)),
                            ((26, 38), (21, 43), (17, 50)), ((36, 33), (35, 36), (33, 42))):
        u = np.linspace(0, 1, 20)[:, None]
        q = np.array(root) * (1 - u) ** 2 + np.array(ctrl) * 2 * u * (1 - u) + np.array(tip) * u ** 2
        cv.px[line([(x + 1, y + 1) for x, y in q]) & inner] = col("th_hair", 2)
        cv.px[line([tuple(v) for v in q[3:15]]) & inner] = col("th_hair", 0)


# ------------------------------------------------------------------------------- the village adventurer
def feena_back(cv):
    """A great mass of green hair to her hips, each side gathered near its end."""
    for side in BOTH:
        m = side(poly((36, 33), (26, 34), (19, 42), (14, 53), (10, 64), (9, 76), (12, 84), (18, 86), (24, 80), (28, 66), (36, 60)))
        cv.paint(m, "th_green")
        for pts in (((24, 40), (17, 56), (14, 78)), ((27, 42), (21, 60), (19, 82))):
            cv.px[side(line(list(pts))) & m] = col("th_green", 2)
        cv.px[side(line([(21, 44), (14, 60), (12, 76)])) & m] = col("th_green", 0)
        cv.paint(side(poly((11, 87), (17, 88), (19, 95), (16.5, 101), (14, 96), (11, 103), (9, 97), (6.5, 99), (8.5, 91))), "th_green",
                 rim=1)
        cv.paint(side(ell(10, 82.5, 18, 89)), "brass", rim=1)


def feena_top(cv, body):
    for side in BOTH:                                         # a gathered band, knotted through a ring
        cv.paint(side(poly((25, 65), (30, 63.5), (35.5, 66), (35.5, 70), (31, 73), (26, 72), (24.5, 69))), "th_orange")
        cv.px[side(line([(34, 68), (28, 66)]))] = col("th_orange", 2)
        cv.px[side(line([(34, 69), (29, 71)]))] = col("th_orange", 2)
    cv.paint(ell(33.5, 65.5, 37.5, 70.5), "th_brown", rim=1)
    put(cv, [(35, 68), (36, 68)], "th_orange", 3)
    cv.px[line([(31, 57), (35.5, 61), (40, 57)])] = col("th_brown", 3)              # the spirit stone on its cord
    cv.paint(poly((35.5, 59.5), (38, 62), (35.5, 65), (33, 62)), "gem", rim=1)


def feena_bottom(cv, body):
    sk.legwear(cv, "th_stock", 104, 119)
    skirt = poly((25, 86), (46, 87), (50, 93), (50.5, 96), (43, 100), (36, 102.5), (28, 101), (18.5, 106), (19.5, 96), (22, 90))
    cv.paint(skirt, "th_pink")
    for a, b in (((29, 91), (24, 103)), ((38, 91), (36, 103)), ((44, 90), (47, 98))):
        cv.px[line([a, b]) & skirt] = col("th_pink", 2)
    band = poly((25, 82), (46, 83.5), (47.5, 88.5), (24, 87))
    cv.paint(band, "th_brown", rim=1)                          # a woven belt with a row of points
    for x in range(26, 45, 4):
        y = int(round(84 + (x - 26) * .07))
        put(cv, [(x + 1, y), (x, y + 1), (x + 1, y + 1), (x + 2, y + 1)], "butter", 1)
        put(cv, [(x + 1, y + 1)], "th_red", 1)
    bag = poly((42, 87), (49, 87), (51, 92), (49.5, 98), (43, 98), (41, 92))
    cv.paint(bag, "c_khaki", rim=1)
    cv.px[line([(41.5, 91), (50.5, 91)])] = col("c_khaki", 3)
    put(cv, [(45, 92), (46, 92)], "brass", 0)
    cv.px[box(41, 109, 44, 109) | box(42, 110, 45, 110)] = col("red", 0)                  # a hole in one stocking
    cv.px[box(41, 110, 41, 110) | box(42, 111, 44, 111)] = col("red", 1)
    cv.px[box(37, 105, 50, 106) & lo.is_mat(cv.px, "th_stock")] = col("th_orange", 1)          # a ribbon tied round that leg
    cv.paint(poly((46, 104), (49, 105), (51.5, 110), (49, 109), (48, 112), (46.5, 107)), "th_orange", rim=1)


def feena_extra(cv, body):
    for side in BOTH:
        s = side(poly((17.5, 67), (25, 66.5), (25.5, 73), (24.5, 80), (21.5, 85), (14.5, 85), (12, 80), (13.5, 72)))
        cv.paint(s, "c_cream")                                # loose sleeves of their own, painted with a red sun
        sun = side(ell(16.5, 73, 20.5, 77))
        cv.paint(sun, "th_red", outline=False, shade=False)
        for a, b in (((18.5, 69), (18.5, 71)), ((14, 75), (15, 75)), ((22.5, 75), (23.5, 75)), ((18.5, 79), (18.5, 81)),
                     ((15, 71), (16, 72)), ((22, 71), (21, 72)), ((15, 79), (16, 78)), ((22, 79), (21, 78))):
            cv.px[side(line([a, b])) & s] = col("th_red", 1)
        cv.paint(side(poly((16, 84), (22, 84), (21.5, 86.5), (16, 86.5))), "th_red", rim=1)
        cv.paint(side(poly((17, 63.5), (23, 61.5), (26, 64), (25.5, 68), (17, 68.5), (15.5, 66.5))), "th_red", rim=1)
    boots(cv, "th_brown", top=114)
    for side in BOTH:                                         # the turned-down yellow cuff, cut in points
        cuff = side(poly((22, 112), (32, 112), (32.6, 115.6), (31, 115.4), (27.5, 118), (24, 115.4),
                         (21, 116)))
        cv.paint(cuff, "butter", rim=1)
        cv.px[side(line([(23, 114), (25.5, 113), (27.5, 114.5), (30, 113), (32, 114)]))] = col("th_red", 1)


def feena_head(cv, head):
    for side in BOTH:                                         # painted cones at her temples
        cone = side(poly((26, 28.5), (27, 38), (9, 41.5), (18, 34)))
        cv.paint(cone, "c_cream", rim=1)
        cv.px[side(line([(25, 30), (24, 37), (20, 33), (18, 38), (14, 37)])) & cone] = col("th_red", 1)
    crown = poly((25, 41), (24.5, 34), (28, 29.5), (33, 27.5), (38, 27.5), (43, 29.5), (46.5, 34), (46, 41), (44, 37), (42, 35.5), (40, 38),
                 (38, 35), (36, 39.5), (34, 35), (31, 38), (29, 35.5), (27, 37))
    cv.paint(crown, "th_green")
    for pts in (((36, 29), (30, 32), (27, 37)), ((36, 29), (35, 36)), ((37, 29), (42, 32), (45, 38))):
        cv.px[line(list(pts)) & crown] = col("th_green", 2)
    cv.px[line([(34, 29), (29, 31), (27, 34)]) & crown] = col("th_green", 0)
    for side in BOTH:                                         # a lock before each cheek, bound in striped cord
        lock = side(poly((21.5, 54), (25, 54), (25.5, 60), (24.5, 66), (23, 69), (21, 65), (20.5, 59)))
        cv.paint(lock, "th_green", rim=1)
        bound = side(poly((23, 37), (26, 37), (25, 47), (25, 55), (21.5, 55), (21.5, 46)))
        cv.paint(bound, "butter", rim=1)
        yy = np.mgrid[0:H, 0:W][0]
        cv.px[bound & (yy % 4 < 2) & (yy > 38)] = col("th_red", 1)


# ------------------------------------------------------------------------------- the tomb explorer
def pack_back(cv):
    cv.paint(poly((24, 58), (47, 58), (50, 66), (49, 85), (22, 85), (21, 66)), "th_brown")
    cv.px[line([(22, 74), (49, 74)])] = col("th_brown", 3)


def tank(cv, mat, under=None, hem=86):
    if under:
        cv.paint(poly((29.5, 60), (31, 60), (32.5, 65), (38.5, 65), (40, 60), (41.5, 60), (43, 70), (28, 70)), under, rim=1)
    d = 2 if under else 0
    m = poly((27.5, 59), (30, 59), (31.5, 63 + d), (35.5, 65.5 + d), (39.5, 63 + d), (41, 59), (43.5, 59), (44.5, 63), (46.5, 67), (45, 73),
             (43.5, 79), (45, hem), (26, hem), (27.5, 79), (26, 73), (24.5, 67), (26.5, 63))
    cv.paint(m, mat)
    for a, b in (((28, 73), (33, 74.5)), ((43, 73), (38, 74.5)), ((29, 80), (33, 81)), ((42, 82), (37, 83))):    # folds
        cv.px[line([a, b])] = col(mat, 2)
    return m


def classic_top(cv, body):
    tank(cv, "th_aqua")
    for side in BOTH:                                         # pack straps
        cv.paint(side(poly((26.5, 58.5), (29, 58.5), (27.5, 66), (25.5, 72), (24.5, 68))), "th_brown", rim=1)


def classic_bottom(cv, body):
    sk.legwear(cv, "th_brown", 85, 99)
    for side in BOTH:
        cv.paint(side(poly((26, 85), (35.5, 85), (35.5, 97), (34.5, 99), (21, 99), (20.5, 95), (22.5, 89))), "th_brown")
        cv.px[side(line([(22, 98), (34, 98)]))] = col("th_brown", 2)
        cv.px[side(line([(25, 90), (29, 89)]))] = col("th_brown", 3)
    sk.two_legs(cv, "th_brown", 96, 99)
    cv.px[line([(35.5, 88), (35.5, 97)])] = col("th_brown", 3)
    for side in BOTH:                                         # holsters, strapped round each thigh
        cv.px[side(box(21, 103, 33, 104)) & (cv.px[..., 3] > 0)] = col("th_black", 1)
        cv.px[side(box(21, 104, 33, 104)) & (cv.px[..., 3] > 0)] = col("th_black", 2)
        cv.paint(side(poly((25, 87), (27.5, 87), (22.5, 95), (20, 94))), "th_black", rim=1)
        cv.paint(side(poly((20.5, 90), (24, 90.5), (23, 95), (19.5, 95))), "c_steel", rim=1)
        cv.paint(side(poly((16.5, 94), (22.5, 94), (22.5, 105), (18, 106))), "th_black", rim=1)
        cv.px[side(box(17, 97, 22, 97))] = col("th_black", 3)
    cv.paint(rect(25, 84, 46, 87.5), "th_black", rim=1)
    cv.paint(rect(32.5, 83.5, 38.5, 88), "brass", rim=1)
    cv.px[line([(34, 86), (37, 85)])] = col("brass", 2)


def classic_extra(cv, body):
    half_gloves(cv, "th_black")
    laced_boots(cv, "th_brown", 110)
    for side in BOTH:
        cv.paint(side(rect(23.2, 108.5, 32.4, 110)), "c_cream", rim=1)               # rolled socks


def brown_crown(cv):
    crown = poly((25, 42), (24.5, 34), (28, 29.5), (33, 28), (38, 28), (43, 29.5), (46.5, 34), (46, 42), (44.5, 37.5), (41, 34.5), (37, 32.5),
                 (33.5, 34.5), (29, 36), (26.5, 39))
    cv.paint(crown, "th_auburn")
    for pts in (((37, 30), (31, 32), (27, 37)), ((38, 30), (42, 32), (45, 37))):
        cv.px[line(list(pts)) & crown] = col("th_auburn", 2)
    cv.px[line([(36, 29), (30, 30.5), (26, 35)]) & crown] = col("th_auburn", 0)


def braided(cv, head):
    brown_crown(cv)
    cv.paint(poly((25, 38), (27, 37), (26.5, 44), (25, 51), (23.5, 46)), "th_auburn", rim=1)
    for i, y in enumerate(range(48, 74, 4)):                                       # the long plait over one shoulder
        x = 45.5 - (i > 1) - (i > 3) * .5
        cv.paint(poly((x - 2.2, y), (x + 2.2, y), (x + 2.6, y + 3), (x, y + 5.5), (x - 2.6, y + 3)), "th_auburn", rim=1)
        cv.px[line([(x, y + 3), (x + 2, y + 1)])] = col("th_auburn", 0)
    cv.paint(rect(42.5, 77, 46, 78.5), "th_black", rim=1)
    cv.paint(poly((42.5, 79), (46, 79), (47, 84), (44, 88), (43, 84)), "th_auburn", rim=1)


def tail_back(cv, feather, bow=False):
    """The quiver over one shoulder, and her loose tail of hair on the other side."""
    cv.paint(poly((50, 50), (57, 53), (47, 80), (40, 77)), "th_black")
    for t in (0.3, 0.62):
        x, y = 53.5 - 10 * t, 51.5 + 27 * t
        cv.px[line([(x - 3.5, y - 1.5), (x + 3.5, y + 1.5)])] = col("c_patch", 0)
    for x, y in ((53, 42), (57, 44), (60, 48)):
        cv.px[line([(x - 2, y + 8), (x, y)])] = col("c_patch", 1)
        cv.paint(poly((x - 1.4, y + 2), (x, y - 4), (x + 1.4, y - 3), (x + .6, y + 3)), feather, rim=1)
    cv.paint(poly((30, 32), (24, 34), (18, 42), (15, 52), (10, 58), (15, 58), (13, 65), (18, 61), (19, 67), (23, 59), (27, 48)), "th_auburn")
    cv.px[line([(24, 38), (20, 48), (16, 58)])] = col("th_auburn", 0)
    cv.px[line([(26, 40), (22, 52), (19, 62)])] = col("th_auburn", 2)


def modern_top(mat, under):
    def top(cv, body):
        m = tank(cv, mat, under, hem=87)
        if under:
            for x, y in ((30, 77), (31, 78), (41, 76), (39, 85), (40, 84), (28, 83)):      # it has seen a cave or two
                put(cv, [(x, y)], mat, 3 if x == 31 else 2)
        cv.paint(poly((27, 59), (29.5, 59), (45.5, 75), (44.5, 78)), "th_brown", rim=1)
        cv.paint(rect(36.5, 67.5, 40, 71), "c_steel", rim=1)
        cv.px[line([(31, 57), (33, 60), (35.5, 61.5), (38, 60), (40, 57)])] = col("th_black", 3)
        cv.paint(ell(34, 61, 37.5, 64.5), "th_jade", rim=1)
    return top


def axe(cv):
    """The climbing axe hung on her hip, pick down."""
    cv.px[line([(46, 88), (49, 97), (49, 104)], 3)] = col("th_red", 3)
    cv.px[line([(46, 88), (49, 97), (49, 104)])] = col("th_red", 0)
    cv.paint(poly((46, 103), (52, 102), (56, 104), (58, 108), (54, 106), (46, 106)), "c_steel", rim=1)


def rope(cv):
    for k in range(3):                                        # a coil at her hip
        a = ell(20 + k, 88 + k, 30 - k, 105 - k) & ~ell(21 + k, 89 + k, 29 - k, 104 - k)
        cv.px[a] = col("c_khaki", (3, 1, 2)[k])
    yy, xx = np.mgrid[0:H, 0:W]
    ring = ell(20, 88, 30, 105) & ~ell(23, 91, 27, 102)
    cv.paint(ring, "c_khaki", rim=1)
    cv.px[ring & ((xx + yy) % 3 == 0)] = col("c_khaki", 2)
    cv.paint(rect(23, 88, 27, 91.5), "c_hide", rim=1)


def modern_bottom(mat, coil):
    def bottom(cv, body):
        trousers(cv, mat, 113, baggy=0.6)
        for side in BOTH:                                     # cargo pockets
            if coil and side is LEFT:
                continue
            cv.paint(side(poly((22, 99), (28, 99), (28, 106), (22.5, 106))), mat, rim=1)
            cv.px[side(box(22, 101, 28, 101))] = col(mat, 3)
        cv.px[box(39, 109, 43, 109)] = col("red", 1)          # a torn knee
        cv.px[box(40, 110, 42, 110)] = col("red", 0)
        cv.paint(rect(25, 85.5, 46, 88), "th_brown", rim=1)
        cv.paint(poly((24, 88), (46.5, 91), (46.8, 93), (23.5, 90)), "th_brown", rim=1)
        cv.paint(rect(33.5, 85, 37.5, 88.5), "c_steel", rim=1)
        put(cv, [(35, 87), (36, 87)], "th_brown", 3)
        if coil:
            rope(cv)
        axe(cv)
    return sk.behind_hands(bottom)


def modern_extra(upper):
    def extra(cv, body):
        if upper:
            wrapped(cv, "L", 67, 74)
        else:
            wrapped(cv, "L", 74, 84)
            wrapped(cv, "R", 68, 73)
        half_gloves(cv, "th_black", 84)
        laced_boots(cv, "th_black" if upper else "th_brown", 111)
    return extra


def loose_brown(cv, head):
    brown_crown(cv)
    cv.paint(poly((37, 30), (31, 31), (26.5, 36), (24.5, 44), (25.5, 51), (27, 43), (30, 38), (35, 35)), "th_auburn", rim=1)   # swept bangs
    cv.paint(poly((44, 34), (46.5, 35), (47.5, 44), (46, 50), (45.5, 42)), "th_auburn", rim=1)
    cv.px[line([(35, 31), (29, 34), (26, 41)])] = col("th_auburn", 0)


SETS = [
    S("merc_hero", "mercenary", top=merc_top("th_blue"), bottom=merc_bottom("th_blue", "th_brown"), extra=merc_hero_extra,
      head=w2.yellow_spikes),
    S("merc_first", "mercenary, first class", top=merc_top("th_black"), bottom=merc_bottom("th_black", "th_brown"),
      extra=merc_first_extra, head=swept_black),
    S("feena", "village adventurer", top=feena_top, bottom=sk.behind_hands(feena_bottom), extra=feena_extra, back=feena_back,
      head=feena_head),
    S("tomb_classic", "tomb explorer, classic", top=classic_top, bottom=sk.behind_hands(classic_bottom), extra=classic_extra,
      back=pack_back, head=braided),
    S("tomb_survivor", "tomb explorer, survivor", top=modern_top("th_grey", "c_cream"), bottom=modern_bottom("th_cargo", False),
      extra=modern_extra(False), back=lambda cv: tail_back(cv, "c_khaki"), head=loose_brown),
    S("tomb_jungle", "tomb explorer, jungle", top=modern_top("th_slate", None), bottom=modern_bottom("th_cargo", True),
      extra=modern_extra(True), back=lambda cv: tail_back(cv, "th_black"), head=loose_brown),
]

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    print(*w2.sheet(out, "h_themed", SETS))
