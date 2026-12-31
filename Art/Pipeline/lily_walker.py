"""The little crab machine that may visit her one day (Design/walker.md): a review sheet of three body shapes beside her.
Original design: brass and copper shell, her red horns, emerald eyes behind dark glass, six legs and a pair of pincers.
Usage: python -I lily_walker.py <out_dir>   -> walker_sheet.png. Nothing here goes into the game yet.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_round
from lily_pixels import MAT, Canvas, rgb
from lily_round import form


def grow(m):
    """One pixel to all four sides, on a canvas of any size (the shared one only knows her canvas)."""
    p = np.pad(m, 1)
    return m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


lily_round.grow = grow

W, H, CX, GR = 132, 92, 66, 89          # feet on row GR
MAT.update({"wk_shell": ("eeb062", "c97b38", "8f4a28", "3a1a16"), "wk_brass": ("f6cf72", "d09a3a", "8a5a22", "3a1a16"),
            "wk_far": ("a8683a", "7c4426", "56301f", "2a1414"), "wk_belly": ("fbeed6", "e6cba4", "b28a66", "3a1a16"),
            "wk_horn": ("ee6a4d", "d9432e", "962622", "4a1418"), "wk_claw": ("6a5a5c", "42343a", "281e24", "160e12"),
            "wk_glass": ("2b6f74", "173d44", "0e272e", "0c1518"), "wk_gem": ("c8f6d8", "4fc48a", "1f7a5c", "0f3a34"),
            "wk_wood": ("b07a4a", "84522e", "5a341f", "2a1614")})


def c(mat, i):
    return (*rgb(MAT[mat][i]), 255)


def blank():
    cv = Canvas()
    cv.px = np.zeros((H, W, 4), dtype=np.uint8)           # (the shared canvas has her size)
    return cv


def flip(curve):
    return [(2 * CX - x, y, r) for x, y, r in curve]


def put(cv, x, y, colour):
    cv.px[int(round(y)), int(round(x))] = colour


def paint(cv, mask, tone, mat):
    cv.px[grow(mask) & ~mask] = c(mat, 3)
    for i in range(3):
        cv.px[mask & (tone == i)] = c(mat, i)


def shell(cv, cy, rx, ry, cut, mat="wk_shell", size=(14, 9), power=2.0):
    """A domed shell of overlapping scales, cut off flat at row `cut`, with a brass rim along the cut."""
    yy, xx = np.mgrid[0:H, 0:W]
    nx, ny = (xx - CX) / rx, (yy - cy) / ry
    mask = (np.abs(nx) ** power + np.abs(ny) ** power <= 1) & (yy <= cut)
    mask &= np.roll(mask, 1, 1) | np.roll(mask, -1, 1)            # no lone pixel on the top
    lit = np.hypot(nx + 0.32, ny + 0.5)                           # distance from the lit spot, up on the left
    tone = np.where(lit < 0.5, 0, np.where(lit > 1.12, 2, 1))
    s, h = size
    u = np.arcsin(np.clip(nx / np.sqrt(np.clip(1 - ny ** 2, 0.05, 1)), -1, 1)) * rx * 0.9
    v = np.arcsin(np.clip(ny, -1, 1)) * ry * 0.9 + 200
    row = np.floor(v / h)
    du = np.abs(((u / s + row / 2 + 0.5) % 1) - 0.5) * 2          # 0 in the middle of a scale, 1 where two meet
    edge = (v - row * h) - (h - 0.5) * (1 - 0.8 * du ** 2)
    paint(cv, mask, tone, mat)
    inner = mask & ~grow(~mask)
    arc = inner & (np.abs(edge) < 0.5) & (np.abs(nx) < 0.86)
    for i, deep in ((0, 1), (1, 2)):
        cv.px[arc & (tone == i)] = c(mat, deep)
    cv.px[arc & (tone == 2)] = (112, 56, 34, 255)
    for k, t in enumerate((0, 1, 2)):                             # the rim
        r = (yy == cut - 2 + k) & mask
        cv.px[r] = c("wk_brass", t)
    return mask


def leg(cv, hip, knee, foot, far=False, thick=3.6):
    """One leg, its mirror twin too: plated thigh up to the knee, brass shin, dark claw."""
    up, low = ("wk_far", "wk_far") if far else ("wk_shell", "wk_brass")
    mid = ((knee[0] * 2 + foot[0] * 3) / 5, (knee[1] * 2 + foot[1] * 3) / 5)
    for f in (list, flip):
        form(cv, f([(*mid, thick * 0.5), (foot[0], foot[1] - 1, 0.7)]), "wk_claw")
        form(cv, f([(*knee, thick * 0.62), (*mid, thick * 0.55)]), low)
        form(cv, f([(*hip, thick * 0.8), ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2 - 1.5, thick), (*knee, thick * 0.75)]), up)
        form(cv, f([(*knee, thick * 0.5)]), "wk_brass" if not far else "wk_far")


def pincer(cv, arm, palm, r, right=False, open_=1.0):
    """An arm and a crab's claw that points up, thumb on the inside."""
    f = flip if right else list
    x, y = palm
    form(cv, f([(*p, 2.1) for p in arm] + [(x, y + r * 0.6, 2)]), "wk_brass")
    form(cv, f([(x + r * 0.5, y, r * 0.5), (x + r * (0.9 + 0.2 * open_), y - r * 0.9, r * 0.34), (x + r * 0.55, y - r * 1.75, 0.6)]), "wk_horn")
    form(cv, f([(x, y + r * 0.2, r * 0.85), (x - r * 0.45, y - r * 0.8, r * 0.62), (x - r * 0.25, y - r * 1.6, r * 0.34), (x + r * 0.2, y - r * 2.05, 0.6)]),
         "wk_horn")


def horns(cv, base, mid, tip, r=3.0):
    for f in (list, flip):
        curve = f([(*base, r), (*mid, r * 0.75), (*tip, 0.5)])
        form(cv, curve, "wk_horn")
        for t in (0.25, 0.5, 0.75):                               # rings
            a, b = (np.array(curve[0]), np.array(curve[1])) if t < 0.5 else (np.array(curve[1]), np.array(curve[2]))
            p = a + (b - a) * ((t * 2) % 1)
            put(cv, p[0], p[1], c("wk_horn", 2))
            put(cv, p[0], p[1] - 1, c("wk_horn", 2))


def tail(cv, pts):
    """Plate after plate, the end a red spade."""
    n = len(pts)
    x, y, _ = pts[-1]
    form(cv, [(x, y, 2.2), (x + 3, y - 4, 2.4), (x + 3.5, y - 8, 0.5)], "wk_horn")
    for i in range(n - 1, -1, -1):
        form(cv, [pts[i]], "wk_shell" if i % 2 else "wk_brass")


def face(cv, y, w, h, look=0, lids="open"):
    """A dark glass band in a brass frame with two emerald lights for eyes; freckle rivets under it."""
    yy, xx = np.mgrid[0:H, 0:W]
    band = (np.abs((xx - CX) / w) ** 3.2 + np.abs((yy - y) / h) ** 3.2) <= 1
    frame = grow(grow(band))
    paint(cv, frame, np.where(yy < y - h * 0.3, 0, np.where(yy > y + h * 0.5, 2, 1)), "wk_brass")
    cv.px[grow(band) & ~band] = c("wk_brass", 2)
    cv.px[band] = c("wk_glass", 1)
    cv.px[band & (yy > y + h * 0.45)] = c("wk_glass", 2)
    for k in range(3):                                            # a glint on the glass
        put(cv, CX - w * 0.72 + k, y - h * 0.35 - k * 0.7, c("wk_glass", 0))
    for side in (-1, 1):
        ex, ey = CX + side * w * 0.46 + look, y
        eye = (np.abs(xx - ex) / 3.4) ** 2 + (np.abs(yy - ey) / (h * 0.68)) ** 2 <= 1
        if lids == "sly":
            eye &= yy >= ey - 1 + (0.35 * (ex - xx) * side)
        if lids == "happy":
            eye &= ~((np.abs(xx - ex) / 2.6) ** 2 + (np.abs(yy - ey - 1.6) / (h * 0.62)) ** 2 <= 1) & (yy <= ey + 1)
        cv.px[eye] = c("wk_gem", 1)
        cv.px[eye & (yy > ey + 1)] = c("wk_gem", 2)
        if lids != "happy":
            for dx, dy in ((-1, -1), (0, -1), (-1, 0)):
                if eye[int(round(ey + dy)), int(round(ex + dx))]:
                    put(cv, ex + dx, ey + dy, (255, 255, 255, 255))
    for side in (-1, 1):
        for dx, dy in ((0, 0), (3, 0), (1.5, 2)):
            put(cv, CX + side * (w * 0.5 + dx), y + h + 5 + dy, c("wk_belly", 0))


def belly(cv, y, w, h):
    form(cv, [(CX - w, y, h), (CX, y + 1, h + 1), (CX + w, y, h)], "wk_belly")
    for k in range(-2, 3):
        x = CX + k * w * 0.42
        for dy in range(int(h)):
            put(cv, x, y + 1 + dy, c("wk_belly", 2))


def dome():
    """A: tall round shell, the friendliest."""
    cv = blank()
    tail(cv, [(94, 62, 5), (102, 60, 4.4), (108, 55, 3.8), (111, 48, 3.3), (111, 41, 2.8)])
    leg(cv, (44, 66), (30, 54), (24, 82), far=True, thick=3)
    belly(cv, 72, 18, 6)
    leg(cv, (44, 70), (24, 60), (13, GR - 2))
    leg(cv, (48, 74), (34, 68), (30, GR))
    horns(cv, (48, 36), (39, 27), (38, 14))
    shell(cv, 58, 31, 31, 71)
    face(cv, 58, 19, 5.5)
    pincer(cv, [(46, 74), (43, 80)], (50, 80), 4.6)
    pincer(cv, [(46, 74), (43, 80)], (50, 80), 4.6, right=True)
    return cv


def broad():
    """B: low and very wide, one great claw and one small, quick and cheeky."""
    cv = blank()
    tail(cv, [(104, 66, 4.2), (111, 62, 3.8), (116, 56, 3.4), (118, 49, 3), (117, 42, 2.6)])
    leg(cv, (38, 68), (20, 52), (12, 80), far=True, thick=2.8)
    belly(cv, 74, 24, 5)
    leg(cv, (36, 70), (15, 60), (4, GR - 2), thick=3.4)
    leg(cv, (42, 74), (26, 68), (21, GR), thick=3.4)
    horns(cv, (43, 52), (32, 42), (25, 32), r=3.2)
    shell(cv, 70, 42, 25, 74, size=(15, 8), power=2.3)
    face(cv, 64, 22, 4.6, lids="sly")
    pincer(cv, [(40, 77), (32, 84)], (30, 80), 6.6)
    pincer(cv, [(48, 76), (45, 82)], (50, 82), 4, right=True)
    return cv


def hoarder():
    """C: a hermit crab whose house is a treasure chest, a crystal lamp on top; shy."""
    cv = blank()
    yy, xx = np.mgrid[0:H, 0:W]
    leg(cv, (46, 68), (30, 58), (24, 82), far=True, thick=2.8)
    for x, y, h, lean in ((60, 14, 10, -3), (73, 15, 9, 3), (66, 14, 14, 0)):                  # gems sticking out of the lid
        form(cv, [(x, y + 2, 3), (x + lean * 0.5, y - h * 0.4, 2.6), (x + lean, y - h * 0.75, 0.6)], "wk_gem")
    lid = ((np.abs((xx - CX) / 30) ** 3 + np.abs((yy - 32) / 19) ** 3) <= 1) & (yy <= 32)
    lid &= np.roll(lid, 1, 1) | np.roll(lid, -1, 1)
    paint(cv, lid, np.where(yy < 18, 0, np.where(yy > 26, 2, 1)), "wk_wood")
    box = (np.abs(xx - CX) <= 28) & (yy >= 35) & (yy <= 64)
    paint(cv, box, np.where(yy < 38, 0, np.where(yy > 52, 2, 1)), "wk_wood")
    for y in (20, 26, 43, 50, 57):                                                          # planks
        cv.px[(yy == y) & (lid | box) & ~grow(~(lid | box))] = c("wk_wood", 3)
    for x0 in (-22, 22):                                                                    # bands
        b = (np.abs(xx - CX - x0) <= 2) & (lid | box)
        cv.px[b] = c("wk_brass", 1)
        cv.px[b & (xx == CX + x0 - 2)] = c("wk_brass", 0)
        cv.px[b & (xx == CX + x0 + 2)] = c("wk_brass", 2)
    seam = (np.abs(xx - CX) <= 29) & (yy >= 32) & (yy <= 35)
    paint(cv, seam, yy - 32, "wk_brass")
    form(cv, [(CX, 35, 3.6)], "wk_brass")
    put(cv, CX, 35, c("wk_claw", 3)); put(cv, CX, 36, c("wk_claw", 3))
    belly(cv, 77, 15, 4)
    leg(cv, (45, 72), (25, 63), (14, GR - 2), thick=3.4)
    leg(cv, (49, 76), (36, 71), (32, GR), thick=3.2)
    horns(cv, (48, 54), (39, 49), (33, 41), r=2.6)
    shell(cv, 70, 25, 22, 76, size=(12, 8))
    face(cv, 64, 16, 5.2, lids="happy")
    pincer(cv, [(50, 78), (46, 83)], (53, 83), 4)
    pincer(cv, [(50, 78), (46, 83)], (53, 83), 4, right=True)
    return cv


SHAPES = (("A", "Dome", dome), ("B", "Broad", broad), ("C", "Hoarder", hoarder))


def sheet(out):
    lily = Image.open(os.path.join(HERE, "..", "..", "assets", "sprites", "lily", "idle_00.png")).convert("RGBA")
    pics = [(k, n, Image.fromarray(f().px.astype("uint8"), "RGBA")) for k, n, f in SHAPES]
    pad, z = 24, 4
    size = (3 * W * z + 4 * pad, 60 + H * z + 90 + 290)
    im = Image.new("RGBA", size, (236, 232, 224, 255))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for i, (k, n, p) in enumerate(pics):
        x = pad + i * (W * z + pad)
        d.text((x, 18), f"{k}  {n}", fill=(60, 44, 40), font=font)
        im.alpha_composite(p.resize((W * z, H * z), 0), (x, 60))
        d.line((x, 60 + (GR + 1) * z, x + W * z, 60 + (GR + 1) * z), fill=(180, 170, 158), width=2)
    base = size[1] - 24                                                                     # game size: two screen pixels each
    d.text((pad, 60 + H * z + 22), "Game size, beside her", fill=(60, 44, 40), font=font)
    d.line((pad, base, size[0] - pad, base), fill=(180, 170, 158), width=2)
    for i, (_, _, p) in enumerate(pics):
        x = pad + i * (W * z + pad)
        im.alpha_composite(lily.resize((lily.width * 2, lily.height * 2), 0), (x - 20, base - 122 * 2))
        im.alpha_composite(p.resize((W * 2, H * 2), 0), (x + 180, base - (GR + 1) * 2))
    os.makedirs(out, exist_ok=True)
    im.convert("RGB").save(os.path.join(out, "walker_sheet.png"))


if __name__ == "__main__":
    sheet(sys.argv[1])
