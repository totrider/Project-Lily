"""Round forms for small creatures: limbs, tails and bodies as curves that swell and taper, lit as solids from the upper left.
A curve is a list of (x, y, radius); one point is a ball. Several curves given together are one form with one outline.
"""
import numpy as np

from lily_pixels import MAT, grow, rgb


def smooth(points, steps=14):
    """The curve through the points (Catmull-Rom), as many small steps."""
    if len(points) == 1:
        return np.array(points, float)
    p = np.array([points[0], *points, points[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])


def tones(curves, h, w, hi=0.5, lo=-0.3):
    """-1 outside, else 0 light, 1 base, 2 shade, for every pixel."""
    yy, xx = np.mgrid[0:h, 0:w]
    best, light = np.full((h, w), 9e9), np.zeros((h, w))
    for x, y, r in np.concatenate([smooth(c) for c in curves]):
        r = max(r, 0.4)
        d = np.hypot(xx - x, yy - y) - r
        near = d < best
        best = np.where(near, d, best)
        light = np.where(near, ((x - xx) * 0.5 + (y - yy) * 0.86) / r, light)
    out = np.where(light > hi, 0, np.where(light < lo, 2, 1))
    out[best > 0.05] = -1
    return out


def form(cv, curves, mat, outline=True, clip=None, seam=None, edge=None, **kw):
    """Paints the form on a Canvas; returns its mask. seam: where its outline lies on something already painted it has this
    material's shade instead of the dark line (a leg on its own body). edge: another material's line colour for the outline."""
    if not isinstance(curves[0], list):
        curves = [curves]
    t = tones(curves, *cv.px.shape[:2], **kw)
    if clip is not None:
        t = np.where(clip, t, -1)
    mask = t >= 0
    if outline:
        ring, on = grow(mask) & ~mask, cv.px[..., 3] > 0
        cv.px[ring] = (*rgb(MAT[edge or mat][3]), 255)
        if seam:
            inside = on & ~grow(~on)                    # (its outer edge keeps the dark line)
            cv.px[ring & inside] = (*rgb(MAT[seam][2]), 255)
    for i in range(3):
        cv.px[t == i] = (*rgb(MAT[mat][i]), 255)
    return mask
