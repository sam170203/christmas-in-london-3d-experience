"""Implicit bodywork.

A body is a smooth function f(x, y, z) (negative inside) built from height-field like faces
(side, roof, nose, tail) joined with smooth maxima, so every edge gets a true fillet and the
surface normal is known exactly everywhere. The surface is meshed, cut along panel / window
outlines, simplified with a tolerance in millimetres, and shaded with the exact normals.
"""
import ctypes
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from skimage.measure import marching_cubes
import meshoptimizer as mo
from meshoptimizer._loader import lib as _molib
from .geo import Geo, unit, merge, sweep, simplify_path, resample, A

# the PyPI wrapper declares the wrong argument types for this one, so bind it here
_simp = ctypes.CDLL(_molib._name).meshopt_simplifyWithAttributes
_P, _S, _F, _U = ctypes.c_void_p, ctypes.c_size_t, ctypes.c_float, ctypes.c_uint
_simp.argtypes = [_P, _P, _S, _P, _S, _S, _P, _S, _P, _S, _P, _S, _F, _U, _P]
_simp.restype = _S


def smax(a, b, r):
    k = r / 0.57
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * h * (k / 6)


def smin(a, b, r):
    return -smax(-a, -b, r)


def prof(pts, s=0.04):
    """smooth 1-D profile through (x, y) points: linear, blurred by gaussian sigma `s`"""
    p = A(pts, float)
    lo, hi = p[0, 0] - 4 * s - .05, p[-1, 0] + 4 * s + .05
    dx = max(s / 6, 0.001)
    x = np.arange(lo, hi, dx)
    # extrapolate end slopes
    y = np.interp(x, p[:, 0], p[:, 1])
    m0 = (p[1, 1] - p[0, 1]) / (p[1, 0] - p[0, 0])
    m1 = (p[-1, 1] - p[-2, 1]) / (p[-1, 0] - p[-2, 0])
    y = np.where(x < p[0, 0], p[0, 1] + m0 * (x - p[0, 0]), y)
    y = np.where(x > p[-1, 0], p[-1, 1] + m1 * (x - p[-1, 0]), y)
    y = gaussian_filter1d(y, s / dx, mode="nearest") if s > 0 else y
    k = max(1, int(s / dx / 3))
    cs = CubicSpline(x[::k], y[::k])
    xa, xb = x[::k][0], x[::k][-1]
    ya, yb = cs(xa), cs(xb)

    def f(t):
        t = A(t, float)
        return np.where(t < xa, ya + m0 * (t - xa), np.where(t > xb, yb + m1 * (t - xb), cs(np.clip(t, xa, xb))))
    return f


def bump(t, c, w):
    return np.exp(-((t - c) / w) ** 2)


def sstep(t, a, b):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * u * (u * (6 * u - 15) + 10)


class Body:
    def __init__(s, f, lo, hi, h=0.012, sym=True):
        s.f, s.lo, s.hi, s.h, s.sym = f, A(lo, float), A(hi, float), h, sym

    def __call__(s, P):
        P = A(P, float)
        return s.f(P[..., 0], P[..., 1], P[..., 2])

    def grad(s, P, e=0.002):
        P = A(P, float)
        g = np.zeros_like(P)
        for k in range(3):
            d = np.zeros(3)
            d[k] = e
            g[..., k] = (s(P + d) - s(P - d)) / (2 * e)
        return g

    def normal(s, P):
        return unit(s.grad(P))

    def project(s, P, off=0.0, it=4):
        P = A(P, float).copy()
        for _ in range(it):
            g = s.grad(P)
            d = (s(P) - off) / np.maximum((g ** 2).sum(-1), .05)
            P -= g * np.clip(d, -.03, .03)[..., None]
        return P

    def mesh(s, off=0.0, h=None):
        """marching cubes of f = off -> Geo with exact normals. sym bodies: x >= 0 half"""
        h = h or s.h
        lo, hi = s.lo.copy(), s.hi.copy()
        if s.sym:
            lo[0] = 0
        ax = [np.arange(lo[k], hi[k] + h, h) for k in range(3)]
        X, Y, Z = ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :]
        vol = np.empty((len(ax[0]), len(ax[1]), len(ax[2])), np.float32)
        for c in np.array_split(np.arange(len(ax[1])), max(1, vol.size // 3_000_000)):
            vol[:, c] = np.broadcast_to(s.f(X, Y[:, c], Z), (len(ax[0]), len(c), len(ax[2])))
        v, f, _, _ = marching_cubes(vol, off, spacing=(h, h, h))
        v = v + lo
        onx = v[:, 0] < 1e-6 if s.sym else None
        v = s.project(v, off)
        if s.sym:
            v[onx, 0] = 0
        g = Geo(v, f, np.zeros_like(v))
        g = weld(g)
        g.N = s.normal(g.V)
        fn = np.cross(g.V[g.F[:, 1]] - g.V[g.F[:, 0]], g.V[g.F[:, 2]] - g.V[g.F[:, 0]])
        if (fn * g.N[g.F[:, 0]]).sum() < 0:
            g.F = g.F[:, ::-1]
        return g

    # ---- point finding for trim placement
    def cast(s, O, D, tmax=3.0, off=0.0, n=160):
        O, D = np.broadcast_arrays(A(O, float), A(D, float))
        sh = O.shape
        O, D = O.reshape(-1, 3), unit(D.reshape(-1, 3))
        t = np.linspace(0, tmax, n)
        v = s(O[:, None] + D[:, None] * t[None, :, None]) - off
        neg = v < 0
        i = np.where(neg.any(1), np.argmax(neg, 1), n - 1)
        i = np.maximum(i, 1)
        a, b = t[i - 1], t[i]
        for _ in range(28):
            m = (a + b) / 2
            ins = s(O + D * m[:, None]) - off < 0
            b = np.where(ins, m, b)
            a = np.where(ins, a, m)
        return (O + D * b[:, None]).reshape(sh)

    def side(s, y, z, sg=1, off=0.0, x0=1.6):
        y, z = np.broadcast_arrays(A(y, float), A(z, float))
        O = np.stack([np.full_like(y, sg * x0), y, z], -1)
        return s.cast(O, (-sg, 0, 0), x0, off)

    def front(s, x, z, y0=None, off=0.0, depth=2.5):
        x, z = np.broadcast_arrays(A(x, float), A(z, float))
        O = np.stack([x, np.full_like(x, s.lo[1] if y0 is None else y0), z], -1)
        return s.cast(O, (0, 1, 0), depth, off, 240)

    def rear(s, x, z, y0=None, off=0.0, depth=2.5):
        x, z = np.broadcast_arrays(A(x, float), A(z, float))
        O = np.stack([x, np.full_like(x, s.hi[1] if y0 is None else y0), z], -1)
        return s.cast(O, (0, -1, 0), depth, off, 240)

    def top(s, x, y, z0=None, off=0.0, depth=2.0):
        x, y = np.broadcast_arrays(A(x, float), A(y, float))
        O = np.stack([x, y, np.full_like(x, s.hi[2] if z0 is None else z0)], -1)
        return s.cast(O, (0, 0, -1), depth, off)


def weld(g, tol=1e-6):
    k = np.round(g.V / tol).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    F = inv.ravel()[g.F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return Geo(g.V[first], F[ok], g.N[first], g.UV[first], None if g.C is None else g.C[first])


def compact(g):
    u, inv = np.unique(g.F.ravel(), return_inverse=True)
    return Geo(g.V[u], inv.reshape(-1, 3), g.N[u], g.UV[u], None if g.C is None else g.C[u])


def split(g, lab, gf, new, body=None, only=None):
    """cut faces along gf(P) = 0; faces with gf < 0 get label `new` (only those labelled in `only`)"""
    V, F = g.V, g.F
    s = A(gf(V), float).copy()
    act = np.ones(len(F), bool) if only is None else np.isin(lab, only)
    sf = np.sign(s)[F]
    X = F[act & (sf.min(1) < 0) & (sf.max(1) > 0)]
    E = np.sort(np.concatenate([X[:, [0, 1]], X[:, [1, 2]], X[:, [2, 0]]]), 1)
    E = np.unique(E, axis=0)
    i, j = E[:, 0], E[:, 1]

    def root(i, j):
        a, b = np.zeros(len(i)), np.ones(len(i))
        sa = s[i]
        for _ in range(12):
            m = (a + b) / 2
            sm = gf(V[i] * (1 - m)[:, None] + V[j] * m[:, None])
            same = np.sign(sm) == np.sign(sa)
            a, b = np.where(same, m, a), np.where(same, b, m)
        return (a + b) / 2
    cr = s[i] * s[j] < 0
    i, j = i[cr], j[cr]
    if len(i):
        t = root(i, j)
        # snap vertices that sit very near the line: avoids slivers
        V = V.copy()
        for vi, tt, oth in ((i, t, j), (j, 1 - t, i)):
            near = tt < .22
            for a, b, c in zip(vi[near], tt[near], oth[near]):
                if s[a] != 0:
                    V[a] = g.V[a] * (1 - b) + g.V[c] * b
                    s[a] = 0
        cr = s[i] * s[j] < 0
        i, j, t = i[cr], j[cr], t[cr]
    P = V[i] * (1 - t)[:, None] + V[j] * t[:, None] if len(i) else np.zeros((0, 3))
    base = len(V)
    if body is not None:
        moved = np.flatnonzero((V != g.V).any(1))
        for idx, arr in ((moved, V), (None, P)):
            q = arr[idx] if idx is not None else arr
            if len(q):
                x0 = q[:, 0] < 1e-9
                q = body.project(q, it=2)
                q[x0 & (body.sym), 0] = 0
                if idx is not None:
                    V[idx] = q
                else:
                    P = q
    V2 = np.concatenate([V, P])
    s2 = np.r_[s, np.zeros(len(P))]
    key = {(a, b): base + k for k, (a, b) in enumerate(zip(i.tolist(), j.tolist()))}
    sg = np.sign(s)[F]
    cut = act & (sg.min(1) < 0) & (sg.max(1) > 0)
    outF, outL = [F[~cut]], [lab[~cut]]
    nf, nl = [], []
    for f, l in zip(F[cut].tolist(), lab[cut].tolist()):
        poly = []
        for k in range(3):
            a, b = f[k], f[(k + 1) % 3]
            poly.append(a)
            e = key.get((min(a, b), max(a, b)))
            if e is not None:
                poly.append(e)
        for side in (-1, 1):
            q = [p for p in poly if s2[p] * side >= 0]
            if len(q) >= 3:
                for m in range(1, len(q) - 1):
                    nf.append((q[0], q[m], q[m + 1]))
                    nl.append(l)
    if nf:
        outF.append(A(nf)), outL.append(A(nl))
    F2, L2 = np.concatenate(outF), np.concatenate(outL).copy()
    ss = s2[F2]
    ssum = np.where(np.abs(ss).max(1) == 0, gf(V2[F2].mean(1)), ss.sum(1))
    ok = ssum < 0
    if only is not None:
        ok &= np.isin(L2, only)
    L2[ok] = new
    N2 = np.concatenate([g.N, np.zeros_like(P)])
    if body is not None:                    # only moved and new vertices need fresh normals
        ch = np.r_[np.flatnonzero((V != g.V).any(1)), np.arange(base, len(V2))]
        if len(ch):
            N2[ch] = body.normal(V2[ch])
    return Geo(V2, F2, N2), L2


def simplify(g, tol, nw=0.02, target=0, attr=None, aw=None):
    """repeat the pass until it stops paying off: one pass gets stuck on large regular grids"""
    if attr is not None:
        return _simplify(g, tol, nw, target, attr, aw)
    for _ in range(20):
        n = len(g.F)
        g = _simplify(g, tol, nw, target)
        if len(g.F) > n * .985:
            break
    return g


def _simplify(g, tol, nw, target, attr=None, aw=None):
    """quadric simplification with absolute tolerance `tol` metres; nw = metres per unit normal"""
    if len(g.F) == 0:
        return g
    at = g.N if attr is None else np.concatenate([g.N, attr], 1)
    w = [nw] * 3 + ([] if attr is None else list(aw))
    dst = np.zeros(g.F.size, np.uint32)
    idx = np.ascontiguousarray(g.F, np.uint32).ravel()
    pos, att, w = np.ascontiguousarray(g.V, np.float32), np.ascontiguousarray(at, np.float32), A(w, np.float32)
    pu, pf = ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_float)
    err = ctypes.c_float(0)
    n = _simp(dst.ctypes.data_as(pu), idx.ctypes.data_as(pu), idx.size, pos.ctypes.data_as(pf), len(pos), 12,
              att.ctypes.data_as(pf), att.shape[1] * 4, w.ctypes.data_as(pf), len(w), None, int(target) * 3, float(tol),
              int(mo.SIMPLIFY_ERROR_ABSOLUTE), ctypes.byref(err))
    return compact(Geo(g.V, dst[:n].reshape(-1, 3), g.N, g.UV, g.C))


def boundary_loops(g):
    F = g.F
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    k = e[:, 0] * len(g.V) + e[:, 1]
    kr = e[:, 1] * len(g.V) + e[:, 0]
    b = e[~np.isin(k, kr)]
    nxt = {}
    for a, c in b.tolist():
        nxt.setdefault(a, []).append(c)
    loops = []
    while nxt:
        a = next(iter(nxt))
        loop = [a]
        while True:
            c = nxt.get(loop[-1])
            if not c:
                break
            q = c.pop()
            if not c:
                del nxt[loop[-1]]
            if q == a:
                break
            loop.append(q)
        loops.append(loop)
    return loops


def lip(g, gap=0.004, edge=0.0025, depth=0.014, skip_x0=True, minlen=3):
    """turn region boundaries into real panel edges: half the shut-line gap, a rolled edge and a return"""
    out = [g]
    V = g.V.copy()
    for L in boundary_loops(g):
        if len(L) < minlen:
            continue
        L = A(L)
        P, N = g.V[L], g.N[L]
        d = np.roll(P, -1, 0) - P
        dl = np.linalg.norm(d, axis=1)
        d = unit(d)
        w = d + np.roll(d, 1, 0)
        T = unit(np.where(np.linalg.norm(w, axis=1, keepdims=True) < 1e-6, d, w))
        o = unit(np.cross(T, N))            # points away from the panel
        k = 1 / np.clip((T * d).sum(1), .6, 1)[:, None]
        on0 = np.abs(P[:, 0]) < 1e-6 if skip_x0 else np.zeros(len(P), bool)
        if on0.any():
            o[on0, 0] = 0
            o = unit(o)
        p0 = P - o * (gap / 2 + edge) * k
        p1 = P - o * (gap / 2) * k - N * edge
        p2 = p1 - N * depth
        V[L] = p0
        m = len(L)
        ring = np.concatenate([p0, p1, p1, p2])
        nn = np.concatenate([N, unit(o + N * .35), o, o])
        i = np.arange(m)
        j = (i + 1) % m
        keep = ~(on0[i] & on0[j])
        i, j = i[keep], j[keep]
        F = []
        for a, b in ((0, m), (2 * m, 3 * m)):
            F += [np.stack([i + a, i + b, j + b], 1), np.stack([i + a, j + b, j + a], 1)]
        out.append(Geo(ring, np.concatenate(F), nn))
    g2 = g.copy()
    g2.V = V
    out[0] = g2
    return merge(out)


def mirror_half(g):
    """x>=0 half -> full, sharing the seam"""
    return weld(merge([g, g.mx()]))


def surf_loop(P2, place, body, step=0.02, tol=0.0006, closed=True, lift=0.0):
    """2-D outline -> points on the body + normals, reduced to what the curvature needs"""
    q = resample(P2, step, closed)
    P = place(q[:, 0], q[:, 1])
    P = simplify_path(P, tol, closed)
    N = body.normal(P)
    return P + N * lift, N
