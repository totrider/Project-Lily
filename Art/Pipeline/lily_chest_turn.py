"""The chest spider turns between its front and its side (Design/walker-visit.md, drawing 2). It is treated as a solid: every joint has a
place in the front view and one in the side view and goes round between them, so both ends are the drawings that are already there. The
feet do not slide: the two crossed pairs of legs step in turn.
Usage: python -I lily_chest_turn.py <out_dir>   -> chest_turn.gif and chest_turn_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_spider as cs
from lily_chest_spider import CX, GR, H, UP, W, XX, YY, arm, blank, c, form, grow, paint, put, small_ear

from lily_pixels import MAT

MAT["sb_mid"] = tuple("".join(f"{(int(a[i:i + 2], 16) + int(b[i:i + 2], 16)) // 2:02x}" for i in (0, 2, 4))
                      for a, b in zip(MAT["sb_red"], MAT["sb_far"]))                  # a leg on its way between near and far
FRAMES, MS = 11, 50                                                                   # from the front to the side, both ends included
LEFT_HALF = {"front": ((47, 65), (29, 53), (20, 77), (17, GR)), "hind": ((46, 58), (18, 43), (9, 72), (6, GR - 4))}   # (feet 2 px further in than on the sheet, where one is cut off)
# leg: its place from the front (the far side is the picture's left), from the side, and when its foot steps: (start, end, from, to)
LEGS = {"far hind": ("hind", 0, ((0.02, 0.33, 0, 45), (0.67, 0.98, 45, 90))), "near front": ("front", 1, ((0.02, 0.33, 0, 45), (0.67, 0.98, 45, 90))),
        "far front": ("front", 0, ((0.34, 0.66, 0, 90),)), "near hind": ("hind", 1, ((0.34, 0.66, 0, 90),))}
# the tail's points from the front, one for each of the keel's
TAIL = [(66, 70), (66, 70), (68, 67), (73, 60), (82, 50), (93, 41), (103, 36), (112, 35), (120, 31), (123, 23)]
# arms at rest from the front (shoulder, elbow, wrist, where the claw points), left one; and the side's
ARM_FRONT, ARM_SIDE = ((49, 66), (41, 75), (49, 80), 335), ((30, 69), (24.4, 77), (15.5, 75), 168)
EARS = 42                                                                             # both, from the front, at rest


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def goes(front, side, deg):
    """A place on the machine turned by deg: sideways it goes round, its height changes over from one drawing to the other."""
    a = np.radians(deg)
    k = np.sin(a) ** 2
    return CX + (front[0] - CX) * np.cos(a) + (side[0] - CX) * np.sin(a), front[1] * (1 - k) + side[1] * k


def lay(cv, layer, dx=0, dy=0):
    px = np.roll(np.roll(layer.px, dy, 0), dx, 1)
    cv.px[px[..., 3] > 0] = px[px[..., 3] > 0]


def feet(t):
    """How far round each foot is (degrees) and how high it is lifted (0-1)."""
    out = {}
    for name, (_, _, steps) in LEGS.items():
        deg, up = 0.0, 0.0
        for a, b, one, two in steps:
            u = (t - a) / (b - a)
            if u >= 0:
                deg, up = one + (two - one) * ease(u), np.sin(np.pi * min(1, u))
        out[name] = deg, max(0.0, up)
    return out


def draw_leg(cv, name, deg, foot_deg, up, dy):
    row, near, _ = LEGS[name]
    pts = [(CX * 2 - x if near else x, y) for x, y in LEFT_HALF[row]]
    side = cs.SIDE_LEGS[name]
    turns = (deg, (deg + foot_deg) / 2, foot_deg, foot_deg)
    lift = (0, 3 * up, 7 * up, 7 * up)
    hip, knee, ankle, foot = (goes(p, s, a) for p, s, a in zip(pts, side, turns))
    pts = [(x, y - q) for (x, y), q in zip((hip, knee, ankle, foot), lift)]
    pts[0] = (pts[0][0], pts[0][1] + dy)
    pts[1] = (pts[1][0], pts[1][1] + dy * 0.5)
    mat = {"far hind": "sb_far", "near front": "sb_red"}.get(name) or (
        ("sb_red", "sb_mid", "sb_far") if name == "far front" else ("sb_far", "sb_mid", "sb_red"))[0 if deg < 25 else 1 if deg < 60 else 2]
    cs.leg(cv, *pts, far=False if mat == "sb_red" else mat, both=False)
    return pts[3]


def chest(cv, deg):
    """The rear body turned: its front side goes away to the left, its long side comes round from the right, one dome over both."""
    a = np.radians(deg)
    co, si = np.cos(a), np.sin(a)
    mid, half = CX + 11.5 * si, ((29 * co) ** 1.4 + (27.5 * si) ** 1.4) ** (1 / 1.4)
    rim, height, bottom = 24, 24 - si, 58 + 20 * si ** 2
    tall = height * (1 - 0.2 * si * np.clip((XX - mid) / half, -1, 1))
    top = (np.abs((XX - mid) / (half + 1)) ** 2.8 + np.abs((YY - rim) / tall) ** 2.3 <= 1) & (YY <= rim)
    top &= np.roll(top, 1, 1) | np.roll(top, -1, 1)
    down = np.clip((YY - rim) / (bottom - rim), 0, 1)
    low = (np.abs((XX - mid) / (half * (1 - cs.TAPER * (1 - si) * down ** 1.3))) ** 5
           + np.clip((YY - rim) / (bottom - rim), 0, 9) ** 3.2 <= 1) & (YY >= rim)
    if deg > 50:
        low &= YY <= cs.keel_line(tail_line(deg))
    # the two sides: middle, half width, how much of it is seen
    sides = ((mid - 27.5 * si, 29 * co, co), (mid + 29 * co, 27.5 * si, si))
    edge = mid - 27.5 * si + 29 * co
    for mask, y0, y1 in ((top, rim - height, rim), (low, rim - 4, bottom)):
        u, v = (XX - mid) / half, (YY - y0) / max(1, y1 - y0)
        tone = np.where((v < 0.25) & (u < 0.7), 0, np.where((v > 0.8) | (u > 0.78), 2, 1))
        away = (XX > edge) & (deg < 62)                                               # the long side still looks away from the light
        tone = np.where(away, np.minimum(2, tone + 1), np.where((XX < edge) & (deg > 62), np.minimum(1, tone), tone))
        paint(cv, mask, tone, "sb_red")
        inner = mask & ~grow(~mask)
        if 8 < deg < 82:                                                              # the corner between them, a soft edge
            cv.px[inner & (XX == round(edge)) & (v > 0.12)] = c("sb_red", 2)
            cv.px[inner & (XX == round(edge) - 1) & (v > 0.12)] = c("sb_red", 0)
        for x, w, seen in sides:
            if seen < 0.3:
                continue
            wide = 5 * seen
            for s in (-0.52, 0.52):
                at = x + s * w
                cv.px[mask & (np.abs(XX - at) <= wide / 2 + 1)] = c("sb_red", 3)
                q = (XX - at) / wide + 0.5                                             # 0-1 across the strap
                for lo, hi, t in ((0, 0.2, 0), (0.2, 0.8, 1), (0.8, 1.01, 2)):
                    cv.px[mask & (q >= lo) & (q < hi)] = c("sb_teal", t)
                cv.px[inner & (XX == round(at)) & ((YY - round(y1)) % 8 == 4)] = c("sb_gold", 0)
            if mask is top:
                cs.seam(cv, x - w, x + w, rim - 9, inner & (np.abs(XX - x) < 0.52 * w - wide / 2 - 0.5))
                gl = inner & (YY == round(rim - height + 4)) & (XX >= x - 9 * seen) & (XX <= x + 1 * seen)
                cv.px[gl & (seen > 0.6)] = cs.GLINT
    for i, t in enumerate((0, 1, 2)):
        cv.px[low & (YY == rim + i)] = c("sb_gold", t)
    for x, w, seen in sides:
        if seen > 0.45:
            r = 3.4 * (0.45 + 0.55 * seen)
            form(cv, [(x, rim + 3, r)], "sb_gold")
            form(cv, [(x, rim + 3, r / 2)], "sb_gem", outline=False)
    x, w, seen = sides[1]
    if seen > 0.6:
        cs.hatch(cv, round(x + 0.5 - 7 * seen), 35, round(x + 0.5 + 7 * seen), 48)
    if seen > 0.93:
        cs.vents(cv, round(x + 19.5 * seen), 34, w=4)


def tail_line(deg, wave=0.0, other=False):
    """The keel turned. other: from the front the tail hangs on its other side, so it swings across behind the chest."""
    si = np.sin(np.radians(deg))
    out = []
    for (fx, fy), (sx, sy, r) in zip(TAIL, cs.KEEL):
        fx = 2 * CX - fx if other else fx
        k = si * si
        out.append((CX + (fx - CX) * (1 - si) + (sx - CX) * si, fy * (1 - k) + sy * k, r))
    return cs.sway(out, cs.KEEL_FROM, wave, amount=0.22) if wave else out


def head(cv, deg):
    """Helmet, eye and snout, nearest last."""
    a = np.radians(deg)
    co, si = np.cos(a), np.sin(a)
    x = CX - 27 * si
    cs.head(cv, x, 57, 23 - 3 * si, 19 - si)
    for i in (0, 1):                                                                  # chin, then the bridge and the nose
        ends = (((24, 67), (66, 72), 3.4), ((11, 70), (66, 73), 3 - 0.4 * si)) if i == 0 else (
            ((26, 61), (66, 61), 4.4 + 0.6 * si), ((17, 63.5), (66, 65), 5 - 0.8 * si), ((9, 64.5), (66, 68), 4.4 - 0.6 * si))
        pts = [(*goes(f, s, deg), r) for s, f, r in ends]
        form(cv, pts, ("sb_tan", "sb_red")[i])
        tx, ty, r = pts[-1]
        w = (2.5, 3)[i] * co
        form(cv, [(tx - w, ty, r), (tx + w, ty, r)], ("sb_tan", "sb_red")[i])
    nose = goes((66, 68), (9, 64.5), deg)
    for s in (-1, 1):                                                                 # nostrils: the far one goes out of sight
        nx = nose[0] + s * 3.4 * co - 2.2 * si
        if s > 0 or deg < 50:
            for dx, dy in ((0, -1), (1, -1), (0, 0)) if deg < 70 else ((0, -1), (1, -1)):
                put(cv, nx + dx, nose[1] + dy, c("sb_in", 2))
        chin = goes((66 + s * 5, 73), (11 + s * 2, 69), deg)
        put(cv, *chin, c("sb_tan", 0))
    # the eye: a ball at the front of the head, its disc looking where the head does
    ex, r = CX - 41 * si, 11.5 - 1.9 * si
    form(cv, [(ex, 49, r)], "sb_red", hi=0.45, lo=-0.35)
    ex -= 3 * si
    wide = 1 - 0.2 * si
    r = 8.5 - 0.9 * si
    d = np.hypot((XX - ex) / wide, YY - 49)
    cv.px[d <= r + 1.1] = c("sb_dark", 2)
    on = d <= r
    cv.px[on] = c("sb_gem", 1)
    cv.px[on & (YY > 53)] = c("sb_gem", 2)
    cv.px[on & (np.abs(XX - ex + 2 * si) / (2.6 - 0.6 * si) + np.abs(YY - 49) / (r * 0.86) <= 1)] = c("sb_in", 2)
    gx = ex - 4 * co
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, -1)):
        put(cv, gx + dx, 45 + dy, (255, 255, 255, 255))
    lid = on & (YY <= 43)
    cv.px[lid] = c("sb_red", 1)


def draw_arm(cv, deg, near, pose):
    """near: the arm on our side. Its joints go round like everything else. pose: the arm from the front and from the side."""
    ARM_FRONT, ARM_SIDE = pose
    f = [(2 * CX - x if near else x, y) for x, y in ARM_FRONT[:3]]
    pts = [goes(p, s, deg) for p, s in zip(f, ARM_SIDE[:3])]
    pts[2] = pts[2][0] + 4 * np.sin(np.radians(2 * deg)), pts[2][1]
    one = 180 - ARM_FRONT[3] + 360 if near else ARM_FRONT[3]
    form(cv, [(*pts[0], 3.9)], "sb_dark")
    arm(cv, *pts, one + (ARM_SIDE[3] - one) * np.sin(np.radians(deg)) ** 2, spread=34)


def turned(t, other=False, pose=(ARM_FRONT, ARM_SIDE), item=None):
    """The machine at t (0 = from the front, 1 = facing left; pose: its arms; item: draws what it holds, at so many degrees); returns the picture and where its feet are."""
    deg = 90 * ease(t * 1.04 - 0.02)
    dy = round(1.5 * np.sin(np.pi * t) * abs(np.sin(2 * np.pi * t)))
    cv, on = blank(), feet(t)
    late = 0.12 * np.sin(np.pi * t)                                                   # the tail comes round a little later than the rest
    tail = tail_line(90 * ease(max(0, t - late)), other=other)
    at = {}
    leg = lambda n: at.__setitem__(n, draw_leg(cv, n, deg, *on[n], dy))
    layer = lambda how, *a: (lambda l: (how(l, *a), lay(cv, l, 0, dy)))(blank())
    leg("far hind")
    if deg <= 50:
        layer(cs.keel, (), tail, 12)
    if deg > 30:
        leg("far front")
    if deg <= 38:
        leg("near hind")
    layer(chest, deg)
    if deg > 50:
        layer(cs.keel, (64, 92) if deg > 75 else (), tail)
    if deg <= 30:
        leg("far front"); leg("near front")
    if deg > 45:                                                                      # the dark joint behind the head
        l, x = blank(), CX - 27 * np.sin(np.radians(deg))
        collar = (((XX - x - 3) / 21) ** 2 + ((YY - 57) / 19) ** 2 <= 1) & (XX > x + 10)
        paint(l, collar, np.where(YY < 49, 0, 1), "sb_dark")
        lay(cv, l, 0, dy)
    si, co = np.sin(np.radians(deg)), np.cos(np.radians(deg))
    if 12 < deg < 78:
        layer(draw_arm, deg, False, pose)
    if deg < 80:
        layer(small_ear, CX - 19 * co - 19 * si, 46 - si, EARS + (118 - EARS) * si ** 2)
    layer(head, deg)
    layer(small_ear, CX + 19 * co - 19 * si, 46 - si, 180 - EARS + (118 - 180 + EARS) * si ** 2)
    if deg <= 12:
        layer(draw_arm, deg, False, pose)
    if deg > 38:
        leg("near hind")
    if deg > 30:
        leg("near front")
    if deg > 55:
        form(cv, [(*goes((90, 66), (59, 69), deg), 5 * si)], "sb_red")
        form(cv, [(*goes((90, 66), (59, 69), deg), 2.4 * si)], "sb_dark")
    if item:
        layer(item, deg)
    layer(draw_arm, deg, True, pose)
    return cv.px, at


def scene(px, wide, x, mirror=False):
    """On a picture `wide` art px across, the machine's middle at x."""
    out = np.zeros((H, wide, 4), np.uint8)
    p = px[:, ::-1] if mirror else px
    x0 = x - (W - 1 - CX if mirror else CX)
    a, b = max(0, x0), min(wide, x0 + W)
    out[:, a:b] = p[:, a - x0:b - x0]
    return out


def main(out):
    ts = [i / (FRAMES - 1) for i in range(FRAMES)]
    with ProcessPoolExecutor(6) as pool:
        left, right = (list(pool.map(turned, ts, [o] * FRAMES)) for o in (False, True))
    a = np.array([p for p, _ in left + right])[..., 3]
    out_of = [i for i in range(len(a)) if a[i, 0].any() or a[i, :, 0].any() or a[i, :, -1].any()]
    side = cs.side(reach=-3.5).px
    differ = lambda p, q: int(((p != q).any(-1)).sum())
    print("the last frame differs from the side view in", differ(left[-1][0], side), "of", int((side[..., 3] > 0).sum()), "pixels")
    slides = 0
    for row in (left, right):
        for (_, p), (_, q), t in zip(row, row[1:], ts):
            still = [n for n, (_, _, steps) in LEGS.items() if not any(b > t and a < t + 0.1 for a, b, _, _ in steps)]
            slides = max([slides] + [float(np.hypot(p[n][0] - q[n][0], p[n][1] - q[n][1])) for n in still])
    assert min(sum(up < 0.01 for _, up in feet(t).values()) for t in np.linspace(0, 1, 200)) >= 2, "too few feet down"
    print("a foot that stands moves at most", round(slides, 2), "px")
    wide, z, top = 270, 3, 34
    film = [(left[0][0], False)] * 10 + [(p, False) for p, _ in left] + [(side, False)] * 14 + [(p, False) for p, _ in left[::-1]] + [
        (left[0][0], False)] * 8 + [(p, True) for p, _ in right] + [(side, True)] * 14 + [(p, True) for p, _ in right[::-1]]
    font = ImageFont.truetype("arial.ttf", 20)
    gif = []
    for px, mirror in film:
        im = Image.new("RGBA", (wide * z, H * z + top + 14), (236, 232, 224, 255))
        d = ImageDraw.Draw(im)
        d.text((10, 8), "Turning: to its right, back, to its left, back", fill=(60, 44, 40), font=font)
        y = top + (GR + UP + 2) * z
        d.line((0, y, im.width, y), fill=(180, 170, 158), width=2)
        p = Image.fromarray(scene(px, wide, wide // 2, mirror), "RGBA")
        im.alpha_composite(p.resize((p.width * z, p.height * z), 0), (0, top))
        gif.append(im.convert("RGB"))
    n = FRAMES + 1
    strip = Image.new("RGBA", (6 * W * 3, 2 * H * 3), (236, 232, 224, 255))
    for i, p in enumerate([p for p, _ in left] + [side]):
        q = Image.fromarray(p, "RGBA")
        strip.alpha_composite(q.resize((W * 3, H * 3), 0), (i % 6 * W * 3, i // 6 * H * 3))
    os.makedirs(out, exist_ok=True)
    strip.convert("RGB").save(os.path.join(out, "chest_turn_strip.png"))
    pal = gif[25].quantize(255, dither=0)
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    gif[0].save(os.path.join(out, "chest_turn.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    assert not out_of, f"something leaves the canvas in frames {out_of} at rows {[np.nonzero(a[i][:, 0])[0].tolist() for i in out_of]}"


if __name__ == "__main__":
    main(sys.argv[1])
