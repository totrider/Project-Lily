"""Puts the drawn frames into the game's folder. A frame whose pixels are unchanged is left alone, so Godot does not
import it again and git does not see it; a frame no folder has any more is removed.
Usage: python lily_install.py <sprite folder> <work folder> [work folder ...]"""
import glob
import os
import re
import shutil
import sys

import numpy as np
from PIL import Image

FRAME = re.compile(r"_\d\d\.png$")


def same(a, b):
    with Image.open(a) as x, Image.open(b) as y:
        return x.size == y.size and np.array_equal(np.array(x.convert("RGBA")), np.array(y.convert("RGBA")))


def main():
    out, sources = sys.argv[1], sys.argv[2:]
    frames = {os.path.basename(p): p for s in sources for p in glob.glob(os.path.join(s, "*.png")) if FRAME.search(p)}
    if not frames:
        sys.exit("The generators wrote no frames; nothing was installed.")
    removed = changed = 0
    for p in glob.glob(os.path.join(out, "*.png")):
        if os.path.basename(p) not in frames:
            for f in (p, p + ".import"):
                if os.path.exists(f):
                    os.remove(f)
            removed += 1
    for name, src in frames.items():
        dst = os.path.join(out, name)
        if not os.path.exists(dst) or not same(src, dst):
            shutil.copyfile(src, dst)
            changed += 1
    print(f"installed {len(frames)} frames: {changed} new or changed, {removed} removed")


if __name__ == "__main__":
    main()
