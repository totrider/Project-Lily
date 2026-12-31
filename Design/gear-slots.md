# Gear slots: looks for the bow and the claw line

Status (2026-12-30): the art is approved by the user (`Art/Pipeline/lily_gear.py`). **Bows and strings (12 of
each), the pickaxe's parts and the claw line's parts are in the game.** Next: seasonal sets and skill rewards.

## Slots (the user's wish)

The Wardrobe has two tabs at the top (the user's decision, 2026-12-30): **Outfit** (what she puts on, and the halo) and **Gear**
(what she uses). Under Gear:

- Bow: **bow**, **string**
- **Wings** (moved here from the clothes by the user, who may make them do something one day)
- Claw line: **handle**, **barrel**, **hook**, **cord**
- Pickaxe (the user's idea, 2026-12-30): **shaft**, **core**, **left pick**, **right pick**

Gear has a tab per thing (Bow, Pickaxe, Claw line, Wings) and only that thing's parts in a row of their own under it (the
user's wish, 2026-12-30: with all parts in one row it was unclear what belonged to what); no words in front of the parts, the marked tab says it. A new thing = a row in `GearThings`
(`CharacterWindow.Gear.cs`). The bow's own part is called "Frame"; the claw line's cord is "Cord", never "String".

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

## How the claw line is built (in the game since 2026-12-30)

- 9 handles, 9 barrels, 12 hooks, 11 cords (`lily_gear.py`, `lily_claw_moves.py`); slots `handle`, `barrel`, `hook`, `cord`. Hers from the start: horn, scales,
  shard, braid.
- The parts sit on one line; each says its length from its front joint to the next (`gear.json` `claw`). `GearArt.Claw.cs`: `ClawLine`
  works out muzzle and tip from the parts, and is the still picture for hand and pouch.
- `BowRig.Claw.cs` = in her hands and the wardrobe's loop (held, shot, reeled in); `HookWindow` = in flight, given the parts before each
  shot; the cord is a strip laid from the hook back, so it seems to come out of the barrel. It moves only while a line is out.
- Hook and device keep the side up they were shot with (`HookWindow.Mirrored`), so nothing turns over at the lowest point of a swing.
- Moving parts (2026-12-30): `lily_claw_moves.py` draws them; `CLIPS` there says what each shows when: "wait" in the barrel, "aim" while
  she takes aim, "fly", "held" since it bit (missing = the one before). `gear.json` holds the picture numbers; `ClawPart.Shot` picks one.
  `ClawClock` follows a trip and says the moment; hand, flight and wardrobe all use it. "wind" = turns with the cord that runs out
  (slowed down, or it would flicker). Performance mode: one still picture per clip. A new part without a row in `CLIPS` stands still.
- What opens must be seen folded in the shut picture (the user's rule: a spike cannot become a grabber): talon and fang are the same claws
  shut and open (`lg.finger`). The old shapes live on as `tooth` (stays a tooth, two small ones swing out as barbs) and `root` (a living
  stick that takes root where it lands, the user's idea).
- The spider's set (the user's idea: a web hook): ball of web that splats into a net, web cord, spider barrel that shoots from its back
  end, forked twig handle with a web in it.
- Review sheets: `lily_claw_moves.py Art/Work/gear` and `... new`.
- Another claw line waits until the one in use is put away (`BodyController.WearClaw`).
- The glove (the user's hand sheet, 2026-12-30): ink outline, fat round fingers, rolled cuff; a fist in flight, a grabbing hand
  when it bites. Never a single finger standing out by itself (the first one gave the middle finger).
- Checks: test group `gear` tries every handle, barrel and hook together and one shot; `hook`, `pouch`, `swinggrab` cover the rest.
- `hookpart_*.png` and `hook_rig` in animations.json (from `lily_hook.py`) are not read by the game any more.
- Not seen on screen. Recipes, rarities and lines are first picks.

## How the pickaxe is built (in the game since 2026-12-30)

- 10 shafts, 10 cores, 16 picks (`Art/Pipeline/lily_pick_gear.py`); slots `shaft`, `core`, `pickl`, `pickr`. Hers from the start: teal,
  bronze, crystal, crystal. A pick is written down once in finds.json (`pickl_*`); `Finds` makes the right one (`Twin`): made once, she has both.
- **What strikes is a marked tip point, never the picture's box (the user's rule).** `SwingRig.Fitted` puts the left pick's tip on the ground row.
  The left pick always strikes, whichever way she faces (she is mirrored).
- `lily_gear_export.py` writes a sheet per part: frames of the loop across, steps of what it does with the swing down (`SWINGS`: fold,
  jaw, spin, beat, hit), `_under` = light behind the pickaxe (lantern). A part that moves by itself must be in `LOOPS` (the export checks).
- `GearArt.Pick.cs` = parts, put together, still picture; `PickLook` = in her hands (runs only while she holds one that moves);
  `SwingRig.Pick.cs`; `BodySprite.Pick.cs` = her window's room for it; `PickSpray` = what flies from each strike by the left pick (`HITS`),
  besides the earth chips. Another pickaxe waits until the dig is over.
- Performance mode: the still picture, fewer bits.
- A core with an up and a down is drawn upright on a standing pickaxe (the heart; the user's correction). Slot pictures too.
- The wardrobe shows her holding it out, with a made-up swing so the parts that go with it can be seen (`Moment.Pretend`).
- Checks: `lily_pick_gear.py check` (all mixes fit her window); test group `gear` (every left pick on every shaft; with
  `LILY_GEAR_SHOTS=<dir>` it saves the previews, slots and flying bits as pictures).
- Not seen on screen. Recipes, rarities and lines are first picks. Left for later: swaying leaves, falling petals.

## Fishing rod (the user's wish, 2026-12-31): all 36 looks in the game

- A fourth thing under Gear, "Fishing rod", with three slots: **rod**, **line**, **bobber**; 12 looks each, the first of each hers from the start.
  Art `Art/Pipeline/lily_rod_gear.py <out> [rods] [bobbers] [lines] [sets] [moving]` (sheets in `Art/Work/rod`).
- A rod says where her fist and its tip are. A line is a strip like the strings (seven designs are shared with them, four are new). A bobber says
  where the line is tied and which row the water comes to; it has three looks: whole in the air, cut off at the water, and a bite (4 px down,
  and it reacts: the duck and the frog stare, the lily shuts, the bomb glows red).
- What sits behind her fist is hidden by her arm: put a rod's face at the tip or on top.
- Looks only: bites, luck and timing stay as they are. She still forges the rod itself first (`fishing_rod`); the looks are cube crafts.
- How it is built: `lily_gear_export.py` (`fishing()`) writes the parts and gear.json `fishing`; `GearArt.Rod.cs` (`Rods`, `Lines`, `Bobbers`,
  `Tackle` = one of each), `FishingWindow` draws them, `BodyController.WearRod` (a change waits until she has packed up), wardrobe preview
  `SwingRig.Fish.cs` (seated, the bobber hanging free), recipes and lines in finds.json, debug: Fishing > Her fishing rod.
- **The catch (reworked the same day, the user found it simple and rough):** she pulls and it pulls back (a shadow and the bobber run to and fro,
  the rod bends, splashes follow), then it is flung out of the water over the rod's tip, the line catches it, it swings and wriggles until it hangs
  still, and goes into her pouch or dives back in. `FishLine.cs` is the physics (line end, fish, bend of the rod; no drawn frames);
  the stages are in `BodyController.Fish.cs` (`FishStage`). Rarer and bigger fish fight longer; junk is a dead weight. Her line, face and
  coins come once it is out of the water (`FishCatch.Landed`), so nothing gives the catch away. Debug: Fishing > The catch.
- Test groups `gear`, `fishing`. To see the real motion without a visible window: `LILY_FISH_SHOTS=<dir>` and `LILY_FISH_WHAT="rod,line,bobber,catch;..."`
  with `--selftest --only=fishing --fixed-fps 25`, real graphics on a hidden desktop (`FilmFishing` in the test saves every frame).
- Looked at that way; NOT seen on screen. Recipes, rarities, lines and the numbers of the fight are first picks.

Step 3: seasonal sets for the outfits and skill rewards, in batches.
