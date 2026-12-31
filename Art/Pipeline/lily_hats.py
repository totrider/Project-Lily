"""Hats drawn once and set on her skull in every view: the santa hat, the cap, the angler's hat and the ranger's band.

A view says where her skull is in the head piece's pixels and how the hat's base runs over it: level from the front, one
step steeper with every turn, three pixels to a step in profile. The crown stays level; the slope only cuts its base."""
import math
import os

import numpy as np
from PIL import Image

import lily_adventure as ad
import lily_base2 as lb
import lily_heads
import lily_nods as nods
import lily_skull
import lily_outfits as lo
from lily_pixels import Canvas, ell, grow, line, mirror, poly

H, W = lb.H, lb.W
col = lo.col

# view: middle column of the skull, row of the hat's base there, pixels per row of slope (0 = level), the skull's first
# and last column at the base, and how far round she is (0 = front, 1 = profile)
VIEWS = {
    "front": (35.5, lily_skull.BRIM["front"][35], 0, 26, 45, 0.0),
    "H20": (37, lily_skull.BRIM["H20"][37], 12, 27, 45, 0.3),
    "H2": (37, lily_skull.BRIM["H2"][37], 7, 26, 45, 0.55),
    "H60": (37, lily_skull.BRIM["H60"][37], 4, 28, 45, 0.8),
    "side": (37, lily_skull.BRIM["side"][37], 3, 29, 46, 1.0),
}
_YY, _XX = np.mgrid[0:H, 0:W]


def base(view):
    """The row of the hat's base, column by column."""
    mid, row, step = VIEWS[view][:3]
    return row + (np.floor((_XX - mid) / step).astype(int) if step else np.zeros_like(_XX))


# her near horn where it comes through a hat: one clean swept-back shape per view (head piece pixels), so what shows is
# plainly a horn and not a patch of head
HORNS = {
    "H20": ((40, 37), (41, 34), (43, 32.5), (47, 33), (49, 36), (45, 37), (42, 38.5)),
    "H2": ((41, 38), (42, 34), (45, 33), (49, 34), (52, 36.5), (47, 37), (44, 39)),
    "H60": ((39, 38), (41, 34), (45, 33), (48, 34), (51, 37), (46, 37.5), (42, 39.5)),
    "side": ((38, 39.5), (40, 36), (43, 35), (46, 36), (50, 39), (45, 39.5), (41, 41)),
}
_RING = (106, 28, 28, 255)


def set_on(cv, hat, view, head, above, open_below=False, ring_tone=_RING):
    """The finished hat over her head, her horn coming out of it: only above row `above` (column by column: the top of
    what wraps the hat's base), with a dark line round the opening. open_below: what of the hat is under the horn goes too."""
    if view in HORNS:
        horn = poly(*HORNS[view]) & (head[..., 3] > 0) & (_YY < above)
        if open_below:
            horn |= np.logical_or.accumulate(horn, axis=0) & (hat.px[..., 3] > 0)
        ring = grow(horn) & ~horn & (hat.px[..., 3] > 0) & (_YY < above)
        hat.px[ring] = ring_tone
        hat.px[horn] = 0
    cv.blit(hat)


# ---- santa ----------------------------------------------------------------------------------------------------------
def santa(cv, view, head, deep=0.0):
    if view == "back":                                              # the front view's hat, turned round
        t = Canvas()
        santa(t, "front", head[:, ::-1], deep=3.5)          # the rim curves down round the back of her head
        cv.px[t.px[:, ::-1][..., 3] > 0] = t.px[:, ::-1][t.px[:, ::-1][..., 3] > 0]
        return
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = base(view)
    t = Canvas()
    flop = x1 + 3 + int(round(2 * turn))                            # the point falls behind her
    cone = poly((x0 + 0.5, row), (x0 + 2, row - 7), (mid - 3, row - 12), (mid + 4, row - 13), (x1, row - 10),
                (flop + 1, row - 4), (flop, row - 1), (flop - 3, row - 6), (x1 - 2, row - 6), (x1 + 0.5, row + 5),
                (mid, row + 3))
    low = b + np.array([_sag(x, x0, x1, deep) for x in range(W)])[_XX]
    t.paint(cone & (_YY <= low - 3), "xmas")
    t.px[line([(mid - 1, row - 9), (mid + 5, row - 10), (x1 - 1, row - 7)])] = col("xmas", 2)
    band = (_XX >= x0) & (_XX <= x1) & (_YY >= low - 3) & (_YY <= low)      # a soft roll of fur:
    band &= ~(((_XX == x0) | (_XX == x1)) & ((_YY == low - 3) | (_YY == low)))    # rounded ends,
    tufts = (_XX > x0) & (_XX < x1) & (((_XX - x0) % 5 == 2) | ((_XX - x0) % 5 == 3))
    band |= tufts & (_YY == low - 4)                                                # and tufts along its top
    t.paint(band, "fur")
    t.paint(ell(flop - 2.5, row - 3, flop + 2.5, row + 2), "fur")
    set_on(cv, t, view, head, low - 3)                              # above the fur band


# ---- cap ------------------------------------------------------------------------------------------------------------
CAP = "navy"            # the crown's colour
# how far the bill reaches out past the white front it sits under
_BILL = {"H20": 2, "H2": 4, "H60": 5, "side": 6}


def cap(cv, view, head):
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = base(view)
    t = Canvas()
    dome = ell(x0, row - 11, x1 + 1, row + 9) & (_YY <= b)
    if view == "front":                                             # the sides run into her skull's own outline
        low = _YY >= row - 4
        m = head[..., 3] > 0                                        # (row by row, filled between its edges)
        across = np.logical_or.accumulate(m, axis=1) & np.logical_or.accumulate(m[:, ::-1], axis=1)[:, ::-1]
        dome = (dome & ~low) | (across & low & (_YY <= b))
    if turn > 0.5:                                                  # in profile its front stands up over the visor
        dome |= poly((x0 + 1, row), (x0 + 1, row - 7), (x0 + 3, row - 10), (mid, row - 11), (mid, row)) & (_YY <= b)
    t.paint(dome, CAP)
    if view == "back":                                              # it comes on down round the back of her head
        k = (_XX - (x0 + x1 + 1) / 2.0) / ((x1 - x0 + 1) / 2.0)
        low = b + np.round(4.5 * np.clip(1 - k * k, 0.0, 1.0)).astype(int)
        t = Canvas()
        dome = ell(x0, row - 11, x1 + 1, row + 11) & (_YY <= low)
        t.paint(dome, CAP)
        edge = int(low[0, int(mid)])
        gap = ell(mid - 5, edge - 5, mid + 6, edge + 5) & (_YY <= edge) & dome     # the opening above the strap
        t.px[grow(gap) & dome & ~gap] = col("navy", 3)
        t.px[gap] = 0
        strap = (_YY >= edge - 2) & (_YY <= edge) & gap
        t.px[strap] = col("navy", 1)
        t.px[edge - 2, gap[edge - 2]] = col("navy", 0)
        t.px[edge + 1, gap[edge]] = col("navy", 3)
        t.px[edge - 1, int(mid) - 1:int(mid) + 2] = col("c_steel", 1)
        t.px[row - 11, int(mid) - 1:int(mid) + 2] = col("navy", 1)
        cv.blit(t)
        return
    panel = max(int(round(mid - 8 * turn)), x0 + 5)                 # the white front goes round the way she faces
    a = row if view == "front" else b[0, panel] - 1                 # the visor's line under the badge
    lean = np.zeros(W, int) if view == "front" else b[0] - b[0, panel]     # the badge leans as the visor does
    wide = int(round(5 - 2 * turn))                                 # and narrows as it goes round
    level = _YY - lean[_XX]
    half = wide - (level <= a - 4) - (level <= a - 6)               # narrower toward the top
    badge = (level >= a - 7) & (level <= a + 4) & (np.abs(_XX - panel) <= half)
    t.paint(badge & dome & ~(grow(~dome)), "white2", outline=False, rim=1)
    emblem = ((0, -5), (-1, -4), (0, -4), (1, -5), (2, -4), (-2, -5))
    if turn > 0.5:                                                  # seen at a slant there is only room for a mark
        emblem = ((0, -5), (1, -5), (1, -4), (2, -4))
    for dx, dy in emblem:
        x = panel + dx
        t.px[a + dy + lean[x], x] = col(CAP, 1)
    t.px[row - 11, int(mid) - 1:int(mid) + 2] = col("navy", 1)
    set_on(cv, t, view, head, b + 1, open_below=True)               # no strip of crown left under her horn
    bill = Canvas()                                                 # in front of everything, under the white front
    if view == "front":                                             # seen head-on: straight across
        first, last = 27, 44
    else:
        first, last = panel - 5 - _BILL[view], panel + 4
    for x in range(first, last + 1):
        y = row if view == "front" else b[0, x] - 1                 # one straight line, sloping as the cap's base does
        tip = view == "front" and x in (first, last)                # (a sloping line keeps its end square)
        for dy, tone in ((-2, 3), (-1, 0), (0, 2), (1, 3)):
            if tip and dy in (-2, 1):
                continue                                            # a rounded end
            bill.px[y + dy, x] = col("navy", 3 if tip or x == first else tone)
    cv.blit(bill)


# ---- angler ---------------------------------------------------------------------------------------------------------
def angler(cv, view, head):
    """A bucket hat: the crown stands square on the brim, leaning back with it, and the brim sticks out as far before it
    as behind it."""
    mid, row, step, x0, x1, turn = VIEWS[view]
    slope = 1.0 / step if step else 0.0
    cx = mid - 0.5 - 1.5 * turn                                     # the middle of the crown, on the brim
    cy = row + (cx - mid) * slope - 1.0
    norm = math.hypot(1.0, slope)
    u = ((_XX - cx) + slope * (_YY - cy)) / norm                    # along the brim
    v = (slope * (_XX - cx) - (_YY - cy)) / norm                    # square up from it

    def at(along, up):
        return (int(round(cx + (along - slope * -up) / norm)), int(round(cy + (slope * along - up) / norm)))
    t = Canvas()
    crown = (np.abs(u) <= 7.0) & (v >= 0.5) & (v <= 9.4)
    crown &= ~((np.abs(u) > 5.8) & (v > 8.4))
    t.paint(crown, "c_moss")
    t.paint(crown & (v <= 4.4), "c_hide", rim=1)
    brim = (np.abs(u) <= 13.2) & (v >= -1.5) & (v <= 1.4)
    brim &= ~((np.abs(u) > 12.0) & (v > 0.4))
    t.paint(brim, "c_moss", rim=1)
    x, y = at(-4.0, 4.0)                                            # the fly toward the front, clear of her horn
    if view != "back":
        t.paint(poly((x - 2, y + 1), (x + 1, y - 2), (x + 3, y), (x, y + 2)), "c_red", rim=1)
    for along in (2.0, 3.0, 4.0) if view != "back" else ():
        px, py = at(along, 3.0)
        t.px[py, px] = col("butter", 1)
    set_on(cv, t, view, head, np.round(cy + (_XX - cx) * slope - 1.4 * norm).astype(int))   # her horn lies over the band


# ---- ranger ---------------------------------------------------------------------------------------------------------
# per view: the columns of the badge and of the feather's quill, both on the band
_RANGER = {"front": (35, 42), "H20": (33, 40), "H2": (32, 40), "H60": (30, 38), "side": (29, 38)}


def _sag(x, first, last, deep):
    """How far below the brow line something tied round her head passes at this column, seen from behind."""
    k = (x - (first + last) / 2.0) / ((last - first) / 2.0 + 1.0)
    return int(round(deep * max(0.0, 1 - k * k)))


def _ranger_behind(cv):
    cols = lily_skull.BRIM["front"]
    first, last = min(cols), max(cols)
    low = {x: y + 1 + _sag(x, first, last, 4.5) for x, y in cols.items()}
    quill = _RANGER["front"][1]
    t = Canvas()
    y, r = low[quill] - 2, quill
    t.paint(poly((r, y), (r + 4, y - 9), (r + 8, y - 13), (r + 8, y - 9), (r + 3, y + 1)), "tunic", rim=1)
    t.px[line([(r + 1, y), (r + 7, y - 11)])] = col("cream2", 1)
    for x, y in low.items():
        for dy, tone in ((3, 3), (2, 0), (1, 1), (0, 3)):
            t.px[y - dy, x] = col("boot", tone)
    for x in (first, last):
        t.px[low[x] - 2:low[x], x] = col("boot", 3)
    over = t.px[:, ::-1]                                        # drawn as from the front, then turned round
    cv.px[over[..., 3] > 0] = over[over[..., 3] > 0]


def ranger(cv, view, head):
    """A leather band tied round her head: its lower edge is the user's brim line, column by column, and it ends where
    that does."""
    if view == "back":
        return _ranger_behind(cv)
    cols = lily_skull.BRIM[view]
    gem, quill = _RANGER[view]
    t = Canvas()
    y = cols[quill] - 2                                         # the feather first: its quill is tucked behind the band
    r = quill
    t.paint(poly((r, y), (r + 4, y - 8), (r + 8, y - 12), (r + 8, y - 8), (r + 3, y + 1)), "tunic", rim=1)
    t.px[line([(r + 1, y), (r + 7, y - 10)])] = col("cream2", 1)
    for x, y in cols.items():
        for dy, tone in ((3, 3), (2, 0), (1, 1), (0, 3)):       # a lit strap two pixels wide between two dark lines
            t.px[y - dy, x] = col("boot", tone)
        t.px[y + 1:, x] = 0                                     # nothing hangs under the line
    for x in (min(cols), max(cols)):                            # closed ends
        t.px[cols[x] - 2:cols[x], x] = col("boot", 3)
    if view in ("H2", "H60"):                                   # turned, the front end runs round her brow: it tapers
        x = min(cols)
        y = cols[x]
        t.px[y - 3:y + 1, x] = 0
        t.px[y - 1, x] = col("boot", 3)
        t.px[y - 3, x + 1] = 0
        t.px[y - 2, x + 1] = col("boot", 3)
    y = cols[gem]
    t.paint(ell(gem - 1.0, y - 3.0, gem + 2.0, y), "brass", rim=1)
    solid = t.px[..., 3] > 0                                    # over her horn roots: the band runs unbroken
    cv.px[solid] = t.px[solid]


# ---- witch ----------------------------------------------------------------------------------------------------------
# where her near horn comes through the witch hat, row: (first, last) column, as the user cut it by hand (2026-12-29)
_WITCH_SLITS = {
    "H20": {32: (43, 49), 33: (39, 49), 34: (38, 48), 35: (41, 48)},
    "H2": {32: (44, 49), 33: (42, 50), 34: (40, 51), 35: (39, 51), 36: (46, 49)},
    "H60": {32: (40, 43), 33: (36, 44), 34: (35, 48), 35: (34, 49), 36: (37, 47), 37: (41, 46)},
    "side": {35: (40, 43), 36: (37, 43), 37: (35, 43), 38: (33, 45), 39: (34, 47), 40: (37, 46), 41: (40, 45), 42: (43, 43), 44: (43, 44)},
}


def _under(view):
    """The brim line of the drawing in every column: the user's where drawn, carried on past its ends."""
    cols = lily_skull.BRIM[view]
    step = VIEWS[view][2]
    xs = sorted(cols)
    fall = 1.0 / step if step else 0.0
    lo, hi = xs[0], xs[-1]
    ys = np.interp(_XX, xs, [cols[x] for x in xs])
    before, after = np.maximum(lo - _XX, 0), np.maximum(_XX - hi, 0)
    bend = 0.0 if step else 0.2                                 # seen from the front the ends droop; turned, it runs straight on
    ys = ys + before * (bend - fall) + after * (fall + bend)
    return np.round(ys).astype(int)


def witch(cv, view, head, behind=False):
    """Wide round brim lying on the brim line; the cone stands square on it, leans back with it and bends over to a point."""
    if view == "back":                                          # the front view's hat, turned round
        t = Canvas()
        witch(t, "front", head[:, ::-1], behind=True)
        over = t.px[:, ::-1]
        cv.px[over[..., 3] > 0] = over[over[..., 3] > 0]
        return
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = _under(view)                                            # the brim's underside: on the drawn line
    reach = 19.5
    flat = np.sqrt(np.clip(1.0 - ((_XX - mid) / reach) ** 2, 0.0, 1.0))
    brim = (np.abs(_XX - mid) <= reach - 0.5) & (_YY <= b) & (_YY >= b - 1 - np.round(4.4 * flat))
    slope = 1.0 / step if step else 0.0
    cx = mid - 0.5 - 1.0 * turn
    cy = b[0, int(round(cx))] - 3.0
    norm = math.hypot(1.0, slope)
    u = ((_XX - cx) + slope * (_YY - cy)) / norm                # along the brim
    v = (slope * (_XX - cx) - (_YY - cy)) / norm                # square up from it
    at = lambda *pts: [(cx + (pu + slope * pv) / norm, cy + (slope * pu - pv) / norm) for pu, pv in pts]
    t = Canvas()
    cone = poly(*at((-8.5, -1), (8.5, -1), (6, 5), (4.5, 10), (4.5, 13), (6.5, 14.5), (9, 13.5), (11.5, 10),        # the point
                    (13.5, 14.5), (10, 18), (5.5, 19.5), (1, 18.5), (-2, 15), (-5, 8)))
    t.paint(brim, "black")
    t.px[brim & (_YY == b - 1) & ~(grow(~brim))] = col("black", 0)                      # its lit front edge
    cone &= _YY <= b - 3
    t.paint(cone, "black")
    t.px[line(at((-1, 13.5), (4, 12.5)))] = col("black", 3)                             # the crease where it bends
    t.paint(cone & (v >= -1) & (v <= 5.2), "purple", outline=False, rim=1)
    bu = -5.0 - 1.5 * turn                                                              # the buckle stays toward her face
    (bx, by), = at((bu + 2.0, 2.8))                             # upright pixels, so it stays a clean frame
    bx, by = int(round(bx - 2.0)), int(round(by - 2.5))
    if not behind:
        t.paint((_XX >= bx) & (_XX <= bx + 3) & (_YY >= by) & (_YY <= by + 4), "mustard", shade=False)
        t.px[by + 1:by + 4, bx + 1:bx + 3] = col("purple", 3)
    for x, y in () if behind else at((-2.5, 10.5), (-1.5, 11.5), (-1.5, 10.5)):         # a patch
        t.px[int(round(y)), int(round(x))] = col("orange", 1)
    for y, (a, z) in _WITCH_SLITS.get(view, {}).items():        # her near horn: the user's own openings
        t.px[y, a:z + 1] = 0
    cv.blit(t)


# ---- tricorn --------------------------------------------------------------------------------------------------------
# column from the middle, height of the brim's upturned edge over the brim line: its three points go round with her
_TRICORN = {
    "front": ((-19.5, 2), (-12.5, 7), (-6, 4), (0, 8), (6, 4), (12.5, 7), (19.5, 2)),
    "H20": ((-19.5, 2), (-13.5, 7), (-7, 4), (-2, 8), (4, 4), (12, 7), (19.5, 2)),
    "H2": ((-19.5, 2), (-15, 7), (-9, 4), (-4, 8), (3, 4), (12, 7), (19.5, 3)),
    "H60": ((-19.5, 5), (-13, 3), (-5, 6), (2, 4), (11, 8), (17, 6), (19.5, 3)),
    "side": ((-19.5, 5), (-13, 3), (-5, 6), (3, 5), (12, 7), (17, 5), (19.5, 3)),
}


def tricorn(cv, view, head):
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = base(view)
    xs, hs = zip(*_TRICORN[view])
    rise = np.round(np.interp(_XX - mid, xs, hs)).astype(int)
    inside = np.abs(_XX - mid) <= 19
    t = Canvas()
    slope = 1.0 / step if step else 0.0                     # a round crown, standing square on the brim
    cx = mid - 0.5 - 1.0 * turn
    cy = row + (cx - mid) * slope - 2.0
    norm = math.hypot(1.0, slope)
    u = ((_XX - cx) + slope * (_YY - cy)) / norm
    v = (slope * (_XX - cx) - (_YY - cy)) / norm
    crown = ((u / 8.4) ** 2 + (np.maximum(v - 3.0, 0.0) / 7.0) ** 2 <= 1.0) & (v >= 0.0)
    t.paint(crown, "black")
    off = np.abs(_XX - mid)
    lift = (off > 14.5).astype(int) + (off > 17)                                      # the tips curl up off the line
    brim = inside & (_YY >= b - rise) & (_YY <= b - lift)
    t.paint(brim, "black")
    for x in np.nonzero(inside[0])[0]:                                                  # the gold trim along its edge
        t.px[b[0, x] - rise[0, x] + 1, x] = col("mustard", 1)
    bx = int(round(mid - 0.5 - 8 * turn))                                               # the skull badge stays in front
    if view != "side":
        y = b[0, bx] - 4
        for dx, dy in ((-1, -1), (0, -1), (1, -1), (2, -1), (-1, 0), (2, 0), (0, 1), (1, 1)):
            t.px[y + dy, bx + dx] = col("fur", 1)
    cv.blit(t)                                                                          # her horns go under it


# ---- wreath ---------------------------------------------------------------------------------------------------------
_WREATH_LEFT = {"front": 26, "H20": 28, "H2": 29, "H60": 29, "side": 28}


def wreath(cv, view, head):
    """A circlet lying round her head on the brim line, bent over it: its ends hang lower than its middle."""
    if view == "H2":                                        # the user's own drawing (Art/Base/Lily_Wreath_35_Edit.png)
        edit = np.array(Image.open(os.path.join(os.path.dirname(__file__), "..", "Base", "Lily_Wreath_35_Edit.png")).convert("RGBA"))
        x, y = 28, 32
        solid = edit[..., 3] > 0
        cv.px[y:y + edit.shape[0], x:x + edit.shape[1]][solid] = edit[solid]
        return
    mid, row, step, x0, x1, turn = VIEWS[view]
    left = _WREATH_LEFT["front" if view == "back" else view]     # as wide as her head there, the same size in every view
    right = left + (19 if view in ("front", "back") else 18)
    across = (_XX - (left + right) / 2.0) / ((right - left) / 2.0)
    b = base(view) + np.round(2.4 * np.clip(across, -1.0, 1.0) ** 2).astype(int) - 1
    if view == "back":
        b = base(view) + 1 + np.round(4.0 * np.clip(1.0 - across ** 2, 0.0, 1.0)).astype(int)
    band = (_XX >= left) & (_XX <= right) & (_YY >= b - 3) & (_YY <= b)
    band &= ~(((_XX == left) | (_XX == right)) & ((_YY == b - 3) | (_YY == b)))
    t = Canvas()
    t.paint(band, "leaf")
    for i, m in enumerate(("fur", "pink", "butter", "ice", "fur")):
        x = int(round(left + 2 + i * (right - left - 4) / 4.0))   # evenly spaced in every view
        y = int(b[0, x]) - (2 if i % 2 == 0 else 3)
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            t.px[y + dy, x + dx] = col(m, 0)
        t.px[y, x] = col("orange" if m != "butter" else "fur", 1)
    set_on(cv, t, view, head, b - 3)


# ---- headbands (bunny ears, ear muffs) ------------------------------------------------------------------------------
def band_line(view):
    """The pixels of the user's headband line, column: (first row, last row), the gaps between columns closed."""
    cols = {x: (v, v) if isinstance(v, int) else v for x, v in lily_skull.BAND[view].items()}
    m = np.zeros((H, W), bool)
    for x, (a, b) in cols.items():
        m[a:b + 1, x] = True
    return m, cols


def _band(cv, view, mat):
    m, cols = band_line(view)
    wide = m | np.roll(m, -1, axis=0)                                                   # two pixels thick, on the line
    cv.px[wide] = col(mat, 1)
    cv.px[wide & ~m] = col(mat, 0)
    cv.px[grow(wide) & ~wide & (cv.px[..., 3] == 0)] = col(mat, 3)
    return cols


# (column, material, lean, how far it leans back, flop) for the far ear and the near ear
_EARS = {
    "front": ((30.0, "fur", 1, -0.16, -1.0), (41.0, "fur", -1, 0.16, 1.0)),
    "H20": ((30.0, "silver", 1, -0.1, -0.5), (41.0, "fur", -1, 0.22, 1.5)),
    "H2": ((30.5, "silver", 1, 0.02, 0.5), (40.0, "fur", -1, 0.32, 2.0)),
    "H60": ((30.0, "silver", -1, 0.16, 1.0), (34.0, "fur", -1, 0.38, 2.5)),
    "side": ((32.0, "silver", -1, 0.2, 1.5), (34.5, "fur", -1, 0.36, 2.5)),
}


def bunny_ears(cv, view, head):
    _, cols = band_line(view)
    t = Canvas()
    for x, mat, lean, back, flop in _EARS[view]:
        near = cols[min(cols, key=lambda c: abs(c - x))][0]
        lo.bunny_ear(t, x, near, mat, lean=lean, back=back, flop=flop, tie=False)
        t.px[(_YY >= near - 1) & (np.abs(_XX - x) < 8)] = 0
    cv.blit(t)
    _band(cv, view, "lilac")


def earmuffs(cv, view, head):
    cols = _band(cv, view, "ice")
    first, last = min(cols), max(cols)
    ends = [(last + 1, cols[last][1])]
    if view in ("front", "H20"):
        ends.append((first - 1, cols[first][1]))
    for i, (x, y) in enumerate(ends):
        w = 3.0 if view == "H20" and i else 3.5
        out = 0.0 if view in ("H60", "side") else (1.5 if i == 0 else -1.5)
        x += out
        cv.paint(ell(x - w + 0.5, y - 3, x + w - 0.5, y + 4), "fur")
        for dx, dy, k in ((0, -1, 1), (1, 1, 1), (-1, 1, 1)):
            cv.px[y + dy, int(x) + dx] = col("ice", k)


# ---- the views of a hat ---------------------------------------------------------------------------------------------
# ---- crowns: a ring round her head on the drawn hat line, seen from each view's angle --------------------------------
PHI = {"front": 0, "H20": 20, "H2": 35, "H60": 60, "side": 90, "back": 180}      # back: the dive, seen from behind
lily_skull.BRIM.setdefault("back", lily_skull.BRIM["front"])
VIEWS["back"] = VIEWS["front"]


class _Ring:
    """Places round the crown by angle: 0 = over her forehead, 90 = the side toward the viewer in profile."""

    def __init__(self, view):
        self.view, self.phi = view, PHI[view]
        cols = lily_skull.BRIM[view]
        self.xs = sorted(cols)
        self.ys = [cols[x] for x in self.xs]
        self.cx, self.r = (self.xs[0] + self.xs[-1]) / 2.0, (self.xs[-1] - self.xs[0]) / 2.0
        step = VIEWS[view][2]
        self.slope = 1.0 / step if step else 0.0

    def x(self, theta):
        return self.cx + self.r * math.sin(math.radians(theta - self.phi))

    def facing(self, theta):
        """1 = turned toward us, below 0 = round the back."""
        return math.cos(math.radians(theta - self.phi))

    def base(self, x):
        return float(np.interp(x, self.xs, self.ys))

    def band(self, cv, mat, height):
        for x in range(self.xs[0], self.xs[-1] + 1):
            y = int(round(self.base(x)))
            top = y - height + 1 + (1 if x in (self.xs[0], self.xs[-1]) else 0)      # the ends turn away
            cv.px[top:y + 1, x] = col(mat, 1)
            cv.px[top, x] = col(mat, 0)
            cv.px[y, x] = col(mat, 2)
            cv.px[top - 1, x] = cv.px[y + 1, x] = col(mat, 3)

    def spike(self, cv, mat, theta, height, half, band):
        f = self.facing(theta)
        if f < -0.2:
            return
        x = self.x(theta)
        y = self.base(x) - band + 1.5
        w = half * max(0.5, abs(f))
        cv.paint(poly((x - w, y - self.slope * w), (x + self.slope * height * 0.6, y - height), (x + w, y + self.slope * w)),
                 mat, rim=1)

    def set_in(self, cv, mat, theta):
        """A little stone set flush in the band: two pixels by two."""
        if self.facing(theta) < 0.3:
            return
        x = int(round(self.x(theta) - 0.5))
        for dx in (0, 1):
            y = int(round(self.base(x + dx)))
            cv.px[y - 1, x + dx] = col(mat, 0 if dx == 0 else 1)
            cv.px[y, x + dx] = col(mat, 1 if dx == 0 else 2)

    def stone(self, cv, mat, theta, rx, ry, lift):
        f = self.facing(theta)
        if f < -0.05:                                       # edge-on (in profile) it still shows, narrow
            return
        x = self.x(theta)
        y = self.base(x) - lift
        rx = max(1.4, rx * f)
        cv.paint(ell(x - rx, y - ry, x + rx, y + ry), mat, rim=1)


def _horn_front(points, view, head, mat):
    """Her near horn stands in front of what rises from the far side of the crown."""
    if view in HORNS:
        horn = poly(*HORNS[view]) & (head[..., 3] > 0)
        points.px[grow(horn) & ~horn & (points.px[..., 3] > 0)] = col(mat, 3)
        points.px[horn] = 0
        _drop_crumbs(points, mat)


def _drop_crumbs(cv, mat, least=8):
    """Take away the scraps a horn mask leaves of a point: fewer than `least` pixels of metal, and their line."""
    line_px = (cv.px == col(mat, 3)).all(-1)
    solid = (cv.px[..., 3] > 0) & ~line_px
    left = {(int(y), int(x)) for y, x in zip(*np.nonzero(solid))}
    while left:
        piece = [left.pop()]
        for y, x in piece:
            for n in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if n in left:
                    left.remove(n)
                    piece.append(n)
        if len(piece) < least:
            for y, x in piece:
                cv.px[y, x] = 0
                solid[y, x] = False
    cv.px[line_px & ~grow(solid)] = 0


def _round_points(cv, ring, view, head, mat, points, half, band):
    """Points set all the way round a ring, so each view shows its own share of them. The ones turned toward us stand
    in front of her near horn; the ones going round the back pass behind it."""
    back, near = Canvas(), Canvas()
    for theta, height in sorted(points, key=lambda p: ring.facing(p[0])):
        ring.spike(near if ring.facing(theta) >= 0.3 else back, mat, theta, height, half, band)
    _horn_front(back, view, head, mat)
    cv.blit(back)
    cv.blit(near)


def _skull_before(cv, ring, rise=5.0):
    """Seen from behind, the top of her head stands in front of what sits over her brow: a round crown of skull up from
    the hat line, shaded like the rest of the back of her head and meeting it without a line."""
    x0, x1 = ring.xs[0] + 1, ring.xs[-1] - 1
    mid, half = (x0 + x1) / 2.0, (x1 - x0) / 2.0 + 0.3
    mask = np.zeros((H, W), bool)
    for x in range(x0, x1 + 1):
        k = (x - mid) / half
        y = int(round(ring.base(x)))
        mask[y - 1 - int(round(rise * max(0.0, 1 - abs(k) ** 2.4) ** 0.6)):y, x] = True
    cv.px[mask] = col("red", 1)
    for x in range(x0, x1 + 1):
        ys = np.nonzero(mask[:, x])[0]
        if len(ys) and x < mid + 3:
            cv.px[ys[0], x] = col("red", 0)                          # lit from the upper left, as her head is
    for y in np.nonzero(mask.any(1))[0]:
        xs = np.nonzero(mask[y])[0]
        cv.px[y, xs[-2:]] = col("red", 2)
    cv.px[grow(mask) & ~mask & (_YY < np.max(np.nonzero(mask.any(1))[0]) - 1)] = col("red", 3)
    for x in (35, 36):                                               # the row of plates down the middle goes on up
        cv.px[int(round(ring.base(x))) - 5, x] = col("red", 2)


def royal_crown(cv, view, head):
    # eight points, 45 degrees apart: a tall one over her brow, then two down each side and one at the back
    ring = _Ring(view)
    if view == "back":                                  # the tall ones over her brow still stand above the far side
        for theta, height in ((0, 10), (-45, 8), (45, 8)):
            ring.spike(cv, "brass", 180 - theta, height, 2.6, 4)
    _round_points(cv, ring, view, head, "brass",
                  ((0, 10), (-45, 8), (45, 8), (-90, 6), (90, 6), (-135, 5), (135, 5), (180, 5)), 2.6, 4)
    ring.band(cv, "brass", 4)
    # the first side stone's angle, chosen view by view so it stands the same distance from the red jewel in each
    first = {"front": 55, "H20": 43, "H2": 48, "H60": 56, "side": 82, "back": 55}[view]
    for theta in (-first, first, -135, 135):
        ring.stone(cv, "gem", theta, 1.4, 1.2, 1.5)
    ring.stone(cv, "red2", 0, 2.4, 2.6, 3.0)


def moon_tiara(cv, view, head):
    ring = _Ring(view)
    points = [(side * theta, height) for theta, height in ((32, 8), (64, 6), (96, 7), (130, 5))
              for side in (-1, 1)]
    if view == "back":                                  # the points by her brow still stand above the far side
        for theta, height in points:
            if abs(theta) < 90:
                ring.spike(cv, "r_silver", 180 - theta, height, 2.3, 2)
    _round_points(cv, ring, view, head, "r_silver", points, 2.3, 2)
    up = Canvas()
    x = ring.x(0)                                                   # the moon over her brow, a sliver from the side
    y = ring.base(x) - 7
    turned = math.cos(math.radians(ring.phi))
    w = 5.0 * max(0.45, abs(turned) if view == "back" else turned)
    up.paint(ell(x - w, y - 5, x + w, y + 5) & ~ell(x - w + 1.2, y - 8, x + w - 1.2, y + 1.5), "r_silver", rim=1)
    cv.blit(up)
    if view == "back":
        _skull_before(cv, ring)
    ring.band(cv, "r_silver", 2)
    for theta in (-48, 48, -112, 112):
        ring.set_in(cv, "gem", theta)
    ring.stone(cv, "gem", 0, 2.4, 2.4, 2.0)


def jade_headdress(cv, view, head):
    ring, up, pins = _Ring(view), Canvas(), Canvas()
    beads = []
    for theta, out in ((-90, -1), (90, 1)):                         # a pin out to each side, a jade drop on its string
        if ring.facing(theta) < -0.2:
            continue
        x = ring.x(theta)
        y = ring.base(x) - 1
        dx = 7 * math.sin(math.radians(theta - ring.phi)) + (6 if view == "side" else 0)
        tip = (x + dx, y - 5)
        pins.paint(poly((x - 1, y - 1.5), tip, (x + 1, y + 1)), "brass", rim=1)
        beads.append(tip)
    x = ring.x(0)
    y = ring.base(x) - 1
    w = max(0.6, abs(math.cos(math.radians(ring.phi))))
    if ring.phi < 60 or view == "back":                             # the emblem, its face or its plain back to us
        up.paint(poly((x - 4.5 * w, y), (x - 5.5 * w, y - 7), (x - 2.5 * w, y - 5), (x, y - 12), (x + 2.5 * w, y - 5),
                      (x + 5.5 * w, y - 7), (x + 4.5 * w, y)), "brass", rim=1)
    else:                                                           # edge on: a thin plate, all behind its stone
        up.paint(poly((x, y), (x, y - 5), (x + 2.5, y - 5.5), (x + 5, y - 2.5), (x + 4.5, y)), "brass", rim=1)
    _horn_front(up, view, head, "brass")
    cv.blit(up)
    if view == "back":
        _skull_before(cv, ring)
    ring.band(cv, "brass", 2)
    cv.blit(pins)                                                   # the pins stick out in front of her horn
    for bx, by in beads:
        bx, by = int(round(bx)), int(round(by))
        cv.px[by + 1:by + 8, bx] = col("brass", 2)
        cv.paint(ell(bx - 1.8, by + 7, bx + 1.8, by + 10.5), "r_jade", rim=1)
    for theta in (-48, 48, -132, 132):                              # small jade set round the band
        ring.set_in(cv, "r_jade", theta)
    ring.stone(cv, "r_jade", 0, 2.4, 3.2, 4.0)


# ---- headbands: tied round her head on the drawn hat line, their fittings placed by angle as the crowns' are --------
_KNOT = ("  3333 ",
         " 300013",
         "3000113",
         "3013123",
         "3113223",
         " 312223",
         "  3333 ")


def _tails(cv, ring, view, head, mat, theta, spread, drop=0, near=False):
    """Two loose ends and the knot they come from, at this angle round her head. The knot is one stamp on whole pixels
    and the ends keep one shape, so they look alike in every view; where her head is in front, the ends are hidden
    (near: tied on this side of her head, they never are)."""
    t = Canvas()
    behind = view == "back"                                 # drawn as from the front, then turned round (below)
    at = ring.cx + ring.r * math.sin(math.radians(theta)) if behind else ring.x(theta)
    x = int(round(at))
    y = int(round(ring.base(at))) - 2 + drop
    for length, rise in spread:
        ex, ey = x + length, y + rise
        t.paint(poly((x, y - 1.5), (ex - 1, ey - 1.5), (ex + 2, ey), (ex - 1, ey + 2), (x, y + 1.5)), mat, rim=1)
    if not behind and not near and ring.facing(theta) < 0:
        t.px[head[..., 3] > 0] = 0
        _drop_crumbs(t, mat, least=12)                      # no loose end floating past her jaw
    for dy, row in enumerate(_KNOT):
        for dx, tone in enumerate(row):
            if tone != " ":
                t.px[y - 3 + dy, x - 3 + dx] = col(mat, int(tone))
    if behind:
        t.px[:] = t.px[:, ::-1].copy()
    cv.blit(t)


def _headband_behind(cv, ring, view, head):
    """From behind the band sits below her horns and sags round the back of her head; the knot stays at its side, the
    ends trailing down."""
    for x in range(ring.xs[0] - 1, ring.xs[-1] + 2):
        k = (x - ring.cx) / (ring.r + 1.0)
        top = 37 + int(round(2.6 * max(0.0, 1 - k * k)))
        cv.px[top:top + 4, x] = col("c_wine", 1)
        cv.px[top, x] = col("c_wine", 0)
        cv.px[top + 3, x] = col("c_wine", 2)
        cv.px[top - 1, x] = cv.px[top + 4, x] = col("c_wine", 3)
    for x in (ring.xs[0] - 2, ring.xs[-1] + 2):
        cv.px[37:41, x] = col("c_wine", 3)
    _tails(cv, ring, view, head, "c_wine", 112, ((11, 3), (8, 10)), drop=4)


def brawler_headband(cv, view, head):
    ring = _Ring(view)
    if view == "back":
        _headband_behind(cv, ring, view, head)
        return
    ring.band(cv, "c_wine", 4)
    _tails(cv, ring, view, head, "c_wine", 108 if view == "front" else 125, ((11, 3), (8, 10)))        # over the band it is tied to
    f = ring.facing(0)                                              # the steel plate over her brow
    x = ring.x(0)
    if f > 0.3:
        w, lean = 4.0 * f, ring.slope
        t = Canvas()
        y = ring.base(x) - 1.5
        t.paint(poly((x - w, y - 2.0 - lean * w), (x + w, y - 2.0 + lean * w), (x + w, y + 1.5 + lean * w),
                     (x - w, y + 1.5 - lean * w)), "c_steel", rim=1)
        t.px[int(round(y)), int(round(x)) - 1:int(round(x)) + 2] = col("c_gold", 1)
        cv.blit(t)
    else:                                                           # edge on: a sliver standing proud of the band
        y = ring.base(x) - 2
        cv.paint(poly((x - 1.5, y - 2.5), (x + 1.5, y - 2), (x + 1.5, y + 2.5), (x - 1.5, y + 2)), "c_steel", rim=1)


def smith_goggles(cv, view, head):
    ring, t = _Ring(view), Canvas()
    x0, x1 = ring.xs[0], ring.xs[-1]
    for x in range(x0, x1 + 1):                                     # the cloth over the top of her head, up to the strap
        k = (x - ring.cx) / (ring.r + 0.8)
        y = int(round(ring.base(x)))
        top = y - int(round(9.5 * math.sqrt(max(0.0, 1 - k * k)) + 0.5))
        t.px[top:y + 1, x] = col("c_teal", 1)
        t.px[top:top + 2, x] = col("c_teal", 0)
        t.px[top - 1, x] = t.px[y + 1, x] = col("c_teal", 3)
    for y in np.nonzero(t.px[..., 3].any(1))[0]:                    # close the dome's two ends
        xs = np.nonzero(t.px[y, :, 3])[0]
        t.px[y, [xs[0], xs[-1]]] = col("c_teal", 3)
    set_on(cv, t, view, head, int(min(ring.ys)) - 2, ring_tone=col("c_teal", 3))
    for x in range(x0, x1 + 1):                                     # the strap
        y = int(round(ring.base(x))) - 3
        cv.px[y - 1:y + 1, x] = col("c_hide", 1)
    _tails(cv, ring, view, head, "c_teal", 112, ((10, 1), (8, 8)))
    if view == "back":                                              # the strap's buckle at the back of her head
        y = int(round(ring.base(ring.cx))) - 4
        cv.paint(poly((33.5, y - 1), (37.5, y - 1), (37.5, y + 2), (33.5, y + 2)), "brass", rim=1)
    for theta in sorted((-28, 28), key=ring.facing):                # a glass either side of her brow
        f = ring.facing(theta)
        if f < -0.05:                                           # both still show at 60 degrees, the far one behind
            continue
        x = ring.x(theta)
        y = ring.base(x) - 3.5
        w = 4.0 * max(0.6, f)
        cv.paint(ell(x - w, y - 3.8, x + w, y + 3.8), "brass", rim=1)
        cv.paint(ell(x - w * 0.55, y - 2.0, x + w * 0.55, y + 2.0), "gem", rim=1)
        cv.px[int(round(y - 1)), int(round(x - w * 0.3))] = col("white2", 0)


# ---- plate helm: an open dome on the hat line, a crest over its middle, a brow plate and two cheek guards -----------
_HELM_GUARD = {"H20": (1, -1), "H2": (2, -1), "H60": (3, -1), "side": (0, 0)}      # where her near guard hangs
_HELM_SKIRT = {"H20": (43, 57), "H2": (43, 57), "H60": (41, 57), "side": (40, 57)}      # the skirt's bottom point
_HELM_FAR = {"H20": (1, -1), "H2": (3, -1)}                                      # the far wing, behind her head


def _helm_form(ring, view):
    """The dome's middle, half width and height, and for a turned head the level its round top is drawn from: a dome
    stays round however she turns, and only its lower edge follows the slant of the hat line."""
    if view == "front":
        x0, x1 = ring.xs[0] - 2, ring.xs[-1] + 2      # as full as it is from the side
        return x0, x1, (x0 + x1) / 2.0, (x1 - x0) / 2.0 + 0.6, 11.0, 37.0
    x0, x1 = {"H20": (25, 48), "H2": (27, 49), "H60": (26, 48), "side": (27, 48)}[view]
    return x0, x1, (x0 + x1) / 2.0, (x1 - x0) / 2.0 + 0.6, 11.0, 39.0 if view == "side" else 37.0      # (the walking frame sits 2 rows higher)


def _helm_shell(cv, ring, view, head):
    """The dome, and behind her cheek a neck skirt that rounds in under the guard. Returns the steel and what of her
    head the helm closes over (her horns and spines), which is taken away rather than built over."""
    on = head[..., 3] > 0
    base = np.array([ring.base(x) for x in range(W)])
    x0, x1, mid, half, tall, level = _helm_form(ring, view)
    mask = np.zeros((H, W), bool)
    for x in range(x0, x1 + 1):
        k = (x - mid) / half
        y = int(round(base[x]))
        top = (y if level is None else level) - int(round(tall * math.sqrt(max(0.0, 1 - k * k))))
        mask[int(top):y + 1, x] = True
    hide = on & (_YY < base[_XX] - 1) & ~mask                       # horns outside the dome
    if view == "front":
        for y in range(43, 57):                                     # the frills beside and below her guards
            out = np.abs(_XX[y] - 35.5) > (10.5 if y < 48 else 9.0)
            hide[y] |= on[y] & out
    else:
        back = {"H20": 43, "H2": 43, "H60": 41, "side": 39}[view]   # where the skirt starts, under the cheek guard
        # The skirt's edge is one smooth curve, after the lines the user drew: the same in every view, hung from that
        # view's own bottom point, and running on up from its top into the dome's rim.
        bx, by = _HELM_SKIRT[view]
        t = np.linspace(0.0, 1.0, 60)
        xs = (1 - t) ** 2 * bx + 2 * t * (1 - t) * (bx + 5.0) + t ** 2 * (bx + 6.0)
        ys = (1 - t) ** 2 * by + 2 * t * (1 - t) * (by - 1.5) + t ** 2 * (by - 8.0)
        ys, xs = np.r_[ys, base[x1] - 1][::-1], np.r_[xs, x1][::-1]          # top first
        for y in range(int(base[back]) - 1, by):
            edge = int(round(np.interp(y, ys, xs))) - 1
            left = min(back, edge - 4) if y <= by - 3 else edge - 4 + (y - (by - 3))     # rounded off at the bottom
            mask[y, int(left):edge + 1] = True
        neck = np.nonzero(on[58, :60])[0]
        neck = int(neck.max()) if len(neck) else back + 5
        for y in range(int(base[back]) - 1, 57):                    # spines behind the helm
            last = np.nonzero(mask[y])[0]
            keep = max(int(last.max()) if len(last) else back, neck if y >= 46 else back)
            hide[y, keep + 1:keep + 24] |= on[y, keep + 1:keep + 24]
    edge = on & ~hide & grow(hide)
    cv.px[hide] = 0
    cv.px[edge] = (106, 28, 28, 255)                                # her own outline where something was taken away
    cv.px[mask] = col("steel", 1)
    for x in range(W):
        ys = np.nonzero(mask[:, x])[0]
        if len(ys):
            cv.px[ys[0]:ys[0] + 2, x] = col("steel", 0)
    for y in np.nonzero(mask.any(1))[0]:
        xs = np.nonzero(mask[y])[0]
        if xs[-1] - xs[0] > 6:
            cv.px[y, xs[-1] - 2:xs[-1] + 1][mask[y, xs[-1] - 2:xs[-1] + 1]] = col("steel", 2)
    if view != "front":
        for top in (49,):                                           # the edge of its one lame, dipping toward the back
            for x in range(back, W):
                y = top + (x - back) // 5
                if mask[y + 1, x]:
                    cv.px[y, x] = col("steel", 2)
                    cv.px[y + 1, x] = col("steel", 0)
    cv.px[grow(mask) & ~mask] = col("steel", 3)
    return mask, hide


# On the turned heads the comb is drawn by hand: a curved blade rising from the emblem and arching back over the dome
# (a swept outline fills into a slab there). Its outline, then the point its bristles fan out from.
_COMB = {"H20": (((30, 34), (29.8, 29), (30.8, 25), (33, 22), (36, 20.3), (39.5, 20.5), (42.5, 22.5), (44, 25.5),
                  (42.5, 27.5), (40, 26.6), (37.5, 27), (35.8, 29), (34.8, 31.5), (34.6, 34)), (39, 34)),
         "H2": (((28, 34), (27.5, 29.5), (28.8, 25), (31.5, 22), (35.5, 20.2), (40, 20.4), (43.8, 22.3), (46.5, 25.5),
                 (47.5, 29), (44.5, 29), (42.3, 27.3), (38.5, 26.6), (35.3, 28), (33.4, 30.5), (32.6, 34)), (38, 36)),
         "H60": (((26, 34), (25.5, 29.5), (27, 25), (30, 22), (34.5, 20.2), (39.5, 20.2), (44, 22), (47, 25), (48.6, 28.5),
                  (48.6, 30.5), (45.3, 30.5), (43.5, 28.2), (40, 26.7), (36.5, 26.7), (33.5, 27.8), (31.5, 30), (30.8, 34)),
                 (37.5, 37))}


def _hand_comb(cv, view, steel):
    pts, (cx, cy) = _COMB[view]
    mask = poly(*pts)
    bristle = (np.arctan2(cy - _YY, _XX - cx) * 7.0).astype(int) % 2
    cv.px[mask] = col("red2", 1)
    cv.px[mask & (bristle == 1)] = col("red2", 2)
    lit = mask & ~(np.roll(mask, 1, axis=0) & np.roll(mask, 1, axis=1))      # the upper left edge catches the light
    cv.px[lit & (_YY < cy - 4)] = col("red2", 0)
    cv.px[grow(mask) & ~mask & ~steel] = col("red2", 3)
    cv.px[grow(mask) & ~mask & steel] = col("brass", 2)


def _helm_crest(cv, ring, view, steel):
    """A mohawk standing out of the dome's ridge: it follows the very curve of the dome, from the brow over the top,
    with a line round its free edge only. Seen end on from the front, more of its length with every step of the turn."""
    if view in _COMB:
        _hand_comb(cv, view, steel)
        return
    phi = math.radians(ring.phi)
    x0, x1, mid, half, tall, level = _helm_form(ring, view)
    wide = 0.6 + 1.3 * math.cos(phi) if ring.phi != 20 else 1.6
    mask = np.zeros((H, W), bool)
    hair = np.zeros((H, W), int)
    # it runs from the emblem back over the dome, and its ends are rounded off
    first = 0.08 * math.pi
    last = min(0.84 * math.pi, 0.5 * math.pi + 1.2 * phi)
    for a in np.linspace(first, last, 140):
        bristle = int(a * 8.0) % 2                                   # tufts side by side, every other one shorter
        round_off = min(1.0, 0.55 + (a - first) / (0.16 * math.pi), 0.55 + (last - a) / (0.16 * math.pi))
        for up in np.linspace(0.0, (5.2 - 0.8 * bristle) * (round_off if ring.phi >= 15 else 1.0), 24):
            x = mid - (half - 0.6 + up) * math.sin(phi) * math.cos(a)
            foot = mid - (half - 0.6) * math.sin(phi) * math.cos(a)
            y = (ring.base(foot) if level is None else level) - (tall + up) * math.sin(a)
            here = (np.abs(_XX - x) <= wide) & (np.abs(_YY - y) <= 0.6)
            mask |= here
            hair[here] = bristle
    if ring.phi < 40:                                               # end on, the tufts stand one behind the other
        hair = ((_XX - int(round(mid))) % 2 == 0).astype(int)
    cv.px[mask] = col("red2", 1)
    cv.px[mask & (hair == 1)] = col("red2", 2)
    cv.px[mask & ~np.roll(mask, 1, axis=0) & (hair == 0)] = col("red2", 0)      # the lit tips
    cv.px[grow(mask) & ~mask & ~steel] = col("red2", 3)             # no line underneath, where it meets the steel
    if ring.phi >= 15:
        cv.px[grow(mask) & ~mask & steel] = col("brass", 2)         # its holder: one fine line of gold on the ridge


# The gold emblem on her brow, the foremost thing on the helm: whole from the front, narrowing as she turns, and from the
# side a wedge standing out ahead of the dome. (rows of tones, light 0 to line 3)
_EMBLEM = {"front": ("333333333", "300000013", "301111123", " 3011123 ", "  30123  ", "  30123  ", "   323   ",
                      "    3    "),
           "H2": ("3333333", "3000013", "3011123", " 30123 ", " 30123 ", " 3123  ", "  323  ", "   3   "),
           "side": ("3333333", "3000013", "3011123", "30123  ", "3013   ", "3023   ", "303    ", "33     ")}


def _helm_emblem(cv, ring, view):
    if view in ("front", "H20"):
        stamp, x = _EMBLEM["front"], int(round(ring.x(0))) - 4
    elif view == "H2":
        stamp, x = _EMBLEM["H2"], _helm_form(ring, view)[0]
    else:
        stamp, x = _EMBLEM["side"], _helm_form(ring, view)[0] - 1
    y = int(round(ring.base(x + 3))) - 4                           # it stands proud of the band, above and below
    for dy, row in enumerate(stamp):
        for dx, tone in enumerate(row):
            if tone != " ":
                cv.px[y + dy, x + dx] = col("brass", int(tone))


def _helm_back(cv, ring):
    """From behind: the front view's round outline, closed all over, the wings at its sides and the comb running down
    the middle of the dome."""
    for side in (lambda m: m, mirror):
        cv.paint(side(poly((23, 39), (13, 30), (22, 43))), "brass", rim=1)
    x0, x1, mid, half, tall, level = _helm_form(ring, "front")
    mask = np.zeros((H, W), bool)
    for x in range(x0, x1 + 1):
        k = (x - mid) / half
        mask[int(level - round(tall * math.sqrt(max(0.0, 1 - k * k)))):int(round(ring.base(x))) + 1, x] = True
    low = poly((24, 34), (21.5, 41), (22.5, 45.5), (26, 48.5), (31, 49.5), (36, 50), (36, 34))   # over the nape, as round
    mask |= low | mirror(low)                                                               # as her guards in front
    cv.px[mask] = col("steel", 1)
    for x in range(W):
        ys = np.nonzero(mask[:, x])[0]
        if len(ys):
            cv.px[ys[0]:ys[0] + 2, x] = col("steel", 0)
    for y in np.nonzero(mask.any(1))[0]:
        xs = np.nonzero(mask[y])[0]
        if xs[-1] - xs[0] > 6:
            cv.px[y, xs[-1] - 2:xs[-1] + 1][mask[y, xs[-1] - 2:xs[-1] + 1]] = col("steel", 2)
    cv.px[grow(mask) & ~mask] = col("steel", 3)
    for y, tone in ((39, 0), (40, 1), (41, 2)):                     # the brass band goes straight round the back
        cv.px[y, mask[y]] = col("brass", tone)
    for y in (38, 42):
        cv.px[y, mask[y]] = col("brass", 3)
    top = int(level - round(tall))
    comb = poly((34, top - 2), (35, top - 5), (36.5, top - 5), (37.5, top - 2), (37.5, 41), (36.5, 43.5), (35, 43.5),
                (34, 41))
    cv.px[comb] = col("red2", 1)
    cv.px[comb & (_YY % 2 == 0)] = col("red2", 2)                    # the tufts, one below the other
    cv.px[comb & ~np.roll(comb, 1, axis=1)] = col("red2", 0)
    cv.px[grow(comb) & ~comb & ~mask] = col("red2", 3)
    cv.px[grow(comb) & ~comb & mask] = col("brass", 2)


def plate_helm(cv, view, head):
    ring = _Ring(view)
    if view == "back":
        _helm_back(cv, ring)
        return None
    if view in _HELM_FAR:
        dx, dy = _HELM_FAR[view]
        cv.paint(poly((29 + dx, 40 + dy), (17 + dx, 32 + dy), (28 + dx, 45 + dy)), "brass", rim=1)
        cv.paint(poly((23 + dx, 39 + dy), (28 + dx, 39.5 + dy), (27.5 + dx, 46 + dy), (30 + dx, 52 + dy),
                      (25 + dx, 50 + dy), (22 + dx, 44 + dy)), "steel", rim=1)
        cv.px[(head[..., 3] > 0) & (_XX < 34)] = 0                  # behind her face
    steel, hide = _helm_shell(cv, ring, view, head)
    _helm_crest(cv, ring, view, steel)
    ring.band(cv, "brass", 3)
    _helm_emblem(cv, ring, view)
    if view == "front":
        for side in (lambda m: m, mirror):                          # wings out to the sides, guards past her cheeks
            cv.paint(side(poly((23, 39), (13, 30), (22, 43))), "brass", rim=1)
            cv.paint(side(poly((23, 36), (26, 37), (25, 45), (26.5, 51), (23, 48), (21.5, 42))), "steel", rim=1)
    else:
        dx, dy = _HELM_GUARD[view]
        ad.cheek_guard(cv, dx + (0 if view == "side" else 4 if view != "H60" else 1), dy,
                       plate=0.0 if view == "side" else 0.5)
    return hide


# ---- chef toque and pith helmet: like the bucket hat, each stands square on its brim and leans back with it -----------
def _square(view, lift=1.0):
    """The frame of a hat standing on the brim line: along it (u) and square up from it (v), and where (u, v) lands."""
    mid, row, step, x0, x1, turn = VIEWS[view]
    slope = 1.0 / step if step else 0.0
    cx = mid - 0.5 - 1.5 * turn
    cy = row + (cx - mid) * slope - lift
    norm = math.hypot(1.0, slope)
    u = ((_XX - cx) + slope * (_YY - cy)) / norm
    v = (slope * (_XX - cx) - (_YY - cy)) / norm

    def at(along, up):
        return (cx + (along + slope * up) / norm, cy + (slope * along - up) / norm)

    def above(up):                                              # per column, the row that far above the brim's line
        return np.round(cy + (_XX - cx) * slope - up * norm).astype(int)
    return u, v, at, above


def toque(cv, view, head):
    u, v, at, above = _square(view)
    t = Canvas()
    puff = (u / 8.0) ** 2 + ((v - 8.0) / 5.0) ** 2 <= 1.0
    for along, up, r in ((-6.0, 9.0, 4.4), (0.0, 11.0, 5.2), (6.0, 9.0, 4.4)):
        x, y = at(along, up)
        puff |= (_XX - x) ** 2 + (_YY - y) ** 2 <= r * r
    t.paint(puff, "c_cream")
    for along in (-3.5, 2.5):                                   # the folds, falling into the band
        t.px[line([tuple(int(round(c)) for c in at(along, up)) for up in (6.0, 10.0)]) & puff] = col("c_cream", 2)
    low = v
    if view == "back":                                          # it comes on down round the back of her head
        low = v + np.array([_sag(x, 28, 43, 3.6) for x in range(W)])[_XX]
    band = (np.abs(u) <= 8.0) & (low >= -0.8) & (v <= 5.4)
    band &= ~((np.abs(u) > 6.0) & (low < 1.2) & ((np.abs(u) - 6.0) + (1.2 - low) > 1.7))     # its corners rounded
    t.paint(band, "c_cream", rim=1)
    t.px[(np.abs(u) <= 7.2) & (low >= 1.8) & (low <= 2.9)] = col("c_red", 1)
    set_on(cv, t, view, head, above(-1.0), open_below=True)     # as with the cap: her whole horn in front of it


def pith(cv, view, head):
    u, v, at, above = _square(view)
    t = Canvas()
    x, y = at(0.0, 10.6)
    t.paint((np.abs(_XX - x) <= 1.6) & (np.abs(_YY - y) <= 1.4), "c_khaki", rim=1)           # the knob
    dome = ((u / 9.0) ** 2 + ((v - 1.0) / 9.0) ** 2 <= 1.0) & (v >= 0.0)
    t.paint(dome, "c_khaki")
    t.paint(dome & (v <= 3.6), "c_sunset", rim=1)
    brim = (np.abs(u) <= 12.6) & (v >= -1.6 - (np.abs(u) > 9.5)) & (v <= 1.2 - (np.abs(u) > 9.5))        # its ends dip
    t.paint(brim, "c_khaki", rim=1)
    set_on(cv, t, view, head, above(1.4))                       # as with the fishing hat: her horn lies over the band


# ---- scrounger cap and kerchief: cloth over her skull, its lower edge the hat line ------------------------------------
def _cloth_dome(ring, mat, tall, full=1.8):
    """Soft cloth over the top of her head, from the hat line up. full: how far past the line's end it stays round at
    the back (more = fuller there)."""
    t = Canvas()
    xs = list(range(ring.xs[0] - 1, ring.xs[-1] + 2))
    tops = []
    for x in xs:
        k = (x - ring.cx) / (ring.r + (full if x > ring.cx else 1.8))
        tops.append(int(math.floor(ring.base(x) - tall * math.sqrt(max(0.0, 1 - k * k)))))
    apex = tops.index(min(tops))
    for i in range(1, apex + 1):
        tops[i] = min(tops[i], tops[i - 1])
    for i in range(len(xs) - 2, apex - 1, -1):
        tops[i] = min(tops[i], tops[i + 1])
    if tops.count(min(tops)) == 1:
        tops[apex] += 1
    for x, top in zip(xs, tops):
        y = int(round(ring.base(x)))
        t.px[top:y + 1, x] = col(mat, 1)
        t.px[top:top + 2, x] = col(mat, 0)
        t.px[top - 1, x] = t.px[y + 1, x] = col(mat, 3)
    for y in np.nonzero(t.px[..., 3].any(1))[0]:                    # close the two ends
        xs = np.nonzero(t.px[y, :, 3])[0]
        t.px[y, [xs[0], xs[-1]]] = col(mat, 3)
    return t


def scrounger(cv, view, head):
    ring = _Ring(view)
    t = _cloth_dome(ring, "c_moss", 10.0)
    x = ring.x(45)                                                  # a patch
    y = int(round(ring.base(x))) - 7
    if ring.facing(45) > 0.3:
        t.paint(poly((x - 2, y), (x + 2, y), (x + 2, y + 3), (x - 2, y + 3)), "c_patch", rim=1)
    for dx in range(ring.xs[0], ring.xs[-1] + 1):                   # the leather strap, following the hat line
        yy = int(round(ring.base(dx))) - 3
        t.px[yy:yy + 2, dx] = col("c_hide", 1)
    set_on(cv, t, view, head, int(max(ring.ys)) + 2, open_below=True)     # her whole horn in front, as with the sport cap
    if view == "back":
        y = int(round(ring.base(ring.cx))) - 4
        cv.paint(poly((33.5, y - 1), (37.5, y - 1), (37.5, y + 2), (33.5, y + 2)), "brass", rim=1)
        return
    for theta, big in ((max(30, ring.phi - 35), False), (max(-24, ring.phi - 75), True)):    # a brass stud and the lens
        f = ring.facing(theta)                                      # (in profile the lens shows edge on at the front)
        x = ring.x(theta)
        y = ring.base(x) - 3.5
        if big:
            w = max(2.2, 3.8 * f)
            cv.paint(ell(x - w, y - 3.5, x + w, y + 3.0), "c_steel", rim=1)
            cv.paint(ell(x - w + 1.6, y - 2.0, x + w - 1.6, y + 1.6), "gem", rim=1)
            cv.px[int(y - 1.0), int(x - 0.8)] = col("white2", 0)
        else:
            w = max(1.6, 2.8 * f)
            cv.paint(ell(x - w, y - 2.5, x + w, y + 2.2), "brass", rim=1)
            cv.paint(ell(x - w + 1.3, y - 1.2, x + w - 1.3, y + 1.2), "c_sunset", rim=1)


def kerchief(cv, view, head):
    import lily_outfits as lo
    ring = _Ring(view)
    t = _cloth_dome(ring, "cream2", 8.5, full=4.0)
    if view == "back":
        cloth = t.px[..., 3] > 0
        xs = np.nonzero(cloth.any(0))[0]
        for x in xs[1:-1]:
            ys = np.nonzero(cloth[:, x])[0]
            cloth[ys.max():int(round(ring.base(x))) + _sag(x, xs[0], xs[-1], 5.0) + 1, x] = True
        t = Canvas()
        t.paint(cloth, "cream2")
        for x, y in ((29, 33), (35, 31), (41, 34), (33, 37), (39, 39), (31, 40)):
            t.px[y, x] = col("rose", 1)
        cv.blit(t)
        _tails(cv, ring, view, head, "cream2", 128, ((8, 4), (6, 8)), drop=1)
        return
    for theta, up in ((-55, 3), (-15, 7), (20, 3), (55, 6), (90, 3), (10, 5), (125, 4)):     # the dots go round with her
        if ring.facing(theta) > 0.2:
            x = int(round(ring.x(theta)))
            y = int(round(ring.base(x))) - up
            if t.px[y, x, 3]:
                t.px[y, x] = col("rose", 1)
    set_on(cv, t, view, head, int(max(ring.ys)) + 2, open_below=True)     # her whole horn in front, as with the caps
    worn = cv.px.copy()
    turned = view in HORNS                                          # (from the front her horns are out of sight)
    if turned:                                                      # the strip that runs under her horn to the knot
        x1 = int(round(ring.x(128)))
        x0 = x1 - 9
        t = Canvas()
        y0, y1 = ring.base(x0), ring.base(x1) + 2
        t.paint(poly((x0, y0 - 3), (x1, y1 - 2), (x1, y1 + 2), (x0, y0 + 0.5)) & (head[..., 3] > 0), "cream2", rim=1)
        cv.blit(t)
    _tails(cv, ring, view, head, "cream2", 128, ((8, 4), (6, 8)), drop=4 if turned else 0, near=turned)
    if turned:                                                      # the knot is tied under her horn, which lies over it
        horn = grow(poly(*HORNS[view])) & (head[..., 3] > 0) & (_YY < int(max(ring.ys)) + 2)
        cv.px[horn] = worn[horn]
    x = int(round(ring.x(128))) - (9 if turned else 5)              # the flower on the cloth before the knot, clear of the horn
    lo.flower(cv, x, int(round(ring.base(x))) - 2, "pink")


# ---- joke glasses: each view measured off her own face -----------------------------------------------------------------
# a frame centred on each eye as measured on the head (middle column, width; the far one first), all the same height,
# narrower only as an eye turns away; then the row its top is on and where the arm of the glasses ends
_JOKE = {"H20": (((29.25, 7.5), (38.75, 8.5)), 37.5, (47, 41)),
         "H2": (((29.5, 7.0), (38.25, 8.5)), 37.5, (48, 41)),
         "H60": (((27.0, 4.5), (33.5, 8.5)), 37.5, (46, 41)),
         "side": (((32.25, 8.5),), 40.5, (46, 43))}


def moustache(cv, view, head):
    if view == "front":
        import lily_outfits as lo
        lo.moustache_glasses(cv)
        # her middle falls between two columns: the moustache is one shape, its parting on both of them
        cv.paint(poly((31, 49.5), (40, 49.5), (43, 51), (44, 53.5), (40, 52.5), (31, 52.5), (27, 53.5), (28, 51)), "black")
        cv.px[51:53, 35:37] = col("black", 3)
        return
    eyes, top, ear = _JOKE[view]
    ink = col("black", 3)
    for mid, wide in eyes:
        x0, x1 = mid - wide / 2, mid + wide / 2
        cv.px[ell(x0, top, x1, top + 9.5) & ~ell(x0 + 1, top + 1, x1 - 1, top + 8.5)] = ink
        cv.px[line([(x0 + 1, top - 1), (x1 - 1, top - 1)], 2)] = ink               # stuck-on brow, as from the front
    if len(eyes) > 1:
        cv.px[line([(eyes[0][0] + eyes[0][1] / 2, top + 4), (eyes[1][0] - eyes[1][1] / 2, top + 4)])] = ink   # the bridge
    cv.px[line([(eyes[-1][0] + eyes[-1][1] / 2, top + 4), ear])] = ink              # the arm, back to her ear
    nose, shade, wings = _NOSE[view]
    dy = 2 if view == "side" else 0                                 # her head rides two rows lower in the profile
    if len(wings) == 2:                                             # one shape with a notch for its parting, as in front;
        far, near = wings                                           # the far half foreshortened as she turns
        cv.paint(poly(*(near + far[-2:0:-1])), "black")
        mid = int(near[0][0])
        cv.px[51:53, mid:mid + 2] = col("black", 3)
    else:
        cv.paint(poly(*[(x, y + dy) for x, y in wings[0]]), "black")
    nose = poly(*[(x, y + dy) for x, y in nose])
    cv.paint(nose, "pink")
    cv.px[nose & shrink(nose) & (_XX >= shade)] = col("pink", 2)     # its turned-away side in shadow


def shrink(m):
    return m & ~grow(~m)


# the false nose over the end of her snout, the column its shaded side starts at, and the moustache's wings: all in the
# front view's rows, turned step by step with her head
_NOSE = {
    "H20": (((24.5, 45.5), (28.5, 45.5), (31, 48.5), (22.5, 48.5)), 29,
            (((28, 49.5), (24.5, 49.5), (22.5, 51), (21.5, 53.5), (24.5, 52.5), (28, 52.5)),
             ((28, 49.5), (32.5, 49.5), (36, 51), (37.5, 53.5), (33.5, 52.5), (28, 52.5)))),
    "H2": (((23, 45.5), (27, 45.5), (30, 48.5), (21, 48.5)), 27,
           (((25.5, 49.5), (23, 49.5), (21.5, 51), (20.5, 53), (23, 52.5), (25.5, 52.5)),
            ((25.5, 49.5), (31, 49.5), (35, 51), (37, 53.5), (32, 52.5), (25.5, 52.5)))),
    "H60": (((20, 45.5), (24, 45.5), (27.5, 48.5), (18.5, 48.5)), 24,
            (((22, 49.5), (20, 49.5), (18.5, 52.5), (22, 52.5)),
             ((22, 49.5), (28, 49.5), (32.5, 51), (35, 53.5), (29, 52.5), (22, 52.5)))),
    "side": (((19, 45.5), (22.5, 45.5), (25.5, 48.5), (17.5, 48.5), (17.5, 47)), 23,
             (((18.5, 49.5), (24, 49.5), (29, 51), (32, 54), (27, 52.5), (18.5, 52.5)),)),
}


def views(draw):
    """item(...) keywords for a hat: front, profile and the three turned heads."""
    def turned(name):
        def go(cv, ctx):
            head = ctx.head if ctx.head is not None else np.zeros_like(cv.px)
            hidden = draw(cv, name, head)
            if hidden is not None:                              # horns and spines under armour
                ctx.clear, ctx.outside = 0, hidden
        return (None, go)

    def side(cv, info):
        info.outside = draw(cv, "side", info.head)              # (what of her head armour closes over, if any)

    def front(cv, ctx):
        ctx.outside = draw(cv, "front", ctx.head)
    return dict(head=front, side=dict(head=side),
                tq_head={n: turned(n) for n in ("H20", "H2", "H60")})
