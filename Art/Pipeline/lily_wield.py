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

import lily_basic
import lily_basic_magic as lbm
import lily_bow as lbow
import lily_finds as lf
import lily_instruments as lili
import lily_light_swords
import lily_light_third
import lily_keys2
import lily_lit
import lily_sets
import lily_arsenals as lar
import lily_sled
import lily_wands
import lily_side as ls
import lily_swing as lsw

GUNS = set()                                                   # (the hole gun and the junk flinger are guns now: see lily_finds.GUN_BORE)
FOAM = set(lf.GUN_BORE)                                         # the guns (foam, hole, junk): the "gun" class, aimed along the bore and fired, never swung
TWO = {"w_gunblade", "w_spirit_sword", "w_light_off", "w_light_on", "w_light_two", "w_light_two_off", "w_light_dark", "w_light_true", "w_light_true_off", "w_light_twin",
       "w_core_fire", "w_core_light", "w_core_true", "w_core_dark", "w_key_ultima",
       "w_king_sword", "w_reforged_sword", "w_wizard_sword", "w_trident", "w_stretch_pole", "w_angel_joined"} | {i for i in lily_basic.IDS if lily_basic.type_of(i) in ("spear", "longsword")} | lily_sets.TWO
SHIELDS = lbm.SHIELDS + lily_sets.SHIELDS


# Weapons that are one weapon in two states: the id the game knows -> the picture it has while asleep. The asleep picture is
# not a weapon of its own (the user's rule: on and off are the same weapon).
ASLEEP = {"w_light_on": "w_light_off", "w_light_two": "w_light_two_off", "w_light_true": "w_light_true_off", "w_hidden_blade": "w_hidden_blade_off", "w_glow_dagger": "w_glow_dagger_off", **lily_lit.OFF,
          **lily_sets.OFF}


def type_of(weapon):
    """The type of a basic weapon (sword, wand, ...), or None for a special one."""
    return lily_basic.type_of(weapon) or lbm.type_of(weapon) or lily_sets.type_of(weapon) or lily_wands.type_of(weapon)


def held(shield):
    """(picture, grip) of a shield as she carries it."""
    return (lily_sets if shield in lily_sets.HELD else lbm).held(shield)


def class_of(weapon):
    if weapon in GUNS or weapon in ASLEEP.values() or weapon in SHIELDS:      # (a shield is no weapon by itself: see SHIELD)
        return None
    if weapon in FOAM:
        return "gun"
    if weapon in lf.INSTRUMENTS:
        return "play"
    if weapon in lf.CASTERS:
        return "cast"
    return "great" if weapon in lf.GREAT else "two" if weapon in TWO else "one"


def K(frame, dx, dy, angle, seconds=0.0, ease="linear", hit=False, other="grip", name="", free_at=None, flip=False, arc=False, up=0.0, fwd=0.0, roll=0.0, stuck=False, wave=0):
    """A key pose: body still `frame` (0 upright, 1 half crouched, 2 crouched), the gripping hand (dx, dy) from the near
    shoulder of that still (dx < 0 = in front of her), the weapon's angle, how long the move to it takes. The angle is a
    number, or "slam" / "trail" (worked out per weapon: its point on the ground in front / just off the ground behind her),
    or ("slam", 6) = that plus so many degrees. other = "grip" (the far hand on the grip) or "free" (it swings free;
    free_at = where, from the far shoulder). flip = the near elbow bends the other way. arc = on the way to this key the hand
    goes round the shoulder on an arc (a swing) instead of straight to it (a thrust, a shift of stance); swing keys put the
    hand near full reach (about 23 px), or she swings with a bent elbow. Moves that leave the ground: up = how high her feet
    are (art px), fwd = how far she has travelled forward since the move began (she stays where it ends), roll = how far her
    whole body has rolled forward about its middle (degrees; 360 = once round). stuck = the weapon stands in the ground by itself where it was
    when she let go, and only her hand moves; wave = its banner blows (1 a gust, 2 a breeze; a hit with it drives the foot of the pole
    into the ground). Body stills: lily_swing.CROUCH
    (0 upright, 1 half crouched, 2 crouched, 3 planted, 4 lunge, 5 leaning back, 6 deep crouch)."""
    of, plus = (angle if isinstance(angle, tuple) else (angle, 0.0)) if not isinstance(angle, (int, float)) else (None, 0.0)
    return dict(frame=frame, at=[dx, dy], angle=None if of else float(angle), of=of, plus=float(plus), seconds=seconds, ease=ease, hit=hit,
                other=other, name=name, free_at=list(free_at) if free_at else None, flip=flip, arc=arc, up=float(up), fwd=float(fwd), roll=float(roll), stuck=stuck, wave=wave)


SLAM_AT = (6, -17, 10)         # where her hands are when a weapon's point is in the ground (body still, offset)
TRAIL_AT = (0, 8, 20)          # and where they are when it trails behind her (the arm stretched down and back, not tucked at the hip)
PLANT_AT = (-14, 15)           # crouched deep (still 6): the foot of the standard's pole is two pixels in the ground
REST_AT = (0, -3, 19)          # and when it hangs from one hand at her side

# A weapon WORN on her arm (the saw): it goes on over her hand, so there is no wrist to turn. Where it points is where her forearm points, and only the
# elbow and the shoulder move it. Its poses are written by those two: the angle it points at, and how far the elbow is bent (0 = a straight arm).
WORN_BEND = (8, 140)                                                            # what an elbow can do: it folds the forearm forward and up, never back
WORN_U, WORN_F = lsw.ARM_U, lsw.ARM_F + lsw.HAND


def worn_at(angle, bend):
    """Where the hand is, from the near shoulder, with the forearm at this angle (0 ahead, 90 up) and the elbow bent this much."""
    f, u = math.radians(angle), math.radians(angle - bend)
    return -WORN_U * math.cos(u) - WORN_F * math.cos(f), -WORN_U * math.sin(u) - WORN_F * math.sin(f)


def worn_arm(shoulder_, want, angle):
    """(elbow, upper arm's turn, forearm's turn, hand): the forearm in line with the weapon, the hand as near to `want` as an elbow allows.
    The same in src/Body/SwingRig.cs."""
    f = math.radians(angle)
    ex, ey = want[0] + WORN_F * math.cos(f) - shoulder_[0], want[1] + WORN_F * math.sin(f) - shoulder_[1]
    bend = (angle - math.degrees(math.atan2(-ey, -ex)) + 180) % 360 - 180
    lo, hi = WORN_BEND
    if not lo <= bend <= hi:
        bend = lo if abs((bend - lo + 180) % 360 - 180) <= abs((bend - hi + 180) % 360 - 180) else hi
    u = math.radians(angle - bend)
    el = (shoulder_[0] - WORN_U * math.cos(u), shoulder_[1] - WORN_U * math.sin(u))
    return el, u + math.pi / 2, f + math.pi / 2, (el[0] - WORN_F * math.cos(f), el[1] - WORN_F * math.sin(f))


def W(frame, angle, bend, seconds=0.0, ease="linear", **more):
    """A key for a worn weapon."""
    x, y = worn_at(angle, bend)
    return K(frame, round(x, 1), round(y, 1), angle, seconds, ease, **dict(dict(other="free"), **more))


# How she stands with a weapon. A weapon names two: the one she carries it in and the one she is ready in (every attack starts
# from the ready stance and goes back to it).
STANCES = {
    # carrying
    "shoulder_one": K(0, -2, -7, 160, other="free", name="over her shoulder"),  # one hand up by the shoulder, the blade lying back over it
    "shoulder": K(0, -5, 4, 156, name="on her shoulder"),                       # both hands, a great weapon resting on her shoulder
    "side_low": K(*REST_AT, "rest", other="free", name="low at her side"),      # hanging from one hand, point forward and down
    "trail": K(*TRAIL_AT, "trail", name="trailing"),                            # a long blade held low, its point behind her just off the ground
    "relaxed": K(0, -5, 18, "ease", other="free", name="relaxed"),              # a small weapon in a loose arm, tilted a little down ahead of her
    # ready (after the guards of sword fighting: the arms out from the body, never tucked in)
    "upright": K(3, -15, 4, 62, other="free", free_at=(8, 12), name="upright"), # one hand out, blade up in front of her
    "forward_one": K(3, -19, 5, 10, other="free", free_at=(10, 9), name="long guard, one hand"),   # arm out, point at the foe, the free hand back for balance
    "guard": K(3, -15, 7, 42, name="guard"),                                    # both hands out, angled up ahead
    "low_guard": K(3, -13, 12, 28, name="plow"),                                # both hands low ahead of the hip, the point up at the foe
    "fool": K(3, -11, 15, "rest", name="fool"),                                 # both hands low, the point down ahead of her: open on purpose
    "roof": K(5, 0, -19, 118, name="roof"),                                     # both hands over her head, the blade up and back: ready to cut down
    "ox": K(3, 3, -11, -4, name="ox"),                                          # hands up by her head, the blade level, pointing at the foe
    "low_one": K(3, -18, 13, 1, other="free", free_at=(10, 9), name="long guard, held low"),     # the same lower down, for a blade that burns or spreads beside her face
    "level": K(3, -19, 2, 5, other="free", free_at=(10, 9), name="level"),      # one arm out at shoulder height, a long blade level ahead, the free hand back for balance
    "aim": K(3, -18, 7, 2, name="aim"),                                         # a gun: arms out, both hands on it, the bore level at the foe
    "spear_rest": K(0, -20, 9, 92, other="free", name="stood upright"),         # carried: upright beside her, one hand
    "spear_guard": K(3, -7, 12, 9, name="spear guard"),                          # ready: both hands at her hip, the point at the foe
    "hammer_ready": K(3, -13, 9, 38, name="hammer up"),                          # ready: the head held out ahead of her
    "dagger_guard": K(1, -15, 8, 16, other="free", free_at=(-11, 6), name="knife guard"),   # half crouched, the point forward, the free hand out too
    "axe_ready": K(3, -14, -3, 74, other="free", free_at=(9, 11), name="axe up"),            # the head raised in front of her, edge forward
    "broad_axe_ready": K(3, -13, 8, 24, other="free", free_at=(10, 9), name="axe out in front"),   # a wide head, held under her chin and not before her eyes
    "pan_ready": K(3, -15, 3, 38, other="free", free_at=(10, 9), name="pan out in front"),       # low enough that the pan does not cover her face
    "mace_ready": K(3, -12, 2, 104, other="free", free_at=(10, 9), name="mace cocked"),      # the head standing over her fist, ready to drop
    "long_guard": K(3, -17, 8, 34, name="long guard"),                          # both hands well out from her hip, the point up at the foe
    "staff_rest": K(0, -18, 6, 88, other="free", name="staff stood upright"),
    "cast_ready": K(3, -17, 6, 24, other="free", free_at=(-8, 12), name="staff held out"),
    "wand_ready": K(3, -17, 2, 30, other="free", free_at=(10, 9), name="wand up"),              # ready: the tip up at the foe, the free hand back for balance
    "guitar_rest": K(0, -4, 14, 40, name="hugged to her"),                       # the guitar: the near hand strums, the far one frets
    "guitar_ready": K(3, -5, 13, 28, name="ready to play"),
    "great_guard": K(3, -14, 4, 56, name="point to the sky"),
    "great_level": K(3, -19, 8, 14, name="held out ahead"),                      # ready: both arms long, for a guard that spreads as wide as a sun and is held close behind it
    "fan_rest": K(0, -14, 13, 34, other="free", name="fanning herself"),                  # an open fan: carried up before her chest
    "fan_ready": K(3, -17, 3, 40, other="free", free_at=(10, 9), name="fan spread"),      # ready: spread toward the foe, the free hand back
    "flail_ready": K(3, -16, 2, 52, other="free", free_at=(10, 9), name="beads dangling"),       # the rod up and out, so the beads hang clear of her
    # the instruments: the small ones carried level, the blown ones up at her mouth
    "play_rest": K(0, -8, 16, 0, other="free", name="in her hand"),
    "ocarina_hold": K(3, -15, -4, 0, name="at her lips"),
    "flute_hold": K(3, -18, -11, 0, name="at her lips"),
    "horn_hold": K(3, -18, -11, -8, name="to her mouth"),
    "trumpet_hold": K(3, -19, -11, 0, name="to her mouth"),
    "banjo_ready": K(3, -5, 13, 22, name="ready to play"),
    "baton_ready": K(3, -15, 6, 35, other="free", name="ready"),
    "harp_ready": K(3, -15, 9, 0, name="hand to the strings"),
    "bongo_ready": K(6, -15, 12, 0, other="free", free_at=(-14, 12), name="hands over the drums"),
    "triangle_ready": K(3, -16, 4, 0, other="free", free_at=(-20, -7), name="holds it up"),                    # both hands well out, the great blade standing up ahead of her
}

STANCES.update({
    "worn_on": W(0, -94, 8, name="goes on over her hand"),                       # (a worn weapon's own way in and out, instead of from behind her back)
    "worn_rest": W(0, -50, 22, free_at=(4, 19), name="worn, hanging"),
    "worn_ready": W(3, 8, 50, free_at=(10, 10), name="worn, forearm up"),
})


def _toggle(angle, bend, along=9.0, up=0.0):
    """Where the starter's toggle is, from her far shoulder: her other hand goes there."""
    (x, y), f = worn_at(angle, bend), math.radians(angle)
    return round(x - along * math.cos(f) + up * math.sin(f) - 0.5, 1), round(y - along * math.sin(f) - up * math.cos(f) - 0.5, 1)


# What she can do with one. Keys only; the game adds the way back to the ready stance ('recover' seconds, by class).
ATTACKS = {
    "slash": [
        K(5, 7, -15, 140, 0.16, "out", other="free", free_at=(-7, 12), name="wind up"),
        K(4, -21, -7, 24, 0.06, "in", other="free", free_at=(6, 15), name="cut", arc=True),
        K(4, -17, 14, "through", 0.05, hit=True, other="free", free_at=(9, 13), name="through", arc=True),
        K(4, -15, 16, "follow", 0.1, "out", other="free", free_at=(9, 13), name="held", arc=True),
    ],
    "backslash": [
        K(3, -8, 17, "low", 0.12, "out", other="free", free_at=(-6, 13), name="low"),
        K(4, -22, -2, 8, 0.06, "in", other="free", free_at=(5, 15), name="up", arc=True),
        K(5, -6, -21, 112, 0.06, hit=True, other="free", free_at=(8, 12), name="over", arc=True),
        K(5, -3, -22, 120, 0.1, "out", other="free", free_at=(8, 12), name="held", arc=True),
    ],
    "thrust": [
        K(5, 7, 3, 6, 0.22, "out", name="draws back"),
        K(4, -22, -1, 2, 0.05, "in", hit=True, name="THRUST"),
        K(4, -22, -1, 2, 0.14, name="held"),
    ],
    # The saw on her arm. She starts it with her other hand; the cuts come from the shoulder and the elbow.
    "saw_start": [
        W(3, 2, 84, 0.2, "out", free_at=_toggle(2, 84), name="takes the toggle"),
        W(5, 20, 76, 0.09, "in", free_at=(11, 1), name="yanks it"),
        W(3, 4, 84, 0.16, "out", free_at=_toggle(4, 84), name="once more"),
        W(5, 30, 70, 0.09, "in", hit=True, free_at=(12, -2), name="BRRRM"),
        W(5, 50, 22, 0.2, "out", free_at=(11, 7), name="up it goes"),
        W(5, 46, 22, 0.25, free_at=(11, 7), name="held"),
    ],
    "saw_chop": [
        W(5, 122, 48, 0.2, "out", free_at=(-8, 11), name="saw up"),
        W(4, 36, 30, 0.07, "in", free_at=(6, 14), name="down", arc=True),
        W(4, -34, 12, 0.06, hit=True, free_at=(10, 12), name="through", arc=True),
        W(4, -38, 12, 0.14, "out", free_at=(10, 12), name="held", arc=True),
    ],
    "saw_rip": [
        W(3, -56, 14, 0.16, "out", free_at=(-7, 12), name="low"),
        W(4, 12, 14, 0.07, "in", free_at=(6, 14), name="up", arc=True),
        W(5, 68, 14, 0.06, hit=True, free_at=(10, 11), name="ripped open", arc=True),
        W(5, 72, 14, 0.12, "out", free_at=(10, 11), name="held", arc=True),
    ],
    "saw_push": [                                                                 # leans into it and lets it work
        W(5, 4, 112, 0.22, "out", free_at=(-9, 8), name="elbow back"),
        W(4, 4, 14, 0.07, "in", hit=True, free_at=(10, 11), name="IN"),
        W(4, 7, 20, 0.07, free_at=(10, 11), name="it bites"),
        W(4, 1, 12, 0.07, hit=True, free_at=(10, 11), name="deeper"),
        W(4, 6, 18, 0.07, free_at=(10, 11), name="it bites"),
        W(4, 3, 12, 0.1, hit=True, free_at=(10, 11), name="through"),
    ],
    # The blade on the inside of her wrist: it goes where her forearm goes. A quick one-two with the fist, a punch with her whole weight behind it, and a
    # cut across and back from the elbow.
    "wrist_stab": [
        W(2, 6, 108, 0.1, "out", free_at=(-12, 5), name="elbow back"),
        W(4, 3, 10, 0.05, "in", hit=True, free_at=(6, 14), name="stab"),
        W(1, 8, 80, 0.08, free_at=(-10, 8), name="back"),
        W(4, -4, 10, 0.05, "in", hit=True, free_at=(6, 14), name="and again"),
        W(4, -4, 10, 0.09, free_at=(6, 14), name="held"),
    ],
    "wrist_lunge": [
        W(2, 2, 124, 0.24, "out", free_at=(-13, 3), name="coils"),
        W(6, 0, 8, 0.06, "in", hit=True, fwd=9, free_at=(10, 11), name="LUNGE"),
        W(6, 0, 8, 0.2, fwd=9, free_at=(10, 11), name="held"),
    ],
    "wrist_slash": [
        W(1, 104, 74, 0.12, "out", free_at=(-9, 9), name="up"),
        W(4, -34, 12, 0.06, hit=True, free_at=(8, 13), name="down", arc=True),
        W(1, -40, 24, 0.06, free_at=(8, 12), name="across", arc=True),
        W(4, 44, 16, 0.06, hit=True, free_at=(6, 14), name="back up", arc=True),
        W(4, 46, 16, 0.1, "out", free_at=(6, 14), name="held"),
    ],
    # An open war fan: its rim is the edge. A slice down, two quick flaps (the wind does half the work), and a slice up.
    "fan_slice": [
        K(5, 5, -15, 122, 0.16, "out", other="free", free_at=(-7, 12), name="fan back"),
        K(4, -21, -6, 26, 0.06, "in", other="free", free_at=(6, 15), name="slice", arc=True),
        K(4, -18, 12, -28, 0.05, hit=True, other="free", free_at=(9, 13), name="through", arc=True),
        K(4, -17, 14, -32, 0.12, "out", other="free", free_at=(9, 13), name="held", arc=True),
    ],
    "fan_gust": [
        K(5, -8, -17, 98, 0.18, "out", other="free", free_at=(8, 11), name="draws breath"),
        K(4, -22, 0, 12, 0.07, "in", hit=True, other="free", free_at=(9, 13), name="WHOOSH", arc=True),
        K(3, -14, -15, 82, 0.15, "out", other="free", free_at=(8, 11), name="again", arc=True),
        K(4, -21, 4, -4, 0.07, "in", hit=True, other="free", free_at=(9, 13), name="WHOOSH", arc=True),
        K(4, -21, 4, -8, 0.12, "out", other="free", free_at=(9, 13), name="held"),
    ],
    "fan_rise": [
        K(3, -8, 17, -44, 0.13, "out", other="free", free_at=(-6, 13), name="low"),
        K(4, -22, 0, 10, 0.06, "in", other="free", free_at=(5, 15), name="up", arc=True),
        K(5, -8, -20, 102, 0.06, hit=True, other="free", free_at=(8, 12), name="over", arc=True),
        K(5, -6, -21, 108, 0.12, "out", other="free", free_at=(8, 12), name="held", arc=True),
    ],
    # A flail: the rod leads and stops, the beads whip on past it (they do the hitting), so each cut ends in a wait for them.
    "flail_lash": [
        K(3, 3, -18, 128, 0.18, "out", other="free", free_at=(-7, 11), name="beads over her shoulder"),
        K(4, -19, -10, 62, 0.07, "in", other="free", free_at=(6, 14), name="over", arc=True),
        K(4, -22, 1, 6, 0.06, hit=True, other="free", free_at=(9, 13), name="stops dead: CRACK", arc=True),
        K(4, -21, 2, 10, 0.2, "out", other="free", free_at=(9, 13), name="the beads come round"),
    ],
    "flail_whirl": [                                                 # round and round over her head, then let fly
        K(3, -9, -18, 96, 0.14, "out", other="free", free_at=(8, 11), name="up"),
        K(3, -3, -20, 128, 0.08, other="free", free_at=(8, 11), name="round"),
        K(3, -11, -19, 74, 0.08, other="free", free_at=(8, 11), name="and round"),
        K(3, -3, -20, 128, 0.08, other="free", free_at=(8, 11), name="and round again"),
        K(4, -22, -2, 14, 0.08, "in", hit=True, other="free", free_at=(9, 13), name="FLY", arc=True),
        K(4, -21, 0, 16, 0.2, "out", other="free", free_at=(9, 13), name="the beads come round"),
    ],
    "flail_back": [
        K(3, -7, 15, -22, 0.15, "out", other="free", free_at=(-6, 13), name="low"),
        K(4, -22, 2, 8, 0.06, "in", other="free", free_at=(5, 15), name="up", arc=True),
        K(5, -16, -14, 68, 0.06, hit=True, other="free", free_at=(8, 12), name="flicks it up", arc=True),
        K(5, -15, -15, 72, 0.18, "out", other="free", free_at=(8, 12), name="the beads come over"),
    ],
    # An anvil on a chain: nobody swings that, she gets it going and hangs on. It lands a moment after her hands do.
    "anvil_drop": [
        K(3, 1, 4, 150, 0.26, "out", other="free", free_at=(-7, 11), name="drags it back"),
        K(5, 3, -19, 112, 0.24, "out", other="free", free_at=(-5, 12), name="up it goes"),
        K(4, -18, -12, 66, 0.1, "in", other="free", free_at=(6, 14), name="over", arc=True),
        K(*SLAM_AT, "slam", 0.07, other="free", free_at=(9, 12), name="down", arc=True),
        K(*SLAM_AT, "slam", 0.08, hit=True, other="free", free_at=(9, 12), name="KLONK"),
        K(*SLAM_AT, "slam", 0.42, other="free", free_at=(9, 12), name="it stays there"),
    ],
    "anvil_swing": [
        K(3, 1, 12, 176, 0.26, "out", other="free", free_at=(-6, 12), name="way back"),
        K(4, -12, 6, 104, 0.12, "in", other="free", free_at=(4, 14), name="comes round", arc=True),
        K(4, -22, -3, 34, 0.1, hit=True, other="free", free_at=(10, 12), name="flies out", arc=True),
        K(4, -22, -4, 28, 0.34, "out", other="free", free_at=(10, 12), name="it pulls her along"),
    ],
    "anvil_whirl": [
        K(3, -9, -18, 96, 0.2, "out", other="free", free_at=(8, 11), name="up"),
        K(5, -2, -20, 134, 0.15, other="free", free_at=(10, 10), name="round"),
        K(3, -12, -19, 68, 0.15, other="free", free_at=(6, 12), name="wobbles"),
        K(5, -2, -20, 134, 0.13, other="free", free_at=(10, 10), name="round again"),
        K(4, -22, -4, 24, 0.11, "in", hit=True, other="free", free_at=(9, 13), name="AWAY", arc=True),
        K(4, -21, -3, 26, 0.36, "out", other="free", free_at=(9, 13), name="whoa"),
    ],
    # The willow whip: a short handle and a long limp branch. Every move is a slow draw that lays the branch out behind her, then a snap that
    # stops short: the branch runs on by itself, and she waits for it.
    "lash_crack": [
        K(3, 1, -17, 116, 0.22, "out", other="free", free_at=(-7, 11), name="lays it out behind her"),
        K(5, 4, -17, 142, 0.12, other="free", free_at=(-7, 11), name="waits for the end"),
        K(4, -19, -13, 70, 0.07, "in", other="free", free_at=(6, 14), name="over", arc=True),
        K(4, -23, -3, 16, 0.05, hit=True, other="free", free_at=(9, 13), name="and stops: CRACK", arc=True),
        K(4, -19, -5, 34, 0.26, "out", other="free", free_at=(9, 13), name="draws it home"),
    ],
    "lash_round": [                                                  # a big slow circle over her head, then out along the ground
        K(3, -8, -19, 92, 0.16, "out", other="free", free_at=(8, 11), name="up"),
        K(3, -2, -21, 126, 0.12, other="free", free_at=(8, 11), name="round"),
        K(3, -12, -19, 66, 0.12, other="free", free_at=(8, 11), name="and round"),
        K(3, -2, -21, 130, 0.12, other="free", free_at=(8, 11), name="wider"),
        K(4, -22, 0, 12, 0.09, "in", hit=True, other="free", free_at=(9, 13), name="SWISH", arc=True),
        K(4, -20, 1, 24, 0.28, "out", other="free", free_at=(9, 13), name="the leaves come down"),
    ],
    "lash_flick": [                                                  # from below: the branch jumps up off the ground
        K(3, -8, 14, -10, 0.18, "out", other="free", free_at=(-6, 13), name="lets it lie"),
        K(4, -22, 3, 20, 0.06, "in", other="free", free_at=(5, 15), name="up", arc=True),
        K(5, -18, -12, 74, 0.05, hit=True, other="free", free_at=(8, 12), name="it jumps", arc=True),
        K(5, -16, -13, 66, 0.26, "out", other="free", free_at=(8, 12), name="and comes down"),
    ],
    # A drone on a lead: it would rather fly by itself, so she sends it off level and tugs it home.
    "drone_send": [
        K(5, 6, -4, 60, 0.2, "out", other="free", free_at=(-6, 12), name="hold it... hold it..."),
        K(4, -22, -5, 30, 0.07, "in", hit=True, other="free", free_at=(9, 13), name="GO", arc=True),
        K(4, -22, -6, 26, 0.16, other="free", free_at=(9, 13), name="it looks round"),
        K(5, -10, -10, 72, 0.12, "out", hit=True, other="free", free_at=(6, 12), name="and back", arc=True),
        K(3, -12, -8, 60, 0.18, "out", other="free", free_at=(8, 11), name="good drone"),
    ],
    # A catching fork: shoved low round somebody's middle, and kept there.
    "fork_pin": [
        K(5, 6, 9, 6, 0.24, "out", name="takes aim"),
        K(4, -15, 9, 0, 0.07, "in", hit=True, name="GOTCHA"),
        K(6, -16, 8, -4, 0.12, "out", name="leans on it"),
        K(6, -16, 8, -5, 0.3, name="stay"),
    ],
    # A club's blow: one hand, a short overhand knock that stops on the thing hit and bounces back off it.
    "bonk": [
        K(5, 6, -17, 132, 0.18, "out", other="free", free_at=(-7, 11), name="wind up"),
        K(4, -20, -9, 44, 0.05, "in", other="free", free_at=(6, 14), name="down", arc=True),
        K(4, -21, 0, -6, 0.04, hit=True, other="free", free_at=(9, 13), name="BONK", arc=True),
        K(4, -20, -5, 22, 0.08, "out", other="free", free_at=(8, 13), name="bounces off"),
    ],
    # A sideways knock from low at the far side, back across in front of her.
    "swat": [
        K(3, -6, 15, -40, 0.14, "out", other="free", free_at=(-6, 13), name="low"),
        K(4, -22, 2, -4, 0.05, "in", hit=True, other="free", free_at=(6, 14), name="SWAT", arc=True),
        K(4, -19, -8, 38, 0.1, "out", other="free", free_at=(8, 12), name="follows up", arc=True),
    ],
    # A short poke with the end, one hand.
    "jab": [
        K(5, 4, 4, 8, 0.16, "out", other="free", free_at=(-6, 12), name="draws back"),
        K(4, -21, 0, 3, 0.05, "in", hit=True, other="free", free_at=(8, 13), name="JAB"),
        K(4, -21, 0, 3, 0.1, other="free", free_at=(8, 13), name="held"),
    ],
    "chop": [
        K(5, 1, -20, 122, 0.22, "out", name="raise"),
        K(5, 1, -20, 126, 0.1, name="top"),
        K(3, -12, -17, 96, 0.04, "in", name="hands lead", arc=True),
        K(4, -21, -3, 14, 0.05, name="down", arc=True),
        K(6, -17, 10, -16, 0.04, hit=True, name="CHOP", arc=True),
        K(6, -17, 10, -19, 0.12, "out", name="held"),
    ],
    # A gun's shots (class "gun"): the kick of a shot lifts the muzzle and pulls the hands back; 'hit' marks the shot. The game turns
    # every angle of a gun's keys up or down by the pitch to the target.
    "shoot": [
        K(3, -18, 7, 2, 0.12, "out", name="sights"),
        K(3, -16, 7, 13, 0.035, "in", hit=True, name="BANG"),
        K(3, -18, 7, 2, 0.16, "out", name="settles"),
    ],
    "double": [
        K(3, -18, 7, 2, 0.1, "out", name="sights"),
        K(3, -16, 7, 12, 0.035, "in", hit=True, name="BANG"),
        K(3, -18, 7, 3, 0.09, "out", name="back down"),
        K(3, -16, 7, 12, 0.035, "in", hit=True, name="BANG again"),
        K(3, -18, 7, 2, 0.16, "out", name="settles"),
    ],
    "burst": [
        K(3, -18, 7, 2, 0.1, "out", name="sights"),
        K(3, -16, 7, 6, 0.03, "in", hit=True, name="BANG"),
        K(3, -16, 7, 9, 0.05, hit=True, name="BANG"),
        K(3, -15, 7, 14, 0.05, hit=True, name="BANG"),
        K(3, -18, 7, 2, 0.24, "out", name="settles"),
    ],
    "pump": [
        K(3, -18, 7, 2, 0.1, "out", name="sights"),
        K(3, -15, 7, 15, 0.035, "in", hit=True, name="BOOM"),
        K(3, -17, 8, 28, 0.13, "out", name="racks it"),
        K(3, -17, 8, 6, 0.08, "in", name="clack"),
        K(3, -18, 7, 2, 0.14, "out", name="settles"),
    ],
    "snipe": [
        K(3, -18, 7, 4, 0.14, "out", name="sights"),
        K(3, -18, 7, 3, 0.5, name="holds its breath"),
        K(3, -14, 8, 20, 0.04, "in", hit=True, name="CRACK"),
        K(3, -16, 7, 12, 0.14, "out", name="lets it fall"),
        K(3, -18, 7, 2, 0.24, "out", name="settles"),
    ],
    # A staff: the point goes up and is flicked at the foe; a full circle first; or a short push. The bolt leaves on the hit.
    "cast": [
        K(5, -7, -18, 100, 0.26, "out", other="free", free_at=(-9, 9), name="raises it"),
        K(5, -7, -19, 108, 0.12, other="free", free_at=(-9, 9), name="gathers"),
        K(4, -22, -1, 2, 0.07, "in", hit=True, other="free", free_at=(8, 13), name="CAST", arc=True),
        K(4, -22, -1, 2, 0.18, other="free", free_at=(8, 13), name="held"),
    ],
    "flourish": [
        K(3, -12, 12, -40, 0.18, "out", other="free", free_at=(-7, 11), name="dips"),
        K(3, -20, -6, 60, 0.12, other="free", free_at=(-8, 10), name="round", arc=True),
        K(5, -4, -21, 130, 0.12, other="free", free_at=(-9, 9), name="over", arc=True),
        K(4, -22, 0, 4, 0.08, "in", hit=True, other="free", free_at=(8, 13), name="CAST", arc=True),
        K(4, -22, 0, 4, 0.22, other="free", free_at=(8, 13), name="held"),
    ],
    # A wand is all wrist: a quick flick, a swish round and a flick, and three little ones in a row.
    "wand_flick": [
        K(3, -12, -8, 78, 0.12, "out", other="free", free_at=(9, 10), name="up"),
        K(4, -22, -2, -4, 0.06, "in", hit=True, other="free", free_at=(9, 12), name="FLICK", arc=True),
        K(4, -22, -2, -6, 0.14, other="free", free_at=(9, 12), name="held"),
    ],
    "wand_swish": [
        K(3, -15, 9, -36, 0.12, "out", other="free", free_at=(8, 11), name="dips"),
        K(3, -20, 0, 20, 0.08, other="free", free_at=(9, 10), name="round", arc=True),
        K(5, -12, -14, 96, 0.1, other="free", free_at=(10, 9), name="over", arc=True),
        K(4, -22, 0, 0, 0.07, "in", hit=True, other="free", free_at=(9, 12), name="and FLICK", arc=True),
        K(4, -22, 0, -4, 0.2, other="free", free_at=(9, 12), name="held"),
    ],
    "wand_patter": [
        K(3, -15, -4, 52, 0.1, "out", other="free", free_at=(9, 10), name="up"),
        K(4, -21, -1, 2, 0.05, "in", hit=True, other="free", free_at=(9, 11), name="zip"),
        K(3, -17, -4, 40, 0.08, other="free", free_at=(9, 10), name="up"),
        K(4, -21, 0, 0, 0.05, "in", hit=True, other="free", free_at=(9, 11), name="zip"),
        K(3, -16, -6, 48, 0.09, other="free", free_at=(9, 10), name="up"),
        K(4, -22, -2, -2, 0.05, "in", hit=True, other="free", free_at=(9, 12), name="ZIP"),
        K(4, -22, -2, -2, 0.16, other="free", free_at=(9, 12), name="held"),
    ],
    # Instruments: the note leaves on each hit.
    "tootle": [
        K(3, -15, -4, 0, 0.3, "out", name="breathes in"),
        K(1, -15, -3, 6, 0.14, "in", hit=True, name="note"),
        K(3, -15, -5, -4, 0.3, name="note"),
        K(1, -15, -3, 6, 0.3, "in", hit=True, name="note"),
        K(3, -15, -5, 0, 0.3, name="note"),
        K(1, -15, -3, 8, 0.3, "in", hit=True, name="note"),
        K(3, -15, -4, 0, 0.5, "out", name="long note"),
    ],
    "storm": [
        K(3, -15, -4, 0, 0.2, "out", name="breathes in"),
        K(3, -15, -4, 8, 0.1, hit=True, name="note"),
        K(3, -15, -4, -8, 0.1, name="note"),
        K(3, -15, -4, 8, 0.1, hit=True, name="note"),
        K(3, -15, -4, -8, 0.1, name="note"),
        K(3, -15, -4, 8, 0.1, hit=True, name="note"),
        K(3, -15, -4, 0, 0.4, "out", name="held"),
    ],
    "lullaby": [
        K(5, -18, -11, 0, 0.4, "out", name="breathes in"),
        K(3, -18, -11, 10, 0.5, hit=True, name="soft note"),
        K(5, -18, -11, -6, 0.6, name="sways"),
        K(3, -18, -11, 10, 0.5, hit=True, name="soft note"),
        K(1, -18, -10, 0, 0.7, name="nearly asleep herself"),
    ],
    "blast": [
        K(5, -18, -12, 6, 0.5, "out", name="a huge breath"),
        K(5, -18, -12, 10, 0.25, name="holds it"),
        K(4, -20, -10, -12, 0.08, "in", hit=True, name="BWOOOM"),
        K(4, -20, -10, -12, 0.9, name="still blowing"),
        K(2, -17, -8, -4, 0.3, "out", name="out of breath"),
    ],
    "doot": [
        K(3, -19, -11, 0, 0.25, "out", name="waits"),
        K(4, -20, -12, 12, 0.07, "in", hit=True, name="doot"),
        K(3, -19, -11, 0, 0.18, "out", name="between"),
        K(4, -20, -12, 12, 0.07, "in", hit=True, name="doot"),
        K(3, -19, -11, 0, 0.4, "out", name="pleased"),
    ],
    "jig": [
        K(3, -5, 9, 24, 0.14, "out", name="hand up"),
        K(1, -4, 17, 20, 0.08, "in", hit=True, up=4, name="hop"),
        K(3, -5, 9, 24, 0.1, name="down"),
        K(1, -4, 17, 30, 0.08, "in", hit=True, up=4, name="hop"),
        K(3, -5, 9, 24, 0.1, name="down"),
        K(1, -4, 17, 20, 0.08, "in", hit=True, up=6, name="bigger hop"),
        K(3, -5, 9, 24, 0.1, name="down"),
        K(1, -4, 17, 30, 0.08, "in", hit=True, up=6, name="bigger hop"),
        K(3, -5, 13, 22, 0.2, "out", name="stops dead"),
    ],
    "pick": [
        K(3, -5, 10, 22, 0.16, "out", name="hand up"),
        K(3, -4, 15, 22, 0.09, "in", hit=True, name="pluck"),
        K(3, -5, 11, 26, 0.16, name="hand up"),
        K(3, -4, 15, 24, 0.09, "in", hit=True, name="pluck"),
        K(3, -5, 11, 18, 0.16, name="hand up"),
        K(3, -4, 15, 20, 0.09, "in", hit=True, name="pluck"),
        K(3, -5, 13, 22, 0.3, "out", name="listens"),
    ],
    "serenade": [
        K(5, -5, 10, 34, 0.35, "out", name="leans back"),
        K(5, -4, 16, 34, 0.12, "in", hit=True, name="strum"),
        K(5, -5, 9, 36, 0.4, name="sings, badly"),
        K(4, -5, 16, 18, 0.12, "in", hit=True, name="strum"),
        K(4, -5, 10, 16, 0.45, name="sings worse"),
        K(3, -5, 16, 24, 0.1, "in", hit=True, name="strum"),
        K(3, -5, 13, 22, 0.4, name="so much feeling"),
    ],
    "conduct": [
        K(3, -17, -4, 60, 0.22, "out", other="free", name="up"),
        K(3, -19, 9, 10, 0.16, "in", hit=True, other="free", name="down", arc=True),
        K(3, -8, 3, 110, 0.2, "out", other="free", name="in"),
        K(3, -20, 1, 20, 0.16, "in", hit=True, other="free", name="out", arc=True),
        K(5, -10, -14, 100, 0.24, "out", other="free", name="high", arc=True),
        K(4, -20, 6, 6, 0.12, "in", hit=True, other="free", name="and GO", arc=True),
        K(4, -20, 6, 6, 0.4, other="free", name="held"),
    ],
    "pluck": [
        K(3, -15, 8, 0, 0.2, "out", name="hand to the strings"),
        K(3, -19, 5, 0, 0.3, "in", hit=True, name="slow sweep"),
        K(3, -13, 11, 0, 0.25, "out", name="back"),
        K(3, -19, 5, 0, 0.3, "in", hit=True, name="slow sweep"),
        K(3, -13, 11, 0, 0.3, "out", name="back"),
        K(3, -19, 3, 0, 0.45, "in", hit=True, name="the last one"),
        K(3, -15, 9, 0, 0.4, "out", name="lets it ring"),
    ],
    "slap": [
        K(6, -15, 8, 0, 0.14, "out", other="free", free_at=(-14, 12), name="near hand up"),
        K(6, -15, 16, 0, 0.07, "in", hit=True, other="free", free_at=(-14, 6), name="bap"),
        K(6, -15, 8, 0, 0.1, other="free", free_at=(-13, 12), name="other"),
        K(6, -15, 16, 0, 0.07, "in", hit=True, other="free", free_at=(-14, 6), name="bop"),
        K(6, -15, 9, 0, 0.09, other="free", free_at=(-14, 12), name="quick"),
        K(6, -15, 16, 0, 0.06, "in", hit=True, other="free", free_at=(-14, 6), name="bap"),
        K(6, -15, 10, 0, 0.08, other="free", free_at=(-13, 12), name="quick"),
        K(6, -15, 16, 0, 0.06, "in", hit=True, other="free", free_at=(-14, 6), name="bop"),
        K(6, -15, 5, 0, 0.3, "out", other="free", free_at=(-14, 2), name="both up"),
        K(6, -15, 16, 0, 0.06, "in", hit=True, other="free", free_at=(-14, 12), name="BAM"),
    ],
    "ting": [
        K(3, -14, 3, 10, 0.4, "out", other="free", free_at=(-20, -7), name="gets ready"),
        K(3, -12, 1, 20, 1.8, "out", other="free", free_at=(-20, -7), name="waits. and waits."),
        K(3, -17, 4, 0, 0.07, "in", hit=True, other="free", free_at=(-20, -7), name="ting"),
        K(3, -15, 3, 6, 0.9, "out", other="free", free_at=(-20, -7), name="very serious"),
    ],
    "riff": [
        K(3, -5, 9, 28, 0.14, "out", name="hand up"),
        K(1, -4, 17, 26, 0.07, "in", hit=True, name="strum"),
        K(3, -5, 9, 30, 0.12, "out", name="hand up"),
        K(1, -4, 17, 27, 0.07, "in", hit=True, name="strum"),
        K(3, -5, 9, 32, 0.12, "out", name="hand up"),
        K(1, -4, 17, 28, 0.07, "in", hit=True, name="STRUM"),
        K(1, -4, 17, 28, 0.16, name="let it ring"),
    ],
    "power_chord": [
        K(5, -2, -10, 48, 0.3, "out", name="arm high"),
        K(5, -2, -13, 52, 0.14, name="waits"),
        K(6, -6, 18, 14, 0.08, "in", hit=True, name="CHORD", arc=True),
        K(6, -6, 18, 14, 0.36, name="ringing"),
    ],
    "solo": [
        K(5, -6, 10, 52, 0.22, "out", name="leans back"),
        K(5, -5, 14, 56, 0.06, "in", hit=True, name="pick"),
        K(5, -6, 10, 60, 0.07, name="pick"),
        K(5, -5, 14, 58, 0.06, "in", hit=True, name="pick"),
        K(5, -6, 10, 66, 0.07, name="pick"),
        K(5, -5, 14, 70, 0.06, "in", hit=True, name="pick"),
        K(5, -6, 10, 66, 0.07, name="pick"),
        K(6, -5, 15, 44, 0.1, "in", hit=True, name="LAST NOTE"),
        K(6, -5, 15, 44, 0.3, name="held"),
    ],
    "prod": [
        K(5, 5, 4, 6, 0.2, "out", other="free", free_at=(-10, 8), name="draws back"),
        K(4, -22, -1, 2, 0.05, "in", hit=True, other="free", free_at=(8, 13), name="POP"),
        K(4, -22, -1, 2, 0.14, other="free", free_at=(8, 13), name="held"),
    ],
    # A great weapon: slow up, a breath at the top, the hands go first and the weight follows, into the ground, stuck, two
    # tugs to get it out.
    "heavy": [
        K(3, 2, 2, 150, 0.24, "out", name="braces"),
        K(5, 4, -18, 118, 0.46, "out", name="heaves"),
        K(5, 3, -20, 108, 0.18, "out", name="top"),
        K(5, 3, -20, 112, 0.16, name="breath"),
        K(3, -11, -17, 96, 0.06, "in", name="hands lead", arc=True),
        K(4, -21, -3, 24, 0.05, name="falls", arc=True),
        K(*SLAM_AT, "slam", 0.035, hit=True, name="SLAM", arc=True),
        K(*SLAM_AT, "slam", 0.5, name="stuck"),
        K(6, -13, 8, ("slam", 5), 0.13, "out", name="tug"),
        K(*SLAM_AT, "slam", 0.09, "in", name="no"),
        K(3, -10, 6, ("slam", 12), 0.2, "out", name="tug harder"),
    ],
    # A spear: long straight thrusts from the hip, a quick run of three, and a swing of the whole length.
    "spear_thrust": [
        K(5, 8, 9, 5, 0.2, "out", name="draws back"),
        K(4, -20, 4, 2, 0.06, "in", hit=True, name="LUNGE"),
        K(4, -20, 4, 2, 0.14, name="held"),
    ],
    "spear_flurry": [
        K(3, 3, 9, 6, 0.14, "out", name="draws back"),
        K(4, -19, 3, 8, 0.05, "in", hit=True, name="one"),
        K(3, -3, 8, 6, 0.07, name="back"),
        K(4, -20, 6, 0, 0.05, "in", hit=True, name="two"),
        K(3, -3, 9, 3, 0.07, name="back"),
        K(4, -19, 10, -9, 0.05, "in", hit=True, name="three"),
        K(4, -19, 10, -9, 0.1, name="held"),
    ],
    # The standard's own: up, its foot rammed into the ground, she hops back and cheers beside it while the banner blows, and pulls it out.
    "plant_wave": [
        K(0, -17, 5, 90, 0.3, "out", name="stands it up"),
        K(5, -13, -13, 90, 0.34, "out", name="lifts it"),
        K(5, -13, -14, 90, 0.12, name="breath"),
        K(6, *PLANT_AT, 90, 0.07, "in", hit=True, wave=1, name="PLANTED"),
        K(6, *PLANT_AT, 90, 0.4, wave=1, name="held"),
        K(0, -12, 10, 90, 0.16, "out", other="free", free_at=(-6, 14), up=5, fwd=-12, stuck=True, wave=1, name="lets go, hops back"),
        K(1, -8, 14, 90, 0.12, "in", other="free", free_at=(-4, 15), fwd=-22, stuck=True, wave=1, name="lands"),
        K(0, -13, -17, 90, 0.2, "out", other="free", free_at=(-7, -20), fwd=-22, stuck=True, wave=1, name="hurrah"),
        K(1, -13, -8, 90, 0.14, "in", other="free", free_at=(-8, -9), fwd=-22, stuck=True, wave=1, name="down"),
        K(0, -13, -17, 90, 0.16, "out", other="free", free_at=(-7, -20), up=4, fwd=-22, stuck=True, wave=2, name="hurrah!"),
        K(1, -13, -8, 90, 0.14, "in", other="free", free_at=(-8, -9), fwd=-22, stuck=True, wave=2, name="down"),
        K(0, -13, -17, 90, 0.16, "out", other="free", free_at=(-7, -20), up=4, fwd=-22, stuck=True, wave=2, name="hurrah!!"),
        K(0, -13, -17, 90, 0.12, "in", other="free", free_at=(-7, -20), fwd=-22, stuck=True, wave=2, name="lands"),
        K(0, -6, 15, 90, 0.3, "out", other="free", free_at=(3, 19), fwd=-22, stuck=True, wave=2, name="proud"),
        K(0, -6, 15, 90, 0.9, other="free", free_at=(3, 19), fwd=-22, stuck=True, wave=2, name="looks up at it"),
        K(3, -16, 11, 90, 0.24, "in", other="free", free_at=(-8, 14), fwd=-8, stuck=True, wave=2, name="steps up"),
        K(6, *PLANT_AT, 90, 0.18, "out", stuck=True, wave=2, name="takes hold"),
        K(6, *PLANT_AT, 90, 0.14, wave=2, name="pulls"),
        K(3, -14, 4, 86, 0.16, "out", name="out it comes"),
    ],
    "spear_sweep": [
        K(5, 6, -9, 145, 0.24, "out", name="winds up", arc=True),
        K(5, -3, -19, 100, 0.07, "in", name="over", arc=True),
        K(4, -21, -2, 20, 0.05, hit=True, name="SWEEP", arc=True),
        K(4, -17, 12, -14, 0.06, name="through", arc=True),
        K(4, -15, 13, -18, 0.12, "out", name="held", arc=True),
    ],
    # A great hammer, besides the overhead slam: the head dropped and swung back up through, and a short heavy knock.
    "upswing": [
        K(6, -14, 11, ("slam", 3), 0.36, "out", name="drops the head"),
        K(6, -14, 11, ("slam", 0), 0.14, name="digs in"),
        K(4, -21, -1, 20, 0.07, "in", name="drags up", arc=True),
        K(5, -10, -18, 100, 0.06, hit=True, name="UP", arc=True),
        K(5, -4, -21, 125, 0.2, "out", name="carried away", arc=True),
    ],
    "knock": [
        K(5, 2, -17, 112, 0.34, "out", name="lifts"),
        K(4, -21, -2, 16, 0.08, "in", name="drops", arc=True),
        K(4, -20, 4, -8, 0.04, hit=True, name="KNOCK", arc=True),
        K(4, -19, -2, 14, 0.18, "out", name="bounces"),
    ],
    # Leaving the ground. A leap up and forward, the blade raised at the top, and down with the cut into a deep landing.
    "jump_slash": [
        K(2, -6, 12, 40, 0.16, "out", name="crouches"),
        K(5, 2, -19, 125, 0.15, "out", up=26, fwd=7, name="leaps"),
        K(5, 2, -20, 118, 0.13, "out", up=36, fwd=14, name="top"),
        K(4, -20, -6, 30, 0.07, "in", up=22, fwd=21, name="comes down", arc=True),
        K(*SLAM_AT, "slam", 0.06, "in", hit=True, fwd=26, name="LANDS", arc=True),
        K(*SLAM_AT, "slam", 0.26, fwd=26, name="held"),
    ],
    # An upward cut that carries her off the ground.
    "rising_cut": [
        K(2, -8, 16, "coil", 0.14, "out", name="coils"),
        K(4, -21, -4, 10, 0.05, "in", up=6, fwd=4, name="cuts up", arc=True),
        K(5, -6, -21, 110, 0.07, hit=True, up=30, fwd=9, name="RISES", arc=True),
        K(5, -3, -22, 126, 0.16, "out", up=36, fwd=11, name="hangs", arc=True),
        K(1, -10, 4, 62, 0.16, "in", fwd=13, name="lands"),
        K(2, -10, 6, 58, 0.1, "out", fwd=13, name="sinks"),
    ],
    # A leap, and in the air she rolls forward once with the blade held out: it draws a full ring.
    "jump_circle": [
        K(2, -6, 12, 40, 0.14, "out", name="crouches"),
        K(5, -10, -18, 80, 0.13, "out", up=26, fwd=6, name="leaps"),
        K(3, -22, -2, 5, 0.06, up=36, fwd=11, name="blade out"),
        K(3, -22, -2, 5, 0.14, hit=True, up=40, fwd=22, roll=180, name="ROLLS"),
        K(3, -22, -2, 5, 0.14, hit=True, up=30, fwd=33, roll=360, name="round"),
        K(*SLAM_AT, ("slam", 6), 0.08, "in", fwd=40, roll=360, name="lands", arc=True),
        K(*SLAM_AT, ("slam", 6), 0.24, fwd=40, roll=360, name="held"),
    ],
    # A long blade thrust: the arm drawn far back at chest height, so the blade stays under her chin, then out.
    "long_thrust": [
        K(5, 19, 9, 2, 0.24, "out", other="free", free_at=(-9, 10), name="draws back"),
        K(4, -22, -1, 2, 0.05, "in", hit=True, other="free", free_at=(8, 13), name="THRUST"),
        K(4, -22, -1, 2, 0.16, other="free", free_at=(8, 13), name="held"),
    ],
    # A long blade from low behind her: up and over in one great arc, down in front, and through. The arm stays long all
    # the way round.
    "sweep": [
        K(5, 15, 16, ("trail", -12), 0.3, "out", name="winds back", arc=True),
        K(5, 6, -21, 150, 0.14, "in", name="up", arc=True),
        K(3, -9, -19, 96, 0.05, name="over", arc=True),
        K(4, -21, -3, 22, 0.05, name="down", arc=True),
        K(*SLAM_AT, ("slam", 8), 0.04, hit=True, name="CUT", arc=True),
        K(6, -16, 11, ("slam", 5), 0.3, "out", name="held"),
    ],
    # A dagger: short and quick. Two stabs, a small cross cut, and a long low lunge.
    "stab": [
        K(1, 2, 2, 8, 0.1, "out", other="free", free_at=(-12, 5), name="draws back"),
        K(4, -21, -1, 3, 0.04, "in", hit=True, other="free", free_at=(6, 14), name="stab"),
        K(1, -6, 1, 8, 0.07, other="free", free_at=(-10, 8), name="back"),
        K(4, -21, 3, -4, 0.04, "in", hit=True, other="free", free_at=(6, 14), name="and again"),
        K(4, -21, 3, -4, 0.08, other="free", free_at=(6, 14), name="held"),
    ],
    "flick": [
        K(1, -9, -14, 100, 0.1, "out", other="free", free_at=(-9, 9), name="up"),
        K(4, -21, 4, -30, 0.04, hit=True, other="free", free_at=(8, 13), name="down", arc=True),
        K(1, -10, 12, -50, 0.06, other="free", free_at=(8, 12), name="across", arc=True),
        K(4, -22, -5, 36, 0.04, hit=True, other="free", free_at=(6, 14), name="back up", arc=True),
        K(4, -22, -5, 36, 0.09, "out", other="free", free_at=(6, 14), name="held"),
    ],
    "lunge_stab": [
        K(2, 7, 4, 2, 0.24, "out", other="free", free_at=(-13, 3), name="coils"),
        K(6, -21, 0, 0, 0.05, "in", hit=True, fwd=9, other="free", free_at=(10, 11), name="LUNGE"),
        K(6, -21, 0, 0, 0.2, fwd=9, other="free", free_at=(10, 11), name="held"),
    ],
    # An axe: the head is heavy and leads. A big overhead hew that bites low, a flat cleave, and a hook that pulls back.
    "hew": [
        K(5, 4, -18, 130, 0.28, "out", other="free", free_at=(-9, 9), name="heaves it back"),
        K(5, 4, -19, 136, 0.1, other="free", free_at=(-9, 9), name="top"),
        K(4, -21, -5, 34, 0.07, "in", other="free", free_at=(5, 15), name="falls", arc=True),
        K(6, -18, 9, -30, 0.04, hit=True, other="free", free_at=(9, 13), name="HEW", arc=True),
        K(6, -18, 9, -30, 0.22, other="free", free_at=(9, 13), name="bites"),
        K(3, -15, 4, 4, 0.14, "out", other="free", free_at=(8, 13), name="wrenches it out"),
    ],
    "cleave": [
        K(3, 8, -4, 178, 0.22, "out", other="free", free_at=(-10, 8), name="winds back", arc=True),
        K(3, -8, -16, 96, 0.08, "in", other="free", free_at=(-4, 13), name="round", arc=True),
        K(4, -22, 0, 0, 0.05, hit=True, other="free", free_at=(8, 13), name="CLEAVE", arc=True),
        K(4, -14, 13, -46, 0.1, "out", other="free", free_at=(9, 12), name="carries on", arc=True),
    ],
    "hook": [
        K(5, -8, -18, 104, 0.16, "out", other="free", free_at=(-6, 12), name="reaches up"),
        K(4, -22, -6, 40, 0.07, "in", other="free", free_at=(6, 14), name="over it", arc=True),
        K(5, -2, 2, 56, 0.09, "in", hit=True, other="free", free_at=(-8, 11), name="YANK"),
        K(5, -2, 2, 56, 0.12, other="free", free_at=(-8, 11), name="held"),
    ],
    # A mace: all weight in the head. A wind-up far back and everything over the top into the ground, and a backhand that
    # knocks sideways and up. (Angles are blended as plain numbers: no key may go a full turn from the ready stance.)
    "smash": [
        K(3, 6, -12, 165, 0.2, "out", other="free", free_at=(-8, 11), name="swings it back"),
        K(5, 12, -1, 208, 0.14, other="free", free_at=(-10, 9), name="far back", arc=True),
        K(5, 1, -20, 112, 0.12, "in", other="free", free_at=(-8, 10), name="over the top", arc=True),
        K(4, -21, -4, 24, 0.05, "in", other="free", free_at=(6, 14), name="down", arc=True),
        K(6, -18, 9, -32, 0.04, hit=True, other="free", free_at=(9, 13), name="SMASH", arc=True),
        K(6, -18, 9, -32, 0.24, other="free", free_at=(9, 13), name="held"),
    ],
    "backhand": [
        K(3, -5, 13, -130, 0.18, "out", other="free", free_at=(-8, 11), name="across herself"),
        K(4, -22, 3, -10, 0.07, "in", hit=True, other="free", free_at=(7, 14), name="WHAM", arc=True),
        K(5, -12, -17, 92, 0.07, other="free", free_at=(9, 12), name="up and over", arc=True),
        K(5, -8, -19, 112, 0.14, "out", other="free", free_at=(9, 12), name="held", arc=True),
    ],
    # A long sword: two hands and a long reach. A cut from over her head, a rising cut back, and a thrust from beside her head.
    "long_cut": [
        K(5, 0, -20, 128, 0.24, "out", name="roof"),
        K(3, -14, -15, 82, 0.05, "in", name="hands lead", arc=True),
        K(4, -21, -3, 8, 0.05, name="through", arc=True),
        K(4, -17, 10, -34, 0.04, hit=True, name="CUT", arc=True),
        K(4, -17, 10, -36, 0.14, "out", name="held"),
    ],
    "rising_cross": [
        K(3, -6, 13, -42, 0.2, "out", name="drops the point"),
        K(4, -20, 3, -6, 0.07, "in", name="forward", arc=True),
        K(5, -12, -16, 70, 0.06, hit=True, name="UP", arc=True),
        K(5, -6, -19, 108, 0.14, "out", name="held", arc=True),
    ],
    "point_thrust": [
        K(5, 4, 5, 3, 0.26, "out", name="draws back"),
        K(4, -22, -2, 0, 0.05, "in", hit=True, name="THRUST"),
        K(4, -22, -2, 0, 0.16, name="held"),
    ],
    # A great sword besides the slam: a level sweep right across in front of her, and a heave from the ground up.
    "great_cleave": [
        K(3, 4, 0, 168, 0.4, "out", name="draws it back", arc=True),
        K(5, 2, -9, 172, 0.2, name="hangs there"),
        K(3, -8, -13, 100, 0.09, "in", name="comes round", arc=True),
        K(4, -21, -2, 6, 0.06, hit=True, name="CLEAVE", arc=True),
        K(4, -15, 11, -22, 0.08, name="keeps going", arc=True),
        K(6, -12, 11, ("slam", 8), 0.34, "out", name="drags her"),
    ],
    "great_rise": [
        K(6, -13, 10, ("slam", 4), 0.34, "out", name="point down"),
        K(2, -15, 9, ("slam", 0), 0.16, name="gets under it"),
        K(4, -21, 0, 4, 0.14, "in", name="drags up", arc=True),
        K(5, -10, -17, 94, 0.08, hit=True, name="HEAVE", arc=True),
        K(5, 0, -20, 132, 0.34, "out", name="nearly over backwards", arc=True),
    ],
    # For a sword whose guard is so wide that it hides her face when the hands go over her head: both hands stay in front of her chest and
    # the blade never stands steeper than about 66 degrees, or it hides her face itself.
    "front_chop": [
        K(3, -18, 12, 66, 0.18, "out", name="lifts it"),
        K(4, -20, 8, 34, 0.06, "in", name="cut", arc=True),
        K(4, -17, 14, "through", 0.05, hit=True, name="through", arc=True),
        K(4, -15, 16, "follow", 0.14, "out", name="held", arc=True),
    ],
    "front_rise": [
        K(3, -8, 17, "low", 0.14, "out", name="low"),
        K(4, -21, 5, 14, 0.06, "in", name="up", arc=True),
        K(5, -19, 12, 60, 0.06, hit=True, name="UP", arc=True),
        K(3, -18, 12, 66, 0.14, "out", name="held", arc=True),
    ],
    "front_thrust": [
        K(5, 5, 12, 4, 0.22, "out", name="draws back"),
        K(4, -21, 5, 2, 0.05, "in", hit=True, name="THRUST"),
        K(4, -21, 5, 2, 0.14, name="held"),
    ],
    "front_leap": [
        K(2, -6, 12, 40, 0.16, "out", name="crouches"),
        K(5, -18, 12, 58, 0.15, "out", up=26, fwd=7, name="leaps"),
        K(3, -18, 12, 66, 0.13, "out", up=36, fwd=14, name="top"),
        K(4, -20, 8, 30, 0.07, "in", up=22, fwd=21, name="comes down", arc=True),
        K(*SLAM_AT, "slam", 0.06, "in", hit=True, fwd=26, name="LANDS", arc=True),
        K(*SLAM_AT, "slam", 0.26, fwd=26, name="held"),
    ],
    "front_lift": [
        K(2, -8, 16, "coil", 0.14, "out", name="coils"),
        K(4, -21, 3, 12, 0.05, "in", up=6, fwd=4, name="cuts up", arc=True),
        K(5, -19, 12, 60, 0.07, hit=True, up=30, fwd=9, name="RISES", arc=True),
        K(3, -18, 12, 66, 0.16, "out", up=36, fwd=11, name="hangs", arc=True),
        K(1, -17, 12, 58, 0.16, "in", fwd=13, name="lands"),
        K(2, -12, 12, 46, 0.1, "out", fwd=13, name="sinks"),
    ],
    "front_circle": [
        K(2, -6, 12, 40, 0.14, "out", name="crouches"),
        K(5, -17, 12, 48, 0.13, "out", up=26, fwd=6, name="leaps"),
        K(3, -22, 3, 5, 0.06, up=36, fwd=11, name="blade out"),
        K(3, -22, 3, 5, 0.14, hit=True, up=40, fwd=22, roll=180, name="ROLLS"),
        K(3, -22, 3, 5, 0.14, hit=True, up=30, fwd=33, roll=360, name="round"),
        K(*SLAM_AT, ("slam", 6), 0.08, "in", fwd=40, roll=360, name="lands", arc=True),
        K(*SLAM_AT, ("slam", 6), 0.24, fwd=40, roll=360, name="held"),
    ],
}

# The moves that leave the ground: every weapon can do them (with a long blade the game makes the leap of a rolling move
# higher, so the blade clears the ground: BodyController.Wield).
AERIAL = ["jump_slash", "rising_cut", "jump_circle"]
# the same three and the cuts on the ground for a guard as wide as that (BodyController.Wield knows them by these names too)
FRONT = ["front_chop", "front_rise", "front_thrust", "front_leap", "front_lift", "front_circle"]

# class -> the stance she carries it in, the one she is ready in, attacks, seconds back to the ready stance afterwards, and
# how hard the ground is hit (0 = not at all)
BY_CLASS = {
    "one": dict(carry="relaxed", stance="forward_one", attacks=["slash", "backslash", "thrust", "jump_slash", "rising_cut", "jump_circle"], recover=0.24, weight=0.0),
    "two": dict(carry="side_low", stance="low_guard", attacks=["chop", "thrust", "jump_slash", "rising_cut"], recover=0.32, weight=0.3),
    "great": dict(carry="shoulder_one", stance="low_guard", attacks=["heavy", "jump_slash"], recover=0.7, weight=1.0),
    "gun": dict(carry="relaxed", stance="aim", attacks=["shoot"], recover=0.2, weight=0.0),
    "cast": dict(carry="staff_rest", stance="cast_ready", attacks=["cast", "flourish", "prod"], recover=0.3, weight=0.0),
    "play": dict(carry="play_rest", stance="ocarina_hold", attacks=["tootle"], recover=0.25, weight=0.0),
}
# the basic weapons: how a type is held and used (every material of it the same); "beside" = how far behind the near hand
# the far one holds, for a long shaft
BY_TYPE = {
    "dagger": dict(stance="dagger_guard", attacks=["stab", "flick", "lunge_stab"], recover=0.16),
    "sword": dict(attacks=["slash", "backslash", "thrust"]),
    "axe": dict(carry="side_low", stance="axe_ready", attacks=["hew", "cleave", "hook"], recover=0.34, weight=0.35),
    "mace": dict(stance="mace_ready", attacks=["smash", "backhand", "bonk"], recover=0.3, weight=0.35),
    "longsword": dict(carry="side_low", stance="long_guard", attacks=["long_cut", "rising_cross", "point_thrust"], recover=0.36, beside=6.0),
    "greatsword": dict(carry="shoulder", stance="great_guard", attacks=["heavy", "great_cleave", "great_rise"], recover=0.75, beside=8.0),
    "spear": dict(carry="spear_rest", stance="spear_guard", attacks=["spear_thrust", "spear_flurry", "spear_sweep"], recover=0.3, beside=9.0),
    "wand": dict(carry="relaxed", stance="wand_ready", attacks=["wand_flick", "wand_swish", "wand_patter"], recover=0.2),
    "staff": dict(),                                                # (as every staff: BY_CLASS "cast")
    "hammer": dict(stance="hammer_ready", attacks=["heavy", "upswing", "knock"], beside=7.0),
    # only in the themed sets (lily_sets): an axe or pick for both hands, a great double axe, a banner on a pole
    "longaxe": dict(carry="side_low", stance="long_guard", attacks=["long_cut", "chop", "rising_cross"], recover=0.42, weight=0.45, beside=9.0),
    "greataxe": dict(carry="shoulder", stance="great_guard", attacks=["heavy", "great_cleave", "great_rise"], recover=0.75, beside=9.0),
    "standard": dict(carry="spear_rest", stance="spear_guard", attacks=["spear_sweep", "heavy", "spear_thrust", "plant_wave"], recover=0.5, weight=0.6, beside=11.0, wave="roman_standard"),
    # a one-handed war pick: the point goes in from above, or catches and pulls
    "pick": dict(carry="relaxed", stance="axe_ready", attacks=["cleave", "hook", "bonk"], recover=0.3, weight=0.2),
    # a sickle with a chain and weight, an open war fan, a catching fork
    "sickle": dict(carry="side_low", stance="axe_ready", attacks=["hook", "cleave", "backslash"], recover=0.26, weight=0.1),
    "fan": dict(carry="fan_rest", stance="fan_ready", attacks=["fan_slice", "fan_gust", "fan_rise"], recover=0.22),
    "fork": dict(carry="spear_rest", stance="spear_guard", attacks=["fork_pin", "spear_thrust", "spear_sweep"], recover=0.34, beside=9.0),
    # a flail: "flail" = what hangs from it does the hitting, not the rod
    "flail": dict(carry="relaxed", stance="flail_ready", attacks=["flail_lash", "flail_whirl", "flail_back"], recover=0.3, weight=0.1, flail=True),
}
# weapons that are held or used differently from their class
BY_WEAPON = {
    "w_foam_pistol": dict(attacks=["shoot", "double"]),
    "w_foam_burst": dict(attacks=["burst", "shoot"]),
    "w_foam_dmr": dict(attacks=["snipe", "shoot"], recover=0.3),
    "w_foam_shotgun": dict(attacks=["pump", "shoot"], recover=0.3),
    "w_crowbar": dict(attacks=["bonk", "swat", "jab", "jump_slash"], recover=0.2),          # a club, not a blade
    "w_saw_hand": dict(carry="worn_rest", stance="worn_ready", start="saw_start", attacks=["saw_chop", "saw_rip", "saw_push", "jump_slash"], recover=0.3, bare=True, worn=True),   # over her hand: no fist, and no wrist
    "w_long_katana": dict(carry="trail", stance="level", attacks=["sweep", "long_thrust", "jump_slash"], recover=0.8),
    "w_deity_sword": dict(stance="guard", attacks=["heavy", "thrust", "jump_slash"], recover=0.6),
    "w_hero_sword": dict(stance="forward_one", attacks=["slash", "backslash", "thrust", "chop", "jump_slash", "rising_cut", "jump_circle"]),
    "w_gunblade": dict(carry="shoulder_one", stance="fool", attacks=["slash", "chop", "thrust", "jump_slash", "rising_cut"]),
    "w_spirit_sword": dict(stance="forward_one", attacks=["slash", "backslash", "thrust", "jump_slash", "rising_cut", "jump_circle"]),
    "w_core_fire": dict(stance="low_one", attacks=["slash", "backslash", "thrust", "jump_slash", "rising_cut"]),
    "w_core_light": dict(stance="low_one", attacks=["slash", "backslash", "thrust", "jump_slash", "rising_cut"]),
    "w_key_cross": dict(carry="trail", stance="low_one"),                                    # (so wide a guard hides her face over the shoulder)
    **{w: dict(stance="low_one", attacks=FRONT) for w in ("w_key_gold", "w_key_dawn", "w_key_black", "w_key_ultima", "w_key_gold_d", *lily_keys2.NEW)},
    "w_bone_blade": dict(carry="trail"),                                                      # (over the shoulder the fin and the claws would hide her face)
    "w_hunter_hammer": dict(carry="trail"),
    "w_core_true": dict(stance="low_one"),
    "w_core_dark": dict(stance="low_one"),
    "w_light_dark": dict(stance="low_one"),                                                   # (its coral would brush her snout)
}


# the special weapons that are held and used like one of the basic types
for _type, _ids in (("sword", [f"w_saber_{c}" for c in ("red", "green", "blue", "yellow", "purple")]),
                    ("longsword", ["w_king_sword", "w_reforged_sword", "w_wizard_sword"]),
                    ("spear", ["w_trident", "w_stretch_pole"]), ("dagger", ["w_glow_dagger", "w_wicked_knife", "w_forest_sword"]),
                    ("greatsword", ["w_sun_sword"]), ("axe", ["w_metal_axe"]), ("hammer", ["w_thunder_hammer"])):
    for _id in _ids:
        BY_WEAPON[_id] = dict(BY_TYPE[_type])
BY_WEAPON["w_sun_sword"].update(carry="trail", stance="great_level")                           # (its rays would lie over her face)
BY_WEAPON["w_energy_sword"] = dict(stance="low_one", attacks=FRONT)                           # (its blades are as wide as a key sword's guard)
# a short rod is carried loose, not stood beside her
for _id in ("w_puppet_rod", "w_fire_rod"):
    BY_WEAPON[_id] = dict(carry="relaxed")
# the instruments ("planted": the picture stays there, by the near shoulder of the ready stance, while her hand moves on its
# own; "floor" = it stands on the ground; "held": what that hand holds meanwhile)
for _id, _style in {
    "w_ocarina": dict(stance="ocarina_hold", attacks=["tootle", "storm"]),
    "w_dream_flute": dict(stance="flute_hold", attacks=["lullaby"]),
    "w_war_horn": dict(stance="horn_hold", attacks=["blast"]),
    "w_skull_trumpet": dict(stance="trumpet_hold", attacks=["doot"]),
    "w_wind_baton": dict(stance="baton_ready", attacks=["conduct"]),
    "w_banjo": dict(carry="guitar_rest", stance="banjo_ready", attacks=["jig", "pick"], beside=-22.0),
    "w_lute": dict(carry="guitar_rest", stance="banjo_ready", attacks=["serenade", "pick"], beside=-22.0),
    "w_keytar": dict(carry="guitar_rest", stance="banjo_ready", attacks=["riff", "solo"], beside=-20.0),
    "w_harp": dict(stance="harp_ready", attacks=["pluck"], planted=(-21, 8)),
    "w_bongos": dict(stance="bongo_ready", attacks=["slap"], planted=(-17, 0), floor=True),
    "w_triangle": dict(stance="triangle_ready", attacks=["ting"], planted=(-20, -1), held="w_beater"),
}.items():
    BY_WEAPON[_id] = _style
# her guitar: not swung but played ("beside" below zero = the far hand is that far toward the head, on the neck)
BY_WEAPON["w_metal_guitar"] = dict(carry="guitar_rest", stance="guitar_ready", attacks=["riff", "power_chord", "solo"], recover=0.25, weight=0.0, beside=-22.0)
# two blades, one in each hand ("pair": the far hand has one too) or joined into one long one ("other": she picks which each time)
BY_WEAPON["w_angel_blades"] = dict(BY_TYPE["dagger"], pair=True, other="w_angel_joined")
BY_WEAPON["w_japanese_dagger"] = dict(BY_TYPE["dagger"], pair=True)               # (such prongs come in twos)
BY_WEAPON["w_dwarven_dagger"] = dict(BY_TYPE["dagger"], pair=True)
BY_WEAPON["w_dwarven_flail"] = dict(BY_TYPE["flail"], attacks=["anvil_drop", "anvil_swing", "anvil_whirl"], recover=0.55, weight=0.7)     # (no beads: an anvil)
BY_WEAPON["w_elven_flail"] = dict(BY_TYPE["flail"], attacks=["lash_crack", "lash_round", "lash_flick"], recover=0.34, weight=0.05)      # (a whip: a willow branch)
BY_WEAPON["w_scifi_flail"] = dict(BY_TYPE["flail"], attacks=["drone_send", "flail_whirl", "flail_lash"], recover=0.32, weight=0.15)       # (a drone on a cable)
BY_WEAPON["w_egyptian_sickle"] = dict(BY_TYPE["sickle"], stance="forward_one", attacks=["slash", "cleave", "backslash"])     # (so round that it would hide her face held upright)
BY_WEAPON["w_angel_joined"] = dict(BY_TYPE["spear"], attacks=["spear_sweep", "spear_flurry", "spear_thrust"])
BY_WEAPON["w_hidden_blade"] = dict(carry="worn_rest", stance="worn_ready", attacks=["wrist_stab", "wrist_lunge", "wrist_slash"], recover=0.16, bare=True, worn=True)      # strapped to her forearm, as the saw is
BY_WEAPON["w_metal_axe"]["stance"] = "broad_axe_ready"
BY_WEAPON["w_stretch_pole"]["stretch"] = 8          # the capped end (art px of its picture): it can shoot out and poke
BY_WEAPON["w_glow_dagger"]["glows"] = True          # it lights up only while the pointer is near
BY_WEAPON["w_battle_pan"] = dict(stance="pan_ready", attacks=["bonk", "swat", "backhand"], recover=0.22, weight=0.2)


# A shield goes on her far arm beside anything that leaves that hand free. Where the hand is, from the far shoulder, and how the shield is
# tilted (degrees, its top leaning back is more): carried, on guard, raised against something coming at her, and a bash (drawn back, then out).
SHIELD = {"carry": (-9, 15, 4), "guard": (-17, 9, 2), "block": (-20, -2, 10), "windup": (-6, 6, -6), "bash": (-22, 3, -4)}


def takes_shield(weapon):
    st = style_of(weapon)
    return not st.get("pair") and (st["cls"] == "one" or type_of(weapon) == "wand")


def planted_at(weapon, ground=lsw.GROUND):
    """Where a set-down instrument's grip point stays, from the near shoulder of the ready stance's body still."""
    st = style_of(weapon)
    dx, dy = st["planted"]
    if st.get("floor"):
        px, grip, _ = weapon_parts(weapon)
        low = int(np.nonzero(px[..., 3].any(axis=1))[0].max())
        dy = int(ground - lsw.shoulder(STANCES[st["stance"]]["frame"])[1] - (low + 0.5 - grip[1]))
    return dx, dy


def style_of(weapon):
    cls = class_of(weapon)
    st = dict(BY_CLASS[cls], **BY_TYPE.get(type_of(weapon), {}))
    st.update(BY_WEAPON.get(weapon, {}), cls=cls)
    if st["cls"] not in ("gun", "cast", "play") and "front_leap" not in st["attacks"]:                                                              # (a gun does not leap about with its aim)
        st["attacks"] = st["attacks"] + [a for a in AERIAL if a not in st["attacks"]]      # every other weapon can leave the ground
    return st


def weapon_parts(weapon):
    """(picture, grip point, point) of a weapon: pointing left, the grip where her fist closes, the point = its far end on
    the grip's row."""
    entry = next(e for e in lf.WEAPONS + lili.PARTS_DRAWN if e[0] == weapon)
    px, at = lf.weapon(entry)
    grip = (at[0] + 0.5, at[1] + 0.5)
    row = px[int(at[1]), :, 3]
    tip = (float(np.nonzero(row)[0].min()) if row.any() else 0.0, grip[1])
    if weapon in lf.GUN_BORE:                                         # a gun's point is its muzzle, on the bore row above the grip
        bore = lf.GUN_BORE[weapon]
        cols = np.nonzero(px[bore, :, 3])[0]
        tip = (float(cols.min()) if len(cols) else 0.0, bore + 0.5)
    return px, grip, tip


# the low ends of the cuts: (where her hands are, the angle a short blade goes down to); a longer one stops on the ground
FLOORED = {"through": ((4, -17, 14), -42.0), "follow": ((4, -15, 16), -48.0), "low": ((3, -8, 17), -52.0), "coil": ((2, -8, 16), -40.0)}


def angles_of(weapon, ground=lsw.GROUND):
    """The angles worked out per weapon: 'slam' = tipped down in front of her until its lowest pixel is on the ground row
    (hands at SLAM_AT), 'trail' = pointing back and down behind her until its lowest pixel is two rows off the ground (hands
    at TRAIL_AT), 'rest' = hanging from one hand at her side, point forward and down as far as the ground allows (REST_AT), 'ease' = the
    same but tilted down only a little (at most 22 degrees), and the low ends of the cuts (FLOORED)."""
    px, grip, _ = weapon_parts(lily_lit.OFF[weapon] if weapon in lily_lit.CORES else weapon)       # (a core blade by its metal: the flames may lick the ground)
    ys, xs = np.nonzero(px[..., 3])
    dx, dy = xs + 0.5 - grip[0], ys + 0.5 - grip[1]
    st = style_of(weapon)
    heavy = lf.keychain(weapon) if st.get("flail") and st["weight"] >= 0.5 else None      # (what hangs from it is what lands on the ground)

    def low(angle, at):
        s = lsw.shoulder(at[0])
        turned = lambda x, y: x * math.sin(math.radians(angle)) + y * math.cos(math.radians(angle))
        deep = turned(dx, dy).max()
        if heavy:
            (hx, hy), ch, top = heavy
            deep = max(deep, turned(hx + 0.5 - grip[0], hy + 0.5 - grip[1]) + ch.shape[0] - 1 - top[1])
        return deep + s[1] + at[2]

    slam = 0.0
    while slam > -75 and low(slam, SLAM_AT) < ground + 0.5:
        slam -= 0.5
    trail = 182.0
    while trail < 255 and low(trail, TRAIL_AT) < ground - 2:
        trail += 0.5
    rest = -52.0
    while rest < -4 and low(rest, REST_AT) > ground - 2:
        rest += 0.5
    floored = {}
    for name, (at, angle) in FLOORED.items():
        while angle < 0 and low(angle, at) > ground + 0.5:
            angle += 0.5
        floored[name] = angle
    return dict(slam=slam, trail=trail, rest=rest, ease=max(rest, -22.0), **floored)


def pose(weapon, k, ground=lsw.GROUND):
    """A key for this weapon in canvas pixels: 'grip' = the hand's place, and the angle filled in."""
    s = lsw.shoulder(k["frame"])
    angle = k["angle"] if k["of"] is None else angles_of(weapon, ground)[k["of"]] + k["plus"]
    return dict(k, grip=[round(s[0] + k["at"][0], 1), round(s[1] + k["at"][1], 1)], angle=round(angle, 1))


# How far she has stepped forward (art px) in each body still: the hips of the lunge are ahead of where she stood, so the
# game moves her that far and the back foot stays about where it was. (lily_swing.FEET has the feet of each still.)
STEP = [0.0, 0.0, 0.0, 1.0, 8.0, -3.0, 5.0]
FREE = (2.5, 20.0)             # the free hand, from the far shoulder: down at her side, a little behind
BESIDE = 3.0                   # the far hand on the grip: this far behind the near one, toward the pommel
# Where a weapon comes from and goes back to: behind her back, pointing down behind her (it fades in and grows from there).
SHEATH = K(0, 5, -3, 205, 0, other="free", name="behind her back")


def rig(ground=lsw.GROUND):
    """The numbers the game needs (animations.json "wield_rig"). Hand places are offsets from the near shoulder of the body
    still a key names (the shoulders are in "swing_rig"), so nothing here depends on how the frames are cropped. Per weapon:
    its class, stance, attacks, the seconds back to the stance, its weight (how hard it lands), where her fist closes
    round it (its picture's pixels), its 'slam' and 'trail' angles, and 'asleep' = the picture it has while asleep."""
    def key(k):
        more = {n: k[n] for n in ("stuck", "wave") if k[n]}                  # (only the keys that have them)
        return dict(frame=k["frame"], at=list(k["at"]), angle=k["angle"], of=k["of"], plus=k["plus"], seconds=k["seconds"], ease=k["ease"],
                    hit=k["hit"], free=k["other"] == "free", free_at=k["free_at"], flip=k["flip"], arc=k["arc"], up=k["up"], fwd=k["fwd"], roll=k["roll"], **more)

    weapons = {}
    for entry in lf.WEAPONS:
        w = entry[0]
        if class_of(w) is None or w in lf.NOT_IN_GAME:
            continue
        st = style_of(w)
        _, grip, _ = weapon_parts(w)
        _, _, tip = weapon_parts(w)
        d = {"class": st["cls"], "carry": st["carry"], "stance": st["stance"], "attacks": st["attacks"], "recover": st["recover"], "weight": st["weight"],
             "grip": [grip[0], grip[1]], "angles": angles_of(w, ground)}
        if st.get("bare"):
            d["bare"] = True
        if st.get("worn"):
            d["worn"] = True
        if st.get("start"):
            d["start"] = st["start"]                                    # it wakes by these moves (on the one that hits), not by itself
        if takes_shield(w) and not st.get("worn"):
            d["shield"] = True
        if "beside" in st:
            d["beside"] = st["beside"]
        for extra in ("pair", "other", "stretch", "glows", "flail"):
            if st.get(extra):
                d[extra] = st[extra]
        if w in lili.MUZZLE:
            d["muzzle"] = [lili.MUZZLE[w][0] + 0.5, lili.MUZZLE[w][1] + 0.5]     # where the notes leave it
        elif w in lf.GUN_BORE or w in lf.CASTERS:
            d["muzzle"] = [tip[0], tip[1]]                              # where a shot leaves it, in the weapon's picture
        if "planted" in st:
            d["planted"] = list(planted_at(w, ground))
        if "wave" in st:
            d["wave"] = dict(file=f"wieldpart_{st['wave']}_wave_00.png", frames=lar.WAVE_FRAMES, fps=lar.WAVE_FPS)
        if w == "w_scifi_hammer":                                       # its rockets, lit while it is swung fast
            d["burn"] = dict(file="wieldpart_scifi_hammer_burn_00.png", frames=len(lily_sets.ar7.BURNS[0]), fps=lily_sets.ar7.BURN_FPS)
        if w in lf.lily_foam.ACTS:                                      # its drum or pump, moving once with each shot
            steps, fps = lf.lily_foam.ACTS[w]
            d["act"] = dict(file=lf.lily_foam.act_file(w), frames=len(steps), fps=fps)
        if w == "w_evil_sword":                                         # it is alive: its eye looks about and blinks
            _, eye_at, eye_cell = lf.evil_eyes()
            d["eye"] = dict(file="wieldpart_evil_eye_00.png", at=list(eye_at), cell=list(eye_cell))
        if w in lily_light_swords.IDS:                                  # it folds open, its beam runs, its ring shows signs (LightBlade.cs)
            d["light"] = lily_light_swords.info(lily_light_swords.IDS[w])
        elif w == "w_light_true":
            d["light"] = lily_light_third.info()
        elif w in lily_lit.IDS:                                         # (no arts: only its light, running)
            d["light"] = lily_lit.info(w)
        if "held" in st:
            _, g2, _ = weapon_parts(st["held"])
            d["held"] = {"id": st["held"], "grip": [g2[0], g2[1]]}
        if w in ASLEEP:
            _, g2, _ = weapon_parts(ASLEEP[w])
            d["asleep"] = {"id": ASLEEP[w], "grip": [g2[0], g2[1]]}
        weapons[w] = d
    return dict(
        free=list(FREE), beside=BESIDE, steps=list(STEP), sheath=key(SHEATH), fist=dict(file="wieldpart_fist_00.png", pivot=list(fist()[1])),
        stances={n: key(k) for n, k in STANCES.items()},
        attacks={n: [key(k) for k in keys] for n, keys in ATTACKS.items()},
        shield={n: [x, y, tilt] for n, (x, y, tilt) in SHIELD.items()},
        shields={s: dict(file=f"wieldpart_{s[2:]}_00.png", grip=list(held(s)[1])) for s in SHIELDS},
        weapons=weapons)


def fist():
    """Her fist closed round a grip that runs along the row (the weapon pointing left): (picture, its middle). The game lays
    it over the grip, turned with the weapon, so the hand sits on the handle whatever the forearm's angle."""
    from lily_pixels import Canvas
    cx, cy = 20, 20
    yy, xx = np.mgrid[0:ls.H, 0:ls.W]
    cv = Canvas()
    cv.paint((xx - cx) ** 2 + (yy - cy) ** 2 <= 2.9 ** 2, "red")
    for k in (-1, 1):                                               # the gaps between her fingers, across the handle
        cv.dots([(cx + k, cy + n) for n in (-1, 0, 1)], "red", 3)
    cv.dots([(cx - 1, cy + 3), (cx + 1, cy + 3)], "claw", 0)
    ys, xs = np.nonzero(cv.px[..., 3])
    return cv.px[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy(), (cx + 0.5 - xs.min(), cy + 0.5 - ys.min())


def write_parts(out_dir):
    Image.fromarray(fist()[0], "RGBA").save(os.path.join(out_dir, "wieldpart_fist_00.png"))
    for s in SHIELDS:                                           # a shield as she carries it (its find picture is the front)
        Image.fromarray(held(s)[0], "RGBA").save(os.path.join(out_dir, f"wieldpart_{s[2:]}_00.png"))
    Image.fromarray(lar.standard_waves(), "RGBA").save(os.path.join(out_dir, "wieldpart_roman_standard_wave_00.png"))
    Image.fromarray(lily_sets.burns(), "RGBA").save(os.path.join(out_dir, "wieldpart_scifi_hammer_burn_00.png"))
    Image.fromarray(lf.evil_eyes()[0], "RGBA").save(os.path.join(out_dir, "wieldpart_evil_eye_00.png"))
    lily_light_swords.write(out_dir)
    lily_light_third.write(out_dir)
    lily_lit.write(out_dir)
    lf.lily_foam.write(out_dir)
    lily_sled.write(out_dir, SHIELDS)                           # and lying flat: her sled, and her cover from above
    for part in sorted(lili.PARTS):
        Image.fromarray(weapon_parts(part)[0], "RGBA").save(os.path.join(out_dir, f"wieldpart_{part[2:]}_00.png"))


def two_bone(shoulder_, target, flip=False):
    """lily_swing.two_bone with the choice of which way the elbow bends."""
    el, au, af = lsw.two_bone(shoulder_, target)
    if not flip:
        return el, au, af
    dx, dy = target[0] - shoulder_[0], target[1] - shoulder_[1]
    d0 = math.hypot(dx, dy) or 1.0
    ux, uy = dx / d0, dy / d0
    t = (el[0] - shoulder_[0]) * ux + (el[1] - shoulder_[1]) * uy
    foot = (shoulder_[0] + ux * t, shoulder_[1] + uy * t)
    el = (2 * foot[0] - el[0], 2 * foot[1] - el[1])                  # the elbow mirrored across the line shoulder - hand
    d = min(max(d0, 3.0), lsw.ARM_U + lsw.ARM_F + lsw.HAND - 0.3)
    wr = (shoulder_[0] + ux * d, shoulder_[1] + uy * d)
    return el, math.atan2(-(el[0] - shoulder_[0]), el[1] - shoulder_[1]), math.atan2(-(wr[0] - el[0]), wr[1] - el[1])


def render(weapon, p, pouch=False, size=(300, 200), origin=(150, 60), ground=lsw.GROUND, shield=None, gust=0.0):
    """One pose as the game shows it: the weapon sits on her hand (where the arm really ends, not where the pose asked if
    that is out of reach), the near arm over it."""
    px, grip, tip = weapon_parts(weapon)
    if p.get("wave"):                                               # its banner in the wind; gust = where in the wave (0-1)
        sheet_, k = lar.standard_waves(), int(gust * lar.WAVE_FRAMES) % lar.WAVE_FRAMES
        h, w = px.shape[:2]
        px = sheet_[(p["wave"] - 1) * h:p["wave"] * h, k * w:(k + 1) * w]
    ox, oy = origin
    out = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    body = lsw.body_frame(p["frame"], pouch)
    s = lsw.shoulder(p["frame"])
    sn, sf = (s[0] + ox, s[1] + oy), (s[0] + 0.5 + ox, s[1] + 0.5 + oy)
    a = math.radians(p["angle"])
    want = (p["grip"][0] + ox, p["grip"][1] + oy)
    el, au, af = two_bone(sn, want, p.get("flip", False))
    reach = lsw.ARM_U + lsw.ARM_F + lsw.HAND - 0.3
    d = math.hypot(want[0] - sn[0], want[1] - sn[1])
    g = want if d <= reach else (sn[0] + (want[0] - sn[0]) * reach / d, sn[1] + (want[1] - sn[1]) * reach / d)
    worn = style_of(weapon).get("worn")
    if worn:
        el, au, af, g = worn_arm(sn, want, p["angle"])
    back = lsw.rot((1.0, 0.0), a)                                    # along the grip, toward the pommel
    free = p.get("free_at") or FREE
    if shield:                                                      # (id, how it is held): her far hand is behind it
        free, p = SHIELD[shield[1]][:2], dict(p, other="free")
    if style_of(weapon).get("pair"):
        off = p["at"]
        free, p = (off[0] - 4, off[1] + 6), dict(p, other="free")
    beside = style_of(weapon).get("beside", BESIDE)
    far = (g[0] + back[0] * beside, g[1] + back[1] * beside) if p["other"] == "grip" else (sf[0] + free[0], sf[1] + free[1])
    (nu, nup), (nf, nfp) = lbow.arm_parts("red")
    (fu, fup), (ff, ffp) = lbow.arm_parts("red_far")
    fel, fau, faf = lsw.two_bone(sf, far)
    lsw.place(out, fu, fup, sf, fau)
    lsw.place(out, ff, ffp, fel, faf)
    lf.over(out, body, ox, oy)
    if shield:
        spx, sgrip = held(shield[0])
        v = (far[0] - sf[0], far[1] - sf[1])
        k = min(1.0, (lsw.ARM_U + lsw.ARM_F + lsw.HAND - 0.3) / (math.hypot(*v) or 1.0))
        lsw.place(out, spx, sgrip, (sf[0] + v[0] * k, sf[1] + v[1] * k), math.radians(SHIELD[shield[1]][2]))
    st = style_of(weapon)
    if worn:                                                        # her arm goes into it: it is drawn over the arm
        lsw.place(out, nu, nup, sn, au)
        lsw.place(out, nf, nfp, el, af)
    if st.get("pair"):                                              # (as BodyController.Wield: the far hand a little lower and behind, its blade 16 degrees lower)
        lsw.place(out, px, grip, far, a - math.radians(16))
    if "planted" in st:                                             # it stays put while her hand moves (in the ready stance's place)
        dx, dy = planted_at(weapon, ground)
        rs = lsw.shoulder(STANCES[st["stance"]]["frame"])
        lsw.place(out, px, grip, (rs[0] + dx + ox, rs[1] + dy + oy), 0.0)
        if "held" in st:
            hpx, hgrip, _ = weapon_parts(st["held"])
            lsw.place(out, hpx, hgrip, g, 0.0)
    elif p.get("stuck"):                                            # it stands where she planted it; she has moved on from there
        ps = lsw.shoulder(6)
        lsw.place(out, px, grip, (ps[0] + PLANT_AT[0] + ox + STEP[p["frame"]] - STEP[6] + p["fwd"], ps[1] + PLANT_AT[1] + oy + p["up"]), a)
    else:
        lsw.place(out, px, grip, g, a)
    hang = lf.keychain(weapon)
    if hang:                                                        # what hangs from it, at rest: straight down from where it is fastened
        at, ch, top = hang
        v = lsw.rot((at[0] + 0.5 - grip[0], at[1] + 0.5 - grip[1]), a)
        lf.over(out, ch, int(math.floor(g[0] + v[0])) - top[0], int(math.floor(g[1] + v[1])) - top[1])
    if not worn:
        lsw.place(out, nu, nup, sn, au)
        lsw.place(out, nf, nfp, el, af)
    fpic, fpiv = fist()
    if not style_of(weapon).get("bare"):
        lsw.place(out, fpic, fpiv, g, a)
    up, fwd, roll = p.get("up", 0.0), p.get("fwd", 0.0), p.get("roll", 0.0)
    if up or fwd or roll % 360:                                     # off the ground: the whole figure turned about her middle and moved
        im = Image.fromarray(out, "RGBA")
        if roll % 360:
            im = im.rotate(roll, resample=Image.NEAREST, center=(ox + ls.CX, oy + 80))
        moved = Image.new("RGBA", im.size)
        moved.paste(im, (-int(round(fwd)), -int(round(up))))
        out = np.array(moved)
    return out


def frame_for(weapon):
    """Canvas size and where the body's canvas goes in it, so that the weapon fits wherever she swings it."""
    px, grip, _ = weapon_parts(weapon)
    reach = int(max(grip[0], px.shape[1] - grip[0]) + 27)
    ox, oy = max(10, reach - 40) + 44, max(4, reach - 62) + 44        # (with room for a leap up and forward)
    return (ox + 42 + reach, oy + 132), (ox, oy)


def strip(path, weapons, ground=lsw.GROUND, zoom=2):
    """One row per weapon: its stance, then the keys of each of its attacks."""
    rows = []
    for weapon in weapons:
        st = style_of(weapon)
        poses = [pose(weapon, STANCES[st["carry"]], ground), pose(weapon, STANCES[st["stance"]], ground)]
        for name in st["attacks"]:
            keys = [pose(weapon, k, ground) for k in ATTACKS[name]]
            keys[0] = dict(keys[0], name=f"{name}: {keys[0]['name']}")
            poses += keys
        size, origin = frame_for(weapon)
        rows.append((weapon, st, poses, [render(weapon, p, size=size, origin=origin, ground=ground) for p in poses], size, origin))
    width = max(r[4][0] * len(r[2]) for r in rows) * zoom
    img = np.zeros((sum(r[4][1] + 22 for r in rows) * zoom, width, 4), dtype=np.uint8)
    img[...] = (*lf.rgb("3b4354"), 255)
    labels, y0 = [], 0
    for weapon, st, poses, cells, size, origin in rows:
        gy = y0 + (ground + 1 + origin[1]) * zoom
        img[gy:gy + 2, :size[0] * len(poses) * zoom] = (*lf.rgb("7d869a"), 255)
        for i, c in enumerate(cells):
            lf.over(img, lf.big(c, zoom), i * size[0] * zoom, y0)
            labels.append((i * size[0] * zoom + 8, y0 + size[1] * zoom + 6, f"{poses[i]['name']}  ({poses[i]['seconds']} s)"))
        labels.append((8, y0 + 6, f"{weapon}: {st['cls']}, carried {st['carry']}, ready {st['stance']}, attacks {', '.join(st['attacks'])}"))
        y0 += (size[1] + 22) * zoom
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    for x, y, text in labels:
        d.text((x, y), text, fill=(236, 226, 207, 255))
    im.save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    which = sys.argv[2:] or ["w_key_gold", "w_light_on", "w_slab_sword", "w_long_katana"]
    strip(os.path.join(out, "wield_strip.png"), which)
    print("wrote", os.path.join(out, "wield_strip.png"), which)
