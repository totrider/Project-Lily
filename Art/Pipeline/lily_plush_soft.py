"""The older plushies and the cosmonaut bear, 25 x 25, sewn and lit like the salamander, the frog and the turtle (lily_plush_ember.py,
lily_plush_pond.py): chunky forms under one light, button eyes two by three with a glint, a stitched felt belly where there is one.
Here: the animals and soft creatures. The monsters, the dragons, the cube and the turret are in lily_plush_odd.py.
Usage: python -I lily_plush_soft.py <out.png> [find id ...]     (the game's picture above, this one below)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_plush_ember as ember
import lily_plush_pond                                                      # (its ramps)
from lily_relief import Relief, noise, ramp

C = 12                                                                      # the middle column
ramp("p_white", "4a4658", "8c8a9e", "b2b0c2", "d2d0dc", "e8e6ee", "f6f6fa", "ffffff")
ramp("p_ink", "0c0810", "1c0810", "2c1c28", "443440", "5e4e5c", "84748a", "b0a4b4")
ramp("p_bear", "3c2010", "6c4222", "8c5a30", "ac7642", "c8925a", "e0b07c", "f4d0a4")
ramp("p_suit", "642004", "b0440c", "d45c10", "f07c20", "fc9c40", "ffbc70", "ffdcac")
ramp("p_navy", "0c1430", "1c2c5c", "284080", "3858a4", "5078c8", "80a4e4", "b8d0f8")
ramp("p_cat", "5c3c20", "a07c50", "c4a070", "e0c294", "f2dcb4", "fceed0", "fffaec")
ramp("p_brown", "2c1408", "54301a", "724426", "925c36", "b07a4c", "cc9c6c", "e8c49c")
ramp("p_red", "4c0c14", "8c1820", "b42428", "d83838", "ee5c50", "fc8c7c", "ffc0b0")
ramp("p_fox", "5c2404", "b45410", "d86c14", "f48c24", "ffa840", "ffc870", "ffe4b0")
ramp("p_beak", "6c2c04", "b8500c", "dc6c14", "f48c24", "fca83c", "ffc864", "ffe8a8")
ramp("p_chick", "6c4c08", "c08c14", "e0ac1c", "f8cc30", "ffe058", "fff08c", "fffad0")
ramp("p_grey", "2c3444", "566478", "74849a", "94a4b8", "b2c0d0", "d0dce6", "ecf4f8")
ramp("p_purple", "2c1050", "502488", "6a34ac", "8650cc", "a478e4", "c4a4f4", "e4d4fc")
ramp("p_lime", "1c3c08", "387c14", "50a01c", "70c430", "94e048", "bcf478", "e4ffb8")
ramp("p_fur", "2c1608", "502c14", "6c401e", "8a562c", "a87040", "c8925c", "e4b888")


def eyes(r, left, right, y, iris=None):
    """Button eyes as on the salamander; iris: a ramp whose colour shows in their lower half."""
    for x in (left, right):
        r.dot("embeye", 1, *[(x + i, y + j) for i in (0, 1) for j in (0, 1, 2)])
        r.dot("embeye", 6, (x, y))
        if iris:
            r.dot(iris, 4, (x, y + 2)), r.dot(iris, 3, (x + 1, y + 2)), r.dot(iris, 2, (x + 1, y + 1))
        else:
            r.dot("embeye", 4, (x + 1, y + 2))


def head(r, mat, y=8.8, wide=2.4, high=4.2, cheek=4.6, low=2.0, full=2.9, lift=-0.1, tex=None):
    """A broad form with fuller cheeks."""
    r.tube([(C - wide, y, high), (C + wide, y, high)], mat, lift=lift, tex=tex)
    if full:
        r.tube([(C - cheek, y + low, full), (C + cheek, y + low, full)], mat, lift=lift + 0.04, tex=tex, inner=None)


def sit(r, mat, belly=None, feet=None, arms=None, lift=-0.08):
    """The sitting body: a round tummy, felt belly, two feet toward us, two arms. arms: their ramp, False = none."""
    r.tube([(C, 15.6, 3.4), (C, 19.4, 4.6)], mat, lift=lift)
    if belly:
        r.tube([(C, 17.4, 2.0), (C, 20.2, 2.6)], belly, lift=0.1, line=False, inner=None, shadow=0)
    for s in (-1, 1):
        r.tube([(C + s * 4.9, 22.1, 1.9), (C + s * 6.0, 22.4, 1.7)], feet or mat, lift=lift + 0.02)
        if arms is not False:
            r.tube([(C + s * 3.7, 15.8, 1.3), (C + s * 5.1, 18.2, 1.3)], arms or mat, lift=lift + 0.06)


def smile(r, mat, y, half, tone=0):
    r.dot(mat, tone, (C - half, y - 1), (C + half, y - 1), *[(x, y) for x in range(C - half + 1, C + half)])


def pair(r, mat, tone, *pts):
    """Points and their mirror images."""
    r.dot(mat, tone, *pts, *[(2 * C - x, y) for x, y in pts])


def done(r):
    return np.ascontiguousarray(r.ground(24).picture())


def cosmonaut():
    """A bear in an orange space suit: pale collar ring, a navy belt and zip, bare paws."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.tube([(C + s * 5.6, 3.8, 2.3)], "p_bear", lift=-0.06)
    sit(r, "p_suit", lift=-0.04)
    for s in (-1, 1):
        r.tube([(C + s * 7.0, 22.8, 1.2)], "p_bear", lift=0.06)                                    # bare feet out of the legs
        r.tube([(C + s * 3.9, 15.9, 1.5), (C + s * 6.0, 18.0, 1.5)], "p_suit", lift=0.04)          # wide sleeves
        r.tube([(C + s * 7.0, 19.8, 1.0)], "p_bear", lift=0.08)                                    # paws out of the sleeves
    head(r, "p_bear", y=7.8, low=1.6)
    r.tube([(11, 10.2, 1.9), (13, 10.2, 1.9)], "pondcream", lift=0.02, line=False, inner=None, shadow=0)
    r.tidy()
    pair(r, "p_bear", 5, (6, 4)), pair(r, "p_bear", 1, (7, 4), (6, 5))
    eyes(r, 7, 16, 7)
    r.dot("p_ink", 1, (11, 9), (12, 9), (13, 9), (12, 10)), r.dot("p_ink", 4, (11, 9))
    smile(r, "p_bear", 12, 2, 1)
    r.dot("p_white", 5, *[(x, 14) for x in range(8, 13)]), r.dot("p_white", 3, *[(x, 14) for x in range(13, 17)])    # collar ring
    r.dot("p_white", 1, *[(x, 15) for x in range(9, 16)])
    r.dot("p_suit", 1, (12, 16), (12, 18)), r.dot("p_white", 5, (12, 17))                          # zip
    r.dot("p_navy", 3, *[(x, 19) for x in range(8, 17)]), r.dot("p_navy", 5, (8, 19), (9, 19)), r.dot("embflame", 5, (12, 19))
    pair(r, "p_navy", 3, (4, 18), (5, 19))                                                         # cuffs
    pair(r, "p_bear", 1, (5, 23))                                                # pads
    return done(r)


def cat():
    """A hunter's helper: cream fur with brown tips, an acorn cap, blue eyes, a bone club, a red scarf with a bell."""
    r = Relief(25, 25)
    r.tube([(16, 22, 1.3), (21, 21.4, 1.3), (21.6, 17, 1.3), (20.6, 14.4, 1.2)], "p_cat", lift=-0.06)   # tail
    r.dot("p_brown", 3, (20, 13), (21, 13), (20, 14), (21, 14)), r.dot("p_brown", 2, (22, 14), (21, 15), (22, 15))
    r.tube([(5, 19.4, 0.9), (2.6, 13.6, 1.1), (2.4, 11.2, 1.9)], "pondcream", lift=0.02)           # club
    sit(r, "p_cat", "p_white")
    for s in (-1, 1):
        r.tube([(C + s * 5.2, 5.6, 1.9), (C + s * 6.2, 2.6, 0.7)], "p_cat", lift=-0.04)
    head(r, "p_cat", y=8.8, high=3.9)
    r.tube([(9.6, 4.0, 2.3), (14.4, 4.0, 2.3)], "p_brown", lift=0.0), r.tube([(12, 1.2, 0.9)], "p_brown", lift=0.1)
    r.tidy()
    r.dot("p_brown", 1, *[(x, 6) for x in range(8, 17)], (9, 4), (12, 4), (15, 4), (11, 3), (14, 3)), r.dot("p_brown", 5, (9, 3), (10, 5))
    pair(r, "pondpetal", 3, (6, 5), (6, 4))
    eyes(r, 7, 16, 8, "p_navy")
    r.dot("pondpetal", 3, (12, 10)), r.dot("p_cat", 0, (10, 11), (14, 11), (11, 12), (12, 11), (13, 12))
    pair(r, "p_brown", 3, (4, 10), (5, 12)), pair(r, "pondpetal", 5, (7, 12))
    r.dot("p_red", 4, *[(x, 14) for x in range(8, 12)]), r.dot("p_red", 2, *[(x, 14) for x in range(12, 17)])
    r.dot("embflame", 5, (12, 15)), r.dot("embflame", 2, (12, 16), (13, 15))
    r.dot("pondcream", 1, (12, 18), (12, 20)), pair(r, "p_brown", 4, (6, 23), (4, 23))
    return done(r)


def bandicoot():
    """An orange fellow with a red-brown mohawk, a huge grin, blue shorts and red shoes."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.tube([(C + s * 5.4, 6.6, 1.9), (C + s * 8.2, 3.4, 1.2), (C + s * 9, 2, 0.5)], "p_fox", lift=-0.04)
    r.tube([(12, 5, 1.8), (11.6, 2.6, 1.5), (13, 1.2, 0.6)], "p_red", lift=-0.1)
    r.tube([(C, 15.6, 3.2), (C, 19, 3.9)], "p_fox", lift=-0.08)
    r.tube([(C, 16.6, 1.9)], "pondcream", lift=0.06, line=False, inner=None, shadow=0)
    r.tube([(9.6, 19.6, 2.0), (14.4, 19.6, 2.0)], "p_navy", lift=0.04)
    for s in (-1, 1):
        r.tube([(C + s * 3.0, 20.6, 1.7)], "p_navy", lift=0.0, inner=None)
        r.tube([(C + s * 3.6, 22.8, 1.5), (C + s * 5.6, 22.9, 1.4)], "p_red", lift=-0.04)
        r.tube([(C + s * 3.9, 15.8, 1.2), (C + s * 6.0, 17.8, 1.2)], "p_fox", lift=0.0)
        r.tube([(C + s * 6.6, 18.8, 1.4)], "p_brown", lift=0.04)
    head(r, "p_fox", y=8.2, high=4.0)
    r.tube([(8.4, 11, 2.2), (15.6, 11, 2.2)], "pondcream", lift=0.0, inner=None, shadow=0, line=False)
    r.tidy()
    pair(r, "pondpetal", 3, (5, 5), (4, 4))
    for x in (7, 14):                                                                              # big white eyes, green in them
        r.dot("p_white", 6, *[(x + i, y) for i in (0, 1, 2) for y in (6, 7, 8)])
    r.dot("p_ink", 1, (9, 7), (9, 8), (14, 7), (14, 8)), r.dot("p_lime", 2, (8, 7), (8, 8), (15, 7), (15, 8))
    r.dot("p_ink", 1, (6, 5), (7, 5), (8, 5), (9, 6), (18, 5), (17, 5), (16, 5), (15, 6))          # heavy brows
    r.dot("p_ink", 1, (11, 9), (12, 9), (13, 9), (12, 8)), r.dot("p_ink", 5, (11, 9))
    r.dot("p_ink", 0, (7, 10), (17, 10), *[(x, 13) for x in range(8, 17)], (7, 11), (17, 11), (7, 12), (17, 12))    # the grin
    r.dot("p_white", 6, *[(x, y) for x in range(8, 17) for y in (11, 12)])
    r.dot("p_white", 2, *[(x, y) for x in (10, 12, 14) for y in (11, 12)])
    pair(r, "p_white", 5, (7, 23), (6, 23))
    return done(r)


def hen():
    """A cross white hen, turned to the left."""
    r = Relief(25, 25)
    for pts in ([(18, 15), (21.6, 10), (22.6, 5)], [(17, 15), (19, 9), (18.6, 4)], [(19, 16), (23, 12.5), (23.6, 9)]):
        r.tube([(*pts[0], 2.2), (*pts[1], 1.8), (*pts[2], 0.6)], "p_white", lift=-0.12)
    for x in (10, 14.6):
        r.tube([(x, 21, 0.6), (x, 23.3, 0.6)], "p_beak"), r.tube([(x - 2, 23.5, 0.6), (x + 1, 23.5, 0.6)], "p_beak")
    for x, y, q in ((6.4, 2.8, 1.2), (8.6, 1.7, 1.4), (10.9, 2.8, 1.2)):
        r.tube([(x, y + 1.6, q), (x, y, q)], "p_red", lift=-0.06)
    r.tube([(8.6, 7.4, 3.6), (8.4, 12, 3.6), (12, 16.6, 5.0), (16.4, 16.2, 4.2)], "p_white", lift=-0.06)
    r.tube([(11.6, 15.4, 2.3), (15.4, 16.4, 2.4), (18.6, 15.6, 1.0)], "p_white", lift=-0.04)       # wing
    r.tube([(5.2, 7.8, 1.3), (2.2, 8.6, 0.6)], "p_beak"), r.tube([(5.2, 11, 1.1), (5, 12.4, 0.9)], "p_red")
    r.tidy()
    eyes(r, 7, 7, 6), r.dot("p_ink", 1, (6, 4), (7, 5), (8, 5), (9, 5))                            # an eyebrow to be polite to
    r.dot("p_white", 1, (13, 15), (15, 15), (17, 15), (12, 19), (14, 19))
    r.dot("p_beak", 1, (2, 9), (3, 9), (4, 9))
    return done(r)


def fangbunny():
    """A sweet white rabbit with red eyes and two long fangs."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.tube([(C + s * 3.4, 7, 1.9), (C + s * 4.2, 3.4, 1.9), (C + s * 4.4, 1.6, 1.1)], "p_white", lift=-0.1)
        r.stroke([(C + s * 4, 2), (C + s * 4, 5)], "pondpetal", 3)
    r.tube([(18.2, 21, 1.8)], "p_white")                                                           # tail
    sit(r, "p_white", lift=-0.14)
    head(r, "p_white", y=9.4, high=3.8, low=1.6, lift=-0.1)
    r.tidy()
    for x in (7, 16):
        r.dot("p_red", 2, *[(x + i, y) for i in (0, 1) for y in (8, 9, 10)]), r.dot("p_red", 0, (x + (x < C), 9), (x + (x < C), 10))
        r.dot("p_white", 6, (x, 8))
    pair(r, "p_ink", 1, (6, 7), (7, 7), (8, 8))                                                    # brows
    r.dot("pondpetal", 3, (11, 10), (12, 10), (13, 10)), r.dot("pondpetal", 1, (12, 11))
    r.dot("p_ink", 1, (8, 11), (16, 11), *[(x, 12) for x in range(9, 16)])
    pair(r, "p_white", 6, (9, 13), (10, 13), (10, 14), (10, 15)), pair(r, "p_ink", 2, (8, 13), (11, 13), (9, 14), (11, 14), (9, 15), (11, 15), (10, 16))
    pair(r, "pondpetal", 5, (5, 11), (6, 12)), r.dot("p_white", 1, (12, 17), (12, 19), (12, 21))
    pair(r, "pondpetal", 3, (6, 23), (5, 22), (7, 22))
    return done(r)


def gull():
    """A seagull standing with his stolen fry crosswise in his bill."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.tube([(C + s * 2.6, 21, 0.6), (C + s * 2.6, 23.3, 0.6)], "p_beak"), r.tube([(C + s * 2, 23.5, 0.6), (C + s * 4.4, 23.5, 0.6)], "p_beak")
    r.tube([(C, 14.6, 4.4), (C, 17.4, 4.9)], "p_white", lift=-0.1)
    for s in (-1, 1):
        r.tube([(C + s * 5.0, 14.6, 2.3), (C + s * 7.2, 18, 2.0), (C + s * 8.8, 21, 0.7)], "p_grey", lift=-0.08)
    head(r, "p_white", y=6.4, wide=1.4, high=4.4, cheek=2.6, low=2.4, full=3.2)
    r.tube([(10.6, 9.4, 1.4), (13.4, 9.4, 1.4)], "p_beak", lift=0.06)
    r.tube([(1.8, 10.4, 1.1), (12, 11.2, 1.1), (21.4, 12.2, 1.1)], "embbelly", lift=0.06)         # the fry
    r.dot("p_beak", 2, (11, 13), (12, 13), (13, 13)), r.dot("p_beak", 0, (11, 14), (12, 14), (13, 14), (10, 13), (14, 13))
    r.dot("embbelly", 2, (1, 11), (22, 13), (21, 13)), r.dot("embbelly", 6, (5, 10), (8, 10), (15, 11))
    r.tidy()
    eyes(r, 7, 16, 5), pair(r, "p_grey", 1, (6, 4), (7, 4), (8, 4))
    pair(r, "p_ink", 2, (3, 21), (4, 20), (3, 20)), pair(r, "p_ink", 3, (4, 21)), pair(r, "p_grey", 1, (6, 17), (5, 19), (7, 15))
    r.dot("p_white", 1, (12, 15), (12, 17), (12, 19))
    return done(r)


def bigbird():
    """A chibi chick chirping at whoever looks."""
    r = Relief(25, 25)
    r.tube([(12, 5, 1.8), (11.4, 2.8, 1.4), (13.6, 1.4, 0.6)], "p_chick"), r.tube([(14, 5, 1.5), (15.6, 3.2, 1.0), (17.4, 3, 0.5)], "p_chick", lift=-0.1)
    r.tube([(C, 15.6, 4.4), (C, 18.6, 5.2)], "p_chick", lift=-0.12)
    r.tube([(C, 19, 3.0)], "p_chick", lift=0.14, line=False, inner=None, shadow=0)
    for s in (-1, 1):
        r.tube([(C + s * 5.0, 15.6, 1.9), (C + s * 7.4, 17, 1.4), (C + s * 9.2, 16.2, 0.6)], "p_chick", lift=-0.04)
        r.tube([(C + s * 4.4, 22, 2.1)], "p_beak", lift=0.0)
    head(r, "p_chick", y=8.2, wide=3.6, high=4.8, cheek=5.4, low=1.6, full=3.7, lift=-0.12)
    r.tidy()
    for x in (6, 16):                                                                              # big wet eyes
        r.dot("embeye", 1, *[(x + i, y) for i in (0, 1, 2) for y in (6, 7, 8, 9)])
        r.dot("p_navy", 3, (x, 9), (x + 2, 9), (x + 1, 8)), r.dot("p_navy", 5, (x + 1, 9)), r.dot("p_white", 6, (x, 6), (x, 7), (x + 1, 6))
    r.dot("p_beak", 4, (11, 9), (12, 9), (13, 9), (12, 8)), r.dot("p_beak", 2, (10, 10), (14, 10)), r.dot("p_beak", 5, (11, 10), (12, 10), (13, 10))
    r.dot("p_red", 1, *[(x, 11) for x in (11, 12, 13)]), r.dot("pondpetal", 4, (11, 12), (12, 12), (13, 12)), r.dot("p_beak", 1, (10, 11), (14, 11), (11, 13), (12, 13), (13, 13))
    pair(r, "pondpetal", 4, (4, 11), (5, 11), (6, 11))
    pair(r, "p_beak", 0, (7, 22), (7, 23), (9, 22), (9, 23)), r.dot("p_chick", 1, (12, 17), (12, 19), (12, 21))
    return done(r)


def moogle():
    """A little white one, eyes shut and happy, purple bat wings and a red bobble on a wire."""
    r = Relief(25, 25)
    for s in (-1, 1):
        for x, y in ((11, 9.5), (11.4, 14), (9.4, 18)):
            r.tube([(C + s * 4.4, 14.6, 1.7), (C + s * 8, (y + 13) / 2, 1.5), (C + s * x, y, 0.6)], "p_purple", lift=-0.06, inner=2)
    r.stroke([(13, 5), (14, 3), (16, 3)], "p_ink", 2)
    r.tube([(17.8, 3.4, 2.7)], "p_red", lift=-0.06)
    sit(r, "p_white", lift=-0.14)
    for s in (-1, 1):
        r.tube([(C + s * 4.6, 7, 1.9), (C + s * 6, 4.4, 0.7)], "p_white", lift=-0.08)
    head(r, "p_white", y=9.2, high=3.9, low=1.8)
    r.tidy()
    pair(r, "p_ink", 1, (6, 10), (7, 9), (8, 9), (9, 10))
    r.tube([(12, 11, 1.5)], "pondpetal", lift=0.04, line=False, inner=None, shadow=0)
    r.dot("p_white", 0, (10, 13), (11, 13), (13, 13), (14, 13), (12, 12))
    pair(r, "pondpetal", 5, (5, 12), (6, 12)), r.dot("p_white", 1, (12, 17), (12, 19), (12, 21))
    pair(r, "pondpetal", 3, (6, 23), (5, 22), (7, 22))
    return done(r)


def shyghost():
    """A round ghost hiding its eyes behind stubby hands."""
    r = Relief(25, 25)
    r.tube([(17, 18, 3.4), (21, 19.6, 2.2), (22.6, 17.4, 0.9)], "p_white", lift=-0.14)
    r.tube([(C, 11.8, 9.6), (C, 13, 9.4)], "p_white", lift=-0.12)
    for s in (-1, 1):
        r.tube([(C + s * 9, 12.6, 1.7), (C + s * 6.4, 10.2, 2.0), (C + s * 3.8, 9.4, 1.9)], "p_white", lift=0.06, inner=0)
        r.stroke([(C + s * 3, 7), (C + s * 3, 8)], "p_white", 1), r.stroke([(C + s * 5, 7), (C + s * 5, 9)], "p_white", 1)
    r.tidy()
    r.tube([(10.8, 16.4, 1.6), (13.2, 16.4, 1.6)], "p_ink", lift=-0.5, gain=0.3, line=False, inner=None, shadow=0)
    r.dot("pondpetal", 3, (11, 17), (12, 17), (13, 17)), r.dot("pondpetal", 2, (12, 18)), pair(r, "p_white", 6, (10, 15))
    pair(r, "pondpetal", 5, (5, 15), (6, 15), (7, 15)), pair(r, "pondpetal", 4, (6, 16))
    r.dot("p_white", 2, (12, 3), (12, 5), (11, 21), (13, 21))
    return done(r)


def fluffball():
    """One round shaggy thing with violet eyes and small green paws."""
    r = Relief(25, 25)
    for a in np.linspace(-2.9, 2.9, 15):                                                           # the tufts that stick out
        x, y = np.sin(a), -np.cos(a)
        if y < 0.75:
            r.tube([(C + x * 7.6, 12.2 + y * 7.6, 2.4), (C + x * 9.8, 12.2 + y * 9.8 + 0.6, 1.4), (C + x * 11, 12.2 + y * 10.8 + 1.4, 0.6)], "p_fur", lift=-0.14, inner=None)
    fur = lambda t, u, x, y: 0.34 * (noise(x / 1.5 + y / 4, y / 2.6, 5) - 0.5)
    r.tube([(C, 12.2, 9.4)], "p_fur", lift=-0.18, tex=fur, line=False, inner=None, shadow=0)
    for s in (-1, 1):
        r.tube([(C + s * 4.2, 22, 2.0), (C + s * 5.0, 22.4, 1.8)], "pondgreen", lift=-0.14), r.tube([(C + s * 9.6, 16.8, 1.5)], "pondgreen", lift=-0.14)
    for x in (6, 15):
        r.dot("p_white", 6, *[(x + i, y) for i in range(4) for y in range(8, 13) if (i, y) not in ((0, 8), (3, 8), (0, 12), (3, 12))])
        r.dot("p_purple", 2, *[(x + i, y) for i in (1, 2) for y in (9, 10, 11, 12)]), r.dot("p_ink", 1, (x + 1, 10), (x + 2, 10), (x + 2, 9))
        r.dot("p_white", 6, (x + 1, 9)), r.dot("p_purple", 5, (x + 1, 12))
    r.dot("p_ink", 1, (11, 14), (13, 14), (12, 15)), pair(r, "pondpetal", 3, (5, 13), (6, 13))
    pair(r, "pondcream", 5, (6, 23), (8, 23), (2, 18), (3, 18))
    return done(r)


SOFT = {"plush_cosmonaut": cosmonaut, "plush_cat": cat, "plush_bandicoot": bandicoot, "plush_hen": hen, "plush_fangbunny": fangbunny,
        "plush_gull": gull, "plush_bigbird": bigbird, "plush_moogle": moogle, "plush_shyghost": shyghost, "plush_fluffball": fluffball}


def sheet(path, toys, only=()):
    """The game's picture of each above, the new one below, the salamander last."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
    ids = [i for i in toys if not only or i in only] + ["plush_ember_salamander"]
    toys = {**toys, "plush_ember_salamander": ember.plush}
    S, cols = 8, 6
    o = Image.new("RGBA", (cols * 212, (len(ids) + cols - 1) // cols * 424), (150, 158, 160, 255))
    for k, i in enumerate(ids):
        for j, p in enumerate((Image.open(os.path.join(here, f"find_{i}_00.png")).convert("RGBA"), Image.fromarray(toys[i](), "RGBA"))):
            o.alpha_composite(p.resize((p.width * S, p.height * S), 0), (k % cols * 212 + 5, k // cols * 424 + 2 + 208 * j))
    o.save(path)


if __name__ == "__main__":
    sheet(sys.argv[1], SOFT, sys.argv[2:])
