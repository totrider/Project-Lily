"""Nap-size plushies: the small version of each plushie that sits in the gap between Lily's cheek and the tuck of her tail
while she naps. In the game each is one picture of only the pixels that show (write, called by lily_anim.py), laid over
the sleeping frames.
Usage: python -I lily_nap_plush.py <out.png>      draws the review sheet

The gap is 13-14 art px wide, and her tail covers the bottom five rows or so, so what tells one from another (face, ears,
crest) is in the top ten rows. Her tail and the blanket are never changed for a plushie (the user's rule).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_plush_odd
import lily_plush_soft
import lily_nap as n

SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sprites", "lily")
CENTRE, LIFT = 50, 4          # the plushie's middle column on the nap canvas; its bottom is LIFT rows above the ground


def art(rows, pal):
    w = max(len(r) for r in rows)
    a = np.zeros((len(rows), w, 4), dtype=np.uint8)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != ".":
                a[y, x] = tuple(int(pal[c][i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    return a


def sym(rows, pal):
    """Rows given as the left half with the middle column (7 characters), mirrored to 13."""
    return art([r + r[:-1][::-1] for r in rows], pal)


MINI = {}          # find id -> picture

MINI["dragon_toy"] = art([
    "..k.......k..",
    ".kok.....kok.",
    ".koOkkkkkOok.",
    "..kLLLPLLLk..",
    ".kLLPPPPPLLk.",
    ".kPkkPPPkkPk.",
    ".kPkwPPPkwPk.",
    ".kPLLLLLLLPk.",
    "..kLdLLLdLk..",
    "k..kkLLLkk..k",
    "okkPPPPPPPkko",
    "kookPLLLPkook",
    ".kkPPLLLPPkk.",
    "..kPPPPPPPk..",
    "...kkkkkkk...",
], {"k": "2a1147", "P": "8a4fd0", "L": "c59af0", "d": "4a2080", "o": "f5a623", "O": "ffd05a", "w": "ffffff"})

MINI["plush_bigbird"] = art([
    ".....kk......",
    "....kYyk.....",
    "...kkyykkk...",
    "..kYYYyyyyk..",
    ".kYYyyyyyyyk.",
    ".kyywbyywbyk.",
    ".kyybbyybbyk.",
    ".kyyyooooyyk.",
    "kkyyyyooyyykk",
    "kyyyyyyyyyyyk",
    "kydyyyyyyydyk",
    ".kdyyyyyyydk.",
    "..kddyyyddk..",
    "...kkkkkkk...",
], {"k": "6a4a10", "Y": "fff6a8", "y": "ffd93a", "d": "e0a820", "o": "f07a1a", "b": "2a4aa8", "w": "ffffff"})

MINI["plush_diver"] = art([
    "....sssss....",
    "..sskkskkss..",
    ".skGGksggkks.",
    ".kGyyGsgyydk.",
    "skGyoGsgyodks",
    "kGggkkkkkggdk",
    "kyykkyyykkyyk",
    "kyogkyyokgyok",
    "kgggkkkkkgddk",
    "kggyygsgyyddk",
    ".kgyogsgyodk.",
    ".kssssssssSk.",
    "kBBkBBbbbkbbk",
    "kBBBBBbbbbbbk",
    ".kkkkkkkkkkk.",
], {"k": "281408", "G": "c89458", "g": "8c5c30", "d": "5c381c", "y": "fcd832", "o": "d8a414", "s": "a8b4c4", "S": "707c90", "B": "a07a58", "b": "74543c"})

MINI["plush_diver_welder"] = art([
    "....kkkkk....",
    "..kkGGsssskk.",
    ".kGGsssssddk.",
    ".kGskkkkksdk.",
    "kGskwyyyykddk",
    "kccccccccccck",
    "kGskyyyyykddk",
    "kGskyyyyokddk",
    "kccccccccccck",
    "kssdkkkkkdddk",
    ".krdcccccdrk.",
    ".kkrcCCCcrkk.",
    "kBrkBkbkbkrbk",
    "kBBBBkbkbbbbk",
    ".kkkkkkkkkkk.",
], {"k": "1c1a26", "G": "dce4ee", "s": "a8b4c4", "d": "707c90", "c": "b8803c", "C": "f0c878", "w": "fff8c0", "y": "fcd832", "o": "d8a414", "r": "a81c22", "B": "a07a58", "b": "74543c"})

MINI["plush_diver_sister"] = art([
    "....kkkkk....",
    "..kkGGssdkkPP",
    ".kGGsssssdkpP",
    ".kGcccccsdkm.",
    "kGccRRRccsdkm",
    "kGcRwRRRcsdkm",
    "kscRRRRrcddPP",
    "kscRRRrrcddpP",
    "kssccrrccddkm",
    ".kssccccdddkm",
    ".kkddddddkkm.",
    "..kcCCCCckPP.",
    ".wwkBBBbkwpP.",
    ".wwkkWkkkww..",
    "..kkBBBbkkk..",
], {"k": "1c1a26", "G": "8c8a94", "s": "5c5a68", "d": "3e3c4a", "c": "b8803c", "C": "f0c878", "R": "ff4a3c", "r": "a81c22", "w": "f0eef2", "W": "f0eef2", "m": "783038",
    "P": "ffc8d8", "p": "f07898", "B": "925a30", "b": "643818"})

MINI["plush_cube"] = art([
    ".kkkkkkkkkkk.",
    "kGGGkLLLkGGGk",
    "kGgkLLLLLkgGk",
    "kGkLLLLLLLkGk",
    "kkLLppLppLLkk",
    "kLLpPPpPPpLLk",
    "kLLpPPPPPpLLk",
    "kkLLpPPPpLLkk",
    "kGkLLpPpLLkGk",
    "kGgkLLpLLkgGk",
    "kGGgkLLLkgGGk",
    "kGGGGkkkGGGGk",
    ".kkkkkkkkkkk.",
], {"k": "2c2f38", "G": "8b90a0", "g": "636878", "L": "eceef4", "p": "ff9ac0", "P": "ff6aa0"})

MINI["plush_bandicoot"] = sym([
    ".k....d",
    "kok..dd",
    "kpok.kd",
    ".kookoo",
    "..koooo",
    ".kowgoo",
    ".koggoo",
    "kooccnn",
    ".kcwwww",
    "..kcccc",
    "kookooo",
    ".kkobbb",
    "...kbbb",
    "...kddk",
], {"k": "5a2c0a", "o": "f59a2a", "p": "ff9a9a", "d": "8a4a20", "w": "ffffff", "g": "2f8a3a", "c": "fbe6c0",
    "n": "2a1408", "b": "3a7ad8"})

MINI["plush_cactus"] = art([
    ".....y.y.....",
    "....kyyyk....",
    "...kLLLLGk...",
    "...kLGGGGk...",
    "kk.kGnGnGk...",
    "kLkkGnGnGk...",
    "kGGGGGGGGk.kk",
    ".kkkGGnnGkkGk",
    "...kGGnnGGGGk",
    "...kGyGGGkkk.",
    "...kGGGGyk...",
    "..kGGdddGk...",
    "..kGGk.kGGk..",
    "..kkk...kkk..",
], {"k": "1e4a14", "G": "6cc03c", "L": "b8ec78", "n": "2a1414", "y": "ffe34a", "d": "4a9028"})

MINI["plush_cat"] = sym([
    ".k..ddd",
    "kck.ddd",
    "kpckddd",
    "kcccddd",
    ".kccccc",
    "kcccccc",
    "kcbwccc",
    "kcbbccc",
    ".kccttp",
    "..kkttt",
    ".krrrry",
    ".kcccww",
    ".kccwww",
    "..kkkkk",
], {"k": "6a4428", "c": "f6e4c4", "d": "8a5428", "p": "ff8aa0", "b": "2a64d8", "w": "ffffff", "t": "d8b48a",
    "r": "d8463a", "y": "ffd23a"})

MINI["plush_cavebug"] = sym([
    ".kk....",
    ".kGk...",
    "..kk...",
    "...kttt",
    "..ktttt",
    ".kttmmm",
    ".ktmnwm",
    "ktkmmmw",
    "ktkLLLL",
    "kk.LGGG",
    ".ktkGdG",
    "..kkGGG",
    "...kkkk",
    ".......",
], {"k": "3a200c", "G": "6cc82a", "L": "c8ff6a", "t": "c89050", "m": "8a5428", "n": "1a0c04", "w": "f6e8c8",
    "d": "3a7a14"})

MINI["plush_clover_frog"] = sym([
    "...kk..",
    ".kkppkk",
    "kppkppp",
    "kPpppyp",
    ".kkkppp",
    ".kLLkkk",
    "kLnwLLL",
    "kLnnGGG",
    "kpGGGGG",
    "kGdGGGG",
    "kGGdddd",
    ".kGGGcc",
    "kGGkGcc",
    "kkkkkkk",
], {"k": "12341c", "G": "78c650", "L": "a0de70", "d": "388434", "p": "ea78a4", "P": "ffbcd4", "y": "ffdc58",
    "n": "1c0810", "w": "ffffff", "c": "f4e4b8"})

MINI["plush_creeper"] = sym([
    ".kkkkkk",
    ".kLGGGG",
    ".kGGLGG",
    ".kGnnGG",
    ".kGnnGG",
    ".kGGGnn",
    ".kGGnnn",
    ".kLGnnn",
    ".kGGnGG",
    ".kkkkkk",
    "...kGLG",
    "...kGGG",
    "..kdddd",
    "..kkkkk",
], {"k": "1e4a14", "G": "62bc44", "L": "a8e880", "n": "1c0c10", "d": "3a8a28"})

MINI["plush_ember_salamander"] = art([
    "....y.y......",
    "...kyyyk.....",
    "..kkyoykk....",
    ".kCCCCCCCk...",
    ".kOOOOOOOk...",
    "kOnwOOOnwOk..",
    "kOnnOOOnnOk.y",
    "kRROOOOORRkyk",
    ".kRnnnnnRk.yk",
    "..kkRRRkk.yyk",
    "..kOccccOkoy.",
    ".kOOccccOOok.",
    ".kOOkccOOkk..",
    "..kkk..kk....",
], {"k": "4c0e10", "O": "ee5a36", "C": "fa8054", "R": "c83424", "n": "1c0810", "w": "ffffff", "y": "ffbe30",
    "o": "ffdc58", "c": "ffe6ac"})

MINI["plush_fangbunny"] = sym([
    "..kk...",
    ".kwpk..",
    ".kwpk..",
    ".kwpk..",
    ".kwwkkk",
    "kwwwwww",
    "kwnnwww",
    "kwwrrww",
    "kwwrwwp",
    "kgwwnnn",
    ".kgwwfw",
    ".kwgwww",
    ".kwwkgg",
    "..kkkkk",
], {"k": "5a5670", "w": "f4f2f8", "g": "c4c0d0", "p": "ff8aa8", "r": "e8302a", "n": "3a1018", "f": "ffffff"})

MINI["plush_fluffball"] = sym([
    "......k",
    ".....km",
    "...kkmm",
    "..kmmtt",
    ".kmwwwm",
    ".kmwpPm",
    "kmmwPPm",
    "kmmmwwm",
    "kmddddn",
    ".kmdddd",
    ".kgmddd",
    "..kmmmm",
    "..kGGkm",
    "...kkkk",
], {"k": "34180a", "m": "96582c", "t": "c8925a", "d": "6a3a1a", "w": "ffffff", "p": "9a2ac0", "P": "4a0c68",
    "n": "2a0c04", "g": "6cc83a", "G": "6cc83a"})

MINI["plush_frogfish"] = sym([
    "....koo",
    ".kkkkko",
    "kyyyykt",
    "kyyyyyk",
    "kyynyyk",
    "kyynyyk",
    "kyyyyyk",
    ".kkkktt",
    ".knnwnw",
    "..knnpp",
    ".kTTttt",
    "kotktcc",
    "okkTTcc",
    "oo.kook",
], {"k": "0c4a3a", "y": "ffd82a", "t": "2ab88a", "T": "1a8066", "o": "e8701a", "n": "2a0c10", "w": "ffffff",
    "p": "ff7a9a", "c": "f6e6c0"})

MINI["plush_gull"] = art([
    ".....kkk.....",
    "....kwwwk....",
    "...kwwwwwk...",
    "...kwnwwwk...",
    "yyyyyoowwk...",
    "YYYYYyywwk...",
    "kkk.kkwwwk...",
    "...kwwwwwwk..",
    "..kgkwwwwkgk.",
    ".kgggwwwwgggk",
    "kggkwwwwwkggk",
    "kk.kgwwwgk.kk",
    "....kkkkk....",
    "...oo...oo...",
], {"k": "4a5268", "w": "f8f8fc", "g": "a8b2c4", "n": "101420", "o": "f08020", "y": "ffe890", "Y": "e0a830"})

MINI["plush_hen"] = art([
    "...rr........",
    "..rrrr.......",
    "..kwwwk......",
    ".kwnwwwk..kk.",
    "ookwwwwk.kwk.",
    ".okwwwwkkwwk.",
    "..rkwwwkwwwwk",
    "..rkwwwwwwgwk",
    "...kwwwwwwwgk",
    "...kwgggwwwk.",
    "...kwwwwwwgk.",
    "....kgwwwgk..",
    ".....kkkkk...",
    ".....o...o...",
], {"k": "5a5668", "w": "f8f6fa", "g": "c6c2ce", "r": "d82a24", "o": "f08020", "n": "141018"})

MINI["plush_hugger"] = sym([
    "....kkk",
    "..kkhhh",
    ".khhhhk",
    ".khhhhh",
    "khhtttk",
    "bbkhkhh",
    "BbkhkhH",
    "BbkrkhH",
    "BbkRkrr",
    "BkkckRR",
    "Bk..kcc",
    "Bk...kk",
    "Bk.....",
    "k......",
], {"k": "3c2414", "h": "f2dab0", "H": "e2be8c", "t": "cca06c", "b": "7c2a28", "B": "441418", "r": "de8c74", "R": "a84840", "c": "180608"})

MINI["plush_leaper"] = sym([
    "...kk..",
    ".k.khk.",
    "khkkhhk",
    "khhkhhh",
    ".kkeeeh",
    "kkkeweh",
    "khheeeh",
    ".kkhhht",
    "kkkkhht",
    "khhkttt",
    ".kksshh",
    ".ksssht",
    ".kssstt",
    "..kkkkk",
], {"k": "4a2810", "h": "f0d49a", "t": "c89050", "e": "141018", "w": "ffffff", "s": "a87848"})

MINI["plush_cosmonaut"] = sym([
    ".kkk...",
    "kttkkkk",
    "ktbtttt",
    ".kttttt",
    ".kttttt",
    ".kttett",
    ".kttttw",
    ".kTtwwn",
    "..kTwww",
    "kkkkTTT",
    "kookkkk",
    "ktookoO",
    ".kkkooO",
    "..kkkkk",
], {"k": "4a2614", "t": "d8b484", "T": "b48a5c", "b": "a87848", "w": "f4e6c4", "n": "20141a", "e": "141018", "o": "ea7c28", "O": "b85218"})

MINI["plush_imp"] = sym([
    ".c.....",
    ".kc....",
    "..kckkk",
    "..kkRRR",
    ".kRRwww",
    ".kRwwGG",
    ".kRwGGn",
    "kRRwwGG",
    "kRRRwww",
    "kRwnwnw",
    "krknnnn",
    ".krnnpp",
    "..krrrr",
    "...kkkk",
], {"k": "4a0808", "R": "e83a30", "r": "a81c20", "c": "f6e4c0", "w": "ffffff", "G": "5cb83a", "n": "200608",
    "p": "ff7a9a"})

MINI["plush_lootimp"] = art([
    ".........kk..",
    "........kyyk.",
    "k.kkkk.kkrrk.",
    "GkkLLGkktttk.",
    "kGGLGGGGkttk.",
    ".kGyGGyGkttTk",
    "..kGGGGkttttk",
    "..kGnwnktnntk",
    "...kGGkttttTk",
    "..kgbbbkttTTk",
    "..kyyyykTTTk.",
    "..kbbbkkkkk..",
    "..kdk.kdk....",
    ".............",
], {"k": "2a3a10", "G": "86b83c", "L": "bce070", "y": "ffd83a", "n": "24100a", "w": "ffffff", "t": "c8a058",
    "T": "96743a", "r": "d8302a", "b": "8a5a24", "g": "6a9a2a", "d": "5a3a14"})

MINI["plush_moogle"] = art([
    "........krrk.",
    "........krrrk",
    ".k.....k.krk.",
    "kwk...kwk....",
    "kwwkkkwwk....",
    "kwwwwwwwwk...",
    "kwnnwwwnnk...",
    "kwwwwpwwwk...",
    "vkwwpppwwkv..",
    "vvkggwggkvv..",
    "vvvkwwwkvvvv.",
    ".vkwwgwwkvv..",
    "..kwwkwwk....",
    "...kk.kk.....",
], {"k": "4a3c64", "w": "faf8fc", "g": "c8c4d6", "r": "e8302a", "p": "ff8ab0", "n": "2a0c14", "v": "8a56d0"})

MINI["plush_night_dragon"] = sym([
    ".h.....",
    ".kh..h.",
    "..khkkk",
    "h.kmmmm",
    "kkmmmmm",
    "gkmEEmm",
    "ggkmmmm",
    "ggkmnmm",
    "gkgkmmm",
    "gk.kkkk",
    "k.kmdmd",
    "..kmmdd",
    "..kmkmm",
    "..kk.kk",
], {"k": "14121c", "m": "46424f", "d": "6a6676", "g": "7c7a8a", "h": "a8a6b4", "E": "d24af0", "n": "0a0810"})

MINI["plush_shyghost"] = sym([
    "....kkk",
    "..kkwww",
    ".kwwwww",
    ".kwkwkw",
    "kwkwkww",
    "kwkkkww",
    "kwwkwww",
    "kkwwwww",
    "wkwpwnn",
    "kwwwwnp",
    "kgwwwww",
    ".kggwww",
    "..kkggg",
    "....kkk",
], {"k": "5c586c", "w": "f8f6fa", "g": "c4c0ce", "p": "ff9ab4", "n": "2c0c14"})

MINI["plush_tide_turtle"] = sym([
    "....kkk",
    "..kkLLL",
    ".kLLttt",
    ".kttttt",
    "kttwnt" "t",
    "kttnntt",
    "ktpttdd",
    ".kttttt",
    "..kkddd",
    ".bkdsyd",
    "bbktyys",
    "bkktsyy",
    ".kttksy",
    ".kkkkkk",
], {"k": "0c3c48", "t": "54d4c4", "L": "88ead8", "d": "209490", "n": "1c0810", "w": "ffffff", "p": "f898bc",
    "b": "3864cc", "s": "b09458", "y": "fcf2d2"})

MINI["plush_toothchest"] = sym([
    "..kkkkk",
    ".kLLLLy",
    "kLmnwLy",
    "kmmnnmy",
    "kmmmmmy",
    "kyyyyyy",
    "kwnwnwn",
    "knnnnpp",
    "knwnwPP",
    "kcccyPP",
    "kmmcyPP",
    "kmmcyyP",
    "kmmcymm",
    "kkkkkkk",
], {"k": "3a1c08", "m": "a8682c", "L": "d89c5c", "y": "ffd030", "n": "24080c", "w": "ffffff", "p": "ff8ab0",
    "P": "f06a98", "c": "f8e4a0"})

MINI["plush_turret"] = art([
    ".........kk..",
    "....kkk.kk...",
    "...kwwwk.....",
    "..kwwkwgk....",
    "..kwwkggk....",
    ".kwwwkgggk...",
    ".kwwrrrggk...",
    ".kwwrRrggk...",
    ".kwwwkgggk...",
    "..kwwkggk....",
    "..kgwkggk....",
    "...kkkkk.....",
    "..kk.k.kk....",
    ".kk..k..kk...",
], {"k": "24242e", "w": "f2f2f6", "g": "aeb0bc", "r": "d8302a", "R": "ff8a6a"})


# ------------------------------------------------------------------ on her
def pose(picture=None, **kw):
    """The sleeping pose with `picture` painted after the blanket and before her tail, so the tail lies across it."""
    lay = n.lay_tail

    def under(px, tail_, x_edge, mat, trim):
        if picture is not None:
            h, w = picture.shape[:2]
            n.blit(px, picture, CENTRE - w // 2, n.GR + 1 - LIFT - h)
        lay(px, tail_, x_edge, mat, trim)

    n.lay_tail = under
    try:
        return n.pose_loaf(**kw)
    finally:
        n.lay_tail = lay


# ---- the twelve animals of the Chinese calendar (lily_zodiac.py): what tells them apart is above the ribbon (r) -------------------
YEAR_K = {"r": "dc3434", "g": "fac83c", "w": "ffffff", "e": "2a2430"}


def year(name, rows, pal, whole=False):
    MINI["plush_year_" + name] = (art if whole else sym)(rows, {**YEAR_K, **pal})


year("rat", [
    ".kkkk..", "kLLbbk.", "kLpppkk", "kLpppLL", "kbpLLLb", ".kkLbbb", ".kbwebb", ".kbeebb", ".kbbbww", "..kbwwp", "...kwwk", ".kkrrrr", "kbbkbwg", "kbbkwww", ".kkkkkk",
], {"k": "343a50", "L": "d3d8e6", "b": "a2a9bf", "p": "f0a0ac"})
year("ox", [
    "kk.....", "khk....", "khhkkmm", ".khhhmm", ".kkkbmm", "kbbbbbb", "kkbwebb", ".kbeebb", ".kccccc", ".kckccc", ".kccccg", ".kkrrrr", "kbbkbcg", "kbbkccc", ".kkkkkk",
], {"k": "261610", "b": "76503a", "m": "3c2c2a", "h": "f0dcae", "c": "f0dcae"})
year("tiger", [
    ".kkk...", "kowok..", "kowoook", "koooeee", ".koeooe", "kooooee", "keoweoe", ".koeeoo", "keowwwp", "koowwwp", ".kkwwek", "..krrrr", "kookowg", "koekwww", ".kkkkkk",
], {"k": "5a2a0a", "o": "f5962e", "p": "c4707e"})
year("rabbit", [
    "..kk..kkkk...", ".kbpk.kbbbbk.", ".kbpkkbppkbbk", ".kbpkkbpkkpbk", "..kbbbbbk.kpk", ".kbbbbbbbkkbk", ".kbwebbwebkk.", ".kbeebbeebk..",
    ".kbbwppwbbk..", ".kpwwkwwwpk..", "..kkwwwwkk...", "..krrrrrrk...", ".kbbkwgwkbbk.", ".kbbkwwwkbbk.", "..kkkkkkkkk..",
], {"k": "6a5038", "b": "ecd6bc", "p": "f0a0ac"}, True)
year("dragon", [
    "ky.ky..", ".kyyk.r", "..kykrr", "krkgGGG", "rrkGGGG", "krkweGG", "rrkeeGG", "kryGGGG", ".kyGGkG", "kyyGGGG", ".kkGkkk", "..krrrr", ".kGkyyg", ".kGkyyy", "..kkkkk",
], {"k": "0c3a30", "G": "3cb07c", "g": "fac83c", "y": "fac83c"})
year("snake", [
    "...kkkk", "..kLLLL", ".kLLLLy", ".kLgggg", "kggwegg", "kggeegg", "kgggggg", ".kgyyyy", "..kkkkr", "...kggr", "..krrrr", ".kkgggg", "kggyggy", "kgykygg", ".kkkkkk",
], {"k": "26440e", "L": "d8f08c", "g": "94c848", "y": "f8e6a0"})
year("horse", [
    "..kk.kk.kk...", ".kbbkmmmbbk..", ".kbbmmmmbbkk.", ".kbbbmmbbbmmk", ".kbbbwwbbbmmk", ".kbwebwbwemmk", ".kbeebwbeemmk", "..kbbbwbbkmmk",
    "..kccccckkmmk", "..kckckck.mmk", "..kccccck.kk.", "..krrrrrk....", ".kbbkbgbkbbk.", ".kbbkbbbkbbk.", "..kkkkkkkkk..",
], {"k": "36180e", "b": "ac5c34", "m": "3c2c2a", "c": "f6c89c"}, True)
year("goat", [
    ".kkkk..", "khhhhkk", "khkkhbb", "khk.kbb", "khkkkbb", ".kkbbbb", "kbbwebb", ".kkeebb", "..kbbbb", "..kbbbp", "...kbhh", "..krrhh", ".kbkbbh", ".kbkbbb", "..kkkkk",
], {"k": "6c6054", "b": "fbf6ec", "h": "e4c888", "p": "f0a0ac"})
year("monkey", [
    ".....kk", "...kkbb", "..kbbbb", "..kbbbb", "kkbffbb", "kfbffff", "kfkweff", "kkbeeff", ".kbffff", "..kffkk", "...kfff", "..krrrr", ".kbkbfg", ".kbkfff", "..kkkkk",
], {"k": "2c180a", "b": "8a5a34", "f": "f6c89c"})
year("rooster", [
    "....kk..kkk..", "..kkrrkktttk.", "..krrrrkkkttk", "..kkrrkkrrkkk", ".kyyyyyykkrrk", ".kyweyweyktkk", ".kyeeyeeykktk", ".kyyoooyyktkk",
    ".kyooooyyktk.", "..kyrryykkk..", "..kyrryyk....", ".krrrrrrrk...", "kyyyygyyyyk..", "kyyyyyyyyyk..", ".kkkkkkkkk...",
], {"k": "5e3a0e", "y": "f2bc4c", "o": "f5962e", "t": "1f7c78"}, True)
year("dog", [
    "...kkkkkkk...", "..kpwwwwwpk..", ".kpwwwwbbbpk.", "kppwwwwbbbppk", "kppwwwwbbbppk", "kppwewwbweppk", "kppeewwbeeppk", "kppwwwwwbbppk",
    "kppwweeewwppk", ".kkwwweewwkk.", "..kkwwpwwkk..", "..krrrrrrrk..", ".kwwkwgwkwwk.", ".kwwkwwwkwwk.", "..kkkkkkkkk..",
], {"k": "34190a", "w": "f8eed8", "p": "9c6234", "b": "b4783c"}, True)
year("pig", [
    ".kkk...", "kpPPkkk", "kpPPPPP", ".kPPPPP", ".kpPPPP", "kpweppp", "kpeeppp", "kqpqqqq", "kqqPPkP", ".kpqPkP", "..kqqqq", "..krrrr", ".kpkpwg", ".kpkwww", "..kkkkk",
], {"k": "743444", "P": "ffd8dc", "p": "f8a8b4", "q": "f0889c"})


def visible(picture):
    """The pixels of `picture` that show on the sleeping pose (her head, hands and tail lie over some of it): the pose with
    them in, and everything else clear. Found by drawing it twice in two flat colours: where the two differ, it shows."""
    marks = []
    for colour in ((255, 0, 255), (0, 255, 0)):
        flat = picture.copy()
        flat[picture[..., 3] > 0, :3] = colour
        marks.append(pose(flat))
    out = pose(picture)
    out[(marks[0] == marks[1]).all(axis=-1)] = 0
    return out


def matched(small, big):
    """The small one in the big one's colours: each of its colours becomes the nearest one the big drawing uses, no two the same,
    the commonest choosing first. Its shape stays as it is."""
    out = small.copy()
    on = small[..., 3] > 0
    have = [tuple(int(v) for v in c) for c in np.unique(big[big[..., 3] > 0][:, :3], axis=0)]
    mine, count = np.unique(small[on][:, :3], axis=0, return_counts=True)
    for c in mine[np.argsort(-count, kind="stable")]:
        c = [int(v) for v in c]
        best = min(have, key=lambda h: 2 * (h[0] - c[0]) ** 2 + 4 * (h[1] - c[1]) ** 2 + 3 * (h[2] - c[2]) ** 2)
        have.remove(best)
        out[on & (small[..., :3] == c).all(-1), :3] = best
    return out


for _id, _draw in {**lily_plush_soft.SOFT, **lily_plush_odd.ODD}.items():
    MINI[_id] = matched(MINI[_id], _draw())


def write(out_dir):
    """napplush_<find id>_00.png for every plushie, cut to what shows. Returns {id: (x, y)}: where its top-left corner is
    on the nap canvas."""
    at = {}
    for id_, picture in MINI.items():
        im = Image.fromarray(visible(picture), "RGBA")
        box = im.getbbox()
        im.crop(box).save(os.path.join(out_dir, f"napplush_{id_}_00.png"))
        at[id_] = (box[0], box[1])
    return at


def sheet(path):
    S, G, COLS = 5, 2, 6
    bg, ground, ink = (150, 190, 225, 255), (70, 78, 96, 255), (20, 24, 36, 255)
    crop = (12, n.GR - 36, 80, n.GR + 3)
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    full_w = 25 * S
    cell_w, cell_h = cw * S + 12, ch * S + 20
    rows = (len(MINI) + COLS - 1) // COLS
    im = Image.new("RGBA", (COLS * cell_w + 12, rows * cell_h + 3 * ch * G + 40), bg)
    d = ImageDraw.Draw(im)

    def put(px, x, y, s):
        d.rectangle([x, y + (n.GR + 1 - crop[1]) * s, x + cw * s, y + ch * s], fill=ground)
        im.alpha_composite(Image.fromarray(px, "RGBA").crop(crop).resize((cw * s, ch * s), Image.NEAREST), (x, y))

    ids = sorted(MINI)
    for i, id_ in enumerate(ids):
        x, y = 8 + (i % COLS) * cell_w, 8 + (i // COLS) * cell_h
        put(pose(MINI[id_]), x, y, S)
        full = Image.fromarray(n.bbox(np.array(Image.open(os.path.join(SPRITES, f"find_{id_}_00.png")).convert("RGBA"))), "RGBA")
        full = full.resize((full.width * 2, full.height * 2), Image.NEAREST)        # the full-size one, to compare
        im.alpha_composite(full, (x + cw * S - full.width - 2, y))
        d.text((x + 2, y + ch * S + 4), id_.replace("plush_", "").replace("_", " "), fill=ink)
    y0 = 16 + rows * cell_h
    d.text((8, y0 - 6), "Game size", fill=ink)
    for i, id_ in enumerate(ids):
        put(pose(MINI[id_]), 8 + (i % 8) * (cw * G + 10), y0 + 8 + (i // 8) * (ch * G + 6), G)
    im.save(path)


if __name__ == "__main__":
    sheet(sys.argv[1])
