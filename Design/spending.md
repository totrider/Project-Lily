# Spending Drack, and a home for Lily

Status (2026-12-30): ideas from a talk with the user; nothing is built. First comes the shop's sign and sheet (`shop.md`).

## Why
By the time her skills are at the top she has most things crafted and plenty of every resource, while her income has
almost tripled (`drack.json`, `scavenging`). Money then needs something the finds, the cube and the shop's materials do not
give.

The user's test for every idea: it must offer something that cannot be had another way, or it is only a less reliable shop.
And it should not pay out more Drack than it takes.

## Bought clothes (the user likes this; the nearest one)
- Simple, generic clothes that are bought, not crafted: easy to get early on. The crafted ones stay the special ones.
- A dye selector is built in as part of being generic. Crafted, earned and seasonal clothes keep their own colours.
- How it fits what is there: an item's sheet holds only a handful of colours (4 to 9 in three that were looked at) and her
  frames are put together from the layers when her clothes change (`BodySprite.Outfit.cs`), so a dye can be a swap of
  colours at that point: no new pictures per colour. Draw these items in ramps kept for it (one for the cloth, perhaps one
  for the trim), so skin, buckles and outlines are not caught. The separate arm pieces and the wardrobe's previews need it too.
- The chosen colour belongs to the piece in an outfit, so two outfits can wear the same shirt in different colours.
- Open: which clothes, prices, whether colours are free once the piece is bought, a fixed row of colours or free choice.

## Her home (the user's idea, for later)
- A window of its own, apart from the Character window. The difference: she can go in and use what is placed there. A
  little playspace for her.
- Opened and closed as the user sees fit; it can fill a whole second monitor.
- The view can be moved about, so the whole scene need not be in sight at once. That gives her more room to walk and
  explore without taking up more of the screen.
- Furniture and decorations would be a lasting use for Drack, and her finds and plushies could be on show.
- Open: is she either on the desktop or at home, and how does she cross over (a door, a burrow in the ground)? What does
  she do in there when the window is closed? One long room, several rooms, or outdoors too? Her moves are written for the
  desktop (screens, window edges), so the first step is a small trial: one plain room, she walks in, wanders, walks out.

## Still looking for their own thing
- **Gambling** (a slot machine or the like): only with prizes that cannot be had elsewhere, for instance a set of its own.
  Play money only.
- **Funded expeditions:** the same, only with things that no ordinary trip brings home. A trip also pays Drack, which feeds
  the problem; a paid one would have to leave the coins out.
- **Treats and outings:** moments that are bought. The user likes them, but they must not go stale after the first time: they need
  to leave something behind or be different each time (a keepsake or picture for the home, a different turn of events
  on each visit, her mood lifted for the day).
