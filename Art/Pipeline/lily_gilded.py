"""The gilded sword drawn again after the user's own picture (2026-12-31), measured on it turned level.

A blade folded along its middle, three long gold diamonds with silver between them; a silver chevron and two arms that bend twice for a guard;
a red grip with a gold gem set in it; a cut white stone for a pommel.

    python -I Art/Pipeline/lily_gilded.py <out.png>
"""
import functools
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_core_blades as cb
from lily_core_blades import Blade, around, rgb

cb.MATS.update({
    "gilt": ("fff2a8", "f2be3a", "b47a14", "4c2c06"), "gsilver": ("ffffff", "dfe4f0", "959cb2", "2e3448"),
    "gdark": ("8c93ae", "565d7c", "343a56", "161a2c"), "gred": ("ec5a70", "b41c3c", "741030", "2c0614"), "gstone": ("ffffff", "e6e0f4", "b4aacc", "3c3654"),
})
DIAMONDS = ((-0.5, 20.5, 30), (30, 40, 50.5), (50.5, 58.5, 70))                          # where each begins, is widest, and ends
FULL = 4.6                                                                              # half the blade's width


# the outer half of the guard's upper arm, pixel by pixel from x = 61, y = -17: L lit, b plain, s shaded
ARM = ("LLb............",
       "LLbs...........",
       ".LLbs..........",
       ".LLbs..........",
       "..LLbs......LL.",
       "..LLbs...LLLbbb",
       "...LLbsLLLbbbbs",
       "...LbbbbbbbsbbS",
       "....sssssss.sss")


@functools.lru_cache(None)
def made():
    b = Blade(95, 20, False, pad=4)
    yy, xx = np.mgrid[0:b.h, 0:b.w].astype(float)
    u, v = xx - b.pad, yy - b.c

    def tone(m, mat, k):
        b.paint(m, mat, k)

    # the blade: gold where a diamond is, silver between; its upper slope takes the light, the lower one is in shade, the fold runs down the middle
    edge = np.interp(u, (-0.6, 20.5, 58.5, 70), (0.3, FULL, FULL, 3.4))
    blade = (u > -0.6) & (u < 70) & (np.abs(v) < edge)
    gold = np.zeros(blade.shape, bool)
    for x0, x1, x2 in DIAMONDS:
        gold |= (np.abs(v) < np.interp(u, (x0, x1, x2), (0.3, FULL + 0.4, 0.3))) & (u >= x0) & (u <= x2)
    for m, mat in ((blade & gold, "gilt"), (blade & ~gold, "gsilver")):
        tone(m & (v <= 0), mat, 1), tone(m & (v > 0), mat, 2)
    for x0, x1, x2 in DIAMONDS:                                                         # the facet toward the point is the brighter one
        near = gold & blade & (u > x0 + 3) & (u < x1) & (v < 0)
        tone(near & (np.abs(v) > np.interp(u, (x0, x1), (0, FULL)) - 1.3), "gilt", 0)
    tone(blade & (v == 0) & gold, "gilt", 0), tone(blade & (v == 0) & ~gold, "gsilver", 0)
    tone(blade & ~gold & (v < 0) & ~np.roll(blade, 1, 0), "gsilver", 0)

    # the grip, the gem in it, the band, the stone
    b.shape([(71, -2.6), (83, -2), (83, 2), (71, 2.6)], "gred")
    gem = (np.abs(v) < np.interp(u, (73, 77.5, 82.5), (0.4, 2.5, 0.4))) & (u >= 73) & (u <= 82)
    tone(gem & (v <= 0), "gilt", 1), tone(gem & (v > 0), "gilt", 2), tone(gem & (v == 0), "gilt", 0), tone(gem & (v < 0) & (u < 78), "gilt", 0)
    b.shape([(82.6, -2.6), (84, -2.6), (84, 2.6), (82.6, 2.6)], "gdark")
    b.shape([(84, -2.4), (88, -3.8), (91.4, -2.6), (93.4, 0), (91.4, 2.6), (88, 3.8), (84, 2.4)], "gstone")
    for pts, k in (([(84, 0), (88, -4.4), (89, 0)], 1), ([(88, -4.6), (89, 0), (94, 0), (91.4, -2.8)], 0), ([(84, 0.6), (89, 0.6), (88, 4.6), (84, 2.6)], 2), ([(89, 0.6), (94, 0.6), (91.4, 2.8), (88.4, 4.4)], 1)):
        tone(b.mask(pts) & b.on, "gstone", k)                                          # its facets
    b.run([(88, -4), (89, 0), (88, 4)], "gstone", 0)

    # the guard: an arm goes out leaning back, turns forward at the elbow, and ends in a blade swept out
    for s in (-1, 1):
        q = lambda *pts: [(x, s * y) for x, y in pts]
        b.shape(q((69.4, 3), (72.8, 3.4), (74.6, 8.6), (73, 9.6), (71.4, 9.4)), "gdark")
        b.shape(q((68, 3.4), (70.8, 3.6), (71.6, 7.4), (69.4, 6)), "gred", cut=False)
        cells = [(61 + x, s * (17 - y), ch) for y, row in enumerate(ARM) for x, ch in enumerate(row) if ch != "."]
        m = np.zeros(b.on.shape, bool)
        for x, y, ch in cells:
            m[y + b.c, x + b.pad] = True
        under = around(m) & b.on
        b.px[under] = rgb(cb.MATS["gsilver"][3])
        for x, y, ch in cells:
            one = np.zeros(b.on.shape, bool)
            one[y + b.c, x + b.pad] = True
            tone(one, "gsilver", ("Lbs" if s < 0 else "sbL").index(ch.replace("S", "s")))
    v_ = [(70.6, 0), (67, -3), (66.6, -5.4), (69, -5), (70.4, -3.4), (73.6, 0), (70.4, 3.4), (69, 5), (66.6, 5.4), (67, 3)]
    b.shape(v_, "gsilver")
    b.run([(72.6, 0), (69.4, 3.6), (68, 5)], "gsilver", 2)
    b.fist = (78, 0)
    return b


def frame(n=0):
    b = made()
    out = np.zeros((b.h, b.w, 4))
    rim = around(b.on)
    out[rim, :3], out[rim, 3] = cb._line(b)[rim], 255
    out[b.on, :3], out[b.on, 3] = b.px[b.on], 255
    return out.astype(np.uint8)


def fist():
    return tuple(int(round(v)) for v in made().at(*made().fist))


def entry(id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    px = frame()

    def paint(a):
        a.done = px.copy()
    return (id_, label, paint, (px.shape[1], px.shape[0]), fist(), tilt)


if __name__ == "__main__":
    f = Image.fromarray(frame(), "RGBA")
    f = f.resize((f.width * 12, f.height * 12), 0)
    o = Image.new("RGBA", f.size, (60, 66, 84, 255))
    o.alpha_composite(f)
    o.convert("RGB").save(sys.argv[1])
