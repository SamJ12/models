# Lucia: notes

Source: `Lucia.blend` (Daz Genesis 8.1 figure, ~1 GB, from smoothba.se). Converted with `tools/convert_daz_blend.py` (Blender 5.3 as a Python module).

## Versions

| File | Hair | Triangles | Status |
|---|---|---|---|
| `Lucia.glb` | ponytail from thick ribbons (~1–3 mm), dark hair layer | ~146k | works, hair looks like tape up close |
| `Lucia_v2.glb` | **her real strand hair from the .blend**: ~14k strands kept, drawn 0.5 mm thin, dark matte layer under the dense part so no scalp shows | ~260k | best hair so far; heavier on phones; owner not fully happy yet |

## What the converter does

- **Skeleton**: removes the rig's control/IK bones and constraints, puts the arm/leg bones in Daz order (Bend → Twist), renames the main bones to standard names (Hips, Spine, Chest, LeftUpperArm…), keeps all face/finger bones, adds a 6-bone `hair_pony_*` chain so the app's physics swings the ponytail.
- **Body shape**: bakes the character's look (body/face morphs that were turned on) into the base mesh; clothes are frozen in their fitted shape.
- **Face**: speech shapes `aa ih ou ee oh` are built by posing her own face bones (jaw, lips, tongue) and recording the result; `blink`, `happy`, `angry`, `sad`, `surprised`, `relaxed` come from her face presets.
- **Eyes**: clean whites (the original texture had grey vein marks), iris drawn procedurally (the original iris colour only existed in the Blender material), cornea removed.
- **Eyebrows**: rebuilt from the eyebrow particle hair as thin ribbons.
- **Textures**: shrunk for phones (face/torso 2048, rest 1024 or less), WebP.

## App fix that came with this (companion repo, commit dd12818)

`VRMUtils.combineSkeletons` was scrambling bone assignments on plain .glb models (eyes followed hair bones and floated off the face). It now only runs for real VRM files.

## Tried and dropped (hair)

1. A switched-off mesh hairstyle from the file: wrong hairstyle.
2. Classic hair cards with painted textures: looked like tape.
3. Cards with real rendered hair strips (`tools/bake_hair_atlas.py`): placement by algorithm looked patchy.
4. A painted "hair shell" texture on the scalp: looked like a swim cap.

## Ideas for next time

- A professionally made game-ready ponytail hair asset, fitted to her head, will still beat anything automatic.
- Lighter v2: lower `STRAND_CHILDREN` in the converter (13 now) to trade density for speed.
- Better lip-sync needs more mouth shapes (about 15 visemes) and app support for them.

## Lucia_toon_V1.glb (cel-shaded, painted)

First toon version, built from `Lucia_v2.glb`.

- **Shading**: every material is VRM MToon 1.0 (`VRMC_materials_mtoon`): hard two-tone shading, warm reddish skin shadows, cool jean shadows, thin ink outlines (none on hair strands, eyes, brows). The app sees it as an anime model and uses its anime lighting.
- **Textures**: face, tank top, jeans and shoes repainted with Nano Banana (GTA VI key-art style); torso, arms and legs painted with `tools/paint_skin.py` (Banana refused the body skin). The face is colour-matched to the body. Eyebrows are painted into the face texture, so the old 3D eyebrow mesh is removed.
- **Fixes**: face shapes start at 0 (v2 shipped with every expression at 1.0, which twisted the face in normal viewers). Eyelashes stay a normal material, because a plain .glb in the app never runs MToon's per-frame update and the lash cut-out would break. Skin normal maps and unused vertex data dropped: 32 MB → 20 MB.
- **Rebuild**: `python3 tools/build_toon.py Lucia_v2.glb toon.glb` then `python3 tools/swap_textures.py toon.glb textures/Lucia_toon_V1 Lucia_toon_V1.glb --drop-brows`
- **Sources**: original v2 textures in `textures/Lucia_v2_original/`, painted ones in `textures/Lucia_toon_V1/`.
- **Next**: makeup pass on the face (winged liner, lid shadow, blush, lip colour), softer hairline, comic two-colour lighting shader in the app.

## Lucia_toon_V2.glb

V1 plus:
- **Makeup** (Nano Banana, GTA VI artwork as reference): winged liner, smoky lids, blush. Colour-matched to the body.
- **Chin and lips** (done here): pale chin patch removed, richer rose lips with a gloss highlight.
- **Hairline**: soft dark fade painted into the forehead where the hair cap meets the skin (the centre block of the cap mesh is still hard).
- **Eyes** (`tools/eyes.py`, baked from the eye geometry): warm off-white sclera darker under the upper lid, catchlight and lit lower ring on the iris.
- **Rebuild**: `build_toon.py` → `swap_textures.py toon.glb textures/Lucia_toon_V2 out.glb --drop-brows` → `eyes.py out.glb Lucia_toon_V2.glb`
- **Preview page** `preview/index.html` (three.js + three-vrm): expressions, light presets, and a "Painted key art" light: flat mid tone, cream key and lilac-pink side light only on planes facing them, brush-stroke edges projected from the lights, plum undersides, slowly drifting lights. Not in the app yet.

## Lucia_toon_V3.glb

V2 plus (ideas from Gemini): no ink outline on the face, thinner warm-brown outline on the rest of the skin (`tools/soft_outlines.py`), softer under-eye shadows and blended contour lines in the face texture.
Preview page now has a "Neon rim" light (thin magenta rim left, amber rim right, purple stage with pink/amber glows) and a V2/V3 switch.

## Lucia_toon_V4.glb

V3 plus:
- **Face texture** (`textures/Lucia_toon_V4/01_face.png`): grey cast removed from jaw, lower cheeks, upper lip and chin (it read as stubble); rosier blush placed higher on the cheekbones, soft glow on the cheek apples.
- **Face shape** (`tools/face_shape.py ... 0.5`): jaw slimmed and chin made a touch finer, up to ~2 mm. One smooth deformation field over every mesh, so seams, teeth and earrings stay together; expressions and skinning unchanged. Strength 1.0 (~4 mm) and 1.7 were tried and judged too much.
- **Jiggle**: breast bones (breast_L/R + Breast*) and glute bones (Glute*) are weighted on the skin, tank top and shorts. The app adds breast physics by bone name; glutes need an entry in the app's JIGGLE list.

## Lucia_toon_V5_biggerS.glb

V4 plus an athletic body tweak (`tools/body_shape.py ... 1.0`): glutes slightly rounder and lifted (lower curve raised), upper thighs ~3% fuller, mostly quads and outer sweep. Largest move ~6.5 mm; skin and shorts move together.

## Lucia_toon_V6_chest.glb

V5 plus a slightly fuller, slightly lifted chest (`tools/chest_shape.py ... 2.0`, max ~5.5 mm). Scales softly outward from each breast centre, front only; the tank top is in the same field, so no clipping.

## Lucia_toon_V7_bikini.glb

V6_chest with everything she wears (tank top, jean shorts, shoes, jewellery) **plus a leopard bikini** (top and bottom) as separate pieces on the same skeleton, so the app can toggle each one.

- Bikini from `GTA_6_Mandy_Bikini.blend`, scaled to her, fitted to her body and skinned to her rig. Cups kept as designed.
- Bottom lifted ~2.5 cm at the waist; crotch piece moved in close to the body without stretching the print.
- Bikini texture shrunk to 1024 and its fabric bump map dropped to keep the file small (~22 MB).
- With the tank top or shorts switched on, parts of the bikini show through them: wear one or the other.

## Lucia_toon_V8_bikini.glb (use this instead of V7)

V7 went through a Blender re-export, which dropped her toon (MToon) materials and re-compressed her textures, so she looked different.
V8 is **Lucia_toon_V6_chest.glb byte-for-byte**, with only the two bikini pieces (`Bikini - Top`, `Bikini - Bot`) appended on her existing skeleton. Nothing from V6 was changed.

## Lucia_toon_V9_jiggle.glb

V8_bikini with **~50% more chest jiggle**, built into the model (the app's own jiggle slider still works on top of it).

- The app gives plain .glb models fixed spring settings, so the extra movement comes from her bones and skin: the breast tail bones sit 2x closer to `breast_L`/`breast_R` (the spring swings further), the breast pivots sit 2 cm deeper in the chest (more reach), and the partly-weighted skin around each breast follows the breast bones 2x more (capped at full).
- Body, tank top and bikini top all follow, so clothes move with her.
- Bind matrices were updated, so her rest pose is unchanged (< 0.001 mm).
- Measured with the app's own physics code in a bounce test: chest moves 52.9 mm vs 34.9 mm in V8 (+52%).
- Glutes: the app gives `Glute.*` bones no physics for plain .glb models, so they don't jiggle regardless of the file.
