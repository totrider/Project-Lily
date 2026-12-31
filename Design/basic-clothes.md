# Basic clothes and swatches: plan

Status (2026-12-31): steps 1 to 4 done. The 17 pieces are in her wardrobe in their default colours, hers from the start (an item
with no entry among the crafts in finds.json is never locked), and can be dyed there. Next: step 5. NOT seen on screen.

## Goal

Plain everyday clothes she has from the start (no crafting), and colours the user picks for them.

## Pieces (first batch, `Art/Pipeline/lily_basics.py`)

- Tops: ringer tee, striped shirt, hoodie, button-up shirt, camisole, knitted sweater
- Bottoms: jeans, shorts, pleated skirt, long skirt. Top and bottom in one: sundress
- Legs: leggings, knee socks. Feet: canvas shoes, ankle boots. Waist: belt. Neck: bandana
- No headgear yet: a hat needs a drawing for every head angle, so it is a batch of its own.

`python -I Art\Pipeline\lily_basics.py Art\Work\basics` draws `basics_pieces.png`, `basics_outfits.png`,
`basics_swatches.png`, each piece stacked and coloured the way the game would do it.

## How the swatches work

- Every piece has two dyes: main and trim. It is drawn in two marker materials (`dye_a`, `dye_b`) nothing else uses.
- A swatch is four tones (highlight, base, shade, line). The game puts them in place of the marker's four, colour for
  colour, when it reads a piece's sheet (`src/Body/Dyes.cs`, `BodySprite.SheetAt`). One drawing serves every swatch in every view.
- 23 swatches and the two markers: `assets/data/swatches.json`. A piece's default main and trim: `dye` in items.json (and in
  `PIECES`, for the review sheets).
- Older clothes are dyed from the colours they are drawn in: `dye_from` in items.json names the four tones of the cloth and of the
  trim; no redrawing, and undyed they stay exactly as drawn. One entry in `dye` = cloth only, no trim row. Check that nothing else
  on the piece shares those tones.
- `cloths` in swatches.json are colours a piece can be made in but not dyed to (gold); such a piece gets no colour rows.

## Steps

1. Done: review sheets.
2. Done: into the game in default colours, with back views for the bin and the climb (`BACK_BODY`, `BACK_BENT`).
3. Done: dyes in the game. A piece in other colours than it was made in is written `basic_hoodie:berry/black` wherever an item's id
   goes (`Clothes.Dyed`, `Clothes.BaseId`), so outfits, saving, undo and the previews carry its colours along. Code that asks for a
   piece by its id compares `BaseId`. `Brain.SetDye`; each outfit remembers a piece's colours for when it is put back on
   (settings.cfg [outfit] `dyes_<outfit>`).
4. Done: two rows of colours (cloth, trim) under the things (`CharacterWindow.Dyes.cs`), shown on her at once, no sparkle.
5. Done: white tee, loose tee, cap, sneakers, running shorts and kerchief take dyes, and so do her own top and loincloth (teal unless
   dyed). Her own things are listed in an outfit only while dyed; undyed they are what fills the empty slot.
   Two bikinis, hers from the start: white with triangle cups, a halter and solid sides (takes dyes), and gold with gathered cups, an
   opening in the middle, strings crossed at the throat and bows on the hips. Plain swimwear, always fully covering.
6. Basic headgear.

## Rules from the reviews
- A small piece (swimwear) is laid round her with `laid`, not `wrap`, which fills whole rows; in profile the cup is one shape (`_profile`).
- A small piece turns with her as a true rotation: unrolled, whatever is in the middle (an opening, the crotch) gets too wide. Strings in
  front are carried round too.
- A plain top needs a shape of its own from the side and the back: light on the chest, shade under it, a fold at the armpit, a hem
  (`lily_modern.tee_form`, `back_form`). Its back ends at the waist, where the front does.
  The front gets the same (`front_form`; carried round to the turned views), or it looks flat beside the side view. Light = slanted
  patches off the shoulder, never round spots; under the chest one soft shadow right across, the cloth hangs and does not cling.
- Briefs (`brief_masks`) narrow evenly toward where her legs meet, not toward her belly's middle; from the side they go in between her
  legs and never lie on the far leg.
- Her pouch lies over everything: its layer may hold no skin and no lone specks (`tidy_pouch`).
- The bandana lets her whole near horn out, as the caps do; its knot is tied under the horn, on a strip that joins it to the cloth.
- A skirt hangs over her tail: nothing of the tail shows inside the skirt's outline (`skirt()`, and `wrap(loose=True)`).
- Lines of the front design (pockets, fly, creases) are carried round when she turns: `lily_modern.carried`.
- Turning, trousers are lit on both legs: `lily_work.turned_legs`. Only from the side is the far leg in the shade.
- Pleats have the same light and dark edges in every view.
- Stripes run across the sleeve and never line up with the chest's.
- Trousers reach the edge of her thigh and rump, right up to the tail; the dark line there is the cloth's colour, not her red.
- Bands round a leg sit above the knee and go straight across the thigh, the same thickness in every view.
- The bandana turned is as wide as her neck, never over a shoulder.
- What goes round her when she turns is worked out from her hips with the arm taken away: what lies behind her is left out.
- A buckle is a stiff plate: square and upright in every view, only narrower (`lily_modern.buckle`); the strap alone is wrapped.
- A high collar goes round her neck: rounded ends and a lower edge that curves down at her throat, the same height in every view; none
  of her shows between it and the cloth (`rolled_collar`, `nape`).

## Belt over a loincloth (the user's decision, built)
With something in the waist slot a loincloth shows without its own belt and buckle and hangs from the new one; nothing is blocked
or taken off. One more sheet per loincloth, `<id>_hung` (`lily_items.HUNG`), named in items.json as `hung` and swapped in by
`Clothes.Sheets`. A new loincloth of her own cut needs both.
From the side the cloth's edge follows the round of her near thigh right up to the belt (the user: never a square step there).
- The miner's (blue checks) and the smith's (charcoal sleeves, copper lacing) shirts have a cut of their own, never the plain tee's (the user's picks); shaded with the tees' helpers. An apron's back straps belong to the apron, never to the shirt.
- Review sheets show every turn step (all three turned heads), not only the middle one: a collar once vanished between the turn and the side view.
