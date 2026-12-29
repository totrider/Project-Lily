"""The adventure sets as single pieces in every view: ranger, warrior, mage (front designs as approved on the
lily_wardrobe2 sheet). Built like lily_modern: a front painter per body piece, and a mask painter that lays it on a side
or turn frame."""
import os

import numpy as np
from PIL import Image

import lily_base2 as lb
import lily_modern as md
import lily_nods as nods
import lily_outfits as lo
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect
from lily_modern import H, SH, W, arms_of, band, cloth, col, front_legs, legs_of, on_body, part, put, wrap

box = lo.box
MAT.update({
    "brass": ("ffe6a0", "d9ab48", "a67a26", "57390c"),
    "homespun": ("c8a57c", "a07c54", "76593a", "3c2b1a"),
    "tunic": ("7fbd5c", "559238", "3a6a26", "1c3812"),
    "boot": ("9a6a44", "74492c", "4f301c", "241409"),
    "plum2": ("7a54a8", "573685", "3d245f", "1d0f33"),
})


def tail_of(info):
    return part(info, "tail") & ~part(info, "torso", "near_leg")


def hips_of(info):
    """Everything from the belt down that trousers cover, not her arms or the tail behind her."""
    return (part(info, "torso", "bust", "near_leg", "far_leg")) & ~arms_of(info)


def along_arm(info, start, end):
    """The stretch of her arms between two fractions from shoulder to fingertips: it follows a swung or bent arm, which
    a band of rows does not."""
    out = np.zeros((H, W), bool)
    yy, xx = np.mgrid[0:H, 0:W]
    shows = arms_of(info)
    for name in ("far_arm", "near_arm"):
        arm = part(info, name)
        ys, xs = np.nonzero(arm)
        if not len(ys):
            continue
        sx, sy = float(np.median(xs[ys <= ys.min() + 5])), float(ys.min() + 3)
        d = np.hypot(xx - sx, yy - sy)
        d /= d[arm].max()
        out |= arm & shows & (d >= start) & (d < end)
    return out


def sleeve(cv, info, mat, start, end, edge=None):
    done = cloth(cv, along_arm(info, start, end), mat)
    cv.px[done & along_arm(info, end - 0.07, end)] = col(mat, 3) if edge is None else edge
    return done


# ------------------------------------------------------------------------------- ranger
def tunic_front(cv, info):
    m = poly((26, 60), (31, 57.5), (35.5, 63), (40, 57.5), (45, 60), (47, 68), (43.5, 78), (47, 92), (24, 92), (27.5, 78), (24, 68))
    cv.paint(on_body(m, info), "tunic")
    sleeve = (grow(info.arms) | ell(21, 59, 30, 68) | ell(41, 59, 50, 68)) & band(58, 74)
    cloth(cv, sleeve, "tunic")
    cv.px[grow(info.arms) & band(73, 74) & lo.is_mat(cv.px, "tunic")] = col("tunic", 3)
    for y in (64, 67, 70):
        put(cv, [(34, y), (37, y), (35, y + 1), (36, y + 1)], "homespun", 0)
    cv.px[on_body(line([(35.5, 80), (35.5, 91)]), info)] = col("tunic", 3)
    cv.px[on_body(line([(24.5, 90), (46.5, 90)]), info)] = col("brass", 1)


def tunic_masks(cv, info):
    wrap(cv, info, tunic_front)
    sleeve(cv, info, "tunic", 0.0, 0.42)


def belt_front(cv, info):
    cv.paint(on_body(rect(25.5, 79, 45.5, 83.5), info), "boot", rim=1)
    cv.paint(rect(33.5, 78.5, 37.5, 84), "brass", rim=1)
    put(cv, [(35, 81), (36, 81)], "boot", 3)


def belt_pocket(cv, info, dx=0, dy=0):
    cv.paint(on_body(poly((43 + dx, 83 + dy), (49 + dx, 83 + dy), (50 + dx, 91 + dy), (43.5 + dx, 91 + dy)), info), "boot", rim=1)
    put(cv, [(46 + dx, 86 + dy)], "brass", 0)


def waistband(cv, info, mat, y0=82.5, y1=84.5):
    """The top edge of a bottom that is worn without a belt."""
    cv.paint(on_body(rect(25.5, y0, 45.5, y1), info), mat, rim=1)


def ranger_belt_front(cv, info):
    belt_front(cv, info)
    belt_pocket(cv, info)


def ranger_belt_masks(cv, info):
    wrap(cv, info, belt_front)
    info_ = lo.Ctx()
    info_.arms, info_.hands = arms_of(info), np.zeros((H, W), bool)
    belt_pocket(cv, info_, info.sd[0] + 1, info.sd[1])


def trouser_cloth(cv, mask):
    """The trousers' cloth: her pale belly under it does not show through as a lighter patch."""
    pale = lo.is_mat(cv.px, "cream", (0, 1))
    done = cloth(cv, mask, "homespun")
    cv.px[done & pale] = col("homespun", 1)


def trousers_front(cv, info):
    trouser_cloth(cv, on_body(front_legs(info, 83, False) & band(83, 119), info))        # from under the belt
    import lily_work as wk                                     # (it builds on this module)
    wk.two_legs(cv, "homespun", 96, 119)
    waistband(cv, info, "homespun")


def trousers_masks(cv, info):
    dy = info.sd[1]
    trouser_cloth(cv, hips_of(info) & band(80, 119, dy))
    wrap(cv, info, lambda c, i: waistband(c, i, "homespun"))


def bracers_front(cv, info):
    done = cloth(cv, info.arms & band(73, 83), "boot")
    cv.px[done & (band(73, 73) | band(83, 83))] = col("boot", 3)
    put(cv, [(x, y) for x, y in ((19, 75), (20, 75), (19, 79), (20, 79), (51, 75), (52, 75), (51, 79), (52, 79)) if done[y, x]],
        "brass", 1)


def bracers_masks(cv, info):
    done = sleeve(cv, info, "boot", 0.48, 0.82)
    cv.px[done & (along_arm(info, 0.56, 0.6) | along_arm(info, 0.69, 0.73))] = col("brass", 1)


def ranger_boots_front(cv, info):
    md.boot_front(cv, info, "boot", "homespun", "boot", 110, 114)


def ranger_boots_masks(cv, info):
    md.boot_masks(cv, info, "boot", "homespun", "boot", 8.0, 111)


def quiver(cv, dx=0, dy=0):
    t = Canvas()
    t.paint(poly((50, 48), (57, 51), (46, 78), (40, 75)), "boot")
    for x, y in ((52, 41), (56, 43), (59, 46)):
        t.px[line([(x - 2, y + 7), (x, y)])] = col("homespun", 1)
        t.paint(poly((x - 2, y + 1), (x, y - 3), (x + 2, y + 1)), "red2", rim=1)
    t.px[:] = np.roll(t.px, (dy, dx), axis=(0, 1))
    cv.blit(t)


def quiver_behind(cv):
    quiver(cv)


def strap_front(cv, info):
    cv.px[on_body(line([(27, 61), (43, 78)], 2), info)] = col("boot", 1)


def quiver_masks(cv, info):
    """In profile and turning: across her back, behind her near arm."""
    dx, dy = info.sd
    before = cv.px.copy()
    quiver(cv, dx - 1, dy + 2)
    keep = arms_of(info) & (before[..., 3] > 0)
    cv.px[keep] = before[keep]
    cv.px[line([(33 + dx, 61 + dy), (45 + dx, 72 + dy)], 2) & part(info, "torso", "bust") & ~arms_of(info)] = col("boot", 1)


def ranger_cap(cv, head):
    cv.paint(poly((25.5, 35), (35.5, 33.8), (45.5, 35), (45.5, 37), (35.5, 36), (25.5, 37)), "boot", rim=1)
    cv.paint(ell(34, 33.5, 37, 36.6), "brass", rim=1)
    cv.paint(poly((45, 35), (53, 24), (56, 23), (54, 30), (47, 37)), "tunic", rim=1)
    cv.px[line([(46, 35), (54, 25)])] = col("cream2", 1)


def side_ranger_cap(cv, info):
    cv.paint(poly((26, 39), (31, 36), (40, 36.5), (48, 40), (47.5, 42.5), (40, 39.5), (31, 39), (27, 41.5)), "boot", rim=1)
    cv.paint(ell(29, 35.5, 32.5, 39.5), "brass", rim=1)
    cv.paint(poly((41, 38), (50, 30), (58, 27), (55, 33), (44, 40.5)), "tunic", rim=1)
    cv.px[line([(42, 39), (55, 30)])] = col("cream2", 1)


# ------------------------------------------------------------------------------- warrior
def chest_front(cv, info):
    m = poly((25.5, 60), (31, 58), (35.5, 61), (40, 58), (45.5, 60), (47.5, 68), (43.5, 77), (27.5, 77), (23.5, 68))
    cv.paint(on_body(m, info), "steel")
    cv.px[on_body(line([(35.5, 61), (35.5, 76)]), info)] = col("steel", 2)
    cv.px[on_body(line([(26, 71), (31, 73), (35.5, 71), (40, 73), (45, 71)]), info)] = col("steel", 3)
    cv.px[line([(26, 60), (31, 58.5), (35.5, 61.5), (40, 58.5), (45, 60)])] = col("brass", 1)
    cv.paint(ell(33.5, 63.5, 37.5, 68), "red2", rim=1)
    cv.paint(on_body(poly((28, 77), (43, 77), (44.5, 83), (26.5, 83)), info), "boot", rim=1)


def plate_front(cv, info):
    chest_front(cv, info)
    for side in (lambda m: m, mirror):
        cv.paint(side(poly((17, 66), (19, 59), (25, 55.5), (31, 58), (30, 66), (24, 69))), "steel")
        cv.paint(side(poly((19, 58), (16, 51), (23, 56))), "steel", rim=1)
        cv.px[side(line([(18, 65), (24, 67), (29.5, 64)]))] = col("brass", 1)
        cv.px[side(line([(19, 61), (24, 63), (30, 60)]))] = col("steel", 3)


def pauldron(cv, arm, point):
    """A shoulder pad on the top of an arm's mask."""
    ys, xs = np.nonzero(arm)
    if not len(ys):
        return
    top = int(ys.min())
    cx = int(round(np.median(xs[ys <= top + 6])))
    cv.paint(ell(cx - 6, top - 1.5, cx + 6, top + 9) & box(0, 0, W, top + 8), "steel")
    if point:
        cv.paint(poly((cx - 1, top), (cx + 4, top - 7), (cx + 4, top + 1)), "steel", rim=1)
    cv.px[line([(cx - 5, top + 6), (cx, top + 7), (cx + 4, top + 6)])] = col("brass", 1)
    cv.px[line([(cx - 4, top + 3), (cx, top + 4), (cx + 4, top + 2)])] = col("steel", 3)


def plate_masks(cv, info):
    if info.joints is None:                                     # turning: the far shoulder, half behind her chest
        pauldron(cv, part(info, "far_arm"), False)
    wrap(cv, info, chest_front)
    pauldron(cv, part(info, "near_arm"), True)


def war_belt(cv, info):
    cv.paint(on_body(rect(25.5, 82, 45.5, 85.5), info), "brass", rim=1)


def war_belt_masks(cv, info):
    wrap(cv, info, war_belt)


def faulds_front(cv, info):
    waistband(cv, info, "steel", 83, 85.5)
    cv.paint(on_body(poly((31.5, 85), (39.5, 85), (40, 99), (35.5, 104), (31, 99)), info), "red2")
    cv.px[line([(31.5, 98), (35.5, 102.5), (39.5, 98)])] = col("brass", 1)
    for side in (lambda m: m, mirror):
        cv.paint(on_body(side(poly((22, 85), (30, 85), (30, 95), (25, 99), (19.5, 95))), info), "steel")
        cv.px[on_body(side(line([(20.5, 91), (29.5, 91)])), info)] = col("steel", 3)


def war_bottom_front(cv, info):
    cloth(cv, on_body(front_legs(info, 99, False) & band(99, 114), info), "tee")
    faulds_front(cv, info)


def war_bottom_masks(cv, info):
    dy = info.sd[1]
    cloth(cv, hips_of(info) & band(84, 114, dy), "tee")
    wrap(cv, info, lambda c, i: waistband(c, i, "steel", 83, 85.5))
    hips = part(info, "torso", "near_leg")
    ys, xs = np.nonzero(hips & band(92, 93, dy))
    if not len(ys):
        return
    before, front, cx = cv.px.copy(), int(xs.min()), int(round((xs.min() + xs.max()) / 2.0))
    cv.paint(poly((front - 1, 85 + dy), (front + 4, 85 + dy), (front + 3, 101 + dy), (front, 104 + dy), (front - 2, 100 + dy)), "red2")
    cv.px[line([(front - 2, 100 + dy), (front, 103 + dy), (front + 3, 100 + dy)])] = col("brass", 1)
    cv.paint(poly((cx - 4, 85 + dy), (cx + 5, 85 + dy), (cx + 6, 95 + dy), (cx + 1, 99 + dy), (cx - 4, 95 + dy)), "steel")
    cv.px[line([(cx - 3, 91 + dy), (cx + 5, 91 + dy)])] = col("steel", 3)
    keep = arms_of(info) & (before[..., 3] > 0)
    cv.px[keep] = before[keep]


def vambraces_front(cv, info):
    done = cloth(cv, info.arms & band(73, 84), "steel")
    cv.px[done & (band(73, 73) | band(84, 84))] = col("steel", 3)
    cv.px[done & band(78, 79)] = col("brass", 1)


def vambraces_masks(cv, info):
    done = sleeve(cv, info, "steel", 0.48, 0.84)
    cv.px[done & along_arm(info, 0.62, 0.69)] = col("brass", 1)


def shin_plate(cv, legs, y):
    """The same pointed guard as from the front, on the leading edge of a boot just drawn (she faces left)."""
    boot = legs & lo.is_mat(cv.px, "boot")
    xs = np.nonzero(boot[min(H - 1, y + 1)])[0]
    if len(xs):
        x = int(xs[0]) + 1
        cv.paint(poly((x, y), (x + 5, y), (x + 5, y + 3), (x + 2.5, y + 6), (x, y + 3)) & grow(boot), "steel", rim=1)


def greaves_front(cv, info):
    md.boot_front(cv, info, "boot", "brass", "boot", 109, 130)
    for flip, lift in ((False, info.lift_l), (True, info.lift_r)):
        m = poly((24.5, 109 - lift), (30.5, 109 - lift), (29.6, 115 - lift), (27.5, 117 - lift), (25.4, 115 - lift))
        cv.paint(mirror(m) if flip else m, "steel", rim=1)


def greaves_masks(cv, info):
    top = 109 + info.sd[1]
    cuff = md.shin_bands(info, (5.0, 7.2)) if getattr(info, "legs", None) else band(top, top + 1)
    none = np.zeros((H, W), bool)
    for name in ("far_leg", "near_leg"):
        mask = md.shin_of(info, 5.0, top) & part(info, name)
        md.footwear(mask, cv, "boot", cuff, "brass", none, "boot")
        ys = np.nonzero((mask & cuff).any(1))[0]
        shin_plate(cv, mask | lo.moved(mask, (-1, 0)), int(ys.min()) + 2 if len(ys) else top + 2)


def along_tail(tail, flip):
    """For every pixel of her tail: how far it is from the root, walking inside the tail."""
    ys, xs = np.nonzero(tail)
    root = xs.max() if flip else xs.min()
    d = np.full((H, W), np.inf)
    d[tail & (np.abs(np.mgrid[0:H, 0:W][1] - root) <= 1)] = 0.0
    for _ in range(120):
        new = d.copy()
        for dy, dx, step in ((0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.4), (1, -1, 1.4), (-1, 1, 1.4), (-1, -1, 1.4)):
            new = np.minimum(new, np.roll(d, (dy, dx), axis=(0, 1)) + step)
        new[~tail] = np.inf
        if np.array_equal(new, d):
            break
        d = new
    return d


PLATES = 4          # as many in every view


def spine(tail, flip):
    """The line down the middle of her tail from the root: points, the direction at each and half the width there."""
    d = along_tail(tail, flip)
    yy, xx = np.mgrid[0:H, 0:W]
    pts, half = [], []
    for a in np.arange(0.0, d[np.isfinite(d)].max(), 2.0):
        m = tail & (d >= a) & (d < a + 2)
        if m.any():
            pts.append((xx[m].mean() + 0.5, yy[m].mean() + 0.5))
            half.append(m.sum() / 4.0)
    pts, half = np.array(pts), np.array(half)
    for _ in range(3):
        pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
        half[1:-1] = (half[:-2] + 2 * half[1:-1] + half[2:]) / 4
    return pts, half


def tail_plates(cv, tail, flip=False, shows=None):
    """Hinged plates down the top of her tail: a few big scales, each pointed, lying over the next one and standing a
    little proud of the tail, with the bare underside below."""
    shows = tail if shows is None else shows                  # (part of it may be behind her: the plates are not moved)
    if tail.sum() < 12:
        return
    pts, half = spine(tail, flip)
    if len(pts) < 3:
        return
    length = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))))

    def at(s_, u):
        """The point s_ along the spine and u to the side of it, u > 0 toward the top of the tail."""
        i = int(np.clip(np.searchsorted(length, s_) - 1, 0, len(pts) - 2))
        t = (pts[i + 1] - pts[i]) / max(1e-6, length[i + 1] - length[i])
        n = np.array((t[1], -t[0]))
        if n[1] > 0:
            n = -n
        h = float(np.interp(s_, length, half))
        p_ = pts[i] + t * (s_ - length[i]) + n * u * h
        return (float(p_[0]), float(p_[1]))

    end = length[-1] - 3                                       # the very tip stays bare
    n = PLATES
    step = end / n
    t = Canvas()
    for i in reversed(range(n)):                               # from the tip, so each lies over the one after it
        a, b = i * step, (i + 1) * step
        t.paint(poly(at(a, 1.0), at(b - 0.5, 1.85), at(b, 1.0), at(b + 2.5, 0.1), at(b - 1.0, -0.45), at(a, -0.35)),
                "steel", rim=1)                                 # rising to its end: a saw-tooth back
        edge = line([at(b - 1.3, 1.15), at(b + 1.0, 0.15), at(b - 2.2, -0.3)])     # gold round its point, like her armour
        t.px[edge & (t.px[..., 3] > 0)] = col("brass", 1)
    keep = grow(grow(shows)) & ((cv.px[..., 3] == 0) | md.skin(cv))       # not over her hips or their plates
    m = keep & (t.px[..., 3] > 0)
    cv.px[m] = t.px[m]


def tail_front(cv, info):
    tail_plates(cv, info.tail_whole, shows=info.tailm)


def tail_masks(cv, info):
    tail_plates(cv, part(info, "tail"))


def helm(cv, head):
    """Open helm: a low dome over her horns, a brow plate above the eyes, a guard down each cheek."""
    dome = poly((25, 37), (25.5, 32), (30, 29), (35.5, 27.5), (41, 29), (45.5, 32), (46, 37))
    cv.paint(dome, "steel")
    cv.paint(poly((34, 25), (37, 25), (38, 35), (33, 35)), "red2", rim=1)
    cv.paint(poly((24.5, 35), (46.5, 35), (46.5, 37.4), (37.5, 37), (35.5, 39.5), (33.5, 37), (24.5, 37.4)), "brass", rim=1)
    for side in (lambda m: m, mirror):
        guard = side(poly((24, 36), (27.5, 37), (27, 45), (29, 52), (25, 50), (22.5, 43)))
        cv.paint(guard, "steel", rim=1)
        gold = side(poly((23, 39), (13, 30), (22, 43)))
        under = cv.px.copy()
        cv.paint(gold, "brass", rim=1)
        # no line where the gold meets the metal, as in profile: the plate runs right up to it
        seam = np.any(cv.px != under, axis=-1) & ~gold & grow(guard)
        cv.px[seam] = under[seam]
        cv.px[seam & np.all(under == col("steel", 3), axis=-1) & guard] = col("steel", 1)


# In profile and on the turned heads the dome sits lower over the skull and her near horn comes out through it.
def _horned(cv, t, horn):
    """Lay the helm over the head with the horn in front of it, a line round the horn."""
    t.px[(t.px[..., 3] > 0) & grow(horn) & ~horn] = col("steel", 3)
    t.px[horn] = 0
    cv.blit(t)


def brow_band(cv, pts):
    """The gold band round her brow: one thin curved piece, the same weight as from the front."""
    for dy, tone in ((-2, 3), (-1, 0), (0, 1), (1, 3)):
        cv.px[line([(x, y + dy) for x, y in pts])] = col("brass", tone)


# The gold spike in profile, pixel for pixel as the user drew it: (row, first column, tones), H G M D = light to line.
SPIKE = ((33, 56, "D"), (34, 53, "DDDHD"), (35, 50, "DDDHHHD"), (36, 46, "DDDDHHHHMD"), (37, 45, "DDHHHHMMDD"), (38, 42, "DDDHHHGGMMD"),
         (39, 40, "DDHHHHGGGMMD"), (40, 40, "HHHHHGGMMMD"), (41, 40, "HHHGGGMMDD"), (42, 40, "GGGGMMMD"),
         (43, 41, "GMMMMD"), (44, 42, "MMM"))


def cheek_guard(cv, dx=0, dy=0, plate=0.0):
    """The cheek guard in profile with its gold spike: the spike's fat rounded root lies over the plate with no line
    between the two; it is outlined only where it leaves it. (plate = how far the blade sits right of the spike's place)"""
    blade = poly(*[(x + dx + plate, y + dy) for x, y in ((36.5, 39), (43, 38.5), (45, 42), (44.5, 46), (41.5, 49.5),
                                                        (35.5, 54), (37.5, 49), (36.5, 44))])
    cv.paint(blade, "steel", rim=1)
    for y, x, tones in SPIKE:
        for k, tone in enumerate(tones):
            cv.px[y + dy, x + dx + k] = col("brass", "HGMD".index(tone))


def side_helm(cv, info):
    t = Canvas()
    t.paint(poly((27, 39.5), (28, 36), (31.5, 33), (37, 31.5), (42.5, 33), (46, 37), (46.5, 41.5), (43, 42),
                 (40, 40), (35, 39.5)), "steel")
    t.paint(poly((31, 33.5), (33.5, 29), (40, 27.5), (45, 30), (47, 34.5), (42.5, 33.5), (37, 32.5)), "red2", rim=1)
    _horned(cv, t, poly((35, 39), (39, 36), (44, 34.5), (48, 35), (49.5, 38), (45, 39), (40, 40.5), (36, 41)))
    brow_band(cv, ((27, 40), (30, 38), (36, 37.5), (42, 38)))
    cheek_guard(cv)


def turned_helm(dx, dy, panel):
    def go(cv, ctx):
        t = Canvas()
        m = dx - panel
        t.paint(poly((25.5 + dx, 40 + dy), (26 + dx, 34 + dy), (30 + dx, 30 + dy), (36 + dx, 28.5 + dy),
                     (42 + dx, 30 + dy), (46 + dx, 34 + dy), (46.5 + dx, 40 + dy), (38 + dx, 38 + dy),
                     (32 + dx, 38.5 + dy)), "steel")
        t.paint(poly((32 + m, 30 + dy), (34 + m, 26 + dy), (41 + m, 25 + dy), (45 + m, 27 + dy), (46 + m, 31 + dy),
                     (42 + m, 30 + dy), (37 + m, 29 + dy)), "red2", rim=1)             # the crest, swept back
        _horned(cv, t, md.turned_horn())
        brow_band(cv, ((26 + dx, 39.5 + dy), (30 + dx, 37.5 + dy), (36 + dx, 37 + dy), (42 + dx, 37.5 + dy),
                       (46 + dx, 39 + dy)))
        cheek_guard(cv, 4 + dx, dy, plate=0.5)
    return go


def far_wing(dx, dy):
    """The wing on the far side of a turned head: behind it, so only its end shows."""
    def go(cv, ctx):
        cv.paint(poly((29 + dx, 40 + dy), (17 + dx, 32 + dy), (28 + dx, 45 + dy)), "brass", rim=1)
        cv.paint(poly((23 + dx, 39 + dy), (28 + dx, 39.5 + dy), (27.5 + dx, 46 + dy), (30 + dx, 52 + dy), (25 + dx, 50 + dy),
                      (22 + dx, 44 + dy)), "steel", rim=1)                  # the far cheek guard: behind her head
    return go


def far_helm(cv, ctx):
    t = Canvas()
    side_helm(t, ctx)
    t.px[:] = np.roll(t.px, (-2, 4), axis=(0, 1))
    cv.blit(t)


def helm_views():
    return dict(head=helm, side=dict(head=side_helm),
                tq_head={"H20": (far_wing(1, -1), turned_helm(1, -1, 2)), "H2": (far_wing(3, -1), turned_helm(2, -1, 4)),
                         "H60": (None, far_helm)})


# ------------------------------------------------------------------------------- mage
def bodice_front(cv, info):
    m = poly((25.5, 60), (31, 58), (35.5, 68), (40, 58), (45.5, 60), (47, 69), (43.5, 79), (45, 84), (26, 84), (27.5, 79), (24, 69))
    cv.paint(on_body(m, info), "plum")
    cv.px[line([(31, 58), (35.5, 68), (40, 58)])] = col("brass", 1)
    cv.px[line([(30, 59), (35.5, 70), (41, 59)])] = col("brass", 2)
    cv.paint(on_body(rect(26, 79, 45, 84.5), info), "plum2", rim=1)
    cv.paint(ell(33.5, 79, 37.5, 84), "gem", rim=1)
    cv.paint(poly((24, 57), (33, 58), (35.5, 63), (38, 58), (47, 57), (50, 64), (40, 63), (35.5, 67), (31, 63), (21, 64)),
             "plum2", rim=1)                                    # the mantle
    cv.paint(ell(34, 61.5, 37, 65), "gem", rim=1)


def sleeves(cv, arm, cuff, hands):
    """The robe's sleeves over one arm: a dark line all round so they stand off the robe, a wide cuff with a gold hem,
    and her hand out below it."""
    cuff = cuff & ~hands
    cloth(cv, arm & ~hands, "plum")
    cv.paint(cuff, "plum", rim=1)
    both = (arm | cuff) & ~hands
    around = grow(both) & ~both & ~hands & (lo.is_mat(cv.px, "plum") | lo.is_mat(cv.px, "plum2") | lo.is_mat(cv.px, "brass"))
    cv.px[around] = col("plum2", 3)
    hem = cuff & ~lo.moved(cuff, (0, -1))                       # the lowest pixel of each column of the cuff
    cv.px[hem] = col("brass", 1)
    cv.px[lo.moved(hem, (0, -1)) & cuff] = col("brass", 2)


def robe_top_front(cv, info):
    bodice_front(cv, info)
    sleeves(cv, info.arms & band(58, 80), grow(grow(info.arms)) & band(73, 80), info.hands)


def robe_top_masks(cv, info):
    wrap(cv, info, bodice_front)
    for name in ("far_arm", "near_arm"):
        if not part(info, name).any():
            continue
        mine = part(info, name)
        arm = along_arm(info, 0.0, 0.74) & mine
        sleeves(cv, arm, grow(grow(along_arm(info, 0.56, 0.74) & mine)), along_arm(info, 0.74, 1.01) & mine)


def robe_skirt_front(cv, info):
    m = poly((26, 84), (45, 84), (51, 100), (55, 117), (16, 117), (20, 100))
    front = bool(info.hands.any())                  # (flat when it is to be wrapped: shading along a slant turns to dashes)
    cv.paint(on_body(m, info), "plum", shade=front)
    cv.paint(on_body(poly((32.5, 85), (38.5, 85), (41, 116), (30, 116)), info), "plum2", outline=False, shade=front, rim=1)
    for x0, x1 in ((27, 21), (44, 50)) if info.hands.any() else ():      # (slanted folds break up when wrapped)
        cv.px[on_body(line([(x0, 90), (x1, 114)]), info)] = col("plum", 2)
    cv.px[on_body(line([(32.5, 85), (30, 116)]) | line([(38.5, 85), (41, 116)]), info)] = col("brass", 1)
    cv.px[on_body(m & band(114, 115), info)] = col("brass", 1)
    for x, y in ((21, 108), (49, 106), (25, 98), (46, 95)):
        put(cv, [(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], "butter", 1)


def robe_skirt_masks(cv, info):
    wrap(cv, info, robe_skirt_front, loose=True, ragged=False)


def _front_gem(cv, over):
    over(cv)
    cv.px[line([(27.5, 39), (31, 36.5), (35.5, 36), (40, 36.5), (43.5, 39)])] = col("brass", 1)
    cv.paint(ell(34, 33, 37, 36.5), "gem", rim=1)


def hood_views():
    behind, over = lo.hood("plum", peak=True)

    def head(cv, h):
        _front_gem(cv, over)

    plain_side = lo.side_hood("plum")

    def side(cv, info):
        plain_side(cv, info)
        cv.px[line([(30.5, 37), (34, 39), (37.5, 42)])] = col("brass", 1)
        cv.paint(ell(31, 34.5, 34.5, 38), "gem", rim=1)

    def gemmed(over, x, y):                         # the same stone on the rim in every turned view
        def go(cv, ctx):
            over(cv, ctx)
            cv.paint(ell(x - 1.5, y - 1.5, x + 1.5, y + 1.5), "gem", rim=1)
        return go

    def turned(x, y, **kw):
        back, over = lo.hood("plum", **kw)
        return back, gemmed(over, x, y)

    return dict(head_back=behind, head=head, side=dict(head=side),
                tq_head={"H20": turned(35.5, 34, c=36.5, kl=0.9, kr=1.1, oc=35.5, okl=0.96, okr=0.98, dy=-1),
                         "H2": turned(34, 34, c=38.5, kl=0.85, kr=0.97, oc=34.5, okl=0.65, okr=0.87, dy=-1, wrap_from=36),
                         "H60": (lo.tq_hood_neck("plum", ((34, 48), (47, 48), (46.5, 51), (43, 55.5), (34, 56))),
                                 gemmed(lo.tq_hood_leaf("plum", -3), 30.5, 34))})


def cap_views():
    side = nods.seated(side_ranger_cap, 1)
    return dict(head=ranger_cap, side=dict(head=side), tq_head=nods.turn(ranger_cap, side))


# ------------------------------------------------------------------------------- from behind (the dive)
# Painters of (cv, info) for lily_dive_wear, as in lily_modern. From behind, what she carries on her left is on the
# viewer's left.
def _flip(mask_side, m):
    return mirror(m) if mask_side else m


def back_tunic(cv, info):
    cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 80), "tunic")
    cloth(cv, info["arms"] & md.rows(md.SHOULDERS, 57), "tunic")
    cv.px[info["arms"] & md.rows(57, 57)] = col("tunic", 3)
    cv.px[info["torso"] & md.rows(78, 78)] = col("brass", 1)
    cv.px[line([(35.5, 48), (35.5, 70)]) & info["torso"]] = col("tunic", 2)


def back_trousers(cv, info):
    m = md._shorts(cv, info, "homespun", 104)
    cv.px[m & md.rows(74, 74)] = col("homespun", 2)


def back_ranger_belt(cv, info):
    m = info["torso"]
    cv.px[m & md.rows(73, 73) | m & md.rows(77, 77)] = col("boot", 3)
    cv.paint(m & md.rows(74, 76), "boot", outline=False)


def back_war_belt(cv, info):
    cv.paint(info["torso"] & md.rows(66, 69), "brass", outline=False)


def bent_belt(mat):
    def go(cv, info):
        rim = info["rim"]
        cv.paint(info["hips"] & md.rows(rim - 9, rim - 7), mat, outline=False)
    return go


def _wrists(cv, info, mat):
    ys = np.nonzero(info["hands"].any(1))[0]
    if len(ys):
        top = int(ys[0])
        m = info["arms"] & md.rows(top - 10, top - 1)
        cloth(cv, m, mat)
        cv.px[m & (md.rows(top - 10, top - 10) | md.rows(top - 1, top - 1))] = col(mat, 3)
        cv.px[m & md.rows(top - 6, top - 5)] = col("brass", 1)


def back_bracers(cv, info):
    _wrists(cv, info, "boot")


def back_ranger_boots(cv, info):
    md._back_shoes(cv, info["legs"], "boot", "homespun", "boot", 13)


def back_quiver(cv, info):
    cv.px[line([(44, 61), (28, 78)], 2) & info["torso"]] = col("boot", 1)
    t = Canvas()
    quiver(t)
    cv.px[mirror(t.px[..., 3] > 0)] = t.px[:, ::-1][mirror(t.px[..., 3] > 0)]


def back_plate(cv, info):
    cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 72), "steel")
    cv.px[line([(35.5, 49), (35.5, 71)]) & info["torso"]] = col("steel", 2)
    cv.px[line([(27, 64), (35.5, 68), (44, 64)]) & info["torso"]] = col("steel", 3)
    cv.paint(info["torso"] & md.rows(73, 79), "boot", outline=False)
    yy, xx = np.mgrid[0:H, 0:W]
    for right in (False, True):
        arm = info["arms"] & ((xx >= 36) if right else (xx < 36))
        t = Canvas()
        pauldron(t, arm if right else mirror(arm), True)          # its spike points away from her
        px = t.px if right else t.px[:, ::-1]
        cv.px[px[..., 3] > 0] = px[px[..., 3] > 0]


def _plates(cv, y):
    for side in (False, True):
        m = _flip(side, poly((23, y), (32, y), (32, y + 10), (27, y + 14), (21, y + 10)))
        cv.paint(m, "steel", rim=1)
        cv.px[_flip(side, line([(22, y + 6), (31, y + 6)]))] = col("steel", 3)
    cv.paint(poly((24, y - 2), (47, y - 2), (47.4, y + 1), (23.6, y + 1)), "brass", rim=1)


def back_faulds(cv, info):
    md._shorts(cv, info, "tee", 99)
    _plates(cv, 68)


def back_vambraces(cv, info):
    _wrists(cv, info, "steel")


def back_greaves(cv, info):
    md._back_shoes(cv, info["legs"], "boot", "brass", "boot", 15)


def back_tail_plates(cv, info):
    tail_plates(cv, info["tail"], flip=True)


def back_robe(cv, info):
    cloth(cv, info["torso"] & md.rows(md.SHOULDERS, 84), "plum")
    cloth(cv, info["arms"] & md.rows(md.SHOULDERS, 66), "plum")
    cv.px[info["arms"] & md.rows(65, 65)] = col("brass", 1)
    cv.px[info["arms"] & md.rows(66, 66)] = col("brass", 2)
    cv.paint(poly((24, 46), (47, 46), (49, 54), (35.5, 61), (22, 54)) & info["torso"], "plum2", rim=1)     # the mantle
    cv.paint(info["torso"] & md.rows(79, 84), "plum2", outline=False)


def back_skirt(cv, info):
    skirt = poly((25, 80), (46, 80), (53, 104), (18, 104))
    cv.paint(skirt, "plum")
    for a, b in (((29, 85), (25, 101)), ((42, 85), (46, 101)), ((35.5, 86), (35.5, 101))):
        cv.px[line([a, b])] = col("plum", 2)
    cv.px[skirt & md.rows(101, 102)] = col("brass", 1)


def back_ranger_cap(cv, ctx):
    cv.paint(poly((25.5, 35), (35.5, 33.8), (45.5, 35), (45.5, 38), (35.5, 37), (25.5, 38)), "boot", rim=1)
    cv.paint(poly((26, 35), (18, 24), (15, 23), (17, 30), (24, 37)), "tunic", rim=1)
    cv.px[line([(25, 35), (17, 25)])] = col("cream2", 1)


def back_helm(cv, ctx):
    for side in (False, True):
        cv.paint(_flip(side, poly((23, 39), (13, 30), (22, 44))), "brass", rim=1)
    cv.paint(poly((24, 46), (24.5, 34), (29, 29.5), (35.5, 27.5), (42, 29.5), (46.5, 34), (47, 46), (41, 49),
                  (35.5, 50), (30, 49)), "steel")
    cv.px[line([(24.5, 40), (46.5, 40)])] = col("brass", 1)
    cv.px[line([(24.5, 41), (46.5, 41)])] = col("brass", 2)
    cv.paint(poly((34, 25), (37, 25), (38, 46), (33, 46)), "red2", rim=1)


def back_hood(cv, ctx):
    m = poly(*lo.HOOD_OUT)
    cv.paint(m, "plum")
    cv.px[line([(35.5, 31), (35.5, 54)]) & m] = col("plum", 2)
    for a, b in (((25, 40), (26, 54)), ((46, 40), (45, 54))):
        cv.px[line([a, b]) & m] = col("plum", 2)


def bent_trousers(mat, belt):
    def go(cv, info):
        rim = info["rim"]
        m = info["hips"] & md.rows(rim - 9, rim + 20)
        cloth(cv, m, mat)
        cv.px[m & md.rows(rim - 9, rim - 7)] = col(belt, 1)
        cv.px[line([(35.5, rim - 2), (35.5, rim + 20)]) & m] = col(mat, 3)
    return go


def bent_faulds(cv, info):
    bent_trousers("tee", "steel")(cv, info)
    rim = info["rim"]
    for side in (False, True):
        cv.paint(_flip(side, poly((23, rim - 6), (33, rim - 6), (32, rim + 4), (26, rim + 8), (21, rim + 3))) & info["hips"],
                 "steel", rim=1)


def bent_ranger_boots(cv, info):
    md._back_shoes(cv, info["shins"], "boot", "homespun", "boot", 8)


def bent_greaves(cv, info):
    md._back_shoes(cv, info["shins"], "boot", "brass", "boot", 8)


BACK_BODY = {"ranger_tunic": back_tunic, "ranger_trousers": back_trousers, "leather_bracers": back_bracers,
             "leather_boots": back_ranger_boots, "quiver": back_quiver, "breastplate": back_plate,
             "plate_faulds": back_faulds, "vambraces": back_vambraces, "greaves": back_greaves,
             "mage_robe": back_robe, "mage_skirt": back_skirt,
             "ranger_belt": back_ranger_belt, "war_belt": back_war_belt}
BACK_OVER_TAIL = {"tail_plates": back_tail_plates}
BACK_BENT = {"ranger_trousers": bent_trousers("homespun", "homespun"), "ranger_belt": bent_belt("boot"),
             "war_belt": bent_belt("brass"), "leather_boots": bent_ranger_boots,
             "plate_faulds": bent_faulds, "greaves": bent_greaves,
             "mage_skirt": md.bent_skirt("plum", "brass", "plum2", False)}
BACK_HEADS = {"ranger_cap": back_ranger_cap, "plate_helm": back_helm, "mage_hood": back_hood}
