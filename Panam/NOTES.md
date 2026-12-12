# Panam: notes

## Files

| File | Status |
|---|---|
| `panam_v4_fixed.vrm` | VRM 1.0 (exported from Blender). Clothing overlays renamed so the app's clothing toggles hide them with their piece. |

## What was fixed

Each clothing mesh has one main fabric material plus see-through overlay materials (`dec_*`) for stitches, stickers/prints and the zipper. The overlay names did not say which piece they belonged to, so hiding the jacket left its prints and lines floating.

Every overlay material now starts with its piece's name, for example:

- Jacket: `Jacket_dec_stitches1.003`, `Jacket_dec_stickers.002`, `Jacket_dec_stickers2.001`, `Jacket_dec_zipper1.001`
- Belt: `Belt_dec_stickers.001`, `Belt_dec_stitches1.001`
- Gloves, leotard, Pants, Shoes: `<Piece>_dec_stitches1.00x`

Geometry, textures, rig, expressions and spring bones were not changed.

## If a toggle still leaves overlays behind

Bake the overlay materials into the piece's own texture in Blender so each piece is a single material.
