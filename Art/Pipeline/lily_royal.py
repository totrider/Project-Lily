"""The royal sets as single pieces in every view: crimson court, jade empress, night queen (front designs as approved on
the lily_wardrobe2 sheet). Built like lily_adventure: a front painter per body piece, a mask painter that lays it on a
side or turn frame, and the back views for the dive."""
import numpy as np

import lily_adventure as ad
import lily_modern as md
import lily_outfits as lo
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect
from lily_modern import H, SH, W, arms_of, band, cloth, col, on_body, part, put, wrap

box = lo.box
MAT.update({   # (highlight, base, shade, line)
    "r_crimson": ("e8555c", "b5263c", "7f1530", "3c0613"),
    "r_jade": ("62d3a4", "25996f", "156a50", "063326"),
    "r_night": ("5f68bc", "383f88", "23285a", "0e102e"),
    "r_violet": ("9a86d8", "6c58b0", "4b3a84", "231a48"),
    "r_silver": ("ffffff", "cdd6e8", "8d99b6", "424a66"),
})


# ------------------------------------------------------------------------------- shared
def bodice(cv, info, mat, neck, trim="brass"):
    """A fitted off-shoulder bodice: bare shoulders, a shaped neckline, nipped in at the waist."""
    m = poly((26, 63), (31, 61.5), (35.5, 65), (40, 61.5), (45, 63), (46.5, 69), (43, 79), (44.5, 86), (26.5, 86), (28, 79),
             (24.5, 69))
    cv.paint(on_body(m, info), mat)
    cv.px[on_body(line(neck), info)] = col(trim, 0)
    cv.px[on_body(line([(x, y + 1) for x, y in neck]), info)] = col(trim, 2)
    for x0, x1 in ((28, 31), (43, 40)):
        cv.px[on_body(line([(x0, 70), (x1, 81)]), info)] = col(mat, 2)


def gown(cv, info, mat, wide, shade, hem=118):
    """The long skirt: close at the hips, then flaring to the floor, her claws showing under the hem."""
    c = 35.5
    m = poly((26, 85), (45, 85), (47.5, 94), (c + wide - 3, 108), (c + wide, hem), (c - wide, hem), (c - wide + 3, 108),
             (23.5, 94))
    cv.paint(on_body(m, info), mat, shade=shade)
    return on_body(m, info)


def is_front(info):
    """The front view (slanted folds and the light on a slope break up when the design is wrapped round her)."""
    return bool(info.hands.any())


def skirt_masks(cv, info, front):
    """A floor-length skirt wrapped round her, with no specks of her showing through the middle of it."""
    painted = wrap(cv, info, front, loose=True, ragged=False)
    hers = (cv.px[..., 3] > 0) & ~painted & ~arms_of(info)        # her far thigh and its seam, showing through the middle
    for y in np.nonzero(painted.any(1))[0]:
        xs = np.nonzero(painted[y])[0]
        for left, right in zip(xs, xs[1:]):
            if 1 < right - left <= 11:
                gap = np.arange(left + 1, right)
                gap = gap[hers[y, gap]]
                cv.px[y, gap] = cv.px[y, left]
                painted[y, gap] = True
    return painted


def arm_pieces(info):
    for name in ("far_arm", "near_arm"):
        mine = part(info, name)
        if mine.any():
            yield mine & arms_of(info)


def bracelet_masks(cv, info, mat, gem, start, end):
    for mine in arm_pieces(info):
        band_ = ad.along_arm(info, start, end) & mine
        done = cloth(cv, band_, mat)
        ys, xs = np.nonzero(done)
        if gem and len(xs):
            put(cv, [(int(np.median(xs)), int(np.median(ys)))], gem, 0)
        cv.px[done & ad.along_arm(info, end - 0.03, end)] = col(mat, 3)


def bracelets_front(cv, info, mat, gem, top, bottom):
    yy, xx = np.mgrid[0:H, 0:W]
    done = cloth(cv, info.arms & band(top, bottom), mat)
    cv.px[done & (band(top, top) | band(bottom, bottom))] = col(mat, 3)
    for half in (xx < 36, xx >= 36):
        ys, xs = np.nonzero(done & half)
        if gem and len(xs):
            put(cv, [(int(np.median(xs)), int(np.median(ys)))], gem, 0)


def tail_ring(cv, tail, flip=False, shows=None, mat="brass", gem="r_jade", at=0.68):
    """A broad ring round her tail, set with one stone."""
    shows = tail if shows is None else shows
    if tail.sum() < 12:
        return
    pts, half = ad.spine(tail, flip)
    if len(pts) < 4:
        return
    i = int(at * (len(pts) - 2))
    d = pts[i + 1] - pts[i]
    d = d / max(1e-6, np.linalg.norm(d))
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx + 0.5 - pts[i][0], yy + 0.5 - pts[i][1]
    ring = tail & (np.abs(dx * d[0] + dy * d[1]) <= 1.7) & (np.hypot(dx, dy) <= half[i] + 3)
    t = Canvas()
    t.paint(ring, mat, rim=1)
    m = t.px[..., 3] > 0
    m &= shows & (md.skin(cv) | (cv.px[..., 3] == 0))
    cv.px[m] = t.px[m]
    x, y = int(pts[i][0]), int(pts[i][1])
    if m[y, x]:
        put(cv, [(x, y)], gem, 0)


def crown_views(front, side, far_dx=4):
    """The head piece for the front head, the side walk and the turned heads, the near horn coming out beside it."""
    def turned(dx, dy):
        def go(cv, ctx):
            t = Canvas()
            front(t, ctx)
            t.px[:] = np.roll(t.px, (dy, dx), axis=(0, 1))
            ad._horned(cv, t, md.turned_horn())
        return go

    def far(cv, ctx):
        t = Canvas()
        side(t, ctx)
        t.px[:] = np.roll(t.px, (-2, far_dx), axis=(0, 1))
        cv.blit(t)

    return dict(head=front, side=dict(head=side),
                tq_head={"H20": (None, turned(1, -1)), "H2": (None, turned(2, -1)), "H60": (None, far)})


SIDE_HORN = ((35, 39), (39, 36), (44, 34.5), (48, 35), (49.5, 38), (45, 39), (40, 40.5), (36, 41))


# ------------------------------------------------------------------------------- crimson court
CRIMSON_NECK = [(26, 63), (31, 61.5), (35.5, 65), (40, 61.5), (45, 63)]


def ermine(cv, info):
    cv.paint(poly((24.5, 59.5), (30, 58.5), (35.5, 61), (41, 58.5), (46.5, 59.5), (48.5, 64), (42, 62.5), (35.5, 64.5),
                  (29, 62.5), (22.5, 64)), "white2", rim=1)
    for x, y in ((25, 61), (29, 60), (42, 60), (46, 61), (32, 62), (39, 62)):
        put(cv, [(x, y), (x, y + 1)], "tee", 3)
    cv.paint(ell(34, 63.5, 37.5, 68), "red2", rim=1)


def crimson_body(cv, info):
    bodice(cv, info, "r_crimson", CRIMSON_NECK)
    ermine(cv, info)


def crimson_top_front(cv, info):
    crimson_body(cv, info)
    if info.hands.any():
        for side in (lambda m: m, mirror):                       # short puffed sleeves off the shoulder
            cv.paint(side(ell(19.5, 62, 28, 71)), "r_crimson", rim=1)
            cv.px[side(line([(20.5, 69), (26.5, 69.5)]))] = col("brass", 1)


def crimson_top_masks(cv, info):
    wrap(cv, info, crimson_body)
    ad.sleeve(cv, info, "r_crimson", 0.0, 0.2, edge=col("brass", 1))


def crimson_gown_front(cv, info):
    front = is_front(info)
    m = gown(cv, info, "r_crimson", 19.5, front)
    panel = on_body(poly((33, 86), (38, 86), (43, 117), (28, 117)), info)
    cv.paint(panel, "brass", outline=False, shade=front, rim=1)
    for y in range(92, 116, 5):                                   # dragon scales down the panel
        for x in range(29 + (y % 2) * 2, 43, 4):
            cv.px[line([(x, y), (x + 1.5, y + 1.5), (x + 3, y)]) & panel] = col("brass", 2)
    for x0, x1 in ((28, 23), (43, 48)) if front else ():
        cv.px[on_body(line([(x0, 93), (x1, 115)]), info)] = col("r_crimson", 2)
        cv.px[on_body(line([(x0 + 1, 93), (x1 + 1, 115)]), info)] = col("r_crimson", 0)
    cv.px[m & band(115, 116)] = col("brass", 1)
    cv.paint(on_body(poly((25.5, 84), (35.5, 87), (45.5, 84), (45.5, 87), (35.5, 90.5), (25.5, 87)), info), "brass", rim=1)
    cv.paint(ell(33.5, 85.5, 37.5, 90), "red2", rim=1)


def crimson_gown_masks(cv, info):
    skirt_masks(cv, info, crimson_gown_front)


def crimson_train_behind(cv):
    cv.paint(poly((25, 84), (46, 84), (58, 105), (62, 118), (50, 116), (35.5, 119), (20, 116), (11, 118), (14, 105)), "r_crimson")
    cv.px[line([(12, 117), (20, 115), (35.5, 118), (50, 115), (61, 117)])] = col("brass", 1)


def crimson_train_masks(cv, info):
    """In profile and turning: it falls from the back of her belt and trails along the ground behind her."""
    dx, dy = info.sd
    before = cv.px.copy()
    t = Canvas()
    t.paint(poly((43 + dx, 84 + dy), (49 + dx, 85 + dy), (54 + dx, 101), (62, 115), (68, 123), (58, 122), (51, 124), (46, 118),
                 (44 + dx, 102)), "r_crimson")
    t.px[line([(68, 122), (58, 121), (51, 123), (46, 117)], 1) & (t.px[..., 3] > 0)] = col("brass", 1)
    t.px[line([(49 + dx, 90 + dy), (58, 117)]) & (t.px[..., 3] > 0)] = col("r_crimson", 2)
    keep = (before[..., 3] > 0) & (part(info, "torso", "bust", "near_leg") | arms_of(info))
    t.px[keep] = 0
    cv.blit(t)


def bangles_front(cv, info):
    bracelets_front(cv, info, "brass", "red2", 79, 83)


def bangles_masks(cv, info):
    bracelet_masks(cv, info, "brass", "red2", 0.62, 0.74)


def crown(cv, head):
    cv.paint(poly((27, 37), (26.5, 28), (30.5, 32.5), (32, 27), (34, 31), (35.5, 24), (37, 31), (39, 27), (40.5, 32.5),
                  (44.5, 28), (44, 37), (35.5, 35.5)), "brass", rim=1)
    cv.paint(ell(33.8, 31.5, 37.2, 35.5), "red2", rim=1)
    put(cv, [(29, 35), (30, 35), (41, 35), (42, 35)], "gem", 0)


def side_crown(cv, info):
    t = Canvas()
    t.paint(poly((27, 39), (26, 29), (30.5, 33.5), (32.5, 27), (35, 32), (38, 25.5), (40, 32), (44, 28.5), (43.5, 39.5),
                 (38, 36.5), (31, 37), (27.5, 38.5)), "brass", rim=1)
    t.paint(ell(29, 33.5, 32.5, 37), "red2", rim=1)
    put(t, [(37, 35), (38, 35)], "gem", 0)
    ad._horned(cv, t, poly(*SIDE_HORN))


def crown_set():
    return crown_views(crown, side_crown)


# ------------------------------------------------------------------------------- jade empress
def jade_body(cv, info):
    m = poly((27.5, 57.5), (35.5, 60), (43.5, 57.5), (45.5, 63), (46.5, 70), (43, 79), (44.5, 86), (26.5, 86), (28, 79),
             (24.5, 70), (25.5, 63))
    cv.paint(on_body(m, info), "r_jade")
    cv.paint(on_body(poly((30.5, 56.5), (35.5, 59), (40.5, 56.5), (41, 60), (35.5, 63), (30, 60)), info), "brass", rim=1)
    cv.px[on_body(line([(35.5, 63), (35.5, 66), (42, 74), (43, 79)]), info)] = col("brass", 1)        # crossed front
    for x, y in ((37, 67), (40, 71), (42, 75)):
        put(cv, [(x, y)], "brass", 0)


def hanging_sleeve(cv, arm, hands):
    """A long sleeve over one arm, its cloth hanging open below the elbow; her hand comes out of it."""
    arm = arm & ~hands
    ys, xs = np.nonzero(arm)
    if not len(ys):
        return
    out = -1 if xs.mean() < 36 else 1
    low = arm & (np.mgrid[0:H, 0:W][0] >= int(ys.min() + 0.5 * (ys.max() - ys.min())))
    drape = low.copy()
    for down in range(0, 11):
        drape |= lo.moved(low, (out * min(3, down // 3), down))
    drape &= ~hands
    t = Canvas()
    t.paint(drape, "r_jade", rim=1)
    hem = drape & ~lo.moved(drape, (0, -1))
    t.px[hem] = col("brass", 1)
    cloth(cv, arm, "r_jade")
    around = grow(arm) & ~arm & ~hands & lo.is_mat(cv.px, "r_jade")
    cv.px[around] = col("r_jade", 3)
    empty = (cv.px[..., 3] == 0) | md.skin(cv)
    m = (t.px[..., 3] > 0) & (empty | low)
    cv.px[m] = t.px[m]


def jade_top_front(cv, info):
    jade_body(cv, info)
    for half in (np.mgrid[0:H, 0:W][1] < 36, np.mgrid[0:H, 0:W][1] >= 36):
        hanging_sleeve(cv, info.arms & half & band(58, 80), info.hands)


def jade_top_masks(cv, info):
    wrap(cv, info, jade_body)
    hands = ad.along_arm(info, 0.76, 1.01)
    for mine in arm_pieces(info):
        hanging_sleeve(cv, ad.along_arm(info, 0.0, 0.76) & mine, hands)


def jade_skirt_front(cv, info):
    front = is_front(info)
    m = gown(cv, info, "r_jade", 16.5, front)
    cv.paint(on_body(poly((31.5, 87), (39.5, 87), (41, 108), (35.5, 113), (30, 108)), info), "cream2", shade=front, rim=1)
    cv.px[on_body(line([(30.5, 107), (35.5, 111.5), (40.5, 107)]), info)] = col("brass", 1)
    for y in (94, 100):
        cv.px[on_body(line([(33, y), (35.5, y - 2), (38, y), (35.5, y + 2), (33, y)]), info)] = col("r_jade", 1)
    for x in range(20, 52, 5):                                    # cloud curls along the hem
        cv.px[line([(x, 115), (x + 1.5, 113), (x + 3, 115)]) & m] = col("brass", 0)
    cv.px[m & band(116, 117)] = col("brass", 2)
    cv.paint(on_body(rect(26, 82.5, 45, 87.5), info), "brass", rim=1)          # the broad sash
    cv.px[on_body(box(26, 85, 45, 86), info)] = col("red2", 1)
    cv.paint(ell(33.5, 83, 37.5, 88), "r_jade", rim=1)
    cv.px[line([(35.5, 88), (35.5, 92)])] = col("red2", 1)
    cv.paint(poly((34, 92), (37, 92), (37.5, 96), (33.5, 96)), "red2", rim=1)


def jade_skirt_masks(cv, info):
    skirt_masks(cv, info, jade_skirt_front)


def jade_bangles_front(cv, info):
    bracelets_front(cv, info, "r_jade", None, 80, 83)


def jade_bangles_masks(cv, info):
    bracelet_masks(cv, info, "r_jade", None, 0.64, 0.74)


def jade_ring_front(cv, info):
    tail_ring(cv, info.tail_whole, shows=info.tailm)


def jade_ring_masks(cv, info):
    tail_ring(cv, part(info, "tail"))


def headdress(cv, head):
    cv.paint(poly((25.5, 36.5), (31, 34), (35.5, 33.5), (40, 34), (45.5, 36.5), (45, 38), (35.5, 36), (26, 38)), "brass", rim=1)
    cv.paint(poly((31, 34), (30, 28), (33, 30), (35.5, 23), (38, 30), (41, 28), (40, 34)), "brass", rim=1)
    cv.paint(ell(33.5, 28.5, 37.5, 34), "r_jade", rim=1)
    for side in (lambda m: m, mirror):                            # pins with strings of beads
        cv.paint(side(poly((27, 35), (19, 30), (21, 33), (26, 37))), "brass", rim=1)
        cv.px[side(line([(21, 33), (21, 41)]))] = col("brass", 2)
        cv.paint(side(ell(19.5, 40, 23, 43.5)), "r_jade", rim=1)


def side_headdress(cv, info):
    t = Canvas()
    t.paint(poly((27, 39.5), (31, 36.5), (36, 35.5), (43, 37), (43, 39.5), (36, 38), (31, 39), (28, 41.5)), "brass", rim=1)
    t.paint(poly((28, 36.5), (26, 29), (30, 31.5), (31, 23.5), (34, 30.5), (37.5, 28), (37, 36)), "brass", rim=1)
    t.paint(ell(29, 30, 33.5, 36), "r_jade", rim=1)
    ad._horned(cv, t, poly(*SIDE_HORN))
    cv.paint(poly((39, 37), (46.5, 33), (45, 36.5), (40.5, 39)), "brass", rim=1)         # the pin through the back
    cv.px[line([(45, 35), (45, 41)])] = col("brass", 2)
    cv.paint(ell(43.5, 40, 47, 43.5), "r_jade", rim=1)


def headdress_set():
    views = crown_views(headdress, side_headdress)

    def turned(dx, dy):
        def go(cv, ctx):
            t = Canvas()
            headdress(t, ctx)
            t.px[:] = np.roll(t.px, (dy, dx), axis=(0, 1))
            t.px[:, 43 + dx:] = 0                                 # the far pin and string are behind her near horn
            ad._horned(cv, t, md.turned_horn())
        return go

    views["tq_head"].update({"H20": (None, turned(1, -1)), "H2": (None, turned(2, -1))})
    def far(cv, ctx):
        t = Canvas()
        side_headdress(t, ctx)
        t.px[:] = np.roll(t.px, (-2, 2), axis=(0, 1))
        cv.blit(t)

    views["tq_head"]["H60"] = (None, far)
    return views


# ------------------------------------------------------------------------------- night queen
NIGHT_NECK = [(26, 63), (31, 62), (35.5, 69), (40, 62), (45, 63)]


def night_body(cv, info):
    bodice(cv, info, "r_night", NIGHT_NECK, trim="r_silver")
    cv.px[on_body(line([(30, 58), (26, 63)]) | line([(41, 58), (45, 63)]), info)] = col("r_silver", 2)
    cv.px[on_body(line([(30, 58), (32, 61), (35.5, 63), (39, 61), (41, 58)]), info)] = col("r_silver", 0)
    cv.paint(poly((35.5, 62), (38, 65), (35.5, 69), (33, 65)), "gem", rim=1)


def night_top_masks(cv, info):
    wrap(cv, info, night_body)


def night_gown_front(cv, info):
    front = is_front(info)
    m = gown(cv, info, "r_night", 20.5, front)
    over = poly((26, 86), (33, 86), (24, 117), (15.5, 117), (20, 100))
    for side in (lambda a: a, mirror):
        cv.paint(side(over) & m, "r_violet", outline=False, shade=front, rim=1)
        if front:
            cv.px[side(line([(33, 87), (24, 116)])) & m] = col("r_silver", 1)
    cv.px[m & band(116, 117)] = col("r_silver", 2)
    if front:
        for x, y in ((35, 96), (31, 108), (40, 103), (37, 113), (19, 112), (52, 111), (27, 98)):
            put(cv, [(x, y)], "r_silver", 0)
        for x, y in ((36, 105), (23, 108), (47, 98)):
            star(cv, x, y)
    cv.paint(on_body(poly((26, 83.5), (35.5, 87.5), (45, 83.5), (45, 86), (35.5, 90), (26, 86)), info), "r_silver", rim=1)


def star(cv, x, y):
    put(cv, [(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], "butter", 1)


def night_gown_masks(cv, info):
    painted = skirt_masks(cv, info, night_gown_front)
    dx, dy = info.sd
    inner = painted & lo.moved(painted, (2, 0)) & lo.moved(painted, (-2, 0))
    for x, y, big in ((36, 97, False), (44, 104, True), (33, 108, False), (48, 112, False), (39, 114, False),
                      (30, 101, True)):
        x, y = x + dx, y + dy
        if 0 <= x < W - 1 and 0 < y < H - 1 and inner[y - 1:y + 2, x].all():
            if big:
                star(cv, x, y)
            else:
                put(cv, [(x, y)], "r_silver", 0)


def night_cape_behind(cv):
    cv.paint(poly((13, 50), (27, 57), (31, 60), (40, 60), (44, 57), (58, 50), (52, 68), (56, 98), (60, 118), (49, 114),
                  (35.5, 118), (22, 114), (11, 118), (15, 98), (19, 68)), "r_violet")
    cv.px[line([(13.5, 50.5), (27, 57), (31, 60)]) | line([(57.5, 50.5), (44, 57), (40, 60)])] = col("r_silver", 1)
    cv.px[line([(12, 117), (22, 113), (35.5, 117), (49, 113), (59, 117)])] = col("r_silver", 2)


_cloak = lo.side_cloak("r_violet", 116)


def night_cape_masks(cv, info):
    _cloak(cv, info)
    dx, dy = info.sd
    before = cv.px.copy()                                         # the standing collar behind her neck
    cv.paint(poly((42 + dx, 58 + dy), (55 + dx, 46 + dy), (52 + dx, 58 + dy), (50 + dx, 64 + dy), (44 + dx, 62 + dy)),
             "r_violet", rim=1)
    cv.px[line([(43 + dx, 58 + dy), (55 + dx, 46.5 + dy)])] = col("r_silver", 1)
    keep = (before[..., 3] > 0) & (arms_of(info) | md.skin(lo_canvas(before)))
    cv.px[keep] = before[keep]


def lo_canvas(px):
    t = Canvas()
    t.px[:] = px
    return t


def gloves_front(cv, info):
    done = cloth(cv, (info.arms | info.hands) & band(72, H), "r_night")
    cv.px[done & band(72, 73)] = col("r_silver", 1)


def gloves_masks(cv, info):
    done = cloth(cv, ad.along_arm(info, 0.45, 1.01), "r_night")
    cv.px[done & ad.along_arm(info, 0.45, 0.5)] = col("r_silver", 1)


def point(cv, x, top, base):
    cv.paint(poly((x - 1, base), (x + 0.5, top - 1), (x + 2, base)), "r_silver", rim=1)


def tiara(cv, head):
    cv.px[line([(26, 38), (29, 35.5), (32, 34.5), (35.5, 34), (39, 34.5), (42, 35.5), (45, 38)], 2)] = col("r_silver", 1)
    for x, top in ((29, 31), (42, 31), (32, 29), (39, 29)):
        point(cv, x, top, 35.5)
    moon = ell(30.5, 22.5, 40.5, 32.5) & ~ell(31.5, 20, 39.5, 29)
    cv.paint(moon, "r_silver", rim=1)
    cv.paint(ell(33.8, 31, 37.2, 35), "gem", rim=1)


def side_tiara(cv, info):
    t = Canvas()
    t.paint(poly((26.5, 39.5), (30, 36), (36, 34.5), (43, 36.5), (43, 39), (36, 37.5), (31, 38.5), (27.5, 41.5)), "r_silver",
            rim=1)
    for x, top, y in ((33, 30, 36), (37, 31, 36), (41, 33, 37)):
        point(t, x, top, y)
    t.paint(ell(22.5, 24.5, 31.5, 34.5) & ~ell(24.5, 21.5, 33.5, 31), "r_silver", rim=1)     # the moon, seen aslant
    t.paint(ell(27, 34, 31, 38.5), "gem", rim=1)
    ad._horned(cv, t, poly(*SIDE_HORN))


def tiara_set():
    return crown_views(tiara, side_tiara)


# ------------------------------------------------------------------------------- from behind (the dive)
def _back_bodice(cv, info, mat, trim):
    cloth(cv, info["torso"] & md.rows(52, 74), mat)
    cv.px[info["torso"] & md.rows(52, 52)] = col(trim, 1)
    for y in range(55, 70, 3):                                    # laced up the back
        put(cv, [(34, y), (37, y), (35, y + 1), (36, y + 1)], trim, 1)


def back_crimson_top(cv, info):
    _back_bodice(cv, info, "r_crimson", "brass")
    cloth(cv, info["arms"] & md.rows(md.SHOULDERS, 53), "r_crimson")
    cv.px[info["arms"] & md.rows(53, 53)] = col("brass", 1)
    cv.paint(poly((24, 42), (47, 42), (50, 53), (35.5, 58), (21, 53)) & (info["torso"] | info["arms"]), "white2", rim=1)
    for x, y in ((27, 49), (33, 52), (39, 52), (44, 49), (36, 48)):
        put(cv, [(x, y), (x, y + 1)], "tee", 3)


def _back_gown(cv, mat, trim, low):
    skirt = poly((25, 80), (46, 80), (56, low), (15, low))
    cv.paint(skirt, mat)
    for a, b in (((29, 85), (22, low - 3)), ((42, 85), (49, low - 3)), ((35.5, 86), (35.5, low - 3))):
        cv.px[line([a, b])] = col(mat, 2)
    cv.px[skirt & md.rows(low - 3, low - 2)] = col(trim, 1)
    return skirt


def back_crimson_gown(cv, info):
    _back_gown(cv, "r_crimson", "brass", 104)
    cv.paint(poly((25, 79), (46, 79), (46.6, 83), (24.4, 83)), "brass", rim=1)


def back_crimson_train(cv, info):
    m = poly((30, 70), (41, 70), (45, 76), (52, 92), (57, 107), (46, 105), (35.5, 109), (25, 105), (14, 107), (19, 92), (26, 76))
    cv.paint(m, "r_crimson")
    cv.px[line([(15, 106), (25, 103), (35.5, 107), (46, 103), (56, 106)])] = col("brass", 1)
    for a, b in (((31, 82), (24, 101)), ((40, 82), (47, 101))):
        cv.px[line([a, b]) & m] = col("r_crimson", 2)


def back_jade_robe(cv, info):
    cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 84), "r_jade")
    cloth(cv, info["arms"] & md.rows(md.SHOULDERS, 70), "r_jade")
    yy, xx = np.mgrid[0:H, 0:W]
    for half in (xx < 36, xx >= 36):
        hanging_sleeve(cv, info["arms"] & half & md.rows(46, 66), info["hands"])
    cv.paint(poly((30, 43), (41, 43), (40, 48), (31, 48)) & info["torso"], "brass", rim=1)
    cv.px[line([(35.5, 50), (35.5, 76)]) & info["torso"]] = col("r_jade", 2)


def back_jade_skirt(cv, info):
    _back_gown(cv, "r_jade", "brass", 103)
    cv.paint(poly((25, 78), (46, 78), (46.8, 84), (24.2, 84)), "brass", rim=1)
    cv.px[box(25, 80, 46, 81)] = col("red2", 1)
    cv.paint(poly((35.5, 81), (29, 79), (29.5, 85), (35.5, 83), (41.5, 85), (42, 79)), "red2", rim=1)     # the sash's knot


def back_night_bodice(cv, info):
    _back_bodice(cv, info, "r_night", "r_silver")


def back_night_gown(cv, info):
    skirt = _back_gown(cv, "r_night", "r_silver", 104)
    for x, y in ((30, 92), (41, 99), (26, 103), (45, 90), (35, 106)):
        put(cv, [(x, y)], "r_silver", 0)
    put(cv, [(32, 98), (31, 99), (32, 99), (33, 99), (32, 100)], "butter", 1)
    cv.paint(poly((25, 79), (46, 79), (46.6, 82.5), (24.4, 82.5)) & skirt, "r_silver", rim=1)


def back_night_cape(cv, info):
    m = poly((19, 42), (30, 49), (41, 49), (52, 42), (49, 60), (54, 88), (58, 106), (47, 103), (35.5, 107), (24, 103),
             (13, 106), (17, 88), (22, 60))
    cv.paint(m, "r_violet")
    cv.px[line([(19.5, 42.5), (30, 49), (41, 49), (51.5, 42.5)])] = col("r_silver", 1)
    cv.px[line([(14, 105), (24, 101), (35.5, 105), (47, 101), (57, 105)])] = col("r_silver", 2)
    for a, b in (((31, 54), (25, 101)), ((40, 54), (46, 101))):
        cv.px[line([a, b]) & m] = col("r_violet", 2)


def _back_bands(cv, info, mat, gem):
    ys = np.nonzero(info["hands"].any(1))[0]
    if not len(ys):
        return
    top = int(ys[0])
    m = info["arms"] & md.rows(top - 5, top - 1)
    cloth(cv, m, mat)
    cv.px[m & (md.rows(top - 5, top - 5) | md.rows(top - 1, top - 1))] = col(mat, 3)
    if gem:
        cv.px[m & md.rows(top - 3, top - 3) & (np.mgrid[0:H, 0:W][1] % 3 == 0)] = col(gem, 0)


def back_bangles(cv, info):
    _back_bands(cv, info, "brass", "red2")


def back_jade_bangles(cv, info):
    _back_bands(cv, info, "r_jade", None)


def back_gloves(cv, info):
    ys = np.nonzero(info["hands"].any(1))[0]
    if not len(ys):
        return
    top = int(ys[0]) - 12
    m = (info["arms"] | info["hands"]) & md.rows(top, H - 1)
    cloth(cv, m, "r_night")
    cv.px[m & md.rows(top, top + 1)] = col("r_silver", 1)


def back_jade_ring(cv, info):
    tail_ring(cv, info["tail"], flip=True)


def back_crown(cv, ctx):
    """The same crown as everywhere else (lily_hats), seen from behind: the red jewel faces away."""
    import lily_hats
    lily_hats.royal_crown(cv, "back", ctx.head)


def back_headdress(cv, ctx):
    headdress(cv, None)


def back_tiara(cv, ctx):
    cv.px[line([(26, 37), (30, 35), (35.5, 34), (41, 35), (45, 37)], 2)] = col("r_silver", 1)
    for x, top in ((29, 31), (42, 31), (32, 29), (39, 29)):
        point(cv, x, top, 35.5)


def bent_gown(mat, trim):
    return md.bent_skirt(mat, trim, trim, False)


BACK_BODY = {"crimson_bodice": back_crimson_top, "crimson_gown": back_crimson_gown,
             "crimson_bangles": back_bangles, "jade_robe": back_jade_robe, "jade_skirt": back_jade_skirt,
             "jade_bangles": back_jade_bangles, "night_bodice": back_night_bodice, "night_gown": back_night_gown,
             "night_gloves": back_gloves}
BACK_OVER_TAIL = {"jade_tail_ring": back_jade_ring, "crimson_train": back_crimson_train,     # her tail is under
                  "night_cape": back_night_cape}                                            # the cape and the train
BACK_BENT = {"crimson_gown": bent_gown("r_crimson", "brass"), "jade_skirt": bent_gown("r_jade", "brass"),
             "night_gown": bent_gown("r_night", "r_silver")}
BACK_HEADS = {"royal_crown": back_crown, "jade_headdress": back_headdress, "moon_tiara": back_tiara}
