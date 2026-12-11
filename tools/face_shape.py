"""Gently slim the jaw and give the chin a slightly finer point, directly on the mesh.
One smooth deformation field is applied to every vertex of every mesh, so seams (face/neck), teeth, mouth and
earrings all move together and nothing tears. Expression shapes (morph deltas) and skinning keep working.
usage: python3 face_shape.py IN.glb OUT.glb [strength=1.0]"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbtools import read_glb, write_glb

def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def deform(P, k=1.0):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    lower = ss(1.665, 1.60, y) * ss(1.50, 1.545, y)        # mouth level and below, fading out into the neck
    front = ss(-0.02, 0.03, z)                             # front half of the head only
    sides = ss(0.015, 0.05, np.abs(x))                     # leave the middle of the face alone
    jaw = 0.06 * k * lower * front * sides                 # up to ~4 mm narrower at the jaw angle
    d2 = (x / 0.026) ** 2 + ((y - 1.565) / 0.022) ** 2 + ((z - 0.085) / 0.03) ** 2
    chin = np.exp(-d2) * k                                 # soft blob around the chin
    out = P.copy()
    out[:, 0] = x * (1 - jaw) * (1 - 0.12 * chin)          # narrower chin
    out[:, 1] = y - 0.0022 * chin                          # a touch longer
    out[:, 2] = z + 0.0016 * chin                          # and a touch more forward: finer point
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
            off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); n = a['count']
            stride = bv.get('byteStride', 12)
            raw = np.frombuffer(bytes(b[off:off + stride * n]), dtype=np.uint8).reshape(n, stride)
            P = raw[:, :12].copy().view(np.float32).reshape(n, 3).astype(np.float64)
            Q = deform(P, k)
            moved = max(moved, np.abs(Q - P).max())
            raw = raw.copy(); raw[:, :12] = Q.astype(np.float32).view(np.uint8).reshape(n, 12)
            b[off:off + stride * n] = raw.tobytes()
            a['min'] = Q.min(0).astype(np.float32).tolist(); a['max'] = Q.max(0).astype(np.float32).tolist()
    write_glb(dst, j, b)
    print(f'wrote {dst}; largest move {moved * 1000:.1f} mm')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
