"""Fishing: the rod, the float, the bucket she sits on, the four fish dishes and what lies in the pan while she cooks them.
(The fish, ponds and fillets come from lily_waters.py.)
Usage: python -I lily_fishing.py <out_dir> [--sheet]
-> fish_rod_00.png (in her hands), fish_float_00/01.png, fish_bucket_00.png, find_fishing_rod_00.png, food_<dish>_00.png,
   cook_fish_00/01.png, cook_stew_00/01.png; with --sheet also fishing_sheet.png (for review).
The sitting body is one of the swing rig's stills (lily_swing.py, SEAT).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_bow as lbow
import lily_finds as lf
import lily_swing as lsw
from lily_pixels import MAT, Canvas, ell, line, poly, rect, rgb

MAT.update({
    "rodwood": ("c99a5e", "9c6c38", "6e4820", "321e0a"),
    "twine_": ("f2e2b4", "d2b878", "a48a4c", "5a4620"),
    "steel": ("eef2f8", "b4bccc", "7a8294", "333948"),
    "bobred": ("ff8a70", "e23c30", "a4221c", "4c0a08"),
    "bobwhite": ("ffffff", "eef0f4", "c0c6d4", "505868"),
    "water": ("a8e4f4", "4cb0d8", "2c80b4", "14486e"),
    "bank": ("b8c0a4", "8c967a", "646e56", "343a2a"),
    "reed": ("9ae078", "58b044", "357a2c", "1a4416"),
    "tin": ("d4dcea", "9aa6bc", "6a758e", "323a4e"),
    "minnow": ("e8f4ff", "a8c8e0", "6c92b4", "2c4662"),
    "perch": ("e4ee80", "a8bc34", "74861c", "38420a"),
    "perchfin": ("ffb070", "ee6c28", "b04410", "581e04"),
    "catfish": ("b0a090", "807060", "584a3e", "2a2018"),
    "belly": ("fff6e0", "ecdcb8", "c4ac84", "6a5838"),
    "puffer": ("ffe898", "e8bc40", "b08418", "584004"),
    "koi": ("ffffff", "f6f0e8", "d0c4b8", "665a50"),
    "koiorange": ("ffac60", "f2701c", "b84a08", "5c2002"),
    "dragon": ("fff6a0", "f8c828", "c48a08", "6a4200"),
    "dragonfin": ("ff9c88", "e04838", "a0241c", "4c0c08"),
    "raw": ("ffc8b8", "f49080", "c46458", "6c2c28"),
    "grilled": ("eeb470", "c47c34", "8c5018", "442404"),
    "leaf": ("9ae078", "58b044", "357a2c", "1a4416"),
    "paper": ("ffffff", "f0e8da", "c8bca8", "665c4c"),
    "chip": ("fff0a0", "f8cc48", "c8921c", "70500a"),
    "lemon": ("fffac0", "f8e040", "c8aa10", "6a5802"),
})


def col(mat, tone=1):
    return (*rgb(MAT[mat][tone]), 255)


def dots(cv, pts, mat, tone=1):
    for x, y in pts:
        cv.px[y, x] = col(mat, tone)


def cut(draw, w, h, *args):
    cv = Canvas()
    draw(cv, *args)
    return np.array(cv.px[:h, :w])


def eye(cv, x, y):
    """A fish's eye: a white ring's glint and a dark pupil."""
    dots(cv, [(x, y - 1), (x - 1, y)], "bobwhite", 0)
    dots(cv, [(x, y)], "dragon", 3)
    cv.px[y, x] = (20, 16, 24, 255)


# ---- the fish: each its own silhouette, all facing left ---------------------------------------------------------------------

FISH = ("minnow", "perch", "catfish", "pufferfish", "koi", "golden_carp")      # the first ones, for the sheet (drawn by lily_fish.py)


def hanging(name):
    """A fish as it hangs by its mouth."""
    import lily_fish
    return np.ascontiguousarray(np.rot90(lily_fish.draw(name), k=-1))


# ---- the gear ----------------------------------------------------------------------------------------------------------------

ROD_GRIP, ROD_TIP = (52.0, 12.0), (1.5, 2.5)


def rod(cv):                                      # 60 x 16: held in her fist at ROD_GRIP, the line starts at ROD_TIP
    shaft = [(1, 2), (20, 4), (38, 8), (52, 12), (58, 14)]
    cv.paint(line(shaft, 1) | line(shaft[2:], 2), "rodwood")
    cv.px[line([(47, 11), (57, 14)], 2)] = col("twine_", 1)          # the wound grip
    for x in (49, 52, 55):
        cv.px[line([(x, 10), (x - 1, 14)])] = col("twine_", 2)
    cv.paint(ell(41, 10, 46, 15), "tin")                             # a little reel
    dots(cv, [(43, 12)], "tin", 3)
    cv.px[line([(1, 2), (1, 4)])] = col("steel", 2)                  # the bent nail at the tip


def rod_find(cv):                                 # 16 x 16: the inventory picture
    cv.paint(line([(1, 14), (8, 8), (14, 1)], 1), "rodwood")
    cv.px[line([(2, 14), (5, 11)], 2)] = col("twine_", 2)
    cv.paint(ell(4, 10, 8, 14), "tin")
    cv.px[line([(14, 2), (14, 9)])] = col("twine_", 1)
    cv.paint(ell(12, 8, 15, 12), "bobred")


def float_(cv, dipped):                           # 7 x 11: the float, standing and yanked under
    cv.px[line([(3, 0), (3, 2)])] = col("rodwood", 3)
    cv.paint(ell(1, 2, 5, 8), "bobwhite")
    cv.paint(ell(1, 2, 5, 8) & rect(0, 0, 7, 4), "bobred")
    if dipped:
        cv.px[5:, :] = 0
        cv.px[:, :] = np.roll(cv.px, 3, axis=0)
        dots(cv, [(0, 7), (6, 7), (1, 6), (5, 6)], "bobwhite", 0)



def bucket(cv):                                   # 17 x 17: upside down, she sits on its bottom
    cv.paint(poly((3, 1), (13, 1), (15, 15), (1, 15)), "tin")
    cv.paint(rect(2, 0, 14, 2), "tin")
    cv.paint(rect(0, 14, 16, 16), "tin")
    cv.px[line([(3, 5), (13, 5)])] = col("tin", 2)
    cv.px[line([(2, 11), (14, 11)])] = col("tin", 2)
    cv.px[line([(4, 3), (3, 13)])] = col("tin", 0)


def fillet(cv, salt):                             # 16 x 16: a larder ingredient; freshwater is pink, saltwater white with blue skin
    cv.paint(poly((1, 10), (4, 5), (9, 3), (14, 4), (15, 7), (11, 11), (5, 13), (2, 12)), "belly" if salt else "raw")
    for x in (5, 8, 11):
        cv.px[line([(x, 5), (x - 2, 11)])] = col("minnow" if salt else "belly", 1)
    if salt:
        cv.px[line([(3, 12), (6, 12), (11, 10), (14, 7)], 2)] = col("water", 2)


def grilled_fish(cv):                             # 17 x 17: a whole fish on a stick, grill marks, a leaf
    cv.paint(line([(1, 16), (15, 2)], 2), "rodwood")
    cv.paint(poly((10, 6), (16, 1), (15, 7), (12, 8)), "grilled")
    cv.paint(poly((2, 12), (3, 8), (8, 4), (12, 4), (13, 7), (9, 12), (4, 14)), "grilled")
    for x in (6, 9):
        cv.px[line([(x, 6), (x + 2, 9)])] = col("grilled", 3)
    cv.px[10, 4] = (20, 16, 24, 255)
    cv.paint(ell(10, 10, 15, 13), "leaf")


def fish_and_chips(cv):                           # 17 x 17: battered fish and chips in a paper cone, a lemon wedge
    for x, top in ((3, 3), (5, 1), (12, 2), (10, 4)):
        cv.paint(rect(x, top, x + 1, 9), "chip")
    cv.paint(poly((5, 8), (6, 3), (10, 1), (12, 4), (10, 9)), "grilled")
    cv.paint(poly((1, 7), (8, 10), (15, 7), (9, 16), (7, 16)), "paper")
    cv.px[line([(4, 10), (12, 10)])] = col("water", 2)
    cv.paint(poly((11, 8), (16, 6), (14, 11)), "lemon")


def fish_stew(cv):                                # 17 x 17: a brown pot of pale stew with chunks of fish, steam
    for x, y in ((5, 1), (5, 2), (6, 3), (11, 0), (10, 1), (10, 2), (11, 3)):
        dots(cv, [(x, y)], "bobwhite", 1)
    cv.paint(poly((1, 8), (15, 8), (13, 15), (3, 15)), "rodwood")
    cv.paint(ell(0, 5, 16, 10), "rodwood")
    cv.paint(ell(2, 6, 14, 9), "belly", outline=False, shade=False)
    cv.paint(ell(3, 4, 7, 8), "raw")
    cv.paint(ell(8, 5, 12, 8), "raw")
    dots(cv, [(8, 7), (13, 7), (3, 8)], "leaf", 1)


def sea_surprise(cv):                             # 17 x 17: a white fillet on a blue plate with a fried egg on top
    cv.paint(ell(0, 8, 16, 15), "water")
    cv.paint(poly((2, 11), (4, 7), (9, 6), (14, 7), (13, 11), (8, 13), (3, 12)), "belly")
    cv.px[line([(3, 12), (8, 12), (13, 10)])] = col("water", 2)
    cv.paint(ell(4, 4, 12, 10), "bobwhite")
    cv.paint(ell(6, 5, 10, 8), "chip")
    dots(cv, [(3, 10), (13, 9)], "leaf", 1)


def pan_fish(cv, mat):                            # 16 x 6: a fish lying in the pan
    cv.paint(poly((11, 3), (15, 0), (14, 3), (15, 5)), mat)
    cv.paint(ell(1, 1, 12, 5), mat)
    dots(cv, [(3, 2)], "catfish", 3)


def pan_stew(cv, frame):                          # 16 x 6: stew in the pan, bubbling; the second is done
    mat = "belly" if frame == 0 else "grilled"
    cv.paint(ell(1, 1, 14, 5), mat)
    for x, y in (((4, 2), (9, 3), (12, 2)) if frame == 0 else ((5, 3), (8, 1), (11, 3))):
        dots(cv, [(x, y), (x + 1, y)], mat, 0)
    dots(cv, [(6, 4), (10, 2)], "leaf", 1)


# ---- the sheet -----------------------------------------------------------------------------------------------------------------

SEAT = 7          # lily_swing's body still she sits in


def seated_body():
    """Her side view sitting: hips low, shins forward."""
    return lsw.body_frame(SEAT, False), lsw.shoulder(SEAT)


def scene(frame, dipped, caught=None, pond_px=None, gear=None):
    """Her on the bucket by a pond (lily_ponds.py), at art size. `caught` = a fish she has just pulled out.
    `gear` = other looks from lily_rod_gear.py: ((rod, grip, tip), line strip, (bobber, tie, waterline point))."""
    if pond_px is None:
        import lily_ponds
        pond_px = lily_ponds.draw("lake", frame)
    W, H = 240, 130
    ox, oy = 150, -14                                               # where the body's canvas sits
    ground = lsw.GROUND + oy
    out = np.zeros((H, W, 4), dtype=np.uint8)
    body, s = seated_body()
    sn = (s[0] + ox, s[1] + oy)
    lf.over(out, pond_px, int(sn[0]) - 160, ground - 79)            # its right edge stops short of her feet
    lf.over(out, cut(bucket, 17, 17), ox + 40, ground - 16)

    hand = (sn[0] - (16 if caught is None else 8), sn[1] + (9 if caught is None else 2))
    tilt = 0.12 if caught is None else 1.05                        # the rod lifts when she strikes
    (nu, nup), (nf, nfp) = lbow.arm_parts("red")
    (fu, fup), (ff, ffp) = lbow.arm_parts("red_far")
    far = (hand[0] + 5, hand[1] + 3)
    el, au, af = lsw.two_bone((sn[0] + 0.5, sn[1] + 0.5), far)
    lsw.place(out, fu, fup, (sn[0] + 0.5, sn[1] + 0.5), au)
    lsw.place(out, ff, ffp, el, af)
    lf.over(out, body, ox, oy)

    rod_px, grip, end = gear[0] if gear else (cut(rod, 60, 16), ROD_GRIP, ROD_TIP)
    lsw.place(out, rod_px, grip, hand, tilt)
    v = lsw.rot((end[0] - grip[0], end[1] - grip[1]), tilt)
    tip = (hand[0] + v[0], hand[1] + v[1])
    el, au, af = lsw.two_bone(sn, hand)
    lsw.place(out, nu, nup, sn, au)
    lsw.place(out, nf, nfp, el, af)

    if gear:
        import lily_gear as lg
        _, strip, (bob, tie, surface) = gear
        out = out.astype(float)
        if caught is None:
            at = (int(sn[0]) - 92.5, ground - 8.5)                  # the bobber's middle, on the water
            lg.lay(out, [tip, (at[0] + tie[0] - surface[0], at[1] + tie[1] - surface[1] + 1)], strip)
            lg.stamp(out, bob, surface, at)
        else:
            px = hanging(caught)
            end = (int(tip[0]) - 0.5, int(tip[1]) + 16)
            lg.lay(out, [tip, (end[0], end[1] + 2)], strip)
            lg.stamp(out, px, (px.shape[1] / 2, 0), end)
        return np.clip(np.round(out), 0, 255).astype(np.uint8)

    img = Image.fromarray(out, "RGBA")
    d = ImageDraw.Draw(img)
    thread = col("twine_", 0)
    if caught is None:
        at = (int(sn[0]) - 93, ground - (12 if not dipped else 9))
        d.line([tip, (at[0], at[1])], fill=thread)
        out = np.array(img)
        lf.over(out, cut(float_, 7, 11, dipped), at[0] - 3, at[1] - (2 if not dipped else 5))
    else:
        fish = hanging(caught)
        at = (int(tip[0]) - 1, int(tip[1]) + 16)
        d.line([tip, (at[0], at[1] + 1)], fill=thread)
        out = np.array(img)
        lf.over(out, fish, at[0] - fish.shape[1] // 2, at[1])
    return out


def sheet(path):
    BG, INK = "3b4354", (236, 226, 207, 255)
    W = 1540
    rows = []                                                      # (height, [(x, y, picture)], [(x, y, words)])

    def row(title, cells, k, gap=40):
        x, pics, words, tall = 16, [], [(16, 6, title)], 0
        for label, px in cells:
            big = lf.big(np.ascontiguousarray(px), k)
            pics.append((x, 24, big))
            words.append((x, 28 + big.shape[0], label))
            x += max(big.shape[1], 7 * len(label)) + gap
            tall = max(tall, big.shape[0])
        rows.append((tall + 52, pics, words))

    row("FISHING: waiting / a bite (the float goes under) / the catch",
        [("waiting", scene(0, False)), ("bite!", scene(1, True)), ("got it", scene(2, False, "perch"))], 3, 10)
    row("the same at game size", [("", scene(0, False)), ("", scene(2, False, "koi"))], 2, 30)
    row("the fish", [(n, np.rot90(hanging(n))) for n in FISH], 3)
    junk = []
    for name in ("boot", "fish_bone"):
        p = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "sprites", "lily", f"find_{name}_00.png")
        junk.append(("old " + name if name == "boot" else "fish bone", np.array(Image.open(p).convert("RGBA"))))
    row("sometimes instead (already in the game)", junk, 7)
    row("gear: rod (inventory), rod in her hands, float, bitten float, bucket",
        [("rod", cut(rod_find, 16, 16)), ("in hand", cut(rod, 60, 16)), ("float", cut(float_, 7, 11, False)),
         ("bite", cut(float_, 7, 11, True)), ("bucket", cut(bucket, 17, 17))], 5)
    row("cooking", [("freshwater fillet", cut(fillet, 16, 16, False)), ("saltwater fillet", cut(fillet, 16, 16, True)), ("grilled fish", cut(grilled_fish, 17, 17)),
                    ("fish and chips", cut(fish_and_chips, 17, 17)), ("fish stew", cut(fish_stew, 17, 17)),
                    ("sea surprise", cut(sea_surprise, 17, 17))], 7, 80)

    H = sum(r[0] for r in rows)
    img = np.zeros((H, W, 4), dtype=np.uint8)
    img[...] = (*rgb(BG), 255)
    y = 0
    for h, pics, _ in rows:
        for x, dy, pic in pics:
            lf.over(img, pic, x, y + dy)
        y += h
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    y = 0
    for h, _, words in rows:
        for x, dy, text in words:
            d.text((x, y + dy), text, fill=INK)
        y += h
    im.save(path)


def write_parts(out):
    def save(name, px):
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))

    save("fish_rod_00", cut(rod, 60, 16))                          # grip ROD_GRIP, line from ROD_TIP
    save("fish_float_00", cut(float_, 7, 11, False))
    save("fish_float_01", cut(float_, 7, 11, True))
    save("fish_bucket_00", cut(bucket, 17, 17))
    save("find_fishing_rod_00", cut(rod_find, 16, 16))
    for name, draw in (("grilled_fish", grilled_fish), ("fish_and_chips", fish_and_chips),
                       ("fish_stew", fish_stew), ("sea_surprise", sea_surprise)):
        save(f"food_{name}_00", cut(draw, 17, 17))
    save("cook_fish_00", cut(pan_fish, 16, 6, "raw"))
    save("cook_fish_01", cut(pan_fish, 16, 6, "grilled"))
    for f in range(2):
        save(f"cook_stew_{f:02d}", cut(pan_stew, 16, 6, f))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    write_parts(out)
    if "--sheet" in sys.argv:
        sheet(os.path.join(out, "fishing_sheet.png"))
        print("wrote", os.path.join(out, "fishing_sheet.png"))
