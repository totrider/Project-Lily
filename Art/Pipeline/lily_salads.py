"""Dishes that need no forged tool (Design/cooking.md): bowls she borrows, what is heaped in them, food on a stick and sushi. 17 x 17.
A salad is a heap laid into any bowl: bowl's back, heap, bowl's front. Usage: python -I lily_salads.py <out_dir> writes the game's pictures; with --sheet the review sheets
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lily_pixels import MAT, Canvas, ell, line, poly, rect, rgb

MAT.update({
    "s_wood": ("e0a868", "b87c40", "8a5628", "3c220e"),
    "s_steel": ("ffffff", "c4ced8", "8490a0", "343c48"),
    "s_rust": ("e08850", "b05a2c", "7c3a1a", "34160a"),
    "s_coco": ("a87850", "7c5030", "54321c", "28160a"),
    "s_flesh": ("ffffff", "f8f0e0", "d8c8a8", "7a6440"),
    "s_iron": ("b4bcc8", "808a98", "586270", "20262e"),
    "s_brass": ("ffe890", "e0b040", "a87820", "4c3208"),
    "s_silver": ("ffffff", "dce6f4", "a0b0cc", "3c4868"),
    "s_gem": ("ffffff", "a8ecff", "58b8ec", "1c5c94"),
    "s_bone": ("fffaec", "ecdfc0", "c4b088", "5c4828"),
    "s_leaf": ("a8e860", "64bc38", "3c8424", "143c0c"),
    "s_pale": ("e0f8a0", "acd868", "74a83c", "2c5010"),
    "s_tom": ("ff9080", "e4382c", "a41c18", "4c0808"),
    "s_car": ("ffc070", "f48420", "b85808", "5a2602"),
    "s_oni": ("f4c4e4", "bc58a4", "84307c", "3a0a30"),
    "s_spud": ("fff0b8", "ecd080", "bc9448", "584018"),
    "s_mayo": ("ffffff", "f8f4e4", "d8ceb0", "807050"),
    "s_mel": ("ffb0a8", "f06464", "b83c48", "580c1c"),
    "s_ban": ("fff8b0", "fcdc4c", "cc9c18", "5c4004"),
    "s_ber": ("ff8098", "e02848", "a00c2c", "4a0212"),
    "s_ora": ("ffd070", "fc9c18", "c46c04", "603000"),
    "s_fish": ("ffd4b4", "f89870", "d06844", "682c18"),
    "s_sear": ("f8cc90", "d89850", "a06428", "4c2a0c"),
    "s_fillet": ("fffaf0", "f4e0c4", "d0a878", "6a4424"),
    "s_corn": ("fff090", "fccc30", "cc9010", "5c3c00"),
    "s_dough": ("fff0c4", "f0d494", "c8a05c", "745028"),
    "s_baked": ("fcd088", "dc9840", "a86420", "50280a"),
    "s_burnt": ("70605c", "40322e", "241a18", "0c0808"),
    "s_nori": ("4c7058", "28443a", "182c28", "081412"),
    "s_weed": ("8cd070", "448c44", "28602c", "0c2c14"),
    "s_rice": ("ffffff", "f8f8f4", "d4d8dc", "70787c"),
    "s_board": ("e8bc80", "c89454", "986434", "44280e"),
    "s_lava": ("fff090", "ff8418", "d03008", "500c00"),
    "s_void": ("e0a8ff", "8c44dc", "4c1c98", "140434"),
    "s_slime": ("e0ff90", "88e030", "4ca010", "184404"),
    "s_glow": ("ffffff", "fff4a0", "f8d048", "a07810"),
})
S = 17


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


def dots(cv, mat, tone, *pts):
    for x, y in pts:
        cv.px[y, x] = col(mat, tone)


def flat(cv, mask, mat, tone=1):
    cv.px[mask] = col(mat, tone)


# ---- bowls: back(cv) = what is behind the food, front(cv) = what is before it. The opening is the same in all of them. -----------------
OPEN = ell(1, 6, 15, 10)
LOWER = rect(0, 9, 16, 16)
FRONT_EDGE = OPEN & ~ell(1, 5, 15, 9)
ROUND = (poly((1, 8), (15, 8), (14, 12), (11, 15), (5, 15), (2, 12)) & rect(0, 8, 16, 16)) & ~(OPEN & ~FRONT_EDGE)


def back(rim, inside, tone=2):
    def draw(cv):
        flat(cv, OPEN, rim, 3)
        flat(cv, ell(2, 7, 14, 10), inside, tone)
    return draw


def shell(cv, mat, mask=ROUND):
    cv.paint(mask, mat)


def lip(cv, mat, tone=0):
    """The front edge of the rim, a lit line."""
    flat(cv, FRONT_EDGE & rect(2, 0, 14, 16), mat, tone)


def wood(cv):
    shell(cv, "s_wood")
    lip(cv, "s_wood")
    dots(cv, "s_wood", 2, (4, 12), (5, 12), (6, 12), (9, 13), (10, 13), (11, 12), (12, 12), (8, 12))
    dots(cv, "s_wood", 0, (4, 11), (5, 13))


def steel(cv):
    shell(cv, "s_steel")
    lip(cv, "s_steel")
    dots(cv, "s_steel", 0, (4, 11), (4, 12), (5, 13), (5, 12))
    dots(cv, "s_steel", 2, (8, 12), (9, 12), (10, 12), (9, 13), (10, 13), (11, 11), (12, 11))
    dots(cv, "s_steel", 0, (12, 12))


def scrap(cv):
    shell(cv, "s_iron")
    flat(cv, ROUND & rect(6, 11, 10, 14), "s_rust", 1)
    dots(cv, "s_rust", 3, (6, 11), (6, 12), (6, 13), (10, 11), (10, 12), (10, 13))
    dots(cv, "s_rust", 0, (7, 11), (8, 11))
    lip(cv, "s_iron")
    flat(cv, FRONT_EDGE & rect(10, 0, 13, 16), "s_rust", 1)
    dots(cv, "s_steel", 0, (4, 12), (12, 12), (7, 13), (9, 13))
    dots(cv, "s_iron", 3, (12, 9), (3, 11), (5, 10))


def coco(cv):
    m = (ell(1, 2, 15, 16) & rect(0, 9, 16, 16)) | ROUND
    m &= ~(OPEN & ~FRONT_EDGE)
    shell(cv, "s_coco", m)
    flat(cv, FRONT_EDGE, "s_flesh", 1)
    dots(cv, "s_coco", 0, (4, 12), (5, 14), (8, 12), (11, 13))
    dots(cv, "s_coco", 3, (6, 12), (7, 14), (10, 12), (12, 12), (9, 14))


def coco_back(cv):
    flat(cv, OPEN, "s_coco", 3)
    flat(cv, ell(2, 6, 14, 10), "s_flesh", 1)
    flat(cv, ell(4, 7, 12, 9), "s_flesh", 2)


def helmet(cv):
    """A knight's helmet standing on its crown: brass round the opening, the eye slit and breathing holes in front."""
    m = ((ell(1, 1, 15, 16) & rect(0, 9, 16, 16)) | ROUND) & ~(OPEN & ~FRONT_EDGE)
    shell(cv, "s_iron", m)
    flat(cv, FRONT_EDGE, "s_brass", 1)
    dots(cv, "s_brass", 0, (3, 9), (4, 10), (5, 10), (6, 10))
    flat(cv, rect(3, 12, 6, 12) | rect(10, 12, 13, 12), "s_iron", 3)
    flat(cv, rect(8, 11, 8, 15), "s_brass", 1)
    dots(cv, "s_brass", 0, (8, 11), (8, 12))
    dots(cv, "s_brass", 2, (8, 15))
    dots(cv, "s_iron", 3, (5, 14), (7, 14), (10, 14), (12, 14))
    dots(cv, "s_iron", 0, (3, 11), (4, 11), (5, 11))


def helmet_after(cv):                                                      # the strap hangs down at the side
    dots(cv, "s_rust", 1, (16, 9), (16, 10), (16, 11), (16, 12), (15, 13))
    dots(cv, "s_brass", 1, (15, 14))


def fancy(cv):
    shell(cv, "s_silver")
    flat(cv, FRONT_EDGE, "s_brass", 1)
    dots(cv, "s_brass", 0, (3, 9), (4, 10), (5, 10), (9, 10))
    flat(cv, rect(5, 15, 11, 15), "s_brass", 1)
    dots(cv, "s_brass", 0, (6, 15), (7, 15))
    for x, big in ((3, False), (8, True), (13, False)):                     # brilliants, flat side up, the middle one larger
        w = 2 if big else 1
        flat(cv, (rect(x - w - 1, 11, x + w + 1, 13) | rect(x - w, 14, x + w, 14)) & ROUND, "s_silver", 2)      # a dark setting
        flat(cv, rect(x - w, 12, x + w, 12), "s_gem", 1)
        flat(cv, rect(x - w + 1, 13, x + w - 1, 13), "s_gem", 2)
        dots(cv, "s_gem", 0, (x - w, 12), (x - w + 1, 12))
        if big:
            dots(cv, "s_gem", 3, (x, 14))


def skull(cv):
    m = (ROUND & rect(0, 8, 16, 12)) | rect(4, 12, 12, 16)
    m &= ~(OPEN & ~FRONT_EDGE)
    shell(cv, "s_bone", m)
    lip(cv, "s_bone")
    for x in (4, 10):
        flat(cv, rect(x, 11, x + 2, 13) , "s_burnt", 3)
    dots(cv, "s_burnt", 3, (8, 13), (8, 14))
    dots(cv, "s_bone", 3, (6, 15), (8, 15), (10, 15))
    dots(cv, "s_bone", 1, (5, 15), (7, 15), (9, 15), (11, 15))


NONE = lambda cv: None
BOWLS = [
    ("wooden bowl", "common", back("s_wood", "s_wood"), wood, NONE),
    ("steel bowl", "common", back("s_steel", "s_steel"), steel, NONE),
    ("scrap bowl", "uncommon, forged", back("s_iron", "s_iron"), scrap, NONE),
    ("coconut half", "uncommon", coco_back, coco, NONE),
    ("old helmet", "rare", back("s_iron", "s_iron", 3), helmet, helmet_after),
    ("diamond bowl", "legendary, forged", back("s_brass", "s_silver"), fancy, NONE),
    ("small skull", "rare joke", back("s_bone", "s_burnt", 2), skull, NONE),
]


# ---- the heaps ---------------------------------------------------------------------------------------------------------------------
def mound(cv, mat, mask=None):
    cv.paint((ell(3, 2, 13, 13) if mask is None else mask) & ~rect(0, 10, 16, 16), mat)


def lump(cv, mat, x, y, w=2, h=2):
    """A chunk with a lit corner and a dark underside."""
    flat(cv, rect(x, y, x + w - 1, y + h - 1), mat, 1)
    dots(cv, mat, 0, (x, y))
    flat(cv, rect(x, y + h, x + w - 1, y + h), mat, 3)


def h_fruit(cv):
    mound(cv, "s_mel")
    cv.paint(ell(3, 4, 7, 8), "s_ora")
    cv.paint(ell(9, 3, 13, 7), "s_ban")
    dots(cv, "s_ban", 2, (11, 5))
    cv.paint(poly((6, 2), (10, 2), (8, 6)), "s_ber")
    dots(cv, "s_leaf", 1, (7, 1), (8, 1), (9, 1), (8, 0))
    dots(cv, "s_ber", 0, (7, 3))
    lump(cv, "s_leaf", 7, 7)
    lump(cv, "s_ber", 11, 7)


def h_garden(cv):
    mound(cv, "s_leaf", ell(2, 3, 14, 13))
    for box in ((2, 3, 6, 7), (6, 1, 11, 6), (10, 3, 15, 8)):
        cv.paint(ell(*box), "s_pale")
    dots(cv, "s_leaf", 1, (4, 5), (8, 3), (8, 4), (12, 5), (13, 5))
    cv.paint(ell(4, 5, 8, 9), "s_tom")
    dots(cv, "s_tom", 0, (6, 6))
    cv.paint(ell(9, 6, 13, 9), "s_oni", outline=True)
    dots(cv, "s_mayo", 1, (11, 7), (10, 8))
    dots(cv, "s_car", 1, (7, 3), (9, 5), (10, 4))


def h_potato(cv):
    mound(cv, "s_mayo")
    for x, y in ((4, 5), (8, 3), (10, 6), (6, 7)):
        lump(cv, "s_spud", x, y, 3, 2)
    dots(cv, "s_leaf", 1, (7, 4), (12, 5), (5, 4), (9, 8), (10, 2), (4, 8))
    dots(cv, "s_oni", 1, (7, 6), (12, 8), (8, 6))


def h_fish(cv):
    mound(cv, "s_leaf", ell(2, 4, 14, 13))
    cv.paint(ell(2, 4, 6, 8), "s_pale")
    cv.paint(ell(11, 4, 15, 8), "s_pale")
    cv.paint(poly((4, 7), (7, 2), (11, 1), (12, 4), (8, 8)), "s_fish")
    dots(cv, "s_mayo", 0, (7, 4), (8, 5), (9, 3), (10, 4), (6, 5))
    lump(cv, "s_ban", 11, 6)
    lump(cv, "s_oni", 5, 8, 2, 1)


SALADS = [("fruit salad", h_fruit), ("garden salad", h_garden), ("potato salad", h_potato), ("fish salad", h_fish)]


def served(bowl, heap=None):
    def draw(cv):
        _, _, b, f, after = bowl
        b(cv)
        if heap:
            keep = cv.px.copy()
            heap(cv)
            cut_ = rect(0, 9, 16, 16) & ~OPEN                                # nothing hangs out below the rim
            cv.px[cut_] = keep[cut_]
        f(cv)
        after(cv)
    return draw


# ---- on a stick: it runs from the lower left (her hand) to the upper right -----------------------------------------------------------
def stick(cv):
    flat(cv, line([(0, 15), (15, 0)], 3), "s_wood", 3)
    flat(cv, line([(1, 15), (16, 0)]), "s_wood", 2)
    flat(cv, line([(0, 15), (15, 0)]), "s_wood", 1)


def skewer(*mats):
    def draw(cv):
        stick(cv)
        for (x, y), mat in zip(((4, 12), (7, 9), (10, 6), (13, 3)), mats):
            if mat == "s_fillet":                                           # a square chunk of fish with grill marks
                cv.paint(rect(x - 2, y - 2, x + 2, y + 2) & rect(1, 1, 15, 15), mat)
                dots(cv, "s_sear", 2, (x - 1, y + 1), (x, y), (x + 1, y - 1), (x + 1, y + 2), (x + 2, y + 1))
            else:
                cv.paint(ell(x - 2, y - 2, x + 2, y + 2) & rect(1, 1, 15, 15), mat)
                dots(cv, mat, 0, (x - 1, y - 1))
    return draw


def cob(cv):
    stick(cv)
    m = poly((4, 9), (11, 2), (14, 1), (15, 2), (14, 5), (7, 12), (4, 12))
    cv.paint(m, "s_corn")
    for y, x in zip(*np.nonzero(m)):                                        # rows of kernels along the cob
        if (x + y) % 2 == 0 and (x - y) % 4 == 0:
            cv.px[y, x] = col("s_corn", 3 if (x + y) > 15 else 2)
        elif (x - y) % 4 == 2 and (x + y) % 2 == 0:
            cv.px[y, x] = col("s_corn", 2)
    dots(cv, "s_sear", 3, (8, 9), (9, 8), (11, 6), (12, 5))


def twist(mat, bubbles=()):
    """Snobrød: a rope of dough wound round the stick."""
    def draw(cv):
        stick(cv)
        for x, y in ((5, 11), (7, 9), (9, 7), (11, 5), (13, 3)):
            cv.paint(poly((x - 3, y - 1), (x - 1, y - 3), (x + 3, y + 1), (x + 1, y + 3)) & rect(0, 0, 16, 16), mat)
            dots(cv, mat, 0, (x - 1, y - 1), (x - 2, y - 1))
        for x, y, m, t in bubbles:
            dots(cv, m, t, (x, y))
    return draw


STICKS = [
    ("fish kabob", skewer("s_fillet", "s_tom", "s_fillet", "s_oni")),
    ("vegetable skewer", skewer("s_oni", "s_car", "s_tom", "s_leaf")),
    ("corn on the cob", cob),
    ("snobrød: raw", twist("s_dough")),
    ("snobrød: golden", twist("s_baked")),
    ("snobrød: burnt", twist("s_burnt", ((6, 9, "s_lava", 1), (11, 4, "s_lava", 2), (10, 8, "s_dough", 2)))),
]


# ---- sushi -------------------------------------------------------------------------------------------------------------------------
def piece(cv, x, y, centre, rice="s_rice", wrap="s_nori"):
    """One slice, its cut face to the viewer, 7 x 7."""
    cv.paint(ell(x, y, x + 6, y + 6), wrap, shade=False)
    dots(cv, wrap, 0, (x + 1, y + 1), (x + 2, y), (x + 3, y), (x, y + 2))
    face = ell(x + 1, y + 1, x + 5, y + 5)
    flat(cv, face, rice, 1)
    flat(cv, face & rect(x + 1, y + 5, x + 5, y + 5), rice, 2)
    dots(cv, rice, 0, (x + 2, y + 1), (x + 3, y + 1), (x + 1, y + 2))
    flat(cv, rect(x + 2, y + 2, x + 4, y + 4), centre, 1)
    dots(cv, centre, 0, (x + 2, y + 2), (x + 3, y + 2))
    dots(cv, centre, 2, (x + 4, y + 4), (x + 3, y + 4))


def board(cv):
    cv.paint(poly((1, 11), (15, 11), (16, 14), (0, 14)) | rect(0, 13, 16, 14), "s_board")
    cv.paint(rect(2, 14, 4, 15), "s_board", shade=False)
    cv.paint(rect(12, 14, 14, 15), "s_board", shade=False)


def plate_of(centre, rice="s_rice", wrap="s_nori", spark=()):
    def draw(cv):
        board(cv)
        piece(cv, 5, 1, centre, rice, wrap)
        piece(cv, 1, 6, centre, rice, wrap)
        piece(cv, 9, 6, centre, rice, wrap)
        for x, y, m in spark:
            dots(cv, m, 0, (x, y))
    return draw


def whole(cv):                                                             # not yet cut
    board(cv)
    cv.paint(poly((2, 7), (14, 7), (15, 9), (14, 12), (2, 12), (1, 9)), "s_nori")
    cv.paint(ell(12, 7, 16, 12), "s_nori", shade=False)
    flat(cv, ell(13, 8, 15, 11), "s_rice", 1)
    dots(cv, "s_fish", 1, (14, 9), (14, 10))


def squashed(cv):                                                          # what the wooden dagger does
    board(cv)
    cv.paint(poly((1, 9), (4, 8), (8, 10), (12, 8), (15, 9), (15, 12), (1, 12)), "s_nori")
    for x, y in ((0, 11), (3, 7), (7, 9), (8, 9), (9, 10), (13, 7), (16, 11), (6, 12), (11, 12)):
        dots(cv, "s_rice", 0, (x, y))
    dots(cv, "s_fish", 1, (8, 8), (7, 10), (14, 12), (8, 11))


def seaweed(cv):
    for path in ([(5, 15), (3, 12), (5, 9), (3, 6), (5, 3)], [(8, 15), (9, 11), (7, 8), (9, 4), (8, 1)], [(11, 15), (13, 12), (11, 9), (13, 6), (12, 4)]):
        flat(cv, line(path, 4), "s_weed", 3)
    for path in ([(5, 14), (3, 12), (5, 9), (3, 6), (5, 4)], [(8, 14), (9, 11), (7, 8), (9, 4), (8, 2)], [(11, 14), (13, 12), (11, 9), (13, 6), (12, 5)]):
        flat(cv, line(path, 2), "s_weed", 1)
        dots(cv, "s_weed", 0, *path[1:4])


SUSHI = [
    ("seaweed", seaweed),
    ("before the cut", whole),
    ("fish roll", plate_of("s_fish")),
    ("carrot roll", plate_of("s_car")),
    ("mystery: lava", plate_of("s_lava", "s_burnt", "s_nori", ((3, 3, "s_lava"), (13, 2, "s_lava")))),
    ("mystery: void", plate_of("s_glow", "s_void", "s_nori", ((2, 2, "s_void"), (14, 3, "s_glow")))),
    ("mystery: slime", plate_of("s_weed", "s_slime", "s_nori", ((3, 14, "s_slime"), (12, 14, "s_slime"), (12, 15, "s_slime")))),
    ("mystery: radiant", plate_of("s_lava", "s_glow", "s_brass", ((2, 2, "s_glow"), (14, 2, "s_glow")))),
    ("squashed roll", squashed),
]


def picture(draw):
    cv = Canvas()
    draw(cv)
    return Image.fromarray(np.ascontiguousarray(cv.px[:S, :S]), "RGBA")


# ---- second round: other diamond bowls and helmets (3 px of room each side: a negative x is left of the bowl) --------------------------
def gem(cv, x, y, big=False):
    """A cut diamond: flat top, facets, a point below, in a dark setting."""
    rows = ("OOOOOOO", "OwwwcbO", "OwcccbO", ".OwcbO.", "..OcO..", "...O...") if big else ("OOOOO", "OwcbO", ".OcO.", "..O..")
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                dots(cv, "s_gem", {"O": 3, "w": 0, "c": 1, "b": 2}[c], (x + i, y + j))


def gold_bowl(cv):
    shell(cv, "s_brass")
    lip(cv, "s_brass")
    gem(cv, 5, 10, True)
    for x in (2, 13):                                                       # a small one to either side, gold between them
        dots(cv, "s_gem", 0, (x, 11))
        dots(cv, "s_gem", 1, (x + 1, 11))
        dots(cv, "s_gem", 3, (x, 12), (x + 1, 12))


def night_bowl(cv):
    shell(cv, "s_iron")
    flat(cv, ROUND & rect(0, 11, 16, 16), "s_burnt", 1)
    flat(cv, ROUND & rect(0, 11, 4, 13), "s_burnt", 0)
    flat(cv, ROUND & rect(11, 12, 16, 16), "s_burnt", 2)
    flat(cv, FRONT_EDGE, "s_brass", 1)
    dots(cv, "s_brass", 0, (3, 9), (4, 10), (5, 10))
    flat(cv, rect(5, 15, 11, 15), "s_brass", 1)
    gem(cv, 5, 10, True)


def carved_bowl(cv):
    """The whole bowl is one cut stone."""
    m = (poly((1, 9), (15, 9), (15, 10), (10, 15), (6, 15), (1, 10))) & ~(OPEN & ~FRONT_EDGE)
    cv.paint(m, "s_gem", shade=False)
    for pts, tone in ((((1, 9), (5, 10), (6, 15), (1, 10)), 0), (((5, 10), (8, 10), (7, 15), (6, 15)), 1), (((8, 10), (11, 10), (10, 15), (7, 15)), 0),
                      (((11, 10), (15, 9), (15, 10), (10, 15)), 2)):
        flat(cv, poly(*pts) & m, "s_gem", tone)
    flat(cv, line([(5, 11), (7, 15)]) & m, "s_gem", 2)
    flat(cv, line([(11, 11), (9, 15)]) & m, "s_gem", 3)
    flat(cv, FRONT_EDGE & m, "s_gem", 0)
    dots(cv, "s_steel", 0, (-1, 7), (-2, 8), (-1, 8), (0, 8), (-1, 9), (17, 12), (16, 13), (17, 13), (18, 13), (17, 14))


def dome(cv, mat="s_iron"):
    m = ((ell(1, 1, 15, 16) & rect(0, 9, 16, 16)) | ROUND) & ~(OPEN & ~FRONT_EDGE)
    shell(cv, mat, m)
    flat(cv, FRONT_EDGE, "s_brass", 1)
    dots(cv, "s_brass", 0, (3, 9), (4, 10), (5, 10), (6, 10))
    return m


def horned(cv):
    m = dome(cv)
    flat(cv, m & rect(7, 11, 9, 16), "s_brass", 1)
    flat(cv, m & rect(7, 11, 7, 16), "s_brass", 0)
    dots(cv, "s_brass", 3, (8, 12), (8, 14))
    dots(cv, "s_steel", 0, (4, 12), (12, 12))


def horned_after(cv):                                                      # upside down: the horns curve to the ground, like feet
    for side in (lambda x: x, lambda x: 16 - x):
        dots(cv, "s_bone", 3, *[(side(x), y) for x, y in ((1, 10), (0, 9), (-1, 10), (-2, 11), (-3, 12), (-3, 13), (-3, 14), (-2, 15), (-1, 16), (0, 15), (0, 14), (0, 13), (1, 12), (-1, 15))])
        dots(cv, "s_bone", 1, *[(side(x), y) for x, y in ((0, 10), (0, 11), (0, 12), (-1, 11), (-1, 12), (-1, 13), (-2, 12), (-2, 13), (-1, 14), (-2, 14))])
        dots(cv, "s_bone", 0, *[(side(x), y) for x, y in ((0, 10), (-1, 11), (-2, 13))])


def visored(cv):
    """A knight's: the pointed visor with its slit, a red plume from the crown lying on the ground."""
    m = dome(cv, "s_steel")
    cv.paint(poly((3, 11), (13, 11), (12, 14), (8, 16), (4, 14)) & m, "s_iron")
    flat(cv, rect(4, 12, 12, 12), "s_iron", 3)
    dots(cv, "s_iron", 1, (8, 12))
    dots(cv, "s_iron", 3, (6, 14), (8, 14), (10, 14))
    dots(cv, "s_brass", 1, (2, 11), (14, 11))


def visored_after(cv):                                                     # one feather, curling up at its end
    dots(cv, "s_tom", 3, *[(x, 14) for x in range(11, 16)], *[(x, 16) for x in range(11, 18)], (18, 15), (18, 14), (19, 13), (18, 12), (17, 12), (16, 13))
    dots(cv, "s_tom", 1, *[(x, 15) for x in range(10, 18)], (16, 14), (17, 14), (17, 13), (18, 13))
    dots(cv, "s_tom", 0, (11, 15), (12, 15), (13, 15), (16, 14), (17, 13))


def spartan(cv):
    """Bronze, upside down: the face opening runs from the rim down between the cheek plates and widens into the eyes."""
    m = dome(cv, "s_rust")
    flat(cv, rect(7, 10, 9, 13), "s_burnt", 3)
    flat(cv, rect(4, 13, 12, 13), "s_burnt", 3)
    flat(cv, rect(4, 12, 5, 12) | rect(11, 12, 12, 12), "s_burnt", 3)
    dots(cv, "s_brass", 0, (3, 12), (6, 11), (10, 11), (13, 12))
    dots(cv, "s_brass", 1, (8, 13), (8, 14), (6, 12), (10, 12))


def spartan_after(cv):
    flat(cv, poly((3, 15), (13, 15), (15, 17), (1, 17)) & rect(0, 15, 16, 16), "s_tom", 3)
    dots(cv, "s_tom", 1, *[(x, 15) for x in range(4, 13)], *[(x, 16) for x in range(3, 14)])
    dots(cv, "s_tom", 0, *[(x, 15) for x in range(4, 9)])


ROUND_TWO = [
    ("D1 gold, three diamonds", back("s_brass", "s_brass"), gold_bowl, NONE),
    ("D2 black, one diamond", back("s_brass", "s_burnt"), night_bowl, NONE),
    ("D3 carved from one", back("s_gem", "s_gem"), NONE, carved_bowl),
    ("H1 horned", back("s_brass", "s_iron", 3), horned, horned_after),
    ("H2 visor and plume", back("s_brass", "s_iron", 3), visored, visored_after),
    ("H3 bronze, crested", back("s_brass", "s_burnt", 2), spartan, spartan_after),
]


# third round, helmets set out pixel by pixel: the left half with the middle column last, mirrored, the right side a tone darker.
# O w m d iron (line, light, base, dark), X b B a brass, E h H e horn
INKS = {"O": ("s_iron", 3), "w": ("s_iron", 0), "m": ("s_iron", 1), "d": ("s_iron", 2), "X": ("s_brass", 3), "b": ("s_brass", 0), "B": ("s_brass", 1),
        "a": ("s_brass", 2), "E": ("s_bone", 3), "R": ("s_rust", 1), "h": ("s_bone", 0), "H": ("s_bone", 1), "e": ("s_bone", 2)}
DARKER = {"w": "m", "m": "d", "b": "B", "B": "a", "h": "H", "H": "e"}


def halves(top, rows):
    def draw(cv):
        for y, row in enumerate(rows, top):
            for i, c in enumerate(row):
                if c != ".":
                    dots(cv, *INKS[DARKER.get(c, c)], (8 + 11 - i, y))
                    dots(cv, *INKS[c], (i - 3, y))
    return draw


HANDLES = halves(2, (                                                      # the horns sweep up past the rim, like two handles
    ".E..........",
    "EhE.........",
    "EhE.........",
    "EhHE........",
    "EhHE........",
    ".EHHE.......",
    ".EHHHXb.....",
    "..EHHXbbB...",
    "...EEOXXbbBB",
    "....OwwwXXXb",
    "....OwwmmmXb",
    ".....OwmmmXB",
    ".....OwmmdXB",
    "......OmddXB",
    ".......OOOOX"))
STAND = halves(8, (                                                        # the horns reach down and out: it stands on their points
    "....Xb......",
    "....XbbB....",
    "...EOXXbbBBB",
    "..EHhwwwXXXb",
    ".EHhEOwwmmXb",
    "EHhE.OwmmmXB",
    "EHE...OmmdXB",
    "EE.....OmdXB",
    "E.......OOOX"))
RAM = halves(6, (                                                          # curled horns, one on each side
    ".EEE........",
    "EhhHE.......",
    "EhEEHXb.....",
    "EHEhHXbbB...",
    "EHHeHEXXbbBB",
    ".EEEHwwwXXXb",
    "...EeOwwmmXb",
    "....EOwmmmXB",
    "......OmmdXB",
    "......OmddXB",
    ".......OOOOX"))
MAIL = halves(8, (                                                         # no horns: its curtain of mail is folded down over the rim
    "....Xb......",
    "....XbbB....",
    "...OwOXbbBBB",
    "...OOwOwOXXX",
    "...OwOwOwOwO",
    "....OwOwOwOw",
    ".....O.OwOwO",
    "......OmmOXO",
    ".......OOOOX"))

ROUND_THREE = [
    ("H1 (before)", back("s_brass", "s_iron", 3), horned, horned_after),
    ("H4 horns up, as handles", back("s_brass", "s_iron", 3), NONE, HANDLES),
    ("H5 stands on its horns", back("s_brass", "s_iron", 3), NONE, STAND),
    ("H6 ram's horns", back("s_brass", "s_iron", 3), NONE, RAM),
    ("H7 mail over the rim", back("s_brass", "s_iron", 3), NONE, MAIL),
    ("D2, chosen", back("s_brass", "s_burnt"), night_bowl, NONE),
]


# fourth round: after the first helmet again (eye slit, strap), no horns
SLIT = halves(8, (                                                         # the first one, tidied: round, one slit, holes to breathe
    "....Xb......",
    "....XbbB....",
    "....OXXbbBBB",
    "...OwwwXXXXb",
    "...OwOOOOOmB",
    "....OwmmmmmB",
    "....OmmOmOmB",
    ".....OmdddmB",
    "......OOOOOX"))
BUCKET = halves(8, (                                                       # a crusader's: flat on top, so it stands by itself
    "....Xb......",
    "....XbbB....",
    "....OXXbbBBB",
    "....OwwmXXXb",
    "....OwOOOOOB",
    "....ObBBBBBB",
    "....OwmOmOmB",
    "....OwmmOmmB",
    "....OOOOOOOX"))
WORN = halves(8, (                                                         # a plain soldier's, with a past
    "....Ow......",
    "....Owwm....",
    "....OOOwmmmm",
    "...OwwmOOOOO",
    "...Owmmmmmmm",
    "....Ommmmmmm",
    "....Ommmmmmd",
    ".....Omddddd",
    "......OOOOOO"))


def slit(cv):
    SLIT(cv)
    helmet_after(cv)


def arrow(cv):
    """Right through it: feathers on the left, the point on the right."""
    dots(cv, "s_wood", 3, (0, 11), (0, 12), (16, 13), (16, 14), (-1, 10), (-1, 12), (17, 12), (17, 14))
    dots(cv, "s_wood", 0, (-1, 11), (0, 11), (16, 13), (17, 13))
    dots(cv, "s_tom", 3, (-1, 9), (-2, 8), (-3, 8), (-1, 13), (-2, 13), (-3, 13))
    dots(cv, "s_tom", 1, (-2, 9), (-3, 9), (-2, 10), (-2, 12), (-3, 12))
    dots(cv, "s_wood", 0, (-2, 11), (-3, 11), (-3, 10))
    dots(cv, "s_steel", 3, (18, 11), (18, 15), (19, 12), (19, 14))
    dots(cv, "s_steel", 0, (18, 12), (18, 13), (19, 13))
    dots(cv, "s_steel", 2, (18, 14))


def arrowed(cv):
    """Somebody shot it. The arrow is still in."""
    WORN(cv)
    dots(cv, "s_rust", 1, (4, 13), (5, 13), (5, 14), (11, 12), (12, 13), (12, 12), (9, 15))
    dots(cv, "s_rust", 0, (4, 12), (11, 11))
    dots(cv, "s_iron", 0, (4, 11), (8, 12), (7, 13))
    dots(cv, "s_iron", 3, (8, 13), (9, 14), (9, 13))                        # a dent
    dots(cv, "s_steel", 0, (3, 11), (13, 11))
    arrow(cv)


def shot(cv):
    """The first helmet, and the arrow that ended its career."""
    helmet(cv)
    dots(cv, "s_iron", 0, (2, 10), (14, 12))
    arrow(cv)


def three_gems(cv):
    night_bowl(cv)
    for x in (2, 13):
        dots(cv, "s_gem", 0, (x, 11))
        dots(cv, "s_gem", 1, (x + 1, 11))
        dots(cv, "s_gem", 3, (x, 12), (x + 1, 12))


ROUND_FOUR = [
    ("the first one", back("s_iron", "s_iron", 3), helmet, helmet_after),
    ("K1 the first one, tidied", back("s_brass", "s_iron", 3), NONE, slit),
    ("K2 crusader's bucket", back("s_brass", "s_iron", 3), NONE, BUCKET),
    ("K3 old, with an arrow in it", back("s_iron", "s_iron", 3), NONE, arrowed),
    ("K5 the first one, shot", back("s_iron", "s_iron", 3), NONE, shot),
    ("D2 with side gems", back("s_brass", "s_burnt"), three_gems, NONE),
]


def wide(draw):
    cv = Canvas()
    draw(cv)
    return Image.fromarray(np.ascontiguousarray(np.roll(cv.px, 3, axis=1)[:S, :S + 6]), "RGBA")


def sheet_two(path, bowls):
    im = Image.new("RGBA", (1240, 480), (*rgb("3b4354"), 255))
    d = ImageDraw.Draw(im)
    try:
        d.font = ImageFont.truetype("arial.ttf", 13)
    except OSError:
        pass
    for i, (name, b, f, after) in enumerate(bowls):
        bowl, x = (name, "", b, f, after), 20 + i * 203
        d.text((x, 12), name, fill=(236, 226, 207))
        for j, heap in enumerate((None, SALADS[i % 4][1])):
            p = wide(served(bowl, heap))
            im.alpha_composite(p.resize((p.width * 8, p.height * 8), 0), (x, 36 + j * 160))
        for j, (_, heap) in enumerate(SALADS):
            p = wide(served(bowl, heap))
            im.alpha_composite(p.resize((p.width * 2, p.height * 2), 0), (x + j * 47, 410))
    im.convert("RGB").save(path)


def sheet(path):
    K, DX, INK, SUB = 6, 134, (236, 226, 207), (168, 164, 156)
    W, H = 1250, 1290
    im = Image.new("RGBA", (W, H), (*rgb("3b4354"), 255))
    d = ImageDraw.Draw(im)
    try:
        d.font = ImageFont.truetype("arial.ttf", 12)
    except OSError:
        pass

    def put(draw, x, y, k=K):
        p = picture(draw)
        im.alpha_composite(p.resize((S * k, S * k), 0), (x, y))

    def head(y, text):
        d.text((20, y), text, fill=INK)

    head(12, "BOWLS (borrowed, never used up)  and every salad in every bowl: the food is one picture, laid into any of them")
    for i, b in enumerate(BOWLS):
        x = 160 + i * DX
        d.text((x, 34), b[0], fill=INK)
        d.text((x, 46), b[1], fill=SUB)
        put(served(b), x, 58)
    for j, (name, heap) in enumerate(SALADS):
        y = 176 + j * 116
        d.text((20, y + 46), name, fill=INK)
        for i, b in enumerate(BOWLS):
            put(served(b, heap), 160 + i * DX, y)
    y = 660
    head(y, "ON A STICK (borrowed)   snobrød is bread on a stick; now and then it burns")
    for i, (name, draw) in enumerate(STICKS):
        put(draw, 160 + i * DX, y + 24)
        d.text((160 + i * DX, y + 132), name, fill=INK)
    y = 830
    head(y, "SUSHI (cut with one of her own blades)   mystery rolls come from strange fillets")
    for i, (name, draw) in enumerate(SUSHI):
        put(draw, 20 + i * DX, y + 24)
        d.text((20 + i * DX, y + 132), name, fill=INK)
    y = 1000
    head(y, "at game size (2x), beside her")
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
    her = Image.open(os.path.join(root, "idle_00.png")).convert("RGBA")
    im.alpha_composite(her.resize((her.width * 2, her.height * 2), 0), (10, y + 20))
    small = [served(b, SALADS[i % 4][1]) for i, b in enumerate(BOWLS)] + [s[1] for s in STICKS] + [s[1] for s in SUSHI]
    for i, draw in enumerate(small):
        put(draw, 260 + (i % 11) * 60, y + 100 + (i // 11) * 70, 2)
    im.convert("RGB").save(path)


# ---- for the game ------------------------------------------------------------------------------------------------------------------
# What she serves in, by find id. A bowl is two layers (serve_<id>_00 behind the food, _01 in front of it), the food a third
# (heap_<dish>_00); the game lays them together. All of them 23 wide: the helmet's arrow sticks out.
SERVE = {
    "bowl_wood": BOWLS[0][2:], "bowl_steel": BOWLS[1][2:], "bowl_scrap": BOWLS[2][2:], "coconuts": BOWLS[3][2:],
    "old_helmet": (back("s_iron", "s_iron", 3), NONE, shot), "bowl_diamond": (back("s_brass", "s_burnt"), three_gems, NONE), "skull": BOWLS[6][2:],
}
HEAPS = {"fruit_salad": (h_fruit, "coconuts"), "garden_salad": (h_garden, "bowl_wood"), "potato_salad": (h_potato, "bowl_steel"), "fish_salad": (h_fish, "bowl_scrap")}


# What she ladles out of the pot, in any bowl of hers: light, middle, dark of the surface, and what swims in it (x, y, material, tone).
def soup(tones, bits=(), heap=False):
    def draw(cv):
        light, mid, dark = ((*rgb(t), 255) for t in tones)
        inner = ell(2, 5, 14, 11)                                           # full to the brim: the bowls are seen nearly level
        cv.px[inner] = mid
        rows = np.nonzero(inner.any(1))[0]
        cv.px[inner & ~np.roll(inner, 1, axis=0)] = dark                    # its far edge
        if heap:
            hill = ell(3, 3, 13, 11) & ~rect(0, rows[0] + 2, 16, 16)
            cv.px[hill] = mid
            cv.px[hill & ell(3, 3, 9, 8)] = light
            cv.px[hill & ~np.roll(np.roll(hill, 1, axis=0), 1, axis=1) & ell(3, 3, 9, 8)] = light
            cv.px[hill & ~np.roll(hill, 1, axis=1) & ~np.roll(hill, 1, axis=0)] = dark
        else:
            cv.px[rows[1], 5:9] = cv.px[rows[2], 3:5] = light
        for x, y, mat, tone in bits:
            dots(cv, mat, tone, (x, y))
        for x, y in ((5, 1), (5, 2), (6, 3), (11, 0), (10, 1), (10, 2), (11, 3)):      # it is hot
            cv.px[y, x] = (236, 240, 248, 150)
    return draw


def pieces(*things):
    """Chunks two wide and two high, lit from the upper left, their feet in the soup."""
    return tuple(b for x, y, mat in things for b in ((x, y - 1, mat, 0), (x + 1, y - 1, mat, 1), (x, y, mat, 1), (x + 1, y, mat, 2)))


CREAMY = ("fffaec", "f0e0bc", "c0a878")
POT_HEAPS = {
    "tomato_soup": soup(("ff7a58", "e23c26", "a81f16"), pieces((6, 6, "s_mayo"), (9, 8, "s_leaf"))),
    "pumpkin_soup": soup(("ffb04c", "ef7d18", "b45308"), pieces((6, 8, "s_mayo"), (8, 6, "s_mayo"))),
    "onion_soup": soup(("e8b468", "c98a3a", "8e5a1c"), pieces((5, 6, "s_oni"), (8, 8, "s_dough"), (10, 6, "s_oni"))),
    "vegetable_stew": soup(("d89a4c", "b0702c", "78481a"), pieces((4, 6, "s_car"), (7, 8, "s_corn"), (8, 6, "s_leaf"), (11, 6, "s_car"))),
    "fish_stew": soup(("fbe8c4", "ecd0a0", "b89464"), pieces((5, 6, "s_fish"), (8, 8, "s_leaf"), (10, 6, "s_fish"))),
    "spicy_stew": soup(("f4502c", "c8241a", "84120e"), pieces((5, 6, "s_leaf"), (7, 8, "s_car"), (10, 6, "s_lava"))),
    "porridge": soup(CREAMY, pieces((7, 6, "s_sear"))),
    "strawberry_porridge": soup(CREAMY, pieces((5, 6, "s_ber"), (8, 8, "s_ber"), (10, 6, "s_ber"))),
    "banana_porridge": soup(CREAMY, pieces((5, 6, "s_ban"), (8, 8, "s_ban"), (10, 6, "s_ban"))),
    "rhubarb_porridge": soup(CREAMY, pieces((5, 6, "s_mel"), (8, 8, "s_pale"), (10, 6, "s_mel"))),
    "rice_porridge": soup(("ffffff", "ece8dc", "b4ac98"), pieces((7, 6, "s_corn"))),
    "acorn_porridge": soup(("f4e2bc", "dcc08c", "a07c44"), pieces((5, 6, "s_baked"), (8, 8, "s_baked"), (10, 6, "s_baked"))),
    "mash": soup(("fff4c0", "f2dc88", "c09c48"), pieces((7, 4, "s_corn")), heap=True),
}


def heap_only(heap):
    def draw(cv):
        heap(cv)
        cv.px[rect(0, 9, 16, 16) & ~OPEN] = 0
    return draw


# over the fire: the stick lies flat, her hand at its right end, the food on the left (30 x 11, the stick on row 5)
def flat_stick(cv, start=1):
    flat(cv, rect(start, 4, 29, 6), "s_wood", 3)
    flat(cv, rect(start + 1, 5, 28, 5), "s_wood", 1)
    dots(cv, "s_wood", 0, (22, 5), (26, 5))


def on_skewer(done, turned, *mats):
    def draw(cv):
        flat_stick(cv)
        for i, mat in enumerate(mats):
            x = 3 + i * 5
            if mat == "s_fillet":
                cv.paint(rect(x - 1, 3, x + 3, 7), mat if done else "s_dough")
                if done:
                    dots(cv, "s_sear", 2, *([(x, 6), (x + 1, 5), (x + 2, 4)] if turned else [(x, 4), (x + 1, 5), (x + 2, 6)]))
            else:
                cv.paint(ell(x - 1, 3, x + 3, 7), mat)
                dots(cv, mat, 0, (x + 1, 4) if turned else (x, 4))
                if done:
                    dots(cv, "s_sear", 3, (x + 2, 5) if turned else (x + 1, 6))
    return draw


def on_cob(done, turned):
    def draw(cv):
        flat_stick(cv)
        m = poly((3, 3), (6, 2), (16, 2), (18, 4), (18, 6), (16, 8), (6, 8), (3, 7), (2, 5))
        cv.paint(m, "s_corn")
        for y, x in zip(*np.nonzero(m)):
            if (x + (2 if turned else 0)) % 3 == 0 or (y == 5 and x % 2):
                cv.px[y, x] = col("s_corn", 2)
        if done:
            dots(cv, "s_sear", 3, *([(6, 4), (11, 6), (15, 4)] if turned else [(8, 6), (12, 4), (5, 6)]))
    return draw


def on_fish(done, turned):
    def draw(cv):
        flat_stick(cv, 14)
        mat = "s_sear" if done else "s_steel"
        cv.paint(poly((14, 5), (19, 1), (19, 9)), mat)                      # the tail toward her hand
        cv.paint(ell(1, 1, 15, 9), mat)
        dots(cv, mat, 3, (4, 4), (6, 3), (6, 4), (6, 5), (6, 6))
        flat(cv, rect(14, 5, 17, 5), mat, 2)
        if done:
            for x in (9, 12):
                dots(cv, mat, 3, *[(x + (i if turned else -i), 4 + i) for i in range(3)])
    return draw


def on_twist(mat, turned, spots=()):
    def draw(cv):
        flat_stick(cv)
        for x in range(3 + (1 if turned else 0), 17, 3):
            cv.paint(poly((x, 2), (x + 2, 2), (x + 3, 8), (x + 1, 8)), mat)
            dots(cv, mat, 0, (x, 3), (x + 1, 3))
        for x, y, m, t in spots:
            dots(cv, m, t, (x, y))
    return draw


KABOB, VEG = ("s_fillet", "s_tom", "s_fillet", "s_oni"), ("s_oni", "s_car", "s_tom", "s_leaf")
EMBERS = ((6, 4, "s_lava", 1), (11, 6, "s_lava", 2), (14, 4, "s_dough", 2))
ROAST = {                                                                  # raw, raw turned, done, done turned
    "grilled_fish": [on_fish(d, t) for d in (False, True) for t in (False, True)],
    "fish_kabob": [on_skewer(d, t, *KABOB) for d in (False, True) for t in (False, True)],
    "vegetable_skewer": [on_skewer(d, t, *VEG) for d in (False, True) for t in (False, True)],
    "corn_on_the_cob": [on_cob(d, t) for d in (False, True) for t in (False, True)],
    "snobrod": [on_twist(m, t) for m in ("s_dough", "s_baked") for t in (False, True)],
    "burnt_snobrod": [on_twist("s_burnt", t, EMBERS) for t in (False, True)],
}


# sushi is cut on a tree stump (cook_stump, lily_camp.py), so she can reach it: the roll alone, 19 x 7
def roll_whole(centre, rice="s_rice", wrap="s_nori"):
    def draw(cv):
        cv.paint(rect(2, 1, 15, 5) | ell(1, 1, 5, 5), wrap)
        cv.paint(ell(13, 1, 17, 5), wrap, shade=False)
        flat(cv, ell(14, 2, 16, 4), rice, 1)
        dots(cv, centre, 1, (15, 3))
    return draw


def roll_cut(centre, rice="s_rice", wrap="s_nori"):
    """Fallen into slices, still in a row."""
    def draw(cv):
        for x in (1, 7, 13):
            cv.paint(ell(x, 1, x + 4, 5), wrap, shade=False)
            flat(cv, ell(x + 1, 2, x + 3, 4), rice, 1)
            dots(cv, centre, 1, (x + 2, 3), (x + 2, 2))
    return draw


def roll_slit(centre, rice="s_rice", wrap="s_nori"):
    """Cut, and it has not noticed yet: two hairlines of light."""
    def draw(cv):
        roll_whole(centre, rice, wrap)(cv)
        for x in (6, 12):
            flat(cv, rect(x, 1, x, 5), "s_glow", 0)
    return draw


def roll_flat(cv):
    cv.paint(poly((1, 4), (4, 3), (8, 5), (13, 3), (17, 4), (17, 5), (1, 5)), "s_nori")
    for x, y in ((0, 5), (3, 2), (6, 4), (9, 4), (12, 2), (18, 5), (10, 5), (5, 1), (15, 2)):
        dots(cv, "s_rice", 0, (x, y))
    dots(cv, "s_fish", 1, (8, 4), (11, 4))


ROLLS = {
    "fish_roll": ("s_fish",), "carrot_roll": ("s_car",), "lava_roll": ("s_lava", "s_burnt"), "void_roll": ("s_glow", "s_void"),
    "slime_roll": ("s_weed", "s_slime"), "radiant_roll": ("s_lava", "s_glow", "s_brass"),
}
DISHES = {
    "fish_kabob": STICKS[0][1], "vegetable_skewer": STICKS[1][1], "corn_on_the_cob": STICKS[2][1], "snobrod": STICKS[4][1], "burnt_snobrod": STICKS[5][1],
    "fish_roll": SUSHI[2][1], "carrot_roll": SUSHI[3][1], "lava_roll": SUSHI[4][1], "void_roll": SUSHI[5][1], "slime_roll": SUSHI[6][1], "radiant_roll": SUSHI[7][1],
}


def leaf(cv):
    cv.paint(poly((1, 4), (4, 1), (9, 2), (7, 5), (3, 6)), "s_leaf")
    dots(cv, "s_leaf", 2, (3, 4), (4, 4), (5, 3), (6, 3))


def export(out):
    def cut(draw, w, h, left=0):
        cv = Canvas()
        draw(cv)
        return Image.fromarray(np.ascontiguousarray(np.roll(cv.px, left, axis=1)[:h, :w]), "RGBA")

    def save(name, image):
        image.save(os.path.join(out, name + ".png"))

    for name, (behind, front, after) in SERVE.items():
        save(f"serve_{name}_00", cut(behind, 23, 17, 3))
        save(f"serve_{name}_01", cut(lambda cv: (front(cv), after(cv)), 23, 17, 3))
        whole_bowl = served((name, "", behind, front, after))
        if name not in ("coconuts", "skull"):                               # (those are finds already)
            save(f"find_{name}_00", (lambda im: im.crop(im.getbbox()))(cut(whole_bowl, 23, 17, 3)))
    for name, (heap, bowl) in HEAPS.items():
        save(f"heap_{name}_00", cut(heap_only(heap), 23, 17, 3))
        save(f"food_{name}_00", cut(served((bowl, "", *SERVE[bowl]), heap), 17, 17))
    for name, heap in POT_HEAPS.items():
        save(f"heap_{name}_00", cut(heap_only(heap), 23, 17, 3))
    for name, draw in DISHES.items():
        save(f"food_{name}_00", cut(draw, 17, 17))
    for name, stages in ROAST.items():
        for i, draw in enumerate(stages):
            save(f"roast_{name}_{i:02d}", cut(draw, 30, 11))
    save("roast_stick_00", cut(flat_stick, 30, 11))
    for name, look in ROLLS.items():
        save(f"roll_{name}_00", cut(roll_whole(*look), 19, 7))
        save(f"roll_{name}_01", cut(roll_cut(*look), 19, 7))
        save(f"roll_{name}_02", cut(roll_slit(*look), 19, 7))
    save("roll_squashed_00", cut(roll_flat, 19, 7))
    save("cook_leaf_00", cut(leaf, 11, 8))
    save("ingredient_seaweed_00", cut(seaweed, 16, 16))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        sheet(os.path.join(out, "cold_dishes_sheet.png"))
        for name, bowls in (("two", ROUND_TWO), ("three", ROUND_THREE), ("four", ROUND_FOUR)):
            sheet_two(os.path.join(out, f"bowls_round_{name}.png"), bowls)
    else:
        export(out)
