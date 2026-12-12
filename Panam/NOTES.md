# Panam: notes

## Files

| File | Status |
|---|---|
| `panam_v4_fixed.vrm` | VRM 1.0 (exported from Blender). Clothing overlays renamed so the app's clothing toggles hide them with their piece. |
| `panam_v6.vrm` | v4_fixed plus: leotard and jeans no longer clip into the body. |
| `panam_v7.vrm` | v6 plus breast and glute jiggle physics. |
| `panam_v8.vrm` | Same as v7 with jiggle about 50% stronger. |
| `panam_v9_bouncy_0.98.vrm` | **Use this one.** Jiggle about 40% stronger than v8. |

## What was fixed

Each clothing mesh has one main fabric material plus see-through overlay materials (`dec_*`) for stitches, stickers/prints and the zipper. The overlay names did not say which piece they belonged to, so hiding the jacket left its prints and lines floating.

Every overlay material now starts with its piece's name, for example:

- Jacket: `Jacket_dec_stitches1.003`, `Jacket_dec_stickers.002`, `Jacket_dec_stickers2.001`, `Jacket_dec_zipper1.001`
- Belt: `Belt_dec_stickers.001`, `Belt_dec_stitches1.001`
- Gloves, leotard, Pants, Shoes: `<Piece>_dec_stitches1.00x`

Geometry, textures, rig, expressions and spring bones were not changed.

## v6: clipping fixes

- **Leotard**: was sunk up to ~3 cm into the body (mostly back and hips), so skin showed through and it looked torn. Pushed out to sit 3 mm off the skin; its stitch overlay moved with it.
- **Jeans**: skin poked through at the back pockets, hips and knee pads. Pushed out to sit 4.5 mm off the skin and at least 1.5 mm over the leotard; stitch overlay moved with it. Belt/harness still sits on top.
- Checked in the standing pose; deep bends in the app may still show a little skin.
- The shoulder straps ending on the upper back is how the model was made (the jacket normally covers it), not clipping.

## If a toggle still leaves overlays behind

Bake the overlay materials into the piece's own texture in Blender so each piece is a single material.

## v7: jiggle physics

Added four jiggle bones, named like Lucia's so the app treats them the same: `breast_L`, `breast_R` (on `DEF-spine.003`) and `Glute.l`, `Glute.r` (on `DEF-spine`), each with a `_end` tip bone.

- Each has a VRM spring (`VRMC_springBone`): breasts stiffness 0.6 / drag 0.3, glutes stiffness 0.8 / drag 0.4, no gravity, so the rest pose is unchanged.
- Body, leotard, jacket, pants and belt vertices over the chest and seat follow the new bones with a soft falloff, so clothes move with the body.
- Everything else from v6 is untouched; the old skin weights were kept and the new ones added beside them.

## v8: stronger jiggle

Same bones as v7, built again from v6 with looser springs so the app's maximum setting goes further:

- Breasts: stiffness 0.6 -> 0.35, drag 0.3 -> 0.18. Glutes: stiffness 0.8 -> 0.5, drag 0.4 -> 0.25.
- Bone influence 0.85 -> 0.97, reach about 13% wider.
- Measured peak swing in a bounce test: ~50% more than v7. Rest pose still unchanged.

## v9: bounciest (0.98)

Same bones again, looser springs: breasts stiffness 0.22 / drag 0.12, glutes stiffness 0.32 / drag 0.17.

Bounciness = peak breast swing in the same bounce test, in radians from rest (finer sampling than the v8 note):

| Version | Bounciness |
|---|---|
| v7 | ~0.39 |
| v8 | 0.70 |
| v9 | 0.98 |
