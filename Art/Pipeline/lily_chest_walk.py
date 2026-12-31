"""The chest spider walks (Design/walker.md), side view: crossed pairs of legs take turns, each foot stands still on the ground while it
carries, the body bobs, tail and ear trail along, and now and then it blinks.
Usage: python -I lily_chest_walk.py <out_dir>   -> chest_walk.gif and chest_walk_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_spider as cs

FRAMES, MS = 16, 50
PATH, STANCE, LIFT = 24, 0.6, 6                                                       # ground covered per cycle; share of it a foot stands
PHASE = {"near front": 0.0, "far hind": 0.05, "near hind": 0.5, "far front": 0.55}
AHEAD = {"near front": -5, "far front": -3}                                           # the front feet land further ahead than they stand
BLINK = {4: 0.5, 5: 1.0, 6: 0.5}                                                      # in the second of the two cycles shown


def foot(t):
    """Where a foot is at t (0-1) of its cycle, from where it stands at rest: back with the ground, then up and ahead."""
    t, half = t % 1, PATH * STANCE / 2
    if t < STANCE:
        return -half + PATH * t, 0.0
    u = (t - STANCE) / (1 - STANCE)
    return half - 2 * half * (u - np.sin(2 * np.pi * u) / (2 * np.pi)), -LIFT * np.sin(np.pi * u)


def steps(t):
    """Every foot's move and the body's bob at t (0-1) of the cycle."""
    feet = {name: foot(t + p) for name, p in PHASE.items()}
    return {n: (x + AHEAD.get(n, 0), y) for n, (x, y) in feet.items()}, round(0.5 + 0.9 * np.cos(4 * np.pi * (t - 0.05)))


def walk(i, blink=0.0):
    t = i / FRAMES
    feet, bob = steps(t)
    points = cs.sway(cs.KEEL, cs.KEEL_FROM, 2 * np.pi * t, amount=0.24, lift=0.08)
    return cs.side(points, rest=cs.KEEL, feet=feet, bob=bob,
                   ear_up=118 + 9 * np.sin(4 * np.pi * t), reach=-3.5 + 1.5 * np.sin(2 * np.pi * t), blink=blink).px


def check():
    for name, p in PHASE.items():
        x = [foot(i / FRAMES + p) for i in range(FRAMES)]
        down = [(i, a) for i, (a, b) in enumerate(x) if b == 0]
        fixed = [(a - PATH * i / FRAMES) % PATH for i, a in down]
        assert max(abs((f - fixed[0] + PATH / 2) % PATH - PATH / 2) for f in fixed) < 0.01, f"{name} slides"
    for name in PHASE:
        knees = np.array([cs.leg_pose(name, *(lambda f, b: (f[name], b))(*steps(i / FRAMES)))[1] for i in range(FRAMES)])
        jump = np.hypot(*(knees - np.roll(knees, 1, 0)).T).max()
        print(name, "knee moves at most", round(float(jump), 1), "px a frame")
        assert jump < 7, f"{name}: the knee jumps {jump:.1f} px"
    for i in range(FRAMES * 4):
        down = [n for n, p in PHASE.items() if foot(i / FRAMES / 4 + p)[1] == 0]
        assert len(down) >= 2, f"only {down} on the ground"


def main(out):
    check()
    with ProcessPoolExecutor(6) as pool:
        first = [pool.submit(walk, i) for i in range(FRAMES)]
        shut = {i: pool.submit(walk, i, b) for i, b in BLINK.items()}
        first, shut = [j.result() for j in first], {i: j.result() for i, j in shut.items()}
    frames = first + [shut.get(i, f) for i, f in enumerate(first)]
    a = np.array(frames)[..., 3]
    assert not (a[:, 0].any() or a[:, :, 0].any() or a[:, :, -1].any()), "something leaves the canvas"
    font = ImageFont.truetype("arial.ttf", 20)
    lily = Image.open(os.path.join(HERE, "..", "..", "assets", "sprites", "lily", "idle_00.png")).convert("RGBA")
    z, w, h, top = 4, cs.W, cs.H, 34
    ground = top + (cs.GR + cs.UP + 2) * z
    gif = []
    for i, px in enumerate(frames):
        im = Image.new("RGBA", (w * z + 20 + 480, h * z + top + 10), (236, 232, 224, 255))
        d = ImageDraw.Draw(im)
        d.text((10, 8), "Walking", fill=(60, 44, 40), font=font)
        d.text((w * z + 30, 8), "Game size, beside her", fill=(60, 44, 40), font=font)
        for x0, x1, s in ((10, 10 + w * z, z), (w * z + 30, im.width - 10, 2)):
            d.line((x0, ground, x1, ground), fill=(180, 170, 158), width=2)
            for k in range(-1, (x1 - x0) // (PATH * s) + 1):                          # marks on the ground, going by
                x = x0 + round((k + i / FRAMES) * PATH) * s + 4 * s
                if x0 <= x <= x1 - 3 * s:
                    d.line((x, ground + 5, x + 3 * s, ground + 5), fill=(180, 170, 158), width=3)
        p = Image.fromarray(px, "RGBA")
        im.alpha_composite(p.resize((w * z, h * z), 0), (10, top))
        im.alpha_composite(lily.resize((lily.width * 2, lily.height * 2), 0), (w * z + 10, ground - 244))
        im.alpha_composite(p.resize((w * 2, h * 2), 0), (w * z + 170, ground - (cs.GR + cs.UP + 2) * 2))
        gif.append(im.convert("RGB"))
    pal = gif[0].quantize(255, dither=0)
    os.makedirs(out, exist_ok=True)
    q = [g.quantize(palette=pal, dither=0) for g in gif]
    q[0].save(os.path.join(out, "chest_walk.gif"), save_all=True, append_images=q[1:], duration=MS, loop=0)
    strip = Image.new("RGBA", (4 * w * 3, 2 * h * 3), (236, 232, 224, 255))
    for k in range(8):
        strip.alpha_composite(Image.fromarray(frames[k * 2], "RGBA").resize((w * 3, h * 3), 0), (k % 4 * w * 3, k // 4 * h * 3))
    strip.convert("RGB").save(os.path.join(out, "chest_walk_strip.png"))


if __name__ == "__main__":
    main(sys.argv[1])
