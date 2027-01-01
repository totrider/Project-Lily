# Weapon sets

Status (2026-12-30): step 1 is built: the 15 basic wands, staffs and shields are in the game, with wand casting, block and bash
(quiet-tested, NOT seen on screen; names, recipes, lines and numbers are first picks). Step 2 is built: the Norse and Roman sets, 13 weapons each, are in the
game (quiet-tested, NOT seen on screen; names, recipes, lines, spell colours and holds are first picks). Next: step 3. Basic weapons as they are: `basic-weapons.md`.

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

Bold = in the game. Names are neutral, as for all weapons.

| Type | Norse | Roman | Japanese | Egyptian | Sci-fi (hers) | Elven | Dwarven |
|---|---|---|---|---|---|---|---|
| dagger | **broken-back knife** | **soldier's dagger** | **pronged daggers (a pair)** | **star-iron dagger** | folding claw knife | **leaf knife** | **glass daggers (a pair)** |
| sword | **rune sword** | **legion sword** | **blossom sword** | **sickle sword** | plated sword with a light seam | **leaf sword** | **square sword** |
| axe | **bearded axe** | **lion cleaver** | **temple axe** | **two-eyed axe** | hinged axe with a hot edge | **wing axe** | **slab axe** |
| mace | **short hammer** | **arena club** (wears a gladiator's helmet) | **demon's club** | **painted stone mace** | shock baton | **bud mace** | **block mace** |
| longsword | **long rune sword** | **ring sword** | **breaking wave sword** | **long sickle sword** | glowing-point long sword | **long leaf** | **stair sword** |
| spear | **raven spear** | **legion javelin** | **sweeping glaive** | **lotus spear** | folding lance | **heron glaive** | **hooked pike** |
| staff | **seeress's iron staff** | **two-snake herald's staff** | **ringed staff** | **beast-headed staff** | orbiting-core staff | **living branch** | **miner's pillar** |
| wand | **carved bone wand** | **augur's curled wand** | **fox shrine wand** | **key of life** | laser pointer (a pointer for the pointer) | **silver twig** | **tuning fork** |
| greatsword | **dragon ship sword** | **great hook blade** | **mountain field sword** | **feather of truth** | vented cleaver | **great wing** | **mountain slab** |
| great hammer | **anvil hammer** | **siege ram on a haft** | **festival drum hammer** | **obelisk hammer** | thruster hammer | **lily maul** | **king's block hammer** |
| shield | **round shield** | **tall shield** | **iron umbrella** | **scarab shield** | light shield from a bracer | **swan shield** | **hall gate** |
| extra | **long axe**, **knotwork great axe** | **pick-axe**, **dragon standard** | **chain sickle**, **iron war fan**, **catching fork** | **toothed moon**, **royal flail** | - | **silver eagle**, **willow whip** | **diamond axe**, **chained anvil** |

Looks: sci-fi = her own colours (red scale plates, dark metal, teal light, mustard warning marks), not the black and pink of
the reference. Elven = pale silver, leaf and feather curves. Dwarven = straight edges, squares and steps, brass inlay, dark steel.
References (private, Weapon ideas): 28-29 Norse, 30-32 Roman, 33 Japanese, 34-35 Egyptian, 36 sci-fi, 37 elven, 38-39 dwarven.

## Special wands (the user's idea: like the wizard school's)

Outside the sets, forged one by one, each with its own spell colour and effect: a knobbly elder one, a holly one with a feather
core, a vine one, a plain one mended with tape that misfires.

In the game (2026-12-31; NOT seen on screen): all eight, the four above and claw, star, peppermint and conjurer's (ids `w_<name>_wand`,
art `Art/Pipeline/lily_wands.py`, spell pictures `lily_wand_spells.py`). They are held and cast like every wand; what flies and what it
does is data, `assets/data/wands.json` (it explains itself), read by `src/Body/WandSpells.cs`:

| Wand | What flies | What it does to the pointer |
|---|---|---|
| elder | a needle of cold light | finds it when she aims at it; knocks it hard |
| feather core | a bird of fire | tosses it up |
| vine | a rolling ball of vine | holds it about a second (a click or Escape frees it at once) |
| mended | crooked sparks | a push; or it misfires: another wand's spell, backwards, only smoke |
| claw | a green snake of light | makes it shiver |
| star | a star with hearts behind it | a soft push |
| peppermint | a sweet | a push; one in five she eats instead |
| conjurer's | a playing card | it vanishes and turns up a little way off, in flowers |

Drawn by `DartWindow.Wands.cs` inside the shot's own window; hits `Brain.Wands.cs` (a stray hit in practice has half the force, and all
the limits of spar and practice hold); misfires `BodyController.Wands.cs`. A new special wand = a drawing, its row in `lily_wands._ROWS`,
in `DartWindow.Spells` and in wands.json. Debug: Mischief and weapons > Wands. Test group `stray`.

## What shields do (all five are built; NOT seen on screen)

1. **Block the pointer.** In a spar a pointer that rushes at her bounces off (same limits as spar).
2. **Bash:** a short shove with the shield at a pointer close in front of her, between two attacks. In practice she shows a block
   or a bash first.
3. **Protect her:** her own trap going off on her (pie, bucket, balloon) or a boomerang arrow coming home lands on the shield.
   She must have one, it does not always work, and she is very smug about it.
4. **Guard her food:** she holds it over her snack against the seagull and the magpie.
5. **Sled:** thrown hard, she may land on it and slide instead of tumbling.
   She rides it standing, arms out; off the end of a window she sails on, the edge of the desktop sends her back.

3 to 5 (2026-12-31): chances, numbers and lines `assets/data/shields.json` (first picks); when and why `Brain.ShieldExtras.cs`; holding one up
`BodyController.Cover.cs` (over her head with both hands, or on her arm at one side), the ride `BodyController.Sled.cs` with its dust
`SledTrail.cs`; the picture is drawn in her own window (`BodySprite.Cover.cs`). A shield lying flat (`wieldpart_flat_*`, sled and cover from above)
is worked out from its front picture by `lily_sled.py`, so a new shield needs no drawing. A click on the gull before its patience is out still
counts and still pays. Debug: Mischief and weapons > Shields. Test group `shieldextras` (all other tests run with `Brain.ShieldLuck` 0).

A cover for rain was left out: she has the rain cloak.

## How the basics are built

- Art and data: `lily_basic_magic.py` (`WEAPONS`, `CASTERS` = spell colours, `HELD` = each shield turned away from us, on her arm).
- Holds: `lily_wield.py` `BY_TYPE` wand and staff, `SHIELD` (where her far hand is per pose), `takes_shield`. In the game
  `wield_rig.shield`, `wield_rig.shields`, and `"shield": true` on every weapon that leaves her far hand free.
- A shield has no class of its own (`WieldClass` null, `BodyController.IsShield`); it is never picked as a weapon, only taken along
  (`Brain.Shield.cs`, finds.json wield `shield_chance` 0.4). Its moves and numbers: `BodyController.Shield.cs`.
- `DartWindow.IsWand`: smaller and gentler spells. A new casting weapon needs its colours in `CASTERS` and `DartWindow.Spells`.
- Test group `shield`; debug: Mischief and weapons > Wands / Shields.

## How a themed set is built

- Drawings in `lily_arsenals.py` / `lily_arsenals2.py`; `lily_sets.py` says which drawing is which type (`SETS`), what swings (`HANGING`,
  made from `HANGS`), the spell colours and the shields on her arm (`HELD`: own canvas and grip each; a tall one is held above its middle so her face stays clear).
- Ids are `w_<set>_<type>`: the type gives the hold and attacks (`lily_wield.BY_TYPE`). Extra types: `longaxe` (axe or pick, two hands),
  `greataxe`, `standard` (banner on a pole, swung like a spear).
- Also needed per set: finds in finds.json (great ones `"great": true`), casters in `DartWindow.Spells`, a shelf in `CharacterWindow.Weapons.cs`, the
  dagger as a kitchen knife in cooking.json, rows in the weapon references doc, the counts in `TestDig`, the set's name in `TestShield`.

## The weapons tab (2026-12-31)

`CharacterWindow.Weapons.cs`: the basic table has all 11 types (wands, staffs and shields too); every themed set shows the same 11 types in
that order, then its extras (`Extras`: a new type gets a place there); the other named weapons stand by kind (`Kinds`, `FamilyOf`). The
test group `inventory` fails when a weapon lands among the odds and ends. The forest sword is a dagger (the user: shelf, hold, attacks).

## A living weapon's eye (2026-12-31)

The living sword's eye moves in the weapon's window: `src/Body/WeaponEye.cs` (shut as it comes out, glances about, follows the pointer now
and then, near it and all through a fight, blinks, wide in a fast swing). Pictures `lily_finds.evil_eyes` -> `wieldpart_evil_eye_00.png`
(a column per look, a row per lid), `eye` in `wield_rig`; another living weapon needs such a sheet and that entry. Not in the inventory
picture. Debug: Great weapons > Living sword. Test group `livingeye`. NOT seen on screen; timings are first picks.

## How it fits what is there

- Melee types reuse the holds and attacks in `lily_wield.BY_TYPE`; staffs reuse the casting class `cast`.
- Wand = a new one-handed casting hold with quick flicks. New: small spells, weaker than a staff's.
- Shield = the far hand. The angel blades already put a second picture there (`pair`), so the drawing side exists; new are
  picking a weapon AND a shield, the block pose, and an edge-on drawing of each shield (the sheets fake it).
- The standard's own move (2026-12-31, `plant_wave`): she rams its foot into the ground, lets go, hops back and cheers beside it while the banner
  blows (a gust, then a breeze), then pulls it out. It ends a practice (`Brain.PlantChance` 0.6), never a fight. Keys may be `stuck` (the weapon
  stands by itself, `WeaponWindow.Stuck`) and have a `wave` (1 gust, 2 breeze: rows of `wieldpart_roman_standard_wave_00.png`, drawn by
  `lily_arsenals.standard_waves`). Lines: moment `special_plant`. Debug: Great weapons > Dragon standard. Test group `standard`. NOT seen on screen.

## Order (each step is reviewed before the next)

1. Done: basic wands, staffs and shields in the game, with block and bash. This built everything the sets need.
2. Done: Norse and Roman in the game.
3. Done: Japanese in the game (14; the dagger is a pair, `pair` in `lily_wield.BY_WEAPON`; own types `sickle`, `fan`, `fork`; quiet-tested, NOT seen on screen).
   Done: Egyptian in the game (13; own type `flail`: `Flail` in WieldRig / WeaponWindow, only what hangs from it hits, and it still counts
   while it whips on for `LashSeconds` after the swing; quiet-tested, NOT seen on screen).
   Done: Dwarven in the game (13; `lily_arsenals5.py`; the daggers are a pair; the chained anvil is a heavy `flail` with moves of its own,
   `anvil_*` in `lily_wield.ATTACKS`: its slam angle counts what hangs from it, it lands with dust and rests on the ground, `HangChain.Floor`;
   quiet-tested, NOT seen on screen).
   Done: Elven in the game (13; `lily_arsenals6.py`; own type `pick` = one-handed war pick; the willow whip is a light `flail` with moves
   of its own, `lash_*`: slow draw, snap, wait; its branch is one long cloth that lies down along the ground, `HangChain.Floor`;
   quiet-tested, NOT seen on screen).
   Done: Sci-fi in the game (13; `lily_arsenals7.py`; extras moon crescent = `greataxe`, drone on a lead = a `flail` on a cable with a
   move of its own, `drone_send`; the tag on the thruster hammer hangs). The light shield's panes are see-through on her arm
   (`lily_sets.held`: a painter may return where one sees through). NOT seen on screen; recipes and lines are first picks.
   All seven sets are in.
   Done (2026-12-31): the sci-fi set's own tricks (test group `scifi`; quiet-tested, NOT seen on screen; every number is a first pick).
   Lights: all but the drone and the shield come out dark and light up in her hands (`lily_sets.OFF`, pictures `find_w_scifi_*_off`, no
   finds; what is only light is not there at all: the hot point, the moon). Hammer: its picture has no flames any more; a sheet
   (`burn` in wield_rig, `lily_sets.burns`) is laid over it by a fast swing, by itself (`WeaponWindow.BurnOn` / `BurnOut`), in fights
   too. Laser pointer: wands.json look `dot`, hit `chase`: the red dot lands on the pointer, runs off and the pointer runs after it for
   1.6 s (`DartWindow.Scurry`, `Brain.ChaseDot`); the user's hand still counts, a click or Escape puts it out; one dot at a time.
4. Done (2026-12-31): the special wands. Done (2026-12-31): shield extras 3 to 5.

**Four swords redrawn (2026-12-31):** the crystal, gun, water and wave swords, from the user's reference pictures; drawings and hanging
parts in `Art/Pipeline/lily_redraws.py` (`python Art/Pipeline/lily_redraws.py <out.png>` = sheet). The crystal sword is two-handed now
(no shield beside it). The low ends of cuts are worked out per weapon (`FLOORED` in `lily_wield.py`): a long blade stops on the ground.
The water and wave swords are ONE-handed and a matching pair (the user, 2026-12-31): about 0.8 of her height, measured on the user's
pictures (`measured` brings the large drawings to that length); a shield goes with them, and both are on the "Swords" shelf. Test group `longblades`. NOT seen on screen.

**The third stage and the joined twins (2026-12-31):** `w_light_true` is an open, see-through fishbone frame round the same beam
(`Art/Pipeline/lily_light_third.py`; no shine or white edges of its own, the user's rule: energy, not glass). It does not fold: it comes out
dull, the ring lights, the frame brightens and the beam runs out. Same `LightBlade`, with `whole` in its rig data (its lit pictures are the
whole sword), same six arts and low stance. `w_light_twin` has its new middle (`lily_redraws2.light_twin`). Compiled and imported only: the
self-test has NOT been run for these (the user's choice), and nothing was seen on screen. Idea, not built: a seventh, rare art of the third
stage's own with a gold sign. The redrawn fairy sword, hero's sword (held at arm's length) and god's copy (held low, its ring pulses: `lily_lit.ring_frame`) are in the game too (2026-12-31, not self-tested).

**The first two swords of light fold open (2026-12-31):** `w_light_on` and `w_light_two`, redrawn from the user's reference pictures as
moving parts: `Art/Pipeline/lily_light_swords.py` (one sheet per sword, `wieldpart_light_<one|two>_00.png`; the find pictures come from
it too; the second stage has a shut picture of its own, `w_light_two_off`, no find). In the game `src/Body/LightBlade.cs`: the ring lights
up, the halves spring apart, the beam bursts out and then runs (8 pictures), and all of it backwards before it is put away. The user's
rules: both beams are blue; the ring is EMPTY and only glows, a sign shows only when it means something, never as a cycle.
Six arts, each called for by what the pointer does in a spar (`assets/data/arts.json` explains every number; the choice is
`src/Body/Duel.Arts.cs`): Buster (it rests: a much harder knock), Speed (it dodges: three quick attacks), Jump (high above: a higher leap),
Cyclone (behind her: a wide spin), Shield (it rushes at her: it bounces off), Enchant (misses: near ones count). At most one every three
attacks. In practice at most one, before her last move. Four more signs are drawn and unused (Smash, Armor, Purge, Eater).
The second stage is held low like the first. Test group `arts`; debug: Mischief and weapons > Folding swords of light. NOT seen on screen.

**Core blades, crossed key sword, gilded sword redrawn (2026-12-31):** after the user's reference pictures, each approved as a drawing first
(`lily_core_blades.py`, `lily_cross_key.py`, `lily_gilded.py`). The four core blades come out asleep (`<id>_off`, no find) and wake in her hands: fire,
flowing light, a feathered beam, smoke winding round the metal. The key sword is always lit. Their light is a loop of 12 pictures shown by
`LightBlade.cs` without arts (`lily_lit.py` = the sheets, `wieldpart_lit_<name>_00.png`; if a drawing's outline changes it says so and `BOX` there is
corrected). In a spar the flames and beams count as part of the blade, so the core blades reach further than before. Ready stance `low_one` keeps
flames and guards clear of her face; the key sword is carried trailing. Compiled and imported, self-test NOT run (`arts`, `dig`), NOT seen on screen.

**Four key swords redrawn (2026-12-31), in the game:** plain, dawn, black and last, after the user's pictures (`Art/Pipeline/lily_keys.py`: `NEW`, `CHAINS`).
All four swing low (`lily_wield.FRONT`, stance `low_one`): the hands stay at her chest, so guard and blade keep off her face; `front_leap` / `front_lift` /
`front_circle` stand in for `jump_slash` / `rising_cut` / `jump_circle`. In a spar her arm follows the pointer, not these poses.
Compiled and imported, self-test NOT run (`arts`, `dig`, `longblades`), NOT seen on screen.

**Five more redrawn (2026-12-31), in the game:** slab sword, bone blade, hunter's hammer, twin-bladed sword, forest sword, after the user's pictures
(`Art/Pipeline/lily_redraws3.py`: `NEW`, `CHAINS`). The bone blade and the hammer are carried trailing: over the shoulder they hide her face. The
overhead swings still pass in front of it (accepted for the heavy ones). Compiled and imported, self-test NOT run (`arts`, `dig`, `longblades`), NOT seen on screen.

**Very long katana redrawn (2026-12-31), in the game:** `katana` in `Art/Pipeline/lily_redraws3.py` (no picture from the user; a fifth longer than the old one).
Its `long_thrust` draws back at chest height now, clear of her face. Compiled and imported, self-test NOT run (`arts`, `dig`, `longblades`, `camp`), NOT seen on screen.

**The other six key swords redrawn (2026-12-31), in the game:** white, flame, pumpkin, twin, honey, eye in `Art/Pipeline/lily_keys2.py`, after the user's pictures (private refs 56 and 57), with the low swings (`FRONT`).
The honey one's three bees fly while she holds it (`bees(n)`; one more whole-sword loop in `lily_lit.py`, played by `LightBlade.cs`; still in the inventory). Compiled and imported, self-test NOT run (`arts`, `dig`, `saving`), NOT seen on screen.
**Energy weapons and the second plain key sword redrawn (2026-12-31), in the game:** `Art/Pipeline/lily_beams.py`. Each beam sword has a hilt of its own, comes out switched off (`<id>_off`), the blade shoots out in her hands and a current runs along it (sheets by `lily_lit.py`, played by `LightBlade.cs`, as the core blades). All five blades are the same length and she reaches equally far with each (the user's wish). The energy sword is traced from the user's pictures (private refs "energy sword - ..."): two hooked blades of blue plasma with lightning creeping through them, the grip a bar of its own between them. Low swings (`FRONT`) for it and the key sword. Their shelf in the inventory is "Energy weapons" (the user's name for the kind). Compiled and imported, self-test NOT run (`arts`, `dig`), NOT seen on screen.

**Four storied swords redrawn (2026-12-31), in the game:** king's, reforged, wizard's and the little elven blade (plain and shining) in `Art/Pipeline/lily_storied.py`, traced on the user's pictures (private refs, weapon ideas 12-15 and 19), blades broader than the real ones but widening along their length as measured on the pictures, both halves mirror images (the user saw at once when the edges stepped at different places). Holds and moves as before (in the `rising_cross` the guard passes her brow). Compiled and imported, self-test NOT run (`dig`, `longblades`), NOT seen on screen.

**Four foam blasters redrawn (2027-01-01), in the game:** `Art/Pipeline/lily_foam.py`, after the user's own pictures (private refs, foam blasters 1-4), no maker's marks, all in the burst rifle's colours (the user's wish: blue body, white panels, black grips with a grey inset, orange only on working parts); 32, 51, 93 and 58 px long. Sized from her hand after the user found them too big three times: her fist is 7 px, so a grip is 4 px wide and a fist tall, the trigger opening a finger, and a stock ends at most 13 px behind the fist (the front of her shoulder in the aim pose), above her forearm. Any new gun starts from these numbers. Orange carries no dark stripes (they mix into a dull orange). Moving parts: with each shot the revolver's drum turns on by one chamber and the shotgun's pump is racked (`lily_foam.ACTS` -> sheet `wieldpart_foam_*_act_00.png`, animations.json `act`, `WeaponWindow.SetAct` / `Acts`, started by `Fire`): another gun gets one with a row in ACTS. Her far hand stays on the grip (the pump is out of its reach). Test group `dig`. NOT seen on screen. **Sun sword, thunder hammer, wicked knife, angel blades redrawn (2027-01-01), in the game:** `Art/Pipeline/lily_legends.py`. The sun's stone and the hammer's sign pulse with a slow light that runs outward, on the hammer into the cracks of the stone (`glow_frame`, sheets by `lily_lit.py`, always lit). Test groups `arts`, `dig`. NOT seen on screen. The joined angel blades bend the same way at both ends, like a bow. The sun sword is held right behind the sun, on a slim grip (the user's correction), and gets its own ready pose (`great_level`) and is carried trailing, so its rays stay off her face; the knife's dragon head is small enough to stand over her wrist. Next on the user's list: sun sword, thunder hammer, wicked knife, angel blades (pictures: private refs, weapon ideas 1-2 and 20-27), then the staffs and rods (3-9, 16-18).

**White, grey and black staff, sky staff, triangle staff, puppet rod, fire rod redrawn (2027-01-01), in the game:** `Art/Pipeline/lily_staves.py`. Crystal, blue ball, the gap between the triangles and the red ball pulse with light (`GLOWS`, `glow_frame`; always lit, `lily_lit.STAVES`). Test groups `arts`, `dig`, `stray`. NOT seen on screen.

**Hole gun, junk flinger, red crowbar, sea trident, saw hand redrawn and in the game (2027-01-01):** `Art/Pipeline/lily_gadgets.py`. Three of them move (sheets by `lily_lit.py`): brighter light runs down the hole gun's tube, a soft swell of light runs through the flinger's amber core (both always lit; even and clean: dark orange rims and hot patches read as lava to the user), the saw's chain runs. `BORE` = the row of the cut-out picture a shot leaves from. The saw is WORN (`worn` in `lily_wield.BY_WEAPON`, the user's point: it is attached to her arm): it always points where her forearm points, so only elbow and shoulder move it (`worn_arm` in `lily_wield.py`, `SwingRig.WornArm` / `WornHand`: keep the two alike), her arm is drawn under it and goes into the cuff, it goes on over her hanging hand (stance `worn_on`, not from behind her back), takes no shield, and has moves of its own (`saw_start` with the toggle, `saw_chop`, `saw_rip`, `saw_push`; written with `W(frame, angle, elbow bend, ...)`). It is asleep (chain still, picture `w_saw_hand_off`) when it goes on; she starts it by its toggle (`start` in its rig entry = the moves `saw_start`; it wakes on the one that hits), so that is no attack. Self-tested (`arts`, `dig`, `mischief`, `stray`); NOT seen on screen. The last of the special weapons to be redrawn.

**Metal axe, metal guitar, frying pan, stretching pole, hidden blade (2027-01-01, in the game, NOT seen on screen; `Art/Pipeline/lily_oddments.py`):** the axe is ONE-HANDED (the user, 2027-01-01; no longer a great weapon), two straight-cut blades that are each other's opposite, a dark field with flames running out from the scoop of each, red leather haft; the guitar has wings cut off on a slant, the tread plate running far out on the upper wing with four knobs, red flames, a round black head; the pan is a deep plain black one, no pouring lips, its grip ending in a hole; the pole is plain red and slim, no gold; the hidden blade sits on the inside of her wrist, below her fist. The blade is WORN like the saw, with moves of its own (`wrist_stab`, `wrist_lunge`, `wrist_slash`); axe and pan have ready stances that keep them off her face (`broad_axe_ready`, `pan_ready`). Self-tests `dig`, `inventory`, `groove`, `saving`, `shield`, `arts` pass. The eleven instruments are drawn again too and in the game (2027-01-01, `Art/Pipeline/lily_band.py`, handed on by `lily_instruments.py`; NOT seen on screen): ocarina, triangle and harp are held lower or further out, so they stay off her face. Self-tests `dig`, `groove`, `inventory`, `stray`, `mischief`. The eight special wands are drawn again too (2027-01-01, drawing only, `Art/Pipeline/lily_wands2.py`; sheet `Art/Work/redraws/wands.png`). To put in: rows from `lily_wands2.entry` in `lily_wands.WEAPONS`, and the star wand's ribbon fastened at (30, 20) in its HANGING.
