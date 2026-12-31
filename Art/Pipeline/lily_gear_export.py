"""Writes the bows, strings and claw line parts drawn by lily_gear.py, the pickaxe parts of lily_pick_gear.py and the fishing rod's of lily_rod_gear.py for the game (read by src/Body/GearArt.cs).
  bow_<id>.png     one sheet: a column per frame, a row per step of the draw (only for bows that move or follow the draw)
  string_<id>.png  one period of the strip, its frames under each other; it repeats sideways
  shaft_ / core_ / pickl_ / pickr_<id>.png  a part of the pickaxe: a column per frame of the loop, a row per step of what it does with the
                   swing (lily_pick_gear.Moment); <id>_under.png = light that lies behind the whole pickaxe
  handle_ / barrel_ / hook_<id>.png  a part of the claw line, pointing left: its different pictures side by side, for the spool barrel
                   a row per cord;  cord_<id>.png  like a string
  rod_<id>.png     a fishing rod, pointing left: a column per frame;  line_<id>.png  like a string
  bobber_<id>.png  a column per frame; three rows: in the air, on the water, a bite (the last two cut off at the water)
  gear.json        sizes, where her hand holds each bow, and where its string is tied (behind the grip, up from it)
Usage: python -I lily_gear_export.py <assets/sprites/gear>"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_claw_moves as cm
import lily_gear as lg
import lily_pick_gear as lp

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


def claw(out):
    """The claw line. A part's front joint ("at") is where it meets what is in front of it (a hook: its tip); "length" = from there to
    the joint behind it (a handle: to where her hand closes). "clips" = which picture of the sheet shows when (lily_claw_moves.CLIPS):
    [their numbers, where it goes round again]; "wind" = the cord that goes by per picture of its "fly"."""
    info = {"frame_seconds": cm.MS / 1000, "handle": {}, "barrel": {}, "hook": {}}
    cords = [i for i, _, _ in cm.ALL_CORDS]
    for slot, table in (("handle", cm.HANDLES), ("barrel", cm.BARRELS), ("hook", cm.HOOKS)):
        for id, _, still in table:
            make, clips, wind = cm.CLIPS.get((slot, id)) or (
                (lambda a, f, o, bite: still(a, bite >= 0), {"wait": cm.loop(1), "held": cm.held(1)}, 0) if slot == "hook" else (lambda a, *_: still(a), {"wait": cm.loop(1)}, 0))
            sheet, seen, numbers, lengths = [], {}, {}, set()
            for name, (moments, back) in clips.items():
                numbers[name] = [[], back]
                for at in moments:
                    column = []
                    for cord in cords if id == "spool" else [None]:
                        a = lg.part()
                        lengths.add(make(a, *at, *([cord] if cord else [])))
                        column.append(a.render())
                    key = b"".join(c.tobytes() for c in column)
                    if key not in seen:
                        seen[key] = len(sheet)
                        sheet.append(column)
                    numbers[name][0].append(seen[key])
            assert len(lengths) == 1, f"{slot}_{id} changes its length"
            ys, xs = np.nonzero(np.max([c[..., 3] for column in sheet for c in column], axis=0))
            y0, y1, x0, x1 = ys.min() - 1, ys.max() + 2, xs.min() - 1, xs.max() + 2       # an empty edge, so a turned picture has no cut sides
            assert y0 >= 0 and x0 >= 0 and y1 <= lg.CH and x1 <= lg.CW, f"{slot}_{id}"
            save(np.concatenate([np.concatenate([row[y0:y1, x0:x1] for row in column], axis=0) for column in sheet], axis=1), os.path.join(out, f"{slot}_{id}.png"))
            info[slot][id] = {"size": [int(x1 - x0), int(y1 - y0)], "at": [int(lg.X0 - x0), float(lg.CY + 0.5 - y0)], "length": lengths.pop(), "clips": numbers}
            if wind:
                info[slot][id]["wind"] = wind
            if id == "spool":
                info[slot][id]["cords"] = cords
    return info | {"cord": strips(out, "cord", cm.ALL_CORDS)}


def strips(out, slot, table):
    info = {}
    for id, _, make in table:
        shots = [make(f).px for f in range(lg.FR)]
        strip = make(0)
        if same(shots):
            shots = shots[:1]
        save(np.concatenate(shots, axis=0), os.path.join(out, f"{slot}_{id}.png"))
        info[id] = {"period": strip.p, "half": strip.half, "frames": len(shots)}
    return info


# what a part does with the swing: (which value of the Moment, its steps). The game picks the row (PickLook.StepOf).
SWINGS = {"pickl_wing": ("fold", [k / 4 for k in range(5)]), "pickl_drill": ("spin", [0, 1.25, 2.5, 3.75]), "core_skull": ("jaw", [k / 4 for k in range(5)]),
          "core_heart": ("beat", [12, 6]), "shaft_pipe": ("hit", [k / 8 for k in range(9)])}
SWINGS |= {"pickr" + k[5:]: v for k, v in SWINGS.items() if k.startswith("pickl")}
LOOPS = {"pickl_" + k for k in ("flame", "bolt", "moon", "crystal", "ice", "cluster")} | {"core_" + k for k in ("lantern", "gear", "eye", "moon", "heart", "geode")} | {"shaft_ice"}
LOOPS |= {"pickr" + k[5:] for k in LOOPS if k.startswith("pickl")}
PARTS = [("shaft", "shaft", lp.SHAFTS), ("core", "core", lp.CORES), ("pickl", "left", lp.PICKS), ("pickr", "right", lp.PICKS)]


def pick_part(job):
    """One part of the pickaxe: writes its sheet (and the light behind it) and gives its numbers. Points are from the core's middle."""
    out, slot, side, id = job
    name = f"{slot}_{id}"
    goes, steps = SWINGS.get(name, (None, [None]))
    rows, light = [], []
    for step in steps:
        rows.append([]), light.append([])
        for f in range(lp.LOOP) if name in LOOPS else (0,):
            px, grip, tip = lp.build(**{side: id}, at=lp.Moment(f=f, **({goes: step} if goes else {})))
            under = np.zeros_like(px)
            if any(s[4] for s in lp.soft):
                px[px[..., 3] < 255] = 0
                for x, y, colour, k, _ in lp.soft:
                    under[y, x] = (*lp.rgb(colour), round(255 * k))
            rows[-1].append(px), light[-1].append(under)
    if name not in LOOPS:
        moved = lp.build(**{side: id}, at=lp.Moment(f=7, **({goes: steps[0]} if goes else {})))[0]
        assert np.array_equal(moved, rows[0][0]), f"{name} moves by itself: add it to LOOPS"

    def sheet(shots, path):
        ys, xs = np.nonzero(np.max([p[..., 3] for r in shots for p in r], axis=0))
        y0, y1, x0, x1 = ys.min() - 1, ys.max() + 2, xs.min() - 1, xs.max() + 2       # an empty edge, so a turned picture has no cut sides
        assert y0 >= 0 and x0 >= 0 and y1 <= lp.H and x1 <= lp.W, name
        save(np.concatenate([np.concatenate([p[y0:y1, x0:x1] for p in r], axis=1) for r in shots], axis=0), os.path.join(out, path))
        return {"size": [int(x1 - x0), int(y1 - y0)], "at": [int(lp.CX - x0), int(lp.CY - y0)]}
    info = sheet(rows, f"{name}.png") | {"frames": len(rows[0]), "steps": len(rows)}
    if goes:
        info["goes"] = goes
    if any(p.any() for r in light for p in r):
        info["under"] = sheet(light, f"{name}_under.png")
    if slot == "shaft":
        info["grip"] = [grip[0] - lp.CX, grip[1] - lp.CY]
    if slot == "pickl":
        info["tip"] = [tip[0] - lp.CX, tip[1] - lp.CY]
    return slot, id, info


def picks(out):
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(out, slot, side, id) for slot, side, parts in PARTS for id, _, _ in parts]
    info = {slot: {} for slot, _, _ in PARTS}
    with ProcessPoolExecutor(4) as pool:
        for slot, id, one in pool.map(pick_part, jobs):
            info[slot][id] = one
    return {"parts": info, "shapes": lp.SHAPES, "hits": lp.HITS}


def fishing(out):
    """Her fishing rod's parts (lily_rod_gear.py). A rod: where her fist holds it and where the line leaves it. A bobber: where the line is
    tied to it in each of its looks, and the point of it that is on the water."""
    import lily_rod_gear as lr                  # (only here: what it imports changes shared colours, so this runs in a process of its own)
    rods, bobs = {}, {}
    for id, _, _ in lr.RODS:
        shots = [lr.rod(id, f) for f in (range(lr.RF) if id in lr.MOVING else (0,))]
        ys, xs = np.nonzero(np.max([s[0][..., 3] for s in shots], axis=0))
        (gx, gy), (tx, ty) = shots[0][1:]
        assert all(s[2] == (tx, ty) for s in shots), f"rod_{id}: its tip moves"
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        save(np.concatenate([s[0][y0:y1, x0:x1] for s in shots], axis=1), os.path.join(out, f"rod_{id}.png"))
        rods[id] = {"size": [int(x1 - x0), int(y1 - y0)], "grip": [float(gx - x0), float(gy - y0)], "tip": [float(tx - x0), float(ty - y0)], "frames": len(shots)}
    for id, _, _ in lr.BOBBERS:
        rows = [[lr.bobber(id, look, f) for f in range(lr.RF)] for look in ("air", "sit", "bite")]
        if all(same([s[0] for s in r]) for r in rows):
            rows = [r[:1] for r in rows]
        save(np.concatenate([np.concatenate([s[0] for s in r], axis=1) for r in rows], axis=0), os.path.join(out, f"bobber_{id}.png"))
        bobs[id] = {"size": [lr.BW, lr.BH], "water": list(rows[0][0][2]), "ties": [list(r[0][1]) for r in rows], "frames": len(rows[0])}
    return {"rod": rods, "line": strips(out, "line", lr.LINES), "bobber": bobs}


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(1) as one, ProcessPoolExecutor(1) as other:
        line, rod = one.submit(claw, out), other.submit(fishing, out)
        data = {"frame_seconds": 0.11, "bows": bows(out), "strings": strips(out, "string", lg.STRINGS), "pickaxe": picks(out),
                "claw": line.result(), "fishing": rod.result()}
    with open(os.path.join(out, "gear.json"), "w", newline="\n") as f:
        json.dump(data, f, indent=1)
    print(f"wrote {len(data['bows'])} bows and {len(data['strings'])} strings, {sum(len(p) for p in data['pickaxe']['parts'].values())} parts of the pickaxe, "
          f"{sum(len(data['claw'][s]) for s in ('handle', 'barrel', 'hook', 'cord'))} of the claw line, "
          f"{sum(len(p) for p in data['fishing'].values())} of the fishing rod")
