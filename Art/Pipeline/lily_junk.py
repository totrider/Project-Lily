"""Space junk (Design/meteors.md, 'Ideas'): things that fall out of orbit, and what is in them. A review sheet, nothing in the game.
Every one is a list of parts (lily_solid), so it can tumble, lie as it fell, and come apart one part at a time.
Usage: python -I lily_junk.py <out_dir>        -> space_junk.png, space_junk.gif
"""
import functools
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_bomb as lb
import lily_meteor as lm
from lily_relief import Relief, noise, ramp
from lily_solid import Part, at, ball, both, box, disc, egg, half, join, less, melt, render, ring, rod, rods, spun

ramp("j foil", "46240a", "6e3c10", "a4641a", "d49628", "f0c044", "fce488", "fffbe0")
ramp("j steel", "1e2030", "343a50", "535e78", "7c8aa2", "a8b6c6", "d4dee6", "ffffff")
ramp("j dark", "0c0c16", "181a28", "262a3c", "383e54", "525a72", "7c869c", "c0c8d6")
ramp("j white", "343c58", "6e7a98", "98a6c0", "c2cede", "dee6f0", "f4f8fc", "ffffff")
ramp("j cell", "0c1238", "18225c", "20347e", "2c4ea8", "4674d4", "7ca8f4", "d4ecff")
ramp("j red", "320a18", "68142a", "9c2030", "cc3a38", "e8604c", "f89478", "ffdcc8")
ramp("j soot", "0e0a10", "1c161c", "2c242a", "42363a", "5e4e4e", "84706a", "b4a094")
ramp("j glass", "0a1430", "122452", "1c3c74", "2c6096", "4c94bc", "94d0e0", "f4ffff")
ramp("j visor", "4a1e0c", "7c3a10", "b0641c", "dc9830", "f8cc58", "fff0a8", "ffffff")
ramp("j copper", "38140e", "642a1a", "984828", "c8703c", "e89c60", "fcccA0".lower(), "fff2e0")
ramp("j straw", "3c2c20", "645038", "8c7850", "b49e6c", "d6c490", "f0e4bc", "fffcec")
ramp("j violet", "1e1838", "3a2c60", "584488", "7c66ac", "a48ccc", "ccb8e6", "f4ecff")
ramp("j blue", "101c3c", "1e3468", "2e5290", "4a7ab4", "76a6d4", "acd0ee", "ecf8ff")
ramp("j slab", "02020a", "08080f", "0e0f1a", "161827", "222639", "3a4260", "98a8d8")
ramp("j leaf", "0e2c1c", "1a4e2a", "2a7436", "46a044", "78c858", "b4e87c", "ecffc0")
ramp("j clay", "3e180e", "742e18", "a44826", "cc6a38", "e8925a", "f8bc8c", "ffe6cc")
ramp("j tan", "3a2618", "6a4a2e", "98704a", "c09a6c", "dcbe90", "f0dcb8", "fff6e4")
ramp("j orange", "40160a", "7c3010", "b85218", "ea7c28", "fca44c", "fcca84", "fff0d4")


def scorch(q, axis=1, high=0.0, reach=8.0, seed=3, to="j soot", lift=0.0):
    """How the fire of the way down ate into it from one end."""
    n = noise(q[:, 0] / 3.4 + q[:, 2] / 5, q[:, 1] / 4.4 - q[:, 2] / 4, seed) + 0.45 * noise(q[:, 0] / 1.5, q[:, 1] / 1.7 + q[:, 2] / 2, seed + 1)
    return ((high - q[:, axis]) / reach + (n - 0.72) * 1.5 > 0, to, lift)


# ---- the large ones ---------------------------------------------------------------------------------------------------------------

def satellite():
    """Crumpled gold foil, a bent dish, one wing torn half off."""
    def cells(q, v):
        gx, gy = np.abs((q[:, 0] + 50) % 6.4 - 3.2), np.abs((q[:, 1] + 50) % 5.8 - 2.9)
        line = (gx > 2.75) | (gy > 2.45)
        glint = np.abs((q[:, 0] + q[:, 1] * 0.8 + 90) % 19 - 9) < 1.6
        rim = (np.abs(q[:, 0]) > 11.9) | (np.abs(q[:, 1]) > 8.1)
        out = np.abs(noise(q[:, 0] / 5, q[:, 1] / 5, 8)) < 0.13                      # a dead cell or two
        return [(line, "j straw", 0.0), (glint & ~line, None, 0.17), (out & ~line, "j dark", 0.0), (rim, "j steel", 0.12)]
    wing_a, wing_b, stub = ((26, 1, 0), (10, -14, 7)), ((-31, -8, -1), (-12, 24, 38)), ((-18, 2, 0), (0, 16, -7))
    dish = ((-3, 21, 3), (38, 0, 30))
    foil = less(box(9, 11.5, 8.5, 1.4), at(ball(7), (12, 3, 11)), k=2.0)
    return [
        Part("body", foil, "j foil", lambda q, v: [scorch(q, 1, -8.5, 6)], shine=0.42, rough=1.15, grain=2.7, tight=12, lift=0.07),
        Part("body", join(at(box(9.4, 0.8, 8.9, 0.4), (0, 11.6, 0)), at(box(9.4, 0.8, 8.9, 0.4), (0, -11.4, 0))), "j steel", shine=0.3),
        Part("lens", at(disc(4.8, 1.8, 2), (-1, -2, 9.4)), "j steel", shine=0.4),
        Part("lens", at(egg(3.6, 3.6, 1.6), (-1, -2, 11.2)), "j glass", shine=0.7, tight=16, lift=-0.05),
        Part("wing", rod((9, 1, 0), (14, 1, 0), 0.9), "j steel", shine=0.3),
        Part("wing", at(box(12.6, 8.8, 0.6, 0.3), *wing_a), "j cell", cells, own=wing_a, shine=0.2, tight=8),
        Part("torn", rods([(-9, 2, 0), (-13, 2, 0)], 0.9), "j steel", shine=0.3),
        Part("torn", less(at(box(5, 8.8, 0.6, 0.3), *stub), at(box(4, 5, 9, 0.2), (-24, 12, 0), (0, 0, 32))), "j cell", cells, own=stub),
        Part("torn", less(at(box(9, 8.8, 0.6, 0.3), *wing_b), at(box(4, 5, 9, 0.2), (-22, 8, 0), (0, 0, 60))), "j cell", cells, own=wing_b, shine=0.2, tight=8),
        Part("torn", rods([(-22, -3, 1), (-25, -8, 2.5), (-23, -12, 2)], 0.6), "j red"),
        Part("dish", rod((0, 12, 0), (-1, 17, 1), 1.2), "j steel", shine=0.3),
        Part("dish", at(less(both(egg(12.6, 5.4, 12.6), half(1, -1, 0.0)), at(egg(11.8, 4.7, 11.8), (0, 0.5, 0)), at(ball(4.2), (8, 0, 11))), *dish), "j white", shine=0.12, tight=8),
        Part("dish", at(rod((0, -4, 0), (0, 7.5, 0), 0.75), *dish), "j steel"),
        Part("dish", at(at(ball(2.0), (0, 8.4, 0)), *dish), "j red", shine=0.5),
    ]


def engine():
    """A rocket's bell on its side, blued by the heat, a few pipes left on it."""
    prof = [(4.2, 13), (3.6, 10), (4.6, 7), (8.2, 1), (11.4, -6), (13.6, -13), (14.8, -19)]
    def burnt(q, v):
        n = (noise(np.arctan2(q[:, 0], q[:, 2]) * 2.2, q[:, 1] / 5, 4) - 0.5) * 5
        y = q[:, 1] + n
        r = np.hypot(q[:, 0], q[:, 2])
        inside = r < np.interp(q[:, 1], [-19, -13, -6, 1, 7, 10, 13], [14.8, 13.6, 11.4, 8.2, 4.6, 3.6, 4.2])
        ribs = np.abs((q[:, 1] + 60) % 6 - 3) < 0.75
        return [(y < 1, "j straw", 0), (y < -4, "j violet", 0), (y < -9, "j blue", 0), (y < -15.4, "j soot", 0), (inside, "j soot", -0.12), (ribs & ~inside, None, 0.14)]
    dent = at(ball(9), (17, -17, 9))
    pipe = lambda a, r, y0, y1: rods([(np.sin(a) * r[0], y0, np.cos(a) * r[0]), (np.sin(a) * r[1], (y0 + y1) / 2, np.cos(a) * r[1]), (np.sin(a) * r[2], y1, np.cos(a) * r[2])], 1.25)
    return [
        Part("bell", less(spun(prof, 0.8), dent, k=1.6), "j steel", burnt, shine=0.35, tight=10),
        Part("bell", at(ring(15, 1.1), (0, -19, 0)), "j soot", shine=0.2),
        Part("head", at(disc(6.2, 2.0, 1, 0.8), (0, 14.5, 0)), "j steel", shine=0.4),
        Part("head", at(egg(4.6, 3.6, 4.6), (0, 17.5, 0)), "j dark", shine=0.4),
        Part("pump", at(egg(4.2, 5, 4.2), (8.6, 11, 4)), "j steel", shine=0.5, tight=14),
        Part("pump", rods([(9, 7, 5), (10, 1, 6), (10.6, -5, 6)], 1.4), "j copper", shine=0.4),
        Part("pipe", pipe(-0.75, (6, 9, 10.5), 14, -3), "j copper", shine=0.4),
        Part("pipe", rods([(-4, 15, 4), (-9, 18, 5), (-12, 15, 6), (-13, 10, 8)], 1.1), "j copper", shine=0.4),
        Part("pipe", at(ring(9.6, 1.2), (0, -1, 0)), "j steel", shine=0.4),
    ]


def car():
    """A red roadster, and nobody in the suit behind its wheel."""
    shell = melt(3.0, at(egg(34, 7.2, 12.5), (0, 3.4, 0)), at(box(29, 4.0, 12, 3.4), (0, 1.2, 0)), at(egg(15, 7.6, 12.4), (22, 4.6, 0)), at(egg(13, 5.6, 12), (-20, 4.0, 0)))
    wheels = [(-20, -1.6), (20.5, -1.6)]
    shell = less(shell, at(egg(11.6, 7.5, 9.2), (3, 11, 0)), k=1.2)
    shell = less(shell, *[at(disc(7.0, 5, 2), (x, y, z)) for x, y in wheels for z in (12, -12)])
    shell = less(shell, at(ball(6), (-33, 10, 11)), k=2.4)
    def coat(q, v):
        x, y, z = q.T
        side = z > 8
        door = side & (((np.abs(x + 6.5) < 0.55) | (np.abs(x - 12) < 0.55)) & (y < 7) & (y > -1))
        sill = side & (y < -1.4)
        lamp = ((x + 31) / 3.2) ** 2 + ((y - 4.6) / 1.9) ** 2 < 1
        tail = (x > 34) & (np.abs(y - 6) < 1.6)
        chips = side & (noise(x / 1.8, y / 1.5, 9) > 0.86)
        return [(chips, "j white", -0.2), scorch(q, 0, -27, 8, 5), (door, None, -0.3), (sill, None, -0.14), (lamp & (z > 0), "j visor", 0.25), (tail, "j orange", 0.2)]
    tyre = lambda x, y, z: at(ring(4.4, 2.1, 2), (x, y, z))
    hub = lambda q, v: [(np.abs(np.sin(np.arctan2(q[:, 1] + 1.6, np.abs(q[:, 0]) - 20.2) * 2.5)) < 0.42, "j dark", 0.0)]
    suit = melt(1.6, at(egg(5, 6.4, 5.6), (7.5, 8, 3)), rod((5, 10.5, 7), (0.6, 7.6, 10.5), 2.0), rod((0.6, 7.6, 10.5), (-4.5, 9.4, 9.6), 1.7))
    return [
        Part("shell", shell, "j red", coat, shine=0.42, tight=20, lift=-0.09),
        Part("shell", at(egg(10.6, 3, 8.4), (3, 5.2, 0)), "j dark"),
        Part("back wheel", join(tyre(20.5, -1.6, 9.8), tyre(20.5, -1.6, -9.8)), "j dark", shine=0.15),
        Part("back wheel", at(disc(3.6, 1.2, 2), (20.5, -1.6, 10.6)), "j steel", hub, shine=0.3),
        Part("wheel", join(tyre(-20, -1.6, 9.8), tyre(-20, -1.6, -9.8)), "j dark", shine=0.15),
        Part("wheel", at(disc(3.6, 1.2, 2), (-20, -1.6, 10.6)), "j steel", hub, shine=0.3),
        Part("screen", less(at(box(0.6, 5.2, 9.2, 0.5), (-7.6, 11.4, 0), (0, 0, -32)), at(box(2, 3.4, 7.4, 0.8), (-7.6, 11.6, 0), (0, 0, -32))), "j steel", shine=0.3),
        Part("driver", suit, "j white", lambda q, v: [(np.abs(q[:, 1] - 12) < 0.8, "j dark", 0)], shine=0.1),
        Part("driver", at(ball(5.4), (6.8, 17.6, 3)), "j white", shine=0.3),
        Part("driver", at(egg(4.3, 4.0, 4.3), (4.2, 17.4, 5.0)), "j glass", lambda q, v: [], shine=0.8, tight=12),
        Part("driver", at(ring(2.8, 0.55, 0), (-4.6, 9.6, 4), (0, 0, 24)), "j dark"),
    ]


def capsule():
    """Somebody's way home, black from the way down, its parachute behind it."""
    def skin(q, v):
        x, y, z = q.T
        a = np.arctan2(x, z)
        seam = (np.abs((a * 57.3 + 360) % 45 - 22.5) < 1.6) | (np.abs(y - 1) < 0.5)
        hatch = (np.abs(np.abs(a + 0.62) * np.interp(y, (-10, 12), (15, 6)) - 5.4) < 0.7) & (np.abs(y + 2) < 6)
        stripe = np.abs(y - 8.8) < 1.3
        return [(stripe, "j orange", 0), (seam, None, -0.13), (hatch, None, -0.24), scorch(q, 1, -5.5, 8, 6)]
    port = ((5.6, 0.5, 10.2), (-20, 29, 0))
    def cloth(q, v):
        a = np.arctan2(q[:, 2], q[:, 0] - 0.5)
        return [((np.floor((a * 57.3 + 360) / 26) % 2) == 0, "j orange", 0.02)]
    sag = lambda p: 0.9 * np.sin(np.arctan2(p[..., 2], p[..., 0]) * 13.8)
    heap_ = melt(5, egg(20, 9, 13), at(egg(10, 11, 10), (-8, 2, 0)), at(egg(12, 6, 11), (13, -1, 3)))
    heap = lambda p: (heap_(p) + sag(p)) * 0.7
    hp = ((27, -8, -10), (0, 0, 0))
    return [
        Part("chute", less(at(heap, *hp), at(ball(5), (31, -2, 5)), k=3), "j white", cloth, own=hp, lift=0.03),
        Part("chute", join(rods([(0, 13, 0), (9, 14, -3), (20, 1, -4)], 0.5), rods([(1, 13, 0), (12, 11, 0), (25, -3, 1)], 0.5), rods([(1, 13, 0), (10, 5, 8), (22, -9, 4)], 0.5)), "j straw"),
        Part("shell", spun([(5.8, 12.6), (6.6, 11.4), (15.4, -10)]), "j steel", skin, shine=0.3, tight=10, lift=0.05),
        Part("shield", at(both(egg(16.4, 6, 16.4), half(1, -1, 0)), (0, -10, 0)), "j soot", lambda q, v: [(noise(q[:, 0] / 2, q[:, 2] / 2 + q[:, 1], 3) > 0.7, "j copper", -0.1)]),
        Part("nose", at(disc(4.6, 1.8, 1, 0.8), (0, 13.6, 0)), "j dark", shine=0.3),
        Part("window", at(ring(3.6, 0.95, 2), *port), "j steel", shine=0.4),
        Part("window", at(egg(3.3, 3.3, 1.0), *port), "j glass", shine=0.7, tight=12),
    ]


def beeper():
    """The first of them all: a polished ball with four long whiskers. It still beeps."""
    def skin(q, v):
        seam = np.abs(q[:, 0] * 0.35 + q[:, 1] * 0.94) < 0.55
        horizon = np.abs(v - 0.46) < 0.07                                       # the dark line a mirror shows of the far ground
        return [(horizon, None, -0.2), (v < 0.3, None, 0.12), (seam, None, -0.2)]
    tips = [(33, 7, 9), (31, -9, 13), (32, 11, -9), (27, -13, -5)]
    roots = [(6, 5, 7), (6, -4, 8), (6, 7, -5), (6, -6, -6)]
    ball_ = less(ball(11.5), at(ball(5), (-9, 9.5, 9)), k=2)
    return [
        Part("ball", ball_, "j steel", skin, shine=0.75, tight=20, lift=0.05),
        Part("ball", at(ring(11.5, 0.75), (0, 0, 0), (0, 0, -20)), "j steel", shine=0.5),
        Part("whisker", join(*[rod(a, tuple(np.array(a) * 0.5 + np.array(b) * 0.5), 1.4, 0.8) for a, b in zip(roots, tips)]), "j steel", shine=0.4),
        Part("whisker", join(*[rods([tuple(np.array(a) * 0.6 + np.array(b) * 0.4), b], 0.62) for a, b in zip(roots, tips)]), "j straw", shine=0.3),
        Part("lamp", at(ball(1.9), (-4, 3, 10.6)), "j red", shine=0.6, tight=10, lift=0.15),
    ]


def slab():
    """1 to 4 to 9. She takes nothing off this one."""
    def deep(q, v):
        x, y, z = q.T
        front = z > 2.2
        sheen = np.abs(x + y * 0.42 - 3) < 3.2
        thin = np.abs(x + y * 0.42 + 4.4) < 0.7
        star = front & (noise(x * 0.9 + 3, y * 0.9, 12) > 0.93)
        return [(front, None, -0.22), (front & sheen, None, 0.2), (front & thin, None, 0.2), (star, "j white", 0.3)]
    return [Part("slab", box(10, 22.5, 2.6, 0.25), "j slab", deep, shine=0.3, tight=10, lift=0.02)]


def toolbox():
    """Dropped on a walk outside, years ago. It has been round a few thousand times."""
    lid = ((0, 5.5, -8.4), (-58, 0, 5))
    def paint(q, v):
        x, y, z = q.T
        front = z > 7.4
        chips = noise(x / 2.0, y / 1.7 + z / 2, 14) > 0.84
        tag = front & (np.abs(x + 8) < 4.4) & (np.abs(y + 1.6) < 2.2)
        return [(chips, "j steel", -0.05), scorch(q, 1, -6.5, 5, 15), (tag, "j white", 0), (tag & (np.abs(y + 1.6) < 0.5) & (np.abs(x + 8) < 3), "j dark", 0.1)]
    base = less(box(17, 7.5, 8.6, 1.0), at(box(15.8, 8, 7.4, 0.6), (0, 3, 0)))
    base = less(base, at(ball(6), (10, -2, 14.2)), k=1.6)
    return [
        Part("box", base, "j red", paint, shine=0.3, tight=14, lift=-0.08),
        Part("box", at(box(15.6, 0.6, 7.2, 0.2), (0, 0, 0)), "j dark"),
        Part("lid", at(less(at(box(17.2, 3.4, 8.8, 1.2), (0, 0, 8.6)), at(box(16, 3.6, 7.6, 0.8), (0, -1.6, 8.6)), at(ball(5), (-13, 5.6, 15))), *lid), "j red", paint, shine=0.3, tight=14, lift=-0.08),
        Part("lid", at(rods([(-5, 3.6, 8.6), (-4, 6.8, 8.6), (4, 6.8, 8.6), (5, 3.6, 8.6)], 0.9), *lid), "j steel", shine=0.4),
        Part("latch", at(box(2.4, 2.6, 0.8, 0.4), (0, 4.4, 9)), "j steel", shine=0.4),
        Part("spanner", at(join(rod((0, -9, 0), (0, 6, 0), 1.4), less(at(disc(3.9, 1.1, 2), (0, 8.6, 0)), at(box(1.6, 3.4, 3, 0.2), (0.4, 11.4, 0)))), (-8, 9, 0), (0, 14, 16)), "j steel", shine=0.6, tight=12),
        Part("driver", at(join(rod((0, 4, 0), (0, 10, 0), 2.3, 2.0), at(ball(2.3), (0, 10.6, 0))), (1, 4, -1), (0, 0, -9)), "j orange", lambda q, v: [(np.abs((q[:, 0] + 40) % 1.8 - 0.9) < 0.35, None, -0.16)], shine=0.4),
        Part("driver", at(rod((0, -6, 0), (0, 4, 0), 0.9), (1, 4, -1), (0, 0, -9)), "j steel"),
        Part("tape", at(ring(3.6, 1.7, 2), (10, 9.4, -1), (0, -24, 0)), "j straw", shine=0.2),
        Part("line", rods([(-17, 2, 4), (-20, 3, 6), (-22, -1, 8), (-25, -3, 8), (-26, -7, 9), (-30, -7.4, 10)], 0.85), "j white"),
    ]


def helmet():
    """Nobody in it. Not nobody: a sprout."""
    dome = less(at(egg(14.4, 14, 14.4), (0, 0, 0)), at(egg(11.6, 10, 12), (-3, 0, 8)))
    dome = less(dome, at(ball(12), (0, 0, 0)))
    def skin(q, v):
        x, y, z = q.T
        return [(np.abs(x - 6.2) < 0.45, None, -0.12), (np.abs(x - 9.6) < 1.1, "j red", 0), scorch(q, 1, -9, 6, 17)]
    leaf = lambda pos, rot, s=1.0: at(both(egg(5.4 * s, 1.0, 2.8 * s), ball(9)), pos, rot)
    vein = lambda q, v: [(np.abs(q[:, 2]) < 0.4, None, 0.16)]
    return [
        Part("dome", dome, "j white", skin, shine=0.35, tight=12),
        Part("dome", at(egg(11.4, 11, 11.4), (0, 0, -1.6)), "j dark", lambda q, v: [(q[:, 2] > -1, None, -0.5)], lift=-0.1),
        Part("rim", at(lambda p: (np.hypot((np.hypot(p[..., 0] / 1.13, p[..., 1]) - 9.7), p[..., 2]) - 1.15) * 0.9, (-3.2, 0, 8.8), (0, -11, 0)), "j straw", shine=0.6, tight=10),
        Part("visor", at(both(less(egg(12.4, 11.4, 12.4), egg(11.6, 10.6, 11.6)), half(1, 1, 6.4), half(2, 1, -1)), (-1, 0, 3.5)), "j visor", shine=0.5, tight=8),
        Part("neck", at(disc(11.6, 2.0, 1, 0.8), (0.5, -13.2, 0)), "j steel", shine=0.4, lift=0.2),
        Part("ear", at(disc(4.4, 2.0, 0, 0.9), (13.8, -0.5, 1)), "j steel", shine=0.4),
        Part("ear", at(disc(2.4, 1.0, 0, 0.6), (15.8, -0.5, 1)), "j red", shine=0.4),
        Part("soil", at(egg(10, 4, 8), (-3, -9, 7)), "j clay", rough=0.8, grain=1.2, lift=-0.16),
        Part("sprout", rods([(-3, -7, 10), (-3.6, -3, 11.5), (-3, 0, 13)], 1.0), "j leaf", lift=0.1),
        Part("sprout", leaf((-7.0, 1.7, 14.2), (30, 14, -28)), "j leaf", lift=0.14, shine=0.2),
        Part("sprout", leaf((1.2, 2.2, 14.4), (30, -14, 32), 0.9), "j leaf", lift=0.14, shine=0.2),
    ]


LARGE = {"satellite": satellite, "engine": engine, "car": car, "capsule": capsule, "beeper": beeper, "toolbox": toolbox, "helmet": helmet, "slab": slab}
# how each came down: turned (x, y, z), its middle over the ground, how far left of the crater's middle
LIES = {"satellite": ((4, -26, 17), 15, 0), "engine": ((-90, -52, 13), 14, 2), "car": ((3, -24, 9), 13.5, 0), "capsule": ((6, -8, -13), 18.5, -10),
        "beeper": ((4, -26, 14), 14.5, -6), "toolbox": ((4, -24, -7), 11, 0), "helmet": ((-4, 18, 10), 16, 0), "slab": ((0, -28, 0), 21, 0)}


# ---- the small ones, to keep --------------------------------------------------------------------------------------------------------

def record():
    def grooves(q, v):
        r, a = np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])
        shine = np.abs(np.cos(a - 2.2)) ** 9
        rays = (np.abs((a * 57.3 + 360 + 9) % 60 - 30) < 9) & (r < 5) & (r > 2)
        return [(r > 6, None, 0.42 * shine - 0.24 + 0.10 * np.sign(np.sin(r * 2.1))), (r < 1.2, "j dark", -0.5), (rays, None, -0.4), ((np.abs(r - 6.1) < 0.6), None, -0.3)]
    return [Part("record", less(disc(12.4, 0.8, 2), at(ball(2), (12.5, 5, 0))), "j foil", grooves, shine=0.1, lift=0.14)]


def plant():
    leaf = lambda pos, rot, s=1.0: at(egg(6.4 * s, 0.9, 2.4 * s), pos, rot)
    vein = lambda q, v: []
    face = lambda q, v: [((np.abs(np.abs(q[:, 0] + 0.4) - 2.6) < 0.75) & (np.abs(q[:, 1] + 6) < 1.0) & (q[:, 2] > 0), "j dark", -0.5),
                         ((np.abs(q[:, 0] + 0.4) < 1.1) & (np.abs(q[:, 1] + 8.7) < 0.45) & (q[:, 2] > 0), "j dark", -0.5)]
    return [
        Part("pot", spun([(7.4, -2), (5.4, -12)]), "j clay", face, shine=0.2),
        Part("pot", at(disc(8.4, 1.9, 1, 0.8), (0, -1.6, 0)), "j clay", shine=0.3, lift=0.05),
        Part("soil", at(egg(6.6, 1.6, 6.6), (0, 0.2, 0)), "j soot"),
        Part("leaf", leaf((-5.4, 5, 1), (8, 0, -36)), "j leaf", vein, shine=0.3, lift=0.08), Part("leaf", leaf((5.6, 4.6, 1), (8, 0, 34)), "j leaf", vein, shine=0.3, lift=0.08),
        Part("leaf", leaf((-3, 8.4, -1), (12, 0, -64)), "j leaf", vein, shine=0.3, lift=0.1), Part("leaf", leaf((3.6, 8.8, -1), (12, 0, 62)), "j leaf", vein, shine=0.3, lift=0.1),
        Part("leaf", leaf((-5, 1.9, 5), (24, 20, -8), 0.8), "j leaf", vein, shine=0.3, lift=0.12), Part("leaf", leaf((5, 2.0, 5), (24, -20, 10), 0.8), "j leaf", vein, shine=0.3, lift=0.12),
    ]


def glove():
    hand = melt(0.7, at(egg(5.8, 6.0, 3.4), (0, 0, 0)), *[rod((x, 3, 0), (x * 1.75, 3 + l, 0.8), 1.7, 1.45) for x, l in ((-4.2, 6.2), (-1.4, 8.6), (1.6, 8.3), (4.5, 5.8))], rod((-4, -1.4, 0.6), (-9, 2.6, 1.4), 2.0, 1.7))
    tips = lambda q, v: [((q[:, 1] > 8.6) | (q[:, 0] < -8), "j blue", 0), ((np.abs(q[:, 1] - 3.4) < 0.4) & (np.abs(q[:, 0]) < 5), None, -0.14)]
    return [Part("hand", hand, "j white", tips, shine=0.15),
            Part("cuff", at(disc(5.0, 1.7, 1, 0.7), (0.2, -7.4, 0)), "j red", shine=0.3),
            Part("cuff", at(disc(5.6, 1.4, 1, 0.6), (0.2, -10.2, 0)), "j steel", shine=0.5)]


def bear():
    """The one thing somebody took along (zero gravity's oldest indicator: something soft on a string)."""
    s = lambda *a, **k: Part(*a, **k)
    return [
        s("bear", melt(1.0, at(egg(5.6, 5.6, 4.6), (0, -5, 0)), rod((-4, -3, 1), (-8.4, -5, 2.6), 2.3, 2.4), rod((4, -3, 1), (8.4, -5, 2.6), 2.3, 2.4)), "j orange", lambda q, v: [(np.abs(q[:, 0]) < 0.5, None, -0.14), (np.abs(q[:, 1] + 7.6) < 0.7, "j dark", 0)], lift=0.02),
        s("bear", at(egg(2.9, 3, 3), (-3.8, -10.4, 3)), "j tan"), s("bear", at(egg(2.9, 3, 3), (3.8, -10.4, 3)), "j tan"),
        s("head", melt(0.6, at(egg(6.2, 5.6, 5.2), (0, 4.4, 0.6)), at(egg(2.2, 2.2, 1.5), (-5, 9, 0)), at(egg(2.2, 2.2, 1.5), (5, 9, 0))), "j tan",
          lambda q, v: [((np.abs(np.abs(q[:, 0]) - 2.7) < 0.8) & (np.abs(q[:, 1] - 5.4) < 1.0) & (q[:, 2] > 3), "j dark", -0.5)]),
        s("head", at(egg(2.6, 2.0, 1.6), (0, 2.8, 5.2)), "j straw", lambda q, v: [((np.abs(q[:, 0]) < 1.0) & (np.abs(q[:, 1] - 3.7) < 0.75), "j dark", -0.4)], lift=0.12),
    ]


SMALL = {"record": (record, (0, -20, 0)), "plant": (plant, (0, 0, 7)), "glove": (glove, (-14, -14, 13)), "bear": (bear, (-6, -14, 0))}


# ---- where it lies ------------------------------------------------------------------------------------------------------------------

CW, CH = 128, 90                                          # a piece in its crater; the ground is the last row
HERE = os.path.dirname(os.path.abspath(__file__))
SPRITES = os.path.join(HERE, "..", "..", "assets", "sprites", "lily")
SKY, SOIL = (88, 96, 114, 255), (58, 64, 80, 255)


def picture(px):
    return Image.fromarray(np.ascontiguousarray(px), "RGBA")


def earth(front):
    keep = lm.MID, lm.BASE
    lm.MID, lm.BASE = CW / 2 - 0.5, CH - 1
    try:
        r = Relief(CW, CH)
        (lm.ground_front if front else lm.ground_back)(r)
        r.tidy()
        return picture(r.ground(CH - 1).picture())
    finally:
        lm.MID, lm.BASE = keep


def lying(name, without=(), only=None, spin=(0, 0, 0), opened=False):
    """The thing as it lies, without the parts that have come off; or one of those alone (only), turned on."""
    rot, high, dx = LIES[name]
    parts = [q for q in LARGE[name]() if q.name not in without and (only is None or q.name == only)]
    if opened:
        hole = at(ball(8.6), (0, -1, 10.5))
        parts = [Part("in", box(8.2, 10.4, 7.6, 1), "j dark", lift=-0.12)] + [Part(q.name, less(q.form, hole) if q.mat == "j foil" else q.form, q.mat, q.paint, q.shine, q.rough, q.grain, q.tight, q.lift, q.own) for q in parts]
    return render(parts, CW, CH, (CW / 2 + dx, CH - 3 - high), tuple(a + b for a, b in zip(rot, spin)))


def placed(px, sunk=True):
    im = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    im.alpha_composite(earth(False)), im.alpha_composite(picture(px)), im.alpha_composite(earth(True))
    return im


def falling(name, k, n=12):
    """Head over heels, smaller than it lands."""
    t = k / n * 360
    return render(LARGE[name](), 90, 90, (45, 45), (t, 30 + 0 * t, 24), look=0, size=0.86, ss=2)


def small(name):
    f, rot = SMALL[name]
    px = render(f(), 40, 40, (20, 20), rot, look=12)
    ys, xs = np.nonzero(px[..., 3])
    return px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---- the story, with the satellite ----------------------------------------------------------------------------------------------------

SW, SH, G = 330, 186, 172
SPOT = 128
ORDER = ("dish", "wing", "torn", "lens")                       # what comes off, blow by blow


def job(what):
    kind, *a = what
    return what, lying(a[0], **dict(a[1:])) if kind == "lie" else falling(*a) if kind == "fall" else small(*a)


def jobs():
    out = [("lie", n) for n in LARGE] + [("small", n) for n in SMALL] + [("fall", "satellite", k) for k in range(12)]
    out += [("lie", "satellite", ("without", ORDER[:k])) for k in range(1, 4)] + [("lie", "satellite", ("without", ORDER), ("opened", True))]
    out += [("lie", "satellite", ("only", part), ("spin", (0, 0, 45 * k))) for part in ORDER for k in range(8)]
    return out


@functools.lru_cache(None)
def her(name, mirror=False):
    i = Image.open(os.path.join(SPRITES, name + ".png")).convert("RGBA")
    return i.transpose(Image.FLIP_LEFT_RIGHT) if mirror else i


@functools.lru_cache(None)
def her_feet():
    return np.nonzero(np.array(her("idle_00"))[..., 3].any(1))[0].max()


@functools.lru_cache(None)
def swinging(k):
    """She with her pickaxe, key k of the dig: the picture and where her feet and the point are in it."""
    import lily_swing as ls
    sw = ls.swings()["dig"]
    px, strike = ls.render_pose(([sw["ready"]] + sw["keys"])[k], sw["tool"])
    return picture(px), ls.GROUND + 24, strike


class Scene:
    def __init__(self, p):
        self.p, self.shots, self.marks = p, [], []
        self.back, self.front = earth(False), earth(True)
        self.junk = self.fly = self.held = self.act = None
        self.crater, self.bits, self.smoke, self.blast = False, [], [], None
        self.her = ("idle_00", 272, 0)
        self.t = 0

    def lay(self, im, q, x, y, alpha=1.0):
        x, y = int(round(x)), int(round(y))
        if alpha < 1:
            q = q.copy()
            q.putalpha(q.getchannel("A").point(lambda v: int(v * max(0, alpha))))
        c = (max(0, -x), max(0, -y), min(q.width, SW - x), min(q.height, SH - y))
        if c[2] > c[0] and c[3] > c[1]:
            im.alpha_composite(q.crop(c), (x + c[0], y + c[1]))

    def shot(self, name=None, ms=50):
        im = Image.new("RGBA", (SW, SH), SKY)
        ImageDraw.Draw(im).rectangle((0, G + 1, SW, SH), fill=SOIL)
        x0, y0 = SPOT - CW // 2, G - CH + 1
        if self.crater:
            self.lay(im, self.back, x0, y0)
            if self.junk is not None:
                dx, dy, a = getattr(self, "jolt", (0, 0, 1.0))
                self.lay(im, picture(self.junk), x0 + dx, y0 + dy, a)
            self.lay(im, self.front, x0, y0)
        for s in self.smoke:
            s[3] += 1
            old = s[3] / s[4]
            if 0 <= old < 1:
                self.lay(im, picture(lm.smoke(min(4, int(old * 5)))), s[0] - 11 + s[2] * old * 8, s[1] - 11 - old * 16)
        self.smoke = [s for s in self.smoke if s[3] < s[4]]
        pose, x, k = self.her
        if pose == "swing":
            q, feet, _ = swinging(k)
            self.lay(im, q, x - 106, G - feet)
        else:
            q = her(pose)
            self.lay(im, q, x - q.width / 2, G - her_feet())
        if self.fly:
            self.fly(im)
        if self.blast is not None and self.blast < lb.STEPS:
            q = picture(lb.blast(int(self.blast)))
            self.lay(im, q, SPOT - q.width / 2, G - q.height + 1)
            self.blast += 0.6
        for b in self.bits:                                      # what came off: up, over, and gone on the ground
            b["t"] += 1
            t = b["t"]
            bx, by = b["vx"] * t, b["vy"] * t + 0.17 * t * t
            turn = int((t if "rest" not in b else b["rest"]) / 3) * b["way"] % 8
            q = picture(self.p[("lie", "satellite", ("only", b["part"]), ("spin", (0, 0, 45 * turn)))])
            low = CH - q.getbbox()[3] + b["low"]
            if "rest" in b or (by > low and t > 6):
                b.setdefault("rest", t)
                by = low
                bx = b["vx"] * (b["rest"] + (1 - 0.8 ** (t - b["rest"])) * 4)
            fade = 1 - max(0, t - b.get("rest", 999) - 26) / 14
            if fade > 0:
                self.lay(im, q, x0 + bx, y0 + by, fade)
        if self.held:
            q, hx, hy = self.held
            self.lay(im, q, hx - q.width / 2, hy - q.height / 2)
        for m in self.marks:
            import lily_leathery as ll
            ll.mark(im, *m)
        self.shots.append((im, ms, name))
        self.t += 1


def act(p):
    s = Scene(p)
    rng = np.random.default_rng(4)
    idle = lambda: f"idle_{s.t // 5 % 16:02d}"
    sx, sy = SPOT - (G - 16) * math.tan(math.radians(26)), 12
    for k in range(20):                                          # a light, and it blinks: not a star, then
        s.her = (idle(), 272, 0)
        def light(im, k=k):
            q = np.array(lm.sign(min(5, k // 3)))
            q[..., :3] = np.where(q[..., 3:] > 0, (255, 226, 160), 0)
            if k % 6 != 5:
                s.lay(im, picture(q), sx - 22, sy - 22)
        s.fly = light
        s.shot("a light, but it blinks" if k == 16 else None)
    n = 24
    for k in range(n):                                           # head over heels, on fire, losing bits
        q = (k / (n - 1)) ** 1.2
        x, y = sx + (SPOT - sx) * q, sy + (G - 22 - sy) * q
        s.her = (idle(), 272, 0)
        def down(im, k=k, x=x, y=y):
            f = lm.fall("stone", k % 4)
            s.lay(im, picture(f), x - lm.FALL[0], y - lm.FALL[1])
            s.lay(im, picture(p[("fall", "satellite", k % 12)]), x - 45, y - 45)
        s.fly = down
        if k % 2 == 0:
            s.smoke.append([x - 16 + rng.uniform(-4, 4), y - 30 + rng.uniform(-4, 4), rng.uniform(-1, 1), -4, 22 + rng.integers(8)])
        s.shot("head over heels, burning" if k == 15 else None)
    s.fly, s.crater, s.blast = None, True, 0.0
    s.junk = p[("lie", "satellite")]
    for k in range(34):
        shake = max(0, 5 - k // 2)
        s.jolt = (0, 0, 1.0)
        s.her = (idle(), 272 + (shake if k % 2 else -shake) * 0.6, 0)
        if k > 6 and k % 4 == 0:
            s.smoke.append([SPOT + rng.uniform(-18, 18), G - 34 + rng.uniform(-6, 6), rng.uniform(-1, 1), 0, 26])
        s.shot("somebody lost this" if k == 32 else None)
    x = 272.0
    stand = 184
    while x > stand:
        s.her = (f"walk_side_{int(s.t * 0.05 * 12) % 12:02d}", x, 0)
        x -= 1.5
        if s.t % 7 == 0:
            s.smoke.append([SPOT + rng.uniform(-14, 14), G - 36, rng.uniform(-1, 1), 0, 22])
        s.shot()
    x = stand
    s.her = ("walk_side_00", x, 0)
    s.marks = [("?", x - 2, G - 104)]
    for k in range(22):
        s.shot("what IS it?" if k == 12 else None)
    s.marks = []
    pace = ((0, 3), (1, 3), (2, 2), (3, 2), (4, 1), (5, 2), (6, 3))
    ways = {"dish": (-2.2, -3.3, 7), "wing": (-3.6, -4.0, 7), "torn": (-2.8, -3.2, 7), "lens": (-2.6, -2.9, 7)}
    names = {0: "off comes the dish", 1: "a wing", 2: None, 3: "and it is open"}
    for blow, part in enumerate(ORDER):
        for k, hold in pace:
            for h in range(hold):
                s.her = ("swing", x, k)
                if k == 5 and h == 0:
                    vx, vy, way = ways[part]
                    s.bits.append(dict(part=part, vx=vx, vy=vy, way=way, t=0, low={"dish": -1, "wing": 1, "torn": 2, "lens": 0}[part]))
                    s.junk = p[("lie", "satellite", ("without", ORDER[:blow + 1]))] if blow < 3 else p[("lie", "satellite", ("without", ORDER), ("opened", True))]
                    s.jolt = (-2, 0, 1.0)
                elif k == 6:
                    s.jolt = (0, 0, 1.0)
                s.shot()
        for k in range(7):
            s.her = ("swing", x, 0)
            s.shot(names[blow] if k == 1 else None)
    disc_ = picture(p[("small", "record")])
    hand = (x + 1, G - 116)
    for k in range(3):
        s.her = (f"present_start_{k:02d}" if os.path.exists(os.path.join(SPRITES, f"present_start_{k:02d}.png")) else "present_00", x, 0)
        s.shot(), s.shot()
    for k in range(18):                                          # it is tossed to her
        q = (k + 1) / 18
        s.held = (disc_, SPOT + (hand[0] - SPOT) * q, (G - 24) * (1 - q) + hand[1] * q - 30 * 4 * q * (1 - q))
        s.her = ("present_00", x, 0)
        s.shot()
    for k in range(50):
        s.held = (disc_, hand[0], hand[1] + 1.4 * math.sin(k / 5))
        s.her = (f"present_{k // 6 % 4:02d}" if os.path.exists(os.path.join(SPRITES, f"present_{k // 6 % 4:02d}.png")) else "present_00", x, 0)
        if k > 24:
            s.jolt = (0, 0, 1 - (k - 24) / 25)
        s.shot("somebody packed music" if k == 12 else None)
    return s.shots


# ---- the sheet ------------------------------------------------------------------------------------------------------------------------

NAMES = {"satellite": "1  satellite: foil, a dish, a torn wing", "engine": "2  rocket engine, blued by the heat", "car": "3  a red car, nobody in the suit", "capsule": "4  capsule and its parachute",
         "beeper": "5  the very first one (it still beeps)", "toolbox": "6  a toolbox lost on a walk outside", "helmet": "7  helmet with a sprout in it", "slab": "8  a black slab (she only stares)"}
KEEP = {"record": "gold record", "plant": "potted plant", "glove": "lost glove", "bear": "cosmonaut's bear"}


CUT = (32, 40)                                             # empty rows over the pieces


def sheet(p, shots, path):
    try:
        big, tiny = ImageFont.truetype("arialbd.ttf", 22), ImageFont.truetype("arial.ttf", 17)
    except OSError:
        big = tiny = ImageFont.load_default()
    wide = 4 * (CW * 4 + 8)
    im = Image.new("RGBA", (wide, 2700), SKY)
    d = ImageDraw.Draw(im)
    def put(q, x, y, z):
        q = q.resize((q.width * z, q.height * z), 0)
        im.alpha_composite(q, (int(x), int(y)))
    d.text((16, 10), "Space junk: what can come down (as many as you like)", font=big, fill="white")
    y = 34
    for i, n in enumerate(LARGE):
        x, yy = i % 4 * (CW * 4 + 8), y + i // 4 * ((CH - CUT[0]) * 4 + 34)
        put(placed(p[("lie", n)]).crop((0, CUT[i // 4], CW, CH)), x, yy, 4)
        d.text((x + 30, yy + (CH - CUT[i // 4]) * 4 + 5), NAMES[n], font=tiny, fill=(232, 236, 244))
    y += (2 * CH - sum(CUT)) * 4 + 2 * 34 + 16
    d.text((16, y), "What she may find in it, to keep", font=big, fill="white"), d.text((860, y), "As large as in the game, beside her", font=big, fill="white")
    x = 24
    for n in SMALL:
        q = picture(p[("small", n)])
        put(q, x + (190 - q.width * 5) / 2, y + 180 - q.height * 5, 5)
        d.text((x + 34, y + 188), KEEP[n], font=tiny, fill=(232, 236, 244))
        x += 200
    low, x = y + 236, 836
    def beside(name, pose, dx, up=0, over=False):
        nonlocal x
        c = placed(p[("lie", name)])
        w = her(pose)
        at_ = (x + 2 * (CW / 2 - w.width / 2 + dx), low - 2 * (her_feet() + 1 + up))
        if not over:
            put(w, *at_, 2)
        put(c, x, low - CH * 2, 2)
        if over:
            put(w, *at_, 2)
        x += 2 * CW + 40
    beside("satellite", "idle_00", 62)
    beside("capsule", "walk_side_00", 58)
    beside("car", "sitB_00", 30, 34, True)
    beside("slab", "walk_side_00", 42)
    d.text((836 + 2 * (2 * CW + 40) + 40, low + 6), "she has to try it", font=tiny, fill=(232, 236, 244)), d.text((836 + 3 * (2 * CW + 40) + 60, low + 6), "she stares at it", font=tiny, fill=(232, 236, 244))
    y = low + 40
    d.text((16, y), "How it could go", font=big, fill="white")
    y += 30
    stills = [(i, n) for i, _, n in shots if n]
    cols, cut = 5, (24, 0, 226, SH)
    z = 2
    for k, (i, n) in enumerate(stills):
        x, yy = 14 + k % cols * 412, y + k // cols * (SH * z + 32)
        put(i.crop(cut), x, yy, z)
        d.text((x + 4, yy + SH * z + 4), n, font=tiny, fill=(232, 236, 244))
    im.crop((0, 0, wide, y + (len(stills) + cols - 1) // cols * (SH * z + 32) + 8)).convert("RGB").save(path)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        made = dict(pool.map(job, jobs()))
    story = act(made)
    from lily_leathery import save
    save([(i, ms) for i, ms, _ in story], os.path.join(out_dir, "space_junk.gif"), 3)
    sheet(made, story, os.path.join(out_dir, "space_junk.png"))
    print(len(story), "frames,", sum(ms for _, ms, _ in story) / 1000, "s")
