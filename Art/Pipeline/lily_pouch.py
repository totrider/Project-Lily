"""Lily taking things out of her hip pouch and putting them back, side view (she faces left; the game mirrors it). NOT pre-drawn
poses: the still body without arms (lily_bow.body_frame) and the bow's arm parts, placed by two-bone IK at run time, like the
swing. A fetch is data: key poses of where each hand is, which hand holds the item, the item's angle and its SCALE. The item
keeps its own picture and is only scaled: tiny at the pouch, full size once it is out (and the other way round going back),
with a few sparkles while it is small.

The pouch hangs on her RIGHT hip, so there are two fetches:
  "right" (she faces right, the pouch is on the near hip): the near hand dips behind the pouch, rummages, pulls the item out.
  "left"  (she faces left, the pouch is hidden on the far hip): the far arm reaches behind her body to it, brings the item out
          in front of her from behind her silhouette and hands it to the near hand.
Putting back is the same keys played backwards, then a pat on the pouch (PAT).
An item is a row in ITEMS (picture pointing left, grip point); another item needs no new poses.
Usage: python -I lily_pouch.py <out_dir>   -> strip.png (the key poses, for review)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_bow as lbow
import lily_hook as lh
import lily_side as ls
import lily_swing as lsw

ARM_U, ARM_F, HAND = ls.ARM_UPPER, ls.ARM_FORE, lbow.HAND
REACH = ARM_U + ARM_F + HAND
SMALL = 0.18            # the item's scale at the pouch
MOUTH = (ls.CX + 2.0, 87.0)      # the pouch's opening, canvas pixels (see lily_side: the pouch on the near hip)

ITEMS = {   # picture pointing left (the aim direction) and where her hand grips it; `both` = the other hand joins at the grip
    "bow": dict(image=lambda: lbow.bow_part()[0], grip=lambda: lbow.bow_part()[1], ready=-20.0, other=0.0),
    "hook": dict(image=lambda: lh.device(lh.CHOSEN), grip=lambda: (lh.GRIP[0] + 0.5, lh.CY + 0.5), ready=-50.0, other=2.0),
    # the pickaxe (the swing's tool, lily_swing.tools()): held by the end of its haft, both hands there; the swing takes over from that pose
    "pickaxe": dict(image=lambda: lsw.tools()["pickaxe"]["image"](), grip=lambda: lsw.tools()["pickaxe"]["grip"], ready=20.0, other=0.0),
    # one arrow (the picture points RIGHT, held by its nock): fetched by the draw hand while the bow is out, see nock()
    "arrow": dict(image=lambda: np.array(lbow.make_arrow()), grip=lambda: (lbow.ARROW_NOCK[0], lbow.ARROW_NOCK[1]), ready=160.0, other=0.0),
    # any small thing she keeps in there (a gem, a find): the game supplies the picture; it sits on her open hand, held out
    # in front of her so she can look at it. The picture here (the first gem) is only for the review strip.
    "thing": dict(image=lambda: _thing()[0], grip=lambda: _thing()[1], ready=-8.0, other=0.0),
}


def _thing():
    import lily_finds as lf
    px = lf.gem(0)
    return px, (px.shape[1] / 2.0, px.shape[0] - 2.0)


def shoulder():
    return lbow.shoulder()


def at(dx, dy):
    s = shoulder()
    return (round(s[0] + dx, 1), round(s[1] + dy, 1))


def rest(far=False):
    """Where a hand hangs at her side (the grip point of the standing pose's arm)."""
    s = shoulder()
    j = ls.arm_joints((s[0] + 0.5, s[1] + 0.5) if far else s, 8.0, 20.0)
    b = j[3]
    return (round(j[2][0] - HAND * math.sin(b), 1), round(j[2][1] + HAND * math.cos(b), 1))


def key(name, near, far, seconds, ease="inout", hold=None, scale=1.0, angle=0.0, behind=False, dip=False, sparkle=False,
        jiggle=(0, 0)):
    """One key pose. near/far: the hands' grip points. hold: None | 'near' | 'far' (the hand the item is in).
    behind: the item is drawn behind her body. dip: the pouch is drawn over the near hand (the hand is inside it).
    jiggle: the pouch is drawn this many pixels off its place (it is pushed about while she rummages)."""
    return dict(name=name, near=list(near), far=list(far), seconds=seconds, ease=ease, hold=hold, scale=scale, angle=angle,
                behind=behind, dip=dip, sparkle=sparkle, jiggle=list(jiggle))


def ready_pose(item):
    """The pose every fetch ends in: the item held out in front of her at its ready angle (the game blends on into the aim)."""
    it = ITEMS[item]
    a = math.radians(it["ready"])
    u = (-math.cos(a), -math.sin(a))
    s = shoulder()
    g = (round(s[0] + u[0] * (REACH - 0.5), 1), round(s[1] + u[1] * (REACH - 0.5), 1))
    return g, (round(g[0] - u[0] * it["other"], 1), round(g[1] - u[1] * it["other"], 1)), it["ready"]


def nock():
    """Fetching one arrow. The bow is already out, held along the aim in the near hand, so only the far (draw) hand moves:
    to the pouch (facing right it disappears behind her body to the pouch on the near hip, which jiggles; facing left it reaches
    behind her back to the hidden pouch), then round in front of her with the arrow, tip trailing, and up onto the string.
    The near hand of these keys is not used; the game sets the first key (where the draw hand is) and the last (on the string,
    along the aim of that moment). Both lists have the same timing: she may turn round while she fetches."""
    g, _, ra = ready_pose("bow")
    mx, my = MOUTH
    front = at(-10, 15)                           # where the arrow comes out from behind her, in front of her belly
    up = at(-13, 5)

    def keys(pouch, dip):
        return [
            key("bow out", g, g, 0.0),
            key("reaches for the pouch", g, pouch, 0.14, dip=dip),
            key("rummages", g, (pouch[0] + 1.0, pouch[1] - 1.5), 0.06, dip=dip, jiggle=(1, 0)),
            key("got one", g, pouch, 0.05, hold="far", scale=SMALL, angle=95.0, behind=True, dip=dip, jiggle=(-1, 1)),
            key("pulls it out", g, front, 0.12, "out", hold="far", scale=0.5, angle=110.0, behind=True, sparkle=True),
            key("brings it up", g, up, 0.08, hold="far", scale=0.85, angle=140.0, behind=True, sparkle=True),
            key("on the string", g, g, 0.09, "out", hold="far", scale=1.0, angle=ra + 180.0),
        ]
    return dict(right=keys((mx + 0.5, my + 2.0), True), left=keys((mx + 8.0, my - 5.0), False))


def fetches(item):
    """The two fetches of one item, canvas pixels (as drawn, facing left)."""
    if item == "arrow":
        return nock()
    rn, rf = rest(), rest(True)
    g, other, ra = ready_pose(item)
    mx, my = MOUTH
    inside = (mx + 0.5, my + 2.0)                 # the grip point with the hand in the pouch: the arm is almost straight
    right = [
        key("stands", rn, rf, 0.0),
        key("lifts her hand", at(-2, 14), rf, 0.12, "out"),
        key("into the pouch", inside, rf, 0.10, "in", dip=True),
        key("rummages", (inside[0] - 1.5, inside[1] - 1.0), rf, 0.08, dip=True, jiggle=(1, 0)),
        key("rummages", (inside[0] + 1.0, inside[1] + 0.5), rf, 0.08, dip=True, jiggle=(-1, 1)),
        key("got it", inside, rf, 0.06, hold="near", scale=SMALL, angle=80.0, dip=True),          # still hidden behind the pouch
        key("pulls it out", at(-1, 14), rf, 0.12, "out", hold="near", scale=0.4, angle=70.0, dip=True, sparkle=True),
        key("it grows", at(-9, 10), at(-6, 13), 0.14, hold="near", scale=0.75, angle=35.0, sparkle=True),
        key("ready", g, other, 0.14, "out", hold="near", scale=1.0, angle=ra),
    ]
    behind = (mx + 8.0, my - 5.0)                 # the far hand at the hidden pouch: the elbow and forearm show behind her back
    front = at(-10, 15)                           # where the far hand brings it out, in front of her belly
    meet = at(-11, 8)                             # where it changes hands
    left = [
        key("stands", rn, rf, 0.0),
        key("reaches behind her", rn, behind, 0.16, "out"),
        key("rummages", rn, (behind[0] + 1.5, behind[1] - 1.5), 0.08),
        key("rummages", rn, (behind[0] - 0.5, behind[1] + 0.5), 0.08),
        key("got it", rn, behind, 0.06, hold="far", scale=SMALL, angle=80.0, behind=True),          # still hidden behind her
        key("brings it round", at(-4, 14), front, 0.16, "out", hold="far", scale=0.45, angle=60.0, behind=True, sparkle=True),
        key("hands it over", meet, meet, 0.14, hold="far", scale=0.85, angle=25.0, behind=True, sparkle=True),
        key("ready", g, other, 0.16, "out", hold="near", scale=1.0, angle=ra),
    ]
    return dict(right=right, left=left)


def pat():
    """After putting something back when the pouch is in view: two little taps on it."""
    rn, rf = rest(), rest(True)
    mx, my = MOUTH
    up, down = (mx - 1.0, my - 3.0), (mx, my - 0.5)
    return [key("pat", up, rf, 0.08), key("pat", down, rf, 0.05, "in"), key("pat", up, rf, 0.07, "out"),
            key("pat", down, rf, 0.05, "in"), key("back at her side", rn, rf, 0.14)]


def pouch_part():
    """The pouch alone, as it is lit on the still body: (RGBA array cropped tight, its top-left on the canvas). Laid over the
    near hand while it is inside."""
    a, b = lbow.body_frame(True), lbow.body_frame(False)
    diff = (a != b).any(axis=2) & (a[..., 3] > 0)
    ys, xs = np.nonzero(diff)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    px = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
    m = diff[y0:y1, x0:x1]
    px[m] = a[y0:y1, x0:x1][m]
    return px, (int(x0), int(y0))


def rig(off=(0.0, 0.0)):
    """The numbers the game needs (animations.json "pouch_rig"); off = canvas pixels to frame pixels."""
    def pt(p):
        return [round(p[0] + off[0], 1), round(p[1] + off[1], 1)]

    def keys(ks):
        return [dict(k, near=pt(k["near"]), far=pt(k["far"])) for k in ks]

    _, corner = pouch_part()
    return dict(
        small=SMALL, mouth=pt(MOUTH), pouch=dict(file="pouchpart_front_00.png", at=pt(corner)),
        items={n: dict(right=keys(f["right"]), left=keys(f["left"]), other=ITEMS[n]["other"]) for n, f in ((n, fetches(n)) for n in ITEMS)},
        pat=keys(pat()))


def write_parts(out_dir):
    Image.fromarray(pouch_part()[0], "RGBA").save(os.path.join(out_dir, "pouchpart_front_00.png"))


# ---- the same placement the game will do, for the review strip ----------------------------------------------------------------

def place(dst, src, pivot, at_, angle, scale=1.0):
    """lily_swing.place with a scale about the pivot (nearest pixel: the item keeps its own picture)."""
    h, w = dst.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    dx, dy = (xs + 0.5 - at_[0]) / scale, (ys + 0.5 - at_[1]) / scale
    c, s = math.cos(angle), math.sin(angle)
    sx = np.floor(pivot[0] + dx * c + dy * s).astype(int)
    sy = np.floor(pivot[1] - dx * s + dy * c).astype(int)
    ok = (sx >= 0) & (sx < src.shape[1]) & (sy >= 0) & (sy < src.shape[0])
    m = np.zeros((h, w), dtype=bool)
    m[ok] = src[sy[ok], sx[ok], 3] > 0
    dst[m] = src[sy[m], sx[m]]


SPARKS = [(-6, -5), (5, -7), (7, 3), (-4, 6), (1, -10)]


def sparkles(dst, c, n):
    """A few four-point twinkles around c (the game scatters and fades its own)."""
    for i, (dx, dy) in enumerate(SPARKS[:n]):
        x, y = int(c[0] + dx), int(c[1] + dy)
        col = (*lh.rgb("fff6c8"), 255) if i % 2 == 0 else (*lh.rgb("9fe8ff"), 255)
        for ax, ay in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) if i % 3 != 2 else ((0, 0),):
            if 0 <= y + ay < dst.shape[0] and 0 <= x + ax < dst.shape[1]:
                dst[y + ay, x + ax] = col


def render(k, item, facing, ox=40, oy=4, size=(130, 136)):
    """One key pose as the game will show it (mirrored for facing right, where the body has the pouch)."""
    it = ITEMS[item]
    out = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    right = facing == "right"
    body = lbow.body_frame(right)
    s = shoulder()
    sn, sf = (s[0] + ox, s[1] + oy), (s[0] + 0.5 + ox, s[1] + 0.5 + oy)
    near, far = (k["near"][0] + ox, k["near"][1] + oy), (k["far"][0] + ox, k["far"][1] + oy)
    (nu, nup), (nf, nfp) = lbow.arm_parts("red")
    (fu, fup), (ff, ffp) = lbow.arm_parts("red_far")

    def item_at(p):
        place(out, it["image"](), it["grip"](), p, math.radians(k["angle"]), k["scale"])

    if k["hold"] and k["behind"]:
        item_at(far if k["hold"] == "far" else near)
    el, au, af = lsw.two_bone(sf, far)
    place(out, fu, fup, sf, au)
    place(out, ff, ffp, el, af)
    lh.over(out, body, ox, oy)
    if k["hold"] and not k["behind"]:
        item_at(far if k["hold"] == "far" else near)
    if item == "arrow":                           # the bow stays out in the near hand
        bow, grip = lbow.bow_part()
        place(out, bow, grip, near, math.radians(ITEMS["bow"]["ready"]))
    el, au, af = lsw.two_bone(sn, near)
    place(out, nu, nup, sn, au)
    place(out, nf, nfp, el, af)
    if k["dip"] and right:
        px, (cx, cy) = pouch_part()
        lh.over(out, px, cx + ox + k["jiggle"][0], cy + oy + k["jiggle"][1])
    if k["sparkle"]:
        sparkles(out, far if k["hold"] == "far" else near, 5 if k["scale"] < 0.5 else 3)
    return out[:, ::-1] if right else out


def strip(path, K=3):
    bg = (*lh.rgb("3b4354"), 255)
    rows = []
    for item in ITEMS:
        f = fetches(item)
        for facing in ("right", "left"):
            rows.append((f"{item}, facing {facing}", [(k, lh.big(render(k, item, facing), K)) for k in f[facing]]))
    rows.append(("put back: the pat (after the keys above played backwards)", [(k, lh.big(render(k, "bow", "right"), K)) for k in pat()]))
    cw, ch = rows[0][1][0][1].shape[1], rows[0][1][0][1].shape[0]
    cols = max(len(r[1]) for r in rows)
    img = np.zeros(((ch + 34) * len(rows), cw * cols, 4), dtype=np.uint8)
    img[...] = bg
    for r, (_, cells) in enumerate(rows):
        for i, (_, c) in enumerate(cells):
            lh.over(img, c, i * cw, r * (ch + 34) + 34)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for r, (title, cells) in enumerate(rows):
        y = r * (ch + 34)
        d.text((8, y + 4), title.upper(), fill=(255, 214, 120, 255))
        for i, (k, _) in enumerate(cells):
            d.text((i * cw + 8, y + 18), f"{i + 1}. {k['name']}  ({k['seconds']:.2f} s)", fill=(236, 226, 207, 255))
    im.save(path)
    for r, (title, cells) in enumerate(rows):                      # each row on its own too, for a closer look
        im.crop((0, r * (ch + 34), cw * len(cells), (r + 1) * (ch + 34))).save(path.replace(".png", f"_{r + 1}.png"))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    write_parts(out)
    strip(os.path.join(out, "strip.png"))
    print("wrote", os.path.join(out, "strip.png"))
