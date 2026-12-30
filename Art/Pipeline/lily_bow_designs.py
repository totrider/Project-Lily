"""Design variants for Lily's bow and arrows. Chosen (2026-12-04) and used by lily_bow.py: horn_bow at half 26, regular_arrow("red"),
arrow_arcane. The rest is kept for the review sheet.
The bow points left (belly toward -x), centred on the grip, no string: the same layout as lily_bow.bow_part, so the rig's numbers
(string ends at the grip's column, BOW_HALF above and below it) stay as they are. The magic arrow points right, with a few
frames that twinkle; its glow is real transparency.
Usage: python -I lily_bow_designs.py <out_dir>   -> sheet.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_hook as lh
from lily_hook import Art, big, over
from lily_pixels import rgb

BW, BH = 20, 47            # the bow's canvas
GX, GY = 14, 23            # the grip's pixel (string ends are in this column)
HALF = 17                  # = lily_bow.BOW_HALF


# ---- bows ---------------------------------------------------------------------------------------------------------------------

def limb(a, bulge, thick, mat):
    """The limb as a curve x = GX - bulge*(1 - t^2), thick(t) pixels wide toward the back, mat(t) = material. Top half lit."""
    for row in range(-HALF, HALF + 1):
        t = row / HALF
        x0 = int(round(GX - bulge * (1 - t * t)))
        for k in range(thick(abs(t))):
            tone = (0 if k == 0 else 1) if row < 0 else (1 if k == 0 else 2)
            a.put(x0 + k, GY + row, mat(abs(t)), tone)


def both(a, pts, mat, tone_top, tone_bot):
    """Paints pixels given for the upper limb (dx from the grip column, rows above the grip) and mirrors them below."""
    for dx, dy in pts:
        a.put(GX + dx, GY - dy, mat, tone_top)
        a.put(GX + dx, GY + dy, mat, tone_bot)


def bow_horn(a):
    """A  Horn recurve: ridged red horn like her own horns, mustard cord grip, brass bands, bone tips that curl forward."""
    def mat(t):
        if t < 0.17:
            return "cord"
        if t < 0.25 or 0.62 < t < 0.69:
            return "bronze"
        return "bone" if t > 0.9 else "horn"
    limb(a, 5.0, lambda t: 3 if t < 0.25 else (2 if t < 0.85 else 1), mat)
    for row in range(-HALF, HALF + 1):                      # ridges across the horn, and the turns of the cord
        t = abs(row) / HALF
        x0 = int(round(GX - 5.0 * (1 - t * t)))
        if 0.25 <= t <= 0.9 and row % 3 == 0:
            a.put(x0 + 1, GY + row, "horn", 2 if row < 0 else 3)
        if t < 0.17 and row % 2 == 0:
            a.put(x0 + 1, GY + row, "cord", 2)
    both(a, [(-1, HALF + 1), (-2, HALF + 2), (-3, HALF + 2)], "bone", 0, 1)      # the recurved tips


def bow_crystal(a):
    """B  Crystal: pale bone limbs, a brass riser holding a crystal, crystal shards for tips."""
    def mat(t):
        if t < 0.3:
            return "bronze"
        return "bronze" if 0.8 < t < 0.88 else "bone"
    limb(a, 4.5, lambda t: 3 if t < 0.3 else (2 if t < 0.8 else 1), mat)
    for dy in (-2, -1, 0, 1, 2):                             # the crystal in the riser, bulging out of the belly
        a.put(GX - 5, GY + dy, "gem", 0 if dy < 0 else 1)
        a.put(GX - 4, GY + dy, "gem", 1 if dy < 1 else 2)
    for dy in (-1, 0, 1):
        a.put(GX - 6, GY + dy, "gem", 0 if dy < 1 else 1)
    a.put(GX - 5, GY - 1, "white", 0)
    both(a, [(0, HALF), (0, HALF + 1), (-1, HALF + 1), (-1, HALF + 2), (0, HALF + 2), (-1, HALF + 3)], "gem", 0, 1)
    both(a, [(0, HALF + 1)], "gem", 1, 2)
    for row in (-10, -7, 7, 10):                             # brass studs along the limbs
        t = abs(row) / HALF
        a.put(int(round(GX - 4.5 * (1 - t * t))), GY + row, "bronze", 0)


def bow_scale(a):
    """C  Scale: the claw line's sibling - red scale-hide limbs, brass bands, leather grip, a crystal bead, horn tips."""
    def mat(t):
        if t < 0.15:
            return "leather"
        if t < 0.22 or 0.52 < t < 0.58 or 0.84 < t < 0.9:
            return "bronze"
        return "horn" if t >= 0.9 else "red"
    limb(a, 5.5, lambda t: 3 if t < 0.55 else 2, mat)
    for row in range(-HALF, HALF + 1):                       # scales
        t = abs(row) / HALF
        x0 = int(round(GX - 5.5 * (1 - t * t)))
        if (0.22 <= t <= 0.52 or 0.58 <= t <= 0.84) and row % 2 == 0:
            a.put(x0 + 1, GY + row, "red", 2)
        if t < 0.15 and row % 2 == 0:
            a.put(x0 + 1, GY + row, "leather", 2)
    a.put(GX - 6, GY, "gem", 0), a.put(GX - 6, GY + 1, "gem", 1)                  # the sight bead on the belly
    both(a, [(-1, HALF + 1), (-2, HALF + 1), (-3, HALF + 2)], "horn", 0, 2)       # hooked tips


def bow_now(a):
    import lily_bow as lb
    return lb.bow_part()[0]


BOWS = {
    "A  Horn recurve": (bow_horn, "ece2cf"),
    "B  Crystal": (bow_crystal, "c8f6fb"),
    "C  Scale (the claw line's sibling)": (bow_scale, "e0a93b"),
}


def bow(name):
    """RGBA array of one bow variant (no string)."""
    a = Art(BW, BH)
    BOWS[name][0](a)
    return a.render()


def strung(px, gx, gy, color, half=HALF):
    """The bow with its string at rest."""
    out = px.copy()
    for y in range(int(gy) - half, int(gy) + half + 1):
        if out[y, int(gx), 3] == 0:
            out[y, int(gx)] = (*rgb(color), 255)
    return out


def in_hand(px, gx, gy):
    """She holds the bow out in front of her (the still body and arms of the shooting pose)."""
    import lily_bow as lb
    import lily_side as ls
    from lily_pixels import Canvas
    body = lb.body_frame(False)
    sh = lb.shoulder()
    pad = 20
    out = np.zeros((body.shape[0], body.shape[1] + pad, 4), dtype=np.uint8)
    far = Canvas()
    far.paint(ls.arm_mask(ls.arm_joints((sh[0] + 0.5, sh[1] + 0.5), 62, 38))[0], "red_far")
    over(out, far.px, pad, 0)
    over(out, body, pad, 0)
    near = Canvas()
    jn = ls.arm_joints(sh, 90, 0)
    near.paint(ls.arm_mask(jn)[0], "red")
    hand = jn[2]
    over(out, px, pad + int(round(hand[0] - 3)) - int(gx), int(round(hand[1])) - int(gy))
    over(out, near.px, pad, 0)
    ys, xs = np.nonzero(out[..., 3])
    return out[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3]


# ---- magic arrows -------------------------------------------------------------------------------------------------------------

AW, AH = 50, 15
CY = 7
TIP = 46
FRAMES = 3


class Glow:
    """A small RGBA canvas; solid pixels first, then a soft halo of real transparency around them."""

    def __init__(self):
        self.px = np.zeros((AH, AW, 4), dtype=np.uint8)

    def put(self, x, y, color, alpha=255):
        if 0 <= x < AW and 0 <= y < AH:
            self.px[y, x] = (*rgb(color), alpha)

    def star(self, x, y, size, core, arm):
        self.put(x, y, core)
        for s in range(1, size + 1):
            for dx, dy in ((s, 0), (-s, 0), (0, s), (0, -s)):
                self.put(x + dx, y + dy, arm)

    def halo(self, color, rim, alphas=(150, 60, 24)):
        """rim = a deeper colour for the ring right next to the solid pixels, so the light still has an edge on a white window."""
        solid = self.px[..., 3] == 255
        ys, xs = np.nonzero(solid)
        for y in range(AH):
            for x in range(AW):
                if self.px[y, x, 3]:
                    continue
                d = np.sqrt(((ys - y) ** 2 + (xs - x) ** 2).min())
                k = int(np.ceil(d)) - 1
                if k < len(alphas):
                    self.px[y, x] = (*rgb(rim if k == 0 else color), alphas[k])
        return self.px


def sparkles(g, f, spots, core, arm):
    for i, (x, y) in enumerate(spots):
        phase = (i + f) % 3
        if phase == 0:
            g.star(x, y, 1, core, arm)
        elif phase == 1:
            g.put(x, y, arm)


def arrow_crystal(f):
    """1  Crystal bolt: a shard of her crystal for a head, a shaft of white light, wings of light for fletching."""
    g = Glow()
    for x in range(8, TIP - 6):                              # the shaft: light that thins out toward the tail
        g.put(x, CY, "ffffff" if x > 26 else ("c8f6fb" if x > 15 else "49d6e8"))
    for i, hh in enumerate((0, 1, 2, 2, 1, 1, 0, 0)):        # the shard
        x = TIP - 7 + i
        for dy in range(-hh, hh + 1):
            edge = abs(dy) == hh and hh > 0
            g.put(x, CY + dy, "ffffff" if dy == 0 else (("49d6e8" if dy < 0 else "2a93a8") if edge else "c8f6fb"))
    for k, (dx, dy) in enumerate(((11, 1), (10, 2), (9, 2), (8, 3), (7, 3), (6, 4))):
        for s in (-1, 1):
            g.put(dx, CY + s * dy, "c8f6fb" if k < 3 else "49d6e8")
    g.star(TIP, CY, (1, 2, 1)[f], "ffffff", "c8f6fb")
    sparkles(g, f, [(31, CY - 4), (23, CY + 4), (17, CY - 3), (4, CY + 1), (1, CY - 2)], "ffffff", "49d6e8")
    return g.halo("49d6e8", "1f7f96")


def arrow_comet(f):
    """2  Comet: a white-hot arrowhead dragging a tail of gold fire that breaks up into sparks."""
    g = Glow()
    ramp = ("ffffff", "fff3b0", "f6cf72", "e0902e", "c9542e")
    x_from = TIP - 4
    for x in range(2, x_from + 1):
        u = (x_from - x) / (x_from - 2)
        hw = int(round(2.6 * (1 - u) ** 0.7))
        tone = 0 if u < 0.15 else (1 if u < 0.38 else (2 if u < 0.62 else (3 if u < 0.84 else 4)))
        for dy in range(-hw, hw + 1):
            if u > 0.82 and (x + f) % 3 == 0:
                continue
            if u > 0.55 and abs(dy) == hw and (x + dy + f) % 2 == 0:
                continue
            g.put(x, CY + dy, ramp[min(4, tone + (1 if abs(dy) == hw and hw > 0 else 0))])
    for k in range(4):                                       # the head: a chevron
        g.put(TIP - k, CY - k, "ffffff"), g.put(TIP - k, CY + k, "ffffff")
        g.put(TIP - k - 1, CY - k, "fff3b0"), g.put(TIP - k - 1, CY + k, "fff3b0")
    g.star(TIP - 1, CY, (2, 1, 2)[f], "ffffff", "ffffff")
    sparkles(g, f, [(30, CY - 5), (21, CY + 5), (13, CY - 4), (7, CY + 4), (1, CY)], "fff3b0", "e0902e")
    return g.halo("e0902e", "b5451f")


def arrow_arcane(f):
    """3  Arcane: a dark shaft inside rings of runes that turn as it flies, a pale blade for a head, stars shed behind."""
    g = Glow()
    for x in range(7, TIP - 6):
        g.put(x, CY, "7b3fd1" if x > 12 else "3d1f7a")
    for cx, hh in ((TIP - 13, 5), (TIP - 23, 3)):            # the rings, seen almost edge-on
        n = 0
        for dy in range(-hh, hh + 1):
            w = 1 if abs(dy) < hh - 1 else 0
            for dx in (-w - 1, w + 1) if abs(dy) < hh else (0,):
                n += 1
                if (n + f) % 3 == 0:
                    continue
                g.put(cx + dx, CY + dy, "ffffff" if dx > 0 and (n + f) % 3 == 1 else ("f6c8ff" if dx >= 0 else "c77dff"))
    for i in range(8):                                       # the blade
        x = TIP - i
        hh = min(i // 2, 3) if i < 7 else 1
        for dy in range(-hh, hh + 1):
            g.put(x, CY + dy, "ffffff" if dy == 0 else ("f6c8ff" if dy < 0 else "c77dff"))
    for k, (dx, dy) in enumerate(((10, 1), (9, 2), (8, 2), (7, 3), (6, 3))):
        for s in (-1, 1):
            g.put(dx, CY + s * dy, "f6c8ff" if k < 2 else "c77dff")
    sparkles(g, f, [(28, CY - 5), (17, CY + 5), (12, CY - 5), (3, CY + 2), (1, CY - 3)], "ffffff", "f6c8ff")
    return g.halo("c77dff", "6a2fc0")


ARROWS = {
    "1  Crystal bolt": arrow_crystal,
    "2  Comet": arrow_comet,
    "3  Arcane": arrow_arcane,
}


def arrow_now():
    """What the game shows today: the plain arrow multiplied by a blue tint."""
    import lily_bow as lb
    px = np.asarray(lb.make_arrow()).astype(float)
    px[..., :3] = np.clip(px[..., :3] * (0.55, 0.85, 1.6), 0, 255)
    return px.astype(np.uint8)


# ---- round 2: the horn recurve (the user's pick), longer; the regular arrow redrawn --------------------------------------------

LENGTHS = {"A  as before (half 17)": (17, 5.0), "A  long (half 22)": (22, 6.0), "A  longer (half 26)": (26, 7.0)}


def horn_bow(half, bulge):
    """The horn recurve at any length. Returns (RGBA array, grip column, grip row)."""
    gx, gy = GX + 3, half + 6
    a = Art(BW + 4, 2 * half + 13)
    for row in range(-half, half + 1):
        r, t = abs(row), abs(row) / half
        x0 = int(round(gx - bulge * (1 - t * t)))
        band = half * 0.64 <= r < half * 0.64 + 2
        mat = "cord" if r <= 3 else ("bronze" if r <= 5 or band else ("bone" if r > half - 2 else "horn"))
        thick = 3 if (r <= 5 or t < 0.4 and half > 20) else (2 if t < 0.86 else 1)
        for k in range(thick):
            a.put(x0 + k, gy + row, mat, ((0 if k == 0 else 1) if row < 0 else (1 if k == 0 else 2)))
        if mat == "horn" and row % 3 == 0:
            a.put(x0 + 1, gy + row, "horn", 2 if row < 0 else 3)
        if mat == "cord" and row % 2 == 0:
            a.put(x0 + 1, gy + row, "cord", 2)
    tips = [(-1, 1), (-2, 2), (-3, 2)] if half < 20 else [(-1, 1), (-2, 2), (-3, 3), (-4, 3)]
    for dx, dy in tips:
        a.put(gx + dx, gy - half - dy, "bone", 0)
        a.put(gx + dx, gy + half + dy, "bone", 1)
    return a.render(), gx, gy


lh.MAT["steel"] = ("f2f5fa", "c9ced8", "8d94a3", "3a3f4c")
RW, RH, RCY = 36, 11, 5
FEATHERS = {"R1  mustard feathers": "cord", "R2  red feathers": "red", "R3  teal feathers (as now)": "teal"}


def regular_arrow(feather):
    """The plain arrow, pointing right: wooden shaft, steel broadhead on a brass binding, three-row feathers, bone nock."""
    a = Art(RW, RH)
    for x in range(3, 29):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for x in (26, 27):
        a.put(x, RCY, "bronze", 0)
    for i, hh in enumerate((0, 1, 1, 2, 2, 3)):              # the broadhead, with a notch at its back
        x = RW - 2 - i
        for dy in range(-hh, hh + 1):
            if i == 5 and abs(dy) < 2:
                continue
            a.put(x, RCY + dy, "steel", 0 if dy < 0 else (1 if dy == 0 else 2))
    for k, (x0, x1) in enumerate(((4, 11), (3, 9), (2, 6)), start=1):      # swept back
        for x in range(x0, x1 + 1):
            split = (x + k) % 3 == 0
            a.put(x, RCY - k, feather, 2 if split else 0)
            a.put(x, RCY + k, feather, 3 if split else 1)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    return a.render()


# ---- round 3: more kinds of arrow (2026-12-05). Each is (frames, nock, length), see KINDS at the end ----------------------------

def arrow_bouncy(f=0):
    """Bouncy: a red rubber ball for a head, teal feathers. It ricochets off the screen's edges."""
    a = Art(RW, RH)
    for x in range(3, 30):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for k, (x0, x1) in enumerate(((4, 11), (3, 9), (2, 6)), start=1):
        for x in range(x0, x1 + 1):
            split = (x + k) % 3 == 0
            a.put(x, RCY - k, "teal", 2 if split else 0)
            a.put(x, RCY + k, "teal", 3 if split else 1)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    for x in (27, 28):
        a.put(x, RCY, "white", 1)                            # the collar the ball sits on
    for x, hh in ((29, 1), (30, 2), (31, 3), (32, 3), (33, 2), (34, 1)):
        for dy in range(-hh, hh + 1):
            a.put(x, RCY + dy, "red", 0 if dy < -1 else (1 if dy < 2 else 2))
    a.put(31, RCY - 2, "white", 0), a.put(32, RCY - 2, "white", 0), a.put(31, RCY - 1, "white", 0)      # the shine
    return a.render()


def arrow_crooked(f=0):
    """Corkscrew: one she made herself. A bent stick, a bandage round the break, a chipped stone head, two feathers that do not match."""
    a = Art(RW, RH)
    bend = lambda x: (0, 0, 0, 1, 1, 1, 0, 0, -1, -1, 0, 0, 1, 1)[x % 14] if x < 26 else 0
    for x in range(3, 29):
        a.put(x, RCY + bend(x), "leather", 0 if x % 5 else 2)
    for x in (16, 17):
        a.put(x, RCY + bend(x), "white", 1), a.put(x, RCY + bend(x) + 1, "white", 2)        # the bandage
    for x in range(4, 10):
        a.put(x, RCY - 1 + bend(x), "cord", 0 if x % 2 else 2)                             # a mustard feather on top
    for x in range(3, 8):
        a.put(x, RCY - 2 + bend(x), "cord", 0)
    for x in (3, 5, 6, 8):
        a.put(x, RCY + 1 + bend(x), "teal", 1)                                              # a ragged teal one below
    for x, lo, hi in ((29, -1, 2), (30, -2, 2), (31, -2, 1), (32, -1, 1), (33, 0, 1), (34, 0, 0)):      # a lopsided stone head
        for dy in range(lo, hi + 1):
            a.put(x, RCY + dy, "bone", 0 if dy < 0 else (1 if dy == 0 else 2))
    a.put(30, RCY + 2, "", 0)                                                               # the chip
    return a.render()


HEART = ["011000110", "111101111", "111111111", "111111111", "011111110", "001111100", "000111000", "000010000"]


def glow_arrow(f, tones, rim, head, spark_shape="star"):
    """A magical arrow on the Glow canvas: a shaft of light, wings for fletching, a head drawn by head(g), sparkles that twinkle.
    tones = (white, pale, mid, deep)."""
    g = Glow()
    white, pale, mid, deep = tones
    for x in range(8, TIP - 6):
        g.put(x, CY, white if x > 26 else (pale if x > 15 else mid))
    for k, (dx, dy) in enumerate(((11, 1), (10, 2), (9, 2), (8, 3), (7, 3), (6, 4))):
        for s in (-1, 1):
            g.put(dx, CY + s * dy, pale if k < 3 else mid)
    head(g, f)
    spots = [(31, CY - 4), (23, CY + 4), (17, CY - 3), (4, CY + 1), (1, CY - 2)]
    for i, (x, y) in enumerate(spots):
        phase = (i + f) % 3
        if phase == 2:
            continue
        if spark_shape == "heart" and phase == 0:
            for dx, dy in ((-1, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
                g.put(x + dx, y + dy, mid)
        elif spark_shape == "flake" and phase == 0:
            g.star(x, y, 1, white, pale)
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                g.put(x + dx, y + dy, mid)
        elif phase == 0:
            g.star(x, y, 1, white, mid)
        else:
            g.put(x, y, mid)
    return g.halo(mid, rim)


def arrow_heart(f):
    """Heart: a gift, not a poke. A heart for a head (its point leads), a shaft of pink light, little hearts shed behind."""
    tones = ("ffffff", "ffd1e0", "ff7fa8", "d6336c")

    def head(g, f):
        side = np.rot90(np.array([[c == "1" for c in row] for row in HEART]), 1)      # the heart's point to the right
        h, w = side.shape
        x0 = TIP - w + 1
        for y in range(h):
            for x in range(w):
                if side[y, x]:
                    dy = y - h // 2
                    g.put(x0 + x, CY + dy, tones[1] if dy < -2 else (tones[2] if dy < 2 else tones[3]))
        g.put(x0 + 1, CY - 3, "ffffff"), g.put(x0 + 2, CY - 3, "ffffff")                 # the shine
        if f == 1:
            g.star(TIP - 1, CY - 4, 1, "ffffff", tones[1])
    return glow_arrow(f, tones, "9c1f4a", head, "heart")


def arrow_frost(f):
    """Frost: a long splinter of ice, a shaft of cold light, snowflakes shed behind. It leaves frost on the pointer."""
    tones = ("ffffff", "d8f4ff", "8fd3f5", "3f8fd0")

    def head(g, f):
        for i, hh in enumerate((0, 1, 1, 2, 2, 1, 1, 0, 0, 0)):
            x = TIP - 9 + i
            for dy in range(-hh, hh + 1):
                edge = abs(dy) == hh and hh > 0
                g.put(x, CY + dy, "ffffff" if dy == 0 else ((tones[2] if dy < 0 else tones[3]) if edge else tones[1]))
        g.put(TIP - 7, CY - 2, tones[1]), g.put(TIP - 5, CY + 3, tones[2])                 # splinters
        if f == 1:
            g.star(TIP - 4, CY - 3, 1, "ffffff", tones[1])                                 # a glint on the ice
    return glow_arrow(f, tones, "2a5fa0", head, "flake")


def arrow_bundle(f=0):
    """Splitting: three thin arrows tied into one with mustard cord. It comes apart in the air."""
    a = Art(RW, RH)
    for dy in (-2, 0, 2):
        for x in range(3, 30):
            a.put(x, RCY + dy, "leather", 0 if dy < 2 else 1)
        for i, hh in enumerate((0, 0, 1, 1)):                 # three small steel heads, the middle one a little ahead
            x = (RW - 2 if dy == 0 else RW - 4) - i
            for e in range(-hh, hh + 1):
                a.put(x, RCY + dy + e, "steel", 0 if e < 0 else (1 if e == 0 else 2))
        for x in range(2, 9):
            a.put(x, RCY + dy - (1 if dy <= 0 else -1), "red", 0 if (x + dy) % 3 else 2)
    for x in (12, 13, 23, 24):                                # the cord round all three
        for dy in range(-3, 4):
            a.put(x, RCY + dy, "cord", 0 if dy < -1 else (1 if dy < 2 else 2))
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    return a.render()


def arrow_splinter(f=0):
    """One of the three after the split: a thin arrow with a small head and a single pair of feathers."""
    a = Art(RW, RH)
    for x in range(3, 31):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for i, hh in enumerate((0, 1, 1, 2)):
        for e in range(-hh, hh + 1):
            a.put(RW - 2 - i, RCY + e, "steel", 0 if e < 0 else (1 if e == 0 else 2))
    for x in range(3, 9):
        a.put(x, RCY - 1, "red", 0 if x % 3 else 2), a.put(x, RCY + 1, "red", 1 if x % 3 else 3)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    return a.render()


def arrow_boomerang(f=0):
    """Boomerang: a painted wooden boomerang for a head. It spins, goes past, and comes round again."""
    a = Art(RW, RH)
    for x in range(3, 30):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for k, (x0, x1) in enumerate(((4, 10), (3, 8)), start=1):
        for x in range(x0, x1 + 1):
            a.put(x, RCY - k, "teal", 0 if (x + k) % 3 else 2), a.put(x, RCY + k, "teal", 1 if (x + k) % 3 else 3)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    for i in range(5):                                        # the two arms, from the tip back and outward
        x = RW - 2 - i * 3 // 2
        for s in (-1, 1):
            band = i in (1, 3)
            for w in (0, 1):
                a.put(x - w, RCY + s * i, "white" if band else "cord", (0 if s < 0 else 2) if not band else 1)
    a.put(RW - 2, RCY, "cord", 0), a.put(RW - 3, RCY, "cord", 1)
    return a.render()


def arrow_sticky(f=0):
    """Sticky: a fat blob of honey for a head, dripping. It glues the pointer down for a moment."""
    a = Art(RW, RH)
    for x in range(3, 29):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for k, (x0, x1) in enumerate(((4, 10), (3, 8)), start=1):
        for x in range(x0, x1 + 1):
            a.put(x, RCY - k, "cord", 0 if (x + k) % 3 else 2), a.put(x, RCY + k, "cord", 1 if (x + k) % 3 else 3)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    for x, lo, hi in ((27, 0, 1), (28, -1, 2), (29, -2, 2), (30, -3, 3), (31, -3, 2), (32, -3, 2), (33, -2, 2), (34, -1, 1)):
        for dy in range(lo, hi + 1):
            a.put(x, RCY + dy, "bronze", 0 if dy < -1 else (1 if dy < 2 else 2))
    a.put(30, RCY + 4, "bronze", 1), a.put(28, RCY + 3, "bronze", 2)      # drips
    a.put(31, RCY - 2, "white", 0), a.put(32, RCY - 2, "white", 0)        # the shine
    return a.render()


def arrow_sucker(f=0):
    """Sucker: a red rubber cup for a head, opening forward, and a loop at the tail for the cord she reels it in by."""
    a = Art(RW, RH)
    for x in range(4, 29):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for x, dy in ((1, 0), (2, -1), (3, -1), (4, 0), (2, 1), (3, 1)):      # the loop
        a.put(x, RCY + dy, "cord", 0 if dy < 1 else 2)
    for x in (27, 28):
        a.put(x, RCY, "white", 1)
    for x, hh in ((29, 1), (30, 1), (31, 2), (32, 3), (33, 4), (34, 4)):  # the cup, wider toward its rim
        for dy in range(-hh, hh + 1):
            a.put(x, RCY + dy, "red", 0 if dy < -1 else (1 if dy < 2 else 2))
    for dy in range(-4, 5):
        a.put(34, RCY + dy, "red", 3 if abs(dy) < 4 else 2)               # the dark inside, seen at the rim
    a.put(31, RCY - 2, "white", 0), a.put(32, RCY - 2, "white", 0)
    return a.render()


def arrow_portal(f):
    """Portal: a shaft of sea-green light with a little turning ring for a head. Where it hits, the pointer drops through
    a hole and comes out somewhere else."""
    tones = ("ffffff", "c9fff4", "4fe0c8", "1b8f8a")
    ring = [(3, 0), (3, 1), (2, 2), (1, 3), (0, 3), (-1, 3), (-2, 2), (-3, 1), (-3, 0), (-3, -1), (-2, -2), (-1, -3), (0, -3), (1, -3), (2, -2), (3, -1)]

    def head(g, f):
        cx = TIP - 4
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if abs(dx) + abs(dy) < 4:
                    g.put(cx + dx, CY + dy, "10343a")                       # the hole
        for i, (dx, dy) in enumerate(ring):
            k = (i - f * 5) % len(ring)
            g.put(cx + dx, CY + dy, "ffffff" if k < 2 else ("ffb347" if k < 8 else tones[2]))    # half amber, half green, turning
        g.put(cx, CY, tones[1])
    return glow_arrow(f, tones, "0f5a5c", head)


def arrow_firework(f=0):
    """Firework: a rocket on a stick. Red paper tube with white bands, a yellow cone, a fuse that spits sparks."""
    a = Art(RW, RH)
    for x in range(2, 24):
        a.put(x, RCY + 1, "leather", 0 if x % 7 else 1)                    # the stick, tied under the tube
    for x in range(20, 31):
        for dy in range(-2, 1):
            band = x in (22, 23, 27)
            a.put(x, RCY + dy, "white" if band else "red", (0 if dy < -1 else 1) if band else (0 if dy < -1 else (1 if dy < 0 else 2)))
    for i, hh in enumerate((0, 1, 1, 2)):                                  # the cone
        x = 34 - i
        for dy in range(-hh, hh + 1):
            a.put(x, RCY - 1 + dy, "cord", 0 if dy < 0 else (1 if dy == 0 else 2))
    a.put(19, RCY - 1, "bone", 1), a.put(18, RCY - 1, "bone", 2)           # the fuse
    for x, dy, m, t in (((17, -1, "white", 0), (16, -2, "cord", 0), (15, 0, "cord", 1), (14, -1, "red", 0)) if f % 2 == 0
                        else ((17, -2, "cord", 0), (16, -1, "white", 0), (15, -3, "red", 0), (13, -1, "cord", 1))):
        a.put(x, RCY + dy, m, t)                                           # sparks
    return a.render()


def arrow_coin(f=0):
    """Coin: one of her gold Drack coins (lily_drack's small one) turns on the end of the shaft like a propeller; mustard feathers.
    A hit shakes a good handful of coins out of the pointer."""
    import lily_drack
    a = Art(RW, RH)
    for x in range(3, 26):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for x in (24, 25):
        a.put(x, RCY, "bronze", 0)
    for k, (x0, x1) in enumerate(((4, 11), (3, 9), (2, 6)), start=1):
        for x in range(x0, x1 + 1):
            split = (x + k) % 3 == 0
            a.put(x, RCY - k, "cord", 2 if split else 0)
            a.put(x, RCY + k, "cord", 3 if split else 1)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    px = a.render()
    face = np.array(lily_drack.small_coins("gold")[(0, 1, 2, 3, 2, 1)[f % 6]]).transpose(1, 0, 2)      # turned: it spins about the shaft
    spot = px[RCY - 4:RCY + 5, 26:35]
    spot[face[..., 3] > 0] = face[face[..., 3] > 0]
    return px


def arrow_note(f=0):
    """Note: the plain arrow with a slip of paper rolled round its shaft and tied with a red ribbon. She has written something."""
    a = Art(RW, RH)
    for x in range(3, 29):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for x in (26, 27):
        a.put(x, RCY, "bronze", 0)
    for i, hh in enumerate((0, 1, 1, 2, 2, 3)):
        x = RW - 2 - i
        for dy in range(-hh, hh + 1):
            if i == 5 and abs(dy) < 2:
                continue
            a.put(x, RCY + dy, "steel", 0 if dy < 0 else (1 if dy == 0 else 2))
    for k, (x0, x1) in enumerate(((4, 9), (3, 7)), start=1):
        for x in range(x0, x1 + 1):
            a.put(x, RCY - k, "teal", 0 if (x + k) % 3 else 2), a.put(x, RCY + k, "teal", 1 if (x + k) % 3 else 3)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    for x in range(13, 22):                                                # the rolled slip
        for dy in range(-2, 3):
            a.put(x, RCY + dy, "white", 0 if dy < 1 else 1)
    for dy in range(-2, 3):
        a.put(17, RCY + dy, "red", 0 if dy < 0 else 1)                     # ribbon
    a.put(16, RCY + 3, "red", 1), a.put(18, RCY + 3, "red", 2), a.put(22, RCY + 2, "white", 1), a.put(22, RCY + 3, "white", 1)
    return a.render()


GEM_SEAT = 22            # the column of the shaft picture where the strapped-on thing's back edge goes
GEM_LEN = 38.0           # the longest such an arrow gets (a 17 px find on the seat): the rig leaves room for it


def arrow_gemshaft(f=0):
    """The shaft of a gem-tipped arrow, with no head: mustard feathers, a bone nock, and a little brass cup at the front.
    The game straps one of her finds into the cup (its own sprite, turned to point forward) and ties it with gem_strap."""
    a = Art(RW, RH)
    for x in range(3, GEM_SEAT + 3):
        a.put(x, RCY, "leather", 0 if x % 7 else 1)
    for k, (x0, x1) in enumerate(((4, 11), (3, 9), (2, 6)), start=1):
        for x in range(x0, x1 + 1):
            split = (x + k) % 3 == 0
            a.put(x, RCY - k, "cord", 2 if split else 0)
            a.put(x, RCY + k, "cord", 3 if split else 1)
    a.put(1, RCY, "bone", 0), a.put(2, RCY, "bone", 1)
    for x, hh in ((GEM_SEAT - 2, 1), (GEM_SEAT - 1, 2), (GEM_SEAT, 3), (GEM_SEAT + 1, 3)):      # the cup, opening forward
        for dy in range(-hh, hh + 1):
            if x > GEM_SEAT - 1 and abs(dy) < hh:
                continue
            a.put(x, RCY + dy, "bronze", 0 if dy < 0 else (1 if dy == 0 else 2))
    return a.render()


def gem_strap():
    """The cord that ties the find into the cup: two thin lashings crossing over the find's back end, each with a dark edge.
    The game only keeps the pixels that lie on the find or the shaft, so it follows any shape; the find shows between them."""
    px = np.zeros((19, 7, 4), np.uint8)
    light, dark = (*rgb("e0a93b"), 255), (*rgb("6e4a14"), 255)
    for y in range(1, 18):
        for x in (round((y - 1) * 4 / 16), 4 - round((y - 1) * 4 / 16)):
            px[y, x + 1] = dark
    for y in range(1, 18):
        for x in (round((y - 1) * 4 / 16), 4 - round((y - 1) * 4 / 16)):
            px[y, x] = light
    return px


PLAIN_NOCK, PLAIN_LEN = (1.5, RCY + 0.5), 33.0           # arrows on the plain canvas: where the string holds them, and from there to the tip
GLOW_NOCK, GLOW_LEN = (7.5, CY + 0.5), 39.0              # the same for the glowing ones

# id -> (frames, nock, length). The ids are the ones in assets/data/arrows.json; the game shows the first frame on the string.
KINDS = {
    "plain": (lambda: [regular_arrow("red")], PLAIN_NOCK, PLAIN_LEN),
    "magic": (lambda: [arrow_arcane(f) for f in range(FRAMES)], GLOW_NOCK, GLOW_LEN),
    "bouncy": (lambda: [arrow_bouncy()], PLAIN_NOCK, PLAIN_LEN),
    "corkscrew": (lambda: [arrow_crooked()], PLAIN_NOCK, PLAIN_LEN),
    "heart": (lambda: [arrow_heart(f) for f in range(FRAMES)], GLOW_NOCK, GLOW_LEN),
    "frost": (lambda: [arrow_frost(f) for f in range(FRAMES)], GLOW_NOCK, GLOW_LEN),
    "split": (lambda: [arrow_bundle()], PLAIN_NOCK, PLAIN_LEN),
    "splinter": (lambda: [arrow_splinter()], PLAIN_NOCK, PLAIN_LEN),      # what the split arrow comes apart into (not a kind of its own)
    "boomerang": (lambda: [arrow_boomerang()], PLAIN_NOCK, PLAIN_LEN),
    "sticky": (lambda: [arrow_sticky()], PLAIN_NOCK, PLAIN_LEN),
    "sucker": (lambda: [arrow_sucker()], PLAIN_NOCK, PLAIN_LEN),
    "portal": (lambda: [arrow_portal(f) for f in range(FRAMES)], GLOW_NOCK, GLOW_LEN),
    "firework": (lambda: [arrow_firework(f) for f in range(2)], PLAIN_NOCK, PLAIN_LEN),
    "note": (lambda: [arrow_note()], PLAIN_NOCK, PLAIN_LEN),
    "coin": (lambda: [arrow_coin(f) for f in range(6)], PLAIN_NOCK, PLAIN_LEN),
}
KINDS["gemshaft"] = (lambda: [arrow_gemshaft()], PLAIN_NOCK, GEM_LEN)


def kinds_sheet(path):
    """Every kind of arrow: big on dark, on a light window, and at the game's size (2)."""
    dark, light = "3b4354", "f2f2f2"
    rows = []
    for name, (frames, _, _) in KINDS.items():
        fr = frames()
        rows.append([(name, on(dark, fr[0], 6, 1)), ("on a light window", on(light, fr[0], 6, 1)),
                     ("game size", on(dark, fr[0], 2, 2)), ("", on(light, fr[-1], 2, 2))])
    gap, label = 24, 18
    width = max(sum(p.shape[1] + gap for _, p in r) for r in rows) + gap
    height = sum(max(p.shape[0] for _, p in r) + label + gap for r in rows) + gap
    im = Image.new("RGBA", (width, height), (*rgb("2a303d"), 255))
    d = ImageDraw.Draw(im)
    y = gap
    for r in rows:
        x = gap
        for text, p in r:
            d.text((x, y), text, fill=(236, 226, 207, 255))
            im.paste(Image.fromarray(p, "RGBA"), (x, y + label))
            x += p.shape[1] + gap
        y += max(p.shape[0] for _, p in r) + label + gap
    im.save(path)


# ---- the sheet ----------------------------------------------------------------------------------------------------------------

def on(bg, px, k, pad=3):
    """The picture k times bigger, blended onto a plain tile (so the glow shows what it does on dark and on light)."""
    src = big(px, k).astype(float)
    tile = np.zeros((src.shape[0] + 2 * pad * k, src.shape[1] + 2 * pad * k, 4), dtype=float)
    tile[...] = (*rgb(bg), 255)
    a = src[..., 3:4] / 255.0
    sub = tile[pad * k:pad * k + src.shape[0], pad * k:pad * k + src.shape[1]]
    sub[..., :3] = sub[..., :3] * (1 - a) + src[..., :3] * a
    return tile.astype(np.uint8)


def sheet(path):
    dark, light = "3b4354", "f2f2f2"
    import lily_bow as lb
    now, (ngx, ngy) = lb.bow_part()
    cells = [("now", on(dark, strung(now, ngx, ngy, "ece2cf"), 6))]
    held = [("now, in her hand", on(dark, in_hand(strung(now, ngx, ngy, "ece2cf"), ngx, ngy), 4, 1))]
    for name, (half, bulge) in LENGTHS.items():
        px, gx, gy = horn_bow(half, bulge)
        b = strung(px, gx, gy, "ece2cf", half)
        cells.append((name, on(dark, b, 6)))
        held.append((name[3:] + ", in her hand", on(dark, in_hand(b, gx, gy), 4, 1)))
    rows = [cells, held]
    cur = np.asarray(lb.make_arrow())
    rows.append([("regular arrow now", on(dark, cur, 6)), ("on a light window", on(light, cur, 6)),
                 ("at the game's size", on(dark, cur, 3)), ("", on(light, cur, 3))])
    for name, mat in FEATHERS.items():
        r = regular_arrow(mat)
        rows.append([(name, on(dark, r, 6, 2)), ("on a light window", on(light, r, 6, 2)),
                     ("at the game's size", on(dark, r, 3, 2)), ("", on(light, r, 3, 2))])
    fr = [arrow_arcane(f) for f in range(FRAMES)]
    rows.append([("magic arrow: 3 Arcane (chosen), for size", on(dark, fr[0], 6, 1)), ("", on(light, fr[0], 6, 1)),
                 ("at the game's size", on(dark, fr[1], 3, 1))])
    gap, label = 28, 18
    width = max(sum(p.shape[1] + gap for _, p in r) for r in rows) + gap
    height = sum(max(p.shape[0] for _, p in r) + label + gap for r in rows) + gap
    im = Image.new("RGBA", (width, height), (*rgb("2a303d"), 255))
    d = ImageDraw.Draw(im)
    y = gap
    for r in rows:
        x = gap
        for text, p in r:
            d.text((x, y), text, fill=(236, 226, 207, 255))
            im.paste(Image.fromarray(p, "RGBA"), (x, y + label))
            x += p.shape[1] + gap
        y += max(p.shape[0] for _, p in r) + label + gap
    im.save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    sheet(os.path.join(out, "sheet2.png"))
    print("wrote", os.path.join(out, "sheet2.png"))
    kinds_sheet(os.path.join(out, "arrows.png"))
    print("wrote", os.path.join(out, "arrows.png"))
