"""The flying paper lanterns of Chinese New Year (plan: Design/lunar-new-year.md): a paper bag over a small flame, lit from inside, so it is
brightest at the bottom and its edges are darker. Three sizes (big ones are near, small ones far away), three papers, three
frames of a flickering flame. Hers is a big red one with her claw print painted on it (lantern_hers_<frame>.png).
Usage: python -I lily_lantern.py <out_dir> [--sheet <sheet.png>]   -> lantern_<size>_<paper>_<frame>.png, lantern_hand.png (hers without the glow, as she holds it)
Install: python -I lily_lantern.py ../../assets/ui, then Godot --headless --import
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

from lily_drack import CLAW

# paper: hottest (by the flame), bright, base, shade, line
PAPER = {
    "red": ("ffd27a", "ff8a4a", "e8402e", "b02228", "5a0c18"),
    "amber": ("fff2a8", "ffcc58", "f59a2c", "c46a1a", "653008"),
    "rose": ("ffe0c0", "ffa890", "ec6a80", "b43e62", "581834"),
}
# half widths row by row from the top: a rounded crown, broad shoulders, drawn in to the ring at the bottom
SIZES = {
    "big": (4, 6, 8, 9, 9, 10, 10, 10, 10, 10, 10, 10, 10, 9, 9, 9, 9, 8, 8, 8, 7, 7, 6),
    "mid": (3, 4, 5, 6, 6, 6, 6, 6, 6, 5, 5, 5, 4, 4),
    "small": (1, 2, 3, 3, 3, 3, 2, 2),
}
GLOW = {"big": 7, "mid": 5, "small": 3}
FLAME = {"big": 3, "mid": 2, "small": 1}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lantern(size, paper, frame, claw=False):
    half, pad = SIZES[size], GLOW[size]
    hot, bright, base, shade, line = (rgb(c) for c in PAPER[paper])
    rows, most = len(half), max(half)
    w, h = 2 * (most + pad) + 1, rows + 2 * pad + FLAME[size]
    cx = most + pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    inside = {(cx + dx, pad + r) for r, n in enumerate(half) for dx in range(-n, n + 1)}
    # the light around it: flat rings, stronger toward the flame
    reach = pad - (1 if frame == 1 else 0)
    for y in range(h):
        for x in range(w):
            if (x, y) in inside:
                continue
            r = min(max(y - pad, 0), rows - 1)
            d = (max(abs(x - cx) - half[r], 0) ** 2 + max(pad - y, y - pad - rows + 1, 0) ** 2) ** 0.5
            if d < reach:
                ring = 0 if d < reach * 0.4 else 1 if d < reach * 0.72 else 2
                px[x, y] = bright + ((58, 34, 16)[ring],)
    for r, n in enumerate(half):
        for dx in range(-n, n + 1):
            x, y = cx + dx, pad + r
            edge = abs(dx) == n or r == 0 or (r and abs(dx) > half[r - 1])
            if edge:
                px[x, y] = line + (255,)
                continue
            # how much of the flame's light gets here
            up = (rows - 1 - r) / rows
            side = dx / (n + 0.01)
            light = 1.12 - up * 0.95 - side * side * 0.5 - (0.12 if side > 0.35 else 0) + (0.05, -0.05, 0.0)[frame]
            tone = hot if light > 0.78 else bright if light > 0.5 else base if light > 0.05 else shade
            px[x, y] = tone + (255,)
    # the ribs of the frame show through the paper
    if size != "small":
        for r, n in enumerate(half[1:-1], 1):
            for s in (-1, 1):
                x = cx + s * round(n * 0.5)
                if px[x, pad + r][:3] in (base, shade):
                    px[x, pad + r] = shade + (255,)
    # the ring at the bottom, and the flame under it
    y, n = pad + rows - 1, half[-1]
    for dx in range(-n, n + 1):
        px[cx + dx, y] = (rgb("c48a18") if abs(dx) < n else line) + (255,)
    fl = FLAME[size]
    for i in range(fl):
        wide = 1 if size == "big" and i == 0 else 0
        for dx in range(-wide, wide + 1):
            px[cx + dx + (1 if frame == 2 and i == fl - 1 and fl > 1 else 0), y + 1 + i] = (rgb("fff6c8") if i == 0 else rgb("ffc040")) + (255,)
    if claw:
        for j, row in enumerate(CLAW.strip("\n").split("\n")):
            for i, c in enumerate(row):
                if c == "#":
                    px[cx - 4 + i, pad + 5 + j] = line + (255,)
    return im


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for size in SIZES:
        for paper in PAPER:
            for f in range(3):
                lantern(size, paper, f).save(os.path.join(out, f"lantern_{size}_{paper}_{f}.png"))
    for f in range(3):
        lantern("big", "red", f, True).save(os.path.join(out, f"lantern_hers_{f}.png"))
    hers, pad = lantern("big", "red", 0, True), GLOW["big"]
    hers.crop((pad, pad, hers.width - pad, hers.height - pad)).save(os.path.join(out, "lantern_hand.png"))
    if "--sheet" in sys.argv:
        sheet = Image.new("RGBA", (980, 760), (30, 36, 58, 255))
        sheet.paste((206, 214, 224, 255), (0, 380, 980, 760))
        for half in (0, 380):
            x = 10
            for size in SIZES:
                for paper in PAPER:
                    im = lantern(size, paper, 0)
                    z = 5
                    if x + im.width * z > 980:
                        break
                    sheet.alpha_composite(im.resize((im.width * z, im.height * z), 0), (x, half + 10))
                    x += im.width * z + 8
            for k in range(14):
                size = ("small", "mid", "big")[k % 3]
                im = lantern(size, list(PAPER)[k // 3 % 3], k % 3)
                sheet.alpha_composite(im.resize((im.width * 2, im.height * 2), 0), (12 + k * 68, half + 225 + k * 37 % 60))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1])


if __name__ == "__main__":
    main()
