"""Trousers, tights, skirts, boots and shoes"""
import numpy as np
import geom, mh, bake, garment as G
from bake import Part
from mh import BI, NB
from geom import fbm, noise3
from wear import *
from wear import _neckish, _ring_quads


def legcoord(fr, p):
    """side, t (0 hip joint, 1 knee, 2 ankle, 2..3 along the foot), angle (0 = outer side), radius for leg surfaces"""
    side = np.where(p[:, 0] >= 0, 1., -1.); q = p.copy(); q[:, 0] *= side
    J = [fr.H[BI[n]] for n in ('UpLegL', 'LegL', 'FootL')]; tip = fr.T[BI['ToeL']] + [0, .0, .01]; a = J[2] + [0, -.045 * fr.k, .0]
    y = q[:, 1]
    cx_ = np.interp(y, [J[2][1], J[1][1], J[0][1]], [J[2][0], J[1][0], J[0][0]]); cz = np.interp(y, [J[2][1], J[1][1], J[0][1]], [J[2][2], J[1][2], J[0][2]])
    ang = np.arctan2(q[:, 2] - cz, q[:, 0] - cx_)
    t = np.interp(y, [J[2][1], J[1][1], J[0][1]], [2, 1, 0])
    return side, t, ang, np.hypot(q[:, 2] - cz, q[:, 0] - cx_), cx_, cz


def lower(cx, ytop, ybot=None, ease=.010, wrinkle=1.07, taper=0., steps=60, seed=0, slot=TROUSERS, layer=DENIM, tris=(900, 240, 64), shade=None, thick=.005, flare=0., name='trousers', stack=.0, dens=.8, kind='jeans', col=None, base=.84, hem_in=.02, tile=1., relax=8, sub=1):
    if kind in ('suit', 'chino'): wrinkle = 1 + (wrinkle - 1) * .5
    fr, k = cx.fr, cx.k; ybot = fr.ankle + .012 * k if ybot is None else ybot
    v, f, W = cx.sv, cx.sf, cx.sW
    v, f, W = G.cut(v, f, W, np.minimum(np.minimum(ytop - v[:, 1], v[:, 1] - ybot), np.where(G.arm_mask(W) > .3, -1, 9)))
    v, f, W = geom.subdivide(v, f, W)
    s, t, ang, r, ccx, ccz = legcoord(fr, v); n = geom.normals(v, f)
    e = ease * (.55 + .45 * ss(t, -.1, .4)) + flare * ss(t, .8, 2.0) + .012 * k * bump(t - 1.75, .35) * (kind != 'tights'); v = v + n * e[:, None]
    E = geom.edges(f); rim = np.unique(np.concatenate(geom.boundary_loops(f))); m = np.ones(len(v)); m[rim] = .2
    for _ in range(relax):
        v = geom.smooth(v, f, 1, .5, mask=m, e=E); d = cx.sdf(v); g = cx.sdf.grad(v); v += g * np.maximum(thick + .4 * e - d, 0)[:, None]
    for _ in range(sub): v, f, W = geom.subdivide(v, f, W)
    s, t, ang, r, _, _ = legcoord(fr, v)
    if steps:
        st = 1 + (wrinkle - 1) * (.10 + .80 * bump(t - 1.02, .20) + 1.15 * bump(t - 1.88, .20) + .45 * bump(t - .05, .15)) + stack * ss(t, 1.4, 2)
        pin = (v[:, 1] > v[:, 1].max() - .02).astype(float)
        v = geom.cloth(v, f, cx.sdf, thick=thick, stretch=st, steps=steps, pin=pin, target=v.copy(), tk=np.full(len(v), .012), seed=seed)
        v = geom.smooth(v, f, 1, .4)
    s, t, ang, r, _, _ = legcoord(fr, v)
    R = np.median(r); fs = v[f].mean(1)[:, 0] > 0
    a = np.arctan2(np.sin(ang), np.cos(ang)); c = a[f]; ref = np.arctan2(np.sin(c).mean(1), np.cos(c).mean(1))[:, None]; un = ref + (c - ref + np.pi) % (2 * np.pi) - np.pi
    uvc = np.zeros(f.shape + (2,)); uvc[..., 0] = un * R + np.where(fs, 0, 2 * np.pi * R + .05)[:, None]; uvc[..., 1] = v[f][..., 1] - ybot
    F, UV = bake.quad_tris(f, uvc); nn = geom.normals(v, f)
    v2, F2, uv2, W2, co, n2, src = bake.split_seams(v, F, UV, W, np.stack([t, ang, s], 1), nn)
    bk = np.ones(len(F2), bool)
    if hem_in:
        first = {}
        for i, j in enumerate(src.tolist()): first.setdefault(j, i)
        for lp in geom.boundary_loops(f):
            if v[lp, 1].mean() > ybot + .05: continue
            m0 = np.arange(len(lp)); m1 = (m0 + 1) % len(lp); b0 = len(v2); L = len(lp); nv = np.concatenate([v[lp], v[lp] - nn[lp] * .004 + [0, .001, 0], v[lp] - nn[lp] * .005 + [0, hem_in, 0]])
            ff = np.concatenate([np.concatenate([np.stack([i + m0, i + m1, i + L + m1], 1), np.stack([i + m0, i + L + m1, i + L + m0], 1)]) for i in (0, L)]) + b0
            x = np.cross(nv[ff[-1, 1] - b0] - nv[ff[-1, 0] - b0], nv[ff[-1, 2] - b0] - nv[ff[-1, 0] - b0]) @ nn[lp[-1]]
            if x > 0: ff = ff[:, ::-1]
            fi = [first[i] for i in lp.tolist()]
            v2 = np.concatenate([v2, nv]); F2 = np.concatenate([F2, ff]); uv2 = np.concatenate([uv2] + [uv2[fi]] * 3); W2 = np.concatenate([W2] + [W[lp]] * 3); co = np.concatenate([co] + [co[fi]] * 3)
            n2 = np.concatenate([n2, nn[lp] * .6 - [0, .6, 0], -nn[lp], -nn[lp]]); bk = np.r_[bk, np.zeros(len(ff), bool)]
    colr = None if col is None else np.array(col)
    def sh0(c):
        p, t, an = c['p'], c['t'], c['ang']; b = fbm(p * 13, 3, seed); fi = fbm(p * 55, 3, seed + 2); L = base * (1 + .05 * b + .04 * fi); h = .0007 * b + .0004 * fi
        g = lambda d, w=.0028, dp=.0014: -dp * bump(d, w)
        if kind == 'jeans':
            h += g(np.sin(an) * .07) * (np.cos(an) > 0) * 1.4; L *= 1 - .22 * bump(np.sin(an) * .07, .003) * (np.cos(an) > 0)
            fade = bump(an - 1.45, .55) * (bump(t - .55, .40) + .6 * bump(t - 1.0, .16)); L *= 1 + .30 * fade * (1 + .5 * b)
            wh = noise3(np.stack([an * 1.2, t * 34, 0 * t + 3], 1), 4) * bump(t - 1.02, .16) + noise3(np.stack([an * 1.2, t * 30, 0 * t + 8], 1), 7) * bump(t - .1, .13); L *= 1 + .10 * wh; h += .0006 * wh
            L *= 1 - .18 * ss(t, 1.88, 2.0)
        elif kind == 'suit':
            h += .0016 * (bump(np.sin(an - 1.5) * .06, .003) * (np.sin(an) > .5))
        elif kind == 'cord':
            h += .0010 * np.sin(an * R / .0045); L *= 1 + .08 * np.sin(an * R / .0045)
        L *= 1 - .15 * ss(p[:, 1], fr.ankle + .10, fr.ankle)
        a = L if colr is None else colr * L[:, None]
        return dict(albedo=a, height=h if kind != 'tights' else h * .1)
    return Part(name, v2, F2, norm_w(W2), uv2, n=n2, slot=slot, layer=layer, dens=dens, tris=tris, shade=shade or sh0, coords=dict(t=co[:, 0], ang=co[:, 1], side=co[:, 2]), bake=bk, tile=tile, fuzz=.2)


def skirt(cx, ytop, hem, flare=.16, pleats=0, amp=.012, slot=TROUSERS, layer=TWEED, shade=None, tris=(560, 150, 40), base=.86, seed=0, ease=.012, under=None, coat_hem=None):
    fr, k = cx.fr, cx.k; C = 144 if pleats else 96; th = np.linspace(-np.pi, np.pi, C, endpoint=False); R = 22
    big = G._hull_radius(cx.sv, fr, fr.hip[1] - .10 * k, fr.hip[1] + .06 * k, th) + ease; top = G._hull_radius(cx.sv, fr, ytop - .03, ytop + .03, th) + ease
    rg = np.random.default_rng(seed); fl = sum(rg.uniform(.4, 1) * np.cos(n * th + rg.uniform(0, 6)) for n in (5, 6, 8, 9)); fl /= np.abs(fl).max(); rows = []
    for y in np.linspace(ytop, hem, R):
        q = ss(ytop - y, 0, ytop - fr.hip[1] + .02); r = top * (1 - q) + big * q + max(0, fr.hip[1] + .03 - y) * flare; d = np.clip((ytop - y) / (ytop - hem), 0, 1)
        if pleats: s = (th / (2 * np.pi) * pleats) % 1; r = r + (np.where(s < .8, s / .8, (1 - s) / .2) - .5) * (.012 + .010 * d) * k
        r = r + amp * k * fl * d ** 1.2
        if under is not None and y > coat_hem - .03 * k:
            p, _, _ = under.around(th, np.full(C, max(y, coat_hem + .012 * k))); lim = np.hypot(p[:, 0], p[:, 2] - fr.cz(p[:, 1])); r = np.minimum(r, lim - (.016 + .010 * d) * k)
        rows.append(np.stack([np.sin(th) * r, np.full(C, y), np.cos(th) * r + fr.cz(np.full(C, y))], 1))
    e = rows[-1]; ax = np.stack([0 * th, e[:, 1], fr.cz(e[:, 1])], 1); d = e - ax; rows += [e - d * .03, e - d * .05 + [0, .05, 0]]
    P = np.stack(rows)[::-1]
    W = G.skirt_weights(fr, P.reshape(-1, 3), 1.).reshape(P.shape[:2] + (NB,))
    def sh0(c): b = fbm(c['p'] * 18, 3, seed); return dict(albedo=base * (1 + .06 * b), height=.0009 * b)
    p = grid('skirt', P, cu=True, W=W, slot=slot, layer=layer, tris=tris, shade=shade or sh0, flip=False, fuzz=.4)
    return p


def boots(cx, top, ease=.010, shaft=.012, toe=.010, col=(.018, .014, .012), solecol=(.012, .010, .010), layer=LEATHER, tris=(620, 170, 44), wrinkle=1.05, seed=0, lace=False, cuff=None, slot=0, welt=True, sneaker=False, shade=None):
    """uppers from the foot surface, sole from its outline. The right boot reuses the left boot's texels."""
    fr, k = cx.fr, cx.k; v, f, W = cx.sv, cx.sf, cx.sW
    v, f, W = G.cut(v, f, W, np.minimum(top - v[:, 1], np.where(v[:, 0] > 0, 9, -1)))
    v, f, W = geom.subdivide(v, f, W); n = geom.normals(v, f)
    ank = fr.H[BI['FootL']]; ft = ss(ank[1] + .01 - v[:, 1], -.03, .02)
    e = ease * k * ft + shaft * k * (1 - ft) ; v = v + n * e[:, None]
    zt = v[:, 2].max(); fw = ss(v[:, 2], ank[2] + .06 * k, zt); v[:, 2] += toe * k * fw; v[:, 1] += .010 * k * fw * ft * (v[:, 1] > .03 + cx.A['lift'])
    rim = np.unique(np.concatenate(geom.boundary_loops(f))); m = np.ones(len(v)); m[rim] = .2
    E = geom.edges(f)
    for _ in range(14):
        v = geom.smooth(v, f, 1, .55, mask=m, e=E); d = cx.sdf(v); g = cx.sdf.grad(v); v += g * np.maximum(.55 * e - d, 0)[:, None]
    v, f, W = geom.subdivide(v, f, W)
    y0 = cx.A['lift'] + .004 * k; v[:, 1] = np.where(v[:, 1] < y0 + .012, y0 + (v[:, 1] - y0) * .25, v[:, 1])
    if wrinkle > 1 and top > ank[1] + .08:
        t = (v[:, 1] - ank[1]) / (.2 * k); st = 1 + (wrinkle - 1) * bump(t - .25, .5)
        tk = np.where(v[:, 1] < ank[1] - .01, .6, .03); pin = (v[:, 1] < .03 + cx.A['lift']).astype(float)
        v = geom.cloth(v, f, cx.sdf, thick=.004, stretch=st, steps=30, pin=pin, target=v.copy(), tk=tk, seed=seed)
    nn = geom.normals(v, f)
    # bent cylinder: down the shaft, then forward along the foot
    J = ank + [0, -.02 * k, 0]; q = v - J; dz = np.maximum(q[:, 2] - .03 * k, 0); foot = ss(q[:, 2] - .3 * q[:, 1], .02 * k, .08 * k)
    vv = np.where(q[:, 1] > 0, q[:, 1], .5 * q[:, 1]) * (1 - foot) - foot * (dz + .02)
    axx = np.interp(v[:, 1], [0, ank[1], fr.knee], [ank[0], ank[0], fr.H[BI['LegL']][0]]); an_s = np.arctan2(v[:, 0] - axx, q[:, 2]); an_f = np.arctan2(v[:, 0] - axx - .02 * foot, v[:, 1] - .025 * k)
    # interpolate angle fields: 0 = front of the shaft / top of the foot
    an = np.arctan2(np.sin(an_s) * (1 - foot) + np.sin(an_f) * foot, np.cos(an_s) * (1 - foot) + np.cos(an_f) * foot)
    c = an[f]; ref = np.arctan2(np.sin(c).mean(1), np.cos(c).mean(1))[:, None]; un = ref + (c - ref + np.pi) % (2 * np.pi) - np.pi
    uvc = np.stack([un * .050 * k, vv[f]], -1); F, UV = bake.quad_tris(f, uvc)
    v2, F2, uv2, W2, co, n2, src = bake.split_seams(v, F, UV, W, np.stack([an, vv, foot], 1), nn)
    low = v2[F2].max(1)[:, 1] < cx.A['lift'] + .008 * k; F2 = F2[~low]                      # hidden under the sole
    bk = np.ones(len(F2), bool)
    for lp in geom.boundary_loops(f):                                        # shaft thickness
        first = {}
        for i, j in enumerate(src.tolist()): first.setdefault(j, i)
        m0 = np.arange(len(lp)); m1 = (m0 + 1) % len(lp); b0 = len(v2); L = len(lp); ax = v[lp].mean(0); inw = (v[lp] - ax) * [1, 0, 1]; inw /= np.linalg.norm(inw, axis=1, keepdims=True)
        nv = np.concatenate([v[lp], v[lp] - inw * .006 + [0, .001, 0], v[lp] - inw * .009 - [0, .03, 0]]); ff = np.concatenate([np.concatenate([np.stack([i + m0, i + m1, i + L + m1], 1), np.stack([i + m0, i + L + m1, i + L + m0], 1)]) for i in (0, L)]) + b0
        a = np.cross(nv[ff[-1, 1] - b0] - nv[ff[-1, 0] - b0], nv[ff[-1, 2] - b0] - nv[ff[-1, 0] - b0]) @ inw[-1]
        if a > 0: ff = ff[:, ::-1]
        fi = [first[i] for i in lp.tolist()]; v2 = np.concatenate([v2, nv]); F2 = np.concatenate([F2, ff]); uv2 = np.concatenate([uv2] + [uv2[fi]] * 3); W2 = np.concatenate([W2] + [W[lp]] * 3); co = np.concatenate([co] + [co[fi]] * 3)
        n2 = np.concatenate([n2, inw * .5 + [0, .8, 0], -inw, -inw]); bk = np.r_[bk, np.zeros(len(ff), bool)]
    col, solecol = np.array(col), np.array(solecol)
    def sh(c):
        p = c['p']; b = fbm(p * 26, 3, seed); fi = fbm(p * 90, 2, seed + 1); an, w, ft_ = c['an'], c['w'], c['ft']; L = 1 + .14 * b + .08 * fi; h = .0006 * b + .0002 * fi
        cr = noise3(np.stack([an * 1.5, w * 110, 0 * w], 1), 5) * bump(w + .055 * k, .035) + .8 * noise3(np.stack([an * 1.2, w * 80, 0 * w + 4], 1), 6) * bump(w - .03, .04); h += .0011 * cr; L *= 1 + .12 * cr
        L *= 1 - .25 * ss(p[:, 1], .07, .03)
        h += -.0011 * bump(np.sin(an) * .05, .002) * (np.cos(an) < 0); h += -.0010 * bump(w + .062 * k + .02 * np.abs(np.sin(an)), .0022) * ft_
        a = col * L[:, None] if slot == 0 else np.full(3, .84) * L[:, None]
        if lace:
            on = (np.abs(an) < .42) * (w > -.085 * k) * (w < .055 * k if not sneaker else w < .02 * k); s = np.abs(((w / .016 + np.abs(an) * .8) % 1) - .5) * 2; k_ = on * ss(s, .62, .80) ; lc = np.array((.45, .42, .38) if sneaker else (.05, .035, .02)); a = a * (1 - k_[:, None]) + lc * k_[:, None]; h += .0016 * k_ - .0012 * on * bump(np.abs(an) - .42, .05)
        return dict(albedo=a, height=h)
    out = []; mir = lambda P_: P_ * [-1, 1, 1]
    WR = lambda W_: _mirror_w(W_)
    kw = dict(slot=slot, layer=layer, dens=.8, tris=(int(tris[0] * .36), int(tris[1] * .36), 26), attr_w=1.)
    a = Part('bootL', v2, F2, norm_w(W2), uv2, n=n2, shade=shade or sh, coords=dict(an=co[:, 0], w=co[:, 1], ft=co[:, 2]), bake=bk, **kw)
    out += [a, Part('bootR', mir(v2), F2[:, ::-1], WR(norm_w(W2)), uv2, n=mir(n2), bake=bk, share=a, **kw)]
    # sole
    p = v[(v[:, 1] < cx.A['lift'] + .035 * k)][:, [0, 2]]; from_ = p.mean(0); C = 26; th = np.linspace(-np.pi, np.pi, C, endpoint=False)
    zc = np.linspace(p[:, 1].min(), p[:, 1].max(), 14); w0 = np.array([[p[np.abs(p[:, 1] - z) < .012][:, 0].min(), p[np.abs(p[:, 1] - z) < .012][:, 0].max()] for z in zc])
    ring = np.concatenate([np.stack([w0[:, 1], zc], 1), np.stack([w0[::-1, 0], zc[::-1]], 1)]); ring = _resample(ring, C); cc = ring.mean(0); nr = ring - cc; nr /= np.linalg.norm(nr, axis=1, keepdims=True); ring = ring + nr * (.004 if welt else .002) * k
    z = ring[:, 1]; z0, z1 = z.min(), z.max(); u = (z - z0) / (z1 - z0); hl = 1 - ss(u, .26, .33)
    bot = 0 * u + .007 * ss(u, .82, 1) * k + .010 * k * bump(u - .40, .07)
    mk = lambda R_, y: np.stack([R_[:, 0], np.broadcast_to(y, len(R_)), R_[:, 1]], 1); tk = cx.A['lift'] + (.009 * k if not sneaker else .014 * k)
    rows = [mk(ring - nr * .004, tk), mk(ring, tk - .003), mk(ring, bot + .002), mk(ring - nr * .003, bot)]
    P = np.stack(rows); W3 = geom.transfer(cx.sv, cx.sf, cx.sW, P.reshape(-1, 3) + [0, .03, 0]).reshape(4, C, NB)
    ssh = lambda c: dict(albedo=solecol * (1 + .2 * fbm(c['p'] * 40, 2, 3))[:, None], height=.0008 * np.sin(c['p'][:, 1] * 900) * (not sneaker))
    sl = grid('soleL', P, cu=True, W=W3, slot=0, layer=SMOOTH, tris=(int(tris[0] * .14), int(tris[1] * .17), 0), shade=ssh, flip=False, dens=.6)
    out += [sl, Part('soleR', mir(sl.v), sl.f[:, ::-1], WR(sl.W), sl.uv, n=mir(sl.n), slot=0, layer=SMOOTH, tris=sl.tris, share=sl, dens=.6)]
    return out


def _mirror_w(W):
    I = [BI[n[:-1] + ('R' if n[-1] == 'L' else 'L')] if n[:-1] + ('R' if n[-1] == 'L' else 'L') in BI and n not in ('Spine',) else BI[n] for n in mh.BNAME]
    return W[:, I]


def _resample(r, n):
    q = np.concatenate([r, r[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s = np.linspace(0, d[-1], n, endpoint=False)
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(np.stack([np.interp(s, d, q[:, i]) for i in (0, 1)], 1), .7, axis=0, mode='wrap')
