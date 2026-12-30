"""Practice targets for Lily's bow: a review sheet of designs, each beside her at the game's scale. She stands to the right and shoots
to the left, so the face is seen three-quarters on from her side: the rings can be read and the arrows stick out toward her.
The user's pick is B, raised so that the gold is level with her bow, on E's post (target_00.png, shown by src/Body/TargetWindow.cs).
Usage: python -I lily_target.py <out_dir> [--sheet]   -> target_00.png (and targets.png)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_bow_designs as lbd
from lily_hook import big, over
from lily_pixels import rgb

W, H = 84, 92
GROUND = 88                # the row the feet stand on
BOW_UP = 61                # how far above the ground her bow hand is when she shoots level
# light, base, shade, line
ROPE = ("f3d58c", "d9ad5c", "ac7c38", "5b3c18")
HAY = ("f7e08c", "dfb94e", "b0852f", "5e4315")
WOOD = ("b98556", "8f5f3a", "643f26", "2e1a0e")
RINGS = {
    "classic": [("fffaf2", "e2d6cc"), ("3d3a46", "26232d"), ("5cb8e8", "2f86bd"), ("e5573c", "b2332a"), ("ffd84a", "e0a020")],
    "hers": [("fff3e2", "dfc4a4"), ("2c8a8a", "1f6168"), ("fff3e2", "dfc4a4"), ("d9432e", "a32c24"), ("f6cf72", "d89a2c")],
}


class Pic:
    def __init__(self):
        self.px = np.zeros((H, W, 4), dtype=np.uint8)

    def put(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.px[y, x] = (*rgb(c), 255)

    def beam(self, x0, y0, x1, y1, tones, w=3):
        """A straight piece of wood, lit on its left, with its own dark line round it."""
        n = max(abs(x1 - x0), abs(y1 - y0))
        flat = abs(x1 - x0) > abs(y1 - y0)
        for pas in (0, 1):
            for i in range(n + 1):
                x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
                for k in range(-1, w + 1) if pas == 0 else range(w):
                    c = tones[3] if pas == 0 else tones[0 if k == 0 else (1 if k < w - 1 else 2)]
                    self.put(*((x, y + k) if flat else (x + k, y)), c)

    def block(self, x0, y0, x1, y1, upright=False):
        """A piece of turned wood, corners given with its dark line: the corners are rounded off."""
        def inside(x, y, grow=0):
            dx, dy = min(x - x0, x1 - x) - 1 + grow, min(y - y0, y1 - y) - 1 + grow
            return dx >= 0 and dy >= 0 and dx + dy >= 1
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if inside(x, y):
                    at, n = (x - x0 - 1, x1 - x0 - 1) if upright else (y - y0 - 1, y1 - y0 - 1)
                    t = 0 if at == 0 else (2 if at == n - 1 else 1)
                    if not upright and (x == x1 - 1 or x == x1 - 2 and at > 0):
                        t = 2                                            # the end turns away from the light
                    if not upright and x == x0 + 1:
                        t = min(t, 1)
                    self.put(x, y, WOOD[t])
                elif inside(x, y, 1):
                    self.put(x, y, WOOD[3])

    def disc(self, cx, cy, a, b, thick, rings, stuff, rim=5, fray=0):
        """A coiled disc: the edge goes back to the left, the face (half width a, half height b) looks right."""
        def inside(x, y, sx=0.0, grow=0.0):
            return ((x - cx - sx) / (a + grow)) ** 2 + ((y - cy) / (b + grow)) ** 2 <= 1
        for y in range(H):
            for x in range(W):
                back = [s for s in range(thick + 1) if inside(x, y, -s)]
                if not back:
                    if any(inside(x, y, -s, 1.0) for s in range(thick + 1)):
                        self.put(x, y, stuff[3])
                    continue
                if not inside(x, y):                                     # the edge: twisted rope, or straw ends
                    v = (y - cy) / b
                    t = 0 if v < -0.6 else (1 if v < 0.45 else 2)
                    if (y + (x if fray == 0 else 3 * x)) % (4 if fray == 0 else 5) == 0:
                        t = min(2, t + 1)
                    self.put(x, y, stuff[t])
                    continue
                r = np.hypot((x - cx) / a, (y - cy) / b) * b             # rows from the middle
                low = (y - cy) / b + (x - cx) / a > 0.55
                d = b - r
                if d < rim:
                    coil = int(d) % 3
                    t = 2 if coil == 2 else (0 if y < cy - b * 0.3 else 1)
                    if coil != 2 and low:
                        t = min(2, t + 1)
                    if coil == 0 and (x * 2 + y) % 5 == 0:
                        t = 2
                    self.put(x, y, stuff[t])
                else:
                    k = min(len(rings) - 1, int((d - rim) / ((b - rim) / len(rings))))
                    self.put(x, y, rings[k][1 if low else 0])
        if fray:                                                         # loose straws
            for i, (x, y) in enumerate(((cx - thick - 3, cy - b + 5), (cx - thick - a // 2, cy - b), (cx - 4, cy - b - 1), (cx + a // 2 + 1, cy - b + 2),
                                        (cx + a + 1, cy + 5), (cx - thick - a, cy + 6), (cx + a - 1, cy + b - 4))):
                self.put(x, y, stuff[1]), self.put(x + (1 if i % 2 else -1), y - 1, stuff[0])

    def arrow(self, x, y):
        """A plain arrow stuck in the face, its tail toward her."""
        im = lbd.regular_arrow("red")[:, ::-1][:, 8:]                    # the head is buried
        for (j, i) in zip(*np.nonzero(im[..., 3])):
            if 0 <= x + i < W and 0 <= y - 5 + j < H:
                self.px[y - 5 + j, x + i] = im[j, i]


def framed(a, b, cy, thick, rings, rim=5):
    """The disc on a wooden stand: one leg behind, two in front, a ledge under the disc."""
    p = Pic()
    cx = 34
    p.beam(cx - thick, cy, cx - thick - 14, GROUND - 1, WOOD, 2)                    # the leg behind
    p.beam(cx - 3, cy - b - 3, cx - a + 1, GROUND, WOOD)
    p.beam(cx - 1, cy - b - 3, cx + a - 2, GROUND, WOOD)
    p.disc(cx, cy, a, b, thick, rings, ROPE, rim)
    p.beam(cx - a - thick + 3, cy + b - 1, cx + a + 1, cy + b - 1, WOOD, 3)
    return p, (cx, cy)


def on_post(a, b, cy, thick, rings, rim=5):
    """The disc on one straight post with a plank foot: no slanted legs, which step unevenly when they are this long and steep."""
    p = Pic()
    cx = 34
    post = cx - thick // 2 - 2                                                      # under the middle of disc and edge together
    p.block(post - 1, cy - b - 5, post + 4, GROUND - 2, upright=True)
    for i in range(5):                                                              # two short braces, a clean 45 degrees
        for x, t in ((post - 6 + i, 0), (post + 9 - i, 2)):
            p.put(x, GROUND - 4 - i, WOOD[3]), p.put(x, GROUND - 3 - i, WOOD[t])
    p.block(post - 10, GROUND - 3, post + 13, GROUND + 1)                    # the foot
    p.disc(cx, cy, a, b, thick, rings, ROPE, rim)
    for x, into in ((cx - thick - a - 1, 1), (cx + a + 1, -1)):                     # (the ellipse's lone outermost pixel)
        for y in range(H):
            if p.px[y, x, 3] and not p.px[y - 1, x, 3] and not p.px[y + 1, x, 3]:
                p.px[y, x] = 0
                p.put(x + into, y, ROPE[3])
    p.block(post - 4, cy + b, post + 7, cy + b + 4)                          # the block it rests on
    return p, (cx, cy)


def variant(v):
    if v == "B":                                                                    # the user's pick, raised to her bow's height
        return on_post(8, 22, GROUND - BOW_UP, 7, RINGS["classic"], rim=4)
    if v == "A":
        return framed(14, 22, GROUND - 35, 6, RINGS["classic"])
    if v == "C":
        return framed(11, 16, GROUND - 26, 5, RINGS["hers"], rim=4)
    if v == "D":
        p = Pic()
        p.disc(40, GROUND - 19, 12, 19, 20, RINGS["classic"], HAY, rim=4, fray=1)
        return p, (40, GROUND - 19)
    p = Pic()                                                                       # E: a post
    p.beam(30, GROUND - 44, 30, GROUND, WOOD, 4)
    p.beam(22, GROUND - 1, 42, GROUND - 1, WOOD, 2)
    p.disc(34, GROUND - 35, 10, 17, 5, RINGS["hers"], ROPE, rim=5)
    return p, (34, GROUND - 35)


NAMES = {"B": "B  raised: the gold on a post, the gold level with her bow (in the game)", "A": "A  rope disc on a stand, turned to us", "C": "C  small and low, her own colours",
         "D": "D  hay roll, rings painted on its end", "E": "E  small rope disc on a post, her own colours"}


def tile(v, bg, k, lily, hits):
    p, (cx, cy) = variant(v)
    if hits:
        p.arrow(cx + 1, cy - 1), p.arrow(cx - 2, cy + 8)
    hers = lily.shape
    out = np.zeros((max(hers[0], H) + 4, W + 26 + hers[1], 4), dtype=np.uint8)
    out[...] = (*rgb(bg), 255)
    foot = out.shape[0] - 5
    over(out, p.px, 0, foot - GROUND)
    over(out, lily, W + 26, foot - hers[0] + 3)
    out[foot + 1:] = (*rgb("1d222c"), 255)
    return big(out, k)


def sheet(path):
    import lily_bow as lb
    lily = lbd.in_hand(*lb_bow(lb))
    rows = []
    for v in NAMES:
        rows.append((NAMES[v], tile(v, "3b4354", 4, lily, True), tile(v, "e9edf2", 2, lily, False)))
    gap, label = 20, 18
    w = max(a.shape[1] + b.shape[1] for _, a, b in rows) + 3 * gap
    h = sum(a.shape[0] + label + gap for _, a, _ in rows) + gap
    im = Image.new("RGB", (w, h), rgb("2a303d"))
    d = ImageDraw.Draw(im)
    y = gap
    for name, a, b in rows:
        d.text((gap, y), name + "      (right: game size)", fill=(236, 226, 207))
        im.paste(Image.fromarray(a[..., :3]), (gap, y + label))
        im.paste(Image.fromarray(b[..., :3]), (2 * gap + a.shape[1], y + label + a.shape[0] - b.shape[0]))
        y += a.shape[0] + label + gap
    im.save(path)


def lb_bow(lb):
    """The bow as the game has it, and its grip."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily", "bowpart_bow_00.png")
    px = np.asarray(Image.open(here).convert("RGBA"))
    return lbd.strung(px, 17, 32, "e6d6cc", 26), 17, 32


def write_parts(out):
    """The game's picture, cut to its pixels. TargetWindow.cs knows where in it the gold and the feet are: they are printed here."""
    p, (cx, cy) = variant("B")
    ys, xs = np.nonzero(p.px[..., 3])
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    Image.fromarray(p.px[y0:y1 + 1, x0:x1 + 1], "RGBA").save(os.path.join(out, "target_00.png"))
    print("target_00.png %dx%d, gold at %d,%d" % (x1 - x0 + 1, y1 - y0 + 1, cx - x0, cy - y0))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    write_parts(sys.argv[1])
    if "--sheet" in sys.argv:
        sheet(os.path.join(sys.argv[1], "targets.png"))
