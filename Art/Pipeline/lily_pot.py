"""Her copper pot (soups, stews, porridges, mash). Usage: python -I lily_pot.py <out_dir> [--sheet]
-> the game's pictures (Q3, the wide bowl on an iron ring, is the user's pick): pot_back_NN and pot_front_NN (8 frames: fire, ring and pot
behind and before the spoon), pot_soup_<dish>_00 (4 cells side by side, the bubbles), cook_spoon_00/01, find_copper_pot_00.
--sheet: copper_pot_sheet.png and copper_pot.gif, for review.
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
from lily_round import form, smooth

COPPER = [rgb(c) for c in ("ffe0bd", "f5a873", "d87c46", "ac5529", "7a3617")]          # glint, light, copper, shade, deep
LINE = rgb("3a170c")
BRASS = [rgb(c) for c in ("fff0a8", "eec04e", "b98524", "7c5410")]
IRON = [rgb(c) for c in ("9aa0b0", "6a7080", "444956", "20232c")]
MAT.update({"p_spoon": ("dcae74", "b58247", "825628", "40260f"), "p_pole": ("a97c50", "7c5633", "523620", "26170c"),
            "p_brass": ("fff0a8", "eec04e", "b98524", "4a3008"), "p_iron": ("9aa0b0", "6a7080", "444956", "20232c")})
FLAT = 0.40                                                                             # how much from above we look

SOUPS = {   # surface light, surface, edge; what floats in it: (light, dark) per piece
    "tomato soup": ("ff7a58", "e23c26", "a81f16", (("fff4e0", "f4cdb0"), ("8cd054", "4c9034"))),
    "pumpkin soup": ("ffb04c", "ef7d18", "b45308", (("fff4d8", "f0d0a0"),)),
    "onion soup": ("e8b468", "c98a3a", "8e5a1c", (("d8a0d0", "9c6094"), ("fff0cc", "dcc088"))),
    "vegetable stew": ("d89a4c", "b0702c", "78481a", (("ff9a3c", "d8641c"), ("fbe894", "d0b050"), ("8cd054", "4c9034"))),
    "fish stew": ("fbe8c4", "ecd0a0", "b89464", (("ffb4a4", "d87868"), ("8cd054", "4c9034"))),
    "spicy stew": ("f4502c", "c8241a", "84120e", (("8cd054", "4c9034"), ("ff9a3c", "d8641c"))),
    "porridge": ("fffaec", "f0e0bc", "c0a878", (("e0a860", "b07838"),)),
    "strawberry porridge": ("fff6ee", "f4dcc4", "c4a07c", (("ff5870", "c01c3c"),)),
    "mash": ("fff4c0", "f2dc88", "c09c48", (("fffbe0", "e0c468"),)),
    "banana porridge": ("fffaec", "f0e0bc", "c0a878", (("ffe45c", "d8a828"),)),
    "rhubarb porridge": ("fff6ee", "f4dcc4", "c4a07c", (("f08ca0", "b84868"), ("b8d878", "7ca040"))),
    "rice porridge": ("ffffff", "ece8dc", "b4ac98", (("ffffff", "d4ccb8"),)),
    "acorn porridge": ("f4e2bc", "dcc08c", "a07c44", (("b87840", "74441c"),)),
}
WATER = ("e4f2fa", "b4d4e8", "7ca4c0", ())
RAW = ("e4f2fa", "b4d4e8", "7ca4c0", (("ff9a3c", "d8641c"), ("fbe894", "d0b050"), ("8cd054", "4c9034")))   # water with things in it, at the start


def vessel(outline, cx, top, soup, frame=0, full=1.6, rim=BRASS, rimw=1):
    """(behind, front) of a pot whose opening's middle is at (cx, top). outline = (px below the rim, radius) from rim to foot."""
    OUTLINES["last"] = outline
    behind, front = Canvas(), Canvas()
    yy, xx = np.mgrid[0:behind.px.shape[0], 0:behind.px.shape[1]]
    dx = xx - cx
    ys, rs = zip(*outline)
    R = rs[0]
    disc = lambda y, r: (dx / (r + .35)) ** 2 + ((yy - y) / max(round(r * FLAT) + .3, .5)) ** 2 <= .985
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
        for i, (ox, oy) in enumerate(() if not bits else ((-.62, -.1), (.52, .3), (-.12, .55), (.18, -.45), (-.38, .35), (.75, -.1), (-.3, -.55), (.3, .0))):
            x, y = int(cx + ox * (R - 2)), int(round(top + full + oy * (R - 2) * FLAT))
            hi, lo = bits[i % len(bits)]
            for px, py, c in ((x, y, hi), (x + 1, y, hi), (x, y + 1, lo), (x + 1, y + 1, lo)):
                if pool[py, px]:
                    behind.px[py, px] = (*rgb(c), 255)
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


CX, TOP = 28, 14
GROUND = TOP + 34            # the rim is this far above the ground: the belly hangs clear of the logs


def soot(front, foot):
    """The belly blackened a little by the fire, and lit by it from below."""
    yy, xx = np.mgrid[0:front.px.shape[0], 0:front.px.shape[1]]
    on = front.px[..., 3] > 0
    dark = on & (yy > foot - 4) & ((xx * 3 + yy * 5) % 7 < 3)
    front.px[dark, :3] = (front.px[dark, :3] * .62).astype(np.uint8)
    glow = on & ~np.roll(on, -2, 0) & np.roll(on, -1, 0) & (np.abs(xx - CX) < 9)
    front.px[glow] = (*rgb("ff9a3c"), 255)


def ears(front, r, y, drop=4, out=4, mat="p_brass"):
    for s in (-1, 1):
        loop(front, ((CX + s * (r - .5), TOP + y), (CX + s * (r + out), TOP + y), (CX + s * (r + out), TOP + y + drop), (CX + s * (r - 1), TOP + y + drop)), .5, mat)


def q_deep(soup, frame):
    b, f = vessel(((0, 14.5), (1.5, 13.4), (6, 13.2), (10, 11.6), (13, 8.8), (15, 5)), CX, TOP, soup, frame)
    soot(f, TOP + 17)
    ears(f, 14, 2.5)
    return b, f


def q_belly(soup, frame):
    b, f = vessel(((0, 13.5), (1.5, 11.8), (4, 12.8), (8, 14.4), (12, 12.8), (15, 9), (16.5, 5)), CX, TOP, soup, frame)
    soot(f, TOP + 18)
    ears(f, 13.6, 5)
    return b, f


def q_bowl(soup, frame):
    b, f = vessel(((0, 16.5), (1, 15.8), (4, 15), (8, 12.8), (11.5, 9.2), (13.5, 5)), CX, TOP, soup, frame)
    soot(f, TOP + 15)
    ears(f, 15.6, 2, 3)
    return b, f


# how each is held over the fire: big hearth stones either side, an iron ring on legs whose feet stand OUTSIDE the ring of stones
def on_stones(cv, front):
    if not front:
        return
    for s in (-1, 1):
        x = CX + s * 15.5
        x = int(x + s * 1.5)
        cv.paint(ell(x - 4, GROUND - 19, x + 4, GROUND - 13), "c_stone")                # three stones piled up, widest at the foot
        cv.paint(ell(x - 4 - (s < 0), GROUND - 13, x + 4 + (s > 0), GROUND - 7), "c_stone")
        cv.paint(ell(x - 5, GROUND - 7, x + 5, GROUND), "c_stone")
        camp.dot(cv, "c_moss", 1, (x - 3, GROUND - 5), (x - 2, GROUND - 6), (x - 3, GROUND - 4))


def on_ring(cv, front, r=13.6, y=7):
    hoop = [(CX + r * math.cos(t), TOP + y + r * FLAT * math.sin(t), .45) for t in np.linspace(0 if front else math.pi, math.pi if front else math.tau, 24)]
    if front:
        for s in (-1, 1):
            rod(cv, (CX + s * r, TOP + y, .6), (CX + s * (r + 5.5), GROUND - 1, .8), "p_iron")
    form(cv, hoop, "p_iron")


POTS = [("Q1", "deep pan on hearth stones", q_deep, on_stones), ("Q2", "round belly on an iron ring", q_belly, lambda cv, front: on_ring(cv, front, 14.6, 8)),
        ("Q3", "wide bowl on an iron ring", q_bowl, lambda cv, front: on_ring(cv, front, 14.8, 5)), ("Q4", "round belly on hearth stones", q_belly, on_stones)]


def spoon(whole=True):
    """30 x 9, held at SPOON_GRIP; its bowl to the left. Not whole = the bowl is under the soup."""
    cv = Canvas()
    form(cv, [(8 if whole else 5, 4, .7), (28, 4, .9)], "p_spoon")
    if whole:
        cv.paint(ell(2, 2, 9, 6), "p_spoon")
        cv.px[4, 4:8] = (*rgb(MAT["p_spoon"][2]), 255)
    return cv.px[:9, :31].copy()


SPOON_GRIP = (26, 4)


def lick(cv, paths, width=2.6, tones=3):
    """Flames that run along the given curves, thick at the root and thin at the tip."""
    yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
    heat = np.full(xx.shape, -9.0)
    for path in paths:
        n = len(path) - 1
        for x, y, r in smooth([(x, y, width * (1 - i / n) ** .7 + .15) for i, (x, y) in enumerate(path)], 10):
            heat = np.maximum(heat, r - np.hypot(xx - x, yy - y))
    camp.burn(cv, np.digitize(heat, (0, .8, 1.6, 2.3)[:tones]) - 1)


def hearth(outline, frame, front):
    """The fire under a pot, on the pot's own canvas. Behind it: the far stones, the bed of flame, tongues that show past its sides.
    In front: small tongues that lick up over the belly, the logs, the near stones."""
    cv = Canvas()
    t = frame / camp.FRAMES * math.tau
    ys, rs = zip(*outline)
    side = lambda down: np.interp(down, ys, rs)
    root = GROUND - 7
    foot = TOP + ys[-1] + 2
    if not front:
        for x in (-10, -4, 3, 9):
            camp.stone(cv, CX + x, GROUND - 9, 3, 2)
        paths = []
        for s, reach, ph in ((-1, 7, 0), (1, 5, 2.4), (-1, 11, 4.2), (1, 10, 5.3)):     # up round the sides, tips beside the pot
            up = max(reach + 4 * math.sin(t + ph), .5)
            w = .8 * math.sin(t * 1 + ph + 1)
            paths.append([(CX + s * 7, root), (CX + s * 11, foot - 1), (CX + s * (side(ys[-1] * .75) + 2.5), TOP + ys[-1] * .8), (CX + s * (side(up) + 2.2 + w), TOP + up)])
        lick(cv, paths, 3.2)
        yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
        for x, wide, ph in ((-9, 3.4, 1.1), (9, 3.4, 3.9), (-3.5, 3.6, 5.2), (4, 3.8, 0)):      # the bed: fat tongues, each with its own beat
            h = (root - foot + 3) * (.95 + .4 * math.sin(t + ph))
            bend = 2.2 * math.sin(t + ph + 1.2)
            lick(cv, [[(CX + x, root + 1), (CX + x * 1.05 - bend * .3, root - h * .35), (CX + x * 1.15 + bend * .5, root - h * .7), (CX + x * 1.3 + bend, root - h)]], wide, 4)
        return cv
    # the wood, and flames that come out of it and reach up over the belly now and then, so there is always copper to see
    camp.burning_logs(cv, CX, GROUND - 5, frame, tall=1.25)
    for x, y, rx, ry in ((-15, -4, 2, 2), (15, -4, 2, 2), (-10, -2, 3, 2), (10, -2, 3, 2), (-3, -1, 3, 2), (4, -1, 3, 2)):
        camp.stone(cv, CX + x, GROUND + y - 1, rx, ry)
    return cv


OUTLINES = {}


def steam(cv, frame):
    for n, x0 in enumerate((-6, 1, 7)):
        for k in range(5):
            y = TOP - 6 - k - (frame + n) % 3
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
    _, _, draw, stand = pot
    x, y = 30 - CX, 121 - GROUND
    b, f = draw(soup, frame)
    outline = OUTLINES["last"]
    behind, before, mist = hearth(outline, frame, False), Canvas(), Canvas()
    stand(behind, False)
    behind.blit(b)
    before.blit(f)
    before.blit(hearth(outline, frame, True))
    stand(before, True)
    steam(mist, frame)
    rim = y + TOP
    a = frame / camp.FRAMES * math.tau
    if taste:
        hand, angle, tool = (56, 76), .86, spoon()
    else:
        hand = (48 + math.cos(a) * 2.5, rim - 11)
        tip = (31 + math.cos(a) * 4, rim + 2 + math.sin(a) * 1.5)
        angle, tool = -math.atan2(tip[1] - hand[1], hand[0] - tip[0]), spoon(False)
    return scene(hand, angle, tool, [(behind.px, x, y)], [(before.px, x, y), (mist.px, x, y)])


BACK = (59, 67, 84, 255)


def sheet(path):
    K, w, h = 4, 100, 100
    crop = lambda a: Image.fromarray(a, "RGBA").crop((26, 54, 26 + w, 54 + h))
    font = ImageFont.truetype("arial.ttf", 20)
    img = Image.new("RGBA", (w * K * 4, h * K + 750), BACK)
    d = ImageDraw.Draw(img)
    names = list(SOUPS)
    for i, pot in enumerate(POTS):
        img.alpha_composite(crop(cooking(pot, SOUPS[names[i + 3]], i * 2)).resize((w * K, h * K), 0), (i * w * K, 24))
        d.text((i * w * K + 20, 6), f"{pot[0]}  {pot[1]}", "white", font)
    y = h * K + 30
    d.text((20, y), "the same pot through one flicker of the fire (Q1), and a taste", "white", font)
    for n in range(5):
        a = cooking(POTS[0], SOUPS["vegetable stew"], n * 2 % 8, n == 4)
        img.alpha_composite(crop(a).crop((0, 0 if n == 4 else 0, w, h)).resize((w * 3, h * 3), 0), (n * w * 3, y + 24))
    y += 340
    d.text((20, y), "what is in it: at the start, then each dish", "white", font)
    for n, soup in enumerate((RAW, *SOUPS.values())):
        b, f = q_deep(soup, n)
        b.blit(f)
        img.alpha_composite(Image.fromarray(b.px[4:36, 8:49].copy(), "RGBA").resize((41 * 4, 32 * 4), 0), (10 + n * 175, y + 34))
        d.text((20 + n * 175, y + 170), (["at the start"] + names)[n], "white", ImageFont.truetype("arial.ttf", 15))
    y += 200
    d.text((20, y + 20), "game size", "white", font)
    for n, pot in enumerate(POTS):
        img.alpha_composite(crop(cooking(pot, SOUPS["pumpkin soup"], 1)), (130 + n * 110, y))
    img.convert("RGB").save(path)


def moving(path):
    """The four side by side, the fire burning and her stirring."""
    K, w, h, frames = 4, 100, 84, []
    for n in range(camp.FRAMES):
        img = Image.new("RGBA", (w * K * 4, h * K), BACK)
        for i, pot in enumerate(POTS):
            img.alpha_composite(Image.fromarray(cooking(pot, list(SOUPS.values())[i + 3], n), "RGBA").crop((26, 70, 26 + w, 70 + h)).resize((w * K, h * K), 0), (i * w * K, 0))
        frames.append(img.convert("RGB").quantize(128, dither=Image.Dither.NONE))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=130, loop=0)


def export(out):
    """The chosen pot as the game shows it. Every picture is one box: 47 wide, its middle column under the pot, its last row on the ground."""
    save = lambda px, name: Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))
    box = (slice(1, GROUND), slice(CX - 23, CX + 24))
    _, _, draw, stand = POTS[2]
    for n in range(camp.FRAMES):
        b, f = draw(None, n)
        outline = OUTLINES["last"]
        back, front = hearth(outline, n, False), Canvas()
        stand(back, False)
        back.blit(b)
        front.blit(f)
        front.blit(hearth(outline, n, True))
        stand(front, True)
        steam(front, n)
        save(back.px[box], f"pot_back_{n:02d}")
        save(front.px[box], f"pot_front_{n:02d}")
    empty = draw(None, 0)[0].px
    for name, soup in {"water": WATER, "raw": RAW, **SOUPS}.items():
        cells = []
        for n in range(4):
            px = draw(soup, n)[0].px.copy()
            px[(px == empty).all(-1)] = 0
            cells.append(px[box])
        save(np.concatenate(cells, 1), f"pot_soup_{name.replace(' ', '_')}_00")
    save(spoon(), "cook_spoon_00")
    save(spoon(False), "cook_spoon_01")
    b, f = vessel(((0, 6), (1, 5.6), (4, 5), (6, 3.8), (7, 2.4)), 8, 5, None, 0, 0)
    for s in (-1, 1):
        f.px[7:10, 8 + s * 7] = (*BRASS[1 if s < 0 else 2], 255)
        f.px[(7, 9), 8 + s * 6] = (*BRASS[2], 255)
    b.blit(f)
    save(b.px[:16, :16], "find_copper_pot_00")


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    if "--sheet" not in sys.argv:
        export(sys.argv[1])
        sys.exit()
    sheet(os.path.join(sys.argv[1], "copper_pot_sheet.png"))
    moving(os.path.join(sys.argv[1], "copper_pot.gif"))
