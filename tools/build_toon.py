"""Lucia_v2.glb -> Lucia_v2_toon.glb : cel-shaded (VRM MToon 1.0 materials) with ink outlines.
Keeps the PBR block as a fallback for viewers that don't know MToon.
usage: python3 build_toon.py IN.glb OUT.glb"""
import sys, copy
from glbtools import read_glb, repack, write_glb

EXT = 'VRMC_materials_mtoon'

# per-material look. shade = colour the texture is multiplied by in shadow (linear RGB)
SKIN = dict(tint=[0.82, 0.68, 0.58], shade=[0.72, 0.46, 0.40], toony=0.93, shift=0.06, rim=[0.22, 0.15, 0.12], rimPow=3.2,
            outline=0.0011, ocol=[0.10, 0.045, 0.035])
LOOK = {
    'Skin_Face':   dict(SKIN, shift=-0.12, outline=0.0008),
    'Skin_Torso':  SKIN, 'Skin_Legs': SKIN, 'Skin_Arms': SKIN,
    'Mouth':       dict(shade=[0.7, 0.5, 0.5], toony=0.6, shift=-0.3),
    'Teeth':       dict(shade=[0.85, 0.8, 0.8], toony=0.5, shift=-0.5),
    'Fingernails': dict(shade=[0.75, 0.55, 0.52], toony=0.9, shift=-0.1),
    'Toenails':    dict(shade=[0.75, 0.55, 0.52], toony=0.9, shift=-0.1),
    'Pupils.001':  dict(shade=[1, 1, 1], toony=0.5, shift=-1.0),
    'Iris':        dict(shade=[0.8, 0.8, 0.85], toony=0.6, shift=-0.6),
    'Sclera':      dict(shade=[0.86, 0.82, 0.86], toony=0.6, shift=-0.6),
    'Eyelashes':   None,   # stays a normal material: plain .glb loading never runs MToon's per-frame update, so its alpha cut-out wouldn't work
    'Eyebrows':    dict(shade=[0.85, 0.8, 0.8], toony=0.6, shift=-0.5),
    'HairCap':     dict(shade=[0.7, 0.6, 0.65], toony=0.9, shift=0.0),
    'Hair.001':    dict(shade=[0.48, 0.40, 0.46], toony=0.88, shift=0.05, rim=[0.16, 0.12, 0.11], rimPow=4.0),
    'braceletchain_0': dict(shade=[0.55, 0.5, 0.55], toony=0.95, outline=0.0004, ocol=[0.05, 0.04, 0.04]),
    'braceletchain_1': dict(shade=[0.55, 0.5, 0.55], toony=0.95, outline=0.0004, ocol=[0.05, 0.04, 0.04]),
    'piercingshoop_0': dict(shade=[0.5, 0.48, 0.5], toony=0.95),
    'ris_tanktopcropped_0': dict(tint=[0.5, 0.5, 0.54], shade=[0.55, 0.52, 0.64], toony=0.94, shift=0.0, rim=[0.12, 0.12, 0.16],
                                 outline=0.0013, ocol=[0.02, 0.02, 0.03]),
    'shortsjeans_0': dict(tint=[0.8, 0.84, 0.94], shade=[0.50, 0.55, 0.78], toony=0.94, shift=0.0, rim=[0.1, 0.12, 0.18],
                          outline=0.0013, ocol=[0.015, 0.02, 0.05]),
    'Shoe_0':      dict(shade=[0.62, 0.62, 0.74], toony=0.95, shift=0.0, rim=[0.12, 0.12, 0.16],
                        outline=0.0015, ocol=[0.03, 0.03, 0.04]),
}

def mtoon(m, s):
    pbr = m.get('pbrMetallicRoughness', {})
    e = {
        'specVersion': '1.0',
        'transparentWithZWrite': False,
        'renderQueueOffsetNumber': 0,
        'shadeColorFactor': s['shade'],
        'shadingShiftFactor': s.get('shift', 0.0),
        'shadingToonyFactor': s['toony'],
        'giEqualizationFactor': 0.9,
        'matcapFactor': [0, 0, 0],
        'parametricRimColorFactor': s.get('rim', [0, 0, 0]),
        'parametricRimFresnelPowerFactor': s.get('rimPow', 5.0),
        'parametricRimLiftFactor': 0.0,
        'rimLightingMixFactor': 1.0,
        'outlineWidthMode': 'worldCoordinates' if s.get('outline') else 'none',
        'outlineWidthFactor': s.get('outline', 0.0),
        'outlineColorFactor': s.get('ocol', [0, 0, 0]),
        'outlineLightingMixFactor': 1.0,
        'uvAnimationScrollXSpeedFactor': 0, 'uvAnimationScrollYSpeedFactor': 0, 'uvAnimationRotationSpeedFactor': 0,
    }
    base = pbr.get('baseColorFactor', [1, 1, 1, 1])[:3]
    e['shadeColorFactor'] = [round(a * c, 5) for a, c in zip(s['shade'], base)]   # shade is absolute in MToon
    if 'baseColorTexture' in pbr:   # shadow keeps the painted detail of the lit side
        e['shadeMultiplyTexture'] = {'index': pbr['baseColorTexture']['index']}
    return e

def main(src, dst):
    j, b = read_glb(src)
    for m in j['materials']:
        s = LOOK[m['name']]
        if s is None: continue
        if 'tint' in s: m['pbrMetallicRoughness']['baseColorFactor'] = s['tint'] + [1]   # her complexion under flat toon light
        m.pop('normalTexture', None)          # skin pores fight the clean two-tone bands; also saves ~25 MB
        m.setdefault('extensions', {})[EXT] = mtoon(m, s)
        p = m['pbrMetallicRoughness']; p['metallicFactor'] = 0; p['roughnessFactor'] = 0.9
    # drop vertex data nothing uses (extra UV sets from Daz, all-white / unused colour sets)
    for me in j['meshes']:
        for p in me['primitives']:
            p['attributes'] = {k: v for k, v in p['attributes'].items()
                               if not (k.startswith('COLOR_') or (k.startswith('TEXCOORD_') and k != 'TEXCOORD_0'))}
    for me in j['meshes']:                    # source file ships with every face shape at 1.0; start neutral
        if 'weights' in me: me['weights'] = [0] * len(me['weights'])
    j['extensionsUsed'] = sorted(set(j.get('extensionsUsed', [])) | {EXT})
    j, b = repack(j, b)
    write_glb(dst, j, b)
    print('wrote', dst, len(b) / 1e6, 'MB bin')

if __name__ == '__main__':
    main(*sys.argv[1:3])
