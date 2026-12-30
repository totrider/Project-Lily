"""The basic weapons (Design/basic-weapons.md): one of each type in each material, drawn on lily_hook's Art canvas. Every
material has its own shapes, not only its own colours: wood = home-made practice gear (blunt or padded, lashed with rope:
nothing sharp), bronze = ancient (leaf blades, crescents, green patina), steel = soldierly (straight lines, wings, hooks),
gold = royal (flares, curls, rubies), gemstone = cut crystal in silver claws. lily_finds adds these to its WEAPONS; how
each type is held and swung is in lily_wield (BY_TYPE). Weapon ids: w_<material>_<type>. All point left, the grip on the
canvas's middle row (an axe's edge is on the underside, the side that leads)."""
import math

import lily_hook as lh

lh.MAT.update({
    "train": ("f0cf98", "c99a5e", "96693a", "4e3018"),      # pale practice wood
    "haft": ("b9855a", "8c5c38", "633c22", "321c0e"),       # the darker wood of a shaft
    "brz": ("ffd9a0", "d08c45", "96582a", "4c2810"),
    "stl": ("f4f8fc", "aebaca", "6c7a90", "2e384a"),
    "gld": ("fff6ae", "f5c832", "bf8614", "664006"),
    "crystal": ("ffffff", "cdeeff", "8fc4e8", "3d6a96"),
    "sinew": ("fffaf0", "e8dcc0", "b8a888", "6a5c44"),      # a practice weapon's cloth
    "verd": ("b8f0d0", "5fb894", "3c8468", "1c4436"),       # the patina on old bronze
})

MATERIALS = ("wood", "bronze", "steel", "gold", "gem")


def _poly(a, pts, mat, tone=None):
    a.fill(a.mask("poly", pts), mat, tone)


def _rect(a, box, mat, tone=None):
    a.fill(a.mask("rect", box), mat, tone)


def _line(a, pts, mat, tone):
    a.fill(a.mask("line", pts), mat, tone)


def _bar(a, x0, x1, c, half, mat):
    """A level shaft: lit along the top, shaded along the bottom."""
    _rect(a, [x0, c - half, x1, c + half], mat, 1)
    for x in range(x0, x1 + 1):
        a.put(x, c - half, mat, 0), a.put(x, c + half, mat, 2)


def _bound(a, x0, x1, c, half, mat):
    """The binding where her hands go."""
    _bar(a, x0, x1, c, half, mat)
    for x in range(x0 + 1, x1 - 1, 3):
        a.put(x, c - half + 1, mat, 3), a.put(x + 1, c, mat, 3), a.put(x + 1, c + half - 1, mat, 3)


def disc(a, x, y, r, mat, tone=None):
    a.fill(a.mask("ellipse", [x - r, y - r, x + r, y + r]), mat, tone)


def dots(a, mat, tone, *pts):
    for x, y in pts:
        a.put(x, y, mat, tone)


def lash(a, x0, x1, c, h):
    """Rope wound crosswise: how a practice weapon is held together."""
    _rect(a, [x0, c - h, x1, c + h], "sinew", 1)
    for x in range(x0, x1, 3):
        _line(a, [(x, c - h), (x + 2, c + h)], "sinew", 2)
        _line(a, [(x + 2, c - h), (x, c + h)], "sinew", 3)


def grain(a, *runs):
    for x0, x1, y in runs:
        _line(a, [(x0, y), (x1, y)], "train", 2)


# ---- swords
def sword_wood(a):      # carved from a plank, round tip, notched, a stick lashed on as the guard
    c = a.h // 2
    _poly(a, [(4, c - 2), (7, c - 3), (20, c - 3), (22, c - 1), (24, c - 3), (38, c - 3), (38, c + 3), (31, c + 3), (29, c + 2), (27, c + 3), (7, c + 3), (4, c + 2), (3, c)], "train", 1)
    _line(a, [(7, c - 3), (19, c - 3)], "train", 0), _line(a, [(25, c - 3), (37, c - 3)], "train", 0)
    grain(a, (8, 16, c - 1), (12, 26, c + 1), (28, 35, c - 1))
    _rect(a, [38, c - 7, 41, c + 7], "haft", 1), _line(a, [(38, c - 7), (38, c + 7)], "haft", 0)
    lash(a, 37, 42, c, 3)
    _bar(a, 43, 51, c, 1, "haft"), _rect(a, [52, c - 2, 54, c + 2], "haft", 1)


def sword_bronze(a):    # an ancient leaf blade with a raised midrib, a riveted half-moon hilt, a disc pommel, green patina
    c = a.h // 2
    _poly(a, [(2, c), (10, c - 3), (19, c - 5), (27, c - 3), (33, c - 2), (38, c - 3), (38, c + 3), (33, c + 2), (27, c + 3), (19, c + 5), (10, c + 3)], "brz", 1)
    _line(a, [(10, c - 3), (19, c - 5), (27, c - 3), (33, c - 2)], "brz", 0), _line(a, [(10, c + 3), (19, c + 5), (27, c + 3), (33, c + 2)], "brz", 2)
    _line(a, [(4, c - 1), (37, c - 1)], "brz", 0), _line(a, [(4, c), (37, c)], "brz", 2)
    _poly(a, [(36, c - 3), (40, c - 6), (43, c - 6), (43, c + 6), (40, c + 6), (36, c + 3), (40, c + 2), (40, c - 2)], "brz", 2)
    _line(a, [(40, c - 6), (43, c - 6)], "brz", 0)
    dots(a, "brz", 0, (41, c - 4), (41, c), (41, c + 4))
    dots(a, "verd", 1, (31, c + 1), (32, c + 1), (20, c + 3), (21, c + 3), (42, c + 2), (42, c + 3))
    _bound(a, 44, 50, c, 1, "leather")
    disc(a, 53, c, 4, "brz", 2), disc(a, 53, c, 2.4, "brz", 1), dots(a, "brz", 0, (53, c), (52, c - 1))
    dots(a, "verd", 0, (55, c + 2))

def sword_steel(a):     # a knight's arming sword: narrow, long straight cross, wheel pommel
    c = a.h // 2
    _poly(a, [(1, c), (11, c - 3), (38, c - 3), (38, c + 3), (11, c + 3)], "stl", 1)
    _line(a, [(3, c - 1), (11, c - 3), (37, c - 3)], "stl", 0), _line(a, [(3, c + 1), (11, c + 3), (37, c + 3)], "stl", 2)
    _line(a, [(9, c), (31, c)], "stl", 3), _line(a, [(9, c - 1), (31, c - 1)], "stl", 2)
    _rect(a, [39, c - 10, 40, c + 10], "stl", 1), _line(a, [(39, c - 10), (39, c + 10)], "stl", 0)
    _rect(a, [38, c - 11, 41, c - 9], "stl", 2), _rect(a, [38, c + 9, 41, c + 11], "stl", 2)
    _bound(a, 41, 49, c, 1, "leather")
    disc(a, 52, c, 3, "stl", 1), disc(a, 52, c, 1, "stl", 2), dots(a, "stl", 0, (51, c - 2), (52, c - 2))


def sword_gold(a):      # a royal blade: long, with a flared point, swept wing quillons, rubies and engraving
    c = a.h // 2
    _poly(a, [(1, c), (8, c - 4), (13, c - 2), (37, c - 3), (37, c + 3), (13, c + 2), (8, c + 4)], "gld", 1)
    _line(a, [(3, c - 1), (8, c - 4), (13, c - 2), (36, c - 3)], "gld", 0), _line(a, [(8, c + 4), (13, c + 2), (36, c + 3)], "gld", 2)
    _line(a, [(12, c), (33, c)], "gld", 3)
    for x in (16, 22, 28):
        dots(a, "gld", 0, (x, c)), dots(a, "gld", 3, (x, c - 1), (x, c + 1))
    for s in (-1, 1):
        _poly(a, [(38, c + 2 * s), (38, c + 6 * s), (35, c + 9 * s), (30, c + 9 * s), (30, c + 11 * s), (37, c + 12 * s), (41, c + 9 * s), (42, c + 3 * s)], "gld", 1)
        _line(a, [(30, c + 11 * s), (37, c + 12 * s), (41, c + 9 * s)], "gld", 0 if s < 0 else 2)
        dots(a, "ruby", 1, (32, c + 10 * s))
    disc(a, 40, c, 3.4, "gld", 2), disc(a, 40, c, 2, "ruby", 1), dots(a, "ruby", 0, (39, c - 1))
    _bound(a, 43, 49, c, 1, "ruby")
    _poly(a, [(50, c - 2), (53, c - 5), (56, c - 3), (54, c), (56, c + 3), (53, c + 5), (50, c + 2)], "gld", 1)
    disc(a, 52, c, 1.6, "ruby", 1)

def sword_gem(a):       # cut crystal: a stepped, angular blade held in silver claws
    c = a.h // 2
    _poly(a, [(1, c), (9, c - 5), (14, c - 3), (20, c - 6), (27, c - 3), (33, c - 5), (37, c - 2), (37, c + 2), (33, c + 5), (27, c + 3), (20, c + 6), (14, c + 3), (9, c + 5)], "crystal", 1)
    for tip, up, end in (((1, c), 9, 14), ((14, c), 20, 27), ((27, c), 33, 37)):
        h = 5 if up != 20 else 6
        _poly(a, [tip, (up, c - h), (end, c)], "crystal", 0)
        _poly(a, [tip, (up, c + h), (end, c)], "crystal", 2)
        _line(a, [(up, c - h), (up, c)], "crystal", 1), _line(a, [(up, c), (up, c + h)], "crystal", 3)
    _line(a, [(1, c), (36, c)], "crystal", 0)
    for s in (-1, 1):
        _poly(a, [(34, c + 3 * s), (38, c + 3 * s), (41, c + 8 * s), (39, c + 9 * s), (38, c + 6 * s), (32, c + 6 * s)], "silver", 1)
    _rect(a, [38, c - 3, 41, c + 3], "silver", 1), disc(a, 40, c, 1.6, "indigo", 1)
    _bound(a, 42, 49, c, 1, "indigo")
    _poly(a, [(50, c - 2), (52, c - 3), (55, c), (52, c + 3), (50, c + 2)], "crystal", 1), dots(a, "crystal", 0, (52, c - 2), (53, c - 1), (52, c - 1))


# ---- axes (edge on the underside)
def axe_haft(a, c, wrap):
    _bar(a, 6, 48, c, 1, "haft")
    _bound(a, 34, 47, c, 1, wrap)


def axe_wood(a):        # a block of wood lashed to a crooked branch
    c = a.h // 2
    axe_haft(a, c, "sinew")
    _poly(a, [(6, c - 4), (18, c - 4), (19, c + 2), (21, c + 12), (18, c + 14), (6, c + 14), (4, c + 11), (5, c + 2)], "train", 1)
    _line(a, [(5, c + 2), (4, c + 11)], "train", 0), _line(a, [(6, c + 14), (18, c + 14)], "train", 0)
    grain(a, (7, 12, c + 6), (10, 18, c + 9), (8, 14, c + 11), (8, 15, c - 2))
    lash(a, 9, 15, c, 4)
    _poly(a, [(3, c + 10), (7, c + 11), (16, c + 11), (21, c + 10), (22, c + 14), (18, c + 16), (7, c + 16), (3, c + 14)], "sinew", 1)     # the edge wrapped in cloth
    for x in (6, 11, 16):
        _line(a, [(x, c + 11), (x + 2, c + 16)], "sinew", 2)
    _poly(a, [(28, c - 1), (31, c - 4), (32, c - 3), (31, c - 1)], "haft", 1)
    _rect(a, [48, c - 2, 50, c + 2], "haft", 2)


def axe_bronze(a):      # an old half-moon axe: a thin crescent on two arms, open between
    c = a.h // 2
    axe_haft(a, c, "leather")
    _poly(a, [(1, c + 4), (4, c + 11), (9, c + 15), (15, c + 16), (21, c + 14), (25, c + 9), (26, c + 4), (20, c + 8), (13, c + 10), (7, c + 8)], "brz", 1)
    _line(a, [(1, c + 4), (4, c + 11), (9, c + 15), (15, c + 16), (21, c + 14), (25, c + 9), (26, c + 4)], "brz", 0)
    for x0, x1 in ((7, 10), (17, 20)):
        _poly(a, [(x0, c), (x1, c), (x1, c + 10), (x0, c + 10)], "brz", 2)
    for x in (7, 18):
        _rect(a, [x, c - 2, x + 2, c + 2], "brz", 1)
    dots(a, "verd", 1, (8, c + 5), (19, c + 7), (12, c + 11), (13, c + 11), (18, c + 2))
    _poly(a, [(1, c - 1), (6, c - 2), (6, c + 2), (1, c + 1)], "brz", 0)
    _rect(a, [48, c - 2, 50, c + 2], "brz", 1)


def axe_steel(a):       # a bearded war axe: the edge drops long toward her hand, a spike behind
    c = a.h // 2
    axe_haft(a, c, "leather")
    _poly(a, [(6, c - 1), (14, c - 1), (15, c + 4), (22, c + 7), (28, c + 15), (24, c + 15), (20, c + 11), (15, c + 11), (12, c + 14), (5, c + 15), (3, c + 10), (6, c + 5)], "stl", 1)
    _line(a, [(3, c + 10), (5, c + 15), (12, c + 14)], "stl", 0), _line(a, [(22, c + 7), (28, c + 15), (24, c + 15)], "stl", 0)
    _line(a, [(8, c + 4), (8, c + 9), (6, c + 12)], "stl", 2)
    _poly(a, [(7, c - 1), (13, c - 1), (11, c - 5), (10, c - 9), (9, c - 5)], "stl", 2), _line(a, [(10, c - 9), (10, c - 3)], "stl", 0)
    _rect(a, [6, c - 2, 14, c + 2], "stl", 2), dots(a, "stl", 0, (8, c), (12, c))
    _rect(a, [16, c - 1, 30, c - 1], "stl", 1), _rect(a, [16, c + 1, 30, c + 1], "stl", 2)
    _rect(a, [48, c - 2, 50, c + 2], "stl", 1)


def axe_gold(a):        # a double-bladed throne axe: two fans, a ruby at the heart
    c = a.h // 2
    axe_haft(a, c, "ruby")
    for s in (-1, 1):
        _poly(a, [(9, c + 2 * s), (15, c + 2 * s), (17, c + 7 * s), (23, c + 11 * s), (20, c + 15 * s), (12, c + 17 * s), (4, c + 15 * s), (1, c + 11 * s), (7, c + 7 * s)], "gld", 1)
        _line(a, [(1, c + 11 * s), (4, c + 15 * s), (12, c + 17 * s), (20, c + 15 * s), (23, c + 11 * s)], "gld", 0 if s < 0 else 2)
        _line(a, [(5, c + 11 * s), (8, c + 13 * s), (12, c + 14 * s), (16, c + 13 * s), (19, c + 11 * s)], "gld", 3)
        dots(a, "gld", 0, (12, c + 6 * s), (11, c + 9 * s), (13, c + 9 * s), (12, c + 11 * s))
    disc(a, 12, c, 3.4, "gld", 2), disc(a, 12, c, 2, "ruby", 1), dots(a, "ruby", 0, (11, c - 1))
    _poly(a, [(1, c), (6, c - 2), (6, c + 2)], "gld", 1)
    disc(a, 50, c, 2.4, "gld", 1)


def axe_gem(a):         # one cleaved crystal, sharp facets, silver claws
    c = a.h // 2
    axe_haft(a, c, "indigo")
    pts = [(9, c - 7), (15, c - 3), (17, c + 3), (26, c + 10), (19, c + 11), (16, c + 17), (10, c + 13), (1, c + 14), (4, c + 7), (8, c + 3), (6, c - 2)]
    _poly(a, pts, "crystal", 1)
    heart = (12, c + 6)
    for p, q, t in (((1, c + 14), (4, c + 7), 0), ((4, c + 7), (8, c + 3), 0), ((1, c + 14), (10, c + 13), 0), ((10, c + 13), (16, c + 17), 2), ((16, c + 17), (19, c + 11), 3), ((19, c + 11), (26, c + 10), 2), ((17, c + 3), (26, c + 10), 0), ((9, c - 7), (15, c - 3), 0)):
        _poly(a, [heart, p, q], "crystal", t)
    for p in ((1, c + 14), (16, c + 17), (26, c + 10), (4, c + 7)):
        _line(a, [heart, p], "crystal", 0)
    _rect(a, [7, c - 2, 17, c + 2], "silver", 1)
    for x in (8, 15):
        _poly(a, [(x, c + 2), (x + 2, c + 2), (x + 1, c + 7)], "silver", 2)
    disc(a, 12, c, 1.6, "indigo", 1)
    _rect(a, [48, c - 2, 50, c + 2], "silver", 1)


# ---- maces
def mace_haft(a, c, wrap):
    _bar(a, 17, 44, c, 1, "haft")
    _bound(a, 34, 44, c, 1, wrap)


def mace_wood(a):       # a practice club: a rounded wooden knob in a tied cloth padding, nothing sharp
    c = a.h // 2
    mace_haft(a, c, "sinew")
    _poly(a, [(14, c - 5), (21, c - 3), (30, c - 2), (30, c + 2), (21, c + 3), (14, c + 5)], "train", 1)
    grain(a, (19, 27, c))
    a.fill(a.mask("ellipse", [2, c - 8, 18, c + 8]), "sinew", 1)
    a.fill(a.mask("ellipse", [4, c - 7, 12, c - 1]), "sinew", 0)
    for pts in ([(5, c - 6), (8, c), (5, c + 6)], [(11, c - 8), (14, c), (11, c + 8)]):
        _line(a, pts, "sinew", 2)
    lash(a, 16, 19, c, 5)
    _rect(a, [45, c - 2, 46, c + 2], "haft", 2)

def mace_bronze(a):     # a knobbed ball head, rows of round studs
    c = a.h // 2
    mace_haft(a, c, "leather")
    for x, y in ((11, c - 8), (4, c - 5), (18, c - 5), (3, c + 1), (4, c + 6), (18, c + 6), (11, c + 9)):
        disc(a, x, y, 2.4, "brz", 1), dots(a, "brz", 0, (x - 1, y - 1))
    disc(a, 11, c, 7.5, "brz", 1)
    for x, y in ((8, c - 4), (14, c - 4), (6, c + 1), (11, c), (16, c + 1), (8, c + 5), (14, c + 5)):
        dots(a, "brz", 0, (x, y), (x + 1, y)), dots(a, "brz", 2, (x, y + 1), (x + 1, y + 1))
    dots(a, "verd", 1, (7, c + 3), (13, c - 6), (16, c + 4), (17, c + 3))
    _rect(a, [20, c - 3, 22, c + 3], "brz", 2), _rect(a, [25, c - 2, 26, c + 2], "brz", 1)
    disc(a, 46, c, 2.2, "brz", 1)


def mace_steel(a):      # a war mace: sharp separate flanges, a long top spike, steel collar down the haft
    c = a.h // 2
    mace_haft(a, c, "leather")
    _bar(a, 18, 30, c, 1, "stl")
    _poly(a, [(0, c), (8, c - 2), (8, c + 2)], "stl", 0)
    for s in (-1, 1):
        _poly(a, [(7, c + s), (9, c + 10 * s), (13, c + 5 * s), (18, c + 8 * s), (19, c + s)], "stl", 0 if s < 0 else 2)
        _line(a, [(9, c + 10 * s), (11, c + 2 * s)], "stl", 1)
    _rect(a, [7, c - 2, 20, c + 2], "stl", 1), _line(a, [(7, c - 2), (20, c - 2)], "stl", 0), _line(a, [(7, c + 2), (20, c + 2)], "stl", 3)
    _rect(a, [30, c - 3, 32, c + 3], "stl", 2)
    _rect(a, [45, c - 2, 46, c + 2], "stl", 1), dots(a, "stl", 1, (47, c), (48, c))


def mace_gold(a):       # a sceptre: a caged ruby under a little crown
    c = a.h // 2
    mace_haft(a, c, "ruby")
    _bar(a, 19, 33, c, 1, "gld")
    for y in (c - 6, c, c + 6):
        _poly(a, [(6, y - 2), (1, y), (6, y + 2)], "gld", 1), dots(a, "gld", 0, (2, y))
    _rect(a, [6, c - 8, 8, c + 8], "gld", 1), _line(a, [(6, c - 8), (6, c + 8)], "gld", 0)
    disc(a, 14, c, 6, "ruby", 1), disc(a, 12, c - 2, 2, "ruby", 0)
    for s in (-1, 1):
        _line(a, [(8, c + 8 * s), (11, c + 8 * s), (16, c + 7 * s), (20, c + 3 * s)], "gld", 0 if s < 0 else 2)
        _line(a, [(8, c + 7 * s), (11, c + 7 * s), (16, c + 6 * s), (19, c + 3 * s)], "gld", 1)
    _line(a, [(8, c), (20, c)], "gld", 1)
    _rect(a, [20, c - 3, 22, c + 3], "gld", 2)
    disc(a, 46, c, 2.6, "gld", 1), dots(a, "ruby", 1, (46, c))


def mace_gem(a):        # a star of crystal points round a silver hub
    c = a.h // 2
    mace_haft(a, c, "indigo")
    for tip, b1, b2, t in (((0, c), (9, c - 3), (9, c + 3), 1), ((4, c - 10), (9, c - 1), (13, c - 4), 0), ((13, c - 12), (10, c - 3), (16, c - 3), 0), ((22, c - 9), (13, c - 4), (17, c - 1), 1),
                           ((4, c + 10), (9, c + 1), (13, c + 4), 2), ((13, c + 12), (10, c + 3), (16, c + 3), 2), ((22, c + 9), (13, c + 4), (17, c + 1), 3)):
        _poly(a, [tip, b1, b2], "crystal", t), _line(a, [tip, (12, c)], "crystal", 0 if t < 2 else 1)
    disc(a, 13, c, 4, "silver", 1), disc(a, 13, c, 1.8, "indigo", 1), dots(a, "indigo", 0, (12, c - 1))
    _rect(a, [19, c - 2, 23, c + 2], "silver", 1)
    _rect(a, [45, c - 2, 46, c + 2], "silver", 1), dots(a, "crystal", 1, (47, c), (48, c))


# ---- great hammers
def ham_haft(a, c, wrap, mat="haft"):
    _bar(a, 20, 85, c, 1, mat)
    _bound(a, 62, 84, c, 1, wrap)          # (a great weapon's grip fits in her fist too)


def ham_wood(a):        # a sawn log, end grain showing, roped to the haft
    c = a.h // 2
    ham_haft(a, c, "sinew")
    _rect(a, [5, c - 13, 22, c + 11], "haft", 1)
    for x, y0, y1 in ((8, c - 13, c - 4), (12, c - 8, c + 6), (16, c - 13, c - 2), (19, c - 3, c + 11), (7, c + 2, c + 11)):
        _line(a, [(x, y0), (x, y1)], "haft", 2)
    _line(a, [(5, c - 13), (5, c + 11)], "haft", 0)
    a.fill(a.mask("ellipse", [5, c + 7, 22, c + 16]), "train", 1)
    a.fill(a.mask("ellipse", [8, c + 9, 19, c + 14]), "train", 2), a.fill(a.mask("ellipse", [11, c + 10, 16, c + 13]), "train", 1)
    lash(a, 23, 29, c, 3)
    _rect(a, [86, c - 3, 87, c + 3], "haft", 2)


def ham_bronze(a):      # a plain cast drum of a head, both faces flared, one spiral engraved in the middle
    c = a.h // 2
    ham_haft(a, c, "leather")
    _poly(a, [(4, c - 15), (22, c - 15), (20, c - 9), (20, c + 9), (22, c + 15), (4, c + 15), (6, c + 9), (6, c - 9)], "brz", 1)
    for s in (-1, 1):
        _rect(a, [5, min(c + 15 * s, c + 11 * s), 21, max(c + 15 * s, c + 11 * s)], "brz", 0 if s < 0 else 2)
    _line(a, [(6, c - 9), (20, c - 9)], "brz", 3), _line(a, [(6, c + 9), (20, c + 9)], "brz", 3)
    _line(a, [(7, c - 8), (7, c + 8)], "brz", 0), _line(a, [(19, c - 8), (19, c + 8)], "brz", 2)
    _line(a, [(13, c), (15, c), (15, c + 2), (11, c + 2), (11, c - 3), (17, c - 3), (17, c + 5), (9, c + 5), (9, c - 5)], "brz", 3)
    dots(a, "verd", 1, (18, c + 7), (17, c + 7), (8, c - 7), (19, c + 12), (18, c + 13))
    _rect(a, [23, c - 4, 27, c + 4], "brz", 2), _rect(a, [86, c - 4, 89, c + 4], "brz", 1)

def ham_steel(a):       # a siege maul: a pointed beak behind, a toothed face in front, iron straps down the haft
    c = a.h // 2
    ham_haft(a, c, "leather")
    _bar(a, 25, 44, c, 2, "stl")
    for x in (30, 36, 42):
        dots(a, "stl", 3, (x, c))
    _rect(a, [7, c + 3, 21, c + 11], "stl", 1)
    _poly(a, [(4, c + 11), (24, c + 11), (24, c + 14), (22, c + 17), (19, c + 14), (16, c + 17), (13, c + 14), (10, c + 17), (7, c + 14), (4, c + 15)], "stl", 2)
    _line(a, [(4, c + 11), (24, c + 11)], "stl", 0)
    _poly(a, [(8, c - 3), (21, c - 3), (18, c - 8), (11, c - 13), (3, c - 16), (9, c - 9)], "stl", 1)
    _line(a, [(3, c - 16), (11, c - 13), (18, c - 8)], "stl", 0), _line(a, [(3, c - 16), (9, c - 9), (8, c - 3)], "stl", 2)
    _rect(a, [6, c - 4, 22, c + 4], "stl", 2), _line(a, [(6, c - 4), (22, c - 4)], "stl", 0)
    dots(a, "stl", 0, (9, c - 1), (14, c - 1), (19, c - 1), (9, c + 2), (19, c + 2))
    _rect(a, [86, c - 3, 88, c + 3], "stl", 1)


def ham_gold(a):        # a temple bell of a head: flared faces, a sun disc with a ruby, a crest on top
    c = a.h // 2
    ham_haft(a, c, "ruby")
    for x in (34, 46, 58):
        _rect(a, [x, c - 3, x + 2, c + 3], "gld", 1)
    for s in (-1, 1):
        _poly(a, [(8, c + 6 * s), (19, c + 6 * s), (23, c + 14 * s), (22, c + 17 * s), (5, c + 17 * s), (4, c + 14 * s)], "gld", 1)
        _rect(a, [6, c + 15 * s - (0 if s > 0 else 0), 21, c + 15 * s], "gld", 3)
        _line(a, [(5, c + 17 * s), (22, c + 17 * s)], "gld", 0 if s < 0 else 2)
    _rect(a, [8, c - 6, 19, c + 6], "gld", 2)
    for dx, dy in ((0, -9), (0, 9), (-9, 0), (9, 0), (-7, -6), (7, -6), (-7, 6), (7, 6)):
        _line(a, [(13, c), (13 + dx, c + dy)], "gld", 0)
    disc(a, 13, c, 5.5, "gld", 1), disc(a, 13, c, 3, "ruby", 1), dots(a, "ruby", 0, (12, c - 1), (12, c - 2))
    _poly(a, [(0, c), (5, c - 3), (5, c + 3)], "gld", 0)
    disc(a, 87, c, 2.8, "gld", 1)


def ham_gem(a):         # an uneven great crystal gripped in a silver claw, a silver haft collar
    c = a.h // 2
    ham_haft(a, c, "indigo")
    pts = [(12, c - 17), (20, c - 9), (23, c), (21, c + 10), (14, c + 17), (6, c + 11), (2, c + 2), (4, c - 9)]
    _poly(a, pts, "crystal", 1)
    heart = (11, c - 2)
    for i in range(len(pts)):
        _poly(a, [heart, pts[i], pts[(i + 1) % len(pts)]], "crystal", (1, 2, 2, 3, 2, 1, 0, 0)[i])
    for p in pts[::2]:
        _line(a, [heart, p], "crystal", 0)
    for s in (-1, 1):
        _poly(a, [(29, c + 2 * s), (24, c + 9 * s), (15, c + 13 * s), (13, c + 11 * s), (21, c + 8 * s), (23, c + 2 * s)], "silver", 1 if s < 0 else 2)
    _rect(a, [23, c - 4, 29, c + 4], "silver", 1), disc(a, 26, c, 1.8, "indigo", 1)
    _rect(a, [30, c - 2, 40, c + 2], "silver", 2)
    _poly(a, [(85, c - 3), (87, c - 3), (89, c), (87, c + 3), (85, c + 3)], "silver", 1)


def blade(a, c, mat, pts_top, mirror=True):
    """A blade from its upper outline (x, half width): filled, lit above, shaded below."""
    up = [(x, c - h) for x, h in pts_top]
    down = [(x, c + h) for x, h in pts_top]
    _poly(a, up + down[::-1], mat, 1)
    _line(a, up, mat, 0), _line(a, down, mat, 2)


def crystal_blade(a, c, steps):
    """A cut-crystal blade from (x, half width) steps: each widening is a facet, lit above and shaded below."""
    up = [(x, c - h) for x, h in steps]
    down = [(x, c + h) for x, h in steps]
    _poly(a, up + down[::-1], "crystal", 1)
    for i in range(1, len(steps) - 1, 2):
        x, h = steps[i]
        before, after = steps[i - 1][0], steps[i + 1][0]
        _poly(a, [(before, c), (x, c - h), (after, c)], "crystal", 0)
        _poly(a, [(before, c), (x, c + h), (after, c)], "crystal", 2)
        _line(a, [(x, c - h), (x, c)], "crystal", 1), _line(a, [(x, c), (x, c + h)], "crystal", 3)
    _line(a, [(steps[0][0], c), (steps[-1][0], c)], "crystal", 0)


def claws(a, x, c, reach, width=4):
    """Silver claws from a collar at x, gripping a crystal that ends to the left of it."""
    for s in (-1, 1):
        _poly(a, [(x - 4, c + 3 * s), (x, c + 3 * s), (x + 3, c + reach * s), (x + 1, c + (reach + 1) * s), (x, c + (reach - 2) * s), (x - width - 2, c + (reach - 2) * s)], "silver", 1 if s < 0 else 2)
    _rect(a, [x, c - 3, x + 3, c + 3], "silver", 1), disc(a, x + 2, c, 1.6, "indigo", 1)


# ---- daggers (grip 27..34)
def dag_wood(a):
    c = a.h // 2
    blade(a, c, "train", [(3, 1), (6, 3), (23, 3)])
    grain(a, (7, 13, c - 1), (11, 20, c + 1))
    _rect(a, [23, c - 5, 25, c + 5], "haft", 1), lash(a, 22, 27, c, 2)
    _bar(a, 28, 34, c, 1, "haft"), _rect(a, [35, c - 2, 37, c + 2], "haft", 1)


def dag_bronze(a):
    c = a.h // 2
    blade(a, c, "brz", [(3, 0), (10, 3), (15, 4), (20, 2), (24, 3)])
    _line(a, [(5, c), (23, c)], "brz", 2), _line(a, [(5, c - 1), (23, c - 1)], "brz", 0)
    _poly(a, [(23, c - 3), (26, c - 5), (28, c - 5), (28, c + 5), (26, c + 5), (23, c + 3), (26, c + 1), (26, c - 1)], "brz", 2)
    _bound(a, 29, 34, c, 1, "leather")
    disc(a, 37, c, 3, "brz", 2), disc(a, 37, c, 1.6, "brz", 1)
    dots(a, "verd", 1, (18, c + 2), (19, c + 2), (27, c + 3))


def dag_steel(a):       # a thin stiletto between two discs
    c = a.h // 2
    blade(a, c, "stl", [(1, 0), (12, 2), (23, 2)])
    _line(a, [(4, c), (22, c)], "stl", 3)
    _rect(a, [24, c - 6, 26, c + 6], "stl", 1), _line(a, [(24, c - 6), (24, c + 6)], "stl", 0)
    _bound(a, 27, 34, c, 1, "leather")
    _rect(a, [35, c - 5, 37, c + 5], "stl", 1), _line(a, [(35, c - 5), (35, c + 5)], "stl", 0), dots(a, "stl", 1, (38, c))


def dag_gold(a):        # a waved blade with little wings
    c = a.h // 2
    _poly(a, [(2, c), (6, c - 3), (10, c - 1), (14, c - 4), (18, c - 2), (24, c - 3), (24, c + 3), (20, c + 1), (16, c + 4), (12, c + 1), (8, c + 3), (5, c + 1)], "gld", 1)
    _line(a, [(2, c), (6, c - 3), (10, c - 1), (14, c - 4), (18, c - 2), (23, c - 3)], "gld", 0)
    _line(a, [(3, c), (8, c - 1), (12, c - 1), (16, c + 1), (22, c)], "gld", 3)
    for s in (-1, 1):
        _poly(a, [(25, c + 2 * s), (25, c + 5 * s), (21, c + 7 * s), (22, c + 9 * s), (28, c + 8 * s), (29, c + 2 * s)], "gld", 1 if s < 0 else 2)
    disc(a, 27, c, 2.4, "gld", 2), disc(a, 27, c, 1.4, "ruby", 1)
    _bound(a, 30, 34, c, 1, "ruby")
    disc(a, 37, c, 2.6, "gld", 1), dots(a, "ruby", 1, (37, c))


def dag_gem(a):
    c = a.h // 2
    crystal_blade(a, c, [(1, 0), (9, 4), (14, 2), (19, 5), (24, 2)])
    claws(a, 24, c, 7, 2)
    _bound(a, 28, 34, c, 1, "indigo")
    _poly(a, [(35, c - 2), (37, c - 3), (40, c), (37, c + 3), (35, c + 2)], "crystal", 1), dots(a, "crystal", 0, (37, c - 2), (38, c - 1))


# ---- spears (grip 56..72)
def spear_haft(a, c, wrap, butt):
    _bar(a, 20, 95, c, 1, "haft")
    _bound(a, 56, 72, c, 1, wrap)
    _rect(a, [94, c - 2, 97, c + 2], butt, 1)


def spear_wood(a):      # a pole with a rag ball tied on the end
    c = a.h // 2
    spear_haft(a, c, "sinew", "haft")
    a.fill(a.mask("ellipse", [4, c - 6, 19, c + 6]), "sinew", 1)
    a.fill(a.mask("ellipse", [6, c - 5, 13, c - 1]), "sinew", 0)
    for x in (9, 14):
        _line(a, [(x, c - 5), (x + 3, c), (x, c + 5)], "sinew", 2)
    lash(a, 18, 23, c, 3)


def spear_bronze(a):    # a broad leaf with two eyelets, a long butt spike
    c = a.h // 2
    spear_haft(a, c, "leather", "brz")
    blade(a, c, "brz", [(2, 0), (9, 5), (15, 6), (21, 2)])
    _line(a, [(4, c - 1), (24, c - 1)], "brz", 0), _line(a, [(4, c), (24, c)], "brz", 2)
    dots(a, "brz", 3, (14, c - 3), (15, c - 3), (14, c + 3), (15, c + 3))
    _poly(a, [(20, c - 2), (30, c - 1), (30, c + 1), (20, c + 2)], "brz", 1)
    _poly(a, [(96, c - 2), (99, c), (96, c + 2)], "brz", 1)
    dots(a, "verd", 1, (11, c + 3), (12, c + 4), (24, c + 1))


def spear_steel(a):     # a winged spear: a long narrow point with two lugs under it
    c = a.h // 2
    spear_haft(a, c, "leather", "stl")
    blade(a, c, "stl", [(0, 0), (9, 3), (22, 2)])
    _line(a, [(3, c), (22, c)], "stl", 3)
    _rect(a, [23, c - 2, 32, c + 2], "stl", 1), _line(a, [(23, c - 2), (32, c - 2)], "stl", 0), _line(a, [(23, c + 2), (32, c + 2)], "stl", 2)
    for s in (-1, 1):
        _poly(a, [(25, c + 2 * s), (21, c + 8 * s), (24, c + 9 * s), (30, c + 2 * s)], "stl", 0 if s < 0 else 2)
    dots(a, "stl", 3, (27, c), (30, c))


def spear_gold(a):      # a parade spear: broad blade, curled side blades, a red tassel
    c = a.h // 2
    spear_haft(a, c, "ruby", "gld")
    blade(a, c, "gld", [(1, 0), (8, 4), (14, 3), (22, 2)])
    _line(a, [(4, c), (22, c)], "gld", 3)
    for s in (-1, 1):
        _poly(a, [(24, c + 2 * s), (22, c + 7 * s), (16, c + 9 * s), (14, c + 7 * s), (17, c + 11 * s), (25, c + 10 * s), (28, c + 2 * s)], "gld", 0 if s < 0 else 2)
    disc(a, 25, c, 3.2, "gld", 1), disc(a, 25, c, 1.8, "ruby", 1), dots(a, "ruby", 0, (24, c - 1))
    _rect(a, [29, c - 2, 31, c + 2], "gld", 2)
    _poly(a, [(31, c + 1), (34, c + 1), (39, c + 9), (36, c + 8), (35, c + 11), (32, c + 8)], "ruby", 1)


def spear_gem(a):       # a long crystal point with two small shards beside it
    c = a.h // 2
    spear_haft(a, c, "indigo", "silver")
    crystal_blade(a, c, [(0, 0), (10, 5), (15, 2), (19, 4), (24, 2)])
    for s in (-1, 1):
        _poly(a, [(18, c + 9 * s), (26, c + 3 * s), (29, c + 4 * s)], "crystal", 0 if s < 0 else 2)
    _rect(a, [24, c - 3, 29, c + 3], "silver", 1), disc(a, 27, c, 1.6, "indigo", 1)
    _rect(a, [30, c - 2, 35, c + 2], "silver", 2)


# ---- long swords (grip 59..74)
def long_wood(a):
    c = a.h // 2
    _poly(a, [(4, c - 2), (7, c - 3), (30, c - 3), (32, c - 1), (34, c - 3), (55, c - 3), (55, c + 3), (44, c + 3), (42, c + 2), (40, c + 3), (7, c + 3), (4, c + 2), (3, c)], "train", 1)
    _line(a, [(7, c - 3), (29, c - 3)], "train", 0), _line(a, [(35, c - 3), (54, c - 3)], "train", 0)
    grain(a, (9, 20, c - 1), (16, 34, c + 1), (37, 50, c - 1), (45, 52, c + 1))
    _rect(a, [55, c - 9, 58, c + 9], "haft", 1), _line(a, [(55, c - 9), (55, c + 9)], "haft", 0)
    lash(a, 54, 59, c, 3)
    _bar(a, 60, 74, c, 1, "haft"), _rect(a, [75, c - 2, 78, c + 2], "haft", 1)


def long_bronze(a):     # a long waisted blade that swells near the point, half-moon hilt
    c = a.h // 2
    blade(a, c, "brz", [(2, 0), (12, 5), (22, 6), (32, 3), (48, 3), (53, 4)])
    _line(a, [(4, c - 1), (52, c - 1)], "brz", 0), _line(a, [(4, c), (52, c)], "brz", 2)
    _poly(a, [(51, c - 4), (55, c - 9), (59, c - 9), (59, c + 9), (55, c + 9), (51, c + 4), (55, c + 3), (55, c - 3)], "brz", 2)
    _line(a, [(55, c - 9), (59, c - 9)], "brz", 0)
    dots(a, "brz", 0, (57, c - 6), (57, c), (57, c + 6))
    _bound(a, 60, 74, c, 1, "leather")
    disc(a, 78, c, 4, "brz", 2), disc(a, 78, c, 2.4, "brz", 1), dots(a, "brz", 0, (77, c - 1))
    dots(a, "verd", 1, (26, c + 4), (27, c + 4), (44, c + 2), (58, c + 5), (58, c + 6))


def long_steel(a):      # straight and narrow with a bare neck above a cross with ball ends
    c = a.h // 2
    blade(a, c, "stl", [(1, 0), (13, 3), (48, 3)])
    _line(a, [(11, c), (42, c)], "stl", 3), _line(a, [(11, c - 1), (42, c - 1)], "stl", 2)
    _rect(a, [49, c - 2, 55, c + 2], "stl", 2), _line(a, [(49, c - 2), (55, c - 2)], "stl", 1)
    _rect(a, [56, c - 11, 57, c + 11], "stl", 1), _line(a, [(56, c - 11), (56, c + 11)], "stl", 0)
    disc(a, 56.5, c - 11, 2, "stl", 1), disc(a, 56.5, c + 11, 2, "stl", 1)
    _bound(a, 59, 74, c, 1, "leather")
    _poly(a, [(75, c - 1), (78, c - 4), (80, c - 3), (82, c), (80, c + 3), (78, c + 4), (75, c + 1)], "stl", 1), dots(a, "stl", 0, (78, c - 2), (79, c - 2))


def long_gold(a):       # a flame-edged blade under great swept wings
    c = a.h // 2
    top = [(1, 0), (8, 4), (14, 2), (20, 4), (26, 2), (32, 4), (38, 2), (44, 4), (52, 3)]
    blade(a, c, "gld", top)
    _line(a, [(9, c), (48, c)], "gld", 3)
    for x in (14, 26, 38):
        dots(a, "gld", 0, (x, c))
    for s in (-1, 1):
        _poly(a, [(55, c + 2 * s), (55, c + 7 * s), (50, c + 11 * s), (43, c + 11 * s), (44, c + 13 * s), (53, c + 13 * s), (59, c + 9 * s), (59, c + 2 * s)], "gld", 1)
        _line(a, [(44, c + 13 * s), (53, c + 13 * s), (59, c + 9 * s)], "gld", 0 if s < 0 else 2)
        dots(a, "ruby", 1, (46, c + 12 * s))
    disc(a, 57, c, 3.6, "gld", 2), disc(a, 57, c, 2.2, "ruby", 1), dots(a, "ruby", 0, (56, c - 1))
    _bound(a, 60, 74, c, 1, "ruby")
    _poly(a, [(75, c - 2), (78, c - 5), (82, c - 3), (80, c), (82, c + 3), (78, c + 5), (75, c + 2)], "gld", 1), disc(a, 77, c, 1.6, "ruby", 1)


def long_gem(a):
    c = a.h // 2
    crystal_blade(a, c, [(1, 0), (10, 5), (17, 3), (25, 6), (33, 3), (41, 6), (48, 3), (52, 3)])
    claws(a, 55, c, 10, 5)
    _bound(a, 59, 74, c, 1, "indigo")
    _poly(a, [(75, c - 2), (78, c - 4), (82, c), (78, c + 4), (75, c + 2)], "crystal", 1), dots(a, "crystal", 0, (78, c - 3), (79, c - 2), (78, c - 1))


# ---- greatswords (grip 88..105)
def great_wood(a):      # two planks bound together with rope
    c = a.h // 2
    _poly(a, [(4, c - 5), (8, c - 8), (78, c - 8), (78, c + 8), (8, c + 8), (4, c + 5), (3, c)], "train", 1)
    _line(a, [(8, c - 8), (77, c - 8)], "train", 0), _line(a, [(8, c + 8), (77, c + 8)], "train", 2)
    _line(a, [(4, c), (78, c)], "haft", 2)
    grain(a, (10, 28, c - 4), (36, 58, c - 5), (20, 44, c + 4), (50, 70, c + 3), (62, 74, c - 3))
    lash(a, 24, 29, c, 9), lash(a, 56, 61, c, 9)
    _rect(a, [79, c - 12, 86, c + 12], "haft", 1), _line(a, [(79, c - 12), (79, c + 12)], "haft", 0)
    lash(a, 78, 88, c, 4)
    _bar(a, 89, 105, c, 1, "haft"), _rect(a, [106, c - 3, 110, c + 3], "haft", 1)


def great_bronze(a):    # a huge cleaving leaf, its weight toward the point
    c = a.h // 2
    blade(a, c, "brz", [(2, 0), (10, 7), (24, 12), (40, 9), (58, 5), (72, 6), (78, 7)])
    _line(a, [(5, c - 1), (76, c - 1)], "brz", 0), _line(a, [(5, c), (76, c)], "brz", 2), _line(a, [(5, c + 1), (76, c + 1)], "brz", 2)
    for x in (20, 30):
        disc(a, x, c - 5, 1.8, "brz", 2), disc(a, x, c + 5, 1.8, "brz", 2)
    _poly(a, [(76, c - 7), (82, c - 13), (88, c - 13), (88, c + 13), (82, c + 13), (76, c + 7), (83, c + 5), (83, c - 5)], "brz", 2)
    _line(a, [(82, c - 13), (88, c - 13)], "brz", 0)
    dots(a, "brz", 0, (85, c - 9), (85, c), (85, c + 9))
    _bound(a, 89, 105, c, 1, "leather")
    disc(a, 110, c, 5, "brz", 2), disc(a, 110, c, 3, "brz", 1), dots(a, "brz", 0, (109, c - 1))
    dots(a, "verd", 1, (27, c + 9), (28, c + 9), (29, c + 8), (64, c + 3), (86, c + 8), (86, c + 9), (44, c - 6))


def great_steel(a):     # a two-hander with parrying hooks and a long straight cross with rings
    c = a.h // 2
    blade(a, c, "stl", [(1, 0), (14, 6), (64, 6)])
    _line(a, [(14, c), (58, c)], "stl", 3), _line(a, [(14, c - 1), (58, c - 1)], "stl", 2)
    _rect(a, [65, c - 3, 80, c + 3], "stl", 2), _line(a, [(65, c - 3), (80, c - 3)], "stl", 1)
    for s in (-1, 1):
        _poly(a, [(68, c + 3 * s), (64, c + 10 * s), (68, c + 9 * s), (74, c + 3 * s)], "stl", 0 if s < 0 else 2)
    _rect(a, [82, c - 14, 84, c + 14], "stl", 1), _line(a, [(82, c - 14), (82, c + 14)], "stl", 0)
    for s in (-1, 1):
        disc(a, 83, c + 15 * s, 2.8, "stl", 1), disc(a, 83, c + 15 * s, 1, "stl", 3)
    _rect(a, [81, c - 3, 87, c + 3], "stl", 1)
    _bound(a, 88, 105, c, 1, "leather")
    disc(a, 109, c, 3.6, "stl", 1), disc(a, 109, c, 1.4, "stl", 2), dots(a, "stl", 0, (108, c - 2))


def great_gold(a):      # a broad sunburst sword: a fork-tipped blade and a sun for a guard
    c = a.h // 2
    _poly(a, [(2, c - 9), (12, c - 7), (70, c - 6), (78, c - 8), (78, c + 8), (70, c + 6), (12, c + 7), (2, c + 9), (9, c)], "gld", 1)
    _line(a, [(2, c - 9), (12, c - 7), (70, c - 6), (78, c - 8)], "gld", 0), _line(a, [(2, c + 9), (12, c + 7), (70, c + 6), (78, c + 8)], "gld", 2)
    _line(a, [(14, c), (68, c)], "gld", 3)
    for x in (22, 34, 46, 58):
        _poly(a, [(x - 3, c), (x, c - 3), (x + 3, c), (x, c + 3)], "gld", 3)
        dots(a, "ruby", 1, (x, c)), dots(a, "gld", 0, (x, c - 1))
    for dx, dy in ((0, -16), (0, 16), (-10, -12), (10, -12), (-10, 12), (10, 12)):
        _poly(a, [(82 + dx, c + dy), (82 - 3, c), (82 + 3, c)] if abs(dx) else [(82, c + dy), (79, c), (85, c)], "gld", 0 if dy < 0 else 2)
    disc(a, 82, c, 8, "gld", 1), disc(a, 82, c, 4.5, "gld", 2), disc(a, 82, c, 3, "ruby", 1), dots(a, "ruby", 0, (81, c - 1), (81, c - 2))
    _bound(a, 89, 105, c, 1, "ruby")
    disc(a, 109, c, 3.6, "gld", 1), dots(a, "ruby", 1, (109, c), (110, c))


def great_gem(a):
    c = a.h // 2
    crystal_blade(a, c, [(1, 0), (14, 10), (24, 6), (36, 11), (47, 6), (59, 12), (70, 6), (78, 6)])
    claws(a, 82, c, 15, 10)
    _rect(a, [85, c - 3, 88, c + 3], "silver", 2)
    _bound(a, 89, 105, c, 1, "indigo")
    _poly(a, [(106, c - 3), (109, c - 5), (114, c), (109, c + 5), (106, c + 3)], "crystal", 1), dots(a, "crystal", 0, (109, c - 4), (110, c - 3), (109, c - 2))


# type -> drawing per material, canvas, where her near fist closes, great = the great size class
TYPES = {
    "dagger": ({"wood": dag_wood, "bronze": dag_bronze, "steel": dag_steel, "gold": dag_gold, "gem": dag_gem},
        (42, 23), (30, 11), False),
    "sword": ({"wood": sword_wood, "bronze": sword_bronze, "steel": sword_steel, "gold": sword_gold, "gem": sword_gem},
        (58, 27), (46, 13), False),
    "axe": ({"wood": axe_wood, "bronze": axe_bronze, "steel": axe_steel, "gold": axe_gold, "gem": axe_gem},
        (53, 37), (41, 18), False),
    "mace": ({"wood": mace_wood, "bronze": mace_bronze, "steel": mace_steel, "gold": mace_gold, "gem": mace_gem},
        (51, 27), (39, 13), False),
    "longsword": ({"wood": long_wood, "bronze": long_bronze, "steel": long_steel, "gold": long_gold, "gem": long_gem},
        (84, 29), (62, 14), False),
    "spear": ({"wood": spear_wood, "bronze": spear_bronze, "steel": spear_steel, "gold": spear_gold, "gem": spear_gem},
        (100, 27), (64, 13), False),
    "greatsword": ({"wood": great_wood, "bronze": great_bronze, "steel": great_steel, "gold": great_gold, "gem": great_gem},
        (116, 39), (91, 19), True),
    "hammer": ({"wood": ham_wood, "bronze": ham_bronze, "steel": ham_steel, "gold": ham_gold, "gem": ham_gem},
        (91, 37), (74, 18), True),
}

WEAPONS = [(f"w_{m}_{t}", f"{m} {t}", fns[m], size, grip, 35) for t, (fns, size, grip, _) in TYPES.items() for m in MATERIALS]
GREAT = {f"w_{m}_{t}" for t, spec in TYPES.items() if spec[3] for m in MATERIALS}
IDS = {w[0] for w in WEAPONS}


def type_of(weapon):
    """The type of a basic weapon ("dagger", "sword", ... "hammer"), or None for any other."""
    return weapon.rsplit("_", 1)[1] if weapon in IDS else None
