"""The sync (Design/walker-visit.md): the chest spider holds out its hand, Lily turns to it, hesitates and puts hers on it. Light runs from
the hands to its eye and along its keel to the tail, three times, and eye and tail light up together. Then it copies her: she waves, it
waves a beat late.
Usage: python -I lily_chest_sync.py <out_dir>   -> chest_sync.gif and chest_sync_strip.png. Nothing here goes into the game yet.
"""
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_spider as cs
import lily_chest_turn as ct
from lily_chest_spider import CX, GR, H, UP, W, arm, blank
from lily_chest_turn import ease
from lily_swing import place

MS, WIDE, AT, HER, TOP = 50, 236, 150, 65, 20                                         # as in the gift; TOP = rows more above
FROM = 52                                                                             # where she stands before she steps up to it
SPRITES = os.path.join(HERE, "..", "..", "assets", "sprites", "lily")
load = lambda n: np.array(Image.open(os.path.join(SPRITES, n + ".png")).convert("RGBA"))
RIG = json.load(open(os.path.join(SPRITES, "animations.json"), encoding="utf-8"))
BOW, FEET = RIG["bow_rig"], RIG["feet_row"]
PIC = {n: load(n) for n in ["idle_00", "shootbodyp_side_00"] + [f"turn_r_{i:02d}" for i in range(8)] + [f"walkp_side_{i:02d}" for i in range(12)]}
PART = {n: load(f"bowpart_{n}_00") for n in ("uppernear", "forenear", "upperfar", "forefar")}
HER_W = PIC["idle_00"].shape[1]
LIGHT, WHITE = np.array((138, 236, 176)), np.array((236, 255, 244))
OFFER, TURN, DOUBT, TOUCH, SYNC, LET_GO, COPY, END = 14, 20, 22, 8, 54, 10, 40, 12     # frames of each part
PARTS = np.cumsum([0, OFFER, TURN, DOUBT, TOUCH, SYNC, LET_GO, COPY, END])
FRAMES, PULSE = int(PARTS[-1]), SYNC // 3
MEET = np.array((-9.0, 44.0))                                                         # where the hands touch, in the machine's columns and rows


def part(i, n):
    return (i - PARTS[n]) / (PARTS[n + 1] - PARTS[n])


def to_scene(p):
    """From the machine's columns and rows to the picture's."""
    return np.array((p[0] + AT - CX, p[1] + UP + TOP))


def her_shoulder():
    x, y = BOW["near_shoulder"]
    return np.array((HER + HER_W / 2 - x, y + UP + TOP + GR - FEET))                  # (the drawing faces left and is mirrored)


def lily_side(hand, glow):
    """Her from the side, facing right, her near hand at a place in the picture (None = hanging); glow: 0-1, the light in her eye."""
    body = PIC["shootbodyp_side_00"]
    h, w = body.shape[:2]
    out, pad = np.zeros((h, w + 80, 4), np.uint8), 40
    left = lambda p: np.array((HER + w / 2 - p[0] + pad, p[1] - (UP + TOP + GR - FEET)))   # picture -> the drawing that faces left

    def limb(side, shoulder, target):
        s = np.array(shoulder) + (pad, 0)
        u, f = BOW["upper"], BOW["fore"] + BOW["hand"]
        d = target - s
        n = np.clip(np.hypot(*d), abs(u - f) + 0.1, u + f - 0.1)
        a = math.acos(np.clip((u * u + n * n - f * f) / (2 * u * n), -1, 1))
        base = math.atan2(d[1], d[0])
        elbow = min((s + u * np.array((math.cos(base + k * a), math.sin(base + k * a))) for k in (-1, 1)), key=lambda e: -e[1])   # it hangs low
        turn = lambda v: math.atan2(v[1], v[0]) - math.pi / 2                         # the parts are drawn hanging down
        place(out, PART["fore" + side], BOW["pivots"]["fore" + side], elbow, turn(target - elbow))
        place(out, PART["upper" + side], BOW["pivots"]["upper" + side], s, turn(elbow - s))
        return elbow

    limb("far", BOW["far_shoulder"], np.array(BOW["far_shoulder"]) + (pad + 3, 22.5))
    on = body[..., 3] > 0
    out[:, pad:pad + w][on] = body[on]
    if glow:
        rgb = out[:52, :, :3].astype(int)
        green = (rgb[..., 1] > rgb[..., 0] + 40) & (rgb[..., 1] > rgb[..., 2] + 20) & (out[:52, :, 3] > 0)
        out[:52][green, :3] = (rgb[green] + (WHITE - rgb[green]) * glow * 0.7).astype(np.uint8)
    near = np.array(BOW["near_shoulder"])
    limb("near", near, left(hand) if hand is not None else near + (pad - 2, 22.5))
    return out[:, ::-1], HER - w // 2 - pad


def hands(i):
    """Where her hand is (picture; None = hanging), and the machine's elbow, wrist, the way its claw points, how far it is spread."""
    low = her_shoulder() + (6, 22)
    meet = to_scene(MEET)
    rest = ((24.4, 77), (15.5, 75), 168, 34)
    offer = ((14, 66), (0.5, 50), 150, 52)
    clasp = ((14, 66), (0.5, 50), 150, 26)
    blend = lambda a, b, k: tuple(np.array(p, float) + (np.array(q, float) - np.array(p, float)) * k for p, q in zip(a, b))
    n = int(np.searchsorted(PARTS, i, "right")) - 1
    u = part(i, n)
    if n == 0:
        return None, blend(rest, offer, ease(u * 1.5))
    if n == 1:
        return None, offer
    if n == 2:                                                                        # half way, back a little, then all the way
        k = np.interp(u, (0, 0.3, 0.5, 0.65, 1), (0, 0.62, 0.62, 0.42, 1))
        return low + (meet - low) * k + (0, -3 * np.sin(np.pi * k)), offer
    if n == 3:
        return meet, blend(offer, clasp, ease(u * 1.5))
    if n == 4:
        return meet, clasp
    if n == 5:
        return meet + (low - meet) * ease(u), blend(clasp, rest, ease(u))
    if n == 6:                                                                        # she waves; it does the same a beat later
        s = her_shoulder()

        def her(f):
            k = ease(f / 6) * ease((COPY - 12 - f) / 6)
            return low + (s + (16 + 4 * np.sin(f * 0.75), -13) - low) * k

        f = i - PARTS[6]
        g = f - 9
        k = ease(g / 6) * ease((COPY - 12 - g) / 6)
        sw = np.sin(g * 0.75)
        up = ((12, 67), (2 - 3 * sw, 49), 100 + 22 * sw, 46)
        return her(f), blend(rest, up, k)
    return None, rest


def pulse(i):
    """How bright eye and tail are (0-1), and how far the light on its way to them has come (0-1, None = there is none)."""
    if not PARTS[4] <= i < PARTS[6]:
        return 0.0, None
    f = i - PARTS[4]
    if f >= SYNC:
        return max(0.0, 0.5 - (f - SYNC) / 14), None
    k, n = (f % PULSE) / PULSE, f // PULSE
    strong = (0.6, 0.8, 1.0)[n]
    way = k / 0.45
    left = max(0, 0.4 - 1.2 * k) if n else 0                                          # what is left of the pulse before
    return max(left, strong * min(1, max(0, way - 0.9) * 6) * (1 - 0.6 * max(0, (k - 0.6) / 0.4))), way if way < 1 else None


def light(px, x, y, r, strength):
    """A glow in two clear steps, no soft blur."""
    yy, xx = np.mgrid[0:px.shape[0], 0:px.shape[1]]
    d = np.hypot(xx - x, yy - y)
    rgb = px[..., :3].astype(float)
    ground = (px[..., :3] == (236, 232, 224)).all(-1)
    for size, part_ in ((r, 0.3), (r * 0.62, 0.34)):
        m = d <= size
        k = part_ * strength
        rgb[m & ground] += (LIGHT - rgb[m & ground]) * k
        rgb[m & ~ground] += np.array((60, 130, 80)) * k                               # on metal it adds light and takes no colour away
    px[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)


def along(points, u):
    p = np.array(points, float)
    s = np.append(0, np.cumsum(np.hypot(*np.diff(p, axis=0).T)))
    return np.array([np.interp(u * s[-1], s, p[:, q]) for q in (0, 1)])


def frame(i, alone=False):
    """alone = without her and without the last ring (the game draws those itself)."""
    bright, way = pulse(i)
    hand, (elbow, wrist, point, spread) = hands(i)
    im = np.zeros((H + TOP, WIDE, 4), np.uint8)
    im[...] = (236, 232, 224, 255)
    # Lily
    if i < PARTS[1]:
        her, x0 = PIC["idle_00"], FROM - HER_W // 2
    elif i < PARTS[2]:
        f = i - PARTS[1]                                                              # turns to it, then a few steps up to it
        if f < 8:
            her, x0 = PIC[f"turn_r_{f:02d}"], FROM - HER_W // 2
        else:
            her = PIC[f"walkp_side_{int((f - 8) * 0.6 + RIG.get('walkp_side', {}).get('turn_frame', 0)) % 12:02d}"][:, ::-1]
            x0 = round(FROM + (HER - FROM) * (f - 7) / (TURN - 8)) - HER_W // 2
    else:
        her, x0 = lily_side(hand, bright)
    y0 = TOP + UP + GR - FEET
    ys, xs = np.nonzero(her[..., 3] * (not alone))
    ok = (ys + y0 >= 0) & (ys + y0 < im.shape[0]) & (xs + x0 >= 0)
    im[ys[ok] + y0, xs[ok] + x0] = her[ys[ok], xs[ok]]
    # the machine
    beat = 2 * np.pi * i * MS / 1100
    after = i >= PARTS[5]
    late = np.sin(max(0, i - PARTS[6] - 9) * 0.75) if PARTS[6] + 9 <= i < PARTS[7] else 0
    ear = 118 - (34 * ease(part(i, 0)) if i < PARTS[3] else 34 - 26 * min(1, bright * 1.5) if not after else 34 - 34 * ease(part(i, 5))) + 10 * late
    tail = cs.sway(cs.KEEL, cs.KEEL_FROM, beat, amount=0.18, lift=0.1 + 0.3 * bright)
    blink = 0.9 if i in (PARTS[2] + 8, PARTS[5] + 5, PARTS[5] + 6) else 0.0
    bob = int(i in range(PARTS[6] + 14, PARTS[7]) and late > 0.3)
    cv = blank()
    cv.px[:] = cs.side(tail, rest=cs.KEEL, bob=bob, hand=False, ear_up=ear, blink=blink).px
    big = np.zeros((H, W + 50, 4), np.uint8)
    big[:, 50:] = cv.px
    l, sh = blank(), 30
    arm(l, (30 + sh, 69 + bob), (elbow[0] + sh, elbow[1]), (wrist[0] + sh, wrist[1]), float(point), spread=float(spread))
    part_ = l.px[:, :W - 20]
    big[:, 50 - sh:50 - sh + W - 20][part_[..., 3] > 0] = part_[part_[..., 3] > 0]
    ys, xs = np.nonzero(big[..., 3])
    x = xs + AT - CX - 50
    lost = int((x >= WIDE).sum() + (x < 0).sum())
    im[ys + TOP, np.clip(x, 0, WIDE - 1)] = big[ys, xs]
    # the light
    (tx, ty), (px_, py) = tail[-1][:2], tail[-2][:2]
    d = np.array((tx - px_, ty - py)) / np.hypot(tx - px_, ty - py)
    gem, eye, touch = to_scene(np.array((tx, ty)) + d * 4 + (0, bob)), to_scene((22, 49 + bob)), to_scene(MEET)
    if PARTS[3] + 4 <= i < PARTS[5] + 3:
        light(im, *touch, 9 + 2 * np.sin(i * 0.8), 1.0)
        for k in range(5):                                                            # sparks between the hands
            a, t = k * 2.4 + i // 9 * 1.7, ((i + 2 * k) % 9) / 9
            sx, sy = touch + np.array((np.cos(a), np.sin(a) - 0.5)) * (4 + 11 * t)
            for ox, oy in ((0, 0),) if t > 0.55 else ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                im[int(round(sy)) + oy, int(round(sx)) + ox, :3] = WHITE if (ox, oy) == (0, 0) else LIGHT
    if way:                                                                           # two lights: up to the eye, and along the keel
        neck = [tuple(wrist), tuple(elbow), (30, 69)]
        for path in (neck + [(26, 60), (22, 49)], neck + [p[:2] for p in tail] ):
            for back, r in ((0.10, 1.2), (0.05, 1.8), (0, 2.6)):
                if way - back > 0:
                    q = to_scene(along(path, min(1, way - back)))
                    yy, xx = np.mgrid[0:im.shape[0], 0:WIDE]
                    m = np.hypot(xx - q[0], yy - q[1]) <= r
                    im[m, :3] = WHITE if back == 0 else LIGHT
            light(im, *q, 7, 0.8)
    if bright > 0.05:
        for (gx, gy), r in ((eye, 21), (gem, 15)):
            rgb = im[..., :3].astype(int)
            yy, xx = np.mgrid[0:im.shape[0], 0:WIDE]
            d = np.hypot(xx - gx, yy - gy)
            m = (d <= 9.5) & (rgb[..., 1] > rgb[..., 0] + 30) & (rgb[..., 1] > rgb[..., 2] + 10) & (rgb[..., 1] > 90)
            light(im, gx, gy, r * (0.6 + 0.4 * bright), round(bright * 4) / 4)
            burn = np.where((d <= 5)[..., None], WHITE, np.array((120, 255, 178)))    # the gem itself burns, whitest in the middle
            im[m, :3] = (rgb[m] + (burn[m] - rgb[m]) * min(1, bright * 1.1)).astype(np.uint8)
    f = i - PARTS[4] - 2 * PULSE - int(PULSE * 0.45)                                  # the last one sends a ring out from the hands
    if 0 <= f < 9 and not alone:
        yy, xx = np.mgrid[0:im.shape[0], 0:WIDE]
        d = np.hypot(xx - touch[0], yy - touch[1])
        a = np.arctan2(yy - touch[1], xx - touch[0])
        im[(np.abs(d - 8 - 5 * f) < 1.4 - f * 0.1) & ((f < 5) | (np.sin(a * 9) > 0)), :3] = LIGHT
    return im[..., :3], lost, float(np.hypot(*(hand - touch))) if hand is not None and PARTS[3] <= i < PARTS[5] else 0.0


def main(out):
    reach = float(np.hypot(*(to_scene(MEET) - her_shoulder())))
    print("her hand has", round(reach, 1), "px to go, her arm is", BOW["upper"] + BOW["fore"] + BOW["hand"])
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(frame, range(FRAMES), chunksize=4))
    z, top = 4, 34
    font = ImageFont.truetype("arial.ttf", 20)
    gif = []
    for im, _, _ in done:
        p = Image.fromarray(im).resize((WIDE * z, im.shape[0] * z), 0)
        d = ImageDraw.Draw(p)
        y = (GR + UP + TOP + 2) * z
        d.line((0, y, p.width, y), fill=(180, 170, 158), width=2)
        d.text((10, 8), "The sync", fill=(60, 44, 40), font=font)
        gif.append(p)
    some = [PARTS[1] - 2, PARTS[1] + 14, PARTS[2] + 8, PARTS[3] + 5, PARTS[4] + 4, PARTS[4] + 10, PARTS[4] + 2 * PULSE + 12, PARTS[6] + 9, PARTS[6] + 19]
    w, h = gif[0].width * 5 // 8, gif[0].height * 5 // 8
    strip = Image.new("RGB", (3 * w, 3 * h))
    for k, i in enumerate(some):
        strip.paste(gif[int(i)].resize((w, h), Image.BOX), (k % 3 * w, k // 3 * h))
    os.makedirs(out, exist_ok=True)
    strip.save(os.path.join(out, "chest_sync_strip.png"))
    pal = Image.new("RGB", (gif[0].width, gif[0].height * 3))
    for k, i in enumerate((0, PARTS[4] + 6, PARTS[4] + 2 * PULSE + 12)):
        pal.paste(gif[int(i)], (0, k * gif[0].height))
    pal = pal.quantize(255, dither=0)
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    gif[0].save(os.path.join(out, "chest_sync.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    print(FRAMES, "frames; cut off at the picture's edge:", max(l for _, l, _ in done), "px")
    assert reach < BOW["upper"] + BOW["fore"] + BOW["hand"], "her arm is too short to reach its hand"
    assert not any(l for _, l, _ in done), "something is cut off"


if __name__ == "__main__":
    main(sys.argv[1])
