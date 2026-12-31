"""The head-hugging critter as a plushie (find plush_hugger), 25 x 25: a plump, low body slung between long arched front legs.
Usage: python -I lily_plush_crab.py <out.png>     (enlarged and at game size)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from lily_relief import Relief, ramp

ramp("crab", "4c2618", "94583a", "bc8058", "dca87c", "eec8a0", "f8e2c4", "fff6e6")
ramp("crabback", "4c2618", "7a452c", "9c6442", "bc8258", "d4a074", "e6be96", "f6dcbc")
ramp("crabclaw", "5a3a28", "a88868", "ccb08c", "ead6b4", "f8ecd4", "fffaf0", "ffffff")
ramp("crabmouth", "300810", "6c1420", "9c2430", "c83c44", "e46464", "f49490", "ffd0c8")


FELT = {"r": ("crabmouth", 3), "R": ("crabmouth", 2), "n": ("crabmouth", 0), "p": ("crabmouth", 4), "w": ("crabclaw", 5), "v": ("crabclaw", 3)}
MOUTH = [".rrrrr.",
         "rnnnnnR",
         "rwnnnwR",
         "RwpppwR",
         ".RRRRR."]


def plush():
    """From in front, sitting low: a broad dome, the back knees behind its sides, the front legs arched round to two felt claws."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.tube([(12 + s * 6, 12, 1.6), (12 + s * 9.6, 8.2, 1.3), (12 + s * 11, 12.2, 0.9)], "crabback", lift=-0.10)
    r.tube([(12, 8.4, 5.6), (12, 11.6, 7.2)], "crab", lift=-0.10)
    r.lay(np.hypot((r.xx - 12) / 3.9, (r.yy - 17.5) / 3.3) < 1, "crabmouth", 2, shadow=0)
    for s in (-1, 1):
        r.tube([(12 + s * 5.4, 13.8, 2.0), (12 + s * 8.8, 13.4, 2.1), (12 + s * 9.7, 17.4, 1.7), (12 + s * 8.4, 20.6, 1.2)], "crab", lift=0.02 if s < 0 else -0.10)
        r.tube([(12 + s * 8.2, 21.2, 1.0), (12 + s * 6.4, 23.4, 0.6)], "crabclaw")
    r.tidy()
    for y, row in enumerate(MOUTH):                                                                  # what follows is sewn on: tidy() would smooth it away
        for x, c in enumerate(row):
            if c != ".":
                r.dot(*FELT[c], (12 - len(row) // 2 + x, 15 + y))
    r.dot("crab", 1, *[(12, y) for y in range(4, 14, 2)])                                          # the seam over its back
    r.dot("crab", 3, (8, 8), (7, 11), (9, 5), (15, 7), (16, 10))                                    # freckles
    return r.ground(24).picture()


if __name__ == "__main__":
    o = Image.new("RGBA", (320, 390), (88, 96, 114, 255))
    p = Image.fromarray(np.ascontiguousarray(plush()), "RGBA")
    o.alpha_composite(p.resize((300, 300), 0), (10, 10))
    o.alpha_composite(p.resize((50, 50), 0), (130, 330))
    o.save(sys.argv[1])
