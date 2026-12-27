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
