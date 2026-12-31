"""The chest spider climbs a window (Design/walker.md): it walks up to it, puts its front feet on the side, climbs up, pulls itself over
the edge and stands on top. Every foot grips its own spot and only leaves it to step; the body is one piece that turns.
The scene is worked out facing left (ground, a wall at x = 0, its top edge) and mirrored at the end, so the light falls right on the wall.
Usage: python -I lily_chest_climb.py <out_dir>   -> chest_climb.gif and chest_climb_strip.png. Nothing here goes into the game yet.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_walker

lily_walker.W, lily_walker.H = 194, 166                                               # room for it standing on end, tail down
import lily_chest_spider as cs
from lily_chest_spider import UP, arm, blank, form

MS, TALL = 45, 128                                                                    # time per frame; the window's height, art px
HUB = np.array((59.0, 69.0))                                                          # the middle its legs turn in, in the side drawing
AT = np.array((84, 62))                                                               # where the hub is drawn on the canvas
OVER = 20                                                                             # how far the hub is from what it stands on
WALK, CLIMB = 1.5, 1.15                                                               # art px a frame
LEGS = {n: np.array(j, float) for n, j in cs.SIDE_LEGS.items()}
PAIR = {"near front": "far hind", "far hind": "near front", "near hind": "far front", "far front": "near hind"}
# how it steps (found by trying many, see search()): frames a step takes, how high the foot goes, how far behind a foot may get, how far
# ahead it is put down, how near its hip a foot may pass, frames for the two turns, and how far ahead of its resting place each foot works
STEP = dict(swing=8, lift=3.0, lag=8.9, ahead=6.6, clear=11.1, up=63, over=40, nf=3.5, ff=-5.1, nh=1.0, fh=3.2)
SHORT = {"near front": "nf", "far front": "ff", "near hind": "nh", "far hind": "fh"}


def turned(v, deg):
    """A vector of the side drawing with the body turned nose up by deg."""
    a = np.radians(deg)
    x, y = np.asarray(v, float)
    return np.array((x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def corner(deg):
    """The hub in the corner between ground and wall: as near as snout and chest allow at this angle."""
    a = np.radians(deg)
    return np.array((max(OVER, 57 * np.cos(a) + 3 * np.sin(a) + 2), -max(OVER, 53 * np.sin(a) - 19 * np.cos(a) + 3)))


def track():
    """The hub's place and the body's angle for every frame."""
    out, x = [], 118.0
    while x > corner(0)[0] + WALK:                                                    # up to the wall
        out.append((np.array((x, -OVER)), 0.0)); x -= WALK
    for i in range(STEP["up"]):                                                               # front up
        deg = 90 * ease(i / STEP["up"])
        out.append((corner(deg), deg))
    y = corner(90)[1]
    while y > -TALL:                                                                  # up the side
        out.append((np.array((OVER, y)), 90.0)); y -= CLIMB
    for i in range(STEP["over"]):                                                               # over the edge
        deg = 90 * (1 - ease(i / STEP["over"]))
        a = np.radians(deg)
        out.append((np.array((OVER * np.sin(a), -TALL - OVER * np.cos(a))), deg))
    x = 0.0
    while x > -46:                                                                    # along the top, slowing down
        out.append((np.array((x, -TALL - OVER)), 0.0)); x -= max(0.4, WALK * min(1, (47 + x) / 12))
    out += [(np.array((x, -TALL - OVER)), 0.0)] * 26
    return out


def ground_of(p):
    """The nearest place to put a foot, and which way is up there (degrees: 0 floor, 90 wall)."""
    x, y = p
    if y <= -TALL + 2:                                                                # level with the top edge or beyond it
        if x > 4:
            return np.array((0.0, -TALL + max(5.0, 0.8 * x))), 90.0                   # still behind the edge: high on the wall
        return np.array((min(x, -4 - 0.6 * max(0, -TALL - y)) if x > -4 else x, -TALL)), 0.0
    if x <= 0 or (x < -y and y < -6):
        return np.array((0.0, min(y, -6.0))), 90.0
    return np.array((max(x, 6.0), 0.0)), 0.0


def plan():
    """Frame by frame: hub, angle, every foot's place and tilt. A foot steps when the body has moved on too far from it."""
    way = track()
    n = len(way)

    def wanted(name, i, ahead):
        hub, deg = way[min(n - 1, i)]
        later, _ = way[min(n - 1, i + 6)]
        rest = LEGS[name][3] - HUB
        rest = np.array((rest[0], cs.GR - HUB[1]))
        moving = np.hypot(*(later - hub)) / 6
        return ground_of(hub + turned(rest + (-(ahead + STEP[SHORT[name]]) * min(1, moving), 0), deg))

    feet = {f: dict(at=wanted(f, 0, 0 if "near" in f else 5)[0], tilt=0.0, step=None) for f in LEGS}
    out = []
    for i in range(n):
        hub, deg = way[i]
        busy = [f for f in feet if feet[f]["step"]]
        need = {}
        for f in feet:
            if f not in busy:                                                         # a leg that will soon be too short goes first
                soon, turn = way[min(n - 1, i + STEP["swing"])]
                need[f] = np.hypot(*(wanted(f, i, 0)[0] - feet[f]["at"])) + 6 * limb(f, soon, turn, feet[f]["at"], feet[f]["tilt"])[4]
        for f in sorted(need, key=need.get, reverse=True):
            if need[f] > (2.5 if i > n - 24 else STEP["lag"]) and len(busy) < 2 and (need[f] > 14 or all(b == PAIR[f] for b in busy)):
                to, tilt = wanted(f, i + STEP["swing"], STEP["ahead"])
                feet[f]["step"] = (i, feet[f]["at"], feet[f]["tilt"], to, tilt)
                busy.append(f)
        shown = {}
        for f, s in feet.items():
            at, tilt = s["at"], s["tilt"]
            if s["step"]:
                since, a, ta, b, tb = s["step"]
                u = (i + 1 - since) / STEP["swing"]
                k = ease(u)
                tilt = ta + (tb - ta) * k
                at = a + (b - a) * k + turned((0, -STEP["lift"] * np.sin(np.pi * min(1, u))), tilt)
                hip, sole = hub + turned(LEGS[f][0] - HUB, deg), turned(LEGS[f][2] - LEGS[f][3], tilt)
                gap = at + sole - hip                                                 # round its hip, not through it
                if np.hypot(*gap) < STEP["clear"]:
                    at = hip + gap / max(0.1, np.hypot(*gap)) * STEP["clear"] - sole
                    if at[0] > 0:
                        at[1] = min(at[1], -1.0)                                      # but not through the ground, or into the window
                    elif at[1] > -TALL:
                        at = np.array((1.0, at[1])) if at[0] > -4 else np.array((at[0], -TALL - 1.0))
                if u >= 1:
                    s["at"], s["tilt"], s["step"] = b, tb, None
                    at, tilt = b, tb
            shown[f] = (tuple(np.round(at, 3)), round(float(tilt), 2), s["step"] is None)
        out.append(dict(hub=tuple(np.round(hub, 3)), deg=round(float(deg), 3), feet=shown))
    return out


def limb(name, hub, deg, foot, tilt):
    """Hip, knee, ankle, foot in the scene; the knee always bends to the side it bends at rest."""
    hip0, knee0, ankle0, foot0 = LEGS[name]
    a, b = np.hypot(*(knee0 - hip0)), np.hypot(*(ankle0 - knee0))
    u, v = knee0 - hip0, ankle0 - hip0
    way = np.sign(u[0] * v[1] - u[1] * v[0])
    hip = np.array(hub) + turned(hip0 - HUB, deg)
    want = np.array(foot) + turned(ankle0 - foot0, tilt)
    d = want - hip
    long = np.hypot(*d)
    n = np.clip(long, abs(a - b) + 0.1, a + b - 0.1)
    d = d / long
    along = (a * a - b * b + n * n) / (2 * n)
    knee = hip + d * along + np.array((d[1], -d[0])) * np.sqrt(max(0, a * a - along * along)) * way
    ankle = hip + d * n
    return hip, knee, ankle, np.array(foot), float(np.hypot(*(ankle - want)))


def draw_leg(cv, name, joints, tilt, to):
    hip, knee, ankle, foot = (to(p) for p in joints[:4])
    far, k = name.startswith("far"), 0.8
    plate = "sb_far" if far else "sb_red"
    off = lambda x, y: tuple(foot + turned((x, y), tilt))
    for dx in (-3.8, 3.4, -0.2):
        form(cv, [(*off(dx * 0.5, -2), 1.4), (*off(dx, 0), 0.8)], "sb_dark")
    form(cv, [(*ankle, 2 * k), (*off(0, -3), 2.2 * k)], "sb_dark")
    form(cv, [(*knee, 3.4 * k), (*((knee + ankle) / 2), 4 * k), (*ankle, 2.4 * k)], plate)
    form(cv, [(*hip, 3.4 * k), (*((hip + knee) / 2), 4.6 * k), (*knee, 4 * k)], plate)
    form(cv, [(*knee, 2.2 * k)], "sb_dark" if far else "sb_teal")


def lay_turned(cv, layer, deg):
    """The body, drawn level, laid on the picture turned about its hub. Whole art pixels, no blending."""
    h, w = cv.px.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    x, y = xx - AT[0], yy - AT[1] - UP
    a = np.radians(deg)
    sx = np.round(x * np.cos(a) + y * np.sin(a) + HUB[0]).astype(int)
    sy = np.round(-x * np.sin(a) + y * np.cos(a) + HUB[1] + UP).astype(int)
    ok = (sx >= 0) & (sx < w) & (sy >= 0) & (sy < h)
    px = np.zeros_like(cv.px)
    px[ok] = layer.px[sy[ok], sx[ok]]
    on = px[..., 3] > 0
    cv.px[on] = px[on]


def tail_points(i, hub, deg):
    """The tail sways; near the ground it curls away so that it never goes through it."""
    up = np.sin(np.radians(deg))
    for lift in np.arange(0, 3.6, 0.1):
        points = cs.sway(cs.KEEL, cs.KEEL_FROM, i * 0.22, amount=0.22, lift=lift - 0.12 * up)
        end = np.array(points[-1][:2]) + (np.array(points[-1][:2]) - points[-2][:2])
        low = max((np.array(hub) + turned(np.array(p[:2]) - HUB, deg))[1] for p in points[5:] + [tuple(end)])
        if low < -5:
            break
    return points


def draw(i, p):
    """The machine alone, facing left, its hub at AT; then the whole scene as a finished picture."""
    hub, deg = np.array(p["hub"]), p["deg"]
    to = lambda q: np.asarray(q) - hub + AT
    cv, body, front = blank(), blank(), blank()
    limbs = {n: limb(n, hub, deg, f[0], f[1]) for n, f in p["feet"].items()}
    for n in ("far front", "far hind"):
        draw_leg(cv, n, limbs[n], p["feet"][n][1], to)
    up = np.sin(np.radians(deg))
    blink = {0: 0.5, 1: 1.0, 2: 0.5}.get((i + 30) % 58, 0.0)
    cs.side_body(body, tail_points(i, hub, deg), cs.KEEL, 118 + 34 * up + 6 * np.sin(i * 0.45), blink)
    lay_turned(cv, body, deg)
    for n in ("near hind", "near front"):
        draw_leg(cv, n, limbs[n], p["feet"][n][1], to)
    form(front, [(*HUB, 5)], "sb_red")
    form(front, [(*HUB, 2.4)], "sb_dark")
    form(front, [(30, 69, 3.8)], "sb_dark")
    reach = -5 + 2 * np.sin(i * 0.3)
    arm(front, (30, 69), (23 - reach * 0.4, 77), (12 - reach, 75), 168, spread=34)
    lay_turned(cv, front, deg)
    return cv.px


LEFT, RIGHT, ABOVE, BELOW = 150, 226, 112, 14                                         # the scene around the corner at (0, 0)
BACK, INK, LINE = (236, 232, 224, 255), (60, 44, 40), (180, 170, 158)


def scene(i, p):
    px = draw(i, p)
    w, h = LEFT + RIGHT, ABOVE + TALL + BELOW
    im = Image.new("RGBA", (w, h), BACK)
    d = ImageDraw.Draw(im)
    x0, y0 = LEFT, ABOVE + TALL
    d.rectangle((0, y0 - TALL + 2, x0 - 2, y0 + 1), fill=(250, 249, 246), outline=(120, 116, 112))          # a plain window
    d.rectangle((0, y0 - TALL + 2, x0 - 2, y0 - TALL + 14), fill=(206, 214, 222), outline=(120, 116, 112))
    for k in range(6):
        d.rectangle((26, y0 - TALL + 28 + k * 15, x0 - 34 - (k * 37) % 46, y0 - TALL + 31 + k * 15), fill=(224, 222, 216))
    d.line((0, y0 + 2, w, y0 + 2), fill=LINE)
    pic, at = Image.fromarray(px, "RGBA"), np.round(np.array(p["hub"]) - AT).astype(int)
    im.alpha_composite(pic, (0, 0), (0, 0, 1, 1))
    x, y = int(at[0]) + x0, int(at[1]) + y0 - UP
    cut = (max(0, -x), max(0, -y), min(pic.width, w - x), min(pic.height, h - y))
    im.alpha_composite(pic.crop(cut), (max(0, x), max(0, y)))
    lost = int((np.array(pic)[..., 3] > 0).sum() - (np.array(pic.crop(cut))[..., 3] > 0).sum())
    a = px[..., 3]
    edge = bool(a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any())
    # what of it reaches into the window or the ground (its outline may touch them)
    rows, cols = np.nonzero(a)
    sx, sy = cols + int(at[0]), rows + int(at[1]) - UP
    into = int(((sx < -2) & (sy > -TALL + 2)).sum()), int((sy > 2).sum())
    return im.transpose(Image.FLIP_LEFT_RIGHT).convert("RGB"), lost, edge, into


def faults(way):
    """One number for a plan: legs that do not reach, knees that jump."""
    bad, last = 0.0, {}
    for p in way:
        for n, (at, tilt, on) in p["feet"].items():
            hip, knee, ankle, foot, short = limb(n, p["hub"], p["deg"], at, tilt)
            if n in last:
                bad += max(0, np.hypot(*(knee - last[n])) - 7) ** 2
            bad += 4 * max(0, short - 1) ** 2
            last[n] = knee
    return float(bad)


def one(seed, base, seconds):
    """Changes the settings a little at a time and keeps what is better, for so many seconds."""
    import time
    rng, best, end = np.random.default_rng(seed), dict(base), time.time() + seconds
    size = dict(swing=1, lift=1, lag=1.5, ahead=2, clear=1.5, up=6, over=6, nf=2.5, ff=2.5, nh=2.5, fh=2.5)
    low = dict(swing=5, lift=3, lag=4, ahead=0, clear=8, up=36, over=32)
    STEP.update(best)
    score = faults(plan())
    while time.time() < end:
        new = dict(best)
        for k in rng.choice(list(size), rng.integers(1, 5), replace=False):
            v = max(low.get(k, -14), best[k] + rng.normal() * size[k] * 1.5)
            new[k] = int(round(v)) if k in ("swing", "up", "over") else round(float(v), 1)
        new["swing"], new["up"], new["over"] = min(8, new["swing"]), min(64, new["up"]), min(60, new["over"])
        STEP.update(new)
        got = faults(plan())
        if got < score:
            best, score = new, got
    return score, best


def search(seconds=45):
    with ProcessPoolExecutor(6) as pool:
        return min(pool.map(one, range(6), [dict(STEP)] * 6, [seconds] * 6), key=lambda r: r[0])


def check(way):
    knees, off, held, slips = {}, {}, 9, 0.0
    for a, p in zip([None] + way[:-1], way):
        held = min(held, sum(f[2] for f in p["feet"].values()))
        for n, (at, tilt, on) in p["feet"].items():
            hip, knee, ankle, foot, short = limb(n, p["hub"], p["deg"], at, tilt)
            off[n] = max(off.get(n, 0), short)
            knees.setdefault(n, []).append(knee)
            if a and on and a["feet"][n][2]:
                slips = max(slips, float(np.hypot(*(np.array(at) - a["feet"][n][0]))))
    jump = {n: round(float(np.hypot(*np.diff(np.array(k), axis=0).T).max()), 1) for n, k in knees.items()}
    print(len(way), "frames | at least", held, "feet hold on | a holding foot slips", slips, "| legs too short by",
          {n: round(v, 1) for n, v in off.items()}, "| knees move at most", jump)
    return held, slips, off, jump


def main(out):
    if "--search" in sys.argv:
        print(search())
        return
    way = plan()
    held, slips, off, jump = check(way)
    if "--plan" in sys.argv:
        return
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(scene, range(len(way)), way, chunksize=6))
    print("cut off at the picture's edge:", max(l for _, l, _, _ in done), "| canvas too small:", any(e for _, _, e, _ in done),
          "| pixels into the window:", max(t[0] for *_, t in done), "at", int(np.argmax([t[0] for *_, t in done])),
          "| into the ground:", max(t[1] for *_, t in done), "at", int(np.argmax([t[1] for *_, t in done])))
    z = 2
    small = [f for f, *_ in done]
    strip = Image.new("RGB", (4 * small[0].width * z, 2 * small[0].height * z))
    for k in range(8):
        f = small[round(k * (len(small) - 20) / 7)]
        strip.paste(f.resize((f.width * z, f.height * z), 0), (k % 4 * f.width * z, k // 4 * f.height * z))
    pal = Image.new("RGB", (small[0].width, small[0].height * 2))
    pal.paste(small[0], (0, 0)); pal.paste(small[len(small) // 2], (0, small[0].height))
    pal = pal.quantize(255, dither=0)
    z = 3
    gif = [f.quantize(palette=pal, dither=0).resize((f.width * z, f.height * z), 0) for f in small]
    os.makedirs(out, exist_ok=True)
    gif[0].save(os.path.join(out, "chest_climb.gif"), save_all=True, append_images=gif[1:], duration=MS, loop=0)
    strip.save(os.path.join(out, "chest_climb_strip.png"))
    assert held >= 2 and slips == 0 and max(off.values()) < 3 and max(jump.values()) < 12, "see the numbers above"


if __name__ == "__main__":
    main(sys.argv[1])
