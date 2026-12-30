"""Moving parts for the claw line: proposals for review, nothing here is in the game yet.
    python -I Art/Pipeline/lily_claw_moves.py Art/Work/gear     -> claw_moving.gif, claw_moving_frames.png

Two kinds of movement: by itself (f = frame of a loop of N, always running while she has the device out) and with the shot (out = how far
the cord is out, so wheels and spools turn with it; bite = frames since the hook got there, -1 = it is not there)."""
import math
import os
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_gear as lg
from lily_gear import R, L, P, D, X0, CY, CORDS, STRIPS, stamp, lay

N, MS, FAR = 48, 80, 30


def shot(f):
    """The preview's trip: held ready, out, bitten, reeled in. -> (out, bite)"""
    if f < 16: return 0, -1
    if f < 20: return (f - 15) * FAR / 5, -1
    if f < 34: return FAR, f - 20
    if f < 44: return FAR * (44 - f) / 11, f - 20
    return 0, -1


def wave(f, period, phase=0.0):
    return math.sin(2 * math.pi * (f / period + phase))


def wipe(a, x0, y0, x1, y1):
    a.mat[CY + y0:CY + y1 + 1, X0 + x0:X0 + x1 + 1] = ""


# ---- handles ----

def h_vine(a, f, out, bite):
    for i in range(80):
        t = i / 79 * math.pi
        x, y, w = 9.5 * math.sin(t), -6.5 * math.cos(t), math.sin(i * 0.55)
        D(a, round(x), round(y), "g_wood", 0 if w > 0 else 2)
        D(a, round(x - 1), round(y), "g_leaf" if w > 0 else "g_wood", 1)
    for k, (x, y) in enumerate(((4, -8), (7, 7), (11, -3))):                   # each leaf nods in its own time
        up = 1 if wave(f, 24, k / 3) > 0.3 else 0
        for dx, dy, t in ((0, 0, 1), (1, 0, 0), (1, -1 + up, 0), (2, -1 + up, 1)):
            D(a, x + dx, y + dy, "g_leaf", t)
    return 8


def h_iron(a, f, out, bite):
    pull = 2 if 15 <= f < 20 else 0
    n = lg.h_iron(a)
    if pull:                                                                   # she pulls the trigger
        wipe(a, 3, 3, 6, 5)
        L(a, [(5, 3), (6, 4), (7, 5)], "g_brass", 0)
    return n


def h_guard(a, f, out, bite):
    n = lg.h_guard(a)
    k = f % 24
    if 4 <= k < 16:                                                            # a gleam runs along the gold, the ruby answers
        path = [(1, -4), (2, -5), (3, -6), (4, -6), (5, -6), (6, -6), (7, -6), (8, -6), (9, -5), (10, -4), (11, -2), (12, -2)]
        D(a, *path[k - 4], "g_white", 0)
    if 16 <= k < 19:
        D(a, 12, 0, "g_white", 0), D(a, 13, 0, "g_candy", 0)
    return n


# ---- barrels ----

def r_drum(a, f, out, bite):
    n = lg.r_drum(a)
    R(a, 8, -4, 9, 4, "teal")
    y = (0, 2, 4, None, None, -4, -2)[int(out / 3) % 7]                        # it turns while the cord runs, so the gem goes round
    if y is not None:
        h = 1 if abs(y) < 3 else 0
        R(a, 8, y - h, 9, y + h, "gem", 1), D(a, 8, y - h, "gem", 0)
    return n


def r_spool(a, f, out, bite, cord="candy"):
    n = lg.r_spool(a, cord)
    m, t = "g_wound_" + cord, int(out / 2) % 3
    R(a, 5, -4, 12, 4, m)
    for x in range(5, 13):
        for y in range(-4, 5):
            if (x + y + t) % 3 == 0:
                D(a, x, y, m, 2)
    D(a, 8, 0, "gem", 0), D(a, 9, 0, "gem", 1)
    return n


def r_log(a, f, out, bite):
    n = lg.r_log(a)
    if 24 <= f < 41 and f not in (31, 32):                                     # somebody lives in there, and looks out while the hook is away
        for y in (-1, 1):
            D(a, 1, y, "g_ember", 0)
    return n


def r_glass(a, f, out, bite):
    n = lg.r_glass(a)
    R(a, 4, -3, 14, 3, "g_violet")
    for k, (x, y) in enumerate(((6, -1), (9, 1), (12, -2), (11, 2), (7, 2), (14, 0))):      # the stars drift by and twinkle
        x = 4 + (x - 4 + f * 11 // N) % 11
        s = wave(f, 16, k / 6)
        if s > -0.6:
            D(a, x, y, "g_white" if s > 0.6 else "g_violet", 0)
    return n


def r_clock(a, f, out, bite):
    R(a, 3, -4, 11, 4, "g_brass")
    cx, cy = X0 + 7, CY
    a.fill(a.mask("ellipse", [cx - 5, cy - 5, cx + 5, cy + 5]), "g_brass")
    turn = (int(out / 4) % 2) * math.pi / 8
    for k in range(8):
        t = k * math.pi / 4 + turn
        x, y = cx + 6 * math.cos(t), cy + 6 * math.sin(t)
        a.put(round(x), round(y), "g_brass", 0 if y < cy else 2)
    a.fill(a.mask("ellipse", [cx - 3, cy - 3, cx + 3, cy + 3]), "g_iron")
    t = (f // 6 + int(out / 3)) * math.pi / 4 - math.pi / 2                    # it ticks, and races while the cord runs
    for r in (0, 1, 2):
        a.put(cx + round(r * math.cos(t)), cy + round(r * math.sin(t)), "g_white", 0)
    lg.muzzle(a, "g_iron", 3)
    return 13


def r_cannon(a, f, out, bite):
    n = lg.r_cannon(a)
    wipe(a, 12, -11, 16, -9)
    burn = 0 if f < 6 else min(2, (f - 6) // 4) if f < 16 else None             # the fuse burns down, then it goes off
    if burn is None:
        wipe(a, 12, -9, 14, -7)
    else:
        wipe(a, 13, -9, 13, -9 + burn)
        y = -9 + burn
        D(a, 13, y, "g_ember", f % 2), D(a, 14 - 2 * (f // 2 % 2), y - 1, "g_ember", 0)
    return n


def r_ribs(a, f, out, bite):
    n = lg.r_ribs(a)
    for x in range(3, 14):                                                     # the ember breathes from one end to the other
        for y in (-1, 0, 1):
            if (x + 1) % 3 or y == 0:
                D(a, x, y, "g_ember", round(1 - 1.0 * wave(f, 24, -x / 14) + (0.5 if y else 0)) if not out else 0 if y == 0 else 1)
    for x in (4, 7, 10, 13):
        D(a, x - 1, -1, "bone", 1), D(a, x - 1, 0, "bone", 1), D(a, x - 1, 1, "bone", 1)
    return n


# ---- hooks ----

def o_shard(a, f, out, bite):
    n = lg.o_shard(a, bite >= 0)
    k = f % 24 - 6
    for y in (-2, -1, 0, 1, 2):
        x = 1 + k + (1 if y > 0 else 0)
        if 0 <= k < 9 and x > 1 + abs(y) * 1.6 and x < 9:                      # a gleam runs over the crystal
            D(a, x, y, "white", 0)
    return n


def o_claw(a, f, out, bite):
    """Fingers wiggle while it waits, spread on the way, grab."""
    R(a, 8, -3, 12, 3, "red")
    for x, y in ((9, -1), (11, 1), (10, 2)):
        D(a, x, y, "red", 2)
    spread = 0 if not out else 1 if bite < 0 else 0.35 if bite in (0, 1) else 0.75
    for s, t, ph in ((-1, 0, 0.0), (0, 1, 0.33), (1, 2, 0.66)):
        w = (1 if wave(f, 12, ph) > 0.4 else 0) if not out else 0
        y1, y2 = round(s * (3 + 4 * spread)), round(s * (2 + 4 * spread))
        L(a, [(8, round(s * 2.4)), (5, y1), (3 - (spread > 0) + w, y2)], "red", t, 2)
        for k in (1, 2):
            D(a, 3 - (spread > 0) + w - k, y2 + (-s * (k - 1) if spread else 0), "claw", k - 1)
    R(a, 11, -4, 12, 4, "g_gold")
    return 13


def o_skull(a, f, out, bite):
    """Its teeth chatter on the way; it bites, and gnaws a little; the ember in its eye flickers."""
    gap = (0 if not out else (1 + 3 * (f % 2)) if bite < 0 else (4, 1, 0)[bite] if bite < 3 else 1 if bite % 6 < 2 else 0)
    P(a, [(0, -1 - gap), (1, -3 - gap), (6, -4 - gap), (9, -6), (13, -5), (13, 1), (7, -(gap // 2))], "bone")
    P(a, [(1, 2 + gap), (7, 1 + gap // 2), (12, 1), (12, 3), (7, 4 + gap // 2), (2, 3 + gap)], "bone", 2)
    e = (0, 1, 0, 0, 2, 0, 1, 1)[f // 2 % 8]
    D(a, 9, -3, "g_ember", e), D(a, 10, -3, "g_ember", min(2, e + 1)), D(a, 2, -3 - gap, "bone", 3)
    for k, x in enumerate((1, 3, 5)):
        up = -gap + (k * gap) // 6
        D(a, x, up, "g_white", 0)
        if gap > 2:
            D(a, x, up + 1, "g_white", 0), D(a, x + 1, gap - k * gap // 6, "g_white", 1)
    L(a, [(11, -6), (14, -9)], "horn", 0, 2)
    R(a, 12, -3, 13, 3, "bronze")
    return 14


def o_bloom(a, f, out, bite):
    """The bud breathes, opens on the way out in steps, and the flower nods."""
    s = 0 if not out else 0.55 if bite < 1 else 1.0 if bite % 12 < 8 else 0.88
    if s == 0:
        n = lg.o_bloom(a, False)
        if wave(f, 16) > 0.2:
            D(a, 5, -4, "g_petal", 0), D(a, 6, -4, "g_petal", 0), D(a, 5, 4, "g_petal", 2), D(a, 6, 4, "g_petal", 2)
        return n
    for g, t in ((-1, 0), (1, 1)):
        y = lambda v: round(v * g * s)
        b = round((1 - s) * -3)
        P(a, [(9, 0), (7 + b, y(5)), (4 + b, y(8)), (3 + b, y(5)), (6, y(1))], "g_petal", t)
        P(a, [(9, y(2)), (10 + b, y(7)), (8 + b, y(9)), (7 + b, y(5))], "g_petal", t + 1)
    P(a, [(8, -2), (2, 0), (8, 2)], "g_gold", 1)
    D(a, 1, 0, "g_gold", 0), D(a, 5, 0, "g_gold", 0)
    R(a, 9, -2, 11, 2, "g_leaf")
    return 12


def o_flake(a, f, out, bite):
    """Grows arm by arm on the way, and glitters."""
    if out and bite < 1:
        n, c = 5, 6
        R(a, 1, 0, 11, 0, "g_ice", 0)
        for s in (-1, 1):
            L(a, [(c, 0), (c - n // 2, n * s)], "g_ice", 0 if s < 0 else 1), L(a, [(c, 0), (c + n // 2, n * s)], "g_ice", 1 if s < 0 else 2)
            L(a, [(3, 0), (0, 3 * s)], "g_ice", 0)
        R(a, 10, -2, 11, 2, "g_silver")
    else:
        lg.o_flake(a, bite >= 1)
    spots = ((3, -7), (9, 7), (1, -4), (3, 7), (9, -7), (1, 4)) if bite >= 1 else ((4, -4), (8, 4), (1, 0), (4, 4), (8, -4), (6, 0))
    if f % 4 < 2:
        D(a, *spots[f // 4 % 6], "g_white", 0)
    return 12


def o_glove(a, f, out, bite):
    """Shakes itself loose while it waits, opens on the way, grabs, and squeezes now and then."""
    if not out or bite >= 0:
        top, rows = lg.GLOVE_GRAB if out else lg.GLOVE_FIST
    else:
        top, rows = lg.GLOVE_GRAB
    rows = rows.strip("\n").split("\n")
    if bite in (0, 1) or (bite > 5 and bite % 8 < 2):                          # squeezed: fingers and thumb a pixel nearer to each other
        rows, top = rows[:8] + rows[10:], top + 1
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                D(a, x, top + y, "g_glove", "Wws#".index(c))
    R(a, 11, -3, 11, 3, "g_glove", 3), R(a, 12, -5, 13, 5, "g_glove"), R(a, 14, -4, 14, 4, "g_candy")
    return 15


MOVES = [   # words, (handle, barrel, hook, cord), which slot moves, its drawing
    ("Handle: twigs nod", ("vine", "log", "shard", "vine"), 0, h_vine), ("Handle: she pulls the trigger", ("iron", "cannon", "anchor", "chain"), 0, h_iron),
    ("Handle: gleam, ruby answers", ("guard", "scale", "shard", "braid"), 0, h_guard), ("Barrel: drum turns", ("bronze", "drum", "talon", "braid"), 1, r_drum),
    ("Barrel: spool winds", ("candy", "spool", "talon", "candy"), 1, r_spool), ("Barrel: a lodger in the log", ("ring", "log", "fang", "vine"), 1, r_log),
    ("Barrel: stars drift", ("bronze", "glass", "flake", "star"), 1, r_glass), ("Barrel: clock ticks, races", ("bronze", "clock", "anchor", "chain"), 1, r_clock),
    ("Barrel: fuse burns down", ("iron", "cannon", "anchor", "chain"), 1, r_cannon), ("Barrel: ember breathes", ("bone", "ribs", "fang", "fire"), 1, r_ribs),
    ("Hook: gleam on the shard", ("horn", "scale", "shard", "braid"), 2, o_shard), ("Hook: her claw wiggles, grabs", ("ring", "scale", "claw", "braid"), 2, o_claw),
    ("Hook: skull chatters, gnaws", ("bone", "ribs", "skull", "spine"), 2, o_skull), ("Hook: bloom opens", ("vine", "log", "bloom", "vine"), 2, o_bloom),
    ("Hook: flake grows, glitters", ("bronze", "glass", "flake", "star"), 2, o_flake), ("Hook: glove squeezes", ("candy", "spool", "glove", "candy"), 2, o_glove)]


def cell(move, f):
    _, ids, slot, make = move
    out, bite = shot(f)

    def one(k, table, *args):
        if k != slot:
            return lg.draw(table, ids[k], *args)
        a = lg.part()
        n = make(a, f, out, bite)
        return a.render(), n
    hp, back = one(0, lg.HANDLES)
    bp, n = one(1, lg.BARRELS, *((ids[3],) if ids[1] == "spool" else ()))
    op, m = one(2, lg.HOOKS, bite >= 0)
    cv = np.zeros((34, 88, 4))
    front = 88 - 15 - back - n
    if out:
        lay(cv, [(front - out - 1, 18.5), (front + 1, 18.5)], STRIPS[ids[3]](f // 2 % lg.FR))
    at = (X0, CY + 0.5)
    stamp(cv, hp, at, (front + n, 18.5)), stamp(cv, bp, at, (front, 18.5))
    stamp(cv, op, (X0 + m, CY + 0.5), (front + (1 if not out else -out), 18.5))
    return cv


def sheet(f, cols=4, zoom=3):
    return lg.page([[(m[0], lg.tile(cell(m, f), zoom)) for m in MOVES[i:i + cols]] for i in range(0, len(MOVES), cols)])


if __name__ == "__main__":
    out = sys.argv[1]
    frames = [sheet(f) for f in range(N)]
    pick = (0, 11, 17, 21, 26)
    first = Image.new("RGB", (frames[0].width, frames[0].height * len(pick)))
    for k, f in enumerate(pick):
        first.paste(frames[f], (0, k * frames[0].height))
    pal = first.quantize(255)
    frames = [i.quantize(palette=pal, dither=Image.Dither.NONE) for i in frames]
    frames[0].save(os.path.join(out, "claw_moving.gif"), save_all=True, append_images=frames[1:], duration=MS, loop=0)
    lg.page([[(f"{m[0]}" if k == 0 else "", lg.tile(cell(m, f), 2)) for k, f in enumerate((0, 8, 12, 17, 20, 23, 40))] for m in MOVES], os.path.join(out, "claw_moving_frames.png"), gap=6)
