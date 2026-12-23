"""Tailoring and accessories built on top of garment.upper(): UV charts, seams, collars, lapels, buttons, belts,
scarves, hats, trousers, boots, gloves, bags. All lengths in metres in the bind pose."""
import numpy as np, trimesh
from scipy.ndimage import gaussian_filter1d
import geom, mh, body, garment as G
from bake import Part, quad_tris, split_seams
from mh import BI, NB
from geom import fbm, noise3

SMOOTH, MELTON, TWEED, KNIT, RIB, DENIM, LEATHER, NYLON = range(8)      # tiling detail layers
SKIN, HAIRL, FUR = 8, 9, 10                                            # extra shading ids (detail tile 0)
COAT, SCARF, TROUSERS, HAIR, SKINT = 1, 2, 3, 4, 5                      # tint slots

ss = lambda x, a=0., b=1.: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
bump = lambda x, w: np.exp(-(x / w) ** 2)


def weld_normals(v, f):
    _, w = np.unique(np.round(v, 6), axis=0, return_inverse=True); w = w.ravel()
    t = f if f.shape[1] == 3 else quad_tris(f)
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    N = np.zeros((w.max() + 1, 3))
    for i in range(3): np.add.at(N, w[t[:, i]], n)
    N = N[w]; return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


class Ctx:
    """everything needed to dress one body"""
    def __init__(s, arch, v, seed=0):
        s.arch = arch; s.A = body.archetype(arch); s.fr = G.Frame(s.A); s.v = v; s.seed = seed
        s.sv, s.sf, s.sW = body.suit(v)
        s.sdf = body.body_sdf(v)
        f = body.BODY_F(); W = mh.weights(); k = W[f].mean(1)
        s.head_f = f[(k[:, BI['Head']] + k[:, BI['Neck']]) > .5]
        s.k = s.fr.k
        s.surf = {}
        s.hsdf = None

    def head_sdf(s):
        if s.hsdf is None:
            q = s.v[s.head_f]; lo, hi = q.min((0, 1)), q.max((0, 1))
            s.hsdf = geom.SDF(s.v, s.head_f, .005, lo=lo - .12, hi=hi + .16)
        return s.hsdf

    def suit_w(s, p, sm=None):
        return geom.transfer(s.sv, s.sf, s.sW, p)

    def body_w(s, p):
        f = body.BODY_F(); return geom.transfer(s.v, f, mh.weights(), p)


class Surface:
    """ray projections onto a garment"""
    def __init__(s, v, f, W, ctx, arm=None):
        if arm is not None: f = f[arm[f].mean(1) < .5]
        s.t = geom.tris(f); s.m = trimesh.Trimesh(v, s.t, process=False); s.v, s.W, s.n = v, W, geom.normals(v, f); s.ctx = ctx

    def cast(s, o, d, far=False):
        o = np.atleast_2d(o).astype(float); d = np.broadcast_to(np.atleast_2d(d).astype(float), o.shape)
        ti, ray, loc = geom._first(s.m, o, d)
        P = np.full((len(o), 3), np.nan); N = P.copy(); W = np.zeros((len(o), NB)); P[ray] = loc
        t = s.t[ti]; b = trimesh.triangles.points_to_barycentric(s.v[t], loc) if len(loc) else np.zeros((0, 3))
        nn = (s.n[t] * b[..., None]).sum(1); N[ray] = nn / np.linalg.norm(nn, axis=1, keepdims=True); W[ray] = (s.W[t] * b[..., None]).sum(1)
        bad = np.isnan(P[:, 0])
        if bad.any() and not bad.all():
            from scipy.spatial import cKDTree
            _, i = cKDTree(o[~bad]).query(o[bad]); g = np.nonzero(~bad)[0][i]
            P[bad], N[bad], W[bad] = P[g], N[g], W[g]
        return P, N, W

    def front(s, x, y): return s.cast(np.stack([x, y, np.full_like(x, 1.)], 1), [0, 0, -1])
    def back(s, x, y): return s.cast(np.stack([x, y, np.full_like(x, -1.)], 1), [0, 0, 1])
    def down(s, x, z, y=None):
        fr = s.ctx.fr; P, N, W = s.cast(np.stack([x, np.full_like(x, fr.neck[1] + .06) if y is None else y, z], 1), [0, -1, 0])
        lo = fr.neck[1] - .025 * fr.k                      # rays that fall through the neck hole rest on its rim
        r = np.hypot(x, z - fr.neck[2]); bad = (P[:, 1] < lo - .03) & (r < .13 * fr.k); P[bad, 1] = lo; N[bad] = [0, 1, 0]
        return P, N, W

    def lift(s, P, gap=.004, it=4):
        """moves points that sank into the cloth back out along its normal"""
        from scipy.spatial import cKDTree
        if not hasattr(s, 'kd'): s.c = s.v[s.t].mean(1); g = np.cross(s.v[s.t[:, 1]] - s.v[s.t[:, 0]], s.v[s.t[:, 2]] - s.v[s.t[:, 0]]); s.fn = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12); s.fn *= np.sign((s.fn * s.n[s.t].mean(1)).sum(1))[:, None]; s.kd = cKDTree(s.c)
        for _ in range(it): d, i = s.kd.query(P, k=6); h = ((P[:, None] - s.c[i]) * s.fn[i]).sum(-1).min(1); P = P + s.fn[i[:, 0]] * np.clip(gap - h, 0, .03)[:, None]
        return P

    def around(s, th, y):
        fr = s.ctx.fr; d = np.stack([np.sin(th), 0 * th, np.cos(th)], 1)
        c = np.stack([0 * th, y, fr.cz(y)], 1)
        return s.cast(c + d * .6, -d)


def merged(cx, U, parts):
    """coat torso + collars as one surface, for scarves and straps"""
    f = quad_tris(U.f[U.arm[U.f].mean(1) < .5]); V, F, W, n = [U.v], [f], [U.W], len(U.v)
    for p in parts: V.append(p.v); F.append(p.f + n); W.append(p.W); n += len(p.v)
    return Surface(np.concatenate(V), np.concatenate(F), np.concatenate(W), cx)


def grid(name, P, cu=False, cv=False, W=None, flip=False, tile=1., caps=(), uvs=1., nobake_rows=0, uv=None, **k):
    """structured grid P[rows, cols] -> Part. cu / cv: closed in columns / rows. caps: rows to close with a fan ('0','-1')."""
    P = np.asarray(P, float); r, c = P.shape[:2]
    Q = np.concatenate([P, P[:, :1]], 1) if cu else P
    Q = np.concatenate([Q, Q[:1]], 0) if cv else Q
    R, C = Q.shape[:2]
    du = np.linalg.norm(np.diff(Q, axis=1), axis=2).mean(0); dv = np.linalg.norm(np.diff(Q, axis=0), axis=2).mean(1)
    u = np.r_[0, np.cumsum(np.maximum(du, 1e-5))]; w = np.r_[0, np.cumsum(np.maximum(dv, 1e-5))]
    uv = np.stack(np.meshgrid(u, w), -1).reshape(-1, 2) * uvs if uv is None else np.asarray(uv, float).reshape(-1, 2)
    i = np.arange(R * C).reshape(R, C)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    v = Q.reshape(-1, 3)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    if flip: f = f[:, ::-1]
    co = {a: (np.concatenate([b, b[:, :1]], 1) if cu else b) for a, b in k.pop('coords', {}).items()}
    if cv: co = {a: np.concatenate([b, b[:1]], 0) for a, b in co.items()}
    co = {a: b.reshape(-1) for a, b in co.items()}
    co['gu'] = np.broadcast_to(np.linspace(0, 1, C), (R, C)).reshape(-1).copy(); co['gv'] = np.broadcast_to(np.linspace(0, 1, R)[:, None], (R, C)).reshape(-1).copy()
    if W is not None and callable(W): W = W(v)
    elif W is not None:
        W = np.concatenate([W, W[:, :1]], 1) if cu else W
        W = (np.concatenate([W, W[:1]], 0) if cv else W).reshape(-1, NB)
    bake = None
    if nobake_rows:
        fr_ = f // C; bake = (fr_.max(1) < R - nobake_rows)
    ok = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-12
    p = Part(name, v, f[ok], W, uv, coords=co, tile=tile, bake=None if bake is None else bake[ok], n=weld_normals(v, f[ok]), **k)
    return p


def bone_w(**b):
    def g(v):
        W = np.zeros((len(v), NB)); t = sum(b.values())
        for n, x in b.items(): W[:, BI[n]] = x / t
        return W
    return g


def norm_w(W): return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


# ================================================================ coats
def coat_part(cx, U, shade, tris, layer=MELTON, slot=COAT, dens=1., hem_in=.05, tile=1., name='coat', fuzz=.5, short=False):
    fr = cx.fr; v, f, W = U.v, U.f, U.W; k = fr.k
    th = fr.theta(v); r = np.hypot(v[:, 0], v[:, 2] - fr.cz(v[:, 1]))
    Rm = np.median(r[U.arm < .3]); Rs = np.median(fr.arm(v)[3][U.arm > .7])
    chest = fr.H[BI['Chest']][1] + .10 * k
    vt = v[:, 1] - .8 * ss(v[:, 1], chest, fr.sh[1]) * (r - .10 * k) * (U.arm < .75)
    fa = U.arm[f].mean(1) > .5; left = U.side[f].mean(1) > 0
    def unwrap(a):  # per face continuous angles
        c = a[f]; ref = np.arctan2(np.sin(c).mean(1), np.cos(c).mean(1))[:, None]
        return ref + (c - ref + np.pi) % (2 * np.pi) - np.pi
    uT = unwrap(th) * Rm; aS = unwrap(np.arctan2(np.sin(U.ang + np.pi), np.cos(U.ang + np.pi))) * Rs
    L = fr.arm(v[:1])[4]; tl = np.where(U.t < 1, U.t * L[0], L[0] + (U.t - 1) * L[1])
    uvc = np.zeros(f.shape + (2,))
    lo = v[:, 1].min() - .02
    uvc[..., 0] = uT; uvc[..., 1] = vt[f] - lo
    X = np.pi * Rm + .04 + np.pi * Rs; H = tl.max() + .06
    stack = not short
    for s_, m in ((0, fa & left), (1, fa & ~left)):
        uvc[m, :, 0] = aS[m] + X + (0 if stack else s_ * (2 * np.pi * Rs + .05))
        uvc[m, :, 1] = (tl.max() - tl[f][m]) + (s_ * (H + .02) if stack else 0) + .01
    F, UV = quad_tris(f, uvc)
    co = np.stack([th, U.arm, U.t, U.ang, U.side], 1)
    n = weld_normals(v, f)
    v2, F2, uv2, W2, co2, n2, src = split_seams(v, F, UV, W, co, n)
    P0 = dict(v=v2, f=F2, uv=uv2, W=W2, n=n2, co=co2)
    bakef = np.ones(len(F2), bool)
    # inner hems: thickness and a short lining at every opening except the neck
    for lp in geom.boundary_loops(f):
        c = v[lp].mean(0)
        neck = c[1] > fr.neck[1] - .06 * k and abs(c[0]) < .05
        Ln = n[lp]
        if neck: d = np.array([0, -1., 0])[None].repeat(len(lp), 0)
        elif abs(c[0]) < .05: d = np.array([0, 1., 0])[None].repeat(len(lp), 0)
        else:
            a, b = (fr.wr - fr.el), 1; a = a / np.linalg.norm(a); a = a * [np.sign(c[0]), 1, 1]; d = -np.broadcast_to(a, (len(lp), 3))
        r1 = v[lp] - Ln * .006; r2 = r1 + d * hem_in - Ln * .004
        base = len(P0['v']); m = len(lp); m0 = np.arange(m); m1 = (m0 + 1) % m
        nv = np.concatenate([v[lp], r1, r2])
        q = lambda i, j: np.concatenate([np.stack([i + m0, i + m1, j + m1], 1), np.stack([i + m0, j + m1, j + m0], 1)]) + base
        ff = np.concatenate([q(0, m), q(m, 2 * m)])
        a = np.cross(nv[ff[:, 1] - base] - nv[ff[:, 0] - base], nv[ff[:, 2] - base] - nv[ff[:, 0] - base])
        # inner surface must face inwards
        if (a[-m:] * Ln).sum() > 0: ff = ff[:, ::-1]
        # borrow texels from just inside the rim
        first = {s: i for i, s in reversed(list(enumerate(src.tolist())))}
        uvr = P0['uv'][[first[i] for i in lp.tolist()]]
        P0['v'] = np.concatenate([P0['v'], nv]); P0['f'] = np.concatenate([P0['f'], ff])
        P0['uv'] = np.concatenate([P0['uv'], uvr, uvr, uvr]); P0['W'] = np.concatenate([P0['W']] + [W[lp]] * 3)
        P0['n'] = np.concatenate([P0['n'], Ln * .5 - d * .5, -Ln, -Ln]); P0['co'] = np.concatenate([P0['co']] + [co[lp]] * 3)
        bakef = np.r_[bakef, np.zeros(len(ff), bool)]
    c = P0['co']; coords = dict(th=c[:, 0], arm=c[:, 1], t=c[:, 2], ang=c[:, 3], side=c[:, 4])
    return Part(name, P0['v'], P0['f'], norm_w(P0['W']), P0['uv'], n=P0['n'], slot=slot, layer=layer, dens=dens, tris=tris, shade=shade,
                coords=coords, tile=tile, bake=bakef, fuzz=fuzz)


def coat_shade(cx, hem, overlap=.0, pockets=None, vent=True, wool=1., vtop=None, dbl=False, quilt=None, belt=None, cuff=None, yoke=False, damp=.12, base=.86,
               lum=None, seam=1.):
    """texel-level tailoring: seams, front edge, pocket welts, hem, cloth unevenness"""
    fr, k = cx.fr, cx.k
    def f(c):
        p, th, a, t, ang = c['p'], c['th'], c['arm'], c['t'], c['ang']
        x, y = p[:, 0], p[:, 1]; tr = (a < .5)
        h = np.zeros(len(p)); L = np.full(len(p), base)
        big = fbm(p * 14 + cx.seed, 3, cx.seed); fine = fbm(p * 60, 3, cx.seed + 5)
        h += wool * (.0011 * big + .00035 * fine)
        L *= 1 + .05 * big + .035 * fine
        g = lambda d, w=.0035, dep=.0016: -dep * seam * bump(d, w)
        if quilt is None:
            h += g((a - .5) * .12, .004, .002) * 1.0                                   # armhole
            sd = (np.abs(np.degrees(th)) - 100) * np.pi / 180 * .17
            h += tr * g(sd) * (y < fr.sh[1] - .05 * k)                                  # side seams
            h += tr * (np.cos(th) < 0) * g(x) * 1.0                                      # centre back
            h += tr * (np.cos(th) > -.2) * (y > fr.sh[1] - .02) * g(p[:, 2] - fr.sh[2] - .004)  # shoulder seam
            if yoke: h += tr * g(y - (fr.sh[1] - .085 * k)) * (np.cos(th) < 0)
            h += (~tr) * g(np.sin(ang) * .05, .003, .0012) * (np.cos(ang) < 0)           # outer sleeve seam
        front = tr & (np.cos(th) > 0)
        top = 9 if vtop is None else vtop
        # overlapping front edge
        xe = overlap
        e = ss(x - xe, -.0025, .0025); on = front & (y < top)
        h += on * (.0045 * e + .0007 * bump(x - xe - .012, .0016) * -1); L *= np.where(on, 1 - .28 * bump(x - xe + .003, .004), 1)
        # hem and cuffs
        hs = np.where(tr, y - hem - .035, (1.93 - t) * .24)
        h += -.0008 * bump(hs, .002)
        if vent: 
            on = tr & (np.cos(th) < 0) & (y < hem + .30 * k); h += on * .004 * ss(x, -.002, .002); L *= np.where(on, 1 - .35 * bump(x + .002, .004), 1)
        for pk in (pockets or []):      # (theta deg, y, half width m, half height m, tilt)
            for s in (1, -1):
                u = (th - np.radians(pk[0]) * s) * .19; w = y - pk[1]; ca, sa = np.cos(pk[4] * s), np.sin(pk[4] * s)
                u, w = u * ca + w * sa, -u * sa + w * ca
                d = np.maximum(np.abs(u) - pk[2], np.abs(w) - pk[3])
                on = tr & (np.cos(th) > -.4)
                h += on * .0035 * (1 - ss(d, -.002, .002)); L *= np.where(on, 1 - .3 * bump(d - .002, .003) * (w < pk[3] * .6), 1)
                h += on * -.0006 * bump(d + .006, .0013)
        if cuff: h += (~tr) * .003 * ss(t, cuff - .008, cuff + .008); L *= np.where(~tr, 1 - .25 * bump((t - cuff) * .24, .004), 1)
        out = dict()
        if quilt is not None: hq, Lq = quilt(p, th, a, t, ang, tr); h += hq; L *= Lq
        L *= 1 - damp * ss(-y, -(hem + .16), -hem) * tr * (hem < fr.hip[1])
        if lum is not None: return dict(albedo=lum(c, L), height=h)
        return dict(albedo=L, height=h)
    return f


def quilt_rows(pitch=.075, depth=.010, k=1., y0=0.):
    """horizontal down tubes with puckered seams"""
    def f(p, th, a, t, ang, tr):
        s = np.where(tr, (p[:, 1] - y0) / pitch, t * .27 / pitch * 1.02)
        s = s + .05 * noise3(p * 9, 3)
        q = np.abs((s % 1) - .5) * 2             # 1 at seams, 0 mid tube
        ar = np.where(tr, th * .19, ang * .06)
        puck = noise3(np.stack([ar * 55, np.floor(s + .5) * 7.3, 0 * s], 1), 11)
        d = 1 - q ** 3.2
        h = depth * .30 * d + .0022 * puck * ss(q, .35, .95) * (1 - ss(q, .95, 1)) + .0010 * noise3(p * 45, 8) * ss(q, .3, .9)
        L = 1 - .22 * ss(q, .90, 1.) + .02 * puck
        return h, L
    return f


def quilt_push(U, fr, pitch=.075, depth=.010, y0=0.):
    """the same tubes as real geometry"""
    n = geom.normals(U.v, U.f); tr = U.arm < .5
    s = np.where(tr, (U.v[:, 1] - y0) / pitch, U.t * .27 / pitch * 1.02) + .05 * noise3(U.v * 9, 3)
    q = np.abs((s % 1) - .5) * 2
    U.v = U.v + n * (depth * (1 - q ** 2.6) - depth * .3)[:, None]
    return U


# ---------------------------------------------------------------- front details
def bib(cx, S, vtop, ytop, w=.10, slot=0, layer=RIB, col=(.05, .05, .06), name='bib', off=.002, tris=(60, 20, 8)):
    """what shows in the V between the lapels: jumper, blouse, shirt"""
    r, c = 14, 12; y = np.linspace(ytop, vtop, r); u = np.linspace(-1, 1, c)
    X = np.stack([u * (w * (1 - i / (r - 1)) ** .8 + .004) for i in range(r)]); Y = np.repeat(y[:, None], c, 1)
    p, n, W = S.front(X.ravel(), Y.ravel()); P = (p + n * off).reshape(r, c, 3)
    def sh(q):
        L = 1 + .1 * fbm(q['p'] * 40, 2, 3)
        return dict(albedo=np.array(col) * L[:, None], height=.0006 * fbm(q['p'] * 25, 3, 4))
    return grid(name, P, W=W.reshape(r, c, NB), slot=slot, layer=layer, tris=tris, shade=sh, flip=True)


def lapels(cx, S, y0, y1, x0=.05, x1=.02, wmax=.085, notch=True, slot=COAT, layer=MELTON, tris=(130, 40, 12), lift=.012, base=.88, sides=(1, -1), over=0.):
    """revers folded back from the break line (x0,y0)->(x1,y1)"""
    out = []
    R, C = 26, 9
    for s in sides:
        A, B = np.array([x0, y0]), np.array([x1, y1]); d = B - A; L = np.linalg.norm(d); d /= L; o = np.array([-d[1], d[0]]); o = o if o[0] > 0 else -o
        S_ = np.linspace(0, 1, R); q = np.linspace(0, 1, C)
        w = wmax * np.where(S_ < .16, .80 + .20 * S_ / .16, (1 - (np.maximum(S_ - .16, 0) / .84) ** 1.5)) + .002
        top = np.zeros((R, C, 2))
        for i in range(R):
            # top edge runs slightly downhill towards the tip
            for j in range(C): top[i, j] = A + d * L * S_[i] + o * w[i] * q[j] + np.array([0, .012 * q[j]]) * (1 - ss(S_[i], 0, .25))
        X, Y = top[..., 0] * s + over, top[..., 1]
        p, n, W = S.front(X.ravel(), Y.ravel())
        n = n * .35 + np.array([0, 0, .65]); n /= np.linalg.norm(n, axis=1, keepdims=True)
        hh = (lift * (1 - q) ** .7 + .0045 + .004 * np.sin(np.pi * q))[None].repeat(R, 0) * (1 - .65 * ss(S_, .75, 1))[:, None]
        P = (p + n * hh.ravel()[:, None]).reshape(R, C, 3)
        # rolled edges: outer rim and top rim drop to the coat, inner rim tucks under the roll
        rim = (p + n * .0012).reshape(R, C, 3)
        G_ = np.zeros((R + 1, C + 2, 3)); G_[1:, 1:-1] = P; G_[0, 1:-1] = rim[0]
        G_[1:, -1] = rim[:, -1]; G_[0, -1] = rim[0, -1]
        inn = P[:, 0] - np.array([s * .010, 0, .010]); G_[1:, 0] = inn; G_[0, 0] = inn[0]
        W = W.reshape(R, C, NB); WW = np.zeros((R + 1, C + 2, NB)); WW[1:, 1:-1] = W; WW[0, 1:-1] = W[0]; WW[1:, -1] = W[:, -1]; WW[0, -1] = W[0, -1]; WW[1:, 0] = W[:, 0]; WW[0, 0] = W[0, 0]
        def sh(c, seed=cx.seed + s):
            b = fbm(c['p'] * 16, 3, seed); e = np.minimum(1 - c['gu'], c['gv'] * 2)
            return dict(albedo=base * (1 + .05 * b), height=.0009 * b - .0006 * bump(e - .13, .02))
        out.append(grid(f'lapel{s}', G_, W=WW, slot=slot, layer=layer, tris=tris, shade=sh, flip=(s < 0) ^ True, fuzz=.5, tile=1.))
    return out


def collar(cx, S, fall=.075, stand=.038, front=.055, yfront=None, spread=.012, phi=150, point=.03, slot=COAT, layer=MELTON, tris=(260, 70, 20), base=.88, name='collar', gap=.014, up=0., thick=.005, fuzz=.5, shade=None):
    """turned-down collar around the back of the neck. up>0 raises it like a turned-up trench collar"""
    fr, k = cx.fr, cx.k
    C, R = 49, 12
    ph = np.radians(np.linspace(-phi, phi, C))             # 0 = back
    neck = fr.neck.copy(); cz = neck[2] - .004 * k
    d = np.stack([np.sin(ph), 0 * ph, -np.cos(ph)], 1)
    fw = ss(np.abs(ph), np.radians(70), np.radians(phi))    # 0 back .. 1 front
    # fold line
    rn = np.array([_neck_r(cx, a) for a in ph]) + gap * k
    yb = neck[1] + (.030 + stand) * k; yf = neck[1] - .010 * k if yfront is None else yfront + .012
    yF = yb * (1 - fw) + yf * fw + up
    F = np.stack([d[:, 0] * rn, yF, cz + d[:, 2] * rn], 1)
    F[:, 2] += fw * .022 * k                                 # runs forward to the lapel
    # outer edge, resting on the shoulders
    ro = rn + (fall * (1 - .30 * fw) * (1 - .75 * np.clip(up / .05, 0, 1)) + spread * fw)
    E = np.stack([d[:, 0] * ro, 0 * ro, cz + d[:, 2] * ro + fw * .02 * k], 1)
    pe = np.abs(np.linspace(-1, 1, C)); E[:, 0] += np.sign(E[:, 0]) * point * ss(pe, .86, 1) * .55; E[:, 2] += point * ss(pe, .86, 1) * .4
    p, n, W = S.down(E[:, 0], E[:, 2])
    E[:, 1] = np.maximum(np.minimum(p[:, 1] + .010, yF - .015), yF - fall * 1.25 - .05 * k * fw) if up <= 0 else yF - fall * .75
    E = E + n * .004
    if up <= 0: E[:, 1] -= .010 * ss(pe, .8, 1)
    q = np.linspace(0, 1, R)[:, None, None]
    M = F[None] * (1 - q) + E[None] * q
    bow = np.sin(np.pi * np.clip(q[..., 0] * .9 + .08, 0, 1)) * .014 * k
    M = M + (d[None] * .75 + np.array([0, .55, 0])) * bow[..., None] * (1 - .35 * fw[None, :, None])
    M = np.maximum(M, -9)
    # keep above coat
    pp, nn, WW = S.down(M[..., 0].ravel(), M[..., 2].ravel()); fl = (pp[:, 1] + .006).reshape(R, C)
    if up <= 0: M[1:, :, 1] = np.maximum(M[1:, :, 1], fl[1:])
    # inner stand and under side
    inn = F + d * -.004 + np.array([0, -.004, 0]); inn2 = inn - np.array([0, 1, 0]) * .05 * k - d * .002
    und = E - np.array([0, .005, 0]) + d * -.002
    ends = lambda a: a
    Gd = np.concatenate([inn2[None], inn[None], M, und[None], (und - d * .03 + [0, .004, 0])[None]])
    # close the two front ends
    e0 = Gd[:, :1] * .0 + Gd[:, :1]; 
    Gd = np.concatenate([_pinch(Gd[:, 0], thick), Gd, _pinch(Gd[:, -1], thick)], 1)
    W3 = cx.suit_w(Gd.reshape(-1, 3)); W3 = _neckish(W3).reshape(Gd.shape[:2] + (NB,))
    def sh(c):
        b = fbm(c['p'] * 16, 3, cx.seed + 7); e = np.minimum(np.minimum(c['gu'], 1 - c['gu']) * 6, np.abs(c['gv'] - .86) * 3)
        return dict(albedo=base * (1 + .05 * b), height=.0009 * b)
    return grid(name, Gd, W=W3, slot=slot, layer=layer, tris=tris, shade=shade or sh, flip=False, fuzz=fuzz)


def _pinch(col, th):
    c = col.copy(); m = col[2:-2].mean(0); return (c * .25 + m * .75)[:, None]


def _neck_r(cx, ph):
    """distance from the neck axis to the skin, direction ph (0 = back)"""
    if not hasattr(cx, '_nr'):
        a = np.linspace(-np.pi, np.pi, 72, endpoint=False); y = cx.fr.neck[1] + .02 * cx.k
        c = np.array([0, y, cx.fr.neck[2] - .004 * cx.k]); d = np.stack([np.sin(a), 0 * a, -np.cos(a)], 1)
        t = np.zeros(72)
        for _ in range(60): t += np.maximum(cx.sdf(c + d * t[:, None]) * -1, 0) * .9 + 1e-5
        cx._nr = (a, gaussian_filter1d(t, 2, mode='wrap'))
    a, t = cx._nr
    return np.interp((ph + np.pi) % (2 * np.pi) - np.pi, np.r_[a, np.pi], np.r_[t, t[0]])


def _neckish(W):
    """accessories round the neck: ignore arms, keep chest / neck / shoulders"""
    W = W.copy(); a = [BI[x + s] for x in ('Arm', 'ForeArm', 'Hand') for s in 'LR']
    W[:, BI['Chest']] += W[:, a].sum(1); W[:, a] = 0
    return norm_w(W)


def stand_collar(cx, S, height=.075, thick=.014, gap=.018, lean=.012, slot=COAT, layer=NYLON, tris=(240, 70, 20), open_=22, base=.86, puff=.4, name='collar', fuzz=0.):
    fr, k = cx.fr, cx.k; C, R = 48, 14
    ph = np.radians(np.linspace(-180 + open_ * .5, 180 - open_ * .5, C)); d = np.stack([np.sin(ph), 0 * ph, -np.cos(ph)], 1)
    rn = np.array([_neck_r(cx, a) for a in ph]) + gap * k; cz = fr.neck[2] - .004 * k
    fw = ss(np.abs(ph), np.radians(60), np.radians(175)); y0 = fr.neck[1] + (.020 - .062 * fw) * k
    a = np.linspace(0, 1, R); rows = []
    # profile: outer bottom -> top roll -> inner bottom
    for t in a:
        if t < .5: q = t / .5; o, h = thick * (1 + puff * np.sin(np.pi * q)), height * q
        elif t < .62: q = (t - .5) / .12; o, h = thick * np.cos(np.pi * q) * .5 + thick * .5, height + thick * .55 * np.sin(np.pi * q)
        else: q = (t - .62) / .38; o, h = 0., height * (1 - q)
        rr = rn + o + lean * h / height + .012 * k * (1 - min(h / height * 2, 1)) * (t < .5)
        rows.append(np.stack([d[:, 0] * rr, y0 + h * k * (1 - .12 * fw), cz + d[:, 2] * rr + fw * .012 * k], 1))
    Gd = np.stack(rows)
    Gd = np.concatenate([_pinch(Gd[:, 0], 0), Gd, _pinch(Gd[:, -1], 0)], 1)
    W = _neckish(cx.suit_w(Gd.reshape(-1, 3))).reshape(Gd.shape[:2] + (NB,))
    def sh(c):
        b = fbm(c['p'] * 22, 3, 5); v = c['gv']
        return dict(albedo=base * (1 + .05 * b), height=.0012 * b - .0015 * bump(v - .25, .012))
    return grid(name, Gd, W=W, slot=slot, layer=layer, tris=tris, shade=sh, fuzz=fuzz, flip=True)


def disc_buttons(cx, S, pts, r=.011, th=.005, col=(.04, .03, .025), name='buttons', metal=False, around=False, tris=None):
    """pts: list of (x, y) on the front"""
    v, f, W, uv = [], [], [], []; n0 = 0; K = 10
    pts = np.array(pts, float)
    p, n, w = (S.around(pts[:, 0], pts[:, 1]) if around else S.front(pts[:, 0], pts[:, 1]))
    for i in range(len(pts)):
        a = np.linspace(0, 2 * np.pi, K, endpoint=False); t = np.cross([0, 1., 0], n[i]); t /= np.linalg.norm(t); b = np.cross(n[i], t)
        ring = lambda R_, h: p[i] + n[i] * h + (t * np.cos(a)[:, None] + b * np.sin(a)[:, None]) * R_
        V = np.concatenate([ring(r, .0), ring(r, th), ring(r * .72, th * .86), [p[i] + n[i] * th * .8]])
        U = np.concatenate([np.stack([np.cos(a), np.sin(a)], 1) * q for q in (r * 1.35, r * 1.05, r * .72)] + [np.zeros((1, 2))]) + [r * 1.5, r * 1.5]
        j = np.arange(K); q = (j + 1) % K
        F = np.concatenate([np.stack([j, q, q + K], 1), np.stack([j, q + K, j + K], 1), np.stack([j + K, q + K, q + 2 * K], 1), np.stack([j + K, q + 2 * K, j + 2 * K], 1), np.stack([j + 2 * K, q + 2 * K, 0 * j + 3 * K], 1)])
        v.append(V); f.append(F + n0); W.append(np.repeat(w[i:i + 1], len(V), 0)); uv.append(U); n0 += len(V)
    v, f, W, uv = map(np.concatenate, (v, f, W, uv))
    m = np.arange(len(f)) < len(f) // len(pts)          # all buttons share the first one's texels
    def sh(c):
        q = (c['uv'] - r * 1.5) / r; d = np.linalg.norm(q, axis=1); L = 1 + .5 * bump(d - .8, .12)
        if not metal:
            for a in ((.2, .2), (-.2, .2), (.2, -.2), (-.2, -.2)): L *= 1 - .8 * bump(np.linalg.norm(q - a, axis=1), .1)
        return dict(albedo=np.array(col) * L[:, None])
    T = len(f)
    return Part(name, v, f, W, uv, slot=0, layer=SMOOTH if not metal else LEATHER, tris=tris or (T, 0, 0), shade=sh, bake=m, dens=2.)


def belt(cx, S, y, h=.045, off=.0035, slot=COAT, layer=MELTON, buckle=True, tie=False, tris=(170, 40, 12), base=.8, col=None, bcol=(.35, .24, .10), droop=.0):
    C = 60; th = np.linspace(-np.pi, np.pi, C, endpoint=False); R = 8; q = np.linspace(-1, 1, R)
    yy = y - droop * np.cos(th)
    rows, Ws = [], []
    for i in q:
        p, n, W = S.around(th, yy + i * h / 2); rows.append(p); Ws.append(W)
    P = np.stack(rows); N = P - np.array([0, 1, 0]) * P; N = P * [1, 0, 1] - np.stack([0 * th, 0 * th, cx.fr.cz(yy)], 1); N /= np.linalg.norm(N, axis=2, keepdims=True)
    r = np.sort(np.linalg.norm(P * [1, 0, 1] - np.stack([0 * th, 0 * th, cx.fr.cz(yy)], 1), axis=2), 0)[-3]; r = gaussian_filter1d(r, 1, mode='wrap')
    prof = off * (1 - np.abs(q) ** 6)
    P = np.stack([np.stack([np.sin(th) * (r + o), yy + i * h / 2, np.cos(th) * (r + o) + cx.fr.cz(yy)], 1) for o, i in zip(prof, q)])
    out = []
    def sh(c):
        b = fbm(c['p'] * 20, 3, 8); v = np.abs(c['gv'] - .5) * 2; L = base * (1 + .05 * b)
        a = L if col is None else np.array(col) * L[:, None]
        return dict(albedo=a, height=.0008 * b - .0009 * bump(v - .8, .05))
    out.append(grid('belt', P, cu=True, W=np.stack(Ws), slot=slot if col is None else 0, layer=layer, tris=tris, shade=sh, flip=False))
    if buckle:
        out.append(_buckle(cx, S, y - droop, h, bcol))
    if tie: out += _tie(cx, S, y - droop, h, slot, layer, base, col)
    return out


def _frame_box(P, nrm, up, w, h, d, t):
    """rectangular ring"""
    side = np.cross(up, nrm); side /= np.linalg.norm(side); up = np.cross(nrm, side)
    v = []
    for (a, b, z) in [(w, h, 0), (w, h, d), (w - t, h - t, d), (w - t, h - t, 0)]:
        for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)): v.append(P + side * a * sx + up * b * sy + nrm * z)
    f = []
    for r in range(3):
        for j in range(4): a, b = r * 4 + j, r * 4 + (j + 1) % 4; f += [[a, b, b + 4], [a, b + 4, a + 4]]
    return np.array(v), np.array(f)


def _buckle(cx, S, y, h, col, x=0.02):
    p, n, W = S.front(np.array([x]), np.array([y])); n = n[0] * .5 + [0, 0, .5]; n /= np.linalg.norm(n)
    v, f = _frame_box(p[0] + n * .006, n, np.array([0, 1., 0]), .028, h * .62, .006, .008)
    uv = np.stack([np.arange(len(v)) % 4 * .01, np.arange(len(v)) // 4 * .01], 1)
    vv, ff, uu = v[f].reshape(-1, 3), np.arange(f.size).reshape(-1, 3), np.tile([[0, 0], [.012, 0], [.012, .012]], (len(f), 1))
    b = np.zeros(len(ff), bool); b[0] = True
    return Part('buckle', vv, ff, np.repeat(W, len(vv), 0), uu, slot=0, layer=SMOOTH, tris=(24, 0, 0), shade=lambda c: dict(albedo=np.tile(col, (len(c['p']), 1))), bake=b,
                n=np.repeat(np.cross(vv[1::3] - vv[::3], vv[2::3] - vv[::3]), 3, 0) / 1e-9 if False else None)


def _tie(cx, S, y, h, slot, layer, base, col):
    """knotted belt with two hanging ends"""
    out = []
    def strip(name, x0, dx, L, w, off):
        R, C = 16, 5; s = np.linspace(0, 1, R); X = x0 + dx * s; Y = y - s * L
        c = np.linspace(-1, 1, C); Xg = X[:, None] + c[None] * w / 2; Yg = np.repeat(Y[:, None], C, 1) - .15 * dx * c[None]
        p, n, W = S.front(Xg.ravel(), Yg.ravel()); n = n * .4 + [0, 0, .6]
        o = off + .006 * np.sin(s * 5)[:, None] - .002 * np.abs(c)[None] ** 4
        P = (p + n * np.broadcast_to(o, (R, C)).ravel()[:, None]).reshape(R, C, 3)
        lo = P - (n.reshape(R, C, 3)) * .004
        Pg = np.concatenate([lo[:, :1], P, lo[:, -1:]], 1); W = W.reshape(R, C, NB); W = np.concatenate([W[:, :1], W, W[:, -1:]], 1)
        def sh(q): b = fbm(q['p'] * 20, 3, 8); return dict(albedo=(base * (1 + .05 * b)) if col is None else np.array(col) * (1 + .1 * b)[:, None], height=.0008 * b)
        return grid(name, Pg, W=W, slot=slot if col is None else 0, layer=layer, tris=(56, 16, 4), shade=sh, flip=True)
    out.append(strip('tieA', .012, .022, .30 * cx.k, h * .8, .012)); out.append(strip('tieB', .030, .050, .24 * cx.k, h * .8, .010))
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False); r = np.linspace(0, np.pi, 7)
    p, n, W = S.front(np.array([.02]), np.array([y])); c = p[0] + [0, 0, .010]
    P = np.stack([c + np.stack([np.sin(t) * np.cos(a) * .026, np.sin(t) * np.sin(a) * h * .52, np.full(12, np.cos(t) * .016)], 1) for t in r])
    out.append(grid('knot', P, cu=True, W=np.repeat(np.repeat(W[None], 7, 0), 12, 1), slot=slot if col is None else 0, layer=layer, tris=(70, 20, 0), flip=True,
                    shade=lambda q: dict(albedo=(base * np.ones(len(q['p']))) if col is None else np.tile(col, (len(q['p']), 1)), height=.003 * np.sin(q['p'][:, 0] * 300 + 2 * fbm(q['p'] * 30, 2, 2)))))
    return out


# ================================================================ neck and head wear
def _ring_surface(cx, S, P, off=.010, hoff=.007):
    """keeps a cloud of points above the coat (down rays) and outside the head/neck"""
    s = P.shape; p = P.reshape(-1, 3).copy()
    q, n, _ = S.down(p[:, 0], p[:, 2]); p[:, 1] = np.maximum(p[:, 1], q[:, 1] + off)
    h = cx.head_sdf()
    for _ in range(3):
        d = np.minimum(h(p), 9); g = h.grad(p); p += g * np.maximum(hoff - d, 0)[:, None]
    return p.reshape(s)


def scarf(cx, S, slot=SCARF, layer=KNIT, bulk=1., drop=0., tails=((.045, .10, .42, .15),), shade=None, tris=(620, 170, 46), seed=0, fringe=None, rings=2, base=.86, tail_layer=None, chin=0.):
    """tails: (x top, x bottom, length, width)"""
    fr, k = cx.fr, cx.k; C, R = 72, 26; out = []
    ph = np.linspace(-np.pi, np.pi, C, endpoint=False); d = np.stack([np.sin(ph), 0 * ph, -np.cos(ph)], 1)      # 0 = back
    fw = .5 - .5 * np.cos(ph)                                                                                 # 1 = front
    rn = gaussian_filter1d(np.array([_neck_r(cx, a) for a in ph]), 3, mode='wrap'); cz = fr.neck[2] - .004 * k
    a = np.linspace(0, 2 * np.pi, R, endpoint=False)
    def base_shade(c):
        b = fbm(c['p'] * 18, 3, seed); return dict(albedo=base * (1 + .06 * b), height=.0012 * b)
    sh = shade or base_shade
    for i in range(rings):
        rg = np.random.default_rng(seed + i)
        tk, hh = (.027 * bulk, .046 * bulk) if i == 0 else (.022 * bulk, .038 * bulk)
        rc = rn + (.030 * bulk + (.012 if i == 0 else .002)) * k
        yc = fr.neck[1] + (.022 - .030 * fw + (-.012 if i == 0 else .040) + drop + chin * fw) * k + .010 * np.sin(ph + (1.2 if i == 0 else -1.7))
        tilt = .30 - .15 * i
        P = np.zeros((R, C, 3))
        w1, w2, w3 = rg.uniform(0, 6.28, 3)
        for r, t in enumerate(a):
            fold = .16 * np.sin(4 * t + 1.6 * np.sin(ph * 2 + w1) + w2) + .10 * np.sin(7 * t - 2.2 * np.sin(ph + w3) + 2 * noise3(np.stack([ph * 1.3, 0 * ph + t, 0 * ph + i * 9], 1), seed))
            q = 1 + fold * (.35 + .65 * max(0, np.cos(t)))
            ox, oy = np.cos(t) * tk * q, np.sin(t) * hh * (1 + .12 * np.sin(3 * ph + w1)) * (1 + .4 * (q - 1))
            ox = ox - oy * tilt
            rr = rc + ox * k
            P[r] = np.stack([d[:, 0] * rr, yc + oy * k, cz + d[:, 2] * rr + fw * .020 * k], 1)
        P = _ring_surface(cx, S, P)
        P = geom.smooth(P.reshape(-1, 3), _ring_quads(R, C), 1, .35).reshape(P.shape)
        W = _neckish(cx.suit_w(P.reshape(-1, 3))); nk = BI['Neck']; W = norm_w(W * .8 + bone_w(Neck=.65, Chest=.35)(P.reshape(-1, 3)) * .5)
        o = grid(f'scarf{i}', P, cu=True, cv=True, W=W.reshape(R, C, NB), slot=slot, layer=layer, tris=tuple(int(x * (.64 if i == 0 else .52)) for x in tris), shade=sh, flip=True, fuzz=.4)
        # where the roll is squashed against the coat its surface folds over: light it as a roll all the same (the shader never flips scarves)
        m_ = P.mean(0); m_ = np.concatenate([m_, m_[:1]])[None]; q = o.v.reshape(R + 1, C + 1, 3) - m_; q /= np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9; nn = o.n.reshape(q.shape); w_ = ss((nn * q).sum(-1), .05, .55)[..., None]; nn = nn * w_ + q * (1 - w_); o.n = (nn / (np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9)).reshape(-1, 3); out.append(o)
    for j, (x0, x1, L, w) in enumerate(tails):
        R2, C2 = 40, 15; s = np.linspace(0, 1, R2); c = np.linspace(-1, 1, C2); y0 = fr.neck[1] - (.012 - drop) * k; L = L + .02 * k
        rg = np.random.default_rng(seed + 40 + j)
        wd = w * (.62 + .38 * ss(s, 0, .5)) / 2
        X = (x0 + (x1 - x0) * s ** .8 + .006 * np.sin(s * 6 + j))[:, None] + c[None] * wd[:, None]; Y = (y0 - s * L)[:, None] - .012 * c[None] * np.sign(x1 - x0) + 0 * X
        p, n, W = S.front(X.ravel(), Y.ravel()); p = p.reshape(R2, C2, 3); n = n.reshape(R2, C2, 3); n = n * .3 + [0, 0, .7]
        fold = .5 + .5 * np.cos(c[None] * 5.2 + 1.2 * np.sin(s * 3 + j)[:, None] + rg.uniform(0, 6))
        fold2 = .5 + .5 * np.cos(c[None] * 11 - 1.5 * np.sin(s * 4)[:, None])
        th = (.007 + (.016 * fold + .004 * fold2) * (1 - .45 * ss(s, .3, 1))[:, None]) * bulk
        zz = gaussian_filter1d(p[..., 2], 4, axis=0); p[..., 2] = np.maximum(p[..., 2], zz)
        T = p + n * (.004 + th * (.35 + .65 * ss(s, .04, .20))[:, None])[..., None]
        lo = p + n * .004
        G_ = np.concatenate([lo[:, :1], T, lo[:, -1:]], 1); W = W.reshape(R2, C2, NB); W = np.concatenate([W[:, :1], W, W[:, -1:]], 1)
        G_ = np.concatenate([G_, (np.concatenate([lo[-1:, :1], lo[-1:], lo[-1:, -1:]], 1))]); W = np.concatenate([W, W[-1:]])
        out.append(grid(f'tail{j}', G_, W=W, slot=slot, layer=layer, tris=(160, 62, 20), shade=sh, flip=True, fuzz=.4))
        if fringe is not None:
            e = T[-1]; ew = W[-1, 1:-1]; q = np.stack([e + [0, .004, 0] - n[-1] * .004, e - [0, .035, 0] - n[-1] * .004, e - [0, .07, 0] - n[-1] * .006])
            U = np.stack([np.broadcast_to((c * .5 + .5) * w, (3, C2)), np.array([.07, .035, 0])[:, None].repeat(C2, 1)], -1)
            keep = [0, 3, 7, 11, 14]; q, U, ew = q[:, keep], U[:, keep] * [1., 1.], ew[keep]
            o = grid(f'fringe{j}', q, W=np.repeat(ew[None], 3, 0), uv=U, slot=slot, layer=layer, tris=(16, 0, 0), alpha=True, two=True, share=fringe, flip=True)
            if shade is not None:                           # patterned scarves: threads in the pattern's average colour
                r_ = np.random.default_rng(3); a_ = np.asarray(shade(dict(p=r_.uniform(0, 1, (4000, 3)), uv=r_.uniform(0, 1, (4000, 2)), n=np.tile([0, 0, 1.], (4000, 1))))['albedo']); o.tint = a_.mean(0) if a_.ndim > 1 else None
            out.append(o)
    return out


def _ring_quads(R, C):
    i = np.arange(R * C).reshape(R, C); a = np.roll(i, -1, 1); b = np.roll(i, -1, 0); return np.stack([i, a, np.roll(a, -1, 0), b], -1).reshape(-1, 4)


class HeadFrame:
    """polar description of the skull: rays from a centre between the ears"""
    def __init__(s, cx):
        v = cx.v; s.cx = cx
        e = v[slice(*mh.EYE_L)].mean(0); s.eye_y = e[1]; s.eye_z = e[2]
        hv = v[np.unique(cx.head_f)]; s.top = hv[:, 1].max(); s.k = cx.k
        s.brow = s.eye_y + .024 * s.k
        up = hv[hv[:, 1] > s.brow]; s.cz = (up[:, 2].min() + up[:, 2].max()) / 2; s.c = np.array([0, s.brow + .005, s.cz])
        s.h = cx.head_sdf()
        s.front = up[:, 2].max(); s.back = up[:, 2].min(); s.side = np.abs(up[np.abs(up[:, 2] - s.cz) < .03][:, 0]).max()

    def dist(s, c, d, rmax=.22):
        t = np.full(len(d), rmax)
        for _ in range(40): t -= np.clip(s.h(c + d * t[:, None]), -.02, .05) * .9
        return t

    def skull(s, ph, el, ear_smooth=True, c=None):
        """skull distance for azimuth ph (0 = front) and elevation el; ears are smoothed away"""
        c = s.c if c is None else c
        d = np.stack([np.sin(ph) * np.cos(el), np.sin(el), np.cos(ph) * np.cos(el)], -1)
        r = s.dist(np.broadcast_to(c, d.reshape(-1, 3).shape), d.reshape(-1, 3)).reshape(ph.shape)
        return r, d


def beanie(cx, slot=SCARF, layer=RIB, cuff=.058, slouch=.03, ease=.010, rim=None, tris=(420, 120, 34), base=.86, bobble=None, tilt=.35, thick=.006, shade=None, back=-.035, name='beanie'):
    H = HeadFrame(cx); k = cx.k; C = 56
    ph = np.linspace(-np.pi, np.pi, C, endpoint=False); fw = .5 + .5 * np.cos(ph)
    rimy = (.016 * fw + back * (1 - fw)) * k if rim is None else rim(ph) * k
    def surf(e, extra, up):        # e 0..1 rim -> crown
        el0 = np.arctan2(rimy, .085 * k); el = el0 + (np.pi / 2 - el0) * e
        r, d = H.skull(ph, np.full(C, 0) + el)
        r = gaussian_filter1d(np.minimum(r, .125 * k), 3.0, mode='wrap')
        q = H.c + d * (r + extra)[:, None]; q[:, 1] += up; return q
    rows = []; tg = []
    n_c = 7
    ec = cuff / (.155 * k)
    rows.append(surf(.05, ease * .2, 0)); tg.append(0)
    for i in range(n_c):
        t = i / (n_c - 1); b = np.sqrt(np.clip(1 - (2 * t - 1) ** 6, 0, 1)); rows.append(surf(ec * t, ease + thick * (.35 + .9 * b), -.002)); tg.append(1)
    es = np.r_[ec * .96, np.linspace(ec * 1.08, .985, 15)]
    for e in es:
        q = (e - ec) / (1 - ec); up = slouch * k * ss(q, .15, 1.) ; bl = .012 * k * np.sin(np.pi * np.clip(q * 1.1, 0, 1))
        p = surf(e, ease + bl * 1.0, up); p[:, 2] -= slouch * .55 * k * ss(q, .3, 1); 
        p += (noise3(p * 26, cx.seed)[:, None] * (p - H.c) * .035) * ss(q, 0, .3); rows.append(p); tg.append(2)
    top = rows[-1].mean(0) + [0, .002, 0]; rows.append(rows[-1] * .1 + top * .9)
    P = np.stack(rows); tg = np.array(tg + [2])
    def sh0(c):
        b = fbm(c['p'] * 22, 3, 5); return dict(albedo=base * (1 + .06 * b), height=.0009 * b)
    out = [grid(name, P, cu=True, W=bone_w(Head=1), slot=slot, layer=layer, tris=tris, shade=shade or sh0, flip=False, fuzz=.4)]
    cx.hat = lambda p, m=.004: _inside_hat(H, p, P, rimy, m)
    if bobble is not None:
        c = top + np.array([0, .036 * k, -.006]); out += pompom(cx, c, .040 * k, bobble, slot)
    return out


def _inside_hat(H, p, P, rimy, m):
    """pull points lying above the rim to just under the hat surface"""
    q = p - H.c; ph = np.arctan2(q[:, 0], q[:, 2]); C = P.shape[1]
    ry = np.interp(ph, np.linspace(-np.pi, np.pi, C + 1), np.r_[rimy, rimy[0]])
    el = np.arctan2(q[:, 1], np.hypot(q[:, 0], q[:, 2])); el0 = np.arctan2(ry, .085 * H.k)
    r, _ = H.skull(ph, np.maximum(el, el0)); r = np.minimum(r, .118 * H.k)
    L = np.linalg.norm(q, axis=1); w = ss(el - el0, -.02, .10)
    tgt = np.minimum(L, r + m)
    return p - q * ((L - tgt) / np.maximum(L, 1e-6) * w)[:, None], w


def pompom(cx, c, r, fur, slot, tris=(150, 48, 14)):
    C, R = 28, 15; a = np.linspace(0, 2 * np.pi, C, endpoint=False); t = np.linspace(.02, np.pi - .02, R)
    d = np.stack([np.stack([np.sin(q) * np.cos(a), np.full(C, np.cos(q)), np.sin(q) * np.sin(a)], 1) for q in t])
    P = c + d * (r * (1 + .10 * noise3(d * 5.3 + 3, 4)))[..., None]
    def sh(q):
        b = noise3(q['p'] * 230, 3) * .6 + noise3(q['p'] * 110, 4) * .6
        return dict(albedo=.84 * (1 + .16 * b), height=.0035 * b)
    out = [grid('bobble', P, cu=True, W=bone_w(Head=1), slot=slot, layer=FUR, tris=tris, shade=sh, flip=False, fuzz=.6)]
    # soft outline: three crossed discs of fibres
    v, f, uv = [], [], []; n = 14; L = .1
    for i, ax in enumerate(np.array([[1, .2, 0], [0, .1, 1], [.2, 1, .1], [.7, .3, .7], [-.7, .3, .7]])):
        ax = ax / np.linalg.norm(ax); u = np.cross(ax, [.3, .9, .2]); u /= np.linalg.norm(u); w = np.cross(ax, u)
        b = np.linspace(0, 2 * np.pi, n + 1); o = np.cos(b)[:, None] * u + np.sin(b)[:, None] * w; base = len(v) * 2 * (n + 1)
        v.append(np.concatenate([c + o * r * .96, c + o * r * 1.22])); j = np.arange(n) + base
        f.append(np.concatenate([np.stack([j, j + 1, j + n + 2], 1), np.stack([j, j + n + 2, j + n + 1], 1)]))
        x = (np.abs((np.arange(n + 1) % 4) - 2) / 2) * L; uv.append(np.concatenate([np.stack([x, 0 * x], 1), np.stack([x, 0 * x + .05], 1)]))
    v, f, uv = np.concatenate(v), np.concatenate(f), np.concatenate(uv); nn = v - c; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    out.append(Part('bobblefur', v, f, bone_w(Head=1)(v), uv, n=nn, slot=slot, layer=FUR, tris=(len(f), 0, 0), alpha=True, two=True, share=fur, fuzz=.6))
    return out


def fur_tube(cx, path, r, fur, W, slot=0, tris=(260, 70, 18), col=(.42, .32, .23), up=(0, 1, 0), closed=False, name='fur', cards=2):
    """fur trim along a path: lumpy tube plus fibre ribbons standing off it"""
    n = len(path); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    B = np.cross(T, up); B /= np.linalg.norm(B, axis=1, keepdims=True); N = np.cross(B, T)
    R = 12; a = np.linspace(0, 2 * np.pi, R, endpoint=False); taper = np.ones(n) if closed else np.minimum(1, .35 + 6 * np.minimum(np.linspace(0, 1, n), np.linspace(1, 0, n)))
    P = np.stack([path + (N * np.cos(q) + B * np.sin(q)) * (r * taper * (1 + .22 * noise3(path * 60 + q * 2, 5)))[:, None] for q in a], 0)
    col = np.array(col)
    def sh(q):
        b = noise3(q['p'] * 200, 3) * .6 + noise3(q['p'] * 90, 4) * .7
        return dict(albedo=col * (.95 * (1 + .30 * b))[:, None], height=.004 * b)
    out = [grid(name, P, cv=True, W=np.repeat(W[None], R, 0), slot=slot, layer=FUR, tris=tris, shade=sh, fuzz=.6, flip=True)]
    m = 2; L = .1
    for c in range(cards):
        an = np.linspace(-1.35, 1.35, cards)[c] if cards > 1 else 0.
        D = N * np.cos(an) + B * np.sin(an)
        q = np.stack([path + D * (r * .75 * taper)[:, None], path + D * (r * 2.15 * taper)[:, None]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; x = np.abs(((s / L) % 2) - 1) * L
        U = np.stack([np.stack([x, 0 * x], 1), np.stack([x, 0 * x + .05], 1)])
        o = grid(f'{name}c{c}', q, W=np.repeat(W[None], 2, 0), uv=U, slot=slot, layer=FUR, tris=((n - 1) * 2, 0, 0), alpha=True, two=True, share=fur, fuzz=.6)
        o.n = np.concatenate([D, D]); o.tint = col; out.append(o)
    return out


def hood_down(cx, S, slot=COAT, layer=MELTON, size=1., fur=None, furcol=(.42, .32, .23), base=.86, tris=(420, 120, 32), seed=0, lining=None):
    """hood resting on the upper back"""
    fr, k = cx.fr, cx.k; C, R = 57, 26
    ph = np.radians(np.linspace(-158, 158, C)); d = np.stack([np.sin(ph), 0 * ph, -np.cos(ph)], 1)
    bk = ss(np.cos(ph), -.55, 1.)                    # 1 = back
    rn = gaussian_filter1d(np.array([_neck_r(cx, a) for a in ph]), 3, mode='nearest'); cz = fr.neck[2] - .004 * k
    hh = (.034 + .062 * bk) * k * size; tk = (.020 + .030 * bk) * k * size
    rc = rn + .022 * k + tk; yc = fr.neck[1] + (.018 - .050 * (1 - bk)) * k - (hh - .034 * k) * .55
    a = np.linspace(0, 2 * np.pi, R, endpoint=False); P = np.zeros((R, C, 3)); rg = np.random.default_rng(seed)
    for r, t in enumerate(a):
        c_, s_ = np.cos(t), np.sin(t)
        f = 1 + .10 * np.sin(3 * t + 2 * np.sin(2 * ph) + 1) + .10 * noise3(np.stack([ph * 2.2, np.full(C, c_ * 1.3), np.full(C, s_ * 1.3)], 1) + seed, 3)
        ox = np.sign(c_) * np.abs(c_) ** .85 * tk * f; oy = np.sign(s_) * np.abs(s_) ** .9 * hh * f
        ox = ox + (oy > 0) * oy * .28 * bk + (oy < 0) * oy * .25 * bk * -1 * .0
        dip = (.020 * bk * k) * np.exp(-((t - np.pi / 2 - .25) / .35) ** 2)       # the opening sinks in between neck and rim
        P[r] = np.stack([d[:, 0] * (rc + ox), yc + oy - dip, cz + d[:, 2] * (rc + ox) + (1 - bk) * .018 * k], 1)
    P = _ring_surface(cx, S, P, off=.002, hoff=.004)
    # stay outside the back of the coat
    q = P.reshape(-1, 3); m = q[:, 2] < fr.neck[2] - .02
    pb, nb_, _ = S.back(q[m, 0], q[m, 1]); q[m, 2] = np.minimum(q[m, 2], pb[:, 2] - .003 + .0 * q[m, 2]) if m.any() else q[m, 2]
    P = geom.smooth(q, _ring_quads(R, C)[np.arange(R * C) % C != C - 1], 2, .4).reshape(P.shape)
    P = np.concatenate([_pinch2(P[:, 0]), P, _pinch2(P[:, -1])], 1)
    W = _neckish(cx.suit_w(P.reshape(-1, 3))); W = norm_w(W + bone_w(Chest=1)(P.reshape(-1, 3)) * 1.0).reshape(P.shape[:2] + (NB,))
    def sh(c):
        b = fbm(c['p'] * 15, 3, seed); f = fbm(c['p'] * 40, 2, seed + 3); v = c['gv']
        L = base * (1 + .05 * b); h = .0016 * b + .0006 * f - .0012 * bump(v - .30, .008) - .0012 * bump(c['gu'] - .5, .004)
        return dict(albedo=L, height=h)
    out = [grid('hood', P, cv=True, W=W, slot=slot, layer=layer, tris=tris, shade=sh, flip=True, fuzz=.3)]
    if fur is not None:
        i = int(round(R * .17)); path = P[i, 2:-2] + d[1:-1] * .004 + [0, .010, 0]; path = gaussian_filter1d(path, 1.5, axis=0, mode='nearest')
        out += fur_tube(cx, path[::2], .021 * k * size, fur, W[i, 2:-2][::2], col=furcol, name='hoodfur')
    return out


def _pinch2(c): m = c.mean(0); return (c * .3 + m * .7)[:, None]


def flat_cap(cx, slot=0, layer=TWEED, shade=None, col=(.20, .17, .13), tris=(420, 120, 34)):
    H = HeadFrame(cx); k = cx.k; C = 64; ph = np.linspace(-np.pi, np.pi, C, endpoint=False); fw = .5 + .5 * np.cos(ph)
    rimy = (.022 * fw - .012 * (1 - fw)) * k
    el0 = np.arctan2(rimy, .085 * k); r, d = H.skull(ph, el0); r = gaussian_filter1d(np.minimum(r, .11 * k), 3, mode='wrap')
    rim = H.c + d * (r + .006)[:, None]
    ctr = np.array([0, H.top + .012 * k, H.cz + .004]); rows = [rim - [0, .001, 0] - d * .004, rim]
    f8 = ss(np.cos(ph), .2, 1.)
    for t in np.linspace(.06, 1, 16):
        bul = np.sin(np.pi * min(t * 1.0, 1) ** .55) * .030 * k * (1 + .9 * f8)
        hgt = (H.top + .010 * k - rim[:, 1]) * (1 - (1 - t) ** 2.1) * (1 - .20 * f8 * (1 - t))
        rr = (np.linalg.norm((rim - ctr)[:, [0, 2]], axis=1)) * (1 - t ** 1.7) + bul
        dd = (rim - ctr) * [1, 0, 1]; dd /= np.linalg.norm(dd, axis=1, keepdims=True)
        q = ctr * [1, 0, 1] + dd * rr[:, None]; q[:, 1] = rim[:, 1] + hgt; rows.append(q)
    P = np.stack(rows)
    def sh0(c):
        L = 1 + .10 * fbm(c['p'] * 30, 3, 5); x = c['p'][:, 0]; h = .0012 * fbm(c['p'] * 30, 3, 2) - .0016 * bump(x, .002)
        L *= 1 - .3 * bump(x, .002); return dict(albedo=np.array(col) * L[:, None], height=h)
    sh = shade or sh0
    out = [grid('cap', P, cu=True, W=bone_w(Head=1), slot=slot, layer=layer, tris=tris, shade=sh, fuzz=.3)]
    out.append(_peak(cx, H, rimy, sh, slot, layer, .050, .014, 62, .008))
    cx.hat = lambda p, m=.003: _inside_hat(H, p, P, rimy, m)
    return out


def _peak(cx, H, rimy, sh, slot, layer, depth, droop, ang, lift, tris=(90, 28, 8), thick=.004):
    k = cx.k; C = 25; ph = np.radians(np.linspace(-ang, ang, C)); ry = np.interp(ph, np.linspace(-np.pi, np.pi, len(rimy) + 1), np.r_[rimy, rimy[0]])
    r, d = H.skull(ph, np.arctan2(ry, .085 * k)); r = np.minimum(gaussian_filter1d(r, 2, mode='nearest'), .11 * k); a = H.c + d * (r + .004)[:, None] + [0, lift * k * .4, 0]
    w = np.cos(ph / np.radians(ang) * np.pi / 2) ** .6; o = a.copy(); o[:, 2] += depth * k * w; o[:, 0] *= 1 + .02 * w; o[:, 1] -= (droop * k) * w * (1 + .5 * (np.abs(ph) / np.radians(ang)) ** 2)
    q = np.linspace(0, 1, 7)[:, None, None]; M = a[None] * (1 - q) + o[None] * q; M[..., 1] += np.sin(np.pi * q[..., 0]) * .004 * k
    und = M[::-1] - [0, thick, 0]; P = np.concatenate([M, und])
    return grid('peak', P, W=bone_w(Head=1), slot=slot, layer=layer, tris=tris, shade=sh, flip=True)


def peaked_cap(cx, col=(.02, .025, .05), band=(.35, .02, .03), tris=(380, 110, 30)):
    H = HeadFrame(cx); k = cx.k; C = 56; ph = np.linspace(-np.pi, np.pi, C, endpoint=False); fw = .5 + .5 * np.cos(ph)
    rimy = (.028 * fw + .002 * (1 - fw)) * k; r, d = H.skull(ph, np.arctan2(rimy, .085 * k)); r = gaussian_filter1d(np.minimum(r, .11 * k), 3, mode='wrap')
    d = d * [1, 0, 1]; d /= np.linalg.norm(d, axis=1, keepdims=True); rim = H.c + d * (r + .005)[:, None]; rim[:, 1] = H.c[1] + rimy
    rows = [rim - d * .004]; tg = [0]
    for t in np.linspace(0, 1, 6): rows.append(rim + [0, .042 * k * t, 0] + d * (.002 * t)); tg.append(1)
    for t in np.linspace(.1, 1, 6): rows.append(rim + d * (.028 * k * np.sin(t * np.pi / 2)) + np.stack([0 * ph, (.042 + .030 * t + .012 * fw * t) * k, 0 * ph], 1)); tg.append(2)
    e = rows[-1]; c = e.mean(0) + [0, .006, 0]
    for t in (.03, .10, .4, .75, .97): rows.append(e * (1 - t) + c * t + [0, .005 * np.sin(np.pi * min(t * 6, 1)), 0]); tg.append(3)
    P = np.stack(rows); y0 = H.c[1]
    def sh(q):
        b = (q['gv'] < .30); L = 1 + .08 * fbm(q['p'] * 30, 2, 2); a = np.where(b[:, None], band, col) * L[:, None]; return dict(albedo=a, height=-.001 * bump(q['gv'] - .30, .01))
    shp = lambda q: dict(albedo=np.tile((.012, .012, .014), (len(q['p']), 1)))
    out = [grid('pcap', P, cu=True, W=bone_w(Head=1), slot=0, layer=MELTON, tris=tris, shade=sh), _peak(cx, H, rimy, shp, 0, LEATHER, .055, .030, 58, .0)]
    p = np.array([[0, y0 + .034 * k + rimy.max(), rim[:, 2].max() + .010]]); out.append(_badge(cx, p[0]))
    cx.hat = lambda p, m=.002: _inside_hat(H, p, P, rimy, m)
    return out


def _badge(cx, p, r=.013, col=(.75, .55, .22)):
    K = 8; a = np.linspace(0, 2 * np.pi, K, endpoint=False); v = np.concatenate([p + np.stack([np.cos(a) * r, np.sin(a) * r * 1.2, 0 * a], 1), [p + [0, 0, .005]]])
    f = np.stack([np.arange(K), (np.arange(K) + 1) % K, np.full(K, K)], 1); return Part('badge', v, f, bone_w(Head=1)(v), v[:, :2], slot=0, layer=LEATHER, tris=(K, 0, 0), shade=lambda q: dict(albedo=np.tile(col, (len(q['p']), 1))))


def brim_hat(cx, col=(.10, .07, .05), band=(.02, .02, .02), tris=(420, 120, 34), brim=.052):
    """trilby"""
    H = HeadFrame(cx); k = cx.k; C = 60; ph = np.linspace(-np.pi, np.pi, C, endpoint=False); fw = .5 + .5 * np.cos(ph)
    rimy = (.024 * fw + .004 * (1 - fw)) * k; r, d = H.skull(ph, np.arctan2(rimy, .085 * k)); r = gaussian_filter1d(np.minimum(r, .11 * k), 3, mode='wrap')
    d = d * [1, 0, 1]; d /= np.linalg.norm(d, axis=1, keepdims=True); rim = H.c + d * (r + .005)[:, None]; rim[:, 1] = H.c[1] + rimy
    sn = np.cos(2 * ph); rows = []
    up = lambda t: (.012 * (1 - fw) - .012 * fw + .006 * -sn) * k * t
    rows.append(rim + [0, -.004, 0]); 
    for t in (1., ): rows.append(rim + d * (brim * k * t) + np.stack([0 * ph, up(t) - .003, 0 * ph], 1))
    for t in (1., .6, .25, .0): rows.append(rim + d * (brim * k * t) + np.stack([0 * ph, up(t) + .001, 0 * ph], 1))
    ch = .098 * k
    for t in np.linspace(.08, 1, 10):
        s = 1 - .16 * t - .10 * t * ss(np.cos(ph), .2, 1); q = H.c * [1, 0, 1] + (rim - H.c) * [1, 0, 1] * s[:, None]; q[:, 1] = rim[:, 1] + ch * t * (1 - .12 * (1 - fw)); rows.append(q)
    e = rows[-1]; c = e.mean(0)
    for t in (.12, .45, .8, .99):
        q = e * (1 - t) + c * t; q[:, 1] += .008 * k * np.sin(np.pi * min(t * 3, 1)) - .024 * k * ss(t, .2, .8); rows.append(q)
    P = np.stack(rows)
    def sh(q):
        b = np.abs(q['p'][:, 1] - (H.c[1] + .024 * k + .012)) ; on = (q['gv'] > .32) & (q['gv'] < .47); L = 1 + .1 * fbm(q['p'] * 25, 3, 2); return dict(albedo=np.where(on[:, None], band, col) * L[:, None], height=.001 * on + .0008 * fbm(q['p'] * 25, 3, 2))
    cx.hat = lambda p, m=.002: _inside_hat(H, p, P, rimy, m)
    return [grid('hat', P, cu=True, W=bone_w(Head=1), slot=0, layer=MELTON, tris=tris, shade=sh, fuzz=.3)]


def beret(cx, slot=SCARF, tris=(300, 90, 26), base=.86):
    H = HeadFrame(cx); k = cx.k; C = 56; ph = np.linspace(-np.pi, np.pi, C, endpoint=False); fw = .5 + .5 * np.cos(ph)
    rimy = (.030 * fw - .004 * (1 - fw) + .012 * np.sin(ph)) * k; el0 = np.arctan2(rimy, .085 * k); r, d = H.skull(ph, el0); r = gaussian_filter1d(np.minimum(r, .11 * k), 3, mode='wrap')
    rim = H.c + d * (r + .005)[:, None]; ctr = np.array([-.012 * k, H.top + .020 * k, H.cz - .015 * k]); rows = [rim - d * .004, rim]
    for t in np.linspace(.05, 1, 17):
        bul = np.sin(np.pi * t ** .5) * (.040 + .022 * np.cos(ph + 2.2)) * k; dd = (rim - ctr) * [1, 0, 1]; L = np.linalg.norm(dd, axis=1); dd /= L[:, None]
        rr = L * (1 - t ** 1.5) + bul; q = ctr * [1, 0, 1] + dd * rr[:, None]; q[:, 1] = rim[:, 1] + (ctr[1] - rim[:, 1]) * (1 - (1 - t) ** 2.6) - .010 * k * np.cos(ph + 2.2) * -np.sin(np.pi * t); q += noise3(q * 28, 5)[:, None] * [.004, .004, .004]; rows.append(q)
    P = np.stack(rows)
    cx.hat = lambda p, m=.002: _inside_hat(H, p, P, rimy, m)
    return [grid('beret', P, cu=True, W=bone_w(Head=1), slot=slot, layer=MELTON, tris=tris, shade=lambda c: dict(albedo=base * (1 + .06 * fbm(c['p'] * 25, 3, 5)), height=.001 * fbm(c['p'] * 30, 3, 5)), fuzz=.5)]


def hijab(cx, S, slot=SCARF, tris=(760, 210, 56), base=.86, seed=0):
    H = HeadFrame(cx); k = cx.k; out = []
    C, R = 64, 22; ps = np.linspace(-np.pi, np.pi, C, endpoint=False)         # around the face, 0 = up
    c = np.array([0, H.eye_y - .012 * k, H.cz + .012 * k])
    up = np.cos(ps); a0 = np.radians(54 - 4 * up + 4 * np.abs(np.sin(ps)) - 10 * ss(-up, .3, 1))     # opening half angle
    rows = []
    for i, t in enumerate(np.linspace(0, 1, R)):
        al = a0 + (np.pi - .02 - a0) * t; d = np.stack([np.sin(ps) * np.sin(al), up * np.sin(al), np.cos(al)], 1)
        r = np.minimum(H.dist(np.broadcast_to(c, d.shape), d, .24), (.150 + .02 * ss(-up, 0, 1)) * k); r = gaussian_filter1d(r, 2.5, mode='wrap')
        f = .0035 * np.sin(9 * al + 3 * np.sin(ps * 2) + 1) * ss(t, .05, .3) + .003 * noise3(d * 6 + seed, 3)
        rows.append(c + d * (r + .009 + .006 * np.sin(np.pi * t) + f)[:, None])
    P = np.stack([rows[0] - (rows[0] - c) * .06 - [0, 0, .008]] + rows)
    sh = lambda q: dict(albedo=base * (1 + .04 * fbm(q['p'] * 20, 3, 5)), height=.0014 * fbm(q['p'] * np.array([18, 30, 18]), 3, seed) + .0003 * noise3(q['p'] * 160, 2))
    W = cx.body_w(P.reshape(-1, 3)); h = BI['Head']; n = BI['Neck']; W2 = np.zeros_like(W); W2[:, h] = W[:, h]; W2[:, n] = 1 - W[:, h]
    y = P.reshape(-1, 3)[:, 1]; hd = ss(y, cx.fr.head[1] - .05 * k, cx.fr.head[1] + .02 * k); W2 = np.zeros_like(W); W2[:, h] = hd; W2[:, n] = 1 - hd
    out.append(grid('hijab', P, cu=True, W=W2.reshape(P.shape[:2] + (NB,)), slot=slot, layer=SMOOTH, tris=(int(tris[0] * .42),) + tuple(int(x * .42) for x in tris[1:]), shade=sh, flip=False, fuzz=.35))
    out += scarf(cx, S, slot=slot, layer=SMOOTH, bulk=1.12, drop=-.004, tails=(), shade=sh, tris=tuple(int(x * .58) for x in tris), seed=seed + 3, rings=2, chin=.012)
    cx.hat = lambda p, m=.003: (c + (p - c) * .93, np.ones(len(p)))
    cx.covered = lambda p: np.arccos(np.clip(((p - c) / np.linalg.norm(p - c, axis=1, keepdims=True))[:, 2], -1, 1)) > np.interp(np.arctan2(p[:, 0], p[:, 1] - c[1]), np.r_[ps, np.pi], np.r_[a0, a0[0]]) + .10
    return out


# ================================================================ straps, bags, toggles
def ribbon(cx, name, C, N, W, width, thick, tris, shade, slot=0, layer=LEATHER, closed=False, dens=1., side=None):
    """flat band along a path C with surface normals N"""
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S_ = np.cross(N, T) if side is None else side; S_ /= np.linalg.norm(S_, axis=1, keepdims=True); w = width / 2
    P = np.stack([C - S_ * w, C - S_ * w * .92 + N * thick, C + S_ * w * .92 + N * thick, C + S_ * w])
    return grid(name, P, cu=closed, W=np.repeat(W[None], 4, 0), slot=slot, layer=layer, tris=tris, shade=shade, flip=False, dens=dens)


def flat_shade(col, var=.08, h=.0005, seed=0):
    col = np.array(col, float)
    return lambda c: dict(albedo=col * (1 + var * fbm(c['p'] * 40, 3, seed))[:, None], height=h * fbm(c['p'] * 60, 3, seed))


def rbox(c, hx, hy, hz, R=10, C=28, p=4., taper=0., bulge=.0):
    """superellipsoid block"""
    a = np.linspace(0, 2 * np.pi, C, endpoint=False); t = np.linspace(-np.pi / 2 + .02, np.pi / 2 - .02, R); e = 2 / p; sg = lambda x: np.sign(x) * np.abs(x) ** e; rows = []
    for q in t: r = np.abs(np.cos(q)) ** e; y = sg(np.sin(q)); f = 1 - taper * y; rows.append(np.stack([sg(np.cos(a)) * r * hx * f, np.full(C, y * hy), sg(np.sin(a)) * r * hz * f * (1 + bulge * (1 - y ** 2))], 1))
    return np.stack(rows) + np.asarray(c)


def crossbody(cx, S, col=(.12, .05, .03), side=-1, size=(.115, .085, .038), drop=-.02, tris=(330, 90, 26)):
    """strap over one shoulder, bag on the opposite hip"""
    fr, k = cx.fr, cx.k; n = 60; th = np.linspace(-np.pi, np.pi, n, endpoint=False); yh = fr.hip[1] + drop * k + .09 * k; ys = fr.sh[1] + .035 * k
    q = (1 - np.cos(th - np.radians(100) * side)) / 2; y = yh + (ys - yh) * q ** .9      # q: 0 at the bag, 1 over the shoulder
    P, N, W = S.around(th, y)
    top = q > .86; w = ss(q, .80, .95)[:, None]; xs = -side * .085 * k                    # shoulder part: take it from above
    zt = fr.sh[2] + np.sin(th * -side) * 0 + np.interp(th * -side, [np.radians(40), np.radians(140)], [.07 * k, -.07 * k]); pd, nd, wd = S.down(np.full(n, xs), zt); P = P * (1 - w) + pd * w; N = N * (1 - w) + nd * w; W = W * (1 - w) + wd * w
    P = gaussian_filter1d(P, 1.2, axis=0, mode='wrap'); N = gaussian_filter1d(N, 1.5, axis=0, mode='wrap'); N /= np.linalg.norm(N, axis=1, keepdims=True); P = S.lift(P, .003); P = S.lift(gaussian_filter1d(P, 1.2, axis=0, mode='wrap'), .003, 2)
    o = [ribbon(cx, 'strap', P + N * .004, N, norm_w(W), .020 * k, .004, (int(tris[0] * .34), int(tris[1] * .34), 0), flat_shade(col), closed=True)]
    pb, nb, wb = S.around(np.array([np.radians(80) * side]), np.array([yh - size[1] * k])); c = pb[0] + nb[0] * (size[2] + .008) * k; B = rbox([0, 0, 0], size[0] * k, size[1] * k, size[2] * k, p=5, taper=.08)
    z = nb[0] * [1, 0, 1]; z /= np.linalg.norm(z); x = np.cross([0, 1, 0], z); M = np.stack([x, [0, 1, 0], z], 1); B = B @ M.T + c
    colr = np.array(col)
    def sh(q_):
        l = (q_['p'] - c) @ M; u, v = l[:, 0] / k, l[:, 1] / k; L = 1 + .10 * fbm(q_['p'] * 40, 3, 2); f = (l[:, 2] > 0); e = v + size[1] * .15 + .018 * np.cos(u / size[0] * 1.5); h = f * .003 * ss(e, -.002, .002); L *= 1 - .4 * f * bump(e + .002, .004); cl = f * (np.maximum(np.abs(u) / .012, np.abs(v + size[1] * .22) / .009) < 1)
        a = colr * L[:, None]; a[cl > 0] = (.55, .40, .16); return dict(albedo=a, height=h + .003 * cl)
    o.append(grid('bag', B, cu=True, W=bone_w(Hips=.85, UpLegR=.15) if side < 0 else bone_w(Hips=.85, UpLegL=.15), slot=0, layer=LEATHER, tris=(int(tris[0] * .66), int(tris[1] * .66), tris[2]), shade=sh, flip=True)); return o


def backpack(cx, S, col=(.05, .06, .08), size=(.145, .215, .085), acc=(.20, .10, .04), tris=(560, 150, 36)):
    fr, k = cx.fr, cx.k; cy = fr.neck[1] - .055 * k - size[1] * k; pb, nb, _ = S.back(np.array([0., .08 * k, -.08 * k]), np.array([cy, cy + .05, cy + .05])); zc = pb[:, 2].min() - size[2] * k * .86; c = np.array([0, cy, zc]); B = rbox(c, size[0] * k, size[1] * k, size[2] * k, R=14, C=36, p=3.4, taper=.10, bulge=.12)
    col, acc = np.array(col), np.array(acc)
    def sh(q):
        l = (q['p'] - c) / k; u, v = l[:, 0], l[:, 1]; b = fbm(q['p'] * 26, 3, 3); L = 1 + .10 * b; f = l[:, 2] < -.02; h = .0016 * b; z1 = bump(v - .10 + .04 * (u / size[0]) ** 2, .003); pk = np.maximum(np.abs(u) / (size[0] * .70), np.abs(v + .085) / .085) ; h += f * .006 * (1 - ss(pk, .94, 1.0)) - .003 * z1 * f - .002 * f * bump(v + .015, .003) * (pk < 1); L *= 1 - f * .45 * np.maximum(bump(pk - 1, .03), .8 * z1)
        a = col * L[:, None]; t = f * (np.maximum(np.abs(u) / .022, np.abs(v - .045) / .014) < 1); a[t > 0] = acc; return dict(albedo=a, height=h)
    W = bone_w(Chest=.72, Spine=.28); o = [grid('backpack', B, cu=True, W=W, slot=0, layer=NYLON, tris=(int(tris[0] * .55), int(tris[1] * .55), tris[2]), shade=sh, flip=True)]
    for s in (1, -1):
        n = 22; t = np.linspace(0, 1, n); x = s * k * (.082 + .012 * np.sin(np.pi * t) + .055 * ss(t, .72, 1.)); y = fr.sh[1] + .02 * k - .27 * k * ss(t, .18, 1) ; pf, nf, wf = S.front(x[6:], y[6:]); zt = np.linspace(zc + size[2] * k * .8, pf[0, 2], 7)[:-1]; pd, nd, wd = S.down(np.full(6, x[5]), zt)
        a0 = np.arctan2(pf[-1, 0], pf[-1, 2] - fr.cz(np.array([pf[-1, 1]]))[0]); th = np.linspace(a0, s * np.radians(152), 11)[1:]; pa, na, wa = S.around(th, pf[-1, 1] - .055 * k * np.linspace(0, 1, 11)[1:])      # on under the arm, back to the foot of the bag
        P = np.concatenate([pd, pf, pa]); N = np.concatenate([nd, nf, na]); w = np.concatenate([wd, wf, wa]); P = gaussian_filter1d(P, 1.1, axis=0, mode='nearest'); N = gaussian_filter1d(N, 1.5, axis=0, mode='nearest'); N /= np.linalg.norm(N, axis=1, keepdims=True); P = S.lift(P, .003)
        o.append(ribbon(cx, 'bpstrap' + 'LR'[s < 0], P + N * .004, N, _neckish(w), .042 * k, .010, (int(tris[0] * .24), int(tris[1] * .26), 0), flat_shade(col * .8), layer=NYLON))
    return o


def toggles(cx, S, ys, x=.0, col=(.16, .085, .035), cord=(.30, .22, .13)):
    """duffle coat: horn toggle, leather patches and cord loops"""
    V, F, W, U, n0 = [], [], [], [], 0; k = cx.k; K = 6; o = []
    for y in ys:
        p, n, w = S.front(np.array([x - .012]), np.array([y])); c = p[0] + n[0] * .010; t = np.linspace(-1, 1, 5); r = np.array([.35, .85, 1, .85, .35]) * .0068 * k; a = np.linspace(0, 2 * np.pi, K, endpoint=False)
        P = np.stack([c + [q * .026 * k, 0, 0] + np.stack([0 * a, np.cos(a) * rr, np.sin(a) * rr], 1) for q, rr in zip(t, r)]); i = np.arange(5 * K).reshape(5, K); j = np.roll(i, -1, 1); f = np.concatenate([np.stack([i[:-1], j[:-1], j[1:]], -1).reshape(-1, 3), np.stack([i[:-1], j[1:], i[1:]], -1).reshape(-1, 3)])
        V.append(P.reshape(-1, 3)); F.append(f + n0); W.append(np.repeat(w, 5 * K, 0)); U.append(np.stack([np.repeat(np.arange(5), K) * .008, np.tile(np.arange(K), 5) * .005], 1)); n0 += 5 * K
    v, f = np.concatenate(V), np.concatenate(F); nrm = weld_normals(v, f); ctr = np.concatenate([np.repeat(q.mean(0)[None], len(q), 0) for q in V]);
    if ((v - ctr) * nrm * [0, 1, 1]).sum() < 0: f = f[:, ::-1]
    o.append(Part('toggles', v, f, np.concatenate(W), np.concatenate(U), slot=0, layer=LEATHER, tris=(len(f), 0, 0), shade=flat_shade(col, .3), dens=1.5))
    for s in (1, -1):
        X, Y = [], []; q = np.linspace(-1, 1, 5)
        for y in ys: pass
        P = []; Ws = []
        for y in ys:
            xx = x + s * np.array([.012, .058, .062, .098]) * k; hh = np.array([.0035, .0035, .016, .016]) * k; pp, nn, ww = S.front(np.r_[xx, xx], np.r_[y + hh, y - hh]); P.append((pp + nn * .004).reshape(2, 4, 3)); Ws.append(ww.reshape(2, 4, NB))
        v = np.concatenate([q_.reshape(-1, 3) for q_ in P]); w = np.concatenate([q_.reshape(-1, NB) for q_ in Ws]); f1 = np.array([[0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6]]);  f1 = f1 if s < 0 else f1[:, ::-1]; f = np.concatenate([f1 + 8 * i for i in range(len(ys))])
        uv = np.tile(np.stack([np.tile([0, .046, .05, .09], 2), np.repeat([.03, 0], 4)], 1), (len(ys), 1)); b = np.arange(len(f)) < 4
        nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = f if nn[:, 2].sum() > 0 else f[:, ::-1]
        cc, lc = np.array(cord), np.array(col)
        o.append(Part('loops' + 'LR'[s < 0], v, f, w, uv, n=np.tile([0, 0, 1.], (len(v), 1)), slot=0, layer=LEATHER, tris=(len(f), 0, 0), shade=lambda c: dict(albedo=np.where(c['uv'][:, :1] < .048, cc, lc * .7), height=.001 * bump(np.abs(c['uv'][:, 1] - .015) - .010, .002)), bake=b, dens=1.5))
    return o


def tartan(sett, scale=.10, base=.9):
    """sett: list of (width, linear rgb)"""
    w = np.array([s[0] for s in sett], float); w = np.r_[0, np.cumsum(w)] / w.sum(); C = np.array([s[1] for s in sett])
    def look(x): x = np.abs(((x / scale) % 2) - 1); return C[np.clip(np.searchsorted(w, x, 'right') - 1, 0, len(C) - 1)]
    def sh(c):
        u = c['uv']; tw = (np.sin((u[:, 0] + u[:, 1]) * 900) > 0)[:, None]; a = look(u[:, 0]) * .5 + look(u[:, 1]) * .5; a = a * (1 + .12 * (tw - .5)); b = fbm(c['p'] * 18, 3, 3); return dict(albedo=a * base * (1 + .06 * b)[:, None], height=.0012 * b)
    return sh
