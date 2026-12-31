"""The clothes in the few poses the wardrobe shows, all on one small sheet: assets/sprites/items_small.png/.json.
Cut out of the full sheets (lily_items_build.py, which calls this at the end), so browsing the wardrobe does not unpack those.
The .json: "files" = the frames that are on it, "sheets" = per full sheet, frame -> [x, y, w, h on the sheet, its place in the frame].
Usage: python -I lily_items_small.py [sprites dir]"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
# standing, the side view's step (BodySprite.SideFrame), aiming, and the arms that go with aiming
FILES = ["idle_00.png", "walk_side_04.png", "walkp_side_04.png", "shootbody_side_00.png", "shootbodyp_side_00.png",
         "bowpart_uppernear_00.png", "bowpart_forenear_00.png", "bowpart_upperfar_00.png", "bowpart_forefar_00.png"]
WIDTH = 1024


def write(sprites):
    names = ["lily_base"] + ["items/" + f[:-5] for f in sorted(os.listdir(os.path.join(sprites, "items"))) if f.endswith(".json")]
    sheets, cuts = {}, []
    for name in names:
        cells = json.load(open(os.path.join(sprites, name + ".json")))
        sheets[name] = {}
        here = [f for f in FILES if f in cells]
        if not here:
            continue
        full = np.array(Image.open(os.path.join(sprites, name + ".png")).convert("RGBA"))
        for f in here:
            x, y, w, h, dx, dy = cells[f]
            cuts.append((name, f, full[y:y + h, x:x + w], dx, dy))
    cuts.sort(key=lambda c: (-c[2].shape[0], -c[2].shape[1], c[0], c[1]))
    x = y = row = 0
    for name, f, cut, dx, dy in cuts:
        h, w = cut.shape[:2]
        if x + w > WIDTH:
            x, y, row = 0, y + row, 0
        sheets[name][f] = [x, y, w, h, dx, dy]
        x, row = x + w, max(row, h)
    sheet = np.zeros((max(1, y + row), WIDTH, 4), np.uint8)
    for name, f, cut, _, _ in cuts:
        x, y, w, h = sheets[name][f][:4]
        sheet[y:y + h, x:x + w] = cut
    lines = ",\n".join(f'    "{n}": {json.dumps(sheets[n])}' for n in names)
    text = '{\n  "files": ' + json.dumps(FILES) + ',\n  "sheets": {\n' + lines + "\n  }\n}\n"
    png, js = os.path.join(sprites, "items_small.png"), os.path.join(sprites, "items_small.json")
    if os.path.exists(png) and os.path.exists(js) and open(js).read() == text and np.array_equal(np.array(Image.open(png).convert("RGBA")), sheet):
        return "the wardrobe's small sheet is up to date"
    Image.fromarray(sheet, "RGBA").save(png, optimize=True)
    with open(js, "w", newline="\n") as out:
        out.write(text)
    return f"the wardrobe's small sheet: {len(cuts)} cut-outs of {len(names)} sheets, {sheet.shape[1]}x{sheet.shape[0]}"


if __name__ == "__main__":
    print(write(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets", "sprites")))
