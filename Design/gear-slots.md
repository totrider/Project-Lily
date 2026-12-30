# Gear slots: looks for the bow and the claw line

Status (2026-12-30): review sheet drawn (`Art/Pipeline/lily_gear.py`), waiting for the user's picks. Moon, dragon wing
and yumi redrawn after the first review (the first two looked weak, the yumi was far too short; `redo` sheet). Nothing in the game yet.

## Slots (the user's wish)

One wardrobe tab, **Gear**, with a small second row for the parts:

- Bow: **bow**, **string**
- Claw line: **handle**, **barrel**, **hook**, **cord**

While the tab is open the side preview shows her aiming the bow or the claw line with the picked parts.

## How parts fit

- Looks only: aiming, the draw (19 art px) and the swing stay as they are.
- Sizes are free (the user's wish). Every part carries its own joints: a bow its two string ties (not mirrored: the yumi
  is held a third of the way up), a barrel its length, a handle the distance from the barrel to her fist, a hook its length.
  Every bow's handle is 7 px in front of the grip point.
- A string or cord is a strip: a small repeating picture, any thickness, up to 6 frames, real transparency, laid along the
  path. So it can be a vine, a flame or lightning, not only a line. Strings and cords share the format and most designs.
- A drawn string goes behind her head above the hand and in front of her below it, so a thick one never covers her eye.
  (In the game now the whole string is in front.)
- The spool barrel takes its colours from the cord.

## Proposed, not confirmed by the user

- Gear is per outfit, like wings and halo; an outfit without its own uses the main outfit's.
- Unlocks: cube recipes, trying on and "Save up for this" as for other cosmetics, skill levels for a few. Strings cheap.

## What the game needs (step 2)

- `BowRig`: `bow_half`, `bulge` and the hook's grip / muzzle / tip per part instead of one number; the string as two textured
  lines (upper behind the body, lower in front); a frame timer only while an animated string shows.
- `HookWindow`: cord as a strip, device as handle + barrel, room for the widest hook. The pouch rig fetches the put-together device.
- The yumi is taller than she is (the user's correction, as a real one): 79 art px above her hand, 42 below. That is just past
  the edge of her window, more when she aims steeply, so long bows need a window of their own like the great weapons, or more room.
- A bow may tie its string behind the grip point (the moon: 7 px). At rest the string must run straight between its ties, so the
  resting place of the nock is per bow, not 0.
- The moon's shine is real transparency in the bow's picture.
- finds.json cosmetics with the new slots, `CharacterWindow` tab with a second row, self-tests.

Step 3: seasonal sets for the outfits and skill rewards, in batches.
