# Basic weapons: types and materials

Status: all 8 types built in all 5 materials (sword, spear, great hammer 2026-12-25; dagger, axe, mace, longsword,
greatsword 2026-12-27). The five new ones have only been checked on static pose sheets; the user checks the feel in game.

## Goal

Ordinary weapons next to the special ones: one of each type in each material. Each type is held, carried and swung in its
own way, with its own animations. Melee only (the foam guns stay as they are).

## Types (8)

| Hands | Types |
|---|---|
| one | dagger, sword, axe, mace |
| two | longsword, spear |
| great | greatsword, great hammer |

## Materials (5, so 40 weapons)

| Material | How she gets it |
|---|---|
| wood (training) | has them from the start, never crafted |
| bronze | forged in the cube from finds |
| steel | forged in the cube from finds |
| gold | forged in the cube from finds |
| gemstone | forged in the cube from finds |

- Every material has its own shapes, not only its own colours (2026-12-28): wood = home-made practice gear, blunt or
  padded, never spiked; bronze = ancient; steel = soldierly; gold = royal; gemstone = cut crystal in silver claws.
- Gemstone: clear cut crystal (user's pick), silver fittings, indigo binding. Not grown clusters or many colours.
- Later, not now: fancier variants (elemental upgrades, embellished versions). Crystal with coloured gems set into the blade
  and a gold hilt was liked as such an embellished upgrade.

## Order

1. Gemstone look samples; the user picks.
2. Sword, spear and great hammer, all 5 materials, with their animations. The user checks the feel in game.
3. Dagger, axe, mace, longsword, greatsword.

## How it is put together

- Shapes and materials: `Art/Pipeline/lily_basic.py`. Weapon ids are `w_<material>_<type>`.
- Holding and swinging: `BY_TYPE` in `Art/Pipeline/lily_wield.py`, shared by all materials of a type.
- Data and lines: `assets/data/finds.json`. `"starter": true` = she has it from the start and it has no recipe.
- A new type: a drawing in `lily_basic.TYPES`, a `BY_TYPE` entry, 5 finds.

## Redrawn after pictures (from 2027-01-01)

Daggers and swords: `Art/Pipeline/lily_plainblades.py` (sheet `Art/Work/redraws/blades.png`). The other types (axe, mace, longsword, spear, greatsword, great hammer, wand, shield) are redrawn in `lily_plainarms.py`; all 45 weapons and five shields are in the game since 2027-01-01 (`lily_finds.PLAIN` puts them in the first drawings' places; self-tests `dig`, `inventory`, `shield`, `shieldextras`, `stray`, `camp`, `duel`, `longblades` passed; NOT seen on screen); a shield is one drawing for the front and for her arm (`HELD`). Staffs keep their first drawing. **The training (wood) weapons must not hurt (the user's rule): whatever would strike is padded with cloth or blunt, never pegs or points;** club and spear end in a ball of rags.

What the user's reference pictures (2027-01-01) show, for the lots to come:

- Western: a battle axe has a long bearded crescent, a curved spike behind and a spike on top; a mace has leaf-shaped flanges or a round head with
  spikes; a war hammer is a small square head with a long curved beak; a cudgel just thickens toward its end; a longsword is a slim even taper with a
  cross bent toward the blade; a claymore has arms slanted forward with rings of four; a spear has a long leaf with two lugs under it.
- Egyptian: the hooked sword is straight at first, steps out, then bends wide, with lines along its bend and riveted wooden grips; axes are lashed on
  (small rounded blade, or a long crescent held at three points); a stone pear for a mace; spears with a long socket.
- Japanese: long even curves, a clear line between the edge and the back, a collar where the blade starts, diamonds down the grip; the studded club
  widens to its end; the great mallet is an eight-sided barrel with iron rims; the glaive's blade broadens toward a swept point.
- Elven: everything in one sweeping line, blade and grip together; the grip ends in a small hook or beak; wing and bird shapes in the fittings; gold or
  copper with dark red or brown grips; a shield of long overlapping leaves with two points.
- Dwarven: everything straight and bevelled, no curves but the cutting edge; square holes cut right through heads and hafts; bands of knotwork in thin
  gold lines on dark steel; a wedge or blunt block behind the axe's edge; dark red leather, plaited, with small studs. The set in the game: its axe edge
  should slant out into a long corner, its great axe's green blades should be two broad clean arrowheads, its hammer's head a flat bevelled slab.
- Norse (the fantasy picture): copper plates with stepped lines laid on pale blades, stacked diamonds with a small blue light at each joint, two scrolls
  like a ram's horns for a guard. The set in the game is the historical kind (runes, beasts' heads); from this only the blue light and the plates fit it.
- Roman: short swords with a wide even blade, a domed guard (engraved gold, or two scrolls) and a ball or oval knob with a small button on it, grips in
  ridges; the shield's wings are broad and layered, curving round the middle plate, with twisted thunderbolts between them. The set in the game is close
  already; most to gain: the shield (wings are thin sticks), the sword (plain wooden guard), the long axe (broad fan blade, square socket, short
  point behind), the standard (fuller eagle, wreath and discs on the pole). Also in the pictures: armour, two helmets, sandals, for clothes later.
- Norse, historical (more pictures, same day; these suit the set better than the copper one): guard and knob are short thick curved bars with a beaded or
  knotwork surface, the knob a half-round lobe on a bar; grips wound in many narrow leather turns; the bearded axe's blade is waisted, with scrolls cut
  into it, on a slightly curved haft that widens at its end; the long axe is a broad thin fan with a knot at its neck; the great axe's blades are two wide
  fans with a dark knotwork field each, cross-laced to the haft. The sword picture's knob has a hooked cross on it: leave that sign out, always.
- Norse legends (a sheet of eight, drawn by somebody else: take the story, not the drawing). Already in the set: the storm god's hammer (`w_norse_mace`)
  and the one-eyed god's spear that never misses (`w_norse_spear`). Possible new ones, nothing decided: the dragon-slayer's sword, broken and forged
  again; the cursed sword that must take a life each time it is drawn; the sword whose wounds never heal; the king's sword with twelve berserkers' spirits
  in it; the trickster's blade with runes; the sword that fights by itself.

## Review of the whole arsenal (2027-01-01)

Every weapon looked at enlarged and in her hand; grips, loose pixels and how much of her face is covered were measured. Sheet:
`Art/Work/redraws/arsenal_review.png`. Nothing of this is done yet; best gain first.

1. (Maces done 2027-01-01: `mace_ready` is up and well out ahead; the other holds named here are still to do.) **Holds that hide her face.** Ready with any one-handed mace (all 12: five basic, seven sets) its head is right before her eye (43-94 % of the face).
   Tip it forward and hold it further out, as already drawn for the new body (`pose_mace.gif`). The Roman standard does it while carried (72 %, eye gone).
   The dragon ship sword's head lies over her snout (44 %), the crystal greatsword's guard too (32 %). No drawing needed, only stances in `lily_wield.py`.
2. (Done, in the game 2027-01-01: `Art/Work/redraws/basics.png`.) **Basic weapons, 35 on first drawings** (axe, mace, longsword, spear, greatsword, hammer, wand): flat beside the new daggers and swords. Worst: the
   spears (tiny heads, one shaft for all), the steel axe (a boot), the crystal axe (no edge), the steel mace (unclear), the crystal longsword and greatsword
   (beads on a string), the gold greatsword (a ticket). The gold longsword should follow the gold dagger. Staffs and shields hold up; steel and crystal
   shield need a little depth.
3. (Done 2027-01-01, `lily_dwarven.py`, in the game, the longsword too; NOT seen on screen. The user: heads must look solid, never hung on thin necks.) **Dwarven:** axe, great axe, hammer, spear (its hook reads as an anchor); sword and greatsword are one plank in two sizes.
4. (Done 2027-01-01, `lily_egyptian.py`, in the game; NOT seen on screen. The other eight, shield on her arm included, drawn the same day in `lily_egyptian2.py`, not in the game yet: `Art/Work/redraws/egyptian_2.png`.) **Egyptian:** hooked sword (wobbly), longsword (shape unclear), axe (thin wire for a blade), dagger and spear plain.
5. **Elven:** all one pale green, so the shapes drown; needs a second tone and gold, as in the pictures. The axe reads as cloth, the spear's blade as a rag.
   Lily hammer, staff, shield, eagle pick: leave.
6. **Norse:** spear (the god's own, far too plain), three axes. **Roman:** sword, long axe, shield, standard.
7. **Small touches:** Japanese spear (stray spur on its back) and axe, sci-fi mace (cluttered).

Leave alone: everything redrawn since the living sword (keys, core blades, swords of light, energy weapons, guns, staffs, wands, instruments).
