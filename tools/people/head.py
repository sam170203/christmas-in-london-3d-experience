"""Head, eyes, hands: MakeHuman topology, painted from scratch. All paint masks live in the coordinates of the
unmorphed base mesh (decimetres), so they follow every face."""
import numpy as np
import geom, mh, bake
from bake import Part
from mh import BI, NB
from geom import fbm, noise3
from wear import ss, bump, SKIN, SMOOTH, LEATHER, KNIT, SKINT, weld_normals, norm_w

SKINS = {   # linear RGB: base, how much red shows through, lips
    'fair': ((.62, .40, .30), 1.15, (.42, .15, .13)), 'light': ((.55, .335, .235), 1.0, (.38, .14, .115)), 'olive': ((.44, .262, .165), .8, (.32, .125, .10)),
    'tan': ((.335, .185, .108), .65, (.25, .095, .075)), 'brown': ((.20, .102, .056), .45, (.155, .060, .050)), 'deep': ((.098, .049, .028), .3, (.095, .040, .036)),
    'eastasian': ((.53, .335, .222), .8, (.36, .135, .115)),
}
IRIS = {'brown': (.10, .045, .018), 'dark': (.035, .017, .009), 'blue': (.12, .22, .34), 'green': (.12, .17, .085), 'hazel': (.17, .10, .035), 'grey': (.19, .23, .26)}


def _warp(x, c, w, g):
    """monotone map magnifying |x-c|<w by g"""
    t = np.linspace(x.min() - .01, x.max() + .01, 2000); d = 1 + (g - 1) * np.exp(-np.abs((t - c) / w) ** 4); s = np.r_[0, np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(t))]
    return np.interp(x, t, s)


def _face_cloud():
    v, vt, Gp = mh.base(); q = Gp['body']; f, u = q[..., 0], q[..., 1]
    W = mh.weights(); k = W[f].mean(1); uv = vt[u]
    mouth = (uv[..., 0].mean(1) > .75) & (uv[..., 1].mean(1) < .145)
    yb = v[f].mean(1)[:, 1]
    keep = (k[:, BI['Head']] + k[:, BI['Neck']] > .35) & ~mouth & (yb > 5.35)
    return f[keep], uv[keep]


def head_parts(cx, skin='light', iris='brown', age=.4, seed=0, brow=(.06, .035, .02), brow_w=1., brow_dark=.85, lips=0., lipcol=None, stubble=0., beardcol=(.05, .035, .025), makeup=0., blush=.35, tris=(1500, 420, 110), dens=3.4,
               buzz=None, freckles=0., cull=None, eye_tris=(56, 20, 0), hat_margin=.004):
    base_v = mh.base()[0]; f, uvc = _face_cloud(); v = cx.v; W = mh.weights()
    F, UV = bake.quad_tris(f, uvc)
    # one Catmull-Clark level for the hi-res head
    f2, v2, W2, b2, src = geom.compact(f, v, W, base_v)
    uid = np.unique(np.concatenate([f2.reshape(-1, 1).astype(float), np.round(uvc.reshape(-1, 2), 6)], 1), axis=0, return_index=True, return_inverse=True)
    # subdivide with split uv vertices tied by position: subdivide the welded mesh, carry uv through a parallel split mesh
    sv, sf, suv, sW, sb, sidx = bake.split_seams(v2, f2, uvc, W2, b2)
    hv, hf, hb, hW = geom.subdivide(v2, f2, b2, W2)
    qv, qf, quv, qb = geom.subdivide(sv, sf, np.asarray(suv), sb, smooth=False)
    # match split subdivided vertices to welded smooth ones through base coordinates
    from scipy.spatial import cKDTree
    d, j = cKDTree(hb).query(qb); assert d.max() < 1e-6, d.max()
    P = hv[j]; Wq = hW[j]; n = geom.normals(hv, hf)[j]
    if getattr(cx, 'hat', None) is not None:
        P, w = cx.hat(P, hat_margin * -1); hv2 = hv.copy(); hv2[j] = P; n2 = geom.normals(hv2, hf)[j]; n = np.where(w[:, None] > .02, n2, n)
    T = bake.quad_tris(qf)
    # drop skin that nobody can see
    c = P[T].mean(1); bc = qb[T].mean(1)
    kill = np.zeros(len(T), bool)
    if cull is not None: kill |= cull(c, bc)
    T = T[~kill]
    # texture layout: magnify the face
    U = np.stack([_warp(quv[:, 0], .90, .085, 2.1), _warp(quv[:, 1], .484, .105, 2.4)], 1)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); fc = np.abs(qb[e].mean(1)[:, 0]) < .3; fc &= (qb[e].mean(1)[:, 2] > 1.2)
    k = np.linalg.norm(P[e[fc, 0]] - P[e[fc, 1]], axis=1).sum() / np.linalg.norm(U[e[fc, 0]] - U[e[fc, 1]], axis=1).sum()
    U = (U - U.min(0)) * k
    used, inv = np.unique(T, return_inverse=True); T = inv.reshape(T.shape); P, Wq, n, U, qb = P[used], norm_w(Wq[used]), n[used], U[used], qb[used]
    shade = face_shade(skin, age, seed, brow, brow_w, brow_dark, lips, lipcol, stubble, beardcol, makeup, blush, buzz, freckles)
    # keep the features when decimating
    out = [Part('head', P, T, Wq, U, n=n, slot=SKINT, layer=SKIN, dens=dens, tris=tris, shade=shade, coords=dict(b=qb), attr_w=1.3, imp=None) if False else
           Part('head', P, T, Wq, U, n=n, slot=SKINT, layer=SKIN, dens=dens, tris=tris, shade=shade, coords=dict(b=qb), attr_w=1.4)]
    out += eyes(cx, iris, eye_tris, seed)
    out += lashes(cx)
    out.append(mouth_back(cx))
    return out


def face_shade(skin, age, seed, brow, brow_w, brow_dark, lips, lipcol, stubble, beardcol, makeup, blush, buzz, freckles):
    S, red, lipc = SKINS[skin]; S = np.array(S); lipc = np.array(lipc if lipcol is None else lipcol)
    def f(c):
        b = c['b']; x, y, z = b.T; ax = np.abs(x); front = ss(z, .7, 1.25)
        m1, m2, m3 = fbm(b * 3.1 + seed, 3, seed), fbm(b * 11 + seed, 3, seed + 3), noise3(b * 34, seed + 9)
        L = 1 + .055 * m1 + .05 * m2 + .035 * m3
        col = S * L[:, None]
        R = lambda cx_, cy, rx, ry, p=2: np.exp(-(np.abs((ax - cx_) / rx) ** p + np.abs((y - cy) / ry) ** p))
        # blood: cold cheeks, nose, ears, chin
        r = blush * (.9 * R(.43, 6.98, .20, .19) + .75 * R(0, 6.93, .15, .13) * front + .25 * R(0, 6.28, .16, .10)) + .5 * ss(ax, .74, .82) * (np.abs(y - 7.05) < .4) * (z < .9)
        r = r * (1 + .4 * m2) * red
        col = col * np.stack([1 + .16 * r, 1 - .30 * r, 1 - .28 * r], 1)
        # cooler, darker eye sockets; paler lower forehead
        ey = R(.31, 7.27, .19, .115, 2.4) * front; col *= (1 - (.16 + .16 * age) * ey)[:, None] * np.array([1, .97, .985]) ** ey[:, None]
        under = R(.30, 7.15, .13, .045) * front; col *= (1 - (.07 + .20 * age) * under)[:, None]
        h = np.zeros(len(b))
        # nostrils, mouth line, lid crease
        nos = np.exp(-(((ax - .088) / .040) ** 2 + ((y - 6.862) / .022) ** 2)) * front; col *= (1 - .80 * nos)[:, None]
        # lips
        up = 6.700 + .020 * np.exp(-((ax - .075) / .05) ** 2) - .012 * np.exp(-(ax / .03) ** 2) - .092 * ss(ax, .06, .275); lo = 6.500 + .100 * ss(ax, .07, .275)
        lm = ss(y, lo - .012, lo + .014) * (1 - ss(y, up - .013, up + .012)) * (1 - ss(ax, .235, .275)) * front
        tone = lipc * (1 + .10 * noise3(b * [70, 9, 9], 4) + .10 * m2)[:, None]
        k = (.62 + .38 * lips) * lm; col = col * (1 - k[:, None]) + tone * k[:, None]
        h += -.00035 * lm * np.abs(noise3(b * [60, 6, 6], 6))
        line = bump(y - 6.610 + .010 * ss(ax, .12, .26), .0075) * (1 - .6 * ss(ax, .14, .25)) * (1 - ss(ax, .235, .27)) * front; col *= (1 - .58 * line)[:, None]
        # eyeliner / lash roots along the lid rims
        ex = (ax - .305) / .142; rim_u = 7.283 + .052 * np.sqrt(np.clip(1 - ex ** 2, 0, 1)); rim_l = 7.272 - .036 * np.sqrt(np.clip(1 - ex ** 2, 0, 1))
        on = (np.abs(ex) < 1.05) * front
        lid = on * bump(y - rim_u - .010, .013); col *= (1 - (.50 + .38 * makeup) * lid)[:, None]
        lidl = on * bump(y - rim_l + .006, .010); col *= (1 - (.22 + .30 * makeup) * lidl)[:, None]
        if makeup: sh = R(.31, 7.355, .14, .030) * front; col *= (1 - .30 * makeup * sh)[:, None]
        crease = on * bump(y - rim_u - .050, .010); h += -.0004 * crease; col *= (1 - .15 * crease)[:, None]
        # brows: hair strokes
        bx = (ax - .115) / .41; by = 7.455 + .055 * np.sin(np.clip(bx, 0, 1) ** .85 * np.pi * .62) - .028 * ss(bx, .55, 1.1); bw = .029 * brow_w * (1 - .62 * ss(bx, .45, 1.05)) * ss(bx, -.03, .10) + 1e-4
        dens = np.exp(-np.abs((y - by) / bw) ** 3) * (bx > -.03) * (1 - ss(bx, .96, 1.06)) * front
        st = noise3(np.stack([ax * 26 + y * 34, y * 60 - ax * 22, z * 0], 1), 5 + seed); k = brow_dark * dens * np.clip(.98 + .42 * st, 0, 1)
        col = col * (1 - k[:, None]) + np.array(brow) * k[:, None]; h += .0004 * k
        # stubble / beard shadow
        if stubble:
            mo = ss(y, 6.70, 6.74) * (1 - ss(y, 6.80, 6.84)) * (1 - ss(ax, .22, .34)); jaw = (1 - ss(y, 6.62 + .55 * ss(ax, .30, .66), 6.74 + .62 * ss(ax, .30, .66)))
            d = np.maximum(mo, jaw * (1 - .6 * bump(y - 6.46, .05) * (ax < .13))) * (1 - lm) * ss(y, 5.75, 6.1); d *= (z > .45)
            k = np.clip(stubble * d * (.75 + .45 * noise3(b * 60, 11) + .25 * m2), 0, .97); col = col * (1 - k[:, None]) + np.array(beardcol) * k[:, None]; h += .0010 * stubble * d * noise3(b * 60, 11)
        if freckles: k = ss(noise3(b * 26, 21) - .25, 0, .5) * freckles * (R(.30, 7.02, .30, .20) + R(0, 7.02, .2, .15)); col *= 1 - .35 * k[:, None] * np.array([.6, 1, 1.2])
        # scalp shadow where hair grows
        if buzz is not None:
            bc, amt = buzz; d = scalp_mask(b); k = np.clip(amt * d * (.85 + .25 * noise3(b * 55, 13)), 0, .98); col = col * (1 - k[:, None]) + np.array(bc) * k[:, None]; h += .0008 * d * amt * noise3(b * 55, 13)
        # age: soft folds
        if age > .35:
            a = (age - .35) / .65
            nl = bump((ax - .215 - .30 * (6.86 - y)), .018) * ss(y, 6.52, 6.62) * (1 - ss(y, 6.84, 6.92)) * front
            fh = sum(bump(y - yy - .02 * np.sin(x * 9 + yy), .012) for yy in (7.66, 7.76, 7.87)) * (1 - ss(ax, .3, .5)) * front
            cf = sum(bump(y - (7.28 + s * (ax - .46)), .010) for s in (-.5, 0, .45)) * ss(ax, .46, .50) * (1 - ss(ax, .58, .66))
            h -= a * (.0016 * nl + .0008 * fh + .0009 * cf); col *= (1 - a * (.22 * nl + .10 * fh + .16 * cf))[:, None]
        h += .00012 * noise3(b * 40, 2) + .00010 * noise3(b * 80, 3)
        return dict(albedo=np.clip(col, .004, .95), height=h)
    return f


def scalp_mask(b):
    """1 where hair grows (base coordinates)"""
    x, y, z = b.T; ax = np.abs(x)
    line = 7.98 - .16 * ss(ax, .25, .5) - .55 * ss(ax, .50, .66)            # front hairline height
    fr = ss(y - line, -.05, .06); side = ss(.95 - z + .25 * (y - 7.3), -.06, .06) * ss(ax, .5, .62)
    back = ss(.35 - z, -.05, .15)
    m = np.maximum(np.maximum(fr * ((z > .55) | (y > 7.95)), side * (y > 7.0)), back)
    nape = ss(y, 6.62 + .1 * ss(ax, .2, .6), 6.78 + .1 * ss(ax, .2, .6)); ear = 1 - ss(ax, .775, .80) * (np.abs(y - 7.08) < .33) * (np.abs(z - .55) < .30)
    return np.clip(m, 0, 1) * nape * ear


def eyes(cx, iris, tris, seed=0):
    """eyeballs with a corneal bulge baked into the normals and a painted catch-light"""
    Gp = mh.base()[2]; out = []; v = cx.v; col = np.array(IRIS[iris])
    prev = None
    for s, rng, g in ((1, mh.EYE_L, 'helper-l-eye'), (-1, mh.EYE_R, 'helper-r-eye')):
        q = v[slice(*rng)]; lo, hi = q.min(0), q.max(0); r = (hi - lo)[2] / 2 * 1.0; c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] - r])
        # front cap only, looking slightly inwards to a far point
        R, C = 9, 16; a = np.linspace(0, 2 * np.pi, C, endpoint=False); al = np.radians(np.linspace(1, 78, R))
        d = np.stack([np.stack([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.full(C, np.cos(t))], 1) for t in al])
        P = c + d * r
        from wear import grid, bone_w
        rad = np.repeat(al[:, None], C, 1); rr = np.sin(al)[:, None] * .5
        U = np.stack([np.concatenate([d[..., 0], d[:, :1, 0]], 1) * .5 + .5, np.concatenate([d[..., 1], d[:, :1, 1]], 1) * .5 + .5], -1) * .026
        def sh(cc):
            p = (cc['uv'] / .026 - .5) * 2; rd = np.linalg.norm(p, axis=1); an = np.arctan2(p[:, 1], p[:, 0]); ir = .50
            f_ = .75 + .35 * noise3(np.stack([an * 7, rd * 3, 0 * rd], 1), 4) + .5 * bump(rd - .27, .10)
            w = np.array([.47, .44, .41]) * (1 - .30 * ss(rd, .45, .95))[:, None]; w = w * (1 - np.array([.0, .12, .12]) * ss(np.abs(p[:, :1]), .5, .95))
            i = col * f_[:, None] * (1 - .65 * ss(rd, ir - .10, ir))[:, None]; k = ss(rd, ir - .02, ir + .05)[:, None]; o = i * (1 - k) + w * k
            o = o * ss(rd, .17, .215)[:, None] + .004
            o *= (1 - .68 * ss(p[:, 1], .10, .58))[:, None]                                            # upper lid shadow
            hl = np.exp(-(((p[:, 0] + .13) / .085) ** 2 + ((p[:, 1] - .17) / .085) ** 2) ** 2); o = o * (1 - hl[:, None]) + .95 * hl[:, None]
            return dict(albedo=o)
        part = grid('eye' + 'LR'[s < 0], P, cu=True, W=bone_w(Head=1), uv=U, slot=0, layer=11, tris=tris, shade=sh, dens=6., share=prev, flip=True)
        if prev is None: prev = part
        out.append(part)
    return out


def mouth_back(cx):
    """dark backing so nothing shines through the lip line"""
    from wear import bone_w
    b = mh.base()[0]; f, _ = _face_cloud(); u = np.unique(f); q = b[u]; pick = lambda x: cx.v[u[np.argmin(np.linalg.norm(q - [x, 6.61, 1.45 if abs(x) < .1 else 1.40], axis=1))]]
    k = cx.k; L = [pick(x) - [0, 0, .006 * k] for x in (-.25, -.12, 0, .12, .25)]; v = np.array([p + [0, d * k, 0] for d in (-.006, .006) for p in L]); i = np.arange(4)
    F = np.concatenate([np.stack([i, i + 1, i + 6], 1), np.stack([i, i + 6, i + 5], 1)])
    return Part('mouth', v, F, bone_w(Head=1)(v), np.stack([np.tile(np.arange(5) * .002, 2), np.repeat([0, .004], 5)], 1), slot=0, layer=SMOOTH, tris=(8, 8, 0), dens=.5, shade=lambda c: dict(albedo=np.tile((.035, .010, .009), (len(c['p']), 1))))


def lashes(cx):
    """thin dark card along each upper lid"""
    from wear import grid, bone_w
    v = cx.v; Gp = mh.base()[2]; out = []
    P = []; b = mh.base()[0]
    f, _ = _face_cloud(); u = np.unique(f)
    for s in (1, -1):
        q = b[u]; ex = (q[:, 0] * s - .305) / .142
        m = (np.abs(ex) < .98) & (np.abs(q[:, 1] - (7.283 + .048 * np.sqrt(np.clip(1 - ex ** 2, 0, 1)))) < .016) & (q[:, 2] > 1.2)
        i = u[m]; o = np.argsort(b[i, 0] * s); i = i[o]
        # one vertex per x bin, the most forward
        bins = np.linspace(-.95, .95, 8); sel = []
        for a, c in zip(bins[:-1], bins[1:]):
            k = i[(ex[m][o] >= a) & (ex[m][o] < c)]
            if len(k): sel.append(v[k][np.argmax(v[k][:, 2])])
        if len(sel) < 4: return out
        L = np.array(sel); n = len(L); t = np.linspace(-1, 1, n)
        up = np.stack([s * .0022 * t, .0030 + 0 * t, .0062 - .001 * t ** 2], 1) * cx.k
        G_ = np.stack([L + [0, .0002, -.0006], L + up])
        out.append(grid('lash' + 'LR'[s < 0], G_, W=bone_w(Head=1), slot=0, layer=SMOOTH, tris=(2 * (n - 1), 0, 0), two=True, flip=s < 0, dens=.5, uv=np.zeros((2, n, 2)) + np.stack(np.meshgrid(np.linspace(0, .01, n), [0, .01]), -1),
                        shade=lambda c: dict(albedo=np.tile((.012, .009, .008), (len(c['p']), 1)))))
    return out


def hands(cx, skin='light', glove=None, slot=None, layer=None, fingerless=False, tris=(300, 74, 16), seed=0, grow=.0018, base=.86, mitten=False):
    """glove: None = bare, else linear colour or 'tint'. The right hand reuses the left hand's texels."""
    v, vt, Gp = mh.base(); q = Gp['body']; f, u = q[..., 0], q[..., 1]; W = mh.weights(); k = W[f].mean(1)
    hb = [BI[x + 'L'] for x in ('Hand', 'Fing', 'FingB', 'Thumb')]; fa = BI['ForeArmL']
    fr = cx.fr; c = cx.v[f].mean(1); t = np.full(len(f), 0.); m = (k[:, hb].sum(1) + k[:, fa]) > .5; t[m] = fr.arm(c[m])[1]
    m &= t > 1.80
    fL, uL = f[m], vt[u[m]]
    from scipy.spatial import cKDTree
    d, mir = cKDTree(v[:13380]).query(v[np.unique(fL)] * [-1, 1, 1]); M = np.zeros(len(v), int); M[np.unique(fL)] = mir
    out = []; prev = None; Sk = np.array(SKINS[skin][0]); red = SKINS[skin][1]
    kuv = .62
    for s in (1, -1):
        ff = fL if s > 0 else M[fL][:, ::-1]; uu = uL if s > 0 else uL[:, ::-1]
        # keep degenerate order (tri stored as d==c)
        f2, P, W2, b2, _ = geom.compact(ff, cx.v, W, v)
        n = geom.normals(P, f2)
        if glove is not None:
            P = P + n * grow; P = geom.smooth(P, f2, 2, .4)
            if mitten:
                hw = W2[:, [BI['Fing' + 'LR'[s < 0]], BI['FingB' + 'LR'[s < 0]]]].sum(1); P = geom.smooth(P, f2, 14, .6, mask=ss(hw, .3, .8)); P += geom.normals(P, f2) * (.004 * ss(hw, .3, .8))[:, None]
        sv, sf, suv, sW, sb, _ = bake.split_seams(P, f2, uu, W2, b2)
        nn = weld_normals(sv, sf)
        T = bake.quad_tris(sf)
        co = dict(b=sb * [s, 1, 1], tt=fr.arm(sv)[1])
        def sh(c_):
            b = c_['b']; tt = c_['tt']; m2 = fbm(b * 9, 3, 3); L = 1 + .06 * m2 + .03 * noise3(b * 40, 3)
            bare = Sk * L[:, None] * np.array([1 + .06 * red, 1 - .06 * red, 1 - .05 * red])
            if glove is None: a = bare
            else:
                g = (np.full(3, base) if isinstance(glove, str) else np.array(glove)) * L[:, None]; a = g
                if fingerless: k_ = ss(tt, 2.62, 2.66)[:, None]; a = g * (1 - k_) + bare * k_
            return dict(albedo=a, height=.0004 * m2)
        sl = slot if slot is not None else (SKINT if glove is None else (SKINT if False else 0))
        ly = layer if layer is not None else (SKIN if glove is None else KNIT)
        p = Part('hand' + 'LR'[s < 0], sv, T, norm_w(sW), suv * kuv, n=nn, slot=sl, layer=ly, tris=tris, shade=sh, coords=co, share=prev, dens=1.2, tile=1.)
        if prev is None: prev = p
        out.append(p)
    return out
