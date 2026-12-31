"""Baby dinosaurs out of a meteor's egg (Design/meteors.md, 'Ideas'; a review sheet, nothing in the game).
Usage: python -I lily_dinos.py <out_dir>     -> dinos.png
All look left and stand on row BASE of a 56 x 46 canvas. Babies: a big round head, a short snout, low-set eyes, stubby limbs.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lily_relief import Relief, noise, ramp
from lily_leathery import save
from lily_meteor_ideas import SPRITES, fluff, game, oval, t6

W, H, BASE = 56, 46, 44

ramp("rex2", "1a3018", "2f5a26", "4a8232", "6ca83e", "94c850", "bce074", "e6f6b0")
ramp("rexmark", "1a3018", "1f401a", "2c5822", "40742c", "5c923a", "7cae4c", "a4cc70")
ramp("rexbelly", "4c4020", "a08c50", "ccb878", "e8d89c", "f6ecbc", "fcf8dc", "ffffff")
ramp("neck", "142c48", "24507c", "3874a8", "549ccc", "80c0e4", "b0def4", "e4f8ff")
ramp("necksp", "142c48", "1e4068", "2c5c8c", "4480b0", "649fcc", "8cc0e0", "bce0f0")
ramp("cera", "3c1c38", "74386c", "a05690", "c67cb0", "e2a4cc", "f4c8e2", "ffecf8")
ramp("frill2", "5c2418", "a04c28", "d07838", "f0a04c", "fcc474", "ffe0a4", "fff6dc")
ramp("wing", "4a1c14", "8c3a22", "bc5a30", "de8044", "f2a868", "fcd098", "fff0d0")
ramp("web", "3c1830", "6c2c4c", "944464", "b8647c", "d48c98", "ecb8b8", "fce4dc")
ramp("plate", "143430", "1f5c54", "2e8074", "48a494", "74c8b4", "a8e4d0", "dcfaf0")
ramp("plates", "5c1c1c", "9c3830", "cc5c40", "ec8850", "fcb070", "ffd49c", "fff0d4")
ramp("downy", "40281c", "7c5434", "a8784c", "ce9e68", "e8c48c", "f8e2b4", "fff8e0")
ramp("quills", "14304c", "1f5480", "2c7cb0", "44a4d4", "78c8ec", "b0e4f8", "e4f8ff")
ramp("claw", "5a4a3a", "a08c74", "ccb89c", "e8dabc", "f8f0dc", "ffffff", "ffffff")
ramp("ink", "120c14", "241a28", "34283a", "4a3c50", "685870", "8c7c94", "c0b4c8")
ramp("blush", "8c3040", "c05060", "e07880", "f49898", "fcb4b0", "ffd0c8", "fff0ec")
ramp("leafy", "123c14", "1f5c1c", "307c28", "4ca038", "78c454", "ace080", "e0f8bc")
for _name, _light in (("amber", "f0a428"), ("grass", "78cc3c"), ("sky", "4cb8f0"), ("rose", "e870a8"), ("sea", "3cd0b0")):
    ramp("iris" + _name, "120c14", _light, _light, _light, _light, _light, "ffffff")

EYE = [".###.",
       "#oo##",
       "#oo##",
       "#####",
       "#ii##",
       "#iio#",
       ".###."]


class Pose:
    """How it stands at the moment. step: where in its stride (0..1), None = standing; up: the body, down is positive; head: (x, y) on top of
    that; tail: its tip, down is positive; shut: eyes; air: feet off the ground, tucked; mouth: open to chirp."""

    def __init__(self, step=None, up=0, head=(0, 0), tail=0.0, shut=False, air=False, mouth=False, stride=4.0):
        self.step, self.up, self.head, self.tail, self.shut, self.air, self.mouth, self.stride = step, up, head, tail, shut, air, mouth, stride


STANCE = 0.6


def walking(t, stride=4.0, quad=True):
    """The pose at t (0..1) of the walk: two small bobs a stride, the head a little behind the body, the tail swinging once."""
    return Pose(t % 1, int(round(0.6 - 0.9 * np.cos(4 * np.pi * (t - 0.05)))), (0, int(round(0.7 * np.sin(4 * np.pi * (t - 0.18))))), 1.8 * np.sin(2 * np.pi * t), stride=stride)


class Baby(Relief):
    """Drawn part by part; shift() moves whatever comes next, its light and pattern with it."""

    def __init__(self, pose):
        super().__init__(W, H)
        self.p, self.off = pose, (0, 0)

    def shift(self, dx, dy):
        self.xx += self.off[0] - dx
        self.yy += self.off[1] - dy
        self.off = (dx, dy)

    def body(self):
        self.shift(0, self.p.up)

    def head(self):
        self.shift(self.p.head[0], self.p.up + self.p.head[1])

    def feet(self):
        self.shift(0, 0)

    def moved(self, pts):
        return [(x + self.off[0], y + self.off[1]) for x, y in pts]

    def dot(self, mat, tone, *pts):
        super().dot(mat, tone, *self.moved(pts))

    def stroke(self, pts, mat, tone):
        super().stroke(self.moved(pts), mat, tone)

    def poly(self, pts):
        return super().poly(self.moved(pts))

    def foot(self, k):
        """Where the foot of the leg k strides on is, from where it stands."""
        if self.p.air:
            return 1.5 if k < 0.5 else -0.5, -2.0
        if self.p.step is None:
            return 0.0, 0.0
        t, a = (self.p.step + k) % 1, self.p.stride
        if t < STANCE:
            return -a + 2 * a * t / STANCE, 0.0
        q = (t - STANCE) / (1 - STANCE)
        return a - 2 * a * (q * q * (3 - 2 * q)), -3.2 * np.sin(np.pi * q)


def bird(r, mat, hip, knee, ankle, toe, k, **kw):
    fx, fy = r.foot(k)
    u = r.p.up
    r.feet()
    r.tube([[(hip[0], hip[1] + u, hip[2]), (knee[0] + fx * 0.45, knee[1] + u * 0.6 + fy * 0.6, knee[2]), (ankle[0] + fx, ankle[1] + fy, ankle[2])],
            [(ankle[0] + fx, ankle[1] + 0.6 + fy, ankle[2]), (toe[0] + fx, toe[1] + fy, toe[2])]], mat, **kw)


def eye(r, x, y, iris, shut=False):
    """Seven rows tall, low on the head: that is what makes it a baby. (x, y) = its top left."""
    if shut:
        r.dot("ink", 0, (x, y + 3), (x + 1, y + 4), (x + 2, y + 4), (x + 3, y + 4), (x + 4, y + 3))
        return
    for j, row in enumerate(EYE):
        for i, c in enumerate(row):
            if c != ".":
                r.dot(*{"#": ("ink", 0), "o": ("claw", 6), "i": ("iris" + iris, 3)}[c], (x + i, y + j))


def blush(r, x, y):
    r.dot("blush", 3, (x, y), (x + 1, y), (x + 2, y))


def toes(r, x, k, n=3, y=BASE - 1):
    fx, fy = r.foot(k)
    r.feet()
    r.dot("claw", 4, *[(int(round(x + fx)) + 2 * q, int(round(y + fy))) for q in range(n)])


def leg(r, mat, x, top, k, thick=3.4, foot=3.0, reach=2.2, **kw):
    """A stub with a round foot that points left. k: how far ahead in the stride it is."""
    fx, fy = r.foot(k)
    r.feet()
    r.tube([[(x, top + r.p.up, thick), (x + 0.4 + fx * 0.8, BASE - 3.6 + fy, thick * 0.78)], [(x + 0.4 + fx, BASE - 2.6 + fy, foot * 0.8), (x - reach + fx, BASE - 2.2 + fy, foot * 0.72)]], mat, **kw)


def rex(p=Pose()):
    r, w = Baby(p), p.tail
    leg(r, "rexmark", 32, 35, 0.5, 3.6)
    r.body()
    m = r.tube([[(25, 27, 6.4), (28, 33, 8.0)], [(31, 34, 6.6), (39, 36 + w * 0.2, 3.6), (45, 32.5 + w * 0.6, 2.2), (48, 28 + w, 0.9)]], "rex2")
    r.swap(m & (r.xx < 25 + (r.yy - 30) * 0.25) & (r.yy > 24), "rex2", "rexbelly")
    r.swap(m & (r.xx > 29) & (np.sin((r.xx + r.yy * 0.4) * 0.92) > 0.5) & (r.yy < 35), "rex2", "rexmark")
    r.head()
    h = r.tube([[(24, 14.5, 11.4)], [(20, 18, 8.0), (13.5, 20, 5.4)]], "rex2")
    r.swap(h & (r.yy > 22.4) & (r.xx < 27), "rex2", "rexbelly")
    r.swap(h & (r.yy < 9.2) & (np.sin(r.xx * 1.05) > 0.35) & (r.xx > 21), "rex2", "rexmark")
    r.stroke([(9, 22), (12, 23), (17, 23), (21, 21)], "rex2", 0)
    leg(r, "rex2", 26, 35.5, 0.0, 4.4, 3.2, 3.0, shadow=2)
    r.body()
    r.tube([(22.5, 28.4, 1.9), (18.6, 30.4, 1.5), (17.2, 29, 0.9)], "rex2")
    r.tidy()
    r.head()
    r.dot("claw", 6, (12, 24), (17, 24)), r.dot("rex2", 0, (10, 17))
    toes(r, 21, 0.0), r.head()
    eye(r, 18, 11, "amber", p.shut), blush(r, 22, 20)
    return r.ground(BASE)


def longneck(p=Pose()):
    r, w = Baby(p), p.tail
    for x, k in ((28, 0.5), (39, 0.05)):
        leg(r, "necksp", x, 36, k, 3.2, 2.8, 0.8)
    r.body()
    m = r.tube([[(20 + p.head[0], 13 + p.head[1], 3.9), (21, 22, 3.8), (26, 31, 6.8), (35, 33, 7.0)], [(38, 33, 5.4), (45, 36 + w * 0.4, 2.8), (51, 33 + w, 1.0)]], "neck")
    r.swap(m & (r.xx < 19.8 + (r.yy - 21) * 0.5) & (r.yy > 15) & (r.xx < 27), "neck", "rexbelly")
    for x, y, s in ((30, 27.6, 2.0), (35.5, 28, 2.4), (41, 30, 1.8), (32.6, 30.6, 1.3), (37.6, 32, 1.4), (25, 24, 1.2)):
        r.swap(m & (oval(r, x, y, s, s * 0.8) < 1), "neck", "necksp")
    r.head()
    h = r.tube([[(20, 9.6, 8.0)], [(16, 12, 5.8), (11, 13.4, 4.0)]], "neck")
    r.stroke([(8, 16), (12, 17), (16, 16)], "neck", 0)
    for x, k in ((25, 0.0), (36, 0.55)):
        leg(r, "neck", x, 36.4, k, 3.9, 3.2, 0.8, shadow=2)
    r.head()
    r.stroke([(12, 17), (8, 19)], "leafy", 1)                                                       # a sprig it is chewing
    r.tube([(9, 18.6, 0.8), (6.4, 20.4, 1.6), (5.4, 23.4, 0.6)], "leafy"), r.tube([(8, 18, 0.7), (4.6, 17.4, 1.4), (2, 18.8, 0.5)], "leafy")
    r.tidy()
    toes(r, 22, 0.0), toes(r, 33, 0.55), r.head(), r.dot("neck", 0, (8, 11))
    eye(r, 15, 6, "sky", p.shut), blush(r, 19, 14)
    return r.ground(BASE)


def threehorn(p=Pose()):
    r, w = Baby(p), p.tail
    for x, k in ((31, 0.5), (42, 0.05)):
        leg(r, "cera", x, 36, k, 3.2, 2.8, 0.8, lift=-0.24)
    r.body()
    m = r.tube([[(31, 31, 7.6), (39, 32, 7.4)], [(43, 33, 4.6), (49, 36 + w * 0.5, 2.2), (52.6, 34.6 + w, 0.9)]], "cera")
    for x, y in ((37, 26), (42, 28), (39.6, 31.6), (45, 32)):
        r.swap(m & (oval(r, x, y, 1.7, 1.4) < 1), "cera", "frill2")
    r.head()
    a = np.arctan2(r.yy - 17, r.xx - 28)
    d = np.hypot((r.xx - 28) / 11.4, (r.yy - 16) / 13.2) / (1 + 0.075 * np.cos(9 * a))
    v = 0.74 - 0.24 * d - (r.yy - 16) * 0.012 - (r.xx - 28) * 0.008
    r.lay(d < 1, "cera", t6(v))
    r.lay(d < 0.74, "frill2", t6(v - 0.05 + 0.09 * np.cos(9 * a)), line=False, shadow=0)
    r.tube([(28.4, 11, 1.7), (27.4, 6.4, 1.2), (25.4, 3.4, 0.5)], "claw", lift=-0.08)
    h = r.tube([[(21, 20.4, 9.4)], [(16, 23.6, 6.4), (11, 25.4, 4.2)]], "cera")
    r.swap(h & (r.xx < 11) & (r.yy > 21), "cera", "claw")
    r.stroke([(9, 27), (13, 28), (18, 26)], "cera", 0)
    r.tube([(20.4, 11.6, 1.8), (18.6, 7, 1.3), (15.8, 4.2, 0.5)], "claw")
    r.tube([(11.6, 20.6, 1.6), (9.8, 17.4, 0.6)], "claw")
    for x, k in ((28, 0.0), (39, 0.55)):
        leg(r, "cera", x, 36.4, k, 3.9, 3.2, 0.8, shadow=2)
    r.tidy()
    toes(r, 25, 0.0), toes(r, 36, 0.55), r.head()
    eye(r, 15, 16, "sea", p.shut), blush(r, 20, 25)
    return r.ground(BASE)


def raptor(p=Pose()):
    r, w = Baby(p), p.tail
    bird(r, "downy", (33, 34, 3.2), (36, 38, 1.8), (34, 41.4, 1.4), (30, 42.2, 1.2), 0.5, lift=-0.2)
    r.body()
    for q, (x, y) in enumerate(((50, 21), (52.4, 25.6), (51, 30))):                                # the fan at the end of its tail
        r.tube([(43, 30 + w * 0.3, 1.3), (47, 27.4 + q * 1.6 + w * 0.6, 1.8), (x, y + w, 1.1)], "quills", lift=-0.05 * q)
    r.tube([(34, 31, 4.6), (40, 31, 2.8), (45, 29.4 + w * 0.4, 1.7)], "downy")
    fluff(r, [[(25, 26, 5.0), (28, 31, 7.0)]], "downy", 2)
    r.head()
    for q in range(3):
        r.tube([(22 + q * 2.4, 5.4 - q * 0.2, 1.1), (25 + q * 3.2, 2.0 + q * 1.4, 1.4), (28.6 + q * 3.0, 1.8 + q * 2.6, 0.6)], "quills")
    fluff(r, [[(22, 14, 9.2)]], "downy", 5, 0.9)
    r.tube([(18, 17, 6.2), (12, 19, 3.8), (9.6, 19.6, 2.6)], "downy", shadow=0, inner=4)
    r.stroke([(8, 21), (12, 22), (17, 21)], "downy", 0)
    bird(r, "downy", (28, 36, 4.0), (29.6, 38.6, 2.0), (26, 41.4, 1.5), (21, 42.2, 1.3), 0.0, shadow=2)
    r.body()
    for q in range(3):                                                                             # a wing far too small to fly with
        r.tube([(26, 28.4, 1.7), (30.6, 31 + q * 1.1, 1.7), (35 - q * 1.7, 31.4 + q * 2.0, 0.8)], "quills", lift=0.06 - 0.06 * q)
    r.tube([(24.6, 27.4, 2.6), (27.6, 28.8, 2.2)], "downy")
    r.tidy()
    toes(r, 20, 0.0), r.head(), r.dot("downy", 0, (9, 17))
    eye(r, 16, 11, "amber", p.shut), blush(r, 20, 20)
    return r.ground(BASE)


def flyer(p=Pose()):
    r, w = Baby(p), p.tail
    def wing(s, lift):
        """Folded: the arm up to a knuckle, the skin hanging from it."""
        x = 27 + s
        r.lay(r.poly([(x, 25), (x + 11, 19), (x + 17, 26), (x + 15, 34), (x + 10, 31.5), (x + 7, 37), (x + 2, 34)]), "web", t6(0.72 + lift - (r.yy - 20) * 0.022 + 0.10 * np.sin((r.xx - r.yy * 0.4) * 0.9)))
        r.tube([(x, 26, 2.0), (x + 6, 23, 1.7), (x + 11, 19.4, 1.7), (x + 14.4, 23, 1.2), (x + 17, 28, 0.7)], "wing", lift=lift)
        r.dot("claw", 4, (x + 11, 16), (x + 10, 16))
    r.body(), wing(3, -0.22)
    for x, k in ((28, 0.5), (23, 0.0)):
        bird(r, "frill2", (x, 36, 2.0), (x, 38.6, 1.5), (x, 41, 1.3), (x - 3.4, 42.2, 1.1), k, lift=-0.2 if k else 0)
    r.body()
    r.tube([(24, 26, 5.0), (26, 32, 6.6), (30, 35.6, 2.6)], "wing")
    m = r.tube([(22.6, 28, 3.6), (23.6, 33, 4.4)], "rexbelly", line=False, shadow=0, lift=-0.06)
    r.head()
    r.tube([(26, 9, 4.6), (32, 5.6, 3.0), (37.6, 4.4, 1.0)], "frill2")                             # its crest, swept back
    r.tube([(21.4, 14.6, 8.8)], "wing")
    r.tube([(16, 17.6, 4.4), (9, 19.6, 2.8), (3.6, 21.2, 1.0)], "frill2", shadow=0, inner=4)
    r.stroke([(4, 22), (10, 21), (16, 20)], "frill2", 0)
    r.shift(0, p.up + int(round(w / 2))), wing(-2, 0.04)
    r.tidy()
    toes(r, 19, 0.0, 2), r.head(), r.dot("frill2", 0, (10, 18))
    eye(r, 16, 11, "grass", p.shut), blush(r, 21, 20)
    return r.ground(BASE)


def plated(p=Pose()):
    r, w = Baby(p), p.tail
    for x, k in ((27, 0.5), (38, 0.05)):
        leg(r, "plate", x, 36.6, k, 3.2, 2.8, 0.8, lift=-0.22)
    r.body()
    def plates(row, lift):
        for x, y, s, lean in row:
            r.lay(r.poly([(x - s * 0.35, y), (x - s * 0.72, y - s * 0.95), (x + lean, y - s * 2.3), (x + s * 0.8, y - s * 0.95), (x + s * 0.45, y)]), "plates",
                  t6(0.78 + lift - (y - r.yy) * -0.03 - (r.xx - x) * 0.055))
    plates(((25.4, 24, 3.2, 0.4), (32.2, 22.4, 4.0, 0.8), (39, 25, 3.2, 1.4)), -0.26)
    for x, y in ((50.4, 26.4), (53.6, 29)):
        r.tube([(48.6, 32.4 + w * 0.8, 1.2), (x, y + w, 0.5)], "claw")
    m = r.tube([[(24, 30, 5.6), (31, 29.6, 8.2), (36, 31.4, 7.2)], [(39, 33, 4.8), (45, 34.6 + w * 0.4, 2.6), (50, 32 + w, 1.4)]], "plate")
    r.swap(m & (r.yy > 34.6), "plate", "rexbelly")
    for x, y, s in ((31, 28, 1.5), (36, 30, 1.7), (28, 31.4, 1.2), (41, 32.4, 1.2)):
        r.swap(m & (oval(r, x, y, s, s * 0.8) < 1), "plate", "plates")
    plates(((22, 25.4, 2.8, -0.2), (28.6, 22.8, 4.4, 0.4), (35.6, 23.8, 4.2, 1.2), (41.6, 29, 2.6, 1.4)), 0.0)
    r.head()
    r.tube([[(17, 22.6, 8.6)], [(12.6, 25.4, 5.8), (8.6, 26.8, 3.8)]], "plate")
    r.stroke([(6, 29), (10, 30), (14, 28)], "plate", 0)
    for x, k in ((24, 0.0), (35, 0.55)):
        leg(r, "plate", x, 37, k, 3.8, 3.2, 0.8, shadow=2)
    r.tidy()
    toes(r, 21, 0.0), toes(r, 32, 0.55), r.head(), r.dot("plate", 0, (6, 25))
    eye(r, 12, 18, "rose", p.shut), blush(r, 16, 27)
    return r.ground(BASE)


BABIES = [("A  tiny arms", rex, "rex2"), ("B  long neck", longneck, "neck"), ("C  three horns", threehorn, "cera"), ("D  downy raptor", raptor, "quills"),
          ("E  little flyer", flyer, "wing"), ("F  plates and spikes", plated, "plate")]


ramp("shell", "5c4838", "9c8468", "c4ac8c", "e0ccac", "f2e4c8", "fcf6e4", "ffffff")
ramp("ember", "300c08", "7c2010", "c44418", "f07c28", "fcb848", "fce48c", "fffbe0")
EW, EH, EB = 44, 48, 44


def shell_form(r, mat="shell", keep=None, seed=3):
    rows = [(EW / 2, EB - 25, 7.6), (EW / 2, EB - 19, 11.4), (EW / 2, EB - 13.4, 13.4)]
    probe = Relief(r.w, r.h)
    m = probe.tube(rows, mat, lambda t, u, x, y: (noise(x / 2, y / 2, seed) - 0.5) * 0.08, gain=0.95)
    keep = m if keep is None else m & keep
    r.lay(keep, mat, probe.tone)
    return keep


def spots(r, m, colour):
    for x, y, s in ((15, 22, 2.6), (26, 17, 2.0), (22, 27, 3.2), (31, 26, 2.4), (13, 33, 2.8), (27, 36, 3.4), (18, 38.6, 1.8), (33.4, 34, 1.6), (20, 14.6, 1.4)):
        r.swap(m & (oval(r, x, y, s, s * 0.86) < 1 + 0.22 * np.sin(5 * np.arctan2(r.yy - y, r.xx - x) + x)), "shell", colour)


def jagged(r, y0):
    x = r.xx.astype(int)
    return y0 + np.abs((x % 7) - 3.2) * 1.5 + (x // 7 % 2) * 1.4


CRACKS = ([(14, 20), (18, 23), (16, 27), (21, 30), (19, 34)], [(18, 23), (24, 21), (28, 24)], [(21, 30), (27, 29), (31, 32)])


def egg(colour, stage=0):
    """0 whole, 1 cracks, 2 two eyes in the dark."""
    r = Relief(EW, EH)
    m = shell_form(r)
    spots(r, m, colour)
    r.tidy()
    if stage == 1:
        for pts in CRACKS:
            r.stroke([(x + 1, y + 1) for x, y in pts], "shell", 6), r.stroke(pts, "shell", 0)
    if stage == 2:
        a = np.arctan2(r.yy - 25, r.xx - 21)
        r.lay(oval(r, 21, 25, 9.6, 6.6) < 1 + 0.13 * np.cos(7 * a + 1), "ink", 1, shadow=0)
        for x in (14, 22):
            r.dot("claw", 6, *[(x + i, 23 + j) for i in range(5) for j in range(5) if not (i in (0, 4) and j in (0, 4))])
            r.dot("ink", 0, *[(x + i, 24 + j) for i in (1, 2) for j in range(3)]), r.dot("claw", 6, (x + 1, 24))
    return r.ground(EB)


def hatched(baby, colour, cap=True, lift=7):
    """The baby looks over the rim of the lower half, some of the shell still on its head."""
    w, h = 60, 62
    out = Image.new("RGBA", (w, h))
    p = np.array(picture(baby()))
    b = h - 4
    p[31:] = 0
    p[24:, EW // 2 + 13:] = 0                                              # (its tail is still in there)
    p[18:, 43:] = 0
    p[28:, :12] = 0
    out.alpha_composite(Image.fromarray(p, "RGBA"), (6, b - 31 - 14 + 2))
    r = Relief(EW, EH)
    m = shell_form(r, keep=r.yy > jagged(r, EB - 17))
    spots(r, m, colour), r.tidy()
    out.alpha_composite(picture(r.ground(EB)), (8, b - EB))
    if cap:
        r = Relief(EW, EH)
        m = shell_form(r, keep=(r.yy < jagged(r, EB - 25)))
        spots(r, m, colour), r.tidy()
        c = picture(r)
        c = c.crop(c.getbbox()).rotate(-14, Image.NEAREST, expand=True)
        out.alpha_composite(c, (22 - (4 if baby is not longneck else 6), max(0, b - 31 - 14 - lift)))
    return out


def stone(stage=0):
    """How it comes down: a rounded lump of burnt rock, the fire still in its cracks; then its top off, and an egg in it."""
    r = Relief(60, 54)
    b = 50
    lump = r.tube([(30, b - 26, 12), (30, b - 14, 18.5)], "ink", lambda t, u, x, y: (noise(x / 3.4, y / 3.0, 9) - 0.5) * 0.7, gain=0.9)
    for pts in ([(16, 24), (22, 28), (20, 35), (27, 40), (24, 47)], [(22, 28), (31, 22), (36, 14)], [(27, 40), (37, 36), (45, 40)], [(31, 22), (41, 27), (47, 25)]):
        r.stroke([(x, y + 1) for x, y in pts], "ember", 2), r.stroke(pts, "ember", 4)
    return r.ground(b)


def cleaned(im):
    return im.crop(im.getbbox())


def lily(name, flip=False):
    im = Image.fromarray(np.ascontiguousarray(game(name)), "RGBA")
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


def heart(im, x, y, c=(236, 84, 110, 255), hi=(255, 178, 186, 255)):
    for j, row in enumerate((".#.#.", "#o###", "#####", ".###.", "..#..")):
        for i, k in enumerate(row):
            if k != ".":
                im.putpixel((x + i, y + j), hi if k == "o" else c)


def story(baby=rex, colour="rex2"):
    """Little scenes, each on its own ground; frame row 121 of her pictures is the ground."""
    G = 128
    crater = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily", "meteor_crater_00.png")).convert("RGBA")
    def ground(w):
        im = Image.new("RGBA", (w, 136), (74, 82, 100, 255))
        ImageDraw.Draw(im).rectangle((0, G + 1, w, 136), fill=(58, 64, 80, 255))
        return im
    def her(im, name, x, y=0, flip=False):
        f = lily(name, flip)
        im.alpha_composite(f, (x - f.width // 2 - (4 if not flip else -4), G - 121 + y)) if G - 121 + y >= 0 else im.alpha_composite(f.crop((0, 121 - G - y, f.width, f.height)), (x - f.width // 2 - 4, 0))
    def put(im, p, x, foot):
        im.alpha_composite(p, (x - p.width // 2, G - foot))
    def flip(p):
        return p.transpose(Image.FLIP_LEFT_RIGHT)
    s = []
    im = ground(150); im.alpha_composite(crater, (100 - 46, G - 57)); put(im, picture(stone()), 100, 49); her(im, "walkp_side_00", 32, flip=True)
    s.append(("1  a round, warm rock", im))
    im = ground(150); im.alpha_composite(crater, (100 - 46, G - 57)); put(im, picture(egg(colour)), 100, EB - 1); her(im, "walkp_side_00", 32, flip=True)
    s.append(("2  cracked: an egg is in it", im))
    im = ground(110); put(im, picture(egg(colour)), 54, EB - 1); her(im, "sitB_00", 58, -35); heart(im, 92, 34), heart(im, 99, 22)
    s.append(("3  she keeps it warm", im))
    im = ground(150); put(im, hatched(baby, colour), 106, 57); her(im, "walkp_side_00", 32, flip=True)
    s.append(("4  hello!", im))
    im = ground(190); her(im, "walk_side_04", 46); put(im, picture(baby()), 118, BASE - 1)
    s.append(("5  it follows her about", im))
    im = ground(170); her(im, "walkp_side_00", 34, flip=True); put(im, picture(baby()), 112, BASE - 1)
    gem = cleaned(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily", "find_ruby_00.png")).convert("RGBA"))
    im.alpha_composite(gem, (84 - gem.width // 2 + 4, G - 22 - gem.height // 2 + 2)); heart(im, 120, 70)
    s.append(("6  and brings her something", im))
    return s


def walks(out, z=4, n=12):
    """All six walking on the spot, the ground passing under them as fast as their feet need it."""
    pics = []
    for k in range(n * 2):
        im = Image.new("RGBA", (3 * 62, 2 * 54), (88, 96, 114, 255))
        d = ImageDraw.Draw(im)
        for q, (_, fn, _) in enumerate(BABIES):
            x, y = 3 + q % 3 * 62, 4 + q // 3 * 54
            im.alpha_composite(picture(fn(walking(k / n))), (x, y))
            d.rectangle((x - 3, y + BASE + 1, x + 58, y + BASE + 2), fill=(58, 64, 80, 255))
            for m in range(-1, 4):
                gx = int(x + m * 26.667 + (k * 13.333 / n) % 26.667)
                if x - 3 <= gx < x + 57:
                    d.rectangle((gx, y + BASE + 1, gx + 2, y + BASE + 1), fill=(120, 130, 152, 255))
        pics.append((im, 50))
    save(pics, os.path.join(out, "dinos_walk.gif"), z)
    s = Image.new("RGB", (4 * 190, 3 * 112))
    for k in range(12):
        s.paste(pics[k][0].convert("RGB"), (k % 4 * 190, k // 4 * 112))
    s.resize((s.width * 2, s.height * 2), 0).save(os.path.join(out, "dinos_walk.png"))


def picture(r):
    return Image.fromarray(np.ascontiguousarray(r.picture()), "RGBA")


def sheet(out):
    try:
        big, small = ImageFont.truetype("arialbd.ttf", 20), ImageFont.truetype("arial.ttf", 15)
    except OSError:
        big = small = ImageFont.load_default()
    wide = 1500
    im = Image.new("RGBA", (wide, 1690), (88, 96, 114, 255))
    d = ImageDraw.Draw(im)
    def title(y, text):
        d.text((14, y), text, font=big, fill=(255, 255, 255))
    title(8, "Baby dinosaurs: which may hatch? (as many as you like)")
    z, y = 5, 34
    for k, (name, fn, _) in enumerate(BABIES):
        x, yy = 14 + k % 3 * 400, y + k // 3 * (H * z + 34)
        p = picture(fn())
        im.alpha_composite(p.resize((W * z, H * z), 0), (x, yy)), im.alpha_composite(p.resize((W * 2, H * 2), 0), (x + W * z - 8, yy + H * z - H * 2))
        d.text((x + 6, yy + H * z), name, font=small, fill=(232, 236, 244))
    f = cleaned(lily("idle_00"))
    im.alpha_composite(f.resize((f.width * 2, f.height * 2), 0), (1310, y + H * z + 34 + H * z - 2 * f.height - 4)), d.text((1310, y + 2 * (H * z + 34) - 34), "her, for size", font=small, fill=(232, 236, 244))
    y = 34 + 2 * (H * z + 34) + 14
    title(y, "Each its own egg"), title(y, " " * 88 + "It hatches")
    for k, (_, fn, colour) in enumerate(BABIES):
        p = picture(egg(colour)).resize((EW * 2, EH * 2), 0)
        im.alpha_composite(p, (10 + k * 76, y + 96))
    for k, p in enumerate((picture(egg("rex2", 1)), picture(egg("rex2", 2)), hatched(rex, "rex2"), hatched(threehorn, "cera", False), hatched(flyer, "wing", False), hatched(raptor, "quills"))):
        im.alpha_composite(p.resize((p.width * 3, p.height * 3), 0), (500 + k * 160, y + 26 + 186 - p.height * 3 + (12 if p.width == 60 else 12)))
    y += 236
    title(y, "How it could go")
    x, yy = 14, y + 30
    for name, p in story():
        if x + p.width * 2 > wide:
            x, yy = 14, yy + 136 * 2 + 32
        im.alpha_composite(p.resize((p.width * 2, p.height * 2), 0), (x, yy)), d.text((x + 4, yy + 274), name, font=small, fill=(232, 236, 244))
        x += p.width * 2 + 14
    im.crop((0, 0, wide, min(im.height, yy + 306))).convert("RGB").save(os.path.join(out, "dinos.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(sys.argv[1]), walks(sys.argv[1])
