"""Three-quarter view of Lily (halfway between the front view and the side view; she faces the viewer's left-front).
A dedicated drawing, not a warp: every part is drawn with the same kit, palette and landmark rows as lily_base2.py
(front) and lily_side.py (side). Consistency comes from one small 3D rule:

    screen x = AXIS + lateral * cos(turn) - forward * sin(turn)          (rows are shared by all views)

`lateral` is taken from the front view (her left = +, the viewer's right), `forward` from the side view. The torso's
silhouette at every row is the projection of a cross-section whose half-width is the front view's and whose depth is
the side view's FRONT/BACK tables, so it cannot drift from the two approved views.

Usage: python -I lily_tq.py <out_dir>    -> tq_<head>.png for each head variant, tq_sheet.png (front | variants | side)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

LAST = {}      # part masks of the last draw_body() (for the lighting pass)
INFO = {}      # other facts about the last draw_body(): wrists, near shoulder, which lateral side is her left
# What she wears, as lily_outfits sets it (her own clothes by default). loin: "panel" (belt + loincloth), "skirt", "sarong".
OWN_WEAR = dict(top="teal", trim=None, dots=None, stripes=None, lace=True, clasp="gem", straps="mustard", strap_tone=3,
                loin="panel", belt="leather", belt_stripes=None, panel="teal", panel_dots=None, hem="mustard", buckle="mustard")
WEAR = dict(OWN_WEAR)
HEART = [".X.X.", "XXXXX", "XXXXX", ".XXX.", "..X.."]


def stamp_heart(cv, x0, y0, mat="xmas"):
    for j, row in enumerate(HEART):
        for i, ch in enumerate(row):
            if ch == "X" and cv.px[y0 + j, x0 + i, 3]:        # (only on what is already drawn: never past her outline)
                cv.px[y0 + j, x0 + i] = (*rgb(MAT[mat][0 if (i, j) in ((1, 0), (0, 1)) else 1]), 255)

import lily_base2 as lb
import lily_wear
import lily_pixels as lp
import lily_side as ls
import lily_neck
import lily_scales
from lily_pixels import MAT, Canvas, ell, grow, line, poly, rgb, shift, stamp

W, H = lb.W, lb.H
lp.W, lp.H = W, H
AXIS = 39.0            # the body's vertical axis on the canvas
TURN = 35.0            # degrees from the front view toward the side view (a true 45 hides the far leg and arm)
GROUND = 126

# front view: torso half-width per canvas row (lily_base2.draw_body's profile, moved down by BODY_SHIFT)
FRONT_W = [(59, 5.5), (61, 11.0), (68, 11.8), (72, 11.0), (79, 6.6), (86, 12.0), (91, 15.5), (98, 14.5)]
BAND_W = [(60, 3.5), (64, 6.0), (72, 7.0), (79, 4.8), (86, 5.8), (94, 3.2), (98, 2.6)]     # cream belly band (front view)


def cs():
    t = math.radians(TURN)
    return math.cos(t), math.sin(t)


def halfwidth(y):
    return float(np.interp(y, [k[0] for k in FRONT_W], [k[1] for k in FRONT_W]))


def depth(y):
    """(forward, backward) depth of the torso at a canvas row, from the side view's tables (stretched as lily_side does)."""
    y0 = 62 + (y - ls.TORSO_TOP) * 36.0 / (98 - ls.TORSO_TOP)
    f = float(np.interp(y0, [k[0] for k in ls.FRONT], [k[1] for k in ls.FRONT]))
    b = float(np.interp(y0, [k[0] for k in ls.BACK], [k[1] for k in ls.BACK]))
    return f, b


def px(lat, fwd):
    c, s = cs()
    return AXIS + lat * c - fwd * s


def on_front(lat, y, lift=0.0):
    """Screen x of a point on the FRONT surface of the torso at lateral position `lat` (plus `lift` px off the skin)."""
    w, (f, _) = halfwidth(y), depth(y)
    t = max(-1.0, min(1.0, lat / w))
    return px(lat, (f + lift) * math.sqrt(1 - t * t))


def on_back(lat, y):
    w, (_, b) = halfwidth(y), depth(y)
    t = max(-1.0, min(1.0, lat / w))
    return px(lat, -b * math.sqrt(1 - t * t))


def torso_mask():
    c, s = cs()
    left, right = [], []
    for y in range(ls.TORSO_TOP, 99):
        w, (f, b) = halfwidth(y), depth(y)
        left.append((AXIS - math.hypot(w * c, f * s), y))
        right.append((AXIS + math.hypot(w * c, b * s), y))
    return poly(*(left + right[::-1]))


def leg(lat, toe_fwd=2.0, far=False):
    """One digitigrade leg: the side view's joints (hip, knee forward, hock back, toe), placed at the front view's
    lateral position, with radii between the two views'."""
    hip, knee, hock, toe = ls.leg_joints((0.5, 97.0), (-toe_fwd, GROUND - 1.0), 52.0)
    P = lambda j: (px(lat, -j[0]), j[1])
    hip, knee, hock, toe = P(hip), P(knee), P(hock), P(toe)
    if far:     # the far leg is seen mostly edge-on and below the torso: a fuller thigh that tapers evenly into the shin
        m = ls.seg(hip, knee, 6.4, 5.0, 14) | ls.seg(knee, hock, 5.0, 3.0, 14) | ls.seg(hock, toe, 3.0, 3.2)
        m |= ell(hip[0] - 8.6, hip[1] - 4.5, hip[0] + 6.0, hip[1] + 8.5)        # a rounded hip: no ledge where the thigh leaves the torso
    else:
        m = ls.seg(hip, knee, 6.6, 4.5) | ls.seg(knee, hock, 4.5, 2.7) | ls.seg(hock, toe, 2.8, 3.1)
    foot = ell(toe[0] - 7.5, toe[1] - 4.8, toe[0] + 2.5, toe[1] + 0.4)          # toes point to the left-front
    return m | foot, (hip, knee, hock, toe)


def nails(cv, toe):
    """Three blunt dark nails along the front edge of the foot (the front view shows three, the side view one)."""
    for dx, dy in ((-7.0, -1.6), (-4.6, -0.4), (-2.0, 0.0)):
        x, y = toe[0] + dx, toe[1] + dy
        cv.px[ell(x - 1.4, y - 2.0, x + 1.2, y + 1.4)] = (*rgb(MAT["claw"][1]), 255)
        cv.px[int(round(y - 1.2)), int(round(x - 0.6))] = (*rgb(MAT["claw"][0]), 255)


def arm(lat, bow, wrist_fwd):
    """A hanging arm: shoulder and wrist from the front view's lateral positions, the slight forward bend of the side view."""
    sh = (px(lat, 0.5), 65.0)
    el = (px(lat + bow, 0.0), 75.5)
    wr = (px(lat + bow * 0.75, wrist_fwd), 85.0)
    b = math.atan2(-(wr[0] - el[0]), wr[1] - el[1])
    return ls.arm_mask((sh, el, wr, b)), (sh, el, wr)


def draw_body(pouch=False, tail_scale=1.0):
    cv = Canvas()
    c, s = cs()
    red = lambda i: (*rgb(MAT["red"][i]), 255)

    # --- tail: goes back (to the right) and down, flicking up at the tip like the front view's
    # tail_scale: 1 = the tail trails out behind; less = still tucked behind the legs (a right turn)
    # from the front view's tail to the side view's as she turns (both as offsets from the body's middle line)
    k = min(1.0, max(0.0, (TURN - 4.0) / 70.0))
    front = ((0.0, 97.0), (20.0, 96.0), (14.0, 121.0), (30.0, 112.0))
    side = ((3.0, 92.0), (14.0, 92.0), (17.0, 114.0), (29.0, 114.0))
    pts = [(AXIS + (f[0] + (s_[0] - f[0]) * k) * tail_scale, f[1] + (s_[1] - f[1]) * k) for f, s_ in zip(front, side)]
    tpath = lb.cubic(*pts, n=80)
    tail = lb.smooth_tube(tpath, 5.8 + 0.4 * k, 0.7)
    cv.paint(tail, "red")
    ls.tail_underside(cv, tail, tpath)

    # --- far limbs (her right side), a step darker as in the side view
    far_leg, far_j = leg(-6.6, 4.0, far=True)
    cv.paint(far_leg, "red_far", rim=2)
    nails(cv, far_j[3])
    (far_arm, far_claws), (_, _, _far_wr) = arm(-10.5, -3.0, 3.5)
    cv.paint(far_arm, "red_far", shade=False)
    for x, y in far_claws:
        cv.px[y, x] = (*rgb(MAT["claw"][1]), 255)

    # --- torso and near leg: one silhouette
    torso = torso_mask()
    near_leg, near_j = leg(6.6)
    neck = lb.tube(lb.bez((AXIS - 2.5, 52.0), (AXIS - 1.5, 57.0), (AXIS - 0.5, ls.TORSO_TOP + 3.0), 12), 5.6, 6.6)
    cv.paint(torso | near_leg | neck, "red", rim=2)
    ls.blend_tail_root(cv, torso, tail, near_leg, seat=torso)
    nails(cv, near_j[3])

    # --- cream belly band and throat: the front view's band, wrapped round the front of the torso
    yy, xx = np.mgrid[0:H, 0:W]
    band = np.zeros((H, W), dtype=bool)
    def band_edges(y):
        bw = float(np.interp(y, [k[0] for k in BAND_W], [k[1] for k in BAND_W]))
        a, b = on_front(-bw, y), on_front(bw, y)
        return min(a, b), max(a, b)

    FUNNEL0, FUNNEL1 = 56, 67          # the throat's cream widens smoothly into the belly band over these rows
    for y in range(FUNNEL1, 99):
        x0, x1 = band_edges(y)
        band[y, int(round(x0)): int(round(x1)) + 1] = True
    bx0, bx1 = band_edges(FUNNEL1)
    throat = np.zeros((H, W), dtype=bool)
    for y in range(53, FUNNEL1):                                     # chin to the start of the funnel: the throat as before
        throat[y, int(round(AXIS - 9.0)): int(round(AXIS - 4.0)) + 1] = True
    for y in range(FUNNEL0, FUNNEL1):
        t = (y - FUNNEL0) / (FUNNEL1 - FUNNEL0)
        s = t * t * (3 - 2 * t)
        xl = (AXIS - 9.0) + (bx0 - (AXIS - 9.0)) * s
        xr = (AXIS - 4.0) + (bx1 - (AXIS - 4.0)) * s
        throat[y, int(round(xl)): int(round(xr)) + 1] = True
    inside = (torso | neck) & ~grow(~(torso | neck | near_leg))
    cv.px[(band | throat) & inside] = (*rgb(MAT["cream"][1]), 255)
    y_n = 82
    cv.dots([(int(round(on_front(0.0, y_n))), y_n), (int(round(on_front(0.0, y_n))) + 1, y_n)], "cream", 2)      # navel

    # --- what she wears (WEAR; her own by default): a bandeau over the bust (rows of the front view), the far breast, the
    #     near breast and the clasp between them
    Wr = WEAR
    tone = lambda m, i: (*rgb(MAT[m][i]), 255)
    top, bot = 68, 77
    wrap = (torso | grow(torso)) & (yy >= top) & (yy <= bot)
    tm = Wr["top"]
    cv_top = cv
    if not lily_wear.TOP:
        cv = Canvas()                  # (drawn on a canvas that is thrown away)
    cv.paint(wrap & torso, tm)
    cloth = wrap & torso & ~grow(~(wrap & torso))
    if Wr["stripes"]:
        cv.px[cloth & (yy % 3 == 1)] = tone(Wr["stripes"], 1)
    if Wr["dots"]:
        cv.px[cloth & ((xx - int(round(AXIS)) + 2 * yy) % 5 == 0) & (yy % 2 == 0)] = tone(Wr["dots"], 0)
    if Wr["trim"]:
        cv.paint(wrap & torso & (yy <= top + 1), Wr["trim"], outline=False, rim=1)
    for y in ((bot,) if Wr["trim"] else (top, bot)):     # the band's upper and lower edge follow the bust: lower in the middle
        pts = [(on_front(l, y, 0.0), y + (1.2 if abs(l) < 6 else 0.0)) for l in np.linspace(-halfwidth(y), halfwidth(y), 9)]
        cv.px[line(pts) & torso] = tone(tm, 3)
    cleft = [(on_front(0.0, y, 0.0) + 0.5, y) for y in range(top + (3 if Wr["trim"] else 1), bot)]
    cv.px[line(cleft) & torso] = tone(tm, 2)                                                # the shadow between the breasts
    near_b = ell(on_front(1.0, 72) - 0.5, top + 1.5, on_front(9.5, 72) + 1.0, bot - 1.0) & torso
    if not (Wr["stripes"] or Wr["dots"]):
        cv.px[near_b & ~shift(near_b, 2, 2) & (yy > top + (1 if Wr["trim"] else 0))] = tone(tm, 0)   # light on the near breast
    gx = on_front(0.0, 72.5)
    if Wr["lace"]:
        lace = (*rgb(MAT["leather"][3]), 255)                                               # the front view's lacing X, crossing at the gem
        for sgn in (-1.0, 1.0):
            cv.px[line([(on_front(sgn * 9.0, top + 0.5), top + 0.5), (gx, 72.5), (on_front(-sgn * 9.0, bot + 0.5), bot + 0.5)]) & torso] = lace
    if Wr["clasp"] == "gem":
        cv.paint(ell(gx - 1.6, 70.6, gx + 2.0, 74.4), "gem")
    elif Wr["clasp"] == "heart":
        stamp_heart(cv, int(round(gx)) - 2, 70)
    elif Wr["clasp"]:
        cv.paint(ell(gx - 1.5, 71.0, gx + 1.5, 74.0), Wr["clasp"])
    cv = cv_top
    strap_col = tone(Wr["straps"], Wr["strap_tone"]) if Wr["straps"] and lily_wear.TOP else None
    strap_pts = []
    for side in (-1.0, 1.0):                                                                 # halter straps up over the shoulders (drawn after the arm)
        sx = halfwidth(62) - (2.0 if side < 0 else 4.0)
        strap_pts.append([(on_front(side * 7.5, top), top), (on_front(side * sx, 62) + 0.5, 62), (on_front(side * (sx + 0.5), 60) + 0.5, 60)])

    left_is = -1.0 if pouch else 1.0         # lateral sign of HER left side (the pouch version is mirrored afterwards)
    bx = on_front(0.0, 90.5)
    cv_hips = cv
    if not lily_wear.BOTTOM:
        cv = cv.__class__()
        cv.px[:] = cv_hips.px
    if Wr["loin"] == "panel":
        # --- belt: the front view's V (low at the buckle, rising to the hips), carried round the near hip to the back
        def belt_y(lat):
            return 91.5 - 9.0 * abs(lat) / 15.5

        pts = [(on_front(l, belt_y(l)), belt_y(l)) for l in np.linspace(-halfwidth(84), halfwidth(84), 15)]
        for l in np.linspace(halfwidth(84), 3.0, 12):                # its back shows only past the edge of her hip: what is
            x = on_back(l, 83.5)                                     # behind her is left out, not laid back over her belly
            if x <= pts[-1][0]:
                break
            pts.append((x, 83.5))
        belt = line(pts, 4) & (torso | grow(torso))
        if Wr["belt"]:
            cv.paint(belt, Wr["belt"])
        if Wr["belt_stripes"]:
            line_c = np.array(tone(Wr["belt"], 3), np.uint8)
            cv.px[belt & ~(cv.px == line_c).all(axis=-1) & ((xx - int(round(bx))) % 4 < 2)] = tone(Wr["belt_stripes"], 1)
        # --- loincloth: hangs from the buckle between the legs, in front of the far leg and behind the near one
        flap = poly((bx - 3.4, 92), (bx + 3.6, 92), (bx + 4.2, 105), (bx + 0.2, 110), (bx - 3.6, 105))
        if not Wr["belt"]:                                           # it hangs from another belt: up over her belly to that
            tx = on_front(0.0, 84)
            flap |= poly((tx - 3.4, 84), (tx + 3.6, 84), (bx + 3.6, 93), (bx - 3.4, 93))
        body_snap = cv.px.copy()
        cv.paint(flap, Wr["panel"])
        if Wr["panel_dots"]:
            cv.px[flap & ~grow(~flap) & ((xx - int(round(bx)) + 2 * yy) % 5 == 0) & (yy % 2 == 0)] = tone(Wr["panel_dots"], 0)
        if Wr["hem"]:
            cv.px[line([(bx - 3.6, 105), (bx + 0.2, 110), (bx + 4.2, 105)])] = tone(Wr["hem"], 1)
        nl_front = grow(near_leg) & grow(flap) & (body_snap[..., 3] > 0) & (xx > bx + 1.5) & (yy >= 92)
        nl_front &= ~(body_snap == (*rgb(MAT["cream"][1]), 255)).all(axis=-1)                # not a dot of her belly between them
        cv.px[nl_front] = body_snap[nl_front]
        beside = grow(flap) & ~nl_front & grow(nl_front) & (cv.px != body_snap).any(-1) & (yy < 104)      # the cloth in shadow beside her thigh
        cv.px[beside] = tone(Wr["panel"], 3)
        if Wr["buckle"] == "heart":
            stamp_heart(cv, int(round(bx)) - 2, 88)
        elif Wr["buckle"]:
            cv.paint(ell(bx - 2.0, 88.0, bx + 2.2, 93.0), Wr["buckle"])                      # buckle
    else:
        # --- a skirt or a wrapped cloth round the hips: the hips' own cross-section, flaring out toward the hem
        y0, y1 = 82, (101 if Wr["loin"] == "skirt" else 107)
        cloth_m = np.zeros((H, W), dtype=bool)
        lat_of = np.zeros((H, W))
        edge = {}
        for y in range(y0, y1 + 1):
            k = (y - y0) / 19.0
            w = 11.5 + 6.5 * min(1.0, k) if Wr["loin"] == "skirt" else halfwidth(min(y, 98)) + 1.5 + 1.5 * min(1.0, k)
            f, b = depth(min(y, 96))
            f, b = f + 1.0 + 2.5 * min(1.0, k), b + 1.0 + 2.5 * min(1.0, k)
            xl, xr = AXIS - math.hypot(w * c, f * s), AXIS + math.hypot(w * c, b * s)
            edge[y] = (xl, xr, w, f)
            for x in range(int(round(xl)), int(round(xr)) + 1):
                lat = (x - (xl + xr) / 2.0) / max(1.0, (xr - xl) / 2.0) * w * left_is       # toward her left = +
                if Wr["loin"] == "sarong":
                    if y < 86.5 - 3.5 * abs(lat) / w or y > 99.5 + 6.5 * lat / w:        # the dipped top, the slanted hem
                        continue
                cloth_m[y, x] = True
                lat_of[y, x] = lat
        mat = Wr["panel"]
        cv.paint(cloth_m, mat)
        inner = cloth_m & ~grow(~cloth_m)
        fx = lambda lat, y: px(lat, edge[y][3] * math.sqrt(max(0.0, 1 - (lat / edge[y][2]) ** 2)))
        if Wr["loin"] == "skirt":
            for lat in (-8.0, 8.0):                                                          # two folds
                cv.px[line([(fx(lat, y0 + 5), y0 + 5), (fx(lat * 1.25, y1 - 3), y1 - 3)]) & inner] = tone(mat, 2)
            if Wr["hem"]:
                cv.paint(cloth_m & (yy >= y1 - 2), Wr["hem"], outline=False, rim=1)
            cv.paint(cloth_m & (yy <= y0 + 3), Wr["belt"])
            kx = fx(0.0, y0 + 2)
            cv.paint(lp.rect(kx - 2.0, y0 - 0.5, kx + 2.0, y0 + 4.0), Wr["buckle"])
            cv.px[y0 + 1:y0 + 3, int(round(kx)) - 1:int(round(kx)) + 1] = tone(Wr["belt"], 2)
        else:
            if Wr["panel_dots"]:
                cv.px[inner & ((np.round(lat_of).astype(int) * 3 + yy * 5) % 11 == 0)] = tone(Wr["panel_dots"], 0)
            low = cloth_m & ~shift(cloth_m, 0, -1) & (yy > 90)                               # the hem line
            cv.px[low] = tone(Wr["hem"] or mat, 1)
            kx = px(left_is * 14.0, 1.0)                                                     # the knot on her left hip
            cv.paint(ell(kx - 2.4, 81.0, kx + 2.4, 85.6), mat)
            cv.paint(poly((kx + 0.2, 85), (kx + 3.2, 85), (kx + 4.2, 93), (kx + 1.6, 92)), mat)
            cv.paint(poly((kx - 2.2, 85), (kx + 0.4, 85), (kx - 0.4, 91), (kx - 2.6, 90)), mat)

    cv = cv_hips
    # --- pouch on the near hip (as the side view shows it), then the near arm in front of it
    qx, qy = px(13.5, 1.0), 86.5
    if pouch and lily_wear.POUCH:
        cv.paint(poly((qx - 3.8, qy - 1), (qx + 3.6, qy - 2), (qx + 4.0, qy + 8), (qx - 3.4, qy + 9)), "leather")
        cv.px[line([(qx - 3.6, qy + 3), (qx + 3.8, qy + 2.5)])] = (*rgb(MAT["leather"][3]), 255)
        cv.paint(ell(qx - 1.4, qy - 1.4, qx + 1.4, qy + 1.4), "gem")

    (near_arm, near_claws), (sh, el, wr) = arm(10.5, 3.0, 3.5)
    cv.paint(near_arm, "red")
    for x, y in near_claws:
        cv.px[y, x] = (*rgb(MAT["claw"][1]), 255)
    for pts in strap_pts:
        if strap_col:
            cv.px[line(pts) & (torso | grow(torso) | near_arm)] = strap_col
    INFO.update(wrists=(wr, _far_wr), shoulder=sh, left_is=left_is)
    # scale flakes on the near side, riding on the shoulder and hip joints
    lily_scales.paint(cv, lily_scales.TQ_SHOULDER, sh)
    lily_scales.paint(cv, lily_scales.TQ_HIP, near_j[0], mask=(torso | near_leg | tail) & ~near_arm)
    # The torso's lower outline and bottom shading run across the top of the far thigh and cut it off from the leg: where the
    # far leg is behind the torso's hem, that hem is just thigh. (Done on the finished picture: only red skin/outline pixels.)
    red_family = np.zeros((H, W), dtype=bool)
    for tone in MAT["red"]:
        red_family |= (cv.px[..., :3] == np.array(rgb(tone))).all(axis=-1) & (cv.px[..., 3] > 0)
    seam = (torso | grow(torso)) & far_leg & ~near_leg & red_family & (yy >= 95)
    cv.px[seam] = (*rgb(MAT["red_far"][1]), 255)
    LAST.clear()
    LAST["seam"] = seam
    LAST.update(far_arm=far_arm, tail=tail, far_leg=far_leg, torso=torso | neck, near_leg=near_leg, near_arm=near_arm)
    return cv


def outline_fix(cv, y0=0, y1=H):
    """Any empty pixel touching a light pixel becomes outline (as lily_side.close_outlines does)."""
    ls.close_outlines(cv, y0, y1)


def render(head=None, pouch=False, tail_scale=1.0):
    """Faces the viewer's left and shows her left side, so the pouch (on her right hip) is hidden. pouch=True is the
    version to mirror for facing right, where her right side is the near one."""
    cv = draw_body(pouch, tail_scale)
    if head is not None:
        import lily_tq_head as th
        th.draw(cv, head)
    outline_fix(cv, 20, GROUND + 1)
    ls.tail_rim(cv, LAST["torso"], LAST["tail"], LAST["near_leg"])
    return cv


def lit(head="H2", pouch=False, tail_scale=1.0):
    """The finished three-quarter sprite as an RGBA array: the side view's soft 'L1 front-like' lighting on the body.
    The head is left as drawn (it carries the user's hand edits)."""
    import side_lighting as sl
    cv = render(head, pouch, tail_scale)
    kw = dict(sl.VARIANTS["L1 front-like"])
    kw["head"] = False
    out = sl.light_pass(cv.px.copy(), {k: v.copy() for k, v in LAST.items() if k != "seam"}, **kw)
    out[LAST["seam"]] = (*rgb(MAT["red_far"][1]), 255)        # the lighting must not bring the hem shading back
    if head is not None and lb.APPROVED:
        import lily_tq_head as th
        lily_neck.paint(out, head, th.neck_shift(head))
        if head == "FRONT":
            lily_neck.tidy_front_turn(out, th.neck_shift(head))
    return out


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    render().image().save(os.path.join(out, "tq_body.png"))
    S = 5
    im = render().image()
    bg = Image.new("RGBA", (W * S, H * S), (60, 62, 72, 255))
    bg.alpha_composite(im.resize((W * S, H * S), Image.NEAREST))
    bg.save(os.path.join(out, "tq_body_x5.png"))
