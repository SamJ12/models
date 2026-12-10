# Real hair strands rendered in Cycles (Principled Hair BSDF, her melanin values) into a 4-strip hair-card atlas
import bpy, sys, numpy as np, mathutils
out = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; D = bpy.data
S.render.engine = 'CYCLES'; S.cycles.samples = 64; S.cycles.use_denoising = False; S.render.film_transparent = True
S.cycles.max_bounces = 8; S.cycles.transparent_max_bounces = 64
S.render.resolution_x = 256; S.render.resolution_y = 1024
wld = D.worlds.new('w'); S.world = wld; wld.use_nodes = True; wld.node_tree.nodes['Background'].inputs[1].default_value = 0.25
cam = D.objects.new('cam', D.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.12; cam.location = (0, 0, 1)
for pos, size, en in [((0.25, 0.25, 0.35), 0.3, 6.0), ((-0.3, -0.1, 0.2), 0.6, 2.0)]:
    L = D.objects.new('l', D.lights.new('l', 'AREA')); L.data.energy = en; L.data.size = size; S.collection.objects.link(L)
    L.location = pos; L.rotation_euler = (-mathutils.Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
hm = D.materials.new('hair'); hm.use_nodes = True; nt = hm.node_tree
for n in list(nt.nodes):
    if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb.parametrization = 'MELANIN'
hb.inputs['Melanin'].default_value = 0.88; hb.inputs['Melanin Redness'].default_value = 0.35; hb.inputs['Roughness'].default_value = 0.25
hb.inputs['Random Color'].default_value = 0.2
nt.links.new(hb.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
rng = np.random.default_rng(1)
tiles = []
for k, (n, width, clumps, taper) in enumerate([(900, 0.024, 3, 0.55), (700, 0.020, 2, 0.75), (1100, 0.026, 5, 0.4), (450, 0.016, 1, 0.85)]):
    for o in list(S.objects):
        if o.type == 'CURVES': D.objects.remove(o, do_unlink=True)
    NP = 24
    hc = D.hair_curves.new('h'); hc.add_curves([NP] * n)
    pos = np.zeros((n, NP, 3), np.float32)
    cx = rng.uniform(-width / 2, width / 2, clumps)
    for i in range(n):
        x0 = rng.uniform(-width / 2, width / 2); L = 0.115 * rng.uniform(0.78, 1.0)
        c = cx[np.argmin(np.abs(cx - x0))]
        t = np.linspace(0, 1, NP)
        x = x0 + (c - x0) * taper * t ** 1.3 + 0.0008 * np.sin(t * rng.uniform(4, 9) + rng.uniform(0, 6)) + rng.normal(0, 0.0002, NP).cumsum() * 0.3
        y = 0.058 - L * t; z = rng.uniform(-0.002, 0.002) + 0 * t
        pos[i] = np.stack([x, y, np.full(NP, z[0] if np.ndim(z) else z)], 1)
    hc.attributes['position'].data.foreach_set('vector', pos.ravel())
    rad = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    rr = np.broadcast_to(np.linspace(0.00007, 0.000025, NP), (n, NP)).astype(np.float32)
    rad.data.foreach_set('value', rr.ravel())
    ob = D.objects.new('h', hc); S.collection.objects.link(ob); hc.materials.append(hm)
    S.render.filepath = f'/tmp/strip{k}.png'; bpy.ops.render.render(write_still=True); tiles.append(f'/tmp/strip{k}.png')
from PIL import Image
atlas = Image.new('RGBA', (1024, 1024))
for k, t in enumerate(tiles): atlas.paste(Image.open(t), (k * 256, 0))
atlas.save(out); print('ATLAS', out)
