"""Base sprite v2 for Lily, fitted to the reference model (assets/reference): small narrow head with broad muzzle pad,
horns rising from the upper skull, hard side spines, long hourglass body with a wide cream band, thick thighs tapering to slim legs.
Outfit: leather wrap top + loincloth (the user's pick), no bow.
Usage: python lily_base2.py <out_dir>   -> base_D.png (head scale 1.0), base_E.png (head scale 1.25), compare_x4.png
Canvas 72x128, front-facing, static. Helpers come from lily_pixels.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_body2 as body2
import lily_wear
import lily_pixels as lp
import lily_neck
import lily_scales
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect, rgb, shift, stamp

lp.W, lp.H = 72, 128
W, H = lp.W, lp.H
CX = 35.5
BODY_SHIFT = 16   # body is designed on a 112-row grid, then moved down to leave room for horns of a bigger head
MAT["patch"] = ("8f3a2a", "7b2d20", "5e2018", "3d140f")
MAT["leather"] = ("b07a52", "8a5a36", "5e3a22", "2e1a0e")
MAT["pad"] = ("e5573c", "cf3f2b", "a82f26", "6a1c1c")   # muzzle pad: a touch lighter/warmer than the face


def bez(p0, p1, p2, n=14):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, 1, n)]


def tube(path, r0, r1):
    n = len(path)
    return stamp([(x, y, r0 + (r1 - r0) * i / (n - 1)) for i, (x, y) in enumerate(path)])


def profile_poly(keys, cx=CX):
    """Polygon from (y, half_width) keypoints, smoothly interpolated, symmetric about cx."""
    ys = np.arange(keys[0][0], keys[-1][0] + 1)
    hw = np.interp(ys, [k[0] for k in keys], [k[1] for k in keys])
    left = [(cx - w, y) for y, w in zip(ys, hw)]
    right = [(cx + w, y) for y, w in zip(ys[::-1], hw[::-1])]
    return poly(*(left + right))


def foot_parts(leg, dx=0.0):
    """Digitigrade foot (variant W1, chosen) seen from the front, left side. Returns (silhouette mask, details(T), cuts).
    Shin, ankle, foot and nails are one silhouette, so they share one outline; the shin's rounded end is a soft shade arc
    on the foot. Nails are the lowest thing on each toe: only the pixels under each nail tip are cut (cuts)."""
    cx = 29.5 + dx
    red = lambda i: rgb(MAT["red"][i])
    toes, r, tt, tb = [25.3 + dx, 29.5 + dx, 33.7 + dx], 2.0, 104.0, 108.6
    foot = ell(24.4 + dx, 102.5, 34.6 + dx, 107)
    shin_end = ell(cx - 3.3, 100, cx + 3.3, 105.2)
    nail_boxes = [(tx - 1.5, 106.9, tx + 1.5, 110.4) for tx in toes]
    for tx in toes:
        foot |= ell(tx - r, tt, tx + r, tb)
    nails = np.zeros_like(foot)
    for b in nail_boxes:
        nails |= ell(*b)
    union = leg | foot | shin_end | nails

    def details(T):
        T.px[grow(shin_end) & ~shin_end & foot & ~nails] = (*red(2), 255)   # soft shin-end arc, shade colour
        for tx in toes[:-1]:      # thin dark-red gaps between toes
            gx = int(round(tx + (toes[1] - toes[0]) / 2))
            for y in (106, 107):
                T.px[y, gx] = (*red(3), 255)
        for b in nail_boxes:      # nails: dark, blunt, facing the viewer
            T.px[ell(*b)] = (*rgb(MAT["claw"][1]), 255)
            T.px[int(round(b[1] + 0.8)), int(round(b[0] + 0.9))] = (*rgb(MAT["claw"][0]), 255)

    cuts = []
    for b in nail_boxes:
        m = ell(*b)
        bottom = int(np.nonzero(m.any(axis=1))[0].max())
        cuts.append((bottom, [int(x) for x in np.nonzero(m[bottom])[0]]))
    return union, details, cuts


def paint_loin(cv, variant, body):
    """Belt + loincloth (+ side details). The torso, hips and thighs are one smooth body, so the garment has to explain
    the hips: L1 cords and a wider belt, L2 an apron that covers the hips, L3 a low V belt with a short panel."""
    brown = (*rgb(MAT["leather"][3]), 255)
    gold = (*rgb(MAT["mustard"][1]), 255)
    teal_d = (*rgb(MAT["teal"][3]), 255)
    if variant == "L1":
        cv.paint(profile_poly([(69, 14.3), (72, 14.3)]), "leather")
        cv.paint(poly((28, 72), (43, 72), (44, 89), (35.5, 94), (27, 89)), "teal")
        cv.px[line([(27, 89), (35, 94), (44, 89)])] = gold
        for sx in (25.5, 45.5):    # side cords with a bead and a short cloth tail
            cv.px[line([(sx, 72), (sx + (-1 if sx < 35 else 1), 82)])] = brown
            cv.paint(ell(sx - 2.5 if sx < 35 else sx - 1.5, 82, sx + 1.5 if sx < 35 else sx + 2.5, 85), "mustard", shade=False)
        cv.paint(rect(34, 69, 37, 74), "mustard")
    elif variant == "L2":
        cv.paint(poly((22, 72), (49, 72), (50, 83), (44, 91), (35.5, 95), (27, 91), (21, 83)), "teal")
        cv.px[line([(21, 83), (27, 91), (35, 95), (44, 91), (50, 83)])] = gold
        for fx in (30, 41):        # cloth folds
            cv.px[line([(fx, 74), (fx + (-1 if fx < 35 else 1), 90)])] = teal_d
        cv.paint(profile_poly([(69, 14.3), (72, 14.3)]), "leather")
        cv.paint(rect(34, 69, 37, 74), "mustard")
    else:                          # L3: low V belt hugging the hips (clipped to the body), short panel under the buckle
        belt = line([(20, 66.5), (26, 70.5), (30, 73.5), (35.5, 75.5), (41, 73.5), (45, 70.5), (51, 66.5)], 4)
        cv.paint(belt, "leather", clip=body)
        cv.paint(poly((31, 76), (40, 76), (41, 89), (35.5, 94), (30, 89)), "teal")
        cv.px[line([(30, 89), (35, 94), (41, 89)])] = gold
        cv.paint(ell(33.5, 72, 37.5, 77), "mustard")


def cubic(p0, p1, p2, p3, n=24):
    return [tuple((1 - u) ** 3 * np.array(p0) + 3 * (1 - u) ** 2 * u * np.array(p1) + 3 * (1 - u) * u * u * np.array(p2) + u ** 3 * np.array(p3))
            for u in np.linspace(0, 1, n)]


def smooth_tube(path, r0, r1, fine=5):
    """The mask of a tapering tube with even edges: worked out `fine` times larger than the canvas, a pixel is in when at
    least half of it is. Stamping circles at the canvas's own size left the tail lumpy, which read as crooked."""
    p = np.array(path, dtype=float)
    u = np.linspace(0, 1, 160)
    at = np.linspace(0, 1, len(p))
    px_, py_ = np.interp(u, at, p[:, 0]), np.interp(u, at, p[:, 1])
    r = r0 + (r1 - r0) * u
    out = np.zeros((lp.H, lp.W), dtype=bool)
    x0, x1 = max(int(px_.min() - r0) - 1, 0), min(int(px_.max() + r0) + 2, lp.W)
    y0, y1 = max(int(py_.min() - r0) - 1, 0), min(int(py_.max() + r0) + 2, lp.H)
    step = (np.arange(fine) + 0.5) / fine - 0.5
    xs = (np.arange(x0, x1)[:, None] + step).ravel()
    ys = (np.arange(y0, y1)[:, None] + step).ravel()
    inside = np.zeros((len(ys), len(xs)), dtype=bool)
    for cx, cy, rr in zip(px_, py_, r):          # each circle is tested only around itself: the whole box every time was slow
        a, b = np.searchsorted(xs, (cx - rr - 0.01, cx + rr + 0.01))
        c, d = np.searchsorted(ys, (cy - rr - 0.01, cy + rr + 0.01))
        inside[c:d, a:b] |= (xs[a:b] - cx) ** 2 + (ys[c:d, None] - cy) ** 2 <= rr ** 2
    out[y0:y1, x0:x1] = inside.reshape(y1 - y0, fine, x1 - x0, fine).mean(axis=(1, 3)) >= 0.5
    return out


# arm pose ideas (left-side coordinates): control points of the arm curve, wrist, hand curl. Right arm differs slightly.
ARM_POSES = {
    "A1": dict(  # gentle S: bows out at the elbow, then curves back in at the wrist, hand curls inward
        L=dict(c1=(20.5, 52.5), c2=(15.2, 59.5), wrist=(17.4, 68.0), curl=1.6),
        R=dict(c1=(20.0, 52.0), c2=(14.6, 59.0), wrist=(16.4, 67.0), curl=1.2)),
    # A1 refined: arms a little closer to the body, easier hand
    "A1a": dict(L=dict(c1=(20.8, 52.5), c2=(16.8, 59.5), wrist=(18.2, 68.2), curl=1.0),
                R=dict(c1=(20.4, 52.0), c2=(16.2, 59.0), wrist=(17.4, 67.4), curl=0.8)),
    "A1b": dict(L=dict(c1=(20.8, 52.5), c2=(16.8, 59.5), wrist=(18.2, 68.2), curl=0.5, hs=0.88),
                R=dict(c1=(20.4, 52.0), c2=(16.2, 59.0), wrist=(17.4, 67.4), curl=0.4, hs=0.88)),
    "A1c": dict(L=dict(c1=(20.8, 52.5), c2=(16.8, 59.5), wrist=(18.2, 68.2), curl=0.2, hs=0.78, claw_len=2),
                R=dict(c1=(20.4, 52.0), c2=(16.2, 59.0), wrist=(17.4, 67.4), curl=0.1, hs=0.78, claw_len=2)),
    "A2": dict(  # relaxed arc held a little away from the body, hand pointing slightly outward then curling in at the tip
        L=dict(c1=(21.0, 51.0), c2=(14.0, 58.0), wrist=(13.6, 67.0), curl=1.8),
        R=dict(c1=(21.0, 51.0), c2=(13.2, 57.0), wrist=(12.4, 66.0), curl=1.4)),
    "A3": dict(  # confident: elbows out, forearms sweeping back in so the hands rest near the hips
        L=dict(c1=(19.0, 52.0), c2=(12.8, 60.0), wrist=(18.6, 69.5), curl=2.2),
        R=dict(c1=(19.0, 52.0), c2=(12.4, 59.5), wrist=(18.0, 68.5), curl=1.9)),
}


# tail ideas: cubic control points, from behind the hips down and out to her left (the viewer's right)
TAILS = {
    "T1": ((40, 80), (52, 86), (54, 100), (62, 110)),     # drops behind the thigh, bends outward at the bottom
    "T2": ((36, 80), (56, 79), (50, 104), (66, 95)),       # out beside the hip, down, the tip lifting
    "T3": ((44, 82), (50, 84), (50, 102), (58, 111)),     # hugs the outside of the thigh, kicks out near the ground
}


def arm_parts(c1, c2, wrist, curl, hs=1.0, claw_len=3, deltoid=True, tube=True, dy=0):
    """One arm (in left-side coordinates) as part of the body silhouette: deltoid merging into the shoulder, then ONE
    smooth curve down to the wrist (bowed outward by `bow` pixels, no separate elbow kink), then a hand in SIDE
    PROFILE (as in the reference's front view). The hand is built along the arm's own direction so it continues the arm
    instead of kinking, and it curls toward the body by `curl` pixels, with its claws following the curve.
    Returns a dict with the silhouette mask, the hand mask, the claw pixels and the cream palm-edge pixels.
    dy draws it that many rows lower (a raised hand reaches above the design grid's top row)."""
    sh = (26.0, 47.0 + dy)
    c1, c2, wrist = ((p[0], p[1] + dy) for p in (c1, c2, wrist))
    path = cubic(sh, c1, c2, wrist, 26)
    n = len(path)
    arm = stamp([(x, y, 1.5 + 2.2 * (1 - i / (n - 1)) ** 1.4) for i, (x, y) in enumerate(path)])
    if not tube:          # the arm is drawn elsewhere as a part of its own (see draw_arm): only the shoulder stays on the body
        blank = np.zeros_like(arm)
        return dict(mask=ell(21.5, 43.5, 29.5, 51.5), hand=blank, claws=[], cream=[])
    if deltoid:
        arm |= ell(21.5, 43.5, 29.5, 51.5)
    # local frame at the wrist: d points down the arm, nrm points toward the body
    dx, dy = wrist[0] - path[-4][0], wrist[1] - path[-4][1]
    ln = math.hypot(dx, dy)
    d = (dx / ln, dy / ln)
    nrm = (d[1], -d[0])

    def T(u, v):
        c = curl * (max(v, 0) / 8.5) ** 2
        return (wrist[0] + d[0] * v + nrm[0] * (u + c), wrist[1] + d[1] * v + nrm[1] * (u + c))

    hand = poly(T(-1.4, -2.2), T(1.5, -2.2), T(2.4, 2.4 * hs), T(1.3, 8.4 * hs), T(-0.9, 8.6 * hs), T(-2.0, 2.6 * hs))
    claws = []
    for u, v0 in ((-0.6, 8.6 * hs), (1.2, 9.0 * hs)):          # two long thin claws continuing the fingers
        for k in range(claw_len):
            x, y = T(u, v0 + k)
            claws.append((int(round(x)), int(round(y))))
    tx, ty = T(2.7, 3.2 * hs)
    claws += [(int(round(tx)), int(round(ty))), (int(round(tx + nrm[0])), int(round(ty + 1)))]   # small thumb claw
    cream = [(int(round(T(1.2, v)[0])), int(round(T(1.2, v)[1]))) for v in np.arange(-1.0, 7.6 * hs, 0.5)]
    mask = arm | hand
    for x, y in claws:
        mask[y, x] = True
    return dict(mask=mask, hand=hand, claws=claws, cream=cream)


def arm_details(A, arm):
    A.px[(arm["hand"])] = A.px[(arm["hand"])]   # (the hand is already part of the body paint)
    for x, y in arm["cream"]:
        if arm["hand"][y, x]:
            A.px[y, x] = (*rgb(MAT["cream"][1]), 255)          # thin cream palm edge, inner side
    for x, y in arm["claws"]:
        A.px[y, x] = (*rgb(MAT["claw"][1]), 255)


SHOULDER = (25.5, 47.5)     # design coords (left side): the middle of the shoulder, where a separate arm part turns


def draw_arm(pose, side="L", front=False):
    """One arm alone on a canvas of its own (no shoulder cap: that stays on the body, which is drawn with
    hide_arms): for the hanging rig, where the game turns the arms and the body separately. Its root lies inside the
    body's shoulder, so drawn behind the body the joint is hidden. Shifted like the body (BODY_SHIFT); "R" = mirrored.
    front=True is for an arm drawn in FRONT of the body (one that hangs down beside it): it has no outline round its root,
    so it runs on from the shoulder under it, and it carries the shoulder's scale flakes, which it covers."""
    A = Canvas()
    if body2.ON and body2.PARTS:
        drawn = body2.hang_part(pose, front, side)
        if drawn is not None:
            A.px[:] = drawn
            return A
    arm = arm_parts(**pose, deltoid=False, dy=BODY_SHIFT)     # straight onto the canvas: nothing is cut off at the top
    A.paint(arm["mask"], "red", rim=2)
    if front:
        yy, xx = np.mgrid[0:H, 0:W]
        near = (xx - 26.0) ** 2 + (yy - 47.0 - BODY_SHIFT) ** 2 <= 5.0 ** 2
        A.px[near & ~arm["mask"]] = 0
        A.px[near & arm["mask"]] = (*rgb(MAT["red"][1]), 255)
        lily_scales.paint(A, lily_scales.FRONT_SHOULDER_L, (0, BODY_SHIFT), mask=arm["mask"])
    for x, y in arm["cream"]:
        if arm["hand"][y, x]:
            A.px[y, x] = (*rgb(MAT["cream"][1]), 255)
    for x, y in arm["claws"]:
        A.px[y, x] = (*rgb(MAT["claw"][1]), 255)
    if side == "R":
        A.px[:] = A.px[:, ::-1]
    return A


def paint_pouch(cv, variant, drop=-4, dx=1):
    """Hip pouch seen from the side, hanging off the outside of her right hip (the viewer's left), attached to the belt's
    end: its strap goes up under the belt (which is painted after it). `drop` and `dx` move the whole drawing."""
    P = Canvas()
    dark = (*rgb(MAT["leather"][3]), 255)
    if variant == "P1":      # narrow side pouch, tilted out a little, curved flap, gem on the flap
        P.paint(line([(21.2, 70.5), (20.2, 73.5)], 2), "leather", outline=False, shade=False)
        P.paint(poly((16.5, 74), (21.5, 73), (22.5, 82), (19.5, 86), (15.8, 84)), "leather")
        P.paint(poly((16.3, 73.6), (21.7, 72.8), (22, 77.5), (19, 79), (16, 77)), "leather", shade=True)
        P.px[line([(16, 77), (19, 79), (22, 77.5)])] = dark
        P.paint(ell(17.6, 74.6, 19.8, 76.8), "gem")
    elif variant == "P2":    # saddlebag: lit front panel and a darker side gusset
        P.paint(line([(21.5, 70.5), (21.5, 73.5)], 2), "leather", outline=False, shade=False)
        side = poly((20.5, 74), (24, 73), (24.5, 84), (21, 86))
        P.paint(side, "leather", shade=False)
        P.px[side & ~grow(~side)] = (*rgb(MAT["leather"][2]), 255)
        P.paint(poly((14.5, 74.5), (20.5, 74), (21, 86), (15, 85)), "leather")
        P.paint(poly((14.5, 74.2), (21, 73.6), (21.2, 78.2), (14.8, 78.6)), "leather")
        P.px[line([(14.8, 78.6), (21.2, 78.2)])] = dark
        P.paint(ell(16.5, 75.2, 19, 77.6), "gem")
    else:                    # P3: drawstring pouch on a cord, a gem tied to the cord
        P.paint(line([(20.8, 71), (19, 74)], 1), "leather", outline=False, shade=False)
        P.paint(ell(15.5, 75, 22.5, 85), "leather")
        P.paint(poly((17, 73.6), (21, 73.6), (20.5, 76), (17.5, 76)), "leather")
        P.px[line([(16.5, 77), (21.5, 77)])] = dark
        P.paint(ell(18, 85, 20, 88), "gem")
        P.paint(ell(19, 72, 21, 74), "mustard", shade=False)
    P.px[:] = np.roll(np.roll(P.px, drop, axis=0), dx, axis=1)
    cv.blit(P)
    return P.px[..., 3] > 0


def paint_chest(cv, variant):
    """Chest piece ideas (all clothed). C0 is the original leather wrap; C1 a laced leather wrap, C2 an open cropped vest,
    C3 a teal bandeau with a leather cross harness."""
    dark = (*rgb(MAT["leather"][3]), 255)
    gold = (*rgb(MAT["mustard"][1]), 255)
    gold_d = (*rgb(MAT["mustard"][3]), 255)
    if variant == "C0":
        cv.paint(poly((25, 50), (31, 49), (35.5, 53), (40, 49), (46, 50), (47, 57), (41, 61), (30, 61), (24, 57)), "leather")
        cv.px[line([(27, 50), (31, 44)])] = dark
        cv.px[line([(44, 50), (40, 44)])] = dark
        cv.paint(ell(34, 54, 37, 58), "gem")
    elif variant == "C1":   # laced wrap: longer, pointed at the bottom, lacing down the middle, wide shoulder straps
        cv.paint(line([(27.5, 50), (30.5, 45)], 2), "leather", outline=False, shade=False)
        cv.paint(line([(43.5, 50), (40.5, 45)], 2), "leather", outline=False, shade=False)
        cv.paint(poly((24.5, 51), (31, 49.5), (35.5, 53), (40, 49.5), (46.5, 51), (47.2, 57), (43, 62), (35.5, 65), (28, 62), (23.8, 57)), "leather")
        for y in range(55, 64, 2):
            cv.px[y, 34] = dark
            cv.px[y, 37] = dark
            cv.px[y, 35] = gold
            cv.px[y, 36] = gold
        cv.px[line([(34, 54), (34, 63)])] = dark
        cv.px[line([(37, 54), (37, 63)])] = dark
    elif variant == "C2":   # open cropped vest: two leather panels, cream chest showing between them, gold trim
        left = poly((23.8, 50), (31, 48.5), (33.6, 52), (33.2, 62), (26, 61), (23.4, 56))
        cv.paint(left, "leather")
        cv.paint(mirror(left), "leather")
        for x0 in (33.2, 37.8):
            cv.px[line([(x0, 52.5), (x0 - 0.2 if x0 < 35 else x0 + 0.2, 61.5)])] = gold
        cv.px[line([(26, 61), (33, 62)])] = gold
        cv.px[line([(38.0, 62), (45, 61)])] = gold
        cv.paint(ell(34.5, 59.5, 36.5, 62), "gem")
    elif variant == "C3":   # teal bandeau (matches the loincloth), leather cross harness with a gem ring
        cv.paint(poly((25.5, 52), (45.5, 52), (46.5, 57), (42, 61.5), (29, 61.5), (24.5, 57)), "teal")
        cv.px[line([(26, 51.5), (44.5, 61)])] = dark
        cv.px[line([(45, 51.5), (26.5, 61)])] = dark
        cv.px[line([(27, 51.5), (45, 61)])] = dark
        cv.px[line([(44, 51.5), (26, 61)])] = dark
        cv.px[line([(28, 52), (31, 46)])] = gold_d
        cv.px[line([(43, 52), (40, 46)])] = gold_d
        cv.paint(ell(33.6, 54.6, 37.4, 58.4), "gem")


def lift_rows(m, y0, lift):
    """Move the rows of a mask from y0 downward up by `lift` rows (a raised foot), keeping the rows above."""
    if lift <= 0:
        return m
    out = m.copy()
    out[y0:] = False
    out[y0 - lift:H - lift] |= m[y0:]
    return out


def lift_px(px, y0, lift):
    if lift <= 0:
        return px
    out = px.copy()
    out[y0:] = 0
    seg = px[y0:]
    dst = out[y0 - lift:H - lift]
    dst[seg[..., 3] > 0] = seg[seg[..., 3] > 0]
    return out


ARM_UP = 47.0        # a wrist above this row (the shoulders') is a raised arm


def draw_body(loin="L3", pouch="P1", arms="A1b", tail_style="T2", chest="C3", feet_dx=-2.0, seam=False,
              arm_pose=None, tail_pts=None, lift_l=0, lift_r=0, hands_front=False, legs_override=None, arms_front_from=None,
              hide_arms=()):
    cv = Canvas()
    # tail: out to her left (viewer's right) and down, long and tapered
    tpath = cubic(*(tail_pts or TAILS[tail_style]), n=80)   # the root is hidden behind the hips and thigh
    tail = smooth_tube(tpath, 5.8, 0.7)
    cv.paint(tail, "red")
    # cream underside, as broad as the profile's: everything below the middle line, out to the edge
    pts = np.array(tpath)
    tang = np.gradient(pts, axis=0)
    nrm = np.stack([tang[:, 1], -tang[:, 0]], axis=1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    sign = np.where(-nrm[:, 0] * 0.7 + nrm[:, 1] * 0.5 >= 0, 1.0, -1.0)[:, None]
    under = np.zeros_like(tail)
    for y, x in zip(*np.nonzero(tail)):
        i = int(np.argmin(((pts - (x, y)) ** 2).sum(axis=1)))
        below = float(((x, y) - pts[i]) @ (nrm[i] * sign[i]))
        under[y, x] = 0.06 * len(pts) < i < 0.94 * len(pts) and below > 0.1 * (5.8 - 5.1 * i / (len(pts) - 1))
    cv.px[under] = (*rgb(MAT["cream"][1]), 255)
    # the outline lies just outside the tail: under the cream it takes the cream's own dark tone
    dark = (cv.px[..., :3] == np.array(rgb(MAT["red"][3]))).all(axis=-1) & (cv.px[..., 3] > 0)
    beside = np.zeros_like(tail)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        beside |= np.roll(under, (dy, dx), (0, 1))
    cv.px[beside & dark & ~tail] = (*rgb(MAT["cream"][3]), 255)
    tail_px = cv.px.copy()
    # legs: thick at the thigh, slim below, long clawed feet (left drawn, mirrored)
    ys = np.arange(80, 105)
    hw = np.interp(ys, [80, 88, 94, 98, 101, 104], [7.2, 6.4, 5.2, 4.7, 2.9, 3.3])  # thigh, calf bulge, slim ankle
    cx = np.interp(ys, [80, 96, 104], [28.8, 29.2, 29.5 + feet_dx])   # the lower legs splay a little when the feet move apart
    inner = np.interp(ys, [80, 82, 84, 88, 94, 98, 101, 104], [7.2, 6.4, 5.2, 4.4, 4.0, 4.0, 2.9, 3.3])  # parted: the inner side is drawn in
    leg = poly(*([(c - w, y) for c, w, y in zip(cx, hw, ys)] + [(c + w, y) for c, w, y in zip(cx[::-1], inner[::-1], ys[::-1])]))
    union, details, cuts = foot_parts(leg, feet_dx)
    # torso, hips, thighs, shins and feet are painted as ONE body so there is no hard line between hip and thigh
    torso = profile_poly([(43, 5.5), (45, 11), (52, 11.8), (56, 11), (63, 6.6), (70, 12), (75, 15.5), (82, 14.5)])
    # the two arms are posed a little differently so she does not look like a mirrored puppet
    poses = arm_pose or ARM_POSES[arms]
    arm_l = arm_parts(**poses["L"], tube="L" not in hide_arms)     # hide_arms: those arms are separate parts (draw_arm); the shoulder stays
    arm_r = arm_parts(**poses["R"], tube="R" not in hide_arms)
    u_l, u_r = lift_rows(union, 98, lift_l), lift_rows(union, 98, lift_r)     # a raised foot: the rows from the shin down move up
    sit = None
    if legs_override is not None:      # other legs (sitting): their silhouette joins the body's, so there is no hem line across the thighs
        sit = legs_override()
        u_l = u_r = np.zeros_like(u_l)
    cv.paint(torso | u_l | mirror(u_r) | arm_l["mask"] | mirror(arm_r["mask"]) | (sit["mask"] if sit else False), "red", rim=2)
    TL, TR = Canvas(), Canvas()
    if sit is None:
        details(TL)
        details(TR)
    TL.px[:] = lift_px(TL.px, 98, lift_l)
    TR.px[:] = lift_px(TR.px, 98, lift_r)
    cv.blit(TL)
    cv.blit(TR, mirrored=True)
    for bottom, cols in ([] if sit else cuts):       # remove only what sits under each nail tip
        for x in cols:
            cv.px[bottom + 1 - lift_l:, x, 3] = 0
            cv.px[bottom + 1 - lift_r:, 71 - x, 3] = 0
    if sit:
        sit["details"](cv)
    if seam:                         # a dark seam between the feet so they cannot melt together
        for x in (35, 36):
            col = cv.px[98:112, x]
            col[col[:, 3] > 0] = (*rgb(MAT["red"][3]), 255)
    band = profile_poly([(44, 3.5), (48, 6), (56, 7), (63, 4.8), (70, 5.8), (78, 3.2), (82, 2.6)])
    cv.paint(band, "cream", outline=False, shade=False, clip=torso)
    cv.dots([(35, 66), (36, 66)], "cream", 2)
    # arm details (the arms themselves are part of the body silhouette above): palm, claws
    AL, AR = Canvas(), Canvas()
    arm_details(AL, arm_l)
    arm_details(AR, arm_r)
    cv.blit(AL)
    cv.blit(AR, mirrored=True)
    bare = None
    if body2.ON:                    # the body approved by hand in place of this one (lily_body2.py)
        bare, own_arms = body2.reshape(cv, tail_px, poses, feet_dx, lift_l, lift_r, hide_arms, sit)
    body_px = cv.px.copy()          # the body with arms and hands as drawn, kept so the arm can be put back in front of the pouch
    # outfit: leather wrap top with halter straps and gem clasp, belt, teal loincloth panel
    brown = (*rgb(MAT["leather"][3]), 255)
    if lily_wear.TOP:
        paint_chest(cv, chest)
    if lily_wear.BOTTOM:
        paint_loin(cv, loin, torso)
    pouch_m = paint_pouch(cv, pouch) if lily_wear.POUCH else np.zeros((H, W), dtype=bool)   # hangs off her right hip (viewer's left), in front of the belt it is tied to
    # ...but her arm and hand are in front of the pouch: put the arm (and its outline) back where the pouch painted over it
    back = (own_arms["L"] if body2.ON else grow(arm_l["mask"])) & pouch_m & (body_px[..., 3] > 0)
    cv.px[back] = body_px[back]
    if hands_front:   # hands drawn over the chest piece and belt too (for poses where they meet in front of her)
        for arm, mir in ((arm_l, False), (arm_r, True)):
            claw_m = np.zeros_like(arm["hand"])
            for x, y in arm["claws"]:
                claw_m[y, x] = True
            hm = grow(arm["hand"] | claw_m)
            hm = mirror(hm) if mir else hm
            if body2.ON:
                hm = own_arms["R" if mir else "L"] & (np.arange(H)[:, None] >= 70)
            keep = hm & (body_px[..., 3] > 0)
            cv.px[keep] = body_px[keep]
    if arms_front_from is not None:   # whole arms in front of the belt and loincloth from this design row down
        for arm, mir in ((arm_l, False), (arm_r, True)):
            am = grow(arm["mask"])
            am[:arms_front_from] = False
            am = mirror(am) if mir else am
            if body2.ON:
                am = own_arms["R" if mir else "L"].copy()
                am[:arms_front_from] = False
            keep = am & (body_px[..., 3] > 0)
            cv.px[keep] = body_px[keep]
    # neck
    cv.paint(rect(32, 38, 39, 45), "red", outline=False)
    cv.paint(rect(33, 38, 38, 45), "cream", outline=False, shade=False)
    # scale flakes: the shoulders, and the hips (not on a hand or arm hanging over them, nor on the tail beside them)
    for side, flakes in (("L", lily_scales.FRONT_SHOULDER_L), ("R", lily_scales.FRONT_SHOULDER_R)):
        if poses[side]["wrist"][1] >= ARM_UP:     # a raised arm turns the shoulder into an armpit: no scales there
            lily_scales.paint(cv, flakes)
    hips = (torso | u_l | mirror(u_r) | (sit["mask"] if sit else False)) & ~(arm_l["mask"] | mirror(arm_r["mask"]))
    if bare is not None:
        body2.flakes(cv, bare, sit is not None)
    else:
        lily_scales.paint(cv, lily_scales.FRONT_HIP_L, mask=hips)
        lily_scales.paint(cv, lily_scales.FRONT_HIP_R, mask=hips)
    cv.px[:] = np.roll(cv.px, BODY_SHIFT, axis=0)
    for side in ("L", "R"):     # hands raised above the design grid's top row were cut off there: draw that part again
        if side not in hide_arms and poses[side]["wrist"][1] < 12.0:
            whole = draw_arm(poses[side], side).px
            cols = whole[..., 3].any(axis=0)
            cv.px[:BODY_SHIFT + 3, cols] = whole[:BODY_SHIFT + 3, cols]
    if body2.ON:
        body2.raise_hands(cv.px, poses, hide_arms, BODY_SHIFT)
    lily_neck.paint(cv.px, "FRONT")
    if body2.ON:
        body2.finish(cv.px)
    if poses["R"]["wrist"][1] < ARM_UP:      # the drawn neck has two of that shoulder's flakes in it (lily_neck.py)
        near = cv.px[55:68, 36:52]
        near[(near[..., :3] == rgb(MAT["patch"][1])).all(axis=-1) & (near[..., 3] > 0)] = (*rgb(MAT["red"][1]), 255)
    return cv


own_draw_body = draw_body      # (an outfit wraps draw_body)


def draw_head_drawn(k, eyes="E1", iris="I4", state="open", mouth="smile"):
    """Head on its own canvas; chin at design row 39, scaled by k about (CX, chin). Returns a Canvas with chin at row 70."""
    cv = Canvas()
    oy = 70 - 39

    eyem = [False]          # while drawing the eyes only their position scales; their size (lashes, lids) stays at full size
    EX, EY = 30.5, 24

    def X(x):
        if eyem[0]:
            return CX + (EX - CX) * (k + EYE_POS) + (x - EX) * EYE_SCALE
        return CX + (x - CX) * k

    def Y(y):
        if eyem[0]:
            return 70 - (39 - EY) * k + (y - EY) * EYE_SCALE
        return 70 - (39 - y) * k

    def P(*pts):
        return poly(*[(X(x), Y(y)) for x, y in pts])

    def E(x0, y0, x1, y1):
        return ell(X(x0), Y(y0), X(x1), Y(y1))

    def D(pts):  # dots (round half up, so lines made from x.5 coordinates stay solid)
        return [(int(math.floor(X(x) + 0.5)), int(math.floor(Y(y) + 0.5))) for x, y in pts]

    # rounder jaw (no chiselled corners); spines sweep back so only short points show from the front;
    # horns lie along the top of the skull and lean in, instead of sticking out
    skull = E(23.5, CROWN_Y, 47.5, 38) | E(27, 29, 44, 39.5)
    # side spines: the lower one is clearly smaller than the middle one
    left = P((24, 26), (19, 27.5), (25, 31)) | P((25, 33), (22, 35.5), (27, 36.5))
    hpath = [(X(x), Y(y)) for x, y in bez((29.5, 17), (HORN_TIP[0] + 1.5, HORN_TIP[1] + 2), HORN_TIP)]
    horn = tube(hpath, HORN_R * k, 0.7)
    head = skull | left | mirror(left) | horn | mirror(horn)
    cv.paint(head, "red", rim=3)
    # horn volume: darker inner side, lighter outer edge, one dark ridge across it
    hxs = np.array([p[0] for p in hpath])
    hys = np.array([p[1] for p in hpath])
    order = np.argsort(hys)
    yy, xx = np.mgrid[0:H, 0:W]
    axis_x = np.interp(yy, hys[order], hxs[order])
    above = yy < Y(15)
    for hm, sgn in ((horn & above, 1), (mirror(horn) & above, -1)):
        ax = axis_x if sgn == 1 else 71 - axis_x
        inner = hm & ((xx - ax) * sgn > 0.4)
        outer = hm & ((xx - ax) * sgn < -0.9) & ~grow(~hm)
        cv.px[inner] = (*rgb(MAT["horn"][2]), 255)
        cv.px[outer] = (*rgb(MAT["red"][0]), 255)
        ridge = hm & (np.abs(yy - Y(12.2)) < 0.6) & ~grow(~hm)
        cv.px[ridge] = (*rgb(MAT["horn"][2]), 255)
    # cream throat: short chin, kept in proportion with the muzzle (no underbite)
    cv.paint(P((27.5, 35.5), (30, 36.8), (41, 36.8), (43.5, 35.5), (41, 40), (30, 40)), "cream", outline=False, shade=False, clip=head)
    # broad muzzle pad
    cv.paint(E(29, 26, 42, 35), "pad", outline=False, rim=2)
    cv.dots(D([(33, 29), (38, 29)]), "claw", 0)
    if mouth == "none":       # no mouth: lily_faces.py paints its own
        pass
    elif mouth == "open":     # an "o" of surprise
        # the jaw drops two rows: upper lip line, fangs, tongue, and the cream lower jaw wrapped under the opening
        # (it used to be a dark oval hanging through the chin outline)
        tones = {"K": MAT["mouth"][3], "m": MAT["mouth"][2], "F": MAT["white"][1], "T": "ee7d93", "C": MAT["cream"][1], "o": MAT["red"][3]}
        mx, my = int(math.floor(X(35.5) - 6 + 0.5)), int(math.floor(Y(36) + 0.5)) - 1
        for j, row in enumerate(("...KKKKKK...",
                                 "..KFmmmmFK..",
                                 "..KmTTTTmK..",
                                 "oCCKTTTTKCCo",
                                 ".oCCKKKKCCo.",
                                 "..oCCCCCCo..",
                                 "...oooooo...")):
            for i, ch in enumerate(row):
                if ch != ".":
                    cv.px[my + j, mx + i] = (*rgb(tones[ch]), 255)
    elif mouth == "wavy":     # unhappy squiggle
        cv.dots(D([(30, 36), (31, 37), (32, 36), (33, 37), (34, 36), (35, 37), (36, 36), (37, 37), (38, 36), (39, 37)]), "mouth", 0)
    else:
        smile = [(30, 36), (31, 36), (32, 36), (33, 36), (34, 36), (35, 36), (36, 36), (37, 36), (38, 36), (39, 36), (40, 35), (41, 34)]
        cv.dots(D(smile), "mouth", 0)
        row = int(math.floor(Y(36) + 0.5)) + 1          # fangs hang one row below the mouth line, as in the side view
        cv.dots([(int(math.floor(X(32) + 0.5)), row), (int(math.floor(X(38) + 0.5)), row)], "white", 1)
    # cheek freckles, laid out as in the side view: two stacked toward the ear, one between them toward the snout
    (fx, fy), = D([(25, 31)])
    for dx, dy in ((0, -2), (2, -1), (0, 0)):
        cv.dots([(fx + dx, fy + dy), (71 - fx - dx, fy + dy)], "white", 0)
    # eyes: green, with lashes; the variants differ in shape, lids and lashes (left eye drawn, mirrored)
    Ec = Canvas()
    eyem[0] = True
    ex, ey = EX, EY
    ink = (*rgb(MAT["ink"][1]), 255)

    def eye_base(sx0, sy0, sx1, sy1, ix0, iy0, ix1, iy1, px0, py0, px1, py1):
        Ec.paint(E(ex + sx0, ey + sy0, ex + sx1, ey + sy1), "white", outline=False, rim=1)
        Ec.paint(E(ex + ix0, ey + iy0, ex + ix1, ey + iy1), "green", outline=False, rim=2)
        Ec.paint(E(ex + px0, ey + py0, ex + px1, ey + py1), "ink", outline=False, shade=False)

    def paint_iris(v):
        """Iris / pupil / highlight ideas under the chosen wing-liner lashes."""
        iris_m = None
        if v == "I1":     # reptilian: vertical slit pupil
            eye_base(-4.5, -3.8, 4, 3.6, -3.5, -3.6, 3.0, 3.6, -0.5, -2.0, 0.5, 2.2)
            hl = [(ex - 2.6, ey - 2.4), (ex - 1.6, ey - 2.4), (ex + 1.8, ey + 1.8)]
        elif v == "I2":   # large and round, almost no white, lid shadow across the top of the iris
            eye_base(-4.2, -3.8, 3.7, 3.6, -4.0, -3.8, 3.5, 3.6, -1.8, -1.8, 1.3, 1.8)
            iris_m = E(ex - 4.0, ey - 3.8, ex + 3.5, ey + 3.6)
            Ec.px[iris_m & (np.mgrid[0:H, 0:W][0] < Y(ey - 1.8))] = (*rgb(MAT["green"][2]), 255)
            Ec.px[E(ex - 1.8, ey - 1.8, ex + 1.3, ey + 1.8)] = ink
            hl = [(ex - 3, ey - 2.6), (ex - 2, ey - 2.6), (ex - 3, ey - 1.6), (ex - 2, ey - 1.6), (ex + 1.6, ey + 2.4)]
        elif v == "I3":   # gem: dark outer ring, bright glow along the lower half, medium round pupil
            eye_base(-4.5, -3.8, 4, 3.6, -3.4, -3.6, 2.9, 3.6, -1.3, -1.4, 0.9, 1.5)
            iris_m = E(ex - 3.4, ey - 3.6, ex + 2.9, ey + 3.6)
            Ec.px[iris_m & grow(~iris_m)] = (*rgb(MAT["green"][2]), 255)
            Ec.px[iris_m & ~shift(iris_m, 0, -2) & ~grow(~iris_m)] = (*rgb(MAT["green"][0]), 255)
            Ec.px[E(ex - 1.3, ey - 1.4, ex + 0.9, ey + 1.5)] = ink
            hl = [(ex - 2.4, ey - 2.6), (ex - 1.4, ey - 2.6), (ex + 1.4, ey + 2.6), (ex + 0.4, ey + 2.6)]
        elif v == "I4":   # sly sideways glance: smaller iris pushed to the inner side, white showing on the outer side
            eye_base(-4.5, -3.8, 4, 3.6, -1.6, -3.2, 3.5, 3.4, 0.4, -1.6, 2.6, 1.6)
            hl = [(ex + 0.6, ey - 2.4), (ex + 1.6, ey - 2.4)]
        else:             # I0: the previous iris
            eye_base(-4.5, -3.8, 4, 3.6, -3.3, -3.6, 2.8, 3.6, -1.4, -1.6, 0.9, 1.6)
            hl = [(ex - 2.6, ey - 2.2), (ex - 1.6, ey - 2.2), (ex - 2.6, ey - 1.2), (ex + 1.4, ey + 2.4)]
        Ec.dots(D(hl), "white", 0)

    if eyes == "none":    # no eyes: lily_faces.py paints its own
        pass
    elif eyes == "E0":    # previous: almond, heavy lid line, three-pixel flick
        eye_base(-4.5, -4, 4, 3.5, -3.5, -3.5, 3, 3.5, -1.5, -1.5, 1, 1.5)
        Ec.dots(D([(ex - 2.5, ey - 2), (ex - 1.5, ey - 2)]), "white", 0)
        Ec.dots(D([(ex + i, ey - 4 + (1 if i in (-4, 4) else 0)) for i in range(-4, 3)]), "ink")
        Ec.dots(D([(ex + i, ey - 5) for i in range(-3, 1)]), "ink")
        Ec.dots(D([(ex - 5, ey - 4), (ex - 6, ey - 5), (ex - 7, ey - 6), (ex - 5, ey - 3)]), "ink")
    elif eyes == "E1" and state in ("closed", "squint"):   # shut eye: a thick curved lid line, the wing flick kept at the outer end
        if state == "closed":
            curve = [(ex - 5, ey + 0.5), (ex - 4, ey + 1.2), (ex - 3, ey + 1.7), (ex - 2, ey + 2), (ex - 1, ey + 2), (ex, ey + 1.9), (ex + 1, ey + 1.6), (ex + 2, ey + 1.0)]
        else:             # squeezed shut: an upside-down U
            curve = [(ex - 5, ey + 2), (ex - 4, ey + 1), (ex - 3, ey + 0.2), (ex - 2, ey - 0.2), (ex - 1, ey - 0.2), (ex, ey + 0.2), (ex + 1, ey + 1), (ex + 2, ey + 2)]
        Ec.dots(D(curve + [(x, y - 1) for x, y in curve[:-1]]), "ink")
        Ec.dots(D([(ex - 6, ey + curve[0][1] - ey - 1), (ex - 7, ey + curve[0][1] - ey - 2), (ex - 7, ey + curve[0][1] - ey - 3)]), "ink")
    elif eyes == "E1" and state == "wide":                  # startled: bigger white, small iris and pupil, lids raised
        Ec.paint(E(ex - 5, ey - 4.6, ex + 4.5, ey + 4.2), "white", outline=False, rim=1)
        Ec.paint(E(ex - 2.0, ey - 2.4, ex + 2.0, ey + 2.4), "green", outline=False, rim=2)
        Ec.paint(E(ex - 0.8, ey - 1.2, ex + 0.8, ey + 1.2), "ink", outline=False, shade=False)
        Ec.dots(D([(ex - 1, ey - 1.6)]), "white", 0)
        Ec.dots(D([(ex + i, ey - 5.6) for i in range(-5, 3)] + [(ex + i, ey - 6.6) for i in range(-4, 1)]), "ink")
        Ec.dots(D([(ex - 6, ey - 5.6), (ex - 6, ey - 6.6), (ex - 7, ey - 7.6)]), "ink")
    elif eyes == "E1":    # wing liner: thick lid line sweeping into a long upward wing, no lower lashes (chosen lashes)
        paint_iris(iris)
        if state == "half":   # lid drawn down over the top of the eye
            # the lid is the whole eye above the lid line (an ellipse-shaped lid narrowed towards its bottom and left the
            # white showing at both corners), and the lid line spans the eye's full width on that row
            lid_row = int(math.floor(Y(ey + 0.4) + 0.5))
            eye_m = Ec.px[..., 3] > 0
            Ec.px[eye_m & (yy < lid_row)] = (*rgb(MAT["red"][1]), 255)
            Ec.px[eye_m & (yy == lid_row)] = ink
        # lashes in whole pixels around the eye centre, so the lid keeps an arch (scaling the dots flattened it)
        cx_, cy_ = int(math.floor(X(ex) + 0.5)), int(math.floor(Y(ey) + 0.5))
        arch = {-4: -2, -3: -3, -2: -4, -1: -4, 0: -4, 1: -3, 2: -2}          # lid line: rises over the eye, drops at both corners
        lid = [(cx_ + dx, cy_ + dy) for dx, dy in arch.items()] + [(cx_ + dx, cy_ + dy - 1) for dx, dy in arch.items() if -3 <= dx <= 0]
        wing = [(-5, -2), (-6, -3), (-7, -4), (-8, -4), (-5, -3), (-6, -4)]    # outer corner sweeps up and out
        Ec.dots(lid + [(cx_ + dx, cy_ + dy) for dx, dy in wing], "ink")
    elif eyes == "E2":    # fan lashes: thin lid, a fan of three lashes at the outer corner, tiny upper ticks, soft lid shadow
        eye_base(-4.3, -4.4, 3.8, 3.8, -3.2, -3.9, 2.6, 3.8, -1.5, -1.8, 1.0, 1.8)
        Ec.dots(D([(ex - 2.5, ey - 2.4), (ex - 1.5, ey - 2.4), (ex - 2.5, ey - 1.4), (ex + 1.4, ey + 2.6)]), "white", 0)
        Ec.dots(D([(ex + i, ey - 4.6) for i in range(-4, 2)]), "ink")
        Ec.dots(D([(ex - 5, ey - 4.6), (ex - 6, ey - 5.6), (ex - 6, ey - 6.6),          # upper lash of the fan
                   (ex - 5, ey - 3.4), (ex - 6, ey - 3.6), (ex - 7, ey - 3.6),          # middle lash, outward
                   (ex - 5, ey - 2.0), (ex - 6, ey - 1.4)]), "ink")                     # lower lash
        Ec.dots(D([(ex - 2, ey - 5.6), (ex, ey - 5.6), (ex + 2, ey - 5.4)]), "ink")     # tiny ticks on the lid
        Ec.dots(D([(ex + i, ey - 6.6) for i in range(-3, 3)]), "red", 3)                # soft lid shadow
    elif eyes == "E3":    # half-lidded: the lid covers the top of the iris, tilted outward, heavy lashes
        eye_base(-4.5, -4, 4, 3.6, -3.3, -3.8, 2.8, 3.6, -1.4, -1.4, 0.9, 1.8)
        lid = E(ex - 5.2, ey - 5.6, ex + 4.6, ey - 1.2) | np.zeros((H, W), dtype=bool)
        Ec.px[lid & E(ex - 4.6, ey - 4.2, ex + 4.1, ey + 3.7)] = (*rgb(MAT["red"][1]), 255)
        Ec.dots(D([(ex + i, ey - 1.2) for i in range(-4, 4)]), "ink")                   # lid edge over the iris
        Ec.dots(D([(ex - 2.4, ey - 0.2), (ex - 1.6, ey - 0.2), (ex + 1.6, ey + 2.6)]), "white", 0)
        Ec.dots(D([(ex + i, ey - 2.6 - (1 if i < -2 else 0)) for i in range(-5, 3)]), "ink")  # heavy lash line, outer end tilted up
        Ec.dots(D([(ex - 6, ey - 4.2), (ex - 7, ey - 5.2), (ex - 8, ey - 5.6), (ex - 6, ey - 3.2), (ex - 7, ey - 2.8)]), "ink")
    else:                 # E4: big and bright: large iris, two highlights, thin lashes with a short flick
        eye_base(-4.5, -4.6, 4, 4.0, -4.0, -4.2, 3.4, 4.2, -1.8, -2.0, 1.2, 2.0)
        Ec.dots(D([(ex - 3, ey - 3), (ex - 2, ey - 3), (ex - 3, ey - 2), (ex - 2, ey - 2), (ex + 1.5, ey + 2.6)]), "white", 0)
        Ec.dots(D([(ex + i, ey - 4.8) for i in range(-4, 3)]), "ink")
        Ec.dots(D([(ex - 5, ey - 4.8), (ex - 6, ey - 5.8), (ex - 7, ey - 6.2), (ex - 5, ey + 3.2), (ex - 6, ey + 4.2)]), "ink")
    eyem[0] = False
    Ec.px[~(head & ~grow(~head))] = 0     # lashes and wings stay inside the skull silhouette
    cv.blit(Ec)
    cv.blit(Ec, mirrored=True)
    cv.px[:] = np.roll(cv.px, 16 + 39 - 70, axis=0)
    return cv


HEAD_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Base", "Lily_Front_Head.png")   # the user's own front head (46x41 px)
HEAD_AT = (15, 29)     # where the template's top-left pixel lands on the canvas
USE_TEMPLATE = False   # off: the generated head (crown option 3) is the chosen one


APPROVED = True        # the heads approved by hand (lily_heads.py) in place of the generated ones
FACE = None            # optional function(state, mouth) -> Canvas that replaces the head (lily_faces.py uses it to export expressions)


def draw_head(k, eyes="E1", iris="I4", state="open", mouth="smile"):
    """The front head. The user's own drawing (rows 0 to 27 of the template: crown to chin) is the open-eyed, smiling head; for
    other expressions the eye and mouth areas come from the generated head, which has the same eye and mouth positions."""
    if FACE is not None:
        return FACE(state, mouth)
    old = draw_head_drawn(k, eyes, iris, state, mouth)
    if APPROVED and k == HEAD_SCALE and iris == "I4":
        import lily_heads
        plain = draw_head_drawn(k, "E1", iris, "open", "smile").px
        bare = draw_head_drawn(k, "none", iris, state, mouth).px
        mute = draw_head_drawn(k, eyes, iris, state, "none").px
        old.px[:] = lily_heads.front(plain, old.px, bare, state, eyes, mute)
        return old
    if not USE_TEMPLATE or not os.path.exists(HEAD_TEMPLATE):
        return old
    art = np.array(Image.open(HEAD_TEMPLATE).convert("RGBA"))
    cv = Canvas()
    x0, y0 = HEAD_AT
    cv.px[y0:y0 + 28, x0:x0 + art.shape[1]] = art[:28]
    if state != "open":
        cv.px[y0 + 6:y0 + 19, x0 + 9:x0 + 37] = old.px[y0 + 6:y0 + 19, x0 + 9:x0 + 37]      # both eyes
    if mouth != "smile":
        cv.px[y0 + 19:y0 + 28, x0 + 9:x0 + 37] = old.px[y0 + 19:y0 + 28, x0 + 9:x0 + 37]    # the mouth
    return cv


CROWN_Y, HORN_TIP, HORN_R = 14.5, (27.0, 13.5), 4.2     # crown height and the horn (tip position, radius) on the front head
EYE_POS = 0.1      # eye spacing: added to the head scale
EYE_SCALE = 0.75   # eye size relative to the 1.0 head (position follows the head scale; lashes keep their thickness)
HEAD_SCALE = 0.8   # chosen head size, matched to the side view (eyes keep full size)


FEET_VARIANTS = {"S0": (0.0, False), "S2": (-2.0, False), "S3": (-3.0, False), "SM": (-1.0, True)}


def compose(feet):
    dx, seam = FEET_VARIANTS[feet]
    cv = draw_body("L3", "P1", "A1b", "T2", "C3", dx, seam)
    cv.blit(draw_head(HEAD_SCALE, "E1", "I4"))     # I4: the chosen iris
    return cv.image()


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    imgs = []
    # FINAL base (decisions 2026-12-01): head 1.0, E1 lashes + I4 iris, chest C3, tail T2, arms A1b, waist L3, pouch P1, feet W1 + S2
    for name in ("S2",):
        im = compose(name)
        im.save(os.path.join(out, f"base_{name}.png"))
        imgs.append(im)
    # close-up of the waist and hips, one tile per variant
    box = (8, 78, 64, 112)
    big = [im.crop(box).resize(((box[2] - box[0]) * 8, (box[3] - box[1]) * 8), Image.NEAREST) for im in imgs]
    strip = Image.new("RGBA", (sum(b.width for b in big) + 20 * (len(big) - 1), big[0].height), (70, 72, 82, 255))
    for i, b in enumerate(big):
        strip.alpha_composite(b, (i * (b.width + 20), 0))
    strip.save(os.path.join(out, "waist_variants.png"))
    S = 4
    ref_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Work", "ref2", "ref_body_front.png")
    panels = []
    if os.path.exists(ref_path):
        ref = Image.open(ref_path).convert("RGBA")
        bbox = ref.getchannel("A").getbbox()
        ref = ref.crop(bbox)
        sc = (H * S) / ref.height * 0.88
        panels.append(ref.resize((int(ref.width * sc), int(ref.height * sc)), Image.LANCZOS))
    panels += [im.resize((W * S, H * S), Image.NEAREST) for im in imgs]
    total_w = sum(p.width for p in panels) + 20 * (len(panels) - 1)
    sheet = Image.new("RGBA", (total_w, H * S), (70, 72, 82, 255))
    x = 0
    for p in panels:
        sheet.alpha_composite(p, (x, H * S - p.height if p.height < H * S else 0))
        x += p.width + 20
    sheet.save(os.path.join(out, "compare_x4.png"))
    print("done", sheet.size)

