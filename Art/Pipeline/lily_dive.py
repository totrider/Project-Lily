"""Dumpster diving: Lily seen from behind (dressed by lily_dive_wear.py) and the frames of the dive. The bin is part of the
frames, as the blanket is of the nap, so it needs no window of its own.
Usage: python -I lily_dive.py <out_dir>   -> dive_sheet.png (the back view and every frame, enlarged)

Canvas coordinates are the front view's (72x128, her soles on row GROUND). lily_anim.py pads and drops the frames to the
game's ground row.
  dive_bin   : the bin lands behind her (front view)
  dive_climb : seen from behind, she reaches for the rim and hops
  dive       : bent over the rim, legs and tail kicking, junk flying out (loop)
  dive_up    : her head comes up out of the bin, with a lettuce leaf on it
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_base2 as lb
import lily_wear
import lily_dive_wear as dw
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect, rgb

W, H, CX, SH = lb.W, lb.H, lb.CX, lb.BODY_SHIFT
GROUND = 126                 # the row her front-view soles stand on
RIM = 92                     # the top of the bin's front wall
BIN_L, BIN_R = 10, 61        # the bin's sides

MAT.update({
    "bin": ("6f9c86", "4a7562", "335446", "17291f"),
    "bindark": ("2a3b33", "1d2a24", "141d19", "0b110e"),
    "boot": ("9a7350", "73512f", "4f361f", "27190d"),
    "bone": ("ffffff", "ece7da", "bdb6a4", "5d584c"),
    "peel": ("fff09a", "f2cf3a", "bd9a1c", "665008"),
    "lettuce": ("b6ec7a", "79c043", "4f8c28", "264a10"),
})


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


# ---- the bin ----------------------------------------------------------------------------------------------------------

def bin_back():
    """The open lid and the dark inside: behind her."""
    cv = Canvas()
    cv.paint(poly((BIN_L + 3, RIM - 25), (BIN_R - 3, RIM - 25), (BIN_R, RIM - 3), (BIN_L, RIM - 3)), "bin")
    for y in (RIM - 19, RIM - 12):
        cv.px[line([(BIN_L + 4, y), (BIN_R - 4, y)])] = col("bin", 2)
    cv.paint(rect(BIN_L, RIM - 5, BIN_R, RIM + 2), "bindark", shade=False)
    return cv


def bin_front():
    """The front wall and the rim: in front of whatever is inside."""
    cv = Canvas()
    cv.paint(poly((BIN_L + 1, RIM), (BIN_R - 1, RIM), (BIN_R - 4, GROUND - 3), (BIN_L + 4, GROUND - 3)), "bin")
    for x in (BIN_L + 13, int(CX), BIN_R - 13):      # the ribs
        cv.px[line([(x, RIM + 7), (x, GROUND - 7)], 2)] = col("bin", 2)
    cv.paint(rect(BIN_L - 1, RIM, BIN_R + 1, RIM + 3), "bin")
    for x in (BIN_L + 7, BIN_R - 7):                 # little wheels
        cv.paint(ell(x - 3, GROUND - 4, x + 3, GROUND), "bindark", shade=False)
    return cv


# ---- her, from behind -------------------------------------------------------------------------------------------------

def tail_back(pts, cv):
    """Seen from behind the tail is in front of her: all red, with darker plates along its ridge."""
    path = lb.cubic(*pts, n=30)
    cv.paint(lb.tube(path, 4.8, 0.8), "red")
    for x, y in path[3:-6:4]:
        cv.dots([(int(x), int(y)), (int(x) + 1, int(y))], "patch", 1)
    dw.tail(cv, path)


def head_back(dy=0):
    """The back of her head: the front head's outline and horns, a row of plates down the middle instead of a face."""
    k = lb.HEAD_SCALE

    def X(x):
        return CX + (x - CX) * k

    def Y(y):
        return 70 - (39 - y) * k

    def P(*p):
        return poly(*[(X(x), Y(y)) for x, y in p])

    skull = ell(X(23.5), Y(lb.CROWN_Y), X(47.5), Y(38)) | ell(X(27), Y(29), X(44), Y(39.5))
    left = P((24, 26), (19, 27.5), (25, 31)) | P((25, 33), (22, 35.5), (27, 36.5))
    hpath = [(X(x), Y(y)) for x, y in lb.bez((29.5, 17), (lb.HORN_TIP[0] + 1.5, lb.HORN_TIP[1] + 2), lb.HORN_TIP)]
    horn = lb.tube(hpath, lb.HORN_R * k, 0.7)
    cv = Canvas()
    cv.paint(skull | left | mirror(left) | horn | mirror(horn), "red", rim=3)
    yy = np.mgrid[0:H, 0:W][0]
    for hm in (horn, mirror(horn)):
        cv.px[hm & (yy < Y(15)) & ~grow(~hm)] = col("horn", 2)
    for y, r in ((17.5, 1.6), (22, 2.0), (27, 2.0), (32, 1.6)):      # the crest
        m = P((35.5 - r, y + 1.5), (35.5, y - 2), (35.5 + r, y + 1.5))
        cv.paint(m, "horn", outline=False, shade=False)
    cv.px[:] = np.roll(cv.px, 16 + 39 - 70 + dy, axis=0)
    dw.head(cv, dy)
    return cv


def arm_pose(reach):
    """0 = arms at her sides, 1 = hands up and out, for the rim."""
    base = lb.ARM_POSES["A1b"]
    out = {}
    for side in ("L", "R"):
        b = base[side]
        to = dict(c1=(19.0, 46.0), c2=(12.0, 50.0), wrist=(10.0, 54.0))
        out[side] = dict(b, curl=b["curl"] * (1 - reach),
                         **{k: tuple(b[k][i] + (to[k][i] - b[k][i]) * reach for i in range(2)) for k in to})
    return out


def body_back(reach=0.0, head_dy=0, tail_sway=0.0, lift=0, arms=None, legs=None, tail_pts=None):
    """Her whole figure from behind. It is the front silhouette turned round: the pouch hangs on her right hip, which is now
    on the viewer's right, and the tail swings out to the viewer's left.
    arms, legs, tail_pts: poses of their own (lily_climb.py); a leg is (its mask, its foot), the right one's as if it were the left."""
    cv = Canvas()
    poses = arms or arm_pose(reach)
    arm_l = lb.arm_parts(**poses["L"])
    arm_r = lb.arm_parts(**poses["R"])
    ys = np.arange(80, 105)
    hw = np.interp(ys, [80, 88, 94, 98, 101, 104], [7.2, 6.4, 5.2, 4.7, 2.9, 3.3])
    cx = np.interp(ys, [80, 96, 104], [28.8, 29.2, 27.5])
    leg = poly(*([(c - w, y) for c, w, y in zip(cx, hw, ys)] + [(c + w, y) for c, w, y in zip(cx[::-1], hw[::-1], ys[::-1])]))
    heel = ell(23, 101, 32, 108) | ell(22, 104, 27, 109) | ell(28, 104, 33, 109)
    u = lb.lift_rows(leg | heel, 98, lift)
    ul, ur = (legs[0][0], legs[1][0]) if legs else (u, u)
    feet = [legs[0][1], (71 - legs[1][1][0], legs[1][1][1])] if legs else None
    torso = lb.profile_poly([(43, 5.5), (45, 11), (52, 11.8), (56, 11), (63, 6.6), (70, 12), (75, 15.5), (82, 14.5)])
    cv.paint(torso | ul | mirror(ur) | arm_l["mask"] | mirror(arm_r["mask"]), "red", rim=2)
    for x in (35, 36):                               # the spine, and the crease between her thighs
        cv.px[47:68:4, x] = col("patch", 1)
        cv.px[83:93, x] = col("red", 2 if x == 35 else 3)
    for m in (poly((23, 85), (26, 84), (27, 88), (24, 89)), poly((45, 91), (47, 90), (48, 94), (46, 94))):
        cv.paint(m, "patch", outline=False, shade=False)
    for fx, fy in feet or ():
        cv.dots([(int(fx + dx), int(fy + 5)) for dx in (-3, 0, 3)], "claw", 1)
    for x in () if feet else (25, 28, 31):           # the tips of her claws show past her heels
        cv.dots([(x, 109 - lift), (71 - x, 109 - lift)], "claw", 1)
    # clothes: the bandeau's back with the harness straps, the belt and the back cloth
    if not dw.top(cv, torso) and lily_wear.TOP:
        cv.paint(rect(24, 53, 47, 57) & torso, "teal", outline=False)
        for a, b in (((27, 45), (44, 58)), ((44, 45), (27, 58))):
            cv.px[line([a, b])] = col("leather", 3)
        cv.paint(ell(34, 50, 37, 53), "mustard", shade=False)
    if not dw.hips(cv, torso) and lily_wear.BOTTOM:
        cv.paint(line([(20, 68), (28, 73), (35.5, 74), (43, 73), (51, 68)], 4), "leather", clip=torso)
        cv.paint(poly((29, 75), (42, 75), (44, 88), (35.5, 92), (27, 88)), "teal")
        cv.px[line([(27, 88), (35, 92), (44, 88)])] = col("mustard", 1)
    if lily_wear.POUCH:
        P = Canvas()
        lb.paint_pouch(P, "P1")
        cv.blit(P, mirrored=True)
    cv.paint(rect(32, 38, 39, 45), "red", outline=False)
    hands = np.zeros((H, W), dtype=bool)
    for side, m in (("L", arm_l["mask"]), ("R", arm_r["mask"])):
        wx, wy = poses[side]["wrist"]
        near = m & ell(wx - 5, wy - 4, wx + 5, wy + 7)
        hands |= near if side == "L" else mirror(near)
    yy_ = np.mgrid[0:H, 0:W][0]
    dw.body(cv, {"hands": hands, "shins": np.logical_or.reduce([m & (yy_ >= top) for m, top in ((ul, feet[0][1] - 13 if feet else 90 - lift), (mirror(ur), feet[1][1] - 13 if feet else 90 - lift))]),
                 "torso": torso, "arms": arm_l["mask"] | mirror(arm_r["mask"]), "legs": ul | mirror(ur)})
    before = cv.px.copy()
    tail_back(tail_pts or ((35.5, 75), (30, 90), (16 + tail_sway, 100), (10 + tail_sway * 1.5, 88 - abs(tail_sway))), cv)
    dw.over_tail(cv, {"tail": (cv.px != before).any(-1)})
    cv.px[:] = np.roll(cv.px, SH, axis=0)
    cv.blit(head_back(head_dy))
    return cv


# ---- bent over the rim ------------------------------------------------------------------------------------------------

def legs_over(t):
    """Head and chest down in the bin, hips on the rim, her legs dangling on this side of it and her tail waving. Her feet
    are off the ground. t = 0..1 round one kick of each leg."""
    cv = Canvas()
    a = 2 * math.pi * t
    hips = lb.profile_poly([(RIM - 9, 8), (RIM - 6, 13), (RIM, 16), (RIM + 6, 14)])
    legs = []
    for side, phase in ((-1, 0.0), (1, math.pi)):
        k = max(0.0, math.sin(a + phase))                                   # this leg kicking: the foot comes up and out
        knee = (CX + side * (8 + 2 * k), RIM + 13 - 3 * k)
        foot = (CX + side * (8 + 7 * k), RIM + 24 - 12 * k)
        thigh = lb.tube(lb.bez((CX + side * 8, RIM + 1), (CX + side * 9.5, RIM + 9), knee), 7.0, 4.4)
        shin = lb.tube(lb.bez(knee, ((knee[0] + foot[0]) / 2, (knee[1] + foot[1]) / 2), foot), 4.0, 2.4)
        heel = ell(foot[0] - 4.5, foot[1] - 3, foot[0] + 4.5, foot[1] + 4)
        legs.append((thigh | shin | heel, foot))
    cv.paint(hips | legs[0][0] | legs[1][0], "red", rim=2)
    for _, (fx, fy) in legs:
        for dx in (-3, 0, 3):
            cv.dots([(int(fx + dx), int(fy + 5))], "claw", 1)
    cv.px[RIM + 1:RIM + 11, int(CX)] = col("red", 2)                        # the crease between her thighs
    cv.px[RIM + 1:RIM + 11, int(CX) + 1] = col("red", 3)
    if not dw.hips_bent(cv, hips, RIM) and lily_wear.BOTTOM:
        cv.paint(line([(CX - 16, RIM - 5), (CX, RIM - 2), (CX + 16, RIM - 5)], 4), "leather", clip=hips)
        cv.paint(poly((CX - 7, RIM - 1), (CX + 7, RIM - 1), (CX + 9, RIM + 10), (CX, RIM + 14), (CX - 9, RIM + 10)), "teal")
        cv.px[line([(CX - 9, RIM + 10), (CX, RIM + 14), (CX + 9, RIM + 10)])] = col("mustard", 1)
    dw.bent(cv, {"rim": RIM, "shins": (legs[0][0] | legs[1][0]) & (np.mgrid[0:H, 0:W][0] >= RIM + 13),
                 "hips": hips | legs[0][0] | legs[1][0]})
    s = math.sin(a)
    before = cv.px.copy()
    if dw.holds_tail():                     # under a cloak: it hangs down, its tip out below the hem
        tail_back(((CX, RIM - 2), (CX, RIM + 8), (CX + 3 * s, RIM + 19), (CX + 9 * s, RIM + 25)), cv)
    else:
        tail_back(((CX, RIM - 3), (CX - 4, RIM - 26), (CX - 20 + 5 * s, RIM - 30), (CX - 24 + 9 * s, RIM - 18 - 3 * abs(s))), cv)
    dw.over_tail(cv, {"rim": RIM, "sway": s, "tail": (cv.px != before).any(-1)})
    return cv


# ---- the junk ---------------------------------------------------------------------------------------------------------

def junk(kind):
    cv = Canvas()
    x, y = 30, 60
    if kind == "boot":
        cv.paint(rect(x, y, x + 5, y + 8) | rect(x, y + 6, x + 10, y + 10), "boot")
        cv.px[y + 10, x:x + 11] = col("boot", 3)
    elif kind == "fish":
        cv.paint(line([(x, y + 4), (x + 11, y + 4)]), "bone", shade=False)
        for i in (3, 6, 9):
            cv.px[y + 1:y + 8, x + i] = col("bone", 1)
        cv.paint(poly((x - 3, y + 1), (x + 1, y + 4), (x - 3, y + 7)), "bone")
        cv.paint(ell(x + 10, y + 2, x + 15, y + 7), "bone")
    else:
        cv.paint(poly((x + 5, y), (x + 8, y + 3), (x + 12, y + 10), (x + 7, y + 6), (x + 5, y + 11), (x + 4, y + 6), (x, y + 9), (x + 3, y + 3)), "peel")
    box = np.nonzero(cv.px[..., 3])
    return Image.fromarray(cv.px[box[0].min():box[0].max() + 1, box[1].min():box[1].max() + 1], "RGBA")


# kind, the step it leaves the bin at, where it lands across
THROWS = (("boot", 1, 1), ("fish", 6, -1), ("peel", 11, 1))
DIVE_STEPS, FLIGHT = 16, 7


def thrown(img, step):
    """Junk in the air at this step: an arc up out of the bin and down beside it, turning a quarter at a time."""
    for kind, start, side in THROWS:
        i = (step - start) % DIVE_STEPS
        if i >= FLIGHT:
            continue
        u = (i + 0.5) / FLIGHT
        x = CX + side * (8 + 22 * u)
        y = RIM - 4 - 46 * math.sin(math.pi * u * 0.85) + 14 * u * u
        im = junk(kind).rotate(side * -90 * i, expand=True)
        left = min(max(int(x - im.width / 2), 3), W - 3 - im.width)      # inside the box her other frames are cut to
        img.alpha_composite(im, (left, max(0, int(y - im.height / 2))))


# ---- frames -----------------------------------------------------------------------------------------------------------

def stack(*layers):
    cv = Canvas()
    for layer in layers:
        cv.blit(layer)
    return cv.image()


def moved(cv, dx=0, dy=0):
    out = Canvas()
    out.px[:] = np.roll(cv.px, (dy, dx), axis=(0, 1))
    if dy < 0:
        out.px[dy:] = 0
    elif dy > 0:
        out.px[:dy] = 0
    return out


def clipped(cv, below):
    out = Canvas()
    out.px[:] = cv.px
    out.px[below:] = 0
    return out


def front_figure(head_dy=0, state="open", **body):
    """Her own front view (wearing whatever lily_outfits has switched on)."""
    cv = lb.draw_body(**body)
    head = lb.draw_head(lb.HEAD_SCALE, "E1", "I4", state, "smile")
    head.px[:] = np.roll(head.px, head_dy, axis=0)
    cv.blit(head)
    return cv


def bin_frames():
    whole = Canvas()
    whole.blit(bin_back())
    whole.blit(bin_front())
    out = [stack(moved(whole, dy=-d), front_figure(head_dy=hd, state=st)) for d, hd, st in ((30, 0, "open"), (12, 0, "open"))]
    out.append(stack(whole, front_figure(head_dy=2, state="wide")))     # it lands: a start
    out.append(stack(whole, front_figure(state="wide")))
    return out


def climb_frames():
    steps = ((0.0, 0, 0), (0.6, 0, 0), (1.0, 1, 0), (1.0, 2, 0), (1.0, -1, 6), (1.0, 1, 9))    # (a low hop: the tallest hat must stay in the frame)     # reach, head, height
    return [stack(bin_back(), bin_front(), moved(body_back(r, hd, lift=4 if up else 0), dy=-up)) for r, hd, up in steps]


def dive_frames():
    out = []
    for i in range(DIVE_STEPS):
        img = stack(bin_back(), bin_front(), legs_over((i % 8) / 8))
        thrown(img, i)
        out.append(img)
    return out


def leaf():
    cv = Canvas()
    cv.paint(poly((25, 33), (30, 28), (36, 30), (42, 28), (46, 34), (40, 36), (35, 34), (30, 37)), "lettuce")
    cv.px[line([(29, 34), (35, 31), (43, 32)])] = col("lettuce", 2)
    return cv


def hands():
    """Her hands over the rim."""
    cv = Canvas()
    for side in (-1, 1):
        x = CX + side * 14
        cv.paint(ell(x - 4, RIM - 3, x + 4, RIM + 3), "red")
        for dx in (-2, 0, 2):
            cv.dots([(int(x + dx), RIM + 4), (int(x + dx), RIM + 5)], "claw", 1)
    return cv


def up_frames():
    out = []
    for rise, state in ((44, "closed"), (30, "closed"), (19, "closed"), (22, "half"), (22, "open"), (22, "open")):
        layers = [bin_back(), clipped(moved(_with_leaf(state), dy=rise), RIM), bin_front()]
        out.append(stack(*(layers + ([hands()] if rise < 30 else []))))
    return out


def _with_leaf(state):
    fig = front_figure(state=state)
    fig.blit(leaf())
    return fig


def all_sets():
    return {"dive_bin": bin_frames(), "dive_climb": climb_frames(), "dive": dive_frames(), "dive_up": up_frames()}


# animations.json entries
CONFIG = {
    "dive_bin": {"fps": 12, "loop": False},
    "dive_climb": {"fps": 8, "loop": False, "durations": [1.6, 1.2, 1.2, 1.6, 1.0, 1.0]},
    "dive": {"fps": 10, "loop": True},
    "dive_up": {"fps": 10, "loop": False, "durations": [1.0, 1.0, 1.0, 2.0, 1.0, 4.0]},
}


if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    rows = [[stack(body_back(0.0)), stack(body_back(1.0)), stack(front_figure())]] + list(all_sets().values())
    S, cols = 3, max(len(r) for r in rows)
    sheet = Image.new("RGBA", (W * S * 8, H * S * sum((len(r) + 7) // 8 for r in rows)), (70, 72, 82, 255))
    y = 0
    for r in rows:
        for i, im in enumerate(r):
            sheet.alpha_composite(im.resize((W * S, H * S), Image.NEAREST), ((i % 8) * W * S, y + (i // 8) * H * S))
        y += ((len(r) + 7) // 8) * H * S
    sheet.save(os.path.join(out_dir, "dive_sheet.png"))
    print("sheet", sheet.size)
