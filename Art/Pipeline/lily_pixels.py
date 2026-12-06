"""Lily as real pixel art, drawn by code (no 3D, no anti-aliasing): front-facing chibi kobold.

Usage: python -I lily_pixels.py <out_dir>        writes idle_NN, walk_NN, fall_NN, carried_NN and sheet_x4.png
The art walks toward the viewer's left (tail trails on the right); the game mirrors it for the other direction.
Canvas 64x72. Soles of the feet end on row 70, outline on row 71.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

W, H = 64, 72

# material: (highlight, base, shade, line)
MAT = {
    "red": ("ee6a4d", "d9432e", "b2332a", "6a1c1c"),
    "horn": ("e9644a", "c4382b", "962622", "5a1717"),
    "cream": ("fff3e2", "f6d8bb", "dfae90", "9a6552"),
    "teal": ("59b8b0", "2c8a8a", "1f6168", "113d44"),
    "mustard": ("f6cf72", "e0a93b", "b8802a", "6e4a14"),
    "leather": ("b07a52", "8a5a36", "5e3a22", "2e1a0e"),
    "gem": ("c8f6fb", "49d6e8", "2a93a8", "17606e"),
    "white": ("ffffff", "fffaf2", "e6d6cc", "9a8a86"),
    "green": ("7be89a", "2fb860", "1b7d42", "0f4a28"),
    "ink": ("2a1014", "2a1014", "2a1014", "2a1014"),
    "claw": ("4a3a40", "2a1f22", "2a1f22", "1b1215"),
    "mouth": ("7a2530", "7a2530", "5a1a24", "2a1014"),
}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ mask + paint helpers
def _draw(fn):
    img = Image.new("L", (W, H), 0)
    fn(ImageDraw.Draw(img))
    return np.array(img) > 0


def ell(x0, y0, x1, y1):
    return _draw(lambda d: d.ellipse([x0, y0, x1, y1], fill=255))


def poly(*pts):
    return _draw(lambda d: d.polygon(list(pts), fill=255))


def rect(x0, y0, x1, y1):
    return _draw(lambda d: d.rectangle([x0, y0, x1, y1], fill=255))


def line(pts, width=1):
    return _draw(lambda d: d.line(list(pts), fill=255, width=width))


def stamp(points_radii):
    """Union of discs: [(x, y, r), ...] (used for tails and limbs)."""
    def go(d):
        for x, y, r in points_radii:
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return _draw(go)


def shift(m, dx, dy):
    out = np.zeros_like(m)
    ys, xs = slice(max(dy, 0), H + min(dy, 0)), slice(max(dx, 0), W + min(dx, 0))
    yd, xd = slice(max(-dy, 0), H + min(-dy, 0)), slice(max(-dx, 0), W + min(-dx, 0))
    out[ys, xs] = m[yd, xd]
    return out


def grow(m):
    return m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)


def mirror(m):
    return m[:, ::-1]


class Canvas:
    def __init__(self):
        self.px = np.zeros((H, W, 4), dtype=np.uint8)

    def paint(self, mask, mat, outline=True, shade=True, rim=2, clip=None):
        hi, base, sh, line_c = (rgb(c) for c in MAT[mat])
        if clip is not None:
            mask = mask & clip
        self.px[mask] = (*base, 255)
        if shade:
            top = mask & ~shift(mask, rim, rim)
            bottom = mask & ~shift(mask, -rim, -rim)
            self.px[top] = (*hi, 255)
            self.px[bottom & ~top] = (*sh, 255)
        if outline:
            ring = grow(mask) & ~mask
            self.px[ring] = (*line_c, 255)

    def dots(self, pts, mat, tone=1):
        c = rgb(MAT[mat][tone])
        for x, y in pts:
            if 0 <= x < W and 0 <= y < H:
                self.px[y, x] = (*c, 255)

    def blit(self, other, mirrored=False):
        o = other.px[:, ::-1] if mirrored else other.px
        m = o[..., 3] > 0
        self.px[m] = o[m]

    def image(self):
        return Image.fromarray(self.px, "RGBA")


# ------------------------------------------------------------------ the character
def draw_lily(p):
    """p: pose parameters (see POSE_DEFAULT)."""
    P = dict(POSE_DEFAULT)
    P.update(p)
    cv = Canvas()
    dy, dx = P["bob"], P["sway"]   # whole upper body offset
    hdx = P["head_dx"]

    # ---- tail (behind everything), toward the viewer's right
    t = P["tail"]  # (tip_x, tip_y, mid_x, mid_y)
    base = (41 + dx, 58)
    mid = (t[2], t[3])
    tip = (t[0], t[1])
    pts = []
    for i in range(0, 17):
        u = i / 16
        x = (1 - u) ** 2 * base[0] + 2 * (1 - u) * u * mid[0] + u * u * tip[0]
        y = (1 - u) ** 2 * base[1] + 2 * (1 - u) * u * mid[1] + u * u * tip[1]
        pts.append((x, y, 4.2 * (1 - u) + 1.0 * u))
    tail = stamp(pts)
    cv.paint(tail, "red")
    under = tail & ~shift(tail, 0, -3) & ~grow(~tail)  # bottom band of the tail, one pixel in from the outline
    cv.px[under] = (*rgb(MAT["cream"][1]), 255)
    cv.paint(stamp([(pts[-1][0], pts[-1][1], 1.2)]), "cream", shade=False)

    # ---- legs and feet (drawn before the tunic hem)
    for side, lift in (("L", P["leg_l"]), ("R", P["leg_r"])):
        T = Canvas()
        sp = P["leg_spread"]
        ly = 56 + dy // 2 - lift
        T.paint(rect(22 - sp, ly, 28 - sp, 65 - lift), "red", shade=True)
        T.paint(ell(18 - sp, 63 - lift, 30 - sp, 70 - lift), "red")
        T.dots([(20 - sp, 69 - lift), (23 - sp, 70 - lift), (26 - sp, 70 - lift), (29 - sp, 69 - lift)], "claw", 0)
        T.paint(ell(21 - sp, 65 - lift, 27 - sp, 68 - lift), "cream", outline=False, shade=False)
        cv.blit(T, mirrored=(side == "R"))

    # ---- body: tunic, belt, trim
    # narrow waist, flared skirt hem
    tunic = poly((22 + dx, 38 + dy), (41 + dx, 38 + dy), (40 + dx, 47 + dy // 2), (47 + dx, 57), (16 + dx, 57), (23 + dx, 47 + dy // 2))
    cv.paint(tunic, "teal")
    cv.px[rect(16 + dx, 56, 47 + dx, 56)] = (*rgb(MAT["teal"][3]), 255)
    cv.paint(rect(23 + dx, 47 + dy // 2, 40 + dx, 48 + dy // 2), "leather", outline=False)
    cv.paint(rect(30 + dx, 46 + dy // 2, 33 + dx, 49 + dy // 2), "mustard")

    # ---- arms (with sleeve caps), claws
    for side, (adx, ady) in (("L", P["arm_l"]), ("R", P["arm_r"])):
        T = Canvas()
        sx, sy = 19 + dx, 40 + dy
        hx, hy = 14 + adx + dx, 51 + ady + dy
        T.paint(stamp([(sx + (hx - sx) * u, sy + (hy - sy) * u, 2.8 - 0.6 * u) for u in np.linspace(0, 1, 9)]), "red")
        T.paint(ell(hx - 3, hy - 2, hx + 3, hy + 3), "red")
        T.paint(ell(hx - 1, hy, hx + 2, hy + 3), "cream", outline=False, shade=False)
        T.dots([(hx - 3, hy + 4), (hx - 1, hy + 5), (hx + 1, hy + 5)], "claw", 0)
        T.paint(ell(sx - 4, sy - 3, sx + 3, sy + 3), "teal")
        cv.blit(T, mirrored=(side == "R"))

    # ---- satchel (her right hip = viewer's left) and strap
    strap = line([(38 + dx, 38 + dy), (21 + dx, 54)], 2)
    cv.paint(strap, "leather", outline=False, shade=False)
    bag = rect(13 + dx, 50 + dy // 2, 23 + dx, 59)
    cv.paint(bag, "leather")
    cv.paint(rect(13 + dx, 50 + dy // 2, 23 + dx, 53 + dy // 2), "leather", outline=False, shade=False)
    cv.px[line([(13 + dx, 54 + dy // 2), (23 + dx, 54 + dy // 2)])] = (*rgb(MAT["leather"][3]), 255)
    cv.paint(ell(16 + dx, 50 + dy // 2, 19 + dx, 53 + dy // 2), "gem", outline=True)

    # ---- scarf + hanging end + charm
    cv.paint(ell(19 + dx, 35 + dy, 44 + dx, 42 + dy), "mustard")
    flut = P["scarf"]
    cv.paint(poly((37 + dx, 40 + dy), (40 + dx, 40 + dy), (41 + dx + flut, 50 + dy), (38 + dx + flut, 49 + dy)), "mustard")
    cv.paint(poly((30 + dx, 41 + dy), (33 + dx, 41 + dy), (32 + dx, 45 + dy)), "gem", shade=False)

    # ---- head: horns and ear frills first (behind the face)
    hy = dy
    for side in ("L", "R"):
        T = Canvas()
        # swept horn: curves up from the crown, then outward
        horn = stamp([((1 - u) ** 2 * 24 + 2 * (1 - u) * u * 26 + u * u * 15 + hdx,
                       (1 - u) ** 2 * 14 + 2 * (1 - u) * u * 4 + u * u * (3 + P["horn_l"]) + hy,
                       3.4 * (1 - u) + 0.8 * u) for u in np.linspace(0, 1, 14)])
        T.paint(horn, "horn")
        f = P["frill"]
        T.paint(poly((15 + hdx, 21 + hy - f), (4 + hdx, 21 + hy - f - 1), (6 + hdx, 25 + hy - f), (15 + hdx, 28 + hy)), "red")
        T.paint(poly((13 + hdx, 23 + hy - f), (7 + hdx, 22 + hy - f), (8 + hdx, 25 + hy - f), (13 + hdx, 26 + hy)), "cream", outline=False, shade=False)
        cv.blit(T, mirrored=(side == "R"))
    head = ell(14 + hdx, 9 + hy, 49 + hdx, 39 + hy)
    cv.paint(head, "red", rim=3)
    cv.paint(ell(26 + hdx, 34 + hy, 37 + hdx, 39 + hy), "cream", outline=False, shade=False, clip=head)
    # nostrils, mouth, fangs
    cv.dots([(30 + hdx, 31 + hy), (33 + hdx, 31 + hy)], "claw", 0)
    if P["mouth"] == "open":
        cv.paint(ell(28 + hdx, 33 + hy, 35 + hdx, 38 + hy), "mouth", outline=True, shade=False)
        cv.dots([(29 + hdx, 33 + hy), (34 + hdx, 33 + hy)], "white", 1)
    elif P["mouth"] == "wavy":
        cv.dots([(28 + hdx, 34 + hy), (29 + hdx, 35 + hy), (30 + hdx, 34 + hy), (31 + hdx, 35 + hy), (32 + hdx, 34 + hy), (33 + hdx, 35 + hy), (34 + hdx, 34 + hy), (35 + hdx, 35 + hy)], "ink")
    else:
        cv.dots([(27 + hdx, 33 + hy), (28 + hdx, 34 + hy), (29 + hdx, 34 + hy), (30 + hdx, 34 + hy), (31 + hdx, 34 + hy), (32 + hdx, 34 + hy), (33 + hdx, 34 + hy), (34 + hdx, 34 + hy), (35 + hdx, 34 + hy), (36 + hdx, 33 + hy)], "mouth", 0)
        cv.dots([(29 + hdx, 35 + hy), (34 + hdx, 35 + hy)], "white", 1)
    # bow at the base of her left horn (viewer's right)
    cv.paint(poly((38 + hdx, 12 + hy), (33 + hdx, 9 + hy), (33 + hdx, 15 + hy)), "mustard")
    cv.paint(poly((41 + hdx, 12 + hy), (46 + hdx, 9 + hy), (46 + hdx, 15 + hy)), "mustard")
    cv.paint(ell(38 + hdx, 10 + hy, 41 + hdx, 14 + hy), "mustard", shade=False)
    # freckles
    for fx, fy in ((18, 28), (21, 30), (19, 31)):
        cv.dots([(fx + hdx, fy + hy), (63 - fx + hdx, fy + hy)], "white", 0)

    # ---- eyes (big, emerald, lashes)
    mode = P["eyes"]
    for side in ("L", "R"):
        T = Canvas()
        ex, ey = 24 + hdx, 23 + hy
        if mode in ("open", "wide"):
            wide = 1 if mode == "wide" else 0
            T.paint(ell(ex - 5, ey - 6 - wide, ex + 4, ey + 6 + wide), "white", outline=False, rim=1)
            iris_r = 3 if mode == "wide" else 4
            T.paint(ell(ex - iris_r, ey - 4, ex + iris_r - 1, ey + 5), "green", outline=False, rim=2)
            T.paint(ell(ex - 1, ey - 2, ex + 1, ey + 2), "ink", outline=False, shade=False)
            T.dots([(ex - 3, ey - 3), (ex - 2, ey - 3), (ex - 3, ey - 2), (ex + 1, ey + 3)], "white", 0)
            # lashes: heavy upper lid with an outward flick, small lower flick
            T.dots([(ex + i, ey - 6 - wide + (1 if i in (-5, 4) else 0)) for i in range(-5, 5)], "ink")
            T.dots([(ex - 6, ey - 6 - wide), (ex - 7, ey - 7 - wide), (ex - 7, ey - 8 - wide), (ex - 6, ey - 5 - wide)], "ink")
            T.dots([(ex - 6, ey + 5), (ex - 7, ey + 6)], "ink")
        elif mode == "closed":
            T.dots([(ex - 5, ey + 1), (ex - 4, ey + 2), (ex - 3, ey + 3), (ex - 2, ey + 3), (ex - 1, ey + 3), (ex, ey + 3), (ex + 1, ey + 3), (ex + 2, ey + 2), (ex + 3, ey + 1)], "ink")
            T.dots([(ex - 6, ey + 1), (ex - 7, ey), (ex - 7, ey - 1)], "ink")
        elif mode == "squint":
            T.dots([(ex - 5, ey + 2), (ex - 4, ey + 1), (ex - 3, ey), (ex - 2, ey - 1), (ex - 3, ey + 1 - 2), (ex - 4, ey + 2 - 1)], "ink")
            T.dots([(ex - 5, ey - 2), (ex - 4, ey - 1), (ex - 3, ey), (ex - 2, ey + 1), (ex - 1, ey + 2), (ex, ey + 3)], "ink")
            T.dots([(ex - 6, ey + 4), (ex - 7, ey + 5)], "ink")
        cv.blit(T, mirrored=(side == "R"))
    return cv.image()


POSE_DEFAULT = dict(
    bob=0, sway=0, head_dx=0, eyes="open", mouth="smile",
    leg_l=0, leg_r=0, leg_spread=0, arm_l=(0, 0), arm_r=(0, 0),
    tail=(60, 50, 56, 62), scarf=0, frill=0, horn_l=0,
)


def tail_pose(angle, droop=0.0, reach=1.0):
    """Quadratic tail: returns (tip_x, tip_y, mid_x, mid_y). angle swings the tip sideways/up."""
    tip_x = 59 + 3 * math.sin(angle) * reach
    tip_y = 49 + 2.5 * math.cos(angle) + 14 * droop
    mid_x = 56 + 1.5 * math.sin(angle - 0.8)
    mid_y = 62 - 2 * math.sin(angle) + 4 * droop
    return (tip_x, tip_y, mid_x, mid_y)


def frames():
    out = {}
    idle = []
    for f in range(8):
        a = 2 * math.pi * f / 8
        idle.append(draw_lily(dict(
            bob=[0, 0, 0, 1, 1, 1, 0, 0][f],
            eyes="closed" if f == 5 else "open",
            tail=tail_pose(a * 1.0),
            arm_l=(0, [0, 0, 1, 1, 1, 0, 0, 0][f]), arm_r=(0, [0, 1, 1, 1, 0, 0, 0, 0][f]),
            frill=1 if f in (2, 3) else 0,
            scarf=[0, 0, 1, 1, 0, 0, -1, -1][f],
        )))
    out["idle"] = idle

    walk = []
    for f in range(8):
        a = 2 * math.pi * f / 8
        s = math.sin(a)
        walk.append(draw_lily(dict(
            bob=-[0, 1, 2, 1, 0, 1, 2, 1][f] + 1, sway=[0, -1, -1, 0, 0, 1, 1, 0][f],
            head_dx=[0, -1, -1, 0, 0, 1, 1, 0][f],
            leg_l=max(0, round(3 * s)), leg_r=max(0, round(-3 * s)),
            arm_l=(round(2 * s), round(-2 * s)), arm_r=(round(2 * s), round(2 * s)),
            tail=tail_pose(a * 2, reach=1.3),
            scarf=[0, 1, 1, 0, 0, -1, -1, 0][f],
        )))
    out["walk"] = walk

    fall = []
    for f in range(4):
        a = 2 * math.pi * f / 4
        fall.append(draw_lily(dict(
            bob=-1, eyes="wide", mouth="open", leg_spread=[2, 3, 2, 3][f], leg_l=[3, 4, 3, 4][f], leg_r=[4, 3, 4, 3][f],
            arm_l=(-2, -14 + [0, 1, 0, 1][f]), arm_r=(-2, -14 + [1, 0, 1, 0][f]),
            tail=tail_pose(a, droop=-0.8, reach=1.5), scarf=[1, 2, 1, 2][f], frill=[0, 1, 0, 1][f],
            horn_l=1 if f % 2 else 0,
        )))
    out["fall"] = fall

    carried = []
    for f in range(4):
        a = 2 * math.pi * f / 4
        sw = round(1.5 * math.sin(a))
        carried.append(draw_lily(dict(
            bob=2, eyes="closed", mouth="wavy", sway=sw, leg_l=0, leg_r=0, leg_spread=-1,
            arm_l=(3, 3), arm_r=(3, 3), tail=tail_pose(a, droop=1.0, reach=0.6), scarf=sw,
        )))
    out["carried"] = carried
    return out


if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    sheet_frames = []
    for name, imgs in frames().items():
        for i, im in enumerate(imgs):
            im.save(os.path.join(out_dir, f"{name}_{i:02d}.png"))
            sheet_frames.append(im)
    sheet = Image.new("RGBA", (W * len(sheet_frames), H), (70, 72, 82, 255))
    for i, im in enumerate(sheet_frames):
        sheet.alpha_composite(im, (i * W, 0))
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(out_dir, "sheet_x3.png"))
    print(f"{len(sheet_frames)} frames written to {out_dir}")
