"""Review sheet for the Chinese New Year outfit, static front view only (plan: Design/lunar-new-year.md). Nothing here is in
the game yet: the one the user picks becomes items with every view.
Usage: python -I lily_lunar.py <out_dir>  -> lunar_sheet.png and one picture per design.
Her skin is red as well, so the cloth is a deeper lacquer red and every edge of it carries gold (or white fur)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

import lily_base2 as lb
import lily_outfits as lo
import lily_wardrobe2 as w2
from lily_pixels import MAT, ell, grow, line, mirror, poly, rect
from lily_wardrobe2 import H, SH, W, S, arm_mask, box, col, put

MAT.update({   # (highlight, base, shade, line)
    "lacquer": ("dc3a4e", "a8142c", "730c22", "33040f"),
    "l_gold": ("fff0a8", "eebb3c", "b57a1c", "5a3608"),
    "l_ink": ("5a4a66", "38293f", "261a2c", "110a15"),
    "l_petal": ("ffe3ea", "f79ab4", "cf5a80", "7a2447"),
    "l_fur": ("ffffff", "f6f1ea", "cdc3bd", "77696a"),
    "l_honey": ("fff2cf", "ecca8c", "bd9150", "5e4120"),
})
R, G, INK = "lacquer", "l_gold", "l_ink"
BOTH = (lambda m: m, mirror)


# ------------------------------------------------------------------------------- shared trimmings
def edge(cv, pts, mat=G, tone=1, within=None):
    m = line(pts)
    cv.px[m if within is None else m & within] = col(mat, tone)


def collar(cv, mat=R, trim=G):
    """The standing collar, open a little at the front."""
    cv.paint(poly((30.5, 55.5), (40.5, 55.5), (41.5, 60.5), (35.5, 62.5), (29.5, 60.5)), mat, rim=1)
    edge(cv, [(31, 56), (34, 57), (35.5, 58.5), (37, 57), (40, 56)], trim, 0)
    edge(cv, [(30, 60), (35.5, 62), (41, 60)], trim)


def frog(cv, x, y, mat=G):
    """A knotted cloth clasp: a bead between two loops."""
    put(cv, [(x - 2, y), (x + 2, y)], mat, 1)
    put(cv, [(x - 1, y), (x + 1, y)], mat, 2)
    put(cv, [(x, y)], mat, 0)
    put(cv, [(x - 3, y - 1), (x - 3, y + 1), (x + 3, y - 1), (x + 3, y + 1)], mat, 1)


def tassel(cv, x, y, length=7, cord=G, mat=R, bead=G):
    cv.paint(ell(x - 1.6, y - 0.4, x + 2.6, y + 3.4), bead, rim=1)
    cv.paint(poly((x - 0.6, y + 3.4), (x + 1.6, y + 3.4), (x + 2.6, y + 3.4 + length), (x - 1.6, y + 3.4 + length)), mat, rim=1)
    edge(cv, [(x, y + 5), (x, y + 2 + length)], mat, 0)
    edge(cv, [(x - 1, y + 4), (x + 1, y + 4)], cord, 1)


def tail_knot(cv):
    """A cord wound round her tail near the tip, a knot and a tassel hanging off it, clear of the ground."""
    path = lb.cubic(*lb.TAILS["T2"], n=80)
    tail = np.roll(lb.smooth_tube(path, 6.4, 1.4), SH, axis=0)
    i = int(len(path) * 0.80)
    (x0, y0), (x1, y1) = path[i - 3], path[i + 3]
    dx, dy = x1 - x0, y1 - y0
    d = max(1e-6, (dx * dx + dy * dy) ** 0.5)
    yy, xx = np.mgrid[0:H, 0:W]
    along = ((xx + 0.5 - path[i][0]) * dx + (yy + 0.5 - path[i][1] - SH) * dy) / d
    ring = grow(tail) & (np.abs(along) <= 1.6)
    cv.paint(ring, G, rim=1)
    ys, xs = np.nonzero(ring)
    x, y = int(round(xs.mean())), int(ys.max()) + 3
    cv.paint(poly((x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)), R, rim=1)
    put(cv, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], G, 0)
    put(cv, [(x, y)], G, 2)
    cv.paint(rect(x - 0.6, y + 3, x + 0.9, y + 5.5), R, rim=1)
    put(cv, [(x, y + 3)], G, 0)


def peony(cv, x, y, mat="l_petal"):
    """A full flower with two leaves, about eight pixels across."""
    for leaf in (((x + 2, y + 2), (x + 7, y + 2), (x + 4, y + 5)), ((x - 2, y - 2), (x - 6, y - 4), (x - 4, y))):
        cv.paint(poly(*leaf), "sage", rim=1)
    for dx, dy in ((-2.4, -0.8), (2.4, -0.8), (-1.6, 2.2), (1.6, 2.2), (0, -2.6)):
        cv.paint(ell(x + dx - 2, y + dy - 2, x + dx + 2, y + dy + 2), mat, rim=1)
    cv.paint(ell(x - 2, y - 1.8, x + 2, y + 2.2), mat, outline=False, rim=1)
    put(cv, [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], G, 1)
    put(cv, [(x, y)], G, 0)


def blossom(cv, x, y):
    put(cv, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], G, 0)
    put(cv, [(x, y)], R, 3)


def dress_line(cv):
    """The slanted opening of such a dress: from the collar over her chest to the side, with two clasps."""
    edge(cv, [(36, 62), (37, 65), (41, 68), (46, 69)])
    for x, y in ((37, 66), (42, 69)):
        put(cv, [(x, y - 1), (x + 1, y), (x - 1, y), (x, y + 1)], G, 0)
        put(cv, [(x, y)], G, 2)


# ------------------------------------------------------------------------------- A. the festive dress
def a_top(cv, body):
    """One piece from collar to hem: nipped in at the waist, round over the hips, slit high on both sides."""
    m = poly((28, 58.5), (35.5, 61), (43, 58.5), (46.5, 63), (47, 70), (43.5, 79), (45, 85), (50, 92), (48, 100), (46, 110),
             (25, 110), (23, 100), (21, 92), (26, 85), (27.5, 79), (24, 70), (24.5, 63))
    # the sleeves are her own shoulders and upper arms, cut off on a slant and painted in one go with the dress: no outline between
    yy, xx = np.mgrid[0:H, 0:W]
    out = np.where(xx < 36, 35 - xx, xx - 36)                 # columns out from her middle
    hem = 71 - (out - 9) * 0.35
    shoulders = (body.px[..., 3] > 0) & (yy >= 58) & (yy <= hem) & (out >= 5) & (out <= 20)
    cv.paint(m | shoulders, R)
    cuff = shoulders & ~m & (yy > hem - 1)
    cv.px[cuff] = col(G, 0)
    for i, side in enumerate(BOTH):
        edge(cv, [(27, 63), (26, 66), (26, 69)] if i == 0 else [(44, 63), (45, 66), (45, 69)], R, 2)       # a soft fold at the armhole
        flap = [(21, 92), (23, 100), (25, 109)]                 # gold down both slits
        edge(cv, flap if i == 0 else [(71 - x, y) for x, y in flap], G, 0)
        edge(cv, [(25, 72), (28, 79)] if i == 0 else [(46, 72), (43, 79)], R, 0 if i == 0 else 2)
    edge(cv, [(25, 109), (46, 109)], G, 0)
    edge(cv, [(26, 107), (45, 107)], G, 2)
    collar(cv)
    dress_line(cv)
    edge(cv, [(43, 105), (41, 99), (43, 94), (39, 89), (36, 83), (32, 78)], G, 2)          # one plum branch, hem to chest
    edge(cv, [(41, 99), (35, 97), (32, 94)], G, 2)
    edge(cv, [(36, 83), (33, 85)], G, 2)
    edge(cv, [(32, 78), (31, 73)], G, 2)
    for x, y in ((31, 72), (35, 78), (32, 85), (40, 87), (32, 93), (45, 95), (36, 100), (42, 103), (30, 104)):
        blossom(cv, x, y)


def a_extra(cv, body):
    tail_knot(cv)
    for side in "LR":
        m = arm_mask(side, 81, 84)
        cv.paint(m, G, rim=1)


def a_head(cv, head):
    peony(cv, 46, 34)


# ------------------------------------------------------------------------------- B. two pieces, her own style
def b_top(cv, body):
    m = poly((27.5, 59), (35.5, 61), (43.5, 59), (46.5, 64), (47, 71), (45, 77), (35.5, 79), (26, 77), (24, 71), (24.5, 64))
    cv.paint(m, R)
    hole = poly((35.5, 63), (38.5, 67), (35.5, 71), (32.5, 67))      # an opening under the collar
    cv.px[grow(hole) & m] = col(G, 1)
    cv.px[hole] = body.px[hole] if body.px[hole][..., 3].all() else col("cream", 1)
    collar(cv)
    edge(cv, [(26, 76), (35.5, 78), (45, 76)], G, 0)
    edge(cv, [(26, 74), (35.5, 76), (45, 74)], G, 2)
    for x, y in ((28, 68), (43, 68)):
        blossom(cv, x, y)
    edge(cv, [(25, 63), (24, 70)], G, 1)
    edge(cv, [(46, 63), (47, 70)], G, 1)


def b_bottom(cv, body):
    m = poly((24.5, 86), (46.5, 86), (51, 93), (52.5, 103), (45, 105), (35.5, 103), (26, 105), (18.5, 103), (20, 93))
    cv.paint(m, R)
    for y in range(90, 103, 4):                               # rows of dragon scales
        for x in range(19 + (y // 4 % 2) * 3, 53, 6):
            edge(cv, [(x, y), (x + 1, y + 2), (x + 3, y + 3), (x + 5, y + 2), (x + 6, y)], R, 0, m)
    edge(cv, [(19, 102), (26, 104), (35.5, 102), (45, 104), (52, 102)], G, 0)
    sash = poly((32, 88), (39, 88), (40, 109), (35.5, 113), (31, 109))
    cv.paint(sash, G)
    edge(cv, [(32, 108), (35.5, 111), (39, 108)], R, 1)
    edge(cv, [(35.5, 93), (38, 96), (35.5, 99), (33, 96), (35.5, 93)], R, 1)
    put(cv, [(35, 96), (36, 96)], R, 1)
    edge(cv, [(34, 102), (37, 102)], R, 1)
    edge(cv, [(34, 105), (37, 105)], R, 1)
    cv.paint(poly((24.5, 84), (35.5, 87), (46.5, 84), (46.8, 88), (35.5, 91), (24.2, 88)), INK, rim=1)
    edge(cv, [(25, 85), (35.5, 88), (46, 85)], G, 1)
    cv.paint(ell(32.8, 85, 38.2, 91), G, rim=1)               # an old coin, with its square hole
    cv.px[box(35, 87, 36, 88)] = col(INK, 3)
    edge(cv, [(27, 90), (27, 95)], G, 0)
    cv.paint(ell(25.6, 95, 28.6, 98), G, rim=1)
    cv.paint(rect(26, 98, 28, 105), INK, rim=1)


def b_extra(cv, body):
    tail_knot(cv)
    for side in "LR":                                         # wrapped forearms
        cv.paint(arm_mask(side, 76, 85), INK, rim=1)
        cv.px[arm_mask(side, 76, 76) | arm_mask(side, 85, 85)] = col(G, 1)
        cv.px[arm_mask(side, 80, 80)] = col(R, 0)


def b_head(cv, head):
    band = [(26, 37), (30, 35), (35.5, 34), (41, 35), (45, 37)]
    edge(cv, band, G, 1)
    edge(cv, [(x, y - 1) for x, y in band], G, 0)
    fan = poly((32, 35), (29.5, 30), (32.5, 28), (35.5, 27), (38.5, 28), (41.5, 30), (39, 35))      # a small open fan
    cv.paint(fan, R, rim=1)
    edge(cv, [(30, 30), (33, 28), (35.5, 27), (38, 28), (41, 30)], G, 0)
    for x in (32, 35.5, 39):
        edge(cv, [(35.5 + (x - 35.5) * 0.4, 34), (x, 30)], G, 2)
    cv.paint(ell(34, 33, 37, 36), G, rim=1)
    for side in BOTH:                                         # pins with a red tassel each
        cv.paint(side(poly((27, 36), (21, 32), (22, 34.5), (26.5, 38))), G, rim=1)
        cv.paint(side(poly((21, 35), (23, 35), (23.8, 43), (20.4, 43))), R, rim=1)
        cv.px[side(box(21, 36, 23, 36))] = col(G, 0)


# ------------------------------------------------------------------------------- C. padded winter jacket
def c_top(cv, body):
    for side in "LR":
        cv.paint(grow(arm_mask(side, 60, 81)), R, rim=1)
    m = poly((27, 59), (35.5, 61), (44, 59), (48, 64), (48.5, 72), (47, 80), (49, 90), (22, 90), (24, 80), (22.5, 72), (23, 64))
    cv.paint(m, R)
    for y in (69, 76, 83):                                    # quilting
        edge(cv, [(24, y), (30, y + 1), (34, y)], R, 2)
        edge(cv, [(37, y), (41, y + 1), (47, y)], R, 2)
        edge(cv, [(25, y + 1), (30, y + 2), (33, y + 1)], R, 0)
        edge(cv, [(38, y + 1), (41, y + 2), (46, y + 1)], R, 0)
    edge(cv, [(35, 63), (35, 88)], R, 3)
    edge(cv, [(36, 63), (36, 88)], G, 1)
    for y in (67, 73, 79, 85):
        frog(cv, 35, y)
    for side in "LR":                                         # fur cuffs
        cv.paint(grow(arm_mask(side, 80, 83)), "l_honey", rim=1)
    cv.paint(poly((21.5, 88), (49.5, 88), (50, 92), (35.5, 93), (21, 92)), "l_honey", rim=1)
    cv.paint(poly((27, 57), (35.5, 58), (44, 57), (46.5, 61), (41, 64), (35.5, 65), (30, 64), (24.5, 61)), "l_honey", rim=1)
    for x, y in ((28, 62), (32, 63), (39, 63), (43, 62), (25, 91), (31, 91), (39, 91), (45, 91)):
        put(cv, [(x, y)], "l_honey", 2)


def c_bottom(cv, body):
    m = poly((24, 90), (47, 90), (51.5, 100), (53, 112), (18, 112), (19.5, 100))
    cv.paint(m, INK)
    for x0, x1 in ((27, 22), (31, 27), (40, 44), (44, 49)):   # pleats
        edge(cv, [(x0, 93), (x1, 111)], INK, 0)
    cv.paint(poly((31, 91), (40, 91), (41.5, 112), (29.5, 112)), R, rim=1)
    edge(cv, [(18, 110), (53, 110)], G, 0, m)
    edge(cv, [(18, 108), (53, 108)], G, 2, m)
    cv.paint(ell(31, 95, 40, 104), G, rim=1)                  # a round good-luck emblem
    cv.px[box(34, 98, 37, 101)] = col(R, 1)                    # like an old coin: a square hole, a mark on each side
    put(cv, [(35, 99), (36, 99), (35, 100), (36, 100)], R, 3)
    put(cv, [(35, 96), (36, 96), (35, 103), (36, 103), (32, 99), (32, 100), (39, 99), (39, 100)], G, 2)


def c_extra(cv, body):
    tail_knot(cv)


def c_head(cv, head):
    for side in BOTH:                                         # honey fur pompoms at her horns (white fur on red said Santa), with a gold cord
        cv.paint(side(poly((22, 38), (24, 38), (24.6, 46), (21.2, 46))), R, rim=1)
        cv.px[side(box(22, 39, 24, 39))] = col(G, 0)
        cv.paint(side(ell(20.5, 30.5, 28, 38)), "l_honey", rim=1)
        put(cv, [(24, 35), (25, 36), (23, 33)] if side is BOTH[0] else [(47, 35), (46, 36), (48, 33)], "l_honey", 2)


# ------------------------------------------------------------------------------- D. lion dancer
def d_top(cv, body):
    m = poly((26, 60), (31, 59), (35.5, 65), (40, 59), (45, 60), (46.5, 65), (46.5, 72), (44, 79), (27, 79), (24.5, 72), (24.5, 65))
    cv.paint(m, G)
    for y in range(68, 78, 3):                                # gold scales
        for x in range(25 + (y % 2) * 2, 46, 4):
            edge(cv, [(x, y), (x + 1, y + 1), (x + 3, y + 1), (x + 4, y)], G, 2, m)
    v = poly((29.5, 59.5), (31.5, 59), (35.5, 64.5), (39.5, 59), (41.5, 59.5), (35.5, 68))
    cv.paint(v, R, outline=False, rim=1)
    for side in BOTH:                                         # shaggy shoulders
        cv.paint(side(ell(20, 58.5, 28.5, 66)), R, rim=1)
        cv.paint(side(poly((19.5, 64), (28, 64), (27, 69), (25.5, 66.5), (24, 70), (22, 66.5), (20, 70))), "l_fur", rim=1)


def d_bottom(cv, body):
    w2.legwear(cv, R, 86, 116)
    for side in BOTH:                                         # wide trousers with shaggy rows
        leg = side(poly((25, 88), (35.5, 88), (34, 97), (32.4, 104), (32.8, 114), (20.5, 114), (19.5, 103), (20.5, 94)))
        cv.paint(leg, R)
        for y, mat in ((98, G), (105, "l_fur"), (111, G)):
            shag = poly((19.5, y), (33, y), (33, y + 2), (31.5, y + 5), (29, y + 2), (26.5, y + 5), (24, y + 2), (21.5, y + 5), (19.5, y + 2))
            cv.paint(side(shag) & grow(leg), mat, rim=1)
    cv.paint(poly((25, 84), (46, 84), (47, 89), (24, 89)), INK, rim=1)
    edge(cv, [(25, 86), (46, 86)], G, 0)
    cv.paint(ell(32.5, 83, 38.5, 90), R, rim=1)
    cv.paint(ell(34, 84.5, 37, 88.5), G, rim=1)
    tassel(cv, 35, 90, 7, mat=G, bead=R)


def d_extra(cv, body):
    tail_knot(cv)
    for side in "LR":
        cv.paint(arm_mask(side, 79, 84), R, rim=1)
        cv.paint(grow(arm_mask(side, 78, 79)), "l_fur", rim=1)


def d_head(cv, head):
    cv.paint(poly((25.5, 38), (25.5, 33.5), (30, 30), (35.5, 28.5), (41, 30), (45.5, 33.5), (45.5, 38), (41, 36), (35.5, 35), (30, 36)), R, rim=1)
    for side in BOTH:                                         # the lion's own ears, eyes and brows on the cap
        cv.paint(side(poly((26, 34), (20, 30), (20.5, 25.5), (28, 30))), G, rim=1)
        cv.px[side(line([(23, 29), (26, 32)]))] = col(R, 1)
        cv.paint(side(ell(28.2, 29.8, 33.4, 35)), "l_fur", rim=1)
        cv.px[side(box(30, 32, 31, 33))] = col(INK, 3)
        cv.px[side(line([(28, 29), (32, 28)]))] = col(G, 0)
    cv.paint(ell(33, 22.5, 38, 27.5), R, rim=1)       # a pompom on a spring
    cv.px[box(35, 27, 36, 29)] = col(G, 1)
    cv.paint(ell(34, 31.5, 37, 34.5), G, rim=1)
    cv.paint(poly((28, 35), (43, 35), (42.5, 37), (40.5, 36.6), (39, 38), (37, 36.6), (35.5, 38), (34, 36.6), (32, 38), (30.5, 36.6), (28.5, 37)),
             "l_fur", rim=1)                                  # its shaggy lip


DESIGNS = [
    S("a_dress", "A  Festive dress: slits, plum blossom, peony", top=a_top, bottom=lambda cv, body: None, extra=a_extra, head=a_head),
    S("b_two_piece", "B  Two pieces: scales, gold sash, lucky coin", top=b_top, bottom=b_bottom, extra=b_extra, head=b_head),
    S("c_jacket", "C  Padded jacket: fur trim, pleated skirt", top=c_top, bottom=c_bottom, extra=c_extra, head=c_head),
    S("d_dancer", "D  Lion dancer: shaggy trousers, lion cap", top=d_top, bottom=d_bottom, extra=d_extra, head=d_head),
]


def sheet(out_dir):
    big, game = 6, 2
    tw, th = W * big + W * game + 30, H * big + 44
    img = Image.new("RGBA", (2 * tw + 20, 2 * th + 20), (58, 62, 74, 255))
    d = ImageDraw.Draw(img)
    for i, s in enumerate(DESIGNS):
        im = w2.render(s)
        im.save(os.path.join(out_dir, f"lunar_{s['name']}.png"))
        x, y = 10 + (i % 2) * tw, 10 + (i // 2) * th
        img.alpha_composite(im.resize((W * big, H * big), Image.NEAREST), (x, y))
        img.alpha_composite(im.resize((W * game, H * game), Image.NEAREST), (x + W * big, y + H * (big - game)))
        d.text((x + 8, y + H * big + 6), s["title"], fill=(255, 226, 150, 255), font=lo.font(22))
    path = os.path.join(out_dir, "lunar_sheet.png")
    img.save(path)
    return path, img.size


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    print(*sheet(sys.argv[1]))
