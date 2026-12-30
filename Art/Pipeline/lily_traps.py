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

# highlight, base, shade, line; then two more steps: 4 = between highlight and base, 5 = the deepest shade
lh.MAT.update({
    "t_wood": ("f0d29c", "b88a52", "8a5c34", "3a2210", "d4a86c", "643e20"),
    "t_iron": ("dce4ea", "717c86", "4a535c", "14181c", "a2adb6", "2c333a"),
    "t_water": ("eafaff", "62b8f0", "3a8cd0", "123c66", "a0dcfa", "2468ac"),
    "t_red": ("ffb0a4", "d8303c", "a81e30", "4c0712", "f05c5c", "7a1024"),
    "t_gold": ("fffbd0", "f5c832", "cc901c", "5e3a06", "ffe678", "98620e"),
    "t_cream": ("ffffff", "f6e2b8", "dcb880", "7a5a34", "fdf2d8", "bc9060"),
    "t_crust": ("fcdc94", "cc8a3a", "a0641f", "4a2808", "e8ae5c", "7c4812"),
    "t_green": ("d6ffa8", "5cb840", "3c9034", "143a10", "8cdc60", "28682a"),
    "t_purple": ("e8c4ff", "8e4ccc", "6c34a6", "2a0c4c", "b67cec", "4c2080"),
    "t_string": ("fbf4e2", "d8ccb0", "a89878", "4c4030", "ece2ca", "80705a"),
    "t_pink": ("ffd8cc", "f4a49a", "dc7c78", "7a5a34", "fabcb0", "bc5c60"),
})
SIZE = 32
STEPS = (0, 4, 1, 2, 5)         # the tones from lightest to darkest


def poly(a, pts, mat, tone=None):
    a.fill(a.mask("poly", pts), mat, tone)


def ell(a, box, mat, tone=None):
    a.fill(a.mask("ellipse", box), mat, tone)


def box(a, b, mat, tone=None):
    a.fill(a.mask("rect", b), mat, tone)


def line(a, pts, mat, tone=1, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


def dots(a, mat, tone, *spots):
    for x, y in spots:
        a.put(x, y, mat, tone)


def shaded(a, m, mat, dark):
    """Paints a mask by a rule: dark(x, y) from 0 (lit) to 1 (deepest shade)."""
    for y, x in zip(*m.nonzero()):
        a.put(int(x), int(y), mat, STEPS[max(0, min(4, int(dark(x, y) * 5)))])


def ball(a, b, mat, light=0.0):
    """A round thing, lit from the upper left, with a little light coming back along its lower right edge."""
    cx, cy, rx, ry = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0] + 1) / 2, (b[3] - b[1] + 1) / 2

    def dark(x, y):
        nx, ny = (x - cx) / rx, (y - cy) / ry
        d = ((nx + 0.38) ** 2 + (ny + 0.42) ** 2) ** 0.5 / 1.5
        if nx * nx + ny * ny > 0.74 and nx + ny > 0.75:
            d -= 0.24                                       # the light that comes back
        return d - light
    shaded(a, a.mask("ellipse", b), mat, dark)


def cord(a, pts, light=1):
    """A twisted string: light and dark by turns."""
    m = a.mask("line", pts)
    for y, x in zip(*m.nonzero()):
        a.put(int(x), int(y), "t_string", light if (x + y) % 3 else 2)


def post(a, x0, y0, x1, y1):
    """An upright bit of wood: lit on the left, a pale sawn top, a crack down it."""
    box(a, [x0, y0, x1, y1], "t_wood", 1)
    box(a, [x0, y0, x0, y1], "t_wood", 4)
    box(a, [x1, y0, x1, y1], "t_wood", 2)
    box(a, [x0, y0, x1, y0], "t_wood", 0)
    if x1 - x0 > 1:
        dots(a, "t_wood", 5, (x0 + 1, y0 + 2), (x0 + 1, y0 + 3))


# ---- the pail, tipped on a stick with a string to it -------------------------------------------------------------------------

STAVES = (4, 0, 4, 1, 1, 2, 5)          # the tone of each stave, round the pail from the lit side


def pail(a):
    m = a.mask("poly", [(7, 9), (26, 6), (25, 24), (19, 26), (12, 27)])
    for y, x in zip(*m.nonzero()):
        t = (y - 8) / 18
        left, right = 7 + 5 * t, 26 - t
        f = (x - left) / (right - left)
        n = max(0, min(6, int(f * 7)))
        edge = n < 6 and int((x + 1 - left) / (right - left) * 7) > n
        a.put(int(x), int(y), "t_wood", 5 if edge else STAVES[n])
    # grain and a knot
    dots(a, "t_wood", 1, (11, 17), (11, 18), (13, 20), (14, 16))
    dots(a, "t_wood", 2, (17, 16), (17, 17), (20, 18), (18, 21), (15, 18))
    dots(a, "t_wood", 5, (17, 19), (24, 15), (24, 16))
    # the hoops go round it, so they sag in the middle; rivets, and a glint where the light falls
    for left, mid, right in (((9, 14), (17, 14), (26, 11)), ((12, 23), (18, 23), (25, 20))):
        for d, tone in ((0, 1), (1, 2)):
            line(a, [(p[0], p[1] + d) for p in (left, mid, right)], "t_iron", tone)
        dots(a, "t_iron", 4, (left[0] + 1, left[1]), (left[0] + 4, left[1]))
        dots(a, "t_iron", 0, (left[0] + 2, left[1]), (left[0] + 3, left[1]))
        dots(a, "t_iron", 5, (mid[0] + 1, mid[1]), (right[0] - 1, right[1] + 1))
    # the rim, the inside wall in its own shade, and the water
    ell(a, [7, 4, 26, 12], "t_wood", 4)
    line(a, [(10, 5), (16, 4), (20, 4)], "t_wood", 0)
    line(a, [(8, 10), (12, 12), (20, 12)], "t_wood", 0)
    dots(a, "t_wood", 2, (25, 6), (26, 8), (25, 10), (24, 11), (13, 12), (18, 12))
    ell(a, [9, 5, 24, 11], "t_wood", 5)
    ell(a, [9, 6, 24, 11], "t_water", 1)
    line(a, [(11, 6), (22, 6)], "t_water", 5)
    line(a, [(10, 7), (13, 7)], "t_water", 2)
    line(a, [(19, 7), (23, 7)], "t_water", 2)
    line(a, [(12, 9), (17, 9)], "t_water", 0)
    line(a, [(14, 8), (20, 8)], "t_water", 4)
    line(a, [(18, 10), (21, 10)], "t_water", 4)
    dots(a, "t_water", 0, (21, 9))


def stick(a):
    post(a, 23, 24, 24, 31)
    dots(a, "t_wood", 5, (23, 27))
    cord(a, [(22, 29), (12, 31), (1, 30)])
    dots(a, "t_string", 0, (22, 28), (22, 30))              # the knot


def bucket_set(a):
    pail(a)
    stick(a)
    # it is brim-full: a trickle over the lip, and a drop on its way
    dots(a, "t_water", 0, (8, 11), (8, 13))
    dots(a, "t_water", 4, (8, 12), (7, 12))
    dots(a, "t_water", 1, (8, 14), (8, 15), (7, 13))
    dots(a, "t_water", 2, (8, 16))
    dots(a, "t_water", 1, (8, 20), (8, 21))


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
            wide = 4 + along * 0.22
            f = across / wide                           # -1 the lit edge, 1 the underside
            band = (along + int(round(f * f * 2))) // 6  # the stripes bend round it
            mat = "t_red" if band % 2 == 0 else "t_cream"
            a.put(x, y, mat, 4 if f < -0.75 else 0 if f < -0.4 else 4 if f < -0.1 else 1 if f < 0.4 else 2 if f < 0.8 else 5)
    # gold stars on the pale stripes
    for x, y in ((13, 18), (18, 14)):
        dots(a, "t_gold", 1, (x, y), (x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1))
        a.put(x, y, "t_gold", 0)
    line(a, [(16, 6), (27, 17)], "t_gold", 1, 3)        # the foil rim, crimped
    line(a, [(15, 7), (26, 18)], "t_gold", 2)
    line(a, [(16, 6), (22, 12)], "t_gold", 4)
    dots(a, "t_gold", 0, (17, 6), (18, 7), (20, 10), (21, 11))
    dots(a, "t_gold", 5, (17, 9), (20, 12), (23, 15), (26, 18))
    dots(a, "t_gold", 1, (6, 25), (7, 26), (8, 27))     # and a band of it at the tail
    dots(a, "t_gold", 0, (6, 24))


def twig(a):
    line(a, [(17, 25), (14, 21)], "t_wood", 4)
    line(a, [(18, 25), (21, 21)], "t_wood", 2)
    box(a, [17, 25, 17, 31], "t_wood", 4)
    box(a, [18, 25, 18, 31], "t_wood", 2)
    dots(a, "t_wood", 0, (17, 26), (14, 21))
    dots(a, "t_wood", 5, (18, 28), (17, 29))
    dots(a, "t_green", 4, (20, 27), (21, 26))           # it still has a leaf
    dots(a, "t_green", 1, (19, 28), (21, 27))
    dots(a, "t_green", 2, (20, 28))


def popper_set(a):
    popper_stand(a)
    cord(a, [(6, 27), (4, 29), (2, 29)])
    popper_loaded(a)


def popper_stand(a):
    twig(a)
    post(a, 1, 28, 2, 31)


def popper_loaded(a):
    cone(a)
    # streamers curling out of the mouth, their undersides dark
    line(a, [(22, 9), (23, 5), (26, 4), (27, 1)], "t_green", 1)
    dots(a, "t_green", 0, (23, 6), (26, 3))
    dots(a, "t_green", 2, (22, 9), (24, 5), (25, 4))
    line(a, [(25, 12), (28, 9), (30, 10)], "t_water", 1)
    dots(a, "t_water", 0, (28, 9))
    dots(a, "t_water", 2, (25, 12), (30, 10))
    dots(a, "t_purple", 4, (19, 4), (20, 7))
    dots(a, "t_gold", 0, (29, 5))
    dots(a, "t_red", 4, (24, 8), (25, 8))


def popper_spent(a):
    cone(a)
    line(a, [(21, 8), (25, 12)], "t_iron", 5, 2)        # the empty mouth, sooty
    dots(a, "t_iron", 2, (21, 8), (22, 9))


# ---- the jack-in-the-box ------------------------------------------------------------------------------------------------------

def jack_box(a):
    m = a.mask("rect", [6, 17, 25, 31])
    shaded(a, m, "t_purple", lambda x, y: 0.28 + (x - 8) / 38 + (y - 17) / 45)
    for x, y in ((11, 19), (19, 20), (21, 28), (10, 28), (20, 23), (11, 23)):
        a.put(x, y, "t_purple", 4)                      # painted dots
    # gold corner posts and rails, with rivets
    for x0, tones in ((6, (0, 4, 1)), (23, (4, 1, 2))):
        for i, t in enumerate(tones):
            box(a, [x0 + i, 17, x0 + i, 31], "t_gold", t)
        for y in (18, 24, 30):
            a.put(x0 + 1, y, "t_gold", 5)
    box(a, [9, 30, 22, 30], "t_gold", 1)
    box(a, [9, 31, 22, 31], "t_gold", 2)
    box(a, [9, 29, 22, 29], "t_purple", 5)
    # a four-pointed star, cut in facets
    m = a.mask("poly", [(15, 19), (17, 22), (20, 23), (17, 25), (15, 28), (13, 25), (10, 23), (13, 22)])
    for y, x in zip(*m.nonzero()):
        a.put(int(x), int(y), "t_gold", (0 if y < 23 else 4) if x <= 15 else (1 if y < 23 else 2))
    dots(a, "t_red", 1, (15, 23), (16, 23), (15, 24), (16, 24))
    dots(a, "t_red", 0, (15, 23))


def crank(a):
    line(a, [(26, 25), (30, 25), (30, 21)], "t_iron", 1)
    dots(a, "t_iron", 0, (27, 25), (30, 23))
    dots(a, "t_iron", 2, (30, 25), (26, 25))
    ball(a, [28, 18, 31, 21], "t_red")


def jack_set(a):
    jack_box(a)
    crank(a)
    box(a, [7, 12, 24, 16], "t_iron", 5)
    for x in (11, 18):                                  # two eyes in the dark
        dots(a, "t_gold", 4, (x, 14), (x + 1, 14), (x, 15), (x + 1, 15))
        dots(a, "t_gold", 0, (x, 14))
        dots(a, "t_iron", 5, (x + 1, 15))
    poly(a, [(5, 11), (25, 5), (26, 8), (6, 14)], "t_purple", 1)
    line(a, [(5, 11), (25, 5)], "t_purple", 0)
    line(a, [(6, 12), (25, 6)], "t_purple", 4)
    line(a, [(6, 14), (26, 8)], "t_gold", 1)
    dots(a, "t_gold", 0, (7, 14), (8, 13), (13, 12))
    dots(a, "t_gold", 5, (11, 12), (19, 10), (25, 8))


def jack_open(a):
    poly(a, [(2, 4), (5, 3), (9, 17), (6, 18)], "t_purple", 1)      # the lid, thrown back: we see its lining
    line(a, [(2, 4), (6, 18)], "t_gold", 4)
    line(a, [(5, 4), (8, 16)], "t_purple", 2)
    dots(a, "t_purple", 4, (4, 5), (5, 9), (6, 13))
    dots(a, "t_gold", 5, (3, 7), (5, 14))
    jack_box(a)
    crank(a)
    box(a, [9, 16, 22, 18], "t_iron", 5)
    box(a, [9, 18, 22, 18], "t_gold", 2)
    dots(a, "t_iron", 1, (13, 16), (14, 17), (17, 16), (18, 17))     # the coil inside


def jester(a):
    """The head on the spring: a grinning jester (its chin is the bottom row)."""
    def horn(pts, mat, lit):
        m = a.mask("poly", pts)
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        for y, x in zip(*m.nonzero()):
            f = (x - x0) / (x1 - x0)
            low = not (y + 1 < SIZE and m[y + 1, x])
            top = not (y > 0 and m[y - 1, x])
            a.put(int(x), int(y), mat, 2 if low else (0 if f < 0.6 else 4) if top and lit else 4 if top else 1)
    horn([(10, 17), (4, 12), (5, 8), (16, 13)], "t_red", True)
    horn([(22, 17), (28, 12), (27, 8), (16, 13)], "t_green", False)
    dots(a, "t_red", 5, (9, 12), (10, 13), (11, 14))                # folds
    dots(a, "t_green", 5, (23, 12), (22, 13), (21, 14))
    m = a.mask("poly", [(10, 17), (16, 7), (22, 17)])
    shaded(a, m, "t_gold", lambda x, y: 0.1 + (x - 11) / 13)
    dots(a, "t_gold", 5, (17, 10), (17, 11), (18, 12))
    for x, y in ((3, 8), (15, 4), (27, 8)):                         # bells, each with its slit
        ball(a, [x, y, x + 3, y + 3], "t_gold", 0.1)
        dots(a, "t_gold", 3, (x + 1, y + 3), (x + 2, y + 2))
    ball(a, [9, 15, 23, 29], "t_cream", 0.12)
    line(a, [(10, 17), (13, 16), (19, 16), (22, 17)], "t_cream", 5)  # the hat's shadow on the brow
    for x in (12, 19):
        box(a, [x, 19, x + 1, 21], "t_iron", 5)
        a.put(x, 19, "t_iron", 0)
        dots(a, "t_iron", 2, (x, 17), (x + 1, 17))
    dots(a, "t_iron", 2, (11, 18), (21, 18))                        # wicked brows
    for x in (10, 20):
        box(a, [x, 22, x + 2, 23], "t_pink", 4)
        dots(a, "t_pink", 1, (x + 1, 23), (x + 2, 23))
    ball(a, [15, 20, 17, 22], "t_red")
    poly(a, [(12, 24), (20, 24), (18, 27), (14, 27)], "t_red", 5)
    line(a, [(13, 24), (19, 24)], "t_cream", 0)                     # teeth
    dots(a, "t_cream", 2, (15, 24), (17, 24))
    dots(a, "t_red", 1, (15, 27), (16, 27), (17, 27))
    dots(a, "t_red", 5, (11, 23), (21, 23))
    for i in range(5):
        mat = "t_red" if i % 2 == 0 else "t_gold"
        poly(a, [(9 + i * 3, 29), (12 + i * 3, 29), (10 + i * 3, 31)], mat, 1)
        dots(a, mat, 4, (9 + i * 3, 29), (10 + i * 3, 29))
        dots(a, mat, 2, (10 + i * 3, 31), (11 + i * 3, 30))


# ---- the pie catapult ----------------------------------------------------------------------------------------------------------

def base(a):
    box(a, [5, 28, 28, 31], "t_wood", 1)
    box(a, [5, 28, 28, 28], "t_wood", 4)
    box(a, [5, 31, 28, 31], "t_wood", 2)
    line(a, [(8, 30), (13, 30)], "t_wood", 2)
    line(a, [(12, 29), (16, 29)], "t_wood", 2)
    line(a, [(20, 30), (25, 30)], "t_wood", 2)
    for x in (6, 27):
        a.put(x, 29, "t_iron", 0)
        a.put(x, 30, "t_iron", 2)
    m = a.mask("poly", [(16, 28), (20, 20), (24, 28)])
    shaded(a, m, "t_wood", lambda x, y: 0.35 + (x - 17) / 11)
    dots(a, "t_iron", 4, (20, 24))                      # the axle
    dots(a, "t_iron", 5, (21, 24), (20, 25), (21, 25))


def arm(a, top, end):
    """The throwing arm: lit along its upper edge, bound with cord near the axle."""
    line(a, [top, end], "t_wood", 1, 3)
    m = a.mask("line", [top, end], 3)
    for y, x in zip(*m.nonzero()):
        if not m[y - 1, x]:
            a.put(int(x), int(y), "t_wood", 0)
        elif not (y + 1 < SIZE and m[y + 1, x]):
            a.put(int(x), int(y), "t_wood", 2)
    mx, my = (top[0] * 2 + end[0] * 3) // 5, (top[1] * 2 + end[1] * 3) // 5
    for y, x in zip(*m.nonzero()):
        if abs(x - mx) <= 1 and abs(y - my) <= 2:
            a.put(int(x), int(y), "t_string", 4 if (x + y) % 2 else 2)


def pie(a, dx=0, dy=0):
    def at(pts):
        return [(x + dx, y + dy) for x, y in pts]
    # the tin-shaped crust, fluted
    m = a.mask("poly", at([(1, 13), (16, 13), (13, 18), (4, 18)]))
    for y, x in zip(*m.nonzero()):
        u = x - dx
        a.put(int(x), int(y), "t_crust", 5 if u % 3 == 0 and y - dy > 13 else 4 if u < 7 else 1 if u < 12 else 2)
    # the cream in three piped rings, each with its own shine and a shadow under it
    for b in ([2, 9, 15, 14], [4, 6, 13, 11], [6, 4, 11, 8]):
        b = [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy]
        ball(a, b, "t_cream", 0.12)
        for x in range(b[0] + 3, b[2] - 1, 3):          # the grooves of the piping
            a.put(x, b[3] - 1, "t_cream", 2)
            a.put(x + 1, b[3] - 2, "t_cream", 2)
    # the crimped edge, bubbling a little jam
    for i, x in enumerate(range(1, 17)):
        a.put(x + dx, 13 + dy + (0 if i % 3 else 1), "t_crust", 0 if i % 3 == 1 and i < 9 else 4 if i < 9 else 1)
    dots(a, "t_red", 1, *at([(5, 14), (5, 15), (11, 14)]))
    dots(a, "t_red", 4, *at([(5, 13), (11, 13)]))
    # sprinkles
    dots(a, "t_green", 1, *at([(5, 10), (10, 9)]))
    dots(a, "t_water", 1, *at([(8, 11), (13, 11)]))
    dots(a, "t_red", 4, *at([(7, 7), (11, 11)]))
    ball(a, [7 + dx, 1 + dy, 10 + dx, 4 + dy], "t_red")
    dots(a, "t_red", 0, *at([(8, 2)]))
    dots(a, "t_green", 5, *at([(10, 0), (9, 1)]))       # the stalk


def pie_set(a):
    base(a)
    arm(a, (7, 17), (27, 27))
    pie(a)
    cord(a, [(9, 20), (9, 28)])                         # the cord holding the arm down
    dots(a, "t_iron", 4, (8, 28), (10, 28))


def pie_thrown(a):
    base(a)
    arm(a, (15, 6), (24, 28))                           # the arm flung up
    ell(a, [11, 3, 18, 8], "t_wood", 1)
    ell(a, [12, 4, 17, 7], "t_wood", 5)                 # its hollow, still creamy
    line(a, [(12, 3), (16, 3)], "t_wood", 0)
    dots(a, "t_wood", 4, (11, 5), (11, 6))
    dots(a, "t_cream", 0, (14, 6), (13, 6))
    dots(a, "t_cream", 1, (15, 6), (14, 7), (14, 9))
    cord(a, [(9, 25), (9, 28)])
    dots(a, "t_string", 4, (8, 24), (10, 25))           # the frayed end
    dots(a, "t_iron", 4, (8, 28), (10, 28))


def pie_flying(a):
    pie(a, 7, 6)


# ---- the water balloon on its tripwire -----------------------------------------------------------------------------------------

def pegs(a):
    post(a, 0, 25, 2, 31)
    post(a, 15, 26, 18, 31)
    dots(a, "t_wood", 5, (17, 29))


def balloon(a):
    ball(a, [8, 6, 25, 24], "t_green", 0.04)
    # bubbles in the water show through the skin
    dots(a, "t_green", 4, (15, 19), (19, 17), (20, 17), (19, 18), (17, 21))
    dots(a, "t_green", 0, (19, 17))
    # the shine: one bright patch, and a small one further round
    ell(a, [11, 8, 15, 12], "t_green", 0)
    dots(a, "t_cream", 0, (12, 9), (13, 9), (12, 10), (13, 10), (12, 11))
    dots(a, "t_green", 0, (21, 9), (22, 10), (22, 11))
    # the neck, gathered to its knot, and the rolled lip
    poly(a, [(15, 23), (18, 23), (17, 25), (16, 25)], "t_green", 2)
    dots(a, "t_green", 5, (15, 23), (17, 23), (17, 24))
    line(a, [(14, 26), (19, 26)], "t_green", 1)
    dots(a, "t_green", 0, (15, 26))
    dots(a, "t_green", 5, (18, 26), (19, 26))
    cord(a, [(15, 25), (18, 25)])


def balloon_set(a):
    pegs(a)
    cord(a, [(2, 28), (15, 28)])
    dots(a, "t_string", 0, (3, 27), (3, 29))            # the knot on the peg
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
            f = (x - 15.5) / (2 + (19 - y) * 0.3)
            a.put(x, y, mat, 4 if f < -0.75 else 0 if f < -0.35 else 4 if f < 0 else 1 if f < 0.4 else 2 if f < 0.8 else 5)
    line(a, [(10, 6), (21, 6)], "t_gold", 1, 2)
    dots(a, "t_gold", 0, (11, 6), (12, 6), (13, 5))
    dots(a, "t_gold", 5, (15, 6), (18, 6), (21, 6))
    for i, t in enumerate((4, 1, 2, 5)):                # the neck, with a band of foil
        box(a, [14 + i, 19, 14 + i, 23], "t_red", t)
        box(a, [14 + i, 20, 14 + i, 21], "t_gold", (0, 4, 1, 2)[i])


def hand_full(a):
    tube(a)
    ell(a, [12, 3, 19, 6], "t_purple", 1)               # the paper lid
    line(a, [(13, 4), (16, 3)], "t_purple", 0)
    dots(a, "t_purple", 2, (18, 5), (19, 4))
    line(a, [(16, 24), (16, 27)], "t_string", 1)
    dots(a, "t_string", 2, (16, 25))


def hand_spent(a):
    tube(a)
    line(a, [(12, 5), (19, 5)], "t_iron", 5, 2)         # the empty mouth
    line(a, [(12, 5), (8, 3), (7, 8), (9, 11)], "t_green", 1)
    dots(a, "t_green", 0, (8, 3), (7, 6))
    dots(a, "t_green", 2, (11, 5), (9, 11))
    line(a, [(19, 5), (23, 3), (24, 7), (22, 10)], "t_water", 1)
    dots(a, "t_water", 0, (23, 3), (24, 6))
    dots(a, "t_water", 2, (20, 5), (22, 10))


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
