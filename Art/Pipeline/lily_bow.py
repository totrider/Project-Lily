"""Lily shooting a bow, side view (she faces left; the game mirrors it). NOT pre-drawn poses: the body is one still frame without
arms (lily_side.draw_side(pose=no_arms)), and the two arms (upper arm + forearm each) and the bow are separate parts. The game
(src/Body/BowRig.cs) turns them at run time: the arms by two-bone IK about the shoulder and the elbow, the bow about her
grip, the string and arrow are lines. This file draws the parts and writes the numbers the rig needs.
The arrows (make_arrow, magic_frames) are pictures too: the same one sits on the string and flies (ArrowWindow.cs).
Usage: python -I lily_bow.py <out_dir>   -> the parts and a preview
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_scales
import lily_side as ls
import side_lighting as sl
from lily_pixels import MAT, rgb

H, W = ls.H, ls.W
BOW_HALF = 26.0        # half the bow's height in pixels (string end to grip)
BOW_BULGE = 7.0        # how far the bow's belly curves forward of the grip
ARROW_NOCK, ARROW_LEN = (1.5, 5.5), 33.0     # in the arrow's picture: where it sits on the string, and from there to its tip
MAGIC_NOCK, MAGIC_LEN = (7.5, 7.5), 39.0     # the same for the magic arrow's frames
DRAW_LEN = 19.0        # string travel at full draw
ELEVS = None
ARM_U, ARM_F = ls.ARM_UPPER, ls.ARM_FORE
HAND = 3.5             # from the wrist to where the bow is gripped, along the arm
LEAN = -0.4            # the still body leans back a little (she braces)


def body_frame(pouch):
    """The still body, lit like the walk, without arms."""
    ls.POUCH = pouch
    ls.use_variant("U6")
    cv = ls.draw_side(None, False, dict(no_arms=True, lean=LEAN))
    masks = {k: v.copy() for k, v in ls.LAST.items() if isinstance(v, np.ndarray)}     # (LAST also carries notes that are not masks)
    return sl.light_pass(cv.px.copy(), masks, **sl.VARIANTS["L1 front-like"])


def shoulder():
    """Where the near shoulder is in canvas pixels (the same formula as draw_side); the far one is half a pixel lower and right."""
    return (ls.CX - 0.5 - 0.6 * LEAN, ls.TORSO_TOP + 4.0)


DRESS = None     # set while clothes are drawn (lily_outfits): puts a sleeve, bracer or glove on a part


def arm_parts(material):
    """(upper arm image, forearm+hand image, elbow pivot in the forearm image, shoulder pivot in the upper image): both drawn hanging
    straight down so the game can turn each about its top end. Returned as RGBA arrays cropped tight."""
    from lily_pixels import Canvas
    sh = (30.0, 18.0)
    j = ls.arm_joints(sh, 0.0, 0.0)
    _, el, wr, _ = j
    full, claws = ls.arm_mask(j)
    upper = ls.seg(sh, el, 3.6, 2.5)
    rows = np.arange(H)[:, None] * np.ones((1, W))
    fore = full & (rows >= el[1] - 1.5)
    out = []
    for mask, pivot in ((upper, sh), (fore, el)):
        cv = Canvas()
        cv.paint(mask, material)
        if mask is fore:
            for x, y in claws:
                cv.px[y, x] = (*rgb(MAT["claw"][1]), 255)
        elif material == "red":
            lily_scales.paint(cv, lily_scales.SIDE_SHOULDER, sh)     # the near arm carries them; the far one is darker
        if DRESS:
            DRESS(cv, "upper" if mask is upper else "fore", mask, sh[1], el[1], wr[1], near=material == "red")
        ys, xs = np.nonzero(cv.px[..., 3])
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out.append((cv.px[y0:y1, x0:x1].copy(), (pivot[0] - x0, pivot[1] - y0)))
    return out


def bow_part():
    """The bow limb, pointing left (aim along -x), centred on the grip, no string. Returns (array, grip pivot in it).
    The design is the horn recurve the user picked (2026-12-04), drawn by lily_bow_designs.horn_bow."""
    import lily_bow_designs as lbd
    px, gx, gy = lbd.horn_bow(int(BOW_HALF), BOW_BULGE)
    return px, (gx + 0.5, gy + 0.5)


def make_arrow():
    """The plain arrow, pointing right: red feathers (the user's pick). The same picture sits on the string and flies."""
    import lily_bow_designs as lbd
    return Image.fromarray(lbd.regular_arrow("red"), "RGBA")


def magic_frames():
    """The magic arrow (the user's pick: Arcane), pointing right, a few frames that twinkle; its glow is real transparency."""
    import lily_bow_designs as lbd
    return [Image.fromarray(lbd.arrow_arcane(f), "RGBA") for f in range(lbd.FRAMES)]


def write_arm_parts(out_dir):
    """The four arm pieces alone (clothes can be on them). Returns their pivots."""
    info = {}
    for tag, mat in (("near", "red"), ("far", "red_far")):
        (up, up_p), (fo, fo_p) = arm_parts(mat)
        Image.fromarray(up, "RGBA").save(os.path.join(out_dir, f"bowpart_upper{tag}_00.png"))
        Image.fromarray(fo, "RGBA").save(os.path.join(out_dir, f"bowpart_fore{tag}_00.png"))
        info[f"upper{tag}"] = [round(up_p[0], 1), round(up_p[1], 1)]
        info[f"fore{tag}"] = [round(fo_p[0], 1), round(fo_p[1], 1)]
    return info


def write_parts(out_dir):
    """Writes bowpart_<name>_00.png and returns the part pivots (pixels in each part image)."""
    info = write_arm_parts(out_dir)
    bow, bp = bow_part()
    Image.fromarray(bow, "RGBA").save(os.path.join(out_dir, "bowpart_bow_00.png"))
    info["bow"] = [round(bp[0], 1), round(bp[1], 1)]
    return info


def write_arrows(out_dir):
    """Writes every kind of arrow (bowarrow_<id>_NN.png, pointing right; lily_bow_designs.KINDS) and returns what the rig needs
    to know of each: where the string holds it, how far its tip is from there, how many frames it has."""
    import lily_bow_designs as lbd
    info = {}
    for kind, (frames, nock, length) in lbd.KINDS.items():
        fr = frames()
        for i, px in enumerate(fr):
            Image.fromarray(px, "RGBA").save(os.path.join(out_dir, f"bowarrow_{kind}_{i:02d}.png"))
        info[kind] = {"nock": list(nock), "len": length, "frames": len(fr)}
    Image.fromarray(lbd.gem_strap(), "RGBA").save(os.path.join(out_dir, "bowpart_gemstrap_00.png"))
    info["gemshaft"]["seat"] = lbd.GEM_SEAT
    return info


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    print(write_parts(out))
    Image.fromarray(body_frame(False), "RGBA").save(os.path.join(out, "body.png"))
