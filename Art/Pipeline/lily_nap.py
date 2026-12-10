"""Nap: Lily curled up asleep under a blanket. Review sheet of pose, blanket and sleeping-hat variants.
Usage: python -I lily_nap.py <out_dir>      writes nap_sheet.png (enlarged + game size) and nap_<pose>_<blanket>[_hat].png

The blanket covers her whole body, so one set of nap frames serves every outfit (the outfit's head piece is left off while
she naps: the user's decision). Only her head, hands and tail show; the heads are the approved ones (front head with closed
eyes; the side template with its closed lid), never redrawn.
Own canvas NW x NH (wider than the standing canvas); GR = the ground row (the lowest outline pixel).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_base2 as lb
import lily_side as ls
from lily_pixels import MAT, rgb

NW, NH, GR = 104, 96, 90      # tall enough for the frames in which she pulls the blanket over herself
_HEAD = lb.draw_head           # her own head, whatever outfit is active later: its head piece is left off while she naps

MAT.setdefault("forest", ("74b884", "3f8556", "2a5f3c", "143522"))
MAT.setdefault("pelt", ("c9a27a", "a67c52", "7d5a3a", "3d2817"))
MAT.setdefault("fleece", ("fff6e6", "f0e0c6", "d2ba98", "8a6f52"))
MAT.setdefault("patch", ("8f3a2a", "7b2d20", "5e2018", "3d140f"))
MAT.setdefault("plum", ("a878c8", "7a4c9e", "56327a", "2c1844"))


# ------------------------------------------------------------------ masks on the nap canvas
def mask(fn):
    img = Image.new("L", (NW, NH), 0)
    fn(ImageDraw.Draw(img))
    return np.array(img) > 0


def ell(x0, y0, x1, y1):
    return mask(lambda d: d.ellipse([x0, y0, x1, y1], fill=255))


def poly(*pts):
    return mask(lambda d: d.polygon(list(pts), fill=255))


def discs(pts):
    def go(d):
        for x, y, r in pts:
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return mask(go)


def sh(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def grow(m):
    return m | sh(m, 1, 0) | sh(m, -1, 0) | sh(m, 0, 1) | sh(m, 0, -1)


def tone(mat, i):
    return (*rgb(MAT[mat][i]), 255)


def paint(px, m, mat, rim=2, outline=True, shade=True):
    px[m] = tone(mat, 1)
    if shade:
        top = m & ~sh(m, rim, rim)
        bottom = m & ~sh(m, -rim, -rim)
        px[top] = tone(mat, 0)
        px[bottom & ~top] = tone(mat, 2)
    if outline:
        px[grow(m) & ~m] = tone(mat, 3)


def cubic(p0, p1, p2, p3, n=30):
    return [((1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u * u * p2[0] + u ** 3 * p3[0],
             (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u * u * p2[1] + u ** 3 * p3[1])
            for u in np.linspace(0, 1, n)]


def tube(path, r0, r1):
    n = len(path)
    return discs([(x, y, r0 + (r1 - r0) * i / (n - 1)) for i, (x, y) in enumerate(path)])


def stroke(path):
    """One-pixel line through the points (whole pixels, no gaps)."""
    return mask(lambda d: d.line([(round(x), round(y)) for x, y in path], fill=255, width=1))


def blit(px, art, x, y):
    """Paste RGBA `art` with its top-left at (x, y); only its opaque pixels."""
    h, w = art.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, NW), min(y + h, NH)
    part = art[y0 - y:y1 - y, x0 - x:x1 - x]
    m = part[..., 3] > 0
    px[y0:y1, x0:x1][m] = part[m]


def bbox(a):
    ys, xs = np.nonzero(a[..., 3])
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ------------------------------------------------------------------ her own parts
def front_head(mouth="sleep", state="closed"):
    """The front head cut to its box (30x25). `mouth`: "sleep" (a short line) or "o" (breathing out); `state`: the lids."""
    cv = _HEAD(lb.HEAD_SCALE, "E1", "I4", state, "none")
    ink = tone("mouth", 0)
    cx = 35
    if mouth == "o":
        for x, y in ((cx, 53), (cx + 1, 53), (cx, 54), (cx + 1, 54)):
            cv.px[y, x] = ink
    else:
        for x in range(cx - 2, cx + 4):
            cv.px[53, x] = ink
    return bbox(cv.px)


def side_head():
    """The profile head and neck (the user's template with its closed lid), cut off below the neck. Faces left.
    A sleeping eye is only the lash line: the template's dark lower-lid line under it is painted out (the user's note)."""
    ls.use_variant("U6")
    blink = ls.tpl_blink

    def asleep(rgba, state):
        out = blink(rgba, state)
        skin = (*rgb(MAT["red"][1]), 255)
        for y in range(9, 14):
            for x in range(9, 20):
                r, g, b_, a_ = (int(v) for v in out[y, x])
                if a_ and 0x40 <= r < 0xc0 and g < 0x45:          # dark red line or shade, not the ink lashes
                    out[y, x] = skin
        return out

    ls.tpl_blink = asleep
    try:
        cv = ls.draw_side(blink="closed")
    finally:
        ls.tpl_blink = blink
    return bbox(cv.px[:64].copy())


def tail_shape(x_root, x_tip, r0=3.6, r1=0.7, curl=3.0, n=40):
    """Her tail lying along the ground in front of the blanket, from its root (hidden under the cloth) to a tip that
    lifts a little. Every point rests on the ground row. Returns centre line and radii."""
    path, rad = [], []
    for i in range(n):
        u = i / (n - 1)
        r = r0 + (r1 - r0) * u ** 0.9
        path.append((x_root + (x_tip - x_root) * u, GR - 1 - r - curl * max(0.0, (u - 0.68) / 0.32) ** 2))
        rad.append(r)
    return path, rad


def tail_layer(shape):
    """The tail as one painted shape: lit along its back, a cream underside along the ground, scale patches."""
    path, rad = shape
    whole = discs([(x, y, r) for (x, y), r in zip(path, rad)])
    layer = np.zeros((NH, NW, 4), dtype=np.uint8)
    paint(layer, whole, "red")
    inner = whole & ~grow(~whole)
    pts = list(zip(path, rad))
    line_ = stroke([(x, y + r - 2.0) for (x, y), r in pts[:-11]])
    under = (line_ | sh(line_, 0, 1)) & inner
    layer[under] = tone("cream", 1)
    for i in range(4, len(pts) - 12, 5):
        (x, y), r = pts[i]
        if r > 2.2:
            layer[ell(x - 1.2, y - r + 1.4, x + 1.2, y - r + 2.8) & inner & ~under] = tone("patch", 1)
    return layer, whole


def lay_tail(px, tail_, x_edge, mat, trim="mustard"):
    """The tail comes out from UNDER the blanket (painted already): right of column x_edge the cloth lies over it and only
    its bulge shows (a short lit line along the top of the bump); at x_edge the
    blanket's bound edge crosses the tail in a curve, as cloth lying over something round does, and throws a line of shadow
    on it; left of that the tail is bare."""
    layer, whole = tail_
    yy, xx = np.mgrid[0:NH, 0:NW]
    out = grow(whole)
    rows = np.nonzero((out & (np.abs(xx - x_edge) <= 1)).any(axis=1))[0]
    top, bot = rows.min(), rows.max()
    bow = 2.6 * np.sin(np.pi * np.clip((yy - top) / max(bot - top, 1), 0, 1))    # the edge bows toward the tip
    edge_x = np.round(x_edge - bow).astype(int)
    bare = out & (xx < edge_x) & (layer[..., 3] > 0)
    px[bare] = layer[bare]
    inner = whole & ~grow(~whole)
    px[inner & (xx == edge_x - 1)] = tone("red", 2)              # the cloth's shadow on the tail
    px[inner & (xx == edge_x - 2) & (yy > top + 2)] = tone("red", 2)
    px[out & (xx == edge_x)] = tone(mat, 3)                      # the edge of the cloth
    band = out & (xx > edge_x) & (xx <= edge_x + 2) & (yy < GR)
    px[band] = tone(trim, 1)
    px[band & (xx == edge_x + 1)] = tone(trim, 0)
    covered = whole & (xx > edge_x + 2) & (xx <= edge_x + 9)     # the bump of the tail under the cloth, fading out
    ridge = covered & ~sh(whole, 0, 1) & (yy < GR - 3)
    px[ridge] = tone(mat, 0)


def hand(px, cx, y, flip=False):
    """A hand lying flat, seen from the front: a low pad with three claws over its front edge."""
    m = ell(cx - 4.2, y - 3.2, cx + 4.2, y + 0.6)
    paint(px, m, "red", rim=1)
    for o in (-2, 0, 2):
        px[y + 1, int(round(cx + o))] = tone("claw", 1)
    return m


# ------------------------------------------------------------------ blankets
def mound(keys, breath=0.0):
    """The blanket's silhouette from (x, height above the ground) keys, smoothed; `breath` 0..1 lifts its middle a pixel."""
    xs = np.arange(keys[0][0], keys[-1][0] + 1)
    hs = np.interp(xs, [k[0] for k in keys], [k[1] for k in keys])
    hs = np.convolve(np.pad(hs, 4, mode="edge"), np.ones(9) / 9, mode="valid")
    hs = hs + breath * np.sin(np.pi * (xs - xs[0]) / (xs[-1] - xs[0])) ** 2
    top = [(x, GR - 1 - h) for x, h in zip(xs, hs)]
    return poly(*(top + [(xs[-1], GR - 1), (xs[0], GR - 1)])), dict(zip(xs.tolist(), hs.tolist()))


def folds(px, m, mat, lines):
    """Soft fold lines on the cloth (shade tone), only inside the blanket."""
    inner = m & ~grow(~m)
    for pts in lines:
        px[stroke(cubic(*pts, n=20)) & inner] = tone(mat, 2)


def hem(px, m, mat, trim, rows=2):
    """A trim band along the blanket's bottom edge."""
    band = m & ~sh(m, 0, -rows - 1) & sh(m, 0, -1)
    px[band] = tone(trim, 1)
    px[band & ~sh(band, 0, 1)] = tone(trim, 0)


QUILT = {(1, 1): "mustard", (2, 0): "plum", (3, 2): "leather", (4, 1): "fleece", (5, 0): "mustard", (5, 2): "plum",
         (6, 1): "leather", (0, 0): "leather", (7, 0): "fleece", (2, 2): "mustard", (3, 0): "teal2", (1, 0): "teal2",
         (4, 2): "teal2", (6, 0): "teal2", (0, 1): "teal2", (2, 1): "teal2", (5, 1): "teal2", (7, 1): "teal2"}
MAT.setdefault("teal2", ("4aa8a2", "237c7e", "1a5a62", "113d44"))


def b_quilt(px, m, hs):
    """Patchwork: squares in rows that follow the blanket's curve (draped, not a flat grid). Each square is one flat cloth
    with a lit top edge; seams are single clean lines in each cloth's own shade; a mustard binding along the hem."""
    paint(px, m, "teal", rim=2)
    inner = m & ~grow(~m)
    x0, x1 = min(hs), max(hs)
    yy, xx = np.mgrid[0:NH, 0:NW]
    hmap = np.ones(NW)
    for x, h in hs.items():
        hmap[x] = max(h, 1)
    depth = (GR - 1 - yy) / hmap[None, :]                     # 0 at the ground, 1 at the top edge
    row = np.clip((depth * 3).astype(int), 0, 2)
    lean = (depth - 0.5) * 3                                    # the columns lean with the cloth
    col = ((xx - x0 - 3 + lean) // 9).astype(int)
    body = inner & (GR - 1 - yy >= 3)
    for c in range(col[body].min(), col[body].max() + 1):
        for r in range(3):
            cell = body & (col == c) & (row == r)
            if not cell.any():
                continue
            mat = QUILT.get((c % 8, r), "teal")
            px[cell] = tone(mat, 1)
            px[cell & ~sh(cell, 0, 1)] = tone(mat, 0)          # lit top edge
            px[cell & (~sh(cell, -1, 0) | ~sh(cell, 0, -1))] = tone(mat, 2)   # seam: right and bottom edge
    band = inner & (GR - 1 - yy < 3)                            # binding along the hem
    px[band] = tone("mustard", 1)
    px[band & (GR - 1 - yy == 2)] = tone("mustard", 0)
    px[band & (GR - 1 - yy == 0)] = tone("mustard", 2)
    px[inner & (GR - 1 - yy == 3)] = tone("teal", 3)


MAT.setdefault("navy", ("4a6aa8", "2b4478", "1c2d54", "0e1730"))
MAT.setdefault("butter", ("fff6b8", "ffe37a", "d9b44a", "8a6a1e"))
MAT.setdefault("rust", ("d9773a", "b5541f", "853a14", "4a1f0a"))
MAT.setdefault("coral", ("ff9a7a", "f2665a", "c2443f", "7a2424"))


def cloth(m, hs):
    """Coordinates that follow the draped cloth: inner mask, u (pixels along it), v (pixels up from the hem, as if the
    blanket were 24 rows tall everywhere, so a pattern curves with the hump), and the row above the ground."""
    inner = m & ~grow(~m)
    yy, xx = np.mgrid[0:NH, 0:NW]
    hmap = np.ones(NW)
    for x, h in hs.items():
        hmap[x] = max(h, 1)
    up = GR - 1 - yy
    v = up / hmap[None, :] * max(24.0, max(hs.values()) / 27.0 * 24.0)      # a taller drape has more rows, not bigger ones
    return inner, xx - min(hs), v, up


def binding(px, inner, up, trim, mat):
    band = inner & (up < 3)
    px[band] = tone(trim, 1)
    px[band & (up == 2)] = tone(trim, 0)
    px[band & (up == 0)] = tone(trim, 2)
    px[inner & (up == 3)] = tone(mat, 3)


def b_scales(px, m, hs):
    """Dragon-scale blanket: rows of overlapping rounded scales, all one cloth (the user: no gold patches)."""
    paint(px, m, "teal", rim=2)
    inner, u, v, up = cloth(m, hs)
    body = inner & (up >= 3)
    row = np.floor(v / 5).astype(int)
    uu = u + np.where(row % 2 == 0, 0, 4)
    colx = np.floor(uu / 8).astype(int)
    lx = uu - colx * 8 - 3.5
    ly = v - row * 5                                            # 0 at the scale's lower edge
    arc = 4.6 * (np.abs(lx) / 4.0) ** 2                         # the rounded lower edge: up to the row's top at the sides
    gold = np.zeros_like(body)
    for is_gold, mat in ((False, "teal"), (True, "mustard")):
        cell = body & (gold == is_gold)
        px[cell] = tone(mat, 1)
        px[cell & (ly > arc + 2.2)] = tone(mat, 0)
        px[cell & (ly - arc < 1.0)] = tone(mat, 2)
    px[body & (ly < arc - 0.2) & ~gold] = tone("teal2", 1)      # the scale below shows between the round edges
    binding(px, inner, up, "mustard", "teal")


def b_night(px, m, hs):
    """Starry night: deep blue with stars and a crescent moon, a pale binding."""
    paint(px, m, "navy", rim=2)
    inner, u, v, up = cloth(m, hs)
    body = inner & (up >= 3)
    width = max(hs) - min(hs)
    yy, xx = np.mgrid[0:NH, 0:NW]

    def at(fu, fv):
        """Canvas pixel at a fraction along the blanket and a height in cloth rows."""
        x = int(round(min(hs) + fu * width))
        y = int(round(GR - 1 - fv / 24.0 * hs.get(x, 1)))
        return x, y

    for fu, fv, big in ((0.30, 17, True), (0.42, 8, False), (0.52, 19, False), (0.60, 11, True), (0.72, 15, False),
                        (0.36, 13, False), (0.80, 8, False), (0.68, 6, False), (0.47, 14, False), (0.86, 12, True),
                        (0.25, 9, False), (0.33, 21, False), (0.76, 20, False), (0.90, 5, False), (0.20, 15, True), (0.64, 20, False)):
        x, y = at(fu, fv)
        pts = [(x, y)] + ([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)] if big else [])
        for qx, qy in pts:
            if 0 <= qy < NH and 0 <= qx < NW and body[qy, qx]:
                px[qy, qx] = tone("butter", 0 if (qx, qy) == (x, y) else 1)
    mx, my = at(0.55, 15)
    moon = ell(mx - 3.5, my - 3.5, mx + 3.5, my + 3.5) & ~ell(mx - 1.5, my - 4.5, mx + 5.5, my + 2.5) & body
    px[moon] = tone("butter", 1)
    binding(px, inner, up, "fleece", "navy")


def b_zigzag(px, m, hs):
    """Knitted zigzag: chunky chevron stripes."""
    paint(px, m, "rust", rim=2)
    inner, u, v, up = cloth(m, hs)
    body = inner & (up >= 3)
    tri = np.abs((u % 10) - 5) * 0.8
    band = np.floor((v + tri) / 4).astype(int)
    mats = ("rust", "fleece", "mustard", "teal", "fleece")
    for i, mat in enumerate(mats):
        cell = body & (band % len(mats) == i)
        px[cell] = tone(mat, 1)
        px[cell & ~sh(cell, 0, 1)] = tone(mat, 0)
        px[cell & ~sh(cell, 0, -1)] = tone(mat, 2)
    binding(px, inner, up, "rust", "rust")


def b_diamond(px, m, hs):
    """Harlequin quilt: diamond patches in warm colours."""
    paint(px, m, "plum", rim=2)
    inner, u, v, up = cloth(m, hs)
    body = inner & (up >= 3)
    a_ = np.floor((u + v * 1.3) / 9).astype(int)
    b_ = np.floor((u - v * 1.3) / 9).astype(int)
    mats = ("plum", "coral", "mustard", "plum", "fleece", "rust", "plum", "mustard")
    for i in range(len(mats)):
        cell = body & ((a_ * 3 + b_ * 5) % len(mats) == i)
        px[cell] = tone(mats[i], 1)
    seam = body & ((a_ != np.roll(a_, 1, axis=1)) | (b_ != np.roll(b_, 1, axis=1)))
    px[seam] = tone("plum", 2)
    binding(px, inner, up, "mustard", "plum")


BLANKETS = {       # name, painter, material of its outline, colour of the bound edge (it crosses the tail)
    "B1": ("Patchwork quilt", b_quilt, "teal", "mustard"),
    "B5": ("Dragon scales", b_scales, "teal", "mustard"),
    "B6": ("Starry night", b_night, "navy", "fleece"),
    "B7": ("Knitted zigzag", b_zigzag, "rust", "rust"),
    "B8": ("Harlequin quilt", b_diamond, "plum", "mustard"),
}


# ------------------------------------------------------------------ sleeping hat
def cap_front(px, cx, top, mat="teal", pom="fleece"):
    """A soft, rounded nightcap on her crown between the horns: a dome, its end flopping over to the viewer's right and
    hanging down beside her head, a pompom on the end, a fleece cuff curving round her brow."""
    brim = top + 7
    below = mask(lambda d: d.rectangle([0, brim + 1, NW, NH], fill=255))
    dome = ell(cx - 8.5, top - 5, cx + 8.5, top + 13) & ~below
    flop = tube(cubic((cx + 1, top), (cx + 8, top - 5), (cx + 14, top - 2), (cx + 15, top + 6), n=24), 5.0, 1.6)
    m = dome | (flop & ~below) | (flop & mask(lambda d: d.rectangle([cx + 9, 0, NW, NH], fill=255)))
    paint(px, m, mat)
    inner = m & ~grow(~m)
    crease = stroke(cubic((cx + 3, top + 4), (cx + 7, top), (cx + 11, top), (cx + 13, top + 4), n=14)) & inner
    px[crease] = tone(mat, 2)                                   # the fold where the end tips over
    cuff = dome & ~ell(cx - 9.5, top - 9, cx + 9.5, top + 4.5) & mask(lambda d: d.rectangle([0, brim - 3, NW, brim], fill=255))
    px[cuff] = tone(pom, 1)
    px[cuff & ~sh(cuff, 0, 1)] = tone(pom, 0)
    px[cuff & ~sh(cuff, 0, -1)] = tone(pom, 2)
    px[grow(cuff) & m & ~cuff & (px[..., 3] > 0) & ~inner] = tone(mat, 3)
    paint(px, ell(cx + 12.5, top + 6, cx + 18.5, top + 12), pom, rim=1)


def cap_side(px, x, top, mat="teal", pom="fleece"):
    """The same cap in profile (she faces left): a dome on her crown in front of the horns, its end flopping back over them."""
    yy, xx = np.mgrid[0:NH, 0:NW]
    brim = top + 8 - (xx - (x - 8)) * 0.2                        # the cuff's lower edge: along her brow, rising to the back
    dome = ell(x - 8, top - 5, x + 8, top + 14) & (yy <= brim)
    flop = tube(cubic((x + 1, top), (x + 8, top - 5), (x + 15, top - 3), (x + 17, top + 4), n=24), 5.0, 1.6)
    m = dome | (flop & (xx >= x + 4) & ((yy <= brim) | (xx >= x + 9)))
    paint(px, m, mat)
    inner = m & ~grow(~m)
    cuff = dome & (yy > brim - 3)
    px[cuff] = tone(pom, 1)
    px[cuff & ~sh(cuff, 0, 1)] = tone(pom, 0)
    px[cuff & ~sh(cuff, 0, -1)] = tone(pom, 2)
    px[stroke(cubic((x + 3, top + 3), (x + 7, top - 1), (x + 11, top - 1), (x + 14, top + 2), n=14)) & inner] = tone(mat, 2)
    paint(px, ell(x + 14.5, top + 4, x + 20.5, top + 10), pom, rim=1)


# ------------------------------------------------------------------ poses
HUMPS = {      # the blanket's silhouette keys, then the tail: root (hidden), where the bound edge crosses it, tip, tip lift
    "M1": ("Long", [(18, 0), (22, 13), (34, 19), (52, 23), (66, 22), (78, 15), (86, 6), (90, 0)], (82, 70, 49, 3.0)),
    "M2": ("Cuddled", [(18, 0), (21, 15), (30, 23), (44, 27), (57, 25), (67, 17), (73, 7), (76, 0)], (70, 61, 47, 4.0)),
    "M3": ("Round ball", [(18, 0), (21, 17), (29, 26), (41, 31), (52, 29), (60, 20), (65, 8), (68, 0)], (63, 56, 46, 5.0)),
}
HUMP = "M2"


BLANKET = "B5"     # the user's pick: dragon scales


def pose_loaf(blanket=None, hat=False, breath=0.0, mouth="sleep", hump=None, state="closed", keys=None, head_at=None,
              tail=True, hands=True):
    """N1 (the user's pick): on her belly facing us, chin on her hands, cuddled up under the blanket, her tail coming out
    from under it and lying along its front. `keys`, `head_at`, `tail`, `hands`, `state` are for the frames in between
    standing and lying (another blanket outline, the head elsewhere, lids not yet closed)."""
    px = np.zeros((NH, NW, 4), dtype=np.uint8)
    name, fn, mat, trim = BLANKETS[blanket or BLANKET]
    _, own, (root, edge, tip, lift) = HUMPS[hump or HUMP]
    m, hs = mound(keys or own, breath)
    fn(px, m, hs)
    if tail:
        lay_tail(px, tail_layer(tail_shape(root, tip, curl=lift)), edge, mat, trim)
    head = front_head(mouth, state)
    hx, hy = head_at or (15, GR - 4 - head.shape[0])
    if hands:
        hand(px, 23, GR - 2)
        hand(px, 37, GR - 2)
    blit(px, head, hx, hy)
    if hat:
        cap_front(px, hx + head.shape[1] // 2, hy - 2)
    return px


def pose_curl(blanket="B1", hat=False, breath=0.0, mouth="sleep"):
    """N2: curled on her side like a cat, head in profile resting on her hand, the blanket up to her neck, tail as in N1."""
    px = np.zeros((NH, NW, 4), dtype=np.uint8)
    name, fn, mat, trim = BLANKETS[blanket]
    head = side_head()
    hx, hy = 8, GR - 3 - head.shape[0] + 6           # the neck's cut end sinks under the blanket
    blit(px, head, hx, hy)
    px[GR:, :] = 0
    m, hs = mound([(30, 0), (33, 12), (42, 18), (58, 24), (72, 22), (84, 13), (91, 5), (94, 0)], breath)
    fn(px, m, hs)
    lay_tail(px, tail_layer(tail_shape(86, 44)), 73, mat, trim)
    hand(px, 27, GR - 2)
    if hat:
        cap_side(px, hx + 16, hy - 1)
    return px


POSES = {
    "N1": ("Chin on her hands", pose_loaf),
    "N2": ("Curled on her side", pose_curl),
}


# ------------------------------------------------------------------ frames for the game (called by lily_anim.py)
CENTRE = 46                    # the column of the nap canvas that goes on the standing sprite's middle
DOWN_DURATIONS = [1.4, 1.6, 1.0, 1.0, 1.3, 1.8]      # relative lengths of the lying-down frames (played backwards to wake)
LOOP_FPS = 3
LOOP = [(0.0, "sleep"), (0.0, "sleep"), (0.5, "sleep"), (1.0, "sleep"), (1.0, "sleep"),      # breathing in, the blanket rises
        (1.0, "o"), (0.5, "o"), (0.0, "o"), (0.0, "sleep"), (0.0, "sleep")]                  # and out
BELL = [(26, 0), (28, 28), (33, 48), (40, 57), (46, 59), (52, 57), (59, 48), (64, 28), (66, 0)]      # the blanket over her, still on her feet
SINK = [(19, 0), (22, 22), (30, 36), (42, 42), (54, 38), (64, 24), (70, 8), (73, 0)]                 # going down


def placed(px, ground_low, centre, size=(104, 128)):
    """A nap canvas as a frame of the animation set: its ground row on `ground_low`, column CENTRE on `centre`."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    im.paste(Image.fromarray(px, "RGBA"), (int(round(centre - CENTRE)), ground_low - GR))
    return im


def scaled(keys, k):
    return [(x, h * k) for x, h in keys]


def loop_frames(ground_low, centre, hat=False):
    """The sleeping loop: one slow breath."""
    return [placed(pose_loaf(hat=hat, breath=b, mouth=m), ground_low, centre) for b, m in LOOP]


def down_frames(ground_low, centre, standing, sleepy, hat=False):
    """Lying down: standing, eyes drooping, the blanket over her, sinking under it, settling, asleep. `standing` and
    `sleepy` are finished frames of the standing set. Played backwards it is waking up."""
    hh = 25
    f2 = pose_loaf(keys=BELL, head_at=(CENTRE - 15, GR - 56 - hh), state="half", tail=False, hands=False)
    f3 = pose_loaf(keys=SINK, head_at=(22, GR - 24 - hh), state="half", tail=False, hands=False)
    f4 = pose_loaf(keys=scaled(HUMPS[HUMP][1], 1.14), head_at=(15, GR - 6 - hh), state="half")
    return [standing, sleepy] + [placed(f, ground_low, centre) for f in (f2, f3, f4)] + [loop_frames(ground_low, centre, hat)[0]]


def head_corner():
    """Where the Zzz rise from: just right of her head's top, in nap canvas pixels."""
    return 15 + 29, GR - 4 - 25 - 2      # clear of the horn and the blanket's crest from the first letter


# ------------------------------------------------------------------ review sheet
def zzz(d, x, y, s):
    for i, (dx, dy, k) in enumerate(((0, 0, 3), (5, -6, 4), (11, -13, 5))):
        px_, py_ = x + dx * s, y + dy * s
        k *= s
        d.line([(px_, py_), (px_ + k, py_), (px_, py_ + k), (px_ + k, py_ + k)], fill=(255, 255, 255, 255), width=max(1, s // 2))


def sheet(out):
    os.makedirs(out, exist_ok=True)
    S, G = 5, 2                                   # enlarged, and the game's pixel size
    bg, ground, ink = (150, 190, 225, 255), (70, 78, 96, 255), (20, 24, 36, 255)
    crop = (4, GR - 44, NW - 4, GR + 3)
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    cell_w, cell_h = cw * S + 12, ch * S + 34
    rows = [
        ("M2 cuddled: dragon scales (no patches), and the quilt", [
            ("B5  Dragon scales", pose_loaf("B5"), "N1_B5"), ("B5 + hat", pose_loaf("B5", hat=True), "N1_B5_hat"),
            ("B5 breath (frame 2)", pose_loaf("B5", breath=1.0, mouth="o"), "N1_B5_breath"),
            ("B1  Patchwork quilt", pose_loaf("B1"), "N1_B1")]),
    ]
    cols = max(len(r[1]) for r in rows)
    W_, H_ = cols * cell_w + 12, len(rows) * (cell_h + 22) + 12 + 300
    im = Image.new("RGBA", (W_, H_), bg)
    d = ImageDraw.Draw(im)
    y = 8
    for title, cells in rows:
        d.text((8, y), title, fill=ink)
        y += 16
        for i, (label, px, fname) in enumerate(cells):
            x = 8 + i * cell_w
            art = Image.fromarray(px, "RGBA")
            art.save(os.path.join(out, f"nap_{fname}.png"))
            big = art.crop(crop).resize((cw * S, ch * S), Image.NEAREST)
            gy = y + (GR + 1 - crop[1]) * S
            d.rectangle([x, gy, x + cw * S, y + ch * S], fill=ground)
            im.alpha_composite(big, (x, y))
            d.text((x + 2, y + ch * S + 4), label, fill=ink)
        y += cell_h + 6
    d.text((8, y), "Game size (pixel size 2), with her standing sprite's height for scale", fill=ink)
    y += 16 + 190
    x = 8
    idle = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily", "idle_00.png")
    if os.path.exists(idle):
        st = bbox(np.array(Image.open(idle).convert("RGBA")))
        st = Image.fromarray(st, "RGBA").resize((st.shape[1] * G, st.shape[0] * G), Image.NEAREST)
        base = y + (GR + 1 - crop[1]) * G
        d.rectangle([x, base, x + st.width, y + ch * G], fill=ground)
        im.alpha_composite(st, (x, base - st.height))
        x += st.width + 8
    for bl in ("B5", "B1"):
        for h in (False, True):
            art = Image.fromarray(pose_loaf(bl, hat=h), "RGBA").crop(crop).resize((cw * G, ch * G), Image.NEAREST)
            d.rectangle([x, y + (GR + 1 - crop[1]) * G, x + cw * G, y + ch * G], fill=ground)
            im.alpha_composite(art, (x, y))
            x += cw * G + 8
    im.save(os.path.join(out, "nap_sheet.png"))


if __name__ == "__main__":
    sheet(sys.argv[1])
