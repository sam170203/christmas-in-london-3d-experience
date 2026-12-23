"""Mesh helpers: subdivision with attributes, SDF grids, an XPBD cloth solver, UV-space rasteriser, AO."""
import numpy as np, numba as nb
from scipy import ndimage, sparse
from scipy.spatial import cKDTree
import trimesh


def tris(f):
    f = np.asarray(f)
    if f.shape[1] == 3: return f
    a, b = f[:, [0, 1, 2]], f[:, [0, 2, 3]]
    return np.concatenate([a, b[b[:, 1] != b[:, 2]]])


def normals(v, f):
    t = tris(f)
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    N = np.zeros_like(v)
    for i in range(3): np.add.at(N, t[:, i], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def compact(f, *attrs):
    """drop unused vertices -> f, attrs..., (old index)"""
    u, inv = np.unique(f, return_inverse=True)
    return (inv.reshape(f.shape),) + tuple(a[u] for a in attrs) + (u,)


def edges(f):
    e = []
    k = f.shape[1]
    for i in range(k): e.append(f[:, [i, (i + 1) % k]])
    e = np.sort(np.concatenate(e), 1); e = e[e[:, 0] != e[:, 1]]
    return np.unique(e, axis=0)


def boundary_loops(f):
    """ordered vertex loops along open edges, direction as in the faces"""
    k = f.shape[1]; d = {}
    for i in range(k):
        for a, b in f[:, [i, (i + 1) % k]].tolist():
            if a != b: d[(a, b)] = 1
    nx = {a: b for (a, b) in d if (b, a) not in d}
    L = []
    while nx:
        s = next(iter(nx)); l = [s]; c = nx.pop(s)
        while c != s and c in nx: l.append(c); c = nx.pop(c)
        L.append(np.array(l))
    return sorted(L, key=len, reverse=True)


def subdivide(v, f, *attrs, smooth=True):
    """Catmull-Clark (quads; triangles stored as degenerate quads) with linear attributes."""
    f = np.asarray(f); n = len(v)
    tri = f[:, 2] == f[:, 3]
    fc = v[f].mean(1); fc[tri] = v[f[tri, :3]].mean(1)
    E = np.stack([f, np.roll(f, -1, 1)], 2).reshape(-1, 2)
    Es = np.sort(E, 1); ok = Es[:, 0] != Es[:, 1]
    ue, inv = np.unique(Es, axis=0, return_inverse=True); inv = inv.ravel()
    fi = np.repeat(np.arange(len(f)), 4)
    cnt = np.zeros(len(ue)); np.add.at(cnt, inv[ok], 1)
    fs = np.zeros((len(ue), 3)); np.add.at(fs, inv[ok], fc[fi[ok]])
    mid = v[ue].mean(1)
    ep = mid.copy(); inn = cnt == 2
    if smooth: ep[inn] = (v[ue[inn]].sum(1) + fs[inn]) / 4
    nv = v.copy()
    good = ue[:, 0] != ue[:, 1]
    if smooth:
        val = np.zeros(n); R = np.zeros((n, 3)); Q = np.zeros((n, 3)); fn = np.zeros(n)
        g = ue[good]; gm = mid[good]
        for i in (0, 1): np.add.at(val, g[:, i], 1); np.add.at(R, g[:, i], gm)
        for i in range(4):
            m = np.ones(len(f), bool) if i < 3 else ~tri
            np.add.at(Q, f[m, i], fc[m]); np.add.at(fn, f[m, i], 1)
        bnd = np.zeros(n, bool); be = ue[(cnt == 1) & good]; bnd[be.ravel()] = True
        i = (~bnd) & (val > 0)
        k = val[i, None]
        nv[i] = (Q[i] / fn[i, None] + 2 * R[i] / k + (k - 3) * v[i]) / k
        B = np.zeros((n, 3)); bc = np.zeros(n); bm = v[be].mean(1)
        for j in (0, 1): np.add.at(B, be[:, j], bm); np.add.at(bc, be[:, j], 1)
        j = bnd & (bc == 2); nv[j] = .5 * v[j] + .25 * B[j]
    V = np.concatenate([nv, ep, fc])
    e = inv.reshape(-1, 4) + n; c = np.arange(len(f)) + n + len(ue)
    q = []
    for i in range(4):
        a = np.stack([f[:, i], e[:, i], c, e[:, i - 1]], 1)
        if i == 2: a[tri, 3] = e[tri, 1]; a[tri, 1] = e[tri, 3]
        q.append(a if i < 3 else a[~tri])
    # triangle: corner 2 edges are (1,2) and (2->0 stored at slot 3)
    F = np.concatenate(q)
    A = []
    for a in attrs:
        fa = a[f].mean(1); fa[tri] = a[f[tri, :3]].mean(1)
        A.append(np.concatenate([a, a[ue].mean(1), fa]))
    F, V, *A, _ = compact(F, V, *A)
    return (V, F, *A)


def lap_matrix(n, e):
    d = np.ones(len(e))
    A = sparse.coo_matrix((np.r_[d, d], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    k = np.asarray(A.sum(1)).ravel(); k[k == 0] = 1
    return sparse.diags(1 / k) @ A


def smooth(x, f, it=1, lam=.5, mask=None, e=None):
    e = edges(f) if e is None else e
    L = lap_matrix(len(x), e)
    for _ in range(it):
        d = lam * (L @ x - x)
        x = x + (d if mask is None else d * (mask[:, None] if x.ndim > 1 else mask))
    return x


# ------------------------------------------------------------------------------------ SDF
class SDF:
    """signed distance (negative inside) of a closed-ish mesh on a regular grid"""
    def __init__(self, v, f, h=.008, pad=.12, lo=None, hi=None, sigma=.8):
        self.h = h
        self.lo = np.asarray(v.min(0) - pad if lo is None else lo, float); hi = v.max(0) + pad if hi is None else hi
        n = np.ceil((hi - self.lo) / h).astype(int) + 1; self.n = n
        occ = np.zeros(n, bool)
        for ax in (0, 1, 2):   # vote of three parity casts, tolerates small holes
            occ = occ.astype(np.int8) + _parity(v, tris(f), self.lo, h, n, ax) if ax == 0 else occ + _parity(v, tris(f), self.lo, h, n, ax)
        occ = occ >= 2
        d = ndimage.distance_transform_edt(~occ) - ndimage.distance_transform_edt(occ)
        d = np.where(d > 0, d - .5, d + .5) * h
        self.d = ndimage.gaussian_filter(d, sigma).astype(np.float32)

    def __call__(self, p):
        return ndimage.map_coordinates(self.d, ((p - self.lo) / self.h).T, order=1, mode='nearest')

    def grad(self, p):
        e = self.h; g = np.stack([self(p + d) - self(p - d) for d in np.eye(3) * e], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def _parity(v, t, lo, h, n, ax):
    o = [a for a in (0, 1, 2) if a != ax]
    m = trimesh.Trimesh(v, t, process=False)
    g = np.stack(np.meshgrid(np.arange(n[o[0]]), np.arange(n[o[1]]), indexing='ij'), -1).reshape(-1, 2)
    org = np.zeros((len(g), 3)); org[:, o[0]] = lo[o[0]] + (g[:, 0] + .013) * h; org[:, o[1]] = lo[o[1]] + (g[:, 1] + .017) * h
    org[:, ax] = lo[ax] - 1
    d = np.zeros((len(g), 3)); d[:, ax] = 1
    loc, ray, _ = m.ray.intersects_location(org, d, multiple_hits=True)
    c = np.zeros((len(g), n[ax] + 1), np.int32)
    k = np.clip(np.ceil((loc[:, ax] - lo[ax]) / h).astype(int), 0, n[ax])
    np.add.at(c, (ray, k), 1)
    ins = (np.cumsum(c, 1)[:, :-1] % 2).astype(np.int8)
    a = ins.reshape(n[o[0]], n[o[1]], n[ax])
    return np.moveaxis(a, 2, ax)


# ------------------------------------------------------------------------------------ cloth
@nb.njit(cache=True, fastmath=True)
def _xpbd(x, p, w, ea, eb, L, comp, sd, lo, h, thick, fric, g, wind, steps, sub, damp, tgt, tk):
    n = len(x); m = len(ea); dt = 1. / 60 / sub
    nx, ny, nz = sd.shape
    lam = np.zeros(m)
    for s in range(steps * sub):
        for i in range(n):
            if w[i] == 0: p[i] = x[i]; continue
            for k in range(3):
                vel = (x[i, k] - p[i, k]) * damp
                p[i, k] = x[i, k]
                x[i, k] += vel + (g[k] + wind[i, k]) * dt * dt
        lam[:] = 0
        for c in range(m):
            a, b = ea[c], eb[c]
            ws = w[a] + w[b]
            if ws == 0: continue
            dx, dy, dz = x[a, 0] - x[b, 0], x[a, 1] - x[b, 1], x[a, 2] - x[b, 2]
            l = (dx * dx + dy * dy + dz * dz) ** .5 + 1e-12
            C = l - L[c]
            al = comp[c] / (dt * dt)
            q = -C / (ws + al) / l
            x[a, 0] += w[a] * q * dx; x[a, 1] += w[a] * q * dy; x[a, 2] += w[a] * q * dz
            x[b, 0] -= w[b] * q * dx; x[b, 1] -= w[b] * q * dy; x[b, 2] -= w[b] * q * dz
        for i in range(n):
            if w[i] == 0: continue
            if tk[i] > 0:
                for k in range(3): x[i, k] += (tgt[i, k] - x[i, k]) * tk[i]
            fx, fy, fz = (x[i, 0] - lo[0]) / h, (x[i, 1] - lo[1]) / h, (x[i, 2] - lo[2]) / h
            ix, iy, iz = int(fx), int(fy), int(fz)
            if ix < 1 or iy < 1 or iz < 1 or ix > nx - 3 or iy > ny - 3 or iz > nz - 3: continue
            u, v_, t = fx - ix, fy - iy, fz - iz
            d = 0.; gx = 0.; gy = 0.; gz = 0.
            for a in range(2):
                for b in range(2):
                    for c in range(2):
                        q = sd[ix + a, iy + b, iz + c]
                        wa, wb, wc = (u if a else 1 - u), (v_ if b else 1 - v_), (t if c else 1 - t)
                        d += wa * wb * wc * q
                        gx += (1 if a else -1) * wb * wc * q; gy += (1 if b else -1) * wa * wc * q; gz += (1 if c else -1) * wa * wb * q
            pen = thick[i] - d
            if pen > 0:
                gl = (gx * gx + gy * gy + gz * gz) ** .5 + 1e-9
                gx /= gl; gy /= gl; gz /= gl
                x[i, 0] += gx * pen; x[i, 1] += gy * pen; x[i, 2] += gz * pen
                # friction: remove a share of the tangential slide
                dx, dy, dz = x[i, 0] - p[i, 0], x[i, 1] - p[i, 1], x[i, 2] - p[i, 2]
                dn = dx * gx + dy * gy + dz * gz
                x[i, 0] -= fric * (dx - dn * gx); x[i, 1] -= fric * (dy - dn * gy); x[i, 2] -= fric * (dz - dn * gz)
    return x


def cloth(v, f, sdf, thick=.012, stretch=1.0, bend=2e-6, steps=60, sub=8, fric=.35, pin=None, comp=1e-9, damp=.985,
          wind=None, rest=None, target=None, tk=None, gravity=9.8, seed=0):
    """v,f quads. stretch: rest length scale (scalar or per-vertex) -> >1 makes the cloth wrinkle."""
    rest = v if rest is None else rest
    e = edges(f)
    q = f[f[:, 2] != f[:, 3]]
    diag = np.concatenate([q[:, [0, 2]], q[:, [1, 3]]])
    # bending: vertex to second neighbour across quads
    A = sparse.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(v),) * 2).tocsr()
    from collections import defaultdict
    ef = defaultdict(list)
    for a, b, c, d in q.tolist():
        ef[(min(a, b), max(a, b))].append((d, c) if a < b else (c, d)); ef[(min(b, c), max(b, c))].append((a, d) if b < c else (d, a))
        ef[(min(c, d), max(c, d))].append((b, a) if c < d else (a, b)); ef[(min(d, a), max(d, a))].append((c, b) if d < a else (b, c))
    bd = [(p[0][i], p[1][i]) for p in ef.values() if len(p) == 2 for i in (0, 1)]
    bd = np.unique(np.sort(np.array(bd), 1), axis=0)
    st = np.broadcast_to(np.asarray(stretch, float), (len(v),))
    C = np.concatenate([e, diag, bd])
    cp = np.r_[np.full(len(e), comp), np.full(len(diag), comp * 40), np.full(len(bd), bend)]
    L = np.linalg.norm(rest[C[:, 0]] - rest[C[:, 1]], axis=1) * (st[C[:, 0]] + st[C[:, 1]]) / 2
    r = np.random.default_rng(seed); o = r.permutation(len(C)); C, cp, L = C[o], cp[o], L[o]
    w = np.ones(len(v)) if pin is None else 1. - pin
    x = v.copy() + r.normal(0, 1e-4, v.shape) * w[:, None]; p = x.copy()
    wind = np.zeros_like(v) if wind is None else wind
    target = v if target is None else target; tk = np.zeros(len(v)) if tk is None else tk
    th = np.broadcast_to(np.asarray(thick, float), (len(v),)).copy()
    return _xpbd(x, p, w, C[:, 0].astype(np.int64), C[:, 1].astype(np.int64), L, cp, sdf.d, sdf.lo, sdf.h, th, fric,
                 np.array([0, -gravity, 0.]), wind, steps, sub, damp, target, tk)


# ------------------------------------------------------------------------------------ transfer
def closest(v, f, p, chunk=20000):
    """closest surface point: triangle ids and barycentrics (kd-tree over triangle centres, exact test)"""
    t = tris(f); c = v[t].mean(1)
    _, k = cKDTree(c).query(p, 12)
    A, B, C = v[t[k, 0]], v[t[k, 1]], v[t[k, 2]]
    bc = _bary_closest(p[:, None], A, B, C)
    q = (bc[..., None] * np.stack([A, B, C], 2)).sum(2)
    d = np.linalg.norm(q - p[:, None], axis=2); j = d.argmin(1); r = np.arange(len(p))
    return t[k[r, j]], bc[r, j], d[r, j]


def _bary_closest(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a
    d00, d01, d11 = (ab * ab).sum(-1), (ab * ac).sum(-1), (ac * ac).sum(-1)
    d20, d21 = (ap * ab).sum(-1), (ap * ac).sum(-1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; u = 1 - v - w
    ins = (u >= 0) & (v >= 0) & (w >= 0)
    # edges
    def seg(p, a, b):
        t = np.clip(((p - a) * (b - a)).sum(-1) / np.maximum(((b - a) ** 2).sum(-1), 1e-18), 0, 1)
        return t, ((a + t[..., None] * (b - a) - p) ** 2).sum(-1)
    t1, e1 = seg(p, a, b); t2, e2 = seg(p, b, c); t3, e3 = seg(p, c, a)
    k = np.stack([e1, e2, e3], -1).argmin(-1); z = np.zeros_like(t1)
    E = np.stack([np.stack([1 - t1, t1, z], -1), np.stack([z, 1 - t2, t2], -1), np.stack([t3, z, 1 - t3], -1)], -2)
    ed = np.take_along_axis(E, k[..., None, None].repeat(3, -1), -2)[..., 0, :]
    return np.where(ins[..., None], np.stack([u, v, w], -1), ed)


def transfer(v, f, attr, p):
    t, b, _ = closest(v, f, p)
    return (attr[t] * b[..., None]).sum(1)


# ------------------------------------------------------------------------------------ noise
def noise3(p, seed=0):
    """smooth value noise in [-1,1]"""
    r = np.random.default_rng(seed); T = r.uniform(-1, 1, (32, 32, 32)).astype(np.float32)
    p = np.asarray(p, float); return ndimage.map_coordinates(T, (p.reshape(-1, 3) % 32).T, order=3, mode='grid-wrap', prefilter=False).reshape(p.shape[:-1])


def fbm(p, o=4, seed=0, gain=.5):
    s = 0; a = 1; t = 0
    for i in range(o): s = s + a * noise3(p * 2 ** i, seed + i); t += a; a *= gain
    return s / t


# ------------------------------------------------------------------------------------ AO
def ao(v, f, p, n, rays=48, dist=.35, seed=0, bias=.002, extra=None):
    """ambient occlusion (0..1) for points p with normals n against mesh v,f"""
    t = tris(f); m = trimesh.Trimesh(v, t, process=False)
    r = np.random.default_rng(seed)
    out = np.zeros(len(p))
    a = np.abs(n[:, [1]]) > .9
    up = np.where(a, [[1., 0, 0]], [[0, 1., 0]])
    tx = np.cross(up, n); tx /= np.linalg.norm(tx, axis=1, keepdims=True); ty = np.cross(n, tx)
    for k in range(rays):
        u = (k + r.random(len(p))) / rays; ph = 2 * np.pi * ((k * .61803) % 1 + r.random(len(p)) * .15)
        s = np.sqrt(u); z = np.sqrt(1 - u)
        d = tx * (s * np.cos(ph))[:, None] + ty * (s * np.sin(ph))[:, None] + n * z[:, None]
        tri, ray, loc = _first(m, p + n * bias, d)
        h = np.full(len(p), np.inf); h[ray] = np.linalg.norm(loc - p[ray], axis=1)
        out += np.clip(h / dist, 0, 1) ** .7
    return out / rays


def _first(m, o, d):
    tri = m.ray.intersects_first(o, d); ray = np.nonzero(tri >= 0)[0]; ti = tri[ray]
    a = m.vertices[m.faces[ti, 0]]; nn = np.cross(m.vertices[m.faces[ti, 1]] - a, m.vertices[m.faces[ti, 2]] - a)
    t = ((a - o[ray]) * nn).sum(1) / ((d[ray] * nn).sum(1) + 1e-15)
    return ti, ray, o[ray] + d[ray] * t[:, None]
