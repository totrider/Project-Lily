"""Her neck as the user drew it (2026-12-29), the whole neck area per view, stamped over what the body generators make.
Front and turn views in canvas pixels (turn: at the angle the head of that view was drawn at); the side view from the
head's origin. A dot is a pixel taken away. Clothes are left alone: it only goes onto skin, outline or nothing."""
import numpy as np

COLOURS = {"a": "6a1c1c", "b": "ee6a4d", "c": "f6d8bb", "d": "b2332a", "e": "d9432e", "f": "7b2d20", "g": "fffaf2"}

# view -> row -> runs of (first column, pixels)
NECK = {
    "FRONT": {
        57: ((28, "...abccccccda..."),), 58: ((28, "...abccccccda..."),), 59: ((30, "abccccccccda"),),
        60: ((30, "abccccccccda"),), 61: ((31, "bccccccccd"),), 62: ((29, "eecccccccccceeef"),),
        63: ((29, "ecccccccccccceee"),), 64: ((29, "eccccccccccccefe"),), 65: ((29, "ccccccccccccccee"),),
        66: ((29, "ccccccccccccccee"),),
    },
    "H20": {
        56: ((24, ".....aaccccccaeedda........"),), 57: ((24, ".......aaaaaacedda........."),),
        58: ((24, ".......accccccdda.........."),), 59: ((24, "......aeccccccdda.........."),),
        60: ((30, "aeccccccedda.."),), 61: ((32, "cccccceedda."),), 62: ((32, "ccccccceeeed"),),
        63: ((32, "ccccccceeedd"),), 64: ((32, "cccccccceeed"),), 65: ((32, "ccccccccceee"),),
        66: ((32, "ccccccccccee"),),
    },
    "H2": {
        56: ((25, "....aaaaaaaaeeeedda........"),), 57: ((25, "......acccceeeedda........."),),
        58: ((25, "......acccceeedda.........."),), 59: ((25, ".....accccceeedda.........."),),
        60: ((30, "accccceeeedda.."),), 61: ((32, "cccceeeeedda"),), 62: ((32, "cccceeeebbbd"),),
        63: ((32, "cccceeeeeeda"),), 64: ((32, "ccccceeeedd"),), 65: ((32, "cccccceeeed"),),
        66: ((32, "cccccccceed"),),
    },
    "H60": {
        56: ((24, "..aaaaaaaaaeeeeeeda.........."),), 57: ((24, ".......accceeeeedda.........."),),
        58: ((24, ".......accceeeeedda.........."),), 59: ((23, "......acccceeeeedda.........."),),
        60: ((23, "......acccceeeeeedda........."),), 61: ((29, "accccceeeeeedd"),), 62: ((30, "ccccceebbb"),),
        63: ((30, "cccccceeed"),), 64: ((30, "eccccceeed"),), 65: ((30, "ecccccceed"),), 66: ((30, "ecccccccd"),),
    },
    "SIDE": {
        18: ((5, "ddddddde"), (16, "ccceeeedddddda......"),), 19: ((13, "cccccceeeeeaaaaa......."),),
        20: ((5, "acgccccccccccaeeeeedda........."),), 21: ((5, ".aaccccccaaaaceeeeeeda........."),),
        22: ((5, "...aaaaaa.accceeeeeeea........."),), 23: ((5, "..........accceeeeeeda........."),),
        24: ((5, "...........accceeeeeda........."),), 25: ((5, "...........accceeeeedda........"),),
        26: ((16, "accceeeeedda."),),     # no line across: the neck runs into the shoulder
        27: ((16, "acc"),), 28: ((16, "ac"),), 29: ((15, "acc"),),     # ...and the throat into the chest, with no notch
    },
}

# her own tones: what the neck may be painted over (never cloth, leather gear or metal)
_SKIN = ("ee6a4d", "e5573c", "d9432e", "c23b2c", "b2332a", "962622", "8c2822", "6a1c1c", "f6d8bb", "f6d9bc", "7b2d20",
         "6e4a10")
_skin = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in _SKIN]


def paint(px, view, dx=0, dy=0):
    """Put the view's neck onto px (RGBA), moved by (dx, dy). Returns the mask of what was written."""
    done = np.zeros(px.shape[:2], dtype=bool)
    for y, runs in NECK.get(view, {}).items():
        for x0, run in runs:
            for i, c in enumerate(run):
                at = (y + dy, x0 + i + dx)
                if not (0 <= at[0] < px.shape[0] and 0 <= at[1] < px.shape[1]):
                    continue
                if px[at][3] and tuple(int(v) for v in px[at][:3]) not in _skin:
                    continue
                if c == ".":
                    px[at] = 0
                else:
                    h = COLOURS[c]
                    px[at] = (int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16), 255)
                    done[at] = True
    return done


def tidy_front_turn(px, dx):
    """The first turn frame keeps the front head a few columns over from a body that has hardly turned: what is left of
    that body's own neck edge beside the stamped one is cleared above the shoulder, and made shoulder skin on it."""
    skin, ink, cream = (217, 67, 46, 255), (106, 28, 28, 255), (246, 216, 187, 255)
    for y, head_left in ((54, 28), (55, 30), (56, 32)):     # beside the chin: nothing left of the front head's own edge
        px[y, head_left + dx - 6:head_left + dx] = 0
    for y in (57, 58, 59, 60):
        runs = NECK["FRONT"][y]
        left = min(x + i for x, run in runs for i, c in enumerate(run) if c != ".") + dx
        for x in range(left - 5, left):
            if y <= 58:
                if tuple(int(v) for v in px[y, x][:3]) in _skin:
                    px[y, x] = 0
            elif tuple(px[y, x]) in (ink, cream) and px[y, x - 1, 3]:
                px[y, x] = skin
