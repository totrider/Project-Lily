"""The weapons whose light runs all the while, as the game takes them: the four core blades (lily_core_blades.py; asleep when she takes one out, it
wakes in her hands), the crossed key sword (lily_cross_key.py; always lit) and the god's copy of the sword of light (lily_redraws2.light_dark; always
lit: only its ring, in a slow gentle pulse), and the honey key sword, whose bees fly round their hive;
the hole gun's tube, the junk flinger's cell and the saw's chain (lily_gadgets.py; she starts the saw by its toggle);
and the energy weapons (lily_beams.py: switched off when she takes one out, the blade shoots out in her hands). The rows are those of lily_light_third.sheet, without arts and signs:
as it opens / the loop / unused / the light bursting out. In the game: src/Body/LightBlade.cs.
"""
import functools
import math
import os

import numpy as np
from PIL import Image

import lily_core_blades as cb
import lily_cross_key as ck

CORES = {"w_core_fire": "fire", "w_core_light": "light", "w_core_true": "true", "w_core_dark": "dark"}
BEES = "w_key_honey"                                                                    # no light: its bees fly, all the while (lily_keys2.py)
BEAMS = [f"w_saber_{c}" for c in ("red", "green", "blue", "yellow", "purple")] + ["w_energy_sword"]   # come out switched off; the blade shoots out (lily_beams.py)
IDS = list(CORES) + ["w_key_cross", "w_light_dark", BEES] + BEAMS + ["w_sun_sword", "w_thunder_hammer", "w_grey_staff", "w_sky_staff", "w_triangle_staff", "w_fire_rod", "w_portal_gun", "w_gravity_gun", "w_saw_hand"]
SAW, GUNS = "w_saw_hand", ("w_portal_gun", "w_gravity_gun")                                # lily_gadgets.py: the chain runs once she has started it; tube and cell are always lit
SAW_FPS, CELL_FPS = 16, 10
OFF = {w: w + "_off" for w in list(CORES) + BEAMS + [SAW]}
SHOOTS = ((0, 0), (0, 0), (0, 0), (0, 0.12), (1, 0.3), (2, 0.52)), ((3, 0.72), (4, 0.9), (5, 1.0), (6, 1.0))      # (picture of the current, how far out): opening, then the rest of the way
OPENS = (0, 0.12, 0.2, 0.3, 0.42, 0.55)                                                   # how strong its light is in each picture as it opens
BURST = (0.75, 1.0, 1.3, 1.12)
FRAMES = cb.FRAMES
BEE_FPS = 12
STAVES = ("w_grey_staff", "w_sky_staff", "w_triangle_staff", "w_fire_rod")                # always lit: crystal, balls and the gap between the triangles (lily_staves.py)
GLOWS = ("w_sun_sword", "w_thunder_hammer") + STAVES                                             # always lit: the sun's stone and the hammer's sign, as slow (lily_legends.py)
PULSE, PULSE_FPS = 16, 8                                                                # the ring of the god's copy: one breath of light in two seconds
# where its pictures are cut out of the drawing (x, y, width, height), and her fist in them. Written down because working it out takes seconds and
# everything imports this; pictures() makes sure that nothing sticks out.
BOX = {"w_core_fire": ((2, 6, 186, 55), (170, 30)), "w_core_light": ((0, 0, 192, 65), (170, 32)), "w_core_true": ((0, 1, 192, 55), (168, 27)),
       "w_core_dark": ((0, 7, 192, 57), (172, 28)), "w_key_cross": ((7, 8, 160, 65), (145, 32)), "w_light_dark": ((0, 0, 114, 59), (95, 29)), BEES: ((0, 3, 106, 49), (87, 34)),
       "w_saber_red": ((3, 3, 103, 11), (91, 5)),
       "w_saber_green": ((3, 3, 100, 11), (91, 5)),
       "w_saber_blue": ((3, 3, 104, 11), (91, 5)),
       "w_saber_yellow": ((3, 3, 109, 11), (91, 5)),
       "w_saber_purple": ((3, 3, 102, 11), (91, 5)),
       "w_energy_sword": ((1, 2, 99, 41), (84, 20)), "w_sun_sword": ((0, 3, 143, 47), (123, 23)), "w_thunder_hammer": ((0, 0, 98, 47), (79, 23)),
       "w_grey_staff": ((0, 0, 107, 29), (70, 14)),
       "w_sky_staff": ((0, 0, 111, 31), (70, 15)),
       "w_triangle_staff": ((0, 1, 109, 29), (70, 14)),
       "w_fire_rod": ((1, 2, 69, 23), (49, 11)),
       "w_portal_gun": ((1, 1, 58, 29), (44, 22)), "w_gravity_gun": ((0, 0, 58, 31), (49, 23)), "w_saw_hand": ((1, 1, 62, 27), (58, 17))}


def ring_frame(n):
    """The god's copy with its ring at picture n of the pulse."""
    import lily_finds as lf                                                              # (here: they import this)
    import lily_redraws2 as r2
    _, size, _ = r2.NEW["w_light_dark"]
    a = lf.Art(*size)
    r2.light_dark(a, 0.5 - 0.5 * math.cos(n / PULSE * math.tau))
    return a.done


def glow_frame(w, n):
    import lily_finds                                                                    # (first: it and lily_legends import each other)
    import lily_legends as lg
    import lily_staves as sv
    return (sv if w in STAVES else lg).glow_frame(w, n / PULSE)


def gadget_frame(w, n):
    import lily_finds                                                                    # (first: it and lily_gadgets import each other)
    import lily_gadgets as gd
    return gd.saw_frame(n) if w == SAW else gd.glow_frame(w, n / PULSE)


def beam_frame(w, n, out=1.0):
    """An energy weapon with its current at picture n, its blade this far out."""
    import lily_finds                                                                    # (first: it and lily_beams import each other)
    import lily_beams as bm
    return bm.energy(n, out) if w == "w_energy_sword" else bm.saber(w[8:], n, out)


def bee_frame(n):
    """The honey key sword at picture n of its bees' round."""
    import lily_finds as lf
    import lily_keys2 as k2
    paint, size, _ = k2.NEW[BEES]
    a = lf.Art(*size)
    paint(a, n)
    return a.done


@functools.lru_cache(None)
def pictures(w):
    """Every picture of it cut to the same box: (opening, loop, bursting out)."""
    if w in CORES:
        rows, at = [[cb.frame(w, 0, p) for p in OPENS], [cb.frame(w, n) for n in range(FRAMES)], [cb.frame(w, 0, p) for p in BURST]], cb.fist(w)
    elif w == "w_light_dark":
        import lily_redraws2 as r2
        rows, at = [[ring_frame(PULSE // 4)], [ring_frame(n) for n in range(PULSE)], []], r2.NEW[w][2]
    elif w in GLOWS:
        import lily_finds
        import lily_legends as lg
        import lily_staves as sv
        rows, at = [[glow_frame(w, 0)], [glow_frame(w, n) for n in range(PULSE)], []], (sv if w in STAVES else lg).NEW[w][2]
    elif w in BEAMS:
        import lily_finds
        import lily_beams as bm
        rows = [[beam_frame(w, *p) for p in SHOOTS[0]], [beam_frame(w, n) for n in range(bm.EFRAMES if w == "w_energy_sword" else bm.FRAMES)], [beam_frame(w, *p) for p in SHOOTS[1]]]
        at = bm.NEW[w][2]
    elif w == SAW or w in GUNS:
        import lily_finds
        import lily_gadgets as gd
        rows = [[gadget_frame(w, n) for n in (0, 0, 1, 1, 2, 3)], [gadget_frame(w, n) for n in range(6)], [gadget_frame(w, n) for n in (4, 5, 6, 8)]] if w == SAW else \
            [[gadget_frame(w, 0)], [gadget_frame(w, n) for n in range(PULSE)], []]
        at = gd.NEW[w][2]
    elif w == BEES:
        import lily_finds                                                                # (first: it and lily_keys2 import each other)
        import lily_keys2 as k2
        rows, at = [[bee_frame(8)], [bee_frame(n) for n in range(k2.BEE_FRAMES)], []], k2.NEW[w][2]
    else:
        rows, at = [[ck.frame(0)], [ck.frame(n) for n in range(FRAMES)], []], ck.fist()
    for row in rows:
        for px in row:
            px[px[..., 3] < 10] = 0                                                       # (a breath of light nobody sees would only make its box bigger)
    ys, xs = np.nonzero(np.max([px[..., 3] for row in rows for px in row], 0))
    (x0, y0, wide, h), hand = BOX[w]
    box = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min()) + 1, int(ys.max() - ys.min()) + 1), (int(at[0] - xs.min()), int(at[1] - ys.min()))
    assert box == BOX[w], f"{w}: its box is {box} now, not {BOX[w]}: correct BOX"
    return [[px[y0:y0 + h, x0:x0 + wide] for px in row] for row in rows]


def entry(w, label, tilt, asleep=False):
    """A row for lily_finds.WEAPONS."""
    (x0, y0, wide, h), at = BOX[w]

    def paint(a):
        px = (gadget_frame(w, 0) if w == SAW or w in GUNS else glow_frame(w, 1) if w in GLOWS else beam_frame(w, 0, 0 if asleep else 1) if w in BEAMS else cb.frame(w, 0, 0) if asleep else cb.frame(w, 2) if w in CORES else ring_frame(PULSE // 4) if w == "w_light_dark" else ck.frame(2))[y0:y0 + h, x0:x0 + wide].copy()
        px[px[..., 3] < 10] = 0
        a.done = px
    return (OFF[w] if asleep else w, label, paint, (wide, h), at, tilt)


def info(w):
    """As lily_light_third.info; no arts, and lit = it is never asleep."""
    (_, _, wide, h), at = BOX[w]
    d = dict(file=f"wieldpart_lit_{w[2:]}_00.png", cell=[wide, h], at=[-at[0] - 0.5, -at[1] - 0.5], fps=SAW_FPS if w == SAW else CELL_FPS if w == GUNS[1] else PULSE_FPS if w == GUNS[0] or w == "w_light_dark" or w in GLOWS else BEE_FPS if w == BEES or w in BEAMS else 14, arts=[], whole=True)
    if w not in OFF:
        d["lit"] = True
    return d


def sheet(w):
    opens, loop, burst = pictures(w)
    h, wide = loop[0].shape[:2]
    rows = [opens, loop, [], burst] if burst else [opens, loop]
    out = np.zeros((h * len(rows), wide * len(loop), 4), dtype=np.uint8)
    for r, row in enumerate(rows):
        for c, px in enumerate(row):
            out[r * h:(r + 1) * h, c * wide:(c + 1) * wide] = px
    return out


def write(out_dir):
    for w in IDS:
        Image.fromarray(sheet(w), "RGBA").save(os.path.join(out_dir, info(w)["file"]))
