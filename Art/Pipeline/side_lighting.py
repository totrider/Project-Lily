"""Lighting experiments for the side view: a soft, rounded light-and-shade pass, as static test sprites.
Usage: python side_lighting.py <out dir>

Every skin part (head and neck, torso, near/far leg, near/far arm, tail) is treated as a rounded volume: the distance from its
silhouette gives a height, the height gives a surface normal, and a light from the upper left front turns that into a tone.
The tone is quantised to a ramp of red shades, so the result is clean bands that follow the form (light on the front and top,
darker toward the back and underside, a little bounce light on the very edge) instead of single-pixel noise.
Only skin pixels are recoloured: outlines, cream, eyes, clothes and markings stay as drawn.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_side as ls
from lily_pixels import MAT, rgb

SKIN = [np.array(rgb(MAT["red"][i])) for i in (0, 1, 2)]
# the tone ramp, lightest to darkest: a spark of light, light, base, shade, deep shade
RAMP = [np.array(rgb(h)) for h in ("f9876a", "ee6a4d", "d9432e", "b2332a", "8f2826")]


def skin_mask(a):
    m = np.zeros(a.shape[:2], dtype=bool)
    for c in SKIN + [np.array(rgb("f9876a")), np.array(rgb("8f2826"))]:
        m |= (a[..., :3] == c).all(axis=-1) & (a[..., 3] > 0)
    return m


def distance(m, limit=12):
    """Distance in pixels from the edge of m, inside m (average of the 4- and 8-neighbour distances: roundish, no diagonal blocks)."""
    d4 = np.zeros(m.shape, dtype=float)
    d8 = np.zeros(m.shape, dtype=float)
    cur4, cur8 = m.copy(), m.copy()
    for i in range(1, limit + 1):
        e4 = cur4 & np.roll(cur4, 1, 0) & np.roll(cur4, -1, 0) & np.roll(cur4, 1, 1) & np.roll(cur4, -1, 1)
        e8 = cur8.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                e8 &= np.roll(np.roll(cur8, dy, 0), dx, 1)
        d4 += e4
        d8 += e8
        cur4, cur8 = e4, e8
    return np.where(m, 1 + (d4 + d8) / 2.0, 0.0)


def blur(h, n=1):
    for _ in range(n):
        p = np.pad(h, 1, mode="edge")
        h = sum(p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    return h


HIP_ROW, HIP_X = 81, 44      # top of the dome over the hips, canvas pixels


def parts(a, L, head_end):
    """Label each skin pixel with the part it belongs to (nearer parts win)."""
    skin = skin_mask(a)
    lab = np.zeros(a.shape[:2], dtype=int)
    order = [("far_arm", 1), ("tail", 2), ("far_leg", 3), ("torso", 4), ("near_leg", 5), ("near_arm", 6)]
    for name, i in order:
        lab[L[name] & skin] = i
    lab[:head_end + 1] = np.where(skin[:head_end + 1], 7, 0)       # the head and neck (rows above the shoulders) are one part
    return lab


def light_pass(a, L, light=(-0.55, -0.65, 0.55), radius=5.0, gain=1.6, bias=0.0, head=True, head_end=60, bounce=True, levels=(0.82, 0.60, 0.40, 0.22),
               ramp=None, skip=()):
    """Return a copy of a with the skin relit. levels: thresholds on the brightness (0..1) between the 5 ramp tones."""
    out = a.copy()
    ramp = RAMP if ramp is None else ramp
    lab = parts(a, L, head_end)
    lx, ly, lz = np.array(light) / np.linalg.norm(light)
    bright = np.full(a.shape[:2], np.nan)
    for i in range(1, 8):
        if (i == 7 and not head) or i in skip:
            continue
        m = lab == i
        if m.sum() < 6:
            continue
        r = radius * (1.5 if i in (4, 7) else 1.0)       # head and torso are fatter than limbs
        d = distance(m | (lab == 4) if i == 2 else m)       # the tail runs on into the torso: no rim where they meet
        h = np.sqrt(np.clip(d, 0, r) / r)                # a rounded profile: steep at the rim, flat in the middle
        hs = blur(np.where(m, h, 0.0), 1)
        gy, gx = np.gradient(hs)
        gx, gy = gx * radius * gain, gy * radius * gain
        n = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        lam = n[..., 0] * lx + n[..., 1] * ly + n[..., 2] * lz       # -1..1, about 0.55 for a flat face-on surface
        b = np.clip(0.5 + bias + (lam - 0.55) * 0.9, 0, 1)
        if bounce:
            b = np.where(d <= 1.5, np.maximum(b, 0.42), b)             # a little light bounces back onto the very edge
        bright[m] = b[m]
    # quantise to the ramp, then smooth single pixels away (majority of the 4 neighbours)
    idx = np.full(a.shape[:2], -1)
    ok = ~np.isnan(bright)
    t = np.digitize(-np.where(ok, bright, 0), -np.array(levels))       # 0 lightest .. 4 darkest
    idx[ok] = t[ok]
    for _ in range(2):
        nb = [np.roll(idx, s, ax) for ax in (0, 1) for s in (1, -1)]
        for y, x in zip(*np.nonzero(ok)):
            vals = [n_[y, x] for n_ in nb if n_[y, x] >= 0]
            if len(vals) >= 3 and vals.count(idx[y, x]) == 0:
                idx[y, x] = max(set(vals), key=vals.count)
    # Hips and rump keep the flat shading of the thigh, or the two do not read as one body. They still count as torso above
    # when its roundness is worked out (cut off before that, the waist got a dark rim along the cut).
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    idx[(lab == 4) & (yy >= HIP_ROW + (xx - HIP_X) ** 2 / 16.0)] = -1       # a dome, so the change has no straight edge
    for k in range(len(ramp)):
        out[(idx == k)] = (*ramp[k], 255)
    keep = L.get("approved_head")        # a head drawn by hand is finished as it is
    if keep is not None:
        out[keep] = a[keep]
    return out


PALETTE3 = [np.array(rgb(MAT["red"][i])) for i in (0, 1, 2)]     # the same three skin tones the front view uses
VARIANTS = {
    "L1 front-like": dict(ramp=PALETTE3, levels=(0.62, 0.36), gain=1.1, radius=4.0, bounce=False, skip=(3, 5)),
    "L2 all parts": dict(ramp=PALETTE3, levels=(0.62, 0.36), gain=1.1, radius=4.0, bounce=False),
    "L3 a bit more": dict(ramp=PALETTE3, levels=(0.66, 0.42), gain=1.5, radius=4.0, bounce=False, skip=(3, 5)),
    "L4 body only": dict(ramp=PALETTE3, levels=(0.62, 0.36), gain=1.1, radius=4.0, bounce=False, head=False, skip=(3, 5)),
    # (earlier, richer five-tone versions)
    "G1 soft": dict(),
    "G2 strong": dict(gain=2.4, levels=(0.80, 0.58, 0.38, 0.20), radius=4.5),
    "G3 body only": dict(head=False),
    "G4 low sun": dict(light=(-0.9, -0.3, 0.45), gain=2.0, levels=(0.82, 0.58, 0.36, 0.18)),
}

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    ls.use_variant("U6")
    base = np.array(ls.draw_side(None).image())
    L = {k: v.copy() for k, v in ls.LAST.items()}
    panels = [("plain", base)]
    for name, kw in VARIANTS.items():
        if name.startswith("G"):
            continue
        a = light_pass(base, L, **kw)
        panels.append((name, a))
        Image.fromarray(a).save(os.path.join(out, "side_light_" + name.split()[0] + ".png"))
    S, box = 7, (10, 30, 66, 128)
    w, h = (box[2] - box[0]) * S, (box[3] - box[1]) * S
    sheet = Image.new("RGBA", ((w + 12) * len(panels), h + 22), (60, 62, 72, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, a) in enumerate(panels):
        sheet.alpha_composite(Image.fromarray(a).crop(box).resize((w, h), Image.NEAREST), (i * (w + 12), 22))
        d.text((i * (w + 12) + 4, 4), name, fill=(255, 255, 0, 255))
    sheet.save(os.path.join(out, "lighting.png"))
    print("done", sheet.size)
