# Lily: base sprite v2 (locked 2026-12-29; v1 2026-12-01)

v2 parts her legs: the inner side of each thigh is drawn in, the outer silhouette is as in v1. `Lily_Base_v1.png` is kept for comparison.

File: `Art/Base/Lily_Base_v2.png` (72x128, front-facing, static). Generator: `Art/Pipeline/lily_base2.py` (the chosen option in each group below is the default; the other ideas stay in the code where noted). Reference: `assets/reference/player model reference.blend` (the user's model; git-ignored, never public).

| Part | Choice |
|---|---|
| Head | scale 1.0 ("middle" head), rounded jaw, short chin, broad muzzle pad |
| Horns | merged into the skull, lie along the top and lean out 1 to 2 px, faceted (dark inner side, light outer edge, ridge) |
| Spines | two hard points per side, pointing back; the lower one smaller |
| Eyes | E1 wing-liner lashes (thick lid line, short upward wing, no lower lashes), I4 iris: smaller, pushed to the inner corner, white on the outer side, one highlight |
| Chest | C3: teal bandeau with leather cross harness and a gem ring |
| Waist | L3: low V belt clipped to the hips, short teal panel under the buckle, hips bare |
| Pouch | P1: narrow side pouch with a curved flap and gem, drawn in front of the belt, hanging off her right hip |
| Arms | A1b: single smooth curve per arm, deltoid merged into the torso, side-profile hand (cream palm edge, two thin claws, thumb claw), slight curl, shorter hand; the two arms differ slightly |
| Tail | T2: dips low behind the leg, then flicks up and out |
| Feet | W1: shin, ankle and foot one silhouette, three toes, blunt dark nails facing the camera, nothing under the nails; S2: feet 2 px apart, lower legs angle out slightly |
| Body | hourglass, cream band, thick thighs tapering to slim ankles, parted below the crotch, dark scale patches on thighs and shoulders |

Other ideas that were tried and dropped are listed in the generator (loincloth L1/L2, pouch P2/P3, arm poses A1/A2/A3, tail T1/T3, chest C0/C1/C2, eyes E0/E2/E3/E4, irises I0 to I3, feet S0/S3/SM, head scale variants).

Known leftovers on the base: the cream band is mostly hidden by the chest piece; the lower legs are a little stubby; the left hand is partly hidden by the pouch.

## Scale markings (reference from the user, 2026-12-29)
Flaky patches: a loose cluster of separate, irregular angular plates with skin showing between them, dark brown-red, denser toward the outer edge and trailing off. On both outer shoulders and high on both outer hips. Chosen 2026-12-29: small dark angular flakes, packed along the top of the shoulder and thinning downward, and on the upper hip right under the belt, wrapping the outer side (not the thigh or knee). Built into the generators 2026-12-29 (`Art/Pipeline/lily_scales.py`): front, side, three-quarter, sitting and the separate near arms; the dive's back view and the nap still have their older marks.

## Neck (drawn 2026-12-29)

One neck shape in every view, drawn by the author over a mock-up (`Art/Base/Lily_Neck_Edit.png`): the chin is closed by its own line, the neck is slim and flares into the chest, the tan stays on the front of the throat and narrows as she turns. `Art/Pipeline/lily_neck.py` stamps the neck area in the front, turn and side generators; brows and spines from the same drawing are in the approved head images, and the profile head sits 3 px further back.

## Front body by hand (2026-12-31)

The front body, its arms and hands were redone on stills and approved: evened shape, rounder bust, tan along hips and inner
thighs, tapering thighs, slim hands (gripping, propped, open palm). `Art/Pipeline/lily_body2.py` puts it into every
front-facing frame, from `Art/Base/Lily_Front_Body_Approved.png` and `Lily_Hang_Arms_Approved.png`. It is behind a switch,
off by default: `LILY_BODY=2` in the environment turns it on for a run. It stays off until the side and turn views match and
the clothes fit it; then `ON` in that file is set for good. With it off every frame is as before.

### Tail, hip scales and rear view (approved on stills, 2026-12-31; not in the generators yet)

- Front tail: the author's own drawing (`Art/Base/Lily_Front_Tail_Edit.png`, 19x19, top left at frame pixel (66,92)), on the
  whole figure in `Lily_Front_Body_2.png`. It is the rear tail seen from the other side; the pale underside thins out almost
  to the tip. The front tail wag has to follow this shape.
- Rear view: `Art/Base/Lily_Rear_Body_Approved.png`. The original rear tail with its tip shaped like the front one's and no
  dark marks down it, the original darkened spots on the back of the head, no thumbs. From behind her hips and thighs lie in
  front of her hands; belts and waistbands pass above the root of the tail. The fold under each cheek is a wide soft
  shadow with its crease in the skin's deep tone, never the outline's colour. `Lily_Rear_Body_No_Tail.png` is the same figure
  with the tail left out.
- Hip scales, in front, side and rear: one large plate against the outer hip that wraps round it, smaller slanted chips
  breaking away from it, a one-pixel line of skin between them. No round dots or plus shapes. Alike on both hips. The
  shoulder scales stay as they were.
- Still open: the side view's tail hangs straight, without the upturned tip.
