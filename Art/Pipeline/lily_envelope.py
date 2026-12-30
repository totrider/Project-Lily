"""The red envelope of Chinese New Year (plan: Design/lunar-new-year.md): closed, open, and the letter that is in it (25 x 25, like the loot boxes).
Usage: python -I lily_envelope.py <out_dir>   -> find_red_envelope_00.png, find_red_envelope_open_00.png, find_red_letter_00.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import lily_hook as lh
from lily_drack import CLAW
from lily_hook import Art

M = lh.MAT
M.update({
    "e_red": ("ff7a72", "d8283a", "a01628", "4c0712"), "e_in": ("b81e30", "8a1224", "640a18", "38040c"),
    "e_gold": ("fff3a0", "f8c838", "c48a18", "6e4808"), "e_paper": ("fffdf2", "fbeed0", "dcc498", "7c6238"),
    "e_ink": ("7a5a50", "5a3c38", "3c2626", "241414"),
})
X0, X1 = 4, 20


def claw(a, x0, y0, mat, tone):
    """Her claw print (there is only the one: lily_drack.CLAW), 9 x 8."""
    for j, row in enumerate(CLAW.strip("\n").split("\n")):
        for i, c in enumerate(row):
            if c == "#":
                a.put(x0 + i, y0 + j, mat, tone)


def rect(a, x0, y0, x1, y1, mat, tone):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            a.put(x, y, mat, tone)


def front(a, top):
    """The pocket: lit from the left, gold lines round its edge, a coin with her claw print in the middle and a knot below."""
    rect(a, X0, top, X1, 23, "e_red", 1)
    rect(a, X0, top, X0, 23, "e_red", 0)
    rect(a, X1 - 1, top, X1, 23, "e_red", 2)
    rect(a, X0, 23, X1, 23, "e_red", 2)
    for x, y in ((X0 + 2, 21), (X0 + 3, 21), (X0 + 4, 21), (X0 + 2, 20), (X0 + 2, 19)):        # gold corners
        a.put(x, y, "e_gold", 1)
        a.put(X0 + X1 - x, y, "e_gold", 2)


def seal(a, y):
    """A round gold seal, pressed with her claw print."""
    m = a.mask("ellipse", [6, y - 6, 18, y + 6])
    ring = a.mask("ellipse", [5, y - 7, 19, y + 7]) & ~m
    for yy, xx in zip(*ring.nonzero()):
        a.put(xx, yy, "e_red", 3)
    for yy, xx in zip(*m.nonzero()):
        light = (12 - xx) * 0.5 + (y - yy) * 0.86
        a.put(xx, yy, "e_gold", 0 if light > 4 else 2 if light < -4 else 1)
    claw(a, 8, y - 4, "e_red", 2)


def closed():
    a = Art(25, 25)
    front(a, 3)
    for y in range(3, 9):                                     # the flap, folded down to a blunt point
        inset = max(0, y - 5) * 2
        rect(a, X0 + inset, y, X1 - inset, y, "e_red", 0 if y == 3 else 1)
    for y in range(5, 9):
        inset = (y - 5) * 2
        a.put(X0 + inset, y, "e_red", 3), a.put(X0 + inset + 1, y, "e_red", 3)
        a.put(X1 - inset, y, "e_red", 3), a.put(X1 - inset - 1, y, "e_red", 3)
    seal(a, 14)
    return a.render()


def opened():
    a = Art(25, 25)
    for y in range(1, 9):                                     # the flap stands up, its dark inside to us
        inset = max(0, 4 - y) * 2
        rect(a, X0 + inset, y, X1 - inset, y, "e_in", 1)
    rect(a, X0 + 2, 5, X1 - 2, 12, "e_paper", 1)              # the letter looks out
    rect(a, X0 + 2, 5, X1 - 2, 5, "e_paper", 0)
    for x in range(X0 + 4, X1 - 4):
        a.put(x, 7, "e_ink", 0)
    front(a, 9)
    rect(a, X0, 9, X1, 9, "e_red", 0)
    seal(a, 16)
    return a.render()


def letter():
    a = Art(25, 25)
    rect(a, 4, 4, 20, 22, "e_paper", 1)
    rect(a, 4, 4, 4, 22, "e_paper", 0)
    rect(a, 20, 5, 20, 22, "e_paper", 2)
    rect(a, 4, 13, 20, 13, "e_paper", 2)                      # where it was folded
    rect(a, 4, 14, 20, 14, "e_paper", 0)
    rect(a, 3, 2, 21, 3, "e_red", 1), rect(a, 3, 2, 21, 2, "e_red", 0)
    rect(a, 3, 23, 21, 23, "e_red", 1)
    for y, words in ((6, ((6, 9), (11, 13), (15, 18))), (8, ((6, 7), (9, 13), (15, 17))), (10, ((6, 10), (12, 14), (16, 18))),
                     (12, ((6, 8), (10, 12)))):
        for x0, x1 in words:
            rect(a, x0, y, x1, y, "e_ink", 0)
    for x, y in ((6, 17), (8, 17), (5, 18), (6, 18), (7, 18), (8, 18), (9, 18), (6, 19), (7, 19), (8, 19), (7, 20)):       # a heart
        a.put(x, y, "e_red", 1)
    a.put(6, 18, "e_red", 0)
    claw(a, 11, 15, "e_red", 2)                               # signed with her claw
    return a.render()


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, px in (("red_envelope", closed()), ("red_envelope_open", opened()), ("red_letter", letter())):
        Image.fromarray(px, "RGBA").save(os.path.join(out, f"find_{name}_00.png"))
