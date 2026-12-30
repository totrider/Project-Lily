"""What the travelling shop sells on a joke day: the invisible royal robe, that is, a grand open box, tissue paper, a golden
hanger, and nothing on it. Original pixel art at the finds' own size.
Usage: python -I lily_joke_finds.py <out_dir>   -> find_invisible_robe_00.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

from lily_finds import Art

N = 23


def rect(a, x0, y0, x1, y1, mat, tone):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            a.put(x, y, mat, tone)


def robe_box(a):
    # the hanger: a hook, and two arms that slope down to a bar
    for x, y in ((10, 2), (11, 1), (12, 1), (13, 2), (13, 3), (12, 4), (11, 5), (11, 6)):
        a.put(x, y, "gold", 1)
    for i in range(8):
        y = 7 + i // 2
        for x, tone in ((11 - i, 0), (11 + i, 1)):
            a.put(x, y, "gold", tone)
            a.put(x, y + 1, "gold", 2)
    # the tissue paper, crumpled over the edge
    for x in range(3, 20):
        top = 13 - (x * 5 % 7 in (0, 3)) - (x * 3 % 5 == 1)
        rect(a, x, top, x, 15, "cream", 0 if x % 3 else 2)
    # the box, with a gold rim and a crown for a crest
    rect(a, 2, 15, 20, 21, "purple", 1)
    rect(a, 2, 20, 20, 21, "purple", 2)
    rect(a, 18, 15, 20, 21, "purple", 2)
    rect(a, 2, 15, 20, 15, "gold", 0)
    rect(a, 2, 16, 20, 16, "gold", 2)
    for x, y in ((9, 18), (11, 17), (13, 18), (9, 19), (10, 19), (11, 18), (11, 19), (12, 19), (13, 19), (9, 20), (10, 20), (11, 20), (12, 20), (13, 20)):
        a.put(x, y, "gold", 0 if y < 20 else 1)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    art = Art(N, N)
    robe_box(art)
    Image.fromarray(art.render(), "RGBA").save(os.path.join(out, "find_invisible_robe_00.png"))
