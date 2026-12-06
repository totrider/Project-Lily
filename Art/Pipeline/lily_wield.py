"""Lily holding and swinging the weapons she forges, side view (she faces left; the game mirrors it). Like the pickaxe
(lily_swing.py), NOT pre-drawn poses: the armless body stills, the bow's arm parts placed by two-bone inverse kinematics, and
the weapon's own picture turned about the point her fist closes round. A weapon belongs to a class (one hand / two hands /
great) and a class is data: the pose she holds it in and the key poses of its swings (where the gripping hand is from her
shoulder, the weapon's angle: 0 = pointing ahead of her, 90 = straight up, 180 = back over her shoulder; where the other hand
is: on the grip beside the first, or hanging free).
Usage: python -I lily_wield.py <out_dir> [weapon id ...]   -> wield_strip.png (the key poses of one weapon per class)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import lily_bow as lbow
import lily_finds as lf
import lily_swing as lsw

GUNS = {"w_portal_gun", "w_gravity_gun"}                       # aimed, not swung: not in any class here
TWO = {"w_gunblade", "w_water_sword", "w_light_off", "w_light_on", "w_light_two", "w_light_dark", "w_light_true", "w_light_twin",
       "w_core_fire", "w_core_light", "w_core_true", "w_core_dark", "w_key_ultima"}


def class_of(weapon):
    if weapon in GUNS:
        return None
    return "great" if weapon in lf.GREAT else "two" if weapon in TWO else "one"


def K(frame, dx, dy, angle, seconds, ease="linear", hit=False, other="grip", name=""):
    """A key pose: body still `frame` (0 upright, 1 half crouched, 2 crouched), the gripping hand (dx, dy) from the near
    shoulder of that frame (dx < 0 = in front of her), the weapon's angle, how long the move to it takes."""
    return dict(frame=frame, at=[dx, dy], angle=angle, seconds=seconds, ease=ease, hit=hit, other=other, name=name)


# 'other': where the far hand is. "grip" = on the grip just behind the near hand; "free" = hanging at her side, a little back.
# In "great", an angle of None on a hit key = whatever puts the weapon's point on the ground (worked out per weapon).
CLASSES = {
    "one": dict(
        hold=K(0, -6, 10, 72, 0, other="free", name="held"),
        swings={
            "slash": [
                K(0, 4, -9, 138, 0.15, "out", other="free", name="wind up"),
                K(1, -15, -3, 28, 0.06, "in", other="free", name="cut"),
                K(1, -10, 10, -38, 0.05, hit=True, other="free", name="through"),
                K(0, -6, 10, 72, 0.22, "out", other="free", name="back"),
            ],
            "backslash": [
                K(1, -4, 13, -70, 0.12, "out", other="free", name="low behind"),
                K(0, -15, -2, 12, 0.06, "in", other="free", name="up"),
                K(0, -2, -12, 118, 0.06, hit=True, other="free", name="over"),
                K(0, -6, 10, 72, 0.24, "out", other="free", name="back"),
            ],
        }),
    "two": dict(
        hold=K(0, -11, 9, 48, 0, name="held"),
        swings={
            "chop": [
                K(0, 1, -13, 122, 0.2, "out", name="raise"),
                K(0, 1, -13, 125, 0.08, name="top"),
                K(1, -15, -1, 14, 0.07, "in", name="down"),
                K(2, -13, 7, -16, 0.05, hit=True, name="CHOP"),
                K(0, -11, 9, 48, 0.3, "out", name="back"),
            ],
        }),
    "great": dict(
        hold=K(0, -5, 4, 156, 0, name="on her shoulder"),
        swings={
            "heavy": [
                K(1, -3, 2, 150, 0.16, name="braces"),
                K(0, 2, -12, 112, 0.36, "out", name="heaves it up"),
                K(0, 2, -12, 116, 0.14, name="top"),
                K(1, -15, 0, 12, 0.09, "in", name="falls"),
                K(2, -12, 7, None, 0.05, hit=True, name="SLAM"),
                K(2, -12, 7, None, 0.3, name="stuck"),
                K(0, -5, 4, 156, 0.45, "out", name="back up"),
            ],
        }),
}


def weapon_parts(weapon):
    """(picture, grip point, point) of a weapon: pointing left, the grip where her fist closes, the point = its far end on
    the grip's row."""
    entry = next(e for e in lf.WEAPONS if e[0] == weapon)
    px, at = lf.weapon(entry)
    grip = (at[0] + 0.5, at[1] + 0.5)
    row = px[int(at[1]), :, 3]
    tip = (float(np.nonzero(row)[0].min()) if row.any() else 0.0, grip[1])
    return px, grip, tip


def solved(weapon, cls, ground=lsw.GROUND):
    """The class's hold and swings for this weapon, in canvas pixels: each key gets 'grip' (the hand's place) and, where the
    class leaves the angle open, the angle that puts the weapon's point on the ground."""
    px, grip, tip = weapon_parts(weapon)

    def one(k):
        s = lsw.shoulder(k["frame"])
        g = (round(s[0] + k["at"][0], 1), round(s[1] + k["at"][1], 1))
        angle = k["angle"]
        if angle is None:
            # tipped down until its lowest pixel (the blade's lower corner, not its middle) is on the ground row
            ys, xs = np.nonzero(px[..., 3])
            dx, dy = xs + 0.5 - grip[0], ys + 0.5 - grip[1]
            angle = 0.0
            while angle > -75 and (dx * math.sin(math.radians(angle)) + dy * math.cos(math.radians(angle))).max() + g[1] < ground + 0.5:
                angle -= 0.5
        return dict(k, grip=list(g), angle=round(angle, 1))

    c = CLASSES[cls]
    return dict(hold=one(c["hold"]), swings={n: [one(k) for k in keys] for n, keys in c["swings"].items()})


FREE = (2.5, 20.0)             # the free hand, from the far shoulder: down at her side, a little behind
BESIDE = 3.0                   # the far hand on the grip: this far behind the near one, toward the pommel
# Where a weapon comes from and goes back to: behind her back, pointing down behind her (it fades in and grows from there).
SHEATH = K(0, 5, -3, 205, 0, other="free", name="behind her back")


def rig(ground=lsw.GROUND):
    """The numbers the game needs (animations.json "wield_rig"). Hand places are offsets from the near shoulder of the body
    still a key names (the shoulders are in "swing_rig"), so nothing here depends on how the frames are cropped. Per weapon:
    its class, where her fist closes round it (its picture's pixels) and 'slam' = the angle that puts its lowest pixel on
    the ground in the class's open-angle keys."""
    def key(k):
        return dict(frame=k["frame"], at=list(k["at"]), angle=k["angle"], seconds=k["seconds"], ease=k["ease"], hit=k["hit"],
                    free=k["other"] == "free")

    weapons = {}
    for entry in lf.WEAPONS:
        w = entry[0]
        cls = class_of(w)
        if cls is None or w in lf.NOT_IN_GAME:
            continue
        _, grip, _ = weapon_parts(w)
        data = solved(w, cls, ground)
        slam = [k["angle"] for keys, raw in zip(data["swings"].values(), CLASSES[cls]["swings"].values())
                for k, r in zip(keys, raw) if r["angle"] is None]
        weapons[w] = {"class": cls, "grip": [grip[0], grip[1]], "slam": slam[0] if slam else 0.0}
    return dict(
        free=list(FREE), beside=BESIDE, sheath=key(SHEATH),
        classes={n: dict(hold=key(c["hold"]), swings={s: [key(k) for k in keys] for s, keys in c["swings"].items()}) for n, c in CLASSES.items()},
        weapons=weapons)


def render(weapon, pose, pouch=False, size=(300, 200), origin=(150, 60)):
    """One pose as the game will show it. Returns the picture and the weapon's point."""
    px, grip, tip = weapon_parts(weapon)
    ox, oy = origin
    out = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    body = lsw.body_frame(pose["frame"], pouch)
    s = lsw.shoulder(pose["frame"])
    sn, sf = (s[0] + ox, s[1] + oy), (s[0] + 0.5 + ox, s[1] + 0.5 + oy)
    g = (pose["grip"][0] + ox, pose["grip"][1] + oy)
    a = math.radians(pose["angle"])
    back = lsw.rot((1.0, 0.0), a)                                    # along the grip, toward the pommel
    far = (g[0] + back[0] * 3.0, g[1] + back[1] * 3.0) if pose["other"] == "grip" else (sf[0] + FREE[0], sf[1] + FREE[1])
    (nu, nup), (nf, nfp) = lbow.arm_parts("red")
    (fu, fup), (ff, ffp) = lbow.arm_parts("red_far")
    el, au, af = lsw.two_bone(sf, far)
    lsw.place(out, fu, fup, sf, au)
    lsw.place(out, ff, ffp, el, af)
    lf.over(out, body, ox, oy)
    lsw.place(out, px, grip, g, a)
    hang = lf.keychain(weapon)
    if hang:                                                        # what hangs from it, at rest: straight down from where it is fastened
        at, ch, top = hang
        v = lsw.rot((at[0] + 0.5 - grip[0], at[1] + 0.5 - grip[1]), a)
        lf.over(out, ch, int(math.floor(g[0] + v[0])) - top[0], int(math.floor(g[1] + v[1])) - top[1])
    el, au, af = lsw.two_bone(sn, g)
    lsw.place(out, nu, nup, sn, au)
    lsw.place(out, nf, nfp, el, af)
    v = lsw.rot((tip[0] - grip[0], 0.0), a)
    return out, (g[0] + v[0] - ox, g[1] + v[1] - oy)


def frame_for(weapon):
    """Canvas size and where the body's canvas goes in it, so that the weapon fits wherever she swings it."""
    px, grip, _ = weapon_parts(weapon)
    reach = int(max(grip[0], px.shape[1] - grip[0]) + 27)
    ox, oy = max(10, reach - 40), max(4, reach - 62)
    return (ox + 42 + reach, oy + 132), (ox, oy)


def strip(path, weapons, ground=lsw.GROUND, zoom=2):
    rows = []
    for weapon in weapons:
        cls = class_of(weapon)
        data = solved(weapon, cls, ground)
        poses = [data["hold"]] + [k for keys in data["swings"].values() for k in keys]
        size, origin = frame_for(weapon)
        rows.append((weapon, cls, poses, [render(weapon, p, size=size, origin=origin)[0] for p in poses], size, origin))
    width = max(r[4][0] * len(r[2]) for r in rows) * zoom
    img = np.zeros((sum(r[4][1] + 22 for r in rows) * zoom, width, 4), dtype=np.uint8)
    img[...] = (*lf.rgb("3b4354"), 255)
    labels, y0 = [], 0
    for weapon, cls, poses, cells, size, origin in rows:
        gy = y0 + (ground + 1 + origin[1]) * zoom
        img[gy:gy + 2, :size[0] * len(poses) * zoom] = (*lf.rgb("7d869a"), 255)
        for i, c in enumerate(cells):
            lf.over(img, lf.big(c, zoom), i * size[0] * zoom, y0)
            labels.append((i * size[0] * zoom + 8, y0 + size[1] * zoom + 6, f"{poses[i]['name']}  ({poses[i]['seconds']} s)"))
        labels.append((8, y0 + 6, f"{weapon}: {cls}"))
        y0 += (size[1] + 22) * zoom
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, y, text in labels:
        d.text((x, y), text, fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    which = sys.argv[2:] or ["w_key_gold", "w_light_on", "w_slab_sword"]
    strip(os.path.join(out, "wield_strip.png"), which)
    print("wrote", os.path.join(out, "wield_strip.png"), which)
