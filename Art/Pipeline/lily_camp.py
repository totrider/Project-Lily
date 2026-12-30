"""Her camp: the campfire she cooks at and the tree stump she cuts sushi on. Usage: python -I lily_camp.py <out_dir>
-> cook_fire_00..07.png (35 x 34, a loop), cook_flame_00..03.png (the flames alone: a spicy stew's breath), cook_stump_00.png
Both are drawn behind her and behind what she holds, so the flames may be taller than the pan is high.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from lily_pixels import MAT, Canvas, ell, grow, rgb
from lily_round import form, smooth

MAT.update({
    "c_bark": ("a98a68", "7b5f45", "563f2d", "2b1c13"),
    "c_cut": ("f3d9a4", "dfb878", "b98a50", "5e3e22"),
    "c_log": ("b07c4e", "82542f", "55331d", "28160a"),
    "c_char": ("6b4a3a", "46302a", "2e1f1e", "180f10"),
    "c_stone": ("b4b7bd", "8a8e98", "626673", "2c2f39"),
    "c_moss": ("9cc458", "6c9a3c", "47702c", "233c18"),
})
FLAME = [rgb(c) for c in ("d8401a", "f47a1c", "ffb52e", "ffe678", "fffbdc")]      # outside to core
W, H, FRAMES = 35, 34, 8


def dot(cv, mat, tone, *points):
    for x, y in points:
        cv.px[y, x] = (*rgb(MAT[mat][tone]), 255)


def tongue(x, foot, top, r, t, phase, lean):
    """One flame: a fat drop that narrows to a whipping tip."""
    h = foot - top
    sway = lambda up: math.sin(t * math.tau + phase - up * 3.2) * 2.6 * up ** 1.3 + lean * up
    return smooth([(x + sway(up), foot - h * up, r * k) for up, k in ((0, .8), (.2, 1), (.42, .8), (.65, .48), (.85, .22), (1, .05))], 10)


def flames(cv, t, foot=28, grown=1.0):
    yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
    beat = lambda p, a: a * math.sin(t * math.tau + p)
    tongues = [tongue(17, foot, foot - (25 + beat(0, 2)) * grown, 6.6, t, 0, 0.5), tongue(10.5, foot, foot - (15 + beat(2.2, 2.5)) * grown, 4.4, t, 2, -1.5),
               tongue(23.5, foot, foot - (17 + beat(4.1, 2.5)) * grown, 4.6, t, 4, 1.5)]
    heat = np.full(xx.shape, -9.0)                                          # how deep inside the fire each pixel is
    for k in tongues:
        for x, y, r in k:
            heat = np.maximum(heat, r - np.hypot(xx - x, (yy - y)))
    low = np.clip((yy - (foot - 20)) / 20, 0, 1)                            # hotter near the wood
    level = np.digitize(np.where(heat > 0, np.maximum(heat - (1 - low) * 1.9, .01), heat), [0, .7, 1.7, 3.3, 5.0]) - 1      # (cooling upward: the core ends in a point)
    for i, c in enumerate(FLAME):
        cv.px[level == i] = (*c, 255)
    # sparks that let go of the tips and rise
    for n, x0 in enumerate((8, 25, 14)):
        up = (t + n / 3) % 1
        y, x = int(foot - 15 - up * 13), int(round(x0 + math.sin(up * 5 + n) * 2))
        if up < 0.85 and y >= 0 and cv.px[y, x, 3] == 0:
            cv.px[y, x] = (*FLAME[2 if up < 0.4 else 1], 255)


def log(cv, a, b, r, mat="c_log", end=None):
    form(cv, [(*a, r), (*b, r)], mat)
    if end:
        x, y = end
        cv.paint(ell(x - 2, y - 2, x + 2, y + 2), "c_cut")
        dot(cv, "c_cut", 2, (x, y))


def stone(cv, x, y, rx, ry):
    cv.paint(ell(x - rx, y - ry, x + rx, y + ry), "c_stone")


def burn(cv, level):
    """Lays flame on (level per pixel, -1 = none). Where there is flame already the hotter one shows, so tongues melt together
    instead of each keeping its own red edge."""
    there = np.full(level.shape, -1)
    for i, c in enumerate(FLAME):
        there[(cv.px[..., :3] == c).all(-1) & (cv.px[..., 3] > 0)] = i
    for i, c in enumerate(FLAME):
        cv.px[(level == i) & (level > there)] = (*c, 255)


def paint_tongues(cv, tongues, foot, reach=20):
    """Flames over whatever is there: white hot at the root, red at the tips."""
    yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
    heat = np.full(xx.shape, -9.0)
    for k in tongues:
        for x, y, r in k:
            heat = np.maximum(heat, r - np.hypot(xx - x, yy - y))
    most = 1 + (np.clip((yy - (foot - reach)) / reach, 0, 1) * 4).astype(int)
    level = np.minimum(np.digitize(heat, [0, .8, 1.5, 2.3, 3.2]) - 1, most)
    burn(cv, level)


def burning_logs(cv, cx, foot, frame, tall=1.0):
    """The wood and the flames that come out of it: two crossed logs, charred and glowing where they burn, with flames rooted
    in the gaps between them and running along their upper sides. (cx, foot) = the middle of the pile, at the ground."""
    t = frame / FRAMES
    wood = Canvas()
    yy, xx = np.mgrid[0:wood.px.shape[0], 0:wood.px.shape[1]]
    for side in (1, -1):                                                     # the far log, then the near one
        one = Canvas()
        log(one, (cx + side * 11, foot), (cx - side * 6, foot - 4), 1.9, end=(cx + side * 12, foot))
        on = one.px[..., 3] > 0
        axis = foot - (11 - (xx - cx) * side) * 4 / 17                       # the log's middle line
        burnt = on & ((xx - cx) * side < 7 - (yy % 2))
        one.px[burnt] = (*rgb(MAT["c_char"][2]), 255)
        one.px[burnt & (yy < axis - .4)] = (*rgb(MAT["c_char"][0]), 255)
        seam = burnt & (np.abs(yy - axis - .6) <= .5) & ((xx + 1) % 5 > 0)    # one glowing crack along it, breathing
        glow = (xx // 2 + frame // 2 * side) % 4
        for tone in range(3):
            one.px[seam & (np.minimum(glow, 2) == tone)] = (*FLAME[tone + (1 if side < 0 else 0)], 255)
        wood.blit(one)
    # behind the near log, in front of the far one: the fire's root
    paint_tongues(cv, [tongue(cx + x, foot - 1, foot - 1 - h * tall, r, t, ph, lean) for x, h, r, ph, lean in ((-6, 9, 3.0, 1, -1), (0, 13, 3.6, 3, 0), (6, 10, 3.2, 5, 1))], foot)
    cv.blit(wood)
    # and over the wood: each springs from a gap or an end that burns
    beat = lambda p: .8 + .35 * math.sin(t * math.tau + p)
    paint_tongues(cv, [tongue(cx + x, foot + dy, foot + dy - h * tall * beat(ph), r, t, ph, lean)
                       for x, dy, h, r, ph, lean in ((-5, -3.5, 7, 1.7, 0.5, -.8), (.5, -.5, 11, 2.3, 2.6, 0), (6, -2.5, 7.5, 1.7, 4.4, .8))], foot, 13)


def fire(cv, frame):
    t = frame / FRAMES
    for x, y in ((8, 26), (14, 25), (20, 25), (26, 26)):                     # the far side of the ring
        stone(cv, x, y, 3, 2)
    log(cv, (17, 17), (24, 28), 1.6, "c_char")
    log(cv, (18, 17), (11, 28), 1.6, "c_char")
    flames(cv, t)
    burning_logs(cv, 17, 28, frame)
    for x, y, rx, ry in ((3, 29, 2, 2), (31, 29, 2, 2), (8, 31, 3, 2), (26, 31, 3, 2), (14, 31, 3, 2), (20, 31, 3, 2)):
        stone(cv, x, y, rx, ry)
    for x in (13, 14, 19, 20):                                               # firelight on the near stones
        cv.px[29, x] = (*FLAME[2], 255)


def breath(cv, frame):
    flames(cv, frame / 4, foot=24, grown=0.85)


SW, SH = 35, 29


def stump(cv):
    """An old oak stump: roots that grip the ground, furrowed bark, a sawn face with rings, seen a little from above."""
    yy, xx = np.mgrid[0:cv.px.shape[0], 0:cv.px.shape[1]]
    cx = 17
    down = np.clip((yy - 5) / 22, 0, 1)
    left = cx - (11.2 + 0.7 * np.sin(yy * 0.7) + 4.8 * down ** 4)
    right = cx + (11.2 + 0.7 * np.sin(yy * 0.6 + 2) + 4.8 * down ** 4)
    trunk = (yy >= 5) & (yy <= 27) & (xx >= left) & (xx <= right)
    # between the roots the ground shows
    toe = 24 + 3.4 * np.abs(np.sin((xx - cx) * 0.31 + 0.9)) ** 0.6
    trunk &= yy <= toe
    u = (xx - cx) / np.maximum(right - cx, 1)                                # round the trunk: furrows crowd toward the edges
    furrow = np.sin(np.arcsin(np.clip(u, -1, 1)) * 9.5 + 0.9 * np.sin(yy * 0.42 + u * 2) + 0.4)
    tone = np.where(furrow > 0.45, 0, np.where(furrow < -0.55, 2, 1))
    tone = np.where(u > 0.45, np.minimum(tone + 1, 2), tone)                 # the side away from the light
    tone = np.where((u < 0.45) & (u > 0.1) & (tone == 0), 1, tone)
    for i in range(3):
        cv.px[trunk & (tone == i)] = (*rgb(MAT["c_bark"][i]), 255)
    deep = trunk & (furrow < -0.93) & ((yy * 7 + xx * 3) % 11 > 2)
    cv.px[deep] = (*rgb(MAT["c_bark"][3]), 255)
    ring = grow(trunk) & ~trunk
    cv.px[ring] = (*rgb(MAT["c_bark"][3]), 255)
    # the sawn face, with the bark as a rim round it
    e = lambda rx, ry: ((xx - cx) / rx) ** 2 + ((yy - 5) / ry) ** 2
    cv.px[e(12.6, 4.9) <= 1] = (*rgb(MAT["c_bark"][3]), 255)
    cv.px[e(11.6, 4.3) <= 1] = (*rgb(MAT["c_bark"][0]), 255)
    face = e(10.6, 3.5) <= 1
    cv.px[face] = (*rgb(MAT["c_cut"][0]), 255)
    for rx, ry in ((8.6, 2.7), (4.6, 1.4)):                                  # year rings
        band = (e(rx, ry) <= 1) & (e(rx - 1.1, ry - 0.75) > 1)
        cv.px[band] = (*rgb(MAT["c_cut"][2 if rx > 6 else 1]), 255)
    dot(cv, "c_cut", 2, (17, 5), (18, 5), (24, 6), (25, 7), (23, 6))         # the heart, and a crack running out from it
    # the stub of a branch, moss, and a mushroom
    cv.paint(ell(8, 13, 12, 18), "c_bark")
    cv.paint(ell(9, 14, 11, 17), "c_cut", outline=False)
    dot(cv, "c_cut", 2, (10, 15), (10, 16))
    for i, pts in enumerate((((24, 10), (25, 10), (26, 11), (27, 11)), ((23, 11), (24, 11), (25, 11), (26, 12), (27, 13), (25, 12)), ((24, 12), (27, 12), (26, 13), (27, 14)))):
        dot(cv, "c_moss", i, *pts)
    for i, pts in enumerate((((4, 24), (5, 23), (6, 24)), ((3, 25), (4, 25), (5, 24), (5, 25), (7, 25)), ((3, 26), (6, 26), (4, 26)))):
        dot(cv, "c_moss", i, *pts)


def picture(draw, w, h, *args):
    cv = Canvas()
    draw(cv, *args)
    return Image.fromarray(np.ascontiguousarray(cv.px[:h, :w]), "RGBA")


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for f in range(FRAMES):
        picture(fire, W, H, f).save(os.path.join(out, f"cook_fire_{f:02d}.png"))
    for f in range(4):
        picture(breath, W, 26, f).save(os.path.join(out, f"cook_flame_{f:02d}.png"))
    picture(stump, SW, SH).save(os.path.join(out, "cook_stump_00.png"))
