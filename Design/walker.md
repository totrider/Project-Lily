# The walking machine (rare event, idea)

The user's idea (2026-12-31), from pictures of the spider-like tanks of Ghost in the Shell (kept privately: Cyber agent and
walker, walker 1-5): a rare event with a sentient little machine, Lily-themed, that takes over some of her personality while it
is here. The user sees it as a **spider / crab, not a beetle** (the first proposal, dropped), that climbs walls and rolls on wheels
in its feet. NOTHING BUILT; the rest is a proposal awaiting the user's go-ahead.

## Look: a machine of our own, made after her
**Now: the chest spider** (2026-12-31, twelfth round, awaiting the user's review): `python -I Art\Pipeline\lily_chest_spider.py
Art\Work\walker` -> `chest_spider_sheet.png`, stills only. The user: the one-block body read as "crab bot"; a front head and a
rear body like a spider's are wanted back.
- **Head** in front, small: the one great eye on the outside, moving ears, snout, both arms (hands must meet). **No tube or long waist between the parts
  (the user's rule, ninth round)**: the chest sits right against the back of the head, only a thin dark joint shows, and the near legs
  share one hub where the two meet.
  **Rear body**: the big plated treasure chest with teal straps, brass rim and emerald lock, her cockpit inside; its lid tips back
  behind the seat like a hood, so the head and eye stay where they are. Four high arched legs, a tail with an emerald.
- Still a creature of our own: the rear stays a chest (not a smooth pod), the eye a dragon's, the front a snout.
- **The tail is the backbone (the user's idea, tenth round):** one keel in a smooth curve from the hub under the head, beneath the chest
  and out behind (`KEEL`, tan plates underneath, brass clamp on the strap, emerald at the end). The chest's lower back corner is cut to lie on
  it and its lid slopes to the back, so it is no even capsule. Shy: the chest sinks behind the head.
- **Tail: the gentle S is the default (the user's pick, 2026-12-31)**, in both views (`KEEL`, `FRONT_TAIL`). The other shapes (sweep, tall S,
  low S, curl) are in `lily_chest_tails.py` -> `chest_tails_sheet.png`; they could become moods.
- **Tail in motion, awaiting the user's look:** they want it animated if it also works from the front. `python -I
  Art\Pipeline\lily_chest_motion.py Art\Work\walker` -> `chest_tail_motion.gif`: side and front on the same beat, calm and happy
  (`sway()`: a wave running out to the tip; the part under the chest never moves). From the front it sways beside the chest, above the
  far knee, and does not cross behind the chest to the other side.
- **Two dances (the user's idea, the crab rave; they want both used):** `python -I Art\Pipeline\lily_chest_rave.py Art\Work\walker` ->
  `chest_rave.gif` and `chest_sway.gif`, each alone and with Lily aboard, 125 beats a minute.
  **Rave** (big): it rears up on stretched legs and throws both claws in the air (one straight up, one up and out), crashes almost to
  the floor with both claws down on it (one reaching out to the side), up again, then down on the other side; up and down = one beat.
  **Calm sway** (slower, the very first go, kept exactly as it was): it sways to one side per beat with both claws in the air, pumping
  in turn. A quick side-to-side shuffle in between was not wanted and is out.
  Feet stay planted, knees are worked out per frame (`step()`). The arms are drawn longer than in the stills (pistons or longer for
  good: not decided). When it dances which one in the event is not decided.
- **Chest details (awaiting the user's look):** from the front it narrows down to the keel (`TAPER`), as the side view's does; rivets on
  the straps, a plate joint in the lid, and from the side a small service hatch and air vents. The dances wear it too.
- **Walk from the side (awaiting the user's look):** `python -I Art\Pipeline\lily_chest_walk.py Art\Work\walker` -> `chest_walk.gif`. 16 frames
  at 50 ms, 24 art px of ground per cycle (60 px a second in the game). Crossed pairs of legs take turns, a foot stands still on the
  ground while it carries, at least two feet are always down; body bob, tail and ear trail, a blink. The script checks sliding and
  knees that jump. `side(feet=, bob=, ...)` poses any step, so climbing and running can use it.
- **Fast roll (awaiting the user's look; the user: wheels at the leg tips, before climbing):** `python -I Art\Pipeline\lily_chest_roll.py
  Art\Work\walker` -> `chest_roll.gif`, large and at game size crossing the picture. A wheel drops out of every foot while its claws
  fold up over it as a mudguard (`leg(roll=)`), it crouches, launches nose up with dust, rolls low with tail and ears streaming, brakes
  nose down, wheels in. Full speed 9 art px a frame at 40 ms = 450 px a second in the game (the walk: 60). A knee always bends to the
  side it bends at rest (`leg_pose`), so it cannot flip. The user: "looks good".
- **Climbing (awaiting the user's look):** `python -I Art\Pipeline\lily_chest_climb.py Art\Work\walker` -> `chest_climb.gif`: up to a
  window, front feet on its side, up, over the edge, stands on top. The body is the side drawing turned as one piece about its hub; each
  foot grips its own spot and only leaves it to step (`plan`), at least two always hold. The step settings (`STEP`) were found by trying
  many: after changing the path or the legs run it with `--search` (45 s) and put the result in; `--plan` prints the checks only. The
  tail curls up by itself near the ground. Not drawn: climbing down, wheels on a wall, crossing to the window's other side.
- Side view: the head overlaps the front of the chest; the machine stays short.

**Before it: the walking strongbox** (rounds two to seven, one block; its parts are still used): `python -I Art\Pipeline\lily_strongbox.py
Art\Work\walker` -> `strongbox_sheet.png`. An original design; nothing in the game yet. Suggested name: **Latch** (not confirmed).
- The user's review of the crabs: Hoarder was closest but too crab-like; metal plates in her orange red as the main colour, with
  her teal, emerald, dark claws and tan as accents.
- The chest IS the body. It looks out from under its own lid, and the lid shows its mood: ajar = curious, wide open with its
  hoard showing = excited, shut and sunk on its legs with two glimmers in the crack = shy.
- Four plated legs that bend like hers with three dark claws, no pincers; her horns on the lid, two small fangs, freckles, tan
  belly plates, teal straps and rim, an emerald lock, a plated tail with an emerald at its end.
- Third round, after the user's review ("closer"; the arms, the big lens and the spout between the arms are what they love in the
  originals): the jobs are kept, in forms of our own. Two plated arms with teal cuffs and three-clawed hands (wave, cheer, hide its
  eye); ONE great emerald dragon's eye with a slit under the lid; a stubby dragon's snout between the arms that sniffs, puffs
  smoke and spits out coins. Not a pink lens, not a gun: pink lens + gun + arms on a red body would be the original's design.
- Fourth round: **the eye sits on the OUTSIDE (the user's rule; never inside the chest again)**: one great emerald dragon's eye bulging
  from the front of the lid like a chameleon's, in a plated socket with armoured eyelids of its own (`eye(look, upper, lower)`: it
  can look about, blink, squint). The chest lid now only opens to show the hoard. This replaces "looks out from under its own
  lid" above. The snout is narrower.
- Fifth round (the user: no to the horns, and the underside looked flat): **no horns**; two small plated ears, teal inside, on hinges
  that move with its mood (pricked, one cocked, drooping). The lower half is a round-bellied hull with tan belly plates.
- Sixth round (the user: the inside should be a **cockpit**, not a hoard): the lid rises on two struts, so the eye stays in view; inside
  tan padding, a quilted teal seat, brass gauges, two levers with emerald knobs, a cabin of our own. Lily sits in it at her own size
  (`lily_seated`, her standing frame's head and shoulders). This replaces the hoard above; gifts come from the snout.
  The front legs stand further out, so the belly shows.
- Seventh round (the user: the arms stood too wide apart to hold something with both hands): the shoulders sit on the hull's front in
  dark sockets, 38 px apart instead of 58; new pose `holding`, a big gem in both hands. Any later view must let the hands meet.
- Dropped: the three crabs in brass and copper (`lily_walker.py`, `walker_sheet.png`).

## Moving about
- Trots on its four legs; in a hurry it shuts the lid, tucks its legs in and slides along the taskbar on its belly plate.
- **Climbs** the screen's side edges and the sides of windows with its claws, hangs from a top edge, lets itself down on a cord.
- Lily rides inside, in the cockpit, and steers with the levers; what it gives her comes out of its snout.

## A mind of its own, borrowed from her
- On arrival it plugs its tail into her pouch or touches her horns and "syncs": from then on it has her traits, a little wrong.
- It follows the contract's mischief choice, which stays the ceiling: angelic = helpful and polite; cheeky = teases, races the
  pointer; gremlin = wants to steal it too and is bad at it.
- It takes over her mood of the moment (bored, tired, naughty), her love of shiny things and her latest finds.
- It is new to the world: asks her naive questions, repeats her words a beat late, is proud of learning a thing. Short
  written lines in a bubble of its own; Lily answers as the big sister.

## What could happen
1. It climbs in over the screen's edge, looks round, spots her. The sync.
2. They play: a race along the taskbar, copying her moves, hide and seek behind a window, fetching a coin.
3. She rides it, along the ground and up a window's side.
4. It hands her what it dug up and leaves the way it came. Next time it remembers one thing from this visit.
Rare: a few times a month at most. In her agent outfit it salutes her.

## Fits what is there
- What it gives is promised at the start (`Owed.cs`), as with the meteors. Only the ride would be a scene.
- Window edges and their moves are known (`IDesktopSensor`); walking up a side is new. The seated pose exists (`sitA` / `sitB`).

## Steps, each needing the user's go-ahead
1. A static sheet (tenth round drawn, to be reviewed). 2. Walk, roll, climb, faces. 3. Visit, sync and lines. 4. Play. 5. The ride.
