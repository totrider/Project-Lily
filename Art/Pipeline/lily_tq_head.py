"""Three-quarter head for lily_tq.py. Rows match the other views: horn tips ~32, skull top ~35, eyes 43, mouth 51-52, chin 55.
The face looks to the viewer's left-front: the near eye (her left) is full, the far eye is narrow and sits at the edge of
the muzzle bridge, the muzzle is pushed toward the left, both horns sweep back (to the right), the near cheek shows its
spines and freckles. Variants differ in muzzle length and eye sizes (see HEADS)."""
import math

import numpy as np

import lily_base2 as lb
import lily_side as ls
from lily_pixels import MAT, Canvas, ell, grow, line, poly, rgb, shift

# muz: how far the muzzle reaches left of the head centre; near/far: eye widths; far_x: far eye centre; note
HEADS = {
    "H1": dict(muz=15.0, near=6.0, far=3.2, far_x=-7.6, far_spine=False),     # middle
    "H2": dict(muz=13.0, near=6.8, far=3.6, far_x=-7.4, far_spine=False),      # rounder, nearer the front view
    "H3": dict(muz=17.0, near=5.6, far=2.4, far_x=-8.6, far_spine=False),     # longer muzzle, nearer the side view
    # the turn sequence (H2 is the 35 degree head; these are built from renders of the reference model at the same angles)
    "H8": dict(angle=8, muz=5.5, near=6.2, far=5.8, far_x=-6.2, near_x=4.4, far_spine=True),     # almost the front view
    "H20": dict(angle=20, muz=10.5, near=6.4, far=5.0, far_x=-8.2, near_x=2.4, far_spine=True),
    # in-betweens for the longer turn: measurements halfway between the drawn heads (no hand edits)
    "H27": dict(angle=27, muz=11.8, near=6.6, far=4.3, far_x=-7.8, near_x=2.2, far_spine=False),
    "H47": dict(angle=47, muz=13.0, near=6.3, far=0, far_x=-6.2, near_x=1.8, far_spine=False, bridge_y=45.0),
    "H75": dict(angle=75, muz=14.0, near=5.0, far=0, far_x=-4.8, near_x=0.8, far_spine=False, bridge_y=47.5, dome=True),
    "H60": dict(angle=60, muz=13.0, near=6.0, far=0, far_x=-4.8, near_x=1.6, far_spine=False, bridge_y=47.5, dome=True),
}


FRONT_DX = {}     # body angle -> how far the front head was moved (its neck goes with it)


def draw_front(cv):
    """The front view's own head (so the turn starts from exactly the idle's face), moved onto this body's head position."""
    import lily_tq as tq
    h = lb.draw_head(0.8, "E1", "I4", "open", "smile")
    ys, xs = np.nonzero(getattr(h, "own", h.px)[..., 3] > 0)     # (own: the head without what an outfit puts on it)
    hx = tq.px(0.0, 5.0)
    dx = int(round(hx - (xs.min() + xs.max()) / 2.0))
    FRONT_DX[tq.TURN] = dx
    h.px[:] = np.roll(h.px, dx, axis=1)
    cv.blit(h)


def _hx_at(angle):
    import lily_tq as tq
    was, tq.TURN = tq.TURN, angle
    try:
        return tq.px(0.0, 5.0)
    finally:
        tq.TURN = was


def neck_shift(name):
    """Columns her neck moves from where it was drawn, at the present body angle: the same as the head over it."""
    import lily_tq as tq
    if name == "FRONT":
        return FRONT_DX.get(tq.TURN, 0)
    import lily_heads
    return int(round(tq.px(0.0, 5.0) - _hx_at(lily_heads.TURN[name][1])))


def draw(cv, name):
    import lily_tq as tq
    if name == "FRONT":
        return draw_front(cv)
    if lb.APPROVED:
        import lily_heads
        lily_heads.turn(cv.px, name, lambda a: tq.px(0.0, 5.0) if a is None else _hx_at(a))
        return
    P = HEADS[name]
    H, W = cv.px.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    # Head centre: the side view carries the head 5 px forward of the body axis. A hand-edited head keeps the exact position
    # it was edited at, moved only by whole pixels, so its drawing and its patch stay pixel-identical wherever it is used.
    hx = tq.px(0.0, 5.0)
    hshift = 0
    if name in PATCH_TURN:
        href = tq.AXIS - 5.0 * math.sin(math.radians(PATCH_TURN[name]))
        hshift = int(round(hx - href))
        hx = href + hshift
    col = lambda m, i: (*rgb(MAT[m][i]), 255)
    muz = P["muz"]

    # ---- behind the head: far horn, far cheek spine
    # Angle-built heads (H20, H60) place the horns and spines from the turn angle; H2 keeps its hand-tuned numbers.
    deg = P.get("angle", 35)
    sa, ca = math.sin(math.radians(deg)), math.cos(math.radians(deg))
    k = sa / math.sin(math.radians(35))               # how far the horns sweep back, relative to 35 degrees
    if "angle" in P:
        fb, nb = hx - 7 * ca + 3 * sa - 1.5, hx + 7 * ca + 3 * sa - 1.5
        far_h = ((fb, 37.5), (fb + 1.5 * (0.5 + 0.5 * k), 33.5), (fb + 5.0 * (0.5 + 0.5 * k), 31.0))
        kh = 0.5 + 0.5 * k                      # the horns swing back less than the head turns: they keep pointing up
        near_h = ((nb, 38.5), (nb + 2.0 * kh, 34.0), (nb + 6.5 * kh, 31.0))
        sdx = 8.5 + 6.5 * ca / math.cos(math.radians(35)) - 15.0       # cheek spines: tips shift with the turn
        left_edge, right_gap = 9.0 + (35 - deg) * 0.05, (35 - deg) * 0.15
    else:
        far_h = ((hx - 5.5, 37.5), (hx - 4.0, 34.0), (hx - 0.5, 32.0))
        near_h = ((hx + 5.5, 38.5), (hx + 7.5, 34.5), (hx + 12.0, 32.0))
        sdx, left_edge, right_gap = 0.0, 9.0, 0.0
    far_horn = lb.tube(lb.bez(*far_h, 12), 2.6, 0.7)
    cv.paint(far_horn, "red_far", shade=False)
    if P["far_spine"]:
        cv.paint(poly((hx - 8.0, 43.5), (hx - 12.0, 45.5), (hx - 8.0, 47.5)), "red_far", shade=False)

    # ---- the head silhouette: cranium, muzzle, near horn, near cheek spines
    cranium = ell(hx - left_edge, 34.5, hx + 10.5, 53.5)
    if P.get("dome"):                          # nearly side-on: a round skull, with the face dropping away below the brow
        cranium = ell(hx - 10.5, 34.0, hx + 10.5, 51.0)
        cranium |= ell(hx - 11.5, 36.0, hx + 1.0, 47.0)                # the brow bulges forward over the eyes
    # short rounded snout (the reference's is blunt, with a soft bump at the tip and no ridge line along the bridge)
    muzzle = ell(hx - muz, 45.0, hx - 0.5 + right_gap, 54.6) | ell(hx - muz - 0.4, 44.6, hx - muz + 6.0, 50.6)
    bridge = ell(hx - muz + 3.0, P.get("bridge_y", 41.0), hx - 2.0, 50.0)                # the face blends into the snout: no angled ridge
    near_horn = lb.tube(lb.bez(*near_h, 12), 3.2, 0.7)
    spines = (poly((hx + 8.5, 43.0), (hx + 15.0 + sdx, 45.5), (hx + 8.5, 48.0))
              | poly((hx + 7.0, 48.8), (hx + 12.0 + sdx, 52.0), (hx + 6.0, 52.6)))
    head = cranium | muzzle | bridge | near_horn | spines
    cv.paint(head, "red", rim=3)
    # horn volume as in the front view: darker underside, one dark ridge
    hm = near_horn & ~cranium
    cv.px[hm & ~shift(hm, 0, -1) & ~grow(~hm)] = col("horn", 2)

    # ---- muzzle pad (a touch lighter), nostrils, mouth, fangs, cream jaw and throat
    pad = (ell(hx - muz + 0.8, 45.4, hx - 3.5 + right_gap, 51.6)) & head & ~grow(~head)
    cv.paint(pad, "pad", outline=False, rim=2)
    cv.dots([(int(round(hx - muz + 4.6)), 48)], "claw", 0)           # one nostril, on the near side of the snout (the far one is hidden)
    mouth = [(hx - muz + 0.8, 51.0), (hx - muz + 4.0, 52.2), (hx - 5.0, 52.2), (hx + 0.5, 50.6), (hx + 2.8, 48.6)]
    under = poly(*(mouth[:4] + [(hx + 3.5, 52.5), (hx + 3.0, 56.0), (hx - 6.0, 56.0), (hx - muz + 3.0, 55.0), (hx - muz + 0.5, 52.5)]))
    cv.px[under & head & ~grow(~head)] = col("cream", 1)
    cv.px[line(mouth) & head] = col("mouth", 0)
    for fx in (hx - muz + 4.0, hx - 6.0):
        cv.px[53, int(round(fx))] = col("white", 1)
    for dx, dy in ((5.0, 48.0), (7.0, 49.0), (5.8, 50.4)):                 # freckles on the near cheek
        cv.px[int(dy), int(round(hx + dx))] = col("white", 0)

    # ---- eyes (front-view style: white, green iris looking where she is turning, ink pupil, wing-liner lashes)
    ink = col("ink", 1)
    ey = 43.0

    def eye(cx, w, wing, cut=None):
        snap = cv.px.copy()
        h = 2.9
        if w < 2.6:                                # an eye seen almost edge-on: a thin sliver, green iris edge then white
            xs = int(round(cx - w / 2))
            for y in range(int(ey - 2), int(ey + 3)):
                cv.px[y, xs] = col("green", 1)
                cv.px[y, xs + 1] = col("white", 1)
            cv.px[int(ey), xs] = col("green", 2)
        else:
            white = ell(cx - w / 2, ey - h, cx + w / 2, ey + h)
            cv.px[white] = col("white", 1)
            iris = ell(cx - w / 2, ey - h + 0.3, cx + w * 0.16, ey + h - 0.3) & white
            cv.px[iris] = col("green", 1)
            cv.px[iris & ~shift(iris, 0, -2)] = col("green", 2)
            pup = ell(cx - w * 0.36, ey - 1.5, cx - w * 0.04, ey + 1.5) & iris
            cv.px[pup] = ink
            cv.px[int(round(ey - 2)), int(round(cx - w * 0.34))] = col("white", 0)
        # lash line: an arch over the eye; the near eye's outer end sweeps up into a wing
        x0, x1 = int(round(cx - w / 2)), int(round(cx + w / 2))
        top = int(round(ey - h)) - 1
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            y = top + (1 if t < 0.12 or t > 0.9 else 0)
            cv.px[y, x] = ink
            if wing and 0.2 < t < 0.8:
                cv.px[y - 1, x] = ink
        if wing:
            for dx, dy in ((1, 1), (2, 0), (3, -1), (4, -1), (2, 1)):
                cv.px[top + dy, x1 + dx] = ink
        else:
            cv.px[top + 1, x0 - 1] = ink
        if cut is not None:                       # the muzzle bridge hides the muzzle-side part of the far eye
            # the bridge edge slopes down-and-left, like the muzzle's top line: rows lower on the face hide less
            edge = lambda y: hx + cut - 0.55 * (y - (ey - 3))
            sel = np.zeros(cv.px.shape[:2], bool)
            for y in range(int(ey) - 5, int(ey) + 5):
                sel[y, :int(round(edge(y)))] = True
            cv.px[sel] = snap[sel]
            for y in range(int(ey) - 4, int(ey) + 4):
                xe = int(round(edge(y)))
                if cv.px[y, xe, 3] and (cv.px[y, xe] != snap[y, xe]).any():
                    cv.px[y, xe] = col("red", 2)

    if P.get("far_cut") is None and P["far"] > 0:        # (far=0: the far eye is hidden by the turn)
        eye(hx + P["far_x"], P["far"], False, None)    # variants that still draw the far eye; H2 hides it behind the muzzle

    eye(hx + P.get("near_x", 2.0), P["near"], True)
    apply_edit_patch(cv, name, hshift)


# the body angle each hand-edited head was edited at
PATCH_TURN = {"H2": 35.0, "H60": 48.0, "H20": 12.0}


def apply_edit_patch(cv, name, dx=0):
    """The user's hand edits to a head (Art/Base/Lily_TQ_Head_Edit_Patch.png for H2, Lily_TQ_<name>_Edit_Patch.png for the
    others): only the pixels they changed; magenta = erased."""
    import os
    fn = "Lily_TQ_Head_Edit_Patch.png" if name == "H2" else f"Lily_TQ_{name}_Edit_Patch.png"
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Base", fn)
    if not os.path.exists(p):
        return
    from PIL import Image
    a = np.array(Image.open(p).convert("RGBA"))
    # dx: whole pixels the head was moved from where the patch was made
    if dx:
        a = np.roll(a, dx, axis=1)
        if dx > 0: a[:, :dx] = 0
        else: a[:, dx:] = 0
    erased = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255) & (a[..., 3] == 255)
    put = (a[..., 3] > 0) & ~erased
    cv.px[put] = a[put]
    cv.px[erased] = 0
