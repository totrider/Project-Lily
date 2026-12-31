"""The chest spider dances (Design/walker.md): two dances after two shots of the crab rave, both kept (the user's wish), and a stress test
for its legs, arms, ears and tail. Each pose is snapped to and held, the feet stay planted. Alone and with Lily aboard.
rave: it rears up on stretched legs and throws both claws in the air (one straight up, one up and out), then crashes almost to the floor
and both claws come down on it, one reaching out to the side; the next time on the other side. Up and down fit in one beat.
shuffle: one arm folds up beside the body, claw in the air, while the other punches straight out sideways, then they swap; the body leans
toward the raised claw. Left and right fit in one beat.
Usage: python -I lily_chest_rave.py <out_dir>   -> chest_rave.gif, chest_shuffle.gif and a strip of each. Nothing here goes into the game yet.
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
# the left arm as angles of upper arm, forearm and claw (90 = up, 180 = straight out, 270 = down); it swings round its joints
UP_STRAIGHT, UP_OUT = np.array((116, 97, 92)), np.array((142, 128, 150))
DOWN_OUT, DOWN_NEAR = np.array((165, 206, 245)), np.array((132, 252, 268))
UPPER, FORE, HAND = 17, 18, 11
# the shuffle's left arm: elbow, wrist, where the claw points, folded up / punched out
FOLD, PUNCH = ((33, 58), (32, 41), 92), ((33, 53), (15, 46), 174)
FLOOR = GR + 1                                                                        # where the claws' tips come down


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


def shuffle(frame, aboard):
    """The quick one: left and right fit in one beat."""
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
    return cv.px, feet, None


def rave(frame, aboard):
    """The big one: from the air down to the floor and up again in one beat."""
    t = frame / PER_BEAT                                                              # up on 0 and 1, down on 0.5 and 1.5
    k = 0.5 + 0.5 * np.tanh(2.2 * np.cos(2 * np.pi * t)) / np.tanh(2.2)               # 1 = reared up, 0 = down on the floor
    speed = np.sin(2 * np.pi * t)                                                     # 1 = falling, -1 = rising
    high, low = np.cos(np.pi * t), np.sin(np.pi * t)                                  # which side: 1 left, -1 right
    dx, dy = round(4 * low * (1 - k) - 4 * high * k), round(12 - 17 * k)
    hop = 0.7 * max(0, -speed) ** 2                                                   # one crossed pair of legs hops as it comes up
    lifts = (hop, 0) if t % 2 < 1 else (0, hop)
    cv, feet, tips = cs.blank(), [], []
    layer = cs.blank()
    cs.keel(layer, (), cs.sway(cs.FRONT_TAIL, cs.FRONT_FROM, np.pi * t, amount=0.45, lift=0.3 + 0.45 * speed), first=6)
    lay(cv, layer, dx, dy)
    for s in (0, 1):
        feet.append(step(cv, FAR, s, dx, dy, lifts[1 - s], True))
    layer = cs.blank()
    sink = round(1.5 + 1.5 * np.cos(2 * np.pi * (t - 0.62)))                          # she is pressed into her seat as it lands
    cs.chest(layer, CX - 29, CX + 29, 24, 58, 42 if aboard else 24, opened=aboard,
             rider=sb.lily_seated()[:35 - sink] if aboard else None)
    lay(cv, layer, dx, dy)
    for s in (0, 1):
        feet.append(step(cv, NEAR, s, dx, dy, lifts[s], False))
    layer, hy = cs.blank(), 57
    cs.head(layer, CX, hy, 23, 19)
    for f in (list, cs.flip):
        cs.small_ear(layer, CX - 19, hy - 11, 40 + 38 * speed, f)                     # the ears trail behind
    cs.eye(layer, hy - 8, r=8.5, look=(round(-2 * low * (1 - k)), round(3 - 6 * k)), upper=0.04 + 0.26 * (1 - k), lower=0.12 * (1 - k))
    cs.snout(layer, hy + 8)
    tilt = round(2 - 5 * k)                                                           # the head goes back as it rears, down as it lands
    for q, f in enumerate((list, cs.flip)):
        m = -1 if q else 1
        a = lambda one, other, side: other + (one - other) * (0.5 + 0.5 * m * side)
        up, fore, claw = np.radians(a(UP_STRAIGHT, UP_OUT, high) * k + a(DOWN_OUT, DOWN_NEAR, low) * (1 - k))
        joint = np.array((48, hy + 5.0))
        elbow = joint + UPPER * np.array((np.cos(up), -np.sin(up)))
        wrist = elbow + FORE * np.array((np.cos(fore), -np.sin(fore)))
        tip = wrist[1] - HAND * np.sin(claw) + dy + tilt
        wrist[1] -= max(0, tip - FLOOR)                                               # never through the floor
        tips.append(min(tip, FLOOR))
        cs.form(layer, f([(*joint, 4)]), "sb_dark")
        cs.arm(layer, tuple(joint), tuple(elbow), tuple(wrist), np.degrees(claw), spread=30 + 16 * k, right=bool(q))
    lay(cv, layer, dx, dy + tilt)
    return cv.px, feet, tips


DANCES = (("rave", "Crab rave", rave, 2), ("shuffle", "Side shuffle", shuffle, 1))        # file, title, how, beats in a loop


def check(name, rows):
    """Nothing leaves the canvas, a foot that carries the machine does not slide, and the rave's claws go from the air to the floor."""
    for row in rows:
        px = np.array([r[0] for r in row])[..., 3]
        assert not (px[:, 0].any() or px[:, :, 0].any() or px[:, :, 139:].any()), f"{name}: something leaves the canvas"
        feet = np.array([[tuple(map(float, f)) for f in r[1]] for r in row])
        for i in range(4):
            floor = feet[:, i, 1].max()
            down = feet[feet[:, i, 1] > floor - 0.01, i, 0]
            assert len(down) >= len(row) // 2 and np.ptp(down) < 0.01, f"{name}: foot {i} slides"
        if row[0][2] is not None:
            tips = np.array([r[2] for r in row])
            for at in (PER_BEAT // 2, PER_BEAT * 3 // 2):
                assert (tips[at] > FLOOR - 3).all(), f"{name}: a claw stays off the floor: {tips[at]}"


def save(out, file, title, rows):
    font = ImageFont.truetype("arial.ttf", 20)
    z, w, h, top = 4, 140, cs.H, 34
    gif = []
    for i in range(len(rows[0])):
        im = Image.new("RGBA", (2 * w * z + 40, h * z + top + 10), (236, 232, 224, 255))
        d = ImageDraw.Draw(im)
        for q, name in enumerate((title, "With Lily aboard")):
            x = 10 + q * (w * z + 20)
            d.text((x, 8), name, fill=(60, 44, 40), font=font)
            ground = top + (GR + cs.UP + 2) * z
            d.line((x, ground, x + w * z, ground), fill=(180, 170, 158), width=2)
            p = Image.fromarray(rows[q][i][0], "RGBA").crop((0, 0, w, h))
            im.alpha_composite(p.resize((w * z, h * z), 0), (x, top))
        gif.append(im.convert("RGB"))
    few = gif[::3]
    strip = Image.new("RGB", (4 * (gif[0].width // 2), -(-len(few) // 4) * (gif[0].height // 2)))
    for k, g in enumerate(few):
        strip.paste(g.resize((g.width // 2, g.height // 2), 0), (k % 4 * (g.width // 2), k // 4 * (g.height // 2)))
    pal = gif[0].quantize(255, dither=0)
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    gif[0].save(os.path.join(out, f"chest_{file}.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    strip.save(os.path.join(out, f"chest_{file}_strip.png"))


def main(out):
    os.makedirs(out, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        jobs = [[[pool.submit(how, i, aboard) for i in range(beats * PER_BEAT)] for aboard in (False, True)] for _, _, how, beats in DANCES]
        for (file, title, _, _), pair in zip(DANCES, jobs):
            rows = [[j.result() for j in row] for row in pair]
            check(title, rows)
            save(out, file, title, rows)


if __name__ == "__main__":
    main(sys.argv[1])
