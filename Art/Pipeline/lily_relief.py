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
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.names = [None]
        self.mat = np.zeros((h, w), int)
        self.tone = np.zeros((h, w), int)             # 0 = the line colour, 1..6
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)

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
                dx, dy = self.xx - x, self.yy - y
                d2 = dx * dx + dy * dy
                high = np.sqrt(np.maximum(r * r - d2, 0)) + 0.001 * r
                best = (d2 <= r * r) & (high > z)
                n = max(1e-6, np.hypot(tx, ty))
                nz = np.sqrt(np.maximum(1 - d2 / (r * r), 0)) * flat
                v = (dx / r * LIGHT[0] + dy / r * LIGHT[1] + nz * LIGHT[2])
                z = np.where(best, high, z)
                val = np.where(best, v, val)
                t_ = np.where(best, t, t_)
                u_ = np.where(best, (dx * -ty + dy * tx) / n / r, u_)
        mask = z >= 0
        v = 0.46 + 0.52 * val * gain + lift
        if tex is not None:
            v = v + tex(t_, u_, self.xx, self.yy)
        return self.lay(mask, mat, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), **kw)

    def leaf(self, points, wide, mat, torn=0, seed=0, vein=4.0, lift=0.0, peak=0.4, **kw):
        """A blade along the points (x, y): its lit and its shaded half, a pale midrib, side veins, a torn edge."""
        c = curve([(x, y, 0) for x, y in points], 26)
        step = np.gradient(c[:, :2], axis=0)
        along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))])
        length = along[-1]
        d = np.full((self.h, self.w), 1e9)
        t_, s_, facing = np.zeros_like(d), np.zeros_like(d), np.zeros_like(d)
        for (x, y, _), (tx, ty), t in zip(c, step, along):
            n = max(1e-6, np.hypot(tx, ty))
            dx, dy = self.xx - x, self.yy - y
            here = np.hypot(dx, dy)
            near = here < d
            d = np.where(near, here, d)
            t_ = np.where(near, t, t_)
            s_ = np.where(near, (dx * -ty + dy * tx) / n, s_)
            facing = np.where(near, (-ty / n) * LIGHT[0] + (tx / n) * LIGHT[1], facing)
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
        return self.lay(mask, mat, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), **kw)

    def poly(self, pts):
        im = Image.new("1", (self.w, self.h))
        ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], 1, 1)
        return np.array(im)

    def crystal(self, x, y, angle, length, width, mat, seed=0, tip=0.34, split=(0.3, 0.68)):
        """A six-sided prism seen from the side: three faces, each running to the point; streaks and a glow inside."""
        a = np.radians(angle)
        ux, uy = np.sin(a), -np.cos(a)                      # along it
        vx, vy = np.cos(a), np.sin(a)                       # across it
        def at(along, across):
            return (x + ux * along + vx * across, y + uy * along + vy * across)
        w = width / 2
        cuts = (-w, -w + width * split[0], -w + width * split[1], w)
        shoulder = length * (1 - tip)
        lows = (shoulder * 0.96, shoulder * 0.88, shoulder * 0.92, shoulder * 1.02)
        apex = at(length, (cuts[1] + cuts[2]) / 2 * 0.6)
        whole = self.poly([at(0, cuts[0]), *(at(l, c) for l, c in ((lows[0], cuts[0]),)), apex, at(lows[3], cuts[3]), at(0, cuts[3])])
        rel_x, rel_y = self.xx - x, self.yy - y
        across = rel_x * vx + rel_y * vy
        along = rel_x * ux + rel_y * uy
        face = np.where(across < cuts[1], 0, np.where(across < cuts[2], 1, 2))
        turned = np.cos(a) - 0.5 * np.sin(a)                 # leaning left it catches more light on the left face
        v = np.choose(face, (0.66 + 0.08 * turned, 0.5, 0.24))
        top = along > np.choose(face, ((lows[0] + lows[1]) / 2, (lows[1] + lows[2]) / 2, (lows[2] + lows[3]) / 2))
        facets = self.poly([at(lows[0], cuts[0]), at(lows[1], cuts[1]), apex]) * 1 + self.poly([at(lows[1], cuts[1]), at(lows[2], cuts[2]), apex]) * 2
        v = np.where(top, np.where(facets == 1, 0.92, np.where(facets >= 2, 0.72, 0.4)), v)
        streak = noise(across * 1.3 + seed * 3.7, along / 7.0, seed)
        v = np.where(~top, v + (streak - 0.5) * 0.34, v)
        v = v + 0.16 * np.clip(1 - along / (length * 0.45), 0, 1)
        self.lay(whole, mat, 1 + np.floor(np.clip(v, 0, 0.999) * 6).astype(int), inner=1)
        for c, l in ((cuts[1], lows[1]), (cuts[2], lows[2])):  # the edges between the faces
            m = np.abs(across - c) < 0.5
            self.tone[m & whole & (along < l) & (self.tone > 0)] = np.clip(self.tone[m & whole & (along < l) & (self.tone > 0)] + (1 if c == cuts[1] else 0), 1, 6)
        rim = whole & (across < cuts[0] + 1.1) & (along > length * 0.2) & (along < lows[0])
        self.tone[rim] = 6
        return whole

    def swap(self, mask, frm, to, tone=None):
        m = mask & (self.mat == self.id(frm)) & (self.tone > 0)
        self.mat[m] = self.id(to)
        if tone is not None:
            self.tone[m] = tone

    def dot(self, mat, tone, *pts):
        for x, y in pts:
            x, y = int(round(x)), int(round(y))
            if 0 <= x < self.w and 0 <= y < self.h:
                self.mat[y, x], self.tone[y, x] = self.id(mat), tone

    def stroke(self, pts, mat, tone):
        im = Image.new("1", (self.w, self.h))
        ImageDraw.Draw(im).line([(int(round(x)), int(round(y))) for x, y in pts], 1)
        m = np.array(im)
        self.mat[m], self.tone[m] = self.id(mat), tone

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
