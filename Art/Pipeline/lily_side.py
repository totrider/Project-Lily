"""Side view (profile) of Lily for the walk cycle. She faces LEFT; the game mirrors it to walk right.
Same palette, outfit and proportions as the front base (lily_base2.py), 72x128 canvas, feet on row 125/126.
Legs are digitigrade: hip -> knee (forward) -> hock (back, raised) -> toes (forward, on the ground), solved with
two-bone IK from the hip to the hock, with the foot segment hanging down from the hock to the toe target.

Usage: python lily_side.py <out_dir>   -> side_stand.png (one pose, for review) and walk_side_NN.png
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_base2 as lb
import lily_pixels as lp
import lily_neck
import lily_scales
import lily_wear
from lily_pixels import MAT, Canvas, ell, grow, line, poly, rect, rgb, shift, stamp

W, H = lb.W, lb.H
lp.W, lp.H = W, H
CX = 42.0          # body centre line of the profile
GROUND = 126       # row of the lowest nail pixel
MAT["red_far"] = ("c63e2c", "b2332a", "8c2822", "571717")        # limbs on the far side: a step darker
MAT["cream_far"] = ("f0cfb4", "dfae90", "c08c75", "8a5a48")


def tube(path, r0, r1):
    n = len(path)
    return stamp([(x, y, r0 + (r1 - r0) * i / max(n - 1, 1)) for i, (x, y) in enumerate(path)])


def seg(a, b, r0, r1, n=10):
    return tube([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, n)], r0, r1)


# ---------------------------------------------------------------- legs
LT, LS, LF = 14.5, 13.5, 11.0     # thigh, shin (knee to hock), foot (hock to toe)
CHEEK_FROM = 92            # above this row the tail runs into the back with no line; from it down the cheek is outlined
BELLY_TAPER = (82, 95)     # the belly stripe is full down to the first row and gone by the second


def leg_joints(hip, toe, foot_angle):
    """Hip, knee, hock, toe for a digitigrade leg whose toe is at `toe`; foot_angle in degrees above the ground, the hock
    sitting behind (to the right of) the toe."""
    a = math.radians(foot_angle)
    hock = (toe[0] + LF * math.cos(a), toe[1] - LF * math.sin(a))
    dx, dy = hock[0] - hip[0], hock[1] - hip[1]
    d = min(max(math.hypot(dx, dy), abs(LT - LS) + 0.5), LT + LS - 0.3)
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    aa = (LT * LT - LS * LS + d * d) / (2 * d)
    hh = math.sqrt(max(LT * LT - aa * aa, 0.0))
    mx, my = hip[0] + ux * aa, hip[1] + uy * aa
    nx, ny = -uy, ux
    if nx > 0:                    # the knee points forward (left)
        nx, ny = -nx, -ny
    knee = (mx + nx * hh, my + ny * hh)
    return hip, knee, hock, toe


def leg_mask(j):
    hip, knee, hock, toe = j
    thigh = seg(hip, knee, 6.4, 4.4)
    shin = seg(knee, hock, 4.4, 2.6)
    foot = seg(hock, toe, 2.8, 3.2)
    toe_block = ell(toe[0] - 8.5, toe[1] - 5.2, toe[0] + 2.0, toe[1] + 0.4)    # toes run forward (left) from the toe point
    return thigh | shin | foot | toe_block


def leg_details(cv, j, far):
    """Nail at the front of the toes (a blunt dark nail facing forward and slightly down), hock highlight."""
    hip, knee, hock, toe = j
    nx, ny = int(round(toe[0] - 8)), int(round(toe[1] - 2.5))
    nail = ell(nx - 2.2, ny - 2.2, nx + 1.4, ny + 3.0)
    cv.px[nail] = (*rgb(MAT["claw"][1]), 255)
    cv.px[ny - 1, nx - 1] = (*rgb(MAT["claw"][0]), 255)


# ---------------------------------------------------------------- body
FRONT = [(62, 4.0), (64, 6.0), (67, 9.0), (70, 11.5), (73, 11.0), (76, 8.0), (80, 5.5), (85, 6.0), (91, 7.5), (98, 7.0)]
BACK = [(62, 4.0), (64, 6.5), (68, 7.0), (72, 7.5), (76, 6.5), (80, 6.0), (85, 9.5), (91, 13.0), (98, 11.0)]


NECK_SLIM = 2.5     # pixels the extra neck rows are narrowed at the back (at their middle)
NOD = 20.0          # columns the drawn head travels per unit of the walk's head tilt (about 2 px over a stride)
TPL_EXTRA = 0       # extra neck rows inserted into the head template (see VARIANTS U3)
TORSO_TOP = 62      # row of the neck base; the torso is stretched between it and the hips (row 98), see PROPORTIONS


def torso_mask(lean=0.0):
    ys = np.arange(TORSO_TOP, 99)
    y0 = 62 + (ys - TORSO_TOP) * 36.0 / (98 - TORSO_TOP)           # sample the profile tables stretched to the torso length
    f = np.interp(y0, [k[0] for k in FRONT], [k[1] for k in FRONT])
    b = np.interp(y0, [k[0] for k in BACK], [k[1] for k in BACK])
    sh = lean * (98 - ys) / (98 - TORSO_TOP)            # the upper body leans a little forward (left) while walking
    return poly(*([(CX - ff - s, y) for ff, s, y in zip(f, sh, ys)] + [(CX + bb - s, y) for bb, s, y in zip(b[::-1], sh[::-1], ys[::-1])]))


RUMP_TOP = 76     # from this row down the back half of the torso follows the rump curve instead of the BACK table


def rump_mask():
    """The rear as one round curve, leaving the straight of the back without a step, fullest just above the hip joint and
    tucked back in by the crotch row (98) into the back of the thigh. The BACK table alone ended flat at the hips."""
    curve = (lb.cubic((CX + 5.6, RUMP_TOP), (CX + 5.8, 86.0), (CX + 10.7, 89.0), (CX + 10.7, 94.0), 16)
             + lb.cubic((CX + 10.7, 94.0), (CX + 10.7, 97.5), (CX + 8.0, 99.4), (CX + 4.0, 99.4), 12))
    return poly(*(curve + [(CX, 99.4), (CX, RUMP_TOP)]))


ARM_UPPER, ARM_FORE = 10.5, 9.5      # arm segment lengths (the hand ends level with the front view's)
BUST_DY = 3          # the template bust is moved this many rows down, to the front view's bust height


def arm_joints(shoulder, upper_deg, bend_deg):
    """Arm hanging from the shoulder: the upper arm swings by upper_deg from straight down (positive = forward/left),
    the forearm bends further forward by bend_deg."""
    a = math.radians(upper_deg)
    elbow = (shoulder[0] - ARM_UPPER * math.sin(a), shoulder[1] + ARM_UPPER * math.cos(a))
    b = math.radians(upper_deg + bend_deg)
    wrist = (elbow[0] - ARM_FORE * math.sin(b), elbow[1] + ARM_FORE * math.cos(b))
    return shoulder, elbow, wrist, b


def arm_mask(j):
    sh, el, wr, b = j
    upper = seg(sh, el, 3.6, 2.5)
    fore = seg(el, wr, 2.5, 1.7)
    # profile hand continuing the forearm: slim, tapering, curling slightly forward, with two thin claws
    dx, dy = -math.sin(b), math.cos(b)
    nx, ny = -dy, dx
    hand = poly((wr[0] - nx * 1.6, wr[1] - ny * 1.6), (wr[0] + nx * 1.6, wr[1] + ny * 1.6),
                (wr[0] + dx * 7.6 + nx * 1.2, wr[1] + dy * 7.6 + ny * 1.2), (wr[0] + dx * 7.6 - nx * 0.8, wr[1] + dy * 7.6 - ny * 0.8))
    tip = (wr[0] + dx * 8.0, wr[1] + dy * 8.0)
    claws = []
    for k in range(3):
        claws.append((int(round(tip[0] + dx * k)), int(round(tip[1] + dy * k))))
    cm = np.zeros((H, W), dtype=bool)
    for x, y in claws:
        cm[y, x] = True
    return upper | fore | hand | cm, claws


def tail_path(sway=0.0, lag=0.0, bob=0.0):
    """The tail follows the hips with a delay: the root rises and falls with the hips, the middle swings up and down by
    `sway`, and the tip swings forward and back by `lag`, so it whips instead of moving as one stiff piece."""
    # the shape of the reference model's tail (thick at the back, a fine point), hanging relaxed: the model itself holds a stiff bind pose
    p0 = (CX + 3.0, 92.0 + bob)
    p1 = (CX + 14.0 + lag * 0.6, 92.0 + sway * 0.3 + bob * 0.5)
    p2 = (CX + 17.0 + lag * 1.0, 114.0 + sway * 0.7)
    p3 = (CX + 29.0 + lag * 1.0, 113.0 + sway * 1.0)
    return lb.cubic(p0, p1, p2, p3, 80)


# ---------------------------------------------------------------- head (profile)
HC = (CX - 5.5, 50.5)        # head centre
NECK_R = (5.2, 6.8)           # neck radius at the head and at the shoulders
HS = 0.85                     # head scale (1.0 = the size of the first profile draft)
WALK_FRAMES = 12              # frames in the walk cycle (12 fps: one second per cycle)
# a casual stroll, not a march: short relaxed steps, low feet, a small bob, loose bent arms that swing little and late
WALK = dict(stride=12.5, lift=5.0, stance=0.6, bob=1.3, lean0=1.6, lean_amp=0.5,
            arm_mean=-4.0, arm_swing=27.0, arm_lag=0.10, far_arm_scale=0.9, bend_base=16.0, bend_amp=50.0)
WALK_SPEED = round(2 * WALK["stride"] / (WALK["stance"] * (WALK_FRAMES / 12.0)), 1)   # window px/s at which the feet do not slide
TEMPLATE_SHIFT = (-2, -1)     # where the user's head template sits relative to the nose tip of the generated head (pixels)
HORN = dict(path=((3.0, -8.0), (11.0, -15.5), (23.0, -19.5)), base=6.2, power=1.6)   # horn control points (head offsets), base radius, taper


def eye_lens(ex, ey, wf=4.2, wb=5.6, top=3.9, bottom=2.6, tilt=1.6):
    """Almond eye lying along the face: pointed corners, the outer (back) corner raised by `tilt`; it reaches `wf` pixels
    toward the front and `wb` toward the back of the head. Returns (mask, upper lid polyline, lower lid polyline)."""
    us = np.linspace(0, 1, 28)
    xs = ex - wf + (wf + wb) * us
    base = ey - tilt * (us - 0.5)                      # tilted: the back corner (u=1) sits higher
    upper = [(x, b - top * math.sin(math.pi * u)) for x, b, u in zip(xs, base, us)]
    lower = [(x, b + bottom * math.sin(math.pi * u)) for x, b, u in zip(xs, base, us)]
    m = poly(*(upper + lower[::-1]))
    return m, upper, lower


class HeadFrame:
    """Offsets in 'draft head pixels' relative to the head centre, scaled by HS."""

    def __init__(self, dy=0.0):
        self.hx, self.hy = HC[0], HC[1] + dy

    def p(self, dx, dy):
        return (self.hx + dx * HS, self.hy + dy * HS)

    def e(self, x0, y0, x1, y1):
        a, b = self.p(x0, y0), self.p(x1, y1)
        return ell(a[0], a[1], b[0], b[1])

    def poly(self, *pts):
        return poly(*[self.p(x, y) for x, y in pts])

    def bez(self, a, b, c, n=14):
        return lb.bez(self.p(*a), self.p(*b), self.p(*c), n)


def head_geometry(dy=0.0, tilt=0.0):
    """Masks of the head, neck and the cream throat. The head and neck are painted together with the torso (one
    silhouette), so the head grows out of the body instead of sitting on it."""
    f = HeadFrame(dy)
    skull = f.e(-11.0, -13.0, 12.0, 11.0)
    brow_slope = f.poly((-12.0, -3.0), (-1.0, -12.0), (1.0, 2.0), (-12.0, 2.0))      # forehead running down to the muzzle
    snout = f.e(-20.5, -0.5, -3.0, 8.0)
    nose = f.e(-21.0, -1.8, -15.0, 3.4)
    jaw = f.e(-17.5, 4.0, -0.5, 11.5)
    # the horn is the skull rising: a thick base that merges with the crown, tapering fast (concave) to a sharp tip
    # (on the reference model the horn starts well behind the eye, over the back half of the skull, and sweeps up and back)
    pts = HORN["path"] if "path" in HORN else ((3.0, -8.0), (11.0, -15.5), (23.0, -19.5))
    if "crown" in HORN:
        # a domed crown: the head outline is one convex curve from the bridge of the nose over the forehead up to the horn
        # tip (no flat top), then a concave curve down the back of the head into the nape
        cr = HORN["crown"]
        top = lb.cubic(*[f.p(*q) for q in cr["top"]], 30)
        back = lb.bez(f.p(*cr["top"][-1]), f.p(*cr["back_ctrl"]), f.p(*cr["back_end"]), 14)
        horn_path = [(x, y) for x, y in top]
        horn = poly(*(list(top) + list(back) + [f.p(-2.0, 4.0), f.p(-13.0, 3.0)]))
        pts = None
    if pts is None:
        pass
    elif len(pts) == 3:
        horn_path = f.bez(*pts, 22)
    else:                                              # four control points: a cubic, for horns with an S curve
        horn_path = lb.cubic(*[f.p(*q) for q in pts], 22)
    if "crown" not in HORN:
        n_h = len(horn_path)
        horn = stamp([(x, y, (0.3 + HORN["base"] * (1 - i / (n_h - 1)) ** HORN["power"]) * HS) for i, (x, y) in enumerate(horn_path)])
    spine_big = f.poly((9.0, 0.5), (16.5, 3.5), (9.0, 6.5))          # small ear spines, back and down
    spine_small = f.poly((8.0, 7.5), (13.0, 11.0), (6.5, 11.0))
    if HORN.get("fill"):    # blend the horn's underside into the back of the skull: no notch where the horn leaves the head
        horn |= f.poly((6.0, -12.0), (13.5, -13.0), (12.5, -3.0), (5.0, -2.0))
    head = skull | brow_slope | snout | nose | jaw | horn | spine_big | spine_small
    tpl = HORN.get("template")
    if tpl and os.path.exists(tpl):
        # the user's own sprite shows the wanted head top and horns (two horns, near and far, sweeping back): use its top
        # outline as the master shape. It is placed so its nose tip lands on this head's nose tip (same pixel scale).
        tpl_rgba = np.array(Image.open(tpl).convert("RGBA"))
        if TPL_EXTRA:
            # the extra neck rows start as a copy of a plain neck row (no inner dark pixel, it would stack into a bar) and taper
            # edge by edge toward the row below, so the neck narrows instead of thickening
            r25, r26 = tpl_rgba[25], tpl_rgba[26]
            x25 = np.nonzero(r25[:, 3] > 0)[0]
            x26 = np.nonzero(r26[:, 3] > 0)[0]
            dl = max(0, int(x26.min() - x25.min()))           # how far the front edge moves in over the rows
            dr = max(0, int(x25.max() - x26.max()))           # and the back edge
            new_rows = []
            for i in range(TPL_EXTRA):
                row = r25.copy()
                xs_r = np.nonzero(row[:, 3] > 0)[0]
                dark = lambda c: c[0] < 175 and c[1] < 46
                for x in xs_r[1:-1]:
                    if dark(row[x]):                           # a dark pixel inside the neck: take the next light one to its right
                        nx = x + 1
                        while nx < xs_r[-1] and dark(row[nx]):
                            nx += 1
                        row[x] = row[nx]
                cl = int(round(dl * (i + 1) / (TPL_EXTRA + 1)))
                cr = int(round(dr * (i + 1) / (TPL_EXTRA + 1) + NECK_SLIM * math.sin(math.pi * (i + 1) / (TPL_EXTRA + 1))))   # slimmer in the middle of the extra length
                xl, xr = xs_r.min(), xs_r.max()
                if cl:
                    edge = row[xl].copy()
                    row[xl:xl + cl] = 0
                    row[xl + cl] = edge
                if cr:
                    edge = row[xr].copy()
                    row[xr - cr + 1:xr + 1] = 0
                    row[xr - cr] = edge
                new_rows.append(row)
            tpl_rgba = np.insert(tpl_rgba, [25] * TPL_EXTRA, np.array(new_rows), axis=0)
        if HORN.get("own"):        # the template's swept horn reads as a tail: cut it off and draw real horns (see draw_own_horns)
            tpl_rgba[0:8, 18:] = 0
            tpl_rgba[8:13, 25:] = 0
        a = tpl_rgba[..., 3] > 0
        nx, ny = f.p(-21.0, 1.0)
        ox, oy = int(round(nx)) + TEMPLATE_SHIFT[0], int(round(ny - 14.5)) + TEMPLATE_SHIFT[1]
        if lb.APPROVED:            # her drawn head is never sheared: it nods forward and back as one piece, whole pixels
            ox, tilt = ox + int(round(tilt * NOD)), 0.0
        tmask = np.zeros((H, W), dtype=bool)
        for y in range(0, 31 + TPL_EXTRA):             # a nod: the rows above the neck shear sideways by `tilt` px per row
            sx = int(round(tilt * (28 - y))) if y < 26 else 0
            for x in np.nonzero(a[y])[0]:
                if 0 <= y + oy < H and 0 <= x + ox + sx < W:
                    tmask[y + oy, x + ox + sx] = True
        top_edge = np.full(W, 10 ** 6)
        for x in range(W):
            col = np.nonzero(tmask[:, x])[0]
            if len(col):
                top_edge[x] = col.min()
        yy_, xx_ = np.mgrid[0:H, 0:W]
        tx0 = np.nonzero(tmask.any(axis=0))[0]
        cut = (xx_ >= ox + 10) & (xx_ <= tx0.max()) & (yy_ < top_edge[xx_])         # nothing of mine above the user's top outline
        head = (head & ~cut) | tmask
        horn = np.zeros((H, W), dtype=bool)                                          # no extra horn shading: the template defines the shape
        tpl_info = (tpl_rgba, ox, oy, tilt)
        own_info = (ox, oy, tilt, tmask)
    else:
        own_info = None
        tpl_info = None
    top = f.p(1.5, 5.0)
    neck = tube(lb.bez(top, (top[0] + 1.0, top[1] + 8.0), (CX - 1.0, TORSO_TOP + 4.0), 14), NECK_R[0], NECK_R[1])
    mouth = [f.p(-19.5, 6.3), f.p(-15.5, 7.6), f.p(-11.0, 7.6), f.p(-7.0, 6.2), f.p(-4.0, 4.0)]
    cream = poly(*(mouth + [f.p(-1.5, 5.5), f.p(2.5, 12.0), (CX - 1.5, 62.0), (CX - 0.5, 70.0),
                            (CX - 8.0, 70.0), f.p(-5.5, 13.0), f.p(-14.0, 13.0), f.p(-21.5, 8.0)]))
    return dict(f=f, hx=f.hx, hy=f.hy, skull=skull | brow_slope, head=head, neck=neck, horn=horn, horn_path=horn_path, mouth=mouth, cream=cream,
                tpl=tpl_info, own=own_info)


def shade_head(cv, ox, oy):
    """Depth on the profile head, in the user's palette: a shadow under the jaw on the neck, a stippled cheek shade behind the
    jaw, and a lighter muzzle ridge. Only plain base-red pixels are touched, never outlines, eye, teeth or cream."""
    red = [np.array(rgb(MAT["red"][i])) for i in (0, 1, 2)]
    cream = np.array(rgb(MAT["cream"][1]))
    px = cv.px

    def is_base(y, x):
        return 0 <= y < H and 0 <= x < W and px[y, x, 3] > 0 and (px[y, x, :3] == red[1]).all()

    def is_cream(y, x):
        return 0 <= y < H and 0 <= x < W and px[y, x, 3] > 0 and (px[y, x, :3] == cream).all()

    # jaw shadow: the base-red pixels right under the cream throat get the shade colour (two rows deep)
    todo = []
    for y in range(oy + 14, oy + 34):
        for x in range(W):
            if is_base(y, x) and (is_cream(y - 1, x) or is_cream(y - 2, x)):
                todo.append((y, x))
    for y, x in todo:
        px[y, x] = (*red[2], 255)
    # cheek: a checkerboard of shade behind the jaw corner, in the lit area behind the eye
    for y in range(oy + 14, oy + 21):
        for x in range(ox + 14, ox + 22):
            if (x + y) % 2 == 0 and is_base(y, x) and ((x - (ox + 18)) / 4.0) ** 2 + ((y - (oy + 17)) / 3.5) ** 2 <= 1.0:
                px[y, x] = (*red[2], 255)


SHADE_NECK = True     # shading for the sloping neck and the throat edge (see shade_neck)


def shade_neck(cv, ox, oy):
    """Shading for the neck, drawn over the template in the template's own palette so it stays put in every frame: a one-pixel
    shade where the red neck meets the cream throat, and a two-pixel shade down the back of the neck (the side turned away from
    the light). Only plain base-red pixels change, and a shade pixel with no shade pixel above or below it is dropped, so runs
    stay clean and no stray single pixels appear."""
    base = np.array(rgb(MAT["red"][1]))
    cream = np.array(rgb(MAT["cream"][1]))
    px = cv.px
    opaque = px[..., 3] > 0
    is_base = opaque & (px[..., :3] == base).all(axis=-1)
    is_cream = opaque & (px[..., :3] == cream).all(axis=-1)
    y0, y1 = oy + 15, oy + 30                    # the neck, from under the cheek to the shoulders
    cand = np.zeros_like(is_base)
    for y in range(y0, y1):
        xs_ = np.nonzero(is_base[y])[0]
        if not len(xs_):
            continue
        for x in xs_:
            if x > 0 and is_cream[y, x - 1]:                              # next to the throat
                cand[y, x] = True
        back = np.nonzero(opaque[y])[0].max()                              # the back outline of this row
        for x in range(back - 3, back):
            if 0 <= x < W and is_base[y, x]:
                cand[y, x] = True
    keep = cand & (np.roll(cand, 1, axis=0) | np.roll(cand, -1, axis=0))
    px[keep] = (*rgb(MAT["red"][2]), 255)


def draw_own_horns(cv, own):
    """Horns drawn over the user's head template: thick cones that grow out of the top-back of the skull and curve back,
    with a darker underside, a light top edge, a tinted tip and one outline (none where the horn meets the skull).
    Control points are in template pixels. A far horn peeks out behind the near one."""
    ox, oy, tilt, skull = own
    spec = HORN["own"]
    sx = int(round(tilt * 28))
    for name in ("far", "near"):
        h = spec.get(name)
        if not h:
            continue
        pts = [(x + ox + sx, y + oy) for x, y in h["path"]]
        path = lb.bez(*pts, 24) if len(pts) == 3 else lb.cubic(*pts, 24)
        n = len(path)
        m = stamp([(x, y, 0.4 + h["base"] * (1 - i / (n - 1)) ** h.get("power", 1.4)) for i, (x, y) in enumerate(path)])
        yy0, xx0 = np.mgrid[0:H, 0:W]
        m &= ~((xx0 < ox + sx + 21) & (yy0 > oy + 5))          # never over the eye
        if name == "far":
            m &= ~skull
        edge = grow(m) & ~m
        # shading: the side facing down/forward (toward the face) is the shade, the top/back edge the light
        axis = np.array(path)
        yy, xx = np.mgrid[0:H, 0:W]
        ay = np.interp(xx, axis[:, 0][np.argsort(axis[:, 0])], axis[:, 1][np.argsort(axis[:, 0])])
        under = m & (yy > ay + 0.6)
        top = m & (yy < ay - 1.2) & ~grow(~m)
        base_col = MAT["red"][1] if name == "near" else MAT["red"][2]
        cv.px[edge & ~skull] = (*rgb(MAT["red"][3]), 255)
        cv.px[m] = (*rgb(base_col), 255)
        cv.px[under] = (*rgb(MAT["red"][2] if name == "near" else MAT["red"][3]), 255)
        cv.px[top] = (*rgb(MAT["red"][0] if name == "near" else MAT["red"][1]), 255)
        tip = h.get("tip", 0.0)
        if tip:       # a lighter, horn-coloured tip like the reference horns
            k0 = int(n * (1 - tip))
            tm = m & (np.hypot(xx - path[k0][0], yy - path[k0][1]) < 99)
            tmask = np.zeros((H, W), dtype=bool)
            for x, y in path[k0:]:
                tmask[int(round(y)), int(round(x))] = True
            tmask = grow(grow(tmask)) & m & ((xx - path[k0][0]) * (path[-1][0] - path[k0][0]) + (yy - path[k0][1]) * (path[-1][1] - path[k0][1]) >= 0)
            cv.px[tmask & ~under] = (*rgb(h.get("tipcol", "f2b9a4")), 255)


FACE = None          # optional function(template pixels) -> template pixels, applied after the blink (see lily_faces.py)


def tpl_blink(rgba, state):
    """The template's eye with the lid lowered. `state`: "half" (lid over the top two rows) or "closed" (the whole eye is
    skin, with a lash line curving along its lower edge). Template pixel coordinates: the eye is rows 7 to 11, columns 11 to 16."""
    out = rgba.copy()
    skin = (*rgb(MAT["red"][1]), 255)
    ink = (0x2a, 0x10, 0x14, 255)
    rows = range(5, 8) if state == "half" else range(5, 12)
    for y in rows:
        for x in range(10, 19):
            r, g_, b, a = (int(v) for v in out[y, x])
            # eye white, iris, or the dark of the eye (pupil and lashes are one ink shape in the template)
            if a and ((r > 200 and g_ > 200 and b > 200) or (g_ > r + 40 and g_ > b + 40) or (r < 0x40 and g_ < 0x20)):
                out[y, x] = skin
    if state == "half":
        line_px = [(7, x) for x in range(11, 18)]
    else:       # a lash line sagging along the bottom of the eye, flicking up at the back
        line_px = [(9, 11), (10, 12), (10, 13), (10, 14), (10, 15), (9, 15), (9, 16), (9, 17), (8, 17)]
    for y, x in line_px:
        out[y, x] = ink
    return out


def draw_head_details(cv, g, blink=False):
    """Everything on the head except the red silhouette: horn volume, cream jaw and throat, mouth, eye, brow."""
    f = g["f"]
    hx, hy = g["hx"], g["hy"]
    body = g["head"] | g["neck"]
    if g.get("tpl") is not None:
        # the user's own pixels for the whole head: horns, face, eye, spines, jaw and throat (rows 0 to 30 of their sprite)
        rgba, ox, oy, tilt = g["tpl"]
        if blink:
            rgba = tpl_blink(rgba, "closed" if blink is True else blink)
        if FACE is not None:       # an expression: lily_faces.py repaints the eye and mouth of the template
            rgba = FACE(rgba)
        LAST["tpl_origin"], LAST["tpl_tilt"] = (ox, oy), tilt
        for y in range(-1, 31 + TPL_EXTRA):
            if not (0 <= y + oy < H):
                continue
            sx = int(round(tilt * (28 - y))) if 0 <= y < 26 else 0
            row = np.zeros((W, 4), dtype=np.uint8)                       # replace the whole row: nothing of mine stays outside their shape
            for x in range(rgba.shape[1]):
                if y >= 0 and rgba[y, x, 3] and 0 <= x + ox + sx < W:
                    if y >= 24 and int(rgba[y, x, 2]) > int(rgba[y, x, 0]) + 10:
                        continue               # the teal bust is copied separately (BUST_DY rows lower), not here
                    row[x + ox + sx] = rgba[y, x]
            cv.px[y + oy] = row
        if lb.APPROVED:
            import lily_heads
            LAST["approved_head"] = lily_heads.side(cv.px, ox, oy, blink)
        if g.get("own") is not None and HORN.get("own"):
            draw_own_horns(cv, g["own"])
        if SHADE_HEAD:
            shade_head(cv, ox, oy)
        if SHADE_NECK:
            shade_neck(cv, ox, oy)
        return
    horn, horn_path = g["horn"], g["horn_path"]
    hxs = np.array([p[0] for p in horn_path]); hys = np.array([p[1] for p in horn_path])
    yy, xx = np.mgrid[0:H, 0:W]
    hm = horn & ~g["skull"] & (yy < hy - 8 * HS)        # shade only the free part of the horn, never across the skull
    cv.px[hm & (yy > np.interp(xx, hxs, hys) + 0.8) & ~grow(~hm)] = (*rgb(MAT["horn"][2]), 255)
    cv.px[hm & (yy < np.interp(xx, hxs, hys) - 1.2) & ~grow(~hm)] = (*rgb(MAT["red"][0]), 255)

    cv.paint(g["cream"], "cream", outline=False, shade=False, clip=body)             # under the mouth, along the jaw, down the throat
    cv.px[line(g["mouth"])] = (*rgb(MAT["mouth"][0]), 255)                            # smile, curling up at the end
    fx_, fy_ = f.p(-16, 8.2)
    cv.px[int(fy_), int(fx_)] = (*rgb(MAT["white"][1]), 255)                          # small fang
    nx_, ny_ = f.p(-19, 0.8)
    cv.px[int(ny_), int(nx_)] = (*rgb(MAT["claw"][0]), 255)                           # nostril
    for dx, dy in ((-2.5, 1.5), (0.5, 2.5), (-4.5, 3.5)):                             # freckles on the cheek
        x_, y_ = f.p(dx, dy)
        cv.px[int(y_), int(x_)] = (*rgb(MAT["white"][0]), 255)

    # eye: an almond lying along the face: pointed corners, half-covered iris at the front, a lash line along the upper lid
    # with a short flick up and back, and an arched brow ridge above it
    ex, ey = f.p(-6.0, -2.5)
    lens, upper, lower = eye_lens(ex, ey, wf=3.9 * HS, wb=5.6 * HS, top=3.9 * HS, bottom=2.6 * HS, tilt=1.6 * HS)
    cv.px[lens] = (*rgb(MAT["white"][1]), 255)
    if not blink:
        inner = lens & ~grow(~lens)                         # keep the iris one pixel inside the eye outline
        iris = ell(ex - 5.2 * HS, ey - 3.6 * HS, ex + 1.2 * HS, ey + 2.8 * HS) & inner        # fills the front of the eye, white stays at the back
        cv.px[iris] = (*rgb(MAT["green"][1]), 255)
        cv.px[iris & ~lb.shift(iris, 0, -2) & ~grow(~iris)] = (*rgb(MAT["green"][2]), 255)
        cv.px[ell(ex - 1.6 * HS, ey - 1.4 * HS, ex + 0.5 * HS, ey + 1.2 * HS) & inner] = (*rgb(MAT["ink"][1]), 255)   # small pupil, green shows in front of it
        cv.px[int(ey - 1.9 * HS), int(ex - 3.2 * HS)] = (*rgb(MAT["white"][0]), 255)
    ink = (*rgb(MAT["ink"][1]), 255)
    n_up = len(upper)
    for i, (x, y) in enumerate(upper[2:-1], start=2):                               # thin at the front, thicker toward the back
        cv.px[int(round(y)), int(round(x))] = ink
        if i > n_up * 0.45:
            cv.px[int(round(y)) - 1, int(round(x))] = ink
    ox, oy = upper[-1]
    for ddx, ddy in ((1, -1), (2, -2), (3, -2)):
        cv.px[int(round(oy)) + ddy, int(round(ox)) + ddx] = ink
    for (x, y) in lower[4:-6]:                                                      # a thin lower lid, only a hint
        cv.px[int(round(y)) + 1, int(round(x))] = (*rgb(MAT["red"][3]), 255)
    # a short, soft brow ridge right above the eye (shade colour, not a dark line)
    brow = lb.bez((ex - 4.5 * HS, ey - 6.4 * HS), (ex - 0.5 * HS, ey - 9.0 * HS), (ex + 5.0 * HS, ey - 6.6 * HS), 9)
    for (x, y) in brow:
        cv.px[int(round(y)), int(round(x))] = (*rgb(MAT["red"][2]), 255)


LAST = {}
JOINTS = {}          # arm joints of the last drawn frame (for things held in the hands)
LOIN = True         # draw her own belt, buckle and loincloth (an outfit with a skirt draws its own instead); "cloth" = the cloth alone, up to a belt she wears
POUCH = True        # draw the pouch (her right hip is the near one only when she faces right)
SHADE_TOP = 62
SHADE_HEAD = False    # cheek stipple and jaw shade: off (they read as noise)
SHADE_BODY = False    # one-pixel edge light/shade on the limbs: off (they read as noise)


def close_outlines(cv, y0, y1):
    """Every visible edge needs an outline pixel. Wherever a light (non-outline) pixel touches empty space, the empty pixel
    beside it becomes outline: dark teal next to teal, the dark red line everywhere else. Rows y0 to y1 only."""
    px = cv.px
    op = px[..., 3] > 0
    lum = px[..., :3].astype(int).sum(axis=-1)
    light = op & (lum >= 330)
    teal = np.zeros_like(op)
    for i in range(3):
        teal |= (px[..., :3] == np.array(rgb(MAT["teal"][i]))).all(axis=-1)
    add_teal = np.zeros_like(op)
    add_red = np.zeros_like(op)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb_empty = ~op & np.roll(np.roll(light, dy, 0), dx, 1)          # empty pixels that touch a light pixel
        src_teal = np.roll(np.roll(light & teal, dy, 0), dx, 1)
        add_teal |= nb_empty & src_teal
        add_red |= nb_empty & ~src_teal
    add_red &= ~add_teal
    for m in (add_teal, add_red):
        m[:y0] = False
        m[y1:] = False
    px[add_teal] = (*rgb(MAT["teal"][3]), 255)
    px[add_red] = (*rgb(MAT["red"][3]), 255)


def fix_chest_slope(cv, keep=None):
    """Rebuild the line from the front of the neck down into the top of the bust, so that it is one smooth curve in every frame.

    The head template (which nods and leans) and the bust template (which does not) meet here, and their leftovers disagree by a
    pixel or two from frame to frame. So the rows between the neck and the bust are redrawn: the front contour eases from the
    neck's front edge to the bust's top-left corner (a quadratic ease: vertical at the neck, leaning into the bust), the skin
    between the contour and the shoulder patch is cream (the chest skin above the bandeau), the contour is the dark red outline,
    and anything to the left of the contour, or left of the bust edge in the first rows of the bust, is deleted."""
    if not lily_wear.TOP:
        return          # no bust to meet: the only teal left would be the loincloth, far below
    px = cv.px
    op = px[..., 3] > 0
    cream = np.array(rgb(MAT["cream"][1]))
    line = np.array(rgb(MAT["red"][3]))
    patch = np.array(rgb(MAT["patch"][1]))
    teal = np.zeros_like(op)
    for i in range(4):
        teal |= (px[..., :3] == np.array(rgb(MAT["teal"][i]))).all(axis=-1) & op
    is_patch = (px[..., :3] == patch).all(axis=-1) & op
    prow = np.nonzero(is_patch.any(axis=1))[0]
    trows = [y for y in range(H) if teal[y].sum() >= 3]
    if not len(prow) or not trows:
        return
    r0 = int(prow.min()) - 1                      # last neck row: its left edge is the neck's front outline
    rb = int(min(trows))                          # first row of the bust
    if rb - r0 < 3:
        return
    xs0 = np.nonzero(op[r0])[0].min()
    xb = np.nonzero(teal[rb])[0].min()            # the bust's top-left corner
    snap = px.copy()
    for y in range(r0 + 1, rb):
        t = (y - r0) / float(rb - r0)
        xc = int(round(xs0 + (xb + 1 - xs0) * t ** 1.6))
        row = snap[y]
        opq = np.nonzero(row[:, 3] > 0)[0]
        if not len(opq):
            continue
        # right limit of the chest skin: the first dark red pixel (the shoulder patch's outline) right of the old left edge
        xr = None
        for x in range(opq.min() + 1, W):
            if row[x, 3] > 0 and (row[x, :3] == line).all() and not (row[x - 1, :3] == cream).all() is False:
                pass
            if row[x, 3] > 0 and ((row[x, :3] == line).all() or (row[x, :3] == patch).all()):
                if x > opq.min() + 1 or True:
                    xr = x
                    # skip the left outline itself: it is the first dark pixel; the second dark pixel is the patch outline
                    if x > opq.min():
                        if (row[opq.min(), :3] == line).all() and x == opq.min():
                            continue
                    break
        if xr is None:
            continue
        px[y, :xr] = 0
        px[y, xc] = (*line, 255)
        for x in range(xc + 1, xr):
            px[y, x] = (*cream, 255)
    # the first rows of the bust: nothing to the left of the teal edge
    for y in range(rb, rb + 6):
        xt = np.nonzero(teal[y])[0]
        if len(xt):
            px[y, :xt.min()] = 0
    # the near arm lies in front of all this: when it swings up across the bust it must not be cut (that left a gap and a
    # dark outline between the upper arm and the forearm)
    if keep is not None:
        k = (keep | grow(keep)) & (snap[..., 3] > 0)
        px[k] = snap[k]


def clean_chest_slope(cv, y0, y1):
    """Where the neck slopes into the top of the bust, the body silhouette behind the template leaves a few light-red skin
    pixels to the left of the cream throat or the teal edge. In rows y0 to y1, any plain skin pixel left of the first cream or
    teal pixel of its row is removed (close_outlines then draws the edge line along what is left)."""
    px = cv.px
    cream = np.array(rgb(MAT["cream"][1]))
    skin = [np.array(rgb(MAT["red"][i])) for i in (0, 1)]
    teal = [np.array(rgb(MAT["teal"][i])) for i in range(4)]
    for y in range(y0, y1):
        opaque = px[y, :, 3] > 0
        first = None
        for x in range(W):
            if opaque[x] and ((px[y, x, :3] == cream).all() or any((px[y, x, :3] == t).all() for t in teal)):
                first = x
                break
        if first is None:
            continue
        for x in range(first):
            if opaque[x] and any((px[y, x, :3] == c).all() for c in skin):
                px[y, x] = 0


def despeckle(cv, y0, y1):
    """Remove stray outline pixels around the bust: the leaning body silhouette is drawn behind the template's chest, so bits of
    its dark red outline can poke out beside the teal. A dark red pixel with at most one opaque neighbour (up, down, left, right)
    is a stray tip, not a line, and is deleted. Repeats once so two-pixel spurs go too."""
    dark = [np.array(rgb(MAT["red"][i])) for i in (2, 3)]
    for _ in range(2):
        a = cv.px[..., 3] > 0
        nb = (np.roll(a, 1, 0).astype(int) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1))
        is_dark = np.zeros_like(a)
        for c in dark:
            is_dark |= (cv.px[..., :3] == c).all(axis=-1)
        teal = np.zeros_like(a)
        for i in range(4):
            teal |= (cv.px[..., :3] == np.array(rgb(MAT["teal"][i]))).all(axis=-1)
        # a red outline pixel with teal right beside it and nothing on its other side is a leftover of the body outline
        # sticking out past the template's bust edge
        beside_teal = np.roll(teal, -1, 1) & ~np.roll(a, 1, 1)
        skin_all = np.zeros_like(a)
        for i in range(4):
            skin_all |= (cv.px[..., :3] == np.array(rgb(MAT["red"][i]))).all(axis=-1)
        kill = a & ((is_dark & (nb <= 1)) | (skin_all & beside_teal))
        kill[:y0] = False
        kill[y1:] = False
        cv.px[kill] = 0


def shade_body(cv, top=SHADE_TOP):
    """Depth for the profile, matching the front view's shading: the plain red surface gets a light edge on the side facing the
    light (left) and a two-pixel shade on the far side (right), so the limbs and torso read as round. The head (rows above
    `top`) is the user's own drawing and is left alone."""
    base = np.array(rgb(MAT["red"][1]))
    occ = cv.px[..., 3] > 0
    bm = occ & (cv.px[..., :3] == base).all(axis=-1)
    bm[:top] = False

    def at(m, dx):         # value of m at x + dx (False outside)
        out = np.zeros_like(m)
        if dx > 0:
            out[:, :-dx] = m[:, dx:]
        else:
            out[:, -dx:] = m[:, :dx]
        return out

    lit = bm & ~at(occ, -2)                     # the first base pixel in from the left outline
    dark = bm & ~at(occ, 3) & ~lit              # up to two base pixels in from the right outline
    cv.px[lit] = (*rgb(MAT["red"][0]), 255)
    cv.px[dark] = (*rgb(MAT["red"][2]), 255)


def tail_underside(cv, tail, path):
    """Seen from the side, the cream underside runs right out to the tail's lower edge, outlined in its own dark tone. A red
    rim below the cream showed the far side of the tail, as if it were rolled toward the viewer."""
    pts = np.array(path, dtype=float)
    under = np.zeros_like(tail)
    for y, x in zip(*np.nonzero(tail)):
        i = int(np.argmin(((pts - (x, y)) ** 2).sum(axis=1)))
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        tx, ty = (b - a) / np.linalg.norm(b - a)
        under[y, x] = i > 2 and tx * (y - pts[i][1]) - ty * (x - pts[i][0]) > 0.22 * (6.2 - 5.5 * i / (len(pts) - 1))      # the underside: a share of the width there
    cv.px[under] = (*rgb(MAT["cream"][1]), 255)
    # the outline lies just OUTSIDE the tail's shape: under the cream it takes the cream's own dark tone
    dark = (cv.px[..., :3] == np.array(rgb(MAT["red"][3]))).all(axis=-1) & (cv.px[..., 3] > 0)
    beside = np.zeros_like(tail)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        beside |= np.roll(under, (dy, dx), (0, 1))
    cv.px[beside & dark & ~tail] = (*rgb(MAT["cream"][3]), 255)

def blend_tail_root(cv, torso, tail, leg, seat=None):
    rows = np.mgrid[0:H, 0:W][0]
    # the tail grows out of the lower back: no outline or rim shade where the two shapes meet (only the outer edge has one)
    inside = ~grow(~(torso | leg | tail))
    seam = inside & grow(grow(grow(tail))) & grow(grow(grow(torso))) & (rows < 97)
    for tone in (2, 3):
        cv.px[seam & (cv.px[..., :3] == np.array(rgb(MAT["red"][tone]))).all(axis=-1)] = (*rgb(MAT["red"][1]), 255)
    # ...but lower down the cheek lies in front of the tail, and its edge is drawn
    # `seat` = the shape whose back edge is the cheek: the profile's own rump, else (the turn poses) her torso and leg
    rump = rump_mask() if seat is None else seat
    edge = np.zeros_like(rump)
    for y in range(CHEEK_FROM, 97):                                  # down the back of the cheek: one pixel a row
        xs = np.flatnonzero(rump[y])
        if len(xs):
            edge[y, xs[-1]] = True
    for x in range(int(CX) + 6, int(CX) + 11) if seat is None else ():                               # round under it: one pixel a column
        ys = np.flatnonzero(rump[:, x])
        if len(ys):
            edge[ys[-1], x] = True
    cheek = edge & grow(tail & ~(torso | leg))                       # only where the tail is behind it
    cv.px[cheek] = (*rgb(MAT["red"][3]), 255)

def tail_rim(cv, torso, tail, leg):
    # the rump's own outline is drawn after the tail: where it runs under the cream it takes the cream's dark tone too
    cream = (cv.px[..., :3] == np.array(rgb(MAT["cream"][1]))).all(axis=-1) & grow(tail)
    under_rim = (cv.px[..., :3] == np.array(rgb(MAT["red"][3]))).all(axis=-1) & (cv.px[..., 3] > 0) & grow(~(cv.px[..., 3] > 0))
    cv.px[under_rim & (np.roll(cream, 1, 0) | np.roll(cream, -1, 1))] = (*rgb(MAT["cream"][3]), 255)
    edge = (cv.px[..., :3] == np.array(rgb(MAT["cream"][3]))).all(axis=-1) & grow(grow(tail))
    cv.px[under_rim & np.roll(edge, 1, 0)] = 0          # a red line left hanging under the cream's outline
    solid = cv.px[..., 3] > 0
    held = np.roll(solid, 1, 0) | np.roll(solid, -1, 0) | np.roll(solid, 1, 1) | np.roll(solid, -1, 1)
    cv.px[solid & ~held & grow(grow(grow(tail)))] = 0      # outline dots cut loose by the lines above
    # single pixels sticking out of the outline: nothing beside them but one other outline pixel
    line_ = np.zeros_like(tail)
    for tone in (MAT["red"][3], MAT["cream"][3]):
        line_ |= (cv.px[..., :3] == np.array(rgb(tone))).all(axis=-1) & (cv.px[..., 3] > 0)
    solid = cv.px[..., 3] > 0
    sides = [np.roll(solid, d, a) for d in (1, -1) for a in (0, 1)]
    onto_line = [np.roll(line_, d, a) for d in (1, -1) for a in (0, 1)]
    spur = line_ & (sum(s.astype(int) for s in sides) == 1) & np.logical_or.reduce(onto_line) & grow(grow(tail))
    cv.px[spur] = 0


# ---------------------------------------------------------------- the whole figure
def draw_side(walk=None, blink=False, pose=None):
    """walk: dict(f=phase 0..1) or None for a standing pose. pose: optional overrides for a standing pose (near_arm_a, near_bend,
    far_arm_a, far_bend, lean, head_tilt). Returns a Canvas."""
    cv = Canvas()
    TAU = 2 * math.pi
    if walk is None:
        bob, head_bob, head_tilt, lean, sway, lag = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
        near_ph, far_ph = 0.0, 0.5
        near_arm_a, far_arm_a, near_bend, far_bend = 8.0, 8.0, 20.0, 20.0
    else:
        ph = walk["f"]
        near_ph, far_ph = ph, (ph + 0.5) % 1.0
        down = 0.5 * (1 + math.cos(2 * TAU * ph))                 # 1 when a foot lands (double support), 0 when the legs pass
        bob = (down - 1.0) * WALK["bob"]                           # the hips rise a little as the legs pass
        head_bob = (0.5 * (1 + math.cos(2 * TAU * ph - 0.8)) - 1.0) * 1.2    # the head follows a little later and softer
        head_tilt = -0.05 + 0.07 * math.sin(TAU * ph - 1.0)        # the head nods: a little forward, easing back and forth
        lean = WALK["lean0"] + WALK["lean_amp"] * down             # a relaxed forward lean, a touch more as a foot lands
        sway = 2.6 * math.sin(2 * TAU * ph - 1.2)                  # the tail sways easily, lagging the hips
        lag = math.sin(TAU * ph - 0.8)                             # cloth and tail swing forward and back, lagging the legs
        # loose arms: a small swing against the legs, a bent elbow that opens and closes with the swing, and a late phase
        ap = ph - WALK["arm_lag"]
        near_arm_a = WALK["arm_mean"] - WALK["arm_swing"] * math.cos(TAU * ap)
        far_arm_a = WALK["arm_mean"] - WALK["arm_swing"] * WALK["far_arm_scale"] * math.cos(TAU * ap + math.pi)
        # as on the reference model: the arm swings back BEHIND the body with a straighter elbow, then comes forward with the
        # elbow bent so the hand sits in front of the hip
        near_bend = WALK["bend_base"] + WALK["bend_amp"] * 0.5 * (1 + math.cos(TAU * (ap - 0.5)))
        far_bend = WALK["bend_base"] + WALK["bend_amp"] * 0.5 * (1 + math.cos(TAU * ap))
    if pose:
        near_arm_a = pose.get("near_arm_a", near_arm_a); near_bend = pose.get("near_bend", near_bend)
        far_arm_a = pose.get("far_arm_a", far_arm_a); far_bend = pose.get("far_bend", far_bend)
        lean = pose.get("lean", lean); head_tilt = pose.get("head_tilt", head_tilt)
        bob = pose.get("bob", bob)       # hips lower (the legs bend); the torso and head do not follow: see lily_swing.body_frame
    hip_y = 97.0 + bob
    hip = (CX + 0.5, hip_y)

    STANCE, STRIDE, LIFT = WALK["stance"], WALK["stride"], WALK["lift"]

    def ease(u):
        return u * u * (3 - 2 * u)

    def foot_target(ph, standing):
        """(toe x, toe y, foot angle). Stance 55% of the cycle: the foot lands flat in front, rolls back under the body and
        the heel lifts before toe-off. Swing 45%: lift, carry forward with easing, land."""
        if standing:
            # pose "feet" = ((near toe dx, near foot angle), (far toe dx, far foot angle)): a wider or staggered stance
            dx, ang = (pose or {}).get("feet", ((0.0, 52.0), (0.0, 52.0)))[0 if ph == 0.0 else 1]
            return (CX - 3.0 if ph == 0.0 else CX + 5.0) + dx, GROUND - 1.0, ang
        if ph < STANCE:
            u = ph / STANCE
            heel = max(0.0, (u - 0.6) / 0.4) ** 2                       # the heel (hock) lifts over the last 40% of the stance
            return (CX - STRIDE / 2 + STRIDE * u + 1.0), GROUND - 1.0 - 1.5 * heel, 46.0 + 32.0 * heel
        u = (ph - STANCE) / (1 - STANCE)
        lift = LIFT * math.sin(math.pi * u) ** 0.85
        angle = 78.0 - 32.0 * ease(u) + 12.0 * math.sin(math.pi * u)
        return (CX + STRIDE / 2 - STRIDE * ease(u) + 1.0), GROUND - 1.0 - lift, angle

    stand = walk is None
    tn, tf = foot_target(near_ph, stand), foot_target(far_ph, stand)
    j_near = leg_joints(hip, (tn[0], tn[1]), tn[2])
    j_far = leg_joints((hip[0] + 0.5, hip[1]), (tf[0], tf[1]), tf[2])
    if pose and "legs" in pose:      # both legs given joint by joint (lily_silly.py)
        j_near, j_far = pose["legs"]

    shoulder = (CX - 0.5 - 0.6 * lean, TORSO_TOP + 4.0 + bob)
    far_arm = arm_joints((shoulder[0] + 0.5, shoulder[1] + 0.5), far_arm_a, far_bend)
    near_arm = arm_joints(shoulder, near_arm_a, near_bend)

    # --- far limbs first (behind everything), a step darker
    fl = leg_mask(j_far)
    cv.paint(fl, "red_far", shade=False)
    leg_details(cv, j_far, True)
    noarms = bool(pose and pose.get("no_arms"))      # the arms are separate parts (the bow rig turns them in the game)
    fa, fa_claws = (np.zeros((H, W), dtype=bool), []) if noarms else arm_mask(far_arm)
    cv.paint(fa, "red_far", shade=False)
    for x, y in fa_claws:
        cv.px[y, x] = (*rgb(MAT["claw"][1]), 255)

    # --- tail
    tpath = tail_path(sway, lag, bob)
    if pose and "tail" in pose:      # the tail on its own: (sway, lag, root drop, whole-tail shift), see lily_swing.body_frame
        t_sway, t_lag, t_bob, t_dy = pose["tail"]
        tpath = [(x, y + t_dy) for x, y in tail_path(t_sway, t_lag, t_bob)]
    tail = lb.smooth_tube(tpath, 6.2, 0.7)
    cv.paint(tail, "red")
    tail_underside(cv, tail, tpath)

    # --- torso with the near thigh/leg as one silhouette
    yy_, xx_ = np.mgrid[0:H, 0:W]
    torso = (torso_mask(lean) & ~((xx_ > CX) & (yy_ >= RUMP_TOP))) | rump_mask()
    nl = leg_mask(j_near)
    hg = head_geometry(head_bob if walk else 0.0, head_tilt if walk else 0.0)
    cv.paint(torso | nl | hg["head"] | hg["neck"], "red", rim=2)   # head, neck, torso and near leg: one silhouette
    draw_head_details(cv, hg, blink)
    leg_details(cv, j_near, False)
    blend_tail_root(cv, torso, tail, nl)
    band = np.zeros((H, W), dtype=bool)
    ys0 = np.arange(60, 99)
    # cream front band: a strip along the front edge of the torso
    belly = torso_mask(lean)          # not the rump: its hidden front edge would get a cream stripe across the hip
    front = belly & ~lb.shift(belly, 5, 0)
    front &= (np.mgrid[0:H, 0:W][0] > TORSO_TOP) & ~grow(~torso)
    for y in np.nonzero(front.any(axis=1))[0]:
        xs_ = np.nonzero(front[y])[0]
        # the stripe narrows over the lower belly and is gone before the crotch, so none shows below the loincloth
        width = len(xs_) if y <= BELLY_TAPER[0] else int(round(len(xs_) * (BELLY_TAPER[1] - y) / (BELLY_TAPER[1] - BELLY_TAPER[0])))
        cv.px[y, xs_[:max(width, 0)]] = (*rgb(MAT["cream"][1]), 255)
    body_snap = cv.px.copy()      # torso and near leg as painted: the near leg goes back in front of the loincloth afterwards

    # --- outfit: teal bandeau over the bust, leather harness strap + gem, V belt, loincloth flap, pouch
    yy, xx = np.mgrid[0:H, 0:W]
    chest_tpl = hg.get("tpl")
    b0 = (chest_tpl[2] + 30 + TPL_EXTRA + BUST_DY) if chest_tpl is not None else 66         # the bust rows follow the template when it is used
    bandeau = (torso | grow(torso)) & (yy >= b0) & (yy <= b0 + 10)
    strap_rows = {}             # row -> (first strap column, strap outline column), for the arm overlap fix below
    if chest_tpl is not None:
        # the user's sprite shows the wanted chest: a plain teal bust (no gem), a narrower back panel, no strap line.
        # Their teal pixels (rows 24 to 46) are copied over; where their arm hides the band, my teal fills the gap.
        rgba, ox, oy, _ = chest_tpl
        teal =(rgba[..., 3] > 0) & (rgba[..., 2].astype(int) > rgba[..., 0].astype(int) + 10)
        teal[:, 28:] = False       # the template's back panel is not copied: it is redrawn below to follow the leaning torso
        span = np.zeros((H, W), dtype=bool)
        for y in range(24, 47 + TPL_EXTRA):
            xs_ = np.nonzero(teal[y])[0]
            if len(xs_) and 0 <= y + oy + BUST_DY < H:
                span[y + oy + BUST_DY, xs_.min() + ox: xs_.max() + ox + 1] = True
        if lily_wear.TOP:
            cv.paint(bandeau & span, "teal")
        # back strap panel of the bandeau: a slim teal strip along the back edge of the torso, a few rows shorter than the bust
        for y in range(b0 + 1, b0 + 10) if lily_wear.TOP else ():
            xs_t = np.nonzero(torso[y])[0]
            if not len(xs_t):
                continue
            xr = xs_t.max()
            inset = 1 if y in (b0 + 1, b0 + 9) else 0               # the ends of the strip taper
            for x in range(xr - 2, xr + 1 - inset):
                cv.px[y, x] = (*rgb(MAT["teal"][2] if x == xr - inset else MAT["teal"][1]), 255)
            cv.px[y, xr + 1 - inset] = (*rgb(MAT["teal"][3]), 255)
            strap_rows[y] = (xr - 2, xr + 1 - inset)
        for y in range(24, 47 + TPL_EXTRA) if lily_wear.TOP else ():
            for x in np.nonzero(teal[y])[0]:
                if 0 <= y + oy + BUST_DY < H and 0 <= x + ox < W:
                    cv.px[y + oy + BUST_DY, x + ox] = rgba[y, x]
    else:
        cv.paint(bandeau, "teal")
        cv.px[line([(CX - 6, 64), (CX + 6, 77)])] = (*rgb(MAT["leather"][3]), 255)
        cv.paint(ell(CX - 11.5, 69.0, CX - 8.0, 73.0), "gem")
    belt = line([(CX - 9, 89.0), (CX - 1, 88.5), (CX + 14, 87.0)], 4) & (torso | grow(torso))
    yy_, xx_ = np.mgrid[0:H, 0:W]
    belt &= torso | (xx_ <= CX)         # at the back it ends flush with her: a pixel past the rump it stood out as a knob
    buckle = ell(CX - 9, 86.5, CX - 5, 91.5)
    flap_dx = -3.0 * lag if walk else (pose or {}).get("flap_dx", 0.0)                   # the loincloth swings forward and back, lagging the legs
    flap = poly((CX - 9, 90), (CX - 3, 89), (CX - 3 + flap_dx, 110), (CX - 8 + flap_dx, 108))
    if LOIN == "cloth":                 # it hangs from another belt: up over her belly to that
        flap |= poly((CX - 8, 84), (CX - 3, 84), (CX - 3, 91), (CX - 9, 91)) & (torso | grow(torso))
    if LOIN and lily_wear.BOTTOM:
        cv.paint(flap, "teal")
        cv.px[line([(CX - 8 + flap_dx, 108), (CX - 3 + flap_dx, 110)])] = (*rgb(MAT["mustard"][1]), 255)
        # the loincloth hangs BETWEEN the legs: the near leg (closer to us) is in front of it, the far leg behind it. Its edge
        # is the round of her thigh, all the way up to the belt, with the cloth in shadow beside it
        thigh = grow(nl) & (yy_ >= 91)
        belly = (body_snap[..., :3] == np.array(rgb(MAT["cream"][1]))).all(axis=-1)      # (no dot of it between the two)
        back = thigh & grow(flap) & (body_snap[..., 3] > 0) & ~belly
        cv.px[back] = body_snap[back]
        behind = grow(flap) & (yy_ >= 95) & (np.cumsum(nl, axis=1) > 0)      # nor does any of it peep out behind her knee
        cv.px[behind] = body_snap[behind]
        shown = grow(flap) & ~thigh & (cv.px[..., 2].astype(int) > cv.px[..., 0].astype(int) + 10) & (yy_ >= 91)
        cv.px[shown & grow(thigh) & np.roll(shown, 1, 1) & np.roll(shown, 2, 1)] = (*rgb(MAT["teal"][2]), 255)
        if LOIN != "cloth":
            cv.paint(belt, "leather")
            cv.paint(buckle, "mustard")                              # last: it sits on top of the cloth, as from the front
    # pouch on the near hip
    # (it is on her right hip: only drawn in the version that faces right; POUCH is switched by lily_anim)
    px_ = CX + 2.0 + (0.8 * math.sin(TAU * walk["f"]) if walk else 0.0)
    py_ = 87.5 + bob + (1.2 * math.cos(2 * TAU * walk["f"] - 1.0) if walk else 0.0)    # the pouch bounces a little behind the hips
    pouch_m = np.zeros((H, W), dtype=bool)
    pouch_at = np.zeros((H, W), dtype=bool)          # where the pouch hangs, drawn here or not: a cape layer leaves it open
    if POUCH:
        pouch_at = grow(poly((px_ - 4.5, py_ - 1), (px_ + 4.0, py_ - 2), (px_ + 4.5, py_ + 8), (px_ - 4.0, py_ + 9)))
    if POUCH and lily_wear.POUCH:
        pouch_m = pouch_at
        cv.paint(poly((px_ - 4.5, py_ - 1), (px_ + 4.0, py_ - 2), (px_ + 4.5, py_ + 8), (px_ - 4.0, py_ + 9)), "leather")
        cv.px[line([(px_ - 4.2, py_ + 3), (px_ + 4.2, py_ + 2.5)])] = (*rgb(MAT["leather"][3]), 255)
        cv.paint(ell(px_ - 1.5, py_ - 1.5, px_ + 1.5, py_ + 1.5), "gem")

    # --- near arm (in front of the torso)
    na, na_claws = (np.zeros((H, W), dtype=bool), []) if noarms else arm_mask(near_arm)
    cv.paint(na, "red")
    # Where the arm hides all but a sliver of the back strap, the arm's outline and the strap's outline would sit side by
    # side as a long dark strip. There the arm simply reaches the back edge: one outline, no teal sliver.
    for y, (x0, xo) in strap_rows.items():
        seen = [x for x in range(x0, xo) if not na[y, x]]
        hit = [x for x in range(x0 - 2, xo + 1) if na[y, x]]
        if hit and len(seen) <= 1:
            for x in range(max(hit), xo):
                cv.px[y, x] = (*rgb(MAT["red"][2]), 255)
            cv.px[y, xo] = (*rgb(MAT["red"][3]), 255)
    # a stand-in on the shoulder, taken off again below: fix_chest_slope finds the chest skin by it
    guide = ell(near_arm[0][0] - 3.5, near_arm[0][1] - 3.2, near_arm[0][0] + 3.0, near_arm[0][1] + 3.2)
    under_guide = cv.px[guide].copy()
    cv.px[guide] = (*rgb(MAT["patch"][1]), 255)
    for x, y in na_claws:
        cv.px[y, x] = (*rgb(MAT["claw"][1]), 255)

    # markings like the front view: a cream belly strip down the front of the torso (the scale flakes come at the end)
    JOINTS.update(near=near_arm, far=far_arm)
    LAST["legs"] = (j_near, j_far)     # hip, knee, hock, toe: legwear is measured along these (lily_outfits.side_legs)
    LAST.update(torso=torso, near_leg=nl, far_leg=fl, near_arm=na, far_arm=fa, tail=tail, flap=flap, belt=belt, buckle=buckle,
                pouch=pouch_m, pouch_at=pouch_at, bust=bandeau)    # body masks, for shading experiments
    despeckle(cv, TORSO_TOP, TORSO_TOP + 24)
    fix_chest_slope(cv, na)
    still = (cv.px[guide] == np.array((*rgb(MAT["patch"][1]), 255), np.uint8)).all(axis=-1)
    cv.px[guide] = np.where(still[:, None], under_guide, cv.px[guide])
    old = (cv.px == np.array((*rgb(MAT["patch"][1]), 255), np.uint8)).all(axis=-1)     # the template's own old patch
    cv.px[old] = (*rgb(MAT["red"][1]), 255)
    close_outlines(cv, TORSO_TOP - 12, 100)
    tail_rim(cv, torso, tail, nl)
    # scale flakes, riding on the shoulder and hip joints
    lily_scales.paint(cv, lily_scales.SIDE_SHOULDER, shoulder)
    lily_scales.paint(cv, lily_scales.SIDE_HIP, hip, mask=(torso | nl | tail) & ~na)
    if SHADE_BODY:
        shade_body(cv)
    if lb.APPROVED:                  # her neck as drawn, from the head's origin; the lighting leaves it alone
        neck = lily_neck.paint(cv.px, "SIDE", ox, oy)
        LAST["approved_head"] = LAST["approved_head"] | neck
    return cv


VARIANTS = {
    # head position, head scale, neck radii, front profile (chest/bust), back profile
    "H1": dict(HC=(CX - 5.5, 50.5), HS=0.85, NECK_R=(5.2, 6.8),
               FRONT=[(62, 5.0), (64, 7.5), (67, 11.5), (70, 13.5), (73, 13.0), (76, 9.0), (80, 5.5), (85, 6.0), (91, 7.5), (98, 7.0)],
               BACK=[(62, 4.5), (64, 6.0), (68, 6.8), (72, 7.0), (76, 6.5), (80, 6.0), (85, 9.5), (91, 13.0), (98, 11.0)]),
    "H2": dict(HC=(CX - 5.0, 51.0), HS=0.78, NECK_R=(4.8, 6.4),
               FRONT=[(62, 5.0), (64, 7.5), (67, 11.5), (70, 13.5), (73, 13.0), (76, 9.0), (80, 5.5), (85, 6.0), (91, 7.5), (98, 7.0)],
               BACK=[(62, 4.5), (64, 6.0), (68, 6.8), (72, 7.0), (76, 6.5), (80, 6.0), (85, 9.5), (91, 13.0), (98, 11.0)]),
    "H3": dict(HC=(CX - 5.5, 51.0), HS=0.85, NECK_R=(5.6, 7.2),
               FRONT=[(62, 5.5), (64, 8.0), (67, 12.0), (70, 14.5), (73, 14.0), (76, 10.0), (80, 6.5), (85, 7.0), (91, 8.5), (98, 8.0)],
               BACK=[(62, 5.0), (64, 6.5), (68, 7.5), (72, 8.0), (76, 7.5), (80, 7.0), (85, 10.5), (91, 14.0), (98, 12.0)]),
}
_H2 = dict(VARIANTS["H2"])
# horn ideas, all on the chosen H2 head
VARIANTS["HA"] = dict(_H2, HORN=dict(path=((3.0, -8.0), (9.0, -20.0), (22.0, -16.0)), base=6.4, power=1.5))        # a curved cone, arching up then back
VARIANTS["HB"] = dict(_H2, HORN=dict(path=((3.0, -8.0), (8.0, -17.0), (15.0, -25.5)), base=5.8, power=1.4))        # upright, a short sharp cone leaning back a little
VARIANTS["HC"] = dict(_H2, HORN=dict(path=((3.0, -8.0), (10.0, -21.0), (19.0, -15.0), (27.0, -20.0)), base=5.6, power=1.5))   # swept back with a flick up at the tip
VARIANTS["HD"] = dict(_H2, HORN=dict(path=((2.0, -9.0), (12.0, -13.0), (24.0, -11.0)), base=6.0, power=1.7))       # low, hugging the skull line and pointing back
# HC refined: the S-curved horn kept closer to the head and blended into the nape (fill = a patch joining the horn's
# underside to the back of the skull, so there is no notch)
VARIANTS["C1"] = dict(_H2, HORN=dict(path=((3.0, -8.0), (10.0, -21.0), (17.0, -15.5), (22.5, -21.0)), base=6.6, power=1.5, fill=True))
VARIANTS["C2"] = dict(_H2, HORN=dict(path=((3.0, -8.0), (9.0, -21.5), (15.0, -16.0), (19.0, -22.5)), base=7.0, power=1.5, fill=True))
VARIANTS["C3"] = dict(_H2, HORN=dict(path=((3.0, -8.0), (9.5, -22.0), (16.0, -17.5), (20.0, -25.0)), base=6.6, power=1.4, fill=True))
# the horn sunk INTO the skull: the base starts further forward and inside the crown, the tip stays close to the back of
# the head (the skull's back edge is at about +12), so the silhouette is the skull rising to a point, not a horn on top
VARIANTS["E1"] = dict(_H2, HORN=dict(path=((-1.0, -7.0), (8.0, -17.0), (16.5, -17.0)), base=7.0, power=1.6, fill=True))
VARIANTS["E2"] = dict(_H2, HORN=dict(path=((-1.0, -7.0), (7.0, -16.5), (13.5, -16.0)), base=7.0, power=1.5, fill=True))
VARIANTS["E3"] = dict(_H2, HORN=dict(path=((-1.0, -7.0), (6.5, -18.0), (14.5, -21.0)), base=7.0, power=1.5, fill=True))
# a domed crown instead of a flat top: the outline is one convex curve from the nose bridge over the forehead up to the
# horn tip, then a concave curve down the back of the head into the nape
VARIANTS["D1"] = dict(_H2, HORN=dict(crown=dict(top=((-13.0, -1.0), (-9.0, -17.0), (5.0, -23.5), (16.0, -21.0)),
                                                back_ctrl=(11.0, -12.0), back_end=(12.5, -2.0))))
VARIANTS["D2"] = dict(_H2, HORN=dict(crown=dict(top=((-13.0, -1.0), (-9.5, -15.5), (3.0, -21.5), (14.5, -18.5)),
                                                back_ctrl=(10.5, -11.0), back_end=(12.0, -2.0))))
VARIANTS["D3"] = dict(_H2, HORN=dict(crown=dict(top=((-13.0, -1.0), (-8.5, -18.5), (8.0, -25.0), (21.0, -20.5)),
                                                back_ctrl=(12.0, -13.0), back_end=(12.5, -2.0))))
_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Base", "Lily_Side_Template.png")
VARIANTS["U1"] = dict(_H2, HORN=dict(template=_TEMPLATE, path=((3.0, -8.0), (11.0, -15.5), (23.0, -19.5)), base=0.1, power=1.5))
# U2: U1 with the proportions aligned to the front view (see PROPORTIONS): the head and neck sit 5 px higher (chin on row 55,
# eyes on row 43 like the front, the front's head scaled to match), the torso is 5 px longer, the shoulders on row 61
VARIANTS["U2"] = dict(VARIANTS["U1"], HC=(CX - 5.0, 46.0), TORSO_TOP=57, HORN=dict(VARIANTS["U1"]["HORN"], path=((3.0, -8.0), (4.0, -8.0), (5.0, -8.0))))
# horn ideas on the user's head (template coords); reference: thick cones rising from the back of the skull, curving back
def _own(**kw):
    return dict(VARIANTS["U2"], HORN=dict(VARIANTS["U2"]["HORN"], path=((3.0, -8.0), (4.0, -8.0), (5.0, -8.0)), own=kw))


VARIANTS["P1"] = _own(near=dict(path=((22, 7), (24, -3), (32, -6)), base=3.8, power=1.3, tip=0.3),
                      far=dict(path=((27, 8), (29, -1), (37, -2)), base=3.0, power=1.3, tip=0.3))
VARIANTS["P2"] = _own(near=dict(path=((22, 7), (22, -6), (28, -11)), base=3.8, power=1.2, tip=0.3),
                      far=dict(path=((27, 8), (28, -3), (34, -7)), base=3.0, power=1.2, tip=0.3))
VARIANTS["P3"] = _own(near=dict(path=((22, 7), (24, 0), (26, -7), (34, -8)), base=4.0, power=1.3, tip=0.25),
                      far=dict(path=((27, 8), (29, 1), (31, -4), (38, -4)), base=3.2, power=1.3, tip=0.25))
VARIANTS["P4"] = _own(near=dict(path=((22, 7), (23, 1), (28, -2)), base=4.6, power=1.1, tip=0.35),
                      far=dict(path=((27, 8), (29, 3), (34, 1)), base=3.6, power=1.1, tip=0.35))
VARIANTS["U3"] = dict(VARIANTS["U2"], HC=(CX - 5.0, 47.0), TPL_EXTRA=3)    # U2 with the proportion audit applied: head 1 row lower, neck 3 rows longer
VARIANTS["U4"] = dict(VARIANTS["U2"], HC=(CX - 5.0, 49.0), TORSO_TOP=60)    # U2 with the whole head-and-chest block 3 rows lower (proportion audit)
VARIANTS["U5"] = dict(VARIANTS["U2"], TORSO_TOP=61, TPL_EXTRA=4)    # head where it was; neck 4 rows longer so the chest, shoulders and arms sit where the front's do
VARIANTS["U6"] = dict(VARIANTS["U2"], HC=(CX - 5.0, 50.0), TORSO_TOP=61)    # the user's re-drawn template has the longer, sloping neck built in (no TPL_EXTRA)
_DEFAULT = dict(HC=HC, HS=HS, NECK_R=NECK_R, FRONT=FRONT, BACK=BACK, HORN=HORN, TORSO_TOP=TORSO_TOP, TPL_EXTRA=TPL_EXTRA)


def use_variant(name):
    v = VARIANTS[name]
    for k in ("HC", "HS", "NECK_R", "FRONT", "BACK", "HORN", "TORSO_TOP", "TPL_EXTRA"):
        globals()[k] = v.get(k) if v.get(k) is not None else _DEFAULT[k]


def preview_variants(out, names, box=(2, 20, 70, 128), scale=6):
    """Static standing poses side by side: no Godot, no import, a second to run."""
    os.makedirs(out, exist_ok=True)
    ims = []
    for n in names:
        use_variant(n)
        im = draw_side(None).image()
        im.save(os.path.join(out, f"side_{n}.png"))
        ims.append(im.crop(box))
    w, h = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
    sheet = Image.new("RGBA", (w * len(ims) + 20 * (len(ims) - 1), h), (70, 72, 82, 255))
    for i, im in enumerate(ims):
        sheet.alpha_composite(im.resize((w, h), Image.NEAREST), (i * (w + 20), 0))
    sheet.save(os.path.join(out, "variants.png"))
    print("variants", names, sheet.size)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "variants":
        preview_variants(out, sys.argv[3:] or list(VARIANTS))
        sys.exit(0)
    if len(sys.argv) > 2 and sys.argv[2] == "heads":      # just the head, bigger, for comparing faces and horns
        preview_variants(out, sys.argv[3:], box=(8, 14, 60, 66), scale=8)
        sys.exit(0)
    use_variant("U6")       # the chosen side base: H2 proportions with the user's head top and horns
    stand = draw_side(None)
    stand.image().save(os.path.join(out, "side_stand.png"))
    frames = []
    for f in range(WALK_FRAMES):
        im = draw_side({"f": f / WALK_FRAMES}).image()
        im.save(os.path.join(out, f"walk_side_{f:02d}.png"))
        frames.append(im)
    # a strip of the whole cycle, cropped to the figure
    S, box = 4, (10, 30, 72, 128)
    bw, bh = (box[2] - box[0]) * S, (box[3] - box[1]) * S
    strip = Image.new("RGBA", ((bw + 12) * WALK_FRAMES, bh), (70, 72, 82, 255))
    for i, im in enumerate(frames):
        strip.alpha_composite(im.crop(box).resize((bw, bh), Image.NEAREST), (i * (bw + 12), 0))
    strip.save(os.path.join(out, "walk_strip.png"))
    print("done", WALK_FRAMES, "frames; strip", strip.size)


