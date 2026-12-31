"""The seven skill outfits as single pieces in every view (front designs as approved on the lily_skillwear sheet):
miner, chef, explorer, smith, brawler, angler, scrounger. Built like lily_adventure: a front painter per body piece and
a mask painter that lays it on a side or turn frame, then the views from behind."""
import math
import numpy as np

import lily_adventure as ad
import lily_base2 as lb
import lily_heads
import lily_capes                                   # noqa: F401  (registers the cape colours c_*)
import lily_modern as md
import lily_nods as nods
import lily_outfits as lo
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect
from lily_modern import H, W, arms_of, band, cloth, col, front_legs, kicked, on_body, part, put, wrap

box = lo.box
BOTH = (lambda m: m, mirror)
MAT.update({
    "c_hat": ("ffe98a", "f0c230", "bd8c14", "5a3c04"),
    "c_khaki": ("e2d2a0", "c2ac72", "917e4c", "463a1c"),
    "c_hide": ("b07848", "87532c", "5f381a", "2c170a"),
    "c_wader": ("b4ba72", "7f8a48", "57622e", "262c10"),
    "c_rubber": ("6c6a5c", "47463c", "2f2e27", "131209"),
})


# ------------------------------------------------------------------------------- shared
def shirt(cv, info, m, mat, sleeve_end):
    """A top over her trunk with sleeves down to a row (front view)."""
    cv.paint(on_body(m, info), mat)
    sleeve = (grow(info.arms) | ell(21, 59, 30, 68) | ell(41, 59, 50, 68)) & band(58, 90) & (md.sleeve_rows() <= sleeve_end)
    cloth(cv, sleeve, mat)
    md.one_cloth(cv, mat)
    cv.px[md.sleeve_part(info) & (md.sleeve_rows() >= sleeve_end - 1) & (md.sleeve_rows() <= sleeve_end) & lo.is_mat(cv.px, mat)] = col(mat, 3)


def shirt_masks(cv, info, front, mat, reach):
    wrap(cv, info, front)
    ad.sleeve(cv, info, mat, 0.0, reach)


# Cloth that ends somewhere on her legs (a hem, a sock, wraps, stripes) is measured along each leg in the side walk, as
# the stockings and leg warmers are (lily_outfits.along_leg): painted by rows, her legs would slide through it. Heights
# are given as the rows of the front view; JOINT_ROWS are the rows of her hip, knee, hock and toes (a digitigrade leg
# is much longer along its bones than it is high, so each stretch is measured between its own two joints).
HIP = 97
JOINT_ROWS = (HIP, 110, 117, 126)


def along_whole_leg(joints):
    """For every pixel: the front-view row it matches, going from the hip along thigh, shin and foot, and how far to the
    side of the bone it is. -99 where it is beside none of them."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    best, down, across = np.full((H, W), 1e9), np.full((H, W), -99.0), np.zeros((H, W))
    for a, b, top, end in zip(joints, joints[1:], JOINT_ROWS, JOINT_ROWS[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        long = np.hypot(dx, dy)
        t = np.clip(((xx + 0.5 - a[0]) * dx + (yy + 0.5 - a[1]) * dy) / (long * long), 0.0, 1.0)
        ex, ey = xx + 0.5 - a[0] - t * dx, yy + 0.5 - a[1] - t * dy
        dist = np.hypot(ex, ey)
        near = (dist < best) & (dist <= 9.0)
        best[near] = dist[near]
        down[near] = top + t[near] * (end - top)
        across[near] = ((ex * dy - ey * dx) / long)[near]
    return down, across


def leg_places(info):
    """(front-view row, offset across the leg) for every pixel of her legs, however she stands."""
    yy, xx = np.mgrid[0:H, 0:W]
    if getattr(info, "legs", None):
        row, across = np.full((H, W), -99.0), np.zeros((H, W))
        for name, joints in (("far_leg", info.legs[1]), ("near_leg", info.legs[0])):
            down, off = along_whole_leg(joints)
            m = part(info, name) & (down > -99)
            row[m], across[m] = down[m], off[m]
        return np.floor(row).astype(int), np.floor(across).astype(int)
    lift = np.where(xx < 36, getattr(info, "lift_l", 0), getattr(info, "lift_r", 0))      # a lifted foot takes its cloth along
    return yy + lift - getattr(info, "sd", (0, 0))[1], xx


def between(info, y0, y1):
    """The part of her legs from one height to another."""
    row, _ = leg_places(info)
    return ad.hips_of(info) & part(info, "near_leg", "far_leg") & (row >= y0) & (row <= y1)


def lifted(info, y0, y1):
    """Front view: the same, each side following its own foot."""
    yy, xx = np.mgrid[0:H, 0:W]
    lift = np.where(xx < 36, info.lift_l, info.lift_r)
    return front_legs(info, y0) & (yy >= y0 - lift) & (yy <= y1 - lift)


def cover(cv, info, mat, low, top=83):
    """Trousers or shorts on the front view: her legs from under the belt down, behind her arms."""
    pale = lo.is_mat(cv.px, "cream")
    yy, xx = np.mgrid[0:H, 0:W]
    hem = low - np.where(xx < 36, info.lift_l, info.lift_r)
    done = cloth(cv, on_body(front_legs(info, top, False) & (yy >= top) & (yy <= hem), info), mat)
    cv.px[done & pale] = col(mat, 1)
    cv.px[done & (yy == hem)] = col(mat, 3)
    to_thigh_edge(cv, info, mat, top, low - 6)
    tail_line(cv, info, mat, info.tail_whole if info.tail_whole is not None else info.tailm, top, low - 6)


def to_thigh_edge(cv, info, mat, y0, y1):
    """Front view: the tail's area reaches over the edge of her thigh, which stands in front of it: the cloth goes on to
    the thigh's own outline."""
    cloth_, held = lo.is_mat(cv.px, mat), grow(info.arms) | info.hands
    for y in range(y0, y1 + 1):
        xs = np.nonzero(cloth_[y])[0]
        if not len(xs):
            continue
        for x in range(xs[-1] + 1, xs[-1] + 5):
            r, g, b, a = (int(v) for v in cv.px[y, x])
            if held[y, x] or not a or r < 2 * g or r < 2 * b:
                break
            if r < 150:                                             # her outline
                cv.px[y, xs[-1] + 1:x] = col(mat, 2)
                cv.px[y, x] = col(mat, 3)
                break


def cover_masks(cv, info, mat, low, top=80):
    pale = lo.is_mat(cv.px, "cream")
    row, _ = leg_places(info)
    seat = ad.hips_of(info) & band(top, HIP - 2, info.sd[1]) & ~between(info, HIP, 999)
    seat |= part(info, "torso") & ~arms_of(info) & band(top, HIP + 6, info.sd[1])                # her rump, down to the tail
    done = cloth(cv, seat | between(info, HIP - 4, low), mat)
    cv.px[done & pale] = col(mat, 1)
    if info.joints is None:
        turned_legs(cv, info, mat, done, low)
    tail_line(cv, info, mat, part(info, "tail"), top, low - 6)
    cv.px[done & (row == low) & part(info, "near_leg", "far_leg")] = col(mat, 3)


def tail_line(cv, info, mat, tail, y0, y1):
    """Where the tail comes out behind her, the dark line between it and the cloth is the cloth's, not her own red."""
    c = lo.is_mat(cv.px, mat)
    r, g, b = (cv.px[..., i].astype(int) for i in range(3))
    dark = (cv.px[..., 3] > 0) & (r < 150) & (r > 2 * g) & (r > 2 * b)
    beside = lo.moved(c, (1, 0)) | lo.moved(c, (2, 0)) & lo.moved(dark, (1, 0))
    arms = arms_of(info) if getattr(info, "masks", None) else grow(info.arms) | info.hands
    cv.px[dark & beside & grow(tail) & ~arms & band(y0, y1, getattr(info, "sd", (0, 0))[1])] = col(mat, 3)


def turned_legs(cv, info, mat, done, low):
    """Turning, both her legs still face the light: her bare far leg is one dark tone from the hip down, which on cloth is
    a block with a hard edge across her hip. Here it is lit like the leg of the front view, with a dark line between."""
    import lily_tq as tq
    if tq.TURN > 45:                                                # nearly from the side: the far leg is in the shade
        return
    far, near = part(info, "far_leg") & ~arms_of(info), part(info, "near_leg")
    dy = info.sd[1]
    line_ = lo.is_mat(cv.px, mat, (3,))
    for y in range(HIP - 12 + dy, min(H, low + dy + 1)):
        whole = np.nonzero(done[y])[0]
        if not len(whole):
            continue
        left = whole[0]
        n = np.nonzero(near[y])[0]
        xs = np.nonzero(far[y] & done[y])[0] if y >= HIP - 2 + dy else np.arange(0)
        if not len(xs):                                             # the hip above it, one light with the leg
            half = (whole[0] + whole[-1]) // 2
            for x in whole[whole < half]:
                if not line_[y, x]:
                    cv.px[y, x] = col(mat, 0 if x < left + 4 else 1)
            continue
        end = xs[-1]
        for x in xs:
            if not (line_[y, x] and x <= left + 1):
                cv.px[y, x] = col(mat, 0 if x < left + 3 else 2 if x > end - 5 else 1)
        if y > HIP + 1 + dy and len(n):
            cv.px[y, end] = col(mat, 3)
    between_legs(cv, info, mat, HIP - 4, low)


def between_legs(cv, info, mat, y0, y1):
    """Turning: her own dark red line between the legs becomes the cloth's, where cloth lies on both sides of it."""
    c = lo.is_mat(cv.px, mat)
    r, g, b = (cv.px[..., i].astype(int) for i in range(3))
    red = (cv.px[..., 3] > 0) & (r > 2 * g) & (r > 2 * b) & ~arms_of(info) & band(y0, y1, info.sd[1])
    wide = lambda d: lo.moved(c, (d, 0)) | lo.moved(c, (2 * d, 0)) | lo.moved(c, (3 * d, 0))
    cv.px[red & wide(1) & wide(-1)] = col(mat, 3)


def two_legs(cv, mat, crotch, hem):
    """Painted as one mass, made into two legs: creases at the hips, a dark split from the crotch down. The gap between
    her legs is the body's own, never cut here."""
    c = lo.is_mat(cv.px, mat)
    for side in BOTH:
        cv.px[side(rect(32, crotch + 1, 34, min(hem, 116))) & c] = col(mat, 2)
    cv.px[poly((35, crotch), (36, crotch), (38, crotch + 9), (38, hem), (33, hem), (33, crotch + 9)) & c] = col(mat, 3)
    for side in BOTH:
        cv.px[side(line([(29, crotch - 3), (33.5, crotch + 0.5), (35.5, crotch)])) & c] = col(mat, 3)


# In profile and turning, a bib, apron or sash is not the front design wrapped round her (a narrow piece would be
# stretched to her whole width): it is laid on the front part of her as it stands.
def fore(info, mask, part_=0.55):
    """The leading part of every row of a mask (she faces left; turning, a little more of the middle)."""
    start, end = (0.0, part_) if info.joints is not None else (0.08, part_ + 0.2)
    mask = mask & ~kicked(info)
    out = np.zeros((H, W), bool)
    for y in range(H):
        xs = np.nonzero(mask[y])[0]
        if len(xs):
            w = xs[-1] - xs[0]
            out[y] = mask[y] & (np.arange(W) >= xs[0] + start * w) & (np.arange(W) <= xs[0] + end * w)
    return out


def strip(cv, info, mat, y0, y1):
    """A belt or waist band all the way round her."""
    cv.paint(ad.hips_of(info) & ~kicked(info) & band(int(y0), int(y1), info.sd[1]), mat, rim=1)


def panel(cv, info, mat, y0, y1, part_=0.55):
    """The piece down her front between two rows. Returns where it lies."""
    m = fore(info, ad.hips_of(info), part_) & band(int(y0), int(y1), info.sd[1])
    cv.paint(m, mat, rim=1)
    return m


def dot(cv, m, mat, at=0.3):
    """A buckle, clasp or pocket flap on a painted piece."""
    ys, xs = np.nonzero(m)
    if len(xs):
        x, y = int(xs.min() + at * (xs.max() - xs.min())), int(np.median(ys))
        cv.paint(rect(x, y - 2, x + 3.5, y + 2), mat, rim=1)


def bib(cv, info, mat, strap, top=70):
    m = panel(cv, info, mat, top, 82)
    ys, xs = np.nonzero(m)
    if len(xs):
        y, x = int(ys.min()), int(np.median(xs[ys <= ys.min() + 1]))
        trunk_ = part(info, "torso", "bust") & ~arms_of(info)
        cv.px[line([(x, y), (x + 4, y - 11)], 2) & trunk_] = col(strap, 1)
        dot(cv, m, "brass", 0.45)


def laid(front, legs=False):
    """A mask painter that only wraps the front design round her."""
    def masks(cv, info):
        wrap(cv, info, front, legs=legs)
    return masks


def boots(mat, trim, sole, top, start, strap):
    def front(cv, info):
        md.boot_front(cv, info, mat, trim, sole, top, strap)

    def masks(cv, info):
        md.boot_masks(cv, info, mat, trim, sole, start, top + 1)
    return front, masks


def along_front(info, side, start, end):
    """Front view: the stretch of one arm ("L": the viewer's left) between two fractions of its curve, wherever the pose puts it."""
    xx = np.mgrid[0:H, 0:W][1]
    at = lo._along_arm(info.poses[side], side) if hasattr(info, "poses") else np.zeros((H, W))
    return info.arms & (xx < 36 if side == "L" else xx >= 36) & (at >= start) & (at < end)


def gloves(mat, cuff, start=0.64, left=True):
    """Gloves with a cuff. left=False: only on her right hand (the viewer's left, from the front)."""
    def front(cv, info):
        xx = np.mgrid[0:H, 0:W][1]
        mine = np.ones((H, W), bool) if left else xx < 36
        along = lambda a, b: along_front(info, "L", a, b) | along_front(info, "R", a, b) & mine
        done = cloth(cv, info.hands & mine | along(start, 1.1), mat)
        cv.px[along(start, start + 0.13) & lo.is_mat(cv.px, mat)] = col(cuff, 1)
        cv.px[done & along(start + 0.13, start + 0.17)] = col(mat, 3)

    def masks(cv, info):
        arm = ad.along_arm(info, start, 1.01)
        if not left:
            arm &= part(info, "near_arm" if info.pouch else "far_arm")
        cloth(cv, arm, mat)
        m = arm & ad.along_arm(info, start, start + 0.09) & lo.is_mat(cv.px, mat)
        cv.px[m] = col(cuff, 1)
    return front, masks


def pack(draw, strap):
    """Something carried on her back: drawn behind her from the front with its straps over her chest; in profile and
    turning it lies across her back, behind her near arm."""
    def behind(cv):
        draw(cv)

    def front(cv, info):
        cv.px[on_body(strap, info) & (cv.px[..., 3] > 0)] = col("c_hide", 1)

    def masks(cv, info):
        dx, dy = info.sd
        t = Canvas()
        draw(t)
        t.px[:] = np.roll(t.px, (dy + 2, dx - 2), axis=(0, 1))
        keep = arms_of(info) | part(info, "torso", "bust", "near_leg")
        m = (t.px[..., 3] > 0) & ~(keep & (cv.px[..., 3] > 0))
        cv.px[m] = t.px[m]
        cv.px[line([(33 + dx, 61 + dy), (45 + dx, 72 + dy)], 2) & part(info, "torso", "bust") & ~arms_of(info)] = col("c_hide", 1)
    return behind, front, masks


def head_views(front, side, clear=36):
    return dict(head=front, side=dict(head=side), tq_head=nods.turn(front, side, clear=clear))


# ------------------------------------------------------------------------------- the miner's and the smith's shirts
# Both are work shirts of their own cut, not the plain tee: a collar, sleeves rolled up to a thick cuff, and a cloth of
# their own (the miner's is checked, the smith's has charcoal sleeves and a laced neck).
WORK_CUT = poly((26.5, 59), (32, 57.5), (35.5, 60), (39, 57.5), (44.5, 59), (47.2, 65), (45, 78), (46, 84), (25, 84), (26, 78), (23.8, 65))
CUFF_END = 76                                       # front view: the sleeve row the rolled sleeve ends at
CUFF_AT = 0.5                                       # side and turn views: how far down her arm


def retone(cv, mask, a, b):
    """Cloth a becomes cloth b, light and shade kept."""
    was = [mask & lo.is_mat(cv.px, a, (i,)) for i in range(4)]
    for i, m in enumerate(was):
        cv.px[m] = col(b, i)


def _work_shirt(cv, info, mat, sleeve, cuff):
    shirt(cv, info, WORK_CUT, mat, CUFF_END)
    md.front_form(cv, info, mat)
    arm, rows = md.sleeve_part(info), md.sleeve_rows()
    retone(cv, arm & (rows <= CUFF_END), mat, sleeve)
    on = arm & (rows >= CUFF_END - 4) & (rows <= CUFF_END) & lo.is_mat(cv.px, sleeve)
    cv.px[on] = col(cuff, 1)
    cv.px[on & (rows == CUFF_END - 3)] = col(cuff, 0)
    cv.px[on & ((rows == CUFF_END) | (rows == CUFF_END - 4))] = col(cuff, 3)


def _collar(cv, info, mat):
    for side in BOTH:
        cv.paint(on_body(side(poly((30, 57), (33.5, 57.5), (35.5, 61.5), (33, 64.5), (29.5, 60.5))), info), mat, rim=1)


def _side_collar(cv, info, mat):
    """The collar in profile and on the last turn poses (as the basic button shirt's): it goes right round her throat.
    Before that it has come round with the front."""
    import lily_tq as tq
    if info.joints is None and tq.TURN < 60:
        return
    dy = info.sd[1]
    row = np.nonzero((cv.px[59 + dy, :, 3] > 0) & ~arms_of(info)[59 + dy])[0]
    if len(row):
        l, r = int(np.split(row, np.nonzero(np.diff(row) > 1)[0] + 1)[-1][0]), int(row[-1])
        l = max(l, r - 14)                          # (turned, the row runs on over her far shoulder)
        cv.paint(poly((l, 59 + dy), (r, 58 + dy), (r + 1.5, 62 + dy), (l + 5, 62 + dy), (l + 1.5, 65 + dy), (l - 1, 62 + dy)), mat, rim=1)


def _work_sleeves(cv, info, mat, sleeve):
    """Side and turn views, after wrap(): the sleeves, the shirt's shading, and the cuffs last."""
    ad.sleeve(cv, info, sleeve, 0.0, CUFF_AT)
    md.tee_form(cv, info, mat)
    if sleeve != mat:                               # no rim of the body's cloth left round the sleeves
        yy = np.mgrid[0:H, 0:W][0] - info.sd[1]
        arm = arms_of(info)
        retone(cv, grow(arm) & (arm | (yy < 62)) & (yy < 72), mat, sleeve)


def _cuffs(cv, info, cuff):
    cv.px[ad.along_arm(info, CUFF_AT - 0.14, CUFF_AT)] = col(cuff, 1)
    cv.px[ad.along_arm(info, CUFF_AT - 0.10, CUFF_AT - 0.06)] = col(cuff, 0)
    cv.px[ad.along_arm(info, CUFF_AT - 0.17, CUFF_AT - 0.13) | ad.along_arm(info, CUFF_AT - 0.035, CUFF_AT)] = col(cuff, 3)


def _checks(cv, on, across, down):
    """Checks on navy cloth (on: where; across, down: pixels that lie on a line). They take the cloth's own light and
    shade, and are pale where they cross."""
    was = [on & lo.is_mat(cv.px, "c_navy", (i,)) for i in range(3)]
    for i, m in enumerate(was):
        cv.px[m & (across | down)] = col("c_sea", max(i, 1))
        cv.px[m & across & down] = col("c_cream", max(i, 1))


CHECK = 5                                           # from line to line


def _lines_down(info):
    """Side and turn views: the checks' lines down her body, evenly spaced round it, so they close up toward her outline
    as they do on something round (never nearer than three pixels)."""
    import lily_tq as tq
    turn = np.radians(md.SIDE_ANGLE if info.joints is not None else tq.TURN)
    torso, out = part(info, "torso", "bust"), np.zeros((H, W), bool)
    for y in range(H):
        row = np.nonzero(torso[y])[0]
        if len(row) < 4:
            continue
        a, b = row[0], row[-1]
        u = (np.arange(a, b + 2) - a) / (b - a + 1)
        at = np.floor((11.0 * (np.arcsin(np.clip(2 * u - 1, -1, 1)) + turn) / (np.pi / 2) - 2.0) / CHECK)
        last = a - 1
        for x in range(a + 1, b):
            if at[x + 1 - a] != at[x - a] and x - last >= 3:
                out[y, x] = True
                last = x
    return out


def _checked_sleeves(cv, info):
    """Side and turn views: the sleeves' checks run along and across the upper arm, however it swings."""
    yy, xx = np.mgrid[0:H, 0:W]
    for name in ("far_arm", "near_arm"):
        arm = part(info, name)
        ys, xs = np.nonzero(arm)
        if not len(ys):
            continue
        sx, sy = float(np.median(xs[ys <= ys.min() + 5])), float(ys.min() + 3)
        d = np.hypot(xs - sx, ys - sy)
        upper = (d > 5) & (d < 18)
        dx, dy = float(xs[upper].mean() - sx), float(ys[upper].mean() - sy)
        long = np.hypot(dx, dy)
        dx, dy = dx / long, dy / long
        down = np.floor((xx - sx) * dx + (yy - sy) * dy + 20.5)
        side = np.floor((xx - sx) * dy - (yy - sy) * dx + 20.5)
        _checks(cv, arm & arms_of(info), down % CHECK == 2, side % CHECK == 1)


def _dig_plain(cv, info):
    _work_shirt(cv, info, "c_navy", "c_navy", "c_cream")


def _dig_neck(cv, info):
    _collar(cv, info, "c_navy")
    cv.px[line([(35.5, 61), (35.5, 70)])] = col("c_navy", 3)
    put(cv, [(36, 64), (36, 67), (36, 70)], "c_cream", 0)


def dig_shirt(cv, info):
    _dig_plain(cv, info)
    yy, xx = np.mgrid[0:H, 0:W]
    rows = np.where(md.sleeve_part(info), md.sleeve_rows() + 2, yy)
    _checks(cv, np.ones((H, W), bool), rows % CHECK == 1, (xx - 35) % CHECK == 3)
    _dig_neck(cv, info)


def _dig_shirt_flat(cv, info):
    _dig_plain(cv, info)
    _dig_neck(cv, info)


def dig_shirt_masks(cv, info):
    wrap(cv, info, _dig_shirt_flat)
    _work_sleeves(cv, info, "c_navy", "c_navy")
    yy = np.mgrid[0:H, 0:W][0] - info.sd[1]
    neck = yy < 66                                  # the collar is one plain piece of cloth
    t = Canvas()
    wrap(t, info, lambda c, i: _collar(c, i, "c_navy"))
    collar = neck & (t.px[..., 3] > 0)
    _checks(cv, part(info, "torso", "bust") & ~arms_of(info) & ~collar, yy % CHECK == 1, _lines_down(info))
    _checked_sleeves(cv, info)
    _cuffs(cv, info, "c_cream")
    _side_collar(cv, info, "c_navy")


def craft_shirt(cv, info):
    _work_shirt(cv, info, "c_teal", "tee", "c_copper")
    xx = np.mgrid[0:H, 0:W][1]
    if info.arms.any():                             # no rim of the body's cloth left round the sleeves
        retone(cv, (np.abs(xx - 35.5) > 5) & band(56, 62) | (np.abs(xx - 35.5) > 12) & band(62, 80), "c_teal", "tee")
    _collar(cv, info, "tee")
    cv.px[on_body(poly((34, 62), (37.5, 62), (37, 72), (35, 72)), info)] = col("tee", 2)
    for y in (64, 67, 70):
        cv.px[line([(33, y), (38, y)])] = col("c_copper", 1)
        put(cv, [(33, y), (38, y)], "c_copper", 0)


def craft_shirt_masks(cv, info):
    wrap(cv, info, craft_shirt)
    _work_sleeves(cv, info, "c_teal", "tee")
    _cuffs(cv, info, "c_copper")
    _side_collar(cv, info, "tee")


# ------------------------------------------------------------------------------- miner
def dig_top(cv, info):                              # (the loose tee's cut)
    shirt(cv, info, poly((27, 59), (32, 57.5), (35.5, 60), (39, 57.5), (44, 59), (47, 65), (45, 78), (46, 84), (25, 84),
                         (26, 78), (24, 65)), "c_cream", 70)
    md.front_form(cv, info, "c_cream")


def dig_top_masks(cv, info):
    shirt_masks(cv, info, dig_top, "c_cream", 0.34)
    md.tee_form(cv, info, "c_cream")


def dig_fittings(cv, info):
    cv.paint(on_body(poly((28.5, 69), (42.5, 69), (43.5, 79), (45.5, 84), (25.5, 84), (27.5, 79)), info), "c_earth")
    for x0, x1 in ((29, 30), (42, 41)):
        cv.px[on_body(line([(x0, 70), (x1, 58)], 2), info)] = col("c_earth", 1)
        put(cv, [(x0, 70), (x0, 71)], "brass", 0)
    cv.paint(rect(31.5, 72.5, 39.5, 78), "c_earth", rim=1)
    ad.waistband(cv, info, "c_earth", 82.5, 85)


def miner_belt(cv, info):
    cv.paint(on_body(rect(25.5, 82, 45.5, 85.5), info), "c_hide", rim=1)
    cv.paint(rect(33.5, 81.5, 37.5, 86), "brass", rim=1)
    cv.paint(on_body(poly((43, 85), (50, 85), (51, 95), (44, 95)), info), "c_hide", rim=1)


def miner_belt_masks(cv, info):
    strip(cv, info, "c_hide", 82, 85.5)
    md.buckle(cv, info, 81.5, 86, "brass", "c_hide")


def dig_bottom(cv, info):
    cover(cv, info, "c_earth", 116)
    two_legs(cv, "c_earth", 96, 116)
    for side in BOTH:
        cv.paint(on_body(side(poly((25, 103), (32, 103), (31.5, 109), (25.5, 109))), info), "c_patch", rim=1)
    dig_fittings(cv, info)


def knee_patches(cv, info, mat, y0, y1):
    """A patch on each knee, riding on its own leg."""
    _, across = leg_places(info)
    for name in ("far_leg", "near_leg"):
        m = between(info, y0, y1) & part(info, name)
        if getattr(info, "legs", None):
            m &= (across >= -4) & (across <= 1)
        else:
            m = fore(info, m, 0.6)
        if m.sum() > 5:
            cv.paint(m, mat, rim=1)


def dig_bottom_masks(cv, info):
    cover_masks(cv, info, "c_earth", 116)
    knee_patches(cv, info, "c_patch", 104, 108)
    bib(cv, info, "c_earth", "c_earth")
    strip(cv, info, "c_earth", 82, 85)


dig_gloves, dig_gloves_masks = gloves("c_hide", "c_patch")
dig_boots, dig_boots_masks = boots("c_hide", "c_patch", "c_hide", 110, 8.0, 114)


# The miner helmet is one round solid seen from five sides: every view draws the same dome, rim and lamp, with the same
# shading; only the rim's slope, the ribs and the lamp turn with her head, and her near horn shows through above the rim.
def _helmet(mid, rim, theta, lamp, horn=None):
    """Pixels {(x, y): tone} of dome and rim. mid = middle column, rim(x) = the rim's lowest row, theta = how far she
    is turned (degrees), horn(x, y) = the pixels left to her own horn."""
    dome = {}
    for x in range(mid - 11, mid + 11):
        u = (x - mid + 0.5) / 11.0
        top = rim(mid) - 4 - int(round(9.0 * (1 - u * u) ** 0.5))     # a level crown: the slope only cuts its base
        for y in range(top, rim(x) - 3):
            dome[x, y] = (u, max(0.0, (rim(mid) - 4 - y) / 9.0))
    px = {}
    for (x, y), (u, v) in dome.items():
        edge = any(n not in dome and n[1] < rim(n[0]) - 3 for n in ((x - 1, y), (x + 1, y), (x, y - 1)))
        lit, dark = v * 0.8 - u * 0.6, u * 0.8 - v * 0.25
        px[x, y] = 3 if edge else 0 if lit > 0.52 else 2 if dark > 0.34 else 1
    for side in (40, -40, 140, -140):                           # four ribs over the crown
        turn = math.radians(side - theta)
        if math.cos(turn) <= 0.1:
            continue
        for y in range(rim(mid) - 16, rim(mid) + 4):
            for x in range(mid - 11, mid + 11):
                if (x, y) in dome and px[x, y] != 3:
                    v = dome[x, y][1]
                    at = mid - 0.5 + 10.5 * math.sin(turn) * max(0.0, 1 - 0.8 * v * v) ** 0.5
                    if x == int(round(at)):
                        px[x, y] = {0: 1, 1: 2, 2: 2}[px[x, y]]
    for x in range(mid - 13, mid + 13):                         # the rim: a flat band, never bent
        y = rim(x)
        px[x, y - 3] = px[x, y] = 3
        px[x, y - 2], px[x, y - 1] = 0, 2
    for x in (mid - 13, mid + 12):
        px[x, rim(x) - 2] = px[x, rim(x) - 1] = 3
    if horn:
        gone = {p for p in px if horn(*p)}
        for x in {x for x, _ in gone}:                          # no sliver of crown left between the horn and the rim
            low = max(y for c, y in gone if c == x)
            if rim(x) - 3 - low <= 3:
                gone |= {(x, y) for y in range(low + 1, rim(x) - 3) if (x, y) in px}
        for p in gone if len(gone) >= 8 else ():                # a tip too small to read as her horn stays covered
            del px[p]
        for (x, y), tone in list(px.items()):                   # no lone fleck of yellow left against the horn
            if tone != 3 and y < rim(x) - 3 and not any(px.get(n, 3) != 3 for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
                px[x, y] = 3
    for x, y in [p for p in px if sum(n in px for n in ((p[0] - 1, p[1]), (p[0] + 1, p[1]), (p[0], p[1] - 1), (p[0], p[1] + 1))) <= 1]:
        del px[x, y]                                            # no pixel sticking out on its own
    return px


def _put_helmet(cv, px, lamp, row, ox=0, oy=0):
    for (x, y), tone in px.items():
        cv.px[y - oy, x - ox] = col("c_hat", tone)
    x, y = lamp - ox, row - oy                                  # the lamp stands on the rim
    cv.paint(ell(x - 3.5, y - 3.5, x + 3, y + 3), "c_steel", rim=1)
    cv.paint(ell(x - 2.5, y - 2.5, x + 1.5, y + 2), "butter", rim=1)
    put(cv, [(int(x) - 1, int(y) - 1)], "white2", 0)


def dig_head(cv, head):
    _put_helmet(cv, _helmet(36, lambda x: 37, 0, 36), 36, 31)


def _rim(x):
    """The lower edge of the helmet's rim in profile: one straight line, three pixels to a step, down toward the back."""
    return 36 + (x - 20) // 3


def dig_head_side(cv, info):
    px = _helmet(37, _rim, 90, 28, horn=lambda x, y: (x, y) in nods.SIDE_HORN_PIXELS)
    _put_helmet(cv, px, 28, _rim(28) - 6)


# the turned heads (frame pixels): the rim is level on the front and slopes a step more with every turn
_HELM_TURNS = {
    # head: frame offset of its head piece, middle column, row of the rim's middle, pixels per step, turn, lamp column,
    #       (first horn column of each row, and of every row below them)
    "H20": ((21, -6), 58, 32, 12, 20, 55, ({23: 68, 24: 67, 25: 65, 26: 64, 27: 64}, 63)),
    "H2": ((21, -6), 58, 32, 7, 35, 53, ({24: 67, 25: 64, 26: 63, 27: 62}, 61)),
    "H60": ((19, -6), 56, 33, 4, 60, 48, ({23: 64, 24: 62, 25: 60, 26: 59, 27: 58}, 57)),
}


def turn_dig_helmet(head):
    (ox, oy), mid, row, step, theta, lamp, (starts, rest) = _HELM_TURNS[head]

    def rim(x):
        return row + (x - mid) // step

    own = lily_heads.turn_horn(head, nods.turn_href(head)) if lb.APPROVED else None

    def horn(x, y):
        if own is not None:
            return y < rim(x) - 3 and (x - ox, y - oy) in own
        return min(starts) <= y < rim(x) - 3 and x >= starts.get(y, rest)

    def go(cv, ctx):
        _put_helmet(cv, _helmet(mid, rim, theta, lamp, horn), lamp, rim(lamp) - 6, ox, oy)
        gone = np.zeros(cv.px.shape[:2], bool)                  # nothing else of her head shows above the rim
        for x in range(mid - 16, mid + 20):
            for y in range(8, rim(x) - 3):
                if not horn(x, y):
                    gone[y - oy, x - ox] = True
        ctx.outside, ctx.clear = gone, 0
    return go


# ------------------------------------------------------------------------------- chef
def cook_top(cv, info):
    shirt(cv, info, poly((26, 59.5), (32, 57.5), (35.5, 60), (39, 57.5), (45, 59.5), (47.5, 66), (44, 78), (45.5, 85),
                         (25.5, 85), (27, 78), (23.5, 66)), "c_cream", 75)
    cv.px[md.sleeve_part(info) & (md.sleeve_rows() >= 72) & (md.sleeve_rows() <= 73) & lo.is_mat(cv.px, "c_cream", (0, 1, 2))] = col("c_red", 1)
    cv.px[on_body(line([(39, 61), (40, 79)]), info)] = col("c_cream", 3)
    for y in (65, 70, 75):
        for x in (32, 37):
            put(cv, [(x, y), (x + 1, y)], "c_red", 1)
    cv.paint(on_body(poly((29, 56.5), (35.5, 59), (42, 56.5), (39, 62), (36.5, 61), (38, 67), (33, 67), (34.5, 61), (32, 62)),
                     info), "c_red", rim=1)


def cook_top_masks(cv, info):
    shirt_masks(cv, info, cook_top, "c_cream", 0.5)
    cv.px[ad.along_arm(info, 0.43, 0.48) & lo.is_mat(cv.px, "c_cream")] = col("c_red", 1)


def cook_apron(cv, info):
    apron = on_body(poly((27, 83), (44, 83), (47, 101), (24, 101)), info)
    cv.paint(apron, "c_red")
    for x in (29, 33, 38, 42):
        cv.px[line([(x, 85), (x + (x - 35.5) * 0.18, 99)]) & apron] = col("c_cream", 1)
    cv.paint(on_body(rect(26, 81.5, 45, 84.5), info), "c_cream", rim=1)
    cv.px[on_body(line([(29, 85), (28, 95)]), info)] = col("c_copper", 1)
    cv.paint(on_body(ell(25.5, 94, 30.5, 101), info), "c_copper", rim=1)


def _pinstripes(cv, info):
    _, across = leg_places(info)
    cv.px[band(84, 125) & lo.is_mat(cv.px, "c_steel", (1,)) & (across % 4 == 0)] = col("c_steel", 2)


def cook_bottom(cv, info):
    cover(cv, info, "c_steel", 116)
    two_legs(cv, "c_steel", 100, 116)
    _pinstripes(cv, info)
    cook_apron(cv, info)


def cook_bottom_masks(cv, info):
    cover_masks(cv, info, "c_steel", 116)
    _pinstripes(cv, info)
    wrap(cv, info, cook_apron, legs=True)


cook_clogs, cook_clogs_masks = boots("tee", "c_red", "c_red", 116, 12.5, 119)


def cook_head(cv, head):
    puff = ell(24, 21, 36, 32) | ell(30, 19, 43, 30) | ell(36, 21, 48, 32) | rect(28, 26, 43, 32)
    cv.paint(puff, "c_cream")
    for x0, x1 in ((30, 31), (36, 36), (42, 41)):
        cv.px[line([(x0, 26), (x1, 30)])] = col("c_cream", 2)
    cv.paint(poly((26, 31), (45, 31), (45.5, 36.5), (35.5, 35.5), (25.5, 36.5)), "c_cream", rim=1)
    cv.px[line([(26, 33.5), (35.5, 32.8), (45, 33.5)])] = col("c_red", 1)


def cook_head_side(cv, info):
    puff = ell(27, 23, 39, 35) | ell(32, 21, 46, 33) | ell(38, 24, 50, 36) | rect(31, 29, 45, 36)
    cv.paint(puff, "c_cream")
    for x0, x1 in ((33, 34), (39, 39), (45, 43)):
        cv.px[line([(x0, 27), (x1, 33)])] = col("c_cream", 2)
    cv.paint(poly((29, 34.5), (46, 34.5), (47.5, 41), (38, 39.5), (28, 40.5)), "c_cream", rim=1)
    cv.px[line([(29, 37), (38, 36.5), (46, 37.5)])] = col("c_red", 1)


# ------------------------------------------------------------------------------- explorer
def adv_top(cv, info):
    shirt(cv, info, poly((26, 60), (31, 57.5), (35.5, 63), (40, 57.5), (45, 60), (47, 68), (44, 78), (45.5, 84), (25.5, 84),
                         (27, 78), (24, 68)), "c_khaki", 72)
    for x in (27.5, 38.5):
        cv.paint(on_body(rect(x, 68, x + 5, 74), info), "c_khaki", rim=1)
        put(cv, [(int(x) + 2, 69)], "brass", 0)
    cv.paint(on_body(poly((29, 57), (35.5, 59), (42, 57), (39, 62), (35.5, 68), (32, 62)), info), "c_sunset", rim=1)


def adv_top_masks(cv, info):
    shirt_masks(cv, info, adv_top, "c_khaki", 0.4)


def adv_belt(cv, info):
    cv.paint(on_body(rect(25.5, 82, 45.5, 85.5), info), "c_hide", rim=1)
    cv.paint(rect(33.5, 81.5, 37.5, 86), "brass", rim=1)
    cv.paint(on_body(ell(42, 84, 49.5, 92), info), "brass", rim=1)
    cv.paint(on_body(ell(43.5, 85.5, 48, 90.5), info), "c_cream", rim=1)
    put(cv, [(45, 87), (46, 88)], "c_red", 1)


def _socks(cv, info, mask):
    done = cloth(cv, mask, "c_cream")
    cv.px[done & (leg_places(info)[0] == 110)] = col("c_sunset", 1)


def adv_bottom(cv, info):
    cover(cv, info, "c_navy", 100)
    two_legs(cv, "c_navy", 93, 100)
    _socks(cv, info, on_body(lifted(info, 108, 112), info))
    ad.waistband(cv, info, "c_navy")


def adv_bottom_masks(cv, info):
    cover_masks(cv, info, "c_navy", 100)
    _socks(cv, info, between(info, 108, 112))
    strip(cv, info, "c_navy", 82, 84)


def adv_belt_masks(cv, info):
    strip(cv, info, "c_hide", 82, 85.5)
    md.buckle(cv, info, 81.5, 86, "brass", "c_hide")


def adv_cuffs(cv, info):
    done = cloth(cv, info.arms & band(78, 82), "c_hide")
    cv.px[done & (band(78, 78) | band(82, 82))] = col("c_hide", 3)


def adv_cuffs_masks(cv, info):
    ad.sleeve(cv, info, "c_hide", 0.62, 0.78)


adv_boots, adv_boots_masks = boots("c_hide", "brass", "c_hide", 113, 10.0, 116)


def adv_pack_draw(cv):
    cv.paint(poly((45, 54), (59, 54), (63, 62), (62, 84), (44, 84)), "c_hide")
    cv.paint(rect(52, 66, 60, 77), "c_hide", rim=1)
    cv.paint(ell(43, 44, 65, 55), "c_sunset", rim=1)
    for x in (49, 59):
        cv.px[line([(x, 44), (x, 56)], 2)] = col("c_hide", 2)
    cv.paint(ell(58, 75, 66, 85), "c_steel", rim=1)


adv_pack = pack(adv_pack_draw, line([(30, 58), (31, 80)], 2) | line([(41, 58), (40, 80)], 2))


def adv_head(cv, head):
    cv.paint(poly((26, 36), (26.5, 30), (30.5, 26), (35.5, 25), (40.5, 26), (44.5, 30), (45, 36)), "c_khaki")
    cv.paint(rect(34, 23, 37, 25.5), "c_khaki", rim=1)
    cv.paint(rect(26, 31.5, 45, 34.5), "c_sunset", rim=1)
    cv.paint(poly((22, 36.5), (27, 34), (44, 34), (49, 36.5), (48, 38.5), (35.5, 36.5), (23, 38.5)), "c_khaki", rim=1)


def adv_head_side(cv, info):
    cv.paint(poly((27, 40), (28, 33), (32, 29), (37, 28), (42, 29), (46, 33), (47.5, 40)), "c_khaki")
    cv.paint(rect(35, 26, 38.5, 28.5), "c_khaki", rim=1)
    cv.paint(poly((27.5, 35), (46.5, 35), (47, 38), (27.5, 38)), "c_sunset", rim=1)
    cv.paint(poly((21, 40.5), (29, 37.5), (46, 37.5), (53, 41), (51, 43), (37, 40), (23, 43)), "c_khaki", rim=1)


# ------------------------------------------------------------------------------- smith
def craft_apron(cv, info):
    cv.paint(on_body(poly((29, 66), (42, 66), (43.5, 79), (48, 90), (50, 108), (35.5, 110), (21, 108), (23, 90), (27.5, 79)),
                     info), "c_copper")
    for x0, x1 in ((30, 31), (41, 40)):
        cv.px[on_body(line([(x0, 66), (x1, 58)], 2), info)] = col("c_hide", 1)
        put(cv, [(x0, 67), (x0, 68)], "brass", 0)
    cv.paint(on_body(rect(26, 81, 45, 84), info), "c_hide", rim=1)
    cv.paint(rect(27, 90, 44, 99), "c_copper", rim=1)
    cv.px[line([(35.5, 90), (35.5, 99)])] = col("c_copper", 3)
    cv.px[line([(30, 89), (29, 80)], 2)] = col("c_hide", 0)
    cv.paint(rect(25.5, 76, 32, 80), "c_steel", rim=1)
    cv.px[line([(41, 89), (43, 80)], 2)] = col("c_steel", 1)
    cv.paint(ell(40.5, 75.5, 46, 81), "c_steel", rim=1)
    put(cv, [(43, 76), (43, 77)], "c_copper", 1)


def craft_bottom(cv, info):
    cover(cv, info, "tee", 116)
    two_legs(cv, "tee", 100, 116)
    ad.waistband(cv, info, "tee")


def craft_bottom_masks(cv, info):
    cover_masks(cv, info, "tee", 116)
    strip(cv, info, "tee", 82, 84)


def craft_apron_masks(cv, info):
    bib(cv, info, "c_copper", "c_hide", 66)
    skirt = panel(cv, info, "c_copper", 83, 108, 0.6)
    dot(cv, skirt & band(90, 99, info.sd[1]), "c_steel", 0.3)
    strip(cv, info, "c_hide", 81, 84)


craft_gloves, craft_gloves_masks = gloves("c_hide", "c_copper", start=0.6)
craft_boots, craft_boots_masks = boots("c_hide", "c_copper", "c_hide", 110, 8.0, 115)


def _goggle(cv, x, y):
    cv.paint(ell(x, y, x + 8, y + 7.5), "brass", rim=1)
    cv.paint(ell(x + 1.8, y + 1.8, x + 6.2, y + 5.7), "gem", rim=1)
    put(cv, [(int(x) + 3, int(y) + 2)], "white2", 0)


def craft_head(cv, head):
    cv.paint(poly((25, 37), (25.5, 32), (30, 28.5), (35.5, 27.5), (41, 28.5), (45.5, 32), (46, 37), (35.5, 35.5)), "c_teal")
    cv.paint(poly((45, 35), (52, 37), (49, 40), (53, 44), (47, 42), (45, 39)), "c_teal", rim=1)
    cv.px[line([(25, 33.5), (35.5, 31.5), (46, 33.5)], 2)] = col("c_hide", 1)
    for x in (27.5, 36.5):
        _goggle(cv, x, 29.5)


def craft_head_side(cv, info):
    cv.paint(poly((27, 40), (27.5, 34.5), (32, 30.5), (37, 29.5), (43, 31), (47, 35), (48, 41), (37, 38)), "c_teal")
    cv.paint(poly((47, 37), (55, 39), (51, 42), (56, 47), (49, 45), (46.5, 41)), "c_teal", rim=1)
    cv.px[line([(27.5, 36), (37, 34), (47, 37)], 2)] = col("c_hide", 1)
    _goggle(cv, 27, 31.5)


# ------------------------------------------------------------------------------- brawler
def combat_top(cv, info):
    cv.paint(on_body(poly((25.5, 60), (31, 57.5), (35.5, 70), (40, 57.5), (45.5, 60), (46.5, 69), (43.5, 79), (45, 85),
                          (26, 85), (27.5, 79), (24.5, 69)), info), "c_wine")
    cv.px[on_body(line([(31, 58), (39, 80)], 2), info)] = col("c_gold", 1)
    cv.px[on_body(line([(40, 58), (36, 70)], 2), info)] = col("c_gold", 2)


def combat_sash(cv, info):
    cv.paint(on_body(rect(25.5, 80, 45.5, 85.5), info), "c_gold", rim=1)
    cv.paint(on_body(poly((38, 84), (43, 84), (46, 100), (42, 98)), info), "c_gold", rim=1)
    cv.paint(on_body(poly((37, 84), (40, 84), (40, 97), (37, 99)), info), "c_gold", rim=1)
    cv.paint(on_body(ell(36.5, 80, 42.5, 86), info), "c_gold", rim=1)


def _shin_wraps(cv, info, mask):
    done = cloth(cv, mask, "c_cream")
    row, _ = leg_places(info)
    cv.px[done] = col("c_cream", 1)
    for y in (108, 111, 114):
        cv.px[done & (row == y)] = col("c_cream", 2)
    cv.px[done & (row == 106)] = col("c_cream", 3)


def combat_bottom(cv, info):
    cover(cv, info, "c_navy", 106)
    for side in BOTH:
        cv.paint(on_body(side(poly((25, 85), (35, 85), (34, 96), (33, 106), (23, 106), (19.5, 97))), info), "c_navy")
        cv.px[on_body(side(line([(26, 90), (23, 102)])), info)] = col("c_navy", 2)
    two_legs(cv, "c_navy", 95, 106)
    _shin_wraps(cv, info, on_body(lifted(info, 106, 115), info))
    ad.waistband(cv, info, "c_navy")


def combat_bottom_masks(cv, info):
    cover_masks(cv, info, "c_navy", 106)
    _shin_wraps(cv, info, between(info, 106, 115))
    strip(cv, info, "c_navy", 82, 84)


def combat_sash_masks(cv, info):
    cv.paint(fore(info, ad.hips_of(info), 0.3) & band(84, 99, info.sd[1]), "c_gold", rim=1)     # the sash's ends
    strip(cv, info, "c_gold", 80, 85.5)


def combat_wraps(cv, info):
    done = cloth(cv, (info.hands | info.arms) & band(72, 90), "c_cream")
    for y in (75, 79, 83):
        cv.px[done & band(y, y)] = col("c_cream", 2)
    cv.px[done & band(72, 72)] = col("c_cream", 3)


def combat_wraps_masks(cv, info):
    done = cloth(cv, ad.along_arm(info, 0.5, 0.93), "c_cream")
    for at in (0.58, 0.68, 0.8):
        cv.px[done & ad.along_arm(info, at, at + 0.035)] = col("c_cream", 2)


def guard(cv, arm):
    """The layered guard on the top of an arm's mask: two plates down it, a rimmed cap with a boss and a point."""
    ys, xs = np.nonzero(arm & band(52, 74))
    if not len(ys):
        return
    top = int(ys.min())
    cx = int(round(np.median(xs[ys <= top + 6])))
    for dy in (8, 4):
        lame = poly((cx - 7, top + 4 + dy), (cx + 3, top + 1 + dy), (cx + 5, top + 5 + dy), (cx - 2, top + 8 + dy),
                    (cx - 7, top + 9 + dy))
        cv.paint(lame, "c_steel", rim=1)
        cv.px[line([(cx - 6, top + 8 + dy), (cx - 2, top + 7 + dy), (cx + 4, top + 4 + dy)]) & lame] = col("c_gold", 1)
    cap = poly((cx - 8, top + 7), (cx - 7.5, top + 1), (cx - 4.5, top - 3), (cx, top - 4.5), (cx + 5, top - 3),
               (cx + 7, top + 1), (cx + 6, top + 4.5), (cx - 1, top + 6))
    cv.paint(cap, "c_steel")
    cv.px[line([(cx - 7, top + 6), (cx - 1, top + 5), (cx + 6, top + 3.5)]) & cap] = col("c_gold", 1)
    cv.paint(ell(cx - 3, top - 1.5, cx + 1.5, top + 3), "c_gold", rim=1)
    cv.paint(poly((cx - 7, top), (cx - 10.5, top - 6.5), (cx - 3, top - 3.5)), "c_steel", rim=1)


def combat_guard(cv, info):
    yy, xx = np.mgrid[0:H, 0:W]
    guard(cv, info.arms & (xx < 36))
    cv.px[on_body(line([(29, 61), (43, 76)]), info) & (cv.px[..., 3] > 0)] = col("c_hide", 1)


def combat_guard_masks(cv, info):
    guard(cv, part(info, "near_arm" if info.pouch else "far_arm") & arms_of(info))


def combat_head(cv, head):
    for pts in (((45, 33), (55, 28), (58, 31), (50, 33), (46, 36)), ((45, 35), (54, 39), (55, 43), (48, 38), (45, 37))):
        cv.paint(poly(*pts), "c_wine", rim=1)
    cv.paint(poly((25.5, 34), (35.5, 32.5), (45.5, 34), (45.5, 37.5), (35.5, 36), (25.5, 37.5)), "c_wine", rim=1)
    cv.paint(rect(32, 32.5, 39, 36), "c_steel", rim=1)
    put(cv, [(34, 34), (35, 34), (36, 34)], "c_gold", 1)


def combat_head_side(cv, info):
    for pts in (((46, 38), (56, 33), (59, 36), (51, 38), (47, 41)), ((46, 40), (55, 44), (56, 48), (49, 43), (46, 42))):
        cv.paint(poly(*pts), "c_wine", rim=1)
    cv.paint(poly((26.5, 38.5), (37, 36), (47.5, 39.5), (47.5, 43), (37, 39.5), (26.5, 42)), "c_wine", rim=1)
    cv.paint(poly((27, 37.5), (31.5, 36.5), (31.5, 40), (27, 41)), "c_steel", rim=1)


# ------------------------------------------------------------------------------- angler
def net_draw(cv):
    hoop = ell(47, 27, 65, 50)
    inner = ell(49.5, 29.5, 62.5, 47.5)
    yy, xx = np.mgrid[0:H, 0:W]
    cv.px[inner & (((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0))] = col("c_steel", 2)
    cv.paint(hoop & ~inner, "c_copper", rim=1)
    cv.paint(poly((53, 48), (56, 50), (38, 80), (35, 78)), "c_copper", rim=1)


fish_net = pack(net_draw, line([(29, 59), (43, 79)], 2))


def fish_top(cv, info):
    shirt(cv, info, poly((26, 59.5), (32, 57.5), (35.5, 59), (39, 57.5), (45, 59.5), (47.5, 66), (44, 78), (45.5, 84),
                         (25.5, 84), (27, 78), (23.5, 66)), "c_cream", 80)
    md.striped_top(cv, info, (62, 67, 72, 77), (65, 70, 75), "c_cream", "c_navy")
    cv.paint(on_body(rect(31, 56, 40, 59), info), "c_navy", rim=1)


def fish_top_masks(cv, info):
    shirt_masks(cv, info, fish_top, "c_cream", 0.58)
    md.striped_sleeves(cv, info, 62, 5, "c_cream", "c_navy")


def wader_bib(cv, info):
    cv.paint(on_body(poly((27, 70), (44, 70), (43.5, 79), (46, 85), (25, 85), (27.5, 79)), info), "c_wader")
    cv.paint(on_body(rect(26.5, 69, 44.5, 72), info), "c_wader", rim=1)
    for x0, x1 in ((28, 30), (43, 41)):
        cv.px[on_body(line([(x0, 69), (x1, 58)], 2), info)] = col("c_hide", 1)
        cv.paint(on_body(rect(x0 - 1, 70, x0 + 1.5, 73.5), info), "brass", rim=1)
    cv.paint(rect(31, 74, 40, 80), "c_wader", rim=1)
    cv.paint(poly((31, 74), (40, 74), (40, 76), (35.5, 77.5), (31, 76)), "c_hide", rim=1)
    ad.waistband(cv, info, "c_wader", 83, 85)


def wading_belt(cv, info):
    cv.paint(on_body(rect(25.5, 83, 45.5, 87), info), "c_hide", rim=1)
    cv.paint(rect(33.5, 82.5, 37.5, 87.5), "c_steel", rim=1)


def wading_belt_masks(cv, info):
    strip(cv, info, "c_hide", 83, 87)
    md.buckle(cv, info, 82.5, 87.5, "c_steel", "c_hide")


def fish_bottom(cv, info):
    cover(cv, info, "c_wader", 119)
    two_legs(cv, "c_wader", 96, 119)
    for side in BOTH:
        cv.px[on_body(side(line([(24, 90), (23, 97), (25, 101)])), info) & lo.is_mat(cv.px, "c_wader")] = col("c_wader", 0)
        cv.paint(on_body(side(poly((24, 101.5), (32, 101.5), (31.5, 107), (24.5, 107))), info), "c_wader", rim=1)
    wader_bib(cv, info)


def fish_bottom_masks(cv, info):
    cover_masks(cv, info, "c_wader", 119)
    knee_patches(cv, info, "c_wader", 102, 106)
    bib(cv, info, "c_wader", "c_hide")
    strip(cv, info, "c_wader", 83, 85)


fish_boots, fish_boots_masks = boots("c_rubber", "c_wader", "c_hide", 112, 9.0, 116)


def fish_head(cv, head):
    cv.paint(poly((27, 34), (28.5, 27), (35.5, 26), (42.5, 27), (44, 34)), "c_moss")
    cv.paint(rect(27.5, 31, 43.5, 33.5), "c_hide", rim=1)
    cv.paint(poly((21, 38), (27, 33), (44, 33), (50, 38), (49, 39.5), (42, 36.5), (29, 36.5), (22, 39.5)), "c_moss", rim=1)
    cv.paint(poly((39, 30), (43, 28), (45, 30), (43, 32)), "c_red", rim=1)
    put(cv, [(45, 33), (45, 34), (44, 35)], "c_steel", 0)
    put(cv, [(30, 32), (31, 31), (32, 32)], "butter", 1)


def fish_head_side(cv, info):
    cv.paint(poly((29, 38), (30.5, 30.5), (37, 29), (44, 30.5), (46.5, 38)), "c_moss")
    cv.paint(poly((30, 35), (45.5, 35), (46, 37.5), (29.5, 37.5)), "c_hide", rim=1)
    cv.paint(poly((22, 42), (29, 37), (46, 37), (52, 42), (50.5, 43.5), (44, 40), (30, 40), (23.5, 43.5)), "c_moss", rim=1)
    cv.paint(poly((40, 33), (44, 31), (46, 33), (44, 35)), "c_red", rim=1)


# ------------------------------------------------------------------------------- scrounger
def sack_draw(cv):
    cv.paint(ell(44, 46, 68, 82), "c_patch")
    cv.paint(poly((49, 48), (52, 40), (57, 45), (62, 41), (61, 50)), "c_patch", rim=1)
    cv.px[line([(49, 49), (61, 49)], 2)] = col("c_hide", 1)
    cv.paint(rect(56, 62, 63, 69), "c_earth", rim=1)
    cv.px[line([(48, 46), (45, 36)], 2)] = col("c_steel", 1)
    cv.paint(ell(42, 32, 48, 38), "c_steel", rim=1)


scav_sack = pack(sack_draw, line([(41, 58), (40, 80)], 2))


def _lapels(cv, info):
    """The collar, folded back: soft edges, it is the jacket's own cloth."""
    for side in BOTH:
        m = on_body(side(poly((31, 57), (33.5, 62), (29.5, 67), (28, 60))), info)
        cv.px[grow(m) & ~m & lo.is_mat(cv.px, "c_moss", (0, 1))] = col("c_moss", 2)
        cv.paint(m, "c_moss", outline=False, rim=1)


def _jacket(cv, info):
    cv.paint(on_body(poly((28, 59), (32, 57.5), (35.5, 61), (39, 57.5), (43, 59), (45, 68), (43, 78), (44.5, 84), (26.5, 84),
                          (28, 78), (26, 68)), info), "c_cream")
    cv.px[on_body(line([(32, 58), (35.5, 61.5), (39, 58)]), info)] = col("c_cream", 2)
    for side in BOTH:
        cv.paint(on_body(side(poly((25, 59), (31, 57), (33, 62), (31.5, 72), (30, 88), (21, 91), (24.5, 80), (22, 68))), info),
                 "c_moss")


def _badges(cv, info):
    cv.paint(on_body(rect(24, 79, 29, 84), info), "c_patch", rim=1)
    cv.paint(on_body(rect(43, 63, 47, 68), info), "c_sunset", rim=1)
    put(cv, [(24, 79), (28, 83), (43, 63), (46, 67)], "c_cream", 1)
    cv.paint(on_body(ell(27, 63, 31.5, 67.5), info), "c_steel", rim=1)
    put(cv, [(29, 65)], "c_red", 1)


def scav_top(cv, info):
    _jacket(cv, info)
    sleeve = (grow(info.arms) | ell(21, 59, 30, 68) | ell(41, 59, 50, 68)) & band(58, 84) & (md.sleeve_rows() <= 76)
    cloth(cv, sleeve, "c_moss")
    md.one_cloth(cv, "c_moss")
    _lapels(cv, info)
    cv.px[info.arms & (md.sleeve_rows() >= 75) & (md.sleeve_rows() <= 76) & lo.is_mat(cv.px, "c_moss")] = col("c_hide", 1)
    _badges(cv, info)


def scav_top_coat(cv, info):
    _jacket(cv, info)
    _lapels(cv, info)
    _badges(cv, info)


def scav_top_masks(cv, info):
    wrap(cv, info, scav_top_coat)
    # the shirt shows in the jacket's opening only, never again further round her
    shirt = lo.is_mat(cv.px, "c_cream") & md.trunk(info) & ~grow(lo.is_mat(cv.px, "c_patch") | lo.is_mat(cv.px, "c_sunset"))
    opening = None                                                # where it ended in the row above
    for y in np.nonzero(shirt.any(1))[0]:
        xs = np.nonzero(shirt[y])[0]
        if opening is None or xs[0] <= opening + 2:
            gap = np.nonzero(np.diff(xs) > 1)[0]
            opening = xs[gap[0]] if len(gap) else xs[-1]
            shirt[y, :opening + 1] = False
    for i in range(4):
        cv.px[shirt & lo.is_mat(cv.px, "c_cream", (i,))] = col("c_moss", max(i, 1))
    ad.sleeve(cv, info, "c_moss", 0.0, 0.52)
    cv.px[ad.along_arm(info, 0.45, 0.52) & lo.is_mat(cv.px, "c_moss")] = col("c_hide", 1)


def scav_rope(cv, info):
    cv.px[on_body(line([(25.5, 83), (35.5, 85), (45.5, 82)], 3), info)] = col("c_patch", 2)
    cv.px[on_body(line([(33, 85), (31, 94)]) | line([(34, 85), (35, 92)]), info)] = col("c_patch", 1)
    cv.paint(on_body(rect(40, 90, 46, 96), info), "c_patch", rim=1)


def _stocking(cv, info, mask):
    done = cloth(cv, mask, "c_sunset")
    cv.px[done & (leg_places(info)[0] % 4 < 2)] = col("c_cream", 1)


def scav_bottom(cv, info):
    cover(cv, info, "c_earth", 101)
    for x in (21, 25, 30, 40, 45, 49):
        put(cv, [(x, 101), (x, 102)], "c_earth", 1)
    two_legs(cv, "c_earth", 93, 101)
    yy, xx = np.mgrid[0:H, 0:W]
    _stocking(cv, info, on_body(lifted(info, 102, 116), info) & (xx < 36))
    scav_rope(cv, info)


def scav_bottom_masks(cv, info):
    cover_masks(cv, info, "c_earth", 101)
    leg = part(info, "near_leg" if info.pouch else "far_leg") & ~arms_of(info)
    _stocking(cv, info, leg & between(info, 102, 116))
    wrap(cv, info, scav_rope, legs=True)


scav_glove, scav_glove_masks = gloves("c_patch", "c_hide", left=False)
scav_boots, scav_boots_masks = boots("c_hide", "c_patch", "c_hide", 114, 11.0, 117)


def scav_head(cv, head):
    cv.paint(poly((25, 37), (25.5, 31), (31, 27), (37, 26.5), (43, 29), (46, 34), (52, 36), (49, 40), (45, 37), (35.5, 35.5)),
             "c_moss")
    cv.paint(rect(29, 29, 34, 32), "c_patch", rim=1)
    cv.px[line([(25, 34.5), (35.5, 33), (46, 34.5)], 2)] = col("c_hide", 1)
    cv.paint(ell(28, 30.5, 35.5, 37), "c_steel", rim=1)
    cv.paint(ell(29.8, 32, 33.8, 35.5), "gem", rim=1)
    cv.paint(ell(37, 31.5, 43, 36.5), "brass", rim=1)
    cv.paint(ell(38.5, 33, 41.5, 35.2), "c_sunset", rim=1)
    put(cv, [(31, 33), (39, 33)], "white2", 0)


def scav_head_side(cv, info):
    cv.paint(poly((27, 40), (27.5, 33.5), (33, 29.5), (39, 29), (45, 31.5), (48, 37), (55, 40), (52, 44), (47, 41), (37, 38)),
             "c_moss")
    cv.paint(rect(39, 31, 44, 34), "c_patch", rim=1)
    cv.px[line([(27.5, 37), (37, 35), (47.5, 38)], 2)] = col("c_hide", 1)
    cv.paint(ell(26.5, 33, 34, 40), "c_steel", rim=1)
    cv.paint(ell(28, 34.5, 32, 38.5), "gem", rim=1)


# ------------------------------------------------------------------------------- the pieces
# (id, slots, front, masks, arm wear for the separate arm rig)
PIECES = [
    ("miner_shirt", "top", dig_shirt, dig_shirt_masks, dict(upper=("c_navy", 1.0), checks=_checks, cuff="c_cream")),
    ("miner_dungarees", "bottom", dig_bottom, dig_bottom_masks, None),
    ("miner_belt", "waist", miner_belt, miner_belt_masks, None),
    ("miner_gloves", "arms", dig_gloves, dig_gloves_masks, dict(fore=("c_hide", 0.55, 1.0), hand="c_hide")),
    ("miner_boots", "feet", dig_boots, dig_boots_masks, None),
    ("chef_jacket", "top", cook_top, cook_top_masks, dict(upper=("c_cream", 1.0), fore=("c_cream", 0.0, 0.15))),
    ("chef_trousers", "bottom", cook_bottom, cook_bottom_masks, None),
    ("chef_clogs", "feet", cook_clogs, cook_clogs_masks, None),
    ("explorer_shirt", "top", adv_top, adv_top_masks, dict(upper=("c_khaki", 0.85))),
    ("explorer_shorts", "bottom", adv_bottom, adv_bottom_masks, None),
    ("explorer_belt", "waist", adv_belt, adv_belt_masks, None),
    ("explorer_cuffs", "arms", adv_cuffs, adv_cuffs_masks, dict(fore=("c_hide", 0.45, 0.75))),
    ("explorer_boots", "feet", adv_boots, adv_boots_masks, None),
    ("smith_shirt", "top", craft_shirt, craft_shirt_masks, dict(upper=("tee", 1.0), cuff="c_copper")),
    ("smith_trousers", "bottom", craft_bottom, craft_bottom_masks, None),
    ("smith_apron", "waist", craft_apron, craft_apron_masks, None),
    ("smith_gloves", "arms", craft_gloves, craft_gloves_masks, dict(fore=("c_hide", 0.45, 1.0), hand="c_hide")),
    ("smith_boots", "feet", craft_boots, craft_boots_masks, None),
    ("brawler_jacket", "top", combat_top, laid(combat_top), None),
    ("brawler_trousers", "bottom", combat_bottom, combat_bottom_masks, None),
    ("brawler_sash", "waist", combat_sash, combat_sash_masks, None),
    ("hand_wraps", "arms", combat_wraps, combat_wraps_masks, dict(fore=("c_cream", 0.2, 1.0), hand="c_cream")),
    ("shoulder_guard", "neck", combat_guard, combat_guard_masks, None),
    ("angler_sweater", "top", fish_top, fish_top_masks, dict(upper=("c_cream", 1.0), fore=("c_cream", 0.0, 0.3))),
    ("angler_waders", "bottom", fish_bottom, fish_bottom_masks, None),
    ("wading_belt", "waist", wading_belt, wading_belt_masks, None),
    ("wading_boots", "feet", fish_boots, fish_boots_masks, None),
    ("scrounger_jacket", "top", scav_top, scav_top_masks, dict(upper=("c_moss", 1.0), fore=("c_moss", 0.0, 0.2))),
    ("scrounger_shorts", "bottom", scav_bottom, scav_bottom_masks, None),
    ("scrounger_glove", "arms", scav_glove, scav_glove_masks, None),
    ("scrounger_boots", "feet", scav_boots, scav_boots_masks, None),
]
HANDS_IN_FRONT = ("miner_dungarees", "chef_trousers", "explorer_shorts", "smith_trousers", "brawler_trousers",
                  "angler_waders", "scrounger_shorts")

PACKS = [("explorer_pack", adv_pack), ("landing_net", fish_net), ("finds_sack", scav_sack)]

HATS = [
    ("miner_helmet", dig_head, dig_head_side), ("chef_toque", cook_head, cook_head_side),
    ("pith_helmet", adv_head, adv_head_side), ("smith_goggles", craft_head, craft_head_side),
    ("brawler_headband", combat_head, combat_head_side), ("angler_hat", fish_head, fish_head_side),
    ("scrounger_cap", scav_head, scav_head_side),
]


SETS = {
    "miner": ["miner_helmet", "miner_shirt", "miner_dungarees", "miner_belt", "miner_gloves", "miner_boots"],
    "chef": ["chef_toque", "chef_jacket", "chef_trousers", "chef_clogs"],
    "explorer": ["pith_helmet", "explorer_shirt", "explorer_shorts", "explorer_belt", "explorer_cuffs", "explorer_boots", "explorer_pack"],
    "smith": ["smith_goggles", "smith_shirt", "smith_trousers", "smith_apron", "smith_gloves", "smith_boots"],
    "brawler": ["brawler_headband", "brawler_jacket", "brawler_trousers", "brawler_sash", "hand_wraps", "shoulder_guard"],
    "angler": ["angler_hat", "angler_sweater", "angler_waders", "wading_belt", "wading_boots", "landing_net"],
    "scrounger": ["scrounger_cap", "scrounger_jacket", "scrounger_shorts", "scrounger_glove", "scrounger_boots", "finds_sack"],
}


# ------------------------------------------------------------------------------- from behind (the dive)
def _back_top(mat, sleeve_end, after=None):
    def go(cv, info):
        cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 80), mat)
        cloth(cv, info["arms"] & md.rows(md.SHOULDERS, sleeve_end), mat)
        cv.px[info["arms"] & md.rows(sleeve_end, sleeve_end)] = col(mat, 3)
        cv.px[line([(35.5, 48), (35.5, 76)]) & info["torso"]] = col(mat, 2)
        if after:
            after(cv, info)
    return go


def _back_shirt(mat, sleeve_end):
    """A plain shirt from behind: it ends at her waist, where its front does, and is shaded as the tees are."""
    def go(cv, info):
        cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 66), mat)
        cloth(cv, info["arms"] & md.rows(md.SHOULDERS, sleeve_end), mat)
        cv.px[info["arms"] & md.rows(sleeve_end, sleeve_end)] = col(mat, 3)
        md.back_form(cv, info, mat)
    return go


def _back_work_shirt(mat, sleeve, cuff, checked=False):
    plain = _back_shirt(mat, 57)
    def go(cv, info):
        plain(cv, info)
        yy, xx = np.mgrid[0:H, 0:W]
        if checked:
            _checks(cv, info["torso"] | info["arms"], yy % CHECK == 1, (xx - 35) % CHECK == 3)
        retone(cv, info["arms"] & ~info["torso"], mat, sleeve)
        end = info["arms"] & md.rows(54, 57)
        cv.px[end] = col(cuff, 1)
        cv.px[end & md.rows(57, 57)] = col(cuff, 3)
        if info["arms"][md.SHOULDERS - 4:md.SHOULDERS].any():       # her arms are up: the sleeve ends above her shoulder
            top = info["arms"] & ~info["torso"] & (cv.px[..., 3] > 0)
            cv.px[top & md.rows(md.SHOULDERS, md.SHOULDERS + 3)] = col(cuff, 1)
            cv.px[top & md.rows(md.SHOULDERS + 1, md.SHOULDERS + 1)] = col(cuff, 0)
            cv.px[top & (md.rows(md.SHOULDERS, md.SHOULDERS) | md.rows(md.SHOULDERS + 4, md.SHOULDERS + 4))] = col(cuff, 3)
        cv.paint(poly((29.5, 42), (41.5, 42), (43, 46), (35.5, 48), (28, 46)), sleeve, rim=1)
    return go


def _back_apron(cv, info):
    """Its straps cross on her back and run into the band."""
    _back_straps("c_hide")(cv, info)
    _back_band("c_hide")(cv, info)


def _back_stripes(cv, info):
    body = (info["torso"] | info["arms"]) & lo.is_mat(cv.px, "c_cream")
    for y in (50, 55, 60, 65, 70):
        cv.px[body & md.rows(y, y + 1)] = col("c_navy", 1)


def _back_straps(mat):
    def go(cv, info):
        for x0, x1 in ((29, 42), (42, 29)):
            cv.px[line([(x0, 50), (x1, 74)], 2) & info["torso"]] = col(mat, 1)
    return go


def _back_legs(mat, low, belt):
    def go(cv, info):
        md._shorts(cv, info, mat, low)
        cv.px[info["torso"] & md.rows(73, 74) & lo.is_mat(cv.px, mat)] = col(belt, 1)
    return go


def _back_band(mat):
    def go(cv, info):
        cv.paint(info["torso"] & md.rows(72, 75), mat, outline=False)
    return go


def _back_wrists(mat, band_mat):
    def go(cv, info):
        ys = np.nonzero(info["hands"].any(1))[0]
        if len(ys):
            top = int(ys[0])
            m = info["arms"] & md.rows(top - 8, top - 1)
            cloth(cv, m, mat)
            cv.px[m & md.rows(top - 8, top - 7)] = col(band_mat, 1)
        cloth(cv, info["hands"], mat)
    return go


def _back_boots(mat, trim, depth):
    def go(cv, info):
        md._back_shoes(cv, info["legs"], mat, trim, mat, depth)
    return go


def _back_pack(draw):
    def go(cv, info):
        cv.px[line([(29, 50), (31, 68)], 2) & info["torso"]] = col("c_hide", 1)
        t = Canvas()
        draw(t)
        px = t.px[:, ::-1]
        px = np.roll(px, 12, axis=1)                       # over the middle of her back, seen from behind
        m = px[..., 3] > 0
        cv.px[m] = px[m]
    return go


def _back_guard(cv, info):
    yy, xx = np.mgrid[0:H, 0:W]
    arm = info["arms"] & (xx < 36)
    t = Canvas()
    guard(t, mirror(arm))
    px = t.px[:, ::-1]
    cv.px[px[..., 3] > 0] = px[px[..., 3] > 0]


BACK_BODY = {
    "miner_shirt": _back_work_shirt("c_navy", "c_navy", "c_cream", True), "miner_dungarees": _back_legs("c_earth", 104, "c_earth"), "miner_belt": _back_band("c_hide"),
    "miner_gloves": _back_wrists("c_hide", "c_patch"), "miner_boots": _back_boots("c_hide", "c_patch", 13),
    "chef_jacket": _back_top("c_cream", 63), "chef_trousers": _back_legs("c_steel", 104, "c_cream"),
    "chef_clogs": _back_boots("tee", "c_red", 9),
    "explorer_shirt": _back_top("c_khaki", 59), "explorer_shorts": _back_legs("c_navy", 92, "c_navy"), "explorer_belt": _back_band("c_hide"),
    "explorer_cuffs": _back_wrists("c_hide", "c_hide"), "explorer_boots": _back_boots("c_hide", "brass", 11),
    "explorer_pack": _back_pack(adv_pack_draw),
    "smith_shirt": _back_work_shirt("c_teal", "tee", "c_copper"), "smith_trousers": _back_legs("tee", 104, "tee"), "smith_apron": _back_apron,
    "smith_gloves": _back_wrists("c_hide", "c_copper"), "smith_boots": _back_boots("c_hide", "c_copper", 13),
    "brawler_jacket": _back_top("c_wine", 47), "brawler_trousers": _back_legs("c_navy", 99, "c_navy"), "brawler_sash": _back_band("c_gold"),
    "hand_wraps": _back_wrists("c_cream", "c_cream"), "shoulder_guard": _back_guard,
    "angler_sweater": _back_top("c_cream", 65, _back_stripes), "angler_waders": _back_legs("c_wader", 107, "c_wader"), "wading_belt": _back_band("c_hide"),
    "wading_boots": _back_boots("c_rubber", "c_wader", 12), "landing_net": _back_pack(net_draw),
    "scrounger_jacket": _back_top("c_moss", 63), "scrounger_shorts": _back_legs("c_earth", 92, "c_patch"),
    "scrounger_glove": _back_wrists("c_patch", "c_hide"), "scrounger_boots": _back_boots("c_hide", "c_patch", 9),
    "finds_sack": _back_pack(sack_draw),
}
BACK_BENT = {
    "miner_belt": ad.bent_belt("c_hide"), "explorer_belt": ad.bent_belt("c_hide"), "smith_apron": ad.bent_belt("c_hide"),
    "brawler_sash": ad.bent_belt("c_gold"), "wading_belt": ad.bent_belt("c_hide"),
    "miner_dungarees": ad.bent_trousers("c_earth", "c_earth"), "chef_trousers": ad.bent_trousers("c_steel", "c_cream"),
    "explorer_shorts": ad.bent_trousers("c_navy", "c_navy"), "smith_trousers": ad.bent_trousers("tee", "tee"),
    "brawler_trousers": ad.bent_trousers("c_navy", "c_navy"), "angler_waders": ad.bent_trousers("c_wader", "c_wader"),
    "scrounger_shorts": ad.bent_trousers("c_earth", "c_patch"),
}
for _id, _mat, _trim in (("miner_boots", "c_hide", "c_patch"), ("chef_clogs", "tee", "c_red"),
                         ("explorer_boots", "c_hide", "brass"), ("smith_boots", "c_hide", "c_copper"),
                         ("wading_boots", "c_rubber", "c_wader"), ("scrounger_boots", "c_hide", "c_patch")):
    BACK_BENT[_id] = (lambda m, t: lambda cv, info: md._back_shoes(cv, info["shins"], m, t, m, 8))(_mat, _trim)


def _back_hat(name):
    """The same hat as everywhere else (lily_hats), seen from behind."""
    def go(cv, ctx):
        import lily_hats
        getattr(lily_hats, name)(cv, "back", ctx.head)
    return go


def _back_helmet(cv, ctx):
    """The front view's helmet without its lamp, which is out of sight."""
    for (x, y), tone in _helmet(36, lambda x: 37, 0, 36).items():
        cv.px[y, x] = col("c_hat", tone)


def _back_headband(cv, ctx):
    """The same band as everywhere else (lily_hats): its knot and ends, seen from behind, without the plate."""
    import lily_hats
    lily_hats.brawler_headband(cv, "back", ctx.head)


def _back_goggles(cv, ctx):
    """The same cap as everywhere else (lily_hats), seen from behind."""
    import lily_hats
    lily_hats.smith_goggles(cv, "back", ctx.head)


BACK_HEADS = {
    "miner_helmet": _back_helmet, "chef_toque": _back_hat("toque"),
    "pith_helmet": _back_hat("pith"), "smith_goggles": _back_goggles,
    "brawler_headband": _back_headband, "angler_hat": _back_hat("angler"),
    "scrounger_cap": _back_hat("scrounger"),
}
