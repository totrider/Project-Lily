"""The salamander's two friends as plushies, 25 x 25, sewn and lit like it (lily_plush_ember.py):
  frog   (find plush_clover_frog)  a wide little frog crouched on all fours under an open felt blossom
  turtle (find plush_tide_turtle)  a baby sea turtle sitting up, its panelled blue shell behind it, felt flippers
Usage: python -I lily_plush_pond.py <out.png>     (the game's pictures above, these below, the salamander beside them)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_plush_ember as ember
from lily_relief import Relief, ramp

ramp("pondgreen", "12341c", "256428", "388434", "54a83e", "78c650", "a0de70", "d0f4a0")
ramp("pondcream", "6c5830", "b09458", "ceb478", "e6d09c", "f4e4b8", "fcf2d2", "fffbec")
ramp("pondpetal", "641c40", "a83c6c", "cc5688", "ea78a4", "f898bc", "ffbcd4", "ffe0ec")
ramp("pondteal", "0c3c48", "187078", "209490", "30b8ac", "54d4c4", "88ead8", "c8fcf0")
ramp("pondshell", "10184c", "1c3080", "2848a8", "3864cc", "5488e8", "84b0f8", "c0dcff")


BLOSSOM = [                          # the left half with the middle column (tones 1-6, k = the line); five pointed felt petals
    "............k",
    "....kk.....k5",
    "....k5kk..k55",
    "....k555kk455",
    "....k4555k455",
    ".kkk.k455k445",
    "k555kk445k344",
    "k4555kk441344",
    ".k4455k341334",
    ".k34455k33333",
    "..k3344433333",
    "...k333333333",
    "....kkk333333",
]
# the right half mirrors it, one tone darker
BLOSSOM = [row + "".join(c if c in "k.1" else str(int(c) - 1) for c in row[:-1][::-1]) for row in BLOSSOM]


def eyes(r, left, right, y):
    """Button eyes, two by three with a glint, the same on all three."""
    for x in (left, right):
        r.dot("embeye", 1, *[(x + i, y + j) for i in (0, 1) for j in (0, 1, 2)])
        r.dot("embeye", 6, (x, y)), r.dot("embeye", 4, (x + 1, y + 2))


def frog():
    r = Relief(25, 25)
    ember.stamp(r, BLOSSOM, 0, 0, "pondpetal")                                                     # behind the head
    r.dot("embflame", 5, (11, 5), (13, 5), (12, 4)), r.dot("embflame", 3, (12, 6))                 # its pollen
    # haunches and body, the felt chest, the legs in front
    r.tube([(12, 18, 4.4), (12, 20, 4.4)], "pondgreen", lift=-0.1)
    r.tube([(12, 18.6, 2.2), (12, 21, 2.4)], "pondcream", lift=0.06, line=False, inner=None, shadow=0)
    for x, out in ((4.6, -1), (19.4, 1)):
        r.tube([(x, 19.4, 3.2)], "pondgreen", lift=-0.06)
        r.tube([(x - out * 0.4, 22.8, 1.3), (x + out * 1.6, 22.9, 1.2)], "pondgreen")
        r.tube([(x - out * 3.4, 18, 1.3), (x - out * 3.4, 22.2, 1.3)], "pondgreen")
    # the head: eye domes, then one wide flat form
    for x in (6, 18):
        r.tube([(x, 9.4, 2.6)], "pondgreen", lift=-0.02)
    r.tube([(6, 13, 3.3), (12, 12.6, 3.5), (18, 13, 3.3)], "pondgreen", lift=-0.04, inner=None)
    r.tidy()
    eyes(r, 5, 18, 8)
    r.dot("pondgreen", 1, (11, 12), (13, 12))
    r.dot("pondgreen", 0, (5, 13), (19, 13), (6, 14), (18, 14), *[(x, 15) for x in range(7, 18)])
    r.dot("pondpetal", 4, (4, 12), (20, 12)), r.dot("pondpetal", 3, (3, 12), (21, 12))
    # sewing and toes
    r.dot("pondcream", 1, (10, 19), (12, 19), (14, 19))
    r.dot("pondcream", 4, (2, 23), (4, 23), (7, 23), (9, 23), (15, 23), (17, 23), (20, 23), (22, 23))
    return np.ascontiguousarray(r.ground(24).picture())


def turtle():
    r = Relief(25, 25)
    # the shell, a big dome behind, its panels marked by seams, a paler rim
    r.tube([(12, 14.6, 10.3)], "pondshell", lift=-0.14)
    for m in (1, -1):
        for pts in (((7, 8), (3, 11)), ((7, 14), (2, 14)), ((6, 18), (3, 20))):
            r.stroke([(12 + m * (x - 12), y) for x, y in pts], "pondshell", 1)
        for x, y in ((4, 9), (3, 12), (3, 13), (3, 16), (4, 17)):
            r.dot("pondshell", 5 if m == 1 else 4, (12 + m * (x - 12), y))
    # body, felt belly, flippers
    r.tube([(12, 16, 3.2), (12, 19.6, 4.0)], "pondteal", lift=-0.2)
    r.tube([(12, 17.6, 2.0), (12, 20.2, 2.7)], "pondcream", lift=0.1, line=False, inner=None, shadow=0)
    for s in (-1, 1):
        r.tube([(12 + s * 4.8, 22.2, 1.8), (12 + s * 7.0, 22.6, 1.3)], "pondteal", lift=-0.14)
        r.tube([(12 + s * 4.0, 15.6, 1.1), (12 + s * 6.6, 16.6, 1.4), (12 + s * 9.2, 18.8, 0.7)], "pondteal", lift=-0.1)
    # the head: round, the cheeks a little wider
    r.tube([(10.6, 6.4, 4.5), (13.4, 6.4, 4.5)], "pondteal", lift=-0.24)
    r.tube([(8.4, 9.2, 3.0), (15.6, 9.2, 3.0)], "pondteal", lift=-0.18, inner=None)
    r.tidy()
    eyes(r, 7, 16, 6)
    r.dot("pondteal", 1, (11, 8), (13, 8))
    r.dot("pondteal", 0, (9, 10), (15, 10), *[(x, 11) for x in range(10, 15)])
    r.dot("pondpetal", 4, (6, 10), (18, 10)), r.dot("pondpetal", 3, (7, 10), (17, 10))
    r.dot("pondteal", 2, (11, 3), (13, 3), (12, 4), (9, 4), (15, 4))                               # freckles on its brow
    r.dot("pondcream", 1, (10, 18), (12, 18), (14, 18), (10, 21), (12, 21), (14, 21))
    return np.ascontiguousarray(r.ground(24).picture())


if __name__ == "__main__":
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
    o = Image.new("RGBA", (960, 700), (150, 158, 160, 255))
    for i, (id_, fn) in enumerate((("plush_clover_frog", frog), ("plush_tide_turtle", turtle), ("plush_ember_salamander", ember.plush))):
        for j, p in enumerate((Image.open(os.path.join(here, f"find_{id_}_00.png")).convert("RGBA"), Image.fromarray(fn(), "RGBA"))):
            o.alpha_composite(p.resize((250, 250), 0), (5 + 320 * i, 20 + 340 * j))
            o.alpha_composite(p.resize((50, 50), 0), (262 + 320 * i, 220 + 340 * j))
    o.save(sys.argv[1])
