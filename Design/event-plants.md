# Event plants and scenes

Agreed in chat 2026-12-30. Rare plants on the taskbar that are a small event instead of a crop, and the "scene" lock they need.

## Scenes (built)
- A scene = a moment in which she cannot be picked up. `src/Body/BodyController.Scene.cs`: `BeginScene(new Scene(name, longest, Tug, Cut))` / `EndScene()`.
- Lock only the moment itself (swallowed, climbing), never the walk there or ordinary steps such as watering.
- A grab in a scene is answered: the scene's own `Tug` (stalk bends, plant spits sooner), else she squirms; she says a "busy" line.
- Hiding her, quitting and anything else that goes through `StopTween` cuts the scene (`Cut`: put everything away, pay). `longest` = it gives way by itself, so a fault never leaves her stuck.
- Going on to a throw or a fall? End the scene first, or `StopTween` cuts it.
- Settings sheet > General: "Let me pick her up during scenes" (off by default; settings.cfg [body] grab_in_scenes).
- Rewards: settle them when the scene starts, `Brain.Owed.Promise(scene, prize)`; `HandOver` pays in the scene, `HandOverLate` when it was cut. Saved in user://owed.json, so quitting costs nothing (paid at the next start).
- Debug: Body > Being handled > "Locked in a scene for 10 seconds". Test group `scene`.

### Her other doings that are scenes (built 2026-12-30, the user's pick of eight; test group `locks`; not seen on screen)
| What | Locked |
|---|---|
| Loot box | from holding it up to the last thing |
| Digging up something rare or better | from the last swing until it is put away |
| Dumpster dive | from climbing in until the food is in her pouch |
| Forging a weapon (crafting clothes, wings and gear is not locked) | from the first thing that goes in to the end |
| Red envelope, the big Christmas box | from the opening to the end |
| Portal gun trip | only the thin step in and the step out |
| The crystal she quits into | the whole pull |

- Digs, boxes, forging and presents share `DigPlan.Lock` (`DigLock`: LastSwing / Shown / Opening) in `BodyController.Dig.cs`. A new one names its lock there.
- **What she has found is never lost:** `Brain.Unearthed.cs` promises finds as they leave the ground (`Unearth`), `Claim` takes one as she holds it up, `DigCut` pays the rest when she is called away. The dive's food is promised once she is in the bin; the gull may still steal it.
- Left grabbable on purpose: common digs, ordinary presents, the plain cube run, cooking, fishing, expeditions, chopping tiberium, the wish dragon, pointer stealing, claw line, sparring, archery, naps, sitting, hiding, lanterns, poppers.

## Event plants: the shared rules (built, the golden plant uses them)
- plants.json `"event": true` + `chance` = share of all patches. All together about 1 in 8 (0.125; the user, 2026-12-31, after they had grown to 1 in 5). A new event plant means scaling the others down, not adding on top.
- Once watered it never times out; from another monitor she goes back to it; if its spot stays taken it comes up elsewhere.
- Every event gives something, always.

## The plants
| Plant | What happens | Always gives | Status |
|---|---|---|---|
| Tiberium | spreads along the free taskbar to a set size and stops there; she chops from the outside in, clicks shatter crystals | Drack per crystal, sometimes a crystal | in the game in four kinds (green, blue, each with or without the tree); not seen on screen |
| Cow plant | cake on its tongue, gulp, spits her into a tumble; a click makes it spit sooner (scene) | something it swallowed earlier | **built 2026-12-30** (below) |
| Mandrake | screams when pulled, she is dizzy; with earmuffs on, smug | the root, a new find, and a little Drack | **built 2026-12-30** (below) |
| Smiling sunflower | lets little suns go, one by one; the user clicks them or she gathers them | Drack, a share per sun, and its seeds | **built 2026-12-31** (below) |
| Pea shooter | shoots peas at the pointer, slow enough to dodge | Drack, a share per hit, the rest and peas from its pod | **built 2026-12-31** (below) |
| Beanstalk | she climbs into a cloud and slides down again (scene) | a treasure and Drack, seldom the golden egg | **built 2026-12-31** (below) |
| Piranha plant in a pipe | snaps at her, she bonks it with a forged weapon (scene) | coins from the pipe and what it was hiding | **built 2026-12-31** (below) |
| Dancing flower | she dances with it, or plays for it on an instrument she forged | Drack, a share a verse | **built 2026-12-31** (below) |
| Sleepy poppies | she smells them, sways and naps beside them, dreaming | Drack in her blanket | **built 2026-12-31** (below) |
| Dandelion | she blows it bare; seeds ride the wind and cling to the pointer until it is shaken | Drack, a share a seed, and a wish: the next patch is an event plant | **built 2026-12-31** (below) |
| Bomb flower | she plucks it, is proud of it, notices the fuse and throws it (scene until it has left her hands) | gems from the ground and Drack | **built 2026-12-31** (below) |
| Rootlings (Pikmin nod, the user's idea) | she plucks five little root people, leads them, sends them off; they carry things home | two finds and a big coin | **built 2026-12-31** (below) |

Art: `Art/Pipeline/lily_event_plants.py Art/Work/plants` draws `event_plants_sheet.png`. Own designs that nod to the originals.
Drawn with `Art/Pipeline/lily_relief.py` (six tones, one light, texture: rings, wrinkles, veined torn leaves, crystal faces). The first round, flat shapes in three tones, was rejected as rough and blocky: use this for organic things.
What the references ask for: tiberium = blunt six-sided columns (never spearheads) in round pods of ringed bark, brown above and black below, pods of different sizes, roots arching between them, glowing dust; cow plant = no eyes, leaves flopping over its brow, bell on a strap, thorny S stem on claw roots, udder under the chin, a slice of cake on a thin outstretched tongue, purple in the leaves; mandrake = wrinkled body, root fingers and toes, long torn leaves, berries, small cheeks.

### Tiberium: what the user told about it
- It is organic: deep root networks draw minerals out of the earth and build the crystals from them, which is why they are valuable. So the roots spread first and a new pod comes up where one ends; her lines may say so.
- Stages: mound with glowing cracks, closed pod with a lit slit, opening, full grown.
- Blue tiberium = the rare variant of the event, with a find of its own (`tiberium_blue`) and a better reward.
- It grows to a set number of pods within a fair time, so it looks like a field, never more; then it waits for her like every event plant. There is NO burnt-out stage (it was made up, not in the lore; the user's correction).
- The crystals glow: every pod gleams at random moments of its own (uneven gaps, about 2.5 to 10 s; a fixed beat looked odd to the user), now and then one gleam runs through the whole field; the light in roots and ground flickers, a halo in four steps breathes, motes rise (`Glints`, `alight`, `sparks`). In the game: truly random, thinned by performance mode.
- Roots dig into the taskbar (the user's idea) as an EXTRA layer on top of the surface roots (`deep`, 19 art px deep, grows with the pod); a pulse of light climbs them, then the pod above gleams (subtle, the user's wish: a tint of at most 42 % over the bark, never a flash); on the blossom tree it climbs before each breath of spores. Only on a screen whose taskbar is at the bottom and showing; with the taskbar at the top, at a side or hidden only the surface roots show. Only where no button is under them, clicks go through, and nothing of the event is lost if the taskbar comes in front of them.
- Blossom tree = what makes a bigger field: a tree changed by tiberium, a pulsing bulb that draws breath and lets spores go; where one lands a new pod starts (`Spread` in the art script is the storyboard: three breaths, two spores each, about 11 s in all, sped up for the preview).
- The blossom tree comes in blue too, with a blue field (the same drawing in other colours, `BLUE`; the user takes that liberty with the lore).
- Everything stands on one level bottom row (`Relief.ground`): roots that dipped a row lower made the rest hover.

### Tiberium: how it is built
- plants.json: the crops with a `field` (kind, tree, pods, step, pays, crystal, crystal_chance). Of all patches 2.4 % are tiberium: green field 1.07, green tree 0.54, blue field 0.42, blue tree 0.35 (the user: the blue tree must not be super rare, so it pays less than first planned).
- Most of the harvest is Drack (the user: otherwise she piles up crystals): settled at the watering (`Owed`), shared over the pods, paid pod by pod where it stands; the crystal, if the dice gave one, comes with the last pod.
- `Behavior/Brain.Tiberium.cs` = the field (growth steps, where pods find room, clicks, pay); `Body/FieldWindow.cs` = what it looks like (light, spores, splinters) and, in the same file, `RootsWindow` for the roots in the taskbar, which never takes a click; `Body/FieldArt.cs` = pictures and shader; `Body/BodyController.Chop.cs` = her pickaxe round; art `Art/Pipeline/lily_tiberium.py` (`--sheet`).
- Only a full-grown field takes clicks, and only where something stands. A pod whose place is taken hides; after `move` seconds it is given up (its share goes to the others), and if none can show the field comes up elsewhere.
- Not a scene: she may be picked up at any time, the rest of the field keeps.
- New picture names here must start with `tib` (`BodySprite.Load`, `notFrames`): anything else in her folder ending in `_NN.png` counts as a frame of her body, and her window grows to its size.
- Debug: Plants > a button per kind, "the field full grown now", "a crystal shatters". Test group `tiberium`.
- No taskbar at the bottom = no plants at all at present (`PlantSpot`), so no tiberium either; the surface roots would do there if that rule is ever loosened.

### Rootlings: how they are built (2026-12-31; test group `rootlings`; not seen on screen)
- **The look (the user's reference pictures, 2026-12-31):** the stalk grows smoothly out of the head in the body's own colour, bends back and ends in ONE leaf / a bud / a five-petalled flower; big head on a slim pear of a body, thin limbs, small feet; big eyes that stick out past the sides of the head, grey underneath, no dark rims inside the face (they read as glasses); light from above, the colour falling into deeper, cooler tones down the body, never washed out. Flowers are an open dish in perspective (`bloom`: far petals shorter and behind, near ones larger, a raised middle). **Every kind has its own flower and bud colour** (`PETALS`, `BUDS`, `POLLEN`): carrot white / white, radish violet / plum, beet orange / crimson, parsnip pink / pink, turnip yellow / yellow. Each kind has one odd feature: carrot a pointed nose, radish broad ears and a white lower end, beet big and heavy with stiff hairs, parsnip small with ruby eyes, turnip a pale belly. Root vegetables stay the twist of our own. Approved by the user and in the game. In the ground: the dome of the head looks out of the soil, a straight stalk, an upright leaf / a bud in green sepals / a flat open flower. **Three stages (the user):** leaf, bud, flower; left in the ground they ripen by themselves (`ripen` seconds a step), otherwise one step per delivery; the riper the faster they run. Not built: a rare guest kind (crystal, rock, winged).
- Art `Art/Pipeline/lily_rootlings.py` (`Art/Work/plants --sheet` draws `rootlings.png`): carrot, radish, beet, parsnip, blue turnip; each a silhouette of its own, a leaf / bud / flower on its head. Faces are painted after the clean-up pass, or it eats the eyes.
- `Body/CrewWindow.cs`: all five, what they carry and the number over it, in one window over the ground of the whole screen; let through only where something stands. They move by themselves: jump out, follow in a line, run off the edge, carry home, cheer, dig in. Per frame only while something moves.
- `Behavior/Brain.Rootlings.cs`: phases ground (she plucks them one by one, `Gather`), follow (`BodyController.Lead.cs`: whistle, a stretch out and part of it back, sent off), fetch (three for one find, two for the other, then all five for the coin). A click on one of them makes it jump.
- **What they bring they toss to her (the user's idea):** a find flies over her head, she catches it with raised arms, says her line about it with its rarity's glow behind it, and pockets it; the big coin flies straight into her pouch. The second party waits, load on their heads, until her hands are free (`CrewWindow.Catcher` / `Throw`, `BodyController.ReadyToCatch` / `Reach` / `Caught`, `Brain.OfferLoad`). Hers from the catch on. Only when she is not there to catch it (picked up, busy) do they lay it down: then she gathers it later or the user clicks it.
- **Swinging stalks (the user's wish):** `CrewWindow.Swing`, a spring per stalk: trails behind a runner, whips forward on a stop, nods at steps and landings, and a wandering breeze. The strips hold a row of poses for each of nine bends (`SWAYS`; the sprigs a cell each); nothing is rotated in the game. The strips are loaded only while they are about.
- Not a scene. Settled at the watering, each thing paid as it is taken. Picked up: those in the ground wait, those at her heels wait, those sent off carry on alone. Hidden or full-screen once one is out: all of it is hers at once. Nobody comes: after a while they climb out / set off by themselves, and what lies under something is hers.
- Data: plants.json `crew`; lines `crew_*`; debug: Plants > 'Rootlings: ...'.

### Harvest moon: how it is built (2026-12-31; test group `moon`; not seen on screen)
- plants.json crop with a `moon`: its seeds shine. Watered, a big moon climbs from behind the taskbar for 8 s (deep orange, then pale gold) from the side she is not on, and up to 8 ordinary crops grow under it wherever the taskbar is free, each another kind, what she has little of first. 1 or 2 of each; where only a few fit, each bears more, so it is always at least 8.
- Not a scene. She goes along the row (`Gather`) and what she picks flies to her pouch; a click picks one too. Picked up, the rest waits. The moon stays until all of it is in (at most 120 s); the crops wait as long as it takes.
- The harvest is settled at the watering (`Owed`, stock) and taken off plant by plant. Hidden or something full-screen in front = all of it hers at once. A plant whose place stays taken is simply hers after a minute.
- 0.94 % of all patches (the others were scaled down); in the nights of a real full moon (18 to 6, within a day of it, reckoned offline: `Brain.FullMoonNight`) 8 times as likely, with a line of its own.
- `Body/HarvestMoonWindow.cs` (behind her, clicks go through), `Body/CropRowWindow.cs` (the row), `Behavior/Brain.HarvestMoon.cs`. Art `Art/Pipeline/lily_harvest_moon.py` (`--sheet`). Debug: Plants > Harvest moon (two buttons). Times, share and lines are first picks.

### Bomb flower: how it is built (2026-12-31; test group `bomb`; not seen on screen)
- Art `Art/Pipeline/lily_bomb.py` (`--sheet`): `plant_bomb_flower_*`, `bombbit_*` (ripe = nodding; bomb, warm, hot and white in eight turns; the fire on the wick; blast, crater, clods, bits of gem). Preview: `Art/Work/plants/bomb_flower.gif`.
- `BodyController.Bomb.cs` (`TendPlan.Bomb`): she tugs, it is out (the scene starts), over her head in the `present` pose, the wick catches, a moment later she sees it, panics, throws (the scene ends), ducks, is rocked by the blast. `BombWindow.cs`: the bomb from her hands on, blast, crater, the gems lying about; only a lying gem takes a click.
- `Brain.Bomb.cs`, spec `bomb` in plants.json: 2 gems for her collection and 5 bits of gem that share 100-200 copper, settled at the watering. She gathers them, or the user clicks them. It lands 112-190 art px from her, where nothing is in the way if there is such a place.
- Disturbed: before it is out it waits in the ground; let go of in mid-scene (the settings tick) it drops and goes off by itself; after the throw it needs nobody and she comes back for the gems. Hidden, or something full-screen in front: everything is hers at once.
- The fuse (the user's wish): the wick is drawn in the game (`Curl`, the same points as `CURL` in the script) and burns down in time for the bang, fire, sparks and a thread of smoke at its end; the bomb flashes from the moment it is lit, about once a second at first and 8 times at the end (`FlashRate`), white in its last second.
- The blast knocks a pointer within 76 art px away, only where a practice blow may (`StrayMayHit`). Share of all patches 0.0083; the others were scaled down for it. First picks.

### Dandelion: how it is built (2026-12-31; test group `dandelion`; not seen on screen)
- Art `Art/Pipeline/lily_dandelion.py` (`--sheet`): `plant_dandelion_*`, `clock_<puffs it has had><lean>`, `clockbit_*` (seed, golden wish seed, far ones, puff of air). Preview: `Art/Work/plants/dandelion_blow.gif`.
- `BodyController.Blow.cs`: she stands on the side away from the pointer, so the wind blows toward it; three breaths. Not a scene: picked up, the seeds still on it stay, and she comes back.
- `SeedWindow.cs`: one click-through window over the whole screen, only while seeds fly. About two in three make for the pointer and cling 9-15 s; from the second quick turn to and fro on, each turn shakes one or two off. The pointer is never moved, so it also happens when she is angelic.
- `Brain.Dandelion.cs`, spec `blow` in plants.json: 12 seeds, 170-300 copper in all, an even share a seed where it ends (settled at the watering). Hidden or something full-screen in front: all of it is paid at once.
- The wish: the next patch is an event plant for sure, never another dandelion. Hers from the watering on, saved in settings.cfg [plants] wish. Share of all patches 0.0089. First picks.

### Sleepy poppies: how they are built (2026-12-31)

- `poppies` in plants.json, spec `doze`: she sleeps 45-75 s, then 180-320 copper falls out of her blanket, settled at the watering. Share of all patches 0.0089. First picks.
- They breathe slowly and let a golden dust go; near her it drifts to her nose. A sniff, she sways, and it is an ordinary nap (blanket, plushie, Zzz, rest for her mood) with a dream cloud over her head: every 7 s another find, often one she is saving up for.
- NOT a scene: naps stay grabbable. Woken early (picked up, hidden) she is grumpy as ever and gets nothing yet; the poppies wait and she comes back to sleep. Woken gently by opening the note she gets the coins at once. Afterwards only seed heads are left.
- `Behavior/Brain.Poppies.cs`: the flowers, dust, dream, pay (`PoppiesWoke` takes an ordinary nap's coins and words' place). `Body/BodyController.Doze.cs`: her moves, on top of `Nap`. Dust and dream are drawn in the plant window (`Show.Notes`). Art `Art/Pipeline/lily_poppies.py` (`--sheet`). Debug: Plants > Sleepy poppies (two buttons). Test group `poppies`. NOT seen on screen.

### Dancing flower: how it is built (2026-12-31)

- `dancing_flower` in plants.json, spec `groove`: 4 verses, 180-320 copper in all, an even share a verse, settled at the watering. Share of all patches 0.0089. First picks.
- It sways in its pot to a beat of its own, notes rising, and waits as long as it takes. She dances beside it (one arm up by turns, then both), a hop after each verse, and the flower keeps time by her pictures. With an instrument of her own she plays for it half the time (its own tunes are the verses; never the ocarina's storm). After the last verse it bows and hangs its head, its shades down its nose.
- NOT a scene, unlike the plan: nothing here can go wrong if she is picked up. The flower waits, verses already danced count, and she comes back for those that are left.
- `Behavior/Brain.Groove.cs`: the flower, notes, pay. `Body/BodyController.Dance.cs`: her moves. Art: `Art/Pipeline/lily_dancing_flower.py` (`--sheet`) and her dance `Art/Pipeline/lily_dance.py` (`<dir>` = strip and gif; `--install [item ...]` = her frames and every piece of clothing, sheets in `assets/sprites/items_dance`). Debug: Plants > Dancing flower (three buttons). Test group `groove`.
- There is no sound. NOT seen on screen.

### Piranha plant: how it is built (2026-12-31)

- `piranha` in plants.json, spec `pipe`: 3 bonks shake 160-300 copper out of the pipe together (a share per bonk, the last one all that is left), and one ingredient of `hides` (mushroom, chili) hops out at the end. Share of all patches 0.0089. It only comes up once she has forged a weapon she can hit it with.
- Left alone it comes up, chomps and ducks down again. When she comes it snaps at her and she hops back: up to there she can be picked up and it waits as it was. Then the scene: one of her own weapons, three blows, it lunges into each of them.
- Which blows and how far off she stands is worked out from the attacks themselves (`BodyController.WieldBlows`: the blade's path past the lunging head), so a new weapon needs nothing. It lunges at 51 art px above the ground: lower down, thrusts and short knocks pass over its head. A blow never misses: at the latest it lands at its end.
- `Behavior/Brain.PipePlant.cs`: moods, pictures, bonks, pay. `Body/BodyController.Bonk.cs`: her moves, on top of `Wield`. Art: `Art/Pipeline/lily_piranha.py` (`--sheet`). Debug: Plants > Piranha plant (two buttons). Test group `piranha`. It leaves the pointer alone. NOT seen on screen; pay, chance, speeds and lines are first picks.

### Beanstalk: how it is built (2026-12-31)

- `beanstalk` in plants.json, spec `bean`: 5-9 s up in the cloud, 150-300 copper, one `treasure` find (luck 3) or, with 15 %, `golden_egg` (`"gift": true`: from nowhere else). Share of all patches 0.0089.
- Watered it winds itself up like a spring and waits. She touches it: from there until the find is put away it is a scene. Before the touch a grab leaves it waiting; after it she gets everything whatever happens. Tugged at, she hangs on and the stalk sways.
- `Body/Beanstalk.cs`: the stalk (one long picture pushed up out of the ground) in a window behind hers, the cloud in one in front. `Body/BodyController.Climb.cs`: her moves. `Behavior/Brain.Beanstalk.cs`: prize, lines, window order.
- Her window never leaves the screen: over its top she is drawn further up inside it, and what is in the cloud is cut from the window's region (`BodySprite.SetClimb`). Use it for anything else that takes her off an edge of the screen.
- Her climb is seen from behind (`Art/Pipeline/lily_climb.py`, on `lily_dive.body_back` with arms and legs of its own): `climb` (8 frames) and `climb_down` (2). Clothes: sheets of their own in `assets/sprites/items_climb`. `python Art/Pipeline/lily_climb.py --install [item ...]` draws only these for her and every piece (a minute); the normal build does them too.
- Other art: `Art/Pipeline/lily_beanstalk.py` (`--sheet`). Debug: Plants > Beanstalk (three buttons). Test group `beanstalk`. No wings or halo while she climbs. NOT seen on screen; speeds, pay, chance and lines are first picks.

### Pea shooter: how it is built (2026-12-31)

- `pea_shooter` in plants.json, spec `shoot`: 16 peas in bursts of 1-3 every 2.5-5 s, 140-260 copper, two `peas` (a new ingredient, one of `any_veg`). Share of all patches 0.0089.
- `Behavior/Brain.PeaShooter.cs`. Its head is drawn in 15 directions and follows the pointer (told by the pointer's own move event). A hit bursts and shakes a share loose; it knocks the pointer (0.4 of an arrow's knock) only where practice shots may (`StrayMayHit`: signed, cheeky or gremlin, no streamer mode). What is dodged is in the pod, so nothing is lost.
- It holds its fire while the pointer has lain still for 45 s, with a full-screen program in front, while the note is open, and while Lily holds the pointer. After 10 minutes it is through all the same.
- With a peaceful Lily (angelic, no contract, streamer mode; the user's idea) it leaves the pointer alone: its leaves fling up clay discs and it shoots them out of the air, for the same share per hit; about one in five it misses (`DiscMiss`). Decided anew for each burst (`PeaPeaceful`).
- Peas and discs are `DartWindow` with `Ammo.Pea` / `Ammo.Disc`, pictures `peashooter_pea / _splat / _disc / _shards`. She comes for the pod as for any ripe crop. Not a scene.
- Art `Art/Pipeline/lily_peashooter.py` (`--sheet`). Debug: Plants > Pea shooter (four buttons). Test group `peashooter`. NOT seen on screen; speed, knock, pay and lines are first picks.

### Smiling sunflower: how it is built (2026-12-31)

- `smiling_sunflower` in plants.json (an ordinary `sunflower` crop exists too), spec `sun`: 8 suns, one every 4-8 s, at most 4 lying about, 150-280 copper in all, the last sun big and worth 3 shares, then `sunflower_seeds`. Share of all patches 0.0119.
- `Behavior/Brain.Sunflower.cs`: sway, blink, puffed cheeks, when and where a sun lands, shares. The copper and seeds are settled at the watering (`Owed`); every share is taken off the promise before it is paid, and the rest is paid if the garden is switched off or the program closed. Not a scene: she can be picked up at any time, the suns wait.
- `Body/SunWindow.cs`: the suns (click-through except for the suns, in the air too). The flower itself stands in the plant window. `Body/BodyController.Gather.cs`: she walks from one to the next; meant for anything else that lies about to be picked up.
- Suns land in places a sun's width apart (`SunSpot`), so that one side has room for four beside the edge of the screen.
- Art `Art/Pipeline/lily_sunflower.py` (`--sheet`). Debug: Plants > Sunflower (three buttons). Test group `sunflower`. NOT seen on screen; times, share, pay and lines are first picks.

### Mandrake: how it is built (2026-12-30)
- plants.json crop with a `pull` (`find`, `pays` copper, `muffs` = clothes that keep the scream out); 0.89 % of all patches. It grows like any crop and then sleeps in the ground until she sees to it.
- `Body/BodyController.Pull.cs`: it opens its eyes, three tugs, out and over her head ("present" pose), 3.8 s of screaming with a pause for breath, it falls asleep, shrinks to the small root, into the pouch. Then she sways for 5 s with the dizzy face, or is pleased with herself in earmuffs. A scene from the moment it is out until the root is put away; the swaying is not.
- `Behavior/Brain.Mandrake.cs`: lines, faces, reward. The root (`mandrake_root`) is settled at the watering (`Owed`): cut short before it is out it stays in the ground, after that the root is hers all the same. finds.json `gift` = it is never dug up.
- The scream is drawn as arcs in the plant window (`PlantWindow.Rings`; fewer in performance mode). There is no sound.
- Art `Art/Pipeline/lily_mandrake.py` (`--sheet`). Debug: Plants > Mandrake (two buttons). Test group `mandrake`. NOT seen on screen; times, share and lines are first picks.

## Meteors (built 2026-12-31)
- An event of their own, not a plant; a green or blue one seeds a tiberium field where it lands. See `Design/meteors.md`.

## The cow plant as built (2026-12-30)
- Watered it grows (bud, plant) and holds its cake out to the side she stands on (the other one if there is no room there). It waits as long as it takes and moves if its place stays taken.
- She walks up and reaches; the cake is snatched away. Up to here she can be picked up as ever (then it holds the cake out again).
- The scene is only: lunge, gulp, in its cheeks 9-14 s with her tail sticking out, muffled lines. A click on the plant or a try to pick her up = a knock: it shakes and keeps her 3 s less. Its place being covered makes it spit at once.
- Out she flies: the scene ends first, then `BodyController.SpitOut` = the tumble in the mode `Spit` (grows to full size, no crystal glow). On her feet again the plant burps up the present, which flies over to her; it licks its lips and wilts.
- Always pays, settled at the watering: one proper find (treasure, keepsake, gem, plush, fossil; never junk; luck 3), 60-160 copper, and with 35 % the cake as food. Cut short (hidden, quit, plants switched off, caught in the air) she gets it all the same.
- 0.89 % of all patches. Numbers and lines: plants.json (`cow`, `cow_*`).
- Art `Art/Pipeline/lily_cow.py` (19 poses; `--sheet`): two strips, the whole plant behind her window and only jaws, tongue and skull in front of it, so she goes in between its teeth. Moves in `assets/data/cowplant.json`. Code: `Body/CowPlant.cs`, `BodyController.Swallow.cs`, `Behavior/Brain.CowPlant.cs`. Debug section Plants; test group `cowplant`.
- NOT seen on screen: the order of the three windows, clicks on the plant, the timing.

## After this
- Go through everything else she does and pick the moments that should be scenes (the user's wish).
