"""Her dragon oven and heart waffle iron as the game shows them. Usage: python -I lily_dragon_oven.py <out_dir> [--sheet]
The oven's head is ONE lump of clay (soft-joined ellipsoids, one light), its opening is the open mouth with lips raised out of the same
clay. Called by make_sprites.ps1. -> oven_back_NN (8, the burning oven), oven_front_NN (8, what hides the peel's far end),
oven_raw_<dish>_00 / oven_done_<dish>_00 (what lies in the mouth, 4 equal cells), oven_peel[_raw|_done]_..., oven_steam_NN (4),
iron_open / iron_raw / iron_pale / iron_done / iron_shut, heart_<dish> (waffles out of this iron), food_ and find_ pictures.
The peel, the bakes, the iron and the designs not chosen: lily_oven.py. --sheet: dragon_oven_sheet.png, dragon_oven.gif, for review.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_camp as camp
import lily_oven as ov
import lily_pot as pot
from lily_oven import CLAY, CX, FLOOR, GROUND, art, get
from lily_pixels import MAT, Canvas, ell, grow, rect, rgb
from lily_round import form, smooth

LINE = rgb("3a2010")


def lump(parts, bumps=()):
    """(height towards us, inside) of ellipsoids (x, y, rx, ry, depth) melted together; bumps = soft hills or, negative, dents."""
    yy, xx = get(Canvas())
    zs = []
    for x, y, rx, ry, deep in parts:
        k = 1 - ((xx - x) / rx) ** 2 - ((yy - y) / ry) ** 2
        zs.append(np.where(k > 0, deep * np.sqrt(np.maximum(k, 0)), -3 + 3 * np.maximum(k, -3)))
    zs = np.array(zs)
    z = 1.6 * np.log(np.exp(zs / 1.6).sum(0))
    on = (zs > 0).any(0)
    for x, y, rx, ry, up in bumps:
        z = z + up * np.exp(-((xx - x) / rx) ** 2 - ((yy - y) / ry) ** 2)
    return z, on


def away(mask):
    """Distance of every pixel to the edge of the mask."""
    yy, xx = get(Canvas())
    edge = np.argwhere(mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1)))
    return np.min([np.hypot(yy - a, xx - b) for a, b in edge], 0)


def closed(points):
    """The inside of a smooth closed curve through the points."""
    pts = [(x, y, 0) for x, y in points]
    around = smooth(pts + pts[:3], 8)
    curve = [(x, y) for x, y, *_ in around][8:-8]
    img = Image.new("1", (Canvas().px.shape[1], Canvas().px.shape[0]))
    ImageDraw.Draw(img).polygon([(round(x), round(y)) for x, y in curve], fill=1)
    return np.array(img)


def head(frame, food, parts, bumps, gape, eye, teeth, nostril, lip=1.9):
    cv = Canvas()
    yy, xx = get(cv)
    ov.plinth(cv, FLOOR + 5, 19)
    hole = closed(gape)
    # horns and the row of spines grow out of the back of the head
    for x, y, k in ((CX - 7, FLOOR - 19, 1.0), (CX - 14, FLOOR - 15, .85)):
        path = [(x + 1, y + 4, 3.2 * k), (x - 3, y - 1, 2.8 * k), (x - 8, y - 4, 2.2 * k), (x - 13 * k, y - 9 * k, .7)]
        form(cv, path, "o_clay")
        for t in (.3, .5, .7):
            a = [np.interp(t * 3, range(4), [q[n] for q in path]) for n in (0, 1)]
            for d in (-1, 0, 1):
                px, py = int(round(a[0] + d * .7)), int(round(a[1] - d))
                if cv.px[py, px, 3] and not (cv.px[py, px, :3] == LINE).all():
                    cv.px[py, px] = (*CLAY[4], 255)
    z, on = lump(parts, bumps)
    on = on | grow(grow(hole))                                                          # the far lip closes the mouth where the jaws part
    z = np.maximum(z, np.where(grow(grow(hole)), 2.5, -99))
    d = away(hole)
    z = z + np.where(hole, 0, lip * np.exp(-((d - 1.5) / 1.5) ** 2))                    # the lips
    gy, gx = np.gradient(z)
    n = np.sqrt(gx ** 2 + gy ** 2 + 1)
    light = (.52 * gx + .62 * gy + .6) / n                                              # from the upper left, and from the front
    light = light + .035 * np.sin(xx * .9 + yy * .55) + .03 * np.sin(xx * .35 - yy * 1.1)
    tone = 5 - np.digitize(light, (-.1, .16, .4, .64, .86))
    body = on & (yy <= FLOOR + 7)
    for i, c in enumerate(CLAY):
        cv.px[body & (tone == i)] = (*c, 255)
    cv.px[grow(body) & ~body & (yy <= FLOOR + 7)] = (*LINE, 255)
    # inside: dark throat, embers, flames, and the far lip lit by them
    cv.px[hole] = (*rgb("2a0e0a"), 255)
    xs, ys = np.nonzero(hole)[::-1]
    mx, low = xs.mean() + 1, ys.max()
    glow = np.hypot((xx - mx) / (np.ptp(xs) * .55), (yy - low + 1) / (np.ptp(ys) + 1))
    for lim, c in ((.95, "5a1c0c"), (.72, "8c3010"), (.5, "c04c14")):
        cv.px[hole & (glow < lim + .05 * math.sin(frame / camp.FRAMES * math.tau))] = (*rgb(c), 255)
    fire, t, h = Canvas(), frame / camp.FRAMES, np.ptp(ys)
    camp.paint_tongues(fire, [camp.tongue(mx + a, low, low - k * h * (.8 + .2 * math.sin(t * math.tau + p)), r, t, p, lean)
                              for a, k, r, p, lean in ((-7, .6, 2.1, 0, -.5), (-2.5, 1, 2.8, 2.3, 0), (3, .85, 2.6, 4.3, .5), (7, .6, 1.9, 1.2, .5))], low, h)
    lit = hole & (fire.px[..., 3] > 0)
    cv.px[lit] = fire.px[lit]
    floor = hole & ~np.roll(hole, -1, 0)
    for x, y in zip(*np.nonzero(floor)[::-1]):
        cv.px[y, x] = (*camp.FLAME[(x * 3 + frame // 2) % 3], 255)
    rim = grow(hole) & ~hole & body
    cv.px[rim & (yy > ys.mean())] = (*rgb("e88838"), 255)                               # firelight on the lower lip
    cv.px[rim & (yy <= ys.mean())] = (*rgb("7c3c1c"), 255)
    for x, up, size in teeth:                                                           # teeth sit in the lips; up = from the lower one
        col = np.nonzero(hole[:, x])[0]
        if len(col):
            y0 = col.max() if up else col.min()
            for k in range(size):
                for w in range(2 if k < size - 1 else 1):
                    cv.px[y0 - k if up else y0 + k, x + w] = (*rgb("fffaec" if w == 0 else "d8c8a0"), 255)
    if food is not None:
        fh, fw = food.shape[:2]
        pot.lay(cv.px, food, round(mx) - fw // 2, low - fh + 1)
    ex, ey, wide = eye                                                                  # fast asleep
    for i in range(wide):
        dip = round(2 * math.sin(math.pi * (i + .5) / wide))
        cv.px[ey + dip, ex + i] = (*LINE, 255)
        if i in (1, wide // 2, wide - 2):
            cv.px[ey + dip + 1, ex + i] = (*LINE, 255)
    for x, y in nostril:
        cv.px[y, x] = cv.px[y, x + 1] = (*LINE, 255)
        cv.px[y - 1, x + 1] = (*CLAY[4], 255)
    for n, (x, y) in enumerate(nostril):
        snort(cv, x + 1, y - 1, frame + n * camp.FRAMES // 2, -1 if n == 0 and len(nostril) > 1 else 1)
    return cv, hole


def snort(cv, x, y, frame, side):
    """Smoke out of a nostril, in front of the snout: small and thick where it leaves, then drifting out and up, wider and thinner."""
    puffs = Canvas()
    for k in range(5):
        t = (k + (frame % camp.FRAMES) / camp.FRAMES) / 5
        px, py = x + side * 5 * math.sin(t * 1.9) + .8 * math.sin(t * 9), y - 19 * t ** 1.15
        r = .7 + 2.1 * math.sin(math.pi * min(1, t * .85 + .12))
        yy, xx = get(cv)
        on = (xx - px) ** 2 + (yy - py) ** 2 <= r * r
        lit = on & ((xx - px) + (yy - py) < r * .35)
        a = int(235 * (1 - t) ** .7)
        for m, c in ((on, (168, 174, 192)), (lit, (240, 243, 250))):
            puffs.px[m & (puffs.px[..., 3] <= a)] = (*c, a)
    pot.lay(cv.px, puffs.px, 0, 0)


F = FLOOR
BASE = ((CX, F + 3, 19.5, 7, 9),)


def yawn(frame, food=None):
    """The jaws wide apart, seen from the side: the peel goes in between them."""
    return head(frame, food, BASE + ((CX - 6, F - 7, 14.5, 14, 13), (CX + 8, F - 12.5, 13, 6, 10), (CX + 7, F + 3, 14.5, 5, 11)),
                ((CX + 16, F - 17, 3, 2, 2.5), (CX - 4, F - 13, 5, 2, 2)),
                ((CX - 4, F - 3), (CX + 2, F - 7), (CX + 10, F - 9), (CX + 17, F - 7), (CX + 18.5, F - 3), (CX + 17, F + 1), (CX + 8, F + 2), (CX + 1, F + 1)),
                (CX - 7, F - 12, 8), ((CX + 4, 0, 3), (CX + 9, 0, 3), (CX + 15, 0, 4), (CX + 1, 1, 2), (CX + 16, 1, 3)), ((CX + 17, F - 16),))


def round_mouth(frame, food=None):
    """Mid-yawn, the face half turned to us: a round open mouth under a blunt snout."""
    return head(frame, food, BASE + ((CX - 2, F - 7, 17, 15, 13), (CX + 7, F - 12, 11, 7, 14), (CX + 7, F + 2, 12.5, 6, 13)),
                ((CX + 4, F - 17, 2.2, 1.6, 2.5), (CX + 12, F - 17, 2.2, 1.6, 2.5), (CX - 8, F - 12, 4.5, 2, 2)),
                ((CX - 1, F - 5), (CX + 3, F - 9.5), (CX + 8, F - 10.5), (CX + 13, F - 9), (CX + 16, F - 4), (CX + 13.5, F + 1), (CX + 7, F + 2.5), (CX + 1, F + 1)),
                (CX - 12, F - 11, 7), ((CX + 2, 0, 3), (CX + 12, 0, 3), (CX + 3, 1, 2), (CX + 12, 1, 2)), ((CX + 4, F - 16), (CX + 11, F - 16)))


def grin(frame, food=None):
    """A long flat snout and a broad grin, the lower lip pushed out like a shelf."""
    return head(frame, food, BASE + ((CX - 7, F - 6, 13.5, 12.5, 12), (CX + 7, F - 11, 14, 5.5, 11), (CX + 9, F + 4, 13.5, 4, 14)),
                ((CX + 17, F - 14.5, 2.5, 2, 2.5), (CX - 5, F - 14, 5, 1.8, 2.5)),
                ((CX - 6, F - 7), (CX - 1, F - 6), (CX + 8, F - 7.5), (CX + 17, F - 8), (CX + 20, F - 4), (CX + 18, F + 1), (CX + 7, F + 2), (CX - 2, F - 1)),
                (CX - 9, F - 14, 7), tuple((CX + x, 0, 2 + (x in (3, 15))) for x in (0, 3, 6, 9, 12, 15)) + ((CX + 17, 1, 3),), ((CX + 17, F - 14),))


DRAGONS = [("D1", "wide yawn", yawn), ("D2", "round yawn, half turned to you", round_mouth), ("D3", "broad grin", grin)]


def baking(draw, frame, step, bake):
    raw, done = art(bake[1]), art(bake[2])
    cv, hole = draw(frame, done if step == "wait" else None)
    x, y = ov.OX - CX, 121 - GROUND
    xs, ys = np.nonzero(hole)[::-1]
    mx, low = xs.mean() + ov.OX - CX, ys.max() + y
    yy, xx = get(cv)
    front = cv.px.copy()                                                        # what is in front of the peel: all but the mouth and what lies right of it
    front[hole | (xx > xs.mean()) & (yy < ys.max() + 1) & (yy > ys.min())] = 0
    over = [(front, x, y)]
    if step == "wait":
        near, angle, tool, grip = (58, 90), 1.25, ov.peel(), (28, 11)
    else:
        slope = .34 if step == "in" else .12
        tx, ty = (mx - 5, low - 1) if step == "in" else (mx + 12, low - 9)
        near, angle, tool, grip = (tx + 41 * math.cos(slope), ty - 41 * math.sin(slope)), -slope, ov.peel(raw if step == "in" else done), ov.PEEL_GRIP
        if step == "out":
            over = []
            mist = Canvas()
            for n in range(3):
                for k in range(4):
                    mist.px[24 - k - n % 2, 28 + 4 * n + round(math.sin(k + n + frame))] = (232, 236, 246, 200 - 40 * k)
            over.append((mist.px, round(mx) - 18, 60))
    return ov.pose(near, angle, tool, grip, [(cv.px, x, y)], None, 6, over)


def sheet(path):
    K, w, h = 5, 112, 82
    box = (18, 72, 18 + w, 72 + h)
    img = Image.new("RGBA", (w * K * 3, h * K + 3 * h * 3 + 50), pot.BACK)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("arial.ttf", 20)
    for i, (code, name, draw) in enumerate(DRAGONS):
        ov.shot(img, baking(draw, i * 2, "wait", ov.BAKES[(0, 3, 1)[i]])[:, :], box, (i * w * K, 26), K)
        d.text((i * w * K + 20, 6), f"{code}  {name}", "white", font)
        for j, step in enumerate(("in", "wait", "out")):
            ov.shot(img, baking(draw, j * 3 + i, step, ov.BAKES[(3, 4, 2)[i]]), box, (j * w * 3 + 60, h * K + 40 + i * h * 3), 3)
        d.text((10, h * K + 60 + i * h * 3), code, "white", font)
        a = Canvas()
        ov.shot(img, baking(draw, 1, "in", ov.BAKES[0]), box, (1200 + 0, h * K + 90 + i * h * 3), 1)
        ov.shot(img, np.pad(draw(3)[0].px, ((0, 60), (0, 60), (0, 0))), (4, 4, 64, 60), (1330, h * K + 60 + i * h * 3), 4)
    img.convert("RGB").save(path)


def moving(path):
    K, w, h, frames = 4, 112, 82, []
    for n in range(24):
        step = ("in", "wait", "out")[n // 8]
        img = Image.new("RGBA", (w * K * 3, h * K), pot.BACK)
        for i, (_, _, draw) in enumerate(DRAGONS):
            ov.shot(img, baking(draw, n % 8, step, ov.BAKES[(0, 3, 1)[i]]), (18, 72, 18 + w, 72 + h), (i * w * K, 0), K)
        frames.append(img.convert("RGB").quantize(128, dither=Image.Dither.NONE))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=130, loop=0)


CHOSEN = round_mouth                                                             # the user's pick, D2
DISHES = {"bread": 0, "pumpkin_pie": 1, "rhubarb_crumble": 2, "stuffed_pumpkin": 3, "home_pizza": 4}      # food id -> ov.BAKES


def f_pizza(cv):
    """A whole one on her board, one slice already cut."""
    cv.paint(ell(0, 5, 16, 16), "o_wood")
    cv.paint(ell(1, 3, 15, 14), "o_crust")
    cv.paint(ell(3, 5, 13, 12), "o_red", outline=False, shade=False)
    ov.dots(cv, "o_dough", 0, (5, 6), (6, 6), (9, 6), (10, 7), (4, 8), (7, 8), (8, 8), (11, 9), (5, 10), (6, 10), (9, 11), (10, 11))
    ov.dots(cv, "o_dough", 1, (6, 7), (10, 6), (5, 8), (8, 9), (11, 10), (6, 11), (9, 10))
    ov.dots(cv, "o_leaf", 0, (8, 6), (5, 9), (10, 9), (8, 11))
    ov.dots(cv, "o_leaf", 1, (9, 7), (6, 9), (11, 8), (7, 11))
    ov.dots(cv, "o_crust", 3, *((8 + k, 8 + k // 2) for k in range(7)), *((8 + k // 2, 8 + k) for k in range(6)))


def f_jam_heart(cv):
    ov.f_heart(cv)
    for x, y in ((3, 3), (11, 3), (7, 8)):
        cv.paint(ell(x, y, x + 2, y + 2), "o_ber")
        ov.dots(cv, "o_ber", 0, (x, y))


SMALL = ("..k..............", ".kok...k.........", ".kook.kok........", "..kookkook.......", "...koookokkkk....", "...kllllllllokkk.", "..kllllllloolookk",
         ".kllllllloookkook", ".klkllklloooooook", ".kllkkllookwrwrwk", ".kllllloookrrrrrk", ".koollooookffyffk", ".kooooooookwffwfk", ".kdoooooooooooook",
         "kskddddddddddddsk", "ksskssskssskssskk", ".kkkkkkkkkkkkkkk.")


def i_oven(cv):
    """The oven, small, as the thing she owns."""
    ink = {"k": "3a2010", "l": "f8dcae", "o": "dcae74", "d": "b27f48", "r": "7a2410", "f": "f08420", "y": "ffe070", "w": "fffaec", "s": "9a9ca8"}
    for y, row in enumerate(SMALL):
        for x, c in enumerate(row):
            if c != ".":
                cv.px[y, x] = (*rgb(ink[c]), 255)


def i_iron(cv):
    """The iron, small and open."""
    lid, low = ov.heart(1, 0, 9, 8, True), ov.heart(1, 9, 9, 6)
    form(cv, [(9, 5, .7), (14, 4, .9)], "o_grip")
    form(cv, [(9, 12, .7), (14, 12, .9)], "o_grip")
    for m in (lid, low):
        cv.paint(m, "o_iron")
        ov.pattern(cv, m & ~grow(~m), "o_iron", 0, 2, False)


def export(out):
    save = lambda px, name: Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))
    box = (slice(1, GROUND + 1), slice(CX - 28, CX + 29))
    for n in range(camp.FRAMES):
        cv, hole = CHOSEN(n)
        save(cv.px[box], f"oven_back_{n:02d}")
    xs, ys = np.nonzero(hole)[::-1]
    mx, low = xs.mean(), ys.max()
    yy, xx = get(cv)
    solid = head_only().px[..., 3] == 255
    for n in range(camp.FRAMES):                                                # (with the smoke that passes in front of the snout)
        front = CHOSEN(n)[0].px
        front[~solid | hole | (xx > mx) & (yy <= low) & (yy > ys.min())] = 0
        save(front[box], f"oven_front_{n:02d}")
    for dish, n in DISHES.items():
        for state, draw in zip(("raw", "done"), ov.BAKES[n][1:]):
            a, cell = art(draw), Canvas()
            pot.lay(cell.px, a, round(mx + 1) - a.shape[1] // 2, low - a.shape[0] + 1)
            save(np.concatenate([cell.px[box]] * 4, 1), f"oven_{state}_{dish}_00")
            save(ov.peel(a), f"oven_peel_{state}_{dish}_00")
    save(ov.peel(), "oven_peel_00")
    for n in range(4):
        mist = Canvas()
        for k in range(3):
            for up in range(9):
                x = 3 + 5 * k + round(1.2 * math.sin(up * .8 + k * 2 + n * math.tau / 4))
                mist.px[15 - up - 2 * (k == 1), x:x + (2 if 1 < up < 6 else 1)] = (236, 240, 248, 190 - 20 * up)
        save(mist.px[:16, :18], f"oven_steam_{n:02d}")
    MAT["o_half"] = ("ffecc0", "f4d494", "d0a464", "6e4820")
    for name, state, waffle in (("open", "open", None), ("raw", "open", "o_dough"), ("pale", "open", "o_half"), ("done", "open", "o_crust"), ("shut", "shut", None)):
        save(ov.iron("heart", state, waffle), f"iron_{name}_00")
    for name, draw in (("heart_waffles", ov.f_heart), ("heart_strawberry_waffles", f_jam_heart), ("food_bread", ov.f_bread), ("food_stuffed_pumpkin", ov.f_stuffed), ("food_home_pizza", f_pizza)):
        save(art(draw, 17, 17), name + "_00")
    save(art(i_oven, 17, 17), "find_clay_oven_00")
    save(art(i_iron, 16, 16), "find_waffle_iron_00")
    left = ov.OX - CX
    print(f"mouth: middle {mx + left:.1f}, floor {low + 121 - GROUND}, in her frame")


def head_only():
    """The oven without its smoke."""
    global snort
    kept, snort = snort, lambda *a: None
    try:
        return CHOSEN(0)[0]
    finally:
        snort = kept


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    if "--sheet" in sys.argv:
        sheet(os.path.join(sys.argv[1], "dragon_oven_sheet.png"))
        moving(os.path.join(sys.argv[1], "dragon_oven.gif"))
    else:
        export(sys.argv[1])
