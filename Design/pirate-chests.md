# Fat-jawed fish, a shipwreck and chests on the line (2026-12-31): IN THE GAME, not seen on screen

The user's wish: fish and chests that nod to a pirate game (Sea of Thieves), and something from how its chests behave. Their decision:
chests are loot at EVERY water, open like loot boxes, and some of them have an extra trick.
Art: `Art/Pipeline/lily_pirate_sea.py <out>` = review sheets; its `write_parts` is called by `lily_waters.py`. Originals; names never the game's.

- **Ten fish**, seven at waters she had, three (tusker, wrecklamp, splashjack) at the new seventeenth water `wreck` (`lily_ponds.wreck`), fillet `fillet_wreck`.
- **Chests** (`chests` in `assets/data/fishing.json`, `src/Behavior/Brain.Chests.cs`): 7 % of the bites, any water, likelier at waters a chest `likes`.
  The chest IS its rarity (captain's = legendary). A dead weight on the rod; she sets it down beside her, packs up, lifts it and opens it through
  `Brain.BeginBox` (the ordinary loot box, no digging experience). Promised (`Owed`) the moment it is out of the water: whatever happens then, she gets it.
- **Curses** (`src/Body/BodyController.Chest.cs`, tears, water, steam and notes in `ChestFx.cs`), before it opens, over her head, a scene (a press is no grab):
  - sorrow weeps: stroke it with the pointer or click it. Comforted = one thing more. Left alone 9 s it stops, and she nearly slips in the puddle.
  - rage heats up: each click throws water on it. Cooled = one thing more. After about 8 s it goes off: she is thrown, everything in it flies about
    (its own `BombWindow`, `Burst`, `bombbit_airblast_*`), to be clicked or gathered by her; after 90 s it is simply hers.
  - tipsy sings and she sways; a click makes it hiccup. It always opens.
- Debug: Fishing > 'A chest on the line'. Test groups `seachest`, `fishing`. Looked at through the hidden filming (`LILY_FISH_WHAT`
  "rod,line,bobber,seachest_rage[,touch]", see gear-slots.md). Chances, numbers and lines are first picks.
- Not done: the same chests as looks for boxes she digs up; bait (left out: more fuss than fun in a companion).
