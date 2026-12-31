"""Tail shapes for the chest spider (Design/walker.md), side view: each is one keel that carries the chest and runs out as the tail.
Usage: python -I lily_chest_tails.py <out_dir>   -> chest_tails_sheet.png. Nothing here goes into the game yet.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lily_walker

lily_walker.W = 164                      # room behind for the longer tails; set before the others take it over
import lily_chest_spider as cs
from PIL import Image, ImageDraw, ImageFont

ROOT = [(47, 70, 4), (58, 71, 5.6), (71, 69, 6)]
TAILS = (
    ("A  Sweep (now)", None),
    ("B  Gentle S", ROOT + [(84, 62, 5.6), (96, 53, 5), (107, 47, 4.4), (118, 46, 3.7), (129, 45, 3), (137, 39, 2.3), (140, 31, 1.5)]),
    ("C  Tall S", ROOT + [(84, 62, 5.6), (97, 54, 5), (109, 48, 4.4), (118, 39, 3.8), (119, 28, 3.2), (115, 18, 2.6), (118, 9, 2), (126, 5, 1.4)]),
    ("D  Low S", ROOT + [(84, 66, 5.8), (97, 61, 5.2), (109, 61, 4.5), (121, 65, 3.8), (132, 63, 3.1), (139, 55, 2.4), (140, 46, 1.6)]),
    ("E  Curl", ROOT + [(84, 62, 5.6), (97, 53, 5), (110, 48, 4.3), (123, 45, 3.6), (133, 37, 3), (133, 26, 2.5), (125, 20, 2), (118, 25, 1.5)]),
)


def sheet(out):
    lily = Image.open(os.path.join(HERE, "..", "..", "assets", "sprites", "lily", "idle_00.png")).convert("RGBA")
    pad, z, n, w, h = 20, 3, len(TAILS), cs.W, cs.H
    size = (n * w * z + (n + 1) * pad, 50 + h * z + 330)
    im = Image.new("RGBA", size, (236, 232, 224, 255))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    base, foot = size[1] - 20, cs.GR + cs.UP + 2
    d.text((pad, 50 + h * z + 12), "Game size, beside her", fill=(60, 44, 40), font=font)
    for y in (50 + foot * z, base):
        d.line((pad, y, size[0] - pad, y), fill=(180, 170, 158), width=2)
    for i, (name, points) in enumerate(TAILS):
        p = Image.fromarray(cs.side(points).px, "RGBA")
        x = pad + i * (w * z + pad)
        d.text((x, 14), name, fill=(60, 44, 40), font=font)
        im.alpha_composite(p.resize((w * z, h * z), 0), (x, 50))
        im.alpha_composite(lily.resize((lily.width * 2, lily.height * 2), 0), (x - 20, base - 244))
        im.alpha_composite(p.resize((w * 2, h * 2), 0), (x + 176, base - foot * 2))
    os.makedirs(out, exist_ok=True)
    im.convert("RGB").save(os.path.join(out, "chest_tails_sheet.png"))


if __name__ == "__main__":
    sheet(sys.argv[1])
