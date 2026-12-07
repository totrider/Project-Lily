"""Review strip for the hanging rig (being held by the pointer, hanging from the claw line): the upright body frames
and the separate arm parts from lily_anim.py, put together with the same maths the game will use.

  whole figure : swings about the grip (the pendulum that is already in the game), angle `swing`
  body         : turns about the shoulder(s) under the arms, `rest` + `dangle`
  limp arm     : (one-handed hang) a pendulum of its own from the other shoulder

Angles are radians, clockwise on screen (like the game). Everything is turned at the game's pixel size (art x2) with
nearest-pixel sampling, which is what the game's sprites do, so the strip shows the real pixel quality.
Usage: python -I lily_dangle.py <out_dir>   -> dangle_strip.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_anim as la
import lily_base2 as lb

S = 2                 # the game's pixel size
CELL = (300, 380)     # one pose, screen pixels
GRIP_AT = (150, 60)   # where the pointer is in a cell


def design(pt):
    """Design coords -> pixels of a padded frame."""
    return (pt[0] + la.PAD, pt[1] + lb.BODY_SHIFT)


def turned(v, a):
    c, s = math.cos(a), math.sin(a)
    return (c * v[0] - s * v[1], s * v[0] + c * v[1])


def put(dst, img, pivot, at, angle):
    """Draw `img` (art pixels) on `dst` (screen pixels) at the game's size, turned by `angle` about its `pivot`
    (art pixels), with the pivot at `at` (screen pixels). Nearest pixel, like the game."""
    src = np.array(img)
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    ys, xs = np.mgrid[0:H, 0:W]
    dx, dy = xs + 0.5 - at[0], ys + 0.5 - at[1]
    c, s = math.cos(-angle), math.sin(-angle)
    u = (c * dx - s * dy) / S + pivot[0]
    v = (s * dx + c * dy) / S + pivot[1]
    ui, vi = np.floor(u).astype(int), np.floor(v).astype(int)
    ok = (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
    px = np.zeros_like(dst)
    px[ok] = src[vi[ok], ui[ok]]
    m = px[..., 3] > 0
    dst[m] = px[m]


def pose(variant, body, parts, swing=0.0, dangle=0.0, limp=0.0, marks=False):
    """One cell: the figure hanging from GRIP_AT."""
    rig = la.HANG_RIG[variant]
    cell = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    grip, pivot = design(rig["grip"]), design(rig["pivot"])
    off = lambda p, q: ((p[0] - q[0]) * S, (p[1] - q[1]) * S)                     # q -> p, screen pixels, unturned
    add = lambda p, v: (p[0] + v[0], p[1] + v[1])
    pivot_at = add(GRIP_AT, turned(off(pivot, grip), swing))                      # the arms carry the shoulder(s)
    angle = swing + rig["rest"] + dangle
    if variant == 1:
        for name, sh in zip(("g1_l", "g1_r"), rig["shoulders"]):
            sh_at = add(pivot_at, turned(off(design(sh), pivot), angle))          # where the body has taken this shoulder
            was = off(design(sh), grip)
            now = (sh_at[0] - GRIP_AT[0], sh_at[1] - GRIP_AT[1])
            put(cell, parts[name], grip, GRIP_AT, math.atan2(now[1], now[0]) - math.atan2(was[1], was[0]))
    else:
        put(cell, parts["g2_grip"], grip, GRIP_AT, swing)
    put(cell, body, pivot, pivot_at, angle)
    if variant == 2:                                                              # the limp arm is in front of the body
        limp_sh = design(rig["limp"])
        put(cell, parts["g2_limp"], limp_sh, add(pivot_at, turned(off(limp_sh, pivot), angle)), angle * rig["limp_follow"] + limp)
    if marks:
        for p, col in ((GRIP_AT, (255, 255, 255, 255)), (pivot_at, (90, 220, 255, 255))):
            x, y = int(p[0]), int(p[1])
            cell[y - 1:y + 2, x - 1:x + 2] = col
    return cell


def strip(out_dir):
    parts = la.hang_parts()
    rows = []
    labels = []
    for v in (1, 2):
        old = la.grab_set(v, rigged=False)[1]
        new = la.grab_set(v, rigged=True)[1]
        lim = la.HANG_RIG[v]["limit"]
        cells = []
        # the old frame as it is in the game now (its own grip on the same spot)
        old_cell = np.zeros((CELL[1], CELL[0], 4), np.uint8)
        put(old_cell, old[0], design(la.GRIP1 if v == 1 else la.GRIP2), GRIP_AT, 0.0)
        cells.append(old_cell)
        labels.append(f"grab{v}: now in the game")
        lo, hi = lim
        for d, lp, f in ((lo, 0.25, 3), (lo / 2, 0.12, 1), (0.0, 0.0, 0), (hi / 2, -0.12, 7), (hi, -0.25, 9)):
            cells.append(pose(v, new[f], parts, dangle=d, limp=lp if v == 2 else 0.0))
            labels.append("at rest" if d == 0 else f"dangle {math.degrees(d):+.0f} deg")
        cells.append(pose(v, new[0], parts, swing=0.6))
        labels.append("whipped: swing 34 deg, no dangle")
        cells.append(pose(v, new[0], parts, marks=True))
        labels.append("at rest, grip (white) and pivot (blue)")
        rows.append(cells)
    n = len(rows[0])
    sheet = Image.new("RGBA", (CELL[0] * n, (CELL[1] + 18) * 2), (70, 72, 82, 255))
    d = ImageDraw.Draw(sheet)
    for r, cells in enumerate(rows):
        for i, c in enumerate(cells):
            x, y = i * CELL[0], r * (CELL[1] + 18)
            d.line([(x + GRIP_AT[0], y), (x + GRIP_AT[0], y + CELL[1])], fill=(84, 86, 98, 255))     # plumb line under the pointer
            sheet.alpha_composite(Image.fromarray(c, "RGBA"), (x, y))
            d.text((x + 6, y + CELL[1] + 3), labels[r * n + i], fill=(230, 230, 230, 255))
    path = os.path.join(out_dir, "dangle_strip.png")
    sheet.save(path)
    # the parts alone, enlarged, for a look at their pixels
    ps = Image.new("RGBA", (4 * 110, 150), (70, 72, 82, 255))
    for i, (name, im) in enumerate(parts.items()):
        b = im.getchannel("A").getbbox()
        c = im.crop(b)
        c = c.resize((c.width * 3, c.height * 3), Image.NEAREST)
        ps.alpha_composite(c, (i * 110 + 10, 10))
    ps.save(os.path.join(out_dir, "dangle_parts.png"))
    print("wrote", path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    strip(sys.argv[1])
