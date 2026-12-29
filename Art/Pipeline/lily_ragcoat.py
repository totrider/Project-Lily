"""Review sheet for the "ragged coat" set, static front view only (painted like the lily_wardrobe2 sets). Nothing here
is in the game yet.
Usage: python -I lily_ragcoat.py <out_dir>  -> sheet_g_ragcoat.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np

import lily_base2 as lb
import lily_capes                                   # registers the cloth colours (c_*)
import lily_outfits as lo
import lily_ragcoat_items                             # noqa: F401  (registers its colours rc_*)
import lily_skillwear as sk
import lily_wardrobe2 as w2
from lily_pixels import Canvas, ell, line, mirror, poly, rect

W, H, SH = lb.W, lb.H, lb.BODY_SHIFT
col, put, box = lo.col, lo.put, lo.box
S, arm_mask, arms, boots, cloth_on_arms, legwear = w2.S, w2.arm_mask, w2.arms, w2.boots, w2.cloth_on_arms, w2.legwear
BOTH = (lambda m: m, mirror)

# ------------------------------------------------------------------------------- behind her
def hair_back(cv):                                          # long, loose, flying out to one side, its ends in locks
    m = poly((27, 33), (44, 33), (47, 46), (51, 58), (57, 68), (64, 72), (70, 82), (63, 80), (68, 96), (60, 88), (62, 100),
             (54, 88), (48, 74), (42, 62), (29, 62), (24, 74), (19, 80), (22, 68), (22.5, 56), (25, 44))
    cv.paint(m, "rc_hair")
    for pts in (((44, 40), (50, 60), (62, 76), (66, 92)), ((45, 50), (50, 70), (58, 86)), ((27, 42), (25, 60), (21, 76))):
        cv.px[line(list(pts)) & m] = col("rc_hair", 0)


def coat_back(cv):                                          # from the front her coat shows its lining, tattered below
    pts = ((23, 60), (48, 60), (54, 68), (57, 86), (62, 112), (58, 107), (57, 117), (52, 105), (49, 113), (45, 101), (41, 97),
           (30, 97), (26, 105), (22, 101), (19, 116), (15, 106), (12, 117), (10, 108), (7, 113), (13, 86), (17, 68))
    m = poly(*pts)
    cv.paint(m, "rc_lining")
    for side in BOTH:                                      # the black outside, turned over along each edge
        edge = side(poly((22, 61), (16, 70), (12, 87), (7, 113), (10, 108), (12, 112), (15.5, 90), (19.5, 72), (26, 63))) & m
        cv.paint(edge, "rc_black", outline=False, rim=1)


def back(cv):
    hair_back(cv)
    coat_back(cv)


def coat_only(cv):
    coat_back(cv)


# ------------------------------------------------------------------------------- on her body
def top(cv, body):                                          # a crimson bodice, laced open over her middle
    cups = poly((28, 61), (32, 60), (35.5, 64), (39, 60), (43, 61), (46, 66), (44, 71), (38.5, 71.5), (35.5, 70), (32.5, 71.5),
                (27, 71), (25, 66))
    cv.paint(cups, "rc_red")
    for side in BOTH:                                      # straight panels, so the opening is a long narrow V
        cv.paint(side(poly((25.5, 70), (31, 71), (33.5, 84), (25.5, 84), (27.5, 77))), "rc_red", rim=1)
    for y in (73, 77, 81):                                  # one thin lace per turn
        cv.px[line([(31, y - 1), (40, y + 1)])] = col("rc_black", 1)
    cv.px[line([(27, 61), (44, 63)])] = col("rc_black", 1)                        # a thin strap and its buckle
    put(cv, [(30, 60), (31, 60), (30, 62), (31, 62)], "c_steel", 1)
    cv.paint(poly((35.5, 63), (39, 66), (35.5, 69), (32, 66)), "c_steel", rim=1)         # the brooch and its stone
    put(cv, [(35, 65), (36, 65), (35, 66), (36, 66)], "c_sea", 1)
    put(cv, [(35, 65)], "white2", 0)


def bottom(cv, body):                                       # torn stockings, ragged shorts, two belts, a red tabard
    before = cv.px.copy()
    legwear(cv, "rc_black", 97, 119)
    yy, xx = np.mgrid[0:H, 0:W]
    torn = np.zeros((H, W), bool)
    for side in BOTH:
        torn |= side(poly((22, 99), (27, 100.5), (23, 103)) | poly((34, 104), (28, 106), (34, 108)) | ell(23, 110, 27, 113))
    torn &= (yy >= 97) & (yy <= 114)
    cv.px[torn] = before[torn]
    legwear(cv, "rc_black", 84, 91)
    hem = poly((25.5, 83), (45.5, 83), (48, 91), (46.5, 95), (44, 91.5), (42, 94), (39, 91), (36.5, 93), (35.5, 91), (34, 93),
               (31.5, 91), (29, 94), (27, 91.5), (24.5, 95), (23, 91))
    cv.paint(hem, "rc_black")
    sk.two_legs(cv, "rc_black", 92, 95)
    cv.paint(poly((38.5, 85), (44, 85), (45, 101), (41.5, 107), (38, 101)), "rc_red")          # the tabard
    cv.px[line([(38.3, 101), (41.5, 106.5), (44.7, 101)])] = col("c_steel", 1)
    for y in (93, 100):
        put(cv, [(41, y - 2), (40, y - 1), (42, y - 1), (39, y), (43, y), (40, y + 1), (42, y + 1), (41, y + 2)], "c_steel", 0)
    cv.paint(rect(26, 82.5, 45, 84.5), "rc_black", rim=1)
    cv.px[line([(24, 91), (45.5, 84.5)], 2)] = col("rc_black", 0)                  # the slung belt
    for x in (27, 31, 35, 39, 43):
        put(cv, [(x, int(round(91 - (x - 24) * 0.3)))], "c_steel", 0)
    put(cv, [(30, 83), (31, 83), (39, 83), (40, 83)], "c_steel", 1)
    for x, y in ((24, 94), (24, 96), (25, 98), (27, 99), (29, 100), (31, 100), (33, 99), (35, 98), (37, 96)):
        put(cv, [(x, y)], "c_steel", 0)                                              # a chain
    for y, mat in ((101, "rc_black"), (104, "rc_red"), (107, "rc_black")):          # buckled straps round her right thigh
        cv.px[box(22, y, 33, y + 1) & lo.is_mat(cv.px, "rc_black") | box(23, y, 32, y + 1)] = col(mat, 1 if mat == "rc_red" else 0)
        put(cv, [(26, y), (27, y), (26, y + 1), (27, y + 1)], "c_steel", 1)


def coat_arms(cv):                                          # the coat slipped off her shoulders: sleeves and collar points
    for side in "LR":
        cv.paint(arm_mask(side, 67, 79), "rc_black", rim=1)
        cv.px[arm_mask(side, 78, 79)] = col("rc_red", 1)
    for side in BOTH:
        flap = side(poly((16, 69), (19, 64), (24, 63), (27, 66), (24, 68), (21, 67), (20, 71), (18.5, 69)))
        cv.paint(flap, "rc_black", rim=1)
        cv.px[side(line([(19, 65), (24, 64), (26.5, 66)]))] = col("rc_red", 1)


def bracer(cv):                                             # her right arm: a spiked silver bracer
    m = arm_mask("L", 76, 88)
    cv.paint(m, "c_steel")
    for y in (78, 83):
        put(cv, [(18, y), (17, y + 1), (19, y + 1), (18, y + 2)], "c_cream", 0)
    for p in (((17, 76), (12, 73), (18, 80)), ((16.5, 82), (11.5, 80), (17.5, 86))):
        cv.paint(poly(*p), "c_steel", rim=1)
    cv.paint(sk.hands("L"), "rc_black", rim=1)


def bandage(cv):                                            # her left arm: wrapped to the fingertips
    m = arm_mask("R", 68, H) | sk.hands("R")
    cv.paint(m, "c_cream", rim=1)
    yy, xx = np.mgrid[0:H, 0:W]
    cv.px[m & ((yy + xx // 2) % 5 == 0)] = col("c_cream", 2)
    cv.px[line([(55, 90), (57, 97), (55, 102)])] = col("c_cream", 1)             # a loose end


def claw(cv):                                               # or the arm let loose: a great burning claw
    before = cv.px.copy()
    arm = arm_mask("R", 67, H) | sk.hands("R")
    paw = poly((49, 82), (56, 78), (55, 83), (63, 80), (60, 87), (68, 90), (62, 94), (66, 104), (64, 114), (60, 103), (59, 115),
               (56, 104), (52, 112), (52, 100), (47, 102), (50, 93), (47, 86))
    cv.paint(arm | paw, "rc_claw")
    core = poly((52, 85), (58, 87), (59, 94), (55, 98), (50, 92))
    cv.paint(core, "rc_red", outline=False, shade=False)
    cv.px[line([(52, 87), (57, 92), (58, 100)]) | line([(54, 95), (53, 104)])] = col("rc_claw", 0)
    # it grows out of her dark sleeve: no edge where it starts, only one colour dithering into the next
    yy, xx = np.mgrid[0:H, 0:W]
    checker = (xx + yy) % 2 == 0
    sparse = (xx % 2 == 0) & (yy % 2 == 0)
    seam = (arm | paw) & (yy < 90)
    steps = [("rc_black", 1), ("rc_red", 3), ("rc_red", 2), ("rc_red", 1), ("rc_claw", 1)]
    edges = [67, 71, 75, 79, 83, 87]                        # the row each step is pure at, then it gives way to the next
    for i, (mat, tone) in enumerate(steps[:-1]):
        nmat, ntone = steps[i + 1]
        for row in range(edges[i], edges[i + 1]):
            part = seam & (yy == row)
            k = row - edges[i]                              # 0 pure, 1 a few of the next, 2 half, 3 mostly the next
            nxt = [np.zeros((H, W), bool), sparse | ((xx % 4 == 1) & ~checker), checker, ~sparse][k]
            cv.px[part & ~nxt] = col(mat, tone)
            cv.px[part & nxt] = col(nmat, ntone)
    cv.px[(arm | paw) & (yy < 67)] = before[(arm | paw) & (yy < 67)]


def legs_armour(cv):                                        # silver boots, her claws out, a knee plate on one leg
    boots(cv, "c_steel", top=113, cuff="c_steel", sole="rc_black", straps="rc_black")
    cv.paint(poly((23.5, 109), (27.5, 107), (32, 109), (30.5, 113.5), (25, 113.5)), "c_steel", rim=1)
    for x, y in ((27, 110), (26, 116), (43, 116)):
        put(cv, [(x, y), (x, y + 1)], "c_cream", 0)


def choker(cv):
    cv.paint(rect(31, 55.5, 40, 58), "rc_black", rim=1)


def extra_bandaged(cv, body):
    coat_arms(cv)
    bracer(cv)
    bandage(cv)
    legs_armour(cv)
    choker(cv)


def extra_claw(cv, body):
    coat_arms(cv)
    bracer(cv)
    legs_armour(cv)
    choker(cv)
    claw(cv)


# ------------------------------------------------------------------------------- her hair
def hair_front(cv, head):                                   # black, long bangs parted to one side, a bound braid
    crown = poly((25, 40), (25, 33), (28.5, 30), (35.5, 28.5), (42.5, 30), (46, 33), (46, 40), (44.5, 36.5), (43, 39), (41.5, 34.5),
                 (38, 37), (37.5, 33.5), (34, 36), (30, 41), (31, 35), (28, 38), (27, 35.5))
    cv.paint(crown, "rc_hair")
    cv.px[line([(38, 30), (33, 33), (31, 36)]) & crown] = col("rc_hair", 0)
    cv.px[line([(39, 30), (44, 34)]) & crown] = col("rc_hair", 0)
    cv.paint(poly((25, 35), (27.5, 35), (25.5, 44), (23.5, 54), (22.5, 46), (23.5, 40)), "rc_hair", rim=1)
    cv.paint(poly((43.5, 35), (46, 35), (48, 46), (47, 50), (45, 44)), "rc_hair", rim=1)
    for y, x, w in ((50, 44, 4), (54, 43, 4), (58, 42.5, 4), (62, 43, 3.5)):                 # the braid over her shoulder
        cv.paint(ell(x, y, x + w, y + 5), "rc_hair", rim=1)
    cv.paint(rect(43, 66.5, 46.5, 69), "c_cream", rim=1)
    cv.paint(poly((43, 69), (46.5, 69), (46, 75), (44.5, 72), (43.5, 74)), "rc_hair", rim=1)


SETS = [
    S("own", "her own (to compare)"),
    S("ragcoat", "ragged coat, black hair", top=top, bottom=sk.behind_hands(bottom), extra=extra_bandaged, back=back,
      head=hair_front),
    S("ragcoat_claw", "the arm let loose", top=top, bottom=sk.behind_hands(bottom), extra=extra_claw, back=back, head=hair_front),
    S("ragcoat_plain", "without the hair", top=top, bottom=sk.behind_hands(bottom), extra=extra_bandaged, back=coat_only),
]

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    print(*w2.sheet(out, "g_ragcoat", SETS))
