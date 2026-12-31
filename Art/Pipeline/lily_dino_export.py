"""The dinosaur egg for the game: every picture of the six babies and of their eggs (drawn by lily_dinos.py), and where things sit on them.
Usage: python -I lily_dino_export.py <out_dir>     -> meteor_baby<id>_00.png, meteor_nest<id>_00.png, find_dino_shell_<id>_00.png
                                                      and assets/data/dinos.json
       ... --force draws them even though none of the scripts has changed; --sheet <file> also puts together a picture for looking at

meteor_baby<id>: cells of 56 x 46 in rows of 10 (row 44 = the ground, it looks left): FRAMES. "rise" and "peek" are cut off where the rim of
                 its shell hides it.
meteor_nest<id>: cells of 50 x 52 in rows of 10 (row 46 = the ground, column 25 = the middle): the egg whole, cracked and with eyes in it, each
                 at five tilts; the lower half; the cap, turned in steps of 30 degrees (its middle is the cell's).
dinos.json, all in art px from the cell's corner: "frames" name -> [first, count]; "rises" how far up it is in each "rise" frame is drawn in
                 already; per baby "mouth" (the right edge of what it carries), "box" (what it takes up, standing), "cap" (the middle of the cap on
                 its head when it peeks out; null = no hat over those horns).
"""
import hashlib
import json
import math
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image

import lily_dinos as l
from lily_dinos import BASE, EB, EH, EW, H, W, Pose, Relief, picture, walking

ROOT = os.path.join(HERE, "..", "..")
DATA = os.path.join(ROOT, "assets", "data", "dinos.json")
IDS = ["rex", "longneck", "threehorn", "raptor", "flyer", "plated"]
MOUTH = {"rex": (11, 22), "longneck": (12, 13), "threehorn": (12, 26), "raptor": (11, 20), "flyer": (10, 20), "plated": (10, 28)}
STRETCH = {"plated": 8}                         # so much higher it stands in its shell, to look over the rim
OPEN = {"threehorn": 27, "plated": 14}           # above this row nothing of it is hidden
CAP = {"rex": (29, 6), "longneck": (22, 5), "threehorn": None, "raptor": (29, 7), "flyer": None, "plated": (20, 6)}
PICTURES = [f"{p}{i}_00.png" for i in IDS for p in ("meteor_baby", "meteor_nest", "find_dino_shell_")]
SCRIPTS = ["lily_dino_export.py", "lily_dinos.py", "lily_meteor_ideas.py", "lily_relief.py"]
ROW, NW, NH, NB = 10, 50, 52, 46
TILTS = (-8, -4, 0, 4, 8)
RISES = 10
RIM = BASE - 10


def made_from():
    h = hashlib.sha256()
    for name in SCRIPTS:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def poses():
    """name -> [(pose, None or how far below its place it is in the shell)]"""
    out = {}
    out["walk"] = [(walking(k / 12), None) for k in range(12)]
    out["run"] = [(walking(k / 12, 5.5), None) for k in range(12)]
    out["idle"] = [(Pose(tail=2.2 * math.sin(k * math.tau / 8), head=(0, -1 if k in (2, 3, 4) else 0)), None) for k in range(8)]
    out["blink"] = [(Pose(shut=True), None)]
    out["air"] = [(Pose(air=True, tail=1.5, head=(0, -1)), None), (Pose(air=True, tail=-1.5, head=(0, 1)), None)]
    out["squash"] = [(Pose(up=u, tail=-u * 0.6), None) for u in (1, 2, 3)]
    out["rise"] = [(Pose(shut=k < 7), round(18 * (1 - min(1.0, 1.15 * math.sin((k + 1) / RISES * 1.9))))) for k in range(RISES)]
    out["peek"] = [(Pose(), 0), (Pose(shut=True), 0), (Pose(head=(0, 1)), 0), (Pose(head=(-1, 0)), 0), (Pose(up=1), 0), (Pose(up=2), 0)]
    return out


def in_shell(p, down, baby):
    a = np.zeros_like(p)
    down -= STRETCH.get(baby, 0)
    a[max(0, down):H + min(0, down)] = p[max(0, -down):H - max(0, down)]
    was = a.copy()
    a[RIM:] = 0
    a[RIM - 10:RIM, :16], a[RIM - 6:RIM, 41:] = 0, 0
    a[OPEN.get(baby, 18) + max(0, down):, 43:] = 0
    cut = (a[..., 3] > 0) & (np.roll(a[..., 3], -1, 1) == 0) & (np.roll(was[..., 3], -1, 1) > 0)
    a[cut, :3] = (a[cut, :3] * 0.4).astype(np.uint8)                       # (an edge like all its others)
    return a


def cells(pics, w, h):
    out = np.zeros(((len(pics) + ROW - 1) // ROW * h, ROW * w, 4), np.uint8)
    for k, p in enumerate(pics):
        out[k // ROW * h:, k % ROW * w:][:h, :w] = np.asarray(p)
    return Image.fromarray(out, "RGBA")


def shell(colour, keep):
    r = Relief(EW, EH)
    m = l.shell_form(r, keep=keep(r))
    l.spots(r, m, colour), r.tidy()
    return r


def draw(k):
    baby, (_, fn, colour) = IDS[k], l.BABIES[k]
    pics = []
    for row in poses().values():
        for pose, down in row:
            p = np.array(picture(fn(pose)))
            pics.append(p if down is None else in_shell(p, down, baby))
    stand = Image.fromarray(np.maximum(pics[0], pics[24]), "RGBA").getbbox()
    nest = []
    for stage in range(3):
        egg = picture(l.egg(colour, stage))
        for tilt in TILTS:
            im = Image.new("RGBA", (NW, NH))
            im.alpha_composite(egg.rotate(tilt, Image.NEAREST, center=(EW / 2, EB - 6)) if tilt else egg, ((NW - EW) // 2, NB - EB))
            nest.append(im)
    half = picture(shell(colour, lambda r: r.yy > l.jagged(r, EB - 17)).ground(EB))
    im = Image.new("RGBA", (NW, NH))
    im.alpha_composite(half, ((NW - EW) // 2, NB - EB))
    nest.append(im)
    cap = l.cleaned(picture(shell(colour, lambda r: r.yy < l.jagged(r, EB - 25))))
    for turn in range(12):
        c = cap.rotate(-14 - 30 * turn, Image.NEAREST, expand=True)
        im = Image.new("RGBA", (NW, NH))
        im.alpha_composite(c.crop(c.getbbox()), tuple((a - b) // 2 for a, b in zip((NW, NH), c.crop(c.getbbox()).size)))
        nest.append(im)
    return cells(pics, W, H), cells(nest, NW, NH), half.crop(half.getbbox()), stand


def look(path, made):
    """Each baby: walking, peeking out with its hat, and with something in its mouth."""
    z = 3
    im = Image.new("RGBA", (6 * 64, 3 * 62), (88, 96, 114, 255))
    gem = l.cleaned(Image.open(os.path.join(l.SPRITES, "find_ruby_00.png")).convert("RGBA"))
    first, n = {}, 0
    for name, row in poses().items():
        first[name], n = n, n + len(row)
    for k, (sheet, nest, half, _) in enumerate(made):
        cell = lambda q: sheet.crop((q % ROW * W, q // ROW * H, q % ROW * W + W, q // ROW * H + H))
        bit = lambda q: nest.crop((q % ROW * NW, q // ROW * NH, q % ROW * NW + NW, q // ROW * NH + NH))
        x = k * 64 + 4
        for y, q, own in ((10, first["peek"], True), (72, first["rise"] + 3, False)):
            im.alpha_composite(cell(q), (x, y)), im.alpha_composite(bit(15), (x + 28 - 25, y + BASE - NB))
            if own and CAP[IDS[k]]:
                cx, cy = CAP[IDS[k]]
                im.alpha_composite(bit(16), (x + cx - NW // 2, max(0, y + cy - NH // 2)), (0, max(0, NH // 2 - y - cy)))
        im.alpha_composite(cell(first["idle"]), (x, 136))
        mx, my = MOUTH[IDS[k]]
        im.alpha_composite(gem, (max(0, x + mx - gem.width), 136 + my - gem.height // 2))
    im.resize((im.width * z, im.height * z), 0).save(path)


def main():
    out, mark = sys.argv[1], made_from()
    os.makedirs(out, exist_ok=True)
    installed = [os.path.join(ROOT, "assets", "sprites", "lily", n) for n in PICTURES]
    if "--force" not in sys.argv and "--sheet" not in sys.argv and os.path.exists(DATA) and all(map(os.path.exists, installed)):
        with open(DATA, encoding="utf-8") as f:
            if json.load(f).get("made_from") == mark:
                for p in installed:
                    if os.path.abspath(os.path.dirname(p)) != os.path.abspath(out):
                        shutil.copyfile(p, os.path.join(out, os.path.basename(p)))
                return
    with ProcessPoolExecutor(6) as pool:
        made = list(pool.map(draw, range(6)))
    frames, n = {}, 0
    for name, row in poses().items():
        frames[name], n = [n, len(row)], n + len(row)
    for baby, (sheet, nest, half, _) in zip(IDS, made):
        sheet.save(os.path.join(out, f"meteor_baby{baby}_00.png"))
        nest.save(os.path.join(out, f"meteor_nest{baby}_00.png"))
        half.save(os.path.join(out, f"find_dino_shell_{baby}_00.png"))
    data = {"_about": "Written by Art/Pipeline/lily_dino_export.py, which explains it. Do not edit.", "made_from": mark, "frames": frames,
            "babies": {b: {"mouth": MOUTH[b], "cap": CAP[b], "box": [m[3][0], m[3][1], m[3][2] - m[3][0], m[3][3] - m[3][1]]} for b, m in zip(IDS, made)}}
    with open(DATA, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    if "--sheet" in sys.argv:
        look(sys.argv[sys.argv.index("--sheet") + 1], made)
    print(n, "frames each")


if __name__ == "__main__":
    main()
