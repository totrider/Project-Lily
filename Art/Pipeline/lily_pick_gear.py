"""Looks for Lily's pickaxe, as four parts that mix: shaft + core + left pick + right pick. Review sheets; lily_gear_export.py writes them for the game.
Some parts move: by themselves (a loop of LOOP frames) or with the swing (see Moment). At rest on frame 0 every part is its still picture.
  a shaft   the core at its left end, her two hands at the right one; its length is free
  a core    sits where the shaft and the two picks meet and covers all three joints
  a pick    drawn once, growing out of the core: the same design can be the left pick (the one that strikes: below the shaft here, she
            faces left) or the right pick (the back of the head: above it), mirrored but lit from above both times
Every pick has a marked TIP, the one point that strikes (the user's rule): it is not the picture's edge, so a design may be drawn
beyond it. The sheet solves the strike from it the way the game does (SwingRig.Fitted) and says so if a mix does not work.
Usage: python -I lily_pick_gear.py <out_dir> [parts] [mixes] [moving] [digging] [hits]
       python -I lily_pick_gear.py check       -> tries every pick on every shaft
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import lily_gear as lg
import lily_hook as lh
from lily_hook import Art
from lily_pixels import rgb

lh.MAT.update({
    "p_flame": ("fff3a8", "ffb02e", "f0601c", "8c2410"), "p_night": ("8f93c8", "3c3f78", "24264e", "0e0f26"),
    "p_emerald": ("b8ffd8", "3fd08c", "1d8a60", "0c3d2c"), "p_amethyst": ("ecd0ff", "b06cf0", "7038b4", "2e1458"),
    "p_bamboo": ("e2e08a", "b4b04c", "7f7c30", "3c3a14"), "p_bolt": ("ffffff", "a8e4ff", "4c9cf0", "1c3a90"), "p_green": ("9af08a", "3fb84a", "237a34", "0e3a1a"),
})

W, H, CX, CY = 118, 96, 36, 48           # the canvas, and the middle of the core in it


LOOP, LOOP_MS = 24, 110                   # the loop of the parts that move by themselves


class Moment:
    """What the moving parts go by. The class's own values = at rest: the still picture."""
    f = 0                                # frame of the loop
    hit = 0.0                            # 1 as the tip bites, then fading away
    fold = 0.0                           # how far the wing is folded (1 as she lifts it)
    jaw = 0.0                            # how far the skull's mouth is open
    spin = 0.0                           # how far the drill has turned (5 = back where it was)
    beat = 12                            # frames from heartbeat to heartbeat (6 while she digs)

    def __init__(self, **k):
        self.__dict__.update(k)


now = Moment()
soft = []                                # see-through pixels of the picture being drawn: (x, y, colour, 0 to 1), over it or (under=True) behind it


def wave(turns, shift=0.0):
    """A swing of -1 to 1 that is 0 on frame 0, so many times a loop."""
    return math.sin(2 * math.pi * turns * now.f / LOOP) * math.cos(shift) + (math.cos(2 * math.pi * turns * now.f / LOOP) - 1) * math.sin(shift)


for _m in ("gem", "g_ice", "p_amethyst"):                       # the same stones where the gleam is: white, their own outline
    lh.MAT["w_" + _m] = ("ffffff", "ffffff", "ffffff", lh.MAT[_m][3])
GLINT = {"crystal": (2, 2.6), "ice": (9, 3.4), "cluster": (15, 3.6), "geode": (6, 2.0)}      # first frame, px per frame


def glint(a, id, wide=False):
    """A gleam that runs over the stones of a part once a loop."""
    start, speed = GLINT[id]
    if not start <= now.f < start + 9:
        return
    ys, xs = np.nonzero(a.mat != "")
    v = (xs - CX) + (ys - CY) * 0.7
    if wide:
        speed = 7
    at = v.min() + (now.f - start) * max(speed, (v.max() - v.min()) / 8)
    half = 0.8 if id == "geode" else 1.1
    for y, x, q in zip(ys, xs, v):
        if a.mat[y, x] in ("gem", "g_ice", "p_amethyst"):
            if abs(q - at) < half:
                a.mat[y, x] = "w_" + a.mat[y, x]
            elif abs(q - at) < 2 * half and a.tone[y, x]:
                a.tone[y, x] -= 1


# ---- picks: (b, r) = b px back toward the handle, r px out from the shaft's middle line ----------------------------------------------

class Side:
    """One side of the head: s = 1 the left pick (below, strikes), -1 the right pick (above)."""

    def __init__(self, a, s):
        self.a, self.s = a, s

    def put(self, b, r, mat, tone):
        self.a.put(int(round(CX + b)), int(round(CY + self.s * r)), mat, tone)

    def poly(self, pts, mat, tone=None):
        self.a.fill(self.a.mask("poly", [(CX + b, CY + self.s * r) for b, r in pts]), mat, tone)

    def blade(self, path, width, mat, ridge=0, to=1.0):
        """A tapering body along a path. path: (b, r) points; width: (t, px); mat: a name or f(t). Its edges are lit and shaded by where
        they face; ridge = every so many px along it a dark ring."""
        t = np.linspace(0, len(path) - 1, 160)
        n = len(path)
        # a smooth curve through the points
        def smooth(v):
            i = np.clip(t.astype(int), 0, n - 2)
            u = t - i
            p = lambda k: v[np.clip(k, 0, n - 1)]
            a, b, c, d = p(i - 1), p(i), p(i + 1), p(i + 2)
            return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
        xs = CX + smooth(np.array([p[0] for p in path], float))
        ys = CY + self.s * smooth(np.array([p[1] for p in path], float))
        seg = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
        T = seg / seg[-1]
        wd = np.interp(T, [w[0] for w in width], [w[1] for w in width])
        for y in range(H):
            for x in range(W):
                d2 = (xs - x) ** 2 + (ys - y) ** 2
                k = int(d2.argmin())
                d = math.sqrt(d2[k])
                if d > wd[k] / 2 or T[k] > to:
                    continue
                tone = 1
                if d > max(0.35, wd[k] / 2 - 1.15):
                    lit = ((xs[k] - x) * 0.6 + (ys[k] - y) * 0.8) / max(d, 0.01)
                    tone = 0 if lit > 0.35 else (2 if lit < -0.35 else 1)
                if ridge and int(seg[k]) % ridge == ridge - 1:
                    tone = min(2, tone + 1)
                self.a.put(x, y, mat(T[k]) if callable(mat) else mat, tone)


def k_crystal(p):
    p.blade([(-2, 0), (-1, 6), (3, 11), (7, 15)], [(0, 6), (0.5, 5), (0.8, 3.4), (1, 1.4)], lambda t: "gem" if t > 0.6 else "bronze")
    p.put(5, 13, "white", 0)
    return 7, 15


def k_iron(p):
    p.blade([(0, 0), (0, 6), (2, 12), (6, 17)], [(0, 6), (0.6, 4.4), (1, 1.4)], "g_steel")
    return 6, 17


def k_horn(p):
    p.blade([(0, 0), (-3, 6), (-2, 12), (4, 17)], [(0, 7), (0.5, 5.4), (1, 1.2)], lambda t: "bone" if t > 0.72 else "red", ridge=3)
    return 4, 17


def k_talon(p):
    p.blade([(1, 0), (-4, 5), (-5, 12), (1, 19)], [(0, 8), (0.45, 6.6), (0.75, 4), (1, 1.2)], lambda t: "g_hide" if t > 0.42 else "red")
    for b, r in ((-5, 4), (-7, 7)):
        p.put(b, r, "red", 0), p.put(b - 1, r, "red", 1)
    return 1, 19


def k_saw(p):
    p.blade([(0, 0), (-1, 7), (1, 13), (5, 18)], [(0, 6), (0.6, 5), (1, 1.4)], "bone")
    for i, (b, r) in enumerate(((-5, 4), (-5, 8), (-4, 12))):
        p.poly([(b + 1, r - 1), (b - 2, r + 2), (b + 2, r + 2)], "g_white", 0 if p.s < 0 else 1)
    return 5, 18


def k_ice(p):
    p.poly([(-4, 1), (4, 1), (5, 9), (3, 21), (-2, 12)], "g_ice", 1)
    p.poly([(-4, 1), (-1, 1), (1, 10), (3, 21), (-2, 12)], "g_ice", 0 if p.s < 0 else 1)
    p.poly([(2, 1), (4, 1), (5, 9), (3, 20)], "g_ice", 2)
    p.poly([(-4, 2), (-8, 9), (-3, 7)], "g_ice", 0)
    p.poly([(4, 2), (9, 8), (4, 8)], "g_ice", 2)
    for r in (5, 6, 7, 12):
        p.put(0, r, "white", 0)
    return 3, 21


def k_branch(p):
    p.blade([(-1, 5), (-7, 8), (-9, 13)], [(0, 3.4), (1, 2)], "g_wood")
    p.blade([(0, 0), (-2, 7), (1, 13), (7, 18)], [(0, 7.5), (0.6, 5.4), (1, 1.6)], "g_wood")
    for b, r in ((0, 5), (-1, 9), (2, 13)):
        p.put(b, r, "g_wood", 2), p.put(b, r + 1, "g_wood", 2)
    for b, r in ((-10, 15), (2, 8)):
        d = -1 if b < 0 else 1                                                # a leaf hanging outward from its stem, lit along the vein
        for x, y, tone in ((0, 0, 1), (1, 0, 0), (0, 1, 1), (1, 1, 0), (2, 1, 1), (3, 1, 1), (1, 2, 2), (2, 2, 0), (3, 2, 1), (3, 3, 2), (4, 3, 1)):
            p.put(b + d * x, r - 1 + y, "g_leaf", tone)
    return 7, 18


def k_candy(p):
    stripe = lambda t: "g_white" if int(t * 11) % 2 else "g_candy"
    p.blade([(0, 0), (-1, 8), (1, 14), (7, 18), (13, 15), (13, 10)], [(0, 5), (0.9, 4.6), (1, 3.6)], stripe)
    return 6, 20


def star(put, b, r):
    """A little gold star that twinkles: a cross, a dot, a longer cross."""
    k = (now.f + (0 if r > 0 else 11)) % LOOP if now.f else 0
    size = 0 if 5 <= k < 8 else (2 if 8 <= k < 11 else 1)
    put(b, r, "g_gold", 0)
    for n in range(1, size + 1):
        for x, y in ((-n, 0), (n, 0), (0, -n), (0, n)):
            put(b + x, r + y, "g_gold", 1 if n == size else 0)


def k_moon(p):
    p.blade([(6, -1), (-4, 4), (-7, 12), (-2, 20), (8, 23)], [(0, 3), (0.45, 7), (0.8, 4), (1, 1)], "g_moon")
    for b, r in ((-5, 9), (-6, 13)):
        p.put(b, r, "g_moon", 2)
    star(p.put, 3, 13)
    return 8, 23


def k_wing(p):
    # three fingers and the skin between them; only the front finger's claw strikes, and the wing folds against that finger
    front = math.atan2(-8, 22)

    def q(b, r):
        if not now.fold:
            return b, r
        t, n = math.atan2(b, r), math.hypot(b, r)
        t = front + (t - front) * (1 - 0.72 * now.fold)
        return n * math.sin(t), n * math.cos(t)
    Q = lambda pts: [q(*k) for k in pts]
    p.poly(Q([(-3, 2), (-8, 12), (-7, 21), (0, 16), (6, 22), (9, 13), (18, 16), (12, 6), (4, 1)]), "g_wing", 1)
    p.poly(Q([(-3, 2), (-6, 14), (0, 16), (2, 8)]), "g_wing", 0 if p.s < 0 else 1)
    p.poly(Q([(4, 1), (12, 6), (18, 16), (9, 13)]), "g_wing", 2)
    for path in ([(0, 0), (-7, 9), (-8, 22)], [(1, 1), (4, 11), (7, 24)], [(2, 1), (11, 7), (20, 18)]):
        p.blade(Q(path), [(0, 3), (1, 1.6)], "g_hide")
    for b, r in Q(((20, 19), (7, 25))) + [(-8, 23), (-7, 24)]:
        p.put(b, r, "bone", 0)
    return -7, 24


def k_drill(p):
    p.poly([(-6, 1), (6, 1), (6, 4), (-6, 4)], "g_brass")
    for r in range(5, 23):
        w = 6.2 * (1 - (r - 5) / 19.5)
        c = 0.12 * (r - 5)
        for b in range(int(round(c - w)), int(round(c + w)) + 1):
            groove = (b * 0.55 + r - now.spin) % 5 < 1.6
            f = (b - c) / max(w, 1)
            p.put(b, r, "g_steel", 3 if groove and w > 1.4 else (0 if f < -0.35 else (2 if f > 0.45 else 1)))
    return 2, 22


def k_hammer(p):
    p.poly([(-4, 0), (4, 0), (4, 9), (-4, 9)], "g_iron")
    p.poly([(-7, 9), (7, 9), (7, 15), (-7, 15)], "g_steel")
    p.poly([(-6, 16), (6, 16)], "g_steel", 2 if p.s > 0 else 0)
    for b in (-6, 6):
        p.put(b, 12, "g_brass", 1)
    return 0, 16


def k_axe(p):
    p.poly([(-3, 0), (3, 0), (4, 6), (13, 15), (4, 19), (-6, 18), (-12, 12), (-4, 7)], "g_steel", 1)
    edge = [(14, 15), (9, 18), (4, 20), (-1, 20), (-7, 18), (-12, 13)]
    p.a.fill(p.a.mask("line", [(CX + b, CY + p.s * r) for b, r in edge], 2), "white", 0)
    p.poly([(-1, 5), (2, 5), (4, 11), (-3, 11)], "g_steel", 2)
    p.put(0, 8, "g_gold", 1), p.put(1, 8, "g_gold", 2)
    return 1, 20


def k_flame(p):
    # every tongue sways on its own and licks longer and shorter; the tip that strikes stays where it is
    def Q(pts):
        out = []
        for i, (b, r) in enumerate(pts):
            k = min(1.0, max(0.0, (r - 4) / 5)) * (1.0 if i % 2 else 0.35)
            out.append((b + k * (1.3 * wave(3, r * 0.6) + 0.7 * wave(5, b)), r + k * 1.7 * wave(4, b * 0.9)) if (b, r) != (2, 24) else (b, r))
        return out
    p.poly(Q([(-5, 1), (-9, 9), (-6, 8), (-7, 15), (-3, 13), (2, 24), (5, 14), (9, 17), (8, 9), (11, 9), (5, 1)]), "p_flame", 2)
    p.poly(Q([(-4, 1), (-5, 9), (-2, 9), (1, 19), (4, 11), (6, 11), (4, 1)]), "p_flame", 1)
    p.poly(Q([(-2, 1), (-1, 7), (1, 12), (3, 7), (2, 1)]), "p_flame", 0)
    for b, r, t, n in ((-9, 13, 1, 0), (10, 13, 1, 8), (6, 21, 0, 16)):        # sparks fly off, and the next one follows
        k = now.f % 12
        if k < 7:
            p.put(b + round(0.8 * wave(4, n)), r + k, "p_flame", 0 if k < 2 and t == 0 else (1 if k < 5 else 2))
    return 2, 23


BOLT = [(0, 0, 0, 0, None), (-3, 1, 2, -1, ((8, 9), (12, 7), (13, 11))), (2, -2, -2, 1, ((-7, 14), (-10, 12), (-10, 17))), (-1, 0, 2, 1, ((9, 11), (12, 13), (11, 17)))]
BOLT_PLAY = [0] * 5 + [1, 2, 3, 1] + [0] * 8 + [2, 0, 3, 1] + [0] * 3        # it crackles twice, with rests between


def k_bolt(p):
    dx, dy, ex, ey, fork = BOLT[BOLT_PLAY[now.f]]
    p.poly([(-3, 0), (6, 0), (2 + dx, 9 + dy), (9 + dx, 9 + dy), (-4, 25), (ex, 14 + ey), (-6 + ex, 14 + ey)], "p_bolt", 1)
    line = lambda pts, tone: p.a.fill(p.a.mask("line", [(CX + b, CY + p.s * r) for b, r in pts]), "p_bolt", tone)
    line(((6, 1), (2 + dx, 9 + dy), (9 + dx, 9 + dy), (-3, 24)), 2)
    line(((-2, 1), (-5 + ex, 13 + ey), (1 + ex, 13 + ey), (-2, 21)), 0)
    line(((1, 2), (-2 + dx, 11 + dy), (4 + dx, 11 + dy), (0, 17)), 0)
    if fork:                                                                    # a side bolt jumps off
        line(fork, 0)
    return -4, 25


def k_cluster(p):
    for base, tip, w, m in (((-3, 1), (-11, 11), 5, "p_amethyst"), ((3, 1), (12, 10), 5, "p_amethyst"), ((-2, 1), (-4, 17), 6, "p_amethyst"), ((2, 1), (4, 21), 7, "p_amethyst")):
        (b0, r0), (b1, r1) = base, tip
        L = math.hypot(b1 - b0, r1 - r0)
        ux, uy = (b1 - b0) / L, (r1 - r0) / L
        nx, ny = -uy, ux
        q = lambda f, d: (b0 + ux * L * f + nx * d, r0 + uy * L * f + ny * d)
        p.poly([q(0, -w / 2), q(0.72, -w / 2), q(1, 0), q(0.72, w / 2), q(0, w / 2)], m, 2)
        p.poly([q(0, 0), q(0.78, 0), q(1, 0), q(0.72, w / 2), q(0, w / 2)], m, 1)
        p.a.fill(p.a.mask("line", [(CX + b, CY + p.s * r) for b, r in (q(0.1, w / 2 - 1), q(0.7, w / 2 - 1))]), m, 0)
    return 4, 21


PICKS = [("crystal", "Crystal (hers now)", k_crystal), ("iron", "Iron point", k_iron), ("horn", "Horn tine", k_horn), ("talon", "Dragon talon", k_talon),
         ("saw", "Toothed bone", k_saw), ("ice", "Icicle", k_ice), ("branch", "Living branch", k_branch), ("candy", "Candy cane", k_candy),
         ("moon", "Crescent moon", k_moon), ("wing", "Dragon wing", k_wing), ("drill", "Drill", k_drill), ("hammer", "Hammer", k_hammer),
         ("axe", "Axe blade", k_axe), ("flame", "Flame", k_flame), ("bolt", "Lightning", k_bolt), ("cluster", "Amethyst cluster", k_cluster)]


# ---- shafts: from the core (b = 0) to the end; each returns its last column; her near hand holds it 5 px before that ----------------------

def rod(a, b0, b1, mat, h=1):
    f = mat if callable(mat) else (lambda b: mat)
    for b in range(b0, b1 + 1):
        for y in range(-h, h + 1):
            a.put(CX + b, CY + y, f(b), 0 if y == -h else (2 if y == h else 1))


def block(a, b0, b1, h, mat, tone=None):
    a.fill(a.mask("rect", [CX + b0, CY - h, CX + b1, CY + h]), mat, tone)


def wrap(a, b0, b1, mat, step=3):
    for b in range(b0, b1 + 1):
        for y, t in ((-1, 0), (0, 1), (1, 2)):
            a.put(CX + b, CY + y, mat, 3 if (b - b0) % step == step - 1 and y != -1 else t)


def t_teal(a):
    rod(a, -5, 46, "leather"), wrap(a, 28, 43, "teal"), block(a, 46, 47, 2, "bronze")
    a.put(CX + 48, CY, "gem", 1)
    return 46


def t_wood(a):
    rod(a, -5, 46, "g_wood")
    for b in (9, 15, 16, 23):
        a.put(CX + b, CY, "g_wood", 2)
    wrap(a, 28, 43, "cord"), block(a, 45, 46, 2, "g_wood", 2)
    return 46


def t_horn(a):
    rod(a, -4, 47, lambda b: "red")
    for b in range(6, 27, 4):
        for y in (-1, 0, 1):
            a.put(CX + b, CY + y, "red", 3 if y == 1 else 2)
        a.put(CX + b + 1, CY - 2, "red", 0)
    wrap(a, 28, 42, "cord")
    for b in (27, 43):
        block(a, b, b, 2, "bronze")
    a.put(CX + 46, CY - 1, "bone", 0), a.put(CX + 47, CY - 1, "bone", 0), a.put(CX + 46, CY, "bone", 1), a.put(CX + 47, CY, "bone", 1), a.put(CX + 48, CY, "bone", 1), a.put(CX + 46, CY + 1, "bone", 2)
    return 47


def t_branch(a):
    for b in range(-5, 47):
        o = round(math.sin(b * 0.22) * 1.2) if b < 27 else 0
        for y, t in ((-1, 0), (0, 1), (1, 2)):
            a.put(CX + b, CY + y + o, "g_wood", t)
        if b % 7 == 3:
            a.put(CX + b, CY + o, "g_wood", 2)
    for b, d in ((10, -1), (17, 1), (24, -1)):
        y = CY + d * 3
        a.put(CX + b, CY + d * 2, "g_wood", 1)
        for x, yy, t in ((1, 0, 1), (2, 0, 0), (3, 0, 1), (2, d, 1), (3, d, 2), (4, d, 2)):
            a.put(CX + b + x, y + yy, "g_leaf", t)
    for b in range(28, 44):                                                   # a vine wound round it to hold
        y = round(math.sin(b * 1.05) * 1.6)
        a.put(CX + b, CY + y, "g_leaf", 1 if y >= 0 else 0)
    block(a, 45, 46, 2, "g_wood", 1)
    return 46


def t_bone(a):
    rod(a, -4, 46, "bone")
    for b in range(5, 27, 4):
        block(a, b, b + 1, 2, "bone")
        a.put(CX + b, CY - 3, "bone", 0), a.put(CX + b + 2, CY, "bone", 3)
    wrap(a, 28, 43, "leather")
    for b, y in ((45, -2), (46, -2), (45, 2), (46, 2), (46, -1), (46, 1), (47, -1), (47, 1), (45, 0)):
        a.put(CX + b, CY + y, "bone", 0 if y < 0 else (1 if y < 2 else 2))
    return 46


def t_candy(a):
    rod(a, -5, 47, lambda b: "g_candy")
    for b in range(-5, 48):
        for y in (-1, 0, 1):
            if (b + y) % 6 < 3:
                a.put(CX + b, CY + y, "g_white", 0 if y == -1 else (1 if y == 0 else 2))
    block(a, 26, 27, 2, "g_leaf")
    for b, y, t in ((25, -4, 0), (26, -3, 1), (28, -4, 0), (27, -3, 1), (24, -3, 1), (29, -3, 2)):
        a.put(CX + b, CY + y, "g_leaf", t)
    return 47


def t_pipe(a):
    rod(a, -5, 46, "g_brass")
    for b in (8, 26, 44):
        block(a, b, b + 2, 2, "g_brass")
    a.fill(a.mask("line", [(CX + 9, CY + 4), (CX + 24, CY + 4)]), "copper_p", 1)      # a thin pipe alongside
    for b in (9, 24):
        a.put(CX + b, CY + 3, "copper_p", 2)
    a.fill(a.mask("ellipse", [CX + 14, CY - 7, CX + 20, CY - 1]), "g_brass", 1)        # the gauge
    a.fill(a.mask("ellipse", [CX + 15, CY - 6, CX + 19, CY - 2]), "g_white", 1)
    x, y = [(1, -1), (1, 0), (1, 1), (0, 1)][min(3, math.ceil(now.hit * 3))]            # its needle jumps when she strikes
    a.put(CX + 17, CY - 4, "g_candy", 2), a.put(CX + 17 + x, CY - 4 + y, "g_candy", 1)
    if now.hit:                                                                         # and steam blows off beside it
        age = 1 - now.hit
        for x, y, r in ((23, -3, 1.0), (25, -5, 1.6), (22, -7, 1.4), (26, -9, 2.0)):
            r = r + age * 1.6
            cx, cy = CX + x, CY + y - age * 7
            for py in range(int(cy - r), int(cy + r) + 1):
                for px in range(int(cx - r), int(cx + r) + 1):
                    if math.hypot(px - cx, py - cy) <= r:
                        soft.append((px, py, "ffffff" if py < cy else "c9d3e6", 0.85 * now.hit, False))
    wrap(a, 29, 43, "leather")
    return 46


def t_gold(a):
    rod(a, -5, 46, "g_gold")
    for b in range(4, 27):
        y = (b // 2) % 4
        a.put(CX + b, CY + (-1, 0, 1, 0)[y], "g_white", 1 if y < 3 else 2)
    wrap(a, 28, 43, "p_night"), block(a, 45, 46, 2, "g_gold")
    a.put(CX + 47, CY, "p_amethyst", 1), a.put(CX + 48, CY, "p_amethyst", 0)
    return 46


def t_bamboo(a):
    rod(a, -5, 46, "p_bamboo")
    for b in (6, 15, 24, 45):
        for y in (-2, -1, 0, 1, 2):
            a.put(CX + b, CY + y, "p_bamboo", 0 if y == -2 else (3 if y == 0 else 2))
    for x, y, t in ((16, -3, 1), (17, -4, 0), (18, -4, 0), (19, -5, 1), (17, -3, 2)):
        a.put(CX + x, CY + y, "g_leaf", t)
    wrap(a, 28, 43, "red")
    return 46


def t_ice(a):
    rod(a, -5, 46, "g_ice")
    for b in range(3, 27, 6):
        a.put(CX + b, CY - 1, "white", 0), a.put(CX + b + 1, CY, "white", 0), a.put(CX + b + 3, CY, "g_ice", 2)
    for b, n in ((8, 3), (13, 2), (19, 4), (24, 2)):                          # icicles hang from it
        for k in range(n):
            a.put(CX + b, CY + 2 + k, "g_ice", 1 if k < n - 1 else 0)
    wrap(a, 28, 43, "g_white")
    a.fill(a.mask("poly", [(CX + 45, CY - 2), (CX + 49, CY), (CX + 45, CY + 2)]), "g_ice")
    return 46


lh.MAT["copper_p"] = ("ffb48c", "d0764a", "8f4526", "42190c")
SHAFTS = [("teal", "Teal wrap (hers now)", t_teal), ("wood", "Plain wood", t_wood), ("horn", "Ridged horn", t_horn), ("branch", "Living branch", t_branch),
          ("bone", "Backbone", t_bone), ("candy", "Candy cane", t_candy), ("pipe", "Steam pipe", t_pipe), ("gold", "Gold and night", t_gold),
          ("bamboo", "Bamboo", t_bamboo), ("ice", "Ice", t_ice)]


# ---- cores ------------------------------------------------------------------------------------------------------------------------------

def disc(a, r, mat, tone=None, b=0, y=0):
    yy, xx = np.mgrid[0:H, 0:W]
    a.fill((xx - CX - b) ** 2 + (yy - CY - y) ** 2 <= (r + 0.45) ** 2, mat, tone)


def dots(a, pts, mat):
    for b, y, t in pts:
        a.put(CX + b, CY + y, mat, t)


def c_bronze(a):
    block(a, -3, 3, 3, "bronze"), dots(a, ((-1, 0, 0), (0, 0, 1), (0, 1, 2), (-1, 1, 1)), "gem")


def c_iron(a):
    block(a, -4, 4, 3, "g_iron"), dots(a, ((-3, -2, 0), (3, -2, 0), (-3, 2, 1), (3, 2, 1)), "g_steel")


def c_gear(a):
    turn = (now.f // 6 + (0.5 if now.f % 6 == 5 else 0)) * math.pi / 8           # it ticks on, four times a loop
    for k in range(8):
        t = k * math.pi / 4 + 0.2 + turn
        x, y = 6.6 * math.cos(t), 6.6 * math.sin(t)
        for i in (0, 1):
            for j in (0, 1):
                a.put(math.floor(CX + x + i), math.floor(CY + y + j), "g_brass", 0 if y < -2 else (2 if y > 2 else 1))
    disc(a, 5, "g_brass"), disc(a, 3, "g_dark", 0)
    dots(a, [(round(n * math.cos(turn + q)), round(n * math.sin(turn + q)), 1) for q in (0, math.pi / 2) for n in range(-3, 4)], "g_brass")
    disc(a, 1, "copper_p", 1), dots(a, ((-1, 0, 0), (0, -1, 0)), "copper_p")


LOOK = [0] * 5 + [-1, -2, -2, -2, -2, -1] + [0] * 3 + [1, 1, 1, 0] + [0] * 6
LID = [0] * 19 + [1, 2, 1] + [0] * 2


def c_eye(a):
    disc(a, 6, "g_hide"), disc(a, 4, "g_gold", 1)
    dots(a, ((-2, -2, 0), (-1, -3, 0), (-2, -1, 0), (2, 2, 2), (1, 3, 2), (2, 1, 2), (3, 1, 2)), "g_gold")
    x = LOOK[now.f]                                                            # it looks ahead at the ground, a glance back at her, a blink
    dots(a, [(x, y, 0) for y in range(-3, 4)] + [(x + 1, y, 0) for y in (-1, 0, 1)], "g_dark")
    dots(a, ((x - 1, -2, 0),), "white")
    if LID[now.f]:
        m = a.mask("rect", [CX - 5, CY - 5, CX + 5, CY - 1 if LID[now.f] == 1 else CY + 5]) & np.isin(a.mat, ("g_gold", "g_dark", "white"))
        a.fill(m, "g_hide", 1)
        dots(a, [(b, 1 if LID[now.f] == 2 else -1, 3) for b in range(-4, 5)], "g_hide")


def c_skull(a):
    # a little dragon skull that looks ahead (left), horns swept back; its mouth opens on the way down and claps shut as it hits
    o = round(4 * now.jaw)
    if o:
        a.fill(a.mask("poly", [(CX + 1, CY + 3), (CX - 7, CY + 3), (CX - 6, CY + 5 + o)]), "g_dark", 0)
        a.fill(a.mask("poly", [(CX + 2, CY + 3), (CX - 6, CY + 4 + o), (CX - 5, CY + 6 + o), (CX + 2, CY + 6)]), "bone", 1)
    disc(a, 5, "bone", None, 1, -1)
    a.fill(a.mask("poly", [(CX - 8, CY), (CX - 3, CY - 3), (CX + 1, CY + 4), (CX - 7, CY + 3)]), "bone")
    dots(a, ((-1, -2, 0), (0, -2, 0), (-1, -1, 0), (0, -1, 0), (-7, 0, 0)), "g_dark")
    dots(a, ((-6, 4, 0), (-4, 4, 0), (-2, 5, 1)), "g_white")
    dots(a, ((3, -6, 0), (4, -7, 0), (5, -7, 1), (6, -8, 1), (7, -8, 2), (4, -6, 2)), "red")
    dots(a, ((-1, -1, 0),), "p_flame")


def c_flower(a):
    for k in range(6):
        t = k * math.pi / 3 + 0.5
        disc(a, 2.0, "g_petal", 0 if math.sin(t) < -0.4 else (2 if math.sin(t) > 0.6 else 1), round(4.3 * math.cos(t)), round(4.3 * math.sin(t)))
    for k in range(6):                                                        # the petals' edges
        t = (k + 0.5) * math.pi / 3 + 0.5
        a.put(int(round(CX + 4 * math.cos(t))), int(round(CY + 4 * math.sin(t))), "g_petal", 2)
    disc(a, 1.8, "g_gold")


def c_geode(a):
    a.fill(a.mask("poly", [(CX - 7, CY - 1), (CX - 4, CY - 6), (CX + 3, CY - 6), (CX + 7, CY - 2), (CX + 6, CY + 4), (CX + 1, CY + 7), (CX - 5, CY + 5)]), "g_iron")
    a.fill(a.mask("poly", [(CX - 4, CY), (CX - 2, CY - 4), (CX + 3, CY - 3), (CX + 4, CY + 2), (CX, CY + 4), (CX - 3, CY + 3)]), "p_amethyst", 2)
    dots(a, ((-2, -2, 0), (-1, -3, 0), (-1, -2, 1), (0, -1, 0), (0, 0, 1), (2, -2, 1), (3, -1, 0), (2, 1, 0), (1, 2, 1), (-2, 1, 1), (-2, 2, 0)), "p_amethyst")
    dots(a, ((0, -2, 0),), "white")


def c_lantern(a):
    g = 0.5 - 0.5 * math.cos(4 * math.pi * now.f / LOOP) if now.f else 0.0        # the light breathes, with a waver in it
    g = max(0.0, min(1.0, g + 0.18 * wave(7)))
    block(a, -5, 5, 5, "g_iron"), block(a, -3, 3, 3, "p_flame", 1)
    disc(a, 2 + g, "p_flame", 0), dots(a, ((0, 0, 0), (0, 1, 0), (0, -1, 0)), "white")
    if g > 0.45:
        dots(a, ((1, 0, 0), (-1, 0, 0), (0, -2, 0)), "white")
    dots(a, [(0, y, 1) for y in (-3, 3)] + [(-3, y, 2) for y in (-3, 3)] + [(3, y, 2) for y in (-3, 3)], "g_iron")
    dots(a, ((-5, -5, 0), (5, -5, 0), (-5, 5, 1), (5, 5, 1)), "g_brass")
    for y in range(-15, 16):
        for x in range(-15, 16):
            k = 1 - math.hypot(x, y) / 15
            if k > 0 and g:
                soft.append((CX + x, CY + y, "ffc860", 0.5 * g * k, True))


def c_heart(a):
    # upright when the pickaxe is: the lobes at the head's end, the point toward her hands (the user's correction)
    k = now.f % now.beat
    n = 1 if now.f and k in (1, 2) else 0                                        # thump
    for y in (-3 - n, 3 + n):
        disc(a, 3 + n * 0.8, "g_pink", 1, -2 - n, y)
    a.fill(a.mask("poly", [(CX - 1, CY - 6 - n), (CX - 1, CY + 6 + n), (CX + 6 + n, CY)]), "g_pink", 1)
    if n:
        block(a, -2, 1, 2, "g_pink", 1)
    dots(a, [(b - n, y - n, 0) for b, y in ((-4, -4), (-4, -3), (-3, -5), (-3, -4), (-2, -6), (-1, -6))], "g_pink")
    dots(a, [(b + n, y + n, 2) for b, y in ((0, 5), (1, 4), (2, 3), (3, 2), (4, 1), (5, 0))] + [(b, 6 + 2 * n, 2) for b in (-3, -2, -1)], "g_pink")
    dots(a, ((-4 - n, -4 - n, 0),), "white")


def c_moon(a):
    disc(a, 6, "p_night"), disc(a, 4.3, "g_moon", 1)
    disc(a, 3.4, "p_night", 1, 2, -1)
    dots(a, ((-3, -1, 0), (-3, 0, 0), (-2, 2, 0), (-3, 1, 0)), "g_moon")
    star(lambda b, y, mat, t: a.put(CX + b, CY + y, mat, t), 2, -1)


CORES = [("bronze", "Bronze and gem (hers now)", c_bronze), ("iron", "Riveted iron", c_iron), ("gear", "Clock wheel", c_gear), ("eye", "Dragon eye", c_eye),
         ("skull", "Dragon skull", c_skull), ("flower", "Blossom", c_flower), ("geode", "Geode", c_geode), ("lantern", "Lantern", c_lantern),
         ("heart", "Heart", c_heart), ("moon", "Night sky", c_moon)]


# ---- the pickaxe put together --------------------------------------------------------------------------------------------------------------

def build(shaft=None, core=None, left=None, right=None, at=None):
    """(picture, grip, tip): the parts laid over each other, picks under the core; grip = her near hand at the shaft's end.
    at = the Moment for the parts that move (none = the still picture)."""
    global now
    now = at or Moment()
    soft.clear()
    px = np.zeros((H, W, 4), dtype=np.uint8)
    end, tip = 46, (0, 0)

    def layer(f, id=None, wide=False):
        a = Art(W, H)
        r = f(a)
        if id in GLINT:
            glint(a, id, wide)
        top = a.render()
        m = top[..., 3] > 0
        px[m] = top[m]
        return r
    if shaft:
        end = layer(lg.get(SHAFTS, shaft), shaft, True)
    if right:
        layer(lambda a: lg.get(PICKS, right)(Side(a, -1)), right)
    if left:
        tip = layer(lambda a: lg.get(PICKS, left)(Side(a, 1)), left)
    if core:
        layer(lg.get(CORES, core), core)
    for x, y, colour, k, under in soft:
        if 0 <= x < W and 0 <= y < H and k > 0.03 and not (under and px[y, x, 3] == 255):
            old = px[y, x].astype(float)
            al = old[3] / 255
            out = k + al * (1 - k)
            px[y, x] = (*((np.array(rgb(colour)) * k + old[:3] * al * (1 - k)) / out), 255 * out)
    return px, (CX + end - 5 + 0.5, CY + 0.5), (CX + tip[0] + 0.5, CY + tip[1] + 0.5)


# ---- her swinging it: the game's own fitting (SwingRig.Fitted), and the room of her window ----------------------------------------------------

def fitted(grip, tip):
    """The dig swing's poses for a pickaxe with this grip and tip: [(name, pose)], and what is wrong ('' = nothing)."""
    import lily_swing as sw
    s = sw.swings()["dig"]
    v = (tip[0] - grip[0], tip[1] - grip[1])
    out, wrong = [("carried", s["ready"])], ""
    moved, tilt = (0.0, 0.0), 0.0
    reach = sw.ARM_U + sw.ARM_F + sw.HAND - 0.8
    was_hit = False
    for name, k in zip(("lift", "top", "top", "down", "strike", "rebound"), s["keys"]):
        k = dict(k)
        if k["hit"]:
            sh = sw.shoulder(k["frame"])
            best = None
            for n in range(101):
                ang = k["angle"] + (n + 1) // 2 * (-1 if n % 2 else 1)
                t = sw.rot(v, math.radians(ang))
                if t[0] >= 0:
                    continue
                g = (k["grip"][0], sw.GROUND + 0.5 - t[1])
                short = max(0.0, math.hypot(g[0] - sh[0], g[1] - sh[1]) - reach)
                if best is None or short < best[0]:
                    best = (short, g, ang)
                if short == 0:
                    break
            if best[0] > 0:
                wrong = f"her arm is {best[0]:.1f} px too short"
            moved, tilt = (best[1][0] - k["grip"][0], best[1][1] - k["grip"][1]), best[2] - k["angle"]
            k["grip"], k["angle"] = best[1], best[2]
        else:
            if was_hit:
                k["grip"], k["angle"] = (k["grip"][0] + moved[0], k["grip"][1] + moved[1]), k["angle"] + tilt
            under = k["grip"][1] + sw.rot(v, math.radians(k["angle"]))[1] - (sw.GROUND - 1.5)
            if under > 0:
                k["grip"] = (k["grip"][0], k["grip"][1] - under)
        was_hit = k["hit"]
        out.append((name, k))
    return out, wrong


FRAME_OFF = None


def outside(px, grip, poses):
    """How many art pixels of the pickaxe leave her window over the swing (the game's frame: 114 x 143, 18 px of margin around it)."""
    import lily_swing as sw
    with open(os.path.join(lg.SPRITES, "animations.json")) as f:
        near = lg.json.load(f)["swing_rig"]["shoulders"][0]
    s = sw.shoulder(0)
    off = (near[0] - s[0], near[1] - s[1])
    ys, xs = np.nonzero(px[..., 3])
    worst = 0.0
    for _, k in poses:
        a = math.radians(k["angle"])
        dx, dy = xs + 0.5 - grip[0], ys + 0.5 - grip[1]
        x = k["grip"][0] + off[0] + dx * math.cos(a) - dy * math.sin(a)
        y = k["grip"][1] + off[1] + dx * math.sin(a) + dy * math.cos(a)
        worst = max(worst, (-18 - x).max(), (x - 132).max(), (-18 - y).max(), (y - 161).max())
    return worst


def swung(pose, px, grip, size=(170, 190), at=(50, 44)):
    import lily_bow as lbow
    import lily_finds as lf
    import lily_swing as sw
    out = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    s = sw.shoulder(pose["frame"])
    sn, sf = (s[0] + at[0], s[1] + at[1]), (s[0] + 0.5 + at[0], s[1] + 0.5 + at[1])
    g = (pose["grip"][0] + at[0], pose["grip"][1] + at[1])
    d = sw.rot((-1.0, 0.0), math.radians(pose["angle"]))
    far = (g[0] + d[0] * pose["slide"], g[1] + d[1] * pose["slide"])
    (nu, nup), (nf, nfp) = lbow.arm_parts("red")
    (fu, fup), (ff, ffp) = lbow.arm_parts("red_far")
    el, au, af = sw.two_bone(sf, far)
    sw.place(out, fu, fup, sf, au), sw.place(out, ff, ffp, el, af)
    lf.over(out, body(pose["frame"]), *at)
    tool = np.zeros_like(out)
    sw.place(tool, px, grip, g, math.radians(pose["angle"]))
    k = tool[..., 3:4] / 255.0
    al = out[..., 3:4] / 255.0
    full = k + al * (1 - k)
    out[..., :3] = (tool[..., :3] * k + out[..., :3] * al * (1 - k)) / np.maximum(full, 1e-6)
    out[..., 3:] = full * 255
    el, au, af = sw.two_bone(sn, g)
    sw.place(out, nu, nup, sn, au), sw.place(out, nf, nfp, el, af)
    row = sw.GROUND + 1 + at[1]
    line = out[row:row + 1]
    line[line[..., 3] == 0] = (*rgb("7d869a"), 255)                              # the ground
    return out


BODY = {}


def body(i):
    import lily_swing as sw
    if i not in BODY:
        BODY[i] = sw.body_frame(i, False)
    return BODY[i]


# ---- the sheets --------------------------------------------------------------------------------------------------------------------------

def marked(px, tip):
    """The tip shown by a small cross beside the drawing's own pixels."""
    px = px.copy()
    x, y = int(tip[0]), int(tip[1])
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        px[y + dy, x + dx] = (90, 255, 120, 255)
    return px


def sheet_parts(out):
    rows = lg.rows_of([(f"shaft {i + 1}  {n}", lg.tile(build(id)[0][CY - 9:CY + 9, CX - 8:CX + 52], 5)) for i, (id, n, _) in enumerate(SHAFTS)], 5)
    rows += lg.rows_of([(f"core {i + 1}  {n}", lg.tile(build(None, id)[0][CY - 11:CY + 11, CX - 17:CX + 17], 5)) for i, (id, n, _) in enumerate(CORES)], 10)
    cells = []
    for i, (id, n, _) in enumerate(PICKS):
        both, _, tip = build(None, None, id, id)
        cells.append((f"pick {i + 1}  {n}", np.concatenate([lg.tile(both[CY - 29:CY + 30, CX - 16:CX + 24], 4),
                                                            lg.tile(marked(both, tip)[CY:CY + 30, CX - 16:CX + 24], 2, size=(40, 118))], axis=1)))
    rows += lg.rows_of(cells, 8)
    lg.page(rows, os.path.join(out, "pick_parts.png"))


MIXES = [("hers now", "teal", "bronze", "crystal", "crystal"), ("clockwork", "pipe", "gear", "drill", "hammer"), ("living branch", "branch", "flower", "branch", "branch"),
         ("bones", "bone", "skull", "saw", "talon"), ("candy", "candy", "heart", "candy", "hammer"), ("night sky", "gold", "moon", "moon", "moon"),
         ("dragon", "horn", "eye", "talon", "wing"), ("frost", "ice", "geode", "ice", "cluster"), ("embers", "wood", "lantern", "flame", "axe"),
         ("storm", "bamboo", "iron", "bolt", "bolt"), ("dragon wing in front", "horn", "eye", "wing", "wing"), ("miner", "wood", "iron", "iron", "hammer")]


def sheet_mixes(out):
    cells, held = [], []
    for name, *parts in MIXES:
        px, grip, tip = build(*parts)
        poses, wrong = fitted(grip, tip)
        o = outside(px, grip, poses)
        print(f"{name:22} strike at {poses[5][1]['angle']:.0f} degrees; {wrong or 'reaches the ground'}; {'inside her window' if o <= 0 else f'{o:.0f} px outside her window'}")
        cells.append((name, lg.tile(px[CY - 28:CY + 29, CX - 20:CX + 52], 4)))
        held.append((name, np.concatenate([lg.tile(swung(poses[2][1], px, grip), 2), lg.tile(swung(poses[5][1], px, grip), 2)], axis=1)))
    lg.page(lg.rows_of(cells, 6) , os.path.join(out, "pick_mixes.png"))
    lg.page(lg.rows_of(held, 3), os.path.join(out, "pick_swung.png"))


def check():
    """Every pick on every shaft: the tip reaches the ground and nothing leaves her window."""
    bad = 0
    for shaft, _, _ in SHAFTS:
        for left, _, _ in PICKS:
            px, grip, tip = build(shaft, "gear", left, "wing")                 # the widest core and back pick
            poses, wrong = fitted(grip, tip)
            o = outside(px, grip, poses)
            if wrong or o > 0:
                bad += 1
                print(shaft, left, wrong, f"{o:.1f} px outside her window")
    print(f"{len(SHAFTS) * len(PICKS)} mixes tried, {bad} do not work")


# ---- the moving ones -------------------------------------------------------------------------------------------------------------------------

def save_gif(frames, path, ms):
    from PIL import Image
    pick = [frames[k * (len(frames) - 1) // 5] for k in range(6)]                 # one palette for all frames, or colours would flicker
    first = Image.new("RGB", (frames[0].width, frames[0].height * 6))
    for k, f in enumerate(pick):
        first.paste(f, (0, k * f.height))
    pal = first.quantize(255)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0)


def pretend(f):
    """A lift and a strike in the middle of the loop, for the parts that go with the swing."""
    return Moment(f=f, hit=max(0.0, 1 - (f - 12) / 8) if f >= 12 else 0.0, fold=min(1.0, max(0.0, (f - 3) / 4)) if f < 11 else 0.0,
                  jaw=(0.5, 1.0, 1.0)[f - 9] if 9 <= f < 12 else 0.0, spin=1.25 * min(12, max(0, f - 7)))


def moving(f):
    """One picture of the moving parts' sheet."""
    P = lambda id, name: (name, dict(left=id, right=id), (CY - 30, CY + 31, CX - 16, CX + 25), 3)
    C = lambda id, name: (name, dict(core=id), (CY - 16, CY + 17, CX - 16, CX + 17), 4)
    S = lambda id, name: (name, dict(shaft=id), (CY - 20, CY + 10, CX - 8, CX + 52), 4)
    groups = [("always moving", [P("flame", "Flame"), P("bolt", "Lightning"), P("moon", "Crescent moon"), C("lantern", "Lantern"), C("gear", "Clock wheel"), C("eye", "Dragon eye"), C("moon", "Night sky")]),
              ("with the swing", [P("drill", "Drill: spins as it bites"), P("wing", "Wing: folds, snaps open"), C("skull", "Skull: jaw claps shut"), C("heart", "Heart: beats"), S("pipe", "Steam pipe: needle and steam")]),
              ("glints", [P("crystal", "Crystal"), P("ice", "Icicle"), P("cluster", "Amethyst"), C("geode", "Geode"), S("ice", "Ice")])]

    return lg.page([[(n, lg.tile(build(at=pretend(f), **k)[0][y0:y1, x0:x1], z)) for n, k, (y0, y1, x0, x1), z in row] for _, row in groups])


def sheet_moving(out):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:
        frames = list(pool.map(moving, range(LOOP)))
    save_gif(frames, os.path.join(out, "pick_moving.gif"), LOOP_MS)
    from PIL import Image
    shown = [frames[f] for f in (5, 7, 10, 13)]
    strip = Image.new("RGB", (frames[0].width * 2, frames[0].height * 2))
    for i, f in enumerate(shown):
        strip.paste(f, (i % 2 * f.width, i // 2 * f.height))
    strip.save(os.path.join(out, "pick_moving_frames.png"))


DIGGERS = [("clockwork", "pipe", "gear", "drill", "hammer"), ("dragon", "horn", "eye", "wing", "wing"), ("embers", "wood", "lantern", "flame", "axe"),
           ("storm", "bamboo", "iron", "bolt", "bolt"), ("bones", "bone", "skull", "saw", "talon"), ("frost", "ice", "geode", "ice", "cluster"),
           ("candy", "candy", "heart", "candy", "hammer"), ("night sky", "gold", "moon", "moon", "moon")]
STEP = 0.05                                                                       # seconds per picture; the whole = one loop of the parts


def timeline(grip, tip):
    """(pose, Moment) for every picture: held over her shoulder, three strikes, back."""
    poses, _ = fitted(grip, tip)
    ready, keys = poses[0][1], [dict(k) for _, k in poses[1:]]
    run = [(ready, 0.3, "")]
    for n in range(3):
        for i, k in enumerate(keys):
            run.append((k, k["seconds"] + (0.08 if n == 0 and i == 0 else 0), ("lift", "lift", "top", "down", "strike", "after")[i]))
    total = LOOP * LOOP_MS / 1000
    left = total - sum(r[1] for r in run)
    run += [(keys[-1], max(0.0, left - 0.22), ""), (ready, 0.22, "")]
    out, spin, hit = [], 0.0, 0.0
    count = round(total / STEP)
    for i in range(count):
        t, prev, part = i * STEP, ready, 0.0
        for pose, seconds, what in run:
            if t < part + seconds or (pose, seconds, what) == run[-1]:
                break
            part += seconds
            prev = pose
        f = min(1.0, (t - part) / max(seconds, 1e-6))
        ease = {"in": f * f, "out": 1 - (1 - f) ** 2}.get(pose.get("ease"), f)
        mix = lambda a, b: a + (b - a) * ease
        p = dict(frame=pose["frame"] if f >= 0.5 else prev["frame"], grip=[mix(prev["grip"][0], pose["grip"][0]), mix(prev["grip"][1], pose["grip"][1])],
                 angle=mix(prev["angle"], pose["angle"]), slide=mix(prev["slide"], pose["slide"]))
        if what == "after" and f < STEP / seconds:
            p, hit = dict(prev), 1.0                                             # (the strike itself always gets a picture)
        else:
            hit = max(0.0, hit - 0.13)
        spin += 1.25 if what in ("down", "strike", "after", "top") else (0.6 if hit else 0)
        fold = f if what == "lift" and pose is keys[0] else (1.0 if what in ("lift", "top") else (0.5 if what == "down" else 0.0))
        out.append((p, Moment(f=int(t * 1000 / LOOP_MS) % LOOP, hit=hit, fold=fold, spin=spin, beat=6, jaw=1.0 if what in ("down", "strike") else (0.5 if what == "top" else 0.0))))
    return out


# ---- what flies up where the tip bites ------------------------------------------------------------------------------------------------------
# The game throws bits of earth from the tip on every strike already; each front pick adds its own. All numbers in art px and seconds.

SHAPES = {"dot": ((0, 0),), "clod": ((0, 0), (1, 0), (0, 1), (1, 1)), "shard": ((0, 0), (1, -1), (0, -1), (2, -2)), "splinter": ((0, 0), (1, -1), (2, -2), (3, -3)),
          "flake": ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)), "leaf": ((0, 0), (1, 0), (1, -1), (2, -1), (2, -2)), "petal": ((0, 0), (1, 0), (0, -1)), "crumb": ((0, 0), (1, 0))}
EARTH = ("6b4a2f", "8a6a48", "4a3524", "9a958c", "c9b79a")                  # (BodySprite.ChipColours)
SPARK = ("fff8d0", "ffd868", "ff9a3c")


def bits(n, colours, shape="dot", side=13, up=(7, 22), life=(0.28, 0.48), fall=1.0, late=0.0, sway=0.0):
    """n bits thrown to both sides; fall: 1 = like the earth, below 0 = they rise; late = the last of them starts this much later."""
    return dict(n=n, colours=colours, shape=shape, side=side, up=up, life=life, fall=fall, late=late, sway=sway)


def dust(n, side, size=3.0, colour="b9a48c"):
    return bits(n, (colour,), "puff", side, (0, 3), (0.35, 0.6), 0.0) | dict(size=size)


HITS = {
    "crystal": [bits(7, ("d8ffff", "48dff0", "1fa8c8"), "shard", 16, (9, 24)), bits(2, ("ffffff",), "flake", 9, (10, 20), (0.2, 0.35))],
    "iron": [bits(10, SPARK, "streak", 24, (8, 26), (0.18, 0.36))],
    "horn": [bits(4, EARTH, "clod", 15, (10, 26)), dust(2, 9)],
    "talon": [bits(6, EARTH, "clod", 17, (12, 28)), dust(2, 9)],
    "saw": [bits(4, EARTH, "clod", 15), bits(4, ("ffffff", "ecd9b8"), "petal", 14, (10, 24))],
    "ice": [bits(6, ("ffffff", "bdeeff", "6fbfe8"), "splinter", 16), bits(4, ("ffffff",), "flake", 12, (8, 16), (0.5, 0.8), 0.15, sway=2)],
    "branch": [bits(5, ("a5dc62", "5fae3c", "35782f"), "leaf", 17, (12, 22), (0.6, 0.9), 0.25, sway=3), bits(2, ("ffd9ea", "f590bd"), "petal", 14, (12, 20), (0.6, 0.9), 0.25, sway=3)],
    "candy": [bits(11, ("e2303a", "ffffff", "ff7a74"), "crumb", 17, (8, 24))],
    "moon": [bits(5, ("fff0a0", "f2c23e"), "flake", 14, (10, 22), (0.45, 0.75), 0.2), bits(5, ("dfe6ff", "ffffff"), "dot", 16, (8, 22), (0.4, 0.7), 0.2)],
    "wing": [dust(8, 24, 3.6), bits(3, EARTH, "clod", 20, (4, 10))],
    "drill": [bits(20, SPARK, "streak", 24, (6, 26), (0.16, 0.3), late=0.22), bits(5, EARTH, "clod", 12, (10, 24), late=0.15)],
    "hammer": [dust(8, 20, 3.4), bits(6, EARTH, "clod", 20, (5, 13))],
    "axe": [bits(6, SPARK, "streak", 19, (8, 22), (0.16, 0.3)), bits(4, EARTH, "clod", 15)],
    "flame": [bits(10, ("fff3a8", "ffb02e", "f0601c"), "dot", 11, (6, 14), (0.45, 0.8), -0.12, late=0.15, sway=2), dust(2, 8, 2.6, "6a5a58")],
    "bolt": [dict(arc=True), bits(8, ("ffffff", "a8e4ff", "4c9cf0"), "streak", 22, (8, 26), (0.16, 0.32))],
    "cluster": [bits(8, ("ecd0ff", "b06cf0", "7038b4"), "shard", 16, (9, 24)), bits(2, ("ffffff",), "flake", 9, (10, 20), (0.2, 0.35))],
}


def spray(cell, pick, at, t, seed):
    """Paints what flies from a strike t seconds ago at the point `at` onto a picture. The same strike gives the same bits every time."""
    import random
    rng = random.Random(seed)

    def dot(x, y, colour, k=1.0):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < cell.shape[1] and 0 <= y < cell.shape[0] and k > 0.03:
            lay = cell[y, x].astype(float)
            al = lay[3] / 255
            full = k + al * (1 - k)
            cell[y, x] = (*((np.array(rgb(colour)) * k + lay[:3] * al * (1 - k)) / full), 255 * full)
    for g in [bits(5, EARTH)] + HITS[pick]:
        if g.get("arc"):                                                         # lightning runs off along the ground, both ways
            for way in (-1, 1):
                x, y = at[0], at[1]
                reach = min(1.0, (t + STEP) / 0.1)
                for k in range(int(26 * reach)):
                    x += way
                    y = min(at[1], max(at[1] - 4, y + rng.choice((-1, 0, 1)) * (1 if k % 2 else 2)))
                    if t < 0.2 and k > (t - 0.1) * 220:
                        dot(x, y, "ffffff" if k % 3 else "a8e4ff"), dot(x, y + 1, "4c9cf0", 0.7)
            continue
        for i in range(g["n"]):
            r = [rng.random() for _ in range(6)]
            life = g["life"][0] + (g["life"][1] - g["life"][0]) * r[0]
            age = t - g["late"] * i / max(1, g["n"] - 1)
            if not 0 <= age < life:
                continue
            f = age / life
            colour = g["colours"][int(r[1] * len(g["colours"]))]
            dx = (1 if i % 2 else -1) * (0.25 + 0.75 * r[2]) * g["side"]
            top = g["up"][0] + (g["up"][1] - g["up"][0]) * r[3]
            fade = min(1.0, (1 - f) / 0.3)

            def where(f):
                rise = 4 * f * (1 - f) if g["fall"] == 1 else (1 - (1 - f) ** 3) - max(0, g["fall"]) * f * f * 1.5 + max(0, -g["fall"]) * f * 9
                return at[0] + dx * (1 - (1 - f) ** 1.7) + g["sway"] * min(1, f * 3) * math.sin(f * 7 + r[4] * 6), at[1] - max(0.0, rise * top)
            x, y = where(f)
            if g["shape"] == "puff":
                x, y = at[0] + dx * (1 - (1 - f) ** 2), at[1] - 1 - top * f
                size = g["size"] * (0.5 + 0.6 * f) * (0.8 + 0.4 * r[5])
                for py in range(int(y - size), int(y + size) + 1):
                    for px in range(int(x - size), int(x + size) + 1):
                        if math.hypot(px - x, py - y) <= size and py <= at[1]:
                            dot(px, py, colour, 0.6 * (1 - f))
            elif g["shape"] == "streak":                                          # drawn along the way it flies
                for k in range(6):
                    q = where(max(0.0, f - k * 0.03))
                    dot(*q, colour if k > 1 else "ffffff", fade * (1 - k * 0.13))
            else:
                flip = -1 if (r[5] > 0.5) ^ (g["sway"] > 0 and int(f * 5) % 2 == 1) else 1
                for px, py in SHAPES[g["shape"]] if r[4] > 0.25 or g["sway"] else SHAPES[g["shape"]][:2]:
                    dot(x + px * flip, y + py, colour, fade)


def struck(run, grip, tip):
    """(picture, where the tip is) of every strike in a timeline; the point in a swung() picture's pixels."""
    import lily_swing as sw
    out = []
    for i, (p, m) in enumerate(run):
        if m.hit == 1.0:
            v = sw.rot((tip[0] - grip[0], tip[1] - grip[1]), math.radians(p["angle"]))
            out.append((i, (p["grip"][0] + v[0] + 50, p["grip"][1] + v[1] + 44)))
    return out


def bite(pick):
    """The last strike of a swing close up, with what flies up."""
    mix = ("wood", "iron", pick, "iron")
    _, grip, tip = build(*mix)
    run = timeline(grip, tip)
    hit, at = struck(run, grip, tip)[-1]
    x, y = int(at[0]), int(at[1])
    out = []
    for i in range(hit - 3, hit + 17):
        p, m = run[min(i, hit + 1)]                                              # (she stays down, so the bits are seen)
        m.f = i % LOOP
        cell = swung(p, build(*mix, at=m)[0], grip)
        if i >= hit:
            spray(cell, pick, at, (i - hit) * STEP, pick)
        out.append(cell[y - 34:y + 8, x - 32:x + 32])
    return out


def sheet_hits(out):
    from concurrent.futures import ProcessPoolExecutor
    ids = [id for id, _, _ in PICKS]
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(bite, ids))
    page = lambda i: lg.page(lg.rows_of([(n, lg.tile(d[i], 4)) for (_, n, _), d in zip(PICKS, done)], 6))
    frames = [page(i) for i in range(len(done[0]))]
    save_gif(frames, os.path.join(out, "pick_hits.gif"), int(STEP * 1000))
    from PIL import Image
    strip = Image.new("RGB", (frames[0].width, frames[0].height * 2))
    for k, i in enumerate((4, 7)):
        strip.paste(frames[i], (0, k * frames[0].height))
    strip.save(os.path.join(out, "pick_hits_frames.png"))


def digging(mix):
    _, grip, tip = build(*mix[1:])
    run = timeline(grip, tip)
    cells = [swung(p, build(*mix[1:], at=m)[0], grip) for p, m in run]
    for hit, at in struck(run, grip, tip):
        for i in range(hit, min(len(cells), hit + 20)):
            spray(cells[i], mix[3], at, (i - hit) * STEP, f"{mix[0]} {hit}")
    return [c[20:180, 8:142] for c in cells]


def sheet_digging(out):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(digging, DIGGERS))
    frames = [lg.page(lg.rows_of([(m[0], lg.tile(d[i], 2)) for m, d in zip(DIGGERS, done)], 4)) for i in range(len(done[0]))]
    save_gif(frames, os.path.join(out, "pick_digging.gif"), int(STEP * 1000))
    hits = [i for i, (_, m) in enumerate(timeline(*build(*DIGGERS[0][1:])[1:])) if m.hit == 1.0]
    lg.page([[(f"picture {i}", lg.tile(d[i], 2)) for i in (0, hits[0] - 4, hits[0] - 1, hits[0], hits[0] + 2)] for d in done[:5]], os.path.join(out, "pick_digging_frames.png"))


SHEETS = {"parts": sheet_parts, "mixes": sheet_mixes, "moving": sheet_moving, "digging": sheet_digging, "hits": sheet_hits}

if __name__ == "__main__":
    if sys.argv[1] == "check":
        sys.exit(check())
    os.makedirs(sys.argv[1], exist_ok=True)
    for name in sys.argv[2:] or SHEETS:
        SHEETS[name](sys.argv[1])
        print("wrote the", name, "sheet to", sys.argv[1])
