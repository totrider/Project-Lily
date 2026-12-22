"""The December presents: wrapped boxes, closed and open (25 x 25, like the loot boxes). The daily ones come in three
wrappings, the one of the 24th in its own. Uses lily_hook's Art canvas, so the outline and shading match the finds.
Usage: python -I lily_presents.py <out_dir>   -> find_present_<wrap>_00.png and find_present_<wrap>_open_00.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import lily_hook as lh
from lily_hook import Art

M = lh.MAT          # Art.render looks its colours up here: highlight, base, shade, line
M.update({
    "p_red": ("ff8a8a", "d8303c", "97182a", "4c0712"),
    "p_green": ("9ce29a", "2f9e54", "1a6a3a", "08331a"),
    "p_blue": ("a9cdff", "3c78d8", "244c9c", "0e2150"),
    "p_plum": ("d9a6f0", "8a3cb0", "5a2280", "2a0b42"),
    "p_gold": ("fff3a0", "f5c832", "c48a16", "6e4808"),
    "p_white": ("ffffff", "eef1f6", "bcc4d2", "626b7e"),
    "p_dark": ("4a3038", "331c24", "241018", "14080c"),
})

# wrap id -> (paper, ribbon, dotted paper)
WRAPS = {"red": ("p_red", "p_gold", False), "green": ("p_green", "p_red", True),
         "blue": ("p_blue", "p_white", True), "special": ("p_plum", "p_gold", True)}
SIZE = 25


def rect(a, x0, y0, x1, y1, mat, tone):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            a.put(x, y, mat, tone)


def paper(a, x0, y0, x1, y1, mat, dots):
    """A wrapped face: lit from the upper left."""
    rect(a, x0, y0, x1, y1, mat, 1)
    rect(a, x0, y0, x0 + 1, y1, mat, 0)
    rect(a, x1 - 2, y0, x1, y1, mat, 2)
    rect(a, x0, y1, x1, y1, mat, 2)
    if dots:
        for y in range(y0 + 2, y1, 4):
            for x in range(x0 + 2 + (y // 4 % 2) * 2, x1, 4):
                a.put(x, y, mat, 0)


def band(a, x0, y0, x1, y1, mat):
    rect(a, x0, y0, x1, y1, mat, 1)
    rect(a, x0, y0, x0, y1, mat, 0)
    rect(a, x1, y0, x1, y1, mat, 2)


def bow(a, ribbon, y, big):
    """Two loops and a knot, sitting on the lid; y = the knot's row."""
    reach = 7 if big else 6
    for side in (-1, 1):
        for k in range(1, reach):
            top = y - min(k, 3) - (1 if big and k > 2 else 0)
            bottom = y - (k // 3)
            for yy in (top, top + 1, bottom):
                a.put(12 + side * k, yy, ribbon, 0 if yy == top else 1)
        for yy in range(y - 3, y + 1):
            a.put(12 + side * (reach - 1), yy, ribbon, 2 if side > 0 else 1)
    rect(a, 11, y - 2, 13, y, ribbon, 1)
    a.put(11, y - 2, ribbon, 0)
    a.put(13, y, ribbon, 2)


def closed(a, wrap):
    mat, ribbon, dots = WRAPS[wrap]
    big = wrap == "special"
    top = 7 if big else 10
    paper(a, 4 if big else 5, top + 4, 20 if big else 19, 23, mat, dots)
    paper(a, 2 if big else 3, top, 22 if big else 21, top + 3, mat, False)
    rect(a, 4 if big else 5, top + 4, 20 if big else 19, top + 4, mat, 2)        # the lid's shadow
    band(a, 11, top, 13, 23, ribbon)
    if big:
        band(a, 4, 17, 20, 18, ribbon)
        for x, y in ((7, 14), (17, 21), (6, 21), (18, 14)):
            a.put(x, y, "p_white", 0)
    bow(a, ribbon, top - 1, big)


def opened(a, wrap):
    mat, ribbon, dots = WRAPS[wrap]
    big = wrap == "special"
    x0, x1 = (4, 20) if big else (5, 19)
    # the dark inside, and what shines in it
    rect(a, x0, 11, x1, 14, "p_dark", 1)
    for x, y in ((8, 12), (9, 13), (12, 11), (12, 12), (15, 13), (16, 12), (11, 13), (13, 13)):
        a.put(x, y, "p_gold", 0)
    a.put(12, 10, "p_white", 0), a.put(7, 11, "p_white", 0), a.put(17, 10, "p_white", 0)
    paper(a, x0, 14, x1, 23, mat, dots)
    rect(a, x0, 14, x1, 14, mat, 0)
    band(a, 11, 14, 13, 23, ribbon)
    if big:
        band(a, 4, 18, 20, 19, ribbon)
    # the lid, tipped off and floating above, its bow still on
    for i, x in enumerate(range(x0 - 2, x1 + 1)):
        y = 6 - i // 6
        rect(a, x, y, x, y + 2, mat, 0 if i < 3 else 1)
        a.put(x, y + 2, mat, 2)
        if 11 <= x <= 13:
            rect(a, x, y, x, y + 2, ribbon, 1)
    for x, y in ((10, 2), (11, 3), (12, 3), (13, 2), (10, 3), (14, 1), (14, 2), (9, 2)):
        a.put(x, y, ribbon, 1 if y > 1 else 0)


def render(fn, wrap):
    a = Art(SIZE, SIZE)
    fn(a, wrap)
    return a.render()


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for wrap in WRAPS:
        Image.fromarray(render(closed, wrap), "RGBA").save(os.path.join(out, f"find_present_{wrap}_00.png"))
        Image.fromarray(render(opened, wrap), "RGBA").save(os.path.join(out, f"find_present_{wrap}_open_00.png"))
