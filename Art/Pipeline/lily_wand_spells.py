"""What the special wands (lily_wands.py) send: small pictures the game flies and scatters (src/Body/DartWindow.Wands.cs). wandspell_<what>_NN.png:
bird (4, wings), tangle (4, a ball of vine rolling), wrap (3, the vine closing round the pointer), leaf, star (2), heart, flake, mint (4, turning),
crumb (3), card (4, turning over), flower (3 colours), smoke (4). Snakes, tails and embers are drawn by the game itself.
Usage: python -I lily_wand_spells.py <out_dir> [--sheet]"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_hook as lh
from lily_arsenals import curve, path, shape
from lily_arsenals2 import relief, tube
import lily_finds  # (first: it and lily_wands need each other)
from lily_wands import flower
from lily_weapons2 import disc, line, rect

lh.MAT.update({"wz_smoke": ("e8e4f4", "b8b0cc", "80789c", "3c3652")})


def bird(i):
    """A little bird made of fire, flying left: wings up, level, down, level."""
    a = lh.Art(25, 23)
    c = 12
    relief(a, shape(a, curve((4, c - 1), (10, c + 4), (17, c), 12) + curve((17, c), (10, c - 4), (4, c - 1), 12)), "wz_ember")       # body
    for dy in (-2, 0, 2):                                                             # three tail feathers
        path(a, curve((15, c), (19, c + dy), (23, c + 2 * dy + 1), 8), "wz_red" if dy else "wz_ember", 1)
    disc(a, 5, c - 2, 2, "wz_ember", 1), a.put(4, c - 3, "wz_ember", 0), a.put(2, c - 2, "wz_red", 1), a.put(1, c - 2, "wz_red", 1)      # head, beak
    path(a, [(6, c - 5), (8, c - 6)], "wz_red", 1), a.put(4, c - 2, "wz_red", 3)
    lift = (-9, -4, 8, -3)[i]
    wing = shape(a, curve((8, c - 1), (9, c + lift * 0.8), (15, c + lift), 10) + curve((18, c + lift * 0.8), (15, c + lift * 0.3), (13, c), 8))
    relief(a, wing, "wz_red")
    path(a, curve((8, c - 1), (9, c + lift * 0.8), (15, c + lift), 10), "wz_ember", 1)
    return a


def tangle(i):
    """A ball of vine, rolling."""
    a = lh.Art(17, 17)
    c, t = 8, i * math.pi / 2
    disc(a, c, c, 5.4, "wz_leaf", 2)
    for k in range(3):
        q = t + k * 2.1
        p = [(c + 5.2 * math.cos(q), c + 5.2 * math.sin(q)), (c + 2.5 * math.cos(q + 1.2), c + 2.5 * math.sin(q + 1.2)), (c + 5.2 * math.cos(q + 2.6), c + 5.2 * math.sin(q + 2.6))]
        path(a, curve(*p, 10), "wz_leaf", 1)
        path(a, curve(*p, 10)[2:6], "wz_leaf", 0)
    for k in range(3):                                                              # leaves that stick out
        q = t + 0.7 + k * 2.09
        relief(a, shape(a, [(c + 4 * math.cos(q - 0.4), c + 4 * math.sin(q - 0.4)), (c + 7.4 * math.cos(q), c + 7.4 * math.sin(q)), (c + 4 * math.cos(q + 0.4), c + 4 * math.sin(q + 0.4))]), "wz_leaf")
    return a


def wrap(i):
    """The vine round the pointer, more of it each picture; its middle stays open so the pointer shows."""
    a = lh.Art(33, 33)
    c = 16
    yy, xx = np.mgrid[0:33, 0:33]
    turn = (np.degrees(np.arctan2(yy - c, xx - c)) + 360) % 360
    far = np.hypot(xx - c, (yy - c) * 1.1)
    for k, (r, start, span) in enumerate(((9.5, 200, 330), (12, 20, 300), (9.5, 60, 200))[:i + 1]):
        wob = r + 1.4 * np.sin(np.radians(turn * 4 + k * 90))
        relief(a, (np.abs(far - wob) < 1.3) & ((turn - start) % 360 < span), "wz_leaf" if k != 1 else "wz_vine")
    for k in range(2 + 2 * i):
        q = math.radians(40 + k * 67)
        x, y = c + 11.5 * math.cos(q), c + 10.5 * math.sin(q)
        ox, oy = math.cos(q), math.sin(q)
        relief(a, shape(a, [(x - oy * 2, y + ox * 2), (x + ox * 4, y + oy * 4), (x + oy * 2, y - ox * 2)]), "wz_leaf")
    return a


def leaf(i):
    a = lh.Art(9, 7)
    relief(a, shape(a, [(1, 4), (3, 1), (7, 1), (6, 4), (3, 5)]), "wz_leaf"), line(a, [(2, 4), (5, 2)], "wz_leaf", 0)
    return a


def star(i):
    a = lh.Art(15, 15)
    R = (6, 4.6)[i]
    m = shape(a, [(7 + (R if k % 2 == 0 else R * 0.48) * math.cos(math.radians(-90 + 36 * k)), 7 + (R if k % 2 == 0 else R * 0.48) * math.sin(math.radians(-90 + 36 * k))) for k in range(10)])
    relief(a, m, "wz_gold"), disc(a, 7, 7, 1.2, "wz_gold", 0)
    return a


def bitmap(rows, mat):
    a = lh.Art(len(rows[0]) + 2, len(rows) + 2)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                a.put(x + 1, y + 1, mat, int(ch))
    return a


def heart(i):
    return bitmap((".01.11.", "0011111", "1111112", "1111122", ".11122.", "..122..", "...2..."), "wz_pink")


def flake(i):
    return bitmap(("...0...", ".0.1.0.", "..111..", "0110110", "..111..", ".0.1.0.", "...0..."), "wz_frost")


def mint(i):
    """A round peppermint, its red swirl turning."""
    a = lh.Art(15, 15)
    disc(a, 7, 7, 5.6, "wz_white", 1)
    for y in range(15):
        for x in range(15):
            r = math.hypot(x - 7, y - 7)
            if a.mat[y, x] and r > 1.2 and (math.degrees(math.atan2(y - 7, x - 7)) + r * 9 + i * 30) % 120 < 58:
                a.put(x, y, "wz_red", 1)
            if a.mat[y, x] and r > 4.6:
                a.tone[y, x] = 0 if x + y < 11 else 2 if x + y > 17 else 1
    return a


def crumb(i):
    return bitmap(((".00", "011", "12."), ("00.", "112"), ("01", "12"))[i], "wz_red" if i == 1 else "wz_white")


def card(i):
    """A playing card turning over as it flies: face (a red gem), side on, back (with a claw's three lines), side on."""
    a = lh.Art(13, 17)
    w = (4, 2, 4, 2)[i]
    if i % 2:
        rect(a, [6 - 1, 2, 6 + 1, 14], "wz_white", 1), line(a, [(5, 2), (5, 14)], "wz_white", 0), line(a, [(7, 2), (7, 14)], "wz_red" if i == 3 else "wz_white", 2)
        return a
    rect(a, [6 - w, 2, 6 + w, 14], "wz_white" if i == 0 else "wz_red", 1)
    line(a, [(6 - w, 2), (6 + w, 2)], "wz_white", 0), line(a, [(6 - w, 2), (6 - w, 14)], "wz_white", 0), line(a, [(6 + w, 3), (6 + w, 14)], "wz_white", 2), line(a, [(6 - w, 14), (6 + w, 14)], "wz_white", 2)
    if i == 0:
        a.fill(shape(a, [(6, 5), (8, 8), (6, 11), (4, 8)]), "wz_red", 1), a.put(5, 7, "wz_red", 0), a.put(3, 4, "wz_red", 1), a.put(9, 12, "wz_red", 1)
    else:
        for x in (4, 6, 8):
            line(a, [(x, 6), (x - 1, 11)], "wz_gold", 1)
    return a


def bloom(i):
    a = lh.Art(9, 9)
    flower(a, 4, 4, ("wz_red", "wz_spark", "wz_gold")[i], ("wz_gold", "wz_gold", "wz_red")[i])
    return a


def smoke(i):
    """A puff that opens and thins."""
    a = lh.Art(29, 25)
    grow = (3, 5.5, 7.5, 9)[i]
    for k in range(6):
        q = k * 1.05 + 0.4
        r = (3, 3.6, 3, 1.6)[i] * (1 if k % 2 else 0.8)
        m = a.mask("ellipse", [round(14 + grow * math.cos(q) - r), round(12 + grow * 0.75 * math.sin(q) - r), round(14 + grow * math.cos(q) + r), round(12 + grow * 0.75 * math.sin(q) + r)])
        relief(a, m, "wz_smoke")
    if i == 0:
        disc(a, 14, 12, 3, "wz_smoke", 0)
    return a


PICTURES = {"bird": (bird, 4), "tangle": (tangle, 4), "wrap": (wrap, 3), "leaf": (leaf, 1), "star": (star, 2), "heart": (heart, 1), "flake": (flake, 1),
            "mint": (mint, 4), "crumb": (crumb, 3), "card": (card, 4), "flower": (bloom, 3), "smoke": (smoke, 4)}


def pictures():
    for name, (fn, n) in PICTURES.items():
        for i in range(n):
            yield f"wandspell_{name}_{i:02d}", fn(i).render()


def write(out):
    for name, px in pictures():
        Image.fromarray(px, "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, im, x, y, tall = 6, Image.new("RGBA", (1240, 700), (59, 67, 84, 255)), 10, 10, 0
    for name, px in pictures():
        p = Image.fromarray(px).resize((px.shape[1] * z, px.shape[0] * z), Image.NEAREST)
        if x + p.width > 1230:
            x, y, tall = 10, y + tall + 10, 0
        im.alpha_composite(p, (x, y))
        x, tall = x + p.width + 10, max(tall, p.height)
    im.crop((0, 0, 1240, y + tall + 10)).save(os.path.join(out, "wand_spells.png"))


if __name__ == "__main__":
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
