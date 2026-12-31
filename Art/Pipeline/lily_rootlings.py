"""The rootlings (an event plant): little root people who follow whoever plucks them and carry things home.
plant_rootlings_00..04 = seeds in a row, shoots, leaves, full grown (their sprigs in a row), the row when they are out;
rootkin_<kind>_<leaf|bud|flower>_00 = one of them, a strip of FRAMES cells facing left: stand, blink, four steps, in the air, cheering, four steps
with the arms up under a load; rootkin_sprig_<kind>_<leaf|bud|flower>_00..02 = still in the ground, swaying: the top of its head, the stalk and what grows on it; rootkin_coin_00 = the big coin.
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
ramp("ruby eye", "4c0410", "940c20", "cc1c30", "f03848", "ff7478", "ffb8b4", "ffffff")
# A big head on a slim pear of a body, thin limbs, and a stalk that grows out of the head in the head's own colour. body: (aside, up from
# the ground, radius) from the top down; eyes: how high; apart: from the middle; each kind has something the others have not (odd)
BODY = {
    "carrot": dict(body=[(0, 20.5, 5.0), (0, 17.5, 5.3), (0, 12.6, 2.8), (0, 9, 3.4), (0, 6.5, 2.7)], eyes=19, arms=(2.6, 11.2), legs=(1.5, 5.5), apart=3.2, leg=0.85, odd="nose"),
    "radish": dict(body=[(0, 17, 6.3), (0, 11.6, 3.2), (0, 8, 3.7), (0, 6.5, 3.0)], eyes=17.6, arms=(2.9, 10.6), legs=(1.7, 5.5), apart=3.6, leg=0.85, odd="ears"),
    "beet": dict(body=[(0, 17, 7.2), (0, 11.4, 5.0), (0, 8, 6.0), (0, 6.6, 5.2)], eyes=18, arms=(5.0, 11), legs=(2.9, 5.5), apart=4.0, leg=1.25, odd="hairs"),
    "parsnip": dict(body=[(0, 14, 4.9), (0, 9.8, 2.2), (0, 7, 2.6), (0, 5.5, 2.0)], eyes=14.4, arms=(2.0, 8.8), legs=(1.2, 4.6), apart=2.9, leg=0.75, odd="ruby"),
    "turnip": dict(body=[(0, 18.5, 5.7), (0, 12.6, 3.0), (0, 8.8, 4.1), (0, 6.8, 3.2)], eyes=18.6, arms=(3.0, 11.2), legs=(1.8, 5.5), apart=3.4, leg=0.9, odd="belly"),
}
TOP = {k: max(up + r for _, up, r in b["body"]) for k, b in BODY.items()}


def stalk(x, y, sway=0.0, bent=0.0, tall=1.0, wide=2.7):
    """Out of the head at (x, y), back and up (they face left); bent: laid back flat, out of the way of a load."""
    end = (x + 5.5 + sway + 3 * bent, y - 17 * tall * (1 - 0.66 * bent))
    return [(x, y + 3.5, wide), (x + 0.2 + 0.6 * bent, y - 1.2, wide * 0.62), (x + 1.0 + sway * 0.4 + 2.4 * bent, y - 8 * tall * (1 - 0.45 * bent), 1.15), (*end, 0.8)]


def green(r, stem, kind):
    """The last of the stalk is green."""
    (x, y), (mx, my) = stem[-1][:2], stem[-2][:2]
    n = max(1.0, np.hypot(mx - x, my - y))
    m = np.hypot(r.xx - x, r.yy - y) < min(4.2, n * 0.55)
    ids = r.mat == r.id(kind)
    r.mat[m & ids] = r.id("sprig")


def tuft(r, end, kind, tip, bent=0.0):
    """What is at the end of the stalk: a leaf, a bud or a flower."""
    ex, ey = end
    if tip == "leaf":
        r.leaf([(ex - 0.6, ey + 0.4), (ex + 3, ey - 3.2 + 2.4 * bent), (ex + 7.6, ey - 3.6 + 4.6 * bent)], 2.7, "sprig", seed=len(kind), vein=3.0, peak=0.45)
        return
    mat = PETALS[kind]
    if tip == "bud":
        r.tube([(ex, ey - 0.4, 1.9), (ex + 1.6, ey - 3 + bent, 2.7), (ex + 3.2, ey - 5.6 + 2 * bent, 1.0)], mat)
        r.tube([[(ex - 1.4, ey - 0.8, 0.8), (ex, ey + 0.2, 1.3)], [(ex, ey + 0.2, 1.3), (ex + 2.0, ey + 0.2, 0.8)]], "sprig")
        return
    cx, cy = ex + 1, ey - 1.5
    for k in range(5):
        a = k * (2 * np.pi) / 5 - np.pi / 2
        r.tube([(cx + 3.5 * np.cos(a), cy + 3.3 * np.sin(a), 2.2)], mat, lift=0.04, shadow=0)
    r.tube([(cx, cy, 1.7)], "petal white" if mat == "petal gold" else "petal gold", lift=0.12)


def rootling(kind, tip, pose):
    """pose: 0 stand, 1 blink, 2-5 steps, 6 in the air, 7 cheering, 8-11 steps with the arms up."""
    r = Relief(CW, CH)
    b, g, x, mat = BODY[kind], CH - 1, CW / 2 - 1, kind
    step = pose - 2 if 2 <= pose <= 5 else pose - 8 if pose >= 8 else None
    up = pose >= 6
    bob = (0, 1, 0, 1)[step] if step is not None else 0
    lean = -0.8 if step is not None and not up else 0
    lx, lh = b["legs"]
    g_ = g - 1
    for s in (1, -1):                            # thin legs, small feet; in the air they trail apart
        if step is None:
            fx, fy = x + s * (lx + (1.8 if pose == 6 else 0.7)), g_ - (3 if pose == 6 else 0)
        else:
            a = step * np.pi / 2 + (0 if s > 0 else np.pi)
            fx, fy = x + s * lx * 0.4 + 3.6 * np.cos(a), g_ - max(0, 2.6 * np.sin(a))
        r.tube([(x + s * lx, g - lh - 1.5 - bob, b["leg"] + 0.2), ((x + s * lx + fx) / 2, (g - lh + fy) / 2 - bob, b["leg"]), (fx, fy - 0.6, b["leg"])], mat, lift=-0.12 if s < 0 else -0.02, shadow=0)
        r.tube([(fx + 0.3, fy - 0.2, b["leg"] + 0.25), (fx - 1.5, fy - 0.1, b["leg"] + 0.05)], mat, shadow=0)
    ax, ah = b["arms"]
    head = b["body"][0]
    hy, hr = g - head[1] - bob, max(w for _, _, w in b["body"])

    def arm(s):
        px, py = x + s * (ax - 0.4) + lean * 0.5, g - ah - bob
        if up:
            out = hr + 2.0 + (1.2 if pose == 7 else 0)
            pts = [(px, py, 0.9), (x + s * out, py - 2.5, 0.75), (x + s * out, g - TOP[kind] - 1.0 - bob + (1 if pose == 6 else 0), 0.95)]
        elif step is not None:
            sw = 3.2 * np.cos(step * np.pi / 2 + (np.pi if s > 0 else 0))
            pts = [(px, py, 0.9), (px + s * 2.2 + sw * 0.4, py + 2, 0.75), (px + s * 2.0 + sw, py + 4.2, 0.95)]
        else:
            pts = [(px, py, 0.9), (px + s * 2.6, py + 1.8, 0.75), (px + s * 3.2, py + 4.6, 0.95)]
        r.tube(pts, mat, lift=-0.04, shadow=0)

    odd = b["odd"]
    if odd == "ears":                            # two broad ears
        for s in (1, -1):
            r.leaf([(x + s * 4.5 + lean, hy - 1), (x + s * 8.5 + lean, hy - 3.6), (x + s * 11.5 + lean, hy - 5.2)], 2.3, mat, vein=99, shadow=0)
    if odd == "hairs":                           # three stiff hairs to a side
        for s in (1, -1):
            for dx, dy, ex_, ey_ in ((4.6, -5, 7.6, -9.2), (6.0, -3.4, 10.4, -6), (6.8, -1.4, 11.2, -2.4)):
                r.stroke([(x + s * dx + lean, hy + dy), (x + s * ex_ + lean, hy + ey_)], mat, 1)
    arm(1)
    sway = (0, 0, 1.2, 0, -1, 0, 0, 1, 1, 0, -1, 0)[pose] + (1.5 if pose == 6 else 0)
    bent = 1 if pose >= 8 else 0
    stem = stalk(x + lean, g - TOP[kind] - bob, sway, bent, 1.0, min(3.4, head[2] * 0.52))
    top = g - TOP[kind] - bob
    rings = lambda t, u, px, py: np.where((py > top + 1) & (np.floor(t) % 4 == 3) & (np.abs(u) > 0.5 + 0.4 * noise(t / 3, u * 0 + 3, 4)), -0.17, 0)
    r.tube([[(x + o + lean * min(1, h / 16), g - h - bob, w) for o, h, w in b["body"]], stem], mat, rings if kind in ("carrot", "parsnip") else None, gain=1.0, lift=0.0 if kind == "parsnip" else -0.13)
    if kind == "radish":                         # its lower end is white, and so is the turnip's belly
        r.swap(r.yy > g - 9.5 - bob + 1.4 * noise(r.xx / 2.2, r.yy * 0, 8), mat, "radish tip")
    if kind == "turnip":
        r.swap((r.yy > g - 11 - bob + 1.4 * noise(r.xx / 2.4, r.yy * 0, 5)) & (r.yy < g - 4 - bob) & (np.abs(r.xx - x) < 3.4), mat, "radish tip")
    arm(-1)
    green(r, stem, kind)
    tuft(r, stem[-1][:2], kind, tip, bent)
    r.tidy()
    # the face looks where it goes
    ex, ey, d = x - 1.2 + lean, g - b["eyes"] - bob, b["apart"]
    for s in (-1, 1):
        cx = ex + s * d
        if pose in (1, 7):                       # shut, or happy arches
            q = 1 if pose == 7 else 0
            r.dot(mat, 0, (cx - 1.5, ey + q), (cx - 0.5, ey), (cx + 0.5, ey), (cx + 1.5, ey + q))
            continue
        left, eye_top = int(round(cx - 1.5)), int(round(ey - 1.5))
        disc = (r.xx >= left) & (r.xx <= left + 3) & (r.yy >= eye_top) & (r.yy <= eye_top + 3)
        disc &= ~(((r.xx == left) | (r.xx == left + 3)) & ((r.yy == eye_top) | (r.yy == eye_top + 3)))
        rim = grown(disc) & ~disc & (r.mat > 0) & (r.tone > 0)
        r.tone[rim] = np.where(odd == "ruby", np.minimum(r.tone[rim], 2), np.clip(r.tone[rim], 2, 3))
        if odd == "ruby":
            r.mat[disc], r.tone[disc] = r.id("ruby eye"), 3
            r.dot("ruby eye", 6, (left + 1, eye_top + 1))
            r.dot("ruby eye", 1, (left + 1, eye_top + 3), (left + 2, eye_top + 3), (left + 3, eye_top + 2))
            continue
        r.mat[disc], r.tone[disc] = r.id("eye"), 4
        r.dot("eye", 0, *[(left + i, eye_top + j) for i in (1, 2) for j in (1, 2)])
    my = ey + 3.6
    if odd == "nose":                            # pointed, straight ahead
        r.tube([(ex - 0.6, ey + 2.6, 1.3), (ex - 3.0, ey + 2.9, 0.9), (ex - 6.6, ey + 2.6, 0.55)], mat, lift=0.1, inner=2, shadow=0)
        my += 1.4
    if pose in (6, 7):
        r.dot(mat, 0, (ex - 1, my), (ex, my), (ex + 1, my), (ex, my + 1))
    elif up:
        r.dot(mat, 0, (ex - 1, my), (ex, my), (ex + 1, my))
    elif odd != "nose":
        r.dot(mat, 0, (ex, my), (ex + 1, my))
    return np.array(r.picture())


HIGH = {"carrot": 1.0, "radish": 0.8, "beet": 0.95, "parsnip": 0.78, "turnip": 1.05}      # in the ground: one high, one low, so each is seen
DEEP = 36                                        # the height of such a picture


def planted(kind, tip, sway):
    """In the ground: the top of its head looks out, the stalk stands straight up."""
    r = Relief(CW, DEEP)
    g, x, tall = DEEP - 1, CW / 2, HIGH[kind]
    wide = 4.8 if kind == "beet" else 3.7 if kind == "parsnip" else 4.3
    end = (x + sway, g - 6 - 11 * tall)
    stem = [(x, g - 5.6, 2.3), (x, g - 8.6, 1.15), (x + sway * 0.35, g - 6 - 7 * tall, 0.95), (*end, 0.7)]
    r.tube([[(x, g - 2.4, wide), (x, g - 1.2, wide)], stem], kind, lift=0.0 if kind == "parsnip" else -0.1)
    green(r, stem, kind)
    (ex, ey), t = end, sway * 0.5
    mat = PETALS[kind]
    if tip == "leaf":
        r.leaf([(ex, ey + 1), (ex + t * 0.5, ey - 5), (ex + t, ey - 12)], 3.5, "sprig", seed=len(kind), vein=3.0, peak=0.45, lift=0.05)
    elif tip == "bud":
        r.tube([(ex, ey - 2.2, 2.9), (ex + t * 0.6, ey - 5, 3.4), (ex + t, ey - 9, 1.7)], mat)
        r.stroke([(ex + t * 0.8 + 0.6, ey - 7), (ex + 0.6, ey - 4)], mat, 3)
        r.tube([[(ex - 2.6, ey - 2.4, 0.7), (ex, ey - 0.2, 1.4)], [(ex, ey - 0.2, 1.4), (ex + 2.6, ey - 2.4, 0.7)]], "sprig")
    else:                                        # seen from the side: flat and open
        r.tube([(ex, ey, 1.2), (ex, ey - 1, 1.6)], "sprig")
        for dx, dy, w in ((-3.6, -4.4, 1.5), (3.6, -4.4, 1.5), (0, -4.9, 1.6), (-5, -2.8, 1.8), (5, -2.8, 1.8), (-1.6, -2.2, 1.9), (1.8, -2.2, 1.9)):
            r.tube([(ex + dx * 0.4, ey + dy, w * 0.8), (ex + dx, ey + dy + t * dx * 0.08, w)], mat, lift=0.05, shadow=0)
        r.tube([(ex - 1.3, ey - 4, 1.1), (ex + 1.3, ey - 4, 1.1)], "petal white" if mat == "petal gold" else "petal gold", lift=0.1, shadow=0)
    for dx, up, w in ((-wide - 0.8, 0.6, 1.6), (wide + 0.8, 0.6, 1.6), (-2.2, -0.4, 1.2), (2.4, -0.4, 1.2)):
        r.tube([(x + dx, g - up, w)], "earth", shadow=0)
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
                t = (-0.8, 0.8, 0, -0.8, 0.8)[i]
                stem = [(m + dx, BASE - 4, 1.7), (m + dx, BASE - 8, 1.1), (m + dx + t, BASE - 11, 0.8)]
                r.tube(stem, KINDS[i], lift=-0.08)
                green(r, stem, KINDS[i])
                r.leaf([(m + dx + t, BASE - 10), (m + dx + t * 1.5, BASE - 14), (m + dx + t * 2, BASE - 18)], 2.5, "sprig", vein=3)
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
            im.alpha_composite(Image.fromarray(planted(KINDS[i], "leaf", 0)), (int(m + dx - CW / 2), BASE + 1 - DEEP - 2))
        px = np.array(im)
    return px


def pictures():
    for k in range(5):
        yield f"plant_rootlings_{k:02d}", row(k)
    for kind in KINDS:
        for tip in TIPS:
            yield f"rootkin_{kind}_{tip}_00", np.hstack([rootling(kind, tip, p) for p in range(FRAMES)])
            for i, sway in enumerate((-1.6, 0, 1.6)):
                yield f"rootkin_sprig_{kind}_{tip}_{i:02d}", planted(kind, tip, sway)
    yield "rootkin_coin_00", np.array(lily_drack.big_coin("gold").convert("RGBA"))


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 4, {n: Image.fromarray(np.ascontiguousarray(p)) for n, p in pictures()}
    rows = [[f"plant_rootlings_{k:02d}" for k in range(5)]] + [[f"rootkin_{k}_{TIPS[i % 3]}_00"] for i, k in enumerate(KINDS)] + [[f"rootkin_sprig_{k}_{t}_01" for t in TIPS for k in KINDS]]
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
