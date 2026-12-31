"""The chest spider dances (Design/walker.md): a stress test for its legs, arms, ears and tail. After the real dance: one arm folds up
beside the body with its claw in the air while the other punches straight out sideways, then they swap; the body leans toward the raised
claw. Left and right fit in one beat, and each pose is snapped to and held. Alone and with Lily aboard.
Usage: python -I lily_chest_rave.py <out_dir>   -> chest_rave.gif and chest_rave_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_spider as cs
import lily_strongbox as sb

CX, GR = cs.CX, cs.GR
PER_BEAT, MS = 12, 40                                                       # 125 beats a minute
# hip, knee, ankle, foot at rest, left side: lower knees than in the stills, or they hide the arms
FAR, NEAR = ((46, 60), (21, 54), (12, 74), (9, GR - 4)), ((47, 67), (30, 62), (21, 79), (18, GR))
# elbow, wrist, where the claw points: folded up / punched out
FOLD, PUNCH = ((33, 58), (32, 41), 92), ((33, 53), (15, 46), 174)


def lay(cv, layer, dx, dy):
    """Puts a layer drawn at rest onto the picture, moved by whole pixels."""
    px = np.roll(np.roll(layer.px, dy, 0), dx, 1)
    on = px[..., 3] > 0
    cv.px[on] = px[on]


def step(cv, rest, side, dx, dy, lift, far):
    """One leg: the hip goes with the body, the foot stays where it stands (or is lifted), the knee is worked out between them."""
    hip, knee, ankle, foot = (np.array(p, float) for p in rest)
    a, b = np.hypot(*(knee - hip)), np.hypot(*(ankle - knee))
    hip = hip + (dx * (1 if side == 0 else -1), dy)
    up = np.array((2.5 * lift, -9 * lift))
    foot, ankle = foot + up, ankle + up
    d = ankle - hip
    n = np.clip(np.hypot(*d), abs(a - b) + 0.1, a + b - 0.1)
    d /= np.hypot(*d)
    along = (a * a - b * b + n * n) / (2 * n)
    out = np.sqrt(max(0, a * a - along * along))
    across = np.array((d[1], -d[0])) * out
    knee = min((hip + d * along + across, hip + d * along - across), key=lambda k: k[1])   # the high side: a spider's arch
    pts = [(*p, 1) for p in (hip, knee, hip + d * n, foot)]
    pts = pts if side == 0 else cs.flip(pts)
    cs.leg(cv, *[tuple(p[:2]) for p in pts], far=far, both=False)
    return pts[3][:2]


def dance(frame, aboard):
    b = 2 * frame / PER_BEAT                                                          # one step to a side = 1
    swing = -np.tanh(2.4 * np.cos(np.pi * b)) / np.tanh(2.4)                          # -1 left, 1 right: snaps over, then holds
    dx, dy = round(8 * swing), round(5 * abs(np.cos(np.pi * b)) - 4)                 # low as it lands, high in between
    lifts = max(0, np.sin(np.pi * b)), max(0, -np.sin(np.pi * b))                    # the two crossed pairs of legs take turns
    cv, feet = cs.blank(), []
    layer = cs.blank()
    cs.keel(layer, (), cs.sway(cs.FRONT_TAIL, cs.FRONT_FROM, np.pi * b, amount=0.6, lift=0.35), first=6)
    lay(cv, layer, dx, dy)
    for s in (0, 1):
        feet.append(step(cv, FAR, s, dx, dy, lifts[1 - s], True))
    layer = cs.blank()
    sink = round(1 + np.cos(2 * np.pi * b - 0.9))                                    # she bounces in her seat a moment later
    cs.chest(layer, CX - 29, CX + 29, 24, 58, 44 if aboard else 24, opened=aboard,
             rider=sb.lily_seated()[:35 - sink] if aboard else None)
    lay(cv, layer, dx, dy)
    for s in (0, 1):
        feet.append(step(cv, NEAR, s, dx, dy, lifts[s], False))
    layer, hy = cs.blank(), 57
    cs.head(layer, CX, hy, 23, 19)
    flop = 26 * np.sin(np.pi * b)
    cs.small_ear(layer, CX - 19, hy - 11, 42 + flop, list)
    cs.small_ear(layer, CX - 19, hy - 11, 42 - flop, cs.flip)
    cs.eye(layer, hy - 8, r=8.5, look=(round(2 * swing), 0), upper=0.12 + 0.2 * abs(np.cos(np.pi * b)), lower=0.12)
    cs.snout(layer, hy + 8)
    sy = hy + 5
    for q, f in enumerate((list, cs.flip)):
        up = 0.5 + 0.5 * swing * (1 if q else -1)                                     # 1 = this claw is the raised one
        elbow, wrist = (tuple(np.array(FOLD[k]) * up + np.array(PUNCH[k]) * (1 - up)) for k in (0, 1))
        cs.form(layer, f([(48, sy, 4)]), "sb_dark")
        cs.arm(layer, (48, sy), elbow, wrist, FOLD[2] * up + PUNCH[2] * (1 - up), spread=26 + 22 * abs(swing), right=bool(q))
    lay(cv, layer, dx + round(2 * swing), dy)
    return cv.px, feet


def check(rows):
    """Nothing leaves the canvas, and a foot that carries the machine does not slide."""
    for row in rows:
        px = np.array([p for p, _ in row])[..., 3]
        assert not (px[:, 0].any() or px[:, :, 0].any() or px[:, :, -1].any()), "something leaves the canvas"
        feet = np.array([[tuple(map(float, f)) for f in feet] for _, feet in row])
        for i in range(4):
            floor = feet[:, i, 1].max()
            down = feet[feet[:, i, 1] > floor - 0.01, i, 0]
            assert len(down) >= len(row) // 2 and np.ptp(down) < 0.01, f"foot {i} slides"


def main(out):
    with ProcessPoolExecutor(4) as pool:                                              # one beat, which loops
        jobs = [[pool.submit(dance, i, aboard) for i in range(PER_BEAT)] for aboard in (False, True)]
        rows = [[j.result() for j in row] for row in jobs]
    check(rows)
    font = ImageFont.truetype("arial.ttf", 20)
    z, w, h, top = 4, 140, cs.H, 34
    gif = []
    for i in range(PER_BEAT):
        im = Image.new("RGBA", (2 * w * z + 40, h * z + top + 10), (236, 232, 224, 255))
        d = ImageDraw.Draw(im)
        for q, name in enumerate(("Crab rave", "With Lily aboard")):
            x = 10 + q * (w * z + 20)
            d.text((x, 8), name, fill=(60, 44, 40), font=font)
            ground = top + (GR + cs.UP + 2) * z
            d.line((x, ground, x + w * z, ground), fill=(180, 170, 158), width=2)
            p = Image.fromarray(rows[q][i][0], "RGBA").crop((0, 0, w, h))
            im.alpha_composite(p.resize((w * z, h * z), 0), (x, top))
        gif.append(im.convert("RGB"))
    pal = gif[0].quantize(255, dither=0)
    strip = Image.new("RGB", (3 * (gif[0].width // 2), 2 * (gif[0].height // 2)))
    for k in range(6):
        g = gif[k * 2]
        strip.paste(g.resize((g.width // 2, g.height // 2), 0), (k % 3 * (g.width // 2), k // 3 * (g.height // 2)))
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    os.makedirs(out, exist_ok=True)
    gif[0].save(os.path.join(out, "chest_rave.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    strip.save(os.path.join(out, "chest_rave_strip.png"))


if __name__ == "__main__":
    main(sys.argv[1])
