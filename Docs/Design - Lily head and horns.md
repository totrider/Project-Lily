# Lily: head, horns and spines (art notes)

Sources: the daki cover head, the wide character sheet, and **the user's reference model in `assets/reference` (the correct head and body reference; render with `Art/Pipeline/render_reference.py`)**. The earlier head renders taken from the animated game model (`render_kobold_head.py`) were the wrong head and had no spines: ignore them.

## What the reference model shows (2026-12-01)
- Head is small and narrow in front view (about 1/7 of body height), skull sloping up from a broad muzzle pad; eyes set at the upper sides, almond-shaped, green.
- Horns: thick cones from the upper back of the skull, rising up and out in front view (cat-ear-like), sweeping back in profile.
- Spines: two hard points on each side of the head at cheek height behind the eye, pointing out and back (small lower one, larger upper one).
- Throat: cream starts under the muzzle with pointed corners at the jaw, widening into a broad cream band over chest and belly, continuing to the tail underside.
- Body: tall hourglass, narrow waist, wide hips and thick thighs tapering to slim shins, clawed feet, thin long tail.

## Skull
- Wedge-shaped: the crown rises behind the eyes and slopes back; cheeks and jaw taper to a short, slightly upturned muzzle with a small nose bump.
- Wide smile with a few small teeth; cream lower jaw that continues down the throat into the cream chest.
- Large green eyes set forward, thick dark upper lashes with an outward flick.

## Horns (red, merged into the skull)
- They grow out of the upper back of the skull, from the temples, not from the top of the forehead. No ring, socket or seam: same red, same scale texture, same shading as the head, so the base is a continuous swell.
- Front view: they rise from the upper corners of the skull going up and slightly outward. Profile (daki, right panel): a long sweep back and up. The reference model has the same shape in black and longer.
- Length about 0.6 to 0.8 of the head height in the sprite; tip is sharp. A glossy highlight streak runs along the upper edge (daki), nothing else decorates them.
- In the sprite: draw head and horns as ONE shape (single outline and shading pass), then add the highlight streak.

## Spines (not soft ears)
- Hard pointed spines at the sides of the head, part of the skull/jaw outline: one larger spine pointing out and slightly back at about eye level, one smaller spine below it on the cheek. The daki cover shows the same pair, with a notch between them.
- Same red as the head, cream only as a thin inner edge if at all. They are bone-like points, not floppy ears: no rounded tips, no separate outline from the head.

## Colors
Scales bright red (`d9432e` family), cream/tan belly, palms and soles (`f6d8bb` family), emerald eyes, dark claws, dark brown angular scale patches on shoulders and thighs (daki), white freckles on the cheeks. Horns are red in Lily (black in the reference model).
