"""The twelve animals of the Chinese calendar as plushies: a matched set (all sit, all wear a red ribbon with a gold bell), each with
a silhouette of its own. lily_finds registers them (PLUSH); their small versions for the nap are in lily_nap_plush.py.
Usage: python -I lily_zodiac.py <out.png>      the review sheet (large, at game size, and the small ones)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import lily_hook as lh
import lily_round
from lily_hook import Art

M = lh.MAT
M.update({   # (highlight, base, shade, line)
    "z_rat": ("d3d8e6", "a2a9bf", "747b94", "343a50"), "z_ear": ("ffd0d4", "f0a0ac", "c4707e", "6a303e"),
    "z_ox": ("a87c5e", "76503a", "523426", "261610"), "z_horn": ("fffbe8", "f0dcae", "c4a470", "5e4624"),
    "z_tiger": ("ffc870", "f5962e", "c66a18", "5a2a0a"), "z_white": ("ffffff", "f6efe4", "d0c4b4", "74665a"),
    "z_rabbit": ("fff6ea", "ecd6bc", "c4a684", "6a5038"), "z_drag": ("9ce8b4", "3cb07c", "22785a", "0c3a30"),
    "z_snake": ("d8f08c", "94c848", "5e9230", "26440e"), "z_belly": ("fffbd8", "f8e6a0", "d2b45e", "6e5420"),
    "z_horse": ("d88c58", "ac5c34", "7a3c22", "36180e"), "z_mane": ("6c5248", "3c2c2a", "261a1c", "120a0c"),
    "z_goat": ("ffffff", "f2ece0", "c8beb0", "6c6054"), "z_monkey": ("b88454", "8a5a34", "603a20", "2c180a"),
    "z_face": ("ffe8cc", "f6c89c", "cc9468", "704424"), "z_cock": ("fff0b0", "f2bc4c", "c4842a", "5e3a0e"),
    "z_tail": ("5cc4a8", "1f7c78", "14505a", "08262e"), "z_red": ("ff8a78", "dc3434", "9c1c2a", "4c0a14"),
    "z_dog": ("fffaf0", "f4e6cc", "ccb48e", "6c5434"), "z_patch": ("cc9058", "9c6234", "6e4020", "34190a"),
    "z_pig": ("ffd8dc", "f8a8b4", "d07888", "743444"), "z_gold": ("fff6b0", "fac83c", "c48c1c", "644208"),
    "z_ink": ("5a5468", "2a2430", "1c1822", "0e0a12"),
})
W, C = 25, 12
EYE = 8                                      # the row of the eyes


def both(fn):
    fn(lambda x: x)
    fn(lambda x: 2 * C - x)


def paint(a, t, mat, seam=True):
    """Lays a lit shape (tones, -1 outside) on the toy, with a soft seam where it lies on something."""
    m = np.pad(t >= 0, 1)
    ring = (m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]) & (t < 0)
    for y, x in zip(*ring.nonzero()):
        if seam and a.mat[y, x]:
            a.put(x, y, mat, 3)
    for y, x in zip(*(t >= 0).nonzero()):
        a.put(x, y, mat, int(t[y, x]))


def ball(a, x, y, rx, ry, mat, seam=True, flat=None):
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    u, v = (xx - x) / rx, (yy - y) / ry
    light = -(u * 0.5 + v * 0.86)
    t = np.where(light > 0.5, 0, np.where(light < -0.42, 2, 1)) if flat is None else np.full(u.shape, flat)
    paint(a, np.where(u * u + v * v <= 1.04, t, -1), mat, seam)


def limb(a, pts, mat, seam=True):
    paint(a, lily_round.tones([pts], a.h, a.w), mat, seam)


def dots(a, pts, mat, tone=1):
    for x, y in pts:
        a.put(x, y, mat, tone)


def eyes(a, x=8, y=EYE):
    """Two sewn-on button eyes with a glint, x = the left one's left column."""
    for x0 in (x, 2 * C - x - 1):
        dots(a, [(x0 + i, y + j) for i in (0, 1) for j in (-1, 0, 1)], "z_ink")
        a.put(x0, y - 1, "z_white", 0)


def seat(a, mat, belly=None, feet=None, arms=True):
    """The body they all share: a round tummy, two feet toward us, two little arms."""
    ball(a, C, 18.4, 5.4, 5, mat)
    if belly:
        ball(a, C, 19.2, 3.2, 3.6, belly, seam=False)
    for x in (7.6, 16.4):
        ball(a, x, 22, 2.6, 2, feet or mat)
    if arms:
        both(lambda sx: limb(a, [(sx(7.4), 16, 1.3), (sx(6.4), 18.6, 1.4)], mat))


def ribbon(a, y=15):
    """The red ribbon round the neck and its gold bell."""
    for x in range(8, 17):
        a.put(x, y, "z_red", 0 if x < 11 else 1 if x < 15 else 2)
    dots(a, [(8, y - 1), (16, y - 1)], "z_red", 2)
    dots(a, [(11, y + 1), (12, y + 1), (13, y + 1), (11, y + 2), (12, y + 2), (13, y + 2)], "z_gold", 1)
    dots(a, [(11, y + 1)], "z_gold", 0)
    dots(a, [(13, y + 2)], "z_gold", 2)
    a.put(12, y + 2, "z_gold", 3)


def rat(a):
    limb(a, [(16, 22, 0.9), (21, 22, 0.8), (22.4, 18.5, 0.7), (20.8, 16, 0.5)], "z_ear")
    seat(a, "z_rat", "z_white", "z_ear")
    both(lambda sx: ball(a, sx(5), 4.6, 3.9, 3.9, "z_rat"))
    both(lambda sx: ball(a, sx(5), 5, 2.3, 2.3, "z_ear", seam=False, flat=1))
    ball(a, C, 9, 6.6, 5.6, "z_rat")
    ball(a, C, 12, 3.2, 2.3, "z_white", seam=False)
    eyes(a)
    dots(a, [(11, 10), (12, 10), (13, 10), (12, 11)], "z_ear", 1)
    dots(a, [(12, 13)], "z_white", 3)
    both(lambda sx: dots(a, [(sx(6), 11), (sx(5), 12)], "z_rat", 3))
    ribbon(a)


def ox(a):
    seat(a, "z_ox", "z_belly", "z_mane")
    both(lambda sx: limb(a, [(sx(8), 5, 1.6), (sx(3.6), 4.6, 1.4), (sx(2.6), 1.4, 0.6)], "z_horn"))
    both(lambda sx: limb(a, [(sx(6), 8, 1.2), (sx(2.6), 8.6, 1.3)], "z_ox"))
    ball(a, C, 8.4, 6.2, 6, "z_ox")
    ball(a, C, 3.6, 2.6, 1.7, "z_mane")
    ball(a, C, 12, 5, 2.8, "z_horn")
    eyes(a, 8, 7)
    both(lambda sx: dots(a, [(sx(10), 11)], "z_horn", 3))
    dots(a, [(11, 13), (13, 13), (11, 14), (12, 14), (13, 14)], "z_gold", 1)
    dots(a, [(11, 13)], "z_gold", 0)
    ribbon(a, 16)


def tiger(a):
    limb(a, [(16, 21, 1.3), (21, 21, 1.3), (22, 17, 1.2), (20.6, 14.6, 1.1)], "z_tiger")
    dots(a, [(20, 20), (20, 21), (22, 18), (21, 18), (20, 14), (21, 14)], "z_ink")
    seat(a, "z_tiger", "z_white")
    both(lambda sx: ball(a, sx(5.6), 3.6, 2.6, 2.6, "z_tiger"))
    both(lambda sx: ball(a, sx(5.8), 4, 1.2, 1.2, "z_white", seam=False, flat=1))
    ball(a, C, 8.6, 7.4, 6.2, "z_tiger")
    both(lambda sx: ball(a, sx(9.6), 12, 2.9, 2.3, "z_white", seam=False))
    dots(a, [(11, 3), (12, 3), (13, 3), (12, 4), (11, 5), (12, 5), (13, 5), (12, 6), (11, 7), (12, 7), (13, 7)], "z_ink")      # the mark on its brow
    both(lambda sx: dots(a, [(sx(5), 8), (sx(6), 8), (sx(5), 11), (sx(6), 10), (sx(8), 4), (sx(8), 5)], "z_ink"))
    both(lambda sx: dots(a, [(sx(7), 18), (sx(8), 18), (sx(7), 20)], "z_ink"))
    eyes(a, 8, 8)
    dots(a, [(11, 10), (12, 10), (13, 10), (12, 11)], "z_ear", 2)
    dots(a, [(12, 12), (11, 13), (13, 13)], "z_white", 3)
    ribbon(a)


def rabbit(a):
    ball(a, 18.4, 20, 2.2, 2.2, "z_white")
    seat(a, "z_rabbit", "z_white")
    limb(a, [(9, 6, 1.6), (7.8, 3, 2), (7.4, 1.6, 1.4)], "z_rabbit")
    limb(a, [(8.6, 5, 0.5), (7.7, 2.4, 0.6)], "z_ear", seam=False)
    limb(a, [(15, 5.4, 1.6), (17.6, 2.4, 1.9), (21, 4, 2), (21.8, 8, 1.6)], "z_rabbit")          # one ear flops
    limb(a, [(20.4, 4.4, 0.6), (21.6, 7.6, 0.6)], "z_ear", seam=False)
    ball(a, C, 9.4, 6.4, 5.4, "z_rabbit")
    ball(a, C, 12, 3.4, 2.2, "z_white", seam=False)
    eyes(a, 8, 8)
    dots(a, [(11, 10), (12, 10), (13, 10), (12, 11)], "z_ear", 1)
    dots(a, [(11, 13), (13, 13), (12, 12)], "z_white", 3)
    both(lambda sx: dots(a, [(sx(7), 11), (sx(8), 11)], "z_ear", 0))
    ribbon(a)


def dragon(a):
    limb(a, [(16, 21, 1.6), (21, 21.6, 1.4), (22, 17.6, 1)], "z_drag")
    ball(a, 21.6, 15.4, 1.7, 2.1, "z_red")
    seat(a, "z_drag", "z_belly")
    for y in (18, 20, 22):
        dots(a, [(x, y) for x in range(10, 15)], "z_belly", 2)
    both(lambda sx: limb(a, [(sx(9), 4.6, 0.8), (sx(7.6), 1.6, 0.8), (sx(7), 0.4, 0.5)], "z_gold"))      # antlers
    both(lambda sx: limb(a, [(sx(7.8), 2.6, 0.6), (sx(5), 1.4, 0.5)], "z_gold"))
    both(lambda sx: ball(a, sx(4.6), 7, 2.4, 2, "z_red"))                                       # the mane, in tufts
    both(lambda sx: ball(a, sx(4.4), 10.6, 2.4, 1.9, "z_red"))
    ball(a, C, 8, 6.4, 5.4, "z_drag")
    ball(a, C, 11.8, 5, 2.4, "z_drag")
    ball(a, C, 3.6, 1.8, 1.5, "z_red")
    eyes(a, 8, 7)
    both(lambda sx: dots(a, [(sx(8), 4), (sx(9), 5), (sx(7), 5)], "z_gold", 1))
    both(lambda sx: dots(a, [(sx(10), 11)], "z_drag", 3))
    both(lambda sx: dots(a, [(sx(6), 12), (sx(5), 13), (sx(4), 13), (sx(3), 12)], "z_gold", 1))              # whiskers
    dots(a, [(9, 12), (10, 13), (11, 13), (12, 13), (13, 13), (14, 13), (15, 12)], "z_drag", 3)
    ribbon(a, 16)


def snake(a):
    limb(a, [(18, 21.6, 1.8), (22, 20.4, 1.2), (22.6, 17.4, 0.6)], "z_snake")
    ball(a, C, 21, 9.4, 2.9, "z_snake")
    ball(a, C, 17.6, 7, 2.6, "z_snake")
    for y, xs in ((21, (5, 9, 13, 17)), (17, (7, 11, 15))):                                   # diamonds along the coils
        for x in xs:
            dots(a, [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], "z_belly", 1)
            a.put(x, y, "z_snake", 3)
    limb(a, [(12, 15, 2.6), (12, 11, 2.4)], "z_snake")
    ball(a, C, 7, 6.6, 5.2, "z_snake")
    ball(a, C, 10, 4.6, 2, "z_belly", seam=False)
    eyes(a, 7, 6)
    both(lambda sx: dots(a, [(sx(11), 9)], "z_snake", 3))
    dots(a, [(9, 11), (10, 11), (11, 11), (12, 11), (13, 11), (14, 11), (15, 11)], "z_belly", 3)
    dots(a, [(12, 3), (11, 4), (13, 4), (12, 5)], "z_belly", 1)
    ribbon(a, 15)
    dots(a, [(12, 11), (12, 12), (11, 13), (13, 13)], "z_red", 1)                                # the forked tongue


def horse(a):
    limb(a, [(16, 20, 1.6), (20.4, 18, 1.8), (21.6, 21.6, 1.4)], "z_mane")
    seat(a, "z_horse", None, "z_mane")
    limb(a, [(17, 4, 2.2), (19, 8, 2.1), (18.4, 13, 1.8), (17.6, 15.4, 1)], "z_mane")               # the mane falls down one side
    both(lambda sx: limb(a, [(sx(8.4), 4.4, 1.5), (sx(7.4), 1.2, 0.8)], "z_horse"))
    ball(a, C, 7, 5.4, 5, "z_horse")
    ball(a, C, 11.4, 4.2, 3.6, "z_horse", seam=False)
    ball(a, C, 12.6, 3.8, 2.3, "z_face")
    limb(a, [(12, 1.4, 1.2), (12.6, 3.6, 1.8), (13.6, 5.4, 0.8)], "z_mane")                      # forelock
    dots(a, [(11, 7), (12, 7), (11, 8), (12, 8), (13, 8), (12, 9), (12, 10)], "z_white", 0)
    eyes(a, 8, 6)
    both(lambda sx: dots(a, [(sx(10), 12)], "z_face", 3))
    dots(a, [(11, 14), (12, 14), (13, 14)], "z_face", 3)
    ribbon(a, 16)


def goat(a):
    ball(a, 18, 20.6, 1.7, 1.6, "z_goat")
    seat(a, "z_goat", None, "z_mane")
    both(lambda sx: limb(a, [(sx(9.4), 4, 1.6), (sx(6), 1.8, 1.6), (sx(2.8), 4, 1.4), (sx(3.2), 7, 0.9)], "z_horn"))       # horns, swept back and down
    both(lambda sx: dots(a, [(sx(8), 2), (sx(8), 3), (sx(5), 1), (sx(5), 2), (sx(3), 4), (sx(2), 4)], "z_horn", 2))
    both(lambda sx: limb(a, [(sx(6.6), 8.6, 1.1), (sx(3.6), 10.4, 1.4)], "z_goat"))
    ball(a, C, 7.6, 5.4, 5, "z_goat")
    ball(a, C, 11, 3.8, 2.9, "z_goat", seam=False)
    ball(a, C, 3.6, 2.5, 1.8, "z_goat")
    limb(a, [(12, 14, 1.5), (12, 16.4, 1.1), (12.4, 18.4, 0.5)], "z_horn")
    eyes(a, 8, 7)
    dots(a, [(11, 10), (12, 10), (13, 10), (12, 11)], "z_ear", 1)
    dots(a, [(12, 12), (11, 13), (13, 13)], "z_goat", 3)
    dots(a, [(8, 15), (9, 15), (10, 15), (14, 15), (15, 15), (16, 15)], "z_red", 1)
    dots(a, [(8, 15), (9, 15)], "z_red", 0)
    dots(a, [(15, 16), (16, 16), (15, 17), (16, 17)], "z_gold", 1)                               # its bell hangs beside the beard
    dots(a, [(15, 16)], "z_gold", 0)
    dots(a, [(16, 17)], "z_gold", 3)


def monkey(a):
    limb(a, [(16, 21.6, 1), (21, 21.6, 1), (22.4, 17.4, 1), (20.4, 14.8, 0.9), (19.2, 16.6, 0.7)], "z_monkey")
    seat(a, "z_monkey", "z_face", "z_face")
    both(lambda sx: ball(a, sx(4), 8.6, 2.9, 2.9, "z_monkey"))
    both(lambda sx: ball(a, sx(4), 8.8, 1.5, 1.5, "z_face", seam=False, flat=1))
    ball(a, C, 8.2, 6.6, 6, "z_monkey")
    both(lambda sx: ball(a, sx(9.6), 8, 2.7, 2.9, "z_face", seam=False))                          # a heart of a face
    ball(a, C, 11, 4.4, 2.8, "z_face", seam=False)
    limb(a, [(11.4, 2.6, 0.9), (12.6, 0.8, 0.6)], "z_monkey")
    limb(a, [(13, 2.6, 0.8), (14.6, 1.4, 0.5)], "z_monkey")
    eyes(a, 9, 7)
    both(lambda sx: dots(a, [(sx(11), 10)], "z_face", 3))
    dots(a, [(9, 11), (10, 12), (11, 12), (12, 12), (13, 12), (14, 12), (15, 11)], "z_face", 3)
    ribbon(a)


def rooster(a):
    for pts, mat in (([(15, 18, 1.6), (19, 13, 1.7), (22.4, 15.4, 1.2), (22.6, 19, 0.6)], "z_tail"),
                     ([(15, 17, 1.6), (18.6, 8.6, 1.7), (22, 8.6, 1.3), (23, 11.6, 0.6)], "z_red"),
                     ([(14, 16, 1.4), (17.6, 5, 1.4), (20.6, 3.4, 1.1), (22.4, 5, 0.6)], "z_tail")):
        limb(a, pts, mat)
    ball(a, 11, 17, 6.6, 5.4, "z_cock")
    both(lambda sx: limb(a, [(sx(5.6) - 1, 15.4, 1.8), (sx(5) - 1, 18.6, 1.2)], "z_cock"))        # stubby wings
    for x in (8, 14):
        dots(a, [(x, 22), (x, 23), (x - 1, 23), (x + 1, 23)], "z_gold", 1)
    for x, y, r in ((8.4, 3.4, 1.4), (11, 2.5, 1.5), (13.6, 3.4, 1.4)):
        ball(a, x, y, r, r, "z_red")
    ball(a, 11, 8.6, 5.2, 5, "z_cock")
    for x0 in (7, 13):
        dots(a, [(x0 + i, y) for i in (0, 1) for y in (6, 7, 8)], "z_ink")
        a.put(x0, 6, "z_white", 0)
    limb(a, [(10.4, 12, 0.8), (10.4, 13, 0.9)], "z_red")
    limb(a, [(12, 12, 0.8), (12, 13, 0.9)], "z_red")
    dots(a, [(10, 9), (11, 9), (12, 9), (9, 10), (10, 10), (11, 10), (12, 10), (13, 10), (10, 11), (11, 11), (12, 11)], "z_tiger", 1)
    dots(a, [(10, 9), (11, 9), (9, 10)], "z_tiger", 0)
    dots(a, [(11, 11), (10, 11), (12, 11)], "z_tiger", 2)
    for x in range(7, 16):
        a.put(x, 15, "z_red", 0 if x < 10 else 1 if x < 14 else 2)
    dots(a, [(10, 16), (11, 16), (12, 16), (10, 17), (11, 17), (12, 17)], "z_gold", 1)
    dots(a, [(10, 16)], "z_gold", 0)
    a.put(11, 17, "z_gold", 3)


def dog(a):
    limb(a, [(16.6, 20.6, 1.4), (20.6, 19.6, 1.7), (21.6, 16.2, 1.5), (19.4, 15, 0.9)], "z_dog")
    seat(a, "z_dog")
    ball(a, C, 8.4, 6.6, 6, "z_dog")
    ball(a, 15.4, 7.6, 3.2, 3.4, "z_patch", seam=False)                                     # a patch over one eye
    limb(a, [(6.6, 4, 1.7), (3.6, 7, 2.1), (3.4, 11.4, 1.9)], "z_patch")                         # long hanging ears
    limb(a, [(17.4, 4, 1.7), (20.4, 7, 2.1), (20.6, 11.4, 1.9)], "z_patch")
    ball(a, C, 11.4, 3.6, 2.6, "z_dog", seam=False)
    eyes(a, 8, 7)
    dots(a, [(11, 9), (12, 9), (13, 9), (11, 10), (12, 10), (13, 10)], "z_ink")
    a.put(11, 9, "z_white", 0)
    dots(a, [(12, 11), (10, 12), (11, 12), (13, 12), (14, 12)], "z_dog", 3)
    dots(a, [(12, 12), (13, 13), (12, 13)], "z_ear", 1)                                       # the tip of its tongue
    ribbon(a)


def pig(a):
    dots(a, [(18, 19), (19, 18), (20, 19), (19, 20), (21, 18), (22, 19)], "z_pig", 2)               # a curl of a tail
    ball(a, C, 18.2, 6.6, 5, "z_pig")
    ball(a, C, 19.4, 4, 3.4, "z_white", seam=False)
    for x in (7.4, 16.6):
        ball(a, x, 22, 2.5, 1.9, "z_pig")
        dots(a, [(int(x), 23), (int(x) + 1, 23)], "z_pig", 3)
    both(lambda sx: limb(a, [(sx(6.4), 16, 1.4), (sx(5.4), 18.4, 1.3)], "z_pig"))
    both(lambda sx: limb(a, [(sx(7.6), 4.6, 2), (sx(5), 2.4, 1.6), (sx(3.6), 4.6, 0.9)], "z_pig"))      # ears tipped over
    ball(a, C, 9, 7.2, 5.8, "z_pig")
    ball(a, C, 10.8, 3.3, 2.3, "z_pig")
    both(lambda sx: dots(a, [(sx(11), 10), (sx(11), 11)], "z_pig", 3))
    eyes(a, 7, 7)
    both(lambda sx: dots(a, [(sx(6), 11), (sx(7), 11)], "z_ear", 1))
    dots(a, [(11, 14), (12, 14), (13, 14)], "z_pig", 3)
    ribbon(a)


ANIMALS = [("rat", rat), ("ox", ox), ("tiger", tiger), ("rabbit", rabbit), ("dragon", dragon), ("snake", snake), ("horse", horse),
           ("goat", goat), ("monkey", monkey), ("rooster", rooster), ("dog", dog), ("pig", pig)]
PLUSH = [(f"plush_year_{name}", f"Year of the {name}", fn) for name, fn in ANIMALS]


def picture(fn):
    a = Art(W, W)
    fn(a)
    return a.render()


def sheet(path):
    from PIL import Image, ImageDraw
    import lily_nap_plush as nap
    import lily_outfits
    big, game, cols = 8, 2, 4
    cw, ch = W * big + W * game + 24, W * big + 34
    img = Image.new("RGBA", (cols * cw + 12, 3 * ch + 12), (58, 62, 74, 255))
    d = ImageDraw.Draw(img)
    for i, (id_, label, fn) in enumerate(PLUSH):
        im = Image.fromarray(picture(fn), "RGBA")
        x, y = 8 + i % cols * cw, 8 + i // cols * ch
        img.alpha_composite(im.resize((W * big, W * big), Image.NEAREST), (x, y))
        img.alpha_composite(im.resize((W * game, W * game), Image.NEAREST), (x + W * big + 4, y + W * (big - game)))
        if id_ in nap.MINI:
            m = Image.fromarray(nap.MINI[id_], "RGBA")
            img.alpha_composite(m.resize((m.width * 4, m.height * 4), Image.NEAREST), (x + W * big + 2, y + 50))
        d.text((x + 6, y + W * big + 4), label, fill=(255, 226, 150, 255), font=lily_outfits.font(18))
    img.save(path)


if __name__ == "__main__":
    sheet(sys.argv[1])
