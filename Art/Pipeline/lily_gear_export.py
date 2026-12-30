"""Writes the bows and strings drawn by lily_gear.py for the game (read by src/Body/GearArt.cs).
  bow_<id>.png     one sheet: a column per frame, a row per step of the draw (only for bows that move or follow the draw)
  string_<id>.png  one period of the strip, its frames under each other; it repeats sideways
  gear.json        sizes, where her hand holds each bow, and where its string is tied (behind the grip, up from it)
Usage: python -I lily_gear_export.py <assets/sprites/gear>"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_gear as lg

STEPS = 6                       # the draw, in steps (0 = at rest)
FOLLOWS = ("wing", "clock")     # bows whose picture changes as the string is drawn


def same(shots):
    return all(np.array_equal(s, shots[0]) for s in shots)


def save(px, path):
    """Only when the pixels differ, so nothing is imported again for no reason."""
    px = np.clip(np.round(px), 0, 255).astype(np.uint8)
    if os.path.exists(path) and np.array_equal(np.asarray(Image.open(path).convert("RGBA")), px):
        return
    Image.fromarray(px, "RGBA").save(path)


def bows(out):
    info = {}
    for id, _, _ in lg.BOWS:
        rows = [[lg.bow(id, f, p / STEPS) for f in (range(lg.BF) if id in lg.MOVING else (0,))]
                for p in (range(STEPS + 1) if id in FOLLOWS else (STEPS,))]
        assert id not in lg.MOVING or id in FOLLOWS or np.array_equal(lg.bow(id, 5, 0.0)[0], lg.bow(id, 5, 1.0)[0]), f"{id} follows the draw: add it to FOLLOWS"
        alpha = np.max([b[0][..., 3] for r in rows for b in r], axis=0)
        ys, xs = np.nonzero(alpha)
        y0, y1, x0, x1 = ys.min() - 1, ys.max() + 2, xs.min() - 1, xs.max() + 2           # an empty edge, so a turned picture has no cut sides
        y0, x0 = max(0, y0), max(0, x0)
        cut = lambda px: np.pad(px[y0:y1, x0:x1], ((0, y1 - y0 - px[y0:y1].shape[0]), (0, x1 - x0 - px[:, x0:x1].shape[1]), (0, 0)))
        sheet = np.concatenate([np.concatenate([cut(b[0]) for b in r], axis=1) for r in rows], axis=0)
        save(sheet, os.path.join(out, f"bow_{id}.png"))
        _, (gx, gy), up, low = rows[0][0]
        info[id] = {"size": [int(x1 - x0), int(y1 - y0)], "grip": [float(gx - x0), float(gy - y0)], "up": [int(v) for v in up], "low": [int(v) for v in low],
                    "frames": len(rows[0]), "steps": len(rows)}
    return info


def strings(out):
    info = {}
    for id, _, make in lg.STRINGS:
        shots = [make(f).px for f in range(lg.FR)]
        strips = make(0)
        if same(shots):
            shots = shots[:1]
        save(np.concatenate(shots, axis=0), os.path.join(out, f"string_{id}.png"))
        info[id] = {"period": strips.p, "half": strips.half, "frames": len(shots)}
    return info


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    data = {"frame_seconds": 0.11, "bows": bows(out), "strings": strings(out)}
    with open(os.path.join(out, "gear.json"), "w", newline="\n") as f:
        json.dump(data, f, indent=1)
    print(f"wrote {len(data['bows'])} bows and {len(data['strings'])} strings")
