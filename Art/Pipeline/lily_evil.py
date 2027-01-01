"""Horror-and-pirate homages, original pixel art: curled fruits and a book with a face (21 x 21 finds) and a saw
she wears over her hand (a weapon on lily_finds' 58 x 31 canvas: pointing left, the grip row in the middle).
lily_finds registers them (FINDS in its finds); the materials are lily_finds' own."""

import lily_hook as lh

CY = 15


def disc(a, cx, cy, rx, ry):
    import math
    pts = [(int(round(cx + rx * math.cos(t / 24 * math.tau))), int(round(cy + ry * math.sin(t / 24 * math.tau)))) for t in range(24)]
    return a.mask("poly", pts)


# Curls of different sizes, so no fruit is one stamp repeated; each can be turned or mirrored.
BIG = [".cccc..", "c....c.", "c.cc..c", "c.c.c.c", "c..cc.c", ".c....c", "..cccc."]
MID = [".ccc.", "c...c", "c.c.c", "c..cc", ".cc.."]
HOOK = [".cc", "c.c", "c.."]


def turn(shape, quarter=0, mirror=False):
    rows = [r[::-1] for r in shape] if mirror else list(shape)
    for _ in range(quarter):
        rows = ["".join(col) for col in zip(*rows[::-1])]
    return rows


def mark(a, body, mat, tone, shape, x0, y0):
    for dy, row in enumerate(shape):
        for dx, c in enumerate(row):
            x, y = x0 + dx, y0 + dy
            if c == "c" and 0 <= x < a.w and 0 <= y < a.h and body[y, x]:
                a.put(x, y, mat, tone)


def shaded(a, body, mat, light=(6, 9), reach=100):
    """Fills a fruit's body and shades the side away from the light."""
    a.fill(body, mat, 1)
    for y in range(a.h):
        for x in range(a.w):
            if body[y, x] and (x - light[0]) ** 2 + (y - light[1]) ** 2 > reach:
                a.put(x, y, mat, 2)


def stalk(a, pts, mat="green"):
    for x, y in pts:
        a.put(x, y, mat, 1)


def swirl_fruit(a):
    """A round purple fruit covered in curls of all sizes, with a curled stalk."""
    body = disc(a, 10, 13, 9, 7)
    shaded(a, body, "purple")
    mark(a, body, "purple", 0, BIG, 4, 8)
    mark(a, body, "purple", 0, turn(MID, 1), 12, 7)
    mark(a, body, "purple", 0, turn(HOOK, 2), 2, 9)
    mark(a, body, "purple", 0, turn(MID, 3, True), 12, 13)
    mark(a, body, "purple", 0, turn(HOOK, 1), 3, 15)
    mark(a, body, "purple", 0, HOOK, 9, 17)
    mark(a, body, "purple", 0, turn(HOOK, 3), 16, 11)
    stalk(a, [(10, 5), (10, 4), (10, 3), (9, 2), (8, 2), (7, 2), (6, 2), (5, 3), (5, 4), (6, 4),
              (11, 2), (12, 2), (13, 2), (14, 1), (15, 1), (16, 1), (17, 2)])


# One flame of the flame fruit's skin: a long tip curling over, a side lick, a round foot.
FLAME = [
    "....##.",
    "...##..",
    "..##...",
    "..###..",
    "#.####.",
    "##.###.",
    "######.",
    "#######",
    ".#####.",
    "..###..",
]
# where the flames sit (top left corners), painted in this order so each lies over the ones before; True = mirrored
FLAMES = [(1, 4, False), (13, 4, True), (7, 6, False), (-1, 10, False), (15, 10, True), (4, 12, False), (10, 12, True)]


def flame_fruit(a):
    """A round fruit whose skin is flames that curl and twist against each other, orange showing between them."""
    body = disc(a, 10, 13, 9, 7)
    a.fill(body, "orange", 2)
    for x0, y0, mirrored in FLAMES:
        rows = [r[::-1] for r in FLAME] if mirrored else FLAME
        cells = {(x0 + dx, y0 + dy): dy for dy, row in enumerate(rows) for dx, c in enumerate(row) if c == "#"}
        for (x, y), dy in cells.items():
            if not (0 <= x < a.w and 0 <= y < a.h) or not (body[y, x] or y < 9):
                continue
            k = dy / len(rows)                                       # red tip, orange waist, yellow foot
            mat, tone = ("ruby", 1) if k < .4 else ("orange", 1) if k < .7 else ("gold", 1)
            if k < .7 and any((x + i, y) not in cells for i in (-1, 1)):
                mat, tone = "ruby", 2
            a.put(x, y, mat, tone)
    stalk(a, [(10, 5), (10, 4), (10, 3), (9, 2), (8, 1), (7, 1), (6, 2), (6, 3), (7, 3), (11, 2), (12, 1), (13, 1),
              (14, 2), (14, 3), (13, 3)], "aqua")


def heart_fruit(a):
    """A heart-shaped red fruit with one great curl on it."""
    body = a.mask("poly", [(10, 8), (12, 5), (15, 5), (18, 7), (19, 10), (17, 14), (13, 17), (10, 20), (7, 17),
                           (3, 14), (1, 10), (2, 7), (5, 5), (8, 5)])
    shaded(a, body, "ruby", light=(6, 9), reach=80)
    great = [".ccccccc..", "c.......c.", "c..cccc..c", "c.c....c.c", "c.c.cc.c.c", "c.c..c.c.c", ".c.cc..c.c",
             "..c...c..c", "...ccc..c."]
    mark(a, body, "ruby", 0, great, 5, 8)
    for x, y in ((4, 7), (5, 7), (4, 8)):                            # the shine
        a.put(x, y, "ruby", 0)
    stalk(a, [(10, 6), (10, 5), (10, 4), (10, 3), (9, 3), (8, 3), (7, 3), (6, 2), (5, 2), (4, 3), (4, 4), (5, 4),
              (11, 3), (12, 3), (13, 3), (14, 2), (15, 2)])


def pear_fruit(a):
    """A pale pear with thin curled lines and a purple stalk."""
    body = disc(a, 10, 15, 7, 5) | disc(a, 10, 8, 3, 3) | a.mask("poly", [(7, 8), (13, 8), (16, 13), (4, 13)])
    shaded(a, body, "quartz", light=(7, 10), reach=50)
    mark(a, body, "quartz", 3, turn(HOOK, 1, True), 8, 6)
    mark(a, body, "quartz", 3, MID, 5, 11)
    mark(a, body, "quartz", 3, turn(HOOK, 3), 12, 10)
    mark(a, body, "quartz", 3, turn(MID, 2, True), 11, 15)
    mark(a, body, "quartz", 3, turn(HOOK, 2), 4, 17)
    stalk(a, [(10, 4), (10, 3), (10, 2), (9, 2), (8, 2), (7, 2), (6, 2), (5, 1), (4, 1), (3, 2),
              (11, 2), (12, 2), (13, 2), (14, 3), (15, 3), (16, 2), (16, 1), (15, 1)], "purple")


def flower_fruit(a):
    """A fruit that is one round flower: two rings of pointed petals round a curl."""
    import math
    def petals(count, turn, inner, outer, spread, mat_tone):
        for k in range(count):
            t = k / count * math.tau + turn
            at = lambda r, d: (int(round(10 + r * math.cos(t + d))), int(round(12 + r * math.sin(t + d))))
            m = a.mask("poly", [(10, 12), at(inner, -spread), at(outer, 0), at(inner, spread)])
            a.fill(m, "pink", mat_tone)
            a.put(*at(outer - 1, 0), "pink", 0)
            a.put(*at(inner, spread), "pink", 3), a.put(*at(inner - 1, spread), "pink", 3)
    petals(8, 0.0, 7.0, 9.0, 0.42, 2)
    petals(8, math.pi / 8, 6.0, 8.0, 0.42, 1)
    petals(6, 0.0, 4.0, 5.2, 0.55, 0)
    for x, y in ((9, 10), (10, 10), (11, 10), (12, 11), (12, 12), (11, 13), (10, 14), (9, 14), (8, 13), (8, 12), (9, 12), (10, 12)):
        a.put(x, y, "gold", 1)
    stalk(a, [(10, 3), (10, 2), (10, 1), (9, 1), (8, 1), (7, 1), (6, 0), (11, 1), (12, 1), (13, 0), (14, 0)])


# The cover, pixel by pixel: a warped hide with a face pushed up into it. h / b / s / l = the hide from its lit ridges to
# the creases, k = the hollows (eyes, nose, the screaming mouth).
GRIM = [
    "lllllllllllllll",
    "lhbbbsbbbsbbbhl",
    "lbhbbbsbsbbbhbl",
    "lsbhhhbsbbbhbsl",
    "lbhlllhsbhhhbbl",
    "lbhkkklbhlllhsl",
    "lsbhkklbhlkklbl",
    "lbbbhhbsbhlklbl",
    "lssbbbskbbhhbsl",
    "lbbbsbkkbsbbbbl",
    "lsbhhhhhhhbsbsl",
    "lbhllllllhhbbbl",
    "lhlkkkkkklbhsbl",
    "lbhlkkkkkklbbsl",
    "lsbhllkkkklhbbl",
    "lbsbhhlkkklbhsl",
    "lbhsbbhlkklhbbl",
    "lhbbsbbhllhbshl",
    "lllllllllllllll",
]


def grim_book(a):
    """An old book bound in wrinkled hide, with a screaming face pushed up out of its cover."""
    lh.MAT["hide"] = ("b86a38", "844422", "64301a", "2a1208")
    for y, row in enumerate(GRIM):
        for x, c in enumerate(row):
            if c == "k":
                a.put(x + 3, y + 1, "pitch" if "pitch" in lh.MAT else "hide", 3)
            else:
                a.put(x + 3, y + 1, "hide", "hbsl".index(c))
    for y in range(3, 19):                                           # the pages' edge showing along the right
        a.put(18, y, "cream", 2 if y % 2 else 3)


FINDS = [("swirl_fruit", "swirly fruit", swirl_fruit), ("grim_book", "grim book", grim_book),
         ("flame_fruit", "flame fruit", flame_fruit), ("heart_fruit", "heart fruit", heart_fruit),
         ("pear_fruit", "pear fruit", pear_fruit), ("flower_fruit", "flower fruit", flower_fruit)]
