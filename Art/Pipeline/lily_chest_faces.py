"""The chest spider's faces in motion, from the front (Design/walker-visit.md, drawing 4). Each is a loop that starts and ends in the calm
pose the turn starts from, so any of them can follow any other. A face is a list of keys: (seconds, what is different from calm).
Usage: python -I lily_chest_faces.py <out_dir>   -> chest_faces.gif and chest_faces_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_chest_spider as cs
import lily_chest_turn as ct
import lily_strongbox as sb
from lily_chest_rave import step
from lily_chest_spider import CX, GR, H, UP, W, XX, YY, blank, c, form, put
from lily_chest_turn import ease, lay

MS = 50
OFF = 22                                                                              # room left of the canvas for a wave
S, E, WR, P = ct.ARM_FRONT
# everything a face can change. Arms: elbow x, y, wrist x, y, where the claw points (degrees), how far it is spread; as the left arm
CALM = dict(x=0, y=0, hx=0, hy=0, tilt=0, ear=(ct.EARS, ct.EARS), look=(0, 0), upper=0.06, lower=0, pupil=2.6, tail=0.2, lift=0,
            left=(*E, *WR, P, 34), right=(*E, *WR, P, 34), puff=0, tear=0, joy=0, front=0)
HIDE = (43, 69, 56, 57, 72, 40)                                                       # a claw before the eye
UP_, OUT = (33, 61, 27, 44, 100, 46), (33, 62, 22, 48, 130, 52)                       # a claw in the air, in the middle and out
MOUTH = (42, 77, 55, 76, 60, 30)
FACES = {
    "Calm": [(0.9, {}), (0.12, dict(upper=1)), (0.12, {}), (1.0, dict(y=1, ear=(48, 36)))],
    "Startled": [(0.15, dict(y=4, ear=(20, 20), upper=0.3)), (0.12, dict(y=-7, ear=(84, 84), upper=0, pupil=1.3, left=(38, 72, 36, 62, 100, 60),
                 right=(38, 72, 36, 62, 100, 60), lift=0.6)), (0.8, dict(y=-5, ear=(80, 80), upper=0, pupil=1.3, left=(38, 72, 37, 63, 100, 56),
                 right=(38, 72, 37, 63, 100, 56), lift=0.5)), (0.5, dict(ear=(60, 60), upper=0, pupil=3.4)), (0.6, dict(pupil=3))],
    "Hides, peeks": [(0.25, dict(y=8, hy=2, ear=(-20, -20), upper=0.6, left=HIDE, right=HIDE, front=1)),
                     (0.9, dict(y=9, hy=2, ear=(-24, -24), upper=1, left=HIDE, right=HIDE, front=1)),
                     (0.3, dict(y=7, hy=1, ear=(20, -14), upper=0.35, look=(-2, 1), left=(38, 70, 43, 61, 50, 30), right=HIDE, front=1)),
                     (0.7, dict(y=7, hy=1, ear=(24, -10), upper=0.3, look=(-2, 1), left=(38, 70, 43, 61, 50, 30), right=HIDE, front=1)),
                     (0.2, dict(y=9, hy=2, ear=(-24, -24), upper=1, left=HIDE, right=HIDE, front=1)),
                     (0.4, dict(y=9, hy=2, ear=(-24, -24), upper=1, left=HIDE, right=HIDE, front=1)), (0.4, dict(ear=(56, 56)))],
    "Waves": [(0.25, dict(left=UP_, ear=(66, 50), y=-2)), *[(0.17, dict(left=OUT if i % 2 else UP_, ear=(66 + 8 * (i % 2), 50), y=-2 + i % 2,
              upper=0.02, tail=0.5)) for i in range(6)], (0.3, {})],
    "Giggles": [(0.2, dict(joy=1, left=MOUTH, right=(41, 75, 49, 80, 335, 20), ear=(30, 30), front=1)),
                *[(0.1, dict(joy=1, left=MOUTH, right=(41, 75, 49, 80, 335, 20), ear=(30 + 14 * (i % 2),) * 2, y=3 * (i % 2), hy=-(i % 2), tail=0.6,
                             front=1)) for i in range(10)], (0.3, {})],
    "Puzzled": [(0.35, dict(tilt=0.14, ear=(80, 6), look=(2, -2), upper=0.2, left=(33, 64, 38, 47, 60, 34))),
                *[(0.14, dict(tilt=0.14, ear=(80, 6 + 6 * (i % 2)), look=(2, -2), upper=0.2, left=(33, 64, 38 + 2 * (i % 2), 47 - 2 * (i % 2), 60, 34)))
                  for i in range(6)], (0.5, dict(tilt=-0.1, ear=(12, 74), look=(-2, -1), upper=0.1)), (0.4, dict(tilt=-0.1, ear=(12, 74), look=(-2, -1),
                upper=0.1)), (0.3, {})],
    "Offended": [(0.25, dict(y=-3, hy=-2, hx=3, ear=(-6, -6), look=(3, -1), upper=0.45, lower=0.1, left=(43, 77, 60, 80, 0, 20),
                 right=(43, 76, 62, 76, 0, 20), tail=0)), (0.7, dict(y=-3, hy=-2, hx=3, ear=(-6, -6), look=(3, -1), upper=0.45, lower=0.1,
                 left=(43, 77, 60, 80, 0, 20), right=(43, 76, 62, 76, 0, 20), tail=0)), (0.12, dict(y=0, hy=-1, hx=3, ear=(-14, -14), look=(3, -1),
                 upper=0.6, lower=0.1, left=(43, 77, 60, 80, 0, 20), right=(43, 76, 62, 76, 0, 20), puff=0.01, tail=0)),
                 (0.7, dict(y=-2, hy=-2, hx=3, ear=(-6, -6), look=(3, -1), upper=0.45, lower=0.1, left=(43, 77, 60, 80, 0, 20),
                 right=(43, 76, 62, 76, 0, 20), puff=1, tail=0)), (0.4, {})],
    "Sad goodbye": [(0.5, dict(y=5, hy=2, ear=(-16, -16), look=(0, 1), upper=0.34, lower=0.1, lift=-0.7, pupil=3.4, tail=0)),
                    (0.3, dict(y=5, hy=2, ear=(-16, -16), upper=0.3, lower=0.1, lift=-0.7, pupil=3.4, tail=0, left=UP_, tear=0.01)),
                    *[(0.32, dict(y=5, hy=2, ear=(-18, -14), upper=0.3, lower=0.1, lift=-0.7, pupil=3.4, tail=0, left=OUT if i % 2 else UP_,
                       tear=0.25 * (i + 1))) for i in range(4)], (0.5, {})],
}


def frames(name):
    """The face frame by frame, eased from key to key; it starts and ends calm."""
    out, last = [dict(CALM)] * 3, dict(CALM)
    for seconds, change in FACES[name] + [(0.05, {})]:
        key = {**CALM, **change}
        n = max(1, round(seconds * 1000 / MS))
        for i in range(n):
            k = ease((i + 1) / min(n, 6))                                             # gets there in 0.3 s at most, then holds
            mix = {}
            for q in key:
                a, b = np.array(last[q], float), np.array(key[q], float)
                if q in ("puff", "tear"):
                    k_ = (i + 1) / n
                    mix[q] = float(a + (b - a) * k_) if b > a else float(b)
                else:
                    mix[q] = tuple(np.round(a + (b - a) * k, 3)) if a.ndim else round(float(a + (b - a) * k), 3)
            out.append(mix)
        last = key
    return out


def eye(cv, y, f):
    sb.eye(cv, y, r=8.5, look=tuple(round(v) for v in f["look"]), upper=f["upper"], lower=f["lower"], pupil=f["pupil"])
    if f["joy"] > 0.5:                                                                # squeezed shut from laughing: an arch of light
        on = np.hypot(XX - CX, YY - y) <= 8.5
        cv.px[on] = c("sb_red", 1)
        cv.px[on & (YY < y - 4)] = c("sb_red", 0)
        arch = y + 2.5 - 4.5 * np.sqrt(np.clip(1 - ((XX - CX) / 7) ** 2, 0, 1))
        cv.px[on & (np.abs(XX - CX) <= 7) & (np.abs(YY - arch) <= 1.1)] = c("sb_in", 2)
        cv.px[on & (YY > arch + 1.1) & (np.abs(XX - CX) <= 5)] = c("sb_red", 0)        # the lower lid pushed up, catching the light


def draw(f, beat=0.0, arms=True, chest=None, item=None):
    """One frame, W + OFF wide (the machine's own columns start at OFF). beat: radians, the tail's swing. chest: draws another rear
    body on a layer; item: draws what it holds, between the arms and the head's front (called with the layer)."""
    dx, dy = round(f["x"]), round(f["y"])
    cv = blank()
    tail = blank()
    cs.keel(tail, (), cs.sway([(x, y, r) for (x, y), (_, _, r) in zip(ct.TAIL, cs.KEEL)], cs.KEEL_FROM, beat, amount=f["tail"], lift=f["lift"]), first=12)
    lay(cv, tail, dx, dy)
    for s in (0, 1):
        step(cv, ct.LEFT_HALF["hind"], s, dx, dy, 0, True)
    body = blank()
    (chest or (lambda l: cs.chest(l, CX - 29, CX + 29, 24, 58, 24, taper=cs.TAPER)))(body)
    lay(cv, body, dx, dy)
    for s in (0, 1):
        step(cv, ct.LEFT_HALF["front"], s, dx, dy, 0, False)
    face, hands = blank(), blank()
    cs.head(face, CX, 57, 23, 19)
    for side, g in enumerate((list, cs.flip)):
        cs.small_ear(face, CX - 19, 46, f["ear"][side], g)
    eye(face, 49, f)
    cs.snout(face, 65)
    if f["tear"] > 0:                                                                 # wells up at the lid, runs down, drops
        t = f["tear"]
        x, y, r = CX + 6, 55 + 26 * max(0, t - 0.3) ** 1.4, 1 + min(1, t * 3)
        d = np.maximum(np.hypot(XX - x, YY - y) - r, 0) * 1.0
        drop = (d <= 0) | ((np.abs(XX - x) < 0.6) & (YY < y) & (YY > y - r - 2))
        face.px[cs.grow(drop) & ~drop] = (54, 96, 150, 255)
        face.px[drop] = (170, 222, 250, 255)
        put(face, x - 1, y - 1, (255, 255, 255, 255))
    for side, name in enumerate(("left", "right")):
        ex, ey, wx, wy, point, spread = f[name]
        g = cs.flip if side else list
        form(face, g([(*S, 4)]), "sb_dark")
        if arms:
            cs.arm(hands, S, (ex, ey), (wx, wy), point, spread=spread, right=bool(side))
    if f["tilt"]:                                                                     # the head cocked: a slope across it
        px = np.stack([np.roll(face.px[:, x], int(round(f["tilt"] * (x - CX))), 0) for x in range(W)], 1)
        face.px = px
    hx, hy = dx + round(f["hx"]), dy + round(f["hy"])
    lay(cv, face, hx, hy)
    if item:
        item(hands)
    big = np.zeros((H, W + OFF, 4), np.uint8)
    big[:, OFF:] = cv.px
    lay_wide(big, hands.px, hx, hy)
    if f["puff"] > 0:
        puff(big, f["puff"], hx, hy)
    return big


def lay_wide(big, px, dx, dy):
    """Lays a canvas on the wider picture; nothing wraps round."""
    ys, xs = np.nonzero(px[..., 3])
    y, x = ys + dy, xs + dx + OFF
    ok = (y >= 0) & (y < big.shape[0]) & (x >= 0) & (x < big.shape[1])
    big[y[ok], x[ok]] = px[ys[ok], xs[ok]]


def puff(big, t, dx, dy):
    """Two clouds of smoke out of its nostrils; they grow, drift apart and thin out."""
    yy, xx = np.mgrid[-UP:H - UP, -OFF:W]
    for s in (-1, 1):
        for i, (far, up, r) in enumerate(((9, -3, 2.2), (14, -1, 3.2), (20, 3, 3.9))):
            t_ = np.clip(t * 1.5 - i * 0.12, 0, 1.3)
            if t_ <= 0:
                continue
            x, y = CX + s * (5 + far * t_) + dx, 68 - up * t_ - 4 * t_ + dy
            size = r * min(1, t_ * 2) * (1 if t_ < 0.8 else max(0, (1.3 - t_) / 0.5))
            if size < 0.8:
                continue
            big[np.hypot(xx - x, yy - y) <= size] = (176, 164, 166, 255)
            big[np.hypot(xx - x + 0.6, yy - y + 0.8) <= size - 0.9] = (232, 224, 220, 255)


def one(name):
    rows = frames(name)
    return name, [draw(f, 2 * np.pi * i * MS / 1000 / 1.1) for i, f in enumerate(rows)]


def main(out):
    with ProcessPoolExecutor(6) as pool:
        done = dict(pool.map(one, FACES))
    for name, row in done.items():
        a = np.array(row)[..., 3]
        assert not (a[:, 0].any() or a[:, :, 0].any() or a[:, :, -1].any()), f"{name}: something leaves the canvas"
        assert not a[:, UP + GR + 3:].any(), f"{name}: something goes through the floor"
    font = ImageFont.truetype("arial.ttf", 20)
    w, z, top, cols = W + OFF, 3, 30, 4
    w0 = OFF - 22, OFF + 142                                                          # (the tail ends well before the canvas does)
    cw, ch = (w0[1] - w0[0]) * z, H * z + top
    n = max(len(r) for r in done.values())
    gif = []
    for i in range(n):
        im = Image.new("RGB", (cols * cw, 2 * ch), (236, 232, 224))
        d = ImageDraw.Draw(im)
        for k, (name, row) in enumerate(done.items()):
            x, y = k % cols * cw, k // cols * ch
            d.text((x + 10, y + 6), name, fill=(60, 44, 40), font=font)
            g = y + top + (GR + UP + 2) * z
            d.line((x, g, x + cw, g), fill=(180, 170, 158), width=2)
            p = Image.fromarray(row[min(i, len(row) - 1)][:, w0[0]:w0[1]], "RGBA")
            p = p.resize((p.width * z, p.height * z), 0)
            im.paste(p, (x, y + top), p)
        gif.append(im)
    # the strip: for each face its most telling frames
    strip = Image.new("RGB", (6 * cw * 2 // 3, -(-len(done) // 2) * (H - 20) * 2), (236, 232, 224))
    d = ImageDraw.Draw(strip)
    z = 2
    for k, (name, row) in enumerate(done.items()):
        for j, u in enumerate((0.25, 0.5, 0.72)):
            p = Image.fromarray(row[int(u * (len(row) - 1))][20:, w0[0]:w0[1]], "RGBA")
            p = p.resize((p.width * z, p.height * z), 0)
            x, y = (k % 2 * 3 + j) * p.width, k // 2 * p.height
            strip.paste(p, (x, y), p)
            d.text((x + 8, y + 4), name, fill=(60, 44, 40), font=font)
    os.makedirs(out, exist_ok=True)
    strip.save(os.path.join(out, "chest_faces_strip.png"))
    pal = gif[14].quantize(255, dither=0)
    gif = [g.quantize(palette=pal, dither=0) for g in gif]
    gif[0].save(os.path.join(out, "chest_faces.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    print(n, "frames,", {k: len(v) for k, v in done.items()})


if __name__ == "__main__":
    main(sys.argv[1])
