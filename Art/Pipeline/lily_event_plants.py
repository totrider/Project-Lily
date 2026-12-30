"""Event plants for the taskbar garden (review sheet): the tiberium pod and its field, the cow plant, the mandrake. Each beside
her at her own scale; the soil's outline is the bottom row, as with the ordinary plants (lily_plants.py).
Usage: python -I lily_event_plants.py <out_dir>   -> event_plants_sheet.png
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_pixels as lp
from lily_pixels import MAT, grow, rgb
from lily_round import form, smooth

GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
MAT.update({
    "ep_soil": ("b0805a", "86593a", "603c26", "2a180c"),
    "ep_tib": ("e8ffd0", "5ce848", "1e9c34", "07421c"),
    "ep_pod": ("d8c8b8", "a08c90", "6c5a6c", "2c2034"),
    "ep_vein": ("a8ff80", "48c840", "1e8030", "07421c"),
    "ep_ash": ("c8ccb8", "9a9e8c", "6c7064", "34382e"),
    "ep_hide": ("fffaf0", "f0e4d0", "c8b49c", "4a3428"),
    "ep_patch": ("8a5c44", "684030", "4a2c22", "2a1610"),
    "ep_lip": ("ffc0c8", "f08c9c", "c05c74", "5a2034"),
    "ep_maw": ("a03454", "74203c", "4c1028", "2a0818"),
    "ep_tooth": ("ffffff", "f8f0dc", "d0c0a0", "5a4838"),
    "ep_leaf": ("a4e47c", "5cb448", "387c30", "183f18"),
    "ep_stem": ("b4e480", "78b84c", "4a8436", "1c3c12"),
    "ep_horn": ("fff0b0", "e8c060", "b08430", "4a3008"),
    "ep_root": ("f0cc98", "cc9c64", "98683c", "40240f"),
    "ep_bloom": ("e0b8ff", "b070e8", "7c40b0", "341450"),
    "ep_cake": ("ffe8b0", "e8b868", "b88440", "54300c"),
    "ep_icing": ("ffffff", "ffe0ec", "f0a8c4", "7a3050"),
    "ep_cherry": ("ff9088", "e02c38", "a01828", "480812"),
})


class Sheet:
    """A transparent picture of any size that lily_round.form can paint on."""
    def __init__(self, w, h):
        self.px = np.zeros((h, w, 4), np.uint8)

    def mask(self, kind, pts, width=1):
        h, w = self.px.shape[:2]
        im = Image.new("1", (w, h))
        d = ImageDraw.Draw(im)
        if kind == "line":
            d.line(pts, 1, width)
        elif kind == "poly":
            d.polygon(pts, 1, 1)
        else:
            d.ellipse(pts, 1, 1)
        return np.array(im)

    def fill(self, m, mat, tone=1):
        self.px[m] = (*rgb(MAT[mat][tone]), 255)

    def ring(self, m, mat):
        self.fill(grow(m) & ~m, mat, 3)

    def dot(self, mat, tone, *pts):
        for x, y in pts:
            if 0 <= y < self.px.shape[0] and 0 <= x < self.px.shape[1]:
                self.px[y, x] = (*rgb(MAT[mat][tone]), 255)


def soil(cv, x0, x1, base, high=5):
    m = cv.mask("ellipse", [x0, base - high, x1, base + high - 1])
    m[base:] = False
    cv.ring(m, "ep_soil")
    cv.px[base + 1:] = 0
    cv.fill(m, "ep_soil")
    top = m & ~np.roll(m, 1, 0)
    cv.fill(top, "ep_soil", 0)
    low = m.copy()
    low[:base - 1] = False
    cv.fill(low, "ep_soil", 2)


# ---- tiberium -------------------------------------------------------------------------------------------------------------------

def prism(cv, x, base, h, w, lean=0, mat="ep_tib"):
    """A flat-topped crystal: a lit facet, a middle one, a shaded one, the cut top lightest."""
    top = base - h
    a, b = (x - w / 2, base), (x + w / 2, base)
    c, d = (x + w / 2 + lean, top + 1), (x - w / 2 + lean, top + 1)
    body = cv.mask("poly", [a, b, c, d])
    cap = cv.mask("poly", [d, (x + lean, top - 1), c, (x + lean, top + 3)])
    body[base + 1:] = cap[base + 1:] = False
    cv.ring(body | cap, mat)
    cv.fill(body, mat, 1)
    third = w / 3
    cv.fill(cv.mask("poly", [a, (a[0] + third - 1, base), (d[0] + third - 1, top), d]) & body, mat, 0)
    cv.fill(cv.mask("poly", [(b[0] - third + 1, base), b, c, (c[0] - third + 1, top)]) & body, mat, 2)
    cv.fill(cap, mat, 0)
    if mat == "ep_tib" and h > 8:
        cv.dot("ep_tooth", 0, (int(x + lean) - 1, top), (int(d[0]) + 1, top + 4))


def pod(cv, x, base, k=1.0):
    """The ringed pod it all comes out of, half sunk in the soil."""
    w, h = 12 * k, 16 * k
    m = cv.mask("ellipse", [x - w, base - h, x + w, base + h * 0.7])
    m[base + 1:] = False
    cv.ring(m, "ep_pod")
    cv.fill(m, "ep_pod")
    for i in range(4):
        y = base - h * (0.8 - i * 0.22)
        band = cv.mask("line", [(int(x - w), int(y)), (int(x - w * 0.5), int(y + 2)), (int(x + w * 0.5), int(y + 2)), (int(x + w), int(y))]) & m
        cv.fill(np.roll(band, 1, 0) & m, "ep_pod", 2)
        cv.fill(band, "ep_pod", 0)
    mouth = cv.mask("ellipse", [x - w * 0.62, base - h - 1, x + w * 0.62, base - h + 4 * k])
    cv.ring(mouth, "ep_pod")
    cv.fill(mouth, "ep_vein", 2)


def tib_pod(cv, x, base, stage):
    if stage == 0:
        pod(cv, x, base, 0.55)
        prism(cv, x, base - 8, 7, 4)
        return
    pod(cv, x, base)
    for dx, h, w, lean in ((-6, 15, 6, -7), (6, 17, 6, 7), (-2, 23, 6, -2), (3, 28, 7, 1)):
        prism(cv, x + dx, base - 13, h - 2, w, lean)
    m = cv.mask("line", [(x - 7, base - 14), (x - 4, base - 12), (x + 4, base - 12), (x + 7, base - 14)], 2)
    cv.fill(m, "ep_pod", 0)


CLUSTERS = {1: ((0, 7, 4, 0), (4, 4, 3, 2)),
            2: ((-5, 8, 4, -3), (5, 10, 5, 3), (0, 15, 6, 0)),
            3: ((-9, 11, 5, -5), (9, 14, 6, 5), (-4, 20, 6, -2), (3, 26, 7, 1))}


def cluster(cv, x, base, size, mat="ep_tib"):
    for dx, h, w, lean in CLUSTERS[size]:
        prism(cv, x + dx, base, h, w, lean, mat)


def roots(cv, x0, x1, base, seed=3):
    """The net it spreads by: glowing veins along the ground, thinner toward the ends."""
    rng = np.random.default_rng(seed)
    for off in (0, 2):
        pts, x = [], x0
        while x < x1:
            pts.append((x, base - off - int(rng.integers(0, 2))))
            x += int(rng.integers(4, 8))
        m = cv.mask("line", pts + [(x1, base)], 1)
        cv.fill(np.roll(m, 1, 0) & (cv.px[..., 3] == 0), "ep_vein", 3)
        cv.fill(m, "ep_vein", 1 if off == 0 else 2)
        cv.dot("ep_vein", 0, *pts[::2])


def shards(cv, x, base, mat="ep_tib"):
    for dx, dy, r in ((-9, 8, 2), (-4, 14, 1), (2, 11, 2), (8, 15, 1), (11, 6, 2)):
        m = cv.mask("poly", [(x + dx - r, base - dy), (x + dx, base - dy - r - 1), (x + dx + r, base - dy), (x + dx, base - dy + r)])
        cv.ring(m, mat)
        cv.fill(m, mat, 1)
        cv.dot(mat, 0, (x + dx, base - dy - 1))


# ---- the cow plant -------------------------------------------------------------------------------------------------------------

CW, CH = 104, 106


def cow_leaf(cv, pts, w):
    x0, y0 = pts[0]
    x1, y1 = pts[1]
    x2, y2 = pts[2]
    m = form(cv, [(x0, y0, w * 0.35), (x1, y1, w), (x2, y2, 0.5)], "ep_leaf")
    rib = cv.mask("line", [(int(x), int(y)) for x, y, _ in smooth([(x0, y0, 1), (x1, y1, 1), (x2, y2, 1)])]) & m
    cv.fill(rib, "ep_leaf", 2)


def patches(cv, m, spots):
    """A cow's spots: shaded with what is under them."""
    for x, y, rx, ry in spots:
        for ox, oy, k in ((0, 0, 1.0), (rx * 0.6, ry * 0.5, 0.65)):
            s = cv.mask("ellipse", [x - rx * k + ox, y - ry * k + oy, x + rx * k + ox, y + ry * k + oy]) & m
            for tone in range(3):
                here = s & (cv.px[..., :3] == rgb(MAT["ep_hide"][tone])).all(-1)
                cv.fill(here, "ep_patch", tone)


def cow_foot(cv, base, top=(66, 52)):
    form(cv, [(60, base, 5), (67, base - 12, 4.2), (69, base - 24, 4.4), (*top, 6)], "ep_stem")
    for y in (base - 8, base - 17, base - 26):
        cv.dot("ep_stem", 2, (64, y + 1), (65, y + 2), (66, y + 2), (67, y + 1))
    cow_leaf(cv, ((60, base - 1), (40, base - 15), (24, base - 5)), 5)
    cow_leaf(cv, ((62, base - 1), (82, base - 17), (98, base - 6)), 5)


def horn(cv, x, y, side):
    form(cv, [(x, y, 2.8), (x + side * 4, y - 5, 2), (x + side * 2, y - 11, 0.6)], "ep_horn")


def eye(cv, x, y, how):
    if how == "open":
        m = cv.mask("ellipse", [x - 3, y - 3, x + 3, y + 3])
        cv.ring(m, "ep_hide")
        cv.fill(m, "ep_tooth", 0)
        cv.fill(cv.mask("ellipse", [x - 3, y - 1, x, y + 2]), "ep_patch", 3)
        cv.dot("ep_tooth", 0, (x - 2, y - 1))
        lid = m.copy()
        lid[y - 1:] = False
        cv.fill(lid, "ep_lip", 1)
        cv.fill(cv.mask("line", [(x - 3, y - 1), (x + 3, y - 1)]), "ep_hide", 3)
    elif how == "happy":
        cv.fill(cv.mask("line", [(x - 4, y + 1), (x - 2, y - 2), (x + 1, y - 2), (x + 3, y + 1)], 2), "ep_patch", 3)
    else:                                                          # squeezed shut
        cv.fill(cv.mask("line", [(x - 3, y - 3), (x + 2, y), (x - 3, y + 3)], 2), "ep_patch", 3)


def teeth(cv, pts, down):
    for x, y, h in pts:
        m = cv.mask("poly", [(x - 2, y), (x + 2, y), (x, y + (h if down else -h))])
        cv.ring(m, "ep_tooth")
        cv.fill(m, "ep_tooth", 1)
        cv.dot("ep_tooth", 0, (x - 1, y + (1 if down else -1)))


def cake(cv, x, y):
    """The bait: a wedge with pink icing and a cherry, standing on the tip of its tongue."""
    side = cv.mask("poly", [(x - 7, y - 7), (x + 7, y - 7), (x + 7, y), (x - 7, y)])
    top = cv.mask("poly", [(x - 7, y - 8), (x + 2, y - 12), (x + 7, y - 8)])
    cv.ring(side | top, "ep_cake")
    cv.fill(side, "ep_cake")
    cv.fill(cv.mask("line", [(x - 7, y), (x + 7, y)]), "ep_cake", 2)
    cv.fill(cv.mask("line", [(x - 7, y - 4), (x + 7, y - 4)]), "ep_icing", 0)
    cv.fill(top, "ep_icing", 1)
    cv.fill(cv.mask("line", [(x - 7, y - 7), (x + 7, y - 7)]), "ep_icing", 2)
    cv.dot("ep_icing", 2, (x - 5, y - 6), (x - 1, y - 6), (x, y - 5), (x + 4, y - 6))
    ch = cv.mask("ellipse", [x - 1, y - 15, x + 2, y - 12])
    cv.ring(ch, "ep_cherry")
    cv.fill(ch, "ep_cherry")
    cv.dot("ep_cherry", 0, (x - 1, y - 14))


def cow(cv, base, how):
    """how: bud, bait (jaws open, cake on its tongue), full (she is in there), spit, sleepy."""
    if how == "bud":
        form(cv, [(52, base, 3), (54, base - 12, 2.5), (52, base - 22, 3)], "ep_stem")
        cow_leaf(cv, ((52, base - 1), (40, base - 9), (31, base - 3)), 3.5)
        cow_leaf(cv, ((52, base - 1), (65, base - 10), (74, base - 3)), 3.5)
        m = form(cv, [(53, base - 26, 8), (50, base - 33, 7), (45, base - 36, 4)], "ep_hide")
        patches(cv, m, ((57, base - 30, 4, 4), (47, base - 38, 3, 2)))
        horn(cv, 50, base - 40, -1), horn(cv, 57, base - 38, 1)
        cv.fill(cv.mask("line", [(42, base - 33), (47, base - 29), (52, base - 28)]), "ep_lip", 2)
        eye(cv, 51, base - 34, "happy")
        soil(cv, 38, 68, base)
        return
    cow_foot(cv, base)
    # a ruff of petals behind its head
    for a, b in (((74, 34), (92, 22)), ((76, 44), (98, 42)), ((74, 52), (92, 62)), ((68, 26), (78, 8))):
        cow_leaf(cv, (a, ((a[0] + b[0]) / 2 + 1, (a[1] + b[1]) / 2 - 3), b), 5)
    if how in ("bait", "spit"):
        up = 0 if how == "bait" else -1
        cv.fill(cv.mask("poly", [(66, 40), (44, 26 + up), (18, 30 + up), (16, 40), (18, 58 - up), (44, 60 - up), (66, 50)]), "ep_maw", 1)
        cv.fill(cv.mask("poly", [(68, 40), (52, 34), (48, 44), (52, 54), (68, 50)]), "ep_maw", 2)
        low = form(cv, [(70, 50, 13), (52, 62 - up, 9), (32, 65 - up, 7), (18, 61 - up, 5.5)], "ep_hide")
        patches(cv, low, ((56, 66 - up, 7, 4), (30, 69 - up, 5, 3)))
        form(cv, [(46, 56 - up, 1.8), (32, 59 - up, 1.8), (17, 56 - up, 2)], "ep_lip")
        teeth(cv, [(x, y - up, 6) for x, y in ((21, 55), (29, 57), (37, 56))], False)
        if how == "bait":
            form(cv, [(56, 48, 5), (42, 49, 4.2), (26, 46, 4), (9, 45, 4)], "ep_lip")
            cv.fill(cv.mask("line", [(50, 48), (36, 48), (20, 46)]), "ep_lip", 2)
            cake(cv, 11, 40)
        else:
            form(cv, [(56, 50, 5), (42, 52, 4), (28, 48, 3.5), (18, 40, 3), (8, 41, 2.6)], "ep_lip")
        head = form(cv, [(70, 40, 17), (56, 24 + up, 15), (36, 19 + up, 10.5), (18, 21 + up, 7)], "ep_hide")
        patches(cv, head, ((72, 30, 9, 8), (45, 12 + up, 7, 5), (24, 17 + up, 4, 3)))
        form(cv, [(50, 34 + up, 1.8), (32, 30 + up, 1.8), (16, 29 + up, 2)], "ep_lip")
        teeth(cv, [(x, y + up, 6) for x, y in ((18, 31), (26, 31), (34, 32), (42, 34))], True)
        cv.dot("ep_patch", 3, (14, 18 + up), (15, 18 + up), (14, 19 + up), (20, 16 + up), (21, 16 + up))
        horn(cv, 53, 13 + up, -1), horn(cv, 66, 14 + up, 1)
        eye(cv, 41, 20 + up, "open" if how == "bait" else "shut")
        if how == "spit":
            for x, y in ((6, 30), (2, 48), (10, 54), (1, 36)):
                cv.dot("ep_lip", 0, (x, y), (x + 1, y)), cv.dot("ep_lip", 1, (x, y + 1), (x + 1, y + 1))
    else:
        full = how == "full"
        r = 26 if full else 17
        cx, cy = (50, 42) if full else (58, 42)
        head = form(cv, [(68, 42, 16), (cx, cy, r), (cx - r * 0.75, cy + r * 0.25, r * 0.55)], "ep_hide")
        patches(cv, head, ((68, 28, 9, 7), (cx - 4, cy + r * 0.72, 9, 5), (cx - r * 0.75, cy - r * 0.45, 5, 4)))
        lip = [(cx - r * 1.24, cy + r * 0.18), (cx - r * 0.7, cy + r * 0.36), (cx, cy + r * 0.24), (cx + r * 0.32, cy + r * 0.02)]
        form(cv, [(x, y, 1.7) for x, y in lip], "ep_lip")
        eye(cv, int(cx - r * 0.42), int(cy - r * 0.32), "happy")
        cv.dot("ep_patch", 3, (int(cx - r * 1.1), int(cy - r * 0.1)), (int(cx - r * 0.95), int(cy - r * 0.16)))
        horn(cv, int(cx - 2), int(cy - r + 3), -1), horn(cv, int(cx + 13), int(cy - r + 7), 1)
        if full:                                                    # the end of her tail, and where her horns push from inside
            form(cv, [(20, 48, 3), (12, 53, 2.6), (6, 49, 2), (5, 42, 0.8)], "ep_red")
            cv.fill(cv.mask("line", [(48, 24), (51, 21), (54, 24)]), "ep_hide", 2)
            cv.fill(cv.mask("line", [(57, 25), (60, 22), (63, 26)]), "ep_hide", 2)
        else:
            form(cv, [(37, 47, 2.4), (34, 50, 2.6), (33, 53, 1.8)], "ep_lip")          # its tongue out: that was good
    soil(cv, 42, 82, base)


MAT["ep_red"] = ("ee6a4d", "d9432e", "b2332a", "6a1c1c")


# ---- the mandrake --------------------------------------------------------------------------------------------------------------

MW, MH = 46, 60


def tuft(cv, x, y, k=1.0, flop=0):
    for dx, dy, w in ((-13, -9, 3.2), (13, -10, 3.2), (-7, -17, 3.4), (8, -17, 3.4), (0, -20, 3.4)):
        ex, ey = x + dx * k, y + dy * k + flop * abs(dx) / 5
        form(cv, [(x, y, 1.2), (x + dx * k * 0.6, y + dy * k * 0.75, w * k), (ex, ey, 0.5)], "ep_leaf")
    for dx, dy in ((-4, -9), (4, -8), (0, -13)):
        m = cv.mask("ellipse", [x + dx * k - 2, y + dy * k - 2, x + dx * k + 1, y + dy * k + 1])
        cv.ring(m, "ep_bloom")
        cv.fill(m, "ep_bloom")
        cv.dot("ep_horn", 0, (int(x + dx * k), int(y + dy * k)))


def mandrake(cv, how):
    """how: planted (only the leaves, and two eyes over the edge), scream (out of the ground), asleep (the find)."""
    base = MH - 2
    if how == "planted":
        m = form(cv, [(22, base, 8), (22, base - 7, 7)], "ep_root")
        tuft(cv, 22, base - 14)
        cv.fill(cv.mask("line", [(17, base - 10), (20, base - 9)]) | cv.mask("line", [(24, base - 9), (27, base - 10)]), "ep_root", 3)
        cv.dot("ep_tooth", 0, (17, base - 8), (18, base - 8), (17, base - 7), (18, base - 7), (24, base - 8), (25, base - 8), (24, base - 7), (25, base - 7))
        cv.dot("ep_root", 3, (19, base - 8), (19, base - 7), (26, base - 8), (26, base - 7))
        soil(cv, 9, 35, base, 5)
        return
    y = 30
    out = how == "scream"
    arms = ([(15, y + 6, 2.6), (8, y + 1, 2), (4, y - 6, 1)], [(29, y + 6, 2.6), (36, y + 1, 2), (41, y - 6, 1)]) if out else \
           ([(16, y + 7, 2.6), (13, y + 13, 2), (19, y + 15, 1.2)], [(28, y + 7, 2.6), (31, y + 13, 2), (25, y + 15, 1.2)])
    legs = ([(18, y + 16, 3.2), (13, y + 22, 2), (8, y + 24, 0.8)], [(26, y + 16, 3.2), (31, y + 21, 2), (37, y + 25, 0.8)]) if out else \
           ([(19, y + 16, 3.2), (17, y + 22, 2), (19, y + 26, 0.8)], [(25, y + 16, 3.2), (27, y + 22, 2), (25, y + 26, 0.8)])
    form(cv, [*map(list, legs), *map(list, arms), [(22, y, 7.5), (22, y + 7, 7), (22, y + 14, 7.5)]], "ep_root")
    tuft(cv, 22, y - 6, 1.0, 0 if out else 2)
    for x, yy in ((17, y + 12), (18, y + 12), (25, y + 15), (26, y + 15), (20, y + 18), (21, y + 18)):
        cv.dot("ep_root", 2, (x, yy))
    if out:
        for x in (17, 25):                                          # eyes screwed up, the whole face is mouth
            cv.fill(cv.mask("line", [(x, y - 4), (x + 2, y - 3)]) | cv.mask("line", [(x, y - 1), (x + 2, y - 3)]), "ep_root", 3)
        m = cv.mask("ellipse", [17, y + 1, 27, y + 10])
        cv.fill(grow(m), "ep_root", 3)
        cv.fill(m, "ep_maw", 1)
        cv.fill(cv.mask("ellipse", [19, y + 6, 25, y + 10]) & m, "ep_lip", 1)
        cv.dot("ep_tooth", 0, (20, y + 1), (21, y + 1), (23, y + 1), (24, y + 1))
    else:
        for x in (17, 24):
            cv.fill(cv.mask("line", [(x, y), (x + 1, y + 1), (x + 3, y)]), "ep_root", 3)
        cv.dot("ep_root", 3, (21, y + 4), (22, y + 4), (23, y + 4)), cv.dot("ep_lip", 1, (16, y + 3), (28, y + 3))


# ---- the sheet -----------------------------------------------------------------------------------------------------------------

INFO = json.load(open(os.path.join(GAME, "animations.json"), encoding="utf-8"))
FEET = INFO["feet_row"]


def lily(name, flip=False):
    px = np.array(Image.open(os.path.join(GAME, name + ".png")).convert("RGBA"))
    return px[:, ::-1] if flip else px


def tilted(px, deg):
    return np.array(Image.fromarray(px).rotate(deg, Image.NEAREST, expand=True))


def pic(w, h, draw):
    lp.W, lp.H = w, h                      # (the outline helpers work on one canvas size at a time)
    cv = Sheet(w, h)
    draw(cv)
    return cv.px


GROUND = 124
BAR = 12


def scene(w, *parts, high=GROUND):
    """A stretch of desktop, art px: (picture, x, y of its bottom edge); y None = on the ground."""
    im = Image.new("RGBA", (w, high + BAR), (74, 92, 112, 255))
    ImageDraw.Draw(im).rectangle([0, high, w, high + BAR], (32, 36, 46, 255))
    for px, x, y in parts:
        p = Image.fromarray(np.ascontiguousarray(px), "RGBA")
        im.alpha_composite(p, (x, high - 1 - FEET if y == "her" else (high if y is None else y) - p.height))
    return im


def tib_scene(size):
    w = 230

    def field(cv):
        base = 58
        if size == "pod":
            soil(cv, 104, 132, base, 4), tib_pod(cv, 118, base - 1, 0)
        elif size == "grown":
            roots(cv, 92, 146, base), soil(cv, 100, 138, base, 4), tib_pod(cv, 118, base - 1, 1)
        else:
            roots(cv, 34, 218, base)
            for x, s in ((48, 1), (68, 2), (91, 3), (146, 3), (170, 2), (190, 3), (209, 1)):
                cluster(cv, x, base, s)
            soil(cv, 100, 138, base, 4), tib_pod(cv, 118, base - 1, 1)
    return pic(w, 60, field)


def build(out):
    cowpic = {k: pic(CW, CH, lambda cv, k=k: cow(cv, CH - 2, k)) for k in ("bud", "bait", "full", "spit", "sleepy")}
    man = {k: pic(MW, MH, lambda cv, k=k: mandrake(cv, k)) for k in ("planted", "scream", "asleep")}
    broken = pic(60, 60, lambda cv: (roots(cv, 6, 54, 58), cluster(cv, 28, 58, 1), shards(cv, 30, 54)))
    ash = pic(60, 60, lambda cv: (cluster(cv, 30, 58, 2, "ep_ash"), shards(cv, 32, 50, "ep_ash")))
    side = lily("walk_side_00")
    held = INFO["present"]["hold"]
    present = lily("present_00")
    tall = 170
    right = side[:, ::-1]
    rows = [
        ("Tiberium: 1 the pod   2 full grown   3 a crystal shatters   4 burnt out", [scene(100, (tib_scene("pod")[:, 68:168], 0, None)), scene(100, (tib_scene("grown")[:, 68:168], 0, None)),
            scene(70, (broken, 5, None)), scene(70, (ash, 5, None))]),
        ("Tiberium: the field at its widest", [scene(330, (right, 0, "her"), (tib_scene("field"), 98, None))]),
        ("Cow plant: 1 bud   2 the bait   3 gulp", [scene(106, (cowpic["bud"], 0, None)), scene(210, (right, 0, "her"), (cowpic["bait"], 100, None)), scene(110, (cowpic["full"], 3, None))]),
        ("Cow plant: 4 out she comes   5 that was nice", [scene(230, (tilted(lily("fall_plain_00"), 70), 0, 122), (cowpic["spit"], 122, None)), scene(110, (cowpic["sleepy"], 3, None))]),
        ("Mandrake: 1 planted   2 pulled   3 the find", [scene(170, (right, 0, "her"), (man["planted"], 104, None), high=tall),
            scene(130, (present, 8, "her"), (man["scream"], int(8 + held[0] - MW / 2), int(tall - 1 - FEET + held[1] + 4)), high=tall), scene(60, (man["asleep"], 7, None), high=tall)]),
    ]
    z, gap = 3, 14
    width = max(sum(s.width * z + gap for s in r) for _, r in rows) + gap
    im = Image.new("RGBA", (width, sum(r[0].height * z + 40 for _, r in rows) + gap), (240, 236, 226, 255))
    d = ImageDraw.Draw(im)
    y = gap
    for title, row in rows:
        d.text((gap, y), title, (40, 30, 24, 255), font_size=18)
        x = gap
        for s in row:
            im.paste(s.resize((s.width * z, s.height * z), Image.NEAREST), (x, y + 26))
            x += s.width * z + gap
        y += row[0].height * z + 40
    os.makedirs(out, exist_ok=True)
    im.convert("RGB").save(os.path.join(out, "event_plants_sheet.png"))


if __name__ == "__main__":
    build(sys.argv[1])
