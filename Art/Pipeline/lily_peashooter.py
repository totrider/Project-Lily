"""The pea shooter (an event plant): plant_pea_shooter_00..04 = mound, sprout, bud, full grown, picked and asleep; peashooter_00.. = its
head in every direction (DIRS) times its looks (LOOKS); peashooter_NN after those = its pod hangs ripe; ingredient_peas_00 = what she picks;
peashooter_pea / _splat / _disc / _shards_NN = what flies (DartWindow.cs).
Usage: python -I lily_peashooter.py <out_dir> [--sheet]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

import lily_event_plants as ep
from lily_relief import Relief, noise, ramp

W, H = 76, 74
BASE = H - 3
NECK = 36                                      # the middle of its head above the ground, art px   (Brain.PeaShooter.cs: ShooterNeck)
REACH = 20                                     # and from there to its mouth                       (Brain.PeaShooter.cs: MouthReach)
# elevation above level, facing right; then the same facing left; then straight up
UPS = (-15, 0, 15, 30, 45, 60, 75)
DIRS = [(1, e) for e in UPS] + [(-1, e) for e in UPS] + [(1, 90)]
LOOKS = ("rest", "bob", "blink", "puff", "shoot")
ramp("pea", "12300c", "1e5414", "2f7a1c", "489e28", "68c03c", "92dc5c", "ccf49c")
ramp("pea lip", "0e280a", "184810", "276a18", "3c8c22", "58ae32", "80cc50", "b4ec84")
ramp("pea sleep", "22300e", "38501a", "506c26", "6c8836", "8aa44c", "a8be6c", "ccd89c")
ramp("peas", "2c5c14", "448420", "68ac34", "8ccc4c", "b0e46c", "d0f494", "f0ffc8")
ramp("clay", "3c140a", "6c2410", "983816", "c45420", "e47c34", "f8a85c", "ffd89c")
ramp("mouth", "060a04", "0a1006", "101a0a", "182610", "203216", "2c421e", "3c5628")
ramp("ink", "140a0a", "1c1010", "281818", "3c2828", "584040", "f4ece0", "ffffff")


def head(r, x, y, side, up, look="rest", mat="pea"):
    """x, y: the middle of its round head; side: 1 = faces right; up: degrees above level."""
    a = np.radians(up)
    dx, dy = side * np.cos(a), -np.sin(a)      # the way it looks
    ox, oy = side * -np.sin(a), -np.cos(a)     # and the way its crown points
    if up == 90:
        ox, oy = -1.0, 0.0

    def at(ahead, above):
        return x + dx * ahead + ox * above, y + dy * ahead + oy * above
    # leaves at the back of its head
    for ahead, above, long, wide in ((-6, 3, 15, 3.4), (-7, -2, 13, 3.0)):
        r.leaf([at(ahead, above), at(ahead - long * 0.6, above * 1.8 + 2), at(ahead - long, above * 1.8 - 1)], wide, "leaf", seed=int(above) + 4)
    full = {"puff": 1.5, "shoot": -0.6}.get(look, 0)
    out = {"puff": -3.0, "shoot": 1.5}.get(look, 0)
    r.tube([(*at(4, -0.5), 5.2 + full * 0.5), (*at(10 + out, -0.5), 4.2 + full * 0.4), (*at(15 + out, -0.5), 4.4)], mat, inner=0)
    r.tube([(x, y, 10.2 + full)], mat, gain=0.95)
    # the flared lip and the dark of its mouth, seen a little from the side
    mx, my = at(17.5 + out, -0.5)
    along = (r.xx - mx) * dx + (r.yy - my) * dy
    across = (r.xx - mx) * ox + (r.yy - my) * oy
    lip = 7.0 if look != "puff" else 5.6
    r.lay((along / 2.9) ** 2 + (across / lip) ** 2 <= 1, "pea lip" if mat == "pea" else mat, np.clip(3.6 - across * 0 - (r.yy - my) * 0.35, 1, 6).astype(int), shadow=0)
    if look != "puff":
        hole = 4.4 if look == "shoot" else 3.6
        r.lay(((along - 1.0) / 1.7) ** 2 + (across / hole) ** 2 <= 1, "mouth", 2, line=False, shadow=0)
    # eyes: on the side turned to us
    if up == 90:
        spots = [(at(-1, 4.0)), (at(-1, -4.0))]
    else:
        spots = [at(3.4, 4.6)] if up > 45 else [at(5.4, 5.0), at(0.2, 4.4)]
    for ex, ey in spots:
        ex, ey = round(ex), round(ey)
        if look in ("blink", "puff") or mat != "pea":
            r.dot("ink", 1, (ex - 1, ey), (ex, ey + 1), (ex + 1, ey + 1), (ex + 2, ey))
        elif look == "shoot":
            r.dot("ink", 1, (ex - 1, ey), (ex, ey), (ex + 1, ey), (ex + 2, ey), (ex, ey + 1), (ex + 1, ey + 1))
        else:
            for k in range(-1, 3):
                r.dot("ink", 1, (ex, ey + k), (ex + 1, ey + k))
            r.dot("ink", 6, (ex + (side > 0), ey - 1))


def leaves(r, x, k=1.0, lift=0.0):
    for tip, mid, w, seed in (((x - 22 * k, BASE - 5 - 5 * lift), (x - 12 * k, BASE - 11 * k - 3 * lift), 4.8, 3), ((x + 22 * k, BASE - 5 - 5 * lift), (x + 12 * k, BASE - 11 * k - 3 * lift), 4.8, 4),
                              ((x - 11 * k, BASE - 1), (x - 7 * k, BASE - 7 * k), 3.6, 5), ((x + 12 * k, BASE - 1), (x + 7 * k, BASE - 6 * k), 3.6, 6)):
        r.leaf([(x, BASE - 4), mid, tip], w * k, "leaf", torn=0.8 * k, seed=seed)


def pod(r, x, y):
    """A ripe pod with its peas showing."""
    r.tube([(x, y, 1.0), (x + 4, y + 3, 4.4), (x + 6, y + 9, 4.6), (x + 5, y + 16, 1.4)], "pea lip")
    r.tube([(x + 3.6, y + 2.6, 1.6), (x + 6, y + 8, 2.8), (x + 5.6, y + 13, 1.4)], "mouth", line=False, shadow=0)
    for px, py in ((x + 4, y + 3.4), (x + 6, y + 7.6), (x + 6, y + 11.8)):
        r.tube([(px, py, 1.8)], "peas", gain=1.2, lift=0.3, line=False, shadow=0)


def plant(side=1, up=15, look="rest", ripe=False):
    r = Relief(W, H)
    x = W // 2
    bob = {"bob": 1, "puff": 1}.get(look, 0)
    kick = {"puff": -1.5, "shoot": -2.5}.get(look, 0)           # it leans back, and is thrown back by the shot
    a = np.radians(up)
    hx, hy = x + side * np.cos(a) * kick, BASE - NECK + bob - np.sin(a) * kick
    lean = -side * 3 * np.cos(a)
    r.tube([(x, BASE - 2, 2.6), (x + lean, BASE - 12, 2.1), (x + lean * 0.8, BASE - 22, 1.9), (hx, hy + 6, 2.0)], "leaf", lambda t, u, p, q: np.where(np.floor(t) % 7 == 0, -0.12, 0))
    leaves(r, x)
    ep.soil(r, x - 14, x + 14, BASE, 4, 7)
    head(r, hx, hy, side, up, look)
    if ripe:
        pod(r, x + lean + 1, BASE - 21)
    return r.ground(BASE)


def asleep():
    r = Relief(W, H)
    x = W // 2
    r.tube([(x, BASE - 2, 2.5), (x - 3, BASE - 14, 2.0), (x - 1, BASE - 26, 1.8), (x + 5, BASE - 28, 1.8), (x + 8, BASE - 22, 1.8)], "leaf")
    leaves(r, x, 0.95, -0.7)
    ep.soil(r, x - 14, x + 14, BASE, 4, 7)
    head(r, x + 8, BASE - 16, 1, -15, "blink", "pea sleep")
    return r.ground(BASE)


def young(k):
    r = Relief(W, H)
    x = W // 2
    if k == 0:
        ep.soil(r, x - 14, x + 14, BASE, 6, 7)
        for dx, dy in ((-6, 5), (0, 7), (6, 5)):
            r.tube([(x + dx, BASE - dy, 2.0)], "pea")
    elif k == 1:
        r.tube([(x, BASE - 2, 1.6), (x - 1, BASE - 9, 1.3), (x + 1, BASE - 15, 1.2)], "leaf")
        for tip, mid in (((x - 11, BASE - 22), (x - 6, BASE - 21)), ((x + 12, BASE - 21), (x + 7, BASE - 20))):
            r.leaf([(x, BASE - 14), mid, tip], 3.4, "leaf", seed=2)
        ep.soil(r, x - 13, x + 13, BASE, 5, 7)
    else:                                       # its head small and shut, its snout only a knob
        r.tube([(x, BASE - 2, 2.1), (x - 2, BASE - 12, 1.8), (x, BASE - 22, 1.6)], "leaf")
        leaves(r, x, 0.75)
        ep.soil(r, x - 14, x + 14, BASE, 5, 7)
        y = BASE - 27
        r.leaf([(x - 3, y - 2), (x - 8, y - 7), (x - 13, y - 6)], 2.8, "leaf", seed=3)
        r.tube([(x + 2, y, 3.6), (x + 9, y - 1, 3.0)], "pea")
        r.tube([(x, y, 6.6)], "pea")
        r.dot("ink", 1, (x + 1, y - 2), (x + 2, y - 1), (x + 3, y - 1), (x + 4, y - 2))
    return r.ground(BASE)


def ingredient():
    r = Relief(16, 16)
    r.tube([(1.8, 11.8, 0.9), (4.6, 11.2, 3.4), (10, 7.6, 3.8), (13.8, 2.6, 0.9)], "pea lip")
    r.tube([(3.4, 11.0, 1.2), (7.5, 8.8, 2.4), (12, 4.6, 1.2)], "mouth", line=False, shadow=0)
    for px, py in ((4.4, 10.6), (7.7, 8.6), (10.6, 5.8)):
        r.tube([(px, py, 1.7)], "peas", gain=1.2, lift=0.3, line=False, shadow=0)
    return np.array(r.picture())


def pea(size=4.7):
    """A round, shaded pea."""
    r = Relief(15, 15)
    r.tube([(7, 7, size)], "pea", gain=1.15, inner=0)
    r.dot("pea", 6, (5, 4), (6, 4), (5, 5))
    return np.array(r.picture())


def bits(step, n, mats, seed, far, drop):
    """What is left of it, thrown outward and falling: step 0-3."""
    r = Relief(45, 45)
    dice = np.random.default_rng(seed)
    t = (step + 1) / 4
    for i in range(n):
        a = 2 * np.pi * (i + dice.uniform(-0.3, 0.3)) / n
        out = far * dice.uniform(0.55, 1.0) * (t ** 0.6)
        size = dice.uniform(1.2, 2.7) * (1.15 - 0.75 * t)
        x, y = 22 + np.cos(a) * out, 22 + np.sin(a) * out * 0.85 + drop * t * t
        if size < 0.75:
            r.dot(mats[i % len(mats)], 4, (round(x), round(y)))
        else:
            r.tube([(x, y, size), (x + np.cos(a) * size * 0.8, y + np.sin(a) * size * 0.8, size * 0.6)], mats[i % len(mats)], inner=0)
    if step == 0:                               # the flash in the middle
        for k in range(8):
            a = np.pi / 4 * k
            for d in range(2, 6 if k % 2 else 8):
                r.dot(mats[0], 6, (round(22 + np.cos(a) * d), round(22 + np.sin(a) * d)))
    return np.array(r.picture())


def disc(k):
    """A clay disc turning over in the air: broad, slanted, on edge, slanted the other way."""
    r = Relief(25, 25)
    a = np.radians((-8, 14, 30, 8)[k])
    thick = (3.6, 5.2, 2.6, 4.6)[k]
    u = (r.xx - 12) * np.cos(a) + (r.yy - 12) * np.sin(a)
    v = -(r.xx - 12) * np.sin(a) + (r.yy - 12) * np.cos(a)
    edge = (u / 9.6) ** 2 + ((v - 1.2) / thick) ** 2 <= 1
    top = (u / 9.6) ** 2 + (v / thick) ** 2 <= 1
    r.lay(edge | top, "clay", 2, inner=0, shadow=0)
    r.lay(top, "clay", np.clip(4.2 - v * 0.3 - u * 0.08, 3, 5).astype(int), line=False, shadow=0)
    ring = (u / 6.4) ** 2 + (v / (thick * 0.64)) ** 2
    r.lay((ring <= 1) & (thick > 3), "clay", 3, line=False, shadow=0)
    r.lay((u / 4.8) ** 2 + (v / (thick * 0.46)) ** 2 <= 1, "clay", 5, line=False, shadow=0)
    return np.array(r.picture())


def picture(r):
    return np.array(r.picture())[:BASE + 1]


def pictures():
    for i, r in enumerate((young(0), young(1), young(2), plant(), asleep())):
        yield f"plant_pea_shooter_{i:02d}", picture(r)
    n = 0
    for side, up in DIRS:
        for look in LOOKS:
            yield f"peashooter_{n:02d}", picture(plant(side, up, look))
            n += 1
    for look in ("rest", "bob", "blink"):
        yield f"peashooter_{n:02d}", picture(plant(1, 0, look, ripe=True))
        n += 1
    yield "ingredient_peas_00", ingredient()
    yield "peashooter_pea_00", pea()
    for i in range(4):
        yield f"peashooter_splat_{i:02d}", bits(i, 9, ("pea", "peas"), 3, 15, 5)
        yield f"peashooter_disc_{i:02d}", disc(i)
        yield f"peashooter_shards_{i:02d}", bits(i, 8, ("clay",), 5, 18, 7)


def write(out):
    for name, px in pictures():
        Image.fromarray(np.ascontiguousarray(px), "RGBA").save(os.path.join(out, name + ".png"))


def sheet(out):
    z, pics = 3, dict(pictures())
    cw, ch = W * z + 4, H * z + 4
    im = Image.new("RGBA", (7 * cw, 4 * ch + 390), (74, 92, 112, 255))

    def put(px, x, y, k=z):
        p = Image.fromarray(np.ascontiguousarray(px))
        im.alpha_composite(p.resize((p.width * k, p.height * k), Image.NEAREST), (x, y))
    n, k = len(LOOKS), len(UPS)
    rows = [[f"plant_pea_shooter_{i:02d}" for i in range(5)] + [f"peashooter_{len(DIRS) * n:02d}", f"peashooter_{(2 * k) * n:02d}"],
            [f"peashooter_{i * n:02d}" for i in range(k)], [f"peashooter_{(k + i) * n:02d}" for i in range(k)],
            [f"peashooter_{2 * n + i:02d}" for i in range(n)] + [f"peashooter_{(k + 4) * n + i:02d}" for i in (3, 4)]]
    for j, row in enumerate(rows):
        for i, name in enumerate(row):
            put(pics[name], i * cw, j * ch)
    for i in range(4):
        put(pics[f"peashooter_splat_{i:02d}"], 90 + i * 140, 4 * ch)
        put(pics[f"peashooter_disc_{i:02d}"], 680 + i * 84, 4 * ch + 30)
        put(pics[f"peashooter_shards_{i:02d}"], 1040 + i * 140, 4 * ch)
    put(pics["peashooter_pea_00"], 20, 4 * ch + 45)
    ground = im.height - 10
    lily = np.array(ep.lily("idle_00"))
    foot = np.where(lily[..., 3].any(1))[0][-1] + 1
    put(lily, 100, ground - foot * 2, 2)
    put(pics["peashooter_10"], 340, ground - (BASE + 1) * 2, 2)
    put(pics["ingredient_peas_00"], 560, ground - 16 * 4, 4)
    # at the size of the game: a pea on its way to a disc
    put(pics["peashooter_12"], 760, ground - (BASE + 1) * 2, 2)
    put(pics["peashooter_pea_00"], 890, ground - 130, 2)
    put(pics["peashooter_disc_00"], 980, ground - 200, 2)
    put(pics["peashooter_shards_01"], 1090, ground - 200, 2)
    put(pics["peashooter_splat_01"], 1210, ground - 200, 2)
    im.convert("RGB").save(os.path.join(out, "peashooter_game.png"))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    (sheet if "--sheet" in sys.argv else write)(sys.argv[1])
