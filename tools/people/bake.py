"""Part -> atlas texels + LODs.
A Part is a hi-res triangle mesh whose vertices are already split along UV seams; uv are metres inside a chart.
Low-poly LODs are half-edge collapses (vertex subsets) of the hi-res mesh, so UV correspondence is exact and the
normal map is simply (hi-res normal + texel-level detail) expressed in the low-poly tangent frame three.js derives."""
import ctypes, numpy as np, numba as nb
from scipy import ndimage
import geom
import meshoptimizer as mo


class Part:
    def __init__(s, name, v, f, W, uv, *, n=None, slot=0, layer=0, dens=1., tris=(1000, 300, 80), shade=None, coords=None,
                 tile=1., bake=None, two=False, lock=None, attr_w=1.0, keep=None, alpha=False, share=None, tint=None, fuzz=0., occl=None):
        s.name = name; s.v = np.asarray(v, float); s.f = np.asarray(f, np.int64); s.W = W; s.uv = np.asarray(uv, float)
        s.n = geom.normals(s.v, s.f) if n is None else n
        s.slot, s.layer, s.dens, s.tris, s.shade = slot, layer, dens, tris, shade
        s.coords = coords or {}; s.tile = tile; s.nobake = np.zeros(len(s.f), bool) if bake is None else ~bake
        s.two, s.lock, s.attr_w, s.keep, s.alpha, s.fuzz = two, lock, attr_w, keep, alpha, fuzz
        s.occl = (not alpha) if occl is None else occl; s.tint = tint; s.share = share    # another Part whose texels are reused (mirrored gloves, second boot ...)

    def extent(s):
        return s.uv.min(0), s.uv.max(0)


@nb.njit(cache=True)
def _raster(px, f, h, w, tri, bc):
    for k in range(len(f)):
        a, b, c = px[f[k, 0]], px[f[k, 1]], px[f[k, 2]]
        x0 = max(0, int(np.floor(min(a[0], b[0], c[0]) - .5))); x1 = min(w - 1, int(np.ceil(max(a[0], b[0], c[0]) + .5)))
        y0 = max(0, int(np.floor(min(a[1], b[1], c[1]) - .5))); y1 = min(h - 1, int(np.ceil(max(a[1], b[1], c[1]) + .5)))
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-12: continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                X, Y = x + .5, y + .5
                w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d
                w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d
                w0 = 1 - w1 - w2
                m = min(w0, w1, w2)
                if m >= -1e-6 or (tri[y, x] < 0 and m > -.02):
                    tri[y, x] = k; bc[y, x, 0] = w0; bc[y, x, 1] = w1; bc[y, x, 2] = w2


def raster(uvpx, f, h, w):
    tri = np.full((h, w), -1, np.int32); bc = np.zeros((h, w, 3), np.float32)
    _raster(uvpx.astype(np.float64), f, h, w, tri, bc)
    return tri, bc


def frame_on(tri, bc, v, n, uv, f):
    """T,B,N as three.js getTangentFrame builds them (per-face uv gradients, interpolated normal)"""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    ua, ub, uc = uv[f[:, 0]], uv[f[:, 1]], uv[f[:, 2]]
    e1, e2 = b - a, c - a; d1, d2 = ub - ua, uc - ua
    N = (n[f[tri]] * bc[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    # screen axes may be taken as (e1, e2): q0 = e1, q1 = e2, st0 = d1, st1 = d2 up to orientation, matched by sign below
    q0, q1, s0, s1 = e1[tri], e2[tri], d1[tri], d2[tri]
    q1p, q0p = np.cross(q1, N), np.cross(N, q0)
    T = q1p * s0[:, :1] + q0p * s1[:, :1]; B = q1p * s0[:, 1:] + q0p * s1[:, 1:]
    det = np.maximum((T * T).sum(1), (B * B).sum(1)); k = 1 / np.sqrt(np.maximum(det, 1e-30))
    # orientation of (e1,e2) relative to N: front-facing triangles have cross(q0,q1).N > 0 on screen
    sg = np.sign((np.cross(q0, q1) * N).sum(1)); sg[sg == 0] = 1
    return T * (k * sg)[:, None], B * (k * sg)[:, None], N


_lib = ctypes.CDLL(__import__('glob').glob(mo.__path__[0] + '/_meshoptimizer*.so')[0])
_sz, _fl, _pt = ctypes.c_size_t, ctypes.c_float, ctypes.c_void_p
_lib.meshopt_simplifyWithAttributes.argtypes = [_pt, _pt, _sz, _pt, _sz, _sz, _pt, _sz, _pt, _sz, _pt, _sz, _fl, ctypes.c_uint, _pt]
_lib.meshopt_simplifyWithAttributes.restype = _sz
_lib.meshopt_simplifySloppy.restype = _sz
PRUNE = 1 << 3


def simplify(P, target, base=None, err=1., prune=False):
    """-> (m,3) indices into the hi-res vertices"""
    f = P.f if base is None else base
    if len(f) <= target: return f.copy()
    sc = np.ptp(P.v, 0).max()
    att = np.ascontiguousarray(np.concatenate([P.n * .35 * P.attr_w, P.uv / sc * .15], 1), np.float32)
    w = np.ones(att.shape[1], np.float32)
    pos = np.ascontiguousarray(P.v, np.float32)
    idx = np.ascontiguousarray(f, np.uint32).ravel(); out = np.zeros_like(idx)
    lock = None if P.lock is None else np.ascontiguousarray(P.lock, np.uint8)
    n = _lib.meshopt_simplifyWithAttributes(out.ctypes.data, idx.ctypes.data, len(idx), pos.ctypes.data, len(pos), 12, att.ctypes.data, att.strides[0],
                                            w.ctypes.data, len(w), None if lock is None else lock.ctypes.data, int(target) * 3, err, PRUNE if prune else 0, None)
    return out[:n].reshape(-1, 3).astype(np.int64)


def lp_normals(P, f):
    """vertex normals of a LOD: geometric normals of the low mesh welded by position, blended with the hi-res ones"""
    key = np.round(P.v, 6); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()
    t = P.v[f]; fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    A = np.linalg.norm(fn, axis=1, keepdims=True); u = fn / np.maximum(A, 1e-15)
    N = np.zeros((wid.max() + 1, 3))
    for i in range(3):
        e1 = t[:, (i + 1) % 3] - t[:, i]; e2 = t[:, (i + 2) % 3] - t[:, i]
        an = np.arccos(np.clip((e1 * e2).sum(1) / (np.linalg.norm(e1, axis=1) * np.linalg.norm(e2, axis=1) + 1e-15), -1, 1))
        np.add.at(N, wid[f[:, i]], u * an[:, None])
    N = N[wid]; L = np.linalg.norm(N, axis=1, keepdims=True); N = np.where(L > 1e-9, N / np.maximum(L, 1e-9), P.n)
    m = N * .5 + P.n * .5 if not P.two else P.n
    bad = (N * P.n).sum(1) < 0; m[bad] = P.n[bad]
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)


def fill(img, mask, it=12):
    """push colours outwards into the gutter"""
    if mask.all() or not mask.any(): return img
    i = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return img[i[0], i[1]]


def bake_part(P, ppm, occluder, lod0, ln, rays=24, seed=0):
    """-> albedo (h,w,4), normal/ao (h,w,3), both row 0 = v 0"""
    lo, hi = P.extent(); pad = 3
    w, h = (np.ceil((hi - lo) * ppm) + 2 * pad).astype(int)
    px = (P.uv - lo) * ppm + pad
    f = P.f[~P.nobake]
    tri, bc = raster(px, f, h, w)
    m = tri >= 0; ti, b = tri[m], bc[m].astype(float)
    ii = f[ti]
    I = lambda a: (a[ii] * (b[..., None] if a.ndim > 1 else b)).sum(1)
    p, n = I(P.v), I(P.n); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    ctx = {k: I(np.asarray(a, float)) for k, a in P.coords.items()}
    ctx.update(p=p, n=n, uv=I(P.uv), rng=np.random.default_rng(seed), mask=m, shape=(h, w), ppm=ppm)
    out = P.shade(ctx) if P.shade else {}
    alb = np.ones((len(p), 4)) * [.8, .8, .8, 1]
    if 'albedo' in out: a = np.asarray(out['albedo'], float); alb[:, :3] = a if a.ndim == 2 else a[:, None]
    if 'alpha' in out: alb[:, 3] = out['alpha']
    if out.get('height') is not None:
        H = np.zeros((h, w)); H[m] = out['height']; H = fill(H, m)
        Hx = np.gradient(H, axis=1)[m]; Hy = np.gradient(H, axis=0)[m]
        # surface gradients per texel from the hi-res triangle
        a_, b_, c_ = P.v[f[:, 0]], P.v[f[:, 1]], P.v[f[:, 2]]; ua, ub, uc = px[f[:, 0]], px[f[:, 1]], px[f[:, 2]]
        d1, d2 = ub - ua, uc - ua; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det[np.abs(det) < 1e-12] = 1e-12
        Pu = ((b_ - a_) * d2[:, 1:] - (c_ - a_) * d1[:, 1:]) / det[:, None]; Pv = ((c_ - a_) * d1[:, :1] - (b_ - a_) * d2[:, :1]) / det[:, None]
        Pu, Pv = Pu[ti], Pv[ti]
        lim = lambda q: q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), .25 / ppm) * np.maximum(np.linalg.norm(q, axis=1, keepdims=True), .25 / ppm)
        c = np.cross(Pu, Pv); d = (c * n).sum(1); d = np.where(np.abs(d) < 1e-14, 1e-14, d)
        g = (Hx[:, None] * np.cross(Pv, n) + Hy[:, None] * np.cross(n, Pu)) / d[:, None]
        gl = np.linalg.norm(g, axis=1, keepdims=True); g = g / np.maximum(gl / 1.6, 1)
        n = n - g; n /= np.linalg.norm(n, axis=1, keepdims=True)
    # low-poly frame
    tl, bl = raster(px, lod0[~_flagged(P, lod0)], h, w)
    f0 = lod0[~_flagged(P, lod0)]
    miss = (tl < 0) & m
    if miss.any() and (tl >= 0).any():
        i = ndimage.distance_transform_edt(tl < 0, return_distances=False, return_indices=True)
        tl = tl[i[0], i[1]]; bl = bl[i[0], i[1]]
    if (tl >= 0).any():
        T, B, N = frame_on(tl[m], bl[m].astype(float), P.v, ln, P.uv, f0)
        # least squares in the (non-orthogonal) frame
        M = np.stack([T, B, N], 2)
        d = np.linalg.det(M); ok = np.abs(d) > 1e-4
        q = np.zeros((len(n), 3)); q[:, 2] = 1
        q[ok] = np.linalg.solve(M[ok], n[ok][..., None])[..., 0]
        q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12; bad = q[:, 2] < .15; q[bad, 2] = .15; q /= np.linalg.norm(q, axis=1, keepdims=True)
    else:
        q = np.zeros((len(n), 3)); q[:, 2] = 1
    st = max(1, int(round(ppm / 170)))
    ao = np.zeros((h, w)); am = np.zeros((h, w), bool)
    if occluder is not None and rays:
        yy, xx = np.nonzero(m); s = (yy % st == 0) & (xx % st == 0) if st > 1 else np.ones(len(yy), bool)
        nn = I(P.n); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
        ao[yy[s], xx[s]] = geom.ao(*occluder, p[s], nn[s], rays, .32, seed, bias=.0035); am[yy[s], xx[s]] = True
        ao = fill(ao, am); ao = ndimage.gaussian_filter(ao, .8 * st)
    else: ao[:] = 1
    A = np.zeros((h, w, 4)); A[m] = alb; A = fill(A, m)
    if P.alpha: A[..., 3] = np.where(m, A[..., 3], 0)
    Q = np.zeros((h, w, 3)); Q[..., 2] = 1; Q[m] = q; Q = fill(Q, m)
    if 'cav' in out: C = np.ones((h, w)); C[m] = out['cav']; ao = ao * fill(C, m)
    return A, np.concatenate([Q[..., :2] * .5 + .5, np.clip(ao, 0, 1)[..., None]], 2)


def _flagged(P, f):
    """LOD faces that belong to no-bake regions (inner hems)"""
    if not P.nobake.any(): return np.zeros(len(f), bool)
    k = np.zeros(len(P.v), bool); k[P.f[~P.nobake]] = True
    return ~k[f].all(1)


def split_seams(v, f, uvc, *attrs):
    """per-corner uv -> vertices split where uv differ; returns v, f, uv, attrs..., src index"""
    k = np.concatenate([f.reshape(-1, 1).astype(float), np.round(uvc.reshape(-1, 2), 6)], 1)
    u, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    s = u[:, 0].astype(int)
    return (v[s], inv.reshape(f.shape), uvc.reshape(-1, 2)[i]) + tuple(a[s] for a in attrs) + (s,)


def quad_tris(f, uvc=None):
    """quads (degenerate allowed) -> triangles, carrying per-corner data"""
    a, b = [0, 1, 2], [0, 2, 3]; ok = f[:, 2] != f[:, 3]
    F = np.concatenate([f[:, a], f[ok][:, b]])
    if uvc is None: return F
    return F, np.concatenate([uvc[:, a], uvc[ok][:, b]])
