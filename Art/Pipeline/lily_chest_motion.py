"""The chest spider's tail in motion (Design/walker.md): the side and the front view on the same beat, calm and happy.
Usage: python -I lily_chest_motion.py <out_dir>   -> chest_tail_motion.gif and chest_tail_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_spider as cs

FRAMES, MS = 24, 80
MOODS = (("Calm", 1, dict(amount=0.3)), ("Happy", 3, dict(amount=0.5, lift=0.3)))           # name, beats per loop, how it moves
BACK, INK = (236, 232, 224, 255), (60, 44, 40)


def views(frame, beats, how):
    phase = 2 * np.pi * frame * beats / FRAMES
    return (cs.side(cs.sway(cs.KEEL, cs.KEEL_FROM, phase, **how), rest=cs.KEEL).px,
            cs.front("curious", cs.sway(cs.FRONT_TAIL, cs.FRONT_FROM, phase, **how)).px)


def check(name, frames):
    """Only the tail may change from frame to frame, and it must stay on the canvas."""
    for what, f, x in (("side", [v[0] for v in frames], 90), ("front", [v[1] for v in frames], 76)):
        f = np.array(f)
        moved = (f != f[0]).any(axis=(0, 3))
        assert not moved[:, :x].any(), f"{name} {what}: something other than the tail moves"
        assert not f[:, 0, :, 3].any() and not f[:, :, -1, 3].any(), f"{name} {what}: the tail leaves the canvas"


def main(out):
    font = ImageFont.truetype("arial.ttf", 20)
    all_views = []
    with ProcessPoolExecutor(4) as pool:
        jobs = [[pool.submit(views, i, beats, how) for i in range(FRAMES // beats)] for _, beats, how in MOODS]
        drawn = [[j.result() for j in row] for row in jobs]
    for (name, _, _), some in zip(MOODS, drawn):
        n = len(some)
        check(name, some)
        all_views.append([some[i % n] for i in range(FRAMES)])
    z, w, h, top = 3, cs.W, cs.H, 34
    gif = []
    for i in range(FRAMES):
        im = Image.new("RGBA", (2 * w * z + 40, 2 * (h * z + top)), BACK)
        d = ImageDraw.Draw(im)
        for r, (name, _, _) in enumerate(MOODS):
            y = r * (h * z + top)
            for q in (0, 1):
                x = 10 + q * (w * z + 20)
                d.text((x, y + 8), f"{name}, {('from the side', 'from the front')[q]}", fill=INK, font=font)
                ground = y + top + (cs.GR + cs.UP + 2) * z
                d.line((x, ground, x + w * z, ground), fill=(180, 170, 158), width=2)
                im.alpha_composite(Image.fromarray(all_views[r][i][q], "RGBA").resize((w * z, h * z), 0), (x, y + top))
        gif.append(im.convert("RGB"))
    pal = gif[0].quantize(255, dither=0)
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    os.makedirs(out, exist_ok=True)
    gif[0].save(os.path.join(out, "chest_tail_motion.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    n = 6                                                                             # the strip: one beat of each, six moments
    im = Image.new("RGBA", (n * w * 2, 4 * h * 2), BACK)
    for r, (_, beats, _) in enumerate(MOODS):
        for k in range(n):
            for q in (0, 1):
                p = Image.fromarray(all_views[r][k * FRAMES // beats // n][q], "RGBA")
                im.alpha_composite(p.resize((w * 2, h * 2), 0), (k * w * 2, (r * 2 + q) * h * 2))
    im.convert("RGB").save(os.path.join(out, "chest_tail_strip.png"))


if __name__ == "__main__":
    main(sys.argv[1])
