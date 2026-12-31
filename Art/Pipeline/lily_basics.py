"""Everyday basics: plain clothes she has from the start, each in two dyes the user picks (main and trim).
PIECES is read by lily_items.py; names, slots and default dyes are in assets/data/items.json as well, the colours in swatches.json.
Every piece is drawn in the marker materials "dye_a" / "dye_b"; a swatch is four tones (highlight, base, shade, line) put in
their place, colour for colour, so one drawing serves every swatch in every view.
Usage: python -I lily_basics.py <out_dir> [pieces|outfits|swatches ...]   -> basics_<sheet>.png (review sheets)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

import lily_adventure as ad
import lily_base2 as lb
import lily_modern as md
import lily_outfits as lo
import lily_work as wk
from lily_modern import arms_of, band, cloth, on_body, part, wrap
from lily_pixels import Canvas, MAT, ell, grow, line, mirror, poly, rect

W, H = lb.W, lb.H
A, B = "dye_a", "dye_b"
col, put, box = lo.col, lo.put, lo.box

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "data", "swatches.json"), encoding="utf8") as _f:
    _data = json.load(_f)
MAT.update(zip((A, B), map(tuple, _data["markers"])))                       # colours nothing else of hers has
SWATCHES = {k: tuple(v) for k, v in {**_data["swatches"], **_data["cloths"]}.items()}              # (highlight, base, shade, line)


# ------------------------------------------------------------------------------- shared
SHOULDERS = ell(21, 59, 30, 68) | ell(41, 59, 50, 68)


def long_or_short(cv, info, end, cuff=0, mat=A):
    """Sleeves down to a row on the front view; cuff: that many rows at the end in the trim."""
    rows = md.sleeve_rows()
    arm = (grow(info.arms) | SHOULDERS) & band(58, 92) & (rows <= end)
    done = cloth(cv, arm, mat)
    md.one_cloth(cv, mat)
    sleeve = md.sleeve_part(info)
    c = sleeve & lo.is_mat(cv.px, mat, (0, 1, 2))
    if cuff:
        recolour(cv, c & (rows > end - cuff), mat, B)
        cv.px[c & (rows == end - cuff)] = col(mat, 3)
    cv.px[sleeve & (rows == end) & (lo.is_mat(cv.px, mat) | lo.is_mat(cv.px, B))] = col(B if cuff else mat, 3)
    return done


def recolour(cv, mask, was, to):
    """The same cloth in the other dye, its light kept."""
    for i in range(4):
        cv.px[mask & lo.is_mat(cv.px, was, (i,))] = col(to, i)


def arm_masks(cv, info, end, cuff=0.0, mat=A):
    """The same sleeves on a side or turn frame, measured along the arm (0 shoulder, 1 fingertips)."""
    done = cloth(cv, ad.along_arm(info, 0.0, end), mat)
    if cuff:
        recolour(cv, done & ad.along_arm(info, end - cuff, end), mat, B)
        cv.px[done & ad.along_arm(info, end - cuff - 0.035, end - cuff)] = col(mat, 3)
    cv.px[done & ad.along_arm(info, end - 0.04, end)] = col(B if cuff else mat, 3)


def neckline(cv, info, pts, mat=B):
    cv.px[on_body(line(pts, 2), info)] = col(mat, 1)
    cv.px[on_body(line([(x, y + 1.6) for x, y in pts]), info)] = col(mat, 3)


def finish(fn, shoes=False):
    """A painter with its loose ends tidied: her red outline beside the cloth becomes the cloth's own."""
    def go(cv, info):
        fn(cv, info)
        solid = cv.px[..., 3] > 0
        dye = {m: lo.is_mat(cv.px, m) for m in (A, B)}
        claw = lo.is_mat(cv.px, "claw")
        beside = lambda m: lo.moved(m, (1, 0)) | lo.moved(m, (-1, 0)) | lo.moved(m, (0, 1)) | lo.moved(m, (0, -1))
        r, g, b = (cv.px[..., i].astype(int) for i in range(3))
        dark = solid & (r < 150) & (r > 2 * g) & (r > 2 * b) & ~claw
        m = dye[A] | dye[B]
        for _ in range(3 if shoes else 1):                              # a crumb of her in the middle of the cloth
            n = sum(lo.moved(m | (claw & shoes), d).astype(int) for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            crumb = solid & ~m & ~claw & (r > 2 * g) & (n >= 3)
            cv.px[crumb] = col(A, 2 if shoes else 1)
            m = m | crumb
        edge = dark & beside(~solid)
        for mat in (B, A):
            cv.px[edge & beside(dye[mat])] = col(mat, 3)
    return go


def skirt(cv, info, y0, y1, w0, w1, folds, mat=A, light=False):
    """Side and turn views: a skirt from the waist (row y0, w0 half wide) to its hem (y1, w1), hanging clear of her hips and
    legs, over her tail. folds: where the creases run, 0 at her front to 1 behind; light: each with a lit edge beside it.
    Returns what it covers."""
    dy = info.sd[1]
    torso = part(info, "torso", "bust")
    legs = part(info, "near_leg", "far_leg") & ~md.kicked(info)
    hips = (torso | legs) & ~(part(info, "tail") & ~torso & ~part(info, "near_leg"))
    xs = np.nonzero(torso & band(80, 92, dy))[1]
    centre = float(np.median(xs)) + 0.5 if len(xs) else 40.0
    rows, left, right = range(y0 + dy, min(H, y1 + dy + 1)), None, None
    m, spans = np.zeros((H, W), bool), {}
    for y in rows:
        half = (w0 + (w1 - w0) * (y - rows[0]) / (y1 - y0)) * 0.8
        xl, xr = centre - half, centre + half
        row = np.nonzero(hips[y])[0]
        if len(row):
            xl, xr = min(xl, row[0] - 1), max(xr, row[-1] + 1)
        left = xl if left is None else min(xl, left)                    # it never narrows on the way down
        right = xr if right is None else max(xr, right)
        spans[y] = int(round(left)), int(round(right))
        m[y, max(0, spans[y][0]):min(W, spans[y][1] + 1)] = True
    arm = arms_of(info)
    arm &= sum(lo.moved(arm, (x, y)).astype(int) for x in (-1, 0, 1) for y in (-1, 0, 1)) > 4        # (no stray fingertip)
    before = cv.px.copy()
    for y, (xl, xr) in spans.items():
        def dot(x, tone):
            if 0 <= x < W:
                cv.px[y, x] = col(mat, tone)
        for x in range(max(0, xl), min(W, xr + 1)):
            dot(x, 0 if x <= xl + 2 else 2 if x >= xr - 3 else 1)
        if y > rows[0] + 4:
            for f in folds:
                x = int(round(xl + f * (xr - xl)))
                dot(x, 2)
                if light and x + 1 < xr - 2:
                    dot(x + 1, 0)
        dot(xl, 3), dot(xr, 3)
    cv.px[m & band(y1, y1, dy)] = col(mat, 3)
    cv.px[arm] = before[arm]
    return m & ~arm


def shoulder_straps(cv, mat, wide):
    """Front view: a strap over each shoulder, in the dip between her neck and the shoulder cap, clear of the neck, with a
    dark edge toward the neck so that it stands off her pale throat."""
    for x, out in ((29, -1), (42, 1)):
        for y in range(59, 65):
            at = x + (out if y < 62 else 0)                       # leaning outward as it goes up
            for k in range(wide):
                cv.px[y, at + k * out] = col(mat, 0 if y < 61 else 1)
            cv.px[y, at - out] = col(mat, 3)


def straps(cv, info, top, mat, wide=1):
    """Shoulder straps on a side or turn frame: over her shoulder, in front of the arm that hangs below it."""
    dx, dy = info.sd
    near, trunk = part(info, "near_arm"), md.trunk(info)
    rows = np.nonzero(near.any(1))[0]
    if not len(rows):
        return
    y0 = rows[0]                                                  # the top of her near shoulder
    xs = np.nonzero(near[y0 + 3])[0]
    a, b = xs[0], xs[-1]
    end = max(top + dy, y0 + 5)
    if info.joints is not None:                                   # from the side: up in front, over, and down behind
        path = line([(a, end), (a, y0 + 3), (a + 2, y0), (b - 2, y0), (b, y0 + 3), (b, end)], wide)
        cv.px[path & grow(near | trunk)] = col(mat, 1)
        cv.px[path & grow(near | trunk) & band(y0 - 1, y0)] = col(mat, 0)
        return
    cv.px[line([(a, end), (a + 1, y0)], wide) & grow(near | trunk)] = col(mat, 1)
    far = np.nonzero(trunk[top + dy])[0]
    if len(far):
        x = far[0] + 2
        cv.px[line([(x, top + dy), (x - 1, y0)], wide) & grow(trunk)] = col(mat, 1)


# ------------------------------------------------------------------------------- tops
TEE = ((27, 59), (32, 57.5), (35.5, 60), (39, 57.5), (44, 59), (47.5, 64), (46.5, 73), (43.5, 79), (44.5, 84), (26.5, 84),
       (27.5, 79), (24.5, 73), (23.5, 64))
BOXY = ((26.5, 59.5), (32, 57.5), (35.5, 60), (39, 57.5), (44.5, 59.5), (47.5, 65), (46.5, 76), (47.5, 87), (23.5, 87),
        (24.5, 76), (23.5, 65))
SCOOP = [(31.5, 58), (33.5, 60.5), (35.5, 61.2), (37.5, 60.5), (39.5, 58)]


def nape(cv, info, y0=62):
    """In profile a top goes right up over the back of her neck: no crumbs of her behind it."""
    if info.joints is None:
        return
    dy = info.sd[1]
    skin = band(y0, 68, dy) & (cv.px[..., 3] > 0) & ~part(info, "head") & ~lo.is_mat(cv.px, A) & ~lo.is_mat(cv.px, B)
    for y in range(y0 + dy, 69 + dy):
        xs = np.nonzero(lo.is_mat(cv.px, A)[y])[0]
        if len(xs):
            behind = np.nonzero(skin[y, xs[-1]:])[0] + xs[-1]
            cv.px[y, behind] = col(A, 1)
            if len(behind):
                cv.px[y, behind[-1]] = col(A, 3)


def ringer_front(cv, info):
    cv.paint(on_body(poly(*TEE), info), A)
    long_or_short(cv, info, 71, cuff=2)
    md.front_form(cv, info, A)
    neckline(cv, info, SCOOP)


def ringer_masks(cv, info):
    wrap(cv, info, ringer_front)
    arm_masks(cv, info, 0.34, cuff=0.06)
    nape(cv, info)
    md.tee_form(cv, info, A)


STRIPES = (64, 68, 72, 76, 80)


def stripes_front(cv, info):
    m = on_body(poly(*TEE), info)
    cv.paint(m, A)
    long_or_short(cv, info, 81)
    md.striped_top(cv, info, STRIPES, (62, 66, 70, 74, 78), A, B)
    neckline(cv, info, [(30, 58.5), (33, 60), (38, 60), (41, 58.5)], A)


def stripes_masks(cv, info):
    wrap(cv, info, stripes_front)
    arm_masks(cv, info, 0.76)
    md.striped_sleeves(cv, info, STRIPES[0], 4, A, B)
    nape(cv, info)


def hoodie_body(cv, info):
    m = on_body(poly(*BOXY), info)
    cv.paint(m, A)
    long_or_short(cv, info, 82, cuff=2)
    cv.paint(on_body(rect(24.5, 85, 46.5, 87.5), info), B, rim=1)                              # ribbed hem
    cv.px[on_body(box(25, 86, 46, 87), info) & (np.mgrid[0:H, 0:W][1] % 3 == 0) & lo.is_mat(cv.px, B, (1,))] = col(B, 2)
    pocket = [(29, 83), (29, 80), (32, 75.5), (39, 75.5), (42, 80), (42, 83)]
    cv.px[on_body(line(pocket), info)] = col(A, 3)
    cv.px[on_body(box(33, 76, 38, 76), info)] = col(A, 0)
    for x in (32, 39):                                                                          # drawstrings
        cv.px[box(x, 65, x, 70)] = col(B, 1)
        put(cv, [(x, 71)], B, 3)


def hoodie_front(cv, info):
    hoodie_body(cv, info)
    hood = ell(25.5, 52, 45.5, 65) & ~ell(31, 52, 40, 62.5)                                    # it lies round her neck
    cv.paint(hood, A, rim=1)
    cv.px[ell(31, 52, 40, 62.5) & ~ell(32, 51, 39, 61.5)] = col(A, 3)


def hoodie_masks(cv, info):
    wrap(cv, info, hoodie_body)
    arm_masks(cv, info, 0.78, cuff=0.07)
    dx, dy = info.sd
    before = cv.px.copy()
    if info.joints is None:                                                                     # turning: still round her neck
        cv.paint((ell(29 + dx, 53, 48 + dx, 66) & ~ell(32 + dx, 50, 42 + dx, 62)) & band(59, 66), A, rim=1)
        cv.px[:59] = before[:59]
        return
    neck = np.nonzero(part(info, "torso")[62 + dy])[0]
    back = int(neck[-1]) if len(neck) else 46 + dx                                              # hanging down her back
    cv.paint(poly((back - 11, 60 + dy), (back - 4, 58 + dy), (back + 2, 60 + dy), (back + 4, 65 + dy), (back + 2, 70 + dy),
                  (back - 3, 70 + dy), (back - 6, 65 + dy)), A, rim=1)
    keep = arms_of(info) & ~band(0, 63, dy)
    cv.px[keep] = before[keep]


def shirt_front(cv, info):
    m = on_body(poly(*TEE), info)
    cv.paint(m, A)
    long_or_short(cv, info, 76, cuff=3)
    cv.px[on_body(box(35, 62, 36, 84), info)] = col(A, 0)                                       # the button band
    cv.px[on_body(box(37, 63, 37, 84), info)] = col(A, 2)
    for y in (65, 70, 75, 80):
        put(cv, [(35, y)], B, 2)
    cv.paint(on_body(rect(40, 67, 43.5, 71), info), A, rim=1)                                   # breast pocket
    for side in (lambda k: k, mirror):                                                          # collar points
        cv.paint(side(poly((31, 57), (33.5, 57), (35.5, 61), (32, 63), (29.5, 60))), A, rim=1)


def shirt_masks(cv, info):
    wrap(cv, info, shirt_front)
    arm_masks(cv, info, 0.55, cuff=0.1)
    nape(cv, info, 61)
    if info.joints is None:
        return
    dy = info.sd[1]                                                                             # its collar in profile
    row = np.nonzero((cv.px[59 + dy, :, 3] > 0) & ~arms_of(info)[59 + dy])[0]
    if len(row):
        l, r = int(np.split(row, np.nonzero(np.diff(row) > 1)[0] + 1)[-1][0]), int(row[-1])
        cv.paint(poly((l, 59 + dy), (r, 58 + dy), (r + 1.5, 62 + dy), (l + 5, 62 + dy), (l + 1.5, 65 + dy), (l - 1, 62 + dy)), A, rim=1)


def cami_body(cv, info):
    m = on_body(poly((25.5, 65), (30, 63), (35.5, 66.5), (41, 63), (45.5, 65), (46, 72), (43.5, 79), (44.5, 84), (26.5, 84),
                     (27.5, 79), (25, 72)), info)
    cv.paint(m, A)
    for pts in ([(26, 65), (30, 63), (35, 66.5)], [(36, 66.5), (41, 63), (45, 65)]):
        cv.px[on_body(line(pts), info)] = col(B, 1)
    put(cv, [(34, 67), (37, 67), (35, 68), (36, 68), (34, 69), (37, 69)], B, 1)                 # a small bow
    cv.px[on_body(line([(29, 73), (30.5, 80)]), info)] = col(A, 2)
    cv.px[on_body(line([(42, 73), (40.5, 80)]), info)] = col(A, 2)


def cami_front(cv, info):
    cami_body(cv, info)
    shoulder_straps(cv, B, 1)


def cami_masks(cv, info):
    wrap(cv, info, cami_body)
    straps(cv, info, 65, B)


def collar(cv, info, mat, y0=58, y1=62):
    """What goes round her neck on a side or turn frame. Returns it."""
    dy = info.sd[1]
    neck = band(y0, y1, dy) & ~arms_of(info) & (cv.px[..., 3] > 0) & ~lo.is_mat(cv.px, A)
    done = np.zeros((H, W), bool)
    for y in range(y0 + dy, y1 + dy + 1):
        xs = np.nonzero(neck[y])[0]
        if len(xs):
            for x in range(xs[0], xs[-1] + 1):
                if neck[y, x]:
                    cv.px[y, x] = col(mat, 3 if x in (xs[0], xs[-1]) or y == y1 + dy else 0 if x < xs[0] + 3 else 2 if x > xs[-1] - 3 else 1)
                    done[y, x] = True
    return done


def rolled_collar(cv, info, mat, front=False):
    """A soft knitted collar, folded over: a little wider than her neck, round at both ends, its lower edge curving down to
    the front of her throat, so that it goes round her neck in every view."""
    dy, lean = (0 if front else info.sd[1]), 0
    before = cv.px.copy()
    if front:
        l, r, mid = 29, 42, 0.0
    else:
        def neck(y):                                            # the run of pixels that is her neck, not her chin or shoulder
            row = np.nonzero((before[y + dy, :, 3] > 0) & ~arms_of(info)[y + dy])[0]
            return np.split(row, np.nonzero(np.diff(row) > 1)[0] + 1)[-1] if len(row) else None
        if neck(58) is None:
            return
        l, r = int(neck(58)[0]), int(neck(58)[-1])
        if info.joints is None:
            import lily_tq as tq
            if r - l > 14 and tq.TURN < 45:                     # (barely turned, her shoulder caps reach up beside it)
                m = part(info, "head")[52 + dy]
                c = int(round(np.nonzero(m)[0].mean())) if m.any() else (l + r) // 2
                l, r = c - 6, c + 6
            mid = -float(np.sin(np.radians(tq.TURN)))
            while tq.TURN >= 45 and before[60 + dy, l - 1, 3] and r - l < 17:
                l -= 1                                          # (her throat runs forward there: no wool stands out before the collar)
        else:
            mid, lean = -1.0, 1                                 # in profile her neck leans back
        # none of her shows between the collar and the wool
        skin = band(58, 66, dy) & (cv.px[..., 3] > 0) & ~part(info, "head") & (np.mgrid[0:H, 0:W][1] >= l - 8)
        skin &= ~lo.is_mat(cv.px, A) & ~lo.is_mat(cv.px, B)
        cv.px[skin] = col(A, 1)
        cv.px[skin & grow(cv.px[..., 3] == 0)] = col(A, 3)
    half = (r - l) / 2
    for x in range(l, r + 1):
        u = (x - (l + r) / 2) / half
        sag = 1.0 - ((u - mid) / (1 + abs(mid))) ** 2
        end = min(x - l, r - x)                                 # 0 at its very ends, which are rounded off
        top, low = 57 + (end == 0), int(round(59.9 + 2.2 * sag)) - (end == 0)
        for y in range(top, low + 1):
            rib = (x - l) % 3 == 0 and y > 58
            tone = 3 if end == 0 or y == low else 2 if rib or x >= r - 2 else 0 if x <= l + 2 or y == 58 else 1
            cv.px[y + dy, x + (lean if y >= 59 else 0)] = col(mat, tone)
        if end and lo.is_mat(cv.px, A)[low + 1 + dy, x + lean]:
            cv.px[low + 1 + dy, x + lean] = col(A, 2)           # its shadow on the wool below
    if not front:
        over = part(info, "head") & ~lo.is_mat(before, A)
        cv.px[over] = before[over]


def sweater_front(cv, info):
    m = on_body(poly(*BOXY[:-3], (47, 86), (24, 86), *BOXY[-2:]), info)
    cv.paint(m, A)
    long_or_short(cv, info, 82, cuff=2)
    yy, xx = np.mgrid[0:H, 0:W]
    for x in (30, 41):                                                                          # cables down the front
        for y in range(64, 83):
            put(cv, [(x + (0, 1, 1, 0)[y % 4], y), (x + (1, 0, 0, 1)[y % 4] + 1, y)], A, 2 if y % 4 < 2 else 0)
    cv.paint(on_body(rect(24.8, 84, 46.2, 86.5), info), B, rim=1)
    cv.px[on_body(box(25, 85, 46, 86) & (xx % 3 == 0), info) & lo.is_mat(cv.px, B, (1,))] = col(B, 2)
    if info.__dict__.get("sd") is None:                                                         # (not when it is wrapped round her)
        rolled_collar(cv, info, B, front=True)


def sweater_masks(cv, info):
    wrap(cv, info, sweater_front)
    arm_masks(cv, info, 0.78, cuff=0.07)
    rolled_collar(cv, info, B)
    hers = np.zeros((H, W), bool)                               # her outline where a sleeve and the body meet
    for m in ("red", "red_far"):
        hers |= (cv.px[..., :3] == lo.rgb(MAT[m][3])).all(-1) & (cv.px[..., 3] > 0)
    cv.px[hers & band(64, 83, info.sd[1]) & grow(grow(lo.is_mat(cv.px, A))) & ~part(info, "head")] = col(A, 3)


# ------------------------------------------------------------------------------- bottoms
def jeans_front(cv, info):
    wk.cover(cv, info, A, 117)
    wk.two_legs(cv, A, 96, 117)
    recolour(cv, wk.lifted(info, 115, 117), A, B)                                               # turned-up cuffs
    cv.px[wk.lifted(info, 114, 114) & lo.is_mat(cv.px, A)] = col(A, 3)
    for side in (lambda k: k, mirror):
        cv.px[on_body(side(line([(25, 91), (28, 90), (30, 86)])), info)] = col(A, 3)            # pockets
        cv.px[on_body(side(line([(25, 90), (27, 89), (29, 86)])), info)] = col(B, 1)
    ad.waistband(cv, info, A)
    cv.px[on_body(box(35, 85, 35, 93), info)] = col(A, 3)
    put(cv, [(35, 83), (36, 83)], B, 0)


def jeans_masks(cv, info):
    wk.cover_masks(cv, info, A, 117)
    row, _ = wk.leg_places(info)
    legs = part(info, "near_leg", "far_leg") & ~arms_of(info)
    recolour(cv, legs & (row >= 115) & (row <= 117), A, B)
    cv.px[legs & (row == 114) & lo.is_mat(cv.px, A)] = col(A, 3)
    _denim(cv, info)
    wrap(cv, info, lambda c, i: ad.waistband(c, i, A))


def _denim(cv, info):
    """What makes them jeans, carried round her: pockets with their stitching, the fly, the creases at the hips, and what
    only shows from the side: the seam down the leg and a back pocket."""
    for flip in (lambda x: x, lambda x: 71 - x):
        def lay(pts, colour, span=(23, 48)):
            md.carried(cv, info, [(flip(x), y) for x, y in pts], A, colour, span=span)
        lay([(25, 90), (27, 89), (29, 86)], (B, 1))
        lay([(25, 91), (28, 90), (30, 86)], (A, 3))
    dy = info.sd[1]
    near = part(info, "near_leg") & ~arms_of(info)
    if info.joints is None:                                         # the fly runs down to where her legs part, the creases
        import lily_tq as tq                                        # start there: narrower the further she has turned
        xs = np.nonzero(near[wk.HIP + 3 + dy])[0]
        if len(xs):
            s, w = xs[0], 6 * np.cos(np.radians(tq.TURN))
            on = lo.is_mat(cv.px, A)
            for pts in ([(md.carried_x(info, 35, 86), 85 + dy), (s, 93 + dy)],
                        [(s - w, 94 + dy), (s - 1.5, 96.5 + dy), (s + 1, 96.5 + dy), (s + w, 94 + dy)]):
                cv.px[line(pts) & on] = col(A, 3)
        return
    md.carried(cv, info, [(35, 85), (35, 93)], A, (A, 3))
    row, off = wk.leg_places(info)
    cv.px[near & (off == 0) & (row >= 98) & (row <= 113) & lo.is_mat(cv.px, A, (0, 1))] = col(A, 2)       # the seam
    cv.px[near & (off == -1) & (row >= 98) & (row <= 113) & (row % 3 == 0) & lo.is_mat(cv.px, A, (1,))] = col(A, 0)
    xs = np.nonzero((part(info, "torso") | near)[90 + dy])[0]
    if len(xs):
        x = xs[-1] - 7
        on = lo.is_mat(cv.px, A)
        cv.px[box(x, 89 + dy, x + 5, 95 + dy) & on] = col(A, 3)
        cv.px[box(x + 1, 90 + dy, x + 4, 94 + dy) & on] = col(A, 1)
        cv.px[box(x + 1, 90 + dy, x + 4, 90 + dy) & on] = col(B, 1)


def shorts_front(cv, info, lines=True):
    m = on_body(poly((25.5, 83), (45.5, 83), (50.5, 92), (50.5, 101), (38, 102), (33, 102), (20.5, 101), (20.5, 92)), info)
    cv.paint(m, A)
    cv.px[m & band(100, 101) & lo.is_mat(cv.px, A, (0, 1, 2))] = col(B, 1)                      # turned-up hems
    cv.px[m & band(99, 99)] = col(A, 3)
    if lines:
        cv.px[on_body(box(35, 88, 36, 101), info)] = col(A, 3)
        for side in (lambda k: k, mirror):
            cv.px[on_body(side(line([(23, 92), (27, 90), (29, 86)])), info)] = col(A, 3)
    ad.waistband(cv, info, A)
    put(cv, [(35, 83), (36, 83)], B, 0)


def shorts_masks(cv, info):
    wrap(cv, info, _plain_shorts, legs=True)
    for pts in ([(35, 87), (35, 101)], [(23, 92), (27, 90), (29, 86)], [(48, 92), (44, 90), (42, 86)]):
        md.carried(cv, info, pts, A, (A, 3), span=(21, 50))


def _plain_shorts(cv, info):
    shorts_front(cv, info, lines=False)


def pleats_front(cv, info):
    m = on_body(poly((25.5, 83), (45.5, 83), (52.5, 101), (18.5, 101)), info)
    cv.paint(m, A)
    for i in range(-3, 4):                                                                      # pleats fan out from the waist
        cv.px[on_body(line([(35.5 + i * 2.8, 86), (35.5 + i * 4.8, 101)]), info) & m] = col(A, 2)
        cv.px[on_body(line([(36.5 + i * 2.8, 88), (36.5 + i * 4.8, 101)]), info) & m] = col(A, 0)
    recolour(cv, m & band(97, 98), A, B)
    ad.waistband(cv, info, A)


def pleats_masks(cv, info):
    m = skirt(cv, info, 83, 101, 10, 17, [0.12, 0.25, 0.38, 0.51, 0.64, 0.77, 0.9], light=True)
    recolour(cv, m & band(97, 98, info.sd[1]), A, B)
    wrap(cv, info, lambda c, i: ad.waistband(c, i, A))


def long_skirt_front(cv, info):
    m = on_body(poly((25.5, 83), (45.5, 83), (50, 96), (52.5, 113), (18.5, 113), (21, 96)), info)
    cv.paint(m, A)
    for x0, x1 in ((29, 24), (33, 31), (38, 40), (42, 47)):
        cv.px[on_body(line([(x0, 90), (x1, 112)]), info) & m] = col(A, 2)
    cv.px[on_body(line([(27, 88), (22, 108)]), info) & m] = col(A, 0)
    recolour(cv, m & band(110, 113), A, B)                                                      # a border along the hem
    cv.px[m & band(109, 109)] = col(A, 3)
    ad.waistband(cv, info, B, 82.5, 85)


def long_skirt_masks(cv, info):
    m = skirt(cv, info, 83, 113, 10, 17, [0.2, 0.42, 0.64, 0.84])
    dy = info.sd[1]
    recolour(cv, m & band(110, 113, dy), A, B)
    cv.px[m & band(109, 109, dy)] = col(A, 3)
    wrap(cv, info, lambda c, i: ad.waistband(c, i, B, 82.5, 85))


def _dots(m, cv):
    for j, y in enumerate(range(66, 106, 5)):
        for x in range(20 + (j % 2) * 3, 52, 6):
            if m[y, x] and lo.is_mat(cv.px, A)[y, x]:
                put(cv, [(x, y)], B, 1)


def sundress_front(cv, info, strapped=True):
    top = on_body(poly((25.5, 65), (30, 63), (35.5, 65.5), (41, 63), (45.5, 65), (46, 72), (43.5, 80), (27.5, 80), (25, 72)), info)
    skirt = on_body(poly((27, 79), (44, 79), (50, 92), (53, 106), (18, 106), (21, 92)), info)
    cv.paint(skirt, A)
    for x0, x1 in ((31, 26), (35, 35), (40, 45)):
        cv.px[on_body(line([(x0, 85), (x1, 104)]), info) & skirt] = col(A, 2)
    cv.paint(top, A)
    _dots(top | skirt, cv)
    if strapped:
        shoulder_straps(cv, A, 2)
    recolour(cv, skirt & band(105, 106), A, B)
    cv.paint(on_body(rect(26.5, 78.5, 44.5, 81), info), B, rim=1)


def sundress_masks(cv, info):
    dy = info.sd[1]
    m = skirt(cv, info, 81, 106, 9, 17, [0.2, 0.45, 0.7])
    recolour(cv, m & band(105, 106, dy), A, B)
    wrap(cv, info, _sundress_upper)
    straps(cv, info, 65, A, 2)
    _dots(m & band(84, 103, dy), cv)


def _sundress_upper(cv, info):
    sundress_front(cv, info, strapped=False)
    cv.px[82:] = 0


# ------------------------------------------------------------------------------- legs, feet and small things
def leggings_front(cv, info):
    wk.cover(cv, info, A, 114)
    cv.px[wk.lifted(info, 113, 114) & lo.is_mat(cv.px, A)] = col(B, 1)


def leggings_masks(cv, info):
    wk.cover_masks(cv, info, A, 114)
    row, _ = wk.leg_places(info)
    m = part(info, "near_leg", "far_leg") & ~arms_of(info) & (row >= 113) & (row <= 114)
    recolour(cv, m, A, B)


def socks_front(cv, info):
    cloth(cv, wk.lifted(info, 102, 119), A)
    for y in (102, 103, 106):
        recolour(cv, wk.lifted(info, y, y), A, B)


def socks_masks(cv, info):
    if not getattr(info, "legs", None):
        cloth(cv, wk.between(info, 102, 119), A)
        for y0, y1 in ((102, 103), (106, 106)):
            recolour(cv, wk.between(info, y0, y1), A, B)
        wk.between_legs(cv, info, A, 102, 118)
        return
    # from the side the bands go straight across the thigh, just above the knee: measured round the bend they would fan out
    yy, xx = np.mgrid[0:H, 0:W]
    row, _ = wk.leg_places(info)
    for name, (hip, knee, *_r) in (("far_leg", info.legs[1]), ("near_leg", info.legs[0])):
        long = np.hypot(hip[0] - knee[0], hip[1] - knee[1])
        up = ((xx + 0.5 - knee[0]) * (hip[0] - knee[0]) + (yy + 0.5 - knee[1]) * (hip[1] - knee[1])) / long
        leg, thigh = part(info, name) & ad.hips_of(info), row < 110
        if name == "far_leg":
            leg = leg & ~part(info, "near_leg")
        cloth(cv, leg & (row <= 119) & (row > -99) & (~thigh | (up < 9.4)), A)
        recolour(cv, leg & thigh & ((up >= 7.4) & (up < 9.4) | (up >= 3.4) & (up < 4.7)), A, B)


def shoes(top, start, strap):
    """Open-toed shoes with a sole in the trim: it runs round the shoe, not in between her claws."""
    front, masks = wk.boots(A, B, B, top, start, strap)

    def tidy(fn):
        def go(cv, info):
            fn(cv, info)
            claw = lo.is_mat(cv.px, "claw")
            if not claw.any():
                return
            near = grow(claw) | lo.moved(grow(claw), (0, 1))
            cv.px[near & lo.is_mat(cv.px, B)] = col(A, 3)
            if fn is front:
                yy = np.mgrid[0:H, 0:W][0]
                for side in (np.mgrid[0:H, 0:W][1] < 36, np.mgrid[0:H, 0:W][1] >= 36):
                    ys = np.nonzero(claw & side)[0]
                    if len(ys):
                        cv.px[side & (yy == ys.min() - 1) & (lo.is_mat(cv.px, A) | lo.is_mat(cv.px, B))] = col(B, 1)
        return go
    return tidy(front), tidy(masks)


canvas_front, canvas_masks = shoes(115, 13.0, 117)
ankle_front, ankle_masks = shoes(111, 8.5, 115)


def belt_strap(cv, info):
    cv.paint(on_body(rect(25.5, 82.5, 45.5, 85.5), info), A, rim=1)


def belt_front(cv, info):
    belt_strap(cv, info)
    cv.paint(on_body(rect(33.5, 82, 37.5, 86), info), B, rim=1)
    put(cv, [(35, 84), (36, 84)], A, 3)


def belt_masks(cv, info):
    wrap(cv, info, belt_strap, seam=False)
    md.buckle(cv, info, 82, 86, B, A)


def bandana_front(cv, info):
    m = poly((28.5, 57), (42.5, 57), (43, 60), (36, 68.5), (35, 68.5), (28, 60))
    cv.paint(m, A)
    cv.px[line([(29, 61), (35.5, 67.5), (42, 61)])] = col(B, 1)
    put(cv, [(32, 60), (35, 62), (38, 60), (35, 59), (36, 65)], B, 1)


def bandana_masks(cv, info):
    dy = info.sd[1]
    if info.joints is None:                                     # turning: the front's cloth, its point on her middle
        import lily_tq as tq
        neck = np.nonzero((cv.px[57 + dy, :, 3] > 0) & ~arms_of(info)[57 + dy])[0]
        if not len(neck):
            return
        l, r = neck[0], neck[-1]                                # as wide as her neck, not her shoulders
        body = np.nonzero(part(info, "torso", "bust")[70 + dy])[0]
        tip = body[0] + (1 - np.sin(np.radians(tq.TURN))) / 2 * (body[-1] - body[0])
        m = poly((l, 57 + dy), (r, 57 + dy), (r + 1, 60 + dy), (tip + 0.7, 68.5 + dy), (tip - 0.7, 68.5 + dy), (l - 0.5, 60 + dy))
        before = cv.px.copy()
        cv.paint(m & (before[..., 3] > 0), A)
        cv.px[line([(l + 1, 61 + dy), (tip, 67.3 + dy), (r - 1, 61 + dy)]) & m] = col(B, 1)
        put(cv, [(int(tip + a), b + dy) for a, b in ((-3, 60), (0, 62), (3, 60), (0, 59), (1, 65)) if lo.is_mat(cv.px, A)[b + dy, int(tip + a)]], B, 1)
        chin = part(info, "head") | arms_of(info)
        cv.px[chin] = before[chin]
        return
    done = collar(cv, info, A)
    ys, xs = np.nonzero(done)
    if not len(xs):
        return
    x, y = int(xs[ys >= ys.max() - 1].min()), 62 + dy
    before = cv.px.copy()
    cv.paint(poly((x - 1, y - 2), (x + 8, y - 2), (x + 6, y + 3), (x + 2, y + 7), (x, y + 4)), A, rim=1)
    cv.px[line([(x + 1, y + 3), (x + 2, y + 5), (x + 6, y + 1)])] = col(B, 1)
    put(cv, [(x + 2, y), (x + 5, y - 1), (x + 4, y + 2)], B, 1)
    cv.px[arms_of(info)] = before[arms_of(info)]


# id: (name, slots, front, masks, item options, default dyes)
# ------------------------------------------------------------------------------- swimwear
def laid(cv, info, front, span, behind=None, legs=False):
    """Side and turn views of a small piece: the front design goes round her with each pixel at its own place on her body
    (wrap() fills a whole row, which makes a band of everything). span: the front columns her body runs between there;
    behind(t): the first and last row of cloth at her back, t from 0 at her side to 1 in the middle of her back."""
    import lily_tq as tq
    tex = md.texture(front)
    turn = np.radians(md.SIDE_ANGLE if info.joints is not None else tq.TURN)
    dy = info.sd[1]
    torso = part(info, "torso", "bust")
    base = torso | (part(info, "near_leg", "far_leg") & ~md.kicked(info) if legs else False)
    keep = md.arms_of(info) | (part(info, "tail") & ~torso & ~part(info, "near_leg"))
    mid, half = (span[0] + span[1]) / 2.0, (span[1] - span[0]) / 2.0
    for y in range(max(0, dy), min(H, H + dy)):
        src = y - dy
        row = np.nonzero(base[y])[0]
        if not len(row):
            continue
        for x in row:
            if keep[y, x]:
                continue
            phi = np.arcsin(np.clip(2 * (x + 0.5 - row[0]) / (row[-1] - row[0] + 1) - 1, -1, 1)) + turn
            if phi <= np.pi / 2:
                sx = int(np.clip(np.floor(mid + half * np.sin(phi)), 0, W - 1))
                if tex[src, sx, 3]:
                    cv.px[y, x] = tex[src, sx]
            elif behind:
                y0, y1 = behind((phi - np.pi / 2) / (np.pi / 2))
                if y0 <= src <= y1:
                    cv.px[y, x] = col(A, 3 if src == int(y1) and y1 - y0 > 2 else 2 if x > row[-1] - 3 else 1)


CHEST, HIPS = (24, 47), (21, 50)


def bikini_cups(cv, info):
    cv.px[on_body(box(25, 75, 46, 75), info)] = col(B, 1)
    cv.px[on_body(box(25, 76, 46, 76), info)] = col(B, 3)
    for side in (lambda m: m, mirror):
        cv.paint(on_body(side(poly((30.5, 63), (33.5, 68), (35, 73), (34.5, 76), (28, 76), (25, 73.5), (25.5, 69), (28.5, 65))), info), A)
        cv.px[on_body(side(line([(31, 64), (34, 69), (35, 73)])), info)] = col(B, 2)


def bikini_top_front(cv, info):
    bikini_cups(cv, info)
    for x0, x1 in ((30, 32), (41, 39)):
        cv.px[line([(x0, 63), (x1, 58)])] = col(B, 1)


def turned_x(info, x, y, span):
    """Where a front column at front row y is on her as she stands turned (a true turn, as laid() does it)."""
    import lily_tq as tq
    row = np.nonzero(part(info, "torso", "bust")[y + info.sd[1]])[0]
    n = np.clip((x + 0.5 - (span[0] + span[1]) / 2.0) / ((span[1] - span[0]) / 2.0), -1, 1)
    return row[0] + (np.sin(np.arcsin(n) - np.radians(tq.TURN)) + 1) / 2 * (row[-1] - row[0])


NECK = (30, 41)


def _halter(cv, info, top, strings, tone=1):
    """Turn views: the strings from the cups up to her neck, each (front column at the cup, front column at row 58)."""
    dy = info.sd[1]
    on = (part(info, "torso", "bust") | (cv.px[..., 3] > 0) & band(57, 62, dy)) & ~part(info, "near_arm", "head")
    for x0, x1 in strings:
        cv.px[line([(turned_x(info, x0, top, CHEST), top + dy), (turned_x(info, x1, 58, NECK), 58 + dy)]) & on] = col(B, tone)


def _sideways(info):
    import lily_tq as tq
    return info.joints is not None or tq.TURN >= 60


def _profile(cv, info, high, back, rim=None):
    """In profile: the near cup as one shape that covers her bust, its top edge rising from `high` in front to her shoulder,
    the band round her back (rows `back`) and the string from the shoulder up to her nape."""
    dy, arms = info.sd[1], part(info, "near_arm")
    body = part(info, "bust", "torso") & ~part(info, "head", "tail")
    ys, xs = np.nonzero(body & band(high, 76, dy))
    x0 = xs.min()
    cup = np.zeros((H, W), bool)
    end = max((np.nonzero(arms[y])[0][0] for y in range(high + dy, 77 + dy) if arms[y].any()), default=x0 + 14)
    for y in range(high - 5 + dy, 77 + dy):
        for x in range(x0, min(W, max(end, x0 + 13) + 1)):
            cup[y, x] = body[y, x] and y >= high + dy - (x - x0) * 0.55
    cv.paint(cup & ~arms, A)
    if rim:
        top = cup & ~arms & ~lo.moved(cup, (0, 1))
        cv.px[top] = col(B, rim)
    for y in range(back[0] + dy, back[1] + 1 + dy):
        row = np.nonzero(body[y])[0]
        for x in row[row > max(end, x0 + 13)]:
            if not arms[y, x]:
                cv.px[y, x] = col(A, 3 if y == back[1] + dy else 1)
    rows = np.nonzero(arms.any(1))[0]
    if len(rows):                                                   # the string: from behind the shoulder up over her neck
        y = rows[0]
        solid = (cv.px[..., 3] > 0) & ~arms
        row = np.nonzero(solid[y - 1])[0]
        if len(row):
            cv.px[line([(row[0] + 1, y - 1), (row[-1] - 1, y - 5)]) & solid] = col(B, 1)


def bikini_top_masks(cv, info):
    if _sideways(info):
        return _profile(cv, info, 68, (75, 76), rim=2)
    laid(cv, info, bikini_cups, CHEST, lambda t: (75, 76))
    _halter(cv, info, 64, ((30, 32), (41, 39)))


def bikini_brief(cv, info):
    m = on_body(poly((21, 86), (28, 88), (35.5, 89), (43, 88), (50, 86), (50, 90), (44, 93), (39, 98.5), (32, 98.5), (27, 93), (21, 90)), info)
    cv.paint(m, A)
    cv.px[on_body(line([(21, 86), (28, 88), (35, 89)]), info) & m] = col(B, 1)
    cv.px[on_body(line([(36, 89), (43, 88), (50, 86)]), info) & m] = col(B, 1)


def brief_masks(cv, info, front, behind, panel):
    """Side and turn views of a pair of briefs: they narrow evenly to where her legs meet, and tuck in there. panel: how
    much of the way to her hip the cloth reaches in front (the rest is a string)."""
    import lily_tq as tq
    dy, arms = info.sd[1], md.arms_of(info)
    if info.joints is not None:
        body = (part(info, "torso") | part(info, "near_leg") & ~md.kicked(info)) & ~(part(info, "tail") & ~part(info, "torso", "near_leg"))
        row = np.nonzero(body[88 + dy])[0]
        x0, x1 = row[0], row[-1]
        hip = x0 + 0.5 * (x1 - x0)
        front_end = x0 + (hip - x0) * (1 if panel == 1 else 0.5)
        whole, string = np.zeros((H, W), bool), np.zeros((H, W), bool)
        for x in range(x0 - 1, x1 + 3):
            if x <= front_end:                                  # the leg opening, from between her legs up to the hip
                low = 90 + 5 * (1 - np.clip((x - x0) / max(1.0, front_end - x0), 0, 1) ** 0.8)
                whole[86 + dy:int(round(low)) + 1 + dy, x] = True
            elif x >= hip:
                y0, y1 = behind(np.clip((x - hip) / max(1.0, x1 - hip), 0, 1) * 0.8 - (0 if panel == 1 else 0.1))
                (whole if y1 - y0 > 4 or panel == 1 else string)[int(y0) - 1 + dy:int(y1) + 1 + dy if y1 - y0 > 4 or panel == 1 else 88 + dy, x] = True
            else:
                string[86 + dy:88 + dy, x] = True
        whole &= body                                           # (not on the far leg: it goes in between them)
        t = Canvas()
        t.paint(whole, A)
        t.px[string & body] = col(B, 1)
        t.px[whole & ~lo.moved(whole, (0, 1))] = col(B, 1)
        m = (t.px[..., 3] > 0) & ~arms
        cv.px[m] = t.px[m]
        return
    body = part(info, "torso", "near_leg", "far_leg") & ~(part(info, "tail") & ~part(info, "torso", "near_leg"))
    inner = np.nonzero(part(info, "near_leg")[101 + dy])[0]
    row = np.nonzero(body[88 + dy])[0]
    if not len(inner) or not len(row):
        return laid(cv, info, front, HIPS, behind, legs=True)
    cx, turn = inner[0] - 0.5, np.radians(tq.TURN)
    left, right = row[0], row[0] + (np.sin(np.pi / 2 - turn) + 1) / 2 * (row[-1] - row[0])   # her far side, her near hip
    middle = row[0] + (np.sin(-turn) + 1) / 2 * (row[-1] - row[0])
    cloth_, string, back = (np.zeros((H, W), bool) for _ in range(3))
    for x in range(row[0], row[-1] + 1):
        if x > right:                                                                           # round her hip, to her back
            n = np.clip(2 * (x + 0.5 - row[0]) / (row[-1] - row[0] + 1) - 1, -1, 1)
            y0, y1 = behind(max(0.0, (np.arcsin(n) + turn) / (np.pi / 2) - 1))
            back[int(y0) + dy:int(y1) + 1 + dy, x] = True
            continue
        reach = max(4.0, (cx - left if x < cx else right - cx)) * panel
        t = max(0.0, abs(x - cx) - 2.5) / max(1.0, reach - 2.5)
        top = 86 + int(round(2 * max(0.0, 1 - ((x - middle) / max(4.0, middle - left if x < middle else right - middle)) ** 2)))
        if t <= 1:
            cloth_[top + dy:int(round(98 - (98 - 90) * t ** 0.75)) + 1 + dy, x] = True
        else:
            string[86 + dy:88 + dy, x] = True
    on = body & ~arms
    t = Canvas()                                                                                # (whole, then her arm over it)
    whole = cloth_ | back if panel == 1 else cloth_
    t.paint(whole & body, A)
    if panel < 1:
        t.px[back] = col(A, 2)
        t.px[back & ~lo.moved(back, (0, -1))] = col(A, 3)
        t.px[string] = col(B, 1)
    t.px[whole & body & ~lo.moved(whole, (0, 1))] = col(B, 1)
    m = on & (t.px[..., 3] > 0)
    cv.px[m] = t.px[m]


def bikini_bottom_masks(cv, info):
    brief_masks(cv, info, bikini_brief, lambda t: (86, 90 + 9 * t), 1.0)


def gold_cups(cv, info):
    m = poly((25.5, 66), (31, 64), (40, 64), (45.5, 66), (46.5, 71), (43, 76.5), (28, 76.5), (24.5, 71)) & ~ell(32.5, 60, 38.5, 70)
    cv.paint(on_body(m, info), A)
    for side in (lambda k: k, mirror):                                                          # gathered toward the ring
        for pts, tone in (([(33, 71), (28, 73)], 2), ([(32, 69), (28, 70)], 0)):
            cv.px[on_body(side(line(pts)), info) & m] = col(A, tone)
    put(cv, [(35, 71), (36, 71)], B, 0)


def gold_top_front(cv, info):
    gold_cups(cv, info)
    for x0, x1 in ((32, 39), (39, 32)):                                                         # the strings cross at her throat
        cv.px[line([(x0, 65), (x1, 58)])] = col(B, 2)


def gold_top_masks(cv, info):
    if _sideways(info):
        _profile(cv, info, 67, (71, 74))
        cloth_ = lo.is_mat(cv.px, A, (1,))
        xs = np.nonzero(cloth_.any(0))[0]
        if len(xs):
            cv.px[line([(xs[0] + 3, 71 + info.sd[1]), (xs[0] + 9, 69 + info.sd[1])]) & cloth_] = col(A, 0)
            cv.px[line([(xs[0] + 3, 73 + info.sd[1]), (xs[0] + 9, 72 + info.sd[1])]) & cloth_] = col(A, 2)
        return
    laid(cv, info, gold_cups, CHEST, lambda t: (71, 74))
    _halter(cv, info, 65, ((32, 39), (39, 32)), tone=2)


def gold_brief(cv, info):
    m = on_body(poly((26, 88), (35.5, 89.5), (45, 88), (39, 98.5), (32, 98.5)), info)
    cv.paint(m, A)
    for x0, x1 in ((21, 27), (50, 44)):
        cv.px[on_body(line([(x0, 86), (x1, 88)]), info)] = col(B, 1)
    cv.px[on_body(line([(33, 91), (35, 96)]), info) & m] = col(A, 0)


def gold_bottom_front(cv, info):
    gold_brief(cv, info)
    for side in (lambda k: k, mirror):                                                          # a bow on each hip
        for pts in ([(23, 87), (21, 91), (23, 93), (24, 88)], [(24, 88), (26, 92)], [(23, 88), (22, 96)]):
            cv.px[on_body(side(line(pts)), info)] = col(B, 1)
        cv.px[on_body(side(box(23, 87, 24, 88)), info)] = col(B, 0)


def gold_bottom_masks(cv, info):
    brief_masks(cv, info, gold_brief, lambda t: (86, 87 + 11 * t), 0.7)
    if not _sideways(info):
        return                                                      # (her arm hangs over the bow)
    arms, dy = md.arms_of(info), info.sd[1]
    if info.joints is None:
        x = int(round(md.carried_x(info, 47, 87, HIPS)))
    else:
        row = np.nonzero(part(info, "torso")[88 + dy])[0]
        x = int(round(row[0] + 0.45 * (row[-1] - row[0])))
    y = 87 + dy
    for pts, tone in (([(x, y + 1), (x - 1, y + 7)], 1), ([(x + 1, y + 1), (x + 3, y + 6)], 2)):    # the two ends, and the knot
        cv.px[line(pts) & ~arms] = col(B, tone)
    cv.px[box(x, y - 1, x + 2, y + 1) & ~arms] = col(B, 2)
    cv.px[box(x, y - 1, x + 1, y) & ~arms] = col(B, 0)


PIECES = {
    "basic_ringer": ("Ringer tee", "top", ringer_front, ringer_masks, dict(arm=dict(upper=(A, 0.7))), ("white", "teal")),
    "basic_stripes": ("Striped shirt", "top", stripes_front, stripes_masks, dict(arm=dict(upper=(A, 1.0), fore=(A, 0, 0.9))), ("cream", "navy")),
    "basic_hoodie": ("Hoodie", "top", hoodie_front, hoodie_masks, dict(arm=dict(upper=(A, 1.0), fore=(A, 0, 0.95))), ("sage", "cream")),
    "basic_shirt": ("Button-up shirt", "top", shirt_front, shirt_masks, dict(arm=dict(upper=(A, 1.0), fore=(A, 0, 0.4))), ("sky", "white")),
    "basic_cami": ("Camisole", "top", cami_front, cami_masks, {}, ("lilac", "white")),
    "basic_sweater": ("Knitted sweater", "top", sweater_front, sweater_masks, dict(arm=dict(upper=(A, 1.0), fore=(A, 0, 0.95))), ("mustard", "cream")),
    "basic_jeans": ("Jeans", "bottom", jeans_front, jeans_masks, dict(arms_front=True), ("denim", "sky")),
    "basic_shorts": ("Shorts", "bottom", shorts_front, shorts_masks, dict(arms_front=True), ("sand", "cream")),
    "basic_pleats": ("Pleated skirt", "bottom", pleats_front, pleats_masks, dict(arms_front=True), ("navy", "white")),
    "basic_long_skirt": ("Long skirt", "bottom", long_skirt_front, long_skirt_masks, dict(arms_front=True), ("forest", "mustard")),
    "basic_sundress": ("Sundress", "top bottom", sundress_front, sundress_masks, dict(arms_front=True), ("lemon", "white")),
    "basic_leggings": ("Leggings", "legs", leggings_front, leggings_masks, dict(arms_front=True), ("charcoal", "grey")),
    "basic_socks": ("Knee socks", "legs", socks_front, socks_masks, {}, ("white", "berry")),
    "basic_canvas": ("Canvas shoes", "feet", canvas_front, canvas_masks, {}, ("teal", "white")),
    "basic_ankle": ("Ankle boots", "feet", ankle_front, ankle_masks, {}, ("brown", "sand")),
    "basic_belt": ("Belt", "waist", belt_front, belt_masks, dict(arms_front=True), ("brown", "mustard")),
    "basic_bandana": ("Bandana", "neck", bandana_front, bandana_masks, {}, ("teal", "white")),
    "bikini_top": ("Bikini top", "top", bikini_top_front, bikini_top_masks, {}, ("white", "white")),
    "bikini_bottom": ("Bikini bottom", "bottom", bikini_brief, bikini_bottom_masks, dict(arms_front=True), ("white", "white")),
    "gold_bikini_top": ("Gold bikini top", "top", gold_top_front, gold_top_masks, {}, ("gold", "gold")),
    "gold_bikini_bottom": ("Gold bikini bottom", "bottom", gold_bottom_front, gold_bottom_masks, dict(arms_front=True), ("gold", "gold")),
}
LEGWEAR = {"basic_jeans", "basic_shorts", "basic_leggings"}        # trousers that spread over her sitting legs


lo.COVERS_LEGS |= LEGWEAR


# ------------------------------------------------------------------------------- from behind (the bin, the climb)
# Rows of the climbing figure: her waist is at 63, a belt 66-69, the hips widest at 75, knees at about 92 (lily_dive.body_back).
def back_top(end, sleeve, cuff=0, hem=0, after=None):
    def go(cv, info):
        body, arms = info["torso"] & md.rows(md.SHOULDERS, end), info["arms"] & md.rows(md.SHOULDERS, sleeve)
        cloth(cv, body | arms, A)
        if after:
            after(cv, body, arms)
        for m, last, trim in ((arms, sleeve, cuff), (body, end, hem)):
            if trim:
                recolour(cv, m & md.rows(last - trim + 1, last), A, B)
                cv.px[m & md.rows(last - trim, last - trim) & lo.is_mat(cv.px, A)] = col(A, 3)
            cv.px[m & md.rows(last, last) & (lo.is_mat(cv.px, A) | lo.is_mat(cv.px, B))] = col(B if trim else A, 3)
    return go


def _back_ring(cv, body, arms):
    cv.px[body & box(31, 44, 40, 45)] = col(B, 1)
    cv.px[body & box(31, 46, 40, 46)] = col(A, 2)
    md.back_form(cv, dict(torso=body), A)


def _back_stripes(cv, body, arms):
    for y in range(49, 66, 4):
        recolour(cv, body & ~arms & md.rows(y, y + 1), A, B)
        recolour(cv, arms & ~body & md.rows(y + 2, y + 3), A, B)


def _back_hood(cv, body, arms):
    m = poly((28, 43), (43, 43), (45, 48), (41, 55), (35.5, 58), (30, 55), (26, 48))
    cv.paint(m, A)
    cv.px[line([(29, 45), (35.5, 47), (42, 45)], 2)] = col(A, 3)
    cv.px[line([(35.5, 50), (35.5, 55)])] = col(A, 2)


def _back_collar(cv, body, arms):
    cv.paint(poly((29.5, 42), (41.5, 42), (43, 46), (35.5, 48), (28, 46)), A, rim=1)
    cv.px[body & box(26, 51, 45, 51)] = col(A, 2)                                               # the yoke


def _back_knit(cv, body, arms):
    for x in (30, 41):
        for y in range(50, 66):
            put(cv, [(x + (0, 1, 1, 0)[y % 4], y), (x + (1, 0, 0, 1)[y % 4] + 1, y)], A, 2 if y % 4 < 2 else 0)
    for x in range(29, 43):                                                                     # the rolled collar
        for y in range(41, 46):
            end = x in (29, 42)
            cv.px[y, x] = col(B, 3 if end or y == 45 else 2 if x % 3 == 0 or x > 39 else 0 if x < 32 else 1)


def back_cami(cv, info):
    m = info["torso"] & md.rows(50, 66)
    cloth(cv, m, A)
    cv.px[m & md.rows(50, 50)] = col(B, 1)
    cv.px[m & md.rows(66, 66)] = col(A, 3)
    for x0, x1 in ((28, 31), (43, 40)):
        cv.px[line([(x0, 45), (x1, 50)]) & info["torso"]] = col(B, 1)


def back_trousers(low, hem=0, belt=None, pockets=False):
    def go(cv, info):
        ends = np.full((H, W), low)      # the last row of each leg: a lifted foot stays bare
        yy, xx = np.mgrid[0:H, 0:W]
        for half in (xx < 36, xx >= 36):
            ys = np.nonzero((info["legs"] & half).any(1))[0]
            if len(ys):
                ends[half] = min(low, int(ys[-1]) - 7)
        bare = yy > ends
        m = md._shorts(cv, dict(info, legs=info["legs"] & ~bare, torso=info["torso"] & ~bare), A, low)
        cv.px[m & (yy == ends)] = col(A, 3)
        if pockets:
            for x in (27, 40):
                cv.px[line([(x, 72), (x + 4, 72), (x + 4, 77), (x + 2, 79), (x, 77), (x, 72)]) & m] = col(A, 3)
        if hem:
            recolour(cv, m & (yy > ends - hem), A, B)
            cv.px[m & (yy == ends - hem)] = col(A, 3)
        cv.px[m & md.rows(66, 66)] = col(belt or A, 0)
        cv.px[m & md.rows(69, 69)] = col(belt or A, 3)
    return go


def back_skirt(low, wide, trim, folds, belt=A, light=False, top=66, dots=False):
    """trim: (first, last row above the hem) in the second dye; folds: how far out each crease starts, -1 to 1."""
    def go(cv, info):
        m = poly((24.5, top), (46.5, top), (35.5 + wide, low), (35.5 - wide, low))
        cv.paint(m, A)
        for f in folds:
            for dx, tone in ((0, 2), (1, 0)) if light else ((0, 2),):
                cv.px[line([(35.5 + dx + f * 9, top + 5), (35.5 + dx + f * (wide - 2), low - 1)]) & m] = col(A, tone)
        if dots:
            for j, y in enumerate(range(top + 5, low - 2, 5)):
                put(cv, [(x, y) for x in range(20 + (j % 2) * 3, 52, 6) if m[y, x] and lo.is_mat(cv.px, A)[y, x]], B, 1)
        recolour(cv, m & md.rows(low - trim[0], low - trim[1]), A, B)
        cv.paint(poly((24.5, top - 0.5), (46.5, top - 0.5), (47.4, top + 3), (23.6, top + 3)), belt, rim=1)
    return go


def back_sundress(cv, info):
    back_skirt(89, 17, (1, 0), (-0.5, 0, 0.5), B, top=64, dots=True)(cv, info)
    m = info["torso"] & md.rows(50, 63)
    cloth(cv, m, A)
    cv.px[m & md.rows(50, 50)] = col(A, 3)
    for j, y in enumerate(range(53, 63, 5)):
        put(cv, [(x, y) for x in range(26 + (j % 2) * 3, 46, 6) if m[y, x]], B, 1)
    for x0, x1 in ((28, 31), (43, 40)):
        cv.px[line([(x0, 44), (x1, 50)], 2) & info["torso"]] = col(A, 1)


def back_socks(cv, info):
    m = info["legs"] & md.rows(88, H - 1)
    yy, xx = np.mgrid[0:H, 0:W]
    for half in (xx < 36, xx >= 36):                                # a lifted leg carries its sock up with it
        ys = np.nonzero((info["legs"] & half).any(1))[0]
        if len(ys):
            y0 = max(int(ys[-1]) - 21, 76)
            leg = info["legs"] & half & (yy >= y0)
            cloth(cv, leg, A)
            recolour(cv, leg & ((yy < y0 + 2) | (yy == y0 + 4)), A, B)


def back_belt(cv, info):
    cv.paint(info["torso"] & md.rows(66, 69), A, rim=1)


def back_bandana(cv, info):
    cv.paint(poly((28, 41), (43, 41), (43.5, 45), (27.5, 45)), A, rim=1)
    cv.paint(poly((33, 45), (35.5, 45), (34, 51), (31, 50)), A, rim=1)                          # its two ends
    cv.paint(poly((35.5, 45), (38, 45), (40, 50), (37, 51)), A, rim=1)
    cv.paint(box(34, 43, 37, 46), A, rim=1)                                                     # the knot
    put(cv, [(30, 43), (41, 43)], B, 1)


def back_shoes(depth):
    return lambda cv, info: md._back_shoes(cv, info["legs"], A, B, B, depth)


def bent_shoes(depth):
    return lambda cv, info: md._back_shoes(cv, info["hips"] | info["shins"], A, B, B, depth)


def _bent_feet(info):
    """Each half of her as she hangs over the rim, with the lowest row of its foot."""
    xx = np.mgrid[0:H, 0:W][1]
    for half in (xx < 36, xx >= 36):
        ys = np.nonzero(((info["hips"] | info["shins"]) & half).any(1))[0]
        if len(ys):
            yield half, int(ys[-1])


def bent_legs(low, hem=0):
    """Trousers while she hangs over the rim of the bin; low: how far below it they reach."""
    def go(cv, info):
        rim = info["rim"]
        for half, foot in _bent_feet(info):
            last = min(rim + low, foot - 8)                         # a kicked-up foot is bare too
            m = info["hips"] & half & md.rows(rim - 9, last)
            cloth(cv, m, A)
            cv.px[m & md.rows(rim - 7, rim - 7)] = col(A, 3)
            cv.px[line([(35.5, rim - 2), (35.5, last)]) & m] = col(A, 3)
            if hem:
                recolour(cv, m & md.rows(last - hem + 1, last), A, B)
            cv.px[m & md.rows(last, last)] = col(B if hem else A, 3)
    return go


def bent_skirt(low, trim, folds, belt=A, light=False, dots=False):
    def go(cv, info):
        rim = info["rim"]
        m = poly((24.5, rim - 9), (46.5, rim - 9), (51, rim - 4), (52.5, rim), (54, rim + low), (17, rim + low), (18.5, rim), (20, rim - 4))
        cv.paint(m, A)
        for f in folds:
            for dx, tone in ((0, 2), (1, 0)) if light else ((0, 2),):
                cv.px[line([(35.5 + dx + f * 10, rim - 5), (35.5 + dx + f * 16, rim + low - 1)]) & m] = col(A, tone)
        if dots:
            for j, y in enumerate(range(rim - 3, rim + low - 2, 5)):
                put(cv, [(x, y) for x in range(20 + (j % 2) * 3, 52, 6) if m[y, x]], B, 1)
        recolour(cv, m & md.rows(rim + low - trim[0], rim + low - trim[1]), A, B)
        cv.paint(poly((23.5, rim - 9), (47.5, rim - 9), (48.5, rim - 6), (22.5, rim - 6)), belt, rim=1)
    return go


def bent_socks(cv, info):
    for half, foot in _bent_feet(info):
        top = max(foot - 17, info["rim"] + 9)
        leg = (info["hips"] | info["shins"]) & half & md.rows(top, H - 1)
        cloth(cv, leg, A)
        recolour(cv, leg & md.rows(top, top + 1), A, B)


def back_bikini(y0, y1):
    """Her back in a bikini top: the band with a bow, and the strings tied at the nape."""
    def go(cv, info):
        cv.px[info["torso"] & md.rows(y0, y1)] = col(A, 1)
        cv.px[info["torso"] & md.rows(y1, y1)] = col(A, 3)
        for x, y in ((35, y0 - 1), (35, 43)):
            cv.px[line([(x, y), (x - 3, y + 1), (x - 3, y + 3), (x, y + 1), (x + 4, y + 3), (x + 4, y + 1), (x + 1, y)])] = col(B, 1)
            cv.px[box(x, y, x + 1, y + 1)] = col(B, 3)
        for a, b in (((29, 42), (34, 43)), ((42, 42), (37, 43))):
            cv.px[line([a, b]) & info["torso"]] = col(B, 1)
    return go


def _seat(cv, mask, y, tied):
    m = poly((20, y), (51, y), (51, y + 2 if tied else y + 4), (46, y + 8), (38, y + 14), (33, y + 14), (25, y + 8), (20, y + 2 if tied else y + 4)) & mask
    cloth(cv, m, A)
    cv.px[m & md.rows(int(y), int(y))] = col(B, 1)
    ends = m & ~lo.moved(m, (0, -1)) & lo.moved(mask, (0, -1))
    cv.px[ends] = col(A, 3)


def back_brief(tied):
    return lambda cv, info: _seat(cv, info["torso"] | info["legs"], 70, tied)


def bent_brief(tied):
    return lambda cv, info: _seat(cv, info["hips"], info["rim"] - 8, tied)


PLEATS = (-0.86, -0.57, -0.29, 0.0, 0.29, 0.57, 0.86)
BACK_BODY = {
    "basic_ringer": back_top(66, 57, cuff=2, after=_back_ring), "basic_stripes": back_top(66, 63, after=_back_stripes),
    "basic_hoodie": back_top(69, 65, cuff=2, hem=2, after=_back_hood), "basic_shirt": back_top(66, 60, cuff=2, after=_back_collar),
    "basic_cami": back_cami, "basic_sweater": back_top(69, 65, cuff=2, hem=2, after=_back_knit),
    "basic_jeans": back_trousers(102, 3, pockets=True), "basic_shorts": back_trousers(86, 2, pockets=True),
    "basic_pleats": back_skirt(85, 17, (4, 3), PLEATS, light=True), "basic_long_skirt": back_skirt(97, 17, (3, 0), (-0.6, -0.2, 0.2, 0.6), B),
    "basic_sundress": back_sundress, "basic_leggings": back_trousers(98, 2), "basic_socks": back_socks,
    "basic_canvas": back_shoes(8), "basic_ankle": back_shoes(12), "basic_belt": back_belt, "basic_bandana": back_bandana,
    "bikini_top": back_bikini(56, 57), "gold_bikini_top": back_bikini(53, 56), "bikini_bottom": back_brief(False), "gold_bikini_bottom": back_brief(True),
}
BACK_BENT = {
    "basic_jeans": bent_legs(20, 2), "basic_shorts": bent_legs(9, 2), "basic_leggings": bent_legs(17, 1),
    "basic_pleats": bent_skirt(10, (4, 3), PLEATS, light=True), "basic_long_skirt": bent_skirt(17, (3, 0), (-0.6, -0.2, 0.2, 0.6), B),
    "basic_sundress": bent_skirt(12, (1, 0), (-0.5, 0, 0.5), B, dots=True), "basic_socks": bent_socks,
    "basic_canvas": bent_shoes(6), "basic_ankle": bent_shoes(8), "basic_belt": ad.bent_belt(A),
    "bikini_bottom": bent_brief(False), "gold_bikini_bottom": bent_brief(True),
}


def _seamed(fn):
    """From behind her own dark line also runs inside the cloth, where a sleeve or the other leg meets it."""
    def go(cv, info):
        fn(cv, info)
        dye = lo.is_mat(cv.px, A) | lo.is_mat(cv.px, B)
        hers = (cv.px[..., :3] == lo.rgb(MAT["red"][3])).all(-1) & (cv.px[..., 3] > 0)
        n = sum(lo.moved(dye, d).astype(int) for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        cv.px[hers & (n >= 2)] = col(A, 3)
    return finish(go)


BACK_BODY = {id: _seamed(f) for id, f in BACK_BODY.items()}
BACK_BENT = {id: _seamed(f) for id, f in BACK_BENT.items()}


def register():
    import lily_items as li
    return li


# ------------------------------------------------------------------------------- review sheets
VIEWS = ("front", "turn", "side", "step")
_DRAWN = {}


def drawn(li, id):
    """This item's frames as the game's builder would draw them: standing, turning, two steps of the side walk."""
    if id not in _DRAWN:
        import lily_anim as la
        import lily_side as ls
        ls.use_variant("U6")                        # first: the turn poses light her by it too
        import lily_tq as tq
        import side_lighting as sl
        lo.activate(li.ITEMS[id])
        try:
            f = [np.array(la.frame(arm_pose=la.arms(l=(0.0, 0.0), r=(0.0, 0.6)), tail_pts=la.tail(1.6, 0.0)))]
            tq.TURN = la.TURN_STEPS[3][0]
            f.append(np.pad(tq.lit(la.TURN_STEPS[3][1]), ((0, 0), (la.PAD, la.PAD), (0, 0))))
            tq.TURN = 35.0
            ls.POUCH = False
            for n in (4, 0):
                px = ls.draw_side({"f": n / ls.WALK_FRAMES}, False).px.copy()
                masks = {k: v.copy() for k, v in ls.LAST.items() if isinstance(v, np.ndarray)}
                px = sl.light_pass(px, masks, **sl.VARIANTS["L1 front-like"])
                f.append(np.pad(px, ((0, 0), (la.PAD, la.PAD), (0, 0))))
        finally:
            lo.deactivate()
        for a in f:
            a[a[..., 3] == 0] = 0
        _DRAWN[id] = f
    return _DRAWN[id]


def dyed(px, a, b):
    """What the game will do: each marker tone for the swatch's, nothing else touched."""
    out = px.copy()
    for mark, swatch in ((A, a), (B, b)):
        for was, to in zip(MAT[mark], SWATCHES[swatch]):
            out[(px[..., :3] == lo.rgb(was)).all(-1) & (px[..., 3] > 1), :3] = lo.rgb(to)
    return out


def wearing(li, pieces, view):
    """pieces: {id: (main, trim)}; the rest of her own things stay on, as in the game."""
    import lily_items_build as build
    n = VIEWS.index(view)
    bare, seen = drawn(li, "bare")[n].copy(), lambda id: drawn(li, id)[n].copy()
    mine = build.compose(bare, [l for id in build.OWN_ITEMS if (l := build.layer(bare, seen(id))) is not None])
    lit = bare.copy()
    build.same_light(bare, mine, [])
    layers = []
    for id in li.hung(build.for_frame(build.loadout(list(pieces)), "walk_side_00.png" if n > 1 else "idle_00.png")):
        px = seen(id)
        build.same_light(lit.copy(), mine, [px])
        l = build.layer(bare, px)
        if l is not None:
            layers.append(dyed(l, *pieces[id]) if id in pieces else l)
    return build.compose(bare, layers)


def tile(img, px, at, scale, crop):
    x0, y0, x1, y1 = crop
    im = Image.fromarray(px[y0:y1, x0:x1], "RGBA")
    img.alpha_composite(im.resize((im.width * scale, im.height * scale), Image.NEAREST), at)


BACK, INK = (58, 62, 74, 255), (255, 226, 150, 255)
CROP = (18, 24, 86, 128)


def sheet_pieces(li):
    S, tw, th = 3, 68 * 3 * 3 + 20, 104 * 3 + 44
    ids = list(PIECES)
    rows = (len(ids) + 2) // 3
    img = Image.new("RGBA", (3 * tw + 10, rows * th + 10), BACK)
    d = ImageDraw.Draw(img)
    for i, id in enumerate(ids):
        x, y = 10 + (i % 3) * tw, 10 + (i // 3) * th
        for k, v in enumerate(("front", "turn", "step")):
            tile(img, wearing(li, {id: PIECES[id][5]}, v), (x + k * 68 * S, y), S, CROP)
        d.text((x + 6, y + 104 * S + 6), f"{PIECES[id][0]}  ({' / '.join(PIECES[id][5])})", fill=INK, font=lo.font(20))
    return img


OUTFITS = [
    ("Casual", dict(basic_ringer=("white", "cherry"), basic_jeans=("denim", "sky"), basic_canvas=("cherry", "white"))),
    ("Cosy", dict(basic_sweater=("cream", "sand"), basic_leggings=("charcoal", "grey"), basic_pleats=("rust", "cream"), basic_ankle=("brown", "sand"))),
    ("School", dict(basic_shirt=("white", "sky"), basic_pleats=("navy", "white"), basic_socks=("white", "navy"), basic_canvas=("black", "white"))),
    ("Sunny", dict(basic_sundress=("mint", "white"), basic_canvas=("white", "mint"))),
    ("Street", dict(basic_hoodie=("plum", "mint"), basic_shorts=("black", "mint"), basic_canvas=("mint", "white"))),
    ("Garden", dict(basic_cami=("cream", "sage"), basic_long_skirt=("sage", "cream"), basic_bandana=("berry", "white"))),
    ("Seaside", dict(basic_stripes=("white", "denim"), basic_shorts=("navy", "white"), basic_bandana=("cherry", "white"), basic_belt=("brown", "mustard"))),
    ("Dusk", dict(basic_hoodie=("charcoal", "berry"), basic_jeans=("black", "grey"), basic_ankle=("black", "berry"))),
]


def sheet_outfits(li):
    S, G, tw, th = 3, 2, 68 * 3 * 2 + 10, 104 * 3 + 44
    img = Image.new("RGBA", (4 * tw + 10, 2 * th + 10), BACK)
    d = ImageDraw.Draw(img)
    for i, (name, on) in enumerate(OUTFITS):
        x, y = 10 + (i % 4) * tw, 10 + (i // 4) * th
        for k, v in enumerate(("front", "side")):
            tile(img, wearing(li, on, v), (x + k * 68 * S, y), S, CROP)
        d.text((x + 6, y + 104 * S + 6), name, fill=INK, font=lo.font(20))
    return img


def sheet_swatches(li):
    """Every swatch as the main dye, with a trim that goes with it."""
    S, tw, th, per = 3, 68 * 3, 72 * 3 + 40, 8
    names = list(SWATCHES)
    rows = (len(names) + per - 1) // per
    img = Image.new("RGBA", (per * tw + 10, rows * th + 10), BACK)
    d = ImageDraw.Draw(img)
    for i, n in enumerate(names):
        x, y = 5 + (i % per) * tw, 5 + (i // per) * th
        trim = "charcoal" if n in ("white", "cream", "lemon", "mint", "sky", "pink", "lilac", "sand") else "white"
        tile(img, wearing(li, dict(basic_hoodie=(n, trim), basic_shorts=(n, trim)), "front"), (x, y), S, (18, 40, 86, 112))
        for k, tone in enumerate(SWATCHES[n]):
            d.rectangle((x + 10 + k * 16, y + 72 * S + 8, x + 25 + k * 16, y + 72 * S + 26), fill="#" + tone)
        d.text((x + 80, y + 72 * S + 5), n, fill=INK, font=lo.font(18))
    return img


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    items = register()
    for name, draw in (("pieces", sheet_pieces), ("outfits", sheet_outfits), ("swatches", sheet_swatches)):
        if not sys.argv[2:] or name in sys.argv[2:]:
            path = os.path.join(out, f"basics_{name}.png")
            draw(items).save(path)
            print(path)
