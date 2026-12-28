"""Dedicated icons for the inventory's tabs.

    python -I Art\\Pipeline\\lily_tab_icons.py <out dir>      draws the review sheet
    python -I Art\\Pipeline\\lily_tab_icons.py --install      writes assets/ui/tabs/ (then: godot --headless --import)

They are labels, not loot: one gold palette, no rarity colours, none of them a find.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

N = 19                                  # art pixels; 2x = the tab's icon box
LINE, SHADE, BASE, LIGHT = (58, 40, 30, 255), (164, 120, 56, 255), (216, 179, 101, 255), (250, 232, 176, 255)
BACK, PANEL, SLOT, GOLD, INK = (31, 26, 46), (43, 36, 64), (69, 59, 98), (216, 179, 101), (242, 236, 255)


def loupe(d):
    d.line([(11, 11), (16, 16)], SHADE, 3)
    d.line([(11, 10), (16, 15)], BASE, 1)
    d.ellipse([1, 1, 13, 13], BASE)
    d.ellipse([3, 3, 11, 11], SHADE)
    d.line([(5, 7), (5, 6), (6, 5), (7, 5)], LIGHT)
    d.point([(9, 9)], BASE)


def cart(d):
    d.polygon([(3, 7), (5, 4), (7, 5), (9, 2), (12, 4), (14, 3), (16, 7)], SHADE)     # the load
    d.point([(5, 5), (9, 3), (10, 3), (14, 4)], LIGHT)
    d.polygon([(1, 7), (17, 7), (15, 13), (3, 13)], BASE)
    d.line([(1, 7), (17, 7)], LIGHT)
    d.line([(3, 13), (15, 13)], SHADE)
    d.line([(6, 9), (6, 11)], SHADE)
    d.line([(12, 9), (12, 11)], SHADE)
    for x in (4, 11):
        d.ellipse([x, 13, x + 4, 17], SHADE)
        d.point([(x + 2, 15)], LIGHT)


def open_chest(d):
    d.polygon([(2, 7), (3, 2), (5, 1), (13, 1), (15, 2), (16, 7)], SHADE)          # the lid, up
    d.line([(4, 2), (14, 2)], BASE)
    d.pieslice([3, 5, 9, 13], 180, 360, LIGHT)                  # coins heaped in it
    d.pieslice([7, 4, 13, 13], 180, 360, BASE)
    d.pieslice([11, 6, 16, 13], 180, 360, LIGHT)
    d.point([(9, 6), (10, 7)], LIGHT)
    d.rectangle([1, 9, 17, 17], BASE)
    d.line([(1, 9), (17, 9)], LIGHT)
    for x in (4, 14):
        d.line([(x, 10), (x, 17)], SHADE)
    d.rectangle([8, 10, 10, 13], LIGHT)
    d.point([(9, 12)], LINE)


def brush(d):
    d.line([(16, 2), (10, 8)], BASE, 3)
    d.point([(16, 2), (15, 3), (14, 4)], LIGHT)
    d.polygon([(8, 6), (12, 10), (10, 12), (6, 8)], SHADE)      # the ferrule
    d.line([(8, 7), (11, 10)], LIGHT)
    d.polygon([(6, 8), (10, 12), (7, 17), (4, 16), (2, 14), (1, 11)], BASE)
    for a, b in (((6, 10), (3, 13)), ((7, 11), (4, 15)), ((8, 12), (6, 16))):
        d.line([a, b], SHADE)


def locket(d):
    d.line([(3, 0), (4, 2), (6, 3), (8, 4)], SHADE)             # the chain
    d.line([(15, 0), (14, 2), (12, 3), (10, 4)], SHADE)
    d.ellipse([7, 3, 11, 6], LIGHT)
    d.point([(9, 4)], LINE)
    d.ellipse([3, 6, 15, 18], BASE)
    d.ellipse([5, 8, 13, 16], SHADE)
    d.polygon([(6, 11), (7, 10), (8, 10), (9, 11), (10, 10), (11, 10), (12, 11), (12, 12), (9, 15), (6, 12)], LIGHT)


def teddy(d):
    for x in (2, 12):
        d.ellipse([x, 0, x + 4, 4], BASE)
        d.point([(x + 2, 2)], SHADE)
    d.ellipse([3, 1, 15, 11], BASE)
    d.ellipse([6, 6, 12, 10], LIGHT)                            # muzzle
    d.point([(6, 5), (12, 5), (8, 7), (9, 7), (10, 7), (9, 8)], LINE)
    d.ellipse([4, 10, 14, 17], BASE)
    d.ellipse([1, 10, 5, 14], BASE)                             # paws
    d.ellipse([13, 10, 17, 14], BASE)
    d.line([(5, 11), (5, 13)], SHADE)
    d.line([(13, 11), (13, 13)], SHADE)
    d.ellipse([2, 14, 7, 18], SHADE)                            # feet
    d.ellipse([11, 14, 16, 18], SHADE)
    for y in (12, 14, 16):                                      # a seam
        d.point([(9, y)], SHADE)


def button_and_bits(d):
    d.ellipse([0, 0, 8, 8], BASE)                               # a button
    d.ellipse([2, 2, 6, 6], SHADE)
    d.point([(3, 3), (5, 3), (3, 5), (5, 5)], LINE)
    d.ellipse([12, 0, 17, 5], BASE)                             # a key
    d.point([(14, 2), (15, 2), (14, 3), (15, 3)], (0, 0, 0, 0))
    d.line([(14, 6), (14, 12)], BASE, 2)
    d.line([(15, 9), (17, 9)], BASE)
    d.line([(15, 12), (16, 12)], BASE)
    d.ellipse([1, 11, 9, 18], SHADE)                            # a ball of string
    for a, b in (((2, 14), (6, 11)), ((3, 17), (9, 13)), ((6, 18), (8, 16))):
        d.line([a, b], LIGHT)
    d.line([(10, 17), (17, 17)], LIGHT)


def swords(d):
    for flip in (False, True):
        x = (lambda v: 18 - v) if flip else (lambda v: v)
        d.polygon([(x(1), 1), (x(4), 2), (x(13), 11), (x(11), 13), (x(2), 4)], BASE)
        d.line([(x(2), 2), (x(11), 11)], LIGHT)
        d.line([(x(9), 15), (x(15), 9)], SHADE, 2)              # guard
        d.line([(x(13), 13), (x(15), 15)], SHADE, 2)            # grip
        d.rectangle([min(x(15), x(17)), 15, max(x(15), x(17)), 17], BASE)


def tools(d):
    d.line([(4, 15), (13, 6)], BASE, 3)                         # wrench
    d.ellipse([10, 1, 17, 8], BASE)
    d.polygon([(13, 4), (16, 0), (18, 2), (15, 6)], (0, 0, 0, 0))
    d.ellipse([2, 13, 6, 17], BASE)
    d.point([(4, 15)], LINE)
    d.line([(6, 7), (15, 16)], SHADE, 3)                        # hammer
    d.line([(7, 7), (15, 15)], BASE)
    d.polygon([(1, 6), (6, 1), (10, 5), (8, 7), (7, 6), (4, 9)], SHADE)
    d.line([(2, 6), (6, 2)], LIGHT)


def cloche(d):
    d.rectangle([7, 2, 11, 3], BASE)                            # the knob, on its neck
    d.line([(8, 2), (10, 2)], LIGHT)
    d.rectangle([8, 4, 10, 5], SHADE)
    d.pieslice([2, 6, 16, 19], 180, 360, BASE)
    d.arc([4, 8, 14, 17], 190, 250, LIGHT)
    d.line([(2, 12), (16, 12)], SHADE)
    d.rectangle([0, 13, 18, 14], BASE)
    d.line([(0, 13), (18, 13)], LIGHT)
    d.line([(3, 15), (15, 15)], SHADE)


def flour_sack(d):
    d.polygon([(4, 5), (14, 5), (16, 9), (15, 17), (3, 17), (2, 9)], BASE)
    d.polygon([(4, 5), (3, 1), (7, 2), (10, 1), (15, 2), (14, 5)], SHADE)      # the folded top
    d.line([(4, 2), (7, 3), (10, 2), (14, 3)], LIGHT)
    d.line([(4, 5), (14, 5)], LINE)
    d.line([(9, 8), (9, 15)], LINE)                             # an ear of wheat
    for y in (8, 10, 12):
        d.line([(7, y), (8, y + 1)], LINE)
        d.line([(11, y), (10, y + 1)], LINE)
    d.line([(3, 16), (15, 16)], SHADE)


def fish(d):
    d.polygon([(12, 9), (18, 3), (16, 9), (18, 15)], SHADE)     # the tail
    d.polygon([(6, 5), (9, 1), (12, 6)], SHADE)                 # back fin
    d.polygon([(7, 13), (10, 17), (11, 13)], SHADE)
    d.ellipse([0, 4, 14, 14], BASE)
    d.arc([1, 5, 13, 13], 190, 300, LIGHT)
    d.arc([2, 4, 8, 14], 300, 60, SHADE)                        # the gill
    d.point([(3, 8), (4, 8), (3, 7), (4, 7)], LINE)
    d.point([(3, 7)], LIGHT)


# (the tab's id in the game, its name on the sheet, the painter)
ICONS = [("gem", "gems", loupe), ("ore", "ores", cart), ("treasure", "treasure", open_chest),
         ("fossil", "archaeology", brush), ("keepsake", "keepsakes", locket), ("plush", "plushies", teddy),
         ("misc", "misc", button_and_bits), ("weapon", "weapons", swords), ("tool", "tools", tools),
         ("food", "food", cloche), ("ingredients", "ingredients", flour_sack), ("fish", "fish", fish)]


def icon(paint):
    """The picture with a one-pixel dark line round it."""
    art = Image.new("RGBA", (N, N))
    paint(ImageDraw.Draw(art))
    out = Image.new("RGBA", (N + 2, N + 2))
    px, o = art.load(), out.load()
    for y in range(N + 2):
        for x in range(N + 2):
            ax, ay = x - 1, y - 1
            if 0 <= ax < N and 0 <= ay < N and px[ax, ay][3]:
                o[x, y] = px[ax, ay]
            elif any(0 <= ax + dx < N and 0 <= ay + dy < N and px[ax + dx, ay + dy][3]
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[x, y] = LINE
    return out


def dimmed(art):
    r, g, b, a = art.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: v * 72 // 100)))


def tab_bar(sheet, d, y, open_tab, scale):
    """The window's row of tabs: 640 wide, 12 tabs of 52 high."""
    w = 49 * scale
    for i, (_, _, paint) in enumerate(ICONS):
        x = 16 + i * (w + 4 * scale)
        on = i == open_tab
        d.rounded_rectangle([x, y, x + w, y + 52 * scale], 6 * scale, SLOT if on else PANEL,
                            GOLD if on else None, 2 * scale)
        art = icon(paint)
        art = art.resize((art.width * 2 * scale, art.height * 2 * scale), Image.NEAREST)
        sheet.alpha_composite(art if on else dimmed(art), (x + (w - art.width) // 2, y + (52 * scale - art.height) // 2))


def install():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = os.path.join(root, "assets", "ui", "tabs")
    os.makedirs(out, exist_ok=True)
    for tab, _, paint in ICONS:
        icon(paint).save(os.path.join(out, f"tab_{tab}.png"))
    print(out)


def main(out):
    os.makedirs(out, exist_ok=True)
    cell, per_row = 190, 6
    sheet = Image.new("RGBA", (1320, 2 * cell + 260), BACK + (255,))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=18)
    for i, (_, name, paint) in enumerate(ICONS):
        x, y = 16 + (i % per_row) * 215, 14 + (i // per_row) * cell
        d.rounded_rectangle([x, y, x + 168, y + 168], 10, PANEL)
        art = icon(paint)
        sheet.alpha_composite(art.resize((art.width * 8, art.height * 8), Image.NEAREST), (x, y))
        d.text((x + 84, y + 180), name, INK, font, anchor="mm")
    y = 2 * cell + 20
    d.text((16, y), "as in the window (100% size), first tab open:", INK, font)
    tab_bar(sheet, d, y + 28, 0, 1)
    d.text((16, y + 98), "twice the size, treasure open:", INK, font)
    tab_bar(sheet, d, y + 124, 2, 2)
    path = os.path.join(out, "tab_icons_sheet.png")
    sheet.save(path)
    print(path)


if sys.argv[1] == "--install":
    install()
else:
    main(sys.argv[1])
