"""Her copper pot (soups, stews, porridges, mash). Usage: python -I lily_pot.py <out_dir> -> copper_pot_sheet.png, for review.
A pot is turned from an outline (height, radius), seen a little from above, in two layers so the spoon can stand in the soup:
what is behind the spoon (the far wall and the soup) and what is in front of it (the near wall).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_camp as camp
from lily_pixels import MAT, Canvas, ell, grow, rgb
from lily_round import form

COPPER = [rgb(c) for c in ("ffe0bd", "f5a873", "d87c46", "ac5529", "7a3617")]          # glint, light, copper, shade, deep
LINE = rgb("3a170c")
BRASS = [rgb(c) for c in ("fff0a8", "eec04e", "b98524", "7c5410")]
IRON = [rgb(c) for c in ("9aa0b0", "6a7080", "444956", "20232c")]
MAT.update({"p_spoon": ("dcae74", "b58247", "825628", "40260f"), "p_pole": ("a97c50", "7c5633", "523620", "26170c"),
            "p_brass": ("fff0a8", "eec04e", "b98524", "4a3008"), "p_iron": ("9aa0b0", "6a7080", "444956", "20232c")})
FLAT = 0.36                                                                             # how much from above we look

SOUPS = {   # surface light, surface, edge; bits that float in it
    "tomato soup": ("ff7a58", "e23c26", "a81f16", ("ffd0b0", "7cc048")), "pumpkin soup": ("ffb04c", "ef7d18", "b45308", ("ffe9c0",)),
    "onion soup": ("e8b468", "c98a3a", "8e5a1c", ("b878a8", "f4e4c0")), "vegetable stew": ("d89a4c", "b0702c", "78481a", ("f08030", "ecd27c", "6cb048")),
    "fish stew": ("fbe8c4", "ecd0a0", "b89464", ("f09a8c", "7cc048")), "spicy stew": ("f4502c", "c8241a", "84120e", ("6cb048", "f08030")),
    "porridge": ("fff6de", "f0e0bc", "c0a878", ("c88848",)), "strawberry": ("fff0e0", "f4dcc4", "c4a07c", ("e02848", "f0607c")),
}
RAW = ("e4f2fa", "b4d4e8", "7ca4c0", ("f08030", "ecd27c", "6cb048"))                    # water with things in it, at the start


def vessel(outline, cx, top, soup, frame=0, full=1.6, patch=False, hammered=True, rim=BRASS, rimw=1):
    """(behind, front) of a pot whose opening's middle is at (cx, top). outline = (px below the rim, radius) from rim to foot."""
    behind, front = Canvas(), Canvas()
    yy, xx = np.mgrid[0:behind.px.shape[0], 0:behind.px.shape[1]]
    dx = xx - cx
    ys, rs = zip(*outline)
    R = rs[0]
    disc = lambda y, r: (dx / (r + .35)) ** 2 + ((yy - y) / max(r * FLAT + .2, .5)) ** 2 <= 1
    # the near wall: stacked rings from the foot up
    wall, beat = np.zeros(xx.shape, bool), np.zeros(xx.shape, bool)
    for step in np.arange(ys[-1], -0.01, -0.25):
        r = np.interp(step, ys, rs)
        ring = disc(top + step, r) & (yy >= top + step)
        u = dx / (r + .35)
        tone = np.select([np.abs(u + .5) < .13, (u > -.8) & (u < -.1), u < .38, u < .74, u < .88], [0, 1, 2, 3, 2], 3)
        low = step / ys[-1]
        tone = np.where((low > .72) & (tone < 4), np.minimum(tone + 1, 4), tone)
        tone = np.where((low > .3) & (tone == 0) & (low < .4), 1, tone)
        if hammered:                                                                    # the marks of the hammer
            beat |= ring & ((xx * 5 + yy * 7) % 13 < 2) & (tone > 0) & (tone < 4) & (low < .8)
        for i, c in enumerate(COPPER):
            front.px[ring & (tone == i)] = (*c, 255)
        wall |= ring
    front.px[beat, :3] = (front.px[beat, :3] * .86).astype(np.uint8)
    mouth = disc(top, R)
    # the far wall, the soup, the rim
    behind.px[mouth] = (*COPPER[4], 255)
    if soup:
        light, base, edge, bits = soup
        pool = ((dx / (R - 1.2)) ** 2 + ((yy - top - full) / ((R - 1.2) * FLAT)) ** 2 <= 1) & mouth
        behind.px[pool] = (*rgb(base), 255)
        behind.px[pool & ~np.roll(pool, 1, 0)] = (*rgb(edge), 255)                      # shadow of the far rim
        behind.px[pool & (yy == round(top + full)) & (dx < -1) & (dx > -R + 3)] = (*rgb(light), 255)
        rng = np.random.default_rng(3)
        spots = np.argwhere(pool & np.roll(pool, 1, 0) & np.roll(pool, 1, 1) & np.roll(pool, -1, 1))
        for i, (y, x) in enumerate(spots[rng.permutation(len(spots))[:8]]):
            behind.px[y, x] = (*rgb(bits[i % len(bits)]), 255)
        for i, (bx, by) in enumerate(((-5, 1), (4, 0), (0, 2), (7, 1))):                # bubbles come and go
            if (i + frame) % 4 < 2 and pool[int(top + by), int(cx + bx)]:
                behind.px[int(top + by), int(cx + bx)] = (*rgb(light), 255)
                behind.px[int(top + by) - 1, int(cx + bx)] = (*rgb(light if (i + frame) % 4 else edge), 255)
    edge = mouth & ~disc(top, R - rimw)
    for cv, half in ((behind, yy < top), (front, yy >= top)):
        band = edge & half
        cv.px[band] = (*rim[1], 255)
        cv.px[band & (dx < -R * .25) & (dx > -R * .8)] = (*rim[0], 255)
        cv.px[band & (dx > R * .4)] = (*rim[2], 255)
    front.px[(yy < top) | ((yy >= top) & mouth & ~edge)] = 0
    if patch:                                                                           # mended with a bit of tin
        px, py = int(cx + R * .28), int(top + ys[-1] * .5)
        front.paint(ell(px - 2, py - 2, px + 2, py + 2) | (np.abs(xx - px) <= 2) & (np.abs(yy - py) <= 2), "p_iron", rim=1)
        for x, y in ((px - 2, py - 2), (px + 2, py - 2), (px - 2, py + 2), (px + 2, py + 2)):
            front.px[y, x] = (*IRON[0], 255)
    whole = wall | mouth
    ring = grow(whole) & ~whole
    for cv, half in ((behind, yy < top), (front, yy >= top)):
        cv.px[ring & half] = (*LINE, 255)
    return behind, front


def rod(cv, a, b, mat):
    """A straight stick from a to b, each (x, y, radius)."""
    form(cv, [tuple(np.array(a) + (np.array(b) - a) * t) for t in np.linspace(0, 1, 9)], mat)


def loop(cv, points, r=0.4, mat="p_brass"):
    pts = [np.array(p) for p in points]
    form(cv, [(*(a + (b - a) * t), r) for a, b in zip(pts, pts[1:]) for t in (0, .25, .5, .75)] + [(*pts[-1], r)], mat)


CX, TOP = 24, 24
# name, what it is, outline, options; the canvas is 48 wide with the ground at row TOP + height + stand
def p_cauldron(soup, frame):
    b, f = vessel(((0, 11), (1.5, 9.8), (4, 11.5), (8, 13), (12, 12.4), (15, 9.6), (17, 6)), CX, TOP, soup, frame)
    legs = Canvas()
    for x, tip in ((-8, -9.5), (8, 9.5)):
        rod(legs, (CX + x, TOP + 13, 1.4), (CX + tip, TOP + 25, .8), "p_iron")
    legs.blit(f)
    for s in (-1, 1):
        loop(legs, ((CX + s * 11.5, TOP + 3), (CX + s * 15, TOP + 4), (CX + s * 15, TOP + 8), (CX + s * 12.5, TOP + 8)))
    return b, legs


def p_kettle(soup, frame):
    b, f = vessel(((0, 11.5), (1, 10.8), (5, 12), (9, 11.8), (12.5, 9.4), (14.5, 5.5)), CX, TOP, soup, frame)
    back = Canvas()                                                                     # tripod, chain and the pot's bow, behind everything
    ground = TOP + 27
    rod(back, (CX + 2, TOP - 25, .9), (CX - 7, ground - 6, 1.1), "p_pole")
    rod(back, (CX - 2.5, TOP - 25, .9), (CX + 17, ground, 1.2), "p_pole")
    rod(back, (CX + 1, TOP - 26, .9), (CX - 18, ground, 1.2), "p_pole")
    for y in range(-24, -20):
        back.px[TOP + y, CX - 2:CX + 3] = (*rgb("d8b878" if y % 2 else "9a7638"), 255)  # lashed with twine
    for y in range(-20, -10):
        back.px[TOP + y, CX] = (*IRON[0 if y % 3 else 2], 255)
        if y % 3 == 0:
            back.px[TOP + y, [CX - 1, CX + 1]] = (*IRON[1], 255)
    loop(back, [(CX + 11.6 * math.cos(t), TOP - 1 - 9.5 * math.sin(t)) for t in np.linspace(0, math.pi, 9)], .45, "p_iron")
    back.blit(b)
    for s in (-1, 1):
        f.paint(np.pad(np.ones((3, 2), bool), ((TOP, f.px.shape[0] - TOP - 3), (CX + s * 12 - (s < 0), f.px.shape[1] - CX - s * 12 + (s < 0) - 2))), "p_brass")
    return back, f


def trivet(front, half, foot):
    """An iron ring on legs that lifts a flat pot over the flames."""
    cv = Canvas()
    for s in (-1, 1):
        rod(cv, (CX + s * half, TOP + foot, .8), (CX + s * (half + 3), TOP + 25, .7), "p_iron")
    cv.blit(front)
    rod(cv, (CX - half - 1, TOP + foot + 2, .6), (CX + half + 1, TOP + foot + 2, .6), "p_iron")
    return cv


def p_stock(soup, frame):
    b, f = vessel(((0, 11.5), (1.2, 11), (13.5, 11), (14.5, 10.6)), CX, TOP, soup, frame, patch=True, hammered=False)
    f = trivet(f, 10, 16.5)
    for s in (-1, 1):
        loop(f, ((CX + s * 11.5, TOP + 4), (CX + s * 15.5, TOP + 4), (CX + s * 15.5, TOP + 8), (CX + s * 11.5, TOP + 8)), .7)
    return b, f


def p_basin(soup, frame):
    b, f = vessel(((0, 14.5), (1, 13.6), (5, 12.6), (9, 10.6), (11.5, 8)), CX, TOP, soup, frame, rimw=1)
    f = trivet(f, 9, 12.5)
    for s in (-1, 1):
        loop(f, ((CX + s * 13.5, TOP + 2), (CX + s * 18, TOP + 1), (CX + s * 18, TOP + 5), (CX + s * 13, TOP + 5)), .7)
    return b, f


POTS = [("P1", "round cauldron on legs", p_cauldron, 26), ("P2", "kettle hung from a tripod", p_kettle, 27), ("P3", "straight pot, mended with tin", p_stock, 26), ("P4", "wide preserving pan", p_basin, 26)]


def spoon(whole=True):
    """30 x 9, held at SPOON_GRIP; its bowl to the left. Not whole = the bowl is under the soup."""
    cv = Canvas()
    form(cv, [(8 if whole else 5, 4, .7), (28, 4, .9)], "p_spoon")
    if whole:
        cv.paint(ell(2, 2, 9, 6), "p_spoon")
        cv.px[4, 4:8] = (*rgb(MAT["p_spoon"][2]), 255)
    return cv.px[:9, :31].copy()


SPOON_GRIP = (26, 4)


def low_fire(cv, frame, high=0.62):
    """The fire kept low under a pot: the flames lick up its sides."""
    t = frame / camp.FRAMES
    for x, y in ((8, 26), (14, 25), (20, 25), (26, 26)):
        camp.stone(cv, x, y, 3, 2)
    camp.flames(cv, t, grown=high)
    wide = Canvas()
    for n, (x, tall) in enumerate(((5, 15), (29, 15), (11, 10), (23, 10))):
        rise = tall + 2.5 * math.sin(t * math.tau + n * 1.9)
        k = camp.tongue(x, 27, 27 - rise * high / .62, 2.9, t, n * 1.7, (-1.5 if x < 17 else 1.5))
        yy, xx = np.mgrid[0:wide.px.shape[0], 0:wide.px.shape[1]]
        heat = np.max([r - np.hypot(xx - a, yy - b) for a, b, r in k], axis=0)
        for i, edge in enumerate((0, .9, 1.9)):
            wide.px[heat > edge] = (*camp.FLAME[i], 255)
    cv.blit(wide)
    camp.log(cv, (7, 28), (23, 24), 1.9, end=(6, 28))
    camp.log(cv, (28, 28), (13, 24), 1.9, end=(29, 28))
    for x, y in ((16, 26), (18, 26), (17, 27), (14, 27), (20, 27)):
        cv.px[y, x] = (*camp.FLAME[3 if (x + frame) % 2 else 1], 255)
    for x, y, rx, ry in ((3, 29, 2, 2), (31, 29, 2, 2), (8, 31, 3, 2), (26, 31, 3, 2), (14, 31, 3, 2), (20, 31, 3, 2)):
        camp.stone(cv, x, y, rx, ry)


def steam(cv, frame):
    for n, x0 in enumerate((-6, 1, 7)):
        for k in range(5):
            y = TOP - 4 - k - (frame + n) % 3
            x = int(CX + x0 + round(math.sin(k * .9 + n + frame * .8)))
            cv.px[y, x] = (226, 232, 244, 200 - 34 * k)


# ---- the review sheet: her own body and arms as the game puts them together (BowRig / SwingRig)
SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")


def lay(dst, src, x, y):
    src = np.asarray(src)
    for j, i in np.argwhere(src[..., 3] > 0):
        a, b = int(y) + j, int(x) + i
        if 0 <= a < dst.shape[0] and 0 <= b < dst.shape[1]:
            k = src[j, i, 3] / 255
            dst[a, b] = [*(src[j, i, :3] * k + dst[a, b, :3] * (1 - k)).astype(np.uint8), max(255 if k == 1 else src[j, i, 3], dst[a, b, 3])]


def scene(grip, angle, tool, behind, front, still=6):
    from lily_swing import place
    get = lambda n: np.array(Image.open(os.path.join(SPRITES, n + "_00.png" if not n[-1].isdigit() else n + ".png")).convert("RGBA"))
    data = json.load(open(os.path.join(SPRITES, "animations.json")))
    rig, pivots = data["swing_rig"], data["bow_rig"]["pivots"]
    off = np.array([30, 30])
    out = np.zeros((160, 150, 4), np.uint8)
    near = np.array(rig["shoulders"][still])
    far = near + np.array(rig["far_shoulder"])
    U, F = rig["upper"], rig["fore"] + rig["hand"]

    def arm(s, t, side, fist=False):
        d = t - s
        L = min(max(np.hypot(*d), 3), U + F - .3)
        u = d / np.hypot(*d)
        A = (L * L + U * U - F * F) / (2 * L)
        h = math.sqrt(max(U * U - A * A, 0))
        e, w = s + u * A + np.array([u[1], -u[0]]) * h, s + u * L
        for part, p, q in (("upper", s, e), ("fore", e, w)):
            art = get(f"bowpart_{part}{side}")
            if fist and part == "fore":
                art[15:] = 0                                                            # closed round the spoon, not reaching past it
            place(out, art, pivots[part + side], p + off, math.atan2(-(q[0] - p[0]), q[1] - p[1]))

    arm(far, far + np.array([2.5, 20]), "far")
    for src, x, y in behind:
        lay(out, src, x + 30, y + 30)
    lay(out, get(f"swingbody_side_{still:02d}"), 30, 30)
    if tool is not None:
        place(out, tool, SPOON_GRIP, np.array(grip) + off, angle)
    for src, x, y in front:
        lay(out, src, x + 30, y + 30)
    arm(near, np.array(grip, float), "near", tool is not None)
    if tool is not None:
        place(out, get("wieldpart_fist"), data["wield_rig"]["fist"]["pivot"], np.array(grip) + off, angle)
    return out


def cooking(pot, soup, frame, taste=False):
    _, _, draw, height = pot
    ground, cx = 121, 30
    hung = draw is p_kettle
    stand = height                   # rows from the rim down to the ground
    y = ground - stand - TOP
    b, f = draw(soup, frame)
    fire, mist = Canvas(), Canvas()
    low_fire(fire, frame, .62)
    steam(mist, frame)
    rim = y + TOP
    if taste:
        hand, angle, tool = (56, 76), .86, spoon()
    else:
        hand = (45 + math.cos(frame * .8) * 2.5, rim - 14)
        tip = (cx + math.cos(frame * .8) * 4, rim + 2)
        angle, tool = -math.atan2(tip[1] - hand[1], hand[0] - tip[0]), spoon(False)
    back = [(fire.px, cx - 17, ground - 34), (b.px, cx - CX, y)]
    return scene(hand, angle, tool, back, [(f.px, cx - CX, y), (mist.px, cx - CX, y)])


def sheet(path):
    K, w, h = 4, 104, 106
    font = ImageFont.truetype("arial.ttf", 20)
    img = Image.new("RGBA", (w * K * 4 + 20, h * K + 860), (59, 67, 84, 255))
    d = ImageDraw.Draw(img)
    names = list(SOUPS)
    for i, pot in enumerate(POTS):
        art = Image.fromarray(cooking(pot, SOUPS[names[i]], i), "RGBA").crop((22, 48, 22 + w, 48 + h))
        img.alpha_composite(art.resize((w * K, h * K), 0), (i * w * K, 24))
        d.text((i * w * K + 40, 8), f"{pot[0]}  {pot[1]}", "white", font)
        b, f = pot[2](SOUPS[names[i + 4]], i)
        b.blit(f)
        big = Image.fromarray(b.px[:56, :48].copy(), "RGBA")
        img.alpha_composite(big.resize((48 * 7, 56 * 7), 0), (i * w * K + 40, h * K + 0))
        d.text((i * w * K + 40, h * K + 392), names[i + 4], "white", font)
    y = h * K + 425
    d.text((20, y), "she stirs, and tastes", "white", font)
    for n, (frame, taste) in enumerate(((0, False), (2, False), (4, False), (0, True))):
        art = Image.fromarray(cooking(POTS[0], SOUPS["vegetable stew"], frame, taste), "RGBA").crop((22, 48, 22 + w, 48 + h))
        img.alpha_composite(art.resize((w * 3, h * 3), 0), (n * w * 3, y + 20))
    d.text((1290, y), "at the start, done, game size", "white", font)
    for n, soup in enumerate((RAW, SOUPS["porridge"])):
        b, f = p_cauldron(soup, n)
        b.blit(f)
        img.alpha_composite(Image.fromarray(b.px[14:48, 4:46].copy(), "RGBA").resize((42 * 4, 34 * 4), 0), (1290 + n * 180, y + 40))
    for n, pot in enumerate(POTS):
        art = Image.fromarray(cooking(pot, SOUPS["pumpkin soup"], 1), "RGBA").crop((30, 48, 118, 154))
        img.alpha_composite(art, (1290 + n * 90, y + 200))
    img.convert("RGB").save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheet(os.path.join(sys.argv[1], "copper_pot_sheet.png"))
