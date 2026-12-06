"""Turn frames between the front view and the side view (she faces the viewer, then turns to walk left).

Two cheap tools, both applied to approved drawings so the frames stay close to them:
  rotate():  the front sprite is treated as a surface wrapped round a vertical cylinder (its radius taken from the sprite,
             row by row) and rotated a little: features slide toward the side she turns to and the far side narrows.
             What comes into view round the back is the front mirrored with its face and belly details painted out.
             Anything sticking out beyond the cylinder (tail) is treated as flat and foreshortens. Good up to about 30
             degrees; beyond that it falls apart (no snout depth).
  squash():  the figure narrows toward its own axis (the side view just before it is fully side-on).

Usage: python -I lily_turn.py <out.png>     -> a sheet of ideas: front, the turn frames, side
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_anim as la
import lily_side as ls
import side_lighting as sl
from lily_pixels import MAT, rgb

PAD = la.PAD
CXP = 35.5 + PAD            # the front body's vertical axis in a padded frame
RED = [np.array(rgb(c)) for c in MAT["red"]]
KEEP_ON_BACK = [np.array(rgb(c)) for m in ("red", "teal", "leather") for c in MAT[m]] + [np.array(rgb(MAT["patch"][1]))]


def radii(src, axis):
    """Cylinder radius per row, from the sprite itself: the smaller of its left and right extent from the axis (so a tail
    or anything else on one side only is left out), smoothed over a few rows."""
    Hh = src.shape[0]
    r = np.zeros(Hh)
    for y in range(Hh):
        xs = np.nonzero(src[y, :, 3])[0]
        if len(xs):
            r[y] = max(2.0, min(axis - xs.min(), xs.max() - axis) + 0.5)
    out = r.copy()
    for y in range(Hh):
        w = r[max(0, y - 2): y + 3]
        w = w[w > 0]
        if len(w) and r[y] > 0:
            out[y] = float(np.median(w))
    return out


def rotate(src, deg_head, deg_body, axis=CXP):
    """src: padded RGBA front frame. Positive degrees turn her toward the viewer's left."""
    Hh, Ww = src.shape[:2]
    out = np.zeros_like(src)
    base = (*RED[1], 255)
    rr = radii(src, axis)
    for y in range(Hh):
        R = rr[y]
        if R <= 0:
            continue
        th = math.radians(deg_head if y < 59 else deg_body)
        c = math.cos(th)
        for x in range(Ww):
            u = x - axis
            px = None
            # things beyond the cylinder are flat cards through the axis: they foreshorten; on the far side they lie in front
            uf = u / c
            if abs(uf) > R and (u > 0 or abs(u) > R):
                xs = int(round(axis + uf))
                if 0 <= xs < Ww and src[y, xs, 3]:
                    px = tuple(src[y, xs])
            if px is None and abs(u) <= R:
                phi = math.asin(max(-1.0, min(1.0, u / R))) + th
                back = phi > math.pi / 2
                if back:
                    phi = math.pi - phi
                xs = int(round(axis + R * math.sin(phi)))
                if 0 <= xs < Ww and src[y, xs, 3]:
                    px = tuple(src[y, xs])
                    if back and not any((np.array(px[:3]) == k).all() for k in KEEP_ON_BACK):
                        px = base            # face, eyes, belly and gem do not wrap round the back
            if px is not None:
                out[y, x] = px
    return close(out)


def squash(src, kx, axis=CXP):
    """The figure narrows toward its axis."""
    Hh, Ww = src.shape[:2]
    out = np.zeros_like(src)
    for x in range(Ww):
        xs = int(round(axis + (x - axis) / kx))
        if 0 <= xs < Ww:
            out[:, x] = src[:, xs]
    return close(out)


def close(a):
    """Give every light pixel on the silhouette an outline again (the warp can drop one-pixel outlines)."""
    op = a[..., 3] > 0
    lum = a[..., :3].astype(int).sum(-1)
    line = (*rgb(MAT["red"][3]), 255)
    edge = np.zeros_like(op)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= ~np.roll(np.roll(op, dy, 0), dx, 1)
    a[op & edge & (lum >= 330)] = line
    return a


def front():
    return np.array(la.idle()[0])


def side():
    ls.use_variant("U6")
    px = ls.draw_side(None).px.copy()
    masks = {k: v.copy() for k, v in ls.LAST.items()}
    px = sl.light_pass(px, masks, **sl.VARIANTS["L1 front-like"])
    return np.pad(px, ((0, 0), (PAD, PAD), (0, 0)))


def side_axis(sd):
    """The side view's own vertical axis: the middle of its torso rows."""
    xs = np.nonzero(sd[75:95, :, 3].any(axis=0))[0]
    return (xs.min() + xs.max()) / 2.0


# each idea: the frames between the front view and the side view
IDEAS = {
    "A  front turned 25, then side narrowed": lambda f, sd: [rotate(f, 25, 25), squash(sd, 0.82, side_axis(sd))],
    "B  head leads: head 30 / body 15, then side narrowed": lambda f, sd: [rotate(f, 30, 15), squash(sd, 0.82, side_axis(sd))],
    "C  three steps: 15, then 30, then side narrowed": lambda f, sd: [rotate(f, 15, 15), rotate(f, 30, 30), squash(sd, 0.85, side_axis(sd))],
    "D  paper flip: front narrows, side widens": lambda f, sd: [squash(f, 0.72), squash(sd, 0.72, side_axis(sd))],
}

if __name__ == "__main__":
    f, sd = front(), side()
    S = 3
    box = (8, 24, 96, 128)
    cw, ch = (box[2] - box[0]) * S, (box[3] - box[1]) * S
    sheet = Image.new("RGBA", (cw * 5 + 20, (ch + 22) * len(IDEAS)), (60, 62, 72, 255))
    d = ImageDraw.Draw(sheet)
    for r, (name, make) in enumerate(IDEAS.items()):
        y0 = r * (ch + 22)
        d.text((6, y0 + 4), name, fill=(255, 255, 0, 255))
        for i, arr in enumerate([f] + make(f, sd) + [sd]):
            im = Image.fromarray(arr, "RGBA").crop(box).resize((cw, ch), Image.NEAREST)
            sheet.alpha_composite(im, (i * cw + 10, y0 + 22))
    sheet.save(sys.argv[1])
