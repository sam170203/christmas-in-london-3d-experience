"""Chocolates, patisserie, bread, cheese, hampers, jars, fruit, tins."""
from ..core import *
from .. import mats as M
from .soft import bow
from .home import proto, bottle

_cache = {}
CREAM = lambda: M.plain('#f3e6cf', .5, sss=.3)


def truffle(kind=0):
    c = [M.chocolate('#241009'), M.chocolate('#4a2412'), M.chocolate('#e6d3b0', .3), M.chocolate('#5a1a1f', .25)][kind % 4]
    top_ = [M.chocolate('#e6d3b0', .3), M.metal('gold', .3), M.chocolate('#241009'), M.crust('#c98a3c')][kind % 4]
    if kind % 3 == 0:
        o = lathe([(0, 0), (.013, 0), (.0145, .004), (.0135, .012), (.008, .018), (0, .0195)], c, 28, smooth_pts=24, angle=180)
    elif kind % 3 == 1:
        o = box(.026, .026, .015, c, .004, 3)
    else:
        o = lathe([(0, 0), (.0145, 0), (.0135, .010), (.0115, .0125), (0, .0135)], c, 28, angle=40)
    z = .0165
    dz = tubes([[(-.009, y, z), (.009, y + .004, z)] for y in (-.007, -.001, .005)], .0009, top_)
    cup_ = lathe([(.0135, 0), (.0185, .010)], M.paper('#3a1d10', .7), 40, fn=lambda V, th, p: V * rad(1 + .06 * np.cos(20 * th)[None], p))
    return group([o, dz, cup_], 'truffle')


def choc_box(nx=5, ny=4, mat=None, lid=True, ribbon=None, seed=0, open_=70):
    """Open presentation box of chocolates, lid leaning back."""
    rs = np.random.RandomState(seed)
    mat = mat or M.wrap('#3d0c12', '#d9b566', 'plain')
    p = .040
    w, d, h = nx * p + .016, ny * p + .016, .034
    t = .003
    obs = [box(w, d, .004, mat, .001), box(w, t, h, mat, .001, loc=(0, -d / 2, 0)), box(w, t, h, mat, .001, loc=(0, d / 2, 0)),
           box(t, d, h, mat, .001, loc=(-w / 2, 0, 0)), box(t, d, h, mat, .001, loc=(w / 2, 0, 0)), box(w - .004, d - .004, .010, M.paper('#e2c98f', .5), 0, loc=(0, 0, .003))]
    for i in range(nx):
        for j in range(ny):
            k = int(rs.randint(8))
            o = proto(('tr', k), lambda k=k: truffle(k))
            o.location = (-w / 2 + .008 + p * (i + .5), -d / 2 + .008 + p * (j + .5), .013)
            o.rotation_euler = (0, 0, rs.uniform(-.2, .2))
            obs.append(o)
    if lid:
        L = group([box(w + .006, d + .006, .022, mat, .003)] + ([box(.022, d + .012, .024, ribbon, .001)] if ribbon else []), 'lid')
        L.rotation_euler = (math.radians(open_), 0, 0)
        L.location = (0, d / 2 + .004, h * .5)
        obs.append(L)
    return group(obs, 'chocbox')


def pyramid(n=5, mat_fn=None, r=.03, gap=2.0, seed=0, kind='ball', sq=True):
    """Pyramid of round things (truffles, baubles, oranges, macarons)."""
    rs = np.random.RandomState(seed)
    obs = []
    for l in range(n):
        m = n - l
        for i in range(m):
            for j in range(m):
                if 0 < i < m - 1 and 0 < j < m - 1:
                    continue
                o = mat_fn(rs)
                o.location = ((i - (m - 1) / 2) * r * gap, (j - (m - 1) / 2) * r * gap, r + l * r * 1.42)
                o.rotation_euler = (rs.uniform(-.3, .3), rs.uniform(-.3, .3), rs.uniform(0, 6))
                obs.append(o)
    return group(obs, 'pyramid')


def macaron(col='#d98a9a'):
    m = M.plain(col, .6, sss=.2)
    return group([lathe([(0, 0), (.017, 0), (.020, .003), (.0205, .006), (.019, .006)], m, 32), lathe([(.019, .006), (.0208, .0075), (.0200, .009), (.0208, .0105), (.019, .012)], M.plain(col, .9), 32,
                 fn=lambda V, th, p: V + .0006 * np.sin(th * 23)[None, :, None] * np.array([1, 1, 0])), lathe([(.018, .011), (.0192, .013), (.018, .015)], CREAM(), 32),
                  lathe([(.019, .0145), (.0208, .0155), (.0205, .018), (.016, .0245), (.008, .027), (0, .0275)], m, 32, angle=60)], 'macaron')


def croissant(mat=None, s=1.0):
    def f():
        m = M.crust('#c8792c', '#5a2408', .35)
        n, k = 120, 28
        t = np.linspace(-1, 1, n)
        a = t * 1.35
        P = np.stack([.070 * np.sin(a), .052 * (np.cos(a) - 1) * 1.0, 0 * t], 1)
        th = np.linspace(0, TAU, k, endpoint=False)
        seg = np.abs(((t * 4.0 + .5) % 1) - .5) * 2
        r = (.029 * (1 - np.abs(t) ** 1.7) ** .8 + .004) * (.80 + .24 * seg ** .6)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        A = np.cross(T, [0, 0, 1.0])
        V = P[:, None] + A[:, None] * (r[:, None] * np.cos(th))[..., None] + np.array([0, 0, 1.0]) * (r[:, None] * np.sin(th) * .86 + .024)[..., None]
        ln = .0008 * np.sin(np.arange(n)[:, None] * 1.9 + th[None] * 3)
        V[..., 2] += ln
        return mesh('croissant', V.reshape(-1, 3), grid_faces(k, n, wrap_u=True), m, 180)
    o = proto('croissant', f)
    o.scale = (s,) * 3
    return o


def loaf(kind='boule', seed=0):
    def f():
        m = M.crust('#b8702c', '#4a1e08', .6, .6)
        fl = M.plain('#e8d8b8', .95)
        if kind == 'boule':
            o = lathe([(0, 0), (.09, .002), (.112, .03), (.105, .065), (.07, .096), (.03, .108), (0, .110)], m, 64, smooth_pts=40, angle=180, fn=lambda V, th, p: V + (.005 * np.sin(th * 3 + 1) * np.sin(p[:, 1:2] * 30))[..., None])
            sl = [tube(spline([(-.06, y, .092 - abs(y) * .5), (0, y - .006, .107 - abs(y) * .45), (.06, y, .092 - abs(y) * .5)], 20), .0050, fl, radii=[.2, 1, .2]) for y in (-.035, 0, .035)]
            return group([o] + sl, 'loaf')
        l = .56 if kind == 'baguette' else .26
        r = .031 if kind == 'baguette' else .055
        t = np.linspace(-1, 1, 90)
        rr = r * (1 - np.abs(t) ** 4) ** .5 + .002
        th = np.linspace(0, TAU, 28, endpoint=False)
        cut = np.exp(-((((t[:, None] * (6 if kind == 'baguette' else 3) + np.cos(th)[None] * .5) % 1) - .5) / .16) ** 2) * np.clip(np.sin(th), 0, 1)[None]
        R = rr[:, None] * (1 - .16 * cut)
        V = np.stack([np.repeat((t * l / 2)[:, None], 28, 1), R * np.cos(th), R * np.sin(th) * .85 + r * .8], -1)
        return mesh('loaf', V.reshape(-1, 3), grid_faces(28, 90, wrap_u=True), m, 180)
    return proto(('loaf', kind), f)


def cake(kind='victoria', r=.11, h=.09, seed=0):
    """kind: victoria, chocolate, wedding, christmas, tart, bundt, log."""
    rs = np.random.RandomState(seed)
    obs = []
    if kind == 'tart':
        obs.append(lathe([(0, 0), (r * .9, 0), (r, .028), (r * .97, .030), (r * .93, .022), (0, .021)], M.crust('#d09a50', '#8a5420'), 64, fn=lambda V, th, p: V * rad(1 + .025 * np.cos(28 * th)[None] * (p[:, 1:2] > .01), p)))
        b = ball(.0115, M.lacquer('#a5101c', .06), seg=14)
        for i in range(int((r / .0115) ** 2 * .72)):
            q = r * .88 * math.sqrt((i + .5) / ((r / .0115) ** 2 * .72))
            a = i * 2.39996
            obs.append(dup(b, (q * math.cos(a), q * math.sin(a), .030)))
        remove(b)
        return group(obs, 'tart')
    if kind == 'bundt':
        o = lathe([(.018, .01), (.022, h), (r * .45, h * 1.12), (r * .8, h * .9), (r, h * .4), (r * .95, 0), (.02, 0)], M.crust('#a8642c', '#5a2a10', .5), 80, smooth_pts=40, angle=180,
                  fn=lambda V, th, p: V * rad(1 + .07 * np.cos(9 * th + p[:, 1:2] * 14) * np.clip((p[:, 0:1] - .03) / .04, 0, 1), p))
        s = lathe([(.020, h * 1.02), (r * .45, h * 1.17), (r * .82, h * .94), (r * .93, h * .72)], M.plain('#f6f1e8', .3, coat=.5, sss=.3), 80, smooth_pts=24, angle=180,
                  fn=lambda V, th, p: V * rad(1 + .07 * np.cos(9 * th + p[:, 1:2] * 14) * np.clip((p[:, 0:1] - .03) / .04, 0, 1), p) - (np.clip(p[:, 0:1] / r - .7, 0, 1) * .12 * (1 + np.sin(5 * th + 1) + .5 * np.sin(11 * th))[None])[..., None] * np.array([0, 0, 1]))
        return group([o, s], 'bundt')
    if kind == 'log':
        L = .30
        m = M.N('bark')
        v = m.noise(m.coord('Object', (3, 30, 30)), 4, 4)
        m.set(base=m.mix(v, '#1c0b05', '#4a2411'), rough=.4, coat=.2)
        m.bump(v, .9, .008)
        o = lathe([(0, 0), (.044, 0), (.047, .004), (.047, L - .004), (.044, L), (0, L)], m.m, 48)
        o.rotation_euler = (0, pi / 2, 0)
        o.location = (-L / 2, 0, .046)
        t = np.linspace(0, TAU * 2.6, 60)
        sp = [tube(np.stack([0 * t + sx * (L / 2 + .0005), .0165 * t / TAU * np.cos(t), .046 + .0165 * t / TAU * np.sin(t)], 1), .0026, CREAM()) for sx in (-1, 1)]
        from .green import holly
        ho = holly(.05, seed)
        ho.location = (.03, -.036, .092)
        ho.rotation_euler = (-.8, 0, 0)
        sn = sheet(lambda U, V: ((U - .5) * L * .94, .030 * np.sin((V - .5) * 2.2), .047 + .0485 * np.cos((V - .5) * 2.2) + .001 * noise1(U * 30 + V * 9, 2)), 50, 14, M.plain('#f7f4ee', .9), thick=.0015)
        return group([o, sn, ho] + sp, 'log')
    tiers = {'victoria': 1, 'chocolate': 1, 'christmas': 1, 'wedding': 3}[kind]
    z = 0
    for i in range(tiers):
        R = r * (1 - .28 * i)
        ic = {'victoria': M.crust('#dca65c', '#a86a2c', .8), 'chocolate': M.chocolate('#200c06', .15), 'christmas': M.plain('#f7f3ea', .45, sss=.3, coat=.15), 'wedding': M.plain('#f4ece0', .4, sss=.3, coat=.2)}[kind]
        if kind == 'victoria':
            obs += [lathe([(0, 0), (R, 0), (R * 1.01, .01), (R, h * .40), (0, h * .40)], ic, 64), lathe([(0, h * .40), (R * 1.0, h * .40), (R * 1.02, h * .45), (R * .98, h * .50)], M.lacquer('#8e0f18', .1), 64, fn=lambda V, th, p: V + (.002 * np.sin(th * 13))[None, :, None] * np.array([1, 1, 0])),
                    lathe([(R * .98, h * .47), (R * 1.03, h * .53), (R * .98, h * .60)], CREAM(), 64), lathe([(0, h * .58), (R, h * .58), (R * 1.01, h * .64), (R * .97, h * .97), (R * .85, h), (0, h * 1.02)], ic, 64),
                    lathe([(R * .93, h * .99), (R * .84, h * 1.012), (0, h * 1.028)], M.plain('#f8f4ec', .95), 40)]
        else:
            obs.append(lathe([(0, z), (R, z), (R, z + h - .010), (R * .985, z + h - .003), (R * .95, z + h), (0, z + h)], ic, 72))
            b = ball(.006, ic, seg=12)
            n = int(TAU * R / .0125)
            for q in range(n):
                a = TAU * q / n
                obs.append(dup(b, (R * math.cos(a), R * math.sin(a), z + .003)))
                if kind != 'chocolate':
                    obs.append(dup(b, (R * .95 * math.cos(a), R * .95 * math.sin(a), z + h)))
            remove(b)
        z += h
    if kind == 'chocolate':
        from .green import rosette, petal
        for i in range(10):
            a = TAU * i / 10
            s = lathe([(0, 0), (.013, 0), (.011, .008), (.005, .016), (0, .021)], CREAM(), 24, fn=lambda V, th, p: V * rad(1 + .14 * np.cos(6 * th + p[:, 1:2] * 200), p))
            s.location = (r * .78 * math.cos(a), r * .78 * math.sin(a), h)
            c = ball(.0085, M.lacquer('#9a0c18', .05), (r * .78 * math.cos(a), r * .78 * math.sin(a), h + .024), 16)
            obs += [s, c]
        for i in range(60):
            obs.append(place(box(.002, .022, .010, M.chocolate('#2a1109'), 0), (rs.normal(0, r * .28), rs.normal(0, r * .28), h + rs.uniform(0, .012)), (rs.uniform(-40, 40), rs.uniform(-60, 60), rs.uniform(0, 360))))
    if kind == 'christmas':
        obs.append(lathe([(r * 1.003, h * .30), (r * 1.008, h * .32), (r * 1.008, h * .62), (r * 1.003, h * .64)], M.satin('#9a0c18'), 72))
        from .green import holly
        g = holly(.075, seed)
        g.location = (0, -.01, h + .012)
        g.rotation_euler = (-1.0, 0, 0)
        obs.append(g)
    if kind == 'wedding':
        from .green import rose
        for i in range(9):
            o = rose(rs.uniform(.022, .032), ['#e9c9c0', '#f3e6da', '#c9808a'][i % 3])
            a = -pi / 2 + rs.uniform(-1, 1)
            t = i // 3
            R = r * (1 - .28 * t)
            o.location = (R * .92 * math.cos(a), R * .92 * math.sin(a), h * (t + 1) + .006)
            o.rotation_euler = (rs.uniform(.3, .9), rs.uniform(-.4, .4), 0)
            obs.append(o)
    return group(obs, 'cake')


def cake_stand(r=.13, h=.12, mat=None, dome=False):
    mat = mat or M.ceramic('#f4efe6')
    obs = [lathe([(0, 0), (r * .52, 0), (r * .54, .006), (r * .30, .020), (r * .11, .045), (r * .10, h * .55), (r * .16, h * .8), (r * .36, h * .93), (r * .97, h - .006), (r, h - .001), (r * .985, h + .003), (r * .95, h), (0, h)], mat, 72, angle=50)]
    if dome:
        obs.append(nodepth(lathe([(r * .88, h + .002), (r * .88, h + .11), (r * .80, h + .155), (r * .5, h + .188), (.012, h + .200), (.010, h + .205), (.018, h + .218), (.012, h + .232), (0, h + .234)], M.pane('#f4fbff', .06), 56, angle=60)))
    return group(obs, 'stand')


def tiered(levels=3, r=.16, gap=.15, mat=None, rod=None, items=None, seed=0):
    """Afternoon-tea stand; items(rs, level) -> object."""
    mat = mat or M.ceramic('#f4efe6')
    rod = rod or M.metal('gold', .15)
    rs = np.random.RandomState(seed)
    obs = [tube([(0, 0, 0), (0, 0, gap * levels + .02)], .004, rod, seg=8)]
    t = np.linspace(0, TAU, 24, endpoint=False)
    obs.append(tube(np.stack([.022 * np.cos(t), 0 * t, gap * levels + .04 + .022 * np.sin(t)], 1), .003, rod, cyclic=True))
    from .home import plate
    for l in range(levels):
        R = r * (1 - .20 * l)
        p = plate(R, mat, rod)
        z = .02 + gap * l
        p.location = (0, 0, z)
        obs.append(p)
        if items:
            n = int(TAU * R * .68 / .052)
            for i in range(n):
                o = items(rs, l)
                a = TAU * i / n + rs.uniform(-.1, .1)
                o.location = (R * .64 * math.cos(a), R * .64 * math.sin(a), z + .010)
                o.rotation_euler = (0, 0, a + rs.uniform(-.4, .4))
                obs.append(o)
    obs.append(lathe([(0, 0), (.05, 0), (.05, .004), (.01, .018), (0, .018)], rod, 32))
    return group(obs, 'tiered')


def cupcake(col='#f0d9c8', sprinkle='#a5101c', seed=0):
    def f():
        fl = lambda V, th, p: V * rad(1 + .05 * np.cos(22 * th)[None], p)
        c = lathe([(0, 0), (.021, 0), (.029, .030)], M.paper('#7a1a1f', .6), 88, fn=fl)
        t = np.linspace(0, TAU * 3.4, 90)
        r = .021 * (1 - t / (TAU * 3.7))
        sw = tube(np.stack([r * np.cos(t), r * np.sin(t), .032 + .0072 * t / TAU * 1.3], 1), .0088, M.plain(col, .5, sss=.3), radii=[1, .9, .7, .3], seg=10)
        return group([c, sw, ball(.0065, M.lacquer(sprinkle, .08), (0, 0, .066), 14)], 'cup')
    return proto(('cupcake', col, sprinkle), f)


def gingerbread_man():
    def f():
        a = np.linspace(0, TAU, 28, endpoint=False)
        from .. import sdf
        c = sdf.cone
        P = [sdf.ell((0, 0, .105), (.022, .006, .022)), c((0, 0, .072), (0, 0, .045), .017, .018), c((-.012, 0, .070), (-.036, 0, .078), .009, .0095), c((.012, 0, .070), (.036, 0, .078), .009, .0095),
             c((-.009, 0, .040), (-.018, 0, .012), .0105, .0105), c((.009, 0, .040), (.018, 0, .012), .0105, .0105)]
        o = sdf.build(P, .010, .0020, M.crust('#b06a2c', '#7a3f14', .7), 'gb')
        o.scale = (1, .32, 1)
        ic = M.plain('#fbf7ee', .4, coat=.3)
        y = -.0062
        L = [[(-.007, y, .100), (-.003, y - .0004, .0965), (.003, y - .0004, .0965), (.007, y, .100)], [(-.044, y, .070), (-.040, y, .076), (-.044, y, .080), (-.040, y, .086)], [(.044, y, .070), (.040, y, .076), (.044, y, .080), (.040, y, .086)],
             [(-.028, y, .014), (-.022, y, .018), (-.018, y, .013), (-.010, y, .018)], [(.028, y, .014), (.022, y, .018), (.018, y, .013), (.010, y, .018)]]
        ob = [o, tubes(L, .0013, ic)]
        for x, z in ((-.007, .110), (.007, .110), (0, .074), (0, .062), (0, .050)):
            ob.append(ball(.0022 if z > .1 else .003, ic if z > .1 else M.lacquer('#a5101c'), (x, y, z), 10))
        return group(ob, 'gb')
    return proto('gingerbread', f)


def gingerbread_house(s=1.0, seed=0):
    g = M.crust('#a8622a', '#6e3712', .75)
    ic = M.plain('#fbf7ee', .45, coat=.3, sss=.2)
    w, d, h = .26, .22, .17
    R = .15
    front = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + R), (-w / 2, h)]
    obs = []
    for y in (-d / 2, d / 2):
        s_ = shape([front], .012, g, .002)
        s_.location = (0, y, 0)
        obs.append(s_)
    obs += [box(.012, d, h, g, .002, loc=(x, 0, 0)) for x in (-w / 2, w / 2)]
    L = math.hypot(w / 2 + .03, R * (w / 2 + .03) / (w / 2))
    a = math.degrees(math.atan2(R, w / 2))
    for sg in (-1, 1):
        r = box(L, d + .06, .012, g, .003, base=False)
        r.location = (sg * (w / 4 + .015), 0, h + R / 2 - .012)
        r.rotation_euler = (0, sg * math.radians(a), 0)
        obs.append(r)
        sn = box(L * .99, d + .064, .008, ic, .004, 3, base=False)
        sn.location = (sg * (w / 4 + .017), 0, h + R / 2 + .000)
        sn.rotation_euler = r.rotation_euler
        obs.append(sn)
        for i in range(4):
            for j in range(4):
                k = ball(.010, M.lacquer(['#a5101c', '#0f5a34', '#d9a441', '#e9e2d0'][(i + j) % 4], .08), seg=14, scale=(1, 1, .5))
                t = (i + .6) / 4.2
                k.location = (sg * (w / 2 + .03) * t, -d / 2 - .01 + (j + .3) * d / 3.4, h + R - R * t * (w / 2 + .03) / (w / 2) + .010)
                k.rotation_euler = r.rotation_euler
                obs.append(k)
    y = -d / 2 - .009
    dr = box(.052, .004, .085, M.crust('#5a2c10', '#3a1808', .8), .002, loc=(0, y + .002, 0))
    obs.append(dr)
    zig = lambda x0, z0, x1, z1, n=14: spline([(x0 + (x1 - x0) * i / n + (0 if z0 != z1 else 0), y, z0 + (z1 - z0) * i / n + (.004 if i % 2 else -.002)) for i in range(n + 1)], 50)
    ln = [zig(-w / 2, h, 0, h + R), zig(0, h + R, w / 2, h), zig(-w / 2, .004, -.03, .004, 8), zig(.03, .004, w / 2, .004, 8), [(-.028, y, 0), (-.028, y, .088), (0, y, .102), (.028, y, .088), (.028, y, 0)]]
    warm = M.emit('#ffb45a', 5)
    for x in (-.078, .078):
        obs.append(box(.044, .003, .050, warm, 0, loc=(x, y + .004, .062)))
        ln += [[(x - .024, y, .060), (x + .024, y, .060), (x + .024, y, .114), (x - .024, y, .114), (x - .024, y, .060)], [(x, y, .06), (x, y, .114)], [(x - .024, y, .087), (x + .024, y, .087)]]
    obs.append(tubes(ln, .0032, ic, seg=6))
    obs.append(lathe([(0, 0), (.022, 0), (.022, .003), (0, .003)], warm, 24))
    obs[-1].rotation_euler = (pi / 2, 0, 0)
    obs[-1].location = (0, y + .003, h + .055)
    obs.append(box(.045, .045, .12, g, .003, loc=(.075, .02, h + .05)))
    obs.append(box(.055, .055, .018, ic, .007, 3, loc=(.075, .02, h + .165)))
    # icicles
    for i in range(18):
        t = i / 17 * 2 - 1
        x = t * (w / 2 + .03)
        obs.append(place(lathe([(0, -.024 - .012 * (i % 3)), (.003, -.008), (.0055, .004)], ic, 10), (x, -d / 2 - .030, h + R - abs(t) * R * (w / 2 + .03) / (w / 2) - .004)))
    return place(group(obs, 'gbh'), scale=s)


def cheese(kind='wheel', seed=0):
    rs = np.random.RandomState(seed)
    if kind == 'wheel':
        m = M.crust('#c9a45a', '#8a6a34', .8, .4)
        return lathe([(0, 0), (.14, 0), (.15, .012), (.152, .05), (.148, .085), (.138, .095), (0, .095)], m, 64)
    if kind == 'cloth':
        m = M.linen('#b8a888')
        return lathe([(0, 0), (.09, 0), (.098, .01), (.100, .10), (.095, .15), (.085, .16), (0, .162)], m, 56)
    if kind == 'red':
        return lathe([(0, 0), (.05, 0), (.085, .02), (.095, .055), (.085, .09), (.05, .11), (0, .112)], M.lacquer('#8a0f12', .25), 56, smooth_pts=40, angle=180)
    if kind == 'blue':
        n = M.N('stilton')
        v = n.noise(n.coord('Object'), 26, 6, .65, 1.5)
        n.set(base=n.ramp(v, [(.36, '#2c4a58'), (.43, '#8fa396'), (.50, '#efe2bf'), (.8, '#f3e8cc')]), rough=.6, sss=.15, sss_scale=.01)
        a = np.linspace(0, pi * 1.35, 30)
        poly = [(0, 0)] + [(.095 * math.cos(t), .095 * math.sin(t)) for t in a]
        r = loft([[(x, y, 0) for x, y in poly], [(x, y, .15) for x, y in poly]], n.m, 'b', angle=30)
        c = loft([[(.0965 * math.cos(t), .0965 * math.sin(t), 0) for t in a], [(.0965 * math.cos(t), .0965 * math.sin(t), .151) for t in a]], M.crust('#a08a62', '#6a5636', .9), 'rind', False, False)
        g = group([r, c], 'blue')
        g.rotation_euler = (0, 0, math.radians(20))
        return g
    if kind == 'wedge':
        c = M.plain('#e8b84a', .45, sss=.3)
        poly = [(0, 0), (.13, -.032), (.134, 0), (.13, .032)]
        o = loft([[(x, y, 0) for x, y in poly], [(x, y, .062) for x, y in poly]], c, 'w', angle=20)
        o.rotation_euler = (0, 0, math.radians(200 + rs.uniform(-20, 20)))
        return o
    return lathe([(0, 0), (.055, 0), (.060, .005), (.060, .026), (.055, .032), (0, .033)], M.plain('#efe8d8', .9), 48)     # brie


def jar(r=.034, h=.085, fill='#8a1a14', lid=None, cloth=None, label=True):
    def f():
        g = M.lacquer(fill, .04)
        ob = [lathe([(0, 0), (r * .92, 0), (r, .005), (r, h * .80), (r * .86, h * .90), (r * .84, h * .93), (0, h * .93)], g, 40)]
        ob.append(lathe([(r * .88, h * .90), (r * .92, h * .91), (r * .92, h * .99), (r * .88, h), (0, h * 1.0)], lid or M.metal('gold', .25), 40))
        if cloth:
            ob.append(lathe([(0, h * 1.012), (r * .90, h * 1.012), (r * .98, h * .96), (r * .95, h * .90), (r * 1.25, h * .80)], cloth, 48, fn=lambda V, th, p: V * rad(1 + .06 * np.cos(9 * th) * (p[:, 1:2] < h * .9), p)))
        if label:
            a = np.linspace(-1, 1, 14)
            ob.append(loft([[(r * 1.01 * math.sin(q), -r * 1.01 * math.cos(q), h * z) for q in a] for z in (.2, .62)], M.paper('#f1e8d2'), 'l', False, False))
            ob.append(loft([[(r * 1.02 * math.sin(q), -r * 1.02 * math.cos(q), h * z) for q in a * .7] for z in (.40, .47)], M.plain('#3a1a10'), 'l', False, False))
        return group(ob, 'jar')
    return proto(('jar', r, h, fill, getattr(cloth, 'name', None), getattr(lid, 'name', None)), f)


def tin(r=.045, h=.13, mat=None, band=None, lid=None, label=None, sq=False):
    """Tea caddy, round or square, with printed label panel."""
    mat = mat or M.lacquer('#123a34', .15)
    lid = lid or M.metal('gold', .22)
    n = 4 if sq else 56
    k = math.sqrt(2) if sq else 1
    ob = []
    b = lathe([(0, 0), (r * k * .98, 0), (r * k, .003), (r * k, h * .80), (r * k * .98, h * .81)], mat, n, angle=30)
    l = lathe([(r * k * 1.0, h * .80), (r * k * 1.03, h * .805), (r * k * 1.03, h * .92), (r * k * .99, h * .94), (r * k * .45, h * .955), (r * k * .42, h * .985), (r * k * .22, h), (0, h * 1.0)], lid, n, angle=30)
    if sq:
        for o in (b, l):
            o.rotation_euler = (0, 0, pi / 4)
            m = o.modifiers.new('b', 'BEVEL')
            m.width = .004
            m.segments = 2
    ob += [b, l]
    lab = label or M.paper('#f0e6cc', .6)
    ink = M.plain('#2a1a10', .6)
    g = M.metal('gold', .25)
    if sq:
        ob += [box(r * 1.35, .001, h * .5, lab, 0, loc=(0, -r - .0008, h * .16)), box(r * 1.2, .001, h * .44, mat, 0, loc=(0, -r - .0012, h * .19)), box(r * 1.12, .001, h * .40, lab, 0, loc=(0, -r - .0016, h * .21)),
               box(r * .8, .001, h * .045, ink, 0, loc=(0, -r - .002, h * .47)), box(r * .55, .001, h * .02, g, 0, loc=(0, -r - .002, h * .40)), ball(r * .2, g, (0, -r - .001, h * .31), 20, scale=(1, .08, 1))]
    else:
        a = np.linspace(-.95, .95, 20)
        for z0, z1, q, m, o in ((.16, .66, 1, lab, 1.006), (.47, .53, .62, ink, 1.012), (.40, .425, .45, g, 1.012), (.20, .215, .9, g, 1.012), (.61, .625, .9, g, 1.012)):
            ob.append(loft([[(r * o * math.sin(t), -r * o * math.cos(t), h * z) for t in a * q] for z in (z0, z1)], m, 'lab', False, False))
        ob.append(place(ball(1, g, seg=16), (0, -r * 1.008, h * .31), (0, 0, 0), (r * .2, .001, r * .2)))
    if band:
        ob.append(lathe([(r * k * 1.001, h * .04), (r * k * 1.01, h * .045), (r * k * 1.01, h * .09), (r * k * 1.001, h * .095)], band, n))
        if sq:
            ob[-1].rotation_euler = (0, 0, pi / 4)
    return group(ob, 'tin')


def basket(w=.46, d=.30, h=.20, mat=None, lid=True, handle=False, straps=None, lid_open=62):
    """Woven wicker hamper with real over-under weave on the visible sides."""
    mat = mat or M.wicker('#9a6a34')
    obs = [box(w - .012, d - .012, h, M.wicker('#4a2e14'), .02, 3)]
    per = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    n = 56
    sx = np.linspace(0, 1, 160)
    rows = int(h / .0105)
    paths = []
    for r in range(rows):
        z = .006 + r * (h - .012) / (rows - 1)
        s = np.linspace(-w / 2, w / 2, 170)
        y = -d / 2 - .002 - .0046 * np.sin(s * pi / .024 + pi * (r % 2))
        side = np.linspace(-d / 2, d / 2, 60)
        L = np.concatenate([np.stack([-w / 2 - .002 - .0046 * np.sin(side[::-1] * pi / .024 + pi * (r % 2)), side[::-1], 0 * side], 1), np.stack([s, y, 0 * s], 1),
                            np.stack([w / 2 + .002 + .0046 * np.sin(side * pi / .024 + pi * (r % 2)), side, 0 * side], 1)])
        L[:, 2] = z + .0012 * noise1(np.arange(len(L)) * .2, r)
        paths.append(L)
    obs.append(tubes(paths, .0050, mat))
    st = [[(x, -d / 2 - .0035, 0), (x, -d / 2 - .0035, h)] for x in np.arange(-w / 2 + .012, w / 2, .024)]
    obs.append(tubes(st, .0042, mat))
    t = np.linspace(0, 1, 60)
    for z in (.004, h):
        P = np.array([[-w / 2, d / 2, z], [-w / 2, -d / 2, z], [w / 2, -d / 2, z], [w / 2, d / 2, z]])
        from .soft import rope
        for i in range(3):
            obs.append(rope([P[i], (P[i] + P[i + 1]) / 2, P[i + 1]], .011, mat, 10 if i != 1 else 16))
    if lid:
        L = []
        rw = int(d / .0105)
        for r in range(rw):
            y = r * d / (rw - 1)
            s = np.linspace(-w / 2, w / 2, 170)
            L.append(np.stack([s, 0 * s - .0046 * np.sin(s * pi / .024 + pi * (r % 2)), 0 * s + y], 1))
        lb = tubes(L, .0050, mat)
        fr = tube([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, d), (-w / 2, 0, d)], .009, mat, cyclic=True, seg=8)
        bk = box(w, .004, d, M.linen('#e8dcc4'), 0, loc=(0, .006, 0))
        e = group([lb, fr, bk], 'lid')
        e.location = (0, d / 2 - .01, h)
        e.rotation_euler = (math.radians(-(90 - lid_open)) if False else math.radians(-18), 0, 0)
        obs.append(e)
    if handle:
        t = np.linspace(0, pi, 40)
        obs.append(rope(np.stack([w * .5 * np.cos(t), 0 * t, h * .6 + .24 * np.sin(t)], 1)[::4], .012, mat, 22))
    if straps:
        for x in (-w * .28, w * .28):
            obs.append(box(.024, .004, h, straps, .001, loc=(x, -d / 2 - .014, 0)))
            obs.append(box(.030, .006, .022, M.metal('brass'), .003, loc=(x, -d / 2 - .017, h * .55)))
    return group(obs, 'basket')


def fruit(kind='orange'):
    def f():
        if kind == 'orange':
            n = M.N('orange')
            v = n.voronoi(n.coord('Object'), 260)
            n.set(base=M.srgb('#e0780f'), rough=.4, coat=.25, sss=.1, sss_scale=.01)
            n.bump(v, .35, .001)
            return group([ball(.036, n.m, (0, 0, 0), 32, scale=(1, 1, .95)), ball(.004, M.plain('#3a5a1c'), (0, 0, .0345), 8)], 'o')
        if kind == 'apple':
            o = lathe([(0, .012), (.010, .006), (.024, .002), (.036, .024), (.037, .044), (.026, .062), (.012, .064), (.003, .056), (0, .055)], M.lacquer('#8a1016', .15), 40, smooth_pts=40, angle=180)
            return group([o, tube([(0, 0, .056), (.004, 0, .078)], .0016, M.wood('dark'))], 'a')
        if kind == 'pear':
            return group([lathe([(0, .004), (.02, 0), (.036, .022), (.034, .048), (.020, .072), (.013, .092), (.006, .100), (0, .101)], M.plain('#a8a03a', .4, coat=.3), 40, smooth_pts=40, angle=180), tube([(0, 0, .098), (.006, 0, .122)], .0016, M.wood('dark'))], 'p')
        rs = np.random.RandomState(1)                                    # grapes
        b = ball(.0115, M.lacquer('#2a0f24', .12), seg=16)
        ob = []
        for i in range(44):
            t = i / 44
            r = .038 * (1 - t) ** .6
            a = i * 2.4
            ob.append(dup(b, (r * math.cos(a) * rs.uniform(.6, 1), -.01 + r * math.sin(a) * .7, -t * .11)))
        remove(b)
        ob.append(tube([(0, 0, 0), (.004, 0, .03)], .002, M.wood('oak', 4)))
        return group(ob, 'g')
    return proto(('fruit', kind), f)


def candy_cane(h=.3, r=.012, seed=0):
    def f():
        n = M.N('cane')
        s = n.node('SeparateXYZ')
        n.link(n.coord('UV'), s.inputs[0])
        m = n.rng(n.math('PINGPONG', n.math('ADD', n.math('MULTIPLY', s.outputs[1], 11), s.outputs[0]), .5), .22, .26, 0, 1)
        n.set(base=n.mix(m, '#f6f1e8', '#a50f1a'), rough=.12, coat=.7)
        t = np.linspace(0, pi * 1.1, 24)
        P = np.vstack([np.stack([0 * np.linspace(0, 1, 20), 0 * np.linspace(0, 1, 20), np.linspace(0, .72, 20)], 1), np.stack([.16 - .16 * np.cos(t), 0 * t, .74 + .16 * np.sin(t)], 1)]) * h
        P = spline(P, 90)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        A = np.array([0, 1.0, 0])
        B = np.cross(T, A)
        a = np.linspace(0, TAU, 20)
        V = P[:, None] + r * (np.cos(a)[None, :, None] * A + np.sin(a)[None, :, None] * B[:, None])
        uv = np.stack([np.tile(a / TAU, 90), np.repeat(np.linspace(0, 1, 90), 20)], 1)
        o = mesh('cane', V.reshape(-1, 3), grid_faces(20, 90), n.m, 180, uv)
        return group([o, ball(r * .98, M.plain('#f6f1e8', .2), P[0], 16), ball(r * .98, M.plain('#a50f1a', .2), P[-1], 16)], 'cane')
    return proto(('cane', h, r), f)
