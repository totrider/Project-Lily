"""Review sheet: the special wands (Design/weapon-sets.md): wands outside the sets, each with a spell of its own. Four are the wizard school's
kind (elder, holly, vine, one mended with tape), four are proposals (claw, star, peppermint, conjurer's).
Same rules as lily_arsenals: points left, grip on the middle row, three pixels thick where she holds it.
Usage: python -I lily_wands.py <out_dir>  -> wands.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import lily_arsenals as ar
import lily_hook as lh
from lily_arsenals import curve, path, shape
from lily_arsenals2 import collar, relief, tube
from lily_weapons2 import disc, line, rect, shaft

lh.MAT.update({
    "wz_elder": ("cbb8a0", "8e7a68", "5c4c44", "221a1a"),
    "wz_holly": ("e8a068", "b06038", "743824", "2c120c"),
    "wz_vine": ("f0d8a0", "c8a064", "8c683c", "36240f"),
    "wz_leaf": ("c8ec80", "6cae48", "38703a", "14301c"),
    "wz_ash": ("e8c890", "b88c54", "7e5a34", "30200f"),
    "wz_tape": ("ffffff", "dce4e4", "a4b0b8", "343c48"),
    "wz_yew": ("fff4dc", "dcc8a4", "a48c70", "3c2e28"),
    "wz_black": ("7c7890", "3a3648", "221e2c", "0e0c14"),
    "wz_white": ("ffffff", "f0ecf0", "b8b4c4", "3a3648"),
    "wz_gold": ("fff6b4", "f0c040", "b07c20", "442c0c"),
    "wz_pink": ("ffe4f0", "f890b8", "c45488", "4c1838"),
    "wz_red": ("ff9c8c", "e03c40", "98202c", "3c0c14"),
    "wz_green": ("c4ffb0", "54d468", "24884c", "0c3420"),
    "wz_ember": ("fffbd8", "ffc648", "f06c28", "5c1c12"),
    "wz_frost": ("ffffff", "c8f4ff", "6cbce8", "1c4470"),
    "wz_spark": ("ffffff", "d8b8ff", "9464e0", "34185c"),
})


def rod(a, p, q, w0, w1, mat):
    """A straight tapering stick from p to q."""
    n = int(math.hypot(q[0] - p[0], q[1] - p[1])) + 1
    relief(a, tube(a, [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)], (w0, w1)), mat)


FLOWER = (".11.11.", "1111111", "1112111", ".12221.", "1112111", "1111111", ".11.11.")


def flower(a, x, y, mat, eye):
    """A round flower with four notched petals, seven pixels across."""
    for r, row in enumerate(FLOWER):
        for k, ch in enumerate(row):
            if ch == "1":
                a.put(x + k - 3, y + r - 3, mat, 0 if r + k < 4 else 2 if r + k > 8 else 1)
            elif ch == "2":
                a.put(x + k - 3, y + r - 3, eye, 0 if (r, k) == (3, 3) else 1)


def glow(a, x, y, mat, r=1, rays=()):
    """A point of light at a wand's tip, with loose rays round it."""
    disc(a, x, y, r, mat, 1), a.put(x, y, mat, 0)
    for dx, dy in rays:
        a.put(x + dx, y + dy, mat, 1)


def grain(a, x0, x1, y, mat, every=5):
    """Lines of grain in the wood: short dark strokes."""
    for x in range(x0, x1, every):
        line(a, [(x, y), (x + every // 2, y)], mat, 2)


def z_elder(a):
    """The elder wand: clusters of round knobs down its length, each a little smaller than the last. It has had a lot of owners and it is counting."""
    c = a.h // 2
    rod(a, (4, c), (36, c), 1.6, 3, "wz_elder")
    for x, r in ((31, 3.4), (22, 2.8), (13, 2.2)):                                   # the knobs, in threes
        for dx, k in ((2.4, 0.72), (0, 1)):
            m = a.mask("ellipse", [round(x + dx - r * k), round(c - r * k), round(x + dx + r * k), round(c + r * k)])
            relief(a, m, "wz_elder")
        a.put(x, c, "wz_elder", 3), a.put(x + 1, c + 1, "wz_elder", 2), a.put(x - 1, c - 1, "wz_elder", 0)
    shaft(a, 35, 47, c, 1, "wz_elder")
    for x in (37, 40, 43, 46):                                                       # worn runes round the grip
        a.put(x, c, "wz_elder", 3), a.put(x + 1, c - 1, "wz_elder", 3)
    relief(a, a.mask("ellipse", [47, c - 3, 53, c + 3]), "wz_elder"), a.put(50, c, "wz_elder", 3)
    glow(a, 2, c, "wz_frost")


def z_holly(a):
    """The feather-core wand: warm holly wood, smooth from much holding. There is a hot feather inside, and it shows through a split."""
    c = a.h // 2
    rod(a, (4, c), (33, c), 1.6, 3.4, "wz_holly")
    split = curve((15, c), (21, c - 1), (28, c), 14)
    path(a, split, "wz_ember", 2), path(a, split[3:-3], "wz_ember", 1), path(a, split[6:-6], "wz_ember", 0)
    m = shape(a, [(31, c - 2), (35, c - 4), (39, c - 2), (39, c + 2), (35, c + 4), (31, c + 2)])      # a swelling like a root before the grip
    relief(a, m, "wz_holly")
    line(a, [(34, c - 1), (36, c + 1)], "wz_holly", 2)
    quill = curve((28, c - 2), (23, c - 4), (15, c - 8), 14)                                        # the feather's end has worked its way out
    relief(a, shape(a, quill + curve((15, c - 8), (20, c - 8), (28, c - 2), 10)), "wz_red")
    path(a, quill[:-2], "wz_ember", 1), a.put(17, c - 7, "wz_ember", 0), a.put(18, c - 7, "wz_ember", 0)
    shaft(a, 39, 51, c, 1, "wz_holly"), grain(a, 41, 51, c, "wz_holly")
    relief(a, a.mask("ellipse", [51, c - 2, 55, c + 2]), "wz_holly")
    glow(a, 2, c, "wz_ember")


def z_vine(a):
    """The vine wand: pale wood with a living vine wound round it, right up to the tip. It has read all the books and it is a bit smug."""
    c = a.h // 2
    rod(a, (4, c), (36, c), 1.8, 3.4, "wz_vine")
    turn = [(x, c + 2.8 * math.sin((x - 6) * 0.52) * (0.55 + 0.45 * (x - 6) / 30)) for x in np.arange(6, 37, 0.5)]
    for x, y in turn:                                                                # in front on the way down, behind on the way up
        if math.cos((x - 6) * 0.52) > -0.25:
            a.put(round(x), round(y), "wz_leaf", 1 if y < c else 2)
    for x, s in ((11, -1), (23, 1), (32, -1)):                                          # small leaves
        relief(a, shape(a, [(x, c + 3 * s), (x - 2, c + 6 * s), (x - 5, c + 6 * s), (x - 3, c + 3 * s)]), "wz_leaf")
        a.put(x - 2, c + 4 * s, "wz_leaf", 0)
    collar(a, 36, 38, c, 2, "wz_leaf")
    shaft(a, 39, 50, c, 1, "wz_vine")
    for x in range(40, 50, 3):
        line(a, [(x, c - 1), (x + 1, c + 1)], "wz_vine", 2)
    relief(a, tube(a, curve((51, c), (57, c), (55, c - 5), 12), (3, 1.4)), "wz_leaf")                  # the root curls up behind her hand
    glow(a, 2, c, "wz_leaf")


def z_tape(a):
    """The mended wand: it broke, and it was mended with tape and hope. Most of the magic comes out of the middle."""
    c = a.h // 2
    rod(a, (3, c - 6), (22, c - 2), 1.6, 3, "wz_ash")                               # the front half points a bit too high
    rod(a, (26, c), (36, c), 3, 3, "wz_ash")
    for x, y in ((23, c - 4), (24, c + 2), (26, c - 3)):                                        # splinters
        a.put(x, y, "wz_ash", 0)
    m = shape(a, [(20, c - 5), (25, c - 4), (30, c - 2), (30, c + 2), (24, c + 2), (19, c)])          # the tape, much too much of it
    relief(a, m, "wz_tape")
    for x in (22, 25, 28):
        line(a, [(x, c - 3), (x - 1, c + 1)], "wz_tape", 2)
    relief(a, shape(a, [(26, c + 2), (29, c + 2), (28, c + 6), (25, c + 7)]), "wz_tape")                 # its end came loose
    path(a, [(24, c - 6), (26, c - 8), (25, c - 9), (28, c - 11)], "wz_spark", 0)                     # and what leaks out
    path(a, [(20, c + 2), (18, c + 4), (19, c + 5), (16, c + 8)], "wz_spark", 1)
    a.put(29, c - 7, "wz_spark", 1), a.put(30, c - 7, "wz_spark", 1)
    shaft(a, 36, 48, c, 1, "wz_ash"), grain(a, 38, 48, c, "wz_ash")
    collar(a, 35, 36, c, 2, "wz_ash"), collar(a, 48, 50, c, 2, "wz_ash")
    glow(a, 2, c - 6, "wz_spark")


def z_claw(a):
    """The claw wand: pale, thin and crooked, with a grip like a talon. She is fairly sure it hisses. Nobody says whose it was."""
    c = a.h // 2
    relief(a, tube(a, curve((3, c - 1), (14, c + 2), (24, c - 1), 16) + curve((25, c - 1), (30, c - 2), (36, c), 10), (1.2, 3.4)), "wz_yew")
    for x in (9, 16, 23, 29):                                                        # joints, like a finger's
        ys = np.nonzero(a.mat[:, x] != "")[0]
        a.put(x, ys.min() - 1, "wz_yew", 1), a.put(x, ys.max(), "wz_yew", 3), a.put(x + 1, ys.max(), "wz_yew", 2)
    shaft(a, 36, 47, c, 1, "wz_yew")
    for x in (38, 42, 46):
        line(a, [(x, c - 1), (x, c + 1)], "wz_yew", 2)
    hook = curve((47, c), (56, c - 1), (54, c + 8), 18)
    relief(a, tube(a, hook, (4, 1.4)), "wz_yew")
    relief(a, tube(a, hook[-7:], (2.2, 1.2)), "wz_black")                                        # the nail
    relief(a, shape(a, [(34, c + 2), (38, c + 2), (34, c + 6), (32, c + 6)]), "wz_yew")               # a spur in front of her fingers
    glow(a, 2, c - 1, "wz_green", 1)


def z_star(a):
    """The star wand: a big gold star on a pink stick, with a ribbon (RIBBON). You have to say the words, and she has added some."""
    c = a.h // 2
    cx, R = 12, 11
    ring = [(cx + (R if k % 2 == 0 else R * 0.45) * math.cos(math.pi + k * math.pi / 5), c + (R if k % 2 == 0 else R * 0.45) * math.sin(math.pi + k * math.pi / 5)) for k in range(10)]
    m = shape(a, ring)
    relief(a, m, "wz_gold")
    for k in range(0, 10, 2):                                                        # every arm folded down its middle
        path(a, [(cx, c), (cx + (R - 3) * math.cos(math.pi + k * math.pi / 5), c + (R - 3) * math.sin(math.pi + k * math.pi / 5))], "wz_gold", 0 if k in (0, 2, 4) else 2)
    disc(a, cx, c, 2.6, "wz_pink", 2), disc(a, cx, c, 1.8, "wz_pink", 1), a.put(cx - 1, c - 1, "wz_pink", 0)
    shaft(a, 22, 36, c, 1, "wz_pink")
    for x in range(24, 36, 4):
        line(a, [(x, c - 1), (x + 2, c + 1)], "wz_white", 1)
    for s in (-1, 1):                                                               # the bow under the star
        relief(a, shape(a, [(24, c + s), (20, c + 5 * s), (24, c + 7 * s), (28, c + 5 * s)]), "wz_pink")
    disc(a, 24, c, 1.5, "wz_gold", 1), a.put(24, c - 1, "wz_gold", 0)
    collar(a, 36, 37, c, 2, "wz_gold"), shaft(a, 38, 49, c, 1, "wz_white")
    relief(a, a.mask("ellipse", [49, c - 3, 55, c + 3]), "wz_gold"), a.put(52, c, "wz_pink", 1), a.put(51, c, "wz_pink", 0)


def ribbon(a):
    """The two tails of the star wand's bow."""
    for pts in (curve((4, 0), (7, 8), (2, 17), 12), curve((5, 0), (4, 7), (8, 14), 12)):
        relief(a, tube(a, pts, (1.4, 2.6)), "wz_pink")


def z_mint(a):
    """The peppermint wand: a sharpened candy cane. It gets shorter every time she thinks hard about a spell."""
    c = a.h // 2
    cane = curve((4, c + 7), (3, c - 7), (15, c - 6), 20) + curve((15, c - 6), (21, c - 5), (24, c), 10) + [(x, c) for x in range(25, 39)]
    m = tube(a, cane, 4)
    relief(a, m, "wz_white")
    done, pts = 0.0, []                                                              # red stripes across the cane, square to its bend
    for p, q in zip(cane, cane[1:]):
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) * 3))
        for k in range(n):
            pts.append((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n, done + math.hypot(q[0] - p[0], q[1] - p[1]) * k / n))
        done += math.hypot(q[0] - p[0], q[1] - p[1])
    for y, x in zip(*np.nonzero(m)):
        d = min(pts, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
        if (d[2] + (y - c if x > 20 else 0) * 0.8) % 7 < 3.4:
            a.put(x, y, "wz_red", a.tone[y, x])
    a.mat[c + 5:c + 11, 1:7] = ""                                                      # a bite out of the end
    a.put(3, c + 5, "wz_white", 0), a.put(5, c + 5, "wz_red", 1), a.put(4, c + 5, "wz_white", 1)
    for x, y in ((8, c + 6), (9, c + 6), (6, c + 8), (7, c + 8)):                              # crumbs
        a.put(x, y, "wz_white", 1)
    shaft(a, 39, 50, c, 1, "wz_green")                                                    # a paper wrapper to hold it by
    for x in range(40, 50, 3):
        line(a, [(x, c - 1), (x, c + 1)], "wz_green", 2)
    relief(a, shape(a, [(50, c - 1), (55, c - 4), (54, c), (55, c + 4), (50, c + 1)]), "wz_green")          # and its twist


def z_conjurer(a):
    """The conjurer's wand: black with white ends, and flowers fall out of it when nobody asked. She does not know where the rabbit is."""
    c = a.h // 2
    shaft(a, 14, 49, c, 1, "wz_black")
    rect(a, [12, c - 1, 18, c + 1], "wz_white", 1), line(a, [(12, c - 1), (18, c - 1)], "wz_white", 0), line(a, [(12, c + 1), (18, c + 1)], "wz_white", 2)
    rect(a, [47, c - 1, 53, c + 1], "wz_white", 1), line(a, [(47, c - 1), (53, c - 1)], "wz_white", 0), line(a, [(47, c + 1), (53, c + 1)], "wz_white", 2)
    line(a, [(20, c - 1), (45, c - 1)], "wz_black", 0)
    for x, y in ((9, c - 6), (6, c), (9, c + 6)):                                        # the stalks
        path(a, [(12, c), (x, y)], "wz_leaf", 2)
    for s in (-1, 1):                                                               # a leaf on either side
        relief(a, shape(a, [(12, c + 3 * s), (15, c + 6 * s), (19, c + 6 * s), (16, c + 3 * s)]), "wz_leaf")
    flower(a, 9, c - 8, "wz_red", "wz_gold"), flower(a, 9, c + 8, "wz_spark", "wz_gold"), flower(a, 5, c, "wz_gold", "wz_red")


ar.HANGS.update({"z_star": ((24, 20), ribbon, (11, 20), (4, 0))})

WANDS = [
    ("Z1  knobbly elder wand", z_elder, (56, 19), (41, 9), 30, "casts: cold white light"),
    ("Z2  feather-core wand", z_holly, (58, 23), (45, 11), 30, "casts: a small fiery bird"),
    ("Z3  vine wand", z_vine, (60, 21), (45, 10), 30, "casts: a green tangle that holds"),
    ("Z4  mended wand", z_tape, (53, 27), (42, 13), 30, "casts: something, somewhere (misfires)"),
    ("Z5  claw wand (proposal)", z_claw, (59, 25), (41, 12), 30, "casts: sickly green light"),
    ("Z6  star wand (proposal)", z_star, (58, 27), (43, 13), 30, "casts: stars and hearts"),
    ("Z7  peppermint wand (proposal)", z_mint, (58, 25), (44, 12), 30, "casts: sweets, and she eats the ammo"),
    ("Z8  conjurer's wand (proposal)", z_conjurer, (56, 29), (41, 14), 30, "casts: flowers, cards, no rabbit"),
]


# ---- in the game: id -> its row above, its spell's glow and heart (the same list as DartWindow.Spells) -------------------------------------
_ROWS = {"w_elder_wand": (0, "8cd4ff", "f4fcff"), "w_feather_wand": (1, "ff8c28", "ffe070"), "w_vine_wand": (2, "6cae48", "c8ec80"),
         "w_mended_wand": (3, "9464e0", "ecdcff"), "w_claw_wand": (4, "40c858", "d0ffb8"), "w_star_wand": (5, "f0c040", "fff6b4"),
         "w_mint_wand": (6, "e03c40", "ffffff"), "w_conjurer_wand": (7, "d8b8ff", "ffffff")}
WEAPONS = [(i, WANDS[k][0].split("  ")[1].replace(" (proposal)", ""), *WANDS[k][1:5]) for i, (k, _, _) in _ROWS.items()]
CASTERS = {i: (g, c) for i, (_, g, c) in _ROWS.items()}
IDS = set(_ROWS)
import lily_sets

_ribbon = lily_sets._part(ribbon, (11, 20), (4, 0))
HANGING = {"w_star_wand": ((24, 20), _ribbon[0], 0, "ar_red", _ribbon[1], "cord")}                    # a cloth: the picture itself bends


def type_of(weapon):
    return "wand" if weapon in IDS else None


def main(out):
    os.makedirs(out, exist_ok=True)
    im = ar.panel("SPECIAL WANDS, draft  (four times art size, then in her hand; all held in one hand)", WANDS)
    im.save(os.path.join(out, "wands.png"))
    print(im.size)


if __name__ == "__main__":
    main(sys.argv[1])
