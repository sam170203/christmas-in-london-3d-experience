"""Evergreens, trees, garlands, wreaths, flowers, fairy lights, baubles, trunks."""
from ..core import *
from .. import mats as M
from .soft import bow

_cache = {}


def _twig_mesh(L=0.17, seed=0, n=150, nl=0.019, w=0.0011, side=True):
    """Spruce sprig along +z with side shoots, as arrays."""
    rs = np.random.RandomState(seed)
    stems = [(np.zeros(3), np.array([0, 0, 1.0]), L)]
    if side:
        for k, s in ((0.28, 1), (0.36, -1), (0.55, 1), (0.63, -1)):
            d = np.array([s * 0.62, rs.uniform(-.25, .25), 0.75])
            stems.append((np.array([0, 0, L * k]), d / np.linalg.norm(d), L * (0.72 - 0.6 * k) * rs.uniform(.85, 1.1)))
    V, F = [], []
    tot = sum(s[2] for s in stems)
    for o, d, l in stems:
        a = np.cross(d, [0.3, 0.9, 0.1])
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        m = int(n * l / tot)
        for i in range(m):
            t = (i + rs.rand()) / m
            p = o + d * l * t
            ang = rs.uniform(0, TAU)
            out = a * math.cos(ang) + b * math.sin(ang)
            q = out * 0.78 + d * rs.uniform(0.45, 0.95)
            q /= np.linalg.norm(q)
            ln = nl * rs.uniform(0.75, 1.15) * (1 - 0.35 * t)
            s = np.cross(q, out + rs.normal(0, .3, 3))
            s /= np.linalg.norm(s)
            up = np.cross(s, q)
            i0 = len(V)
            V += [p - s * w * .5, p + q * ln * .4 - s * w + up * w * .2, p + q * ln, p + q * ln * .4 + s * w + up * w * .2, p + s * w * .5, p + q * ln * .4 + up * w * 1.2]
            F += [(i0, i0 + 1, i0 + 5), (i0 + 1, i0 + 2, i0 + 5), (i0 + 5, i0 + 2, i0 + 3), (i0 + 4, i0 + 5, i0 + 3)]
        # stem
        i0 = len(V)
        for t in (0, 1):
            for ang in (0, TAU / 3, 2 * TAU / 3):
                V.append(o + d * l * t * .96 + (a * math.cos(ang) + b * math.sin(ang)) * 0.0016)
        F += [(i0 + j, i0 + (j + 1) % 3, i0 + 3 + (j + 1) % 3, i0 + 3 + j) for j in range(3)]
    return V, F


def twigs(col='#17351d', tip='#4d7440', L=0.17, nl=0.019, frost=False):
    key = ('twig', col, tip, L, nl, frost)
    if key not in _cache:
        m = M.needles(col, tip) if not frost else M.needles('#5f7a6c', '#e8eef2')
        obs = []
        for s in range(4):
            V, F = _twig_mesh(L, s, 170, nl, 0.0013)
            o = mesh(f'twig{s}', V, F, m, 180)
            hide(o)
            obs.append(o)
        _cache[key] = obs
    return _cache[key]


def _put(proto, p, d, rs, scale, par):
    o = proto.copy()
    link(o)
    o.hide_render = False
    q = Vector(d).to_track_quat('Z', 'Y')
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = q @ Matrix.Rotation(rs.uniform(0, TAU), 3, 'Z').to_quaternion()
    o.location = p
    o.scale = (scale,) * 3
    o.parent = par
    return o


def bulb_mesh(r=0.0055, col='#ffb866', strength=90):
    key = ('bulb', r, col, strength)
    if key not in _cache:
        o = ball(r, M.bulb(col, strength), seg=10, scale=(1, 1, 1.35))
        o.name = 'fairybulb'
        hide(o)
        _cache[key] = o
    return _cache[key]


def lights_along(P, spacing=0.06, r=0.0055, col='#ffb866', strength=90, wire=True, jitter=0.012, seed=0, par=None, fill=0.12):
    """Fairy lights along a polyline."""
    rs = np.random.RandomState(seed)
    P = np.asarray(P, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(2, int(L[-1] / spacing))
    s = np.linspace(0, L[-1], n)
    Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
    b = bulb_mesh(r, col, strength)
    e = par or group([], 'fairy')
    for q in Q:
        o = b.copy()
        link(o)
        o.hide_render = False
        o.location = q + rs.normal(0, jitter, 3)
        o.rotation_euler = rs.uniform(0, 6, 3)
        o.parent = e
    if fill:
        for q in Q[::max(1, int(.32 / spacing))]:
            k = point(tuple(q + [0, -.03, 0]), fill, kelvin(2700), .03)
            k.parent = e
    if wire:
        w = tube(P, 0.0012, M.plain('#0c1a0d', 0.6), seg=4)
        w.parent = e
    return e


def bauble(r=0.04, mat=None, kind='plain', cap=None, string=0.0, seed=0):
    """Glass bauble hanging point at origin? No: centre at origin. kind: plain, rib, drop, disc, band, reflector, onion."""
    mat = mat or M.lacquer('#8e0f18')
    cap = cap or M.metal('gold', 0.25)
    n = 40
    a = np.linspace(0, pi, n)
    R, Z = np.sin(a), -np.cos(a)
    fn = None
    if kind == 'rib':
        fn = lambda V, th, p: V * rad(1 + 0.05 * np.cos(14 * th)[None] * np.sin(a)[:, None], p)
    if kind == 'drop':
        Z = np.where(Z < 0, Z * 1.9, Z)
        R = np.where(-np.cos(a) < 0, np.sin(a) ** 1.35, R)
    if kind == 'onion':
        Z = Z * 0.9 + 0.55 * np.clip(Z, 0, 1) ** 4
        R = R * (1 - 0.25 * np.clip(-np.cos(a), 0, 1) ** 2)
    if kind == 'disc':
        Z = Z * 0.55
    o = lathe(np.stack([R * r, Z * r], 1), mat, 56, 'bauble', angle=180, fn=fn)
    tz = float(Z[-1]) * r
    obs = [o]
    if kind == 'reflector':
        obs.append(place(lathe([(0, -.25), (.12, -.2), (.36, -.03), (.46, .03), (.52, .0)], M.metal('gold', .15), 40, fn=lambda V, th, p: V * rad(1 + .06 * np.cos(12 * th)[None], p)), (0, -r * .9, 0), (90, 0, 0), r))
    if kind == 'band':
        g = M.glitter('#e0b04c')
        for z in (-.28, 0, .28):
            q = math.sqrt(1 - z * z)
            obs.append(lathe([(q * r * 1.0, (z - .035) * r), (q * r * 1.03, z * r), (q * r * 1.0, (z + .035) * r)], g, 56))
    obs.append(lathe([(0, tz + r * .20), (r * .14, tz + r * .20), (r * .17, tz + r * .17), (r * .17, tz - r * .03), (r * .19, tz - r * .05)], cap, 20))
    t = np.linspace(0, TAU, 14, endpoint=False)
    obs.append(tube(np.stack([r * .09 * np.cos(t), 0 * t, tz + r * .27 + r * .09 * np.sin(t)], 1), r * .02, cap, cyclic=True, seg=4))
    if string:
        obs.append(tube([(0, 0, tz + r * .3), (0, 0, tz + r * .3 + string)], 0.0011, M.metal('gold', .3), seg=4))
    return group(obs, 'bauble')


BAUBLE_SETS = {
    'red': [('#8e0f18', 'lac'), ('#b5121f', 'glit'), ('#d9a441', 'glit'), ('#5e0a12', 'matte'), ('gold', 'met')],
    'gold': [('gold', 'met'), ('#d9a441', 'glit'), ('champagne', 'met'), ('#f1e3c0', 'lac'), ('brass', 'met')],
    'ice': [('silver', 'met'), ('#c9d8e6', 'glit'), ('#eef3f7', 'lac'), ('#6f93b5', 'lac'), ('champagne', 'met')],
    'jewel': [('#0d3b66', 'lac'), ('#0f4d3a', 'lac'), ('#6a1b4d', 'lac'), ('gold', 'met'), ('#c25b1a', 'lac')],
    'blush': [('rose', 'met'), ('#e8b7ae', 'lac'), ('#f3ddd3', 'matte'), ('#e6b8a0', 'glit'), ('champagne', 'met')],
    'green': [('#0f3d2a', 'lac'), ('gold', 'met'), ('#7fa08a', 'matte'), ('#d9a441', 'glit'), ('#e9e2d0', 'lac')],
}


def bmat(c, k):
    return {'lac': lambda: M.lacquer(c, 0.06), 'glit': lambda: M.glitter(c), 'matte': lambda: M.plain(c, 0.55, 0.3), 'met': lambda: M.metal(c, 0.12)}[k]()


def bauble_protos(style='red', r=0.032):
    key = ('bp', style, r)
    if key not in _cache:
        obs = []
        kinds = ['plain', 'plain', 'rib', 'drop', 'band', 'reflector', 'onion', 'disc']
        for i, (c, k) in enumerate(BAUBLE_SETS[style]):
            for kd in (kinds[(i * 3) % 8], kinds[(i * 5 + 1) % 8]):
                b = join([bauble(r, bmat(c, k), kd)], 'bb')
                hide(b)
                obs.append(b)
        _cache[key] = obs
    return _cache[key]


def star(r=0.12, mat=None, pts=5, depth=0.35, inner=0.42):
    """Faceted star facing -y."""
    mat = mat or M.metal('gold', 0.2)
    V = [(0, -r * depth, 0), (0, r * depth, 0)]
    for i in range(pts * 2):
        a = pi / 2 + i * pi / pts
        q = r if i % 2 == 0 else r * inner
        V.append((q * math.cos(a), 0, q * math.sin(a)))
    n = pts * 2
    F = [(0, 2 + i, 2 + (i + 1) % n) for i in range(n)] + [(1, 2 + (i + 1) % n, 2 + i) for i in range(n)]
    return mesh('star', V, F, mat, None)


def tree(h=1.8, r=0.62, seed=0, style='red', baubles=60, lights=170, topper='star', col='#17351d', tip='#4d7440', frost=False, pot=None,
         light_col='#ffb866', light_s=90, density=1.0, br=0.034, bows=None):
    """Dressed spruce. Origin at the floor."""
    rs = np.random.RandomState(seed)
    e = group([], 'tree')
    tw = twigs(col, tip, frost=frost)
    z0 = 0.16 * h if pot is None else 0.22 * h
    trunk = tube([(0, 0, 0.05), (0.005, 0, h * .5), (0, 0, h * .97)], 0.022, M.wood('dark'), radii=[1.3, .8, .15])
    trunk.parent = e
    ends, mids = [], []
    tiers = int(15 * density ** .5 * (h / 1.8) ** .6)
    for ti in range(tiers):
        f = ti / (tiers - 1)
        z = z0 + (h * 0.95 - z0) * f ** 0.92
        rad = r * (1 - f) ** 0.92 + 0.045
        nb = max(5, int((17 * (1 - f) + 5) * density))
        a0 = rs.uniform(0, TAU)
        for b in range(nb):
            a = a0 + TAU * b / nb + rs.normal(0, .09)
            l = rad * rs.uniform(.84, 1.10)
            dr = np.array([math.cos(a), math.sin(a), 0])
            sag = 0.20 * l * (1 - f * .8)
            t = np.linspace(0, 1, 9)
            P = np.array([0, 0, z]) + dr * (t * l)[:, None] + np.array([0, 0, 1]) * (-sag * np.sin(t * pi * .8) + 0.18 * l * t ** 3 + 0.35 * l * f * t)[:, None]
            k = max(3, int(l / 0.052 * density ** .4))
            for j in range(k):
                u = (j + 0.8) / k
                p = np.array([np.interp(u, t, P[:, i]) for i in range(3)])
                tan = P[min(8, int(u * 8) + 1)] - P[int(u * 7.99)]
                tan /= np.linalg.norm(tan)
                sd = np.cross(tan, [0, 0, 1.0])
                s = (1 if j % 2 else -1)
                d = tan * 0.75 + sd * s * rs.uniform(.35, .8) * (0 if j == k - 1 else 1) + np.array([0, 0, rs.uniform(-.12, .30)])
                _put(tw[rs.randint(4)], p, d, rs, (0.75 + 0.35 * rs.rand()) * (0.72 + 0.28 * (1 - f)), e)
            ends.append(P[-1])
            mids.append(P[6])
    for _ in range(5):
        _put(tw[rs.randint(4)], (0, 0, h * .93), (rs.normal(0, .14), rs.normal(0, .14), 1), rs, 0.9, e)
    ends, mids = np.array(ends), np.array(mids)
    front = ends[:, 1] < r * 0.35
    if baubles:
        pr = bauble_protos(style, br)
        idx = rs.permutation(np.nonzero(front)[0])
        chosen = []
        for i in idx:
            if all(np.linalg.norm(ends[i] - ends[c]) > br * 3.0 for c in chosen):
                chosen.append(i)
            if len(chosen) >= baubles:
                break
        for i in chosen:
            o = pr[rs.randint(len(pr))].copy()
            link(o)
            o.hide_render = False
            s = rs.uniform(.75, 1.2)
            o.location = ends[i] * np.array([.97, .97, 1]) + np.array([0, 0, -br * 1.35 * s])
            o.rotation_euler = (rs.normal(0, .06), rs.normal(0, .06), rs.normal(0, .4))
            o.scale = (s,) * 3
            o.parent = e
    if lights:
        b = bulb_mesh(0.0056, light_col, light_s)
        pool = np.vstack([ends * [.93, .93, 1] + [0, 0, .02], mids + [0, 0, .035]])
        pool = pool[pool[:, 1] < r * .5]
        for i in rs.permutation(len(pool))[:lights]:
            o = b.copy()
            link(o)
            o.hide_render = False
            o.location = pool[i] + rs.normal(0, .014, 3)
            o.parent = e
            if i % 9 == 0:
                k = point(tuple(pool[i] * [1.1, 1.1, 1]), .22, kelvin(2700), .03)
                k.parent = e
    if bows:
        for i in rs.permutation(np.nonzero(front & (ends[:, 1] < 0))[0])[:9]:
            o = bow(0.06, bows, .9, int(i))
            o.location = ends[i] + [0, -.02, 0]
            o.parent = e
    if topper == 'star':
        s = star(0.085 * h / 1.8 + .02, M.metal('gold', .18))
        s.location = (0, 0, h + .04)
        s.parent = e
    elif topper == 'bow' and bows:
        o = bow(0.13, bows, 1.6, 3)
        o.location = (0, -.03, h * .97)
        o.parent = e
    if pot is not None:
        p = lathe([(0, 0), (.13, 0), (.14, .01), (.17, .23), (.178, .24), (.178, .26), (.165, .262), (.16, .24), (0, .235)], pot, 56)
        p.scale = (h / 1.8,) * 3
        p.parent = e
    return e


def garland(P, thick=1.0, seed=0, lights=True, style=None, bauble_every=0.16, col='#17351d', tip='#4d7440', frost=False, spacing=0.012, n=None,
            light_s=90, br=0.024, berries=True, cones=True, light_col='#ffb866', L=0.15):
    """Fir garland along points P (spline)."""
    rs = np.random.RandomState(seed)
    P = np.asarray(P, float)
    P = spline(P, n or 160)
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    tot = ln[-1]
    e = group([], 'garland')
    tw = twigs(col, tip, L=L, frost=frost)
    m = int(tot / spacing)
    for i in range(m):
        s = tot * (i + rs.rand()) / m
        p = np.array([np.interp(s, ln, P[:, k]) for k in range(3)])
        q = np.array([np.interp(min(s + .02, tot), ln, P[:, k]) for k in range(3)])
        p0 = np.array([np.interp(max(s - .02, 0), ln, P[:, k]) for k in range(3)])
        t = q - p0
        t /= np.linalg.norm(t) + 1e-9
        o = rs.normal(0, 1, 3)
        o[1] -= 0.45
        o -= t * o.dot(t)
        o /= np.linalg.norm(o)
        _put(tw[rs.randint(4)], p, t * (1 if rs.rand() < .7 else -1) * .8 + o * rs.uniform(.5, 1.1), rs, thick * rs.uniform(.6, .95), e)
    if lights:
        off = rs.normal(0, .02 * thick, (len(P), 3)) + [0, -.035 * thick, 0]
        lights_along(P + off, .055, .005, light_col, light_s, False, .022 * thick, seed, e)
    if style:
        pr = bauble_protos(style, br)
        for s in np.arange(bauble_every * .5, tot, bauble_every):
            s += rs.normal(0, bauble_every * .2)
            p = np.array([np.interp(s, ln, P[:, k]) for k in range(3)])
            for c in range(rs.randint(1, 4)):
                o = pr[rs.randint(len(pr))].copy()
                link(o)
                o.hide_render = False
                o.location = p + np.array([rs.normal(0, .030), -.055 * thick - rs.rand() * .02, rs.normal(0, .035)]) * (thick if thick > 1 else 1)
                o.scale = (rs.uniform(.7, 1.25),) * 3
                o.rotation_euler = rs.normal(0, .3, 3)
                o.parent = e
    if berries:
        b = _berry()
        for i in range(int(tot * 26)):
            s = rs.uniform(0, tot)
            p = np.array([np.interp(s, ln, P[:, k]) for k in range(3)])
            c = p + np.array([rs.normal(0, .035), -.045 * thick, rs.normal(0, .035)])
            for _ in range(3):
                o = b.copy()
                link(o)
                o.hide_render = False
                o.location = c + rs.normal(0, .008, 3)
                o.parent = e
    if cones:
        for i in range(int(tot * 3)):
            s = rs.uniform(0, tot)
            p = np.array([np.interp(s, ln, P[:, k]) for k in range(3)])
            o = cone_(0.07)
            o.location = p + np.array([rs.normal(0, .03), -.05 * thick, rs.normal(0, .03)])
            o.rotation_euler = rs.uniform(0, 6, 3)
            o.parent = e
    return e


def _berry(col='#a5101a', r=0.0062):
    k = ('berry', col, r)
    if k not in _cache:
        o = ball(r, M.lacquer(col, .12), seg=12)
        hide(o)
        _cache[k] = o
    return _cache[k]


def cone_(l=0.08, frost=False):
    """Pine cone with real scales."""
    k = ('cone', frost)
    if k not in _cache:
        m = M.wood('walnut', 3, .6, 0) if not frost else M.plain('#b9a88f', .7)
        V, F = [], []
        ga = pi * (3 - math.sqrt(5))
        n = 90
        for i in range(n):
            t = i / n
            r = .30 * math.sin(pi * min(.12 + t * .86, 1)) ** .7
            z = t
            a = i * ga
            d = np.array([math.cos(a), math.sin(a), 0])
            s = np.array([-math.sin(a), math.cos(a), 0])
            w = .10 * (1.1 - .7 * t)
            q = .17 * (1.05 - .75 * t)
            b = np.array([0, 0, z]) + d * r * .35
            tip = np.array([0, 0, z + .06]) + d * (r * .35 + q)
            i0 = len(V)
            V += [b - s * w * .4, b + s * w * .4, tip + s * w * .6 - [0, 0, .0], tip + d * .03 + [0, 0, .015], tip - s * w * .6, (b + tip) / 2 + [0, 0, -.03]]
            F += [(i0, i0 + 1, i0 + 2, i0 + 3, i0 + 4), (i0 + 1, i0, i0 + 5), (i0 + 2, i0 + 1, i0 + 5), (i0 + 4, i0 + 5, i0), (i0 + 3, i0 + 2, i0 + 5), (i0 + 3, i0 + 5, i0 + 4)]
        o = mesh('cone', V, F, m, 30)
        hide(o)
        _cache[k] = o
    o = _cache[k].copy()
    link(o)
    o.hide_render = False
    o.scale = (l,) * 3
    return o


def wreath(R=0.24, thick=1.0, seed=0, style='red', bow_mat=None, lights=True, frost=False, col='#17351d', tip='#4d7440', bow_size=None, spacing=.0085):
    a = np.linspace(0, TAU, 60)
    P = np.stack([R * np.sin(a), 0 * a, R * np.cos(a)], 1)
    g = garland(P, thick, seed, lights, style, .13, frost=frost, col=col, tip=tip, spacing=spacing, L=.13)
    if bow_mat:
        b = bow(bow_size or R * .55, bow_mat, 1.3, seed)
        b.location = (0, -.075 * thick, -R * .96)
        b.parent = g
    return g


# ------------------------------------------------------------------ flowers and leaves
def petal(l, w, cup=.25, curl=.3, mat=None, n=9, point=1.0, name='petal'):
    """Petal/leaf along +z from origin, face toward -y."""
    def fn(U, V):
        u = (U - .5) * 2
        ww = w * np.sin(np.clip(V, 0, 1) ** .8 * pi) ** (.75 if point < .5 else .9) + w * .06 * (1 - V)
        x = u * ww / 2
        y = -cup * w * (1 - u ** 2) * -1 * np.sin(V * pi) - curl * l * V ** 2 + .02 * l * np.sin(V * 18) * u ** 2
        return x, y - 0 * u, V * l * (1 - curl * .25 * V)
    return sheet(fn, 7, n, mat, name, subsurf=1)


def rosette(layers, name='flower'):
    """layers: list of (petal object, count, tilt degrees from vertical axis, z, phase). Faces +z."""
    obs = []
    for p, n, tilt, z, ph in layers:
        for i in range(n):
            o = dup(p)
            o.rotation_euler = Euler((math.radians(tilt), 0, ph + TAU * i / n), 'XYZ')
            o.location = (0, 0, z)
            obs.append(o)
        remove(p)
    return group(obs, name)


def poinsettia(r=0.11, col='#b3101c', seed=0):
    k = ('poin', col)
    if k not in _cache:
        red = M.leaf(col, '#d8323a' if col.startswith('#b') else '#fff6e6', .5, .3)
        gr = M.leaf('#143218', '#2f5a2c', .45, .2)
        L = [(petal(.95, .52, .1, .10, gr), 6, 82, 0, .3), (petal(1.0, .46, .12, .12, red), 7, 76, .03, 0), (petal(.74, .36, .12, .1, red), 6, 60, .06, .5),
             (petal(.46, .24, .12, .1, red), 5, 42, .08, .2)]
        f = rosette(L)
        g = M.plain('#c9a227', .5)
        for i in range(8):
            b = ball(.035, g, (.06 * math.cos(i * .785), .06 * math.sin(i * .785), .12), 10)
            b.parent = f
        j = join([f], 'poinsettia')
        hide(j)
        _cache[k] = j
    o = _cache[k].copy()
    link(o)
    o.hide_render = False
    o.scale = (r,) * 3
    return o


def rose(r=0.035, col='#e9d9cf', seed=0):
    k = ('rose', col)
    if k not in _cache:
        m = M.leaf(col, tuple(min(1, x * 1.15) for x in M.srgb(col)), .55, .3)
        L = []
        for i, (n, t, s) in enumerate(((3, 6, .52), (4, 16, .62), (5, 28, .74), (5, 44, .86), (6, 60, .98))):
            L.append((petal(s, .72 * s + .16, .38, .22 - .06 * i + (.3 if i > 2 else 0), m, point=.4), n, t, 0.0, i * .7))
        j = join([rosette(L)], 'rose')
        hide(j)
        _cache[k] = j
    o = _cache[k].copy()
    link(o)
    o.hide_render = False
    o.scale = (r,) * 3
    return o


def amaryllis(h=.5, col='#c01522', seed=0, pot=None, blooms=3):
    rs = np.random.RandomState(seed)
    k = ('amy', col)
    if k not in _cache:
        m = M.leaf(col, '#ef6a5a' if col != '#f4efe6' else '#ffffff', .4, .35)
        L = [(petal(.13, .068, .16, .32, m), 3, 58, 0, 0), (petal(.125, .055, .16, .32, m), 3, 54, .004, pi / 3)]
        f = rosette(L)
        for i in range(6):
            t = tube([(0, 0, 0), (.006 * math.cos(i), .006 * math.sin(i), .05), (.02 * math.cos(i), .02 * math.sin(i), .095)], .0012, M.plain('#e8d9a0'))
            t.parent = f
            b = ball(.0035, M.plain('#d9a92a', .8), (.02 * math.cos(i), .02 * math.sin(i), .097), 8)
            b.parent = f
        j = join([f], 'amy')
        hide(j)
        _cache[k] = j
    gr = M.leaf('#1f4a1e', '#5a8a3c', .35, .2)
    obs = [tube([(0, 0, 0), (.004, 0, h * .5), (0, 0, h)], .010, gr)]
    for i in range(blooms):
        a = -pi / 2 + (i - (blooms - 1) / 2) * 1.35 + rs.normal(0, .1)
        o = _cache[k].copy()
        link(o)
        o.hide_render = False
        o.location = (0, 0, h)
        d = Vector((math.cos(a), math.sin(a), rs.uniform(.15, .45)))
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        obs.append(o)
    for i in range(5):
        a = i * 1.26 + rs.uniform(-.3, .3)
        lf = petal(h * rs.uniform(.65, 1.0), .042, .15, .45, gr, 14)
        lf.rotation_euler = (math.radians(8), 0, a)
        obs.append(lf)
    g = group(obs, 'amaryllis')
    if pot:
        p = pot_(pot, .075, .12)
        p.parent = g
        for o in obs:
            o.location.z += .10
    return g


def pot_(mat, r=.08, h=.14, rim=True):
    return lathe([(0, 0), (r * .72, 0), (r * .75, .004), (r * .95, h * .82), (r * 1.05, h * .83), (r * 1.07, h * .98), (r * 1.03, h), (r * .95, h), (r * .92, h * .86), (0, h * .84)], mat, 48)


def eucalyptus(l=.4, seed=0, col='#5f7f72', n=16):
    rs = np.random.RandomState(seed)
    m = M.leaf(col, '#a7bdb0', .6, .2)
    k = ('euc', col)
    if k not in _cache:
        p = petal(1, .85, .12, .1, m, 7, .3)
        hide(p)
        _cache[k] = p
    P = spline([(0, 0, 0), (rs.normal(0, .03), 0, l * .5), (rs.normal(0, .06), -.05, l)], 30)
    obs = [tube(P, .002, M.plain('#6b5a45', .7))]
    for i in range(n):
        t = .1 + .9 * i / n
        p = P[int(t * 29)]
        for s in (-1, 1):
            o = _cache[k].copy()
            link(o)
            o.hide_render = False
            o.location = p
            o.scale = ((.052 * (1.1 - t * .65)) * rs.uniform(.85, 1.15),) * 3
            o.rotation_euler = (math.radians(rs.uniform(40, 75)), 0, (0 if s > 0 else pi) + (i % 2) * pi / 2 + rs.normal(0, .3))
            obs.append(o)
    return group(obs, 'euc')


def holly(l=.10, seed=0):
    """Sprig: three spiny leaves and berries, facing -y."""
    k = 'holly'
    if k not in _cache:
        m = M.leaf('#0d2b14', '#24542a', .2, .1)

        def fn(U, V):
            u = (U - .5) * 2
            sp = 1 + .45 * np.abs(((V * 5) % 1) - .5) * 2 - .3
            w = .46 * np.sin(np.clip(V * .96 + .02, 0, 1) * pi) ** .7 * sp
            return u * w / 2, -.09 * np.abs(u) * np.cos(V * 10 * pi) - .06 * u ** 2, V
        o = sheet(fn, 9, 61, m)
        hide(o)
        _cache[k] = o
    rs = np.random.RandomState(seed)
    obs = []
    for a in (-70, 10, 80):
        o = _cache[k].copy()
        link(o)
        o.hide_render = False
        o.scale = (l,) * 3
        o.rotation_euler = (math.radians(8), math.radians(a + rs.normal(0, 8)), 0)
        obs.append(o)
    b = _berry()
    for i in range(5):
        o = b.copy()
        link(o)
        o.hide_render = False
        o.location = (rs.normal(0, .009), -.012, rs.normal(0, .009))
        o.scale = (1.15,) * 3
        obs.append(o)
    return group(obs, 'holly')


def birch(h=2.6, r=.05, seed=0, lean=.03, branches=5, frost=True):
    """Birch trunk with bark lenticels and bare branches."""
    rs = np.random.RandomState(seed)
    key = 'birchmat'
    if key not in _cache:
        n = M.N('birch')
        co = n.coord('Object', (3, 3, 16))
        v = n.noise(co, 2.2, 5, .6)
        w = n.noise(n.coord('Object', (2, 2, 3)), 2.2, 4)
        c = n.ramp(v, [(.34, '#1b1714'), (.40, '#cfc6b8'), (.62, '#e9e3d8'), (.78, '#b8aa98')])
        n.set(base=n.mix(n.rng(w, .58, .72, 0, .85), c, '#2b231d'), rough=.8)
        n.bump(v, .4, .006)
        _cache[key] = n.m
    m = _cache[key]
    P = spline([(0, 0, -.05), (lean * rs.uniform(-1, 1), 0, h * .35), (lean * 2 * rs.uniform(-1, 1), 0, h * .7), (lean * 3 * rs.uniform(-1, 1), 0, h)], 50)
    obs = [tube(P, r, m, radii=[1.25, 1.0, .9, .72], seg=16)]
    for i in range(branches):
        t = rs.uniform(.35, .95)
        p = P[int(t * 49)]
        a = rs.uniform(-1, 1) * 1.1 + (0 if rs.rand() < .5 else pi)
        L = rs.uniform(.35, .8)
        d = np.array([math.cos(a), math.sin(a) * .5, 1.0])
        B = spline([p, p + d * L * .4, p + d * L * .7 + [0, 0, .08], p + d * L + [0, 0, .2]], 24)
        obs.append(tube(B, r * .28, m, radii=[1, .6, .2], seg=8))
        for k in range(4):
            q = B[rs.randint(8, 22)]
            dd = d + rs.normal(0, .5, 3)
            obs.append(tube([q, q + dd * .12, q + dd * .2 + [0, 0, .05]], r * .10, m, radii=[1, .3], seg=6))
    return group(obs, 'birch')


def snow_drift(w, d, h=.08, seed=0, mat=None, nx=120, ny=60):
    """Soft snow ground, origin front centre."""
    def fn(U, V):
        x = (U - .5) * w
        y = V * d
        z = h * (.45 + .35 * noise1(x * 1.7 + 2 * np.sin(y * 2 + seed), seed, 3) + .25 * noise1(y * 3 + x, seed + 1, 3)) * np.clip(V * 5 + .25, 0, 1)
        return x, y, np.maximum(z, .001)
    return sheet(fn, nx, ny, mat or M.snow(), 'snow')
