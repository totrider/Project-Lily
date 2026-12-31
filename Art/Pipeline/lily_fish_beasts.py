"""The catches that are no ordinary fish: crabs, rays, squid, worms and what lives in lava, slime, crystal, light and nothing.
Same tools and rules as lily_fish.py, which draws the review sheet (python -I lily_fish.py <out.png> crab squid ...).
"""
import math

import numpy as np

from lily_fish import Body, body, eye, fin, fish, gill, mouth, scales, spines, tones
from lily_relief import curve, grown, noise


def gem(r, root, tip, w, mat):
    """A long crystal: three faces from its root to a cut point."""
    (x0, y0), (x1, y1) = root, tip
    L = math.hypot(x1 - x0, y1 - y0)
    tx, ty = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = ty, -tx
    if nx * -0.5 + ny * -0.8 < 0:                                     # n: the side toward the light
        nx, ny = -nx, -ny
    t, u = (r.xx - x0) * tx + (r.yy - y0) * ty, (r.xx - x0) * nx + (r.yy - y0) * ny
    wide = np.where(t < L * 0.68, w * (0.62 + 0.38 * np.clip(t / (L * 0.68), 0, 1)), w * np.clip((L - t) / (L * 0.32), 0, 1))
    m = (t >= 0) & (t <= L) & (np.abs(u) <= wide + 0.3)
    tone = np.where(u > wide * 0.28, 5, np.where(u > -wide * 0.4, 4, 2)) + (t > L * 0.68) * 1
    tone = np.where(np.abs(u - wide * 0.28) < 0.55, 6, tone)
    r.lay(m, mat, np.clip(tone, 1, 6).astype(int))


# ---- crabs -------------------------------------------------------------------------------------------------------------------
tones("crab", "8c1c14", "dc4830", "ff9c6c")
tones("crab low", "b0683c", "f0b078", "ffe4b0")


def claw(r, x, y, side, size, mat, tip=None):
    """A pincer held up, open at the top; side -1 left, 1 right."""
    r.tube([(x, y, size * 0.8), (x + side * 0.4, y - size * 0.6, size)], mat)
    for dx, bend, w in ((side * 0.75, side * 0.2, 0.5), (-side * 0.6, -side * 0.1, 0.34)):
        r.tube([(x + dx * size * 0.7, y - size, size * w), (x + dx * size * 1.15, y - size * 1.9, size * w * 0.8), (x + (dx * 0.5 + bend * 0) * size, y - size * 2.7, 0.5)], mat)
        if tip:
            r.dot(tip, 5, (x + dx * size * 0.5, y - size * 2.6), (x + dx * size * 0.6, y - size * 2.3))
    r.dot("tooth", 5, (x + side * size * 0.2, y - size * 1.5), (x, y - size * 1.9))


def legs(r, cx, cy, spread, mat, tip=4, drop=8):
    for s in (-1, 1):
        for i in range(3):
            a = cx + s * (spread * 0.62 + i * 0.6)
            b = cx + s * (spread + 3.2 - i * 1.0)
            r.tube([(a, cy + i * 0.8, 1.5), (b, cy - 1.6 + i * 2.6, 1.3), (b + s * (0.6 - i * 1.4), cy + drop * 0.55 + i * 1.6, 0.6)], mat, lift=-0.05)


def stalks(r, pts, mat, iris=None):
    for x, y, y1 in pts:
        r.tube([(x, y1, 0.9), (x, y + 1, 0.9)], mat)
        r.lay(np.hypot(r.xx - x, r.yy - y) < 2.3, "eye white", np.where(r.yy < y, 6, 5), inner=1, shadow=0)
        r.dot("ink", 1, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))
        r.dot("eye white", 6, (x, y))


@fish
def crab(r):                                         # both claws up and pinching the line, legs folded under, a bumpy shell, cross
    for side in (-1, 1):
        for x0, y0, x1, y1, x2, y2 in ((11, 27, 18.4, 25, 20.6, 32), (10, 30, 17, 30, 17.6, 37), (8, 32, 13, 34.4, 12, 40)):      # legs
            r.tube([(26 + side * x0, y0, 1.7), (26 + side * x1, y1, 1.5)], "crab", lift=-0.05)
            r.tube([(26 + side * x1, y1, 1.4), (26 + side * x2, y2, 0.6)], "crab", lift=-0.05)
        big = 1.0 if side < 0 else 0.86                               # short jointed arms, both claws on the line
        def at(x, y):
            return 26 + side * x, y
        r.tube([(*at(11, 25), 1.9), (*at(15, 20.6), 2.2)], "crab")
        r.tube([(*at(15, 19.8), 1.6), (*at(12.4, 14.4), 2.2)], "crab")
        r.tube([(*at(12, 13), 2.6 * big), (*at(9.4, 9), 4.2 * big), (*at(7.4, 6.6), 3.4 * big)], "crab")
        r.tube([(*at(10, 5.4), 2.0 * big), (*at(6.6, 1.4), 1.7 * big), (*at(1.6, 1.0), 0.6)], "crab")           # the upper finger
        r.tube([(*at(6, 8.6), 1.6 * big), (*at(3.4, 7), 1.2 * big), (*at(1.4, 4.4), 0.5)], "crab")              # the lower one
        r.dot("crab low", 5, at(2.4, 1.4), at(3.4, 1.4), at(2.2, 5.4))
        r.dot("tooth", 5, at(5, 4), at(4, 3))
    stalks(r, ((22, 16.6, 21), (30, 16.6, 21)), "crab")
    b = body(r, [(12.6, 24, 28), (15, 21.4, 31), (20, 19.6, 34), (26, 19, 35), (32, 19.6, 34), (37, 21.4, 31), (39.4, 24, 28)], "crab", "crab", "crab low", (-0.2, 0.52), (0.08, 0.08, 0.16), rough=0.05)
    r.tidy()
    for x, y in ((18, 23), (22, 22), (26, 21), (30, 22), (34, 23), (20, 25), (32, 25)):
        r.dot("crab", 6, (x, y))
        r.dot("crab", 2, (x + 1, y + 1))
    r.stroke([(15, 27), (20, 29.4), (32, 29.4), (37, 27)], "crab", 2)
    r.stroke([(22, 32), (24, 31), (28, 31), (30, 32)], "ink", 1)
    r.stroke([(19, 14), (22, 14)], "crab", 2)
    r.stroke([(20, 13), (24, 15)], "ink", 1)
    r.stroke([(32, 13), (28, 15)], "ink", 1)


tones("magma rock", "241c24", "4c3c44", "84706c")
tones("magma", "c02808", "ff7c10", "ffec60", "4c0c08")


def cracks(r, where, seed=2, thick=0.05, scale=4.0):
    n = noise(r.xx / scale, r.yy / scale, seed)
    c = where & (np.abs(n - 0.5) < thick)
    r.mat[c], r.tone[c] = r.id("magma"), np.where(np.abs(n - 0.5) < thick * 0.5, 6, 4)[c]


@fish
def ember_crab(r):                                   # its shell is a small volcano, running over; claws that glow at the tips
    legs(r, 27, 34, 11, "magma rock", drop=8)
    r.tube([(16, 32, 1.9), (11, 30, 1.8), (9.6, 26, 1.7)], "magma rock")
    r.tube([(38, 32, 1.8), (43, 30, 1.6), (44, 27, 1.5)], "magma rock")
    claw(r, 9.4, 24, -1, 4.6, "magma", "magma")
    claw(r, 44.4, 25, 1, 3.4, "magma", "magma")
    shell = r.poly([(13, 33), (17, 26), (21, 18), (23, 12), (26, 13), (29, 11.4), (32, 13), (34, 19), (38, 26), (41, 33), (36, 38), (27, 40), (18, 38)])
    n = noise(r.xx / 2.6, r.yy / 2.2, 5) - 0.5
    v = 0.62 - (r.xx - 27) * 0.026 - (r.yy - 26) * 0.012 + n * 0.7
    r.lay(shell, "magma rock", 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int))
    r.lay((np.hypot((r.xx - 27.5) / 5.2, (r.yy - 12.6) / 1.9) < 1), "magma", np.where(r.yy < 12.6, 6, 5), inner=0, shadow=0)
    for pts in ([(24, 13, 1.3), (22.6, 18, 1.2), (24, 22, 1.0), (22, 26, 0.7)], [(30, 13, 1.4), (32, 18, 1.2), (31, 24, 1.1), (33.6, 28, 0.7)], [(27, 13, 1.0), (27.4, 17, 0.6)]):
        r.tube(pts, "magma", lift=0.02, line=False)
    r.tidy()
    cracks(r, shell & (r.yy > 27) & (r.mat == r.id("magma rock")), 8, 0.05, 6.0)
    for x in (22, 32):
        r.lay(np.hypot(r.xx - x, r.yy - 30) < 2.5, "eye white", np.where(r.yy < 30, 6, 5), inner=1, shadow=0)
        r.dot("ink", 1, (x, 30), (x + 1, 30), (x, 31), (x + 1, 31))
        r.dot("eye white", 6, (x, 30))
    mouth(r, [(25, 35), (27, 36), (29, 35)])
    r.tube([(27.4, 13, 2.4), (27, 9.6, 1.6), (28, 6.6, 0.6)], "magma", lift=0.3, shadow=0)      # a tongue of fire out of the top


tones("skull", "9c8c7c", "e4dccc", "ffffff", "2c2430")
tones("tar crab", "2c2434", "5c4c68", "9c88a8")
tones("tar claw", "a83c08", "f08c20", "ffd878")


@fish
def skull_crab(r):                                   # it looks out through somebody else's eyes
    legs(r, 26, 32, 11, "tar crab", drop=9)
    r.tube([(15, 31, 1.8), (10, 29, 1.7), (9, 25, 1.6)], "tar crab")
    r.tube([(37, 31, 1.8), (42, 29, 1.6), (43, 26, 1.5)], "tar crab")
    claw(r, 8.6, 23, -1, 4.4, "tar claw", "tar claw")
    claw(r, 43.6, 24, 1, 3.4, "tar claw", "tar claw")
    r.tube([(26, 33, 6.6), (26, 34.6, 6.0)], "skull", flat=0.7)
    r.tube([(24.4, 19, 10.6), (27.6, 19, 10.6)], "skull", flat=0.8, lift=0.05)
    r.tidy()
    for x in (20.6, 31.4):                                           # sockets, and its own eyes in them
        d = np.hypot((r.xx - x) / 3.7, (r.yy - 22) / 3.9)
        r.lay(d < 1, "ink", 1, line=False, inner=None, shadow=0)
        rim = grown(d < 1) & ~(d < 1) & (r.yy > 22)
        r.tone[rim & (r.mat == r.id("skull"))] = 6
        r.lay(np.hypot(r.xx - x, r.yy - 22.4) < 1.6, "tar claw", np.where(r.yy < 22, 6, 5), line=False, inner=None, shadow=0)
        r.dot("ink", 1, (x, 22), (x, 23))
    r.dot("ink", 1, (26, 26), (25, 27), (27, 27), (25, 28), (27, 28))
    for x in range(21, 32, 2):
        r.stroke([(x, 34), (x, 37)], "ink", 2)
    r.stroke([(20, 33), (32, 33)], "skull", 2)
    r.stroke([(29, 9), (28, 12), (30, 14), (29, 17)], "ink", 2)       # an old crack
    r.dot("skull", 2, (31, 13), (16, 18), (17, 20), (36, 20))


# ---- arms and bells ------------------------------------------------------------------------------------------------------------
tones("squid", "983060", "ec7ca8", "ffd0dc")
tones("squid spot", "7c1c54", "c04888", "f890b8")


@fish
def squid(r):                                        # hangs by its point: a long hood, big round eyes, eight arms and two long ones
    fin(r, [(26, 9), (26, 20)], [(26, 4), (18, 8.6), (13.4, 13), (15, 17.4), (21, 21)], "squid", 5, notch=0.06)
    fin(r, [(28, 9), (28, 20)], [(28, 4), (36, 8.6), (40.6, 13), (39, 17.4), (33, 21)], "squid", 4, notch=0.06)
    for s, k in ((-1, 0), (1, 0.6)):                                  # the two long ones, with paddles
        r.tube([(27 + s * 4, 32, 0.9), (27 + s * 11, 37, 0.8), (27 + s * 9, 43, 0.8), (27 + s * 13, 47, 1.0), (27 + s * 13.4, 50, 1.8), (27 + s * 12, 52.4, 0.8)], "squid")
        r.dot("squid", 6, (27 + s * 13, 49), (27 + s * 13, 51))
    for i, x in enumerate((-6, 6, -4, 4, -1.8, 1.8)):
        w = math.copysign(1, x)
        L = (43, 42, 47, 46, 49, 48)[i]
        r.tube([(27 + x * 0.8, 31, 1.8), (27 + x * 1.3, 36, 1.6), (27 + x * 0.9 - w * 0.6, 41, 1.3), (27 + x * 1.3 + w, L, 0.6)], "squid", lambda t, u, xx, yy: 0.26 * ((np.abs(u) < 0.36) & (np.floor(t) % 3 == 0)))
    r.tube([(27, 5, 1.0), (27, 11, 4.4), (27, 19, 6.2), (27, 25, 6.0), (27, 28, 5.4)], "squid", lambda t, u, x, y: 0.16 * (noise(x / 2.0, y / 2.0, 3) - 0.5))
    r.tube([(24.6, 30, 5.0), (29.4, 30, 5.0)], "squid", lift=0.04)
    r.tidy()
    for x, y in ((25, 12), (29, 15), (24, 18), (28, 20), (31, 22), (24, 24), (28, 25)):
        r.dot("squid spot", 3, (x, y), (x + 1, y))
        r.dot("squid spot", 2, (x, y + 1))
    for x in (21, 33):
        eye(r, x, 30, 3, "gilded eye", (0, 0))
    r.dot("squid spot", 2, (26, 33), (27, 34), (28, 33))


tones("jelly", "5c3ca8", "a07ce4", "e0c8ff", "2c1c5c")
tones("jelly arm", "8c64cc", "c8a8f4", "fff0ff", "4c3088")
tones("jelly heart", "c84c9c", "ff94d0", "fff0fc")


@fish
def jellyfin(r):                                     # a wobbling bell with a frilled hem, its insides glowing, ribbons below
    for i, (x, L, w) in enumerate(((12, 41, 1.0), (17, 47, 1.2), (31, 46, 1.2), (36, 40, 1.0), (21.6, 44, 1.0), (27, 49, 1.0))):
        pts = [(x, 23, w)] + [(x + 1.9 * math.sin(q * 1.5 + i * 1.9), 23 + q * (L - 23) / 5, w * (1 - q / 7)) for q in range(1, 6)]
        r.tube(pts, "jelly arm", lift=0.05)
    for i, x in enumerate((20, 28)):                                 # two frilly ones in the middle
        r.tube([(x + 1.4 * math.sin(q * 1.3 + i * 2), 22 + q * 2.6, 2.4 - q * 0.3 + 0.7 * (q % 2)) for q in range(7)], "jelly heart", lambda t, u, a, b: 0.14 * (np.floor(t) % 2 == 0))
    bell = r.poly([(8, 24), (7.6, 17), (10, 10.6), (15, 6.4), (24, 4.6), (33, 6.4), (38, 10.6), (40.4, 17), (40, 24)])
    hem = (r.yy > 22) & (r.yy < 26.4 + 1.5 * np.cos((r.xx - 24) * 1.05)) & (np.abs(r.xx - 24) < 17)
    q = np.hypot((r.xx - 24) / 17, (r.yy - 24) / 20)
    v = 0.5 + 0.36 * (1 - q) - 0.013 * (r.xx - 24) - 0.012 * (r.yy - 12) + 0.24 * (q > 0.86)
    r.lay(bell | hem, "jelly", 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int))
    r.tidy()
    inner = np.hypot((r.xx - 24) / 8.4, (r.yy - 13.4) / 4.6)
    m = inner < 1
    r.mat[m], r.tone[m] = r.id("jelly heart"), np.where(inner < 0.5, 5, 3)[m]
    for x in (17, 21, 27, 31):                                       # ribs in the bell
        r.stroke([(24 + (x - 24) * 0.7, 18), (24 + (x - 24) * 1.5, 23)], "jelly", 5)
    edge = hem & (r.yy > 23.4 + 1.5 * np.cos((r.xx - 24) * 1.05))
    r.mat[edge], r.tone[edge] = r.id("jelly arm"), 5
    r.dot("jelly", 6, (13, 11), (14, 10), (15, 9), (16, 9), (12, 13), (12, 14), (17, 8))
    for x in (17, 29):
        r.dot("ink", 1, (x, 20), (x + 1, 20), (x, 21), (x + 1, 21))
        r.dot("eye white", 6, (x, 20))
    r.dot("ink", 1, (22, 21), (23, 22), (24, 22), (25, 21))


tones("gloop", "1c6c14", "58c028", "c4f878")
tones("gloop fin", "3c8c1c", "94e048", "f0ffb0")


@fish
def gloopfish(r):                                    # half fish, half drip: it cannot quite keep its shape
    fin(r, [(29, 19), (29, 26)], [(38, 13), (39.4, 18), (38.6, 23), (40, 28), (38, 33)], "gloop fin", 4, notch=0.12)
    for x, y, L in ((36.4, 33, 3), (39, 29, 5)):
        r.tube([(x, y, 1.0), (x, y + L, 1.4)], "gloop fin")
    r.tube([(19, 10, 2.2), (23, 7.4, 2.6), (26.6, 11, 2.0)], "gloop fin")
    b = body(r, [(5.6, 20, 27), (8, 14.6, 30), (14, 11, 32.4), (20, 11, 33), (26, 14.6, 30.4), (31, 19.6, 26.4)], "gloop", "gloop", "gloop fin", (-0.2, 0.55), (0.06, 0.06, 0.12), rough=0.2)
    for x, y0, y1, w in ((11, 30, 36, 1.4), (16, 32, 41, 1.7), (21, 32, 37, 1.3), (25, 30, 34, 1.1)):
        r.tube([(x, y0, w), (x, (y0 + y1) / 2, w * 0.7), (x, y1, w * 1.1)], "gloop", lift=0.05)
    r.tidy()
    for x, y, rad in ((21, 20, 2.4), (26, 24, 1.6), (18, 27, 1.7), (24, 16, 1.2)):       # bubbles inside it
        d = np.hypot(r.xx - x, r.yy - y)
        ring = (d < rad + 0.5) & (d > rad - 0.6)
        r.tone[ring & (r.yy >= y)], r.tone[ring & (r.yy < y)] = 5, 2
        r.dot("gloop", 6, (x - 1, y - 1))
    for x, y, rad in ((9.6, 14.4, 3.6), (16.4, 13, 4.2)):
        r.lay(np.hypot(r.xx - x, r.yy - y) < rad, "eye white", np.where(r.yy + r.xx < x + y + 1, 6, 5), shadow=0)
    r.dot("ink", 1, (8, 15), (9, 15), (8, 16), (9, 16), (17, 12), (18, 12), (17, 13), (18, 13), (17, 14), (18, 14))
    r.dot("eye white", 6, (8, 15), (17, 12))
    mouth(r, [(6, 23), (9, 25), (14, 25), (16, 23)])
    r.dot("gloop fin", 6, (8, 26), (9, 27), (10, 27))
    r.lay(np.hypot(r.xx - 16, r.yy - 45) < 1.4, "gloop", 5, shadow=0)


# ---- the deep ------------------------------------------------------------------------------------------------------------------
tones("angler", "241434", "543868", "9470a4", "100818")
tones("angler fin", "3c1838", "8c3c70", "d07ca0")
tones("lure", "b08808", "ffe040", "fffff0")


@fish
def anglerfish(r):                                   # nearly all mouth, needle teeth, warts, a lamp on a rod
    fin(r, [(37, 22), (37, 29)], [(46, 14.6), (45, 20), (44, 25.6), (45, 31), (46, 36)], "angler fin", 4, notch=0.4)
    spines(r, [(26, 14.6), (35, 19)], [(26, 8), (30, 8.6), (33.4, 11), (37, 14.6)], "angler fin", "angler")
    fin(r, [(29, 38), (35, 34)], [(31, 42.4), (35, 41), (38, 36.4)], "angler fin", 4, notch=0.4)
    b = body(r, [(8, 22, 34), (11, 16.4, 38), (17, 12.8, 40.6), (24, 12.8, 40.4), (31, 16.6, 37), (36, 21, 31), (39, 22.6, 29)], "angler", "angler", "angler", (-0.2, 0.5), (0.02, 0.06, 0.1), rough=0.2)
    gap = r.poly([(5, 24), (12, 22.6), (21, 25), (22.4, 29), (18, 34), (9, 36), (5, 33)])
    r.lay(gap, "mouth", np.where(np.hypot(r.xx - 17, r.yy - 29) < 4, 0, 1), inner=0, shadow=0)
    r.tube([(5, 32, 1.4), (8, 36.6, 2.2), (14, 37.6, 2.6), (20, 35, 2.4), (23, 31, 1.6)], "angler", lift=0.1)
    r.tidy()
    for x, y, L in ((6, 24, 5), (9, 24, 3), (12, 24, 6), (15, 24, 3), (18, 25, 4)):
        r.stroke([(x, y), (x, y + L)], "tooth", 6)
        r.dot("tooth", 4, (x + 1, y), (x + 1, y + 1))
    for x, y, L in ((7, 34, 4), (10, 35, 6), (13, 35, 3), (16, 34, 5), (19, 32, 3)):
        r.stroke([(x, y), (x, y - L)], "tooth", 6)
        r.dot("tooth", 4, (x + 1, y), (x + 1, y - 1))
    for x, y in ((26, 20), (30, 23), (27, 33), (32, 30), (23, 16), (34, 26)):
        r.dot("angler", 6, (x, y))
        r.dot("angler", 1, (x + 1, y + 1), (x, y + 1))
    eye(r, 17, 18.6, 2, "blue eye")
    fin(r, [(26, 26), (27, 31)], [(33.6, 25), (34.4, 29), (32, 33)], "angler fin", 5, notch=0.4)
    r.tube([(18, 13, 1.0), (16, 7, 0.8), (10.6, 4, 0.7), (6, 6, 0.6), (5, 9, 0.6)], "angler", lift=0.12)
    d = np.hypot(r.xx - 5, r.yy - 12)
    r.lay(d < 3.4, "lure", np.where(d < 1.5, 6, np.where(d < 2.6, 5, 4)), shadow=0)
    r.dot("lure", 5, (0, 12), (5, 17), (1, 8), (1, 16), (9, 16))
    lit = (np.hypot(r.xx - 5, r.yy - 12) < 12) & (r.mat == r.id("angler")) & (r.tone > 2)
    r.tone[lit] = np.minimum(r.tone[lit] + 1, 6)


tones("ray", "0c3c74", "2484c0", "78d8f0")
tones("ray low", "7ca4c8", "d4ecf8", "ffffff")
tones("ray light", "2cc8c0", "a4fff0", "ffffff")


def ray_form(r, top, cx, cy, wing, back, seed):
    """A ray from above, its near wing lifted: two curved wings about a ridge. Returns the mask."""
    up = curve([(cx - 15, cy + 1, 0), (cx - 9, cy - 5, 0), (cx - 1, cy - wing * 0.72, 0), (cx + 5, cy - wing, 0), (cx + 7, cy - wing * 0.6, 0), (cx + 9, cy - 4, 0), (cx + 15, cy, 0)], 10)
    dn = curve([(cx - 15, cy + 1, 0), (cx - 9, cy + 6, 0), (cx - 2, cy + back * 0.75, 0), (cx + 5, cy + back, 0), (cx + 7, cy + back * 0.6, 0), (cx + 9, cy + 4, 0), (cx + 15, cy, 0)], 10)
    m = r.poly([tuple(p[:2]) for p in up] + [tuple(p[:2]) for p in dn[::-1]])
    d = (r.yy - cy) / np.where(r.yy < cy, wing, back)
    v = np.where(d < 0, 0.62 + 0.36 * np.abs(d) ** 1.5 - 0.12 * np.exp(-(d * 5 + 1) ** 2), 0.74 - 0.62 * np.abs(d) ** 0.8) - 0.012 * (r.xx - cx) + 0.14 * (noise(r.xx / 2.4, r.yy / 2.4, seed) - 0.5)
    r.lay(m, top, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int))
    return m


@fish
def lantern_ray(r):                                  # wings like a cloak, rows of small lamps along their edges
    r.tube([(37, 24, 1.8), (44, 25, 1.2), (50, 22, 0.8), (54, 23.4, 0.5)], "ray")
    m = ray_form(r, "ray", 24, 23, 19, 17, 4)
    for y0, y1 in ((20.6, 17), (27, 30)):                             # the little horns at its mouth
        r.tube([(11, y0, 1.6), (6.4, (y0 + y1) / 2, 1.3), (4.4, y1, 0.7)], "ray", lift=0.08)
    r.tidy()
    deep = [m]
    for _ in range(4):
        deep.append(deep[-1] & ~grown(~deep[-1]))
    row = deep[2] & ~deep[3]                                          # a row of lamps just inside the edge
    ang = np.arctan2(r.yy - 23, r.xx - 25)
    last = None
    for q, y, x in sorted((ang[y, x], y, x) for y, x in zip(*np.nonzero(row))):
        if last is None or math.hypot(x - last[0], y - last[1]) >= 3.6:
            last = (x, y)
            r.dot("ray light", 6, (x, y))
    for x, y in ((18, 23), (22, 23), (26, 23), (30, 23), (24, 16), (27, 12), (24, 30), (27, 34), (20, 19), (20, 27), (30, 18), (30, 28)):
        r.dot("ray light", 6, (x, y))
        r.dot("ray", 5, (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
    for y in (18, 28):
        r.dot("ink", 1, (13, y), (14, y), (13, y + 1), (14, y + 1))
        r.dot("eye white", 6, (13, y))
    for x, y in ((50, 22), (54, 23), (45, 25)):
        r.dot("ray light", 6, (x, y))


tones("dune", "7c5424", "c89850", "f4d898")
tones("dune red", "9c2c14", "e46438", "ffb488")


@fish
def dune_ray(r):                                     # patterned like wind on sand, thorns down its back, a sting with a red tip
    r.tube([(37, 24, 2.2), (44, 26, 1.6), (50, 23, 1.2), (52, 17, 0.9), (50, 13, 0.7)], "dune", lambda t, u, x, y: -0.22 * (np.floor(t / 2) % 2))
    r.lay(r.poly([(48, 14), (52, 13.4), (49, 7)]), "dune red", np.where(r.xx < 50, 5, 3))
    m = ray_form(r, "dune", 24, 24, 15, 15, 6)
    r.tidy()
    d = np.hypot((r.xx - 12), (r.yy - 24) * 1.1) + 1.6 * noise(r.xx / 3.0, r.yy / 3.0, 3)
    rip = m & ~grown(~m) & (d % 4.4 < 1.0) & (d > 12)
    r.tone[rip] = np.maximum(r.tone[rip] - 1, 1)
    for x in range(17, 38, 4):
        r.dot("dune", 6, (x, 23), (x, 22))
        r.dot("dune", 1, (x + 1, 24), (x + 1, 23))
    for y in (19, 29):                                               # eyes on two humps, cross ones
        r.tube([(13.4, y, 2.9)], "dune", lift=0.1)
        r.lay(np.hypot(r.xx - 12.6, r.yy - y) < 1.9, "gilded eye", 5, inner=1, shadow=0)
        r.dot("ink", 1, (12, y), (12, y + 1), (12, y - 1))
    r.stroke([(10, 16), (15, 18)], "ink", 1)
    r.stroke([(10, 32), (15, 31)], "dune", 1)
    r.stroke([(8, 22), (7.4, 24), (8, 26)], "ink", 1)


tones("worm", "6c2c2c", "b86058", "f0a890")
tones("worm plate", "44302c", "806050", "c4a488")


@fish
def sandworm(r):                                     # rings of plates, a round mouth with circles of teeth
    pts = [(14, 16, 8.0), (22, 13.4, 7.6), (30, 15, 7.2), (35.6, 21, 6.6), (36.6, 29, 6.0), (40, 35, 5.0), (46, 36.4, 3.6), (50.6, 33.4, 2.0), (53, 29.6, 0.8)]
    def tex(t, u, x, y):
        q = t % 5
        return np.where(q < 1, -0.34, np.where(q < 2, 0.14, 0)) + 0.12 * (noise(x / 1.8, y / 1.8, 4) - 0.5)
    c = curve(pts, 6)
    for i in range(7, len(c) - 10, 5):                                 # bristles along its back
        tx, ty = c[i + 1][0] - c[i - 1][0], c[i + 1][1] - c[i - 1][1]
        n = math.hypot(tx, ty)
        x, y, w = c[i][0] + ty / n * c[i][2], c[i][1] - tx / n * c[i][2], c[i][2]
        r.tube([(x - ty / n, y + tx / n, 1.2), (x + ty / n * 2.6 + tx / n * 1.6, y - tx / n * 2.6 + ty / n * 1.6, 0.5)], "worm plate")
    r.tube(pts, "worm", tex)
    d = np.hypot((r.xx - 11) / 0.84, r.yy - 17)
    a = np.arctan2(r.yy - 17, (r.xx - 11) / 0.84)
    r.lay(d < 9.8, "worm plate", np.clip(4.6 - np.sin(a + 0.7) * 1.6 - np.cos(a) * 0.4, 1, 6).astype(int))
    r.lay(d < 7.4, "mouth", np.clip(4 - d * 0 - np.where(d < 5.4, 2, 0) - np.where(d < 3, 1, 0), 0, 6).astype(int), inner=0, shadow=0)
    r.tidy()
    for k, rad, L in ((14, 7.0, 2.2), (9, 4.4, 1.6)):
        for i in range(k):
            q = i / k * 2 * math.pi + 0.2
            for s in np.linspace(0, L, 5):
                r.dot("tooth", 6 if s < L * 0.6 else 5, (11 + (rad - s) * 0.84 * math.cos(q), 17 + (rad - s) * math.sin(q)))
    r.dot("ink", 1, (11, 17), (10, 17), (11, 16), (10, 16), (11, 18), (12, 17))


# ---- old ones ------------------------------------------------------------------------------------------------------------------
tones("naut shell", "a45c24", "ecb068", "fff0c8")
tones("naut stripe", "7c2c18", "c0603c", "f0a070")
tones("naut skin", "983c48", "e08478", "ffc8b0")


@fish
def nautiloid(r):                                    # a long banded cone, a hood, a knot of arms
    def tex(t, u, x, y):
        return 0.12 * (noise(t / 1.6, u * 2, 2) - 0.5) - 0.1 * (t % 4 < 0.9)
    m = r.tube([(20, 22, 7.8), (29, 21.6, 6.6), (39, 21, 4.4), (48, 20.4, 2.2), (53, 20, 0.7)], "naut shell", tex)
    for x in range(26, 53, 6):
        zig = (r.xx + np.abs(r.yy - 21) * 0.5 - x)
        r.swap(m & (zig > 0) & (zig < 3.0 - (x - 26) * 0.03), "naut shell", "naut stripe")
    for i, (y0, x1, y1, x2, y2) in enumerate(((17, 5, 12, 3, 8), (19, 4, 16, 1, 15), (27, 5, 32, 3, 36), (25, 3, 27, 1, 30), (21, 3, 20, 0, 21), (23, 5, 23.6, 2, 25), (26, 8, 32, 8, 37))):
        r.tube([(12, y0, 1.8), (x1 + 2, y1, 1.3), (x2 + 2, y2, 0.6)], "naut skin", lambda t, u, x, y: 0.2 * ((np.floor(t) % 2 == 0) & (u > 0)))
    r.tube([(14, 22, 6.6), (18, 22, 7.2)], "naut skin")
    hood = r.poly([(8.4, 18), (11, 13.4), (17, 12.4), (24, 14), (22, 18), (15, 18.4)])
    r.lay(hood, "naut stripe", np.where(r.yy < 14.4, 6, np.where(r.yy < 16.6, 5, 4)))
    r.tidy()
    for x, y in ((13, 15), (17, 14), (20, 16)):
        r.dot("naut shell", 5, (x, y), (x + 1, y))
    eye(r, 15.4, 22.4, 2, "gilded eye")


tones("plesio", "1c5c4c", "44a484", "a0e4bc")
tones("plesio low", "90a87c", "dcecb4", "fffff0")


@fish
def plesiosaur(r):                                   # a baby: big head on a swan's neck, four paddles, spots, a stub of a tail
    r.tube([(40, 28, 3.6), (47, 28, 2.4), (54, 24.6, 0.8)], "plesio")
    for pts in ([(38, 32, 2.6), (43, 37, 2.6), (48, 39.6, 1.0)], [(25, 34, 2.6), (30, 39.6, 2.6), (35, 42, 1.0)]):   # far paddles
        r.tube(pts, "plesio", lift=-0.16)
    r.tube([(24, 28, 6.6), (32, 27.6, 8.0), (40, 28.4, 5.2)], "plesio", lambda t, u, x, y: 0.1 * (noise(x / 2, y / 2, 3) - 0.5))
    r.tube([(23, 28, 5.8), (17, 24, 3.8), (15, 17, 3.0), (15, 11, 3.0)], "plesio")
    r.tube([(16.4, 9.4, 4.8), (10, 10.8, 3.6), (7.6, 11.6, 3.0)], "plesio")
    belly = ((r.yy > 31.6) & (r.xx > 19) & (r.xx < 42) & (r.yy < 37)) | ((r.xx < 20 + (r.yy - 24) * 0.5) & (r.yy > 15) & (np.abs(r.xx - np.interp(r.yy, [15, 18, 22, 25, 28, 31], [12.6, 12.4, 13, 14.6, 17.4, 20])) < 1.6))
    r.swap(belly, "plesio", "plesio low")
    low = belly & (r.mat == r.id("plesio low"))
    r.tone[low] = np.minimum(r.tone[low] + 2, 6)
    for pts in ([(24, 31, 2.8), (18, 36.6, 3.0), (12, 39.6, 1.0)], [(37, 31, 2.4), (33, 36.6, 2.4), (28, 39, 0.9)]):
        r.tube(pts, "plesio", lift=0.05)
    r.tidy()
    for x, y in ((26, 22), (30, 21), (34, 22), (28, 25), (32, 24), (37, 25), (23, 25), (41, 26), (17, 15), (16, 19), (19, 23)):
        r.dot("plesio", 1, (x, y))
        r.dot("plesio", 2, (x + 1, y))
    eye(r, 14, 9, 2, "gilded eye", (0, 0))
    mouth(r, [(5, 12), (8, 13), (12, 13)])
    r.dot("ink", 1, (6, 10))
    r.dot("trout pink", 5, (16, 12), (17, 12))


tones("bone", "9c98a8", "e8e4e0", "ffffff", "3c3448")
tones("wisp", "106c7c", "3cd4c4", "d0fff0")


@fish
def bonefish(r):                                     # skull, spine and ribs, and a small cold light where the eye was
    for x, h in ((19, 7.4), (23, 7.6), (27, 7), (31, 6), (35, 4.6), (39, 3)):
        r.tube([(x, 22, 0.8), (x + 1.4, 22 - h * 0.6, 0.7), (x + 3.4, 22 - h, 0.5)], "bone", shadow=0)
        r.tube([(x, 23, 0.8), (x + 1.4, 23 + h * 0.6, 0.7), (x + 3.4, 23 + h, 0.5)], "bone", lift=-0.12, shadow=0)
    r.tube([(15, 22.4, 1.5), (30, 22.4, 1.3), (44, 22.4, 1.1)], "bone", lambda t, u, x, y: -0.3 * (t % 4 < 1))
    for y1, x1 in ((13.6, 52), (17.6, 51.4), (22.4, 50.4), (27.2, 51.4), (31.4, 52)):
        r.tube([(43.4, 22.4, 1.0), ((43.4 + x1) / 2, (22.4 + y1) / 2 - (y1 - 22.4) * 0.12, 0.9), (x1, y1, 0.6)], "bone", shadow=0)
    r.tube([(13, 20, 6.6), (9, 20.6, 4.8), (6, 21.4, 3.2)], "bone", flat=0.6)
    r.tube([(5, 28, 1.3), (10, 29.6, 1.7), (16, 27, 1.9)], "bone")
    r.tidy()
    r.lay(np.hypot((r.xx - 11.6) / 2.9, (r.yy - 19) / 2.7) < 1, "ink", 1, line=False, inner=None, shadow=0)
    r.dot("wisp", 5, (11, 19), (12, 19), (11, 20), (12, 20), (11, 18))
    r.dot("wisp", 6, (11, 19))
    for x in (4, 6, 8, 10, 12):
        r.dot("bone", 6, (x, 25))
        r.dot("bone", 5, (x + 1, 27))
    r.stroke([(17, 16), (18.4, 20), (17, 25)], "bone", 2)
    r.stroke([(13, 14), (14, 16), (13, 17)], "bone", 2)


tones("oil", "14101c", "342c40", "6c6080", "08060c")
tones("oil a", "3c1c7c", "9c4ce0", "f0a8ff")
tones("oil b", "0c5c7c", "20c0c8", "a8fff0")
tones("oil c", "8c5c0c", "f0b830", "fff4a0")


@fish
def oilfin(r):                                       # black as tar, with a film of colours sliding over it
    def film(m, wave):
        q = (r.xx * 0.5 + r.yy * 0.9 + 3 * noise(r.xx / 5.0, r.yy / 4.0, 5) + wave) % 9
        for i, mat in enumerate(("oil a", "oil b", "oil c")):
            r.mat[m & (q >= i * 3) & (q < i * 3 + 3)] = r.id(mat)
        r.tone[m & (r.tone > 2)] -= 1
    f = fin(r, [(37, 20), (37, 26)], [(52, 9), (50, 15), (45, 20), (46, 25), (51, 31), (53, 38), (46, 34)], "oil a", 4, notch=0.3)
    film(f, 0)
    f = fin(r, [(16, 15), (32, 17)], [(19, 6), (24, 5), (29, 6.4), (34, 10), (37, 14.6)], "oil a", 4, notch=0.16)
    film(f, 3)
    f = fin(r, [(22, 31.6), (31, 29)], [(26, 39.6), (30, 38.6), (34, 34)], "oil a", 4, notch=0.2)
    film(f, 6)
    b = body(r, [(6, 22, 26), (9, 18.4, 29), (15, 15, 31.6), (23, 14.6, 32), (31, 17.4, 30), (38, 20.4, 26.6)], "oil", "oil", "oil", (-0.3, 0.5), (0.06, 0.08, 0.1))
    r.tidy()
    q = b.u * 3.4 + 0.8 * np.sin(r.xx * 0.3) + 1.6 * noise(r.xx / 5.0, r.yy / 3.0, 7)
    for i, mat in enumerate(("oil a", "oil b", "oil c")):
        s = b.mask & (b.k > 0.34) & (b.k < 0.97) & (np.abs(q - (-1.0 + i * 0.95)) < 0.24) & (b.u < 0.6)
        r.mat[s], r.tone[s] = r.id(mat), np.where(noise(r.xx / 3.0, r.yy * 0, i) > 0.5, 5, 3)[s]
    gill(b, 0.3, -0.5, 0.6, 1.8)
    eye(r, 12, 21, 1, "gilded eye")
    mouth(r, [(6, 26), (9, 27)], "oil", 0)
    f = fin(r, [(17, 26), (18, 29)], [(26, 27), (25, 31.6), (20, 33)], "oil a", 5)
    film(f, 1)


# ---- cave shrimp, sand, crystal ----------------------------------------------------------------------------------------------
tones("shrimp", "0c7c7c", "38d0c0", "c8fff0", "0c3c44")
tones("shrimp glow", "3cb878", "b8ff90", "ffffff")


@fish
def glow_shrimp(r):                                  # curled plates with light between them, feelers longer than itself
    for pts in ([(10, 14, 0.7), (4, 8, 0.6), (10, 3, 0.5), (22, 2, 0.5), (34, 4, 0.5)], [(10, 15, 0.7), (3, 12, 0.6), (3, 6, 0.5), (8, 1, 0.5)]):
        r.tube(pts, "shrimp", lift=0.12, shadow=0)
    for i in range(6):                                                # legs
        x = 13 + i * 3.6
        r.tube([(x, 22, 1.0), (x - 1.6, 26.6, 0.8), (x - 3.6, 29.6 - (i > 3) * 1.0, 0.5)], "shrimp", lift=-0.05)
    fin(r, [(33, 33), (36, 34)], [(24, 34), (25, 37.6), (28.6, 40.4), (33, 41.6), (36.6, 40)], "shrimp", 5, notch=0.2)
    def plates(t, u, x, y):
        q = (t - 11) % 4.6
        return np.where(t < 11, 0, np.where(q < 1.1, -0.36, np.where(q < 2.2, 0.16, 0)))
    m = r.tube([(8, 17, 3.0), (14, 16.4, 5.2), (21, 15.6, 5.8), (28, 17, 5.8), (33.6, 22, 5.2), (35.6, 28, 4.2), (35, 33.6, 2.8)], "shrimp", plates)
    r.tube([(12, 13.4, 1.6), (4, 11.6, 0.6)], "shrimp", lift=0.1)       # its beak
    r.tidy()
    for x, y in ((18, 19), (22, 19), (26, 20), (29, 23), (31, 27), (31, 31)):
        r.dot("shrimp glow", 6, (x, y), (x + 1, y))
        r.dot("shrimp glow", 4, (x, y + 1), (x + 1, y + 1), (x - 1, y), (x + 2, y))
    r.stroke([(15, 12), (17, 16), (15, 20)], "shrimp", 2)
    r.lay(np.hypot(r.xx - 9.4, r.yy - 15.4) < 2.5, "ink", np.where(r.yy < 15, 3, 1), inner=1, shadow=0)
    r.dot("eye white", 6, (8, 14), (9, 14), (8, 15))


tones("skink", "7c5010", "d0982c", "ffe088")
tones("skink low", "b08c54", "f0dca4", "fffff0")
tones("skink band", "4c2c10", "84541c", "bc8c44")


@fish
def sandfish(r):                                     # a smooth lizard shaped like a fish: shovel nose, little legs, dark bands
    for x, y in ((38, 28), (19, 29)):
        r.tube([(x, y - 2, 1.7), (x + 3.4, y + 2, 1.4), (x + 1, y + 5, 1.1)], "skink", lift=-0.12)
    b = body(r, [(4, 24, 25.6), (8, 21, 28), (14, 18.6, 30), (22, 17.6, 30.6), (31, 18, 30), (39, 19.8, 28), (47, 21, 25.4), (54, 21, 22.4)], "skink", "skink", "skink low", (-0.2, 0.34), (0.06, 0.06, 0.2))
    r.tidy()
    for i, k in enumerate(np.arange(0.24, 0.98, 0.09)):
        s = b.mask & (np.abs(r.xx - b.at(k, 0)[0] + (r.yy - 22) * 0.3) < 1.2 - 0.6 * k) & (b.u < 0.1 + 0.1 * (i % 2)) & (b.u > -0.95)
        r.mat[s], r.tone[s] = r.id("skink band"), np.where(b.u < -0.4, 4, 3)[s]
    scales(b, 0.2, 0.9, 0.3, 4)
    for x, y in ((15, 29), (34, 28)):                                  # near legs with toes
        r.tube([(x, y - 2, 2.0), (x - 3, y + 2.6, 1.6), (x + 0.4, y + 6, 1.2)], "skink", lift=0.06)
        for d in (-3, -1, 1):
            r.stroke([(x + 0.4, y + 6.6), (x + d, y + 8)], "skink low", 5)
    eye(r, 11.4, 22.4, 1, "gilded eye")
    mouth(r, [(5, 26), (9, 26), (13, 26)])
    r.dot("ink", 1, (6, 23))


tones("cry", "3c78c0", "8cd0f4", "f4ffff", "1c3c74")
tones("cry pink", "8c44b0", "e09cec", "fff0ff", "44205c")


def facets(r, m, seed, size=5.0, lift=0.0, mat=None):
    """Cut a form into flat faces: each takes one tone, their edges a bright line."""
    g = np.random.RandomState(seed)
    ys, xs = np.nonzero(m)
    n = max(4, int(m.sum() / size ** 2))
    pick = g.choice(len(ys), n, replace=False)
    d = np.stack([np.hypot(r.xx - xs[i], r.yy - ys[i]) for i in pick])
    near = d.argmin(0)
    cy, cx = ys.mean(), xs.mean()
    for i in range(n):
        f = m & (near == i)
        if f.any():
            v = 3.8 + lift - (ys[pick[i]] - cy) * 0.18 - (xs[pick[i]] - cx) * 0.06 + g.uniform(-1, 1)
            r.tone[f] = int(np.clip(round(v), 2, 6))
    e = m & (np.roll(near, 1, 1) != near) & np.roll(m, 1, 1)
    r.tone[e] = np.minimum(r.tone[e] + 1, 6)


@fish
def crystal_guppy(r):                                # cut like a gem, with fins of long crystals
    def shards(root, tips, mat, w):
        for x, y in tips:
            gem(r, root, (x, y), w, mat)
    shards((29, 23), ((44, 13), (47, 20), (47, 27), (43, 34)), "cry pink", 2.4)
    shards((22, 17), ((20, 6), (27, 5), (33, 9)), "cry pink", 2.4)
    shards((22, 29), ((23, 38), (29, 36)), "cry pink", 2.0)
    m = r.poly([(5, 23), (9, 18), (15, 14.4), (23, 14), (29, 18), (33, 22), (33, 25), (28, 29), (21, 32.4), (14, 31), (8, 27)])
    r.lay(m, "cry", 4)
    facets(r, m & ~grown(~m, 0), 5, 4.6)
    r.dot("eye white", 6, (13, 16), (14, 16), (12, 17), (13, 15), (13, 17))
    eye(r, 12, 21, 1, "blue eye")
    mouth(r, [(6, 25), (8, 26)], "cry", 0)
    gem(r, (18, 26), (28, 29), 2.4, "cry pink")
    for x, y in ((40, 7), (3, 13)):
        r.dot("eye white", 6, (x, y), (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))


tones("turtle", "1c5c2c", "4ca044", "a8e07c")
tones("geode", "4c3c34", "8c7458", "ccb48c")
tones("agate", "a8642c", "f0c078", "fff4d0")


@fish
def geode_turtle(r):                                 # the shell is a broken geode: rough stone, bands of agate, crystals inside
    r.tube([(43, 33, 2.0), (50, 35, 0.8)], "turtle")
    for x in (39, 21):
        r.tube([(x, 33, 3.0), (x + 2, 39, 2.8)], "turtle", lift=-0.16)
    for root, tip, w, mat in (((25, 20), (19, 7), 3.0, "cry pink"), ((29, 20), (28, 2), 3.6, "cry"), ((33, 20), (36, 5), 3.2, "cry pink"), ((22, 21), (13.4, 13), 2.2, "cry"), ((37, 21), (43, 11), 2.4, "cry"), ((31, 21), (32, 10), 2.4, "cry"), ((26, 21), (24, 12), 2.0, "cry pink")):
        gem(r, root, tip, w, mat)
    shell = r.poly([(13, 29), (13.6, 22), (17, 17.6), (21, 19), (25, 17.4), (29, 19), (33, 17.4), (37, 19), (41, 17.6), (45, 22), (46, 29), (43, 34), (30, 36), (17, 34)])
    n = noise(r.xx / 2.2, r.yy / 2.0, 3) - 0.5
    r.lay(shell, "geode", 1 + np.floor(np.clip(0.66 - (r.yy - 25) * 0.03 - (r.xx - 29) * 0.008 + n * 0.6, 0, 0.999) * 6).astype(int))
    for x in (43, 17):                                                 # near legs
        r.tube([(x - 1, 33, 3.6), (x, 38, 3.4), (x - 1, 41, 3.0)], "turtle")
        for d in (-3, -1, 1):
            r.dot("tooth", 5, (x + d - 1, 43))
    r.tube([(17, 29, 3.6), (12, 24, 3.6)], "turtle")
    r.tube([(10, 20, 5.4), (6.4, 21.4, 4.0)], "turtle")
    r.tidy()
    band = shell & (r.mat == r.id("geode"))
    top = 21.5 + 1.0 * np.sin(r.xx * 0.7)
    for lo, hi, mat, t in ((-1, 0.6, "agate", 6), (0.6, 1.6, "agate", 3), (1.6, 2.6, "agate", 5), (2.6, 3.4, "cry", 4)):
        q = 24.4 - (r.yy - 0) + 0.9 * np.sin(r.xx * 0.5) - 0.02 * (r.xx - 29) ** 2 * 0.2
        s = band & (q > lo - 1.0) & (q < hi - 1.0 + 0.4)
        r.mat[s], r.tone[s] = r.id(mat), t
    for x, y in ((13, 17), (15, 24), (13, 27), (42, 38), (17, 38)):
        r.dot("turtle", 2, (x, y), (x + 1, y))
    eye(r, 8, 20, 2, "gilded eye")
    mouth(r, [(3, 23), (6, 24), (10, 24)])


# ---- void and light ------------------------------------------------------------------------------------------------------------
tones("null", "000000", "05020a", "0c0616", "7c34d8")
tones("null rim", "4c1c94", "9c4cf0", "f0c8ff", "2c0c5c")


@fish
def nullfish(r):                                     # a hole in the shape of a fish; its edge burns violet and comes loose behind
    b = Body(r, [(6, 22.4, 25), (9, 19, 28), (15, 15.6, 31.4), (22, 15.4, 31.6), (30, 19, 28), (35, 21.6, 25.6)])
    m = b.mask | r.poly([(33, 21.6), (45, 12), (42, 19), (40.6, 23.6), (42, 28), (45, 35), (33, 26)]) | r.poly([(16, 17), (21, 8.6), (24, 9.4), (29, 18)]) | r.poly([(19, 30), (24, 37.6), (29, 28)])
    r.lay(grown(m), "null rim", 4, inner=0)
    r.lay(m, "null", 1, line=False, inner=None, shadow=0)
    edge = grown(m) & ~m
    lit = noise(r.xx / 3.0, r.yy / 3.0, 4)
    r.mat[edge], r.tone[edge] = r.id("null rim"), np.where(lit > 0.62, 6, np.where(lit > 0.4, 5, 3))[edge]
    g = np.random.RandomState(6)
    for _ in range(26):                                                # specks that come loose
        x = g.uniform(30, 54)
        y = 23.6 + g.normal(0, 5 + (x - 30) * 0.24)
        if not grown(m)[int(np.clip(y, 0, r.h - 1)), int(x)]:
            r.dot("null rim", int(g.choice((3, 4, 5, 6))), (x, y), *([(x + 1, y)] if g.rand() < 0.3 else []))
    r.stroke([(11, 22), (14, 21)], "eye white", 6)                      # one slit of an eye
    r.dot("null rim", 5, (10, 22), (15, 21), (12, 23))
    for x, y in ((22, 20), (27, 25), (18, 28), (24, 29)):               # very far away
        r.dot("null rim", 2, (x, y))
    r.dot("eye white", 4, (20, 24))


tones("eater", "1c1048", "4c2c94", "9c74e4", "0c0624")
tones("eater fin", "4c1c80", "a04cd0", "f0b0f0")
tones("sky in", "04020c", "10082c", "2c1c5c", "04020c")


@fish
def star_eater(r):                                   # a round thing with a sky in its belly and more going in
    fin(r, [(37, 21), (37, 28)], [(46, 13), (45, 18.6), (44, 24.4), (45, 30), (46, 36)], "eater fin", 4, notch=0.3)
    fin(r, [(20, 8.6), (32, 13)], [(22, 3), (26, 2.6), (30.4, 4.6), (34, 9)], "eater fin", 4, notch=0.3)
    fin(r, [(22, 41), (31, 37)], [(25, 46), (29, 45), (33.4, 40)], "eater fin", 4, notch=0.3)
    r.tube([(22, 24.6, 16.4), (24, 24.6, 16.0)], "eater", lambda t, u, x, y: 0.12 * (noise(x / 2.4, y / 2.4, 5) - 0.5), lift=0.02)
    d = np.hypot((r.xx - 15) / 0.86, r.yy - 26)
    r.lay(d < 12, "eater fin", np.where(r.yy + r.xx < 38, 5, 3), inner=1, shadow=0)
    m = d < 10.2
    r.lay(m, "sky in", np.where(d < 6, 1, 2), line=False, inner=None, shadow=0)
    neb = noise(r.xx / 3.4, r.yy / 3.0, 11)                              # a cloud of light in there
    a = np.arctan2(r.yy - 26, (r.xx - 15) / 0.86)
    arm = np.cos(2 * a - d * 0.62) * 0.5 + (neb - 0.5) * 0.8 - np.abs(d - 4) * 0.05
    for lo, mat, t in ((0.12, "eater", 3), (0.3, "eater", 5), (0.46, "eater fin", 5)):
        s = m & (arm > lo) & (d < 9)
        r.mat[s], r.tone[s] = r.id(mat), t
    r.dot("lure", 6, (15, 26), (14, 26), (15, 25), (15, 27), (16, 26))
    for x, y, t in ((10, 21, 6), (19, 20, 5), (21, 29, 6), (9, 31, 5), (15, 33, 6), (13, 18, 5), (7, 26, 6), (18, 35, 4), (20, 24, 6)):
        r.dot("eye white", t, (x, y))
    r.tidy()
    for q in np.linspace(0.5, 5.8, 13):                                  # small teeth round the rim
        x, y = 15 + 10.6 * 0.86 * math.cos(q), 26 + 10.6 * math.sin(q)
        r.dot("tooth", 6, (x, y), (15 + 9.4 * 0.86 * math.cos(q), 26 + 9.4 * math.sin(q)))
    eye(r, 22, 12, 2, "gilded eye")
    fin(r, [(29, 25), (30, 31)], [(37, 24), (38, 29), (35, 34)], "eater fin", 5, notch=0.3)
    for x, y, big in ((1, 20, 1), (3, 34, 0), (0, 28, 0)):               # stars on their way in
        r.dot("lure", 6, (x + 1, y), *([(x, y), (x + 2, y), (x + 1, y - 1), (x + 1, y + 1)] if big else []))


tones("sun", "c86c08", "ffc428", "fff8a0")
tones("sun flame", "a82808", "f86c18", "ffd858")


@fish
def sunfish(r):                                      # a small sun: tongues of flame all round, a warm heart, a pleased face
    cx, cy = 21, 24
    for i in range(16):
        a = i / 16 * 2 * math.pi + 0.2
        if abs(a - math.pi) < 0.42:
            continue
        L = (8.4 if i % 2 else 5.6) * (1.2 if math.cos(a) > 0 else 0.8)
        bend = a + 0.34 * (1 if math.sin(a) < 0 else -1) * (0.4 + 0.6 * abs(math.sin(a)))
        r.tube([(cx + 11 * math.cos(a), cy + 11 * math.sin(a), 2.6), (cx + (12 + L * 0.55) * math.cos((a + bend) / 2), cy + (12 + L * 0.55) * math.sin((a + bend) / 2), 1.8), (cx + (12 + L) * math.cos(bend), cy + (12 + L) * math.sin(bend), 0.5)], "sun flame", lambda t, u, x, y: -0.05 * t + 0.2, shadow=0)
    fin(r, [(33, 21), (33, 27)], [(49, 10), (47, 16), (43.6, 20.6), (47, 24), (43.6, 27.6), (47, 32), (49, 38)], "sun flame", 5, notch=0.45)
    r.tube([(cx, cy, 12.8)], "sun", lambda t, u, x, y: 0.12 + 0.18 * (noise(x / 3, y / 3, 2) - 0.5), flat=0.7)
    r.tidy()
    b = np.hypot(r.xx - cx, r.yy - cy)
    for rad in (9.6,):
        a = np.arctan2(r.yy - cy, r.xx - cx)
        s = (np.abs(b - rad - 0.9 * np.sin(a * 8)) < 0.6) & (r.xx > cx - 2)
        r.tone[s] = np.maximum(r.tone[s] - 1, 2)
    eye(r, 14.6, 21, 2, "sun flame")
    r.stroke([(12, 17), (16, 17)], "sun", 1)
    mouth(r, [(9, 26), (11, 28), (14, 28), (16, 27)])
    r.dot("sun flame", 4, (17, 24), (18, 24), (17, 25), (18, 25))
    fin(r, [(22, 24), (23, 28)], [(30.6, 22), (31.6, 26), (29.4, 30.6), (25, 32)], "sun flame", 5, notch=0.35)


tones("seraph", "bc8c30", "fce090", "fffff0")
tones("seraph wing", "98a4d0", "ecf0ff", "ffffff", "5c5c90")
tones("halo", "b87c08", "ffd838", "ffffc8")


@fish
def seraph_fish(r):                                  # feathered wings, a halo, a tail like silk
    def wing(root, spread, mat="seraph wing", lift=0.0):
        for row, (k, w) in enumerate(((1.0, 1.7), (0.62, 1.6), (0.34, 1.5))):       # long feathers, then two rows over them
            for x, y in spread:
                tx, ty = root[0] + (x - root[0]) * k, root[1] + (y - root[1]) * k
                r.tube([(*root, w * 0.8), (root[0] + (tx - root[0]) * 0.6, root[1] + (ty - root[1]) * 0.64 - 0.8, w), (tx, ty, 0.5)], mat, lift=lift + row * 0.04)
    wing((27, 20), ((35, 4), (40, 6), (43.6, 10), (45, 14.6)), lift=-0.18)                    # the far one
    fin(r, [(37, 23), (37, 28)], [(53, 14), (51, 19), (46, 23.4), (47, 28), (52, 33), (55, 39), (47, 36)], "seraph wing", 5, notch=0.3)
    fin(r, [(21, 33), (29, 32)], [(24, 41), (28.6, 40), (32, 36)], "seraph wing", 5)
    b = body(r, [(6, 24.4, 27.6), (9, 21, 30.6), (15, 18, 33), (23, 17.6, 33.4), (31, 20.4, 31), (38, 23.4, 27.6)], "seraph", "seraph", "seraph wing", (-0.2, 0.5), (0.06, 0.1, 0.16))
    r.tidy()
    scales(b, 0.36, 0.95, 0.4)
    gill(b, 0.29, -0.5, 0.6, 1.8)
    eye(r, 12, 23.6, 1, "blue eye")
    mouth(r, [(6, 28), (8, 29), (10, 28)])
    r.dot("trout pink", 5, (14, 27), (15, 27))
    wing((21, 25), ((23, 5), (28.4, 6), (33, 9.4), (36.4, 14), (37.6, 19)))
    d = np.hypot((r.xx - 12) / 7.4, (r.yy - 11) / 2.7)
    ring = (d < 1.12) & (np.hypot((r.xx - 12) / 5.4, (r.yy - 11) / 1.1) > 1)
    r.lay(ring, "halo", np.where(r.yy < 10, 6, np.where(r.xx < 12, 5, 4)), shadow=0)


# ---- ice and fire ----------------------------------------------------------------------------------------------------------------
tones("whale", "4c5c80", "8ca0c4", "d0dcf0")
tones("whale low", "a4b0cc", "ecf2fc", "ffffff")
tones("tusk", "a0803c", "f0dca4", "fffff0")


@fish
def narwhal(r):                                      # a calf: round brow, a twisted tusk, dapples, a broad curled tail, a puff of breath
    r.tube([(13, 22, 1.7), (8.4, 12, 1.2), (5.6, 3, 0.5)], "tusk", lambda t, u, x, y: -0.42 * ((t + u * 1.4) % 3 < 1))
    m = r.poly([(43, 27), (47, 19), (51, 14), (57, 12.4), (55, 17), (52.6, 21), (56, 23), (58, 27), (53, 27.6), (48, 29)])
    r.lay(m, "whale", np.where(r.yy < 17, 5, np.where(r.yy < 22, 4, 3)))
    r.stroke([(47, 24), (51, 17), (55, 14)], "whale", 2)
    b = body(r, [(8.6, 25, 33), (10.6, 20.6, 36), (15, 17, 38.4), (22, 15.6, 40), (30, 17, 39), (38, 21, 35), (43.6, 24.4, 30.6), (46, 25, 29.4)], "whale", "whale", "whale low", (-0.2, 0.3), (0.04, 0.04, 0.2), rough=0.1)
    r.tidy()
    g = np.random.RandomState(8)
    for _ in range(30):
        x, y = b.at(g.uniform(0.3, 0.97), g.uniform(-0.9, 0.1))
        r.dot("whale", 2, (x, y), *([(x + 1, y)] if g.rand() < 0.5 else []))
    eye(r, 15.6, 27, 2, "blue eye")
    mouth(r, [(9, 32), (12, 33.6), (16, 33), (18, 31)])
    r.dot("trout pink", 5, (18, 28), (19, 28), (18, 29), (19, 29))
    r.tube([(24, 34, 2.8), (28, 40, 2.4), (33, 43, 0.9)], "whale", lift=0.04)
    r.stroke([(23, 16), (25, 16)], "ink", 2)
    for x, y in ((24, 12), (22, 9), (26, 9), (20, 7), (28, 7), (24, 7), (19, 10), (29, 10)):
        r.dot("eye white", 6, (x, y))
        r.dot("whale low", 4, (x, y + 1))


@fish
def lava_eel(r):                                     # crusts of rock over something molten, a mane of fire
    pts = [(12, 14, 6.0), (18, 16, 5.6), (21, 22, 5.0), (19, 29, 4.8), (22, 36, 4.8), (30, 39, 4.6), (38, 35, 4.0), (42, 28, 3.2), (48, 24, 2.4)]
    c = curve(pts, 8)
    for i in range(6, len(c) - 4, 5):
        tx, ty = c[i + 1][0] - c[i - 1][0], c[i + 1][1] - c[i - 1][1]
        n = math.hypot(tx, ty)
        ox, oy, w = ty / n, -tx / n, c[i][2]
        L = 5.6 if i < 30 else 4.2
        r.tube([(c[i][0] + ox * (w - 1), c[i][1] + oy * (w - 1), 2.0), (c[i][0] + ox * (w + L * 0.5) + 0.6, c[i][1] + oy * (w + L * 0.5), 1.3), (c[i][0] + ox * (w + L) + 1.6, c[i][1] + oy * (w + L) - 1.2, 0.5)], "magma", lambda t, u, x, y: 0.25 - 0.05 * t, shadow=0)
    fin(r, [(47, 22), (48, 26)], [(54, 12), (53, 17), (55.6, 21), (53, 24.6), (55, 31), (50, 30)], "magma", 5, notch=0.45)
    m = r.tube(pts, "magma rock", lambda t, u, x, y: 0.4 * (noise(x / 2.2, y / 2.2, 6) - 0.5) + 0.04)
    r.tube([(8, 20.6, 1.8), (12, 21.6, 2.2), (16, 20.6, 1.8)], "magma rock", lift=0.05)
    r.tidy()
    rock = m & (r.mat == r.id("magma rock")) & ~((r.xx < 17) & (r.yy < 20))
    cracks(r, rock & ~grown(~m), 12, 0.055, 4.4)
    r.stroke([(6, 18), (10, 19), (15, 19)], "magma", 5)
    for x in (7, 9, 11, 13):
        r.dot("tooth", 6, (x, 18), (x + 1, 20))
    eye(r, 11, 12.4, 2, "lure")
    r.stroke([(8, 9), (14, 10)], "magma rock", 0)
    r.dot("magma", 6, (6, 14), (7, 14))
