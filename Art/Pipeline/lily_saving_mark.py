"""The mark on a thing she is saving up for: a bookmark ribbon with a star, hung over the slot's top edge.

    python -I Art\\Pipeline\\lily_saving_mark.py <out dir>      draws the review sheet (slots as in her window)
    python -I Art\\Pipeline\\lily_saving_mark.py --install      writes assets/ui/saving_mark.png (then: godot --headless --import)
"""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TONES = {".": (0, 0, 0, 0), "o": (74, 18, 32, 255), "r": (208, 52, 62, 255), "l": (240, 104, 92, 255), "d": (152, 32, 50, 255),
         "s": (255, 226, 132, 255)}
MARK = [
    "ooooooooooo",
    "olrrrrrrrdo",
    "olrrrsrrrdo",
    "olrrrsrrrdo",
    "olsssssssdo",
    "olrsssssrdo",
    "olrrsssrrdo",
    "olrssrssrdo",
    "olrsrrrsrdo",
    "olrrrrrrrdo",
    "olrrrorrrdo",
    "olrrooorrdo",
    "olroo.oordo",
    "oloo...oodo",
    "ooo.....ooo",
]


def mark():
    art = Image.new("RGBA", (len(MARK[0]), len(MARK)))
    for y, row in enumerate(MARK):
        for x, tone in enumerate(row):
            art.putpixel((x, y), TONES[tone])
    return art


def slot(picture, shade, edge, marked, fill=(50, 43, 72, 255)):
    box = Image.new("RGBA", (72, 72), (31, 26, 46, 255))
    ImageDraw.Draw(box).rounded_rectangle([0, 0, 71, 71], 6, fill, edge, 2)
    art = Image.open(picture).convert("RGBA")
    k = 56 / max(art.size)
    art = art.resize((max(1, round(art.width * k)), max(1, round(art.height * k))), Image.NEAREST)
    r, g, b, a = art.split()
    m, alpha = shade
    art = Image.merge("RGBA", [c.point(lambda v: int(v * m)) for c in (r, g, b)] + [a.point(lambda v: int(v * alpha))])
    box.alpha_composite(art, ((72 - art.width) // 2, (72 - art.height) // 2))
    if marked:
        one = mark()
        box.alpha_composite(one.resize((one.width * 2, one.height * 2), Image.NEAREST), (5, 0))
    return box


def main(out):
    os.makedirs(out, exist_ok=True)
    sprites = os.path.join(ROOT, "assets", "sprites", "lily")
    names = ["w_steel_sword", "w_gem_axe", "w_forest_sword", "w_light_true", "w_portal_gun", "w_key_ultima", "w_bronze_dagger"]
    sheet = Image.new("RGBA", (7 * 78 + 10, 2 * 78 + 10), (31, 26, 46, 255))
    for i, name in enumerate(names):
        picture = os.path.join(sprites, f"find_{name}_00.png")
        for row, shade in enumerate([(0, 0.55), (0.85, 0.38)]):       # never had (a shadow), had once (faded)
            sheet.alpha_composite(slot(picture, shade, (91, 85, 109, 255), i % 2 == 1), (8 + i * 78, 8 + row * 78))
    sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
    path = os.path.join(out, "saving_mark_sheet.png")
    sheet.save(path)
    print(path)


if sys.argv[1] == "--install":
    path = os.path.join(ROOT, "assets", "ui", "saving_mark.png")
    mark().save(path)
    print(path)
else:
    main(sys.argv[1])
