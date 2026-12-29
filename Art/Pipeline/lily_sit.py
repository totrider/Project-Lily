"""Sitting poses (front view): she sits on the top edge of a window with her legs dangling down its front.
Built from the front-view body of lily_base2 with its standing legs replaced; same canvas (72x128) and landmark rows.
Usage: python lily_sit.py <out.png> [scale]   (static preview of both variants with the window edge drawn in)

Variants: A = arms straight down, hands on the edge beside the hips; B = hands on the edge in front, between the thighs.
SEAT_ROW is the row of the window's top edge (final coordinates): her bottom rests on it; the legs hang below it.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_base2 as lb
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rgb, shift

SEAT_ROW = 99                     # design row 83 + BODY_SHIFT: where the hips' underside sits on the window's top edge
DESIGN_SEAT = SEAT_ROW - lb.BODY_SHIFT

# arms: left-side coordinates (the right arm is mirrored and differs slightly, as in the standing pose)
ARMS = {
    "A": dict(  # straight down the sides, wrists bent so the hands rest flat on the edge beside the hips
        L=dict(c1=(21.4, 55.0), c2=(16.6, 68.0), wrist=(16.4, 78.4), curl=0.0, hs=0.15, claw_len=0),
        R=dict(c1=(21.0, 54.5), c2=(16.0, 67.5), wrist=(16.2, 78.4), curl=0.0, hs=0.15, claw_len=0)),
    "B": dict(  # the arms angle in, the hands grip the edge in front, between her thighs
        L=dict(c1=(22.0, 55.5), c2=(25.0, 70.0), wrist=(29.4, 79.4), curl=0.0, hs=0.15, claw_len=0),
        R=dict(c1=(21.6, 55.0), c2=(24.6, 69.5), wrist=(29.4, 79.4), curl=0.0, hs=0.15, claw_len=0)),
}

PAD_X = {"A": 15.8, "B": 30.0}   # centre column of the flat hand on the edge (left side; the right is mirrored)

# the tail lies along the top edge to her left (the viewer's right) and flicks up at the tip
TAIL = ((40, 78), (50, 79.5), (58, 79), (64, 72))


def _shifted(cv, dy):
    out = Canvas()
    out.px[:] = 0
    out.px[:out.px.shape[0] + dy] = cv.px[-dy:]
    return out


def _side(variant, sw):
    """One leg (the viewer's left one) with its hand pad. `sw` swings the lower leg (-1..1: toward the other leg / away)."""
    hip = (29.5, 78.0)
    knee = (21.5 - 0.4 * sw, 87.0)
    DY = -6 - (1 if sw > 0.6 else 0)                              # the feet hang free: lifted off the standing ground row
    ankle = (24.0 + 1.6 * sw, 99.0 + DY)
    thigh = lb.tube(lb.bez(hip, (26.0, 81.0), knee, 10), 7.2, 6.4)
    shin = lb.tube(lb.bez(knee, (21.0 + 0.8 * sw, 92.0), ankle, 10), 6.0, 3.2)
    dx = ankle[0] - 29.5
    f_union, f_details, cuts = lb.foot_parts(np.zeros_like(thigh), dx)
    f_union = shift(f_union, 0, DY)
    union = thigh | shin | f_union
    cuts = [(b + DY, c) for b, c in cuts]
    hx = PAD_X[variant]
    seat = DESIGN_SEAT
    pad = ell(hx - 4.2, seat - 2.6, hx + 4.2, seat + 0.4)         # a flat slab: the back of the hand, fingers toward us
    claws = [(int(round(hx + o)), seat + 1) for o in (-2.5, 0.0, 2.5)]
    behind = variant == "A"                                       # beside the hips the hands are behind the thighs

    def paint(TL):
        F = Canvas()
        f_details(F)
        TL.px[:] = _shifted(F, DY).px
        for tile in (((25, 80.5), (28, 79.5), (29, 83.5), (26, 84.5)), ((22, 89.5), (24.5, 89), (25, 92.5), (22.5, 93))):
            TL.paint(poly(*tile), "patch", outline=False, shade=False)
        TL.px[~union] = 0                                         # patches only where the leg is
        red = lambda i: (*rgb(MAT["red"][i]), 255)
        rows = np.arange(thigh.shape[0])[:, None]
        cols = np.arange(thigh.shape[1])[None, :]
        edge_out = thigh & ~shift(thigh, 2, 0)                    # the outer side of the thigh turns away: shade
        under = thigh & ~shift(thigh, 0, -2) & (rows > 80)        # the underside, where it meets the shin
        arm_shadow = thigh & (rows < 85) & (cols < 20)            # the arm's shadow on the thigh
        TL.px[edge_out | under | arm_shadow] = red(2)
        TL.px[ell(20.2 - 0.4 * sw, 84.6, 23.4 - 0.4 * sw, 87.2) & thigh & ~under] = red(0)        # knee highlight
        TL.px[ell(24.6, 79.6, 28.4, 82.4) & thigh & ~under & ~edge_out] = red(0)   # lit top of the thigh
        vis = pad & ~thigh if behind else pad                     # the hand: back of the hand lit, claws hooking over the edge
        TL.px[vis] = red(1)
        TL.px[vis & (rows <= seat - 2)] = red(0)
        TL.px[vis & ~shift(vis, 0, -1)] = red(2)
        for x, y in claws:
            if not (behind and thigh[y, x]):
                TL.px[y, x] = (*rgb(MAT["claw"][1]), 255)
        if behind:                                                # the thigh overlaps the hand: outline that edge
            TL.px[thigh & grow(vis)] = red(3)
        else:                                                     # the hand lies over the legs/loincloth: outline all round
            TL.px[grow(pad) & ~pad] = red(3)

    pm = pad.copy()
    for x, y in claws:
        pm[y, x] = True
    return dict(union=union | pm, paint=paint, cuts=cuts,
                hand=pm & ~thigh if behind else grow(pm))     # what shows of the hand; behind, the thigh hides it


def legs(variant="A", sw_l=0.0, sw_r=0.0):
    """Both legs, in design coordinates: a short thigh forward over the edge (foreshortened), the knee, a shin hanging down,
    then the standing foot of lily_base2 (shin end, foot, three nails) moved out to sit under the ankle.
    The hands are flat pads resting on the edge (palm down, seen edge-on, claws hooking over the front)."""
    sl, sr = _side(variant, sw_l), _side(variant, sw_r)

    def paint_details(cv):
        TL, TR = Canvas(), Canvas()
        sl["paint"](TL)
        sr["paint"](TR)
        cv.blit(TL)
        cv.blit(TR, mirrored=True)
        if variant == "B":                                        # arms in front: outline them where they cross the body
            dark = (*rgb(MAT["red"][3]), 255)
            for side, flip in (("L", False), ("R", True)):
                arm = lb.arm_parts(**ARMS[variant][side])["mask"]
                ring = grow(arm) & ~arm
                ring[:58] = False                                 # leave the shoulder joint alone
                ring = mirror(ring) if flip else ring
                keep = cv.px[..., 3] > 0
                cv.px[ring & keep & ~(cv.px[..., :3] == np.array(rgb(MAT["cream"][1]))).all(-1)] = dark
        for s, flip in ((sl, False), (sr, True)):
            for bottom, cols_ in s["cuts"]:                       # trim what sits under each nail tip
                for x in cols_:
                    cv.px[bottom + 1:, 71 - x if flip else x, 3] = 0

    return dict(mask=sl["union"] | mirror(sr["union"]), details=paint_details, hands=sl["hand"] | mirror(sr["hand"]))


def draw(variant="A", state="open", mouth="smile", sw_l=0.0, sw_r=0.0, tail_pts=TAIL):
    cv = lb.draw_body(loin="L3", pouch="P1", chest="C3", arm_pose=ARMS[variant], tail_pts=tail_pts,
                      legs_override=lambda: legs(variant, sw_l, sw_r), hands_front=(variant == "B"),
                      arms_front_from=(66 if variant == "B" else None))
    head = lb.draw_head(lb.HEAD_SCALE, "E1", "I4", state, mouth)
    cv.blit(head)
    return cv


PAD = 16   # same side padding as lily_anim.frame (asserted there)


def move(arr, dy):
    """Shift an RGBA array down by dy rows (negative = up); rows moved off the canvas are lost, new rows are empty."""
    out = np.zeros_like(arr)
    if dy >= 0:
        out[dy:] = arr[:arr.shape[0] - dy] if dy else arr
    else:
        out[:dy] = arr[-dy:]
    return out


def image(variant, dy=0, head_dy=0, head_dx=0, state="open", sw_l=0.0, sw_r=0.0, tail_pts=TAIL):
    """One sitting frame (PIL RGBA, padded on both sides), moved down by dy rows (the caller bakes the seat onto the ground row)."""
    cv = lb.draw_body(loin="L3", pouch="P1", chest="C3", arm_pose=ARMS[variant], tail_pts=tail_pts,
                      legs_override=lambda: legs(variant, sw_l, sw_r), hands_front=(variant == "B"),
                      arms_front_from=(66 if variant == "B" else None))
    head = lb.draw_head(lb.HEAD_SCALE, "E1", "I4", state, "smile")
    head.px[:] = np.roll(head.px, (head_dy, head_dx), axis=(0, 1))
    cv.blit(head)
    arr = np.pad(cv.px, ((0, 32), (PAD, PAD), (0, 0)))         # room below for the legs once the seat is on the ground row
    return Image.fromarray(move(arr, dy), "RGBA")


def idle_loop(variant, bake, state="open"):
    """Sitting idle (16 frames, about 2.7 s at 6 fps): the lower legs swing slowly in turns, she breathes, her head sways a
    little and the tail tip flicks. B holds the edge, so its legs swing less."""
    amp = 0.9 if variant == "A" else 0.7
    out = []
    for f in range(16):
        p = 2 * math.pi * f / 16
        tail = ((40, 78), (50, 79.5), (58, 79), (64 + 1.5 * math.cos(p), 72 + 2.0 * math.sin(p)))
        out.append(image(variant, dy=bake, head_dy=[0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0][f],
                         head_dx=int(round(0.6 * math.sin(p))), state=state,
                         sw_l=amp * math.sin(p), sw_r=-amp * math.sin(p), tail_pts=tail))
    return out


def sit_down(variant, bake, standing, standing_hop):
    """Sitting down (play it backwards to stand up): she crouches, hops up and back, lands on the edge and settles.
    `standing` is a standing frame (PIL), `standing_hop` a crouched/up-stretched standing frame already lifted off the ground."""
    return [standing, standing_hop,
            image(variant, dy=bake - 14, sw_l=0.9, sw_r=0.9),
            image(variant, dy=bake - 8, sw_l=0.6, sw_r=0.6, head_dy=1),
            image(variant, dy=bake - 2, sw_l=0.2, sw_r=0.2),
            idle_loop(variant, bake)[0]]


SIT_DOWN_DURATIONS = [1.5, 1.0, 1.0, 1.0, 1.2, 1.6]

if __name__ == "__main__":
    out = sys.argv[1]
    S = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    top = 24
    cells = []
    for v in ("A", "B"):
        a = draw(v).px
        im = Image.fromarray(a, "RGBA").crop((0, top, 72, 128))
        cells.append(im)
    W = 72 * S
    sheet = Image.new("RGBA", (W * len(cells), (128 - top) * S), (150, 190, 225, 255))
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(cells):
        x0 = i * W
        # the window: its top edge is the seat line; everything below it is the window's front face
        d.rectangle([x0, (SEAT_ROW - top) * S, x0 + W, (128 - top) * S], fill=(70, 78, 96, 255))
        d.line([x0, (SEAT_ROW - top) * S, x0 + W, (SEAT_ROW - top) * S], fill=(200, 205, 220, 255), width=3)
        sheet.alpha_composite(im.resize((W, im.height * S), Image.NEAREST), (x0, 0))
    sheet.save(out)
