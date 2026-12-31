"""Lit pixel art for organic things: every part has a surface (tubes, leaves, crystals), one light from the upper left, a ramp of
six tones and texture along it. Parts keep their material and tone until the picture is finished, so a part laid over another
throws a shadow on it and a pattern can change the material without losing the light.
"""
import numpy as np
from PIL import Image, ImageDraw

LIGHT = np.array([-0.5, -0.66, 0.56])
RAMPS = {}                                   # name -> [line, darkest ... lightest]: 7 colours


def ramp(name, *hexes):
    assert len(hexes) == 7, name
    RAMPS[name] = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in hexes], np.uint8)


def curve(points, steps=18):
    if len(points) == 1:
        return np.array(points, float)
    p = np.array([points[0], *points, points[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])


def noise(x, y, seed=0):
    """Smooth value noise, 0..1."""
    def h(i, j):
        n = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return n - np.floor(n)
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


def grown(m, diagonal=False):
    p = np.pad(m, 1)
    out = p.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)) + (((1, 1), (1, -1), (-1, 1), (-1, -1)) if diagonal else ()):
        out |= np.roll(p, (dy, dx), (0, 1))
    return out[1:-1, 1:-1]


class Relief:
    def __init__(self, w, h, left=0):
        """left: how many columns there are left of x = 0."""
        self.w, self.h, self.left = w, h, left
        self.names = [None]
        self.mat = np.zeros((h, w), int)
        self.tone = np.zeros((h, w), int)             # 0 = the line colour, 1..6
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)
        self.xx -= left

    def id(self, name):
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def lay(self, mask, mat, tone, line=True, shadow=1, inner=1):
        """Puts a part down: a dark line where it meets the background, a dark tone of its own (inner) where it lies on something."""
        if line:
            ring = grown(mask) & ~mask
            on = self.mat > 0
            free = ring & ~on
            self.mat[free], self.tone[free] = self.id(mat), 0
            rest = ring & on
            if inner is not None:
                self.mat[rest], self.tone[rest] = self.id(mat), inner
        if shadow:
            under = np.zeros_like(mask)
            for k in range(1, shadow + 1):
                s = np.zeros_like(mask)
                s[k + 1:, k:] = mask[:-k - 1, :-k]
                under |= s
            under &= ~grown(mask) & (self.mat > 0) & (self.tone > 1)
            self.tone[under] -= 1
        self.mat[mask] = self.id(mat)
        self.tone[mask] = np.clip(np.broadcast_to(tone, mask.shape)[mask], 1, 6)
        return mask

    def near(self, x, y, r):
        """The part of the canvas within r of a point, as slices (working there only is many times faster than on all of it)."""
        x, r = x + self.left, r + 1
        return (slice(max(0, int(np.floor(y - r))), max(0, int(np.ceil(y + r)) + 1)), slice(max(0, int(np.floor(x - r))), max(0, int(np.ceil(x + r)) + 1)))

    def tube(self, points, mat, tex=None, gain=1.0, lift=0.0, flat=1.0, **kw):
        """A form that swells and tapers. tex(t, u, x, y) -> added light; t along it in px, u across it -1..1."""
        parts = points if isinstance(points[0], list) else [points]
        z = np.full((self.h, self.w), -1.0)
        val = np.zeros((self.h, self.w))
        t_, u_ = np.zeros_like(val), np.zeros_like(val)
        for part in parts:
            c = curve(part)
            step = np.gradient(c[:, :2], axis=0) if len(c) > 1 else np.array([[1.0, 0.0]])
            along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]) if len(c) > 1 else np.zeros(1)
            for (x, y, r), (tx, ty), t in zip(c, step, along):
                r = max(r, 0.55)
                w = self.near(x, y, r)
                dx, dy = self.xx[w] - x, self.yy[w] - y
                d2 = dx * dx + dy * dy
                high = np.sqrt(np.maximum(r * r - d2, 0)) + 0.001 * r
                best = (d2 <= r * r) & (high > z[w])
                n = max(1e-6, np.hypot(tx, ty))
                nz = np.sqrt(np.maximum(1 - d2 / (r * r), 0)) * flat
                v = (dx / r * LIGHT[0] + dy / r * LIGHT[1] + nz * LIGHT[2])
                z[w][best] = high[best]
                val[w][best] = v[best]
                t_[w][best] = t
                u_[w][best] = ((dx * -ty + dy * tx) / n / r)[best]
        mask = z >= 0
        v = 0.46 + 0.52 * val * gain + lift
        if tex is not None:
            v = v + tex(t_, u_, self.xx, self.yy)
        return self.lay(mask, mat, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), **kw)

    def leaf(self, points, wide, mat, torn=0, seed=0, vein=4.0, lift=0.0, peak=0.4, heart=None, **kw):
        """A blade along the points (x, y): its lit and its shaded half, a pale midrib, side veins, a torn edge."""
        c = curve([(x, y, 0) for x, y in points], 26)
        step = np.gradient(c[:, :2], axis=0)
        along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))])
        length = along[-1]
        d = np.full((self.h, self.w), 1e9)
        t_, s_, facing = np.zeros_like(d), np.zeros_like(d), np.zeros_like(d)
        for (x, y, _), (tx, ty), t in zip(c, step, along):
            n = max(1e-6, np.hypot(tx, ty))
            w = self.near(x, y, max(wide, 0.62))
            dx, dy = self.xx[w] - x, self.yy[w] - y
            here = np.hypot(dx, dy)
            near = here < d[w]
            d[w][near] = here[near]
            t_[w][near] = t
            s_[w][near] = ((dx * -ty + dy * tx) / n)[near]
            facing[w][near] = (-ty / n) * LIGHT[0] + (tx / n) * LIGHT[1]
        k = t_ / length
        full = np.where(k < peak, np.sin(np.clip(k / peak, 0, 1) * np.pi / 2) ** 0.8, np.cos(np.clip((k - peak) / (1 - peak), 0, 1) * np.pi / 2) ** 0.85) * wide
        side = np.sign(s_)
        edge = full
        if torn:
            bite = noise(t_ / 3.1 + side * 9, side * 5.0, seed)
            edge = full - np.where((bite > 0.7) & (k > 0.25), torn * (bite - 0.7) / 0.3, 0)
        mask = (d <= np.maximum(edge, 0.6)) & (k < 0.999)
        u = np.abs(s_) / np.maximum(full, 0.6)
        v = 0.5 + 0.2 * side * facing * 1.5 - 0.16 * u + 0.1 * (1 - k) + lift
        ribs = ((t_ - np.abs(s_) * 0.9) % vein) < 1.0
        v = np.where(ribs & (u > 0.15) & (u < 0.9), v + 0.16, v)
        v = np.where(d < 0.62, v + 0.3, v)
        self.lay(mask, mat, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), **kw)
        if heart:                                            # another colour spreading from the stalk between the veins
            self.swap(mask & (u < 0.85 - 0.8 * k) & ~ribs & (d >= 0.62), mat, heart)
        return mask

    def poly(self, pts):
        im = Image.new("1", (self.w, self.h))
        ImageDraw.Draw(im).polygon([(float(x) + self.left, float(y)) for x, y in pts], 1, 1)
        return np.array(im)

    def crystal(self, x, y, angle, length, width, mat, seed=0, cap=0.62, split=(0.3, 0.7), off=0.12):
        """A six-sided column seen from the side: three faces with streaks and a glow at the root, and a blunt cap whose faces
        meet a little off the middle (off). cap: its height in widths."""
        a = np.radians(angle)
        ux, uy, vx, vy = np.sin(a), -np.cos(a), np.cos(a), np.sin(a)
        def at(along, across):
            return (x + ux * along + vx * across, y + uy * along + vy * across)
        w = width / 2
        cuts = (-w, -w + width * split[0], -w + width * split[1], w)
        high = min(cap * width, length * 0.45)
        base = length - high
        lows = (base + high * 0.24, base, base + high * 0.06, base + high * 0.36)   # where each edge ends
        top = at(length, off * width)
        whole = self.poly([at(0, cuts[0]), at(lows[0], cuts[0]), top, at(lows[3], cuts[3]), at(0, cuts[3])])
        across = (self.xx - x) * vx + (self.yy - y) * vy
        along = (self.xx - x) * ux + (self.yy - y) * uy
        face = np.where(across < cuts[1], 0, np.where(across < cuts[2], 1, 2))
        turned = -np.sin(a)                                      # leaning left, its left face turns away from the ground
        v = np.choose(face, (0.66 + 0.1 * turned, 0.47, 0.2 + 0.1 * turned))
        streak = noise(across * 1.5 + seed * 3.7, along / 8.0, seed) - 0.5
        v = v + streak * 0.36 + 0.26 * np.clip(1 - along / max(length * 0.5, 1), 0, 1) ** 1.5
        for pts, light in (([at(lows[0], cuts[0]), at(lows[1], cuts[1]), top], 0.86), ([at(lows[1], cuts[1]), at(lows[2], cuts[2]), top], 0.97), ([at(lows[2], cuts[2]), at(lows[3], cuts[3]), top], 0.42)):
            v = np.where(self.poly(pts) & whole & (along > base - 1), light, v)
        self.lay(whole, mat, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), inner=1)
        if width >= 6:
            for i, (light, cut) in enumerate(((5, cuts[1]), (2, cuts[2]))):         # the edges of the column
                m = (np.abs(across - cut) < 0.5) & whole & (along < lows[i + 1]) & (along > length * 0.12)
                self.tone[m] = np.where(streak[m] > -0.22, light, self.tone[m])
        return whole

    def swap(self, mask, frm, to, tone=None):
        m = mask & (self.mat == self.id(frm)) & (self.tone > 0)
        self.mat[m] = self.id(to)
        if tone is not None:
            self.tone[m] = tone

    def dot(self, mat, tone, *pts):
        for x, y in pts:
            x, y = int(round(x)) + self.left, int(round(y))
            if 0 <= x < self.w and 0 <= y < self.h:
                self.mat[y, x], self.tone[y, x] = self.id(mat), tone

    def stroke(self, pts, mat, tone):
        im = Image.new("1", (self.w, self.h))
        ImageDraw.Draw(im).line([(int(round(x)) + self.left, int(round(y))) for x, y in pts], 1)
        m = np.array(im)
        self.mat[m], self.tone[m] = self.id(mat), tone

    def ground(self, base):
        """Cuts everything off level under the row `base`, so nothing dips below the ground and holds the rest up."""
        self.mat[base + 1:] = 0
        self.tone[base + 1:] = 0
        return self

    def tidy(self):
        """Single pixels of a tone nobody around them shares take their neighbours'."""
        for _ in range(2):
            same = np.zeros((self.h, self.w), int)
            around = np.zeros((self.h, self.w), int)
            total = np.zeros((self.h, self.w), int)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                m, t = np.roll(self.mat, (dy, dx), (0, 1)), np.roll(self.tone, (dy, dx), (0, 1))
                like = (m == self.mat) & (t > 0)
                same += like & (t == self.tone)
                around += like
                total += np.where(like, t, 0)
            lone = (self.tone > 0) & (same == 0) & (around >= 3)
            self.tone[lone] = np.round(total[lone] / around[lone]).astype(int)

    def picture(self):
        out = np.zeros((self.h, self.w, 4), np.uint8)
        for i, name in enumerate(self.names):
            if name:
                m = self.mat == i
                out[m, :3] = RAMPS[name][self.tone[m]]
                out[m, 3] = 255
        return out
