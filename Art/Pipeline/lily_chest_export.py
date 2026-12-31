"""The chest spider's pictures for the game (Design/walker-visit.md): every move as one sheet of its different frames, and walker.json, which
says in which order and how fast they go, how much ground a frame covers, where its hand is and where the thing it holds goes.
All places are art px from the middle of its feet on the ground, y upward negative, as drawn: facing left, its tail to the right.
Usage: python -I lily_chest_export.py <out_dir> [--force]   (draws only when a lily_chest script has changed; the game's: assets/sprites/walker)
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image

import lily_chest_faces as fc
import lily_chest_gift as cg
import lily_chest_rave as rv
import lily_chest_roll as cr
import lily_chest_spider as cs
import lily_chest_sync as sy
import lily_chest_turn as ct
import lily_chest_walk as cw

LEFT, RIGHT, TOP = 84, 20, 20                                                                 # empty columns and rows round the canvas
FOOT = (LEFT + cs.CX, TOP + cs.UP + cs.GR + 2)                                        # the middle of its feet, the row under them
FACES = {"startled": "Startled", "hide": "Hides, peeks", "wave": "Waves", "giggle": "Giggles", "puzzled": "Puzzled", "offended": "Offended", "sad": "Sad goodbye"}
sy.WIDE = LEFT + cs.W + RIGHT                                                         # room for the light round the tail's tip
G, S, R = cg.PARTS, sy.PARTS, cr.STARTS
ITEM = 23                                                                             # a stand-in as big as the largest find


def wide(px):
    """Onto the common canvas: its last column but W-CX is the machine's own."""
    out = np.zeros((cs.H + TOP, LEFT + cs.W + RIGHT, 4), np.uint8)
    out[TOP:, LEFT + cs.W - px.shape[1]:LEFT + cs.W] = px
    return out


def see_through(im):
    """A lit frame on the drawing's background: what is only light there becomes light one can see through."""
    back, light = np.array((236, 232, 224)), sy.LIGHT
    rgb = im.astype(float)
    out = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    k = (back[0] - rgb[..., 0]) / (back[0] - light[0])
    only = np.abs(rgb - (back + (light - back) * k[..., None])).max(-1) < 3
    out[only, :3] = light
    out[only, 3] = np.clip(np.round(k[only] * 255), 0, 255).astype(np.uint8)
    out[out[..., 3] < 4] = 0
    return out


def gift_px(i):
    big = cg.from_front(i) if i < G[5] else cg.from_side(i)[0]
    return wide(big)


def gift(i):
    """A frame of the gift without the thing, the claws that lie over the thing, and where the thing is."""
    stand = np.zeros((ITEM, ITEM, 4), np.uint8)
    stand[..., 0], stand[..., 1] = np.mgrid[0:ITEM, 0:ITEM]
    stand[..., 2:] = (253, 255)
    find = cg.FIND
    cg.FIND = np.zeros((1, 1, 4), np.uint8)
    base = gift_px(i)
    cg.FIND = stand
    marked = gift_px(i)
    cg.FIND = find
    is_ = (marked[..., 2] == 253) & (marked[..., 3] == 255) & (marked[..., 0] < ITEM) & (marked[..., 1] < ITEM)
    if not is_.any():
        return base, None, None
    y, x = np.argwhere(is_)[0]
    y, x = y - marked[y, x, 0], x - marked[y, x, 1]
    over = np.zeros_like(base)
    a, b = slice(max(0, y), y + ITEM), slice(max(0, x), x + ITEM)
    claws = ~is_[a, b]
    over[a, b][claws] = base[a, b][claws]
    return base, over, (int(x + ITEM // 2 - FOOT[0]), int(y + ITEM // 2 - FOOT[1]))


def still(i):
    """Standing, seen from the side: breathing in its tail and ears, a blink now and then."""
    a = 2 * np.pi * i / 22
    return cs.side(cs.sway(cs.KEEL, cs.KEEL_FROM, a, amount=0.24, lift=0.08), rest=cs.KEEL, reach=-3.5, ear_up=118 + 5 * np.sin(a),
                   blink={36: 0.5, 37: 1.0, 38: 0.5}.get(i, 0.0)).px


def job(what):
    name, i = what
    if name in ("launch", "roll", "brake"):
        return wide(cr.draw(*cr.pose(i)))
    if name == "walk":
        return wide(cw.walk(i))
    if name == "still":
        return wide(still(i))
    if name in ("turn", "turn_other"):
        return wide(ct.turned(i / (ct.FRAMES - 1), other=name == "turn_other")[0])
    if name == "rave":
        return wide(rv.rave(i, False)[0])
    if name == "calm":
        return wide(fc.draw({**fc.CALM, "upper": {30: 1, 31: 1}.get(i, fc.CALM["upper"])}, 2 * np.pi * i / 22))
    if name in FACES:
        return wide(fc.draw(fc.frames(FACES[name])[i], 2 * np.pi * i * fc.MS / 1100))
    if name in ("rummage", "show", "give", "spit"):
        return gift(i)
    return see_through(sy.frame(i, alone=True)[0])                                    # the sync


def clips():
    """name: (frames of the drawing, ms a frame, does it repeat, the ground each frame covers)."""
    run = lambda a, b: list(range(int(a), int(b)))
    go = lambda a, b: [round(float(cr.speed(i)), 3) for i in range(int(a), int(b))]
    out = {
        "launch": (run(R[1], R[4]), cr.MS, False, go(R[1], R[4])), "roll": (run(R[4], R[4] + cr.LOOP), cr.MS, True, [cr.FAST] * cr.LOOP),
        "brake": (run(R[5], R[8]), cr.MS, False, go(R[5], R[8])), "walk": (run(0, cw.FRAMES), cw.MS, True, [cw.PATH / cw.FRAMES] * cw.FRAMES),
        "still": (run(0, 44), 50, True, None), "calm": (run(0, 44), 50, True, None),
        "turn": (run(0, ct.FRAMES), ct.MS, False, None), "turn_other": (run(0, ct.FRAMES), ct.MS, False, None),
        "rave": (run(0, 2 * rv.PER_BEAT), rv.MS, True, None),
        "offer": (run(S[0], S[1]), sy.MS, False, None), "hold": (run(S[1], S[1] + 22), sy.MS, True, None), "touch": (run(S[3], S[4]), sy.MS, False, None),
        "sync": (run(S[4], S[6]), sy.MS, False, None), "copy": (run(S[6], S[8]), sy.MS, False, None),
        "rummage": (run(G[1], G[4]), cg.MS, False, None), "show": (run(G[4], G[5]), cg.MS, False, None),
        "give": (run(G[5], G[7]), cg.MS, False, None), "spit": (run(G[7], G[9]), cg.MS, False, None),
    }
    return out | {n: (run(0, len(fc.frames(FACES[n]))), fc.MS, False, None) for n in FACES}


def sheet(rows):
    """The different pictures side by side in a sheet, cut to what any of them needs; which one each frame is; its place and boxes."""
    seen, order, keep = {}, [], []
    for px in rows:
        k = px.tobytes()
        if k not in seen:
            seen[k] = len(keep)
            keep.append(px)
        order.append(seen[k])
    ys, xs = np.nonzero(np.max([p[..., 3] for p in keep], axis=0))
    if not len(ys):
        return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    w, h = int(x1 - x0), int(y1 - y0)
    cols = max(1, min(len(keep), 2000 // w))
    im = np.zeros((-(-len(keep) // cols) * h, cols * w, 4), np.uint8)
    boxes = []
    for n, p in enumerate(keep):
        im[n // cols * h:(n // cols + 1) * h, n % cols * w:(n % cols + 1) * w] = p[y0:y1, x0:x1]
        b = np.nonzero(p[..., 3])
        if not len(b[0]):
            boxes.append([0, 0, 0, 0])
            continue
        boxes.append([int(b[1].min() - FOOT[0]), int(b[0].min() - FOOT[1]), int(np.ptp(b[1]) + 1), int(np.ptp(b[0]) + 1)])
    return im, {"cell": [w, h], "cols": cols, "at": [int(x0 - FOOT[0]), int(y0 - FOOT[1])], "order": order, "boxes": boxes}


def save(px, path):
    if os.path.exists(path) and np.array_equal(np.array(Image.open(path).convert("RGBA")), px):
        return
    Image.fromarray(px, "RGBA").save(path)


def fresh(out):
    """Nothing it is drawn from is newer than what was written last."""
    made = os.path.join(out, "walker.json")
    drawn = [os.path.join(HERE, f) for f in os.listdir(HERE) if f.startswith("lily_chest") and f.endswith(".py")]
    return os.path.exists(made) and all(os.path.getmtime(f) < os.path.getmtime(made) for f in drawn)


def main(out, force=False):
    os.makedirs(out, exist_ok=True)
    if fresh(out) and not force:
        print("the walking machine: nothing to draw")
        return
    all_ = clips()
    jobs = [(n, i) for n, c in all_.items() for i in c[0]]
    with ProcessPoolExecutor(6) as pool:
        done = dict(zip(jobs, pool.map(job, jobs, chunksize=6)))
    data, low = {}, {}
    for n, (frames, ms, loop, go) in all_.items():
        rows = [done[n, i] for i in frames]
        info = {}
        if isinstance(rows[0], tuple):
            over = [o if o is not None else np.zeros_like(b) for b, o, _ in rows]
            info["item"] = [p for _, _, p in rows]
            if made := sheet(over):
                save(made[0], os.path.join(out, n + "_over.png"))
                info["over"] = {k: v for k, v in made[1].items() if k != "boxes"}
            rows = [b for b, _, _ in rows]
        px, more = sheet(rows)
        assert not any(r[:, 0].any() or r[0].any() or r[:, -1].any() for r in rows), f"{n}: something leaves the canvas"
        low[n] = sorted({b[1] + b[3] for b in more["boxes"]})
        save(px, os.path.join(out, n + ".png"))
        data[n] = {"ms": ms, "loop": loop} | more | info | ({"go": go} if go else {})
    print("lowest rows:", low)
    AIR = ("launch", "roll", "brake", "rave")                                               # moves that may leave the ground
    bad = {n: v for n, v in low.items() if v[-1] > 1 or v[0] < (-1 if n in AIR else 0)}      # (a foot may press in by one row)
    assert not bad, f"not standing on the ground: {bad}"
    touch = lambda p: [round(float(p[0] - cs.CX), 1), round(float(p[1] + sy.UP + sy.TOP - FOOT[1]), 1)]
    points = {"meet": touch(sy.MEET), "eye": touch((22, 49)), "eye_front": touch((cs.CX, 49)), "snout": touch((6, 65)), "give": touch((cg.FAR[0] - 10, cg.FAR[1])),
              "sync_apart": int(sy.AT - sy.HER), "gift_apart": int(cg.AT - cg.HER), "top": touch((0, 0))[1],
              "ring": int(2 * sy.PULSE + int(sy.PULSE * 0.45)), "taken": 0, "coins": [int(G[8] - G[7] + 6 + 7 * k) for k in range(3)]}
    with open(os.path.join(out, "walker.json"), "w", newline="\n") as f:
        json.dump({"_about": "Written by Art/Pipeline/lily_chest_export.py; see there.", "points": points, "clips": data}, f, separators=(",", ":"))
    for old in os.listdir(out):
        if old.endswith(".png") and old[:-4].replace("_over", "") not in data:
            print("no longer used:", old)
    size = sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out) if f.endswith(".png"))
    print(len(data), "moves,", sum(len(d["boxes"]) for d in data.values()), "pictures,", size // 1024, "KB;", points)


if __name__ == "__main__":
    main(sys.argv[1], "--force" in sys.argv)
