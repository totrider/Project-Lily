# Basic clothes and swatches: plan

Status (2026-12-30): step 1, review sheets only. Nothing here is in the game yet.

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
  colour, while it stacks the item sheets. One drawing serves every swatch in every view; no art per colour.
- 23 swatches so far (`SWATCHES`).
- Clothes that exist already can be made dyeable by saying which of their materials is main and which is trim.

## Steps

1. Review sheets (now).
2. Into the game in default colours: items.json, lily_items.py, back views for the dive, sitting, a self-test.
3. Dyes in the game: colours in the saved outfit (per piece, per outfit), recolouring in `BodySprite.Compose`, undo.
4. Swatch rows in the wardrobe: main and trim under the preview, shown on her at once.
5. Make the plain clothes that exist already dyeable (white tee, loose tee, cap, sneakers, running shorts, kerchief).
6. Basic headgear.

## Rules from the reviews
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
