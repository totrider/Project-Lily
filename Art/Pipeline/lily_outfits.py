"""Seasonal outfits for Lily: a review sheet on the static front view.
In the game's frames: `lily_anim.py <dir> --outfit=<name> --like=<animations.json>` calls activate(name) below, which makes
every view wear the outfit (front: the pieces of OUTFITS; side: SIDE; turn poses: wear_turn). The single items the game
stacks are declared in lily_items.py, built on the same machinery, and drawn by lily_items_build.py.
Usage: python -I lily_outfits.py <out_dir> --rain        -> rain_sheet.png (variants of the rain cloak, RAIN_VARIANTS)
       python -I lily_outfits.py <out_dir> [name ...]   -> outfits_sheet.png (every outfit enlarged, with a game-size copy)
                                                          and outfit_<name>.png (72x128, one per outfit)

An outfit is a row in OUTFITS:
  when    words for the sheet (the dates and conditions themselves will live in the game's data, not here)
  slots   which parts of her it changes (head, face, neck, body, legs, hands, tail): two outfits whose slots do not
          overlap could be worn together later
  chest   function(cv) painting the top, in the body's design rows (canvas row - lb.BODY_SHIFT), or None = her own
  loin    function(cv, body) painting belt and cloth, same rows, or None = her own
  behind  function(cv) painted under the body, canvas rows (capes)
  over    function(cv, ctx) painted over body and head, canvas rows (hats, scarves, glasses); ctx.head = the head's
          pixels (to put the horns back in front of a hat brim), ctx.tail = the tail's centre line
  arms_front  True = arms drawn in front of the cloth (skirts that are wider than the hips)
Only the materials are named here; every colour comes from MAT, so the other views can reuse an outfit's materials.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_base2 as lb
import lily_wear
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect, rgb

W, H = lb.W, lb.H
SH = lb.BODY_SHIFT

MAT.update({   # (highlight, base, shade, line)
    "fur": ("ffffff", "f4efe8", "d3c8c4", "8a7a7a"),
    "xmas": ("e2485e", "b3122e", "840d24", "4a0716"),
    "holly": ("5fbf6a", "2f9146", "1e6a34", "0f3d1e"),
    "purple": ("8a5fc0", "61399a", "432670", "24123f"),
    "black": ("5a5368", "37313f", "241f2b", "110e16"),
    "orange": ("ffab4d", "f07f1c", "b85a10", "6a3208"),
    "pink": ("ffb3c6", "f27a9b", "c4506f", "7a2a42"),
    "rose": ("f06a8c", "d2386a", "9c2450", "5a1230"),
    "lilac": ("d9c2f5", "b79be6", "8a6fc0", "4f3d78"),
    "mint": ("c9f5dc", "93e0b8", "5fb48c", "2f6e54"),
    "butter": ("fff6b8", "ffe37a", "d9b44a", "8a6a1e"),
    "linen": ("fbf4e2", "eadfc2", "c9b996", "8a7a5a"),
    "rust": ("d9773a", "b5541f", "853a14", "4a1f0a"),
    "navy": ("4a6aa8", "2b4478", "1c2d54", "0e1730"),
    "rain": ("ffe45c", "f2c318", "c08f0c", "6e4f06"),
    "aqua": ("7fe3e0", "2fc2c8", "1d8f9c", "0f5560"),
    "coral": ("ff9a7a", "f2665a", "c2443f", "7a2424"),
    "silver": ("f2f4fa", "c2c8d6", "8c93a6", "4c5263"),
    "ice": ("d6efff", "8fc6ee", "5a94c8", "2c5682"),
    "olive": ("a3b06e", "74824a", "505c30", "2b3318"),
    "forest": ("74b884", "3f8556", "2a5f3c", "143522"),
    "leaf": ("8fd45a", "5aa832", "3a7a22", "1f4a12"),
})


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


def put(cv, pts, mat, tone=1):
    c = col(mat, tone)
    for x, y in pts:
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            cv.px[y, x] = c


def box(x0, y0, x1, y1):
    """Whole pixels x0..x1, y0..y1 (inclusive)."""
    m = np.zeros((H, W), bool)
    m[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = True
    return m


def recolor(cv, mask, to_mat, from_mat="red", only=None):
    """Repaint the pixels of one material inside a mask with another (skin to a stocking or a mitten), tone for tone.
    only = function(x, y) -> bool picks pixels (stripes)."""
    src = [np.array((*rgb(c), 255), np.uint8) for c in MAT[from_mat]]
    dst = [col(to_mat, i) for i in range(4)]
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        if only is not None and not only(x, y):
            continue
        for s, t in zip(src, dst):
            if (cv.px[y, x] == s).all():
                cv.px[y, x] = t
                break


def pattern(cv, mask, mat, only, tone=1):
    """Pixels of a mask picked by only(x, y), painted flat (stripes, dots on cloth). Outlines are left alone."""
    inner = mask & ~(grow(~mask))
    ys, xs = np.nonzero(inner)
    c = col(mat, tone)
    for y, x in zip(ys, xs):
        if only(x, y):
            cv.px[y, x] = c


HEART = [".X.X.", "XXXXX", "XXXXX", ".XXX.", "..X.."]


def heart(cv, x0, y0, mat="xmas"):
    for j, row in enumerate(HEART):
        for i, ch in enumerate(row):
            if ch == "X":
                cv.px[y0 + j, x0 + i] = col(mat, 0 if (i, j) in ((1, 0), (0, 1)) else 1)


# ------------------------------------------------------------------------------- tops and cloth (design rows)
BANDEAU = ((25.5, 52), (45.5, 52), (46.5, 57), (42, 61.5), (29, 61.5), (24.5, 57))


def bandeau(cv, mat, trim=None, straps="mustard", clasp="gem", dots=None, stripes=None):
    m = poly(*BANDEAU)
    cv.paint(m, mat)
    if stripes:
        pattern(cv, m, stripes, lambda x, y: y % 3 == 0)
    if dots:
        pattern(cv, m, dots, lambda x, y: (x + 2 * y) % 5 == 0 and y % 2 == 0, tone=0)
    if trim:
        cv.paint(m & box(0, 51, W, 53), trim, outline=False, rim=1)
    if straps:
        cv.px[line([(28, 52), (31, 46)])] = col(straps, 2)
        cv.px[line([(43, 52), (40, 46)])] = col(straps, 2)
    if clasp == "gem":
        cv.paint(ell(33.6, 54.6, 37.4, 58.4), "gem")
    elif clasp == "heart":
        heart(cv, 33, 54)
    elif clasp:
        cv.paint(ell(34, 55, 37, 58), clasp)


def wrap_top(cv, mat, stripes=None):
    """A longer top that reaches the waist (knitwear)."""
    m = poly((24.5, 51), (31, 49.5), (35.5, 52), (40, 49.5), (46.5, 51), (47.2, 57), (43.5, 63), (35.5, 65), (27.5, 63), (23.8, 57))
    cv.paint(line([(27.5, 50), (30.5, 45)], 2), mat, outline=False, shade=False)
    cv.paint(line([(43.5, 50), (40.5, 45)], 2), mat, outline=False, shade=False)
    cv.paint(m, mat)
    if stripes:
        pattern(cv, m, stripes, lambda x, y: y % 4 == 1)


def belt_panel(cv, body, belt="leather", panel="teal", hem="mustard", buckle="mustard", stripes=None, dots=None):
    """Her own cut (low V belt, short panel) in other materials."""
    b = line([(20, 66.5), (26, 70.5), (30, 73.5), (35.5, 75.5), (41, 73.5), (45, 70.5), (51, 66.5)], 4)
    if belt:
        cv.paint(b, belt, clip=body)
    if stripes:
        pattern(cv, b & body, stripes, lambda x, y: x % 4 < 2)
    top = 76 if belt else 68                    # without a belt of its own it hangs from the one she wears, higher up
    p = poly((31, top), (40, top), (41, 89), (35.5, 94), (30, 89))
    cv.paint(p, panel)
    if dots:
        pattern(cv, p, dots, lambda x, y: (x + 2 * y) % 5 == 0 and y % 2 == 0, tone=0)
    if hem:
        cv.px[line([(30, 89), (35, 94), (41, 89)])] = col(hem)
    if buckle == "heart":
        heart(cv, 33, 72)
    elif buckle:
        cv.paint(ell(33.5, 72, 37.5, 77), buckle)


def skirt(cv, body, mat, hem, belt="black", buckle="mustard"):
    m = poly((24.5, 66), (46.5, 66), (53.5, 85), (17.5, 85))
    cv.paint(m, mat)
    for fx in (27, 44):     # two folds
        cv.px[line([(fx, 71), (fx + (-2 if fx < 35 else 2), 82)])] = col(mat, 2)
    cv.paint(m & box(0, 83, W, 86), hem, outline=False, rim=1)
    cv.paint(poly((24.5, 66), (46.5, 66), (47.6, 69.4), (23.4, 69.4)), belt)
    cv.paint(rect(33.5, 65.5, 37.5, 70), buckle)
    cv.px[68, 35] = cv.px[68, 36] = cv.px[67, 35] = cv.px[67, 36] = col(belt, 2)


def sarong(cv, body, mat, dots):
    m = poly((21, 67.5), (30, 71), (41, 70), (50.5, 66), (53, 76), (52, 90), (42, 86), (30, 81), (18.5, 77))
    cv.paint(m, mat)
    pattern(cv, m, dots, lambda x, y: (x * 3 + y * 5) % 11 == 0, tone=0)
    cv.px[line([(18.5, 77), (30, 81), (42, 86), (52, 90)])] = col("aqua", 1)     # hem
    cv.paint(ell(46.5, 65, 51, 69.5), mat)                                         # the knot on her left hip
    cv.paint(poly((49, 69), (52, 69), (54, 77), (51, 76)), mat)
    cv.paint(poly((47, 69), (49.5, 69), (48.5, 75), (46.5, 74)), mat)


# ------------------------------------------------------------------------------- things worn (canvas rows)
# The front head (scale 0.8): horn tips (29, 32) and (42, 32), horns columns 27-32 and 39-44 down to row 36, skull top
# row 35, head sides columns 26 and 45, lashes row 38, eyes rows 39-46 (columns 28-34 and 37-43), nostrils row 47,
# cheek spines row 45 (columns 21 and 50), mouth row 53, chin row 55, neck rows 56-57.
def horns_back(cv, ctx, top=33):
    """Put the horn tips back in front of what was painted over them (a brim they poke through)."""
    m = (ctx.head[..., 3] > 0) & box(0, 0, W, top) & (box(0, 0, 32, H) | box(39, 0, W, H))
    cv.px[m] = ctx.head[m]


def santa_hat(cv, ctx):
    cone = poly((29, 33), (31, 27), (36, 23), (43, 22), (49, 25), (53, 30), (53, 35), (49, 30), (45, 29), (44, 33))
    cv.paint(cone, "xmas")
    cv.px[line([(36, 27), (42, 26), (47, 28)])] = col("xmas", 2)                    # the fold where it flops over
    cv.paint(poly((28.5, 33), (45.5, 31.5), (46, 35), (29, 36.5)), "fur")           # fur band
    cv.paint(ell(50, 33, 55, 38), "fur")                                            # pompom
    m = (ctx.head[..., 3] > 0) & box(0, 0, 28, 35)                                  # her right horn stays in front
    cv.px[m] = ctx.head[m]


def tail_bell(cv, info):
    x, y = info.tail[int(len(info.tail) * 0.8)]
    x, y = int(round(x)), int(round(y))
    cv.paint(rect(x - 2, y - 4, x + 2, y - 3), "xmas", shade=False)                 # ribbon round the tail
    cv.paint(ell(x - 2, y - 1, x + 2, y + 3), "mustard")
    put(cv, [(x, y + 2)], "mustard", 3)


def tail_bow(cv, info, mat="pink"):
    x, y = info.tail[int(len(info.tail) * 0.8)]
    bow(cv, int(round(x)), int(round(y)) - 4, mat)


def bow(cv, x, y, mat):
    """A ribbon bow, knot at (x, y)."""
    cv.paint(poly((x, y), (x - 4, y - 3), (x - 4, y + 3)), mat)
    cv.paint(poly((x, y), (x + 4, y - 3), (x + 4, y + 3)), mat)
    cv.paint(poly((x - 1, y + 1), (x - 3, y + 6), (x - 1, y + 5)), mat, shade=False)
    cv.paint(poly((x + 1, y + 1), (x + 3, y + 6), (x + 1, y + 5)), mat, shade=False)
    cv.paint(rect(x - 1, y - 1, x + 1, y + 1), mat, shade=False)
    put(cv, [(x, y)], mat, 0)


def witch_hat(cv, ctx, buckle=34):
    """Wide round brim, a broad cone over the horns, the tip crumpled over to one side. buckle: its left column."""
    cv.paint(ell(16.5, 31, 54.5, 37.4), "black")                                                         # brim
    cv.px[line([(20, 35), (27, 36.4), (44, 36.4), (51, 35)])] = col("black", 0)                          # its lit front edge
    cone = poly((27.5, 33.5), (43.5, 33.5), (41.5, 26), (40.5, 21), (43.5, 18.5), (47.5, 21.5), (46, 23.5), (43, 21.5),
                (38, 15.5), (34.5, 16), (31, 25))
    cv.paint(cone, "black")
    cv.px[line([(38.5, 22), (42, 21)])] = col("black", 3)                                                # the crease of the fold
    cv.paint(poly((28, 30.5), (43, 30.5), (43.5, 33.5), (27.5, 33.5)), "purple", outline=False, rim=1)  # band
    cv.paint(rect(buckle, 30, buckle + 3, 33.5), "mustard", shade=False)                                 # buckle
    put(cv, [(buckle + 1, 31), (buckle + 2, 31), (buckle + 1, 32), (buckle + 2, 32)], "purple", 3)
    put(cv, [(33, 24), (34, 23), (34, 24)], "orange")                                                    # a patch


def cape(mat, hem_y=112, jag=True):
    def go(cv):
        pts = [(21, 59), (50, 59), (58, 84), (61, hem_y - 2)]
        xs = np.linspace(61, 10, 11)
        for i, x in enumerate(xs[1:-1]):
            pts.append((x, hem_y - (5 if (i % 2 == 0 and jag) else 0)))
        pts += [(10, hem_y - 2), (13, 84)]
        cv.paint(poly(*pts), mat)
        for fx in (17, 54):
            cv.px[line([(fx, 70), (fx + (-3 if fx < 35 else 3), hem_y - 8)])] = col(mat, 2)
    return go


def cape_collar(cv, mat, tie="mustard"):
    cv.paint(poly((26, 58), (31, 56), (33, 60), (28, 63)), mat)
    cv.paint(poly((45, 58), (40, 56), (38, 60), (43, 63)), mat)
    cv.paint(ell(34, 59, 37, 62), tie)


def _legs(info, top):
    """The shins: rows from `top` down to the ankles (a lifted foot shortens its leg). Not while sitting (other legs)."""
    if info.sit:        # sitting: the shins hang below the seat
        return box(14, top + 3, 57, 113)
    return box(20, top, 35, 117 - info.lift_l) | box(36, top, 50, 117 - info.lift_r)


def leg_stripes(cv, info, a, b):
    legs = _legs(info, 104)
    recolor(cv, legs, a, only=lambda x, y: (y // 2) % 2 == 0)
    recolor(cv, legs, b, only=lambda x, y: (y // 2) % 2 == 1)


def leg_warmers(cv, info, mat, stripes=None):
    legs = _legs(info, 105)
    recolor(cv, legs, mat)
    cv.px[legs & (cv.px == np.array(col("patch"), np.uint8)).all(axis=-1)] = col(mat)
    if stripes:
        recolor(cv, legs, stripes, from_mat=mat, only=lambda x, y: y % 4 == 0)


def mittens(cv, info, mat):
    recolor(cv, info.hands, mat)


def sunglasses(cv, ctx, lenses=((28, 34), (37, 43)), y=33, ends=(26, 45)):
    """Pushed up, resting against the horns. lenses: first and last column of each; ends: where the arms meet the head."""
    for x0, x1 in lenses:
        cv.paint(rect(x0, y, x1, y + 2), "black", rim=1)
        put(cv, [(x0 + 1, y), (x0 + 2, y)], "aqua", 0)              # glint
    if len(lenses) > 1:
        put(cv, [(x, y + 1) for x in range(lenses[0][1] + 1, lenses[1][0])], "black", 3)
    put(cv, [(e, y + 2) for e in ends if e is not None], "black", 3)


def flower(cv, x, y, mat, centre="butter"):
    put(cv, [(x - 2, y - 1), (x - 2, y), (x - 2, y + 1), (x + 2, y - 1), (x + 2, y), (x + 2, y + 1),
             (x - 1, y - 2), (x, y - 2), (x + 1, y - 2), (x - 1, y + 2), (x, y + 2), (x + 1, y + 2)], mat, 3)
    put(cv, [(x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)], mat, 1)
    put(cv, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], mat, 0)
    put(cv, [(x, y)], centre)


def small_flower(cv, x, y, mat, centre="butter"):
    put(cv, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], mat, 0)
    put(cv, [(x, y)], centre)


def party_hat(cv, a, b, pom, tilt=0, streamers=None, cx=35.5, by=35.5, rise=0.0):
    """cx, by: the middle of the rim (the front view's by default). The rim curves down round her head in every view;
    rise: rows per column it also climbs toward the back, where her skull slopes (the profile)."""
    at = lambda dx, dy: (cx + dx, by + dy - rise * dx)
    tip = (cx + tilt, by - 15.5)
    m = poly(at(-5.5, -1), at(-4, 0.5), at(-2, 1.5), at(0, 1.9), at(2, 1.5), at(4, 0.5), at(5.5, -1), tip)
    rim = [at(dx, dy) for dx, dy in ((-4.5, -0.5), (-3.5, 0.5), (-2.5, 0.5), (-1.5, 1.5), (-0.5, 1.5), (0.5, 1.5), (1.5, 1.5),
                                     (2.5, 0.5), (3.5, 0.5), (4.5, -0.5))]
    cv.paint(m, a)
    pattern(cv, m, b, lambda x, y: (y + x // 2) % 4 < 2)
    rim = [(math.floor(x + 0.5), math.floor(y + 0.5)) for x, y in rim]
    put(cv, rim, pom, 1)
    put(cv, [(x, y - 1) for x, y in rim[2:-2]], a, 2)                                                     # shade under the rim band
    cv.paint(ell(tip[0] - 2, tip[1] - 3.5, tip[0] + 2, tip[1] + 0.5), pom)
    if streamers:
        put(cv, [(tip[0] - 3, tip[1] - 1), (tip[0] - 4, tip[1]), (tip[0] - 4, tip[1] + 1), (tip[0] - 5, tip[1] + 2)], streamers[0])
        put(cv, [(tip[0] + 3, tip[1] - 1), (tip[0] + 4, tip[1]), (tip[0] + 5, tip[1] + 1), (tip[0] + 5, tip[1] + 2)], streamers[1])


def tinsel(cv, pts, mat="mustard"):
    """A garland along pts: two pixels thick, with glints above and darker tufts below so it reads as tinsel."""
    m = line(pts, 2)
    cv.px[m] = col(mat)
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if (x + 2 * y) % 5 == 0:
            cv.px[y, x] = col(mat, 0)
        elif (x + 2 * y) % 5 == 2:
            cv.px[y, x] = col(mat, 3)


TURN_DEG = None      # how far the turn pose being dressed has turned (degrees); None outside the turn poses

# the garland fitted to her neck: (left end, right end, the lowest point). The front's shape is used for every view, its
# width taken from the neck's own outline in each pose, so it sits as close in the turned views as from the front.
GARLAND_FRONT = 30, 41, 35
GARLAND_TURNED = ((8.0, (27, 36, 31)), (15.0, (26, 34, 30)), (22.0, (27, 36, 31)), (33.0, (26, 35, 30)))     # (from these degrees up, fit)
GARLAND_TURNED_FAR = ((45.0, (33, 44, 38)), (57.0, (32, 43, 37)))  # from TURN_SPLIT on (the side painter's columns)


def _garland_line(cv, pts, mat="mustard"):
    cv.px[line(pts, 2)] = col(mat)
    put(cv, [p for p in pts[1:-1:2]], mat, 0)
    put(cv, [(x, y + 1) for x, y in pts[2:-1:2]], mat, 3)


def _garland_loop(cv, fit, mat="mustard"):
    x0, x1, low = fit
    f0, f1, fm = GARLAND_FRONT
    def at(x):
        # each side is moved as it is, never squeezed: squeezing turns the front's curved sides into straight bars
        return x + (x0 - f0 if x < fm else x1 - f1 if x > fm else low - fm)
    above = cv.px[:60].copy()      # turned, the chain starts lower on her neck than from the front (the user's edit)
    pts = [(30, 57), (29, 59), (30, 62), (32, 64), (35, 65), (38, 64), (41, 62), (42, 59), (41, 57)]
    cv.px[line([(at(x), y) for x, y in pts], 2)] = col(mat)
    put(cv, [(at(x), y) for x, y in ((31, 61), (34, 65), (38, 63), (41, 60))], mat, 0)
    put(cv, [(at(x), y) for x, y in ((32, 65), (36, 66), (40, 63))], mat, 3)
    for end, out, far in ((x0, -1, 0), (x1, 1, 1)):       # a curly end below each side
        a, b = end + out * (1 + far), end + out * (2 + far)
        put(cv, [(a, 63), (b, 65), (a, 67), (b, 69)], mat)
        put(cv, [(b, 64), (a, 68)], mat, 3)
    if fit != GARLAND_FRONT:
        # the outermost pixel of each side's bulge stays (the far side's is hidden once she is turned far enough)
        bulge = [at(29), at(42)] if TURN_DEG is not None and TURN_DEG < 45.0 else [at(29)]
        kept = [(x, cv.px[59, x].copy()) for x in bulge]
        cv.px[:60] = above
        for x, pixel in kept:
            cv.px[59, x] = pixel


def garland(cv, mat="mustard"):
    """A streamer round the neck, hanging in a loop with two curly ends."""
    turned = [fit for deg, fit in GARLAND_TURNED if TURN_DEG is not None and TURN_DEG >= deg]
    _garland_loop(cv, turned[-1] if turned else GARLAND_FRONT, mat)


def bunny_ear(cv, x, y, mat="fur", lean=1, back=0.0, flop=0.0, tie=True):
    """One ear tied to a horn: x = the middle of its foot, y = its bottom row; lean -1 = tilted the other way.
    back: how far it leans to the right per row of height (the horns sweep back, and the ears with them);
    flop: extra columns the tip hangs back, growing with the square of the height."""
    def at(dx, dy):
        h = -dy
        return (x + lean * dx + back * h + flop * (h / 18.5) ** 2, y + dy)
    P = lambda *pts: poly(*[at(dx, dy) for dx, dy in pts])
    cv.paint(P((-2.25, 0), (-3.3, -4.5), (-3.75, -8.5), (-3.2, -13), (-2.25, -16.5), (0.75, -18.5), (2.75, -15.5), (3.2, -11.5),
               (3.25, -7.5), (3.0, -3.5), (2.75, 0)), mat)
    cv.paint(P((-0.75, -3.5), (-1.25, -9.5), (-0.6, -12.5), (-0.25, -14.5), (1.25, -14.5), (1.3, -9), (1.25, -3.5)), "pink",
             outline=False, shade=False)
    if tie:
        cv.paint(rect(x - 2.75, y - 2, x + 3.25, y), "lilac", shade=False)      # the ribbon that ties it to the horn


def bunny_band(cv, span, ears, mat="lilac", near_from=None, head=None, far_rows=None):
    """Bunny ears on a hairband (the user's rules: they must look worn; the band is ONE smooth piece that lies on her
    skull; nothing of an ear shows below the band; the band never shows where her head would hide it). span: (first
    column, last column, top row) of the band's arc over her skull; ears: (x, material, lean, back, flop) for each: they
    grow out of the band's top. near_from: only the band's columns from here on show (a head seen from the side: the band
    runs from the crown down the near side). head: the pixels of her head (the band is kept to its silhouette).
    far_rows: on the far side of a turned head the band shows only this many rows (it goes round behind the skull)."""
    x0, x1, top = span
    cx, a = (x0 + x1) / 2.0, (x1 - x0) / 2.0
    yy, xx = np.mgrid[0:H, 0:W]
    under = ell(x0, top, x1, top + 22)              # everything from the band's top edge down
    t = Canvas()
    for x, m, lean, back, flop in ears:             # each ear's foot sits on the band where the band is at that column
        k = min(0.95, abs(x - cx) / a)
        bunny_ear(t, x, top + 11.0 * (1.0 - (1.0 - k * k) ** 0.5) + 2.0, m, lean=lean, back=back, flop=flop, tie=False)
    t.px[under | (yy > top + 6)] = 0
    cv.blit(t)
    band = under & ~ell(x0 + 2, top + 2, x1 - 2, top + 26) & (yy < top + 10)
    if near_from is not None:
        band &= xx >= near_from
    if far_rows is not None:
        band &= (xx >= cx) | (yy < top + far_rows)
    if head is not None:
        band &= grow(head[..., 3] > 0)
    cv.px[band] = col(mat, 1)
    cv.px[band & ~lb.shift(band, 0, 1)] = col(mat, 0)               # light along its top
    cv.px[grow(band) & ~band & ~under & (cv.px[..., 3] == 0)] = col(mat, 3)       # an outline only against the sky


def bunny_ears(cv, ctx):
    bunny_band(cv, (24.5, 46.5, 33.5), ((29.5, "fur", 1, -0.16, -1.0), (41.5, "fur", -1, 0.16, 1.0)), head=ctx.head)     # the skull: columns 26-45, top row 35


def wreath(cv, ctx):
    band = poly((25, 35), (30, 33), (41, 33), (46, 35), (46, 37.4), (41, 36), (30, 36), (25, 37.4))
    cv.paint(band, "leaf")
    put(cv, [(28, 34), (33, 32), (38, 32), (43, 34)], "leaf", 0)
    for x, y, m in ((27, 36, "fur"), (31, 34, "pink"), (35, 34, "butter"), (40, 34, "ice"), (44, 36, "fur")):
        small_flower(cv, x, y, m, "orange" if m != "butter" else "fur")
    put(cv, [(29, 33)], "rose")
    put(cv, [(37, 33)], "lilac")
    put(cv, [(42, 33)], "coral")


def scarf(cv, mat, stripes, tail_left=True):
    m = poly((29, 56), (42, 56), (45, 58), (44, 61.5), (27, 61.5), (26, 58))
    tx = 40 if tail_left else 28
    t = poly((tx, 60), (tx + 3.5, 60), (tx + 4, 72), (tx, 72))
    cv.paint(t, mat)
    pattern(cv, t, stripes, lambda x, y: y % 3 == 0)
    put(cv, [(tx, 73), (tx + 2, 73), (tx + 4, 73)], mat, 2)                         # fringe
    cv.paint(m, mat)
    pattern(cv, m, stripes, lambda x, y: x % 3 == 0)
    cv.px[line([(tx - 1, 58), (tx + 4, 61)])] = col(mat, 3)                         # where it crosses over


def tricorn(cv, ctx, badge=0):
    """badge: columns the skull badge is moved (it stays over her face when the head turns)."""
    cv.paint(poly((30, 33), (41, 33), (40, 27), (31, 27)), "black")                 # crown
    brim = poly((16, 33), (23, 28.5), (29, 31.5), (35.5, 28), (42, 31.5), (48, 28.5), (55, 33), (47, 36), (35.5, 34.5), (24, 36))
    cv.paint(brim, "black")
    cv.px[line([(17, 33), (23, 29.5), (29, 32.5), (35.5, 29), (42, 32.5), (48, 29.5), (54, 33)])] = col("mustard")
    b = badge
    put(cv, [(34 + b, 31), (35 + b, 31), (36 + b, 31), (37 + b, 31), (34 + b, 32), (37 + b, 32), (35 + b, 33), (36 + b, 33)], "fur")
    put(cv, [(35 + b, 32), (36 + b, 32)], "black", 3)


def eyepatch(cv, patch=((37.5, 39), (44.5, 39), (45, 43.5), (42, 46), (38, 45)), straps=(((38, 39), (35, 37), (30, 37), (27, 39), (26, 41)), ((44, 40), (45, 41)))):
    for st in straps:
        cv.px[line(list(st))] = col("black", 3)
    if patch:
        cv.paint(poly(*patch), "black", rim=1)


def moustache_glasses(cv, rings=((26.5, 35), (36.5, 45)), arms=((25, 41), (24, 40), (46, 41), (47, 40)), brows=((27, 34), (37, 44)),
                      nose=((33.5, 45.5), (37.5, 45.5), (38.5, 48.5), (32.5, 48.5)),
                      tash=(((35.5, 49.5), (31, 49.5), (28, 51), (27, 53.5), (31, 52.5), (35.5, 52.5)),
                            ((35.5, 49.5), (40, 49.5), (43, 51), (44, 53.5), (40, 52.5), (35.5, 52.5)))):
    """rings: first and last column of each round frame (the eyes show through); the rest as points."""
    ink = col("black", 3)
    for x0, x1 in rings:
        ring = ell(x0, 37.5, x1, 47)
        cv.px[ring & ~ell(x0 + 1, 38.5, x1 - 1, 46)] = ink
    put(cv, list(arms), "black", 3)
    for x0, x1 in brows:                                                            # stuck-on brows
        cv.px[line([(x0, 36.5), (x1, 36.5)], 2)] = ink
    cv.paint(poly(*nose), "pink")                                                   # false nose
    for wing in tash:                                                               # moustache
        cv.paint(poly(*wing), "black")


def earmuffs(cv, ctx, arc=((23.5, 41), (24, 36), (27, 33), (31, 31.5), (40, 31.5), (44, 33), (47, 36), (47.5, 41)),
             muffs=((19.5, 37.5, 25.5, 44.5), (45.5, 37.5, 51.5, 44.5))):
    cv.px[line(list(arc), 2)] = col("ice", 2)
    for x0, y0, x1, y1 in muffs:
        cv.paint(ell(x0, y0, x1, y1), "fur")
        put(cv, [(int(x0 + (x1 - x0) / 2), int(y0) + 3), (int(x0 + (x1 - x0) / 2) + 1, int(y0) + 5)], "ice", 1)


def shrink(m, n=1):
    for _ in range(n):
        m = m & ~grow(~m)
    return m


def lined(cv, m, mat, edge=2):
    """A hood or cloak seen from the front: a lit edge of cloth, and inside it the dark lining behind her."""
    cv.paint(m, mat)
    cv.px[shrink(m, edge)] = col(mat, 3)
    inner = shrink(m, edge + 1)
    cv.px[inner] = col(mat, 2)
    ys, xs = np.nonzero(inner)
    for y, x in zip(ys, xs):                # a little weave in the shadow so it is not one flat patch
        if (x + y) % 4 == 0 and y % 2 == 0:
            cv.px[y, x] = col(mat, 3)


HOOD_OUT = [(25, 58), (21.5, 51), (20, 42), (21.5, 35), (26, 31), (31, 29.5), (36, 26), (41, 24), (44, 25.5), (43, 29), (45, 31), (49.5, 35),
            (51, 42), (49.5, 51), (46, 58)]
HOOD_ROUND = [(25, 58), (21.5, 51), (20, 42), (21.5, 35), (26, 31), (31, 29), (40, 29), (45, 31), (49.5, 35), (51, 42), (49.5, 51), (46, 58)]
HOOD_OPEN = [(27, 58.5), (24.5, 50), (24, 43), (26, 38.5), (31, 36.5), (35.5, 36), (40, 36.5), (45, 38.5), (47, 43), (46.5, 50), (44, 58.5)]


def hood(mat, peak=True, c=35.5, kl=1.0, kr=1.0, oc=35.5, okl=1.0, okr=1.0, dy=0, wrap_from=None):
    """The hood, worn on her head in every view: (behind the head, over the head). Behind: its dark inside. Over: the cloth
    itself, over her horns and the top and sides of her head, with an opening for the face. For a turned head the outline
    is squeezed about column 35.5 (kl, kr; moved to c) and so is the opening (okl, okr, oc): narrow on the side she turns
    to, deep behind her. wrap_from: below the eyes only the columns from here on lie over the head (the snout is in front)."""
    sq = lambda pts, c1, l, r: poly(*[(c1 + (x - 35.5) * (l if x < 35.5 else r), y + dy) for x, y in pts])
    outer = sq(HOOD_OUT if peak else HOOD_ROUND, c, kl, kr)
    opening = sq(HOOD_OPEN, oc, okl, okr)

    def back(cv, ctx=None):
        yy, xx = np.mgrid[0:H, 0:W]
        if ctx is None:                             # from the front the lining stops either side of her throat
            lined(cv, outer, mat)
            cv.px[(yy >= 52) & (np.abs(xx - 35.5) < 6.5 + 0.5 * np.maximum(yy - 55, 0))] = 0
        else:                                       # turned she lies over it: it reaches down to her shoulders
            lined(cv, outer | sq([(23.5, 52), (47.5, 52), (45, 62), (27, 62)], c, kl, kr), mat)

    def over(cv, ctx=None):
        yy, xx = np.mgrid[0:H, 0:W]
        if ctx is not None and dy:                  # a turned head: no horn tip pokes out past the hood
            ctx.clear = 37 + dy
            ctx.outside = ~grow(outer) & (yy < 53 + dy) & (xx > c)      # nor a cheek spine behind her
        ring = outer & ~opening
        if wrap_from is not None:
            ring &= (yy < 44 + dy) | (xx >= wrap_from)
        cv.paint(ring, mat)
        inside = ring & ~grow(~ring)
        cv.px[inside & grow(grow(opening)) & (yy < 50 + dy)] = col(mat, 0)                  # the lit rim round her face
        top = [(c + (x - 35.5) * (kl if x < 35.5 else kr), y + dy) for x, y in ((38, 27.5), (42, 26))]
        if peak:
            cv.px[line(top) & inside] = col(mat, 2)                                         # the fold of the point
        for x0, x1 in ((22.5, 23.5), (48.5, 47.5)):                                         # a fold down each side
            f = [(c + (x - 35.5) * (kl if x < 35.5 else kr), y + dy) for x, y in ((x0, 40), (x1, 52))]
            cv.px[line(f) & inside & ~grow(grow(opening))] = col(mat, 2)
    return back, over


def rain_hood_back(cv, mat="olive", peak=False):
    hood(mat, peak)[0](cv)


def rain_hood_front(cv, mat="olive", peak=False):
    hood(mat, peak)[1](cv)


def rain_hood_down(cv, mat="olive"):
    """The hood thrown back: a roll of cloth behind her neck."""
    m = poly((23, 58), (24, 53.5), (29, 51.5), (42, 51.5), (47, 53.5), (48, 58), (44, 60), (27, 60))
    cv.paint(m, mat)
    cv.px[line([(25, 56), (29, 54)])] = col(mat, 2)
    cv.px[line([(46, 56), (42, 54)])] = col(mat, 2)


def cloak_hood_back(cv, mat="forest"):
    """The cloak's hood when she does not wear it: bunched on her shoulders, standing up in a fold on each side of her neck,
    its dark inside showing."""
    for side in (lambda m: m, mirror):
        cv.paint(side(poly((15, 60), (15.5, 53), (19, 48.5), (24, 46.5), (30, 49), (36, 53), (36, 62), (22, 63))), mat)
        inside = side(poly((18.5, 53), (23.5, 49.5), (29, 51.5), (33, 55), (24, 56)))
        cv.px[inside] = col(mat, 3)
    for lip in (((18, 53), (23.5, 49), (29.5, 51), (33.5, 55)), ((53, 53), (47.5, 49), (41.5, 51), (37.5, 55))):
        cv.px[line(list(lip))] = col(mat, 0)


def side_hood_down(mat="forest"):
    """The same in profile: a full bag of cloth on her upper back, open at the top."""
    def go(cv, info):
        t = Canvas()
        m = poly((42, 56), (47, 53.5), (53, 54.5), (57.5, 60), (58.5, 68), (56.5, 77), (53, 73), (49, 68), (45, 63))
        t.paint(m, mat)
        t.px[poly((46.5, 56), (52, 55.5), (55, 58.5), (49.5, 59)) & m] = col(mat, 3)    # the opening
        t.px[line([(45.5, 57), (49.5, 60), (56.5, 59.5)]) & m] = col(mat, 0)            # its lit lip
        t.px[line([(54.5, 64), (56, 75)]) & m] = col(mat, 2)                            # the fold down to its point
        t.px[:] = np.roll(t.px, (info.sd[1], info.sd[0]), axis=(0, 1))
        cv.blit(t)
    return go


def rain_cloak_back(cv, mat="olive", hem=110):
    """The cloak hanging behind her, to the given row: lit edges, the lining dark between her arms and legs."""
    m = poly((22, 59), (49, 59), (57, 78), (60, hem - 3), (52, hem), (44, hem - 2), (35.5, hem), (27, hem - 2), (19, hem),
             (11, hem - 3), (14, 78))
    lined(cv, m, mat, edge=3)
    for x0, x1 in ((15, 13), (56, 58)):                                              # folds in the lit edge
        cv.px[line([(x0, 80), (x1, hem - 6)])] = col(mat, 2)


def rain_capelet(cv, mat="olive", clasp="mustard"):
    """The cloak's front: it lies over the shoulders only and is open below the clasp, so her own clothes stay in view."""
    side = poly((31, 56.5), (34.5, 60.5), (32, 64.5), (25, 68), (18, 67.5), (19.5, 61.5), (25, 58))
    for f in (lambda m: m, mirror):
        cv.paint(f(side), mat)
    cv.px[line([(22, 62), (21, 66)])] = col(mat, 2)
    cv.px[line([(49, 62), (50, 66)])] = col(mat, 2)
    cv.px[line([(27, 60), (26, 65)])] = col(mat, 2)
    cv.px[line([(44, 60), (45, 65)])] = col(mat, 2)
    cv.paint(ell(34, 59.5, 37, 62.5), clasp)


def rosette(cv, x, y):
    cv.paint(poly((x - 2, y + 2), (x, y + 2), (x - 1, y + 7), (x - 3, y + 6)), "navy", shade=False)
    cv.paint(poly((x, y + 2), (x + 2, y + 2), (x + 3, y + 6), (x + 1, y + 7)), "navy", shade=False)
    cv.paint(ell(x - 3, y - 3, x + 3, y + 3), "butter")
    put(cv, [(x, y), (x - 1, y), (x, y - 1)], "rose")


# ------------------------------------------------------------------------------- the outfits
def O(name, when, slots, chest=None, loin=None, behind=None, body=None, head_back=None, head=None, arms_front=False,
      swap=None, side=None, side_behind=None, side_head=None):
    return dict(name=name, when=when, slots=slots, chest=chest, loin=loin, behind=behind, body=body, head_back=head_back,
                head=head, arms_front=arms_front, swap=swap or {}, side=side, side_behind=side_behind, side_head=side_head)


def _witch_body(cv, info):
    cape_collar(cv, "purple", "orange")
    leg_stripes(cv, info, "purple", "black")


def _beach_head(cv, ctx):
    sunglasses(cv, ctx)
    flower(cv, 47, 35, "pink")


def _pirate_head(cv, ctx):
    eyepatch(cv)
    tricorn(cv, ctx)


def _frost_body(cv, info):
    leg_warmers(cv, info, "fur", "ice")
    mittens(cv, info, "ice")
    scarf(cv, "ice", "fur", tail_left=False)


def _birthday_body(cv, info):
    tail_bow(cv, info, "aqua")
    rosette(cv, 28, 70)


def C(mat, trim=None, straps="mustard", clasp="gem", dots=None, stripes=None):
    """A bandeau top, as data: every view draws it from this."""
    return dict(mat=mat, trim=trim, straps=straps, clasp=clasp, dots=dots, stripes=stripes)


def L(kind="panel", **kw):
    """What she wears round the hips: "panel" (her own cut: belt, panel, hem, buckle, stripes on the belt, dots on the
    panel), "skirt" (mat, hem, belt, buckle) or "sarong" (mat, dots)."""
    base = dict(panel=dict(belt="leather", panel="teal", hem="mustard", buckle="mustard", stripes=None, dots=None),
                skirt=dict(belt="black", buckle="mustard"), sarong={})[kind]
    return dict(base, kind=kind, **kw)


def paint_top(cv, c):
    bandeau(cv, c["mat"], trim=c["trim"], straps=c["straps"], clasp=c["clasp"], dots=c["dots"], stripes=c["stripes"])


def paint_hips(cv, body, l):
    if l["kind"] == "skirt":
        skirt(cv, body, l["mat"], l["hem"], l["belt"], l["buckle"])
    elif l["kind"] == "sarong":
        sarong(cv, body, l["mat"], l["dots"])
    else:
        belt_panel(cv, body, l["belt"], l["panel"], l["hem"], l["buckle"], l["stripes"], l["dots"])


OUTFITS = [
    O("everyday", "her own clothes", ""),
    O("christmas", "1-26 Dec", "head body tail", chest=C("xmas", trim="fur", straps="fur", clasp="mustard"),
      loin=L("skirt", mat="xmas", hem="fur"), head=santa_hat, body=tail_bell, arms_front=True),
    O("halloween", "20 Oct - 1 Nov", "head neck body legs", chest=C("black", trim="orange", straps="black", clasp="orange"),
      loin=L(belt="black", panel="purple", hem="orange", buckle="orange"),
      behind=cape("purple"), body=_witch_body, head=witch_hat),
    O("beach", "sea 18 C or warmer", "head face body", chest=C("aqua", straps="fur", clasp=None, dots="fur"),
      loin=L("sarong", mat="fur", dots="coral"), head=_beach_head, arms_front=True),
    O("new_year", "30 Dec - 2 Jan", "head neck body", chest=C("navy", straps="mustard", clasp="mustard", dots="mustard"),
      loin=L(belt="black", panel="navy", hem="mustard", dots="mustard"),
      body=lambda cv, info: garland(cv), head=lambda cv, ctx: party_hat(cv, "navy", "silver", "mustard", tilt=1)),
    O("valentine", "14 Feb", "tail body", chest=C("pink", straps="rose", clasp="heart"),
      loin=L(panel="rose", hem="fur", buckle="heart"), body=lambda cv, info: tail_bow(cv, info, "pink")),
    O("easter", "Easter week", "head body", chest=C("lilac", straps="butter", clasp="butter", dots="fur"),
      loin=L(belt="lilac", panel="mint", hem="butter", buckle="pink"), head=bunny_ears),
    O("midsummer", "21-24 Jun", "head body", chest=C("linen", trim="leaf", straps="leaf", clasp="butter"),
      loin=L(belt="leaf", panel="linen", hem="rose", buckle="butter"), head=wreath),
    O("autumn", "Oct, until Halloween", "neck body", chest=C("rust", straps="leather", clasp="mustard"),
      loin=L(panel="rust", hem="mustard"), body=lambda cv, info: scarf(cv, "mustard", "rust")),
    O("pirate", "19 Sep", "head face body", chest=C("fur", straps="navy", clasp=None, stripes="navy"),
      loin=L(belt="xmas", panel="navy", hem="mustard", stripes="fur"), head=_pirate_head),
    O("april_fools", "1 Apr", "face", head=lambda cv, ctx: moustache_glasses(cv)),
    O("frost", "below freezing", "head neck body legs hands", chest=C("ice", trim="fur", straps="fur", clasp=None, stripes="fur"),
      loin=L(panel="navy", hem="fur"), body=_frost_body, head=earmuffs),
    O("birthday", "contract day", "head tail body", body=_birthday_body,
      head=lambda cv, ctx: party_hat(cv, "pink", "butter", "aqua", tilt=-1, streamers=("aqua", "butter"))),
]


def _rain(name, note, mat, hood, cloak):
    def head_back(cv):
        if hood == "down":
            rain_hood_down(cv, mat)
        elif hood:
            rain_hood_back(cv, mat, peak=hood == "peak")
    head = (lambda cv, ctx: rain_hood_front(cv, mat, peak=hood == "peak")) if hood in ("up", "peak") else None
    return O(name, note, "head neck", behind=(lambda cv: rain_cloak_back(cv, mat, cloak)) if cloak else None,
             head_back=head_back, head=head, body=lambda cv, info: rain_capelet(cv, mat))


RAIN_VARIANTS = [      # python lily_outfits.py <dir> --rain  -> rain_sheet.png
    _rain("R1", "hood up, shoulder cape", "olive", "up", None),
    _rain("R2", "hood up, cloak to the knee", "olive", "up", 110),
    _rain("R3", "hood up, cloak to the thigh", "olive", "up", 99),
    _rain("R4", "pointed hood, cloak to the knee", "olive", "peak", 110),
    _rain("R5", "hood down, cloak to the knee", "olive", "down", 110),
    _rain("R6", "as R2, forest green", "forest", "up", 110),
    _rain("R7", "as R4, forest green", "forest", "peak", 110),
    _rain("R8", "as R5, forest green", "forest", "down", 110),
]


RAIN_CHOSEN = "R7"      # the user's pick (2026-12-05): pointed hood, cloak to the knee, forest green
OUTFITS.insert(-1, dict(next(v for v in RAIN_VARIANTS if v["name"] == RAIN_CHOSEN), name="rain", when="while it rains"))


# ------------------------------------------------------------------------------- the side view (she faces left)
# Drawn for the walk frame f=0 (head template at SIDE_HEAD0, near shoulder at SIDE_SH0); every frame moves the head
# pieces with the head (info.hd) and the body pieces with the shoulders (info.sd). Columns: snout tip 17, brow 27, eye
# 28-35 (rows 40-47), skull top row 37 (columns 28-36), horn sweeping back to (48, 38), back of the head 45, neck rows
# 56-60 (columns 37-46), near shoulder (40, 65), bust columns 26-39 rows 67-79, belt row 87, tail root (50, 92).
SIDE_HEAD0, SIDE_SH0 = (19, 35), (40.2, 65.0)
SIDE_TILT0 = -0.109         # how far the head is tipped in that frame (lily_side: px of sideways shift per row above row 28)


def nod(px, tilt):
    """Tip a head piece as the head is tipped in this frame: the walk nods by shearing the head's rows sideways (the first 26
    rows of the template, see lily_side.draw_head_details), so what she wears shifts row by row with it, not as one block."""
    for y in range(SIDE_HEAD0[1] + 26):
        row = y - SIDE_HEAD0[1]                 # (above the template too: hats and ears stand on the head)
        dx = int(round(tilt * (28 - row))) - int(round(SIDE_TILT0 * (28 - row)))
        if dx:
            px[y] = np.roll(px[y], dx, axis=0)
TEAL = [np.array(rgb(c)) for c in MAT["teal"]]
KEEP = [np.array(rgb(c)) for m in ("gem", "claw") for c in MAT[m]]


def lum(c):
    return 0.3 * float(c[0]) + 0.59 * float(c[1]) + 0.11 * float(c[2])


_TONES = {}


def skin_tone(c):
    """Which of the four tones (light, base, shade, line) a skin pixel is: by its exact colour where it is one of the
    skin's own, else by its brightness."""
    if not _TONES:
        for mat, idx in (("red", (0, 1, 2, 3)), ("red_far", (1, 2, 2, 3)), ("patch", (1, 1, 2, 3))):
            if mat in MAT:
                for h, i in zip(MAT[mat], idx):
                    _TONES.setdefault(tuple(rgb(h)), i)
        for h, i in (("f9876a", 0), ("ee6a4d", 0), ("d9432e", 1), ("b2332a", 2), ("8f2826", 3)):     # the lighting pass's ramp
            _TONES.setdefault(tuple(rgb(h)), i)
    k = (int(c[0]), int(c[1]), int(c[2]))
    if k in _TONES:
        return _TONES[k]
    v = lum(c)
    return 0 if v > 112 else 1 if v > 86 else 2 if v > 58 else 3


def retint(px, mask, mat, only=None):
    """Repaint skin inside a mask as cloth (stockings, mittens), tone for tone, so outlines and shading stay.
    Returns the pixels it repainted."""
    done = np.zeros(mask.shape, bool)
    ys, xs = np.nonzero(mask & (px[..., 3] > 0))
    for y, x in zip(ys, xs):
        c = px[y, x, :3]
        if any((c == k).all() for k in KEEP) or (only is not None and not only(x, y)):
            continue
        px[y, x] = col(mat, skin_tone(c))
        done[y, x] = True
    return done


def is_mat(px, mat, tones=(0, 1, 2, 3)):
    m = np.zeros(px.shape[:2], bool)
    for i in tones:
        m |= (px[..., :3] == np.array(rgb(MAT[mat][i]))).all(axis=-1)
    return m & (px[..., 3] > 0)


def to_mat(px, mask, own, mat):
    for i in range(4):
        px[mask & is_mat(px, own, (i,))] = col(mat, i)


def side_clothes(px, masks, info):
    """Her own clothes on a finished side-view frame, turned into the outfit's: the same data the front view is drawn from
    (materials, dots, stripes, trim, hem, buckle). The pouch stays as it is. A top's pattern moves
    with the top, which follows the head template (info.hd), the flap's with the body (info.sd): tied to the other one,
    stripes crept a row between walk frames and flickered."""
    c, l = ACTIVE["chest"], ACTIVE["loin"]
    dx, dy = info.sd
    hx, hy = info.hd
    yy, xx = np.mgrid[0:px.shape[0], 0:px.shape[1]]
    r, b = px[..., 0].astype(int), px[..., 2].astype(int)
    keep = np.zeros(px.shape[:2], bool)
    for k in KEEP:
        keep |= (px[..., :3] == k).all(axis=-1)
    tealish = (px[..., 3] > 0) & (b > r + 10) & ~keep & (yy >= 60 + info.hd[1])
    flap = grow(masks["flap"]) & (yy >= (82 if l and l["kind"] == "panel" and not l["belt"] else 88) + dy)
    for part, mat, dots, stripes, (ax, ay) in ((tealish & ~flap, c and c["mat"], c and c["dots"], c and c["stripes"], (hx, hy)),
                                               (tealish & flap, l and l.get("panel"), l and l.get("dots"), None, (dx, dy))):
        if not mat:
            continue
        base = np.zeros(px.shape[:2], bool)
        for y, x in zip(*np.nonzero(part)):
            i = int(np.argmin([np.abs(px[y, x, :3].astype(int) - t).sum() for t in TEAL]))
            px[y, x] = col(mat, i)
            base[y, x] = i <= 1
        if stripes:
            px[base & ((yy - ay) % 3 == 1)] = col(stripes, 1)
        if dots:
            px[base & (((xx - ax) + 2 * (yy - ay)) % 5 == 0) & ((yy - ay) % 2 == 0)] = col(dots, 0)
    if c and c["trim"]:                         # the top's upper edge: the two rows under its outline
        part = tealish & ~flap
        top = int(np.nonzero(part.any(axis=1))[0].min())
        for x in np.nonzero(part.any(axis=0))[0]:
            y = int(np.nonzero(part[:, x])[0].min())
            if y > top + 1:     # sleeveless: only the flat top edge is a hem; the shoulder curve and where the arm cuts across get no fur
                continue
            for k in (1, 2):
                if part[y + k, x]:
                    px[y + k, x] = col(c["trim"], 1 if k == 1 else 2)
    if l and l["kind"] == "panel":
        mustard = is_mat(px, "mustard")
        if l["hem"] != "mustard":
            hem = mustard & grow(grow(masks["flap"])) & (yy >= 100 + dy)
            if l["hem"]:
                to_mat(px, hem, "mustard", l["hem"])
        if not l["belt"]:
            return
        belt = is_mat(px, "leather") & grow(masks["belt"]) & ~masks["pouch"] & ~grow(masks["near_arm"])
        if l["belt"] != "leather":
            to_mat(px, belt, "leather", l["belt"])
        if l["stripes"]:
            px[belt & ~is_mat(px, l["belt"], (3,)) & ((xx - dx) % 4 < 2)] = col(l["stripes"], 1)
        bk = mustard & grow(masks["buckle"]) & (yy < 96 + dy)
        if l["buckle"] == "heart":
            if not bk.any():                                  # (hidden in this frame)
                return
            ys, xs = np.nonzero(bk)
            px[bk] = col("xmas", 3)                           # the buckle's own shape becomes the heart's outline...
            t = Canvas()                                      # ...and the heart sits in the middle of it
            heart(t, (int(xs.min()) + int(xs.max()) - len(HEART[0]) + 1) // 2, (int(ys.min()) + int(ys.max()) - len(HEART) + 1) // 2)
            m = (t.px[..., 3] > 0) & (px[..., 3] > 0)
            px[m] = t.px[m]
        elif l["buckle"] and l["buckle"] != "mustard":
            to_mat(px, bk, "mustard", l["buckle"])


def moved(mask, d):
    return lb.shift(mask, int(d[0]), int(d[1]))


def tail_spot(info, t=0.8):
    """A point on the tail's upper edge, t of the way from its root to its tip."""
    m = info.masks["tail"]
    xs = np.nonzero(m.any(axis=0))[0]
    x = int(round(xs.min() + t * (xs.max() - xs.min())))
    ys = np.nonzero(m[:, x])[0]
    return x, int(ys.min())


def side_hat_santa(cv, info):
    cv.paint(poly((28, 34), (31, 28), (37, 25), (44, 26), (50, 30), (52, 35), (49, 33), (45, 31), (42, 33.5)), "xmas")
    cv.px[line([(36, 28.5), (42, 28), (47, 30)])] = col("xmas", 2)
    cv.paint(poly((26.5, 34.5), (41, 32.5), (41.5, 35.5), (27, 37.5)), "fur")
    cv.paint(ell(49.5, 33.5, 54.5, 38.5), "fur")


def side_hat_witch(cv, info):
    t = Canvas()
    t.paint(ell(18.5, 33.5, 52.5, 38.6), "black")
    t.px[line([(22, 37), (30, 38), (42, 38), (49, 37)])] = col("black", 0)
    t.paint(poly((27.5, 35.5), (42.5, 35.5), (40.5, 28), (40, 23), (43, 20.5), (47, 23.5), (45.5, 25.5), (42.5, 23.5), (37.5, 17.5),
                  (34, 18), (30.5, 27)), "black")
    t.px[line([(38, 24), (41.5, 23)])] = col("black", 3)
    t.paint(poly((28, 32.5), (42, 32.5), (42.5, 35.5), (27.5, 35.5)), "purple", outline=False, rim=1)
    t.paint(rect(30, 32, 33, 35.5), "mustard", shade=False)
    put(t, [(31, 33), (32, 33), (31, 34), (32, 34)], "purple", 3)
    put(t, [(34, 26), (35, 25), (35, 26)], "orange")
    t.px[:] = np.roll(t.px, -2, axis=0)             # clear of her brow
    cv.blit(t)


def side_beach_head(cv, info):
    cv.paint(rect(28.5, 35.5, 34.5, 37.5), "black", rim=1)
    put(cv, [(30, 36), (31, 36)], "aqua", 0)
    cv.px[line([(35.5, 37), (42, 38)])] = col("black", 3)
    if not info.pouch:                # the flower is by her left horn: seen only from her left side
        flower(cv, 42, 41, "pink")


def side_ears(cv, info):
    """In profile the band is seen almost edge-on, over the skull behind her eye; the ears stand on it, one behind the other."""
    bunny_band(cv, (27.0, 42.0, 35.5), ((33.5, "silver", -1, 0.2, 1.5), (36.0, "fur", -1, 0.36, 2.5)), near_from=35,
               head=getattr(info, "head", None))


def side_wreath(cv, info):
    cv.paint(poly((25.5, 37), (30, 35.5), (40, 34.5), (46, 36), (46, 38.4), (40, 37), (30, 38), (25.5, 39.4)), "leaf")
    put(cv, [(28, 36), (34, 35), (42, 35)], "leaf", 0)
    for x, y, m in ((28, 38, "fur"), (32, 36, "pink"), (36, 36, "butter"), (40, 36, "ice"), (44, 37, "fur")):
        small_flower(cv, x, y, m, "orange" if m != "butter" else "fur")


def side_patch(cv, info):
    if not info.pouch:                # the patch is on her left eye: seen only from her left side
        cv.paint(poly((29.5, 41.5), (36, 43.5), (36, 46), (33.5, 48), (30, 47)), "black", rim=1)     # hung from the string
        cv.px[line([(27, 40), (29, 41)])] = col("black", 3)
        cv.px[line([(36, 43), (40, 45), (43, 46)])] = col("black", 3)           # falling to the back, under the horn
    else:
        cv.px[line([(28, 39), (32, 38), (37, 40), (43, 45)])] = col("black", 3)   # the string alone


def side_tricorn(cv, info):
    cv.paint(poly((29, 35), (40, 35), (39, 29.5), (30, 29.5)), "black")
    cv.paint(poly((17, 36.5), (25, 32.5), (32, 34.5), (40, 31.5), (49, 30.5), (52, 34.5), (44, 38), (30, 38)), "black")
    cv.px[line([(18, 36.5), (25, 33.5), (32, 35.5), (40, 32.5), (49, 31.5), (51, 34.5)])] = col("mustard")


def side_pirate_head(cv, info):
    side_patch(cv, info)
    side_tricorn(cv, info)


def side_fools(cv, info):
    ink = col("black", 3)
    cv.px[ell(25.5, 38, 36.5, 49) & ~ell(26.5, 39, 35.5, 48)] = ink
    cv.px[line([(37, 43), (45, 43)])] = ink
    cv.px[line([(27, 38), (34, 38)], 2)] = ink
    cv.paint(poly((16.5, 43), (22, 42.5), (23, 46), (17.5, 46.5)), "pink")
    cv.paint(poly((16.5, 48.5), (27, 48), (29.5, 51), (24, 53), (17.5, 51.5)), "black")


def side_earmuffs(cv, info):
    cv.px[line([(41.5, 43), (41, 38), (40, 35)], 2)] = col("ice", 2)
    cv.paint(ell(37.5, 41, 45.5, 49.5), "fur")
    put(cv, [(41, 44), (42, 46), (40, 46)], "ice", 1)


def side_hood(mat):
    def go(cv, info):
        m = poly((30, 36), (36, 33), (42, 30.5), (48, 28), (51.5, 29.5), (49, 33), (50.5, 40), (50.5, 50), (48.5, 58), (45, 61.5),
                 (38, 61), (40, 54), (39.5, 47), (38, 41), (34.5, 38))
        cv.paint(m, mat)
        cv.px[line([(42, 31.5), (47, 30)])] = col(mat, 2)
        cv.px[line([(46, 36), (47, 52)])] = col(mat, 2)
        cv.px[line([(31, 36.5), (34.5, 38.5), (38, 41.5), (39.5, 47), (40, 54), (38.5, 60)]) & m] = col(mat, 0)
    return go


def side_capelet(mat, clasp="mustard"):
    def go(cv, info):
        t = Canvas()
        t.paint(poly((36.5, 58.5), (45, 57.5), (49, 62), (48.5, 68.5), (41, 70), (35, 66.5)), mat)
        t.px[line([(44, 60), (45, 67)])] = col(mat, 2)
        t.paint(ell(35, 59.5, 38, 62.5), clasp)
        t.px[:] = np.roll(t.px, (info.sd[1], info.sd[0]), axis=(0, 1))
        cv.blit(t)
    return go


def side_cloak(mat, hem=110, jag=False, reach=0.5, fall=9):
    """Hanging down her back, then lying on her tail and following it halfway out; her near arm is in front. `reach` = how far
    along the tail, `fall` = how far it hangs below the tail's top edge at its end. A pose whose tail does not stick out far
    enough for that (tucked behind her) gets the straight hang down to row `hem`."""
    def go(cv, info):
        dx, dy = info.sd
        tail = info.masks["tail"]
        cols = np.nonzero(tail.any(axis=0))[0]
        top = lambda x: int(np.nonzero(tail[:, x])[0].min()) - 2
        end = int(55 + dx + reach * (cols.max() - 55 - dx)) if len(cols) else 0
        run = [x for x in range(54 + dx, end + 1, 3) if x in cols]
        if end in cols and end >= 58 + dx:
            if not run or run[-1] != end:
                run.append(end)
            ex, ey = end, top(end)
            low = ey + fall
            if jag:
                edge = [(ex, low + 1), (ex - 3, low - 6), (ex - 5, low - 1), (ex - 8, low - 9), (ex - 10, low - 5), (ex - 12, low - 11)]
            else:
                edge = [(ex - 1, low), (ex - 4, low - 3), (ex - 6, low - 1), (ex - 10, low - 6)]
            m = poly(*([(43 + dx, 58 + dy), (49 + dx, 60 + dy), (52 + dx, 73 + dy), (52 + dx, 84 + dy)] + [(x, top(x)) for x in run]
                       + edge + [(50 + dx, 101), (45 + dx, 99), (43 + dx, 87 + dy), (42 + dx, 70 + dy)]))
            fold = line([(50 + dx, 70 + dy), (53 + dx, 90), (ex - 6, ey + 1)])
        else:
            z = hem - (4 if jag else 0)
            m = moved(poly((43, 58), (49, 60), (53, 78), (57.5, hem - 2), (54, z), (51, hem), (48.5, z), (47, hem - 3), (46.5, 98),
                           (43.5, 87), (42, 70)), info.sd)
            fold = moved(line([(52, 80), (54.5, hem - 6)]), info.sd)
        L = info.masks
        arm = grow(L["near_arm"])                                 # its front edge is the polygon's own: no cut-outs along the legs
        m &= ~arm
        for y in np.nonzero(arm.any(axis=1))[0]:                  # and no scraps of it showing on her front side of the arm
            m[y, :np.nonzero(arm[y])[0][0]] = False
        if "pouch_at" in L:                                   # (the turn poses have no such mask)
            m &= ~L["pouch_at"]
        m[:max(0, dy + 58)] = False
        cv.paint(m, mat)
        cv.px[fold & m] = col(mat, 2)
    return go


def side_scarf(mat, stripes):
    def go(cv, info):
        t = Canvas()
        tl = poly((45, 59), (48.5, 58.5), (49.5, 70), (46, 70.5))
        t.paint(tl, mat)
        pattern(t, tl, stripes, lambda x, y: y % 3 == 0)
        w = poly((35.5, 56.5), (46, 54.5), (47.5, 59), (37, 61.5))
        t.paint(w, mat)
        pattern(t, w, stripes, lambda x, y: x % 3 == 0)
        t.px[:] = np.roll(t.px, (info.sd[1], info.sd[0]), axis=(0, 1))
        cv.blit(t)
    return go


def side_neck(fn):
    """A small thing at the neck, drawn at the base frame's place and moved with the shoulders."""
    def go(cv, info):
        t = Canvas()
        fn(t)
        t.px[:] = np.roll(t.px, (info.sd[1], info.sd[0]), axis=(0, 1))
        cv.blit(t)
    return go


def _side_garland(t):
    """In profile one band from the back of her neck to her chest; in the turn poses nearly there, still a sag."""
    if TURN_DEG is not None and TURN_DEG < 70.0:
        _garland_loop(t, [fit for deg, fit in GARLAND_TURNED_FAR if TURN_DEG >= deg][-1])
    else:
        _garland_line(t, [(43, 60), (41, 62), (38, 63), (35, 64), (33, 64)])


def _side_collar(t):
    t.paint(poly((36, 57.5), (46.5, 56), (47.5, 60), (37.5, 62)), "purple")
    t.paint(ell(35, 59, 38, 62), "orange")


def _arm_back(cv, info):
    m = grow(info.masks["near_arm"]) & (info.base[..., 3] > 0)
    cv.px[m] = info.base[m]


def side_skirt(cv, info):
    d = (0, info.sd[1])
    m = moved(poly((32, 86), (50, 84), (55, 100.5), (27.5, 101)), d)
    cv.paint(m, "xmas")
    cv.px[moved(line([(44, 89), (47, 98)]), d)] = col("xmas", 2)
    cv.paint(m & moved(box(0, 99, W, 102), d), "fur", outline=False, rim=1)
    cv.paint(moved(poly((32, 85), (50, 83), (50.5, 86), (32, 88)), d), "black")
    cv.paint(moved(rect(32.5, 84.5, 35.5, 88.5), d), "mustard")
    _arm_back(cv, info)


def side_sarong(cv, info):
    d = (0, info.sd[1])
    m = moved(poly((32, 86), (50, 84), (54, 96), (29, 103)), d)
    cv.paint(m, "fur")
    pattern(cv, m, "coral", lambda x, y: (x * 3 + y * 5) % 11 == 0, tone=0)
    cv.px[moved(line([(29, 103), (54, 96)]), d)] = col("aqua", 1)
    if not info.pouch:                # the knot is on her left hip
        cv.paint(moved(ell(40, 84, 44.5, 88.5), d), "fur")
        cv.paint(moved(poly((41, 88), (43.5, 88), (44.5, 95), (42, 94)), d), "fur")
    _arm_back(cv, info)


LEGWEAR = (1, 18.0)     # where it starts and ends along the leg, in pixels from the knee (the hock is at lily_side.LS = 13.5)


def along_leg(joints):
    """For every pixel: how far down the leg it is, in pixels from the knee along the shin and then the foot, or -1 where
    it is not beside either bone. Cloth measured this way bends, lifts and swings with the leg."""
    import math
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    best, down, start = np.full((H, W), 1e9), np.full((H, W), -1.0), 0.0
    for a, b in zip(joints[1:], joints[2:]):            # shin, foot (the thigh wears nothing)
        dx, dy = b[0] - a[0], b[1] - a[1]
        long = math.hypot(dx, dy)
        t = np.clip(((xx - a[0]) * dx + (yy - a[1]) * dy) / (long * long), 0.0, 1.0)
        dist = np.hypot(xx - a[0] - t * dx, yy - a[1] - t * dy)
        near = (dist < best) & (dist <= 6.0)
        best[near] = dist[near]
        down[near] = start + t[near] * long
        start += long
    return down


def side_legs(a, b=None, stripes=None):
    """Stockings (two colours in bands) or leg warmers (one cloth, thin stripes) on the lower legs. In profile they follow
    each leg's bones; the turn poses stand still and use fixed rows."""
    def go(cv, info):
        near, far = info.masks["near_leg"], info.masks["far_leg"]
        if getattr(info, "legs", None):
            skin = (cv.px == info.base).all(axis=-1)            # not what was put over the legs (a cloak)
            far = far & ~grow(near)     # nor the near leg's outline
            for part in ("tail", "flap", "pouch"):              # in front of the far leg
                far &= ~info.masks[part]
            legs, down = np.zeros((H, W), bool), np.zeros((H, W))
            for mask, joints in ((near & ~info.masks["near_arm"], info.legs[0]), (far, info.legs[1])):
                d = along_leg(joints)
                m = mask & skin & (d >= LEGWEAR[0]) & (d <= LEGWEAR[1])
                legs |= m
                down[m] = d[m] - LEGWEAR[0]
        else:
            legs = (near | far) & box(0, info.shins[0], W, info.shins[1])
            down = np.mgrid[0:H, 0:W][0] - info.shins[0]
        band = down.astype(int)
        if b:
            retint(cv.px, legs, a, only=lambda x, y: (band[y, x] // 2) % 2 == 0)
            retint(cv.px, legs, b, only=lambda x, y: (band[y, x] // 2) % 2 == 1)
        else:
            done = retint(cv.px, legs, a)
            if stripes:
                cv.px[done & (band % 4 == 2) & ~is_mat(cv.px, a, (3,))] = col(stripes, 1)
                cv.px[done & (band == 0)] = col(a, 2)            # a rolled cuff at the top
    return go


def side_mittens(mat):
    def go(cv, info):
        import math
        if info.joints is None:       # the turn poses: the wrists, straight down
            spots = [("near", info.wrists[0][0], info.wrists[0][1] + 3.0), ("far", info.wrists[1][0], info.wrists[1][1] + 3.0)]
        else:
            spots = []
            for name in ("near", "far"):
                _, _, wr, ang = info.joints[name]
                spots.append((name, wr[0] - 4.0 * math.sin(ang), wr[1] + 4.0 * math.cos(ang)))
        for name, cx, cy in spots:
            m = info.masks[name + "_arm"] & ell(cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5)
            if name == "far" and info.joints is not None:     # in profile her body is in front of the far hand
                for part in ("torso", "bust", "near_leg", "tail", "flap", "pouch", "near_arm"):
                    m &= ~info.masks[part]
            retint(cv.px, m, mat)
    return go


def side_rosette(cv, info):
    if info.pouch:                    # pinned to her right side
        t = Canvas()
        rosette(t, 32, 70)
        t.px[:] = np.roll(t.px, (info.sd[1], info.sd[0]), axis=(0, 1))
        cv.blit(t)
        _arm_back(cv, info)           # pinned to her chest: the arm swings in front of it


def side_tail(kind, mat="pink"):
    def go(cv, info):
        x, y = tail_spot(info)
        if kind == "bell":
            cv.paint(rect(x - 2, y - 1, x + 2, y), "xmas", shade=False)
            cv.paint(ell(x - 2, y + 5, x + 2, y + 9), "mustard")
        else:
            bow(cv, x, y - 2, mat)
    return go


def both(*fns):
    def go(cv, info):
        for f in fns:
            f(cv, info)
    return go


SIDE = {    # outfit: what is drawn over the frame (round the hips, on the body, on the head)
    "christmas": dict(loin=side_skirt, body=side_tail("bell"), head=side_hat_santa),
    "halloween": dict(body=both(side_cloak("purple", 112, jag=True), side_legs("purple", "black"), side_neck(_side_collar)),
                      head=side_hat_witch),
    "beach": dict(loin=side_sarong, head=side_beach_head),
    "new_year": dict(body=side_neck(_side_garland),
                     head=lambda cv, info: party_hat(cv, "navy", "silver", "mustard", tilt=2, cx=35.5, by=37.5, rise=0.2)),
    "valentine": dict(body=side_tail("bow", "pink")),
    "easter": dict(head=side_ears),
    "midsummer": dict(head=side_wreath),
    "autumn": dict(body=side_scarf("mustard", "rust")),
    "pirate": dict(head=side_pirate_head),
    "april_fools": dict(head=side_fools),
    "frost": dict(body=both(side_legs("fur", stripes="ice"), side_mittens("ice"), side_scarf("ice", "fur")), head=side_earmuffs),
    "rain": dict(body=both(side_cloak("forest", 110), side_capelet("forest")), head=side_hood("forest")),
    "birthday": dict(body=both(side_tail("bow", "aqua"), side_rosette),
                     head=lambda cv, info: party_hat(cv, "pink", "butter", "aqua", tilt=1, streamers=("aqua", "butter"), cx=35.5, by=37.5, rise=0.2)),
}
SIDE_SHINS = (108, 119)                 # the rows of the lower legs in profile and in the turn poses


def wear_side(px, masks, draws):
    """A finished (lit) side-view frame wearing the active outfit. draws = what lily_side drew for it (a crouch is two
    drawings joined at the hips: the upper body of the first, lowered to the second's shoulders)."""
    S = ACTIVE["side"] or {}
    first, last = draws[0], draws[-1]
    drop = int(round(last["shoulder"][1] - first["shoulder"][1]))
    info = Ctx()
    info.hd = (first["origin"][0] - SIDE_HEAD0[0], first["origin"][1] - SIDE_HEAD0[1] + drop)
    if lb.APPROVED:
        import lily_heads
        info.hd = (info.hd[0] + lily_heads.SIDE_SHIFT[0], info.hd[1] + lily_heads.SIDE_SHIFT[1])
    info.sd = (int(round(last["shoulder"][0] - SIDE_SH0[0])), int(round(last["shoulder"][1] - SIDE_SH0[1])))
    info.masks, info.joints, info.pouch = masks, last["joints"], last["pouch"]
    info.shins, info.legs = SIDE_SHINS, last["legs"]
    px = px.copy()
    side_clothes(px, masks, info)
    info.base = px.copy()
    info.head = np.roll(px, (-info.hd[1], -info.hd[0]), axis=(0, 1))        # the frame in the head pieces' own pixels
    cv = Canvas()
    m = px[..., 3] > 0
    cv.px[m] = px[m]
    for fn in (S.get("loin"), S.get("body")):
        if fn:
            fn(cv, info)
    if S.get("head"):
        t = Canvas()
        S["head"](t, info)
        nod(t.px, first["tilt"])
        t.px[:] = np.roll(t.px, (info.hd[1], info.hd[0]), axis=(0, 1))
        hidden = getattr(info, "outside", None)
        if hidden is not None:                              # armour closed over her horns and spines
            k = np.zeros_like(t.px)
            k[hidden] = 255
            nod(k, first["tilt"])
            cv.px[np.roll(k[..., 3] > 0, (info.hd[1], info.hd[0]), axis=(0, 1))] = 0
        cv.blit(t)
    return cv.px


# ------------------------------------------------------------------------------- the turn poses
# Eight poses between front and side. The body's clothes are drawn by lily_tq itself from the outfit's data (tq.WEAR): the
# top, belt, buckle, panel, skirt or sarong follow the turning body. Loose things come from the front view up to
# TURN_SPLIT degrees and from the side view beyond it. The head changes in steps (FRONT, H20, H2, H60), so what she wears
# on it is drawn for each of those heads (TQ_HEAD), in the pixels of the pose the head was drawn at (lily_tq_head.PATCH_TURN)
# and moved with the head by whole pixels. The right turn is drawn mirrored (her right side near): there everything that
# has a side (eyepatch, flower, the flop of a hat) is put on the other side, so it is right after the mirroring.
TURN_SPLIT = 45.0
TURN_NECK = {    # the front view's pieces at the neck and chest, for the poses that still face us (painters in front-view pixels)
    "halloween": lambda cv: cape_collar(cv, "purple", "orange"),
    "new_year": garland,
    "autumn": lambda cv: scarf(cv, "mustard", "rust"),
    "frost": lambda cv: scarf(cv, "ice", "fur", tail_left=False),
    "rain": lambda cv: rain_capelet(cv, "forest"),
    "birthday": lambda cv: rosette(cv, 28, 70),
}
TURN_BODY = {    # and what is repainted on the pose itself while it faces us
    "halloween": [side_legs("purple", "black")], "frost": [side_legs("fur", stripes="ice"), side_mittens("ice")],
    "christmas": [side_tail("bell")], "valentine": [side_tail("bow", "pink")], "birthday": [side_tail("bow", "aqua")],
}


def head_shift(head):
    """Whole pixels a turned head is from where it (and its pieces) were drawn."""
    import math
    import lily_tq as tq
    import lily_tq_head as th
    href = tq.AXIS - 5.0 * math.sin(math.radians(th.PATCH_TURN[head]))
    return int(round(tq.px(0.0, 5.0) - href))


def from_front(fn, dx, dy, clear=None, flip=True):
    """A front-view head piece on a turned head: moved (dx, dy), mirrored for the right turn. clear: rows above this one
    (in the front view's pixels) show nothing of the head beside the piece (horns under a hat)."""
    def go(cv, ctx):
        t = Canvas()
        c = Ctx()
        c.head, c.pouch = np.zeros_like(t.px), ctx.pouch
        fn(t, c)
        if flip and ctx.pouch:
            t.px[:] = t.px[:, ::-1]
        t.px[:] = np.roll(t.px, (dy, dx), axis=(0, 1))
        cv.blit(t)
        if clear is not None:
            ctx.clear = clear + dy
    return go


def from_side(fn, dx, dy, clear=None):
    def go(cv, ctx):
        t = Canvas()
        fn(t, ctx)
        t.px[:] = np.roll(t.px, (dy, dx), axis=(0, 1))
        cv.blit(t)
        if clear is not None:
            ctx.clear = clear + dy
    return go


def pick(left, right):
    """One painter for the left turn, another for the right turn (drawn before the mirroring)."""
    return lambda cv, ctx: (right if ctx.pouch else left)(cv, ctx)


def seq(*fns):
    def go(cv, ctx):
        for f in fns:
            f(cv, ctx)
    return go


def _sq(x, c0, c1, kl, kr):
    return c1 + (x - c0) * (kl if x < c0 else kr)


def tq_hood_back(mat, c1, kl, kr):
    """The hood behind a turned head: the front view's hood, narrower on the side she turns to, deeper behind her."""
    def go(cv, ctx):
        pts = [(25, 58), (21.5, 51), (20, 42), (21.5, 35), (26, 31), (31, 29.5), (36, 26), (41, 24), (44, 25.5), (43, 29), (45, 31),
               (49.5, 35), (51, 42), (49.5, 51), (46, 58)]
        m = poly(*[(_sq(x, 35.5, c1, kl, kr), y - 1) for x, y in pts])
        lined(cv, m, mat)
    return go


def tq_hood_neck(mat, pts):
    """The hood's lining where it shows behind her neck, in a pose so far turned that the rest of the inside is hidden."""
    def go(cv, ctx):
        lined(cv, poly(*pts), mat)
    return go


def tq_hood_leaf(mat, dx=0):
    """The hood's outside at 60 degrees: the other views' leaf outline (the point, the round belly, tucked in underneath),
    reaching forward over her crown, with the same lit rim round the opening."""
    outer_pts = ((31, 37), (31.5, 33), (34, 30), (39, 27), (44, 23), (47, 24.5), (46, 28), (48, 30), (51.5, 34), (53, 41),
                 (53.3, 45), (52, 50), (49, 54), (45.5, 57), (39, 56.5))
    opening_pts = ((39, 56.5), (41.5, 52), (42.8, 47), (42.2, 42), (40, 38.5), (36, 36.5), (31, 37))

    outer_pts, opening_pts = (tuple((x + dx, y) for x, y in pts) for pts in (outer_pts, opening_pts))

    def go(cv, ctx):
        yy, xx = np.mgrid[0:H, 0:W]
        m = poly(*(outer_pts + opening_pts[1:-1]))
        cv.paint(m, mat)
        inside = m & ~grow(~m)
        cv.px[line(list(opening_pts)) | (grow(grow(~m)) & inside & grow(line(list(opening_pts))))] = col(mat, 0)
        cv.px[~m & line(list(opening_pts))] = 0                                             # nothing over her face
        cv.px[line([(44 + dx, 25.5), (46.5 + dx, 24.5)]) & inside] = col(mat, 2)                      # the fold of the point
        cv.px[line([(48 + dx, 40), (49.5 + dx, 45), (47.5 + dx, 52)]) & inside] = col(mat, 2)             # the fold down the side
        ctx.clear = 37
        ctx.outside = ~grow(m) & (yy < 53) & (xx > 42 + dx)                                 # no cheek spine behind her
    return go


def tq_hood_over(mat, pts, folds=(), clear=None):
    """The hood's outside, over the back of a turned head."""
    def go(cv, ctx):
        ctx.clear = clear
        m = poly(*pts)
        cv.paint(m, mat)
        for f in folds:
            cv.px[line(list(f)) & m & ~grow(~m)] = col(mat, 2)
    return go


def _patch(patch, *straps):
    return lambda cv, ctx: eyepatch(cv, patch, straps)


def _far_patch(patch, *straps):
    """A patch on the far eye: the muzzle stands in front of that eye, so the patch ends where the eye does, column by
    column, and never runs out past the side of her face."""
    def go(cv, ctx):
        before = cv.px.copy()
        eyepatch(cv, patch, ())
        head = ctx.head if ctx.head is not None else before
        r, g, b, a = (head[..., i].astype(int) for i in range(4))
        eye = (a > 0) & (((g > r + 50) | ((r > 220) & (g > 200) & (b > 190))) | ((r < 60) & (g < 30) & (b < 30)))
        xs, ys = [p[0] for p in patch], [p[1] for p in patch]
        rows = np.arange(cv.px.shape[0])
        last = None                                              # the lowest row of the eye column just passed
        for x in range(int(min(xs)) - 1, int(max(xs)) + 3):
            found = rows[eye[:, x] & (rows >= min(ys) - 1) & (rows <= max(ys) + 1)] if x <= max(xs) else rows[:0]
            if found.size:
                low = last = found.max()
            elif last is not None:
                low, last = last, None                           # one column past the eye: the patch's inner edge
            else:
                cv.px[int(min(ys)) - 1:, x] = before[int(min(ys)) - 1:, x]   # outside the face: nothing to cover
                continue
            cv.px[low + 1:, x] = before[low + 1:, x]                  # the muzzle stays in front
            if (cv.px[low, x] != before[low, x]).any():
                cv.px[low, x] = col("black", 3)                       # its own dark edge along the cut
        for st in straps:
            cv.px[line(list(st))] = col("black", 3)
    return go


# the patch on her left eye per turned head, fitted to where that eye is drawn; the second of each pair is for the right
# turn, drawn mirrored, where her left eye is the other one (at 60 degrees only its far sliver)
PATCH_TQ = {      # the string lies just over her other eye and round the side of her head, in the crease under the horn
    "H20": pick(_patch(((35.5, 39), (43, 39), (43.5, 43.5), (40.5, 46), (36, 45)),
                       ((36, 39), (33, 37), (29, 37), (27, 38), (26, 40)), ((43, 40), (45, 40), (47, 42))),
                _far_patch(((27, 40), (32, 40), (32, 43.5), (30, 45.5), (27.5, 44.5)),
                           ((32, 39), (35, 37), (41, 37), (44, 39), (46, 41)))),
    "H2": pick(_patch(((34.5, 39), (41, 39), (41.5, 43.5), (38.5, 46), (35, 45)),
                      ((35, 39), (32, 37), (29, 38), (27, 40)), ((41, 40), (44, 40), (46, 42))),
               _far_patch(((27.5, 40), (31.5, 40), (31.5, 43.5), (30, 45.5), (28, 44.5)),
                          ((31, 39), (34, 37), (39, 37), (43, 39), (46, 42)))),
    "H60": pick(_patch(((31.5, 40), (37.5, 40), (37.5, 43.5), (35.5, 45.5), (32, 45)),
                       ((32, 40), (29, 38), (27, 39)), ((37, 40), (40, 40), (43, 42))),
                _far_patch(((26.5, 39.5), (30.5, 39.5), (30.5, 43), (28, 44.5), (26.5, 43)),
                           ((30, 39), (33, 37), (37, 37), (40, 39), (43, 41)))),
}


def _flower(x, y):
    return lambda cv, ctx: flower(cv, x, y, "pink")


def _band(span, far, near, near_from=None, far_rows=None):
    """far, near: (x, back, flop) of the ear on the far and on the near side of a turned head."""
    return lambda cv, ctx: bunny_band(cv, span, ((far[0], "silver", 1, far[1], far[2]), (near[0], "fur", -1, near[1], near[2])),
                                      near_from=near_from, head=ctx.head, far_rows=far_rows)


def _party(a, b, pom, streamers, cx, by):
    return lambda cv, ctx: party_hat(cv, a, b, pom, tilt=(-1 if ctx.pouch else 1), streamers=streamers, cx=cx, by=by)


def _fools(**kw):
    return lambda cv, ctx: moustache_glasses(cv, **kw)


def _muffs(arc, muffs):
    return lambda cv, ctx: earmuffs(cv, ctx, arc, muffs)


def _shades(lenses, y, ends):
    return lambda cv, ctx: sunglasses(cv, ctx, lenses, y, ends)


_witch = lambda b: (lambda cv, ctx: witch_hat(cv, ctx, (65 - b) if ctx.pouch else b))
_tri = lambda b: (lambda cv, ctx: tricorn(cv, ctx, -b if ctx.pouch else b))
_F60 = dict(rings=((34.5, 44),), arms=((45, 42), (46, 41), (47, 41)), brows=((36, 42),),
            nose=((22.5, 43.5), (28, 43), (29, 46.5), (23.5, 47)), tash=(((23, 48.5), (32, 48), (35, 51), (30, 53), (24, 51.5)),))
TQ_HEAD = {      # outfit: head: (behind the head, over the head)
    "christmas": {"H20": (None, from_front(santa_hat, 1, -1)), "H2": (None, from_front(santa_hat, 2, -1)),
                  "H60": (None, from_side(side_hat_santa, 5, -3))},
    "halloween": {"H20": (None, from_front(_witch(31), 1, -1, clear=34)), "H2": (None, from_front(_witch(29), 2, -1, clear=34)),
                  "H60": (None, from_side(side_hat_witch, 4, 0, clear=34))},
    "beach": {"H20": (None, seq(_shades(((28, 33), (36, 42)), 32, (26, 44)), pick(_flower(47, 35), _flower(26, 36)))),
              "H2": (None, seq(_shades(((30, 34), (37, 43)), 32, (None, 45)), pick(_flower(46, 36), _flower(29, 35)))),
              "H60": (None, seq(_shades(((33, 39),), 33, (None,)),
                                lambda cv, ctx: cv.px.__setitem__(line([(40, 35), (46, 36)]), col("black", 3)),
                                pick(_flower(46, 39), lambda cv, ctx: None)))},
    "new_year": {h: (None, _party("navy", "silver", "mustard", None, cx, by))
                 for h, (cx, by) in (("H20", (34.5, 35.5)), ("H2", (35.5, 35.5)), ("H60", (35.5, 35.5)))},
    "birthday": {h: (None, _party("pink", "butter", "aqua", ("aqua", "butter"), cx, by))
                 for h, (cx, by) in (("H20", (34.5, 35.5)), ("H2", (35.5, 35.5)), ("H60", (35.5, 35.5)))},
    "easter": {"H20": (None, _band((26.5, 49.5, 32.5), (32.0, -0.1, -0.5), (43.5, 0.22, 1.5), far_rows=7)),      # each span = that head's skull
               "H2": (None, _band((26.5, 48.0, 32.5), (33.5, 0.02, 0.5), (42.5, 0.32, 2.0), far_rows=4)),
               "H60": (None, _band((30.0, 47.5, 32.0), (38.0, 0.16, 1.0), (41.0, 0.38, 2.5), near_from=39))},
    "midsummer": {"H20": (None, from_front(wreath, 1, -1, flip=False)), "H2": (None, from_front(wreath, 2, -1, flip=False)),
                  "H60": (None, from_side(side_wreath, 3, -3))},
    "pirate": {"H20": (None, seq(PATCH_TQ["H20"], from_front(_tri(-3), 1, -1, clear=33))),
               "H2": (None, seq(PATCH_TQ["H2"], from_front(_tri(-5), 2, -1, clear=33))),
               "H60": (None, seq(PATCH_TQ["H60"], from_side(side_tricorn, 4, -1, clear=33)))},
    "april_fools": {"H20": (None, _fools(rings=((26, 33.5), (35.5, 44.5)), arms=((45, 41), (46, 40)), brows=((27, 33), (37, 44)),
                                         nose=((32.5, 45.5), (36.5, 45.5), (37.5, 48.5), (31.5, 48.5)),
                                         tash=(((34.5, 49.5), (30, 49.5), (27, 51), (26, 53.5), (30, 52.5), (34.5, 52.5)),
                                               ((34.5, 49.5), (39, 49.5), (42, 51), (43, 53.5), (39, 52.5), (34.5, 52.5))))),
                    "H2": (None, _fools(rings=((25.5, 31), (32.5, 42)), arms=((43, 41), (44, 40), (45, 40)), brows=((27, 30), (34, 41)),
                                        nose=((22.5, 44.5), (27, 44), (28, 47.5), (22.5, 48)),
                                        tash=(((25, 49.5), (21.5, 50.5), (21, 52.5), (25, 52)),
                                              ((25, 49.5), (30, 49.5), (34, 51), (35, 53.5), (30, 52.5), (25, 52))))),
                    "H60": (None, _fools(**_F60))},
    "frost": {"H20": (None, _muffs(((26, 40), (26.5, 36), (29, 33), (33, 31.5), (41, 31.5), (45, 33), (47.5, 36), (48, 40)),
                                   ((22.5, 38, 26.5, 44.5), (44.5, 37.5, 51, 45)))),
              "H2": (None, _muffs(((29, 39), (29.5, 35), (32, 32.5), (36, 31.5), (42, 32), (45, 34), (46.5, 38)), ((43.5, 38, 50, 45.5),))),
              "H60": (None, _muffs(((46.5, 41), (46, 36), (44, 32.5)), ((43, 39, 50, 47),)))},
    "rain": {"H20": hood("forest", c=36.5, kl=0.9, kr=1.1, oc=35.5, okl=0.96, okr=0.98, dy=-1),
             "H2": hood("forest", c=38.5, kl=0.85, kr=0.97, oc=34.5, okl=0.65, okr=0.87, dy=-1, wrap_from=36),
             "H60": (tq_hood_neck("forest", ((34, 48), (47, 48), (46.5, 51), (43, 55.5), (34, 56))), tq_hood_leaf("forest", -3))},
}


def wear_turn(px, head, pouch, masks, axis, degrees):
    import lily_tq as tq
    o = ACTIVE
    S = o["side"] or {}
    px = px.copy()
    global TURN_DEG
    TURN_DEG = degrees
    facing = degrees < TURN_SPLIT
    info = Ctx()
    info.masks, info.joints, info.pouch, info.base = masks, None, pouch, px.copy()
    info.sd, info.hd, info.shins, info.wrists = (int(round(axis - 42.0)), 0), (0, 0), SIDE_SHINS, tq.INFO["wrists"]
    bd = int(round(axis - 35.5))                    # the front view's body pieces, moved onto this pose's axis
    side = (lambda t: t.px[:, ::-1].copy()) if pouch else (lambda t: t.px)
    cv = Canvas()
    if facing and o["behind"]:
        t = Canvas()
        o["behind"](t)
        cv.px[:] = np.roll(side(t), bd, axis=1)
    back, over, hs = None, None, 0
    if head != "FRONT":
        back, over = (o["tq_head"] or {}).get(head, (None, None))
        hs = head_shift(head)
    ctx = Ctx()
    ctx.pouch, ctx.clear, ctx.head = pouch, None, np.roll(px, -hs, axis=1)
    if back:
        t = Canvas()
        back(t, ctx)
        t.px[:] = np.roll(t.px, hs, axis=1)
        cv.blit(t)
    m = px[..., 3] > 0
    cv.px[m] = px[m]
    if facing:
        if o["turn_neck"]:
            t = Canvas()
            o["turn_neck"](t)
            t.px[:] = np.roll(side(t), bd, axis=1)
            cv.blit(t)
        for fn in o["turn_body"] or []:
            fn(cv, info)
    elif S.get("body"):
        S["body"](cv, info)
    if over:
        t = Canvas()
        over(t, ctx)
        t.px[:] = np.roll(t.px, hs, axis=1)
        if ctx.clear is not None:                   # nothing of the head shows above the hat's rim beside the hat
            kill = m & (np.mgrid[0:H, 0:W][0] < ctx.clear) & ~(t.px[..., 3] > 0)
            if getattr(ctx, "outside", None) is not None:
                kill |= m & np.roll(ctx.outside, hs, axis=1)
            cv.px[kill] = 0
        cv.blit(t)
    TURN_DEG = None
    return cv.px


def wear_of(o):
    """The outfit's clothes as lily_tq draws them."""
    import lily_tq as tq
    w = dict(tq.OWN_WEAR)
    c, l = o["chest"], o["loin"]
    if c:
        w.update(top=c["mat"], trim=c["trim"], dots=c["dots"], stripes=c["stripes"], lace=False, clasp=c["clasp"], straps=c["straps"],
                 strap_tone=2)
    if l and l["kind"] == "panel":
        w.update(belt=l["belt"], belt_stripes=l["stripes"], panel=l["panel"], panel_dots=l["dots"], hem=l["hem"], buckle=l["buckle"])
    elif l and l["kind"] == "skirt":
        w.update(loin="skirt", panel=l["mat"], hem=l["hem"], belt=l["belt"], buckle=l["buckle"])
    elif l:
        w.update(loin="sarong", panel=l["mat"], panel_dots=l["dots"], hem="aqua")
    return w


class Ctx:
    pass


# ------------------------------------------------------------------------------- wearing an outfit
# activate(name) makes every drawing of her wear the outfit: lily_base2.draw_body and draw_head are wrapped, so the
# animation scripts (lily_anim, lily_sit, lily_faces) need no changes. Things follow what they are worn on: head pieces
# are painted on the head's own canvas (the caller moves the head), tail pieces follow the frame's tail, mittens its hands.
ACTIVE = None
MIRROR = False   # the head is being drawn for a frame that is mirrored afterwards
_OWN = {}
_OWN_SIDE = {}
_DRAWS = []      # what lily_side drew since the last lighting pass


def find(name):
    for o in OUTFITS:
        if o["name"] == name:
            return o
    import lily_items
    return lily_items.ITEMS[name]


def spec_of(o):
    """A whole outfit with what the other views wear filled in from their tables (an item brings its own, see lily_items)."""
    if "tq_head" in o:
        return o
    n = o["name"]
    return dict(o, side=SIDE.get(n), turn_neck=TURN_NECK.get(n), turn_body=TURN_BODY.get(n), tq_head=TQ_HEAD.get(n),
                mittens=ARM_MITTENS.get(n), wear=(True, True, True))


def activate(outfit):
    global ACTIVE
    deactivate()
    o = spec_of(find(outfit) if isinstance(outfit, str) else outfit)
    ACTIVE = o
    lily_wear.TOP, lily_wear.BOTTOM, lily_wear.POUCH = o["wear"]
    _OWN.update(draw_body=lb.draw_body, draw_head=lb.draw_head, paint_chest=lb.paint_chest, paint_loin=lb.paint_loin, draw_arm=lb.draw_arm)
    lb.draw_arm = _draw_arm
    import lily_bow
    lily_bow.DRESS = _dress_bow_arm
    own_front = o.get("own_front")          # the piece paints its front itself: the data is for the other views only
    if o["chest"]:
        lb.paint_chest = lambda cv, variant: None if own_front else paint_top(cv, o["chest"])
    if o["loin"]:
        lb.paint_loin = lambda cv, variant, body: None if own_front else paint_hips(cv, body, o["loin"])
    lb.draw_body, lb.draw_head = _draw_body, _draw_head
    import lily_side as ls
    import side_lighting as sl
    _OWN_SIDE.update(draw_side=ls.draw_side, light_pass=sl.light_pass)
    _DRAWS.clear()
    l = o["loin"]
    ls.LOIN = True if not l else l["kind"] == "panel" and (True if l["belt"] else "cloth")

    def draw_side(*args, **kw):
        cv = _OWN_SIDE["draw_side"](*args, **kw)
        _DRAWS.append(dict(origin=ls.LAST["tpl_origin"], shoulder=ls.JOINTS["near"][0], joints=dict(ls.JOINTS), pouch=ls.POUCH,
                           legs=ls.LAST["legs"], tilt=ls.LAST["tpl_tilt"]))
        return cv

    def light_pass(a, L, **kw):
        out = _OWN_SIDE["light_pass"](a, L, **kw)
        if _DRAWS:                              # a side-view frame (the turn poses light theirs too, see wear_turn)
            out = wear_side(out, L, list(_DRAWS))
            _DRAWS.clear()
        return out
    ls.draw_side, sl.light_pass = draw_side, light_pass
    import lily_tq as tq
    _OWN_SIDE["lit"] = tq.lit

    def lit(head="H2", pouch=False, tail_scale=1.0):
        global MIRROR
        MIRROR = pouch                          # (the front head of the first pose: its hat is put on mirrored)
        try:
            out = _OWN_SIDE["lit"](head, pouch, tail_scale)
        finally:
            MIRROR = False
        return wear_turn(out, head, pouch, {k: v for k, v in tq.LAST.items()}, tq.AXIS, tq.TURN)
    tq.lit = lit
    tq.WEAR = wear_of(o)
    return o


def deactivate():
    global ACTIVE
    import lily_bow
    lily_bow.DRESS = None
    for k, v in _OWN.items():
        setattr(lb, k, v)
    _OWN.clear()
    if _OWN_SIDE:
        import lily_side as ls
        import side_lighting as sl
        import lily_tq as tq
        ls.draw_side, sl.light_pass, tq.lit = _OWN_SIDE["draw_side"], _OWN_SIDE["light_pass"], _OWN_SIDE["lit"]
        ls.LOIN, tq.WEAR = True, dict(tq.OWN_WEAR)
        _OWN_SIDE.clear()
    ACTIVE = None
    lily_wear.TOP = lily_wear.BOTTOM = lily_wear.POUCH = True


def _draw_body(*args, **kw):
    import inspect
    o = ACTIVE
    own = _OWN["draw_body"]
    ba = inspect.signature(own).bind(*args, **kw)
    ba.apply_defaults()
    a = ba.arguments
    if o["arms_front"] and a["arms_front_from"] is None and a["legs_override"] is None:
        a["arms_front_from"] = 60
    body = own(**a)
    info = Ctx()
    info.tail = [(x, y + SH) for x, y in lb.cubic(*(a["tail_pts"] or lb.TAILS[a["tail_style"]]), n=30)]
    info.lift_l, info.lift_r = a["lift_l"], a["lift_r"]
    info.sit = a["legs_override"] is not None
    poses = a["arm_pose"] or lb.ARM_POSES[a["arms"]]
    info.poses = poses
    at = {k: lb.arm_parts(**poses[k], dy=SH) for k in ("L", "R")}     # on the canvas: a raised hand is above the grid's top
    hl, hr = at["L"]["hand"], mirror(at["R"]["hand"])
    if "L" in a["hide_arms"]:               # that arm is a separate part (the hanging rig): its hand is not on this drawing
        hl = np.zeros_like(hl)
    if "R" in a["hide_arms"]:
        hr = np.zeros_like(hr)
    info.hands = grow(grow(hl | hr))
    if info.sit and not a["hands_front"]:   # her flat hands beside her hips are drawn with her legs: gloves cover them too
        sitting = a["legs_override"]()
        flat = np.roll(sitting["hands"], SH, axis=0)
        info.hands |= flat | (grow(flat) & ~np.roll(sitting["mask"], SH, axis=0))       # with their outline, but none of her thighs
    ml = at["L"]["mask"] & ~hl           # her arms in this pose, without the hands, and the tail
    mr = mirror(at["R"]["mask"]) & ~hr
    ml = np.zeros_like(ml) if "L" in a["hide_arms"] else ml
    mr = np.zeros_like(mr) if "R" in a["hide_arms"] else mr
    info.arms = ml | mr
    tpath = lb.cubic(*(a["tail_pts"] or lb.TAILS[a["tail_style"]]), n=80)
    info.tail_whole = np.roll(lb.smooth_tube(tpath, 6.4, 1.4), SH, axis=0)
    info.tailm = info.tail_whole & box(49, 0, W, H)          # what shows of it beside her
    cv = Canvas()
    if o["behind"]:
        o["behind"](cv)
    cv.blit(body)
    if o["body"]:
        o["body"](cv, info)
        if info.sit and o["name"] in COVERS_LEGS:
            sitting = a["legs_override"]()
            seat = np.roll(sitting["mask"] & ~sitting["hands"], SH, axis=0)
            if a["arms_front_from"] is not None:        # her arms are in front of her thighs
                seat &= ~(info.arms | info.hands)
            sit_cover(cv, body, seat, grow(info.arms | info.hands))
    return cv


# Trousers and the like are drawn for standing legs; sitting, her thighs spread far wider. What they cover of her is
# carried out to the edges of the sitting legs, row by row, so hems and belts stay at their heights.
COVERS_LEGS = {"ripped_shorts", "running_shorts", "ranger_trousers", "plate_faulds", "miner_dungarees", "chef_trousers",
               "explorer_shorts", "smith_trousers", "belted_shorts", "brawler_trousers", "angler_waders", "scrounger_shorts"}


def sit_cover(cv, body, seat, arms):
    edges = {}
    cloth = seat & (cv.px != body.px).any(-1)
    solid = body.px[..., 3] > 0
    for y in np.nonzero(cloth.any(1))[0]:
        for half in (np.arange(W) < 36, np.arange(W) >= 36):
            xs = np.nonzero(cloth[y] & half)[0]
            bare = np.nonzero(seat[y] & half & solid[y] & ~cloth[y])[0]
            if len(xs) < 3 or not len(bare):
                continue
            outer = xs[:8] if half[0] else xs[-8:]                      # the trouser's own colour, not an apron's
            colours, count = np.unique(cv.px[y, outer], axis=0, return_counts=True)
            fill = colours[count.argmax()]
            edge = edges[y, bool(half[0])] = np.array([*(fill[:3] * 0.6).astype(int), 255], np.uint8)
            for x in bare:
                if half[0] and x > xs.max() or not half[0] and x < xs.min():
                    continue                                            # between her legs: the body's own gap
                rim = x == 0 or x == W - 1 or not solid[y, x - 1] or not solid[y, x + 1]
                cv.px[y, x] = edge if rim else fill
            for x in xs:                                                # the old outline, now inside the cloth
                if (cv.px[y, x, :3] < fill[:3] * 0.7).all() and x > 0 and x < W - 1 and seat[y, x - 1] and seat[y, x + 1]:
                    cv.px[y, x] = fill
    now = seat & (cv.px != body.px).any(-1)                             # her red outline round what is cloth now
    red = (body.px[..., 0] < 125) & (body.px[..., 0] > 2 * body.px[..., 1].astype(int)) & solid
    beside = np.roll(now, 1, 1) | np.roll(now, -1, 1) | np.roll(now, 1, 0) | np.roll(now, -1, 0)
    for y, x in zip(*np.nonzero(red & beside & ~seat & ~arms & (cv.px == body.px).all(-1))):
        near = next((edges[k, x < 36] for k in (y, y - 1, y + 1) if (k, x < 36) in edges), None)
        if near is not None:
            cv.px[y, x] = near


ARM_MITTENS = {"frost": "ice"}      # outfits whose mittens also go on the separate arm parts of the hanging rig


def _draw_arm(pose, side="L", front=False):
    """An arm drawn as a part of its own (the hanging rig) wears what the outfit puts on her hands."""
    cv = _OWN["draw_arm"](pose, side, front)
    spec = arm_spec(ACTIVE)
    spec = spec.get(side, spec)                  # an arm may wear its own ("R": the viewer's right)
    if "upper" in spec or "fore" in spec:
        along = _along_arm(pose, side)          # 0 at the shoulder, 0.5 at the elbow, 1 at the wrist
        for key, start, end in _sleeve_spans(spec):
            mat = spec[key][0]
            cloth = retint(cv.px, (along >= start) & (along < end), mat, spec.get("net") and _net)
            cv.px[cloth & (along >= end - 0.05) & ~is_mat(cv.px, mat, (3,))] = col(mat, 3)       # its hem
            _finish_sleeve(cv, cloth, (along - end) * 40, spec)
    if "hand" in spec:
        hand = lb.arm_parts(**pose, deltoid=False, dy=SH)["hand"]
        hand = grow(grow(mirror(hand) if side == "R" else hand))
        if spec.get("net"):
            retint(cv.px, hand, spec["hand"], _net)
        else:
            recolor(cv, hand, spec["hand"])
    if "spike" in spec:
        p = np.array(lb.cubic((26.0, 47.0), pose["c1"], pose["c2"], pose["wrist"], 26))
        if side == "R":
            p[:, 0] = W - 1 - p[:, 0]
        _spike(cv, p[18] + (0, SH), p[21] - p[15], -1 if side == "L" else 1)
    if "bell" in spec:                           # a wide sleeve: its own painter, given the arm's curve on the canvas
        p = np.array(lb.cubic((26.0, 47.0), pose["c1"], pose["c2"], pose["wrist"], 26)) + (0, SH)
        if side == "R":
            p[:, 0] = W - 1 - p[:, 0]
        spec["bell"](cv, p, side)
    if "paw" in spec:
        hand = lb.arm_parts(**pose, deltoid=False, dy=SH)["hand"]
        hand = mirror(hand) if side == "R" else hand
        ys, xs = np.nonzero(hand)
        if len(ys):
            _paw(cv, float(np.median(xs)), float(np.median(ys)), grow(grow(hand)), spec["paw"])
    return cv


def _spike(cv, at, along, out):
    """One little blade on a forearm, the same shape in every pose: square to the arm, swept a little toward the elbow.
    at: the middle of the arm there; along: the arm's direction, elbow to hand; out: the side of her it points to."""
    d = np.array(along, float)
    d /= np.hypot(*d) or 1.0
    n = np.array((d[1], -d[0]))
    if n[0] * out < 0:
        n = -n
    root = np.array(at, float) + n * 1.0
    pts = (root - d * 3, root + n * 7 - d * 4, root + d * 2.5)
    cv.paint(poly(*[(float(x), float(y)) for x, y in pts]), "steel", rim=1)


def _paw(cv, x, y, hand, mat):
    """A great clawed hand over her own: talons spread downward (the way an arm part is drawn hanging)."""
    paw = poly(*[(x + dx, y + dy) for dx, dy in ((-4, -5), (3, -6), (7, -1), (6, 4), (8, 10), (3, 5), (1, 12), (-1, 5),
                                                 (-6, 10), (-5, 3), (-9, 5), (-6, -1))])
    cv.paint(hand | paw, mat)
    cv.px[line([(x - 1, y - 3), (x, y + 2), (x + 1, y + 8)]) & is_mat(cv.px, mat)] = col(mat, 0)


def _net(x, y):
    return (x + y) % 3 == 0 or (x - y) % 3 == 0


def arm_spec(o):
    """What an outfit or item puts on an arm that is a part of its own (the hanging, bow, claw line and swing rigs):
    'upper': (material, how far down the upper arm, 0-1), 'fore': (material, from, to) along the forearm, elbow 0 to wrist 1,
    'hand': material. 'mittens' is the short way to say the hand."""
    spec = dict(o.get("arm") or {})
    if o.get("mittens"):
        spec.setdefault("hand", o["mittens"])
    return spec


ARM_ROOT = (26.0, 47.0)      # where an arm's curve starts (lily_base2.arm_parts), left side


def _sleeve_spans(spec):
    """(part, start, end) along the whole arm, shoulder 0, elbow 0.5, wrist 1."""
    out = []
    if "upper" in spec:
        out.append(("upper", 0.0, 0.5 * spec["upper"][1]))
    if "fore" in spec:
        out.append(("fore", 0.5 + 0.5 * spec["fore"][1], 0.5 + 0.5 * spec["fore"][2]))
    return out


def _along_arm(pose, side):
    """For every canvas pixel, how far along the arm its nearest point of the arm's curve is."""
    pts = np.array(lb.cubic(ARM_ROOT, pose["c1"], pose["c2"], pose["wrist"], n=60), float)
    yy, xx = np.mgrid[0:H, 0:W]
    d = (xx[..., None] + 0.5 - pts[:, 0]) ** 2 + (yy[..., None] - SH + 0.5 - pts[:, 1]) ** 2
    t = d.argmin(-1) / (len(pts) - 1)
    return t[:, ::-1] if side == "R" else t


def _finish_sleeve(cv, cloth, from_end, spec):
    """What a shirt's sleeve has on it on an arm part. from_end: pixels past its end (so above it they are negative).
    'checks': a painter of (cv, where, lines across, lines down); 'cuff': the material of a rolled cuff."""
    if "checks" in spec:
        yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
        spec["checks"](cv, cloth, yy % 5 == 1, xx % 5 == 2)
    if "cuff" in spec:
        on = cloth & (from_end >= -5)
        cv.px[on] = col(spec["cuff"], 1)
        cv.px[on & (from_end >= -4) & (from_end < -3)] = col(spec["cuff"], 0)
        cv.px[on & ((from_end < -4) | (from_end >= -1))] = col(spec["cuff"], 3)


def _dress_bow_arm(cv, part, mask, shoulder_y, elbow_y, wrist_y, near=True):
    """One piece of the bow rig's arm (also the claw line's and the swing's), drawn hanging straight down."""
    spec = arm_spec(ACTIVE)
    if near:
        spec = spec.get("R", spec)
    rows = np.arange(cv.px.shape[0])[:, None] + 0.5
    if part in spec:
        mat = spec[part][0]
        if part == "upper":
            top, bottom = shoulder_y - 4, shoulder_y + (elbow_y - shoulder_y) * spec[part][1]
        else:
            top, bottom = (elbow_y + (wrist_y - elbow_y) * t for t in spec[part][1:])
            top -= 2 if spec[part][1] <= 0 else 0
        cloth = retint(cv.px, mask & (rows >= top) & (rows < bottom), mat, spec.get("net") and _net)
        cv.px[cloth & (rows >= bottom - 1)] = col(mat, 3)
        _finish_sleeve(cv, cloth, rows - bottom, spec)
    if "hand" in spec and part == "fore":
        retint(cv.px, mask & (rows >= wrist_y - 1), spec["hand"], spec.get("net") and _net)


def _draw_head(*args, **kw):
    o = ACTIVE
    head = _OWN["draw_head"](*args, **kw)
    cv = Canvas()
    if o["head_back"]:
        o["head_back"](cv)
        if MIRROR:
            cv.px[:] = cv.px[:, ::-1]
    cv.blit(head)
    cv.own = head.px.copy()             # the head alone (lily_tq_head centres the head by it)
    if o["head"]:
        ctx = Ctx()
        ctx.head = head.px[:, ::-1].copy() if MIRROR else head.px.copy()
        t = Canvas()
        o["head"](t, ctx)
        if MIRROR:
            t.px[:] = t.px[:, ::-1]
        hidden = getattr(ctx, "outside", None)
        if hidden is not None:                      # armour closed over her horns and spines
            cv.px[(hidden[:, ::-1] if MIRROR else hidden) & (head.px[..., 3] > 0)] = 0
        cv.blit(t)
    return cv


def render(o):
    """One outfit on the base sprite, as a 72x128 RGBA image."""
    activate(o)
    try:
        cv = lb.draw_body("L3", "P1", "A1b", "T2", "C3", -2.0, False)
        cv.blit(lb.draw_head(lb.HEAD_SCALE, "E1", "I4"))
    finally:
        deactivate()
    return cv.image()


def font(size):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def sheet(out_dir, names=None, outfits=None, file="outfits_sheet.png", per_row=5):
    S, GAME = 4, 2
    picked = [o for o in (outfits or OUTFITS) if not names or o["name"] in names]
    tw, th = W * S + W * GAME + 16, H * S + 62
    rows = (len(picked) + per_row - 1) // per_row
    img = Image.new("RGBA", (min(len(picked), per_row) * tw + 20, rows * th + 20), (58, 62, 74, 255))
    d = ImageDraw.Draw(img)
    f_name, f_small = font(20), font(14)
    for i, o in enumerate(picked):
        im = render(o)
        if outfits is None:
            im.save(os.path.join(out_dir, f"outfit_{o['name']}.png"))
        x, y = 10 + (i % per_row) * tw, 10 + (i // per_row) * th
        img.alpha_composite(im.resize((W * S, H * S), Image.NEAREST), (x, y))
        img.alpha_composite(im.resize((W * GAME, H * GAME), Image.NEAREST), (x + W * S, y + H * S - H * GAME))
        d.text((x + 8, y + H * S + 2), o["name"].replace("_", " "), fill=(255, 226, 150, 255), font=f_name)
        d.text((x + 8, y + H * S + 26), o["when"], fill=(235, 235, 240, 255), font=f_small)
        d.text((x + 8, y + H * S + 43), o["slots"], fill=(160, 170, 190, 255), font=f_small)
    path = os.path.join(out_dir, file)
    img.save(path)
    return path, img.size


if __name__ == "__main__":
    if sys.argv[1] == "--names":         # the outfits a frame set is drawn for (make_sprites.ps1 asks)
        print(" ".join(o["name"] for o in OUTFITS if o["name"] != "everyday"))
        sys.exit(0)
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    if "--rain" in sys.argv:
        print("done", *sheet(out, outfits=RAIN_VARIANTS, file="rain_sheet.png", per_row=4))
    else:
        print("done", *sheet(out, sys.argv[2:]))
