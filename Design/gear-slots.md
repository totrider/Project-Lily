# Gear slots: looks for the bow and the claw line

Status (2026-12-30): the art is approved by the user (`Art/Pipeline/lily_gear.py`). **Bows and strings are in the game** (12 of
each). Next: the claw line's four parts, then the pickaxe's four, then seasonal sets and skill rewards.

## Slots (the user's wish)

The Wardrobe has two tabs at the top (the user's decision, 2026-12-30): **Outfit** (what she puts on, and the halo) and **Gear**
(what she uses). Under Gear:

- Bow: **bow**, **string**
- **Wings** (moved here from the clothes by the user, who may make them do something one day)
- Claw line: **handle**, **barrel**, **hook**, **cord** (not in the game yet)
- Pickaxe (the user's idea, 2026-12-30; nothing drawn yet): **shaft**, **core**, **left pick**, **right pick**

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
- Six bows move (`MOVING`, 24 frames at 110 ms): moon (stars twinkle in turn, the shine swells), dragon wing (two eyes on the
  wrists that look about and blink; the wings spread with the draw), living branch (leaves sway, a petal falls), clockwork (wheels
  turn with the draw), crystal (a glint runs up it), bone spine (embers run out from her hand). The rest stay still.
- Performance mode (the user's idea): frame 0 of bows, strings and cords, nothing moves by itself. What follows the draw
  (wings, wheels) may stay, it costs no timer.

## Rules

- Gear is per outfit, like wings and halo; an outfit without its own uses the main outfit's.
- Unlocks: cube recipes, trying on and "Save up for this" as for other cosmetics, skill levels for a few. Strings cheap.

## How it is built (bows and strings)

- `lily_gear_export.py assets/sprites/gear` (part of `make_sprites.ps1`): a sheet per bow (frames across, steps of the draw down),
  a strip per string, `gear.json`. `src/Body/GearArt.cs` reads them and puts pictures together (slots, pouch, preview).
- `BowRig.Gear.cs`: the bow and the two halves of the string; the upper half passes behind her. A change waits while she
  holds the bow. The clock runs only for things that move, and not in performance mode.
- The yumi reaches out of her window: `BowWindow` draws only what sticks out of hers, so the two never overlap.
- Saved as pieces of an outfit (slots `bow`, `string`); the horn bow and linen string are hers from the start.
- `CharacterWindow.Gear.cs`: the two halves (`SectionOf`: which slot is gear), the preview of her aiming. `CharacterWindow.Undo.cs`:
  every change goes through `Change`, so it can be undone. "Empty it" / "Reset" only touch the half showing. Test group `gear`.
- A new bow or string = a drawing in `lily_gear.py`, the export, and a row in finds.json `cosmetics`.

## What the claw line needs

- The hook's grip / muzzle / tip per part instead of one number. `HookWindow`: cord as a strip, device as handle + barrel, room
  for the widest hook. The pouch rig fetches the put-together device.

## What the pickaxe needs

- **What strikes is a marked tip point, never the picture's box (the user's rule):** pixels may be drawn beyond the tip, for funky
  designs. Built and tested: `SwingRig.AddTool(name, picture, grip, tip)` and `SwingRig.Fitted`: her hand goes up or down
  until the tip is on the ground row, and the tool is tilted only if her arm cannot reach. So each front pick brings its own tip.
- The back pick is free in shape.
- Review sheets drawn (2026-12-30), awaiting the user's pick: `Art/Pipeline/lily_pick_gear.py <dir>` (10 shafts, 10 cores, 16 picks;
  each pick is one design used on either side, with its own tip); `check` tries every pick on every shaft. Not in the game.
- The user likes all 36 (2026-12-30). Moving versions drawn for review (`moving`, `digging`): by themselves flame, lightning, moon,
  lantern, clock wheel, eye, night sky; with the swing drill, wing, skull, heart, steam pipe (`Moment`: hit, fold, jaw, spin, beat);
  glints on crystal, ice, amethyst, geode. The tip never moves. Frame 0 at rest = the still picture, for performance mode.
  Left for later: swaying leaves, falling petals.
- Hit particles drawn for review (`hits`; the user asked): the game's earth chips from the tip stay, and each front pick adds its own
  (`HITS`: shards, sparks, splinters, leaves, crumbs, stars, dust, embers, bolts along the ground). In the game: thinned by `Effects.Few`,
  and `BodySprite.Chips` is where they start.
- The heart core stands upright when the pickaxe does (the user's correction): a core with an up and a down is drawn that way.
- The core sits where shaft and picks meet and brings the joints for both; the shaft keeps the places of both her hands.
- `SwingRig`'s sweep must still fit her window with the longest picks. The pouch fetches the put-together pickaxe.
- Preview: her with the pickaxe raised or at the strike.

Step 3: seasonal sets for the outfits and skill rewards, in batches.
