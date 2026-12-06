"""The intro's crystal, its effects and the portal, drawn by code (no anti-aliasing, like the rest of the art).

Usage: python -I make_crystal.py <out dir> [variant]
  Writes the game's files for one variant (default CHOSEN) into <out dir>, and a review sheet of ALL variants
  (sheet.png) plus a still of the effects around the chosen one (scene.png).

The crystal is a small 3D solid (faceted prisms, an egg, a kite) projected flat and shaded in a fixed set of grey tones:
the game tints the greys with the desktop's colour. 84x108 art pixels, drawn at 2 (the body's pixel size).

Files (copy all into assets/ui/, delete old crystal_piece_* first, then run the engine's --headless --import):
  crystal.png, crystal_shine.png            body in greys (tinted by the game) and white reflections (not tinted)
  crystal_c1..c5.png, crystal_shine_c1..c5  the same with the cracks of each click
  crystal_glint_NN.png                      a light sweeping over the facets (white, laid over the body now and then)
  crystal_piece_NN.png, crystal_piece_shine_NN.png   the cracked crystal cut along its cracks: what flies apart
  crystal_rays_NN.png, crystal_halo.png, sparkle_N.png   light around it: prismatic beams (loop), a glow, a twinkle
  crystal.json                              sizes, the outline (click area), where each piece sits, twinkle points
  portal_0..5.png                           64x24, the portal opening
The cracks ARE the borders between the pieces, so the crystal breaks exactly where it cracked.
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

W, H = 84, 108
SCALE = 2
STAGES = 5
CHOSEN = "spire"
GLINT_FRAMES = 9
RAY_FRAMES = 24
RAY_SIZE = 192
HALO_SIZE = 128

TONES = [0.13, 0.23, 0.33, 0.43, 0.54, 0.65, 0.76, 0.87, 0.96]
LIGHT = (-0.55, 0.65, 0.55)          # from the top left, toward the viewer (y is up here)
BOUNCE = (0.7, -0.4, 0.4)            # a weak second light from the lower right, so the shaded side is not one flat tone


# ---------- small vector maths ----------

def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def rot_z(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


def rot_x(p, a):
    c, s = math.cos(a), math.sin(a)
    return (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)


def lerp2(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


LIGHT = norm(LIGHT)
BOUNCE = norm(BOUNCE)


# ---------- solids ----------

def place(verts, faces, at, lean=0.0, pitch=0.16, depth=0.0):
    """Leans the solid (about its foot), tips its top a little toward the viewer, and puts its foot at `at` (image pixels)."""
    out = []
    for v in verts:
        p = rot_x(rot_z(v, lean), pitch)
        out.append((at[0] + p[0], at[1] - p[1], p[2] + depth))
    return {"verts": out, "faces": faces}


def spire(rng, radius, height, cap, foot, n=6, rot=0.35, rough=0.10):
    """A prism with a pointed cap and a pointed foot. Foot point at the origin, y up."""
    lower, upper = [], []
    for i in range(n):
        a = rot + i * math.tau / n
        r = radius * (1 + rng.uniform(-rough, rough))
        lower.append((math.cos(a) * r * 0.94, foot * (1 + rng.uniform(-0.12, 0.12)), math.sin(a) * r * 0.94))
        upper.append((math.cos(a) * r, height - cap * (1 + rng.uniform(-0.12, 0.12)), math.sin(a) * r))
    top = (rng.uniform(-0.18, 0.18) * radius, height, rng.uniform(-0.18, 0.18) * radius)
    verts = [(0, 0, 0)] + lower + upper + [top]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([1 + i, 1 + j, 1 + n + j, 1 + n + i])
        faces.append([1 + n + i, 1 + n + j, 1 + 2 * n])
        faces.append([1 + j, 1 + i, 0])
    return verts, faces


def egg(rng, radius, height, n=8):
    """A faceted egg: rings of points, every other ring turned half a step, so the faces are triangles."""
    rings = []
    ts = [0.10, 0.26, 0.45, 0.64, 0.81, 0.93]
    for k, t in enumerate(ts):
        r = radius * math.sqrt(math.sin(math.pi * t)) * (1.16 - 0.36 * t)
        ring = []
        for i in range(n):
            a = 0.2 + (i + (0.5 if k % 2 else 0.0)) * math.tau / n
            rr = r * (1 + rng.uniform(-0.04, 0.04))
            ring.append((math.cos(a) * rr, height * t, math.sin(a) * rr))
        rings.append(ring)
    verts = [(0, 0, 0)]
    for ring in rings:
        verts += ring
    verts.append((0, height, 0))
    top = len(verts) - 1
    faces = []
    idx = lambda k, i: 1 + k * n + (i % n)
    for i in range(n):
        faces.append([idx(0, i + 1), idx(0, i), 0])
        faces.append([idx(len(rings) - 1, i), idx(len(rings) - 1, i + 1), top])
    for k in range(len(rings) - 1):
        for i in range(n):
            if k % 2 == 0:
                faces.append([idx(k, i), idx(k, i + 1), idx(k + 1, i)])
                faces.append([idx(k, i + 1), idx(k + 1, i + 1), idx(k + 1, i)])
            else:
                faces.append([idx(k, i), idx(k, i + 1), idx(k + 1, i + 1)])
                faces.append([idx(k, i), idx(k + 1, i + 1), idx(k + 1, i)])
    return verts, faces


def v_spire(rng):
    v, f = spire(rng, 27, 105, 34, 30)
    return [place(v, f, (42, 107))]


def v_cluster(rng):
    core = (42, 64)
    parts = []
    def add(radius, length, lean, depth, cap=None, foot=None, rot=None):
        v, f = spire(rng, radius, length, cap or length * 0.34, foot or length * 0.22, rot=rot if rot is not None else rng.uniform(0, 1))
        parts.append(place(v, f, core, lean=lean, pitch=0.12, depth=depth))
    add(11, 40, 1.05, -14)            # left, behind
    add(10, 38, -1.15, -12)           # right, behind
    add(9, 34, 2.45, -10)             # lower left
    add(9, 33, -2.35, -9)             # lower right
    add(15, 43, 3.12, -2, cap=22)     # down
    add(17, 62, 0.04, 2, cap=24)      # the main one, up
    add(7, 27, 0.55, 12)              # small, in front
    add(6, 22, -0.75, 14)
    return parts


def v_egg(rng):
    v, f = egg(rng, 37, 104)
    return [place(v, f, (42, 107), pitch=0.10)]


def v_kite(rng):
    v, f = spire(rng, 31, 105, 46, 42, n=4, rot=0.62, rough=0.05)
    return [place(v, f, (42, 107), pitch=0.10)]


VARIANTS = {"spire": v_spire, "cluster": v_cluster, "egg": v_egg, "kite": v_kite}
SEEDS = {"spire": 11, "cluster": 5, "egg": 3, "kite": 8}
LABELS = {"spire": "A  Spire", "cluster": "B  Cluster", "egg": "C  Egg", "kite": "D  Kite"}


# ---------- drawing a solid ----------

def raster(poly):
    im = Image.new("L", (W, H), 0)
    pts = [(int(round(x)), int(round(y))) for x, y in poly]
    ImageDraw.Draw(im).polygon(pts, fill=255, outline=255)
    return [i for i, v in enumerate(im.getdata()) if v]


def raster_line(a, b):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).line([(int(round(a[0])), int(round(a[1]))), (int(round(b[0])), int(round(b[1])))], fill=255, width=1)
    return [i for i, v in enumerate(im.getdata()) if v]


def area2(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def render(solids, rng):
    tone = [-1] * (W * H)
    owner = [-1] * (W * H)           # which solid
    face_of = [-1] * (W * H)         # which face (numbered over all solids)
    shine = [0] * (W * H)
    faces_out = []                   # per drawn face: centre (2D), how lit
    points = []
    order = sorted(range(len(solids)), key=lambda s: sum(v[2] for v in solids[s]["verts"]) / len(solids[s]["verts"]))
    for s in order:
        verts, faces = solids[s]["verts"], solids[s]["faces"]
        mid = tuple(sum(v[k] for v in verts) / len(verts) for k in range(3))
        info = []
        for f in faces:
            c = tuple(sum(verts[i][k] for i in f) / len(f) for k in range(3))
            n = (0.0, 0.0, 0.0)
            for i in range(len(f)):                      # Newell: works for faces that are not quite flat
                a, b = verts[f[i]], verts[f[(i + 1) % len(f)]]
                n = (n[0] + (a[1] - b[1]) * (a[2] + b[2]), n[1] + (a[2] - b[2]) * (a[0] + b[0]), n[2] + (a[0] - b[0]) * (a[1] + b[1]))
            n = norm(n)
            if dot(n, sub(c, mid)) < 0:
                n = (-n[0], -n[1], -n[2])
            n_world = (n[0], -n[1], n[2])                # image y is down; the lights are given with y up
            info.append({"c": c, "front": n[2] > 0.02, "lam": max(0.0, dot(n_world, LIGHT)), "bounce": max(0.0, dot(n_world, BOUNCE))})
        edges = {}
        for fi, f in enumerate(faces):
            for i in range(len(f)):
                edges.setdefault(frozenset((f[i], f[(i + 1) % len(f)])), []).append(fi)
        mine = set()
        for fi in sorted(range(len(faces)), key=lambda i: info[i]["c"][2]):
            if not info[fi]["front"]:
                continue
            f = faces[fi]
            p2 = [(verts[i][0], verts[i][1]) for i in f]
            px = raster(p2)
            lit = min(1.0, info[fi]["lam"] ** 0.8 + 0.35 * info[fi]["bounce"])
            base = 2 + int(round(5 * lit))
            gid = len(faces_out)
            faces_out.append({"c": (info[fi]["c"][0], info[fi]["c"][1]), "lam": info[fi]["lam"], "poly": p2, "px": px, "base": base})
            inside = set(px)
            mine |= inside
            for i in px:
                tone[i] = base
                owner[i] = s
                face_of[i] = gid
            # smaller facets inside the face: a lighter corner, a darker band along one edge, a stripe across
            a2 = area2(p2)
            n = len(p2)
            cen = (sum(p[0] for p in p2) / n, sum(p[1] for p in p2) / n)
            extra = []
            if a2 > 28:
                k = rng.randrange(n)
                extra.append(([p2[k], lerp2(p2[k], p2[k - 1], rng.uniform(0.35, 0.7)), lerp2(p2[k], p2[(k + 1) % n], rng.uniform(0.35, 0.7))], 1))
                j = rng.randrange(n)
                e0, e1 = p2[j], p2[(j + 1) % n]
                extra.append(([e0, e1, lerp2(e1, cen, 0.3), lerp2(e0, cen, 0.3)], -1))
            if a2 > 220 and n == 4:
                j = rng.randrange(2)
                t = rng.uniform(0.2, 0.6)
                a0, a1 = lerp2(p2[j], p2[j + 1], t), lerp2(p2[j], p2[j + 1], t + 0.14)
                b0, b1 = lerp2(p2[(j + 3) % 4], p2[j + 2], t + 0.1), lerp2(p2[(j + 3) % 4], p2[j + 2], t + 0.24)
                extra.append(([a0, a1, b1, b0], 1))
            for poly, d in extra:
                for i in raster(poly):
                    if i in inside:
                        tone[i] = max(1, min(8, base + d))
            # reflections (white, not tinted)
            if info[fi]["lam"] > 0.45 and a2 > 50:
                corner = min(p2, key=lambda p: p[0] + p[1])
                m = lerp2(cen, corner, 0.4)
                chunk = [lerp2(m, p, 0.40) for p in p2]
                alpha = 235 if info[fi]["lam"] > 0.7 else 150
                for i in raster(chunk):
                    if i in inside:
                        shine[i] = max(shine[i], alpha)
            if a2 > 40:
                j = max(range(n), key=lambda q: (p2[q][0] - p2[(q + 1) % n][0]) ** 2 + (p2[q][1] - p2[(q + 1) % n][1]) ** 2)
                e0, e1 = lerp2(p2[j], cen, 0.16), lerp2(p2[(j + 1) % n], cen, 0.16)
                alpha = 200 if info[fi]["lam"] > 0.5 else (95 if rng.random() < 0.5 else 0)
                if alpha:
                    for i in raster_line(lerp2(e0, e1, 0.2), lerp2(e0, e1, 0.75)):
                        if i in inside:
                            shine[i] = max(shine[i], alpha)
        # edges of the far side, seen faintly through the crystal
        for e, fs in edges.items():
            if all(not info[fi]["front"] for fi in fs):
                a, b = tuple(e)
                for i in raster_line(verts[a], verts[b]):
                    if i in mine and owner[i] == s and tone[i] < 7:
                        tone[i] += 1
        # edges between two faces we see: a light ridge on the lit side, a dark crease on the shaded side
        for e, fs in edges.items():
            vis = [fi for fi in fs if info[fi]["front"]]
            if not vis:
                continue
            a, b = tuple(e)
            px = [i for i in raster_line(verts[a], verts[b]) if i in mine and owner[i] == s]
            if len(vis) == 2:
                lam = (info[vis[0]]["lam"] + info[vis[1]]["lam"]) / 2
                for i in px:
                    tone[i] = min(8, tone[i] + 2) if lam > 0.3 else max(1, tone[i] - 1)
            else:                                        # the outline
                lam = info[vis[0]]["lam"]
                for i in px:
                    tone[i] = 4 if lam > 0.6 else (1 if lam > 0.25 else 0)
        for v in verts:
            x, y = int(round(v[0])), int(round(v[1]))
            if 2 <= x < W - 2 and 2 <= y < H - 2 and owner[y * W + x] == s and (x, y) not in points:
                points.append((x, y))
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, t in enumerate(tone):
        if t >= 0:
            c = int(TONES[t] * 255)
            body.putpixel((i % W, i // W), (c, c, c, 255))
            if shine[i]:
                sh.putpixel((i % W, i // W), (255, 255, 255, shine[i]))
    mask = [t >= 0 for t in tone]
    return {"body": body, "shine": sh, "mask": mask, "face_of": face_of, "faces": faces_out, "points": points}


# ---------- cracks and pieces ----------

def fracture(mask, rng, count=11):
    """Cuts the shape into pieces (nearest seed, with wavy borders). Returns the piece of every pixel, the click on which each
    border pixel cracks (1..STAGES, 0 = no crack), and one point per click where chips fly off."""
    inside = [(i % W, i // W) for i, m in enumerate(mask) if m]
    seeds = []
    gap = 17.0
    while len(seeds) < count:
        for _ in range(400):
            p = rng.choice(inside)
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= gap * gap for q in seeds):
                seeds.append(p)
                break
        else:
            gap *= 0.9
    cell = [-1] * (W * H)
    for x, y in inside:
        wx = x + 1.5 * math.sin(y * 0.55 + 1.3) + 0.6 * math.sin(y * 1.7)
        wy = y + 1.5 * math.sin(x * 0.50 + 0.4) + 0.6 * math.sin(x * 1.9)
        cell[y * W + x] = min(range(len(seeds)), key=lambda k: (wx - seeds[k][0]) ** 2 + (wy - seeds[k][1]) ** 2)
    border = set()
    for x, y in inside:
        for dx, dy in ((1, 0), (0, 1)):
            nx, ny = x + dx, y + dy
            if nx < W and ny < H and mask[ny * W + nx] and cell[ny * W + nx] != cell[y * W + x]:
                border.add((x, y))
    # the crack spreads along the borders from where it is struck
    hit = (W * 0.40, H * 0.20)
    start = min(border, key=lambda p: (p[0] - hit[0]) ** 2 + (p[1] - hit[1]) ** 2)
    dist = {start: 0}
    queue = [start]
    while queue:
        nxt = []
        for p in queue:
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    q = (p[0] + dx, p[1] + dy)
                    if q in border and q not in dist:
                        dist[q] = dist[p] + 1
                        nxt.append(q)
        queue = nxt
    far = max(dist.values()) + 1
    ordered = sorted(border, key=lambda p: dist.get(p, far))
    share = [0.10, 0.24, 0.44, 0.68, 1.0]            # the first click is only a small crack
    stage = [0] * (W * H)
    spots = []
    lo = 0
    for s in range(STAGES):
        hi = int(len(ordered) * share[s])
        chunk = ordered[lo:hi] or ordered[-1:]
        for p in chunk:
            stage[p[1] * W + p[0]] = s + 1
        cx, cy = sum(p[0] for p in chunk) / len(chunk), sum(p[1] for p in chunk) / len(chunk)
        spots.append(min(chunk, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2))
        lo = hi
    return cell, stage, spots, len(seeds)


def with_cracks(body, shine, mask, stage, upto):
    b2, s2 = body.copy(), shine.copy()
    core = {(i % W, i // W) for i, s in enumerate(stage) if 0 < s <= upto}
    near = set()
    for x, y in core:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if 0 <= q[0] < W and 0 <= q[1] < H and mask[q[1] * W + q[0]] and q not in core:
                near.add(q)
    for (x, y) in near:
        r, g, b, a = b2.getpixel((x, y))
        b2.putpixel((x, y), (int(r * 0.74), int(g * 0.74), int(b * 0.74), a))
        s2.putpixel((x, y), (255, 255, 255, 0))
    for (x, y) in core:
        r, g, b, a = b2.getpixel((x, y))
        b2.putpixel((x, y), (int(r * 0.30), int(g * 0.30), int(b * 0.30), a))
        s2.putpixel((x, y), (255, 255, 255, 0))
    for (x, y) in core:                                  # the broken edge catches the light here and there
        if (x * 7 + y * 13) % 11 == 0 and (x - 1, y - 1) in near:
            s2.putpixel((x - 1, y - 1), (255, 255, 255, 210))
    return b2, s2


def pieces(body, shine, cell, count):
    out = []
    for k in range(count):
        px = [(i % W, i // W) for i, c in enumerate(cell) if c == k]
        if not px:
            continue
        x0, y0 = min(p[0] for p in px), min(p[1] for p in px)
        x1, y1 = max(p[0] for p in px), max(p[1] for p in px)
        pb = Image.new("RGBA", (x1 - x0 + 1, y1 - y0 + 1), (0, 0, 0, 0))
        ps = Image.new("RGBA", pb.size, (0, 0, 0, 0))
        for x, y in px:
            pb.putpixel((x - x0, y - y0), body.getpixel((x, y)))
            ps.putpixel((x - x0, y - y0), shine.getpixel((x, y)))
        out.append({"at": (x0, y0), "body": pb, "shine": ps})
    return out


# ---------- light ----------

def glints(r):
    """A band of light crossing the crystal: each facet flashes as the band passes it, and a bright line runs with it."""
    ux, uy = norm((1.0, 0.55, 0.0))[:2]
    pix = [(i % W, i // W) for i, m in enumerate(r["mask"]) if m]
    proj = [x * ux + y * uy for x, y in pix]
    lo, hi = min(proj) - 16, max(proj) + 16
    frames = []
    for f in range(GLINT_FRAMES):
        pos = lo + (hi - lo) * f / (GLINT_FRAMES - 1)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for face in r["faces"]:
            k = max(0.0, 1 - abs(face["c"][0] * ux + face["c"][1] * uy - pos) / 15.0)
            alpha = (0, 0, 70, 120, 175)[int(k * 4.99)]
            if alpha:
                gid = r["faces"].index(face)
                for i in face["px"]:
                    if r["face_of"][i] == gid:
                        im.putpixel((i % W, i // W), (255, 255, 255, alpha))
        for (x, y), p in zip(pix, proj):
            d = p - pos
            if abs(d) < 1.3:
                im.putpixel((x, y), (255, 255, 255, 235))
            elif abs(d + 4.5) < 0.75:
                im.putpixel((x, y), (255, 255, 255, 150))
        frames.append(im)
    return frames


BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def rays(frame, rng_seed=4):
    """Beams of light leaving the crystal, split into a warm edge, a white middle and a cool edge (as a prism does).
    They sway and breathe; the frames loop."""
    rng = random.Random(rng_seed)
    n = 7
    beams = []
    for i in range(n):
        beams.append({
            "a": i * math.tau / n + rng.uniform(-0.25, 0.25), "len": rng.uniform(62, 94), "sway": rng.uniform(0.05, 0.13),
            "p1": rng.uniform(0, math.tau), "p2": rng.uniform(0, math.tau), "k": rng.choice((1, 1, 2)),
            "cool": rng.choice(((150, 215, 255), (196, 160, 255), (150, 255, 220))), "warm": rng.choice(((255, 214, 150), (255, 170, 190), (255, 240, 150))),
        })
    t = frame / RAY_FRAMES * math.tau
    c = RAY_SIZE / 2
    im = Image.new("RGBA", (RAY_SIZE, RAY_SIZE), (0, 0, 0, 0))
    for b in beams:
        a = b["a"] + b["sway"] * math.sin(t + b["p1"])
        length = b["len"] * (0.78 + 0.22 * math.sin(b["k"] * t + b["p2"]))
        dx, dy = math.cos(a), math.sin(a)
        for y in range(RAY_SIZE):
            for x in range(RAY_SIZE):
                px, py = x + 0.5 - c, y + 0.5 - c
                along = px * dx + py * dy
                if along < 16 or along > length:
                    continue
                across = -px * dy + py * dx
                half = 1.6 + along * 0.05
                if abs(across) > half:
                    continue
                k = (1 - (along - 16) / (length - 16)) ** 0.7 * 3.0            # 3 steps of strength, dithered into each other
                level = int(k)
                if k - level > (BAYER[y % 4][x % 4] + 0.5) / 16:
                    level += 1
                alpha = (0, 70, 120, 170)[min(3, level)]
                if not alpha:
                    continue
                u = across / half
                col = b["warm"] if u < -0.34 else (b["cool"] if u > 0.34 else (255, 255, 255))
                old = im.getpixel((x, y))
                if alpha > old[3]:
                    im.putpixel((x, y), col + (alpha,))
    return im


def halo():
    im = Image.new("RGBA", (HALO_SIZE, HALO_SIZE), (0, 0, 0, 0))
    c = HALO_SIZE / 2
    for y in range(HALO_SIZE):
        for x in range(HALO_SIZE):
            r = math.hypot(x + 0.5 - c, y + 0.5 - c) / (c - 2)
            if r >= 1:
                continue
            k = (1 - r) ** 1.5 * 5.0
            level = int(k)
            if k - level > (BAYER[y % 4][x % 4] + 0.5) / 16:
                level += 1
            if level:
                im.putpixel((x, y), (255, 255, 255, min(150, level * 26)))
    return im


def sparkle(frame):
    """A four-pointed twinkle, 11x11: a dot that opens into a star (frames 0..3; the game plays them out and back)."""
    im = Image.new("RGBA", (11, 11), (0, 0, 0, 0))
    arm = (0, 1, 3, 5)[frame]
    white, soft = (255, 255, 255, 255), (255, 255, 255, 150)
    for d in range(-arm, arm + 1):
        col = white if abs(d) <= max(0, arm - 2) else soft
        im.putpixel((5 + d, 5), col)
        im.putpixel((5, 5 + d), col)
    if frame >= 2:
        for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            im.putpixel((5 + dx, 5 + dy), soft)
    im.putpixel((5, 5), white)
    return im


def portal(frame, frames=6):
    pw, ph = 64, 24
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = (frame + 1) / frames
    rx, ry = 30 * k, 10 * k
    cx, cy = pw / 2, ph / 2 + 1
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(36, 16, 70, 255), outline=(150, 90, 255, 255), width=2)
    if rx > 8:
        d.ellipse([cx - rx * 0.62, cy - ry * 0.62, cx + rx * 0.62, cy + ry * 0.62], fill=(70, 34, 130, 255))
        d.ellipse([cx - rx * 0.3, cy - ry * 0.3, cx + rx * 0.3, cy + ry * 0.3], fill=(190, 150, 255, 255))
    spin = frame * 0.9
    for i in range(10):
        a = spin + i * math.tau / 10
        x, y = cx + math.cos(a) * rx * 0.85, cy + math.sin(a) * ry * 0.85
        im.putpixel((int(round(x)), int(round(y))), (230, 210, 255, 255))
    return im


# ---------- one variant, complete ----------

def outline(mask):
    """A convex outline of the shape (16 directions): the click area."""
    pix = [(i % W, i // W) for i, m in enumerate(mask) if m]
    out = []
    for k in range(16):
        a = k * math.tau / 16
        p = max(pix, key=lambda q: q[0] * math.cos(a) + q[1] * math.sin(a))
        if p not in out:
            out.append(p)
    return out


def build(name):
    rng = random.Random(SEEDS[name])
    r = render(VARIANTS[name](rng), rng)
    cell, stage, spots, count = fracture(r["mask"], random.Random(SEEDS[name] + 100))
    r["stages"] = [with_cracks(r["body"], r["shine"], r["mask"], stage, s) for s in range(1, STAGES + 1)]
    r["pieces"] = pieces(r["stages"][-1][0], r["stages"][-1][1], cell, count)
    r["spots"] = spots
    r["glints"] = glints(r)
    r["outline"] = outline(r["mask"])
    return r


def tinted(body, shine, t):
    im = Image.new("RGBA", body.size)
    im.putdata([(int(p[0] * t[0]), int(p[1] * t[1]), int(p[2] * t[2]), p[3]) for p in body.getdata()])
    im.alpha_composite(shine)
    return im


def write_game_files(out, r):
    for old in os.listdir(out):
        if old.startswith("crystal_piece_") or old.startswith("crystal_glint_") or old.startswith("crystal_rays_"):
            os.remove(os.path.join(out, old))
    r["body"].save(os.path.join(out, "crystal.png"))
    r["shine"].save(os.path.join(out, "crystal_shine.png"))
    for s, (b, sh) in enumerate(r["stages"], 1):
        b.save(os.path.join(out, f"crystal_c{s}.png"))
        sh.save(os.path.join(out, f"crystal_shine_c{s}.png"))
    for i, g in enumerate(r["glints"]):
        g.save(os.path.join(out, f"crystal_glint_{i:02d}.png"))
    for i, p in enumerate(r["pieces"]):
        p["body"].save(os.path.join(out, f"crystal_piece_{i:02d}.png"))
        p["shine"].save(os.path.join(out, f"crystal_piece_shine_{i:02d}.png"))
    for f in range(RAY_FRAMES):
        rays(f).save(os.path.join(out, f"crystal_rays_{f:02d}.png"))
    halo().save(os.path.join(out, "crystal_halo.png"))
    for f in range(4):
        sparkle(f).save(os.path.join(out, f"sparkle_{f}.png"))
    for f in range(6):
        portal(f).save(os.path.join(out, f"portal_{f}.png"))
    data = {
        "size": [W, H], "scale": SCALE, "stages": STAGES,
        "outline": [list(p) for p in r["outline"]],
        "pieces": [{"at": list(p["at"]), "size": list(p["body"].size)} for p in r["pieces"]],
        "crack_points": [list(p) for p in r["spots"]],
        "twinkle_points": [list(p) for p in r["points"]],
        "glint_frames": GLINT_FRAMES, "ray_frames": RAY_FRAMES, "ray_size": RAY_SIZE, "halo_size": HALO_SIZE,
    }
    with open(os.path.join(out, "crystal.json"), "w") as fh:
        json.dump(data, fh, indent=1)


def sheet(out, built):
    """All variants side by side: whole, cracked (clicks 2, 4, 5), blown apart, with the light crossing, and in a second colour."""
    zoom = 3
    blue, amber = (0.45, 0.78, 1.0), (1.0, 0.72, 0.35)
    cols = 7
    cw, ch = W + 26, H + 26
    im = Image.new("RGBA", (cols * cw + 8, len(built) * ch + 8), (44, 52, 66, 255))
    for row, (name, r) in enumerate(built.items()):
        y = 8 + row * ch + 10
        views = [tinted(r["body"], r["shine"], blue)]
        views += [tinted(*r["stages"][s - 1], blue) for s in (2, 4, 5)]
        apart = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        for p in r["pieces"]:
            cx, cy = p["at"][0] + p["body"].width / 2 - W / 2, p["at"][1] + p["body"].height / 2 - H / 2
            apart.alpha_composite(tinted(p["body"], p["shine"], blue), (int(13 + p["at"][0] + cx * 0.22), int(13 + p["at"][1] + cy * 0.22)))
        lit = tinted(r["body"], r["shine"], blue)
        lit.alpha_composite(r["glints"][GLINT_FRAMES // 2])
        for col, v in enumerate(views):
            im.alpha_composite(v, (8 + col * cw + 13, y))
        im.alpha_composite(apart, (8 + 4 * cw, y - 13))
        im.alpha_composite(lit, (8 + 5 * cw + 13, y))
        im.alpha_composite(tinted(r["body"], r["shine"], amber), (8 + 6 * cw + 13, y))
    im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for row, name in enumerate(built):
        d.text((14, (8 + row * ch) * zoom + 4), LABELS[name] + ("   (in the game now)" if name == CHOSEN else ""), fill=(255, 255, 255, 255))
    for col, text in enumerate(("whole", "click 2", "click 4", "click 5", "pieces", "light crossing", "other colour")):
        d.text(((8 + col * cw + 13) * zoom, im.height - 14), text, fill=(200, 210, 225, 255))
    im.save(os.path.join(out, "sheet.png"))


def scene(out, r, tint=(0.45, 0.78, 1.0)):
    """A still of the effects as the game lays them out (glow, beams, crystal, twinkles), at the game's size."""
    size = 440
    im = Image.new("RGBA", (size, size), (44, 52, 66, 255))
    mid = size // 2
    def put(layer, zoom, colour=(1, 1, 1), alpha=1.0, at=None):
        l = layer.resize((layer.width * zoom, layer.height * zoom), Image.NEAREST)
        l.putdata([(int(p[0] * colour[0]), int(p[1] * colour[1]), int(p[2] * colour[2]), int(p[3] * alpha)) for p in l.getdata()])
        pos = at or (mid - l.width // 2, mid - l.height // 2)
        im.alpha_composite(l, pos)
    soft = tuple(0.5 + 0.5 * c for c in tint)
    put(halo(), 3, soft, 0.8)
    put(rays(5), 2, soft)
    put(tinted(r["body"], r["shine"], tint), SCALE)
    put(r["glints"][3], SCALE, alpha=0.9)
    rng = random.Random(2)
    for k in range(7):
        p = rng.choice(r["points"]) if k < 4 else (rng.randrange(-40, W + 40), rng.randrange(-30, H + 30))
        put(sparkle(rng.randrange(1, 4)), SCALE, at=(mid - W + p[0] * SCALE - 11, mid - H + p[1] * SCALE - 11))
    im.save(os.path.join(out, "scene.png"))


if __name__ == "__main__":
    out = sys.argv[1]
    chosen = sys.argv[2] if len(sys.argv) > 2 else CHOSEN
    os.makedirs(out, exist_ok=True)
    built = {name: build(name) for name in VARIANTS}
    write_game_files(out, built[chosen])
    sheet(out, built)
    scene(out, built[chosen])
    print(f"crystal '{chosen}': {len(built[chosen]['pieces'])} pieces, {GLINT_FRAMES} glint frames, {RAY_FRAMES} ray frames ->", out)
