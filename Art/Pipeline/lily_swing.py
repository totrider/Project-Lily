"""Lily swinging a two-handed tool, side view (she faces left; the game mirrors it). Like the bow, NOT pre-drawn poses: the body
is a few still frames without arms (upright, half crouched, crouched), and the game (src/Body/SwingRig.cs) turns the bow's arm
parts and one tool picture at run time. A swing is data: key poses of where the hand at the haft's end is, the tool's angle and
how far along the haft the other hand holds it. The strike pose is solved here so the tool's strike point lands exactly on the
ground row. Another tool = another picture with a grip and a strike point in tools(); its swing is solved the same way.
Usage: python -I lily_swing.py <out_dir>   -> strip.png (the key poses, for checking) and the tool pictures
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_bow as lbow
import lily_side as ls
import side_lighting as sl

# The body stills. 0-2 = upright, half crouched, crouched (feet together: the pickaxe uses these). 3-6 are for weapons, with the
# feet apart: 3 planted (a fighting stance), 4 lunge (front foot far out, weight forward), 5 leaning back (wound up),
# 6 deep crouch (a heavy landing).
CROUCH = [0, 5, 10, 3, 5, 2, 11, 11]            # how far the hips and everything above them are lowered (the knees bend)
LEAN = [-1.0, 1.0, 2.5, 0.5, 3.5, -3.0, 3.0, 0.5]   # how far the shoulders lean forward
FEET = [None, None, None,                   # ((near toe dx, foot angle), (far toe dx, foot angle)); None = standing as usual
        ((-5.0, 52.0), (7.0, 60.0)), ((-10.0, 50.0), (11.0, 74.0)), ((-2.0, 54.0), (9.0, 52.0)), ((-4.0, 50.0), (8.0, 62.0)),
        ((-13.0, 50.0), (-8.0, 54.0))]           # 7: sitting (fishing): hips low, shins forward
ARM_U, ARM_F, HAND = ls.ARM_UPPER, ls.ARM_FORE, lbow.HAND
GROUND = ls.GROUND + 1         # the row under her soles' outline (lily_anim passes the real one)

def tools():
    """Each tool: picture (haft along a row, head at the left), where the end hand grips it, and its tip: the one marked point
    that strikes. Never the picture's edge: a funky head may be drawn beyond its tip. The game fits the swing to it (SwingRig.Fitted).
    lily_finds is only imported here: the clothes draws need the body stills alone, and editing a find must not redraw them."""
    import lily_finds as lf
    return {"pickaxe": dict(image=lambda: lf.pickaxe(lf.CHOSEN), grip=(lf.GRIP_NEAR[0] + 0.5, lf.GRIP_NEAR[1] + 0.5),
                            strike=(lf.STRIKE[0] + 0.5, lf.STRIKE[1] + 0.5))}


def body_frame(i, pouch):
    """Still body i without arms, lit like the walk. The side-view generator can bend the legs (hips lowered) but not move the
    torso and head with them, so a crouch is two drawings joined at the hips: the standing upper body moved down, over the
    legs of a drawing with lowered hips."""
    ls.POUCH = pouch
    ls.use_variant("U6")
    c = CROUCH[i]
    # the tail is one shape across the join: its root drops with the hips, its tip stays off the ground and lifts a
    # little as a counterweight (not outward: the canvas ends there). Both drawings get the same tail (the upper one is moved down by c afterwards, so it is drawn c higher).
    tail = (-0.45 * c, -0.12 * c, float(c))
    feet = dict(feet=FEET[i]) if FEET[i] else {}
    up = ls.draw_side(None, False, dict(no_arms=True, lean=LEAN[i], tail=(*tail, -float(c)), **feet))
    px, masks = up.px.copy(), {k: v.copy() for k, v in ls.LAST.items() if isinstance(v, np.ndarray)}
    if c:
        low = ls.draw_side(None, False, dict(no_arms=True, lean=LEAN[i], bob=float(c), tail=(*tail, 0.0), **feet))
        cut = 97 + c

        def join(a, b):
            out = b.copy()
            out[:cut] = 0
            out[c:cut] = a[:cut - c]
            return out
        px = join(px, low.px)
        masks = {k: join(v, ls.LAST[k]) for k, v in masks.items()}
    return sl.light_pass(px, masks, **sl.VARIANTS["L1 front-like"])


def shoulder(i):
    """The near shoulder of body frame i, canvas pixels (the far one is half a pixel lower and right)."""
    ls.use_variant("U6")
    return (ls.CX - 0.5 - 0.6 * LEAN[i], ls.TORSO_TOP + 4.0 + CROUCH[i])


def rot(v, a):
    """Turns v by a radians, clockwise on the screen (as Godot does)."""
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


STRIKE_ANGLE = -38.0       # the tool's angle as it bites: flat enough that the point, not the head's belly, is lowest


def strike_grip(tool, i, forward, ground):
    """Where the end hand must be for the strike point to sit on the ground row at STRIKE_ANGLE, `forward` px in front of
    the shoulder of body frame i; fails if her arm cannot reach it."""
    v = rot((tool["strike"][0] - tool["grip"][0], tool["strike"][1] - tool["grip"][1]), math.radians(STRIKE_ANGLE))
    s = shoulder(i)
    g = (round(s[0] - forward, 1), round(ground + 0.5 - v[1], 1))
    reach = math.hypot(g[0] - s[0], g[1] - s[1])
    assert reach <= ARM_U + ARM_F + HAND - 0.8, f"her hand cannot get that low (needs {reach:.1f} px of arm)"
    return g


def swings(ground=GROUND):
    """Every swing, canvas pixels: the pose she carries the tool in ('ready') and the keys of one swing, which then repeats."""
    def at(i, dx, dy):
        s = shoulder(i)
        return (round(s[0] + dx, 1), round(s[1] + dy, 1))

    tool = tools()["pickaxe"]
    hit = strike_grip(tool, 2, 8.0, ground)
    a_hit = STRIKE_ANGLE

    def key(i, grip, angle, slide, seconds, ease="linear", hit=False):
        return dict(frame=i, grip=list(grip), angle=angle, slide=slide, seconds=seconds, ease=ease, hit=hit)

    return {"dig": dict(
        tool="pickaxe",
        ready=dict(frame=0, grip=list(at(0, -6, 7)), angle=150.0, slide=13.0),        # over her shoulder
        keys=[
            key(1, at(1, -12, 3), 40.0, 9.0, 0.16),                                    # lifts it in front of her
            key(0, at(0, 3, -12), 112.0, 9.0, 0.22, "out"),                            # up over her head
            key(0, at(0, 3, -12), 114.0, 9.0, 0.08),                                   # a breath at the top
            key(1, at(1, -15, -2), 20.0, 7.0, 0.07, "in"),                             # down: arms out in front
            key(2, hit, a_hit, 3.0, 0.05, hit=True),                                   # the point bites the ground
            key(2, (hit[0] + 1, hit[1] - 3), a_hit + 8, 3.0, 0.07, "out"),             # and jumps back a little
        ])}


def rig(ground=GROUND, off=(0.0, 0.0)):
    """The numbers the game needs (animations.json "swing_rig"); off = canvas pixels to frame pixels."""
    def pt(p):
        return [round(p[0] + off[0], 1), round(p[1] + off[1], 1)]

    sw = swings(ground)
    for s in sw.values():
        s["ready"]["grip"] = pt(s["ready"]["grip"])
        for k in s["keys"]:
            k["grip"] = pt(k["grip"])
    return dict(
        shoulders=[pt(shoulder(i)) for i in range(len(CROUCH))], far_shoulder=[0.5, 0.5],
        upper=ARM_U, fore=ARM_F, hand=HAND, ground=ground + off[1],
        tools={n: dict(file=f"swingtool_{n}_00.png", grip=list(t["grip"]), strike=list(t["strike"])) for n, t in tools().items()},
        swings=sw)


def write_parts(out_dir):
    for n, t in tools().items():
        Image.fromarray(t["image"](), "RGBA").save(os.path.join(out_dir, f"swingtool_{n}_00.png"))


# ---- the same placement the game does, for the check strip --------------------------------------------------------------------

def two_bone(shoulder_, target):
    """Elbow and the angles of upper arm and forearm (parts drawn hanging down). The elbow always bends the same way."""
    lu, lf_ = ARM_U, ARM_F + HAND
    dx, dy = target[0] - shoulder_[0], target[1] - shoulder_[1]
    d0 = math.hypot(dx, dy)
    d = min(max(d0, 3.0), lu + lf_ - 0.3)
    ux, uy = (dx / d0, dy / d0) if d0 > 0.001 else (-1.0, 0.0)
    a = (d * d + lu * lu - lf_ * lf_) / (2 * d)
    h = math.sqrt(max(lu * lu - a * a, 0.0))
    el = (shoulder_[0] + ux * a + uy * h, shoulder_[1] + uy * a - ux * h)
    wr = (shoulder_[0] + ux * d, shoulder_[1] + uy * d)
    return el, math.atan2(-(el[0] - shoulder_[0]), el[1] - shoulder_[1]), math.atan2(-(wr[0] - el[0]), wr[1] - el[1])


def place(dst, src, pivot, at, angle):
    """Lays src over dst, turned by angle about its pivot, the pivot landing on `at` (nearest pixel, as the game shows it)."""
    h, w = dst.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    dx, dy = xs + 0.5 - at[0], ys + 0.5 - at[1]
    c, s = math.cos(angle), math.sin(angle)
    sx = np.floor(pivot[0] + dx * c + dy * s).astype(int)
    sy = np.floor(pivot[1] - dx * s + dy * c).astype(int)
    ok = (sx >= 0) & (sx < src.shape[1]) & (sy >= 0) & (sy < src.shape[0])
    m = np.zeros((h, w), dtype=bool)
    m[ok] = src[sy[ok], sx[ok], 3] > 0
    dst[m] = src[sy[m], sx[m]]


def pose_points(tool, pose):
    """(far hand, strike point) of a pose."""
    a = math.radians(pose["angle"])
    g = pose["grip"]
    d = rot((-1.0, 0.0), a)
    v = rot((tool["strike"][0] - tool["grip"][0], tool["strike"][1] - tool["grip"][1]), a)
    return (g[0] + d[0] * pose["slide"], g[1] + d[1] * pose["slide"]), (g[0] + v[0], g[1] + v[1])


def render_pose(pose, tool_name, pouch=False, ox=46, oy=24, size=(190, 170)):
    import lily_finds as lf
    tool = tools()[tool_name]
    out = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    body = body_frame(pose["frame"], pouch)
    s = shoulder(pose["frame"])
    sn, sf = (s[0] + ox, s[1] + oy), (s[0] + 0.5 + ox, s[1] + 0.5 + oy)
    p = dict(pose, grip=(pose["grip"][0] + ox, pose["grip"][1] + oy))
    far_hand, strike = pose_points(tool, p)
    (nu, nup), (nf, nfp) = lbow.arm_parts("red")
    (fu, fup), (ff, ffp) = lbow.arm_parts("red_far")
    el, au, af = two_bone(sf, far_hand)
    place(out, fu, fup, sf, au)
    place(out, ff, ffp, el, af)
    lf.over(out, body, ox, oy)
    place(out, tool["image"](), tool["grip"], p["grip"], math.radians(pose["angle"]))
    el, au, af = two_bone(sn, p["grip"])
    place(out, nu, nup, sn, au)
    place(out, nf, nfp, el, af)
    return out, strike


def strip(path, ground=GROUND):
    import lily_finds as lf
    sw = swings(ground)["dig"]
    names = ["carried", "lift", "top", "top (held)", "down", "STRIKE", "rebound"]
    K = 4
    cells = []
    for pose in [sw["ready"]] + sw["keys"]:
        px, strike = render_pose(pose, sw["tool"])
        cells.append((lf.big(px, K), strike))
    w, h = cells[0][0].shape[1], cells[0][0].shape[0]
    img = np.zeros((h + 30, w * len(cells), 4), dtype=np.uint8)
    img[...] = (*lf.rgb("3b4354"), 255)
    gy = (ground + 1 + 24) * K
    img[gy:gy + 2] = (*lf.rgb("7d869a"), 255)                       # the ground: just under the row her soles are on
    for i, (c, _) in enumerate(cells):
        lf.over(img, c, i * w, 0)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for i, (_, strike) in enumerate(cells):
        d.text((i * w + 10, h + 8), f"{names[i]}   tip row {strike[1] - 24:.1f} (ground {ground + 0.5})", fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    write_parts(out)
    strip(os.path.join(out, "strip.png"))
    print("wrote", os.path.join(out, "strip.png"))
