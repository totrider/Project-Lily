# Meteors

The user's idea (2026-12-30): an event of its own, nothing to do with planting. Something comes down from the sky near her; a second way to
get tiberium, with room for other things. Built 2026-12-31. NOT seen on screen; all times, shares, pay and lines are first picks.

## What happens
1. A light in the meteor's colour twinkles and grows at the upper edge of a screen. She looks up. A soft glow shows where it will land.
2. It comes in at one of five angles (10, 26, 41, 55, 67 degrees off straight down; each is drawn, nothing is turned) from either side with a burning tail and leaves smoke; she ducks. (`MeteorPath`: the line is followed back up as far as any monitor shows it, so a flat one crosses over from the
   monitor beside it; never through her.) The strike: a blast in its colour, earth thrown up, and she is rocked.
   A pointer close by is knocked away only where practice shots may (`StrayMayHit`: signed, cheeky or gremlin, no streamer mode).
3. The rock lies in its crater glowing and cools for 9 s. She walks up, touches it and jumps back: hot!
4. Cold, she cracks it with her pickaxe; clicks crack it too. Every blow pays its share of the Drack. Open, what was in it hops out; she
   catches it and shows it over her head, or the user clicks it.
5. A tiberium one is not cracked: the veins in it light up, roots come out from under the stone, creep off flat along the ground and go down into the taskbar;
   then it breaks open and flings out spores in high arcs, three and a little later the rest, and a crystal pod grows where each lands. Its
   own middle grows up out of the shell until that falls to pieces; the roots stay, now the middle pod's own (`FieldWindow.KeepRoots`; the user: low along the ground, and part
   of the final shape). From the roots on it is a field like any other (`Brain.Tiberium.cs`,
   `_sown`), and its promise has moved over to the plant's.
6. With more than one monitor, `elsewhere` (0.35) of them come down on another one than hers: she only watches, then runs over to it.

## Kinds (`assets/data/meteors.json`, which explains every number)
| id | weight | gives |
|---|---|---|
| stone | 40 | meteorite, 120-240 copper |
| geode | 24 | two gems (luck 2), 60-140 copper |
| tib | 18 | a green tiberium field |
| star | 10 | a star fragment, 200-400 copper; only between 20 and 6 |
| blue | 8 | a blue tiberium field |
| dino | 9 | a dinosaur's egg (below): one find it brings (gem, treasure, ore, fossil or plushie, luck 2), the shell, 80-160 copper |
| egg | 7 | the leathery egg (below): a gem (luck 3), 150-300 copper, 12 % the leaper plushie; 15-35 copper for each of the first three clicks on what jumps out |
| junk | 16 | space junk (below): what the piece is known for and other finds, 90-200 copper |

A new kind = a row there, its pictures in `lily_meteor.py`, its fire colours in `MeteorSky.Tones`.

The meteorite (since 2026-12-31, the user's idea) comes with the stone one and is no longer dug up, boxed or brought home from a trip
(`"sky": true` on a find in finds.json, `Find.Sky`; the shop may still have one). It is a cut piece of the very stone that lands: the same burnt
crust, criss-cross iron inside (`meteorite()` in `lily_meteor.py`). While she saves up for something that takes it the stone kind is twice as
likely (`saving`), since digs cannot turn into it.

## The leathery egg (2026-12-31; the user's idea and story; NOT seen on screen)
A nod to Alien. It comes down like a stone and lies there as an egg, red hot, then cold; now and then something in it stirs.
1. She goes up to it and it opens like a flower: four quarters of its shell, hinged at the rim. Fingers feel about, she leans in.
   (Four knocks from the user open it too, with or without her.)
2. The creature leaps at her face, she bends over backwards, it goes by over her and splats down behind her. **It never gets onto her face.**
3. It acts (the user: it must react to missing): hugs the floor, sure it has her; feels, "?"; eyes go wide; hops round, "!"; rears up to try
   again; she walks up and bends down to it; it shrinks, its fingers run on the spot, and it bolts off the edge of the screen.
4. The coins jump out, and what sticks in the egg is hers as with any other meteor.
- The preview IS the scene: `lily_leathery.py` draws it, `lily_egg_export.py` writes it down as a tape (`assets/data/egg.json`: per 50 ms the
  egg's state, every piece, how she stands and leans). To change it, change `scene()` and export again (about a minute, only if a script changed).
- `EggTape` (the data), `MeteorWindow.Egg.cs` (the egg, and the clock), `LeaperWindow` (the creature; can be clicked from landing to gone),
  `BodyController.Egg.cs` (she follows the tape), `Brain.Egg.cs`. It needs 262 art px of room on her side; else she stands on the other, else
  it lands elsewhere. Drawn for her on its left, mirrored for the right.
- Not a scene: picked up before it opens, it stays shut and she comes back; picked up later, the rest goes on without her and the find waits.
- The plushie (`plush_leaper`) comes in no other way. Debug: Meteors > 'This kind: egg', 'Leathery egg: it opens now'. Test group `meteoregg`.

## The dinosaur egg (2026-12-31; the user's idea; NOT seen on screen, looked at on a hidden desktop)
1. It lands as a plain burning stone. Cracked, the stone falls to pieces and a warm speckled egg stands in the crater, spotted in the colour
   of what is in it.
2. She hops onto it and sits there, 45 s (`warm_seconds`); every click on it is worth 4 s. At 60 % it cracks and jolts under her. Called
   away, it keeps its warmth and she comes back; enough clicks hatch it without her.
3. She hops down and watches: eyes in the dark, the top flies off and lands on its head (not over horns or a crest), it looks about, hops out.
4. She holds the shell up and keeps it (`dino_shell_<id>`, one per kind, `"gift": true`, found nowhere else).
5. It follows her for 2.5 to 4.5 minutes, whatever she does, onto the other monitor too; clicked, it hops. While it is here: no other meteor,
   patch, shop or trip.
6. It has an idea, runs off, comes back with a find in its mouth and tosses it to her (or the user takes it by a click), is glad, trots
   away, looks back once and is gone.
- Six of them: rex 22, longneck 20, threehorn 20, raptor 18, flyer 10, plated 10 (`babies`). Not a scene. Hidden, full-screen or switched off:
  find and shell are hers at once.
- `Brain.Dino.cs` (`DinoPhase`), `NestWindow` (egg, shell and baby; `DinoArt` = dinos.json), `BodyController.Brood.cs`. Art: `lily_dinos.py`
  (drawings, `Pose`), `lily_dino_export.py` (sheets, shells, `assets/data/dinos.json`; `--sheet <file>` to look at them).
- Debug: Meteors > 'Dinosaur egg: with the ... in it', '... on to the next part'. Test group `meteordino`. To film it: `LILY_DINO_SHOTS=<dir>`,
  `LILY_DINO_WHAT=rex,l` with `--selftest --only=meteordino --fixed-fps 25`, real graphics on a hidden desktop (`FilmDino`).

## Space junk (2026-12-31; NOT seen on screen, looked at on a hidden desktop)
Something somebody built: it blinks before it falls and comes down head over heels. Eight pieces (`pieces` in meteors.json: weight, `keep` = what
it is known for, `also` = one find of each of these categories, `luck`). A second one of a `keep` comes only with the chance `again` 0.25.

| Piece | Weight | Blows | What is in it |
|---|---|---|---|
| satellite | 18 | 4 | gold record, ore |
| toolbox | 16 | 4 | lost glove, resource |
| engine | 14 | 3 | two ores (luck 4) |
| capsule | 14 | 4 | cosmonaut bear, keepsake |
| helmet (a sprout in it) | 14 | 3 | keepsake, gem |
| beeper (the first satellite; it still beeps) | 12 | 4 | gem, ore |
| car (red, an empty suit at the wheel) | 10 | 4 | a die, treasure |
| slab (black) | 5 | none | treasure, gem (luck 8) |

- Every blow, hers or a click, knocks a part off; it flies away from her, lies a while and fades. The last one opens it.
- The car: she has to sit on it first (bonnet or boot, about 6 s, a click only jolts it), then the pickaxe.
- The slab is not hot and is never hit. She walks up and stares, it hums, she leans in; she looks away, and it is gone and has left its things.
  Picked up, she comes back to it. Clicks make it hum; four (`knocks`) without her there and it goes.
- Not a scene. Hidden or full-screen: all of it hers at once.
- Turned down by the user: a worried pot plant as a find (removed 2026-12-31). No heart cube either, there is a plushie of it.
- `Brain.Junk.cs`, `MeteorWindow.Junk.cs`, `JunkArt.cs` (= junk.json); a line's name may end in `_<piece>`, then `_<kind>`. Art: `lily_junk.py`
  (the pieces, `<out>` = sheet and story), `lily_junk_export.py` (pictures and junk.json, about 1.5 minutes, only if a script changed), both on
  `lily_solid.py` (solids turned any way, lit once, brought down to pixels: use it for anything built by somebody).
- Debug: Meteors > 'Space junk: the ...'. Test group `meteorjunk`. To film it: `LILY_JUNK_SHOTS=<dir>`, `LILY_JUNK_WHAT=car,l` as for the
  dinosaur egg.

## Rules
- Every 90-180 minutes, on a pause of hers on the ground, while the user has been there in the last 5 minutes. Not with a plant in the ground,
  the shop here, her away, the introduction running or something full-screen in front. While one is here: no new patch, no shop, no trip.
- It lands 100-240 art px from her (or anywhere on the other monitor) where the taskbar is free. No room = tried again after 2 minutes.
- What it gives is settled when the light appears (`Owed`, scene `meteor`) and always paid. Every share comes off the promise first.
- NOT a scene: she can be picked up at any time. It comes down without her, waits, and on a pause she goes back to it (from another monitor or
  a window too). A find in the air drops back to where it lay.
- She is hidden, or something full-screen comes: all of it is hers at once (a tiberium one then leaves no field). Its place is taken by a
  button: out of sight, and after a minute simply hers.
- Switched off on the settings sheet (settings.cfg [meteors] on), beside the plants.

## Code
- `Behavior/Brain.Meteor.cs` (+ `MeteorData`), `Body/MeteorSky.cs` (light, fall, smoke, blast; clicks go through),
  `Body/MeteorWindow.cs` (glow, rock, cracks, loot; can be clicked once cold), `Body/BodyController.Meteor.cs` (`Watch`, `Haul`).
- Shared: `ChopField` for the pickaxe, and `Reach` / `Caught` of the rootlings, which now serve whoever is `CatchOwner`.
- Art `Art/Pipeline/lily_meteor.py` (`<out> --sheet`, `--gif`, `--hatching`). In the tiberium rocks the crystals stand in a glowing cleft (`GROWN`): the
  stone's near lip closes over their feet and veins run on through it (the user: not "plastered on"). The stone uses the bomb flower's blast, the others have their own.
- Debug section 'Meteors' (each kind, hit the rock, dice, status). Test groups `meteor`, `meteorways`, `meteoregg`, `meteordino`, `meteorjunk`.

## Ideas (2026-12-31)
Review sheet of the first three: `python -I Art/Pipeline/lily_meteor_ideas.py <out>` (stills only; the user has not picked yet).
Liked by the user:
- **Dinosaur egg:** built, see above. (`lily_dinos.py <out>` = the review sheet and walks, `lily_dino_scene.py <out> [0-5]` = the story as a preview.)
- **Space junk:** built, see above.
- **Leathery egg:** built, see above.

Suggested, no answer yet: tiny dinosaurs that panic at the light ("not again"), a dinosaur in a glass helmet, a comet of ice, a meteor shower,
a slime one, moon cheese, an empty baby's pod, a small blue troublemaker, black goo, a folding robot, a strange colour, a hammer she cannot
lift but the user can, a sticky rolling ball, a blob that copies things.
