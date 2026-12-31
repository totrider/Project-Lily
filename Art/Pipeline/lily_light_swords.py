"""The first two swords of light as moving things (after the user's pictures, 2026-12-31): each is three pieces on one frame. The heavy keel
slides back along the grip and out on two struts, the slim blade slides forward and the other way, and a beam of light comes out of the ring
between them; the ring shows a sign for the art she uses. In the game each is one sheet, wieldpart_light_<one|two>_00.png (`sheet`, shown by LightBlade.cs).

    python -I Art/Pipeline/lily_light_swords.py <out dir>      stills and moving previews
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf
import lily_redraws2 as r2
from lily_finds import L, P, R
from lily_hook import Art

lf.M.update({"mglow": ("e8ffff", "5fdcff", "22a4f4", "3c0812")})


# ---- the pieces, closed; the ring's middle is (0, 0), the point to the left ----------------------------------------------------------

class At:
    """Draws with the ring's middle as (0, 0), pushed by an offset."""

    def __init__(self, a, x, y):
        self.a, self.x, self.y = a, x, y

    def pts(self, pts):
        return [(px + self.x, py + self.y) for px, py in pts]

    def P(self, pts, *tone):
        P(self.a, self.pts(pts), *tone)

    def L(self, pts, *tone):
        L(self.a, self.pts(pts), *tone)

    def R(self, x0, y0, x1, y1, *tone):
        R(self.a, [x0 + self.x, y0 + self.y, x1 + self.x, y1 + self.y], *tone)

    def put(self, x, y, *tone):
        self.a.put(x + self.x, y + self.y, *tone)

    def clear(self, x, y):
        self.a.mat[y + self.y, x + self.x] = ""


def one_blade(d):
    d.P([(-54, -2), (-51, -3), (-23, -3), (-21, -4), (-9, -4), (-5, -6), (-1, -8), (4, -8), (7, -7), (7, -5), (-5, -4), (-8, 3), (-47, 2), (-51, 0)], "mred", 1)
    d.L([(-51, -3), (-23, -3), (-21, -4), (-9, -4), (-5, -6), (-1, -8), (4, -8), (7, -7)], "mred", 0), d.L([(-49, -1), (-23, -1)], "mred", 2), d.L([(-21, -2), (-9, -2)], "mred", 2)
    d.L([(-47, 2), (-10, 2)], "mred", 2)
    d.L([(-43, -3), (-42, -1), (-39, 0), (-36, 0)], "mline", 1), d.L([(-26, -2), (-22, -2), (-21, -3)], "mline", 1), d.L([(-13, -3), (-7, -3)], "mline", 0)
    for x0, x1 in ((-35, -29), (-16, -10)):                                            # the gaps with the gear in them
        d.P([(x0, 0), (x0 + 2, -1), (x1 - 1, -1), (x1, 0), (x1 - 2, 1), (x0 + 1, 1)], "mgear", 2)
        for x in range(x0 + 2, x1 - 1, 2):
            d.put(x, 0, "mgear", 0), d.put(x, -1, "mgear", 1)


def one_keel(d):
    d.P([(-54, -2), (-51, -2), (-48, 2), (-43, 3), (-12, 3), (-6, 6), (-1, 8), (3, 8), (7, 5), (9, 7), (6, 10), (0, 11), (-5, 9), (-12, 5), (-45, 5), (-50, 3)], "mred", 1)
    d.L([(-43, 3), (-12, 3), (-6, 6), (-1, 8)], "mred", 0), d.L([(-50, 3), (-45, 5), (-12, 5), (-5, 9), (0, 11), (6, 10)], "mdark", 1)
    d.L([(-54, -2), (-52, 0)], "mgear", 1), d.put(-53, -2, "mgear", 2)
    d.L([(-50, -2), (-49, 0), (-46, 2), (-12, 2), (-7, 5), (-3, 7)], "mline", 1), d.L([(-43, 2), (-25, 2)], "mline", 0)
    d.L([(5, 7), (7, 5), (9, 7)], "mred", 0)


def two_blade(d):
    d.P([(-55, -2), (-50, -4), (-21, -4), (-12, -6), (-2, -10), (8, -10), (5, -6), (-4, -6), (-8, -2), (-10, 3), (-16, 2), (-26, 0), (-50, 0)], "mwine", 1)
    d.L([(-55, -2), (-50, -4), (-21, -4), (-12, -6), (-2, -10), (8, -10)], "mwine", 0), d.L([(-50, 0), (-26, 0), (-16, 2), (-11, 3)], "mwine", 2), d.L([(-18, -3), (-12, -4), (-5, -7)], "mwine", 2)
    d.L([(-49, -2), (-10, -2)], "mgear", 1)                                            # the dark slot, three panes of light in it
    for x0, x1 in ((-44, -38), (-30, -25), (-17, -11)):
        d.P([(x0, -2), (x0 + 1, -3), (x1 - 1, -3), (x1, -2), (x1 - 1, -1), (x0 + 1, -1)], "mline", 1), d.L([(x0 + 1, -3), (x1 - 2, -3)], "mline", 0)


def two_keel(d):
    d.P([(-65, -1), (-59, -1), (-55, 2), (-49, 4), (-36, 4), (-33, 1), (-27, 1), (-20, 4), (-10, 8), (0, 9), (10, 9), (15, 7), (20, 9), (10, 13), (1, 14), (-8, 12), (-18, 8), (-28, 6), (-52, 6), (-60, 3)], "mwine", 1)
    d.L([(-65, -1), (-59, -1), (-55, 2), (-49, 4), (-36, 4), (-33, 1)], "mwine", 0), d.L([(-60, 3), (-52, 6), (-28, 6), (-18, 8), (-8, 12), (1, 14), (10, 13), (19, 9)], "mwine", 2)
    d.L([(-26, 2), (-20, 4), (-10, 7), (-4, 8), (1, 8)], "mline", 1), d.L([(-24, 3), (-18, 5)], "mline", 0)


def hub(d, mat, long):
    """The ring's mount and the grip: these never move."""
    d.P([(6, -7), (11, -7), (13, -6), (11, -1), (9, 3), (7, 2), (7, -3)], mat, 1), d.L([(6, -7), (11, -7)], mat, 0), d.L([(11, -2), (9, 3)], mat, 2)
    if mat == "mred":
        d.L([(7, -5), (13, -5)], "mline", 1)
        r2.light_grip(d.a, d.x + 12, d.x + 12 + long, d.y - 5)
    else:
        lf.hbar(d.a, d.x + 11, d.x + 11 + long, d.y - 4, 1, mat)
        d.P([(12, -2), (14, -2), (13, 0)], mat, 2)
        x = 11 + long
        d.P([(x, -5), (x + 1, -5), (x + 5, -5), (x + 6, -3), (x + 6, -1), (x + 5, 1), (x + 1, 1), (x, -1)], mat, 1), d.L([(x + 1, -5), (x + 4, -5)], mat, 0), d.L([(x + 2, 1), (x + 4, 1)], mat, 2)
        for px, py in ((2, -3), (3, -3), (4, -2), (3, -1), (2, -1), (2, -2)):
            d.put(x + px, py, "mline", 1)
        d.put(x + 3, -2, "mgear", 2)


def ring(d, mat, glass):                                                             # (glass: awake, and the bright line glows blue)
    """The ring: a band, a bright line, and an opening 9 pixels wide that the art's sign just fits in."""
    for y in range(-7, 8):
        for x in range(-7, 8):
            r = math.hypot(x, y)
            if r < 5.4:
                d.clear(x, y)                                                          # (one looks through it until a sign shows)
            elif r < 6.4:
                d.put(x, y, "mglow" if glass else "mline", 0 if x + y < -4 else 1)
            elif r < 7.5:
                d.put(x, y, mat, 0 if y < -3 else 2 if y > 3 else 1)


SWORDS = {   # canvas, the ring's middle, the pieces, how far each has moved once open, the beam's length and colours, the fist
    "one": dict(size=(127, 38), at=(95, 18), mat="mred", blade=one_blade, keel=one_keel, grip=14, blade_out=(-3, -6), keel_out=(8, 6), beam=93, half=3.6,
                tones=("ffffff", "c8f2ff", "6cc4ff", "2f7cf0"), struts=[((-7, 3), (-11, 10)), ((3, 7), (2, 13))], fist=(112, 13)),
    "two": dict(size=(142, 42), at=(97, 19), mat="mwine", blade=two_blade, keel=two_keel, grip=22, blade_out=(-8, -7), keel_out=(14, 5), beam=95, half=4.2,
                arcs=True, tones=("ffffff", "bfeaff", "58b4ff", "2f6cf0"), struts=[((-7, 3), (-12, 10)), ((-4, 6), (-3, 12)), ((5, -5), (0, -13)), ((-3, -6), (-6, -11))], fist=(118, 16)),
}


def body(name, open_, glass=True):
    """The sword itself, open_ 0 (shut) to 1."""
    s = SWORDS[name]
    a = Art(*s["size"])
    x, y = s["at"]
    move = lambda out: At(a, x + int(round(out[0] * open_)), y + int(round(out[1] * open_)))
    if open_ > 0.3:
        for p, q in s["struts"]:
            At(a, x, y).L([p, q], s["mat"], 2), At(a, x + 1, y).L([p, q], "mgear", 1)
    s["blade"](move(s["blade_out"]))
    s["keel"](move(s["keel_out"]))
    d = At(a, x, y)
    hub(d, s["mat"], s["grip"])
    ring(d, s["mat"], glass and open_ > 0)
    return a.render()


# ---- the beam ------------------------------------------------------------------------------------------------------------------------

BEAM_FRAMES = 8


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def beam(name, frame, grown=1.0, flash=0.0):
    """The light as a layer of its own, under the sword: a white core, waves that run out to the point, a soft glow round it. It loops after
    BEAM_FRAMES. grown = how far it is out; flash = thicker and whiter (as it bursts out)."""
    s = SWORDS[name]
    w, h = s["size"]
    px = np.zeros((h, w, 4), dtype=np.uint8)
    x0, y0 = s["at"]
    t = frame / BEAM_FRAMES
    long = s["beam"] * grown + (1.2 * math.sin(t * math.tau) if grown >= 1 else 0)
    if long < 4:
        return px
    tones = [rgb(c) for c in s["tones"]]
    for x in range(0, x0 - 5):
        u = x0 - x                                                                     # how far out from the ring
        if u > long:
            continue
        taper = min(1.0, math.sqrt((long - u + 0.5) / 18))
        wave = math.sin((u / 16 - t) * math.tau)                                       # (runs outward: one step a loop)
        half = s["half"] * taper * (1 + 0.35 * flash) + 0.45 * wave * taper
        crest = max(0.0, 1 - abs((u / 32 - t) % 1.0 - 0.25) / 0.25)                                             # a brighter stretch that travels
        for y in range(-9, 10):
            v = abs(y)
            if v <= half * (0.2 + 0.35 * crest + 0.6 * flash):
                c, al = tones[0], 255
            elif v <= half * (0.6 + 0.2 * crest):
                c, al = tones[1], 255
            elif v <= half:
                c, al = tones[2], 255
            elif v <= half + 1:
                c, al = tones[3], 150 + int(60 * wave)
            elif v <= half + 2:
                c, al = tones[3], 60 + int(30 * wave)
            else:
                continue
            if 0 <= y0 + y < h:
                px[y0 + y, x] = (*c, al)
    dice = np.random.default_rng(5)
    for _ in range(7):                                                                 # motes that leave it and stream away
        u0, side, off = dice.uniform(12, s["beam"] - 14), dice.choice((-1, 1)), dice.uniform(0, 1)
        k = (t + off) % 1.0
        u = u0 + 14 * k
        x, y = int(round(x0 - u)), int(round(y0 + side * (s["half"] + 0.8 + 2.4 * k)))
        if u < long and 0 <= y < h and 0 <= x < w and k < 0.85:
            px[y, x] = (*tones[1 if k < 0.5 else 2], 255 if k < 0.5 else 170)
    if s.get("arcs") and grown >= 1 and frame % 4 < 2:                                 # small lightning off the beam
        side, u = (1, 38) if frame < 4 else (-1, 74)
        for i, v in enumerate((0, 1, 2, 1, 2, 3, 2, 3, 1, 0)):
            y, x = int(round(y0 + side * (s["half"] + 0.5 + v))), x0 - u - i - (frame % 4)
            px[y, x] = (*tones[1 if i % 3 else 0], 255)
    return px


# ---- the arts' signs -----------------------------------------------------------------------------------------------------------------

ARTS = {   # id -> colour, shine, the sign (9 x 9, upright when the sword points up). Simplified: its corners lie outside the round glass
    "enchant": ("b06cff", "f0dcff", ("..#...#..", "..#.#.#.#", ".#######.", "..#..#...", ".##.#####", "#.#..#.#.", "..#.#.#..", "..#.#..#.", "..#...#..")),
    "buster": ("5c86ff", "dce6ff", ("..#....#.", ".###.##..", "..#..#...", ".###.####", ".#.#.#.#.", ".###.#.#.", "..#..#.#.", ".####..#.", "..#....#.")),
    "smash": ("ff4a48", "ffdcd4", ("...#.##..", ".###.#.#.", "..##.#.##", ".###.##..", "...#.#.#.", "..####...", "....#....", ".#######.", "...##....")),
    "speed": ("52d4ff", "e4faff", ("....#....", "..######.", "#.#......", ".##.#....", "..#.####.", ".####.#..", "..#######", ".#..#.#..", "...#...#.")),
    "shield": ("ffd23c", "fff8d4", ("....###..", "..##.#...", "..######.", "..#..#...", "..#.####.", "..#.#..#.", ".#..####.", ".#..#..#.", "....####.")),
    "jump": ("4cf05c", "e0ffdc", ("..#.#....", ".####.##.", "..#.#..#.", ".###.#.##", "..#.##.#.", "####.#.##", "..#.#..#.", ".#..#..#.", "...##.##.")),
    "armor": ("ffa03c", "ffecd0", ("..#..#...", ".#.#.###.", "#.#.#.#..", ".###.###.", "..#......", ".###.###.", "..#..#.#.", ".###.###.", "....####.")),
    "purge": ("38f0a4", "d8fff0", (".....#...", ".###.####", "..#.##.#.", ".#..##...", ".##.####.", "##.##..#.", ".##.#.#..", "..##..#..", "...#.#.#.")),
    "cyclone": ("c4e4f4", "ffffff", ("....#....", "..#####..", "...#.#...", ".#######.", "....#....", ".###.###.", ".#.#.#.#.", ".###.###.", "..#...#..")),
    "eater": ("d060a0", "ffdcf0", (".....#...", ".##.#.#..", ".##....#.", ".##.###..", ".##.#.#..", "....###..", "....#..#.", "....###..", "....#..#.")),
}
# The ring is empty and only glows; a sign lights up when she uses an art, stays while it lasts, and goes out. Never one after the other.


def sign(name, art, k=1.0):
    """The art's sign in the ring, as a layer over the sword: its top toward the point. k = how far it has lit up (over 1 = the first flash)."""
    s = SWORDS[name]
    w, h = s["size"]
    px = np.zeros((h, w, 4), dtype=np.uint8)
    x0, y0 = s["at"]
    base, shine, rows = ARTS[art]
    base, shine = np.array(rgb(base)), np.array(rgb(shine))
    for y in range(-5, 6):
        for x in range(-5, 6):
            if math.hypot(x, y) < 5.4:                                                 # the glass takes its colour
                px[y0 + y, x0 + x] = (*(base * (0.1 + 0.14 * (math.hypot(x, y) > 4.6)) * min(k, 1.3)).astype(int), int(255 * min(1.0, k * 1.3)))
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == "#":
                x, y = r - 4, 4 - c                                                    # a quarter turn to the left
                if math.hypot(x, y) < 5.8:
                    f = max(0.0, min(1.0, 0.5 + (k - 1) * 0.8))
                    px[y0 + y, x0 + x] = (*np.clip(base * (1 - f) + shine * f, 0, 255).astype(int), int(255 * min(1.0, k)))
    return px


def layers(*ls):
    out = Image.fromarray(ls[0], "RGBA")
    for l in ls[1:]:
        out.alpha_composite(Image.fromarray(l, "RGBA"))
    return out


# waking up: (open, beam grown, flash), seconds
WAKE = [((0, 0, 0), 0.5), ((0.01, 0, 0), 0.14), ((0.25, 0, 0), 0.05), ((0.7, 0, 0), 0.05), ((1.12, 0, 0), 0.06), ((1.0, 0, 0), 0.1),
        ((1.0, 0.12, 1), 0.05), ((1.0, 0.45, 1), 0.05), ((1.0, 0.8, 0.8), 0.05), ((1.0, 1.0, 0.5), 0.06)]
_BODIES = {}


def frame(name, open_=1.0, grown=1.0, flash=0.0, lit=0.0, art="buster", n=0):
    key = (name, open_)
    if key not in _BODIES:
        _BODIES[key] = body(name, open_)
    ls = [beam(name, n, grown, flash), _BODIES[key]]
    if lit:
        ls.append(sign(name, art, lit))
    return layers(*ls)


def glow(i, of):
    """How far a sign is lit in frame i of its stay: it flares up, burns, and goes out over the last few."""
    return {0: 0.4, 1: 1.9, 2: 1.6, 3: 1.3}.get(i, min(1.0, (of - i) / 5))


def play(name):
    """The show close up as (frame, seconds): shut, waking, the beam alone, one art, the beam alone, shut again."""
    out = [(frame(name, *w), sec) for w, sec in WAKE]
    n = 0
    for lit, count in ((False, 32), (True, 32), (False, 16)):
        for i in range(count):
            k = glow(i, count) if lit else 0
            out.append((frame(name, flash=0.35 * min(1, k), lit=k, n=n % BEAM_FRAMES), 0.07))
            n += 1
    return out + [(frame(name, o, g, 0), sec) for (o, g, f), sec in reversed(WAKE)]


# ---- for the game --------------------------------------------------------------------------------------------------------------------

IDS = {"w_light_on": "one", "w_light_two": "two"}
OPENS = (0, 0.01, 0.25, 0.7, 1.12, 1.0)                                               # row 0: shut, the ring lit, and on until it stands open
BURST = ((0.12, 1), (0.45, 1), (0.8, 0.8), (1.0, 0.5))                                # row 3: the beam bursting out (grown, flash)
USED = ("buster", "speed", "jump", "cyclone", "shield", "enchant")                    # rows 4 and 5: the signs in use, calm and flaring up


def entry(name, awake, id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    def paint(a):
        a.done = np.asarray(frame(name) if awake else frame(name, 0, 0)).copy()
    return (id_, label, paint, SWORDS[name]["size"], SWORDS[name]["fist"], tilt)


def sheet(name):
    """Everything that moves, in cells the size of the canvas: OPENS / the beam's loop / the same while an art is on / BURST / signs / signs flaring."""
    w, h = SWORDS[name]["size"]
    out = np.zeros((h * 6, w * BEAM_FRAMES, 4), dtype=np.uint8)
    rows = [[body(name, o) for o in OPENS], [beam(name, n) for n in range(BEAM_FRAMES)], [beam(name, n, 1.0, 0.35) for n in range(BEAM_FRAMES)],
            [beam(name, 0, g, f) for g, f in BURST], [sign(name, a) for a in USED], [sign(name, a, 1.9) for a in USED]]
    for r, row in enumerate(rows):
        for c, px in enumerate(row):
            out[r * h:(r + 1) * h, c * w:(c + 1) * w] = px
    return out


def info(name):
    """The numbers the game needs: a cell's size, and where its corner lies from the middle of her fist."""
    s = SWORDS[name]
    return dict(file=f"wieldpart_light_{name}_00.png", cell=list(s["size"]), at=[-s["fist"][0] - 0.5, -s["fist"][1] - 0.5], fps=14, arts=list(USED))


def write(out_dir):
    for name in SWORDS:
        Image.fromarray(sheet(name), "RGBA").save(os.path.join(out_dir, info(name)["file"]))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in SWORDS:
        z, bg = 5, (60, 66, 84, 255)
        frames, times = [], []
        for im, sec in play(name):
            b = Image.new("RGBA", (im.width + 6, im.height + 6), bg)
            b.alpha_composite(im, (3, 3))
            frames.append(b.resize((b.width * z, b.height * z), 0).convert("RGB")), times.append(int(round(sec * 1000)))
        frames[0].save(os.path.join(out, f"light_{name}.gif"), save_all=True, append_images=frames[1:], duration=times, loop=0)
        still = [frame(name, 0, 0), frame(name), frame(name, flash=0.35, lit=1.0, n=3)]
        b = Image.new("RGBA", (still[0].width + 6, sum(i.height + 6 for i in still)), bg)
        for i, im in enumerate(still):
            b.alpha_composite(im, (3, 3 + i * (im.height + 6)))
        b.resize((b.width * 8, b.height * 8), 0).convert("RGB").save(os.path.join(out, f"light_{name}_still.png"))
