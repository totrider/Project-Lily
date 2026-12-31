"""Facial expressions for Lily's front head: a review sheet.
Usage: python -I lily_faces.py <out_dir>   -> faces_sheet.png (front head) and faces_side_sheet.png (side view):
every expression enlarged, with a game-size copy beside it

Each face starts from the head without eyes and mouth (lily_base2.draw_head with eyes="none", mouth="none") and gets:
  eyes   per side: ("gen", state)   the head generator's own eye (open / half / closed / squint / wide)
                   ("eye", {...})   an open eye built here: gaze, lids, pupil size (see eye())
                   ("art", name)    a small pixel drawing from EYE_ART
  mouth  a name from MOUTHS (pixel drawings), or ("gen", name) for the generator's own
  extras names from EXTRAS (blush, sweat drop, tear, ...)
Pixel drawings are rows of letters, one letter per pixel (see PAL); "." leaves the pixel alone.
All coordinates are canvas pixels of the 72x128 front view; the left eye is drawn and mirrored for the right one.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_base2 as lb

W, H = lb.W, lb.H
PAL = {
    "K": "2a1014",                                   # ink
    "W": "ffffff", "F": "fffaf2", "w": "e6d6cc",     # eye white, tooth, shaded white
    "G": "7be89a", "g": "2fb860", "d": "1b7d42",     # iris
    "R": "d9432e", "h": "ee6a4d", "r": "b2332a", "o": "6a1c1c",   # skin
    "M": "7a2530", "m": "5a1a24",                    # mouth line, inside of the mouth
    "T": "ee7d93", "t": "c4566e",                    # tongue
    "B": "ff93a3",                                   # blush
    "S": "9fe0ff", "s": "55aee6",                    # sweat, tear
    "Y": "fff2a0", "U": "e0a93b",                    # sparkle, music note
    "X": "ff3340",                                   # anger mark
    "N": "4a3a40",                                   # nostril
}
PAL = {k: (*[int(v[i:i + 2], 16) for i in (0, 2, 4)], 255) for k, v in PAL.items()}


def put(px, x0, y0, rows, flip=False):
    """Paint a pixel drawing with its top-left at (x0, y0); flip mirrors it about the head's middle."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = x0 + i, y0 + j
            if flip:
                x = W - 1 - x
            if 0 <= x < W and 0 <= y < H:
                px[y, x] = PAL[ch]


# ---------------------------------------------------------------------------------------------- eyes
OPEN = {40: (29, 31), 41: (28, 32), 42: (27, 34), 43: (27, 34), 44: (28, 33), 45: (29, 32)}       # row -> first, last column
WIDE = {40: (28, 33), 41: (27, 34), 42: (27, 34), 43: (27, 34), 44: (27, 34), 45: (27, 34), 46: (28, 33)}
ARCH = [(29, 38), (30, 38), (31, 38), (28, 39), (29, 39), (30, 39), (31, 39), (32, 39),       # her brow as drawn, and
        (28, 40), (32, 40), (33, 40), (27, 41), (33, 41)]                                       # the lid's corners
ARCH_WIDE = [(28, 38), (29, 38), (30, 38), (31, 38)] + [(x, 39) for x in range(27, 34)] + [(26, 40), (34, 40)]


def eye(px, right, gaze=(0, 0), top=(40, 40), bot=(46, 46), wide=False, pupil=(2, 3), iris=(2.6, 3.3), hl=True,
        arch=True, thick=1, low_line=None, shine=()):
    """An open eye. gaze = (x, y) in screen pixels (x < 0 looks to the viewer's left; (0, 0) is the base sprite's own look).
    top / bot = (outer, inner) rows: the first and the last row left open (a lowered or raised lid, slanted when they differ).
    thick = thickness of the lowered lid's line; arch=False drops the lash arch (the slanted lid then reads as a brow).
    low_line = palette letter of a line under a raised lower lid. shine = extra highlight pixels, relative to the iris centre."""
    opening = WIDE if wide else OPEN
    lx = -gaze[0] if right else gaze[0]              # in the left eye's own coordinates: + is towards the nose
    cxi, cyi = 31 + lx, 42.5 + gaze[1]
    plus = lx >= 0                                   # the pupil sits on the side of the iris she looks to
    pw, ph = pupil
    py0 = int(round(cyi - ph / 2 + 0.01)) if ph != 3 else 42 + gaze[1]
    cells = {}
    for y, (x0, x1) in opening.items():
        for x in range(x0, x1 + 1):
            u = (x - 27) / 7.0
            t = int(round(top[0] + (top[1] - top[0]) * u))
            b = int(round(bot[0] + (bot[1] - bot[0]) * u))
            if y > b:
                if low_line and y == b + 1:
                    cells[(x, y)] = low_line
                continue
            if y < t:
                if y >= t - thick:
                    cells[(x, y)] = "K"
                continue
            c, r = x - cxi, y - cyi
            s = c if plus else -c
            in_iris = (c / iris[0]) ** 2 + (r / iris[1]) ** 2 <= 1
            if 0 <= s < pw and py0 <= y < py0 + ph:
                ch = "K"
            elif in_iris:
                if s >= pw or (y >= py0 + ph and s >= 0):
                    ch = "d"
                elif hl and y == py0 - 1 and 0 <= s < pw:
                    ch = "W"
                else:
                    ch = "G"
            else:
                ch = "w" if (x == 34 or y == max(opening)) else ("F" if y >= 43 and x >= 28 else "W")
            cells[(x, y)] = ch
    if hl and py0 - 1 < min(opening):                # no room above the pupil: the highlight goes on its top corner
        cells[(int(cxi) if plus else int(cxi) - pw + 1, py0)] = "W"
    for dx, dy in shine:
        cells[(int(cxi + (dx if plus else -dx)), int(round(cyi + dy)))] = "W"
    if arch:
        lowered = min(top) > 41
        for p in (ARCH_WIDE if wide else ARCH):
            if not (lowered and p[1] >= 40):      # under a lowered lid the open eye's corners would read as a second brow
                cells[p] = "K"
    for (x, y), ch in cells.items():
        px[y, W - 1 - x if right else x] = PAL[ch]


EYE_ART = {     # drawn for the left eye, top-left at (25, 37); mirrored for the right eye
    "gt": ["..........",          # > <  squeezed shut hard
           "..........",
           "..........",
           "..KK......",
           "....KKK...",
           "......KKK.",
           "......KKK.",
           "....KKK...",
           "..KK......"],
    "tight": ["..........",       # shut tight: a thick line with a crease at the outer corner
              "..........",
              "..........",
              "..........",
              "..........",
              ".K........",
              "..KKKKKKK.",
              ".K........"],
    "shut": ["..........",         # scrunched shut: a thick U
             "..........",
             "..........",
             "..........",
             "..........",
             "..K......K",
             "..KK....KK",
             "...KKKKKK.",
             "....KKKK.."],
    "spiral": ["..........",
               "..........",
               "...KKKKK..",
               "..KWWWWWK.",
               "..KWKKKWK.",
               "..KWKWKWK.",
               "..KWKWWWK.",
               "..KWKKKK..",
               "...KKKKK.."],
    "arc": ["..........",          # happy arcs  ^ ^
            "..........",
            "..........",
            "..........",
            "....KKKK..",
            "...KKKKKK.",
            "..KK....KK",
            "..K......K"],
    "flat": ["..........",         # unimpressed: a straight lid line, a sliver of eye under it
             "..........",
             "..........",
             "..........",
             "..........",
             "..KKKKKKKK",
             "..wGGKKdw.",
             "...wGddw.."],
}


def _head(eyes, state, mouth):
    """The generator's head as pixels, also while lb.FACE replaces it (the export sets that)."""
    saved, lb.FACE = lb.FACE, None
    try:
        return lb.draw_head(lb.HEAD_SCALE, eyes, "I4", state, mouth).px.copy()
    finally:
        lb.FACE = saved


def gen_head(state, _cache={}):
    if state not in _cache:
        _cache[state] = _head("E1", state, "none")
    return _cache[state]


def paint_eye(px, right, spec):
    kind, arg = spec
    if kind == "gen":            # copy the generator's eye for this half of the face
        src = gen_head(arg)
        xs = slice(36, 50) if right else slice(22, 36)
        px[36:48, xs] = src[36:48, xs]
    elif kind == "eye":
        eye(px, right, **arg)
    else:
        put(px, 25, 37, EYE_ART[arg], flip=right)
        if arg not in ("gt", "spiral"):      # these two reach up into the brow's rows
            put(px, 28, 38, [".KKK.", "KKKKK"], flip=right)


# ---------------------------------------------------------------------------------------------- mouths
MOUTHS = {      # name: (x of the left column, top row, rows)
    "smile_small": (32, 52, ["M......M",
                             ".MMMMMM."]),
    "smirk": (31, 51, [".........M",                   # one-sided, a fang showing
                       "........M.",
                       "MMMMMMMFM.",
                       "......mFm."]),
    "smirk_l": (31, 51, [".........M",                 # the same, mirrored
                         "........M.",
                         "MMMMMMMFM.",
                         "......mFm."], True),
    "tongue_corner": (32, 53, ["MMMMMMM.",
                               ".....TT.",
                               ".....tT."]),
    "grin": (30, 51, ["M..........M",
                      "MMMMMMMMMMMM",
                      ".KFFFFFFFFK.",
                      "..KFTTTTFK..",
                      "...KKKKKK..."]),
    "o_small": (34, 52, [".MM.",
                         "MmmM",
                         ".MM."]),
    "o": (33, 52, [".KKKK.",
                   "KmmmmK",
                   "KmmmmK",
                   ".KKKK."]),
    "flat": (32, 53, ["MMMMMMMM"]),
    "flat_down": (32, 53, ["MMMMMMM.",                     # flat, one corner pulled down
                           ".......M"]),
    "flat_short": (34, 53, ["MMMM"]),
    "wavy": (31, 53, ["M.M.M.M.M.",
                      ".M.M.M.M.M"]),
    "pout": (34, 52, [".MM.",
                      "M..M"]),
    "frown": (33, 53, [".MMMM.",
                       "M....M"]),
    "scream": (31, 51, [".KKKKKKKK.",
                        "KFmmmmmmFK",
                        "KFmmmmmmFK",
                        "KmmTTTTmmK",
                        "KmTTTTTTmK",
                        ".KTTttTTK.",
                        "..KKKKKK.."]),
    "yawn": (32, 51, [".KKKKKK.",
                      "KFmmmmFK",
                      "KmmmmmmK",
                      "KmTTTTmK",
                      "KmTTTTmK",
                      ".KTttTK.",
                      "..KKKK.."]),
    "teeth": (31, 52, ["KKKKKKKKKK",                   # chattering
                       "KFFKFFKFFK",
                       "KKKKKKKKKK"]),
    "grimace": (32, 52, [".KKKKKKK",                    # lopsided
                         "KFKFFKFK",
                         "KKKKKKK."]),
    "tongue_out": (32, 53, ["MMMMMMMM",
                            "..TTTT..",
                            "..TTtT..",
                            "..TTTT..",
                            "...TT..."]),
    "cat": (31, 53, ["M...MM...M",
                     ".MMM..MMM."]),
    "gasp": "open",                                    # the head generator's own open mouth (the falling :O)
    "side": (34, 52, ["......M",
                      "MMMMMM."]),
    "hum": (34, 53, ["MMMM",
                     "MTTM",
                     ".MM."]),
}

# ---------------------------------------------------------------------------------------------- extras
def blush(px):
    for x, y in ((25, 47), (26, 47), (27, 47), (28, 47), (26, 48), (27, 48), (28, 48)):
        px[y, x] = PAL["B"]
        px[y, W - 1 - x] = PAL["B"]


def puff(px):
    """Puffed cheeks: the cheek outline moves out one pixel on both sides."""
    for y, x_out in ((48, 24), (49, 24), (50, 25)):
        px[y, x_out] = PAL["o"]
        px[y, x_out + 1] = PAL["h"]
        px[y, W - 1 - x_out] = PAL["o"]
        px[y, W - 2 - x_out] = PAL["r"]
    for y, x in ((47, 24), (51, 25)):                       # close the outline above and below the bulge
        if px[y, x, 3] == 0:
            px[y, x] = PAL["o"]
        if px[y, W - 1 - x, 3] == 0:
            px[y, W - 1 - x] = PAL["o"]


def nostrils(px):
    """Flared: wider and in ink, with a light rim above."""
    for x in (32, 33, 38, 39):
        px[47, x] = PAL["K"]
    for x in (33, 38):
        px[46, x] = PAL["K"]
        px[45, x] = PAL["h"]
    for x, y in ((29, 44), (28, 43), (28, 42)):             # short whiffs rising beside the muzzle
        px[y, x] = PAL["w"]
        px[y, W - 1 - x] = PAL["w"]


def shiver(px):
    for x0 in (17, 52):
        put(px, x0, 38, ["S..", ".S.", "S..", ".S.", "S..", ".S."])


EXTRAS = {
    "blush": blush,
    "puff": puff,
    "nostrils": nostrils,
    "shiver": shiver,
    "sweat": lambda px: put(px, 44, 34, [".S.", ".S.", "SWS", "SSs", ".s."]),
    "tear": lambda px: put(px, 27, 46, ["S.", "SS", "Ws", ".s"]),
    "tear_small": lambda px: put(px, 26, 45, ["S", "s"]),
    "anger": lambda px: put(px, 46, 28, [".X.X.", "XX.XX", ".....", "XX.XX", ".X.X."]),
    "note": lambda px: put(px, 48, 30, ["..UU", "..U.", "..U.", "UUU.", "UUU."]),
    "stars": lambda px: (put(px, 22, 28, [".Y.", "YYY", ".Y."]), put(px, 34, 26, [".Y.", "YYY", ".Y."]), put(px, 46, 29, [".Y.", "YYY", ".Y."])),
    "star_eye": lambda px: (put(px, 23, 37, [".Y.", "YWY", ".Y."]), put(px, 46, 37, [".Y.", "YWY", ".Y."])),
}

# ---------------------------------------------------------------------------------------------- the faces
E = lambda **kw: ("eye", kw)
G = lambda s: ("gen", s)
A = lambda n: ("art", n)

EYES = {        # name: one spec for both eyes, or (left, right)
    "sly": E(top=(41, 43), bot=(44, 44), arch=False, thick=2, low_line="r"),
    "aim": (A("tight"), E(top=(41, 42), arch=False, thick=2)),
    "arc": A("arc"),
    "oops": E(gaze=(-2, 0), wide=True),
    "pin": E(wide=True, pupil=(1, 1), iris=(1.5, 1.5), hl=False),
    "wide": G("wide"),
    "pout": E(gaze=(-2, 1), top=(42, 42)),
    "spiral": A("spiral"),
    "gt": A("gt"),
    "closed": G("closed"),
    "curious": E(gaze=(2, -1), wide=True),
    "half": G("half"),
    "shut": A("shut"),
    "bored": E(gaze=(-2, 0), top=(43, 43), arch=False, thick=2),
    "sniff": E(gaze=(0, 1), top=(42, 42)),
    "look_l": E(gaze=(-2, 0)),
    "look_r": E(gaze=(2, 0)),
    "look_u": E(gaze=(0, -2)),
    "look_d": E(gaze=(0, 1), top=(41, 41)),
    "look_ul": E(gaze=(-2, -2)),
    "look_ur": E(gaze=(2, -2)),
    "look_dl": E(gaze=(-2, 1), top=(41, 41)),
    "look_dr": E(gaze=(2, 1), top=(41, 41)),
    "wilted": E(gaze=(0, 1), top=(43, 43)),
    "flinch": (A("gt"), E(wide=True, pupil=(1, 2), iris=(1.8, 2.0), hl=False)),
    "sad": E(gaze=(0, 1), top=(42, 40), iris=(3.2, 3.6), arch=False, thick=2, shine=((-2, -1.5), (-1, 1.5))),
    "suspicious": (E(gaze=(2, 0), top=(42, 44), bot=(44, 44), arch=False, thick=2, low_line="o"), E(gaze=(2, 0), top=(41, 41))),
    "sparkle": E(shine=((-2, -1.5), (-2, -0.5), (-1, 1.5))),
    "angry": E(top=(41, 43), arch=False, thick=2),
}

LOOK = "Looking around (pupils follow the pointer)"
ADD = "Add-ons (on the normal face)"
FACES = [
    # group, label on the sheet, name in the game, eyes (EYES; None = the animation's own), mouth (MOUTHS; None = its own),
    # extras (EXTRAS), head up/down on the sheet (the game's overlays cannot move the head, so there it stays where it is)
    ("Mischief", "normal (now)", "normal", None, None, (), 0),
    ("Mischief", "sly squint", "sly", "sly", "smirk", (), 0),
    ("Mischief", "aiming", "aiming", "aim", "tongue_corner", (), 0),
    ("Mischief", "gotcha grin", "gotcha", "arc", "grin", ("blush",), 0),
    ("Mischief", "whistling innocence", "whistle", "look_ur", "o_small", ("note",), 0),
    ("Mischief", "oops", "oops", "oops", "wavy", ("sweat",), 0),

    ("Being handled", "startled", "startled", "pin", "gasp", (), -1),
    ("Being handled", "falling :O (in the game)", "gasp", "wide", "gasp", (), -1),
    ("Being handled", "pout", "pout", "pout", "pout", ("puff", "blush"), 0),
    ("Being handled", "dizzy", "dizzy", "spiral", "wavy", ("stars",), 0),
    ("Being handled", "scream", "scream", "gt", "scream", (), 0),
    ("Being handled", "content", "content", "closed", "smile_small", ("blush",), 0),

    ("Idle and watching", "curious", "curious", "curious", "o_small", (), -1),
    ("Idle and watching", "sleepy", "sleepy", "half", "flat_short", (), 1),
    ("Idle and watching", "yawn", "yawn", "shut", "yawn", ("tear_small",), 0),
    ("Idle and watching", "bored", "bored", "bored", "flat_down", (), 1),
    ("Idle and watching", "humming (a)", "hum_a", "closed", "smile_small", ("note",), 0),
    ("Idle and watching", "humming (b)", "hum_b", "closed", "hum", ("note",), -1),
    ("Idle and watching", "sniff", "sniff", "sniff", "flat_short", ("nostrils",), -2),

    (LOOK, "left", "look_l", "look_l", None, (), 0),
    (LOOK, "right", "look_r", "look_r", None, (), 0),
    (LOOK, "up", "look_u", "look_u", None, (), 0),
    (LOOK, "down", "look_d", "look_d", None, (), 0),
    (LOOK, "up left", "look_ul", "look_ul", None, (), 0),
    (LOOK, "up right", "look_ur", "look_ur", None, (), 0),
    (LOOK, "down left", "look_dl", "look_dl", None, (), 0),
    (LOOK, "down right", "look_dr", "look_dr", None, (), 0),

    ("Weather and contract", "shiver", "shiver", "gt", "teeth", ("shiver",), 0),
    ("Weather and contract", "wilted (hot)", "wilted", "wilted", "tongue_out", ("sweat",), 1),
    ("Weather and contract", "flinch (storm)", "flinch", "flinch", "grimace", (), 0),
    ("Weather and contract", "proud", "proud", "closed", "cat", (), -1),
    ("Weather and contract", "crestfallen", "crestfallen", "sad", "frown", ("tear",), 1),
    ("Weather and contract", "suspicious", "suspicious", "suspicious", "side", (), 0),

    (ADD, "blush", "blush", None, None, ("blush",), 0),
    (ADD, "sweat drop", "sweat", None, None, ("sweat",), 0),
    (ADD, "tear", "tear", None, None, ("tear",), 0),
    (ADD, "eye sparkle", "sparkle", "sparkle", None, ("star_eye",), 0),
    (ADD, "fang right", "fang_r", None, "smirk", (), 0),
    (ADD, "fang left", "fang_l", None, "smirk_l", (), 0),
    (ADD, "anger mark", "angry", "angry", "flat", ("anger",), 0),
]


def draw_face(eyes=None, mouth=None, extras=(), state="open", base_mouth="smile"):
    """The head (72x128 pixel array) with this expression. eyes / mouth: names from EYES / MOUTHS; None keeps what the
    animation itself shows there (the generator's eyes in `state`, its mouth `base_mouth`)."""
    m = MOUTHS[mouth] if mouth else base_mouth
    px = _head("none", "open", m if isinstance(m, str) else "none")
    if not isinstance(m, str):
        put(px, m[0], m[1], m[2], flip=len(m) > 3 and m[3])
    spec = EYES[eyes] if eyes else G(state)
    left, right = spec if isinstance(spec[0], tuple) else (spec, spec)
    paint_eye(px, False, left)
    paint_eye(px, True, right)
    for name in extras:
        EXTRAS[name](px)
    return px


def with_body(head_px, dy=0, _body=[]):
    if not _body:
        _body.append(lb.draw_body("L3", "P1", "A1b", "T2", "C3", -2.0, False).px.copy())
    out = _body[0].copy()
    hp = np.roll(head_px, dy, axis=0)
    m = hp[..., 3] > 0
    out[m] = hp[m]
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------------------------------------- side view
# The side head is the user's own template (lily_side), so these are small repaints of it, in the template's own pixels
# (she faces left; the eye is columns 10 to 18, rows 5 to 11; the mouth line runs along row 16). "_" erases a pixel.
SIDE_PAL = dict(PAL, C=(0xf6, 0xd8, 0xbb, 255), _=(0, 0, 0, 0))
SIDE_EYES = {       # top-left at (10, 5)
    "determined": ["hhhRRKKKh",         # lid pulled down at the front: a slanted brow
                   "hhhKKKKKR",
                   "hKKKKKKRR",
                   "KKKKgWWRR",
                   "hKKKgWWRR",
                   "hgggWWWRR"],
    "arc": ["hhhRRRRRh",                # happy arc
            "hhRRRRRRR",
            "hhKKKKKRR",
            "hKKRRRKKR",
            "hKRRRRRKR",
            "hRRRRRRRR",
            "RRRRRRRRR"],
    "back": ["hhKKKKRRh",               # glancing back over her shoulder
             "hKKKKKKRR",
             "hhKWWKKKR",
             "hKWWgKKKR",
             "hKWWgKKRR",
             "hWWWgggRR"],
    "wide": ["hKKKKKKRh",               # shocked: a small pupil in a lot of white
             "KKKKKKKKR",
             "hKWWWWWKR",
             "hKWKgWWKR",
             "hKWKgWWKR",
             "hWWWWWWKR"],
}
SIDE_MOUTHS = {     # name: (x, y, rows)
    "flat": (4, 14, ["RRRRRRRRRRR",                 # no smile: the line runs straight back and turns down
                     "RRRRRRRCCCC",
                     "MMMMMMMMCCC",
                     "CFCCCCCCMCC"]),
    "open": (3, 16, ["oMMMMMMMMC",                  # jaw dropped: upper fang, tongue, lower fang
                     "_mFmmmmmMC",
                     "_oFTTTTMCC",
                     "_oCCCCCCCC",
                     "__oooCCCCC",
                     "_____ooooo"]),
    "pant": (2, 16, [".oMMMMMMMMC",                 # open, the tongue lolling over the front
                     "._mFmmmmmMC",
                     ".TTTTTTTMCC",
                     "TTToCCCCCCC",
                     ".T_oooCCCCC",
                     "______ooooo"]),
    "tongue_tip": (1, 15, ["T..",
                           "TT."]),
}
SIDE_FACES = [
    # name, where it would be used, blink state, eye, mouth, extras
    ("normal (now)", "walking", False, None, None, ()),
    ("cheerful", "strolling", "closed", None, None, ("note",)),
    ("determined", "chasing the pointer", False, "determined", "flat", ()),
    ("aiming", "bow and claw line", False, "determined", "tongue_tip", ()),
    ("got it!", "running off with the pointer", False, "arc", "open", ()),
    ("cheeky look back", "running off", False, "back", None, ()),
    ("shocked", "missed / it got away", False, "wide", "open", ("sweat",)),
    ("whee", "jumping to another monitor", False, None, "open", ()),
    ("puffed", "after the run", "half", None, "pant", ("sweat",)),
]
SIDE_EXTRAS = {     # painted on the finished picture, relative to the template's top-left
    "note": (2, -4, ["..UU", "..U.", "..U.", "UUU.", "UUU."]),
    "sweat": (21, 1, [".S.", ".S.", "SWS", "SSs", ".s."]),
}


def side_face(blink=False, eye_name=None, mouth=None, extras=()):
    """The standing side view (72x128 picture) with this expression."""
    import lily_side as ls
    ls.use_variant("U6")

    def repaint(rgba):
        out = rgba.copy()
        for x0, y0, rows in (((10, 5, SIDE_EYES[eye_name]),) if eye_name else ()) + ((SIDE_MOUTHS[mouth],) if mouth else ()):
            for j, row in enumerate(rows):
                for i, ch in enumerate(row):
                    if ch != ".":
                        out[y0 + j, x0 + i] = SIDE_PAL[ch]
        return out

    ls.FACE = repaint
    try:
        px = ls.draw_side(None, blink).px.copy()
    finally:
        ls.FACE = None
    ox, oy = ls.LAST["tpl_origin"]
    for name in extras:
        x0, y0, rows = SIDE_EXTRAS[name]
        put(px, ox + x0, oy + y0, rows)
    return Image.fromarray(px, "RGBA"), (ox, oy)


def side_sheet(out_dir):
    S, GAME = 7, 2
    f_name, f_use = font(15), font(12)
    tiles = []
    for name, use, blink, eye_name, mouth, extras in SIDE_FACES:
        im, (ox, oy) = side_face(blink, eye_name, mouth, extras)
        tiles.append((name, use, im.crop((ox - 4, oy - 8, ox + 40, oy + 34))))
    bw, bh = tiles[0][2].size
    tw, th = bw * S + bw * GAME + 14, bh * S + 44
    per_row = 5
    rows = (len(tiles) + per_row - 1) // per_row
    img = Image.new("RGBA", (per_row * tw + 20, rows * th + 20), (58, 62, 74, 255))
    d = ImageDraw.Draw(img)
    for i, (name, use, im) in enumerate(tiles):
        x, y = 10 + (i % per_row) * tw, 10 + (i // per_row) * th
        img.alpha_composite(im.resize((bw * S, bh * S), Image.NEAREST), (x, y))
        img.alpha_composite(im.resize((bw * GAME, bh * GAME), Image.NEAREST), (x + bw * S + 2, y + bh * S - bh * GAME))
        d.text((x + 4, y + bh * S + 3), name, fill=(235, 235, 240, 255), font=f_name)
        d.text((x + 4, y + bh * S + 21), use, fill=(170, 176, 190, 255), font=f_use)
    path = os.path.join(out_dir, "faces_side_sheet.png")
    img.save(path)
    return path, img.size


# ---------------------------------------------------------------------------------------------- overlays for the game
# One small picture per layer (an eye set, a mouth, an extra): "face-<kind>-<name>_00.png", a strip of cells. A cell holds only
# the pixels the layer changes, placed relative to the head. Most animations move the head as a whole, so one cell serves all
# their frames; a pose that leans the head row by row (grab2) or shows another face of its own (fall) gets its own cells.
# animations.json "faces" says, per layer and animation, which cell each frame uses, and where the head is in each frame.
INDEX_BOX = (4, 16, 68, 70)      # the part of the head canvas that is followed through an animation (x0, y0, x1, y1)
REF = (35, 42)                   # the head point: between the eyes


def export_overlays(out_dir, builders, finish, check=False, own_mouth=()):
    """builders: {animation: function() -> frames, as lily_anim builds them}; finish(animation, frame) -> the final cropped
    frame as an array. Writes the layer strips into out_dir and returns the "faces" entry for animations.json.
    check=True also draws every face on every frame directly and compares it with base frame + layers (slow).
    own_mouth: animations that show a mouth of their own which reaches outside the head (the falling :O, whose jaw hangs
    below the chin): an overlay cannot take pixels away, so these get no mouth layers; the game plays their plain-faced twin
    (<animation>_plain) when a face brings a mouth."""
    def run(build, head_px):
        calls = []

        def over(state, mouth):
            calls.append((state, mouth))
            cv = lb.Canvas()
            cv.px[:] = head_px(state, mouth)
            return cv
        lb.FACE = over
        try:
            frames = build()
        finally:
            lb.FACE = None
        return frames, calls[-len(frames):]

    index = np.zeros((H, W, 4), dtype=np.uint8)          # a head whose every pixel says where it came from
    x0, y0, x1, y1 = INDEX_BOX
    ys_, xs_ = np.mgrid[y0:y1, x0:x1]
    index[y0:y1, x0:x1] = np.stack([xs_, ys_, np.full_like(xs_, 254), np.full_like(xs_, 255)], axis=-1)
    is_index = lambda a: (a[..., 2] == 254) & (a[..., 3] == 255) & (a[..., 0] < W) & (a[..., 1] < H)

    anims = {}
    for name, build in builders.items():
        base = [finish(name, im) for im in build()]
        assert not any(is_index(b).any() for b in base), "a body colour looks like an index pixel"
        traced, calls = run(build, lambda st, mo: index)
        bare, _ = run(build, lambda st, mo: 0)
        frames = []
        for f, b in enumerate(base):
            a = finish(name, traced[f])
            ys, xs = np.nonzero(is_index(a))
            sx, sy = a[ys, xs, 0].astype(int), a[ys, xs, 1].astype(int)
            # the head point; when something worn covers it (glasses), it is worked out from the nearest head pixel
            # of the same row (a leaning pose moves the head row by row, so only that row is safe)
            k = np.nonzero(sy == REF[1])[0]
            assert len(k), f"{name} frame {f}: the head point's row is hidden"
            k = k[np.argmin(np.abs(sx[k] - REF[0]))]
            frames.append(dict(base=b, ys=ys, xs=xs, sy=sy, sx=sx, at=(int(xs[k]) - (int(sx[k]) - REF[0]), int(ys[k])),
                               bare=finish(name, bare[f]), call=calls[f]))
        anims[name] = frames

    heads = {}

    def head(eyes, mouth, extras, call):
        key = (eyes, mouth, extras, call)
        if key not in heads:
            heads[key] = draw_face(eyes, mouth, extras, call[0], call[1])
        return heads[key]

    lost = [0]

    def changed(fr, eyes=None, mouth=None, extras=()):
        """The frame pixels this layer changes: (ys, xs, colours)."""
        new = head(eyes, mouth, extras, fr["call"])[fr["sy"], fr["sx"]]
        old = head(None, None, (), fr["call"])[fr["sy"], fr["sx"]]
        ch = (new != old).any(axis=-1)
        ys, xs, new = fr["ys"][ch], fr["xs"][ch], new[ch].copy()
        gone = new[:, 3] == 0                              # the head had a pixel here and the face has none: show what is behind
        new[gone] = fr["bare"][ys[gone], xs[gone]]
        lost[0] += int((new[:, 3] == 0).sum())
        return ys, xs, new

    layers = {}
    for _, _, _, eyes, mouth, extras, _ in FACES:
        if eyes:
            layers[f"eyes-{eyes}"] = dict(eyes=eyes)
        if mouth:
            layers[f"mouth-{mouth}"] = dict(mouth=mouth)
        for e in extras:
            layers[f"extra-{e}"] = dict(extras=(e,))
    skip = lambda lname, name: lname.startswith("mouth-") and name in own_mouth
    sparse = {(lname, name, f): changed(fr, **kw) for lname, kw in layers.items() for name, frs in anims.items()
              if not skip(lname, name) for f, fr in enumerate(frs)}
    rel = [(xs - anims[n][f]["at"][0], ys - anims[n][f]["at"][1]) for (_, n, f), (ys, xs, _) in sparse.items() if len(xs)]
    cx0, cy0 = min(int(r[0].min()) for r in rel), min(int(r[1].min()) for r in rel)
    cw, chh = max(int(r[0].max()) for r in rel) - cx0 + 1, max(int(r[1].max()) for r in rel) - cy0 + 1

    use = {}
    for lname in layers:
        cells, index_of, use[lname] = [], {}, {}
        for name, frs in anims.items():
            if skip(lname, name):
                continue
            picks = []
            for f, fr in enumerate(frs):
                ys, xs, col = sparse[(lname, name, f)]
                cell = np.zeros((chh, cw, 4), dtype=np.uint8)
                cell[ys - fr["at"][1] - cy0, xs - fr["at"][0] - cx0] = col
                key = cell.tobytes()
                if key not in index_of:
                    index_of[key] = len(cells)
                    cells.append(cell)
                picks.append(index_of[key])
            use[lname][name] = picks[0] if len(set(picks)) == 1 else picks
        Image.fromarray(np.concatenate(cells, axis=1), "RGBA").save(os.path.join(out_dir, f"face-{lname}_00.png"))
    print(f"faces: {len(layers)} layers, cell {cw}x{chh}, {lost[0]} pixels that could not be shown")

    if check:
        bad = 0
        for _, _, fname, eyes, mouth, extras, _ in FACES:
            for name, build in builders.items():
                if mouth and name in own_mouth:
                    continue
                direct, _ = run(build, lambda st, mo: draw_face(eyes, mouth, extras, st, mo))
                for f, fr in enumerate(anims[name]):
                    got = fr["base"].copy()
                    for kw in ([dict(eyes=eyes)] if eyes else []) + ([dict(mouth=mouth)] if mouth else []) + [dict(extras=(e,)) for e in extras]:
                        ys, xs, col = changed(fr, **kw)
                        got[ys, xs] = col
                    want = finish(name, direct[f])
                    vis = (got[..., 3] > 0) | (want[..., 3] > 0)
                    n = int(((got != want).any(axis=-1) & vis).sum())
                    if n:
                        bad += 1
                        print(f"  face {fname} on {name} frame {f}: {n} pixels differ")
        print("faces check:", "every face matches the directly drawn frame" if not bad else f"{bad} frames differ")

    return {
        "cell": [cw, chh],
        "origin": [cx0, cy0],                               # a cell's top-left, relative to the head point
        "head": {name: [list(fr["at"]) for fr in frs] for name, frs in anims.items()},     # the head point in every frame
        "layers": use,                                      # layer -> animation -> cell (one number: every frame)
        "set": {fname: ([f"eyes-{eyes}"] if eyes else []) + ([f"mouth-{mouth}"] if mouth else []) + [f"extra-{e}" for e in extras]
                for _, _, fname, eyes, mouth, extras, _ in FACES if fname != "normal"},
    }


def font(size):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def sheet(out_dir):
    BOX = (16, 24, 56, 64)         # head and shoulders
    S, GAME = 6, 2                 # review zoom, and the size she has on screen
    bw, bh = (BOX[2] - BOX[0]), (BOX[3] - BOX[1])
    tw, th = bw * S + bw * GAME + 14, bh * S + 26
    per_row = 8
    f_name, f_group = font(15), font(20)
    groups = []
    for face in FACES:
        if not groups or groups[-1][0] != face[0]:
            groups.append((face[0], []))
        groups[-1][1].append(face)
    rows = sum((len(g[1]) + per_row - 1) // per_row for g in groups)
    Wd = per_row * tw + 20
    Hd = rows * th + len(groups) * 40 + 20
    img = Image.new("RGBA", (Wd, Hd), (58, 62, 74, 255))
    d = ImageDraw.Draw(img)
    y = 10
    for gname, faces in groups:
        d.text((12, y + 6), gname, fill=(255, 226, 150, 255), font=f_group)
        y += 40
        for i, face in enumerate(faces):
            _, name, _, eyes, mouth, extras, dy = face
            im = with_body(draw_face(eyes, mouth, extras), dy).crop(BOX)
            x = 10 + (i % per_row) * tw
            yy = y + (i // per_row) * th
            img.alpha_composite(im.resize((bw * S, bh * S), Image.NEAREST), (x, yy))
            img.alpha_composite(im.resize((bw * GAME, bh * GAME), Image.NEAREST), (x + bw * S + 2, yy + bh * S - bh * GAME))
            d.text((x + 4, yy + bh * S + 3), name, fill=(235, 235, 240, 255), font=f_name)
        y += ((len(faces) + per_row - 1) // per_row) * th
    path = os.path.join(out_dir, "faces_sheet.png")
    img.save(path)
    return path, img.size


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    print("done", *sheet(out))
    print("done", *side_sheet(out))
