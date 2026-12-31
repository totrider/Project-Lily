"""The waters she can fish: river, lake, ocean, swamp, cave, deepwater, lava and slime. A pond, fish and a fillet for each.
The fish, ponds and fillets the game uses come from here (the rod, float, bucket and dishes: lily_fishing.py).
Usage: python -I lily_waters.py <out_dir> [--sheet]   -> fish_<id>_00, fish_pond_<water>_00..02, ingredient_fillet_<water>_00;
with --sheet also the review sheets
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_finds as lf
import lily_fish_more as more
import lily_fishing as fish
from lily_fishing import col, cut, dots, eye
from lily_pixels import MAT, ell, line, poly, rect, rgb

MAT.update({
    "grass": ("a8e46c", "68b83c", "428428", "1c440e"),
    "sand": ("fff0c0", "ecd08c", "c4a460", "685020"),
    "deep": ("7cc4f0", "2c78c0", "1c508c", "0a2448"),
    "bog": ("b8bc60", "7c8834", "545e20", "262c0a"),
    "mud": ("a88660", "7c5c3c", "543c26", "281a0e"),
    "trout": ("c8c890", "969c54", "646c30", "30360e"),
    "trouthue": ("ffb8c0", "ec7c90", "b8485c", "601c2a"),
    "pike": ("8cb470", "54804c", "345832", "142a14"),
    "sardine": ("f4f8ff", "c4d0e4", "8694b0", "36425c"),
    "bass": ("d4dcd8", "8c9ca0", "5c6c78", "242e3c"),
    "clown": ("ffb050", "f47c1c", "c04c10", "4c1808"),
    "tang": ("6ca4ff", "2c60e4", "1c3ca4", "0c1444"),
    "tangtail": ("fff080", "f8cc2c", "c08c14", "5c3c08"),
    "crab": ("ffa070", "e85430", "ac2c18", "560c04"),
    "skipper": ("d0b488", "a08058", "705438", "36240f"),
    "eel": ("8c9458", "5a6434", "3a421c", "181c06"),
    "lakeflesh": ("fffaf0", "fbe4d0", "d8b8a0", "80584a"),
    "riverflesh": ("ffc090", "f8884c", "c85c24", "6c2808"),
    "swampflesh": ("e8d8c0", "c4ac90", "948068", "483828"),
})


# ---- the ponds, 56 x 16 like the first one, three frames each ----------------------------------------------------------------


# ---- the new fish, facing left ------------------------------------------------------------------------------------------------

# ---- a fillet per water, each its own cut ---------------------------------------------------------------------------------------

def river_fillet(cv):                             # a round orange steak with its bone
    cv.paint(ell(2, 3, 14, 13), "trout")
    cv.paint(ell(4, 4, 13, 12), "riverflesh", outline=False)
    for a, b in (((6, 6), (8, 8)), ((11, 6), (9, 8)), ((6, 10), (8, 8)), ((11, 10), (9, 8))):
        cv.px[line([a, b])] = col("riverflesh", 0)
    cv.paint(ell(7, 7, 10, 9), "bobwhite")


def lake_fillet(cv):                              # a long pale flaky fillet, tapering
    cv.paint(poly((1, 7), (4, 5), (9, 4), (15, 6), (15, 8), (10, 11), (4, 11), (1, 10)), "lakeflesh")
    for x in (5, 8, 11):
        cv.px[line([(x, 6), (x + 2, 8), (x, 10)])] = col("lakeflesh", 2)
    cv.px[line([(2, 11), (9, 11), (14, 8)])] = col("pike", 1)


def ocean_fillet(cv):                             # white with blue skin (the salt one already in the game)
    fish.fillet(cv, True)


def swamp_fillet(cv):                             # a dusky chunk, skin on top, a sprig of something
    cv.paint(poly((2, 6), (7, 3), (14, 6), (14, 10), (9, 14), (2, 11)), "swampflesh")
    cv.paint(poly((2, 6), (7, 3), (14, 6), (9, 9)), "eel")
    cv.px[line([(9, 9), (9, 14)])] = col("swampflesh", 2)
    for x, y in ((6, 5), (9, 6), (11, 6)):
        dots(cv, [(x, y)], "chip", 2)
    cv.px[line([(11, 4), (14, 1)])] = col("grass", 2)
    dots(cv, [(12, 1), (13, 3), (14, 2), (15, 1)], "grass", 0)


# ---- the strange waters: cave, deepwater, lava, slime -----------------------------------------------------------------------------

MAT.update({
    "stone": ("9a90a8", "6c6280", "48405c", "1e1830"),
    "gloom": ("5c90a0", "28505e", "163440", "061418"),
    "glow": ("d8fff8", "68f0d8", "28b4a8", "0c5860"),
    "pale": ("fff4f4", "f0d0d4", "c89ca8", "6c4454"),
    "abyss": ("3c5490", "1c2c60", "101a40", "04081c"),
    "angler": ("8c6c94", "5c3c68", "3c2448", "180a20"),
    "squid": ("ffb4d4", "e0689c", "a83c70", "541434"),
    "lava": ("ffe860", "ff9018", "d83c08", "601000"),
    "basalt": ("7c6c6c", "4c3c40", "302428", "100a0c"),
    "slime": ("d4ff90", "8ce040", "54a820", "225008"),
    "gel": ("e4c8ff", "b080f0", "7848c0", "34186c"),
})


def cave_fillet(cv):                              # a thin ghost-white strip rolled into a coil
    cv.paint(ell(1, 3, 14, 14), "pale")
    cv.px[line([(12, 8), (10, 5), (6, 5), (4, 8), (6, 11), (9, 11), (10, 9), (8, 7), (7, 8)])] = col("pale", 2)
    dots(cv, [(4, 5), (5, 4)], "bobwhite", 0)


def deep_fillet(cv):                              # rings of dark meat on a skewer of bone
    cv.paint(line([(1, 15), (15, 1)], 1), "bobwhite")
    for x, y in ((5, 11), (8, 8), (11, 5)):
        cv.paint(ell(x - 3, y - 3, x + 3, y + 3) & ~ell(x - 1, y - 1, x + 1, y + 1), "squid")
    cv.paint(ell(1, 13, 3, 15), "bobwhite")


def lava_fillet(cv):                              # a black-crusted slab still burning in its cracks
    cv.paint(poly((1, 8), (5, 4), (12, 5), (15, 9), (11, 13), (4, 13)), "basalt")
    cv.px[line([(3, 8), (6, 9), (8, 6), (11, 10), (13, 9)])] = col("lava", 1)
    cv.px[line([(6, 9), (5, 12)])] = col("lava", 2)
    cv.paint(poly((6, 4), (8, 0), (9, 3), (11, 1), (11, 5)), "lava")


def slime_fillet(cv):                             # a wobbly cube of jelly
    cv.paint(poly((2, 6), (7, 3), (14, 5), (14, 12), (9, 15), (2, 13)), "slime")
    cv.paint(poly((2, 6), (7, 3), (14, 5), (9, 8)), "slime", shade=False)
    cv.px[line([(9, 8), (9, 14)])] = col("slime", 2)
    cv.paint(ell(4, 9, 7, 12), "gel")
    dots(cv, [(6, 5), (7, 5), (11, 10)], "bobwhite", 0)


# ---- the desert: quicksand and oasis -------------------------------------------------------------------------------

MAT.update({
    "quick": ("f4d890", "d4a858", "a87c34", "54380c"),
    "palm": ("90e070", "48ac3c", "2c742c", "0e3a14"),
    "oasis": ("b8fff0", "48d8d0", "209ca8", "084854"),
    "skink": ("ffe8a8", "e8b450", "b47c24", "583406"),
    "ray": ("e8c8a0", "bc9064", "886040", "44280e"),
    "worm": ("f0b0a0", "c87868", "945044", "481c18"),
    "pup": ("c0e8ff", "58b0f0", "2874c0", "0c3468"),
    "tilapia": ("f4d0c8", "d89890", "a86864", "54282c"),
    "mirage": ("fff8ff", "d8ecff", "c8b4f0", "7c68b8"),
})


def quicksand_fillet(cv):                         # a crumbed cutlet, sandy all over
    cv.paint(poly((1, 9), (3, 5), (8, 3), (13, 4), (15, 8), (12, 12), (6, 13), (2, 12)), "quick")
    for x, y in ((4, 7), (7, 5), (10, 6), (6, 9), (11, 9), (9, 11), (4, 11), (13, 7)):
        dots(cv, [(x, y)], "quick", 0 if (x + y) % 2 else 2)
    cv.px[line([(3, 12), (12, 11)])] = col("quick", 2)


def oasis_fillet(cv):                             # two bright pieces on a palm leaf, with a date
    cv.paint(poly((0, 13), (6, 8), (16, 6), (11, 13), (4, 15)), "palm")
    cv.px[line([(1, 13), (14, 7)])] = col("palm", 0)
    cv.paint(poly((3, 8), (6, 4), (10, 5), (8, 10), (4, 11)), "tilapia")
    cv.paint(poly((8, 9), (11, 6), (14, 8), (12, 11), (9, 12)), "tilapia")
    cv.paint(ell(10, 2, 13, 6), "mud")


DESERT = (
    ("oasis", "uncommon", oasis_fillet, (("pupfish", "common"), ("tilapia", "uncommon"), ("mirage fish", "epic"))),
    ("quicksand", "rare", quicksand_fillet, (("sandfish", "uncommon"), ("dune ray", "rare"), ("sandworm", "epic"))),
)


# ---- the far-out lakes: void, radiant and crystal ------------------------------------------------------------------

MAT.update({
    "void": ("8c5cd8", "241440", "140a28", "06020e"),
    "voidrim": ("c890ff", "7c40c0", "4c2080", "200840"),
    "radiant": ("ffffff", "fff2b0", "f8d060", "a87810"),
    "halo": ("fffef0", "ffe070", "e0a820", "70480a"),
    "crystal": ("f0ffff", "a0e4f8", "58a8dc", "1c4c80"),
    "prism": ("ffe0fc", "f098e8", "a858c0", "4c1c64"),
})


def void_fillet(cv):                              # a fish steak cut across: round back, two belly flaps, violet flesh, night skin
    steak = ell(1, 1, 14, 11) | poly((1, 7), (6, 8), (5, 15), (2, 14)) | poly((9, 8), (14, 7), (13, 14), (10, 15))
    cv.paint(steak, "void", shade=False)
    cv.px[steak] = col("void", 3)                                                    # the skin
    flesh = steak & np.roll(steak, 1, 0) & np.roll(steak, -1, 0) & np.roll(steak, 1, 1) & np.roll(steak, -1, 1)
    cv.px[flesh] = col("voidrim", 1)
    for path in ([(3, 7), (5, 4), (7, 3)], [(12, 7), (10, 4), (8, 3)], [(5, 8), (7, 6)], [(10, 8), (8, 6)], [(3, 10), (4, 12)], [(12, 10), (11, 12)]):
        cv.px[line(path) & flesh] = col("voidrim", 0)                                # the rings of the muscle
    cv.paint(ell(6, 7, 9, 10), "bobwhite")                                           # the backbone
    for x, y in ((4, 1), (12, 3), (13, 13)):
        dots(cv, [(x, y)], "bobwhite", 0)


def radiant_fillet(cv):                           # a golden fillet like salmon: thick, white chevrons, crisp skin underneath
    top = poly((0, 9), (4, 5), (10, 3), (15, 5), (15, 9), (10, 11), (3, 12))
    cv.paint(top, "perchfin", shade=False)
    cv.px[top] = col("halo", 2)
    for x in (6, 11):
        cv.px[line([(x - 3, 5), (x, 8), (x - 3, 12)], 1) & top] = col("radiant", 1)
    cv.paint(poly((0, 10), (3, 13), (10, 12), (15, 9), (15, 11), (10, 15), (3, 15), (0, 12)), "halo")   # the skin side
    cv.px[line([(3, 14), (10, 13), (14, 11)])] = col("halo", 2)
    dots(cv, [(14, 0), (13, 1), (14, 1), (15, 1), (14, 2)], "radiant", 0)


def crystal_fillet(cv):                           # a long ice-pale fillet, flaky, its skin set with little crystals
    cv.paint(poly((0, 11), (3, 7), (8, 5), (14, 5), (15, 8), (12, 12), (6, 13), (2, 13)), "crystal")
    for x in (5, 10):
        cv.px[line([(x + 2, 5), (x - 1, 9), (x + 2, 12)])] = col("pup", 1)
    cv.px[line([(1, 13), (6, 13), (11, 12), (15, 8)], 2)] = col("pup", 2)
    for x, y in ((3, 13), (8, 13), (13, 11)):
        dots(cv, [(x, y)], "prism", 0)


# ---- for the game ---------------------------------------------------------------------------------------------------------------

IDS = {"golden dragon carp": "golden_carp", "blind cavefish": "cavefish", "glow shrimp": "glow_shrimp", "gloop fish": "gloopfish"}


MYSTIC = (
    ("crystal", "rare", crystal_fillet, (("crystal guppy", "uncommon"), ("geode turtle", "rare"))),
    ("void", "epic", void_fillet, (("nullfish", "rare"), ("star eater", "epic"))),
    ("radiant", "epic", radiant_fillet, (("sunfish", "rare"), ("seraph fish", "legendary"))),
)


def picture(name):
    """A fish of these waters: lily_fish.py and lily_fish_beasts.py draw them, the last few of the older way are in lily_fish_more.py."""
    import lily_fish
    import lily_fish_beasts                          # noqa: F401  (adds its own to the list)
    id = IDS.get(name, name.replace(" ", "_"))
    if id in lily_fish.FISH:
        return lily_fish.draw(id)
    draw, size = NEW[name]
    return cut(draw, *size)


def write_parts(out):
    """fish_<id>_00 for every fish, fish_pond_<water>_00..11 and ingredient_fillet_<water>_00."""
    def save(name, px):
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))

    import lily_pirate_sea
    import lily_ponds
    lily_pirate_sea.write_parts(out)                 # the fat-jawed fish of every water, and the chests
    for water, _, fillet, kinds in WATERS + STRANGE + DESERT + MYSTIC + ICE + TAR + WRECK:
        for f in range(lily_ponds.LOOP):
            save(f"fish_pond_{water}_{f:02d}", lily_ponds.draw(water, f))
        save(f"ingredient_fillet_{water}_00", cut(fillet, 16, 16))
        for name, _ in kinds:
            save(f"fish_{IDS.get(name, name.replace(' ', '_'))}_00", picture(name))


# ---- the sheet -------------------------------------------------------------------------------------------------------------------

NEW = dict(more.FISH)

# ---- the ice ---------------------------------------------------------------------------------------------

MAT.update({"snow": ("ffffff", "e8f2fc", "b4cce8", "5c7ca8"), "ice": ("e4f8ff", "a8dcf0", "6cb0d4", "2c5c84"),
            "char": ("8ca0b4", "4c6480", "344660", "101c30"), "rose": ("ffb09c", "e8705c", "b04440", "58181c"),
            "narwhal": ("c4d4e8", "8ca0c0", "62749a", "262e4c")})


def ice_fillet(cv):                               # a rose-pink char fillet with white bands, on a few chips of ice
    for tri in (((0, 14), (2, 10), (5, 14)), ((10, 15), (13, 11), (15, 14))):
        cv.paint(poly(*tri), "ice")
    meat = poly((1, 9), (5, 5), (11, 4), (15, 6), (14, 9), (9, 12), (3, 12))
    cv.paint(meat, "rose")
    for x in (6, 11):
        cv.px[line([(x + 1, 5), (x - 2, 8), (x, 11)]) & meat] = col("snow", 2)
    cv.px[line([(2, 13), (9, 13), (14, 10)], 2)] = col("char", 1)
    dots(cv, [(13, 2), (12, 3), (13, 3), (14, 3), (13, 4)], "snow", 0)



ICE = (("ice", "uncommon", ice_fillet, (("arctic char", "uncommon"), ("icefish", "rare"), ("narwhal", "legendary"))),)
TAR = (("tar", "rare", more.tar_fillet, (("tar tadpole", "common"), ("bonefish", "uncommon"), ("oilfin", "rare"), ("skull crab", "rare"), ("pitch drake", "legendary"))),
       ("jungle", "rare", more.jungle_fillet, (("lungfish", "common"), ("piranha", "uncommon"), ("nautiloid", "uncommon"), ("dunkleosteus", "epic"), ("plesiosaur", "legendary"))))


WRECK = (("wreck", "uncommon", lambda cv: __import__("lily_pirate_sea").wreck_fillet(cv), ()),)      # its fish: lily_pirate_sea.py


WATERS = (  # name, how often, pond, fillet, fish as (name, rarity)
    ("river", "common", river_fillet, (("minnow", "common"), ("trout", "uncommon"), ("clockwork fish", "epic"), ("golden dragon carp", "legendary"))),
    ("lake", "common", lake_fillet, (("perch", "common"), ("pike", "rare"), ("koi", "epic"), ("spirit koi", "epic"))),
    ("ocean", "uncommon", ocean_fillet, (("sardine", "common"), ("sea_bass", "common"), ("crab", "uncommon"), ("pufferfish", "rare"), ("clownfish", "rare"), ("blue tang", "rare"), ("shy shark", "epic"))),
    ("swamp", "uncommon", swamp_fillet, (("mudskipper", "common"), ("catfish", "uncommon"), ("eel", "rare"), ("mossback", "epic"))),
)


STRANGE = (
    ("cave", "rare", cave_fillet, (("blind cavefish", "uncommon"), ("glow shrimp", "rare"))),
    ("deepwater", "rare", deep_fillet, (("squid", "rare"), ("coelacanth", "rare"), ("lantern ray", "rare"), ("anglerfish", "epic"))),
    ("lava", "epic", lava_fillet, (("ember crab", "rare"), ("lava eel", "epic"))),
    ("slime", "epic", slime_fillet, (("gloop fish", "uncommon"), ("jellyfin", "rare"))),
)


def sheet(path, waters):
    bg, ink = "3b4354", (236, 226, 207, 255)
    block = 240
    img = np.zeros((block * len(waters), 1960, 4), dtype=np.uint8)
    img[...] = (*rgb(bg), 255)
    words = []
    for i, (water, often, fillet, kinds) in enumerate(waters):
        top = i * block
        img[top:top + 2] = (*rgb("8a93a8"), 255)
        words.append((16, top + 10, f"{water.upper()}  ({often})"))
        lf.over(img, lf.big(cut(fillet, 16, 16), 6), 16, top + 40)
        words.append((16, top + 142, f"{water} fillet"))
        x = 160
        for name, rarity in kinds:
            lf.over(img, lf.big(picture(name), 4), x, top + 40)
            words.append((x, top + 210, f"{name} ({rarity})"))
            x += 250
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, y, text in words:
        d.text((x, y), text, fill=ink)
    im.save(path)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    write_parts(sys.argv[1])
    if "--sheet" in sys.argv:
        for name, waters in (("waters_sheet.png", WATERS), ("waters_strange_sheet.png", STRANGE), ("waters_desert_sheet.png", DESERT), ("waters_mystic_sheet.png", MYSTIC), ("waters_ice_sheet.png", ICE), ("waters_tar_sheet.png", TAR)):
            sheet(os.path.join(sys.argv[1], name), waters)
            print("wrote", os.path.join(sys.argv[1], name))
