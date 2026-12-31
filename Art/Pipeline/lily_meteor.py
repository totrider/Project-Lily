"""Meteors (an event of its own: something comes down from the sky and strikes the ground beside her).
Kinds: stone (an ordinary one), geode (gems inside), tib and blue (they seed a tiberium field), star (a fragment of a star).
For each kind: meteor_fall<kind>_00..03 = falling to the right, 26.6 degrees off straight down, its tail behind it (the middle of the rock is at FALL);
meteor_rock<kind>_00..04 = in its crater: whole, cracked a little, more, nearly through, open (middle bottom = the ground);
meteor_hot<kind>_00..03 = the same rock still glowing, laid over it and faded as it cools; meteor_chip<kind>_00..02 = bits of it;
meteor_blast<kind>_00..08 = the strike in its colour (the plain stone uses the bomb's).
For all: meteor_crater_00 = what is left, meteor_puff_00..04 = smoke of the trail, thinner and thinner, meteor_sign_00..05 = the light in the sky.
Usage: python -I lily_meteor.py <out_dir> [--sheet | --gif]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_bomb as lb
import lily_event_plants as ep
from lily_relief import LIGHT, RAMPS, Relief, noise, ramp

W, H = 92, 58
BASE = H - 1
MID = W / 2 - 0.5
FW, FH = 92, 132                                # the falling one
FALL = (68, 108)                                # the middle of the rock in that picture
SLANT = np.arctan(0.5)
STEPS = lb.STEPS
KINDS = ("stone", "geode", "tib", "blue", "star")

ramp("crust", "120e14", "241c22", "3a2e34", "54444a", "746066", "9a8486", "c8b4ac")          # the plain stone, burnt brown-grey
ramp("iron", "2a2c38", "4c5264", "707a8e", "98a2b4", "bcc6d2", "dce4ea", "ffffff")           # its fresh inside
ramp("chalk", "3a2e2c", "6a5850", "907c6e", "b4a08c", "d0bea8", "e8dac4", "fbf4e6")          # the geode's pale rind
ramp("amethyst", "24083c", "461468", "6e2a9c", "9a4ccc", "c480ee", "e6b8ff", "fdf0ff")
ramp("agate", "3c1c38", "6c3860", "a0648c", "cc98b4", "e8c4d4", "f8e4ea", "ffffff")
ramp("mossrock", "0c140e", "1a281c", "2c3e2c", "44583e", "627852", "88a06c", "bccc98")       # the green one
ramp("slate", "0a0e1c", "161e34", "24304e", "364868", "506888", "7690ac", "acc4d8")          # the blue one
ramp("night", "0c0a24", "1a183e", "2c2a60", "444488", "6466ae", "9498d4", "d0d4fa")          # the star's crust
ramp("gold star", "6a3c04", "a86c08", "dc9c14", "fcc82c", "ffe264", "fff2a8", "fffff0")
ramp("violet fire", "2c0850", "581c94", "8c3ccc", "bc68f0", "dc9cff", "f0ccff", "fff8ff")
ramp("green fire", "0c4010", "147420", "28ac30", "58e044", "98fc6c", "d0ffa4", "fbfff0")
ramp("blue fire", "0c2068", "1840ac", "2c74e0", "4cacfc", "84d8ff", "c0f0ff", "f8ffff")
ramp("gold fire", "8c4c08", "cc7c10", "f0ac24", "ffd44c", "ffec88", "fff8c4", "ffffff")
FIRE = dict(stone="fire", geode="violet fire", tib="green fire", blue="blue fire", star="gold fire")
SKIN = dict(stone="crust", geode="chalk", tib="mossrock", blue="slate", star="night")
HEART = dict(stone="iron", geode="amethyst", tib="tib", blue="blue", star="gold star")


# ---- a rock --------------------------------------------------------------------------------------------------------------------

def outline(kind, a):
    """How far the rock reaches in direction a (radians, 0 = right, up positive). Every kind has a shape of its own."""
    if kind == "stone":                          # a long lump, higher at one end
        return 17.0 * (1 + 0.13 * np.cos(2 * (a - 0.3)) + 0.07 * np.cos(3 * a + 1.0) + 0.03 * np.cos(5 * a + 2))
    if kind == "geode":                          # nearly a ball, knobbly
        return 16.0 * (1 + 0.035 * np.cos(7 * a + 0.6) + 0.03 * np.cos(4 * a + 2.1))
    if kind == "tib":                            # a wedge: steep on the left, sloping away to the right
        return 16.0 * (1 + 0.15 * np.cos(2 * (a - 2.62)) + 0.10 * np.cos(3 * (a - 2.1)) + 0.03 * np.cos(5 * a + 0.4))
    if kind == "blue":                           # low and broad, like a loaf that is split along its back
        return 15.5 * (1 + 0.24 * np.cos(2 * a) + 0.05 * np.cos(5 * a + 1.2))
    s = np.cos(5 * (a - np.pi / 2 - 0.16))       # a star with blunt arms
    return 15.4 * (1 + 0.27 * s + 0.07 * np.cos(10 * (a - np.pi / 2 - 0.16)))


PITS = dict(stone=((-8, 3, 4.2), (2, 7, 3.6), (9, -1, 4.4), (-1, -4, 3.4), (-13, -4, 2.8), (12, 6, 2.4)),
            geode=(), tib=((-4, 6, 3.4), (5, -3, 3.8), (-5, -6, 3.0)), blue=((-10, 0, 3.4), (8, 3, 3.6), (0, -5, 3.2)), star=())


_rng = np.random.default_rng(3)
KNOBS = [(q * 1.0 * np.cos(q * q * 0.31 * 2.4), q * np.sin(q * q * 0.31 * 2.4), _rng.uniform(2.6, 4.0)) for q in 17.5 * np.sqrt((np.arange(46) + 0.5) / 46)]


def body(r, kind, x, y, turn=0.0, size=1.0, mat=None, heat=False, keep=None):
    """The rock about its middle: a height field lit from the upper left. heat: glowing instead, brightest where it is thin."""
    dx, dy = (r.xx - x) / size, (y - r.yy) / size
    ca, sa = np.cos(turn), np.sin(turn)
    ax, ay = dx * ca + dy * sa, -dx * sa + dy * ca                      # in the rock's own directions
    reach = outline(kind, np.arctan2(ay, ax))
    d = np.hypot(ax, ay) / reach
    m = d < 1
    if keep is not None:
        m = m & keep
    high = np.sqrt(np.maximum(1 - np.minimum(d, 1) ** 2, 0)) * 11
    high = high + (noise(ax / 4.6 + 30, ay / 4.6 + 30, 5) - 0.5) * (2.4 if kind != "geode" else 1.2)
    for px, py, s in PITS[kind]:                                        # thumb marks the air has pressed into it
        q = np.hypot(ax - px, ay - py) / s
        high = high - np.where(q < 1, (1 - q * q) * s * 0.55, 0) + np.where((q >= 1) & (q < 1.4), (1.4 - q) * 0.8, 0)
    if kind == "geode":                                                 # knobs like a cauliflower
        knob = np.zeros_like(high)
        for px, py, s in KNOBS:
            knob = np.maximum(knob, np.sqrt(np.maximum(1 - ((ax - px) ** 2 + (ay - py) ** 2) / (s * s), 0)) * s * 0.62)
        high = high + knob
    if kind == "star":                                                  # a ridge along each arm
        high = high + np.cos(5 * (np.arctan2(ay, ax) - np.pi / 2 - 0.16)) * np.clip(d, 0, 1) * 3.2
    gy, gx = np.gradient(high * size)
    n = np.sqrt(gx * gx + gy * gy + 1)
    lit = (-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / n
    v = 0.40 + 0.50 * lit - 0.10 * np.clip(dy / -16, -1, 1) + (noise(ax / 1.8, ay / 1.8, 8) - 0.5) * 0.12
    if heat:
        v = 0.62 - 0.30 * lit + 0.34 * np.clip(-dy / 14, -0.6, 1) + (noise(ax / 3.0, ay / 3.0, 17) - 0.5) * 0.5
        v = np.clip(v, 0.18, 0.999)
    r.lay(m, mat or SKIN[kind], 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), shadow=0)
    return m, ax, ay


def growths(r, kind, x, y, behind, size=1.0):
    """What sticks out of a tiberium meteor: crystals it has carried here."""
    sets = dict(tib=((-1, 7, -9, 17, 7.6, 1), (13, -3, 66, 13, 7.0, 1), (6, 5, 20, 27, 10.5, 1), (12, 0, 44, 15, 7.6, 0), (4, 5, 4, 10, 6.4, 0)),
                blue=((-15, 3, -62, 12, 5.0, 1), (-7, 9, -24, 17, 6.4, 1), (3, 10, 6, 21, 7.0, 1), (12, 6, 36, 14, 5.6, 1), (17, 0, 74, 9, 4.4, 1),
                      (-3, 5, -12, 11, 5.4, 0), (7, 4, 22, 9, 4.8, 0)))
    for i, (gx, gy, lean, long, wide, back) in enumerate(sets.get(kind, ())):
        if back == behind:
            r.crystal(x + gx * size, y - gy * size, lean, long * size, wide * size, HEART[kind], seed=i + 2)


CRACKS = dict(stone=[[(-3, 16), (-1, 10), (-5, 5), (-2, 0), (-4, -6), (-1, -12)], [(-5, 5), (-10, 4), (-15, 0)], [(-2, 0), (4, 2), (9, -2), (15, -1)]],
              geode=[[(2, 15), (0, 10), (3, 5), (0, 1), (2, -5), (0, -12)], [(3, 5), (8, 6), (13, 3)], [(0, 1), (-6, 0), (-9, -4), (-14, -3)]],
              tib=[[(1, 15), (-2, 9), (1, 4), (-1, -2), (2, -9)], [(1, 4), (6, 5), (10, 1)], [(-1, -2), (-6, -3), (-9, -7)]],
              blue=[[(-18, 1), (-11, 3), (-6, 0), (0, 2), (6, -1), (12, 2), (18, 0)], [(-6, 0), (-7, -5), (-4, -10)], [(6, -1), (8, -6), (6, -10)]],
              star=[[(0, 11), (2, 6), (-1, 2), (1, -3), (-2, -8)], [(-1, 2), (-6, 3), (-10, 5)], [(1, -3), (6, -2), (9, -7)]])


def cracks(r, kind, x, y, stage):
    """The light inside shows where it has split."""
    for i, line in enumerate(CRACKS[kind][:stage]):
        part = line if stage > i + 1 or i else line[:4 if stage == 1 else None]
        pts = [(x + a, y - b) for a, b in part]
        if kind == "stone":                                              # nothing glows in an ordinary one: a split, its lower lip lit
            r.stroke([(a - 1, b + 1) for a, b in pts], SKIN[kind], 6)
            r.stroke(pts, SKIN[kind], 0)
            if stage == 3:
                r.stroke([(a + 1, b) for a, b in pts], SKIN[kind], 0 if i == 0 else 1)
            continue
        for q in range(len(pts) - 1):                                    # a dark edge above, the light below it
            r.stroke([(pts[q][0] - 1, pts[q][1]), (pts[q + 1][0] - 1, pts[q + 1][1])], SKIN[kind], 1)
        r.stroke(pts, HEART[kind], 5)
        if stage == 3:
            r.stroke([(a + 1, b) for a, b in pts], HEART[kind], 6 if i == 0 else 4)


def ground_back(r):
    """The far wall of the hole and the earth thrown up behind it."""
    d = ((r.xx - MID) / 41) ** 2
    lip = 6.5 * np.clip(1 - d, 0, 1) ** 0.7 + (noise(r.xx / 3.0, r.xx * 0, 41) - 0.5) * 2.2 - 2.0 * np.exp(-((r.xx - MID) / 17) ** 2)
    m = (np.abs(r.xx - MID) < 41) & (r.yy > BASE - 2 - lip)
    v = 0.66 - 0.05 * (r.yy - (BASE - 2 - lip)) + (noise(r.xx / 1.8, r.yy / 1.4, 42) - 0.5) * 0.4 - 0.1 * (r.xx - MID) / 41
    r.lay(m, "earth", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int), inner=None)
    hole = ((r.xx - MID) / 27) ** 2 + ((r.yy - (BASE - 3.0)) / 3.8) ** 2 < 1
    r.lay(hole, "soot", np.where(r.yy > BASE - 3, 3, 1) + (noise(r.xx / 2, r.yy, 43) > 0.6), line=False, shadow=0)


def ground_front(r):
    """The near rim, lower in the middle, with stones on it."""
    e = np.abs(r.xx - MID)
    lip = np.clip(1 - ((e - 27) / 16) ** 2, 0, 1) ** 0.6 * 6.2 + np.where(e < 27, 2.6, 0) + (noise(r.xx / 2.6, r.xx * 0, 44) - 0.5) * 1.4
    m = (r.yy > BASE - lip) & (e < 43) & (lip > 0.5)
    depth = (r.yy - (BASE - lip)) / np.maximum(lip, 1)
    v = 0.80 - 0.55 * depth + (noise(r.xx / 1.7, r.yy / 1.3, 45) - 0.5) * 0.42 - 0.12 * (r.xx - MID) / 43
    r.lay(m, "earth", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int), inner=None, shadow=0)
    r.swap((noise(r.xx / 3.4, r.yy / 2.4, 46) > 0.66) & (e < 30), "earth", "soot")
    for x, y, s in ((-36, 4.6, 2.0), (-24, 4.6, 1.7), (22, 4.8, 2.2), (31, 5.4, 1.6), (38, 2.0, 1.6), (-40, 1.5, 1.3)):
        r.tube([(MID + x, BASE - y, s)], "earth", lift=0.10)


def middle(kind):
    """Where the rock's middle is as it lies."""
    return MID, BASE - dict(stone=16, geode=16, tib=17, blue=12, star=16)[kind]


def lining(r, kind, x, y, half, tall, seed):
    """The inside of a broken half: rind, bands, and what it holds."""
    d = np.hypot((r.xx - x) / half, (r.yy - y) / tall)
    r.lay(d < 1, {"geode": "agate", "stone": "iron"}.get(kind, HEART[kind]), np.where(d > 0.84, 5, np.where(d > 0.7, 3, 4)), shadow=0)
    dx, dy = (r.xx - x) / half, (r.yy - y) / tall
    if kind == "stone":                                                  # speckled, metal where it is fresh
        v = 0.62 - 0.22 * dx - 0.3 * dy + (noise(r.xx / 1.5, r.yy / 1.5, seed) - 0.5) * 0.7
        r.lay(d < 0.86, "iron", 1 + np.floor(np.clip(v, 0, 0.99) * 6).astype(int), line=False, shadow=0)
        r.swap((d < 0.86) & (noise(r.xx / 1.9 + 7, r.yy / 1.9, seed + 3) > 0.72), "iron", "crust")
        return
    r.lay(d < 0.72, HEART[kind], np.where(dy < 0.1, 1, 2), line=False, shadow=0)                 # the hollow
    if kind == "star":
        r.lay(d < 0.72, "gold star", np.clip(6.4 - 4.0 * d + (noise(r.xx / 2, r.yy / 2, seed) - 0.5) * 1.6, 2, 6).astype(int), line=False, shadow=0)
        return
    rng = np.random.default_rng(seed)
    for q, a in enumerate(np.linspace(-1.25, 1.25, 5)):                  # small points all along its lower wall
        r.crystal(x + np.sin(a) * half * 0.62, y + abs(np.cos(a)) * tall * 0.56, a * -38 + rng.uniform(-8, 8), tall * rng.uniform(0.62, 1.0), max(3.4, half * 0.34), HEART[kind], seed=q + seed)


def opened(r, kind, x, y):
    """Its top has come off and lies beside it: the lower part stands there like a cup, what it holds showing."""
    cut = y - dict(stone=1, geode=1, tib=-1, blue=2, star=-4)[kind]
    probe = Relief(W, H)
    m, _, _ = body(probe, kind, x - 5, y)
    row = np.nonzero(m[int(cut)])[0]
    left, right = row[0], row[-1]
    cx, half = (left + right) / 2, (right - left) / 2 + 0.5
    e = np.clip((r.xx - cx) / half, -1, 1)
    jag = (noise(r.xx / 2.6, r.xx * 0, 51) - 0.5) * 4.2
    tall = 4.6
    d = np.hypot((r.xx - cx) / half, (r.yy - cut) / tall)
    back = (r.yy > cut - np.sqrt(1 - e * e) * tall + jag * 0.6 - 0.5) & (np.abs(r.xx - cx) <= half) & (r.yy < cut + 3)
    inside = {"geode": "agate", "stone": "iron"}.get(kind, HEART[kind])
    r.lay(back, inside, np.where(d > 0.92, 5, np.where(d > 0.74, 3, 2)), shadow=0)
    if kind == "stone":
        r.swap(back & (noise(r.xx / 1.9 + 7, r.yy / 1.9, 8) > 0.66), "iron", "crust")
        r.tube([(cx - 5, cut + 1, 3.6)], "iron", ep.bumps(1.4, 0.5, 2), lift=0.1)              # the metal in its heart
        r.tube([(cx + 3, cut + 0.5, 4.4)], "iron", ep.bumps(1.4, 0.5, 4), lift=0.12)
    elif kind == "star":
        r.lay(back & (d < 0.95), "gold star", np.clip(6.6 - 3.4 * d, 3, 6).astype(int), line=False, shadow=0)
        r.tube([(cx, cut - 1, 5.0)], "gold star", lift=0.3)
    else:
        for i, (at, lean, long) in enumerate(((-0.66, -26, 9), (0.7, 26, 9), (-0.3, -10, 13), (0.36, 12, 12), (0.02, 2, 10))):
            r.crystal(cx + at * half * 0.8, cut + 2.5, lean, long, 5.2, HEART[kind], seed=i + 4)
    front = r.yy > cut + np.sqrt(1 - e * e) * tall * 0.75 + jag
    body(r, kind, x - 5, y, keep=front)
    edge = m & front & (r.yy < cut + np.sqrt(1 - e * e) * tall * 0.75 + jag + 1.4)
    r.mat[edge], r.tone[edge] = r.id(inside), np.where(e < 0.3, 6, 4)[edge]
    # the piece that came off, tipped over against the rim
    lx, ly, size = MID + 25, BASE - 9.0, 0.60
    body(r, "geode" if kind == "star" else kind, lx, ly, -1.1, size, mat=SKIN[kind])
    lining(r, kind, lx - 2.4, ly - 0.6, 7.2, 6.4, 7)


def rock(kind, stage):
    r = Relief(W, H)
    ground_back(r)
    x, y = middle(kind)
    if stage < 4:
        growths(r, kind, x, y, 1)
        body(r, kind, x, y)
        cracks(r, kind, x, y, stage)
        growths(r, kind, x, y, 0)
    else:
        opened(r, kind, x, y)
    ground_front(r)
    r.tidy()
    return np.array(r.ground(BASE).picture())


def hot(kind, stage):
    """The rock alone, glowing: laid over the cold one."""
    r = Relief(W, H)
    x, y = middle(kind)
    m, _, _ = body(r, kind, x, y, mat=FIRE[kind], heat=True)
    r.mat[r.tone == 0], r.tone[r.tone == 0] = 0, 0                        # the cold one's outline stays
    px = np.array(r.picture())
    if stage:
        c = Relief(W, H)
        c.lay(m, SKIN[kind], 3)
        before = c.tone.copy(), c.mat.copy()
        cracks(c, kind, x, y, stage)
        px[(c.tone != before[0]) | (c.mat != before[1])] = 0
    cover = Relief(W, H)
    growths(cover, kind, x, y, 0)
    ground_front(cover)
    px[cover.mat > 0] = 0
    return px


def chip(kind, k):
    r = Relief(11, 11)
    s = (3.4, 2.7, 2.0)[k]
    if k == 2 and kind != "stone":
        r.crystal(5, 9, 14, 8, 4.4, HEART[kind], seed=3)
    else:
        r.tube([(5 - s * 0.3, 5, s), (5 + s * 0.5, 5 - 0.6, s * 0.75)], SKIN[kind], ep.bumps(1.6, 0.6, k), lift=0.06)
        if k == 0:
            r.dot(HEART[kind], 5, (5, 5), (6, 4)), r.dot(HEART[kind], 3, (6, 5), (5, 6))
    return np.array(r.picture())


# ---- in the sky ----------------------------------------------------------------------------------------------------------------

def fall(kind, k):
    """The rock in front of a long flame whose tongues run back along it. Four pictures that go round."""
    r = Relief(FW, FH)
    x, y = FALL
    ux, uy = -np.sin(SLANT), -np.cos(SLANT)                              # back along the way it came
    dx, dy = r.xx - x, r.yy - y
    s, c = dx * ux + dy * uy, dx * -uy + dy * ux
    long, wide = 112.0, 15.5
    t = np.clip(s / long, 0, 1)
    run = k / 4.0
    sway = np.sin(t * 7.5 - run * 2 * np.pi) * 3.0 * t                   # the tail waves
    tongue = 0.5 + 0.5 * np.cos(2 * np.pi * (c / 9.0 + 0.5 * np.sin(t * 9 - run * 2 * np.pi)))
    half = wide * np.where(s < 0, np.sqrt(np.clip(1 - (s / 15.5) ** 2, 0, 1)), (1 - t) ** 0.85 * (1 + 0.30 * np.sin(np.clip(t * 6, 0, np.pi))))
    half = half * (1 - 0.42 * np.clip((t - 0.12) * 1.8, 0, 1) * tongue)
    d = np.abs(c - sway) / np.maximum(half, 0.1)
    m = (d < 1) & (half > 0.8)
    v = 1.16 - 0.62 * d ** 1.5 - 0.72 * t + (noise(s / 9 - run * 0, c / 3.2 + 40, 13) - 0.5) * 0.22
    r.lay(m, FIRE[kind], np.clip(np.floor(v * 6), 1, 6).astype(int), line=False, shadow=0)
    size = 0.84
    growths(r, kind, x, y, 1, size)
    rim, _, _ = body(r, kind, x, y, k * 0.0, size, mat=SKIN[kind])
    around = np.zeros_like(rim)
    around[1:-1, 1:-1] = rim[2:, 1:-1] | rim[:-2, 1:-1] | rim[1:-1, 2:] | rim[1:-1, :-2]
    burnt = around & ~rim & (r.mat == r.id(SKIN[kind]))                  # no dark line round it: it burns
    r.mat[burnt], r.tone[burnt] = r.id(FIRE[kind]), 2
    glow = Relief(FW, FH)
    body(glow, kind, x, y, 0, size, mat=FIRE[kind], heat=True)
    front = rim & (-s + c * 0.15 + (noise(r.xx / 3, r.yy / 3, 3 + k) - 0.5) * 5 > -1.5)   # its nose burns
    r.mat[front], r.tone[front] = r.id(FIRE[kind]), np.maximum(glow.tone[front], 3)
    growths(r, kind, x, y, 0, size)
    px = np.array(r.picture())
    halo = (d < 1.3) & (half > 2) & (px[..., 3] == 0) & (s > -19)           # its light on the air
    px[halo] = (*RAMPS[FIRE[kind]][4], 60)
    return px


def smoke(k):
    """A soft tuft without an outline, laid over its neighbours so that they run together into one trail; it frays and thins."""
    r = Relief(23, 23)
    size = (5.0, 7.0, 8.6, 9.6, 10.2)[k]
    dx, dy = (r.xx - 11) / size, (r.yy - 11) / size
    a = np.arctan2(dy, dx)
    edge = 0.84 + 0.13 * np.sin(3 * a + 1.1 * k + 0.5) + 0.07 * np.sin(5 * a - k)
    fray = noise(r.xx / 3.6 + k, r.yy / 3.0 + 3 * k, 7)
    body = edge - np.hypot(dx, dy) - max(0, k - 1) * 0.26 * fray
    v = 0.70 - 0.20 * dx - 0.30 * dy + (fray - 0.5) * 0.16 + 0.04 * k
    r.lay(body > 0, "smoke", np.clip(1 + np.floor(v * 6), 3, 6).astype(int), line=False, shadow=0, inner=None)
    px = np.array(r.picture())
    px[..., 3] = np.where(px[..., 3] > 0, (200, 170, 125, 80, 44)[k], 0)
    return px


def sign(k):
    """A light in the sky with four long rays, growing; the game gives it the kind's colour."""
    n = 45
    yy, xx = np.mgrid[0:n, 0:n] - n // 2
    d = np.hypot(xx, yy)
    long = (4, 7, 11, 15, 19, 22)[k]
    ray = lambda a, b, reach, w: (np.abs(a) <= reach) & (np.abs(b) <= w * np.maximum(1 - np.abs(a) / (reach + 1), 0) ** 1.6)
    px = np.zeros((n, n, 4), np.uint8)
    core = (0.8, 1.3, 1.9, 2.6, 3.3, 4.0)[k]
    px[d < core * 3.4] = (255, 255, 255, 40)
    px[d < core * 2.2] = (255, 255, 255, 86)
    px[ray(xx, yy, long, core * 0.62) | ray(yy, xx, long, core * 0.62)] = (255, 255, 255, 215)
    small = long * 0.42
    px[(np.abs(np.abs(xx) - np.abs(yy)) < 0.6) & (np.abs(xx) < small * 0.7)] = (255, 255, 255, 170)
    px[d <= core] = (255, 255, 255, 255)
    return px


def strike(kind, k):
    keep = RAMPS["fire"]
    RAMPS["fire"] = RAMPS[FIRE[kind]]
    try:
        return lb.blast(k)
    finally:
        RAMPS["fire"] = keep


def crater():
    r = Relief(W, H)
    ground_back(r)
    ground_front(r)
    return np.array(r.ground(BASE).picture())


def pictures(kinds=KINDS):
    for kind in kinds:
        for k in range(4):
            yield f"meteor_fall{kind}_{k:02d}", fall(kind, k)
        for k in range(5):
            yield f"meteor_rock{kind}_{k:02d}", rock(kind, k)
        for k in range(4):
            yield f"meteor_hot{kind}_{k:02d}", hot(kind, k)
        for k in range(3):
            yield f"meteor_chip{kind}_{k:02d}", chip(kind, k)
        if kind != "stone":
            for k in range(STEPS):
                yield f"meteor_blast{kind}_{k:02d}", strike(kind, k)
    yield "meteor_crater_00", crater()
    for k in range(5):
        yield f"meteor_puff_{k:02d}", smoke(k)
    for k in range(6):
        yield f"meteor_sign_{k:02d}", sign(k)


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def image(px):
    return Image.fromarray(np.ascontiguousarray(px), "RGBA")


def sheet(out):
    z, rows = 3, []
    for kind in KINDS:
        glowing = image(rock(kind, 0))
        glowing.alpha_composite(image(hot(kind, 0)))
        rows.append([image(fall(kind, 0)), glowing] + [image(rock(kind, k)) for k in (0, 2, 3, 4)] + [image(chip(kind, k)) for k in range(3)])
    rows.append([image(strike(kind, 1 + i)) for i, kind in enumerate(KINDS)])
    rows.append([image(crater())] + [image(smoke(k)) for k in range(5)] + [image(sign(k)) for k in range(6)])
    high = [max(p.height for p in row) + 6 for row in rows]
    im = Image.new("RGBA", (max(sum(p.width + 4 for p in row) for row in rows) * z, sum(high) * z), (74, 92, 112, 255))
    y = 0
    for row, h in zip(rows, high):
        x = 0
        for p in row:
            im.alpha_composite(p.resize((p.width * z, p.height * z), Image.NEAREST), (x, (y + h - 3 - p.height) * z))
            x += (p.width + 4) * z
        y += h
    im.convert("RGB").save(os.path.join(out, "meteor_sheet.png"))


def gif(out, kind, seconds=11.0, ms=60):
    """The whole of it, roughly as the game plays it."""
    w, h, ground = 250, 178, 170
    pics = {n: image(p) for n, p in pictures([kind])}
    if kind == "stone":
        pics |= {f"meteor_blaststone_{k:02d}": image(lb.blast(k)) for k in range(STEPS)}
    idle = [Image.open(os.path.join(ep.GAME, f"idle_{k:02d}.png")).convert("RGBA") for k in (0, 4, 8, 12)]
    feet = ep.FEET if hasattr(ep, "FEET") else idle[0].height - 8
    tint = [int(v) for v in RAMPS[FIRE[kind]][5]]
    rng, frames, chips = np.random.default_rng(5), [], []
    TRAIL, jit = 24, [(rng.uniform(-3, 3), rng.uniform(-3, 3), rng.random()) for _ in range(24)]
    spot, falls, lands = 165, 1.7, 2.35
    cracks_at = [6.2, 6.9, 7.6, 8.3]
    for f in range(int(seconds * 1000 / ms)):
        t = f * ms / 1000
        im = Image.new("RGBA", (w, h), (74, 92, 112, 255))
        im.paste((38, 44, 56, 255), (0, ground, w, h))
        def put(p, x, y, alpha=1.0):
            if alpha < 1:
                p = p.copy()
                p.putalpha(p.getchannel("A").point(lambda v: int(v * alpha)))
            im.alpha_composite(p, (int(round(x)), int(round(y)))) if x >= 0 and y >= 0 else im.paste(p, (int(round(x)), int(round(y))), p)
        her = idle[int(t * 4) % 4]
        shove = 5 * np.exp(-(t - lands) * 3) * np.sin((t - lands) * 14) if t > lands else 0
        put(her, 46 - her.width / 2 - shove, ground - 1 - feet)
        sx, sy = spot - (ground - 18) * 0.5, 14
        if t < falls:
            k = min(5, int(t / falls * 6)) if int(t * 9) % 4 else max(0, min(5, int(t / falls * 6)) - 1)
            p = pics[f"meteor_sign_{k:02d}"]
            solid = Image.new("RGBA", p.size, (*tint, 255))
            solid.putalpha(p.getchannel("A"))
            put(solid, sx - 22, sy - 22)
        elif t < lands:
            q = ((t - falls) / (lands - falls)) ** 1.25
            x, y = sx + (spot - sx) * q, sy + (ground - 16 - sy) * q
            put(pics[f"meteor_fall{kind}_{f % 4:02d}"], x - FALL[0], y - FALL[1])
        else:
            age = t - lands
            stage = sum(t > c for c in cracks_at)
            jolt = 1 if any(0 <= t - c < 0.12 for c in cracks_at) else 0
            put(pics[f"meteor_rock{kind}_{stage:02d}"], spot - W / 2 + jolt, ground - H)
            if stage < 4 and age < 3.4:
                put(pics[f"meteor_hot{kind}_{stage:02d}"], spot - W / 2, ground - H, min(1, 1.15 - age / 3.4) * (0.92 + 0.08 * np.sin(t * 7)))
            for c in cracks_at:
                if t - ms / 1000 < c <= t:
                    chips += [[spot + rng.uniform(-8, 8), ground - 26, rng.uniform(-60, 60), rng.uniform(-130, -60), rng.integers(3)] for _ in range(7)]
            if age / 0.085 < STEPS:
                p = pics[f"meteor_blast{kind}_{int(age / 0.085):02d}"]
                put(p, spot - p.width / 2, ground - p.height)
        for q in range(TRAIL):                                                # smoke left hanging where it came down
            born = falls + (lands - falls) * (q / TRAIL) ** 0.8 + 0.3
            old = (t - born) / (1.1 + 0.5 * jit[q][2])
            if 0 <= old < 1:
                b = ((born - 0.3 - falls) / (lands - falls)) ** 1.25
                put(pics[f"meteor_puff_{int(old * 5):02d}"], sx + (spot - sx) * b - 11 + jit[q][0] * (1 + old), sy + (ground - 24 - sy) * b - 14 + jit[q][1] - old * 9)
        for c in chips:
            c[3] += 420 * ms / 1000
            c[0] += c[2] * ms / 1000
            c[1] += c[3] * ms / 1000
            if c[1] < ground - 6:
                put(pics[f"meteor_chip{kind}_{c[4]:02d}"], c[0] - 5, c[1] - 5)
        frames.append(im.convert("RGB"))
    ep.save_gif(os.path.join(out, f"meteor_{kind}.gif"), frames, 3, ms)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    if "--gif" in sys.argv:
        for each in sys.argv[sys.argv.index("--gif") + 1:] or KINDS:
            gif(sys.argv[1], each)
    else:
        (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
