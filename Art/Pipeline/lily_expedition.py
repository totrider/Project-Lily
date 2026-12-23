"""Her expeditions: the signpost she leaves while she is out, and the haul sack, closed and open (25 x 25, bottom row on
the ground). Uses lily_hook's Art canvas. Usage: python -I lily_expedition.py <out_dir>
-> expedition_sign_00.png, expedition_sack_00.png, expedition_sack_open_00.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import lily_hook as lh
from lily_hook import Art

M = lh.MAT
M.update({
    "x_wood": ("e6c48e", "b88a52", "7e5430", "3a2210"),
    "x_cloth": ("e2cfa0", "bda26c", "8a7248", "463620"),
    "x_rope": ("ff8a8a", "d8303c", "97182a", "4c0712"),
    "x_ink": ("5a3a24", "3a2210", "2a180a", "1a0e06"),
    "x_gold": ("fff3a0", "f5c832", "c48a16", "6e4808"),
})


def rect(a, x0, y0, x1, y1, mat, tone):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            a.put(x, y, mat, tone)


def sign(a):
    rect(a, 11, 10, 13, 24, "x_wood", 2)
    rect(a, 3, 4, 19, 12, "x_wood", 1)
    rect(a, 3, 4, 19, 4, "x_wood", 0)
    rect(a, 3, 12, 19, 12, "x_wood", 2)
    for i in range(5):                                   # the arrow's point
        rect(a, 20 + i, 4 + i, 20 + i, 12 - i, "x_wood", 1)
    # a paw print in place of words
    rect(a, 9, 8, 12, 10, "x_ink", 1)
    for x, y in ((8, 7), (10, 6), (12, 6), (13, 8)):
        a.put(x, y, "x_ink", 1)


def body(a):
    for y in range(11, 25):
        half = (5, 7, 8, 9, 10, 10, 10, 11, 11, 11, 11, 10, 9, 8)[y - 11]
        rect(a, 12 - half, y, 12 + half, y, "x_cloth", 1)
        a.put(12 - half, y, "x_cloth", 0), a.put(13 - half, y, "x_cloth", 0)
        rect(a, 12 + half - 2, y, 12 + half, y, "x_cloth", 2)
    rect(a, 7, 16, 9, 18, "x_cloth", 2)                  # a patch


def sack(a):
    body(a)
    rect(a, 8, 9, 16, 10, "x_rope", 1)
    a.put(17, 11, "x_rope", 1), a.put(18, 12, "x_rope", 2), a.put(17, 12, "x_rope", 1)
    rect(a, 9, 6, 15, 8, "x_cloth", 1)
    for x in (7, 8, 11, 13, 16, 17):
        a.put(x, 5, "x_cloth", 0)


def sack_open(a):
    body(a)
    rect(a, 5, 9, 19, 11, "x_cloth", 2)
    rect(a, 6, 10, 18, 10, "x_ink", 2)
    for x, y in ((8, 9), (9, 8), (12, 8), (13, 7), (14, 8), (16, 9), (11, 9)):
        a.put(x, y, "x_gold", 0 if y < 9 else 1)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, draw in (("sign", sign), ("sack", sack), ("sack_open", sack_open)):
        a = Art(25, 25)
        draw(a)
        Image.fromarray(a.render(), "RGBA").save(os.path.join(out, f"expedition_{name}_00.png"))
