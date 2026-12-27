"""Plushie candidates for review only (nothing here is exported to the game; a picked one moves into lily_finds.PLUSH).
Original soft toys, 25 x 25 like the other plushies.   Usage: python -I lily_plush_new.py <out_dir> -> plush_sheet.png"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

from lily_finds import M, Art, E, R, RB, P, PC, both, side, sewn_on, button_eye, stitches, tag, draw25, big, over, rgb

M.update({
    "p_red": ("ff8a70", "e03a30", "a81c22", "550a12"),
    "p_fish": ("a8f0c8", "3cc08c", "238064", "0c3e34"),
    "p_fin": ("ffc078", "f07c2c", "b4501a", "5c2408"),
    "p_yellow": ("fff7a8", "fcd832", "d8a414", "6e4c06"),
    "p_white": ("ffffff", "f0eef2", "c4c0cc", "625e70"),
    "p_wood": ("d8a066", "a86c38", "744420", "3a200c"),
    "p_bug": ("e0b070", "b07838", "7c4c22", "3c220c"),
    "p_glow": ("f0ffb0", "a8f040", "58b418", "265406"),
    "p_hug": ("f4d8b4", "dcae82", "ac7c58", "5a3822"),
    "p_cactus": ("c4f07c", "7cc43c", "4c8c24", "1e460c"),
    "p_gob": ("c8e880", "8cb448", "5c7c2c", "2a3a10"),
    "p_sack": ("e8cc98", "c09c60", "8c6c3a", "483416"),
    "p_fur": ("c8905c", "925a30", "643818", "321a08"),
    "p_claw": ("b8f090", "68bc48", "3c8028", "163c0c"),
    "p_grey": ("dce4ee", "a8b4c4", "707c90", "353e4e"),
    "p_wing": ("c8a0f0", "8c58c8", "5c3490", "2a1248"),
    "p_fry": ("fffbd0", "ffe070", "c88420", "5c3404"),
})


def paste(a, layer, behind=False):
    m = (layer.mat != "") & ((a.mat == "") if behind else True)
    a.mat[m], a.tone[m] = layer.mat[m], layer.tone[m]


def puts(a, pts, mat, tone=1):
    for x, y in pts:
        a.put(x, y, mat, tone)


def line(a, pts, mat, tone=None, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


def imp(a):
    """A round red floating imp: one big eye, stubby horns, a wide grin."""
    both(lambda sx: P(a, [(sx(7), 6), (sx(3), 0), (sx(4), 4), (sx(5), 9)], "cream", 1))     # horns
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 1, 13, 5, 17)), "p_red", 2))      # little hands
    sewn_on(a, a.mask("ellipse", [3, 3, 21, 23]), "p_red")
    for x in (8, 12, 16):                                                                   # bumps on top
        a.put(x, 3, "p_red", 0), a.put(x, 2, "p_red", 0)
    E(a, [8, 5, 16, 13], "p_white", 0)
    E(a, [10, 7, 14, 11], "green", 1)
    R(a, [11, 8, 13, 10], "ink", 1)
    a.put(11, 8, "p_white", 0)
    R(a, [6, 15, 18, 19], "ink", 1)                                                         # the grin
    a.mat[15, 6], a.mat[15, 18], a.mat[19, 6], a.mat[19, 18] = "p_red", "p_red", "p_red", "p_red"
    for x in (7, 9, 11, 13, 15, 17):
        a.put(x, 15, "p_white", 0)
    for x in (8, 10, 12, 14, 16):
        a.put(x, 19, "p_white", 1)
    puts(a, [(11, 18), (12, 18), (13, 18)], "pink", 1)
    stitches(a, [(x, 21) for x in range(9, 16)], "p_red", 3)
    tag(a, 18, 19)


def frogfish(a):
    """A little fish-frog: huge yellow eyes, an orange back fin, webbed feet."""
    P(a, [(8, 7), (9, 1), (11, 4), (12, 0), (13, 4), (15, 1), (16, 7)], "p_fin", 1)         # crest
    E(a, [8, 13, 16, 21], "p_fish")
    E(a, [10, 15, 14, 20], "cream", 1)
    both(lambda sx: line(a, [(sx(8), 15), (sx(4), 19)], "p_fish", 1, 2))                    # arms
    both(lambda sx: puts(a, [(sx(x), y) for x, y in ((2, 20), (3, 20), (4, 20), (2, 21), (4, 21))], "p_fin", 1))
    both(lambda sx: line(a, [(sx(9), 20), (sx(8), 23)], "p_fish", 1, 2))                    # legs
    both(lambda sx: P(a, [(sx(9), 23), (sx(4), 24), (sx(10), 24)], "p_fin", 1))
    sewn_on(a, a.mask("ellipse", [3, 5, 21, 15]), "p_fish")
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 3, 3, 10, 10)), "p_yellow", 1))
    both(lambda sx: R(a, side(sx, 6, 5, 7, 8), "ink", 1))
    both(lambda sx: a.put(sx(6), 5, "p_white", 0))
    R(a, [6, 12, 18, 13], "ink", 1)                                                         # wide open mouth
    puts(a, [(x, 12) for x in (8, 11, 14, 17)], "p_white", 0)
    puts(a, [(11, 13), (12, 13), (13, 13)], "pink", 1)
    tag(a, 15, 17)


def toothchest(a):
    """A soft chest that bites: felt teeth, a long tongue, two button eyes on the lid."""
    E(a, [3, 1, 21, 13], "p_wood")                                                          # domed lid
    R(a, [3, 7, 21, 10], "p_wood", 1)
    for x in (6, 18):
        line(a, [(x, 2), (x, 10)], "gold", 1)
    button_eye(a, 8, 4), button_eye(a, 15, 4)
    R(a, [4, 11, 20, 16], "ink", 1)                                                         # the maw
    R(a, [3, 16, 21, 23], "p_wood", 1)
    R(a, [3, 16, 21, 16], "gold", 0)
    R(a, [3, 23, 21, 23], "p_wood", 2)
    for x in (6, 18):
        line(a, [(x, 17), (x, 23)], "gold", 1)
    R(a, [3, 10, 21, 10], "gold", 2)
    for x in (4, 7, 10, 13, 16, 19):                                                        # felt teeth
        puts(a, [(x, 11), (x + 1, 11), (x, 12)], "p_white", 0)
        puts(a, [(x, 15), (x + 1, 15), (x + 1, 14)], "p_white", 1)
    t = Art(a.w, a.h)
    t.fill(t.mask("poly", [(9, 13), (15, 13), (15, 17), (17, 20), (16, 23), (12, 23), (11, 19), (9, 16)]), "pink", 1)
    paste(a, t)
    stitches(a, [(13, y) for y in range(14, 22)], "pink", 3)
    R(a, [7, 18, 9, 20], "gold", 1)
    a.put(8, 19, "ink", 1)


def cavebug(a):
    """A fat cave bug: a brown plated shell and a belly that glows."""
    both(lambda sx: [line(a, [(sx(5), y), (sx(1), y + 3)], "p_fur", 1, 2) for y in (13, 18)])
    E(a, [3, 4, 21, 22], "p_bug")
    for y in (8, 12):                                                                       # plates
        stitches(a, [(x, y - (1 if 8 < x < 16 else 0)) for x in range(5, 20)], "p_bug", 3)
    sewn_on(a, a.mask("ellipse", [6, 13, 18, 23]), "p_glow")
    puts(a, [(8, 15), (9, 15), (8, 16)], "p_white", 0)
    stitches(a, [(x, 18) for x in range(8, 17)], "p_glow", 2)
    stitches(a, [(x, 21) for x in range(9, 16)], "p_glow", 2)
    sewn_on(a, a.mask("ellipse", [7, 7, 17, 15]), "p_fur", 1)                               # head
    button_eye(a, 9, 9), button_eye(a, 14, 9)
    puts(a, [(11, 13), (13, 13)], "cream", 1)
    both(lambda sx: line(a, [(sx(9), 7), (sx(6), 2)], "p_fur", 2))
    both(lambda sx: puts(a, [(sx(5), 1), (sx(6), 1), (sx(5), 2)], "p_glow", 1))
    tag(a, 18, 15)


def hen(a):
    """An indignant white hen seen from the side: a round breast, a tail fan, a red comb and a cross eye."""
    for tip in ([(15, 15), (18, 4), (20, 6), (19, 14)], [(16, 16), (22, 6), (23, 9), (20, 16)],     # tail fan
                [(17, 17), (24, 11), (24, 14), (20, 19)]):
        sewn_on(a, a.mask("poly", tip), "p_white", 1)
    sewn_on(a, a.mask("ellipse", [4, 11, 21, 22]), "p_white")                                # body
    line(a, [(8, 8), (8, 15)], "p_white", 1, 7)                                              # neck into the breast
    E(a, [4, 3, 12, 11], "p_white")                                                          # head
    for x0, y0 in ((5, 2), (7, 0), (10, 2)):                                                 # comb: three round bumps
        E(a, [x0, y0, x0 + 2, y0 + 2], "p_red", 1)
    P(a, [(4, 6), (0, 8), (4, 9)], "p_fin", 1)                                               # beak
    E(a, [3, 10, 5, 13], "p_red", 1)                                                         # wattle
    R(a, [6, 6, 7, 7], "ink", 1)
    a.put(6, 6, "p_white", 0)
    puts(a, [(5, 4), (6, 4), (7, 5), (8, 5)], "ink")                                         # a cross brow
    sewn_on(a, a.mask("poly", [(10, 13), (17, 13), (20, 16), (17, 16), (18, 18), (14, 18), (11, 17)]), "p_white", 0)   # wing
    stitches(a, [(x, 15) for x in range(11, 17)], "p_white", 3)
    for x in (10, 15):
        line(a, [(x, 22), (x, 23)], "p_fin", 1)
        puts(a, [(x - 2, 24), (x - 1, 24), (x, 24), (x + 1, 24)], "p_fin", 1)
    tag(a, 6, 17)


def bunny(a):
    """A small white rabbit with red eyes and two neat fangs."""
    both(lambda sx: E(a, side(sx, 6, 0, 10, 10), "p_white"))
    both(lambda sx: line(a, [(sx(8), 2), (sx(8), 7)], "pink", 1))
    E(a, [7, 16, 17, 23], "p_white")
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 5, 21, 10, 24)), "p_white", 1))
    sewn_on(a, a.mask("ellipse", [4, 6, 20, 19]), "p_white")
    both(lambda sx: R(a, side(sx, 7, 10, 9, 11), "p_red", 1))
    both(lambda sx: a.put(sx(7), 10, "p_white", 0))
    both(lambda sx: puts(a, [(sx(6), 8), (sx(7), 8), (sx(8), 9), (sx(9), 9)], "ink"))      # a mean brow
    puts(a, [(11, 12), (12, 12), (13, 12), (12, 13)], "pink", 1)
    puts(a, [(12, 14), (8, 14), (16, 14)] + [(x, 15) for x in range(9, 16)], "ink")        # the mouth line
    both(lambda sx: puts(a, [(sx(8), 16), (sx(11), 16), (sx(8), 17), (sx(10), 17), (sx(9), 18)], "p_white", 3))     # two fangs, well apart
    both(lambda sx: puts(a, [(sx(9), 16), (sx(10), 16), (sx(9), 17)], "p_white", 0))
    puts(a, [(19, 20), (20, 20), (19, 21), (20, 21)], "p_white", 0)                         # scut

def hugger(a):
    """A head-hugger: a lumpy tan body, two long hooked front legs, two short back ones, no eyes."""
    both(lambda sx: line(a, [(sx(7), 12), (sx(2), 7), (sx(1), 4)], "p_hug", 2, 2))          # back legs
    E(a, [5, 4, 19, 17], "p_hug")
    E(a, [8, 2, 16, 9], "p_hug", 0)
    stitches(a, [(12, y) for y in range(3, 11)], "p_hug", 3)
    for x, y in ((8, 8), (15, 7), (16, 12), (9, 5)):
        a.put(x, y, "p_hug", 2)
    E(a, [8, 12, 16, 19], "p_red", 2)                                                       # the mouth underneath
    E(a, [10, 13, 14, 18], "ink", 1)
    puts(a, [(10, 13), (14, 13), (10, 18), (14, 18)], "cream", 0)
    both(lambda sx: sewn_on(a, a.mask("poly", [(sx(7), 13), (sx(3), 15), (sx(2), 20), (sx(5), 24), (sx(5), 19), (sx(9), 17)]), "p_hug", 1))
    both(lambda sx: puts(a, [(sx(5), 24), (sx(6), 24)], "cream", 1))
    tag(a, 18, 10)


def shyghost(a):
    """A shy round ghost hiding its eyes behind two stubby hands."""
    P(a, [(16, 16), (24, 14), (21, 19), (17, 21)], "p_white", 1)                            # tail wisp
    E(a, [3, 1, 20, 21], "p_white")
    R(a, [9, 16, 14, 18], "ink", 1)                                                         # sheepish mouth
    puts(a, [(9, 18), (14, 18)], "p_white", 1)
    puts(a, [(11, 18), (12, 18)], "pink", 1)
    rows = [".....##...",                                                                   # a mitten hand raised from the side,
            "..##.#o##.",                                                                   # fingers up, its arm sticking out
            "..#o##o#o#",                                                                   # past the body
            "..#o##o#o#",
            "..#ooooooo#",
            "..#oooooo#",
            ".#oooooo#",
            "#ooooo##",
            "#oooo#",
            "#ooo#",
            ".###"]
    for mirrored in (False, True):
        for dy, row in enumerate(rows):
            for dx, c in enumerate(row):
                if c != ".":
                    x = dx
                    a.put(23 - x if mirrored else x, 5 + dy, "p_white", 3 if c == "#" else 1)
    both_brow = [(6, 3), (7, 3), (8, 4)]
    puts(a, both_brow + [(23 - x, y) for x, y in both_brow], "p_white", 3)
    both(lambda sx: puts(a, [(sx(5), 17), (sx(6), 17)], "pink", 0))


def cactus(a):
    """A startled little cactus, mid-run: bent arms, one leg up, a face of three holes."""
    line(a, [(10, 16), (7, 19), (4, 19)], "p_cactus", 1, 3)                                 # legs
    line(a, [(14, 16), (16, 20), (15, 24)], "p_cactus", 1, 3)
    line(a, [(9, 12), (5, 12), (4, 6)], "p_cactus", 1, 3)                                   # arms: one up, one down
    line(a, [(15, 12), (19, 12), (20, 17)], "p_cactus", 1, 3)
    R(a, [8, 3, 16, 17], "p_cactus")
    E(a, [8, 1, 16, 7], "p_cactus", 0)
    for x, y in ((10, 0), (12, 0), (14, 0), (13, 1), (11, 1)):
        a.put(x, y, "p_yellow", 1)
    both(lambda sx: E(a, side(sx, 9, 6, 11, 9), "ink", 1))
    E(a, [11, 11, 13, 14], "ink", 1)
    puts(a, [(9, 15), (15, 4), (6, 11), (18, 12), (14, 16), (9, 4), (16, 20)], "p_yellow", 0)
    stitches(a, [(15, y) for y in range(8, 16)], "p_cactus", 3)


def lootimp(a):
    """A little green sneak with long ears, hugging a sack of coins bigger than itself."""
    E(a, [9, 6, 24, 21], "p_sack")                                                          # the sack on its back
    P(a, [(17, 7), (19, 2), (22, 3), (21, 8)], "p_sack", 1)
    line(a, [(17, 6), (22, 7)], "p_red", 1)
    stitches(a, [(x, 14) for x in range(15, 23)], "p_sack", 3)
    puts(a, [(19, 1), (20, 1), (21, 2), (23, 22), (22, 23), (23, 23)], "gold", 0)
    E(a, [5, 14, 13, 21], "p_wood", 1)                                                      # tunic
    line(a, [(5, 18), (13, 18)], "gold", 1)
    line(a, [(7, 20), (6, 23)], "p_gob", 1, 2), line(a, [(11, 20), (12, 23)], "p_gob", 1, 2)
    R(a, [3, 23, 7, 24], "p_fur", 1), R(a, [11, 23, 15, 24], "p_fur", 1)
    P(a, [(5, 8), (0, 4), (2, 11), (5, 12)], "p_gob", 1), P(a, [(13, 8), (18, 4), (16, 11), (13, 12)], "p_gob", 1)
    sewn_on(a, a.mask("ellipse", [4, 5, 14, 15]), "p_gob")
    R(a, [6, 8, 7, 9], "p_yellow", 0), R(a, [11, 8, 12, 9], "p_yellow", 0)
    puts(a, [(7, 9), (11, 9)], "ink")
    puts(a, [(9, 10), (9, 11), (8, 11)], "p_gob", 2)
    puts(a, [(x, 13) for x in range(7, 12)], "ink")
    a.put(8, 13, "p_white", 0)
    line(a, [(12, 15), (15, 12)], "p_gob", 1, 2)                                            # the arm over its shoulder


def fluffball(a):
    """A brown fluffball with big eyes and little green claws."""
    both(lambda sx: line(a, [(sx(5), 15), (sx(2), 18)], "p_claw", 1, 3))
    both(lambda sx: puts(a, [(sx(1), 20), (sx(3), 21), (sx(0), 18)], "cream", 1))
    E(a, [4, 4, 20, 21], "p_fur")
    for x, y in ((12, 2), (8, 3), (16, 3), (5, 6), (19, 6), (3, 10), (21, 10), (3, 15), (21, 15), (5, 19), (19, 19), (9, 22), (15, 22), (12, 22)):
        E(a, [x - 2, y - 1, x + 2, y + 2], "p_fur", 1)                                      # tufts round the edge
    both(lambda sx: E(a, side(sx, 6, 7, 10, 13), "p_white", 0))
    both(lambda sx: E(a, side(sx, 7, 9, 10, 13), "violet", 2))
    both(lambda sx: puts(a, [(sx(8), 10), (sx(8), 11), (sx(9), 11)], "ink"))
    both(lambda sx: a.put(sx(8), 9, "p_white", 0))
    puts(a, [(11, 15), (12, 16), (13, 15)], "ink")
    both(lambda sx: E(a, side(sx, 5, 21, 10, 24), "p_claw", 1))
    both(lambda sx: puts(a, [(sx(5), 24), (sx(7), 24)], "cream", 1))
    for x, y in ((8, 5), (15, 6), (10, 18), (15, 18), (6, 16), (18, 13)):
        puts(a, [(x, y), (x + 1, y + 1)], "p_fur", 2)


def gull(a):
    """A seagull with folded-down grey wings and a big stolen fry sticking out of its beak."""
    both(lambda sx: P(a, [(sx(8), 13), (sx(4), 15), (sx(2), 20), (sx(3), 21), (sx(8), 19)], "p_grey", 1))
    both(lambda sx: puts(a, [(sx(2), 20), (sx(3), 20), (sx(3), 21)], "black", 1))
    both(lambda sx: stitches(a, [(sx(x), 17) for x in range(3, 8)], "p_grey", 3))
    E(a, [7, 11, 17, 21], "p_white")
    sewn_on(a, a.mask("ellipse", [7, 2, 17, 13]), "p_white")
    both(lambda sx: puts(a, [(sx(9), 6), (sx(9), 7)], "ink"))
    both(lambda sx: puts(a, [(sx(8), 4), (sx(9), 5), (sx(10), 5)], "p_grey", 3))             # a shifty brow
    P(a, [(10, 8), (14, 8), (12, 13)], "p_fin", 1)                                           # beak, orange so the fry stands out
    f = Art(a.w, a.h)                                                                        # the fry: a thick square-cut stick
    f.fill(f.mask("poly", [(0, 9), (1, 8), (15, 11), (15, 12), (14, 13), (0, 10)]), "p_fry", 1)
    for x, y in ((2, 9), (3, 9), (4, 9), (5, 10), (6, 10), (7, 10), (8, 10), (9, 11), (10, 11), (11, 11), (12, 11)):
        f.put(x, y, "p_fry", 0)
    puts(f, [(0, 9), (0, 10), (1, 8), (1, 9), (1, 10)], "p_fry", 2)                          # its crisp end
    for y in range(a.h):                                                                     # a dark edge where it lies on the toy
        for x in range(a.w):
            if not f.mat[y, x] and a.mat[y, x] and any(0 <= x + dx < a.w and 0 <= y + dy < a.h and f.mat[y + dy, x + dx]
                                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                a.put(x, y, "p_fry", 3)
    paste(a, f)
    both(lambda sx: line(a, [(sx(10), 21), (sx(10), 23)], "p_fin", 1))
    both(lambda sx: puts(a, [(sx(x), 24) for x in (8, 9, 10, 11)], "p_fin", 1))
    stitches(a, [(12, y) for y in range(15, 20)], "p_white", 3)


def moogle(a):
    """A round white helper: a red bobble on a stalk, small purple bat wings, eyes squeezed shut."""
    line(a, [(12, 8), (13, 5), (16, 4)], "black", 2)
    E(a, [15, 0, 21, 6], "p_red")
    a.put(17, 1, "p_white", 0)
    both(lambda sx: P(a, [(sx(7), 15), (sx(1), 10), (sx(0), 15), (sx(2), 15), (sx(2), 18), (sx(4), 17), (sx(5), 20), (sx(8), 18)], "p_wing", 1))
    E(a, [8, 16, 16, 23], "p_white")
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 7, 21, 11, 24)), "p_white", 1))
    both(lambda sx: P(a, [(sx(5), 11), (sx(5), 5), (sx(10), 8)], "p_white", 1))             # ears
    both(lambda sx: puts(a, [(sx(6), 8), (sx(6), 9), (sx(7), 9)], "pink", 1))
    sewn_on(a, a.mask("ellipse", [4, 7, 20, 18]), "p_white")
    both(lambda sx: puts(a, [(sx(6), 12), (sx(7), 11), (sx(8), 11), (sx(9), 12)], "ink"))
    E(a, [10, 12, 14, 15], "pink", 1)
    a.put(11, 13, "pink", 0)
    puts(a, [(11, 17), (12, 16), (13, 17)], "p_white", 3)
    both(lambda sx: sewn_on(a, a.mask("ellipse", side(sx, 7, 17, 10, 20)), "p_white", 0))   # paws


def bigbird(a):
    """A chibi riding-bird chick, sitting, its big head turned three-quarters: a hooked beak that sticks out, a swept crest."""
    P(a, [(16, 17), (23, 13), (21, 17), (24, 18), (20, 20), (22, 22), (16, 22)], "p_yellow", 2)     # tail feathers
    E(a, [7, 13, 18, 23], "p_yellow")                                                        # a small round body
    P(a, [(20, 8), (24, 8), (21, 11), (24, 13), (19, 14)], "p_yellow", 2)                    # feathers flicking back off the cheek
    sewn_on(a, a.mask("ellipse", [5, 3, 21, 16]), "p_yellow")                                # the big head
    sewn_on(a, a.mask("poly", [(11, 5), (13, 2), (18, 0), (17, 2), (22, 1), (20, 4), (23, 5), (19, 7), (14, 5)]), "p_yellow", 0)   # crest, swept back
    for x, y in ((10, 17), (12, 18), (14, 17)):                                              # a fluffy ruff
        puts(a, [(x - 1, y - 1), (x, y - 1), (x + 1, y - 1), (x, y)], "p_yellow", 0)
    for dy, row in enumerate([".lll.", "lbbwl", "wbkgw", "wbkkw", "wbbbw", ".www."]):       # the near eye
        for dx, c in enumerate(row):
            if c != ".":
                a.put(13 + dx, 6 + dy, *{"l": ("blue", 3), "w": ("p_white", 0), "b": ("blue", 1), "g": ("p_white", 0), "k": ("ink", 1)}[c])
    for dy, row in enumerate(["ll", "bw", "kb", "kb", "bb"]):                                # the far eye, narrowed by the turn
        for dx, c in enumerate(row):
            a.put(7 + dx, 6 + dy, *{"l": ("blue", 3), "w": ("p_white", 0), "b": ("blue", 1), "k": ("ink", 1)}[c])
    beak = a.mask("poly", [(12, 13), (11, 12), (7, 11), (4, 12), (2, 14), (2, 17), (4, 15), (6, 15), (8, 16), (11, 15)])
    for y in range(a.h):                                                                     # its own dark edge, so it sits in front
        for x in range(a.w):
            if a.mat[y, x] and not beak[y, x] and any(0 <= x + dx < a.w and 0 <= y + dy < a.h and beak[y + dy, x + dx]
                                                      for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                a.put(x, y, "p_fin", 3)
    a.fill(beak, "p_fin", 1)
    puts(a, [(7, 11), (8, 11), (9, 11), (5, 12), (6, 12), (4, 13)], "p_fin", 0)
    line(a, [(4, 14), (7, 14), (11, 13)], "p_fin", 3)                                        # the mouth line, hooked tip over it
    puts(a, [(17, 13), (18, 13)], "pink", 0)
    for x0 in (4, 15):                                                                       # feet out in front: a brown sole
        sewn_on(a, a.mask("ellipse", [x0, 20, x0 + 5, 24]), "p_wood", 1)                     # with two small cream toes on top
        for x in (x0, x0 + 4):
            puts(a, [(x, 19), (x + 1, 19), (x, 20), (x + 1, 20), (x, 21), (x + 1, 21)], "cream", 0)
            puts(a, [(x, 22), (x + 1, 22)], "p_wood", 3)
    tag(a, 17, 17)


NEW = [    # id, label, drawing
    ("plush_imp", "1  one-eyed imp", imp),
    ("plush_frogfish", "2  frog-fish", frogfish),
    ("plush_toothchest", "3  biting chest", toothchest),
    ("plush_cavebug", "4  glow cave bug", cavebug),
    ("plush_hen", "5  cross hen", hen),
    ("plush_fangbunny", "6  fanged rabbit", bunny),
    ("plush_hugger", "7  head-hugger", hugger),
    ("plush_shyghost", "8  shy ghost", shyghost),
    ("plush_cactus", "9  startled cactus", cactus),
    ("plush_lootimp", "10  sack sneak", lootimp),
    ("plush_fluffball", "11  clawed fluffball", fluffball),
    ("plush_gull", "12  gull with a fry", gull),
    ("plush_moogle", "13  bobble helper", moogle),
    ("plush_bigbird", "14  big yellow bird", bigbird),
]


def sheet(path):
    K, gap, label, per_row = 8, 24, 18, 5
    cw, ch = 25 * K + 8 + 50 + gap, 25 * K + label + gap
    img = np.zeros((gap + ((len(NEW) + per_row - 1) // per_row) * ch, gap + per_row * cw, 4), dtype=np.uint8)
    img[...] = (*rgb("3b4354"), 255)
    texts = []
    for i, (_, name, fn) in enumerate(NEW):
        x, y = gap + (i % per_row) * cw, gap + (i // per_row) * ch
        px = draw25(fn)
        texts.append((x, y, name))
        over(img, big(px, K), x, y + label)
        over(img, big(px, 2), x + 25 * K + 8, y + label)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, y, t in texts:
        d.text((x, y), t, fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(os.path.join(sys.argv[1], "plush_sheet.png"))
    print(os.path.join(sys.argv[1], "plush_sheet.png"))
