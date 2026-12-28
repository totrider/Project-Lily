"""Review sheet for the next wardrobe sets (nods, modern, adventure), static front view only. Nothing here is in the game
yet: the approved sets move into lily_outfits / lily_items with every view.
Usage: python -I lily_wardrobe2.py <out_dir> [set ...]  -> sheet_a_nods.png, sheet_b_modern.png, sheet_c_adventure.png
Rules from the user: her eyes stay visible under every head piece (open helmets), her horns are swept back, so from the front hair and headgear hide them,
boots follow her digitigrade legs and leave the toe claws out."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

import lily_base2 as lb
import lily_outfits as lo
import lily_wear
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect

W, H, SH = lb.W, lb.H, lb.BODY_SHIFT
col, put, box = lo.col, lo.put, lo.box

MAT.update({   # (highlight, base, shade, line)
    "straw": ("ffeaa0", "eecb62", "c49a38", "6e521a"),
    "yellow": ("fff6c8", "f1d67a", "c29a44", "5e4416"),
    "gold": ("fff6a8", "ffd730", "eda314", "8e560a"),
    "steel": ("e8eef6", "aab4c4", "737d92", "333a4c"),
    "brass": ("ffe6a0", "d9ab48", "a67a26", "57390c"),
    "tee": ("4c4a55", "2e2c35", "1f1d25", "0c0b10"),
    "denim": ("7ea6d8", "4f78b4", "365786", "1c2e4c"),
    "cloth": ("c8a57c", "a07c54", "76593a", "3c2b1a"),
    "tunic": ("7fbd5c", "559238", "3a6a26", "1c3812"),
    "boot": ("9a6a44", "74492c", "4f301c", "241409"),
    "cream2": ("fffaf0", "f4e9d2", "d4c3a2", "87765a"),
    "sage": ("b5cf9c", "8cae74", "668552", "354a2a"),
    "plum": ("a678d0", "7c4cae", "58327f", "2a1545"),
    "plum2": ("7a54a8", "573685", "3d245f", "1d0f33"),
    "white2": ("ffffff", "eef1f6", "bcc3d0", "5c6374"),
    "red2": ("ff6a5a", "d8322c", "a01e22", "540a10"),
})


# ------------------------------------------------------------------------------- where her parts are (canvas rows)
def arm_mask(side, top=0, bottom=H):
    a = lb.arm_parts(**lb.ARM_POSES["A1b"][side])
    m = a["mask"] & ~a["hand"]
    if side == "R":
        m = mirror(m)
    return np.roll(m, SH, axis=0) & box(0, top, W, bottom)


def arms(top=0, bottom=H):
    return arm_mask("L", top, bottom) | arm_mask("R", top, bottom)


def P(*pts):
    """A polygon in canvas rows."""
    return poly(*pts)


def cloth_on_arms(cv, mat, top, bottom):
    """A sleeve, bracer or glove: the arm between two canvas rows."""
    for side in "LR":
        m = arm_mask(side, top, bottom)
        cv.paint(m, mat, rim=1)


def legwear(cv, mat, top, bottom, only=None):
    """Trousers, stockings: the skin of her hips and legs repainted as cloth, tone for tone. Arms and hands stay."""
    region = box(19, top, 52, bottom) & ~grow(grow(arms()))
    region &= ~(box(46, 104, W, H) & ~box(0, 0, 49, H))      # the tail, out to the right
    lo.retint(cv.px, region, mat, only)
    cv.px[region & lo.is_mat(cv.px, "cream")] = col(mat, 1)  # the cream belly inside the waistband


def nails():
    m = np.zeros((H, W), bool)
    for dx, flip in ((-2.0, False), (-2.0, True)):
        for tx in (25.3 + dx, 29.5 + dx, 33.7 + dx):
            n = ell(tx - 1.5, 106.9 + SH, tx + 1.5, 110.4 + SH)
            m |= mirror(n) if flip else n
    return m


def boots(cv, mat, top=113, cuff=None, straps=None, plate=None, sole=None):
    """Open-toed digitigrade boots: the shaft covers the shin from `top`, bulges over the hock and ends across the instep,
    so her own toes and claws stick out of the front; a strap of sole runs behind them."""
    for flip in (False, True):
        side = mirror if flip else (lambda a: a)
        shaft = poly((23.5, top), (31.5, top), (30.4, 115.5), (31.6, 116.5), (23.4, 116.5), (24.6, 114.5))
        foot = poly((23.4, 116), (31.6, 116), (33.2, 118), (33.4, 119.2), (21.6, 119.2), (21.8, 118))
        m = side(shaft | foot)
        cv.paint(m, mat, rim=1)
        cv.px[side(line([(24, 116), (27.5, 117.4), (31, 116)]))] = col(mat, 3)       # the instep's crease
        if plate:
            cv.paint(side(poly((24.5, top), (30.5, top), (29.6, 115), (27.5, 117), (25.4, 115))), plate, rim=1)
        if straps:
            for y in (top + 3, 116):
                cv.px[side(box(24, y, 31, y)) & m] = col(straps, 1)
                cv.px[side(box(27, y, 28, y)) & m] = col(straps, 0)
        if cuff:
            cv.paint(side(rect(22.8, top - 1, 32.2, top + 1.6)), cuff, rim=1)
        cv.px[side(box(21, 119, 34, 119)) & m] = col(sole or mat, 2 if sole is None else 1)


def sleeves(cv, mat, hem):
    """Short sleeves that follow her shoulders and arms: the skin there repainted as cloth, with a hem."""
    region = grow(arms(58, hem)) | (ell(21, 59, 30, 68) | ell(41, 59, 50, 68))
    lo.retint(cv.px, region & box(0, 58, W, hem), mat)
    cv.px[grow(arms(hem - 1, hem)) & box(0, hem - 1, W, hem)] = col(mat, 3)


# ------------------------------------------------------------------------------- A. nods
def straw_hat(cv, head):
    """Pulled down to just above her lashes: the crown is as wide and as round as the top of her skull, over her horns."""
    cv.paint(ell(16.5, 33, 54.5, 37.6), "straw")
    crown = ell(24.5, 27, 46.5, 44) & box(0, 0, W, 35)
    cv.paint(crown, "straw")
    cv.paint(crown & box(0, 33, W, 35), "red2", outline=False, rim=1)
    for x, y in ((29, 30), (35, 29), (40, 30), (20, 35), (50, 35), (27, 36), (43, 36)):
        put(cv, [(x, y), (x + 1, y)], "straw", 2)
    cv.px[line([(19, 36), (28, 37), (43, 37), (52, 36)])] = col("straw", 0)


def spike(cv, pts, mat):
    cv.paint(poly(*pts), mat, rim=1)


def lock(cv, root, tip, width, bend=0.0, streak=True, mat="gold"):
    """One flame-shaped lock: broad at the root, swelling a little, ending in a point. bend pushes its middle sideways
    (pixels, to the right as seen from root to tip). A pale streak runs along one side."""
    r, t = np.array(root, float), np.array(tip, float)
    d = t - r
    n = np.array((-d[1], d[0])) / (np.hypot(*d) or 1.0)
    u = np.linspace(0, 1, 14)
    mid = [r + d * v + n * bend * 4 * v * (1 - v) for v in u]
    half = [width / 2 * (1 - v ** 1.7) * (1 + 0.5 * v * (1 - v)) for v in u]
    left = [tuple(m + n * h) for m, h in zip(mid, half)]
    right = [tuple(m - n * h) for m, h in zip(mid, half)]
    mask = poly(*(left + right[::-1]))
    cv.paint(mask, mat, rim=1)
    edge = [tuple(m + n * h * 0.45) for m, h in zip(mid, half)]
    cv.px[poly(*(edge + left[::-1])) & mask & ~grow(~mask)] = col(mat, 2)         # a warm edge down one side
    if streak and width >= 6:
        cv.px[line([tuple(mid[i] - n * half[i] * 0.4) for i in range(3, 11)]) & mask & ~grow(~mask)] = col(mat, 0)


def golden_spikes(cv, head):
    """One great spike made of long locks: wide at her forehead, closing to a single point. The longest lock is at the
    back in the middle; each pair painted after it is shorter and lies over its lower part, so the tips step down both
    sides of the cone. Curled bangs over the forehead. It lies over her horns, which are swept back."""
    cv.paint(poly((25, 37), (20, 31), (24, 22), (30, 14), (36, 6), (42, 14), (48, 22), (51, 31), (46, 37)), "gold")
    lock(cv, (35.5, 30), (36, 0), 16, 0)                           # the peak
    for root, tip, w, bend in (                                    # pairs, from high to low
            ((32, 33), (27, 7), 13, -2.5), ((39, 33), (45, 8), 13, 2.5),
            ((31, 35), (20, 16), 13, -3.5), ((40, 35), (52, 17), 13, 3.5),
            ((30, 37), (15, 28), 11, -3.5), ((41, 37), (57, 29), 11, 3.5),
            ((34, 37), (30, 16), 11, -2), ((38, 37), (42, 18), 11, 2),
            ((28, 38), (18, 39), 6, 2), ((43, 38), (54, 39), 6, -2)):
        lock(cv, root, tip, w, bend)
    for root, tip, w, bend in (                                    # bangs
            ((31, 33), (24.5, 45), 7, 3), ((41, 33), (46, 43), 6, -3), ((36, 29), (33.5, 41), 8, 2.5)):
        lock(cv, root, tip, w, bend, streak=False)


def yellow_spikes(cv, head):
    """Not symmetrical: from a parting right of the middle everything sweeps to the viewer's left, long spikes up and
    out that way, short ones on the other side; the bangs fall across, and a strand hangs by each cheek."""
    close = lambda pts: [(35.5 + (x - 35.5) * 0.78, y if y >= 36 else 36 + (y - 36) * 0.84) for x, y in pts]     # in to her head
    edge = [(24, 52), (22.5, 44), (18, 47), (20.5, 40), (11, 40), (20, 34),       # left strand and low spikes
            (8, 26), (22, 28), (12, 14), (28, 23),                                  # the two long sweeping spikes
            (24, 11), (35, 21), (38, 15), (40, 24), (47, 21), (45, 28),             # the crest and the short ones
            (54, 29), (47.5, 34), (55, 42), (47, 40), (48, 51), (45, 44),           # right side and right strand
            (43, 37), (45, 44), (41, 37), (39.5, 33), (38, 38), (35.5, 44),         # bangs, from the parting
            (34.5, 37), (30, 39), (27, 46), (27, 40), (26, 45)]
    m = poly(*close(edge))
    cv.paint(m, "yellow", shade=False)
    inner = m & ~grow(~m)
    strands = [((39, 30), (34, 19), (24, 11)), ((38, 31), (27, 19), (12, 14)), ((37, 33), (23, 24), (8, 26)),
               ((35, 35), (22, 32), (11, 40)), ((31, 37), (23, 39), (18, 47)), ((27, 37), (23, 44), (24, 52)),
               ((40, 30), (38, 21), (38, 15)), ((41, 31), (44, 25), (47, 21)), ((41, 32), (48, 29), (54, 29)),
               ((42, 34), (50, 35), (55, 42)), ((44, 36), (47, 43), (48, 51)),
               ((40, 31), (31, 33), (27, 46)), ((40, 32), (37, 36), (35.5, 44)), ((40, 32), (42, 36), (45, 44))]
    for root, ctrl, tip in strands:                  # each strand: a shaded line with the light just above it
        u = np.linspace(0, 1, 24)
        pts = [tuple(np.array(root) * (1 - v) ** 2 + np.array(ctrl) * 2 * v * (1 - v) + np.array(tip) * v ** 2) for v in u]
        pts = close(pts)
        cv.px[line(pts) & inner] = col("yellow", 2)
        cv.px[line([(x + 1, y + 1) for x, y in pts[6:]]) & inner] = col("yellow", 2)
        cv.px[line([(x - 1, y - 1) for x, y in pts[4:18]]) & inner] = col("yellow", 0)
    cv.px[line([(40, 25), (40, 31)]) & inner] = col("yellow", 3)                    # the parting


def mane_back(cv):
    """The long mane behind her: a solid fall of hair with long locks over it."""
    cv.paint(poly((28, 32), (43, 32), (52, 42), (55, 60), (56, 80), (48, 88), (35.5, 80), (23, 88), (15, 80), (16, 60), (19, 42)), "gold")
    for side in (1, -1):
        for root, tip, w, bend in (((28, 36), (8, 66), 12, -5), ((27, 44), (12, 90), 13, -4), ((29, 52), (16, 104), 12, -3),
                                   ((31, 56), (27, 98), 10, -1)):
            flip = (lambda pt: pt) if side == 1 else (lambda pt: (71 - pt[0], pt[1]))
            lock(cv, flip(root), flip(tip), w, bend * side)


def golden_mane(cv, head):
    """The longest form: the same crown, swept higher and further back, and locks falling past her shoulders."""
    golden_spikes(cv, head)
    for root, tip, w, bend in (((27, 36), (20, 62), 7, 3), ((44, 36), (51, 62), 7, -3)):
        lock(cv, root, tip, w, bend)


# ------------------------------------------------------------------------------- B. modern
def tee_top(cv, body):
    m = poly((27, 59), (32, 57.5), (35.5, 60), (39, 57.5), (44, 59), (47.5, 64), (46.5, 73), (43.5, 79), (44.5, 84), (26.5, 84),
             (27.5, 79), (24.5, 73), (23.5, 64))
    cv.paint(m, "tee")
    sleeves(cv, "tee", 72)
    cv.px[line([(32, 58), (35.5, 60.5), (39, 58)])] = col("tee", 0)
    # a made-up band: a horned skull over a bolt
    skull = ell(32, 64, 39, 70) | rect(34, 69, 37, 72)
    cv.paint(skull, "white2", outline=False, shade=False)
    put(cv, [(31, 63), (31, 64), (30, 62), (40, 63), (40, 64), (41, 62)], "white2", 1)
    put(cv, [(33, 66), (34, 66), (37, 66), (38, 66), (35, 68), (36, 68), (35, 71), (36, 72)], "tee", 3)
    cv.px[line([(29, 74), (33, 76), (32, 77), (37, 75), (36, 77), (42, 74)])] = col("red2", 0)


def jean_shorts(cv, body):
    legwear(cv, "denim", 86, 103)
    m = poly((25.5, 83), (45.5, 83), (50.5, 92), (50.5, 102), (38, 102), (35.5, 96), (33, 102), (20.5, 102), (20.5, 92))
    cv.paint(m, "denim")
    for x in (21, 23, 26, 28, 31, 39, 42, 44, 47, 49):
        put(cv, [(x, 102), (x, 103)], "denim", 0)
    for x0, y0 in ((24, 94), (42, 97)):                      # rips
        cv.px[line([(x0, y0), (x0 + 4, y0)])] = col("red", 1)
        put(cv, [(x0 + 1, y0 + 1), (x0 + 3, y0 - 1)], "white2", 1)
    cv.paint(rect(25.5, 82.5, 45.5, 85), "tee", rim=1)        # studded belt
    for x in range(27, 46, 3):
        put(cv, [(x, 83)], "steel", 0)
    cv.px[line([(35.5, 86), (35.5, 94)])] = col("denim", 3)


def wristbands(cv, mat, stud="steel"):
    cloth_on_arms(cv, mat, 77, 82)
    if stud:
        for x, y in ((18, 79), (20, 79), (51, 79), (53, 79)):
            if cv.px[y, x, 3]:
                put(cv, [(x, y)], stud, 0)


def choker(cv, mat="tee", gem="steel"):
    cv.paint(rect(32, 57, 39, 58.4), mat, shade=False)
    put(cv, [(35, 59), (36, 59)], gem, 0)


def goth_top(cv, body):
    """A boned corset that ends in a point above her waist, so a strip of belly shows under it: its own piece."""
    m = poly((24.5, 66), (31, 64), (35.5, 68), (40, 64), (46.5, 66), (44.5, 73), (43, 78), (35.5, 82), (28, 78), (26.5, 73))
    cv.paint(m, "tee")
    for y in range(70, 78, 3):                               # lacing
        cv.px[line([(33, y), (38, y + 2)])] = col("plum", 1)
        cv.px[line([(38, y), (33, y + 2)])] = col("plum", 1)
    for x0, x1 in ((28, 30), (43, 41)):                      # bones
        cv.px[line([(x0, 67), (x1, 78)])] = col("tee", 0)
    cv.px[line([(25, 66), (31, 64), (35.5, 68), (40, 64), (46, 66)])] = col("plum", 1)
    cv.px[line([(28, 77), (35.5, 81), (43, 77)])] = col("plum", 1)
    cv.px[line([(29, 65), (33, 58)])] = col("tee", 3)
    cv.px[line([(42, 65), (38, 58)])] = col("tee", 3)


def goth_skirt(cv, body):
    """Sits on her hips, under the corset: its own studded belt and a ragged hem."""
    m = poly((25, 87), (46, 87), (53, 101), (48, 99), (45, 105), (40, 101), (35.5, 107), (31, 101), (26, 105), (23, 99), (18, 101))
    cv.paint(m, "tee")
    for x0, x1 in ((28, 24), (35, 35), (42, 46)):
        cv.px[line([(x0, 91), (x1, 101)])] = col("tee", 0)
    cv.px[line([(19, 100), (23, 97), (26, 103), (31, 99), (35.5, 105), (40, 99), (45, 103), (48, 97), (52, 100)])] = col("plum", 1)
    cv.paint(poly((25, 86), (35.5, 87.5), (46, 86), (46.3, 89), (35.5, 90.5), (24.7, 89)), "plum", rim=1)
    for x in range(27, 45, 4):
        put(cv, [(x, 88 + (30 < x < 41))], "steel", 0)


def goth_extra(cv, body):
    net = lambda x, y: (x + y) % 3 == 0 or (x - y) % 3 == 0
    legwear(cv, "tee", 101, 116, only=net)
    path = lb.cubic(*lb.TAILS["T2"], n=80)                    # fishnet round her tail too
    tail = np.roll(lb.smooth_tube(path, 6.4, 1.4), SH, axis=0) & box(49, 0, W, H)
    lo.retint(cv.px, tail, "tee", only=net)
    yy, xx = np.mgrid[0:H, 0:W]
    cv.px[tail & lo.is_mat(cv.px, "cream") & (((xx + yy) % 3 == 0) | ((xx - yy) % 3 == 0))] = col("tee", 2)
    boots(cv, "tee", top=112, straps="steel", sole="plum")
    for side in "LR":
        lo.retint(cv.px, arm_mask(side, 70, 84), "tee", only=lambda x, y: (x + y) % 3 == 0)
    choker(cv)


def goth_head(cv, head):
    for x0, x1 in ((28, 34), (37, 43)):                      # dark lids
        for x in range(x0, x1 + 1):
            if (head.px[38, x, :3] == head.px[36, 36, :3]).all() or head.px[38, x, 3]:
                put(cv, [(x, 38)], "plum2", 2)


def cottage_top(cv, body):
    cloth_on_arms(cv, "cream2", 66, 80)
    cv.paint(ell(18.5, 58.5, 29, 69) | ell(42, 58.5, 52.5, 69), "cream2", rim=2)     # puffed sleeves
    m = poly((25.5, 62), (31, 60), (35.5, 65), (40, 60), (45.5, 62), (45.5, 72), (43, 80), (44.5, 84), (26.5, 84), (28, 80), (25.5, 72))
    cv.paint(m, "cream2")
    cv.paint(poly((27.5, 71), (43.5, 71), (42, 79), (44.5, 84), (26.5, 84), (29, 79)), "sage")        # bodice
    for y in range(72, 83, 3):
        put(cv, [(34, y), (37, y), (35, y + 1), (36, y + 1)], "cream2", 1)
    cv.px[line([(29, 72), (30, 60)], 2)] = col("sage", 1)
    cv.px[line([(42, 72), (41, 60)], 2)] = col("sage", 1)


def cottage_skirt(cv, body):
    m = poly((26, 83), (45, 83), (52, 96), (55, 108), (16, 108), (19, 96))
    cv.paint(m, "sage")
    for x0, x1 in ((28, 21), (43, 50)):
        cv.px[line([(x0, 87), (x1, 106)])] = col("sage", 2)
    apron = poly((29, 84), (42, 84), (45, 103), (26, 103))
    cv.paint(apron, "cream2")
    cv.paint(rect(31, 91, 36, 96), "cream2", rim=1)
    lo.small_flower(cv, 33, 93, "pink")
    cv.paint(rect(26, 82.5, 45, 84.6), "rose", rim=1)
    cv.px[m & box(0, 106, W, 107)] = col("cream2", 1)


def cottage_head(cv, head):
    m = poly((25, 37.5), (25.5, 33), (30, 29.5), (36, 28.5), (42, 30), (45.5, 33), (46.5, 37.5), (41, 35.5), (35.5, 35), (30, 35.5))
    cv.paint(m, "cream2")                                    # a kerchief tied over her horns
    for x, y in ((29, 32), (35, 31), (41, 33), (33, 34), (38, 30)):
        put(cv, [(x, y)], "rose", 1)
    cv.paint(poly((45, 37), (51, 41), (48, 45), (45.5, 40)), "cream2", rim=1)
    lo.flower(cv, 26, 37, "pink")


def sport_top(cv, body):
    m = poly((27, 60), (31, 58), (35.5, 64), (40, 58), (44, 60), (46.5, 68), (45, 77), (26, 77), (24.5, 68))
    cv.paint(m, "white2")
    cv.paint(m & box(0, 72, W, 77), "coral", outline=False, rim=1)
    cv.px[line([(28, 63), (27, 71)])] = col("coral", 1)
    cv.px[line([(43, 63), (44, 71)])] = col("coral", 1)


def sport_shorts(cv, body):
    m = poly((25.5, 83), (45.5, 83), (50, 90), (50.5, 99), (38, 100), (35.5, 94), (33, 100), (20.5, 99), (21, 90))
    cv.paint(m, "navy")
    cv.px[line([(22.5, 89), (22, 98)])] = col("white2", 1)
    cv.px[line([(48.5, 89), (49, 98)])] = col("white2", 1)
    cv.paint(rect(25.5, 82.5, 45.5, 85), "coral", rim=1)
    put(cv, [(34, 86), (33, 87), (33, 88), (37, 86), (38, 87), (38, 88)], "white2", 1)


def sport_extra(cv, body):
    wristbands(cv, "coral", stud=None)
    boots(cv, "white2", top=117, straps="coral", sole="coral")


def sport_cap(cv, head):
    """A baseball cap seen from the front: a round crown and, under it, one solid visor that curves down to its ends."""
    dome = ell(26, 26.5, 45, 42) & box(0, 0, W, 34)
    cv.paint(dome, "coral")
    cv.paint(dome & poly((31, 34), (32, 28), (39, 28), (40, 34)), "white2", outline=False, rim=1)
    put(cv, [(35, 27), (36, 27)], "navy", 1)
    put(cv, [(34, 30), (35, 31), (36, 31), (37, 30)], "coral", 1)
    bill = poly((28.5, 33), (32, 32.4), (39, 32.4), (42.5, 33), (45, 36), (44.5, 38.2), (40.5, 37.4), (35.5, 37), (30.5, 37.4),
                (26.5, 38.2), (26, 36))                                          # no wider than her head up there
    cv.paint(bill, "navy")
    cv.px[bill & box(0, 36, W, 38) & ~grow(~bill)] = col("navy", 2)              # its shaded underside
    put(cv, [(25, 35), (46, 35)], "navy", 3)                                     # where it joins the crown


# ------------------------------------------------------------------------------- C. adventure
def ranger_top(cv, body):
    m = poly((26, 60), (31, 57.5), (35.5, 63), (40, 57.5), (45, 60), (47, 68), (43.5, 78), (47, 92), (24, 92), (27.5, 78), (24, 68))
    cv.paint(m, "tunic")
    sleeves(cv, "tunic", 74)
    for y in (64, 67, 70):                                   # laced neck
        put(cv, [(34, y), (37, y), (35, y + 1), (36, y + 1)], "cloth", 0)
    cv.px[line([(35.5, 80), (35.5, 91)])] = col("tunic", 3)
    cv.px[line([(24.5, 90), (46.5, 90)])] = col("brass", 1)


def ranger_bottom(cv, body):
    cv.paint(rect(25.5, 79, 45.5, 83.5), "boot", rim=1)
    cv.paint(rect(33.5, 78.5, 37.5, 84), "brass", rim=1)
    put(cv, [(35, 81), (36, 81)], "boot", 3)
    cv.paint(poly((43, 83), (49, 83), (50, 91), (43.5, 91)), "boot", rim=1)     # belt pocket
    put(cv, [(46, 86)], "brass", 0)


def ranger_extra(cv, body):
    cloth_on_arms(cv, "boot", 73, 83)
    for x, y in ((19, 75), (19, 78), (52, 75), (52, 78)):
        put(cv, [(x, y), (x + 1, y)], "brass", 1)
    cv.px[line([(27, 61), (43, 78)], 2)] = col("boot", 1)      # quiver strap
    boots(cv, "boot", top=110, cuff="cloth", straps="brass")


def ranger_legs(cv):
    legwear(cv, "cloth", 90, 119)


def ranger_head(cv, head):
    cv.paint(poly((25.5, 35), (35.5, 33.8), (45.5, 35), (45.5, 37), (35.5, 36), (25.5, 37)), "boot", rim=1)
    cv.paint(ell(34, 33.5, 37, 36.6), "brass", rim=1)
    cv.paint(poly((45, 35), (53, 24), (56, 23), (54, 30), (47, 37)), "tunic", rim=1)     # feather
    cv.px[line([(46, 35), (54, 25)])] = col("cream2", 1)


def quiver_back(cv):
    cv.paint(poly((50, 48), (57, 51), (46, 78), (40, 75)), "boot")
    for x, y in ((52, 41), (56, 43), (59, 46)):
        cv.px[line([(x - 2, y + 7), (x, y)])] = col("cloth", 1)
        cv.paint(poly((x - 2, y + 1), (x, y - 3), (x + 2, y + 1)), "red2", rim=1)


def war_top(cv, body):
    m = poly((25.5, 60), (31, 58), (35.5, 61), (40, 58), (45.5, 60), (47.5, 68), (43.5, 77), (27.5, 77), (23.5, 68))
    cv.paint(m, "steel")
    cv.px[line([(35.5, 61), (35.5, 76)])] = col("steel", 2)
    cv.px[line([(26, 71), (31, 73), (35.5, 71), (40, 73), (45, 71)])] = col("steel", 3)
    cv.px[line([(26, 60), (31, 58.5), (35.5, 61.5), (40, 58.5), (45, 60)])] = col("brass", 1)
    cv.paint(ell(33.5, 63.5, 37.5, 68), "red2", rim=1)
    cv.paint(poly((28, 77), (43, 77), (44.5, 83), (26.5, 83)), "boot", rim=1)     # leather at the waist, she can bend


def war_bottom(cv, body):
    cv.paint(rect(25.5, 82, 45.5, 85.5), "brass", rim=1)
    cv.paint(poly((31.5, 85), (39.5, 85), (40, 99), (35.5, 104), (31, 99)), "red2")
    cv.px[line([(31.5, 98), (35.5, 102.5), (39.5, 98)])] = col("brass", 1)
    for side in (lambda m: m, mirror):                       # plates over the hips
        cv.paint(side(poly((22, 85), (30, 85), (30, 95), (25, 99), (19.5, 95))), "steel")
        cv.paint(side(line([(20.5, 91), (29.5, 91)])), "steel", outline=False, shade=False)
        cv.px[side(line([(20.5, 91), (29.5, 91)]))] = col("steel", 3)


def war_extra(cv, body):
    legwear(cv, "tee", 99, 114)
    cloth_on_arms(cv, "steel", 73, 84)
    cv.px[arms(78, 79)] = col("brass", 1)
    for side in (lambda m: m, mirror):                       # shoulder pads: two plates and a point
        cv.paint(side(poly((17, 66), (19, 59), (25, 55.5), (31, 58), (30, 66), (24, 69))), "steel")
        cv.paint(side(poly((19, 58), (16, 51), (23, 56))), "steel", rim=1)
        cv.px[side(line([(18, 65), (24, 67), (29.5, 64)]))] = col("brass", 1)
        cv.px[side(line([(19, 61), (24, 63), (30, 60)]))] = col("steel", 3)
    boots(cv, "boot", top=109, cuff="brass", plate="steel")


def tail_armor(cv):
    """Overlapping plates along the top of her tail, each held by a leather strap round the bare underside."""
    path = lb.cubic(*lb.TAILS["T2"], n=80)
    tail = np.roll(lb.smooth_tube(path, 6.4, 1.4), SH, axis=0) & box(50, 0, W, H) & (cv.px[..., 3] > 0)
    pts = np.array(path, float) + (0, SH)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.stack((xx + 0.5, yy + 0.5), -1)[:, :, None, :] - pts[None, None]
    near = (d ** 2).sum(-1).argmin(-1)                        # how far along the tail each pixel is
    tang = np.gradient(pts, axis=0)
    norm = np.stack((tang[:, 1], -tang[:, 0]), -1) / np.hypot(*tang.T)[:, None]
    norm[norm[:, 1] > 0] *= -1                                # toward the top of the tail
    up = (np.take_along_axis(d, near[..., None, None].repeat(2, -1), 2)[:, :, 0] * norm[near]).sum(-1)
    idx = np.unique(near[tail])
    joints = np.linspace(idx.min(), idx.max() + 1, 5).astype(int)
    for a, b in zip(joints[-2::-1], joints[:0:-1]):           # from the tip up, so each plate laps over the next
        seg = tail & (near >= a) & (near < b + 2)
        cv.paint(seg & (up > 0.2), "steel")
        cv.px[seg & (up > 0.2) & (near >= b - 1)] = col("brass", 1)
        mid = (a + b) // 2
        strap = tail & (abs(near - mid) <= 3) & (up <= 0.2)
        cv.px[strap] = col("boot", 1)
        cv.px[strap & (abs(near - mid) == 3)] = col("boot", 3)
        cv.px[strap & (near == mid) & (up > -0.9)] = col("brass", 0)          # its buckle, just under the plate


def war_head(cv, head):
    """Open helm: a low dome over her horns, a brow plate above the eyes, a guard down each cheek."""
    dome = poly((25, 37), (25.5, 32), (30, 29), (35.5, 27.5), (41, 29), (45.5, 32), (46, 37))
    cv.paint(dome, "steel")
    cv.paint(poly((34, 25), (37, 25), (38, 35), (33, 35)), "red2", rim=1)        # crest
    cv.paint(poly((24.5, 35), (46.5, 35), (46.5, 37.4), (37.5, 37), (35.5, 39.5), (33.5, 37), (24.5, 37.4)), "brass", rim=1)
    for side in (lambda m: m, mirror):
        cv.paint(side(poly((24, 36), (27.5, 37), (27, 45), (29, 52), (25, 50), (22.5, 43))), "steel", rim=1)
        cv.paint(side(poly((23, 39), (13, 30), (22, 43))), "brass", rim=1)       # little wing


def mage_top(cv, body):
    m = poly((25.5, 60), (31, 58), (35.5, 68), (40, 58), (45.5, 60), (47, 69), (43.5, 79), (45, 84), (26, 84), (27.5, 79), (24, 69))
    cv.paint(m, "plum")
    cv.px[line([(31, 58), (35.5, 68), (40, 58)])] = col("brass", 1)
    cv.px[line([(30, 59), (35.5, 70), (41, 59)])] = col("brass", 2)
    cv.paint(rect(26, 79, 45, 84.5), "plum2", rim=1)          # sash
    cv.paint(ell(33.5, 79, 37.5, 84), "gem", rim=1)


def mage_bottom(cv, body):
    m = poly((26, 84), (45, 84), (51, 100), (55, 117), (16, 117), (20, 100))
    cv.paint(m, "plum")
    cv.paint(poly((32.5, 85), (38.5, 85), (41, 116), (30, 116)), "plum2", outline=False, rim=1)
    for x0, x1 in ((27, 21), (44, 50)):
        cv.px[line([(x0, 90), (x1, 114)])] = col("plum", 2)
    cv.px[line([(32.5, 85), (30, 116)])] = col("brass", 1)
    cv.px[line([(38.5, 85), (41, 116)])] = col("brass", 1)
    cv.px[m & box(0, 114, W, 115)] = col("brass", 1)
    for x, y in ((21, 108), (49, 106), (25, 98), (46, 95)):   # little stars
        put(cv, [(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], "butter", 1)


def mage_extra(cv, body):
    for side in (lambda m: m, mirror):                        # wide sleeves that open at the wrist
        cv.paint(side(poly((21, 61), (28, 60), (26, 68), (23, 74), (23.5, 83), (13, 82), (15.5, 70))), "plum")
        cv.px[side(line([(14, 80), (23, 81)]))] = col("brass", 1)
    cv.paint(poly((24, 57), (33, 58), (35.5, 63), (38, 58), (47, 57), (50, 64), (40, 63), (35.5, 67), (31, 63), (21, 64)), "plum2", rim=1)
    cv.paint(ell(34, 61.5, 37, 65), "gem", rim=1)


def mage_hat_back(cv):
    lo.hood("plum", peak=True)[0](cv)


def mage_head(cv, head):
    hood_over = lo.hood("plum", peak=True)[1]
    hood_over(cv)
    cv.px[line([(27.5, 39), (31, 36.5), (35.5, 36), (40, 36.5), (43.5, 39)])] = col("brass", 1)
    cv.paint(ell(34, 33, 37, 36.5), "gem", rim=1)


# ------------------------------------------------------------------------------- the sets
def S(name, title, top=None, bottom=None, legs=None, extra=None, back=None, head=None, tail=None):
    return dict(name=name, title=title, top=top, bottom=bottom, legs=legs, extra=extra, back=back, head=head, tail=tail)


SHEETS = {
    "a_nods": [
        S("own", "her own (to compare)"),
        S("straw_hat", "straw hat", head=straw_hat),
        S("yellow_spikes", "yellow spikes", head=yellow_spikes),
        S("super_spikes", "golden spikes", head=golden_spikes),
        S("super_mane", "golden mane", back=mane_back, head=golden_mane),
    ],
    "b_modern": [
        S("metalhead", "metalhead", top=tee_top, bottom=jean_shorts, extra=lambda cv, b: (wristbands(cv, "tee"), choker(cv))),
        S("goth", "goth", top=goth_top, bottom=goth_skirt, extra=goth_extra, head=goth_head),
        S("cottage", "cottage core", top=cottage_top, bottom=cottage_skirt, head=cottage_head),
        S("sporty", "sporty", top=sport_top, bottom=sport_shorts, extra=sport_extra, head=sport_cap),
    ],
    "c_adventure": [
        S("ranger", "ranger", top=ranger_top, bottom=ranger_bottom, legs=ranger_legs, extra=ranger_extra, back=quiver_back,
          head=ranger_head),
        S("warrior", "warrior", top=war_top, bottom=war_bottom, extra=war_extra, head=war_head, tail=tail_armor),
        S("mage", "mage", top=mage_top, bottom=mage_bottom, extra=mage_extra, back=mage_hat_back, head=mage_head),
    ],
}


def render(s):
    own_top, own_bottom = s["top"] is None, s["bottom"] is None
    lily_wear.TOP, lily_wear.BOTTOM, lily_wear.POUCH = own_top, own_bottom, own_bottom
    try:
        body = lb.draw_body("L3", "P1", "A1b", "T2", "C3", -2.0, False)
    finally:
        lily_wear.TOP = lily_wear.BOTTOM = lily_wear.POUCH = True
    cv = Canvas()
    if s["back"]:
        s["back"](cv)
    cv.blit(body)
    if s["tail"]:
        s["tail"](cv)
    if s["legs"]:
        s["legs"](cv)
    for part in ("top", "bottom", "extra"):
        if s[part]:
            s[part](cv, body)
    head = lb.draw_head(lb.HEAD_SCALE, "E1", "I4")
    cv.blit(head)
    if s["head"]:
        s["head"](cv, head)
        eyes = (box(28, 38, 34, 46) | box(37, 38, 43, 46)) & (head.px[..., 3] > 0)      # her eyes are never covered
        cv.px[eyes] = head.px[eyes]
    return cv.image()


def sheet(out_dir, name, sets):
    S_, GAME, TOP = 5, 2, 0
    tw, th = W * S_ + W * GAME + 24, H * S_ + 40
    per_row = min(len(sets), 3)
    rows = (len(sets) + per_row - 1) // per_row
    img = Image.new("RGBA", (per_row * tw + 20, rows * th + 20), (58, 62, 74, 255))
    d = ImageDraw.Draw(img)
    font = lo.font(22)
    for i, s in enumerate(sets):
        im = render(s)
        im.save(os.path.join(out_dir, f"{s['name']}.png"))
        x, y = 10 + (i % per_row) * tw, 10 + (i // per_row) * th
        img.alpha_composite(im.resize((W * S_, H * S_), Image.NEAREST), (x, y))
        img.alpha_composite(im.resize((W * GAME, H * GAME), Image.NEAREST), (x + W * S_, y + H * S_ - H * GAME))
        d.text((x + 8, y + H * S_ + 6), s["title"], fill=(255, 226, 150, 255), font=font)
    path = os.path.join(out_dir, f"sheet_{name}.png")
    img.save(path)
    return path, img.size


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, sets in SHEETS.items():
        print(*sheet(out, name, sets))
