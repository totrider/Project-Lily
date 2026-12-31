"""The leathery egg for the game: the scene of lily_leathery.py written down as a tape, so that what is played is what was drawn.
Usage: python -I lily_egg_export.py <out_dir>     -> meteor_egg*_00.png and assets/data/egg.json
       ... --force draws it even though none of its scripts has changed

meteor_eggshell_00.png   every state of the egg, 72 x 74 each, in rows of 14 (row 72 = the ground)
meteor_eggfront_00.png   only what is in front of the hollow when it stands open: what sticks in it goes in between
meteor_egghot_00.png     the shut egg, red hot
meteor_eggguest_00.png   everything else: the creature, its puddle, splashes, dust and signs, packed
egg.json: "pieces" [x, y, w, h] in eggguest; "beats" name -> frame; "frames" [ms, egg, her, pieces, creature]:
    her = [pose ("to" the egg, "away", "front"), its frame, x from the egg, lean in degrees]; pieces = [piece, x, y] from the egg's foot;
    creature = [which of the pieces it is, x, y of a fixed point of it] or null. All in art px, for an egg with her on its left.
"""
import hashlib
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image

import lily_leathery as l

ROOT = os.path.join(HERE, "..", "..")
DATA = os.path.join(ROOT, "assets", "data", "egg.json")
PICTURES = ["meteor_eggshell_00.png", "meteor_eggfront_00.png", "meteor_egghot_00.png", "meteor_eggguest_00.png"]
SCRIPTS = ["lily_egg_export.py", "lily_leathery.py", "lily_meteor_ideas.py", "lily_relief.py"]
ROW, WIDE = 14, 1024


def made_from():
    h = hashlib.sha256()
    for name in SCRIPTS:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def cropped(pic, x, y):
    ys, xs = np.nonzero(pic[..., 3])
    if len(ys) == 0:
        return None
    a, b = ys.min(), xs.min()
    return pic[a:ys.max() + 1, b:xs.max() + 1].copy(), x + b, y + a


def part(k, n):
    beats = {}
    shots = []
    for number, egg, inside, her, tape, ms in l.scene(k, n, beats):
        egg = {key: v for key, v in egg.items() if key != "find"}
        if "drip" in egg:
            egg["drip"] = round(egg["drip"] % 1 * 16) % 16 / 16 if egg.get("opened", 0) > 0.8 else 0.0
        shell = l.egg(**egg)
        layers, it = [], None
        near = l.egg(**egg, near=True) if inside else None
        for q, (pic, x, y) in enumerate(tape.layers):
            if near is not None:                                          # it is still in there: the near wall hides that much of it
                pic = pic.copy()
                ox, oy = 292 - l.EW // 2 - x, l.BASE - l.EB - y
                for v, u in zip(*np.nonzero(near[..., 3])):
                    if 0 <= v + oy < pic.shape[0] and 0 <= u + ox < pic.shape[1]:
                        pic[v + oy, u + ox] = 0
            cut = cropped(pic, x - 292, y - l.BASE)
            if cut is None:
                continue
            if tape.it and tape.it[0] == q:
                it = [len(layers), round(tape.it[1] - 292, 1), round(tape.it[2] - l.BASE, 1)]
            layers.append(cut)
        shots.append((number, ms, shell, her, layers, it))
    return beats, shots


def hot():
    """The shut egg with a fire in it: hottest where the light was, dark in its creases."""
    p = l.egg()
    light = p[..., :3].astype(float).mean(-1) / 255
    ramp = np.array([(74, 14, 16), (140, 28, 20), (206, 62, 24), (244, 124, 36), (255, 190, 74), (255, 236, 156)])
    k = np.clip((light - 0.08) / 0.55 * 6, 0, 5).astype(int)
    out = p.copy()
    out[..., :3] = ramp[k]
    out[p[..., 3] == 0] = 0
    return out


def main():
    out, mark = sys.argv[1], made_from()
    os.makedirs(out, exist_ok=True)
    installed = [os.path.join(ROOT, "assets", "sprites", "lily", n) for n in PICTURES]
    if "--force" not in sys.argv and os.path.exists(DATA) and all(map(os.path.exists, installed)):
        with open(DATA, encoding="utf-8") as f:
            if json.load(f).get("made_from") == mark:
                for p in installed:
                    if os.path.abspath(os.path.dirname(p)) != os.path.abspath(out):
                        shutil.copyfile(p, os.path.join(out, os.path.basename(p)))
                return
    n = 6
    with ProcessPoolExecutor(n) as pool:
        parts = [j.result() for j in [pool.submit(part, k, n) for k in range(n)]]
    beats = parts[0][0]
    shots = sorted((s for _, ss in parts for s in ss), key=lambda s: s[0])
    eggs, pieces = {}, {}
    frames = []
    for number, ms, shell, (name, dx, lean, _), layers, it in shots:
        e = eggs.setdefault(shell.tobytes(), (len(eggs), shell))[0]
        placed = [[pieces.setdefault((p.shape, p.tobytes()), (len(pieces), p))[0], int(x), int(y)] for p, x, y in layers]
        pose = "front" if name.startswith("idle") else "to" if name.startswith("walkp") else "away"
        frames.append([ms, e, [pose, int(name[-2:]), int(dx), round(float(lean), 1)], placed, it])
    sheet = np.zeros(((len(eggs) + ROW - 1) // ROW * l.EH, ROW * l.EW, 4), np.uint8)
    for k, p in eggs.values():
        sheet[k // ROW * l.EH:, k % ROW * l.EW:][:l.EH, :l.EW] = p
    boxes, x, y, tall = {}, 0, 0, 0                                         # packed in rows, the tallest first
    for k, p in sorted(pieces.values(), key=lambda v: (-v[1].shape[0], v[0])):
        h, w = p.shape[:2]
        if x + w > WIDE:
            x, y, tall = 0, y + tall + 1, 0
        boxes[k] = (x, y, w, h)
        x, tall = x + w + 1, max(tall, h)
    guest = np.zeros((y + tall, WIDE, 4), np.uint8)
    for k, p in pieces.values():
        bx, by, w, h = boxes[k]
        guest[by:by + h, bx:bx + w] = p
    for name, pic in zip(PICTURES, (sheet, l.egg(opened=1, near=True), hot(), guest)):
        Image.fromarray(np.ascontiguousarray(pic), "RGBA").save(os.path.join(out, name))
    with open(DATA, "w", encoding="utf-8", newline="\n") as f:
        f.write('{\n  "_about": "Written by Art/Pipeline/lily_egg_export.py, which explains it. Do not edit.",\n')
        f.write(f'  "made_from": "{mark}",\n  "beats": {json.dumps({k: v - 1 for k, v in beats.items()})},\n')
        f.write(f'  "pieces": {json.dumps([list(boxes[k]) for k in range(len(boxes))], separators=(",", ":"))},\n  "frames": [\n')
        f.write(",\n".join("    " + json.dumps(fr, separators=(",", ":")) for fr in frames) + "\n  ]\n}\n")
    print(len(frames), "frames,", len(eggs), "eggs", sheet.shape, len(pieces), "pieces", guest.shape, os.path.getsize(DATA), beats)


if __name__ == "__main__":
    main()
