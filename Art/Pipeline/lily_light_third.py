"""The third sword of light (after the user's pictures, 2026-12-31): see-through teal light. An open fishbone of barbed strips round a beam
of light (the same beam as the first two stages'), a large triangular point with a hollow in it, an empty ring between two swept fins, an hourglass guard, an arrowhead at the grip's end.
The frame has no shine of its own: the beam lights it from within, most where it is near. In the game it is
one sheet like the other two, wieldpart_light_three_00.png (LightBlade.cs), except that its lit pictures are the whole sword at once.

    python -I Art/Pipeline/lily_light_third.py <out.png>      the still, enlarged
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds  # (first: it loads the next one itself)
import lily_light_swords as lls

SIZE = (134, 47)
AT = (81, 23)                                                                          # the ring's middle
FIST = (110, 23)
FRAMES = 8                                                                            # one loop of the light (about 0.08 s each)
SX, SY = 12.2, 9.4                                                                     # the picture's pixels to one of ours (a little taller: room to see through)


def X(u):
    return AT[0] + 0.5 + (u - 937) / SX


# one half (u along the straightened picture, v away from its line); the other is its mirror
STRIP = [(3, 0), (30, 27), (70, 52), (112, 68), (180, 82), (192, 68), (260, 70), (312, 84), (362, 112), (352, 72), (392, 66), (440, 66), (520, 82), (590, 114), (656, 156), (656, 102),
         (682, 94), (745, 114), (815, 158), (808, 98), (772, 74), (735, 52), (660, 44), (150, 40), (150, 0)]
FIN = [(842, 142), (893, 150), (900, 166), (960, 160), (1012, 138), (1070, 106), (1112, 96), (1195, 110), (1195, 62), (1130, 48), (1060, 66), (1005, 92), (940, 112), (870, 112), (846, 116)]
STRUTS = [[(846, 118), (872, 118), (888, 70), (868, 62)], [(915, 116), (948, 116), (948, 70), (918, 70)], [(986, 100), (1012, 90), (1000, 50), (980, 60)],
          [(735, 78), (775, 78), (812, 24), (800, 0), (770, 0), (762, 30)], [(780, 96), (872, 60), (868, 34), (790, 62)]]
BONES = [[(215, 14), (330, 60), (352, 48), (262, 14)], [(400, 14), (585, 84), (610, 64), (452, 14)], [(560, 14), (728, 92), (752, 70), (612, 14)]]      # the weave between rod and strips, fainter
HOLES = [[(188, 40), (300, 38), (300, 20), (188, 20)], [(338, 40), (505, 58), (520, 48), (480, 20), (338, 20)], [(530, 20), (632, 100), (648, 66), (612, 20)], [(655, 20), (690, 80), (748, 92), (770, 52), (760, 20)]]      # what one sees through, beside the beam
HOLLOW = [(62, 0), (98, 22), (124, 14), (138, 22), (170, 0)]
GUARD = [(985, 62), (1010, 66), (1150, 24), (1150, 0), (985, 0)]
MESH = [(1012, 36), (1096, 0), (1012, 0)]                                              # the darker middle of the hourglass
GRIP = [[(1140, 44), (1172, 44), (1172, 0), (1140, 0)], [(1172, 16), (1196, 26), (1236, 15), (1375, 15), (1386, 22), (1408, 22), (1408, 0), (1172, 0)]]
HEAD = [(1402, 84), (1428, 80), (1480, 42), (1528, 0), (1478, 0), (1440, 30), (1404, 50)]
SPIKE = [(1405, 18), (1500, 0), (1405, 0)]


def mask(*polys, z=8, both=True):
    """Pixels more than half covered by the shapes (and their mirror)."""
    im = Image.new("L", (SIZE[0] * z, SIZE[1] * z), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        for s in (1, -1) if both else (1,):
            d.polygon([(X(u) * z, (AT[1] + 0.5 - s * v / SY) * z) for u, v in p], fill=255)
    a = np.asarray(im, dtype=float).reshape(SIZE[1], z, SIZE[0], z).mean(axis=(1, 3))
    return a > 110


def around(m):
    """The pixels right beside a mask (up, down, left, right)."""
    p = np.pad(m, 1)
    return (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]]
dx, dy = xx - AT[0], yy - AT[1]
dist = np.hypot(dx, dy)

ring = (dist < 7.6) & (dist >= 5.4)
opening = dist < 5.4
holes = mask(*HOLES)
strip = mask(STRIP) & ~mask(HOLLOW) & ~opening & ~holes
for u, v in ((326, 62), (640, 92)):                                                    # the round nicks behind the barbs
    for s in (1, -1):
        x, y = int(round(X(u) - 0.5)), int(round(AT[1] - s * v / SY))
        strip[y, x] = strip[y, x - 1] = False
fin, struts, bones = mask(FIN), mask(*STRUTS) & ~opening, mask(*BONES) & ~holes
rod = (np.abs(dy) <= 2) & (xx >= X(150)) & (xx <= X(806)) & (np.abs(dy) <= (xx - X(146)) * 0.9 + 0.5)
slit = (np.abs(dy) == 3) & (xx >= X(168)) & (xx <= X(760)) & ~mask(*BONES)                    # one sees through beside the rod
strip &= ~slit & ~rod
guard, mesh = mask(GUARD) & ~opening & (dist > 7), mask(MESH) & (dist > 7.6)
grip, head, spike = mask(*GRIP), mask(HEAD), mask(SPIKE)
handle = (guard | grip | head | spike) & ~ring
blade = (strip | fin | struts) & ~ring
solid = blade | ring | handle | rod


def outside(m):
    """Everything one reaches from the border without crossing the mask: not the openings within it."""
    o = np.zeros_like(m)
    o[0], o[-1], o[:, 0], o[:, -1] = True, True, True, True
    while True:
        more = around(o) & ~m
        if not more.any():
            return o
        o |= more


OUT = outside(solid | bones)


def frame(n=0, power=1.0, grown=1.0, flash=0.0, awake=True):
    """One step of the glow (0 to FRAMES - 1). power = how far the frame is lit (0 = asleep), grown = how far the beam is out (0 = none),
    flash = the beam thicker and whiter, awake = the ring glows."""
    reach = grown
    t = n / FRAMES
    out = np.zeros((SIZE[1], SIZE[0], 4))
    breath = 0.5 + 0.5 * math.sin(t * math.tau)

    def lay(m, colour, alpha):
        colour, alpha = np.broadcast_to(colour, out[..., :3].shape), np.broadcast_to(np.asarray(alpha, dtype=float), m.shape)
        a = np.where(m, alpha / 255, 0)[..., None]
        old = out[..., 3:] / 255
        now = a + old * (1 - a)
        out[..., :3] = np.where(now > 0, (colour * a + out[..., :3] * old * (1 - a)) / np.maximum(now, 1e-6), 0)
        out[..., 3:] = now * 255

    # the beam's numbers, as in the first two stages (lily_light_swords.beam): waves that run outward, a brighter stretch that travels
    u = (AT[0] - xx).astype(float)
    long = (AT[0] - X(140)) * reach + (1.0 * math.sin(t * math.tau) if reach >= 1 else 0)
    taper = np.minimum(1.0, np.sqrt(np.clip((long - u + 0.5) / 16, 0, 1)))
    wave = np.sin((u / 16 - t) * math.tau)
    crest = np.clip(1 - np.abs((u / 32 - t) % 1.0 - 0.25) / 0.25, 0, 1)
    half = 2.3 * taper * (1 + 0.35 * flash) + 0.45 * wave * taper
    inbeam = (u >= 7) & (u <= long) & (reach > 0)
    v = np.abs(dy)
    lit = np.exp(-(v / 6.0) ** 2) * np.where(u > 0, 1, np.exp(-(u / 16.0) ** 2)) * (0.46 + 0.16 * crest + 0.08 * breath) * power      # how much of its light falls here

    # the glow round it: three soft steps, blue close by and a breath of violet outside
    near, seen = solid | bones, []
    grown = near.copy()
    for step in range(3):
        rim = around(grown) & OUT
        seen.append(rim)
        grown = grown | rim
    behind = xx > X(1180)                                                              # (hardly any round her hand)
    for rim, colour, alpha in zip(seen, ("1c86c8", "3fb4f4", "7f8cff"), (165, 62 + 34 * breath, 22 + 24 * breath)):
        k = power if colour != "1c86c8" else 1.0
        lay(rim & ~opening, rgb(colour), np.minimum(alpha * k, 230) * np.where(behind & (colour != "1c86c8"), 0.35, 1))

    # the strips: see-through teal, bluer toward the fins, softly lit from the beam; the rim only a step lighter, no line of white on it
    far = np.clip((xx - 3) / 92, 0, 1)
    base = mix(np.broadcast_to(rgb("28b8bc"), out[..., :3].shape), rgb("2488c6"), far)
    glow = mix(base, rgb("8ce6fa"), lit)
    lay(bones & ~solid, glow, 120 + 70 * lit)
    inner = blade & ~around(OUT)                                                        # (a rim on the outside only: the openings stay clean)
    lay(inner, glow, 165 + 50 * lit)
    lay(blade & ~inner, mix(glow, rgb("86ecee"), np.full(xx.shape, 0.5)), 215)

    # the hourglass, the grip and the arrowhead: the same light, calmer and closer
    lay(handle, mix(np.broadcast_to(rgb("3aa9c8"), out[..., :3].shape), rgb("1d6f9c"), np.clip((dy + 3) / 7, 0, 1)), 235)
    lay(handle & ~np.roll(handle, 1, axis=0), rgb("74d2e0"), 240)
    lay(mesh, np.where(((xx + yy) % 2 == 0)[..., None], rgb("14587f"), rgb("2b87ac")), 225)
    lay(spike & (dy == 0), rgb("b4f0f8"), 245)
    lay(np.isin(xx, [int(X(1156)), int(X(1390))]) & grip, rgb("66cce0"), 240)

    # the beam: over the openings a haze of it, then its soft edge, and white in the middle
    lay(~OUT & ~solid & inbeam & (v <= half + 5), rgb("58b4ff"), 60 * np.clip(1 - (v - half) / 5.5, 0, 1))
    tones = [rgb(c) for c in lls.SWORDS["two"]["tones"]]
    lay(inbeam & (v > half + 1) & (v <= half + 2), tones[3], 70 + 25 * wave)
    lay(inbeam & (v > half) & (v <= half + 1), tones[3], 160 + 50 * wave)
    lay(inbeam & (v <= half), tones[2], 255)
    lay(inbeam & (v <= half * (0.6 + 0.2 * crest + 0.2 * flash)), tones[1], 255)
    lay(inbeam & (v <= half * (0.2 + 0.35 * crest + 0.6 * flash)), tones[0], 255)

    out[..., :3] = mix(out[..., :3], rgb("3a5f74"), np.full(xx.shape, 0.5 * (1 - min(1.0, power))))      # (asleep: dull, no light in it)

    # the ring: a glowing band, white on the inside, nothing in the middle but a breath of light along the rim
    if not awake:
        lay(ring, mix(np.broadcast_to(rgb("2f6c86"), out[..., :3].shape), rgb("6fa3b4"), np.clip((6.9 - dist) / 1.2, 0, 1)), 240)
        return np.clip(np.round(out), 0, 255).astype(np.uint8)
    lay(ring, mix(np.broadcast_to(rgb("35b4dc"), out[..., :3].shape), rgb("c8f6ff"), np.clip((6.9 - dist) / 1.2, 0, 1)), 245)
    lay(opening & (dist >= 4.2), rgb("a8f4ff"), (70 + 70 * breath))

    return np.clip(np.round(out), 0, 255).astype(np.uint8)


# ---- for the game: the same rows as the first two stages' sheet ------------------------------------------------------------------------

OPENS = ((0, False), (0, True), (0.25, True), (0.5, True), (0.75, True), (1.0, True))  # asleep, the ring lit, and the frame brightening


def entry(awake, id_, label, tilt):
    """A row for lily_finds.WEAPONS."""
    def paint(a):
        a.done = frame(2) if awake else frame(0, 0, 0, 0, False)
    return (id_, label, paint, SIZE, FIST, tilt)


def sign(art, k=1.0):
    """A sign of the first two stages, in this one's ring."""
    x0, y0 = lls.SWORDS["one"]["at"]
    s = np.asarray(lls.sign("one", art, k))
    ys, xs = np.nonzero(s[..., 3])
    out = np.zeros((SIZE[1], SIZE[0], 4), dtype=np.uint8)
    out[ys + AT[1] - y0, xs + AT[0] - x0] = s[ys, xs]
    return out


def sheet():
    w, h = SIZE
    out = np.zeros((h * 6, w * FRAMES, 4), dtype=np.uint8)
    rows = [[frame(0, p, 0, 0, a) for p, a in OPENS], [frame(n) for n in range(FRAMES)], [frame(n, 1.35, 1.0, 0.35) for n in range(FRAMES)],
            [frame(0, 1.0 + 0.3 * f, g, f) for g, f in lls.BURST], [sign(a) for a in lls.USED], [sign(a, 1.9) for a in lls.USED]]
    for r, row in enumerate(rows):
        for c, px in enumerate(row):
            out[r * h:(r + 1) * h, c * w:(c + 1) * w] = px
    return out


def info():
    """As lily_light_swords.info; whole = its lit pictures (rows 1 to 3) are the whole sword, not only the beam."""
    return dict(file="wieldpart_light_three_00.png", cell=list(SIZE), at=[-FIST[0] - 0.5, -FIST[1] - 0.5], fps=14, arts=list(lls.USED), whole=True)


def write(out_dir):
    Image.fromarray(sheet(), "RGBA").save(os.path.join(out_dir, info()["file"]))


if __name__ == "__main__":
    Image.fromarray(frame(3), "RGBA").resize((SIZE[0] * 8, SIZE[1] * 8), 0).save(sys.argv[1])
