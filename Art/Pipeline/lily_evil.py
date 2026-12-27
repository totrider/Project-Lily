"""Three horror-and-pirate homages, original pixel art: a swirly fruit, a book with a face (both 21 x 21 finds) and a saw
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


FINDS = [("swirl_fruit", "swirly fruit", swirl_fruit), ("grim_book", "grim book", grim_book)]
# as lily_finds.WEAPONS: id, label, drawing, canvas, where her (hidden) fist is, how far it is tipped up on the sheet
WEAPON = ("w_saw_hand", "Saw hand", w_saw_hand, (58, 31), (55, CY), 20)
