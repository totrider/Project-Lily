"""The three Chinese New Year outfits as single pieces in every view (front designs as approved on the lily_lunar sheet):
the plum blossom dress, the two pieces with the dragon scale skirt, the lion dancer; a lucky knot on her tail goes with all
of them. Built like lily_royal: a front painter per body piece, a mask painter that lays it on a side or turn frame, the
views from behind for the dive, and the head pieces placed by angle round her head (lily_hats)."""
import copy
import math

import numpy as np

import lily_adventure as ad
import lily_hats as ht
import lily_lunar as ll                             # noqa: F401  (its colours: lacquer, l_gold, l_ink, l_petal, l_fur)
import lily_modern as md
import lily_outfits as lo
import lily_royal as ry
import lily_work as wk
from lily_pixels import Canvas, ell, grow, line, mirror, poly, rect
from lily_modern import H, W, arms_of, band, cloth, col, on_body, part, put, wrap

box = lo.box
R, G, INK, FUR = ll.R, ll.G, ll.INK, "l_fur"
BOTH = (lambda m: m, mirror)
_YY, _XX = np.mgrid[0:H, 0:W]
lo.COVERS_LEGS |= {"plum_dress", "lion_trousers"}


# ------------------------------------------------------------------------------- shared
def is_front(info):
    """The front view (also where her arms are parts of their own), not the cloth laid out to be wrapped round her."""
    return bool(info.tail_whole.any())


def dye(cv, mask, mat):
    """Her skin under a sleeve in the colour of the cloth, without the scale markings of her shoulders showing through."""
    done = cloth(cv, mask, mat)
    inside = done & ~lo.is_mat(cv.px, mat, (3,))
    t = Canvas()
    t.paint(inside, mat, outline=False, rim=1)
    cv.px[inside] = t.px[inside]
    return done


def outward():
    """Columns out from her middle, seen from the front or from behind."""
    return np.where(_XX < 36, 35 - _XX, _XX - 36)


def stumps(cv, info):
    """Front view: her shoulders where the arm is drawn as a part of its own (she hangs by her hands)."""
    m = np.zeros((H, W), bool)
    for half in (_XX < 36, _XX >= 36):
        if not (info.arms & half).any():
            m |= half & (cv.px[..., 3] > 0) & (_YY >= 57) & (_YY <= 69) & (outward() >= 8)
    return m & ~info.tailm


def _turn():
    import lily_tq as tq
    return tq.TURN


def turned(info):
    """How far she is turned away from the viewer in this frame (radians)."""
    return math.radians(md.SIDE_ANGLE if info.joints is not None else min(md.SIDE_ANGLE, _turn()))


class Round:
    """The details of a front design carried round her: every point keeps its own place on her as she turns, so a V stays a V
    and what is on her right side is out of sight when she shows her left. (The cloth itself is plain, laid on by wrap().)
    on = what they are drawn on; shape = the front design's outline, for its width in every row; over = the rows' own extent."""
    def __init__(self, cv, info, on, shape, over=None):
        self.cv, self.on, self.dy, self.turn = cv, on & ~arms_of(info), info.sd[1], turned(info)
        self.side = -1 if info.pouch else 1                     # facing right is drawn facing left and mirrored afterwards
        body = on if over is None else over
        left, right, half = np.full(H, np.nan), np.full(H, np.nan), np.full(H, np.nan)
        for y in range(H):
            xs = np.nonzero(body[y])[0]
            if len(xs):
                left[y], right[y] = xs[0], xs[-1]
            xs = np.nonzero(shape[y])[0]
            if len(xs):
                half[y] = (xs[-1] - xs[0] + 1) / 2.0
        smooth = lambda v: np.array([np.nanmean(v[max(0, y - 2):y + 3]) if np.isfinite(v[max(0, y - 2):y + 3]).any() else np.nan for y in range(H)])
        self.left, self.right, self.half = smooth(left), smooth(right), half

    def place(self, x, y):
        """Column on her and angle from the viewer of a point of the front design; None where it is round the back."""
        row, src = int(round(y)) + self.dy, int(round(y))
        if not (0 <= row < H and 0 <= src < H) or not np.isfinite(self.left[row] + self.half[src]):
            return None
        phi = math.asin(max(-1.0, min(1.0, self.side * (x - 35.5) / self.half[src]))) - self.turn
        if abs(phi) > 1.45:
            return None
        return (self.left[row] + (math.sin(phi) + 1) / 2 * (self.right[row] - self.left[row]), phi)

    def line(self, pts, mat, tone, straight=False):
        last = None
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = 1 if straight else max(1, int(2 * max(abs(x1 - x0), abs(y1 - y0))))
            for i in range(n + 1):
                y = y0 + (y1 - y0) * i / n
                at = self.place(x0 + (x1 - x0) * i / n, y)
                here = None if at is None else (int(round(at[0])), int(round(y)) + self.dy)
                if here and last:
                    self.cv.px[line([last, here]) & self.on] = col(mat, tone)
                last = here

    def dab(self, x, y, draw):
        """A small thing in one piece: drawn whole, or not at all where it would be cut."""
        at = self.place(x, y)
        if at is None or abs(at[1]) > 1.2:
            return
        cx, cy = int(round(at[0])), int(round(y)) + self.dy
        if self.on[cy - 1:cy + 2, cx].all() and self.on[cy, cx - 1:cx + 2].all():
            draw(self.cv, cx, cy)

    def area(self, pts):
        """A shape of the front design as it is seen from here."""
        at = [self.place(x, y) for x, y in pts]
        return poly(*[(a[0], y + self.dy) for a, (_, y) in zip(at, pts)]) & self.on if all(at) else np.zeros((H, W), bool)

    def across(self, row):
        """For every column of a row of hers: how far from the middle of the front design it is (-1 to 1, 1 = the side seam)."""
        out = {}
        if np.isfinite(self.left[row]):
            a, b = int(round(self.left[row])), int(round(self.right[row]))
            for x in range(a, b + 1):
                phi = math.asin(max(-1.0, min(1.0, 2 * (x + 0.5 - a) / (b - a + 1) - 1))) + self.turn
                out[x] = math.sin(phi) if phi < math.pi / 2 else 1.0
        return out


def lit_edges(cv, on, mat):
    """The light and the shade down a plain cloth's sides, as the front view has them."""
    for y in np.nonzero(on.any(1))[0]:
        xs = np.nonzero(on[y])[0]
        if len(xs) > 9:
            for x, tone in ((xs[0] + 1, 0), (xs[-1] - 1, 2), (xs[-1] - 2, 2)):
                if on[y, x]:
                    cv.px[y, x] = col(mat, tone)


def neck_masks(cv, info):
    """The standing collar in profile and turning: the front's V, above and below, lying round her neck."""
    dy = info.hd[1]
    first, row = (59, 61) if info.joints is not None else (57, 58)          # in profile her jaw hangs lower
    dye(cv, band(first, 67, dy) & part(info, "torso", "bust") & ~arms_of(info), R)      # no strip of throat beside it
    neck = band(row, row, dy) & (cv.px[..., 3] > 0) & ~arms_of(info)
    round_ = Round(cv, info, neck, neck, over=neck)
    xs = np.nonzero(neck.any(0))[0]
    if len(xs):                                                 # her throat below the jaw, in front of the collar
        throat = band(first + 3, 67, dy) & (np.abs(_XX - xs.mean()) <= len(xs) / 2 + 4) & ~arms_of(info)
        dye(cv, throat, R)
    ends = {}
    for x, u in round_.across(row + dy).items():
        ends[x] = (first + dy + (1 if abs(u) < 0.3 else 0), 64 + dy - int(round(2.4 * min(1.0, abs(u)))))
    for x, (top, low) in ends.items():
        rows_ = np.arange(top, low + 1)
        rows_ = rows_[(cv.px[rows_, x, 3] > 0) & ~arms_of(info)[rows_, x]]
        cv.px[rows_, x] = col(R, 1)
        cv.px[rows_[rows_ == top], x] = col(G, 0)
        cv.px[rows_[rows_ == low], x] = col(G, 1)
        if x in (min(ends), max(ends)):                         # its outline at the nape and the throat
            cv.px[rows_[(rows_ > top) & (rows_ < low)], x] = col(R, 3)


# ------------------------------------------------------------------------------- the knot on her tail (all three)
def tail_knot(cv, tail, flip=False, shows=None, at=0.7):
    """A gold cord round her tail, a knot and a tassel hanging straight down off it, never lower than her feet."""
    shows = tail if shows is None else shows
    if tail.sum() < 12:
        return
    pts, half = ad.spine(tail, flip)
    if len(pts) < 4:
        return
    i = int(at * (len(pts) - 2))
    d = pts[i + 1] - pts[i]
    d = d / max(1e-6, np.linalg.norm(d))
    dx, dy = _XX + 0.5 - pts[i][0], _YY + 0.5 - pts[i][1]
    ring = grow(tail) & (np.abs(dx * d[0] + dy * d[1]) <= 1.6) & (np.hypot(dx, dy) <= half[i] + 3)
    seen = ring & (shows | ~(cv.px[..., 3] > 0))
    if (ring & shows).sum() < 4:
        return
    floor = int(np.nonzero((cv.px[..., 3] > 0).any(1))[0][-1])
    t = Canvas()
    t.paint(seen, G, rim=1)
    ys, xs = np.nonzero(seen)
    x, y = int(round(xs.mean())), min(int(ys.max()) + 3, floor - 8)
    t.paint(poly((x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)), R, rim=1)
    put(t, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], G, 0)
    put(t, [(x, y)], G, 2)
    t.paint(rect(x - 0.6, y + 3, x + 0.9, y + 5.5), R, rim=1)
    put(t, [(x, y + 3)], G, 0)
    t.px[floor + 1:] = 0
    cv.blit(t)


def knot_front(cv, info):
    tail_knot(cv, info.tail_whole, shows=info.tailm)


def knot_masks(cv, info):
    before = cv.px.copy()
    tail_knot(cv, part(info, "tail"))
    if info.pouch and info.joints is None:                      # turning right, her tail comes out from behind her legs
        legs = part(info, "near_leg", "far_leg", "torso")
        cv.px[legs] = before[legs]
        if (cv.px != before).any(-1).sum() < 24:                # hardly any of it shows yet: a stray speck, not a knot
            cv.px[:] = before


def back_knot(cv, info):
    tail_knot(cv, info["tail"], flip=True)


# ------------------------------------------------------------------------------- the plum blossom dress
DRESS = ((28, 58.5), (35.5, 61), (43, 58.5), (46.5, 63), (47, 70), (43.5, 79), (45, 85), (50, 92), (48, 100), (46, 110),
         (25, 110), (23, 100), (21, 92), (26, 85), (27.5, 79), (24, 70), (24.5, 63))
BRANCH = ([(43, 105), (41, 99), (43, 94), (39, 89), (36, 83), (32, 78)], [(41, 99), (35, 97), (32, 94)], [(36, 83), (33, 85)],
          [(32, 78), (31, 73)])
SLITS = ([(21, 92), (23, 100), (25, 109)], [(50, 92), (48, 100), (46, 109)])       # edged with gold
OPENING = [(36, 62), (37, 65), (41, 68), (46, 69)]              # lily_lunar.dress_line
BLOSSOMS = ((31, 72), (35, 78), (32, 85), (40, 87), (32, 93), (45, 95), (36, 100), (42, 103), (30, 104))


def sleeve_mask(cv, info):
    """Her shoulders and upper arms, cut off on a slant, wherever this pose has them."""
    out = outward()
    hem = 71 - (out - 9) * 0.35
    m = grow(info.arms) & (cv.px[..., 3] > 0) & (_YY >= 57) & (_YY <= hem) & ~info.hands
    return m | stumps(cv, info), m & (_YY > hem - 1)


def drape(cv, info, mask):
    """Front view: red cloth with its light and shade. Sitting, it is one soft cloth that runs on under her hands: no bright
    edge round them, only a little shadow where they rest on it."""
    sits = getattr(info, "sit", False)
    cv.paint(mask, R, shade=not sits)
    if sits:
        over = (info.arms | info.hands) & (_YY >= 80) & (outward() <= 14)
        t = Canvas()
        t.paint(mask | over, R, outline=False)
        cv.px[mask] = t.px[mask]
        cv.px[lo.moved(over, (0, 1)) & mask & (_YY >= 90)] = col(R, 2)


def dress_body(cv, info, sleeves=None):
    m = on_body(poly(*DRESS), info)
    whole = m if sleeves is None else m | sleeves[0]
    sits = getattr(info, "sit", False)
    if sits:                                                    # her lap spreads the cloth
        lap = (cv.px[..., 3] > 0) & band(86, 110) & ~info.arms & ~info.hands & ~info.tailm & (outward() <= 20)
        lap |= mirror(lap & (_XX < 36)) & info.tailm & ~info.arms & ~info.hands      # it lies over her tail
        m = m | lap
        whole = whole | lap
    if sleeves is None:                                         # to be laid round her: plain, but for the hem
        cv.paint(m, R, shade=False)
        cv.px[box(25, 109, 46, 109) & m] = col(G, 0)
        cv.px[box(26, 107, 45, 107) & m] = col(G, 2)
        return
    drape(cv, info, whole)
    cv.px[sleeves[1] & ~m] = col(G, 0)
    for fold in ([(27, 63), (26, 66), (26, 69)], [(44, 63), (45, 66), (45, 69)]):
        cv.px[line(fold) & whole] = col(R, 2)
    cv.px[line([(25, 72), (28, 79)]) & m] = col(R, 0)
    cv.px[line([(46, 72), (43, 79)]) & m] = col(R, 2)
    if sits:
        for y in range(92, 109):                                # down both sides of her lap, wherever it ends
            xs = np.nonzero(m[y])[0]
            cv.px[y, [xs[0] + 1, xs[-1] - 1]] = col(G, 0)
        for fold in ([(30, 101), (31, 105)], [(41, 101), (40, 105)]):       # the cloth hangs between her knees
            cv.px[line(fold) & m] = col(R, 2)
        xs = np.nonzero(m[109])[0]
        hem = (xs[0] + 1, xs[-1] - 1)
    else:
        for flap in SLITS:
            cv.px[line(flap) & m] = col(G, 0)
        hem = (25, 46)
    cv.px[box(hem[0], 109, hem[1], 109) & m] = col(G, 0)
    cv.px[box(hem[0] + 1, 107, hem[1] - 1, 107) & m] = col(G, 2)
    ll.collar(cv)
    ll.dress_line(cv)
    for twig in BRANCH:
        cv.px[line(twig) & m] = col(G, 2)
    for x, y in BLOSSOMS:
        if m[y - 1:y + 2, x].all() and m[y, x - 1:x + 2].all():
            ll.blossom(cv, x, y)


def dress_front(cv, info):
    dress_body(cv, info, sleeve_mask(cv, info))


def dress_upper(cv, info):
    dress_body(cv, info)
    cv.px[86:] = 0


def dress_lower(cv, info):
    dress_body(cv, info)
    cv.px[:84] = 0


def dress_masks(cv, info):
    close = copy.copy(info)                                     # in a deep step her leg comes out through the slit:
    xs = np.nonzero(part(info, "torso") & band(80, 92, info.sd[1]))[1]      # the hem does not stretch out to her foot
    near = np.abs(_XX - (np.median(xs) if len(xs) else 40)) <= (14 if info.joints is not None else W)
    close.masks = {k: m & near if k in ("near_leg", "far_leg") else m for k, m in info.masks.items()}
    painted = ry.skirt_masks(cv, close, dress_lower)
    painted |= wrap(cv, info, dress_upper)
    lit_edges(cv, painted & band(66, 105, info.sd[1]), R)
    shape = poly(*DRESS)
    body = painted | part(info, "torso", "bust") & band(57, 90, info.sd[1])
    at = Round(cv, info, painted, shape, over=body)
    for slit in SLITS:
        at.line([slit[0], slit[-1]], G, 0, straight=True)
    for twig in BRANCH:
        at.line(twig, G, 2)
    for x, y in BLOSSOMS:
        at.dab(x, y, ll.blossom)
    neck_masks(cv, info)
    at.line(OPENING, G, 1)
    for x, y in ((37, 66), (42, 69)):
        at.dab(x, y, clasp)
    dye(cv, ad.along_arm(info, 0.0, 0.3), R)
    cv.px[ad.along_arm(info, 0.24, 0.3) & lo.is_mat(cv.px, R)] = col(G, 0)


def clasp(cv, x, y):
    put(cv, [(x, y - 1), (x + 1, y), (x - 1, y), (x, y + 1)], G, 0)
    put(cv, [(x, y)], G, 2)


def back_dress(cv, info):
    m = poly((27, 42), (44, 42), (47, 48), (46.5, 55), (43, 63), (47.5, 71), (51, 78), (48.5, 88), (47, 96), (24, 96), (22.5, 88),
             (20, 78), (23.5, 71), (28, 63), (24.5, 55), (24, 48))
    arms = info["arms"] & md.rows(md.SHOULDERS, 55)
    cv.paint(m | arms, R)
    cv.px[info["arms"] & md.rows(55, 55) & ~m] = col(G, 0)
    cv.paint(poly((30.5, 41), (40.5, 41), (41, 46), (30, 46)), R, rim=1)
    cv.px[box(31, 45, 40, 45)] = col(G, 1)
    cv.px[line([(35.5, 48), (35.5, 70)])] = col(R, 2)                 # the seam down the back
    for flap in ([(20, 78), (22.5, 88), (24, 95)], [(51, 78), (48.5, 88), (47, 95)]):
        cv.px[line(flap)] = col(G, 0)
    cv.px[box(24, 95, 47, 95)] = col(G, 0)
    cv.px[box(25, 93, 46, 93)] = col(G, 2)
    for x, y in ((28, 86), (43, 81), (39, 89)):
        ll.blossom(cv, x, y)


def bangle_front(cv, info):
    ry.bracelets_front(cv, info, G, None, 78, 81)


def bangle_masks(cv, info):
    ry.bracelet_masks(cv, info, G, None, 0.66, 0.75)


def back_bangle(cv, info):
    ry._back_bands(cv, info, G, None)


# her flower sits on her left side: on the viewer's right from the front, out of sight when she faces right
def peony_at(view, theta=62):
    def go(cv, ctx):
        ring = ht._Ring(view)
        at = -theta if view != "front" and getattr(ctx, "pouch", False) else theta
        if ring.facing(at) < 0.05:
            return
        x = int(round(ring.x(at))) + (2 if view == "front" else 1)
        ll.peony(cv, x, int(round(ring.base(ring.x(at)))) - 3)
    return go


def peony_views():
    return dict(head=peony_at("front"), side=dict(head=peony_at("side")),
                tq_head={h: (None, peony_at(h)) for h in ("H20", "H2", "H60")})


def back_peony(cv, ctx):
    t = Canvas()
    peony_at("front")(t, ctx)
    cv.blit(t, mirrored=True)


# ------------------------------------------------------------------------------- two pieces: dragon scales and gold
TOP = ((27.5, 59), (35.5, 61), (43.5, 59), (46.5, 64), (47, 71), (45, 77), (35.5, 79), (26, 77), (24, 71), (24.5, 64))
HOLE = ((35.5, 63), (38.5, 67), (35.5, 71), (32.5, 67))         # the opening under the collar


def scale_top_front(cv, info):
    m = on_body(poly(*TOP), info)
    skin_ = cv.px.copy()
    cv.paint(m, R)
    hole = poly(*HOLE)
    cv.px[grow(hole) & m] = col(G, 1)
    cv.px[hole] = np.where((skin_[hole][:, 3:] > 0), skin_[hole], col("cream", 1))
    ll.collar(cv)
    for pts, tone in (([(26, 76), (35.5, 78), (45, 76)], 0), ([(26, 74), (35.5, 76), (45, 74)], 2), ([(25, 63), (24, 70)], 1),
                      ([(46, 63), (47, 70)], 1)):
        cv.px[line(pts) & m] = col(G, tone)
    for x, y in ((28, 68), (43, 68)):
        ll.blossom(cv, x, y)


def scale_top_plain(cv, info):
    cv.paint(box(24, 59, 47, 79), R, shade=False)


def scale_top_masks(cv, info):
    before, dy = cv.px.copy(), info.sd[1]
    painted = wrap(cv, info, scale_top_plain)
    lit_edges(cv, painted & band(66, 74, dy), R)
    body = painted | part(info, "torso", "bust") & band(57, 90, dy)
    at = Round(cv, info, painted, poly(*TOP), over=body)
    for x, u in at.across(76 + dy).items():                     # its hem dips toward her front
        hem = 76 + dy + int(round(2 * (1 - abs(u))))
        for y in range(hem + 1, 82 + dy):
            if painted[y, x]:
                cv.px[y, x] = col(R, 3) if y == hem + 1 else before[y, x]
        for y, tone in ((hem, 0), (hem - 2, 2)):
            if at.on[y, x]:
                cv.px[y, x] = col(G, tone)
    for x in (24.2, 46.8):                                      # piped round the armholes
        at.line([(x, 63), (x, 70)], G, 1, straight=True)
    neck_masks(cv, info)
    wide = at.area([(35.5, 62), (39.5, 67), (35.5, 72), (31.5, 67)])
    cv.px[wide] = col(G, 1)
    cv.px[at.area(HOLE)] = col("cream", 1)
    for x in (28, 43):
        at.dab(x, 68, ll.blossom)


def _scales(cv, m, x0, x1, y0, y1):
    for y in range(y0, y1, 4):
        for x in range(x0 + (y // 4 % 2) * 3, x1, 6):
            cv.px[line([(x, y), (x + 1, y + 2), (x + 3, y + 3), (x + 5, y + 2), (x + 6, y)]) & m] = col(R, 0)


def scale_skirt_cloth(cv, info):
    m = on_body(poly((24.5, 86), (46.5, 86), (51, 93), (52.5, 103), (45, 105), (35.5, 103), (26, 105), (18.5, 103), (20, 93)), info)
    if not is_front(info):
        cv.paint(m, R, shade=False)
        return
    drape(cv, info, m)
    _scales(cv, m, 19, 53, 90, 103)
    cv.px[line([(19, 102), (26, 104), (35.5, 102), (45, 104), (52, 102)]) & m] = col(G, 0)


def sash(cv, clip, dx=0, dy=0, squeeze=1.0):
    """The gold cloth down her front with its red signs."""
    at = lambda *pts: [(35.5 + dx + (x - 35.5) * squeeze, y + dy) for x, y in pts]
    m = poly(*at((32, 88), (39, 88), (40, 109), (35.5, 113), (31, 109))) & clip
    cv.paint(m, G, rim=1)
    for pts in (((32, 108), (35.5, 111), (39, 108)), ((35.5, 93), (38, 96), (35.5, 99), (33, 96), (35.5, 93)),
                ((34, 102), (37, 102)), ((34, 105), (37, 105))):
        cv.px[line(at(*pts)) & m] = col(R, 1)


def scale_skirt_front(cv, info):
    scale_skirt_cloth(cv, info)
    sash(cv, on_body(np.ones((H, W), bool), info))


def front_edge(info, y0, y1):
    """The column her front runs along in profile and turning, about the middle of some rows (she faces left)."""
    m = ad.hips_of(info) & ~md.kicked(info) & band(y0, y1, info.sd[1])
    ys, xs = np.nonzero(m)
    return (int(np.median([xs[ys == y].min() for y in np.unique(ys)])), int(np.median([xs[ys == y].max() for y in np.unique(ys)]))) if len(xs) else None


def middle(info, y0, y1):
    """The column the middle of her front has come round to, about some rows of her hips; and her width there."""
    span = front_edge(info, y0, y1)
    return (span[0] + max(0.07, (1 - math.sin(turned(info))) / 2) * (span[1] - span[0]), span) if span else (None, None)


def scale_skirt_masks(cv, info):
    painted = ry.skirt_masks(cv, info, scale_skirt_cloth) & ~arms_of(info)
    dy = info.sd[1]
    x, span = middle(info, 86, 92)
    t = Canvas()
    if span:                                                    # the scales are all one size; the pattern turns with her
        _scales(t, np.ones((H, W), bool), int(round(x)) - 33, W, 90 + dy, 104 + dy)
        inside = painted & ~lo.is_mat(cv.px, R, (3,)) & (t.px[..., 3] > 0)
        cv.px[inside] = t.px[inside]
    for c in np.nonzero(painted.any(0))[0]:                     # gold along the hem, wherever it hangs
        low = np.nonzero(painted[:, c])[0].max()
        if low >= 99 + dy and painted[low - 1, c]:
            cv.px[low - 1, c] = col(G, 0)
    if span:
        sash(cv, ~arms_of(info), dx=x - 35.5, dy=dy, squeeze=max(0.6, math.cos(turned(info))))


def coin_belt_front(cv, info):
    free = on_body(np.ones((H, W), bool), info)
    cv.paint(poly((24.5, 84), (35.5, 87), (46.5, 84), (46.8, 88), (35.5, 91), (24.2, 88)) & free, INK, rim=1)
    cv.px[line([(25, 85), (35.5, 88), (46, 85)]) & free] = col(G, 1)
    cv.paint(ell(32.8, 85, 38.2, 91), G, rim=1)                 # an old coin with its square hole
    cv.px[box(35, 87, 36, 88)] = col(INK, 3)
    charm(cv, 27, 90, free)


def charm(cv, x, y, free):
    cv.px[box(x, y, x, y + 5) & free] = col(G, 0)
    cv.paint(ell(x - 1.4, y + 5, x + 1.6, y + 8) & free, G, rim=1)
    cv.paint(rect(x - 1, y + 8, x + 1, y + 15) & free, INK, rim=1)


def _belt_masks(cv, info, coin):
    dy = info.sd[1]
    wk.strip(cv, info, INK, 84, 88)
    seen = ad.hips_of(info) & ~md.kicked(info)
    cv.px[seen & band(86, 86, dy)] = col(G, 1)
    span = front_edge(info, 84, 88)
    if span:
        x = span[0] + (1.5 if info.joints is not None else 0.3 * (span[1] - span[0]))
        coin(cv, x, 87 + dy, 2.0 if info.joints is not None else 2.6)
    return span


def coin_belt_masks(cv, info):
    """The belt dips to the coin at her front; the charm hangs on her right."""
    dy = info.sd[1]
    x, span = middle(info, 84, 88)
    if not span:
        return
    hips = ad.hips_of(info) & ~md.kicked(info) & ~arms_of(info)
    solid = hips | part(info, "torso", "bust") & ~arms_of(info)
    at = Round(cv, info, solid, poly((24.5, 80), (46.5, 80), (46.5, 110), (24.5, 110)), over=hips & band(80, 100, dy))
    ends = at.across(86 + dy)
    for c, u in ends.items():
        top = 84 + dy + int(round(3 * (1 - abs(u))))
        for y in range(top, top + 5):
            if solid[y, c]:
                edge = y == top + 4 or c in (min(ends), max(ends))
                cv.px[y, c] = col(G, 1) if y == top + 2 else col(INK, 3 if edge else 0 if y == top else 1)
    charm_at = at.place(27, 90)
    if charm_at and abs(charm_at[1]) < 1.2:
        charm(cv, int(round(charm_at[0])), 90 + dy, ~arms_of(info))
    r = 2.0 if info.joints is not None else 2.6
    cv.paint(ell(x - r, 85 + dy, x + r, 91 + dy) & ~arms_of(info), G, rim=1)
    cv.px[88 + dy - 1:88 + dy + 1, int(round(x - 0.3))] = col(INK, 3)


def wraps_front(cv, info):
    done = cloth(cv, info.arms & band(74, 85), INK)
    cv.px[done & (band(75, 75) | band(84, 84))] = col(G, 1)
    cv.px[done & band(79, 79)] = col(R, 0)


def wraps_masks(cv, info):
    done = cloth(cv, ad.along_arm(info, 0.5, 0.76), INK)
    for at, mat, tone in ((0.51, G, 1), (0.61, R, 0), (0.71, G, 1)):
        cv.px[done & ad.along_arm(info, at, at + 0.035)] = col(mat, tone)


def back_wraps(cv, info):
    ys = np.nonzero(info["hands"].any(1))[0]
    if len(ys):
        top = int(ys[0])
        m = info["arms"] & md.rows(top - 10, top - 1)
        cloth(cv, m, INK)
        cv.px[m & (md.rows(top - 10, top - 10) | md.rows(top - 1, top - 1))] = col(G, 1)
        cv.px[m & md.rows(top - 6, top - 6)] = col(R, 0)


def fan_piece(cv, view, head):
    """A gold band with a small open fan over her brow and a pin with a red tassel at each side."""
    ring, up, pins = ht._Ring(view), Canvas(), Canvas()
    drops = []
    for theta in (-90, 90):
        if ring.facing(theta) < -0.2:
            continue
        x = ring.x(theta)
        y = ring.base(x) - 1
        dx = 6 * math.sin(math.radians(theta - ring.phi)) + (6 if view == "side" else 0)
        pins.paint(poly((x - 1, y - 1.5), (x + dx, y - 4), (x + 1, y + 1)), G, rim=1)
        drops.append((x + dx, y - 3))
    x = ring.x(0)
    y = ring.base(x) - 1
    w = max(0.42, abs(math.cos(math.radians(ring.phi))))
    lean = ring.slope * 4
    rim = [(x + lean - 6 * w, y - 6), (x + lean - 3 * w, y - 8), (x + lean, y - 9), (x + lean + 3 * w, y - 8), (x + lean + 6 * w, y - 6)]
    up.paint(poly((x - 3.5 * w, y), *rim, (x + 3.5 * w, y)), R, rim=1)
    fan = up.px[..., 3] > 0
    for end in rim[1:4]:
        up.px[line([(x, y - 1), end]) & fan] = col(G, 2)
    up.px[line(rim) & fan] = col(G, 0)
    ht._horn_front(up, view, head, R)
    cv.blit(up)
    if view == "back":
        ht._skull_before(cv, ring)
    ring.band(cv, G, 2)
    cv.blit(pins)
    for bx, by in drops:
        bx, by = int(round(bx)), int(round(by))
        cv.paint(poly((bx - 0.8, by + 1), (bx + 0.8, by + 1), (bx + 1.6, by + 9), (bx - 1.6, by + 9)), R, rim=1)
        cv.px[by + 2, bx - 1:bx + 2] = col(G, 0)
    ring.stone(cv, G, 0, 1.8, 1.8, 1.0)


def back_scale_top(cv, info):
    cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 60), R)
    cv.paint(poly((30.5, 41), (40.5, 41), (41, 46), (30, 46)), R, rim=1)
    cv.px[box(31, 45, 40, 45)] = col(G, 1)
    cv.px[info["torso"] & md.rows(60, 60)] = col(G, 0)
    cv.px[info["torso"] & md.rows(58, 58)] = col(G, 2)
    cv.px[line([(35.5, 48), (35.5, 57)])] = col(R, 2)


def back_scale_skirt(cv, info):
    m = poly((25, 69), (46, 69), (51.5, 78), (53.5, 88), (45, 90), (35.5, 88), (26, 90), (17.5, 88), (19.5, 78))
    cv.paint(m, R)
    _scales(cv, m, 18, 53, 74, 88)
    cv.px[line([(18, 87), (26, 89), (35.5, 87), (45, 89), (53, 87)]) & m] = col(G, 0)


def _back_belt(cv, info):
    cv.paint(poly((24, 67), (47, 67), (48, 71.5), (23, 71.5)), INK, rim=1)
    cv.px[box(24, 69, 47, 69)] = col(G, 1)


def back_coin_belt(cv, info):
    _back_belt(cv, info)


# ------------------------------------------------------------------------------- the lion dancer
def vest_body(cv, info):
    m = on_body(poly((26, 60), (31, 59), (35.5, 65), (40, 59), (45, 60), (46.5, 65), (46.5, 72), (44, 79), (27, 79), (24.5, 72),
                     (24.5, 65)), info)
    cv.paint(m, G)
    for y in range(68, 78, 3):
        for x in range(25 + (y % 2) * 2, 46, 4):
            cv.px[line([(x, y), (x + 1, y + 1), (x + 3, y + 1), (x + 4, y)]) & m] = col(G, 2)
    cv.paint(on_body(poly((29.5, 59.5), (31.5, 59), (35.5, 64.5), (39.5, 59), (41.5, 59.5), (35.5, 68)), info), R, outline=False, rim=1)


def _teeth(at, low, deep=3):
    """A shaggy edge: how far down each place hangs (at = columns or places across)."""
    return low + np.array((0, 0.4 * deep, deep, 0.4 * deep, 0))[np.asarray(at) % 5]


def vest_front(cv, info):
    vest_body(cv, info)
    if not is_front(info):
        return
    stump = stumps(cv, info)
    arm = grow(grow(info.arms)) & (cv.px[..., 3] > 0) | (grow(info.arms) & band(57, 72)) | stump
    out = outward()
    cap = arm & (_YY >= 57) & (_YY <= 65) & (out >= 6)
    fringe = grow(arm) & (_YY >= 64) & (_YY <= _teeth(out, 67)) & (out >= 7) & ~info.hands
    cv.paint(cap, R, rim=1)
    cv.paint(fringe, FUR, rim=1)


def vest_masks(cv, info):
    wrap(cv, info, vest_body)
    for mine in ry.arm_pieces(info):
        dye(cv, ad.along_arm(info, 0.0, 0.2) & mine, R)
        fringe = ad.along_arm(info, 0.17, 0.36) & mine
        ys, xs = np.nonzero(fringe)
        if not len(xs):
            continue
        fringe &= ~(ad.along_arm(info, 0.29, 0.36) & ((_XX - xs.min()) % 3 == 0))
        t = Canvas()
        t.paint(fringe, FUR, rim=1)
        keep = (t.px[..., 3] > 0) & grow(mine) & ((cv.px[..., 3] == 0) | mine)
        cv.px[keep] = t.px[keep]


SHAG = ((98, G), (105, FUR), (111, G))


def lion_trousers_front(cv, info):
    wk.cover(cv, info, R, 114)
    for k, side in enumerate(BOTH):
        lift = info.lift_l if k == 0 else info.lift_r
        leg = side(poly((25, 88), (35, 88), (34, 97), (32.4, 104), (32.4, 114), (20.5, 114), (19.5, 103), (20.5, 94)))
        leg = on_body(leg & (_YY <= 114 - lift), info)
        cv.paint(leg, R)
        out = outward()
        for y, mat in SHAG:
            row = _YY + lift
            shag = grow(leg) & (row >= y) & (row <= _teeth(out, y + 2)) & (row <= 115)
            cv.paint(on_body(shag, info), mat, rim=1)


def lion_trousers_masks(cv, info):
    """The shaggy rows run round each leg wherever it is in the step: measured in pixels along its bones."""
    wk.cover_masks(cv, info, R, 112 if getattr(info, "legs", None) else 114, top=84)
    hidden = arms_of(info) | part(info, "torso", "bust") | md.kicked(info)
    for k, name in ((1, "far_leg"), (0, "near_leg")):
        leg = part(info, name)
        if not leg.any():
            continue
        if getattr(info, "legs", None):
            joints = info.legs[k]
            row, across = wk.along_whole_leg(joints)
            thigh, shin = (math.dist(joints[i], joints[i + 1]) for i in (0, 1))
            down = np.where(row < 110, (row - wk.HIP) / 13.0 * thigh, thigh + (row - 110) / 7.0 * shin)
            down[row < -50] = -99
            rows_ = ((0.2 * thigh, G), (0.62 * thigh, FUR), (thigh + 3.0, G))
            top, end = 0.1 * thigh, thigh + 7.0
        else:
            down, across = _YY - info.sd[1] + 0.0, _XX
            rows_, top, end = SHAG, 97, 114
        leg = leg & (down > -50)
        r, a = np.where(leg, down, -99.0), np.floor(np.where(leg, across, 0)).astype(int)
        for dx in (1, -1):                                      # a little wider than the leg
            near = lo.moved(leg, (dx, 0)) & (r < -50)
            r[near], a[near] = np.roll(down, dx, axis=1)[near], np.floor(np.roll(across, dx, axis=1)).astype(int)[near] + dx
        wide = (r >= top) & (r <= end) & ~hidden
        t = Canvas()
        t.paint(wide, R)
        for at, mat in rows_:
            t.paint(wide & (r >= at) & (r < _teeth(a, at + 2.5, 2.5)), mat, outline=False, rim=1)
        fresh = (t.px[..., 3] > 0) & ~hidden & ((r > -50) | (cv.px[..., 3] == 0) | part(info, "far_leg", "near_leg"))
        fresh &= wide | ~(part(info, name) & (down < top))      # no line across the thigh where the rows begin
        if name == "far_leg":
            fresh &= ~part(info, "near_leg")
        cv.px[fresh] = t.px[fresh]


def lion_belt_front(cv, info):
    free = on_body(np.ones((H, W), bool), info)
    cv.paint(poly((25, 84), (46, 84), (47, 89), (24, 89)) & free, INK, rim=1)
    cv.px[box(25, 86, 46, 86) & free] = col(G, 0)
    cv.paint(ell(32.5, 83, 38.5, 90), R, rim=1)
    cv.paint(ell(34, 84.5, 37, 88.5), G, rim=1)
    ll.tassel(cv, 35, 90, 7, mat=G, bead=R)


def lion_belt_masks(cv, info):
    def knot(cv, x, y, r):
        ll.tassel(cv, int(round(x)), y + 3, 6, mat=G, bead=R)
        cv.paint(ell(x - r, y - 3.5, x + r, y + 3.5), R, rim=1)
        cv.paint(ell(x - r + 1.4, y - 1.6, x + r - 1.4, y + 1.6), G, outline=False, rim=1)
    _belt_masks(cv, info, knot)


def cuffs_front(cv, info):
    done = cloth(cv, info.arms & band(78, 84), R)
    cv.px[done & band(84, 84)] = col(R, 3)
    fur = grow(info.arms & band(77, 79)) & ~info.hands & ~(info.tailm & ~grow(info.arms))
    if (info.arms & band(77, 79)).any():
        cv.paint(fur, FUR, rim=1)


def cuffs_masks(cv, info):
    cloth(cv, ad.along_arm(info, 0.6, 0.75), R)
    for mine in ry.arm_pieces(info):
        fur = ad.along_arm(info, 0.56, 0.66) & mine
        if fur.any():
            t = Canvas()
            t.paint(grow(fur), FUR, rim=1)
            keep = (t.px[..., 3] > 0) & (mine | (cv.px[..., 3] == 0) | part(info, "torso", "bust", "near_leg", "tail")) & ~(arms_of(info) & ~mine)
            cv.px[keep] = t.px[keep]


def lion_cap(cv, view, head):
    """The lion's face as a cap: eyes over her brow, ears at the sides, a pompom on top, a shaggy fur rim."""
    ring = ht._Ring(view)
    behind = view == "back"
    t = ht._cloth_dome(ring, R, 9.5, full=2.5)
    if behind:                                                  # it comes on down round the back of her head
        cap = t.px[..., 3] > 0
        xs = np.nonzero(cap.any(0))[0]
        for x in xs[1:-1]:
            ys = np.nonzero(cap[:, x])[0]
            cap[ys.max():int(round(ring.base(x))) + ht._sag(x, xs[0], xs[-1], 4.0) + 1, x] = True
        t = Canvas()
        t.paint(cap, R)
    top = int(np.nonzero((t.px[..., 3] > 0).any(1))[0][0])
    crown = int(round(np.median(np.nonzero(t.px[top, :, 3])[0])))
    ears, far = Canvas(), Canvas()
    for theta in (-95, 95):
        if ring.facing(theta) < -0.6:
            continue
        x, s = ring.x(theta), math.sin(math.radians(theta - ring.phi))
        y = ring.base(x) - 4
        o = 1 if theta > 0 else -1
        s = max(0.3, abs(s)) * o
        ear = poly((x - 1.5 * o, y - 4), (x + 1.5 * o, y), (x + 7 * s + 0.5 * o, y - 4), (x + 6.5 * s, y - 9))
        mine = far if ring.facing(theta) < -0.2 else ears       # the far one stands behind the cap
        mine.paint(ear, G, rim=1)
        if not behind:
            mine.px[line([(x + 1.5 * s, y - 3), (x + 5 * s, y - 6)]) & ear] = col(R, 1)
    cv.blit(far)
    if behind:
        cv.blit(ears)
    ht.set_on(cv, t, view, head, int(min(ring.ys)) - 3, ring_tone=col(R, 3))
    if not behind:
        face = Canvas()
        for theta in (-27, 27):
            f = ring.facing(theta)
            if f < 0.2:
                continue
            x = ring.x(theta)
            y = ring.base(x) - 6.5
            r = 2.6 * max(0.6, f)
            face.paint(ell(x - r, y - 2.6, x + r, y + 2.6), FUR, rim=1)
            px, py = int(round(x - 0.5 - (0.8 if ring.phi else 0))), int(round(y))
            face.px[py:py + 2, px:px + (2 if f > 0.8 else 1)] = col(INK, 3)
            face.px[line([(x - r, y - 3.6), (x + r, y - 3.6)])] = col(G, 0)
        cv.blit(face)
        ring.stone(cv, G, 0, 1.5, 1.5, 4.2)
        cv.blit(ears)
    cv.px[top - 2:top, crown] = col(G, 1)
    ball = box(crown - 2, top - 6, crown + 2, top - 2)
    ball[[top - 6, top - 6, top - 2, top - 2], [crown - 2, crown + 2, crown - 2, crown + 2]] = False
    cv.paint(ball, R, rim=1)
    lip = Canvas()
    for x in range(ring.xs[0] - 1, ring.xs[-1] + 2):
        y = int(round(ring.base(x))) + (ht._sag(x, ring.xs[0], ring.xs[-1], 4.0) if behind else 0)
        lip.px[y - 2:y + 1 + (1 if behind and x % 3 == 0 else 0), x] = col(FUR, 1)
        lip.px[y - 2, x] = col(FUR, 0)
        if x % 3 == 1:
            lip.px[y, x] = col(FUR, 2)
    m = lip.px[..., 3] > 0
    lip.px[grow(m) & ~m] = col(FUR, 3)
    cv.blit(lip)


def back_vest(cv, info):
    cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 62), G)
    for y in range(47, 60, 3):
        for x in range(24 + (y % 2) * 2, 47, 4):
            cv.px[line([(x, y), (x + 1, y + 1), (x + 3, y + 1), (x + 4, y)]) & info["torso"]] = col(G, 2)
    cv.px[info["torso"] & md.rows(62, 62)] = col(G, 3)
    cv.paint(info["arms"] & md.rows(md.SHOULDERS, 50), R, rim=1)
    out = outward()
    cv.paint(grow(info["arms"]) & (_YY >= 49) & (_YY <= _teeth(out, 52)) & (out >= 7), FUR, rim=1)


def back_lion_trousers(cv, info):
    m = (info["torso"] | info["legs"]) & md.rows(68, 99)
    cloth(cv, m, R)
    cv.px[line([(35.5, 76), (35.5, 99)]) & m] = col(R, 3)
    out = outward()
    for y, mat in ((82, G), (89, FUR), (95, G)):
        cv.paint(grow(m) & (_YY >= y) & (_YY <= _teeth(out, y + 2)) & (out >= 1), mat, rim=1)


def back_cuffs(cv, info):
    ys = np.nonzero(info["hands"].any(1))[0]
    if len(ys):
        top = int(ys[0])
        cloth(cv, info["arms"] & md.rows(top - 6, top - 1), R)
        cv.paint(grow(info["arms"] & md.rows(top - 8, top - 6)), FUR, rim=1)


def bent_shag(cv, info):
    ad.bent_trousers(R, INK)(cv, info)
    rim = info["rim"]
    legs = info["hips"]
    for y, mat in ((rim + 5, G), (rim + 11, FUR), (rim + 17, G)):
        cv.paint(legs & (_YY >= y) & (_YY <= _teeth(_XX, y + 2)), mat, rim=1)


def _hat_behind(draw):
    return lambda cv, ctx: draw(cv, "back", ctx.head)


PIECES = [                                                      # id, slots, front, side and turn, arm parts, arms in front
    ("plum_dress", "top bottom", dress_front, dress_masks, dict(upper=(R, 0.45)), True),
    ("festive_bangles", "arms", bangle_front, bangle_masks, dict(fore=(G, 0.75, 0.92)), False),
    ("scale_top", "top", scale_top_front, scale_top_masks, None, False),
    ("scale_skirt", "bottom", scale_skirt_front, scale_skirt_masks, None, True),
    ("coin_belt", "waist", coin_belt_front, coin_belt_masks, None, True),
    ("festive_wraps", "arms", wraps_front, wraps_masks, dict(fore=(INK, 0.25, 0.92)), False),
    ("lion_vest", "top", vest_front, vest_masks, dict(upper=(R, 0.4)), False),
    ("lion_trousers", "bottom", lion_trousers_front, lion_trousers_masks, None, True),
    ("lion_belt", "waist", lion_belt_front, lion_belt_masks, None, True),
    ("lion_cuffs", "arms", cuffs_front, cuffs_masks, dict(fore=(FUR, 0.55, 0.85)), False),
    ("lucky_knot", "tail", knot_front, knot_masks, None, False),
]
HEADS = {"hair_peony": peony_views(), "fan_piece": ht.views(fan_piece), "lion_cap": ht.views(lion_cap)}

BACK_BODY = {"plum_dress": back_dress, "festive_bangles": back_bangle, "scale_top": back_scale_top, "scale_skirt": back_scale_skirt,
             "coin_belt": back_coin_belt, "festive_wraps": back_wraps, "lion_vest": back_vest, "lion_trousers": back_lion_trousers,
             "lion_belt": back_coin_belt, "lion_cuffs": back_cuffs}
BACK_OVER_TAIL = {"lucky_knot": back_knot}
BACK_BENT = {"plum_dress": md.bent_skirt(R, G, R, False), "scale_skirt": md.bent_skirt(R, G, R, True), "coin_belt": ad.bent_belt(INK),
             "lion_trousers": bent_shag, "lion_belt": ad.bent_belt(INK)}
BACK_HEADS = {"hair_peony": back_peony, "fan_piece": _hat_behind(fan_piece), "lion_cap": _hat_behind(lion_cap)}
SETS = {
    "lunar_eve": ["hair_peony", "plum_dress", "festive_bangles", "lucky_knot"],
    "lunar_days": ["fan_piece", "scale_top", "scale_skirt", "coin_belt", "festive_wraps", "lucky_knot"],
    "lunar_lanterns": ["lion_cap", "lion_vest", "lion_trousers", "lion_belt", "lion_cuffs", "lucky_knot"],
}
