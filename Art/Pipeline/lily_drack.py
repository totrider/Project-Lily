"""Drack, the currency. The coin the user picked: a worn, rough but round edge with her claw print, in copper, silver and gold,
and a small spinning version of it for the coins that pop out when she earns some. All original pixel art.
Usage: python -I lily_drack.py <out_dir>   -> drack_coins.png (the coins, enlarged and at game size) and drack_pop.gif (the pop)
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

# highlight, base, shade, line
METALS = {
    "gold": ("#fff3a6", "#f2c53a", "#b98314", "#5c3a06"),
    "silver": ("#ffffff", "#c9d2dc", "#8893a3", "#343c4a"),
    "copper": ("#ffc79a", "#d8814a", "#9c4f27", "#4a1f0c"),
}


# (first column, last column) of each row
BIG = [(6, 11), (4, 13), (3, 15), (2, 15), (2, 16), (1, 16), (1, 17), (2, 17), (1, 17), (1, 16), (1, 17), (2, 16), (2, 16),
       (3, 14), (4, 14), (6, 12), (8, 10)]
CLAW = """
.#..#..#.
.##.#.##.
..#.#.#..
.........
...###...
..#####..
..#####..
...#.#...
"""
# the small coin turning (face on, turned, nearly edge on, edge on), pixel by pixel: x outline, h lit, b base, s shade
SMALL = ["""
..xxxxx..
.xhhhhbx.
xhbbbbbbx
xhbbhbbsx
.xbhhsbsx
xhbbssbsx
xbbbbbssx
.xbssssx.
...xxxx..
""", """
...xxx...
..xhhbx..
..xbhbx..
.xhbbbsx.
..xhssx..
..xbsbx..
.xhbbsx..
..xbssx..
...xxx...
""", """
....x....
...xhx...
...xhx...
...xbx...
...xbx...
...xbx...
...xbx...
...xsx...
....x....
""", """
....x....
....h....
....h....
....b....
....b....
....b....
....b....
....s....
....x....
"""]


def rgba(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def edge(m):
    return {(x, y) for x, y in m if any(p not in m for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))}


def coin(spans, size, emblem, metal, top=0, lit=1.5):
    hi, base, shade, line = (rgba(c) for c in METALS[metal])
    shape = {(x, top + i) for i, (a, b) in enumerate(spans) for x in range(a, b + 1)}
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    outline = edge(shape)
    inner = shape - outline
    if not inner:                       # edge on: a plain bar, dark at the ends
        for x, y in shape:
            px[x, y] = line if (x, y - 1) not in shape or (x, y + 1) not in shape else base
        return img
    rim = edge(inner)
    cx = sum(x for x, _ in shape) / len(shape)
    cy = sum(y for _, y in shape) / len(shape)
    for p in outline:
        px[p] = line
    for p in inner:
        px[p] = base
    for x, y in rim:
        d = (x - cx) + (y - cy)
        px[x, y] = hi if d < -lit else shade if d > lit else base
    if emblem:
        g = emblem.strip("\n").split("\n")
        gx, gy = (size - len(g[0])) // 2, (size - len(g)) // 2
        cells = {(gx + i, gy + j) for j, r in enumerate(g) for i, c in enumerate(r) if c == "#"} & inner
        for x, y in cells:
            s = (x + 1, y + 1)
            if s in inner - rim and s not in cells:
                px[s] = shade
        for p in cells:
            px[p] = hi
    return img


def big_coin(metal):
    return coin(BIG, 19, CLAW, metal, top=1, lit=2.5)


def small_coins(metal):
    tone = dict(zip("hbsx", (rgba(c) for c in METALS[metal])))
    out = []
    for grid in SMALL:
        img = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
        for y, row in enumerate(grid.strip("\n").split("\n")):
            for x, c in enumerate(row):
                if c != ".":
                    img.putpixel((x, y), tone[c])
        out.append(img)
    return out


def scaled(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def font(size):
    try:
        return ImageFont.truetype("arialbd.ttf", size)
    except OSError:
        return ImageFont.load_default()


def sheet(out):
    s = Image.new("RGBA", (800, 320), (58, 60, 70, 255))
    d = ImageDraw.Draw(s)
    d.text((14, 10), "The coin, and at game size", font=font(15), fill=(255, 255, 255))
    d.text((14, 180), "The pop-out coin turning, and at game size", font=font(15), fill=(255, 255, 255))
    for j, metal in enumerate(METALS):
        s.alpha_composite(scaled(big_coin(metal), 6), (14 + j * 140, 36))
        s.alpha_composite(scaled(big_coin(metal), 2), (460 + j * 60, 80))
        for i, c in enumerate(small_coins(metal)):
            s.alpha_composite(scaled(c, 6), (14 + j * 260 + i * 56, 206))
        s.alpha_composite(scaled(small_coins(metal)[0], 2), (20 + j * 260, 280))
    s.save(os.path.join(out, "drack_coins.png"))


def pop(out):
    """Coins burst out of the ground beside her, bounce, then zip into her pouch; the sum floats up."""
    spr = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
    her = Image.open(os.path.join(spr, "idle_00.png")).convert("RGBA")
    her = her.crop(her.getbbox())
    W, H, ground = 190, her.height + 34, her.height + 24
    her_at = (16, ground - her.height + 1)
    pouch = (her_at[0] + her.width * 0.14, her_at[1] + her.height * 0.66)
    start = (132.0, ground - 6.0)
    rnd = random.Random(7)
    coins = []
    for i, metal in enumerate(["silver", "copper", "gold", "copper", "silver", "copper", "copper"]):
        coins.append({"x": start[0], "y": start[1], "vx": rnd.uniform(-48, 48), "vy": -rnd.uniform(120, 190),
                      "born": i * 0.04, "go": 1.05 + i * 0.07, "spin": rnd.uniform(0, 6), "frames": small_coins(metal)})
    frames, dt, got = [], 1 / 30, []
    for n in range(75):
        t = n * dt
        f = Image.new("RGBA", (W, H), (58, 60, 70, 255))
        d = ImageDraw.Draw(f)
        d.line((0, ground + 1, W, ground + 1), fill=(110, 112, 124, 255))
        f.alpha_composite(her, her_at)
        for c in coins:
            if t < c["born"] or c.get("done"):
                continue
            if t < c["go"]:
                c["vy"] += 520 * dt
                c["x"] += c["vx"] * dt
                c["y"] += c["vy"] * dt
                if c["y"] > ground - 4:
                    c["y"] = ground - 4
                    c["vy"] *= -0.45
                    c["vx"] *= 0.6
                    if abs(c["vy"]) < 30:
                        c["vy"], c["vx"] = 0, 0
                c["from"] = (c["x"], c["y"])
                img = c["frames"][(0, 1, 2, 3, 2, 1)[int(t * 14 + c["spin"]) % 6]] if c["vy"] else c["frames"][0]
            else:
                u = min(1.0, (t - c["go"]) / 0.3)
                if u >= 1:
                    c["done"] = True
                    got.append(t)
                    continue
                e = u * u
                c["x"] = c["from"][0] + (pouch[0] - c["from"][0]) * e
                c["y"] = c["from"][1] + (pouch[1] - c["from"][1]) * e - math.sin(u * math.pi) * 22
                img = c["frames"][int(t * 20) % 3]
            f.alpha_composite(img, (int(round(c["x"])) - 4, int(round(c["y"])) - 4))
        for g in got:                      # a little star at the pouch as each one lands
            if t - g < 0.16:
                r = 2 + int((t - g) * 30)
                x, y = int(pouch[0]), int(pouch[1])
                for p in ((x - r, y), (x + r, y), (x, y - r), (x, y + r)):
                    d.point(p, fill=(255, 250, 190, 255))
        f = scaled(f, 3)
        if got and t - got[0] < 1.1:
            td = ImageDraw.Draw(f)
            x, y = 24, 120 - int((t - got[0]) * 40)
            for text, metal in (("+1", "gold"), ("2", "silver"), ("30", "copper")):
                td.text((x, y), text, font=font(20), fill=METALS[metal][1], stroke_width=2, stroke_fill=(20, 20, 24))
                x += int(td.textlength(text, font=font(20))) + 3
                f.alpha_composite(scaled(small_coins(metal)[0], 2), (x, y + 3))
                x += 26
        frames.append(f.convert("RGB"))
    frames[0].save(os.path.join(out, "drack_pop.gif"), save_all=True, append_images=frames[1:], duration=33, loop=0)
    frames[14].save(os.path.join(out, "drack_pop_still.png"))


def write(out):
    """The game's pictures (assets/ui): the pop-out coin of each metal, turning."""
    for metal in METALS:
        for i, img in enumerate(small_coins(metal)):
            img.save(os.path.join(out, "drackpop_%s_%d.png" % (metal, i)))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    if "--game" in sys.argv:
        write(sys.argv[1])
        sys.exit()
    sheet(sys.argv[1])
    pop(sys.argv[1])
