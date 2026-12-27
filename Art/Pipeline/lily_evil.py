"""Three horror-and-pirate homages, original pixel art: a swirly fruit, a book with a face (both 21 x 21 finds) and a saw
she wears over her hand (a weapon on lily_finds' 58 x 31 canvas: pointing left, the grip row in the middle).
lily_finds registers them (FINDS in its finds, WEAPON in its weapons); the materials are lily_finds' own."""

CY = 15


def disc(a, cx, cy, rx, ry):
    import math
    pts = [(int(round(cx + rx * math.cos(t / 24 * math.tau))), int(round(cy + ry * math.sin(t / 24 * math.tau)))) for t in range(24)]
    return a.mask("poly", pts)


def swirl_fruit(a):
    """A round purple fruit covered in curls, with a curled stalk."""
    a.fill(disc(a, 10, 12, 8, 7), "purple", 1)
    for x, y in ((6, 8), (7, 7), (8, 7), (5, 9), (5, 10)):          # the shine
        a.put(x, y, "purple", 0)
    for x, y in ((16, 14), (15, 16), (14, 17), (12, 18), (10, 18), (8, 17), (17, 12)):
        a.put(x, y, "purple", 2)
    # the curls: each a small spiral in the dark line tone
    curl = ((0, 0), (1, 0), (1, 1), (0, 2), (-1, 2), (-2, 1), (-2, 0), (-1, -1), (0, -2), (1, -2))
    for cx, cy in ((8, 11), (14, 10), (11, 15)):
        for dx, dy in curl:
            a.put(cx + dx, cy + dy, "purple", 3)
    for x, y in ((10, 5), (10, 4), (10, 3), (11, 2), (12, 2), (13, 3), (12, 4)):     # the stalk, curled over
        a.put(x, y, "green", 2)
    a.fill(a.mask("poly", [(5, 3), (8, 3), (9, 5), (7, 5)]), "green", 1)             # one leaf


def grim_book(a):
    """An old book bound in something leathery, with a face on its cover."""
    a.fill(a.mask("rect", [4, 2, 17, 18]), "brown", 1)
    for y in range(2, 19):
        a.put(4, y, "brown", 0), a.put(5, y, "brown", 2)             # the spine
    for y in range(4, 18):
        a.put(17, y, "cream", 1 if y % 2 else 2)                     # the pages' edge
    for x in range(6, 16):                                           # the brow, heavy and raised
        a.put(x, 5, "brown", 0)
    for ex in (7, 12):                                               # two sunken eyes, one lid lower
        for x, y in ((ex, 7), (ex + 1, 7), (ex + 2, 7), (ex, 8), (ex + 1, 8), (ex + 2, 8)):
            a.put(x, y, "brown", 3)
        a.put(ex + 1, 8, "gold", 1)
    for x, y in ((11, 9), (11, 10), (10, 11)):                       # the nose
        a.put(x, y, "brown", 2)
    for x in range(7, 16):                                           # the mouth, wide, with teeth
        a.put(x, 13, "brown", 3), a.put(x, 15, "brown", 3)
        a.put(x, 14, "cream" if x % 2 else "brown", 1 if x % 2 else 3)
    for x, y in ((6, 3), (16, 3), (6, 17), (16, 17)):                # brass corners
        a.put(x, y, "bronze", 0)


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
