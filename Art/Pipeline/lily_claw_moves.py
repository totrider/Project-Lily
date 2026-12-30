"""Moving parts for the claw line, and the parts that were drawn as moving ones (the spider's set, tooth, root). lily_gear_export.py writes
them for the game (CLIPS); run by itself it draws review sheets:
    python -I Art/Pipeline/lily_claw_moves.py Art/Work/gear     -> claw_moving.gif, claw_moving_frames.png
    ... Art/Work/gear new                                       -> claw_new.gif, claw_new_frames.png (the redrawn grabbers, the spider's set)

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

N, MS, FAR = 48, 80, 30           # MS = how long a picture stays, in the game too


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


def o_grab(make):
    """Talon and fang: the claws come apart on the way, snap shut on what they bite, and hold."""
    return lambda a, f, out, bite: make(a, 0 if not out else (0.35 if f < 17 else 0.7 if f < 18 else 1.0) if bite < 0 else (1.0, 0.5, 0.35)[bite] if bite < 3 else 0.5)


# ---- the spider's set (the user's idea): a ball of web that splats into a net, a ribbon of web for a cord, a spider for a barrel -----

lg.lh.MAT.update({"g_web": ("ffffff", "e6ecfa", "b7c2dc", "56607e"), "g_spider": ("a08fca", "67568f", "463a66", "191330")})


def s_web(f):
    s = lg.Strip(12, 3)
    for x in range(12):
        y = round(2.6 * math.sin(math.pi * x / 12))
        s.put(x, y, "aab6d4"), s.put(x, -y, "d5def2")                         # threads that sag between the knots
        s.put(x, 0, "ffffff")
    s.put(0, 1, "e6ecfa"), s.put(0, -1, "ffffff")
    s.put(f * 12 // lg.FR, 0, "8fd0f5")                                       # a drop of dew runs along it
    return s


lg.STRIPS["web"] = s_web


def o_web(a, f, out, bite):
    if bite < 0 or not out:
        tail = 2 if out else 0                                                 # a wound ball; in flight it stretches and trails threads
        a.fill(a.mask("ellipse", [X0 - (1 if out else 0), CY - 4 + (1 if out else 0), X0 + 8 + tail, CY + 4 - (1 if out else 0)]), "g_web", 1)
        for k in range(-8, 14, 3):
            for y in range(-4, 5):
                x = k + y + (f // 3 % 3 if out else 0)
                if a.mat[CY + y, X0 + x] == "g_web":
                    D(a, x, y, "g_web", 2)
        for x, y in ((2, -2), (3, -3), (4, -3), (3, -2)):
            D(a, x, y, "g_web", 0)
        if out:
            L(a, [(9, -2), (12, -5 + f % 2)], "g_web", 1), L(a, [(9, 2), (12, 5 - f % 2)], "g_web", 2)
    else:
        big = (6, 11, 9.4)[bite] if bite < 3 else 10             # splat: past its size, back, and it hangs there trembling
        c, squash = 6, 0.72
        ends = [(c + big * squash * math.cos(k * math.pi / 4 + 0.2), big * math.sin(k * math.pi / 4 + 0.2)) for k in range(8)]
        for k, (x, y) in enumerate(ends):
            L(a, [(c, 0), (round(x), round(y))], "g_web", 0)
        for r, t in ((0.45, 1), (0.82, 1)):
            for k in range(8):
                p, q = ends[k], ends[(k + 1) % 8]
                at = lambda e, m: (round(c + (e[0] - c) * m), round(e[1] * m))
                mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                L(a, [at(p, r), at(mid, r * 0.9), at(q, r)], "g_web", t)
        if f % 8 < 3:
            D(a, *((round(ends[f // 8 % 8][0] * 0.82 + c * 0.18), round(ends[f // 8 % 8][1] * 0.82))), "g_ice", 0)
    R(a, 9, -1, 11, 1, "g_web", 1)
    return 12


# W light, w base, s shade, r red, e eye, # ink; the legs are added in code
SPIDER_BODY = """
....WWWWW.........
...WWwwwww..WWW...
..WWwwwwwww#WwwWw.
..WwrrwrrwwwweeewW
..wwwrrrwwwwwee#ww
..wwrrwrrwwwwwwwww
..swwwwwwws#swwws.
...sswwwss..sss...
....sssss........."""


def r_spider(a, f, out, bite):
    """She shoots from the end spiders shoot from; the face looks back at Lily."""
    for s in (-1, 1):
        for k, (x, knee, foot) in enumerate(((5, 4, 2), (8, 7, 6), (11, 11, 11), (13, 14, 16))):      # four legs a side, stepping in turn
            lift = 1 if wave(f, 16, k / 4 + (0.5 if s > 0 else 0)) > 0.5 else 0
            t = 1 if s < 0 else 2
            D(a, x, 4 * s, "g_spider", t), D(a, knee, 5 * s, "g_spider", t), D(a, knee, 6 * s, "g_spider", t)
            for y in range(7, 10 - lift):
                D(a, foot, y * s, "g_spider", t)
    for y, row in enumerate(SPIDER_BODY.strip("\n").split("\n")):
        for x, c in enumerate(row):
            if c in "Wws#":
                D(a, x, y - 4, "g_spider", "Wws#".index(c))
            elif c != ".":
                shut = c == "e" and f in (10, 11, 40)
                D(a, x, y - 4, "g_candy" if c == "r" else "g_spider" if shut else "g_white", 1 if c == "r" else 2 if shut else 0)
    R(a, 0, -1, 2, 1, "g_web")
    return 18


def h_web(a, f, out, bite):
    L(a, [(0, -2), (4, -7), (9, -8)], "g_wood", 0), L(a, [(0, 2), (4, 7), (9, 8)], "g_wood", 2)      # a forked twig with a web in the fork
    L(a, [(1, 0), (8, 0)], "g_web", 0)
    for x, h in ((3, 4), (6, 6)):                                                  # two threads across, sagging toward the barrel
        L(a, [(x + 1, -h), (x, 0), (x + 1, h)], "g_web", 1)
    R(a, 9, -8, 10, 8, "g_web", 1)                                                 # and silk wound round the grip
    for y in range(-7, 9, 3):
        D(a, 9, y, "g_web", 3), D(a, 10, y - 1, "g_web", 3)
    if wave(f, 24) > 0.6:
        D(a, 3, 0, "g_ice", 1), D(a, 6, 0, "g_ice", 1)
    return 9


def o_tooth(a, f, out, bite):
    """One great curved tooth, lashed on with cord; it stays a tooth. Two small ones lie along it and swing out as barbs when it bites."""
    o = 0 if bite < 0 else 1.0 if bite > 1 else 0.5
    dig = 1 if bite in (0, 1) else 0                                               # it digs in with a jerk
    P(a, [(0 - dig, 3), (2, 0), (5, -3), (10, -4), (10, 3), (6, 2), (3, 2)], "bone")
    for x, y in ((3, 0), (5, -2), (7, -3)):
        D(a, x, y, "g_white", 0)
    for s, t in ((-1, 0), (1, 2)):                                                 # the small ones, a dark seam between them and the great one
        if not o:
            L(a, [(5, 4 * s), (10, 4 * s)], "bone", 3)
        L(a, [(10, 5 * s), (8, round(5 + o) * s), (5, round(5 + 4 * o) * s)], "bone", t), L(a, [(10, 6 * s), (8, round(6 + o) * s)], "bone", t)
    k = f % 24 - 8
    if 0 <= k < 5 and not out:                                                     # a gleam down to the tip
        D(a, (8, 6, 4, 2, 1)[k], (-2, -1, 0, 1, 2)[k], "g_white", 0)
    R(a, 10, -6, 13, 6, "leather")
    for y in range(-6, 7):
        D(a, 10 + (y + 6) % 4, y, "g_brass", 0 if y < 0 else 1)
    return 14


def o_root(a, f, out, bite):
    """A sharpened stick, still alive: where it lands it takes root, along what it hit, and puts out a leaf."""
    P(a, [(0, 0), (4, -2), (11, -3), (11, 3), (4, 2)], "g_wood")
    P(a, [(0, 0), (3, -1), (3, 1)], "bone", 1)                                     # the fresh cut point
    for x0, x1, y in ((5, 8, -1), (7, 10, 1), (4, 6, 1)):
        for x in range(x0, x1):
            D(a, x, y, "g_wood", 2)
    grown = 0 if bite < 0 else min(1.0, (bite + 1) / 7)
    if grown:
        for s, t, path in ((-1, 0, ((3, 1), (0, 3), (0, 5), (-1, 7), (0, 9), (-1, 11), (0, 12))), (1, 2, ((3, 1), (0, 3), (-1, 5), (0, 7), (-1, 9), (0, 11))),
                           (-1, 1, ((8, 3), (6, 4), (5, 6), (4, 7), (4, 9))), (1, 1, ((9, 3), (7, 5), (5, 5), (4, 7), (4, 8)))):
            n = grown * (len(path) - 1)
            for i in range(len(path) - 1):
                if n <= i:
                    break
                m = min(1.0, n - i)
                p, q = path[i], path[i + 1]
                L(a, [(p[0], p[1] * s), (round(p[0] + (q[0] - p[0]) * m), round(p[1] + (q[1] - p[1]) * m) * s)], "g_wood", t)
    up = 1 if wave(f, 24) > 0.3 else 0
    for dx, dy, t in ((0, 0, 1), (1, -1 + up, 0), (2, -1 + up, 0)) + (((-1, -1, 0), (-2, -2 + up, 0), (1, -2 + up, 0), (2, -2 + up, 1)) if grown == 1 else ()):
        D(a, 9 + dx, -4 + dy, "g_leaf", t)                                         # one leaf, a second when it has settled in
    R(a, 11, -3, 12, 3, "g_leaf", 2)
    for y in range(-3, 4, 2):
        D(a, 11, y, "g_leaf", 0)
    return 13


SPIDER = {0: h_web, 1: r_spider, 2: o_web}
NEW = [
    ("Talon: folded claws open, then grip", ("bronze", "drum", "talon", "braid"), {2: o_grab(lg.o_talon)}),
    ("Fang: two fangs, shut like a beak", ("ring", "log", "fang", "vine"), {2: o_grab(lg.o_fang), 1: r_log}),
    ("Spider set: all four parts", ("web", "spider", "web", "web"), SPIDER),
    ("Tooth: stays a tooth, digs in", ("bone", "ribs", "fang", "spine"), {2: o_tooth, 1: r_ribs}),
    ("Wooden spike: takes root", ("vine", "log", "fang", "vine"), {2: o_root, 0: h_vine}),
    ("Web hook and cord on her own device", ("horn", "scale", "web", "web"), {2: o_web}),
]
MOVES = [   # words, (handle, barrel, hook, cord), which slot moves, its drawing
    ("Handle: twigs nod", ("vine", "log", "shard", "vine"), 0, h_vine), ("Handle: she pulls the trigger", ("iron", "cannon", "anchor", "chain"), 0, h_iron),
    ("Handle: gleam, ruby answers", ("guard", "scale", "shard", "braid"), 0, h_guard), ("Barrel: drum turns", ("bronze", "drum", "talon", "braid"), 1, r_drum),
    ("Barrel: spool winds", ("candy", "spool", "talon", "candy"), 1, r_spool), ("Barrel: a lodger in the log", ("ring", "log", "fang", "vine"), 1, r_log),
    ("Barrel: stars drift", ("bronze", "glass", "flake", "star"), 1, r_glass), ("Barrel: clock ticks, races", ("bronze", "clock", "anchor", "chain"), 1, r_clock),
    ("Barrel: fuse burns down", ("iron", "cannon", "anchor", "chain"), 1, r_cannon), ("Barrel: ember breathes", ("bone", "ribs", "fang", "fire"), 1, r_ribs),
    ("Hook: gleam on the shard", ("horn", "scale", "shard", "braid"), 2, o_shard), ("Hook: her claw wiggles, grabs", ("ring", "scale", "claw", "braid"), 2, o_claw),
    ("Hook: skull chatters, gnaws", ("bone", "ribs", "skull", "spine"), 2, o_skull), ("Hook: bloom opens", ("vine", "log", "bloom", "vine"), 2, o_bloom),
    ("Hook: flake grows, glitters", ("bronze", "glass", "flake", "star"), 2, o_flake), ("Hook: glove squeezes", ("candy", "spool", "glove", "candy"), 2, o_glove)]


# ---- for the game: what each part shows when ------------------------------------------------------------------------------------------

HANDLES = lg.HANDLES + [("web", "Web in a forked twig", h_web)]
BARRELS = lg.BARRELS + [("spider", "Spider", r_spider)]
HOOKS = lg.HOOKS + [("tooth", "Great tooth", o_tooth), ("root", "Rooting spike", o_root), ("web", "Ball of web", o_web)]
ALL_CORDS = lg.CORDS + [("web", "Ribbon of web", s_web)]


def clip(at, back=0):
    """Pictures one after another, each (f, out, bite); at the end it goes back to number `back` and round again."""
    return list(at), back


def loop(n): return clip([(f, 0, -1) for f in range(n)])
def away(n=1, f0=16, back=0): return clip([(f0 + k, 20, -1) for k in range(n)], back)
def held(n, back=0, f0=0): return clip([(f0 + k, FAR, k) for k in range(n)], back)
def wound(n, px): return clip([(0, k * px, -1) for k in range(n)])


# part -> its drawing, its clips, and how much cord goes by per picture of "fly" (0: it runs by itself). The clips: "wait" in the barrel, "aim"
# while she takes aim (all of it, start to end), "fly" the hook is on its way, "held" since it bit. One that is missing: the one before it.
CLIPS = {
    ("handle", "vine"): (h_vine, {"wait": loop(24)}, 0), ("handle", "guard"): (h_guard, {"wait": loop(24)}, 0), ("handle", "web"): (h_web, {"wait": loop(24)}, 0),
    ("handle", "iron"): (h_iron, {"wait": loop(1), "fly": away(), "held": held(1, f0=22)}, 0),
    ("barrel", "drum"): (r_drum, {"wait": loop(1), "fly": wound(7, 3)}, 3), ("barrel", "spool"): (r_spool, {"wait": loop(1), "fly": wound(3, 2)}, 2),
    ("barrel", "log"): (r_log, {"wait": loop(1), "fly": away(), "held": clip([(20, FAR, 0)] * 8 + [(24, FAR, 4)] * 14 + [(31, FAR, 9)] * 2 + [(24, FAR, 4)] * 20 + [(20, FAR, 0)] * 10)}, 0),
    ("barrel", "glass"): (r_glass, {"wait": loop(48)}, 0), ("barrel", "clock"): (r_clock, {"wait": loop(48), "fly": wound(24, 1)}, 1),
    ("barrel", "cannon"): (r_cannon, {"wait": loop(4), "aim": clip([(f, 0, -1) for f in range(6, 16)]), "fly": away()}, 0),
    ("barrel", "ribs"): (r_ribs, {"wait": loop(24), "fly": away()}, 0), ("barrel", "spider"): (r_spider, {"wait": loop(48)}, 0),
    ("hook", "shard"): (o_shard, {"wait": loop(24), "held": held(24)}, 0), ("hook", "claw"): (o_claw, {"wait": loop(12), "fly": away(), "held": held(3, 2)}, 0),
    ("hook", "skull"): (o_skull, {"wait": loop(16), "fly": away(16), "held": held(51, 3)}, 0),
    ("hook", "bloom"): (o_bloom, {"wait": loop(16), "fly": away(), "held": held(24, 12)}, 0),
    ("hook", "flake"): (o_flake, {"wait": loop(24), "fly": away(24), "held": held(25, 1)}, 0),
    ("hook", "glove"): (o_glove, {"wait": loop(1), "fly": away(), "held": held(16, 8)}, 0),
    ("hook", "talon"): (o_grab(lg.o_talon), {"wait": loop(1), "fly": away(3, back=2), "held": held(4, 3)}, 0),
    ("hook", "fang"): (o_grab(lg.o_fang), {"wait": loop(1), "fly": away(3, back=2), "held": held(4, 3)}, 0),
    ("hook", "tooth"): (o_tooth, {"wait": loop(24), "fly": away(), "held": held(3, 2)}, 0),
    ("hook", "root"): (o_root, {"wait": loop(24), "fly": away(24), "held": held(31, 7)}, 0),
    ("hook", "web"): (o_web, {"wait": loop(1), "fly": away(18), "held": held(69, 5)}, 0),
}


def cell(move, f):
    _, ids, slot = move[:3]
    makes = slot if isinstance(slot, dict) else {slot: move[3]}
    out, bite = shot(f)

    def one(k, table, *args):
        if k not in makes:
            return lg.draw(table, ids[k], *args)
        a = lg.part()
        n = makes[k](a, f, out, bite)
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


def sheet(f, moves, cols, zoom):
    return lg.page([[(m[0], lg.tile(cell(m, f), zoom)) for m in moves[i:i + cols]] for i in range(0, len(moves), cols)])


if __name__ == "__main__":
    out, new = sys.argv[1], sys.argv[2:] == ["new"]
    moves, name = (NEW, "claw_new") if new else (MOVES, "claw_moving")
    frames = [sheet(f, moves, 3 if new else 4, 4 if new else 3) for f in range(N)]
    pick = (0, 11, 17, 21, 26)
    first = Image.new("RGB", (frames[0].width, frames[0].height * len(pick)))
    for k, f in enumerate(pick):
        first.paste(frames[f], (0, k * frames[0].height))
    pal = first.quantize(255)
    frames = [i.quantize(palette=pal, dither=Image.Dither.NONE) for i in frames]
    frames[0].save(os.path.join(out, name + ".gif"), save_all=True, append_images=frames[1:], duration=MS, loop=0)
    lg.page([[(f"{m[0]}" if k == 0 else "", lg.tile(cell(m, f), 3 if new else 2)) for k, f in enumerate((0, 16, 19, 20, 21, 27) if new else (0, 8, 12, 17, 20, 23, 40))] for m in moves], os.path.join(out, name + "_frames.png"), gap=6)
