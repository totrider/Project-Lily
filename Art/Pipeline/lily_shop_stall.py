"""The travelling shop's window: a wooden market stall. Striped awning, six pedestals with red cloth on the shelf, a glass case for
the finer things, a draped pillar for the special one, her purse top right, and the counter with a sheet of parchment about what is
picked. Same wood and light (upper left) as the sign (lily_shop_sign). Drawn in layers, because parts of it move in the game
(src/App/ShopWindow.cs), which also reads where everything is from shop_stall.json.
Usage: python -I lily_shop_stall.py <assets/ui> --game   -> the layers, her purse (purse.png) and shop_stall.json
       python -I lily_shop_stall.py <out.png>            -> the empty stall, enlarged, for review
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw

import lily_drack as ld
import lily_shop_sign as ss
from lily_shop_sign import Sign, disc, rect

W, H = 244, 250
MAT = ss.MAT
MAT.update({
    "wall": ("#58392a", "#432a20", "#331e18", "#1d100d"),
    "velvet": ("#e8574f", "#b52a30", "#7f1a28", "#3c0a16"),
    "paper": ("#fff3cf", "#ecd6a2", "#cdb07a", "#6b4a26"),
    "brass": ("#fff0a8", "#e3b23c", "#a87420", "#4e3008"),
    "gem": ("#d4fbff", "#86d6ea", "#2f8fae", "#12505f"),
    "marble": ("#f4efe6", "#d2c9bf", "#a0958f", "#3f3638"),
})
# (centre x, the row the thing stands on)
TABLE = [(33 + round(i * 35.6), 63) for i in range(6)]
GLASS = [(39 + i * 45, 129) for i in range(3)]
SPECIAL = (193, 126)
PAPER = (16, 172, 227, 219)
BUTTONS = [(16, 225, 83, 240), (88, 225, 155, 240), (160, 225, 227, 240)]
TITLE = (20, 7, 132, 23)
PURSE = (159, 7, 222, 23)          # the board her money is on; her bag hangs over its left end
BAG = (149, 4)
CASE = (17, 99, 148, 140)          # inside the glass
GLOW = (158, 92, 228, 141)
ASK = (152, 74)                    # the board with the question
ASK_BUTTONS = [(6, 52, 73, 67), (78, 52, 145, 67)]
FRAMES = 8
CLOSE = (227, 5, 239, 17)
LIP = (16, 158, 227, 168)


def tag_of(slot):
    """Where a slot's price tag hangs (x0, y0, x1, y1)."""
    x = slot[0]
    y = 84 if slot in TABLE else 147
    half = 16 if slot in TABLE else 19
    return x - half, y, x + half, y + 10


def pedestal(s, x, y, half=13, high=12):
    """A low block with a red cloth over it: its top seen a little from above, folds, a gold hem."""
    front = {(i, j) for i in range(x - half, x + half + 1) for j in range(y + 1, y + high + 1)
             if j <= y + high - (1 if (i - x + half) % 6 in (2, 3) else 0)}
    s.part(front, "velvet")
    for i in range(x - half + 4, x + half, 6):
        s.put(rect(i, y + 5, i, y + high - 2), "velvet", 2)
        s.put(rect(i + 1, y + 4, i + 1, y + high - 3), "velvet", 0)
    s.put({(i, max(j for a, j in front if a == i)) for i in range(x - half, x + half + 1)}, "brass", 1)
    s.put({(i, max(j for a, j in front if a == i)) for i in range(x - half, x + half + 1, 3)}, "brass", 0)
    s.part(disc(x, y + 1, half + 0.4, 3), "velvet")
    s.put(rect(x - half + 5, y - 1, x + 3, y - 1), "velvet", 0)


def tag(s, box):
    x0, y0, x1, y1 = box
    s.put({((x0 + x1) // 2, y0 - k) for k in (1, 2)}, "leather", 3)
    s.part(rect(x0, y0, x1, y1) - {(x0, y0), (x1, y0), (x0, y1), (x1, y1)}, "paper")


def plank(s, x0, y0, x1, y1, mat="wood", seed=0, grain=True):
    """grain=False: a board with writing on it."""
    s.part(rect(x0, y0, x1, y1), mat, wide=1)
    if not grain:
        return
    for k, y in enumerate(range(y0 + 3, y1 - 1, 3)):
        for n in range(x0 + 5 + (k * 23 + seed * 11) % 31, x1 - 14, 47):
            s.put(rect(n, y, n + 8 + (n + k) % 6, y), mat, 2)


def awning(s, frame=0):
    """Each scallop of its edge lifts and sinks a pixel, one after the other, like cloth in a light wind."""
    for x in range(W):
        band = x // 13
        mat = "red" if band % 2 == 0 else "cream"
        at = x % 13 - 6
        low = 27 + round(math.sqrt(max(0, 1 - (at / 6.6) ** 2)) * 5 + math.sin(frame / FRAMES * math.tau - band * 0.8) * 0.95)
        for y in range(3, low + 1):
            tone = 0 if y < 7 else 1 if y < 24 else 2
            if at == 6 or (y >= 24 and at > 3):
                tone = 2
            s.put({(x, y)}, mat, tone)
        s.put({(x, low + 1)}, mat, 3)
        s.put({(x, 26)}, mat, 3 if mat == "red" else 2)
    s.part(rect(1, 1, W - 2, 4), "wood")


def shadow(img, box, alpha=90):
    dark = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(dark).rectangle(box, fill=(12, 5, 8, alpha))
    img.alpha_composite(dark)


def wall():
    s = Sign()
    # the back wall: upright boards, darker under the awning
    s.put(rect(6, 20, W - 7, 160), "wall", 1)
    for x in range(8, W - 8, 17):
        s.put(rect(x, 20, x, 160), "wall", 3)
        s.put(rect(x + 1, 20, x + 1, 160), "wall", 0)
        for y in range(34 + x * 7 % 23, 150, 37):
            s.put(rect(x + 6 + y % 5, y, x + 6 + y % 5, y + 9), "wall", 2)
    shadow(s.img, (6, 20, W - 7, 38), 110)
    shadow(s.img, (6, 39, W - 7, 43), 55)
    return s.img


def glow(frame=0):
    """The light behind the special one: rays that turn by one ray over the frames."""
    x0, y0, x1, y1 = GLOW
    img = Image.new("RGBA", (x1 - x0 + 1, y1 - y0 + 1), (0, 0, 0, 0))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx, dy = x - SPECIAL[0], y - (SPECIAL[1] - 11)
            r = math.hypot(dx, dy)
            ray = (math.atan2(dy, dx) / math.pi * 8 + frame / FRAMES) % 1 < 0.5
            if r < 33:
                img.putpixel((x - x0, y - y0), (255, 214, 110, (95 if ray else 45) if r < 24 else (48 if ray else 18)))
    return img


def stall():
    s = Sign()
    sx, sy = SPECIAL
    # the table's shelf
    for slot in TABLE:
        pedestal(s, *slot)
    plank(s, 12, 79, W - 13, 82)
    shadow(s.img, (12, 84, W - 13, 87), 90)
    # the glass case on its base
    plank(s, 14, 142, 151, 146, seed=1)
    x0, y0, x1, y1 = 16, 98, 149, 141
    s.put(rect(x0, y0, x1, y1), "velvet", 2)
    for x in range(x0 + 4, x1, 9):
        s.put(rect(x, y0, x, y0 + 28), "velvet", 3)
        s.put(rect(x + 1, y0, x + 1, y0 + 28), "velvet", 1)
    s.put(rect(x0, y0 + 30, x1, y1), "velvet", 1)
    s.put(rect(x0, y0 + 30, x1, y0 + 30), "velvet", 0)
    for x, y in GLASS:
        s.part(disc(x, y + 5, 17, 4.6), "cream")
        s.part(disc(x, y + 2, 15, 3.4), "cream")
        for i in (-1, 1):
            s.put(rect(x + i * 17 - 1, y + 4, x + i * 17 + 1, y + 6), "brass", 1)
            s.put({(x + i * 17, y + 7), (x + i * 17, y + 8)}, "brass", 2)
    # the pillar for the special one, a red cloth with gold hanging over it
    s.part(rect(sx - 15, sy + 6, sx + 15, 155), "marble", wide=2)
    for x in range(sx - 11, sx + 13, 5):
        s.put(rect(x, sy + 9, x, 154), "marble", 2)
    s.part(rect(sx - 21, 151, sx + 21, 156), "marble")
    s.part(rect(sx - 21, sy + 2, sx + 21, sy + 6), "marble")
    cloth = {(x, y) for x in range(sx - 17, sx + 18) for y in range(sy + 1, sy + 21) if y <= sy + 19 - abs(x - sx) * 0.8}
    s.part(cloth, "velvet")
    for x in range(sx - 17, sx + 18):
        low = max(y for a, y in cloth if a == x)
        s.put({(x, low), (x, low - 1)}, "brass", 1)
        if x % 3 == 0:
            s.put({(x, low - 1)}, "brass", 0)
    for x in (sx - 7, sx + 7):
        s.put(rect(x, sy + 6, x, sy + 14), "velvet", 2)
    s.part(disc(sx, sy + 1, 18, 3.4), "velvet")
    s.put(rect(sx - 10, sy - 1, sx + 4, sy - 1), "velvet", 0)
    # the counter
    plank(s, 6, 168, W - 7, H - 4, seed=2)
    for y in (194, 221):
        s.put(rect(7, y, W - 8, y), "wood", 3)
        s.put(rect(7, y + 1, W - 8, y + 1), "wood", 0)
    plank(s, 1, 157, W - 2, 169, "dark", grain=False)
    # the posts, in front of the shelves
    for x in (2, W - 12):
        s.part(rect(x, 26, x + 9, 156), "wood", wide=2)
        for y in range(40, 150, 13):
            s.put(rect(x + 3 + y % 3, y, x + 3 + y % 3, y + 6), "wood", 2)
        s.part(rect(x - 1, 90, x + 10, 94), "iron")
        s.nail((x + 1, 92), (x + 8, 92))
    # parchment
    x0, y0, x1, y1 = PAPER
    s.part(rect(x0, y0, x1, y1) - {(x0, y0), (x1, y0), (x0, y1), (x1, y1), (x0 + 60, y1), (x0 + 61, y1), (x1, y0 + 20), (x0, y0 + 31)}, "paper")
    s.nail((x0 + 3, y0 + 3), (x1 - 3, y0 + 3))
    for slot in TABLE + GLASS + [SPECIAL]:
        tag(s, tag_of(slot))
    return s.img


def front():
    """What is nailed over the awning: the name board with a coin at either end, the board for her money, the cross."""
    s = Sign()
    tx0, ty0, tx1, ty1 = TITLE
    plank(s, tx0, ty0, tx1, ty1, grain=False)
    s.put({(x, y) for x in range(tx0 + 2, tx1 - 1) for y in (ty0 + 2, ty1 - 2)} | {(x, y) for x in (tx0 + 2, tx1 - 2) for y in range(ty0 + 2, ty1 - 1)}, "wood", 3)
    for x in (tx0 - 3, tx1 + 3):
        s.coin(x, (ty0 + ty1) // 2)
    x0, y0, x1, y1 = PURSE
    plank(s, x0, y0, x1, y1, "dark", grain=False)
    s.nail((x1 - 3, y0 + 2), (x1 - 3, y1 - 3))
    # the cross
    x0, y0, x1, y1 = CLOSE
    s.part(rect(x0, y0, x1, y1), "dark")
    s.put({(x0 + 3 + k + j, y0 + 3 + k) for k in range(7) for j in (0,)} | {(x1 - 3 - k, y0 + 3 + k) for k in range(7)}, "cream", 0)
    return s.img


def purse():
    """Her bag as an icon: the pouch she wears (brown leather, the pale gem on its flap), coins looking out of it."""
    s = Sign()
    s.part({(x, y) for x in range(5, 16) for y in range(0, 8)} - {(x, y) for x in range(7, 14) for y in range(2, 8)} - {(5, 0), (15, 0)}, "leather")
    s.small(3, 1, "gold")
    s.small(9, 2, "silver")
    s.part(rect(2, 8, 18, 19) - {(2, 19), (18, 19), (2, 18), (18, 18), (3, 19), (17, 19)}, "leather", wide=2)
    flap = {(x, y) for x in range(1, 20) for y in range(7, 14) if y <= 13 - (abs(x - 10) > 6) - (abs(x - 10) > 8)}
    s.part(flap, "leather")
    s.part(disc(10, 11, 2.6), "gem")
    s.put({(9, 9), (10, 9), (9, 10), (10, 10)}, "gem", 0)
    return s.img.crop((0, 0, 21, 21))


def button(look=""):
    s = Sign()
    x1, y1 = 67, 15
    plank(s, 1, 1, x1 - 1, y1 - 1, grain=False)
    s.put(rect(2, 2, x1 - 2, 2), "wood", 2 if look == "down" else 0)
    s.put(rect(6, y1 - 3, 18, y1 - 3) | rect(x1 - 20, 3, x1 - 9, 3), "wood", 2)
    s.nail((3, 3), (x1 - 4, 3))
    img = s.img.crop((0, 0, x1 + 1, y1 + 1))
    if look:
        k = 1.13 if look == "over" else 0.88
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = img.getpixel((x, y))
                img.putpixel((x, y), (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)), a))
    return img


def ask():
    """The board that drops down with a question on it."""
    s = Sign()
    w, h = ASK
    plank(s, 1, 1, w - 2, h - 2, seed=5, grain=False)
    s.put(rect(3, 3, w - 4, 3) | rect(3, h - 4, w - 4, h - 4) | rect(3, 3, 3, h - 4) | rect(w - 4, 3, w - 4, h - 4), "wood", 3)
    s.nail((6, 6), (w - 8, 6))
    return s.img.crop((0, 0, w, h))


def halo():
    img = Image.new("RGBA", (39, 39), (0, 0, 0, 0))
    for r, a in ((19, 50), (15, 60), (11, 70)):
        one = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(one).ellipse((19 - r, 19 - r, 19 + r, 19 + r), fill=(255, 226, 130, a))
        img.alpha_composite(one)
    return img


def glass():
    """The pane and its brass frame: lies over the things in the case."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s = Sign()
    x0, y0, x1, y1 = 15, 97, 150, 141
    pane = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(pane)
    for at, wide in ((22, 7), (33, 3), (92, 9), (105, 3)):
        d.polygon([(at + 16, y0), (at + 16 + wide, y0), (at + wide, y1), (at, y1)], fill=(225, 244, 255, 38))
    img.alpha_composite(pane)
    frame = rect(x0, y0, x1, y1) - rect(x0 + 2, y0 + 2, x1 - 2, y1 - 1)
    for a, b in ((61, 62), (106, 107)):
        frame |= rect(a, y0, b, y1)
    s.part(frame, "brass", wide=1)
    img.alpha_composite(s.img)
    return img


def strip(draw, size):
    """The frames of something that moves, one below the other."""
    out = Image.new("RGBA", (size[0], size[1] * FRAMES), (0, 0, 0, 0))
    for f in range(FRAMES):
        out.paste(draw(f), (0, size[1] * f))
    return out


AWNING = 36


def awning_frame(f):
    s = Sign()
    awning(s, f)
    return s.img.crop((0, 0, W, AWNING))


def write(out):
    pictures = {
        "shop_wall": wall(), "shop_stall": stall(), "shop_glass": glass(), "shop_front": front().crop((0, 0, W, AWNING)), "shop_halo": halo(), "shop_ask": ask(),
        "shop_awning": strip(awning_frame, (W, AWNING)), "shop_glow": strip(glow, (GLOW[2] - GLOW[0] + 1, GLOW[3] - GLOW[1] + 1)),
        "shop_button": button(), "shop_button_over": button("over"), "shop_button_down": button("down"), "purse": purse(),
    }
    for name, img in pictures.items():
        img.save(os.path.join(out, name + ".png"))
    slots = TABLE + GLASS + [SPECIAL]
    box = lambda b: [b[0], b[1], b[2] - b[0] + 1, b[3] - b[1] + 1]
    layout = {
        "about": "Written by Art/Pipeline/lily_shop_stall.py (art pixels; boxes = x, y, width, height). slots: ordinary, fine, special = where a thing stands; tags = the price tag of each slot in that order.",
        "size": [W, H], "ordinary": TABLE, "fine": GLASS, "special": [SPECIAL], "tags": [box(tag_of(p)) for p in slots],
        "paper": box(PAPER), "buttons": [box(b) for b in BUTTONS], "title": box(TITLE), "purse": box(PURSE), "bag": BAG, "close": box(CLOSE), "lip": box(LIP),
        "case": box(CASE), "glow": box(GLOW), "awning": AWNING, "frames": FRAMES, "ask": ASK, "ask_buttons": [box(b) for b in ASK_BUTTONS],
        "outline": [[1, 1], [W - 1, 1], [W - 1, 170], [W - 6, 170], [W - 6, H - 3], [6, H - 3], [6, 170], [1, 170]],
    }
    with open(os.path.join(out, "shop_stall.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(layout, f, separators=(",", ":"))


def sheet(out):
    img = wall()
    img.alpha_composite(glow(), GLOW[:2])
    for layer in (stall(), glass(), awning_frame(0), front()):
        img.alpha_composite(layer)
    img.alpha_composite(purse(), BAG)
    for b in BUTTONS:
        img.alpha_composite(button(), b[:2])
    k = 3
    big = Image.new("RGBA", (W * k, (H + ASK[1] + 6) * k), (70, 90, 110, 255))
    big.alpha_composite(img.resize((W * k, H * k), Image.NEAREST))
    big.alpha_composite(ask().resize((ASK[0] * k, ASK[1] * k), Image.NEAREST), (0, (H + 6) * k))
    big.alpha_composite(purse().resize((168, 168), Image.NEAREST), (500, (H + 6) * k))
    big.save(out)


if __name__ == "__main__":
    ss.W, ss.H = W, H
    write(sys.argv[1]) if "--game" in sys.argv else sheet(sys.argv[1])
