"""The head-hugging critter as a plushie (find plush_hugger), 25 x 25: a broad lumpy back that droops in front into a row of fat fingers
with little claws (its mouth is underneath, out of sight), and front legs that are long dark blades from the knee down.
Usage: python -I lily_plush_crab.py <out.png>     (enlarged and at game size)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from lily_relief import Relief, ramp

ramp("crab", "3c2414", "7c5430", "a87c4c", "cca06c", "e2be8c", "f2dab0", "fcf0d4")
ramp("crabback", "3c2414", "64422a", "84603c", "a47e52", "c09c6c", "d8ba8c", "ecd8b0")
ramp("crabfinger", "4c1c1c", "84302c", "a84840", "c8685a", "de8c74", "eeb090", "f8d8bc")
ramp("crabblade", "180608", "2c0c10", "441418", "5c1c1e", "7c2a28", "a4483c", "d88c74")


def fingers(r, places, top):
    """Fat folds hanging from the brim, (left column, last row) each, two wide with a dark crease between; red only at their tips."""
    done = set()
    for x, end in places:
        for y in range(top, end + 1):
            left = end - y
            if left < 2:
                r.dot("crabfinger", 4 if left else 3, (x, y)), r.dot("crabfinger", 3 if left else 2, (x + 1, y))
            else:
                r.dot("crab", 5 if y > top else 4, (x, y)), r.dot("crab", 4 if y > top else 3, (x + 1, y))
        for y in range(top + 1, end + 1):
            r.dot("crab", 1 if y < end - 1 else 0, *[(side, y) for side in (x - 1, x + 2) if (side, y) not in done])
        r.dot("crabblade", 1, (x, end + 1), (x + 1, end + 1)), r.dot("crabblade", 0, (x, end + 2))
        done.update((x + i, y) for i in (0, 1) for y in range(top, end + 2))


def plush():
    """Turned a little to the left, its far end up and to the right."""
    r = Relief(25, 25)
    r.tube([(19, 8, 1.7), (21.8, 8.4, 1.5)], "crabback", lift=-0.1), r.tube([(22.4, 9.8, 1.3), (22.6, 14.6, 0.9)], "crabblade")
    r.tube([(15.8, 6.6, 5.0), (13, 8.2, 6.2), (9.8, 10.4, 5.6)], "crab", lift=-0.10)
    r.tube([(5.6, 10.8, 1.7), (2.8, 11.0, 1.7)], "crab", lift=0.04)
    r.tube([(2.3, 12.8, 1.5), (1.5, 17, 1.3), (2.6, 21.8, 0.6)], "crabblade", lift=-0.14)
    r.tube([(15.6, 12.4, 1.9), (18.6, 13.0, 1.9)], "crab", lift=-0.08)
    r.tube([(19.2, 14.8, 1.6), (19.8, 19, 1.3), (18.6, 23.8, 0.6)], "crabblade", lift=-0.14)
    r.tidy()
    fingers(r, ((4, 16), (7, 18), (10, 19), (13, 17)), 13)
    r.dot("crab", 1, (17, 4), (15, 5), (13, 6), (12, 8), (11, 10), (10, 12))                    # the seam over its back
    r.dot("crab", 3, (8, 8), (13, 3), (16, 8), (15, 11), (19, 6), (6, 11))
    return r.ground(24).picture()


if __name__ == "__main__":
    o = Image.new("RGBA", (320, 390), (88, 96, 114, 255))
    p = Image.fromarray(np.ascontiguousarray(plush()), "RGBA")
    o.alpha_composite(p.resize((300, 300), 0), (10, 10))
    o.alpha_composite(p.resize((50, 50), 0), (130, 330))
    o.save(sys.argv[1])
