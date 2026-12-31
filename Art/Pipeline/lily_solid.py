"""Things made by somebody (metal, glass, cloth) as small pixel art: solids put together from simple forms, turned any way, lit by the one
light from the upper left and brought down to a ramp of six tones (lily_relief). A thing can lie tilted, tumble, or lose a part.
Model axes: x right, y up, z toward us. A picture pixel is one unit.
"""
import numpy as np

from lily_relief import RAMPS, grown, noise

SUN = np.array([-0.50, 0.72, 0.48])
SUN = SUN / np.linalg.norm(SUN)
HALF = SUN + np.array([0, 0, 1.0])
HALF = HALF / np.linalg.norm(HALF)


def turn(rx=0, ry=0, rz=0):
    """Turned about x, then y, then z (degrees)."""
    a, b, c = np.radians((rx, ry, rz))
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


# ---- forms: each gives how far a point is from it ---------------------------------------------------------------------------------

def at(form, pos=(0, 0, 0), rot=(0, 0, 0)):
    R, o = turn(*rot), np.array(pos, float)
    plain = not any(rot)
    def f(p):
        q = p - o
        return form(q if plain else q @ R)
    return f


def box(a, b, c, r=0.8):
    s = np.array([a, b, c], float) - r
    def f(p):
        q = np.abs(p) - s
        return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - r
    return f


def ball(r):
    return lambda p: np.sqrt((p ** 2).sum(-1)) - r


def egg(a, b, c):
    s = np.array([a, b, c], float)
    def f(p):
        k = np.sqrt(((p / s) ** 2).sum(-1))
        return (k - 1) * min(a, b, c)
    return f


def disc(r, h, axis=1, e=0.4):
    """A cylinder of half height h along an axis."""
    others = [i for i in range(3) if i != axis]
    def f(p):
        q0 = np.hypot(p[..., others[0]], p[..., others[1]]) - r + e
        q1 = np.abs(p[..., axis]) - h + e
        return np.hypot(np.maximum(q0, 0), np.maximum(q1, 0)) + np.minimum(np.maximum(q0, q1), 0) - e
    return f


def rod(a, b, r, r2=None):
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    r2 = r if r2 is None else r2
    def f(p):
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        return np.sqrt(((p - a - t[..., None] * ab) ** 2).sum(-1)) - (r + (r2 - r) * t)
    return f


def rods(points, r):
    return join(*[rod(a, b, r) for a, b in zip(points, points[1:])])


def ring(big, small, axis=1):
    others = [i for i in range(3) if i != axis]
    return lambda p: np.hypot(np.hypot(p[..., others[0]], p[..., others[1]]) - big, p[..., axis]) - small


def spun(profile, wall=None):
    """Turned on a lathe about y: profile = (radius, y) from top to bottom; wall = hollow, so thick."""
    pts = np.array(profile, float)
    def f(p):
        x, y = np.hypot(p[..., 0], p[..., 2]), p[..., 1]
        d = np.full(x.shape, 1e9)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            ex, ey = x1 - x0, y1 - y0
            t = np.clip(((x - x0) * ex + (y - y0) * ey) / (ex * ex + ey * ey), 0, 1)
            d = np.minimum(d, np.hypot(x - x0 - t * ex, y - y0 - t * ey))
        if wall:
            return d - wall
        order = np.argsort(pts[:, 1])
        inside = (x < np.interp(y, pts[order, 1], pts[order, 0])) & (y < pts[:, 1].max()) & (y > pts[:, 1].min())
        cap = np.maximum(np.maximum(y - pts[:, 1].max(), pts[:, 1].min() - y), 0)
        lid = np.where(x < np.interp(y, pts[order, 1], pts[order, 0]), np.where(inside, -np.minimum(d, np.minimum(pts[:, 1].max() - y, y - pts[:, 1].min())), cap), d)
        return lid
    return f


def join(*fs):
    return lambda p: np.minimum.reduce([f(p) for f in fs])


def melt(k, *fs):
    """Run into one another, with a fillet of about k."""
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            e = g(p)
            h = np.clip(0.5 + 0.5 * (e - d) / k, 0, 1)
            d = e * (1 - h) + d * h - k * h * (1 - h)
        return d
    return f


def less(form, *cuts, k=0.0):
    """Without the cuts; k = a soft edge (a dent)."""
    def f(p):
        d = form(p)
        for c in cuts:
            e = -c(p)
            if k:
                h = np.clip(0.5 - 0.5 * (d - e) / k, 0, 1)
                d = d * (1 - h) + e * h + k * h * (1 - h)
            else:
                d = np.maximum(d, e)
        return d
    return f


def both(*fs):
    return lambda p: np.maximum.reduce([f(p) for f in fs])


def half(axis, sign, where=0.0):
    """Everything on one side of a level: sign 1 = above it."""
    return lambda p: (where - p[..., axis]) * sign


# ---- the thing --------------------------------------------------------------------------------------------------------------------

class Part:
    """paint(q, light) -> [(mask, material or None, added light)]: q = the points in the part's own place on the model."""
    def __init__(self, name, form, mat, paint=None, shine=0.0, rough=0.0, grain=3.0, tight=24, lift=0.0, own=None):
        self.name, self.form, self.mat, self.paint = name, form, mat, paint
        self.shine, self.rough, self.grain, self.tight, self.lift, self.own = shine, rough, grain, tight, lift, own


def render(parts, w, h, mid, rot=(0, 0, 0), look=16, size=1.0, ss=3, floor=None, reach=70, lines=True):
    """-> (h, w, 4) picture; mid = where the model's 0 lies in it (x right, y down); look = degrees we look down on it.
    floor: the row nothing is drawn under."""
    n = h * w * ss * ss
    yy, xx = np.mgrid[0:h * ss, 0:w * ss]
    ox, oy = ((xx + 0.5) / ss - mid[0]) / size, (mid[1] - (yy + 0.5) / ss) / size
    R = turn(look, 0, 0) @ turn(*rot)                                        # model -> camera
    start = np.stack([ox.ravel(), oy.ravel(), np.full(n, float(reach))], -1) @ R
    way = np.array([0, 0, -1.0]) @ R
    t = np.zeros(n)
    hit = np.zeros(n, bool)
    live = np.arange(n)
    who = np.zeros(n, int)
    def field(p, tell=False):
        d = np.stack([q.form(p) for q in parts])
        return (d.min(0), d.argmin(0)) if tell else d.min(0)
    for _ in range(90):
        p = start[live] + way * t[live, None]
        d, k = field(p, True)
        near = d < 0.03
        hit[live[near]], who[live[near]] = True, k[near]
        t[live] += np.maximum(d * 0.88, 0.02)
        live = live[~near & (t[live] < reach * 2)]
        if not len(live):
            break
    idx = np.nonzero(hit)[0]
    light = np.zeros(n)
    names = [None]
    mat = np.zeros(n, int)
    if len(idx):
        p = start[idx] + way * t[idx, None]
        e = 0.12
        g = np.stack([field(p + np.eye(3)[a] * e) - field(p - np.eye(3)[a] * e) for a in range(3)], -1)
        g /= np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)
        wo = who[idx]
        for k, q in enumerate(parts):
            m = wo == k
            if q.rough and m.any():                                           # beaten, crumpled
                pp = p[m] / q.grain
                b = np.stack([noise(pp[:, 0] + pp[:, 2] * 0.7 + 9 * a, pp[:, 1] - pp[:, 2] * 0.6, 3 + a) - 0.5 for a in range(3)], -1)
                g[m] = g[m] + b * q.rough
        g /= np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)
        cam = g @ R.T
        lit = cam @ SUN
        sun = SUN @ R
        shade = np.ones(len(idx))                                             # what stands between it and the light
        s = np.full(len(idx), 1.2)
        for _ in range(14):
            d = field(p + g * 0.4 + sun * s[:, None])
            shade = np.minimum(shade, np.clip(0.35 + 2.2 * d / s, 0, 1))
            s += np.clip(d, 0.7, 6)
        near = np.clip(field(p + g * 2.6) / 2.6, 0, 1) * 0.5 + np.clip(field(p + g * 6) / 6, 0, 1) * 0.5
        v = 0.13 + 0.53 * np.clip(lit, 0, 1) ** 1.15 * (0.25 + 0.75 * shade) + 0.09 * np.clip(cam[:, 1], -1, 1) + 0.12 * near
        gloss = np.clip(cam @ HALF, 0, 1)
        for k, q in enumerate(parts):
            m = wo == k
            if not m.any():
                continue
            v[m] += q.shine * gloss[m] ** q.tight * (0.3 + 0.7 * shade[m]) + q.lift
            if q.mat not in names:
                names.append(q.mat)
            ids = np.full(m.sum(), names.index(q.mat))
            if q.paint:
                pts = p[m]
                if q.own is not None:
                    pts = (pts - np.array(q.own[0], float)) @ turn(*q.own[1])
                add = np.zeros(m.sum())
                for mask, name, more in q.paint(pts, v[m]):
                    if name:
                        if name not in names:
                            names.append(name)
                        ids[mask] = names.index(name)
                    add = np.where(mask, add + more, add)
                v[m] += add
            mat[idx[m]] = ids
        light[idx] = v
    # down to pixels: the material most of it is made of, and that one's light
    def small(a):
        return a.reshape(h, ss, w, ss).transpose(0, 2, 1, 3).reshape(h, w, -1)
    M, L, D, P = small(mat), small(light), small(np.where(hit, t, 1e3)), small(np.where(hit, who, -1))
    count = np.stack([(M == k).sum(-1) for k in range(len(names))], -1)
    solid = count[..., 0] <= ss * ss * 0.5
    count[..., 0] = 0
    pick = count.argmax(-1)
    same = M == pick[..., None]
    tone = np.where(same, L, 0).sum(-1) / np.maximum(same.sum(-1), 1)
    deep = np.where(same, D, 0).sum(-1) / np.maximum(same.sum(-1), 1)
    part = np.median(np.where(M == pick[..., None], P, -1), axis=-1)
    px = np.zeros((h, w, 4), np.uint8)
    six = 1 + np.floor(np.clip(tone, 0, 0.999) * 6).astype(int)
    if lines:                                                                  # where one part stands clear in front of another
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            o = np.roll(deep, (dy, dx), (0, 1))
            f = np.roll(solid, (dy, dx), (0, 1)) & solid
            behind = f & (deep - o > 2.6)
            six = np.where(behind, np.minimum(six, 1), six)
    for _ in range(2):                                                         # no lonely pixels
        for k in range(1, len(names)):
            here = solid & (pick == k)
            alike = sum((np.roll(six, s, (0, 1)) == six) & np.roll(here, s, (0, 1)) for s in ((0, 1), (0, -1), (1, 0), (-1, 0)))
            near_n = sum(np.roll(here, s, (0, 1)).astype(int) for s in ((0, 1), (0, -1), (1, 0), (-1, 0)))
            near_s = sum(np.where(np.roll(here, s, (0, 1)), np.roll(six, s, (0, 1)), 0) for s in ((0, 1), (0, -1), (1, 0), (-1, 0)))
            lone = here & (alike == 0) & (near_n >= 3)
            six[lone] = np.round(near_s[lone] / near_n[lone]).astype(int)
    edge = grown(solid) & ~solid
    for k in range(1, len(names)):
        m = solid & (pick == k)
        px[m, :3], px[m, 3] = RAMPS[names[k]][six[m]], 255
    around = np.zeros((h, w), int)
    for s in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        q = np.roll(np.where(solid, pick, 0), s, (0, 1))
        around = np.where(around == 0, q, around)
    for k in range(1, len(names)):
        m = edge & (around == k)
        px[m, :3], px[m, 3] = RAMPS[names[k]][0], 255
    if floor is not None:
        px[floor + 1:] = 0
    return px
