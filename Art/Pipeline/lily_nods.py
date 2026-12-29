"""The nod head pieces (straw hat, spiky yellow hair, golden hair in two lengths), in every view: front, side, the turning
heads and from behind. The front painters take canvas rows; the side ones the walk frame's head pixels (see lily_outfits).
Her horns are swept back, so hats and hair lie over them."""
import os

import numpy as np
from PIL import Image

import lily_base2 as lb
import lily_heads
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
# the straw hat on the front head and on the 20, 35 and 60 degree heads, each drawn for its own head and approved pixel
# by pixel: (top left in head-piece pixels, rows); "x" = a bit of her head (a horn) that the hat takes away
_STRAW = {
    "front": ((19, 27), (
        "..............ooooooo..............",
        "...........ooohhhhhhmooo...........",
        ".........oohhhhhhhhhmmmsoo.........",
        "........ohhhhhmmmmssmmmssso........",
        "........ohhssmmmmmmmmmmssso........",
        "........ommmmmmmmmmmmmmssso........",
        ".......oLLLLLLLLLLLLRRRRRRR........",
        ".....oooRRRRRRRRRRRRDDDDDDDooo.....",
        ".oooohhhhhhhhhhhhhhhhhhhhhhhhhoooo.",
        "ohhhhmmmmmmmmmmmmmmmmmmmmmmmmmhhhho",
        "ommmmooooooooooooooooooooooooommmmo",
        ".oooo.........................oooo.",
    )),
    "H20": ((20, 27), (
        "..............ooooooo..............",
        "...........ooohhhhhhmooo...........",
        ".........oohhhhhhhhhmmmsoo.........",
        "........ohhhhhmmmmssmmmssso........",
        "........ohhssmmmmmmmmmmssso........",
        "........LLLLLLLLLmmmmmmmmso........",
        ".oooooooRRRRRRRRRLLLRRRRRRRxx......",
        "ohhhhhhhhhhhhhhhhRRRDDDDDDDoox.....",
        "ommmmmmmmmmmmmmmmhhhhhhhhhhhho.....",
        ".oooooooooooooooommmmmmmmmmmmhoooo.",
        ".................oooooooooooomhhhho",
        ".............................ommmmo",
        "..............................oooo.",
    )),
    "H2": ((20, 28), (
        "..............oooooo...............",
        "...........ooohhhhhhmooo...........",
        "........ooohhhhhhhhhmmmsoo.........",
        "........ohhhhhmmmmssmmmssso........",
        ".oo.....LLhssmmmmmmmmmmssso........",
        "ohhoooooRRLLLLLLLmmmmmmmsso........",
        "ommhhhhhhhRRRRRRRLLLRRRR...........",
        ".oommmmmmmhhhhhhhRRRDDDDRRRx.......",
        "...ooooooommmmmmmhhhhhhhDDDoooo....",
        "..........ooooooommmmmmmhhhhhhhooo.",
        ".................ooooooommmmmmmhhho",
        "........................ooooooommmo",
        "...............................ooo.",
    )),
    "H60": ((20, 28), (
        "..............oooo.................",
        "...........ooohhhhhhmooo...........",
        "........o.ohhhhhhhhhmmmsoo.........",
        "........oohhhhmmmmssmmmssso........",
        "ooooo...Lhhssmmmmmmmmmmssso........",
        "ohhhhoooRLLLLmmmmmmmmmmmsso........",
        ".mmmmhhhhRRRRLLLLmmmmmmmso.........",
        ".oooommmmhhhhRRRRLLLRRRRRRR........",
        ".....oooommmmhhhhRRRDRRRR..........",
        ".........oooommmmhhhhDDDDRR........",
        ".............oooommmmhhhhDDoo......",
        ".................oooommmmhhhhoooo..",
        ".....................oooommmmhhhho.",
        ".........................oooommmmho",
        ".............................oooomo",
        ".................................o.",
    )),
}


def _straw(cv, name):
    """The hat's pixels; returns the mask of what it takes off her head."""
    keys = {"o": ("straw", 3), "h": ("straw", 0), "m": ("straw", 1), "s": ("straw", 2),
            "L": ("red2", 0), "R": ("red2", 1), "D": ("red2", 2)}
    (x0, y0), rows = _STRAW[name]
    gone = np.zeros(cv.px.shape[:2], bool)
    horn = set()
    if lb.APPROVED and name != "front":
        horn = above_band(lily_heads.turn_horn(name, turn_href(name)), (x0, y0), rows)
        rows = [row.replace("x", ".") for row in rows]
        for x, y in horn:
            gone[y, x] = False
    for j, row in enumerate(rows):
        for i, k in enumerate(row):
            if k == "x":
                gone[y0 + j, x0 + i] = True
            elif k != "." and (x0 + i, y0 + j) not in horn:
                cv.px[y0 + j, x0 + i] = col(*keys[k])
    return gone


def straw_hat(cv, head):
    _straw(cv, "front")


def turn_straw_head(name):
    def go(cv, ctx):
        ctx.outside = _straw(cv, name)
        ctx.clear = 0                                   # only what the drawing itself marks
    return go


TALL = [0.6]       # how much of their height the tips keep (less from behind: the climb carries her head higher)


def low(pt):
    """The tall tips of the golden hair, drawn in under the top of her animation frames."""
    x, y = pt
    return swept((x, y if y >= 34 else 34 - (34 - y) * TALL[0]))


SWEEP = [0.0, 35.5]   # how far the locks being drawn are turned on toward the profile (below 0: the profile turned back
                      # toward us), and the column that is the middle of her head in that drawing


def swept(pt, lean=0.42):
    """Hair on its way round: drawn in on the face's side, fuller behind, the tall locks leaning back (lean)."""
    x, y = pt
    k, mid = SWEEP
    if not k:
        return pt
    dx = x - mid
    return (mid + dx * (1 - 0.3 * k if dx < 0 else 1 + 0.22 * k) + max(0.0, 36 - y) * lean * k, y + max(0.0, dx) * 0.12 * k)


def sweeping(k, draw, mid=35.5):
    def go(cv, ctx):
        SWEEP[:] = k, mid
        try:
            draw(cv, ctx)
        finally:
            SWEEP[:] = 0.0, 35.5
    return go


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
    had = np.zeros(mask.shape, bool)                        # golden hair already there: a lock lies on it with a soft
    if mat == "sungold":                                    # line, and only the outside of the whole head is dark
        for tone in (0, 1, 2):
            had |= (cv.px == np.array(col(mat, tone), np.uint8)).all(axis=-1)
    cv.paint(mask, mat, rim=1)
    cv.px[had & (cv.px == np.array(col(mat, 3), np.uint8)).all(axis=-1)] = col(mat, 2)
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
    close = lambda pts: [swept((35.5 + (x - 35.5) * 0.78, y if y >= 36 else 36 + (y - 36) * 0.84), 0.0) for x, y in pts]     # in to her head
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


def soften(t):
    """One head of golden hair: a dark line only round the outside, the parts inside it as soft as the strands."""
    outer = grow(grow(t.px[..., 3] == 0))
    harsh = (t.px == np.array(col("sungold", 3), np.uint8)).all(axis=-1)
    t.px[harsh & ~outer] = col("sungold", 2)


def mane_back(cv):
    t = Canvas()
    _fall(t)
    soften(t)
    cv.blit(t)


def _fall(cv):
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
def seated(side, drop=1, back=0):
    """A side view hat set on her skull: its front raised clear of her eye and its back let down round her head (she
    carries her skull high behind and low at the brow), with less hanging out past the back. drop: rows down;
    back: columns toward the back, for a hat whose crown was drawn over her forehead."""
    def go(cv, info):
        t = Canvas()
        side(t, info)
        src, out = t.px, Canvas()
        h, w = src.shape[:2]
        for x in range(w):
            sx = int(round(x if x <= 40 else 40 + (x - 40) / 0.7))
            if not 0 <= sx - back < w:
                continue
            d = int(round((sx - 37) * 0.3)) + drop
            for y in range(max(0, d), min(h, h + d)):
                out.px[y, x] = src[y - d, sx - back]
        cv.blit(out)
    return go


# her near horn in profile (head-piece pixels, column: top and bottom row): what a side view hat leaves open so that the
# horn shows through, as her own pixels
SIDE_HORN = {36: (36, 37), 37: (36, 37), 38: (36, 37), 39: (35, 38), 40: (35, 38), 41: (35, 39), 42: (35, 39), 43: (35, 39), 44: (35, 40), 45: (36, 39), 46: (36, 39), 47: (37, 38), 48: (38, 38)}
SIDE_HORN_PIXELS = {(x, y) for x, (a, b) in SIDE_HORN.items() for y in range(a, b + 1)}
if lb.APPROVED:
    SIDE_HORN_PIXELS = lily_heads.side_horn(lo.SIDE_HEAD0)


def turn_href(head):
    """The column of the head's middle that the pieces of a turned head were drawn at (lily_outfits.head_shift)."""
    import math
    import lily_tq as tq
    import lily_tq_head as th
    return tq.AXIS - 5.0 * math.sin(math.radians(th.PATCH_TURN[head]))


def above_band(horn, origin, rows):
    """Of the horn's pixels, the ones her horn keeps: what is above the band in that column, so the band runs unbroken
    under it."""
    x0, y0 = origin
    band = {}
    for j, row in enumerate(rows):
        for i, k in enumerate(row):
            if k in "LRD":
                band.setdefault(x0 + i, y0 + j)
    return {(x, y) for x, y in horn if y < band.get(x, max(band.values()))}


def pixels(cv, origin, rows, keys, horn=True):
    open_ = above_band(SIDE_HORN_PIXELS, origin, rows) if horn and keys is _STRAW_KEYS else SIDE_HORN_PIXELS
    """A piece drawn pixel by pixel: rows of letters from `origin`, "." = nothing, `keys` = letter -> (material, tone).
    With `horn` her horn's pixels stay open."""
    x0, y0 = origin
    for j, row in enumerate(rows):
        for i, k in enumerate(row):
            if k != "." and not (horn and (x0 + i, y0 + j) in open_):
                cv.px[y0 + j, x0 + i] = col(*keys[k])


_STRAW_KEYS = {"o": ("straw", 3), "h": ("straw", 0), "m": ("straw", 1), "s": ("straw", 2),
               "L": ("red2", 0), "R": ("red2", 1), "D": ("red2", 2)}
_SIDE_STRAW = (
    "..............o.oo................",
    "............oohohhooo.............",
    "..........oohhhhhhhhhoo...........",
    "oo........mhhsshhhhhhhso..........",
    "ohooo....ohhhhmhmmmsshss..........",
    "omhhhoooLLLhhmmmmmmmm.............",
    "oommmhhhRRRLLLmmmm................",
    "..ooommmhhhRRRLLLm................",
    ".....ooommmhhhRRRLLLR.............",
    "........ooommmhhhRRRLLR...........",
    "...........ooommmhhhRRDRRR........",
    "..............ooommshhhDDD........",
    ".................ooossshhhooo.....",
    "....................ooossshhhooo..",
    ".......................ooossshhhoo",
    "..........................ooosssho",
    ".............................oooso",
    "................................oo",)


# the far-turned head (H60): its near horn sweeps higher than in profile (the far one stays under the hat)
TURN_HORN = poly((38, 33), (42, 30), (45, 29), (49, 29), (49, 31), (45, 35), (42, 37), (38, 37))


def far_turned(draw, wrap):
    """A profile hat on the far-turned head: `draw(canvas)` paints it whole, and her horn shows through it, as her own
    pixels, above wrap(x) = the top of what goes round the hat's base."""
    def go(cv, ctx):
        t = Canvas()
        draw(t)
        t.px[:] = np.roll(t.px, (-2, 4), axis=(0, 1))
        horn = TURN_HORN
        if lb.APPROVED:
            horn = np.zeros_like(TURN_HORN)
            for x, y in lily_heads.turn_horn("H60", turn_href("H60")):
                horn[y, x] = True
        for y, x in zip(*np.nonzero(horn)):
            if y < wrap(x):
                t.px[y, x] = 0
        cv.blit(t)
    return go


def side_straw_hat(cv, info):
    """Drawn for the profile: the brim one straight line over her brow and down behind her head, the band under her horn."""
    pixels(cv, (18, 30), _SIDE_STRAW, _STRAW_KEYS)


def _strands(cv, m, mat, strands):
    inner = m & ~grow(~m)
    for root, ctrl, tip in strands:
        u = np.linspace(0, 1, 24)
        pts = [tuple(np.array(root) * (1 - v) ** 2 + np.array(ctrl) * 2 * v * (1 - v) + np.array(tip) * v ** 2) for v in u]
        cv.px[line(pts) & inner] = col(mat, 2)
        cv.px[line([(x, y + 1) for x, y in pts[6:]]) & inner] = col(mat, 2)
        cv.px[line([(x, y - 1) for x, y in pts[4:18]]) & inner] = col(mat, 0)


# drawn by hand (72x128, the walk frame's head pixels): taken as it is
_SIDE_YELLOW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Base", "Lily_Hair_Yellow_Side.png")


def side_yellow_spikes(cv, info):
    """The wild of it in front, a crest reaching over her brow and locks before her face; behind, one tapering tip."""
    hair = np.array(Image.open(_SIDE_YELLOW).convert("RGBA"))
    cv.px[hair[..., 3] > 0] = hair[hair[..., 3] > 0]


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
    t = Canvas()
    t.paint(poly((39, 34), (49, 36), (57, 46), (61, 60), (64, 77), (56, 70), (60, 94), (52, 82), (50, 96), (47, 74), (42, 54)),
             "sungold")
    for root, tip, w, bend in (((45, 40), (66, 69), 10, 5), ((45, 46), (64, 90), 11, 4), ((45, 52), (54, 102), 10, 3),
                               ((44, 56), (48, 86), 8, 1)):
        lock(t, root, tip, w, bend)
    soften(t)
    cv.blit(t)
    masks = getattr(info, "masks", None)
    if masks and "near_arm" in masks:                     # (the turning heads have none: the fall keeps clear by its shape)
        dx, dy = info.hd
        cv.px[np.roll(grow(masks["near_arm"]), (-dy, -dx), axis=(0, 1))] = 0


def side_golden_mane(cv, info):
    side_mane_back(cv, info)
    side_golden_spikes(cv, info)


# ------------------------------------------------------------------------------- the turning heads
_SWEEP = {"H20": 0.45, "H2": 0.9, "H60": -0.45}
_MUZZLE = {"H20": 34, "H2": 33}          # turned, her muzzle stands this far in from the far side


def off_muzzle(name, draw):
    """Hair drawn from the front, on a turned head: what would lie across her muzzle passes behind it instead."""
    def go(cv, ctx):
        t = Canvas()
        draw(t, ctx)
        if ctx.head is not None:
            yy, xx = np.mgrid[0:t.px.shape[0], 0:t.px.shape[1]]
            t.px[(ctx.head[..., 3] > 0) & (yy >= 44) & (xx < _MUZZLE[name])] = 0
        cv.blit(t)
    return go


# the face the yellow hair leaves open on a turned head (canvas pixels): an arch over each eye, one lock down between
_OPENING = {"H20": ((24, 54), (24, 43), (26, 40), (28, 39), (31, 39), (32, 40), (33.5, 44), (35, 40), (36, 39), (39, 37), (42, 38), (43.5, 40), (44.5, 43), (45, 46), (45, 54)),
            "H2": ((23, 54), (24, 43), (26, 40), (28, 39), (30, 39), (31.5, 40), (32.5, 44), (34, 40), (35, 39), (40, 38), (42, 40), (43, 44), (43, 54))}
# the lock between her eyes hangs as far down as it does from the front: its column on each head
_STRAND = {"H20": 34, "H2": 33}


def strand(t, c):
    for y in range(39, 46):
        core = (c,) if y < 45 else ()
        for x in core:
            t.px[y, x] = col("yellow", 0 if y < 41 else 1)
        for x in ((c - 1, c + 1) if y < 44 else (c - 1, c + 1) if y == 44 else (c,)):
            t.px[y, x] = col("yellow", 3)
# and at its outer corner the hair comes round again, so that the edge over the near eye arches instead of running flat
_ARCH = {"H20": ((37, 35), (39, 36), (41.5, 37), (43.5, 38.5), (44.5, 40.5), (45.5, 43), (46.5, 46), (48, 45), (47, 35)),
         "H2": ((37, 35), (39, 36.5), (41, 37), (43, 38.5), (44, 40.5), (45, 43), (46, 46), (48, 45), (47, 35))}


def arch(t, name):
    had = t.px[..., 3] > 0
    add = poly(*_ARCH[name]) & ~had
    t.px[add] = col("yellow", 1)
    hair = had | add
    inside = hair & ~grow(~hair)
    old = (t.px == col("yellow", 3)).all(axis=-1)
    t.px[old & inside & grow(add)] = col("yellow", 1)          # the old edge is within the hair now
    edge = add & grow(~hair)
    edge[:36] = False                                          # (a gap between two locks higher up stays unlined)
    t.px[edge] = col("yellow", 3)
    dark = (t.px == col("yellow", 3)).all(axis=-1)
    near = sum(np.roll(dark, step, axis=(0, 1)) for step in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    t.px[dark & inside & (near == 0)] = col("yellow", 1)      # a lone speck of the old line
def no_nub(t, ctx):
    """35 degrees: no tip of a horn pokes out above the hair."""
    if ctx.head is not None:
        nub = (ctx.head[..., 3] > 0) & (t.px[..., 3] == 0)
        nub[:30] = nub[40:] = False
        nub[:, :46] = False
        t.px[nub] = col("yellow", 3)


def near_side_of(own, other, row=40, column=42):
    """Below the eye line her near side takes another head's edge: the eyes are in the same place on both."""
    def go(cv, ctx):
        t, o = Canvas(), Canvas()
        own(t, ctx)
        other(o, ctx)
        t.px[row:, column:] = o.px[row:, column:]
        cv.blit(t)
    return go


def opened(name, draw):
    """Cut the opening out of the finished hair, line the cut edge and drop the crumbs a cut lock leaves behind."""
    def go(cv, ctx):
        t = Canvas()
        draw(t, ctx)
        cut = poly(*_OPENING[name]) & (t.px[..., 3] > 0)
        t.px[cut] = 0
        solid = t.px[..., 3] > 0
        t.px[solid & grow(cut)] = col("yellow", 3)
        seen = np.zeros_like(solid)
        for y, x in zip(*np.nonzero(solid)):
            if seen[y, x]:
                continue
            seen[y, x] = True
            part = [(y, x)]
            for cy, cx in part:                      # (grows as it is walked)
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < solid.shape[0] and 0 <= nx < solid.shape[1] and solid[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        part.append((ny, nx))
            if len(part) < 10:
                for py, px in part:
                    t.px[py, px] = 0
        arch(t, name)
        strand(t, _STRAND[name])
        if name == "H2":
            no_nub(t, ctx)
        cv.blit(t)
    return go


def turn_yellow(clear=33):
    """The lock between her eyes falls where each turned head has the gap (the right turn is drawn mirrored)."""
    def at(mid):
        return lambda cv, head: yellow_spikes(cv, head, mid)
    heads = turn(yellow_spikes, side_yellow_spikes, clear)
    heads["H60"] = (None, drawn_in(lo.from_side(side_yellow_spikes, 3, -2, clear=clear), (43, 46, 49, 52)))
    for name, left, right, dx in (("H20", -3, 2, 1), ("H2", -6, 5, 2)):
        heads[name] = (None, off_muzzle(name, sweeping(_SWEEP[name], lo.pick(lo.from_front(at(left), dx, -1, clear=clear),
                                                                            lo.from_front(at(right), dx, -1, clear=clear)))))
    for name in _OPENING:
        heads[name] = (None, opened(name, heads[name][1]))
    heads["H2"] = (None, near_side_of(heads["H2"][1], heads["H20"][1]))
    return heads


# The gold hair on the turned heads. Every lock of the front drawing has its partner in the profile (root, tip, width,
# bend), and a turned head draws each one part of the way between the two, so the locks move round her, not stretch.
_GOLD = (  # front                                   profile
    (((35.5, 30), (36, 0), 16, 0),           ((37, 35), (44, 3), 15, 3)),        # the peak
    (((32, 33), (27, 7), 13, -2.5),          ((34, 37), (33, 13), 11, -3)),
    (((39, 33), (45, 8), 13, 2.5),           ((40, 36), (54, 13), 12, 3)),
    (((31, 35), (20, 16), 13, -3.5),         ((32, 38), (25, 23), 9, -3)),
    (((40, 35), (52, 17), 13, 3.5),          ((41, 38), (61, 25), 11, 3)),
    (((38, 31), (47, 19), 8, 2),             ((39, 36), (50, 23), 10, 2)),
    (((30, 37), (15, 28), 11, -3.5),         ((35, 38), (26, 30), 7, -2)),
    (((41, 37), (57, 29), 11, 3.5),          ((42, 40), (60, 39), 10, 2)),
    (((34, 37), (30, 16), 11, -2),           ((36, 37), (31, 24), 8, 1)),
    (((38, 37), (42, 18), 11, 2),            ((37, 37), (43, 17), 11, 2)),
    (((28, 38), (18, 39), 6, 2),             ((36, 37), (27, 34), 6, 2)),
    (((43, 38), (54, 39), 6, -2),            ((42, 42), (53, 53), 8, 2)),
)
_GOLD_BANGS = (
    (((31, 33), (24.5, 45), 7, 3),           ((33, 37), (22, 39), 6, 3)),
    (((36, 29), (33.5, 41), 8, 2.5),         ((36, 37), (27, 36), 6, 2)),
    (((41, 33), (46, 43), 6, -3),            ((41, 40), (41, 52), 5, -1)),
)
_GOLD_BASE = (((25, 37), (27, 38)), ((20, 31), (28, 33)), ((24, 22), (30, 26)), ((30, 14), (36, 18)), ((36, 6), (42, 10)),
              ((42, 14), (50, 24)), ((48, 22), (54, 34)), ((51, 31), (48, 46)), ((46, 37), (37, 39)))
# the mane's two long locks by her face. The near one swings back into the fall behind; the far one must not travel
# across her face with the turn: it stays on its own side, thinner, passes behind her head at 35 degrees and is out of
# sight from 60 on
_GOLD_MANE = (((44, 36), (51, 62), 7, -3),   ((45, 46), (62, 86), 11, 4))
_GOLD_FAR = {"H20": ((27, 36), (19, 62), 7, 3), "H2": ((27, 36), (17, 62), 6, 3)}


def far_lock(name, dx, dy, clear):
    root, tip, w, bend = _GOLD_FAR[name]
    draw = lo.from_front(lambda cv, head: lock(cv, root, tip, w, bend), dx, dy, clear=clear)

    def go(cv, ctx):
        t = Canvas()
        draw(t, ctx)
        if name != "H20" and ctx.head is not None:
            t.px[ctx.head[..., 3] > 0] = 0
        cv.blit(t)
    return off_muzzle(name, go) if name in _MUZZLE else go


def gold_between(t, move, mane=False):
    """The crown t of the way from the front (0) to the profile (1). move: how far the finished drawing is moved onto the
    turned head, so that the profile's points can be taken in the same place."""
    back = (3 - move[0], -2 - move[1])                  # the profile sits this far over on a turned head

    def mix(a, b):
        return tuple(a[i] * (1 - t) + (b[i] + back[i]) * t for i in (0, 1))

    def draw(cv, head):
        def put_lock(pair, streak=True):
            (r0, p0, w0, b0), (r1, p1, w1, b1) = pair
            lock(cv, mix(r0, r1), mix(p0, p1), w0 * (1 - t) + w1 * t, b0 * (1 - t) + b1 * t, streak=streak)
        if mane:
            put_lock(_GOLD_MANE)
        cv.paint(poly(*[low(mix(a, b)) for a, b in _GOLD_BASE]), "sungold")
        for pair in _GOLD:
            put_lock(pair)
        for pair in _GOLD_BANGS:
            put_lock(pair, False)
    return draw


def one_after(first, then):
    def go(cv, ctx):
        first(cv, ctx)
        then(cv, ctx)
    return go


def turn_gold(mane=False, clear=33):
    heads = {}
    for name, t, dx, dy in (("H20", 0.3, 1, -1), ("H2", 0.55, 2, -1), ("H60", 0.82, 3, -2)):
        draw = lo.from_front(gold_between(t, (dx, dy), mane), dx, dy, clear=clear)
        draw = off_muzzle(name, draw) if name in _MUZZLE else draw
        if mane:
            draw = draw if name not in _GOLD_FAR else one_after(far_lock(name, dx, dy, clear), draw)
        if mane and name == "H60":                       # nearly in profile: the whole fall down her back shows
            draw = one_after(lo.from_side(side_mane_back, 3, -2, clear=clear), draw)
        heads[name] = (None, draw)
    return heads


def drawn_in(draw, columns):
    """A hand-drawn profile turned a step back toward us: whole columns of its far end taken out, so no pixel is smeared."""
    def go(cv, ctx):
        t = Canvas()
        draw(t, ctx)
        for x in sorted(columns, reverse=True):
            t.px[:, x:-1] = t.px[:, x + 1:].copy()
        cv.blit(t)
    return go


def turn(front, side, clear=33):
    """{head: (behind, over)}: the front piece moved onto the slightly turned heads, the side one onto the far turned. Hair
    lies across her face as it is drawn: cutting it away round the eyes left loose ends of locks."""
    return {"H20": (None, off_muzzle("H20", sweeping(_SWEEP["H20"], lo.from_front(front, 1, -1, clear=clear)))),
            "H2": (None, off_muzzle("H2", sweeping(_SWEEP["H2"], lo.from_front(front, 2, -1, clear=clear)))),
            "H60": (None, sweeping(_SWEEP["H60"], lo.from_side(side, 3, -2, clear=clear), 40.0))}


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
    # strands out from a whorl on her crown, each falling its own way: two level ones in line read as a band
    _strands(cv, m, "yellow", (((35, 33), (41, 25), (50, 22)), ((37, 34), (47, 28), (58, 29)), ((37, 36), (48, 36), (53, 45)),
                               ((34, 32), (33, 23), (40, 17)), ((33, 33), (27, 29), (23, 22)), ((32, 35), (23, 33), (18, 45)),
                               ((33, 37), (27, 43), (28, 53)), ((36, 37), (41, 43), (42, 52)), ((34, 39), (33, 46), (36, 54))))


def back_golden_spikes(cv, ctx):
    t = Canvas()
    _back_spikes(t)
    soften(t)
    cv.blit(t)


def _back_spikes(cv):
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
    t = Canvas()
    _back_mane(t, ctx)
    soften(t)
    cv.blit(t)


def _back_mane(cv, ctx):
    """From behind: one fall in the front's outline, its points curving out at the sides and ending unevenly below, a
    few broad locks hanging from under the crown and soft strands through the rest."""
    mirrored = lambda pts: [(71 - x, y) for x, y in pts]
    left = [(28, 36), (21, 42), (17, 55), (14, 64), (8, 68), (15, 68), (16, 76), (13, 86), (10, 92), (17, 89), (18, 97),
            (16, 105), (23, 98), (25, 92), (28, 101), (31, 90)]
    right = [(x + d, y + e) for (x, y), (d, e) in zip(mirrored(left), ((0, 0),) * 11 + ((0, -3),) * 3 + ((0, -5),) * 2)]
    fall = poly(*[low(p) for p in left + [(34, 96), (36, 104), (38, 94)] + right[::-1]])
    cv.paint(fall, "sungold")
    inner = fall & ~grow(~fall)
    sweep = (((31, 40), (22, 60), (15, 84)), ((33, 44), (27, 70), (19, 96)), ((35, 50), (33, 74), (27, 94)),
             ((36, 52), (39, 76), (36, 99)), ((30, 38), (20, 52), (13, 66)))
    for pts, tone in [(q, 2) for q in sweep] + [(tuple((x + 2, y) for x, y in q), 0) for q in sweep]:
        for way in (lambda q: q, mirrored):
            a, m, z = way(pts)
            path = [low(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * m[0] + t * t * z[0],
                         (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * m[1] + t * t * z[1])) for t in np.linspace(0, 1, 18)]
            cv.px[line(path) & inner] = col("sungold", tone)
    back_golden_spikes(cv, ctx)
    for root, tip, w, bend in (((29, 38), (22, 62), 9, -3), ((42, 38), (49, 62), 9, 3), ((35.5, 40), (35, 68), 11, 2.5)):
        lock(cv, root, tip, w, bend)

