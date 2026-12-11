"""Athletic tweak: a small glute lift and a touch more volume in the upper thighs (quads/hamstrings).
Same idea as face_shape.py: one smooth field over every mesh, so skin, shorts and seams move together.
usage: python3 body_shape.py IN.glb OUT.glb [strength=1.0]"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbtools import read_glb, write_glb

def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def deform(P, k=1.0):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    out = P.copy()
    # --- glutes: rounder and higher. Each side is a soft blob on the back of the hips.
    back = ss(-0.01, -0.06, z)
    for sx in (-1, 1):
        g = np.exp(-(((x - sx * 0.075) / 0.075) ** 2 + ((y - 0.935) / 0.085) ** 2 + ((z + 0.115) / 0.07) ** 2)) * back
        low = np.exp(-(((x - sx * 0.075) / 0.07) ** 2 + ((y - 0.875) / 0.045) ** 2 + ((z + 0.1) / 0.06) ** 2)) * back
        out[:, 2] -= 0.0065 * k * g          # fuller (more projection)
        out[:, 1] += 0.005 * k * low         # lift the lower curve / glute fold
        out[:, 2] -= 0.002 * k * low
    # --- upper thighs: a little more muscle, mostly front (quads) and outer sweep
    band = ss(0.60, 0.68, y) * ss(0.88, 0.80, y)
    for sx in (-1, 1):
        side = (x * sx) > 0.005
        cx, cz = sx * 0.095, 0.0
        dx, dz = x - cx, z - cz
        r = np.hypot(dx, dz) + 1e-6
        near = ss(0.12, 0.06, r) * side
        front = 0.6 + 0.4 * ss(-0.02, 0.05, dz)                 # quads get a bit more than hamstrings
        outer = 1.0 + 0.3 * ss(0.0, 0.05, dx * sx)
        grow = 0.03 * k * band * near * front * outer           # up to ~3% thicker
        out[:, 0] += dx * grow
        out[:, 2] += dz * grow
    return out

def main(src, dst, k=1.0):
    j, b = read_glb(src)
    done = set(); moved = 0.0
    for m in j['meshes']:
        for p in m['primitives']:
            ai = p['attributes']['POSITION']
            if ai in done: continue
            done.add(ai)
            a = j['accessors'][ai]; bv = j['bufferViews'][a['bufferView']]
            off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = a['count']; stride = bv.get('byteStride', 12)
            raw = np.frombuffer(bytes(b[off:off + stride * n]), dtype=np.uint8).reshape(n, stride).copy()
            P = raw[:, :12].copy().view(np.float32).reshape(n, 3).astype(np.float64)
            Q = deform(P, k); moved = max(moved, np.abs(Q - P).max())
            raw[:, :12] = Q.astype(np.float32).view(np.uint8).reshape(n, 12)
            b[off:off + stride * n] = raw.tobytes()
            a['min'] = Q.min(0).astype(np.float32).tolist(); a['max'] = Q.max(0).astype(np.float32).tolist()
    write_glb(dst, j, b)
    print(f'wrote {dst}; largest move {moved * 1000:.1f} mm')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
