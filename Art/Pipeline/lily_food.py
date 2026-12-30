"""The food she finds in the dumpster (16 x 16 or smaller). The seagull that goes for it is in lily_birds.py.
Usage: python -I lily_food.py <out_dir>  -> food_<id>_00.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_base2 as lb
from lily_pixels import MAT, Canvas, ell, line, poly, rect, rgb

MAT.update({
    "grape": ("b48ae8", "8a55c8", "5f3596", "2c1650"),
    "bread": ("f4cd8a", "d89c4e", "a86c2c", "5c3812"),
    "apple": ("ff8068", "dc3c30", "a4241e", "520c0a"),
    "green": ("7be89a", "2fb860", "1b7d42", "0f4a28"),
    "cheese": ("ffe97a", "f4c431", "c4941a", "6e4e06"),
    "carton": ("f4645a", "d42c28", "98181a", "4c0808"),
    "fry": ("fff0a0", "f8cc48", "c8921c", "70500a"),
    "icing": ("ffc4d6", "f68aae", "c4587e", "6e2440"),
    "gull": ("ffffff", "f0f2f6", "c4cad6", "5a6172"),
})


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


def dots(cv, pts, mat, tone=1):
    for x, y in pts:
        cv.px[y, x] = col(mat, tone)


def grapes(cv):
    for x, y in ((5, 5), (9, 5), (7, 8), (3, 8), (11, 8), (5, 11), (9, 11), (7, 13)):
        cv.paint(ell(x - 2, y - 2, x + 2, y + 2), "grape")
    cv.px[line([(7, 3), (9, 1)])] = col("green", 2)


def crust(cv):
    cv.paint(poly((2, 6), (5, 3), (11, 3), (14, 6), (13, 12), (3, 12)), "bread")
    cv.paint(rect(5, 6, 11, 10), "cheese", outline=False, shade=False)


def apple(cv):
    cv.paint(ell(2, 4, 9, 13) | ell(6, 4, 13, 13), "apple")
    cv.px[line([(8, 5), (8, 2)])] = col("bread", 3)
    cv.paint(ell(9, 1, 12, 4), "green")


def cheese(cv):
    cv.paint(poly((2, 8), (13, 3), (13, 12), (2, 12)), "cheese")
    for x, y in ((5, 10), (10, 7), (11, 11)):
        cv.paint(ell(x - 1, y - 1, x + 1, y + 1), "fry", outline=False, shade=False)
        dots(cv, [(x, y)], "cheese", 3)


def sandwich(cv):
    cv.paint(poly((2, 12), (8, 2), (14, 12)), "bread")
    cv.px[line([(3, 10), (13, 10)])] = col("green", 1)
    cv.px[line([(3, 11), (13, 11)])] = col("apple", 1)


def fries(cv):
    for x, top in ((4, 3), (6, 1), (8, 3), (10, 1), (12, 4)):
        cv.paint(rect(x - 0, top, x, 9), "fry")
    cv.paint(poly((2, 7), (6, 9), (10, 9), (14, 7), (12, 14), (4, 14)), "carton")
    cv.px[11, 6:11] = col("fry", 1)


def pizza(cv):
    cv.paint(poly((2, 4), (14, 4), (8, 14)), "cheese")
    cv.paint(rect(2, 2, 14, 4), "bread")
    for x, y in ((6, 7), (10, 7), (8, 10)):
        cv.paint(ell(x - 1, y - 1, x + 1, y + 1), "apple", outline=False, shade=False)


def cake(cv):
    cv.paint(poly((2, 7), (14, 5), (14, 12), (2, 13)), "bread")
    cv.px[line([(3, 10), (13, 9)])] = col("icing", 1)
    cv.paint(poly((2, 6), (8, 3), (14, 4), (14, 6), (2, 8)), "icing")
    cv.paint(ell(7, 1, 10, 4), "apple")


def fortune_cookie(cv):
    # folded over on itself: a crescent with a pinched middle, and the slip of paper peeping out
    cv.paint(poly((10, 7), (15, 3), (15, 5), (12, 9)), "gull", shade=False)
    cv.paint(poly((1, 7), (4, 4), (7, 5), (8, 8), (9, 5), (12, 4), (14, 7), (12, 12), (8, 13), (4, 12)), "bread")
    cv.px[line([(8, 8), (8, 12)])] = col("bread", 2)
    cv.px[line([(3, 7), (5, 6)])] = col("bread", 0)


FOODS = {"fortune_cookie": fortune_cookie, "grapes": grapes, "crust": crust, "apple": apple, "cheese": cheese, "sandwich": sandwich,
         "fries": fries, "pizza": pizza, "cake": cake}


def picture(draw, size, *args):
    cv = Canvas()
    draw(cv, *args)
    return Image.fromarray(np.ascontiguousarray(cv.px[:size, :size]), "RGBA")


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, draw in FOODS.items():
        picture(draw, 16).save(os.path.join(out, f"food_{name}_00.png"))
