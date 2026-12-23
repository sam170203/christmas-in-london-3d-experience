"""Small signed-distance modeller (smooth unions of round cones / ellipsoids -> marching cubes) for organic forms."""
import numpy as np
from .core import mesh, pi, TAU, math


def cone(a, b, r1, r2):
    return ('cone', np.array(a, float), np.array(b, float), r1, r2)


def ell(c, r, rot=None):
    """Ellipsoid; rot = (axis letter, degrees) list."""
    R = np.eye(3)
    for ax, d in (rot or []):
        t = math.radians(d)
        c_, s = math.cos(t), math.sin(t)
        R = {'x': np.array([[1, 0, 0], [0, c_, -s], [0, s, c_]]), 'y': np.array([[c_, 0, s], [0, 1, 0], [-s, 0, c_]]),
             'z': np.array([[c_, -s, 0], [s, c_, 0], [0, 0, 1]])}[ax] @ R
    return ('ell', np.array(c, float), np.array(r, float), R)


def rbox(c, h, r, rot=None):
    e = ell(c, h, rot)
    return ('box', e[1], e[2], r, e[3])


def _d(p, P):
    if p[0] == 'cone':
        _, a, b, r1, r2 = p
        ba = b - a
        l2 = ba @ ba
        t = np.clip(((P - a) @ ba) / l2, 0, 1)
        return np.linalg.norm(P - a - t[..., None] * ba, axis=-1) - (r1 + (r2 - r1) * t)
    if p[0] == 'ell':
        _, c, r, R = p
        q = (P - c) @ R
        k0 = np.linalg.norm(q / r, axis=-1)
        k1 = np.linalg.norm(q / (r * r), axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    _, c, h, r, R = p
    q = np.abs((P - c) @ R) - h + r
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def build(parts, k=.02, res=.006, mat=None, name='sdf', cut=(), pad=.03, disp=None, sym=False):
    """parts: primitives or (primitive, k). cut: primitives subtracted. sym mirrors x."""
    from skimage.measure import marching_cubes
    pts = []
    for p in parts:
        q = p[0] if isinstance(p[0], tuple) else p
        if q[0] == 'cone':
            pts += [q[1] - max(q[3], q[4]), q[1] + max(q[3], q[4]), q[2] - max(q[3], q[4]), q[2] + max(q[3], q[4])]
        else:
            m = np.max(q[2])
            pts += [q[1] - m, q[1] + m]
    pts = np.array(pts)
    if sym:
        pts = np.vstack([pts, pts * [-1, 1, 1]])
    lo, hi = pts.min(0) - pad, pts.max(0) + pad
    n = np.ceil((hi - lo) / res).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * res for i in range(3)], indexing='ij'), -1).astype(np.float32)
    if sym:
        G = G.copy()
        G[..., 0] = np.abs(G[..., 0])
    d = None
    for p in parts:
        kk = k
        if isinstance(p[0], tuple):
            p, kk = p
        e = _d(p, G)
        d = e if d is None else smin(d, e, kk)
    for p in cut:
        d = np.maximum(d, -_d(p, G))
    if disp is not None:
        d = d + disp(G)
    v, f, _, _ = marching_cubes(d, 0.0, spacing=(res,) * 3)
    return mesh(name, v + lo, f[:, ::-1], mat, 180)
