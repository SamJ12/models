"""Softer ink: no outline on the face, thin warm-brown outline on the rest of the skin. usage: IN.glb OUT.glb"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbtools import read_glb, write_glb
j, b = read_glb(sys.argv[1])
for m in j['materials']:
    e = m.get('extensions', {}).get('VRMC_materials_mtoon')
    if not e: continue
    if m['name'] == 'Skin_Face':
        e['outlineWidthMode'] = 'none'; e['outlineWidthFactor'] = 0
    elif m['name'].startswith('Skin_'):
        e['outlineWidthFactor'] = 0.0006; e['outlineColorFactor'] = [0.24, 0.11, 0.08]
write_glb(sys.argv[2], j, b)
