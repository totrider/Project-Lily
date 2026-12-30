"""The two thieving birds, redrawn: the magpie and the seagull, facing left (the game mirrors them), feet on the bottom row.
Two styles for each: "natural" (sleek, a bead of an eye) and "chibi" (rounder, a big cheeky eye, nearer to Lily's own look).
Poses: stand, peck, fly1 (wings up), fly2 (level), fly3 (down); in flight the legs are tucked in.
Usage: python -I lily_birds.py <out_dir> --sheet   -> birds_sheet.png, for review
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

W, H = 52, 46
OX, OY = 4, 6                               # the birds are drawn on 44 x 40; this much room was added left and above for the wings
FEET = H - OY - 1
S = 8                                       # shapes are drawn this much larger and then decided pixel by pixel
POSES = ("stand", "peck", "fly1", "fly2", "fly3")

# light, base, shade, line
PAL = {
    "black": ("565c7c", "2f3348", "1e2130", "0b0c14"),
    "white": ("ffffff", "e9edf5", "b9c3d6", "56607a"),
    "blue": ("6cc4f4", "2f7ed2", "1f4f9e", "0c1c44"),
    "teal": ("58c8b4", "23847f", "175a60", "0a2630"),
    "bill": ("8b91a4", "4d5264", "343848", "0b0c14"),
    "shank": ("6a6474", "454050", "322e3c", "15131c"),
    "grey": ("c9d3e4", "98a5bf", "707d9a", "343d56"),
    "tip": ("5a6078", "30354a", "1f2232", "0b0c14"),
    "yellow": ("ffe272", "f6b526", "c9811a", "5e3606"),
    "orange": ("ffb35c", "ee8626", "bb5c16", "552404"),
    "red": ("f0604a", "d8382c", "a02020", "50100c"),
    "iris": ("ffe9a0", "f2c14a", "b9821e", "0b0c14"),
}


def rgba(mat, tone):
    h = PAL[mat][tone]
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def curve(pts, closed=True, n=10):
    """A smooth line through the points (Catmull-Rom); a point given with a third value is a hard corner."""
    out, m = [], len(pts)
    for i in range(m if closed else m - 1):
        p1, p2 = pts[i], pts[(i + 1) % m]
        p0 = p1 if len(p1) > 2 or (not closed and i == 0) else pts[i - 1]
        p3 = p2 if len(p2) > 2 or (not closed and i == m - 2) else pts[(i + 2) % m]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    return out


class Bird:
    def __init__(self):
        self.px = np.zeros((H, W, 4), np.uint8)
        self.mat = np.full((H, W), "", dtype=object)

    def mask(self, pts):
        im = Image.new("L", (W * S, H * S))
        ImageDraw.Draw(im).polygon([((x + OX + 0.5) * S, (y + OY + 0.5) * S) for x, y in curve(pts)], fill=1)
        return np.asarray(im).reshape(H, S, W, S).mean((1, 3)) >= 0.5

    def fill(self, m, mat, tone=1):
        self.px[m] = rgba(mat, tone)
        self.mat[m] = mat
        return m

    def shape(self, pts, mat, tone=1, on=None):
        m = self.mask(pts)
        return self.fill(m if on is None else m & on, mat, tone)

    def edge(self, m, mat, below=None, tone=3):
        """A line round a part, only where it lies on another part of the bird (the outer line comes last)."""
        ring = grow(m) & ~m & (self.px[..., 3] > 0)
        if below is not None:
            ring &= below
        self.px[ring] = rgba(mat, tone)

    def dots(self, pts, mat, tone):
        for x, y in pts:
            self.px[y + OY, x + OX] = rgba(mat, tone)
            self.mat[y + OY, x + OX] = mat

    def outline(self):
        body = self.px[..., 3] > 0
        for y, x in zip(*np.nonzero(grow(body) & ~body)):
            near = [self.mat[j, i] for j, i in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)) if 0 <= j < H and 0 <= i < W and body[j, i]]
            self.px[y, x] = rgba(near[0], 3)


def grow(m):
    g = m.copy()
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    return g


def at(pts, dx=0, dy=0):
    return [(p[0] + dx, p[1] + dy, *p[2:]) for p in pts]


def turned(pts, about, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return [(about[0] + (p[0] - about[0]) * c - (p[1] - about[1]) * s, about[1] + (p[0] - about[0]) * s + (p[1] - about[1]) * c, *p[2:]) for p in pts]


def legs(b, mat, xs, top, pose):
    """Standing: two legs with three toes; in flight they are tucked along the belly and only the toes show."""
    if pose.startswith("fly"):
        b.dots([(xs[1] + 4, top), (xs[1] + 5, top), (xs[1] + 6, top + 1)], mat, 1)
        return
    for k, x in enumerate(xs):
        for y in range(top, FEET):
            b.dots([(x, y)], mat, 1 if k == 0 else 2)
        b.dots([(x - 2, FEET - 1), (x - 1, FEET - 1), (x + 1, FEET - 1)], mat, 0 if k == 0 else 1)


def eye(b, x, y, chibi, iris=None):
    """x, y = the eye's middle. The big one is half lidded, the lid sloping down to the bill: up to no good."""
    if not chibi:
        b.dots([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], "black", 3)
        b.dots([(x, y)], "white", 0)
        if iris:
            b.dots([(x + 1, y + 1)], *iris)
        return
    b.dots([(x + dx, y + dy) for dx in range(-1, 3) for dy in range(4)], *(iris or ("white", 0)))
    b.dots([(x - 1, y), (x - 1, y + 3), (x + 2, y + 3)], *(("white", 1) if iris else ("black", 1)))
    b.dots([(x, y + 1), (x + 1, y + 1), (x, y + 2), (x + 1, y + 2)], "black", 3)
    b.dots([(x, y + 1)], "white", 0)
    if iris:
        b.dots([(x - 2, y), (x - 1, y), (x, y - 1), (x + 1, y - 1), (x + 2, y - 2), (x + 3, y)], "black", 1)


# the near wing in flight: leading edge first, from the shoulder; the tips are cut into fingers
def wing(b, pose, root, cloth, tips, under, length=1.0):
    x, y = root
    L = length
    if pose == "fly1":
        far = [(x - 2, y + 1), (x - 1, y - 8 * L), (x + 3, y - 15 * L, 1), (x + 5, y - 9 * L), (x + 6, y, 1)]
        near = [(x - 1, y + 2), (x + 2, y - 7 * L), (x + 8, y - 15 * L), (x + 13, y - 19 * L, 1), (x + 14, y - 14 * L), (x + 13, y - 7 * L), (x + 11, y + 2)]
        tip = [(x + 4, y - 10 * L), (x + 8, y - 22 * L), (x + 18, y - 22 * L), (x + 17, y - 10 * L, 1), (x + 10, y - 9.5 * L)]
        fingers = [((x + 9, y - 10 * L), (x + 12, y - 17 * L)), ((x + 12, y - 9 * L), (x + 13, y - 14 * L))]
        rows = [[(x + 3, y - 4 * L), (x + 8, y - 5 * L), (x + 13, y - 5 * L)]]
    elif pose == "fly2":
        far = None
        near = [(x - 2, y), (x + 4, y - 3), (x + 12, y - 5 * L), (x + 20 * L, y - 6 * L, 1), (x + 18 * L, y - 2), (x + 12, y + 2), (x + 5, y + 4)]
        tip = [(x + 11 * L, y - 9), (x + 22 * L, y - 9), (x + 22 * L, y + 4), (x + 12 * L, y + 4)]
        fingers = [((x + 13 * L, y - 0.5), (x + 18 * L, y - 4))]
        rows = [[(x + 3, y + 1), (x + 8, y), (x + 13, y - 2)]]
    else:
        far = None
        near = [(x - 2, y), (x + 5, y - 2), (x + 10, y + 1), (x + 12, y + 6 * L), (x + 10, y + 15 * L, 1), (x + 6, y + 12 * L), (x + 2, y + 6 * L)]
        tip = [(x + 1, y + 8 * L), (x + 14, y + 7 * L), (x + 14, y + 18 * L), (x + 3, y + 18 * L)]
        fingers = [((x + 7, y + 8 * L), (x + 9, y + 13 * L))]
        rows = [[(x + 1, y + 4 * L), (x + 6, y + 4 * L), (x + 11, y + 3 * L)]]
    m = b.mask(near)
    b.edge(m, cloth, tone=3)
    b.fill(m, cloth, 1)
    lead = m & ~shift(m, 1, 2)                          # lit along the front edge
    b.px[lead] = rgba(cloth, 0)
    trail = m & ~shift(m, -2, -1)
    b.px[trail & ~lead] = rgba(cloth, 2)
    t = b.mask(tip) & m
    b.fill(t, tips, 1)
    b.px[t & lead] = rgba(tips, 0)
    b.px[t & trail & ~lead] = rgba(tips, 2)
    for row in rows:
        b.px[stroke(row) & m & ~t] = rgba(cloth, 2)
    for f in fingers:
        b.px[stroke(f) & m] = rgba(under, 3)


def far_wing(b, pose, root, cloth, tips, L):
    """The other wing, seen behind her body when they are up."""
    if pose != "fly1":
        return
    x, y = root
    m = b.shape([(x - 1, y + 3), (x - 2, y - 6 * L), (x, y - 13 * L), (x + 3, y - 18 * L, 1), (x + 6, y - 11 * L), (x + 7, y + 2)], cloth, 2)
    b.shape([(x - 6, y - 11 * L), (x - 2, y - 22 * L), (x + 9, y - 20 * L), (x + 8, y - 9 * L)], tips, 2, m)


def shift(m, dx, dy):
    out = np.zeros_like(m)
    out[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = m[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
    return out


def stroke(pts):
    im = Image.new("L", (W, H))
    ImageDraw.Draw(im).line([(round(x) + OX, round(y) + OY) for x, y in pts], fill=1)
    return np.asarray(im) > 0


def lit(b, m, mat, r=2):
    top = m & ~shift(m, r - 1, r)
    low = m & ~shift(m, -(r - 1), -r)
    b.px[low] = rgba(mat, 2)
    b.px[top] = rgba(mat, 0)


def head_place(style, pose):
    """How far the head moves from its standing place."""
    if pose == "peck":
        return (-3, 11) if style == "natural" else (-2, 7)
    return (-3, 2) if pose.startswith("fly") else (0, 0)


def magpie(pose, style):
    b, fly, low, chibi = Bird(), pose.startswith("fly"), pose == "peck", style == "chibi"
    dy = -4 if fly else 0
    dx, dh = head_place(style, pose)
    # the tail: long, stepped, shot with blue and green
    root = (25, 27 + dy)
    tail = [(22, 24 + dy, 1), (31, 22 + dy), (41, 18 + dy, 1), (42, 20 + dy, 1), (33, 26 + dy), (24, 29 + dy, 1)]
    tail = turned(tail, root, -14 if low else (12 if fly else 0))
    t = b.shape(tail, "blue", 1)
    b.px[t & ~shift(t, 0, 1)] = rgba("teal", 0)
    under = t & ~shift(t, 0, -2)
    b.fill(under, "black", 1)
    if fly:
        far_wing(b, pose, (15, 21 + dy), "black", "white", 0.95)
    legs(b, "shank", (16, 20), 32 + dy, pose)
    # the body, white below, black above
    body = b.shape([(12, 19 + dy), (10, 25 + dy), (13, 31 + dy), (20, 32.5 + dy), (26, 28 + dy), (25, 23 + dy), (19, 18 + dy)] if not chibi else
                   [(11, 20 + dy), (9, 26 + dy), (12, 32 + dy), (20, 33 + dy), (26, 28 + dy), (25, 22 + dy), (18, 18 + dy)], "white", 1)
    lit(b, body, "white")
    b.shape([(6, 14 + dy), (28, 14 + dy), (29, 25 + dy), (24, 28 + dy), (18, 25 + dy), (13, 26.5 + dy), (8, 26 + dy)], "black", 1, body)
    b.shape([(6, 23 + dy), (13, 23.5 + dy), (13, 27 + dy), (8, 27 + dy)], "black", 2, body & (b.mat == "black"))
    # neck and head
    hx, hy, hr = (11, 16, 4.6) if not chibi else (12, 16, 6.6)
    hx, hy = hx + dx, hy + dh + (dy if fly else 0)
    b.shape([(hx - hr * .6, hy + 1), (hx + hr * .6, hy + 1), (20, 21 + dy), (18, 25 + dy), (11, 25 + dy)], "black", 1)
    head = b.mask([(hx - hr, hy + .4), (hx - hr * .6, hy - hr * .8), (hx + .3, hy - hr), (hx + hr * .85, hy - hr * .6), (hx + hr, hy + .6), (hx + hr * .5, hy + hr * .85), (hx - hr * .5, hy + hr * .8)])
    b.fill(head, "black", 1)
    crown = head & ~shift(head, 1, 2)
    b.px[crown & (np.indices((H, W))[1] - OX > hx - hr * .7)] = rgba("black", 0)
    # the bill, a hook at its end
    a = 38 if low else 0
    bill = [(hx - hr + 1, hy - 1.4, 1), (hx - hr - 2, hy - .8), (hx - hr - 4.6, hy + 1.6, 1), (hx - hr - 2, hy + 1.9), (hx - hr + 1, hy + 2, 1)]
    bm = b.mask(turned(bill, (hx, hy), -a))
    bm &= ~head
    b.fill(bm, "bill", 1)
    b.px[bm & ~shift(bm, 0, 1)] = rgba("bill", 0)
    eye(b, round(hx - (1.4 if not chibi else 2.4)), round(hy - (1 if not chibi else .6)), chibi)
    # wings
    if fly:
        wing(b, pose, (15, 22 + dy), "blue", "white", "black", 0.95)
        shoulder = b.shape([(13, 22 + dy), (17, 19 + dy), (21, 21 + dy), (18, 24 + dy)], "white", 1)
        b.px[shoulder & ~shift(shoulder, 0, 1)] = rgba("white", 0)
    else:
        w = [(14, 21), (19, 19.5), (25, 22.5), (31, 26, 1), (24, 28.2), (17, 27)]
        m = b.mask(w)
        b.edge(m, "black")
        b.fill(m, "blue", 1)
        b.px[m & ~shift(m, 0, 1)] = rgba("blue", 0)
        b.fill(m & ~shift(m, 0, -2), "blue", 2)
        b.px[stroke([(20, 25), (29, 26)]) & m] = rgba("blue", 3)
        patch = b.shape([(13, 21.5), (18, 19), (23, 21), (20, 23.6), (15, 24)], "white", 1, m)
        b.px[patch & ~shift(patch, 0, -1)] = rgba("white", 2)
        b.px[patch & ~shift(patch, 0, 1)] = rgba("white", 0)
    b.outline()
    return b


def seagull(pose, style):
    b, fly, low, chibi = Bird(), pose.startswith("fly"), pose == "peck", style == "chibi"
    dy = -4 if fly else 0
    dx, dh = head_place(style, pose)
    t = b.shape([(24, 23 + dy, 1), (34, 24 + dy, 1), (35, 27 + dy, 1), (25, 29.5 + dy, 1)], "white", 1)
    b.px[t & ~shift(t, 0, -2)] = rgba("white", 2)
    if fly:
        far_wing(b, pose, (15, 21 + dy), "grey", "tip", 1.0)
    legs(b, "orange", (17, 21), 32 + dy, pose)
    body = b.shape([(11, 19 + dy), (9, 25 + dy), (12, 31 + dy), (20, 33 + dy), (27, 29.5 + dy), (27, 24 + dy), (20, 19 + dy)] if not chibi else
                   [(10, 20 + dy), (8, 26 + dy), (12, 32.4 + dy), (20, 33.6 + dy), (27, 30 + dy), (27, 23 + dy), (19, 18.5 + dy)], "white", 1)
    b.px[body & ~shift(body, 0, -3)] = rgba("white", 2)
    hx, hy, hr = (11.5, 14.5, 4.6) if not chibi else (12, 15.5, 6.8)
    hx, hy = hx + dx, hy + dh + (dy if fly else 0)
    b.shape([(hx - hr * .7, hy + 1), (hx + hr * .6, hy + 1), (20, 22 + dy), (17, 26 + dy), (10, 25 + dy)], "white", 1)
    head = b.mask([(hx - hr, hy), (hx - hr * .7, hy - hr * .75), (hx, hy - hr), (hx + hr * .8, hy - hr * .65), (hx + hr, hy + .5), (hx + hr * .5, hy + hr * .85), (hx - hr * .5, hy + hr * .85)])
    b.fill(head, "white", 1)
    b.px[head & ~shift(head, 1, 2)] = rgba("white", 0)
    b.px[head & ~shift(head, -1, -1) & (np.indices((H, W))[1] - OX > hx)] = rgba("white", 2)
    # the bill: thick, hooked, with the red spot under its end
    a = 34 if low else 0
    bill = [(hx - hr + 1, hy - 1.6, 1), (hx - hr - 3, hy - 1.4), (hx - hr - 5.6, hy + .4, 1), (hx - hr - 5.2, hy + 2.4, 1), (hx - hr - 3, hy + 2.3), (hx - hr + 1, hy + 2.4, 1)]
    bm = b.mask(turned(bill, (hx, hy), -a)) & ~head
    b.fill(bm, "yellow", 1)
    b.px[bm & ~shift(bm, 0, 1)] = rgba("yellow", 0)
    b.px[bm & ~shift(bm, 0, -1)] = rgba("yellow", 2)
    spot = turned([(hx - hr - 3.4, hy + 1.6)], (hx, hy), -a)[0]
    b.dots([(round(spot[0]), round(spot[1])), (round(spot[0]) + 1, round(spot[1]))], "red", 1)
    eye(b, round(hx - (1.6 if not chibi else 2.4)), round(hy - (1 if not chibi else .8)), chibi, ("iris", 1))
    if fly:
        wing(b, pose, (15, 22 + dy), "grey", "tip", "tip", 1.0)
    else:
        w = [(13, 22), (18, 20), (25, 22), (31, 25), (38, 26.4, 1), (31, 28.4), (23, 29), (16, 27.4)]
        m = b.mask(w)
        b.edge(m, "grey", tone=2)
        b.fill(m, "grey", 1)
        b.px[m & ~shift(m, 1, 1)] = rgba("grey", 0)
        b.px[m & ~shift(m, 0, -2)] = rgba("grey", 2)
        tip = b.shape([(29, 22), (40, 24), (40, 30), (30, 30)], "tip", 1, m)
        b.px[tip & ~shift(tip, 0, 1)] = rgba("tip", 0)
        b.dots([(28, 27), (28, 26), (33, 27)], "white", 0)
        b.px[stroke([(19, 26), (26, 26)]) & m] = rgba("grey", 2)
    b.outline()
    return b


BIRDS = {"magpie": magpie, "seagull": seagull}


def picture(bird, pose, style):
    return Image.fromarray(BIRDS[bird](pose, style).px, "RGBA")


def sheet(out):
    """Per bird: today's, then each style; every pose 5x, and all of them once at the size they have in the game (2x)."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
    z, cw, ch = 5, W * 5 + 10, H * 5 + 10
    im = Image.new("RGBA", (cw * 5 + 580, ch * 6 + 20), (104, 126, 140, 255))
    pen = ImageDraw.Draw(im)
    row = 0
    for bird in BIRDS:
        for style in ("today", "natural", "chibi"):
            y = row * ch + 10
            for k, pose in enumerate(POSES):
                if style == "today":
                    path = os.path.join(here, f"critter_{bird}_{pose}_00.png")
                    if pose == "fly3" or not os.path.exists(path):
                        continue
                    p = Image.open(path).convert("RGBA")
                else:
                    p = picture(bird, pose, style)
                big = p.resize((p.width * z, p.height * z), 0)
                im.alpha_composite(big, (k * cw + (cw - big.width) // 2, y + H * z - big.height))
                small = p.resize((p.width * 2, p.height * 2), 0)
                im.alpha_composite(small, (cw * 5 + 5 + (k % 3) * 108 + (104 - small.width) // 2, y + (k // 3) * 100 + 92 - small.height))
            pen.text((8, y), f"{bird}: {style}", fill="white")
            row += 1
    lily = Image.open(os.path.join(here, "idle_00.png")).convert("RGBA")
    im.alpha_composite(lily.resize((lily.width * 2, lily.height * 2), 0), (cw * 5 + 340, ch))
    im.save(os.path.join(out, "birds_sheet.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(sys.argv[1])
