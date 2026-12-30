# Shop: a travelling sign where Drack is spent

Status (2026-12-30): design agreed with the user. Built: steps 1 and 2 (nested saving up; the shop's logic, nothing to see yet).

## The sign
- A small signpost appears now and then on the ground or taskbar, stays 10-15 minutes, then packs up. Never over a
  full-screen program or in the front window's keep-clear middle. Art: design A, the hanging
  coin (the user's pick of six, 2026-12-30; `Art/Pipeline/lily_shop_sign.py <dir>`, `CHOSEN`). Her expedition sign is to be
  redrawn to match it but stay easy to tell apart: the user found the first three
  (`EXPEDITION`) too big and too neat for something that stays up for the whole trip, so there are three smaller, rougher
  ones (`SMALL`, sheet `expedition_small.png`), waiting for a pick. Proposed (the user's idea, not confirmed yet): after some
  seconds it shrinks to half size about its foot, grows back under the pointer, and shows itself for a moment when the sack
  gets something new. Shrinking rather than fading: a faded sign still takes the clicks. All of them have the sack's squares let into the wood, so `SignWindow` has to draw them there instead of above the sign.
- Left click opens the shop sheet (parchment, her purse on it). Right click sends the sign and the shop away.
- Lily walks over, comments, stays a random 8-12 seconds, then gets on with her day. She calls out once more before it
  packs up, and comes back when the shop is opened.

## Stock (made when the sign appears, and saved: reopening or restarting does not change it)
- 6 common / uncommon, 3 rare or better, 1 special (a rare, epic or legendary she has not discovered, if there is one).
- Two slots have a 50% chance each to be something missing for ONE goal, picked at random from what she
  is saving for (only goals that lack something the shop can sell). `Finds.Goals` / `StillToFind` give the lists.
  The thing takes a place in the basket of its own rarity, and rarer ones are less likely when there is a choice.
- One item can be set aside: it is still there at the next visit.
- Never sold: the seven wish orbs (a wish would be for sale). Junk only for a goal, at 20c.
- Weapons and skill capes stay earned only. Legendary finds may be sold (the user, 2026-12-30; this replaces the earlier rule).

| | Price | Stack | Discount chance | Discount |
|---|---|---|---|---|
| common | 60c | 3-8 | 30% | 20-60% |
| uncommon | 1s 60c | 2-4 | 20% | 15-40% |
| rare | 4s | 1-2 | 10% | 10-25% |
| epic | 16s | 1 | 5% | 10-15% |
| legendary | 60s | 1 | 2% | 10% |

First picks; an average dig pays about 30c. Stacks only for materials (gem, ore, resource); everything else is one of a kind.

## Discovered
Three states in the inventory: not found (shadow, "???"), seen in the shop (picture and name, marked as such, without her
notes), and discovered (she has had one). Seeing a thing does not count as discovering it.

## Order
1. Nested saving up and leaning finds: done.
2. Shop logic: done. `assets/data/shop.json` (every number), `Behavior/Shop.cs` (stock, buying, set aside, saved in
   user://shop.json), `Behavior/Brain.Shop.cs` (`OpenShop`, `BuyOffer`, debug), debug section "Shop", test group `shop`.
   Nothing opens a visit by itself yet: how often it comes, its end timer and "seen in the shop" belong to step 3.
3. The sign and the shop sheet, her part in it, debug buttons.
4. A recipe pass: 135 of 206 finds are in no recipe. Many are fine as collectibles; 19 of 33 ores and 7 of 27 gems do nothing yet.

Left out for now: selling her spare finds (it could turn digging into a money machine), a shopkeeper, themed visits.
