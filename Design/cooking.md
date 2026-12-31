# Cooking: more implements, bowls, salads and buffs

Status (2026-12-30): built: the two balance fixes below, step 1 (dishes on a stick, bowls and salads, sushi), step 2 (the copper pot), step 3 (the
buffs) and step 4 (the dragon oven, the heart waffle iron). Not seen on screen yet. The art of each new thing is shown for review before it goes into the game.

## How step 1 is built
- Data: cooking.json `borrow` (which finds will do as a stick, bowl or knife, weight, a line for each) and on a recipe `with`,
  `unless` (the warm salad only happens while she has no bowl), `burnt`. Bowls in finds.json (listed under tools), seaweed in
  fishing.json (ocean, deepwater), wooden and steel bowls also from the dumpster (`borrow.bin`).
- Code: `src/Behavior/Brain.Camp.cs` (what she takes, mishaps), `src/Body/BodyController.Camp.cs` (roast, toss, slice),
  `src/Body/CampArt.cs` (a salad laid into a bowl at run time). A salad from the stash is shown in a bowl she owns, else its icon.
- Forging a pan or jug leaves her one stick (finds.json forge `spare`) unless the tool is marked to save up for.
- Debug: Food section, 'Without a pan'. Test group `camp`. Chances, recipes and lines are first picks.

## How step 2, the copper pot, is built
- cooking.json `pot` on the 13 dishes that are stirred: made in the pot once she has it (with or without a pan), in the pan until then.
  Find `copper_pot` (forged, may take the last of an ingredient). Lines `pot`, `stir`, `taste`.
- `src/Behavior/Brain.Pot.cs` (pictures), `src/Body/BodyController.Pot.cs` (stir, taste, stir), `BodySprite.ShowPot` / `SetSoup` (back and soup
  behind the spoon, front before it). `SwingRig.AddTool(..., fist)` closes her hand round a tool and cuts the forearm at the wrist.
- Debug: Food section, 'In the copper pot'. Test group `cooking`. Not seen on screen; timing and lines are first picks.

## Extras after step 4 (2026-12-30): the long sword's sushi show, soups in her bowls
- The show: `w_long_katana` is a knife in cooking.json `borrow` with `"show": true` (likelier than the others, `weight` 3). The roll lies ready;
  she stands with the sword low behind her, one draw over her head onto the stump, nothing happens; when the sword is away two hairlines of
  light show, and the roll falls apart. `src/Body/BodyController.SushiShow.cs`, sword drawn by the weapon window. Lines `show`, `stand`, `wait`,
  `fell`. Never together with the wooden dagger. Another very long sword = another entry with `show`.
- Every dish of the copper pot (also when made in the pan) is served in, and eaten out of, a bowl of hers when she has one (`Brain.InBowl`,
  filling `heap_<dish>_00`, `POT_HEAPS` in lily_salads.py). Without a bowl it is the tin one as before. Which bowl is not remembered; the
  inventory shows the tin one. A new pot dish needs its filling (test group `camp` checks).
- Eating from a bowl empties it, the bowl no longer shrinks with each bite (salads too).
- Debug: 'Without a pan' > 'Sushi show with: very long sword', 'Soup from a bowl'. Timing and lines are first picks; not seen on screen.

## How step 4, the dragon oven and the heart waffle iron, is built
- cooking.json `better` = what a dish is made in once she has it, in the pan until then: pumpkin pie and rhubarb crumble in `clay_oven`, both
  waffles in `waffle_iron` (`pot: true` is the same for the copper pot). Bread, stuffed pumpkin and home-made pizza have the oven as their
  `tool`: no pan will do. `Brain.MadeIn` decides. Lines: `oven`, `sniff`, `hot`; `iron`, `shut`, `peek`, `peek_done`.
- `src/Behavior/Brain.Oven.cs` (pictures), `src/Body/BodyController.Oven.cs` (peel in, sniff twice while it browns, out and steaming; the iron
  clamped shut, one or two looks that are too pale, then golden). The oven is drawn with the pot's layers (`ShowPot`, mirrored when she faces
  right so its mouth is toward her). `CookSteps` there is the common toolbox for a new way of cooking.
- Waffles are hearts out of the iron; those in her stash, inventory and Status page show as hearts too once she owns it (`Brain.StashPicture`; nothing records how one was made).
- Art: `Art/Pipeline/lily_dragon_oven.py` (called by make_sprites; `--sheet` = review sheet), peel, bakes and iron in `lily_oven.py`. The user's picks:
  D2 (round yawn, half turned to us) and the heart iron. An opening cut into a finished dome looked "plastered on": the head is one lump of
  clay with the lips raised out of it.
- Debug: Food section, 'In the dragon oven' and 'In the waffle iron'. Test group `oven`. Timing, recipes and lines are first picks.
- A kitchen picture named `x_NN.png` counts as a frame of her body and widens her window unless its prefix is in `notFrames`
  (`BodySprite.Load`): the pot's strips did that until step 4. Test group `oven` checks her window's size.

## How step 3, the buffs, is built
- **Counted in uses, not minutes (the user's decision 2026-12-30):** a use only goes when it did something for her. Different kinds work side by
  side; the same kind adds uses, not strength, up to four snacks' worth. A nibble gives half, a feast double. Kept between runs.
- food.json `buffs`: seven kinds, each with its dishes, uses, what spends one, factors and lines. **A new dish goes into exactly one kind**
  (test group `buffs` checks it). Fish beats soup, pumpkin and acorn beat soup and porridge. No buff: bin food, burnt bread, and home-made
  fries (the same food as the bin's).
- What spends a use: an act that costs 0.02 energy or more (hearty); a nap that won back 0.1 (the bigger bar); a sit or nap that won back 0.1
  (soup); a bite; a dig, once the find shows; a stroll, climb or hop (drinks); a bit of mischief (stew, with a flame afterwards).
- **The bigger energy bar (+40 points; the user's idea) lasts for naps, not doings, fills her to the top when eaten, and is kept for rare dishes** (the
  user, 2026-12-30): the rolls of lava, void, slime and radiant fish (4 naps) and fruit salad (2 naps). The other salads count as light food.
- `src/Behavior/Brain.Buffs.cs`: `Ate(food)`, `Spend(by)`, `Buffed(name)` = the factor now (1 = none), `MaxEnergy`. Uses and her last six meals are in
  the `Pantry`. The flame: `BodyController.Hiccup`.
- **A varied diet (the user's wish):** `Appetite(food)` steers what she eats and what she cooks: a buff she lacks first, less for one that is nearly full
  and for her last meals. How many she has of a dish does not count.
- **Status page** in the Character window (`CharacterWindow.Status.cs`): energy, mood, buffs with uses left, last meals. The food tab lists the buffs too.
- Fishing and cooking cost 0.03 energy each (mood.json `fish`, `cook`).
- Debug: Food section, 'What her own dishes do for her'. Numbers and lines are first picks; not seen on screen.

## Balance
- Built: the tools she works with (finds.json forge `last_one`) may take the last of an ingredient. The pan used to wait for a
  spare of each, so she had a full larder and never cooked.
- Built: she does not snack with `hungry_below` 0.5 energy or more (food.json). A rough simulation of her day: stash empty
  about 86-90 % of the time before, about 28 % with a pan and this limit (64 % with a limit of 0.7).
- Energy: a dive costs 0.06, fishing and cooking 0.03 each (0.01 before the buffs); a feast gives 0.6, which is also 3 minutes of napping or 12 of
  sitting. Food always pays, but matters little: hence the buffs.
- The battle pan's recipe uses up the frying pan. The user's idea (2026-12-30): she then simply cooks with the battle pan, as another look of the
  frying pan. Looks for her tools (pan, fishing rod, line, float) belong to the Gear tab and are the other task's (`Design/gear-slots.md`).

## The rule for what is borrowed (agreed)
A stick, bowl or knife is needed but never used up, and nothing records which one a dish was made with. The stash only
knows "fruit salad". Which bowl or knife shows is picked from what she owns, each time she prepares or eats. A small oddity the user
accepts: if she uses her stick for a weapon, a kabob already in the stash still has one.
Making the pan or jug leaves her one stick, unless the user marked that tool to save up for.

## Art
Bowls, salads, stick dishes, sushi and seaweed: `Art/Pipeline/lily_salads.py <dir>` writes the game's pictures (called by
make_sprites), `--sheet` draws the review sheets.
Campfire (stone ring, logs, 8-frame flames that reach the pan) and the sushi stump: `Art/Pipeline/lily_camp.py`, drawn behind
her and what she holds; `cook_flame_*` is the spicy stew's breath.
Copper pot: `Art/Pipeline/lily_pot.py` (`--sheet` = review sheet). The user's pick is Q3, the wide bowl on an iron ring. What the user wanted: little
clutter, depth, the soup easy to read, animated flames under the pot and up its sides. The flames must come OUT of the wood, not stand behind it
(the user, both fires): `burning_logs` in `lily_camp.py` roots them between and on the logs. Diamond bowl: D2, black and gold with one big diamond (the user's pick,
2026-12-30; a pale bowl looked like porcelain). With a small gem on
each side (the user's wish). Helmet: K5, with an arrow right through it (the user's pick). Possible extra, not decided: D3, a bowl carved from one diamond. A bowl is a back and a front, the salad is laid between them.

## Implements
| Implement | Made from | Move | Dishes |
|---|---|---|---|
| stick (borrowed) | - | held over the fire, turned | grilled fish, corn on the cob; new: fish kabob, vegetable skewer, snobrød (bread on a stick; now and then burnt) |
| bowl (borrowed) | below | tossed, now and then a leaf on her head | salads |
| knife (borrowed) | her blades | slices | sushi |
| frying pan (exists) | iron ore, coal, stick | flips | pancakes, omelette, fries, fry-up, fried rice, fish and chips |
| copper pot | copper, wire, coal | stirs, tastes | soups, stews, porridges, mash |
| heart waffle iron | 2 iron ore, wire | clamps shut, peeks | waffles |
| dragon oven | 2 clay, 3 flint, coal | slides in, sniffs, pulls out | pumpkin pie, rhubarb crumble; new: bread, stuffed pumpkin, home-made pizza |
| jug (exists) | bottle, tin can, stick | shakes, pours | drinks |

## Bowls (for show only: no bowl makes better food)
Wooden (common, dumpster or digging), steel (common, dumpster), scrap (uncommon, forged: scrap, nail), coconut half (the
`coconuts` find), old helmet (rare, digging), diamond-studded (legendary, forged: steel bowl, diamond); her small skull as a rare joke.
One "heap of food" picture per salad is laid over any bowl. She favours her fanciest one a little; a line for each.
Later soups, stews and porridges can be eaten from them too.

## Salads (no fire)
Fruit salad and garden salad (lettuce, tomato, onion or carrot); new: potato salad, fish salad (any fillet). The warm salad stays as
a rare joke for when she has a pan but no bowl.

## Sushi (no fire; the user's idea)
- Rice + any fillet, rolled in seaweed (a new ingredient, a by-catch at the ocean). Kinds: fish roll, vegetable roll (carrot), and a
  "mystery roll" when the fillet is from a strange water (lava, void, slime, radiant).
- Any small sharp blade she has made will do, picked anew each time: the daggers, wicked knife, elven blade, hidden blade. Never the
  wooden training dagger: at most a joke where she tries it, squashes the roll and takes another.
- Rare show: the very long katana, one draw, a pause, and the roll falls into neat pieces.

## Buffs (cooked dishes only, counted in uses, inside what the contract allows; uses are for a snack)
Pancakes, waffles, porridge: the next 10 things cost a third less energy, corn too. Soups, stews: 2 good rests, faster and longer. Fish dishes and sushi:
5 bites with better luck. Bread as pancakes, pizza as soup. Pumpkin, acorn: 3 digs with better luck. Rare rolls and fruit salad: a full, bigger energy bar for 2 naps. Fruit drinks and other salads: 12 quicker
trips, more climbs and hops. Spicy stew: 3 bits of mischief, each with a flame.

## Order
1. sticks, bowls and salads, sushi; 2. copper pot; 3. buffs; 4. clay oven and waffle iron.

## Later: a home
All of this is her camp kitchen. If she gets a home, the user can build her a kitchen there for bonus meals or something of the
kind (the user's idea); the oven is then the camp version of a proper one.

## Meat from a trap (2026-12-31): in the game, NOT seen on screen
- The user's idea, instead of meat out of the dumpster (turned down): crate on a stick over bait, she hides behind a bush (B1, the user's pick), a
  shadow walks in, the crate drops, jumps and shuffles until she sits on it, then only the loot. No animals are ever shown. Called "hunt" in the
  code ("traps" are the pranks on window edges).
- **Shadow kinds (the user's wish: sorted by size, each with its own ways and drops, so one can guess what is coming):** small = darts and hops,
  drumsticks (an egg now and then); medium = trots and sniffs, bacon / sausages; large = slow, the ground shakes, a hard fight, may walk off with
  her on the crate, steak / mince; sly = creeps, looks back, mostly steals the bait; caught it leaves a treasure or gem it had stolen, and coins.
  Data, all numbers and lines: `assets/data/hunt.json`. The bait (what she has 2+ of) decides who is likely: seeds, roots, leaves, rich things.
- Bait is used up only when a shadow takes it. The loot is promised when the crate is down (`Owed`, scene "hunt") and always paid. Three clicks on the
  jumping crate = one more. Picked up before that, the trap stands and she goes back to it; hidden, it is packed up. Sometimes only a boot.
- Trap = forged tool `hunting_trap` (2 sticks, twine, 2 bent nails; may take the last ones). Not where the front window is kept clear.
- Code: `Behavior/Hunt.cs`, `Brain.Hunt.cs`, `Body/BodyController.Hunt.cs`, `HuntWindow.cs`, `BodySprite.Hunt.cs`; art `Art/Pipeline/lily_hunt.py`
  (`--sheet` = review sheets). Debug section 'Hunting trap'; test group `hunt`.
- Seven dishes: steak dinner, bacon and eggs, sausage and mash, burger, fried drumsticks (pan), campfire sausage, steak skewer (stick).
- **How food moves in the pan** (`moves` in cooking.json, `BodyController.PanMoves.cs`): none = flipped whole like a pancake; "toss" = loose bits that
  rain back in (fries, rice, corn, acorns, fry-up); "turn" = lies, spits, turned over low; "shake" = rolled about by shaking the pan.
- First picks, not reviewed: every number and line, the recipes, which buff each dish gives.
