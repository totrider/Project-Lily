"""Review sheet for the seven skill outfits, static front view only (painted like the lily_wardrobe2 sets). Nothing
here is in the game yet. Colours follow each skill's cape (lily_capes).
Usage: python -I lily_skillwear.py <out_dir>  -> sheet_f_skills.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np

import lily_base2 as lb
import lily_capes                                   # registers the cape colours (c_*)
import lily_outfits as lo
import lily_wardrobe2 as w2
from lily_pixels import MAT, ell, grow, line, mirror, poly, rect

W, H, SH = lb.W, lb.H, lb.BODY_SHIFT
col, put, box = lo.col, lo.put, lo.box
S, arm_mask, arms, boots, cloth_on_arms, sleeves = w2.S, w2.arm_mask, w2.arms, w2.boots, w2.cloth_on_arms, w2.sleeves
BOTH = (lambda m: m, mirror)

MAT.update({
    "c_hat": ("ffe98a", "f0c230", "bd8c14", "5a3c04"),
    "c_khaki": ("e2d2a0", "c2ac72", "917e4c", "463a1c"),
    "c_hide": ("b07848", "87532c", "5f381a", "2c170a"),
    "c_wader": ("b4ba72", "7f8a48", "57622e", "262c10"),
    "c_rubber": ("6c6a5c", "47463c", "2f2e27", "131209"),
})


def hands(side):
    a = lb.arm_parts(**lb.ARM_POSES["A1b"][side])
    m = a["hand"] & a["mask"]
    if side == "R":
        m = mirror(m)
    return np.roll(m, SH, axis=0)


def gloves(cv, mat, sides="LR", cuff=None, top=80):
    for side in sides:
        m = hands(side)
        cv.paint(m, mat, rim=1)
        cv.paint(arm_mask(side, top, top + 4), cuff or mat, rim=1)


def belt(cv, mat="c_hide", buckle="brass", y=82):
    cv.paint(rect(25.5, y, 45.5, y + 3.5), mat, rim=1)
    cv.paint(rect(33.5, y - 0.5, 37.5, y + 4), buckle, rim=1)


def whole_arms():
    """Her two hanging arms as drawn: silhouette, hands and claws, nothing of what is around them."""
    out = np.zeros((H, W), bool)
    for side in "LR":
        a = lb.arm_parts(**lb.ARM_POSES["A1b"][side])
        m = a["mask"].copy()
        for x, y in a["claws"]:
            m[y, x] = True
        out |= np.roll(mirror(m) if side == "R" else m, SH, axis=0)
    return out


def legwear(cv, mat, top, bottom, only=None):
    """Like lily_wardrobe2.legwear, right up to her arms, so no skin is left in a gap beside them."""
    region = box(19, top, 52, bottom) & ~whole_arms()
    region &= ~(box(46, 104, W, H) & ~box(0, 0, 49, H))      # the tail, out to the right
    lo.retint(cv.px, region, mat, only)
    cv.px[region & lo.is_mat(cv.px, "cream")] = col(mat, 1)


def behind_hands(paint):
    """Her arms hang in front of whatever her hips and legs wear."""
    def bottom(cv, body):
        arm = whole_arms()
        edge = grow(arm) & (lo.is_mat(cv.px, "red", (3,)) | lo.is_mat(cv.px, "claw"))     # her outline, not the hip beside it
        keep = (arm | edge) & box(0, 72, W, H) & (cv.px[..., 3] > 0)
        before = cv.px[keep].copy()
        paint(cv, body)
        cv.px[keep] = before
    return bottom


def two_legs(cv, mat, crotch=95, hem=119):
    """Trousers or shorts painted as one mass, made into two legs: each rounded on its own, creases at the hips, a dark
    split from the crotch down. The gap between her legs is the body's own, never cut here."""
    cloth_ = lo.is_mat(cv.px, mat)
    for side in BOTH:
        cv.px[side(rect(32, crotch + 1, 34, min(hem, 116))) & cloth_] = col(mat, 2)
    cv.px[poly((35, crotch), (36, crotch), (38, crotch + 9), (38, hem), (33, hem), (33, crotch + 9)) & cloth_] = col(mat, 3)
    for side in BOTH:
        cv.px[side(line([(29, crotch - 3), (33.5, crotch + 0.5), (35.5, crotch)])) & cloth_] = col(mat, 3)


def shade_behind_boots(cv, mat):
    cv.px[box(0, 110, W, H) & lo.is_mat(cv.px, mat)] = col(mat, 3)


# ------------------------------------------------------------------------------- digging: the miner
def dig_top(cv, body):
    m = poly((27, 59), (32, 57.5), (35.5, 60), (39, 57.5), (44, 59), (47, 65), (45, 78), (46, 84), (25, 84), (26, 78), (24, 65))
    cv.paint(m, "c_cream")
    sleeves(cv, "c_cream", 70)


def dig_bottom(cv, body):                                  # canvas dungarees with a bib
    legwear(cv, "c_earth", 83, 116)
    two_legs(cv, "c_earth", 96, 116)
    cv.paint(poly((28.5, 69), (42.5, 69), (43.5, 79), (45.5, 84), (25.5, 84), (27.5, 79)), "c_earth")
    for x0, x1 in ((29, 30), (42, 41)):
        cv.px[line([(x0, 70), (x1, 58)], 2)] = col("c_earth", 1)
        put(cv, [(x0, 70), (x0, 71)], "brass", 0)
    cv.paint(rect(31.5, 72.5, 39.5, 78), "c_earth", rim=1)
    for side in BOTH:                                      # knee patches
        cv.paint(side(poly((25, 103), (32, 103), (31.5, 109), (25.5, 109))) , "c_patch", rim=1)
    belt(cv)
    cv.paint(poly((43, 85), (50, 85), (51, 95), (44, 95)), "c_hide", rim=1)        # tool pouch with a brush and a chisel
    cv.px[line([(45, 85), (44, 78)])] = col("c_hide", 0)
    cv.paint(poly((42.5, 74), (46, 74), (45.5, 79), (43.5, 79)), "c_cream", rim=1)
    cv.px[line([(48, 85), (49, 77)], 2)] = col("c_steel", 1)


def dig_extra(cv, body):
    gloves(cv, "c_hide", cuff="c_patch")
    boots(cv, "c_hide", top=110, cuff="c_patch")
    shade_behind_boots(cv, "c_earth")


def dig_head(cv, head):
    cv.paint(poly((25, 36), (25.5, 31), (30, 27.5), (35.5, 26.5), (41, 27.5), (45.5, 31), (46, 36)), "c_hat")
    cv.px[line([(30, 29), (30, 35)]) | line([(41, 29), (41, 35)])] = col("c_hat", 2)
    cv.paint(poly((23, 35), (35.5, 33.5), (48, 35), (48, 37.5), (35.5, 36.5), (23, 37.5)), "c_hat", rim=1)
    cv.paint(ell(32, 27.5, 39, 34.5), "c_steel", rim=1)                           # the lamp
    cv.paint(ell(33.5, 29, 37.5, 33), "butter", rim=1)
    put(cv, [(34, 30), (35, 30), (34, 31)], "white2", 0)


# ------------------------------------------------------------------------------- cooking: the chef
def cook_top(cv, body):
    m = poly((26, 59.5), (32, 57.5), (35.5, 60), (39, 57.5), (45, 59.5), (47.5, 66), (44, 78), (45.5, 85), (25.5, 85), (27, 78), (23.5, 66))
    cv.paint(m, "c_cream")
    sleeves(cv, "c_cream", 75)
    cloth_on_arms(cv, "c_cream", 72, 75)
    cv.px[arms(74, 75)] = col("c_red", 1)
    cv.px[line([(39, 61), (40, 79)])] = col("c_cream", 3)                        # double breasted
    for y in (65, 70, 75):
        for x in (32, 37):
            put(cv, [(x, y), (x + 1, y)], "c_red", 1)
    cv.paint(poly((29, 56.5), (35.5, 59), (42, 56.5), (39, 62), (36.5, 61), (38, 67), (33, 67), (34.5, 61), (32, 62)), "c_red", rim=1)


def cook_bottom(cv, body):
    legwear(cv, "c_steel", 84, 116)
    two_legs(cv, "c_steel", 100, 116)
    cv.px[box(19, 84, 51, 116) & lo.is_mat(cv.px, "c_steel", (1,)) & (np.mgrid[0:H, 0:W][1] % 4 == 0)] = col("c_steel", 2)
    apron = poly((27, 83), (44, 83), (47, 101), (24, 101))
    cv.paint(apron, "c_red")
    for x in (29, 33, 38, 42):
        cv.px[line([(x, 85), (x + (x - 35.5) * 0.18, 99)]) & apron] = col("c_cream", 1)
    cv.paint(rect(26, 81.5, 45, 84.5), "c_cream", rim=1)
    cv.px[line([(29, 85), (28, 95)])] = col("c_copper", 1)                        # a wooden spoon on her belt
    cv.paint(ell(25.5, 94, 30.5, 101), "c_copper", rim=1)


def cook_extra(cv, body):
    boots(cv, "tee", top=116, sole="c_red")


def cook_head(cv, head):                                    # the tall puffed hat, its band over her horns
    puff = ell(24, 17, 36, 31) | ell(30, 13, 43, 29) | ell(36, 17, 48, 31) | rect(28, 24, 43, 32)
    cv.paint(puff, "c_cream")
    for x0, x1 in ((30, 31), (36, 36), (42, 41)):
        cv.px[line([(x0, 25), (x1, 30)])] = col("c_cream", 2)
    cv.paint(poly((26, 31), (45, 31), (45.5, 36.5), (35.5, 35.5), (25.5, 36.5)), "c_cream", rim=1)
    cv.px[line([(26, 33.5), (35.5, 32.8), (45, 33.5)])] = col("c_red", 1)


# ------------------------------------------------------------------------------- adventuring: the explorer
def adv_back(cv):                                           # a full pack over one shoulder, a bedroll on top
    cv.paint(poly((45, 54), (59, 54), (63, 62), (62, 84), (44, 84)), "c_hide")
    cv.paint(rect(52, 66, 60, 77), "c_hide", rim=1)
    cv.paint(ell(43, 44, 65, 55), "c_sunset", rim=1)
    for x in (49, 59):
        cv.px[line([(x, 44), (x, 56)], 2)] = col("c_hide", 2)
    cv.paint(ell(58, 75, 66, 85), "c_steel", rim=1)                               # tin mug


def adv_top(cv, body):
    m = poly((26, 60), (31, 57.5), (35.5, 63), (40, 57.5), (45, 60), (47, 68), (44, 78), (45.5, 84), (25.5, 84), (27, 78), (24, 68))
    cv.paint(m, "c_khaki")
    sleeves(cv, "c_khaki", 72)
    for x in (27.5, 38.5):
        cv.paint(rect(x, 68, x + 5, 74), "c_khaki", rim=1)
        put(cv, [(int(x) + 2, 69)], "brass", 0)
    for x in (30, 41):                                      # pack straps
        cv.px[line([(x, 58), (x + (1 if x < 35 else -1), 80)], 2)] = col("c_hide", 1)
    cv.paint(poly((29, 57), (35.5, 59), (42, 57), (39, 62), (35.5, 68), (32, 62)), "c_sunset", rim=1)


def adv_bottom(cv, body):
    legwear(cv, "c_navy", 84, 94)
    cv.paint(poly((25.5, 83), (45.5, 83), (50, 91), (50.5, 101), (20.5, 101), (21, 91)), "c_navy")
    for x0, x1 in ((21, 33), (38, 50)):
        cv.px[line([(x0, 98), (x1, 98)])] = col("c_navy", 2)
    cv.px[line([(35.5, 86), (35.5, 93)])] = col("c_navy", 3)
    two_legs(cv, "c_navy", 93, 101)
    belt(cv)
    cv.paint(ell(42, 84, 49.5, 92), "brass", rim=1)                               # compass
    cv.paint(ell(43.5, 85.5, 48, 90.5), "c_cream", rim=1)
    put(cv, [(45, 87), (46, 88)], "c_red", 1)
    legwear(cv, "c_cream", 108, 112)                                             # rolled socks
    cv.px[box(19, 110, 52, 110) & lo.is_mat(cv.px, "c_cream")] = col("c_sunset", 1)


def adv_extra(cv, body):
    cloth_on_arms(cv, "c_hide", 78, 82)
    boots(cv, "c_hide", top=113, straps="brass")


def adv_head(cv, head):                                     # a pith helmet
    cv.paint(poly((26, 36), (26.5, 30), (30.5, 26), (35.5, 25), (40.5, 26), (44.5, 30), (45, 36)), "c_khaki")
    cv.paint(rect(34, 23, 37, 25.5), "c_khaki", rim=1)
    cv.paint(rect(26, 31.5, 45, 34.5), "c_sunset", rim=1)
    cv.paint(poly((22, 36.5), (27, 34), (44, 34), (49, 36.5), (48, 38.5), (35.5, 36.5), (23, 38.5)), "c_khaki", rim=1)


# ------------------------------------------------------------------------------- crafting: the smith
def craft_top(cv, body):
    m = poly((26, 59.5), (32, 57.5), (35.5, 60), (39, 57.5), (45, 59.5), (47.5, 66), (44, 78), (45.5, 84), (25.5, 84), (27, 78), (23.5, 66))
    cv.paint(m, "c_teal")
    sleeves(cv, "c_teal", 72)
    cloth_on_arms(cv, "c_teal", 69, 72)
    cv.px[arms(69, 70)] = col("c_teal", 0)


def craft_bottom(cv, body):                                 # a heavy leather apron, bib to shin
    legwear(cv, "tee", 84, 116)
    two_legs(cv, "tee", 100, 116)
    cv.paint(poly((29, 66), (42, 66), (43.5, 79), (48, 90), (50, 108), (35.5, 110), (21, 108), (23, 90), (27.5, 79)), "c_copper")
    for x0, x1 in ((30, 31), (41, 40)):
        cv.px[line([(x0, 66), (x1, 58)], 2)] = col("c_hide", 1)
        put(cv, [(x0, 67), (x0, 68)], "brass", 0)
    cv.paint(rect(26, 81, 45, 84), "c_hide", rim=1)
    cv.paint(rect(27, 90, 44, 99), "c_copper", rim=1)                             # the wide pocket and its tools
    cv.px[line([(35.5, 90), (35.5, 99)])] = col("c_copper", 3)
    cv.px[line([(30, 89), (29, 80)], 2)] = col("c_hide", 0)
    cv.paint(rect(25.5, 76, 32, 80), "c_steel", rim=1)                            # hammer
    cv.px[line([(41, 89), (43, 80)], 2)] = col("c_steel", 1)                      # spanner
    cv.paint(ell(40.5, 75.5, 46, 81), "c_steel", rim=1)
    put(cv, [(43, 76), (43, 77)], "c_copper", 1)


def craft_extra(cv, body):
    gloves(cv, "c_hide", cuff="c_copper", top=77)
    boots(cv, "c_hide", top=110, cuff="c_copper", straps="c_steel")


def craft_head(cv, head):                                   # a tied bandana and goggles pushed up
    cv.paint(poly((25, 37), (25.5, 32), (30, 28.5), (35.5, 27.5), (41, 28.5), (45.5, 32), (46, 37), (35.5, 35.5)), "c_teal")
    cv.paint(poly((45, 35), (52, 37), (49, 40), (53, 44), (47, 42), (45, 39)), "c_teal", rim=1)
    cv.px[line([(25, 33.5), (35.5, 31.5), (46, 33.5)], 2)] = col("c_hide", 1)
    for x in (27.5, 36.5):
        cv.paint(ell(x, 29.5, x + 8, 37), "brass", rim=1)
        cv.paint(ell(x + 1.8, 31.3, x + 6.2, 35.2), "gem", rim=1)
        put(cv, [(int(x) + 3, 32)], "white2", 0)


# ------------------------------------------------------------------------------- combat: the brawler
def combat_top(cv, body):                                   # a sleeveless wrap jacket
    m = poly((25.5, 60), (31, 57.5), (35.5, 70), (40, 57.5), (45.5, 60), (46.5, 69), (43.5, 79), (45, 85), (26, 85), (27.5, 79), (24.5, 69))
    cv.paint(m, "c_wine")
    cv.px[line([(31, 58), (39, 80)], 2)] = col("c_gold", 1)
    cv.px[line([(40, 58), (36, 70)], 2)] = col("c_gold", 2)


def combat_bottom(cv, body):
    legwear(cv, "c_navy", 84, 110)
    for side in BOTH:                                      # loose trousers, gathered into shin wraps
        cv.paint(side(poly((25, 85), (35, 85), (34, 96), (33, 106), (23, 106), (19.5, 97))), "c_navy")
        cv.px[side(line([(26, 90), (23, 102)]))] = col("c_navy", 2)
    legwear(cv, "c_cream", 106, 115)                                             # shin wraps
    cv.px[box(19, 106, 52, 115) & lo.is_mat(cv.px, "c_cream", (0, 1, 2))] = col("c_cream", 1)      # even cloth, then its turns
    for y in (108, 111, 114):
        cv.px[box(19, y, 52, y) & lo.is_mat(cv.px, "c_cream", (1,))] = col("c_cream", 2)
    cv.px[box(19, 106, 52, 106) & lo.is_mat(cv.px, "c_cream")] = col("c_cream", 3)
    two_legs(cv, "c_navy", 95, 110)
    cv.paint(rect(25.5, 80, 45.5, 85.5), "c_gold", rim=1)                         # the sash, knotted
    cv.paint(poly((38, 84), (43, 84), (46, 100), (42, 98)), "c_gold", rim=1)
    cv.paint(poly((37, 84), (40, 84), (40, 97), (37, 99)), "c_gold", rim=1)
    cv.paint(ell(36.5, 80, 42.5, 86), "c_gold", rim=1)


def combat_extra(cv, body):
    for side in "LR":                                      # hand wraps up the forearm
        cv.paint(arm_mask(side, 72, 86) | hands(side), "c_cream", rim=1)
        for y in (75, 79, 83):
            cv.px[(arm_mask(side, y, y + 1))] = col("c_cream", 2)
    for dy, x0, x1 in ((8, 16, 27), (4, 16.5, 29)):                               # two lames down her arm, lower one first
        lame = poly((x0, 63 + dy), (x1 - 2, 60 + dy), (x1, 64 + dy), (x0 + 5, 67 + dy), (x0, 68 + dy))
        cv.paint(lame, "c_steel", rim=1)
        cv.px[line([(x0 + 1, 67 + dy), (x0 + 5, 66 + dy), (x1 - 1, 63 + dy)]) & lame] = col("c_gold", 1)
    cap = poly((16, 66), (16.5, 60), (19.5, 56), (24, 54.5), (29, 56), (31.5, 60), (30, 63.5), (23, 65))
    cv.paint(cap, "c_steel")
    cv.px[line([(17, 65), (23, 64), (30, 62.5)]) & cap] = col("c_gold", 1)
    cv.paint(ell(21, 57.5, 25.5, 62), "c_gold", rim=1)                            # its boss
    cv.paint(poly((17, 59), (13.5, 52.5), (21, 55.5)), "c_steel", rim=1)          # and a point, to give it a shape
    cv.px[line([(29, 61), (43, 76)])] = col("c_hide", 1)


def combat_head(cv, head):                                  # a headband, its tails flying
    for pts in (((45, 33), (55, 28), (58, 31), (50, 33), (46, 36)), ((45, 35), (54, 39), (55, 43), (48, 38), (45, 37))):
        cv.paint(poly(*pts), "c_wine", rim=1)
    cv.paint(poly((25.5, 34), (35.5, 32.5), (45.5, 34), (45.5, 37.5), (35.5, 36), (25.5, 37.5)), "c_wine", rim=1)
    cv.paint(rect(32, 32.5, 39, 36), "c_steel", rim=1)
    put(cv, [(34, 34), (35, 34), (36, 34)], "c_gold", 1)


# ------------------------------------------------------------------------------- fishing: the angler
def fish_back(cv):                                          # a landing net over her shoulder
    hoop = ell(47, 27, 65, 50)
    inner = ell(49.5, 29.5, 62.5, 47.5)
    yy, xx = np.mgrid[0:H, 0:W]
    cv.px[inner & (((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0))] = col("c_steel", 2)
    cv.paint(hoop & ~inner, "c_copper", rim=1)
    cv.paint(poly((53, 48), (56, 50), (38, 80), (35, 78)), "c_copper", rim=1)


def fish_top(cv, body):                                     # a striped knit sweater
    m = poly((26, 59.5), (32, 57.5), (35.5, 59), (39, 57.5), (45, 59.5), (47.5, 66), (44, 78), (45.5, 84), (25.5, 84), (27, 78), (23.5, 66))
    cv.paint(m, "c_cream")
    sleeves(cv, "c_cream", 80)
    cloth_on_arms(cv, "c_cream", 72, 80)
    knit = lo.is_mat(cv.px, "c_cream") & box(0, 56, W, 84)
    for y in (62, 67, 72, 77):
        cv.px[knit & box(0, y, W, y + 2)] = col("c_navy", 1)
    cv.paint(rect(31, 56, 40, 59), "c_navy", rim=1)


def fish_bottom(cv, body):                                  # chest waders of olive oilskin
    legwear(cv, "c_wader", 82, 119)
    bib = poly((27, 70), (44, 70), (43.5, 79), (46, 85), (25, 85), (27.5, 79))
    cv.paint(bib, "c_wader")
    cv.paint(rect(26.5, 69, 44.5, 72), "c_wader", rim=1)                          # the rolled top edge
    for x0, x1 in ((28, 30), (43, 41)):
        cv.px[line([(x0, 69), (x1, 58)], 2)] = col("c_hide", 1)
        cv.paint(rect(x0 - 1, 70, x0 + 1.5, 73.5), "brass", rim=1)
    cv.paint(rect(31, 74, 40, 80), "c_wader", rim=1)                              # chest pocket and its flap
    cv.paint(poly((31, 74), (40, 74), (40, 76), (35.5, 77.5), (31, 76)), "c_hide", rim=1)
    two_legs(cv, "c_wader", 96, 119)
    for side in BOTH:                                      # the gloss of the oilskin, and patched knees
        cv.px[side(line([(24, 90), (23, 97), (25, 101)])) & lo.is_mat(cv.px, "c_wader")] = col("c_wader", 0)
        cv.paint(side(poly((24, 101.5), (32, 101.5), (31.5, 107), (24.5, 107))), "c_wader", rim=1)
        cv.px[side(line([(25, 103), (31, 103)]))] = col("c_wader", 0)
    cv.paint(rect(25.5, 83, 45.5, 87), "c_hide", rim=1)                           # wading belt
    cv.paint(rect(33.5, 82.5, 37.5, 87.5), "c_steel", rim=1)


def fish_extra(cv, body):                                   # the waders end in their own boots
    boots(cv, "c_rubber", top=112, cuff="c_wader", sole="c_hide")


def fish_head(cv, head):                                    # a bucket hat with a lure in the band
    cv.paint(poly((27, 34), (28.5, 27), (35.5, 26), (42.5, 27), (44, 34)), "c_moss")
    cv.paint(rect(27.5, 31, 43.5, 33.5), "c_hide", rim=1)
    cv.paint(poly((21, 38), (27, 33), (44, 33), (50, 38), (49, 39.5), (42, 36.5), (29, 36.5), (22, 39.5)), "c_moss", rim=1)
    cv.paint(poly((39, 30), (43, 28), (45, 30), (43, 32)), "c_red", rim=1)
    put(cv, [(45, 33), (45, 34), (44, 35)], "c_steel", 0)
    put(cv, [(30, 32), (31, 31), (32, 32)], "butter", 1)


# ------------------------------------------------------------------------------- scavenging: the scrounger
def scav_back(cv):                                          # a bulging sack of finds
    cv.paint(ell(44, 46, 68, 82), "c_patch")
    cv.paint(poly((49, 48), (52, 40), (57, 45), (62, 41), (61, 50)), "c_patch", rim=1)
    cv.px[line([(49, 49), (61, 49)], 2)] = col("c_hide", 1)
    cv.paint(rect(56, 62, 63, 69), "c_earth", rim=1)
    cv.px[line([(48, 46), (45, 36)], 2)] = col("c_steel", 1)                      # something long sticking out
    cv.paint(ell(42, 32, 48, 38), "c_steel", rim=1)


def scav_top(cv, body):                                     # an oversized patched jacket, open over a worn shirt
    shirt = poly((28, 59), (32, 57.5), (35.5, 61), (39, 57.5), (43, 59), (45, 68), (43, 78), (44.5, 84), (26.5, 84), (28, 78), (26, 68))
    cv.paint(shirt, "c_cream")
    cv.px[line([(32, 58), (35.5, 61.5), (39, 58)])] = col("c_cream", 2)
    for side in BOTH:                                      # the two fronts, apart from collar to hem
        panel = side(poly((25, 59), (31, 57), (33, 62), (31.5, 72), (30, 88), (21, 91), (24.5, 80), (22, 68)))
        cv.paint(panel, "c_moss")
        cv.paint(side(poly((31, 57), (33.5, 62), (29.5, 67), (28, 60))), "c_moss", rim=1)   # the lapel, turned back
    for side in "LR":
        cv.paint(arm_mask(side, 58, 78), "c_moss", rim=1)
    cv.paint(ell(19, 58, 30, 68) | ell(41, 58, 52, 68), "c_moss", rim=1)
    cv.paint(rect(24, 79, 29, 84), "c_patch", rim=1)
    cv.paint(rect(43, 63, 47, 68), "c_sunset", rim=1)
    put(cv, [(24, 79), (28, 83), (43, 63), (46, 67)], "c_cream", 1)
    cv.paint(ell(27, 63, 31.5, 67.5), "c_steel", rim=1)                           # a bottle cap for a badge
    put(cv, [(29, 65)], "c_red", 1)


def scav_bottom(cv, body):
    legwear(cv, "c_earth", 83, 101)
    for x in (21, 25, 30, 40, 45, 49):                       # torn short legs
        put(cv, [(x, 101), (x, 102)], "c_earth", 1)
    two_legs(cv, "c_earth", 93, 101)
    cv.paint(rect(40, 90, 46, 96), "c_patch", rim=1)
    cv.px[line([(25.5, 83), (35.5, 85), (45.5, 82)], 3)] = col("c_patch", 2)       # a rope for a belt
    cv.px[line([(33, 85), (31, 94)])] = col("c_patch", 1)
    cv.px[line([(34, 85), (35, 92)])] = col("c_patch", 1)
    yy = np.mgrid[0:H, 0:W][0]
    stocking = box(19, 101, 35, 116) & ~grow(grow(arms()))
    lo.retint(cv.px, stocking, "c_sunset")
    cv.px[stocking & lo.is_mat(cv.px, "c_sunset") & (yy % 4 < 2)] = col("c_cream", 1)


def scav_extra(cv, body):
    gloves(cv, "c_patch", sides="R", cuff="c_hide")
    cloth_on_arms(cv, "c_hide", 76, 78)
    boots(cv, "c_hide", top=114, straps="c_patch")


def scav_head(cv, head):                                    # a knitted cap with a flap, goggles of odd lenses
    cv.paint(poly((25, 37), (25.5, 31), (31, 27), (37, 26.5), (43, 29), (46, 34), (52, 36), (49, 40), (45, 37), (35.5, 35.5)), "c_moss")
    cv.paint(rect(29, 29, 34, 32), "c_patch", rim=1)
    cv.px[line([(25, 34.5), (35.5, 33), (46, 34.5)], 2)] = col("c_hide", 1)
    cv.paint(ell(28, 30.5, 35.5, 37), "c_steel", rim=1)
    cv.paint(ell(29.8, 32, 33.8, 35.5), "gem", rim=1)
    cv.paint(ell(37, 31.5, 43, 36.5), "brass", rim=1)
    cv.paint(ell(38.5, 33, 41.5, 35.2), "c_sunset", rim=1)
    put(cv, [(31, 33), (39, 33)], "white2", 0)


SETS = [
    S("own", "her own (to compare)"),
    S("skill_digging", "digging: miner", top=dig_top, bottom=behind_hands(dig_bottom), extra=dig_extra, head=dig_head),
    S("skill_cooking", "cooking: chef", top=cook_top, bottom=behind_hands(cook_bottom), extra=cook_extra, head=cook_head),
    S("skill_adventuring", "adventuring: explorer", top=adv_top, bottom=behind_hands(adv_bottom), extra=adv_extra, back=adv_back, head=adv_head),
    S("skill_crafting", "crafting: smith", top=craft_top, bottom=behind_hands(craft_bottom), extra=craft_extra, head=craft_head),
    S("skill_combat", "combat: brawler", top=combat_top, bottom=behind_hands(combat_bottom), extra=combat_extra, head=combat_head),
    S("skill_fishing", "fishing: angler", top=fish_top, bottom=behind_hands(fish_bottom), extra=fish_extra, back=fish_back, head=fish_head),
    S("skill_scavenging", "scavenging: scrounger", top=scav_top, bottom=behind_hands(scav_bottom), extra=scav_extra, back=scav_back, head=scav_head),
]

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    print(*w2.sheet(out, "f_skills", SETS))
