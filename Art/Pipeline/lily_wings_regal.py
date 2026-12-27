"""Review sheet of the wish's ancestor wings: regal drake wings made of the wish dragon's own parts (crimson hide, gold belly
plates, ivory horns, flame mane). The plainer designs of lily_wings.py are kept for unlocking in other ways later.
Usage: python -I lily_wings_regal.py <out_dir>   -> ancestor_wings.png
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_wings as lw
from lily_wings import P, c

HIDE_D, HIDE, HIDE_L = c("7e141c"), c("bc2a28"), c("e85438")
GOLD_D, GOLD, GOLD_L = c("c0822a"), c("f2ba48"), c("ffe08c")
IVORY_D, IVORY, IVORY_L = c("b89a70"), c("e8d4a8"), c("fff6dc")
FLAME_D, FLAME, FLAME_L = c("8a2408"), c("e8641c"), c("ffb03c")
DEEP, VOID = c("5a0c14"), c("32060c")


def bez(a, b, m, n=24):
    """A curve from a to b that bends through (towards) m."""
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * m[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * m[1] + t * t * b[1])
            for t in (i / n for i in range(n + 1))]


def scallop(wrist, tips, inner, bite=0.28):
    """The membrane's outline: from the wrist out to the first finger, then from tip to tip in bites toward the wrist."""
    pts = [wrist]
    for a, b in zip(tips, tips[1:]):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        pts += bez(a, b, (m[0] + (wrist[0] - m[0]) * bite, m[1] + (wrist[1] - m[1]) * bite))
    return pts + inner


def membrane(im, outline_pts, wrist, bands):
    """Fills the membrane in bands of colour by the distance from the wrist, the joins dithered."""
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon(P(outline_pts), fill=255)
    m = np.array(mask) > 0
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    wx, wy = P([wrist])[0]
    far = np.hypot(xx - wx, yy - wy) + ((xx + yy) % 2) * 1.6
    a = np.array(im)
    lo = 0
    for upto, colour in bands:
        a[m & (far >= lo) & (far < upto)] = colour
        lo = upto
    im.paste(Image.fromarray(a))


def bone(d, a, b, m, w0, w1, col, lit):
    pts = bez(a, b, m)
    for i, (x, y) in enumerate(pts):
        r = (w0 + (w1 - w0) * i / (len(pts) - 1)) / 2
        d.ellipse(P([(x - r, y - r), (x + r, y + r)]), fill=col)
    d.line(P([(x, y - (w0 + (w1 - w0) * i / (len(pts) - 1)) / 4) for i, (x, y) in enumerate(pts)]), fill=lit, width=1)
    return pts


def horn(d, at, to, w=4):
    (x, y), (tx, ty) = at, to
    dx, dy = tx - x, ty - y
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * w / 2, dx / n * w / 2
    bend = (x + dx * 0.55 + nx * 0.9, y + dy * 0.55 + ny * 0.9)
    d.polygon(P([(x + nx, y + ny), bend, (tx, ty), (x - nx, y - ny)]), fill=IVORY)
    d.line(P([(x - nx, y - ny), (tx, ty)]), fill=IVORY_D)
    d.line(P([(x + nx * 0.5, y + ny * 0.5), bend]), fill=IVORY_L)


def plated(d, pts, w0, w1):
    """A leading edge armoured like the dragon's belly: gold plates with a seam between them."""
    n = len(pts) - 1
    for i, (x, y) in enumerate(pts):
        r = (w0 + (w1 - w0) * i / n) / 2
        d.ellipse(P([(x - r, y - r), (x + r, y + r)]), fill=GOLD_D if i % 4 == 0 else GOLD)
    d.line(P([(x, y - (w0 + (w1 - w0) * i / n) / 4) for i, (x, y) in enumerate(pts)]), fill=GOLD_L, width=1)


def tuft(d, root, tips):
    for tip, col in zip(tips, (FLAME_D, FLAME, FLAME_L, FLAME)):
        lw_ = 5 if col != FLAME_L else 3
        mid = ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2 + 5)
        pts = bez(root, tip, mid)
        for i, (x, y) in enumerate(pts):
            r = lw_ * (1 - i / len(pts)) / 2 + 0.4
            d.ellipse(P([(x - r, y - r), (x + r, y + r)]), fill=col)


def canvas(d):
    return d._image                                   # the picture an ImageDraw paints on


def sovereign(d):
    """E: the ancestor's own. Gold-plated leading edge, a crown of ivory horns at the wrist, crimson deepening to gold."""
    wrist, tips = (24, -36), [(70, -42), (68, -18), (54, -2), (36, 8), (16, 12)]
    membrane(canvas(d), scallop(wrist, tips, [(6, 6), (0, 0), (10, -16)]), wrist, [(20, DEEP), (32, HIDE_D), (42, HIDE), (48, FLAME), (99, GOLD)])
    for tip, mid in zip(tips, ((46, -46), (48, -34), (42, -22), (32, -14), (20, -12))):
        bone(d, wrist, tip, mid, 3, 1, HIDE_L, FLAME_L)
    plated(d, bez((0, 2), wrist, (6, -28), 40), 8, 6)
    horn(d, (23, -38), (14, -51), 5)
    horn(d, (27, -38), (30, -50), 4)
    horn(d, (19, -34), (6, -41), 3)
    horn(d, (68, -42), (77, -46), 3)
    tuft(d, (3, 0), [(20, 16), (14, 19), (8, 14)])


def phoenix_mane(d):
    """F: a membrane that ends in tongues of flame, like the dragon's mane."""
    wrist = (22, -34)
    edge = [wrist, (68, -46), (54, -34), (70, -26), (50, -22), (62, -8), (42, -10), (48, 6), (30, -2), (30, 14), (18, 4), (12, 16), (8, 5), (0, 0), (10, -16)]
    membrane(canvas(d), edge, wrist, [(16, HIDE_D), (28, HIDE), (36, FLAME), (44, FLAME_L), (99, GOLD_L)])
    for tip, mid in (((66, -45), (44, -48)), ((66, -26), (44, -34)), ((58, -9), (40, -24)), ((45, 3), (34, -14)), ((28, 10), (24, -12))):
        bone(d, wrist, tip, mid, 3, 1, HIDE, GOLD)
    bone(d, (0, 2), wrist, (4, -28), 8, 5, HIDE, HIDE_L)
    horn(d, (22, -36), (13, -50), 5)
    horn(d, (25, -36), (32, -47), 3)


def imperial(d):
    """G: heavy and armoured: a row of ivory spines along the arm, dark membrane veined with gold."""
    wrist, tips = (26, -32), [(68, -46), (71, -22), (60, -3), (42, 9), (20, 8)]
    membrane(canvas(d), scallop(wrist, tips, [(8, 8), (0, 0), (10, -14)], 0.2), wrist, [(18, VOID), (34, DEEP), (99, HIDE_D)])
    for tip, mid in zip(tips, ((48, -48), (52, -34), (48, -20), (36, -10), (26, -10))):
        bone(d, wrist, tip, mid, 4, 1, HIDE, HIDE_L)
        d.line(P(bez(((wrist[0] + tip[0]) / 2, (wrist[1] + tip[1]) / 2 + 5), tip, mid)), fill=GOLD_D, width=1)
        horn(d, (tip[0] - 1, tip[1]), (tip[0] + (tip[0] - mid[0]) * 0.3, tip[1] + (tip[1] - mid[1]) * 0.3), 3)
    arm = bone(d, (0, 2), wrist, (8, -30), 9, 7, HIDE, HIDE_L)
    for i, up in ((6, (-7, -6)), (12, (-5, -9)), (18, (-2, -10))):
        x, y = arm[i]
        horn(d, (x, y - 2), (x + up[0], y - 2 + up[1]), 4)
    horn(d, (26, -35), (20, -52), 6)
    plated(d, bez((2, 4), (24, -28), (12, -20), 30), 4, 2)


def twofold(d):
    """H: the sovereign's wings with a smaller second pair below, as the oldest dragons are said to have."""
    low, ltips = (22, 0), [(52, 2), (46, 14), (32, 20), (18, 19)]
    membrane(canvas(d), scallop(low, ltips, [(6, 8), (0, 4), (10, -2)]), low, [(12, HIDE_D), (20, HIDE), (25, FLAME), (99, GOLD)])
    for tip in ltips:
        bone(d, low, tip, ((low[0] + tip[0]) / 2 + 3, (low[1] + tip[1]) / 2 - 5), 2, 1, HIDE_L, FLAME_L)
    plated(d, bez((2, 4), low, (10, -8), 24), 5, 3)
    horn(d, (22, -2), (24, -10), 3)
    wrist, tips = (24, -34), [(68, -44), (64, -24), (50, -12), (30, -8)]
    membrane(canvas(d), scallop(wrist, tips, [(6, -6), (0, -2), (10, -18)]), wrist, [(20, DEEP), (30, HIDE_D), (38, HIDE), (43, FLAME), (99, GOLD)])
    for tip, mid in zip(tips, ((44, -48), (44, -36), (38, -26), (28, -18))):
        bone(d, wrist, tip, mid, 3, 1, HIDE_L, FLAME_L)
    plated(d, bez((0, 0), wrist, (6, -28), 40), 7, 5)
    horn(d, (23, -36), (15, -50), 5)
    horn(d, (27, -36), (31, -47), 3)


DESIGNS = [("E  Sovereign: gold-plated edge, horned crown, crimson into gold", sovereign),
           ("F  Flame mane: the membrane ends in tongues of fire", phoenix_mane),
           ("G  Imperial: ivory spines, dark membrane veined with gold", imperial),
           ("H  Twofold: two pairs, as the oldest dragons have", twofold)]

lw.N, lw.ROOT, lw.CELL = 92, (6, 58), (200, 168)

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    lw_cw, lw_ch, s = 200, 168, 3
    sheet = Image.new("RGBA", (lw_cw * s * 5 + 400, (lw_ch * s + 36) * len(DESIGNS)), (58, 66, 88, 255))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    for j, (name, draw) in enumerate(DESIGNS):
        y = j * (lw_ch * s + 36)
        d.text((12, y + 4), name, fill=(255, 240, 200, 255), font=font)
        cells = lw.row(draw, "1c0208")
        for i, (label, im) in enumerate(cells):
            sheet.alpha_composite(im.resize((im.width * s, im.height * s), Image.NEAREST), (i * lw_cw * s, y + 36))
            d.text((i * lw_cw * s + 12, y + 40), label, fill=(200, 206, 224, 255), font=font)
        sheet.alpha_composite(cells[0][1].resize((cells[0][1].width * 2, cells[0][1].height * 2), Image.NEAREST), (5 * lw_cw * s, y + 36 + lw_ch * s - 340))
    sheet.save(os.path.join(out, "ancestor_wings.png"))
