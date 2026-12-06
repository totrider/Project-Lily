"""Base sprite samples for Lily: taller, adult proportions, spines + horns merged into the skull, form-fitting outfits.
Usage: python lily_base.py <out_dir>     -> base_A.png, base_B.png, base_C.png, samples_x4.png
Canvas 72x112, front-facing, static. Reuses the drawing helpers of lily_pixels.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_pixels as lp
from lily_pixels import MAT, Canvas, ell, grow, line, mirror, poly, rect, rgb, shift, stamp

lp.W, lp.H = 72, 112
W, H = lp.W, lp.H
MAT["patch"] = ("8f3a2a", "7b2d20", "5e2018", "3d140f")
MAT["leather"] = ("b07a52", "8a5a36", "5e3a22", "2e1a0e")


def bez(p0, p1, p2, n=14):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, 1, n)]


def tube(path, r0, r1):
    n = len(path)
    return stamp([(x, y, r0 + (r1 - r0) * i / (n - 1)) for i, (x, y) in enumerate(path)])


def draw_base(outfit):
    cv = Canvas()

    # ---- tail (behind): from the right hip, out and up
    tpath = bez((46, 84), (66, 90), (66, 64))
    tail = tube(tpath, 5.0, 1.0)
    cv.paint(tail, "red")
    cv.px[tail & ~shift(tail, 0, -3) & ~grow(~tail)] = (*rgb(MAT["cream"][1]), 255)
    cv.paint(stamp([(tpath[-1][0], tpath[-1][1], 1.2)]), "cream", shade=False)

    # ---- legs and feet (left side drawn, mirrored)
    T = Canvas()
    T.paint(poly((24, 82), (36, 82), (35, 94), (34, 106), (27, 106), (26, 94)), "red")
    T.paint(ell(20, 103, 35, 110), "red")
    T.dots([(22, 110), (25, 111), (28, 111), (31, 110)], "claw", 0)
    T.paint(ell(24, 106, 33, 109), "cream", outline=False, shade=False)
    for tile in (((24, 86), (27, 85), (28, 89), (25, 90)), ((24, 92), (27, 91), (27, 95), (25, 95))):
        T.paint(poly(*tile), "patch", outline=False, shade=False)
    cv.blit(T)
    cv.blit(T, mirrored=True)

    # ---- torso skin (hourglass) with cream front
    torso = poly((26, 50), (45, 50), (46, 56), (43, 62), (41, 68), (46, 76), (49, 84), (22, 84), (25, 76), (30, 68), (28, 62), (25, 56))
    cv.paint(torso, "red", rim=2)
    belly = poly((33, 49), (38, 49), (40, 60), (39, 70), (42, 82), (29, 82), (32, 70), (31, 60))
    cv.paint(belly, "cream", outline=False, shade=False, clip=torso)
    cv.dots([(35, 72), (36, 72)], "cream", 2)  # navel

    # ---- outfit
    teal_trim = (*rgb(MAT["teal"][3]), 255)
    if outfit == "A":      # form-fitting sleeveless tunic, mid-thigh, side slits, V neckline
        body = poly((26, 50), (45, 50), (46, 56), (43, 62), (41, 68), (47, 78), (49, 90), (36, 92), (22, 90), (24, 78), (30, 68), (28, 62), (25, 56))
        body &= ~poly((31, 49), (40, 49), (35.5, 58))
        cv.paint(body, "teal")
        cv.px[line([(22, 90), (36, 92), (49, 90)])] = teal_trim
        cv.px[line([(31, 50), (35, 57), (40, 50)])] = teal_trim
        cv.paint(rect(28, 69, 43, 71), "leather", outline=False)
        cv.paint(rect(34, 68, 37, 72), "mustard")
    elif outfit == "B":    # halter top, bare midriff, low belt, short skirt
        top = poly((27, 52), (44, 52), (45, 58), (41, 62), (30, 62), (26, 58))
        top &= ~poly((33, 52), (38, 52), (35.5, 56))
        cv.paint(top, "teal")
        cv.px[line([(28, 52), (33, 46)])] = teal_trim
        cv.px[line([(43, 52), (38, 46)])] = teal_trim
        skirt = poly((24, 74), (47, 74), (51, 90), (20, 90))
        cv.paint(skirt, "teal")
        cv.px[line([(20, 90), (51, 90)])] = teal_trim
        cv.paint(rect(24, 72, 47, 74), "leather", outline=False)
        cv.paint(ell(33, 71, 38, 76), "mustard")
        for y in (96, 99):  # leg wraps
            cv.paint(rect(24, y, 35, y + 1), "mustard", outline=False, shade=False)
            cv.paint(rect(37, y, 48, y + 1), "mustard", outline=False, shade=False)
    else:                  # adventurer: leather wrap top, loincloth, gem clasp
        top = poly((26, 52), (45, 52), (44, 59), (40, 63), (31, 63), (27, 59))
        top &= ~poly((32, 52), (39, 52), (35.5, 57))
        cv.paint(top, "leather")
        cv.paint(ell(34, 56, 37, 59), "gem")
        cv.px[line([(27, 52), (32, 46)])] = (*rgb(MAT["leather"][3]), 255)
        cv.px[line([(44, 52), (39, 46)])] = (*rgb(MAT["leather"][3]), 255)
        cloth = poly((29, 74), (42, 74), (42, 92), (36, 95), (29, 92))
        cv.paint(cloth, "teal")
        cv.paint(rect(24, 72, 47, 75), "leather", outline=False)
        cv.paint(rect(34, 71, 37, 76), "mustard")

    # ---- satchel at her right hip (viewer's left) + strap
    cv.paint(line([(42, 52), (25, 78)], 2), "leather", outline=False, shade=False)
    cv.paint(rect(16, 77, 24, 86), "leather")
    cv.px[line([(16, 80), (24, 80)])] = (*rgb(MAT["leather"][3]), 255)
    cv.paint(ell(18, 77, 21, 80), "gem")

    # ---- arms (left drawn, mirrored): slim, hand at the hip, claws
    A = Canvas()
    arm = tube(bez((25, 53), (21, 62), (22, 70)), 2.3, 1.8)
    A.paint(arm, "red")
    A.paint(ell(19, 69, 25, 75), "red")
    A.paint(ell(20, 71, 24, 74), "cream", outline=False, shade=False)
    A.dots([(19, 75), (21, 76), (23, 76)], "claw", 0)
    cv.blit(A)
    cv.blit(A, mirrored=True)

    # ---- neck
    cv.paint(rect(31, 44, 40, 51), "red", outline=False)
    cv.paint(rect(33, 44, 38, 51), "cream", outline=False, shade=False)
    if outfit == "B":
        cv.paint(rect(30, 47, 41, 48), "mustard", shade=False)  # choker
        cv.paint(ell(34, 48, 37, 51), "gem")

    # ---- head: ONE shape (skull + jaw + horns + spines), so everything is continuous
    skull = ell(20, 15, 51, 45) | poly((22, 37), (49, 37), (45, 47), (26, 47))
    # one large and one small spine per side, hard points that continue the skull outline
    left = poly((21, 24), (10, 23), (22, 32)) | poly((22, 34), (13, 38), (26, 41))
    horn = tube(bez((28, 21), (25, 8), (17, 4)), 3.8, 0.8)
    horn_l = horn
    head = skull | left | mirror(left) | horn_l | mirror(horn_l)
    cv.paint(head, "red", rim=3)
    # horn highlight streak along the upper-outer edge
    for (x, y) in bez((27, 12), (23, 6), (15, 5), 9):
        for xx, yy in ((x, y), (71 - x, y)):
            xi, yi = int(round(xx)), int(round(yy))
            if cv.px[yi, xi, 3]:
                cv.px[yi, xi] = (*rgb(MAT["red"][0]), 255)
    # cream jaw and throat
    cv.paint(ell(28, 41, 43, 48), "cream", outline=False, shade=False, clip=head)

    # ---- face
    cv.dots([(34, 38), (37, 38)], "claw", 0)  # nostrils
    smirk = [(30, 42), (31, 43), (32, 43), (33, 43), (34, 43), (35, 43), (36, 43), (37, 43), (38, 43), (39, 42), (40, 41)]
    cv.dots(smirk, "mouth", 0)
    cv.dots([(32, 44), (38, 44)], "white", 1)
    for fx, fy in ((22, 34), (25, 36), (23, 37)):
        cv.dots([(fx, fy), (71 - fx, fy)], "white", 0)
    E = Canvas()
    ex, ey = 28, 29
    E.paint(ell(ex - 5, ey - 6, ex + 4, ey + 6), "white", outline=False, rim=1)
    E.paint(ell(ex - 4, ey - 4, ex + 3, ey + 5), "green", outline=False, rim=2)
    E.paint(ell(ex - 2, ey - 2, ex + 1, ey + 2), "ink", outline=False, shade=False)
    E.dots([(ex - 3, ey - 3), (ex - 2, ey - 3), (ex - 3, ey - 2), (ex + 1, ey + 3)], "white", 0)
    E.dots([(ex + i, ey - 6 + (1 if i in (-5, 4) else 0)) for i in range(-5, 5)], "ink")
    E.dots([(ex + i, ey - 7) for i in range(-4, 1)], "ink")
    E.dots([(ex - 6, ey - 6), (ex - 7, ey - 7), (ex - 8, ey - 8), (ex - 7, ey - 6), (ex - 6, ey - 5)], "ink")
    E.dots([(ex - 6, ey + 5), (ex - 7, ey + 6)], "ink")
    cv.blit(E)
    cv.blit(E, mirrored=True)

    if outfit in ("A", "B"):  # bow at the base of her left horn (viewer's right)
        bx, by = 46, 15
        cv.paint(poly((bx, by), (bx - 5, by - 3), (bx - 5, by + 3)), "mustard")
        cv.paint(poly((bx + 1, by), (bx + 6, by - 3), (bx + 6, by + 3)), "mustard")
        cv.paint(ell(bx - 1, by - 2, bx + 2, by + 2), "mustard", shade=False)
    return cv.image()


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    imgs = []
    for k in "ABC":
        im = draw_base(k)
        im.save(os.path.join(out, f"base_{k}.png"))
        imgs.append(im)
    S = 4
    sheet = Image.new("RGBA", (W * S * 3 + 40, H * S), (70, 72, 82, 255))
    for i, im in enumerate(imgs):
        sheet.alpha_composite(im.resize((W * S, H * S), Image.NEAREST), (i * (W * S + 20), 0))
    sheet.save(os.path.join(out, "samples_x4.png"))
    print("done", sheet.size)
