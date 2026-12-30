# Weapon sets

Status (2026-12-30): step 1 is built: the 15 basic wands, staffs and shields are in the game, with wand casting, block and bash
(quiet-tested, NOT seen on screen; names, recipes, lines and numbers are first picks). Norse and Roman: every piece is drawn
(`lily_arsenals.py`, and the last nine in `lily_arsenals2.py`), the last nine await the user's review; none is in the game. Basic weapons as they are: `basic-weapons.md`.

## Decided by the user

- Every set is complete: one of each type. "Weapons" always includes the magic ones and shields.
- Magic types are **wand** and **staff**. They also get the five basic materials.
- Shields become usable gear and must do something sensible.
- Loose cloth, feathers and charms hang and swing (`lily_finds.HANGING`), never painted stiff on the weapon.
- A great weapon's head stays about half her height, and **every grip fits inside her fist: 3 px
  plus outline where she holds it**, great weapons too (the user, twice, on the double axe).
- The dragon standard is liked.

## Types (11)

| Hands | Types |
|---|---|
| one | dagger, sword, axe, mace, wand (casts) |
| two | longsword, spear, staff (casts) |
| great | greatsword, great hammer |
| far arm | shield, together with any one-handed weapon or wand |

## Sets

Bold = drawn. Names are neutral, as for all weapons.

| Type | Norse | Roman | Japanese | Egyptian | Sci-fi (hers) | Elven | Dwarven |
|---|---|---|---|---|---|---|---|
| dagger | **broken-back knife** | **soldier's dagger** | short blade, or a three-pronged pair | flint knife with a gold grip | folding claw knife | leaf knife | square-cut pair with green glass |
| sword | **rune sword** | **legion sword** | curved sword | sickle sword | plated sword with a light seam | leaf blade, feathered guard | broad, square-ended |
| axe | **bearded axe** | **lion cleaver** | broad temple axe | crescent axe, two holes | hinged axe with a hot edge | swept wing axe | slab blade, hammer at the back |
| mace | **short hammer** | **arena club** (wears a gladiator's helmet) | iron-studded club, small | stone-headed mace | shock baton | winged-bud mace | block mace |
| longsword | **long rune sword** | **ring sword** | long-gripped blade | long sickle sword | glowing-point long sword | slender long blade | two-handed, stepped guard |
| spear | **raven spear** | **legion javelin** | sweeping glaive, or cross spear | gilded leaf spear | folding lance | long feather glaive | hooked pike |
| staff | **seeress's iron staff** | **two-snake herald's staff** | ringed monk's staff | crook or beast-headed staff | orbiting-core staff | living branch, moon stone | rune pillar with a lamp |
| wand | **carved bone wand** | **augur's curled wand** | paper-streamer wand, or a fan | ankh | laser pointer (a pointer for the pointer) | silver twig | tuning-fork chisel |
| greatsword | **dragon ship sword** | **great hook blade** | field sword | great toothed scythe-sword | vented cleaver | great wing blade | anvil-edged slab |
| great hammer | **anvil hammer** | **siege ram on a haft** | festival mallet | obelisk hammer | thruster hammer | bell-flower maul | block hammer, gold inlay |
| shield | **round shield** | **tall shield** | paper umbrella that is really iron | round-topped hide shield, scarab | light shield from a bracer | leaf shield, folded wings | square tower door |
| extra | **long axe**, **knotwork great axe** | **pick-axe**, **dragon standard** | chain sickle (swings like the charms) | - | - | - | double axe, diamond frame |

Looks: sci-fi = her own colours (red scale plates, dark metal, teal light, mustard warning marks), not the black and pink of
the reference. Elven = pale silver, leaf and feather curves. Dwarven = straight edges, squares and steps, brass inlay, dark steel.
References (private, Weapon ideas): 28-29 Norse, 30-32 Roman, 33 Japanese, 34-35 Egyptian, 36 sci-fi, 37 elven, 38-39 dwarven.

## Special wands (the user's idea: like the wizard school's)

Outside the sets, forged one by one, each with its own spell colour and effect: a knobbly elder one, a holly one with a feather
core, a vine one, a plain one mended with tape that misfires.

## What shields do (1 and 2 are built, 3 to 5 are proposals)

1. **Block the pointer.** In a spar a pointer that rushes at her bounces off (same limits as spar).
2. **Bash:** a short shove with the shield at a pointer close in front of her, between two attacks. In practice she shows a block
   or a bash first.
3. **Protect her:** her own trap going off on her (pie, bucket, balloon) or a boomerang arrow coming home lands on the shield.
   She must have one, it does not always work, and she is very smug about it.
4. **Guard her food:** she holds it over her snack against the seagull and the magpie.
5. **Sled:** thrown hard, she may land on it and slide instead of tumbling. The most work, the most fun. Last.

A cover for rain was left out: she has the rain cloak.

## How the basics are built

- Art and data: `lily_basic_magic.py` (`WEAPONS`, `CASTERS` = spell colours, `HELD` = each shield turned away from us, on her arm).
- Holds: `lily_wield.py` `BY_TYPE` wand and staff, `SHIELD` (where her far hand is per pose), `takes_shield`. In the game
  `wield_rig.shield`, `wield_rig.shields`, and `"shield": true` on every weapon that leaves her far hand free.
- A shield has no class of its own (`WieldClass` null, `BodyController.IsShield`); it is never picked as a weapon, only taken along
  (`Brain.Shield.cs`, finds.json wield `shield_chance` 0.4). Its moves and numbers: `BodyController.Shield.cs`.
- `DartWindow.IsWand`: smaller and gentler spells. A new casting weapon needs its colours in `CASTERS` and `DartWindow.Spells`.
- Test group `shield`; debug: Mischief and weapons > Wands / Shields.

## How it fits what is there

- Melee types reuse the holds and attacks in `lily_wield.BY_TYPE`; staffs reuse the casting class `cast`.
- Wand = a new one-handed casting hold with quick flicks. New: small spells, weaker than a staff's.
- Shield = the far hand. The angel blades already put a second picture there (`pair`), so the drawing side exists; new are
  picking a weapon AND a shield, the block pose, and an edge-on drawing of each shield (the sheets fake it).
- The standard gets one move of its own: she plants it, and the banner waves.

## Order (each step is reviewed before the next)

1. Done: basic wands, staffs and shields in the game, with block and bash. This built everything the sets need.
2. Norse and Roman: all drawn; after the user's review both sets go in (`HANGS` = what swings: feathers, ribbon, bone lots, tassel;
   both shields still need a drawing of their own for her arm, `HELD`).
3. One set at a time: Japanese, Egyptian, dwarven, elven, sci-fi. Sheet first, then in.
4. Special wands. Shield extras 3 to 5 whenever they fit in between.
