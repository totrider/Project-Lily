"""Each of her shields lying flat, seen from the side: what she slides on after a hard throw, and (turned over) holds above her head.
Made from the shield's own front picture, so a new shield needs no drawing: its long side lies along the ground, the face looks down and
curves up at both ends like a sled, and what shows of the face is a narrow strip of its lower half.

Usage: python -I lily_sled.py <out_dir>  -> sled_sheet.png (every shield flat, her riding it and holding it up)"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
RISE = 4            # how far the ends curve up
THICK = 6           # how much of the face shows at the middle
LONGEST = 56        # she must be able to stand on it and it must stay inside her window
# her stance on it: body still, near hand and far hand from their shoulders (facing left)
MIDDLE = 3          # its middle under her feet, from her near shoulder
RIDE = dict(frame=6, near=(-17, 1), far=(15, -7))


def flat(front):
    """The shield whose front picture this is, lying on its face (RGBA array)."""
    px = np.array(front)
    ys, xs = np.nonzero(px[..., 3] > 200)
    px = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if px.shape[0] > px.shape[1] * 1.15:                        # a tall one lies along its length
        px = np.rot90(px, 1).copy()
    h, w = px.shape[:2]
    n = min(w, LONGEST)
    line = (30, 24, 34, 255)
    out = np.zeros((THICK + RISE + 5, n, 4), dtype=np.uint8)
    for x in range(n):
        u = (x + 0.5) / n * 2 - 1
        up = RISE * abs(u) ** 2.2                               # the face curves away from the ground
        sx = min(w - 1, int(x * w / n))
        col = px[:, sx]
        solid = np.nonzero(col[:, 3] > 200)[0]
        if len(solid) == 0:
            continue
        a, b = solid[0], solid[-1]
        bottom = out.shape[0] - 2 - int(round(up))
        thick = max(1, bottom - (out.shape[0] - 2 - THICK - int(round(1.6 * abs(u) ** 3))))      # (both edges are one smooth curve)
        for k in range(thick):
            # from the near rim up over the boss: the rows just inside the outline
            t = a + 1 + (b - a - 2) * (0.12 + 0.38 * (k + 0.5) / thick)
            c = col[int(np.clip(round(t), a, b))].astype(float)
            c[:3] *= 1.0 if k > thick * 0.5 else 0.82           # the underside is in shade
            c[3] = 255
            out[bottom - thick + 1 + (thick - 1 - k), x] = np.clip(c, 0, 255)
        near = [col[k] for k in range(a, min(b, a + 5) + 1) if col[k, 3] > 200]
        rim = max(near, key=lambda c: int(c[0]) + int(c[1]) + int(c[2])).astype(float)
        rim[:3] = np.clip(rim[:3] * 1.12 + 8, 0, 255)
        rim[3] = 255
        out[bottom - thick, x] = rim                            # the edge toward her, lit
    solid = out[..., 3] > 0
    edge = np.zeros_like(solid)
    edge[1:] |= solid[:-1]
    edge[:-1] |= solid[1:]
    edge[:, 1:] |= solid[:, :-1]
    edge[:, :-1] |= solid[:, 1:]
    out[edge & ~solid] = line
    ys, _ = np.nonzero(out[..., 3])
    return out[ys.min():ys.max() + 1]


def write(out_dir, shields, sprites=None):
    """Called with the other weapon parts (lily_wield.write_parts), after the finds are drawn."""
    for s in shields:
        front = os.path.join(sprites or SPRITES, f"find_{s}_00.png")
        if not os.path.exists(front):
            front = os.path.join(SPRITES, f"find_{s}_00.png")
        Image.fromarray(flat(Image.open(front).convert("RGBA")), "RGBA").save(os.path.join(out_dir, f"wieldpart_flat{s[1:]}_00.png"))


def sheet(out_dir):
    import lily_bow as lbow
    import lily_finds as lf
    import lily_swing as lsw
    import lily_wield as lw
    cell = (150, 150)
    hold = json.load(open(os.path.join(SPRITES, "animations.json")))["present"]["hold"]
    ids = lw.SHIELDS
    sheet_ = Image.new("RGBA", (cell[0] * len(ids), cell[1] * 2), (120, 140, 150, 255))
    for i, s in enumerate(ids):
        pic = flat(Image.open(os.path.join(SPRITES, f"find_{s}_00.png")).convert("RGBA"))
        out = np.zeros((cell[1], cell[0], 4), dtype=np.uint8)
        ox, oy = 14, 14 - pic.shape[0] + 3               # (her soles a little inside it: she stands in the hollow)
        sn = lsw.shoulder(RIDE["frame"])
        sn = (sn[0] + ox, sn[1] + oy)
        parts = []
        for tone, sh, at in (("red_far", (sn[0] + .5, sn[1] + .5), RIDE["far"]), ("red", sn, RIDE["near"])):
            (u, up), (f, fp) = lbow.arm_parts(tone)
            el, au, af = lsw.two_bone(sh, (sh[0] + at[0], sh[1] + at[1]))
            parts.append(((u, up, sh, au), (f, fp, el, af)))
        for p in parts[0]:
            lsw.place(out, *p)
        lf.over(out, lsw.body_frame(RIDE["frame"], False), ox, oy)
        lf.over(out, pic, int(sn[0]) + MIDDLE - pic.shape[1] // 2, 122 + 14 - pic.shape[0])          # in front of her toes
        for p in parts[1]:
            lsw.place(out, *p)
        sheet_.alpha_composite(Image.fromarray(out, "RGBA"), (i * cell[0], 0))
        held = Image.open(os.path.join(SPRITES, "present_00.png")).convert("RGBA")
        sheet_.alpha_composite(held, (i * cell[0] + 14, cell[1] + 6))
        over = Image.fromarray(pic[::-1].copy(), "RGBA")
        x, y = hold
        sheet_.alpha_composite(over, (i * cell[0] + 14 + int(x) - over.width // 2, max(0, cell[1] + 6 + int(y) - over.height + 4)))
    sheet_.resize((sheet_.width * 2, sheet_.height * 2), 0).save(os.path.join(out_dir, "sled_sheet.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(sys.argv[1])
