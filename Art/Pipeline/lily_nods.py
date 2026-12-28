"""The nod head pieces (straw hat, spiky yellow hair, golden hair in two lengths), in every view: front, side, the turning
heads and from behind. The front painters take canvas rows; the side ones the walk frame's head pixels (see lily_outfits).
Her horns are swept back, so hats and hair lie over them."""
import numpy as np

import lily_outfits as lo
from lily_pixels import MAT, Canvas, ell, grow, line, poly, rect
from lily_base2 import H, W

col, put, box = lo.col, lo.put, lo.box

MAT.update({   # (highlight, base, shade, line)
    "straw": ("ffeaa0", "eecb62", "c49a38", "6e521a"),
    "yellow": ("fff6c8", "f1d67a", "c29a44", "5e4416"),
    "sungold": ("fff6a8", "ffd730", "eda314", "8e560a"),
    "red2": ("ff6a5a", "d8322c", "a01e22", "540a10"),
})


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


TALL = [0.6]       # how much of their height the tips keep (less from behind: the climb carries her head higher)


def low(pt):
    """The tall tips of the golden hair, drawn in under the top of her animation frames."""
    x, y = pt
    return (x, y if y >= 34 else 34 - (34 - y) * TALL[0])


def lock(cv, root, tip, width, bend=0.0, streak=True, mat="sungold"):
    """One flame-shaped lock: broad at the root, swelling a little, ending in a point. bend pushes its middle sideways
    (pixels, to the right as seen from root to tip). A pale streak runs along one side."""
    r, t = np.array(low(root), float), np.array(low(tip), float)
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


def golden_spikes(cv, head, bangs=True):
    """One great spike made of long locks: wide at her forehead, closing to a single point. The longest lock is at the
    back in the middle; each pair painted after it is shorter and lies over its lower part, so the tips step down both
    sides of the cone. Curled bangs over the forehead. It lies over her horns, which are swept back."""
    cv.paint(poly(*map(low, ((25, 37), (20, 31), (24, 22), (30, 14), (36, 6), (42, 14), (48, 22), (51, 31), (46, 37)))), "sungold")
    lock(cv, (35.5, 30), (36, 0), 16, 0)                           # the peak
    for root, tip, w, bend in (                                    # pairs, from high to low
            ((32, 33), (27, 7), 13, -2.5), ((39, 33), (45, 8), 13, 2.5),
            ((31, 35), (20, 16), 13, -3.5), ((40, 35), (52, 17), 13, 3.5),
            ((30, 37), (15, 28), 11, -3.5), ((41, 37), (57, 29), 11, 3.5),
            ((34, 37), (30, 16), 11, -2), ((38, 37), (42, 18), 11, 2),
            ((28, 38), (18, 39), 6, 2), ((43, 38), (54, 39), 6, -2)):
        lock(cv, root, tip, w, bend)
    for root, tip, w, bend in (                                    # bangs
            ((31, 33), (24.5, 45), 7, 3), ((41, 33), (46, 43), 6, -3), ((36, 29), (33.5, 41), 8, 2.5)) if bangs else ():
        lock(cv, root, tip, w, bend, streak=False)


def yellow_spikes(cv, head, mid=0):
    """Not symmetrical: from a parting right of the middle everything sweeps to the viewer's left, long spikes up and
    out that way, short ones on the other side; the bangs fall across, and a strand hangs by each cheek. mid: columns the lock between her eyes is moved (a turned
    head has its eyes elsewhere)."""
    close = lambda pts: [(35.5 + (x - 35.5) * 0.78, y if y >= 36 else 36 + (y - 36) * 0.84) for x, y in pts]     # in to her head
    k = mid / 0.78
    edge = [(24, 52), (22.5, 44), (18, 47), (20.5, 40), (11, 40), (20, 34),       # left strand and low spikes
            (8, 26), (22, 28), (12, 14), (28, 23),                                  # the two long sweeping spikes
            (24, 11), (35, 21), (38, 15), (42, 22), (47, 21), (45, 28),             # the crest and the short ones
            (54, 29), (47.5, 34), (55, 42), (47, 40), (49, 51), (47.5, 43),
            (47, 37), (47.5, 43), (45.5, 37), (41, 36.5), (38 + k, 37),              # bangs: narrow locks, one down between
            (36 + k, 44), (34.5 + k, 37), (30, 36.5), (26, 37.5), (25, 43), (24.5, 38), (24.5, 45)]
    m = poly(*close(edge))
    cv.paint(m, "yellow", shade=False)
    inner = m & ~grow(~m)
    strands = [((39, 30), (34, 19), (24, 11)), ((38, 31), (27, 19), (12, 14)), ((37, 33), (23, 24), (8, 26)),
               ((35, 35), (22, 32), (11, 40)), ((31, 37), (23, 39), (18, 47)), ((27, 37), (23, 44), (24, 52)),
               ((40, 30), (38, 21), (38, 15)), ((41, 31), (44, 25), (47, 21)), ((41, 32), (48, 29), (54, 29)),
               ((42, 34), (50, 35), (55, 42)), ((44, 36), (47, 43), (48, 51)),
               ((40, 31), (31, 33), (27, 43)), ((40, 32), (37 + k, 35), (36 + k, 43)), ((40, 32), (43, 36), (45, 43))]
    for root, ctrl, tip in strands:                  # each strand: a shaded line with the light just above it
        u = np.linspace(0, 1, 24)
        pts = [tuple(np.array(root) * (1 - v) ** 2 + np.array(ctrl) * 2 * v * (1 - v) + np.array(tip) * v ** 2) for v in u]
        pts = close(pts)
        cv.px[line(pts) & inner] = col("yellow", 2)
        cv.px[line([(x + 1, y + 1) for x, y in pts[6:]]) & inner] = col("yellow", 2)
        cv.px[line([(x - 1, y - 1) for x, y in pts[4:18]]) & inner] = col("yellow", 0)


def mane_back(cv):
    """The long mane behind her: a solid fall of hair with long locks over it."""
    cv.paint(poly((28, 32), (43, 32), (52, 42), (55, 60), (56, 80), (48, 88), (35.5, 80), (23, 88), (15, 80), (16, 60), (19, 42)), "sungold")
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


# ------------------------------------------------------------------------------- in profile (she faces left)
def side_straw_hat(cv, info):
    """Set square on her skull, the brim over her brow in front and over the root of her horns behind."""
    t = Canvas()
    t.paint(ell(19.5, 35, 53.5, 40) & ~box(19, 39, 38, 41), "straw")
    crown = ell(27, 29.5, 47, 46) & box(0, 0, W, 37)
    t.paint(crown, "straw")
    t.paint(crown & box(0, 35, W, 37), "red2", outline=False, rim=1)
    for x, y in ((31, 32), (37, 31), (42, 33), (24, 37), (48, 37), (33, 38)):
        put(t, [(x, y), (x + 1, y)], "straw", 2)
    t.px[line([(22, 37), (30, 38), (44, 38), (51, 37)])] = col("straw", 0)
    t.px[:] = np.roll(t.px, -5, axis=1)             # forward, over the middle of her skull
    cv.blit(t)


def _strands(cv, m, mat, strands):
    inner = m & ~grow(~m)
    for root, ctrl, tip in strands:
        u = np.linspace(0, 1, 24)
        pts = [tuple(np.array(root) * (1 - v) ** 2 + np.array(ctrl) * 2 * v * (1 - v) + np.array(tip) * v ** 2) for v in u]
        cv.px[line(pts) & inner] = col(mat, 2)
        cv.px[line([(x, y + 1) for x, y in pts[6:]]) & inner] = col(mat, 2)
        cv.px[line([(x, y - 1) for x, y in pts[4:18]]) & inner] = col(mat, 0)


def side_yellow_spikes(cv, info):
    """The wild of it is in front: a crest reaching over her brow and locks hanging before her face. Behind, the hair runs
    together into one finely ragged tip, like the end of a coconut. Drawn large, then in toward her skull."""
    at = lambda p: (36 + (p[0] - 36) * 0.85, 40 + (p[1] - 40) * 0.85)
    crest = [(21, 37), (25, 33), (15, 30), (26, 29), (17, 19), (29, 24), (27, 17), (36, 22), (42, 17), (43, 24)]
    back = [(46, 25), (50, 28), (52, 31), (54, 32), (55, 35), (58, 37), (57, 38), (61, 41),                  # the tip
            (57, 42), (58, 44), (54, 44), (54, 46), (50, 46), (50, 49), (47, 48), (44, 49), (43, 45), (40, 40)]
    locks = [(40, 52), (36, 42), (35, 37), (31, 37), (29, 43), (28, 37), (25, 45), (25, 37)]                # before her face
    m = poly(*map(at, crest + back + locks))
    cv.paint(m, "yellow", shade=False)
    strands = (((36, 33), (27, 29), (15, 30)), ((37, 31), (27, 23), (17, 19)), ((38, 30), (33, 22), (27, 17)),
               ((39, 30), (40, 22), (42, 17)), ((34, 34), (27, 36), (25, 45)), ((38, 37), (38, 45), (40, 52)),
               ((39, 29), (51, 29), (60, 40)), ((38, 33), (49, 35), (59, 41)), ((39, 38), (48, 42), (59, 42)),
               ((40, 43), (46, 46), (56, 43)))
    _strands(cv, m, "yellow", [tuple(map(at, t)) for t in strands])


def side_golden_spikes(cv, info):
    """The great spike from the side: long locks from the crown, swept up and back, a curl over her brow."""
    cv.paint(poly(*map(low, ((27, 38), (30, 26), (42, 10), (50, 24), (54, 34), (48, 46), (41, 46), (37, 39)))), "sungold")
    lock(cv, (37, 35), (44, 3), 15, 3)
    for root, tip, w, bend in (((34, 37), (33, 13), 11, -3), ((40, 36), (54, 13), 12, 3), ((32, 38), (25, 23), 9, -3),
                               ((41, 38), (61, 25), 11, 3), ((37, 37), (43, 17), 11, 2), ((42, 40), (60, 39), 10, 2),
                               ((42, 42), (53, 53), 8, 2), ((39, 36), (50, 23), 10, 2)):
        lock(cv, root, tip, w, bend)
    for root, tip, w, bend in (((33, 37), (22, 39), 6, 3), ((36, 37), (27, 34), 6, 2), ((41, 40), (41, 52), 5, -1)):
        lock(cv, root, tip, w, bend, streak=False)


def side_mane_back(cv, info):
    """The long fall down her back; her near arm is in front of it."""
    cv.paint(poly((39, 34), (49, 36), (57, 46), (61, 60), (64, 77), (56, 70), (60, 94), (52, 82), (50, 96), (47, 74), (42, 54)),
             "sungold")
    for root, tip, w, bend in (((45, 40), (66, 69), 10, 5), ((45, 46), (64, 90), 11, 4), ((45, 52), (54, 102), 10, 3),
                               ((44, 56), (48, 86), 8, 1)):
        lock(cv, root, tip, w, bend)
    masks = getattr(info, "masks", None)
    if masks and "near_arm" in masks:                     # (the turning heads have none: the fall keeps clear by its shape)
        dx, dy = info.hd
        cv.px[np.roll(grow(masks["near_arm"]), (-dy, -dx), axis=(0, 1))] = 0


def side_golden_mane(cv, info):
    side_mane_back(cv, info)
    side_golden_spikes(cv, info)


# ------------------------------------------------------------------------------- the turning heads
def turn_yellow(clear=33):
    """The lock between her eyes falls where each turned head has the gap (the right turn is drawn mirrored)."""
    def at(mid):
        return lambda cv, head: yellow_spikes(cv, head, mid)
    heads = turn(yellow_spikes, side_yellow_spikes, clear)
    for name, left, right, dx in (("H20", -3, 2, 1), ("H2", -6, 5, 2)):
        heads[name] = (None, lo.pick(lo.from_front(at(left), dx, -1, clear=clear), lo.from_front(at(right), dx, -1, clear=clear)))
    return heads


def turn(front, side, clear=33):
    """{head: (behind, over)}: the front piece moved onto the slightly turned heads, the side one onto the far turned. Hair
    lies across her face as it is drawn: cutting it away round the eyes left loose ends of locks."""
    return {"H20": (None, lo.from_front(front, 1, -1, clear=clear)), "H2": (None, lo.from_front(front, 2, -1, clear=clear)),
            "H60": (None, lo.from_side(side, 4, -2, clear=clear))}


# ------------------------------------------------------------------------------- from behind
def back_straw_hat(cv, ctx):
    straw_hat(cv, None)


def back_yellow_spikes(cv, ctx):
    edge = [(24, 52), (22.5, 44), (18, 47), (20.5, 40), (11, 40), (20, 34), (8, 26), (22, 28), (12, 14), (28, 23), (24, 11),
            (35, 21), (38, 15), (42, 22), (47, 21), (45, 28), (54, 29), (47.5, 34), (55, 42), (47, 40), (48, 52), (43, 48),
            (41, 54), (38, 50), (35.5, 55), (32, 50), (29, 54), (27, 48)]
    edge = [(71 - x, y) for x, y in edge]                                   # seen from behind: the sweep goes the other way
    m = poly(*[(35.5 + (x - 35.5) * 0.78, y if y >= 36 else 36 + (y - 36) * 0.84) for x, y in edge])
    cv.paint(m, "yellow", shade=False)
    _strands(cv, m, "yellow", (((34, 34), (42, 24), (50, 22)), ((33, 36), (46, 28), (58, 30)), ((33, 40), (44, 38), (53, 41)),
                               ((33, 34), (34, 24), (40, 17)), ((33, 36), (28, 28), (25, 24)), ((33, 40), (25, 37), (20, 41)),
                               ((34, 40), (30, 48), (30, 52)), ((35, 40), (38, 48), (42, 51))))


def back_golden_spikes(cv, ctx):
    cv.paint(poly((25, 37), (27, 48), (31, 52), (35.5, 47), (40, 52), (44, 48), (46, 37)), "sungold")
    TALL[0] = 0.55
    try:
        golden_spikes(cv, None, bangs=False)
    finally:
        TALL[0] = 0.6
    for x in (31, 35, 39):                                                  # strands down to the nape
        cv.px[line([(x, 38), (x + (x - 35) // 4, 45)])] = col("sungold", 2)
        cv.px[line([(x + 1, 39), (x + 1 + (x - 35) // 4, 45)])] = col("sungold", 0)


def back_golden_mane(cv, ctx):
    mane_back(cv)
    back_golden_spikes(cv, ctx)
