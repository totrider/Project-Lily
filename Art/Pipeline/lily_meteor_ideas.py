"""What else a meteor could bring: review sheet (Design/meteors.md, 'Ideas'; nothing of it is in the game).
Baby dinosaurs and their egg, the leathery egg and what jumps out of it, space junk.
Usage: python -I lily_meteor_ideas.py <out_dir>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_event_plants as ep
import lily_meteor as lm
from lily_relief import Relief, curve, noise, ramp

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITES = os.path.join(HERE, "..", "..", "assets", "sprites", "lily")

ramp("rex", "1c2a14", "2f4a1e", "4a6c2a", "6c9238", "92b84a", "b8d868", "e2f4a0")
ramp("rexband", "1c2a14", "22381c", "325028", "486c34", "5e8640", "7ca050", "a4c070")
ramp("belly", "4a3420", "8c6c48", "b8946a", "dcbc8c", "f0d8ac", "faecca", "fffbec")
ramp("sauro", "102838", "1c4458", "2c647c", "4488a0", "66acc0", "94d0dc", "d0f4f4")
ramp("spot", "102838", "18384c", "20506a", "30708a", "4890a8", "68b0c4", "98d4e0")
ramp("trike", "2c1c40", "48305e", "6a4a84", "8c6aa8", "ae8cc8", "d0b0e2", "f2e0fc")
ramp("frill", "4c1c34", "7c3048", "b04c5c", "d87470", "f09c88", "fcc4a8", "fff0dc")
ramp("down", "3a2414", "6c4826", "98703c", "c0985a", "dcbc80", "f0dcaa", "fff8dc")
ramp("quill", "0c3030", "14504e", "1c7470", "2c9c90", "50c4b0", "8ce4cc", "d4fcec")
ramp("horn", "3c2c20", "78604a", "a89070", "ccb894", "e8dabc", "f8f0dc", "ffffff")
ramp("eggshell", "4c3c34", "8c7868", "b8a490", "dccab2", "f0e4cc", "fcf6e4", "ffffff")
ramp("speck", "4c3c34", "3c6460", "4c8078", "5c9c90", "74b4a4", "94ccba", "b8e4d0")
ramp("hide", "0e1614", "1e2c28", "32443c", "4a6054", "688070", "98ac98", "e4f0e0")
ramp("rust", "1c100c", "38241a", "583a28", "7c543a", "a07452", "c8a07c", "f8e4cc")
ramp("lip", "2c1008", "642810", "984018", "c86428", "e88c48", "f8b880", "fff0d8")
ramp("root", "08080a", "121416", "1e2022", "302e2a", "4a4434", "7c7048", "d8cc94")
ramp("sac", "38200e", "5c3820", "845430", "a87444", "c49460", "deb888", "fcecc8")
ramp("plushsac", "40240f", "744028", "985c3c", "b87c58", "d09c78", "e4bc9c", "f8dcc4")
ramp("flesh", "380c18", "601c2c", "903446", "c05868", "e08890", "f6b8b4", "ffe8e0")
ramp("slime", "2c4418", "54782c", "80a844", "a8d068", "c8ec90", "e4fcc0", "ffffff")
ramp("crawler", "38200e", "6c4420", "9c6a34", "c4924e", "e0b674", "f4d8a0", "fff8e0")
ramp("plush", "40240f", "865628", "b27c40", "d29e58", "e6bc7a", "f4d8a2", "fff2d0")
ramp("steel", "14161e", "2c323e", "4a5262", "6e7888", "98a2b0", "c4ccd4", "f6fafc")
ramp("foil", "4c2c08", "80500c", "b47c18", "dca82c", "f4d050", "fcec94", "fffce0")
ramp("cell", "0a1030", "142050", "1c3478", "2a50a4", "447cd0", "7cb0f0", "d0ecff")
ramp("red", "300810", "601018", "941c20", "c4302c", "e45444", "f88c74", "ffd8c8")
ramp("white", "3c4454", "8490a4", "b0bac8", "d2dae2", "e8eef2", "f8fbfc", "ffffff")
ramp("glass", "081424", "102840", "1c4464", "2c6c8c", "58a4bc", "a0dce4", "f4ffff")
ramp("pink", "5c1838", "982c58", "cc4c7c", "ec74a0", "fca0c0", "ffc8dc", "fff0f6")
ramp("slab", "000004", "08080e", "101018", "181a24", "242834", "3a4050", "8890a4")
ramp("clay", "40180c", "702c14", "9c4420", "c46434", "e08850", "f4b080", "ffe0c0")
ramp("green", "0c2810", "1a481c", "2c6c28", "44943a", "68b850", "98d878", "d4f8b8")
ramp("rubber", "0c0c10", "1a1a20", "2a2a32", "3c3c46", "54545e", "787882", "b0b0b8")


def t6(v):
    return 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int)


def flat(r, pts, mat, v=0.6, dx=0.0, dy=0.0, grain=0.0, **kw):
    """A flat face, its light running across it."""
    m = r.poly(pts)
    cx, cy = np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts])
    r.lay(m, mat, t6(v + dx * (r.xx - cx) / 10 + dy * (r.yy - cy) / 10 + (noise(r.xx / 2.2, r.yy / 2.2, 5) - 0.5) * grain), **kw)
    return m


def oval(r, x, y, rx, ry, turn=0.0):
    a = np.radians(turn)
    dx, dy = r.xx - x, r.yy - y
    return np.hypot((dx * np.cos(a) + dy * np.sin(a)) / rx, (-dx * np.sin(a) + dy * np.cos(a)) / ry)


def eye(r, x, y, look=-1, big=True, iris="slime"):
    """Large, dark and shiny."""
    x, y = int(x), int(y)
    if not big:
        r.dot("rubber", 0, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)), r.dot("white", 6, (x, y))
        return
    d = oval(r, x + 0.5, y + 0.5, 3.1, 3.7)
    r.lay(d < 1, "rubber", 0, line=False, shadow=0)
    r.swap((d < 0.8) & (r.yy > y + 1.4), "rubber", iris, 3)
    r.mat[d < 1] = np.where(r.tone[d < 1] == 0, r.id("rubber"), r.mat[d < 1])
    r.dot("white", 6, (x - 1, y - 1), (x, y - 1), (x - 1, y), (x, y), (x + 2, y + 2))


def ground(r, base):
    r.tidy()
    return np.array(r.ground(base).picture())


# ---- baby dinosaurs, looking left ----------------------------------------------------------------------------------------------

def rex():
    r = Relief(62, 50)
    b = 48
    r.tube([[(40, 36, 4.4), (43, 41, 2.6)], [(42, 45.6, 2), (37, 46, 1.8)]], "rexband")
    r.tube([(25, 30, 1.6), (20, 31, 1.3)], "rexband")
    m = r.tube([[(27, 20, 6.5), (31, 28, 7.6), (35, 34, 8.4)], [(38, 35, 7), (47, 37, 4), (54, 34, 2.4), (59, 28, 1)]], "rex")
    r.swap(m & (r.xx < 28.5 + (r.yy - 26) * 0.42) & (r.yy > 24), "rex", "belly")
    r.swap(m & (r.xx * 0.8 + r.yy * 0.35 > 36) & (np.sin((r.xx + r.yy * 0.35) * 0.95) > 0.45) & (r.yy < 38), "rex", "rexband")
    h = r.tube([[(29, 14, 9.6)], [(25, 15, 8), (15, 18, 6), (11, 19, 4.6)]], "rex")
    r.swap(h & (r.yy > 20.5 - (r.xx - 12) * 0.02) & (r.xx < 30), "rex", "belly")
    r.swap(h & (r.yy < 9.5) & (np.sin(r.xx * 1.15) > 0.3) & (r.xx > 24), "rex", "rexband")
    r.stroke([(8, 20), (13, 21), (19, 20), (24, 18)], "rex", 0)
    r.dot("white", 6, (11, 21), (16, 21), (16, 22), (11, 22), (21, 20))
    r.dot("rex", 1, (9, 16), (9, 15))
    eye(r, 24, 12)
    r.tube([[(32, 38, 4.8), (28, 42, 2.7)], [(28, 45.6, 2.1), (21, 46, 1.9)]], "rex", shadow=2)
    r.dot("belly", 5, (19, 46), (21, 47), (23, 47))
    r.tube([(28, 29, 2), (23, 31.5, 1.5), (21, 30, 1.0)], "rex")
    return ground(r, b)


def sauropod():
    r = Relief(66, 50)
    for x in (29, 43):
        r.tube([(x, 38, 3.6), (x, 45, 3.2)], "spot")
    m = r.tube([[(18, 9, 4.4), (21, 17, 4), (24, 25, 5.2), (31, 32, 8.6), (41, 33, 8.8), (48, 34, 5.6), (56, 38, 3), (62, 34, 1.2)]], "sauro")
    r.swap(m & (r.yy > 36) & (r.xx > 24) & (r.xx < 48), "sauro", "belly")
    r.swap(m & (r.xx < 21.5 + (r.yy - 17) * 0.55) & (r.yy > 13) & (r.yy < 34) & (r.xx < 29), "sauro", "belly")
    for x, y, s in ((33, 26.5, 2.2), (39, 27, 2.8), (45, 29.5, 2), (36, 31, 1.4), (42, 32.5, 1.6), (26, 24, 1.4), (23.6, 17, 1.2)):
        r.swap(m & (oval(r, x, y, s, s * 0.8) < 1), "sauro", "spot")
    r.tube([[(20, 9, 6.6)], [(17, 10, 5.6), (11, 12, 4.2)]], "sauro")
    r.stroke([(8, 14), (12, 15), (16, 14)], "sauro", 0), r.dot("sauro", 1, (9, 10))
    r.dot("pink", 4, (18, 13), (19, 13), (18, 14))
    eye(r, 17, 8)
    for x in (26, 40):
        r.tube([(x, 38, 4.2), (x - 0.5, 45, 3.7)], "sauro", shadow=2)
        r.dot("belly", 5, (x - 3, 47), (x - 1, 47), (x + 1, 47))
    r.tube([(29, 3, 0.8), (25, 5, 1.2), (22, 3.4, 0.8)], "green")                             # a leaf it has found
    return ground(r, 48)


def triceratops():
    r = Relief(62, 48)
    for x in (32, 46):
        r.tube([(x, 36, 3.8), (x, 43, 3.4)], "trike", lift=-0.24)
    m = r.tube([[(34, 30, 9.4), (43, 31, 9)], [(48, 32, 5.6), (55, 36, 2.6), (59, 35, 1)]], "trike")
    r.swap(m & (r.yy > 35), "trike", "belly")
    for x, y in ((40, 24), (45, 25.6), (49, 29), (43, 29)):
        r.swap(m & (oval(r, x, y, 1.9, 1.5) < 1), "trike", "frill")
    a = np.arctan2(r.yy - 18, r.xx - 30)
    d = np.hypot((r.xx - 30) / 11.5, (r.yy - 17.5) / 14) / (1 + 0.07 * np.cos(9 * a))
    v = 0.72 - 0.26 * d - (r.yy - 17) * 0.012
    r.lay(d < 1, "trike", t6(v))
    r.lay(d < 0.76, "frill", t6(v + 0.12 * np.cos(9 * a)), line=False, shadow=0)
    r.tube([(25, 17, 1.8), (22, 11, 1.5), (17, 7, 0.6)], "horn", lift=-0.1)
    h = r.tube([[(23, 24, 8.4)], [(18, 26, 6), (12, 28.5, 3.6)]], "trike")
    r.swap(h & (r.yy > 30), "trike", "belly")
    r.swap(h & (r.xx < 12.5), "trike", "horn")
    r.tube([(14, 25, 1.7), (12, 21, 0.6)], "horn"), r.tube([(28, 18, 2.0), (26, 11, 1.7), (21, 5, 0.6)], "horn")
    r.stroke([(10, 31), (15, 31), (20, 29)], "trike", 0)
    r.dot("pink", 4, (24, 28), (25, 28), (24, 29))
    eye(r, 20, 23)
    for x in (29, 43):
        r.tube([(x, 36, 4.4), (x - 0.5, 43, 3.9)], "trike", shadow=2)
        r.dot("horn", 5, (x - 3, 45), (x - 1, 45), (x + 1, 45))
    return ground(r, 46)


def fluff(r, parts, mat, seed=1, reach=1.3, **kw):
    """A downy form: soft tufts all along its edge."""
    tufts = [[(x + np.cos(q) * s * 0.7, y + np.sin(q) * s * 0.7, s * 0.34), (x + np.cos(q + 0.25) * (s + reach), y + np.sin(q + 0.25) * (s + reach) + 0.6, 0.5)]
             for part in parts for x, y, s in part for q in np.arange(0, 6.28, 0.55) + seed]
    return r.tube(parts + tufts, mat, lambda t, u, x, y: (noise(x / 1.6, y / 2.6, seed) - 0.5) * 0.3, **kw)


def raptor():
    r = Relief(66, 50)
    r.tube([[(39, 35, 3.6), (45, 39, 1.9), (42, 45, 1.5)], [(42, 46.2, 1.4), (37, 46.4, 1.3)]], "down", lift=-0.2)
    for q, (x, y) in enumerate(((62, 20), (64, 24), (63, 28))):                                 # the fan at the end of its tail
        r.tube([(54, 29, 1.4), (58, 27 + q, 1.8), (x, y, 1.4)], "quill", lift=-0.05 * q)
    r.tube([(40, 31, 4.4), (48, 31, 2.8), (56, 27.6, 1.6)], "down")
    fluff(r, [[(27, 23, 4.4), (31, 29, 7), (37, 31, 6.6)]], "down", 2)
    for q in range(3):
        r.tube([(21 + q * 2.6, 8 - q * 0.4, 1.2), (24 + q * 3.4, 3 + q * 1.6, 1.5), (28 + q * 3.4, 1.8 + q * 2.8, 0.7)], "quill")
    h = fluff(r, [[(23, 14, 6.6)]], "down", 5, 0.9)
    s = r.tube([(20, 15.4, 4.8), (12, 17.6, 3.0), (8.6, 18.2, 2.2)], "down")
    r.swap((h | s) & (r.yy > 18.4), "down", "belly")
    r.stroke([(7, 19), (12, 20), (17, 19)], "down", 0), r.dot("down", 0, (8, 16)), r.dot("white", 6, (10, 20), (14, 20))
    eye(r, 20, 13, iris="foil")
    r.tube([[(33, 36, 4.4), (35, 40, 2.1), (30, 45, 1.6)], [(30, 46.2, 1.5), (23, 46.4, 1.3)]], "down", shadow=2)
    r.dot("horn", 5, (22, 45), (23, 44), (23, 45), (21, 46), (24, 47))
    for q in range(4):                                                                          # a wing far too small to fly with
        r.tube([(31, 27, 1.9), (36, 31 + q * 1.1, 1.8), (41 - q * 1.6, 32 + q * 2.0, 0.9)], "quill", lift=0.06 - 0.06 * q)
    r.tube([(29, 26, 3), (33, 28, 2.6)], "down")
    return ground(r, 48)


# ---- its egg --------------------------------------------------------------------------------------------------------------------

def egg_form(r, x, b, keep=None):
    rows = [(x, b - 24, 5.2), (x, b - 18, 8.8), (x, b - 11, 10.6)]
    probe = Relief(r.w, r.h)
    m = probe.tube(rows, "eggshell", lambda t, u, xx, yy: (noise(xx / 2, yy / 2, 3) - 0.5) * 0.1, gain=0.95)
    keep = m if keep is None else m & keep
    r.lay(keep, "eggshell", probe.tone)
    n = noise(r.xx / 3.0 + 2, r.yy / 2.8, 23)
    r.swap(keep & (n > 0.70), "eggshell", "speck")
    return m


def egg(stage, who=None):
    r = Relief(40, 42)
    x, b = 20, 40
    jag = b - 15 + np.where((r.xx.astype(int) // 3) % 2 == 0, (r.xx % 3) * 1.4, 4.2 - (r.xx % 3) * 1.4)
    if stage < 2:
        egg_form(r, x, b)
        if stage:
            for pts in ([(13, 15), (17, 18), (15, 22), (20, 25), (18, 29)], [(17, 18), (23, 16), (26, 19)], [(20, 25), (26, 24), (29, 27)]):
                r.stroke([(p + 1, q + 1) for p, q in pts], "eggshell", 6), r.stroke(pts, "eggshell", 0)
    elif stage == 2:                                                      # two eyes in the dark
        egg_form(r, x, b)
        a = np.arctan2(r.yy - 22, r.xx - 19)
        hole = oval(r, 20, 23, 7.2, 4.6) < 1 + 0.13 * np.cos(7 * a + 1)
        r.lay(hole, "rubber", 1, shadow=0)
        for ex in (17, 23):
            r.lay(oval(r, ex, 23, 2.1, 2.5) < 1, "slime", 5, line=False, shadow=0)
            r.dot("rubber", 0, (ex, 23), (ex, 24), (ex - 1, 23), (ex - 1, 24)), r.dot("white", 6, (ex - 1, 22))
    else:
        inside = oval(r, x, b - 14, 9.6, 3.6) < 1
        r.lay(inside, "eggshell", 2)
        head = r.tube([[(20, 17, 8.4)], [(16, 19, 6.6), (10, 21, 4.6)]], "rex")
        r.swap(head & (r.yy > 22.5) & (r.xx < 24), "rex", "belly")
        r.stroke([(6, 22), (11, 23), (17, 21)], "rex", 0), r.dot("rex", 1, (8, 18)), r.dot("white", 6, (9, 23))
        eye(r, 16, 16)
        cap = (r.yy < 11.5 + np.where((r.xx.astype(int) // 3) % 2 == 0, 1.6, 0))
        lid = Relief(r.w, r.h)
        m = lid.tube([(22, 11, 7.6)], "eggshell")
        r.lay(m & cap, "eggshell", lid.tone)
        r.swap(m & cap & (noise(r.xx / 2.6, r.yy / 2.6, 9) > 0.66), "eggshell", "speck")
        egg_form(r, x, b, r.yy > jag + 1)
        r.tube([(12, 25, 1.7), (12.4, 28, 1.3)], "rex"), r.tube([(26, 25, 1.7), (26, 28, 1.3)], "rex")
    return ground(r, b)


# ---- the other egg ---------------------------------------------------------------------------------------------------------------

def cells(r, seed=4, cw=5.6, ch=5.0):
    """Pebbles: how far each pixel is from a crease, and where it sits on its own pebble."""
    best = np.full((2, r.h, r.w), 99.0)
    off = np.zeros((r.h, r.w))
    rng = np.random.default_rng(seed)
    for j in range(-1, int(r.h / ch) + 2):
        for i in range(-1, int(r.w / cw) + 2):
            x = (i + 0.5 * (j % 2) + rng.uniform(-0.38, 0.38)) * cw
            y = (j + rng.uniform(-0.38, 0.38)) * ch
            d = np.hypot((r.xx - x) / cw, (r.yy - y) / ch)
            near = d < best[0]
            best[1] = np.where(near, best[0], np.minimum(best[1], d))
            off = np.where(near, (r.xx - x) / cw * 0.6 + (r.yy - y) / ch, off)
            best[0] = np.where(near, d, best[0])
    return best[1] - best[0], off


def pebbled(r, rows, keep=None, seed=4):
    """A form in wet, pebbled hide with rusty patches."""
    probe = Relief(r.w, r.h)
    crease, off = cells(r, seed)
    m = probe.tube(rows, "hide", lambda t, u, x, y: np.where(crease < 0.12, -0.20, 0.07 - off * 0.26), gain=0.72, lift=-0.15)
    keep = m if keep is None else m & keep
    r.lay(keep, "hide", probe.tone)
    r.swap(keep & (noise(r.xx / 8.0 + 3, r.yy / 6.0, 12) > 0.60), "hide", "rust")
    return m


def seam(r, pts, wide=1.7):
    """Two thick lips and the dark slit between them."""
    r.tube([(x, y, wide * k) for (x, y), k in zip(pts, (0.9, 1.2, 1.1, 0.4))], "lip", lift=0.05)
    c = curve([(x, y, 0) for x, y in pts], 40)
    for x, y, _ in c[4:int(len(c) * 0.84)]:
        i, j = int(x), int(y)
        if r.mat[j, i] == r.id("lip"):
            r.tone[j, i] = 1


def petal(r, pts, mat="flesh", lift=0.0, wide=8.0, peak=0.3):
    m = r.leaf(pts, wide, mat, vein=2.6, lift=lift, peak=peak)
    r.tone[m & (r.tone == 6)] = 5
    return m


def leathery(stage):
    r = Relief(60, 66)
    x, b = 30, 64
    rows = [(x, b - 40, 7.6), (x, b - 32, 12.2), (x, b - 20, 15.6), (x, b - 13, 13.4)]
    for pts in ([(16, b - 6, 1.9), (9, b - 5, 1.8), (5, b - 1.6, 1.5), (1.6, b - 3, 0.8)], [(44, b - 6, 1.9), (51, b - 6, 1.8), (55, b - 1.8, 1.5), (58, b - 2, 0.8)]):
        r.tube(pts, "root", lambda t, u, xx, yy: np.where(np.floor(t) % 3 == 0, -0.2, 0.06))
    if stage == 0:
        pebbled(r, rows)
        top = b - 47.5
        seam(r, [(x, top + 1), (x - 5, top + 4), (x - 8.6, top + 11), (x - 10, top + 18)])
        seam(r, [(x, top + 1), (x + 5.4, top + 4), (x + 9.4, top + 11), (x + 11, top + 17)], 1.4)
        seam(r, [(x, top + 1), (x, top + 7), (x - 0.6, top + 13), (x - 1, top + 20)], 2.1)
    else:
        rim = b - 36
        petal(r, [(x, rim + 5), (x - 1, rim - 7), (x + 1, rim - 21)], wide=11.5, lift=-0.04)                          # the far one stands
        for s in (-1, 1):
            petal(r, [(x + s * 7, rim + 5), (x + s * 14, rim - 4), (x + s * 21, rim - 17)], wide=7.0, lift=0.02 if s < 0 else -0.08)
        r.lay(oval(r, x, rim + 2, 12.4, 5) < 1, "flesh", np.where(oval(r, x, rim + 3.4, 9.6, 3.4) < 1, 1, 2), line=False)
        if stage == 1:                                                    # fingers feel for the edge
            for q, (dx, up, out) in enumerate(((-8, 9, -5), (-4, 14, -3), (1, 15, 1), (5, 13, 3), (9, 8, 5))):
                finger(r, [(x + dx * 0.7, rim + 5), (x + dx, rim - up * 0.55), (x + dx + out, rim - up)], 1.0, -0.04 * (q % 2))
        elif stage == 2:
            r.crystal(x + 1, rim + 6, 12, 19, 9, "cell", seed=2)
            r.stroke([(x - 3, rim + 2), (x - 1, rim - 5), (x + 3, rim - 7)], "slime", 5), r.stroke([(x + 5, rim + 2), (x + 6, rim - 4), (x + 4, rim - 6)], "slime", 4)
        lip = rim + 2 + 5.0 * np.sqrt(np.clip(1 - ((r.xx - x) / 13.0) ** 2, 0, 1))
        pebbled(r, rows, r.yy > lip)
        edge = (np.abs(r.yy - lip - 0.6) < 0.9) & (np.abs(r.xx - x) < 13.4)
        r.lay(edge, "flesh", 5, line=False, shadow=1)
        petal(r, [(x + 1, rim + 4), (x - 1, rim + 11), (x + 2, rim + 21)], wide=11.0, lift=0.05, peak=0.14)              # the near one has folded down
        for sx, y0, n in ((x + 2, rim + 20, 5), (x + 9, rim + 7, 7), (x - 12, rim + 6, 4)):
            r.stroke([(sx, y0), (sx, y0 + n)], "slime", 5), r.dot("slime", 6, (sx, y0 + n)), r.dot("slime", 3, (sx + 1, y0 + n))
    for q in (-12, -6, 3, 10):
        r.tube([(x + q * 0.9, b - 4, 1.7), (x + q * 1.25, b - 2, 1.6), (x + q * 1.5 + 2, b - 1.4, 0.9)], "root", lambda t, u, xx, yy: np.where(np.floor(t) % 3 == 0, -0.2, 0.06))
    return ground(r, b)


def finger(r, pts, s=1.0, lift=0.0, mat="crawler"):
    """Bone between thick knuckles; the bends of pts are the knuckles."""
    out = []
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        out += [(p[0], p[1], (1.75 if k else 1.9) * s), (p[0] * 0.5 + q[0] * 0.5, p[1] * 0.5 + q[1] * 0.5, 1.05 * s)]
    r.tube(out + [(pts[-1][0], pts[-1][1], 1.35 * s)], mat, lift=lift)
    for p in pts[1:-1]:
        r.dot(mat, 6, (p[0] - 0.5, p[1] - 0.7))


def tail(r, pts, lift=0.0):
    r.tube(pts, "crawler", lambda t, u, x, y: np.where(t % 3.2 < 1.0, -0.24, 0.05), lift=lift)


def sac(r, pts, lift=0.0):
    r.tube(pts, "sac", lambda t, u, x, y: (noise(x / 1.8, y / 2.6, 8) - 0.5) * 0.3, lift=lift)


def back(r, pts, lift=0.0):
    """The ribbed plates down its middle."""
    return r.tube(pts, "crawler", lambda t, u, x, y: np.where((t + 1.6 * np.abs(u)) % 3.4 < 1.0, -0.22, 0.06) - 0.10 * (np.abs(np.abs(u) - 0.55) < 0.13), lift=lift)


def crawler(pose):
    if pose == "leap":                                                    # seen from above as it comes, every finger out
        r, b = Relief(92, 64), 62
        tail(r, [(48, 33, 3.6), (58, 37, 3.0), (69, 37, 2.5), (79, 30, 2.0), (80, 20, 1.6), (72, 16, 1.2), (68, 21, 0.7)])
        for pts in ([(37, 22), (39, 11), (31, 3)], [(32, 22), (27, 11), (17, 5)], [(28, 25), (17, 18), (6, 16)], [(27, 28), (15, 27), (4, 30)],
                    [(27, 32), (16, 36), (7, 43)], [(29, 35), (21, 44), (14, 54)], [(33, 37), (30, 49), (24, 60)], [(38, 37), (41, 49), (37, 60)]):
            finger(r, pts, 1.1)
        sac(r, [(43, 27, 4.2), (49, 24.6, 5.4), (55, 25.4, 4.4)]), sac(r, [(42, 37, 4.2), (48, 41.4, 5.4), (55, 43, 4.4)], -0.1)
        r.tube([(28, 29, 6.6), (36, 29.5, 8.0), (44, 31, 5.8)], "crawler", lift=-0.12)
        back(r, [(25, 28.6, 3.8), (35, 29.4, 5.0), (44, 31, 4.6), (50, 34, 3.4)], 0.04)
        ex, ey = 24, 27
        eyes = ((ex, ey - 2), (ex, ey + 3))
    elif pose == "splat":                                                 # flat on the ground, fingers still in the air
        r, b = Relief(84, 46), 44
        puddle = (oval(r, 40, b, 37, 3.8) < 1 + 0.08 * np.sin(r.xx / 2.7)) & (r.yy < b)
        r.lay(puddle, "slime", np.where(r.yy < b - 1, 5, 3))
        tail(r, [(48, b - 6, 3.4), (58, b - 7, 2.8), (67, b - 14, 2.3), (67, b - 25, 1.8), (59, b - 30, 1.4), (54, b - 25, 0.8)])
        for pts in ([(26, b - 9), (19, b - 22), (10, b - 31)], [(32, b - 10), (29, b - 25), (22, b - 37)], [(37, b - 10), (39, b - 25), (36, b - 38)], [(42, b - 9), (47, b - 21), (47, b - 32)]):
            finger(r, pts, 1.0, -0.12)
        sac(r, [(42, b - 7, 3.6), (49, b - 6, 4.8), (56, b - 4.4, 3.4)])
        r.tube([(24, b - 5, 5.0), (34, b - 6.4, 7.0), (43, b - 5.4, 5.2)], "crawler", lift=-0.1)
        back(r, [(22, b - 7.4, 3.4), (33, b - 9.4, 4.0), (43, b - 7.6, 3.4)], 0.05)
        for pts in ([(24, b - 4), (13, b - 7), (3, b - 1.4)], [(29, b - 3), (21, b - 5), (13, b - 1.2)], [(35, b - 3), (32, b - 5), (26, b - 1.2)], [(40, b - 3), (47, b - 6), (56, b - 1.2)]):
            finger(r, pts)
        for x, y in ((7, 15), (3, 10), (74, 11), (79, 6), (71, 5)):
            r.lay(oval(r, x, b - y, 1.4, 1.7) < 1, "slime", 5)
        ex, ey = 20, b - 8
        eyes = ((ex, ey), (ex + 5, ey))
    else:                                                                 # off, on its fingertips
        r, b = Relief(88, 50), 48
        tail(r, [(50, 25, 3.6), (59, 22, 3.0), (68, 25, 2.5), (77, 24, 2.0), (81, 16, 1.6), (76, 10, 1.2), (71, 13, 0.7)])
        for pts in ([(27, 24), (19, 13), (13, b - 12)], [(32, 24), (27, 12), (21, b - 9)], [(39, 24), (47, 12), (46, b - 8)], [(43, 25), (57, 17), (62, b - 9)]):
            finger(r, pts, 0.95, -0.2)
        r.tube([(24, 26, 5.0), (34, 24, 7.6), (45, 25, 5.4)], "crawler", lift=-0.1)
        back(r, [(23, 23, 3.4), (33, 19.6, 4.2), (43, 21, 4.0), (50, 24.6, 3.2)], 0.05)
        sac(r, [(42, 27, 4.0), (47, 30, 4.8), (52, 31, 3.6)])
        for pts in ([(24, 27), (11, 19), (3, b - 1.6)], [(29, 28), (20, 25), (15, b - 1.6)], [(36, 28), (40, 26), (33, b - 1.6)], [(41, 27), (52, 25), (55, b - 1.6)]):
            finger(r, pts, 1.05)
        ex, ey = 20, 24
        eyes = ((ex, ey), (ex + 4, ey))
    for x, y in eyes:                                                     # small and offended
        if pose == "splat":
            r.dot("crawler", 5, *[(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
            r.dot("rubber", 0, (x - 1, y - 1), (x, y), (x + 1, y + 1), (x + 1, y - 1), (x - 1, y + 1))
        else:
            r.lay(oval(r, x + 0.5, y + 0.5, 1.9, 1.9) < 1, "crawler", 5, line=False, shadow=0)
            r.dot("rubber", 0, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)), r.dot("white", 6, (x, y))
    return ground(r, b)


def button(r, x, y, tall=2):
    """An eye sewn on, two wide, with its glint."""
    r.dot("rubber", 1, *[(x + i, y + j) for i in (0, 1) for j in range(tall + 1)]), r.dot("white", 6, (x, y))


def smile(r, x, y):
    r.dot("plush", 0, (x - 1, y), (x, y + 1), (x + 1, y))


def ringed(t, u, x, y):
    return np.where(t % 3 < 1, -0.36, 0.06)


def plush_fan():
    """A: sits up, its fingers spread behind its head like a mane, its tail round its feet. 25 x 25 like her other plushies."""
    r = Relief(25, 25)
    for s in (-1, 1):
        for x1, y1 in ((2.8, 1.8), (7.6, 3.2), (10.8, 7.6), (10.6, 13)):
            r.tube([(12 + s * 3, 11, 1.0), (12 + s * (x1 + 3) * 0.5, (y1 + 11) * 0.5, 1.0), (12 + s * x1, y1, 1.5)], "plush", lift=-0.14)
            r.dot("pink", 4, (12 + s * x1, y1))
        r.tube([(12 + s * 4, 19, 2.4), (12 + s * 6.4, 21.4, 2.5)], "plushsac")
    r.tube([(12, 19, 4.6), (12, 20.4, 4.4)], "plush")
    r.dot("plush", 1, (10, 18), (11, 18), (13, 18), (14, 18), (10, 20), (11, 20), (13, 20), (14, 20))
    r.tube([(12, 11.4, 5.7)], "plush")
    r.dot("plush", 1, (12, 6), (12, 8))                                                          # the seam over its head
    button(r, 8, 10), button(r, 15, 10), smile(r, 12, 14)
    r.dot("pink", 4, (7, 14), (17, 14))
    r.tube([(20, 21, 1.5), (17, 22.8, 1.5), (11, 23, 1.4), (6, 22.6, 1.0)], "plush", ringed)
    return ground(r, 24)


def plush_egg():
    """B: peeks out of a soft egg of its own, holding on to the edge."""
    r = Relief(25, 25)
    for s in (-1, 1):
        r.leaf([(12 + s * 5, 15), (12 + s * 8, 10), (12 + s * 11, 7)], 3.6, "flesh", vein=9)
        for x1, y1 in ((2.6, 2.2), (6.8, 4)):
            r.tube([(12 + s * 2, 8, 1.4), (12 + s * x1, y1, 1.6)], "plush", lift=-0.10)
            r.dot("pink", 4, (12 + s * x1, y1))
    r.tube([(12, 10.4, 5.6)], "plush")
    button(r, 9, 9), button(r, 14, 9), smile(r, 12, 12)
    r.dot("pink", 4, (8, 12), (16, 12))
    probe = Relief(25, 25)
    m = probe.tube([(12, 17, 7.6), (12, 19, 7.4)], "hide") & (r.yy > 14.6 + 0.9 * np.sin(r.xx * 1.1))
    r.lay(m, "hide", np.clip(probe.tone, 1, 5))
    r.swap(m & (r.yy < 16.6 + 0.9 * np.sin(r.xx * 1.1)), "hide", "lip")
    r.dot("hide", 1, *[(x, y) for y in (18, 20, 22) for x in range(7 + (y == 20) * 2, 19, 4)]), r.dot("hide", 5, *[(x + 1, y - 1) for y in (20, 22) for x in range(7 + (y == 20) * 2, 13, 4)])
    for s in (-1, 1):
        for q in (3, 6):
            r.tube([(12 + s * q, 14.4, 1.2), (12 + s * q, 16.4, 1.3)], "plush", lift=0.05)
    return ground(r, 24)


# ---- space junk ------------------------------------------------------------------------------------------------------------------

def satellite():
    r = Relief(76, 50)
    def panel(x, y, n, tilt, broken=0):
        for q in range(n):
            x0, y0 = x + q * 9, y + q * tilt
            w = 8 if not (broken and q == n - 1) else 5
            flat(r, [(x0, y0), (x0 + w, y0 + tilt * 0.9), (x0 + w - 3 + (3 if w == 5 else 0), y0 + 17 + tilt * 0.9 - (6 if w == 5 else 0)), (x0 - 3, y0 + 17)], "cell", 0.52, -0.12, -0.16)
            for k in (5, 11):
                r.stroke([(x0 - k * 0.17, y0 + k), (x0 + w - k * 0.17, y0 + k + tilt * 0.9)], "steel", 4)
            r.dot("cell", 6, (x0 + 2, y0 + 3), (x0 + 3, y0 + 2))
    panel(5, 21, 2, 1.5)
    panel(52, 24, 2, 2.6, 1)
    r.stroke([(22, 31), (28, 31)], "steel", 5), r.stroke([(22, 32), (28, 32)], "steel", 2)
    r.stroke([(46, 32), (52, 33)], "steel", 5), r.stroke([(46, 33), (52, 34)], "steel", 2)
    flat(r, [(27, 22), (43, 21), (44, 46), (28, 47)], "foil", 0.62, -0.16, -0.10, 0.75)            # crumpled gold foil
    flat(r, [(43, 21), (49, 25), (49, 44), (44, 46)], "foil", 0.24, 0, -0.06, 0.4)
    r.lay(oval(r, 35, 33, 5, 5) < 1, "steel", 2), r.lay(oval(r, 35, 33, 3.4, 3.4) < 1, "glass", 3, shadow=0), r.dot("glass", 6, (33, 31), (34, 31), (33, 32))
    r.stroke([(36, 21), (34, 14)], "steel", 4), r.stroke([(37, 21), (35, 14)], "steel", 2)
    d = oval(r, 31, 10, 11, 5.4, -24)
    r.lay(d < 1, "white", t6(0.42 + 0.30 * (r.xx - 31) / 10 + 0.3 * (r.yy - 10) / 8 + 0.2 * d))
    r.stroke([(31, 10), (25, 2)], "steel", 2), r.lay(oval(r, 25, 2.6, 1.7, 1.7) < 1, "red", 4)
    r.stroke([(46, 22), (50, 12), (48, 8)], "steel", 3), r.dot("red", 5, (48, 7), (49, 7))
    return ground(r, 48)


def toolbox():
    r = Relief(50, 38)
    b = 36
    r.tube([(4, 12, 1), (3, 20, 1), (7, 27, 1), (4, 34, 1)], "white", lift=-0.1)                   # its torn tether
    r.tube([(17, 10, 1.3), (18, 5, 1.3), (33, 5, 1.3), (34, 10, 1.3)], "steel")
    flat(r, [(9, 10), (13, 7), (45, 7), (41, 10)], "red", 0.92)
    flat(r, [(41, 10), (45, 7), (45, 32), (41, 35)], "red", 0.26, 0, -0.1)
    flat(r, [(8, 10), (41, 10), (41, 35), (8, 35)], "red", 0.58, -0.06, -0.10, 0.12)
    r.stroke([(8, 18), (41, 18)], "red", 0), r.stroke([(8, 19), (41, 19)], "red", 5), r.stroke([(41, 18), (45, 15)], "red", 0)
    for x in (22,):
        flat(r, [(x, 15), (x + 6, 15), (x + 6, 22), (x, 22)], "steel", 0.74, 0, -0.3), r.dot("steel", 1, (x + 2, 19), (x + 3, 19))
    r.lay(oval(r, 34, 29, 4.2, 3.0) < 1, "red", np.where(r.yy < 27, 2, 5), line=False)             # a dent
    r.stroke([(11, 24), (18, 24)], "white", 4), r.stroke([(11, 26), (16, 26)], "white", 4), r.stroke([(11, 31), (15, 28), (18, 32)], "red", 1)
    r.tube([(24, 5, 1.6), (28, 5, 1.6)], "rubber")
    for x, y in ((11, 13), (12, 13), (13, 13), (35, 13)):
        r.dot("red", 6, (x, y))
    return ground(r, b)


def helmet():
    r = Relief(42, 40)
    r.tube([(12, 34, 4), (28, 34, 4)], "steel", lift=-0.05), r.tube([(11, 32, 2.2), (30, 32, 2.2)], "red")
    m = r.tube([(20, 18, 15.4)], "white")
    r.tube([(35, 16, 2.4), (35, 23, 2.8)], "steel")
    d = oval(r, 16, 19, 11.4, 10.4)
    r.lay(d < 1.13, "foil", t6(0.7 - (r.yy - 19) * 0.03), shadow=0)
    v = 0.34 + 0.18 * (r.yy - 19) / 10 + 0.1 * d
    r.lay(d < 0.96, "glass", t6(v), shadow=0)
    r.lay((np.abs(oval(r, 17, 20, 9, 8.4) - 0.92) < 0.10) & (r.xx < 13) & (r.yy < 19), "glass", 6, line=False, shadow=0)
    for x, y in ((21, 15), (18, 23), (24, 21), (14, 26), (22, 26)):                               # the stars still in it
        r.dot("white", 5, (x, y))
    r.stroke([(23, 11), (21, 14), (24, 17), (22, 20)], "glass", 6), r.stroke([(24, 17), (26, 18)], "glass", 5)
    return ground(r, 37)


def engine():
    r = Relief(46, 46)
    b = 44
    flat(r, [(16, 4), (30, 4), (30, 15), (16, 15)], "steel", 0.5, -0.3)
    for x in (13, 33):
        r.tube([(x, 6, 1.6), (x + (1 if x < 20 else -1), 12, 1.6), (x + (4 if x < 20 else -4), 18, 1.6)], "foil", lift=-0.05)
    r.lay(oval(r, 23, 4, 7.4, 2) < 1, "steel", 5)
    half = 4.5 + 14.5 * np.clip((r.yy - 15) / 26, 0, 1) ** 0.62
    m = (np.abs(r.xx - 23) < half) & (r.yy >= 15) & (r.yy < 41)
    u = (r.xx - 23) / half
    burn = np.clip((r.yy - 22) / 20, 0, 1) + (noise(r.xx / 3, r.yy / 3, 6) - 0.5) * 0.5
    r.lay(m, "steel", t6(0.62 - 0.42 * u - 0.2 * np.abs(u + 0.35) + 0.12 * (np.sin(u * 22) > 0.3)))
    r.swap(m & (burn > 0.75), "steel", "clay"), r.swap(m & (burn > 0.98), "steel", "rubber")
    for y in (20, 28, 36):
        ring = m & (np.abs(r.yy - y - 1.6 * np.sqrt(np.clip(1 - u * u, 0, 1))) < 0.8)
        r.tone[ring] = np.minimum(r.tone[ring] + 1, 6)
    r.lay(oval(r, 23, 41, 19, 3.2) < 1, "rubber", np.where(oval(r, 23, 41, 16.4, 2.2) < 1, 1, 4))
    return ground(r, b)


def car():
    r = Relief(76, 36)
    b = 34
    body = [(3, 24), (5, 19), (16, 16), (28, 14), (33, 14), (54, 14), (66, 15), (72, 18), (73, 26), (70, 29), (6, 29)]
    flat(r, [(30, 14), (55, 14), (52, 17), (33, 17)], "rubber", 0.2)
    r.tube([[(45, 14, 3.4)], [(45, 8, 3.8)]], "white")                                          # the one who drives has nobody inside
    r.lay(oval(r, 43, 8, 2.8, 2.2) < 1, "glass", np.where(r.yy < 8, 5, 2), shadow=0)
    r.tube([(43, 13, 1.4), (38, 14, 1.2)], "white")
    flat(r, [(29, 14), (36, 6), (38, 6), (33, 14)], "glass", 0.86)
    m = flat(r, body, "red", 0.56, 0, -0.42)
    r.stroke([(6, 20), (18, 17), (32, 16), (64, 17)], "red", 6), r.stroke([(7, 26), (70, 26)], "red", 1)
    r.stroke([(34, 17), (34, 26)], "red", 1), r.stroke([(53, 17), (52, 26)], "red", 1), r.dot("red", 1, (49, 20), (50, 20))
    r.lay(oval(r, 8, 21, 3, 1.6, -20) < 1, "foil", 5, shadow=0), r.lay(oval(r, 71, 20, 1.4, 1.6) < 1, "red", 6, shadow=0)
    for x in (17, 60):
        r.lay(oval(r, x, 28, 6.4, 6.4) < 1, "rubber", t6(0.45 - (r.yy - 28) * 0.04))
        r.lay(oval(r, x, 28, 3.6, 3.6) < 1, "steel", t6(0.7 - (r.yy - 28) * 0.08 - (r.xx - x) * 0.05), shadow=0)
        r.dot("steel", 1, (x, 28), (x + 2, 28), (x - 2, 28), (x, 26), (x, 30))
    for x, y in ((24, 20), (44, 22), (63, 20), (28, 24)):                                         # space has been at the paint
        r.dot("red", 2, (x, y), (x + 1, y)), r.dot("red", 5, (x + 1, y + 1))
    return ground(r, b)


def record():
    r = Relief(38, 38)
    d = np.hypot(r.xx - 18.5, r.yy - 18.5)
    a = np.arctan2(r.yy - 18.5, r.xx - 18.5)
    shine = np.abs(np.cos(a + 0.75)) ** 5
    r.lay(d < 17, "foil", t6(0.44 + 0.46 * shine + np.where(np.floor(d) % 3 == 0, -0.14, 0)))
    r.lay(d < 6.4, "foil", t6(0.72 - (r.yy - 18.5) * 0.03), shadow=0), r.lay(d < 1.4, "rubber", 1, shadow=0)
    for q in range(7):                                                                            # the map to somebody's house
        ang = q * 0.9 + 0.2
        r.dot("foil", 2, *[(18.5 + np.cos(ang) * s, 18.5 + np.sin(ang) * s) for s in (3, 4, 5)][:2 + q % 2])
    r.stroke([(29, 6), (26, 10), (28, 12)], "foil", 1), r.dot("foil", 6, (8, 8), (9, 7), (10, 6), (7, 9))
    return ground(r, 37)


def plant():
    r = Relief(36, 44)
    b = 42
    for pts in ([(18, 26), (12, 20), (5, 19)], [(18, 26), (24, 19), (31, 20)], [(18, 24), (13, 13), (7, 9)], [(18, 24), (22, 12), (29, 8)], [(18, 25), (18, 13), (17, 4)]):
        r.leaf(pts, 3.4, "green", vein=3.0)
    m = r.poly([(8, 28), (28, 28), (25, 41), (11, 41)])
    r.lay(m, "clay", t6(0.66 - (r.xx - 18) * 0.04 - (r.yy - 34) * 0.01))
    r.lay(r.poly([(6, 24), (30, 24), (30, 29), (6, 29)]), "clay", t6(0.78 - (r.xx - 18) * 0.035 - (r.yy - 26) * 0.05))
    r.dot("rubber", 0, (13, 33), (13, 34), (20, 33), (20, 34)), r.stroke([(15, 37), (18, 37)], "clay", 0)        # "oh no, not again"
    return ground(r, b)


def slab():
    r = Relief(28, 58)
    b = 56
    flat(r, [(5, 5), (8, 2), (23, 2), (20, 5)], "slab", 0.72), flat(r, [(20, 5), (23, 2), (23, 53), (20, 56)], "slab", 0.10)
    m = flat(r, [(5, 5), (20, 5), (20, 56), (5, 56)], "slab", 0.40, -0.12, -0.03)
    sheen = m & (np.abs(r.xx + r.yy * 0.5 - 24) < 2.4)
    r.tone[sheen] = 5
    r.stroke([(5, 6), (5, 55)], "slab", 5), r.stroke([(5, 5), (19, 5)], "slab", 6), r.stroke([(6, 4), (20, 4)], "slab", 4)
    return ground(r, b)


# ---- the sheet -------------------------------------------------------------------------------------------------------------------

def game(name):
    return np.array(Image.open(os.path.join(SPRITES, name + ".png")).convert("RGBA"))


ROWS = [
    ("Baby dinosaurs (which one hatches? it can be more than one)", [("A  big head, tiny arms", rex), ("B  long neck", sauropod), ("C  three horns", triceratops), ("D  downy raptor", raptor)]),
    ("The dinosaur egg", [("whole", lambda: egg(0)), ("cracking", lambda: egg(1)), ("somebody is in there", lambda: egg(2)), ("hello", lambda: egg(3))]),
    ("The leathery egg, and what jumps", [("shut", lambda: leathery(0)), ("something moves", lambda: leathery(1)), ("left inside", lambda: leathery(2)),
                                       ("the leap", lambda: crawler("leap")), ("missed", lambda: crawler("splat")), ("off it goes", lambda: crawler("run")), ("plushie A: mane", plush_fan), ("plushie B: in its egg", plush_egg)]),
    ("Space junk", [("1 satellite", satellite), ("2 lost toolbox", toolbox), ("3 helmet", helmet), ("4 engine", engine), ("5 red car", car)]),
    ("", [("6 gold record", record), ("7 potted plant", plant), ("8 black slab", slab)]),
]


def sheet(out, z=4):
    rows = [(title, [(label, fn()) for label, fn in items]) for title, items in ROWS]
    try:
        font, small = ImageFont.truetype("arialbd.ttf", 20), ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = small = ImageFont.load_default()
    gap = 18
    wide = max(sum(p.shape[1] * z + gap for _, p in items) for _, items in rows) + 24
    high = sum(max(p.shape[0] for _, p in items) * z + 62 for _, items in rows) + 330
    im = Image.new("RGBA", (wide, high), (88, 96, 114, 255))
    d = ImageDraw.Draw(im)
    y = 10
    for title, items in rows:
        d.text((14, y), title, font=font, fill=(255, 255, 255))
        y += 26 if title else 0
        tall = max(p.shape[0] for _, p in items) * z
        x = 14
        for label, p in items:
            i = Image.fromarray(np.ascontiguousarray(p), "RGBA").resize((p.shape[1] * z, p.shape[0] * z), 0)
            im.alpha_composite(i, (x, y + tall - i.height))
            d.text((x + 4, y + tall + 3), label, font=small, fill=(232, 236, 244))
            x += i.width + gap
        y += tall + 32
    x = 14                                                                                       # all of them beside her, as large as in the game
    d.text((14, y), "Size in the game", font=font, fill=(255, 255, 255))
    base = y + 220
    for p in [game("idle_00")] + [p for _, items in rows for label, p in items if label not in ("cracking", "somebody is in there", "something moves", "left inside")]:
        ys, xs = np.nonzero(p[..., 3])
        p = np.ascontiguousarray(p[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
        i = Image.fromarray(p, "RGBA").resize((p.shape[1] * 2, p.shape[0] * 2), 0)
        if x + i.width > wide - 10:
            x, base = 14, base + 130
        im.alpha_composite(i, (x, base - i.height))
        x += i.width + 16
    im.convert("RGB").save(os.path.join(out, "meteor_ideas.png"))
    return im.size


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    print(sheet(sys.argv[1]))
