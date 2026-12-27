"""The wish: the great dragon that answers it (design A of lily_dragon_designs.py, the user's pick) and the halo she can
wish for.
Usage: python -I lily_dragon.py <out_dir>   -> wish_dragon.png (192 x 160 art px) and halo.png (20 x 9)
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_dragon_designs as designs


def outline(im, colour):
    a = im.load()
    w, h = im.size
    edge = [(x, y) for y in range(h) for x in range(w) if a[x, y][3] == 0 and any(
        0 <= x + dx < w and 0 <= y + dy < h and a[x + dx, y + dy][3] > 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for p in edge:
        a[p] = colour


def halo():
    im = Image.new("RGBA", (20, 9), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([1, 1, 18, 7], outline=(255, 214, 60, 255), width=2)
    d.arc([2, 1, 17, 6], 190, 320, fill=(255, 250, 190, 255))
    outline(im, (150, 100, 10, 255))
    return im


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    designs.dragon(designs.DESIGNS[0]).save(os.path.join(out, "wish_dragon.png"))
    halo().save(os.path.join(out, "halo.png"))
