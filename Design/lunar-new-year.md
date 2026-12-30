# Chinese New Year

A festival of its own beside the regular New Year: from the eve to the Lantern Festival (day 15). Dates are reckoned offline
(`src/Behavior/LunarYear.cs`, up to 2100). Next: 6 February 2027 (goat), 26 January 2028 (monkey), 13 February 2029 (rooster).

## Decided by the user (2026-12-30)
- A keepsake per animal is a **plushie**, not a figurine: she can sleep with it.
- The **red envelope** is the first thing she does on the day: a gift from her to the user, with a wholesome message inside.
  Coins drop out of it too, and she holds on to those "for you".
- The dragon dance is left for later (hard: a long paper dragon over her while she runs).

## Steps
1. **Built 2026-12-30:** days, the year's animal, lines, party days, cookies, settings switch, debug section. NOT seen on screen; lines and numbers are first picks.
2. Outfits: **the user picked three (2026-12-30): A festive dress, B two pieces, D lion dancer** (C, the padded jacket, stays a draft).
   Front views in `Art/Pipeline/lily_lunar.py`; every view: step 6.
   A's sleeves are part of the dress, cut from her own shoulders (the user: separate sleeve pieces looked plastered on); keep that in
   every view. Cloth deeper than her skin, edged with gold; no white fur on red without gold (it says Santa).
   Days (agreed): A on the eve and New Year's Day, B on days 2 and 3, D at the Lantern Festival. 14 February stays Valentine's.
3. **Built 2026-12-30: the red envelope and the 12 plushies.** NOT seen on screen; the plushies, letters and the 888 copper are first picks.
   - `Brain.Envelope.cs`, words and numbers in lunar.json `envelope`: on New Year's Day, once somebody is at the computer, before the
     first popper; under a signed contract, once a year (user://envelope.cfg). A missed day is made up for until the Lantern Festival;
     cut short before the letter is out, she tries again. Coins drop out, she reads the letter, then the year's plushie comes out.
   - Plushies `plush_year_<animal>` (`Art/Pipeline/lily_zodiac.py`; small ones for the nap in `lily_nap_plush.py`), envelope and letter
     `lily_envelope.py`. `"gift": true` in finds.json = never dug up, boxed, cubed or stolen.
   - **The other eleven are sold by the travelling shop, only while the festival is on (the user, 2026-12-30):** `Brain.Shop.Lunar.cs`,
     lunar.json `shop`: two a visit that she has not got yet, 888 copper each (what the envelope holds; first picks), in the places of two
     fine things. Never this year's own. When the festival ends they leave the shelf, one set aside too. Tested in group `lunar`.
4. **Built 2026-12-30: flying paper lanterns.** NOT seen on screen; numbers and lines are first picks.
   - `Brain.Lanterns.cs`, lunar.json `lanterns`: one every 20-45 minutes of the festival, let go by her (`PropPlan.Release`: she lifts it and
     opens her hand) or drifting by; from 18:00 on the Lantern Festival a flock of 32 behind her own, again every 50-80 minutes. If she is
     busy for five minutes it goes up without her. Signed contract, somebody there, nothing full screen in front (one that comes to the front ends it).
   - `Body/LanternWindow.cs`: one click-through window (a column, or the whole screen for the flock), drawn 30 times a second at most;
     performance mode thins the flock. Art `Art/Pipeline/lily_lantern.py ../../assets/ui`, then `--import`. Hers is the only one with her claw print.
5. **Built 2026-12-30: dumplings.** NOT seen on screen; numbers and lines are first picks.
   - A dish of the frying pan all year (cooking.json: flour, egg, and any vegetable, mushroom or fillet), buff "a nose for treasure". Art in `lily_plants_more.py`.
   - `Brain.Dumplings.cs`, lunar.json `dumplings`: eating them, from the pan or her stash, she bites on a coin 15 % of the time (8-28 copper), during the
     festival half the time (58-88). She is six times likelier to pick them when she cooks then.
6. **Built 2026-12-30: the three outfits.** NOT seen on screen; names and lines are first picks.
   - 14 pieces in every view, `Art/Pipeline/lily_lunar_items.py` (`SETS` = what each outfit is made of; the lucky knot on her tail is in all three).
     Nothing to craft: they are simply hers, and can be mixed in the wardrobe like any other.
   - **Turn and side views: details keep their shape (the user, 2026-12-30: V's had become flat lines, things went missing).** `wrap()` lays on
     plain cloth only; collar, clasps, opening, branch, belt and pendant are placed point by point round her (`Round`), mirrored when she faces
     right. On a review sheet, flip the `walkp_` / `swingbodyp_` frames: they are stored facing left, so her pouch looks to be on the wrong hip.
   - outfits.json `lunar_eve` (A), `lunar_days` (B), `lunar_lanterns` (D); the date rule `lunar: [first, last]` is read by `Outfits.cs`
     and reckoned by `LunarYear.cs`. The festival's switch on the settings sheet covers them. Tested in group `outfits`.

## How step 1 works
- `assets/data/lunar.json`: cookies and fortunes (festival ones and two per animal), how much likelier the festival's lines are.
- references.json: a season may have `lunar: [first, last]` (days from New Year's Day); an entry may have `animal` ("goat",
  "!dragon"), with or without a season, so the year's animal also comes up now and then the rest of the year. Running gag
  `wrong_year`: it should be the year of the dragon (it is in 2036, with lines of its own).
- `{animal}` and `{dragon_years}` work in any line she says (`Brain.FillYear`).
- party.json: an occasion may go by `seasons` and have its own confetti `colours`. The first turn of the party timer is a popper;
  after that also cookies she opens for the user, and only cookies on the days between the party days.
- Debug section "Chinese New Year": pretend a day or an animal's year (`Brain.DebugDate` moves her whole calendar, nothing is saved).
- Test group `lunar` (the envelope too).
