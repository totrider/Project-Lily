"""The walking strongbox, second round of the machine that may visit her (Design/walker.md), after the user's review of the crabs:
less crab, metal plates in her orange red, with her teal, emerald, dark claws and tan as accents. Original design: the chest IS
the body; one great eye bulges from the outside of its lid. Eyelids, chest lid and hands show what it
feels; the snout between the arms sniffs, puffs smoke and spits out coins. Inside is a cockpit for her.
Usage: python -I lily_strongbox.py <out_dir>   -> strongbox_sheet.png. Nothing here goes into the game yet.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lily_pixels import MAT
import lily_round
from lily_round import smooth
from lily_walker import CX, GR, W, c, flip, grow, paint
import lily_walker

LINE = "3a1216"
MAT.update({"sb_red": ("ee6a4d", "d9432e", "a82f29", LINE), "sb_far": ("b2332a", "8c2826", "661e20", "2a1014"),
            "sb_teal": ("59b8b0", "2c8a8a", "1f6168", "113d44"), "sb_tan": ("f6d8bb", "dfb591", "b07a52", LINE),
            "sb_dark": ("6a5a60", "42343c", "2a1f26", "160e12"), "sb_gold": ("f6cf72", "e0a93b", "a8742a", "4a2c14"),
            "sb_in": ("23454a", "14282e", "0d1a20", "0a1216"), "sb_gem": ("c8f6d8", "4fc48a", "1f8a5c", "0f4034")})
GLINT = (255, 190, 160, 255)
UP = 26                                  # rows above the design's row 0, for the lid when it is raised over her head
H = lily_walker.H + UP
YY, XX = np.mgrid[-UP:H - UP, 0:W]


def blank():
    cv = lily_walker.blank()
    cv.px = np.zeros((H, W, 4), dtype=np.uint8)
    return cv


class _Part:
    """A piece of a canvas: painting on it paints on the canvas."""

    def __init__(self, px):
        self.px = px


def form(cv, curves, mat, clip=None, **kw):
    """lily_round's, in the design's own rows; only the piece of the canvas it covers is worked on (much quicker)."""
    if not isinstance(curves[0], list):
        curves = [curves]
    s = np.concatenate([lily_round.smooth(k) for k in curves])
    h, w = cv.px.shape[:2]
    r = np.maximum(s[:, 2], 0.4) + 4
    x0, x1 = (int(np.clip(v, 0, w)) for v in (np.floor((s[:, 0] - r).min()), np.ceil((s[:, 0] + r).max()) + 1))
    y0, y1 = (int(np.clip(v, 0, h)) for v in (np.floor((s[:, 1] + UP - r).min()), np.ceil((s[:, 1] + UP + r).max()) + 1))
    mask = np.zeros((h, w), bool)
    if x1 > x0 and y1 > y0:
        mask[y0:y1, x0:x1] = lily_round.form(_Part(cv.px[y0:y1, x0:x1]), [[(x - x0, y + UP - y0, r) for x, y, r in k] for k in curves], mat,
                                             clip=None if clip is None else clip[y0:y1, x0:x1], **kw)
    return mask


def put(cv, x, y, colour):
    lily_walker.put(cv, x, y + UP, colour)


def leg(cv, hip, knee, ankle, foot, far=False, k=1.0):
    """Digitigrade like hers: a round plated thigh, a dark joint, a shin plate, three dark claws."""
    plate = "sb_far" if far else "sb_red"
    for f in (list, flip):
        for dx in (-3.6, 3.2, -0.2):
            form(cv, f([(foot[0] + dx * 0.6, foot[1] - 1.6, 1.7 * k), (foot[0] + dx, foot[1], 0.9)]), "sb_dark")
        form(cv, f([(*ankle, 1.9 * k), (foot[0], foot[1] - 3, 2.3 * k)]), "sb_dark")
        form(cv, f([(*knee, 3 * k), ((knee[0] + ankle[0]) / 2, (knee[1] + ankle[1]) / 2, 3.1 * k), (*ankle, 2.3 * k)]), plate)
        form(cv, f([(*hip, 4 * k), ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 - 1, 6.4 * k), (*knee, 4.4 * k)]), plate)
        x, y, _ = f([(*knee, 1)])[0]
        form(cv, [(x, y + 0.5, 1.9 * k)], "sb_teal" if not far else "sb_dark")


def tail(cv, pts):
    """One tapering plated tail, tan underneath, an emerald at its end."""
    x, y, _ = pts[-1]
    form(cv, [(x, y, 1.6), (x + 1, y - 4, 2.4), (x + 0.5, y - 8, 0.5)], "sb_gem")
    form(cv, pts, "sb_red")
    s = smooth(pts)
    for i in range(6, len(s) - 3, 7):                             # the plates' edges
        (x, y, r), (nx, ny, _) = s[i], s[i + 1]
        n = max(0.1, np.hypot(nx - x, ny - y))
        for t in np.linspace(-r, r, 12):
            put(cv, x - (ny - y) / n * t, y + (nx - x) / n * t, c("sb_red", 2))


def rivet(cv, x, y, mat="sb_dark"):
    put(cv, x, y, c(mat, 1)); put(cv, x - 1, y - 1, GLINT)


def eye(cv, y, r=9.5, look=(0, 0), upper=0.3, lower=0.12, pupil=2.6):
    """One great dragon's eye on the OUTSIDE of the lid, bulging like a chameleon's: a ball in a plated socket, with armoured lids
    of its own. upper / lower = how far each lid is closed (0-1 of the ball's height); look moves the pupil."""
    form(cv, [(CX, y, r + 3)], "sb_red", hi=0.45, lo=-0.35)
    d = np.hypot(XX - CX, YY - y)
    cv.px[(d <= r + 1.2)] = c("sb_dark", 2)
    on = d <= r
    cv.px[on] = c("sb_gem", 2)
    cv.px[on & (d <= r - 1.5)] = c("sb_gem", 1)
    cv.px[on & (np.hypot(XX - CX, YY - y - r * 0.55) <= r * 0.4)] = (138, 226, 170, 255)
    x, yp = CX + look[0], y + look[1]
    cv.px[on & (np.abs(XX - x) / pupil + np.abs(YY - yp) / (r * 0.85) <= 1)] = c("sb_in", 2)
    for dx, dy in ((-5, -3), (-4, -3), (-3, -3), (-5, -2), (-4, -2), (-3, -2), (-4, -4), (4, 3), (4, 4)):
        put(cv, CX + dx, y + dy, (255, 255, 255, 255))
    bow = ((XX - CX) / r) ** 2 * 2.5                              # the lids' edges are curved
    top = on & (YY <= y - r + 2 * r * upper + bow)
    low = on & (YY >= y + r - 2 * r * lower - bow)
    for m, tone in ((top, 1), (low, 2)):
        cv.px[m] = c("sb_red", tone)
        cv.px[m & grow(on & ~top & ~low)] = c("sb_red", 3)
    cv.px[top & (np.hypot(XX - CX + 3, YY - y + r - 1) <= 3.4)] = c("sb_red", 0)


def snout(cv, y, puff=False):
    """A narrow dragon's muzzle that sticks out between the arms: it sniffs, puffs smoke and spits out coins."""
    form(cv, [(CX - 2.5, y + 8, 3.4), (CX + 2.5, y + 8, 3.4)], "sb_tan")               # chin
    form(cv, [(CX, y - 4, 4.4), (CX, y, 5)], "sb_red")                                 # bridge
    form(cv, [(CX - 3, y + 3, 4.4), (CX + 3, y + 3, 4.4)], "sb_red")                   # nose, nearest to us
    for s in (-1, 1):
        for dx, dy in ((3, 2), (4, 2), (3, 3)):
            put(cv, CX + s * dx, y + dy, c("sb_in", 2))
        put(cv, CX + s * 5, y + 8, c("sb_tan", 0))
        put(cv, CX + s * 5, y + 9, c("sb_tan", 0))
    if puff:
        for x, yy, r in ((CX - 11, y + 3, 2.3), (CX - 16, y + 1, 3.3), (CX - 21, y - 3, 4), (CX + 11, y + 3, 2.3), (CX + 16, y + 1, 3.3), (CX + 21, y - 3, 4)):
            d = np.hypot(XX - x, YY - yy)
            cv.px[d <= r] = (176, 164, 166, 255)
            cv.px[np.hypot(XX - x + 0.6, YY - yy + 0.8) <= r - 0.9] = (232, 224, 220, 255)


def arm(cv, shoulder, elbow, wrist, point, spread=38, right=False):
    """Plated arm, teal cuff, a hand of three dark claws; `point` = where the fingers point, degrees, 90 = up."""
    f = flip if right else list
    form(cv, f([(*elbow, 2.4), (*wrist, 2.9)]), "sb_red")
    form(cv, f([(*shoulder, 3.6), ((shoulder[0] + elbow[0]) / 2, (shoulder[1] + elbow[1]) / 2, 3.8), (*elbow, 2.8)]), "sb_red")
    form(cv, f([(*elbow, 1.6)]), "sb_dark")
    a = np.radians(point)
    px, py = wrist[0] + np.cos(a) * 4, wrist[1] - np.sin(a) * 4
    for k in (-1, 1, 0):
        b, e = np.radians(point + k * spread), np.radians(point + k * spread * 0.45)
        form(cv, f([(px, py, 1.8), (px + np.cos(b) * 3.6, py - np.sin(b) * 3.6, 1.5),
                    (px + np.cos(b) * 3.6 + np.cos(e) * 3.6, py - np.sin(b) * 3.6 - np.sin(e) * 3.6, 0.5)]), "sb_dark")
    form(cv, f([(px, py, 2.5)]), "sb_dark")
    form(cv, f([(*wrist, 2.9)]), "sb_teal")


def box(cv, top, deep=29):
    """The lower half: a round-bellied hull of red plates, tan underneath like hers, a teal rim along the top."""
    nx, ny = (XX - CX) / 31, (YY - top) / deep
    tub = (np.abs(nx) ** 2.1 + np.clip(ny, 0, 9) ** 1.9 <= 1) & (YY >= top)
    tub &= np.roll(tub, 1, 1) | np.roll(tub, -1, 1)              # no lone pixel at the bottom
    lit = np.hypot(nx + 0.45, ny - 0.25)
    paint(cv, tub, np.where(lit < 0.42, 0, np.where((lit > 1.05) | (ny > 0.86), 2, 1)), "sb_red")
    inner = tub & ~grow(~tub)
    for s in (-1, 1):                                             # side plates, their seams bending with the belly
        seam = CX + s * 21 * np.sqrt(np.clip(1 - (ny * 0.93) ** 2, 0, 1))
        cv.px[inner & (np.abs(XX - seam) < 0.6)] = c("sb_red", 3)
    keel = tub & (((XX - CX) / 15) ** 2 + ((YY - top - deep) / 15) ** 2 <= 1)
    ring = keel & grow(~keel)
    cv.px[keel] = c("sb_tan", 1)
    cv.px[keel & (XX < CX - 5)] = c("sb_tan", 0)
    cv.px[keel & ((XX > CX + 7) | (YY > top + deep - 3))] = c("sb_tan", 2)
    for k in (5, 9.5):                                            # belly plates, sagging in the middle
        cv.px[keel & (np.abs(YY - (top + deep - k + 2 - ((XX - CX) / 9) ** 2)) < 0.6)] = c("sb_tan", 2)
    cv.px[ring] = c("sb_red", 3)
    for i, t in ((0, 0), (1, 1), (2, 1), (3, 2)):
        cv.px[tub & (YY == top + i)] = c("sb_teal", t)
    for s in (-1, 1):
        for dx, dy in ((0, 0), (3, 2), (0, 4)):                   # her freckles
            put(cv, CX + s * (13 + dx), top + 7 + dy, c("sb_tan", 0))


def lid(cv, low):
    """The upper half: three curved plates, teal straps between them, two small fangs on its rim."""
    m = (np.abs((XX - CX) / 32) ** 2.7 + np.abs((YY - low) / 21) ** 2.3 <= 1) & (YY <= low)
    m &= np.roll(m, 1, 1) | np.roll(m, -1, 1)
    up = low - YY
    paint(cv, m, np.where(up > 14.5 + (CX - XX) * 0.05, 0, np.where((up < 6) | (XX > CX + 25), 2, 1)), "sb_red")
    inner = m & ~grow(~m)
    for s in (-1, 1):                                             # straps bend with the lid
        x = CX + s * (15 - np.clip(up - 10, 0, 12) * 0.16)
        strap = m & (np.abs(XX - x) <= 2)
        cv.px[m & (np.abs(XX - x) <= 3)] = c("sb_red", 3)
        cv.px[strap] = c("sb_teal", 1)
        cv.px[strap & (XX < x - 1)] = c("sb_teal", 0)
        cv.px[strap & (up < 6)] = c("sb_teal", 2)
    for x0, x1, y in ((CX - 9, CX + 1, 16), (CX + 4, CX + 5, 16), (CX - 25, CX - 21, 12), (CX + 20, CX + 22, 13)):     # glints on metal
        cv.px[inner & (XX >= x0) & (XX <= x1) & (up == y)] = GLINT
    cv.px[inner & (np.abs(XX - CX) <= 10) & (up == 9)] = c("sb_red", 2)              # an overlapping plate edge
    for i, t in ((3, 0), (2, 1), (1, 1), (0, 2)):
        cv.px[m & (up == i)] = c("sb_red", t)
    cv.px[inner & (up == 4)] = c("sb_red", 3)
    for x in (CX - 27, CX - 9, CX + 9, CX + 27):
        rivet(cv, x, low - 7)
    for s in (-1, 1):
        for i in range(4):
            w = 1 if i < 2 else 0
            for dx in range(-w, w + 1):
                put(cv, CX + s * 22 + dx, low + 1 + i, c("sb_tan", 0 if dx <= 0 else 1))


def ear(cv, y, up, right=False):
    """A small plated ear, teal inside, on a dark hinge; up = degrees above level: pricked, cocked or drooping."""
    f, a = (flip if right else list), np.radians(up)
    dx, dy = -np.cos(a), -np.sin(a)
    x = CX - 27
    form(cv, f([(x, y, 2.4), (x + dx * 6, y + dy * 6, 4), (x + dx * 11, y + dy * 11, 2.6), (x + dx * 16, y + dy * 16, 0.5)]), "sb_red")
    form(cv, f([(x + dx * 5, y + dy * 5 + 0.6, 1.7), (x + dx * 9, y + dy * 9 + 0.4, 1.3), (x + dx * 12, y + dy * 12, 0.5)]), "sb_teal", outline=False)
    form(cv, f([(x + 0.5, y, 2)]), "sb_dark")


def cockpit(cv, low, top, rider=None):
    """Behind the rim: padded walls, a quilted seat, gauges on both sides, two levers; two struts carry the lid."""
    room = (np.abs(XX - CX) <= 28) & (YY >= low - 1) & (YY <= top)
    paint(cv, room, np.where(YY < low + 5, 2, 1), "sb_tan")
    cv.px[room & (YY < low + 3)] = c("sb_dark", 2)                                    # the lid's shadow
    for dx in (-20, 20):                                                             # padding seams
        cv.px[room & (XX == CX + dx) & (YY >= low + 3)] = c("sb_tan", 2)
    seat = min(top - low - 4, 24)
    form(cv, [(CX, top, 13), (CX, top - seat + 9, 11), (CX, top - seat + 7, 9)], "sb_teal", clip=(YY <= top), lo=-0.6)
    quilt = (np.hypot(XX - CX, YY - (top - seat + 9)) <= 9.5) | ((np.abs(XX - CX) <= 10) & (YY > top - seat + 9) & (YY <= top))
    cv.px[quilt & (((XX - CX + YY) % 7 == 0) | ((XX - CX - YY) % 7 == 0))] = c("sb_teal", 2)
    if rider is not None:
        h, w = rider.shape[:2]
        y0, x0 = top + UP - h, CX - w // 2
        part = cv.px[y0:y0 + h, x0:x0 + w]
        on = rider[..., 3] > 0
        part[on] = rider[on]
    for s in (-1, 1):
        x = CX + s * 24
        form(cv, [(x, y, 1.1) for y in np.linspace(top, low, 6)], "sb_dark")                          # strut
        form(cv, [(x, top - (top - low) * 0.5, 1.6)], "sb_gold")
        form(cv, [(CX + s * 21, top - 5, 3.6)], "sb_gold")                           # gauge
        dial = np.hypot(XX - CX - s * 21, YY - top + 5) <= 2.5
        cv.px[dial] = (255, 246, 226, 255)
        for k in range(3):
            put(cv, CX + s * 21 + k * 0.7, top - 5 - k * 0.8, c("sb_red", 1))
        form(cv, [(CX + s * 12, top, 0.9), (CX + s * 14, top - 7, 0.9)], "sb_dark")   # lever
        form(cv, [(CX + s * 14, top - 9, 1.7)], "sb_gem")


def lily_seated():
    """Her head and shoulders from the standing frame, as they show over the rim."""
    a = np.array(Image.open(os.path.join(HERE, "..", "..", "assets", "sprites", "lily", "idle_00.png")).convert("RGBA"))
    head = np.where(a[27:52, :, 3].any(axis=0))[0]
    mid = (head[0] + head[-1]) // 2
    return a[27:64, mid - 21:mid + 22]


def strongbox(mood="curious"):
    gap, sink = {"curious": (1, 0), "holding": (1, 0), "open": (27, 0), "aboard": (43, 0), "shy": (1, 9)}[mood]
    cv, top = blank(), 53 + sink
    low = top - gap
    ears = {"curious": (62, 18), "holding": (48, 48), "open": (66, 66), "aboard": (60, 60), "shy": (-22, -22)}[mood]
    if mood == "shy":
        tail(cv, [(92, 72, 4), (103, 70, 3.6), (113, 72, 2.8), (119, 68, 1.9)])
        leg(cv, (42, 74), (27, 74), (21, 81), (17, GR - 2), far=True, k=0.9)
    else:
        tail(cv, [(90, 68, 4.6), (103, 68, 4.2), (114, 62, 3.4), (120, 53, 2.5), (119, 45, 1.8)] if gap <= 1 else
             [(90, 70, 4.6), (106, 71, 4.2), (117, 68, 3.4), (124, 61, 2.5), (125, 53, 1.8)])
        leg(cv, (42, 66), (23, 64), (16, 75), (11, GR - 4), far=True, k=0.95)
    if gap > 1:
        cockpit(cv, low, top, lily_seated() if mood == "aboard" else None)
    box(cv, top, 26 if mood == "shy" else 29)
    lid(cv, low)
    for right, up in zip((False, True), ears):
        ear(cv, low - 11, up, right)
    if mood == "curious":
        eye(cv, low - 10, look=(-2, 0), upper=0.2)
    elif mood == "holding":
        eye(cv, low - 10, look=(0, 3), upper=0.22)
    elif mood == "shy":
        eye(cv, low - 10, upper=0.5, lower=0.2)
    else:
        eye(cv, low - 10, r=10, look=(0, 2 if mood == "open" else 0), upper=0.05, lower=0)
    if mood == "shy":
        leg(cv, (42, 82), (31, 81), (28, 85), (25, GR - 1), k=0.8)
    else:
        leg(cv, (40, 73), (27, 72), (26, 81), (23, GR - 1), k=0.92)
    snout(cv, top + 9)
    y, sh = top + 8, 47                                           # shoulders on the hull's front, near enough for both hands to meet
    for f in (list, flip):
        form(cv, f([(sh, y, 4.4)]), "sb_dark")                    # their sockets
    if mood == "curious":                                         # a wave, and a claw at its chin
        arm(cv, (sh, y), (32, y + 1), (23, y - 11), 105)
        arm(cv, (sh, y), (41, y + 12), (52, y + 11), 30, spread=26, right=True)
    elif mood == "holding":                                       # something big, in both hands
        x, gy = CX, y + 15
        form(cv, [(x, gy + 5, 3), (x, gy, 7), (x, gy - 5, 3.4)], "sb_gem")
        for k in range(-4, 5):
            put(cv, x + k, gy - 2, c("sb_gem", 2))
            put(cv, x + k * 0.5, gy + 3 - abs(k) * 0.8, c("sb_gem", 0))
        for right in (False, True):
            arm(cv, (sh, y), (39, y + 11), (50, y + 17), 12, spread=34, right=right)
    elif mood == "open":                                          # "after you": one hand invites, the other is raised
        arm(cv, (sh, y), (32, y + 5), (18, y - 1), 165, spread=30)
        arm(cv, (sh, y), (32, y + 1), (25, y - 13), 105, spread=48, right=True)
    elif mood == "aboard":
        for right in (False, True):
            arm(cv, (sh, y), (32, y + 1), (25, y - 13), 105, spread=48, right=right)
    else:                                                         # hands before its eye, peeping between the fingers
        for right in (False, True):
            arm(cv, (sh, y), (38, y + 1), (48, y - 9), 42, spread=30, right=right)
    return cv


SHOWN = (("Curious", "curious"), ("Holding with both hands", "holding"), ("Open: the cockpit", "open"), ("Lily aboard", "aboard"), ("Shy", "shy"))


def sheet(out):
    lily = Image.open(os.path.join(HERE, "..", "..", "assets", "sprites", "lily", "idle_00.png")).convert("RGBA")
    pad, z = 24, 4
    n = len(SHOWN)
    size = (n * W * z + (n + 1) * pad, 60 + H * z + 90 + 290)
    im = Image.new("RGBA", size, (236, 232, 224, 255))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    base = size[1] - 24
    d.text((pad, 60 + H * z + 22), "Game size, beside her", fill=(60, 44, 40), font=font)
    d.line((pad, base, size[0] - pad, base), fill=(180, 170, 158), width=2)
    for i, (name, mood) in enumerate(SHOWN):
        p = Image.fromarray(strongbox(mood).px, "RGBA")
        x = pad + i * (W * z + pad)
        d.text((x, 18), name, fill=(60, 44, 40), font=font)
        d.line((x, 60 + (GR + UP + 2) * z, x + W * z, 60 + (GR + UP + 2) * z), fill=(180, 170, 158), width=2)
        im.alpha_composite(p.resize((W * z, H * z), 0), (x, 60))
        im.alpha_composite(lily.resize((lily.width * 2, lily.height * 2), 0), (x - 20, base - 122 * 2))
        im.alpha_composite(p.resize((W * 2, H * 2), 0), (x + 180, base - (GR + UP + 2) * 2))
    os.makedirs(out, exist_ok=True)
    im.convert("RGB").save(os.path.join(out, "strongbox_sheet.png"))


if __name__ == "__main__":
    sheet(sys.argv[1])
