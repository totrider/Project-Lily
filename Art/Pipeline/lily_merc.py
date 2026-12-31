"""The two mercenary sets as single pieces in every view (front designs as approved on the lily_themed sheet): the blue one
with the bolted plate on her left shoulder (it goes with the spiky yellow hair of lily_nods) and the black "first class" one
with a plate on each shoulder and swept-back black hair. Built like lily_ragcoat_items: a front painter per piece, a mask
painter for the side and turn frames, then the views from behind. The guard with its two belts is shared by both."""
import numpy as np

import lily_adventure as ad
import lily_modern as md
import lily_outfits as lo
import lily_wardrobe2 as w2
import lily_work as wk
from lily_modern import H, W, arms_of, band, cloth, col, on_body, part, put, wrap
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect

box = lo.box
LEFT, RIGHT = (lambda m: m), mirror                  # as the viewer sees her
BOTH = (LEFT, RIGHT)
MAT.update({   # (highlight, base, shade, line)
    "mc_blue": ("5b6a9e", "3a4674", "272f54", "0e1228"),
    "mc_black": ("4b4c5c", "2c2c38", "1c1c26", "08080e"),
    "mc_iron": ("b4bccb", "7a8496", "505a6e", "1e2433"),
    "mc_hair": ("7478a0", "383a54", "1f2032", "08080f"),
    "mc_brown": ("a67646", "7b512b", "56361a", "26150a"),
    "mc_cuff": ("c8b07e", "9c8456", "6e5b38", "332812"),
})


def grid():
    return np.mgrid[0:H, 0:W]


def turning():
    """How far round she is on a turn frame."""
    import lily_tq as tq
    return tq.TURN


def reds(cv):
    """(her skin's lit colours and her cream, her own dark red lines) as they stand in the drawing."""
    r_, g, b = (cv.px[..., i].astype(int) for i in range(3))
    on, red = cv.px[..., 3] > 0, (r_ > 2 * g) & (r_ > 2 * b)
    return on & (red & (r_ >= 150) | lo.is_mat(cv.px, "cream")), on & red & (r_ < 150)


def relined(cv, mat, where):
    """Where cloth ends, the line round it is the cloth's own, not her red one."""
    cv.px[reds(cv)[1] & where & grow(lo.is_mat(cv.px, mat, (0, 1, 2)))] = col(mat, 3)


# ------------------------------------------------------------------------------- the ribbed sweater with its harness
def knit(mat):
    def front(cv, info):
        m = poly((30.5, 57), (40.5, 57), (45, 60), (46.5, 66), (44.5, 73), (43.5, 79), (44.5, 86), (26.5, 86), (27.5, 79),
                 (26.5, 73), (24.5, 66), (26, 60))
        cv.paint(on_body(m, info), mat)
        for x in range(28, 45, 3):
            cv.px[on_body(line([(x, 62), (x, 82)]) & m, info)] = col(mat, 2)
        cv.paint(rect(30.5, 55, 40.5, 59.5), mat, rim=1)                                        # the high collar
        for x in (32, 34, 37, 39):
            cv.px[box(x, 56, x, 59)] = col(mat, 2)
        for side in BOTH:
            strap = on_body(side(poly((28, 59), (30, 59), (31, 80), (29, 80))), info)
            cv.paint(strap, "mc_brown", rim=1)
            cv.px[side(box(29, 69, 30, 70)) & strap] = col("steel", 0)

    def masks(cv, info):
        bare = cv.px.copy()
        wrap(cv, info, front)
        dy = info.hd[1]
        yy, xx = grid()
        off = (bare[..., 3] == 0) & (yy < 63 + info.sd[1])      # nothing standing up past her shoulders
        cv.px[off] = bare[off]
        body = part(info, "torso", "bust") & ~arms_of(info) & band(60, 82, info.sd[1])
        body |= band(62, 70, info.sd[1]) & ~grow(arms_of(info)) & ~part(info, "tail")            # her throat over the chest
        cv.px[reds(cv)[0] & body] = col(mat, 2)
        relined(cv, mat, body & ~grow(arms_of(info)))
        neck = band(57, 61, dy) & ~arms_of(info)
        if info.joints is not None:                             # in profile her jaw reaches lower, in front of the neck
            neck &= (yy >= 60 + dy) | (xx >= 36 + info.hd[0]) & (yy >= 58 + dy)
        done = cloth(cv, neck, mat)
        cv.px[done & (xx % 3 == 0)] = col(mat, 2)
        ys, xs = np.nonzero(done)
        if len(ys):
            for x in np.unique(xs):                             # its rolled top edge
                y = ys[xs == x].min()
                cv.px[y, x] = col(mat, 0)
    return front, masks


def back_knit(mat):
    def go(cv, info):
        m = info["torso"] & md.rows(md.SHOULDERS, 80)
        cloth(cv, m, mat)
        for x in range(26, 47, 3):
            cv.px[line([(x, 50), (x, 78)]) & m] = col(mat, 2)
        for a, b in (((29, 44), (33, 72)), ((42, 44), (38, 72))):                                # the harness, meeting at the belt
            cv.px[line([a, b], 2) & info["torso"]] = col("mc_brown", 1)
            cv.px[line([a, b]) & info["torso"]] = col("mc_brown", 0)
        relined(cv, mat, grow(info["torso"]) & ~grow(info["arms"]) & md.rows(md.SHOULDERS, 66))
    return go


# ------------------------------------------------------------------------------- the baggy trousers
HEM = 112


def trousers(mat):
    def front(cv, info):
        wk.cover(cv, info, mat, HEM)
        for side, lift in ((LEFT, info.lift_l), (RIGHT, info.lift_r)):
            leg = side(poly((26, 85), (35.5, 85), (35.2, 98), (34.6, 104 - lift), (34.2, HEM - 3 - lift), (32, HEM - .6 - lift),
                            (24, HEM - .6 - lift), (20.2, HEM - 4 - lift), (19.2, 103 - lift), (19.6, 95), (22.5, 89)))
            if info.sit:
                continue
            cv.paint(on_body(leg, info), mat)
        wk.two_legs(cv, mat, 97, HEM)
        for side, lift in ((LEFT, info.lift_l), (RIGHT, info.lift_r)):
            on = lo.is_mat(cv.px, mat)
            cv.px[side(line([(24, 98), (22.5, 105 - lift)])) & on] = col(mat, 2)
            cv.px[side(line([(24, HEM - 4 - lift), (28, HEM - 2 - lift), (32, HEM - 5 - lift)])) & on] = col(mat, 3)
            cv.px[side(line([(25, HEM - 5 - lift), (28, HEM - 3 - lift)])) & on] = col(mat, 0)

    def masks(cv, info):
        wk.cover_masks(cv, info, mat, HEM + 1)
        row, across = wk.leg_places(info)
        yy, xx = grid()
        for name in ("far_leg", "near_leg"):                    # the cloth bags out above the boots
            leg = wk.between(info, 98, HEM) & part(info, name)
            if leg.sum() < 6:
                continue
            low = leg & (row >= 98)
            bag = leg | lo.moved(low, (1, 0)) | lo.moved(low, (-1, 0))
            ends = low & (row >= 103) & (row <= HEM - 1)
            bag |= lo.moved(ends, (-2, 0)) | lo.moved(ends, (2, 0))
            bag &= ~arms_of(info) & ~(part(info, "tail") & ~leg)
            if name == "far_leg":
                bag &= ~part(info, "near_leg", "torso")
            open_ = leg & (row <= 100)                          # no line where the bag runs on into the thigh
            kept = cv.px.copy()
            cv.paint(bag, mat)
            cv.px[open_] = kept[open_]
            joint = bag & (row >= 101) & (row <= 102) & lo.is_mat(cv.px, mat, (3,)) & lo.moved(bag, (1, 0)) & lo.moved(bag, (-1, 0))
            cv.px[joint] = col(mat, 1)
            inner = bag & ~grow(~bag)
            ys, xs = np.nonzero(inner & (row >= HEM - 8) & (row <= HEM - 3))
            if len(xs) > 12:                                    # two creases where it is gathered into the boot
                x0, x1, y1 = int(xs.min()), int(xs.max()), int(ys.max())
                cv.px[line([(x0 + 1, y1 - 4), ((x0 + x1) // 2, y1)]) & inner] = col(mat, 2)
                cv.px[line([(x1 - 1, y1 - 5), ((x0 + x1) // 2 + 2, y1)]) & inner] = col(mat, 3)
        relined(cv, mat, part(info, "torso", "near_leg", "far_leg") & ~grow(arms_of(info)) & ~grow(part(info, "tail")))
    return front, masks


def back_trousers(mat):
    """From behind: down to the boots, each leg by itself."""
    def go(cv, info):
        yy, xx = grid()
        m = info["torso"] & (yy >= 73)
        for half in (xx < 36, xx >= 36):
            ys = np.nonzero((info["legs"] & half).any(1))[0]
            if len(ys):
                m |= info["legs"] & half & (yy >= 73) & (yy < int(ys[-1]) - 12)
        cloth(cv, m, mat)
        lit, dark = reds(cv)
        crotch = box(33, 80, 38, 104) & ~(info["tail"] if "tail" in info else np.zeros((H, W), bool))
        cv.px[lit & m] = col(mat, 1)
        cv.px[(lit | dark) & crotch & ~(grow(grow(lit & ~crotch)))] = col(mat, 3)
        relined(cv, mat, grow(m) & ~info["arms"])
        cv.px[line([(35.5, 78), (35.5, 90)]) & m] = col(mat, 3)
    return go


# ------------------------------------------------------------------------------- the waist guard and its two belts
def guard_front(cv, info):
    cv.paint(on_body(poly((26, 76), (33, 76), (35.5, 74.5), (38, 76), (45, 76), (45.8, 85), (25.2, 85)), info), "mc_brown", rim=1)
    cv.paint(ell(31, 75.5, 40, 84.5), "mc_brown", rim=1)
    for a, b in (((33, 77), (33, 82)), ((35.5, 77), (35.5, 83)), ((38, 77), (38, 82))):                    # three claw marks
        cv.px[line([a, b])] = col("steel", 1)
    for x in (28, 43):
        put(cv, [(x, 78), (x, 82)], "steel", 0)
    for y, x in ((85.5, 33.5), (89, 39)):                                                                 # the lower one slung
        tilt = 0 if y < 87 else 1.2
        cv.paint(on_body(poly((24.5, y - tilt), (46.5, y + tilt), (46.8, y + tilt + 2), (24.2, y - tilt + 2)), info), "mc_brown", rim=1)
        cv.paint(rect(x, y - .5, x + 3, y + 2), "steel", rim=1)
        put(cv, [(int(x) + 2, int(y) + 1)], "mc_brown", 3)


def _guard_plain(cv, info):
    """The same without plate and buckles, which are not to be stretched round her."""
    cv.paint(on_body(poly((26, 76), (45, 76), (45.8, 85), (25.2, 85)), info), "mc_brown", rim=1)


def guard_masks(cv, info):
    wrap(cv, info, _guard_plain, seam=False)
    dy = info.sd[1]
    hips = ad.hips_of(info) & ~md.kicked(info)
    wk.strip(cv, info, "mc_brown", 85, 87.5)
    ys, xs = np.nonzero(hips & band(88, 91, dy))
    if len(xs):                                                 # the slung one, lower behind her
        x0, x1 = int(xs.min()), int(xs.max())
        slung = poly((x0 - 1, 88 + dy), (x1 + 1, 89.5 + dy), (x1 + 1, 92 + dy), (x0 - 1, 90.5 + dy)) & hips
        cv.paint(slung, "mc_brown", rim=1)
    md.buckle(cv, info, 84.5, 88, "steel", "mc_brown")
    mine = part(info, "torso") & ~arms_of(info) & band(75, 91, dy)
    cv.px[reds(cv)[0] & mine] = col("mc_brown", 2)
    relined(cv, "mc_brown", mine & ~grow(arms_of(info)) & ~grow(part(info, "tail")))
    edge = grow(arms_of(info)) & ~arms_of(info) & lo.is_mat(cv.px, "mc_brown")                              # her gloves are brown too
    cv.px[edge] = col("mc_brown", 3)
    turn = np.radians(md.SIDE_ANGLE if info.joints is not None else turning())
    x, w = md.carried_x(info, 35.5, 80), max(2.0, 4.5 * np.cos(turn))                                       # the plate
    show = part(info, "torso", "bust") & ~arms_of(info)
    plate = ell(x - w, 75.5 + dy, x + w, 84.5 + dy) & show
    cv.paint(plate, "mc_brown", rim=1)
    for d in (-.55, 0, .55) if w > 3 else (-.3, .4):
        cx = int(round(x + d * w - .5))
        cv.px[box(cx, 77 + dy, cx, 82 + dy) & plate & ~grow(~plate)] = col("steel", 1)
    for at in (43, 47):
        sx = int(round(md.carried_x(info, at, 80)))
        for y in (78, 82):
            if show[y + dy, sx]:
                cv.px[y + dy, sx] = col("steel", 0)


def back_guard(cv, info):
    cv.paint(info["torso"] & md.rows(66, 74), "mc_brown", outline=False)
    cv.px[info["torso"] & md.rows(66, 66)] = col("mc_brown", 3)
    cv.px[line([(35.5, 67), (35.5, 73)]) & info["torso"]] = col("mc_brown", 3)
    cv.paint(info["torso"] & md.rows(75, 77), "mc_brown", outline=False, rim=1)
    cv.px[info["torso"] & md.rows(75, 75)] = col("mc_brown", 3)
    cv.px[line([(24, 81), (47, 78)], 2) & info["torso"]] = col("mc_brown", 1)
    cv.px[line([(24, 83), (47, 80)]) & info["torso"]] = col("mc_brown", 3)
    relined(cv, "mc_brown", grow(info["torso"]) & ~info["arms"] & md.rows(65, 84))


# ------------------------------------------------------------------------------- gloves, and a banded bracer on her left
_, _gloves_masks = wk.gloves("mc_brown", "mc_brown", 0.62)


def along_front(info, side, start, end):
    """Front view: the stretch of one arm between two fractions of its curve, wherever the pose puts it."""
    yy, xx = grid()
    at = lo._along_arm(info.poses[side], side) if hasattr(info, "poses") else np.zeros((H, W))
    return info.arms & (xx < 36 if side == "L" else xx >= 36) & (at >= start) & (at < end)


def gloves_front(cv, info):
    sleeve = along_front(info, "L", 0.6, 1.1) | along_front(info, "R", 0.6, 1.1)
    cloth(cv, sleeve | info.hands, "mc_brown")
    cv.px[(along_front(info, "L", 0.6, 0.65) | along_front(info, "R", 0.6, 0.65))] = col("mc_brown", 0)
    cv.px[(along_front(info, "L", 0.68, 0.72) | along_front(info, "R", 0.68, 0.72))] = col("mc_brown", 3)
    relined(cv, "mc_brown", grow(sleeve | info.hands))


def gloves_masks(cv, info):
    _gloves_masks(cv, info)
    cv.px[ad.along_arm(info, 0.62, 0.66) & lo.is_mat(cv.px, "mc_brown")] = col("mc_brown", 3)
    relined(cv, "mc_brown", grow(ad.along_arm(info, 0.62, 1.01)))


def bracer_front(cv, info):
    gloves_front(cv, info)
    m = along_front(info, "R", 0.5, 0.95)
    if m.sum() < 6:
        return
    cv.paint(m, "mc_brown", rim=1)
    for a in (0.55, 0.82):
        cv.px[along_front(info, "R", a, a + 0.05)] = col("steel", 0)
        cv.px[along_front(info, "R", a + 0.05, a + 0.1)] = col("steel", 1)


def bracer_masks(cv, info):
    gloves_masks(cv, info)
    mine = part(info, "far_arm" if info.pouch else "near_arm")
    m = ad.along_arm(info, 0.46, 0.78) & mine
    if m.sum() < 6:
        return
    cv.paint(m, "mc_brown", rim=1)
    for a in (0.5, 0.7):
        cv.px[ad.along_arm(info, a, a + 0.035) & mine] = col("steel", 0)
        cv.px[ad.along_arm(info, a + 0.035, a + 0.07) & mine] = col("steel", 1)


def _from_hand(info):
    """From behind: for every pixel, how far it is from the middle of the hand on its side of her."""
    yy, xx = grid()
    out = np.full((H, W), 99.0)
    for half in (xx < 36, xx >= 36):
        ys, xs = np.nonzero(info["hands"] & half)
        if len(ys):
            out[half] = np.hypot(yy - ys.mean(), xx - xs.mean())[half]
    return out


def back_gloves(cv, info):
    m = info["hands"] | info["arms"] & (_from_hand(info) < 13)
    cloth(cv, m, "mc_brown")
    cv.px[m & info["arms"] & (_from_hand(info) >= 12)] = col("mc_brown", 3)
    relined(cv, "mc_brown", grow(m))


def back_bracer(cv, info):
    back_gloves(cv, info)
    far = _from_hand(info)
    left = info["arms"] & (grid()[1] < 36)                      # from behind her left arm is on the viewer's left
    m = left & (far >= 6) & (far < 18)
    cloth(cv, m, "mc_brown")
    for at in (8, 15):
        cv.px[left & (far >= at) & (far < at + 1)] = col("steel", 1)
        cv.px[left & (far >= at + 1) & (far < at + 2)] = col("steel", 0)
    relined(cv, "mc_brown", grow(m))


# ------------------------------------------------------------------------------- the boots
def boots(mat, trim):
    """Open at the toes, as on the sheet: a broad cuff, a steel strap over the instep, her own toes and claws in front."""
    closed_front, closed_masks = wk.boots(mat, trim, mat, 112, 8.2, 116)

    def toes(cv, before, legs, reach=3):
        r_, g, b_ = (before[..., i].astype(int) for i in range(3))
        claws = (before[..., 3] > 0) & (np.maximum(np.maximum(r_, g), b_) < 80) & (r_ - b_ < 25) & legs & band(112, H)
        near = claws
        for _ in range(reach):
            near = grow(near)
        bare = near & legs & (before[..., 3] > 0)
        edge = grow(bare) & ~bare & lo.is_mat(cv.px, mat)
        cv.px[bare] = before[bare]
        cv.px[edge] = col(mat, 3)

    def front(cv, info):
        if info.sit:
            before = cv.px.copy()
            closed_front(cv, info)
            toes(cv, before, md.front_legs(info, 112), 1)
            return
        t = Canvas()
        w2.boots(t, mat, top=113, cuff=trim, straps="steel")
        yy, xx = grid()
        for half, lift in ((xx < 36, info.lift_l), (xx >= 36, info.lift_r)):
            m = np.roll((t.px[..., 3] > 0) & half, -lift, axis=0)
            cv.px[m] = np.roll(t.px, -lift, axis=0)[m]

    def masks(cv, info):
        before = cv.px.copy()
        closed_masks(cv, info)
        toes(cv, before, part(info, "near_leg", "far_leg"))
        relined(cv, mat, part(info, "near_leg", "far_leg"))
    return front, masks


hero_boots_front, hero_boots_masks = boots("mc_brown", "mc_cuff")
first_boots_front, first_boots_masks = boots("mc_black", "mc_brown")


# ------------------------------------------------------------------------------- the shoulder plates
SHELL = ((28, 55), (30, 57), (29, 60.5), (26, 63.5), (25, 66.5), (20, 67.5), (16, 69.5), (13, 71.5), (11, 70.5), (11.2, 66), (13, 61),
         (16.5, 57), (22, 55))
UNDER = ((12.5, 67), (21, 66), (22, 71), (16, 74.5), (12.5, 76))


def bolt(cv, at, n, length=3):
    """A thin shaft standing out of the plate, and its small lit head."""
    a, n = np.array(at, float), np.array(n, float) / np.hypot(*n)
    tip, q = a + n * length, np.array((-n[1], n[0]))
    cv.paint(line([tuple(a), tuple(tip)]) | line([tuple(tip - q), tuple(tip + q)]), "steel", shade=False)


def stud(cv, x, y, bolts):
    x, y = int(round(x)), int(round(y))
    if bolts:                                                   # a bolt seen end on
        cv.paint(box(x, y, x + 1, y + 1), "steel", shade=False)
    else:
        cv.px[box(x, y, x + 1, y + 1)] = col("steel", 1)
    cv.px[y, x] = col("steel", 0)


def shell(cv, m):
    cv.paint(m, "mc_iron", rim=1)
    cv.px[m & ~np.roll(m, -2, axis=0)] = col("mc_iron", 2)
    cv.px[m & ~np.roll(m, -1, axis=0)] = col("steel", 1)        # its rim


def plate(cv, side, bolts, dx=0.0, wide=1.0, leather=True):
    """The plate as the front shows it: on the point of her shoulder, round it and down the outside of the arm. dx, wide:
    where and how wide on a body that is a little turned."""
    k = lambda x, y: ((W - 1 - x if side is RIGHT else x) + dx, y)
    fit = lambda pts: [k(29 + (x - 29) * .78 * wide, 56 + (y - 55) * .74) for x, y in pts]
    if leather:
        cv.paint(poly(*[k(x, y) for x, y in ((25, 60), (30, 58), (31, 66), (28.5, 69), (26, 67))]), "mc_brown", rim=1)
        for x, y in ((28, 66), (30, 65)):
            x, y = k(x, y)
            cv.px[y, int(round(x))] = col("steel", 0)
    if bolts:
        cv.paint(poly(*fit(UNDER)), "mc_iron", rim=1)
        s = -1 if side is RIGHT else 1
        bolt(cv, k(29 - 8 * wide, 57), (-.2 * s, -1))
        bolt(cv, k(29 - 12 * wide, 61), (-1 * s, -.45))
    shell(cv, poly(*fit(SHELL)))
    x, y = k(22 if bolts else 24.5, 60)
    stud(cv, x - (side is RIGHT), y, bolts)


def cap(cv, x, y, bolts, up=False):
    """The plate on a shoulder seen from the side (x, y: the top of the arm), and on one whose arm is raised or drawn apart."""
    if bolts:
        cv.paint(poly((x - 5, y + 6), (x + 5.5, y + 5), (x + 5, y + 10), (x, y + 11.5), (x - 4.5, y + 10.5)), "mc_iron", rim=1)
        bolt(cv, (x + 1, y - 2), (.15, -1))
        bolt(cv, (x + 5, y + 1), (1, -.5))
    shell(cv, poly((x - 6.5, y + 7), (x - 6.5, y + 2), (x - 4, y - 1.5), (x, y - 3), (x + 4, y - 1.5), (x + 6.5, y + 2), (x + 7, y + 6.5),
                   (x + 1, y + 8)))
    stud(cv, x - 2, y + 2, bolts)


def lifted_arm(info, side):
    """Front view: that arm is raised over her shoulder, or is not on this drawing (the hanging rig turns it)."""
    mine = grid()[1] < 36 if side is LEFT else grid()[1] >= 36
    ys = np.nonzero(((info.arms | info.hands) & mine).any(1))[0]
    return not len(ys) or int(ys.min()) < 40


def plates_front(sides, bolts):
    def front(cv, info):
        for side in sides:
            if lifted_arm(info, side):
                cap(cv, 23 if side is LEFT else W - 1 - 23, 60, bolts)
            else:
                plate(cv, side, bolts)
    return front


def plates_masks(both, bolts):
    def masks(cv, info):
        dy, before = info.sd[1], cv.px.copy()
        body = part(info, "torso", "bust", "near_arm") | (before[..., 3] > 0) & band(0, 58, info.hd[1])
        near = both or not info.pouch                           # the single one is on her left: near when she faces left
        far = both or info.pouch
        flat = info.joints is None and turning() < 45

        def top(name):
            ys, xs = np.nonzero(part(info, name))
            if not len(ys):
                return None
            y = int(ys.min())
            return float(np.median(xs[ys <= y + 6])), y, int(xs[ys <= y + 14].min()), int(xs[ys <= y + 14].max())
        if far:
            at = top("far_arm")
            t = Canvas()
            if flat and at:
                wide = 1 - turning() / 90
                plate(t, LEFT, bolts, at[2] - (29 - 14 * wide), wide, leather=False)
                keep = part(info, "bust") | (before[..., 3] > 0) & band(0, 58, info.hd[1])
            else:                                               # only what stands out past her chest
                near_at = top("near_arm") or (42.0 + info.sd[0], 60 + dy, 0, 0)
                cap(t, round(near_at[0]) - 6, near_at[1] + 1, bolts)
                keep = body
            m = (t.px[..., 3] > 0) & ~keep
            cv.px[m] = t.px[m]
        if near:
            at = top("near_arm") or (42.0 + info.sd[0], 60 + dy, 0, 0)
            if flat:
                wide = 1 - turning() / 220
                plate(cv, RIGHT, bolts, at[3] - (W - 1 - 29 + 14 * wide), wide, leather=turning() < 25)
            else:
                cap(cv, round(at[0]), at[1] + 1, bolts)
    return masks


def back_plates(sides, bolts):
    """From behind; the single one is on the viewer's left, her own left."""
    def go(cv, info):
        for side in sides:
            arm = info["arms"] & (grid()[1] < 36 if side is LEFT else grid()[1] >= 36)
            ys, xs = np.nonzero(arm)
            if not len(ys):
                continue
            y = int(ys.min())
            x = int(round(np.median(xs[ys <= y + 6])))
            x = min(x, 23) if side is LEFT else max(x, W - 24)              # on the point of her shoulder, arms up or down
            t = Canvas()
            cap(t, W - 1 - x if side is LEFT else x, max(y, 46) + 1, bolts)
            px = t.px[:, ::-1] if side is LEFT else t.px
            cv.px[px[..., 3] > 0] = px[px[..., 3] > 0]
    return go


# ------------------------------------------------------------------------------- the black hair
# Slicked straight back from a widow's peak like a porcupine's quills. Every quill of the front has its partner in the
# profile (root, tip, half width); on a turned head it stands part of the way between the two, so they move round her head.
QUILLS = (
    (((26, 44), (20.5, 51), 2.6),     ((37, 43), (39, 47), 1.5)),
    (((25.5, 40), (19.5, 43), 2.2),   ((34, 39), (33, 36), 1.5)),
    (((25, 37.5), (19.5, 35.5), 2),   ((30, 38.5), (28, 33), 1.6)),
    (((25.5, 34.5), (20.5, 29), 2),   ((31, 37.5), (31.5, 28.5), 1.9)),
    (((27, 32), (24, 24), 2.2),       ((32.5, 37), (36, 25.5), 2.2)),
    (((30, 31), (29.5, 21.5), 2.2),   ((34, 36), (40, 26), 2.2)),
    (((33, 30.5), (33, 23), 2.2),     ((36, 36), (46.5, 22), 2.4)),
    (((35.5, 30), (37, 19), 2.4),     ((38, 36), (49.5, 26.5), 2.4)),
    (((38.5, 30.5), (41.5, 22), 2.2), ((39.5, 36.5), (55.5, 25.5), 2.6)),
    (((41.5, 31), (46.5, 21), 2.4),   ((41, 38), (56, 31.5), 2.4)),
    (((44, 33), (49, 27.5), 2),       ((42, 39.5), (60, 34.5), 2.6)),
    (((45.5, 35), (53, 29), 2.2),     ((42.5, 41.5), (57, 40), 2.4)),
    (((46, 37.5), (51.5, 35.5), 2),   ((42.5, 44), (59.5, 45), 2.6)),
    (((46, 40), (52.5, 41), 2),       ((42.5, 46.5), (55, 50), 2.4)),
    (((45, 44), (50.5, 51), 2.6),     ((42, 49), (54.5, 58), 2.8)),
)
_CAP = ((25, 45), (24.3, 38), (25.5, 33), (29, 29.8), (35.5, 28.6), (42, 29.8), (45.6, 33), (46.8, 38), (46, 45))
_CAP_SIDE = ((29, 41), (28.5, 38), (31, 35.5), (35, 34), (40.5, 34), (45.5, 36.5), (48, 40), (47.5, 47), (44.5, 54), (41, 54), (39, 46))
_LOW = (((22.5, 41), (27, 40), (27, 53.5), (24.5, 52), (22, 53.5), (22.5, 47)), ((48.5, 41), (44, 40), (44, 53.5), (46.5, 52), (49, 53.5),
                                                                              (48.5, 47)))
# per view: what the hairline leaves free, the middle of the peak, and the loose lock when it hangs on her far and near side
VIEWS = {
    "front": (((26.6, 41), (27.2, 37.6), (29.5, 35.6), (33, 35), (35.5, 37), (38, 35), (41.5, 35.6), (43.8, 37.6), (44.4, 41)), 35.5,
              ((33, 33), (30, 34), (27.5, 37), (26.5, 41), (27, 46), (29.5, 52)), None),
    "H20": (((24, 43), (26, 38), (28, 36.4), (31, 35.4), (33.2, 37.4), (36, 35.4), (40.5, 36), (43, 38), (43.8, 43)), 33.2,
            ((31.5, 33), (29, 34), (26.5, 37), (25.4, 41), (25.4, 46), (27.4, 51)), ((35, 33), (39, 34), (42.4, 37), (43.4, 41), (43, 46), (41, 51))),
    "H2": (((24, 43), (26.5, 38), (28.5, 36.4), (30.5, 35.6), (32.4, 37.4), (35, 35.4), (39.5, 36), (42.2, 38), (43, 43)), 32.4,
           ((31, 33), (28.5, 34.5), (26.6, 37.5), (25.8, 41), (25.8, 46), (27.6, 51)), ((34, 33), (38, 34), (41.4, 37), (42.4, 41), (42, 46), (40, 51))),
    "H60": (((22, 43), (25.6, 37.4), (28, 36), (30, 37.4), (33, 35.6), (37, 36.6), (39, 39), (39.8, 43)), 30,
            ((29, 34), (26, 36), (24, 39), (23.6, 43), (24.4, 47), (26, 50)), ((32, 34), (36, 35.6), (39, 39), (39.6, 44), (38.6, 49), (36.6, 53))),
    "side": (((22, 44), (28, 40), (29.6, 39.2), (33, 38.8), (36, 39.8), (37.6, 42), (38.4, 46), (38.4, 60), (22, 60)), 31,
             ((30, 37), (27.2, 38.6), (25.6, 41.6), (25.2, 45), (26, 49)), ((32, 37), (35.6, 39), (37.8, 42.6), (38, 48), (36.4, 53))),
}
# how far round each turned head is, and where the front's and the profile's points lie on it
AT = {"H20": (.3, (1, -1), (-1, -3)), "H2": (.52, (1.5, -1), (0, -3)), "H60": (.85, (1, -2), (1, -3))}
FROM = {"front": 41, "H20": 43, "H2": 43, "H60": 44, "side": 46}             # below this row her cheeks are in front of it


def _mixed(t, front, side):
    mix = lambda a, b: tuple((a[i] + front[i]) * (1 - t) + (b[i] + side[i]) * t for i in (0, 1))
    return [(mix(f[0], s[0]), mix(f[1], s[1]), f[2] * (1 - t) + s[2] * t) for f, s in QUILLS]


def _paint_hair(cv, quills, cap_, opening, peak, skin, lock, light=1):
    t = Canvas()
    m = cap_.copy()
    for (x, y), tip, w in quills:
        d = np.array((tip[0] - x, tip[1] - y), float)
        n = np.array((-d[1], d[0])) / np.hypot(*d) * w
        m |= poly((x + n[0], y + n[1]), tip, (x - n[0], y - n[1]))
    m &= ~opening & ~skin
    for y, x in zip(*np.nonzero(m)):                           # nothing hanging by a corner
        if m[max(0, y - 1):y + 2, x].sum() + m[y, max(0, x - 1):x + 2].sum() <= 2:
            m[y, x] = False
    t.paint(m, "mc_hair", shade=False)
    inner = m & ~grow(~m)
    for i, ((x, y), tip, w) in enumerate(quills):              # combed from the hairline back into each quill
        a = np.array((peak + (x - peak) * .7, min(y, 36.0) if peak == 35.5 else y - 1.0))
        b = np.array(tip, float)
        if y > 41 and peak == 35.5:
            continue
        at = lambda v, dx=0, dy=0: (a[0] + (b[0] - a[0]) * v + dx, a[1] + (b[1] - a[1]) * v + dy)
        level = abs(b[0] - a[0]) > abs(b[1] - a[1]) * 1.3
        off = (0, -1) if level else (-1, 0)
        t.px[line([at(0), at(.85)]) & inner] = col("mc_hair", 2)
        t.px[line([at(.2, *off), at(.7, *off)]) & inner] = col("mc_hair", 0 if i % 3 else 1)
    cv.blit(t)
    if lock:
        whole = line(lock)
        cv.px[(np.roll(whole, 1, axis=1) | np.roll(whole, -1, axis=1)) & line(lock[1:], 3) & ~whole & ~m & band(36, H)] = col("mc_hair", 3)
        cv.px[whole] = col("mc_hair", 0)
        cv.px[line(lock[-2:])] = col("mc_hair", 1)


def quill_front(cv, ctx):
    skin = ctx.head[..., 3] > 0 if getattr(ctx, "head", None) is not None else np.zeros((H, W), bool)
    opening, peak, lock, _ = VIEWS["front"]
    cap_ = poly(*_CAP) | poly(*_LOW[0]) | poly(*_LOW[1])
    _paint_hair(cv, _mixed(0, (0, 0), (0, 0)), cap_, poly(*opening), peak, skin & box(0, FROM["front"], W, H), lock)


def quill_side(cv, info):
    head = getattr(info, "head", None)
    skin = head[..., 3] > 0 if head is not None and head.shape == cv.px.shape else np.zeros((H, W), bool)
    opening, peak, far, near = VIEWS["side"]
    keep = skin & box(0, FROM["side"], W, H) & (box(0, 0, 40, H) | box(0, 47, W, H))
    _paint_hair(cv, _mixed(1, (0, 0), (0, 0)), poly(*_CAP_SIDE), poly(*opening), peak, keep, near if info.pouch else far)


def quill_turned(name):
    t, front, side = AT[name]

    def go(cv, ctx):
        skin = ctx.head[..., 3] > 0 if ctx.head is not None else np.zeros((H, W), bool)
        opening, peak, far, near = VIEWS[name]
        move = lambda pts, d: poly(*[(x + d[0], y + d[1]) for x, y in pts])
        cap_ = move(_CAP_SIDE, side) if name == "H60" else move(_CAP, front) | move(_LOW[1], front)
        if name == "H20":
            cap_ |= move(_LOW[0], front)
        face = poly(*opening) | box(0, FROM[name], 40 if name == "H60" else 43, H) & skin
        _paint_hair(cv, _mixed(t, front, side), cap_, face, peak, skin & box(0, FROM[name], W, H), near if ctx.pouch else far)
        ctx.clear = 0                                          # (only what is outside)
        yy, xx = grid()
        ctx.outside = (yy < FROM[name]) & (xx > 43) & (cv.px[..., 3] == 0)                          # no horn past the hair
    return go


def quill_back(cv, ctx):
    """The front's own outline turned round, combed down to her nape."""
    t = Canvas()
    quills = _mixed(0, (0, 0), (0, 0))
    none = np.zeros((H, W), bool)
    cap_ = poly(*_CAP) | poly((23.5, 42), (47.5, 42), (47, 50), (44, 56), (40, 53), (37, 58), (33.5, 53.5), (30, 57), (26.5, 53), (24, 52))
    _paint_hair(t, quills, cap_, none, 35.5, none, None)
    m = t.px[..., 3] > 0
    inner = m & ~grow(~m)
    for a, b in (((30, 37), (27, 50)), ((33, 38), (31, 53)), ((36, 38), (36.5, 54)), ((39, 38), (41, 51)), ((42, 37), (45, 50))):
        t.px[line([a, b]) & inner] = col("mc_hair", 2)
        t.px[line([(a[0] - 1, a[1] + 2), (b[0] - 1, b[1] - 3)]) & inner] = col("mc_hair", 0)
    t.px[:] = t.px[:, ::-1]
    cv.blit(t)


def hair_views():
    return dict(head=quill_front, side=dict(head=quill_side), tq_head={h: (None, quill_turned(h)) for h in AT})


# ------------------------------------------------------------------------------- the pieces, for lily_items
GLOVES = dict(fore=("mc_brown", 0.5, 1.0), hand="mc_brown")
PIECES = [  # id, slot, front painter, masks painter, what the separate arm parts wear ("R": her left, the near one of the rigs)
    ("merc_knit", "top", *knit("mc_blue"), None),
    ("merc_trousers", "bottom", *trousers("mc_blue"), None),
    ("merc_guard", "waist", guard_front, guard_masks, None),
    ("merc_bracer", "arms", bracer_front, bracer_masks, dict(GLOVES, R=dict(GLOVES, fore=("mc_brown", 0.1, 1.0)))),
    ("merc_boots", "feet", hero_boots_front, hero_boots_masks, None),
    ("merc_plate", "neck", plates_front((RIGHT,), True), plates_masks(False, True), dict(R=dict(upper=("mc_iron", 0.4)))),
    ("elite_knit", "top", *knit("mc_black"), None),
    ("elite_trousers", "bottom", *trousers("mc_black"), None),
    ("elite_gloves", "arms", gloves_front, gloves_masks, GLOVES),
    ("elite_boots", "feet", first_boots_front, first_boots_masks, None),
    ("elite_plates", "neck", plates_front(BOTH, False), plates_masks(True, False), dict(upper=("mc_iron", 0.4))),
]
HANDS_IN_FRONT = ("merc_trousers", "merc_guard", "elite_trousers")
lo.COVERS_LEGS |= {"merc_trousers", "elite_trousers"}
SETS = {"merc": ["yellow_spikes", "merc_knit", "merc_trousers", "merc_guard", "merc_bracer", "merc_boots", "merc_plate"],
        "elite": ["swept_quills", "elite_knit", "elite_trousers", "merc_guard", "elite_gloves", "elite_boots", "elite_plates"]}

BACK_BODY = {"merc_knit": back_knit("mc_blue"), "merc_trousers": back_trousers("mc_blue"), "merc_guard": back_guard,
             "merc_bracer": back_bracer, "merc_boots": wk._back_boots("mc_brown", "mc_cuff", 12), "merc_plate": back_plates((LEFT,), True),
             "elite_knit": back_knit("mc_black"), "elite_trousers": back_trousers("mc_black"),
             "elite_gloves": back_gloves, "elite_boots": wk._back_boots("mc_black", "mc_brown", 12),
             "elite_plates": back_plates(BOTH, False)}
BACK_BENT = {"merc_trousers": ad.bent_trousers("mc_blue", "mc_blue"), "elite_trousers": ad.bent_trousers("mc_black", "mc_black"),
             "merc_guard": ad.bent_belt("mc_brown"),
             "merc_boots": lambda cv, info: md._back_shoes(cv, info["shins"], "mc_brown", "mc_cuff", "mc_brown", 8),
             "elite_boots": lambda cv, info: md._back_shoes(cv, info["shins"], "mc_black", "mc_brown", "mc_black", 8)}
BACK_HEADS = {"swept_quills": quill_back}
