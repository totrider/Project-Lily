"""The themed weapon sets the game has (Design/weapon-sets.md): which drawing of lily_arsenals / lily_arsenals2 is which weapon, its type (how it is
held and used: lily_wield.BY_TYPE), what hangs from it, the spell colours of what casts, and the shields as she carries them.
Another set = its own list here (and its finds in finds.json, its casters in DartWindow.Spells).
Usage: python -I lily_sets.py <out_dir>  -> shields_held.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_arsenals as ar
import lily_arsenals2 as ar2
import lily_arsenals3 as ar3
import lily_arsenals4 as ar4
import lily_arsenals5 as ar5
import lily_arsenals6 as ar6
import lily_arsenals7 as ar7
import lily_hook as lh
from lily_arsenals import curve, path, shape
from lily_basic_magic import edge
from lily_hook import big, over
from lily_weapons2 import disc, line, rect

# type: a basic weapon's, or "longaxe" (a two-handed axe or pick), "greataxe", "standard" (a banner on a pole),
# "sickle" (with a chain and weight), "fan", "fork" (a catching fork), "flail" (its beads do the hitting), "pick" (a one-handed war pick)
NORSE = {"sword": ar.n_sword, "dagger": ar.n_seax, "axe": ar.n_axe, "mace": ar.n_hammer, "spear": ar.n_spear, "longsword": ar2.n_long_sword,
         "greatsword": ar.n_wyrm_sword, "hammer": ar2.n_anvil, "wand": ar2.n_bone_wand, "staff": ar2.n_seer_staff, "shield": ar.round_shield,
         "longaxe": ar.n_long_axe, "greataxe": ar.n_great_axe}
ROMAN = {"sword": ar.r_gladius, "dagger": ar.r_pugio, "axe": ar.r_cleaver, "mace": ar2.r_club, "spear": ar.r_pilum, "longsword": ar.r_spatha,
         "greatsword": ar2.r_hook_blade, "hammer": ar2.r_ram, "wand": ar2.r_augur, "staff": ar2.r_herald, "shield": ar.tall_shield,
         "longaxe": ar.r_dolabra, "standard": ar.r_standard}
JAPANESE = {"sword": ar3.j_sword, "dagger": ar3.j_prongs, "axe": ar3.j_axe, "mace": ar3.j_club, "spear": ar3.j_glaive, "longsword": ar3.j_wave_sword,
            "greatsword": ar3.j_field_sword, "hammer": ar3.j_drum, "wand": ar3.j_wand, "staff": ar3.j_ring_staff, "shield": ar3.j_umbrella,
            "sickle": ar3.j_sickle, "fan": ar3.j_fan, "fork": ar3.j_catcher}
EGYPTIAN = {"sword": ar4.e_sword, "dagger": ar4.e_dagger, "axe": ar4.e_axe, "mace": ar4.e_mace, "spear": ar4.e_spear, "longsword": ar4.e_long,
            "greatsword": ar4.e_feather, "hammer": ar4.e_obelisk, "wand": ar4.e_wand, "staff": ar4.e_staff, "shield": ar4.e_shield,
            "sickle": ar4.e_moon, "flail": ar4.e_flail}
DWARVEN = {"sword": ar5.d_sword, "dagger": ar5.d_dagger, "axe": ar5.d_axe, "mace": ar5.d_mace, "spear": ar5.d_pike, "longsword": ar5.d_long,
           "greatsword": ar5.d_slab, "hammer": ar5.d_hammer, "wand": ar5.d_wand, "staff": ar5.d_staff, "shield": ar5.d_shield,
           "greataxe": ar5.d_great_axe, "flail": ar5.d_anvil}
ELVEN = {"sword": ar6.v_sword, "dagger": ar6.v_knife, "axe": ar6.v_axe, "mace": ar6.v_mace, "spear": ar6.v_glaive, "longsword": ar6.v_long,
         "greatsword": ar6.v_wing, "hammer": ar6.v_lily, "wand": ar6.v_wand, "staff": ar6.v_staff, "shield": ar6.v_shield,
         "pick": ar6.v_eagle, "flail": ar6.v_whip}
SCIFI = {"sword": ar7.s_sword, "dagger": ar7.s_claw, "axe": ar7.s_axe, "mace": ar7.s_baton, "spear": ar7.s_lance, "longsword": ar7.s_long,
         "greatsword": ar7.s_cleaver, "hammer": ar7.s_thruster, "wand": ar7.s_pointer, "staff": ar7.s_staff, "shield": ar7.s_shield,
         "greataxe": ar7.s_crescent, "flail": ar7.s_drone}
SETS = {"norse": NORSE, "roman": ROMAN, "japanese": JAPANESE, "egyptian": EGYPTIAN, "dwarven": DWARVEN, "elven": ELVEN, "scifi": SCIFI}
_DRAWN = {e[1]: e for e in ar.NORSE + ar.ROMAN + ar2.NORSE + ar2.ROMAN + ar3.JAPANESE + ar4.EGYPTIAN + ar5.DWARVEN + ar6.ELVEN + ar7.SCIFI}         # drawing -> its row on the review sheets (canvas, fist, tip up)

WEAPONS = [(f"w_{s}_{t}", _DRAWN[fn][0].split("  ")[1].replace(" (extra)", "").replace(" (one of the pair)", ""), fn, _DRAWN[fn][2], _DRAWN[fn][3], _DRAWN[fn][4]) for s, pieces in SETS.items() for t, fn in pieces.items()]
IDS = {w[0] for w in WEAPONS}
# the sci-fi pieces before she switches them on: only pictures, not weapons of their own (lily_wield.ASLEEP: they wake in her hands)
OFF = {f"w_scifi_{t}": f"w_scifi_{t}_off" for t in SCIFI if t not in ("shield", "flail")}
OFF_ROWS = [(OFF[w[0]], w[1] + ", switched off", ar7.off(w[2], *((False,) if w[2] in (ar7.s_long, ar7.s_crescent) else ())), *w[3:]) for w in WEAPONS if w[0] in OFF]


def burns():
    """The thruster hammer with its rockets lit: a sheet, a row per strength, each picture the same size as the weapon's own."""
    import lily_finds as lf
    row = next(w for w in WEAPONS if w[0] == "w_scifi_hammer")
    draw = lambda n: lf.weapon((row[0], row[1], lambda a: ar7.s_thruster(a, n), *row[3:]))[0]
    return np.concatenate([np.concatenate([draw(n) for n in line], axis=1) for line in ar7.BURNS], axis=0)


def type_of(weapon):
    """The type of a set's weapon, or None for any other weapon."""
    return weapon.rsplit("_", 1)[1] if weapon in IDS else None


def of_type(*types):
    return {i for i in IDS if type_of(i) in types}


GREAT = of_type("greatsword", "hammer", "greataxe", "standard")
TWO = of_type("spear", "longsword", "longaxe", "fork")
SHIELDS = [w[0] for w in WEAPONS if type_of(w[0]) == "shield"]
# what casts -> its spell's glow and heart (the same list as DartWindow.Spells)
CASTERS = {"w_norse_wand": ("58d8f0", "f2ffff"), "w_norse_staff": ("4a9cff", "e0fbff"), "w_roman_wand": ("ffc83c", "fffbe0"), "w_roman_staff": ("ff6a3c", "fff0b0"),
           "w_japanese_wand": ("ff7aa8", "fff0f6"), "w_japanese_staff": ("5ad8ff", "ffffff"),
           "w_egyptian_wand": ("44e8c8", "f0fffa"), "w_egyptian_staff": ("ff8a3c", "fff4c0"),
           "w_dwarven_wand": ("6cd8ff", "f4ffff"), "w_dwarven_staff": ("ffb42c", "fffbd8"),
           "w_elven_wand": ("b88cff", "fdf6ff"), "w_elven_staff": ("a8d8ff", "ffffff"),
           "w_scifi_wand": ("ff3c48", "ffe8e0"), "w_scifi_staff": ("3ce8d0", "f0fffb")}


# ---- what hangs from them, in the form of lily_finds.HANGING ----------------------------------------------------------------------------------
def _part(fn, size, top):
    """The thing's picture moved so that the point it hangs by is the top middle: (a drawing for HANGING, its size)."""
    a = lh.Art(*size)
    fn(a)
    px = a.render()[top[1]:]
    side = max(top[0], px.shape[1] - 1 - top[0])
    out = np.zeros((px.shape[0], 2 * side + 1, 4), dtype=np.uint8)
    out[:, side - top[0]:side - top[0] + px.shape[1]] = px

    def draw():
        return out.copy()
    draw.raw = True
    return draw, (out.shape[1], out.shape[0])


# what hangs on a chain (the game draws the links): what is at its end alone, its canvas and the point it hangs by (None = as on the sheet)
ON_CHAIN = {ar3.weight: (ar3.iron_weight, (9, 13), (4, 1)), ar5.anvil: (ar5.anvil_end, (24, 19), (13, 1)), ar5.lamp: None,
            ar7.drone: (ar7.drone_only, (23, 22), (11, 0))}


def _hanging():
    links = {"feathers": 2, "ribbon": 0, "lots": 1, "tassel": 3, "streamers": 0, "tuft": 1, "charm": 2, "weight": 9, "beads": 0, "linen": 0, "ankh": 2, "lamp": 2, "braid": 0, "anvil": 6, "blossom": 0, "leaves": 0, "willow": 0, "drone": 6, "tag": 0}                       # 0 = cloth: the picture itself bends
    out = {}
    for s, pieces in SETS.items():
        for t, fn in pieces.items():
            if fn.__name__ in ar.HANGS:
                at, thing, size, top = ar.HANGS[fn.__name__]
                chain = thing in ON_CHAIN
                draw, size = _part(*(ON_CHAIN[thing] or (thing, size, top)) if chain else (thing, size, top))
                out[f"w_{s}_{t}"] = (at, draw, links[thing.__name__], "tin" if chain else "ar_red", size, "chain" if chain else "cord")
    return out


HANGING = _hanging()


# ---- the shields on her arm (as lily_basic_magic.HELD): the face foreshortened, the thick edge toward her --------------------------------------
def held_round(a):
    """The painted round shield: blue planks, iron rim, the bone dragon round the boss."""
    c, cx, R, W = a.h // 2, 14, a.h // 2 - 1, 13
    yy, xx = np.mgrid[0:a.h, 0:a.w]
    r = np.hypot((xx - cx) / W, (yy - c) / R)
    m = r <= 1.02
    edge(a, m, "ar_steel", 4)
    a.fill(m, "ar_steel", 1)
    inner = np.hypot((xx - cx) / (W - 2), (yy - c) / (R - 3)) <= 1
    for y, x in zip(*np.nonzero(m)):
        if inner[y, x]:
            a.put(x, y, "ar_blue", 2 if (y - 3) % 7 == 0 else 0 if (y - 3) % 7 == 1 or (x * 7 + y * 13) % 41 == 0 else 1)
        else:
            lit = (cx - x) * 2 + (c - y)
            a.put(x, y, "ar_steel", 0 if lit > R * 0.7 else 2 if lit < -R * 0.7 else 1)
    for k in range(12):
        t = k * math.pi / 6 + 0.26
        a.put(round(cx + (W - 1) * math.cos(t)), round(c + (R - 1.4) * math.sin(t)), "ar_steel", 3)
    at = lambda t, g=0.0: (cx + (W * 0.56 + g * 0.5) * math.cos(t), c + (R * 0.62 + g) * math.sin(t))
    for k in range(150):                                                                # the dragon, thick at the neck, thin at the tail
        disc(a, *at(-0.5 + k / 149 * 5.2), 0.4 + 1.3 * min(1, k / 100), "ar_bone", 1)
    for k in range(24, 130, 13):
        t = -0.5 + k / 149 * 5.2
        path(a, [at(t, 1.5), at(t - 0.12, 4)], "ar_bone", 1)
        a.put(*(round(v) for v in at(t)), "ar_bone", 2)
    hx, hy = at(-0.5 + 5.2)
    a.fill(shape(a, [(hx - 2, hy - 2), (hx + 1, hy - 3), (hx + 5, hy - 1), (hx + 5, hy + 1), (hx + 2, hy + 1), (hx + 4, hy + 4), (hx, hy + 4), (hx - 2, hy + 2)]), "ar_bone", 1)
    a.put(round(hx + 1), round(hy - 1), "ar_red", 1)
    a.fill(a.mask("ellipse", [cx - 4, c - 6, cx + 3, c + 6]), "ar_steel", 2), a.fill(a.mask("ellipse", [cx - 4, c - 5, cx + 1, c + 4]), "ar_steel", 1)
    a.fill(a.mask("ellipse", [cx - 3, c - 4, cx - 1, c]), "ar_steel", 0), a.put(cx - 2, c - 3, "ar_edge", 0)


def held_tall(a):
    """The legion's tall shield: it curves round her, so the near side falls away in shadow."""
    W, H, cx = 19, a.h - 2, 9
    m = shape(a, [(2, 1), (W - 1, 1), (W, 3), (W, H - 2), (W - 1, H), (2, H), (1, H - 2), (1, 3)])
    edge(a, m, "ar_wood", 3)                                                             # (the boards seen from the side)
    a.fill(m, "ar_gold", 1)
    for y, x in zip(*np.nonzero(m)):
        if 3 <= x <= W - 2 and 3 <= y <= H - 2:
            a.put(x, y, "ar_red", 0 if x in (5, 6) else 2 if x > 14 else 1)
        else:
            a.put(x, y, "ar_gold", 0 if x < 3 or y < 3 else 2 if x > W - 2 or y > H - 2 else 1)
    cy = a.h // 2
    for s in (-1, 1):
        line(a, [(cx, cy + 7 * s), (cx, cy + 27 * s)], "ar_gold", 0)                     # the spine
        for t, out in ((-1, (4, 5, 3)), (1, (5, 6, 4))):                                  # the wings, narrower on the far side
            w = lambda n, y: (cx + t * n, cy + s * y)
            a.fill(shape(a, [w(1, 8), w(out[1], 12), w(out[1], 15), w(out[0], 18), w(out[0], 21), w(out[2], 25), w(2, 25), w(2, 14)]), "ar_gold", 1)
            path(a, [w(out[1], 12), w(1, 8)], "ar_gold", 2)
            line(a, [w(2, 14), w(2, 25)], "ar_gold", 0 if t < 0 else 2)
            a.put(*w(out[2], 17), "ar_gold", 2), a.put(*w(out[2], 16), "ar_gold", 2)
            path(a, [w(4, 2), w(out[0], 5), w(out[1], 2)], "ar_bone", 0 if t < 0 else 1)
    rect(a, [cx - 3, cy - 6, cx + 4, cy + 6], "ar_steel", 1), line(a, [(cx - 3, cy - 6), (cx + 4, cy - 6)], "ar_steel", 0), line(a, [(cx - 3, cy + 6), (cx + 4, cy + 6)], "ar_steel", 2)
    for x in (cx - 2, cx + 3):
        for y in (cy - 5, cy + 5):
            a.put(x, y, "ar_steel", 3)
    a.fill(a.mask("ellipse", [cx - 2, cy - 3, cx + 3, cy + 3]), "ar_steel", 2), a.fill(a.mask("ellipse", [cx - 2, cy - 3, cx + 1, cy + 2]), "ar_steel", 1)
    a.put(cx - 1, cy - 2, "ar_edge", 0), a.put(cx - 1, cy - 1, "ar_steel", 0), a.put(cx, cy - 2, "ar_steel", 0)


# its drawing, its canvas, where her far hand is behind it (above the middle: a big one hangs down in front of her, her face stays clear)
HELD = {"w_norse_shield": (held_round, (34, 55), (17, 23)), "w_roman_shield": (held_tall, (26, 67), (12, 24)),
        "w_japanese_shield": (ar3.held_umbrella, (37, 53), (28, 26)),
        "w_egyptian_shield": (ar4.held_scarab, (26, 61), (12, 22)),
        "w_dwarven_shield": (ar5.held_gate, (26, 61), (12, 22)),
        "w_elven_shield": (ar6.held_swan, (26, 61), (12, 22)),
        "w_scifi_shield": (ar7.held_light, (26, 63), (12, 23))}


def held(shield):
    """(picture, grip) of a shield on her arm."""
    fn, size, grip = HELD[shield]
    a = lh.Art(*size)
    glass = fn(a)
    px = a.render()
    if glass is not None:                                                                # (what one can see through: panes of light)
        px[glass, 3] = 130
    return px, (grip[0] + 0.5, grip[1] + 0.5)


if __name__ == "__main__":
    pics = []
    for s in SHIELDS:
        a = lh.Art(*next(w for w in WEAPONS if w[0] == s)[3])
        next(w for w in WEAPONS if w[0] == s)[2](a)
        pics += [big(a.render(), 6), big(held(s)[0], 6)]
    img = np.zeros((max(p.shape[0] for p in pics) + 40, sum(p.shape[1] + 30 for p in pics) + 30, 4), dtype=np.uint8)
    img[...] = (59, 67, 84, 255)
    x = 30
    for p in pics:
        over(img, p, x, 20)
        x += p.shape[1] + 30
    os.makedirs(sys.argv[1], exist_ok=True)
    Image.fromarray(img, "RGBA").save(os.path.join(sys.argv[1], "shields_held.png"))
