"""Draws every item of lily_items.py and installs the layers the game stacks.
  assets/sprites/lily_base.png/.json      what turns a frame of assets/sprites/lily into the same frame without her own clothes
  assets/sprites/items/<item>.png/.json   what the item changes in each frame of that bare one
  assets/sprites/items_silly/, items_climb/, items_dance/   the same two for the silly walk, the climb up the beanstalk and her dance (SEPARATE)
A change is pixels: the new colour, or alpha 1 where the pixel is taken away. The .png holds the changed rectangles, the
.json says which frame each belongs to and where.
Usage: python lily_items_build.py [--work=<dir>] [--check=<dir of the old per-outfit sets>] [--no-install] [item ...]
--check composes every set and compares it, pixel by pixel, with the outfit drawn whole."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image

import lily_cache as cache
import lily_items as li
import lily_items_small
import lily_outfits as lo

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SPRITES = os.path.join(ROOT, "assets", "sprites")
OWN = os.path.join(SPRITES, "lily")
FRAME = re.compile(r"^(?!face-).*_\d\d\.png$")      # face strips are not layered: the game masks them by what is over them
BACK_VIEW = re.compile(r"^(dive(_climb)?|climb(_down)?)_\d\d\.png$")   # frames that show her from behind
SEPARATE = {"items_silly": re.compile(r"^sillyp?_side_"), "items_climb": re.compile(r"^climb_"), "items_dance": re.compile(r"^dance(up)?_")}      # frames whose layers go into sheets of their own, and where
BENT_VIEW = re.compile(r"^dive_\d\d\.png$")          # bent over into the bin
ERASE = np.array((255, 0, 255, 1), np.uint8)
OWN_ITEMS = ["own_top", "own_bottom", "own_pouch"]
SETTLE_LIMIT = 48       # pixels in one frame that may be settled; more than that is a fault in a drawing, not interplay


def draw(work, name):
    out = os.path.join(work, name)
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, "lily_anim.py"), out, f"--outfit={name}", f"--like={OWN}/animations.json", "--frames-only"],
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", LILY_DEPS=out + ".deps"))
    if r.returncode:
        raise RuntimeError(f"{name}: {r.stderr[-3000:]}")
    return out


def load(path):
    a = np.array(Image.open(path).convert("RGBA"))
    a[a[..., 3] == 0] = 0
    return a


def frames(folder):
    return {f: load(os.path.join(folder, f)) for f in sorted(os.listdir(folder)) if FRAME.match(f)}


HEAD_ROWS = 76                              # above it a hat may paint skin on purpose, where it hides a horn


def _hers(px):
    """Pixels in the colours of her red skin."""
    m = np.zeros(px.shape[:2], bool)
    for mat in ("red", "red_far", "patch"):
        if mat in lo.MAT:
            m |= lo.is_mat(px, mat)
    return m


def same_light(bare, own, drawn):
    """Her skin beside her own clothes catches a slightly other light than it does bare. As a difference that would go into
    the clothes' layers, and lie as red specks on top of whatever else she wears there: so she is lit the same way in
    both. Changes bare and the drawn frames (a list) in place."""
    m = _hers(bare) & _hers(own) & (bare != own).any(-1)
    m[:HEAD_ROWS] = False
    bare[m] = own[m]
    for px in drawn:
        at = m & _hers(px)
        px[at] = own[at]


def layer(bare, worn):
    out = np.zeros_like(bare)
    d = (bare != worn).any(-1)
    out[d] = worn[d]
    out[d & (worn[..., 3] == 0)] = ERASE
    return out if d.any() else None


def tidy_pouch(l):
    """Her pouch lies over whatever she wears: a skin pixel or a lone speck left in its layer would show on her shirt."""
    on = l[..., 3] > 0
    p = np.pad(on, 1).astype(int)
    near = sum(p[1 + a:p.shape[0] - 1 + a, 1 + b:p.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
    l[(on & (near == 0)) | (_hers(l) & (l[..., 3] > 1))] = 0
    return l


def compose(bare, layers):
    """As the game does it: take away what any layer takes away, then paint them in order."""
    out = bare.copy()
    for l in layers:
        out[l[..., 3] == 1] = 0
    for l in layers:
        m = l[..., 3] > 1
        out[m] = l[m]
    return out


def rank(i, order):
    """An item's place in a stacking order: its first slot's, or just after the slot it says it lies over."""
    over = li.ITEMS[i].get("over")
    return order.index(over) + 0.5 if over else min(order.index(s) for s in li.ITEMS[i]["slots"].split())


def ordered(ids):
    return sorted(ids, key=lambda i: rank(i, li.ORDER))


def for_frame(ids, f):
    """The stacking for this frame: in side views and from behind, what hangs down her back lies over her top and bottom
    (li.ORDER_SIDE, li.ORDER_BACK)."""
    if BENT_VIEW.match(f) and any("back" in li.ITEMS[i]["slots"].split() for i in ids):
        ids = [i for i in ids if li.ITEMS[i]["slots"] != "tail"]     # her tail is under the cape: nothing tied to it shows
    order = li.ORDER_SIDE if "_side_" in f else li.ORDER_BACK if BACK_VIEW.match(f) else None
    return ids if order is None else sorted(ids, key=lambda i: rank(i, order))


def loadout(ids):
    filled = {s for i in ids for s in li.ITEMS[i]["slots"].split()}
    return ordered(ids + [f"own_{s}" for s in ("top", "bottom", "pouch") if s not in filled])


def settle(layers, bare, own):
    """Her own three pieces are each drawn alone, but the drawing does not add up piece by piece: her arm is put back over
    the belt only where the pouch is drawn, and the side views light some skin differently by what else is on her. Where
    the three stacked differ from her own frame, set those pixels in her own layers so that they do not. A frame further
    off than SETTLE_LIMIT is left alone (and counted as differing). Changes `layers`; returns (pixels, frames)."""
    pixels = frames_ = 0
    for f in own:
        ids = for_frame(loadout([]), f)
        got = compose(bare[f], [layers[i][f] for i in ids if f in layers[i]])
        ys, xs = np.nonzero((got != own[f]).any(-1))
        if not 0 < len(ys) <= SETTLE_LIMIT:
            continue
        pixels, frames_ = pixels + len(ys), frames_ + 1
        for y, x in zip(ys, xs):
            want = own[f][y, x]
            touch = [i for i in ids if f in layers[i] and layers[i][f][y, x, 3]]
            near = [i for i in ids if f in layers[i] and layers[i][f][max(0, y - 2):y + 3, max(0, x - 2):x + 3, 3].any()]
            top = (touch or near or ids)[-1]
            if (want == bare[f][y, x]).all() or want[3] == 0:
                for i in touch:
                    layers[i][f][y, x] = 0
                if (want == bare[f][y, x]).all():
                    continue
                want = ERASE
            layers[top].setdefault(f, np.zeros_like(bare[f]))[y, x] = want
        for i in ids:
            if f in layers[i] and not layers[i][f][..., 3].any():
                del layers[i][f]
    return pixels, frames_


SHEET_WIDTH = 1024


def save_sheet(path, images):
    """One picture holding every changed rectangle (path.png), and where each goes (path.json): file -> [x, y, w, h in the
    sheet, then its place in the frame]. Files are left alone when nothing differs, so Godot does not import them again."""
    cells = []
    for f, a in images.items():
        ys, xs = np.nonzero(a[..., 3])
        if len(ys):
            cells.append((f, int(xs.min()), int(ys.min()), a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
    cells.sort(key=lambda c: (-c[3].shape[0], -c[3].shape[1], c[0]))
    index, x, y, row = {}, 0, 0, 0
    for f, dx, dy, cut in cells:
        h, w = cut.shape[:2]
        if x + w > SHEET_WIDTH:
            x, y, row = 0, y + row, 0
        index[f] = [x, y, w, h, dx, dy]
        x, row = x + w, max(row, h)
    sheet = np.zeros((max(1, y + row), SHEET_WIDTH, 4), np.uint8)
    for f, dx, dy, cut in cells:
        sx, sy, w, h = index[f][:4]
        sheet[sy:sy + h, sx:sx + w] = cut
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = "{\n" + ",\n".join(f'  "{f}": {json.dumps(index[f])}' for f in sorted(index)) + "\n}\n"
    png, js = path + ".png", path + ".json"
    old = open(js).read() if os.path.exists(js) else ""
    if old == text and os.path.exists(png) and np.array_equal(np.array(Image.open(png).convert("RGBA")), sheet):
        return 0
    Image.fromarray(sheet, "RGBA").save(png, optimize=True)
    with open(js, "w", newline="\n") as out:
        out.write(text)
    return 1


STAMP = "stamp.json"


def installed():
    """The sheets the game loads."""
    paths = [os.path.join(SPRITES, "lily_base" + e) for e in (".png", ".json")]
    for folder in (os.path.join(SPRITES, f) for f in ("items", *SEPARATE)):
        if os.path.isdir(folder):
            paths += [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith((".png", ".json"))]
    return paths


def state(deps, own_names):
    """Everything the layers come from and what was installed: the same as last time = nothing to draw."""
    like = json.load(open(os.path.join(OWN, "animations.json")))
    return {"inputs": cache.fingerprint(deps), "own": cache.fingerprint(os.path.join(OWN, f) for f in own_names),
            "like": [like["crop_box"], like["grab_shift"], like["hang_rig"]["boxes"]],
            "items": list(li.ITEMS), "sheets": cache.fingerprint(installed())}


def main():
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    work = opt.get("work", os.path.join(ROOT, "Art", "Work", "items"))
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or [n for n in li.ITEMS if n != "bare"]
    if any(n in OWN_ITEMS for n in names):          # they are settled together
        names += [n for n in OWN_ITEMS if n not in names]
    whole_run = len(sys.argv) == 1 or all(a.startswith("--work=") or a == "--force" for a in sys.argv[1:])
    stamp = os.path.join(work, STAMP)
    if whole_run and "--force" not in sys.argv and os.path.exists(stamp):
        old = json.load(open(stamp))
        if old["state"] == state(old["deps"], old["own_names"]):
            print("clothes layers: nothing they are drawn from has changed")
            print(lily_items_small.write(SPRITES))
            return
    started = time.time()
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 4) - 2)) as pool:
        dirs = dict(zip(["bare"] + names, pool.map(lambda n: draw(work, n), ["bare"] + names)))
    bare = frames(dirs["bare"])
    own = {f: load(os.path.join(OWN, f)) for f in bare if os.path.exists(os.path.join(OWN, f))}
    layers = {}
    lit = {f: a.copy() for f, a in bare.items()}
    for f in own:
        same_light(bare[f], own[f], [])
    for n in names:
        drawn = frames(dirs[n])
        assert set(drawn) == set(bare), (n, set(drawn) ^ set(bare))
        for f in own:
            same_light(lit[f].copy(), own[f], [drawn[f]])
        layers[n] = {f: l for f in bare if (l := layer(bare[f], drawn[f])) is not None}
        if n == "own_pouch":
            layers[n] = {f: tidy_pouch(l) for f, l in layers[n].items()}

    def whole(ids, f):
        return compose(bare[f], [layers[i][f] for i in for_frame(loadout(ids), f) if f in layers[i]])

    bad = 0
    if all(n in layers for n in OWN_ITEMS):
        print("her own layers settled: %d pixels in %d frames" % settle(layers, bare, own))
        off = {f: int((whole([], f) != own[f]).any(-1).sum()) for f in own}
        off = {f: d for f, d in off.items() if d}
        print(f"her own clothes composed: {len(own) - len(off)} of {len(own)} frames exact", list(off.items())[:6])
        bad += len(off)
        if "check" in opt:
            for s, ids in li.SETS.items():
                if not all(i in layers for i in ids):
                    continue
                old = os.path.join(opt["check"], s)
                off = {}
                for f in own:
                    ref = load(os.path.join(old, f)) if os.path.exists(os.path.join(old, f)) else own[f]
                    d = int((whole(ids, f) != ref).any(-1).sum())
                    if d:
                        off[f] = d
                print(f"{s}: {len(own) - len(off)} of {len(own)} exact", sorted(off.items(), key=lambda kv: -kv[1])[:6])
                bad += len(off)
    if "--no-install" not in sys.argv:
        def install(usual, apart, all_):
            n = save_sheet(usual, {f: l for f, l in all_.items() if not any(p.match(f) for p in SEPARATE.values())})
            return n + sum(save_sheet(os.path.join(SPRITES, folder, apart), {f: l for f, l in all_.items() if p.match(f)}) for folder, p in SEPARATE.items())
        n = install(os.path.join(SPRITES, "lily_base"), "_base",
                    {f: l for f in own if (l := layer(own[f], bare[f])) is not None})
        for name in names:
            n += install(os.path.join(SPRITES, "items", name), name, layers[name])
        print("installed,", n, "sheets new or changed")
        print(lily_items_small.write(SPRITES))
    print("done", bad, "frames differ")
    if whole_run and not bad:
        deps = set()
        for d in dirs.values():
            deps.update(json.load(open(d + ".deps")))
        deps.update(cache.always())
        if not cache.changed_since(deps, started):
            json.dump({"deps": sorted(deps), "own_names": sorted(own), "state": state(deps, sorted(own))}, open(stamp, "w"), indent=1)


if __name__ == "__main__":
    main()
