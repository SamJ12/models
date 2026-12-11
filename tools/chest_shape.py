"""Slightly fuller, higher chest. Scales softly outward from each breast's centre (front only); the tank top sits in
the same field, so it grows with her and never clips. usage: IN.glb OUT.glb [strength=1.0]"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbtools import read_glb, write_glb
from body_shape import ss, main as _main
import body_shape

def deform(P, k=1.0):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    out = P.copy()
    front = ss(0.03, 0.08, z)
    for sx in (-1, 1):
        c = np.array([sx * 0.085, 1.305, 0.095])
        d = P - c
        w = np.exp(-((d[:, 0] / 0.075) ** 2 + (d[:, 1] / 0.07) ** 2 + (d[:, 2] / 0.085) ** 2)) * front
        out += d * (0.075 * k * w)[:, None]          # ~7% fuller around each breast
        out[:, 1] += 0.0022 * k * w                  # a touch of lift
    return out

body_shape.deform = deform
if __name__ == '__main__':
    _main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
