"""Perfume bottles, watches, violins, gramophone, stationery, cut-paper London, neon, imported sample models."""
import os
from ..core import *
from .. import mats as M
from .home import proto, clock

_cache = {}
G = lambda: M.metal('gold', .15)


def perfume(kind=0, liquid='#e8a860', cap=None, h=.12, glass=None):
    """Crystal flacons: 0 faceted block, 1 sphere, 2 tall column, 3 fan, 4 bee-hive, 5 atomiser."""
    cap = cap or G()
    gl = glass or M.glass('#ffffff', 0, 1.48)
    lq = M.glass(liquid, 0, 1.36)
    ob = []
    k = h / .12
    if kind == 0:
        ob += [box(.070, .036, .080, gl, .010, 1), box(.054, .022, .056, lq, .003, 1, loc=(0, 0, .010)), cyl(.010, .012, cap, .001, 24, loc=(0, 0, .080)), box(.034, .034, .030, cap, .006, 1, loc=(0, 0, .092))]
    elif kind == 1:
        ob += [lathe([(0, 0), (.020, 0), (.036, .014), (.043, .038), (.036, .062), (.016, .076), (.011, .080), (0, .080)], gl, 48, smooth_pts=50, angle=60), lathe([(0, .008), (.018, .008), (.031, .018), (.0365, .038), (.034, .050), (0, .050)], lq, 40, smooth_pts=30, angle=60),
               lathe([(.011, .080), (.013, .082), (.013, .088), (.008, .090), (.020, .104), (.021, .112), (.012, .124), (0, .126)], cap, 32, angle=50)]
    elif kind == 2:
        ob += [lathe([(0, 0), (.022, 0), (.022, .095), (.018, .100), (0, .100)], gl, 12, angle=5), lathe([(0, .008), (.017, .008), (.017, .078), (0, .078)], lq, 12, angle=5), lathe([(.012, .100), (.013, .104), (.018, .106), (.018, .140), (.015, .144), (0, .145)], cap, 32, angle=30)]
    elif kind == 3:
        a = np.linspace(-1.0, 1.0, 13)
        poly = [(-.016, 0), (.016, 0)] + [(.066 * math.sin(t) * -1 * -1, .018 + .062 * math.cos(t)) for t in a[::-1]]
        for m, s, d in ((gl, 1, .032), (lq, .80, .016)):
            e = shape([[(x * s, z * s + .008 * (1 - s) * 10) for x, z in poly]], d, m, .003)
            ob.append(e)
        ob += [cyl(.009, .010, cap, .001, 20, loc=(0, 0, .080)), lathe([(0, .088), (.012, .090), (.017, .100), (.009, .112), (.004, .126), (0, .128)], gl, 8, angle=5)]
    elif kind == 4:
        z = np.linspace(0, .075, 60)
        r = (.030 + .008 * np.sin(z / .075 * pi)) * (1 + .045 * np.abs(np.sin(z / .075 * pi * 6))) * np.interp(z, [0, .055, .075], [1, 1, .45])
        ob += [lathe(np.vstack([[0, 0], np.stack([r, z], 1), [0, .075]]), gl, 48, angle=30), lathe([(0, .006), (.028, .006), (.030, .046), (0, .046)], lq, 40), lathe([(.012, .075), (.014, .078), (.010, .082), (.018, .092), (.013, .106), (0, .110)], cap, 28, smooth_pts=20)]
    else:
        ob += [lathe([(0, 0), (.026, 0), (.030, .006), (.016, .016), (.034, .040), (.036, .056), (.014, .076), (.010, .082), (0, .082)], gl, 48, smooth_pts=50, angle=60), lathe([(0, .026), (.024, .030), (.031, .046), (.030, .056), (0, .056)], lq, 40),
               lathe([(.0105, .080), (.013, .082), (.013, .096), (.006, .104), (0, .105)], cap, 28), tube(spline([(.01, 0, .090), (.040, 0, .094), (.062, -.004, .080), (.070, -.006, .060)], 20), .0024, cap),
               ball(.017, M.velvet('#7a1a2a'), (.072, -.006, .044), 20, scale=(1, 1, 1.25))]
        from .soft import tassel
        t = tassel(.05, M.satin('#7a1a2a'), .007)
        t.location = (.072, -.006, .026)
        ob.append(t)
    # label
    if kind in (0, 2):
        ob.append(box(.030 if kind == 0 else .022, .0008, .018, M.paper('#f3ead8', .5), 0, loc=(0, -.0185 if kind == 0 else -.0225, .032)))
        ob.append(box(.020 if kind == 0 else .014, .0008, .003, G(), 0, loc=(0, -.0192 if kind == 0 else -.0232, .040)))
    return place(group(ob, 'perfume'), scale=k)


def watch(r=.021, strap='#1a1008', case=None, face='#f4efe4', cushion_=None):
    """Wristwatch closed round a small cushion, dial facing -y and up."""
    case = case or G()
    ob = []
    t = np.linspace(-pi / 2 + .42, pi * 1.5 - .42, 50)
    S = np.stack([0 * t, -.030 * np.cos(t - pi / 2) * -1, .036 * np.sin(t - pi / 2)], 1)
    a = np.linspace(-pi + .5, pi - .5, 60)
    w = np.interp(np.abs(a), [0, pi], [.0085, .0100])
    L = [[(sx * w[i], .033 * math.cos(a[i]), .040 * math.sin(a[i])) for i in range(60)] for sx in (-1, 1)]
    st = loft(L, M.leather(strap, .35), 'strap', False, False)
    m = st.modifiers.new('s', 'SOLIDIFY')
    m.thickness = .003
    c = cushion_ or M.velvet('#e6dccb')
    ob += [st, place(ball(1, c, seg=28), (0, 0, 0), (0, 0, 0), (.026, .031, .038))]
    d = clock(r, face, case, roman=False, depth=.009)
    d.location = (0, -.033, 0)
    ob += [d, place(cyl(.0025, .005, case, .0005, 16), (r * 1.08, -.036, 0), (0, 90, 0))]
    g = group(ob, 'w')
    g.rotation_euler = (math.radians(-22), 0, 0)
    return group([g], 'watch')


def violin(l=.60, col='#7a2e0e', bow_=True):
    """Violin standing upright, front facing -y. l = total length; origin at the end button."""
    def f():
        n = M.N('violin')
        g = n.noise(n.coord('Object', (30, 30, 1.2)), 5, 6, .6, .8)
        fl = n.wave(n.coord('Object'), 26, 3, 'Z', 3)
        v = n.noise(n.coord('Object'), 4, 3)
        c = M.srgb(col)
        n.set(base=n.mix(n.rng(g, .35, .7, 0, 1), c, tuple(x * .45 for x in c)), rough=.3, coat=1, coatr=.06)
        n.bump(g, .04, .001)
        vm = n.m
        # half outline (x, z) of the body in body-length units
        hp = [(0, 0), (.15, .008), (.255, .06), (.292, .15), (.285, .235), (.235, .305), (.205, .335), (.222, .345), (.198, .40), (.176, .48), (.186, .555), (.206, .60), (.192, .612), (.205, .65), (.232, .73), (.228, .83), (.165, .93), (.07, .985), (0, 1.0)]
        H = spline(hp, 90)
        out = np.vstack([H, (H * [-1, 1])[::-1][1:-1]]) * .355
        ob = []
        N_ = len(out)
        c0 = np.array([0, .18])
        rings = []
        for s, y in ((0, -.030), (.35, -.0295), (.7, -.026), (.90, -.0205), (.985, -.018), (1.0, -.0165), (.985, -.015), (.955, -.0148), (.955, .0148), (.985, .015), (1.0, .0165), (.985, .018), (.9, .0205), (.7, .025), (.35, .028), (0, .029)):
            q = c0 + (out - c0) * s if s < .9 else out * 1.0 + (c0 - out) / np.linalg.norm(c0 - out, axis=1)[:, None] * (1 - s) * .16
            rings.append(np.stack([q[:, 0], np.full(N_, y), q[:, 1]], 1))
        ob.append(loft(rings, vm, 'body', cap=False, angle=50))
        eb = M.lacquer('#0a0807', .12)
        ob.append(loft([[(-.0115, -.030, .20), (.0115, -.030, .20), (.0105, -.038, .20), (-.0105, -.038, .20)], [(-.0115, -.030, .205), (.0115, -.030, .205), (.0105, -.038, .205), (-.0105, -.038, .205)], [(-.0085, -.022, .475), (.0085, -.022, .475), (.0075, -.028, .475), (-.0075, -.028, .475)]], eb, angle=30))
        ob.append(tube([(0, -.008, .34), (0, -.012, .475), (0, -.010, .50)], .0095, vm, radii=[1.3, 1, .9], seg=12))
        ob.append(box(.020, .024, .055, vm, .004, loc=(0, -.002, .475)))
        t = np.linspace(0, TAU * 1.6, 50)
        ob.append(tube(np.stack([0 * t, -.004 - (.016 - .0018 * t) * np.sin(t) * -1, .556 - (.016 - .0018 * t) * np.cos(t)], 1), .0085, vm, radii=[1, .8, .5], seg=10))
        for i, (s, z) in enumerate(((-1, .490), (1, .500), (-1, .512), (1, .522))):
            ob.append(place(group([lathe([(0, 0), (.003, 0), (.0035, .022), (.006, .026), (.0095, .034), (.006, .044), (0, .045)], eb, 16, squash=.5)], 'peg'), (s * .008, -.002, z), (0, s * 90, 0)))
        ob.append(loft([[(-.006, -.032, .018), (.006, -.032, .018), (.004, -.038, .018), (-.004, -.038, .018)], [(-.015, -.034, .115), (.015, -.034, .115), (.012, -.042, .115), (-.012, -.042, .115)]], eb, angle=30))
        ob.append(box(.036, .004, .020, M.wood('pine', 5), .001, loc=(0, -.040, .148), base=False))
        ob[-1].rotation_euler = (pi / 2 * 0, 0, 0)
        for i in range(4):
            x = (i - 1.5)
            ob.append(tube([(x * .0062, -.043, .112), (x * .0085, -.0505, .150), (x * .0038, -.030, .476), (x * .0025, -.008, .505)], .00055, M.metal('silver'), seg=4))
        for s in (-1, 1):                       # f-holes
            P = spline([(s * .034, .193), (s * .030, .200), (s * .036, .202), (s * .040, .188), (s * .044, .160), (s * .047, .134), (s * .053, .122), (s * .058, .126), (s * .054, .133)], 40)
            y = -.0272
            ob.append(tube([(x, y + .0005 + abs(abs(x) - .034) * .10, z) for x, z in P], .0019, M.plain('#050302', .9), seg=6, radii=[1.6, .8, 1.2, .8, 1.6]))
        ob.append(place(ball(1, eb, seg=20), (-.030, -.036, .020), (0, 0, 0), (.030, .008, .018)))
        return group(ob, 'violin')
    o = proto(('violin', col), f)
    o.scale = (l / .575,) * 3
    if not bow_:
        return o
    b = group([tube(spline([(0, 0, 0), (.004, .012, .33), (0, .004, .70)], 30), .0036, M.wood('mahogany', 3), seg=8), sheet(lambda U, V: ((U - .5) * .008, -.018 + .012 * V * 0, .02 + V * .67), 3, 4, M.plain('#efe8d8', .6)),
               box(.010, .022, .045, M.lacquer('#0a0807'), .002, loc=(0, -.008, .015)), box(.008, .022, .010, M.plain('#efe8d8', .4), .002, loc=(0, -.008, .690))], 'bow')
    b.location = (l * .30, -.02, 0)
    b.rotation_euler = (math.radians(-4), math.radians(-7), .3)
    return group([o, b], 'violinset')


def gramophone(scale=1.0, horn=None):
    ob = [box(.36, .36, .15, M.wood('mahogany', 1.5, .2, .7), .010, 3), box(.40, .40, .022, M.wood('mahogany', 1.5, .2, .7), .008, 3), box(.39, .39, .016, M.wood('mahogany', 1.5, .2, .7), .006, 3, loc=(0, 0, .145)),
          cyl(.150, .012, M.velvet('#1a3a2a'), .002, 64, loc=(0, 0, .163)), lathe([(0, .176), (.146, .176), (.147, .1775), (.146, .179), (.05, .179), (0, .179)], M.lacquer('#0a0a0b', .15), 72), lathe([(0, .1795), (.048, .1795), (.048, .180), (0, .180)], M.paper('#8a1a1a'), 40)]
    hm = horn or M.metal('brass', .14)
    n, k = 60, 72
    t = np.linspace(0, 1, n)
    P = spline([(.10, .17, .20), (.12, .20, .36), (.08, .14, .52), (0, -.02, .60), (-.05, -.20, .66)], n)
    r = .010 + .010 * t + .23 * t ** 4.2
    T_ = np.gradient(P, axis=0)
    T_ /= np.linalg.norm(T_, axis=1)[:, None]
    A = np.cross(T_, [1.0, 0, 0])
    A /= np.linalg.norm(A, axis=1)[:, None]
    B = np.cross(T_, A)
    a = np.linspace(0, TAU, k, endpoint=False)
    R = r[:, None] * (1 + .055 * np.abs(np.cos(a * 4.5)) * np.clip((t[:, None] - .5) * 2, 0, 1))
    V = P[:, None] + A[:, None] * (R * np.cos(a))[..., None] + B[:, None] * (R * np.sin(a))[..., None]
    o = mesh('horn', V.reshape(-1, 3), grid_faces(k, n, wrap_u=True), [hm, M.lacquer('#6a0f16', .15)], 180)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = .003
    m.offset = 1
    m.material_offset = 0
    ob += [o, tube(spline([(.10, .17, .22), (.11, .10, .215), (.09, .0, .205), (.05, -.04, .19)], 20), .009, hm), place(cyl(.024, .012, hm, .002, 28), (.05, -.045, .186)), tube([(.19, -.05, .08), (.235, -.05, .08), (.235, -.05, .02), (.265, -.05, .02)], .005, hm)]
    return place(group(ob, 'gramophone'), scale=scale)


def french_horn(s=1.0):
    m = M.metal('brass', .10)
    t = np.linspace(0, TAU * 2.1, 160)
    ob = [tube(np.stack([(.13 - .004 * t) * np.cos(t), .012 * np.sin(t * .5), (.13 - .004 * t) * np.sin(t)], 1), .0075, m, seg=10)]
    for r in (.06, .085):
        ob.append(tube([(r * math.cos(a), .012, r * math.sin(a)) for a in np.linspace(.3, 5.2, 40)], .006, m, seg=8))
    b = lathe([(.008, 0), (.011, .06), (.022, .11), (.050, .15), (.105, .175), (.125, .180)], m, 64, smooth_pts=50, angle=180)
    b.location = (-.10, -.03, -.06)
    b.rotation_euler = (math.radians(68), math.radians(28), 0)
    ob.append(b)
    for i in range(3):
        ob.append(place(cyl(.013, .05, m, .002, 24), (-.03 + i * .032, -.012, .04), (90, 0, 0)))
    return place(group(ob, 'horn'), scale=s)


def paper_city(w=2.8, h=1.2, seed=0, mat=None, depth=.006, kind='mid'):
    """One layer of a cut-paper London skyline with real holes for windows. kind: landmarks, terrace, mid."""
    rs = np.random.RandomState(seed)
    mat = mat or M.paper('#f1e9da', .85, .25)
    polys, holes = [], []
    R = lambda x0, z0, x1, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]

    def arch(x, z, ww, hh, n=8):
        a = np.linspace(0, pi, n)
        return [(x - ww / 2, z), (x + ww / 2, z)] + [(x + ww / 2 * math.cos(q), z + hh - ww / 2 + ww / 2 * math.sin(q)) for q in a]

    def clocktower(x, H):
        b = H * .085
        polys.append([(x - b, 0), (x + b, 0), (x + b, H * .60), (x + b * 1.16, H * .61), (x + b * 1.16, H * .74), (x + b * .92, H * .75), (x + b * .92, H * .80), (x + b * .62, H * .845), (x + b * .55, H * .88), (x + b * .60, H * .89), (x, H * 1.02),
                      (x - b * .60, H * .89), (x - b * .55, H * .88), (x - b * .62, H * .845), (x - b * .92, H * .80), (x - b * .92, H * .75), (x - b * 1.16, H * .74), (x - b * 1.16, H * .61), (x - b, H * .60)])
        a = np.linspace(0, TAU, 28, endpoint=False)
        r = b * .80
        for k in range(12):
            q0, q1 = TAU * k / 12 + .06, TAU * (k + 1) / 12 - .06
            q = np.linspace(q0, q1, 4)
            holes.append([(x + r * math.cos(t), H * .675 + r * math.sin(t)) for t in q] + [(x + r * .42 * math.cos(t), H * .675 + r * .42 * math.sin(t)) for t in q[::-1]])
        for i in range(9):
            for s in (-.62, -.2, .2, .62):
                holes.append(arch(x + b * s, H * (.05 + i * .060), b * .24, H * .045, 5))
        for s in (-.5, 0, .5):
            holes.append(arch(x + b * s, H * .765, b * .26, H * .028, 5))

    def dome(x, H):
        W = H * .30
        polys.append([(x - W, 0), (x + W, 0), (x + W, H * .34), (x + W * .62, H * .34), (x + W * .62, H * .50), (x + W * .56, H * .52)] + [(x + W * .54 * math.cos(q), H * .54 + W * .80 * math.sin(q)) for q in np.linspace(.05, pi / 2 - .16, 12)] +
                     [(x + W * .085, H * .83), (x + W * .085, H * .90), (x + W * .03, H * .93), (x + W * .012, H * .955), (x + W * .012, H * 1.04), (x - W * .012, H * 1.04), (x - W * .012, H * .955), (x - W * .03, H * .93), (x - W * .085, H * .90), (x - W * .085, H * .83)] +
                     [(x + W * .54 * math.cos(q), H * .54 + W * .80 * math.sin(q)) for q in np.linspace(pi / 2 + .16, pi - .05, 12)] + [(x - W * .56, H * .52), (x - W * .62, H * .50), (x - W * .62, H * .34), (x - W, H * .34)])
        for i in range(9):
            holes.append(arch(x + W * .118 * (i - 4), H * .37, W * .066, H * .10, 6))
        for i in range(8):
            holes.append(arch(x + W * .22 * (i - 3.5), H * .05, W * .11, H * .12, 6))
            holes.append(arch(x + W * .22 * (i - 3.5), H * .20, W * .11, H * .10, 6))
        for i in range(-3, 4):
            q0 = pi / 2 + i * .30
            holes.append([(x + W * .54 * .97 * math.cos(q0 - .03) * .92, H * .54 + W * .80 * math.sin(q0 - .03) * .10 + .02 * H), (x + W * .54 * .97 * math.cos(q0 + .03) * .92, H * .54 + W * .80 * math.sin(q0 + .03) * .10 + .02 * H), (x + W * .54 * math.cos(q0 + .035) * .66, H * .54 + W * .80 * math.sin(q0) * .68), (x + W * .54 * math.cos(q0 - .035) * .66, H * .54 + W * .80 * math.sin(q0) * .68)])

    def bridge(x, H):
        s = H * .52
        b = H * .115
        for sg in (-1, 1):
            c = x + sg * s
            polys.append([(c - b, 0), (c + b, 0), (c + b, H * .74), (c + b * 1.12, H * .75), (c + b * 1.12, H * .80), (c + b * .72, H * .80), (c + b * .62, H * .98 * .92), (c + b * .1, H), (c + b * .02, H * 1.05), (c - b * .02, H * 1.05), (c - b * .1, H), (c - b * .62, H * .98 * .92), (c - b * .72, H * .80), (c - b * 1.12, H * .80), (c - b * 1.12, H * .75), (c - b, H * .74)])
            holes.append(arch(c, H * .03, b * 1.0, H * .22, 10))
            for i in range(4):
                for q in (-.5, 0, .5):
                    holes.append(arch(c + b * q, H * (.31 + .105 * i), b * .26, H * .07, 6))
            t = np.linspace(0, 1, 14)
            e = c + sg * (b + H * .55 * t)
            z = H * (.62 - .50 * np.sin(t * pi / 2))
            polys.append([(a, zz) for a, zz in zip(e, z)] + [(a, zz - H * .035) for a, zz in zip(e[::-1], z[::-1])])
            for i in range(1, 12):
                a = c + sg * (b + H * .55 * i / 12)
                zz = H * (.62 - .50 * math.sin(i / 12 * pi / 2))
                polys.append(R(a - .0035, H * .10, a + .0035, zz))
            polys.append(R(min(c + sg * b * .9, c + sg * (b + H * .60)), H * .075, max(c + sg * b * .9, c + sg * (b + H * .60)), H * .125))
        polys.append(R(x - s + b * .9, H * .60, x + s - b * .9, H * .67))
        for i in range(14):
            a = x - s + b * 1.2 + (2 * s - 2.4 * b) * (i + .5) / 14
            holes.append([(a - .010, H * .615), (a + .010, H * .615), (a, H * .655)])
        polys.append(R(x - s + b * .9, H * .075, x + s - b * .9, H * .115))

    def wheel_(x, H):
        r = H * .47
        c = H * .53
        a = np.linspace(0, TAU, 72, endpoint=False)
        polys.append([(x + r * math.cos(t), c + r * math.sin(t)) for t in a])
        holes.append([(x + r * .955 * math.cos(t), c + r * .955 * math.sin(t)) for t in a])
        polys.append([(x + r * .05 * math.cos(t), c + r * .05 * math.sin(t)) for t in a[::4]])
        for i in range(32):
            t = TAU * i / 32
            d, n_ = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
            p, q = np.array([x, c]) + d * r * .05, np.array([x, c]) + d * r * .957
            polys.append([p - n_ * .0014, q - n_ * .0014, q + n_ * .0014, p + n_ * .0014])
            z = np.array([x, c]) + d * r * 1.045
            polys.append([z + np.array([math.cos(v) * r * .034, math.sin(v) * r * .024]) for v in np.linspace(0, TAU, 10, endpoint=False)])
        for s in (-1, 1):
            polys.append([(x + s * r * .42, 0), (x + s * r * .47, 0), (x + .006, c), (x - .006, c)])

    def house(x, ww, hh):
        k = rs.randint(4)
        if k == 0:
            polys.append([(x, 0), (x + ww, 0), (x + ww, hh * .82), (x + ww / 2, hh), (x, hh * .82)])
        elif k == 1:
            polys.append([(x, 0), (x + ww, 0), (x + ww, hh * .86), (x + ww * .86, hh * .98), (x + ww * .14, hh * .98), (x, hh * .86)])
        elif k == 2:
            polys.append([(x, 0), (x + ww, 0), (x + ww, hh * .80), (x + ww * .82, hh * .80), (x + ww * .82, hh * .88), (x + ww * .66, hh * .88), (x + ww * .5, hh), (x + ww * .34, hh * .88), (x + ww * .18, hh * .88), (x + ww * .18, hh * .80), (x, hh * .80)])
        else:
            polys.append(R(x, 0, x + ww, hh * .94))
            polys.append(R(x - .006, hh * .93, x + ww + .006, hh * .97))
        for s in (.12, .74):
            polys.append(R(x + ww * s, hh * .84, x + ww * (s + .14), hh * (1.02 + .04 * rs.rand())))
        nx = max(2, int(ww / .062))
        nz = max(2, int(hh * .78 / .105))
        for i in range(nx):
            for j in range(nz):
                cx = x + ww * (i + .5) / nx
                z = hh * .06 + hh * .72 * j / nz
                w2, h2 = ww / nx * .52, hh * .72 / nz * .62
                if j == 0 and i == nx // 2:
                    holes.append(arch(cx, .0 + .002, w2 * 1.1, h2 * 1.25, 8))
                    continue
                f = .10
                for a in (0, 1):
                    for b_ in (0, 1):
                        x0 = cx - w2 / 2 + a * w2 / 2
                        z0 = z + b_ * h2 / 2
                        holes.append(R(x0 + w2 * f * .5, z0 + h2 * f * .4, x0 + w2 / 2 - w2 * f * .5, z0 + h2 / 2 - h2 * f * .4))
    if kind == 'landmarks':
        clocktower(-w * .30, h)
        dome(w * .02, h * .80)
        wheel_(w * .345, h * .82)
        polys.append(R(-w / 2, 0, w / 2, h * .05))
    elif kind == 'bridge':
        bridge(0, h)
    else:
        x = -w / 2
        while x < w / 2:
            ww = rs.uniform(.16, .30) * (1 if kind == 'terrace' else .8)
            house(x, ww * .985, h * rs.uniform(.62, 1.0))
            x += ww
        polys.append(R(-w / 2, 0, w / 2, .012))
    # union of overlapping polygons is messy with holes: stack them as separate shapes a hair apart
    ob = []
    return _paper_layers(polys, holes, depth, mat)


def _paper_layers(polys, holes, depth, mat):
    """Boolean via shapely-like raster-free trick: triangulate with mapbox-style fill per polygon and its own holes."""
    ob = []
    for i, p in enumerate(polys):
        p = np.asarray(p, float)
        own = [h for h in holes if _inside(np.mean(np.asarray(h, float), 0), p) and all(_inside(q, p) for q in list(h)[::max(1, len(h) // 6)])]
        s = shape([p], depth, mat, 0, holes=own)
        s.location = (0, -.0003 * (i % 7), 0)
        ob.append(s)
    return group(ob, 'papercity')


def _inside(q, p):
    x, y = q
    c = False
    j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]:
            c = not c
        j = i
    return c


def envelope(w=.16, h=.11, mat=None, seal='#8a1016', liner=None):
    m = mat or M.paper('#efe4cc')
    ob = [box(w, .002, h, m, .0004)]
    ob.append(shape([[(-w / 2, h), (w / 2, h), (.004, h * .42), (-.004, h * .42)]], .0012, m))
    ob[-1].location = (0, -.0018, 0)
    if seal:
        ob.append(place(lathe([(0, .003), (.007, .003), (.0085, .0042), (.0115, .0035), (.013, 0)], M.lacquer(seal, .25), 28, fn=lambda V, th, p: V * rad(1 + .06 * np.sin(3 * th + 1)[None] + .04 * np.sin(7 * th)[None], p)), (0, -.0024, h * .42), (90, 0, 0)))
    return group(ob, 'env')


def pen(l=.14, mat=None):
    m = mat or M.lacquer('#0a0f1e', .06)
    g = G()
    return group([lathe([(0, 0), (.0012, .004), (.0035, .020), (.0042, .024)], g, 16), lathe([(.0042, .024), (.0058, .030), (.0062, .075), (.0058, .078)], m, 24), lathe([(.006, .078), (.0068, .079), (.0068, .083), (.006, .084)], g, 24),
                  lathe([(.0062, .084), (.0060, l - .012), (.0040, l - .002), (0, l)], m, 24)], 'pen')


def globe(r=.13, mat=None):
    n = M.N('globe')
    v = n.noise(n.coord('Object'), 1.9 / r * .13, 8, .55)
    c = n.ramp(v, [(.0, '#c9b78a'), (.50, '#d9c79a'), (.515, '#8a5a2a'), (.53, '#a88a4a'), (.65, '#7f8a4a'), (.8, '#9a7a42')])
    n.set(base=c, rough=.3, coat=.5)
    b = M.metal('brass', .2)
    t = np.linspace(-pi / 2, pi / 2, 40)
    s = ball(r, n.m, (0, 0, r * 1.62), 56)
    ob = [s, tube(np.stack([r * 1.07 * np.cos(t), 0 * t, r * 1.62 + r * 1.07 * np.sin(t)], 1), .005, b, seg=8), lathe([(0, 0), (r * .62, 0), (r * .64, .01), (r * .3, .03), (r * .11, .06), (r * .09, r * .48), (r * .16, r * .54), (0, r * .56)], M.wood('mahogany', 2), 48)]
    return group(ob, 'globe')


def neon(s, fnt='pacifico', size=.4, col='#ff5a6a', strength=9, tube_r=.008, weight=400, back=None):
    """Script written in glowing tube (outline follows the glyph edges)."""
    m = M.bulb(col, strength)
    e = text(s, fnt, size, m, 0, 0, weight=weight)
    t = e.children[0]
    t.data.fill_mode = 'NONE'
    t.data.bevel_depth = tube_r
    t.data.bevel_resolution = 3
    return e


def import_model(name, height=None, rot=0, width=None, drop=()):
    """Khronos glTF sample models (licences in README). Returned standing on z=0, front to -y, joined and cached."""
    k = ('imp', name, height, width)
    if k not in _cache:
        root = f'{SCRATCH}/ext/glTF-Sample-Assets/Models/{name}'
        p = f'{root}/glTF-Binary/{name}.glb'
        if not os.path.exists(p):
            p = f'{root}/glTF/{name}.gltf'
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=p)
        new = [o for o in bpy.data.objects if o not in before]
        for o in list(new):
            if o.type in ('LIGHT', 'CAMERA') or any(d in o.name for d in drop):
                new.remove(o)
                bpy.data.objects.remove(o, do_unlink=True)
        top = [o for o in new if o.parent not in new]
        j = join(top, name)
        bb = np.array([j.matrix_world @ Vector(v) for v in j.bound_box])
        s = height / (bb[:, 2].max() - bb[:, 2].min()) if height else (width / (bb[:, 0].max() - bb[:, 0].min()) if width else 1)
        me = j.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        co -= [(bb[:, 0].max() + bb[:, 0].min()) / 2, (bb[:, 1].max() + bb[:, 1].min()) / 2, bb[:, 2].min()]
        me.vertices.foreach_set('co', (co * s).ravel())
        me.update()
        hide(j)
        _cache[k] = j
    o = _cache[k].copy()
    link(o)
    o.hide_render = False
    o.rotation_euler = (0, 0, math.radians(rot))
    return group([o], name)
