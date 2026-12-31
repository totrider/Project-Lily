"""The dinosaur egg acted out (Design/meteors.md, 'Ideas'; a preview, nothing in the game).
Usage: python -I lily_dino_scene.py <out_dir> [baby 0-5]     -> dino_scene.gif, dino_scene.png (stills)
"""
import functools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_dinos as l
from lily_dinos import BASE, EB, EH, EW, H, Pose, Relief, picture, walking
from lily_leathery import save

SW, SH, G = 380, 150, 138                         # the stage, and its ground row
EGG = 230                                         # where the egg stands
HER_ROW, HER_MID = 121, 57                        # the ground row and the middle of her pictures
BG, SOIL = (88, 96, 114, 255), (58, 64, 80, 255)
STEP = 1.04                                       # what she walks in a frame of 50 ms, art px


@functools.lru_cache(None)
def her_picture(name, mirror, lean):
    i = l.lily(name, mirror)
    return i.rotate(lean, Image.NEAREST, center=(HER_MID, HER_ROW)) if lean else i


@functools.lru_cache(None)
def sprite(find):
    return l.cleaned(Image.open(os.path.join(l.SPRITES, f"find_{find}_00.png")).convert("RGBA"))


class Stage:
    def __init__(self, k):
        _, self.fn, self.colour = l.BABIES[k]
        self.shots, self.hearts, self.beats = [], [], []
        self.babies = {}
        self.gem = "ruby"
        self.eggs = [picture(l.egg(self.colour, s)) for s in range(3)]
        r = Relief(EW, EH)
        m = l.shell_form(r, keep=r.yy > l.jagged(r, EB - 17))
        l.spots(r, m, self.colour), r.tidy()
        self.half = picture(r.ground(EB))
        r = Relief(EW, EH)
        m = l.shell_form(r, keep=r.yy < l.jagged(r, EB - 25))
        l.spots(r, m, self.colour), r.tidy()
        self.cap = l.cleaned(picture(r))
        # who stands where; the acts below move them
        self.her, self.egg, self.shell, self.baby, self.hat, self.shown = ("walkp_side_00", 60, 0, True, 0), (0, 0, 0), False, None, None, None

    def beat(self, name):
        self.beats.append((name, len(self.shots)))

    def young(self, p):
        key = tuple(vars(p).values())
        if key not in self.babies:
            self.babies[key] = picture(self.fn(p))
        return self.babies[key]

    def lay(self, im, p, x, y):
        x, y = int(round(x)), int(round(y))
        cut = (max(0, -x), max(0, -y), min(p.width, SW - x), min(p.height, SH - y))
        if cut[2] > cut[0] and cut[3] > cut[1]:
            im.alpha_composite(p.crop(cut), (x + cut[0], y + cut[1]))

    def shot(self, ms=50):
        im = Image.new("RGBA", (SW, SH), BG)
        ImageDraw.Draw(im).rectangle((0, G + 1, SW, SH), fill=SOIL)
        name, x, up, mirror, lean = self.her
        her = lambda: self.lay(im, her_picture(name, mirror, lean), x - HER_MID, G - HER_ROW - up)
        if not name.startswith("sit"):
            her()
        if self.egg:
            stage, tilt, hop = self.egg
            p = self.eggs[stage]
            if tilt:
                p = p.rotate(tilt, Image.NEAREST, center=(EW / 2, EB - 6))
            self.lay(im, p, EGG - EW // 2, G - EB + 1 - hop)
        if name.startswith("sit"):
            her()
        inside = self.shell and self.baby and self.baby[4] is not None
        if self.shell and not inside:
            self.lay(im, self.half, EGG - EW // 2, G - EB + 1)
        if self.baby:
            pose, bx, up, right, rim = self.baby
            p = self.young(pose)
            if rim is not None:                                            # still in the shell: only what is above its rim
                a = np.array(p)
                a[max(0, rim):] = 0
                a[max(0, rim - 10):, :16], a[max(0, rim - 10):, 41:], a[18:, 43:] = 0, 0, 0      # (the rest of it is behind the shell)
                p = Image.fromarray(a, "RGBA")
            if right:
                p = p.transpose(Image.FLIP_LEFT_RIGHT)
            self.lay(im, p, bx - 26 if not right else bx - (p.width - 26), G - BASE + 1 - up)
        if inside:
            self.lay(im, self.half, EGG - EW // 2, G - EB + 1)
        if self.hat:
            hx, hy, turn = self.hat
            p = self.cap.rotate(turn, Image.NEAREST, expand=True)
            self.lay(im, p, hx - p.width / 2, hy - p.height / 2)
        if self.shown:
            p = sprite(self.gem)
            self.lay(im, p, self.shown[0] - p.width / 2, self.shown[1] - p.height / 2)
        for h in self.hearts:
            h[2] += 1
            if h[2] > 0:
                t = h[2]
                hx, hy = int(h[0] + 2.4 * math.sin(t / 5 + h[0])), int(h[1] - t * 0.8)
                if 0 <= hx < SW - 5 and 0 <= hy < SH - 5 and (t < 22 or t % 2):
                    l.heart(im, hx, hy)
        self.hearts = [h for h in self.hearts if h[2] < 30]
        self.shots.append((im, ms))

    # ---- moves ----
    def love(self, x, y, late=0):
        self.hearts.append([x, y, -late])

    def follow(self, gap, t, speed=STEP):
        """The baby keeps walking behind her, facing left."""
        self.baby = (walking(t), self.her[1] + gap, 0, False, None)

    def her_walk(self, to, extra=None):
        x0, right = self.her[1], to > self.her[1]
        n = int(abs(to - x0) / STEP)
        for q in range(n):
            f = int(q * 0.05 * 12) % 12
            self.her = (f"{'walkp' if right else 'walk'}_side_{f:02d}", x0 + (to - x0) * (q + 1) / n, 0, right, 0)
            if extra:
                extra(q)
            self.shot()
        self.her = (f"{'walkp' if right else 'walk'}_side_00", to, 0, right, 0)

    def her_turn(self, to, x=None):
        """'right', 'left' or 'front', from wherever she looks now. (turn_r is drawn looking right already.)"""
        now = "front" if self.her[0].startswith(("idle", "sit", "present")) else "right" if self.her[3] else "left"
        x = self.her[1]
        steps = []
        if now != "front":
            steps += [f"turn_{now[0]}_{k:02d}" for k in (7, 5, 3, 1)]
        if to != "front":
            steps += [f"turn_{to[0]}_{k:02d}" for k in (1, 3, 5, 7)]
        for s in steps:
            self.her = (s, x, 0, False, 0)
            self.shot()
        self.her = ("idle_00", x, 0, False, 0) if to == "front" else (f"{'walkp' if to == 'right' else 'walk'}_side_00", x, 0, to == "right", 0)

    def hold(self, n, each=None):
        for q in range(n):
            if each:
                each(q)
            self.shot()

    def hop(self, frm, to, high, n, right=False, rims=None, mid=None):
        for q in range(n):
            t = (q + 1) / n
            up = frm[1] + (to[1] - frm[1]) * t + high * 4 * t * (1 - t)
            self.baby = (Pose(air=q < n - 1, tail=3 * (0.5 - t), head=(0, -1 if t < 0.5 else 1)), frm[0] + (to[0] - frm[0]) * t, up, right, rims(up) if rims else None)
            if mid:
                mid(t)
            self.shot()
        for up in (3, 2, 1, 0):
            self.baby = (Pose(up=up, tail=-up * 0.6), to[0], to[1], right, None)
            self.shot()


def play(k=0):
    s = Stage(k)
    s.beat("she finds it")
    s.shot(500)
    s.her_walk(120)
    wobble = (5, 9, 5, 0, -4, -7, -3, 0, 2, 0)
    s.hold(5), s.hold(20, lambda q: setattr(s, "egg", (0, wobble[q % 10] if q < 10 else 0, 0)))
    s.love(136, 44), s.hold(6)
    s.her_walk(188)
    s.her_turn("front")
    s.beat("she sits on it")
    for f in range(6):                                                     # up onto it
        for h in range(2):
            t = min(1, max(0, (f * 2 + h - 2) / 7))
            s.her = (f"sitB_down_{f:02d}", 188 + (EGG - 188) * t, 35 * t + 14 * 4 * t * (1 - t), False, 0)
            s.shot()
    def warm(q):
        s.her = (f"sitB_{q // 3 % 16:02d}", EGG, 35, False, 0)
        if q in (8, 22, 30, 44, 56):
            s.love(EGG + (26 if q % 4 == 0 else -34), 62 + q % 7)
    s.hold(48, warm)
    s.beat("something moves")
    def stir(q):
        j = (0, 1, 3, 2, 0, 0)[q % 6] if q % 14 < 6 else 0
        s.egg = (0 if q < 14 else 1, (0, 4, -4, 3, 0, 0)[q % 6] if j else 0, j)
        s.her = ("sitB_00", EGG, 35 + j, False, 0)
    s.hold(30, stir)
    s.egg = (1, 0, 0)
    for f in range(5, -1, -1):                                             # off it again, quickly
        for h in range(2):
            t = min(1, ((5 - f) * 2 + h) / 9)
            s.her = (f"sitB_down_{f:02d}", EGG - 72 * t, 35 * (1 - t) + 16 * 4 * t * (1 - t), False, 0)
            s.shot()
    s.her_turn("right")
    s.beat("it hatches")
    s.hold(16, lambda q: setattr(s, "egg", (1, (4, -5, 5, -3, 0, 0, 0, 0)[q % 8], (1, 2, 1, 0, 0, 0, 0, 0)[q % 8])))
    s.egg = (2, 0, 0)
    s.hold(14), s.hold(6, lambda q: setattr(s, "egg", (2, (3, -3, 4, -4, 5, -5)[q], q % 2)))
    s.egg, s.shell = None, True
    top = G - 43                                                           # where the cap sits on its head
    low = -18                                                              # so far down is it at first
    for q in range(10):
        t = (q + 1) / 10
        up = low * (1 - min(1.0, 1.15 * math.sin(t * 1.9)))
        s.baby = (Pose(shut=q < 7), EGG - 2, up, False, int(BASE - 10 + up))
        s.hat = (EGG + 1, top - up - 26 * math.sin(math.pi * t), -14 - 360 * t if t < 1 else -14)
        s.shot()
    def sit(pose, dy=0):
        s.baby = (pose, EGG - 2, 0, False, BASE - 10)
        s.hat = (EGG + 1 + pose.head[0], top + pose.head[1] + dy, -14)
    def hello(q):
        sit(Pose(shut=q in (9, 10, 11, 16, 17), head=(-1 if 20 < q < 40 else 0, 1 if q % 12 < 3 else 0)))
        s.her = ("walkp_side_00", EGG - 72, 0, True, -5 if q > 14 else -min(5, q // 3))
        if q in (22, 30):
            s.love(EGG - 60 + q, 60)
    s.hold(46, hello)
    s.beat("out it comes")
    for d in (1, 2, 2, 1):
        sit(Pose(up=d), d), s.shot()
    s.her = ("walkp_side_00", EGG - 72, 0, True, 0)
    def fly(t):                                                            # its hat stays behind
        s.hat = (EGG + 6 + 34 * t, top + (G - 7 - top) * t * t - 22 * math.sin(math.pi * t), -14 - 166 * t)
    s.hop((EGG - 2, 0), (EGG - 26, 0), 22, 11, mid=fly)
    def stand(q):
        s.baby = (Pose(shut=q in (14, 15), tail=2.2 * math.sin(q * 0.9), head=(0, -1 if q % 16 < 9 else 0)), EGG - 26, 0, False, None)
        if q in (6, 14, 24):
            s.love(EGG - 34 - q % 5, 82)
    s.hold(34, stand)
    s.beat("it follows her")
    s.her_turn("left")
    gap = EGG - 26 - s.her[1]
    lag = [0.0]
    def behind(q):
        go = max(0, min(1, (q - 8) / 6)) * (STEP * 1.04)                   # it needs a moment to notice, then keeps up
        lag[0] += go
        s.baby = (walking(lag[0] / 13.33) if go else Pose(tail=0), EGG - 26 - lag[0], 0, False, None)
        if q in (40, 76):
            s.love(s.baby[1] + 4, 82)
    s.her_walk(62, behind)
    s.her_turn("right")
    s.beat("it has an idea")
    x = s.baby[1]
    s.hold(14, lambda q: setattr(s, "baby", (Pose(tail=2 * math.sin(q), up=1 if q % 4 < 2 else 0, shut=q in (6, 7)), x, 0, False, None)))
    s.hop((x, 0), (x, 0), 9, 7, right=True)
    run = [x, 0.0]
    def dash(v):
        def go(q):
            run[0] += v * min(1, (q + 1) / 5)
            run[1] += abs(v) / 18.3
            s.baby = (walking(run[1], 5.5), run[0], 0, v > 0, None)
            s.shown = (run[0] - 21, G - 22 - s.baby[0].up) if v < 0 else None
        return go
    n = int((SW + 40 - x) / 4.6) + 2
    s.hold(n, dash(4.6))
    s.baby = None
    s.hold(12)
    s.beat("a present")
    n = int((run[0] - x - 4) / 4.2) + 2
    s.hold(n, dash(-4.2))
    x = run[0]
    s.hold(10, lambda q: setattr(s, "baby", (Pose(tail=2.4 * math.sin(q * 1.1)), x, 0, False, None)))
    s.her_turn("front")
    a = s.shown
    hx, hy = s.her[1] - HER_MID + 56.5, G - HER_ROW + 11
    for q in range(12):                                                    # tossed to her, and up it goes
        t = (q + 1) / 12
        s.shown = (a[0] + (hx - a[0]) * t, a[1] + (hy - a[1]) * t - 30 * math.sin(math.pi * t) * (1 - t))
        s.her = (f"present_start_{min(2, q // 3):02d}", s.her[1], 0, False, 0)
        s.baby = (Pose(up=max(0, 2 - q // 2), head=(0, -1)), x, 0, False, None)
        s.shot()
    def show(q):
        s.her = (f"present_{q // 3 % 8:02d}", s.her[1], 0, False, 0)
        s.shown = (hx, hy + (0, -1, -1, 0)[q // 5 % 4])
        h = q % 18
        s.baby = (Pose(air=h < 8, up=0 if h < 8 else max(0, 10 - h), tail=2 * math.sin(q * 0.8)), x, 7 * math.sin(math.pi * h / 8) if h < 8 else 0, False, None)
        if q % 13 == 4:
            s.love(s.her[1] + (24 if q % 2 else -32), 34)
    s.hold(54, show)
    s.beat("goodbye")
    s.shown = None
    def idle(q):
        s.her = (f"idle_{q // 3 % 16:02d}", s.her[1], 0, False, 0)
    s.hold(8, lambda q: (idle(q), setattr(s, "baby", (Pose(tail=2 * math.sin(q)), x, 0, False, None))))
    gone = [x, 0.0]
    def leave(q):
        idle(q)
        gone[0] += 2.1
        gone[1] += 2.1 / 13.33
        s.baby = (walking(gone[1]), gone[0], 0, True, None)
    s.hold(38, leave)
    def back(q):                                                           # one look back
        idle(q)
        s.baby = (Pose(shut=q in (12, 13), head=(0, -1 if q > 4 else 0), tail=2 * math.sin(q * 0.9)), gone[0], 0, False, None)
        if q == 10:
            s.love(gone[0] - 6, 80), s.love(s.her[1] + 18, 40, 8)
    s.hold(30, back)
    s.hold(int((SW + 34 - gone[0]) / 2.1), leave)
    s.baby = None
    s.hold(24, idle)
    return s


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    s = play(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    print(len(s.shots), "frames", sum(ms for _, ms in s.shots) / 1000, "s", s.beats)
    save(s.shots, os.path.join(out, "dino_scene.gif"), 2)
    at = [n for _, n in s.beats] + [len(s.shots)]
    pick = [int(a + (b - a) * f) for a, b in zip(at, at[1:]) for f in (0.12, 0.45, 0.85)]
    o = Image.new("RGB", (4 * (SW + 4), (len(pick) + 3) // 4 * (SH + 4)))
    for n, q in enumerate(pick):
        o.paste(s.shots[q][0].convert("RGB"), (n % 4 * (SW + 4), n // 4 * (SH + 4)))
    o.save(os.path.join(out, "dino_scene.png"))
    a = s.beats[3][1] + 36                                                 # the hatching, large
    o = Image.new("RGB", (5 * 480, 2 * 400))
    for n, q in enumerate((a, a + 2, a + 4, a + 6, a + 8, a + 12, a + 30, a + 60, a + 63, a + 67)):
        o.paste(s.shots[q][0].convert("RGB").crop((130, 40, 290, 150)).resize((476, 327), 0), (n % 5 * 480, n // 5 * 400))
    o.save(os.path.join(out, "dino_hatch.png"))
