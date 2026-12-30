"""Her signposts. The travelling shop's: six designs, of which the user picked A, the hanging coin (CHOSEN). The one she leaves
while she is out on an expedition: designs that match it, with room for the squares that count what is in her sack. All original pixel art, at her own pixel size, lit from the
upper left; the bottom row stands on the ground. The coin on them is her currency's (lily_drack).
Usage: python -I lily_shop_sign.py <out_dir>   -> shop_signs.png, expedition_signs.png (enlarged, and at game size beside her)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw

import lily_drack as ld

W, H = 64, 72
G = H - 1                       # the ground row
COLUMNS, ROOM, FOUND = 6, 12, 7  # the expedition sign's squares: to a row, in all, and lit on the sheet

# highlight, base, shade, line
MAT = {
    "wood": ("#d9a868", "#a87442", "#744a28", "#33200f"),
    "dark": ("#94653c", "#6b4527", "#482c18", "#22140a"),
    "pale": ("#f2d9a4", "#d8b377", "#a67f4a", "#4a3218"),
    "red": ("#f0705a", "#c93a34", "#8d2229", "#430d14"),
    "cream": ("#fff6dc", "#ead9b0", "#bda678", "#54421f"),
    "teal": ("#6fd0c4", "#2f9490", "#1d6268", "#0c2f36"),
    "gold": ld.METALS["gold"],
    "iron": ("#a9b0bd", "#6c7482", "#444a57", "#1d2028"),
    "stone": ("#b9bcc6", "#878c9a", "#5c6070", "#2a2c38"),
    "slate": ("#4d5a5e", "#364145", "#283134", "#15191b"),
    "moss": ("#a6cf5e", "#6c9c3c", "#456b2a", "#1f3414"),
    "leather": ("#c98a58", "#96592f", "#66391c", "#2c160a"),
    "violet": ("#e6c2ff", "#a767ea", "#6a36ad", "#2f1458"),
    "glow": ("#fffbd8", "#ffd966", "#f0a030", "#6e3a08"),
}


def rect(x0, y0, x1, y1):
    return {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}


def disc(cx, cy, r, ry=None):
    ry = ry or r
    return {(x, y) for y in range(int(cy - ry) - 1, int(cy + ry) + 2) for x in range(int(cx - r) - 1, int(cx + r) + 2)
            if ((x - cx) / r) ** 2 + ((y - cy) / ry) ** 2 <= 1}


def poly(*pts):
    im = Image.new("1", (W, H))
    ImageDraw.Draw(im).polygon(pts, fill=1)
    return {(x, y) for y in range(H) for x in range(W) if im.getpixel((x, y))}


def bar(x0, y0, x1, y1, thick):
    """A slanting beam, the same height in every column."""
    return {(x, round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)) + t) for x in range(x0, x1 + 1) for t in range(thick)}


class Sign:
    def __init__(self):
        self.img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def put(self, pts, mat, tone):
        c = ld.rgba(MAT[mat][tone])
        for x, y in pts:
            if 0 <= x < W and 0 <= y < H:
                self.img.putpixel((x, y), c)

    def part(self, mask, mat, line=True, wide=1):
        """A solid piece: outline round it, light along its upper left, shade along its lower right (wide px)."""
        if line:
            self.put({(x + i, y + j) for x, y in mask for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - mask, mat, 3)
        self.put(mask, mat, 1)
        self.put({(x, y) for x, y in mask if any((x + k, y) not in mask or (x, y + k) not in mask for k in range(1, wide + 1))}, mat, 2)
        self.put({(x, y) for x, y in mask if (x, y - 1) not in mask or ((x - 1, y) not in mask and (x, y + 1) in mask)}, mat, 0)

    def grain(self, mat, *runs):
        for x, y, n in runs:
            self.put(rect(x, y, x + n - 1, y), mat, 2)

    def knot(self, mat, x, y):
        self.put({(x, y), (x + 1, y)}, mat, 3)

    def nail(self, *pts):
        for x, y in pts:
            self.put({(x, y)}, "iron", 0)
            self.put({(x + 1, y + 1)}, "dark", 2)

    def coin(self, cx, cy, metal="gold"):
        self.img.alpha_composite(ld.big_coin(metal), (cx - 9, cy - 9))

    def small(self, x, y, metal="gold", turn=0):
        self.img.alpha_composite(ld.small_coins(metal)[turn], (x, y))

    def chain(self, x, y0, y1):
        for y in range(y0, y1 + 1):
            self.put({(x, y)}, "iron", 0 if (y - y0) % 3 == 0 else 1)
            self.put({(x - 1, y), (x + 1, y)} if (y - y0) % 3 == 1 else set(), "iron", 3)

    def post(self, x0, x1, y0, mat="wood"):
        self.part(rect(x0, y0, x1, G), mat)
        for y in range(y0 + 5, G - 3, 9):
            self.put(rect(x0 + 1 + (y // 9) % 2, y, x0 + 1 + (y // 9) % 2, y + 3), mat, 2)

    def grass(self, *xs):
        for x, h in xs:
            self.put(rect(x, G - h + 1, x, G), "moss", 1)
            self.put({(x, G - h + 1)}, "moss", 0)
            self.put({(x + 1, G), (x + 1, G - 1)}, "moss", 2)

    def lantern(self, x, y):
        """Hung with its ring at (x, y): 7 wide, 12 high."""
        self.put({(x, y), (x, y + 1)}, "iron", 1)
        self.part(rect(x - 2, y + 5, x + 2, y + 10), "glow")
        self.put(rect(x - 1, y + 6, x, y + 9), "glow", 0)
        self.part(poly((x - 3, y + 4), (x, y + 2), (x + 3, y + 4)), "iron")
        self.part(rect(x - 3, y + 11, x + 3, y + 11), "iron")


def hanging():
    """A: an inn sign; a round board with the coin swings from an iron-braced arm."""
    s = Sign()
    s.part(bar(21, 27, 31, 17, 3), "dark")                           # the brace
    s.post(15, 20, 7)
    s.part(rect(13, 5, 22, 7), "dark")
    s.part(rect(10, 12, 56, 16), "wood", wide=1)
    s.grain("wood", (24, 14, 7), (36, 13, 5), (46, 15, 6))
    s.part(rect(56, 11, 57, 17), "iron")
    s.nail((16, 14), (19, 14))
    for x in (31, 51):
        s.chain(x, 18, 25)
    s.part(disc(41, 38, 14.3), "dark")
    s.part(disc(41, 38, 11.8), "pale")
    s.coin(41, 38)
    for x, y in ((41, 25), (41, 51), (28, 38), (54, 38)):
        s.put({(x, y)}, "gold", 0)
    s.grass((10, 3), (12, 5), (24, 4), (26, 2))
    return s


def stall():
    """B: a tiny market stall; striped awning, the coin on its board, a shelf of wares."""
    s = Sign()
    for x in (9, 51):
        s.post(x, x + 3, 14)
    s.part(rect(13, 24, 50, 45), "pale")
    s.grain("pale", (16, 31, 9), (39, 28, 8), (17, 40, 7), (38, 37, 9), (41, 42, 6))
    s.put(rect(13, 34, 50, 34), "pale", 2)
    s.coin(32, 35)
    s.nail((14, 26), (48, 26), (14, 43), (48, 43))
    # the shelf and what stands on it
    s.part(rect(7, 60, 56, 62), "wood")
    s.part(disc(19, 56, 3.4), "red")
    s.part(rect(18, 50, 20, 52), "red", line=True)
    s.part(rect(18, 49, 20, 49), "pale")
    s.put({(18, 55), (18, 54)}, "cream", 0)
    s.part(poly((28, 53), (30, 50), (34, 50), (36, 53), (32, 58)), "teal")
    s.put({(31, 52), (30, 53), (32, 54)}, "teal", 0)
    s.part(rect(42, 53, 49, 59), "cream")
    s.put(rect(45, 53, 46, 59) | rect(42, 56, 49, 56), "red", 1)
    s.put({(44, 52), (47, 52), (45, 51), (46, 51)}, "red", 0)
    # the awning: seven stripes, wider at the bottom, a scalloped edge
    top, low = (12, 51), (4, 59)
    n = 7
    for i in range(n):
        a0, a1 = (top[0] + (top[1] - top[0]) * k / n for k in (i, i + 1))
        b0, b1 = (low[0] + (low[1] + 1 - low[0]) * k / n for k in (i, i + 1))
        m = {(x, y) for y in range(4, 17) for x in range(W)
             if a0 + (b0 - a0) * (y - 4) / 12 <= x < a1 + (b1 - a1) * (y - 4) / 12}
        m |= rect(round(b0), 17, round(b1) - 1, 18) | rect(round(b0) + 1, 19, round(b1) - 2, 20)
        mat = "red" if i % 2 == 0 else "cream"
        s.part(m, mat)
        s.put({(x, y) for x, y in m if y == 16}, mat, 2)
    s.part(rect(11, 2, 52, 3), "wood")
    return s


def pedlar():
    """C: a crooked plank with the coin, a lantern, and the pedlar's goods left at its foot."""
    s = Sign()
    s.post(30, 34, 5)
    s.part(poly((30, 5), (32, 2), (34, 5)), "wood")
    plank = {(x, y + round((x - 32) * -0.12)) for x, y in poly((9, 10), (52, 10), (59, 20), (52, 31), (9, 31), (12, 26), (9, 20), (12, 15))}
    s.part(plank, "wood")
    for x, y, k in ((14, 15, 8), (40, 14, 9), (15, 25, 6), (42, 26, 8), (44, 20, 5)):
        s.put({(x + i, y + round((x + i - 32) * -0.12)) for i in range(k)}, "wood", 2)
    s.knot("wood", 17, 22)
    s.coin(31, 20)
    s.nail((13, 14), (50, 26))
    s.part(rect(36, 34, 49, 35), "iron")
    s.lantern(47, 37)
    # crate
    s.part(rect(5, 52, 23, G), "pale")
    for y in (57, 64):
        s.put(rect(5, y, 23, y), "pale", 3)
    s.part(rect(5, 52, 7, G), "wood", line=False)
    s.part(rect(21, 52, 23, G), "wood", line=False)
    s.small(5, 43)
    s.small(15, 43, "silver")
    # sack
    s.part(disc(47, 65, 8.6, 6.6) & rect(0, 0, W, G), "leather", wide=2)
    s.part(poly((43, 57), (51, 57), (53, 54), (41, 54)), "leather")
    s.put(rect(43, 58, 51, 58), "red", 1)
    s.put({(52, 59), (53, 60), (52, 60)}, "red", 0)
    s.grass((26, 4), (28, 2), (36, 3), (59, 4), (61, 2))
    return s


def menhir():
    """D: an old standing stone with the coin set into it, carvings alight, crystals and moss at its foot."""
    s = Sign()
    stone = poly((17, G), (14, 50), (16, 26), (20, 12), (28, 5), (38, 4), (45, 11), (49, 27), (50, 48), (48, G))
    s.part(stone, "stone", wide=3)
    for x, y, k in ((21, 14, 4), (24, 13, 3), (40, 12, 3), (41, 57, 5), (43, 58, 3), (24, 62, 6)):
        s.put(rect(x, y, x + k - 1, y), "stone", 2)
    for p in ((38, 8), (39, 9), (39, 10), (40, 11), (19, 42), (20, 43), (20, 44), (21, 45)):
        s.put({p}, "stone", 3)
    hollow = disc(32, 29, 11.7)
    s.put(hollow, "stone", 3)
    s.put({(x, y) for x, y in hollow if (x + 1, y + 1) not in hollow or (x, y + 1) not in hollow}, "stone", 0)
    s.coin(32, 29)
    # three carvings, lit: a gem, claw marks, a key
    marks = [{(x, y) for y, row in enumerate(g.split()) for x, c in enumerate(row) if c == "#"} for g in (
        ".###. #...# #...# .#.#. ..#..", "#.#.# #.#.# #.#.# #.#.# .#.#.", ".##.. #..#. .##.. .#... .###.")]
    for i, mark in enumerate(marks):
        pts = {(20 + i * 9 + x, 48 + y) for x, y in mark}
        s.put({(x + a, y + b) for x, y in pts for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))}, "stone", 3)
        s.put(pts, "glow", 1)
    # moss on its shoulder and crystals at its foot
    moss = {(x, y) for x, y in stone if (x, y - 1) not in stone and x < 34} | {(x, y) for x, y in stone if (x, y - 2) not in stone and x in (20, 21, 22, 26, 27, 30)}
    s.put(moss, "moss", 1)
    s.put({p for p in moss if p[0] % 3 == 0}, "moss", 0)
    for x, h, lean, w in ((11, 20, -3, 3), (18, 13, 1, 2), (53, 16, 3, 3), (46, 10, -1, 2)):
        m = poly((x - w, G), (x - w + lean, G - h + 4), (x + lean, G - h), (x + w + lean, G - h + 4), (x + w, G))
        s.part(m, "violet")
        s.put({(x + round(lean * k / h), G - k) for k in range(2, h - 3)}, "violet", 0)
    s.grass((26, 3), (28, 2), (36, 3), (38, 5))
    return s


def chalkboard():
    """E: a cafe's folding chalkboard; the coin chalked on it, price tags on a string."""
    s = Sign()
    s.part(poly((43, 16), (47, 16), (59, G), (54, G)), "dark")       # the back leg
    s.part(rect(9, 14, 12, G), "wood"), s.part(rect(45, 14, 48, G), "wood")
    s.part(rect(9, 13, 48, 60), "wood")
    s.part(rect(13, 17, 44, 56), "slate")
    s.put(rect(14, 18, 43, 55), "slate", 1)
    s.put({(x, y) for x, y in rect(14, 18, 43, 55) if (x * 3 + y * 5) % 23 == 0 and (x + y) % 3}, "slate", 0)
    chalk = disc(28.5, 32, 10.4)
    s.put(ld.edge(chalk), "cream", 0)
    grid = ld.CLAW.strip("\n").split("\n")
    s.put({(24 + i, 28 + j) for j, r in enumerate(grid) for i, c in enumerate(r) if c == "#"}, "glow", 1)
    # three stars and a wavy line below
    for x in (18, 28, 38):
        s.put({(x, 48), (x - 1, 49), (x, 49), (x + 1, 49), (x, 50)}, "teal" if x == 28 else "red", 0)
    s.put({(x, 53 + (1 if (x // 2) % 2 else 0)) for x in range(17, 41)}, "cream", 1)
    # the top board, and tags hanging from it
    s.part(poly((7, 13), (10, 6), (20, 3), (37, 3), (47, 6), (50, 13)), "wood")
    s.grain("wood", (14, 8, 8), (33, 6, 7), (24, 11, 10))
    s.small(24, 4)
    for x, y, mat in ((5, 22, "cream"), (48, 25, "red")):
        s.put({(x + 2, k) for k in range(15, y)}, "cream", 0)
        s.part(poly((x, y + 2), (x + 2, y), (x + 4, y + 2), (x + 4, y + 9), (x, y + 9)), mat)
        s.put({(x + 2, y + 2)}, mat, 3)
        s.put({(x + 1, y + 5), (x + 2, y + 5), (x + 3, y + 5), (x + 1, y + 7), (x + 2, y + 7)}, mat, 3)
    return s


def purse():
    """F: a tall crook with a fat coin purse hanging from it, and a pennant."""
    s = Sign()
    ring = {p for p in disc(30.5, 18, 13.6) - disc(30.5, 18, 9.7) if p[1] <= 18 or p[0] > 38 and p[1] < 24}
    s.part(ring | rect(17, 17, 20, G), "dark")
    for y in range(48, G - 3, 9):
        s.put(rect(18, y, 18, y + 3), "dark", 2)
    s.put({p for p in ring if (p[0], p[1] - 1) not in ring and p[1] < 12}, "dark", 0)
    s.part(disc(41.5, 25, 2.4), "gold")
    # the pennant on the staff
    flag = poly((16, 31), (16, 43), (2, 41), (6, 37), (2, 33))
    s.part(flag, "red")
    s.put({(14, k) for k in range(32, 43)}, "gold", 1)
    for y in (30, 44):
        s.part(rect(16, y, 21, y), "gold")
    # the purse
    s.put({(41, 28), (42, 28), (41, 29), (42, 29)}, "iron", 1)
    s.part(poly((33, 31), (36, 34), (47, 34), (50, 31), (47, 30), (44, 32), (41, 30), (38, 32), (35, 30)), "leather")
    bag = disc(41.5, 50, 14, 12.4) | poly((36, 36), (47, 36), (53, 44), (30, 44))
    s.part(bag, "leather", wide=3)
    s.part(rect(35, 35, 48, 36), "gold")
    for x, y in ((31, 46), (31, 48), (32, 57), (34, 59), (51, 57), (49, 59)):
        s.put({(x, y)}, "cream", 1)                                  # stitches
    s.coin(41, 50)
    s.small(26, G - 8), s.small(33, G - 8, "copper", 1), s.small(51, G - 8, "silver")
    s.grass((12, 4), (14, 2), (22, 5), (24, 3))
    return s


CHOSEN = hanging


# ---- the sign she leaves while she is out: the same post, cap, woods, nails and grass ----

PAW = """
....##....
.#..##..#.
.##.##.##.
.##.##.##.
..........
...####...
..######..
..######..
...#..#...
"""


def cells(grid, x, y):
    return {(x + i, y + j) for j, r in enumerate(grid.strip("\n").split("\n")) for i, c in enumerate(r) if c == "#"}


def paw(s, x, y):
    """Her footprint burnt into pale wood."""
    pts = cells(PAW, x, y)
    s.put({(a + 1, b + 1) for a, b in pts} - pts, "pale", 0)
    s.put(pts, "dark", 3)


def tally(s, x, y, found, room=ROOM, columns=COLUMNS):
    """The squares for what is in her sack, let into the wood; gold = found. The game draws these itself."""
    for i in range(room):
        a, b = x + i % columns * 4, y + i // columns * 4
        s.put(rect(a, b, a + 4, b + 4), "dark", 3)
        s.put(rect(a + 1, b + 1, a + 3, b + 3), "gold" if i < found else "dark", 1)
        s.put({(a + 1, b + 1)}, "gold" if i < found else "dark", 0)


def staff(s, x=29):
    s.post(x, x + 5, 7)
    s.part(rect(x - 2, 5, x + 7, 7), "dark")


def trail_arrow():
    """1: one broad arrow, framed like the coin's board, her footprint on it; the squares on a plank below."""
    s = Sign()
    staff(s)
    s.part(poly((8, 12), (48, 12), (59, 22), (48, 32), (8, 32)), "dark")
    s.part(poly((11, 15), (47, 15), (54, 22), (47, 29), (11, 29)), "pale")
    s.grain("pale", (13, 18, 6), (35, 17, 8), (14, 26, 7), (38, 26, 7), (42, 21, 5))
    for p in ((9, 22), (30, 13), (30, 31), (57, 22)):
        s.put({p}, "gold", 0)
    paw(s, 26, 18)
    wide, high = COLUMNS * 4 + 1, (ROOM + COLUMNS - 1) // COLUMNS * 4 + 1
    x = 32 - wide // 2
    s.part(rect(x - 3, 38, x + wide + 2, 38 + high + 5), "wood")
    s.nail((x - 2, 39), (x + wide, 39))
    tally(s, x, 41, FOUND)
    s.grass((24, 4), (26, 2), (37, 3), (39, 5))
    return s


def hanging_plank():
    """2: the shop sign's twin; the same arm, with a square board on the chains, footprint above and squares below."""
    s = Sign()
    s.part(bar(21, 27, 28, 20, 3), "dark")
    s.post(15, 20, 7)
    s.part(rect(13, 5, 22, 7), "dark")
    s.part(rect(10, 12, 58, 16), "wood")
    s.grain("wood", (24, 14, 7), (36, 13, 5), (46, 15, 6))
    s.part(rect(58, 11, 59, 17), "iron")
    s.nail((16, 14), (19, 14))
    for x in (31, 53):
        s.chain(x, 18, 24)
    high = (ROOM + COLUMNS - 1) // COLUMNS * 4 + 1
    s.part(rect(26, 25, 58, 43 + high), "dark")
    s.part(rect(28, 27, 56, 41 + high), "pale")
    s.grain("pale", (30, 30, 5), (49, 33, 5), (30, 37, 6))
    paw(s, 37, 29)
    tally(s, 42 - COLUMNS * 2, 40, FOUND)
    s.grass((10, 3), (12, 5), (24, 4), (26, 2))
    return s


def bundle():
    """3: a smaller arrow, and her travelling bundle and the squares under it."""
    s = Sign()
    staff(s, 20)
    s.part(poly((6, 12), (42, 12), (52, 21), (42, 30), (6, 30), (9, 21)), "wood")
    s.grain("wood", (12, 15, 7), (36, 15, 6), (13, 27, 6), (36, 26, 7))
    s.part(disc(24, 21, 7.4), "pale")
    paw(s, 19, 17)
    s.nail((10, 14), (42, 27))
    wide, high = COLUMNS * 4 + 1, (ROOM + COLUMNS - 1) // COLUMNS * 4 + 1
    s.part(rect(23 - wide // 2 - 2, 36, 23 + wide // 2 + 2, 36 + high + 3), "wood")
    tally(s, 23 - wide // 2, 38, FOUND)
    # the bundle, tied in her teal, leaning on its stick
    s.part({(x + t, y) for y in range(40, 58) for x in (round(56 - (y - 40) * 0.28),) for t in range(2)}, "dark")
    s.part(disc(49, 63, 8.4, 7.4), "teal", wide=2)
    s.part(poly((44, 55), (47, 53), (49, 55), (52, 52), (54, 55), (50, 57)), "teal")
    for x, y in ((45, 61), (50, 59), (53, 64), (47, 66), (51, 68)):
        s.put({(x, y)}, "gold", 0)
    s.grass((15, 3), (17, 5), (28, 3), (30, 2))
    return s


EXPEDITION = (("1  Trail arrow", trail_arrow), ("2  Hanging plank", hanging_plank), ("3  Arrow and bundle", bundle))

DESIGNS = (("A  Hanging coin", hanging), ("B  Market stall", stall), ("C  Pedlar's post", pedlar), ("D  Standing stone", menhir),
           ("E  Chalkboard", chalkboard), ("F  Coin purse", purse))


def sheet(out, designs, name_of_file, first=None):
    """The designs enlarged, three to a row, then at game size beside her; first = pictures to compare with, before them."""
    rows = (len(designs) + 2) // 3
    K, cw = 6, W * 6 + 24
    s = Image.new("RGBA", (cw * 3 + 16, rows * (H * K + 48) + 330), (58, 60, 70, 255))
    d = ImageDraw.Draw(s)
    signs = [(name, draw().img) for name, draw in designs]
    for i, (name, img) in enumerate(signs):
        x, y = 16 + (i % 3) * cw, 10 + (i // 3) * (H * K + 48)
        d.text((x, y), name, font=ld.font(18), fill=(255, 255, 255))
        d.line((x, y + 28 + H * K, x + W * K, y + 28 + H * K), fill=(110, 112, 124), width=2)
        s.alpha_composite(ld.scaled(img, K), (x, y + 28))
    spr = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily", "idle_00.png")
    her = Image.open(spr).convert("RGBA")
    her = ld.scaled(her.crop(her.getbbox()), 2)
    ground = s.height - 24
    d.text((16, ground - 260), "At game size, beside her", font=ld.font(18), fill=(255, 255, 255))
    d.line((0, ground, s.width, ground), fill=(110, 112, 124), width=2)
    s.alpha_composite(her, (24, ground - her.height))
    for i, (name, img) in enumerate(list(first or ()) + signs):
        s.alpha_composite(ld.scaled(img, 2), (190 + i * 166, ground - img.height * 2))
        d.text((190 + i * 166 + 64, ground - H * 2 - 24), name.split("  ")[0], anchor="ma", font=ld.font(16), fill=(200, 202, 210))
    s.save(os.path.join(out, name_of_file))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(sys.argv[1], DESIGNS, "shop_signs.png")
    now = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily", "expedition_sign_00.png")
    sheet(sys.argv[1], EXPEDITION, "expedition_signs.png", [("shop", CHOSEN().img), ("today", Image.open(now).convert("RGBA"))])
