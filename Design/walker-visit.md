# The walking machine's visit (rare event, plan)

Written 2026-12-31 at the user's request; the user: "your plan stands as written". **The short visit is in the game since 2026-12-31 (below); NOT seen on screen.** The machine's look and moves: `Design/walker.md`. Every
number is a first pick. "Latch" is a working name, not confirmed.

## In the game: the short visit (2026-12-31)
Arrival, sync, race, gift, goodbye (how long it takes is not timed). Not in it: the other games, the ride, climbing, the toy, its memory.
- `Behavior/Brain.Walker.cs`: the visit is one story of steps (`RunWalker`), each waiting for the machine (`It`) and for her (`She`). Cut off by
  a grab or anything else, it waits (`WaitForHer`, `patience_seconds`) and the step starts over; what is done is not done twice. Too long:
  it leaves her things and goes. The find and each spit of coins are taken off the promise before they are handed over.
- `Body/WalkerWindow.cs`: the machine. `Play`, `FaceFront` / `FaceSide`, `RollTo` / `WalkTo` / `RollAway`, `Toss`, `Ring`; right = mirrored. Its
  pictures are in memory only while it is here. `Body/BodyController.Walker.cs`: her part (`BeginVisit`, `VisitWalk`, `VisitReach`, `VisitWave`...).
- Pictures: `Art/Pipeline/lily_chest_export.py assets/sprites/walker` (a sheet per move + `walker.json`; `make_sprites.ps1` runs it, it draws only
  when a `lily_chest` script has changed). Numbers and lines: `assets/data/walker.json`. **A new move = one row in `clips()` there.**
- The race goes to the side with more room; no room = no race. By mischief: angelic mostly lets her win, a gremlin starts early.
- No room beside her = tried again at a later pause. Carried to another monitor she walks back to it (it does not follow her).
- Watch for: the hand-over of the find, the ring of light, whether the two bubbles overlap, the length of it all, clicks beside it.

## In short
A small walking chest with one great eye rolls in, copies a bit of Lily's personality (slightly wrong), plays with her for about ten
minutes, takes her for a ride up a window, gives her what it dug up and rolls off. Next time it remembers something from this visit.

## When it comes
- Every 6 to 12 days, the first one after 3 days. The next date is saved, so restarting neither brings it sooner nor loses it.
- Then it waits for a good moment: she is on the ground on a pause, the user was there in the last 5 minutes, nothing is full-screen in
  front, no shop, event plant or meteor is here, she is not on a trip or in the introduction. While it is here none of those start.
- It needs free ground to stand on, about 300 px beside her. No room = tried again after 2 minutes.
- A tick on the settings sheet switches it off, like the plants and meteors.

## The visit, start to end (about 10 minutes)
| | What happens | Length |
|---|---|---|
| 1. Arrival | A rumble; Lily looks toward it. It rolls in fast over the screen's edge, brakes in dust beside her, wheels in. Both stare. It hides its eye behind its hands, peeks, waves | 10 s |
| 2. Sync | It holds out a hand, she puts hers on it, the emerald on its tail and its eye pulse together. Its ears copy hers. First words, in her manner of speaking | 10 s |
| 3. Play | Two or three games from the list below, with pauses in which it trots after her and asks questions | 5-7 min |
| 4. The ride | The lid opens, she climbs into the cockpit. Off along the ground, up a window, a look round from the top, down again | 1 min |
| 5. The gift | It rummages, holds something up in both hands and gives it to her; the coins come out of its snout | 15 s |
| 6. Goodbye | It dances (below), waves, wheels out, off the way it came. She waves, and has a line about it a little later | 20 s |

It never leaves without the gift and the goodbye, unless it is cut short (see Rules).

## Games
Drawn by weight, never the same twice in one visit.
| Game | What happens | Drawings |
|---|---|---|
| Race | Side by side to the far end of the ground. It wins on wheels, or stops short to let her win | have: roll, walk |
| Copycat | She does something of hers (jumps, shakes, shows a find); it does it a beat late and a little wrong | front moods, a few new poses |
| Fetch | She throws a find of hers; it rolls after it and brings it back in both hands | roll; new: carrying from the side |
| Hide and seek | It climbs a window and ducks behind the top edge, only its eye looks over. She searches, then finds it | have: climb; new: eye over the edge |
| Dance | The calm sway or the crab rave, she beside it | have: both dances |
| Pointer game | It follows the pointer with its eye and bats at it. As a gremlin it tries to catch it and misses | new: batting arm |

## Its mind, borrowed from her
- Taken over at the sync: the contract's mischief choice (which stays the ceiling), her mood of the moment, her last find, a weapon she
  forged, her digging level. All of it is known already; nothing new is read about the user.
- **A little wrong** is the joke: it is proud of the wrong thing ("I also have a level. it is Tuesday."), copies her sayings with a
  word swapped, thinks the taskbar is a pet.
- Curious and new to the world: it asks, she answers as the big sister. Written lines in pairs, never from the chat model.
- Angelic: helpful, polite, picks up after her. Cheeky: teases, cheats at races. Gremlin: wants to steal the pointer and is bad at it.
- It has a bubble of its own. The two take turns; neither talks over a line that is still being read.
- **It remembers one thing** per visit (who won, what she threw, what it got wrong) and brings it up next time.
- Silent before the contract is signed; it still comes, plays and gives.

## What the user can do
- Point at it: the eye follows. Click it: it waves, giggles or puffs smoke. A click during hide and seek gives it away.
- Pick Lily up: always possible, except during the ride. It looks up at her and waits; put down, they carry on.
- It cannot be picked up: too heavy. It holds on to the pointer for a moment and lets go (only where mischief may touch the pointer).
- Right-click it: "Goodbye for today". It gives its gift, waves and leaves.

## What it gives
- 400 to 800 copper, more than a meteor since it comes far more rarely, and one find of rare or better.
- On the first visit also a keepsake: a small wind-up toy of itself, never dug up (`"gift": true` in finds.json), not in the shop.
- Settled when it arrives and always paid (`Owed`), also when the visit is cut short.

## Rules
- Only the ride is a scene (she cannot be picked up). The user's tick for grabbing in scenes ends the ride: it sets her down.
- Lily is hidden, or something full-screen comes: the machine is gone at once and everything it owed is hers.
- The window it climbs is moved, closed or covered: it lets go, drops to the ground on its feet, looks offended. With her aboard too.
- It climbs only a window with about 150 px free beside it, whose side and top edge are not covered, with room for it above. None = the
  ride stays on the ground, with a jump at the end. Never on a typing field, and it keeps clear of the front window's middle as she does.
- Several monitors: it stays on hers. If she is carried to another one, it rolls over after her.
- Performance mode: fewer dust puffs, no air streaks.

## How it would be built
- `Behavior/Brain.Walker.cs` (when, order of the visit, lines, memory), `Body/WalkerWindow.cs` (the machine: a window of its own that catches
  clicks, following the window region rule), `Body/BodyController.Walker.cs` (her part: race, throw, getting in and out),
  `assets/data/walker.json` (times, games, pay, lines).
- Its frames are drawn beforehand by the scripts, not posed in the game: one set per move, loaded when it is due and let go afterwards.
- **The climb must be cut up first:** now it is one film for one window height. Needed: rearing up at the wall, a repeating climb, over the edge,
  and the same downwards. The repeating part then runs as often as the window is high; the rest is taken up by a shorter last step.
- Debug section 'Walking machine': let it come, each game, the ride, the gift, send it away. Test group `walker`.

## Drawings
Done 2026-12-31, awaiting the user's look (`Design/walker.md`): turning, faces in motion, handing over the gift, the sync. **The short
visit has all its drawings.** Still missing for later:
1. Climb in pieces, and climbing down.
2. The ride: lid open and Lily in the cockpit from the side (now only from the front), getting in and out.
3. Carrying something from the side, the rest of the games' poses, and the toy.

## Order of work, each needing the user's go-ahead
1. **A short visit:** done, see above.
2. **Climbing and the ride:** drawings 1 and 2.
3. **The other games** and the toy.
4. **Memory of the last visit** and more lines.

## Decided (my suggestions; the user let them stand, 2026-12-31)
- Name: Latch.
- How often: every 6 to 12 days. More often makes it a pet, not an event.
- Which dance when: calm sway as a game, crab rave as the goodbye.
- Its arms are longer in the dances than in the stills: pistons that slide out, so both are right.
- Can it be picked up? No, too heavy; that keeps it different from Lily.
