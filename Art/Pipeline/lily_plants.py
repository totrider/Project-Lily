"""Taskbar plants (review sheet): the seed patch, four crops growing, what she picks, her watering can, and how it looks
with her on the taskbar. A plant stands ON the taskbar's top edge, beside her feet; 20 art px high at most.
Usage: python -I lily_plants.py <out_dir> [--sheet]   -> the game's pictures; with --sheet also plants_sheet.png (for review)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_bow as lbow
import lily_finds as lf
import lily_swing as lsw
from lily_pixels import MAT, Canvas, ell, line, poly, rect, rgb

MAT.update({
    "soil": ("b0805a", "86593a", "603c26", "2a180c"),
    "seed": ("fff0c0", "e8c878", "b89448", "5a4218"),
    "stem": ("a8e070", "68b040", "437c2a", "1c3c12"),
    "leaf": ("9ae078", "58b044", "357a2c", "1a4416"),
    "tomato": ("ff9a78", "e8402c", "a82018", "4c0a06"),
    "corn": ("fff6a0", "f8cc30", "c49010", "5c3c04"),
    "husk": ("d8f098", "a0c850", "6c9030", "2e4210"),
    "wheat": ("fff0b0", "e8c058", "b08828", "584008"),
    "lettuce": ("d8f8a0", "98d850", "5ca030", "24500e"),
    "tin": ("d4dcea", "9aa6bc", "6a758e", "323a4e"),
    "brass": ("ffe8a0", "d8a840", "a07420", "4a3006"),
    "water": ("d0f4ff", "68c4ec", "3890c4", "14486e"),
})

PW, PH = 20, 20               # a plant's picture: its bottom row is the soil's outline
BASE = 17                     # the soil's top row; plants stand on it


class Small(Canvas):
    def paint(self, mask, mat, **kw):
        kw.setdefault("rim", 1)
        super().paint(mask, mat, **kw)


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


def dots(cv, pts, mat, tone=1):
    for x, y in pts:
        cv.px[y, x] = col(mat, tone)


def cut(draw, w, h, *args):
    cv = Small()
    draw(cv, *args)
    return np.array(cv.px[:h, :w])


def mound(cv):
    cv.paint(ell(3, 16, 16, 21) & rect(0, 0, PW - 1, PH - 2), "soil")


def patch(cv):                                    # the seed patch: a low mound with a few seeds on it
    mound(cv)
    dots(cv, [(6, 17), (10, 16), (13, 17)], "seed", 1)
    dots(cv, [(8, 18), (12, 18)], "soil", 2)


def shoot(cv):                                    # stage 1, the same for every crop
    cv.px[line([(9, BASE), (9, 13)], 2)] = col("stem", 1)
    cv.paint(ell(5, 11, 9, 14), "leaf")
    cv.paint(ell(10, 10, 14, 13), "leaf")


def stem(cv, x, top):
    cv.paint(rect(x, top, x + 1, BASE), "stem")


def tomato_fruit(cv, x, y, r=2):
    cv.paint(ell(x - r, y - r, x + r, y + r), "tomato")
    dots(cv, [(x - 1, y - 1)], "tomato", 0)
    dots(cv, [(x, y - r), (x + 1, y - r)], "stem", 1)


def tomato(cv, stage):
    if stage == 2:
        stem(cv, 9, 8)
        for box in ((4, 11, 9, 14), (10, 9, 15, 12), (5, 7, 9, 10), (10, 5, 13, 8)):
            cv.paint(ell(*box), "leaf")
    else:
        cv.paint(line([(14, BASE), (14, 3)]), "soil")        # a little stake
        stem(cv, 9, 4)
        for box in ((2, 8, 7, 11), (12, 7, 17, 10), (5, 3, 9, 6), (10, 2, 14, 5)):
            cv.paint(ell(*box), "leaf")
        for x, y in ((5, 13), (14, 12), (10, 7)):
            tomato_fruit(cv, x, y)
    mound(cv)


def corn(cv, stage):
    top = 7 if stage == 2 else 3
    stem(cv, 9, top)
    cv.paint(poly((9, 14), (5, 10), (2, 11), (5, 12), (9, 17)), "leaf")
    cv.paint(poly((11, 12), (14, 8), (17, 9), (14, 10), (11, 15)), "leaf")
    cv.paint(poly((9, 10), (6, 5), (4, 6), (7, 8), (9, 13)), "leaf")
    if stage == 3:
        for x, y in ((9, 1), (11, 0), (8, 3), (12, 2), (10, 2)):
            dots(cv, [(x, y)], "wheat", 1)                 # the tassel
        cv.paint(ell(10, 5, 14, 13), "corn")
        for y in (7, 9, 11):
            dots(cv, [(12, y), (13, y - 1)], "corn", 2)
        cv.paint(poly((9, 9), (11, 14), (14, 12), (12, 15), (9, 14)), "husk")
    mound(cv)


def ear(cv, x, y, mat):
    cv.paint(ell(x - 1, y, x + 1, y + 6), mat)
    for k in (1, 3, 5):
        dots(cv, [(x, y + k)], mat, 2)
    cv.px[line([(x, y - 1), (x, y - 2)])] = col(mat, 2)


def wheat(cv, stage):
    mat = "husk" if stage == 2 else "wheat"
    ears = ((4, 8), (9, 6), (14, 8)) if stage == 2 else ((3, 5), (7, 3), (12, 2), (16, 5))
    for x, y in ears:
        cv.paint(line([(9 + (x - 9) // 3, BASE), (x, y + 6)]), "stem" if stage == 2 else "wheat", shade=False)
    for x, y in ears:
        ear(cv, x, y, mat)
    mound(cv)


def lettuce_head(cv, x0, y0, x1, y1):
    w, mid = x1 - x0, (x0 + x1) // 2
    for box in ((x0, y0 + 2, x0 + w // 2 + 1, y1), (x1 - w // 2 - 1, y0 + 2, x1, y1), (mid - w // 4 - 1, y0, mid + w // 4 + 1, y1 - 2)):
        cv.paint(ell(*box), "lettuce")
    cv.paint(ell(x0 + 2, y0 + (y1 - y0) // 2, x1 - 2, y1), "lettuce")
    cv.px[line([(mid, y1 - 1), (mid, y0 + 3)])] = col("lettuce", 0)


def lettuce(cv, stage):
    mound(cv)
    lettuce_head(cv, *((5, 11, 14, 17) if stage == 2 else (2, 6, 17, 17)))


CROPS = (("tomato", tomato), ("corn", corn), ("wheat", wheat), ("lettuce", lettuce))


def plant(name, stage):
    """stage 0 = seed patch, 1 = shoot, 2 = half grown, 3 = ripe, 4 = picked (only the soil and a stub)."""
    draw = dict(CROPS)[name]
    cv = Small()
    if stage == 0:
        patch(cv)
    elif stage == 1:
        shoot(cv)
        mound(cv)
    elif stage == 4:
        cv.paint(rect(9, 14, 10, BASE), "stem")
        mound(cv)
    else:
        draw(cv, stage)
    return np.array(cv.px[:PH, :PW])


# ---- what she picks (16 x 16, also the inventory pictures) ---------------------------------------------------------------------

def pick_tomato(cv):
    cv.paint(ell(2, 4, 13, 14), "tomato")
    cv.paint(poly((4, 4), (7, 5), (7, 1), (9, 5), (12, 4), (9, 7), (7, 7)), "stem")
    dots(cv, [(4, 7), (5, 6), (4, 8)], "tomato", 0)


def pick_corn(cv):
    cv.paint(poly((5, 3), (8, 1), (11, 3), (11, 11), (8, 13), (5, 11)), "corn")
    for y in range(4, 11, 2):
        for x in (6, 8, 10):
            dots(cv, [(x, y)], "corn", 2)
    cv.paint(poly((3, 7), (6, 13), (8, 14), (10, 13), (13, 7), (11, 15), (5, 15)), "husk")


def pick_wheat(cv):
    for x in (4, 8, 12):
        cv.px[line([(x, 7), (8 + (x - 8) // 3, 14)])] = col("wheat", 2)
    for x, y in ((4, 3), (8, 1), (12, 3)):
        ear(cv, x, y + 1, "wheat")
    cv.paint(rect(6, 11, 10, 12), "soil")


def pick_lettuce(cv):
    lettuce_head(cv, 1, 2, 14, 14)


PICKS = (("tomato", pick_tomato), ("corn", pick_corn), ("wheat", pick_wheat), ("lettuce", pick_lettuce))


# ---- the watering can ----------------------------------------------------------------------------------------------------------

CAN_GRIP, CAN_SPOUT = (16.0, 2.0), (2.0, 4.5)


def can(cv):                                      # 24 x 16: she holds the top handle at CAN_GRIP, water leaves at CAN_SPOUT
    cv.paint(line([(11, 4), (16, 1), (20, 2), (20, 6)], 2), "brass", shade=False)     # the handle over the top
    cv.paint(line([(20, 8), (22, 9), (22, 12), (19, 13)]), "brass", shade=False)      # and the one behind
    cv.paint(line([(10, 12), (4, 6)], 2), "tin")                                      # the spout
    cv.paint(poly((1, 3), (3, 2), (6, 6), (4, 8)), "brass")                           # the rose
    cv.paint(rect(9, 6, 19, 14), "tin")
    cv.px[line([(9, 8), (19, 8)])] = col("brass", 1)
    cv.px[line([(9, 12), (19, 12)])] = col("brass", 2)


def water(out, spout, floor, step):
    """A spray from the spout down to the soil: short streaks, spreading as they fall."""
    drop = floor - spout[1]
    for i in range(22):
        t = ((i * 0.618 + step * 0.13) % 1.0)
        x = int(round(spout[0] - 1 - 7 * math.sqrt(t) + (i % 3 - 1) * 2.5 * t))
        y = int(spout[1] + drop * t * t * 0.35 + drop * t * 0.65)
        for k in range(2):
            if 0 <= y + k < out.shape[0] and 0 <= x < out.shape[1]:
                out[y + k, x] = col("water", 0 if k else 1)


# ---- her on the taskbar ---------------------------------------------------------------------------------------------------------

W, H = 150, 128
OX, OY = 62, -26                     # where the body's canvas sits
GY = lsw.GROUND + OY                 # the row her soles are on: the taskbar's top edge is just under it
BAR = 20                             # the taskbar, art px (40 px on screen)
AT = 68                              # the plant's middle


def desk():
    out = np.zeros((H, W, 4), dtype=np.uint8)
    out[...] = (*rgb("d8dde6"), 255)                            # a maximized window behind it
    for y in range(12, GY - 6, 9):
        out[y:y + 2, 8:W - 30 - (y * 7) % 40] = (*rgb("aab2c0"), 255)
    out[GY + 1:GY + 1 + BAR] = (*rgb("1e222b"), 255)
    for i in range(4):                                          # program buttons to the right of the free stretch
        x = 98 + i * 14
        out[GY + 6:GY + 15, x:x + 9] = (*rgb(("4c8ad8", "d88a3c", "58b070", "a070c8")[i]), 255)
    return out


def arms(out, body, still, hand, item=None, grip=None, angle=0.0):
    """Her body with the near arm reaching to `hand`, holding `item`; the far arm hangs."""
    s = lsw.shoulder(still)
    sn, sf = (s[0] + OX, s[1] + OY), (s[0] + 0.5 + OX, s[1] + 0.5 + OY)
    (nu, nup), (nf, nfp) = lbow.arm_parts("red")
    (fu, fup), (ff, ffp) = lbow.arm_parts("red_far")
    el, au, af = lsw.two_bone(sf, (sf[0] - 3, sf[1] + 17))
    lsw.place(out, fu, fup, sf, au)
    lsw.place(out, ff, ffp, el, af)
    lf.over(out, body, OX, OY)
    if item is not None:
        lsw.place(out, item, grip, hand, angle)
    el, au, af = lsw.two_bone(sn, hand)
    lsw.place(out, nu, nup, sn, au)
    lsw.place(out, nf, nfp, el, af)


def on_bar(out, px):
    lf.over(out, px, AT - PW // 2, GY + 1 - PH)


def scene(crop, stage, pose="stand", step=0):
    return whole_scene(crop, stage, pose, step)[:, 30:145]


def whole_scene(crop, stage, pose, step):
    """pose: stand (she looks on), water (the can tipped over the patch), pick (crouched, the crop popping up into her hand)."""
    out = desk()
    on_bar(out, plant(crop, stage))
    still = 2 if pose == "pick" else 0
    s = lsw.shoulder(still)
    sn = (s[0] + OX, s[1] + OY)
    body = lsw.body_frame(still, False)
    if pose == "water":
        hand, tilt = (sn[0] - 13, sn[1] + 13), -0.5
        arms(out, body, still, hand, cut(can, 24, 16), CAN_GRIP, tilt)
        v = lsw.rot((CAN_SPOUT[0] - CAN_GRIP[0], CAN_SPOUT[1] - CAN_GRIP[1]), tilt)
        water(out, (hand[0] + v[0], hand[1] + v[1]), GY - 2, step)
    elif pose == "pick":
        hand = (sn[0] - 13, sn[1] + 12)
        item = cut(dict(PICKS)[crop], 16, 16)
        arms(out, body, still, hand, item, (8.0, 13.0))
    else:
        arms(out, body, still, (sn[0] - 3, sn[1] + 17))
    return out


# ---- the new dishes (17 x 17) and what lies in the pan while she makes them (16 x 6) -------------------------------------------

def bowl(cv, mat, fill):
    cv.paint(poly((1, 8), (15, 8), (12, 15), (4, 15)), mat)
    cv.paint(ell(0, 5, 16, 10), mat)
    cv.paint(ell(2, 6, 14, 9), fill, outline=False, shade=False)


def tomato_soup(cv):
    for x, y in ((5, 1), (5, 2), (6, 3), (11, 0), (10, 1), (10, 2), (11, 3)):
        dots(cv, [(x, y)], "tin", 0)
    bowl(cv, "tin", "tomato")
    dots(cv, [(6, 7), (7, 7)], "lettuce", 0)


def buttered_corn(cv):
    cv.paint(ell(0, 9, 16, 15), "tin")
    cv.paint(poly((1, 10), (4, 7), (13, 5), (15, 7), (13, 10), (4, 13)), "corn")
    for x in (5, 8, 11):
        dots(cv, [(x, 9), (x + 1, 7)], "corn", 2)
    cv.paint(rect(7, 4, 9, 6), "seed")


def salad(cv):
    for box in ((2, 3, 8, 9), (7, 2, 13, 8), (10, 4, 15, 10)):
        cv.paint(ell(*box), "lettuce")
    bowl(cv, "soil", "lettuce")
    for x, y in ((5, 6), (11, 7)):
        cv.paint(ell(x - 1, y - 1, x + 1, y + 1), "tomato")


DISHES = (("tomato_soup", tomato_soup), ("buttered_corn", buttered_corn), ("warm_salad", salad))


def pan_soup(cv, frame):
    cv.paint(ell(1, 1, 14, 5), "tomato")
    for x, y in (((4, 2), (9, 3), (12, 2)) if frame == 0 else ((5, 3), (8, 2), (11, 3))):
        dots(cv, [(x, y), (x + 1, y)], "tomato", 0)


def pan_corn(cv, frame):
    cv.paint(ell(1, 1, 14, 5), "corn")
    for x in (4, 7, 10):
        dots(cv, [(x, 2), (x + 1, 4)], "corn", 2 if frame == 0 else 3)


def pan_salad(cv, frame):
    for box in ((1, 1, 6, 5), (5, 0, 10, 4), (9, 1, 14, 5)):
        cv.paint(ell(*box), "lettuce")
    for x in ((4, 11) if frame == 0 else (7, 12)):
        cv.paint(ell(x - 1, 2, x + 1, 4), "tomato")


PANS = (("soup", pan_soup), ("corn", pan_corn), ("salad", pan_salad))


def can_find(cv):                                 # 16 x 16: the inventory picture
    cv.paint(line([(6, 4), (10, 2), (13, 4), (13, 8)], 1), "brass", shade=False)
    cv.paint(line([(7, 11), (3, 6)], 2), "tin")
    cv.paint(poly((0, 4), (2, 2), (5, 5), (3, 7)), "brass")
    cv.paint(rect(6, 7, 13, 14), "tin")
    cv.px[line([(6, 9), (13, 9)])] = col("brass", 1)


def write_parts(out):
    def save(name, px):
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))

    for name, _ in CROPS:
        for stage in range(5):
            save(f"plant_{name}_{stage:02d}", plant(name, stage))
    for name, draw in PICKS:
        save(f"ingredient_{name}_00", cut(draw, 16, 16))
    save("plant_can_00", cut(can, 24, 16))                        # grip CAN_GRIP, water from CAN_SPOUT
    save("find_watering_can_00", cut(can_find, 16, 16))
    for name, draw in DISHES:
        save(f"food_{name}_00", cut(draw, 17, 17))
    for name, draw in PANS:
        for f in range(2):
            save(f"cook_{name}_{f:02d}", cut(draw, 16, 6, f))


# ---- the sheet -------------------------------------------------------------------------------------------------------------------

def sheet(path):
    BG, INK = "3b4354", (236, 226, 207, 255)
    W_ = 2200
    rows = []                                                      # (height, [(x, y, picture)], [(x, y, words)])

    def row(title, cells, k, gap=30):
        x, pics, words, tall = 16, [], [(16, 6, title)], 0
        for label, px in cells:
            big = lf.big(np.ascontiguousarray(px), k)
            pics.append((x, 24, big))
            words.append((x, 28 + big.shape[0], label))
            x += max(big.shape[1], 7 * len(label)) + gap
            tall = max(tall, big.shape[0])
        rows.append((tall + 52, pics, words))

    row("ON THE TASKBAR: seed patch / she waters it / it grows as she watches / picked",
        [("1 patch", scene("tomato", 0)), ("2 water", scene("tomato", 0, "water")), ("3 shoot", scene("tomato", 1)),
         ("4 growing", scene("tomato", 2)), ("5 ripe", scene("tomato", 3)), ("6 pick", scene("tomato", 4, "pick"))], 3, 16)
    row("the same at game size (the free stretch of a 40 px taskbar)",
        [("patch", scene("corn", 0)), ("water", scene("corn", 0, "water", 3)), ("ripe corn", scene("corn", 3)),
         ("ripe wheat", scene("wheat", 3)), ("ripe lettuce", scene("lettuce", 3)), ("pick", scene("lettuce", 4, "pick"))], 2, 24)
    for name, _ in CROPS:
        row(name + ": patch, shoot, growing, ripe, after picking",
            [(label, plant(name, i)) for i, label in enumerate(("patch", "shoot", "growing", "ripe", "picked"))], 7, 50)
    row("what goes into her ingredients", [(n, cut(d, 16, 16)) for n, d in PICKS], 7, 60)
    row("the watering can (forged; the inventory picture and the one in her hand)", [("watering can", cut(can, 24, 16))], 7)

    total = sum(r[0] for r in rows)
    img = np.zeros((total, W_, 4), dtype=np.uint8)
    img[...] = (*rgb(BG), 255)
    y = 0
    for h, pics, _ in rows:
        for x, dy, pic in pics:
            lf.over(img, pic, x, y + dy)
        y += h
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    y = 0
    for h, _, words in rows:
        for x, dy, text in words:
            d.text((x, y + dy), text, fill=INK)
        y += h
    im.save(path)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    write_parts(out_dir)
    if "--sheet" in sys.argv:
        sheet(os.path.join(out_dir, "plants_sheet.png"))
        print("wrote", os.path.join(out_dir, "plants_sheet.png"))
