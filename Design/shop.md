# Shop: a travelling sign where Drack is spent

Status (2026-12-30): design agreed with the user. Built: steps 1 to 3 (nested saving up, the shop's logic, and the shop itself: sign, sheet, her visits). Not seen on a real screen yet.

## The sign
- A small signpost appears now and then on the ground or taskbar, stays 10-15 minutes, then packs up. Never over a
  full-screen program or in the front window's keep-clear middle. Art: design A, the hanging
  coin (the user's pick of six, 2026-12-30; `Art/Pipeline/lily_shop_sign.py <dir>`, `CHOSEN`). Her expedition sign was
  redrawn to match it (the user's pick: number 5, one torn arrow, her claw print from the coin on its tip; `small_one`).
- The shop sign rests like the expedition sign (the user's wish, 2026-12-30): after a while it shrinks about its foot and
  turns see-through, and the pointer brings it back; two ticks and a size slider of its own on the settings sheet, apart
  from the expedition sign's. Take the behaviour from `SignWindow.cs` / `SignRest.cs` (share it, do not copy it). A left click on it at rest only
  brings it back; a right click sends it away at any size.
- She has to be home (agreed 2026-12-30): no shop sign appears while she is out on an expedition (a visit that is due waits
  until she is back), and she does not set out while the shop is here.
- Nothing the user does by chance costs a visit: it only comes while they are about (input in the last two minutes), the sign
  waits out of sight under a full-screen program or while she is hidden and then stays at least five more minutes, once the
  shop is open it stays until the user leaves it (below), and picking her up on her way to it only holds her up.
- It comes every 90-150 minutes (the first time after 20). First picks.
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

## First looks at what was bought
Buying skips the words she has for a thing when she digs it up, so they come later (the user's idea, 2026-12-31). In a quiet
moment after the shop has gone she takes it out of her pouch, says her piece and puts it back.
- Only kinds she never had before, once each however many were bought; a second diamond gets nothing (the user's decision).
- At most five per visit, the rarest first; the first after 2-5 minutes, then one every 5-10. First picks (shop.json `looks`).
- It waits while the user is away or something is full screen, and keeps its place if she is picked up before she has spoken.
- Dropped if the thing is used up meanwhile, or if she gets another one some other way (she has had her say then).
- Joke and festival things are left out: they have their line at the counter.

## Order
1. Nested saving up and leaning finds: done.
2. Shop logic: done. `assets/data/shop.json` (every number), `Behavior/Shop.cs` (stock, buying, set aside, saved in
   user://shop.json), `Behavior/Brain.Shop.cs` (`OpenShop`, `BuyOffer`, debug), debug section "Shop", test group `shop`.
3. The sign, the sheet, her visits, "seen in the shop": done. `Body/RestingSign.cs` (shared with the expedition sign),
   `Body/ShopSignWindow.cs`, `Body/BodyController.Shop.cs` (where it can stand), `Behavior/Brain.Shop.Visit.cs` (the clock and her
   part), `App/ShopWindow.cs` (the shop from the inside), `Collection.Seen`.
   The first version was a parchment list; the user found it bland. Since 2026-12-30 it is a wooden market stall
   (`Art/Pipeline/lily_shop_stall.py` writes the layers and `shop_stall.json`): six pedestals with red cloth, a glass case, a
   pillar for the special one, price tags, the details on the counter. The user's decisions: her purse top right as in the
   inventory, shown by her own bag (`assets/ui/purse.png`, used in the inventory too) instead of words; the
   kind of a thing as its inventory icon instead of a word; no time limit once it is open: the cross (or Escape) asks "Leave the
   shop?", and yes ends the visit. The sign alone still packs up after 10-15 minutes if nobody opens it. What moves
   (`ShopWindow.Life.cs`): awning, light rays, glint, twinkles, hops, bought things fly into her bag; performance mode thins it.
4. A recipe pass: 135 of 206 finds are in no recipe. Many are fine as collectibles; 19 of 33 ores and 7 of 27 gems do nothing yet.

Left out for now: selling her spare finds (it could turn digging into a money machine), a shopkeeper, themed visits.
