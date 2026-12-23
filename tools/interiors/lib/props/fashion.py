"""Hats, bags, gloves, shoes, boots, busts, umbrellas, hangers, rails."""
from ..core import *
from .. import mats as M
from .. import sdf
from .soft import bow, fur_on

_cache = {}


def hat(kind='fedora', mat=None, band=None, r=.09):
    """r = head radius. Origin: centre of the head opening."""
    mat = mat or M.wool('#6b4a2c')
    band = band or M.satin('#15100c')
    obs = []
    if kind in ('fedora', 'wide', 'trilby'):
        bw = {'fedora': .072, 'wide': .125, 'trilby': .045}[kind]
        H = .125
        nu, nv = 96, 50

        def crown(U, V):
            a = U * TAU
            t = V
            rr = r * np.interp(t, [0, .1, .55, .78, .92, 1], [1.02, 1.0, .93, .84, .55, 0])
            z = H * np.interp(t, [0, .1, .55, .78, .92, 1], [0, .1, .62, .97, 1.06, 1.02])
            x = rr * np.sin(a) * .92
            y = -rr * np.cos(a) * 1.10
            top = np.clip((t - .5) / .4, 0, 1)
            z = z - .032 * np.exp(-(x / (.030)) ** 2) * top * (1 - .25 * np.abs(y) / r)
            pinch = np.exp(-((np.abs(a - pi) - pi + .62) / .28) ** 2) * np.clip((t - .3) / .4, 0, 1)
            x = x * (1 - .20 * pinch)
            y = y * (1 - .10 * pinch)
            return x, y, z
        obs.append(sheet(crown, nu, nv, mat, wrap_u=True, thick=.003))

        def brim(U, V):
            a = U * TAU
            rr = r * 1.0 + V * bw
            x = rr * np.sin(a) * (.92 + .05 * V)
            y = -rr * np.cos(a) * (1.10 - .06 * V)
            side = np.abs(np.sin(a)) ** 2.5
            z = V ** 1.7 * (.030 * side * (1 if kind != 'wide' else .2) - .020 * np.clip(np.cos(a), 0, 1) ** 2 * (1 if kind != 'wide' else 1.2)) + .003 * np.sin(a * 3 + 1) * V
            return x, y, z
        o = sheet(brim, nu, 14, mat, wrap_u=True, thick=.0035)
        obs.append(o)

        def bnd(U, V):
            a = U * TAU
            rr = r * (1.025 - .02 * V)
            return rr * np.sin(a) * .925, -rr * np.cos(a) * 1.105, .004 + V * .030
        obs.append(sheet(bnd, 72, 4, band, wrap_u=True, thick=.002))
        b = bow(.030, band, None, 2, 1)
        b.location = (r * .97, -.01, .020)
        b.rotation_euler = (0, 0, pi / 2)
        obs.append(b)
    elif kind == 'cloche':
        p = spline([(r * 1.42, -.030), (r * 1.22, -.012), (r * 1.06, .015), (r * 1.03, .05), (r * .97, .095), (r * .70, .132), (r * .3, .145), (0, .147)], 40)
        obs.append(lathe(p, mat, 72, angle=180, fn=lambda V, th, q: V * np.array([.94, 1.08, 1]) + np.stack([0 * V[..., 0], 0 * V[..., 0], .012 * np.cos(th)[None] * (q[:, 1] < .02)[:, None]], -1)))
        obs.append(lathe([(r * 1.065, .012), (r * 1.075, .014), (r * 1.055, .040), (r * 1.045, .042)], band, 72, fn=lambda V, th, q: V * np.array([.94, 1.08, 1])))
        b = bow(.045, band, .5, 4, 2)
        b.location = (r * .80, -r * .65, .028)
        b.rotation_euler = (0, 0, .85)
        obs.append(b)
    elif kind == 'beret':
        def fn(U, V):
            a = U * TAU
            rr = r * np.interp(V, [0, .06, .35, .55, .8, 1], [1.0, 1.02, 1.42, 1.38, .8, 0])
            z = r * np.interp(V, [0, .06, .35, .55, .8, 1], [0, .20, .42, .72, .92, .95])
            x = rr * np.sin(a) + r * .18 * V
            z = z - r * .30 * np.clip(np.sin(a), 0, 1) * np.sin(np.clip(V * 1.4, 0, 1) * pi) + .003 * noise1(a * 4 + V * 5, 3)
            return x, -rr * np.cos(a) * 1.04, z
        obs.append(sheet(fn, 72, 40, mat, wrap_u=True, thick=.003))
        obs.append(tube([(r * .18, 0, r * .92), (r * .2, 0, r * 1.05)], .003, mat))
    elif kind == 'beanie':
        p = spline([(r * 1.07, -.005), (r * 1.10, .008), (r * 1.10, .045), (r * 1.06, .052), (r * 1.04, .055), (r * 1.0, .09), (r * .74, .135), (r * .3, .155), (0, .158)], 44)
        obs.append(lathe(p, mat, 72, angle=180))
        s = ball(.034, mat, (0, 0, .178), 20)
        obs += [s, fur_on(s, 6000, .022, band, 3, .0011, .1, .6)]
    elif kind == 'top':
        obs.append(lathe([(r * 1.55, .012), (r * 1.52, .004), (r * 1.2, 0), (r * 1.0, .004), (r * .98, .06), (r * 1.0, .12), (r * 1.04, .160), (r * 1.02, .163), (0, .164)], mat, 72,
                         fn=lambda V, th, q: V * np.array([.93, 1.08, 1]) + np.stack([0 * V[..., 0], 0 * V[..., 0], .014 * np.abs(np.sin(th))[None] ** 2 * (q[:, 0] > r * 1.3)[:, None]], -1)))
        obs.append(lathe([(r * 1.0, .006), (r * 1.015, .008), (r * 1.0, .040), (r * .985, .042)], band, 72, fn=lambda V, th, q: V * np.array([.93, 1.08, 1])))
    return group(obs, 'hat')


def hat_stand(h=.4, mat=None, r=.075):
    mat = mat or M.metal('brass', .22)
    dome = lathe([(r * .9, 0), (r * .95, .01), (r * .9, .05), (r * .55, .085), (0, .095)], M.linen('#d8cbb4'), 40)
    dome.location = (0, 0, h - .06)
    return group([lathe([(0, 0), (.07, 0), (.072, .006), (.05, .014), (.012, .022), (.007, .05), (.007, h - .06), (0, h - .06)], mat, 40), dome], 'hatstand')


def handbag(w=.28, h=.20, d=.11, mat=None, hw=None, kind='top', seed=0):
    """Structured bag. kind: top (single top handle, flap), tote, chain, bucket."""
    mat = mat or M.leather('#5c1016')
    hw = hw or M.metal('gold', .15)
    obs = []
    if kind == 'bucket':
        def fn(U, V):
            a = U * TAU
            r = w * .42 * (1 + .06 * V) * (1 - .22 * np.clip((V - .8) / .2, 0, 1))
            f = .012 * np.cos(a * 9) * np.clip((V - .7) / .3, 0, 1)
            return (r + f) * np.cos(a), (r + f) * np.sin(a) * .85, V * h
        obs.append(sheet(fn, 72, 30, mat, wrap_u=True, thick=.004))
        obs.append(cyl(w * .42, .006, mat, .002, loc=(0, 0, 0)))
        t = np.linspace(0, TAU, 60, endpoint=False)
        obs.append(tube(np.stack([w * .39 * np.cos(t), w * .335 * np.sin(t), h * .86 + 0 * t], 1), .004, hw, cyclic=True))
        obs.append(tube(spline([(-w * .4, 0, h * .9), (-w * .3, 0, h * 1.6), (0, 0, h * 1.95), (w * .3, 0, h * 1.6), (w * .4, 0, h * .9)], 40), .006, mat))
        return group(obs, 'bag')
    body = box(w, d, h, mat, .018 if kind != 'tote' else .008, 4, taper=.90 if kind == 'top' else (1.12 if kind == 'tote' else 1.0))
    obs.append(body)
    st = M.paper('#c9b48a', .6)
    if kind in ('top', 'chain'):
        def flap(U, V):
            u = (U - .5) * 2
            ww = w * (.905 if kind == 'top' else .99)
            L = h * .60
            s = V * (d * .5 + L * (1 - .16 * u ** 4))
            y = np.where(s < d * .5, -s, -d * .5 - .006 - (0 if kind != 'top' else 1) * (s - d * .5) * .055)
            z = np.where(s < d * .5, h + .003 - .010 * (s / (d * .5)) ** 6, h - .006 - (s - d * .5))
            return u * ww / 2, y, z
        obs.append(sheet(flap, 30, 40, mat, thick=.005))
        obs.append(box(.040, .010, .030, hw, .004, 3, loc=(0, -d * .5 - .020, h * .42)))
        obs.append(ball(.006, hw, (0, -d * .5 - .030, h * .42 + .015), 16))
    if kind == 'top':
        P = spline([(-w * .22, -.0, h), (-w * .20, 0, h + .07), (0, 0, h + .115), (w * .20, 0, h + .07), (w * .22, 0, h)], 40)
        obs.append(tube(P, .0085, mat, seg=10))
        for s in (-1, 1):
            t = np.linspace(0, TAU, 20, endpoint=False)
            obs.append(tube(np.stack([s * w * .22 + .013 * np.cos(t), 0 * t, h + .010 + .013 * np.sin(t)], 1), .003, hw, cyclic=True))
    if kind == 'tote':
        for y in (-d * .56, d * .56):
            P = spline([(-w * .20, y, h * .72), (-w * .19, y, h * 1.15), (0, y * .7, h * 1.52), (w * .19, y, h * 1.15), (w * .20, y, h * .72)], 40)
            obs.append(tube(P, .007, mat, seg=8))
    if kind == 'chain':
        P = spline([(-w * .46, 0, h * .95), (-w * .30, -.03, h * 1.7), (.02, -.05, h * 2.0), (w * .30, -.03, h * 1.7), (w * .46, 0, h * .95)], 60)
        t = np.linspace(0, TAU, 12, endpoint=False)
        paths = []
        for i, p in enumerate(P):
            T = P[min(i + 1, 59)] - P[max(i - 1, 0)]
            T /= np.linalg.norm(T)
            n = np.cross(T, [0, 1, 0]) if i % 2 else np.array([0, 1.0, 0])
            n /= np.linalg.norm(n)
            paths.append(p + .0085 * np.cos(t)[:, None] * T + .0050 * np.sin(t)[:, None] * n)
        obs.append(tubes(paths, .0016, hw, cyclic=True))
    for s in (-1, 1):
        obs.append(ball(.004, hw, (s * w * .4, -d * .4, .001), 10))
    return group(obs, 'bag')


def glove(mat=None, size=1.0, seed=0, trim=None, spread=.35):
    """Leather glove standing upright (fingers up), palm away from the viewer. ~26 cm tall."""
    k = ('glove', round(spread, 2))
    if k not in _cache:
        P = []
        c = sdf.cone
        P.append(sdf.ell((0, 0, .115), (.043, .017, .050)))
        P.append(c((0, 0, 0), (0, 0, .085), .034, .034))
        for i, (x, l, r) in enumerate(((-.030, .070, .0092), (-.010, .080, .0098), (.010, .076, .0096), (.029, .060, .0086))):
            a = spread * (x / .03) * .30
            b = np.array([x, 0, .150])
            m = b + np.array([math.sin(a) * l * .5, -.004, math.cos(a) * l * .5])
            e = b + np.array([math.sin(a) * l, .004, math.cos(a) * l])
            P += [(c(b, m, r * 1.1, r), .008), (c(m, e, r, r * .82), .008)]
        P += [(c((-.034, -.004, .085), (-.062, -.010, .118), .013, .0115), .016), (c((-.062, -.010, .118), (-.072, -.012, .150), .0115, .0095), .010)]
        o = sdf.build(P, .018, .0032, None, 'glove', disp=lambda G: .0010 * np.sin(G[..., 2] * 210 + np.sin(G[..., 0] * 90)) * np.exp(-((G[..., 2] - .055) / .03) ** 2))
        hide(o)
        _cache[k] = o
    o = _cache[k].copy()
    o.data = o.data.copy()
    link(o)
    o.hide_render = False
    o.data.materials.append(mat or M.leather('#3a1c10', .3))
    obs = [o]
    if trim:
        t = lathe([(.030, 0), (.041, .002), (.044, .018), (.040, .034), (.034, .036)], trim, 30, squash=.95)
        obs += [t, fur_on(t, 5000, .012, trim, seed)]
    g = group(obs, 'glove')
    return place(g, scale=size)


def pump(mat=None, sole=None, heel=.09, size=1.0, inner=None):
    """Single court shoe, toe toward -y, origin under the ball of the foot."""
    k = ('pump', heel)
    mat = mat or M.lacquer('#8e0f18', .06)
    inner = inner or M.leather('#d8bfa0', .5)
    n, m = 90, 36
    # last: spine from toe to heel, widths and heights
    t = np.linspace(0, 1, n)
    y = -.095 + .235 * t
    z = heel * (1 / (1 + np.exp(-(t - .60) * 11)) - 1 / (1 + math.exp(6.6)))
    w = np.interp(t, [0, .03, .10, .24, .36, .55, .80, .93, 1], [.002, .010, .021, .036, .038, .029, .026, .022, .003])
    hh = np.interp(t, [0, .04, .18, .34, .50, .75, 1], [.010, .017, .026, .020, .026, .046, .052])
    xoff = .006 * np.sin(np.clip(t * 1.5, 0, 1) * pi)
    U = np.linspace(0, 1, m)
    a = -pi / 2 + U * TAU
    up = np.sin(a)
    ca = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .75
    V = np.zeros((n, m, 3))
    for i in range(n):
        V[i, :, 0] = xoff[i] + w[i] * ca * (1 - .12 * np.clip(up, 0, 1))
        V[i, :, 1] = y[i]
        V[i, :, 2] = z[i] + .003 + np.where(up > 0, hh[i] * np.maximum(up, 0) ** .8, .002 * up)
    F = []
    topl = np.interp(t, [0, .20, .24, .9, .96, 1], [1.2, 1.2, .55, .60, 1.2, 1.2])
    for i in range(n - 1):
        for j in range(m):
            jj = (j + 1) % m
            if min(up[j], up[jj]) > topl[i]:
                continue
            F.append((i * m + j, i * m + jj, (i + 1) * m + jj, (i + 1) * m + j))
    o = mesh('pump', V.reshape(-1, 3), F, [mat, inner], 60)
    s = o.modifiers.new('s', 'SOLIDIFY')
    s.thickness = .0022
    s.offset = -1
    s.material_offset = 1
    hy = y[int(n * .91)]
    hz = z[int(n * .91)]
    H = sheet(lambda U, W: (np.cos(U * TAU) * np.interp(W, [0, .55, .85, 1], [.0045, .0055, .011, .019]),
                            hy + .006 - .006 * W + np.sin(U * TAU) * np.interp(W, [0, .55, .85, 1], [.0045, .006, .013, .022]), W * (hz + .002)), 24, 24, mat, wrap_u=True)
    sl = sole or M.leather('#7d1010', .3)
    So = sheet(lambda U, W: (np.interp(W, t, xoff) + (U - .5) * 2 * np.interp(W, t, w) * .92, np.interp(W, t, y), np.interp(W, t, z) - .0005), 8, 60, sl, thick=.003)
    return place(group([o, H, So], 'pump'), scale=size)


def boot(mat=None, h=.40, heel=.05, size=1.0, sole=None, shaft_w=1.0, trim=None):
    """Tall boot by lofting along an ankle-bent spine."""
    mat = mat or M.leather('#2b1509', .3)
    P = spline([(0, -.150, .030), (0, -.110, .040), (0, -.055, .056 + heel * .3), (0, .000, .092 + heel * .7), (0, .030, .150 + heel), (0, .034, .24 + heel), (0, .030, h + heel)], 80)
    t = np.linspace(0, 1, 80)
    rx = np.interp(t, [0, .05, .14, .30, .42, .55, .75, 1], [.012, .034, .046, .040, .038, .044, .056, .062]) * np.where(t > .4, shaft_w, 1)
    ry = np.interp(t, [0, .05, .14, .30, .42, .55, .75, 1], [.010, .024, .034, .042, .044, .050, .060, .064]) * np.where(t > .4, shaft_w, 1)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    A = np.array([1.0, 0, 0])
    B = np.cross(T, A)
    a = np.linspace(0, TAU, 40, endpoint=False)
    wr = .0035 * noise1(t[:, None] * 26 + 1.2 * np.sin(a)[None], 4, 2) * np.exp(-((t[:, None] - .42) / .10) ** 2)
    V = P[:, None] + A * ((rx[:, None] + wr) * np.cos(a))[..., None] + B[:, None] * ((ry[:, None] + wr) * np.sin(a))[..., None]
    V[..., 2] = np.maximum(V[..., 2], np.interp(V[..., 1], [-.16, -.06, .02, .08], [.014, .014, heel, heel + .004]))
    o = mesh('boot', V.reshape(-1, 3), grid_faces(40, 80, wrap_u=True), mat, 180)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = .004
    sl = sole or M.leather('#0c0806', .4)
    yy = np.linspace(0, 1, 50)
    wd = np.interp(yy, [0, .06, .25, .45, .7, .93, 1], [.008, .030, .046, .036, .034, .032, .010])
    zz = np.interp(yy, [0, .45, .68, 1], [.006, .008, heel, heel + .002])
    ys = -.166 + yy * .246
    so = sheet(lambda U, W: ((U - .5) * 2 * np.interp(W, yy, wd), np.interp(W, yy, ys), np.interp(W, yy, zz)), 8, 50, sl, thick=.010)
    he = box(.058, .062, heel, sl, .006, loc=(0, .048, 0), taper=1.08)
    obs = [o, so, he]
    if trim:
        r = place(lathe([(.058, -.02), (.070, -.015), (.074, .01), (.066, .03), (.056, .03)], trim, 30), (0, .030, h + heel - .01))
        obs += [r, fur_on(r, 6000, .016, trim)]
    return place(group(obs, 'boot'), scale=size)


def brogue(mat=None, sole=None, size=1.0):
    """Lace-up shoe."""
    mat = mat or M.leather('#6b3113', .22)
    n, m = 100, 44
    t = np.linspace(0, 1, n)
    y = -.135 + .285 * t
    w = np.interp(t, [0, .025, .08, .2, .34, .52, .8, .94, 1], [.004, .022, .036, .046, .048, .038, .036, .032, .010])
    hh = np.interp(t, [0, .03, .10, .22, .38, .52, .62, .8, 1], [.012, .026, .036, .044, .064, .092, .098, .084, .072])
    a = np.linspace(0, TAU, m, endpoint=False)
    up, ca = np.sin(a), np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7
    V = np.zeros((n, m, 3))
    V[..., 0] = w[:, None] * ca[None] * (1 - np.clip(up, 0, 1) * np.interp(t, [0, .3, .55, 1], [.1, .25, .38, .36])[:, None])
    V[..., 1] = y[:, None]
    V[..., 2] = .020 + np.where(up > 0, hh[:, None] * np.maximum(up, 0) ** .75, .003 * up)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m) if not (min(up[j], up[(j + 1) % m]) > .86 and t[i] > .55 and t[i] < .97)]
    o = mesh('brogue', V.reshape(-1, 3), F, mat, 180)
    s = o.modifiers.new('s', 'SOLIDIFY')
    s.thickness = .003
    obs = [o]
    sl = sole or M.leather('#2a1408', .4)
    obs.append(sheet(lambda U, W: ((U - .5) * 2 * (np.interp(W, t, w) + .005), np.interp(W, t, y) * 1.02, np.full_like(U, .014)), 8, 60, sl, thick=.009))
    obs.append(box(.066, .075, .016, sl, .004, loc=(0, .105, 0)))
    for i, q in enumerate(np.linspace(.36, .52, 5)):
        zz = np.interp(q, t, hh) + .024
        obs.append(tube(spline([(-.017, np.interp(q, t, y), zz - .008), (0, np.interp(q, t, y) - .003, zz + .001), (.017, np.interp(q, t, y), zz - .008)], 12), .0022, M.plain('#1a0d06', .7)))
    for q, wv in ((.215, .010), (.80, .004)):     # cap seam
        zz = np.interp(q, t, hh)
        ww = np.interp(q, t, w)
        th = np.linspace(.05, pi - .05, 40)
        obs.append(tube(np.stack([ww * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .7 * (1 - np.sin(th) * .18) * 1.01, np.interp(q, t, y) - wv * np.sin(th) + .002 * np.sin(th * 14), .0212 + zz * np.sin(th) ** .75], 1), .0016, mat))
    return place(group(obs, 'brogue'), scale=size)


def bust(mat=None, h=.30, base=None):
    """Jeweller's necklace bust."""
    mat = mat or M.velvet('#0a1638')
    k = 'bust'
    if k not in _cache:
        P = [sdf.ell((0, .010, .075), (.115, .046, .055)), (sdf.ell((0, -.002, .040), (.105, .050, .052)), .03), sdf.cone((0, .012, .11), (0, .004, .245), .042, .032)]
        o = sdf.build(P, .055, .005, None, 'bust', cut=[sdf.rbox((0, 0, -.10), (.3, .3, .10), .001), sdf.rbox((0, 0, .335), (.3, .3, .10), .001)])
        hide(o)
        _cache[k] = o
    o = _cache[k].copy()
    o.data = o.data.copy()
    link(o)
    o.hide_render = False
    o.data.materials.append(mat)
    g = group([o], 'bust')
    return place(g, scale=h / .24)


def necklace(kind='pearls', mat=None, gem=None, seed=0):
    """Fits bust() local space."""
    mat = mat or M.metal('silver', .08)
    obs = []
    n = {'pearls': 44, 'riviere': 50, 'pendant': 80}[kind]
    a = np.linspace(-pi, pi, n, endpoint=False)
    front = (np.cos(a) + 1) / 2
    if kind == 'pearls':
        drop, r = .105, .0052
    elif kind == 'riviere':
        drop, r = .080, .0042
    else:
        drop, r = .125, .0012
    x = np.sin(a) * (.036 + .040 * front ** .8 * (drop / .1))
    z = .185 - drop * front ** 1.6
    y = -np.cos(a) * .040 - np.where(front > .3, (.010 + .010 * (z < .13)), 0) - .010 * front
    P = np.stack([x, y, z], 1)
    if kind == 'pearls':
        b = ball(r, M.ceramic('#efe6da', .12), seg=16)
        for p in P:
            obs.append(dup(b, p))
        remove(b)
    elif kind == 'riviere':
        g = gem_(r * 1.15, gem or M.glass('#ffffff', 0, 2.0))
        for i, p in enumerate(P):
            o = dup(g, p)
            o.rotation_euler = (pi / 2, 0, a[i])
            obs.append(o)
        hide(g)
        obs.append(tube(P, .0014, mat, cyclic=True, seg=4))
    else:
        obs.append(tube(P, .0011, mat, cyclic=True, seg=4))
    i = np.argmax(front)
    if kind != 'pearls':
        g = gem_(.012, gem or M.glass('#1b4fd0', 0, 1.77))
        g.location = P[i] + np.array([0, -.004, -.014])
        g.rotation_euler = (pi / 2, 0, 0)
        obs.append(g)
        t = np.linspace(0, TAU, 16, endpoint=False)
        for q in t:
            h = gem_(.0026, M.glass('#ffffff', 0, 2.0))
            h.location = P[i] + np.array([.0155 * math.cos(q), -.003, -.014 + .0155 * math.sin(q)])
            h.rotation_euler = (pi / 2, 0, q)
            obs.append(h)
    return group(obs, 'necklace')


def gem_(r=.01, mat=None):
    """Round brilliant, table up (+z)."""
    n = 8
    V, F = [], []
    for z, q, off, m in ((.33, .55, 0, n), (.16, .85, .5, n), (0.02, 1.0, 0, 2 * n), (-.02, 1.0, 0, 2 * n)):
        for i in range(m):
            a = TAU * (i + off) / m
            V.append((q * r * math.cos(a), q * r * math.sin(a), z * r))
    V.append((0, 0, -.86 * r))
    F.append(tuple(range(n)))
    for i in range(n):
        j = (i + 1) % n
        F += [(i, n + i, j), (n + i, n + j, j), (n + i, 2 * n + 2 * i + 1, 2 * n + (2 * i + 2) % (2 * n)), (n + i, 2 * n + (2 * i + 2) % (2 * n), n + j)]
        F += [(i, (n + i - 1) % n + n, n + i)] if False else []
    b, c = 2 * n, 4 * n
    for i in range(2 * n):
        j = (i + 1) % (2 * n)
        F += [(b + i, c + i, c + j, b + j), (c + i, c + 2 * n, c + j)]
    return mesh('gem', V, F, mat or M.glass('#ffffff', 0, 2.0), None)


def ring_(r=.0095, mat=None, gem=None, gr=.0048):
    t = np.linspace(0, TAU, 40, endpoint=False)
    m = mat or M.metal('gold', .1)
    g = gem_(gr, gem)
    g.location = (0, 0, r + gr * .7)
    return group([tube(np.stack([r * np.cos(t), 0 * t, r * np.sin(t)], 1), .0011, m, cyclic=True, seg=8), g], 'ring')


def hanger(w=.40, mat=None, wood=True):
    mat = mat or M.wood('oak', 2)
    P = spline([(-w / 2, 0, -.075), (-w * .28, 0, -.030), (-.03, 0, 0), (0, 0, .006), (.03, 0, 0), (w * .28, 0, -.030), (w / 2, 0, -.075)], 40)
    t = np.linspace(-pi * .5, pi * .9, 20)
    return group([tube(P, .008, mat, seg=8), tube(np.vstack([[0, 0, 0], np.stack([.018 * np.cos(t) * 1, 0 * t, .055 + .018 * np.sin(t)], 1)]), .0018, M.metal('chrome'))], 'hanger')


def hung_garment(mat, kind='coat', l=1.0, w=.40, d=.055, seed=0, face='side'):
    """Garment on a hanger hanging from z=0 downward. Seen edge-on on a rail (face='side') or front-on."""
    rs = np.random.RandomState(seed)
    ph = rs.uniform(0, 6)

    def fn(U, V):
        a = U * TAU
        z = -.05 - V * l
        ww = np.interp(V, [0, .03, .10, .5, 1], [.10, .30, 1.0, .92, 1.06]) * w / 2
        dd = np.interp(V, [0, .06, .15, 1], [.02, .7, 1, 1.25]) * d / 2
        f = 1 + (.30 * np.cos(a * 6 + ph) + .18 * np.cos(a * 9 + 2 * ph)) * np.clip(V * 1.6, 0, 1)
        x = ww * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8 * (1 + .03 * noise1(V * 6 + a, seed))
        y = dd * np.sin(a) * f + .010 * np.sin(V * 5 + ph) * V
        z = z - .075 * np.abs(x / (w / 2)) ** 1.2 * np.clip(1 - V * 2, 0, 1)
        return x, y, z
    obs = [sheet(fn, 72, 60, mat, wrap_u=True, uvscale=(w * 2, l))]
    if kind in ('coat', 'jacket', 'shirt', 'knit'):
        for s in (-1, 1):
            L = min(.56, l * .9)

            def sl(U, V, s=s):
                a = U * TAU
                r = np.interp(V, [0, .1, 1], [.055, .058, .040])
                c = 1 + .12 * noise1(V * 12 + np.sin(a), seed + 5)
                return s * (w / 2 - .02 + .045 * np.sin(V * 2)) + r * .75 * np.cos(a) * c, r * .55 * np.sin(a) * c - .01 - .02 * V, -.14 - V * L + .035 * np.cos(a) * s * -1 * (1 - V)
            obs.append(sheet(sl, 28, 40, mat, wrap_u=True, uvscale=(.3, L)))
    obs.append(hanger(w * .9))
    g = group(obs, 'garment')
    if face == 'side':
        g.rotation_euler = (0, 0, pi / 2 + rs.normal(0, .10))
    return g


def rail(w=1.2, h=1.5, mat=None, garments=(), gap=.055, seed=0, d=.0):
    """Clothes rail with garments [(mat, kind, length)]."""
    rs = np.random.RandomState(seed)
    mat = mat or M.metal('brass', .2)
    obs = [tube([(-w / 2, 0, 0), (-w / 2, 0, h), (w / 2, 0, h), (w / 2, 0, 0)], .012, mat, seg=12)]
    for s in (-1, 1):
        obs.append(tube([(s * w / 2, -.2, .015), (s * w / 2, .2, .015)], .012, mat, seg=12))
    tot = len(garments) * gap
    x0 = -tot / 2
    for i, (m, k, l) in enumerate(garments):
        g = hung_garment(m, k, l, .40, .05, seed * 50 + i)
        g.location = (x0 + gap * (i + .5) + rs.normal(0, .006), 0, h - .05)
        obs.append(g)
    return group(obs, 'rail')


def umbrella(l=.85, mat=None, handle=None):
    mat = mat or M.satin('#14203a', .5)
    fn = lambda V, th, p: V * rad(1 + .22 * np.cos(8 * th + p[:, 1:2] * 9), p)
    c = lathe([(.004, .06), (.012, .10), (.024, .3), (.030, l * .66), (.022, l * .70), (.008, l * .72)], mat, 48, fn=fn)
    P = [(0, 0, 0), (0, 0, l * .86)] + [(.045 - .045 * math.cos(a), 0, l * .86 + .045 * math.sin(a)) for a in np.linspace(0, pi * 1.02, 14)][1:]
    return group([c, tube([(0, 0, 0), (0, 0, .1)], .004, M.metal('brass')), tube(P[1:], .010, handle or M.wood('mahogany', 3), seg=10), tube([(0, 0, l * .7), (0, 0, l * .87)], .006, M.metal('brass'))], 'umbrella')


def scarf_draped(w=.30, l=.9, mat=None, seed=0, fringe=True, over=.05):
    """Scarf folded over a bar at z=0, hanging both sides."""
    def fn(U, V):
        s = (V - .5) * l
        z = -np.abs(s) + 0
        r = over / 2
        ar = np.clip(s / (r * 1.57), -1, 1) * pi / 2
        y = np.where(np.abs(s) < r * 1.57, r * np.sin(ar), np.sign(s) * r)
        z = np.where(np.abs(s) < r * 1.57, r * np.cos(ar) - r + r, r - r - (np.abs(s) - r * 1.57)) + (0 if True else 0)
        k = np.clip(np.abs(s) / l * 3, 0, 1)
        x = (U - .5) * w * (1 - .12 * k) + .004 * np.sin(V * 30)
        y = y + .010 * np.sin(U * 15 + 2 * np.sin(V * 4) + seed) * (.35 + k)
        return x, y, z
    o = sheet(fn, 50, 80, mat, thick=.004, uvscale=(w, l))
    obs = [o]
    if fringe:
        paths = []
        rs = np.random.RandomState(seed)
        for v in (0.0, 1.0):
            for u in np.linspace(.01, .99, 40):
                x, y, z = [float(np.asarray(q).ravel()[0]) for q in fn(np.array([[u]]), np.array([[v]]))]
                paths.append([(x, y, z + .004), (x + rs.normal(0, .003), y + rs.normal(0, .003), z - .03), (x + rs.normal(0, .006), y + rs.normal(0, .005), z - .06)])
        obs.append(tubes(paths, .0016, mat))
    return group(obs, 'scarf')
