"""The chest spider gives Lily something (Design/walker-visit.md, drawing 5): it lifts its own lid and rummages, takes the find out with both
hands and is proud of it, turns to her with it, stretches its arm and hands it over; then coins hop out of its snout into her pouch.
Usage: python -I lily_chest_gift.py <out_dir>   -> chest_gift.gif and chest_gift_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_faces as fc
import lily_chest_spider as cs
import lily_chest_turn as ct
from lily_chest_faces import CALM, OFF
from lily_chest_spider import CX, GR, H, UP, W, XX, YY, arm, blank, c
from lily_chest_turn import ease, lay

MS, WIDE, AT, HER = 50, 236, 150, 48                                                  # the picture's width; the machine's and Lily's middle in it
ART = os.path.join(HERE, "..", "..", "assets")
load = lambda *p: np.array(Image.open(os.path.join(ART, *p)).convert("RGBA"))
LILY = {n: load("sprites", "lily", n + ".png") for n in ["idle_00"] + [f"present_start_{i:02d}" for i in range(3)] + [f"present_{i:02d}" for i in range(8)]}
FIND = load("sprites", "lily", "find_diamond_00.png")
COIN = [load("ui", f"drackpop_{m}_{i}.png") for m in ("gold", "silver", "copper") for i in range(4)]
RIM = 24
HOLD = (41, 77, 50, 79, 8, 36)                                                        # both hands on the find, under the chin
SHOW = (40, 74, 50, 74, 12, 36)
IN = (33, 48, 45, 24, 80, 30)                                                         # hands over the rim, inside
# the parts of the scene, in frames
CALM_, OPEN, DIG, OUT, PROUD, TURN, REACH, GIVE, COINS, END = 8, 8, 26, 9, 18, 11, 8, 7, 26, 14
PARTS = np.cumsum([0, CALM_, OPEN, DIG, OUT, PROUD, TURN, REACH, GIVE, COINS, END])
FRAMES = int(PARTS[-1])
SIDE_HOLD = ((30, 69), (26, 78), (18, 78), 176)
FRONT_HOLD = (ct.ARM_FRONT[0], HOLD[:2], HOLD[2:4], HOLD[4])
FAR = np.array((-4.0, 63.0))                                                         # the claw at its furthest, toward her


def stamp(px, pic, x, y, x0=0, y0=0):
    """A picture with its middle at x, y (of a canvas whose first column and row are x0, y0)."""
    h, w = pic.shape[:2]
    a, b = int(round(y - h / 2)) - y0, int(round(x - w / 2)) - x0
    for r in range(h):
        for q in range(w):
            if pic[r, q, 3] and 0 <= a + r < px.shape[0] and 0 <= b + q < px.shape[1]:
                px[a + r, b + q] = pic[r, q]


def mix(a, b, k):
    return {q: (tuple(np.array(a[q]) + (np.array(b[q]) - np.array(a[q])) * k) if isinstance(a[q], tuple) else a[q] + (b[q] - a[q]) * k) for q in a}


def open_chest(gap, glow):
    """Its lid lifted by `gap` rows; dark inside, with light from the treasure."""
    def draw(layer):
        l = blank()
        cs.chest(l, CX - 29, CX + 29, RIM, 58, 24, taper=cs.TAPER)
        up = l.px.copy()
        up[UP + RIM:] = 0
        inside = (YY >= RIM - gap - 1) & (YY < RIM) & (np.abs(XX - CX) <= 27)
        l.px[:UP + RIM] = 0
        l.px[inside] = c("sb_dark", 3)
        if glow:
            for i, (dx, t) in enumerate(((-17, 0), (-8, 2), (1, 1), (9, 3), (18, 0))):
                h = 1 + (glow + t) % 3
                near = inside & (np.abs(XX - CX - dx) <= 4) & (YY >= RIM - h - 1)
                l.px[near] = c("sb_gold", 1)
                l.px[near & (np.abs(XX - CX - dx) <= 1)] = c("sb_gold", 0)
        for s in (-1, 1):                                                             # the struts it stands on
            l.px[inside & (np.abs(XX - CX - s * 26) < 1)] = c("sb_gold", 1)
        lay(layer, l)
        moved = np.roll(up, -gap, 0)
        layer.px[moved[..., 3] > 0] = moved[moved[..., 3] > 0]
    return draw


def from_front(i):
    """Up to the turn: the machine from the front, its hands in its own chest."""
    n = int(np.searchsorted(PARTS, i, "right")) - 1
    u = (i - PARTS[n]) / (PARTS[n + 1] - PARTS[n])
    calm = {**CALM}
    ready = {**CALM, "ear": (66, 66), "look": (0, -3), "upper": 0.0, "left": IN, "right": IN, "y": 2}
    gap, glow, item = 0, 0, None
    if n == 0:
        f = calm
    elif n == 1:
        f, gap = mix(calm, ready, ease(u * 1.2)), round(9 * ease(u * 1.6))
    elif n == 2:
        a = 2 * np.pi * i / 6
        f, gap, glow = dict(ready), 9 + (i // 3) % 2, 1 + i // 3
        f["left"] = (33 + np.sin(a), 48, 45 + 3 * np.sin(a), 24 + np.cos(a), 80, 30)
        f["right"] = (33 - np.sin(a), 48, 45 + 3 * np.cos(a), 24 - np.sin(a), 80, 30)
        f["y"], f["ear"] = 2 + (i // 3) % 2, (66 + 9 * np.sin(a), 66 - 9 * np.sin(a))
        f["look"] = (round(2 * np.sin(a / 2)), -3)
    elif n == 3:
        k = ease(u)
        f, gap, glow = mix(ready, {**CALM, "ear": (60, 60), "look": (0, 3), "left": HOLD, "right": HOLD, "upper": 0.1}, k), 9 if u < 0.7 else 5, 2 if u < 0.6 else 0
        item = (CX, RIM - 1 + (HOLD[3] - RIM + 1) * k)
    else:
        k = ease(min(1, u * 3)) * ease(min(1, (1 - u) * 4))
        hop = abs(np.sin(2 * np.pi * u * 1.5)) * k
        f = mix({**CALM, "ear": (60, 60), "look": (0, 3), "upper": 0.1, "left": HOLD, "right": HOLD}, {**CALM, "ear": (74, 74), "look": (0, 0),
                "upper": 0.0, "left": SHOW, "right": SHOW, "tail": 0.6}, k)
        f["y"], gap = -3 * hop, max(0, 5 - 2 * (i - PARTS[4]))
        if u > 0.85:
            f["ear"] = tuple(np.array(f["ear"]) + (np.array(CALM["ear"]) - f["ear"]) * (u - 0.85) / 0.15)
        item = (CX, HOLD[3] + (SHOW[3] - HOLD[3]) * k)

    def thing(hands):
        """What it holds goes behind the claws; what reaches into the chest is out of sight."""
        l = blank()
        if item:
            stamp(l.px, FIND, item[0], item[1], 0, -UP)
        keep = hands.px.copy()
        if n < 3:
            keep[(YY + round(f["y"]) < RIM - 1)] = 0
        lay(l, type("L", (), {"px": keep})())
        hands.px = l.px
    return fc.draw(f, 2 * np.pi * i * MS / 1100, chest=open_chest(gap, glow) if gap else None, item=thing)


def held(layer, deg):
    x, y = ct.goes((CX, HOLD[3]), (9, 78), deg)
    stamp(layer.px, FIND, x, y, 0, -UP)


def from_side(i):
    """From the turn on; returns the picture and where the claw's middle is (while the find is in it)."""
    if i < PARTS[6]:
        px, _ = ct.turned((i - PARTS[5]) / TURN, pose=(FRONT_HOLD, SIDE_HOLD), item=held)
        big = np.zeros((H, W + OFF, 4), np.uint8)
        big[:, OFF:] = px
        return big, None
    u, v, w = ((i - PARTS[k]) / (PARTS[k + 1] - PARTS[k]) for k in (6, 7, 8))
    k = ease(u) if u < 1 else 1 - ease(w * 3) if w > 0 else 1
    spit = max(0, np.sin(2 * np.pi * w * 3)) if 0.2 < w < 0.95 else 0
    wave = 2 * np.pi * (i - PARTS[6]) * MS / 1100
    px = cs.side(cs.sway(cs.KEEL, cs.KEEL_FROM, wave, amount=0.25 * min(1, u), lift=0.2 * k), rest=cs.KEEL, bob=round(k), hand=False,
                 ear_up=118 - 14 * k + 10 * spit, blink=0.55 * spit, pitch=-0.03 * k if w < 0.1 else 0.05 * spit).px
    big = np.zeros((H, W + 50, 4), np.uint8)                                          # more room on her side, for the arm
    big[:, 50:] = px
    start, end = np.array(SIDE_HOLD[2], float), FAR
    wrist = start + (end - start) * k
    if w > 0.4:                                                                       # and down to where the hand always is
        wrist = wrist + (np.array(ct.ARM_SIDE[2]) - start) * ease((w - 0.4) * 2)
    elbow = np.array(SIDE_HOLD[1]) + (np.array((11, 73)) - SIDE_HOLD[1]) * k
    shoulder = np.array((30, 69 + round(k)))
    l, sh = blank(), 30
    claw = wrist + (-10, 0)
    if v <= 0:
        stamp(l.px, FIND, claw[0] + sh, claw[1], 0, -UP)
    arm(l, tuple(shoulder + (sh, 0)), tuple(elbow + (sh, 0)), tuple(wrist + (sh, 0)), 176 - 8 * k, spread=36 + 20 * (0 < v <= 1))
    on = l.px[:, :W - 20, 3] > 0
    big[:, 50 - sh:50 - sh + W - 20][on] = l.px[:, :W - 20][on]
    return big, claw


def frame(i):
    im = np.zeros((H + 20, WIDE, 4), np.uint8)                                        # 20 rows more above, for what she holds up
    big, claw = (from_front(i), None) if i < PARTS[5] else from_side(i)
    x0 = AT - CX - (big.shape[1] - W)
    on = big[..., 3] > 0
    ys, xs = np.nonzero(on)
    ok = (xs + x0 >= 0) & (xs + x0 < WIDE)
    lost = int((~ok).sum())
    # Lily: she takes it with her arms going up over her head, as she does with a find of her own
    v = i - PARTS[7]
    name = "idle_00" if v < 0 else f"present_start_{min(2, v // 2):02d}" if v < 6 else f"present_{(v // 3) % 8:02d}"
    her = LILY[name]
    top = 20 + UP + GR - 121
    lx = HER - her.shape[1] // 2
    hy, hx = np.nonzero(her[..., 3])
    put_ = (hy + top >= 0) & (hy + top < im.shape[0]) & (hx + lx >= 0)
    im[hy[put_] + top, hx[put_] + lx] = her[hy[put_], hx[put_]]
    im[ys[ok] + 20, xs[ok] + x0] = big[ys[ok], xs[ok]]
    if v >= 0:                                                                        # the find on its way to her, then over her hands
        a = np.array((FAR[0] - 10 + AT - CX, FAR[1] + UP + 20))
        b = np.array((lx + 56.5, top + 11 - 5 + np.sin(i / 4)))
        k = ease(v / 6)
        p = a + (b - a) * k + (0, -10 * np.sin(np.pi * k))
        stamp(im, FIND, *p)
    for j in range(7):                                                                # the coins, one after another
        t = (i - PARTS[8] - 6 - 2.4 * j) / 10
        if 0 <= t < 1:
            a, b = np.array((AT - CX + 6, 65 + UP + 20)), np.array((HER + 14 - j % 3, top + 92))
            p = a + (b - a) * t + (0, -(20 + 5 * (j % 3)) * np.sin(np.pi * t))
            stamp(im, COIN[(j % 3) * 4 + (i + j) % 4], *p)
    return im, lost


def main(out):
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(frame, range(FRAMES), chunksize=4))
    lost = [i for i, (_, l) in enumerate(done) if l]
    z, top = 4, 34
    font = ImageFont.truetype("arial.ttf", 20)
    gif = []
    for im, _ in done:
        pic = Image.new("RGB", (WIDE * z, im.shape[0] * z + top - 40), (236, 232, 224))
        d = ImageDraw.Draw(pic)
        d.text((10, 8), "The gift", fill=(60, 44, 40), font=font)
        y = top - 40 + (GR + UP + 22) * z
        d.line((0, y, pic.width, y), fill=(180, 170, 158), width=2)
        p = Image.fromarray(im, "RGBA").resize((WIDE * z, im.shape[0] * z), 0)
        pic.paste(p, (0, top - 40), p)
        gif.append(pic)
    some = [PARTS[2] + 4, PARTS[3] + 4, PARTS[4] + 8, PARTS[5] + 5, PARTS[6] + 3, PARTS[7] - 1, PARTS[7] + 3, PARTS[8] + 14, PARTS[9] + 6]
    w, h = gif[0].width // 2, gif[0].height // 2
    strip = Image.new("RGB", (3 * w, 3 * h))
    for k, i in enumerate(some):
        strip.paste(gif[int(i)].resize((w, h), 0), (k % 3 * w, k // 3 * h))
    os.makedirs(out, exist_ok=True)
    strip.save(os.path.join(out, "chest_gift_strip.png"))
    pal = Image.new("RGB", (gif[0].width, gif[0].height * 2))
    pal.paste(gif[int(PARTS[4]) + 6], (0, 0)); pal.paste(gif[int(PARTS[8]) + 14], (0, gif[0].height))
    pal = pal.quantize(255, dither=0)
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    gif[0].save(os.path.join(out, "chest_gift.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    print(FRAMES, "frames; cut off at the picture's edge in", lost)


if __name__ == "__main__":
    main(sys.argv[1])
