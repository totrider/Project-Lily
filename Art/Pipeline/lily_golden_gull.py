"""The golden seagull (it now and then takes the regular one's place): the seagull of lily_birds.py in gold, its markings kept as steps of
brightness (white = pale champagne, grey wing = rich gold, dark tips = bronze), a sheen that runs over it and small sparkles.
The sheen moves every pixel up its own ramp of colours, so it stays pixel art.
Usage: python -I lily_golden_gull.py <out_dir>   -> golden_gull.png (stills), golden_gull.gif (in motion), for review.
The game's pictures are written by lily_birds.py, which calls write().
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_birds as lb
from lily_birds import H, W, shift

GOLD = {
    "white": ("fffce6", "ffe68a", "f4bc36", "7c4e08"),
    "grey": ("ffd24a", "e29e1c", "b57510", "623c06"),
    "tip": ("c08a24", "8a5a12", "5e3a0a", "301c04"),
    "yellow": ("ffb866", "f0801e", "b4500e", "5a2406"),
    "orange": ("ffa050", "e06c1a", "a6460e", "50200a"),
}
DEEP = "d08e18"                                 # the dark band every polished thing has just above its lower rim


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def golden(pose):
    keep = dict(lb.PAL)
    lb.PAL.update(GOLD)
    try:
        b = lb.chibi("seagull", pose)
    finally:
        lb.PAL.clear()
        lb.PAL.update(keep)
    px = b.px.copy()
    tones = [np.all(px[..., :3] == rgb(c), -1) & (px[..., 3] > 0) for c in GOLD["white"][:3]]
    dark = np.all(px[..., :3] == rgb(lb.PAL["black"][3]), -1) & (px[..., 3] > 0)
    glint = tones[0] & shift(dark, 1, 0) & shift(dark, -1, 0)
    pale = (tones[0] | tones[1] | tones[2]) & ~glint
    # polished like a ball of metal: a bright cap, a hard step down to deep gold below the middle, and light along the lower rim
    yy, xx = np.nonzero(b.head)
    cx, cy, rx, ry = xx.mean(), yy.mean(), np.ptp(xx) / 2 + .5, np.ptp(yy) / 2 + .5
    for y, x in zip(*np.nonzero(pale & b.head)):
        u, v = (x - cx) / rx, (y - cy) / ry
        k = v + .3 * u
        tone = GOLD["white"][0] if k < -.62 else GOLD["white"][1] if k < .28 else GOLD["white"][2] if k < .62 else DEEP
        if k >= .62 and u * u + v * v > .8:
            tone = GOLD["white"][1]
        px[y, x, :3] = rgb(tone)
    rest = pale & ~b.head
    low = rest & ~shift(rest, 0, -3) & shift(rest, 0, -1) & shift(rest, 0, 3)
    px[low, :3] = rgb(DEEP)
    px[rest & ~shift(rest, 0, -1) & shift(rest, 0, 4), :3] = rgb(GOLD["white"][1])
    return px


RAMPS = [[rgb(c) for c in GOLD["tip"][2::-1]] + [rgb("e8b04a")], [rgb(c) for c in GOLD["grey"][2::-1]] + [rgb("fff6c8")],
         [rgb(DEEP)] + [rgb(c) for c in GOLD["white"][2::-1]] + [(255, 255, 255)],
         [rgb(c) for c in GOLD["yellow"][2::-1]] + [rgb("fff0c0")], [rgb(c) for c in GOLD["orange"][2::-1]] + [rgb("ffe0a0")]]


def sheen(px, at):
    """at: how far along the slanting band is, 0 before the bill to 1 past the tail. A bright core, a thin echo behind it."""
    yy, xx = np.indices((H, W))
    d = xx + yy * 0.55 - (at * (W + 34) - 4)
    up = np.where(np.abs(d) <= 2.6, 2, np.where((np.abs(d) <= 4.4) | (np.abs(d + 8) <= 1), 1, 0))
    out = px.copy()
    for ramp in RAMPS:
        for i, c in enumerate(ramp):
            here = np.all(px[..., :3] == c, -1) & (px[..., 3] > 0)
            for k in (1, 2):
                out[here & (up == k), :3] = ramp[min(len(ramp) - 1, i + k)]
    return out


STAR = (((0, 0),), ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)),
        ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)))
LIFE = (0, 1, 2, 2, 1, 0)                       # small, bigger, biggest, and back


def star(im, x, y, age):
    if not 0 <= age < len(LIFE):
        return
    for i, (dx, dy) in enumerate(STAR[LIFE[age]]):
        if 0 <= x + dx < im.shape[1] and 0 <= y + dy < im.shape[0]:
            im[y + dy, x + dx] = (255, 255, 255, 255) if i == 0 and age in (1, 2, 3, 4) else (255, 214, 74, 255) if i < 5 else (226, 150, 24, 255)


# sparkles in one 48-step loop: (step, x, y in the picture); those of the trail stay behind and sink
ON_IT = ((3, 17, 14), (19, 34, 31), (30, 26, 26), (41, 11, 20))
TRAIL = ((0, 47, 30), (8, 44, 36), (15, 48, 26), (23, 45, 33), (31, 47, 29), (38, 44, 37))
LOOP, PAD = 48, 26


def frame(poses, step):
    """One step of the loop on a canvas with room behind for the trail."""
    px = poses[lb.POSES[2:][(0, 1, 2, 1)[step % 4]]]
    if step < 14:
        px = sheen(px, step / 13)
    im = np.zeros((H + 6, W + PAD, 4), np.uint8)
    im[:H, :W] = px
    for start, x, y in TRAIL:
        age = (step - start) % LOOP
        star(im, x + age * 3, y + age, age)
    for start, x, y in ON_IT:
        star(im, x, y, (step - start) % LOOP)
    return Image.fromarray(im, "RGBA")


NAME, SHEEN = "golden_seagull", 14


def write(out):
    """The game's pictures: every pose, and beside it a strip of the same with the sheen a step further along in each cell. The
    sparkles are drawn by the game (CritterWindow.Shine.cs)."""
    for pose in lb.POSES:
        px = golden(pose)
        Image.fromarray(px, "RGBA").save(os.path.join(out, f"critter_{NAME}_{pose}_00.png"))
        strip = np.concatenate([sheen(px, i / (SHEEN - 1)) for i in range(SHEEN)], 1)
        Image.fromarray(np.ascontiguousarray(strip), "RGBA").save(os.path.join(out, f"critter_{NAME}_{pose}-sheen_00.png"))


def main(out):
    os.makedirs(out, exist_ok=True)
    poses = {p: golden(p) for p in lb.POSES}
    slate, light, dark = (104, 126, 140, 255), (240, 242, 245, 255), (32, 34, 40, 255)

    z = 5
    st = Image.new("RGBA", (5 * W * z, 2 * H * z + 210), slate)
    for c, p in enumerate(lb.POSES):
        for r, im in enumerate((lb.picture("seagull", p, "bighead"), Image.fromarray(poses[p], "RGBA"))):
            st.alpha_composite(im.resize((W * z, H * z), 0), (c * W * z, r * H * z))
    for k in range(6):                                          # the sheen passing, game size, on three backgrounds
        im = frame(poses, k * 3 + 1)
        for r, bg in enumerate((slate, light, dark)):
            x, y = 10 + (k + r * 6) * 72, 2 * H * z + 40
            tile = Image.new("RGBA", (72, 120), bg)
            tile.alpha_composite(im.resize((im.width, im.height), 0).crop((0, 0, 72, H + 6)), (0, 30))
            st.alpha_composite(tile, (x, y))
    st.save(os.path.join(out, "golden_gull.png"))

    frames = []
    for step in range(LOOP):
        im, plain = frame(poses, step), lb.picture("seagull", lb.POSES[2:][(0, 1, 2, 1)[step % 4]], "bighead")
        f = Image.new("RGBA", (840, 420), slate)
        f.paste(light, (500, 0, 670, 420))
        f.paste(dark, (670, 0, 840, 420))
        f.alpha_composite(im.resize((im.width * 6, im.height * 6), 0), (20, 50))
        for x in (506, 676):
            f.alpha_composite(plain.resize((W * 2, H * 2), 0), (x, 70))
            f.alpha_composite(im.resize((im.width * 2, im.height * 2), 0), (x, 230))
        frames.append(f.convert("RGB").quantize(128, dither=Image.Dither.NONE))
    frames[0].save(os.path.join(out, "golden_gull.gif"), save_all=True, append_images=frames[1:], duration=60, loop=0)


if __name__ == "__main__":
    main(sys.argv[1])
