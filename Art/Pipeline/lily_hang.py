"""A still strip of how the things that hang from weapons swing in the game (a check of the look, no game needed):
    python -I Art/Pipeline/lily_hang.py <out dir> [weapon id ...]
The same rope as src/Body/HangChain.cs (points pinned at the fastening point, gravity, damping, fixed lengths; links drawn
as single pixels along the curve, the charm upright on the last one, cloth row by row), in art pixels. Keep the two alike."""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_finds as lf  # noqa: E402

STEP = 1 / 120
GRAVITY = 750.0            # art px / s^2 (the game's 1500 window px at pixel size 2)
KEPT = 0.22                # speed left after a second
TIMES = (0.0, 0.06, 0.12, 0.2, 0.3, 0.42, 0.56, 0.75, 1.0, 1.4, 2.0)


class Chain:
    def __init__(self, anchor, charm, info):
        self.charm, self.top = charm, info["top"]
        self.cloth, self.cord = info["kind"] == "cloth", info["kind"] == "cord"
        self.links = 0 if self.cloth else info["links"]
        self.tones = [tuple(int(t[i:i + 2], 16) for i in (0, 2, 4)) + (255,) for t in info["tones"]]
        h = charm.shape[0]
        if self.cloth:
            n = max(2, math.ceil(h / 3))
            self.len = [0.0] + [h / n] * n
        else:
            self.len = [0.0] + [2.0] * self.links + [max(2.0, h / 2)]
        self.p, y = [], 0.0
        for l in self.len:
            y += l
            self.p.append(np.array([anchor[0] + 0.5, anchor[1] + 0.5 + y]))
        self.old = [q.copy() for q in self.p]
        self.anchor = self.p[0].copy()

    def kick(self, v):
        n = len(self.p) - 1
        for i in range(1, n + 1):
            self.old[i] -= np.array(v) * STEP * i / n

    def step(self):
        keep = KEPT ** STEP
        for i in range(1, len(self.p)):
            v = (self.p[i] - self.old[i]) * keep
            self.old[i] = self.p[i].copy()
            self.p[i] = self.p[i] + v + np.array([0, GRAVITY * STEP * STEP])
        for _ in range(8):
            for i in range(1, len(self.p)):
                d = self.p[i] - self.p[i - 1]
                dist = max(1e-4, float(np.hypot(*d)))
                fix = d * ((dist - self.len[i]) / dist)
                if i == 1:
                    self.p[i] -= fix
                else:
                    self.p[i - 1] += fix * 0.5
                    self.p[i] -= fix * 0.5

    def along(self, s):
        d = np.array([0.0, 1.0])
        for i in range(1, len(self.p)):
            v = self.p[i] - self.p[i - 1]
            length = float(np.hypot(*v))
            if length > 1e-4:
                d = v / length
            if s <= length or i == len(self.p) - 1:
                return self.p[i - 1] + d * s, d
            s -= length
        return self.anchor, d

    def draw(self, px):
        def put(x, y, c):
            if 0 <= y < px.shape[0] and 0 <= x < px.shape[1]:
                px[y, x] = c
        if self.cloth:
            for half in range(self.charm.shape[0] * 2):                 # two passes per row, so a bend leaves no holes
                row = half // 2
                at, d = self.along(row + 0.25 + 0.5 * (half % 2))
                across = np.array([d[1], -d[0]])
                for x in range(self.charm.shape[1]):
                    if self.charm[row, x, 3]:
                        q = at + across * (x - self.top[0])
                        put(int(math.floor(q[0])), int(math.floor(q[1])), self.charm[row, x])
            return
        for i in range(self.links * 2):
            at, d = self.along(i + 0.5)
            x, y = int(math.floor(at[0])), int(math.floor(at[1]))
            if self.cord:
                put(x, y, self.tones[2 if i % 3 == 0 else 1])
                continue
            put(x, y, self.tones[0 if i % 2 == 0 else 3])
            if i % 4 == 0:
                sx, sy = (1, 0) if abs(d[1]) >= abs(d[0]) else (0, 1)
                put(x - sx, y - sy, self.tones[2]), put(x + sx, y + sy, self.tones[2])
        at, _ = self.along(self.links * 2)
        lf.over(px, self.charm, int(math.floor(at[0])) - self.top[0], int(math.floor(at[1])) - self.top[1])


def strip(sword, kick=(260.0, -130.0), zoom=4):
    entry = next(e for e in lf.WEAPONS if e[0] == sword)
    weapon, _ = lf.weapon(entry)
    at, charm, info = lf.hanging_parts(sword)
    reach = info["links"] * 2 + charm.shape[0] + 3
    pad_l = max(0, reach - at[0])
    w, h = max(weapon.shape[1] + pad_l, pad_l + at[0] + reach), at[1] + reach + 1
    chain = Chain((at[0] + pad_l, at[1]), charm, info)
    chain.kick(kick)
    cells, t = [], 0.0
    for when in TIMES:
        while t < when - 1e-9:
            chain.step()
            t += STEP
        px = np.zeros((h, w, 4), dtype=np.uint8)
        lf.over(px, weapon, pad_l, 0)
        chain.draw(px)
        cells.append(px)
    sheet = np.zeros((h, (w + 4) * len(cells), 4), dtype=np.uint8)
    sheet[..., :3], sheet[..., 3] = (58, 62, 74), 255
    for i, c in enumerate(cells):
        a = c[..., 3:4] / 255.0
        x0 = i * (w + 4) + 2
        sheet[:, x0:x0 + w, :3] = (c[..., :3] * a + sheet[:, x0:x0 + w, :3] * (1 - a)).astype(np.uint8)
    return np.kron(sheet, np.ones((zoom, zoom, 1), dtype=np.uint8))


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    which = sys.argv[2:] or ["w_key_gold", "w_key_dawn", "w_gunblade", "w_hunter_hammer", "w_water_sword"]
    rows = [strip(s) for s in which]
    width = max(r.shape[1] for r in rows)
    sheet = np.zeros((sum(r.shape[0] + 8 for r in rows), width, 4), dtype=np.uint8)
    sheet[..., :3], sheet[..., 3] = (58, 62, 74), 255
    y = 0
    for r in rows:
        sheet[y:y + r.shape[0], :r.shape[1]] = r
        y += r.shape[0] + 8
    Image.fromarray(sheet, "RGBA").save(os.path.join(out, "hang_strip.png"))
    print("hang_strip.png:", ", ".join(which), "at seconds", TIMES)
