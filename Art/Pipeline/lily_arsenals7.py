"""Review sheet: the sci-fi weapon set in Lily's own colours (Design/weapon-sets.md): one of every type and two extras. Dark metal frames with cut
corners, plates of red scales, teal light in the seams, mustard warning stripes.
Same rules as lily_arsenals: points left, grip on the middle row, three pixels thick where she holds it, a cutting edge on the underside.
Usage: python -I lily_arsenals7.py <out_dir>  -> scifi.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import lily_arsenals as ar
import lily_hook as lh
from lily_arsenals import curve, path, shape
from lily_arsenals2 import relief, tube
from lily_weapons2 import disc, line, rect, shaft

lh.MAT.update({
    "sc_dark": ("8a93a6", "4e5566", "31364a", "12141e"),
    "sc_deep": ("4e5566", "31364a", "20243a", "12141e"),
    "sc_steel": ("f2f8fc", "b6c2d0", "7a879a", "1a202c"),
    "sc_red": ("ff8a66", "dd4630", "98262a", "3a0e14"),
    "sc_light": ("f0fffb", "5cecd8", "1fa09c", "0c3e46"),
    "sc_must": ("ffe07a", "e0ac34", "966a1c", "2e200c"),
    "sc_grip": ("6c6674", "403b48", "26222c", "100e14"),
    "sc_hot": ("fff8d0", "ffbe40", "f2682c", "5c1c12"),
    "sc_unlit": ("6f98a0", "3f5f68", "2b434c", "12222a"),                                  # its lights before she switches it on
    "sc_cold": ("a89a94", "76686a", "504448", "241c20"),
})


def scales(a, m, wide=6, mat="sc_red"):
    """Plates of scales over a shape: rounded ones hanging over each other in rows, a dark rim under each and a glint on it, like her own hide."""
    ys, xs = np.nonzero(m)
    if not len(ys):
        return
    y0, x0, half = ys.min(), xs.min(), wide // 2
    p = np.pad(m, 1)
    rim = [min(k, wide - 1 - k, 2) for k in range(wide)]                              # how far down each column of a scale reaches
    for y, x in zip(ys, xs):
        r, v = divmod(y - y0, 3)
        u = (x - x0 + half * (r % 2)) % wide
        tone = 2 if v == rim[u] else 0 if v == rim[u] - 2 or (v == 0 and u == half - 1) else 1
        if not p[y + 2, x + 1]:
            tone = 2
        a.put(x, y, mat, tone)


def hazard(a, m, step=3):
    """Mustard and black warning stripes, slanted."""
    for y, x in zip(*np.nonzero(m)):
        a.put(x, y, "sc_must" if ((x + y) // step) % 2 == 0 else "sc_deep", 1 if ((x + y) // step) % 2 == 0 else 2)


def plate(a, pts, mat="sc_dark"):
    m = shape(a, pts)
    relief(a, m, mat)
    return m


def seam(a, pts, wide=False):
    """A line of light: white in the middle, teal round it when it is wide."""
    if wide:
        path(a, pts, "sc_light", 1, 3)
        path(a, pts, "sc_light", 0, 1)
    else:
        path(a, pts, "sc_light", 1)


def grip(a, x0, x1, c):
    """Black rubber with ribs, three pixels thick."""
    shaft(a, x0, x1, c, 1, "sc_grip")
    for x in range(x0 + 2, x1, 3):
        line(a, [(x, c - 1), (x, c + 1)], "sc_grip", 3)


def butt(a, x, c, h=2):
    """The end of a grip: a cut-cornered cap with a small light in it."""
    plate(a, [(x, c - h), (x + 3, c - h), (x + 5, c - h + 2), (x + 5, c + h - 2), (x + 3, c + h), (x, c + h)])
    a.put(x + 2, c, "sc_light", 0), a.put(x + 3, c, "sc_light", 1)


def band(a, x0, x1, c, h, mat="sc_must"):
    rect(a, [x0, c - h, x1, c + h], mat, 1), line(a, [(x0, c - h), (x1, c - h)], mat, 0), line(a, [(x0, c + h), (x1, c + h)], mat, 2)


def bolt(a, x, y):
    a.put(x, y, "sc_steel", 0), a.put(x + 1, y + 1, "sc_deep", 3)


def keen(a, pts, depth=2, mat="sc_steel"):
    """A ground edge along a line, drawn upward from it."""
    for d in range(depth):
        path(a, [(x, y - d) for x, y in pts], mat, 0 if d < depth - 1 or depth == 1 else 1)


def core(a, x, y, r, ring="sc_dark"):
    """A round reactor window."""
    disc(a, x, y, r + 2, ring, 2), disc(a, x, y, r + 1.4, ring, 0), disc(a, x, y, r + 0.6, "sc_deep", 3)
    disc(a, x, y, r, "sc_light", 2), disc(a, x, y, r * 0.75, "sc_light", 1), disc(a, x - r * 0.2, y - r * 0.2, r * 0.4, "sc_light", 0)


# ---- one hand ------------------------------------------------------------------------------------------------------------------------
def s_claw(a):
    """The folding claw: it folds into its own handle with a click she likes far too much. A claw just like hers, only sharper."""
    c = a.h // 2
    back = curve((30, c - 4), (14, c - 9), (2, c + 1), 20)
    belly = curve((2, c + 1), (13, c - 2), (30, c + 4), 20)
    m = shape(a, back + belly)
    relief(a, m, "sc_steel")
    keen(a, belly, 2)
    m2 = shape(a, curve((30, c - 4), (20, c - 7), (13, c - 5), 10) + [(20, c - 3), (30, c - 1)])
    scales(a, m2)
    plate(a, [(27, c - 5), (35, c - 5), (39, c - 2), (39, c + 2), (36, c + 5), (29, c + 5), (26, c + 1)])
    core(a, 32, c, 2)
    grip(a, 40, 51, c)
    seam(a, [(41, c + 2), (41, c + 2)])
    ring = a.mask("ellipse", [51, c - 4, 59, c + 4]) & ~a.mask("ellipse", [53, c - 2, 57, c + 2])      # a ring for a finger
    relief(a, ring, "sc_dark")
    a.put(55, c - 4, "sc_must", 0), a.put(56, c - 4, "sc_must", 1)


def s_sword(a):
    """The plated sword: red scales along its back, a seam of light, steel below. It hums a little out of tune."""
    c = a.h // 2
    m = shape(a, [(1, c + 3), (9, c - 5), (50, c - 5), (52, c - 2), (52, c + 5), (12, c + 5)])
    relief(a, m, "sc_steel")
    scales(a, shape(a, [(10, c - 5), (22, c - 5), (50, c - 5), (50, c - 1), (15, c - 1), (8, c - 3)]))
    path(a, [(9, c - 5), (50, c - 5)], "sc_red", 0)
    path(a, [(7, c), (50, c)], "sc_deep", 3), path(a, [(6, c + 1), (50, c + 1)], "sc_light", 1)
    for x in range(10, 48, 9):
        path(a, [(x, c + 1), (x + 4, c + 1)], "sc_light", 0)
    keen(a, [(2, c + 3), (12, c + 5), (50, c + 5)], 2)
    plate(a, [(49, c - 6), (54, c - 10), (58, c - 10), (60, c - 6), (60, c + 6), (58, c + 9), (55, c + 9), (50, c + 6)])
    rect(a, [53, c - 7, 56, c + 6], "sc_deep", 2), hazard(a, a.mask("rect", [53, c - 6, 56, c - 3]), 2)
    rect(a, [53, c - 1, 57, c + 2], "sc_light", 1), rect(a, [54, c - 1, 56, c], "sc_light", 0)
    bolt(a, 54, c + 5)
    grip(a, 61, 72, c), butt(a, 73, c)


def s_axe(a):
    """The hinge axe: it folds flat for the pocket, and its edge is hot enough for toast."""
    c = a.h // 2
    shaft(a, 8, 45, c, 1, "sc_steel")
    head = shape(a, [(9, c + 3), (15, c + 2), (28, c + 2), (31, c + 6), (29, c + 11), (36, c + 19), (29, c + 23), (17, c + 24), (6, c + 19), (3, c + 14), (9, c + 10)])
    relief(a, head, "sc_dark")
    scales(a, shape(a, [(13, c + 7), (25, c + 7), (26, c + 12), (30, c + 17), (20, c + 19), (9, c + 15)]))
    hot = [(3, c + 14), (6, c + 19), (17, c + 24), (29, c + 23), (36, c + 19)]
    for d, t in ((-2, 2), (-1, 1), (0, 0)):
        path(a, [(x, y + d) for x, y in hot], "sc_hot", t)
    plate(a, [(8, c - 4), (13, c - 6), (30, c - 6), (34, c - 3), (34, c + 3), (30, c + 5), (12, c + 5), (8, c + 3)])
    disc(a, 14, c, 3, "sc_steel", 1), disc(a, 14, c, 1.6, "sc_deep", 2), a.put(13, c - 2, "sc_steel", 0)              # the hinge
    seam(a, [(20, c), (30, c)], True)
    plate(a, [(12, c - 6), (16, c - 11), (28, c - 11), (26, c - 6)])                                       # what drives it back
    hazard(a, shape(a, [(16, c - 9), (25, c - 9), (24, c - 7), (15, c - 7)]), 2)
    band(a, 40, 41, c, 2), band(a, 45, 46, c, 2), grip(a, 47, 62, c), butt(a, 63, c)


def s_baton(a):
    """The shock baton: three rings of coil and a fork of sparks at the end. For static hair, mostly other people's."""
    c = a.h // 2
    shaft(a, 12, 44, c, 3, "sc_dark")
    for x in (15, 22, 29):
        rect(a, [x, c - 6, x + 3, c + 6], "sc_steel", 1), line(a, [(x, c - 6), (x + 3, c - 6)], "sc_steel", 0), line(a, [(x, c + 6), (x + 3, c + 6)], "sc_steel", 2)
        rect(a, [x + 1, c - 5, x + 2, c + 5], "sc_light", 1), line(a, [(x + 1, c - 4), (x + 1, c + 1)], "sc_light", 0)
    scales(a, a.mask("rect", [34, c - 4, 43, c + 4]))
    for s in (-1, 1):                                                               # the prongs
        plate(a, [(13, c + s * 2), (13, c + s * 6), (9, c + s * 7), (3, c + s * 5), (3, c + s * 4), (9, c + s * 4), (11, c + s * 2)], "sc_steel")
    path(a, [(4, c - 4), (7, c - 2), (4, c), (7, c + 2), (4, c + 4)], "sc_light", 0)
    path(a, [(5, c - 4), (8, c - 2), (5, c), (8, c + 2), (5, c + 4)], "sc_light", 1)
    hazard(a, a.mask("rect", [44, c - 2, 48, c + 2]), 2)
    plate(a, [(49, c - 4), (51, c - 4), (51, c + 4), (49, c + 4)], "sc_dark")
    grip(a, 52, 65, c), butt(a, 66, c)


def s_pointer(a):
    """The laser pointer: a pointer for the pointer. It has one button and she has never once let go of it."""
    c = a.h // 2
    shaft(a, 12, 44, c, 1, "sc_dark")
    plate(a, [(9, c - 3), (18, c - 3), (20, c - 2), (20, c + 2), (18, c + 3), (9, c + 3)], "sc_steel")
    scales(a, a.mask("rect", [21, c - 2, 29, c + 2]))
    line(a, [(11, c - 3), (11, c + 3)], "sc_deep", 2), line(a, [(14, c - 3), (14, c + 3)], "sc_deep", 2)
    disc(a, 7, c, 2.4, "sc_light", 1), disc(a, 6, c, 1.2, "sc_light", 0)                                        # the lens
    for x, y in ((3, c), (2, c), (1, c)):
        a.put(x, y, "sc_light", 0)
    for s in (-1, 1):
        path(a, [(5, c + s * 4), (3, c + s * 5)], "sc_light", 1)
    path(a, [(30, c - 2), (36, c - 2)], "sc_steel", 0), path(a, [(30, c - 3), (30, c - 2)], "sc_steel", 1)              # its pocket clip
    a.put(36, c - 2, "sc_steel", 2)
    rect(a, [24, c - 4, 27, c - 3], "sc_must", 1), line(a, [(24, c - 4), (26, c - 4)], "sc_must", 0)                 # THE button
    for x in range(33, 44, 3):
        a.put(x, c + 1, "sc_light", 2)
    band(a, 45, 46, c, 1), plate(a, [(47, c - 1), (49, c - 1), (49, c + 1), (47, c + 1)])


def s_shield(a):
    """The light shield: a bracer that throws up six-sided panes of light, each one with its own hum."""
    w, h, cx, cy = a.w - 1, a.h - 1, a.w // 2, a.h // 2
    m = shape(a, [(cx, 1), (w - 4, 12), (w - 1, 24), (w - 1, h - 24), (w - 4, h - 12), (cx, h - 1), (4, h - 12), (1, h - 24), (1, 24), (4, 12)])
    a.fill(m, "sc_light", 2)
    R = 7.0                                                                    # hexagons, point up
    centres = [(cx + (q + (r % 2) / 2) * R * 1.7, cy + r * R * 1.5) for r in range(-5, 6) for q in range(-4, 5)]
    for y, x in zip(*np.nonzero(m)):
        near = sorted((math.hypot(x - px, y - py), k) for k, (px, py) in enumerate(centres))
        gap, k = near[1][0] - near[0][0], near[0][1]
        px, py = centres[k]
        if gap < 1.3:
            a.put(x, y, "sc_light", 1)
        elif (x - px) + (y - py) < -5.5:
            a.put(x, y, "sc_light", 0)
        else:
            a.put(x, y, "sc_light", 2)
    for y, x in zip(*np.nonzero(m & ~ar.shrunk(m, 2))):
        a.put(x, y, "sc_light", 1)
    for y, x in zip(*np.nonzero(m & ~ar.shrunk(m, 1))):
        a.put(x, y, "sc_light", 0)
    for s in (-1, 1):                                                               # the arms that hold the light up
        plate(a, [(cx - 2, cy + s * 6), (cx + 2, cy + s * 6), (cx + 1, cy + s * 20), (cx, cy + s * 23), (cx - 1, cy + s * 20)])
        plate(a, [(cx + s * 6, cy - 2), (cx + s * 6, cy + 2), (cx + s * 14, cy + 1), (cx + s * 16, cy), (cx + s * 14, cy - 1)])
        bolt(a, cx, cy + s * 16)
    hub = shape(a, [(cx - 5, cy - 9), (cx + 5, cy - 9), (cx + 9, cy - 4), (cx + 9, cy + 4), (cx + 5, cy + 9), (cx - 5, cy + 9), (cx - 9, cy + 4), (cx - 9, cy - 4)])
    relief(a, hub, "sc_dark")
    scales(a, ar.shrunk(hub, 2))
    core(a, cx, cy, 3)
    hazard(a, a.mask("rect", [cx - 4, cy + 7, cx + 4, cy + 8]), 2)


def s_drone(a):
    """The drone on a lead: the handle, with an aerial. What is at the end of the cable has opinions (DRONE)."""
    c = a.h // 2
    shaft(a, 8, 27, c, 2, "sc_dark")
    plate(a, [(3, c - 3), (9, c - 4), (13, c - 4), (13, c + 4), (8, c + 4), (3, c + 2)], "sc_dark")
    disc(a, 7, c, 2, "sc_steel", 1), a.put(6, c - 1, "sc_steel", 0), a.put(7, c, "sc_deep", 3)
    scales(a, a.mask("rect", [15, c - 3, 24, c + 3]))
    path(a, [(20, c - 4), (16, c - 10)], "sc_steel", 1), disc(a, 16, c - 11, 1.2, "sc_must", 1), a.put(15, c - 12, "sc_must", 0)       # the aerial
    hazard(a, a.mask("rect", [26, c - 2, 29, c + 2]), 2)
    grip(a, 30, 43, c), butt(a, 44, c)


# ---- two hands -----------------------------------------------------------------------------------------------------------------------
def s_long(a, lit=True):
    """The hot-point sword: a long straight blade whose last third is nothing but light. Switched off, that third is not there at all."""
    c = a.h // 2
    relief(a, shape(a, [(26, c - 4), (80, c - 5), (80, c + 5), (26, c + 4)]), "sc_steel")
    if lit:
        tip = shape(a, [(1, c), (10, c - 3), (30, c - 4), (34, c), (30, c + 4), (10, c + 3)])
        a.fill(tip, "sc_light", 1), a.fill(ar.shrunk(tip, 1), "sc_light", 0)
    path(a, [(30, c - 4), (34, c), (30, c + 4)], "sc_light", 2), path(a, [(31, c - 4), (35, c), (31, c + 4)], "sc_deep", 3)
    rect(a, [38, c - 1, 78, c + 1], "sc_deep", 2)
    seam(a, [(36, c), (56, c)]), path(a, [(37, c), (46, c)], "sc_light", 0)
    scales(a, a.mask("rect", [58, c - 3, 77, c + 2]))
    keen(a, [(31, c + 4), (78, c + 5)], 2)
    for s in (-1, 1):                                                              # the guard: two fins folded forward
        plate(a, [(79, c + 3 * s), (84, c + 3 * s), (86, c + 8 * s), (84, c + 14 * s), (76, c + 17 * s), (80, c + 12 * s), (79, c + 8 * s)])
        seam(a, [(82, c + 6 * s), (82, c + 12 * s)])
    plate(a, [(77, c - 5), (80, c - 7), (86, c - 7), (89, c - 3), (89, c + 3), (86, c + 7), (80, c + 7), (77, c + 5)])
    core(a, 83, c, 2.6)
    grip(a, 90, 113, c), band(a, 101, 102, c, 1), butt(a, 114, c, 3)


def s_lance(a):
    """The folding lance: four joints, one point, and it never opens on the first try."""
    c = a.h // 2
    shaft(a, 42, 122, c, 1, "sc_dark")
    top, low = [(1, c), (16, c - 5), (36, c - 6), (44, c - 3)], [(1, c), (16, c + 5), (36, c + 6), (44, c + 3)]
    relief(a, shape(a, top + low[::-1]), "sc_steel")
    keen(a, low[:3], 2)
    scales(a, shape(a, [(20, c - 4), (36, c - 5), (42, c - 3), (42, c - 2), (20, c - 2)]))
    path(a, [(6, c), (42, c)], "sc_deep", 3), seam(a, [(8, c), (30, c)]), path(a, [(8, c), (18, c)], "sc_light", 0)
    for s in (-1, 1):                                                              # the fins, standing off
        plate(a, [(38, c + 6 * s), (48, c + 9 * s), (56, c + 5 * s), (52, c + 3 * s), (44, c + 4 * s)])
        path(a, [(43, c + 6 * s), (50, c + 6 * s)], "sc_must", 1)
    plate(a, [(42, c - 3), (58, c - 3), (60, c - 1), (60, c + 1), (58, c + 3), (42, c + 3)])
    core(a, 49, c, 1.6)
    for x in (66, 104):                                                            # the joints
        plate(a, [(x - 3, c - 3), (x + 3, c - 3), (x + 4, c), (x + 3, c + 3), (x - 3, c + 3), (x - 4, c)], "sc_steel")
        disc(a, x, c, 1.4, "sc_deep", 2), a.put(x, c, "sc_light", 0)
    band(a, 71, 72, c, 2), grip(a, 73, 94, c), band(a, 95, 96, c, 2)
    hazard(a, a.mask("rect", [110, c - 1, 116, c + 1]), 2)
    plate(a, [(120, c - 3), (124, c - 2), (128, c), (124, c + 2), (120, c + 3)], "sc_steel")


def s_staff(a):
    """The orbit staff: nothing holds the core up. She has checked with a stick, a sock and her tongue."""
    c = a.h // 2
    cx, cy, R = 23, c, 17
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    r, t = np.hypot(xx - cx, yy - cy), np.degrees(np.arctan2(cy - yy, xx - cx)) % 360
    ring = (r <= R) & (r >= R - 4) & ~(np.abs(t - 180) < 26) & ~(np.abs(t - 90) < 7) & ~(np.abs(t - 270) < 7)
    relief(a, ring, "sc_dark")
    for y, x in zip(*np.nonzero((np.abs(r - (R - 3.4)) < 0.6) & ring)):
        a.put(x, y, "sc_light", 1)
    scales(a, (r <= R - 0.5) & (r >= R - 3) & (((t > 25) & (t < 70)) | ((t > 290) & (t < 335))))
    for s in (-1, 1):                                                              # the ends of the ring, like open claws
        plate(a, [(cx - 14, cy + 6 * s), (cx - 18, cy + 9 * s), (cx - 21, cy + 4 * s), (cx - 17, cy + 5 * s)], "sc_steel")
    disc(a, cx, cy, 6, "sc_light", 2), disc(a, cx, cy, 5, "sc_light", 1), disc(a, cx - 1, cy - 1, 2.8, "sc_light", 0)
    for ang, rr, mat in ((140, 10.5, "sc_must"), (318, 10.5, "sc_red")):                     # its two moons
        x, y = cx + rr * math.cos(math.radians(ang)), cy - rr * math.sin(math.radians(ang))
        disc(a, x, y, 1.5, mat, 1), a.put(round(x) - 1, round(y) - 1, mat, 0)
    for k in range(0, 60, 1):                                                       # the path of one of them
        q = math.radians(150 + k)
        if k % 5 < 3:
            a.put(round(cx + 10.5 * math.cos(q)), round(cy - 10.5 * math.sin(q)), "sc_light", 1)
    plate(a, [(38, c - 4), (46, c - 6), (52, c - 3), (52, c + 3), (46, c + 6), (38, c + 4)])
    rect(a, [44, c - 1, 49, c + 1], "sc_light", 1), rect(a, [45, c - 1, 48, c - 1], "sc_light", 0)
    shaft(a, 52, 116, c, 1, "sc_dark")
    hazard(a, a.mask("rect", [55, c - 1, 60, c + 1]), 2)
    band(a, 67, 68, c, 2, "sc_steel"), grip(a, 69, 90, c), band(a, 91, 92, c, 2, "sc_steel")
    seam(a, [(96, c), (108, c)])
    plate(a, [(112, c - 3), (117, c - 3), (120, c), (117, c + 3), (112, c + 3)], "sc_steel"), a.put(115, c, "sc_light", 0)


# ---- great ---------------------------------------------------------------------------------------------------------------------------
def s_cleaver(a):
    """The vented cleaver: so much engine in it that it needs windows. The button marked DO NOT is the good one."""
    c = a.h // 2
    body = [(4, c - 9), (10, c - 14), (92, c - 11), (100, c - 6), (100, c + 6), (94, c + 9), (70, c + 13), (24, c + 14), (8, c + 8), (1, c + 1)]
    m = shape(a, body)
    relief(a, m, "sc_dark")
    steel = [(1, c + 1), (8, c + 8), (24, c + 14), (70, c + 13), (94, c + 9), (94, c + 5), (70, c + 7), (26, c + 8), (12, c + 3), (5, c - 5)]
    relief(a, shape(a, steel), "sc_steel")
    keen(a, [(1, c + 1), (8, c + 8), (24, c + 14), (70, c + 13), (93, c + 9)], 3)
    path(a, [(5, c - 5), (12, c + 3), (26, c + 8), (70, c + 7), (94, c + 5)], "sc_deep", 3)
    path(a, [(6, c - 6), (13, c + 2), (27, c + 7), (70, c + 6), (93, c + 4)], "sc_light", 1)
    path(a, [(28, c + 7), (60, c + 6)], "sc_light", 0)
    scales(a, shape(a, [(12, c - 12), (62, c - 11), (58, c + 2), (28, c + 4), (16, c - 1), (9, c - 8)]) & ar.shrunk(m, 2), 8)
    for k in range(5):                                                              # the vents: slanted slots right through it
        x = 64 + k * 4
        slot = shape(a, [(x + 2, c - 8), (x + 3, c - 8), (x, c + 1), (x - 1, c + 1)])
        a.fill(slot, "sc_deep", 3)
        path(a, [(x + 3, c - 7), (x, c + 1)], "sc_hot", 2 if k % 2 else 1)
    for x in (22, 34, 46):                                                           # fins on the back
        plate(a, [(x, c - 13), (x + 3, c - 17), (x + 9, c - 17), (x + 9, c - 12)], "sc_steel")
    hazard(a, shape(a, [(86, c - 8), (92, c - 8), (95, c - 5), (95, c + 1), (86, c + 1)]), 3)
    plate(a, [(96, c - 9), (102, c - 9), (107, c - 4), (107, c + 4), (102, c + 9), (96, c + 9)])
    core(a, 101, c, 3.4)
    grip(a, 108, 137, c), band(a, 122, 123, c, 2), butt(a, 138, c, 3)


def s_thruster(a, burn=None):
    """The thruster hammer: a block in front and a rocket behind it. It is always ready to leave. Remove the tag first (TAG).
    burn = how long the flame of each of its three nozzles is (thruster_burns); at rest there is only a glow in them."""
    c = a.h // 2
    shaft(a, 14, 64, c, 1, "sc_steel")
    face = [(5, c + 21), (37, c + 21), (39, c + 24), (39, c + 29), (36, c + 31), (6, c + 31), (3, c + 29), (3, c + 24)]
    neck = [(9, c - 14), (33, c - 14), (35, c - 10), (32, c + 20), (10, c + 20), (7, c - 10)]
    m = shape(a, neck)
    relief(a, m, "sc_dark")
    relief(a, shape(a, face), "sc_steel")
    hazard(a, a.mask("rect", [6, c + 25, 36, c + 27]), 3)
    line(a, [(6, c + 24), (36, c + 24)], "sc_steel", 2), line(a, [(4, c + 30), (37, c + 30)], "sc_steel", 0)
    scales(a, shape(a, [(12, c + 8), (30, c + 8), (29, c + 18), (13, c + 18)]))
    scales(a, shape(a, [(11, c - 12), (31, c - 12), (31, c - 8), (11, c - 8)]))
    for s in (-1, 1):                                                              # pistons down both sides
        x = 21 + 16 * s
        shaft(a, x - 1, x + 1, c + 5, 14, "sc_steel"), band(a, x - 2, x + 2, c - 4, 1)
    core(a, 21, c - 1, 4.4)
    for i, x in enumerate((13, 21, 29)):                                            # three nozzles
        plate(a, [(x - 2, c - 14), (x + 2, c - 14), (x + 3, c - 19), (x - 3, c - 19)], "sc_steel")
        path(a, [(x - 1, c - 19), (x + 1, c - 19)], "sc_hot", 2), a.put(x, c - 19, "sc_hot", 1)
        n = burn[i] if burn else 0
        if not n:
            continue
        a.fill(shape(a, [(x - 2, c - 20), (x + 2, c - 20), (x + 1, c - 20 - n * 0.6), (x, c - 20 - n), (x - 1, c - 20 - n * 0.6)]), "sc_hot", 2)
        a.fill(shape(a, [(x - 1, c - 20), (x + 1, c - 20), (x, c - 20 - n + 3)]), "sc_hot", 1), a.put(x, c - 20, "sc_hot", 0), a.put(x, c - 21, "sc_hot", 0)
    plate(a, [(36, c - 3), (46, c - 3), (49, c), (46, c + 3), (36, c + 3)]), seam(a, [(39, c), (45, c)])
    band(a, 62, 63, c, 2), grip(a, 64, 104, c), band(a, 84, 85, c, 2), butt(a, 105, c, 3)


def s_crescent(a, lit=True):
    """The crescent (extra): a half moon of light on a long pole. The moon is not attached to anything and nobody will tell her why.
    Switched off there is no moon."""
    c = a.h // 2
    shaft(a, 6, 62, c, 1, "sc_dark")
    cx = 24
    outer = curve((1, c + 15), (cx, c + 48), (47, c + 15), 30)
    inner = curve((47, c + 15), (cx, c + 38), (1, c + 15), 30)
    m = shape(a, outer + inner)
    if lit:
        a.fill(m, "sc_light", 1), a.fill(ar.shrunk(m, 1), "sc_light", 0)
        path(a, inner, "sc_light", 2)
    frame = shape(a, curve((6, c + 10), (cx, c + 27), (42, c + 10), 24) + [(36, c + 10), (31, c + 5), (31, c + 2), (17, c + 2), (17, c + 5), (12, c + 10)])
    relief(a, frame, "sc_dark")
    scales(a, shape(a, curve((12, c + 11), (cx, c + 21), (36, c + 11), 20) + [(31, c + 11), (28, c + 8), (20, c + 8), (17, c + 11)]))
    plate(a, [(12, c - 5), (16, c - 8), (33, c - 8), (37, c - 4), (37, c + 4), (33, c + 6), (15, c + 6), (12, c + 3)])
    core(a, 24, c - 1, 3)
    plate(a, [(15, c - 8), (19, c - 15), (33, c - 15), (30, c - 8)]), hazard(a, shape(a, [(20, c - 13), (30, c - 13), (29, c - 10), (19, c - 10)]), 3)
    plate(a, [(2, c - 2), (7, c - 3), (7, c + 3), (2, c + 2)], "sc_steel"), a.put(4, c, "sc_light", 0)
    plate(a, [(40, c - 3), (50, c - 3), (52, c), (50, c + 3), (40, c + 3)], "sc_steel"), seam(a, [(43, c), (48, c)])
    band(a, 62, 63, c, 2), grip(a, 64, 104, c), band(a, 84, 85, c, 2), butt(a, 105, c, 3)


# ---- switched off, and burning --------------------------------------------------------------------------------------------------------------
def off(fn, *args):
    """The same thing before she switches it on: no light in it, nothing hot (what is only light is not there: s_long, s_crescent)."""
    def draw(a):
        fn(a, *args)
        for lit, dark in (("sc_light", "sc_unlit"), ("sc_hot", "sc_cold")):
            a.mat[a.mat == lit] = dark
    return draw


# the thruster hammer's flames: a row while she swings it, a row as they die down, a picture per flicker (how long each nozzle's flame is)
BURNS = [[(10, 14, 8), (7, 12, 11), (11, 14, 10), (8, 11, 7)], [(4, 6, 3), (3, 5, 5), (5, 3, 4), (3, 4, 2)]]
BURN_FPS = 16


# ---- the shield on her arm (as lily_sets.held_tall) --------------------------------------------------------------------------------------
def held_light(a):
    """The light shield from the side: the panes foreshortened, a bright rim toward her. Returns where one can see through it."""
    W, h, cx, cy = 20, a.h - 1, 10, a.h // 2
    m = shape(a, [(cx, 1), (W - 2, 12), (W, 23), (W, h - 23), (W - 2, h - 12), (cx, h - 1), (3, h - 12), (1, h - 23), (1, 23), (3, 12)])
    for d in (2, 1):                                                                # it has next to no thickness: a second rim behind the first
        side = np.zeros_like(m)
        side[:, d:] = m[:, :-d]
        a.fill(side & ~m, "sc_light", 2 if d == 2 else 1)
    R, k = 7.0, 0.44
    centres = [(cx + (q + (r % 2) / 2) * R * 1.7, cy + r * R * 1.5) for r in range(-5, 6) for q in range(-4, 5)]
    glass = np.zeros_like(m)
    for y, x in zip(*np.nonzero(m)):
        u = cx + (x - cx) / k
        near = sorted((math.hypot(u - px, y - py), i) for i, (px, py) in enumerate(centres))
        px, py = centres[near[0][1]]
        if near[1][0] - near[0][0] < 1.7:
            a.put(x, y, "sc_light", 1)
        elif (u - px) + (y - py) < -5.2:
            a.put(x, y, "sc_light", 0)
        else:
            a.put(x, y, "sc_light", 2)
            glass[y, x] = True
    for y, x in zip(*np.nonzero(m & ~ar.shrunk(m, 1))):
        a.put(x, y, "sc_light", 0)
        glass[y, x] = False
    for s in (-1, 1):
        plate(a, [(cx - 1, cy + s * 6), (cx + 1, cy + s * 6), (cx + 1, cy + s * 19), (cx, cy + s * 22), (cx - 1, cy + s * 19)])
    plate(a, [(cx - 8, cy - 1), (cx - 4, cy - 2), (cx - 4, cy + 2), (cx - 8, cy + 1)]), plate(a, [(cx + 4, cy - 2), (cx + 8, cy - 1), (cx + 8, cy + 1), (cx + 4, cy + 2)])
    hub = shape(a, [(cx - 2, cy - 9), (cx + 3, cy - 9), (cx + 5, cy - 4), (cx + 5, cy + 4), (cx + 3, cy + 9), (cx - 2, cy + 9), (cx - 4, cy + 4), (cx - 4, cy - 4)])
    relief(a, hub, "sc_dark")
    scales(a, ar.shrunk(hub, 1), 4)
    a.fill(a.mask("ellipse", [cx - 3, cy - 5, cx + 3, cy + 5]), "sc_deep", 3), a.fill(a.mask("ellipse", [cx - 2, cy - 4, cx + 2, cy + 4]), "sc_light", 1)
    a.fill(a.mask("ellipse", [cx - 1, cy - 3, cx, cy]), "sc_light", 0)
    return glass & (a.mat == "sc_light")


# ---- what hangs from them ------------------------------------------------------------------------------------------------------------
def drone_only(a, y=0):
    """A round drone the size of a fist, with an eye like hers and two stubby horns."""
    cx, cy = a.w // 2, y + 11
    for s in (-1, 1):
        plate(a, [(cx + 3 * s, cy - 6), (cx + 6 * s, cy - 9), (cx + 8 * s, cy - 9), (cx + 6 * s, cy - 4)], "sc_red")
    rect(a, [cx - 1, cy - 11, cx + 1, cy - 8], "sc_steel", 1)
    m = a.mask("ellipse", [cx - 8, cy - 8, cx + 8, cy + 8])
    relief(a, m, "sc_dark")
    top = m & (np.mgrid[0:a.h, 0:a.w][0] <= cy - 3)
    scales(a, ar.shrunk(m, 1) & top)
    disc(a, cx - 1, cy + 1, 5, "sc_deep", 3), disc(a, cx - 1, cy + 1, 4, "sc_light", 2), disc(a, cx - 1, cy + 1, 3.2, "sc_light", 1)
    rect(a, [cx - 2, cy - 1, cx - 1, cy + 3], "sc_deep", 3), a.put(cx - 3, cy - 1, "sc_light", 0), a.put(cx - 2, cy - 1, "sc_light", 0)
    hazard(a, a.mask("rect", [cx - 3, cy + 7, cx + 3, cy + 7]), 2)


def drone(a):
    cx = a.w // 2
    for y in range(0, 13):
        a.put(cx, y, "sc_light" if y % 4 == 1 else "sc_grip", 1)
    drone_only(a, 12)


def tag(a):
    """A long red tag for pulling out before use. She has not."""
    rect(a, [3, 0, 5, 2], "sc_steel", 1)
    rect(a, [1, 3, 7, 25], "sc_red", 1), line(a, [(1, 3), (1, 25)], "sc_red", 0), line(a, [(7, 3), (7, 25)], "sc_red", 2)
    for y in range(6, 23, 3):                                                         # writing, too small to read, as always
        line(a, [(3, y), (5 if y % 2 else 4, y)], "sc_steel", 0)
    for x in (1, 4, 7):
        a.mat[25, x] = ""


ar.HANGS.update({"s_drone": ((6, 19), drone, (23, 34), (11, 0)), "s_thruster": ((46, 39), tag, (9, 27), (4, 0))})

SCIFI = [
    ("S1  folding claw", s_claw, (61, 23), (45, 11), 30, "one hand, dagger"),
    ("S2  plated sword", s_sword, (80, 25), (66, 12), 35, "one hand, sword"),
    ("S3  hinge axe", s_axe, (70, 53), (54, 26), 35, "one hand, axe"),
    ("S4  shock baton", s_baton, (73, 19), (58, 9), 35, "one hand, mace"),
    ("S5  laser pointer", s_pointer, (51, 15), (39, 7), 30, "one hand, wand (casts)"),
    ("S6  light shield", s_shield, (47, 63), (23, 31), 0, "far arm, shield"),
    ("S7  hot-point sword", s_long, (121, 39), (95, 19), 35, "two hands, long sword"),
    ("S8  folding lance", s_lance, (130, 23), (82, 11), 25, "two hands, spear"),
    ("S9  orbit staff", s_staff, (122, 41), (79, 20), 55, "two hands, staff (casts)"),
    ("S10  vented cleaver", s_cleaver, (145, 41), (114, 20), 35, "great sword"),
    ("S11  thruster hammer", s_thruster, (112, 73), (76, 36), 40, "great hammer"),
    ("S12  moon crescent (extra)", s_crescent, (112, 67), (76, 33), 40, "great double axe"),
    ("S13  drone on a lead (extra)", s_drone, (51, 33), (36, 16), 35, "one hand, flail"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    im = ar.panel("SCI-FI ARSENAL IN HER COLOURS, draft  (four times art size, then in her hand)", SCIFI)
    im.save(os.path.join(out, "scifi.png"))
    print(im.size)


if __name__ == "__main__":
    main(sys.argv[1])
