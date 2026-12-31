"""The ponds she fishes in, one per water, at her own scale: 112 x 80 art pixels, the bottom row on the ground, a loop of
twelve frames (LOOP): a gust crosses each scene once a round, and everything that moves must come round again after twelve.
The water is the lower part; tall things stand on the FAR side (left, away from her), where the rod and line do not cross.
The float sits at about (67, 71): keep that spot open water. The trees, leaves and rocks come from lily_nature.py.
Usage: python -I lily_ponds.py <out_dir> [water ...]   -> ponds_sheet.png (her fishing at every one), ponds_close.png (enlarged, every
fourth frame), <water>.gif (moving, enlarged)
The game's pictures are written by lily_waters.py (fish_pond_<water>_00..11.png).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

from lily_nature import (LOOP, Bunch, bark, boulder, crag, crown, cut, fir, frond, gust, icicle, lathe, merge, rings, rnd,
                         strands, tuft, wind, wood)
from lily_relief import Relief, grown, noise, ramp

W, H = 112, 80
TAU = 2 * math.pi

ramp("w river", "0c3458", "15507e", "1e70a8", "2e92cc", "52b4e4", "90d8f6", "e4fbff")
ramp("w lake", "0a2444", "10386a", "184e8e", "2268b0", "3c8acc", "74b8e8", "d4f2ff")
ramp("w sea", "082a48", "0d4470", "125f94", "1c80b4", "36a4cc", "7cd0e4", "effdff")
ramp("w bog", "1a1e08", "2a300e", "3e4616", "565e20", "727a2e", "969c48", "c4c47c")
ramp("w oasis", "084450", "0e6672", "148c94", "28b2b4", "56d2cc", "98eee0", "ecfff8")
ramp("w lagoon", "06302c", "0c4a44", "14685c", "208876", "3caa8e", "78d0aa", "d4f8dc")
ramp("w gloom", "04121a", "08202c", "0e3240", "164858", "246476", "448a98", "90c4c8")
ramp("w abyss", "02040e", "060a20", "0a1434", "12204e", "1e3470", "3c5ca0", "88acd8")
ramp("w quick", "543408", "7c5218", "a07028", "c09040", "daae5c", "ecca80", "fae6b0")
ramp("w lava", "5c0c00", "a01c00", "d03c04", "f06a0c", "ff9c20", "ffd04c", "fff6b0")
ramp("w slime", "164408", "22680c", "329014", "4cb822", "78da3a", "b0f468", "ecffb8")
ramp("w tar", "050408", "0e0c14", "181520", "24202e", "3a3448", "64607c", "b8b4d0")
ramp("w void", "04020a", "0a0418", "14082c", "240f4c", "40207c", "7440b8", "c898f8")
ramp("w gold", "8c5c10", "c88c1c", "e4b034", "f6cc54", "ffe484", "fff4b8", "ffffff")
ramp("w crystal", "184c7c", "2874a8", "40a0d0", "68c4e8", "98e0f6", "c8f4fc", "ffffff")

ramp("lily pad", "0e3412", "1a5420", "2a7830", "44a03e", "6cc452", "a0e070", "d8f8a8")
ramp("lotus", "6c1c40", "a83c68", "d4648c", "f090ac", "fcb8c8", "ffdce4", "ffffff")
ramp("cattail", "1e0e06", "38200e", "563218", "784a26", "9a6838", "bc8c54", "dcb884")
ramp("whitewash", "4c4c68", "8484a0", "acacc4", "d0d0e0", "ecebf4", "faf9fc", "ffffff")
ramp("signal red", "4c0c10", "7c1418", "a01c1c", "c02c24", "d83c30", "ec5a44", "ff9478")
ramp("lamplight", "6c4a08", "a87810", "dca420", "f8cc3c", "ffe86c", "fff6a8", "ffffe8")
ramp("iron", "14161e", "262a36", "3c4252", "565e70", "768092", "9ca6b6", "ccd4de")
ramp("steel", "1c2230", "343e50", "505c70", "727e92", "98a4b4", "c0cad4", "ecf2f6")
ramp("coral", "5c1008", "942414", "c44024", "e8643c", "fc9058", "ffbc84", "ffe4c0")
ramp("shell", "5c2434", "94485c", "c47084", "e49aa4", "f6c0c0", "ffe0d8", "fffaf4")
ramp("agaric", "4c0808", "801010", "b01c18", "d83828", "f0604c", "ff9880", "ffd8c8")
ramp("stem", "4c3c2c", "8c7458", "b8a080", "d8c4a4", "f0e2c8", "fcf6e6", "ffffff")
ramp("pale cap", "3c4c50", "64807c", "8caca0", "b4ccb8", "d8e6cc", "f0f8e2", "ffffff")
ramp("ice blue", "285478", "3c7ca4", "5ea4c8", "88c8e4", "b4e4f4", "dcf6fc", "ffffff")
ramp("prism", "5c2470", "8c44a0", "b86cc8", "dc9ce4", "f2c4f4", "ffe4fc", "ffffff")
ramp("azure", "143c70", "2060a0", "3488c8", "58b0e4", "90d4f6", "c8f0fe", "ffffff")
ramp("brick", "1e1e1a", "34362e", "4e5244", "6a6e5c", "868a74", "a6aa90", "c8ccb0")
ramp("voidstone", "0e0620", "1e0e3c", "34205c", "503484", "7450ac", "a07cd4", "d4b8f8")
ramp("cloud", "a87c48", "d4ac70", "ecd09c", "f8e4c0", "fff2da", "fffaf0", "ffffff")
ramp("marble", "5c5870", "8c88a0", "b0acc4", "cecadc", "e6e2ee", "f6f4fa", "ffffff")
ramp("gilt", "5a3408", "8c5810", "bc8018", "e0a828", "f8d048", "ffec84", "fffcd8")
ramp("straw", "3c2408", "684418", "94682c", "bc9044", "dcb868", "f2d894", "fff2c4")
ramp("egg", "54442c", "8c7850", "b4a074", "d4c49c", "eee2c0", "fcf6e0", "ffffff")
ramp("coconut", "1a0c06", "341c0e", "502e18", "704626", "90623a", "b48858", "dcb88c")


# ---- time ----------------------------------------------------------------------------------------------------------------------

def swing(f, own=0.0, times=1):
    """-1..1 and back, `times` a round."""
    return math.sin(TAU * (times * f / LOOP + own))


def age(f, i=0):
    """How far along its life (0..1) the i-th of several things is that come, go and come again."""
    return (f + i * 5) % LOOP / LOOP


def bubble(r, x, y, q, mat, size=2.0, rise=2.0, tone=6, **kw):
    """Something coming up through the surface: it swells, then bursts into a widening ring."""
    if q < 0.68:
        k = q / 0.68
        rad, y = 0.7 + (size - 0.7) * k, y - rise * k
        r.tube([(x, y, rad)], mat, shadow=0, **kw)
        r.dot(mat, 6, (x - rad * 0.4, y - rad * 0.5))
    elif q < 0.95:
        ripple(r, x, y, size + 5 * (q - 0.6), mat, tone if q < 0.85 else tone - 1, 0 if q < 0.8 else 1)


def twinkle(r, x, y, q, mat):
    """A star that opens and closes once in its life."""
    if q < 0.15 or 0.42 < q < 0.55:
        r.dot(mat, 5, (x, y))
    elif q < 0.42:
        star(r, x, y, mat, big=0.22 < q < 0.36)


# ---- the bank every pond shares ----------------------------------------------------------------------------------------------

def around(r, cx, cy, a, b, rough, seed):
    """How far out a pixel is in an uneven ellipse (1 = its edge)."""
    x, y = (r.xx - cx) / a, (r.yy - cy) / b
    d = np.maximum(np.hypot(x, y), 1e-6)
    return d / (1 + rough * 2 * (noise(x / d * 2.3 + 5, y / d * 2.3 + 5, seed) - 0.5))


def grain(kind, r, seed):
    n = noise(r.xx / 2.0, r.yy / 1.5, seed) - 0.5
    if kind == "sand":                                              # wind ripples
        return 0.1 * n + 0.09 * np.sin(r.yy * 1.9 + 3 * noise(r.xx / 9.0, r.yy / 6.0, seed + 1))
    if kind == "mud":
        return 0.24 * (noise(r.xx / 4.5, r.yy / 2.4, seed) - 0.5) + 0.12 * n
    if kind == "smooth":
        return 0.1 * (noise(r.xx / 7.0, r.yy / 3.0, seed) - 0.5)
    return 0.3 * n


def wave(r, f, seed, long=8.0, high=1.35):
    """Ripples that move and come round again."""
    a = TAU * f / LOOP
    return noise(r.xx / long + 0.42 * math.cos(a) + 20, r.yy / high + 0.3 * math.sin(a) + 20, seed)


def pond(r, f, bank, water, kind="grass", seed=0, back=None, light=4.1, calm=1.0, wall=2, rough=0.06, glints=True, lip=None, deepen=1.5):
    """Bank, the drop at the far side, and the water with ripples, depth and the reflection of what stands behind it (`back`,
    painted on r afterwards). Returns the water's mask."""
    shade = None
    if back:
        other = Relief(W, H)
        back(other)
        shade = other.mat > 0
    out = around(r, 55.5, 66.3, 54, 12.4, rough * 0.5, seed)
    ground = (out < 1) | (around(r, 32, 61, 27, 9.5, 0.1, seed + 1) < 1)
    ground &= r.yy <= 78
    hole = around(r, 55.5, 65.6, 47.5, 9.4, rough, seed + 2)
    near = np.clip((r.yy - 66) / 12, -1, 1)
    v = 0.62 - 0.12 * near + grain(kind, r, seed) - 0.3 * np.clip((out - 0.93) / 0.07, 0, 1) * (near > 0)
    v = v + 0.16 * ((hole > 1) & (hole < 1.07) & (near > 0))        # the near lip catches the light
    r.lay(ground, bank, cut(v))
    pit = hole < 1
    low = pit.copy()
    for _ in range(wall):
        low[1:] &= low[:-1].copy()
        low[0] = False
    r.lay(pit, lip or bank, cut(0.2 + 0.2 * (noise(r.xx / 2.5, r.yy, seed) - 0.5)), line=False, inner=None, shadow=0)
    k = (r.yy - 58) / 17
    n = wave(r, f, seed + 3)
    tone = light - deepen * k + calm * ((n > 0.64) * 1.0 + (n > 0.8) * 1.0 - (n < 0.26) * 1.0)
    if shade is not None:                                            # what stands on the bank, upside down
        wob = np.round(1.6 * (wave(r, f, seed + 9, 5.0, 1.0) - 0.5) * 2).astype(int)
        src_y = np.clip(58 - (r.yy - 58) * 3.0, 0, H - 1).astype(int)
        src_x = np.clip(r.xx + wob, 0, W - 1).astype(int)
        tone = tone - 1.2 * shade[src_y, src_x]
    top = low & ~np.roll(low, 1, 0)
    tone = np.where(top, tone - 1, tone)                             # in the shade of the bank
    r.lay(low, water, np.floor(tone).astype(int), line=False, inner=None, shadow=0)
    edge = low & ~np.roll(low, -1, 0) & (r.xx % 7 > 1.5)
    r.mat[edge], r.tone[edge] = r.id(water), 5
    if glints:
        for i, (x, y, w) in enumerate(((30, 64, 7), (50, 69, 9), (76, 63, 8), (40, 73, 6), (88, 69, 6))):
            w = int(round(w * (0.5 + 0.55 * swing(f, i * 0.37))))
            if w > 0:
                glint(r, int(round(x + 4 + 1.5 * swing(f, i * 0.37 + 0.2) - w / 2)), y, w, water, low)
    return low


def glint(r, x, y, w, mat, mask=None, tone=6):
    for k in range(int(w)):
        if mask is None or mask[int(y), int(x) + k]:
            r.dot(mat, tone, (x + k, y))
    if w > 5:
        r.dot(mat, tone - 1, *[(x + k, y + 1) for k in range(2, int(w) - 2)])


def ripple(r, x, y, a, mat, tone=5, broken=0):
    """A flat ring on the water."""
    n = int(a * 5)
    for i in range(n):
        t = TAU * i / n
        if broken and (i // 3 + broken) % 3 == 0:
            continue
        r.dot(mat, tone if math.sin(t) < 0.4 else tone - 1, (x + a * math.cos(t), y + a * 0.32 * math.sin(t)))


def close(r):
    """Level at the ground, with its line under it."""
    r.ground(78)
    r.mat[79], r.tone[79] = r.mat[78], 0


def star(r, x, y, mat, big=True):
    r.dot(mat, 6, (x, y))
    r.dot(mat, 5, (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
    if big:
        r.dot(mat, 4, (x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2))


def stones(r, mat, rows, seed=0, moss=None):
    for i, (x, y, w, h) in enumerate(rows):
        boulder(r, x, y, w, h, mat, seed + i * 3, moss=moss)


def meadow(r, f, mat, spots, seed=0, high=5, n=3):
    for i, (x, y) in enumerate(spots):
        tuft(r, x, y, n + i % 2, high + (i * 7 % 3) - 1, mat, f, seed + i)


def flower(r, x, y, mat, heart="lamplight"):
    r.dot(mat, 5, (x - 1, y), (x, y - 1))
    r.dot(mat, 4, (x + 1, y), (x, y + 1))
    r.dot(heart, 4, (x, y))


def glow(out, x, y, rad, colour, strength):
    """Soft light behind and over the finished picture, stepped so that it stays pixel art."""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - x, (yy - y)) / rad
    a = np.where(d < 0.45, 1.0, np.where(d < 0.72, 0.6, np.where(d < 1, 0.3, 0))) * strength
    lay_light(out, a, colour)


def lay_light(out, a, colour):
    c = np.array(colour, float)
    solid = out[..., 3] > 0
    m = solid & (a > 0)
    out[m, :3] = (out[m, :3] * (1 - a[m, None] * 0.55) + c * a[m, None] * 0.55).astype(np.uint8)
    m = ~solid & (a > 0)
    out[m, :3] = c.astype(np.uint8)
    out[m, 3] = (a[m] * 150).astype(np.uint8)


# ---- one per water -----------------------------------------------------------------------------------------------------------

def river(r, f):
    def willow(r):
        wood(r, [(13, 58, 1.4), (17, 54, 2)], seed=2)
        wood(r, [(26, 58, 1.2), (21, 54, 2)], seed=3)
        strands(r, [(5 + i * 4.2, 15 + abs(i - 5) * 1.3, 26 + (i * 5) % 9, 0) for i in range(12)], "p willow", f, 2, 1)
        wood(r, [(19, 58, 4.2), (17, 50, 3.4), (18, 40, 3), (23, 30, 2.8), (25, 20, 2)], seed=1)
        wood(r, [(18.5, 40, 2.2), (13, 31, 1.7), (9, 20, 1.2)], seed=4)
        wood(r, [(23, 31, 2), (32, 24, 1.6), (39, 18, 1.1)], seed=5)
        crown(r, [(10, 18, 7), (42, 18, 7), (18, 14, 8), (35, 13, 8), (26, 11, 9), (14, 12, 6), (38, 10, 6), (22, 7, 6), (31, 7, 6)], "p willow", 3, f=f)
        strands(r, [(2 + i * 5.4, 17 + abs(i - 4.4) * 0.8, 20 + (i * 7) % 13, (i - 4.5) * 0.04) for i in range(10)], "p willow", f, 3, 2)
        strands(r, [(5 + i * 7, 11 + abs(i - 3) * 1.6, 15 + (i * 5) % 11, (i - 3) * 0.06) for i in range(7)], "p willow", f, 5, 3)
    low = pond(r, f, "p grass", "w river", "grass", 1, willow, light=4.3, calm=1.2, lip="p mud")
    for i in range(10):                                              # the current: long threads bending round the stones
        x = int((i // 2 * 23 + i % 2 * 39 + f * 39 / LOOP) % 78 + 16)   # (two to a row: one takes the other's place)
        y = 61 + i // 2 * 5 % 13
        for k in range(9):
            if low[y, min(W - 1, x + k)]:
                r.dot("w river", 6 if 2 < k < 7 else 5, (x + k, y - (1 if 3 < k < 6 else 0)))
    willow(r)
    for x, y, w, h, s in ((44, 66, 13, 8, 3), (84, 69, 12, 7, 8)):
        boulder(r, x, y, w, h, "p cobble", s, moss="p moss")
        for k in range(-w // 2 - 2, w // 2 + 3):                     # foam where the water meets it
            if (k + f // 3) % 4:
                r.dot("w river", 6, (x + k, y + 1 + (abs(k) < w // 2 - 2)))
    stones(r, "p cobble", ((5, 71, 9, 6), (12, 75, 7, 4), (103, 72, 10, 7), (95, 77, 7, 4)), 20)
    meadow(r, f, "p grass", ((31, 57), (40, 56), (57, 56), (100, 63), (106, 66), (26, 77), (46, 79), (74, 79)), 3)
    for x, y in ((35, 77), (54, 78), (8, 64), (66, 78)):
        flower(r, x, y, "whitewash")


def pad(r, x, y, a, way=1, mat="lily pad"):
    """A lily pad: a flat round leaf with a slit, ribs from its middle and a lit rim, its shadow on the water."""
    dx, dy = r.xx - x, (r.yy - y - 0.2) / 0.46
    d = np.hypot(dx, dy) / a
    ang = np.arctan2(dy, dx * way)
    m = (d < 1) & ~((np.abs(ang + 0.35) < 0.24) & (d > 0.15))
    s = np.roll(np.roll(m, 1, 0), 1, 1) & ~m & (r.tone > 1)
    r.tone[s] -= 1
    v = 0.56 - 0.12 * dy / a + 0.2 * (d > 0.8) * (dy < 0) - 0.14 * (np.abs(np.sin(ang * 3.5)) < 0.2) * (d > 0.2)
    r.lay(m, mat, cut(v), shadow=0, inner=0 if a > 5 else None)


def stamp(r, rows, x, y, mat, eye=None):
    """A small thing drawn by hand, one digit = one tone; (x, y) = the middle of its bottom row. 'o' is an eye."""
    tone = np.zeros((H, W), int)
    left, top = int(x - len(rows[0]) // 2), int(y - len(rows) + 1)
    eyes = []
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                tone[top + j, left + i] = 5 if c == "o" else int(c)
                if c == "o":
                    eyes.append((left + i, top + j))
    r.lay(tone > 0, mat, tone, inner=1)
    if eyes:
        r.dot(eye or mat, 0, *eyes)


LOTUS = ("......6......",
         "...5.565.4...",
         ".5.556665443.",
         "5545536355434",
         ".45543634433.",
         "..344333332..")
BUD = ("....6....",
       "..5.65.4.",
       "5.555644.",
       "454563443",
       ".3443332.")
FROG = ("..55......",
        ".5o44.....",
        "5555443...",
        "4333445443",
        ".666444554",
        "..63.4.443",
        ".55..33.33")


def cattail(r, x, base, high, f, seed, head=True, lean=0):
    sway = 1.1 * wind(f, x, base - high, seed)
    pts = [(x, base, 0.8), (x + lean * 0.4, base - high * 0.5, 0.7), (x + lean + sway, base - high, 0.55)]
    r.tube(pts, "p willow", shadow=0)
    if head:
        tx, ty = x + lean + sway, base - high
        r.tube([(tx - lean * 0.12, ty + 11, 1.5), (tx, ty + 7, 2.1), (tx, ty + 3.5, 1.7)], "cattail", lambda t, u, a, b: 0.14 * (noise(u * 4, t, 1) - 0.5), shadow=0)
        r.stroke([(tx, ty - 1), (tx, ty + 1)], "cattail", 4)


def blade(r, x, base, high, lean, f, seed, tone=0.0, mat="p willow"):
    """One long reed leaf, bending over at its end."""
    sway = 1.2 * wind(f, x + lean, base - high, seed)
    r.leaf([(x, base), (x + lean * 0.25, base - high * 0.55), (x + lean * 0.7 + sway, base - high * 0.95), (x + lean * 1.25 + sway, base - high * (0.86 if abs(lean) > 7 else 1.06))],
           1.25, mat, vein=99, lift=tone, peak=0.25, shadow=0)


def lake(r, f):
    def rushes(r):
        for i, (x, h, l) in enumerate(((3, 38, -3), (10, 48, -6), (17, 52, 3), (24, 44, 8), (30, 32, 11), (7, 28, -7), (21, 36, 12))):
            blade(r, x, 58, h, l, f, i, -0.1)
        for i, (x, h, head, l) in enumerate(((8, 46, 1, -2), (15, 57, 1, 1), (22, 50, 1, 3), (28, 38, 1, 5), (12, 34, 1, -4))):
            cattail(r, x, 59, h, f, i, head, l)
        for i, (x, h, l) in enumerate(((5, 24, -4), (13, 30, 4), (19, 22, -3), (26, 26, 6), (32, 18, 7), (10, 17, -5))):
            blade(r, x, 60, h, l, f, i + 9, 0.12)
    pond(r, f, "p grass", "w lake", "grass", 4, rushes, light=4.0, calm=0.9, lip="p mud")
    rushes(r)
    # a little jetty of old planks at her side
    for x, top, base in ((90, 54, 68), (101, 55, 66)):
        r.tube([(x, base, 1.6), (x, top, 1.5)], "p dead", bark(x))
        ripple(r, x, base + 1, 3.4 + 0.6 * swing(f, x * 0.1), "w lake", 6, f // 2 + 1)
    for i in range(4):
        y = 58 + i * 2
        m = r.poly([(87 - i, y), (108 + i % 2, y - 1), (108 + i % 2, y + 1), (87 - i, y + 2)])
        r.lay(m, "p dead", cut(0.62 - i * 0.05 + 0.3 * (noise(r.xx / 5.0, r.yy, i) - 0.5)), inner=1)
    r.dot("p dead", 1, (90, 61), (101, 60), (91, 65), (102, 64))
    q = age(f, 1)                                                    # something nibbles under the pads
    if q < 0.7:
        ripple(r, 62, 63, 1.5 + 7 * q, "w lake", 6 if q < 0.4 else 5, 0 if q < 0.35 else 1)
    for x, y, a, way in ((46, 61, 5, 1), (28, 67, 8, -1), (42, 72, 7, 1), (80, 73, 5, -1), (55, 66, 4, 1), (33, 73, 4, 1)):
        pad(r, x + (swing(f, x * 0.013) > 0.4), y, a, way)          # they drift on their stalks
    stamp(r, LOTUS, 28 + (swing(f, 28 * 0.013) > 0.4), 67, "lotus")
    stamp(r, BUD, 45 + (swing(f, 42 * 0.013) > 0.4), 72, "lotus")
    # a dragonfly over the pads
    x, y = 47 + 2.4 * swing(f), 44 - 1.6 * swing(f, 0.1, 2)
    r.tube([(x, y, 0.7), (x + 6, y + 1, 0.5)], "azure", shadow=0)
    for dx, dy in (((-1, -4), (3, -5)) if f % 2 else ((-3, -2), (4, -3))):
        r.stroke([(x + 1, y - 1), (x + 1 + dx, y + dy)], "whitewash", 5)
    stones(r, "p cobble", ((6, 72, 10, 6), (15, 76, 8, 4), (105, 74, 9, 6)), 30, moss="p moss")
    meadow(r, f, "p grass", ((36, 57), (62, 56), (72, 57), (30, 78), (52, 79), (88, 78)), 9)


def ocean(r, f):
    def light(r):
        m = r.poly([(0, 60), (2, 52), (6, 50), (8, 44), (14, 42), (26, 42), (30, 47), (35, 50), (38, 60)])
        crag(r, m, "p stone", 4, 7, 1.1)
        lathe(r, 19, [(17, 4.2), (44, 6.6)], "whitewash", lambda t, u, a, b: 0.08 * (noise(u * 3, t / 3, 2) - 0.5))
        for y0, y1 in ((21, 27), (34, 40)):
            band = (r.yy + np.round(((r.xx - 19) / 6) ** 2 * -1.2) >= y0) & (r.yy + np.round(((r.xx - 19) / 6) ** 2 * -1.2) < y1)
            r.swap(band, "whitewash", "signal red")
        r.lay(r.poly([(17, 44), (17, 40), (18, 39), (20, 39), (21, 40), (21, 44)]), "p bark", cut(0.35 + 0 * r.xx), inner=0, shadow=0)
        r.dot("w lake", 1, (18, 30), (19, 30), (18, 31), (19, 31), (18, 32), (19, 32))
        r.dot("w lake", 5, (18, 30))
        lathe(r, 19, [(8, 3.2), (15, 3.2)], "lamplight", lift=0.02 + 0.2 * swing(f, 0.25))
        for x in (16, 19, 22):
            r.stroke([(x, 8), (x, 14)], "iron", 2)
        lathe(r, 19, [(14.6, 5.8), (17, 5.0)], "iron", lift=0.1)
        for x in range(13, 26, 3):
            r.stroke([(x, 11), (x, 14)], "iron", 3)
        r.stroke([(13, 11), (25, 11)], "iron", 5)
        lathe(r, 19, [(1, 0.7), (3, 1.0), (4, 2.6), (8, 5.0)], "signal red")
    def tide(r):
        light(r)
    low = pond(r, f, "p sand", "w sea", "sand", 7, tide, light=3.9, calm=1.0, glints=False)
    light(r)
    for i, (x, y, w) in enumerate(((44, 62, 13), (70, 60, 12), (28, 68, 14), (52, 67, 12), (82, 66, 14), (38, 73, 12), (74, 73, 11))):   # small waves with a crest
        x = int(round(x + 2.4 * swing(f, i * 0.29)))
        tall = 1.7 + 1.1 * swing(f, i * 0.29 + 0.2)                  # each swells as it runs up
        for k in range(w):
            u = k / (w - 1)
            y0 = y - math.sin(math.pi * u) ** 0.8 * tall
            r.dot("w sea", 6, (x + k, y0)) if 0.12 < u < 0.9 else None
            r.dot("w sea", 5, (x + k, y0 + 1))
            if 0.25 < u < 0.75:
                r.dot("w sea", 2, (x + k, y0 + 2))
    for k in range(-4, 24):                                          # surf at the foot of the rock
        y = 59 + 1.2 * math.sin(k * 0.8 + TAU * f / LOOP)
        r.dot("w sea", 6, (14 + k, y), (14 + k, y + 1 if (k + f // 2) % 3 else y))
    foam = low & ~np.roll(low, -2, 0) & (noise(r.xx / 3.0 + 1.1 * swing(f), r.yy * 0 + 3 + 0.8 * swing(f, 0.25), 5) > 0.35)
    r.mat[foam], r.tone[foam] = r.id("w sea"), 6
    # a scallop, a starfish, shingle
    cx, cy = 20, 78
    fan = np.arctan2(r.xx - cx, cy - r.yy)
    far = np.hypot(r.xx - cx, r.yy - cy)
    rib = np.cos(fan * 7.6)
    r.lay((np.abs(fan) < 1.25) & (far < 8.6 + 0.7 * rib) & (r.yy <= cy), "shell", cut(0.52 + 0.2 * rib - 0.16 * fan + 0.03 * (far - 5) - 0.12 * (np.abs(far - 6) < 0.6)))
    r.lay((np.abs(r.xx - cx) < 3) & (np.abs(r.yy - cy) < 1), "shell", 3, inner=1)
    arms = [[(93, 75, 1.9), (93 + 3.6 * math.cos(a), 75 + 2.2 * math.sin(a), 1.4), (93 + 7.4 * math.cos(a), 75 + 3.9 * math.sin(a), 0.7)] for a in np.radians([-95, -25, 40, 140, 200])]
    r.tube(arms, "coral", lambda t, u, a, b: 0.26 * (np.abs(u) < 0.3) * (t % 2 < 1))
    stones(r, "p stone", ((6, 73, 10, 6), (104, 70, 8, 5), (108, 73, 6, 4)), 41)
    r.dot("p sand", 2, (32, 77), (40, 78), (60, 78), (76, 77), (84, 78), (102, 65), (62, 57), (78, 57))
    r.dot("p sand", 6, (33, 77), (55, 77), (70, 78), (86, 58))
    # a gull, far out: two strokes of its wings, a glide
    t = 2.6 * math.sin(TAU * f / 4) if f < 8 else -0.8
    x, y = 62 + 2 * swing(f), 17 + 1.2 * swing(f, 0.3) - 0.3 * t
    g = [(x - 6, y + 0.4 - t), (x - 3, y - 2 - t * 0.3), (x, y), (x + 3, y - 2 - t * 0.3), (x + 6, y + 0.4 - t)]
    b = Bunch(r)
    b.stroke(g, 6)
    b.stroke([(x - 1, y + 1), (x + 1, y + 1)], 4)
    b.lay("whitewash")
    def after(out):
        glow(out, 19, 11, 14, (255, 236, 150), max(0.0, 0.26 + 0.24 * swing(f, 0.25)))
    return after


def beard(r, x, y, n, f, seed, wide=3):
    """Hanging moss: many threads of unequal length from one bough, thinning out."""
    b, g = Bunch(r), rnd(seed)
    for i in range(-wide - 1, wide + 2):
        q = abs(i) / (wide + 1.5)
        long = n * (1 - 0.6 * q) * g.uniform(0.45, 1.1)
        sway = 1.1 * wind(f, x, y, seed + i * 0.2)
        x0 = x + i * 0.85
        b.stroke([(x0, y - g.uniform(0, 1.4)), (x0 + 0.3, y + long * 0.5), (x0 - i * 0.2 + sway, y + long)], g.randint(2, 6) if i % 2 else 4)
        if i % 3 == 0:
            b.dot(x0 + 1, y + long * 0.6, 5)
    b.lay("p beard", inner=1)


def swamp(r, f):
    a, c = 0.6 * wind(f, 6), 0.7 * wind(f, 44)                       # the thin ends of the boughs stir
    def tree(r):
        wood(r, [(17, 27, 2.0), (10, 23, 1.7), (6, 16 + a * 0.4, 1.2), (3, 14 + a, 0.7)], "p dead", 3)
        wood(r, [(8, 20, 1.2), (9 + a * 0.4, 13, 0.9), (7 + a, 8, 0.6)], "p dead", 4)
        wood(r, [(22, 24, 2.2), (31, 20, 1.8), (39, 22 + c * 0.3, 1.3), (46, 18 + c, 0.7)], "p dead", 5)
        wood(r, [(33, 20, 1.3), (37 + c * 0.4, 13, 0.9), (43 + c, 9, 0.6)], "p dead", 6)
        wood(r, [(20.5, 58, 4.2), (20, 47, 3.7), (18, 36, 3.2), (21, 25, 2.8), (18, 14, 1.8), (21, 6, 1.0), (19, 2, 0.6)], "p dead", 8)
        for pts in ([(8, 59, 0.9), (13, 53, 2), (18, 44, 2.6)], [(33, 59, 0.9), (27, 53, 2), (22, 44, 2.6)], [(16, 60, 1.1), (18, 53, 2.2), (19, 44, 2.6)], [(25, 60, 1.1), (23, 54, 2.2), (21, 44, 2.6)]):
            wood(r, pts, "p dead", 7)
        wood(r, [(19, 13, 1.2), (26, 9, 0.9), (28, 4, 0.6)], "p dead", 9)
        m = around(r, 19, 40, 2.3, 3.2, 0.1, 3) < 1
        r.lay(m, "p dead", 1, line=False, inner=None, shadow=0)
        r.dot("p dead", 5, (17, 43), (18, 44), (19, 44), (20, 44), (21, 43))
        if f not in (8, 9):
            r.dot("lamplight", 5, (18, 40), (20, 40))                # somebody lives there
        for i, (x, y, n, w) in enumerate(((5, 17, 17, 1), (12, 24, 13, 1), (28, 22, 21, 2), (37, 23, 15, 1), (44, 20, 10, 1), (39, 12, 7, 1), (24, 10, 8, 1))):
            beard(r, x, y, n, f, i, w)
    low = pond(r, f, "p mud", "w bog", "mud", 11, tree, light=3.5, calm=0.8, glints=False)
    weed = low & (noise(r.xx / 5.0 + 0.25 * swing(f), r.yy / 1.8, 21) > 0.62)            # duckweed in rafts
    r.lay(weed, "p moss", cut(0.55 + 0.6 * (noise(r.xx / 1.4, r.yy / 1.1, 3) - 0.5)), line=False, inner=None, shadow=0)
    tree(r)
    for i, (x, y) in enumerate(((50, 63), (84, 71), (40, 72))):      # gas coming up
        bubble(r, x, y, age(f, i), "w bog", 2.6, 1.4, lift=0.2)
    # a half-sunk log with a frog on it
    wood(r, [(74, 65, 2.3), (84, 63, 2.6), (95, 61, 2.3)], "p dead", 12)
    r.tube([(95, 61, 2.2)], "p bone", lambda t, u, a, b: 0.3 * np.sin(np.hypot(a - 95, b - 61) * 3) - 0.2, shadow=0)
    frog = list(FROG)                                                # it breathes, and blinks
    if f in (5, 6):
        frog[1] = frog[1].replace("o", "3")
    if swing(f, 0.1, 2) > 0:
        frog[4], frog[5] = "6666444554", ".663.4.443"
    stamp(r, frog, 83, 61, "p willow")
    ripple(r, 85, 67, 11 + 0.7 * swing(f), "w bog", 5, f // 2 + 1)
    for x, y, h, w in ((101, 65, 8, 4.2), (107, 68, 5, 3.2), (97, 70, 4, 2.6)):      # toadstools
        lathe(r, x, [(y - h, 1), (y, 1.5)], "stem")
        lathe(r, x, [(y - h - w * 0.95, 0.8), (y - h - w * 0.55, w * 0.72), (y - h, w), (y - h + 1, w * 0.8)], "agaric")
        r.dot("stem", 6, (x - 1, y - h - 2), (x + 2, y - h - 1), (x - w + 1.4, y - h))
    for i, (x, h, l) in enumerate(((3, 22, -3), (6, 16, 3), (1, 13, -2))):
        blade(r, x + 1, 72, h, l, f, i, 0, "p beard")
    meadow(r, f, "p beard", ((40, 57), (66, 57), (24, 78), (50, 79), (90, 78)), 5, 5)


def palm_tree(r, f, base, bend, top, k, seed):
    (bx, by), (tx, ty) = base, top
    r.tube([(bx - 2, by, 2.6 * k), (bx, by - 3, 2.9 * k), (bend[0], bend[1], 2.1 * k), (tx, ty, 1.7 * k)], "p bark", rings(3.4, 0.2))
    leaves = ((-18, 17, 9, 3), (18, 16, 10, 2), (-7, 20, 6, 2), (8, 20, 7, 2), (-24, 5, 10, 4), (25, 6, 11, 3), (-20, -7, 6, 4), (19, -9, 6, 4), (-4, -13, 2, 4), (8, -12, 3, 5))
    if k < 0.8:                                                      # a young one has fewer
        leaves = [q for i, q in enumerate(leaves) if i not in (2, 8)]
    for dx, dy, sag, tone in leaves:
        a = 1.5 * k * wind(f, tx + dx * 1.6, ty, dy * 0.1 + seed)     # leaf after leaf, as the gust gets to it
        frond(r, (tx, ty), (tx + dx * k + a, ty + dy * k - 0.7 * a * (1 if dx > 0 else -1)), sag * k, "p palm", tone, 7.5 * k)
    for dx, dy in ((-2.4, 2.4), (2.6, 2.6), (0, 3.6)):
        r.tube([(tx + dx * k, ty + dy * k, 2.0 * k)], "coconut", shadow=0)


def oasis(r, f):
    def palms(r):
        palm_tree(r, f, (36, 58), (41, 46), (43, 36), 0.62, 2)
        palm_tree(r, f, (13, 59), (16, 36), (26, 16), 1.0, 1)
    pond(r, f, "p sand", "w oasis", "sand", 14, palms, light=4.4, calm=1.0, lip="p sand")
    palms(r)
    stones(r, "p sand", ((29, 60, 9, 5), (5, 71, 10, 7), (12, 75, 7, 4), (102, 73, 12, 7), (93, 77, 7, 4)), 50)
    meadow(r, f, "p palm", ((8, 60), (21, 60), (47, 57), (97, 63), (105, 66), (60, 57)), 7, 8, 5)
    meadow(r, f, "p palm", ((24, 78), (82, 79)), 17, 5)
    for x, y in ((46, 52), (98, 57), (104, 60)):
        flower(r, x, y, "coral")
    for i, (x, y) in enumerate(((40, 66), (54, 62), (76, 73), (48, 71))):
        twinkle(r, x, y, age(f, i), "w oasis")


def cave(r, f):
    def arch(r):
        m = r.poly([(0, 62), (0, 14), (4, 6), (12, 1), (26, 0), (42, 3), (54, 9), (56, 14), (50, 19), (44, 15), (36, 14), (27, 14), (20, 18), (16, 26), (15, 36), (17, 46), (22, 54), (24, 62)])
        crag(r, m, "p stone", 9, 8, 1.3)
        for x, y, h, w, s in ((47, 16, 9, 2.0, 1), (40, 14, 17, 2.8, 2), (33, 13, 10, 2.1, 3), (27, 14, 14, 2.6, 4), (22, 17, 7, 1.8, 5)):
            icicle(r, x, y, h, w, "p stone", s)
        tops = np.where(m.any(0), m.argmax(0), 999)
        fur = m & (r.yy - tops[None, :] < 2 + 5 * noise(r.xx / 3.0, r.yy * 0, 4))
        r.lay(fur, "p moss", cut(0.62 + 0.7 * (noise(r.xx / 1.7, r.yy / 1.4, 8) - 0.5)), inner=1)
        b = Bunch(r)
        for i, (x, y, n) in enumerate(((3, 12, 16), (6, 11, 9), (12, 7, 12), (30, 6, 6), (45, 9, 12), (51, 12, 15), (53, 13, 8), (18, 22, 8))):
            for s in range(n):
                px = x + math.sin(s * 0.5 + i) * 0.6 + 1.1 * wind(f, x, y, i) * max(0, s / n - 0.35)
                b.dot(px, y + s, 5 - s // 6)
                if s % 3 == 1:
                    b.dot(px + (1 if s % 2 else -1), y + s, 4)
        b.lay("p moss", inner=1)
        for x, y, h, w, s in ((24, 38, 21, 3.6, 6), (33, 47, 12, 2.8, 7), (17, 49, 10, 2.6, 8)):
            icicle(r, x, y, h, w, "p stone", s, up=True)
    low = pond(r, f, "p stone", "w gloom", "rock", 17, arch, light=3.6, calm=0.9)
    arch(r)
    stones(r, "p stone", ((6, 70, 12, 8), (14, 75, 10, 6), (26, 78, 9, 5), (52, 79, 10, 4), (94, 77, 11, 6), (105, 72, 11, 8), (104, 63, 9, 6)), 60, moss="p moss")
    icicle(r, 99, 47, 17, 3.0, "p stone", 9, up=True)
    for x, y, h, w in ((42, 58, 9, 4), (48, 59, 5, 3), (93, 65, 6, 3.2), (88, 62, 4, 2.2), (9, 65, 6, 3.2)):   # mushrooms that glow a little
        lathe(r, x, [(y - h, 0.8), (y, 1.3)], "stem", lift=-0.05)
        lathe(r, x, [(y - h - w * 0.9, 0.7), (y - h - w * 0.5, w * 0.75), (y - h, w)], "pale cap", lift=0.08)
        r.dot("pale cap", 6, (x - 1, y - h - 2))
    for i, (x, start) in enumerate(((40, 32), (74, 36))):            # drops off the ceiling
        q = age(f, i)
        if q < 0.5:                                                  # it hangs, then falls faster and faster
            y = start + (62 - start) * (q / 0.5) ** 2
            r.dot("w gloom", 6, (x, y), *([(x, y - 1)] if q > 0.15 else []), *([(x, y - 2)] if q > 0.35 else []))
        else:
            if q < 0.65:
                r.dot("w gloom", 6, (x - 2, 61), (x + 2, 60), (x, 62))
            for a in (q - 0.46, q - 0.66):
                if a > 0:
                    ripple(r, x, 64, 1 + 13 * a, "w gloom", 6 if q < 0.8 else 5, 0 if q < 0.75 else 1)
    def after(out):
        for x, y in ((42, 47), (93, 57), (9, 57)):
            glow(out, x, y, 9, (190, 240, 200), 0.32 + 0.1 * swing(f, x * 0.07))
    return after


def deepwater(r, f):
    sway = 1.7 * swing(f)
    flame = 0.5 * swing(f, 0.2, 2) + 0.5 * swing(f, 0.4, 3)
    def post(r):
        wood(r, [(12, 60, 2.8), (13, 40, 2.4), (11, 22, 2.2), (12, 10, 2.0)], "p dead", 2)
        wood(r, [(12, 24, 1.1), (18, 17, 1.0), (24, 14, 0.9)], "p dead", 4)
        wood(r, [(8, 15, 1.6), (18, 13, 1.7), (32, 12, 1.2)], "p dead", 3)
        for y in (13, 15, 17):                                       # rope round the joint
            r.stroke([(9, y + 1), (15, y - 1)], "straw", 5 if y == 13 else 4)
        for i in range(4):
            r.dot("iron", 5 if i % 2 else 3, (29 + sway * i * 0.25, 14 + i * 2), (29 + sway * i * 0.25, 15 + i * 2))
        x = 29 + round(sway)
        lathe(r, x, [(21, 0.9), (22, 1.6), (25, 5.2), (26, 5.2)], "iron", lift=0.08)
        lathe(r, x, [(26, 3.6), (36, 3.6)], "lamplight", lambda t, u, a, b: 0.3 * np.exp(-((t - 6) / 3) ** 2) + 0.05, lift=0.02 + 0.08 * flame)
        for k in (-4, 0, 4):
            r.stroke([(x + k, 26), (x + k, 36)], "iron", 2)
        lathe(r, x, [(36, 4.6), (38, 5.2), (39, 3.4)], "iron")
    low = pond(r, f, "iron", "w abyss", "rock", 21, post, light=3.6, calm=0.5, glints=False, rough=0.08)
    for a, down in ((0.86, 1), (0.62, 1), (0.36, 1)):                # it goes down in steps
        m = low & (around(r, 58, 67, 47.5 * a, 9.0 * a, 0.09, 31) < 1)
        r.tone[m] = np.maximum(r.tone[m] - down, 1)
        rim = m & grown(~m) & (r.yy > 67)
        r.tone[rim] = np.minimum(r.tone[rim] + 1, 5)
    m = low & (around(r, 58, 67, 14, 2.6, 0.1, 5) < 1)
    r.tone[m] = 0
    for i in range(9):                                               # the lamp on the water, broken by the ripples
        w = int(round(4.6 - abs(i - 3) / 2 - i / 4 + 1.3 * swing(f, i * 0.31)))
        x = int(round(30 + sway * 0.6 + 1.2 * swing(f, i * 0.23)))
        if w > 0 and i not in (2, 5, 7):
            r.dot("lamplight", 4 if i < 5 else 3, *[(x + k, 59 + i) for k in range(-w, w + 1) if low[59 + i, x + k]])
    post(r)
    stones(r, "iron", ((4, 69, 12, 9), (14, 75, 12, 7), (28, 78, 10, 5), (45, 79, 12, 4), (77, 79, 11, 5), (94, 77, 12, 7), (106, 71, 11, 9), (103, 61, 10, 7), (91, 58, 8, 4), (24, 59, 9, 5)), 70)
    for i, (x, y) in enumerate(((50, 66), (76, 69), (84, 63))):      # eyes far down
        if (f + i * 5) % LOOP not in (0, 1, 4):
            r.dot("w crystal", 4, (x, y), (x + 4, y))
            r.dot("w crystal", 2, (x + 1, y), (x + 5, y))
    for i, (x, y) in enumerate(((46, 72), (88, 67), (80, 73))):      # air from below
        bubble(r, x, y, age(f, i), "w abyss", 1.8, 2.5, 5, lift=0.3)
    def after(out):
        glow(out, 29 + round(sway), 31, 17, (255, 220, 110), 0.38 + 0.08 * flame)
    return after


def ribbed(t, u, x, y):
    return 0.2 * np.cos(u * 8.5) - 0.12 * (np.abs(u) > 0.9)


def cactus_spines(r, pts):
    for i, (x, y) in enumerate(pts):
        r.dot("p bone", 6, (x, y))


def quicksand(r, f):
    def desert(r):
        r.tube([(8, 41, 2.4), (3.6, 39, 2.6), (3.4, 32, 2.6), (3.8, 25, 2.2)], "p cactus", ribbed)
        r.tube([(20, 35, 2.6), (26, 33, 2.8), (27, 26, 2.8), (26.6, 17, 2.3)], "p cactus", ribbed)
        r.tube([(14, 60, 4.6), (13.5, 40, 5.2), (14, 22, 4.9), (14, 13, 3.8)], "p cactus", ribbed)
        cactus_spines(r, [(10 + (i * 4) % 9, 14 + i * 4) for i in range(11)] + [(2, 28), (5, 33), (25, 20), (28, 25), (26, 30)])
        for x, y in ((11, 10), (17, 9), (27, 14)):
            stamp(r, ("..6..", "5.6.4", "55654", ".343."), x, y + 1, "lotus")
        r.tube([(54, 58, 2.6), (54, 52, 3.0)], "p cactus", ribbed)
        r.tube([(57.6, 52, 1.8), (59, 48, 2.0)], "p cactus", ribbed)
        cactus_spines(r, [(53, 51), (55, 54), (52, 56), (59, 48)])
    out = (around(r, 55.5, 66.3, 54, 12.4, 0.04, 23) < 1) | (around(r, 32, 61, 27, 9.5, 0.1, 24) < 1)
    r.lay(out & (r.yy <= 78), "p sand", cut(0.66 - 0.16 * (r.yy - 62) / 16 + grain("sand", r, 3)))
    # a funnel: the sand slides round and in, its bands turning
    x, y = (r.xx - 60) / 45, (r.yy - 67.5) / 9.2
    d, a = np.hypot(x, y), np.arctan2(y, x)
    pit = around(r, 57, 66.4, 47, 9.8, 0.05, 25) < 1
    turn = np.cos(a * 2 + 7.5 * np.sqrt(d) + TAU * f / LOOP)
    v = 0.18 + 0.62 * np.clip(d, 0, 1) ** 0.6 + 0.24 * turn + 0.12 * (noise(r.xx / 3.0, r.yy / 1.3, 3) - 0.5) + 0.12 * np.sign(y) * (d > 0.35)
    r.lay(pit, "w quick", cut(v), line=False, inner=2, shadow=0)
    eye_ = np.hypot((r.xx - 60) / 6.5, (r.yy - 68) / 1.7) < 1
    r.lay(eye_, "w quick", 1, line=False, inner=None, shadow=0)
    r.tone[eye_ & (r.yy < 68.5)] = 0
    for i in range(5):                                               # grains rolling down the near side
        q = TAU * (i + f / LOOP) / 5
        for wide in (1.0, 0.62):
            r.dot("w quick", 6, (60 + 30 * wide * math.cos(q + wide * 3), 67.5 + 6 * wide * math.sin(q + wide * 3)))
    desert(r)
    # what did not get out: a rib cage and a horned skull, going under
    for i, (x, h) in enumerate(((44, 9), (38.5, 13), (33, 13), (27.5, 10))):
        r.tube([(x + 1, 66, 1.3), (x - 3, 66 - h * 0.55, 1.4), (x - 1, 66 - h, 1.1), (x + 4, 66 - h - 2, 0.7)], "p bone")
        r.dot("w quick", 5, *[(x + k, 66) for k in range(-2, 4)])
        r.dot("w quick", 3, *[(x + k, 67) for k in range(-1, 4)])
    r.tube([(91, 60, 1.6), (97, 57, 1.3), (99, 51, 0.6)], "p dead", rings(2.4))
    r.tube([(85, 58, 1.6), (83, 52, 1.2), (86, 47, 0.6)], "p dead", rings(2.4))
    r.tube([[(88, 62, 4.4)], [(87, 63, 3.6), (81, 66, 2.6), (77, 67.5, 1.8)]], "p bone", lambda t, u, a, b: 0.12 * (noise(a / 2.0, b / 2.0, 2) - 0.5))
    m = around(r, 86.4, 62, 1.9, 1.7, 0.1, 2) < 1
    r.lay(m, "p dead", 0, line=False, inner=None, shadow=0)
    r.dot("p dead", 1, (78, 66), (79, 66))
    r.stroke([(89, 57), (91, 60), (90, 62)], "p bone", 2)
    sunk = around(r, 85, 69.2, 14, 2.6, 0.12, 6) < 1
    r.lay(sunk, "w quick", cut(0.62 - 0.1 * (r.yy - 68)), line=False, inner=None, shadow=0)
    stones(r, "p sand", ((6, 71, 11, 7), (104, 71, 11, 7), (97, 76, 7, 4), (22, 77, 7, 4)), 80)
    meadow(r, f, "straw", ((67, 57), (103, 62), (46, 78), (5, 63)), 4, 6)


def tar(r, f):
    def ribs(r):
        r.tube([(12, 58, 1.6), (20, 60, 2.0), (34, 61, 2.0), (52, 60, 1.6)], "p bone", rings(4.0, 0.26))
        for i, (x, top, k) in enumerate(((50, 34, 0.8), (41, 23, 0.95), (31, 17, 1.0), (20, 24, 0.95))):
            h = 62 - top
            r.tube([(x + 2, 63, 2.0), (x - 4 * k, 62 - h * 0.35, 2.0), (x - 4 * k, 62 - h * 0.7, 1.8), (x + 2 * k, top + 2, 1.4), (x + 9 * k, top + 1, 0.7)], "p bone",
                   lambda t, u, a, b: 0.12 * (noise(u * 3, t / 5.0, 4) - 0.5) - 0.2 * (noise(a / 2.0, b / 3.0, 9) > 0.86))
    low = pond(r, f, "p mud", "w tar", "mud", 27, ribs, light=2.8, calm=0.6, glints=False, deepen=0.6)
    for i, (x, y, w, s) in enumerate(((22, 70, 20, 1), (56, 62, 16, 2), (40, 74, 22, 3), (78, 71, 16, 4))):    # a slow oily shine, coloured at its edge
        q = np.hypot((r.xx - x - w / 2 - 2 * swing(f, i * 0.2)) / (w / 2), (r.yy - y - 0.8 * np.sin(r.xx * 0.3 + i + TAU * f / LOOP)) / 1.5)
        for lo, hi, mat, t in ((0.0, 0.5, "w tar", 5), (0.5, 0.75, "w void", 4), (0.75, 1.0, "w lagoon", 2)):
            m = low & (q >= lo) & (q < hi)
            r.mat[m], r.tone[m] = r.id(mat), t
        glint(r, int(round(x + 5 + 2 * swing(f, i * 0.2))), y, w // 3, "w tar", low)
    ribs(r)
    for x in (52, 43, 33, 22):                                       # tar climbing their feet
        r.tube([(x - 4, 63.5, 0.8), (x, 62.4, 1.8), (x + 4, 63.5, 0.8)], "w tar", lift=-0.12, shadow=0)
        r.dot("w tar", 6, (x - 1, 61))
    # the skull of something with a great many teeth
    r.tube([[(95, 57, 5.6)], [(93, 58, 4.4), (85, 60, 3.4), (77, 62, 2.4)]], "p bone", lambda t, u, a, b: 0.14 * (noise(a / 2.4, b / 2.0, 3) - 0.5))
    r.tube([(94, 66, 1.8), (86, 67, 1.7), (78, 67, 1.2)], "p bone", lift=-0.12)
    for i in range(6):
        x = 77 + i * 2.6
        r.stroke([(x, 63.5), (x, 65.4 - (i % 2))], "p bone", 6)
    for x, y, a, b in ((93.5, 56, 2.0, 2.2), (87, 58, 1.7, 1.2)):
        r.lay(around(r, x, y, a, b, 0.1, 3) < 1, "p dead", 0, line=False, inner=None, shadow=0)
    r.dot("p dead", 1, (78, 60), (79, 60))
    r.stroke([(96, 52), (98, 55), (97, 58)], "p bone", 2)
    r.lay(low & (np.hypot((r.xx - 88) / 15, (r.yy - 69) / 2.2) < 1), "w tar", cut(0.42 + 0.3 * (r.yy < 68.2)), line=False, inner=None, shadow=0)
    for i, (x, y) in enumerate(((58, 66), (72, 74), (34, 68))):      # a bubble swells and bursts
        bubble(r, x, y, age(f, i), "w tar", 3.2, 1.2, 5, lift=-0.14)
    stones(r, "p basalt", ((6, 71, 11, 7), (16, 76, 9, 5), (104, 73, 10, 7), (94, 78, 8, 4)), 90)
    meadow(r, f, "p beard", ((10, 62), (62, 57), (102, 64), (28, 78), (54, 79), (78, 79)), 6, 6)


def jungle(r, f):
    def ferns(r):
        r.tube([(17, 60, 4.4), (17, 50, 3.4), (18, 36, 3.0), (20, 21, 3.0)], "p bark", lambda t, u, a, b: 0.34 * (noise(u * 3.4, t / 2.2, 2) - 0.5) - 0.2 * ((t + 3 * np.abs(u)) % 5 < 1.2))
        for dx, dy, sag, tone in ((-17, 17, 10, 2), (20, 17, 11, 2), (-7, 19, 7, 2), (9, 21, 8, 2), (-20, 5, 9, 3), (29, 7, 12, 3), (-18, -6, 6, 4), (24, -7, 7, 4), (-7, -14, 3, 4), (10, -15, 4, 5)):
            a = 1.4 * wind(f, 20 + dx * 1.6, 19, dy * 0.1)
            frond(r, (20, 19), (20 + dx + a, 19 + dy - 0.7 * a * (1 if dx > 0 else -1)), sag, "p fern", tone, 6.5)
        for x, y, w in ((17, 15, 1), (23, 14, -1)):                   # young leaves, still rolled up
            a = np.linspace(0, 1, 16)
            r.tube([(x + w * (2.4 * math.sin(q * 5.2) * (1 - q * 0.7)), y - 7 * min(1, q * 1.6) + 2.5 * max(0, q - 0.5), 0.75) for q in a], "p moss", shadow=0)
        r.tube([(6, 60, 1.3), (5, 48, 1.1), (9, 34, 0.9), (15, 27, 0.7)], "p moss", bark(3), shadow=1)    # a creeper
    pond(r, f, "p moss", "w lagoon", "grass", 33, ferns, light=4.0, calm=0.9, lip="p mud")
    ferns(r)
    for dx, dy, sag, tone in ((-13, 1, 7, 2), (15, 0, 8, 2), (-11, -7, 5, 3), (13, -8, 5, 3), (-4, -13, 2, 4), (5, -13, 2, 4)):
        a = 1.2 * wind(f, 41 + dx, 59, dy * 0.1)
        frond(r, (41, 59), (41 + dx + a, 59 + dy - 0.5 * a * (1 if dx > 0 else -1)), sag, "p palm", tone, 5)
    for i, (x, y, dx, dy, w) in enumerate(((6, 66, -4, -13, 3.6), (7, 67, 7, -12, 3.8), (6, 68, 11, -4, 3.2))):      # broad leaves close by
        dx, dy = dx + 1.1 * wind(f, x + dx, y, i), dy + 0.5 * wind(f, x + dx, y, i + 1)
        r.tube([(x, y, 0.7), (x + dx * 0.4, y + dy * 0.7, 0.6)], "p palm", shadow=0)
        r.leaf([(x + dx * 0.3, y + dy * 0.6), (x + dx * 0.8, y + dy), (x + dx * 1.5, y + dy * 0.8)], w, "p palm", vein=3, torn=1.4, seed=i, lift=0.05)
    # a nest nobody is watching
    b, g = Bunch(r), rnd(6)
    for i in range(46):
        q = g.uniform(0, math.pi)
        x, y = 90 + 10.5 * math.cos(q), 58.5 + 3.4 * math.sin(q)
        b.stroke([(x - g.uniform(2, 4), y + g.uniform(-1.4, 1)), (x + g.uniform(2, 4), y + g.uniform(-1.4, 1))], g.randint(2, 6))
    back = b.tone.copy()
    b.tone[62:] = 0
    b.lay("straw")
    for x, y, lean in ((83.6, 53.6, -0.5), (96.4, 53.8, 0.5), (90, 52, 0)):
        lathe(r, x, [(y - 5, 0.8), (y - 3.8, 2.0), (y - 1.6, 3.1), (y + 1.6, 3.6), (y + 5, 3.2)], "egg", lambda t, u, a, b_: -0.26 * (noise(a / 1.5, b_ / 1.5, 12) > 0.76), lift=-0.05, bend=lambda yy: lean * (y - yy) * 0.2, inner=0)
    b.tone = np.where(r.yy >= 57.5, back, 0)
    b.lay("straw", inner=1)
    ripple(r, 36.5, 67.5, 8.5 + 3.5 * f / LOOP, "w lagoon", 6 if f < 8 else 5, f // 2 + 1)
    down = {8: 1, 9: 2, 10: 2, 11: 1}.get(f, 0)                      # and something is looking out of the water, blinks, ducks, comes up
    rows = ("..55......55..", ".6o54....46o4." if f not in (3, 4) else ".6354....4634.", "45544444444443", ".333343343322.")
    stamp(r, rows[:4 - down], 37, 67, "p fern", "p basalt")
    if down < 2:
        if f not in (3, 4):
            r.dot("lamplight", 5, (32, 64 + down), (41, 64 + down))
        r.dot("w lagoon", 6, *[(x, 68) for x in range(29, 46) if x % 5])
    stones(r, "p stone", ((16, 75, 11, 6), (25, 78, 7, 4), (103, 73, 11, 7)), 100, moss="p moss")
    for x, y in ((62, 77), (72, 78)):                                # something large has walked here
        r.dot("p moss", 1, (x, y), (x + 1, y), (x - 2, y - 1), (x + 3, y - 1), (x, y - 1), (x + 1, y - 1))
    meadow(r, f, "p moss", ((58, 57), (74, 57), (104, 64), (44, 79), (86, 79)), 8, 6)
    # a morning butterfly
    x, y = int(round(61 + 5 * swing(f))), int(round(40 + 2.4 * swing(f, 0.1, 2) - (f % 2)))
    w = 1 + (f % 3 > 0)
    r.dot("azure", 4, *[(x + s * k, y - k // 2 - j) for s in (-1, 1) for k in range(1, w + 1) for j in (0, 1)])
    r.dot("azure", 1, (x, y), (x, y - 1))


def shard(r, x, y, h, w, mat, lean=0.0, shine=0.0):
    """A loose crystal, pointed at both ends: three faces above, three below. shine: how brightly it catches the light now."""
    a, b = w / 2, h / 2
    def at(u, v):
        return (x + u + lean * v / b, y + v)
    pts = [at(0.1 * w, -b), at(-a, -b * 0.34), at(-a, b * 0.2), at(-0.1 * w, b), at(a, b * 0.3), at(a, -b * 0.24)]
    whole = r.poly(pts)
    u = r.xx - x - lean * (r.yy - y) / b
    face = np.where(u < -a * 0.34, 0, np.where(u < a * 0.4, 1, 2))
    v = np.choose(face, (0.74, 0.54, 0.26)) + 0.24 * (noise(u * 1.4 + 3, r.yy / 5.0, int(w * 7 + h)) - 0.5) + 0.3 * shine * (face < 2)
    v = v + np.where(r.yy < y - b * 0.3, 0.22, np.where(r.yy > y + b * 0.24, -0.2, 0))
    r.lay(whole, mat, cut(v))


def crystal(r, f):
    def spires(r):
        for x, y, a, h, w, mat, s in ((13, 60, -13, 36, 8, "prism", 1), (31, 60, 17, 36, 8, "azure", 2), (9, 61, -20, 19, 5, "azure", 3), (40, 60, 27, 22, 5, "prism", 4),
                                      (20, 61, 1, 57, 12, "azure", 5), (27, 61, 9, 30, 7, "prism", 6), (13, 62, -8, 22, 6, "azure", 7), (34, 61, 14, 15, 5, "azure", 8), (20, 62, -3, 14, 5, "prism", 9)):
            r.crystal(x, y, a, h, w, mat, s)
        gem = (r.mat == r.id("azure")) | (r.mat == r.id("prism"))    # light climbs them, slanting
        band = np.abs(r.yy + (r.xx - 20) * 0.5 - (68 - 88 * f / LOOP))
        r.tone[gem & (band < 3.6) & (r.tone > 0)] += 1
        r.tone[gem & (band < 1.4) & (r.tone > 1)] += 1
        r.tone = np.minimum(r.tone, 6)
    low = pond(r, f, "p stone", "w crystal", "rock", 37, spires, light=4.3, calm=0.8, rough=0.08)
    for x0 in (40, 52):                                              # light lying across it
        m = low & (np.abs(r.xx + (r.yy - 58) * 1.1 - x0 - 14) < (5 if x0 == 40 else 2))
        r.tone[m] = np.minimum(r.tone[m] + 1, 6)
    spires(r)
    stones(r, "p stone", ((5, 71, 12, 8), (16, 76, 11, 6), (32, 79, 10, 5), (58, 79, 10, 4), (90, 78, 10, 5), (105, 73, 11, 8), (25, 62, 8, 4), (41, 60, 7, 4)), 110)
    for x, y, a, h, w, mat, s in ((97, 68, -12, 14, 5, "azure", 11), (104, 69, 14, 15, 5, "azure", 12), (101, 70, 2, 25, 7, "prism", 13),
                                  (11, 77, -14, 12, 4, "prism", 14), (15, 78, 12, 9, 4, "azure", 15), (82, 78, 10, 8, 4, "azure", 16), (78, 78, -14, 6, 3, "prism", 17)):
        r.crystal(x, y, a, h, w, mat, s)
    # loose ones that float over the pool, bobbing one after another, each with its light on the water
    for i, (x, y, h, w, mat, lean) in enumerate(((49, 34, 17, 7, "azure", 1.0), (57, 48, 10, 4.6, "prism", -0.8), (42, 14, 11, 5, "prism", -0.6), (55, 20, 7, 3.6, "azure", 0.5), (5, 20, 9, 4, "azure", -0.4))):
        o = 2.2 * swing(f, i * 0.29)
        layer = Relief(W, H)
        shard(layer, x, y, h, w, mat, lean, max(0.0, swing(f, i * 0.41 + 0.1)))
        merge(r, layer, 0, o)
        if i in (0, 1, 3):
            glint(r, int(x - w / 2 - (o > 0)), 62 + i * 2, int(w + 2 * (o > 0)), "w crystal", low)
        for k in (0, 1):                                             # dust falling off them
            q = (f / LOOP + i * 0.31 + k * 0.5) % 1
            r.dot(mat, 6 if q < 0.5 else 4, (x + (1 if k else -1) * w * 0.3, y + h / 2 + 2 + q * 7))
    for i, (x, y) in enumerate(((17, 12), (36, 30), (100, 48), (66, 64), (8, 34))):
        twinkle(r, x, y, age(f, i), "w crystal")
    def after(out):
        glow(out, 20, 46, 25, (150, 220, 255), 0.27 + 0.07 * swing(f))
        glow(out, 49, 34 + 2.2 * swing(f), 13, (150, 220, 255), 0.2)
    return after


def fall(r, f, path, mat, seed=0, speed=1.0, still=0.0):
    """Something thick pouring down along a path (x, y, half): long streaks that move with it (speed: whole numbers)."""

    def tex(t, u, x, y):
        q = (t / 13.0 - speed * f / LOOP)
        s = 0.5 + 0.5 * np.cos(TAU * (q + noise(np.round(u * 3.2) * 3.3, 0 * t, seed)))
        return 0.34 * s ** 2 - 0.1 + 0.12 * (noise(u * 3.6, 0 * t, seed + 2) - 0.5)
    r.tube(path, mat, tex, gain=0.75, lift=0.08 + still)



def splash(r, f, spots, mat):
    for i, (x, y, rad) in enumerate(spots):
        k = 1 + 1.2 * swing(f, i * 0.38)
        r.tube([(x - rad, y, 0.8), (x, y - 1 - k, rad * 0.5 + 0.6), (x + rad, y, 0.8)], mat, lift=0.24, shadow=0, inner=4)


def lava(r, f):
    def cliff(r):
        g = rnd(4)
        for i, (x, top, w) in enumerate(((3, 17, 8), (11, 8, 9), (31, 13, 9), (20, 4, 10), (39, 27, 7), (6, 32, 8), (15, 24, 8), (1, 44, 6))):   # hexagonal columns, broken off at different heights
            front = r.poly([(x - w / 2, top + 1.5), (x + w / 2, top + 1.5), (x + w / 2, 62), (x - w / 2, 62)])
            u = (r.xx - x) / (w / 2)
            v = np.where(u < -0.42, 0.62, np.where(u < 0.4, 0.44, 0.2)) + 0.26 * (noise(r.xx / 1.6, r.yy / 7.0, i) - 0.5)
            for y in range(top + 9 + i * 5 % 7, 62, 11):
                v = np.where(np.abs(r.yy - y - 0.8 * u) < 0.6, 0.06, np.where(np.abs(r.yy - y - 1 - 0.8 * u) < 0.6, v + 0.14, v))
            r.lay(front, "p basalt", cut(v))
            r.lay(np.hypot(u, 0) * 0 + np.abs(r.yy - top - 0.6) * 1.0 + np.abs(u) * 1.2 < 2.0, "p basalt", cut(0.86 + 0.2 * (noise(r.xx / 2.0, r.yy, i) - 0.5)), inner=1, shadow=0)
    low = pond(r, f, "p basalt", "w lava", "rock", 41, None, light=4.3, calm=1.1, glints=False, deepen=0.9, rough=0.08)
    # cooled crust: plates drifting on it with the glow in the cracks between them
    plates = noise((r.xx + 2.6 * swing(f)) / 7.0, (r.yy + 0.5 * swing(f, 0.25)) / 2.3, 14)
    crust = low & (plates > 0.66) & (np.abs(r.xx - 67) > 8) & (r.xx > 48)
    r.lay(crust, "p basalt", cut(0.42 + 0.7 * (plates - 0.75) + 0.3 * (noise(r.xx / 1.8, r.yy / 1.2, 3) - 0.5)), line=False, inner=None, shadow=0)
    rim = low & grown(crust) & ~crust
    r.tone[rim] = 6
    cliff(r)
    fall(r, f, [(20, 7, 3.4), (28, 8, 3.8), (34, 14, 4.2), (37, 26, 4.4), (38, 44, 4.8), (38, 63, 5.6)], "w lava", 3, 2)
    fall(r, f, [(8, 34, 1.4), (12, 36, 1.5), (14, 44, 1.6), (15, 58, 2.0)], "w lava", 6)
    splash(r, f, ((29, 65, 4), (47, 65, 4), (34, 67, 5), (42, 68, 5), (38, 69, 5)), "w lava")
    splash(r, f, ((15, 60, 3),), "w lava")
    for i, (x, y) in enumerate(((26, 56), (50, 55), (55, 60), (47, 44), (52, 36), (72, 52))):       # sparks
        for q in (age(f, i), age(f + 6, i)):
            if q < 0.8:
                p = (x + 2.5 * math.sin(q * 5 + i), y - 16 * q)
                r.dot("w lava", 6 if q < 0.35 else 5 if q < 0.6 else 3, p, *([(p[0], p[1] + 1)] if q < 0.4 else []))
    for i, (x, y) in enumerate(((58, 63), (84, 72))):
        bubble(r, x, y, age(f, i), "w lava", 3.0, 1.6, lift=0.1)
    stones(r, "p basalt", ((5, 71, 13, 9), (17, 76, 11, 6), (31, 79, 9, 4), (52, 79, 11, 4), (90, 78, 11, 6), (98, 72, 11, 13), (106, 73, 10, 9), (103, 62, 8, 5)), 120)
    def after(out):
        glow(out, 38, 60, 24, (255, 120, 20), 0.3 + 0.06 * swing(f, 0, 2))
    return after


def slime(r, f):
    wall = r.poly([(0, 62), (0, 13), (5, 13), (5, 8), (13, 8), (13, 11), (20, 11), (20, 17), (27, 17), (27, 24), (30, 24), (30, 62)])
    def bricks(r):
        row = np.floor((r.yy - 1) / 6)
        bx = (r.xx + (row % 2) * 5.5) / 11
        fx, fy = (bx - np.floor(bx)) * 11, (r.yy - 1) % 6
        own = noise(np.floor(bx) * 3.7, row * 2.9, 5) - 0.5
        v = 0.5 + 0.34 * own + 0.16 * (fy < 2) - 0.14 * (fy > 4) + 0.1 * (fx < 2) + 0.2 * (noise(r.xx / 1.8, r.yy / 1.6, 2) - 0.5) - 0.003 * r.xx
        v = np.where((fy < 1) | (fx < 1), 0.1, v)
        r.lay(wall, "brick", cut(v))
        for x, y, n in ((3, 14, 13), (9, 9, 8), (17, 12, 6), (25, 18, 5)):              # slime that has run down it
            r.tube([(x, y, 1.6), (x + 0.6, y + n * 0.6, 1.0), (x + 0.4, y + n, 1.4)], "w slime", lift=-0.05)
        frost = wall & ~np.roll(wall, 1, 0)
        r.mat[frost], r.tone[frost] = r.id("p moss"), 4
        m = wall & (noise(r.xx / 3.4, r.yy / 3.4, 31) > 0.76)
        r.lay(m, "p moss", cut(0.4 + 0.5 * (noise(r.xx / 1.5, r.yy / 1.5, 4) - 0.5)), line=False, inner=None, shadow=0)
    low = pond(r, f, "p stone", "w slime", "rock", 44, bricks, light=3.7, calm=0.8, glints=False, deepen=0.8, rough=0.08)
    bricks(r)
    # the pipe: iron, flanged, rust at its joints
    body = r.poly([(13, 25), (33, 25), (33, 43), (13, 43)])
    u = (r.yy - 34) / 9.5
    sheen = 0.5 - 0.42 * u - 0.5 * np.maximum(0, np.abs(u) - 0.75) + 0.3 * np.exp(-((u + 0.55) / 0.16) ** 2) + 0.12 * (noise(r.xx / 4.0, r.yy / 2.0, 3) - 0.5)
    r.lay(body, "steel", cut(sheen))
    for x0 in (12, 22):
        r.lay((r.xx >= x0) & (r.xx <= x0 + 3) & (np.abs(r.yy - 34) <= 11), "steel", cut(sheen + 0.06))
        r.dot("steel", 1, *[(x0 + 1, y) for y in (26, 34, 42)])
        r.dot("steel", 6, *[(x0 + 1, y - 1) for y in (26, 34)])
    rust = (r.mat == r.id("steel")) & (noise(r.xx / 2.6, r.yy / 3.4, 17) > 0.74)
    r.swap(rust, "steel", "cattail")
    q = np.hypot((r.xx - 34) / 5.6, (r.yy - 34) / 11)
    r.lay(q < 1, "steel", cut(0.72 - 0.3 * (r.yy - 34) / 11 - 0.1 * (r.xx > 36)))
    r.lay(np.hypot((r.xx - 34.4) / 3.8, (r.yy - 34) / 8.6) < 1, "w abyss", cut(0.16 + 0.2 * (r.xx > 35)), line=False, inner=None, shadow=0)
    fall(r, f, [(33, 40, 2.2), (37, 40, 3.0), (42, 45, 4.0), (44, 54, 4.4), (45, 64, 5.4)], "w slime", 3)
    for i, (x, y, n) in enumerate(((33, 44, 5), (30, 44, 3))):        # strings off the lip
        q = age(f, i)                                                # they stretch, let a drop go and shrink back
        long = n + (7 * (q / 0.6) ** 2 if q < 0.6 else 7 * (1 - q))
        r.tube([(x, y, 1.0), (x, y + long, 0.6), (x, y + long + 2, 1.3 if q < 0.6 else 0.7)], "w slime", shadow=0, lift=0.05)
        if q >= 0.6 and y + n + 11 + 40 * (q - 0.6) ** 1.5 < 63:
            r.tube([(x, y + n + 11 + 40 * (q - 0.6) ** 1.5, 1.2)], "w slime", shadow=0, lift=0.1)
    splash(r, f, ((37, 65, 4), (53, 65, 4), (42, 68, 5), (49, 68, 5)), "w slime")
    for i, (x, y, rad) in enumerate(((82, 68, 4.6), (90, 71, 2.6), (75, 62, 2.4), (28, 70, 3.2), (59, 63, 1.8), (22, 65, 1.8))):
        q = age(f, i)
        if q < 0.75:
            rad, k = rad * min(1, 0.45 + q), 2 * q
            r.tube([(x, y - k, rad)], "w slime", lambda t, u, a, b: 0.12 * (np.abs(u) > 2), lift=0.04, shadow=0)
            m = np.hypot(r.xx - x, r.yy - y + k)
            r.tone[(m < rad - 1) & (r.xx > x) & (r.yy > y - k)] = 4      # see-through at its far side
            r.dot("w slime", 6, (x - rad * 0.45, y - k - rad * 0.45), (x - rad * 0.45 + 1, y - k - rad * 0.45))
        else:
            ripple(r, x, y, rad + 9 * (q - 0.7), "w slime", 6 if q < 0.88 else 5, 0 if q < 0.8 else 1)
    stones(r, "p stone", ((5, 71, 12, 8), (16, 76, 10, 6), (34, 79, 9, 4), (92, 78, 10, 5), (105, 73, 11, 8), (102, 62, 8, 5)), 130)
    for x, y, n in ((104, 66, 5), (8, 65, 5), (93, 73, 4)):
        r.tube([(x - 3, y, 0.8), (x, y - 0.6, 1.8), (x + 3, y, 0.9)], "w slime", lift=0.08)
        r.tube([(x + 1, y, 1.0), (x + 1, y + n, 1.0)], "w slime", lift=0.05, shadow=0)


def void(r, f):
    low = pond(r, f, "voidstone", "w void", "rock", 47, None, light=1.6, calm=0.0, glints=False, wall=3, rough=0.12, deepen=0)
    # not water at all: a slow whirl of light a long way down
    x, y = (r.xx - 58) / 44, (r.yy - 67) / 8.6
    d, a = np.hypot(x, y), np.arctan2(y, x)
    arm = np.cos(a * 2 - 6.5 * d - TAU * f / LOOP)
    n = noise(r.xx / 5.0, r.yy / 1.8, 6)
    v = 0.04 + 0.6 * np.clip(arm, 0, 1) ** 1.6 * np.clip(1.15 - d, 0, 1) * (0.55 + 0.8 * n) + 0.5 * np.exp(-(d / 0.16) ** 2)
    r.tone[low] = cut(v)[low]
    pink = low & (n > 0.6) & (v > 0.2) & (d > 0.3)
    r.mat[pink] = r.id("prism")
    r.tone[pink] = np.maximum(r.tone[pink] - 1, 1)
    for i, (sx, sy) in enumerate(((20, 65), (31, 61), (40, 73), (52, 62), (78, 62), (90, 66), (84, 72), (27, 70), (97, 64))):
        k = swing(f, i * 0.31)
        if k > -0.5:
            r.dot("w crystal", 6 if k > 0.4 else 4, (sx, sy))
    for i, (sx, sy) in enumerate(((34, 68), (80, 67), (48, 64))):
        twinkle(r, sx, sy, age(f, i), "w crystal")
    # rocks that fell upward, the biggest with a dead little tree on it
    def isle(cx, cy, a, b, seed):
        o = round(1.9 * swing(f, seed * 0.23))
        rock = Relief(W, H)
        low_ = [(cx + a * q, cy + b * h) for q, h in ((0.98, 0.02), (0.84, 0.3), (0.56, 0.42), (0.4, 0.76), (0.08, 1.0), (-0.14, 0.7), (-0.42, 0.62), (-0.7, 0.3), (-0.98, 0.02))]
        crag(rock, rock.poly(low_), "voidstone", seed, 5, 1.6, soft=3, lift=-0.06)
        face = around(rock, cx, cy, a, max(1.3, a * 0.2), 0.12, seed)      # its top, seen a little from above
        rock.lay(face < 1, "voidstone", cut(0.7 + 0.3 * (noise(r.xx / 2.4, r.yy, seed) - 0.5) - 0.012 * (r.xx - cx)), inner=1, shadow=0)
        for q in (-0.7, 0.2, 0.62):
            if a > 4:
                tuft(rock, cx + a * q, cy, 3, 3, "prism", f, seed)
        merge(r, rock, 0, o)
        return o
    o = isle(17, 27, 14, 19, 3)
    wood(r, [(15, 27 + o, 2.0), (14, 20 + o, 1.4), (17, 13 + o, 1.1), (15, 6 + o, 0.6)], "voidstone", 2)
    wood(r, [(15, 18 + o, 1.0), (9, 13 + o, 0.8), (6, 8 + o, 0.5)], "voidstone", 3)
    wood(r, [(16.4, 14 + o, 0.9), (22, 11 + o, 0.7), (25, 6 + o, 0.5)], "voidstone", 4)
    for i, (px, py) in enumerate(((6, 7), (15, 5), (25, 5), (10, 12), (21, 10))):
        r.dot("prism", 5 if swing(f, i * 0.23) > -0.4 else 3, (px, py + o), (px + 1, py + o - 1))
    isle(42, 22, 7, 9, 5)
    isle(37, 44, 5, 7, 6)
    isle(5, 48, 4, 5, 8)
    isle(56, 10, 3.6, 4, 9)
    isle(103, 50, 4, 5, 10)
    stones(r, "voidstone", ((5, 69, 11, 11), (13, 75, 11, 8), (26, 78, 9, 6), (47, 79, 10, 4), (80, 79, 10, 5), (95, 77, 11, 8), (106, 71, 10, 12), (98, 60, 9, 6), (22, 59, 10, 6), (37, 57, 8, 4), (72, 57, 8, 4)), 140)
    for i, (px, py) in enumerate(((28, 50), (50, 40), (12, 54), (66, 46), (90, 44), (47, 52))):
        for q in (age(f, i), age(f + 6, i)):
            if q < 0.9:
                r.dot("w void", 6 if 0.2 < q < 0.6 else 4, (px + 1.4 * math.sin(q * 6 + i), py + 4 - q * 14))
    def after(out):
        glow(out, 58, 66, 30, (150, 80, 230), 0.18 + 0.05 * swing(f))
    return after


def radiant(r, f):
    def temple(r):
        flute = lambda t, u, a, b: 0.2 * np.cos(np.arcsin(np.clip(u, -1, 1)) * 9)
        lathe(r, 14, [(17, 4.4), (34, 5.2), (56, 5.0)], "marble", flute)
        lathe(r, 14, [(55, 6.2), (57, 7.2), (60, 7.2)], "marble")
        lathe(r, 14, [(13, 6.6), (14, 6.8), (17, 4.6)], "gilt")
        for s in (-1, 1):                                            # the scrolls of its capital
            a = np.linspace(0, 1, 14)
            r.tube([(14 + s * (5.6 + 2.4 * math.cos(q * 6.6) * (1 - q * 0.8)), 13.6 + 2.6 * math.sin(q * 6.6) * (1 - q * 0.8), 0.7) for q in a], "gilt", shadow=0)
        lathe(r, 14, [(9, 8), (11, 7.2)], "marble")
        broken = r.yy > 37 + 2.6 * np.sin(r.xx * 0.9) + 1.4 * np.sin(r.xx * 2.3)
        lathe(r, 37, [(34, 4.6), (57, 4.8)], "marble", flute, clip=broken)
        lathe(r, 37, [(56, 6), (58, 6.8), (60, 6.8)], "marble")
        b = Bunch(r)                                                 # ivy going round the tall one
        for i in range(37):
            y = 58 - i
            x = 14 + 5.4 * math.sin(i * 0.26)
            if math.cos(i * 0.26) > -0.25:
                b.dot(x, y, 3)
                if i % 2:
                    b.dot(x + 1, y - 1, 5)
                    b.dot(x - 1, y, 4)
                    b.dot(x - 1, y - 1, 5)
        b.lay("p willow", inner=1)
        ring = np.hypot((r.xx - 14) / 8, (r.yy - 4 - round(1.3 * swing(f))) / 3.4)
        r.lay((ring < 1) & (ring > 0.62), "w gold", cut(0.72 - 0.05 * (r.yy - 4) - 0.02 * (r.xx - 14)), shadow=0)
    low = pond(r, f, "cloud", "w gold", "smooth", 51, temple, light=4.3, calm=1.1, rough=0.05, lip="cloud", deepen=1.2)
    temple(r)
    # its bank is cloud: heaps of it, the near ones over the far ones
    back = ((4, 61, 4), (24, 58, 4), (29, 60, 3), (46, 57, 3.6), (52, 58, 3), (100, 61, 4.4), (92, 58, 3.4))
    front = ((3, 68, 4), (108, 68, 4), (7, 72, 5.4), (104, 72, 5.6), (17, 75, 5), (96, 75, 5), (30, 77, 4.4), (84, 77, 4.6), (42, 78, 3.4), (72, 78, 3.6), (52, 78, 3), (62, 78, 3.2), (12, 77, 4), (100, 77, 4), (24, 78, 3.4), (90, 78, 3.4))
    for i, (x, y, rad) in enumerate(back):
        x, rad = x + 0.9 * swing(f, i * 0.21), rad + 0.25 * swing(f, i * 0.33)
        r.tube([[(x, y, rad)], [(x - rad, y + 1, rad * 0.6)], [(x + rad, y + 1, rad * 0.65)]], "cloud", lift=-0.02, inner=2)
    for i, (x, y, rad) in enumerate(front):
        x, rad = x + 0.9 * swing(f, i * 0.27), rad + 0.25 * swing(f, i * 0.37)
        r.tube([[(x, y, rad)], [(x - rad * 0.9, y + 1, rad * 0.6)], [(x + rad * 0.9, y + 1, rad * 0.65)]], "cloud", lift=-0.02, inner=2)
    close(r)
    for i, (x, y) in enumerate(((32, 12), (54, 24), (84, 36), (102, 20), (46, 44), (28, 30))):
        twinkle(r, x, round(y - 4 * age(f, i)), age(f, i), "w gold")
    b = Bunch(r)                                                     # a feather that will not come down
    x, y = round(59 + 4 * swing(f)), round(42 + 2.5 * swing(f, 0.25, 2))
    for k in range(8):
        b.dot(x + k, y - 0.09 * (k - 1) ** 2 + 2, 5)
        if 1 < k < 7:
            b.dot(x + k, y - 0.09 * (k - 1) ** 2 + 1, 6)
    b.lay("cloud")
    def after(out):
        for i, (x, w) in enumerate(((52, 6), (72, 9), (92, 5))):      # shafts of light
            yy, xx = np.mgrid[0:H, 0:W]
            m = (np.abs(xx + (yy - 60) * 0.28 - x) < w * (0.5 + yy / 120)) & (yy < 66) & (yy > 4 + i * 5)
            fade = np.floor(np.clip((yy - 4 - i * 5) / 40, 0, 1) * 5) / 5
            clear = out[..., 3] == 0
            lay_light(out, np.where(m & clear, fade * (0.36 + 0.09 * swing(f, i * 0.3)), 0), (255, 240, 170))
        glow(out, 14, 4 + round(1.3 * swing(f)), 13, (255, 240, 160), 0.35)
    return after


def ice(r, f):
    def firs(r):
        fir(r, 36, 55, 32, 9, 4, f=f)
        fir(r, 14, 57, 53, 13, 2, f=f)
    out = (around(r, 55.5, 66.3, 54, 12.4, 0.04, 53) < 1) | (around(r, 30, 60, 28, 9, 0.1, 54) < 1)
    r.lay(out & (r.yy <= 78), "p snow", cut(0.74 - 0.2 * (r.yy - 62) / 16 + 0.26 * (noise(r.xx / 9.0, r.yy / 3.4, 4) - 0.5)))
    field = around(r, 58, 66.6, 45, 8.4, 0.09, 55) < 1                # swept ice
    v = 0.6 - 0.14 * (r.yy - 60) / 14 + 0.3 * (noise((r.xx + r.yy * 1.6) / 6.0, r.yy / 5.0, 6) - 0.5) + 0.16 * (np.abs(((r.xx + r.yy * 1.6) % 23) - 6) < 2.2)
    r.lay(field, "ice blue", cut(v), line=False, inner=2, shadow=0)
    firs(r)
    for x, y, w in ((14, 61, 12), (37, 58, 8)):                       # snow lying up against them
        r.tube([(x - w, y + 1.5, 1.6), (x - w * 0.2, y, 3.6), (x + w, y + 1.2, 1.6)], "p snow", lift=0.1, inner=3)
    for path in ([(20, 68), (27, 66), (33, 68), (40, 66)], [(33, 68), (36, 71), (42, 72)], [(90, 60), (95, 63), (93, 66), (98, 68)], [(48, 60), (55, 61), (58, 59)]):
        r.stroke(path, "ice blue", 2)
        r.stroke([(x, y + 1) for x, y in path[1:3]], "ice blue", 6)
    rim = around(r, 67, 68.8, 18, 6.4, 0.07, 56) < 1                  # the hole, where her float is
    r.lay(rim, "ice blue", cut(0.84 - 0.05 * (r.yy - 64)), inner=2, shadow=0)
    hole = around(r, 67, 69, 15.4, 4.9, 0.07, 56) < 1
    r.lay(hole, "ice blue", 2, line=False, inner=None, shadow=0)
    low = hole & np.roll(hole, 2, 0)
    n = wave(r, f, 8, 5.0, 1.2)
    r.lay(low, "w abyss", cut(0.36 - 0.03 * (r.yy - 66) + 0.2 * (n > 0.6) + 0.16 * (n > 0.78)), line=False, inner=None, shadow=0)
    glint(r, int(round(60 + 3 * swing(f))), 72, 6, "w abyss", low)
    # the block she cut out, and shavings
    for m, v in ((r.poly([(39, 68), (47, 66), (53, 68), (45, 70)]), 0.95), (r.poly([(39, 68), (45, 70), (45, 76), (39, 74)]), 0.62), (r.poly([(45, 70), (53, 68), (53, 74), (45, 76)]), 0.36)):
        r.lay(m, "ice blue", cut(v + 0.24 * (noise(r.xx / 2.0, r.yy / 2.0, 3) - 0.5)), inner=2, shadow=0)
    r.stroke([(41, 71), (43, 73)], "ice blue", 6)
    # the auger, stood in the snow
    r.tube([(29, 72, 0.9), (26, 46, 0.9)], "p bark")
    r.tube([(22, 47, 1.1), (30, 45, 1.1)], "p bark", lift=0.1)
    for k in range(5):
        y = 58 + k * 3
        x = 26 + (y - 46) * 0.115
        r.tube([(x - 3, y + 1, 0.8), (x, y, 1.1), (x + 3, y - 1.4, 0.7)], "steel", shadow=0)
    for x, y, w in ((9, 70, 8), (22, 74, 7), (101, 65, 7), (94, 74, 7), (82, 76, 6), (31, 73, 4)):          # drifts
        r.tube([(x - w, y + 1.5, 1.4), (x - w * 0.2, y - 0.4, 3.4), (x + w, y + 1.6, 1.2)], "p snow", lambda t, u, a, b: 0.1 * (noise(a / 3, b / 2, 7) - 0.5), lift=0.12, inner=3)
    close(r)
    for i, (x, y, far) in enumerate(((27, 32, 24), (7, 44, 13), (43, 46, 9), (20, 24, 30))):     # the gust shakes some snow off the boughs
        q = (f / LOOP - 0.12 - i * 0.2) % 1
        if q < 0.6:
            y2 = y + far * (q / 0.6) ** 1.5
            r.dot("p snow", 6, (x + q * 3, y2), (x + 1 + q * 3, y2 + (q > 0.2)))
            r.dot("p snow", 5, (x - 1 + q * 4, y2 - 2 - 3 * q), (x + 2 + q * 2, y2 - 3 - 4 * q))
    for i, x in enumerate((3, 32, 44, 51, 57, 64, 73, 80, 88, 97, 106)):     # and it is snowing: columns of flakes, each taking the next one's place
        gap = (31, 44, 25, 52, 37, 29, 47)[i % 7]                    # (the wider apart the faster: near and far ones)
        for j in range(-1, 4):
            y2 = round((i * 17) % gap + (j + f / LOOP) * gap)
            x2 = round(x + 1.6 * swing(f, i * 0.3) )
            if 0 <= y2 < 78 and 0 <= x2 < W and r.mat[y2, x2] == 0:
                r.dot("p snow", 5, (x2, y2))
                if i % 4 == 1:
                    r.dot("p snow", 4, (x2 - 1, y2), (x2 + 1, y2), (x2, y2 - 1), (x2, y2 + 1))


def wreck(r, f):
    """The stern half of an old ship, run aground and leaning: a lit cabin window, a stump of mast, what is left of the sail."""
    flap = 1.4 * wind(f, 30)
    def ship(r):
        wood(r, [(33, 46, 2.3), (31, 24, 1.9), (28, 3, 1.3)], "p dead", 3)                                  # the mast
        wood(r, [(14, 17, 0.9), (30, 12, 1.4), (47, 10, 0.9)], "p dead", 5)                                 # the yard
        sail = r.poly([(16, 17), (45, 11), (44, 20), (47 + flap, 26), (42, 25), (41 + flap, 33), (37, 27), (34, 30), (31, 25), (27 - flap, 33), (24, 26), (20 + flap, 29), (18, 23)])
        r.lay(sail, "p bone", cut(0.42 + 0.22 * np.sin(r.xx * 0.55 - TAU * f / LOOP) - 0.012 * (r.yy - 14) + 0.1 * (noise(r.xx / 3.0, r.yy / 3.0, 6) - 0.5)))
        for x, y in ((24, 21), (38, 18), (40, 19)):
            r.lay(sail & (np.hypot(r.xx - x, (r.yy - y) * 0.8) < 1.6), "p dead", 0, line=False, inner=None, shadow=0)
        for a, b in (((29, 5), (49, 44)), ((29, 5), (8, 32))):                                              # stays, one of them slack
            r.stroke([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 3), b], "straw", 3)
        hull = r.poly([(2, 30), (13, 33), (14, 40), (30, 43), (46, 43), (57, 40), (54, 52), (47, 62), (12, 63), (6, 54), (3, 42)])
        lean = r.yy - 0.08 * (r.xx - 30)
        plank = np.floor(lean / 3.6)
        grain = noise(r.xx / 6.0 + plank * 9, r.yy / 1.2, 12) - 0.5
        r.lay(hull, "p bark", cut(0.56 - 0.012 * (r.yy - 36) - 0.007 * (r.xx - 24) + 0.24 * grain + 0.1 * (noise(plank, plank * 3, 4) - 0.5) - 0.3 * (lean % 3.6 < 0.9)))
        for pts in ([(1, 30), (14, 33.5)], [(14, 40), (30, 43.5), (47, 43.5), (58, 40)]):                      # the rails
            r.tube([(x, y, 1.5) for x, y in pts], "gilt" if pts[0][0] == 1 else "p dead", lambda t, u, a, b: 0.16 * (noise(a / 2.0, b, 8) - 0.5) - (0.12 if pts[0][0] == 1 else 0))
        hole = r.poly([(35, 50), (39, 47), (43, 49), (47, 48), (48, 53), (45, 58), (39, 59), (34, 55)])     # what she ran on to
        r.lay(hull & hole, "p dead", 0, inner=None, shadow=0)
        for pts in ([(38, 47), (37, 53), (38, 60)], [(43, 48), (43, 54), (42, 60)]):
            r.tube([(x, y, 1.0) for x, y in pts], "p bark", lift=-0.12)
        r.lay(r.poly([(5, 37), (11, 38), (11, 45), (5, 44)]), "gilt", cut(0.5 - 0.03 * (r.xx - 8)))          # the cabin's window
        r.lay(r.poly([(6, 38.5), (10, 39.2), (10, 44), (6, 43.2)]), "lamplight", 5 if swing(f, 0.1, 2) > -0.6 else 4, line=False, inner=None, shadow=0)
        r.stroke([(8, 38), (8, 44)], "gilt", 2)
        r.stroke([(5, 41), (11, 42)], "gilt", 2)
        for x, y in ((18, 47), (26, 48)):                                                                    # gun ports
            r.lay(r.poly([(x, y), (x + 4, y + 0.4), (x + 4, y + 4.4), (x, y + 4)]), "p dead", 0, inner=None, shadow=0)
            r.stroke([(x, y), (x + 4, y)], "p bark", 5)
        for x, n in ((15, 5), (22, 8), (31, 6), (50, 7), (54, 4)):                                           # weed on the rail
            r.tube([(x, 41, 0.9), (x + 1 + flap * 0.4, 41 + n / 2, 0.8), (x + flap * 0.6, 41 + n, 0.5)], "p moss", shadow=0)
        for x, y in ((9, 58), (13, 56), (16, 60), (25, 59), (29, 57), (49, 57)):
            r.tube([(x, y, 1.5)], "p bone", shadow=0)
            r.dot("p dead", 1, (x, y))
    low = pond(r, f, "p sand", "w lagoon", "sand", 33, ship, light=3.6, calm=0.9, deepen=1.7)
    ship(r)
    for k in range(-2, 50):                                          # the water laps at her
        y = 62 + 1.0 * math.sin(k * 0.7 + TAU * f / LOOP)
        if (k + 5 * f // LOOP) % 5:
            r.dot("w lagoon", 6, (6 + k, y))
    # washed up: a barrel, a gold cup of coins, an anchor half in the sand
    r.tube([(92, 58, 3.4), (96, 57.6, 4.4), (101, 57, 3.6)], "p bark", lambda t, u, a, b: -0.22 * (np.abs(t % 3.4 - 1.7) < 0.4) + 0.1 * (noise(t, u * 5, 4) - 0.5))
    for x in (93.6, 99):
        r.stroke([(x, 53.6), (x + 0.8, 57), (x, 61.4)], "iron", 4)
    r.stroke([(18, 70), (12, 78)], "iron", 4)
    r.tube([[(19, 69, 1.2), (12, 77, 1.4)], [(5, 74, 0.8), (7, 78, 1.3), (12, 78.4, 1.6), (18, 78, 1.3), (21, 74, 0.8)], [(14, 68, 0.9), (23, 71, 0.9)]], "iron", lift=0.06)
    for x, y in ((84, 77), (87, 78), (90, 77), (86, 76), (96, 75), (76, 78)):
        r.tube([(x, y, 1.2)], "gilt", lift=0.14, shadow=0)
        r.dot("gilt", 6, (x - 0.6, y - 0.6))
    stones(r, "p stone", ((104, 71, 10, 7), (108, 75, 7, 4), (30, 79, 9, 4)), 52)
    r.dot("p sand", 2, (40, 78), (60, 78), (70, 77), (102, 65), (62, 57), (78, 57))
    r.dot("p sand", 6, (33, 77), (55, 77), (66, 78), (84, 58))
    def after(out):
        glow(out, 8, 41, 11, (255, 200, 90), 0.36 + 0.07 * swing(f, 0.1, 2))
    return after


PONDS = {p.__name__: p for p in (river, lake, ocean, swamp, oasis, cave, deepwater, quicksand, crystal, lava, slime, void, radiant, ice, tar, jungle, wreck)}


def draw(water, frame):
    """The pond of a water as pixels, 80 rows of 112; frame 0..LOOP - 1."""
    r = Relief(W, H)
    after = PONDS[water](r, frame)
    r.tidy()
    out = r.picture()
    if after:
        after(out)
    return out


# ---- review sheets -----------------------------------------------------------------------------------------------------------

def paste(im, px, x, y, k):
    pic = Image.fromarray(np.ascontiguousarray(px), "RGBA").resize((px.shape[1] * k, px.shape[0] * k), Image.NEAREST)
    im.alpha_composite(pic, (x, y))


def sheets(path, names):
    import lily_fishing as fish
    made = {n: [draw(n, f) for f in range(LOOP)] for n in names}
    per_row, k = 3, 3
    rows = (len(names) + per_row - 1) // per_row
    im = Image.new("RGBA", (per_row * 740, rows * 420), (59, 67, 84, 255))
    d = ImageDraw.Draw(im)
    for i, n in enumerate(names):
        x, y = i % per_row * 740, i // per_row * 420
        paste(im, fish.scene(0, False, pond_px=made[n][0]), x + 10, y + 24, k)
        d.text((x + 14, y + 8), n.upper(), fill=(236, 226, 207, 255))
    im.save(os.path.join(path, "ponds_sheet.png"))
    k = 5
    im = Image.new("RGBA", (3 * (W * k + 12), len(names) * (H * k + 24)), (59, 67, 84, 255))
    d = ImageDraw.Draw(im)
    for i, n in enumerate(names):
        for f in range(3):
            paste(im, made[n][f * 4], f * (W * k + 12) + 6, i * (H * k + 24) + 18, k)
        d.text((8, i * (H * k + 24) + 4), n.upper(), fill=(236, 226, 207, 255))
    im.save(os.path.join(path, "ponds_close.png"))
    for n in names:
        rolls = []
        for px in made[n]:
            im = Image.new("RGBA", (W * 5, H * 5), (59, 67, 84, 255))
            paste(im, px, 0, 0, 5)
            rolls.append(im.convert("RGB"))
        rolls[0].save(os.path.join(path, n + ".gif"), save_all=True, append_images=rolls[1:], duration=140, loop=0)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    sheets(sys.argv[1], sys.argv[2:] or list(PONDS))
    print("wrote ponds_sheet.png and ponds_close.png in", sys.argv[1])
