# Mood and energy (the user's idea, 2026-12-06; nothing built, shape below is a proposal)

## What the user wants
- **Relaxed by what the user does.** Playing a game or actively watching a video relaxes her: she tends to sit down and watch, comments rarely, because it is fun or interesting to her. Non-disruptive things stay possible (digging), best as a reaction to what the user does: a resource-gathering game makes her gather too, with crossover remarks.
- **Typing long prompts interests her** (programming, game development, art). But she is a little impatient: long work focus wears thin and she breaks out to do her own fun things.
- **Boredom.** When the user does nothing that relaxes her she drifts toward being active around the monitors. Idling is the worst: bored enough to cause trouble.
- **Naughty mood.** Tossing her or otherwise being mean pushes her toward naughtiness.
- **Exhaustion.** Activity tires her; chilling builds energy back up (extra energy).
- Later: consumables that boost energy during chill time; a curled-up nap animation (worry: outfits would need many more sprites).

## Proposed shape (to be confirmed)
Three slow numbers in a new `Brain.Mood.cs`, nudged by events she already gets (no polling), rules in a data file `assets/data/mood.json`:
- **interest** 0-1: what holds her attention now (game in front, video playing, typing streak). Decays when it stops; a long unbroken stretch wears it down (impatience).
- **boredom** 0-1: grows with time while interest is low, fastest when the user is idle; falls when she does something or is entertained.
- **energy** 0-1 (+ reserve above 1 from long rests): each action costs by kind (claw line and chases most, a stroll little), sitting and napping refill.
- **naughtiness** 0-1: rough handling (thrown, shaken, spun) adds, decays over minutes; kind handling lowers it.

What they steer (multipliers on chances that exist already): sit chance and sit length, wander pace, climb / hop / claw line chances, remark chances and cooldowns, the mischief urges (`Brain.Mischief.cs`), `DigBoost` (already has the digging-game hook), and a nap when energy is out.
The mischief choice from the contract stays the ceiling: an angelic Lily gets restless, not destructive.

## Decided by the user (2026-12-06)
- **The contract is the ceiling.** Mood and energy only bring balance and variety inside what the ticked clauses and the mischief choice allow.
- **Watching a video** means YouTube in a browser as well as a player such as VLC. Wish: when she can tell which film it is, one short remark on that film (its theme, e.g. an adventure; its main characters or premise), never more than could be guessed from the title and a short summary. No spoilers.
- **Nap:** curled up under a blanket, and the outfit's head piece is simply left off while she naps. Optional: a little sleeping hat that can be switched on and off.
- **Debug-triggered actions skip the energy system**, so testing does not disturb her routine.

## First slice built (2026-12-06)
The four numbers, what feeds them and what they steer, a debug section and a quiet test. How it works and what is left: the project's CLAUDE.md, "Mood and energy". The film remark waits for the chat's search step: title from the window (Clause 3), only the opening summary from Wikipedia (never the plot section), one line from the local model; its own tick on the contract.
