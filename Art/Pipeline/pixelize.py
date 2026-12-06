"""Turn Blender renders into pixel-art frames: shared crop, area downscale, one shared palette, hard alpha, 1px outline.

Usage: pixelize.py <out_dir> <height_px> <colors> <frame.png> [<frame.png> ...]
Also writes <out_dir>/sheet_x4.png (nearest-neighbour preview, 4x).
"""
import os
import sys

import numpy as np
from PIL import Image

out_dir, height, colors_arg = sys.argv[1], int(sys.argv[2]), sys.argv[3]
# frames: "path" or "name=path"; with a name the output file is <name>.png, otherwise frame_NN.png
specs = [a.split("=", 1) if "=" in a else [None, a] for a in sys.argv[4:]]
names = [s[0] for s in specs]
paths = [s[1] for s in specs]
# colors_arg: a number (median-cut palette built from the frames) or a text file of hex colours (fixed palette)
fixed_palette = None
if os.path.isfile(colors_arg):
    fixed_palette = np.array([[int(h.strip()[i:i + 2], 16) for i in (0, 2, 4)] for h in open(colors_arg) if h.strip()], dtype=np.uint8)
    colors = len(fixed_palette)
else:
    colors = int(colors_arg)
os.makedirs(out_dir, exist_ok=True)

frames = [Image.open(p).convert("RGBA") for p in paths]

# One crop box for the whole set so frames stay aligned (feet and body do not jitter)
boxes = [f.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox() for f in frames]
x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
scale = height / (y1 - y0)
size = (max(1, round((x1 - x0) * scale)), height)

small = []
for f in frames:
    c = f.crop((x0, y0, x1, y1))
    # premultiply before resizing so transparent edge pixels do not bleed their colour
    arr = np.asarray(c).astype(np.float32)
    a = arr[..., 3:4] / 255.0
    arr[..., :3] *= a
    pm = Image.fromarray(arr.astype(np.uint8), "RGBA").resize(size, Image.BOX)
    arr = np.asarray(pm).astype(np.float32)
    a = np.clip(arr[..., 3:4] / 255.0, 1e-4, 1)
    arr[..., :3] = np.clip(arr[..., :3] / a, 0, 255)
    small.append(arr)

# Shared palette from every opaque pixel of every frame
if fixed_palette is not None:
    palette = fixed_palette
else:
    opaque = np.concatenate([s[s[..., 3] > 128][:, :3] for s in small]).astype(np.uint8)
    strip = Image.fromarray(opaque.reshape(-1, 1, 3), "RGB")
    pal_img = strip.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = np.array(pal_img.getpalette()[: colors * 3], dtype=np.uint8).reshape(-1, 3)

def snap(rgb):
    d = ((rgb[..., None, :].astype(np.int32) - palette[None, None]) ** 2).sum(-1)
    return palette[d.argmin(-1)]

outline = np.array([40, 16, 20], dtype=np.uint8)
results = []
for i, s in enumerate(small):
    alpha = s[..., 3] > 128
    rgb = snap(s[..., :3])
    # work on a canvas with a 1px border so the outline fits outside the silhouette
    body = np.pad(alpha, 1)
    colour = np.pad(rgb, ((1, 1), (1, 1), (0, 0)))
    p2 = np.pad(body, 1)
    grow = p2[:-2, 1:-1] | p2[2:, 1:-1] | p2[1:-1, :-2] | p2[1:-1, 2:]
    edge = grow & ~body
    img = np.zeros(body.shape + (4,), dtype=np.uint8)
    img[..., :3] = np.where(body[..., None], colour, outline)
    img[..., 3] = np.where(body | edge, 255, 0)
    out = Image.fromarray(img, "RGBA")
    out.save(os.path.join(out_dir, f"{names[i]}.png" if names[i] else f"frame_{i:02d}.png"))
    results.append(out)

w, h = results[0].size
sheet = Image.new("RGBA", (w * len(results), h), (60, 60, 70, 255))
for i, r in enumerate(results):
    sheet.alpha_composite(r, (i * w, 0))
sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(os.path.join(out_dir, "sheet_x4.png"))
print(f"{len(results)} frames, {w}x{h}px each, {len(palette)} colours")
