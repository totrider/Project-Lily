"""The modern sets as single pieces in every view: metalhead, goth, cottage core, sporty (front designs as approved on the
lily_wardrobe2 sheet). Each body piece has a front painter (on the finished front body, canvas rows, following the pose's
own arms and legs) and a mask painter, which repaints her skin inside the masks of a side or turn frame, so one painter
serves the walk and every turn pose."""
import os

import numpy as np
from PIL import Image

import lily_base2 as lb
import lily_nods as nods
import lily_outfits as lo
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect

W, H, SH = lb.W, lb.H, lb.BODY_SHIFT
col, put, box = lo.col, lo.put, lo.box

MAT.update({   # (highlight, base, shade, line)
    "steel": ("e8eef6", "aab4c4", "737d92", "333a4c"),
    "tee": ("4c4a55", "2e2c35", "1f1d25", "0c0b10"),
    "denim": ("7ea6d8", "4f78b4", "365786", "1c2e4c"),
    "cream2": ("fffaf0", "f4e9d2", "d4c3a2", "87765a"),
    "sage": ("b5cf9c", "8cae74", "668552", "354a2a"),
    "plum": ("a678d0", "7c4cae", "58327f", "2a1545"),
    "white2": ("ffffff", "eef1f6", "bcc3d0", "5c6374"),
    "blackleather": ("77728a", "2b2933", "1a1920", "060508"),
})


# ------------------------------------------------------------------------------- shared
def skin(cv):
    """Her bare skin in a finished drawing (no claws, no cloth)."""
    m = np.zeros(cv.px.shape[:2], bool)
    for mat in ("red", "red_far", "cream", "patch"):
        if mat in MAT:
            m |= lo.is_mat(cv.px, mat)
    return m


def cloth(cv, mask, mat, only=None):
    return lo.retint(cv.px, mask & skin(cv), mat, only)


def band(y0, y1, dy=0):
    return box(0, y0 + dy, W, y1 + dy)


def part(info, *names):
    m = np.zeros((H, W), bool)
    for n in names:
        if n in info.masks:
            m |= info.masks[n]
    return m


def arms_of(info):
    """What shows of her arms: the far one only where her body is not in front of it."""
    return part(info, "near_arm") | (part(info, "far_arm") & ~part(info, "torso", "bust", "near_leg"))


def trunk(info):
    return part(info, "torso", "bust") & ~arms_of(info)


def legs_of(info):
    return part(info, "near_leg", "far_leg") & ~arms_of(info) & ~part(info, "tail")


def front_legs(info, top, lifted=True):
    """Front view: her two legs from a canvas row down, each following its own foot when it is lifted."""
    yy, xx = np.mgrid[0:H, 0:W]
    lift = np.where(xx < 36, info.lift_l, info.lift_r) if lifted else 0
    return (yy >= top - lift) & (xx >= 19) & (xx <= 52) & ~info.arms & ~info.hands & ~info.tailm


def on_body(m, info):
    """Front view: clothes go behind her arms."""
    return m & ~info.arms & ~info.hands


def shin_of(info, start, top_row):
    """The lower leg and foot: measured along the leg's bones in the walk (so it bends with it), by rows when standing."""
    if not getattr(info, "legs", None):
        return legs_of(info) & (np.mgrid[0:H, 0:W][0] >= top_row)
    out = np.zeros((H, W), bool)
    yy = np.mgrid[0:H, 0:W][0]
    for name, joints in (("near_leg", info.legs[0]), ("far_leg", info.legs[1])):
        d = lo.along_leg(joints)
        toe = joints[-1]
        out |= part(info, name) & ((d >= start) | ((d < 0) & (yy >= toe[1] - 5)))
    return out & ~part(info, "near_arm", "tail")


def footwear(mask, cv, mat, cuff, trim, strap, sole):
    """A shoe or boot built round her lower leg: a little wider than the leg, with its own light, outline and a thick
    sole. Open-toed: her claws stay out."""
    claws = lo.is_mat(cv.px, "claw")
    before = cv.px.copy()
    leg = mask & (cv.px[..., 3] > 0) & ~claws
    if not leg.any():
        return
    boot = (leg | lo.moved(leg, (1, 0)) | lo.moved(leg, (-1, 0))) & ~claws
    cv.paint(boot, mat, rim=1)
    bottom = np.nonzero((before[..., 3] > 0).any(1))[0][-1]                 # no lower than she was: her frames are cut
    cv.px[bottom + 1:] = before[bottom + 1:]                                # to one box
    inner = boot & lo.moved(boot, (1, 0)) & lo.moved(boot, (-1, 0))
    cv.px[inner & lo.moved(boot, (2, 0)) & ~lo.moved(boot, (3, 0))] = col(mat, 0)          # a shine down the front of it
    cv.px[boot & cuff] = col(trim, 1)
    band_ = inner & strap & ~cuff
    if trim == "coral":
        cv.px[band_] = col(trim, 1)
    else:
        cv.px[band_] = col(mat, 3)
        xs = np.nonzero(band_)[1]
        if len(xs):
            cv.px[band_ & (np.abs(np.mgrid[0:H, 0:W][1] - int(np.median(xs))) <= 0)] = col("steel", 1)
    low = boot & ~lo.moved(boot, (0, -1))                                                  # the lowest pixel of each column
    low |= lo.moved(low, (0, -1)) & boot
    cv.px[low] = col(sole, 1)
    cv.px[low & ~lo.moved(boot, (0, -1))] = col(sole, 3)
    cv.px[claws] = before[claws]


def shin_bands(info, at):
    """Which pixels of her legs lie between two distances along the leg's bones (side walk), for cuffs and straps."""
    out = np.zeros((H, W), bool)
    for name, joints in (("near_leg", info.legs[0]), ("far_leg", info.legs[1])):
        d = lo.along_leg(joints)
        out |= part(info, name) & (d >= at[0]) & (d < at[1])
    return out


def boot_masks(cv, info, mat, trim, sole, start, top_row):
    if getattr(info, "legs", None):
        cuff, strap = shin_bands(info, (start, start + 2.2)), shin_bands(info, (start + 4.6, start + 6.0))
    else:
        cuff, strap = band(top_row, top_row + 1), band(115, 115)
    for name in ("far_leg", "near_leg"):                                                    # the near boot over the far one
        mask = shin_of(info, start, top_row) & part(info, name)
        footwear(mask, cv, mat, cuff, trim, strap, sole)


def net(x, y):
    return (x + y) % 3 == 0 or (x - y) % 3 == 0


# ------------------------------------------------------------------------------- the front design, wrapped round her
SIDE_ANGLE = 62.0           # how far round the front design is seen in profile: a true 90 would show nothing of it
_TEXTURE = {}


def texture(front):
    """The whole garment as the front view draws it, with no arms or tail in front of it."""
    if front not in _TEXTURE:
        info = lo.Ctx()
        info.arms = info.hands = info.tailm = info.tail_whole = np.zeros((H, W), bool)
        info.lift_l = info.lift_r = 0
        cv = Canvas()
        front(cv, info)
        _TEXTURE[front] = cv.px.copy()
    return _TEXTURE[front]


def kicked(info):
    """The lower legs that are kicked up to the height of her hips (the silly walk): what goes round her hips and thighs is
    not to reach out for them. Nothing in every other pose."""
    out = np.zeros((H, W), bool)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)

    def off(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((xx + 0.5 - a[0]) * dx + (yy + 0.5 - a[1]) * dy) / max(dx * dx + dy * dy, 1e-6), 0.0, 1.0)
        return np.hypot(xx + 0.5 - a[0] - t * dx, yy + 0.5 - a[1] - t * dy)
    for name, joints in zip(("near_leg", "far_leg"), getattr(info, "legs", None) or ()):
        hip, knee, hock, toe = joints
        if min(hock[1], toe[1]) < hip[1] + 6:
            out |= part(info, name) & (np.minimum(off(knee, hock), off(hock, toe)) < off(hip, knee))
    return out & ~part(info, "torso", "bust")


def wrap(cv, info, front, legs=False, loose=False, ragged=True, seam=True):
    """Every row of the front design, laid round her body as it stands in this frame. legs: it goes round her legs too;
    loose: it hangs free (a skirt) and keeps its own width, else it follows her outline; seam: its side seam shows where it
    goes round her hip (not on a belt, which is one strap all the way round)."""
    import lily_tq as tq
    tex = texture(front)
    turn = np.radians(SIDE_ANGLE if info.joints is not None else tq.TURN)
    dy = info.sd[1]
    torso = part(info, "torso", "bust")
    limbs = part(info, "near_leg", "far_leg") & ~kicked(info)
    base = torso | limbs if legs else torso
    hips = (torso | limbs) & ~(part(info, "tail") & ~torso & ~part(info, "near_leg"))
    ys, xs = np.nonzero(torso & band(80, 92, dy))
    centre = float(np.median(xs)) + 0.5 if len(xs) else 40.0
    before = cv.px.copy()
    painted = np.zeros((H, W), bool)
    edge = {}
    last = None                                                 # where the last full row of the cloth ran
    for y in range(H):
        src = y - dy
        if not 0 <= src < H:
            continue
        cols = np.nonzero(tex[src, :, 3])[0]
        if not len(cols):
            continue
        mid, half = (cols[0] + cols[-1] + 1) / 2.0, (cols[-1] + 1 - cols[0]) / 2.0
        if loose:
            xl, xr = int(round(centre - half * 0.8)), int(round(centre + half * 0.8)) - 1
            solid = not ragged or len(cols) >= 0.85 * (tex[..., 3] > 0).sum(1).max()           # below that: the hem's teeth
            row = np.nonzero(hips[y])[0]                        # never narrower than what it is worn over
            if not solid and last:                              # the teeth of a ragged hem hang as wide as the cloth
                xl, xr, mid, half = last
            elif len(row):
                xl, xr = min(xl, row[0] - 1), max(xr, row[-1] + 1)
            if solid:
                last = (xl, xr, mid, half)
        else:
            row = np.nonzero(base[y])[0]
            if not len(row):
                continue
            xl, xr = row[0], row[-1]
        for x in range(max(0, xl), min(W - 1, xr) + 1):
            if not loose and not base[y, x]:
                continue
            u = (x + 0.5 - xl) / (xr - xl + 1)
            phi = np.arcsin(np.clip(2 * u - 1, -1, 1)) + turn
            if loose and phi > np.pi / 2:                       # a skirt's back repeats its front, mirrored: the hem
                phi = np.pi - phi                               # stays ragged all the way round
            lat = half * np.clip(phi / (np.pi / 2), -1, 1)           # unrolled, so a side seam stays a thin line
            inner = max(0.0, half - 2.5)                        # (round the back: its cloth, not its outline)
            sx = int(np.clip(np.floor(mid + np.clip(lat, -inner if u > 0.1 or not seam else -half, inner if u < 0.9 or not seam else half)), 0, W - 1))
            if not tex[src, sx, 3] and abs(lat) > 0.45 * half and not (loose and not solid):          # round the side: the cloth carries on
                step = 1 if sx < mid else -1
                while not tex[src, sx, 3] and abs(sx - mid) > 1:
                    sx += step
            if tex[src, sx, 3]:
                c = tex[src, sx]
                if phi > np.pi / 2:                              # round the back: the plain cloth of this row
                    row_px = tex[src, cols[2:-2] if len(cols) > 6 else cols]
                    tones, n = np.unique(row_px[row_px[:, 3] > 0], axis=0, return_counts=True)
                    c = tones[n.argmax()]
                cv.px[y, x] = c
                painted[y, x] = True
                edge[y] = (tex[src, cols[0]], tex[src, cols[-1]])
    keep = arms_of(info)
    if not loose:                                               # her tail comes out behind her hips; a skirt hangs over it
        keep = keep | (part(info, "tail") & ~torso & ~part(info, "near_leg"))
    cv.px[painted & keep] = before[painted & keep]              # her arms stay in front
    painted &= ~keep
    empty = cv.px[..., 3] == 0
    outer = empty | ~(painted | keep)
    for y, x in zip(*np.nonzero(painted)):                      # its outline at the sides
        if (x == 0 or outer[y, x - 1]) and (loose or x == 0 or empty[y, x - 1]):
            cv.px[y, x] = edge[y][0]
        if (x == W - 1 or outer[y, x + 1]) and (loose or x == W - 1 or empty[y, x + 1]):
            cv.px[y, x] = edge[y][1]
    return painted


def buckle(cv, info, y0, y1, mat, prong, half=2.0):
    """A stiff plate on the middle of a belt on a side or turn frame: it stays square and upright and only gets narrower
    as she turns. Laid round her with the strap it followed her outline and leaned."""
    import lily_tq as tq
    dy = info.sd[1]
    turn = np.radians(SIDE_ANGLE if info.joints is not None else tq.TURN)
    x = carried_x(info, 35.5, int(y1) - 1)
    w = max(1.0, half * np.cos(turn))
    m = rect(x - w, y0 + dy, x + w, y1 + dy) & part(info, "torso", "bust") & ~arms_of(info)
    cv.paint(m, mat, rim=1)
    ys, xs = np.nonzero(m)
    if len(xs) and xs.max() - xs.min() >= 3:
        mid = (ys.min() + ys.max()) // 2
        for px in range((xs.min() + xs.max()) // 2, (xs.min() + xs.max() + 1) // 2 + 1):
            cv.px[mid, px] = col(prong, 3)


def sleeve_rows():
    """Front view: for every pixel the row of her sleeve it belongs to. Her arms hang a little outward, so what goes round
    them (a hem, a stripe) is tilted, its outer end higher: never level like something stamped on."""
    yy, xx = np.mgrid[0:H, 0:W]
    out = np.where(xx < 36, 22 - xx, xx - 49)                    # how far outward of the arm's middle
    return np.floor(yy + 0.4 * np.clip(out, -8, 5)).astype(int)


def sleeve_part(info):
    """Front view: the part of a top that is sleeve, from the armhole out. Nothing when no arms are drawn (the texture that
    is laid round her)."""
    yy, xx = np.mgrid[0:H, 0:W]
    if not info.arms.any():
        return np.zeros((H, W), bool)
    hole = 29.5 - 0.22 * (yy - 58)                               # the armhole, leaning out toward the armpit
    x = np.where(xx < 36, xx, W - 1 - xx)
    return ((grow(info.arms) | ell(21, 59, 30, 68) | ell(41, 59, 50, 68)) & ((x < hole) | grow(info.arms) & (yy > 70)))


def striped_top(cv, info, body, sleeve, mat, stripe, thick=2):
    """Front view: stripes on the body and on the sleeves of a finished top. The sleeves have their own, across the arm,
    and at the armhole the two do not meet: a soft seam runs there. body, sleeve: the rows they start at."""
    rows, arm = sleeve_rows(), sleeve_part(info)
    yy = np.mgrid[0:H, 0:W][0]
    was = {i: lo.is_mat(cv.px, mat, (i,)) for i in range(4)}
    m = np.zeros((H, W), bool)
    for y in body:
        m |= ~arm & (yy >= y) & (yy < y + thick)
    for y in sleeve:
        m |= arm & (rows >= y) & (rows < y + thick)
    for i, at in was.items():
        cv.px[m & at] = col(stripe, i)
    edge = arm & band(61, 71) & np.where(np.mgrid[0:H, 0:W][1] < 36, ~lo.moved(arm, (-1, 0)), ~lo.moved(arm, (1, 0)))
    for i in (0, 1):
        cv.px[edge & lo.is_mat(cv.px, mat, (i,))] = col(mat, 2)
        cv.px[edge & lo.is_mat(cv.px, stripe, (i,))] = col(stripe, 2)


def striped_sleeves(cv, info, body, step, mat, stripe, thick=2):
    """The same on a side or turn frame, on sleeves already painted in mat: stripes across the arm, however it swings, a
    little aslant, and half a step off the chest's (body: the row its first stripe starts at) where the arm hangs down."""
    yy, xx = np.mgrid[0:H, 0:W]
    shows, trunk_ = arms_of(info), trunk(info)
    for name in ("far_arm", "near_arm"):
        arm = part(info, name)
        ys, xs = np.nonzero(arm)
        if not len(ys):
            continue
        sx, sy = float(np.median(xs[ys <= ys.min() + 5])), float(ys.min() + 3)
        upper = (np.hypot(xs - sx, ys - sy) > 5) & (np.hypot(xs - sx, ys - sy) < 18)              # the way the upper arm points
        dx, dy = float(xs[upper].mean() - sx), float(ys[upper].mean() - sy)
        long = np.hypot(dx, dy)
        dx, dy = dx / long, dy / long
        down = (xx - sx) * dx + (yy - sy) * dy + 0.25 * ((xx - sx) * dy - (yy - sy) * dx)
        at = np.floor(down + sy - (body + info.sd[1] + step / 2.0))
        cloth_ = arm & shows
        m = cloth_ & (down >= 0) & (at % step < thick)
        for i in range(3):
            cv.px[m & lo.is_mat(cv.px, mat, (i,))] = col(stripe, i)
        seam = cloth_ & (lo.moved(trunk_, (1, 0)) | lo.moved(trunk_, (-1, 0)))                    # where it lies over her side
        for k in (mat, stripe):
            cv.px[seam & lo.is_mat(cv.px, k, (0, 1))] = col(k, 2)


def carried_x(info, x, y, span=(25, 46)):
    """Where a front column of her hips is at front row y as she stands turned."""
    import lily_tq as tq
    base = part(info, "torso", "bust", "near_leg", "far_leg") & ~kicked(info)
    row = np.nonzero(base[y + info.sd[1]])[0]
    phi = np.clip((x + 0.5 - (span[0] + span[1]) / 2.0) / ((span[1] - span[0]) / 2.0), -1, 1) * np.pi / 2
    phi -= np.radians(SIDE_ANGLE if info.joints is not None else tq.TURN)
    return row[0] + (np.sin(phi) + 1) / 2 * (row[-1] - row[0])


def carried(cv, info, pts, mat, colour, limit=78, span=(25, 46)):
    """Side and turn views: a line of the front design (its points) carried round with her as she turns, on the cloth of
    mat; what has gone round the side is left out. span: the front columns her hips run between."""
    import lily_tq as tq
    turn = np.radians(SIDE_ANGLE if info.joints is not None else tq.TURN)
    dy = info.sd[1]
    base = part(info, "torso", "bust", "near_leg", "far_leg") & ~kicked(info)
    mid, half = (span[0] + span[1]) / 2.0, (span[1] - span[0]) / 2.0
    on, path = lo.is_mat(cv.px, mat), []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for t in np.linspace(0, 1, 25):
            phi = np.clip((x0 + t * (x1 - x0) + 0.5 - mid) / half, -1, 1) * np.pi / 2 - turn
            y = int(round(y0 + t * (y1 - y0))) + dy
            row = np.nonzero(base[y])[0] if 0 <= y < H else ()
            if len(row) and abs(phi) <= np.radians(limit):
                path.append((int(row[0] + (np.sin(phi) + 1) / 2 * (row[-1] - row[0])), y))
    if len(path) > 1:
        cv.px[line(path) & on] = col(*colour)


def one_cloth(cv, mat, low=72):
    """Front view: the sleeves and the body of a top are one piece of cloth. The body is painted first, with an outline
    and light of its own, and that edge must not stay as a hard line across her chest: over the shoulder the cloth runs
    on, and toward the armpit it is a soft crease. Call it before stripes, prints and hems go on."""
    zone = (ell(20, 58, 32, 73) | ell(39, 58, 51, 73)) & band(58, low)
    cloth_ = lo.is_mat(cv.px, mat)
    empty = cv.px[..., 3] == 0
    r, g, b = (cv.px[..., i].astype(int) for i in range(3))
    red_line = ~empty & (r < 185) & (r > 2 * g) & (r > 2 * b)
    near = lambda m: lo.moved(m, (1, 0)) | lo.moved(m, (-1, 0)) | lo.moved(m, (0, 1)) | lo.moved(m, (0, -1))
    cv.px[red_line & band(56, 84) & near(cloth_) & near(empty)] = col(mat, 3)          # her own outline beside the cloth
    cloth_ = lo.is_mat(cv.px, mat)
    seam = zone & lo.is_mat(cv.px, mat, (3,)) & ~grow(~cloth_)
    rim = grow(grow(grow(~cloth_)))                                             # the light along the outside stays
    around = grow(grow(grow(grow(grow(seam))))) & band(58, low) & ~rim & cloth_
    cv.px[around] = col(mat, 1)
    cv.px[seam] = col(mat, 1)
    cv.px[seam & band(67, low)] = col(mat, 2)


# ------------------------------------------------------------------------------- metalhead
def tee_front(cv, info):
    m = poly((27, 59), (32, 57.5), (35.5, 60), (39, 57.5), (44, 59), (47.5, 64), (46.5, 73), (43.5, 79), (44.5, 84), (26.5, 84),
             (27.5, 79), (24.5, 73), (23.5, 64))
    cv.paint(on_body(m, info), "tee")
    sleeve = (grow(info.arms) | ell(21, 59, 30, 68) | ell(41, 59, 50, 68)) & band(58, 80) & (sleeve_rows() <= 72)
    cloth(cv, sleeve, "tee")
    one_cloth(cv, "tee")
    cv.px[grow(info.arms) & (sleeve_rows() >= 71) & (sleeve_rows() <= 72) & lo.is_mat(cv.px, "tee") & sleeve_part(info)] = col("tee", 3)
    front_form(cv, info, "tee", chest=False)
    cv.px[line([(32, 58), (35.5, 60.5), (39, 58)])] = col("tee", 0)
    cv.paint(ell(32, 64, 39, 70) | rect(34, 69, 37, 72), "white2", outline=False, shade=False)     # a horned skull
    put(cv, [(31, 63), (31, 64), (30, 62), (40, 63), (40, 64), (41, 62)], "white2", 1)
    put(cv, [(33, 66), (34, 66), (37, 66), (38, 66), (35, 68), (36, 68), (35, 71), (36, 72)], "tee", 3)
    cv.px[line([(29, 74), (33, 76), (32, 77), (37, 75), (36, 77), (42, 74)])] = col("coral", 1)


def tee_masks(cv, info):
    dy = info.sd[1]
    wrap(cv, info, tee_front)
    cloth(cv, arms_of(info) & band(58, 72, dy), "tee")
    cv.px[arms_of(info) & band(71, 72, dy) & lo.is_mat(cv.px, "tee")] = col("tee", 3)
    tee_form(cv, info, "tee")


def shorts_front(cv, info):
    lo.retint(cv.px, on_body(front_legs(info, 86, False) & band(86, 103), info), "denim")
    cv.px[on_body(box(19, 86, 52, 103), info) & lo.is_mat(cv.px, "cream")] = col("denim", 1)
    m = on_body(poly((25.5, 83), (45.5, 83), (50.5, 92), (50.5, 102), (20.5, 102), (20.5, 92)), info)
    cv.paint(m, "denim")
    for x in (21, 23, 26, 28, 31, 39, 42, 44, 47, 49):
        put(cv, [(x, 102), (x, 103)], "denim", 0)
    for x0, y0 in ((24, 94), (42, 97)):
        cv.px[line([(x0, y0), (x0 + 4, y0)])] = col("red", 1)
        put(cv, [(x0 + 1, y0 + 1), (x0 + 3, y0 - 1)], "white2", 1)
    cv.paint(on_body(rect(25.5, 82.5, 45.5, 84.5), info), "denim", rim=1)
    cv.px[on_body(line([(35.5, 86), (35.5, 102)]), info)] = col("denim", 3)


def studded_front(cv, info):
    cv.paint(on_body(rect(25.5, 82.5, 45.5, 85), info), "tee", rim=1)
    for x in range(27, 46, 3):
        put(cv, [(x, 83)], "steel", 0)


def studded_masks(cv, info):
    wrap(cv, info, studded_front, seam=False)


def front_form(cv, info, mat, chest=True):
    """Front view of a plain top (and, carried round by wrap(), the turned ones): the same light and shade as from the
    side. chest: shade under her chest too (left out under a print)."""
    body = lo.is_mat(cv.px, mat, (0, 1, 2)) & ~grow(info.arms) & band(60, 82)
    yy, xx = np.mgrid[0:H, 0:W]
    for y in range(66, 83):                                     # the side away from the light
        row = np.nonzero(body[y])[0]
        if len(row):
            k = row[row > row[-1] - (2 if y < 74 else 3)]
            cv.px[y, k] = col(mat, 2)
    def tone(pts, t, wide=1):
        cv.px[line(pts, wide) & body] = col(mat, t)
    tone([(26, 69), (29, 72)], 2)                               # from the armpits
    tone([(45, 69), (42, 72)], 2)
    if chest:
        cv.px[(poly((25, 62), (33, 62), (31, 64), (28, 66), (26, 69)) | poly((38, 62), (43, 62), (40, 64), (38, 65))) & body] = col(mat, 0)
        tone([(28, 75), (30, 76), (41, 76), (44, 74)], 2)       # one soft shadow: the cloth hangs across, it does not cling
        tone([(33, 77), (44, 77)], 2)
        tone([(39, 78), (44, 78)], 2)
    tone([(27, 80), (31, 82)], 2)                               # drawn in at the waist
    tone([(43, 80), (38, 82)], 2)


def pinholes(cv, mat):
    """Close single pixels of skin inside the cloth (between the parts of her, where neither claims them)."""
    on = lo.is_mat(cv.px, mat)
    near = sum(lo.moved(on, d).astype(int) for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    skin = np.zeros((H, W), bool)
    for m in ("red", "red_far", "patch", "cream"):
        if m in MAT:
            skin |= lo.is_mat(cv.px, m)
    cv.px[skin & ~on & (near >= 3)] = col(mat, 1)


def tee_form(cv, info, mat):
    """Side and turn views of a plain top: what gives it a shape when nothing is printed on it. Light on the round of her
    chest, shade where it turns under, a fold from the armpit, her back in shade, and a hem."""
    import lily_tq as tq
    dy, arms = info.sd[1], arms_of(info)
    sideways = info.joints is not None or tq.TURN >= 60
    on = lo.is_mat(cv.px, mat) & ~arms & part(info, "torso", "bust")
    base = on & lo.is_mat(cv.px, mat, (0, 1, 2))
    if not on.any():
        return
    if sideways:
        cv.px[base] = col(mat, 1)                               # (the front's shading has gone round with it: anew)
        for y in range(62 + dy, 86 + dy):
            row = np.nonzero(on[y])[0]
            if not len(row):
                continue
            v, a, b = y - dy, row[0], row[-1]
            if v <= 68:                                         # the light on top of her chest
                cv.px[y, a:a + 4][base[y, a:a + 4]] = col(mat, 0)
            elif 73 <= v <= 76:                                 # turning under
                w = (3, 5, 7, 6)[v - 73]
                cv.px[y, a:a + w][base[y, a:a + w]] = col(mat, 2)
            elif v > 76:                                        # hanging from it: a soft fold in front
                x = a + 3 + (v - 77) // 4
                if x < b and base[y, x]:
                    cv.px[y, x] = col(mat, 2)
            if v >= 64:                                         # her back turns away from the light
                k = slice(max(a, b - 2), b + 1)
                cv.px[y, k][base[y, k]] = col(mat, 2)
    near = part(info, "near_arm")
    rows_ = np.nonzero(near.any(1))[0]
    if len(rows_):                                              # from the armpit, along the arm
        for k, y in enumerate(range(66 + dy, 73 + dy)):
            xs = np.nonzero(near[y])[0]
            if len(xs):
                for x in (xs[0] - 1, xs[-1] + 1):
                    if 0 <= x < W and base[y, x]:
                        cv.px[y, x] = col(mat, 2)
    low = np.nonzero(on.any(1))[0].max()                        # the hem: its seam a row above the edge
    edge = on & (np.mgrid[0:H, 0:W][0] == low)
    cv.px[edge] = col(mat, 3)
    cv.px[on & (np.mgrid[0:H, 0:W][0] == low - 2)] = col(mat, 2)
    pinholes(cv, mat)


def loose_tee_front(cv, info):
    import lily_work as wk
    wk.dig_top(cv, info)
    front_form(cv, info, "c_cream")


def loose_tee_masks(cv, info):
    import lily_work as wk
    wk.shirt_masks(cv, info, loose_tee_front, "c_cream", 0.34)
    tee_form(cv, info, "c_cream")


def plain_tee_front(cv, info):
    """The band tee's cut in white, with nothing on it."""
    m = poly((27, 59), (32, 57.5), (35.5, 60), (39, 57.5), (44, 59), (47.5, 64), (46.5, 73), (43.5, 79), (44.5, 84), (26.5, 84),
             (27.5, 79), (24.5, 73), (23.5, 64))
    cv.paint(on_body(m, info), "white2")
    sleeve = (grow(info.arms) | ell(21, 59, 30, 68) | ell(41, 59, 50, 68)) & band(58, 80) & (sleeve_rows() <= 72)
    cloth(cv, sleeve, "white2")
    one_cloth(cv, "white2")
    cv.px[grow(info.arms) & (sleeve_rows() >= 71) & (sleeve_rows() <= 72) & lo.is_mat(cv.px, "white2") & sleeve_part(info)] = col("white2", 3)
    front_form(cv, info, "white2")
    cv.px[line([(32, 58), (35.5, 60.5), (39, 58)])] = col("white2", 3)


def plain_tee_masks(cv, info):
    dy = info.sd[1]
    wrap(cv, info, plain_tee_front)
    cloth(cv, arms_of(info) & band(58, 72, dy), "white2")
    cv.px[arms_of(info) & band(71, 72, dy) & lo.is_mat(cv.px, "white2")] = col("white2", 3)
    tee_form(cv, info, "white2")


def shorts_masks(cv, info):
    wrap(cv, info, shorts_front, legs=True)


def wrist(mat, stud):
    def front(cv, info):
        m = info.arms & band(77, 82)
        done = cloth(cv, m, mat)
        cv.px[done & band(77, 77)] = col(mat, 3)
        if stud:
            put(cv, [(x, y) for x, y in ((18, 79), (20, 79), (51, 79), (53, 79)) if done[y, x]], stud, 0)

    def masks(cv, info):
        dy = info.sd[1]
        done = cloth(cv, arms_of(info) & band(77, 82, dy), mat)
        cv.px[done & band(77, 77, dy)] = col(mat, 3)
        if stud:
            cv.px[done & band(79, 79, dy) & (np.mgrid[0:H, 0:W][1] % 3 == 0)] = col(stud, 0)
    return front, masks


wristbands_front, wristbands_masks = wrist("tee", "steel")
sweatbands_front, sweatbands_masks = wrist("coral", None)


def choker_front(cv, info):
    cv.paint(rect(32, 57, 39, 58.4), "tee", shade=False)
    put(cv, [(35, 59), (36, 59)], "steel", 0)


def choker_masks(cv, info):
    done = cloth(cv, band(57, 58, info.hd[1]) & ~arms_of(info), "tee")
    if done.any():
        ys, xs = np.nonzero(done)
        cv.px[ys.max(), xs.min() + 1] = col("steel", 0)


# ------------------------------------------------------------------------------- goth
def corset_front(cv, info):
    m = poly((24.5, 66), (31, 64), (35.5, 68), (40, 64), (46.5, 66), (44.5, 73), (43, 78), (35.5, 82), (28, 78), (26.5, 73))
    cv.paint(on_body(m, info), "tee")
    for y in range(70, 78, 3):
        cv.px[line([(33, y), (38, y + 2)])] = col("plum", 1)
        cv.px[line([(38, y), (33, y + 2)])] = col("plum", 1)
    for x0, x1 in ((28, 30), (43, 41)):
        cv.px[line([(x0, 67), (x1, 78)])] = col("tee", 0)
    cv.px[line([(25, 66), (31, 64), (35.5, 68), (40, 64), (46, 66)])] = col("plum", 1)
    cv.px[line([(28, 77), (35.5, 81), (43, 77)])] = col("plum", 1)
    cv.px[line([(29, 65), (33, 58)])] = col("tee", 3)
    cv.px[line([(42, 65), (38, 58)])] = col("tee", 3)


def corset_masks(cv, info):
    wrap(cv, info, corset_front)


def goth_skirt_front(cv, info):
    m = poly((25, 87), (46, 87), (53, 101), (48, 99), (45, 105), (40, 101), (35.5, 107), (31, 101), (26, 105), (23, 99), (18, 101))
    cv.paint(on_body(m, info), "tee")
    for x0, x1 in ((28, 24), (35, 35), (42, 46)):
        cv.px[on_body(line([(x0, 91), (x1, 101)]), info)] = col("tee", 0)
    cv.px[on_body(line([(19, 100), (23, 97), (26, 103), (31, 99), (35.5, 105), (40, 99), (45, 103), (48, 97), (52, 100)]), info)] = col("plum", 1)
    cv.paint(on_body(poly((25, 86), (35.5, 87.5), (46, 86), (46.3, 89), (35.5, 90.5), (24.7, 89)), info), "plum", rim=1)
    for x in range(27, 45, 4):
        put(cv, [(x, 88 + (30 < x < 41))], "steel", 0)


def goth_skirt_masks(cv, info):
    wrap(cv, info, goth_skirt_front, loose=True)


TAIL_FREE = 11.0            # how much of her tail's tip the sleeve leaves bare


def tail_sleeve(cv, tail, pattern):
    """Fishnet down her tail like a sleeve: it ends in a hem short of the tip."""
    tail = tail & skin(cv)
    ys, xs = np.nonzero(tail)
    if not len(xs):
        return
    far = xs.argmax()                               # the tip: she faces left, her tail ends furthest right
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - xs[far], yy - ys[far])
    cloth(cv, tail & (d > TAIL_FREE), "tee", only=pattern)
    cloth(cv, tail & (d > TAIL_FREE - 1.3) & (d <= TAIL_FREE), "tee")


def fishnet_front(cv, info):
    lo.retint(cv.px, front_legs(info, 101, False) & band(101, 116) & skin(cv), "tee", only=net)


def fishnet_tail_front(cv, info):
    tail_sleeve(cv, info.tailm, net)


def fishnet_masks(cv, info):
    ox, oy = info.sd
    at = lambda x, y: net(x - ox, y - oy)
    cloth(cv, legs_of(info) & band(101, 116, oy), "tee", only=at)


def fishnet_tail_masks(cv, info):
    ox, oy = info.sd
    tail_sleeve(cv, part(info, "tail"), lambda x, y: net(x - ox, y - oy))


GLOVE_TOP = 65              # the hem of the fishnet sleeves, just under her shoulders


def glove(cv, arm, dy, pattern):
    m = arm & (np.mgrid[0:H, 0:W][0] >= GLOVE_TOP + dy)
    cloth(cv, m, "tee", only=pattern)
    cloth(cv, m & band(GLOVE_TOP, GLOVE_TOP, dy), "tee")


def gloves_front(cv, info):
    glove(cv, grow(info.arms | info.hands) & (info.arms | info.hands), 0, net)


def gloves_masks(cv, info):
    ox, oy = info.sd
    glove(cv, arms_of(info), oy, lambda x, y: net(x - ox, y - oy))


def boot_front(cv, info, mat, trim, sole, top, strap):
    yy, xx = np.mgrid[0:H, 0:W]
    for side, lift in ((xx < 36, info.lift_l), (xx >= 36, info.lift_r)):
        footwear(front_legs(info, top) & side, cv, mat, (yy >= top - lift) & (yy <= top - lift + 1), trim, yy == strap - lift, sole)


def boots_front(cv, info):
    boot_front(cv, info, "blackleather", "plum", "blackleather", 109, 114)


def boots_masks(cv, info):
    boot_masks(cv, info, "blackleather", "plum", "blackleather", 7.0, 109)


# ------------------------------------------------------------------------------- cottage core
def blouse_front(cv, info):
    cloth(cv, info.arms & band(66, 80), "cream2")
    cv.paint((ell(18.5, 58.5, 29, 69) | ell(42, 58.5, 52.5, 69)), "cream2", rim=2)           # puffed sleeves
    m = poly((25.5, 62), (31, 60), (35.5, 65), (40, 60), (45.5, 62), (45.5, 72), (43, 80), (44.5, 84), (26.5, 84), (28, 80), (25.5, 72))
    cv.paint(on_body(m, info), "cream2")
    cv.paint(on_body(poly((27.5, 71), (43.5, 71), (42, 79), (44.5, 84), (26.5, 84), (29, 79)), info), "sage")
    for y in range(72, 83, 3):
        put(cv, [(34, y), (37, y), (35, y + 1), (36, y + 1)], "cream2", 1)
    cv.px[line([(29, 72), (30, 60)], 2)] = col("sage", 1)
    cv.px[line([(42, 72), (41, 60)], 2)] = col("sage", 1)


def blouse_masks(cv, info):
    dy = info.sd[1]
    wrap(cv, info, blouse_front)
    done = cloth(cv, arms_of(info) & band(59, 80, dy), "cream2")
    cv.px[done & band(79, 79, dy)] = col("cream2", 3)


def apron_front(cv, info):
    m = on_body(poly((26, 83), (45, 83), (52, 96), (55, 108), (16, 108), (19, 96)), info)
    cv.paint(m, "sage")
    for x0, x1 in ((28, 21), (43, 50)):
        cv.px[on_body(line([(x0, 87), (x1, 106)]), info)] = col("sage", 2)
    cv.paint(on_body(poly((29, 84), (42, 84), (45, 103), (26, 103)), info), "cream2")
    cv.paint(rect(31, 91, 36, 96), "cream2", rim=1)
    lo.small_flower(cv, 33, 93, "pink")
    cv.paint(on_body(rect(26, 82.5, 45, 84.6), info), "rose", rim=1)
    cv.px[m & band(106, 107)] = col("cream2", 1)


def apron_masks(cv, info):
    wrap(cv, info, apron_front, loose=True)


def kerchief(cv, head):
    m = poly((25, 37.5), (25.5, 33), (30, 29.5), (36, 28.5), (42, 30), (45.5, 33), (46.5, 37.5), (41, 35.5), (35.5, 35), (30, 35.5))
    cv.paint(m, "cream2")
    for x, y in ((29, 32), (35, 31), (41, 33), (33, 34), (38, 30)):
        put(cv, [(x, y)], "rose", 1)
    cv.paint(poly((45, 37), (51, 41), (48, 45), (45.5, 40)), "cream2", rim=1)
    lo.flower(cv, 26, 37, "pink")


def side_kerchief(cv, info):
    m = poly((26, 40), (27, 37), (31, 34.5), (37, 34), (42, 35), (46, 38), (48, 43), (44, 42.5), (38, 39.5), (32, 39))
    cv.paint(m, "cream2")
    for x, y in ((30, 37), (36, 36), (42, 38), (44, 41), (35, 39)):
        put(cv, [(x, y)], "rose", 1)
    cv.paint(poly((45, 42), (52, 46), (49, 50), (45, 45)), "cream2", rim=1)
    if not info.pouch:
        lo.flower(cv, 33, 39, "pink")


# ------------------------------------------------------------------------------- sporty
def tank_front(cv, info):
    m = on_body(poly((27, 60), (31, 58), (35.5, 64), (40, 58), (44, 60), (46.5, 68), (45, 77), (26, 77), (24.5, 68)), info)
    cv.paint(m, "white2")
    cv.paint(m & band(72, 77), "coral", outline=False, rim=1)
    cv.px[line([(28, 63), (27, 71)])] = col("coral", 1)
    cv.px[line([(43, 63), (44, 71)])] = col("coral", 1)


def tank_masks(cv, info):
    wrap(cv, info, tank_front)


def sport_shorts_front(cv, info):
    m = on_body(poly((25.5, 83), (45.5, 83), (50, 90), (50.5, 99), (38, 100), (33, 100), (20.5, 99), (21, 90)), info)
    cv.paint(m, "navy")
    cv.px[on_body(line([(22.5, 89), (22, 98)]), info)] = col("white2", 1)
    cv.px[on_body(line([(48.5, 89), (49, 98)]), info)] = col("white2", 1)
    cv.px[on_body(line([(35.5, 90), (35.5, 100)]), info)] = col("navy", 3)
    cv.paint(on_body(rect(25.5, 82.5, 45.5, 85), info), "coral", rim=1)
    put(cv, [(34, 86), (33, 87), (33, 88), (37, 86), (38, 87), (38, 88)], "white2", 1)


def sport_shorts_masks(cv, info):
    wrap(cv, info, sport_shorts_front, legs=True)


def sneakers_front(cv, info):
    boot_front(cv, info, "white2", "coral", "coral", 115, 117)


def sneakers_masks(cv, info):
    boot_masks(cv, info, "white2", "coral", "coral", 13.0, 115)


def cap(cv, head):
    dome = ell(26, 26.5, 45, 42) & box(0, 0, W, 34)
    cv.paint(dome, "coral")
    cv.paint(dome & poly((31, 34), (32, 28), (39, 28), (40, 34)), "white2", outline=False, rim=1)
    put(cv, [(35, 27), (36, 27)], "navy", 1)
    put(cv, [(34, 30), (35, 31), (36, 31), (37, 30)], "coral", 1)
    for y, x0, x1, tone in BRIMS["front"]:
        put(cv, [(x, y) for x in range(x0, x1 + 1)], "navy", tone)


# The side cap is drawn by hand (Art/Base/Lily_Cap_Side.png, a layer in the side head's own pixels): a tall crown
# that stops where her near horn sweeps back.
_SIDE_CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Base", "Lily_Cap_Side.png")


# Her near horn on the turned heads: the front cap is cut where the horn lies over it.
def turned_horn():
    return poly((40.5, 34), (44, 30.5), (48, 29), (50.5, 30), (49.5, 33), (46.5, 35.5), (43, 36.5))


def beside_horn(cv, t, horn):
    """Lay the cap (drawn on t) over the head, leaving the horn in front of it, with a line round the horn."""
    horn = horn & ~lo.is_mat(t.px, "navy")                          # the bill is in front of everything
    cap_px = t.px[..., 3] > 0
    edge = cap_px & grow(horn) & ~horn                    # (the head is under this canvas: a hole shows it)
    t.px[edge] = col("coral", 3)
    t.px[horn] = 0
    cv.blit(t)


def side_cap(cv, info):
    cap_px = np.array(Image.open(_SIDE_CAP).convert("RGBA"))
    cv.px[cap_px[..., 3] > 0] = cap_px[cap_px[..., 3] > 0]


# The turned heads' brim, row by row: (row, first column, last column, navy tone). Thin, rooted in the crown and
# reaching out the way she faces.
BRIMS = {
    # seen head-on: a thin visor, its ends drooping
    "front": ((33, 31, 40, 3), (34, 28, 30, 3), (34, 31, 40, 0), (34, 41, 43, 3), (35, 26, 27, 3), (35, 28, 31, 0),
              (35, 32, 39, 2), (35, 40, 43, 0), (35, 44, 45, 3), (36, 26, 26, 3), (36, 27, 28, 2), (36, 29, 42, 3),
              (36, 43, 44, 2), (36, 45, 45, 3), (37, 26, 28, 3), (37, 43, 45, 3)),
    "H20": ((32, 31, 41, 3), (33, 28, 30, 3), (33, 31, 40, 0), (33, 41, 43, 3), (34, 25, 27, 3), (34, 28, 33, 0),
            (34, 34, 41, 2), (34, 42, 42, 3), (35, 24, 24, 3), (35, 25, 28, 0), (35, 29, 34, 2), (35, 35, 41, 3),
            (36, 25, 34, 3)),
    "H2": ((32, 29, 39, 3), (33, 25, 28, 3), (33, 29, 38, 0), (33, 39, 40, 3), (34, 22, 24, 3), (34, 25, 32, 0),
           (34, 33, 38, 2), (34, 39, 39, 3), (35, 20, 21, 3), (35, 22, 25, 0), (35, 26, 32, 2), (35, 33, 38, 3),
           (36, 21, 32, 3)),
}


def turned_cap(head, dx, dy, panel):
    """The cap on a slightly turned head: the crown moved onto it, the front panel turned `panel` pixels round the way
    she faces, its own brim, and the near horn beside it. Drawn as for the left turn: the frame is mirrored later."""
    def go(cv, ctx):
        t = Canvas()
        dome = ell(26 + dx, 26.5 + dy, 45 + dx, 42 + dy) & box(0, 0, W, 34 + dy)
        t.paint(dome, "coral")
        m = dx - panel
        t.paint(dome & poly((31 + m, 34 + dy), (32 + m, 28 + dy), (39 + m, 28 + dy), (40 + m, 34 + dy)),
                "white2", outline=False, rim=1)
        put(t, [(35 + m, 27 + dy), (36 + m, 27 + dy)], "navy", 1)
        put(t, [(34 + m, 30 + dy), (35 + m, 31 + dy), (36 + m, 31 + dy), (37 + m, 30 + dy)], "coral", 1)
        for y, x0, x1, tone in BRIMS[head]:
            put(t, [(x, y) for x in range(x0, x1 + 1)], "navy", tone)
        beside_horn(cv, t, turned_horn())
    return go


def far_cap(cv, ctx):
    """The side cap on the head turned furthest."""
    t = Canvas()
    side_cap(t, ctx)                                                 # (an empty canvas: nothing is cut yet)
    t.px[:] = np.roll(t.px, (-2, 4), axis=(0, 1))
    beside_horn(cv, t, turned_horn())


def cap_views():
    return dict(head=cap, side=dict(head=side_cap),
                tq_head={"H20": (None, turned_cap("H20", 1, -1, 2)), "H2": (None, turned_cap("H2", 2, -1, 4)),
                         "H60": (None, far_cap)})


# ------------------------------------------------------------------------------- from behind (the dive)
def back_kerchief(cv, ctx):
    import lily_hats
    lily_hats.kerchief(cv, "back", ctx.head)


def back_cap(cv, ctx):
    import lily_hats
    lily_hats.cap(cv, "back", ctx.head)


# ------------------------------------------------------------------------------- the body from behind (the dive)
# Painters of (cv, info) for lily_dive_wear: info has the masks "torso", "arms", "legs", "tail" and "hands" in the design
# rows of the climbing figure; bent over the rim it has "hips", "shins" and "rim" in canvas rows.
CENTRE = 35.5


SHOULDERS = 40      # from behind, a top with shoulders starts above them (the head lies over the neck)


def rows(y0, y1):
    return box(0, y0, W, y1 + 1)


def back_tee(cv, info):
    cloth(cv, info["torso"] & rows(SHOULDERS, 66), "tee")
    cloth(cv, info["arms"] & rows(SHOULDERS, 57), "tee")
    cv.px[info["arms"] & rows(57, 57)] = col("tee", 3)
    back_form(cv, info, "tee")
    put(cv, [(x, y) for x, y in ((33, 52), (34, 53), (35, 54), (36, 54), (37, 53), (38, 52))], "coral", 1)


def back_loose_tee(cv, info):
    back_plain_tee(cv, info, "c_cream")


def back_form(cv, info, mat, low=66):
    """The back of a plain top: her shoulder blades, the hollow of her spine, the side away from the light, creases at
    the waist, and a hem."""
    body = info["torso"] & lo.is_mat(cv.px, mat)
    for y in range(50, low - 2):
        row = np.nonzero(body[y])[0]
        if len(row):
            cv.px[y, row[-(2 if y < 56 else 3):]] = col(mat, 2)
    blades = (poly((26, 45), (34, 45), (31, 48), (28, 52), (26, 52)) | poly((37, 45), (42, 45), (39, 48))) & body
    cv.px[blades] = col(mat, 0)
    for pts in ([(28, 52), (30, 54), (33, 53)], [(43, 52), (41, 54), (38, 53)], [(35, 53), (35, 61)], [(36, 56), (36, 60)],
                [(29, 58), (32, 62)], [(42, 58), (39, 62)]):
        cv.px[line(pts) & body] = col(mat, 2)
    cv.px[body & rows(low - 2, low - 2)] = col(mat, 2)
    cv.px[body & rows(low, low)] = col(mat, 3)


def back_plain_tee(cv, info, mat="white2"):
    cloth(cv, info["torso"] & rows(SHOULDERS, 66), mat)
    cloth(cv, info["arms"] & rows(SHOULDERS, 57), mat)
    cv.px[info["arms"] & rows(57, 57)] = col(mat, 3)
    back_form(cv, info, mat)


def back_studded(cv, info):
    m = info["torso"] & rows(66, 68)
    cloth(cv, m, "tee")
    for x in range(22, 50, 4):
        cv.px[m & box(x, 67, x, 67)] = col("steel", 0)


def back_corset(cv, info):
    m = info["torso"] & rows(51, 66)
    cloth(cv, m, "tee")
    cv.px[m & (rows(51, 51) | rows(66, 66))] = col("plum", 1)
    for y in range(53, 65, 3):
        put(cv, [(34, y), (37, y), (35, y + 1), (36, y + 1), (34, y + 2), (37, y + 2)], "plum", 0)


def back_blouse(cv, info):
    cloth(cv, info["torso"] & rows(SHOULDERS, 57), "cream2")
    cloth(cv, info["arms"] & rows(SHOULDERS, 60), "cream2")
    cv.px[info["arms"] & rows(60, 60)] = col("cream2", 3)
    m = info["torso"] & rows(56, 66)
    cloth(cv, m, "sage")
    for a, b in (((28, 45), (31, 56)), ((43, 45), (40, 56))):
        cv.px[line([a, b], 2) & info["torso"]] = col("sage", 1)


def back_tank(cv, info):
    cloth(cv, info["torso"] & rows(48, 62) & ~poly((31, 47), (40, 47), (35.5, 53)), "white2")
    cv.px[info["torso"] & rows(59, 61)] = col("coral", 1)
    cv.px[info["torso"] & rows(62, 62)] = col("coral", 3)


def _shorts(cv, info, mat, low):
    m = (info["torso"] | info["legs"]) & rows(66, low)
    cloth(cv, m, mat)
    cv.px[m & rows(low, low)] = col(mat, 3)
    cv.px[line([(35.5, 74), (35.5, low)]) & m] = col(mat, 3)
    return m


def back_shorts(cv, info):
    m = _shorts(cv, info, "denim", 86)
    for x in (27, 40):                                             # the back pockets
        cv.px[line([(x, 72), (x + 4, 72), (x + 4, 77), (x + 2, 79), (x, 77), (x, 72)]) & m] = col("denim", 3)
    for x in range(20, 52, 3):
        cv.px[m & box(x, 86, x + 1, 87)] = col("denim", 0)


def back_sport_shorts(cv, info):
    m = _shorts(cv, info, "navy", 84)
    cv.px[m & rows(66, 68)] = col("coral", 1)
    for side in (1, -1):
        cv.px[m & lo.moved(~m, (side * 2, 0)) & rows(70, 82)] = col("white2", 0)


def back_goth_skirt(cv, info):
    skirt = poly((24.5, 66), (46.5, 66), (54, 86), (49, 83), (45, 89), (40, 84), (35.5, 90), (31, 84), (26, 89), (22, 83), (17, 86))
    cv.paint(skirt, "tee")
    cv.px[line([(19, 83), (23, 80), (26, 86), (31, 81), (35.5, 87), (40, 81), (45, 86), (49, 80), (52, 83)]) & skirt] = col("plum", 1)
    cv.paint(poly((24.5, 66), (46.5, 66), (47.6, 69.4), (23.4, 69.4)), "plum", rim=1)
    for x in range(27, 46, 4):
        put(cv, [(x, 67)], "steel", 0)


def back_apron(cv, info):
    skirt = poly((24.5, 66), (46.5, 66), (54, 88), (17, 88))
    cv.paint(skirt, "sage")
    for x0, x1 in ((28, 24), (43, 47)):
        cv.px[line([(x0, 71), (x1, 85)])] = col("sage", 2)
    cv.paint(skirt & rows(85, 88), "cream2", outline=False, rim=1)
    cv.paint(poly((24.5, 65), (46.5, 65), (47.4, 68.6), (23.6, 68.6)), "rose", rim=1)
    cv.paint(poly((35.5, 68), (29, 72), (30.5, 76), (35.5, 70), (40.5, 76), (42, 72)), "cream2", rim=1)        # the apron's tie


def back_choker(cv, info):
    cv.paint(box(31, 42, 41, 44), "tee", rim=1)


def _wrists(cv, info, mat, stud):
    ys = np.nonzero(info["hands"].any(1))[0]
    if not len(ys):
        return
    top = int(ys[0])
    m = info["arms"] & rows(top - 3, top)
    cloth(cv, m, mat)
    if stud:
        cv.px[m & rows(top - 2, top - 2) & (np.mgrid[0:H, 0:W][1] % 2 == 0)] = col(stud, 0)


def back_wristbands(cv, info):
    _wrists(cv, info, "tee", "steel")


def back_sweatbands(cv, info):
    _wrists(cv, info, "white2", None)


def back_gloves(cv, info):
    m = info["arms"] & rows(48, H - 1)
    cloth(cv, m, "tee", only=net)
    cloth(cv, info["arms"] & rows(48, 48), "tee")


def back_fishnets(cv, info):
    cloth(cv, info["legs"] & rows(68, H - 1), "tee", only=net)


def back_fishnet_tail(cv, info):
    tail = info["tail"] & skin(cv)
    ys, xs = np.nonzero(tail)
    if not len(xs):
        return
    far = xs.argmin()                                              # from behind her tail ends furthest left
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - xs[far], yy - ys[far])
    cloth(cv, tail & (d > TAIL_FREE), "tee", only=net)
    cloth(cv, tail & (d > TAIL_FREE - 1.3) & (d <= TAIL_FREE), "tee")


def _back_shoes(cv, legs, mat, trim, sole, depth):
    yy, xx = np.mgrid[0:H, 0:W]
    for half in (xx < 36, xx >= 36):                                # each foot by itself: a kicking one is higher up
        ys = np.nonzero((legs & half).any(1))[0]
        if len(ys):
            top = int(ys[-1]) - depth
            footwear(legs & half & (yy >= top), cv, mat, (yy >= top) & (yy <= top + 1), trim, np.zeros((H, W), bool), sole)


def back_boots(cv, info):
    _back_shoes(cv, info["legs"], "blackleather", "plum", "blackleather", 13)


def back_sneakers(cv, info):
    _back_shoes(cv, info["legs"], "white2", "coral", "coral", 8)


def bent_skirt(mat, hem, belt, ragged):
    def go(cv, info):
        rim = info["rim"]
        pts = [(CENTRE - 11, rim - 9), (CENTRE + 11, rim - 9), (CENTRE + 18, rim + 10)]
        if ragged:
            pts += [(CENTRE + 12, rim + 7), (CENTRE + 6, rim + 12), (CENTRE, rim + 8), (CENTRE - 6, rim + 12),
                    (CENTRE - 12, rim + 7)]
        m = poly(*pts, (CENTRE - 18, rim + 10))
        cv.paint(m, mat)
        cv.paint(m & rows(rim + 7, rim + 9), hem, outline=False, rim=1)
        cv.paint(poly((CENTRE - 12, rim - 9), (CENTRE + 12, rim - 9), (CENTRE + 13, rim - 6), (CENTRE - 13, rim - 6)), belt)
    return go


def bent_shorts(mat, belt):
    def go(cv, info):
        rim = info["rim"]
        m = info["hips"] & rows(rim - 9, rim + 9)
        cloth(cv, m, mat)
        cv.px[m & rows(rim - 9, rim - 7)] = col(belt, 1)
        cv.px[m & rows(rim + 9, rim + 9)] = col(mat, 3)
        cv.px[line([(CENTRE, rim - 2), (CENTRE, rim + 9)]) & m] = col(mat, 3)
    return go


def bent_belt_band(mat):
    def go(cv, info):
        rim = info["rim"]
        cv.paint(info["hips"] & rows(rim - 9, rim - 7), mat, outline=False)
    return go


def bent_fishnets(cv, info):
    cloth(cv, info["hips"] | info["shins"], "tee", only=net)


def bent_boots(cv, info):
    _back_shoes(cv, info["shins"], "blackleather", "plum", "blackleather", 8)


def bent_sneakers(cv, info):
    _back_shoes(cv, info["shins"], "white2", "coral", "coral", 6)


BACK_BODY = {"plain_tee": back_plain_tee, "studded_belt": back_studded, "band_tee": back_tee, "goth_corset": back_corset, "cottage_blouse": back_blouse, "sport_tank": back_tank,
             "ripped_shorts": back_shorts, "running_shorts": back_sport_shorts, "ragged_skirt": back_goth_skirt,
             "apron_skirt": back_apron, "choker": back_choker, "studded_wristbands": back_wristbands,
             "sweatbands": back_sweatbands, "fishnet_sleeves": back_gloves, "fishnets": back_fishnets,
             "goth_boots": back_boots, "sneakers": back_sneakers}
BACK_OVER_TAIL = {"fishnet_tail": back_fishnet_tail}
BACK_BENT = {"studded_belt": bent_belt_band("tee"), "ripped_shorts": bent_shorts("denim", "denim"), "running_shorts": bent_shorts("navy", "coral"),
             "ragged_skirt": bent_skirt("tee", "plum", "plum", True), "apron_skirt": bent_skirt("sage", "cream2", "rose", False),
             "fishnets": bent_fishnets, "goth_boots": bent_boots, "sneakers": bent_sneakers}
BACK_HEADS = {"kerchief": back_kerchief, "sport_cap": back_cap}


def head_views(front, side):
    """The head piece for the front head, the side walk and the turned heads."""
    return dict(head=front, side=dict(head=side), tq_head=nods.turn(front, side, clear=36))
