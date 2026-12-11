"""Put painted textures back into the cel-shaded model.

usage: python3 swap_textures.py Lucia_v2_toon.glb painted_folder/ Lucia_v2_toon_painted.glb [--no-tint]

painted_folder holds PNG/JPG/WEBP files named like the ones in the texture pack (01_face.png, 05_tanktop.png ...).
Any file you leave out keeps the current texture. Each picture is resized to the original texture size, so it's fine
if Nano Banana gave it back at 4K or slightly off-size (it must still be the same layout, just scaled).
--drop-brows: remove the 3D eyebrow mesh (use when brows are painted in the face texture).
--no-tint: drop the colour correction on skin / top / jeans (use it if your painted textures already have the
darker tones you want). Needs: pip install pillow numpy
"""
import sys, os, io, glob
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbtools import read_glb, repack, write_glb, view_bytes

FILES = {'01_face': 'Skin_Face', '02_torso': 'Skin_Torso', '03_arms': 'Skin_Arms', '04_legs': 'Skin_Legs',
         '05_tanktop': 'ris_tanktopcropped_0', '06_shorts_jeans': 'shortsjeans_0', '07_shoes': 'Shoe_0',
         'x_fingernails': 'Fingernails', 'x_toenails': 'Toenails', 'x_iris': 'Iris',
         'x_bracelet_chain': 'braceletchain_0', 'x_bracelet_beads': 'braceletchain_1', 'x_ear_piercing': 'piercingshoop_0',
         'x_mouth': 'Mouth', 'x_teeth': 'Teeth'}

def main(src, folder, dst, no_tint=False, drop_brows=False):
    j, b = read_glb(src)
    mats = {m['name']: m for m in j['materials']}
    def image_of(mat):
        t = j['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]
        return t.get('extensions', {}).get('EXT_texture_webp', {}).get('source', t.get('source'))
    repl = {}
    for path in sorted(glob.glob(os.path.join(folder, '*'))):
        stem = os.path.splitext(os.path.basename(path))[0]
        if stem not in FILES: continue
        mat = mats[FILES[stem]]; ii = image_of(mat)
        old = Image.open(io.BytesIO(view_bytes(j, b, j['images'][ii]['bufferView'])))
        new = Image.open(path)
        # keep the original alpha (cut-outs) if the painted one lost it
        if old.mode == 'RGBA':
            a = old.getchannel('A')
            new = new.convert('RGB').resize(old.size, Image.LANCZOS); new.putalpha(a)
        else:
            new = new.convert('RGB').resize(old.size, Image.LANCZOS)
        buf = io.BytesIO(); new.save(buf, 'WEBP', quality=90, method=4)
        repl[ii] = (buf.getvalue(), 'image/webp')
        print(f'{stem:18s} -> {mat["name"]} ({old.size[0]}x{old.size[1]})')
    if no_tint:
        for m in j['materials']:
            p = m['pbrMetallicRoughness']
            if 'baseColorTexture' not in p or 'baseColorFactor' not in p: continue
            f = p.pop('baseColorFactor')
            e = m.get('extensions', {}).get('VRMC_materials_mtoon')
            if e: e['shadeColorFactor'] = [round(c / max(k, 1e-3), 5) for c, k in zip(e['shadeColorFactor'], f)]
    if drop_brows:   # brows are painted into the face texture: remove the old 3D eyebrow ribbons
        for n in j['nodes']:
            if n.get('name') == 'Eyebrows': n.pop('mesh', None); n.pop('skin', None)
        used = sorted({n['mesh'] for n in j['nodes'] if 'mesh' in n}); mm = {o: i for i, o in enumerate(used)}
        j['meshes'] = [j['meshes'][o] for o in used]
        for n in j['nodes']:
            if 'mesh' in n: n['mesh'] = mm[n['mesh']]
    if not repl: sys.exit('No matching files found (names must be like 01_face.png).')
    j, b = repack(j, b, repl)
    write_glb(dst, j, b)
    print('wrote', dst)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(*args[:3], no_tint='--no-tint' in sys.argv, drop_brows='--drop-brows' in sys.argv)
