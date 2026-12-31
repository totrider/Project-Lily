"""Fat-jawed fish and the treasure chests that come up on her fishing line (assets/data/fishing.json "chests").
Originals that nod to a pirate game: big heads, heavy jaws, ragged fins in a colour that clashes with the body.
Usage: python -I lily_pirate_sea.py <out_dir>   -> pirate_fish.png, pirate_chests.png (review sheets)
The game's pictures are written by lily_waters.py: fish_<id>_00, find_seachest_<id>[_open|_on]_00 (a chest's pictures all have one size).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_finds as lf
from lily_fishing import col, dots
from lily_pixels import MAT, Canvas, ell, line, poly, rect, rgb
from lily_round import form

MAT.update({
    "p_copper": ("ffb07c", "dc6c3c", "9c3c24", "3c140c"), "p_copfin": ("ff9c90", "d84c48", "982c34", "3c0c14"),
    "p_gold": ("ffe08c", "e0a038", "a4681c", "4a2a08"),
    "p_lime": ("d4f460", "88c42c", "4c841c", "1c3808"), "p_limedark": ("70b030", "3c8020", "285c18", "1c3808"), "p_limefin": ("ffc49c", "f08850", "b45430", "501c0c"),
    "p_storm": ("b4c4e4", "6c80b0", "44547c", "182038"), "p_stormfin": ("e8a4d4", "b060a0", "743c74", "2c1434"),
    "p_goggle": ("8490ac", "505a78", "343c54", "10141f"), "p_gogred": ("ff9088", "dc4048", "982838", "3c0c18"),
    "p_iron": ("8c94a4", "545c6c", "343a48", "101218"), "p_ironfin": ("ffa0a8", "e45468", "a02c48", "440c20"), "p_bone": ("fffaea", "e8dcc0", "b8a484", "54442c"),
    "p_puddle": ("a4b4f8", "6470d0", "404894", "181c48"), "p_pudfin": ("ffd890", "dc9c4c", "a06830", "442810"), "p_pale": ("f4f6ff", "ccd4f0", "98a4d0", "404878"),
    "p_moss": ("acb85c", "748038", "4c5424", "20240c"), "p_mossspot": ("e09048", "b0602c", "7c3c1c", "20240c"), "p_mossfin": ("ff8c68", "dc4030", "982420", "3c0c0c"),
    "p_teal": ("7ce4c0", "2ca088", "1c6c64", "082c2c"), "p_tealfin": ("50b0a0", "24746c", "184c4c", "082c2c"),
    "p_violet": ("d08cf0", "8c44b8", "5c2884", "240c3c"), "p_violfin": ("ff8c5c", "c84834", "802428", "300c14"), "p_lamp": ("ffe0f4", "ff80c8", "d84098", "641444"),
    "p_red": ("ff8878", "e03440", "a01c38", "400818"), "p_blue": ("88a4ff", "4458e0", "2c38a0", "10144c"),
    # the chests
    "c_drift": ("d8c0a0", "ac8c6c", "7c6048", "342418"), "c_wood": ("c88c58", "985c34", "683c20", "2c160a"), "c_wet": ("8ca484", "5c745c", "3c5044", "141f1c"),
    "c_char": ("5c5058", "383038", "241e26", "0a080c"), "c_dark": ("584860", "34283c", "221a2a", "0c0810"), "c_red": ("d8785c", "a04838", "6c2c28", "2c100e"),
    "c_iron": ("b8bcc8", "7c8290", "50566a", "1c202c"), "c_rust": ("d89468", "a05c3c", "6c3c2c", "2c1610"), "c_gold": ("fff0a0", "f0bc38", "b07c18", "4c3004"),
    "c_coral": ("b0fff0", "50d0c0", "2c9498", "0c4450"), "c_corblue": ("a0c8ff", "4c80e8", "2c4ca8", "101c54"), "c_corpink": ("ffc0d0", "f0708c", "b04068", "501430"),
    "c_glow": ("fffbc0", "ffb030", "f06018", "8c2408"), "c_ghost": ("e8fff8", "90f0d8", "54b8ac", "1c6c70"), "c_face": ("9cb8c4", "647e90", "40566a", "18242f"),
    "c_tear": ("f0fcff", "98dcff", "4ca4e8", "1c5490"), "c_weed": ("98d868", "509c3c", "306c30", "103014"), "c_ruby": ("ffb0b0", "f03048", "a81430", "480414"),
    "c_foam": ("ffffff", "fff4d4", "e4cc9c", "7c5c2c"),
})
OX, OY = 6, 16                                     # everything is drawn this far in and cut to size afterwards


def fin(cv, pts, mat, rays=(), clip=None):
    """A ragged fin with its rays."""
    m = poly(*pts)
    cv.paint(m, mat, clip=clip)
    for a, b in rays:
        r = line([a, b]) & m
        cv.px[r] = col(mat, 2)


def eyeball(cv, x, y, r=1, iris="bobwhite"):
    """A small round eye with a glint; r 1 = 3 px, 2 = 5 px and so on."""
    dark = (18, 14, 24, 255)
    m = rect(x - r, y - r, x + r, y + r)
    if r > 1:
        for cx in (x - r, x + r):
            for cy in (y - r, y + r):
                m = m & ~rect(cx, cy, cx, cy)
        cv.paint(m, iris, shade=False)
        cv.px[rect(x - 1, y - 1, x + 1, y + 1)] = dark
        cv.px[y - 1, x - 1] = (255, 255, 255, 255)
    else:
        cv.px[m] = col(iris, 1)
        cv.px[rect(x - 1, y, x, y + 1)] = dark
        cv.px[y, x - 1] = (255, 255, 255, 255) if iris == "bobwhite" else dark


def on(cv, body, m, mat, tone=1):
    """A marking on the body that keeps the light: one tone of its own, a shade darker where the body is."""
    m = m & body
    dark = m & (cv.px[..., 0].astype(int) == rgb(MAT[body_mat[0]][2])[0])
    cv.px[m] = col(mat, tone)
    cv.px[dark] = col(mat, min(2, tone + 1))


body_mat = [""]


def body(cv, curves, mat):
    body_mat[0] = mat
    return form(cv, curves, mat)


# ---- the fish, all facing left -----------------------------------------------------------------------------------------------------
def copperbeard(cv):                              # long, a flat sullen snout and a beard of barbels
    fin(cv, [(33, 15), (42, 8), (40, 14), (43, 16), (40, 18), (42, 24), (33, 19)], "p_copfin", [((34, 16), (41, 10)), ((34, 18), (41, 22))])
    fin(cv, [(19, 11), (23, 5), (26, 8), (29, 6), (32, 13)], "p_copfin", [((21, 11), (23, 6)), ((26, 12), (28, 7))])
    b = body(cv, [(11, 16, 4.6), (18, 16, 6), (27, 16.5, 4.6), (35, 17, 2)], "p_copper")
    j = form(cv, [(7.5, 18.5, 2), (13, 19.5, 2.8), (17, 20.5, 1.4)], "p_gold", seam="p_copper")
    cv.px[line([(6, 17), (10, 17), (15, 16), (16, 14)])] = col("p_copper", 3)
    for x, n in ((8, 5), (11, 6), (14, 5), (17, 3)):
        cv.px[line([(x, 22), (x + 1, 22 + n - 2), (x, 21 + n)])] = col("p_gold", 1)
        cv.px[21 + n, x] = col("p_gold", 2)
    for x in (22, 26, 30):
        on(cv, b, line([(x, 12), (x + 1, 15), (x, 18)], 2), "p_copfin", 2)
    fin(cv, [(18, 18), (25, 17), (28, 21), (24, 21), (23, 24), (20, 22)], "p_copfin", [((19, 19), (26, 20)), ((20, 20), (23, 23))])
    eyeball(cv, 14, 13)


def chevron(cv):                                  # a tall green disc, dark arrows down its side, streamers on fins and tail
    fin(cv, [(28, 16), (38, 7), (35, 14), (37, 18), (35, 21), (39, 29), (28, 21)], "p_limefin", [((29, 17), (36, 10)), ((29, 20), (36, 26))])
    fin(cv, [(14, 9), (20, 5), (30, 4), (37, 2), (31, 8), (28, 13)], "p_limefin", [((18, 9), (24, 5)), ((23, 10), (31, 5))])
    fin(cv, [(16, 27), (22, 31), (33, 33), (28, 28), (27, 23)], "p_limefin", [((19, 27), (26, 31))])
    b = body(cv, [(10, 18, 4), (16, 18, 8.4), (22, 18.5, 8), (30, 18.5, 2.6)], "p_lime")
    for x in (17, 22, 27):
        on(cv, b, line([(x + 4, 8), (x, 18), (x + 4, 29)], 3) & ~rect(0, 0, 13, 40), "p_limedark", 1)
    form(cv, [(6.5, 18, 1.6), (9, 20.5, 2)], "p_lime", seam="p_lime")
    cv.px[line([(5, 19), (8, 19), (11, 21)])] = col("p_lime", 3)
    fin(cv, [(18, 19), (24, 18), (27, 23), (23, 23), (21, 25)], "p_limefin", [((19, 20), (25, 22))])
    eyeball(cv, 12, 15, 2)


def squall(cv):                                   # a sword of a nose, a sail like a storm cloud, a red eye
    fin(cv, [(37, 17), (45, 7), (43, 16), (45, 27), (37, 20)], "p_storm", [((38, 18), (44, 10)), ((38, 19), (44, 25))])
    fin(cv, [(20, 13), (19, 5), (22, 7), (24, 2), (27, 6), (30, 4), (32, 8), (35, 8), (36, 15)], "p_stormfin", [((22, 12), (22, 7)), ((26, 13), (25, 4)), ((30, 13), (30, 6)), ((33, 14), (33, 9))])
    b = body(cv, [(17, 17, 3.4), (23, 17.5, 5.2), (31, 18, 3.8), (39, 18.5, 1.4)], "p_storm")
    form(cv, [(1, 15.5, 0.5), (8, 16, 1), (15, 16.5, 2)], "p_storm", seam="p_storm")
    form(cv, [(11, 19.5, 0.7), (16, 20, 1.6), (22, 21, 1.6)], "p_pale", outline=False)
    cv.px[line([(10, 18), (17, 19)])] = col("p_storm", 3)
    on(cv, b, line([(19, 15), (24, 14), (30, 16), (37, 17)], 1), "c_ghost", 1)
    fin(cv, [(20, 21), (25, 20), (24, 28), (21, 25)], "p_stormfin", [((22, 21), (24, 26))])
    eyeball(cv, 17, 15, 1, "p_red")


def goggler(cv):                                  # mostly eye; thorns along its back, a red belly
    fin(cv, [(28, 14), (36, 8), (34, 14), (37, 20), (28, 19)], "p_goggle", [((29, 15), (35, 10)), ((29, 17), (35, 18))])
    for x, y, dx, dy in ((14, 7, -1, -4), (19, 7, 1, -4), (23, 9, 2, -4), (27, 12, 3, -3), (13, 26, -1, 3), (18, 27, 0, 3), (23, 24, 2, 3)):
        fin(cv, [(x - 1, y + (1 if dy < 0 else -1)), (x + dx, y + dy), (x + 2, y + (1 if dy < 0 else -1))], "p_goggle")
    b = body(cv, [(12, 17, 6.4), (17, 17, 9), (23, 17, 6), (30, 16.5, 2.2)], "p_goggle")
    on(cv, b, poly((4, 21), (12, 21), (20, 23), (29, 19), (27, 28), (6, 28)), "p_gogred", 1)
    form(cv, [(6.5, 22, 1.8), (10.5, 23.5, 1.8)], "p_gogred", seam="p_gogred")
    cv.px[line([(5, 21), (9, 22), (12, 22)])] = col("p_gogred", 3)
    cv.paint(ell(8, 9, 18, 19), "p_bone")
    cv.px[ell(9, 10, 16, 18)] = (24, 26, 44, 255)
    cv.px[ell(10, 15, 14, 17)] = col("p_puddle", 2)
    cv.px[rect(10, 11, 12, 13)] = (255, 255, 255, 255)
    cv.px[15, 15] = (255, 255, 255, 255)
    fin(cv, [(20, 17), (26, 14), (27, 19), (22, 21)], "p_gogred", [((21, 18), (26, 16))])


def ironjaw(cv):                                  # black as cooled lava, a pink crest, a bone jaw it could crack stones with
    fin(cv, [(28, 17), (36, 10), (35, 16), (38, 19), (35, 22), (36, 28), (28, 22)], "p_ironfin", [((29, 18), (35, 13)), ((29, 21), (35, 25))])
    fin(cv, [(11, 11), (10, 5), (14, 6), (16, 1), (20, 4), (24, 2), (25, 7), (30, 7), (29, 14)], "p_ironfin", [((13, 10), (12, 6)), ((17, 9), (17, 3)), ((22, 10), (23, 4)), ((26, 12), (28, 8))])
    b = body(cv, [(12, 17, 6), (17, 18, 9), (23, 19, 6.6), (30, 19.5, 2.6)], "p_iron")
    for x in (20, 24, 28):
        on(cv, b, line([(x, 10), (x + 1, 15), (x - 1, 19)], 1), "p_iron", 3)
    jaw = poly((3, 14), (6, 19), (13, 20), (18, 24), (15, 28), (8, 28), (3, 24), (2, 19))
    cv.paint(jaw, "p_bone")
    for x in (6, 9, 12):
        cv.paint(poly((x, 20), (x + 1, 16), (x + 2, 20)), "p_bone", shade=False)
    cv.px[line([(6, 25), (9, 23)])] = col("p_bone", 2)
    cv.px[line([(12, 26), (14, 24)])] = col("p_bone", 2)
    fin(cv, [(21, 20), (28, 18), (30, 23), (26, 24), (23, 26)], "p_ironfin", [((22, 21), (28, 20)), ((23, 23), (27, 23))])
    fin(cv, [(17, 27), (22, 25), (22, 31)], "p_ironfin")
    eyeball(cv, 12, 13, 1, "c_glow")


def puddlebelly(cv):                              # a blue purse of a fish, a chin like a shelf, freckled back
    fin(cv, [(28, 13), (35, 5), (38, 9), (36, 14), (39, 18), (35, 21), (28, 17)], "p_pudfin", [((29, 14), (35, 8)), ((29, 16), (36, 18))])
    fin(cv, [(18, 8), (23, 4), (28, 7), (28, 12)], "p_pudfin", [((21, 9), (23, 5)), ((25, 10), (26, 7))])
    b = body(cv, [(11, 14, 5), (16, 17, 8.6), (22, 15, 6), (30, 14.5, 2.2)], "p_puddle")
    on(cv, b, ell(6, 18, 24, 30), "p_pale", 1)
    form(cv, [(5, 14, 2), (8, 17.5, 2.6), (13, 20, 1.6)], "p_puddle", seam="p_puddle")
    cv.px[line([(4, 12), (7, 14), (11, 17)])] = col("p_puddle", 3)
    for x, y in ((18, 9), (21, 11), (24, 10), (19, 12), (26, 12), (22, 14), (28, 14)):
        dots(cv, [(x, y)], "p_pudfin", 0)
    fin(cv, [(18, 16), (24, 14), (26, 19), (21, 20)], "p_pudfin", [((19, 17), (25, 17))])
    fin(cv, [(17, 25), (22, 23), (21, 28)], "p_pudfin")
    eyeball(cv, 12, 11, 2)


def mossbeard(cv):                                # a bog grandfather: two long whiskers, orange rust on green, red fins
    fin(cv, [(31, 16), (40, 9), (39, 16), (41, 24), (31, 21)], "p_mossfin", [((32, 17), (39, 12)), ((32, 19), (39, 21))])
    fin(cv, [(13, 10), (15, 6), (18, 8), (21, 5), (24, 8), (28, 7), (32, 14)], "p_mossfin", [((16, 10), (16, 7)), ((21, 10), (22, 7)), ((26, 12), (27, 8))])
    b = body(cv, [(10, 15, 5), (17, 17, 7.6), (25, 18, 6), (34, 18.5, 2.2)], "p_moss")
    for x, y, r in ((18, 12, 1), (23, 14, 1), (28, 15, 1), (21, 17, 0), (26, 19, 1), (31, 18, 0), (14, 11, 0)):
        on(cv, b, ell(x - r, y - r, x + r + 1, y + r), "p_mossspot", 1)
    form(cv, [(5, 16, 2.4), (10, 20, 3), (16, 22, 1.8)], "p_moss", seam="p_moss", hi=0.2)
    cv.px[line([(3, 14), (8, 17), (14, 19)])] = col("p_moss", 3)
    for path in ([(5, 19), (3, 24), (5, 29), (4, 31)], [(11, 22), (11, 27), (14, 31)]):
        cv.paint(line(path, 2), "p_mossspot", shade=False)
    fin(cv, [(18, 19), (26, 16), (29, 23), (24, 23), (21, 26)], "p_mossfin", [((19, 20), (27, 19)), ((20, 22), (25, 22))])
    eyeball(cv, 12, 11)


def tusker(cv):                                   # a teal brawler: spines raised, tusks from the lower jaw, a scar
    fin(cv, [(29, 15), (38, 8), (36, 15), (39, 22), (29, 19)], "p_teal", [((30, 16), (37, 11)), ((30, 18), (37, 19))])
    for x, t in ((13, 4), (17, 1), (21, 2), (25, 5)):
        fin(cv, [(x, 11), (x + 3, t), (x + 5, 11)], "p_tealfin", [((x + 2, 10), (x + 3, t + 1))])
    b = body(cv, [(10, 17, 5), (17, 16.5, 7.4), (24, 17, 5.4), (32, 17, 2)], "p_teal")
    on(cv, b, poly((3, 19), (14, 19), (30, 18), (26, 26), (6, 26)), "p_bone", 1)
    form(cv, [(5.5, 20, 2), (10, 22, 2.6), (15, 22.5, 1.6)], "p_bone", seam="p_bone")
    cv.px[line([(4, 18), (9, 19), (15, 20)])] = col("p_teal", 3)
    cv.paint(poly((4, 19), (1, 15), (2, 11), (4, 14), (7, 19)), "p_bone")
    cv.paint(poly((10, 20), (9, 16), (11, 13), (13, 20)), "p_bone")
    cv.px[line([(17, 11), (21, 15)])] = col("p_teal", 0)
    cv.px[line([(18, 14), (20, 12)])] = col("p_teal", 0)
    fin(cv, [(19, 18), (26, 17), (27, 23), (22, 22)], "p_tealfin", [((20, 19), (26, 20))])
    eyeball(cv, 13, 13)
    cv.px[line([(10, 11), (14, 11)])] = col("p_teal", 3)


def wrecklamp(cv):                                # a purple cellar with teeth, a pink lamp it holds out over the edge
    fin(cv, [(28, 17), (35, 9), (36, 14), (40, 15), (37, 19), (39, 25), (28, 22)], "p_violfin", [((29, 18), (35, 12)), ((29, 20), (37, 20))])
    fin(cv, [(18, 10), (21, 4), (24, 8), (28, 5), (29, 10), (33, 11), (28, 17)], "p_violfin", [((20, 10), (22, 6)), ((25, 11), (27, 7))])
    b = body(cv, [(13, 19, 7), (18, 19, 9), (24, 19.5, 6.6), (30, 19.5, 2.6)], "p_violet")
    for x, y in ((20, 13), (24, 15), (22, 18), (27, 18), (25, 22), (17, 12)):
        on(cv, b, ell(x, y, x + 2, y + 1), "p_violet", 2)
    mouth = poly((3, 15), (10, 15), (18, 20), (15, 25), (5, 24))
    cv.px[mouth] = (28, 10, 34, 255)
    form(cv, [(3.5, 21, 2), (8, 25, 3), (15, 26, 2.6), (19, 23.5, 1.2)], "p_violet", seam="p_violet", hi=0.2)
    for x, y, n in ((3, 20, 5), (6, 22, 5), (10, 23, 5), (14, 23, 4)):
        cv.px[rect(x, y - n, x, y) | rect(x, y - 1, x + 1, y)] = col("p_bone", 0)
    for x, y in ((8, 17), (12, 18)):
        cv.px[rect(x, y, x, y + 2) | rect(x, y, x + 1, y)] = col("p_bone", 1)
    cv.paint(line([(14, 11), (12, 5), (7, 2), (3, 4), (2, 7)], 1), "p_violet")
    cv.paint(ell(0, 7, 4, 11), "p_lamp")
    cv.px[8, 1] = (255, 255, 255, 255)
    fin(cv, [(21, 21), (27, 20), (28, 26), (24, 25)], "p_violfin", [((22, 22), (27, 23))])
    eyeball(cv, 13, 14, 2, "p_lamp")


def splashjack(cv):                               # everybody's fish: red with blue slashes, thick lips, a grumpy pout
    fin(cv, [(31, 14), (39, 8), (38, 14), (40, 21), (31, 18)], "p_blue", [((32, 15), (38, 11)), ((32, 17), (38, 19))])
    fin(cv, [(14, 10), (17, 5), (20, 8), (23, 5), (26, 8), (30, 7), (32, 13)], "p_blue", [((17, 9), (18, 6)), ((22, 10), (23, 7)), ((27, 11), (29, 8))])
    b = body(cv, [(10, 16, 3.6), (17, 15.5, 6), (25, 15.5, 5), (34, 16, 2)], "p_red")
    for x in (19, 24, 29):
        on(cv, b, line([(x + 2, 10), (x, 15)], 2), "p_blue", 1)
    on(cv, b, line([(12, 12), (15, 11)], 1), "p_blue", 1)
    form(cv, [(5.5, 16, 1.6), (9, 16.5, 1.4)], "p_red", seam="p_red", hi=0)
    form(cv, [(5, 19, 1.6), (9.5, 19.8, 1.8)], "p_red", seam="p_red", hi=0)
    cv.px[line([(4, 18), (9, 18), (12, 20)])] = col("p_red", 3)
    fin(cv, [(18, 17), (25, 14), (27, 19), (23, 20), (20, 22)], "p_blue", [((19, 18), (26, 17)), ((20, 19), (24, 19))])
    fin(cv, [(15, 21), (20, 20), (19, 25)], "p_blue")
    eyeball(cv, 13, 13)


FISH = [("copperbeard", copperbeard, "river"), ("lime chevron", chevron, "jungle lagoon"), ("squall marlin", squall, "ocean"), ("goggler", goggler, "oasis"),
        ("ironjaw", ironjaw, "lava"), ("puddlebelly", puddlebelly, "lake"), ("mossbeard", mossbeard, "swamp"), ("tusker", tusker, "wreck"),
        ("wrecklamp", wrecklamp, "wreck"), ("splashjack", splashjack, "wreck, ocean")]


# ---- the chests, seen from the front; the lid is a barrel top -----------------------------------------------------------------------
def planks(cv, m, mat, ys, grain=()):
    cv.paint(m, mat)
    for y in ys:
        cv.px[m & rect(0, y, 63, y)] = col(mat, 2)
        cv.px[m & rect(0, y + 1, 63, y + 1)] = col(mat, 0)
    for x, y, n in grain:
        cv.px[m & line([(x, y), (x + n, y)])] = col(mat, 2)


LID = poly((4, 14), (4, 9), (7, 5), (11, 3), (29, 3), (33, 5), (36, 9), (36, 14))
BOX = rect(5, 16, 35, 28)
GRAIN = ((8, 18, 5), (22, 19, 6), (12, 23, 4), (27, 24, 5), (9, 27, 5), (14, 6, 5), (24, 8, 5), (9, 11, 4))


def shell(cv, mat, grain=GRAIN):
    planks(cv, BOX, mat, (20, 24), grain)
    planks(cv, LID, mat, (7, 11), grain)


def strap(cv, x, mat, w=3, top=3, bottom=28, bolts=True):
    cv.paint((rect(x, top, x + w - 1, 14) | rect(x, 16, x + w - 1, bottom)), mat, rim=1)
    if bolts:
        for y in (6, 12, 18, 26):
            if top <= y <= bottom:
                cv.px[y, x + w // 2] = col(mat, 0)


def lock(cv, mat, x=17, y=12):
    cv.paint(rect(x, y, x + 6, y + 7), mat, rim=1)
    cv.px[rect(x + 3, y + 3, x + 3, y + 5) | rect(x + 2, y + 3, x + 4, y + 3)] = (16, 12, 20, 255)


def rim(cv, mat):
    cv.paint(rect(3, 13, 37, 15), mat, rim=1)


def castaway(cv, on_=False):                      # driftwood: bent bands, a plank gone, tied shut with rope
    shell(cv, "c_drift")
    cv.px[rect(24, 21, 29, 23)] = (24, 16, 14, 255)
    cv.paint(poly((23, 20), (27, 20), (24, 22)), "c_drift", outline=False)
    strap(cv, 8, "c_rust", bottom=21)
    cv.paint(poly((8, 22), (11, 22), (14, 26), (12, 27)), "c_rust", rim=1)
    strap(cv, 30, "c_rust", top=8)
    for d in (0, 3):
        cv.paint(line([(3, 12 + d), (12, 14 + d), (20, 15 + d), (29, 14 + d), (37, 12 + d)], 2), "twine_", rim=1)
    cv.paint(ell(17, 13, 22, 19), "twine_")
    cv.paint(line([(19, 19), (17, 24)], 2) | line([(21, 19), (23, 23)], 2), "twine_", rim=1)


def barnacled(cv, on_=False):                     # up from a wreck: green wood, weed, barnacles, a crab looking out of the keyhole's place
    shell(cv, "c_wet")
    rim(cv, "c_iron")
    strap(cv, 9, "c_iron"), strap(cv, 29, "c_iron")
    lock(cv, "c_iron")
    for x, y, r in ((6, 8, 2), (10, 5, 2), (7, 12, 1), (33, 24, 2), (30, 27, 2), (35, 27, 1), (26, 26, 1), (14, 4, 1)):
        cv.paint(ell(x - r, y - r, x + r, y + r), "p_bone")
        cv.px[rect(x - (r > 1), y, x, y)] = (40, 34, 40, 255)
    for path in ([(25, 3), (24, 8), (26, 13), (24, 18), (25, 22)], [(29, 3), (31, 8), (29, 12), (30, 17)], [(21, 3), (21, 7), (20, 10)]):
        cv.paint(line(path, 2), "c_weed", rim=1)
    cv.paint(ell(11, 25, 17, 29), "p_red")
    cv.paint(ell(8, 24, 10, 27) | ell(18, 24, 20, 27), "p_red")
    for x in (12, 15):
        cv.px[rect(x, 23, x + 1, 24)] = (255, 255, 255, 255)
        cv.px[24, x] = (18, 14, 24, 255)


def coral(cv, on_=False):                         # no wood left: coral has taken the whole shape, branches and tubes on top
    for path, m in (([(9, 8), (7, 3), (4, 1)], "c_corpink"), ([(8, 5), (10, 0)], "c_corpink"), ([(30, 6), (31, 0)], "c_corblue"), ([(33, 7), (36, 2)], "c_corblue")):
        cv.paint(line(path, 3), m, rim=1)
    cv.paint(LID | rect(5, 13, 35, 17), "c_coral")
    cv.paint(BOX, "c_coral")
    for path in ([(6, 11), (12, 8), (18, 11), (25, 8), (34, 11)], [(7, 19), (13, 22), (20, 20), (27, 22), (34, 20)], [(7, 25), (14, 27), (22, 25), (33, 27)], [(10, 6), (18, 5), (26, 5)]):
        cv.px[line(path)] = col("c_coral", 2)
        cv.px[np.roll(line(path), 1, 0)] = col("c_coral", 0)
    cv.px[rect(5, 15, 35, 15)] = col("c_coral", 3)
    cv.paint(poly((20, 11), (25, 16), (20, 21), (15, 16)), "c_corblue")
    cv.paint(poly((20, 14), (22, 16), (20, 18), (18, 16)), "c_coral", outline=False)
    for x, y in ((30, 1), (36, 2)):
        cv.px[y, x:x + 2] = (16, 24, 60, 255)
    cv.paint(ell(6, 24, 12, 30), "c_corpink")
    cv.px[line([(7, 27), (9, 26), (11, 27)])] = col("c_corpink", 2)
    cv.px[line([(9, 25), (9, 29)])] = col("c_corpink", 2)
    cv.paint(line([(32, 29), (31, 24), (28, 22)], 2) | line([(31, 25), (34, 22)], 2), "c_corblue", rim=1)


def ashen(cv, on_=False):                         # pulled out of a volcano: charcoal, and it still burns in the cracks
    shell(cv, "c_char", ())
    cracks = ([(6, 10), (10, 8), (13, 10), (17, 7), (20, 9)], [(24, 5), (27, 8), (32, 7), (35, 11)], [(6, 19), (11, 22), (10, 26)], [(13, 18), (18, 22), (24, 21), (28, 25), (34, 23)], [(18, 22), (17, 27)], [(28, 25), (27, 28)])
    for path in cracks:
        cv.px[line(path, 2) & (LID | BOX)] = col("c_glow", 2)
        cv.px[line(path) & (LID | BOX)] = col("c_glow", 1)
    for x, y in ((10, 8), (27, 8), (18, 22), (28, 25), (24, 21), (11, 22)):
        cv.px[y, x] = col("c_glow", 0)
    rim(cv, "c_iron")
    strap(cv, 7, "c_iron"), strap(cv, 31, "c_iron")
    lock(cv, "c_iron")
    cv.px[rect(20, 15, 20, 17) | rect(19, 15, 21, 15)] = col("c_glow", 1)
    for x, y in ((12, 0), (25, 1), (33, 0), (18, -2 + 2)):
        cv.px[y, x] = col("c_glow", 1)


def bones(cv, on_=False):                         # somebody's ribs hold it shut, and his head is the lock
    shell(cv, "c_red")
    cv.paint(line([(3, 3), (37, 3)], 3) | ell(1, 1, 4, 4) | ell(1, 3, 4, 6) | ell(36, 1, 39, 4) | ell(36, 3, 39, 6), "p_bone", rim=1)
    for x, d in ((7, -2), (12, -1), (28, 1), (33, 2)):
        cv.paint(line([(x, 4), (x + d, 10), (x + d, 17), (x + (2 if d < 0 else -2), 24)], 3) , "p_bone", rim=1)
    cv.paint(ell(14, 9, 26, 19) | rect(17, 18, 23, 23), "p_bone")
    cv.px[ell(15, 13, 18, 16) | ell(22, 13, 25, 16)] = (26, 18, 26, 255)
    cv.px[rect(20, 17, 20, 18)] = (26, 18, 26, 255)
    for x in (18, 20, 22):
        cv.px[21:24, x] = col("p_bone", 3)
    cv.px[14, 16] = cv.px[14, 24] = col("c_weed", 0)


def captain(cv, on_=False):                       # black lacquer, gold scrolls, rubies: the one everybody fights over
    shell(cv, "c_dark", ())
    rim(cv, "c_gold")
    cv.paint(rect(5, 27, 35, 29), "c_gold", rim=1)
    for s in (1, -1):
        X = (lambda x: x) if s == 1 else (lambda x: 40 - x)
        cv.paint(line([(X(5), 4), (X(5), 28)], 3), "c_gold", rim=1)
        for path in ([(X(16), 5), (X(12), 6), (X(10), 9), (X(13), 11)], [(X(15), 25), (X(11), 24), (X(9), 20), (X(13), 19)]):
            cv.paint(line(path, 2), "c_gold", rim=1)
        cv.paint(ell(X(5) - 2, 1, X(5) + 2, 5), "c_gold")
        cv.paint(rect(X(10), 21, X(10) + 2, 23) if s == 1 else rect(X(10) - 2, 21, X(10), 23), "c_ruby", rim=1)
    cv.paint(poly((20, 1), (26, 7), (20, 13), (14, 7)), "c_gold")
    cv.paint(poly((20, 3), (24, 7), (20, 11), (16, 7)), "c_ruby")
    cv.px[5, 19] = cv.px[6, 18] = (255, 255, 255, 255)
    lock(cv, "c_gold", 17, 14)


def carved(cv, mat):
    """A cursed chest's front: its lid and body are one big carved face."""
    shell(cv, mat, ())
    rim(cv, "c_iron")
    for x in (4, 34):
        strap(cv, x, "c_iron")


def sorrow(cv, on_=False):                        # it weeps. it does not stop when asked nicely
    carved(cv, "c_face")
    cv.paint(LID & rect(8, 0, 32, 40), "c_face")                                          # a smooth brow, no planks
    dark = (16, 24, 36, 255)
    cv.px[line([(9, 7), (12, 6), (16, 4)], 2) | line([(31, 7), (28, 6), (24, 4)], 2)] = dark       # brows, up in the middle
    for x in (10, 24):                                                                     # wet eyes, looking up at whoever holds it
        cv.px[rect(x, 9, x + 6, 12)] = dark
        cv.px[rect(x + 1, 9, x + 2, 10) | rect(x + 5, 12, x + 5, 12)] = (255, 255, 255, 255)
        cv.px[rect(x + 1, 12, x + 5, 12)] = col("c_tear", 1)
    cv.paint(poly((18, 14), (22, 14), (23, 19), (17, 19)), "c_face", rim=1)
    cv.px[line([(13, 26), (16, 23), (24, 23), (27, 26)], 2)] = (16, 24, 36, 255)
    if on_:
        cv.px[poly((15, 25), (17, 23), (23, 23), (25, 25), (22, 27), (18, 27))] = (16, 24, 36, 255)
        for x in (12, 26):
            cv.paint(line([(x, 13), (x, 20), (x - (1 if x < 20 else -1), 28)], 3), "c_tear", rim=1)
    else:
        cv.paint(ell(12, 14, 14, 17), "c_tear", rim=1)


def rage(cv, on_=False):                          # the longer it is held the hotter it gets
    carved(cv, "c_red" if not on_ else "p_red")
    dark = (30, 8, 14, 255)
    for a, b in (((8, 6), (17, 11)), ((32, 6), (23, 11))):
        cv.paint(line([a, b], 3), "c_iron" if not on_ else "c_char", rim=1)
    for x in (11, 24):
        cv.px[poly((x, 10), (x + 5, 12), (x + 4, 13), (x, 13))] = col("c_glow", 0 if on_ else 1)
    mouth = rect(11, 19, 29, 26)
    cv.paint(mouth, "c_iron" if not on_ else "c_char", rim=1)
    cv.px[rect(12, 20, 28, 25)] = col("c_glow", 1) if on_ else dark
    if on_:
        cv.px[rect(14, 22, 26, 25)] = col("c_glow", 0)
    for x in range(14, 28, 3):
        cv.px[20:26, x] = col("c_iron" if not on_ else "c_char", 2)
    if on_:
        for path in ([(7, 18), (9, 22), (7, 27)], [(33, 18), (31, 23), (33, 27)], [(18, 4), (20, 7), (19, 10)]):
            cv.px[line(path)] = col("c_glow", 1)
        for x, h in ((9, 6), (15, 4), (21, 7), (27, 4), (32, 6)):
            y = 3
            cv.paint(poly((x - 3, y), (x - 1, y - h // 2 + 0), (x + 1, y - h), (x + 2, y - h // 2), (x + 3, y)), "c_glow")


def grog(cv, on_=False):                          # half chest, half barrel; it leans, it leaks, it hums a song
    b = poly((6, 8), (10, 4), (30, 4), (34, 8), (36, 16), (34, 25), (30, 28), (10, 28), (6, 25), (4, 16))
    cv.paint(b, "c_wood")
    for x in (12, 18, 24, 30):
        cv.px[b & line([(x, 4), (x + (1 if x > 20 else -1), 16), (x, 28)])] = col("c_wood", 2)
    for y in (8, 24):
        cv.paint(b & rect(0, y - 1, 63, y + 1), "c_gold", rim=1)
    cv.px[rect(4, 15, 36, 15)] = col("c_wood", 3)
    for x in (12, 24):
        cv.px[line([(x, 13), (x + 2, 12), (x + 4, 13)])] = (30, 14, 8, 255)              # happy shut eyes
        cv.px[line([(x, 14), (x + 2, 13), (x + 4, 14)])] = (30, 14, 8, 255)
        cv.px[rect(x - 1 if x < 20 else x + 2, 17, x + 2 if x < 20 else x + 5, 18)] = col("p_red", 0)
    cv.paint(rect(18, 16, 22, 19), "c_gold", rim=1)                                       # the tap is its nose
    cv.paint(rect(19, 19, 21, 22), "c_gold", rim=1)
    cv.paint(line([(16, 15), (24, 15)], 2), "c_gold", rim=1)
    foam = ell(8, 1, 14, 6) | ell(13, -1 + 1, 20, 5) | ell(19, 1, 26, 6) | ell(25, 0, 31, 6)
    cv.paint(foam, "c_foam")
    cv.paint(line([(9, 5), (8, 11)], 3), "c_foam", rim=1)
    if on_:
        for x, y in ((20, 25), (20, 29)):
            cv.paint(ell(x, y, x + 1, y + 1), "p_gold", rim=1)
        for x, y, r in ((1, 6, 1), (38, 3, 2), (37, 10, 1)):
            cv.paint(ell(x - r, y - r, x + r, y + r), "c_foam")


def ghost(cv, on_=False):                         # it is not really there; chains, a cold light, no floor under it
    m = poly((5, 16), (35, 16), (35, 27), (32, 31), (29, 27), (25, 32), (21, 28), (17, 32), (13, 27), (9, 31), (5, 27))
    cv.paint(m, "c_ghost")
    cv.paint(LID, "c_ghost")
    for y in (8, 20):
        cv.px[(LID | m) & rect(0, y, 63, y)] = col("c_ghost", 2)
    rim(cv, "c_face")
    for x in (9, 29):
        strap(cv, x, "c_face", bottom=26)
    for a, b in (((4, 6), (36, 26)), ((36, 6), (4, 26))):
        for k in range(12):
            x, y = a[0] + (b[0] - a[0]) * k / 11, a[1] + (b[1] - a[1]) * k / 11
            if k % 2 == 0:
                cv.paint(ell(x - 1.5, y - 1.2, x + 1.5, y + 1.2), "c_face", rim=1)
            else:
                cv.px[int(round(y)), int(round(x))] = col("c_face", 0)
    cv.paint(ell(15, 11, 25, 20), "c_face")
    cv.px[ell(17, 14, 19, 16) | ell(21, 14, 23, 16)] = col("c_ghost", 0)
    cv.px[rect(20, 18, 20, 18)] = col("c_ghost", 0)


CHESTS = [("Castaway's box", castaway), ("Barnacled chest", barnacled), ("Coral chest", coral), ("Ashen chest", ashen), ("Bone chest", bones),
          ("Captain's chest", captain), ("Ghost chest", ghost), ("Chest of sorrow", sorrow), ("Chest of rage", rage), ("Tipsy chest", grog)]
MOODY = {"Chest of sorrow": ("quiet", "weeping"), "Chest of rage": ("simmering", "about to go off"), "Tipsy chest": ("sober", "singing")}


def drawn(fn, *args):
    """The picture, cut to what is on it."""
    return trimmed(raw(fn, *args))


def trimmed(*pictures):
    """Cut to what is on any of them, all alike; one picture comes back alone."""
    ys, xs = np.nonzero(np.any([p[..., 3] > 0 for p in pictures], 0))
    out = [p[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy() for p in pictures]
    return out[0] if len(out) == 1 else out


def raw(fn, *args):
    """The whole canvas. Drawn a little inside it, so nothing is lost at the top or left."""
    import lily_pixels as lp
    lid, box = LID, BOX
    keep = {n: getattr(lp, n) for n in ("ell", "poly", "rect", "line")}
    cv = Canvas()
    g = fn.__globals__
    old = {n: g[n] for n in keep}
    g["ell"] = lambda a, b, c, d: keep["ell"](a + OX, b + OY, c + OX, d + OY)
    g["rect"] = lambda a, b, c, d: keep["rect"](a + OX, b + OY, c + OX, d + OY)
    g["poly"] = lambda *p: keep["poly"](*[(x + OX, y + OY) for x, y in p])
    g["line"] = lambda p, *w: keep["line"]([(x + OX, y + OY) for x, y in p], *w)
    old_form, old_dots = g["form"], g["dots"]
    g["form"] = lambda c, curves, *a, **k: old_form(c, [(x + OX, y + OY, r) for x, y, r in curves], *a, **k)
    g["dots"] = lambda c, p, *a: old_dots(c, [(x + OX, y + OY) for x, y in p], *a)
    if fn in dict(CHESTS).values():
        g["LID"], g["BOX"] = (np.roll(m, (OY, OX), (0, 1)) for m in (LID, BOX))
    real = cv.px

    class Shifted:                                 # single pixels are addressed in the drawing's own coordinates
        def _k(self, k):
            if isinstance(k, tuple) and k[0] is not Ellipsis:
                mv = lambda v, o: slice(v.start + o, v.stop + o) if isinstance(v, slice) else v + o
                return (mv(k[0], OY), mv(k[1], OX))
            return k

        def __getitem__(self, k): return real[self._k(k)]
        def __setitem__(self, k, v): real[self._k(k)] = v
        shape = real.shape
    cv.px = Shifted()
    try:
        fn(cv, *args)
    finally:
        g.update(old), g.update(form=old_form, dots=old_dots, LID=lid, BOX=box)
    return real


def opened(px):
    """A chest thrown open: its lid tipped back (seen flatter, higher up), the dark inside, and gold up to the brim."""
    seam = OY + 16                                  # the first row of the box
    lid, out = px[:seam], np.zeros_like(px)
    out[seam:] = px[seam:]
    rows = np.nonzero(lid[..., 3].any(1))[0]
    top, high = rows[0], seam - rows[0]
    flat, gap = max(6, round(high * 0.62)), 7
    for y in range(flat):
        out[seam - gap - flat + y] = lid[top + min(high - 1, int((y + 0.5) * high / flat))]
    x0, x1 = OX + 5, OX + 35
    dark, edge = (22, 14, 22, 255), (52, 34, 40, 255)
    out[seam - gap:seam, x0:x1 + 1] = dark
    out[seam - gap, x0:x1 + 1] = edge
    out[seam - gap:seam, [x0, x1]] = edge
    for x in range(x0 + 1, x1):                     # a heap of coins, a stone or two, higher in the middle
        h = 2.2 + 2.6 * math.sin(math.pi * (x - x0) / (x1 - x0)) + (0.9 if x % 4 < 2 else 0)
        for k in range(int(h)):
            out[seam - 1 - k, x] = col("c_gold", 0 if k == int(h) - 1 and x % 4 == 1 else 1 if (x + k) % 3 else 2)
    for x, y, mat in ((x0 + 9, 5, "c_ruby"), (x0 + 20, 5, "c_corblue"), (x0 + 15, 6, "c_weed")):
        out[seam - y, x:x + 2] = col(mat, 0)
        out[seam - y + 1, x:x + 2] = col(mat, 1)
    out[seam, x0:x1 + 1] = np.where((out[seam, x0:x1 + 1, 3:] > 0), out[seam, x0:x1 + 1], edge)
    return out


def wreck_fillet(cv):                             # a thick dark-red steak with a bite of old rope round it, salt on the skin
    meat = poly((1, 6), (5, 3), (11, 2), (15, 5), (14, 10), (9, 13), (3, 12))
    cv.paint(meat, "p_red")
    for x in (5, 9, 13):
        cv.px[line([(x, 3), (x - 2, 7), (x, 12)]) & meat] = col("p_pale", 1)
    cv.px[line([(2, 13), (8, 14), (14, 11)], 2)] = col("p_violet", 2)
    cv.paint(line([(7, 2), (6, 7), (8, 13)], 2), "twine_", rim=1)
    cv.paint(ell(4, 6, 8, 9), "twine_", rim=1)
    dots(cv, [(12, 4), (3, 9), (11, 8)], "bobwhite", 0)


IDS = {"lime chevron": "lime_chevron", "squall marlin": "squall_marlin"}
CHEST_IDS = {"Castaway's box": "castaway", "Barnacled chest": "barnacled", "Coral chest": "coral", "Ashen chest": "ashen", "Bone chest": "bone",
             "Captain's chest": "captain", "Ghost chest": "ghost", "Chest of sorrow": "sorrow", "Chest of rage": "rage", "Tipsy chest": "tipsy"}


def write_parts(out):
    def save(name, px):
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))
    for name, fn, _ in FISH:
        save(f"fish_{IDS.get(name, name)}_00", drawn(fn))
    for name, fn in CHESTS:
        shut = raw(fn, False)
        states = [("", shut), ("_open", opened(shut))] + ([("_on", raw(fn, True))] if name in MOODY else [])
        for (state, _), px in zip(states, trimmed(*[p for _, p in states])):
            save(f"find_seachest_{CHEST_IDS[name]}{state}_00", px)


BG, INK = "3b4354", (236, 226, 207, 255)


def page(w, h):
    img = np.zeros((h, w, 4), np.uint8)
    img[...] = (*rgb(BG), 255)
    return img


def her(name):
    return np.array(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily", name)).convert("RGBA"))


def fish_sheet(path):
    img, words = page(1660, 900), [(20, 14, "FISH (big), and at the size they have in the game")]
    for i, (name, fn, water) in enumerate(FISH):
        px = drawn(fn)
        print(name, px.shape[1], "x", px.shape[0])
        x, y = 20 + i % 5 * 328, 44 + i // 5 * 290
        lf.over(img, lf.big(px, 7), x, y + (230 - px.shape[0] * 7) // 2)
        words.append((x, y + 246, f"{name}  ({water})"))
    x = 20
    for name, fn, _ in FISH:
        px = lf.big(drawn(fn), 2)
        lf.over(img, px, x, 740 - px.shape[0] // 2 + 60)
        x += px.shape[1] + 26
    lily = lf.big(her("idle_00.png"), 2)
    lf.over(img, lily, 1420, 610)
    done(img, words, path)


def chest_sheet(path):
    img, words = page(1660, 1380), [(20, 14, "CHESTS (big); the last three are cursed, each in two moods"), ]
    cells = [(n, f, False, "") for n, f in CHESTS if n not in MOODY] + [(n, f, s, ": " + MOODY[n][s]) for n, f in CHESTS if n in MOODY for s in (False, True)]
    for i, (name, fn, s, mood) in enumerate(cells):
        px = drawn(fn, s)
        print(name + mood, px.shape[1], "x", px.shape[0])
        x, y = 20 + i % 5 * 328, 44 + i // 5 * 270
        lf.over(img, lf.big(px, 6), x, y + 226 - px.shape[0] * 6)
        words.append((x, y + 236, name + mood))
    for i, (name, fn) in enumerate(CHESTS):
        lf.over(img, lf.big(trimmed(opened(raw(fn, False))), 3), 20 + i * 164, 1230)
    words.append((20, 1212, "OPEN"))
    words.append((20, 850, "IN HER HANDS, at the size in the game"))
    for i, (fn, s) in enumerate(((captain, False), (sorrow, True), (rage, True), (grog, True), (ghost, False), (coral, False))):
        lily, box = lf.big(her("present_00.png"), 2), lf.big(drawn(fn, s), 2)
        x = 20 + i * 265
        lf.over(img, lily, x, 960)
        hands = np.nonzero(lily[..., 3].any(1))[0][0]
        lf.over(img, box, x + (lily.shape[1] - box.shape[1]) // 2, 960 + hands - box.shape[0] + 4)
    done(img, words, path)


def done(img, words, path):
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, y, text in words:
        d.text((x, y), text, fill=INK)
    im.save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    fish_sheet(os.path.join(sys.argv[1], "pirate_fish.png"))
    chest_sheet(os.path.join(sys.argv[1], "pirate_chests.png"))
