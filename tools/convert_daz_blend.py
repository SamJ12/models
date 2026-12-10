import bpy, sys, numpy as np, os
src, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src, load_ui=False)
D = bpy.data; S = bpy.context.scene
arm = D.objects['Female Rig']
arm.data.pose_position = 'REST'

KEEP = ['Base female', 'Base_Teeth', 'Base_Eyes', 'braceletchain_',
        'ris_tanktopcropped', 'piercingshoop_', 'shortsjeans_', 'Shoe.L', 'Shoe.R']
CLOTHES = ['braceletchain_', 'ris_tanktopcropped', 'piercingshoop_', 'shortsjeans_', 'Shoe.L', 'Shoe.R']

# --- 0. remove drivers everywhere (pose-driven correctives can't live in glTF)
def kill_drivers(idb):
    ad = getattr(idb, 'animation_data', None)
    if ad:
        for d in list(ad.drivers): ad.drivers.remove(d)
        ad.action = None

# --- 1. clothes: freeze shape (surface deform + body-fit keys) while everything is still intact
dg = bpy.context.evaluated_depsgraph_get()
for n in CLOTHES:
    o = D.objects[n]
    for m in o.modifiers:
        if m.type == 'SUBSURF': m.show_viewport = False
dg.update()
frozen = {}
for n in CLOTHES:
    o = D.objects[n]
    ev = o.evaluated_get(dg)
    frozen[n] = D.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    print('froze', n, len(frozen[n].vertices), len(o.data.vertices))

# --- 1b. eyebrows are particle hair (can't go into glTF): rebuild them as thin ribbons
eb = D.objects['eyebrow.s']; ebe = eb.evaluated_get(dg); ps = ebe.particle_systems[0]
steps = ps.settings.display_step; npts = 2 ** steps + 1
verts, faces = [], []
import mathutils
fwd = mathutils.Vector((0, -1, 0))
SEG = 5; npart = len(ps.particles); print('brow strands', npart, 'points', npts)
for i in range(0, npart, max(1, npart // 1100)):
    pts = [ps.co_hair(ebe, particle_no=i, step=round(k * (npts - 1) / SEG)) for k in range(SEG + 1)]
    if (pts[-1] - pts[0]).length < 1e-4: continue
    base = len(verts)
    n_ = len(pts)
    for k, c in enumerate(pts):
        d = (pts[min(k + 1, n_ - 1)] - pts[max(k - 1, 0)]).normalized()
        w = d.cross(fwd).normalized() * 0.0005 * (1 - 0.8 * k / (n_ - 1))
        verts += [c - w, c + w]
    for k in range(n_ - 1):
        a = base + 2 * k; faces.append((a, a + 1, a + 3, a + 2))
bm_ = D.meshes.new('Eyebrows'); bm_.from_pydata(verts, [], faces); bm_.update()
brows = D.objects.new('Eyebrows', bm_); S.collection.objects.link(brows)
g = brows.vertex_groups.new(name='head'); g.add(range(len(verts)), 1.0, 'REPLACE')
brows.modifiers.new('Armature', 'ARMATURE').object = arm
brows.parent = arm; brows.matrix_parent_inverse = arm.matrix_world.inverted()
print('brows', len(faces), 'quads')
KEEP.append('Eyebrows')
# --- 1c. her real hair (strand hair on the 'head' scalp, a curly slicked-back ponytail) as hair-card ribbons
hobj = D.objects['head']
for m in hobj.modifiers:
    if m.type == 'PARTICLE_SYSTEM': m.particle_system.settings.child_percent = 12
dg.update(); he = hobj.evaluated_get(dg)
hc = mathutils.Vector((0, 0.0, 1.70))   # middle of the skull (world, z up, -y forward)
hv, hf, huv, hsys = [], [], [], []
def _low(ps):
    n = 2 ** ps.settings.display_step
    return min(ps.co_hair(he, particle_no=i, step=n).z for i in range(0, len(ps.particles), max(1, len(ps.particles) // 30)))
PONY_SYS = min(range(len(he.particle_systems)), key=lambda q: _low(he.particle_systems[q]))
for si, ps in enumerate(he.particle_systems):
    st = ps.settings; npts = 2 ** st.display_step + 1
    total = len(ps.particles) + len(ps.child_particles)
    for i in range(total):
        p0 = ps.co_hair(he, particle_no=i, step=0); p1 = ps.co_hair(he, particle_no=i, step=npts - 1)
        L = sum(((ps.co_hair(he, particle_no=i, step=k + 1) - ps.co_hair(he, particle_no=i, step=k)).length for k in range(0, npts - 1, max(1, (npts - 1) // 8))), 0.0) if False else None
        pts = [ps.co_hair(he, particle_no=i, step=k) for k in range(npts)]
        L = sum((pts[k + 1] - pts[k]).length for k in range(npts - 1))
        if L < 0.004: continue
        seg = int(min(10, max(2, round(L / 0.035))))
        # resample evenly along the strand
        cum = [0.0]
        for k in range(npts - 1): cum.append(cum[-1] + (pts[k + 1] - pts[k]).length)
        smp = []
        for j in range(seg + 1):
            t = L * j / seg; k = min(range(npts - 1), key=lambda q: abs(cum[q] - t) if cum[q] <= t else 9) if False else None
            k = max(0, min(npts - 2, int(np.searchsorted(cum, t)) - 1)); f = (t - cum[k]) / max(cum[k + 1] - cum[k], 1e-9)
            smp.append(pts[k].lerp(pts[k + 1], min(max(f, 0), 1)))
        base = len(hv)
        for j, c in enumerate(smp):
            d = (smp[min(j + 1, seg)] - smp[max(j - 1, 0)]).normalized()
            nrm = (c - hc).normalized()
            w = d.cross(nrm)
            if w.length < 1e-6: w = d.orthogonal()
            w = w.normalized() * ((0.0026 if si == PONY_SYS else 0.0011) * (1 - 0.6 * j / seg))
            hv += [c - w, c + w]; v = j / seg; huv += [(0.0, v), (1.0, v)]; hsys += [si, si]
        for j in range(seg):
            a = base + 2 * j; hf.append((a, a + 1, a + 3, a + 2))
hm_ = D.meshes.new('HairStrands'); hm_.from_pydata(hv, [], hf); hm_.update()
uvl = hm_.uv_layers.new(name='UVMap')
for poly in hm_.polygons:
    for li, vi in zip(poly.loop_indices, poly.vertices): uvl.data[li].uv = huv[vi]
hair_o = D.objects.new('HairStrands', hm_); S.collection.objects.link(hair_o)
hair_o.parent = arm; hair_o.matrix_parent_inverse = arm.matrix_world.inverted()
hair_o.modifiers.new('Armature', 'ARMATURE').object = arm
HV = np.array([tuple(v) for v in hv]); HS = np.array(hsys)
# ponytail: the long system hanging down the back gets its own swinging bone chain
long_sys = PONY_SYS
pv = HV[(HS == long_sys) & (HV[:, 1] > 0.06)]; ztop = min(np.percentile(pv[:, 2], 97) - 0.02, hc.z + 0.01); zbot = np.percentile(pv[:, 2], 1)
NB = 4; edges = np.linspace(ztop, zbot, NB + 1)
centers = []
for e in edges:
    sel = pv[np.abs(pv[:, 2] - e) < 0.02]
    centers.append(sel.mean(0) if len(sel) else np.array([0, 0.1, e]))
PONY = [mathutils.Vector(c) for c in centers]
gh = hair_o.vertex_groups.new(name='head'); gp = [hair_o.vertex_groups.new(name=f'hair_pony_{b + 1}') for b in range(NB)]
for vi, (co_, sy) in enumerate(zip(HV, HS)):
    if sy != long_sys or co_[2] > ztop or co_[1] < 0.06:
        gh.add([vi], 1.0, 'REPLACE'); continue
    t = (ztop - co_[2]) / max(ztop - zbot, 1e-6) * NB
    b0 = int(min(NB - 1, max(0, np.floor(t - 0.5)))); f = min(1, max(0, t - 0.5 - b0))
    if t < 0.5:   # just below the tie: blend from the head into the first bone
        gh.add([vi], 1 - t / 0.5 * 0.5, 'REPLACE'); gp[0].add([vi], t / 0.5 * 0.5 + 0.0, 'REPLACE'); continue
    b1 = min(NB - 1, b0 + 1)
    gp[b0].add([vi], 1 - f if b1 != b0 else 1.0, 'ADD')
    if b1 != b0: gp[b1].add([vi], f, 'ADD')
print('hair strands', len(hf), 'quads; ponytail system', long_sys, 'top', round(ztop, 3), 'bottom', round(zbot, 3))
KEEP.append('HairStrands')
# --- 2. delete everything else
for o in list(S.objects):
    if o.name not in KEEP and o != arm:
        D.objects.remove(o, do_unlink=True)
for n in CLOTHES:
    o = D.objects[n]
    old = o.data
    if len(frozen[n].vertices) == len(old.vertices):
        o.shape_key_clear(); o.data = frozen[n]
    else:
        print('WARN vertex count changed for', n)
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    if o.parent != arm:
        mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    am = [m for m in o.modifiers if m.type == 'ARMATURE']
    if am: am[0].object = arm
    if not o.vertex_groups:   # earrings etc. with no skin: ride on the head
        g = o.vertex_groups.new(name='head'); g.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
        if not am: o.modifiers.new('Armature', 'ARMATURE').object = arm

# --- 3. shape keys: bake the character's look into the base, keep only face shapes under standard names
FACE = {
    'aa': ['facs_ctrl_vAA', 'facs_jnt_JawOpen', 'Mouth Open Height', 'Mouth Open Wide'], 'ih': ['facs_ctrl_vIY'], 'ou': ['facs_ctrl_vUW'], 'ee': ['facs_ctrl_vEH'], 'oh': ['facs_ctrl_vOW'],
    'blink': ['facs_ctrl_EyeBlink'],
    'happy': ['Face_Preset: Happy_01'], 'angry': ['Face_Preset: Angry_01'], 'sad': ['Face_Preset: Sad_01'],
    'surprised': ['Face_Preset: Surprised_01', 'Face_Preset: Surprise_01', 'Face_Preset: Surprised', 'Face_Preset: Fear_01'],
    'relaxed': ['Face_Preset: Cute_01', 'Face_Preset: Flirt_01'],
}
for n in KEEP:
    o = D.objects[n]
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    sk = o.data.shape_keys
    if not sk: continue
    driven = set()
    if sk.animation_data:
        for d in sk.animation_data.drivers:
            p = d.data_path
            if p.startswith('key_blocks["'): driven.add(p.split('"')[1])
    kill_drivers(sk)
    kb = sk.key_blocks; basis = kb[0]
    nv = len(o.data.vertices)
    def co(k):
        a = np.empty(nv * 3, np.float32); k.data.foreach_get('co', a); return a
    B = co(basis)
    # let Blender mix the look-defining keys itself (respects keys that are relative to other keys and vertex-group limits)
    for k in kb[1:]:
        if k.name in driven or k.name.startswith(('facs_', 'Face_Preset', 'NM_', 'pJCM', 'Mouth Open')): k.value = 0
        elif k.value: print('  bake', n, k.name, round(k.value, 2), 'rel', k.relative_key.name, 'vg', k.vertex_group)
    o.active_shape_key_index = 0; o.show_only_shape_key = False
    mk = o.shape_key_add(name='__MIX__', from_mix=True); mix = co(mk); o.shape_key_remove(mk)
    keep = {}
    for std, cands in FACE.items():
        for c in cands:
            if c in kb:
                d = co(kb[c]) - co(kb[c].relative_key)
                if np.abs(d).max() > 1e-5: keep[std] = d
                break
    if n == 'Base female':
        print('PRESETS', [k.name for k in kb if k.name.startswith('Face_Preset')])
    o.shape_key_clear()
    o.data.vertices.foreach_set('co', mix); o.data.update()
    if keep:
        o.shape_key_add(name='Basis', from_mix=False)
        for std, d in keep.items():
            k = o.shape_key_add(name=std, from_mix=False); k.data.foreach_set('co', mix + d)
        print('  face', n, {k: round(float(np.abs(v).max()), 4) for k, v in keep.items()})

kill_drivers(arm); kill_drivers(arm.data)
for o in S.objects: kill_drivers(o)

# --- 3b. this rig opens the mouth with its jaw bone: bake a jaw opening into each mouth shape
import mathutils
for pb in arm.pose.bones:
    for c in list(pb.constraints): pb.constraints.remove(c)
    pb.matrix_basis = mathutils.Matrix.Identity(4)
arm.data.pose_position = 'POSE'
def evco(o):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = o.evaluated_get(dg).to_mesh(); a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a)
    o.evaluated_get(dg).to_mesh_clear(); return a
jb = arm.pose.bones['lowerJaw']; jb.rotation_mode = 'XYZ'
mouth_objs = [D.objects['Base female'], D.objects['Base_Teeth']]
r0 = evco(mouth_objs[0]); jb.rotation_euler = (np.radians(10), 0, 0); tst = (evco(mouth_objs[0]) - r0).reshape(-1, 3); jb.rotation_euler = (0, 0, 0)
mv = np.linalg.norm(tst, axis=1) > 0.002
sign = 1 if float((mouth_objs[0].matrix_world.to_3x3() @ mathutils.Vector(tst[mv].mean(0))).z) < 0 else -1
print('jaw sign', sign)
# Speech shapes built from her face bones (armature space: x = her left, y = up, z = forward; metres / degrees)
# jaw: how far the jaw drops; tongue: extra roll down so it rests on the floor of the mouth; lips: bone moves
V = {
  'aa': dict(jaw=9, tongue=14, move={'LipUpperMiddle': (0, .0026, .0004), 'LipUpperInner.l': (0, .0024, .0004), 'LipUpperInner.r': (0, .0024, .0004), 'LipUpperOuter.l': (0, .0014, 0), 'LipUpperOuter.r': (0, .0014, 0),
                                   'LipLowerMiddle': (0, -.0008, 0), 'LipCorner.l': (-.0008, 0, 0), 'LipCorner.r': (.0008, 0, 0)}),
  'ee': dict(jaw=4, tongue=6, move={'LipCorner.l': (.0035, .0006, -.0012), 'LipCorner.r': (-.0035, .0006, -.0012), 'LipUpperMiddle': (0, .0022, .0003),
                                   'LipUpperInner.l': (.0012, .0020, .0003), 'LipUpperInner.r': (-.0012, .0020, .0003), 'LipLowerMiddle': (0, -.0005, 0)}),
  'ih': dict(jaw=3, tongue=5, move={'LipCorner.l': (.0025, .0004, -.0008), 'LipCorner.r': (-.0025, .0004, -.0008), 'LipUpperMiddle': (0, .0005, 0)}),
  'oh': dict(jaw=7, tongue=11, move={'LipCorner.l': (-.0045, 0, .0015), 'LipCorner.r': (.0045, 0, .0015), 'LipUpperMiddle': (0, .0006, .0018),
                                   'LipLowerMiddle': (0, -.0004, .0018), 'LipUpperInner.l': (-.0015, .0004, .0014), 'LipUpperInner.r': (.0015, .0004, .0014),
                                   'LipLowerInner.l': (-.0015, 0, .0014), 'LipLowerInner.r': (.0015, 0, .0014)}),
  'ou': dict(jaw=3, tongue=5, move={'LipCorner.l': (-.0065, 0, .0025), 'LipCorner.r': (.0065, 0, .0025), 'LipUpperMiddle': (0, 0, .003),
                                   'LipLowerMiddle': (0, .0004, .003), 'LipUpperInner.l': (-.0025, 0, .0025), 'LipUpperInner.r': (.0025, 0, .0025),
                                   'LipLowerInner.l': (-.0025, .0003, .0025), 'LipLowerInner.r': (.0025, .0003, .0025)}),
}
SCALE_KEYS = {'aa': 0.0, 'ee': 0.5, 'ih': 0.5, 'oh': 0.5, 'ou': 0.5}   # how much of the old partial shapes to keep on top
def pose(vis):
    for pb in arm.pose.bones: pb.matrix_basis = mathutils.Matrix.Identity(4)
    bpy.context.view_layer.update()
    if vis is None: return
    r = V[vis]
    jb.rotation_mode = 'XYZ'; jb.rotation_euler = (sign * np.radians(r['jaw']), 0, 0)
    for tn in ('tongue01', 'tongue02'):
        t = arm.pose.bones.get(tn)
        if t: t.rotation_mode = 'XYZ'; t.rotation_euler = (sign * np.radians(r['tongue'] / 2), 0, 0)
    bpy.context.view_layer.update()
    for bn, off in r['move'].items():
        pb = arm.pose.bones.get(bn)
        if pb is None: print('no bone', bn); continue
        pb.matrix = mathutils.Matrix.Translation(mathutils.Vector(off)) @ pb.matrix
        bpy.context.view_layer.update()
pose(None); rest = {o.name: evco(o) for o in mouth_objs}
deltas = {}
for v in V:
    pose(v); deltas[v] = {o.name: evco(o) - rest[o.name] for o in mouth_objs}
    print('viseme', v, 'max move mm', round(float(max(np.abs(x).max() for x in deltas[v].values())) * 1000, 1))
pose(None)
for v in V:
    for o in mouth_objs:
        kb = o.data.shape_keys.key_blocks
        base_ = np.empty(len(o.data.vertices) * 3, np.float32); kb[0].data.foreach_get('co', base_)
        k = kb.get(v)
        if k is None: k = o.shape_key_add(name=v, from_mix=False); old = base_
        else:
            old = np.empty_like(base_); k.data.foreach_get('co', old); old = base_ + SCALE_KEYS[v] * (old - base_)
        k.data.foreach_set('co', old + deltas[v][o.name])
pose(None)
jb.rotation_euler = (0, 0, 0)
arm.data.pose_position = 'REST'

# --- 4. skeleton: clean deform-only hierarchy with standard names
weighted = set()
for n in KEEP:
    o = D.objects[n]; me = o.data
    idx = {g.index: g.name for g in o.vertex_groups}
    for v in me.vertices:
        for g in v.groups:
            if g.weight > 1e-4: weighted.add(idx.get(g.group))
STRUCT = {'hip', 'pelvis', 'abdomenLower', 'abdomenUpper', 'chestLower', 'chestUpper', 'neckLower', 'neckUpper', 'head',
          'Eye.l', 'Eye.r', 'lowerJaw'}
for s in 'lr':
    STRUCT |= {f'{b}.{s}' for b in ['Collar', 'ShldrBend', 'ShldrTwist', 'ForearmBend', 'ForearmTwist', 'Hand', 'ThighBend', 'ThighTwist', 'Shin', 'Foot', 'Metatarsals', 'Toe',
                                   'Thumb1', 'Thumb2', 'Thumb3', 'Carpal1', 'Carpal2', 'Carpal3', 'Carpal4', 'Index1', 'Index2', 'Index3', 'Mid1', 'Mid2', 'Mid3', 'Ring1', 'Ring2', 'Ring3', 'Pinky1', 'Pinky2', 'Pinky3']}
JUNK = ('ShldrRootOrientation', 'NeckRootOrientation', 'FootCtrl', 'FootRollControl', 'WristIK', 'HandCor', 'dyng_', 'Root', 'hipOuter')
for pb in arm.pose.bones:
    for c in list(pb.constraints): pb.constraints.remove(c)
bpy.context.view_layer.objects.active = arm
for o in S.objects: o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
EB = arm.data.edit_bones
def keepb(b): return (b.name in STRUCT or b.name in weighted) and not b.name.startswith(JUNK)
# canonical Daz limb order (this rig had them split up for its controls)
for s in 'lr':
    EB[f'ShldrTwist.{s}'].parent = EB[f'ShldrBend.{s}']
    EB[f'ThighTwist.{s}'].parent = EB[f'ThighBend.{s}']
    for b in (f'ShldrTwist.{s}', f'ThighTwist.{s}'): EB[b].use_connect = False
dead = [b for b in EB if not keepb(b)]
for b in dead:
    p = b.parent
    while p is not None and not keepb(p): p = p.parent
    for c in b.children: c.use_connect = False; c.parent = p
for b in dead: EB.remove(b)
aw_inv = arm.matrix_world.inverted()
prev = EB['head']
for bi in range(len(PONY) - 1):
    nb = EB.new(f'hair_pony_{bi + 1}'); nb.head = aw_inv @ PONY[bi]; nb.tail = aw_inv @ PONY[bi + 1]; nb.parent = prev; nb.use_connect = bi > 0; prev = nb
for b in EB: b.use_deform = True
REN = {'hip': 'Hips', 'pelvis': 'PelvisRoot', 'abdomenLower': 'Spine', 'abdomenUpper': 'SpineUpper', 'chestLower': 'Chest', 'chestUpper': 'UpperChest',
       'neckLower': 'Neck', 'neckUpper': 'NeckUpper', 'head': 'Head', 'lowerJaw': 'Jaw'}
for s, S2 in (('l', 'Left'), ('r', 'Right')):
    REN.update({f'Eye.{s}': f'{S2}Eye', f'Collar.{s}': f'{S2}Shoulder', f'ShldrBend.{s}': f'{S2}UpperArm', f'ForearmBend.{s}': f'{S2}LowerArm',
                f'Hand.{s}': f'{S2}Hand', f'ThighBend.{s}': f'{S2}UpperLeg', f'Shin.{s}': f'{S2}LowerLeg', f'Foot.{s}': f'{S2}Foot', f'Toe.{s}': f'{S2}Toes',
                f'Pectoral.{s}': f'breast_{s.upper()}'})
    for f, F in (('Thumb', 'Thumb'), ('Index', 'Index'), ('Mid', 'Middle'), ('Ring', 'Ring'), ('Pinky', 'Little')):
        for i in '123': REN[f'{f}{i}.{s}'] = f'{S2}{F}{i}'
bpy.ops.object.mode_set(mode='OBJECT')
print('bones kept', len(arm.data.bones), 'missing', [k for k in REN if k not in arm.data.bones])
for old, new in REN.items():
    b = arm.data.bones.get(old)
    if b: b.name = new   # vertex groups follow the rename automatically
# drop now-empty vertex groups
names = {b.name for b in arm.data.bones}
for n in KEEP:
    o = D.objects[n]
    for g in list(o.vertex_groups):
        if g.name not in names: o.vertex_groups.remove(g)

for n in KEEP:
    o = D.objects[n]
    if o.name not in bpy.context.view_layer.objects:
        S.collection.objects.link(o)
    o.hide_set(False); o.hide_viewport = False
if arm.name not in bpy.context.view_layer.objects: S.collection.objects.link(arm)
# --- 5. stand it up: apply the rig's 90° rotation to everything
for o in S.objects: o.select_set(o.name in KEEP or o == arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

# --- 6. materials: plain glTF-friendly PBR, textures sized for a phone
def img(name, size):
    i = D.images[name].copy(); i.name = name + '_s'
    if max(i.size) > size: i.scale(size, size * i.size[1] // i.size[0])
    return i
def hsv_adjust(rgb, sat, val):   # Blender's Hue/Saturation/Value node (hue unchanged)
    mx = rgb.max(1); mn = rgb.min(1); v = mx * val
    s_ = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-8), 0); s2 = np.clip(s_ * sat, 0, 1)
    # keep hue: rebuild each channel's position between min and max
    t = np.where((mx - mn)[:, None] > 1e-8, (rgb - mn[:, None]) / np.maximum(mx - mn, 1e-8)[:, None], 0)
    newmin = v * (1 - s2)
    return newmin[:, None] + t * (v - newmin)[:, None]
def rgba_from(color_name, alpha_name, size, alpha_fn=None, rgb=None, rgb_fn=None):
    c = D.images[color_name] if color_name else None
    a = D.images[alpha_name]
    w = h = size
    def px(im):
        t = im.copy(); t.scale(w, h); arr = np.empty(w * h * 4, np.float32); t.pixels.foreach_get(arr); D.images.remove(t); return arr.reshape(-1, 4)
    A = px(a)
    out_ = np.empty((w * h, 4), np.float32)
    out_[:, :3] = px(c)[:, :3] if c else rgb
    if rgb_fn: out_[:, :3] = rgb_fn(out_[:, :3])
    out_[:, 3] = alpha_fn(A) if alpha_fn else A[:, 3]
    n = D.images.new((color_name or 'col') + '_rgba', w, h, alpha=True)
    n.pixels.foreach_set(out_.ravel()); n.pack()
    return n
def mat(name, base=None, normal=None, color=(1, 1, 1, 1), rough=0.6, alpha_img=None, clip=None, blend=False, metal=0.0):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    p.inputs['Base Color'].default_value = color
    if base:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = base
        nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
        if alpha_img: nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
    if normal:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = normal; t.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])
    if clip is not None:
        # glTF exporter turns this pattern into alphaMode MASK with this cutoff
        m.surface_render_method = 'DITHERED'
        mathn = nt.nodes.new('ShaderNodeMath'); mathn.operation = 'GREATER_THAN'; mathn.inputs[1].default_value = clip
        lk = [l for l in nt.links if l.to_socket == p.inputs['Alpha']]
        if lk:
            fs = lk[0].from_socket; nt.links.remove(lk[0]); nt.links.new(fs, mathn.inputs[0]); nt.links.new(mathn.outputs[0], p.inputs['Alpha'])
    if blend: m.surface_render_method = 'BLENDED'
    return m

face = img('head2.png', 2048); torso = img('torso.png', 2048); legs = img('legs.png', 1024); arms = img('arms.png', 1024)
nface = img('head normal.png', 1024); ntorso = img('torso normal.png', 1024); nlegs = img('Ashley_Williams_N.1003.png', 1024); narms = img('Ashley_Williams_N.1004.png', 1024)
mouth = img('Mouth_D.png', 512); teeth_img = img('Mouth_D.png', 512)
_a = np.empty(len(mouth.pixels), np.float32); mouth.pixels.foreach_get(_a); _a = _a.reshape(-1, 4)
_a[:, :3] *= np.array([0.62, 0.48, 0.47], np.float32)   # inside of the mouth: deeper, less lilac
mouth.pixels.foreach_set(_a.ravel()); mouth.pack()
M = {
    'Base_Face': mat('Skin_Face', face, nface, rough=0.55), 'Base_Torso': mat('Skin_Torso', torso, ntorso, rough=0.6),
    'Base_Legs': mat('Skin_Legs', legs, nlegs, rough=0.6), 'Base_Arms': mat('Skin_Arms', arms, narms, rough=0.6),
    'Base_Gens': None, 'Base_Anus': None, 'Base_Mouth': mat('Mouth', mouth, rough=0.7),
    'Base_Fingernails': mat('Fingernails', img('Ashley_Williams_D.1004.png', 1024), rough=0.3),
    'Base_Toenails': mat('Toenails', img('Ashley_Williams_D.1003.png', 1024), rough=0.3),
    'Base_Eye': None,
    'Ashley_Williams_Teeth': mat('Teeth', teeth_img, rough=0.35),
    'Ashley_Williams_Sclera': mat('Sclera', img('Eyes_D.tif.001', 1024), rough=0.15),
    'Pupils': mat('Pupils', color=(0.01, 0.01, 0.01, 1), rough=0.1),
    'Ashley_Williams_Irises': mat('Iris', color=(0.10, 0.05, 0.022, 1), rough=0.15),
}
M['Base_Gens'] = M['Base_Anus'] = M['Base_Torso']
M['Base_Eye'] = M['Base_Face']
lash = rgba_from(None, 'Eyelashes.png', 1024, rgb=(0.02, 0.015, 0.012))
M['Ashley_Williams_Eyelashes'] = mat('Eyelashes', lash, alpha_img=True, clip=0.35, rough=0.6)
# hair: colour from the diffuse map, see-through from the "ATOS" mask's red channel through the original colour ramp
hm = D.materials['Ashley_Hair']; ramp = [n for n in hm.node_tree.nodes if n.type == 'VALTORGB'][0].color_ramp
r0, r1 = ramp.elements[0].position, ramp.elements[-1].position
v0, v1 = ramp.elements[0].color[0], ramp.elements[-1].color[0]
mixn = [n for n in hm.node_tree.nodes if n.type == 'MIX_SHADER'][0]
transparent_on_one = mixn.inputs[2].links[0].from_node.type == 'BSDF_TRANSPARENT'
print('hair ramp', r0, r1, v0, v1, 'transparent at fac=1:', transparent_on_one)
def hair_alpha(A):
    f = np.clip((A[:, 0] - r0) / max(r1 - r0, 1e-6), 0, 1); f = v0 + (v1 - v0) * f
    return 1 - f if transparent_on_one else f
hsvn = [n for n in hm.node_tree.nodes if n.type == 'HUE_SAT'][0]
hs, hv = hsvn.inputs['Saturation'].default_value, hsvn.inputs['Value'].default_value
print('hair hsv', hs, hv)
hair = rgba_from('Diffuse Texture.021', 'npc83_Hair_ATOS.tga', 2048, alpha_fn=hair_alpha, rgb_fn=lambda c: hsv_adjust(c, hs, hv))
M['Ashley_Hair'] = mat('Hair', hair, img('Normal Texture.005', 1024), alpha_img=True, clip=0.4, rough=0.55)
for o in [D.objects[n] for n in CLOTHES]:
    for i, sl in enumerate(o.material_slots):
        old = sl.material
        if old is None or old.name in M: continue
        bsdf = [n for n in old.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        lk = bsdf.inputs['Base Color'].links
        im = lk[0].from_node.image if lk and lk[0].from_node.type == 'TEX_IMAGE' else None
        alpha = bool(bsdf.inputs['Alpha'].links)
        M[old.name] = mat(o.name.strip('_').split('.')[0] + f'_{i}', img(im.name, 1024) if im else None,
                          color=tuple(bsdf.inputs['Base Color'].default_value), rough=bsdf.inputs['Roughness'].default_value,
                          metal=bsdf.inputs['Metallic'].default_value, alpha_img=alpha, clip=0.5 if alpha else None)
# hair card texture: a few fine strands across the width, dark roots to warmer tips, tips fade out
TW, TH = 64, 256
u = (np.arange(TW) + 0.5) / TW; v = (np.arange(TH) + 0.5) / TH
rng = np.random.default_rng(7)
prof = np.zeros(TW)
for c_ in np.linspace(0.12, 0.88, 6) + rng.normal(0, 0.03, 6):
    prof = np.maximum(prof, np.exp(-((u - c_) / 0.055) ** 2) * rng.uniform(0.75, 1.0))
A = np.clip(prof[None, :] * 1.25, 0, 1) * np.clip((1 - v[:, None]) / 0.18, 0, 1) ** 0.7
A *= np.clip(v[:, None] / 0.03, 0, 1) * 0 + 1
root = np.array([0.030, 0.016, 0.009]); tip = np.array([0.085, 0.048, 0.025])
col = root[None, None, :] + (tip - root)[None, None, :] * (v[:, None, None] ** 1.3)
col = col * (0.85 + 0.3 * prof[None, :, None])
px_ = np.concatenate([np.broadcast_to(col, (TH, TW, 3)), A[:, :, None]], 2).astype(np.float32)
himg = D.images.new('hair_card', TW, TH, alpha=True); himg.pixels.foreach_set(px_.ravel()); himg.pack()
hair_o.data.materials.append(mat('Hair', himg, alpha_img=True, clip=0.4, rough=0.65))
brows.data.materials.append(mat('Eyebrows', color=(0.035, 0.022, 0.015, 1), rough=0.7))
for n in KEEP:
    o = D.objects[n]
    for sl in o.material_slots:
        if sl.material and sl.material.name in M: sl.material = M[sl.material.name]
        elif sl.material: print('WARN unmapped material', n, sl.material.name)
    for p in o.data.polygons: p.use_smooth = True

# --- 7. report + export
tris = 0
for n in KEEP:
    o = D.objects[n]; t = sum(len(p.vertices) - 2 for p in o.data.polygons); tris += t
    print('MESH', n, t, 'keys', [k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])
print('TOTAL_TRIS', tris, 'BONES', len(arm.data.bones))
print('BONENAMES', [b.name for b in arm.data.bones])
for o in S.objects: o.select_set(o.name in KEEP or o == arm)
bpy.ops.wm.save_as_mainfile(filepath=out.replace('.glb', '_clean.blend'), compress=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_animations=False,
                          export_skins=True, export_morph=True, export_morph_normal=False, export_apply=False,
                          export_image_format='WEBP', export_image_quality=88, export_yup=True, export_extras=False,
                          export_cameras=False, export_lights=False)
print('DONE', os.path.getsize(out))
