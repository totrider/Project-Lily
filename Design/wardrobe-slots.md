# Wardrobe slots: plan

Status: built (2026-12-24) on branch `wardrobe-slots`. See "How it came out" at the end; where it differs from the plan
below, that section is right.

## Goal

Lily's base sprite is her body and nothing else. Everything she wears, the pouch included, is an item in a slot, so
items can be mixed (santa hat with her own clothes) and new cosmetics can be added one at a time.

## Today

- Her own bandeau, belt, panel and pouch are drawn into the base frames by the art scripts.
- Each of the 13 outfits is a set of redrawn frames in `assets/sprites/lily_outfits/<name>/`. The game swaps files.
- One outfit at a time, picked by date, weather or the user (`outfits.json`, `Outfits.cs`, `Brain.Outfits.cs`).

## Slots

| Slot | Default | Items that exist already |
|---|---|---|
| head | empty | santa, witch, tricorn and party hats, bunny ears, wreath, earmuffs, rain hood |
| face | empty | sunglasses, eyepatch, moustache glasses |
| neck | empty | scarves, garland, collar, rosette (or make it a chest pin under top) |
| back | empty | witch cape, rain cloak |
| top | her bandeau | bandeau variants |
| bottom | her belt and panel | skirt, sarong, panel variants |
| pouch | her pouch | none yet |
| arms | empty | frost mittens |
| legs | empty | stockings, leg warmers |
| feet | empty | none yet |
| tail | empty | bell, bows |

- An item may fill several slots (a body suit: top and bottom).
- `top`, `bottom` and `pouch` are never empty. With nothing chosen they hold her own. The bare base is only a drawing
  source, has no anatomical detail, and never shows in the game. The pouch is also needed for taking things out of it.

## How layering works

Each item is exported as its own layer, per frame: the pixels it paints, and the base pixels it removes (horn tips
under a hat). The body's own occlusion (an arm in front of a skirt) is already part of the layer, because the layer is
the difference between "base" and "base wearing the item".

The game composes a frame when the loadout changes: base, minus everything any item removes, then the layers in this
order, back to front:

    back (behind the body) - base - legs - feet - bottom - top - pouch - arms - tail - neck - back (front) - face - head

Composed frames are cached for the current loadout only. Compose an animation when it is first needed if composing all
of them at once shows up as a stall.

Special parts that belong to an item:

- **Faces and lids.** Outfits have their own `faces.json` today. The intent is one face layout, plus a per-frame cover
  mask on each head and face item. Check this against what really differs between those files before relying on it.
- **Hanging arms** (`hangpart_*`): arms items.
- **Pouch front** (`pouchpart_front`) and the pouch rig: pouch items.

## Data and rules

- `items.json`: id, name, slots it fills.
- The outfits become **sets**: a list of items plus the rules and lines they have now.
- Per slot, the winner is: the user's pick, else the highest priority set that is due, else the default.
- A multi-slot item that loses one of its slots is not worn at all.
- Split the rain cloak into a hood (head) and a cloak (neck, back). A holiday hat then beats the hood and the cloak
  still goes on.
- Settings: one choice per slot: Auto, her own (or nothing), or an item. Keep "whole set" as a shortcut.
- Migration of the saved choice: a set id pins that set's items; "own" pins the default in every slot.

## Steps

Each step ends with something to look at, and the game keeps working after each one.

0. Commit the dumpster dive work that is in the tree now.
1. **Layering test, art scripts only.** Export santa hat, scarf, skirt and mittens as single layers over today's base.
   Compose mixes and review a sheet: front, side walk, sitting, turning, hanging. Also read the outfit `faces.json`
   differences. Stop and rethink if mixes need hand fixes per combination.
2. **Split the base from her clothes** in the art scripts. This is the biggest step: the clothes are drawn inline in
   the front, side, turn, sit, nap, swing, bow, pouch and dive drawings.
   Done when base + default items composes to today's frames, pixel for pixel.
3. **Export every existing outfit as items.** Done when each set composes to its current pre-drawn frames, pixel for
   pixel, or each difference is one we chose.
4. **Compose in the game.** Replace the file swap in `BodySprite.Outfit.cs`. Keep the old folders until the new path
   passes the outfit self-tests, then delete them and the outfit pass in `make_sprites.ps1`.
5. **Rules, settings and saved choice**: sets, per-slot picks, migration, debug window, tests.
6. **Dumpster dive art**, drawn once per item for the view from behind.

## Views no outfit covers today

The curled nap, the dive loop, the climb into the bin and the bow arms have no outfit art. Decide per item in step 3
whether it shows there. The export should list every item and view pair with no layer, so gaps are a choice and not a
surprise.

## How it came out

- `assets/sprites/lily/` still shows her in her own things, so her default costs nothing and nothing else that reads
  those frames ever shows the bare source. What turns those frames bare is in
  `assets/sprites/lily_base.png/.json`, each item in `assets/sprites/items/<id>.png/.json` (one sheet of changed
  rectangles each: thousands of single files made a change of clothes take seconds). `Art/Pipeline/lily_items_build.py` draws both.
- Items are listed in `assets/data/items.json` and drawn in `Art/Pipeline/lily_items.py` (same ids); outfits list their
  items in `outfits.json`. A new item needs: an entry in both, a back-view painter in `lily_dive_wear.py` if it shows from
  behind, and a place in a set (a self-test asks for it).
- Faces are not layered. The game blanks face pixels wherever something on the head, face, neck or back paints over them.
- The pouch has its own slot but only one look; the pouch rig's front part is unchanged.
- Layers are differences of two drawings, so a mix is not always what one drawing of it would give:
  - her own things rebuilt from the bare frames differ from `lily/` in a few frames, mostly by a few pixels (never
    shown: the default uses `lily/`, but it applies to mixes);
  - in side views the pouch now lies over skirts and the sarong (before, the skirt hid it).
- The rain cloak has a loose part (items.json "loose": sheet `rain_cloak_down`): its hood lying down her back, shown unless the
  rain hood is worn.

## Crafted clothes and the separate arms (2026-12-28)

- A piece of clothing is locked until she makes it when finds.json `cosmetics` has an entry with its id and
  `"slot": "clothes"` (recipe, rarity, name, about, say). Locked: no outfit wears it; the wardrobe shows it greyed, on her
  in the preview, with its cost and 'Make it' / 'Save up for this'. No item has a recipe yet.
- The arms that are parts of their own (hanging, bow, claw line, swing) wear clothes too: `item(..., arm=dict(upper=(mat,
  reach), fore=(mat, from, to), hand=mat))` in lily_items.py (`mittens=` is short for the hand). The layers are built like
  any other frame's (`bowpart_*`, `hangpart_*`).
