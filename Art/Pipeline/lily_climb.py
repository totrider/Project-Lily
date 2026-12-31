"""Lily climbs the beanstalk, seen from behind (the figure of lily_dive.body_back with arms and legs of its own, so it wears
whatever that wears): climb_00..07 hand over hand, climb_08..09 sliding down again.
Usage: python -I lily_climb.py <out_dir>            -> climb_strip.png (review)
       python -I lily_climb.py --install [item ...]  -> draws only these frames, hers and every piece of clothing's, and installs
                                                        them (assets/sprites/items_climb); make_sprites.ps1 does it with all the rest
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image

import lily_base2 as lb
import lily_dive as ld
from lily_pixels import ell

N, FPS = 8, 12
UP, LOW = (28.8, 11.5), (25.5, 34.0)         # her left hand's places on the stalk (the right one's mirrored), design rows
RISE = round(2 * (LOW[1] - UP[1]) / N, 2)     # art px she gains per frame (a hand holds for half the round)


def ease(t):
    return t * t * (3 - 2 * t)


def hand(p):
    """0..1 round one stroke -> 0 (low) .. 1 (high): it holds while she pulls herself up, then reaches past the other."""
    return 1 - p / 0.5 if p < 0.5 else ease((p - 0.5) / 0.5)


def arm(k, hs=0.85):
    def mix(a, b):
        return tuple(a[i] + (b[i] - a[i]) * k for i in range(2))
    out = 4.5 * math.sin(math.pi * k)          # the elbow swings out as it passes her head
    c1, c2 = mix((15.5, 52.0), (22.0, 40.0)), mix((12.5, 40.0), (21.5, 22.0))
    return dict(c1=(c1[0] - out * 0.5, c1[1]), c2=(c2[0] - out, c2[1]), wrist=mix(LOW, UP), curl=0.0, hs=hs, claw_len=2)


def leg(k):
    """k 0 = stretched, 1 = drawn up, knee out."""
    def mix(a, b):
        return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
    hip, knee, foot = (28.6, 83), mix((26.0, 93), (19.5, 88)), mix((28.5, 104.5), (27.5, 95))
    thigh = lb.tube(lb.bez(hip, mix((26.5, 89), (22.5, 83)), knee), 7.2, 4.6)
    shin = lb.tube(lb.bez(knee, ((knee[0] + foot[0]) / 2 - 0.5, (knee[1] + foot[1]) / 2 + 0.5), foot), 4.3, 2.7)
    return thigh | shin | ell(foot[0] - 4.4, foot[1] - 3, foot[0] + 4.4, foot[1] + 4), foot


def figure(f):
    if f >= N:                                 # sliding: both arms round it, legs wrapped, tail up behind her
        s = 1 if f == N else -1
        return ld.body_back(arms={"L": arm(0.62 + 0.04 * s), "R": arm(0.5 - 0.04 * s)}, legs=(leg(0.75), leg(0.6)), head_dy=0,
                            tail_pts=((35.5, 75), (30, 86), (17 + s, 84), (11 + 2 * s, 70)))
    p = f / N
    left, right = hand(p), hand((p + 0.5) % 1)
    sway = math.sin(2 * math.pi * p)
    return ld.body_back(arms={"L": arm(left), "R": arm(right)}, legs=(leg(right), leg(left)), head_dy=[0, 0, 1, 1, 0, 0, 1, 1][f],
                        tail_pts=((35.5, 75), (30 + sway, 90), (17 + 3 * sway, 101), (11 + 5 * sway, 89 - abs(2 * sway))))


COUNT = N + 2


def frames():
    return [ld.stack(figure(f)) for f in range(COUNT)]


PAD = 16                                      # as in lily_anim.py


def padded(ims):
    """Room at the sides, as every frame has before it is cut to her box."""
    return [Image.fromarray(np.pad(np.array(im), ((0, 0), (PAD, PAD), (0, 0))), "RGBA") for im in ims]


def all_sets():
    ims = frames()
    return {"climb": ims[:N], "climb_down": ims[N:]}


CONFIG = {"climb": {"fps": FPS, "loop": True}, "climb_down": {"fps": 8, "loop": True}}      # animations.json


def boxed(ims, box, dy):
    """Cut to her box, dy rows further down (lily_anim.drops["idle"])."""
    out = []
    for im in ims:
        big = Image.new("RGBA", im.size, (0, 0, 0, 0))
        big.paste(im, (0, dy))
        b = big.getchannel("A").getbbox()
        assert box[0] <= b[0] and b[2] <= box[2] and box[1] <= b[1] and b[3] <= box[3], (b, "does not fit her box", box)
        out.append(big.crop(box))
    return out


# ---- the quick way: only these frames, for her and for every piece of clothing ----

def draw_one(item, out, box, dy, sets=lambda: {n: padded(ims) for n, ims in all_sets().items()}):
    """In a process of its own: the frames with one item on (or "bare", or "" = her own clothes)."""
    if item:
        import lily_outfits as lo
        lo.activate(item)
    os.makedirs(out, exist_ok=True)
    for name, ims in sets().items():
        for i, im in enumerate(boxed(ims, box, dy)):
            im.save(os.path.join(out, f"{name}_{i:02d}.png"))


def install(names, script=os.path.abspath(__file__), what="climb", ref="dive_climb_00.png", mine=lambda: padded([ld.all_sets()["dive_climb"][0]])[0]):
    """script = the file that draws (lily_dance.py uses this too), what = its folder (items_<what>); ref = one of her installed frames and
    mine = the same one as drawn: how far down hers are put."""
    import shutil
    import subprocess
    from concurrent.futures import ThreadPoolExecutor

    import lily_items as li
    import lily_items_build as ib
    like = json.load(open(os.path.join(ib.OWN, "animations.json")))
    box = like["crop_box"]
    ref = np.array(Image.open(os.path.join(ib.OWN, ref)).convert("RGBA"))[..., 3] > 0      # how far down hers are put
    mine = np.array(mine())[..., 3] > 0
    dy = int(np.nonzero(ref.any(1))[0].max() + box[1] - np.nonzero(mine.any(1))[0].max())
    work = os.path.join(ib.ROOT, "Art", "Work", "items_" + what)
    shutil.rmtree(work, ignore_errors=True)
    names = names or [n for n in li.ITEMS if n != "bare"]
    names += [n for n in ib.OWN_ITEMS if n not in names]

    def draw(name):
        out = os.path.join(work, name or "_own")
        r = subprocess.run([sys.executable, script, "--draw", name, out, json.dumps(box), str(dy)], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"{name}: {r.stderr[-2000:]}")
        return {f: ib.load(os.path.join(out, f)) for f in sorted(os.listdir(out))}

    with ThreadPoolExecutor(max(1, (os.cpu_count() or 4) - 4)) as pool:
        drawn = dict(zip(["", "bare"] + names, pool.map(draw, ["", "bare"] + names)))
    own, bare = drawn[""], drawn["bare"]
    lit = {f: a.copy() for f, a in bare.items()}
    layers = {}
    for f in own:
        ib.same_light(bare[f], own[f], [])
    for n in names:
        for f in own:
            ib.same_light(lit[f].copy(), own[f], [drawn[n][f]])
        layers[n] = {f: l for f in bare if (l := ib.layer(bare[f], drawn[n][f])) is not None}
    print("her own layers settled: %d pixels in %d frames" % ib.settle(layers, bare, own))
    off = {}
    for f in own:
        d = int((ib.compose(bare[f], [layers[i][f] for i in ib.for_frame(ib.loadout([]), f) if f in layers[i]]) != own[f]).any(-1).sum())
        if d:
            off[f] = d
    for f, a in own.items():
        path = os.path.join(ib.OWN, f)
        if not os.path.exists(path) or not np.array_equal(ib.load(path), a):
            Image.fromarray(a, "RGBA").save(path)
    folder = os.path.join(ib.SPRITES, "items_" + what)
    new = ib.save_sheet(os.path.join(folder, "_base"), {f: l for f in own if (l := ib.layer(own[f], bare[f])) is not None})
    for n in names:
        new += ib.save_sheet(os.path.join(folder, n), layers[n])
    print(f"{what}: {len(own)} frames, {len(names)} pieces, {new} sheets new or changed; {len(off)} frames of her own differ", off or "")


if __name__ == "__main__":
    if sys.argv[1] == "--draw":
        draw_one(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), int(sys.argv[5]))
        sys.exit()
    if sys.argv[1] == "--install":
        install(sys.argv[2:])
        sys.exit()
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    ims = frames()
    for i, im in enumerate(ims):
        im.save(os.path.join(out, f"climb_{i:02d}.png"))
    strip = Image.new("RGBA", (72 * 3 * 5, 128 * 3 * 2), (74, 92, 112, 255))
    for i, im in enumerate(ims):
        strip.alpha_composite(im.resize((216, 384), Image.NEAREST), (i % 5 * 216, i // 5 * 384))
    strip.save(os.path.join(out, "climb_strip.png"))
