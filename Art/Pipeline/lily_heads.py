"""The approved heads (Art/Base/Lily_*_Head_Approved.png), put where the generators draw theirs.

Front: lily_base2.draw_head hands its own head over and gets the approved one back; whatever a state or an expression changes
(lids, wide eyes, mouths, faces) is taken from the generator, pixel by pixel, where it differs from the generator's plain head.
Side: lily_side.draw_head_details pastes the approved profile over the template's head.
Turn: lily_tq_head.draw pastes the approved 20, 35 and 60 degree heads instead of building its own."""
import os

import numpy as np
from PIL import Image

_BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Base")


def load(name):
    return np.array(Image.open(os.path.join(_BASE, f"Lily_{name}_Head_Approved.png")).convert("RGBA"))


# the front head was approved on a whole 111x143 frame: its head rows, moved back onto the 72x128 design canvas
FRONT_ROWS, FRONT_SHIFT = (27, 52), (21, -5)     # frame = canvas + shift


def front_canvas(shape):
    a = load("Front")
    out = np.zeros(shape, dtype=np.uint8)
    dx, dy = FRONT_SHIFT
    for y in range(*FRONT_ROWS):
        for x in np.nonzero(a[y, :, 3])[0]:
            out[y - dy, x - dx] = a[y, x]
    return out


def front(plain, wanted):
    """plain: the generator's open-eyed smiling head; wanted: the generator's head in the state asked for (canvas pixels)."""
    out = front_canvas(wanted.shape)
    changed = (plain != wanted).any(axis=-1)
    out[changed] = wanted[changed]
    return out


def paste(px, head, x, y):
    """head's opaque pixels onto px with its top left at (x, y). Returns the mask of what was written."""
    m = np.zeros(px.shape[:2], dtype=bool)
    for hy in range(head.shape[0]):
        for hx in np.nonzero(head[hy, :, 3])[0]:
            if 0 <= y + hy < px.shape[0] and 0 <= x + hx < px.shape[1]:
                px[y + hy, x + hx] = head[hy, hx]
                m[y + hy, x + hx] = True
    return m


# ---- side -----------------------------------------------------------------------------------------------------------
SIDE_AT = (-2, -2)          # the approved profile against the side template's origin
SIDE_WHOLE_ROWS = 22        # down to here the head owns the whole row; below, the neck meets the body
SIDE_EYE = (5, 14, 9, 21)   # rows from, to, columns from, to of the eye with its lashes, in head pixels
_SKIN, _INK = (217, 67, 46, 255), (42, 16, 20, 255)


def _side_blink(head, state):
    y0, y1, x0, x1 = SIDE_EYE
    out = head.copy()
    eye_tones = {(42, 16, 20), (255, 250, 242), (255, 255, 255), (123, 232, 154), (27, 125, 66), (47, 184, 96), (230, 214, 204)}
    lid_row = y0 + 4
    mask = [(y, x) for y in range(y0, y1) for x in range(x0, x1) if head[y, x, 3] and tuple(head[y, x, :3]) in eye_tones]
    if not mask:
        return out
    xs = [x for _, x in mask]
    low = max(y for y, _ in mask)
    for y, x in mask:
        if state == "closed" or y < lid_row:
            out[y, x] = _SKIN
    if state == "half":
        for x in range(min(xs), max(xs) + 1):
            out[lid_row, x] = _INK
    else:
        a, b = min(xs), max(xs)
        for x in range(a, b + 1):
            out[low - 1 if x in (a, a + 1) or x >= b - 1 else low, x] = _INK
        out[low - 2, b] = _INK
    return out


def side(px, ox, oy, blink=False):
    """The approved profile over the template's head. Returns the mask of its pixels (the lighting leaves them alone)."""
    head = load("Side")
    if blink:
        head = _side_blink(head, "closed" if blink is True else blink)
    x, y = ox + SIDE_AT[0], oy + SIDE_AT[1]
    for row in range(min(y, oy - 1), y + SIDE_WHOLE_ROWS):
        px[row] = 0
    for hy in range(SIDE_WHOLE_ROWS, head.shape[0]):
        xs = np.nonzero(head[hy, :, 3])[0]
        px[y + hy, x:x + xs.min()] = 0
        px[y + hy, x + xs.max() + 1:x + head.shape[1]] = 0
    return paste(px, head, x, y)


# ---- turn -----------------------------------------------------------------------------------------------------------
# name in lily_anim.TURN_STEPS -> (approved file, the body angle it was placed at, x there, y): design canvas pixels
TURN = {"H20": ("TQ20", 10.0, 20, 32), "H2": ("TQ35", 27.0, 20, 32), "H60": ("TQ60", 50.0, 18, 32)}


def turn(px, name, hx_of):
    """hx_of(angle) = the column of the head's middle at a body angle: the head moves with it by whole pixels."""
    fn, at, x, y = TURN[name]
    return paste(px, load(fn), x + int(round(hx_of(None) - hx_of(at))), y)
