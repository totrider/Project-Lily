"""The ragged coat set as single pieces in every view (front design as approved on the lily_ragcoat sheet): black mane,
tattered coat, laced bodice, belted shorts, torn stockings, silver sabatons, and her arms either bandaged or with the
left one let loose as a claw. Built like lily_work: a front painter per body piece, a mask painter that lays it on a
side or turn frame, then the views from behind.
Her left arm is the viewer's right from the front, the near arm in the walk that faces left (no pouch in sight)."""
import numpy as np

import lily_adventure as ad
import lily_capes                                   # noqa: F401  (registers the cloth colours c_*)
import lily_modern as md
import lily_nods as nods
import lily_outfits as lo
import lily_work as wk
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect
from lily_modern import H, W, arms_of, band, cloth, col, front_legs, on_body, part, put, wrap

box = lo.box
BOTH = (lambda m: m, mirror)
MAT.update({
    "rc_black": ("4a4756", "2b2934", "1b1a23", "09080d"),      # the coat and the shorts
    "rc_hair": ("55526a", "25232e", "17151e", "07060a"),
    "rc_red": ("e2506a", "b3203c", "7d1029", "35040f"),
    "rc_lining": ("43578c", "27365f", "172240", "080d1e"),
    "rc_claw": ("ffb24a", "e8361c", "8e0f1c", "34030a"),
})


def grid():
    return np.mgrid[0:H, 0:W]


def left_arm(info):
    """The name of her left arm's mask on a side or turn frame, and of her right."""
    return ("far_arm", "near_arm") if info.pouch else ("near_arm", "far_arm")


# ------------------------------------------------------------------------------- the laced bodice
def bodice_front(cv, info):
    cups = poly((28, 61), (32, 60), (35.5, 64), (39, 60), (43, 61), (46, 66), (44, 71), (38.5, 71.5), (35.5, 70), (32.5, 71.5),
                (27, 71), (25, 66))
    cv.paint(on_body(cups, info), "rc_red")
    for side in BOTH:
        cv.paint(on_body(side(poly((25.5, 70), (31, 71), (33.5, 84), (25.5, 84), (27.5, 77))), info), "rc_red", rim=1)
    for y in (73, 77, 81):
        cv.px[on_body(line([(31, y - 1), (40, y + 1)]), info)] = col("rc_black", 1)
    cv.px[on_body(line([(27, 61), (44, 63)]), info)] = col("rc_black", 1)
    put(cv, [(30, 60), (31, 60), (30, 62), (31, 62)], "steel", 1)
    cv.paint(poly((35.5, 63), (39, 66), (35.5, 69), (32, 66)), "steel", rim=1)
    put(cv, [(35, 65), (36, 65), (35, 66), (36, 66)], "gem", 1)
    put(cv, [(35, 65)], "white2", 0)


def bodice_masks(cv, info):
    wrap(cv, info, bodice_front)


# ------------------------------------------------------------------------------- belts, shorts and tabard
def motif(cv, x, y):
    put(cv, [(x, y - 2), (x - 1, y - 1), (x + 1, y - 1), (x - 2, y), (x + 2, y), (x - 1, y + 1), (x + 1, y + 1), (x, y + 2)],
        "steel", 0)


def shorts_front(cv, info):
    wk.cover(cv, info, "rc_black", 91, top=84)
    hem = poly((25.5, 83), (45.5, 83), (48, 91), (46.5, 95), (44, 91.5), (42, 94), (39, 91), (36.5, 93), (35.5, 91), (34, 93),
               (31.5, 91), (29, 94), (27, 91.5), (24.5, 95), (23, 91))
    cv.paint(on_body(hem, info), "rc_black")
    wk.two_legs(cv, "rc_black", 92, 95)
    cv.paint(on_body(rect(26, 82.5, 45, 84.5), info), "rc_black", rim=1)


def shorts_masks(cv, info):
    wk.cover_masks(cv, info, "rc_black", 93)
    wk.strip(cv, info, "rc_black", 82, 84)


def belts_front(cv, info):
    tab = on_body(poly((38.5, 85), (44, 85), (45, 101), (41.5, 107), (38, 101)), info)
    cv.paint(tab, "rc_red")
    cv.px[on_body(line([(38.3, 101), (41.5, 106.5), (44.7, 101)]), info)] = col("steel", 1)
    for y in (93, 100):
        motif(cv, 41, y)
    cv.paint(on_body(rect(26, 82.5, 45, 84.5), info), "rc_black", rim=1)
    cv.px[on_body(line([(24, 91), (45.5, 84.5)], 2), info)] = col("rc_black", 0)
    for x in (27, 31, 35, 39, 43):
        put(cv, [(x, int(round(91 - (x - 24) * 0.3)))], "steel", 0)
    put(cv, [(30, 83), (31, 83), (39, 83), (40, 83)], "steel", 1)
    for x, y in ((24, 94), (24, 96), (25, 98), (27, 99), (29, 100), (31, 100), (33, 99), (35, 98), (37, 96)):
        put(cv, [(x, y)], "steel", 0)


def belts_masks(cv, info):
    dy = info.sd[1]
    tab = wk.panel(cv, info, "rc_red", 85, 102, 0.14)
    cv.px[tab & band(101, 102, dy)] = col("steel", 1)
    ys, xs = np.nonzero(tab & band(93, 93, dy))
    if len(xs):
        put(cv, [(int(np.median(xs)), 93 + dy)], "steel", 0)
    wk.strip(cv, info, "rc_black", 82, 84)
    hips = ad.hips_of(info)
    ys, xs = np.nonzero(hips & band(84, 92, dy))
    if len(xs):                                               # the slung belt, from high at the back to low at the front
        x0, x1 = int(xs.min()), int(xs.max())
        belt = line([(x0, 91 + dy), (x1, 85 + dy)], 2) & hips
        cv.px[belt] = col("rc_black", 0)
        cv.px[belt & (grid()[1] % 4 == 0)] = col("steel", 0)
        for i, x in enumerate(range(x0 + 1, x0 + 10, 2)):     # the chain under it
            put(cv, [(x, 93 + dy + (i if i < 3 else 4 - i))], "steel", 0)


# ------------------------------------------------------------------------------- torn stockings, straps on the right one
def stockings(cv, info, mask, rel, right):
    """mask: the legs they cover. rel: how far across its leg a pixel is (negative = her front or outer side).
    right: the leg with the straps."""
    row, _ = wk.leg_places(info)
    holes = (((row >= 99) & (row <= 102) & (rel <= -1 - (row % 2)))
             | ((row >= 105) & (row <= 107) & (rel >= 1 + (row % 2)))
             | ((row >= 111) & (row <= 112) & (rel <= 0) & (rel >= -2)))
    done = cloth(cv, mask & ~holes, "rc_black")
    for y, mat, tone in ((101, "rc_black", 0), (104, "rc_red", 1), (107, "rc_black", 0)):
        strap = mask & right & (row >= y) & (row <= y + 1)
        cv.px[strap] = col(mat, tone)
        cv.px[strap & (rel >= -2) & (rel <= -1)] = col("steel", 1)
    cv.px[done & (row == 97)] = col("rc_black", 3)


def stockings_front(cv, info):
    yy, xx = grid()
    mask = on_body(md.front_legs(info, 97) & (yy <= 117), info)
    stockings(cv, info, mask, np.where(xx < 36, xx - 28, 43 - xx), xx < 36)


def stockings_masks(cv, info):
    _, across = wk.leg_places(info)
    legs = part(info, "near_leg", "far_leg") & ~arms_of(info)
    right = part(info, "near_leg" if info.pouch else "far_leg")
    stockings(cv, info, legs & wk.between(info, 97, 117), across, right)


# ------------------------------------------------------------------------------- silver sabatons, a knee plate on her right
_boots_front, _boots_masks = wk.boots("steel", "steel", "rc_black", 112, 9.0, 116)


def sabatons_front(cv, info):
    _boots_front(cv, info)
    lift = info.lift_l
    plate = poly((23.5, 108 - lift), (27.5, 106 - lift), (32, 108 - lift), (30.5, 112.5 - lift), (25, 112.5 - lift))
    cv.paint(on_body(plate, info), "steel", rim=1)
    for x, y in ((27, 109 - lift), (26, 115 - lift), (43, 115 - info.lift_r)):
        put(cv, [(x, y), (x, y + 1)], "white2", 0)


def sabatons_masks(cv, info):
    _boots_masks(cv, info)
    leg = part(info, "near_leg" if info.pouch else "far_leg") & ~arms_of(info)
    row, _ = wk.leg_places(info)
    plate = leg & wk.between(info, 107, 111)
    cv.px[plate] = col("steel", 1)
    cv.px[plate & (row == 107)] = col("steel", 0)
    cv.px[plate & (row == 111)] = col("steel", 3)


# ------------------------------------------------------------------------------- her arms
def raised(info, side):
    """Front view: that hand is above her shoulder."""
    ys = np.nonzero((info.hands & side).any(1))[0]
    return bool(len(ys)) and int(ys.min()) < 58


def bracer_front(cv, info):
    """On her forearm, wherever the pose puts it: the silver bracer, one blade on it, a glove below."""
    yy, xx = grid()
    mine = xx < 36
    pose = info.poses["L"]
    path = np.array(lo.lb.cubic((26.0, 47.0), pose["c1"], pose["c2"], pose["wrist"], 26)) + (0, lo.SH)
    away = np.stack([(xx - x) ** 2 + (yy - y) ** 2 for x, y in path])
    arm = info.arms & mine & (away.argmin(0) >= 15) & (away.min(0) <= 25)
    cv.paint(arm, "steel")
    if arm.sum() > 6:
        lo._spike(cv, path[18], path[21] - path[15], -1)
    cloth(cv, info.hands & mine, "rc_black")


def bandage(cv, mask):
    yy, xx = grid()
    done = cloth(cv, mask, "cream2")
    cv.px[done & ((yy + xx // 2) % 5 == 0)] = col("cream2", 2)


def bandaged_front(cv, info):
    bracer_front(cv, info)
    yy, xx = grid()
    bandage(cv, (info.arms | info.hands) & (xx >= 36) & band(0 if raised(info, xx >= 36) else 68, H))
    cv.px[line([(55, 90), (57, 97), (55, 102)]) & (cv.px[..., 3] == 0)] = col("cream2", 1)


def bracer_masks(cv, info):
    _, right = left_arm(info)
    mine = part(info, right)
    arm = ad.along_arm(info, 0.55, 0.85) & mine
    done = cloth(cv, arm, "steel")
    ys, xs = np.nonzero(done)
    if len(ys) > 6:                                             # the one blade, out behind her forearm
        low = ys > np.median(ys)
        along = (xs[low].mean() - xs[~low].mean(), ys[low].mean() - ys[~low].mean())
        lo._spike(cv, (xs.mean(), ys.mean()), along, 1)
    cloth(cv, ad.along_arm(info, 0.85, 1.01) & mine, "rc_black")


def bandaged_masks(cv, info):
    bracer_masks(cv, info)
    left, _ = left_arm(info)
    bandage(cv, ad.along_arm(info, 0.35, 1.01) & part(info, left))


def blend(cv, mask, level):
    """The claw grows out of a dark sleeve: no edge where it starts, only one colour dithering into the next.
    level: how far along it each pixel is, in front-view rows from the seam (16 and more = the claw's own paint)."""
    yy, xx = grid()
    checker = (xx + yy) % 2 == 0
    sparse = (xx % 2 == 0) & (yy % 2 == 0)
    steps = [("rc_black", 1), ("rc_red", 3), ("rc_red", 2), ("rc_red", 1), ("rc_claw", 1)]
    gives = [np.zeros((H, W), bool), sparse | ((xx % 4 == 1) & ~checker), checker, ~sparse]
    for i in range(len(steps) - 1):
        for k in range(4):
            here = mask & (np.floor(level).astype(int) == i * 4 + k)
            cv.px[here & ~gives[k]] = col(*steps[i])
            cv.px[here & gives[k]] = col(*steps[i + 1])


def embers(cv, lines):
    for pts in lines:
        cv.px[line(pts) & lo.is_mat(cv.px, "rc_claw")] = col("rc_claw", 0)


def claw_front(cv, info):
    bracer_front(cv, info)
    yy, xx = grid()
    up_ = raised(info, xx >= 36)
    arm = (info.arms | info.hands) & (xx >= 36) & band(0 if up_ else 67, H)
    ys, xs = np.nonzero(arm)
    if not len(ys):
        return
    # the paw, placed by the end of her arm, so it goes where her arm goes
    dx, dy = int(xs.max()) - 54, int(ys.max()) - 102
    paw = poly(*[(x + dx, y + dy) for x, y in ((49, 82), (56, 78), (55, 83), (63, 80), (60, 87), (68, 90), (62, 94), (66, 104),
                                               (64, 114), (60, 103), (59, 115), (56, 104), (52, 112), (52, 100), (47, 102),
                                               (50, 93), (47, 86))])
    if up_:                                                    # the whole raised arm burns, the talons above her hand
        hand = info.hands & (xx >= 36)
        hy, hx = np.nonzero(hand)
        tx, ty = float(np.median(hx)), int(hy.min())
        talons = poly(*[(tx + x, ty + y) for x, y in ((-3, 5), (-5, -2), (-1, 2), (1, -5), (3, 2), (8, -2), (5, 4), (9, 5), (3, 8))])
        cv.paint(arm | grow(hand) | talons, "rc_claw")
        low = int(ys.max())                                    # dark at her shoulder, the lower end now
        blend(cv, arm & ~hand, (low - yy) * 0.6)
        return
    cv.paint(arm | paw, "rc_claw")
    core = poly(*[(x + dx, y + dy) for x, y in ((52, 85), (58, 87), (59, 94), (55, 98), (50, 92))])
    cv.paint(core, "rc_red", outline=False, shade=False)
    embers(cv, [[(52 + dx, 87 + dy), (57 + dx, 92 + dy), (58 + dx, 100 + dy)], [(54 + dx, 95 + dy), (53 + dx, 104 + dy)]])
    blend(cv, arm | paw, yy - 67)


def claw_masks(cv, info):
    bracer_masks(cv, info)
    left, _ = left_arm(info)
    mine = part(info, left)
    arm = ad.along_arm(info, 0.2, 1.01) & mine
    hand = ad.along_arm(info, 0.8, 1.01) & mine
    ys, xs = np.nonzero(hand)
    if not len(ys):
        return
    cx, cy = float(np.median(xs)), float(np.median(ys))
    paw = poly(*[(cx + x, cy + y) for x, y in ((-5, -7), (1, -9), (8, -10), (6, -4), (13, -3), (7, 1), (10, 11), (4, 4),
                                               (3, 14), (0, 5), (-5, 12), (-4, 3), (-10, 8), (-7, -1))])
    if info.pouch:
        paw &= ~part(info, "torso", "bust", "near_leg")          # the far arm: her body is in front of it
    whole = arm | grow(hand) | paw
    cv.paint(whole, "rc_claw")
    embers(cv, [[(cx - 1, cy - 8), (cx + 1, cy), (cx + 3, cy + 9)], [(cx - 2, cy), (cx - 4, cy + 8)]])
    level = np.full((H, W), 99.0)
    level[whole] = 99
    for n, start in enumerate(np.arange(0.62, 0.2, -0.03)):      # rows from the top of the sleeve, measured along the arm
        level[arm & ~ad.along_arm(info, float(start), 1.01)] = (start - 0.2) / 0.42 * 16
    blend(cv, arm, level)


# ------------------------------------------------------------------------------- the tattered coat
def coat_behind(cv):
    """From the front her coat shows its lining, tattered below, the black outside turned over along each edge."""
    m = poly((23, 60), (48, 60), (54, 68), (57, 86), (62, 112), (58, 107), (57, 117), (52, 105), (49, 113), (45, 101), (41, 97),
             (30, 97), (26, 105), (22, 101), (19, 116), (15, 106), (12, 117), (10, 108), (7, 113), (13, 86), (17, 68))
    cv.paint(m, "rc_lining")
    for side in BOTH:
        edge = side(poly((22, 61), (16, 70), (12, 87), (7, 113), (10, 108), (12, 112), (15.5, 90), (19.5, 72), (26, 63))) & m
        cv.paint(edge, "rc_black", outline=False, rim=1)


def coat_collar(cv):
    for side in BOTH:
        flap = side(poly((16, 69), (19, 64), (24, 63), (27, 66), (24, 68), (21, 67), (20, 71), (18.5, 69)))
        cv.paint(flap, "rc_black", rim=1)
        cv.px[side(line([(19, 65), (24, 64), (26.5, 66)]))] = col("rc_red", 1)


def coat_front(cv, info):
    sleeve = info.arms & band(67, 79)
    cloth(cv, sleeve, "rc_black")
    cloth(cv, info.arms & band(78, 79), "rc_red")
    cv.px[info.arms & band(78, 79) & lo.is_mat(cv.px, "rc_black")] = col("rc_red", 1)
    coat_collar(cv)


def coat_sleeves(cv, info):
    done = cloth(cv, ad.along_arm(info, 0.0, 0.45), "rc_black")
    cv.px[done & ad.along_arm(info, 0.39, 0.45)] = col("rc_red", 1)


_cloak = lo.side_cloak("rc_black", 116, jag=True)


def coat_masks(cv, info):
    _cloak(cv, info)
    coat_sleeves(cv, info)
    dx, dy = info.sd
    t = Canvas()                                               # the collar, slipped down to her shoulder
    t.paint(poly((36, 63), (41, 58.5), (47, 58), (52, 62), (49, 61.5), (49.5, 67), (45, 65), (42, 68), (41, 65)), "rc_black",
            rim=1)
    t.px[line([(37, 63), (41.5, 59.5), (46.5, 59)])] = col("rc_red", 1)
    t.paint(ell(39, 62, 42, 65), "steel", rim=1)
    t.px[:] = np.roll(t.px, (dy, dx), axis=(0, 1))
    cv.blit(t)


# ------------------------------------------------------------------------------- her hair
def hair_behind(cv):
    """Long, loose, flying out to one side, its ends in locks."""
    m = poly((27, 33), (44, 33), (47, 46), (50, 58), (55, 68), (61, 72), (65, 82), (60, 80), (64, 96), (57, 88), (59, 100),
             (52, 88), (47, 74), (42, 62), (29, 62), (26.5, 70), (25, 58), (25, 44))
    m |= poly((42, 46), (24, 46), (24.2, 55), (25.5, 64), (28.5, 73), (30, 79), (30.5, 72), (33, 80), (35.5, 86),  # and the
              (35.2, 77), (38.5, 86), (42, 93), (41.2, 84), (45, 92), (49, 98), (48, 88), (52, 90), (53, 78),       # rest of
              (47, 60))                                                                                   # it behind her
    cv.paint(m, "rc_hair")
    inner = m & ~grow(~m)
    for pts, tone in ((((44, 42), (43, 56), (46, 70), (51, 82)), 0), (((38, 46), (39, 60), (43, 74), (43, 85)), 0),
                      (((42, 66), (41, 74), (45, 84), (48, 92)), 0), (((34, 52), (34, 66), (38, 76), (38, 83)), 0),
                      (((41, 54), (41, 68), (45, 80), (50, 91)), 3), (((36, 58), (36, 70), (40, 80), (41, 86)), 3),
                      (((31, 60), (32, 72), (35, 79)), 3)):
        cv.px[line(list(pts)) & inner] = col("rc_hair", tone)
    for pts in (((44, 40), (49, 60), (59, 76), (62, 92)), ((45, 50), (50, 70), (58, 86)), ((27, 42), (26.5, 56), (26, 66))):
        cv.px[line(list(pts)) & m] = col("rc_hair", 0)


def _capped(cv, shape, seams, lights):
    """Crown and locks as one piece: one outline round the lot, and only soft strand lines where a lock parts from it."""
    cv.paint(shape, "rc_hair")
    inner = shape & ~grow(~shape)
    for pts in seams:
        cv.px[line(pts) & inner] = col("rc_hair", 3)
    for pts in lights:
        cv.px[line(pts) & inner] = col("rc_hair", 0)


def hair_front(cv, head):
    """Long bangs parted to one side, and a braid bound in cloth over her left shoulder."""
    crown = poly((25, 40), (25, 34), (26.5, 31.5), (30, 29.5), (35.5, 28.5), (41.5, 29.5), (44.5, 31.5), (46, 34.5), (46.5, 40),
                 (44.5, 36.5), (43, 39), (41.5, 34.5), (38, 37), (37.5, 33.5), (34, 36), (30, 41), (31, 35), (28, 38), (27, 35.5))
    left = poly((25, 34), (27.5, 35), (25.5, 44), (23.5, 54), (22.5, 46), (23.3, 40), (24.3, 36))
    right = poly((43.5, 34), (46, 34.5), (46.8, 40), (48, 46), (47, 50), (45, 44), (43.5, 38))
    _capped(cv, crown | left | right, (((27.5, 37), (25.5, 44), (24.5, 49)), ((43.8, 38), (45, 44), (46.5, 48))),
            (((38, 30), (33, 33), (31, 36)), ((39, 30), (44, 34))))
    for y, x, w in ((50, 44, 4), (54, 43, 4), (58, 42.5, 4), (62, 43, 3.5)):
        cv.paint(ell(x, y, x + w, y + 5), "rc_hair", rim=1)
    cv.paint(rect(43, 66.5, 46.5, 69), "cream2", rim=1)
    cv.paint(poly((43, 69), (46.5, 69), (46, 75), (44.5, 72), (43.5, 74)), "rc_hair", rim=1)


# In profile and at 60 degrees the hair is the front view's own shapes, moved over to where her head is seen from the
# side: the same crown and strand lines, the same two locks, the same long hair flying out behind and the same braid.
def _moved(pts, dx=3, dy=3):
    return [(x + dx, y + dy) for x, y in pts]


_CROWN = ((25, 40), (25, 33), (28.5, 30), (35.5, 28.5), (42.5, 30), (46, 33), (46, 40), (44.5, 36.5), (43, 39), (41.5, 34.5),
          (38, 37), (37.5, 33.5), (34, 36), (30, 41), (31, 35), (28, 38), (27, 35.5))                 # hair_front's
_FLYING = ((34, 33), (44, 33), (47, 46), (50, 58), (55, 68), (61, 72), (65, 82), (60, 80), (64, 96), (57, 88), (59, 100),
           (52, 88), (47, 74), (42, 62), (38, 50), (35, 40))                                            # hair_behind's


def _drawn_in(pts):
    """From the side her head is not as deep as the front's hair is wide: what is behind her ear comes in toward it."""
    return [(x if x <= 38 else 38 + (x - 38) * 0.6, y) for x, y in pts]


def far_hair(cv):
    """Her far (right) lock, the left one of the front view: from her brow, behind her face, out again under her chin."""
    cv.paint(poly(*_moved(((25, 35), (28.5, 34), (25.5, 44), (23.5, 54), (22.5, 46), (23.5, 40)))), "rc_hair", rim=1)
    cv.paint(poly((27, 56), (32, 56), (31.5, 62), (28, 68), (24.5, 76), (24.5, 68), (21, 70), (25, 62)), "rc_hair")


# the front of her hair from the side, rounded down over the brow (the user's drawn silhouette)
_CAP_SIDE = ((25.5, 42.8), (25.8, 39), (27.5, 35.5), (30.5, 33), (34.5, 31.5), (39, 31.5), (42.5, 33), (44.3, 35.5), (45, 40),
             (44.5, 44), (43, 42), (41.5, 37), (39, 43), (38, 35.5), (34.5, 41.5), (34, 35), (31, 41.5), (30, 36), (27.5, 44.5))
_CAP_60 = ((22.5, 47), (22.2, 42), (23.5, 37.5), (26, 34.5), (30, 32), (34.5, 31.5), (38.5, 32), (41, 34), (42.8, 37), (43, 41),
           (42.5, 44), (41, 42), (39, 37), (37, 42), (35.5, 35), (32, 39.5), (30.5, 34.5), (25.5, 44.5), (26, 37), (25.5, 40), (24.5, 43))


def _locks(cv, info, ahead=0):
    """ahead: how much further forward the crown sits (the 60 degree head, whose brow stands out more)."""
    fall = poly(*[(max(x, 41.5) if y < 66 else x, y) for x, y in _moved(_FLYING, -5, 2)])    # behind her eye and cheek
    masks = getattr(info, "masks", None)
    if masks and "near_arm" in masks:                          # her near arm is in front of the fall
        dx, dy = info.hd
        arm = np.roll(grow(masks["near_arm"]), (-dy, -dx), axis=(0, 1))
        arm[:52] = False
        fall &= ~arm
    over = 3 - ahead
    cap = poly(*(_CAP_60 if ahead else _CAP_SIDE))
    lock = poly(*_drawn_in(_moved(((43.5, 34), (46, 35), (48, 46), (47, 50), (45, 44)), 3 - ahead // 2)))
    # crown, lock and long hair are one piece: separate outlines ran side by side behind her head
    whole = fall | cap | lock
    whole |= ~grow(~grow(whole))       # no slits between the three: each would get its own outlines
    _capped(cv, whole, (), (_moved(((38, 30), (33, 33), (31, 36)), over), _drawn_in(_moved(((39, 30), (44, 34)), over))))
    inner = whole & ~grow(~whole)
    cv.px[line(_drawn_in(_moved(((43, 36), (44.5, 43), (46, 49)), 3 - ahead // 2))) & inner] = col("rc_hair", 2)
    for pts in (((45, 52), (49, 60), (59, 76), (62, 92)), ((45, 56), (48, 70), (56, 86))):
        cv.px[line(_moved(pts, -5, 2)) & inner] = col("rc_hair", 0)
    for y, x, w in ((50, 38, 4), (54, 37, 4), (58, 36.5, 4), (62, 37, 3.5)):                          # the braid
        cv.paint(ell(x, y, x + w, y + 5), "rc_hair", rim=1)
    cv.paint(rect(37, 66.5, 40.5, 69), "cream2", rim=1)
    cv.paint(poly((37, 69), (40.5, 69), (40, 75), (38.5, 72), (37.5, 74)), "rc_hair", rim=1)


def chin_hair(cv, head):
    """20 and 35 degrees: the end of that lock under her chin, behind her."""
    cv.paint(poly((25, 48), (30, 50), (29, 57), (31, 60), (27, 64), (26, 71), (25.5, 65), (22, 67), (24.5, 60), (23, 54)), "rc_hair")


def _past(px):
    """What of her head would show behind the hair (tips of horns and cheek spines): the hair closes over it."""
    yy, xx = np.mgrid[0:px.shape[0], 0:px.shape[1]]
    return (px[..., 3] == 0) & (yy >= 26) & (yy < 56) & (xx >= 44)


def side_hair(cv, info, ahead=0):
    t = Canvas()
    far_hair(t)
    head = getattr(info, "head", None)
    if head is not None and head.shape == t.px.shape:
        t.px[head[..., 3] > 0] = 0
    cv.blit(t)
    _locks(cv, info, ahead)
    info.outside = _past(cv.px if head is None else np.where(head[..., 3:] > 0, 0, cv.px))


def side_hair_60(cv, info):
    """Her brow stands further forward at 60 degrees, and so does the crown."""
    _locks(cv, info, 3)


def _cover_nub(draw):
    """35 degrees: the tip of a horn must not poke out beside the hair."""
    def go(cv, ctx):
        t = Canvas()
        draw(t, ctx)
        if ctx.head is not None:
            nub = (ctx.head[..., 3] > 0) & (t.px[..., 3] == 0)
            nub[:30] = nub[40:] = False
            nub[:, :44] = False
            t.px[nub] = col("rc_hair", 3)
        cv.blit(t)
    return go


def _closed(draw):
    """The same on the 60 degree head, after the drawing has been moved onto it."""
    def go(cv, ctx):
        t = Canvas()
        draw(t, ctx)
        ctx.outside = _past(t.px)
        cv.blit(t)
    return go


def hair_views():
    turned = nods.turn(hair_front, side_hair)
    turned["H2"] = (None, _cover_nub(turned["H2"][1]))
    for name, dx in (("H20", 1), ("H2", 2)):
        turned[name] = (lo.from_front(chin_hair, dx, -1), turned[name][1])
    turned["H60"] = (lambda cv, ctx: lo.from_side(lambda t, _: far_hair(t), 0, -2)(cv, ctx), nods.turn(hair_front, side_hair_60)["H60"][1])
    turned["H60"] = (turned["H60"][0], _closed(turned["H60"][1]))
    return dict(behind=hair_behind, head=hair_front, side=dict(head=side_hair), tq_head=turned)


# ------------------------------------------------------------------------------- from behind (the dive)
def back_bodice(cv, info):
    cloth(cv, info["torso"] & md.rows(52, 74), "rc_red")
    cv.px[info["torso"] & md.rows(52, 53)] = col("rc_black", 1)
    for y in range(57, 72, 4):
        cv.px[line([(33, y), (38, y + 3)]) & info["torso"]] = col("rc_black", 1)
        cv.px[line([(38, y), (33, y + 3)]) & info["torso"]] = col("rc_black", 1)


def back_belts(cv, info):
    cv.px[line([(24, 83), (47, 90)], 2) & info["torso"]] = col("rc_black", 0)
    for x in (27, 32, 37, 42):
        put(cv, [(x, 83 + (x - 24) * 7 // 23)], "steel", 0)


def back_shorts(cv, info):
    m = (info["torso"] | info["legs"]) & md.rows(78, 90) if "legs" in info else info["torso"] & md.rows(78, 90)
    cloth(cv, m, "rc_black")
    cv.paint(poly((25, 79), (46, 79), (46.6, 82.5), (24.4, 82.5)) & info["torso"], "rc_black", rim=1)


def back_stockings(cv, info):
    yy = grid()[0]
    legs = info["legs"] & md.rows(97, 117) if "legs" in info else np.zeros((H, W), bool)
    holes = ((yy >= 101) & (yy <= 103)) | ((yy >= 110) & (yy <= 111))
    cloth(cv, legs & ~(holes & (grid()[1] % 7 < 4)), "rc_black")


def back_sabatons(cv, info):
    legs = info["legs"] & md.rows(111, H - 1) if "legs" in info else np.zeros((H, W), bool)
    done = cloth(cv, legs, "steel")
    cv.px[done & md.rows(111, 111)] = col("steel", 0)


def _back_arms(cv, info, left_mat):
    """From behind her left arm is on the viewer's left."""
    ys = np.nonzero(info["hands"].any(1))[0]
    if not len(ys):
        return
    top = int(ys[0])
    yy, xx = grid()
    right = info["arms"] & (xx >= 36) & md.rows(top - 9, top - 1)
    cloth(cv, right, "steel")
    cloth(cv, info["hands"] & (xx >= 36), "rc_black")
    left = (info["arms"] | info["hands"]) & (xx < 36)
    if left_mat == "cream2":
        bandage(cv, left & md.rows(top - 14, H - 1))
    else:
        cloth(cv, left & md.rows(top - 18, H - 1), "rc_claw")
        cv.px[left & md.rows(top - 18, top - 15) & lo.is_mat(cv.px, "rc_claw")] = col("rc_red", 3)


def back_bandaged(cv, info):
    _back_arms(cv, info, "cream2")


def back_claw(cv, info):
    _back_arms(cv, info, "rc_claw")


def back_coat(cv, info):
    """The long tattered coat down her back, over her tail."""
    m = poly((20, 46), (30, 50), (41, 50), (51, 46), (50, 62), (55, 82), (59, 103), (54, 96), (51, 106), (46, 95), (41, 101),
             (36, 93), (31, 101), (25, 95), (20, 106), (17, 96), (12, 103), (16, 82), (21, 60))
    cv.paint(m, "rc_black")
    for a, b in (((29, 56), (21, 95)), ((42, 56), (50, 95)), ((35.5, 58), (35.5, 92))):
        cv.px[line([a, b]) & m] = col("rc_black", 2)
    cv.px[line([(20.5, 46.5), (30, 50.5), (41, 50.5), (50.5, 46.5)])] = col("rc_red", 1)


def back_sleeves(cv, info):
    cloth(cv, info["arms"] & md.rows(md.SHOULDERS, 60), "rc_black")


def back_hair(cv, ctx):
    """The front view's own hair turned round: the same flying mass and locks and the same crown, mirrored as they are
    from behind, with the back of her head where the face was. The braid hangs in front of her shoulder, out of sight."""
    behind, front = Canvas(), Canvas()
    hair_behind(behind)
    hair_front(front, ctx.head)
    m = behind.px[..., 3] > 0
    cap = front.px[..., 3] > 0
    cap[50:] = False                                                # without the braid
    m |= cap
    m |= poly((25, 40), (28, 34), (43, 34), (46, 40), (46, 50), (42, 56), (29, 56), (25, 50))     # no face from here
    m = m[:, ::-1]
    cv.paint(m, "rc_hair")
    inner = m & ~grow(~m)
    for pts, tone in ((((44, 40), (49, 60), (59, 76), (62, 92)), 0), (((45, 50), (50, 70), (58, 86)), 0),   # hers, behind
                      (((27, 42), (26.5, 56), (26, 66)), 0), (((38, 30), (33, 33), (29, 39), (28, 48)), 0),
                      (((39, 30), (44, 34), (45, 44)), 0), (((36, 31), (37, 42), (41, 52), (45, 60)), 3),
                      (((44, 42), (43, 56), (46, 70), (51, 82)), 0), (((38, 46), (39, 60), (43, 74), (43, 85)), 0),  # on
                      (((42, 66), (41, 74), (45, 84), (48, 92)), 0), (((34, 52), (34, 66), (38, 76), (38, 83)), 0),   # across
                      (((41, 54), (41, 68), (45, 80), (50, 91)), 3), (((36, 58), (36, 70), (40, 80), (41, 86)), 3),   # her
                      (((31, 60), (32, 72), (35, 79)), 3)):                                                           # back
        cv.px[line([(71 - x, y) for x, y in pts]) & inner] = col("rc_hair", tone)


# ------------------------------------------------------------------------------- the pieces, for lily_items
# What the separate arm parts wear. "R": her left arm where the parts have a side (the viewer's right) and the near arm
# of the bow and tool rigs, which is her left when she faces left.
BRACER = dict(fore=("steel", 0.3, 0.95), hand="rc_black", spike=True)
PIECES = [  # id, slot, front painter, masks painter, what the separate arm parts wear
    ("laced_bodice", "top", bodice_front, bodice_masks, None),
    ("belted_shorts", "bottom", shorts_front, shorts_masks, None),
    ("ragged_belts", "waist", belts_front, belts_masks, None),
    ("torn_stockings", "legs", stockings_front, stockings_masks, None),
    ("silver_sabatons", "feet", sabatons_front, sabatons_masks, None),
    ("bandaged_arm", "arms", bandaged_front, bandaged_masks,
     dict(BRACER, R=dict(upper=("cream2", 0.6), fore=("cream2", 0.0, 1.0), hand="cream2"))),
    ("claw_arm", "arms", claw_front, claw_masks,
     dict(BRACER, R=dict(upper=("rc_black", 0.6), fore=("rc_claw", 0.0, 1.0), hand="rc_claw", paw="rc_claw"))),
]
BACK_BODY = {"laced_bodice": back_bodice, "belted_shorts": back_shorts, "ragged_belts": back_belts, "torn_stockings": back_stockings,
             "silver_sabatons": back_sabatons, "bandaged_arm": back_bandaged, "claw_arm": back_claw, "tattered_coat": back_sleeves}
BACK_OVER_TAIL = {"tattered_coat": back_coat}
BACK_BENT = {"belted_shorts": md.bent_shorts("rc_black", "rc_black"), "ragged_belts": md.bent_belt_band("rc_red")}
BACK_HEADS = {"black_mane": back_hair}
