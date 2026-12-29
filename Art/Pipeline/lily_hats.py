"""Hats drawn once and set on her skull in every view: the santa hat, the cap, the angler's hat and the ranger's band.

A view says where her skull is in the head piece's pixels and how the hat's base runs over it: level from the front, one
step steeper with every turn, three pixels to a step in profile. The crown stays level; the slope only cuts its base."""
import math

import numpy as np

import lily_base2 as lb
import lily_heads
import lily_nods as nods
import lily_outfits as lo
from lily_pixels import Canvas, ell, grow, line, poly

H, W = lb.H, lb.W
col = lo.col

# view: middle column of the skull, row of the hat's base there, pixels per row of slope (0 = level), the skull's first
# and last column at the base, and how far round she is (0 = front, 1 = profile)
VIEWS = {
    "front": (35.5, 37, 0, 26, 45, 0.0),
    "H20": (37, 38, 12, 27, 45, 0.3),
    "H2": (37, 38, 7, 26, 45, 0.55),
    "H60": (37, 39, 4, 28, 45, 0.8),
    "side": (37, 41, 3, 29, 46, 1.0),       # the miner helmet's seating, view by view
}
_YY, _XX = np.mgrid[0:H, 0:W]


def base(view):
    """The row of the hat's base, column by column."""
    mid, row, step = VIEWS[view][:3]
    return row + (np.floor((_XX - mid) / step).astype(int) if step else np.zeros_like(_XX))


def horns(view, head):
    """Mask of her horns in this view, in the head piece's pixels. head: the bare head there (front view only)."""
    m = np.zeros((H, W), bool)
    if view == "front":
        m = (head[..., 3] > 0) & (_YY < 35) & ((_XX < 32) | (_XX > 39))
    else:
        px = nods.SIDE_HORN_PIXELS if view == "side" else lily_heads.turn_horn(view, nods.turn_href(view))
        for x, y in px:
            m[y, x] = True
    return m


def set_on(cv, hat, view, head, foot):
    """The finished hat over her head, her horn coming out of the crown above what wraps its base (`foot` rows)."""
    top = base(view) - foot
    gone = horns(view, head) & (_YY < top) & (hat.px[..., 3] > 0)
    for x in np.nonzero(gone.any(axis=0))[0]:                       # no sliver of crown left under the horn
        low = np.nonzero(gone[:, x])[0].max()
        if top[0, x] - low <= 3:
            gone[low + 1:top[0, x], x] |= hat.px[low + 1:top[0, x], x, 3] > 0
    if view == "front" or gone.sum() >= 8:                          # a tip too small to read as her horn stays covered
        hat.px[gone] = 0
    cv.blit(hat)


# ---- santa ----------------------------------------------------------------------------------------------------------
def santa(cv, view, head):
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = base(view)
    t = Canvas()
    flop = x1 + 3 + int(round(2 * turn))                            # the point falls behind her
    cone = poly((x0 + 0.5, row), (x0 + 2, row - 7), (mid - 3, row - 12), (mid + 4, row - 13), (x1, row - 10),
                (flop + 1, row - 4), (flop, row - 1), (flop - 3, row - 6), (x1 - 2, row - 6), (x1 + 0.5, row + 5),
                (mid, row + 3))
    t.paint(cone & (_YY <= b - 3), "xmas")
    t.px[line([(mid - 1, row - 9), (mid + 5, row - 10), (x1 - 1, row - 7)])] = col("xmas", 2)
    band = (_XX >= x0) & (_XX <= x1) & (_YY >= b - 3) & (_YY <= b)
    t.paint(band, "fur")
    t.paint(ell(flop - 2.5, row - 3, flop + 2.5, row + 2), "fur")
    if view == "front":
        cv.blit(t)                                                  # (as the cap: no tips of horn peeping over the band)
    else:
        set_on(cv, t, view, head, 4)                                # above the fur and its outline


# ---- cap ------------------------------------------------------------------------------------------------------------
# how far the bill reaches out past the crown
_BILL = {"H20": 4, "H2": 7, "H60": 9, "side": 10}


def cap(cv, view, head):
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = base(view)
    t = Canvas()
    dome = ell(x0, row - 11, x1 + 1, row + 9) & (_YY <= b)
    t.paint(dome, "coral")
    panel = int(round(mid - 8 * turn))                              # the white front goes round the way she faces
    front = poly((panel - 5, row + 4), (panel - 4, row - 7), (panel + 3, row - 8), (panel + 5, row + 4))
    t.paint(front & dome & ~(grow(~dome)), "white2", outline=False, rim=1)
    for dx, dy in ((0, -5), (-1, -4), (0, -4), (1, -5), (2, -4), (-2, -5)):
        t.px[row + dy, panel + dx] = col("coral", 1)
    t.px[row - 11, int(mid) - 1:int(mid) + 2] = col("navy", 1)
    if view == "front":                                             # the bill seen head-on: thin, its ends drooping
        for x in range(27, 45):
            d = 1 if x < 30 or x > 41 else 0
            for dy, tone in ((-2, 3), (-1, 0), (0, 2), (1, 3)):
                t.px[row + dy + d, x] = col("navy", tone)
    else:                                                           # level from its root, the tip dipping a pixel
        first, last = x0 - _BILL[view], x0 + 7
        root = b[0, x0 + 2]
        for x in range(first, last + 1):
            y = root + (1 if x < first + 3 else 0)
            y = max(y, b[0, x] - 1) if x > x0 + 2 else y            # under the crown it goes round with the base
            for dy, tone in ((-2, 3), (-1, 0), (0, 2), (1, 3)):
                t.px[y + dy, x] = col("navy", 3 if x == first else tone)
    if view == "front":
        cv.blit(t)                                                  # head-on the crown covers her front horns whole
    else:
        set_on(cv, t, view, head, 2)


# ---- angler ---------------------------------------------------------------------------------------------------------
def angler(cv, view, head):
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = base(view)
    t = Canvas()
    crown = poly((x0 + 1, row + 8), (x0 + 3, row - 9), (mid, row - 10), (x1 - 2, row - 9), (x1 + 0.5, row + 8))
    t.paint(crown & (_YY <= b - 3), "c_moss")
    t.paint(crown & (_YY >= b - 5) & (_YY <= b - 3), "c_hide", rim=1)
    reach = (x0 - 4, x1 + 4)
    brim = (_XX >= reach[0]) & (_XX <= reach[1]) & (_YY >= b - 2) & (_YY <= b)
    brim &= ~(((_XX == reach[0]) | (_XX == reach[1])) & (_YY == b - 2))
    t.paint(brim, "c_moss", rim=1)
    fly = x1 - 4 - int(round(5 * (1 - turn)))
    y = b[0, fly] - 5
    t.paint(poly((fly, y), (fly + 4, y - 3), (fly + 6, y - 1), (fly + 3, y + 1)), "c_red", rim=1)
    for dx, dy in ((-7, 1), (-8, 0), (-9, 1)):
        t.px[y + dy, fly + dx] = col("butter", 1)
    set_on(cv, t, view, head, 5)


# ---- ranger ---------------------------------------------------------------------------------------------------------
def ranger(cv, view, head):
    mid, row, step, x0, x1, turn = VIEWS[view]
    b = base(view)
    t = Canvas()
    on_head = grow(head[..., 3] > 0) if view == "front" else grow(head[..., 3] > 0)
    band = on_head & (_XX >= x0 - 1) & (_XX <= x1 + 2) & (_YY >= b - 2) & (_YY <= b)
    t.paint(band, "boot", rim=1)
    gem = int(round(mid - 0.5 - (mid - x0 - 3) * turn))
    y = b[0, gem]
    t.paint(ell(gem - 1.5, y - 2.5, gem + 2.5, y + 0.5), "brass", rim=1)
    r = x1 - 1
    y = b[0, r] - 1
    t.paint(poly((r, y), (r + 6, y - 8), (r + 11, y - 11), (r + 10, y - 7), (r + 3, y + 1)), "tunic", rim=1)
    t.px[line([(r + 1, y), (r + 9, y - 9)])] = col("cream2", 1)
    cv.blit(t)


# ---- the views of a hat ---------------------------------------------------------------------------------------------
def views(draw):
    """item(...) keywords for a hat: front, profile and the three turned heads."""
    def turned(name):
        def go(cv, ctx):
            head = ctx.head if ctx.head is not None else np.zeros_like(cv.px)
            draw(cv, name, head)
        return (None, go)

    def side(cv, info):
        draw(cv, "side", info.head)
    return dict(head=lambda cv, ctx: draw(cv, "front", ctx.head), side=dict(head=side),
                tq_head={n: turned(n) for n in ("H20", "H2", "H60")})
