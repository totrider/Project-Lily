"""Her wings for the game: the wish's (design E of lily_wings_regal.py) and the four crafted ones (lily_wings.py): the flap pictures, and where each wing
sits on every frame of her own art, so outfits and hats do not move them.
Usage: python -I lily_wings_export.py <assets/ui> [check.png]   -> wing_<set>_<wide|side|far>_NN.png, wings.json (+ a static check)
"""
import glob
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_wings_regal as regal
from lily_wings import SPRITES, c
import lily_wings as lw

FLAP = [0, -6, -13, -19, -13, -6]                    # degrees (negative: the tips go down)
KINDS = [("wide", 0.9), ("side", 0.85), ("far", 0.6)]
WIDE, SIDE, FAR = 0, 1, 2
SHOULDER = 39                                        # rows from the top of her head to her shoulders
FIXED = 66                                           # her shoulders' row where her hands are above her head
FRONT = ["idle", "walk", "fall", "fall_plain", "carried", "sitA", "sitB", "sitA_down", "sitB_down", "present",
         "present_start", "grab1", "grab1_start", "grab2", "grab2_start"]
SIDES = ["walk_side", "walkp_side", "silly_side", "sillyp_side", "shootbody_side", "shootbodyp_side", "swingbody_side", "swingbodyp_side"]
RAISED = ("present", "grab", "carried")


def frames(name):
    return [Image.open(p).convert("RGBA") for p in sorted(glob.glob(os.path.join(SPRITES, name + "_[0-9][0-9].png")))]


def head(im):
    """The top row of her head and the middle of its top."""
    a = im.getchannel("A").point(lambda v: 255 if v > 127 else 0)
    top = a.getbbox()[1]
    box = a.crop((0, top, im.width, top + 12)).getbbox()
    return top, (box[0] + box[2]) // 2


def place(name, i, n, top, mid, width):
    """The wings of one frame: [x, y, kind, mirrored, far side], the far one first."""
    if name in FRONT:
        y = FIXED if name.startswith(RAISED) else top + (37 if name.startswith("sit") else SHOULDER)
        return [[mid - 5, y, WIDE, 1, 0], [mid + 4, y, WIDE, 0, 0]]
    if name in SIDES:
        return [[mid + 6, top + 39, FAR, 0, 1], [mid + 3, top + SHOULDER + 2, SIDE, 0, 0]]
    # turning from the front to the side: the far wing goes from the other side of her to behind the near one
    early = i < n * 0.6
    far = [52, 66, FAR, 1, 1] if early else [66, 66, FAR, 0, 1]
    both = [far, [61, 66, WIDE if early else SIDE, 0, 0]]
    if name == "turn_r":                             # drawn already mirrored
        both = [[width - x, y, k, 1 - flip, tone] for x, y, k, flip, tone in both]
    return both


# set name -> (design, outline colour, canvas, root in it)
SETS = {"wings": (regal.sovereign, "1c0208", 92, (6, 58))}
SETS.update({"wings_" + n: (draw, line, 64, (6, 40)) for n, (_, draw, line) in zip(("drake", "angel", "golden", "crystal"), lw.DESIGNS)})


def pictures(name):
    draw, line, lw.N, lw.ROOT = SETS[name]
    return [[lw.wing(draw, line, turn, squeeze) for turn in FLAP] for _, squeeze in KINDS]


def main(out, check=None):
    sets, drawn = {}, {}
    for name in SETS:
        wings = drawn[name] = pictures(name)
        boxes = []
        for (kind, _), flap in zip(KINDS, wings):
            for i, im in enumerate(flap):
                im.save(os.path.join(out, f"wing_{name}_{kind}_{i:02d}.png"))
            b = [im.getbbox() for im in flap]
            boxes.append([min(x[0] for x in b) - lw.ROOT[0], min(x[1] for x in b) - lw.ROOT[1],
                          max(x[2] for x in b) - lw.ROOT[0], max(x[3] for x in b) - lw.ROOT[1]])
        sets[name] = {"root": list(lw.ROOT), "size": lw.N, "boxes": boxes}
    anims = {}
    for name in FRONT + SIDES + ["turn_l", "turn_r"]:
        art = frames(name)
        if not art:
            raise SystemExit("no frames for " + name)
        heads = [head(im) for im in art]
        mid = heads[0][1]                            # one column per animation, so the wings do not jitter
        anims[name] = [place(name, i, len(art), top, mid, art[0].width) for i, (top, _) in enumerate(heads)]
    for name in ("dance", "danceup"):                # an arm beside her head: its top is no guide, so as she stands, sinking with the beat
        anims[name] = [[[x, y + [0, 1, 2, 1][i % 4], k, flip, tone] for x, y, k, flip, tone in anims["idle"][0]] for i in range(8)]
    with open(os.path.join(out, "wings.json"), "w", newline="\n") as f:
        json.dump({"seconds": 0.17, "kinds": [k for k, _ in KINDS], "sets": sets, "anim": anims}, f, separators=(",", ":"))
    if check:
        for name in SETS:
            _, _, lw.N, lw.ROOT = SETS[name]
            sheet(drawn[name], anims, check.replace(".png", f"_{name}.png"))


def sheet(wings, anims, path):
    """Still picture of some poses as the game lays them out."""
    shown = [("idle", 0), ("walk_side", 0), ("walk_side", 3), ("turn_l", 2), ("turn_l", 6), ("turn_r", 3), ("sitA", 0),
             ("fall", 0), ("present", 0), ("grab1", 0), ("swingbody_side", 2), ("shootbody_side", 0)]
    cw, ch, s = 168, 168, 3
    out = Image.new("RGBA", (cw * s * 6, ch * s * 2), (58, 66, 88, 255))
    for n, (name, i) in enumerate(shown):
        f = frames(name)[i]
        cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ox, oy = (cw - f.width) // 2, ch - f.height - 4
        for x, y, kind, flip, tone in anims[name][i]:
            im = wings[kind][0]
            if tone:
                r, g, b, a = im.split()
                im = Image.merge("RGBA", [v.point(lambda p: int(p * 0.72)) for v in (r, g, b)] + [a])
            rx, ry = lw.ROOT
            if flip:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
                rx = lw.N - rx
            cell.alpha_composite(im, (ox + x - rx, oy + y - ry))
        cell.alpha_composite(f, (ox, oy))
        out.alpha_composite(cell.resize((cw * s, ch * s), Image.NEAREST), ((n % 6) * cw * s, (n // 6) * ch * s))
    out.save(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
