"""Small GLB read/repack helpers (no dependencies beyond numpy/Pillow)."""
import json, struct, io

def read_glb(path):
    f = open(path, 'rb').read()
    L = struct.unpack('<I', f[12:16])[0]
    j = json.loads(f[20:20 + L])
    bo = 20 + L + 8
    BL = struct.unpack('<I', f[20 + L:24 + L])[0]
    return j, bytearray(f[bo:bo + BL])

def view_bytes(j, b, bv_index):
    bv = j['bufferViews'][bv_index]
    o = bv.get('byteOffset', 0)
    return bytes(b[o:o + bv['byteLength']])

def repack(j, b, replace_images=None):
    """Drop unreferenced accessors/bufferViews/images/textures and rebuild the binary chunk.
    replace_images: {image_index: (bytes, mime)}"""
    replace_images = replace_images or {}
    # --- textures referenced by materials (anywhere in the material json, incl. extensions)
    used_tex = set()
    def walk(o):
        if isinstance(o, dict):
            if 'index' in o and set(o) <= {'index', 'texCoord', 'scale', 'strength', 'extensions'}:
                used_tex.add(o['index'])
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(j['materials'])
    tex_map = {}; new_tex = []
    for i, t in enumerate(j['textures']):
        if i in used_tex: tex_map[i] = len(new_tex); new_tex.append(t)
    def remap(o):
        if isinstance(o, dict):
            if 'index' in o and set(o) <= {'index', 'texCoord', 'scale', 'strength', 'extensions'}:
                o['index'] = tex_map[o['index']]
            for v in o.values(): remap(v)
        elif isinstance(o, list):
            for v in o: remap(v)
    remap(j['materials'])
    def src_of(t): return t.get('extensions', {}).get('EXT_texture_webp', {}).get('source', t.get('source'))
    used_img = sorted({src_of(t) for t in new_tex})
    img_map = {o: n for n, o in enumerate(used_img)}
    for t in new_tex:
        if 'EXT_texture_webp' in t.get('extensions', {}): t['extensions']['EXT_texture_webp']['source'] = img_map[src_of(t)]
        if 'source' in t: t['source'] = img_map[t['source']]
    j['textures'] = new_tex
    old_images = j['images']
    j['images'] = [dict(old_images[o]) for o in used_img]
    # --- accessors referenced
    used_acc = set()
    for m in j['meshes']:
        for p in m['primitives']:
            used_acc.update(p['attributes'].values())
            if 'indices' in p: used_acc.add(p['indices'])
            for t in p.get('targets', []): used_acc.update(t.values())
    for s in j.get('skins', []):
        if 'inverseBindMatrices' in s: used_acc.add(s['inverseBindMatrices'])
    for a in j.get('animations', []):
        for smp in a['samplers']: used_acc.update([smp['input'], smp['output']])
    acc_order = sorted(used_acc); acc_map = {o: n for n, o in enumerate(acc_order)}
    for m in j['meshes']:
        for p in m['primitives']:
            p['attributes'] = {k: acc_map[v] for k, v in p['attributes'].items()}
            if 'indices' in p: p['indices'] = acc_map[p['indices']]
            for t in p.get('targets', []):
                for k in t: t[k] = acc_map[t[k]]
    for s in j.get('skins', []):
        if 'inverseBindMatrices' in s: s['inverseBindMatrices'] = acc_map[s['inverseBindMatrices']]
    for a in j.get('animations', []):
        for smp in a['samplers']: smp['input'] = acc_map[smp['input']]; smp['output'] = acc_map[smp['output']]
    new_acc = [j['accessors'][o] for o in acc_order]
    # --- rebuild buffer
    out = bytearray(); new_bv = []
    def add(data, bv_template):
        while len(out) % 4: out.append(0)
        nb = {k: v for k, v in bv_template.items() if k not in ('byteOffset', 'byteLength', 'buffer')}
        nb.update(buffer=0, byteOffset=len(out), byteLength=len(data))
        out.extend(data); new_bv.append(nb); return len(new_bv) - 1
    bv_map = {}
    for a in new_acc:
        if 'bufferView' in a:
            o = a['bufferView']
            if o not in bv_map: bv_map[o] = add(view_bytes(j, b, o), j['bufferViews'][o])
            a['bufferView'] = bv_map[o]
        sp = a.get('sparse')
        if sp:
            for part in ('indices', 'values'):
                o = sp[part]['bufferView']
                if o not in bv_map: bv_map[o] = add(view_bytes(j, b, o), j['bufferViews'][o])
                sp[part]['bufferView'] = bv_map[o]
    for n, o in enumerate(used_img):
        if o in replace_images:
            data, mime = replace_images[o]
            j['images'][n]['mimeType'] = mime
        else:
            data = view_bytes(j, b, old_images[o]['bufferView'])
        j['images'][n]['bufferView'] = add(data, {})
    j['accessors'] = new_acc; j['bufferViews'] = new_bv
    while len(out) % 4: out.append(0)
    j['buffers'] = [{'byteLength': len(out)}]
    return j, out

def write_glb(path, j, b):
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    total = 12 + 8 + len(js) + 8 + len(b)
    with open(path, 'wb') as fo:
        fo.write(struct.pack('<III', 0x46546C67, 2, total))
        fo.write(struct.pack('<II', len(js), 0x4E4F534A)); fo.write(js)
        fo.write(struct.pack('<II', len(b), 0x004E4942)); fo.write(b)
