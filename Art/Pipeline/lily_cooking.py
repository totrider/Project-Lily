"""Cooking: what she finds to cook with (16 x 16), the frying pan (as a find and side view in her hand), the pancake in the
pan, the little campfire and the finished dishes. Usage: python -I lily_cooking.py <out_dir>
-> ingredient_<id>_00.png, food_pancakes_00.png, food_waffles_00.png, find_frying_pan_00.png, cook_pan_00.png, cook_cake_00.png (batter),
   cook_cake_01.png (golden), cook_fire_00..03.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from lily_pixels import MAT, Canvas, ell, line, poly, rect, rgb

MAT.update({
    "sack": ("fbf0d4", "e6d2a4", "bfa574", "6a5430"),
    "egg": ("ffffff", "f6e8d0", "d4bc94", "7a6244"),
    "milk": ("ffffff", "eef4fa", "c2d2e4", "55657c"),
    "lid": ("7cc4ff", "3f8fe0", "2862a8", "123258"),
    "butter": ("fff4a0", "f8d848", "c8a01c", "6e5406"),
    "wrap": ("e8eef4", "b8c4d2", "8492a4", "3a4656"),
    "grip": ("b07a48", "85542c", "5c371a", "2c1808"),
    "batter": ("fff6c8", "f8e498", "dcc068", "8a6c28"),
    "cake": ("f8c468", "d8902c", "a86418", "5a3008"),
    "syrup": ("d88430", "a85810", "783a06", "421c02"),
    "flame": ("fff2a0", "ffb428", "ec5c14", "8c2204"),
    "log": ("a8744a", "7c5030", "54321c", "28160a"),
})


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


def flour(cv):
    cv.paint(poly((4, 4), (12, 4), (14, 14), (2, 14)), "sack")
    cv.paint(rect(5, 2, 11, 4), "sack")
    cv.px[5, 5:12] = col("grip", 1)
    cv.paint(ell(6, 8, 10, 12), "batter", outline=False, shade=False)


def egg(cv):
    cv.paint(ell(4, 3, 12, 14) | ell(5, 2, 11, 10), "egg")
    cv.px[6, 6] = col("egg", 0)


def milk(cv):
    cv.paint(poly((6, 3), (10, 3), (12, 6), (12, 14), (4, 14), (4, 6)), "milk")
    cv.paint(rect(6, 1, 10, 3), "lid")
    cv.paint(rect(5, 8, 11, 11), "lid", outline=False, shade=False)


def butter(cv):
    cv.paint(poly((2, 7), (10, 5), (14, 7), (14, 11), (6, 13), (2, 11)), "butter")
    cv.paint(poly((8, 6), (10, 5), (14, 7), (14, 11), (10, 12), (8, 9)), "wrap")


# the pan is set out pixel by pixel: O iron line, r rim, m lit iron, b iron, s shade, i the inside, w a shine on it,
# K wood line, G lit wood, g wood, d dark wood
PAN_PIXELS = {"O": "17171f", "r": "b8bece", "m": "7d8496", "b": "5c6172", "s": "3c4050", "i": "343846", "w": "555b6e",
              "K": "2c1808", "G": "c08a54", "g": "92602f", "d": "643c1c"}

PAN_FIND = (
    ".............KK.",
    "............KGGK",
    "...........KGgdK",
    "..........KGgdK.",
    ".........KGgdK..",
    "....OOOOOOmdK...",
    "..OOrrrrrrmOO...",
    ".OrriiiiiirrrO..",
    "OrriwwiiiiiirrO.",
    "OriwiiiiiiiiimO.",
    "OriiiiiiiiiiimO.",
    "OmriiiiiiiiirmO.",
    "ObmrrrrrrrrrmsO.",
    ".ObbbbbbbbbbsO..",
    "..OOssssssssOO..",
    "....OOOOOOOO....")

# seen from the side and a little above, the bowl to the left, the handle's end (her fist) to the right
PAN_SIDE = (
    "...OOOOOOOOOOO",
    "OOOrrrrrrrrrrrOOO",
    "OrriiiiiiiiiiirrrOOKKKKKKK",
    "OrrwwwiiiiiiirrrrmmGGGGGGGK",
    "OmmrrrrrrrrrrrmmmOOggggggdK",
    ".ObbbbbbbbbbbbbO..dKKKKKKK",
    "..OssssssssssO",
    "...OOOOOOOOOO")


def pixels(cv, rows):
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                cv.px[y, x] = (*rgb(PAN_PIXELS[c]), 255)


def pan_find(cv):
    pixels(cv, PAN_FIND)


def pan_side(cv):
    pixels(cv, PAN_SIDE)


def cake(cv, mat):
    cv.paint(ell(1, 0, 14, 4), mat)


def fire(cv, frame):
    tips = [((5, 4), (9, 1), (13, 5)), ((6, 2), (10, 4), (13, 3)), ((4, 5), (8, 2), (12, 1)), ((5, 3), (10, 0), (14, 6))][frame]
    for (tx, ty), cx in zip(tips, (6, 9, 12)):
        cv.paint(poly((cx - 3, 12), (tx, ty + 1), (cx + 3, 12)), "flame", outline=False, shade=False)
    cv.px[cv.px[..., 3] > 0] = col("flame", 2)
    for (tx, ty), cx in zip(tips, (6, 9, 12)):
        cv.paint(poly((cx - 2, 12), ((tx + cx) // 2, ty + 4), (cx + 2, 12)), "flame", outline=False, shade=False)
    cv.paint(ell(6, 8, 12, 13), "batter", outline=False, shade=False)
    cv.paint(poly((1, 11), (4, 10), (17, 14), (15, 16)), "log")
    cv.paint(poly((1, 14), (3, 16), (17, 11), (15, 10)), "log")


def stack(cv):
    cv.paint(ell(1, 12, 15, 15), "wrap")
    for y in (10, 8, 6):
        cv.paint(ell(2, y - 1, 14, y + 3), "cake")
    cv.paint(rect(6, 4, 10, 6), "butter")
    for x, y in ((4, 7), (4, 8), (12, 7), (12, 8), (12, 9)):
        cv.px[y, x] = col("syrup", 1)


def waffles(cv):
    cv.paint(ell(0, 12, 16, 16), "wrap")
    cv.paint(rect(2, 4, 14, 14), "cake")
    for x in (5, 8, 11):
        cv.px[6:13, x] = col("cake", 0)
    for y in (6, 9, 12):
        cv.px[y, 3:14] = col("cake", 0)
    for x in (4, 7, 10, 13):
        for y in (7, 8, 10, 11):
            cv.px[y, x - 1:x + 1] = col("cake", 2)
    cv.paint(rect(6, 2, 10, 5), "butter")
    for x, y in ((6, 6), (6, 7), (9, 6), (10, 6), (10, 7), (10, 8)):
        cv.px[y, x] = col("syrup", 1)


def picture(draw, w, h, *args):
    cv = Canvas()
    draw(cv, *args)
    return Image.fromarray(np.ascontiguousarray(cv.px[:h, :w]), "RGBA")


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)

    def save(name, image):
        image.save(os.path.join(out, name + ".png"))

    for name, draw in (("flour", flour), ("egg", egg), ("milk", milk), ("butter", butter)):
        save(f"ingredient_{name}_00", picture(draw, 16, 16))
    save("food_pancakes_00", picture(stack, 17, 17))
    save("food_waffles_00", picture(waffles, 17, 17))
    save("find_frying_pan_00", picture(pan_find, 16, 16))
    save("cook_pan_00", picture(pan_side, 27, 8))
    save("cook_cake_00", picture(cake, 16, 6, "batter"))
    save("cook_cake_01", picture(cake, 16, 6, "cake"))
    for f in range(4):
        save(f"cook_fire_{f:02d}", picture(fire, 19, 18, f))
