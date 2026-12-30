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
