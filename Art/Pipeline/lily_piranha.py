"""The piranha plant in its pipe (an event plant): plant_piranha_00..04 = mound, the pipe's rim breaking through, the pipe up, full grown,
beaten; piranha_00 = it is down in the pipe, then 13 looks (LOOKS) facing left and the same facing right.
Usage: python -I lily_piranha.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import Relief, ramp

W, H = 90, 82
BASE = H - 3
PIPE = 23                                      # the pipe's mouth above the ground, art px      (Brain.PipePlant.cs: PipeMouth)
UP, LUNGE = 53, (20, 51)                       # its head's middle above the ground; ahead and above, as it lunges (PipeHead, PipeLunge)
#        name      head above the ground / how far the mouth gapes (degrees)
LOOKS = ("rise1", "rise2", "rise3", "shut", "half", "open", "reach", "gape", "snap", "struck", "pressed", "beaten1", "beaten2")
ramp("bulb", "3a0610", "7c0f1c", "a81a24", "d02c2c", "ea4a38", "f8785a", "ffb498")
ramp("bulb spot", "6c3a34", "b08478", "ccac98", "e4d0b8", "f4e8d4", "fcf6ea", "ffffff")
ramp("lip", "6a4038", "b88a78", "d4b09c", "ecd2bc", "f8e8d6", "fffaf0", "ffffff")
ramp("tooth", "7a746c", "c8c4b8", "dcdad0", "f0efe8", "fafaf6", "ffffff", "ffffff")
ramp("maw", "180408", "2a060c", "3c0a12", "540e18", "741824", "982838", "c04454")
ramp("pipe", "0a2c1c", "0f4a2a", "16683a", "248c4c", "42b064", "7cd48c", "c8f4c8")
ramp("brass", "3c260a", "6c4812", "98701c", "c49a30", "e4c050", "f8e088", "fff8cc")
ramp("star", "8a5a08", "c88c14", "e4b020", "f8d038", "ffe870", "fff8b8", "ffffff")


def pipe(r, x, high=PIPE, front=True, crack=False):
    """A stout pipe with a brass band under its broad rim. front=False: only the dark of its mouth."""
    top = BASE - high
    if not front:
        r.lay(((r.xx - x) / 12.5) ** 2 + ((r.yy - top) / 3.2) ** 2 <= 1, "pipe", 2, shadow=0)
        r.lay(((r.xx - x) / 10.5) ** 2 + ((r.yy - top) / 2.0) ** 2 <= 1, "maw", 1, line=False, shadow=0)
        return
    def band(half, y0, y1, mat):
        bow = 2.6 * np.sqrt(np.clip(1 - ((r.xx - x) / (half + 0.5)) ** 2, 0, 1))
        u = (r.xx - x) / half
        mask = (np.abs(r.xx - x) <= half) & (r.yy >= y0 + bow) & (r.yy <= y1 + bow)
        tone = np.select([u < -0.86, u < -0.62, u < -0.36, u < 0.1, u < 0.5, u < 0.8], [3, 5, 6, 4, 3, 2], 1)      # a round, shiny thing lit from the left
        r.lay(mask, mat, tone)
    if high > 9:
        band(9.5, top + 6, BASE + 1, "pipe")
        band(9.5, top + 8, top + 9, "brass")
        for dx in (-6, 0, 6):
            r.dot("brass", 6, (x + dx, top + 10 + (dx == 0)))
    band(12.5, top, top + 6, "pipe")
    # moss on the rim
    for dx, n in ((5, 3), (8, 2), (-9, 2)):
        for k in range(n):
            r.dot("leaf", 4 - k % 2, (x + dx + (k == 2), top + 3 + k), (x + dx + 1, top + 3 + k))


def star(r, x, y):
    x, y = round(x), round(y)
    r.dot("star", 0, *[(x + a, y + b) for a, b in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1))])
    r.dot("star", 4, (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
    r.dot("star", 6, (x, y))


def head(r, x, y, side, tilt=20, gape=0, flat=False, mat="bulb"):
    """x, y: the middle of its round head; side: 1 = faces right; tilt: degrees above level; gape: how far each jaw is open."""
    a = np.radians(tilt)
    dx, dy = side * np.cos(a), -np.sin(a)
    ox, oy = -side * np.sin(a), -np.cos(a)                    # the way its crown points
    along, above = (r.xx - x) * dx + (r.yy - y) * dy, (r.xx - x) * ox + (r.yy - y) * oy
    size = 11.4
    if flat:                                                  # pressed down by the blow
        r.tube([(x - 6, y + 3, 7.4), (x, y + 2, 8.4), (x + 6, y + 3, 7.4)], mat, inner=0)
        along, above = along / 1.25, above * 1.45 + 3
    else:
        r.tube([(x, y, size)], mat, inner=0)
    body = r.mat == r.id(mat)
    near = (np.hypot(along, above) <= size + 2) & body
    # cream spots, shaded with the head they lie on
    for ahead, up, big in ((-5.5, 5.0, 3.3), (2.5, 8.2, 2.5), (-7.5, -4.5, 2.7), (0.5, -8.6, 2.4), (-1.0, 0.8 if gape < 12 else 99, 1.7)):
        spot = near & (np.hypot(along - ahead, above - up) <= big)
        r.mat[spot] = r.id("bulb spot")
        r.tone[spot] = np.clip(r.tone[spot] + 1, 2, 5)
    # the mouth: a wedge from a hinge behind the middle, thick pale lips along both jaws, teeth between them
    hinge = -2.0
    reach = size + 0.6 - hinge
    open_ = np.radians(gape)
    if gape:
        phi = np.abs(np.arctan2(above, along - hinge))
        wedge = (phi < open_) & (along > hinge)
        cut = wedge & (r.mat != r.id("leaf"))                 # open air between the jaws, right through the head
        r.mat[cut], r.tone[cut] = 0, 0
        # the inside of its cheek: deep at the hinge, reaching out along the jaws in a hollow curve
        deep = (reach - 1) * (0.62 + 0.36 * np.clip(phi / open_, 0, 1) ** 1.6)
        far = np.hypot(along - hinge, above)
        r.lay(wedge & (far < deep), "maw", np.clip(1 + far / 4, 1, 3).astype(int), line=False, shadow=0)
        tongue = wedge & (np.abs(above + (along - hinge) * 0.3) < 1.3) & (far < deep + 1) & (far > 2)
        r.lay(tongue, "maw", 6, line=False, shadow=0)

    def at(t, up, s):
        c, k = np.cos(open_ * s), np.sin(open_ * s)
        l, u = t * c - up * k * 1, t * k + up * c
        return x + dx * (hinge + l) + ox * u, y + dy * (hinge + l) + oy * u
    k = 0.8 if flat else 1
    if gape:
        for s in (1, -1):
            r.tube([(*at(1.5, 0, s), 1.2), (*at(reach * 0.55, 0, s), 1.6), (*at(reach + 0.4, 0, s), 2.2)], "lip", lift=0.1, shadow=0, inner=1)
        teeth = []
        for t in (5.5, 8.6, 11.6):
            for s in (1, -1):
                px, py = at(t, -s * 2.2, s)
                for d in (0, 1, 2):
                    qx, qy = px - ox * s * d, py - oy * s * d
                    teeth.append((5 - (d == 2), (qx, qy)))
                    if d == 0:
                        teeth.append((5, (qx + 1, qy)))
        for _, (qx, qy) in teeth:                             # a dark line round each, so that they stand clear of whatever is behind
            for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cx, cy = int(round(qx)) + ex, int(round(qy)) + ey
                if r.mat[cy, cx + r.left] == 0:
                    r.dot("maw", 1, (cx, cy))
        for tone, at_ in teeth:
            r.dot("tooth", tone, at_)
        return
    for s in (1, -1):                                         # shut: lip on lip, the teeth of the upper jaw over the lower lip
        r.tube([(*at(1.5, s * 0.7, 0), 1.0), (*at(reach * 0.55, s * 1.4, 0), 1.7 * k), (*at(reach * k + 0.4, s * 1.7, 0), 2.1 * k)], "lip", lift=0.1, shadow=0, inner=1)
    for t in np.arange(1.5, reach * k + 1.8, 0.5):
        r.dot("lip", 0, at(t, 0, 0))
    for t in (4.0, 7.2, 10.4, 13.2):
        if t < reach * k + 1:
            for d in (0.6, 1.6):
                r.dot("tooth", 6, at(t, -d, 0))
            r.dot("lip", 1, at(t + 1, -1.2, 0))


def stem(r, x, hx, hy, side):
    y0 = BASE - PIPE + 6
    r.tube([(x, y0, 2.7), (x + (hx - x) * 0.25, y0 + (hy - y0) * 0.5, 2.4), (hx - side * 4, hy + 6, 2.5)], "leaf", lambda t, u, p, q: np.where(np.floor(t) % 6 == 0, -0.14, 0))
    lift = min(1.0, max(0.0, (y0 - hy - 14) / 16))
    if lift > 0.3:
        ly = y0 - 8
        for s in (-1, 1):
            r.leaf([(x, ly), (x + s * 8, ly - 7 * lift), (x + s * 17, ly - 3 * lift)], 4.4, "leaf", torn=0.8, seed=3 + s)


def plant(side=1, look="shut"):
    r = Relief(W, H)
    x = W // 2
    pipe(r, x, front=False)
    if look:
        ahead, high, tilt, gape = {"rise1": (0, PIPE + 4, 50, 0), "rise2": (0, PIPE + 12, 40, 0), "rise3": (1, UP - 8, 30, 0), "shut": (1, UP, 20, 0), "half": (1, UP, 20, 20), "open": (0, UP + 1, 24, 40),
                                   "reach": (10, UP + 1, 6, 26), "gape": (LUNGE[0], LUNGE[1] + 1, 0, 44), "snap": (LUNGE[0] + 3, LUNGE[1] - 1, -5, 0),
                                   "struck": (13, PIPE + 13, -6, 0), "pressed": (6, PIPE + 6, 0, 0)}.get(look, (15, PIPE + 1, -28, 14))
        hx, hy = x + side * ahead, BASE - high
        beaten = look.startswith("beaten") or look == "wilt"
        if beaten:                                            # hung over the rim
            r.tube([(x - side * 1, BASE - PIPE + 5, 2.6), (x + side * 1, BASE - PIPE - 7, 2.5), (x + side * 9, BASE - PIPE - 6, 2.5)], "leaf")
        else:
            stem(r, x, hx, hy, side)
            head(r, hx, hy, side, tilt, gape, flat=look in ("struck", "pressed"))
        # what is lower than the mouth is in the pipe
        inside = r.yy > BASE - PIPE + 2.4 * np.sqrt(np.clip(1 - ((r.xx - x) / 11) ** 2, 0, 1))
        if not beaten:
            within = inside & (np.abs(r.xx - x) <= 12) | (r.yy > BASE - PIPE + 6)
            r.mat[within], r.tone[within] = 0, 0
    pipe(r, x)
    if look and beaten:
        head(r, hx, hy, side, tilt, gape)
        r.tube([(hx - side * 2, hy - 11, 2.8)], "bulb", gain=1.2, lift=0.18, inner=1)           # a fine bump
    if look in ("struck", "pressed"):
        for k in range(4):
            a = np.pi * (0.12 + 0.25 * k)
            far = 15 if look == "struck" else 19
            star(r, hx + np.cos(a) * far, hy - 2 - np.sin(a) * far * 0.8)
    if look in ("beaten1", "beaten2"):
        for k in range(3):
            a = 2 * np.pi * k / 3 + (1.05 if look == "beaten2" else 0)
            star(r, hx - side * 2 + np.cos(a) * 11, hy - 17 + np.sin(a) * 3)
    ep.soil(r, x - 16, x + 16, BASE, 4, 7)
    return r.ground(BASE)


def young(k):
    r = Relief(W, H)
    x = W // 2
    if k == 0:
        ep.soil(r, x - 15, x + 15, BASE, 7, 7)
        for dx, dy in ((-6, 6), (0, 8), (6, 6)):
            r.tube([(x + dx, BASE - dy, 2.1)], "bulb" if dx else "bulb spot")
        return r.ground(BASE)
    high = (0, 9, 16)[k]
    pipe(r, x, high, front=False)
    pipe(r, x, high)
    ep.soil(r, x - 18, x + 18, BASE, (0, 6, 5)[k], 7)
    return r.ground(BASE)


def picture(r):
    return np.array(r.picture())[:BASE + 1]


def pictures():
    for i, r in enumerate((young(0), young(1), young(2), plant(1, "shut"), plant(1, "wilt"))):
        yield f"plant_piranha_{i:02d}", picture(r)
    yield "piranha_00", picture(plant(1, None))
    n = 1
    for side in (-1, 1):
        for look in LOOKS:
            yield f"piranha_{n:02d}", picture(plant(side, look))
            n += 1


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 3, dict(pictures())
    cw, ch = W * z, H * z + 4
    im = Image.new("RGBA", (7 * cw, 3 * ch + 330), (74, 92, 112, 255))

    def put(px, x, y, k=z, flip=False):
        p = Image.fromarray(np.ascontiguousarray(px))
        if flip:
            p = p.transpose(Image.FLIP_LEFT_RIGHT)
        im.alpha_composite(p.resize((p.width * k, p.height * k), Image.NEAREST), (x, y))
    rows = [[f"plant_piranha_{i:02d}" for i in range(5)] + ["piranha_00", "piranha_01"], [f"piranha_{i:02d}" for i in range(2, 9)], [f"piranha_{i:02d}" for i in range(9, 14)] + ["piranha_19", "piranha_22"]]
    for j, row in enumerate(rows):
        for i, name in enumerate(row):
            put(pics[name], i * cw, j * ch)
    ground = im.height - 10
    lily = np.array(ep.lily("idle_00"))
    foot = np.where(lily[..., 3].any(1))[0][-1] + 1
    for x, name in ((60, "piranha_04"), (560, "piranha_08"), (1060, "piranha_12")):          # at the size of the game, beside her
        put(lily, x, ground - foot * 2, 2)
        put(pics[name], x + 190, ground - (BASE + 1) * 2, 2)
    im.convert("RGB").save(os.path.join(out, "piranha_game.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
