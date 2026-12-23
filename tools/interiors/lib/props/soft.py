"""Soft things: fur strands, bows, ribbons, cushions, teddy bears, folded knitwear, wool balls."""
from ..core import *
from .. import mats as M

_cache = {}


def sample_surface(ob, n, rs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3)
    N = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('normal', N)
    N = N.reshape(-1, 3)
    T = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get('vertices', T)
    T = T.reshape(-1, 3)
    bpy.data.meshes.remove(me)
    M4 = np.array(ob.matrix_world)
    V = V @ M4[:3, :3].T + M4[:3, 3]
    N = N @ np.linalg.inv(M4[:3, :3])
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    k = rs.choice(len(T), n, p=a / a.sum())
    r1, r2 = np.sqrt(rs.rand(n)), rs.rand(n)
    b = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    P = (V[T[k]] * b[..., None]).sum(1)
    Nn = (N[T[k]] * b[..., None]).sum(1)
    Nn /= np.maximum(np.linalg.norm(Nn, axis=1)[:, None], 1e-9)
    return P, Nn


def fur_on(ob, n=16000, length=0.014, mat=None, seed=0, width=0.0011, droop=0.45, curl=0.5):
    """Curved tapered strands scattered over an object's surface, returned as one mesh."""
    rs = np.random.RandomState(seed)
    P, Nn = sample_surface(ob, n, rs)
    L = length * rs.uniform(0.6, 1.15, n)[:, None]
    d = Nn + rs.normal(0, curl * 0.55, (n, 3)) + np.array([0, 0, -droop])
    d /= np.linalg.norm(d, axis=1)[:, None]
    side = np.cross(d, rs.normal(0, 1, (n, 3)))
    side /= np.linalg.norm(side, axis=1)[:, None]
    mid = P + Nn * L * 0.45 + d * L * 0.15
    tip = mid + d * L * 0.6 + rs.normal(0, 0.10, (n, 3)) * L
    w = width
    V = np.stack([P - side * w, P + side * w, mid + side * w * 0.75, mid - side * w * 0.75, tip], 1).reshape(-1, 3)
    i = np.arange(n)[:, None] * 5
    F = np.concatenate([i + [0, 1, 2, 3], ], 0).tolist() + (i + [3, 2, 4]).tolist()
    o = mesh('fur', V, F, mat, 180)
    return o


def bow(size, mat, tails=0.9, seed=0, loops=2, wired=0.006, w=None):
    """Tied ribbon bow, facing -y, knot at the origin. size = half width."""
    rs = np.random.RandomState(seed)
    w = w or size * 0.42
    obs = [ball(size * 0.13, mat, (0, -size * 0.07, 0), 20, scale=(0.95, 0.8, 1.25))]
    for lay in range(loops):
        k = 1.0 - 0.2 * lay
        for s in (-1, 1):
            tilt = (0.20 - 0.42 * lay) + rs.uniform(-0.08, 0.08)

            def fn(U, V, s=s, k=k, tilt=tilt, lay=lay):
                a = U * TAU
                l = size * k
                # teardrop loop in the x-y plane
                r = np.sin(a / 2) ** 0.8
                x = s * l * (0.5 - 0.5 * np.cos(a)) * (1.0)
                y = -size * 0.07 - np.sin(a) * size * 0.27 * r - 0.06 * size * lay
                ww = w * (0.30 + 0.70 * np.sin(np.clip(U, 0, 1) * pi) ** 0.7)
                z = (V - 0.5) * ww + size * 0.035 * np.sin(V * 9 + a * 2) * (1 - 0.6 * np.sin(U * pi)) * 1.4
                y = y + size * 0.05 * np.cos((V - 0.5) * 5) + size * 0.02 * np.sin(V * 13 + a)
                c, sn = math.cos(tilt), math.sin(tilt)
                return x * c - s * z * sn, y, s * x * sn + z * c
            obs.append(sheet(fn, 40, 12, mat, thick=0.0016, subsurf=1))
    if tails:
        for s in (-1, 1):
            L = size * tails * rs.uniform(1.0, 1.35)

            def fn(U, V, s=s, L=L):
                ww = w * (0.35 + 0.6 * np.clip(V * 2.4, 0, 1))
                x = s * (V * L * 0.50 + size * 0.03 * np.sin(V * 9)) + (U - 0.5) * ww
                z = -V * L - np.abs(U - 0.5) * ww * 0.9 * (V > 0.985) - (U - 0.5) * s * -0.3 * ww
                y = -size * 0.04 - size * 0.09 * np.sin(V * 7 + s) * (0.4 + V) + 0.02 * size * np.sin(U * 6)
                return x, y, z
            obs.append(sheet(fn, 10, 34, mat, thick=0.0016, subsurf=1))
    return group(obs, 'bow')


def cushion(w, h, d, mat, piping=None, seed=0):
    """Plump square cushion standing in XZ, centred."""
    def fn(U, V):
        th = U * TAU
        ph = V * pi
        n = 0.42
        cu, su = np.cos(th), np.sin(th)
        ex = lambda a, p: np.sign(a) * np.abs(a) ** p
        rad = np.sin(ph) ** 0.55
        x = w / 2 * ex(cu, n) * rad * (1 - 0.05 * np.cos(2 * th) ** 2)
        z = h / 2 * ex(su, n) * rad * (1 - 0.05 * np.cos(2 * th) ** 2)
        fall = np.clip(1 - rad ** 6, 0, 1) ** 0.6
        y = -d / 2 * ex(np.cos(ph), 1.0) * (0.55 + 0.45 * fall)
        y = y + 0.006 * noise1(th * 3 + ph * 2, seed)
        return x, y, z
    o = sheet(fn, 72, 32, mat, 'cushion', wrap_u=True, uvscale=(w * 3, h))
    if piping:
        t = np.linspace(0, TAU, 80, endpoint=False)
        ex = lambda a, p: np.sign(a) * np.abs(a) ** p
        P = np.stack([w / 2 * ex(np.cos(t), .42) * (1 - 0.05 * np.cos(2 * t) ** 2), 0 * t, h / 2 * ex(np.sin(t), .42) * (1 - 0.05 * np.cos(2 * t) ** 2)], -1)
        return group([o, tube(P, 0.005, piping, cyclic=True)], 'cushion')
    return o


def teddy(size=0.4, col='#a8713a', col2='#d9b27c', ribbon=None, seed=0, fur_n=52000, sit=True):
    """Seated jointed bear with real strands. Origin at the seat, facing -y. Cached per look."""
    key = ('teddy', col, col2, seed, sit)
    if key in _cache:
        o = dup(_cache[key])
        hide(o, False)
        return place(o, scale=size)
    m, m2 = M.fur(col), M.fur(col2)
    base = M.plain(tuple(x * 0.35 for x in M.srgb(col)), 1.0)
    L = []
    def e(c, s, rot=(0, 0, 0)):
        L.append(place(ball(1, base, seg=36), c, rot, s))
        return L[-1]
    e((0, 0.02, 0.30), (0.20, 0.17, 0.24), (-6, 0, 0))                     # body
    e((0, -0.03, 0.66), (0.185, 0.165, 0.165))                            # head
    for s in (-1, 1):
        e((s * 0.150, -0.01, 0.80), (0.066, 0.034, 0.066), (0, s * 20, 0))   # ears
        e((s * 0.225, -0.07, 0.36), (0.068, 0.068, 0.155), (-32, s * -28, 0))  # arms
        e((s * 0.150, -0.24, 0.085), (0.082, 0.175, 0.082), (0, 0, s * 16))   # legs
        e((s * 0.195, -0.385, 0.105), (0.078, 0.045, 0.100), (0, 0, s * 16))  # feet
    body = join(L, 'b')
    pads = [place(ball(1, base, seg=30), (0, -0.175, 0.625), (0, 0, 0), (0.082, 0.075, 0.062))]
    for s in (-1, 1):
        pads.append(place(ball(1, base, seg=24), (s * 0.206, -0.422, 0.105), (0, 0, s * 16), (0.055, 0.014, 0.074)))
        pads.append(place(ball(1, base, seg=24), (s * 0.152, -0.036, 0.80), (0, s * 20, 0), (0.044, 0.016, 0.044)))
    pads = join(pads, 'p')
    f1 = fur_on(body, fur_n, 0.036, m, seed, 0.0020, 0.25, 0.8)
    f2 = fur_on(pads, fur_n // 6, 0.020, m2, seed + 1, 0.0018, 0.15, 0.7)
    blk = M.lacquer('#0a0605', 0.05)
    obs = [body, pads, f1, f2]
    for s in (-1, 1):
        obs.append(ball(0.0185, blk, (s * 0.068, -0.193, 0.690), 20))
    obs.append(place(ball(1, blk, seg=20), (0, -0.252, 0.655), (0, 0, 0), (0.026, 0.016, 0.018)))
    obs.append(tubes([[(0, -0.258, 0.64), (0, -0.258, 0.612)], spline([(-0.032, -0.240, 0.600), (-0.012, -0.254, 0.597), (0, -0.258, 0.612), (0.012, -0.254, 0.597), (0.032, -0.240, 0.600)], 16)], 0.0035, blk))
    rb = ribbon or M.satin('#a3121c')
    obs.append(place(bow(0.115, rb, 0.8, seed), (0, -0.150, 0.500), (12, 0, 0)))
    t = np.linspace(0, TAU, 40, endpoint=False)
    obs.append(tube(np.stack([0.135 * np.cos(t), -0.02 + 0.128 * np.sin(t), 0.520 + 0.012 * np.sin(t)], -1), 0.016, rb, cyclic=True))
    g = group(obs, 'teddy')
    hide(g)
    _cache[key] = g
    o = dup(g)
    hide(o, False)
    return place(o, scale=size)


def folded(w=0.34, d=0.26, h=0.045, mat=None, seed=0):
    """Folded jumper: soft rounded front fold."""
    rs = np.random.RandomState(seed)
    obs = []
    n = 2
    for i in range(n):
        hh = h / n
        def fn(U, V, i=i, hh=hh):
            a = U * TAU
            ex = lambda q, p: np.sign(q) * np.abs(q) ** p
            r = 1.0
            y = d / 2 * ex(np.cos(a), 0.25)
            z = hh / 2 * ex(np.sin(a), 0.75) * (1 + 0.10 * np.cos(V * 7 + i))
            x = (V - 0.5) * w * (1 - 0.02 * i)
            endp = np.clip(np.minimum(V, 1 - V) / 0.035, 0, 1) ** 0.5
            z = z * (0.35 + 0.65 * endp) + hh * (i + 0.5) + 0.002 * noise1(V * 9 + i * 5, seed)
            y = y * (0.985 + 0.015 * endp) + 0.004 * noise1(V * 4 + i, seed + 2)
            return x, y, z
        o = sheet(fn, 40, 44, mat, wrap_u=True, uvscale=(0.6, w))
        obs.append(o)
    return group(obs, 'folded', rot=(0, 0, rs.uniform(-1.5, 1.5)))


def stack(mats_, w=0.34, d=0.26, h=0.05, seed=0):
    rs = np.random.RandomState(seed)
    obs, z = [], 0
    for i, m in enumerate(mats_):
        hh = h * rs.uniform(0.85, 1.15)
        obs.append(place(folded(w * rs.uniform(0.96, 1.02), d, hh, m, seed * 7 + i), (rs.uniform(-.006, .006), rs.uniform(-.006, .006), z)))
        z += hh * 0.97
    g = group(obs, 'stack')
    g['top'] = z
    return g


def yarn(r, mat, seed=0):
    rs = np.random.RandomState(seed)
    paths = []
    for k in range(9):
        q = Matrix.Rotation(rs.uniform(0, TAU), 3, Vector(rs.normal(0, 1, 3)).normalized())
        t = np.linspace(0, TAU * 9, 260)
        lat = (np.linspace(-0.42, 0.42, 260))
        P = np.stack([np.cos(t) * np.cos(lat), np.sin(t) * np.cos(lat), np.sin(lat)], -1) * r * (0.94 + 0.012 * k * 0.5)
        paths.append(P @ np.array(q).T)
    return group([ball(r * 0.93, mat, seg=24), tubes(paths, r * 0.045, mat, seg=4)], 'yarn')


def rope(P, r, mat, twist=26):
    """Two-ply twisted cord along points."""
    P = spline(P, 200)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    A = np.cross(T, [0.12, 0.31, 0.94])
    A /= np.linalg.norm(A, axis=1)[:, None]
    B = np.cross(T, A)
    L = np.linspace(0, TAU * twist, 200)
    return tubes([P + r * 0.55 * (A * np.cos(L + p)[:, None] + B * np.sin(L + p)[:, None]) for p in (0, pi)], r * 0.6, mat)


def tassel(l, mat, r=0.012):
    rs = np.random.RandomState(1)
    paths = []
    for i in range(46):
        a = rs.uniform(0, TAU)
        q = r * math.sqrt(rs.rand())
        paths.append([(q * .7 * math.cos(a), q * .7 * math.sin(a), -r * 1.5), (q * 1.25 * math.cos(a), q * 1.25 * math.sin(a), -l * .6), (q * 1.4 * math.cos(a), q * 1.4 * math.sin(a), -l)])
    return group([ball(r * 1.05, mat, (0, 0, -r * .6), 16), tubes(paths, r * 0.09, mat)], 'tassel')
