"""The leathery egg and what jumps out of it, moving (Design/meteors.md). The game plays this very scene: lily_egg_export.py writes it down.
Usage: python -I lily_leathery.py <out_dir>   writes leathery_scene.gif, leathery_loops.gif and leathery_frames.png
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from PIL import Image

import lily_meteor_ideas as mi
from lily_meteor_ideas import back, finger, game, ground, oval, pebbled, sac, tail
from lily_relief import LIGHT, Relief, grown

EW, EH = 72, 74                                                            # the egg's canvas; it stands on row EH - 2
EB = EH - 2
CW = 116                                                                   # the creature's leap canvas, its middle in the middle


def mix(a, b, t):
    return [tuple(p + (q - p) * t for p, q in zip(u, v)) for u, v in zip(a, b)]


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ---- the egg ---------------------------------------------------------------------------------------------------------------------

def root(r, pts):
    r.tube(pts, "root", lambda t, u, xx, yy: np.where(np.floor(t) % 3 == 0, -0.2, 0.06))


RIM, DEEP = 14.3, 18.6                                                     # the cap: how wide its rim is, how high it stands
TILT = np.radians(23)                                                      # we look down on it a little
YAW = np.radians(9)                                                        # and it does not stand square to us
# where each petal sits, how far it leans out, how much of its curl it loses, when it starts
PETALS = {"back": (180, 30, 0.50, 0.16), "left": (-90, 47, 0.62, 0.08), "right": (90, 42, 0.58, 0.0), "front": (0, 138, 1.05, 0.24)}
LATE = 0.26                                                                # the last one starts this much after the first


@lru_cache(64)
def shell(which, opened):
    """One petal: a quarter of the egg's top, hinged where the seams end. The fold starts at its tip and runs down to the hinge.
    -> per sample: screen x, y (from the rim's middle), depth, outward normal as we see it, u (0 hinge, 1 tip), across (-1..1), px to its edge."""
    az, lean, uncurl, late = PETALS[which]
    p = max(opened * (1 + LATE) - late, 0.0)
    mid = np.radians(az) + YAW
    u = np.linspace(0, 1, 84)[:, None]
    v = np.linspace(-1, 1, 91)[None, :]
    a = u * np.pi / 2
    phi = mid + v * np.pi / 4
    rad = RIM * np.cos(a) ** 1.3                                           # an egg's top, a little pointed
    P = np.stack([rad * np.sin(phi), DEEP * np.sin(a) * np.ones_like(v), rad * np.cos(phi)], -1)
    if p > 0:
        far = np.clip(p * 1.7 - 0.7 * (1 - u), 0, max(p, 1.0))                  # the tip is ahead, the hinge follows
        far = np.where(far < 1, far * far * (3 - 2 * np.minimum(far, 1)), far)
        grip = np.clip(u / 0.30, 0, 1)
        turn = far * (np.radians(lean) * grip * (2 - grip) + uncurl * a)
        out = np.array([np.sin(mid), 0, np.cos(mid)])
        d = np.diff(P, axis=0, prepend=P[:1])
        o, h = d @ out, d[..., 1]                                          # how each little step goes: outward, up
        side = d - o[..., None] * out - h[..., None] * np.array([0, 1, 0])
        c, s = np.cos(turn), np.sin(turn)
        d = (o * c + h * s)[..., None] * out + (h * c - o * s)[..., None] * np.array([0, 1, 0]) + side
        P = P[:1] + np.cumsum(d, axis=0)
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    c, s = np.cos(TILT), np.sin(TILT)
    seen = lambda q: (q[..., 0], -(q[..., 1] * c - q[..., 2] * s), q[..., 2] * c + q[..., 1] * s)
    x, y, z = seen(P)
    return x, y, z, np.stack(seen(n), -1), u * np.ones_like(v), v * np.ones_like(u), (1 - np.abs(v)) * rad * np.pi / 4


def put_petal(r, which, opened, x, y, shove=0.0):
    sx, sy, z, n, u, v, edge = shell(which, opened)
    i = np.floor(x + sx + shove * (0.75 + 0.25 * np.clip(-sy / 14, 0, 1))).astype(int)
    j = np.floor(y + sy).astype(int)
    keep = (i >= 0) & (i < r.w) & (j >= 0) & (j < r.h)
    order = np.argsort(z[keep])
    at = (j[keep][order], i[keep][order])

    def field(q):
        f = np.zeros((r.h, r.w))
        f[at] = q[keep][order]
        return f
    m = np.zeros((r.h, r.w), bool)
    m[at] = True
    outside = field(n[..., 2]) > 0
    sign = np.where(outside, 1, -1)
    light = sum(field(n[..., k]) * sign * LIGHT[k] for k in range(3))
    U, V, E = field(u), field(v), field(edge)
    crease, off = mi.cells(Relief(64, 48), 9)
    ti, tj = np.clip(32 + V * 10 * np.cos(U * 1.3), 0, 63).astype(int), np.clip(40 - U * 20, 0, 47).astype(int)
    hide = 0.27 + 0.36 * light + np.where(crease[tj, ti] < 0.12, -0.20, 0.07 - off[tj, ti] * 0.26)
    lips = 0.42 + 0.42 * light + np.where(E < 1.0, -0.10, 0.08)
    ribs = np.where(np.floor((V + 1) * 5.5) % 2 == 0, 0.05, -0.05)
    skin = 0.36 + 0.44 * light + ribs * (U < 0.85) - 0.22 * np.clip(0.35 - U, 0, 1) + np.where(E < 1.5, 0.16, 0)
    if opened > 0:
        r.lay(m, "hide", mi.t6(skin))
    else:                                                                  # shut: no line where it grows out of the egg
        r.lay(m, "hide", mi.t6(skin), inner=None, shadow=0)
    r.swap(m & ~outside, "hide", "flesh")
    r.swap(m & outside & (E < 2.1), "hide", "lip")
    for mat, val in (("hide", hide), ("lip", lips)):
        k = m & outside & (r.mat == r.id(mat)) & (r.tone > 0)
        r.tone[k] = mi.t6(val)[k]
    if opened < 0.12:
        r.tone[m & outside & (E < 0.75) & (U < 0.97)] = 1                  # the slit between the lips
    return m


def strands(r, opened, x, y):
    """Slime that still ties two lips together: it sags, thins and lets go."""
    names = ["front", "right", "back", "left"]
    for k in (0, 3, 1):
        a, b = shell(names[k], opened), shell(names[(k + 1) % 4], opened)
        for at in (34, 58):
            p, q = (a[0][at, -1], a[1][at, -1]), (b[0][at, 0], b[1][at, 0])
            far = np.hypot(p[0] - q[0], p[1] - q[1])
            if 2.5 < far < 13:
                sag = 1 + far * 0.22
                r.stroke([(x + p[0] + (q[0] - p[0]) * t, y + p[1] + (q[1] - p[1]) * t + sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 7)], "slime", 5 if far < 9 else 4)


def egg(opened=0.0, fingers=0.0, wave=0.0, shove=0.0, swell=0.0, find=False, drip=0.0, near=False):
    """opened 0..1 (a little over = the petals' overshoot), fingers 0..1 how far they are out, wave = their phase,
    shove = pixels its top is pushed aside from within, swell = one deep breath; near = only what is in front of the hollow."""
    r = Relief(EW, EH)
    x, b = EW // 2, EB
    k = 1 + 0.05 * swell
    rows = [(x + shove, b - 40 - swell, 7.6 * k), (x + shove * 0.7, b - 31, 14.0 * k), (x + shove * 0.3, b - 20, 15.6 * k), (x, b - 13, 13.4)]
    y = b - 33.5 - swell * 0.7                                             # the middle of the rim
    if not near:
        root(r, [(x - 14, b - 6, 1.9), (x - 21, b - 5, 1.8), (x - 25, b - 1.6, 1.5), (x - 28.4, b - 3, 0.8)])
        root(r, [(x + 14, b - 6, 1.9), (x + 21, b - 6, 1.8), (x + 25, b - 1.8, 1.5), (x + 28, b - 2, 0.8)])
        d = oval(r, x + shove * 0.75, y, RIM, RIM * np.sin(TILT))
        r.lay(d < 1, "flesh", np.where(d < 0.8, 1, 2), line=False)
        put_petal(r, "back", opened, x, y, shove)
        sides = put_petal(r, "left", opened, x, y, shove) | put_petal(r, "right", opened, x, y, shove)
        if fingers > 0.02:
            for q, (dx, up, out) in enumerate(((-8, 10, -6), (-4, 15, -3), (1, 16, 1), (5, 14, 4), (9, 9, 6))):
                w = np.sin(wave + q * 1.15)
                up = up * fingers * (1 + 0.10 * w)
                finger(r, [(x + dx * 0.7, y + 3), (x + dx + w * 0.6, y - up * 0.62), (x + dx + out * fingers + w * 2.2, y - up - max(w, 0))], 1.0, -0.04 * (q % 2))
        if find:
            r.crystal(x + 1, y + 3, 12, 19, 9, "cell", seed=2)
            r.stroke([(x - 3, y), (x - 1, y - 7), (x + 3, y - 9)], "slime", 5), r.stroke([(x + 5, y), (x + 6, y - 6), (x + 4, y - 8)], "slime", 4)
    else:
        sides = np.zeros((r.h, r.w), bool)
    lip = y + RIM * np.sin(TILT) * np.sqrt(np.clip(1 - ((r.xx - x - shove * 0.75) / (RIM + 0.4)) ** 2, 0, 1))
    pebbled(r, rows, (r.yy > lip) & ~(sides & (np.abs(r.xx - x) > 9)), inner=None)
    before = r.mat.copy(), r.tone.copy()
    if opened > 0.7:
        r.lay((np.abs(r.yy - lip - 0.4) < 0.8) & (np.abs(r.xx - x) < RIM) & ~sides, "flesh", 4, line=False, shadow=1)
    m = put_petal(r, "front", opened, x, y, shove)
    if opened < 0.55:                                                      # it still grows out of the wall: no line along its hinge
        k = (r.yy > lip) & ~m
        r.mat[k], r.tone[k] = before[0][k], before[1][k]
    if 0 < opened < 1:
        strands(r, opened, x, y)
    if opened > 0.8:
        fx, fy = shell("front", opened)[:2]
        n = np.argmax(fy)
        for n, (sx, y0) in enumerate(((x + fx.flat[n], y + fy.flat[n]), (x + 9, y + 5), (x - 11, y + 4))):
            t = (drip + n * 0.37) % 1.0                                    # slime: it grows, lets go and falls
            sx, y0, n1 = int(sx), int(y0), int(1 + min(t / 0.7, 1) * (5 + n))
            if t < 0.7:
                r.stroke([(sx, y0), (sx, y0 + n1)], "slime", 5), r.dot("slime", 6, (sx, y0 + n1)), r.dot("slime", 3, (sx + 1, y0 + n1))
            else:
                q = y0 + n1 + int(((t - 0.7) / 0.3) ** 2 * 22)
                r.stroke([(sx, y0), (sx, y0 + 1)], "slime", 5)
                if q < b:
                    r.dot("slime", 6, (sx, q)), r.dot("slime", 4, (sx, q + 1))
    for q in (-12, -6, 3, 10):
        root(r, [(x + q * 0.9, b - 4, 1.7), (x + q * 1.25, b - 2, 1.6), (x + q * 1.5 + 2, b - 1.4, 0.9)])
    return ground(r, b)


# ---- the creature, facing left -------------------------------------------------------------------------------------------------------

LEAP = [([(37, 22), (39, 11), (31, 3)], 1), ([(32, 22), (27, 11), (17, 5)], 1), ([(28, 25), (17, 18), (6, 16)], 1), ([(27, 28), (15, 27), (4, 30)], 1),
        ([(27, 32), (16, 36), (7, 43)], -1), ([(29, 35), (21, 44), (14, 54)], -1), ([(33, 37), (30, 49), (24, 60)], -1), ([(38, 37), (41, 49), (37, 60)], -1)]


def turned(p, about, a):
    c, s = np.cos(a), np.sin(a)
    x, y = p[0] - about[0], p[1] - about[1]
    return (about[0] + x * c - y * s, about[1] + x * s + y * c) + tuple(p[2:])


def eyes(r, at, mood="", look=0):
    """mood: "" small and sour, "dazed" crosses, "happy" two arcs, "wide" big and white with a pupil that looks (-1, 0, 1), "blink"."""
    for x, y in at:
        x, y = int(round(x)), int(round(y))
        if mood == "dazed":
            r.dot("crawler", 5, *[(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
            r.dot("rubber", 0, (x - 1, y - 1), (x, y), (x + 1, y + 1), (x + 1, y - 1), (x - 1, y + 1))
        elif mood == "happy":
            r.dot("crawler", 5, *[(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]), r.dot("rubber", 0, (x - 1, y + 1), (x, y), (x + 1, y + 1))
        elif mood == "blink":
            r.dot("crawler", 5, *[(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]), r.dot("rubber", 0, (x - 1, y), (x, y), (x + 1, y))
        elif mood == "wide":
            r.lay(oval(r, x + 0.5, y - 0.5, 2.5, 2.9) < 1, "white", 6, shadow=0)
            r.dot("rubber", 0, (x + look, y - 1), (x + look, y))
        else:
            r.lay(oval(r, x + 0.5, y + 0.5, 1.9, 1.9) < 1, "crawler", 5, line=False, shadow=0)
            r.dot("rubber", 0, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)), r.dot("white", 6, (x, y))


def leap(heading=0.0, sweep=0.0, lash=0.0):
    """In the air, seen from above. heading: radians, + = climbing; sweep: + = fingers trailing, - = reaching ahead; lash: the tail's phase."""
    r = Relief(CW, CW)
    mid = (36, 30)

    def put(pts):
        return [(p[0] - mid[0] + CW / 2, p[1] - mid[1] + CW / 2) + tuple(p[2:]) for p in (turned(q, mid, heading) for q in pts)]
    w = np.sin(lash) * 6
    v = np.sin(lash - 1.1) * 8
    tail(r, put([(48, 33, 3.6), (58, 36 + w * 0.3, 3.0), (69, 35 + w, 2.5), (79, 31 + v, 2.0), (83, 22 + v, 1.6), (77, 16 + v, 1.2), (72, 20 + v, 0.7)]))
    for n, (pts, side) in enumerate(LEAP):
        a = sweep * side * (0.75 + 0.25 * ((n % 4) / 3))
        base, knee, tip = pts
        finger(r, put([base, turned(knee, base, a), turned(turned(tip, base, a), turned(knee, base, a), a * 0.45)]), 1.1)
    sac(r, put([(43, 27, 4.2), (49, 24.6, 5.4), (55, 25.4, 4.4)])), sac(r, put([(42, 37, 4.2), (48, 41.4, 5.4), (55, 43, 4.4)]), -0.1)
    r.tube(put([(28, 29, 6.6), (36, 29.5, 8.0), (44, 31, 5.8)]), "crawler", lift=-0.12)
    back(r, put([(25, 28.6, 3.8), (35, 29.4, 5.0), (44, 31, 4.6), (50, 34, 3.4)]), 0.04)
    eyes(r, put([(23.4, 25), (23.4, 30)]))
    r.tidy()
    return np.array(r.picture())


SW, SH = 100, 92                                                           # splat and run canvas; ground row SH - 2


def splat(hit=0.0, fall=0.0, shake=0.0, mood="dazed", hug=0.0, pat=0.0, look=0):
    """hit 1 = the moment it strikes, flat and wide; fall 0..1 = the fingers in the air come down; shake = shivers, px;
    hug 0..1 = it squeezes what it thinks it has caught; pat 0..1 = the front finger is lifted to feel."""
    r = Relief(SW, SH)
    b, ox = SH - 2, 6 + shake
    fl, wide = 1 - 0.42 * hit + 0.16 * hug, 1 + 0.12 * hit - 0.13 * hug

    def put(pts):
        return [(ox + 38 + (p[0] - 38) * wide, b - p[1] * fl) + tuple(p[2:]) for p in pts]
    grow = 0.55 + 0.45 * (1 - hit)
    r.lay((oval(r, ox + 40, b, 37 * grow + 6 * fall, 3.8) < 1 + 0.08 * np.sin(r.xx / 2.7)) & (r.yy < b), "slime", np.where(r.yy < b - 1, 5, 3))
    tail(r, put([(48, 6, 3.4), (58, 7, 2.8), (67, 14 - 7 * fall, 2.3), (69, 25 - 16 * fall, 1.8), (61, 30 - 16 * fall, 1.4), (56, 25 - 12 * fall, 0.8)]))
    for n, pts in enumerate(([(26, 9), (19, 22), (10, 31)], [(32, 10), (29, 25), (22, 37)], [(37, 10), (39, 25), (36, 38)], [(42, 9), (47, 21), (47, 32)])):
        side = -1 if n < 2 else 1
        down = [pts[0], (pts[0][0] + side * (13 - n % 2 * 3), 15), (pts[0][0] + side * (20 - n % 2 * 5), 2)]
        f = ease(fall * 1.5 - 0.15 * n)
        tw = np.sin(n * 2.1 + shake * 2.5) * 1.6 * (1 - f)
        cur = mix(pts, down, f)
        finger(r, put([cur[0], cur[1], (cur[2][0] + tw, cur[2][1])]), 1.0, -0.12)
    sac(r, put([(42, 7, 3.6), (49, 6, 4.8), (56, 4.4, 3.4)]))
    r.tube(put([(24, 5, 5.0), (34, 6.4, 7.0), (43, 5.4, 5.2)]), "crawler", lift=-0.1)
    back(r, put([(22, 7.4, 3.4), (33, 9.4, 4.0), (43, 7.6, 3.4)]), 0.05)
    for pts in ([(24, 4), (13, 7), (3, 1.4)], [(29, 3), (21, 5), (13, 1.2)], [(35, 3), (32, 5), (26, 1.2)], [(40, 3), (47, 6), (56, 1.2)]):
        lift = pat if pts[2][0] == 3 else 0
        finger(r, put([pts[0], (pts[1][0], pts[1][1] + 6 * lift), (pts[2][0] + 3 * lift, pts[2][1] + 9 * lift)]))
    eyes(r, put([(20, 8), (25, 8)]), mood, look)
    return ground(r, b)


NEAR = ([(24, 27), (11, 19), (3, 0)], [(29, 28), (20, 25), (14, 0)], [(36, 28), (39, 26), (33, 0)], [(41, 27), (52, 25), (55, 0)])
FAR = ([(27, 24), (19, 13), (14, 0)], [(32, 24), (24, 14.5), (21, 0)], [(39, 24), (50, 14.5), (48, 0)], [(43, 25), (57, 17), (61, 0)])
STRIDE, STANCE = 7.0, 0.6


def stand(p=None, crouch=0.0, pitch=0.0, claw=0.0, wave=0.0, flee=0.0, shake=0.0, mood="", look=0):
    """On its fingertips. p = the cycle of its steps (None = standing still); crouch 0..1 lowers it; pitch = how far it rears, radians;
    claw 0..1 lifts the four front fingers to grab at the air, wave = their phase; flee 0..1 = wild steps, body low, tail straight out."""
    r = Relief(SW, SH)
    b, ox = SH - 2, 8 + shake
    q0 = 0 if p is None else p
    low = 13 * crouch + (0 if p is None else 0.9 * np.sin(p * 4 * np.pi)) + 5 * flee
    y0 = b - 48 + low                                                     # the still was drawn with its ground at row 48
    d = q0 * 2 * np.pi + wave * 0.6
    w = lambda q: 2.6 * np.sin(d - q)
    stride = STRIDE * (1 + 0.5 * flee)

    def put(pts):
        return [(ox + t[0], y0 + t[1]) + tuple(t[2:]) for t in (turned(k, (46, 26), pitch) for k in pts)]

    def leg(pts, n, far):
        u = (q0 + n * 0.5 + (0.25 if far else 0.0) + n * 0.06) % 1.0
        if p is None:
            dx, up = -3 * crouch * (n - 1.5) * 0.8, 0
        elif u < STANCE:
            dx, up = stride * (2 * u / STANCE - 1), 0
        else:
            q = (u - STANCE) / (1 - STANCE)
            dx, up = stride * (1 - 2 * ease(q)), (7 + 5 * flee) * np.sin(q * np.pi)
        g = b - (6 if far else 1.6)
        (base,), (kx, ky), (tx, _) = put(pts[:1]), pts[1], pts[2]
        ground_ = [base, (ox + kx + dx * 0.45, y0 + ky - low * 0.3 - up * 0.5), (ox + tx + dx, g - up)]
        if n < 2 and claw > 0:
            k = np.sin(wave + n * 1.7 + (0.9 if far else 0))
            (ax, ay), (tx_, ty_) = (((-10, 2), (-21, -7)), ((0, -13), (-9, -25)))[n] if not far else (((-6, -9), (-18, -19)), ((8, -12), (4, -25)))[n]
            air = [base, (base[0] + ax + k, base[1] + ay), (base[0] + tx_ + 3.5 * k, base[1] + ty_ + 3 * k)]
            ground_ = mix(ground_, air, claw)
        finger(r, ground_, 0.95 if far else 1.05, -0.2 if far else 0.0)

    curl = [(50, 25, 3.6), (59, 22 + w(0.6), 3.0), (68, 24 + w(1.4), 2.5), (77, 22 + w(2.2), 2.0), (81, 14 + w(2.8), 1.6), (76, 9 + w(3.2), 1.2), (71, 12 + w(3.4), 0.7)]
    out = [(50, 24, 3.6), (58, 21 + w(0.6), 3.0), (66, 19 + w(1.6), 2.5), (74, 18 + w(2.6), 2.0), (80, 17 + w(3.4), 1.6), (85, 16 + w(4.2), 1.2), (90, 15 + w(5), 0.7)]
    tail(r, put(mix(curl, out, flee)) if pitch == 0 else [(ox + t[0], y0 + t[1] + pitch * 6, t[2]) for t in curl])
    for n, pts in enumerate(FAR):
        leg(pts, n, True)
    r.tube(put([(24, 26, 5.0), (34, 24, 7.6), (45, 25, 5.4)]), "crawler", lift=-0.1)
    back(r, put([(23, 23, 3.4), (33, 19.6, 4.2), (43, 21, 4.0), (50, 24.6, 3.2)]), 0.05)
    sac(r, put([(42, 27, 4.0), (47, 30, 4.8), (52, 31, 3.6)]))
    for n, pts in enumerate(NEAR):
        leg(pts, n, False)
    eyes(r, put([(20, 24), (25, 24)]), mood, look)
    return ground(r, b)


def run(p=0.0, crouch=0.0):
    """The scurry at its ease."""
    return stand(p, crouch)


# ---- the scene -------------------------------------------------------------------------------------------------------------------------

BG = (88, 96, 114, 255)
W, H, BASE = 362, 176, 168


class Tape:
    """In place of a picture: what was laid on it, piece by piece. it = where the creature is (its own corner, however it is turned)."""

    def __init__(self):
        self.layers, self.it = [], None


def lay(im, pic, x, y):
    if isinstance(im, Tape):
        im.layers.append((np.asarray(pic), int(x), int(y)))
        return
    im.alpha_composite(Image.fromarray(np.ascontiguousarray(pic), "RGBA"), (int(x), int(y))) if x >= 0 and y >= 0 else _clip(im, pic, int(x), int(y))


def _clip(im, pic, x, y):
    cut = pic[max(0, -y):, max(0, -x):]
    if cut.size:
        im.alpha_composite(Image.fromarray(np.ascontiguousarray(cut), "RGBA"), (max(x, 0), max(y, 0)))


def lily(im, name, x, lean=0.0, mirror=False):
    """Her own frame, leaning about her soles the way the game does it."""
    p = game(name)
    if mirror:
        p = p[:, ::-1]
    row = np.nonzero(game("idle_00")[..., 3].any(1))[0].max() + 1
    i = Image.fromarray(np.ascontiguousarray(p), "RGBA")
    if lean:
        i = i.rotate(lean, Image.NEAREST, center=(i.width / 2, row))
    lay(im, np.array(i), x - i.width // 2, BASE - row)


def above(pic, row):
    """Only what is above this row of it: the rest is still in the egg."""
    pic = pic.copy()
    pic[max(row, 0):] = 0
    return pic


def splash(im, x, t, seed=3):
    """Drops thrown up where it lands."""
    rng = np.random.default_rng(seed)
    a = np.zeros((H, W, 4), np.uint8)
    for n in range(13):
        vx, vy = rng.uniform(-3.4, 3.4), rng.uniform(1.5, 4.6)
        px, py = x + vx * t * 1.3, BASE - 3 - (vy * t - 0.30 * t * t) * 1.6
        if py < BASE - 1 and 2 < px < W - 3:
            q, j = int(px), int(py)
            a[j - 1:j + 2, q] = a[j, q - 1:q + 2] = (44, 68, 24, 255)
            a[j, q] = (200, 236, 144, 255)
    lay(im, a, 0, 0)


MARKS = {"?": ("0110", "1001", "0001", "0010", "0100", "0000", "0100"), "!": ("11", "11", "11", "11", "00", "11", "11")}


def mark(im, what, x, y):
    """A sign over somebody's head."""
    m = np.kron(np.array([[int(c) for c in row] for row in MARKS[what]]), np.ones((2, 2) if what == "?" else (2, 1), int)).astype(bool)
    m = np.pad(m, 1)
    pic = np.zeros(m.shape + (4,), np.uint8)
    pic[grown(m)] = (40, 28, 32, 255)
    pic[m] = (255, 236, 150, 255) if what == "?" else (255, 120, 90, 255)
    lay(im, pic, x - m.shape[1] // 2, y - m.shape[0])


def dust(im, x, t, seed=1):
    """Puffs where it takes off."""
    rng = np.random.default_rng(seed)
    r = Relief(W, H)
    for n in range(6):
        size = rng.uniform(2.4, 4.4) * (1 - t / 9)
        if size > 0.8:
            r.lay(oval(r, x + rng.uniform(-14, 14) + t * rng.uniform(0.5, 2.6), BASE - 3 - rng.uniform(0, 5) - t * rng.uniform(0.3, 1.1), size, size) < 1, "steel", 5, shadow=0)
    lay(im, np.array(r.picture()), 0, 0)


def puddle(im, x):
    r = Relief(W, H)
    r.lay((oval(r, x, BASE, 34, 3.8) < 1 + 0.08 * np.sin(r.xx / 2.7)) & (r.yy < BASE), "slime", np.where(r.yy < BASE - 1, 5, 3))
    lay(im, np.array(r.picture()), 0, 0)


def scene(part=0, parts=1, tape=None):
    """(number, picture, milliseconds) one after the other; with parts, only every parts-th, so several processes can share the work.
    With tape (a dict, filled with the number each beat starts at) not pictures but what is in them, for the game: (number, egg, still
    inside?, her, Tape, ms), without her walk back to the egg and with a longer run."""
    ex, lx, land = 292, 192, 70                                           # egg, her, where it comes down
    out = []
    drip, count = [0.0], [0]

    def shot(e, her=("walkp_side_00", 0.0, True), extra=None, ms=50, front=False):
        count[0] += 1
        drip[0] += 0.035 if tape is None else 0.0625 * (count[0] % 2)
        if count[0] % parts != part:
            return
        if tape is not None:
            on = Tape()
            if extra:
                extra(on)
            out.append((count[0], e, front, (her[0], lx - ex, her[1], her[2]), on, ms))
            return
        im = Image.new("RGBA", (W, H), BG)
        a = np.array(im)
        a[BASE:, :] = (52, 58, 72, 255)
        im = Image.fromarray(a, "RGBA")
        lily(im, her[0], lx, her[1], her[2])
        lay(im, egg(**e), ex - EW // 2, BASE - EB)
        if extra:
            extra(im)
        if front:                                                         # it is still inside: the near wall is before it
            near = egg(**e, near=True)
            lay(im, near, ex - EW // 2, BASE - EB)
        out.append((count[0], im, ms))

    def at_(im, x, y):
        if isinstance(im, Tape):
            im.it = (len(im.layers), float(x), float(y))

    def beat(name):
        if tape is not None:
            tape[name] = count[0] + 1

    shut = {}
    beat("shut")
    shot(shut, ms=700)
    beat("twitch")
    for jolts in ((1, 2, 1, -1, -2, -1, 0, 1, 0), (-1, -2, -3, -1, 1, 3, 2, 0, -1, 0)):
        for q in jolts:
            shot(dict(shove=q, swell=abs(q) * 0.3))
        shot(shut, ms=450)
    beat("open")
    for q in range(10):                                                    # one deep breath
        shot(dict(swell=np.sin(q / 9 * np.pi) * 1.6))
    for t in (0.05, 0.10, 0.14, 0.17, 0.19, 0.20, 0.20, 0.21, 0.24, 0.28, 0.32, 0.36, 0.40, 0.44, 0.48, 0.52, 0.56, 0.60, 0.64, 0.69, 0.74, 0.80, 0.87, 0.94, 1.0, 1.04, 1.06, 1.05, 1.02, 1.0):
        shot(dict(opened=t, drip=drip[0]))
    beat("fingers")
    for q in range(8):
        shot(dict(opened=1, fingers=ease(q / 7) * 0.9, wave=q * 0.5, drip=drip[0]), ("walkp_side_00", -q * 0.9, True))
    for q in range(26):                                                    # they feel about; she leans in to look
        shot(dict(opened=1, fingers=0.9, wave=3.5 + q * 0.42, drip=drip[0]), ("walkp_side_00", -7 - 3 * ease(q / 20), True))
    beat("gather")
    for f in (0.6, 0.3, 0.12, 0.05, 0.05):                                 # gone: it gathers itself
        shot(dict(opened=1, fingers=f, wave=14, swell=0.8 * (1 - f), drip=drip[0]), ("walkp_side_00", -10, True))
    beat("leap")
    n = 15
    x0, y0, x1, y1, top = ex - 6, BASE - 30, land + 8, BASE - 12, BASE - 134
    a_ = 0.44                                                             # the top of the arc comes a little before half way
    pos = []
    for q in range(n + 1):
        t = q / n
        y = top + (y0 - top) * ((a_ - t) / a_) ** 2 if t < a_ else top + (y1 - top) * ((t - a_) / (1 - a_)) ** 2
        pos.append((x0 + (x1 - x0) * t, y))
    for q in range(n):
        (px, py), (qx, qy) = pos[q], pos[q + 1]
        head = np.clip(np.arctan2(py - qy, px - qx), -1.15, 1.25)
        sweep = 1.25 - 1.65 * ease(q / 6) + 0.35 * ease((q - 10) / 4)
        her = ("walkp_side_00", -10 + 34 * ease(q / 5) - 30 * ease((q - 6) / 4), True)      # she bends over backwards, it goes by over her
        shot(dict(opened=1 + 0.06 * max(0, 3 - q), find=True, drip=drip[0]), her, lambda im, h=head, w=sweep, q=q, px=px, py=py: at_(im, px, py) or lay(im, above(leap(h, w, q * 0.8), BASE - 31 - int(py - CW // 2)) if q < 3 else leap(h, w, q * 0.8), px - CW // 2, py - CW // 2), 45, front=q < 3)
    at = land - 44
    open_ = lambda: dict(opened=1, find=True, drip=drip[0])
    sway = lambda q: ("walkp_side_00", 10 * np.cos(q * 0.9) * np.exp(-q * 0.35), True)
    front, left = ("idle_00", 0.0, False), ("walk_side_00", 0.0, False)

    def act(pic, her, x=0, right=False, up=0, sign=None, more=None):
        """One picture of it at its place: pic draws it, right = it faces her."""
        def draw(im):
            puddle(im, land - 4)
            if more:
                more(im)
            p = pic()
            at_(im, at + x, BASE - up)
            lay(im, p[:, ::-1] if right else p, at + x - (14 if right else 0), BASE - SH + 2 - up)
            if sign:
                mark(im, sign, at + x + (62 if right else 24), BASE - up - (52 if right else 30))
        shot(open_(), her, draw)

    beat("splat")
    for q, hit in enumerate((1.0, 0.8, 0.35, 0.0, -0.12, 0.0)):            # splat
        act(lambda h=hit: splat(h), sway(q), more=lambda im, q=q: splash(im, land, q + 1))
    for q in range(5):
        act(lambda: splat(0), sway(q + 6), more=lambda im, q=q: splash(im, land, q + 7))
    beat("hug")
    for q in range(4):                                                     # got you! it closes its fingers round... the floor
        act(lambda q=q: splat(0, fall=(q + 1) / 4, mood="happy", hug=0.25 * q), front if q > 1 else left)
    for q in range(18):
        act(lambda q=q: splat(0, 1, mood="happy", hug=0.55 + 0.45 * np.cos(q / 6 * 2 * np.pi)), left)
    beat("hm")
    for q in range(8):                                                     # hm
        act(lambda q=q: splat(0, 1, mood="blink" if q in (0, 1, 5) else "", hug=0.4 * (1 - ease(q / 5))), left)
    beat("feel")
    for q in range(16):                                                    # it feels: pat, pat. flat
        act(lambda q=q: splat(0, 1, mood="", pat=max(0.0, np.sin(q / 8 * 2 * np.pi))), left, sign="?" if q > 3 else None)
    beat("oh")
    for q in range(10):                                                    # oh
        act(lambda q=q: splat(0, 1, mood="wide", look=-1 if q < 5 else 1), left)
    beat("up")
    for c in (0.8, 0.5, 0.2, 0.0):
        act(lambda c=c: stand(crouch=c, mood="wide", look=1), left)
    beat("turn")
    for q in range(6):                                                     # a hop round, and there she is
        act(lambda q=q: stand(crouch=0.35 if q in (0, 5) else 0, mood="wide"), left, right=q > 2, up=int(9 * np.sin(q / 5 * np.pi)))
    beat("see")
    for q in range(12):
        act(lambda q=q: stand(mood="blink" if q == 7 else "wide", look=-1, wave=q * 0.5), left, right=True, sign="!" if q < 7 else None, up=(2, 4, 2, 0)[q] if q < 4 else 0)
    beat("rear")
    for q in range(20):                                                    # then once more: it makes itself big
        k = ease(q / 5)
        act(lambda q=q, k=k: stand(pitch=0.62 * k, claw=k, wave=q * 0.9), left, right=True)
    walk = lambda q: ("walk_side_%02d" % (q % 12), 10 * ease(q / 11), False)
    beat("come")
    for q in range(12):                                                    # she comes over and bends down to it
        lx = 192 - int(q * 3.4)
        k = 1 - ease((q - 4) / 6)
        act(lambda q=q, k=k: stand(pitch=0.62 * k, claw=k, wave=18 + q * 0.5 * k, mood="wide" if q > 4 else "", look=-1, crouch=0.3 * (1 - k)), walk(q), right=True)
    beat("small")
    for q in range(16):                                                    # it gets very small
        act(lambda q=q: stand(crouch=0.3 + 0.55 * ease(q / 5), shake=(-1) ** q * 0.6 if q > 3 else 0, mood="blink" if q == 9 else "wide", look=-1 if q < 11 else 1),
            ("walk_side_00", 11 + 5 * ease(q / 8), False), right=True)
    beat("start")
    for q in range(3):
        act(lambda: stand(mood="wide", flee=0.4), ("walk_side_00", 16, False), right=q < 1, up=(3, 6, 2)[q], sign="!")
    beat("spin")
    for q in range(10):                                                    # its fingers run before it does
        act(lambda q=q: stand(q * 0.37 % 1, flee=1, mood="wide", look=-1), ("walk_side_00", 16 - q, False), x=min(0, 3 - q // 2), more=lambda im, q=q: dust(im, land + 8, q % 5, q // 5))
    beat("bolt")
    for q in range(12 if tape is None else 70):                            # (in the game it runs on to the edge of the screen)
        far = 6 * q + 0.9 * q * q if q < 12 else 175 + 26 * (q - 11)
        look = ("walk_side_00", max(0.0, 6 - 0.6 * q), False)
        act(lambda q=q: stand((q * 0.37 if q < 12 else q * 0.375) % 1, flee=1, mood="wide", look=-1), look, x=-2 - int(far), more=(lambda im, q=q: dust(im, land + 4 - q * 5, q, 7)) if q < 9 else None)
    if tape is not None:
        return out
    for q in range(34):                                                    # she looks after it, then remembers the egg
        her = left if q < 12 else front if q < 16 else ("walkp_side_%02d" % ((q - 16) % 12), 0.0, True)
        lx += 3 if q >= 16 and lx < 200 else 0
        if lx >= 200:
            her = ("walkp_side_00", 0.0, True)
        shot(open_(), her, lambda im: puddle(im, land - 4))
    return out


def loops(part=0, parts=1):
    """Every movement by itself, over and over."""
    pics = []
    for q in range(part, 48, parts):
        im = Image.new("RGBA", (430, 124), BG)
        o = 0.5 - 0.5 * np.cos(q / 48 * 2 * np.pi)
        lay(im, egg(1.05 * ease(o * 1.3), drip=q / 24), 4, 40)
        lay(im, egg(1, fingers=0.9, wave=q / 48 * 6 * np.pi, drip=q / 24), 78, 40)
        lay(im, leap(0.0, -0.1 + 0.35 * np.sin(q / 16 * 2 * np.pi), q / 16 * 2 * np.pi), 160, 4)
        lay(im, run((q % 6) / 6), 300, 24)
        pics.append((q, im, 50))
    return pics


def save(pics, path, z):
    fr = [i.convert("RGB").resize((i.width * z, i.height * z), 0) for i, _ in pics]
    both = Image.new("RGB", (fr[0].width, fr[0].height * 3))
    for n, k in enumerate((0, len(fr) // 2, len(fr) * 2 // 3)):
        both.paste(fr[k], (0, n * fr[0].height))
    pal = both.quantize(255, dither=0)
    fr = [f.quantize(palette=pal, dither=0) for f in fr]
    fr[0].save(path, save_all=True, append_images=fr[1:], duration=[ms for _, ms in pics], loop=0, disposal=1)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    n = 6                                                                  # more only got in each other's way
    with ProcessPoolExecutor(n) as pool:
        jobs = [[pool.submit(f, k, n) for k in range(n)] for f in (scene, loops)]
        pics, turns = [[(i, ms) for _, i, ms in sorted((t for j in js for t in j.result()), key=lambda t: t[0])] for js in jobs]
    print(len(pics), "frames,", sum(ms for _, ms in pics) / 1000, "s")
    save(pics, os.path.join(out, "leathery_scene.gif"), 3)
    save(turns, os.path.join(out, "leathery_loops.gif"), 3)
    pick = pics[1:]
    cols = 7
    show = [pick[int(k)][0] for k in np.linspace(0, len(pick) - 1, 42)]
    sheet = Image.new("RGB", (cols * (W + 4), 6 * (H + 4)))
    for n, i in enumerate(show):
        sheet.paste(i.convert("RGB"), ((n % cols) * (W + 4), (n // cols) * (H + 4)))
    sheet.save(os.path.join(out, "leathery_frames.png"))
