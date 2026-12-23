"""The hoard thief: a magpie, facing left (the game mirrors it), 25 x 25 with its feet on the bottom row. Four poses:
stand, peck (head down over its prize), fly1 (wings up), fly2 (wings down). A later critter (the seagull) gives the same
four names.  Usage: python -I lily_thief.py <out_dir>   -> critter_magpie_<pose>_00.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import lily_hook as lh
from lily_hook import Art

M = lh.MAT
M.update({
    "m_black": ("6a6e86", "343748", "22242f", "0a0a10"),
    "m_white": ("ffffff", "eef1f6", "bcc4d2", "626b7e"),
    "m_blue": ("9ad0ff", "3c78d8", "244c9c", "0e2150"),
    "m_beak": ("9aa0ac", "565b66", "383c44", "14161a"),
    "m_leg": ("8a8076", "5c544c", "3c3630", "1a1612"),
    "m_eye": ("ffffff", "ffffff", "ffffff", "ffffff"),
})
POSES = ("stand", "peck", "fly1", "fly2")


def oval(a, cx, cy, rx, ry, mat, tone=None):
    for y in range(25):
        for x in range(25):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                t = tone if tone is not None else (0 if y < cy - ry * 0.4 else (2 if y > cy + ry * 0.4 else 1))
                a.put(x, y, mat, t)


def draw(a, pose):
    flying = pose.startswith("fly")
    low = pose == "peck"
    # the long tail, blue-sheened, up and to the right
    for i in range(10):
        x = 15 + i
        y = 15 - i // 2 - (2 if low else 0) * (i // 4)
        for dy in range(3 if i < 7 else 2):
            a.put(min(x, 24), y + dy, "m_blue" if dy == 0 else "m_black", 1)
    oval(a, 12, 16, 6.5, 4.6, "m_black")
    oval(a, 11, 18, 4.6, 2.6, "m_white", 1)              # the belly
    hx, hy = (5, 17) if low else (7, 11)
    oval(a, hx, hy, 3.6, 3.4, "m_black")
    # beak and eye
    bx, by = (1, 20) if low else (2, 12)
    for x, y in ((bx + 1, by - 1), (bx, by), (bx + 1, by), (bx - 1, by + 1)):
        a.put(x, y, "m_beak", 1)
    a.put(hx - 1, hy - 1, "m_eye", 0)
    # the wing: folded with its white flash, or spread
    if pose == "fly1":
        for i in range(10):
            for k in range(4 - i // 3):
                a.put(11 + i // 2 + k, 13 - i, "m_white" if i > 5 else "m_blue", 1)
    elif pose == "fly2":
        for i in range(8):
            for k in range(4 - i // 3):
                a.put(10 + i // 2 + k, 17 + i, "m_white" if i > 4 else "m_blue", 1)
    else:
        oval(a, 14, 15, 4.5, 2.4, "m_blue")
        oval(a, 13, 14, 2.6, 1.1, "m_white", 0)
    if not flying:
        for x in (10, 14):
            for y in range(21, 24):
                a.put(x, y, "m_leg", 1)
            a.put(x - 1, 24, "m_leg", 1), a.put(x - 2, 24, "m_leg", 1), a.put(x, 24, "m_leg", 1)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for pose in POSES:
        a = Art(25, 25)
        draw(a, pose)
        Image.fromarray(a.render(), "RGBA").save(os.path.join(out, f"critter_magpie_{pose}_00.png"))
