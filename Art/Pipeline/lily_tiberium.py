"""Tiberium for the game: the finds (green and blue) and the pictures of the taskbar event, drawn by lily_event_plants.py.
Usage: python -I lily_tiberium.py <out_dir>            -> the game's pictures, and assets/data/tiberium.json
       python -I lily_tiberium.py <out_dir> --sheet    -> tiberium_game.png, everything on one sheet
Pictures (kind = tib or blue):
  tibpod_<kind>_NN.png    one pod shape, its growth side by side: mound, closed, then opening to full grown (STEPS), and last cut down
  tibdeep_<kind>_NN.png   its roots in the taskbar, growing (DEEP)
  tibtree_<kind>_00.png   the blossom tree, drawing breath (SWELL); tibtreedeep_<kind>_00.png its deep roots
  tibbit_<kind>_00.png    a broken-off crystal, turning
  plant_<crop>_00.png     the mound she waters
Each but the last two has a twin <name>-light_NN.png that tells the game's shader what shines: red = what it is (128 crystal,
255 glowing sap), green = its tone (1-6) x 40, blue = how much of the halo falls here. The game moves the light, never the drawing.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import RAMPS, Relief, noise

KINDS = ("tib", "blue")
# half width, height, crown, seed, tilt, whether a dead bush stands beside it
SHAPES = ((21, 17, "big", 2, 0, 1), (15, 11, "mid", 1, 0, 0), (17, 12, "wide", 13, 2.5, 1), (12, 8, "small", 9, 1, 0), (9, 7, "small", 4, -1.5, 1), (9, 6, "small", 17, 1, 0))
STEPS = (0.25, 0.4, 0.55, 0.7, 0.85, 1.0)
DEEP = (0.25, 0.5, 0.75, 1.0)
SWELL = (-0.5, 0.0, 0.25, 0.5, 0.75, 1.0)
CELL, HIGH, BASE = 108, 84, 81                         # a pod's cell and the last row above the ground
CROPS = {"tiberium": "tib", "tiberium_tree": "tib", "tiberium_blue": "blue", "tiberium_blue_tree": "blue"}


def find(kind):
    """The crystal she keeps: a cluster of blunt columns broken off with a piece of the pod it stood in."""
    r = Relief(25, 25)
    r.crystal(7.5, 19, -24, 12, 5, kind, 3, off=-0.1)
    r.crystal(16.5, 19, 25, 11, 5, kind, 5, off=0.12)
    r.crystal(12, 20, 3, 17, 7.4, kind, 1, off=0.12)
    e = (r.xx - 12) / 8.5
    line = r.yy - 17.6 - np.sqrt(np.clip(1 - e ** 2, 0, 1)) * 2
    chunk = (np.abs(e) <= 1) & (line >= 0) & (line <= 3.6 - 1.6 * np.abs(e) + (noise(r.xx / 2.0, r.xx * 0, 4) - 0.5) * 1.6)
    ep.ringed(r, chunk, 12, 9, line, 3)
    rim = chunk & (line < 1)
    r.tone[rim] = np.where(e < 0.3, 6, 4)[rim]
    r.swap(rim & (np.abs(e) < 0.45), "wood", ep.GLOW[kind], 5)
    r.tidy()
    px = r.picture()
    on = px[..., 3] > 0
    ys, xs = np.where(on.any(1))[0], np.where(on.any(0))[0]
    return px[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]


def pod(i, stage, kind):
    """One pod at one step; what is round it (crust, roots, earth) keeps its full width once it is grown."""
    half, high, crown, seed, tilt, bush = SHAPES[i]
    r, b, c = Relief(CELL, HIGH), BASE, CELL // 2
    if stage != "mound":
        creep = 0.75 if stage == "closed" else 1.0 if stage == "cut" else 0.75 + 0.25 * stage
        ep.moss(r, c - (half + 20) * creep, c + (half + 20) * creep, b, seed, kind)
        if bush and stage != "closed" and (stage == "cut" or stage > 0.5):
            ep.twigs(r, c + (half + 7) * (1 if i else -1), b, seed, 0.7)
        ep.roots(r, c, b, (half + 13) * creep, seed, kind, 0.8 * creep)
    ep.soil(r, c - half - 5, c + half + 5, b, 7 if stage == "mound" else 4, seed)
    if stage == "mound":
        glow = ep.GLOW[kind]
        r.stroke([(c - 7, b - 3), (c - 3, b - 5), (c + 1, b - 4), (c + 5, b - 5)], glow, 4), r.stroke([(c, b - 4), (c + 2, b - 1)], glow, 3), r.dot(glow, 6, (c - 3, b - 5))
    elif stage == "closed":
        ep.closed_pod(r, c, b - 2, half * 0.8, high, kind, seed)
    else:
        ep.tib_pod(r, c, b - 2, half, high, crown, kind, seed, 0.16 if stage == "cut" else stage, tilt)
    r.ground(b).tidy()
    return r


def halo(r, kind, near=4, far=9):
    lit = np.zeros(r.mat.shape)
    for name, k in ((kind, 1.0), (ep.GLOW[kind], 0.7)):
        if name in r.names:
            lit += (r.mat == r.names.index(name)) * k
    return np.clip(ep.soft(lit, near) * 1.1 + ep.soft(lit, far) * 0.9, 0, 1)


def light(r, kind, base=None):
    """(the picture, its light map)"""
    px, m = r.picture(), np.zeros((r.h, r.w, 4), np.uint8)
    for name, k in ((kind, 128), (ep.GLOW[kind], 255)):
        if name in r.names:
            on = (r.mat == r.names.index(name)) & (r.tone > 0)
            m[on, 0], m[on, 1] = k, r.tone[on] * 40
    glow = halo(r, kind) if base is not None else halo(r, kind, 2, 2)
    if base is not None:
        glow[base + 1:] = 0
    m[..., 2] = glow * 255
    m[..., 3] = 255
    return px, m


def strip(cells):
    return tuple(np.concatenate(layer, 1) for layer in zip(*cells))


def blossom(swell, kind):
    r = ep.blossom(swell, False, kind)
    r.tidy()
    return r


def tree_roots(kind):
    r = ep.deep(100, [(50, 19, 8)], kind)
    if kind == "blue":
        r.names = [ep.BLUE["bark"] if n == "bark" else n for n in r.names]
    return r


def bits(kind):
    """A splinter in eight turns, 14 px each."""
    out = []
    for i in range(8):
        r = Relief(14, 14)
        a = np.radians(i * 45)
        r.crystal(7 - np.sin(a) * 4.5, 7 + np.cos(a) * 4.5, i * 45, 9, 4.6, kind, 2)
        out.append(r.picture())
    return np.concatenate(out, 1)


def pictures():
    for kind in KINDS:
        for i in range(len(SHAPES)):
            yield f"tibpod_{kind}", i, strip([light(pod(i, s, kind), kind, BASE) for s in ("mound", "closed", *STEPS, "cut")])
            yield f"tibdeep_{kind}", i, strip([light(ep.deep(CELL, [(CELL // 2, SHAPES[i][0], SHAPES[i][3])], kind, k), kind) for k in DEEP])
        yield f"tibtree_{kind}", 0, strip([light(blossom(s, kind), kind, 113) for s in SWELL])
        yield f"tibtreedeep_{kind}", 0, light(tree_roots(kind), kind)
        yield f"tibbit_{kind}", 0, (bits(kind),)
    for crop, kind in CROPS.items():
        still = ep.alight(pod(0, "mound", kind), None, BASE)[:BASE + 1]
        on = np.where(still[..., 3].any(0))[0]
        rows = np.where(still[..., 3].any(1))[0]
        side = min(on[0], CELL - 1 - on[-1])                 # its middle stays the pod's middle
        yield f"plant_{crop}", 0, (still[rows[0]:, side:CELL - side],)


def hexes(name):
    return ["%02x%02x%02x" % tuple(int(v) for v in c) for c in RAMPS[name]]


def write(out):
    for name, n, layers in pictures():
        for px, tail in zip(layers, ("", "-light")):
            Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, f"{name}{tail}_{n:02d}.png"))
    data = {
        "_about": "Written by Art/Pipeline/lily_tiberium.py with the pictures (which explains them); read by src/Body/FieldArt.cs. Art px.",
        "cell": [CELL, HIGH], "base": BASE, "steps": len(STEPS) + 3, "deep": [CELL, ep.DEPTH + 1, len(DEEP)],
        "tree": [96, 116, 113, len(SWELL)], "tree_deep": 100,
        "shapes": [{"half": s[0], "high": s[1], "tall": round(s[1] + s[0] * 2 * max(c[2] for c in ep.CROWNS[s[2]]))} for s in SHAPES],
        "kinds": {k: {"crystal": hexes(k), "glow": hexes(ep.GLOW[k]), "shine": "%02x%02x%02x" % ep.SHINE[k]} for k in KINDS},
    }
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "data", "tiberium.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=1) + "\n")


def sheet(out):
    z, rows = 2, [layers[0] for name, _, layers in pictures() if name.startswith(("tibpod", "tibdeep", "tibtree", "tibbit"))]
    finds = [find(k) for k in KINDS]
    w = max(p.shape[1] for p in rows) * z + 20
    im = Image.new("RGBA", (w, sum(p.shape[0] * z + 6 for p in rows) + 190), (74, 92, 112, 255))
    x = 10
    for p in finds + [np.array(Image.open(os.path.join(ep.GAME, "find_tiberium_00.png")).convert("RGBA"))]:
        for k in (7, 2):
            pic = Image.fromarray(np.ascontiguousarray(p)).resize((p.shape[1] * k, p.shape[0] * k), Image.NEAREST)
            im.alpha_composite(pic, (x, 10))
            x += pic.width + 14
    y = 184
    for p in rows:
        im.alpha_composite(Image.fromarray(np.ascontiguousarray(p)).resize((p.shape[1] * z, p.shape[0] * z), Image.NEAREST), (10, y))
        y += p.shape[0] * z + 6
    im.convert("RGB").save(os.path.join(out, "tiberium_game.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
