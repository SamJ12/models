"""Livelier painted eyes: warm off-white sclera with a soft upper-lid shadow, and a catchlight + lit lower ring
painted into the iris. Textures are baked from the eye geometry, so they line up on any UV layout.
usage: python3 eyes.py IN.glb OUT.glb"""
import sys, io, os
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbtools import read_glb, repack, write_glb, view_bytes

CT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}

def acc(j, b, i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(bytes(b), dtype=CT[a['componentType']], count=a['count'] * n,
                         offset=bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n).astype(np.float64)

def raster(S, uv, tri, attr, shade):
    """Draw triangles in UV space; shade(attr_interpolated) -> (rgb, alpha) per pixel. Returns float image + coverage."""
    img = None; cov = np.zeros((S, S))
    px = np.stack([uv[:, 0] % 1.0, uv[:, 1]], 1) * S
    for t in tri:
        p = px[t]
        # skip triangles that straddle the UV wrap
        if np.ptp(p[:, 0]) > S / 2: continue
        x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = p
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-12: continue
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
        w2 = 1 - w0 - w1
        m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not m.any(): continue
        A = w0[..., None] * attr[t[0]] + w1[..., None] * attr[t[1]] + w2[..., None] * attr[t[2]]
        col = shade(A)
        if img is None: img = np.zeros((S, S, col.shape[-1]))
        sl = img[y0:y1 + 1, x0:x1 + 1]; sl[m] = col[m]; cov[y0:y1 + 1, x0:x1 + 1][m] = 1
    return img, cov

def dilate(img, cov, n=8):
    """Pad colour past island edges so mipmaps don't pull in the background."""
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); mk = Image.fromarray((cov * 255).astype(np.uint8))
    for _ in range(n):
        grown = im.filter(ImageFilter.MaxFilter(3)); gm = mk.filter(ImageFilter.MaxFilter(3))
        im = Image.composite(im, grown, mk); mk = gm
    return im

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def main(src, dst):
    j, b = read_glb(src)
    mats = {m['name']: i for i, m in enumerate(j['materials'])}
    eyes = next(m for m in j['meshes'] if m['name'] == 'Ashley_Williams_Eyes')
    prim = {j['materials'][p['material']]['name']: p for p in eyes['primitives']}
    get = lambda name: (acc(j, b, prim[name]['attributes']['POSITION']), acc(j, b, prim[name]['attributes']['TEXCOORD_0']),
                        acc(j, b, prim[name]['indices']).astype(int).reshape(-1, 3))
    IP, IU, IT = get('Iris'); SP, SU, ST = get('Sclera')
    # per-eye centre and iris radius (eyes look along +Z; +X is screen right, where the key light sits)
    def local(P, ref):
        side = (P[:, 0] > 0)
        out = np.zeros((len(P), 3))
        for s in (False, True):
            r = ref[(ref[:, 0] > 0) == s]; c = r.mean(0); rad = np.max(np.hypot(r[:, 0] - c[0], r[:, 1] - c[1]))
            k = side == s
            out[k, 0] = (P[k, 0] - c[0]) / rad; out[k, 1] = (P[k, 1] - c[1]) / rad; out[k, 2] = rad
        return out
    IL = local(IP, IP); SL = local(SP, IP)

    # ---- iris: keep the painted iris, add a lit lower ring and a crisp catchlight
    tex_i = j['materials'][mats['Iris']]['pbrMetallicRoughness']['baseColorTexture']['index']
    ii = j['textures'][tex_i].get('extensions', {}).get('EXT_texture_webp', {}).get('source', j['textures'][tex_i].get('source'))
    base = Image.open(io.BytesIO(view_bytes(j, b, j['images'][ii]['bufferView']))).convert('RGB')
    S = base.size[0]; B = np.asarray(base, np.float64)
    def iris_shade(A):
        dx, dy = A[..., 0], A[..., 1]; r = np.hypot(dx, dy)
        h, w = A.shape[:2]
        out = np.zeros((h, w, 3))
        # lit lower ring (light enters the eye from above and glows out the bottom)
        ring = smooth(0.25, 0.55, r) * (1 - smooth(0.78, 0.95, r)) * smooth(0.0, -0.6, dy)
        out += ring[..., None] * np.array([95, 58, 22])
        # catchlight: soft-edged oval up and to the light side, plus a tiny second one
        c1 = 1 - smooth(0.10, 0.15, np.hypot((dx - 0.30) / 1.15, dy - 0.36))
        c2 = 1 - smooth(0.035, 0.06, np.hypot(dx + 0.30, dy + 0.40))
        out = np.dstack([out, np.maximum(c1, c2 * 0.8)])
        return out
    add, cov = raster(S, IU, IT, IL, iris_shade)
    tex = B.copy()
    tex += add[..., :3] * cov[..., None]
    a = (add[..., 3] * cov)[..., None]
    tex = tex * (1 - a) + np.array([255, 250, 242]) * a
    iris_img = Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8))

    # ---- sclera: warm off-white, darker under the upper lid and toward the corners
    SS = 512
    def scl_shade(A):
        dx, dy = A[..., 0], A[..., 1]
        top = smooth(-0.1, 0.9, dy)                 # upper-lid shadow
        corner = smooth(1.2, 2.1, np.abs(dx))        # corners go pinker and darker
        col = np.array([112, 101, 97]) * (1 - 0.55 * top)[..., None]
        col = col * (1 - 0.18 * corner)[..., None] + np.array([30, 0, 0]) * corner[..., None] * 0.5
        return col
    simg, scov = raster(SS, SU, ST, SL, scl_shade)
    scl_img = dilate(simg, scov).filter(ImageFilter.GaussianBlur(1.2))

    # ---- write images in
    def add_image(im):
        buf = io.BytesIO(); im.save(buf, 'WEBP', quality=92); data = buf.getvalue()
        while len(b) % 4: b.append(0)
        j['bufferViews'].append({'buffer': 0, 'byteOffset': len(b), 'byteLength': len(data)}); b.extend(data)
        j['images'].append({'bufferView': len(j['bufferViews']) - 1, 'mimeType': 'image/webp', 'name': 'painted_eye'})
        j['textures'].append({'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': len(j['images']) - 1}}})
        return len(j['textures']) - 1
    ti = add_image(iris_img); ts = add_image(scl_img)
    mi = j['materials'][mats['Iris']]
    mi['pbrMetallicRoughness']['baseColorTexture'] = {'index': ti}
    mi['extensions']['VRMC_materials_mtoon']['shadeMultiplyTexture'] = {'index': ti}
    ms = j['materials'][mats['Sclera']]
    ms['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, 1]
    ms['pbrMetallicRoughness']['baseColorTexture'] = {'index': ts}
    e = ms['extensions']['VRMC_materials_mtoon']
    e['shadeMultiplyTexture'] = {'index': ts}; e['shadeColorFactor'] = [0.86, 0.80, 0.84]
    j['buffers'][0]['byteLength'] = len(b)
    j, b2 = repack(j, b)
    write_glb(dst, j, b2)
    iris_img.save('/tmp/iris_new.png'); scl_img.save('/tmp/sclera_new.png')
    print('wrote', dst)

if __name__ == '__main__':
    main(*sys.argv[1:3])
