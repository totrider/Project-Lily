"""Her window traps, as they sit on a window's top edge (32 x 32, the bottom row stands on the edge): a pail tipped on a
stick, a party popper on a pull string, a jack-in-the-box, a pie catapult and a water balloon on a tripwire. Each has up to
four pictures: _00 as set, _01 what stays behind when it goes off, _02 what flies (or pops up). The popper's cone is a
picture of its own, loaded (_02) and empty (_03): the game turns it on its twig to point at whoever sprang it. Uses lily_hook's Art canvas,
so outline and shading match the finds.
Usage: python -I lily_traps.py <out_dir>   -> trap_<id>_0<part>.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import lily_hook as lh
from lily_hook import Art

lh.MAT.update({
    "t_wood": ("e6c48e", "b88a52", "7e5430", "3a2210"),
    "t_iron": ("9aa4ac", "626c76", "3c444c", "14181c"),
    "t_water": ("cdeeff", "62b8f0", "2f7ec4", "123c66"),
    "t_red": ("ff8a8a", "d8303c", "97182a", "4c0712"),
    "t_gold": ("fff3a0", "f5c832", "c48a16", "6e4808"),
    "t_cream": ("ffffff", "fdeecb", "e0bd86", "7a5a34"),
    "t_crust": ("f0c070", "cc8a3a", "955a1e", "4a2808"),
    "t_green": ("a8e878", "5cb840", "357a28", "143a10"),
    "t_purple": ("d8a0ff", "9a58d8", "62309a", "2a0c4c"),
    "t_string": ("f4ecd8", "d8ccb0", "a89878", "4c4030"),
})
SIZE = 32


def poly(a, pts, mat, tone=None):
    a.fill(a.mask("poly", pts), mat, tone)


def ell(a, box, mat, tone=None):
    a.fill(a.mask("ellipse", box), mat, tone)


def box(a, b, mat, tone=None):
    a.fill(a.mask("rect", b), mat, tone)


def line(a, pts, mat, tone=1, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


# ---- the pail, tipped on a stick with a string to it -------------------------------------------------------------------------

def pail(a):
    poly(a, [(7, 10), (26, 6), (25, 24), (12, 27)], "t_wood", 1)
    for f in (0.3, 0.6, 0.85):
        line(a, [(7 + 19 * f, 10 - 4 * f), (12 + 13 * f, 27 - 3 * f)], "t_wood", 2)
    line(a, [(8, 14), (26, 10)], "t_iron", 1, 2)
    line(a, [(11, 23), (25, 20)], "t_iron", 1, 2)
    ell(a, [7, 4, 26, 12], "t_wood", 0)
    ell(a, [9, 6, 24, 10], "t_water", 1)
    line(a, [(11, 7), (17, 6)], "t_water", 0)


def stick(a):
    line(a, [(23, 24), (23, 31)], "t_wood", 1, 2)
    line(a, [(22, 29), (12, 31), (1, 30)], "t_string", 1)


def bucket_set(a):
    pail(a)
    stick(a)
    for y, tone in ((12, 1), (13, 0), (14, 1)):
        a.put(8, y, "t_water", tone)


# ---- the party popper: a striped cone resting on a forked twig, its pull string pegged down ----------------------------------

CONE = [(5, 24), (9, 28), (27, 17), (16, 6)]


def cone(a):
    m = a.mask("poly", CONE)
    for y in range(SIZE):
        for x in range(SIZE):
            if not m[y, x]:
                continue
            along = (x - 7) - (y - 26)                  # distance up the cone, from its tail
            across = (x - 7) + (y - 26)                 # + is the shaded underside
            mat = "t_red" if (along // 6) % 2 == 0 else "t_cream"
            a.put(x, y, mat, 0 if across < -4 else 2 if across > 3 else 1)
    line(a, [(16, 6), (27, 17)], "t_gold", 1, 3)        # the foil rim
    line(a, [(16, 6), (20, 10)], "t_gold", 0, 1)


def twig(a):
    line(a, [(17, 24), (17, 31)], "t_wood", 1, 2)
    line(a, [(17, 25), (14, 21)], "t_wood", 1, 1)
    line(a, [(18, 25), (21, 21)], "t_wood", 2, 1)


def popper_set(a):
    popper_stand(a)
    line(a, [(6, 27), (4, 29), (2, 29)], "t_string", 1)
    popper_loaded(a)


def popper_stand(a):
    twig(a)
    box(a, [1, 28, 2, 31], "t_wood", 1)


def popper_loaded(a):
    cone(a)
    # streamers curling out of the mouth
    line(a, [(22, 9), (23, 5), (26, 4), (27, 1)], "t_green", 1)
    line(a, [(25, 12), (28, 9), (30, 10)], "t_water", 1)
    a.put(19, 4, "t_purple", 0)
    a.put(29, 5, "t_gold", 0)


def popper_spent(a):
    cone(a)
    line(a, [(21, 8), (25, 12)], "t_iron", 2, 2)        # the empty mouth


# ---- the jack-in-the-box ------------------------------------------------------------------------------------------------------

def jack_box(a):
    box(a, [6, 17, 25, 31], "t_purple", 1)
    box(a, [6, 17, 8, 31], "t_gold", 1)
    box(a, [23, 17, 25, 31], "t_gold", 1)
    poly(a, [(15, 20), (20, 24), (15, 28), (10, 24)], "t_gold", 0)


def crank(a):
    line(a, [(26, 25), (30, 25), (30, 21)], "t_iron", 1)
    ell(a, [28, 18, 31, 21], "t_red", 1)


def jack_set(a):
    jack_box(a)
    crank(a)
    box(a, [7, 12, 24, 16], "t_iron", 2)
    for x in (11, 12, 18, 19):
        a.put(x, 14, "t_gold", 0)
    poly(a, [(5, 11), (25, 5), (26, 8), (6, 14)], "t_purple", 0)


def jack_open(a):
    poly(a, [(2, 4), (5, 3), (9, 17), (6, 18)], "t_purple", 0)      # the lid, thrown back
    jack_box(a)
    crank(a)
    box(a, [9, 16, 22, 18], "t_iron", 2)


def jester(a):
    """The head on the spring: a grinning jester (its chin is the bottom row)."""
    poly(a, [(10, 17), (4, 12), (5, 8), (16, 13)], "t_red", 1)
    poly(a, [(22, 17), (28, 12), (27, 8), (16, 13)], "t_green", 1)
    poly(a, [(10, 17), (16, 7), (22, 17)], "t_gold", 1)
    for x, y in ((3, 8), (15, 4), (27, 8)):
        ell(a, [x, y, x + 3, y + 3], "t_gold", 0)
    ell(a, [9, 15, 23, 29], "t_cream", 1)
    for x in (13, 19):
        box(a, [x, 19, x, 21], "t_iron", 2)
    ell(a, [15, 21, 17, 23], "t_red", 1)
    line(a, [(12, 24), (14, 26), (18, 26), (20, 24)], "t_red", 2)
    for i in range(5):
        poly(a, [(9 + i * 3, 29), (12 + i * 3, 29), (10 + i * 3, 31)], "t_red" if i % 2 == 0 else "t_gold", 1)


# ---- the pie catapult ----------------------------------------------------------------------------------------------------------

def base(a):
    box(a, [5, 28, 28, 31], "t_wood", 1)
    poly(a, [(16, 28), (20, 20), (24, 28)], "t_wood", 2)


def pie(a, dx=0, dy=0):
    poly(a, [(1 + dx, 13 + dy), (16 + dx, 13 + dy), (13 + dx, 18 + dy), (4 + dx, 18 + dy)], "t_crust", 1)
    ell(a, [2 + dx, 7 + dy, 15 + dx, 14 + dy], "t_cream", 1)
    ell(a, [5 + dx, 4 + dy, 12 + dx, 10 + dy], "t_cream", 0)
    ell(a, [7 + dx, 1 + dy, 10 + dx, 4 + dy], "t_red", 1)


def pie_set(a):
    base(a)
    line(a, [(27, 27), (7, 17)], "t_wood", 0, 3)
    pie(a)
    line(a, [(9, 20), (9, 28)], "t_string", 2)          # the cord holding the arm down


def pie_thrown(a):
    base(a)
    line(a, [(24, 28), (15, 6)], "t_wood", 0, 3)        # the arm flung up
    ell(a, [11, 3, 18, 8], "t_wood", 1)
    line(a, [(9, 25), (9, 28)], "t_string", 2)


def pie_flying(a):
    pie(a, 7, 6)


# ---- the water balloon on its tripwire -----------------------------------------------------------------------------------------

def pegs(a):
    box(a, [0, 25, 2, 31], "t_wood", 1)
    box(a, [15, 26, 18, 31], "t_wood", 1)


def balloon(a):
    ell(a, [8, 6, 25, 24], "t_green", 1)
    ell(a, [11, 9, 15, 14], "t_green", 0)
    poly(a, [(14, 26), (16, 22), (19, 26)], "t_green", 2)
    a.put(21, 11, "t_water", 0)
    a.put(22, 12, "t_water", 0)


def balloon_set(a):
    pegs(a)
    line(a, [(2, 28), (15, 28)], "t_string", 1)
    balloon(a)


# ---- the hand-held popper (not a trap): she holds it by the neck, (16, 21), its string comes out of the bottom end (16, 27) ----
# and she pulls that, straight away from the mouth (16, 5). The game turns the picture so the mouth points where it is fired.

def tube(a):
    m = a.mask("poly", [(14, 19), (17, 19), (21, 6), (10, 6)])
    for y in range(SIZE):
        for x in range(SIZE):
            if not m[y, x]:
                continue
            mat = "t_red" if ((y + x // 2) // 3) % 2 == 0 else "t_cream"
            a.put(x, y, mat, 0 if x < 14 else 2 if x > 17 else 1)
    line(a, [(10, 6), (21, 6)], "t_gold", 1, 2)
    box(a, [14, 19, 17, 23], "t_red", 1)                # the neck, with a band of foil
    box(a, [14, 20, 17, 21], "t_gold", 1)
    a.put(14, 20, "t_gold", 0)


def hand_full(a):
    tube(a)
    ell(a, [12, 3, 19, 6], "t_purple", 1)               # the paper lid
    line(a, [(16, 24), (16, 27)], "t_string", 1)


def hand_spent(a):
    tube(a)
    line(a, [(12, 5), (19, 5)], "t_iron", 2, 2)         # the empty mouth
    line(a, [(12, 5), (8, 3), (7, 8), (9, 11)], "t_green", 1)
    line(a, [(19, 5), (23, 3), (24, 7), (22, 10)], "t_water", 1)


TRAPS = {
    "handpopper": (hand_full, hand_spent, None),
    "bucket": (bucket_set, stick, pail),
    "popper": (popper_set, popper_stand, popper_loaded, popper_spent),
    "jack": (jack_set, jack_open, jester),
    "pie": (pie_set, pie_thrown, pie_flying),
    "balloon": (balloon_set, pegs, balloon),
}

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, parts in TRAPS.items():
        for i, fn in enumerate(parts):
            if fn is None:
                continue
            a = Art(SIZE, SIZE)
            fn(a)
            Image.fromarray(a.render(), "RGBA").save(os.path.join(out, f"trap_{name}_0{i}.png"))
