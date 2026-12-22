"""Her window traps, as they sit on a window's top edge: a bucket of water on the tip, and a party popper on a tripwire
(25 x 25, the bottom row stands on the edge). Uses lily_hook's Art canvas, so outline and shading match the finds.
Usage: python -I lily_traps.py <out_dir>   -> trap_bucket_00.png, trap_popper_00.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import lily_hook as lh
from lily_hook import Art

M = lh.MAT
M.update({
    "t_wood": ("e6c48e", "b88a52", "7e5430", "3a2210"),
    "t_tin": ("e8eef2", "a8b4bc", "6c7880", "2a3238"),
    "t_water": ("cdeeff", "62b8f0", "2f7ec4", "123c66"),
    "t_red": ("ff8a8a", "d8303c", "97182a", "4c0712"),
    "t_gold": ("fff3a0", "f5c832", "c48a16", "6e4808"),
})


def rect(a, x0, y0, x1, y1, mat, tone):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            a.put(x, y, mat, tone)


def bucket(a):
    # a wedge of wood that keeps it on the tip
    for i in range(5):
        rect(a, 4 + i, 24 - (4 - i), 4 + i, 23, "t_wood", 1 if i < 3 else 2)
    # the pail, leaning on the wedge: each row a little further right than the one below
    for row in range(12):
        y = 11 + row
        lean = (11 - row) // 3
        half = 7 - row // 4
        x0, x1 = 14 - half + lean, 14 + half + lean
        rect(a, x0, y, x1, y, "t_tin", 1)
        a.put(x0, y, "t_tin", 0), a.put(x0 + 1, y, "t_tin", 0)
        a.put(x1, y, "t_tin", 2), a.put(x1 - 1, y, "t_tin", 2)
        if row in (3, 9):
            rect(a, x0, y, x1, y, "t_tin", 2)
    # the water, brimming
    rect(a, 11, 10, 23, 11, "t_water", 1)
    rect(a, 13, 9, 19, 9, "t_water", 0)
    a.put(22, 10, "t_water", 0), a.put(24, 13, "t_water", 1)
    # the handle
    for x, y in ((10, 9), (10, 8), (11, 7), (12, 6), (13, 5), (14, 4), (15, 4), (16, 4), (17, 4), (18, 4), (19, 4), (20, 5), (21, 6), (22, 7), (23, 8), (23, 9)):
        a.put(x, y, "t_tin", 2)


def popper(a):
    # two pegs and the string between them
    for x in (1, 22):
        rect(a, x, 17, x + 1, 23, "t_wood", 1)
        a.put(x, 17, "t_wood", 0)
    rect(a, 3, 19, 21, 19, "t_gold", 2)
    # the popper, a striped cone aimed up and out
    for row in range(10):
        y = 9 + row
        half = max(0, 5 - row // 2)
        cx = 14 - row // 3
        rect(a, cx - half, y, cx + half, y, "t_red" if (row // 2) % 2 == 0 else "t_gold", 1)
        a.put(cx - half, y, "t_gold" if (row // 2) % 2 else "t_red", 0)
    rect(a, 9, 7, 19, 8, "t_gold", 1)
    for x, y, m in ((12, 5, "t_water"), (15, 3, "t_red"), (18, 5, "t_gold"), (9, 4, "t_gold")):
        a.put(x, y, m, 0), a.put(x, y + 1, m, 1)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, fn in (("bucket", bucket), ("popper", popper)):
        a = Art(25, 25)
        fn(a)
        Image.fromarray(a.render(), "RGBA").save(os.path.join(out, f"trap_{name}_00.png"))
