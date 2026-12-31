"""The rootlings (an event plant): little root people who follow whoever plucks them and carry things home.
plant_rootlings_00..04 = seeds in a row, shoots, leaves, full grown (their sprigs in a row), the row when they are out;
rootkin_<kind>_<leaf|bud|flower>_00 = one of them, a strip of FRAMES cells facing left: stand, blink, four steps, in the air, cheering, four steps
with the arms up under a load; rootkin_sprig_<kind>_00..02 = its sprig, still in the ground, swaying; rootkin_coin_00 = the big coin.
Usage: python -I lily_rootlings.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_drack
import lily_event_plants as ep
from lily_relief import Relief, grown, noise, ramp

KINDS = ("carrot", "radish", "beet", "parsnip", "turnip")
TIPS = ("leaf", "bud", "flower")
CW, CH = 34, 50                                  # a cell; its bottom row is the ground
FRAMES = 12
W, H = 88, 40                                    # the row in the ground
BASE = H - 3
ROW = (-28, -14, 0, 14, 28)                      # where they stand in it (BodyController's art px from its middle)

ramp("carrot", "6a1e08", "a83c0c", "d45c14", "f07c20", "fc9c38", "ffc068", "ffe4b0")
ramp("radish", "5c0820", "98142c", "c8283c", "e84854", "f87478", "ffa8a4", "ffe0dc")
ramp("radish tip", "78505c", "b08890", "d4b0b4", "ecd0d0", "f8e4e2", "fff2f0", "ffffff")
ramp("beet", "2c0a38", "4c1858", "702878", "943c98", "b85cb8", "dc90d8", "f8d0f4")
ramp("parsnip", "7c5c34", "b08c58", "d4b47c", "ecd4a0", "f8e8c0", "fff6dc", "ffffff")
ramp("turnip", "0c2c58", "184c88", "2870b8", "4094dc", "6cb8f4", "a4d8ff", "e0f4ff")
ramp("sprig", "143c14", "20601c", "34842c", "50a83c", "78c850", "a8e478", "dcfcb4")
ramp("eye", "1c1420", "a8a8c0", "d0d0e0", "f0f0f8", "ffffff", "ffffff", "ffffff")
ramp("petal white", "8c7c94", "c0b0c8", "dcd0e0", "f0e8f2", "fcf8fc", "ffffff", "ffffff")
ramp("petal pink", "8c3c64", "c4648c", "e48cac", "f8b0c8", "ffd0de", "ffe8f0", "ffffff")
ramp("petal gold", "8c5c08", "c48c14", "e8b428", "fcd448", "ffe87c", "fff4b4", "fffce4")
ramp("petal sky", "34588c", "5c88c0", "84b0e0", "acd0f4", "cce4fc", "e8f4ff", "ffffff")
PETALS = {"carrot": "petal white", "radish": "petal pink", "beet": "petal gold", "parsnip": "petal gold", "turnip": "petal sky"}
# body (aside, up from the ground, radius) from the top down; where the eyes, the arms and the legs are; how far apart the eyes; how thick a leg
BODY = {
    "carrot": dict(body=[(0, 21.5, 4.9), (0, 17, 5.2), (0, 11, 3.9), (0, 7, 2.6)], eyes=18, arms=(4.6, 13.5), legs=(1.5, 6), apart=2.7, leg=1.15),
    "radish": dict(body=[(0, 15.5, 7.4), (0, 9.5, 5.0), (0, 6, 2.6)], eyes=16.5, arms=(6.6, 12.5), legs=(2.0, 6), apart=3.0, leg=1.15),
    "beet": dict(body=[(-1.6, 15, 7.4), (1.6, 15, 7.4), (0, 9, 6.4)], eyes=17, arms=(8.2, 13), legs=(3.6, 5), apart=3.4, leg=1.6),
    "parsnip": dict(body=[(0, 17.5, 4.6), (0, 13, 4.4), (0, 8, 2.8), (0, 6, 2.0)], eyes=16.6, arms=(3.9, 11.5), legs=(1.3, 5.5), apart=2.5, leg=0.95),
    "turnip": dict(body=[(0, 22, 3.6), (0, 17, 5.0), (0, 11, 6.6), (0, 8, 5.2)], eyes=17, arms=(5.8, 12.5), legs=(2.4, 5.5), apart=2.8, leg=1.15),
}
TOP = {k: max(up + r for _, up, r in b["body"]) for k, b in BODY.items()}


def sprig(r, x, y, kind, tip, sway=0.0, forward=0.0, tall=1.0):
    """What grows out of its head: a stalk and a leaf, a bud or a flower. sway: aside at the top; forward: bent down in front (0..1)."""
    high = 11 * tall
    ex, ey = x + sway - 9 * forward, y - high * (1 - 0.55 * forward)
    mid = (x + sway * 0.25 - 2 * forward, y - high * (0.6 + 0.2 * forward))
    r.tube([(x, y + 1.5, 1.2), (*mid, 0.9), (ex, ey, 0.8)], "sprig", lift=0.05)
    side = -1
    if tip == "leaf":
        r.leaf([(ex, ey), (ex + side * 4, ey - 4), (ex + side * 9, ey - 2.4)], 2.9, "sprig", seed=len(kind), vein=3.0, peak=0.45)
        r.leaf([(ex, ey), (ex + 3, ey - 3.4), (ex + 6, ey - 3)], 1.9, "sprig", vein=3.0, lift=-0.06)
        return
    mat = PETALS[kind]
    if tip == "bud":
        r.leaf([(ex, ey), (ex + 3, ey - 2.4), (ex + 6, ey - 1.6)], 1.7, "sprig", vein=3.0)
        r.tube([(ex, ey - 1.5, 2.3), (ex + side * 0.8, ey - 5, 1.8), (ex + side * 1.0, ey - 7, 0.6)], mat)
        r.tube([(ex, ey - 0.4, 1.7)], "sprig")
        return
    cx, cy = ex + side * 0.5, ey - 2.5
    for k in range(5):
        a = k * (2 * np.pi) / 5 - np.pi / 2
        r.tube([(cx + 3.3 * np.cos(a), cy + 3.1 * np.sin(a), 2.1)], mat, lift=0.04, shadow=0)
    r.tube([(cx, cy, 1.7)], "petal white" if mat == "petal gold" else "petal gold", lift=0.12)


def rootling(kind, tip, pose):
    """pose: 0 stand, 1 blink, 2-5 steps, 6 in the air, 7 cheering, 8-11 steps with the arms up."""
    r = Relief(CW, CH)
    b, g, x = BODY[kind], CH - 1, CW / 2
    step = pose - 2 if 2 <= pose <= 5 else pose - 8 if pose >= 8 else None
    up = pose >= 6
    bob = (0, 1, 0, 1)[step] if step is not None else 0
    lean = -0.8 if step is not None and not up else 0
    mat = kind
    lx, lh = b["legs"]
    g_ = g - 1
    # legs: near and far; in the air they trail apart
    for s in (1, -1):
        if step is None:
            fx, fy = x + s * (lx + (1.8 if pose == 6 else 0.7)), g_ - (3 if pose == 6 else 0)
        else:
            a = step * np.pi / 2 + (0 if s > 0 else np.pi)
            fx, fy = x + s * lx * 0.4 + 3.4 * np.cos(a), g_ - max(0, 2.6 * np.sin(a))
        r.tube([(x + s * lx, g - lh - 1 - bob, b["leg"] + 0.3), ((x + s * lx + fx) / 2, (g - lh + fy) / 2 - bob, b["leg"]), (fx, fy - 0.6, b["leg"])], mat, lift=-0.12 if s < 0 else -0.02, shadow=0)
        r.tube([(fx + 0.4, fy - 0.3, b["leg"] + 0.4), (fx - 1.3, fy - 0.2, b["leg"] + 0.2)], mat, shadow=0)
    ax, ah = b["arms"]

    def arm(s):
        px, py = x + s * (ax - 0.8) + lean, g - ah - bob
        if up:
            wave = 1.5 if pose == 7 else 0
            hx, hy = x + s * (ax + 1.6 + wave), g - TOP[kind] - 1.5 - bob + (1 if pose == 6 else 0)
            pts = [(px, py, 1.2), (x + s * (ax + 2.8), (py + hy) / 2 + 1.5, 1.0), (hx, hy, 1.1)]
        elif step is not None:
            sw = 3.2 * np.cos(step * np.pi / 2 + (np.pi if s > 0 else 0))
            pts = [(px, py, 1.2), (px + s * 1.8 + sw * 0.4, py + 3, 1.0), (px + s * 1.4 + sw, py + 5, 1.1)]
        else:
            pts = [(px, py, 1.2), (px + s * 2.4, py + 2.6, 1.0), (px + s * 2.4, py + 5.6, 1.1)]
        r.tube(pts, mat, lift=-0.06, shadow=0)

    arm(1)
    rings = lambda t, u, px, py: np.where((np.floor(t) % 4 == 3) & (np.abs(u) > 0.35 + 0.5 * noise(t / 3, u * 0 + 3, 4)), -0.17, 0)
    r.tube([(x + a + lean * h / 20, g - h - bob, w) for a, h, w in b["body"]], mat, rings if kind in ("carrot", "parsnip") else None, gain=1.05, lift=0.02)
    if kind == "radish":                         # its lower end is white
        r.swap(r.yy > g - 9.6 - bob + 1.6 * noise(r.xx / 2.2, r.yy * 0, 8), "radish", "radish tip")
    if kind == "turnip":
        r.swap((r.yy > g - 9.5 - bob + 1.8 * noise(r.xx / 2.4, r.yy * 0, 5)) & (np.abs(r.xx - x) < 6.5), "turnip", "radish tip")
    if kind == "beet":                           # a pale vein or two
        for s in (-1, 1):
            r.stroke([(x + s * 5.5, g - 11 - bob), (x + s * 3.4, g - 7 - bob)], "beet", 5)
    arm(-1)
    sway = (0, 0, 1.5, 0, -1, 0, 0, 1, 1, 0, -1, 0)[pose] + (2 if pose == 6 else 0)
    sprig(r, x + (b["body"][0][0] if kind != "beet" else 0) + lean, g - TOP[kind] - bob + 1, kind, tip, sway, forward=1 if pose >= 8 else 0, tall=1.0)
    r.tidy()
    # the face looks where it goes
    ex, ey, d = x - 1.3 + lean, g - b["eyes"] - bob, b["apart"]
    for s in (-1, 1):
        cx = ex + s * d
        if pose == 1:
            r.stroke([(cx - 1.5, ey + 0.6), (cx + 1.5, ey + 0.6)], mat, 0)
            continue
        if pose == 7:                            # happy arches
            r.dot(mat, 0, (cx - 2, ey + 1), (cx - 1, ey), (cx, ey - 1), (cx + 1, ey), (cx + 2, ey + 1))
            continue
        left, top = int(round(cx - 2)), int(round(ey - 2))
        white = (r.xx >= left) & (r.xx <= left + 3) & (r.yy >= top) & (r.yy <= top + 4)
        white &= ~(((r.xx == left) | (r.xx == left + 3)) & ((r.yy == top) | (r.yy == top + 4)))
        ring = grown(white) & ~white                         # a rim in its own dark tone: nothing black round the eyes
        r.mat[ring], r.tone[ring] = r.id(mat), 1
        r.mat[white], r.tone[white] = r.id("eye"), 4
        r.dot("eye", 0, *[(left + i, top + j) for i in (0, 1) for j in (1, 2, 3)])
        r.dot("eye", 4, (left + 1, top + 1))
    my = ey + 4
    if pose in (6, 7):
        r.dot(mat, 0, (ex - 1, my), (ex, my), (ex + 1, my), (ex, my + 1))
    else:
        r.dot(mat, 0, (ex - 1, my), (ex, my + (0 if up else 1)), (ex + 1, my))
    return np.array(r.picture())


HIGH = {"carrot": 1.0, "radish": 0.62, "beet": 0.95, "parsnip": 0.6, "turnip": 1.05}      # in the ground: one high, one low, so each is seen


def planted(kind, sway):
    r = Relief(CW, 30)
    g = 29
    sprig(r, CW / 2, g - 4, kind, "leaf", sway * HIGH[kind], tall=HIGH[kind])
    for dx, up, s in ((-3, 1.2, 1.8), (3, 1.2, 1.8), (0, 1.6, 2.6)):
        r.tube([(CW / 2 + dx, g - up, s)], "earth", shadow=0)
    r.tidy()
    return np.array(r.ground(g).picture())


def row(k):
    r = Relief(W, H)
    m = W / 2
    if k in (1, 2):
        for i, dx in enumerate(ROW):
            if k == 1:
                r.leaf([(m + dx, BASE - 4), (m + dx - 1.5, BASE - 8), (m + dx - 4.5, BASE - 9.5 - i % 2)], 1.9, "sprig", vein=3)
                r.leaf([(m + dx, BASE - 4), (m + dx + 1.5, BASE - 7), (m + dx + 4, BASE - 8)], 1.6, "sprig", vein=3)
            else:
                sprig(r, m + dx, BASE - 5, KINDS[i], "leaf", (-1, 1, 0, -1, 1)[i], tall=0.45)
    ep.soil(r, m - 37, m + 37, BASE, 6, 27)
    if k == 0:
        for dx in ROW:
            r.tube([(m + dx, BASE - 6.4, 1.7)], "parsnip", lift=0.1)
    if k == 4:                                   # five little holes
        for dx in ROW:
            r.lay(((r.xx - m - dx) / 3.6) ** 2 + ((r.yy - BASE + 5.4) / 1.6) ** 2 <= 1, "earth", np.where(r.yy < BASE - 5, 0, 1), inner=0, shadow=0)
    r.tidy()
    px = np.array(r.ground(BASE).picture())[:BASE + 1]
    if k == 3:
        im = Image.fromarray(np.ascontiguousarray(px))
        for i, dx in enumerate(ROW):
            im.alpha_composite(Image.fromarray(planted(KINDS[i], 0)), (int(m + dx - CW / 2), BASE + 1 - 30 - 3))
        px = np.array(im)
    return px


def pictures():
    for k in range(5):
        yield f"plant_rootlings_{k:02d}", row(k)
    for kind in KINDS:
        for tip in TIPS:
            yield f"rootkin_{kind}_{tip}_00", np.hstack([rootling(kind, tip, p) for p in range(FRAMES)])
        for i, sway in enumerate((-1.6, 0, 1.6)):
            yield f"rootkin_sprig_{kind}_{i:02d}", planted(kind, sway)
    yield "rootkin_coin_00", np.array(lily_drack.big_coin("gold").convert("RGBA"))


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 4, {n: Image.fromarray(np.ascontiguousarray(p)) for n, p in pictures()}
    rows = [[f"plant_rootlings_{k:02d}" for k in range(5)]] + [[f"rootkin_{k}_{TIPS[i % 3]}_00"] for i, k in enumerate(KINDS)] + [[f"rootkin_{k}_flower_00"] for k in KINDS[:2]]
    im = Image.new("RGBA", (max(sum(pics[n].width + 6 for n in r) for r in rows) * z, sum(max(pics[n].height for n in r) + 4 for r in rows) * z), (74, 92, 112, 255))
    y = 0
    for r in rows:
        x, h = 0, max(pics[n].height for n in r)
        for n in r:
            p = pics[n]
            im.alpha_composite(p.resize((p.width * z, p.height * z), Image.NEAREST), (x, (y + h - p.height) * z))
            x += (p.width + 6) * z
        y += h + 4
    im.convert("RGB").save(os.path.join(out, "rootlings.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
