"""Helpers, colours and lists that the special weapons share; what was drawn here has been drawn again elsewhere (lily_beams, lily_gadgets, lily_legends,
lily_staves, lily_oddments)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_hook as lh
from lily_hook import Art, big, over
from lily_pixels import rgb

lh.MAT.update({
    "w2_hilt": ("eef2f6", "aab4c2", "68748a", "2c3446"),
    "w2_black": ("5a606e", "353a46", "22252e", "101218"),
    "w2_blade": ("ffffff", "dce6f0", "9aaabe", "3c485c"),
    "w2_exgold": ("fff6ae", "f5c832", "bf8614", "664006"),
    "w2_royal": ("7aa0ee", "3c62c0", "274290", "142250"),
    "w2_polered": ("f4705a", "d03a30", "9a2228", "54101a"),
    "w2_prism": ("c4f4e4", "5cc4ac", "2e8678", "123e40"),
    "w2_pan": ("c4cad6", "6c7382", "464c59", "1c1f26"),
})


def poly(a, pts, mat, tone=None):
    a.fill(a.mask("poly", pts), mat, tone)


def rect(a, box, mat, tone=None):
    a.fill(a.mask("rect", box), mat, tone)


def line(a, pts, mat, tone, width=1):
    a.fill(a.mask("line", pts, width), mat, tone)


def disc(a, x, y, r, mat, tone=None):
    a.fill(a.mask("ellipse", [x - r, y - r, x + r, y + r]), mat, tone)


def shaft(a, x0, x1, c, h, mat):
    """A level rod: lit along the top, shaded along the bottom."""
    rect(a, [x0, c - h, x1, c + h], mat, 1)
    line(a, [(x0, c - h), (x1, c - h)], mat, 0)
    line(a, [(x0, c + h), (x1, c + h)], mat, 2)


def wrapped(a, x0, x1, c, h, mat):
    shaft(a, x0, x1, c, h, mat)
    for x in range(x0 + 1, x1, 3):
        line(a, [(x, c - h), (x, c + h)], mat, 3)


# ---- beam blades: a white core inside its colour, no dark outline -----------------------------------------------------------------
BEAMS = {                      # name, gem, core, inner, edge
    "red": ("ruby", "fff2f0", "ff8a80", "e02834"),
    "green": ("emerald", "f2fff4", "8cf59a", "22b848"),
    "blue": ("sapphire", "f0f8ff", "8ac8ff", "2a72e8"),
    "yellow": ("topaz", "fffdee", "ffe878", "e8aa14"),
    "purple": ("amethyst", "faf0ff", "d8a0ff", "9038d8"),
}


lh.MAT["w2_kyber_off"] = ("c8d0da", "8a94a4", "5c6474", "2c3446")
for _n, (_g, core, inner, edge) in BEAMS.items():
    lh.MAT["w2_kyber_" + _n] = (core, inner, edge, edge)


def drawn(fn, w, h):
    def picture():
        a = Art(w, h)
        fn(a)
        return a.render()
    return picture


# ---- swords ------------------------------------------------------------------------------------------------------------------------
def bevel(a, profile, mat, ridge=True):
    """A level blade from its outline [(x, half width), ...], point first: lit above the midline, shaded below, so it reads
    as two ground faces of steel."""
    c = a.h // 2
    for (x0, h0), (x1, h1) in zip(profile, profile[1:]):
        for x in range(x0, x1 + 1):
            h = int(round(h0 + (h1 - h0) * (x - x0) / max(1, x1 - x0)))
            for d in range(-h, h + 1):
                a.put(x, c + d, mat, 1 if d < 0 else 2)
            a.put(x, c - h, mat, 0)
            if h >= 2 and ridge:
                a.put(x, c, mat, 0)


lh.MAT["w2_orb_blue"] = ("d8f4ff", "3c9cf0", "1c58b8", "0c2c6c")
lh.MAT["w2_orb_red"] = ("ffd0c0", "e8303c", "9c1428", "4c0814")
lh.MAT["w2_prism_v"] = ("b894e0", "7a50b0", "503078", "281440")


lh.MAT["w2_glowblade"] = ("ffffff", "a8ecff", "46b4f4", "2a86e0")


# ---- the rest ----------------------------------------------------------------------------------------------------------------------
lh.MAT["w2_beam_h"] = ("eafaff", "7ac4ff", "3a86f0", "2458d0")


# ---- the loud ones ----------------------------------------------------------------------------------------------------
lh.MAT.update({
    "w2_brass": ("fbf0c4", "d8c37a", "a08a48", "584820"),
    "w2_wire": ("b8c0cc", "7c8698", "545c6e", "262c3a"),
    "w2_jade": ("b0f0cc", "3f9e74", "23684c", "0e3626"),
    "w2_glowg": ("f0fff4", "7cffa0", "2ce060", "0e8a34"),
    "w2_stone": ("c4c6c4", "8e9290", "636866", "2e3232"),
    "w2_dark": ("b4b4bc", "66626c", "423e48", "17141b"),
    "w2_bolt": ("ffffff", "d8f0ff", "8ac4ff", "4a80d8"),
})


GREAT = {"w_sun_sword", "w_thunder_hammer"}
# what casts: the bolt's colour (the glow) and its heart
CASTERS = {"w_white_staff": ("fff2b0", "ffffff"), "w_grey_staff": ("8ac8ff", "eaf6ff"), "w_black_staff": ("8a30c8", "e0b0ff"),
           "w_sky_staff": ("3c8cff", "c8e8ff"), "w_triangle_staff": ("f0b818", "fff4b0"), "w_puppet_rod": ("e8e060", "fffef0"),
           "w_fire_rod": ("f0381c", "ffc040"), "w_metal_guitar": ("9a70ff", "f4ecff")}
