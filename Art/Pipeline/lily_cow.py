"""The cow plant's pictures for the game: every pose of lily_event_plants.cow_plant taken apart so that it can move.
Each pose is one cell of two strips: cowplant_00.png the whole plant (shown behind her), cowplant_01.png only what is in front of
her when she goes in: jaw, tongue, teeth, skull. Also the mound (plant_cow_plant_00.png) and assets/data/cowplant.json.
Usage: python -I lily_cow.py <out_dir> [--sheet]   (--sheet: cow_game.png with every pose beside her)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_event_plants as ep
from lily_relief import Relief

LEFT, WIDE, HIGH = 62, 194, ep.CB + 1          # columns left of x = 0, the cell; the last row is the ground
FOOT = 76                                      # the middle of its roots
LINE = lambda t, u, x, y: np.where(np.abs(u + 0.15) < 0.16, -0.16, 0.0)


def blank():
    return Relief(WIDE, ep.CH, LEFT)


def moved(r, dx, dy):
    """The same picture, but what is drawn next lands dx, dy further."""
    r.xx = r.xx - dx
    r.yy = r.yy - dy
    r.left += dx
    r.down = getattr(r, "down", 0) + dy


class Head(Relief):
    """A relief whose drawing can be moved both ways (poly, stroke and dot take whole rows)."""
    down = 0

    def poly(self, pts):
        return super().poly([(x, y + self.down) for x, y in pts])

    def stroke(self, pts, mat, tone):
        super().stroke([(x, y + self.down) for x, y in pts], mat, tone)

    def dot(self, mat, tone, *pts):
        super().dot(mat, tone, *[(x, y + self.down) for x, y in pts])


def base(neck, dx, dy, sag=0):
    r = Head(WIDE, ep.CH, LEFT)
    ep.soil(r, 46, 110, ep.CB, 5, 2)
    x, y, w = neck
    ep.cow_stem(r, (x + dx, y + dy, w), sag)
    return r


def closed(dx=0, dy=0, lick=0):
    r = base((80, 26, 4.4), dx, dy)
    ep.bell(r, 91, 38)
    behind = r.mat.copy(), r.tone.copy()
    moved(r, dx, dy)
    ep.horns(r, None, (74, 32))
    ep.udder(r, 54, 74, 0.95)
    jaw = r.tube([(66, 54, 11), (50, 63, 9), (34, 69, 7.5), (22, 70, 6.5)], "hide", ep.HIDE)
    ep.spots(r, jaw, ((24, 73, 10, 5), (56, 66, 8, 5)))
    skull = r.tube([(70, 42, 15), (56, 45, 14), (40, 53, 11), (27, 58, 9)], "hide", ep.HIDE)
    ep.spots(r, skull, ((72, 50, 9, 9), (46, 48, 7, 6)))
    r.stroke([(17, 65), (26, 67), (38, 65), (52, 60), (62, 56)], "pink", 2)
    ep.fangs(r, ((20, 67, 7, 1.7), (28, 68, 8, 1.8), (37, 67, 8, 1.8), (46, 64, 7, 1.7), (55, 60, 6, 1.5)))
    ep.muzzle(r, skull, 26, 56, 0.95, -0.4)
    if lick == 1:
        r.tube([(24, 68, 2.4), (16, 68, 2.9), (12, 62, 2.6), (14, 56, 1.8), (17, 53, 1)], "pink")
    elif lick == 2:
        r.tube([(30, 69, 2.4), (23, 72, 3), (17, 76, 2.6), (15, 80, 1.4)], "pink")
    ep.horns(r, (54, 32), None, False)
    ep.mop(r, 64, 31)
    return r, behind


def opened(dx=0, dy=0, wide=0.0, tongue=None, cake=None, drool=False):
    r = base((78, 26, 4.4), dx, dy)
    ep.bell(r, 91, 38)
    moved(r, dx, dy)
    ep.horns(r, None, (72, 28 - wide))
    ep.udder(r, 56, 78 + wide * 2)
    r.lay(r.poly([(70, 42), (50, 38 - wide), (28, 44 - wide * 3), (22, 54), (26, 66 + wide * 2), (46, 70 + wide), (68, 60)]), "maw", np.where(r.xx > 56, 1, np.where(r.yy > 58, 3, 2)))
    behind = r.mat.copy(), r.tone.copy()
    jaw = r.tube([(68, 58, 10), (52, 68 + wide, 8.5), (34, 71 + wide * 2.5, 7), (22, 69 + wide * 3.5, 6)], "hide", ep.HIDE)
    ep.spots(r, jaw, ((54, 74 + wide, 9, 4), (22, 73 + wide * 3.5, 7, 5)))
    r.tube([(58, 60, 2.2), (44, 64 + wide, 1.9), (30, 65 + wide * 2.5, 1.9), (19, 63 + wide * 3.5, 1.8)], "pink", shadow=0)
    if tongue:
        r.tube(tongue, "pink", LINE)
    ep.fangs(r, ((22, 66 + wide * 3.5, 8, 1.8), (30, 68 + wide * 2.5, 7, 1.7), (38, 68 + wide * 2.3, 8, 1.7), (47, 66 + wide, 6, 1.5)))
    up = -4 * wide
    skull = r.tube([(70, 38, 15), (54, 34 + up * 0.5, 13.5), (38, 35 + up, 10.5), (25, 36 + up, 8.5)], "hide", ep.HIDE)
    ep.spots(r, skull, ((74, 44, 8, 9), (47, 33 + up, 7, 7)))
    r.tube([(56, 47 + up * 0.5, 2), (42, 46 + up, 1.8), (28, 45 + up, 1.8), (19, 43 + up, 1.6)], "pink", shadow=0)
    ep.fangs(r, ((23, 45 + up, 6, 1.5), (32, 46 + up, 7, 1.7), (42, 47 + up, 6, 1.6), (51, 48 + up * 0.7, 5, 1.4)), False)
    ep.muzzle(r, skull, 24, 35 + up, 0.95, -0.1)
    ep.horns(r, (52, 24 + up * 0.5), None, False)
    ep.mop(r, 63, 25 + up * 0.3, 1.0, 4 * wide)
    if cake:
        ep.cake(r, *cake)
    if drool:
        for x, y, k in ((8, 40, 1.2), (14, 60, 1.6), (4, 58, 1), (12, 34, 0.9), (2, 46, 0.8)):
            r.tube([(x, y, k)], "pink", lift=0.2)
    return r, behind


def full(dx=0, dy=0, bulge=(46, 70, 25), swell=0.0, tail=1):
    """She is in there: bulge = where in its cheeks, tail = how the end of hers sticks out (0: slurped in)."""
    r = base((84, 42, 4.4), dx, dy, 10)
    ep.bell(r, 95, 50)
    behind = r.mat.copy(), r.tone.copy()
    moved(r, dx, dy)
    ep.horns(r, None, (76, 40))
    ep.udder(r, 60, 98, 1.15)
    h = r.tube([[(66, 62, 27 + swell), bulge, (30, 74, 17 + swell)], [(24, 78, 13 + swell * 0.6)]], "hide", ep.HIDE)
    ep.spots(r, h, ((76, 62, 13, 12), (52, 92, 14, 6), (bulge[0], bulge[1] - 12, 9, 8)))
    r.stroke([(11, 81), (16, 85), (26, 88), (40, 87), (54, 82), (66, 75), (72, 68)], "hide", 0)
    r.stroke([(17, 86), (26, 89), (40, 88), (54, 83), (66, 76)], "pink", 3)
    ep.fangs(r, ((17, 86, 6, 1.6), (26, 88, 7, 1.7), (36, 88, 6, 1.6), (46, 86, 6, 1.5), (56, 81, 5, 1.3)))
    ep.muzzle(r, h, 22, 70, 1.15, -0.35)
    if tail:
        r.tube([(14, 84, 3.2), (8, 90, 3), (3, 88, 2.2), (2, 81, 0.8)] if tail == 1 else [(14, 84, 3.2), (7, 86, 3), (0, 91, 2.2), (-6, 92, 0.8)], "lily")
    ep.horns(r, (52, 41), None, False)
    ep.mop(r, 65, 38, 1.0)
    return r, behind


def bud(small=False):
    r = ep.cow_plant("bud")
    out = Relief(WIDE, ep.CH, LEFT)
    out.names = r.names
    off = LEFT - r.left
    out.mat[:, off:off + r.w], out.tone[:, off:off + r.w] = r.mat, r.tone
    return out, None


def tongue(tip, lift=0.0):
    """Out of its mouth to x = tip, lying nearly level."""
    pts = [(62, 55, 6), (48, 58, 5.2), (35, 58, 3.6)]
    for k, w, dy in ((0.25, 2.6, 0), (0.45, 2.0, -2), (0.7, 2.0, -1), (0.9, 1.9, 1), (1.0, 1.3, 0)):
        x = 35 + (tip - 35) * k
        pts.append((x, 56 + dy + lift * k, w))
    return pts


# name -> (relief, what is behind her). Heads are moved by whole pixels.
POSES = [
    ("bud", lambda: bud()),
    ("shut", lambda: closed(0, 0, 0)), ("shut low", lambda: closed(0, 1, 0)), ("lick", lambda: closed(0, 0, 1)), ("lick out", lambda: closed(0, 1, 2)),
    ("peek", lambda: opened(0, 0, 0, tongue(20), (32, 54))), ("offer", lambda: opened(0, 0, 0, tongue(0), (16, 54))),
    ("bait", lambda: opened(0, 0, 0, tongue(-17), (1, 54))), ("bait low", lambda: opened(0, 1, 0, tongue(-17), (1, 54))), ("bait up", lambda: opened(0, 0, 0, tongue(-17, -2), (1, 52))),
    ("gape", lambda: opened(4, 3, 1.0, tongue(12, -5))), ("lunge", lambda: opened(-16, 6, 1.6, tongue(-24, 6))),
    ("gulp", lambda: full(-8, 4, tail=2)), ("chew", lambda: full(0, 0)), ("chew up", lambda: full(1, -1, (52, 64, 25), tail=2)), ("chew down", lambda: full(-1, 1, (42, 74, 25), tail=1)),
    ("puff", lambda: full(3, -2, (46, 68, 28), 2.5, 0)),
    ("spit", lambda: opened(-10, 2, 1.4, [(62, 56, 6), (46, 60, 5), (32, 56, 4.4), (20, 48, 3.8), (10, 49, 3), (5, 54, 1.9)], drool=True)),
    ("burp", lambda: opened(0, 1, 0.3)),
]
N = {name: i for i, (name, _) in enumerate(POSES)}
#            frames, milliseconds each; loops unless it says what comes next
MOVES = {
    "bud": (["bud"], [1000]),
    "shut": (["shut", "shut low"], [700, 600]),
    "offer": (["peek", "offer", "bait up"], [140, 140, 160], "bait"),
    "bait": (["bait", "bait low", "bait", "bait up"], [420, 420, 340, 260]),
    "snatch": (["offer", "peek", "gape"], [70, 80, 380], "gape"),
    "gape": (["gape"], [1000]),
    "lunge": (["lunge"], [1000]),
    "gulp": (["gulp", "chew"], [260, 200], "chew"),
    "chew": (["chew", "chew up", "chew", "chew down"], [210, 230, 190, 230]),
    "puff": (["puff", "chew up", "puff"], [150, 110, 340], "puffed"),
    "puffed": (["puff"], [1000]),
    "spit": (["spit", "burp"], [420, 160], "content"),
    "burp": (["shut low", "burp", "burp"], [180, 380, 120], "content"),
    "content": (["shut", "lick", "lick out", "lick", "shut low", "shut", "shut low"], [260, 220, 240, 220, 600, 600, 700]),
}


def cells():
    whole, front = [], []
    for name, draw in POSES:
        r, behind = draw()
        r.ground(ep.CB)
        rear = None if behind is None else ((r.mat == behind[0]) & (r.tone == behind[1]))[:HIGH]
        r.tidy()
        px = np.array(r.picture())[:HIGH]
        over = px.copy()
        if behind is None:
            over[:] = 0
        else:
            over[rear] = 0
        assert px[:, :1, 3].sum() == 0 and px[:, -1:, 3].sum() == 0 and px[:1, :, 3].sum() == 0, name + " touches the edge of its cell"
        whole.append(px), front.append(over)
    return whole, front


def write(out):
    whole, front = cells()
    for n, strip in enumerate((whole, front)):
        Image.fromarray(np.ascontiguousarray(np.concatenate(strip, 1)), "RGBA").save(os.path.join(out, f"cowplant_{n:02d}.png"))
    r = Relief(66, 16)
    ep.soil(r, 2, 63, 14, 6, 2)
    ep.thorn(r, 32, 9, -3, -5)
    r.leaf([(33, 9), (38, 4), (44, 4)], 2.6, "leaf", seed=2, heart="plum")
    Image.fromarray(np.ascontiguousarray(r.ground(14).picture()[:15]), "RGBA").save(os.path.join(out, "plant_cow_plant_00.png"))
    boxes = []
    for px in whole:
        rows, cols = np.where(px[..., 3].any(1))[0], np.where(px[..., 3].any(0))[0]
        boxes.append([int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1])
    at = lambda x, y: [x + LEFT, y]
    data = {
        "_about": "Written by Art/Pipeline/lily_cow.py with the pictures; read by src/Body/CowPlant.cs. Art px in a cell, for a plant that faces left.",
        "cell": [WIDE, HIGH], "foot": FOOT + LEFT, "boxes": boxes,
        "cake": at(-17, 50), "mouth": at(26, 58), "belly": at(46, 56), "lips": at(4, 54),
        "moves": {k: {"cells": [N[f] for f in v[0]], "ms": v[1], "then": v[2] if len(v) > 2 else ""} for k, v in MOVES.items()},
    }
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "data", "cowplant.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=None).replace('"boxes"', '\n"boxes"').replace('"moves"', '\n"moves"').replace('}, "', '},\n  "') + "\n")


def sheet(out):
    whole, front = cells()
    z, cols = 2, 5
    im = Image.new("RGB", (cols * (WIDE * z + 6), ((len(whole) + cols - 1) // cols) * (HIGH * z + 24) * 2), (74, 92, 112))
    d = ImageDraw.Draw(im)
    for part, strip in enumerate((whole, front)):
        for i, px in enumerate(strip):
            x, y = i % cols * (WIDE * z + 6), (i // cols + part * ((len(whole) + cols - 1) // cols)) * (HIGH * z + 24)
            p = Image.fromarray(np.ascontiguousarray(px)).resize((WIDE * z, HIGH * z), Image.NEAREST)
            im.paste(p, (x, y + 20), p)
            d.text((x + 4, y + 2), POSES[i][0] + (" (in front of her)" if part else ""), (255, 255, 255), font_size=14)
    im.save(os.path.join(out, "cow_game.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
