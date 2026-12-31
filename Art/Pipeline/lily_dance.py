"""Lily dances (for the dancing flower), seen from the front in whatever she wears: dance_00..07 = side to side, an arm up by turns;
danceup_00..07 = both arms over her head. Eight frames are two beats: one to each side.
Usage: python -I lily_dance.py <out_dir>            -> dance_strip.png and dance.gif (review)
       python -I lily_dance.py --install [item ...]  -> draws only these frames, hers and every piece of clothing's, and installs
                                                        them (assets/sprites/items_dance); make_sprites.ps1 does it with all the rest
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image

import lily_base2 as lb
from lily_base2 import ARM_POSES



def _happy():
    """Her head enjoying itself (eyes in happy arcs; and laughing). Drawn as this file is imported: before an outfit is put on, or its
    hat and glasses would be painted under these eyes as well."""
    import lily_faces as lf
    out = {}
    for laugh in (False, True):
        cv = lb.Canvas()
        cv.px[:] = lf.draw_face("arc", "grin" if laugh else None, ())
        out[laugh] = cv.px.copy()
    return out


HAPPY = _happy()


def head(laugh):
    def draw(state, mouth):
        cv = lb.Canvas()
        cv.px[:] = HAPPY[laugh]
        return cv
    return draw


N, FPS = 8, 10
CONFIG = {"dance": {"fps": FPS, "loop": True}, "danceup": {"fps": FPS, "loop": True}}      # animations.json
HIP, KNEE, SOLE = 92, 110, 126                 # canvas rows


def groove(arr, hip, dip):
    """Her hips go `hip` px to the side in one soft curve (head and feet stay), and she sinks `dip` rows in the knees."""
    out = np.zeros_like(arr)
    for y in range(arr.shape[0]):
        bend = math.exp(-((y - HIP) / 17.0) ** 2) if y < SOLE - 6 else 0
        out[y] = np.roll(arr[y], int(round(hip * bend)), axis=0)
    if dip > 0:
        out[dip:KNEE] = out[:KNEE - dip].copy()
        out[:dip] = 0
    return out


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(2))


REST = ARM_POSES["A1b"]
#            elbow control points and wrist of an arm (her right one, on the viewer's left; the other is mirrored)
HIGH = dict(c1=(17.5, 46.0), c2=(9.5, 34.0), wrist=(14.5, 17.5), curl=0.0, hs=0.85, claw_len=2)             # up beside her head
BENT = dict(c1=(13.5, 54.0), c2=(9.0, 66.0), wrist=(18.5, 66.5), curl=0.3, hs=0.85, claw_len=2)             # bent, the hand by her waist
OVER = dict(c1=(19.5, 43.0), c2=(15.5, 22.0), wrist=(25.0, 7.0), curl=0.0, hs=0.85, claw_len=2)             # over her head


def between(a, b, t):
    out = {k: mix(a[k], b[k], t) for k in ("c1", "c2", "wrist")}
    wide = math.sin(math.pi * t)               # it swings out past her elbow, not through her shoulder
    out["c1"] = (out["c1"][0] - 0.5 * wide, out["c1"][1] + 2.0 * wide)
    out["c2"] = (out["c2"][0] + 1.5 * wide, out["c2"][1] + 6.0 * wide)
    out["wrist"] = (out["wrist"][0] - 10.5 * wide, out["wrist"][1])
    out.update(curl=a["curl"] + (b["curl"] - a["curl"]) * t, hs=0.85, claw_len=2)
    return out


def tail(ax, ay):
    p0, p1, p2, p3 = lb.TAILS["T2"]
    return (p0, p1, (p2[0] + ax * 0.5, p2[1] + ay * 0.5), (p3[0] + ax, p3[1] + ay))


def figure(f, up=False):
    import lily_anim as la
    p = 2 * math.pi * (f + 0.5) / N
    s = math.sin(p)                            # -1..1: the side she is on (over each side for half the round)
    side = math.copysign(abs(s) ** 0.6, s)
    dip = [0, 1, 2, 1][f % 4]                  # down on the beat
    if up:
        sway = 5.0 * side
        l, r = (dict(OVER, wrist=(OVER["wrist"][0] + k * sway, OVER["wrist"][1] + 1.6 * k * side), c2=(OVER["c2"][0] + k * sway * 0.5, OVER["c2"][1])) for k in (1, -1))
        pose = {"L": l, "R": r}
    else:
        t = 0.5 + 0.5 * side
        pose = {"L": between(BENT, HIGH, t), "R": between(BENT, HIGH, 1 - t)}
    lift = round(3.4 * max(0.0, abs(s) - 0.45) / 0.55)
    im = la.frame(head_dx=int(round(1.6 * side)), head_dy=0, arm_pose=pose, tail_pts=tail(-4.5 * side, 3.5 * math.cos(p)),
                  lift_l=lift if side > 0 else 0, lift_r=lift if side < 0 else 0)
    return groove(np.array(im), -2.6 * side if not up else 3.0 * side, dip)


def all_sets():
    old = lb.FACE
    try:
        out = {}
        for name, up in (("dance", False), ("danceup", True)):
            out[name] = []
            for f in range(N):
                lb.FACE = head(up)
                out[name].append(Image.fromarray(figure(f, up), "RGBA"))
        return out
    finally:
        lb.FACE = old


if __name__ == "__main__":
    import lily_climb as lc
    if sys.argv[1] == "--draw":
        import json
        lc.draw_one(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), int(sys.argv[5]), all_sets)
        sys.exit()
    if sys.argv[1] == "--install":
        import lily_anim as la
        lc.install(sys.argv[2:], os.path.abspath(__file__), "dance", "idle_00.png", lambda: la.idle()[0])
        sys.exit()
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    sets = all_sets()
    k = 3
    strip = None
    pics = []
    for row, (name, ims) in enumerate(sets.items()):
        for i, im in enumerate(ims):
            if strip is None:
                strip = Image.new("RGBA", ((im.width - 16) * k * N // 1, im.height * k * 2), (74, 92, 112, 255))
            strip.alpha_composite(im.crop((8, 0, im.width - 8, im.height)).resize(((im.width - 16) * k, im.height * k), Image.NEAREST), (i * (im.width - 16) * k, row * im.height * k))
        for im in ims * 2:
            g = Image.new("RGBA", im.size, (74, 92, 112, 255))
            g.alpha_composite(im)
            pics.append(g.resize((im.width * 3, im.height * 3), Image.NEAREST).convert("RGB"))
    strip.save(os.path.join(out, "dance_strip.png"))
    pics[0].save(os.path.join(out, "dance.gif"), save_all=True, append_images=pics[1:], duration=100, loop=0)
