# Blonde Blazer: notes

`Blonde_Blazer.vrm` is the version made on 26 Dec 2026 for the Companion beta. Upload it there as a new character.

Source: `Blonde_BlazerV2.9.4.rar` (Blender file, not stored here; keep your own copy). The maker allows edits but not reselling.

## What is in the file

- About 125,700 triangles, 126 bones, T-pose, 8.2 MB. No animations inside.
- Face: 5 moods, blink, 5 mouth sounds, plus separate brow, eye and mouth shapes.
- Physics: hair, cape, chest, glutes.
- On by default: mask, collar with gem, cape, gloves, boots, leotard, white suit.
- Off by default: gym top, gym shorts, glasses.
- Leotard, white suit, gym top and gym shorts only show in the wardrobe when she is marked 18+.

## Changed from the original

- Body mesh is the artist's own shape. A black top and shorts are painted onto the skin texture (2048 px).
- Hair, mouth, eyelashes and shoulder bands have fewer triangles.
- Blender's shaders are replaced with toon materials (MToon).
- Size is set to 1.76 m including hair.

## Known gaps

- Checked standing still in the beta's engine, not dancing or moving.
- Faint specks can show at the seams of the black paint up close.

## Rebuilding

`tools/` has the scripts, run in number order with Python and the `bpy` package. 1 and 2 take the path of the `.blend`, 3 takes the output path. They use fixed folders under `/home/claude/work`, so change those paths first.
