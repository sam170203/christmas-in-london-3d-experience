"""Clothing. Upper garments start from the suit surface, are eased off the body, relaxed so they bridge hollows,
extended downwards into a skirt when they are long, then draped with the XPBD solver so real folds appear."""
import numpy as np
import geom, mh
from mh import BI, NB


class Part:
    """hi-res piece: v, f (quads, degenerate = tri), uv per corner, weights, tint slot, albedo luminance etc."""
    def __init__(s, v, f, W, uv=None, slot=1, **k):
        s.v, s.f, s.W, s.uv, s.slot = v, f, W, uv, slot
        s.__dict__.update(k)


# joint-based body coordinates ------------------------------------------------------------
class Frame:
    def __init__(s, A):
        s.A = A; s.H = A['H']; s.T = A['T']
        J = lambda n: s.H[BI[n]]
        s.neck, s.hip, s.head = J('Neck'), (J('UpLegL') + J('UpLegR')) / 2, J('Head')
        s.waist = J('Spine')[1] + (J('Chest')[1] - J('Spine')[1]) * .45
        s.knee, s.ankle = J('LegL')[1], J('FootL')[1]
        s.sh, s.el, s.wr = J('ArmL'), J('ForeArmL'), J('HandL')
        s.h = A['v'][slice(*mh.BODY), 1].max(); s.k = s.h / 1.7

    def arm(s, p):
        """per point: side (+1 L, -1 R), t along the arm (0 shoulder, 1 elbow, 2 wrist), angle around it, radius"""
        side = np.where(p[:, 0] >= 0, 1., -1.); q = p.copy(); q[:, 0] *= side
        def seg(a, b):
            d = b - a; L = np.linalg.norm(d); d = d / L
            t = (q - a) @ d / L; r = q - a - np.outer((q - a) @ d, d)
            return t, r, d, L
        t0, r0, d0, L0 = seg(s.sh, s.el); t1, r1, d1, L1 = seg(s.el, s.wr)
        m = (d0 + d1); m /= np.linalg.norm(m)
        w = np.clip(((q - s.el) @ m) / .08 + .5, 0, 1); w = w * w * (3 - 2 * w)
        t = t0 * (1 - w) + (1 + t1) * w
        r = r0 * (1 - w[:, None]) + r1 * w[:, None]
        d = d0 * (1 - w[:, None]) + d1 * w[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True)
        bx = np.cross(d, [0, 0, 1.]); bx /= np.linalg.norm(bx, axis=1, keepdims=True); bz = np.cross(bx, d)
        # angle: 0 towards the body side of the arm (inseam)
        ang = np.arctan2((r * bz).sum(1), -(r * bx).sum(1))
        return side, t, ang, np.linalg.norm(r, axis=1), (L0, L1)

    def theta(s, p):
        """angle around the trunk, 0 = front, + towards the left side"""
        return np.arctan2(p[:, 0], p[:, 2] - s.cz(p[:, 1]))

    def cz(s, y):
        ys = [s.ankle, s.knee, s.hip[1], s.H[BI['Spine']][1], s.H[BI['Chest']][1], s.neck[1], s.head[1]]
        zs = [s.hip[2] + .005, s.hip[2] + .005, s.hip[2], s.H[BI['Spine']][2] + .03, s.H[BI['Chest']][2] + .015, s.neck[2] + .01, s.head[2]]
        return np.interp(y, ys, zs)


def arm_mask(W):
    a = [BI[x + s] for x in ('Arm', 'ForeArm', 'Hand', 'Fing', 'FingB', 'Thumb') for s in 'LR']
    return W[:, a].sum(1)


def cut(v, f, W, s):
    """keep faces inside s>0 and slide the new rim onto s = 0"""
    keep = (s[f] > 0).all(1); fk = f[keep]
    e = geom.edges(f); ins = s > 0
    c = e[ins[e[:, 0]] != ins[e[:, 1]]]
    a = np.where(ins[c[:, 0]], c[:, 0], c[:, 1]); b = np.where(ins[c[:, 0]], c[:, 1], c[:, 0])
    t = s[a] / (s[a] - s[b])
    nv, nW, cnt = np.zeros_like(v), np.zeros_like(W), np.zeros(len(v))
    np.add.at(nv, a, v[a] + (v[b] - v[a]) * t[:, None]); np.add.at(nW, a, W[a] + (W[b] - W[a]) * t[:, None]); np.add.at(cnt, a, 1)
    m = cnt > 0; v, W = v.copy(), W.copy()
    v[m] = nv[m] / cnt[m, None]; W[m] = nW[m] / cnt[m, None]
    fk, v, W, _ = geom.compact(fk, v, W)
    return v, fk, W


def loop_of(f, v, y=None, pick=None):
    L = geom.boundary_loops(f)
    return min(L, key=lambda l: pick(v[l]))


def skirt_weights(fr, p, hang=1.0):
    """hips -> skirt panel bones, by angle and height"""
    W = np.zeros((len(p), NB))
    th = np.degrees(fr.theta(p))
    cs = sorted((a, BI[n]) for n, a in mh.SKIRT_ANG.items()); A = np.array([c[0] for c in cs]); I = [c[1] for c in cs]
    A = np.r_[A[-1] - 360, A, A[0] + 360]; I = [I[-1]] + I + [I[0]]
    k = np.clip(np.searchsorted(A, th) - 1, 0, len(A) - 2); t = (th - A[k]) / (A[k + 1] - A[k]); t = t * t * (3 - 2 * t)
    I = np.array(I); r = np.arange(len(p))
    d = np.clip((fr.hip[1] + .07 * fr.k - p[:, 1]) / (.24 * fr.k), 0, 1); d = d * d * (3 - 2 * d) * hang
    np.add.at(W, (r, I[k]), (1 - t) * d); np.add.at(W, (r, I[k + 1]), t * d)
    W[:, BI['Hips']] += 1 - d
    return W


def upper(fr, vbody, sdf, hem, sleeve=1.97, neck=.0, ease=.022, sleeve_ease=.016, flare=.035, belt=None, thick=.012, relax=40,
          wrinkle=1.04, steps=70, seed=0, sub=1, row=.028, drape_k=.10, hem_ease=0.0, gather=None, body_relax=1.0, flute=.012, nfl=7, lift_=0.):
    """hem: height of the bottom edge (m). flare: outward metres per metre below the hip."""
    v, f, W = _suit(vbody)
    k = fr.k
    am = arm_mask(W); side, t, ang, _, _ = fr.arm(v)
    long = hem < fr.hip[1] + .03 * k
    ycut = fr.hip[1] + .085 * k if long else hem
    th = fr.theta(v)
    # neckline dips at the front
    ny = fr.neck[1] + (.055 - .045 * np.cos(th) + neck) * k
    s = np.minimum((ny - v[:, 1]) * 1., np.where(am > .5, 9, v[:, 1] - ycut))
    s = np.where((am > .5), np.minimum(s, (sleeve - t) * .26), s)
    v, f, W = cut(v, f, W, s)
    v, f, W = geom.subdivide(v, f, W)
    am = arm_mask(W); a = np.clip(am * 1.3 - .15, 0, 1)
    n = geom.normals(v, f)
    e = ease * (1 - a) + sleeve_ease * a
    v = v + n * e[:, None]
    rim = np.unique(np.concatenate(geom.boundary_loops(f)))
    E = geom.edges(f)
    # taut membrane: smooth, then push back out of the eased body
    lo = thick + .5 * e
    m = np.ones(len(v)); m[rim] = .15
    for i in range(relax):
        v = geom.smooth(v, f, 1, .6 * body_relax, mask=m, e=E)
        d = sdf(v); g = sdf.grad(v); v = v + g * np.maximum(lo - d, 0)[:, None]
    if long:
        L = loop_of(f, v, pick=lambda p: p[:, 1].mean() + 10 * (abs(p[:, 0].mean()) > .05))
        ring = v[L]; thr = fr.theta(ring)
        yr = ring[:, 1].mean()
        rows = max(3, int(round((yr - hem) / row)))
        # widest hip outline, convex
        big = _hull_radius(vbody_suit := _suit(vbody)[0], fr, fr.hip[1] - .10 * k, fr.hip[1] + .06 * k, thr) + ease + thick * .6
        r0 = np.hypot(ring[:, 0], ring[:, 2] - fr.cz(ring[:, 1]))
        V, F, base = [v], [f], len(v); prev = L; m = len(L)
        rg = np.random.default_rng(seed + 77); fl = np.zeros(m)
        for q_ in range(nfl - 3, nfl + 4): fl += rg.uniform(.3, 1) * np.cos(q_ * thr + rg.uniform(0, 6.28))
        fl = np.sign(fl) * np.abs(fl / np.abs(fl).max()) ** .8
        for j in range(1, rows + 1):
            y = yr + (hem - yr) * j / rows
            q = np.clip((yr - y) / (.17 * k), 0, 1); q = q * q * (3 - 2 * q)
            rr = r0 * (1 - q) + big * q + max(0, fr.hip[1] - y) * flare
            rr = rr + flute * fl * np.clip((yr - y) / max(yr - hem, .1), 0, 1) ** 1.3
            V.append(np.stack([np.sin(thr) * rr, np.full(m, y), np.cos(thr) * rr + fr.cz(np.full(m, y))], 1))
            cur = np.arange(m) + base; base += m
            F.append(np.stack([prev, np.roll(prev, -1), np.roll(cur, -1), cur], 1)[:, ::-1]); prev = cur
        v = np.concatenate(V); f = np.concatenate(F)
        f = _orient(v, f)
        Wn = np.zeros((len(v), NB)); Wn[:len(W)] = W; W = Wn
        i = np.arange(len(W)) >= len(a); W[i, BI['Hips']] = 1
    for _ in range(sub): v, f, W = geom.subdivide(v, f, W)
    am = arm_mask(W); a = np.clip(am * 1.3 - .15, 0, 1); side, t, ang, rad, _ = fr.arm(v)
    # ---- drape
    st = np.full(len(v), 1.0 + (wrinkle - 1) * .5)
    st += (wrinkle - 1) * a * (.6 + 1.2 * np.exp(-((t - 1.05) / .28) ** 2) + .5 * np.exp(-((t - 1.85) / .2) ** 2))
    tk = drape_k * np.clip(1 - (fr.hip[1] + .06 * k - v[:, 1]) / (.12 * k), .02, 1) * (1 - .85 * a)
    tk = np.where(a > .5, drape_k * .10, tk)
    pin = np.zeros(len(v)); ys = fr.neck[1] - .02 * k
    pin[(v[:, 1] > ys) & (am < .3)] = 1
    tgt = v.copy()
    if belt is not None:
        by, bw, bd = belt     # height, half width, squeeze
        q = np.exp(-((v[:, 1] - by) / bw) ** 4) * (1 - a)
        n = geom.normals(v, f); tgt = v - n * (q * bd)[:, None]; tk = np.maximum(tk, q * .5)
        st = st + q * .03 + .02 * np.exp(-((v[:, 1] - by) / (bw * 5)) ** 2) * (1 - a)
    if gather is not None: st = st + gather(v, a, t)
    x = geom.cloth(v, f, sdf, thick=thick, stretch=st, steps=steps, pin=pin, target=tgt, tk=tk, seed=seed, rest=v)
    x = geom.smooth(x, f, 1, .5)
    if long:
        q = fr.hip[1] + .07 * k > x[:, 1]; q &= a < .5
        W[q] = skirt_weights(fr, x[q])
    return Part(x, f, W, slot=1, arm=a, t=t, ang=ang, side=side)


def _suit(vb):
    f = mh.base()[2]['helper-tights'][..., 0]
    f, v, W, _ = geom.compact(f, vb, mh.weights()); return v, f, W


def _hull_radius(v, fr, y0, y1, th):
    from scipy.spatial import ConvexHull
    p = v[(v[:, 1] > y0) & (v[:, 1] < y1)]
    p = p[np.abs(p[:, 0]) < .30 * fr.k]
    q = np.stack([p[:, 0], p[:, 2] - fr.cz(p[:, 1])], 1)
    h = ConvexHull(q); eq = h.equations
    d = np.stack([np.sin(th), np.cos(th)], 1)
    den = d @ eq[:, :2].T
    r = np.where(den > 1e-6, -eq[:, 2] / np.maximum(den, 1e-6), np.inf).min(1)
    from scipy.ndimage import gaussian_filter1d
    return r


def _orient(v, f):
    """make winding consistent with outward normals: majority test on the appended rows"""
    n = geom.normals(v, f)
    # compare signed volume contribution of a skirt face with its outward direction
    q = f[-1]; c = v[q].mean(0); nn = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
    if nn[0] * c[0] + nn[2] * c[2] < 0:
        raise RuntimeError('skirt winding')
    return f
