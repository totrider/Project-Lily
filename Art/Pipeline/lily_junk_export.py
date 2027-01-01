"""The space junk for the game (Design/meteors.md): every picture of the eight pieces drawn by lily_junk.py, and the four things to keep.
Usage: python -I lily_junk_export.py <out_dir>     -> meteor_junk*_00.png, find_*_00.png and assets/data/junk.json
       ... --force draws them even though none of the scripts has changed; --sheet <file> also puts together a picture for looking at

meteor_junkearth:    the crater, two cells of 128 x 90: what lies behind the piece, what lies in front of it. The bottom middle is the place on the ground.
meteor_junk<id>:     cells of 128 x 90 in rows of 5: the piece whole, then after each blow, then its glow while it is hot (the slab is
                     never hot: what lights up on it when it hums).
meteor_junkfall<id>: twelve cells of 90 x 90, head over heels.
meteor_junkbits<id>: what comes off it, a row for each part, turned eight times by 45 degrees, its middle in the middle of the cell.
junk.json, all in art px from the place on the ground: "blows"; "box" [left, right, high] of the whole piece; "parts", one per blow ([] = nothing
comes off): "at" its middle, "cell" its size, "rest" how far its middle is over the ground in each of the eight turns; "lamp" (the ball's light).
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

import lily_junk as j
from lily_junk import CH, CW, LARGE, LIES, earth, falling, lying, picture, small
from lily_relief import noise

ROOT = os.path.join(HERE, "..", "..")
DATA = os.path.join(ROOT, "assets", "data", "junk.json")
SCRIPTS = ["lily_junk_export.py", "lily_junk.py", "lily_solid.py", "lily_relief.py"]
KEEP = {"record": "gold_record", "glove": "lost_glove"}             # (the capsule's bear is drawn with the plushies: lily_plush_soft.py)
# blow by blow: what flies off (None = nothing), and what else is gone then
BLOWS = {
    "satellite": [("dish",), ("wing",), ("torn",), ("lens",)],
    "engine": [("pipe",), ("pump",), ("head",)],
    "car": [("screen",), ("wheel",), ("back wheel",), (None,)],
    "capsule": [("chute",), ("nose",), ("window",), (None,)],
    "beeper": [("whisker1",), ("whisker3",), ("whisker2",), ("whisker4", "lamp")],
    "toolbox": [("spanner",), ("driver",), ("tape",), ("lid", "latch")],
    "helmet": [("ear",), ("visor",), ("neck", "soil", "sprout")],
    "slab": [],
}
ROW = 5
PICTURES = ["meteor_junkearth_00.png"] + [f"meteor_junk{k}{n}_00.png" for n in LARGE for k in ("", "fall") + (("bits",) if BLOWS[n] else ())] + [f"find_{f}_00.png" for f in KEEP.values()]


def made_from():
    h = hashlib.sha256()
    for name in SCRIPTS:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def glow(px, seed=5):
    """What of it still glows: most at the bottom, in patches, and along its edges."""
    a = px[..., 3] > 0
    ys, xs = np.nonzero(a)
    yy, xx = np.mgrid[0:CH, 0:CW]
    low = (yy - ys.min()) / max(1, np.ptp(ys))
    inner = a & np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)
    s = 0.75 * low + 0.9 * (noise(xx / 7.0, yy / 6.0, seed) - 0.5) + 0.22 * (a & ~inner) + 0.1 * noise(xx / 2.0, yy / 2.0, seed + 1)
    s = np.floor(np.clip((s - 0.28) / 0.62, 0, 1) * 6) / 6
    tones = np.array([(110, 20, 16), (168, 34, 18), (222, 66, 22), (246, 118, 30), (255, 176, 62), (255, 224, 128), (255, 246, 200)], np.uint8)
    out = np.zeros_like(px)
    out[..., :3] = tones[(s * 6).astype(int)]
    out[..., 3] = np.where(a & (s > 0), np.clip(90 + 150 * s, 0, 235), 0)
    return out


def hum(px):
    """The slab's own light: its edge, thin, and what looks like very far away stars."""
    a = px[..., 3] > 0
    inner = a & np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)
    ring = np.zeros_like(a)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        ring |= np.roll(a, (dy, dx), (0, 1))
    yy, xx = np.mgrid[0:CH, 0:CW]
    far = inner & (noise(xx * 0.93 + 3, yy * 0.93, 21) > 0.9)
    out = np.zeros_like(px)
    out[a & ~inner] = (196, 224, 255, 255)
    out[ring & ~a] = (120, 164, 244, 120)
    out[far] = (236, 244, 255, 255)
    return out


def job(what):
    kind, name, *a = what
    if kind == "state":
        gone = [q for blow in BLOWS[name][:a[0]] for q in blow]
        px = lying(name, without=gone, opened=a[0] == len(BLOWS[name]) > 0)
        if name == "car" and a[0] >= 3:                                    # (without its wheels it sits down)
            px = np.concatenate([np.zeros_like(px[:4]), px[:-4]])
        return px
    if kind == "part":
        return lying(name, only=a[0], spin=(0, 0, 45 * a[1]))
    if kind == "fall":
        return falling(name, a[0])
    return small(name)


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
    jobs = [("small", n) for n in KEEP]
    for n in LARGE:
        jobs += [("state", n, k) for k in range(len(BLOWS[n]) + 1)] + [("fall", n, k) for k in range(12)]
        jobs += [("part", n, blow[0], k) for blow in BLOWS[n] if blow[0] for k in range(8)]
    with ProcessPoolExecutor(6) as pool:
        p = dict(zip(jobs, pool.map(job, jobs, chunksize=2)))
    save = lambda im, name: im.save(os.path.join(out, name))
    for n, id_ in KEEP.items():
        save(picture(p[("small", n)]), f"find_{id_}_00.png")
    im = Image.new("RGBA", (2 * CW, CH))
    im.paste(earth(False), (0, 0)), im.paste(earth(True), (CW, 0))
    save(im, "meteor_junkearth_00.png")
    pieces, cells_of = {}, {}
    for n in LARGE:
        whole = p[("state", n, 0)]
        cells = [p[("state", n, k)] for k in range(len(BLOWS[n]) + 1)] + [hum(whole) if n == "slab" else glow(whole)]
        cells_of[n] = cells
        im = Image.new("RGBA", (ROW * CW, (len(cells) + ROW - 1) // ROW * CH))
        for k, c in enumerate(cells):
            im.paste(picture(c), (k % ROW * CW, k // ROW * CH))
        save(im, f"meteor_junk{n}_00.png")
        im = Image.new("RGBA", (12 * 90, 90))
        for k in range(12):
            im.paste(picture(p[("fall", n, k)]), (k * 90, 0))
        save(im, f"meteor_junkfall{n}_00.png")
        l, t, r, _ = picture(whole).getbbox()
        one = {"blows": len(BLOWS[n]), "box": [l - CW // 2, r - CW // 2, CH - t], "parts": []}
        if n == "beeper":
            y, x = np.nonzero(lying(n, only="lamp")[..., 3])
            one["lamp"] = [float(round(x.mean() + 0.5 - CW / 2, 1)), float(round(y.mean() + 0.5 - CH, 1))]
        rows = []
        for blow in BLOWS[n]:
            if not blow[0]:
                one["parts"].append({})
                continue
            turns = [picture(p[("part", n, blow[0], k)]) for k in range(8)]
            boxes = [q.getbbox() for q in turns]
            size = [max(b[2] - b[0] for b in boxes) + 1 & ~1, max(b[3] - b[1] for b in boxes) + 1 & ~1]
            b = boxes[0]
            one["parts"].append({"at": [(b[0] + b[2]) / 2 - CW / 2, (b[1] + b[3]) / 2 - CH], "cell": size, "row": sum(q[0] for q in rows),
                                 "rest": [(b[3] - b[1] + 1) // 2 for b in boxes]})
            rows.append((size[1], [q.crop(b) for q, b in zip(turns, boxes)], size[0]))
        if rows:
            im = Image.new("RGBA", (8 * max(r[2] for r in rows), sum(r[0] for r in rows)))
            y = 0
            for high, turns, wide in rows:
                for k, q in enumerate(turns):
                    im.paste(q, (k * wide + (wide - q.width) // 2, y + (high - q.height) // 2))
                y += high
            save(im, f"meteor_junkbits{n}_00.png")
        pieces[n] = one
    with open(DATA, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"_about": "Written by Art/Pipeline/lily_junk_export.py, which explains it. Do not edit.", "made_from": mark, "pieces": pieces}, f, indent=1)
        f.write("\n")
    if "--sheet" in sys.argv:
        look = Image.new("RGBA", (6 * CW, 8 * CH), (88, 96, 114, 255))
        for y, n in enumerate(LARGE):
            for x in range(len(BLOWS[n]) + 2):
                hot = x > len(BLOWS[n])
                look.alpha_composite(earth(False), (x * CW, y * CH)), look.alpha_composite(picture(p[("state", n, 0 if hot else x)]), (x * CW, y * CH))
                if hot:
                    look.alpha_composite(picture(cells_of[n][-1]), (x * CW, y * CH))
                look.alpha_composite(earth(True), (x * CW, y * CH))
        look.resize((look.width * 2, look.height * 2), 0).save(sys.argv[sys.argv.index("--sheet") + 1])
    print(len(jobs), "drawings")


if __name__ == "__main__":
    main()
