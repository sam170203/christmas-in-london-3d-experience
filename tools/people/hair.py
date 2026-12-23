"""Hair. Three ingredients: (1) an opaque shell lofted from guide strands or lifted off the scalp, with real strand
grooves baked from the hi-res surface, (2) loose alpha-tested locks laid over it so the outline breaks up,
(3) fibre cards for curls. Everything is stored as luminance and tinted by slot 4."""
import numpy as np
import geom, mh, bake
from bake import Part
from mh import BI, NB
from scipy import ndimage as ndi
from geom import fbm, noise3
from wear import *
from wear import _ring_quads
import head as Hd


# ------------------------------------------------------------------ shared strand sheets (one tile for the whole crowd)
def sheet(name, w, h, shade, dens, layer=HAIRL):
    R, C = 5, 5; x = np.linspace(0, w, C); y = np.linspace(0, h, R)
    v = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2); i = np.arange(R * C).reshape(R, C); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    p = np.stack([v[:, 0], v[:, 1] + 5, 0 * v[:, 0]], 1)
    s = Part(name, p, bake.quad_tris(q), bone_w(Head=1)(p), v, slot=0, layer=layer, tris=(32, 0, 0), shade=shade, dens=dens, alpha=True, two=True)
    return s


NLOCK, LW, LH = 4, .030, .24


def sheets():
    """locks: 4 variants side by side, root at v = 0, tip at v = LH. fur / curl: tiles for cards (root v = 0 .. .05)"""
    def lock(c):
        u, v = c['uv'][:, 0] / LW, c['uv'][:, 1] / LH; k = np.floor(np.clip(u, 0, NLOCK - 1e-4)); x = (u - k) * 2 - 1; sd = k * 13.7
        wob = .10 * np.sin(v * 9 + sd) * v; s = x - wob
        st = noise3(np.stack([s * 11 + sd, v * 1.3 + sd, 0 * v], 1), 1) + .7 * noise3(np.stack([s * 24 + sd, v * 2.2, 0 * v + 5], 1), 2)
        half = .92 * (1 - .75 * ss(v, .45, 1.0)) * ss(v, -.06, .04) + .0
        fray = noise3(np.stack([s * 9 + sd, 0 * v, 0 * v + k], 1), 3); tip = 1.0 - .22 * (fray + 1) * .5
        a = (np.abs(s) < half * (1 + .16 * st)) * (v < tip) * 1.; gap = ss(v, .55, 1) * (st < -.45 + .5 * ss(v, .6, 1)); a = a * (1 - gap)
        L = .62 * (1 + .34 * st) * (1 + .10 * np.cos(s * 3)) * (.80 + .20 * ss(v, 0, .3))
        return dict(albedo=np.clip(L, .06, 1), alpha=a, height=.0008 * st + .0016 * np.sqrt(np.clip(1 - s ** 2, 0, 1)))
    def fur(c):
        u, v = c['uv'][:, 0] / .1, c['uv'][:, 1] / .05; a = np.zeros(len(u)); L = np.full(len(u), .8); r = np.random.default_rng(5)
        for i in range(150):
            x0, ln, dx, w = r.random(), r.uniform(.55, 1.), r.normal(0, .06), r.uniform(.0035, .006); x = x0 + dx * np.maximum(v, 0) ** 1.5; on = (np.abs(u - x) < w * (1.15 - v / ln)) & (v < ln); a[on] = 1; L[on] = r.uniform(.55, 1.)
        a[v < .22] = 1
        return dict(albedo=L * (.75 + .25 * v), alpha=a, height=.0008 * noise3(np.stack([u * 60, v * 4, 0 * u], 1), 3))
    def curl(c):
        u, v = c['uv'][:, 0] / .1, c['uv'][:, 1] / .05; a = np.zeros(len(u)); L = np.full(len(u), .5); r = np.random.default_rng(9)
        for i in range(46):
            cx_, cy = r.random() * 1.1 - .05, r.uniform(.1, .85); rr = r.uniform(.045, .09); d = np.hypot(u - cx_, (v - cy) * .5); on = np.abs(d - rr) < .017; a[on] = 1; L[on] = r.uniform(.5, 1.)
        a[v < .25] = 1
        return dict(albedo=L, alpha=a, height=.001 * noise3(np.stack([u * 40, v * 20, 0 * u], 1), 3))
    def fringe(c):
        u, v = c['uv'][:, 0], c['uv'][:, 1] / .07; k = np.abs(((u / .0105) % 1) - .5) * 2; a = (k < .62) * 1.; a[v > .93] = 1; L = .8 * (1 - .35 * k ** 2) * (1 + .1 * noise3(np.stack([u * 300, v * 20, 0 * u], 1), 2)); return dict(albedo=L, alpha=a, height=.002 * np.sqrt(np.clip(1 - k ** 2, 0, 1)))
    return dict(lock=sheet('sh_lock', LW * NLOCK, LH, lock, 5.0), fur=sheet('sh_fur', .1, .05, fur, 7., FUR), curl=sheet('sh_curl', .1, .05, curl, 7.), fringe=sheet('sh_fringe', .16, .07, fringe, 4., KNIT))


# ------------------------------------------------------------------ guides
class Field:
    """head + dressed upper body as one obstacle"""
    def __init__(s, cx, parts, margin=.004):
        s.h = cx.head_sdf(); s.m = margin; s.cx = cx; s.b = None
        P = [p for p in parts if not p.alpha]
        if P:
            v = np.concatenate([p.v for p in P]); lo = v.min(0); q = cx.fr.neck; k = cx.k
            f = np.concatenate([p.f + n for p, n in zip(P, np.r_[0, np.cumsum([len(p.v) for p in P])][:-1])])
            keep = (v[f].mean(1)[:, 1] > q[1] - .42 * k) & (np.abs(v[f].mean(1)[:, 0]) < .30 * k)
            s.b = _shell_sdf(v, f[keep], np.array([-.32 * k, q[1] - .42 * k, q[2] - .24 * k]), np.array([.32 * k, q[1] + .16 * k, q[2] + .26 * k]), cx)

    def __call__(s, p):
        d = s.h(p); return d if s.b is None else np.minimum(d, s.b(p))

    def grad(s, p):
        if s.b is None: return s.h.grad(p)
        a = s.h(p) < s.b(p); return np.where(a[:, None], s.h.grad(p), s.b.grad(p))


class _Grid(geom.SDF):
    def __init__(s, d, lo, h): s.d, s.lo, s.h = d, lo, h


def _shell_sdf(v, f, lo, hi, cx, h=.006):
    """distance to an open surface, signed by the solid under-body so both sides of a coat push outwards"""
    import trimesh
    n = np.ceil((hi - lo) / h).astype(int) + 1; pts, _ = trimesh.sample.sample_surface(trimesh.Trimesh(v, f, process=False), 160000, seed=1)
    i = np.round((pts - lo) / h).astype(int); ok = ((i >= 0) & (i < n)).all(1); occ = np.zeros(n, bool); occ[tuple(i[ok].T)] = True
    g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) * h + lo
    ins = (cx.sdf(g) < .004).reshape(n); occ |= ins
    from scipy import ndimage
    occ = ndimage.binary_closing(occ, iterations=2) | occ
    for j in range(n[1]): occ[:, j] = ndimage.binary_fill_holes(occ[:, j])          # hair must not drop into the gap between neck and scarf
    d = ndimage.distance_transform_edt(~occ) - ndimage.distance_transform_edt(occ); return _Grid((ndimage.gaussian_filter(d.astype(np.float32), .8) * h).astype(np.float32), lo, h)


def grow(F, roots, d0, length, n=22, lift=.010, gravity=.35, wave=0., wfreq=2.2, phase=None, comb=None, flat=0., seed=0, tip_in=0.):
    """integrates strands. roots (m,3), d0 initial directions, length scalar/array -> (n,m,3)"""
    m = len(roots); L = np.broadcast_to(np.asarray(length, float), (m,)); ds = L / (n - 1)
    p = roots.copy(); d = d0 / np.linalg.norm(d0, axis=1, keepdims=True); out = [p.copy()]; ln = np.broadcast_to(np.asarray(lift, float), (m,))
    ax = F.cx.fr.neck
    for i in range(1, n):
        t = i / (n - 1); g = np.array([0, -1., 0]) * gravity * (.4 + 1.6 * t); c = 0 if comb is None else comb(p, t)
        d = d + g + c; d /= np.linalg.norm(d, axis=1, keepdims=True); q = p + d * ds[:, None]
        for _ in range(3):
            s = F(q); need = ln * min(1, .35 + 3 * t) - s; gr = F.grad(q); q = q + gr * np.clip(need, 0, .03)[:, None]
        gr = F.grad(q); top = ss(gr[:, 1], .45, .85) * (F(q) < ln * 1.8); rad = q - [ax[0], 0, ax[2]]; rad[:, 1] = 0; rad /= np.linalg.norm(rad, axis=1, keepdims=True) + 1e-9; q = q + rad * (top * ds * .9)[:, None]      # on top of a scarf: slide outwards and over its edge
        if tip_in: q[:, [0, 2]] += (np.array([ax[0], ax[2]]) - q[:, [0, 2]]) * (tip_in * ss(t, .6, 1))
        d = q - p; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; p = q; out.append(p.copy())
    P = np.stack(out)
    if wave:
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-9; o = F.grad(P.reshape(-1, 3)).reshape(P.shape); S_ = np.cross(T, o); S_ /= np.linalg.norm(S_, axis=2, keepdims=True) + 1e-9
        ph = np.zeros(m) if phase is None else phase; s = np.linspace(0, 1, n)[:, None] * L[None]; a = wave * ss(s, .03, .20)
        P = P + S_ * (a * np.sin(s * 2 * np.pi * wfreq / .2 + ph[None]))[..., None] + o * (a * .55 * (1 + np.cos(s * 2 * np.pi * wfreq / .2 + ph[None])))[..., None]
    return P


def hair_w(cx, p, soft=.10):
    """follows the head, handing over to the chest where it lies on the shoulders"""
    fr, k = cx.fr, cx.k; y = p[:, 1]; h = ss(y, fr.neck[1] - .10 * k, fr.neck[1] + .07 * k); W = np.zeros((len(p), NB)); W[:, BI['Head']] = .12 + .88 * h; W[:, BI['Chest']] = .72 * (1 - h); W[:, BI['Neck']] = .16 * (1 - h); return norm_w(W)


def curtain(cx, F, part_x=.0, length=.36, side=1.0, cols=66, rows=26, lift=.014, wave=0., wfreq=2.2, open_=52, back_len=None, hatted=False, seed=0, volume=.0, gravity=.45, tip_in=0., tris=(620, 170, 46), fringe=0., face=.0, tuck=False):
    """shell lofted from guide strands that start on the parting and fall round the head. open_: half angle of the face opening"""
    k = cx.k; H = HeadFrame(cx); rg = np.random.default_rng(seed)
    az = np.radians(np.linspace(-(180 - open_), 180 - open_, cols))           # 0 = back
    a = np.abs(az) / np.radians(180 - open_)                                   # 1 at the face edge
    top = np.array([part_x * k, 0, 0]); fr_y = cx.fr.neck[1]
    # over the skull: from the parting to a ring at ear height, as directions seen from the skull centre
    zf = H.front - .024 * k; zb = H.cz - .035 * k; z = zb + (zf - zb) * ss(a, .20, .95)
    r0 = np.stack([np.full(cols, part_x * k) + np.sign(az) * .003, np.full(cols, H.top + .06), z], 1)
    for _ in range(24): r0[:, 1] -= np.clip(H.h(r0) - .003, -.02, .02) * .9
    dr = r0 - H.c; dr /= np.linalg.norm(dr, axis=1, keepdims=True); el = np.radians(-14 + 8 * a)
    de = np.stack([np.sin(az) * np.cos(el), np.sin(el), -np.cos(az) * np.cos(el)], 1); om = np.arccos(np.clip((dr * de).sum(1), -1, 1)); N1 = 12; S1 = []
    for t in np.linspace(0, 1, N1):
        # leave the parting at right angles, then turn down
        e = dr * (np.sin((1 - t) * om) / np.sin(om))[:, None] + de * (np.sin(t * om) / np.sin(om))[:, None]
        e[:, 1] += .16 * np.sin(np.pi * t) * a; e /= np.linalg.norm(e, axis=1, keepdims=True)
        rr = H.dist(np.broadcast_to(H.c, e.shape), e); S1.append(np.minimum(rr, .125 * k))
        S1[-1] = H.c + e * (ndi.gaussian_filter1d(S1[-1], 2.0, mode='nearest') + (lift * .55 + volume) * ss(t, 0, .35) + .004)[:, None]
    S1 = np.stack(S1); rg_ = np.stack([np.sin(az), 0 * az, -np.cos(az)], 1)
    L = (length if back_len is None else length * a + back_len * (1 - a)) + 0 * a; L = L * k * (1 + .05 * noise3(np.stack([az * 3, 0 * az, 0 * az + seed], 1), 5))
    d0 = S1[-1] - S1[-2]; d0 /= np.linalg.norm(d0, axis=1, keepdims=True); d0 = d0 * .6 + [0, -1., 0]
    sgn = np.sign(az); N2 = max(6, int(rows * .6))
    face_ = np.stack([sgn * a ** 3 * .05, 0 * a, -a ** 3 * .10 * (1 - face)], 1)
    S2 = grow(F, S1[-1], d0, L, N2 + 1, lift, gravity, wave, wfreq, phase=az * 1.5 + rg.uniform(0, 6), comb=lambda p, t: face_, tip_in=tip_in)
    q = S2.copy(); dn = ss(q[..., 1], fr_y - .02 * k, fr_y + .05 * k); lim = (.098 - .022 * (1 - dn)) * k; over = np.maximum(np.abs(q[..., 0]) - lim, 0); q[..., 0] -= np.sign(q[..., 0]) * over * .85
    fwd = ss(a, .45, .62)[None] * 2 - 1; q[..., 2] += fwd * over * .8
    for _ in range(4):
        qq = q.reshape(-1, 3); need = lift * .8 - F(qq); g_ = F.grad(qq) * [.25, .6, 1.]; g_ /= np.linalg.norm(g_, axis=1, keepdims=True) + 1e-9; qq = qq + g_ * np.clip(need, 0, .02)[:, None]; q = qq.reshape(q.shape)
    S2 = np.concatenate([S2[:2], q[2:]]); P = np.concatenate([S1, S2[1:]]); rows = len(P)
    # locks: clumps raise and sink across the columns
    P = geom.smooth(P.reshape(-1, 3), _open_quads(rows, cols), 2, .5).reshape(P.shape)
    if hatted: P = cx.hat(P.reshape(-1, 3), .0015)[0].reshape(P.shape)
    # finer surface for baking
    from scipy.ndimage import zoom
    up = lambda X, a_, b_: np.stack([zoom(X[..., i], (a_, b_), order=3, grid_mode=False, mode='nearest') for i in range(X.shape[-1])], -1)
    Ph = up(P, 2.4, 3.); n_ = geom.normals(Ph.reshape(-1, 3), _open_quads(*Ph.shape[:2])).reshape(Ph.shape); o = F.grad(Ph.reshape(-1, 3)).reshape(Ph.shape); fl = (n_ * o).sum() < 0
    if fl: n_ = -n_
    R, C = Ph.shape[:2]; u = np.linspace(0, 1, C)[None].repeat(R, 0); t = np.linspace(0, 1, R)[:, None].repeat(C, 1)
    lk = noise3(np.stack([u * 24 + .8 * np.sin(t * 4 + seed), t * 1.6, 0 * u + seed], -1).reshape(-1, 3), 4).reshape(R, C); Ph = Ph + n_ * ((.0055 * lk) * ss(t, .05, .35) * k)[..., None]
    th = .012 * k * ss(t, .0, .2); rim = Ph[-1:] - n_[-1:] * .010 * k + [0, .006, 0]
    G_ = Ph; W = hair_w(cx, G_.reshape(-1, 3)).reshape(G_.shape[:2] + (NB,))
    p = grid('hair', G_, W=W, slot=HAIR, layer=HAIRL, tris=tris, shade=strand_shade(seed, streak=cols * .9, tips=True), flip=fl, dens=2.0, alpha=True, occl=True, two=True)
    return [p], P, (F, H)


def _open_quads(R, C):
    i = np.arange(R * C).reshape(R, C); return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


def strand_shade(seed, streak=60, base=.62, root=.70, tips=False):
    def sh(c):
        u, v = c['gu'], c['gv']; w = u + .012 * np.sin(v * 7 + seed)
        s1 = noise3(np.stack([w * streak * 1.1, v * 1.4, 0 * u + seed], 1), 1); s2 = noise3(np.stack([w * streak * 2.9, v * 2.5, 0 * u + 3], 1), 2)
        L = base * (1 + .26 * s1 + .22 * s2) * (root + (1 - root) * ss(v, 0, .22)); o = dict(albedo=np.clip(L, .05, 1), height=.0022 * s1 + .0011 * s2)
        if tips: o['alpha'] = (v < .97 - .16 * np.clip(.5 + .6 * s1 + .5 * s2, 0, 1)) * 1.
        return o
    return sh


def locks(cx, F, P, sheet_, n=34, seed=0, width=.028, off=.006, segs=7, rng=(.10, .98), hatted=False, spread=.5, longer=.03, name='locks', keep=(1., 0., 0.), edge=6):
    """ribbons riding on the guide surface P (rows, cols, 3)"""
    r = np.random.default_rng(seed); R, C = P.shape[:2]; V, Fc, U, N = [], [], [], []; k = cx.k
    for i in range(n):
        c = (r.random() if i >= edge else (.004 if i % 2 else .996) + (i // 2) * .02 * (1 if i % 2 else -1)) * (C - 1); a, b = np.clip(rng[0] + r.uniform(0, .22), 0, .6), rng[1] - r.uniform(0, .10)
        t = np.linspace(a, b, segs + 1); ci = np.clip(c + np.cumsum(np.r_[0, r.normal(0, spread / segs, segs)]) * 3, 0, C - 1.001)
        rr = t * (R - 1); i0 = np.minimum(rr.astype(int), R - 2); j0 = np.minimum(ci.astype(int), C - 2); f, g = (rr - i0)[:, None], (ci - j0)[:, None]
        q = (P[i0, j0] * (1 - g) + P[i0, j0 + 1] * g) * (1 - f) + (P[i0 + 1, j0] * (1 - g) + P[i0 + 1, j0 + 1] * g) * f
        q = q + np.array([0, -1, 0]) * (longer * k * r.uniform(0, 1) * ss(t, .6, 1))[:, None]
        T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); o = F.grad(q); o -= T * (o * T).sum(1, keepdims=True); o /= np.linalg.norm(o, axis=1, keepdims=True) + 1e-9
        q = q + o * (off * k * (r.uniform(.5, 1.6)) * ss(t - a, 0, .08))[:, None] + o * (noise3(np.stack([t * 6, 0 * t + i, 0 * t], 1), 4) * .003 * k)[:, None]
        s = np.cross(T, o); w = width * k * r.uniform(.75, 1.25) / 2; tw = .25 * r.normal() ; s = s * np.cos(tw) + o * np.sin(tw)
        kv = r.integers(NLOCK); base = len(V) * 2 * (segs + 1); tv = np.linspace(0, 1, segs + 1)
        V.append(np.concatenate([q - s * w, q + s * w])); nn = np.concatenate([o - s * .5, o + s * .5]); N.append(nn / np.linalg.norm(nn, axis=1, keepdims=True))
        U.append(np.concatenate([np.stack([np.full(segs + 1, (kv + .03) * LW), tv * LH * .995], 1), np.stack([np.full(segs + 1, (kv + .97) * LW), tv * LH * .995], 1)]))
        j = np.arange(segs) + base; m = segs + 1; Fc.append(np.concatenate([np.stack([j, j + m, j + m + 1], 1), np.stack([j, j + m + 1, j + 1], 1)]))
    v, f, u, nn = map(np.concatenate, (V, Fc, U, N))
    if hatted: v = cx.hat(v, .004)[0]
    f0 = f; per = segs * 2; ids = np.arange(len(f)) // per
    sel = [f[ids < int(round(n * q))] if q > 0 else np.zeros((0, 3), int) for q in keep]
    # wider and fewer in the distance is handled by the shell
    p = Part(name, v, f, hair_w(cx, v), u, n=nn, slot=HAIR, layer=HAIRL, tris=tuple(max(len(s), 0) for s in sel), alpha=True, two=True, share=sheet_, keep=sel); return p


def cap_hair(cx, thick=.012, seed=0, front=1., top_extra=.010, comb=(0, .25, -1.), part=None, tris=(420, 120, 34), hatted=False, rough_=1., mask=None, slot=HAIR, name='haircap', min_m=.30, streak=30., base=.60, bumps=.0, puff=None, layer=HAIRL, dens=2.6):
    """short hair: scalp skin lifted along the normal, grooved along the combing direction"""
    f, uvc = Hd._face_cloud(); b = mh.base()[0]; v = cx.v
    m = (Hd.scalp_mask if mask is None else mask)
    sv, sf, suv, sb, _ = bake.split_seams(v, f, uvc, b)
    hv, hf, hb = geom.subdivide(*(lambda F_, V_, B_, __: (V_, F_, B_))(*geom.compact(f, v, b)))
    qv, qf, qu, qb = geom.subdivide(sv, sf, np.asarray(suv), sb, smooth=False)
    from scipy.spatial import cKDTree
    j = cKDTree(hb).query(qb)[1]
    M = m(hb);     n = geom.normals(hv, hf); k = cx.k
    ed = cKDTree(hb[M < .5]).query(hb)[0]; dome = np.sqrt(1 - (1 - np.minimum(ed / .55, 1)) ** 2); w = ss(ed, 0, .22); y = hb[:, 1]; up = ss(y, 7.5, 8.3)
    lumps = fbm(hb * np.array([5, 5, 2.4]) + seed, 3, seed); d = (thick * (.35 + .65 * w) + top_extra * up * w + .0035 * lumps * w * rough_) * k * np.minimum(1, w * 1.6)
    if puff is not None: d = d + puff(hb) * dome * k
    # smooth offset directions avoid spikes behind the ears
    n = geom.smooth(n, hf, 6, .6); n /= np.linalg.norm(n, axis=1, keepdims=True)
    if bumps: d += bumps * k * (np.abs(noise3(hb * 13, seed)) + .5 * np.abs(noise3(hb * 27, seed + 1))) * w
    V = hv + n * (d + .0009)[:, None]; V = V + np.array(comb) * (.25 * d)[:, None]
    if hatted: V = cx.hat(V, .001)[0]
    nn = geom.normals(V, hf)[j]; V = V[j]
    T = bake.quad_tris(qf[keep_split(qf, qb, m, .12)])
    U = np.stack([Hd._warp(qu[:, 0], .75, .12, 1.0), qu[:, 1]], 1)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); sc = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1).sum() / np.linalg.norm(U[e[:, 0]] - U[e[:, 1]], axis=1).sum(); U = U * sc
    used, inv = np.unique(T, return_inverse=True); T = inv.reshape(T.shape); V, nn, U, B = V[used], nn[used], U[used], qb[used]; U = U - U.min(0)
    cb = np.array(comb, float)
    def sh(c):
        q = c['b']; x, y, z = q.T
        # coordinate across the combing direction
        if part is None: a = np.stack([x * 1.0 + .25 * np.sin(z * 3 + seed), y * .5 - z * .15], 1)
        else: s = np.sign(x - part); a = np.stack([z * 1.0 + .2 * np.sin(y * 4), 0 * y + s * .1], 1)
        s1 = noise3(np.stack([a[:, 0] * streak * .8, a[:, 1] * 2.0, 0 * x + seed], 1), 1); s2 = noise3(np.stack([a[:, 0] * streak * 2.2, a[:, 1] * 3, 0 * x + 7], 1), 2)
        L = base * (1 + .34 * s1 + .38 * s2) ; h = .0018 * s1 + .0013 * s2
        if bumps: g = np.abs(noise3(q * 22, seed + 2)) + .6 * np.abs(noise3(q * 48, seed + 3)); L = base * (.55 + .75 * g); h = .0035 * g
        if part is not None: pl = bump(x - part, .02) * (z > .3) * (y > 7.8); L *= 1 - .5 * pl; h -= .002 * pl
        al = m(q) + .30 * s2 + .16 * s1; return dict(albedo=np.clip(L, .04, 1), height=h, alpha=(al > .5) * 1.)
    return Part(name, V, T, bone_w(Head=1)(V), U, n=nn, slot=slot, layer=layer, tris=tris, shade=sh, coords=dict(b=B), dens=dens, alpha=True, occl=True)


def keep_split(qf, qb, m, t): return (m(qb)[qf] > t).all(1)


def tufts(cx, sheet_, n=40, L=.05, seed=0, region=lambda b: Hd.scalp_mask(b) * (b[:, 1] > 7.7), comb=(0, .6, .5), width=.022, lift=.010, hatted=False, name='tufts', segs=3, droop=.3, jitter=.45, off=.006, tris=None, slot=HAIR):
    """short locks standing out of a cap or beard"""
    f, _ = Hd._face_cloud(); b = mh.base()[0]; F, V, B, _ = geom.compact(f, cx.v, b); k = cx.k; r = np.random.default_rng(seed)
    c = V[F].mean(1); bc = B[F].mean(1); w = region(bc) * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]]), axis=1); i = r.choice(len(F), n, p=w / w.sum())
    nr = geom.normals(V, F); nn = nr[F[i]].mean(1); p = c[i] + nn * off * k; cb = comb(bc[i]) if callable(comb) else np.tile(comb, (n, 1)); d = cb + nn * .5 + r.normal(0, jitter, (n, 3)); d -= nn * np.minimum((d * nn).sum(1, keepdims=True) - .15, 0)
    d /= np.linalg.norm(d, axis=1, keepdims=True); t = np.linspace(0, 1, segs + 1); ln = L * k * r.uniform(.7, 1.2, n)
    Q = p[None] + d[None] * (t[:, None] * ln)[..., None] + np.array([0, -1., 0]) * (droop * t[:, None] ** 2 * ln)[..., None] + nn[None] * (lift * k * np.sin(np.pi * .8 * t))[:, None, None]
    s = np.cross(d, nn); s /= np.linalg.norm(s, axis=1, keepdims=True); wd = width * k * r.uniform(.7, 1.3, n) / 2; Vv = np.concatenate([Q - s * wd[:, None], Q + s * wd[:, None]]); m = segs + 1
    Vv = Vv.transpose(1, 0, 2).reshape(-1, 3); N = np.repeat(nn, 2 * m, 0) + np.tile(np.r_[-np.ones(m), np.ones(m)], n)[:, None] * np.repeat(s, 2 * m, 0) * .4; N /= np.linalg.norm(N, axis=1, keepdims=True)
    kv = r.integers(NLOCK, size=n); u = np.concatenate([np.concatenate([np.stack([np.full(m, (q + .05) * LW), (.35 + .64 * t) * LH], 1), np.stack([np.full(m, (q + .95) * LW), (.35 + .64 * t) * LH], 1)]) for q in kv])
    j = np.arange(segs); ff = np.concatenate([np.stack([j, j + m, j + m + 1], 1), np.stack([j, j + m + 1, j + 1], 1)]); Fc = np.concatenate([ff + q * 2 * m for q in range(n)])
    if hatted: Vv = cx.hat(Vv, .003)[0]
    return Part(name, Vv, Fc, bone_w(Head=1)(Vv), u, n=N, slot=slot, layer=HAIRL, tris=(len(Fc), 0, 0), alpha=True, two=True, share=sheet_, keep=[Fc, Fc[:0], Fc[:0]])


def beard_mask(length=1.):
    def m(b):
        x, y, z = b.T; ax = np.abs(x); up_ = .14 * ss(ax, .26, .50) + .50 * ss(ax, .54, .70); jaw = 1 - ss(y, 6.58 + up_, 6.68 + up_); mo = ss(y, 6.71, 6.75) * (1 - ss(y, 6.80, 6.84)) * (1 - ss(ax, .20, .32)); lips = (1 - ss(ax, .20, .28)) * ss(y, 6.46, 6.50) * (1 - ss(y, 6.71, 6.74))
        side = bump(ax - .27, .06) * ss(y, 6.45, 6.55) * (1 - ss(y, 6.74, 6.80)); return np.clip(np.maximum(np.maximum(jaw, mo), side) * (1 - lips) * ss(y, 6.02, 6.16) * ss(z, .42, .62), 0, 1) * (1 - ss(ax, .775, .80))
    return m


def beard(cx, sheet_=None, thick=.010, seed=0, tris=(220, 60, 16), slot=HAIR, n=34, L=.030, grow_=0.):
    b = cap_hair(cx, thick=thick, top_extra=0, comb=(0, -1., .25), mask=beard_mask(), tris=tris, name='beard', min_m=.42, seed=seed, streak=34, base=.55, slot=slot, rough_=1.0, dens=2.6,
                 puff=(lambda q: grow_ * bump(q[:, 0], .35) * (1 - ss(q[:, 1], 6.2, 6.5))) if grow_ else None); out = [b]
    if sheet_ is not None: out.append(tufts(cx, sheet_, n, L, seed, region=beard_mask(), comb=(0, -1., .35), name='beardtufts', width=.016, lift=.002, droop=.1, jitter=.25, off=thick * .5, slot=slot))
    return out


def afro(cx, sheet_, size=.045, seed=0, hatted=False, tris=(520, 150, 40), cards=110, low=.0):
    puff = lambda q: size * (.55 + .45 * ss(q[:, 1], 7.0, 8.0)) - .012
    c = cap_hair(cx, thick=.012, top_extra=0, comb=(0, 0, -.0), puff=puff, bumps=.010, tris=tris, seed=seed, hatted=hatted, name='afro', base=.62, layer=FUR)
    f = c.f; r = np.random.default_rng(seed); w = np.linalg.norm(np.cross(c.v[f[:, 1]] - c.v[f[:, 0]], c.v[f[:, 2]] - c.v[f[:, 0]]), axis=1); i = r.choice(len(f), cards, p=w / w.sum()); p = c.v[f[i]].mean(1); n = c.n[f[i]].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    t = np.cross(n, r.normal(size=(cards, 3))); t /= np.linalg.norm(t, axis=1, keepdims=True); h = .013 * cx.k; hw = .020 * cx.k; V = np.stack([p - t * hw - n * .004, p + t * hw - n * .004, p + t * hw + n * h, p - t * hw + n * h], 1).reshape(-1, 3); u0 = r.uniform(0, .055, cards)
    U = np.stack([np.stack([u0 + a * .044, np.full(cards, b * .0495)], 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1).reshape(-1, 2); F = np.concatenate([[[4 * q, 4 * q + 1, 4 * q + 2], [4 * q, 4 * q + 2, 4 * q + 3]] for q in range(cards)])
    if hatted: V = cx.hat(V, .004)[0]
    return [c, Part('curls', V, F, bone_w(Head=1)(V), U, n=np.repeat(n, 4, 0), slot=HAIR, layer=FUR, tris=(len(F), 0, 0), alpha=True, two=True, share=sheet_, keep=[F, F[:0], F[:0]])]


def bun(cx, c=None, r=.040, seed=0, tris=(200, 56, 16)):
    H = HeadFrame(cx); k = cx.k; c = np.array([0, H.brow + .040 * k, H.back - .010 * k]) if c is None else c; C, R = 36, 20; a = np.linspace(0, 2 * np.pi, C, endpoint=False); t = np.linspace(.03, np.pi - .03, R)
    d = np.stack([np.stack([np.sin(q) * np.cos(a), np.sin(q) * np.sin(a), np.full(C, -np.cos(q))], 1) for q in t]); tw = np.sin(4 * a[None] + 5 * t[:, None] + 1.5 * noise3(d.reshape(-1, 3) * 2 + seed, 3).reshape(R, C)); P = c + d * [1.05, .95, .80] * (r * k * (1 + .07 * tw))[..., None]
    def sh(q): s = noise3(np.stack([(q['gu'] * 6.28 * 4 + q['gv'] * 15.7) * 1.6, q['gv'] * 2, 0 * q['gu']], 1), 2); return dict(albedo=.6 * (1 + .30 * s), height=.0018 * s)
    return grid('bun', P, cu=True, W=bone_w(Head=1), slot=HAIR, layer=HAIRL, tris=tris, shade=sh)


def ponytail(cx, F, sheet_, length=.26, seed=0, r=.026, wave=.006):
    H = HeadFrame(cx); k = cx.k; root = np.array([[0, H.brow + .030 * k, H.back + .004]]); P = grow(F, root, np.array([[0, .25, -1.]]), length * k, 16, .022 * k, .55, wave, 1.6)[:, 0]; C = 18; a = np.linspace(0, 2 * np.pi, C, endpoint=False); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S_ = np.array([1., 0, 0]); B = np.cross(T, S_); B /= np.linalg.norm(B, axis=1, keepdims=True); t = np.linspace(0, 1, 16); rr = r * k * (.45 + .75 * np.sin(np.pi * np.clip(t * .85 + .10, 0, 1))) * (1 - .75 * ss(t, .7, 1)); G_ = np.stack([P[i] + (S_ * np.cos(a)[:, None] * 1.15 + B[i] * np.sin(a)[:, None] * .8) * rr[i] * (1 + .10 * np.sin(5 * a + 3 * t[i]))[:, None] for i in range(16)]); W = hair_w(cx, G_.reshape(-1, 3)).reshape(16, C, NB)
    return grid('pony', G_, cu=True, W=W, slot=HAIR, layer=HAIRL, tris=(220, 60, 16), shade=strand_shade(seed, 22), flip=True), P
