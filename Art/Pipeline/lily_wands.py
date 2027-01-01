"""The special wands (Design/weapon-sets.md): eight outside the sets, each with a spell of its own (lily_wand_spells.py draws those). Drawn in
lily_wands2.py; here is what lily_finds and lily_wield take, the star wand's ribbon, and the colours and the flower the spells share."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_hook as lh
import lily_wands2
from lily_arsenals import curve
from lily_arsenals2 import relief, tube

lh.MAT.update({
    "wz_elder": ("cbb8a0", "8e7a68", "5c4c44", "221a1a"),
    "wz_holly": ("e8a068", "b06038", "743824", "2c120c"),
    "wz_vine": ("f0d8a0", "c8a064", "8c683c", "36240f"),
    "wz_leaf": ("c8ec80", "6cae48", "38703a", "14301c"),
    "wz_ash": ("e8c890", "b88c54", "7e5a34", "30200f"),
    "wz_tape": ("ffffff", "dce4e4", "a4b0b8", "343c48"),
    "wz_yew": ("fff4dc", "dcc8a4", "a48c70", "3c2e28"),
    "wz_black": ("7c7890", "3a3648", "221e2c", "0e0c14"),
    "wz_white": ("ffffff", "f0ecf0", "b8b4c4", "3a3648"),
    "wz_gold": ("fff6b4", "f0c040", "b07c20", "442c0c"),
    "wz_pink": ("ffe4f0", "f890b8", "c45488", "4c1838"),
    "wz_red": ("ff9c8c", "e03c40", "98202c", "3c0c14"),
    "wz_green": ("c4ffb0", "54d468", "24884c", "0c3420"),
    "wz_ember": ("fffbd8", "ffc648", "f06c28", "5c1c12"),
    "wz_frost": ("ffffff", "c8f4ff", "6cbce8", "1c4470"),
    "wz_spark": ("ffffff", "d8b8ff", "9464e0", "34185c"),
})


FLOWER = (".11.11.", "1111111", "1112111", ".12221.", "1112111", "1111111", ".11.11.")


def flower(a, x, y, mat, eye):
    """A round flower with four notched petals, seven pixels across."""
    for r, row in enumerate(FLOWER):
        for k, ch in enumerate(row):
            if ch == "1":
                a.put(x + k - 3, y + r - 3, mat, 0 if r + k < 4 else 2 if r + k > 8 else 1)
            elif ch == "2":
                a.put(x + k - 3, y + r - 3, eye, 0 if (r, k) == (3, 3) else 1)


def ribbon(a):
    """The two tails of the star wand's bow."""
    for pts in (curve((4, 0), (7, 8), (2, 17), 12), curve((5, 0), (4, 7), (8, 14), 12)):
        relief(a, tube(a, pts, (1.4, 2.6)), "wz_pink")


# id -> its name on the sheet, its spell's glow and heart (the same list as DartWindow.Spells)
_ROWS = {"w_elder_wand": ("knobbly elder wand", "8cd4ff", "f4fcff"), "w_feather_wand": ("feather-core wand", "ff8c28", "ffe070"),
         "w_vine_wand": ("vine wand", "6cae48", "c8ec80"), "w_mended_wand": ("mended wand", "9464e0", "ecdcff"), "w_claw_wand": ("claw wand", "40c858", "d0ffb8"),
         "w_star_wand": ("star wand", "f0c040", "fff6b4"), "w_mint_wand": ("peppermint wand", "e03c40", "ffffff"), "w_conjurer_wand": ("conjurer's wand", "d8b8ff", "ffffff")}
WEAPONS = [lily_wands2.entry(i, name, 30) for i, (name, _, _) in _ROWS.items()]
CASTERS = {i: (g, c) for i, (_, g, c) in _ROWS.items()}
IDS = set(_ROWS)
import lily_sets

_ribbon = lily_sets._part(ribbon, (11, 20), (4, 0))
HANGING = {"w_star_wand": ((30, 20), _ribbon[0], 0, "ar_red", _ribbon[1], "cord")}                    # a cloth: the picture itself bends


def type_of(weapon):
    return "wand" if weapon in IDS else None
