"""Her front-view body as approved by hand (2026-12-31), in place of the generated one of lily_base2: evened shape, a rounder
bust, tan that follows her hips and inner thighs, tapering thighs, the user's own hands. Off until every view and all clothes
fit it: set the environment variable LILY_BODY=2 to draw with it (lily_base2 asks ON).

  Art/Base/Lily_Front_Body_Approved.png   the standing body (114x143, a frame of her own set)
  Art/Base/Lily_Hang_Arms_Approved.png    the separate arms of the hanging rig: g1_l, g1_r, g2_grip, g2_limp, side by side

She is put together in layers: tail, legs, torso, arms. The rows and columns in the tables are those of the approved picture;
`i` counts inward from column 35 on her left half of the picture (from 78 on the right half): both halves share one shape, the
light always comes from the left. `reshape` works on the design grid of lily_base2.draw_body, before she is dressed."""
import math
import os

import numpy as np
from PIL import Image

import lily_scales
from lily_pixels import MAT, Canvas, grow, mirror, rgb, stamp

ON = os.environ.get("LILY_BODY") == "2"
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Base")
FX, FY = 21, 11            # the approved picture's top-left pixel on the design grid is (-FX, -FY)
H, W = 128, 72
TONES = {"h": MAT["red"][0], "b": MAT["red"][1], "s": MAT["red"][2], "#": MAT["red"][3], "t": MAT["cream"][1],
         "w": MAT["cream"][3], "c": MAT["claw"][1], "f": "7b2d20"}
COL = {k: (*rgb(v), 255) for k, v in TONES.items()}
TAN_TONES = [np.array(c) for c in ((246, 216, 187), (223, 174, 144), (236, 199, 169))]

# her outline without arms (the outermost pixel) and where the tan of her chest begins
SIDE = {57: 7, 58: 7, 59: 7, 60: 7, 61: 7, 62: 8, 63: 8, 64: 8, 65: 9, 66: 9, 67: 9, 68: 10, 69: 10, 70: 11, 71: 12, 72: 12, 73: 13, 74: 13,
        75: 13, 76: 12, 77: 11, 78: 10, 79: 10, 80: 9, 81: 8, 82: 7, 83: 7, 84: 6, 85: 5, 86: 5, 87: 4, 88: 4}
CHEST = {57: 17, 58: 16, 59: 15, 60: 14, 61: 13, 62: 13, 63: 12, 64: 12, 65: 12, 66: 12, 67: 12, 68: 13, 69: 14, 70: 15}
# a hanging arm with its hand: first and last column on her left half of the picture
ARM = {65: (37, 44), 66: (37, 44), 67: (36, 44), 68: (36, 43), 69: (36, 43), 70: (36, 42), 71: (36, 42), 72: (36, 42), 73: (36, 42),
       **{y: (36, 41) for y in range(74, 81)}, 81: (36, 42), 82: (37, 43), 83: (37, 43), 84: (37, 42), 85: (38, 42), 86: (38, 42),
       87: (39, 43), 88: (39, 43)}
ELBOW = 74                 # a swaying arm grows or shrinks at this row
THIGH, SHIN, FOOT = 89, 99, 109      # rows where the legs begin, where a shin starts to slant toward a moved foot, where the foot piece begins

# hands (left half; the right one is mirrored, lit from the same side)
PALM = [".....#.....", "...##c##...", "..#c#c#c#..", "..#c#b#c#..", "..#h#b#b#..", "..#hbbbb#..", "..#hbttb#c.", "..#httttbb#",
        "..#hbttbb#.", "...#hbts#..", "...#hbbs#.."]                          # raised, open, the thumb toward her head
REACH = [".......#......", "..##..#c#.....", ".#cc#.#b#.....", "..##hh#hb#....", ".###bhhhb##...", "#ccbbbttbh###.", ".###bttttbhhh#",
         "..###bttbbbbhh", ".#ccbbbsbbbbbb", "..#####ssbbbbb", "........##sbbb", "..........##sb"]          # the same hand reaching out sideways
FOLD = ["#hbssssssss........", "#hhhhhhhhh####.....", "#hhbbbbbbbhhhb##...", "#hbbbbbbbbbbbbbcc#.", ".#bbbbbbbbbbbb###..",
        "..#sbbbbbbbbbbbcc#.", "...##sssss#ssb###..", ".....#####.###....."]         # forearm and hand folded in front of her chest
WAIST = ["#######.......", "hhhhhhh###....", "bbbbhhhhbb###.", "bbbbbbbbbbbcc#", "sbbbbbbbbb###.", "##ssbbbbbbbcc#",
         ".##ssssss####.", "...######....."]                                          # a hand laid on her waist
REST_L = ["...#hhbs#..", "...#hhbs#..", "..#hhbbs#..", "..#hbbbbs#.", ".#hhbbbbs#.", ".#hbsbbsb##", ".#hb#bb#bs#", ".#hb#bb#bs#",
          "..#c#cc#c#.", "..#c#cc#c#.", "...##cc##..", ".....##...."]            # propped on the edge beside her
REST_R = ["..#hbbs#...", "..#hbbs#...", "..#hbbss#..", ".#hbbbbs#..", ".#hbbbbss#.", "##bsbbsbs#.", "#hb#bb#bs#.", "#hb#bb#bs#.",
          ".#c#cc#c#..", ".#c#cc#c#..", "..##cc##...", "....##....."]
FRONT_L = ["#hhbbs#......", "#hhbbbs#.....", ".#hhbbs#.....", "..#hhbbs#....", "...#hhbbs#...", "....#hhbbs#..", ".....#hbbs#..",
           ".....#hbbbs#.", "....#hhbbbbs#", "....#hbsbbsb#", "....#hb#bb#b#", "....#hb#bb#b#", ".....#c#cc#c#", ".....#c#cc#c#",
           "......##cc##.", "........##..."]                                        # forearm and hand between her thighs
FRONT_R = ["......#hbbss#", ".....#hbbbss#", ".....#hbbss#.", "....#hbbss#..", "...#hbbss#...", "..#hbbss#....", "..#hbbs#.....",
           ".#hbbbs#.....", "#hbbbbss#....", "#bsbbsbs#....", "#b#bb#bs#....", "#b#bb#bs#....", "#c#cc#c#.....", "#c#cc#c#.....",
           ".##cc##......", "...##........"]
SIT = 27                   # rows a sitting body is lower in its frame than the standing one (only to read the tables below)
FRONT_ARM = {**{y: 13 for y in range(96, 102)}, **{y: 14 for y in range(102, 109)}}      # sitting, arms in front: their inner outline


def _load(name):
    return np.array(Image.open(os.path.join(BASE, name)).convert("RGBA"))


HANDS = True               # off for the frames that only measure her box (lily_anim.grab_set, rigged=False)
PARTS = False              # lily_anim.hang_parts is asking for the separate arms
_body = _parts = _flakes = None
HOME = {"L": (18.2, 68.2), "R": (17.4, 68.0)}      # the wrists the approved arms were drawn at
THIGH_EDGE = {113: 40, 114: 40, 115: 40, 116: 39, 117: 38, 118: 38, 119: 37, 120: 37, 121: 36, 122: 35, 123: 34}      # sitting, behind the hands beside her


def body():
    """The approved body on the design grid, without its hip flakes (lily_scales puts them on last, over what is bare)."""
    global _body, _flakes
    if _body is None:
        a = _load("Lily_Front_Body_Approved.png")
        _body = a[FY:FY + H, FX:FX + W].copy()
        _flakes = (_body == COL["f"]).all(-1)
        _flakes[:78] = False
        hips = _body[72 - FY + 5:]
        hips[(hips == COL["f"]).all(-1)] = COL["b"]
    return _body


def col(side, i):
    return (35 + i if side == "L" else 78 - i) - FX


def put(px, x, y, rows):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= y + j < px.shape[0] and 0 <= x + i < px.shape[1]:
                px[y + j, x + i] = COL[ch]


def is_tan(p):
    return p[3] > 0 and any((p[:3] == t).all() for t in TAN_TONES)


def _swap(rows):
    return [r[::-1].translate(str.maketrans("hs", "sh")) for r in rows]


def relight(px, y0, y1, x0, x1):
    """Rows of an arm: light on the left, shade on the right."""
    red = [np.array(COL[k]) for k in "hbs"]
    for y in range(y0, y1):
        r = [x for x in range(x0, x1) if any((px[y, x] == c).all() for c in red)]
        n = max(1, round(len(r) * 0.3))
        for k, x in enumerate(r):
            px[y, x] = COL["h" if k < n else "s" if k >= len(r) - n else "b"]


# --- layers -------------------------------------------------------------------------------------------------------------
def leg(px, side, dx=0, lift=0):
    """One leg from the hip down; its foot moved out by dx and up by lift, the shin slanting to where it is."""
    b = body()
    half = slice(0, 36) if side == "L" else slice(36, W)
    own = b.copy()
    own[:, 36:] = 0 if side == "L" else own[:, 36:]
    own[:, :36] = 0 if side == "R" else own[:, :36]
    # what hangs beside the leg in the picture (the tail) is not hers to carry: both legs are as wide as the tail-free one
    solid = b[..., 3] > 0
    solid[:, 36:] = solid[:, 35::-1]
    own[~solid] = 0
    for y in range(THIGH, 122):
        foot = y >= FOOT
        if not foot and y >= FOOT - lift:
            continue
        move = dx if foot else int(round(dx * min(max((y - SHIN) / 11.0, 0), 1)))
        to = y - FY - (lift if foot else 0)
        for x in np.nonzero(own[y - FY, half, 3])[0] + half.start:
            if 0 <= x + move < W and to < H:
                px[to, x + move] = own[y - FY, x]


def hips(px):
    b = body()
    for y in range(76, 89):
        o = SIDE[y]
        for s in "LR":
            for i in range(o, 22):
                if i == o:
                    p = COL["#"]
                elif i >= (11 if y >= 82 else o + 1):
                    p = b[y - FY, col(s, i)]
                elif s == "L":
                    p = COL["h" if i <= o + (3 if y <= 84 else 2) else "b"]
                else:
                    p = COL["s" if i <= o + (2 if y >= 85 else 1) else "b"]
                px[y - FY, col(s, i)] = p


def torso_half(px, s, first):
    """Her side from row `first` to the waist with nothing hanging in front of it; above it only the tan of her chest."""
    b = body()
    for y in range(57, 76):
        r = y - FY
        if y >= first:
            px[r, :36] = px[r, :36] if s == "R" else 0
            px[r, 36:] = px[r, 36:] if s == "L" else 0
        for i in range(CHEST.get(y, 99) if y < first else SIDE[y], 22):
            if y < first or i >= CHEST.get(y, SIDE[y] + 1):
                p = b[r, col(s, i)]
            elif i == SIDE[y]:
                p = COL["#"]
            elif s == "L":
                p = COL["h" if i == SIDE[y] + 1 or (i == SIDE[y] + 2 and y in (63, 64, 67)) else "b"]
            else:
                p = COL["s" if i <= SIDE[y] + (2 if y > 62 else 3) else "b"]
            px[r, col(s, i)] = p
    if s == "L":
        for y in (61, 62, 63):                     # the fold under a raised arm
            px[y - FY, col(s, CHEST[y] - 2)] = COL["s"]


def hanging_arm(px, s, dx=0, dy=0):
    """The approved arm at her side, its hand moved by a pixel or a few as it sways. Shoulder and chest beside it included."""
    b = body()
    flip = (lambda x: x) if s == "L" else (lambda x: 113 - x)
    for y in range(52, 65):
        for x in range(35, 57):
            X = flip(x) - FX
            if b[y - FY, X, 3]:
                px[y - FY, X] = b[y - FY, X]
    for y in range(65, 89):                             # what shows of her beside it
        for x in range(ARM[y][1] + 1, 57):
            px[y - FY, flip(x) - FX] = b[y - FY, flip(x) - FX]
    mine = np.zeros((H, W), dtype=bool)
    rows = [y for y in range(65, ELBOW)] + [ELBOW] * max(0, dy) + list(range(ELBOW + max(0, -dy), 89))
    for to, y in zip(range(65, 200), rows):
        move = dx if to > ELBOW + 4 else 0
        for x in range(ARM[y][0], ARM[y][1] + 1):
            X = flip(x) - FX
            if b[y - FY, X, 3]:
                px[to - FY, X + move] = b[y - FY, X]
                mine[to - FY, X + move] = True
    return mine


def open_shoulder(px, s):
    """For the hanging rig: no outline over the joint, the arm part's round shoulder shows there."""
    flip = (lambda x: x) if s == "L" else (lambda x: 113 - x)
    up = 1                                          # (the hanging frames stand one row higher than the standing picture)
    for y in range(48, 56):
        for x in range(38, 50 if y < 54 else 48):
            px[y + up - FY, flip(x) - FX] = 0
    for y, (x0, x1) in {53: (48, 49), 54: (46, 50), 55: (44, 50)}.items():
        for x in range(x0, x1 + 1):
            px[y + up - FY, flip(x) - FX] = COL["b"]
    px[55 + up - FY, flip(42) - FX] = 0
    px[53 + up - FY, flip(50) - FX] = px[53 + up - FY, flip(51) - FX] = COL["#"]
    px[54 + up - FY, flip(51) - FX] = COL["b"]
    if s == "L":
        for y in (56, 57, 58):
            for x in range(43, 50):
                px[y + up - FY, x - FX] = COL["h" if x < 44 else "b"]


# --- arms in any other pose: the generated arm, her own hand on it ---------------------------------------------------------
def arm_path(pose, dy=0):
    import lily_base2 as lb
    pts = [(p[0], p[1] + dy) for p in ((26.0, 47.0), pose["c1"], pose["c2"], pose["wrist"])]
    return lb.cubic(*pts, 26)


def arm_tube(pose, dy=0):
    path = arm_path(pose, dy)
    n = len(path)
    return stamp([(x, y, 1.5 + 2.2 * (1 - i / (n - 1)) ** 1.4) for i, (x, y) in enumerate(path)])


def direction(pose):
    p = arm_path(pose)
    dx, dy = p[-1][0] - p[-4][0], p[-1][1] - p[-4][1]
    n = math.hypot(dx, dy)
    return dx / n, dy / n


def kind(pose):
    """rest = hanging at her side (the approved arm), up = the hand points up (open palm),
    reach = it points out to the side, in = toward her, down = it hangs from a half raised arm, else the generated hand."""
    if pose["wrist"][1] >= 62 and 13.5 < pose["c2"][0] < 21 and pose["wrist"][0] > 15:
        return "rest"
    dx, dy = direction(pose)
    return "up" if dy < -0.8 else "reach" if dx < -0.7 else "in" if dx > 0.7 else "down" if dy > 0.8 else "free"


def raise_hands(px, poses, hide=(), dy=0):
    """Open palms on the arms that reach up; on the whole canvas (dy = lily_base2.BODY_SHIFT), after everything else."""
    import lily_base2 as lb
    for s in "LR":
        pose = poses[s]
        if s in hide or not HANDS or kind(pose) not in ("up", "reach", "in"):
            continue
        if kind(pose) == "in":
            wx, wy = int(round(pose["wrist"][0])), int(round(pose["wrist"][1]))
            rows, x0 = (FOLD, wx - 4) if wy < 57 else (WAIST, wx - 2)
            put(px, x0 if s == "L" else W - x0 - len(rows[0]), wy + dy - 2, rows if s == "L" else _swap(rows))
            continue
        if kind(pose) == "reach":                       # nothing of her but that hand is out there
            wx, wy = int(round(pose["wrist"][0])), int(round(pose["wrist"][1] + dy))
            out = np.zeros((H, W), dtype=bool)
            out[max(0, wy - 12):wy + 9, :wx + 1] = True
            px[out if s == "L" else mirror(out)] = 0
            x0 = wx - 11
            put(px, x0 if s == "L" else W - x0 - len(REACH[0]), wy - 8, REACH if s == "L" else _swap(REACH))
            continue
        old = lb.arm_parts(**pose, deltoid=False, dy=dy)
        gone = old["hand"].copy()
        for x, y in old["claws"]:
            gone[y, x] = True
        wy = int(round(pose["wrist"][1] + dy))
        path = arm_path(pose, dy)
        tube = arm_tube(pose, dy)
        rest = grow(stamp([(x, y, 1.5 + 2.2 * (1 - i / 25.0) ** 1.4) for i, (x, y) in enumerate(path[:19])]))
        gone = grow(gone | stamp([(x, y, 2.0) for x, y in path[19:]]))
        gone[wy:] = False
        gone &= ~rest                                   # (a bent arm goes on beside its hand)
        for x, y in old["claws"]:                       # and a claw that hung below the wrist
            if y >= wy and not tube[y, x]:
                gone[max(0, y - 1):y + 2, max(0, x - 1):x + 2] |= ~(rest | grow(tube))[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
        xs = np.nonzero(tube[wy + 1])[0]
        mid = (xs.min() + xs.max()) / 2.0
        lean = direction(pose)[0] / -direction(pose)[1]
        rows = PALM
        if s == "R":
            gone, mid, lean, rows = mirror(gone), W - 1 - mid, -lean, _swap(PALM)
        px[gone] = 0
        x0 = mid - (5.5 if s == "L" else 4.5)
        for j, row in enumerate(rows):
            put(px, int(math.floor(x0 + lean * 0.8 * (len(rows) - 1 - j) + 0.5)), wy - len(rows) + 1 + j, [row])
        _specks(px, wy, int(round(mid)))


def _specks(px, y0, x0, reach=12, size=4):
    """Take away what is left of the generated claws round a wrist: a few pixels that touch nothing."""
    seen = set()
    for y in range(max(0, y0 - reach), min(px.shape[0], y0 + reach)):
        for x in range(max(0, x0 - reach), min(W, x0 + reach)):
            if not px[y, x, 3] or (y, x) in seen:
                continue
            piece, todo = {(y, x)}, [(y, x)]
            while todo and len(piece) <= 400:
                cy, cx = todo.pop()
                for q in ((cy + a, cx + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                    if q not in piece and 0 <= q[0] < px.shape[0] and 0 <= q[1] < W and px[q][3]:
                        piece.add(q)
                        todo.append(q)
            seen |= piece
            if len(piece) <= size:
                for q in piece:
                    px[q] = 0


def loose_arm(pose, s):
    """An arm with its own outline, to lie over her body."""
    import lily_base2 as lb
    A = Canvas()
    arm = lb.arm_parts(**pose, deltoid=False)
    A.paint(arm["mask"], "red", rim=2)
    lb.arm_details(A, arm)
    hand = arm["hand"].copy()
    for x, y in arm["claws"]:
        hand[y, x] = True
    hand = grow(hand)
    if kind(pose) in ("up", "reach"):                      # raise_hands draws that one
        hand[:] = False
    if s == "R":
        A.px[:] = A.px[:, ::-1]
        relight(A.px, 0, H, 0, W)
        hand = mirror(hand)
    if kind(pose) == "down":                            # her standing hand, hung from this wrist
        to = int(round(pose["wrist"][1])) - 1
        dx = int(round(pose["wrist"][0] - HOME["L"][0]))
        A.px[to:] = 0
        b = body()
        for y in range(79, 89):
            for x in range(ARM[y][0], ARM[y][1] + 1):
                X, m = (x, dx) if s == "L" else (113 - x, -dx)
                if to + y - 79 < H and b[y - FY, X - FX, 3]:
                    A.px[to + y - 79, X - FX + m] = b[y - FY, X - FX]
    return A.px, hand


# --- the whole body --------------------------------------------------------------------------------------------------------
def reshape(cv, tail, poses, feet_dx=-2.0, lift_l=0, lift_r=0, hide=(), sit=None):
    """`cv` holds the generated body, `tail` the tail alone (pixels). Puts the approved body in its place; returns the mask of
    her bare trunk and legs, where the hip flakes may go."""
    if sit is not None:
        return _reshape_sitting(cv, sit)
    own_arms = {}
    px = cv.px
    old = px.copy()
    px[41:] = tail[41:]
    px[84:, :38] = 0                                   # nothing of the tail's root shows between her legs
    kinds = {s: "hidden" if s in hide else kind(poses[s]) for s in "LR"}
    keep_to = {s: (63 if kinds[s] in ("free", "reach", "in", "down") or (kinds[s] == "up" and poses[s]["c1"][1] > 47.5) else 60) for s in "LR"}
    for s in "LR":                                     # shoulders and raised arms: as generated
        half = slice(0, 36) if s == "L" else slice(36, W)
        rows = slice(0, keep_to[s] - FY)
        px[rows, half] = old[rows, half]
    for s, lift in (("L", lift_l), ("R", lift_r)):
        out = int(round(feet_dx + 2.0))
        leg(px, s, out if s == "L" else -out, lift)
    leg_edge = (px == COL["#"]).all(-1)                # the tail's own outline does not run down beside her thigh
    for y in range(95 - FY, 103 - FY):
        for x in range(66 - FX, 74 - FX):
            if leg_edge[y, x] and (px[y, x + 1] == COL["w"]).all() and (px[y, x + 2] == COL["t"]).all():
                px[y, x + 1] = COL["t"]
    hips(px)
    for s in "LR":
        layer = np.zeros_like(px)
        torso_half(layer, s, keep_to[s])
        on = layer[..., 3] > 0
        px[on] = layer[on]
    trunk = px[..., 3] > 0
    arms = np.zeros((H, W), dtype=bool)
    for s in "LR":
        if kinds[s] == "rest":
            home = HOME[s]
            half = slice(0, 36) if s == "L" else slice(36, W)
            px[52 - FY:57 - FY, half] = 0
            layer = np.zeros_like(px)
            dx = int(round(poses[s]["wrist"][0] - home[0]))
            on_arm = hanging_arm(layer, s, dx if s == "L" else -dx, int(round(poses[s]["wrist"][1] - home[1])))
            on = layer[..., 3] > 0
            px[on] = layer[on]
            arms |= on_arm
            own_arms[s] = on_arm
        elif kinds[s] in ("free", "in", "down") or (kinds[s] in ("up", "reach") and max(p[1] for p in arm_path(poses[s])) > 51):     # (one held up stays above her chest)
            layer, hand = loose_arm(poses[s], s)
            on = layer[..., 3] > 0
            yy, xx = np.mgrid[0:H, 0:W]
            on[:50] &= hand[:50]                       # above, arm and shoulder are one
            on[np.hypot(xx - (25.5 if s == "L" else 45.5), yy - 47.5) < 6.5] &= hand[np.hypot(xx - (25.5 if s == "L" else 45.5), yy - 47.5) < 6.5]
            px[on] = layer[on]
            arms |= on
            own_arms[s] = on
        elif kinds[s] == "hidden" and (s == "L" or poses[s]["wrist"][1] < 47):
            open_shoulder(px, s)
    bare = trunk & ~arms
    if kinds["R"] == "rest":
        bare[84 - FY, 69 - FX:71 - FX] = False         # (a flake there would touch her wrist)
    return bare, {s: own_arms.get(s, np.zeros((H, W), dtype=bool)) for s in "LR"}


def _reshape_sitting(cv, sit):
    px = cv.px
    b = body()
    beside = sit["variant"] == "A"
    old = px.copy()
    for y in range(57, 84):
        for s in "LR":
            for i in range(CHEST.get(y, 99) if y < 68 else SIDE[y], 22):
                x = col(s, i)
                px[y - FY, x] = COL["#"] if y >= 68 and i == SIDE[y] else b[y - FY, x] if y < 81 or i >= 12 else old[y - FY, x]
    for y in range(63, 68):
        px[y - FY, col("L", 11)], px[y - FY, col("R", 11)] = COL["b"], COL["s" if beside else "b"]
    if not beside:
        for y in range(63, 69):
            px[y - FY, col("L", 12)] = px[y - FY, col("R", 12)] = COL["s"]
    for y in range(84, 95):
        for s in "LR":
            for i in range(12, 22):
                if is_tan(b[y - FY, col(s, i)]):
                    px[y - FY, col(s, i)] = b[y - FY, col(s, i)]
    for y, ts, w in ((94, (18, 19), 20), (95, (18, 19), 20), (96, (18,), 19)):        # the tan runs on down the inner thighs
        for s in "LR":
            for i in ts:
                px[y - FY, col(s, i)] = COL["t"]
            px[y - FY, col(s, w)] = COL["w"]
    for s, (dx, dy) in zip("LR", sit["feet"]):                                        # the new feet under her shins
        half = slice(38 - FX, 57 - FX) if s == "L" else slice(57 - FX, 76 - FX)
        to = slice(max(0, half.start + dx), half.stop + dx)
        px[114 - FY + dy:, to] = 0
        f = b[114 - FY:122 - FY, half]
        t = px[114 - FY + dy:122 - FY + dy, to]
        f = f[:, f.shape[1] - t.shape[1]:] if s == "L" else f[:, :t.shape[1]]
        t[f[..., 3] > 0] = f[f[..., 3] > 0]
    trunk = px[..., 3] > 0
    before = px.copy()
    down = SIT + FY
    if beside:
        _thighs_behind_hands(px, old, down)
        put(px, 31 - FX, 113 - down, REST_L)
        put(px, 72 - FX, 113 - down, REST_R)
    else:
        for y in range(68, 81):                        # the upper arms and elbows, in front of her sides
            for s in "LR":
                e = FRONT_ARM.get(y + SIT, 13)
                for i in range(0, e + 1 if y > 68 else 12):
                    x = col(s, i)
                    px[y - FY, x] = COL["#"] if i == e and y > 68 else old[y - FY, x]
        part = (slice(108 - down, 126 - down), slice(43 - FX, 71 - FX))
        px[part] = _lap(sit)[part]
        px[108 - down:111 - down, 71 - FX] = 0          # (the end of the old elbow's outline)
        relight(px, 98 - down, 108 - down, 43 - FX, 50 - FX)
        relight(px, 98 - down, 108 - down, 64 - FX, 71 - FX)
        put(px, 43 - FX, 108 - down, FRONT_L)
        put(px, 58 - FX, 108 - down, FRONT_R)
    mine = (px != before).any(-1)
    probe = np.zeros_like(px)
    for x, y, rows in ((31, 113, REST_L), (72, 113, REST_R)) if beside else ((43, 108, FRONT_L), (58, 108, FRONT_R)):
        put(probe, x - FX, y - down, rows)
    mine |= probe[..., 3] > 0
    if not beside:
        for y in range(57, 81):
            for s in "LR":
                for i in range(0, FRONT_ARM.get(y + SIT, 13) + 1):
                    mine[y - FY, col(s, i)] = px[y - FY, col(s, i), 3] > 0
    left = np.arange(W) < 36
    return trunk & ~mine, {"L": mine & left, "R": mine & ~left}


def _thighs_behind_hands(px, old, down):
    """The generated flat hands go; the edge of each thigh closes behind them (the tail beside her stays)."""
    tan = [np.array(COL[k]) for k in "tw"]
    keep = [(y, x) for y in range(108 - down, 122 - down) for x in range(79 - FX, W) if any((old[y, x] == c).all() for c in tan)]
    for y, e in THIGH_EDGE.items():
        r = y - down
        px[r, max(0, 24 - FX):e - FX] = 0
        px[r, 114 - e - FX:114 - e - FX + (9 if y >= 117 else 7)] = 0
        for x, c in ((e, "#"), (e + 1, "s"), (e + 2, "s")):
            px[r, x - FX] = px[r, 113 - x - FX] = COL[c]
    for y, x in keep:
        px[y, x] = old[y, x]
    for y in range(112 - down, 118 - down):          # no hole between hand and tail
        for x in range(82 - FX, 78 - FX, -1):
            if not px[y, x, 3] and px[y, x + 1, 3]:
                px[y, x] = px[y, x + 1]


def _lap(sit):
    """Her lap and thighs with nothing in front of them (design grid): the other sitting pose, bare."""
    import lily_base2 as lb
    import lily_sit as ss
    import lily_wear
    had = lily_wear.TOP, lily_wear.BOTTOM, lily_wear.POUCH
    lily_wear.TOP = lily_wear.BOTTOM = lily_wear.POUCH = False
    try:
        cv = lb.own_draw_body(arm_pose=ss.ARMS["A"], tail_pts=ss.TAIL, legs_override=lambda: ss.legs("A", *sit["swing"]))
    finally:
        lily_wear.TOP, lily_wear.BOTTOM, lily_wear.POUCH = had
    return np.roll(cv.px, -lb.BODY_SHIFT, axis=0)


def finish(px):
    """After the stamped neck and the flakes (whole canvas): the tan runs up to her throat, and her hip flakes as approved."""
    b = body()
    for y in range(57 - FY, 62 - FY):
        for x in range(48 - FX, 67 - FX):
            if is_tan(b[y, x]):
                px[y + 16, x] = b[y, x]
    on = px[..., 3] > 0                                # a single pixel left open between arm and side
    px[~on & np.roll(on, 1, 0) & np.roll(on, -1, 0) & np.roll(on, 1, 1) & np.roll(on, -1, 1)] = COL["#"]


def flakes(cv, bare, sitting):
    """Her hip flakes: on the thighs of a standing body where the approved picture has them."""
    body()
    mask = bare.copy()
    if not sitting:
        mask[78:] = False
    lily_scales.paint(cv, lily_scales.FRONT_HIP_L, mask=mask)
    lily_scales.paint(cv, lily_scales.FRONT_HIP_R, mask=mask)
    if not sitting:
        on = _flakes & bare & (cv.px[..., 3] > 0) & (cv.px != COL["#"]).any(-1)
        cv.px[on] = COL["f"]


def hang_part(pose, front, side):
    """The approved separate arm of the hanging rig for this pose, on the whole canvas; None for any other pose."""
    global _parts
    if _parts is None:
        _parts = _load("Lily_Hang_Arms_Approved.png")
    y = pose["wrist"][1]
    k = 3 if front else 2 if abs(y - 23.0) < 0.01 else (0 if side == "L" else 1) if y < 4 else None
    if k is None:
        return None
    a = _parts[:, k * 114:(k + 1) * 114]
    out = np.zeros((H, W, 4), np.uint8)
    out[6:] = a[:H - 6, FX:FX + W]                      # (that picture stands one row higher than the standing one)
    return out
