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
