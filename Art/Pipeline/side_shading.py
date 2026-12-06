"""Shading experiments for the side view: static test sprites, a second to run, no Godot.
Usage: python side_shading.py <out dir>
Each idea takes the plain standing sprite (lily_side, variant U6) and adds depth to the plain red skin only; clothes, outlines and
the user's head drawing are left alone. Ideas:
  A  cast shadows      the near arm, bust, belt, pouch and chin throw one-to-two-pixel shadows onto what is behind them
  B  form bands        a lit band down the front of the torso, thighs and tail, a shade band down the back, in clean runs
  C  markings          scale patches and the cream belly like the front view
  D  rim light         a one-pixel bright rim on the back edge so the figure separates from any background
  E  all of the above
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_side as ls
from lily_pixels import MAT, rgb, grow

RED = [np.array(rgb(MAT["red"][i])) for i in range(4)]
CREAM = np.array(rgb(MAT["cream"][1]))
PATCH = np.array(rgb(MAT["patch"][1]))


def setup():
    ls.use_variant("U6")
    img = ls.draw_side(None).image()
    return np.array(img), {k: v.copy() for k, v in ls.LAST.items()}


def shifted(m, dx, dy):
    out = np.zeros_like(m)
    H, W = m.shape
    ys, xs = np.nonzero(m)
    ys, xs = ys + dy, xs + dx
    ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
    out[ys[ok], xs[ok]] = True
    return out


def is_col(a, c):
    return (a[..., :3] == c).all(axis=-1) & (a[..., 3] > 0)


def clean_runs(m, min_len=2):
    """Keep only pixels of m that have a neighbour of m above or below (no single stray pixels)."""
    return m & (np.roll(m, 1, 0) | np.roll(m, -1, 0))


def paint(a, m, col):
    a[m] = (*col, 255)


def idea_a(a, L):
    base = is_col(a, RED[1])
    body = base | is_col(a, RED[0]) | is_col(a, RED[2])
    rows = np.arange(a.shape[0])[:, None]
    # the near arm shadows the torso behind it: the arm's footprint shifted 2 right and 1 down, only on torso skin, not on the arm
    arm = L["near_arm"] | grow(L["near_arm"])
    sh = shifted(arm, 2, 1) & base & ~arm & L["torso"]
    paint(a, clean_runs(sh), RED[2])
    # the bust shadows the belly under it
    teal = np.zeros_like(base)
    for i in range(4):
        teal |= is_col(a, np.array(rgb(MAT["teal"][i])))
    sh2 = shifted(teal, 0, 2) & base & ~teal & (rows < 84)
    paint(a, clean_runs(sh2), RED[2])
    # the belt and pouch shadow the hip and thigh below them
    leather = is_col(a, np.array(rgb(MAT["leather"][1]))) | is_col(a, np.array(rgb(MAT["leather"][2])))
    sh3 = shifted(leather, 0, 2) & base & ~leather
    paint(a, clean_runs(sh3), RED[2])
    # the chin shadows the neck: base-red neck pixels right under the cream throat were already shaded by shade_neck; add one more row
    return a


def idea_b(a, L):
    base = is_col(a, RED[1])
    H, W = base.shape
    lit = np.zeros_like(base)
    dark = np.zeros_like(base)
    for name, w_lit, w_dark in (("torso", 1, 2), ("near_leg", 1, 2), ("far_leg", 0, 2), ("tail", 0, 2)):
        m = L[name] & base
        for y in range(H):
            xs = np.nonzero(m[y])[0]
            if len(xs) < 5:
                continue
            x0, x1 = xs.min(), xs.max()
            for x in xs:
                if x - x0 < w_lit:
                    lit[y, x] = True
                if x1 - x < w_dark:
                    dark[y, x] = True
    paint(a, clean_runs(lit), RED[0])
    paint(a, clean_runs(dark & ~lit), RED[2])
    return a


def idea_c(a, L):
    base = is_col(a, RED[1])
    # cream belly strip down the front of the belly, between the bust and the belt, 2 px wide, hugging the front edge
    for y in range(80, 88):
        xs = np.nonzero((L["torso"] & base)[y])[0]
        if len(xs) > 5:
            for x in range(xs.min() + 1, xs.min() + 3):
                if base[y, x]:
                    a[y, x] = (*CREAM, 255)
    # scale patches: shoulder, hip, thigh and tail (small 2x2 blobs, kept off the edges)
    spots = []
    for name, ys_ in (("near_leg", (101, 106, 112)), ("tail", (97,)), ("torso", (90,))):
        for y in ys_:
            xs = np.nonzero(L[name][y])[0]
            if len(xs) > 6:
                spots.append((y, int(np.median(xs)) + (1 if name != "tail" else 0)))
    for y, x in spots:
        for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1)):
            if base[y + dy, x + dx]:
                a[y + dy, x + dx] = (*PATCH, 255)
    return a


def idea_d(a, L):
    base = is_col(a, RED[1]) | is_col(a, RED[2])
    out = np.zeros_like(base)
    for name in ("torso", "near_leg", "far_leg", "tail", "near_arm"):
        m = L[name] & base
        for y in range(m.shape[0]):
            xs = np.nonzero(m[y])[0]
            if len(xs) > 3:
                out[y, xs.max()] = True
                if name in ("torso", "near_leg"):
                    out[y, xs.max() - 1] = True
    paint(a, clean_runs(out) & (np.arange(a.shape[0])[:, None] > 60), RED[0])
    return a


IDEAS = {"A": [idea_a], "B": [idea_b], "C": [idea_c], "D": [idea_d], "E": [idea_a, idea_b, idea_c, idea_d]}

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    base_a, L = setup()
    panels = [("plain", base_a)]
    for name, fns in IDEAS.items():
        a = base_a.copy()
        for fn in fns:
            a = fn(a, L)
        panels.append((name, a))
        Image.fromarray(a).save(os.path.join(out, f"side_shade_{name}.png"))
    S, box = 6, (8, 28, 72, 128)
    w, h = (box[2] - box[0]) * S, (box[3] - box[1]) * S
    sheet = Image.new("RGBA", ((w + 12) * len(panels), h + 22), (60, 62, 72, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, a) in enumerate(panels):
        im = Image.fromarray(a).crop(box).resize((w, h), Image.NEAREST)
        sheet.alpha_composite(im, (i * (w + 12), 22))
        d.text((i * (w + 12) + 4, 4), name, fill=(255, 255, 0, 255))
    sheet.save(os.path.join(out, "shading.png"))
    print("done", sheet.size)
