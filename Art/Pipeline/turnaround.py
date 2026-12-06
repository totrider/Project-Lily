"""Front and side views of Lily next to each other on shared horizontal guide lines, to check that the proportions agree.
Usage: python turnaround.py <out.png> [front head scale] [side variant]
The guide rows are the landmark heights of the FRONT base (the locked design); the side view must hit them too.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_base2 as lb
import lily_side as ls

out = sys.argv[1]
front_scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
side_variant = sys.argv[3] if len(sys.argv) > 3 else "U6"

lb.HEAD_SCALE = front_scale
front = lb.compose("S2")
ls.use_variant(side_variant)
side = ls.draw_side(None).image()

# landmark rows of the front base: (name, row)
LANDMARKS = [("skull top", 29), ("eyes", 40), ("chin", 55), ("shoulders", 61), ("bust", 70), ("waist", 79),
             ("belt", 88), ("crotch", 98), ("knee", 110), ("ankle", 117), ("ground", 126)]

S, top = 5, 14
fr, sd = front.crop((0, top, 72, 128)), side.crop((0, top, 72, 128))
w, h = 72 * S, (128 - top) * S
sheet = Image.new("RGBA", (w * 2 + 20, h), (60, 62, 72, 255))
sheet.alpha_composite(fr.resize((w, h), Image.NEAREST), (0, 0))
sheet.alpha_composite(sd.resize((w, h), Image.NEAREST), (w + 20, 0))
d = ImageDraw.Draw(sheet)
for name, y in LANDMARKS:
    yy = (y - top) * S
    d.line([(0, yy), (sheet.width, yy)], fill=(255, 255, 0, 110), width=1)
    d.text((2, yy - 11), name, fill=(255, 255, 0, 255))
sheet.save(out)


def extent(im):
    a = np.array(im)[..., 3] > 0
    ys = np.nonzero(a.any(axis=1))[0]
    return int(ys.min()), int(ys.max())


print("front rows", extent(front), "side rows", extent(side), "front head scale", front_scale, "side", side_variant)
