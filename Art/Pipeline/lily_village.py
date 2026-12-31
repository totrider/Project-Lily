"""The village adventurer's set as single pieces in every view (front design as approved on the lily_themed sheet): long
green hair with bound locks and painted cones, a knotted orange band, a spirit stone on a cord, loose cone sleeves with a red
sun, a woven belt with a soft bag, a short wrap, red stockings (one torn) and brown shoes with pointed yellow cuffs.
Built like lily_merc: a front painter per piece, a mask painter for the side and turn frames, then the views from behind.
Her left arm is the viewer's right from the front, and the near one when she faces left (no pouch in sight)."""
import numpy as np

import lily_adventure as ad
import lily_capes                                   # noqa: F401  (registers the cloth colours c_*)
import lily_merc as mc
import lily_modern as md
import lily_nods as nods
import lily_outfits as lo
import lily_work as wk
from lily_modern import H, W, arms_of, band, cloth, col, on_body, part, put, wrap
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect

box, grid = lo.box, mc.grid
LEFT, RIGHT = (lambda m: m), mirror                  # as the viewer sees her
BOTH = (LEFT, RIGHT)
MAT.update({   # (highlight, base, shade, line)
    "vl_green": ("58cf8c", "1f9c60", "0f7048", "053322"),
    "vl_orange": ("ffb35a", "ee8522", "b6580f", "572405"),
    "vl_pink": ("fb6cc8", "d3259b", "961572", "44073a"),
    "vl_red": ("ee6258", "c62c30", "8c1a22", "3c070d"),
    "vl_stock": ("d23a4c", "a8182c", "740c1e", "2c030a"),
    "vl_bag": ("e2dca4", "b9b270", "8a8348", "3c3816"),
    "vl_brown": ("a67646", "7b512b", "56361a", "26150a"),
})


def facing_x(info, x, y):
    """Where a column of the front view lies on a side or turn frame, at row y."""
    return int(round(md.carried_x(info, x, y)))


# ------------------------------------------------------------------------------- the knotted band
def band_front(cv, info):
    for side in BOTH:
        cv.paint(on_body(side(poly((25, 65), (30, 63.5), (35.5, 66), (35.5, 70), (31, 73), (26, 72), (24.5, 69))), info), "vl_orange")
        for a, b in (((34, 68), (28, 66)), ((34, 69), (29, 71))):
            cv.px[on_body(side(line([a, b])), info)] = col("vl_orange", 2)
    cv.paint(ell(33.5, 65.5, 37.5, 70.5), "vl_brown", rim=1)
    put(cv, [(35, 68), (36, 68)], "vl_orange", 3)


def band_masks(cv, info):
    wrap(cv, info, band_front)
    chest = part(info, "torso", "bust") & ~arms_of(info) & band(64, 72, info.sd[1])
    mc.relined(cv, "vl_orange", chest & ~grow(arms_of(info)))


def back_band(cv, info):
    m = info["torso"] & md.rows(52, 57)
    cv.paint(m, "vl_orange", outline=False)
    cv.px[m & md.rows(57, 57)] = col("vl_orange", 3)
    cv.px[line([(27, 55), (44, 55)]) & m] = col("vl_orange", 2)
    mc.relined(cv, "vl_orange", grow(m) & ~info["arms"])


# ------------------------------------------------------------------------------- the spirit stone
def stone_front(cv, info):
    cv.px[line([(31, 57), (35.5, 61), (40, 57)])] = col("vl_brown", 3)
    cv.paint(poly((35.5, 59.5), (38, 62), (35.5, 65), (33, 62)), "gem", rim=1)


def stone_masks(cv, info):
    dy = info.sd[1]
    chest = part(info, "torso", "bust") & ~arms_of(info)
    xs = np.nonzero(chest[62 + dy])[0]
    if not len(xs):
        return
    x = facing_x(info, 35.5, 62 + dy) if info.joints is None else int(xs[0]) + 2
    cv.px[line([(x, 61 + dy), (x + 5, 57 + dy)]) & (cv.px[..., 3] > 0) & ~arms_of(info)] = col("vl_brown", 3)
    if info.joints is None and mc.turning() < 50:
        cv.px[line([(x, 61 + dy), (x - 3, 58 + dy)]) & (cv.px[..., 3] > 0) & ~arms_of(info)] = col("vl_brown", 3)
    cv.paint(poly((x, 59.5 + dy), (x + 2.5, 62 + dy), (x, 65 + dy), (x - 2.5, 62 + dy)), "gem", rim=1)


def back_stone(cv, info):
    cv.px[line([(30, 44), (35.5, 42), (41, 44)]) & info["torso"]] = col("vl_brown", 3)


# ------------------------------------------------------------------------------- the cone sleeves
def limb(mask, shoulder):
    """Points down the middle of an arm from shoulder to fingertips, however it is bent, and how long it is."""
    yy, xx = grid()
    d = np.hypot(xx - shoulder[0], yy - shoulder[1])
    if mask.sum() < 25:
        return None
    long = float(d[mask].max())
    pts = []
    for f in np.linspace(0.1, 0.95, 18):
        near = mask & (np.abs(d - f * long) < 2.2)
        if near.any():
            pts.append((f, float(xx[near].mean()), float(yy[near].mean())))
    return np.array(pts) if len(pts) > 5 else None


def cone(t, pts, out, start=0.2, end=0.86, wide=8.4, red=True):
    """One sleeve on a canvas of its own: narrow under the red shoulder cloth, a wide open bell at the wrist. pts: (fraction,
    x, y) down the arm; out: the side of the arm (+1 or -1 across it) that looks away from her, where the cloth hangs wider."""
    at = lambda f: np.array((np.interp(f, pts[:, 0], pts[:, 1]), np.interp(f, pts[:, 0], pts[:, 2])))

    def frame(f):
        d = at(min(0.95, f + 0.14)) - at(max(0.1, f - 0.14))
        d = d / max(1e-6, np.hypot(*d))
        return at(f), d, np.array((-d[1], d[0]))
    place = lambda f, across, down=0.0: tuple(frame(f)[0] + frame(f)[2] * across + frame(f)[1] * down)
    grown = lambda f: 3.4 + (wide - 3.4) * np.clip((f - start) / (end - start), 0, 1) ** 1.1
    outer, inner = 1.12 * out, -0.88 * out
    inside = poly(*[place(end, across * wide, down) for across, down in
                    ((outer, -2.4), (outer * .8, .8), (outer * .3, 2.4), (inner * .3, 2.4), (inner * .8, .8), (inner, -2.4))])
    t.paint(inside, "c_patch", rim=1)
    steps = np.linspace(start, end, 7)
    rim = [place(end, wide * k, 1.3 * (1 - k * k)) for k in (outer * .55, 0, inner * .55)]          # the lip bows out a little
    s = poly(*[place(f, grown(f) * outer) for f in steps], *rim, *[place(f, grown(f) * inner) for f in steps[::-1]])
    s_open = Canvas()
    s_open.paint(s, "c_cream")
    m = s_open.px[..., 3] > 0
    t.px[m] = s_open.px[m]
    x, y = place(start + 0.57 * (end - start), 0.6 * out)                                         # a red sun, amber inside
    x, y = round(x), round(y)
    sun = (ell(x - 2.6, y - 2.6, x + 3.6, y + 3.6) | box(x - 1, y - 3, x + 2, y + 4)) & s & ~grow(~s)
    t.px[sun] = col("vl_red", 1)
    t.px[box(x, y, x + 1, y + 1) & s] = col("vl_orange", 1)
    inner_cloth = s & ~grow(~s)
    for dx, dy in ((0, -5), (-5, -2), (6, -2), (-5, 3), (6, 3), (-3, 6), (4, 6), (1, 6)):
        t.px[box(x + dx, y + dy, x + dx, y + dy) & inner_cloth] = col("vl_red", 1)
    f = end - 0.09                                                                               # the drawstring and its ends
    t.px[line([place(f, grown(f) * outer), place(f, 0, 1.0), place(f, grown(f) * inner)]) & s] = col("vl_red", 1)
    x, y = place(f, grown(f) * outer)
    t.px[line([(x, y), (x + np.sign(x - 35.5), y + 4)])] = col("vl_red", 2)
    if red:
        cap = poly(place(.1, 3.4 * outer, -3), place(.16, 4.8 * outer), place(.27, 5 * outer), place(.33, 1.2 * outer), place(.33, 1.2 * inner),
                   place(.27, 4.6 * inner), place(.16, 4.6 * inner), place(.1, 3.2 * inner, -3))
        t.paint(cap, "vl_red", rim=1)
    return s


def hand_out(cv, before, hand, t):
    """Her hand comes out of the bell: in front of its inside, behind its cloth."""
    lining = lo.is_mat(t.px, "c_patch")
    m = (t.px[..., 3] > 0) & ~(lining & hand & (before[..., 3] > 0))
    cv.px[m] = t.px[m]


def bell(cv, path, side):
    """The sleeve on an arm that is a part of its own (the hanging rig)."""
    for tone in range(4):                                       # the red shoulder cloth goes up over the shoulder
        on = lo.is_mat(cv.px, "c_cream", (tone,)) & ell(path[0][0] - 8, path[0][1] - 8, path[0][0] + 8, path[0][1] + 8)
        cv.px[on] = col("vl_red", tone)
    before = cv.px.copy()
    f = np.linspace(0, 0.9, len(path))
    t = Canvas()
    cone(t, np.column_stack([f, path]), 1 if side == "L" else -1, end=0.8, wide=7.6)
    yy, xx = grid()
    d = path[-1] - path[-5]
    hand = ((xx - path[-1][0]) * d[0] + (yy - path[-1][1]) * d[1]) / max(1e-6, np.hypot(*d)) > -4
    hand_out(cv, before, hand, t)


def sleeves_front(cv, info):
    before = cv.px.copy()
    if not hasattr(info, "poses"):
        return
    for side, name in ((LEFT, "L"), (RIGHT, "R")):
        half = grid()[1] < 36 if name == "L" else grid()[1] >= 36
        if not (info.arms & half).any():                        # that arm is a part of its own (the hanging rig)
            continue
        pose = info.poses[name]
        path = np.array(lo.lb.cubic((26.0, 47.0), pose["c1"], pose["c2"], pose["wrist"], 26)) + (0, lo.SH)
        if name == "R":
            path[:, 0] = W - 1 - path[:, 0]
        f = np.linspace(0, 0.9, len(path))
        pts = np.column_stack([f, path])
        d = path[-1] - path[0]
        across = np.array((-d[1], d[0]))                        # the side of the arm away from her
        away = -1 if name == "L" else 1
        out = 1 if across[0] * away >= 0 else -1
        t = Canvas()
        cone(t, pts, out)
        hand_out(cv, before, info.hands, t)


def sleeves_masks(cv, info):
    before = cv.px.copy()
    dy = info.sd[1]
    body = part(info, "torso", "bust", "near_leg", "near_arm")
    for name in ("far_arm", "near_arm"):
        arm = part(info, name)
        if arm.sum() < 25:
            continue
        ys, xs = np.nonzero(arm)
        top = int(ys.min())
        flat = info.joints is None and mc.turning() < 45
        if name == "far_arm" and not flat:                      # its shoulder is behind her chest
            near = np.nonzero(part(info, "near_arm"))
            sx, sy = (float(np.median(near[1][near[0] <= near[0].min() + 5])) - 3, float(near[0].min() + 3)) if len(near[0]) else (42.0, 61.0 + dy)
        else:
            sx, sy = float(np.median(xs[ys <= top + 5])), float(top + 3)
        pts = limb(arm, (sx, sy))
        if pts is None:
            continue
        pts = np.vstack([(0.0, sx, sy), pts])
        d = pts[-1, 1:] - pts[0, 1:]
        back = np.array((-d[1], d[0]))
        way = (-1 if name == "far_arm" else 1) if flat else 1   # in profile the cloth hangs back and down
        out = 1 if back[0] * way >= 0 else -1
        if not flat and abs(d[0]) > abs(d[1]):                  # an arm held out: it hangs under it
            out = 1 if back[1] >= 0 else -1
        t = Canvas()
        cone(t, pts, out, end=0.76, wide=8.0 if flat or name == "near_arm" else 6.6)
        if name == "far_arm":
            t.px[body] = 0
        else:
            t.px[(cv.px[..., 3] > 0) & band(0, 57, info.hd[1]) & ~arm] = 0
        hand_out(cv, before, arm, t)


def back_sleeves(cv, info):
    before = cv.px.copy()
    for side in BOTH:
        half = grid()[1] < 36 if side is LEFT else grid()[1] >= 36
        arm = (info["arms"] | info["hands"]) & half
        sx = 24.5 if side is LEFT else W - 1 - 24.5
        pts = limb(arm, (sx, 49))
        if pts is None:
            continue
        pts = np.vstack([(0.0, sx, 49.0), pts])
        d = pts[-1, 1:] - pts[0, 1:]
        out = 1 if -d[1] * (-1 if side is LEFT else 1) >= 0 else -1
        t = Canvas()
        cone(t, pts, out)
        hand_out(cv, before, info["hands"], t)


# ------------------------------------------------------------------------------- the woven belt and its bag
def points(cv, m, y_of, step=4):
    """A row of little yellow points with a red heart, all along a belt."""
    for x in range(0, W, step):
        y = y_of(x)
        if y is None:
            continue
        for dx, dy, mat in ((1, 0, "butter"), (0, 1, "butter"), (1, 1, "vl_red"), (2, 1, "butter")):
            if 0 <= x + dx < W and m[y + dy, x + dx]:
                cv.px[y + dy, x + dx] = col(mat, 1)


def bag(cv, x, y):
    """A soft round bag, its flap stitched. x, y: the middle of its top."""
    m = ell(x - 4.5, y, x + 4.5, y + 8.5) | ell(x - 5, y + 3.5, x + 5, y + 13.5) | ell(x - 4, y + 1.5, x + 4, y + 14)
    cv.paint(m, "vl_bag")
    cv.px[line([(x - 5, y + 5.5), (x - 2.5, y + 7.9), (x + .5, y + 8.3), (x + 3.5, y + 6.9), (x + 5, y + 5)]) & m] = col("vl_bag", 3)
    put(cv, [(int(x) - 3, int(y) + 5), (int(x) - 1, int(y) + 6), (int(x) + 1, int(y) + 6), (int(x) + 3, int(y) + 5)], "vl_bag", 2)


def belt_front(cv, info):
    m = on_body(poly((25, 82), (46, 83.5), (47.5, 88.5), (24, 87)), info)
    cv.paint(m, "vl_brown", rim=1)
    points(cv, m & ~grow(~m), lambda x: int(round(84 + (x - 26) * .07)) if x > 24 else None)
    t = Canvas()
    bag(t, 47.5, 86.5)
    keep = (t.px[..., 3] > 0) & ~info.hands
    cv.px[keep] = t.px[keep]


def belt_masks(cv, info):
    dy = info.sd[1]
    hips = ad.hips_of(info) & ~md.kicked(info)
    ys, xs = np.nonzero(part(info, "torso") & band(82, 88, dy))
    if not len(xs):
        return
    x0, x1 = int(xs.min()), int(xs.max())
    slope = 1.5 / max(1, x1 - x0)
    m = poly((x0 - 1, 82 + dy), (x1 + 2, 83.5 + dy), (x1 + 2, 88.5 + dy), (x0 - 1, 87 + dy)) & hips
    cv.paint(m, "vl_brown", rim=1)
    points(cv, m & ~grow(~m), lambda x: int(round(84 + dy + (x - x0) * slope)) if x0 <= x <= x1 else None)
    turning = info.joints is None
    t = Canvas()
    if not info.pouch:                                          # her left hip is the near one
        x = facing_x(info, 47, 88 + dy) if turning and mc.turning() < 45 else (x0 + x1) // 2 + 4
        bag(t, x, 87 + dy)
        keep = (t.px[..., 3] > 0) & ~arms_of(info)
    elif turning and mc.turning() < 40:                         # the far hip: what stands out past her
        bag(t, x0, 87 + dy)
        keep = (t.px[..., 3] > 0) & ~(part(info, "torso", "near_leg", "near_arm") & (cv.px[..., 3] > 0))
    else:
        return
    cv.px[keep] = t.px[keep]


def back_belt(cv, info):
    m = poly((24, 72.5), (47, 71), (47.6, 76), (23.4, 77.5)) & info["torso"]
    cv.paint(m, "vl_brown", rim=1)
    points(cv, m & ~grow(~m), lambda x: int(round(74 - (x - 24) * .06)) if x > 22 else None)
    bag(cv, 23.5, 75)                                           # her left is the viewer's left from behind


# ------------------------------------------------------------------------------- the short wrap
SKIRT = ((24.5, 85.5), (46, 86.5), (49, 90.5), (48, 92.5), (38, 95.5), (28, 101), (20.5, 95), (22, 90))


def shade_shorts(cv, m, low):
    cv.px[m & lo.is_mat(cv.px, "vl_pink", (0, 1))] = col("vl_pink", 2)


def _square(cv, info):
    """One square of cloth on the slant, a corner in front."""
    m = on_body(poly(*SKIRT), info)
    cv.paint(m, "vl_pink")
    for a, b in (((29, 90), (27.5, 98)), ((36, 90), (34, 96)), ((43, 90), (43, 92))):
        cv.px[line([a, b]) & m & ~grow(~m)] = col("vl_pink", 2)
    cv.px[line([(26, 90), (24.5, 96)]) & m] = col("vl_pink", 0)


def wrap_front(cv, info):
    before = cv.px.copy()
    wk.cover(cv, info, "vl_pink", 97, top=84)                    # short trousers under it, the same cloth
    gusset = on_body(poly((29, 95), (42, 95), (38.5, 101), (32.5, 101)), info)
    if not info.sit:
        cv.paint(gusset, "vl_pink", shade=False)
    shade_shorts(cv, np.ones((H, W), bool), 97)
    _square(cv, info)
    yy, xx = grid()                                             # not on the line between her hand and her hip
    gap = grow(grow(info.arms | info.hands)) & ((xx < 25) | (xx > 46)) & (yy < 96)
    cv.px[gap] = before[gap]


def wrap_masks(cv, info):
    before = cv.px.copy()
    wk.cover_masks(cv, info, "vl_pink", 97, top=85)
    shade_shorts(cv, np.ones((H, W), bool), 97)
    dy = info.sd[1]
    hips = ad.hips_of(info) & ~md.kicked(info)
    ys, xs = np.nonzero(hips & band(86, 92, dy))
    if not len(xs):
        return
    x0, x1 = int(xs.min()), int(xs.max())
    wide = x1 - x0
    m = poly((x0 + 1, 85 + dy), (x1, 85 + dy), (x1 + 1, 91 + dy), (x0 + wide * .7, 95 + dy), (x0 + wide * .32, 101 + dy),
             (x0 - 2, 96 + dy), (x0 - 1, 90 + dy))
    m &= ~arms_of(info) & ~(part(info, "tail") & ~part(info, "torso", "near_leg"))
    cv.paint(m, "vl_pink")
    inner = m & ~grow(~m)
    for f, y0, y1 in ((.25, 90, 98), (.5, 89, 95), (.78, 88, 92)):
        cv.px[line([(x0 + wide * f, y0 + dy), (x0 + wide * f - 1.5, y1 + dy)]) & inner] = col("vl_pink", 2)
    mc.relined(cv, "vl_pink", part(info, "torso") & ~grow(arms_of(info)) & ~grow(part(info, "tail")) & band(84, 100, dy))
    arms = arms_of(info)                                        # her hand at her hip stays a hand
    cv.px[arms] = before[arms]


def back_wrap(cv, info):
    yy, xx = grid()
    legs = info["torso"] & (yy >= 74)
    m = legs | info["legs"] & (yy >= 74) & (yy <= 86)
    cloth(cv, m, "vl_pink")
    shade_shorts(cv, m, 0)
    mc.relined(cv, "vl_pink", grow(m) & ~info["arms"])
    s = poly((24.5, 74), (46.5, 74), (51, 80), (49.5, 85), (40, 82), (31, 84.5), (22, 82), (21.5, 79))
    cv.paint(s, "vl_pink")
    for a, b in (((29, 77), (27.5, 81)), ((41, 77), (43, 81))):
        cv.px[line([a, b]) & s] = col("vl_pink", 2)


# ------------------------------------------------------------------------------- the stockings
TOP = 105


def her_line(cv):
    """Her own outline (the stockings are red too, so it cannot be told by its colour once they are on)."""
    r_, g, b = (cv.px[..., i].astype(int) for i in range(3))
    return (cv.px[..., 3] > 0) & (r_ > 2 * g) & (r_ > 2 * b) & (r_ < 118)


def stockings(cv, legs, row, across, torn):
    """torn: her left leg, with a hole at the knee and a ribbon round it. across: columns from the middle of the leg."""
    holes = torn & ((row == 110) & (across >= 0) & (across <= 2) | (row == 111) & (across >= 1) & (across <= 3))
    edge = her_line(cv) & grow(legs & (row >= TOP))
    done = cloth(cv, legs & (row >= TOP) & ~holes, "vl_stock")
    cv.px[done & (row == TOP)] = col("vl_stock", 3)
    cv.px[done & torn & ((row == 107) & (np.abs(across) > 2) | (row == 108) & (np.abs(across) <= 2))] = col("vl_stock", 3)
    cv.px[edge & grow(lo.is_mat(cv.px, "vl_stock", (0, 1, 2)))] = col("vl_stock", 3)


def ribbon(cv, x, y):
    cv.paint(poly((x, y), (x + 3, y + 1.5), (x + 4.6, y + 7), (x + 2.6, y + 6), (x + 1.6, y + 8.5), (x - .4, y + 4)), "vl_stock", rim=1)


def stockings_front(cv, info):
    yy, xx = grid()
    legs = on_body(md.front_legs(info, TOP) & (yy <= 117), info)
    row = yy + np.where(xx < 36, info.lift_l, info.lift_r)
    stockings(cv, legs, row, xx - 42, xx >= 36)
    if not info.sit:
        ribbon(cv, 48, 105 - info.lift_r)


def stockings_masks(cv, info):
    row, across = wk.leg_places(info)
    legs = part(info, "near_leg", "far_leg") & ~arms_of(info) & wk.between(info, TOP, 119)
    left = part(info, "far_leg" if info.pouch else "near_leg")
    if not getattr(info, "legs", None):                          # turning: rows and columns, not places along the leg
        xs = np.nonzero(legs & left)[1]
        across = across - (int(np.median(xs)) if len(xs) else 40)
    stockings(cv, legs, row, across, left)
    ys, xs = np.nonzero(legs & left & (row >= 106) & (row <= 108))
    if len(xs) and not info.pouch:
        t = Canvas()
        ribbon(t, int(xs.max()) - 1, int(np.median(ys[xs >= xs.max() - 1])) - 1)
        m = (t.px[..., 3] > 0) & ~arms_of(info)
        cv.px[m] = t.px[m]


def back_stockings(cv, info):
    yy, xx = grid()
    for half in (xx < 36, xx >= 36):
        ys = np.nonzero((info["legs"] & half).any(1))[0]
        if len(ys):
            m = info["legs"] & half & (yy >= int(ys[-1]) - 21) & (yy <= int(ys[-1]) - 5)
            edge = her_line(cv) & grow(m)
            done = cloth(cv, m, "vl_stock")
            cv.px[done & (yy == int(ys[-1]) - 21)] = col("vl_stock", 3)
            cv.px[edge] = col("vl_stock", 3)


# ------------------------------------------------------------------------------- the shoes
_shoes_front, _shoes_masks = mc.boots("vl_brown", "butter")
_CUFF = ((22, 113), (32, 113), (32.6, 116), (31, 115.6), (27.5, 118.4), (24, 115.6), (21, 116.4))


def shoes_front(cv, info):
    import lily_wardrobe2 as w2
    if info.sit:
        _shoes_front(cv, info)
        yy, xx = grid()
        for half in (xx < 36, xx >= 36):                        # the cuff's points and zigzag, on the plain cuff
            ys, xs = np.nonzero(lo.is_mat(cv.px, "butter", (0, 1, 2)) & half)
            if len(ys):
                y = int(ys.max())
                shoe = lo.is_mat(cv.px, "vl_brown", (0, 1, 2)) & half
                under = shoe | lo.is_mat(cv.px, "butter") & half
                cv.px[under & (yy > y) & (yy <= y + 1 + (xx % 4 < 2))] = col("butter", 1)
                cv.px[under & (yy == y - (xx % 4 < 2)) & (xx > xs.min()) & (xx < xs.max())] = col("vl_red", 1)
        return
    t = Canvas()
    w2.boots(t, "vl_brown", top=114)
    for side in BOTH:                                           # the turned-down cuff, cut in points
        t.paint(side(poly(*_CUFF)), "butter", rim=1)
        t.px[side(line([(23, 115), (25.5, 114), (27.5, 115.5), (30, 114), (32, 115)]))] = col("vl_red", 1)
    xx = grid()[1]
    for half, lift in ((xx < 36, info.lift_l), (xx >= 36, info.lift_r)):
        m = np.roll((t.px[..., 3] > 0) & half, -lift, axis=0)
        cv.px[m] = np.roll(t.px, -lift, axis=0)[m]


def smooth_heels(cv, info):
    """The boots' heels are full of her own outline and dewclaws, which shows on brown: one outline, plain inside."""
    near = part(info, "near_leg")
    r_, g, b = (cv.px[..., i].astype(int) for i in range(3))
    for own in (part(info, "far_leg") & ~near, near):
        shoe = lo.is_mat(cv.px, "vl_brown") & own
        nail = own & (b > r_) & (r_ > 110) & grow(shoe)
        whole = shoe | nail
        inner = whole & ~grow(~whole)
        cv.px[nail] = col("vl_brown", 2)
        cv.px[inner & lo.is_mat(cv.px, "vl_brown", (3,))] = col("vl_brown", 2)


def shoes_masks(cv, info):
    _shoes_masks(cv, info)
    smooth_heels(cv, info)
    row, across = wk.leg_places(info)
    walking = getattr(info, "legs", None)
    along = np.maximum(*[np.where(part(info, n), lo.along_leg(j), -1) for n, j in zip(("near_leg", "far_leg"), walking)]) - 7.6 if walking else row - 112.0
    for name in ("far_leg", "near_leg"):
        leg = part(info, name) & ~arms_of(info) & ~part(info, "tail")
        if name == "far_leg":
            leg &= ~grow(part(info, "near_leg"))
        top = leg & (along >= 0) & (along < 5)
        if top.sum() < 5:
            continue
        a = across if walking else across - int(np.median(np.nonzero(top)[1]))
        cuff = top & (along < 3 + (np.abs(a) % 4 <= 1) + (np.abs(a) % 4 == 0))
        wide = cuff | lo.moved(cuff, (1, 0)) | lo.moved(cuff, (-1, 0))
        wide &= ~arms_of(info) & ~(part(info, "near_leg") if name == "far_leg" else np.zeros((H, W), bool))
        cv.paint(wide, "butter", rim=1)
        cv.px[cuff & ~grow(~wide) & (np.floor(along) == 1 + (np.abs(a) % 4 >= 2))] = col("vl_red", 1)


def back_shoes(cv, info):
    md._back_shoes(cv, info["legs"], "vl_brown", "butter", "vl_brown", 12)
    yy, xx = grid()
    for half in (xx < 36, xx >= 36):
        ys = np.nonzero((info["legs"] & half).any(1))[0]
        if len(ys):
            top = int(ys[-1]) - 12
            m = half & lo.is_mat(cv.px, "vl_brown", (0, 1, 2)) | half & lo.is_mat(cv.px, "butter", (0, 1, 2))
            cv.px[m & (yy >= top) & (yy <= top + 3 + (xx % 4 < 2))] = col("butter", 1)
            cv.px[m & (yy == top + 1 + (xx % 4 < 2))] = col("vl_red", 1)


# ------------------------------------------------------------------------------- the hair
def tress(cv, side=LEFT, dx=0, dy=0, squeeze=1.0, mid=20):
    """One half of the long hair: a mass to her hips, gathered in a brass ring, its ends in locks."""
    k = lambda pts: [(mid + (x - mid) * squeeze + dx, y + dy) for x, y in pts]
    m = side(poly(*k(((36, 33), (26, 34), (19, 42), (14, 53), (10, 64), (9, 76), (12, 84), (18, 86), (24, 80), (28, 66), (36, 60)))))
    cv.paint(m, "vl_green")
    inner = m & ~grow(~m)
    for pts in (((24, 40), (17, 56), (14, 78)), ((27, 42), (21, 60), (19, 82))):
        cv.px[side(line(k(pts))) & inner] = col("vl_green", 2)
    cv.px[side(line(k(((21, 44), (14, 60), (12, 76))))) & inner] = col("vl_green", 0)
    cv.paint(side(poly(*k(((11, 87), (17, 88), (19, 95), (16.5, 101), (14, 96), (11, 103), (9, 97), (6.5, 99), (8.5, 91))))), "vl_green", rim=1)
    x0, x1 = k(((10, 0), (18, 0)))
    cv.paint(side(ell(x0[0], 82.5 + dy, x1[0], 89 + dy)), "brass", rim=1)


def hair_behind(cv):
    for side in BOTH:
        tress(cv, side)


def painted_cone(cv, m, zig):
    cv.paint(m, "c_cream", rim=1)
    cv.px[line(zig) & m & ~grow(~m)] = col("vl_red", 1)


def bound_lock(cv, x, y, side=LEFT, low=69):
    """A lock before her cheek, bound in striped cord. x, y: the middle of its top."""
    k = lambda *pts: side(poly(*[(x + a, y + b) for a, b in pts]))
    end = low - y
    cv.paint(k((-2, 17), (1.6, 17), (2, 23), (1, end - 3), (-.4, end), (-2.4, end - 4), (-3, 22)), "vl_green", rim=1)
    bound = k((-.4, 0), (2.6, 0), (1.6, 10), (1.6, 18), (-2, 18), (-2, 9))
    cv.paint(bound, "butter", rim=1)
    yy = grid()[0]
    cv.px[bound & ((yy - y - 1) % 4 < 2) & (yy > y + 1) & (yy < y + 17)] = col("vl_red", 1)


def crown_front(cv):
    crown = poly((25, 41), (24.5, 34), (28, 29.5), (33, 27.5), (38, 27.5), (43, 29.5), (46.5, 34), (46, 41), (44, 37), (42, 35.5), (40, 38),
                 (38, 35), (36, 39.5), (34, 35), (31, 38), (29, 35.5), (27, 37))
    cv.paint(crown, "vl_green")
    for pts in (((36, 29), (30, 32), (27, 37)), ((36, 29), (35, 36)), ((37, 29), (42, 32), (45, 38))):
        cv.px[line(list(pts)) & crown] = col("vl_green", 2)
    cv.px[line([(34, 29), (29, 31), (27, 34)]) & crown] = col("vl_green", 0)


def hair_front(cv, head):
    for side in BOTH:                                           # painted cones at her temples
        m = side(poly((26, 28.5), (27, 38), (9, 41.5), (18, 34)))
        cv.paint(m, "c_cream", rim=1)
        cv.px[side(line([(25, 30), (24, 37), (20, 33), (18, 38), (14, 37)])) & m] = col("vl_red", 1)
    crown_front(cv)
    for side in BOTH:
        bound_lock(cv, 23.5, 37, side)


def side_fall(info):
    """The near half of it down her back, behind her near arm."""
    t = Canvas()
    m = poly((40, 36), (47, 37), (52, 44), (55, 54), (57.5, 66), (58, 77), (55.5, 85), (50, 86), (47, 78), (45, 64), (42, 54))
    t.paint(m, "vl_green")
    inner = m & ~grow(~m)
    for pts in (((46, 42), (50, 56), (52, 80)), ((49, 42), (54, 58), (55, 78))):
        t.px[line(list(pts)) & inner] = col("vl_green", 2)
    t.px[line([(47, 40), (52, 54), (54, 70)]) & inner] = col("vl_green", 0)
    t.paint(poly((49.5, 87), (55.5, 87), (58, 92), (59.5, 99), (56.5, 97), (54.5, 103), (52, 97), (49, 101), (48.5, 93)), "vl_green", rim=1)
    t.paint(ell(48.5, 83, 56.5, 89.5), "brass", rim=1)
    masks = getattr(info, "masks", None)
    if masks and "near_arm" in masks:
        dx, dy = info.hd
        t.px[np.roll(masks["near_arm"], (-dy, -dx), axis=(0, 1)) & band(58, H)] = 0
    return t


def fall_masks(cv, info):
    """In profile and nearly so; it goes with her head."""
    if info.joints is None:                                     # the 60 degree head: where its other pieces are drawn
        info.hd = (lo.head_shift("H60") + 3, -2)
    t = side_fall(info)
    t.px[:] = np.roll(t.px, (info.hd[1], info.hd[0]), axis=(0, 1))
    head = part(info, "torso", "bust", "near_arm", "near_leg", "tail") | (cv.px[..., 3] == 0)
    m = (t.px[..., 3] > 0) & (head | band(58 + info.hd[1], H))
    cv.px[m] = t.px[m]


def hair_side(cv, info):
    crown = poly((26.5, 41), (26.5, 37.5), (29, 34), (33, 31.5), (38.5, 30.8), (44, 32.5), (47.5, 36), (49, 41), (48.5, 48), (46, 54),
                 (42.5, 54), (41, 46), (40, 41), (37.5, 38.5), (35.5, 41), (33.5, 38), (31, 41), (29.5, 38.5))
    cv.paint(crown, "vl_green")
    inner = crown & ~grow(~crown)
    for pts in (((38, 32), (32, 34.5), (29, 38)), ((39, 32), (38, 37)), ((40, 32), (45, 36), (46.5, 46))):
        cv.px[line(list(pts)) & inner] = col("vl_green", 2)
    cv.px[line([(37, 32), (31, 34), (28.5, 37)]) & inner] = col("vl_green", 0)
    painted_cone(cv, poly((42, 34), (40.5, 41.5), (58.5, 44), (51, 37.5)), [(43, 36), (43.5, 40.5), (47, 37), (48, 41.5), (51.5, 39.5), (53, 42)])
    bound_lock(cv, 40.5, 40, low=70)
    head = getattr(info, "head", None)
    info.outside = mane_past(cv.px if head is None else np.where(head[..., 3:] > 0, 0, cv.px))


def mane_past(px):
    """What of her head would show behind or over the hair (horns, cheek spines): the hair closes over it."""
    yy, xx = grid()
    return (px[..., 3] == 0) & (yy >= 20) & (yy < 56) & (xx >= 43) | (px[..., 3] == 0) & (yy < 37)


def turned(name):
    base = nods.turn(hair_front, hair_side)[name][1]

    def go(cv, ctx):
        t = Canvas()
        base(t, ctx)
        yy, xx = grid()
        none = t.px[..., 3] == 0
        if ctx.head is not None and name != "H60":              # hair behind her near cheek, not a gap
            m = none & poly((39, 36), (46, 36), (46.5, 58), (41, 58)) & ((ctx.head[..., 3] == 0) | (xx > 43))
            t.px[m] = col("vl_green", 2)
            none &= ~m
        ctx.clear = 0
        ctx.outside = none & ((yy < 35) | (yy < 56) & (xx > (46 if name == "H60" else 44)))
        cv.blit(t)
    return go


def fall_back(cv, info):
    """From behind (design rows): the two halves of the long hair side by side over her back and tail."""
    t = Canvas()
    for side in BOTH:
        tress(t, side, dx=3)
    joined = lo.is_mat(t.px, "vl_green", (3,)) & poly((28, 40), (43, 40), (41, 60), (35.5, 66), (30, 60))
    t.px[joined] = col("vl_green", 1)
    t.px[line([(35.5, 40), (35.5, 60)])] = col("vl_green", 3)
    t.px[:] = np.roll(t.px, -lo.SH, axis=0)
    t.px[-lo.SH:] = 0
    cv.blit(t)


def hair_back(cv, ctx):
    """The head piece from behind: the crown with no face, down to her nape, the cones to the sides."""
    t = Canvas()
    for side in BOTH:
        m = side(poly((26, 28.5), (27, 38), (9, 41.5), (18, 34)))
        t.paint(m, "c_cream", rim=1)
        t.px[side(line([(25, 30), (24, 37), (20, 33), (18, 38), (14, 37)])) & m] = col("vl_red", 1)
    crown = poly((25, 44), (24.5, 34), (28, 29.5), (33, 27.5), (38, 27.5), (43, 29.5), (46.5, 34), (47, 40), (49, 45), (48.5, 54), (44, 57), (41, 55), (38, 59),
                 (35.5, 56), (33, 59), (30, 55), (27, 57), (22.5, 54), (22, 45), (24, 40))
    t.paint(crown, "vl_green")
    inner = crown & ~grow(~crown)
    t.px[line([(35.5, 29), (35.5, 56)]) & inner] = col("vl_green", 3)                               # the parting
    for side in BOTH:
        for pts, tone in ((((33, 30), (29, 38), (28, 54)), 2), (((34, 32), (32, 44), (32, 55)), 2), (((31, 31), (27, 38), (26, 52)), 0)):
            t.px[side(line(list(pts))) & inner] = col("vl_green", tone)
    cv.blit(t)


def hair_views():
    return dict(head=hair_front, side=dict(head=hair_side), tq_head={h: (None, turned(h)) for h in ("H20", "H2", "H60")})


# ------------------------------------------------------------------------------- the pieces, for lily_items
PIECES = [  # id, slot, front painter, masks painter, what the separate arm parts wear
    ("village_band", "top", band_front, band_masks, None),
    ("spirit_stone", "neck", stone_front, stone_masks, None),
    ("sun_sleeves", "arms", sleeves_front, sleeves_masks, dict(upper=("c_cream", 1.0), fore=("c_cream", 0.0, 0.8), bell=bell)),
    ("woven_belt", "waist", belt_front, belt_masks, None),
    ("village_wrap", "bottom", wrap_front, wrap_masks, None),
    ("torn_red_stockings", "legs", stockings_front, stockings_masks, None),
    ("cuffed_shoes", "feet", shoes_front, shoes_masks, None),
]
HAIR, FALL = "bound_hair", "long_tresses"
HANDS_IN_FRONT = ("woven_belt", "village_wrap")
lo.COVERS_LEGS |= {"village_wrap"}
SETS = {"village": [HAIR, FALL] + [p[0] for p in PIECES]}
BACK_BODY = {"village_band": back_band, "spirit_stone": back_stone, "sun_sleeves": back_sleeves, "woven_belt": back_belt,
             "village_wrap": back_wrap, "torn_red_stockings": back_stockings, "cuffed_shoes": back_shoes}
BACK_BENT = {"village_wrap": md.bent_shorts("vl_pink", "vl_pink"), "woven_belt": ad.bent_belt("vl_brown"),
             "torn_red_stockings": lambda cv, info: cloth(cv, info["shins"], "vl_stock"),
             "cuffed_shoes": lambda cv, info: md._back_shoes(cv, info["shins"], "vl_brown", "butter", "vl_brown", 8)}
BACK_HEADS = {HAIR: hair_back}
BACK_OVER_TAIL = {FALL: fall_back}
