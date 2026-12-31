"""Animation frames for Lily, built from the locked base sprite (lily_base2.py): idle, walk, fall, carried.
Front-facing. Every frame is the full base redrawn with a few parameters changed (blink, head bob, arm sway, tail
wag, raised feet), so the character stays perfectly consistent.
Usage: python lily_anim.py <out_dir>   -> <anim>_<NN>.png (all cropped to one shared box), sheet_x3.png
"""
import copy
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lily_cache
lily_cache.record()          # (before the other imports: it notes what a draw reads, so an unchanged one is not run again)
import numpy as np
from PIL import Image

import lily_base2 as lb
import lily_dance          # (before any outfit is put on: it draws her bare head as it is imported)
import lily_side as ls
import lily_sit as ss
import lily_nap as nap
import lily_nap_plush as napplush
import lily_bow as lbow
import lily_swing as lswing
import side_lighting as sl
from lily_base2 import ARM_POSES, TAILS

W, H = lb.W, lb.H


def arms(l=(0.0, 0.0), r=(0.0, 0.0)):
    """The chosen A1b arms, with each wrist (and the elbow control point) moved by an offset."""
    p = copy.deepcopy(ARM_POSES["A1b"])
    for side, (dx, dy) in (("L", l), ("R", r)):
        p[side]["wrist"] = (p[side]["wrist"][0] + dx, p[side]["wrist"][1] + dy)
        p[side]["c2"] = (p[side]["c2"][0] + dx * 0.6, p[side]["c2"][1] + dy * 0.6)
    return p


def tail(ax=0.0, ay=0.0):
    """The chosen T2 tail with its tip (and the control point before it) moved by (ax, ay)."""
    p0, p1, p2, p3 = TAILS["T2"]
    return (p0, p1, (p2[0] + ax * 0.5, p2[1] + ay * 0.5), (p3[0] + ax, p3[1] + ay))


SWING_ROOM = 20   # extra blank columns on each side of the cropped box, for the swing of a hanging body
PAD = 16   # blank columns added on both sides of every frame, so a leaning body is never clipped


def shear(arr, pivot, k):
    """Lean the rows below `pivot` sideways by k pixels per row (a hanging body swinging from its hand)."""
    out = np.zeros_like(arr)
    for y in range(arr.shape[0]):
        dx = int(round(k * (y - pivot))) if y > pivot else 0
        if dx == 0:
            out[y] = arr[y]
        elif dx > 0:
            out[y, dx:] = arr[y, :-dx]
        else:
            out[y, :dx] = arr[y, -dx:]
    return out


def frame(head_dy=0, head_dx=0, gdy=0, gdx=0, state="open", mouth="smile", lean=0.0, pivot=0, **body):
    cv = lb.draw_body(**body)
    head = lb.draw_head(lb.HEAD_SCALE, "E1", "I4", state, mouth)
    head.px[:] = np.roll(head.px, (head_dy, head_dx), axis=(0, 1))
    cv.blit(head)
    if gdy or gdx:
        cv.px[:] = np.roll(cv.px, (gdy, gdx), axis=(0, 1))
    arr = np.pad(cv.px, ((0, 0), (PAD, PAD), (0, 0)))
    if lean:
        arr = shear(arr, pivot, lean)
    return Image.fromarray(arr, "RGBA")


def idle(eyes="open"):
    """Eyes stay open here: the game blinks at random with the eye overlays (see eye_overlays)."""
    out = []
    n = 16
    for f in range(n):
        p = 2 * math.pi * f / n
        out.append(frame(
            head_dy=[0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0][f],   # slow breath in and out
            state=eyes,
            arm_pose=arms(l=(0.0, 0.7 * math.sin(p)), r=(0.0, 0.7 * math.sin(p + 1.0))),
            tail_pts=tail(1.6 * math.cos(p), 3.0 * math.sin(p)),
        ))
    return out


def walk():
    out = []
    n = 8
    for f in range(n):
        p = 2 * math.pi * f / n
        s = math.sin(p)
        out.append(frame(
            head_dx=int(round(1.2 * s)), head_dy=1 if abs(s) > 0.7 else 0,
            gdy=-1 if abs(s) < 0.4 else 0,                                   # up on the passing frames
            arm_pose=arms(l=(0.8 * s, -1.6 * s), r=(0.8 * s, 1.6 * s)),
            tail_pts=tail(2.5 * math.cos(2 * p), 4.0 * math.sin(2 * p)),
            lift_l=int(round(3 * max(0.0, s))), lift_r=int(round(3 * max(0.0, -s))),
        ))
    return out


WALK_HANDS = {False: [], True: []}      # per frame, canvas pixels (filled by walk_side)


def walk_side(eyes=False, pouch=False):
    """Side-view walk (she faces left; the game mirrors it for walking right). The pouch sits on her right hip, so only the
    version that is mirrored to face right (walkp_side) draws it; facing left shows her left side."""
    out = []
    ls.POUCH = pouch
    ls.use_variant("U6")     # the chosen side base: H2 proportions with the user's head, horns and chest
    for f in range(ls.WALK_FRAMES):
        frame_px = ls.draw_side({"f": f / ls.WALK_FRAMES}, eyes).px.copy()
        if not eyes:
            _, _, wr, b = ls.JOINTS["near"]                      # the near (visible) hand's tip: the game holds what she carries there
            WALK_HANDS[pouch].append((wr[0] - 8.0 * math.sin(b), wr[1] + 8.0 * math.cos(b)))
        masks = {k: v.copy() for k, v in ls.LAST.items() if isinstance(v, np.ndarray)}     # (LAST also carries notes that are not masks)
        frame_px = sl.light_pass(frame_px, masks, **sl.VARIANTS["L1 front-like"])     # the chosen soft lighting (front-view detail level)
        arr = np.pad(frame_px, ((0, 0), (PAD, PAD), (0, 0)))
        out.append(Image.fromarray(arr, "RGBA"))
    return out


# The turn: eight poses between front and side (H27 and H47 are in-between heads, built from measurements halfway between the drawn ones). The head leads the body (head angle a step ahead of the body's), so the
# head seems to start the turn. (body angle, head, tail swing for a right turn: the tail passes behind her)
# Only drawn, approved heads are used (the front view's own head, H20, H2 and H60, held across several body poses): the body
# turns smoothly, the head changes in steps but never morphs (generated in-between heads looked wrong).
TURN_STEPS = [(4.0, "FRONT", 0.15), (10.0, "H20", 0.22), (18.0, "H20", 0.32), (27.0, "H2", 0.45), (38.0, "H2", 0.60),
              (50.0, "H60", 0.78), (63.0, "H60", 0.92), (76.0, "H60", 1.00)]
TURN_DURATIONS = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.3]     # relative frame lengths at the animation's fps: even, settling at the end
TURN_LEAN = [0.0, 0.4, 0.9, 1.5, 2.1, 2.6, 2.9, 2.6]         # how far (px) the head is pushed ahead of the hips: she leans into the move
LEAN_PIVOT = 98                                                # the hips
LEAN_NECK = 58                                                 # rows above this (the head) move as one rigid piece


def lean_up(arr, pivot, px_at_head, head_row=30):
    """Lean the body above `pivot` sideways (px_at_head at the head; + = to the right): the torso is sheared, more the higher
    the row; the head and horns (rows above LEAN_NECK) are moved as one piece, not sheared, so their shape stays as drawn."""
    out = np.zeros_like(arr)
    k = px_at_head / float(pivot - head_row)
    for y in range(arr.shape[0]):
        dx = int(round(k * (pivot - max(y, LEAN_NECK)))) if y < pivot else 0
        if dx == 0:
            out[y] = arr[y]
        elif dx > 0:
            out[y, dx:] = arr[y, :-dx]
        else:
            out[y, :dx] = arr[y, -dx:]
    return out


def turn():
    """turn_l: she looks to the viewer's left (her left side is near, no pouch). turn_r: looks right (her right side is near,
    with the pouch, tail swinging out behind); drawn mirrored, not flipped by the game. Played backwards when she stops.
    The body leans into the direction of travel more and more as she turns."""
    import lily_tq as tq
    left, right = [], []
    for (body_deg, head, tail), lean in zip(TURN_STEPS, TURN_LEAN):
        tq.TURN = body_deg
        l = np.pad(tq.lit(head), ((0, 0), (PAD, PAD), (0, 0)))
        r = np.pad(tq.lit(head, pouch=True, tail_scale=tail), ((0, 0), (PAD, PAD), (0, 0)))[:, ::-1]
        left.append(Image.fromarray(np.ascontiguousarray(lean_up(l, LEAN_PIVOT, -lean)), "RGBA"))
        right.append(Image.fromarray(np.ascontiguousarray(lean_up(r, LEAN_PIVOT, lean)), "RGBA"))
    tq.TURN = 35.0
    return left, right


def fall(plain=False):
    """plain: the same pose with the normal face (a face overlay with its own mouth goes on that one, see lily_faces)."""
    out = []
    n = 4
    for f in range(n):
        wob = [0.0, 1.0, 0.0, -1.0][f]
        up = {
            "L": dict(c1=(20.5, 49.0), c2=(15.0, 43.0), wrist=(12.0 + wob, 36.0 - wob), curl=0.6),
            "R": dict(c1=(20.5, 49.0), c2=(15.0, 43.0), wrist=(12.0 - wob, 36.0 + wob), curl=0.6),
        }
        out.append(frame(
            head_dy=-1, state="open" if plain else "wide", mouth="smile" if plain else "open",
            arm_pose=up,
            tail_pts=((38, 82), (47, 86), (55.0 + wob, 79), (58.0 - wob, 68)),
            feet_dx=-3.5, lift_l=[2, 3, 2, 3][f], lift_r=[3, 2, 3, 2][f],
        ))
    return out


def carried():
    out = []
    n = 4
    for f in range(n):
        p = 2 * math.pi * f / n
        sw = math.sin(p)
        out.append(frame(
            head_dy=1, head_dx=int(round(sw)), state="squint", mouth="wavy",
            arm_pose=arms(l=(-1.0, 3.0), r=(1.0, 3.0)),
            tail_pts=((38, 82), (47, 92), (52.0 + 1.5 * sw, 99), (53.0 + 2.0 * sw, 106)),   # drooping, kept on the canvas
            feet_dx=-2.0, lift_l=[1, 2, 1, 0][f], lift_r=[1, 0, 1, 2][f],
        ))
    return out



# ---------------------------------------------------------------------------------------------------------------
# Being grabbed by the mouse. Two ways she hangs on, picked at random by the game:
#   grab1: both hands over her head holding the cursor (the arms pass behind the head), body hanging straight down
#   grab2: one arm stretched up beside the head, the other arm dangling, body leaning away from the hand
# In both she hangs from her hands: the lower body swings like a pendulum (a lean of the rows below the hands).
# ---------------------------------------------------------------------------------------------------------------
GRIP1 = (35.5, -1.0)    # design coords of the cursor point for grab1 (between the hands, above her head)
GRIP2 = (13.3, 23.5)    # ... and for grab2 (the gripping hand)


def overhead_pose(t):
    """t 0..1: arms from rest to both reaching up behind the head, hands meeting above it."""
    base = ARM_POSES["A1b"]
    def blend(a, b):
        return tuple(a[i] + (b[i] - a[i]) * t for i in range(2))
    out = {}
    for side, wrist_to in (("L", (32.0, 3.5)), ("R", (32.6, 2.5))):
        b = base[side]
        out[side] = dict(c1=blend(b["c1"], (24.0, 42.0)), c2=blend(b["c2"], (25.5, 22.0)), wrist=blend(b["wrist"], wrist_to),
                         curl=b["curl"] * (1 - t), hs=0.85, claw_len=2)
    return out


def one_hand_pose(t, sway=0.0):
    """t 0..1: her left arm (viewer's left) stretches up beside her head to hold the cursor; the other hangs limp."""
    base = ARM_POSES["A1b"]
    def blend(a, b):
        return tuple(a[i] + (b[i] - a[i]) * t for i in range(2))
    L = base["L"]
    # the reaching arm is a straight line from shoulder to wrist (control points a third and two thirds of the way)
    up = dict(c1=blend(L["c1"], (21.8, 40.2)), c2=blend(L["c2"], (17.7, 33.3)), wrist=blend(L["wrist"], (13.5, 26.5)), curl=L["curl"] * (1 - t))
    R = base["R"]
    down = dict(c1=blend(R["c1"], (21.5, 53.0)), c2=blend(R["c2"], (19.5 + 1.2 * sway, 64.0)), wrist=blend(R["wrist"], (19.0 + 1.5 * sway, 75.5)), curl=0.0)
    return {"L": up, "R": down}


def grab_set(variant, eyes="open", rigged=True):
    """rigged=False: the old frames (arms drawn in, the hang and swing baked in as a row shear); only used to keep the frame
    box as it was and for comparison on the review strip.
    rigged=True (what the game gets): upright frames for the hanging rig (hang_parts, HANG_RIG): no shear, and from the moment her hands
    hold on the arms are left out (the game draws them as separate parts and turns the body under them). The foot shuffle,
    the breath, the tail and the lids stay drawn."""
    pivot = int(round((GRIP1 if variant == 1 else GRIP2)[1] + lb.BODY_SHIFT))
    pose = overhead_pose if variant == 1 else one_hand_pose
    base_lean = 0.0 if variant == 1 else -0.36     # grab2 hangs at a clear angle, away from the reaching hand
    swing = 0.06 if variant == 1 else 0.07
    if rigged:
        base_lean = swing = 0.0
    hide = ("L", "R") if rigged else ()
    lb.body2.HANDS = rigged
    start = []
    steps = [(0.3, 1, 0, 0, 0, "open", 0.0), (0.65, 1, 0, 1, 1, "open", 0.0), (1.0, -1, -2, 3, 3, "open", 0.6), (1.0, 0, 0, 3, 2, "half", 1.0)]
    for t, hd, gdy, ll, lr, st, lean_t in steps:
        start.append(frame(head_dy=hd, gdy=0 if rigged and t >= 1.0 else gdy, state=st, arm_pose=pose(t), lift_l=ll, lift_r=lr, tail_pts=tail(2.0, -2.0),
                           lean=base_lean * lean_t, pivot=pivot, hide_arms=hide if t >= 1.0 else ()))
    loop = []
    n = 12
    for f in range(n):
        p = 2 * math.pi * f / n
        s = math.sin(p)
        loop.append(frame(
            head_dx=0, head_dy=[0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0][f],
            state=eyes,       # the game lowers the lids and blinks with the eye overlays
            arm_pose=pose(1.0, s) if variant == 2 else pose(1.0),
            tail_pts=tail(3.0 * math.cos(p), 3.5 * math.sin(p + 1.0)),
            # grab1 swings its legs; grab2 is a dedicated hanging pose: legs together and limp, hardly swinging
            feet_dx=-2.5 if variant == 1 else -1.0,
            lift_l=int(round(2.5 + 1.5 * s)) if variant == 1 else int(round(3.0 + 0.6 * s)),
            lift_r=int(round(2.5 - 1.5 * s)) if variant == 1 else int(round(3.0 - 0.6 * s)),
            lean=base_lean + swing * s, pivot=pivot, hide_arms=hide,
        ))
    lb.body2.HANDS = True
    return start, loop


# The hanging rig: the arms as parts of their own, drawn the way they hang at rest (so at rest nothing of them is turned),
# and where everything turns. All points in design coords (like GRIP1 / GRIP2).
#   grab1: both hands on the grip; the body turns about the middle of the shoulders, each arm turns about the grip so that
#          its root stays in its shoulder.
#   grab2: the gripping arm hangs straight down from the grip; the body turns about that arm's shoulder (`rest` = the angle
#          it hangs at, radians, feet toward under the hand); the other arm hangs limp from its shoulder, a pendulum of its own.
ARM_ROOT = (26.0, 47.0)                              # where an arm's curve starts (lily_base2.arm_parts), left side
ARM_REACH = 27.0                                     # grab2: from the grip down to the shoulder along the straight arm
GRIP_ARM = dict(c1=(26.0, 39.0), c2=(26.0, 31.0), wrist=(26.0, 23.0), curl=0.0)
LIMP_ARM = dict(c1=(24.6, 55.0), c2=(23.4, 64.0), wrist=(25.4, 72.5), curl=0.9, hs=0.88)     # loose: a little bent at the elbow, in FRONT of the body
HANG_RIG = {
    1: dict(grip=GRIP1, pivot=(lb.CX, ARM_ROOT[1]), rest=0.0, limit=(-0.30, 0.30),
            shoulders=[ARM_ROOT, (2 * lb.CX - ARM_ROOT[0], ARM_ROOT[1])]),
    2: dict(grip=(ARM_ROOT[0] - 0.2, ARM_ROOT[1] - ARM_REACH), pivot=ARM_ROOT, rest=0.31, limit=(-0.22, 0.30),
            limp=(2 * lb.CX - ARM_ROOT[0], ARM_ROOT[1]), limp_follow=0.35),      # the limp arm goes this much of the way with the body's angle
}


def hang_parts():
    """The arm parts of the hanging rig: name -> full padded frame (same pixel coords as frame())."""
    def padded(cv):
        return Image.fromarray(np.pad(cv.px, ((0, 0), (PAD, PAD), (0, 0))), "RGBA")
    over = overhead_pose(1.0)
    lb.body2.PARTS = True        # (the approved arms, when that body is on)
    parts = {"g1_l": padded(lb.draw_arm(over["L"], "L")), "g1_r": padded(lb.draw_arm(over["R"], "R")),
            "g2_grip": padded(lb.draw_arm(GRIP_ARM, "L")), "g2_limp": padded(lb.draw_arm(LIMP_ARM, "R", front=True))}
    lb.body2.PARTS = False
    return parts


# Showing off what she found: standing, both arms raised over her head (they pass behind it), the thing floating just above
# her open hands (the game draws it there: "hold" in animations.json). present_start raises the arms; present is the loop.
HOLD = (35.5, 0.0)      # design coords: the middle of the space just above her hands (the bottom edge of what floats there)


def present_pose(t):
    """t 0..1: arms from rest to raised over her head, hands a little apart, palms up."""
    base = ARM_POSES["A1b"]
    def blend(a, b):
        return tuple(a[i] + (b[i] - a[i]) * t for i in range(2))
    out = {}
    for side, wrist_to in (("L", (28.5, 5.5)), ("R", (29.1, 4.5))):
        b = base[side]
        out[side] = dict(c1=blend(b["c1"], (22.5, 42.0)), c2=blend(b["c2"], (22.5, 22.0)), wrist=blend(b["wrist"], wrist_to),
                         curl=b["curl"] * (1 - t), hs=0.85, claw_len=2)
    return out


def present_set(eyes="open"):
    start = [frame(head_dy=hd, arm_pose=present_pose(t), tail_pts=tail(1.5, -1.5)) for t, hd in ((0.3, 1), (0.7, 0), (1.0, -1))]
    loop = []
    n = 8
    for f in range(n):
        p = 2 * math.pi * f / n
        loop.append(frame(head_dy=[0, 0, 0, 0, 1, 1, 1, 0][f], state=eyes, arm_pose=present_pose(1.0),
                          tail_pts=tail(2.5 * math.cos(p), 3.0 * math.sin(p))))
    return start, loop


if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    # A seasonal outfit: `--outfit=<name> --like=<her own animations.json>` draws the same frames wearing it (see
    # lily_outfits.py), cut to the very same box as her own set so every anchor in animations.json holds for both.
    outfit = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--outfit=")), None)
    like = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--like=")), None)
    if outfit:
        import json
        import lily_outfits as lo
        lo.activate(outfit)
        like = json.load(open(like))
    g1s, g1 = grab_set(1)
    g2s, g2 = grab_set(2)
    turn_l, turn_r = turn()
    sets = {"idle": idle(), "walk": walk(), "walk_side": walk_side(), "walkp_side": walk_side(pouch=True), "fall": fall(),
            "fall_plain": fall(True), "carried": carried(), "turn_l": turn_l, "turn_r": turn_r,
            "grab1_start": g1s, "grab1": g1, "grab2_start": g2s, "grab2": g2}
    sets["present_start"], sets["present"] = present_set()
    # Ground contact: the game stands her by the bottom row of the frame, so every standing animation must end on the same
    # row. The front view's soles sit one row higher than the side view's: drop the front-facing ones to match (else she hovers).
    def lowest(ims):
        return max(int(np.nonzero(np.array(im)[..., 3].any(axis=1))[0].max()) for im in ims)

    def drop(im_or_arr, dy):
        a = np.array(im_or_arr)
        out = np.zeros_like(a)
        out[dy:] = a[:a.shape[0] - dy] if dy else a
        return out if not isinstance(im_or_arr, Image.Image) else Image.fromarray(out, "RGBA")

    # The bow: one still body without arms (the game turns separate arm and bow parts at run time, see lily_bow.py / BowRig.cs)
    sets["shootbody_side"] = [Image.fromarray(np.pad(lbow.body_frame(False), ((0, 0), (PAD, PAD), (0, 0))), "RGBA")]
    sets["shootbodyp_side"] = [Image.fromarray(np.pad(lbow.body_frame(True), ((0, 0), (PAD, PAD), (0, 0))), "RGBA")]
    # Swinging a tool (the pickaxe): still bodies without arms: upright to crouched, and four with the feet apart for weapons (see lily_swing.py / SwingRig.cs)
    for name, pouch in (("swingbody_side", False), ("swingbodyp_side", True)):
        sets[name] = [Image.fromarray(np.pad(lswing.body_frame(i, pouch), ((0, 0), (PAD, PAD), (0, 0))), "RGBA") for i in range(len(lswing.CROUCH))]
    # The silly walk of April Fools (lily_silly.py). Its clothes layers are sheets of their own (lily_items_build.SEPARATE).
    import lily_silly
    for name, pouch in (("silly_side", False), ("sillyp_side", True)):
        sets[name] = lily_silly.silly_side(pouch)
    ground_low = max(lowest(sets[n]) for n in ("walk_side", "walkp_side", "turn_l", "turn_r"))
    drops = {n: ground_low - lowest(sets[n]) for n in ("idle", "walk", "present_start", "present")}
    for n, dy in drops.items():
        sets[n] = [drop(im, dy) for im in sets[n]]
    # Dumpster diving (lily_dive.py): front-view coordinates, so it goes down to the ground row with the front view. Seen
    # from behind she is plain in every outfit so far.
    import lily_dive as ld
    for n, ims in ld.all_sets().items():
        sets[n] = [drop(Image.fromarray(np.pad(np.array(im), ((0, 0), (PAD, PAD), (0, 0))), "RGBA"), drops["idle"]) for im in ims]
    # Up the beanstalk (lily_climb.py), also from behind. Its clothes layers are sheets of their own, like the silly walk's.
    import lily_climb
    for n, ims in lily_climb.all_sets().items():
        sets[n] = [drop(im, drops["idle"]) for im in lily_climb.padded(ims)]
    # Her dance (lily_dance.py), from the front. Sheets of their own as well.
    for n, ims in lily_dance.all_sets().items():
        sets[n] = [drop(im, drops["idle"]) for im in ims]
    print("ground contact: dropped", drops)
    # Sitting on a window's top edge. The seat row is baked onto the ground row, so the game places her exactly as when
    # standing (the legs just hang below the feet line); "feet_row" in animations.json says where that line is.
    assert ss.PAD == PAD
    bake = ground_low - ss.SEAT_ROW
    hop = drop(frame(head_dy=1, arm_pose=arms(l=(0.0, -1.2), r=(0.0, -1.2)), lift_l=2, lift_r=2, tail_pts=tail(1.0, -2.0)), drops["idle"])
    hop = Image.fromarray(ss.move(np.array(hop), -5), "RGBA")
    for v in ("A", "B"):
        sets[f"sit{v}"] = ss.idle_loop(v, bake)
        sets[f"sit{v}_down"] = ss.sit_down(v, bake, sets["idle"][0], hop)
    # Napping under her blanket (lily_nap.py): lying down (played backwards to wake up) and the breathing loop. The blanket
    # hides her body, so the frames from the third on are the same in every outfit.
    centre_col = lb.CX + 0.5 + PAD
    sleepy = drop(frame(head_dy=2, state="half"), drops["idle"])
    sets["nap_down"] = nap.down_frames(ground_low, centre_col, sets["idle"][0], sleepy)
    sets["nap"] = nap.loop_frames(ground_low, centre_col)
    # Eye overlays: for every animation that blinks, each frame again with the lids half and fully closed, keeping only the
    # pixels that differ from the open-eyed frame. The game lays them over the body at random moments.
    lidded = {"idle": idle, "present": lambda e: present_set(e)[1], "walk_side": lambda e: walk_side(e), "walkp_side": lambda e: walk_side(e, True), "grab1": lambda e: grab_set(1, e)[1], "grab2": lambda e: grab_set(2, e)[1],
              "sitA": lambda e: ss.idle_loop("A", bake, e), "sitB": lambda e: ss.idle_loop("B", bake, e)}
    overlays = {}
    for name, build in lidded.items():
        for st in ("half", "closed"):
            frames_ = []
            for base, lid in zip(sets[name], build(st)):
                b, l = np.array(base), np.array(lid)
                if name in drops:
                    l = drop(l, drops[name])
                l[(b == l).all(axis=-1)] = 0
                frames_.append(Image.fromarray(l, "RGBA"))
            overlays[f"eye-{name}-{st}"] = frames_
    # The box: wide enough for every standing/sitting frame plus SWING_ROOM on each side, so a hanging body has room to swing
    # sideways (BodySprite shears it at run time). The hanging animations are centred in it (the grip anchor moves with them).
    def hmove(im, dx):
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.paste(im, (dx, 0))
        return out

    # (the silly walk has to fit in the box the rest needs: it must not make every other frame wider)
    others = [im for n, ims in sets.items() if not n.startswith(("grab", "silly", "climb", "dance")) for im in ims]
    obox = [im.getchannel("A").getbbox() for im in others]
    x0 = min(b[0] for b in obox) - 1 - SWING_ROOM
    x1 = max(b[2] for b in obox) + 1 + SWING_ROOM
    centre = (x0 + x1) / 2
    gshift = {}
    for v in (1, 2):
        names = [f"grab{v}_start", f"grab{v}"]
        gshift[v] = int(round(centre - (lb.CX + 0.5 + PAD)))      # the upright body in the middle: the game turns it about the frame's middle
        if outfit:
            gshift[v] = like["grab_shift"][v - 1]
        for n in names:
            sets[n] = [hmove(im, gshift[v]) for im in sets[n]]
        for st in ("half", "closed"):
            overlays[f"eye-grab{v}-{st}"] = [hmove(im, gshift[v]) for im in overlays[f"eye-grab{v}-{st}"]]
    print("hanging poses centred, shifted by", gshift)
    boxes = [im.getchannel("A").getbbox() for n, ims in sets.items() if not n.startswith(("silly", "climb", "dance")) for im in ims]
    # (the hanging frames have no arms any more: the old ones with the arms drawn in keep the box as tall as it was)
    tall = boxes + [im.getchannel("A").getbbox() for v in (1, 2) for part in grab_set(v, rigged=False) for im in part]
    y0 = min(b[1] for b in tall) - 1
    y1 = max(b[3] for b in tall)           # nothing below the bottom row: the feet stay on the baseline
    if outfit:
        x0, y0, x1, y1 = like["crop_box"]
        for n, ims in sets.items():
            for i, im in enumerate(ims):
                b = im.getchannel("A").getbbox()
                assert x0 <= b[0] and b[2] <= x1 and y0 <= b[1] and b[3] <= y1,                     f"{outfit}: {n}_{i:02d} {b} does not fit her own box {(x0, y0, x1, y1)}: give her own set more room"
    assert all(x0 <= b[0] and b[2] <= x1 for b in boxes), "a frame does not fit the box"
    for n in ("silly_side", "sillyp_side", "climb", "climb_down", "dance", "danceup"):
        for b in (im.getchannel("A").getbbox() for im in sets[n]):
            assert x0 <= b[0] and b[2] <= x1 and y0 <= b[1] and b[3] <= y1, f"{n} {b} does not fit the box {(x0, y0, x1, y1)}"
    sheet_frames = []
    for name, ims in sets.items():
        for i, im in enumerate(ims):
            c = im.crop((x0, y0, x1, y1))
            c.save(os.path.join(out_dir, f"{name}_{i:02d}.png"))
            sheet_frames.append(c)
    for name, ims in overlays.items():
        for i, im in enumerate(ims):
            im.crop((x0, y0, x1, y1)).save(os.path.join(out_dir, f"{name}_{i:02d}.png"))
    # The hanging rig's arms: each cut to its own box (an outfit's are cut to the same boxes as her own).
    hang_boxes = {}
    for name, im in hang_parts().items():
        hang_boxes[name] = tuple(like["hang_rig"]["boxes"][name]) if outfit else im.getchannel("A").getbbox()
        im.crop(hang_boxes[name]).save(os.path.join(out_dir, f"hangpart_{name}_00.png"))
    if "--frames-only" in sys.argv:          # the clothes layers need no face strips or preview sheet
        lbow.write_arm_parts(out_dir)        # (the bow's, claw line's and swing's arms wear clothes too)
        print(f"{len(sheet_frames)} frames")
        sys.exit(0)
    # Facial expressions: small overlay strips for the front-facing animations (see lily_faces.export_overlays).
    import lily_faces as lf
    face_builders = {"idle": idle, "present": lambda: present_set()[1], "fall": fall, "fall_plain": lambda: fall(True), "grab1": lambda: grab_set(1)[1], "grab2": lambda: grab_set(2)[1],
                     "sitA": lambda: ss.idle_loop("A", bake), "sitB": lambda: ss.idle_loop("B", bake)}

    def face_finish(name, im):
        if name in drops:
            im = drop(im, drops[name])
        if name.startswith("grab"):
            im = hmove(im, gshift[int(name[4])])
        return np.array(im.crop((x0, y0, x1, y1)))

    faces_cfg = lf.export_overlays(out_dir, face_builders, face_finish, check="--checkfaces" in sys.argv, own_mouth=("fall",))
    if outfit:      # what is worn can hide face pixels, so an outfit's face strips have their own layout
        json.dump(faces_cfg, open(os.path.join(out_dir, "faces.json"), "w"), indent=1)
    w, h = sheet_frames[0].size
    cols = 16
    rows = (len(sheet_frames) + cols - 1) // cols
    S = 2
    sheet = Image.new("RGBA", (w * cols * S, h * rows * S), (70, 72, 82, 255))
    for i, c in enumerate(sheet_frames):
        sheet.alpha_composite(c.resize((w * S, h * S), Image.NEAREST), ((i % cols) * w * S, (i // cols) * h * S))
    sheet.save(os.path.join(out_dir, "sheet_x2.png"))
    print(f"{len(sheet_frames)} frames, {w}x{h} each, crop box {(x0, y0, x1, y1)}")
    if len(sys.argv) > 2 and not sys.argv[2].startswith("--"):   # record where the cursor is held (frame pixels), so the game can put the cursor there
        import json
        path = sys.argv[2]
        cfg = json.load(open(path))
        cfg["crop_box"] = [x0, y0, x1, y1]                  # the outfit sets are cut to the same box (--like)
        cfg["grab_shift"] = [gshift[1], gshift[2]]
        for stale in ("grab_start", "grab"):
            cfg.pop(stale, None)
        cfg.setdefault("walk_side", {"fps": 12, "loop": True})["speed"] = ls.WALK_SPEED   # feet do not slide at this ground speed
        print("walk_side speed", ls.WALK_SPEED)
        cfg.setdefault("walkp_side", {"fps": 12, "loop": True})["speed"] = ls.WALK_SPEED
        for name, pouch in (("walk_side", False), ("walkp_side", True)):
            hs = WALK_HANDS[pouch][-ls.WALK_FRAMES:]          # (the eye overlays call walk_side again: only the first pass is recorded)
            cfg[name]["hands"] = [[round(x + PAD - x0, 1), round(y - y0, 1)] for x, y in hs]
        for name in ("silly_side", "sillyp_side"):
            cfg[name] = {"fps": lily_silly.FPS, "loop": True, "speed": lily_silly.SPEED}
        cfg.update(lily_climb.CONFIG)
        cfg.update(lily_dance.CONFIG)
        for t in ("turn_l", "turn_r"):
            cfg[t] = {"fps": 40, "loop": False, "durations": TURN_DURATIONS}
        # The hanging rig (HangRig.cs). Points are frame pixels unless they are a part's own ("pivot": where the part turns).
        #   grip, pivot : the pointer's place and where the body turns under the arms, with the body at rest and unturned
        #   rest        : the angle the body hangs at under the arm (radians, clockwise); rest_in: how much of it in each start frame
        #   start_from  : the first frame of <name>_start that has no arms drawn in (the rig takes over there)
        #   arms        : "grip" = straight down from the pointer; "aim" = turns about the grip so its root stays in its shoulder;
        #                 "limp" = hangs from its shoulder, a pendulum of its own, going `follow` of the way with the body's angle
        #   reach       : how far any arm can get from the body's pivot (art px), for the window's region
        def turned(v, a):
            return (math.cos(a) * v[0] - math.sin(a) * v[1], math.sin(a) * v[0] + math.cos(a) * v[1])

        def far(name, pivot):       # the part's pixel furthest from its pivot (design coords)
            a = np.array(hang_parts()[name])[..., 3] > 0
            ys, xs = np.nonzero(a)
            return float(np.hypot(xs + 0.5 - (pivot[0] + PAD), ys + 0.5 - (pivot[1] + lb.BODY_SHIFT)).max())

        hang = {"boxes": {k: list(b) for k, b in hang_boxes.items()}}
        for v in (1, 2):
            rig = HANG_RIG[v]
            fpx = lambda pt: [round(pt[0] + PAD + gshift[v] - x0, 2), round(pt[1] + lb.BODY_SHIFT - y0, 2)]
            ppx = lambda pt, name: [round(pt[0] + PAD - hang_boxes[name][0], 2), round(pt[1] + lb.BODY_SHIFT - hang_boxes[name][1], 2)]
            if v == 1:
                arms_ = [{"part": f"hangpart_{n}", "mode": "aim", "pivot": ppx(rig["grip"], n), "shoulder": fpx(sh), "front": False}
                         for n, sh in zip(("g1_l", "g1_r"), rig["shoulders"])]
                reach = max(far(n, rig["pivot"]) for n in ("g1_l", "g1_r")) + 3.0      # (the hands stay on the grip; a little more for the dangle)
            else:
                arms_ = [{"part": "hangpart_g2_grip", "mode": "grip", "pivot": ppx(rig["grip"], "g2_grip"), "front": False},
                         {"part": "hangpart_g2_limp", "mode": "limp", "pivot": ppx(rig["limp"], "g2_limp"), "shoulder": fpx(rig["limp"]),
                          "follow": rig["limp_follow"], "front": True}]
                reach = max(far("g2_grip", rig["pivot"]),
                            math.hypot(rig["limp"][0] - rig["pivot"][0], rig["limp"][1] - rig["pivot"][1]) + far("g2_limp", rig["limp"]))
            hang[f"grab{v}"] = {"grip": fpx(rig["grip"]), "pivot": fpx(rig["pivot"]), "rest": rig["rest"], "limit": list(rig["limit"]),
                                "start_from": 2, "rest_in": [0.0, 0.0, 0.6, 1.0], "reach": round(reach + 2.0, 1), "arms": arms_}
            # "anchor": where the gripping hand is when the body is upright (what the game uses before she hangs and turns)
            up = turned((rig["grip"][0] - rig["pivot"][0], rig["grip"][1] - rig["pivot"][1]), -rig["rest"])
            anchor = fpx((rig["pivot"][0] + up[0], rig["pivot"][1] + up[1]))
            anchor = [round(anchor[0], 1), round(anchor[1], 1)]
            cfg[f"grab{v}_start"] = {"fps": 12, "loop": False, "anchor": anchor}
            cfg[f"grab{v}"] = {"fps": 8, "loop": True, "anchor": anchor}
            print(f"grab{v} anchor", anchor, "reach", hang[f"grab{v}"]["reach"])
        cfg["hang_rig"] = hang
        # how she blinks in each state: lids at rest, seconds between blinks, chance of a double blink, of a slow blink,
        # and (while hanging with lowered lids) of opening her eyes wide for a moment
        cfg["idle"]["eyes"] = {"rest": "open", "min": 1.4, "max": 3.4, "double": 0.2, "slow": 0.15}
        cfg["walk_side"]["eyes"] = {"rest": "open", "min": 1.3, "max": 3.0, "double": 0.15}
        # showing off a find: where it floats above her raised hands (frame pixels: the middle of its bottom edge)
        cfg["present_start"] = {"fps": 12, "loop": False}
        cfg["present"] = {"fps": 6, "loop": True, "eyes": {"rest": "open", "min": 1.6, "max": 3.6, "double": 0.2},
                          "hold": [round(HOLD[0] + PAD - x0, 1), round(HOLD[1] + lb.BODY_SHIFT + drops["present"] - y0, 1)]}
        cfg["walkp_side"]["eyes"] = dict(cfg["walk_side"]["eyes"])
        # the walk starts on the stride frame that looks most like the last turn pose (and the walk is timed to stop on it again)
        def best_frame(pose, frames):
            m = np.array(pose)[..., 3] > 0
            best = max(range(len(frames)), key=lambda i: (m & (np.array(frames[i])[..., 3] > 0)).sum() / max(1, (m | (np.array(frames[i])[..., 3] > 0)).sum()))
            return best
        cfg["walk_side"]["turn_frame"] = best_frame(turn_l[-1], sets["walk_side"])
        cfg["walkp_side"]["turn_frame"] = best_frame(turn_r[-1].transpose(Image.FLIP_LEFT_RIGHT), sets["walkp_side"])
        cfg["silly_side"]["turn_frame"] = best_frame(turn_l[-1], sets["silly_side"])
        cfg["sillyp_side"]["turn_frame"] = best_frame(turn_r[-1].transpose(Image.FLIP_LEFT_RIGHT), sets["sillyp_side"])
        print("walk start frames", cfg["walk_side"]["turn_frame"], cfg["walkp_side"]["turn_frame"])
        for stale in [k for k in cfg if k.startswith("shoot") and not k.startswith("shootbody")]:
            cfg.pop(stale)                                  # the pre-drawn aim sets of an earlier version
        import lily_finds                   # (first: it adds colours to the shared table, and the arrows are painted with them)
        part_info = lbow.write_parts(os.path.dirname(os.path.abspath(sys.argv[1])) if False else out_dir)
        sh = lbow.shoulder()
        cfg["bow_rig"] = {
            "near_shoulder": [round(sh[0] + PAD - x0, 1), round(sh[1] - y0, 1)],
            "far_shoulder": [round(sh[0] + 0.5 + PAD - x0, 1), round(sh[1] + 0.5 - y0, 1)],
            "upper": lbow.ARM_U, "fore": lbow.ARM_F, "hand": lbow.HAND,
            "bow_half": lbow.BOW_HALF, "bulge": lbow.BOW_BULGE, "draw_len": lbow.DRAW_LEN,
            "arrows": lbow.write_arrows(out_dir),
            "pivots": part_info,
        }
        import lily_hook as lhook                  # the claw line: its parts and where they join (see lily_hook.py / BowRig.cs / HookWindow.cs)
        cfg["hook_rig"] = lhook.write_parts(out_dir)
        import lily_pouch as lpouch                # taking things out of the pouch and putting them back (see lily_pouch.py / BowRig.Pouch.cs)
        lpouch.write_parts(out_dir)
        cfg["pouch_rig"] = lpouch.rig((PAD - x0, -y0))
        lswing.write_parts(out_dir)
        import lily_finds as lfinds                # what she digs up: one picture per gem and dud
        cfg["find_hang"] = lfinds.write_finds(out_dir)      # (and the weapons she forges, with what hangs from them)
        import lily_wand_spells as lspells         # what the special wands send
        lspells.write(out_dir)
        import lily_platformer as lplat            # the platformer nods and the mystery block
        lplat.write(out_dir)
        import lily_cube as lcube                  # her cube (three of a kind in, one better thing out)
        lcube.write_cube(out_dir)
        cfg["swing_rig"] = lswing.rig(ground_low, (PAD - x0, -y0))
        import lily_wield                                   # the weapons she forges: how each is held and swung (WieldRig.cs)
        cfg["wield_rig"] = lily_wield.rig(ground_low)
        lily_wield.write_parts(out_dir)
        for name in ("swingbody_side", "swingbodyp_side"):
            cfg[name] = {"fps": 1, "loop": False}        # the game shows the frame each swing pose asks for
        cfg["feet_row"] = ground_low - y0         # the row of the cropped frame that touches the ground / a window's top edge
        for v in ("A", "B"):
            cfg[f"sit{v}_down"] = {"fps": 12, "loop": False, "durations": ss.SIT_DOWN_DURATIONS}
            cfg[f"sit{v}"] = {"fps": 6, "loop": True, "eyes": {"rest": "open", "min": 1.4, "max": 3.4, "double": 0.2, "slow": 0.2}}
        for v in (1, 2):
            cfg[f"grab{v}"]["eyes"] = {"rest": "half", "min": 0.9, "max": 2.4, "double": 0.3, "peek": 0.35}
        zc = nap.head_corner()
        cfg["nap_down"] = {"fps": 12, "loop": False, "durations": nap.DOWN_DURATIONS}
        cfg["nap"] = {"fps": nap.LOOP_FPS, "loop": True,          # "zzz": where the Zzz rise from, in frame pixels
                      "zzz": [int(round(zc[0] + centre_col - nap.CENTRE)) - x0, zc[1] + ground_low - nap.GR - y0]}
        # the plushie she takes to bed: each one's picture and where its top-left corner is on the frame (frame pixels)
        cfg["nap"]["plush"] = {k: [int(round(centre_col - nap.CENTRE)) + x - x0, ground_low - nap.GR + y - y0]
                               for k, (x, y) in napplush.write(out_dir).items()}
        cfg.update(ld.CONFIG)
        cfg["faces"] = faces_cfg
        # falling: where her raised hand is (viewer's right, the arm that hangs free on the claw line); a stolen pointer sits there
        def raised_hand(i):
            a = np.array(Image.open(os.path.join(out_dir, f"fall_{i:02d}.png")).convert("RGBA"))[..., 3] > 0
            ys, xs = np.nonzero(a[:60])
            tip = xs >= xs.max() - 6
            return [round(float(xs[tip].mean()), 1), round(float(ys[tip].mean()) + 1, 1)]
        cfg["fall"]["hands"] = [raised_hand(i) for i in range(len(sets["fall"]))]
        cfg["fall_plain"] = dict(cfg["fall"])
        json.dump(cfg, open(path, "w"), indent=2)

