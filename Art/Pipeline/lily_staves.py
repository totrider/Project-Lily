"""The seven staffs and rods drawn again after the user's pictures (2027-01-01): white, grey and black staff, sky staff, triangle staff, puppet rod,
fire rod. All point left. Crystal, blue ball, the gap between the triangles and the red ball pulse with light (GLOWS, glow_frame; sheets by lily_lit.py).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
from lily_finds import L, P
from lily_legends import both, roll

lf.M.update({                                                                           # light, base, shade, line
    "vivory": ("ffffff", "ece6d8", "c0b6a4", "4e4436"),
    "vgilt": ("e8c890", "b88a50", "80582c", "4e4436"),
    "vbark": ("b87a4c", "7c4a2c", "4e2c1a", "221108"),
    "vgem": ("ffffff", "e4f2ff", "acc8e4", "52708e"),
    "vblack": ("7c7ea0", "34344a", "1e1e2e", "0a0a12"),
    "vglass": ("ffffff", "c8ccd8", "868ca2", "2c2e40"),
    "vgold": ("ffeca0", "d8a23c", "96682a", "40280e"),
    "vblue": ("7c8cf0", "4050b8", "2a3480", "12163e"),
    "vsky": ("c8fbff", "3ca4f4", "1c58c4", "0c2460"),
    "vcyan": ("e0ffff", "4ceaea", "1ca4b4", "0c4450"),
    "vteal": ("bcdcd4", "6e9a94", "446a68", "162c30"),
    "vsilver": ("ffffff", "ccd8dc", "8c9ea8", "2c3a44"),
    "vnavy": ("7090ac", "34526e", "1e3246", "0a1620"),
    "vcream": ("ffffff", "e6dcc8", "b0a288", "463c2c"),
    "vfire": ("ffc4b4", "f4241c", "b00c14", "4c0408"),
    "vpurple": ("a088e8", "6248b0", "40307c", "1a1038"),
})


def turned(a, c, prof, mat):
    """Something round along the middle row, its half width given at a few columns."""
    xs, hs = zip(*prof)
    for x in range(int(xs[0]), int(xs[-1]) + 1):
        h = int(np.interp(x, xs, hs) + 0.5)
        for y in range(-h, h + 1):
            a.put(x, c + y, mat, 0 if y <= -h + (h > 3) else 2 if y >= h - (h > 2) else 1)


def ball(a, cx, cy, r, mat, spark=True):
    """A lit ball: bright toward the upper left, dark along the lower right, with light gathered again at its far side."""
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d = np.hypot(xx - cx, yy - cy)
    for y, x in zip(*np.nonzero(d < r + 0.35)):
        s = np.hypot(x - cx + 0.38 * r, y - cy + 0.38 * r) / r
        a.put(x, y, mat, 0 if s < 0.42 else 1 if s < 1.02 else 2)
    if spark:
        a.put(int(round(cx - 0.4 * r)), int(round(cy - 0.45 * r)), "vgem", 0)
        if r > 4:
            a.put(int(round(cx - 0.4 * r)) + 1, int(round(cy - 0.45 * r)), "vgem", 0)


def shine(a, mat, colour, steps, only=None):
    """The air round whatever is drawn in mat lights up, fainter with every pixel (only = where on the canvas)."""
    from lily_beams import over
    px = a.render()
    on = np.isin(a.mat, [mat])
    if only is not None:
        on &= only
    ys, xs = np.nonzero(on)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d = np.min(np.hypot(yy[..., None] - ys, xx[..., None] - xs), -1)
    rim = (d > 0) & (d < 1.5) & (px[..., 3] > 0) & (a.mat == "")                          # its own outline is light, not ink
    px[rim] = tuple(int(v * 0.8) for v in colour) + (255,)
    over(px, np.broadcast_to(np.array(colour, float), px.shape[:2] + (3,)), np.interp(d, range(1, len(steps) + 2), [*steps, 0]), px[..., 3] == 0)
    a.done = px


def staff_white(a):
    """Ivory all over: a slim leaf of woven ribs, open between them, that runs down into the shaft, and a cuff with two gilded lips below it."""
    c = a.h // 2
    roll(a, 34, 105, c, 1, "vivory")
    for s in (-1, 1):
        edge = [(1, 0), (5, 3), (10, 6), (14, 6), (20, 4), (27, 2), (35, 2)]
        P(a, both(c, s, edge + [(35, 0)]), "vivory", 1)
        L(a, both(c, s, edge), "vivory", 0 if s < 0 else 2)
        P(a, both(c, s, [(4, 0), (6, 2), (10, 5), (14, 5), (20, 2), (22, 0)]), "vivory", 3)                # open between the ribs
        P(a, both(c, s, [(31, 2), (32, 5), (34, 4), (37, 3), (40, 4), (42, 3), (45, 1), (36, 1)]), "vivory", 1 if s < 0 else 2)      # the cuff's lips
        L(a, both(c, s, [(32, 5), (34, 4), (37, 3), (40, 4), (42, 3), (45, 1)]), "vgilt", 0 if s < 0 else 1)
        a.put(34, c + s * 2, "vgilt", 1), a.put(35, c + s * 2, "vgilt", 2)
    for s in (1, -1):                                                                   # two ribs that wind round each other, and the edges
        edge = [(1, 0), (5, 3), (10, 6), (14, 6), (20, 4), (27, 2)]
        L(a, [(x, c + s * int(round(3.4 * math.sin((x - 3) / 9 * math.pi)))) for x in range(3, 23)], "vivory", 0 if s < 0 else 1)
        L(a, both(c, s, edge), "vivory", 0 if s < 0 else 2)


def staff_grey(a, air=1.0):
    """A gnarled root: the twisted shaft opens into a hand of knuckled stubs that holds a shining crystal."""
    c = 14
    path = [(20, 0), (34, 0.6), (48, -0.4), (62, 0.3), (80, -0.5), (94, 0.4), (105, 0)]
    for x in range(20, 106):
        y = c + int(round(np.interp(x, *zip(*path))))
        up = 3 if x < 23 else 2 if x < 29 or x in (43, 44, 58, 59, 85, 86) else 1
        down = 3 if x < 22 else 2 if x < 31 or x in (37, 38, 73, 74, 97) else 1
        for q in range(-up, down + 1):
            a.put(x, y + q, "vbark", 0 if q == -up else 2 if q == down else 1)
        if x > 24:                                                                      # the grain winds round it
            k = (x * 2) % 15
            if k < 4:
                a.put(x, y + k - 1 if k < 3 else y + 1, "vbark", 2 if k % 2 else 0)
    P(a, [(3, c - 1), (6, c - 6), (11, c - 7), (15, c - 3), (15, c + 2), (11, c + 4), (6, c + 3)], "vgem", 1)                       # the crystal
    P(a, [(6, c - 6), (11, c - 7), (10, c - 2), (6, c - 1)], "vgem", 0), L(a, [(10, c - 2), (15, c + 1)], "vgem", 0), L(a, [(7, c + 2), (11, c + 3), (14, c + 1)], "vgem", 2)
    twigs = [([(22, -2), (18, -6), (12, -9), (9, -9)], 3), ([(13, -9), (11, -12)], 2), ([(20, -4), (21, -9)], 2), ([(21, 2), (16, 5), (10, 7), (6, 6), (5, 4)], 3), ([(13, 7), (10, 10), (11, 12)], 2),
             ([(20, 4), (18, 9), (20, 12)], 3), ([(20, 0), (16, -1), (14, 0)], 3)]
    for pts, w in twigs:
        pts = [(x, c + y) for x, y in pts]
        L(a, pts, "vbark", 1, w)
        L(a, [(x, y - (w > 2)) for x, y in pts], "vbark", 0)
        if w > 2:
            L(a, [(x, y + 1) for x, y in pts], "vbark", 2)
    for x, y in ((9, -10), (20, 12), (5, 5), (19, 7), (15, 5), (16, -7)):                 # knuckles
        a.put(x, c + y, "vbark", 0), a.put(x + 1, c + y, "vbark", 2)
    shine(a, "vgem", (206, 232, 255), [v * air for v in (130, 80, 38)])


def staff_black(a):
    """A thin dark rod that swells into ridged edges, narrows, and splits into two long blades with a second point each; a glass ball sits in the cleft."""
    c = a.h // 2
    roll(a, 46, 107, c, 1, "vblack")
    for s in (-1, 1):
        P(a, both(c, s, [(1, 8), (9, 7), (17, 7), (21, 5), (25, 2), (28, 2), (32, 4), (36, 5), (38, 4), (47, 1), (47, 0), (17, 0), (14, 3), (8, 5), (4, 6)]), "vblack", 1 if s < 0 else 2)
        L(a, both(c, s, [(1, 8), (9, 7), (17, 7), (21, 5), (25, 2), (28, 2), (32, 4), (36, 5)]), "vblack", 0 if s < 0 else 1)
        L(a, both(c, s, [(4, 6), (10, 4)]), "vblack", 1)
        L(a, both(c, s, [(12, 5), (18, 4), (22, 2)]), "vblack", 2 if s < 0 else 0)
        L(a, both(c, s, [(29, 1), (34, 3), (44, 1)]), "vblack", 2 if s < 0 else 0)
    L(a, [(19, c), (46, c)], "vblack", 0)
    ball(a, 13, c, 3, "vglass")


def sky_staff(a, air=1.0):
    """A blue ball floats before the flared gold mouth of a turned neck; from the mouth two broad horns curl out and back, gold outside and blue within. A
    slim blue shaft with a gold foot and a dark point."""
    c, hx = a.h // 2, 29
    roll(a, 36, 98, c, 1, "vblue")
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    for s in (-1, 1):
        u, v = hx - xx, s * (yy - c) - 4.5                                              # (out from the neck is more v, toward the ball more u)
        r, t = np.hypot(u, v), np.degrees(np.arctan2(v, u))
        for y, x in zip(*np.nonzero((r < 9.6) & (r > 3.6) & (t > -28) & (t < 152))):
            q = r[y, x]
            a.put(x, y, "vblue" if q < 5.6 else "vgold", (1 if s < 0 else 2) if q < 5.6 else 2 if 6.9 < q < 7.7 else (0 if q > 8.6 else 1) if s < 0 else (2 if q > 8.6 else 1))
    turned(a, c, [(15, 3.4), (17, 2.4), (21, 1.6), (25, 3), (28, 4), (31, 3), (33, 2), (34, 3), (36, 2)], "vgold")
    L(a, [(15, c - 3), (15, c + 3)], "vgold", 0), L(a, [(33, c - 2), (33, c + 2)], "vgold", 2)
    a.put(27, c, "vfire", 1), a.put(26, c, "vfire", 1)
    turned(a, c, [(99, 2), (101, 3), (104, 2)], "vgold"), turned(a, c, [(105, 1), (109, 0)], "vblack")
    ball(a, 7, c, 5.6, "vsky"), L(a, [(8, c + 3), (10, c + 2)], "vsky", 0)
    shine(a, "vsky", (110, 200, 255), [v * air for v in (70, 30)])


def triangle_staff(a, air=1.0):
    """Three gold triangles, upside down, with light in the gap between them, standing on their point in a cradle whose arms roll up into scrolls; a gold
    collar with set stones, a dark blue shaft."""
    c = a.h // 2
    roll(a, 35, 101, c, 1, "vblue")
    turned(a, c, [(102, 2), (104, 3), (107, 1)], "vgold")
    P(a, [(2, c), (9, c - 4), (9, c + 4)], "vcyan", 1)
    for x, y in ((8, 0), (7, 0), (6, 0), (8, -2), (8, 2), (7, 1), (7, -1)):
        a.put(x, c + y, "vcyan", 0)
    for s in (-1, 1):                                                                   # the two at the far end
        P(a, both(c, s, [(1, 10), (1, 0), (2, 1), (9, 5)]), "vgold", 1), L(a, both(c, s, [(1, 10), (1, 1)]), "vgold", 0), L(a, both(c, s, [(1, 10), (9, 5)]), "vgold", 0 if s < 0 else 2)
        L(a, both(c, s, [(2, 1), (9, 5)]), "vgold", 2)
    P(a, [(10, c - 5), (10, c + 5), (19, c)], "vgold", 1), L(a, [(10, c - 5), (10, c + 5)], "vgold", 0), L(a, [(10, c - 5), (18, c)], "vgold", 0), L(a, [(10, c + 5), (18, c)], "vgold", 2)
    for s in (-1, 1):                                                                   # the cradle
        P(a, both(c, s, [(29, 0), (29, 3), (25, 6), (22, 10), (19, 8), (22, 4), (24, 1), (24, 0)]), "vgold", 1 if s < 0 else 2)
        L(a, both(c, s, [(19, 7), (22, 3), (24, 1)]), "vgold", 2 if s < 0 else 1)
        L(a, both(c, s, [(29, 3), (25, 6), (22, 10)]), "vgold", 0 if s < 0 else 2)
        ball(a, 19, c + s * 10, 3.6, "vgold", spark=False)
        for x, y in ((21, 10), (20, 11), (19, 11), (18, 10), (18, 9), (19, 8 + (s < 0))):          # rolled up
            a.put(x, c + s * y, "vgold", 3)
        a.put(19, c + s * 10, "vgold", 0)
    turned(a, c, [(28, 2), (29, 3), (34, 3), (35, 2)], "vgold")
    for y, t in ((-2, 0), (0, 1), (2, 1)):
        a.put(31, c + y, "vcyan", t), a.put(32, c + y, "vcyan", min(2, t + 1))
    L(a, [(30, c - 3), (30, c + 3)], "vgold", 2)


def puppet_rod(a):
    """Two carved fins stand out round a studded silver cup on a tapering stem; a smaller pair behind it, a dark blue belly and knob, a thin grey handle
    with a winged foot."""
    c = a.h // 2
    roll(a, 57, 80, c, 1, "vteal")
    turned(a, c, [(29, 1), (31, 1)], "vsilver")
    for s in (-1, 1):
        P(a, both(c, s, [(27, 5), (25, 9), (19, 12), (11, 13), (5, 13), (1, 11), (2, 9), (4, 9), (5, 7), (7, 8), (13, 7), (19, 6), (23, 3)]), "vteal", 1)
        L(a, both(c, s, [(27, 5), (25, 9), (19, 12), (11, 13), (5, 13), (1, 11)]), "vteal", 0 if s < 0 else 2)
        L(a, both(c, s, [(2, 9), (4, 9), (5, 7), (7, 8), (13, 7), (19, 6), (23, 3)]), "vteal", 2 if s < 0 else 0)
        L(a, both(c, s, [(6, 10), (14, 10), (19, 9), (22, 7)]), "vteal", 3)                      # the carving
        P(a, both(c, s, [(37, 3), (34, 6), (29, 8), (27, 8), (28, 6), (32, 4), (33, 2)]), "vteal", 1 if s < 0 else 2), L(a, both(c, s, [(37, 3), (34, 6), (29, 8)]), "vteal", 0 if s < 0 else 1)
    turned(a, c, [(7, 5), (14, 4), (15, 3), (22, 2.5), (28, 1.6)], "vsilver")
    L(a, [(7, c - 5), (7, c + 5)], "vsilver", 0), L(a, [(8, c - 4), (8, c + 4)], "vsilver", 2), L(a, [(14, c - 4), (14, c + 4)], "vsilver", 2)
    for y in (-3, -1, 1, 3):
        a.put(10, c + y, "vsilver", 3), a.put(12, c + y, "vsilver", 3)
    for x, y in ((17, 0), (18, -1), (19, 0), (20, 0), (21, 1), (21, -1), (22, 0), (23, 0)):
        a.put(x, c + y, "vteal", 2)
    turned(a, c, [(32, 3), (36, 4.4), (40, 4), (46, 2.4), (51, 2)], "vnavy")
    P(a, [(32, c - 2), (37, c - 1), (41, c), (37, c + 1), (32, c + 2)], "vteal", 1), L(a, [(32, c - 2), (37, c - 1), (41, c)], "vteal", 0)
    turned(a, c, [(52, 3), (54, 3.6), (56, 2)], "vnavy"), L(a, [(52, c - 3), (52, c + 3)], "vnavy", 0)
    for s in (-1, 1):
        P(a, both(c, s, [(79, 1), (78, 4), (76, 6), (80, 5), (83, 2), (83, 0)]), "vteal", 1 if s < 0 else 2)
    turned(a, c, [(80, 2), (83, 2), (86, 0)], "vnavy")


def fire_rod(a, air=1.0):
    """A great red ball, glowing, in a cream crown with square teeth and round red stones; a short purple grip with a white knob."""
    c = a.h // 2
    turned(a, c, [(34, 2), (37, 2), (38, 1), (62, 1)], "vpurple")
    for x in range(40, 62, 4):
        a.put(x, c, "vpurple", 2), a.put(x, c + 1, "vpurple", 3), a.put(x + 1, c - 1, "vpurple", 1)
    for s in (-1, 1):
        for box in ([(19, 7), (23, 7), (23, 10), (19, 10)], [(27, 7), (31, 6), (32, 9), (28, 10)], [(32, 3), (35, 3), (35, 6), (32, 6)]):        # the teeth
            P(a, both(c, s, box), "vcream", 1 if s < 0 else 2)
            L(a, both(c, s, box[2:] if s < 0 else box[2:]), "vcream", 0 if s < 0 else 2)
    turned(a, c, [(16, 6), (19, 7), (24, 8.4), (29, 7), (33, 4), (35, 3)], "vcream")
    for x, y in ((24, 0), (21, -5), (21, 5), (30, -3), (30, 3)):
        yy, xx = np.mgrid[0:a.h, 0:a.w]
        for v, h in zip(*np.nonzero(np.hypot(xx - x, yy - c - y) < 2.9)):
            a.put(h, v, "vcream", 2)
        ball(a, x, c + y, 1.9 if x < 30 else 1.3, "vfire", spark=False), a.put(x - 1, c + y - 1, "vgem", 0)
    ball(a, 11, c, 7.6, "vfire"), L(a, [(12, c + 5), (15, c + 3)], "vfire", 1), a.put(8, c - 2, "vfire", 0)
    ball(a, 65, c, 3, "vcream", spark=False)
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    shine(a, "vfire", (255, 74, 50), [v * air for v in (110, 62, 26)], xx < 19)


NEW = {"w_white_staff": (staff_white, (107, 15), (70, 7)), "w_grey_staff": (staff_grey, (107, 29), (70, 14)), "w_black_staff": (staff_black, (109, 19), (71, 9)),
       "w_sky_staff": (sky_staff, (111, 31), (70, 15)), "w_triangle_staff": (triangle_staff, (109, 31), (70, 15)), "w_puppet_rod": (puppet_rod, (88, 29), (66, 14)),
       "w_fire_rod": (fire_rod, (70, 27), (50, 13))}


# What glows: its material, the middle of it on the canvas, how far one swell of light reaches, how far its shine falls on what lies round it, and its
# colour when it is low and when it is full.
GLOWS = {"w_grey_staff": ("vgem", (9, 13), 26, 15, (126, 168, 214), (250, 254, 255)), "w_sky_staff": ("vsky", (7, 15), 24, 17, (18, 74, 176), (176, 244, 255)),
         "w_triangle_staff": ("vcyan", (7, 15), 22, 14, (14, 132, 152), (206, 255, 255)), "w_fire_rod": ("vfire", (10, 13), 34, 19, (150, 8, 14), (255, 132, 64))}


def glow_frame(id_, t):
    """It at moment t (0-1) of one slow swell of light that starts in the middle and runs outward; the air round it and what lies near it light up with it."""
    fn, size, _ = NEW[id_]
    mat, (mx, my), reach, fall_at, low, full = GLOWS[id_]
    beat = 0.5 + 0.5 * math.cos(t * math.tau - 0.6)
    a = lf.Art(*size)
    fn(a, 0.45 + 1.0 * beat)
    px = (a.done if getattr(a, "done", None) is not None else a.render()).copy()
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    d = np.hypot(xx - mx, yy - my)
    v = 0.5 + 0.5 * np.cos((t - d / reach) * math.tau)
    rgb, low, full = px[..., :3].astype(float), np.array(low, float), np.array(full, float)
    lamp = a.mat == mat
    near = (px[..., 3] > 250) & ~lamp
    rgb += (rgb[lamp].mean(0) * 0.5 + full * 0.5 - rgb) * (0.24 * beat * np.clip(1 - d / fall_at, 0, 1) * near)[..., None]
    lit = rgb + (low - rgb) * (0.4 * (1 - v))[..., None]                                    # (its own shading stays: a ball keeps its roundness)
    lit += (full - lit) * (0.72 * v * np.clip(1.05 - d / (fall_at * 0.62), 0.12, 1))[..., None]
    rgb[lamp] = lit[lamp]
    px[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return px


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    fn, size, grip = NEW[id_]
    return (id_, label, fn, size, grip, tilt)
