"""The fire salamander as a plushie (find plush_ember_salamander), 25 x 25: sitting up, a broad flat-snouted head with big button eyes,
a felt flame that licks back from its brow, yellow spots down its sides, and a tail that curls round with a second flame at its tip.
Usage: python -I lily_plush_ember.py <out.png>     (before and after, enlarged and at game size)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from lily_relief import Relief, ramp

ramp("embred", "4c0e10", "8c1c1a", "b42a20", "d83e28", "ee5a36", "fa8054", "ffb088")
ramp("embbelly", "7c3c14", "c07838", "dc9c50", "f0bc6c", "fad48c", "ffe6ac", "fff4d0")
ramp("embflame", "7c2408", "d0500c", "ec7814", "fa9c1c", "ffbe30", "ffdc58", "fff2a0")
ramp("embeye", "1c0810", "1c0810", "2c1018", "54202c", "8c3c40", "e8d8d8", "ffffff")


FLAME = [                            # tones 1-6, k = the line; felt tongues, the tall one in the middle, all licking to the right
    "......kk....",
    ".k...k4k..k.",
    "k4k..k45kk3k",
    "k45kk456k34k",
    "k455k466453k",
    ".k456656543k",
    "..k4566543k.",
    "....k565k...",
]
TIP = [
    "..k...",
    "..kk..",
    ".k4k..",
    ".k44k.",
    "k445k.",
    "k4554k",
    "k4564k",
    "k3564k",
    ".k453k",
    "..k3k.",
]


def stamp(r, rows, left, top, mat):
    """A piece given pixel by pixel."""
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                r.dot(mat, 0 if c == "k" else int(c), (left + x, top + y))


def plush():
    r = Relief(25, 25)
    # the tail, behind everything: out along the ground and up, its flame on top
    r.tube([(13, 21.5, 2.2), (18, 21.8, 2.0), (21.4, 19.6, 1.6), (21.6, 16.6, 1.0)], "embred")
    stamp(r, TIP, 19, 7, "embflame")
    # the body, its felt belly, the feet and arms
    r.tube([(10.5, 15.5, 3.6), (10.5, 19.4, 4.8)], "embred")
    r.tube([(10.5, 17.4, 2.0), (10.5, 20.2, 2.7)], "embbelly", lift=0.14, line=False, inner=None, shadow=0)
    for x, out in ((5.4, -1), (15.6, 1)):
        r.tube([(x, 22, 1.9), (x + out * 0.9, 22.4, 1.7)], "embred", lift=-0.06)
    r.tube([(6.8, 15.8, 1.3), (5.6, 18.2, 1.3)], "embred", lift=0.0)
    r.tube([(14.2, 15.8, 1.3), (15.4, 18.2, 1.3)], "embred", lift=-0.06)
    # the head: one broad form, wider at the cheeks, lit on the brow
    r.tube([(8.0, 9.2, 4.1), (12.6, 9.2, 4.1)], "embred", lift=-0.12)
    r.tube([(5.6, 11.2, 2.8), (14.9, 11.2, 2.8)], "embred", lift=-0.06, line=True, inner=None, shadow=1)
    r.tidy()
    stamp(r, FLAME, 5, 0, "embflame")
    # the face: a paler snout, the eyes, a smile that turns up at both ends
    r.dot("embred", 5, *[(x, 10) for x in range(8, 13)], *[(x, 11) for x in range(7, 14)])
    r.dot("embred", 4, *[(x, 12) for x in range(7, 14)])
    for x in (5, 14):
        r.dot("embeye", 1, *[(x + i, y) for i in (0, 1) for y in (8, 9, 10)])
        r.dot("embeye", 6, (x, 8)), r.dot("embeye", 4, (x + 1, 10))
    r.dot("embred", 1, (9, 10), (11, 10))                                                         # nostrils
    r.dot("embred", 0, (7, 12), (13, 12), *[(x, 13) for x in range(8, 13)])                        # the smile
    r.dot("embred", 3, *[(x, 14) for x in range(8, 13)])                                           # the lip under it
    r.dot("embflame", 4, (3, 11), (4, 12), (17, 11), (16, 12))                                     # spots: cheeks, arms, tail
    r.dot("embflame", 4, (5, 17), (5, 18), (16, 17), (16, 18), (18, 21), (19, 21), (21, 19))
    # sewing: a seam across the belly; toes
    r.dot("embbelly", 1, (8, 18), (10, 18), (12, 18))
    r.dot("embbelly", 4, (3, 23), (5, 23), (15, 23), (17, 23))
    return np.ascontiguousarray(r.ground(24).picture())


if __name__ == "__main__":
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
    o = Image.new("RGBA", (640, 400), (150, 158, 160, 255))
    for i, p in enumerate((Image.open(os.path.join(here, "find_plush_ember_salamander_00.png")).convert("RGBA"), Image.fromarray(plush(), "RGBA"))):
        o.alpha_composite(p.resize((300, 300), 0), (10 + 320 * i, 10))
        o.alpha_composite(p.resize((50, 50), 0), (135 + 320 * i, 335))
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
    o.save(sys.argv[1])
