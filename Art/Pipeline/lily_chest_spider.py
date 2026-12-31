"""The visiting machine, eighth round (Design/walker.md): two body parts like a spider. A small head in front carries the one great
eye, the ears, the snout and the arms; close against it sits the big plated treasure chest with her cockpit in it.
Original design; parts and colours from lily_strongbox.py.
Usage: python -I lily_chest_spider.py <out_dir>   -> chest_spider_sheet.png. Nothing here goes into the game yet.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lily_walker

lily_walker.W = max(lily_walker.W, 164)   # room behind for the tail; set before the others take it over
import lily_strongbox as sb
from lily_strongbox import CX, GLINT, GR, H, UP, W, XX, YY, arm, blank, c, ear, eye, flip, form, grow, paint, put, snout


WHEEL = 5.2                              # radius of the wheels that come out of the feet


def wheel(cv, x, floor, size, turn, fast, far):
    """A wheel standing on row `floor`: dark tyre, teal rim, brass spokes; at speed the spokes blur into a disc with a passing glint."""
    r = WHEEL * size
    if r < 1.2:
        return
    y = floor - r
    d, a = np.hypot(XX - x, YY - y), np.arctan2(YY - y, XX - x)
    m = d <= r
    cv.px[grow(m) & ~m] = c("sb_dark", 3)
    cv.px[m] = c("sb_dark", 1)
    cv.px[m & (d > r - 1.5) & (a < -1.2) & (a > -2.7)] = c("sb_dark", 0)
    rim = d <= r - 1.6
    cv.px[rim] = c("sb_teal", 2 if far else 1)
    if fast:
        cv.px[rim & (np.abs((a - turn + np.pi) % (2 * np.pi) - np.pi) < 0.6)] = c("sb_teal", 1 if far else 0)
        cv.px[d <= r * 0.42] = c("sb_gold", 2 if far else 1)
    else:
        for i in range(3):
            q = turn + i * 2 * np.pi / 3
            for t in np.linspace(0, max(0, r - 1.8), 6):
                put(cv, x + np.cos(q) * t, y + np.sin(q) * t, c("sb_gold", 2 if far else 1))
    put(cv, x, y, c("sb_gold", 1 if far else 0))


def leg(cv, hip, knee, ankle, foot, far=False, k=0.8, both=True, roll=None):
    """A spider's arch: up from the hip to a high knee, then a long shin down to three dark claws.
    roll = (size, turn, fast): the wheel is out by size (0-1) and the claws fold up over it as a mudguard."""
    plate = far if isinstance(far, str) else "sb_far" if far else "sb_red"            # (far may name the plates' material itself)
    for f in ((list, flip) if both else (list,)):
        out = roll[0] if roll else 0
        for dx in (-3.8, 3.4, -0.2):
            form(cv, f([(foot[0] + dx * 0.5, foot[1] - 2 - 8 * out, 1.4), (foot[0] + dx * (1 + 0.55 * out), foot[1] - 7 * out, 0.8)]), "sb_dark")
        form(cv, f([(*ankle, 2 * k), (foot[0], foot[1] - 3 - 4 * out, 2.2 * k)]), "sb_dark")
        if roll:
            wheel(cv, f([(*foot, 1)])[0][0], foot[1] + 1.2, *roll, far)
        form(cv, f([(*knee, 3.4 * k), ((knee[0] + ankle[0]) / 2, (knee[1] + ankle[1]) / 2, 4 * k), (*ankle, 2.4 * k)]), plate)
        form(cv, f([(*hip, 3.4 * k), ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2, 4.6 * k), (*knee, 4 * k)]), plate)
        form(cv, f([(*knee, 2.2 * k)]), "sb_dark" if far else "sb_teal")


def plates(cv, mask, x0, x1, y0, y1):
    """Shades a chest part as metal and lays the two teal straps over it."""
    u, v = (XX - (x0 + x1) / 2) / (x1 - x0) * 2, (YY - y0) / max(1, y1 - y0)
    paint(cv, mask, np.where((v < 0.25) & (u < 0.7), 0, np.where((v > 0.8) | (u > 0.78), 2, 1)), "sb_red")
    inner = mask & ~grow(~mask)
    for s in (-0.52, 0.52):
        x = round((x0 + x1) / 2 + s * (x1 - x0) / 2)
        cv.px[mask & (np.abs(XX - x) <= 3)] = c("sb_red", 3)
        for d, t in ((-2, 0), (-1, 1), (0, 1), (1, 1), (2, 2)):
            cv.px[mask & (XX == x + d)] = c("sb_teal", t)
        cv.px[inner & (XX == x) & ((YY - round(y1)) % 8 == 4)] = c("sb_gold", 0)      # rivets down the straps
        cv.px[inner & (XX == x) & ((YY - round(y1)) % 8 == 5)] = c("sb_teal", 3)
    return inner


def seam(cv, x0, x1, y, on=None):
    """A joint between two plates: a dark line with a lit edge under it."""
    for row, t in ((y, 3), (y + 1, 0)):
        m = (YY == row) & (XX >= x0) & (XX <= x1)
        cv.px[m if on is None else m & on] = c("sb_red", t)


def hatch(cv, x0, y0, x1, y1):
    """A little service door: hinges on the left, a brass handle on the right."""
    box = (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        box &= ~((XX == x) & (YY == y))
    edge = box & ((XX == x0) | (XX == x1) | (YY == y0) | (YY == y1))
    cv.px[box] = c("sb_red", 1)
    cv.px[box & (YY == y0 + 1)] = c("sb_red", 0)
    cv.px[box & (YY == y1 - 1)] = c("sb_red", 2)
    cv.px[edge] = c("sb_red", 3)
    for y in (y0 + 3, y1 - 3):
        put(cv, x0 + 1, y, c("sb_gold", 1)); put(cv, x0 + 2, y, c("sb_gold", 1))
    for y in range(y0 + 4, y1 - 3):
        put(cv, x1 - 2, y, c("sb_gold", 0 if y == y0 + 4 else 1))


def vents(cv, x, y, n=3, w=4):
    """Slits that let the warm air out."""
    for i in range(n):
        cv.px[(YY == y + i * 3) & (XX >= x) & (XX < x + w)] = c("sb_dark", 2)
        cv.px[(YY == y + i * 3 + 1) & (XX >= x) & (XX < x + w)] = c("sb_red", 0)


def chest(cv, x0, x1, rim, bottom, height, opened=False, rider=None, slope=0.0, cut=None, taper=0.0):
    """The rear body. Shut: a domed lid. Open: the lid leans back behind the seat and shows its lining.
    slope: the lid falls away toward the right (the back, seen from the side); cut: rows below this line are left out;
    taper: how much narrower it is at the bottom."""
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2
    if opened:
        back = (np.abs((XX - mid) / half) ** 3 + np.abs((YY - rim) / height) ** 3 <= 1) & (YY <= rim)
        back &= np.roll(back, 1, 1) | np.roll(back, -1, 1)
        paint(cv, back, np.where(XX > mid + half * 0.8, 2, 1), "sb_red")
        lining = back & (np.abs((XX - mid) / (half - 4)) ** 3 + np.abs((YY - rim) / (height - 4)) ** 3 <= 1)
        cv.px[lining] = c("sb_tan", 1)
        cv.px[lining & (((XX - int(mid) + YY) % 9 == 0) | ((XX - int(mid) - YY) % 9 == 0))] = c("sb_tan", 2)
        cv.px[lining & grow(~lining)] = c("sb_dark", 2)
        form(cv, [(mid, rim, 13), (mid, rim - 15, 11.5), (mid, rim - 19, 10)], "sb_teal", clip=YY <= rim, lo=-0.6)
        if rider is not None:
            h, w = rider.shape[:2]
            part = cv.px[rim + UP - h:rim + UP, int(mid) - w // 2:int(mid) - w // 2 + w]
            on = rider[..., 3] > 0
            part[on] = rider[on]
        for s in (-1, 1):
            form(cv, [(mid + s * 21, rim - 4, 3.6)], "sb_gold")                      # gauges
            cv.px[np.hypot(XX - mid - s * 21, YY - rim + 4) <= 2.4] = (255, 246, 226, 255)
            put(cv, mid + s * 21, rim - 4, c("sb_red", 1)); put(cv, mid + s * 21 + 1, rim - 5, c("sb_red", 1))
            form(cv, [(mid + s * 13, rim, 0.9), (mid + s * 14, rim - 6, 0.9)], "sb_dark")
            form(cv, [(mid + s * 14, rim - 8, 1.7)], "sb_gem")
    else:
        tall = height * (1 - slope * np.clip((XX - mid) / half, -1, 1))
        top = (np.abs((XX - mid) / (half + 1)) ** 2.8 + np.abs((YY - rim) / tall) ** 2.3 <= 1) & (YY <= rim)
        top &= np.roll(top, 1, 1) | np.roll(top, -1, 1)
        inner = plates(cv, top, x0, x1, rim - height, rim)
        between = (np.abs(XX - mid) < round(0.52 * half) - 3) & inner
        seam(cv, x0, x1, rim - 9, between)
        for a, b, y in ((-9, 1, 4), (4, 5, 4)):
            cv.px[inner & (XX >= mid + a) & (XX <= mid + b) & (YY == rim - height + y)] = GLINT
    down = np.clip((YY - rim) / (bottom - rim), 0, 1)
    low = (np.abs((XX - mid) / (half * (1 - taper * down ** 1.3))) ** 5 + np.clip((YY - rim) / (bottom - rim), 0, 9) ** 3.2 <= 1) & (YY >= rim)
    if cut is not None:
        low &= YY <= cut
    plates(cv, low, x0, x1, rim - 4, bottom)
    for i, t in enumerate((0, 1, 2)):                                                # rim
        cv.px[low & (YY == rim + i)] = c("sb_gold", t)
    form(cv, [(mid, rim + 3, 3.4)], "sb_gold")
    form(cv, [(mid, rim + 3, 1.7)], "sb_gem", outline=False)


# the gentle S (the user's pick); up to REST_FROM it is the frame under the chest and never moves, beyond it is the tail
KEEL = [(47, 70, 4), (58, 71, 5.6), (71, 69, 6), (84, 62, 5.6), (96, 53, 5), (107, 47, 4.4), (118, 46, 3.7), (129, 45, 3), (137, 39, 2.3),
        (140, 31, 1.5)]
FRONT_TAIL = [(82, 50, 5), (93, 41, 4.6), (103, 36, 4), (112, 35, 3.3), (120, 31, 2.6), (123, 23, 1.7)]   # clear of the far knee
KEEL_FROM, FRONT_FROM = 6, 2              # the smoothing reaches one point back: any earlier and the clamp on the chest moves too


def sway(points, first, phase, amount=0.0, lift=0.0, lag=0.75):
    """The tail in motion: a wave that runs from point `first` out to the tip, wider toward the tip. phase = radians through the
    beat, amount / lift = radians at the tip (lift holds it higher). The parts keep their lengths, so it bends and never stretches."""
    out, n = [tuple(p) for p in points[:first]], len(points) - first
    for i in range(first, len(points)):
        dx, dy = points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]
        k = i - first
        a = (0.35 + 0.65 * k / max(1, n - 1)) * (amount * np.sin(phase - lag * k) - lift)
        x, y, _ = out[-1]
        out.append((x + dx * np.cos(a) - dy * np.sin(a), y + dx * np.sin(a) + dy * np.cos(a), points[i][2]))
    return out


def keel_line(points=None):
    """The keel's middle under the chest, as a row for every column (only as far as it runs steadily to the back)."""
    k = sb.smooth(points or KEEL)
    turn = np.argmax(np.append(np.diff(k[:, 0]) <= 0, True)) + 1
    return np.interp(XX, k[:turn, 0], k[:turn, 1])


def keel(cv, clamps, points=None, first=16):
    """The backbone: from under the head, beneath the chest and out behind as the tail, in one curve that may bend any way. Tan
    plates on its underside, an emerald at the end; brass clamps where the chest's straps are fastened to it."""
    points = points or KEEL
    k = sb.smooth(points)
    t = np.gradient(k[:, :2], axis=0)
    t /= np.maximum(0.05, np.hypot(t[:, 0], t[:, 1]))[:, None]
    (x, y, _), (tx, ty) = k[-1], t[-4]
    form(cv, [(x + tx, y + ty, 1.8), (x + tx * 4, y + ty * 4, 2.5), (x + tx * 9, y + ty * 9, 0.5)], "sb_gem")
    m = form(cv, points, "sb_red")
    near = np.argmin([np.hypot(XX - a, YY - b) - r for a, b, r in k], axis=0)
    off = t[near, 0] * (YY - k[near, 1]) - t[near, 1] * (XX - k[near, 0])              # which side of the curve, and how far
    low = m & (off > k[near, 2] * 0.3)
    cv.px[low] = c("sb_tan", 1)
    cv.px[low & (off > k[near, 2] * 0.75)] = c("sb_tan", 2)
    cv.px[low & grow(m & ~low)] = c("sb_red", 3)
    for i in range(first, len(k) - 6, 8):                                               # its plates
        (x, y, rad), (tx, ty) = k[i], t[i]
        for q in np.linspace(-rad, rad, 14):
            put(cv, x - ty * q, y + tx * q, c("sb_red" if q < rad * 0.3 else "sb_tan", 2))
    for x in clamps:
        i = np.argmax(k[:, 0] >= x)
        y = k[i, 1]
        form(cv, [(x, y - 5, 2.6), (x + 0.6, y - 1, 2.6)], "sb_gold")
        put(cv, x, y - 3, c("sb_gold", 2))


def head(cv, x, y, rx, ry):
    """A rounded helmet over a tan jaw plate, a teal seam between them."""
    nx, ny = (XX - x) / rx, (YY - y) / ry
    m = np.abs(nx) ** 2.2 + np.abs(ny) ** 2.2 <= 1
    m &= np.roll(m, 1, 1) | np.roll(m, -1, 1)
    lit = np.hypot(nx + 0.4, ny + 0.5)
    paint(cv, m, np.where(lit < 0.6, 0, np.where(lit > 1.25, 2, 1)), "sb_red")
    keel = m & (((XX - x) / (rx * 0.6)) ** 2 + ((YY - y - ry) / (ry * 0.55)) ** 2 <= 1)
    cv.px[keel] = c("sb_tan", 1)
    cv.px[keel & (XX > x + rx * 0.25)] = c("sb_tan", 2)
    cv.px[keel & grow(m & ~keel)] = c("sb_red", 3)
    seam = np.round(y + ry * 0.2 + 2 * (1 - nx ** 2))
    cv.px[m & (YY == seam)] = c("sb_teal", 0)
    cv.px[m & (YY == seam + 1)] = c("sb_teal", 1)
    cv.px[m & (YY == seam + 2)] = c("sb_teal", 2)


TAPER = 0.34                             # seen from the front the chest narrows down to the keel it rests in


def front(mood, tail_points=None):
    cv, sink = blank(), 11 if mood == "shy" else 0
    hy, rim = 57 + sink, 24 + sink + (11 if mood == "shy" else 0)
    keel(cv, (), [(x, y + sink, r) for x, y, r in tail_points or FRONT_TAIL], first=6)
    if mood == "shy":
        leg(cv, (46, 68), (19, 58), (9, 78), (6, GR - 4), far=True)
    else:
        leg(cv, (46, 58), (17, 43), (7, 72), (4, GR - 4), far=True)
    chest(cv, CX - 29, CX + 29, rim, rim + 34, 44 if mood == "aboard" else 24, opened=mood == "aboard",
          rider=sb.lily_seated()[:35] if mood == "aboard" else None, taper=TAPER)
    if mood == "shy":
        leg(cv, (47, 77), (29, 67), (21, 82), (19, GR))
    else:
        leg(cv, (47, 65), (29, 53), (20, 77), (17, GR))
    ups = {"curious": (58, 14), "holding": (40, 40), "aboard": (60, 60), "shy": (-24, -24)}[mood]
    head(cv, CX, hy, 23, 19)
    for f, right, up in ((list, False, ups[0]), (flip, True, ups[1])):
        small_ear(cv, CX - 19, hy - 11, up, f)
    eye(cv, hy - 8, r=8.5, look={"curious": (-2, 0), "holding": (0, 3)}.get(mood, (0, 0)),
        upper={"shy": 0.5, "curious": 0.18, "holding": 0.2}.get(mood, 0.04), lower=0.2 if mood == "shy" else 0)
    snout(cv, hy + 8)
    y, sh = hy + 9, 49
    for f in (list, flip):
        form(cv, f([(sh, y, 4)]), "sb_dark")
    if mood == "curious":
        arm(cv, (sh, y), (38, y + 5), (31, y - 6), 105)
        arm(cv, (sh, y), (43, y + 11), (54, y + 9), 25, spread=26, right=True)
    elif mood == "holding":
        form(cv, [(CX, y + 21, 2.6), (CX, y + 16, 6), (CX, y + 12, 3)], "sb_gem")
        for right in (False, True):
            arm(cv, (sh, y), (41, y + 11), (51, y + 17), 10, spread=34, right=right)
    elif mood == "aboard":
        for right in (False, True):
            arm(cv, (sh, y), (38, y + 4), (33, y - 9), 105, spread=48, right=right)
    else:
        for right in (False, True):
            arm(cv, (sh, y), (41, y + 3), (50, y - 7), 45, spread=30, right=right)
    return cv


def small_ear(cv, x, y, up, f=list):
    a = np.radians(up)
    dx, dy = -np.cos(a), -np.sin(a)
    form(cv, f([(x, y, 2), (x + dx * 5, y + dy * 5, 3.2), (x + dx * 9, y + dy * 9, 2), (x + dx * 13, y + dy * 13, 0.5)]), "sb_red")
    form(cv, f([(x + dx * 4, y + dy * 4 + 0.5, 1.3), (x + dx * 9, y + dy * 9, 0.6)]), "sb_teal", outline=False)
    form(cv, f([(x, y, 1.6)]), "sb_dark")


# hip, knee, ankle, foot of each leg from the side
SIDE_LEGS = {"far front": ((50, 64), (40, 52), (33, 74), (31, GR - 4)), "far hind": ((62, 66), (84, 60), (98, 75), (102, GR - 4)),
             "near hind": ((62, 69), (75, 57), (83, 78), (86, GR)), "near front": ((56, 69), (51, 56), (47, 77), (46, GR))}


def leg_pose(name, move=(0, 0), bob=0):
    """One leg's joints from the side: the hip goes with the body, the foot is moved by `move`, the knee is worked out between them."""
    joints = SIDE_LEGS[name]
    hip, knee, ankle, foot = (np.array(p, float) for p in joints)
    if tuple(move) != (0, 0) or bob:
        a, b = np.hypot(*(knee - hip)), np.hypot(*(ankle - knee))
        u, v = knee - hip, ankle - hip
        way = np.sign(u[0] * v[1] - u[1] * v[0])                                       # the side the knee bends to never changes
        hip, ankle, foot = hip + (0, bob), ankle + move, foot + move
        d = ankle - hip
        n = np.hypot(*d)
        d, n = d / n, np.clip(n, abs(a - b) + 0.1, a + b - 0.1)
        along = (a * a - b * b + n * n) / (2 * n)
        across = np.array((d[1], -d[0])) * np.sqrt(max(0, a * a - along * along))
        knee = hip + d * along + across * way
        ankle = hip + d * n
    return tuple(hip), tuple(knee), tuple(ankle), tuple(foot)


def side_leg(cv, name, move=(0, 0), bob=0, roll=None):
    leg(cv, *leg_pose(name, move, bob), far=name.startswith("far"), both=False, roll=roll)


def side(points=None, rest=None, feet=None, bob=0, ear_up=118, reach=0, blink=0.0, roll=None, pitch=0.0, hand_up=0, hand=True):
    """Facing left: the chest sits right against the back of the head; the legs share one hub where the two meet.
    rest: the keel the chest is shaped to, when points is that keel in motion. feet: how far each foot is moved from where it stands;
    bob: the body lower by whole pixels; reach: the hand further ahead; blink: how far the eye's upper lid is down (0-1);
    roll: the wheels, see leg(); pitch: the nose higher (+) or lower (-), as a slope about the hub; hand_up: the hand higher;
    hand: False = the arm is left out, to be drawn by whoever asks."""
    feet = feet or {}
    cv, body = blank(), blank()
    tip = lambda x: bob + int(round(pitch * (x - 59)))
    for name in ("far front", "far hind"):
        side_leg(cv, name, feet.get(name, (0, 0)), bob, roll)
    side_body(body, points, rest, ear_up, blink)
    px = np.stack([np.roll(body.px[:, x], tip(x), 0) for x in range(W)], 1)
    cv.px[px[..., 3] > 0] = px[px[..., 3] > 0]
    for name in ("near hind", "near front"):
        side_leg(cv, name, feet.get(name, (0, 0)), bob, roll)
    form(cv, [(59, 69 + bob, 5)], "sb_red")                                           # the hub both near legs turn in
    form(cv, [(59, 69 + bob, 2.4)], "sb_dark")
    y = tip(30)
    form(cv, [(30, 69 + y, 3.8)], "sb_dark")
    if hand:
        arm(cv, (30, 69 + y), (23 - reach * 0.4, 77 + y - hand_up * 0.4), (12 - reach, 76 + y - abs(reach) * 0.3 - hand_up), 168 - hand_up, spread=34)
    return cv


def side_body(cv, points, rest, ear_up, blink):
    chest(cv, 50, 105, 24, 78, 23, slope=0.2, cut=keel_line(rest or points))
    hatch(cv, 71, 35, 85, 48)
    vents(cv, 97, 34)
    keel(cv, (64, 92), points)
    x, y = 39, 57
    collar = (((XX - x - 3) / 21) ** 2 + ((YY - y) / 19) ** 2 <= 1) & (XX > x + 10)   # a thin dark joint, no tube
    paint(cv, collar, np.where(YY < y - 8, 0, 1), "sb_dark")
    head(cv, x, y, 20, 18)
    small_ear(cv, 47, 45, ear_up)
    form(cv, [(24, 67, 3.4), (11, 70, 2.6)], "sb_tan")                                # snout, sticking out
    form(cv, [(26, 61, 5), (17, 63.5, 4.2), (9, 64.5, 3.8)], "sb_red")
    put(cv, 7, 63, c("sb_in", 2)); put(cv, 8, 63, c("sb_in", 2))
    for tx in (9, 13):
        put(cv, tx, 69, c("sb_tan", 0))
    form(cv, [(25, 49, 9.6)], "sb_red", hi=0.45, lo=-0.35)                             # the eye bulges forward
    d = np.hypot((XX - 22) / 0.8, YY - 49)
    cv.px[d <= 8.6] = c("sb_dark", 2)
    on = d <= 7.6
    cv.px[on] = c("sb_gem", 1)
    cv.px[on & (YY > 53)] = c("sb_gem", 2)
    cv.px[on & (np.abs(XX - 20) / 2 + np.abs(YY - 49) / 6.6 <= 1)] = c("sb_in", 2)
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, -1)):
        put(cv, 22 + dx, 45 + dy, (255, 255, 255, 255))
    lid = 43 + round(14 * blink)
    cv.px[on & (YY <= lid)] = c("sb_red", 1)
    if blink:
        cv.px[on & (YY == lid)] = c("sb_red", 3)


SHOWN = (("Curious", lambda: front("curious")), ("From the side", side), ("Holding with both hands", lambda: front("holding")),
         ("Lily aboard, lid tipped back", lambda: front("aboard")), ("Shy", lambda: front("shy")))


def sheet(out):
    lily = Image.open(os.path.join(HERE, "..", "..", "assets", "sprites", "lily", "idle_00.png")).convert("RGBA")
    pad, z, n = 24, 4, len(SHOWN)
    size = (n * W * z + (n + 1) * pad, 60 + H * z + 90 + 290)
    im = Image.new("RGBA", size, (236, 232, 224, 255))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    base = size[1] - 24
    d.text((pad, 60 + H * z + 22), "Game size, beside her", fill=(60, 44, 40), font=font)
    d.line((pad, base, size[0] - pad, base), fill=(180, 170, 158), width=2)
    for i, (name, draw) in enumerate(SHOWN):
        p = Image.fromarray(draw().px, "RGBA")
        x = pad + i * (W * z + pad)
        d.text((x, 18), name, fill=(60, 44, 40), font=font)
        d.line((x, 60 + (GR + UP + 2) * z, x + W * z, 60 + (GR + UP + 2) * z), fill=(180, 170, 158), width=2)
        im.alpha_composite(p.resize((W * z, H * z), 0), (x, 60))
        im.alpha_composite(lily.resize((lily.width * 2, lily.height * 2), 0), (x - 20, base - 122 * 2))
        im.alpha_composite(p.resize((W * 2, H * 2), 0), (x + 180, base - (GR + UP + 2) * 2))
    os.makedirs(out, exist_ok=True)
    im.convert("RGB").save(os.path.join(out, "chest_spider_sheet.png"))


if __name__ == "__main__":
    sheet(sys.argv[1])
