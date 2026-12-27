"""Horror-and-pirate homages, original pixel art: curled fruits and a book with a face (21 x 21 finds) and a saw
she wears over her hand (a weapon on lily_finds' 58 x 31 canvas: pointing left, the grip row in the middle).
lily_finds registers them (FINDS in its finds, WEAPON in its weapons); the materials are lily_finds' own."""

import lily_hook as lh

CY = 15


def disc(a, cx, cy, rx, ry):
    import math
    pts = [(int(round(cx + rx * math.cos(t / 24 * math.tau))), int(round(cy + ry * math.sin(t / 24 * math.tau)))) for t in range(24)]
    return a.mask("poly", pts)


# One curl, and where the curls sit on the fruit (top left corners).
CURL = [".ccc.", "c...c", "c.c.c", "c..cc", ".cc.."]
CURLS = [(4, 7), (11, 6), (1, 12), (8, 13), (14, 11)]
# the stalk: up from the top, then along, its two ends curled (as columns and rows)
STALK = [(10, 5), (10, 4), (10, 3), (9, 2), (8, 2), (7, 2), (6, 2), (5, 3), (5, 4), (6, 4),
         (11, 2), (12, 2), (13, 2), (14, 1), (15, 1), (16, 1), (17, 2)]


def swirl_fruit(a):
    """A round purple fruit covered in curls, with a curled stalk."""
    body = disc(a, 10, 13, 9, 7)
    a.fill(body, "purple", 1)
    for y in range(a.h):
        for x in range(a.w):
            if body[y, x] and (x - 6) ** 2 + (y - 9) ** 2 > 100:          # the side away from the light
                a.put(x, y, "purple", 2)
    for cx, cy in CURLS:
        for dy, row in enumerate(CURL):
            for dx, c in enumerate(row):
                x, y = cx + dx, cy + dy
                if c == "c" and body[y, x]:
                    a.put(x, y, "purple", 0 if (x - 6) ** 2 + (y - 9) ** 2 <= 100 else 1)
    for x, y in STALK:
        a.put(x, y, "green", 1)


def curled(a, body, mat, curls, light=(6, 9), reach=100):
    """Fills a fruit's body, shades the side away from the light and lays the curls on it (top left corners)."""
    a.fill(body, mat, 1)
    far = lambda x, y: (x - light[0]) ** 2 + (y - light[1]) ** 2 > reach
    for y in range(a.h):
        for x in range(a.w):
            if body[y, x] and far(x, y):
                a.put(x, y, mat, 2)
    for cx, cy in curls:
        for dy, row in enumerate(CURL):
            for dx, c in enumerate(row):
                x, y = cx + dx, cy + dy
                if c == "c" and 0 <= x < a.w and 0 <= y < a.h and body[y, x]:
                    a.put(x, y, mat, 1 if far(x, y) else 0)


def stalk(a, pts, mat="green"):
    for x, y in pts:
        a.put(x, y, mat, 1)


def flame_fruit(a):
    """A round orange fruit whose top breaks into tongues of flame."""
    body = a.mask("poly", [(2, 13), (3, 9), (2, 5), (5, 8), (7, 4), (9, 8), (11, 5), (13, 8), (16, 4), (16, 9),
                           (19, 6), (18, 13), (16, 17), (12, 19), (8, 19), (4, 17)])
    curled(a, body, "orange", [(4, 10), (11, 9), (7, 14), (13, 14)])
    stalk(a, [(10, 5), (10, 4), (10, 3), (10, 2), (9, 1), (8, 1), (7, 2), (11, 2), (12, 2), (13, 1), (14, 1), (15, 2)], "aqua")


def heart_fruit(a):
    """A heart-shaped red fruit."""
    body = a.mask("poly", [(10, 8), (12, 5), (15, 5), (18, 7), (19, 10), (17, 14), (13, 17), (10, 20), (7, 17),
                           (3, 14), (1, 10), (2, 7), (5, 5), (8, 5)])
    curled(a, body, "ruby", [(3, 7), (12, 7), (7, 11), (13, 12)])
    stalk(a, [(10, 6), (10, 5), (10, 4), (10, 3), (9, 3), (8, 3), (7, 3), (6, 2), (5, 2), (4, 3), (4, 4), (5, 4),
              (11, 3), (12, 3), (13, 3), (14, 2), (15, 2)])


def mushroom_fruit(a):
    """A fruit shaped like a mushroom: a flat-bottomed red dome on a tall, fat, pale stem."""
    foot = a.mask("poly", [(7, 11), (13, 11), (13, 14), (15, 17), (15, 19), (13, 20), (7, 20), (5, 19), (5, 17), (7, 14)])
    curled(a, foot, "cream", [(8, 14)], light=(7, 15), reach=40)
    cap = a.mask("poly", [(0, 11), (0, 9), (2, 6), (5, 4), (8, 3), (12, 3), (15, 4), (18, 6), (20, 9), (20, 11)])
    curled(a, cap, "ruby", [(2, 6), (8, 4), (14, 6)])
    for x in range(1, 20):                                           # the shaded underside of the cap, over the stem
        a.put(x, 11, "ruby", 3)
    for x in range(7, 14):
        a.put(x, 12, "cream", 2)
    stalk(a, [(10, 2), (10, 1), (9, 1), (8, 1), (7, 1), (6, 0), (5, 0), (11, 1), (12, 1), (13, 0), (14, 0)])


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


def w_saw_hand(a):
    """A saw that goes on over her hand: a toothed bar, an orange motor, and a steel cuff where the hand disappears."""
    a.fill(a.mask("poly", [(8, CY - 2), (10, CY - 4), (34, CY - 4), (34, CY + 4), (10, CY + 4), (8, CY + 2)]), "iron", 1)    # the bar
    for x in range(10, 34):
        a.put(x, CY - 3, "iron", 0)
        a.put(x, CY + 3, "iron", 2)
    for x in range(13, 32):
        a.put(x, CY, "iron", 3)                                      # the slot down its middle
    for x in range(10, 34, 3):                                       # the teeth, above and below, raked forward
        for y in (CY - 5, CY + 5):
            a.put(x, y, "tin", 2), a.put(x + 1, y, "tin", 1)
        a.put(x, CY - 6, "tin", 3), a.put(x, CY + 6, "tin", 3)
    for y in (CY - 1, CY + 1):
        a.put(7, y, "tin", 2)                                        # the teeth round the nose
    a.fill(a.mask("poly", [(33, CY - 7), (43, CY - 7), (46, CY - 5), (46, CY + 6), (33, CY + 6)]), "orange", 1)                 # the motor
    for x in range(34, 43):
        a.put(x, CY - 6, "orange", 0)
        a.put(x, CY + 5, "orange", 2)
    for x in (36, 38, 40):                                           # cooling slots
        for y in range(CY - 2, CY + 3):
            a.put(x, y, "orange", 3)
    for x, y in ((41, CY - 8), (42, CY - 9), (43, CY - 9), (44, CY - 8)):
        a.put(x, y, "leather", 1)                                    # the starter cord's handle
    a.fill(a.mask("poly", [(45, CY - 5), (53, CY - 4), (55, CY - 2), (55, CY + 3), (53, CY + 5), (45, CY + 5)]), "tin", 1)   # the cuff
    for x in range(46, 54):
        a.put(x, CY - 4, "tin", 0)
        a.put(x, CY + 4, "tin", 2)
    for y in range(CY - 4, CY + 5):
        a.put(48, y, "leather", 1), a.put(52, y, "leather", 2)       # two straps
    a.put(50, CY - 2, "bronze", 0), a.put(50, CY + 2, "bronze", 0)


FINDS = [("swirl_fruit", "swirly fruit", swirl_fruit), ("grim_book", "grim book", grim_book),
         ("flame_fruit", "flame fruit", flame_fruit), ("heart_fruit", "heart fruit", heart_fruit),
         ("mushroom_fruit", "mushroom fruit", mushroom_fruit), ("flower_fruit", "flower fruit", flower_fruit)]
# as lily_finds.WEAPONS: id, label, drawing, canvas, where her (hidden) fist is, how far it is tipped up on the sheet
WEAPON = ("w_saw_hand", "Saw hand", w_saw_hand, (58, 31), (55, CY), 20)
