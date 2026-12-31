"""The chest spider's fast roll (Design/walker.md), side view: a wheel drops out of every foot while the claws fold up over it, it
crouches, launches with its nose up, rolls low and fast with tail and ears streaming, brakes nose down and stands up again.
Usage: python -I lily_chest_roll.py <out_dir>   -> chest_roll.gif and chest_roll_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_spider as cs

MS, FAST = 40, 9.0                                                                    # art px of ground per frame at full speed
STAND, OUT, CROUCH, LAUNCH, ROLL, BRAKE, IN, REST = 8, 8, 6, 12, 32, 12, 9, 6          # frames of each part
STARTS = np.cumsum([0, STAND, OUT, CROUCH, LAUNCH, ROLL, BRAKE, IN, REST])
FRAMES = int(STARTS[-1])
LOOP = 16                                                                             # the roll itself repeats after this many frames
STREAM = cs.KEEL[:5] + [(107, 49, 4.4), (119, 48, 3.7), (131, 47, 3), (141, 44, 2.3), (149, 40, 1.5)]      # the tail in the wind
SPREAD = {"near front": -9, "far front": -18, "near hind": 9, "far hind": 3}
DUST = ((222, 208, 186, 255), (206, 190, 166, 255))
BACK, INK, LINE = (236, 232, 224, 255), (60, 44, 40), (180, 170, 158)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def part(i, n):
    """How far part n is done at frame i (0-1)."""
    return (i - STARTS[n]) / (STARTS[n + 1] - STARTS[n])


def speed(i):
    return FAST * ease(part(i, 3)) * (1 - ease(part(i, 5)))


GONE = np.concatenate([[0], np.cumsum([speed(i) for i in range(FRAMES)])])             # ground covered before each frame


def pose(i):
    """Everything side() needs at frame i, as plain numbers."""
    out = ease(part(i, 1)) * (1 - ease(part(i, 6)))
    low = ease(part(i, 2)) * (1 - ease(part(i, 6)))
    wind = speed(i) / FAST
    push, stop = np.sin(np.pi * min(1, max(0, part(i, 3)))), np.sin(np.pi * min(1, max(0, part(i, 5))))
    beat = 2 * np.pi * (i - STARTS[4]) / LOOP
    fast = wind > 0.45
    turn = (-2 * np.pi * 3 * (i - STARTS[4]) / LOOP if fast else -GONE[i] / cs.WHEEL) % (2 * np.pi)
    lift = -2 * np.sin(np.pi * min(1, max(0, part(i, 1))))                             # it stretches a little as the wheels come out
    feet = {n: (round(x * low - (4 * stop if "front" in n else 0), 3), 0.0) for n, x in SPREAD.items()}
    shake = (0.5 + 0.5 * np.sin(2 * beat)) * wind
    return dict(feet=feet, bob=int(round(lift + 7 * low + shake + 1.5 * push)), roll=(round(out, 3), round(turn, 3), bool(fast)) if out > 0.02 else None,
                pitch=round(0.075 * push - 0.075 * stop, 4), ear_up=round(118 + 44 * wind + 5 * wind * np.sin(2 * beat) - 40 * stop, 2),
                reach=round(-4 - 8 * low + 2 * stop, 2), hand_up=round(2 * low + 2 * stop, 2), blink=round(0.3 * max(low * wind, stop), 2)), (
                round(wind, 3), round(float(beat % (2 * np.pi)), 4), round(float(stop), 3))


def draw(p, air):
    wind, beat, stop = air
    line = [tuple(np.array(a) * (1 - wind) + np.array(b) * wind) for a, b in zip(cs.KEEL, STREAM)]
    points = cs.sway(line, cs.KEEL_FROM, 2 * beat, amount=0.2 * wind, lift=0.35 * stop, lag=1.1)
    return cs.side(points, rest=cs.KEEL, **p).px


def puffs():
    """Dust as (frame it starts, place on the ground, size): at the hind wheels on the launch, at the front ones on braking."""
    rng, out = np.random.default_rng(7), []
    for i in range(FRAMES):
        for n, at, count in ((3, (92, 106), 2), (5, (36, 24), 2)):
            if 0.05 < part(i, n) < 0.8:
                out += [(i, rng.choice(at) + rng.uniform(-3, 3) - GONE[i], rng.uniform(1.6, 3.4), rng.uniform(0.2, 0.7)) for _ in range(count)]
        if 0 <= part(i, 4) < 1 and i % 2 == 0:
            out.append((i, 104 + rng.uniform(-2, 2) - GONE[i], rng.uniform(1, 2), rng.uniform(0.1, 0.4)))
    return out


def effects(i, w, x0, dust):
    """The air and the ground around it, w art px wide; x0 = canvas column 0 in it."""
    im = np.zeros((cs.H, w, 4), np.uint8)
    yy, xx = np.mgrid[0:cs.H, 0:w]
    for born, x, size, rise in dust:
        age = i - born
        if 0 <= age < 12:
            size = size * (1 + age * 0.12) * (1 - age / 12) ** 0.6
            x, y = x + GONE[i] + x0, cs.UP + cs.GR - 0.5 - rise * age
            d = np.hypot(xx - x, yy - y)
            on = (d <= size) & (yy <= cs.UP + cs.GR + 1)
            im[on] = DUST[0]
            im[on & (yy > y + size * 0.3)] = DUST[1]
    wind = speed(i) / FAST
    if wind > 0.7:                                                                    # streaks of air going by
        for k, (row, length) in enumerate(((20, 26), (44, 16), (62, 30), (88, 20))):
            x = int((k * 71 + 1.6 * GONE[i]) % (w + 60)) - 30
            im[row, max(0, x):max(0, min(w, x + length))] = DUST[1]
    return Image.fromarray(im, "RGBA")


def check(poses):
    knees, reach = {}, 0
    for i, (p, _) in enumerate(poses):
        for name, move in p["feet"].items():
            hip, knee, ankle, foot = cs.leg_pose(name, move, p["bob"])
            rest = cs.SIDE_LEGS[name]
            want = np.array(rest[2]) + move
            reach = max(reach, float(np.hypot(*(np.array(ankle) - want))))
            knees.setdefault(name, []).append(knee)
    jump = {n: round(float(np.hypot(*np.diff(np.array(k), axis=0).T).max()), 1) for n, k in knees.items()}
    print("furthest a foot is from its leg:", round(reach, 1), "| knees move at most", jump, "px a frame")
    assert reach < 1.5, "a leg does not reach its wheel"
    assert max(jump.values()) < 7, "a knee jumps"


def main(out):
    poses = [pose(i) for i in range(FRAMES)]
    check(poses)
    keys = [repr(p) for p in poses]
    with ProcessPoolExecutor(6) as pool:
        jobs = {k: pool.submit(draw, *p) for k, p in dict(zip(keys, poses)).items()}
        done = {k: j.result() for k, j in jobs.items()}
    print(FRAMES, "frames,", len(done), "different ones")
    a = np.array(list(done.values()))[..., 3]
    assert not (a[:, 0].any() or a[:, :, 0].any() or a[:, :, -1].any()), "something leaves the canvas"
    font = ImageFont.truetype("arial.ttf", 20)
    w, h, z, wide, top = cs.W, cs.H, 4, 290, 34
    ground, low = top + (cs.GR + cs.UP + 2) * z, top + h * z + 30 + (cs.GR + cs.UP + 2) * 2
    dust, x0, gif = puffs(), 60, []
    start = wide * 2 - w - 4                                                          # game size: it really crosses the picture
    for i in range(FRAMES):
        im = Image.new("RGBA", (wide * z, low + 20), BACK)
        d = ImageDraw.Draw(im)
        d.text((10, 8), "Fast roll", fill=INK, font=font)
        d.text((10, top + h * z + 4), "Game size, at its real speed", fill=INK, font=font)
        d.line((0, ground, im.width, ground), fill=LINE, width=2)
        d.line((0, low, im.width, low), fill=LINE, width=2)
        for k in range(-1, wide // 40 + 1):
            x = int(k * 40 + GONE[i] % 40) * z
            d.line((x, ground + 7, x + 6 * z, ground + 7), fill=LINE, width=4)
        p = Image.fromarray(done[keys[i]], "RGBA")
        fx = effects(i, wide, x0, dust)
        im.alpha_composite(fx.resize((wide * z, h * z), 0), (0, top))
        im.alpha_composite(p.resize((w * z, h * z), 0), (x0 * z, top))
        at = round(start - GONE[i])
        for pic, x in ((fx.crop((x0, 0, x0 + w, h)), at), (p, at)):
            im.alpha_composite(pic.resize((w * 2, h * 2), 0), (max(0, x * 2), low - (cs.GR + cs.UP + 2) * 2))
        gif.append(im.convert("RGB"))
    some = [int((STARTS[n] + STARTS[n + 1]) / 2) for n in (0, 1, 2, 3, 4, 5, 6)] + [int(STARTS[4] + 3)]
    strip = Image.new("RGB", (4 * 580, 2 * (ground + 20) // 2), BACK[:3])
    for k, i in enumerate(sorted(some)):
        g = gif[i].crop((0, 0, wide * z, ground + 20)).resize((580, (ground + 20) // 2), 0)
        strip.paste(g, (k % 4 * 580, k // 4 * ((ground + 20) // 2)))
    pal = Image.new("RGB", (gif[0].width, gif[0].height * 3))
    for k, i in enumerate((0, int(STARTS[3] + 6), int(STARTS[4] + 5))):
        pal.paste(gif[i], (0, k * gif[0].height))
    pal = pal.quantize(255, dither=0)
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    os.makedirs(out, exist_ok=True)
    gif[0].save(os.path.join(out, "chest_roll.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    strip.save(os.path.join(out, "chest_roll_strip.png"))
    print("travels", round(GONE[-1]), "art px; ends at", round(start - GONE[-1]))


if __name__ == "__main__":
    main(sys.argv[1])
