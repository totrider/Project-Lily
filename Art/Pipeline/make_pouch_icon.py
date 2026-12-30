"""The character window's taskbar icon: her leather hip pouch with a few finds in it, 32x32.

    python -I Art\\Pipeline\\make_pouch_icon.py <out.png>      (then: godot --headless --import)
"""
import sys

from PIL import Image, ImageDraw

SIZE = 32
HI, BASE, SHADE, DEEP, LINE = "#cf9a6c", "#b07a52", "#8a5a36", "#5e3a22", "#2e1a0e"      # her leather
GOLD_HI, GOLD, GOLD_SH = "#fae8b0", "#e0b040", "#a4742c"


def outlined(art):
    """The picture with a one-pixel dark line round it."""
    out, px = art.copy(), art.load()
    o = out.load()
    for y in range(SIZE):
        for x in range(SIZE):
            if not px[x, y][3] and any(0 <= x + a < SIZE and 0 <= y + b < SIZE and px[x + a, y + b][3]
                                       for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[x, y] = (0x2e, 0x1a, 0x0e, 255)
    return out


def gem(d, x, y, tones):
    """A cut stone, 9 wide with a flat table on top, its foot down in the pouch; top left at (x, y)."""
    light, mid, dark = tones
    d.polygon([(x + 2, y), (x + 6, y), (x + 8, y + 3), (x + 8, y + 7), (x, y + 7), (x, y + 3)], mid)
    d.rectangle([x + 2, y, x + 6, y + 2], light)                 # the table
    d.polygon([(x, y + 3), (x + 2, y + 3), (x + 2, y + 7), (x, y + 7)], light)
    d.polygon([(x + 6, y + 3), (x + 8, y + 3), (x + 8, y + 7), (x + 6, y + 7)], dark)
    d.line([(x, y + 3), (x + 8, y + 3)], mid)                    # the girdle
    d.line([(x + 3, y), (x + 4, y)], "#ffffff")


def body(d):
    d.polygon([(4, 14), (27, 14), (29, 20), (29, 25), (26, 29), (5, 29), (2, 25), (2, 20)], BASE)
    d.polygon([(26, 14), (27, 14), (29, 20), (29, 25), (26, 29), (5, 29), (3, 27), (22, 27), (25, 24), (26, 20)], SHADE)
    d.line([(6, 29), (25, 29)], DEEP)
    d.line([(3, 20), (3, 24)], HI)


def flap(d, top):
    d.polygon([(4, top), (27, top), (28, top + 3), (26, 19), (19, 23), (12, 23), (5, 19), (3, top + 3)], BASE)
    d.line([(5, top), (26, top)], HI)
    d.line([(4, top + 1), (22, top + 1)], HI)
    d.polygon([(26, top + 1), (28, top + 3), (26, 19), (24, 20), (25, top + 4)], SHADE)
    d.line([(3, top + 4), (5, 20), (12, 24), (19, 24), (26, 20), (28, top + 4)], LINE)      # its edge, over the pouch
    for x, y in ((6, 17), (8, 19), (11, 21), (20, 21), (23, 19), (25, 17)):                 # stitches
        d.point([(x, y)], GOLD)


def clasp(d):
    d.rectangle([12, 18, 19, 26], LINE)
    d.rectangle([13, 19, 18, 25], GOLD)
    d.line([(13, 19), (17, 19)], GOLD_HI)
    d.line([(13, 19), (13, 24)], GOLD_HI)
    d.line([(18, 20), (18, 25), (14, 25)], GOLD_SH)
    d.rectangle([15, 21, 16, 23], LINE)


def icon():
    art = Image.new("RGBA", (SIZE, SIZE))
    d = ImageDraw.Draw(art)
    gem(d, 3, 4, ("#8ff0d8", "#2fb89a", "#17705f"))
    gem(d, 20, 4, ("#e6b4ff", "#a45ce0", "#5f2f96"))
    d.ellipse([9, 0, 22, 13], LINE)                              # a coin, standing up between them ...
    d.ellipse([10, 1, 21, 12], GOLD)
    d.arc([10, 1, 21, 12], 150, 290, GOLD_HI)
    d.arc([10, 1, 21, 12], 320, 90, GOLD_SH)
    for x, top in ((13, 5), (15, 3), (16, 3), (18, 5)):          # ... and her claw print on it
        d.line([(x, top), (x, top + 1)], GOLD_SH)
    d.rectangle([14, 7, 17, 9], GOLD_SH)
    d.line([(4, 12), (27, 12)], LINE)
    body(d)
    flap(d, 13)
    clasp(d)
    return outlined(art)


if __name__ == "__main__":
    icon().save(sys.argv[1])
