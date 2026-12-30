"""Her clay oven and her waffle iron, for review. Usage: python -I lily_oven.py <out_dir>  -> oven_sheet.png, waffle_iron_sheet.png
The oven's mouth is turned toward her (to the right): she slides things in on a peel. Layers: the oven with its fire, the peel, then
the part of the oven in front of the peel. The iron opens like a book away from us: the lid stands up behind the waffle.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_camp as camp
import lily_pot as pot
from lily_pixels import MAT, Canvas, ell, grow, poly, rect, rgb
from lily_round import form

MAT.update({
    "o_clay": ("f6d8a6", "e2b67c", "b98850", "3a2010"), "o_horn": ("d8b088", "a87a54", "7a5236", "3a2010"), "o_wood": ("dcae74", "b58247", "825628", "40260f"),
    "o_crust": ("fcd890", "e0a048", "a8661e", "4e2a0a"), "o_dough": ("fff4d4", "f2dcae", "cfae74", "7a5c34"),
    "o_pump": ("ffb858", "f08420", "b8540c", "5a2404"), "o_ber": ("ffa0b0", "e4506c", "a82848", "58102a"),
    "o_red": ("ff8068", "d8341c", "9c1c10", "480a06"), "o_leaf": ("a8e060", "64ac34", "3c7820", "1c400c"),
    "o_dish": ("f4f0e8", "c8c4c0", "8c8890", "34323c"), "o_iron": ("a4acbc", "646c80", "3c4252", "14161e"),
    "o_brass": ("fff0a8", "eec04e", "b98524", "4a3008"), "o_grip": ("c88c54", "92602f", "643c1c", "2c1808"),
})
CLAY = [rgb(c) for c in ("f8dcae", "e8bf86", "d2a066", "b27f48", "8e5e32", "683f22")]
CX, GROUND, FLAT = pot.CX, pot.GROUND + 8, .34
get = lambda cv: np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]


def dome(cv, outline, base, cx=CX, tones=CLAY, line="3a2010"):
    """A round clay body: outline = (height over the base, radius), hand-smoothed clay lit from the upper left."""
    yy, xx = get(cv)
    dx, hs, rs = xx - cx, *map(np.array, zip(*outline))
    whole = np.zeros(xx.shape, bool)
    for h in np.arange(0, hs[-1] + .01, .2):
        r = np.interp(h, hs, rs)
        slope = (np.interp(h - .8, hs, rs) - np.interp(h + .8, hs, rs)) / 1.6                # 0 = upright, big = nearly flat
        ring = (dx / (r + .35)) ** 2 + ((yy - base + h) / max(r * FLAT, .5)) ** 2 <= 1
        u = np.clip(dx / (r + .35), -1, 1)
        n = math.hypot(1, slope)
        light = (-.55 * u + .45 * np.sqrt(1 - u * u)) / n + .7 * slope / n
        light = light + .05 * np.sin(xx * .9 + yy * .55) + .04 * np.sin(xx * .35 - yy * 1.1)       # the marks of her hands
        tone = 5 - np.digitize(light, (-.24, .04, .32, .6, .92))
        for i, c in enumerate(tones):
            cv.px[ring & (tone == i)] = (*c, 255)
        whole |= ring
    cv.px[grow(whole) & ~whole] = (*rgb(line), 255)
    return whole


def plinth(cv, top, r, rows=2, cx=CX):
    """Rough stones the oven stands on, laid in rings; the far ones do not show."""
    step = (GROUND - top) / rows
    for row in reversed(range(rows)):
        y = GROUND - row * step
        n = 6 if row % 2 else 7
        for i in sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2)):
            t = (i + .5) / n * math.pi
            x = cx - math.cos(t) * (r - row * .8)
            wide = 2.2 + 1.9 * math.sin(t)
            foot = y + (math.sin(t) - 1) * r * FLAT * .55
            cv.paint(ell(round(x - wide), round(foot - step - 1), round(x + wide), round(foot)), "c_stone")


def arch(cv, x, floor, w, h, grown=0):
    yy, xx = get(cv)
    up = floor - (h - w * .9)
    return (((xx - x) / (w + grown + .3)) ** 2 + ((yy - up) / (w * .9 + grown + .3)) ** 2 <= 1) & (yy <= up) | (np.abs(xx - x) <= w + grown) & (yy >= up) & (yy <= floor)


def mouth(cv, x, floor, w, h, frame, food=None, frame_of="stone"):
    """The opening, turned to the right: its lit inner side shows at the right, embers and flames at the back, food on the floor."""
    yy, xx = get(cv)
    hole, rim = arch(cv, x, floor, w, h), arch(cv, x, floor, w, h, 3)
    stones = rim & ~hole & (yy <= floor)
    turn = np.degrees(np.arctan2(floor - 4 - yy, xx - x)) % 360
    if frame_of == "stone":
        tone = np.where(turn > 100, 0, np.where(turn > 50, 1, 2))
        for i in range(3):
            cv.px[stones & (tone == i)] = (*rgb(MAT["c_stone"][i]), 255)
        cv.px[stones & (turn % 26 < 5.5)] = (*rgb(MAT["c_stone"][3]), 255)
    elif frame_of == "lip":
        for i, on in enumerate((turn > 110, (turn <= 110) & (turn > 55), turn <= 55)):
            cv.px[stones & on] = (*CLAY[i * 2], 255)
    if frame_of:
        cv.px[grow(rim) & ~rim & (yy <= floor)] = (*rgb("2c2018"), 255)
    cv.px[hole] = (*rgb("2a0e0a"), 255)
    glow = np.hypot((xx - x) / w, (yy - floor + 2) / h)
    pulse = .06 * math.sin(frame / camp.FRAMES * math.tau)
    for lim, c in ((.95, "5a1c0c"), (.72, "8c3010"), (.5, "c04c14")):
        cv.px[hole & (glow < lim + pulse)] = (*rgb(c), 255)
    fire, t = Canvas(), frame / camp.FRAMES
    camp.paint_tongues(fire, [camp.tongue(x + a, floor - 2, floor - 2 - k * h * (.8 + .2 * math.sin(t * math.tau + p)), r, t, p, lean)
                              for a, k, r, p, lean in ((-w * .55, .62, 2.1, 0, -.5), (w * .1, .8, 2.5, 2.3, 0), (w * .6, .5, 1.8, 4.3, .5))], floor - 1, h)
    on = hole & (fire.px[..., 3] > 0) & (yy < floor - 1)
    cv.px[on] = fire.px[on]
    jamb = hole & (xx >= x + w - 1)
    cv.px[jamb] = (*rgb("c87838"), 255)
    cv.px[jamb & (xx == math.floor(x + w))] = (*rgb("8c4c24"), 255)
    for i in range(int(-w) + 1, int(w)):                                        # the bed of embers
        cv.px[floor - 1, x + i] = (*camp.FLAME[(i * 3 + frame // 2) % 3], 255)
    cv.px[hole & (yy == floor)] = (*rgb("6a4030"), 255)
    if food is not None:
        ph, pw = food.shape[:2]
        pot.lay(cv.px, food, x - pw // 2, floor - ph + 1)
    return hole


def smoke(cv, x, y, frame):
    for k in range(6):
        up = k * 2 + frame % 4 / 2
        a = int(150 - 22 * k)
        sx, sy = int(round(x + math.sin(up * .5 + frame * .4) * (1 + up * .12))), int(y - up)
        for i, j in ((0, 0), (1, 0), (0, -1), (1, -1)) if k > 1 else ((0, 0), (0, -1)):
            if sy + j >= 0 and cv.px[sy + j, sx + i, 3] == 0:
                cv.px[sy + j, sx + i] = (214, 218, 230, a)


FLOOR = GROUND - 15                                                              # the oven's floor: about as high as her hands go


def crack(cv, *pts):
    for x, y in pts:
        cv.px[y, x] = (*CLAY[5], 255)


def o_hive(frame, food=None):
    cv = Canvas()
    plinth(cv, FLOOR + 5, 19)
    dome(cv, ((0, 18.5), (5, 19), (12, 17.6), (18, 14), (22, 9.5), (24.5, 4), (25, 1)), FLOOR + 1)
    crack(cv, (14, 34), (15, 35), (15, 36), (16, 37), (17, 37), (18, 38), (15, 38), (14, 39))
    mouth(cv, CX + 8, FLOOR + 2, 7, 13, frame, food)
    cv.paint(ell(CX - 6, FLOOR - 26, CX - 1, FLOOR - 24), "c_char")
    smoke(cv, CX - 4, FLOOR - 28, frame)
    return cv


def o_chimney(frame, food=None):
    cv = Canvas()
    plinth(cv, FLOOR + 5, 19)
    dome(cv, ((0, 7), (8, 5), (20, 3.8), (21, 4.8), (23, 4.8)), FLOOR - 12, CX - 9)
    cv.paint(ell(CX - 12, FLOOR - 36, CX - 6, FLOOR - 34), "c_char")
    dome(cv, ((0, 18.5), (4, 19), (10, 18), (15, 15), (19, 10), (21, 5), (21.5, 1)), FLOOR + 1)
    mouth(cv, CX + 8, FLOOR + 2, 7, 12, frame, food, "lip")
    smoke(cv, CX - 9, FLOOR - 38, frame)
    return cv


def o_jar(frame, food=None):
    """Tall and narrow at the neck, like a great jar, with a painted band of her claw marks."""
    cv = Canvas()
    plinth(cv, FLOOR + 5, 17)
    dome(cv, ((0, 16.5), (6, 17.5), (13, 16.5), (20, 12), (25, 7.5), (28, 6), (30, 7), (31.5, 7)), FLOOR + 1)
    yy, xx = get(cv)
    cv.paint(ell(CX - 5, FLOOR - 32, CX + 5, FLOOR - 29), "c_char")
    on = cv.px[..., 3] > 0
    band = np.round(FLOOR - 20 + np.sqrt(np.clip(1 - ((xx - CX) / 13) ** 2, 0, 1)) * 3.4)
    for off, c in ((0, "a83c20"), (3, "a83c20")):
        cv.px[on & (yy == band + off) & (np.abs(xx - CX) < 13)] = (*rgb(c), 255)
    cv.px[on & (yy > band) & (yy < band + 3) & ((xx + yy) % 4 == 0) & (np.abs(xx - CX) < 12)] = (*rgb("2c7c78"), 255)
    mouth(cv, CX + 7, FLOOR + 2, 7, 13, frame, food, "lip")
    smoke(cv, CX, FLOOR - 33, frame)
    return cv


def o_dragon(frame, food=None):
    """A sleepy clay dragon's head: she bakes in its mouth, it smokes through its nose."""
    cv = Canvas()
    plinth(cv, FLOOR + 5, 19)
    for x, y in ((CX - 13, 0), (CX - 5, -3)):                                   # horns, swept back, ringed
        path = [(x + 2, FLOOR - 15 + y, 3.4), (x - 2, FLOOR - 21 + y, 2.8), (x - 5, FLOOR - 26 + y, 2), (x - 6, FLOOR - 31 + y, .7)]
        form(cv, path, "o_horn")
        for k in (.35, .6, .85):
            a = np.array([np.interp(k * 2, range(3), [q[n] for q in path[:3]]) for n in (0, 1)])
            cv.px[int(a[1]), int(a[0]) - 1:int(a[0]) + 2] = (*rgb(MAT["o_horn"][2]), 255)
    dome(cv, ((0, 18.5), (5, 19), (11, 18.4), (16, 15.5), (19.5, 11), (21.5, 6), (22, 1)), FLOOR + 1)
    yy, xx = get(cv)
    nose = ell(CX + 1, FLOOR - 19, CX + 20, FLOOR - 9) & (yy <= FLOOR - 10)       # the muzzle, over the mouth
    cv.px[grow(nose) & ~nose & (yy < FLOOR - 9) & (xx > CX + 8)] = (*rgb("3a2010"), 255)
    for i, on in enumerate((yy < FLOOR - 17, (yy < FLOOR - 14), yy < FLOOR - 11, yy > 0)):
        cv.px[nose & on & (sum((yy < FLOOR - k) for k in (17, 14, 11)) == 3 - i)] = (*CLAY[i], 255)
    cv.px[nose & (xx > CX + 17)] = (*CLAY[3], 255)
    dots_at = lambda c, *pts: [cv.px.__setitem__((y, x), (*rgb(c), 255)) for x, y in pts]
    dots_at("3a2010", (CX + 14, FLOOR - 16), (CX + 15, FLOOR - 16), (CX + 15, FLOOR - 15), (CX + 16, FLOOR - 15))
    ex, ey = CX - 8, FLOOR - 14                                                 # one eye, fast asleep: a heavy lid and its lashes
    lid = ell(ex, ey - 4, ex + 8, ey + 2) & (yy <= ey)
    cv.px[lid] = (*CLAY[2], 255)
    cv.px[lid & (yy < ey - 2)] = (*CLAY[1], 255)
    dots_at("3a2010", *((ex + i, ey + d) for i, d in enumerate((0, 1, 2, 2, 2, 2, 2, 1, 0))), (ex, ey + 2), (ex + 3, ey + 3), (ex + 6, ey + 3), *((ex + 1 + i, ey - 6 - (i > 2)) for i in range(7)))
    mouth(cv, CX + 8, FLOOR + 2, 8, 12, frame, food, None)
    cv.px[grow(arch(cv, CX + 8, FLOOR + 2, 8, 12)) & ~arch(cv, CX + 8, FLOOR + 2, 8, 12) & (yy <= FLOOR + 2)] = (*rgb("3a2010"), 255)
    for x, y, n in ((CX + 2, -8, 4), (CX + 6, -9, 3), (CX + 10, -9, 3), (CX + 14, -8, 4)):
        cv.px[FLOOR + y:FLOOR + y + n - 1, x] = (*rgb("fffaec"), 255)
        cv.px[FLOOR + y:FLOOR + y + n - 2, x + 1] = (*rgb("dccfae"), 255)
    for x, y in ((CX - 14, -5), (CX - 10, -3), (CX - 13, 0)):                   # a few scales on its cheek
        dots_at("8e5e32", (x, FLOOR + y), (x + 1, FLOOR + y + 1), (x + 2, FLOOR + y + 1), (x + 3, FLOOR + y))
    smoke(cv, CX + 16, FLOOR - 21, frame)
    return cv


OVENS = [("O1", "round hive, stone arch", o_hive, 8), ("O2", "low dome with a chimney", o_chimney, 8), ("O3", "tall jar, painted", o_jar, 7), ("O4", "sleeping dragon", o_dragon, 8)]


# ---- what goes in, small, seen from the side and a little above: raw and done ------------------------------------------------------
def art(draw, w=13, h=9):
    cv = Canvas()
    draw(cv)
    return cv.px[:h, :w].copy()


def dots(cv, mat, tone, *pts):
    for x, y in pts:
        cv.px[y, x] = (*rgb(MAT[mat][tone]), 255)


def loaf(mat):
    def draw(cv):
        cv.paint(ell(0, 2, 12, 9) & rect(0, 2, 12, 8), mat)
        for x in (3, 6, 9):
            dots(cv, "o_dough" if mat == "o_crust" else mat, 0 if mat == "o_crust" else 2, (x, 4), (x + 1, 3), (x - 1, 5))
    return draw


def pie(crust, fill):
    def draw(cv):
        cv.paint(poly((1, 5), (11, 5), (10, 8), (2, 8)), "o_dish")
        cv.paint(ell(0, 2, 12, 6), crust)
        cv.paint(ell(2, 3, 10, 5), fill, outline=False)
    return draw


def crumble(top):
    def draw(cv):
        cv.paint(rect(1, 4, 11, 8), "o_dish")
        cv.paint(ell(1, 2, 11, 6), top)
        dots(cv, "o_ber", 1, (3, 4), (6, 5), (9, 4), (7, 3))
        dots(cv, top, 2, (4, 3), (8, 4), (5, 5))
    return draw


def stuffed(done):
    def draw(cv):
        cv.paint(ell(0, 2, 12, 8), "o_pump")
        for x in (3, 6, 9):
            cv.px[5:8, x] = (*rgb(MAT["o_pump"][2]), 255)
        cv.paint(ell(3, 0, 9, 3), "o_crust" if done else "o_dough")
        dots(cv, "o_leaf", 1, (5, 1), (7, 2))
        dots(cv, "o_red", 1, (4, 2), (6, 1))
    return draw


def pizza(done):
    def draw(cv):
        cv.paint(ell(0, 3, 12, 8), "o_crust" if done else "o_dough")
        cv.paint(ell(2, 4, 10, 6), "o_red", outline=False, shade=False)
        dots(cv, "o_dough", 0, (4, 4), (5, 4), (7, 5), (8, 5), (4, 6), (6, 6))
        dots(cv, "o_leaf", 1, (6, 4), (9, 5), (3, 5))
    return draw


BAKES = [("bread", loaf("o_dough"), loaf("o_crust")), ("pumpkin pie", pie("o_dough", "o_pump"), pie("o_crust", "o_pump")),
         ("rhubarb crumble", crumble("o_dough"), crumble("o_crust")), ("stuffed pumpkin", stuffed(False), stuffed(True)), ("pizza (extra idea)", pizza(False), pizza(True))]


# ---- the finished new dishes, 17 x 17 like her other food --------------------------------------------------------------------------
def f_bread(cv):
    cv.paint(poly((1, 13), (15, 13), (16, 15), (0, 15)), "s_board" if "s_board" in MAT else "o_wood")
    cv.paint(ell(1, 4, 15, 14) & rect(1, 4, 15, 13), "o_crust")
    for x in (4, 8, 12):
        for k in range(4):
            dots(cv, "o_dough", 0, (x + 1 - k, 6 + k))
            dots(cv, "o_crust", 2, (x + 2 - k, 6 + k))


def f_stuffed(cv):
    cv.paint(ell(11, 7, 16, 14), "o_pump")                                      # its lid leans against it
    cv.paint(rect(15, 6, 16, 8), "o_leaf")
    cv.paint(ell(0, 5, 13, 16), "o_pump")
    for x, bow in ((3, -1), (6, 0), (10, 1)):
        for y in range(8, 16):
            cv.px[y, x + (bow if 10 <= y <= 13 else 0)] = (*rgb(MAT["o_pump"][2]), 255)
    cv.paint(ell(2, 2, 11, 8), "o_crust")
    dots(cv, "o_leaf", 0, (4, 4), (8, 3), (9, 6))
    dots(cv, "o_red", 1, (6, 4), (7, 4), (5, 6), (8, 5))
    dots(cv, "o_dough", 0, (5, 3), (7, 6), (3, 5))


def heart(x0, y0, w, h, flip=False):
    """Two round lobes, a real notch, a point below (flip = point up)."""
    yy, xx = np.mgrid[0:Canvas().px.shape[0], 0:Canvas().px.shape[1]]
    u, v = (xx - x0) / w * 2 - 1, (yy - y0) / h
    v = 1 - v if flip else v
    lobes = ((np.abs(u) - .52) / .52) ** 2 + ((v - .33) / .36) ** 2 <= 1.02
    tip = (v >= .4) & (v <= 1.02) & (np.abs(u) <= 1.02 * (1.05 - v) / .62)
    return (lobes | tip | (v > .3) & (v < .5) & (np.abs(u) < .9)) & (v >= -.02)


def f_heart(cv):
    cv.paint(ell(0, 12, 16, 16), "o_dish")
    yy, xx = get(cv)
    for dx, dy in ((0, 2), (0, 0)):
        m = heart(1 + dx, 0 + dy, 14, 13)
        cv.paint(m, "o_crust")
    cv.px[m & ((xx + yy) % 4 == 0)] = (*rgb(MAT["o_crust"][2]), 255)
    cv.px[m & ((xx - yy) % 4 == 0)] = (*rgb(MAT["o_crust"][0]), 255)
    cv.paint(ell(6, 5, 10, 8), "o_dough", outline=False)
    dots(cv, "o_ber", 1, (8, 5), (7, 6), (8, 6), (9, 6))


# ---- the peel ----------------------------------------------------------------------------------------------------------------------
PEEL_GRIP = (42, 11)


def peel(food=None):
    """Its blade to the left, level; the food lies on it. Held at PEEL_GRIP."""
    cv = Canvas()
    cv.paint(rect(13, 10, 51, 12), "o_wood")
    cv.paint(poly((1, 10), (13, 10), (16, 11), (13, 12), (1, 12)), "o_wood")
    if food is not None:
        pot.lay(cv.px, food, 1, 11 - food.shape[0] + 1)
    return cv.px[:15, :54].copy()


def pose(near, angle, tool, grip, layers, far=None, still=6, over=()):
    """Her body with both arms where asked. layers = behind her tool, over = in front of it."""
    from lily_swing import place
    S = pot.SPRITES
    pic = lambda n: np.array(Image.open(os.path.join(S, n + ".png")).convert("RGBA"))
    data = json.load(open(os.path.join(S, "animations.json")))
    rig, pivots, off = data["swing_rig"], data["bow_rig"]["pivots"], np.array([30, 30])
    out = np.zeros((170, 150, 4), np.uint8)
    ns = np.array(rig["shoulders"][still], float)
    fs = ns + np.array(rig["far_shoulder"])
    U, F = rig["upper"], rig["fore"] + rig["hand"]

    def arm(s, t, side):
        d = np.array(t, float) - s
        L = min(max(np.hypot(*d), 3), U + F - .3)
        u = d / np.hypot(*d)
        A = (L * L + U * U - F * F) / (2 * L)
        k = math.sqrt(max(U * U - A * A, 0))
        e, w = s + u * A + np.array([u[1], -u[0]]) * k, s + u * L
        for part, p, q in (("upper", s, e), ("fore", e, w)):
            a = pic(f"bowpart_{part}{side}_00")
            if part == "fore":
                a[15:] = 0
            place(out, a, pivots[part + side], p + off, math.atan2(-(q[0] - p[0]), q[1] - p[1]))
        place(out, pic("wieldpart_fist_00"), data["wield_rig"]["fist"]["pivot"], w + off, angle)

    for src, x, y in layers:
        pot.lay(out, src, x + 30, y + 30)
    if far is not None:
        arm(fs, far, "far")
    pot.lay(out, pic(f"swingbody_side_{still:02d}"), 30, 30)
    if tool is not None:
        place(out, tool, grip, np.array(near, float) + off, angle)
    for src, x, y in over:
        pot.lay(out, src, x + 30, y + 30)
    arm(ns, near, "near")
    return out


OX = 16                                                                          # the oven's middle in her frame


def baking(oven, frame, step, bake):
    """step: in / wait / out."""
    _, _, draw, mx = oven
    raw, done = art(bake[1]), art(bake[2])
    cv = draw(frame, done if step == "wait" else None)
    x, y = OX - CX, 121 - GROUND
    yy, xx = get(cv)
    edge = CX + mx - 7
    front = cv.px.copy()
    front[xx >= edge] = 0                                                       # what hides the peel's far end
    floor = 121 - 15 + 1
    if step == "in":
        slope = .34
        near = (OX + mx - 7 + 41 * math.cos(slope), floor - 1 - 41 * math.sin(slope))
    elif step == "wait":
        near = (58, 90)
    else:
        slope = .12
        near = (OX + mx + 5 + 41 * math.cos(slope), floor - 9 - 41 * math.sin(slope))
    if step == "wait":
        angle, tool = 1.25, peel()
    else:
        angle, tool = -slope, peel(raw if step == "in" else done)
    over = [(front, x, y)]
    if step == "out":
        mist = Canvas()
        for n, sx in enumerate((28, 32, 36)):
            for k in range(4):
                mist.px[24 - k - n % 2, sx + round(math.sin(k + n))] = (232, 236, 246, 200 - 40 * k)
        over.append((mist.px, 0, 62))
    return pose(near, angle, tool, (28, 11) if step == "wait" else PEEL_GRIP, [(cv.px, x, y)], None, 6, over)


# ---- the waffle iron ---------------------------------------------------------------------------------------------------------------
IRON_GRIP = (30, 21)


def shape(kind, x, y, w, h):
    """The plate's outline in a box: round, square or a heart (point at the hinge; "heart up" = the lid when it stands)."""
    if kind in ("heart", "heart up"):
        return heart(x, y, w - 1, h - 1, kind == "heart")
    m = np.zeros(Canvas().px.shape[:2], bool)
    for j in range(h):
        for i in range(w):
            u, v = (i + .5) / w * 2 - 1, (j + .5) / h * 2 - 1
            if kind == "round":
                on = u * u + v * v <= 1.03
            else:
                on = abs(u) + abs(v) < 1.8
            m[y + j, x + i] = on
    return m


def pattern(cv, m, mat, hi, lo, flat):
    yy, xx = get(cv)
    lines = ((xx % 3 == 0) | (yy % 2 == 0)) if flat else ((xx % 3 == 0) | (yy % 3 == 0))
    cv.px[m & lines] = (*rgb(MAT[mat][hi]), 255)
    cv.px[m & ~lines] = (*rgb(MAT[mat][lo]), 255)


def iron(kind, state, waffle=None):
    """state: shut / open. 45 x 26, held at IRON_GRIP, plates to the left."""
    cv = Canvas()
    w, h = 17, 9 if kind == "heart" else 7
    y = 18
    if state == "open":                                                         # the lid behind, its inner face to us
        lid = shape("heart up" if kind == "heart" else kind, 1, y - (14 if kind == "heart" else 13), w, 14 if kind == "heart" else 13)
        form(cv, [(16, y - 8, .8), (27, y - 8, .8)], "o_iron")
        form(cv, [(26, y - 8, 1.1), (33, y - 10, 1.1)], "o_grip")
        cv.paint(lid, "o_iron")
        inner = lid & ~grow(~lid)
        pattern(cv, inner, "o_iron", 1, 3, False)
    form(cv, [(17, y + 3, .8), (26, y + 3, .8)], "o_iron")
    form(cv, [(25, y + 3, 1.1), (35, y + 3, 1.1)], "o_grip")
    low = shape(kind, 1, y, w, h)
    cv.paint(np.roll(low, 2, 0) | low, "o_iron")
    if state == "open":
        inner = low & ~grow(~low)
        if waffle:
            cv.px[low] = (*rgb(MAT[waffle][1]), 255)
            pattern(cv, inner, waffle, 0, 2, True)
            cv.px[low & ~np.roll(low, -1, 0)] = (*rgb(MAT[waffle][3]), 255)
        else:
            pattern(cv, inner, "o_iron", 1, 3, True)
        for x in ((8,) if kind == "heart" else (5, 13)):
            dots(cv, "o_brass", 1, (x, y))
            dots(cv, "o_brass", 2, (x + 1, y))
        return cv.px[:31, :40].copy()
    top = shape(kind, 1, y - 3, w, h)                                           # shut: the lid's back, batter squeezed out between
    yy, xx = get(cv)
    seam = np.roll(low, 0, 0) & ~top
    cv.px[seam] = (*rgb(MAT["o_dough"][1]), 255)
    form(cv, [(17, y, .8), (26, y + .6, .8)], "o_iron")
    form(cv, [(25, y + .6, 1.1), (35, y + .6, 1.1)], "o_grip")
    cv.paint(top, "o_iron")
    inner = top & ~grow(~top)
    cv.px[inner & ((xx % 4 == 1) | (yy % 3 == 0))] = (*rgb(MAT["o_iron"][0]), 255)
    drips = [p for p in ((4, y + 5), (9, y + 6), (13, y + 5))]
    for px, py in drips:
        dots(cv, "o_dough", 0, (px, py), (px + 1, py))
        dots(cv, "o_dough", 2, (px, py + 1))
    dots(cv, "o_brass", 1, (23, y), (23, y + 1), (23, y + 2))
    return cv.px[:31, :40].copy()


IRONS = [("W1", "round", "round"), ("W2", "square", "square"), ("W3", "heart", "heart")]


def over_fire(kind, state, frame, waffle=None):
    fire = Canvas()
    camp.fire(fire, frame)
    tool = iron(kind, state, waffle)
    near = (45, 84)
    far = (43, 73) if state == "open" else None
    return pose(near, 0, tool, IRON_GRIP, [(fire.px, 2, 121 - 34 + 1)], far, 6)


# ---- sheets ------------------------------------------------------------------------------------------------------------------------
def shot(img, a, box, at, k):
    img.alpha_composite(Image.fromarray(a, "RGBA").crop(box).resize(((box[2] - box[0]) * k, (box[3] - box[1]) * k), 0), at)


def oven_sheet(path):
    K, w, h = 4, 112, 100
    box = (18, 54, 18 + w, 54 + h)
    img = Image.new("RGBA", (w * K * 4, 1290), pot.BACK)
    d = ImageDraw.Draw(img)
    font, small = ImageFont.truetype("arial.ttf", 20), ImageFont.truetype("arial.ttf", 16)
    for i, oven in enumerate(OVENS):
        shot(img, baking(oven, i * 2, "in", BAKES[i]), box, (i * w * K, 24), K)
        d.text((i * w * K + 20, 6), f"{oven[0]}  {oven[1]}", "white", font)
    y = h * K + 40
    d.text((20, y), "in, wait, out (O1), and the dragon baking", "white", font)
    for n, (oven, step, bake) in enumerate(((0, "in", 0), (0, "wait", 0), (0, "out", 0), (3, "wait", 3), (3, "out", 3))):
        shot(img, baking(OVENS[oven], n * 3 % 8, step, BAKES[bake]), box, (n * w * 3 + 10, y + 24), 3)
    y += 350
    d.text((20, y), "what she bakes: raw and done, then the two new dishes", "white", font)
    for n, (name, raw, done) in enumerate(BAKES):
        for j, a in enumerate((art(raw), art(done))):
            img.alpha_composite(Image.fromarray(a, "RGBA").resize((13 * 7, 9 * 7), 0), (20 + n * 230 + j * 100, y + 40))
        d.text((20 + n * 230, y + 112), name, "white", small)
    for n, (name, f) in enumerate((("bread", f_bread), ("stuffed pumpkin", f_stuffed))):
        img.alpha_composite(Image.fromarray(art(f, 17, 17), "RGBA").resize((17 * 7, 17 * 7), 0), (1200 + n * 180, y + 10))
        d.text((1200 + n * 180, y + 135), name, "white", small)
    y += 190
    d.text((20, y), "game size", "white", font)
    for n, oven in enumerate(OVENS):
        shot(img, baking(oven, 1, "in", BAKES[n]), box, (130 + n * 130, y), 1)
    img.crop((0, 0, img.width, y + h + 10)).convert("RGB").save(path)


def waffle_sheet(path):
    K, w, h = 4, 100, 100
    box = (26, 54, 26 + w, 54 + h)
    img = Image.new("RGBA", (w * K * 4, 1400), pot.BACK)
    d = ImageDraw.Draw(img)
    font, small = ImageFont.truetype("arial.ttf", 20), ImageFont.truetype("arial.ttf", 16)
    for i, (code, name, kind) in enumerate(IRONS):
        shot(img, over_fire(kind, "open" if i != 1 else "shut", i * 2, "o_crust"), box, (i * w * K, 24), K)
        d.text((i * w * K + 20, 6), f"{code}  {name}", "white", font)
    shot(img, over_fire("heart", "shut", 5), box, (3 * w * K, 24), K)
    d.text((3 * w * K + 20, 6), "W3 shut, over the fire", "white", font)
    y = h * K + 40
    d.text((20, y), "each: open with batter, shut, a peek at the golden waffle", "white", font)
    for i, (code, _, kind) in enumerate(IRONS):
        for j, (state, waf) in enumerate((("open", "o_dough"), ("shut", None), ("open", "o_crust"))):
            img.alpha_composite(Image.fromarray(iron(kind, state, waf), "RGBA").resize((40 * 5, 31 * 5), 0), (20 + j * 220, y + 30 + i * 160))
        d.text((690, y + 90 + i * 160), code, "white", font)
    import lily_cooking as cooking
    for n, (name, f) in enumerate((("waffles now", cooking.waffles), ("heart waffles, for W3", f_heart))):
        img.alpha_composite(Image.fromarray(art(f, 17, 17), "RGBA").resize((17 * 8, 17 * 8), 0), (800 + n * 220, y + 60))
        d.text((800 + n * 220, y + 205), name, "white", small)
    d.text((800, y + 270), "game size", "white", font)
    for n, (_, _, kind) in enumerate(IRONS):
        shot(img, over_fire(kind, "open", 1, "o_crust"), box, (800 + n * 110, y + 300), 1)
    img.crop((0, 0, img.width, y + 530)).convert("RGB").save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    oven_sheet(os.path.join(sys.argv[1], "oven_sheet.png"))
    waffle_sheet(os.path.join(sys.argv[1], "waffle_iron_sheet.png"))
