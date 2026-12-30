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

## Event plants: the shared rules (built, the golden plant uses them)
- plants.json `"event": true` + `chance` = share of all patches. All together about 1 in 10.
- Once watered it never times out; from another monitor she goes back to it; if its spot stays taken it comes up elsewhere.
- Every event gives something, always.

## The plants
| Plant | What happens | Always gives | Status |
|---|---|---|---|
| Tiberium | spreads along the free taskbar to a set size and stops there; she chops from the outside in, clicks shatter crystals | Drack per crystal + the crystal | art redrawn after the user's references, for review |
| Cow plant | cake on its tongue, gulp, spits her into a tumble; a click makes it spit sooner (scene) | something it swallowed earlier | art redrawn after the user's references, for review |
| Mandrake | screams when pulled, she is dizzy; with earmuffs on, smug | the root, a new find | art redrawn after the user's references, for review |
| Sunflower / pea shooter | drops little suns / shoots at the pointer | Drack / peas | idea |
| Beanstalk | she climbs off the top and comes back (scene) | treasure, seldom something golden | idea, needs climbing art |
| Piranha plant in a pipe | snaps at her, she bonks it with a forged weapon | coins from the pipe | idea |
| Dancing flower | she dances or plays an instrument | Drack | idea |
| Sleepy poppies | she naps on the spot | coins in the blanket | idea |
| Dandelion | seeds cling to the pointer | next patch is an event plant | idea |
| Bomb flower | she notices the fuse and throws it | gems from the ground | idea |
| Little carrot people (Pikmin nod) | she pulls up a row of sprouts, they follow her and carry things home | what they carry | idea (the user's, for later) |

Art: `Art/Pipeline/lily_event_plants.py Art/Work/plants` draws `event_plants_sheet.png`. Own designs that nod to the originals.
Drawn with `Art/Pipeline/lily_relief.py` (six tones, one light, texture: rings, wrinkles, veined torn leaves, crystal faces). The first round, flat shapes in three tones, was rejected as rough and blocky: use this for organic things.
What the references ask for: tiberium = blunt six-sided columns (never spearheads) in round pods of ringed bark, brown above and black below, pods of different sizes, roots arching between them, glowing dust; cow plant = no eyes, leaves flopping over its brow, bell on a strap, thorny S stem on claw roots, udder under the chin, a slice of cake on a thin outstretched tongue, purple in the leaves; mandrake = wrinkled body, root fingers and toes, long torn leaves, berries, small cheeks.

### Tiberium: what the user told about it
- It is organic: deep root networks draw minerals out of the earth and build the crystals from them, which is why they are valuable. So the roots spread first and a new pod comes up where one ends; her lines may say so.
- Stages: mound with glowing cracks, closed pod with a lit slit, opening, full grown.
- Blue tiberium = the rare variant of the event (drawn; needs a find of its own and a better reward).
- It grows to a set number of pods within a fair time, so it looks like a field, never more; then it waits for her like every event plant. There is NO burnt-out stage (it was made up, not in the lore; the user's correction).
- The crystals glow: every pod gleams at random moments of its own (uneven gaps, about 2.5 to 10 s; a fixed beat looked odd to the user), now and then one gleam runs through the whole field; the light in roots and ground flickers, a halo in four steps breathes, motes rise (`Glints`, `alight`, `sparks`). In the game: truly random, thinned by performance mode.
- Roots dig into the taskbar (the user's idea) as an EXTRA layer on top of the surface roots (`deep`, 19 art px deep, grows with the pod); a pulse of light climbs them, then the pod above gleams (subtle, the user's wish: a tint of at most 42 % over the bark, never a flash); on the blossom tree it climbs before each breath of spores. Only on a screen whose taskbar is at the bottom and showing; with the taskbar at the top, at a side or hidden only the surface roots show. Only where no button is under them, clicks go through, and nothing of the event is lost if the taskbar comes in front of them.
- Blossom tree = what makes a bigger field: a tree changed by tiberium, a pulsing bulb that draws breath and lets spores go; where one lands a new pod starts (`Spread` in the art script is the storyboard: three breaths, two spores each, about 11 s in all, sped up for the preview).
- The blossom tree comes in blue too, with a blue field (the same drawing in other colours, `BLUE`; the user takes that liberty with the lore).
- Everything stands on one level bottom row (`Relief.ground`): roots that dipped a row lower made the rest hover.

## After this
- Go through everything else she does and pick the moments that should be scenes (the user's wish).
