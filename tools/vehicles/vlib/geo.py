"""Mesh kit: every part is a Geo with explicit vertices, normals, UVs and triangles.

Vehicle space (metres): +X = vehicle's LEFT (nearside), -X = right (offside, UK driver),
-Y = forwards, +Z = up, origin on the ground at the centre. The GLB writer turns this into
glTF space (x, z, -y): Y up, front faces +Z.
"""
import numpy as np

A = np.asarray


class Geo:
    __slots__ = ("V", "N", "UV", "F", "C", "tag")   # tag "shell": cut from the body; the LODs rebuild those from the shell itself

    def __init__(s, V, F, N=None, UV=None, C=None):
        s.tag = None
        s.V = A(V, float).reshape(-1, 3)
        s.F = A(F, np.int64).reshape(-1, 3)
        s.N = None if N is None else A(N, float).reshape(-1, 3)
        s.UV = np.zeros((len(s.V), 2)) if UV is None else A(UV, float).reshape(-1, 2)
        s.C = None if C is None else np.broadcast_to(A(C, float), (len(s.V), 3)).copy()
        if s.N is None:
            renormal(s)

    def copy(s):
        g = Geo.__new__(Geo)
        g.V, g.N, g.UV, g.F = s.V.copy(), s.N.copy(), s.UV.copy(), s.F.copy()
        g.C = None if s.C is None else s.C.copy()
        g.tag = s.tag
        return g

    def move(s, x=0, y=0, z=0):
        if not np.isscalar(x):
            x, y, z = x
        s.V = s.V + A([x, y, z], float)
        return s

    def rot(s, axis, deg, about=(0, 0, 0)):
        R = rotm(axis, deg)
        about = A(about, float)
        s.V = (s.V - about) @ R.T + about
        s.N = s.N @ R.T
        return s

    def mat(s, M):
        M = A(M, float)
        s.V = s.V @ M[:3, :3].T + M[:3, 3]
        s.N = unit(s.N @ np.linalg.inv(M[:3, :3]))
        if np.linalg.det(M[:3, :3]) < 0:
            s.F = s.F[:, ::-1]
        return s

    def scale(s, x=1, y=1, z=1):
        d = A([x, y, z], float)
        s.V = s.V * d
        s.N = unit(s.N / d)
        if x * y * z < 0:
            s.F = s.F[:, ::-1]
        return s

    def mx(s):
        """mirrored copy across x = 0"""
        return s.copy().scale(-1, 1, 1)

    def flip(s):
        s.F = s.F[:, ::-1]
        s.N = -s.N
        return s

    def color(s, c):
        s.C = np.broadcast_to(A(c, float), (len(s.V), 3)).copy()
        return s

    def warp(s, fn, angle=40):
        s.V = A(fn(s.V.copy()), float)
        return renormal(s, angle)

    def uvbox(s, scale=1.0, ox=0., oy=0.):
        """box-projected UVs, `scale` metres per repeat; splits vertices per dominant axis"""
        fn = np.cross(s.V[s.F[:, 1]] - s.V[s.F[:, 0]], s.V[s.F[:, 2]] - s.V[s.F[:, 0]])
        ax = np.argmax(np.abs(fn), 1)
        key = s.F * 3 + ax[:, None]
        u, inv = np.unique(key.ravel(), return_inverse=True)
        vi, a = u // 3, u % 3
        V = s.V[vi]
        uv = np.where((a == 0)[:, None], V[:, [1, 2]], np.where((a == 1)[:, None], V[:, [0, 2]], V[:, [0, 1]]))
        s.V, s.N = V, s.N[vi]
        s.C = None if s.C is None else s.C[vi]
        s.UV = uv / scale + A([ox, oy])
        s.F = inv.reshape(-1, 3)
        return s

    @property
    def tris(s):
        return len(s.F)


def unit(v):
    v = A(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def rotm(axis, deg):
    if isinstance(axis, str):
        axis = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    a = unit(axis)
    t = np.radians(deg)
    K = A([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def merge(gs):
    gs = [g for g in gs if g is not None and len(g.F)]
    if not gs:
        return Geo(np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)))
    o, F = 0, []
    for g in gs:
        F.append(g.F + o)
        o += len(g.V)
    hasc = any(g.C is not None for g in gs)
    C = np.concatenate([np.ones((len(g.V), 3)) if g.C is None else g.C for g in gs]) if hasc else None
    o = Geo(np.concatenate([g.V for g in gs]), np.concatenate(F), np.concatenate([g.N for g in gs]),
            np.concatenate([g.UV for g in gs]), C)
    if all(g.tag for g in gs):
        o.tag = gs[0].tag
    return o


def renormal(g, angle=40):
    """recompute normals from geometry; splits vertices at edges sharper than `angle`"""
    V, F = g.V, g.F
    if not len(F):
        g.N = np.zeros_like(V)
        return g
    _, w = np.unique(np.round(V / 1e-6).astype(np.int64), axis=0, return_inverse=True)
    w = w.ravel()
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    fn = np.cross(b - a, c - a)
    area = np.linalg.norm(fn, axis=1)
    fu = fn / np.maximum(area, 1e-15)[:, None]
    ang = np.zeros((len(F), 3))
    P = V[F]
    for i in range(3):
        e1, e2 = unit(P[:, (i + 1) % 3] - P[:, i]), unit(P[:, (i + 2) % 3] - P[:, i])
        ang[:, i] = np.arccos(np.clip((e1 * e2).sum(1), -1, 1))
    ang *= (area > 1e-13)[:, None]
    # corner lists per welded vertex
    cw = w[F].ravel()
    cf = np.repeat(np.arange(len(F)), 3)
    ca = ang.ravel()
    order = np.argsort(cw, kind="stable")
    starts = np.flatnonzero(np.r_[True, np.diff(cw[order]) > 0, True])
    ct = np.cos(np.radians(angle))
    CN = np.zeros((len(cw), 3))
    for s, e in zip(starts[:-1], starts[1:]):
        idx = order[s:e]
        n = fu[cf[idx]]
        m = (n @ n.T) >= ct
        CN[idx] = m @ (n * ca[idx, None])
    CN = unit(CN)
    key = np.concatenate([F.ravel()[:, None], np.round(CN * 200).astype(np.int64)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    vi = F.ravel()[first]
    g.V, g.UV, g.N = V[vi], g.UV[vi], CN[first]
    if g.C is not None:
        g.C = g.C[vi]
    g.F = inv.reshape(-1, 3)
    return g


# ---------------------------------------------------------------- primitives
def grid(P, N=None, UV=None, closed_u=False, closed_v=False, flip=False):
    """quad grid from P[nu, nv, 3]"""
    P = A(P, float)
    nu, nv = P.shape[:2]
    iu = np.arange(nu if closed_u else nu - 1)
    iv = np.arange(nv if closed_v else nv - 1)
    I, J = np.meshgrid(iu, iv, indexing="ij")
    I2, J2 = (I + 1) % nu, (J + 1) % nv
    a, b, c, d = I * nv + J, I2 * nv + J, I2 * nv + J2, I * nv + J2
    F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
    if flip:
        F = F[:, ::-1]
    return Geo(P.reshape(-1, 3), F, None if N is None else A(N).reshape(-1, 3), None if UV is None else A(UV).reshape(-1, 2))


def rbox(sx, sy, sz, r=0.01, seg=0, at=(0, 0, 0)):
    """rounded box. seg=0: chamfer shaded round (44 tris); seg>=1: real rounding"""
    h = A([sx, sy, sz], float) / 2
    r = min(r, h.min() * 0.98)
    at = A(at, float)
    if seg == 0:
        V, N, F, key = [], [], [], {}
        for ax in range(3):
            for sg in (-1, 1):
                b, c = (ax + 1) % 3, (ax + 2) % 3
                ids = []
                for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = np.zeros(3)
                    p[ax], p[b], p[c] = sg * h[ax], sb * (h[b] - r), sc * (h[c] - r)
                    n = np.zeros(3)
                    n[ax] = sg
                    s3 = np.zeros(3, int)
                    s3[ax], s3[b], s3[c] = sg, sb, sc
                    key[(ax, *s3)] = len(V)
                    ids.append(len(V))
                    V.append(p), N.append(n)
                q = ids if sg > 0 else ids[::-1]
                F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        for ax in range(3):  # edges along ax
            b, c = (ax + 1) % 3, (ax + 2) % 3
            for sb in (-1, 1):
                for sc in (-1, 1):
                    def k(face, sa):
                        s3 = [0, 0, 0]
                        s3[ax], s3[b], s3[c] = sa, sb, sc
                        return key[(face, *s3)]
                    q = [k(b, -1), k(b, 1), k(c, 1), k(c, -1)]
                    if sb * sc < 0:
                        q = q[::-1]
                    q = q[::-1]
                    F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        for s0 in (-1, 1):
            for s1 in (-1, 1):
                for s2 in (-1, 1):
                    t = [key[(0, s0, s1, s2)], key[(1, s0, s1, s2)], key[(2, s0, s1, s2)]]
                    F.append(t if s0 * s1 * s2 > 0 else t[::-1])
        return Geo(A(V) + at, F, N)
    th = np.tan(np.linspace(0, np.pi / 4, seg + 1))
    gs = []
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3
        ub = np.unique(np.round(np.r_[-(h[b] - r) - th * r, (h[b] - r) + th * r], 9))
        uc = np.unique(np.round(np.r_[-(h[c] - r) - th * r, (h[c] - r) + th * r], 9))
        for sg in (-1, 1):
            q = np.zeros((len(ub), len(uc), 3))
            q[..., ax], q[..., b], q[..., c] = sg * h[ax], ub[:, None], uc[None]
            inner = np.clip(q, -(h - r), h - r)
            d = unit(q - inner)
            gs.append(grid(inner + d * r + at, d, flip=sg < 0))
    return merge(gs)


def arc_pts(c, r, a0, a1, n):
    t = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], 1)


def lathe(prof, n=32, axis="x", smooth=35, a0=0, a1=360):
    """revolve prof [(r, h)...] about an axis; h runs along the axis. Winding: outward when
    walking the profile with the solid on the right-hand side; use .flip() when needed"""
    p = A(prof, float)
    closed = abs(a1 - a0) >= 360
    t = np.radians(np.linspace(a0, a1, n, endpoint=not closed))
    r, h = p[:, 0][:, None], p[:, 1][:, None]
    c, s = np.cos(t)[None], np.sin(t)[None]
    H = np.broadcast_to(h, (len(p), n))
    P = {"x": [H, r * c, r * s], "y": [r * s, H, r * c], "z": [r * c, r * s, H]}[axis]
    P = np.stack(P, -1)
    # split profile at sharp corners so shading stays crisp
    d = unit(np.diff(p, axis=0))
    nr = np.stack([d[:, 1], -d[:, 0]], 1)
    gs, st = [], 0
    vn = np.zeros((len(p), 2, 2))
    cosl = np.cos(np.radians(smooth))
    runs = []
    for i in range(1, len(d)):
        if (d[i] * d[i - 1]).sum() < cosl:
            runs.append((st, i)), None
            st = i
    runs.append((st, len(d)))
    for s0, e0 in runs:
        idx = np.arange(s0, e0 + 1)
        nn = np.zeros((len(idx), 2))
        nn[:-1] += nr[s0:e0]
        nn[1:] += nr[s0:e0]
        nn = unit(nn)
        nrad, nh = nn[:, 0][:, None], nn[:, 1][:, None]
        NH = np.broadcast_to(nh, (len(idx), n))
        N = {"x": [NH, nrad * c, nrad * s], "y": [nrad * s, NH, nrad * c], "z": [nrad * c, nrad * s, NH]}[axis]
        N = np.stack(N, -1)
        g = grid(P[idx], N, closed_v=closed)
        a, b, cc = (g.V[g.F[:, k]] for k in range(3))
        ok = np.linalg.norm(np.cross(b - a, cc - a), axis=1) > 1e-12
        g.F = g.F[ok]
        gs.append(g)
    g = merge(gs)
    a, b, cc = (g.V[g.F[:, k]] for k in range(3))
    fn = np.cross(b - a, cc - a)
    bad = (fn * g.N[g.F].mean(1)).sum(1) < 0
    g.F[bad] = g.F[bad][:, ::-1]
    return g


def simplify_path(P, tol=0.0008, closed=False):
    """Douglas-Peucker in 3D"""
    P = A(P, float)
    if closed:
        k = np.argmax(((P - P[0]) ** 2).sum(1))
        a = simplify_path(P[: k + 1], tol)
        b = simplify_path(np.r_[P[k:], P[:1]], tol)
        return np.r_[a[:-1], b[:-1]]
    keep = np.zeros(len(P), bool)
    keep[[0, -1]] = True
    st = [(0, len(P) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1:
            continue
        d = P[j] - P[i]
        L = np.linalg.norm(d)
        q = P[i + 1: j] - P[i]
        dist = np.linalg.norm(q, axis=1) if L < 1e-9 else np.linalg.norm(q - np.outer(np.clip(q @ d / L ** 2, 0, 1), d), axis=1)
        k = np.argmax(dist)
        if dist[k] > tol:
            keep[i + 1 + k] = True
            st += [(i, i + 1 + k), (i + 1 + k, j)]
    return P[keep]


def catmull(P, n=8, closed=False):
    """smooth curve through points (centripetal Catmull-Rom)"""
    P = A(P, float)
    Q = np.r_[P[-1:], P, P[:2]] if closed else np.r_[2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1: i + 3]
        t0 = 0
        t1 = t0 + np.linalg.norm(p1 - p0) ** .5 + 1e-9
        t2 = t1 + np.linalg.norm(p2 - p1) ** .5 + 1e-9
        t3 = t2 + np.linalg.norm(p3 - p2) ** .5 + 1e-9
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed:
        out.append(P[-1:])
    return np.concatenate(out)


def fillet_path(P, r, n=5):
    """polyline with rounded corners"""
    P = A(P, float)
    rr = np.broadcast_to(A(r, float), (len(P),))
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u, v = unit(a - b), unit(c - b)
        ang = np.arccos(np.clip(u @ v, -1, 1))
        if ang > np.pi - 1e-3 or rr[i] <= 0:
            out.append(b)
            continue
        d = min(rr[i] / np.tan(ang / 2), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b))
        R = d * np.tan(ang / 2)
        ctr = b + unit(u + v) * (R / np.sin(ang / 2))
        e1 = unit(b + u * d - ctr)
        e2 = b + v * d - ctr
        e2 = unit(e2 - e1 * (e2 @ e1))
        th = np.linspace(0, np.pi - ang, n)
        out += [ctr + R * (np.cos(t) * e1 + np.sin(t) * e2) for t in th]
    out.append(P[-1])
    return A(out)


def sweep(P, prof, up=None, closed=False, prof_closed=True, caps=True, smooth=40, twist=0):
    """sweep profile [(side, up)...] along P. `up` = per-point (or constant) frame normal"""
    P = A(P, float)
    n = len(P)
    if closed:
        T = unit(np.roll(P, -1, 0) - P) + unit(P - np.roll(P, 1, 0))
    else:
        d = unit(np.diff(P, axis=0))
        T = np.zeros_like(P)
        T[:-1] += d
        T[1:] += d
    T = unit(T)
    if up is None:  # parallel transport
        U = np.zeros_like(P)
        a = A([0, 0, 1.]) if abs(T[0, 2]) < .9 else A([1., 0, 0])
        u = unit(a - T[0] * (a @ T[0]))
        U[0] = u
        for i in range(1, n):
            u = unit(u - T[i] * (u @ T[i]))
            U[i] = u
    else:
        U = np.broadcast_to(A(up, float), P.shape)
        U = unit(U - T * (U * T).sum(1, keepdims=True))
    S = np.cross(T, U)
    prof = A(prof, float)
    m = len(prof)
    # mitre: stretch side offset at bends
    if closed or n > 2:
        d1 = unit(np.roll(P, -1, 0) - P)
        if not closed:
            d1[-1] = T[-1]
        k = 1 / np.clip((d1 * T).sum(1), .5, 1)
    else:
        k = np.ones(n)
    # bend plane direction
    pc = prof_closed
    dseg = unit((np.roll(prof, -1, 0) - prof) if pc else np.diff(prof, axis=0))
    nseg = np.stack([dseg[:, 1], -dseg[:, 0]], 1)
    area = 0.5 * np.sum(prof[:, 0] * np.roll(prof[:, 1], -1) - np.roll(prof[:, 0], -1) * prof[:, 1])
    if pc and area < 0:
        nseg = -nseg
    cosl = np.cos(np.radians(smooth))
    # expand profile vertices with split normals
    pv, pn, segs = [], [], []
    ns = len(dseg)
    start = {}
    for i in range(ns):
        ids = []
        for end in (0, 1):
            vi = (i + end) % m
            j = i - 1 if end == 0 else i + 1
            has = pc or 0 <= j < ns
            nn = nseg[i]
            if has and (nseg[j % ns] @ nseg[i]) > cosl:
                nn = unit(nseg[i] + nseg[j % ns])
                kk = (vi, "s")
            else:
                kk = (vi, i)
            if kk not in start:
                start[kk] = len(pv)
                pv.append(prof[vi]), pn.append(nn)
            ids.append(start[kk])
        segs.append(ids)
    pv, pn = A(pv), A(pn)
    q = len(pv)
    bend = np.roll(P, -1, 0) - 2 * P + np.roll(P, 1, 0)
    if not closed:
        bend[[0, -1]] = 0
    bs = (bend * S).sum(1)
    bu = (bend * U).sum(1)
    ks = np.where(np.abs(bs) > np.abs(bu), k, 1)
    ku = np.where(np.abs(bs) > np.abs(bu), 1, k)
    V = P[:, None] + S[:, None] * pv[None, :, :1] * ks[:, None, None] + U[:, None] * pv[None, :, 1:] * ku[:, None, None]
    N = S[:, None] * pn[None, :, :1] + U[:, None] * pn[None, :, 1:]
    F = []
    rng = n if closed else n - 1
    i0 = np.arange(rng)
    i1 = (i0 + 1) % n
    for a, b in segs:
        F.append(np.stack([i0 * q + a, i1 * q + a, i1 * q + b], 1))
        F.append(np.stack([i0 * q + a, i1 * q + b, i0 * q + b], 1))
    F = np.concatenate(F)
    V, N = V.reshape(-1, 3), N.reshape(-1, 3)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    bad = (fn * N[F].mean(1)).sum(1) < 0
    F[bad] = F[bad][:, ::-1]
    g = Geo(V, F, N)
    if caps and pc and not closed:
        cs = [g]
        tri = earclip(prof)
        for i, sg in ((0, -1), (n - 1, 1)):
            v = P[i] + S[i] * prof[:, :1] + U[i] * prof[:, 1:]
            c = Geo(v, tri, np.repeat(T[i][None] * sg, m, 0))
            nn = np.cross(v[tri[0][1]] - v[tri[0][0]], v[tri[0][2]] - v[tri[0][0]])
            if (nn @ T[i]) * sg < 0:
                c.F = c.F[:, ::-1]
            cs.append(c)
        g = merge(cs)
    return g


def circle(r, n=8, ry=None, a0=0.):
    t = np.arange(n) / n * 2 * np.pi + a0
    return np.stack([r * np.cos(t), (ry or r) * np.sin(t)], 1)


def tube(P, r, n=8, closed=False, caps=True):
    return sweep(P, circle(r, n), closed=closed, caps=caps, smooth=80)


def earclip(poly):
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    t = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in poly]])
    return A(t, int)


def flat(poly, up=(0, 0, 1), side=(1, 0, 0), at=(0, 0, 0), uv=None):
    """filled planar polygon; poly in (side, up x side...) coordinates: P = at + side*u + v*(up^side)"""
    poly = A(poly, float)
    side, up = unit(side), unit(up)
    w = np.cross(up, side)
    V = A(at, float) + poly[:, :1] * side + poly[:, 1:] * w
    F = earclip(poly)
    n = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
    if n @ up < 0:
        F = F[:, ::-1]
    g = Geo(V, F, np.repeat(up[None], len(V), 0))
    if uv is not None:
        lo, hi = poly.min(0), poly.max(0)
        t = (poly - lo) / (hi - lo)
        g.UV = np.stack([uv[0] + (uv[2] - uv[0]) * t[:, 0], uv[1] + (uv[3] - uv[1]) * t[:, 1]], 1)
    return g


def extrude(poly, h, up=(0, 0, 1), side=(1, 0, 0), at=(0, 0, 0), bevel=0.0, back=False):
    """extruded polygon with a shaded chamfer on the top edge"""
    from shapely.geometry import Polygon
    poly = A(poly, float)
    if 0.5 * np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]) < 0:
        poly = poly[::-1]
    side, up = unit(side), unit(up)
    w = np.cross(up, side)
    at = A(at, float)
    m = len(poly)
    e = unit(np.roll(poly, -1, 0) - poly)
    ne = np.stack([e[:, 1], -e[:, 0]], 1)          # outward for ccw
    np_ = np.roll(ne, 1, 0)
    vn = unit(ne + np_)
    k = 1 / np.clip((vn * ne).sum(1), .35, 1)
    top = poly - vn * (bevel * k)[:, None]

    def P3(q, z):
        return at + q[:, :1] * side + q[:, 1:] * w + up * z
    gs = [Geo(P3(top, h), earclip(top), np.repeat(up[None], m, 0))]
    n3 = ne[:, :1] * side + ne[:, 1:] * w
    vn3 = vn[:, :1] * side + vn[:, 1:] * w
    sm = (ne * np_).sum(1) > .75
    for i in range(m):
        j = (i + 1) % m
        a, b = poly[i: i + 1], poly[j: j + 1]
        na = vn3[i] if sm[i] else n3[i]
        nb = vn3[j] if sm[j] else n3[i]
        V = np.concatenate([P3(a, 0), P3(b, 0), P3(b, h - bevel), P3(a, h - bevel)])
        gs.append(Geo(V, [(0, 1, 2), (0, 2, 3)], [na, nb, nb, na]))
        if bevel:
            V = np.concatenate([P3(a, h - bevel), P3(b, h - bevel), P3(top[j: j + 1], h), P3(top[i: i + 1], h)])
            gs.append(Geo(V, [(0, 1, 2), (0, 2, 3)], [na, nb, up, up]))
    if back:
        gs.append(Geo(P3(poly, 0), earclip(poly)[:, ::-1], np.repeat(-up[None], m, 0)))
    g = merge(gs)
    fn = np.cross(g.V[g.F[:, 1]] - g.V[g.F[:, 0]], g.V[g.F[:, 2]] - g.V[g.F[:, 0]])
    bad = (fn * g.N[g.F].mean(1)).sum(1) < 0
    g.F[bad] = g.F[bad][:, ::-1]
    return g


# ---------------------------------------------------------------- 2D shapes
def rpoly(pts, r, n=6):
    """polygon with rounded corners; r scalar or per corner"""
    pts = A(pts, float)
    m = len(pts)
    r = np.broadcast_to(A(r, float), (m,))
    out = []
    for i in range(m):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % m]
        if r[i] <= 0:
            out.append(b[None])
            continue
        q = fillet_path(np.stack([np.r_[a, 0], np.r_[b, 0], np.r_[c, 0]]), r[i], n)[1:-1, :2]
        out.append(q)
    return np.concatenate(out)


def rrect(u0, v0, u1, v1, r, n=6):
    return rpoly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], r, n)


def resample(P, step, closed=True):
    P = A(P, float)
    Q = np.r_[P, P[:1]] if closed else P
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n = max(3, int(np.ceil(d[-1] / step)))
    # keep original corners: subdivide each segment
    out = []
    for i in range(len(Q) - 1):
        k = max(1, int(np.ceil((d[i + 1] - d[i]) / step)))
        t = np.linspace(0, 1, k, endpoint=False)[:, None]
        out.append(Q[i] * (1 - t) + Q[i + 1] * t)
    if not closed:
        out.append(Q[-1:])
    return np.concatenate(out)


def offset2(poly, d):
    from shapely.geometry import Polygon
    g = Polygon(poly).buffer(d, join_style="mitre" if d > 0 else "round")
    return A(g.exterior.coords)[:-1]


def sd_poly(u, v, poly):
    """signed distance (negative inside) to a closed polygon"""
    u, v = np.broadcast_arrays(A(u, float), A(v, float))
    sh = u.shape
    p = np.stack([u.ravel(), v.ravel()], 1)
    poly = A(poly, float)
    lo, hi = poly.min(0), poly.max(0)
    q = np.maximum(np.maximum(lo - p, p - hi), 0)
    out = np.linalg.norm(q, axis=1) + 0.03
    near = np.flatnonzero(out < 0.06)
    a = poly
    b = np.roll(poly, -1, 0)
    e = b - a
    L2 = np.maximum((e ** 2).sum(1), 1e-18)
    for c in np.array_split(near, max(1, len(near) * len(a) // 4_000_000 + 1)):
        w = p[c, None] - a[None]
        t = np.clip((w * e[None]).sum(-1) / L2, 0, 1)
        d2 = ((w - t[..., None] * e[None]) ** 2).sum(-1).min(1)
        ya, yb = a[:, 1][None], b[:, 1][None]
        pc = p[c]
        cond = (ya > pc[:, 1:]) != (yb > pc[:, 1:])
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = (b[:, 0] - a[:, 0])[None] * (pc[:, 1:] - ya) / (yb - ya) + a[:, 0][None]
        ins = (cond & (pc[:, :1] < xi)).sum(1) % 2 == 1
        out[c] = np.sqrt(d2) * np.where(ins, -1, 1)
    return out.reshape(sh)
