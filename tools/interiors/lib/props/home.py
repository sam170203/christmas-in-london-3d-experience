"""Lamps, chandeliers, books, furniture, tableware, bottles, clocks."""
from ..core import *
from .. import mats as M
from .soft import cushion
from .gifts import candle

_cache = {}
GOLD = lambda: M.metal('gold', .18)
BRASS = lambda: M.metal('brass', .2)


# --------------------------------------------------------------- light fittings
def lamp(h=.55, base='urn', bmat=None, shade_col='#efd9b4', glow=2.6, sr=.16, power=9, seed=0):
    """Table lamp with fabric shade."""
    bmat = bmat or M.ceramic('#1d3a4a')
    b = BRASS()
    prof = {'urn': [(0, 0), (.055, 0), (.058, .008), (.04, .02), (.028, .04), (.045, .07), (.078, .13), (.082, .18), (.06, .23), (.026, .265), (.02, .29), (0, .29)],
            'column': [(0, 0), (.07, 0), (.072, .012), (.05, .022), (.026, .035), (.022, .06), (.02, .24), (.03, .262), (.032, .275), (.018, .29), (0, .29)],
            'gourd': [(0, 0), (.05, 0), (.065, .03), (.072, .07), (.05, .115), (.036, .135), (.046, .16), (.048, .19), (.026, .24), (.018, .29), (0, .29)],
            'ball': [(0, 0), (.05, 0), (.05, .012), (.02, .02), (.045, .045), (.068, .09), (.072, .125), (.062, .165), (.035, .2), (.016, .215), (.014, .29), (0, .29)]}[base]
    k = h / .55
    o = lathe(np.array(prof) * k, bmat, 48, smooth_pts=60 if base != 'column' else 0, angle=60)
    z = .33 * k
    sh = .20 * k
    s = lathe([(sr, z), (sr * .72, z + sh)], M.shade(shade_col, glow), 56, angle=180, fn=None)
    m = s.modifiers.new('s', 'SOLIDIFY')
    m.thickness = .002
    obs = [o, s, cyl(.012 * k, .05 * k, b, loc=(0, 0, .285 * k))]
    for r, q in ((sr, z), (sr * .72, z + sh)):
        t = np.linspace(0, TAU, 48, endpoint=False)
        obs.append(tube(np.stack([r * np.cos(t), r * np.sin(t), q + 0 * t], 1), .0028, M.linen('#c9ac78'), cyclic=True))
    obs.append(point((0, 0, z + sh * .5), power, kelvin(2700), .03))
    return group(obs, 'lamp')


def banker(h=.36, power=5):
    b = BRASS()
    g = M.glass('#0c5a34', .1)
    e = M.emit('#0f7a48', .8)
    n = M.N('bankglass')
    n.set(base=M.srgb('#0a4a2c'), rough=.08, coat=1, emit=M.srgb('#128a50'), emits=.55)
    sh = sheet(lambda U, V: ((U - .5) * .27, -.055 * np.cos(V * pi * .9 + .1) - .02, h - .05 + .062 * np.sin(V * pi * .9 + .15)), 20, 24, n.m, thick=.004)
    arm = tube(spline([(0, .02, .02), (0, .045, h * .5), (0, .01, h * .92), (0, -.02, h)], 24), .006, b)
    return group([lathe([(0, 0), (.075, 0), (.078, .008), (.06, .018), (.02, .026), (0, .026)], b, 48), arm, sh, box(.24, .02, .012, M.emit('#ffd9a0', 9), .004, loc=(0, -.02, h - .035)),
                  spot((0, -.02, h - .04), (0, -.05, 0), power, kelvin(2900), 130, .8, .03)], 'banker')


def pendant(kind='dome', mat=None, r=.16, drop=.8, power=22, glow=8, inner='#f3e3c4'):
    """Origin at the bulb; cord goes up by `drop`."""
    mat = mat or BRASS()
    obs = [tube([(0, 0, .1), (0, 0, drop)], .003, M.plain('#0a0908'), seg=6)]
    bulb = M.bulb('#ffc583', glow * 3)
    if kind == 'dome':
        p = [(r, -.005), (r * 1.01, .0), (r * .96, r * .35), (r * .72, r * .68), (r * .34, r * .88), (r * .22, r * .95), (r * .2, r * 1.25), (0, r * 1.27)]
        obs.append(lathe(p, mat, 56, angle=50))
        obs.append(lathe([(r * .985, -.004), (r * .94, r * .34), (r * .70, r * .66), (r * .3, r * .85), (0, r * .86)], M.plain(inner, .5), 48, angle=180))
        obs.append(ball(r * .24, bulb, (0, 0, r * .18), 20))
    elif kind == 'cone':
        obs.append(lathe([(r, 0), (r * .22, r * .95), (r * .18, r * 1.0), (r * .16, r * 1.35), (0, r * 1.36)], mat, 56, angle=30))
        obs.append(lathe([(r * .985, .001), (r * .2, r * .93)], M.plain(inner, .5), 48))
        obs.append(ball(r * .22, bulb, (0, 0, r * .16), 20))
    elif kind == 'globe':
        n = M.N('opal')
        n.set(base=(.9, .85, .75), rough=.2, coat=1, emit=M.srgb('#ffd6a0'), emits=glow * .55)
        obs.append(ball(r, n.m, (0, 0, 0), 40))
        obs.append(lathe([(r * .42, r * .88), (r * .44, r * .92), (r * .3, r * 1.02), (r * .1, r * 1.08), (0, r * 1.3)], mat, 40))
        obs.append(point((0, 0, -r - .02), power, kelvin(2800), .08))
        return group(obs, 'pendant')
    elif kind == 'glass':
        g = M.pane('#ffe2b8', .10)
        obs.append(lathe([(r * .9, -r * .2), (r, r * .25), (r * .8, r * .85), (r * .3, r * 1.2), (r * .16, r * 1.3)], g, 48, angle=180))
        obs.append(lathe([(r * .17, r * 1.25), (r * .18, r * 1.3), (r * .12, r * 1.6), (0, r * 1.62)], mat, 32))
        t = np.linspace(0, TAU * 3, 60)
        obs.append(tube(np.stack([.018 * np.cos(t), .018 * np.sin(t), r * .25 + .05 * np.sin(t * .5)], 1), .0016, M.bulb('#ff9a3c', 160), seg=4))
        obs.append(ball(r * .34, M.pane('#ffd9a0', .06), (0, 0, r * .3), 24))
    obs.append(spot((0, 0, r * .05), (0, 0, -1), power * 1.6, kelvin(2800), 125, .7, .04))
    obs.append(point((0, 0, -.02), power * .25, kelvin(2800), .05))
    return group(obs, 'pendant')


def chandelier(r=.38, arms=8, mat=None, drop=.6, crystals=True, shades=None, seed=0, power=2.2):
    """Brass and crystal chandelier, origin at the lower finial."""
    mat = mat or GOLD()
    obs = [lathe([(0, 0), (.012, .01), (.022, .03), (.010, .05), (.030, .09), (.045, .12), (.02, .16), (.012, .22), (.024, .27), (.036, .30), (.014, .34), (.009, .42), (.018, .45), (0, .47)], mat, 40, smooth_pts=70),
           tube([(0, 0, .46), (0, 0, .46 + drop)], .005, mat)]
    cry = M.glass('#fff8ec', 0, 1.6)
    from .fashion import gem_
    dr = lathe([(0, -.036), (.007, -.026), (.0095, -.014), (.004, -.002), (0, 0)], cry, 8, angle=5)
    hide(dr)
    bead = ball(.006, cry, seg=10)
    hide(bead)
    for i in range(arms):
        a = TAU * i / arms + .2
        d = np.array([math.cos(a), math.sin(a), 0])
        P = spline([d * .02 + [0, 0, .12], d * r * .4 + [0, 0, .045], d * r * .8 + [0, 0, .06], d * r + [0, 0, .13]], 30)
        obs.append(tube(P, .0055, mat, seg=8))
        obs.append(place(lathe([(0, 0), (.010, .003), (.032, .012), (.034, .016), (.012, .02), (.0095, .03), (.0095, .075), (0, .076)], mat, 24), tuple(d * r + [0, 0, .13])))
        if shades:
            s = lathe([(.05, .10), (.032, .17)], shades, 32, angle=180)
            s.location = d * r + [0, 0, .12]
            obs.append(s)
        fl = lathe([(0, 0), (.0065, .008), (.008, .018), (.0045, .034), (0, .046)], M.bulb('#ffc878', 60), 14, smooth_pts=16)
        fl.location = d * r + [0, 0, .205]
        obs.append(fl)
        obs.append(point(tuple(d * r + [0, 0, .24]), power, kelvin(2600), .012))
        if crystals:
            for q in (.45, .7, .97):
                p = P[int(q * 29)]
                o = dup(dr, p + [0, 0, -.006])
                hide(o, False)
                obs.append(o)
            a2 = a + TAU / arms
            d2 = np.array([math.cos(a2), math.sin(a2), 0])
            for t in np.linspace(.08, .92, 9):
                p = (d * (1 - t) + d2 * t) * r + [0, 0, .14 - .07 * math.sin(t * pi)]
                o = dup(bead, p)
                hide(o, False)
                obs.append(o)
            for t in np.linspace(.05, .95, 11):
                p = d * r * t * .95 + [0, 0, .32 - .17 * t - .06 * math.sin(t * pi)]
                o = dup(bead, p)
                hide(o, False)
                obs.append(o)
    return group(obs, 'chandelier')


def lantern(h=.34, mat=None, lit=True, power=3):
    """Glazed square lantern with a pillar candle."""
    mat = mat or M.metal('black', .4)
    w = h * .5
    obs = [box(w, w, .018, mat, .003), box(w * .9, w * .9, .012, mat, .003, loc=(0, 0, .018)), box(w, w, .014, mat, .003, loc=(0, 0, h * .72))]
    for x in (-1, 1):
        for y in (-1, 1):
            obs.append(box(.012, .012, h * .72, mat, .002, loc=(x * (w / 2 - .008), y * (w / 2 - .008), 0)))
    obs.append(lathe([(w * .72, h * .735), (w * .70, h * .745), (w * .32, h * .88), (w * .16, h * .90), (w * .16, h * .94), (w * .22, h * .95), (0, h * .99)], mat, 4, angle=5, name='roof'))
    obs[-1].rotation_euler = (0, 0, pi / 4)
    t = np.linspace(0, TAU, 24, endpoint=False)
    obs.append(tube(np.stack([.035 * np.cos(t), 0 * t, h + .02 + .035 * np.sin(t)], 1), .003, mat, cyclic=True))
    obs.append(nodepth(box(w - .02, .002, h * .68, M.pane(), 0, loc=(0, -w / 2 + .008, .02))))
    c = candle(h * .34, w * .19, lit=lit, taper=False)
    c.location = (0, 0, .03)
    obs.append(c)
    if lit:
        obs.append(point((0, 0, h * .5), power, CANDLE, .02))
    return group(obs, 'lantern')


# --------------------------------------------------------------- books
BOOKCOL = ['#5a1216', '#14304a', '#1e3d2a', '#6b4a1e', '#2a1a3a', '#7a2a1a', '#c9b48a', '#1a1a1c', '#8a6a3a', '#3a4a5a', '#d8cbb0', '#6a1a3a', '#0f2f3a', '#a8762a']


def book(w=.03, h=.22, d=.16, mat=None, gilt=True, seed=0):
    """Standing book, spine toward -y, origin bottom centre of the spine."""
    rs = np.random.RandomState(seed)
    mat = mat or M.leather('#5a1216', .4)
    pg = M.paper('#e8dcc0', .9)
    a = np.linspace(-1, 1, 9)
    prof = [(w / 2 * x, -.004 * (1 - x * x) - .0) for x in a]
    t = .0025
    V, n = [], len(prof)
    ring = [(x, y) for x, y in prof] + [(w / 2, d), (w / 2 - t, d), (w / 2 - t, .004), (-w / 2 + t, .004), (-w / 2 + t, d), (-w / 2, d)]
    o = loft([[(x, y, 0) for x, y in ring], [(x, y, h) for x, y in ring]], mat, 'cover', cap=True, angle=40)
    obs = [o, box(w - 2 * t, d - .008, h - .008, pg, 0, loc=(0, d / 2, .004))]
    if gilt:
        g = GOLD()
        for z in ([.10, .13, .80, .83] if rs.rand() < .6 else [.12, .3, .5, .7, .88]):
            obs.append(loft([[(x * 1.01, y - .0012, z * h - .0012) for x, y in prof], [(x * 1.01, y - .0012, z * h + .0012) for x, y in prof]], g, 'g', False, False))
        if rs.rand() < .7:
            zz = rs.uniform(.52, .66)
            hh = rs.uniform(.05, .10)
            obs.append(loft([[(x * .8, y - .0011, zz * h) for x, y in prof], [(x * .8, y - .0011, (zz + hh) * h) for x, y in prof]], M.leather('#120a08', .4) if rs.rand() < .4 else g, 'l', False, False))
    return group(obs, 'book')


def _book_protos():
    if 'books' not in _cache:
        L = []
        rs = np.random.RandomState(3)
        for i in range(26):
            c = BOOKCOL[i % len(BOOKCOL)]
            m = M.leather(c, .42) if rs.rand() < .6 else M.linen(c)
            b = join([book(rs.uniform(.018, .048), rs.uniform(.17, .26), rs.uniform(.13, .17), m, rs.rand() < .8, i)], f'bk{i}')
            bb = [Vector(v) for v in b.bound_box]
            b['w'] = max(v.x for v in bb) - min(v.x for v in bb)
            hide(b)
            L.append(b)
        _cache['books'] = L
    return _cache['books']


def book_row(w, seed=0, maxh=.27, lean=True):
    rs = np.random.RandomState(seed)
    pr = _book_protos()
    obs, x = [], -w / 2
    while x < w / 2 - .02:
        b = pr[rs.randint(len(pr))]
        s = min(1, maxh / .27) * rs.uniform(.92, 1.0)
        bw = b['w'] * s
        if x + bw > w / 2:
            break
        o = b.copy()
        link(o)
        o.hide_render = False
        o.scale = (s,) * 3
        o.location = (x + bw / 2, rs.uniform(0, .012), 0)
        if lean and rs.rand() < .05 and x + bw + .05 < w / 2:
            o.rotation_euler = (0, .20, 0)
            x += .045
        x += bw + .0008
        if rs.rand() < .04:
            x += rs.uniform(.03, .08)
        obs.append(o)
    return group(obs, 'row')


def book_stack(n=5, seed=0):
    rs = np.random.RandomState(seed)
    pr = _book_protos()
    obs, z = [], 0
    for i in range(n):
        b = pr[rs.randint(len(pr))]
        o = b.copy()
        link(o)
        o.hide_render = False
        # lie flat: spine toward viewer, long edge along x
        o.rotation_euler = (0, pi / 2, 0)
        w = b['w']
        o.location = (-.11, 0, w / 2)
        e = group([o], 'bk', (0, 0, z), (0, 0, rs.uniform(-9, 9)))
        z += w + .0005
        obs.append(e)
    g = group(obs, 'bstack')
    g['top'] = z
    return g


def open_book(w=.34, d=.24, mat=None):
    def pg(s):
        return sheet(lambda U, V: (s * U * w / 2, (V - .5) * d, .006 + .026 * np.sin(np.clip(U * 1.15, 0, 1) * pi) ** .7 * (1 - .35 * U)), 24, 6, M.paper('#efe6d0', .9), thick=.010)
    txt = M.plain('#3a3530', .9)
    lines = []
    for s in (-1, 1):
        for i in range(15):
            y = d * .38 - i * d * .052
            U = np.linspace(.14, .86 if i % 5 != 4 else .5, 14)
            lines.append(np.stack([s * U * w / 2, y + 0 * U, .0118 + .026 * np.sin(np.clip(U * 1.15, 0, 1) * pi) ** .7 * (1 - .35 * U)], 1))
    return group([pg(-1), pg(1), box(w + .01, d + .012, .004, mat or M.leather('#5a1216'), .001), tubes(lines, .0011, txt)], 'openbook')


# --------------------------------------------------------------- furniture
def wingback(mat=None, legs=None, piping=None, scale=1.0, tufts=True):
    """Buttoned wing armchair, facing -y."""
    mat = mat or M.velvet('#1d4a3a')
    legs = legs or M.wood('mahogany', 2)
    from .. import sdf
    k = 'wing'
    if k not in _cache:
        P = [sdf.rbox((0, .02, .30), (.33, .32, .10), .05)]                         # base
        P += [(sdf.rbox((0, .30, .78), (.30, .075, .42), .06, [('x', -9)]), .03)]    # back
        for s in (-1, 1):
            P += [(sdf.rbox((s * .345, .02, .46), (.055, .32, .15), .05), .03)]       # arm
            P += [(sdf.cone((s * .355, -.29, .615), (s * .355, .26, .64), .062, .055), .03)]   # arm roll
            P += [(sdf.rbox((s * .335, .22, .90), (.042, .15, .26), .04, [('z', s * -8), ('x', -9)]), .05)]   # wing
        tuft = [(x, z) for j, z in enumerate((.70, .84, .98, 1.10)) for x in ((-.18, -.06, .06, .18) if j % 2 else (-.12, 0, .12))]

        def disp(G):
            d = 0
            for x, z in tuft:
                yb = .225 + (z - .78) * .158
                q = (G[..., 0] - x) ** 2 + (G[..., 2] - z) ** 2 + ((G[..., 1] - yb) * .8) ** 2
                d = d + .034 * np.exp(-q / .0011) + .010 * np.exp(-q / .006)
            return d
        o = sdf.build(P, .02, .0105, None, 'wing', disp=disp)
        o['tuft'] = str(tuft)
        hide(o)
        _cache[k] = (o, tuft)
    o0, tuft = _cache[k]
    o = o0.copy()
    o.data = o.data.copy()
    link(o)
    o.hide_render = False
    o.data.materials.append(mat)
    ss = o.modifiers.new('sm', 'SMOOTH')
    ss.iterations = 3
    obs = [o]
    for x, z in tuft:
        obs.append(ball(.0105, mat, (x, .225 + (z - .78) * .158 - .022, z), 12))
    seat = cushion(.56, .56, .15, mat, piping)
    seat.rotation_euler = (pi / 2, 0, 0)
    seat.location = (0, -.045, .455)
    obs.append(seat)
    for x in (-.27, .27):
        for y in (-.24, .28):
            obs.append(place(lathe([(0, 0), (.012, 0), (.013, .02), (.022, .16), (.026, .22), (0, .22)], legs, 20), (x, y, 0), (0, 0, 0)))
    return place(group(obs, 'wingback'), scale=scale)


def bentwood(mat=None, seat=None, scale=1.0):
    """Vienna cafe chair, facing -y (viewer sees the seat front)."""
    m = mat or M.wood('dark', 2, .25)
    k = ('bent', m.name)
    if k not in _cache:
        obs = []
        t = np.linspace(0, TAU, 48, endpoint=False)
        obs.append(tube(np.stack([.195 * np.cos(t), .195 * np.sin(t), .455 + 0 * t], 1), .016, m, cyclic=True, seg=10))
        obs.append(lathe([(0, .458), (.15, .456), (.182, .462), (.19, .468)], seat or M.wicker('#a87c46'), 48))
        obs.append(tube(np.stack([.155 * np.cos(t), .155 * np.sin(t), .20 + 0 * t], 1), .009, m, cyclic=True, seg=8))
        for s in (-1, 1):
            obs.append(tube(spline([(s * .15, -.12, .455), (s * .165, -.15, .22), (s * .18, -.19, 0)], 16), .014, m, seg=10))
        P = spline([(-.205, .24, 0), (-.18, .175, .25), (-.175, .165, .46), (-.185, .20, .68), (-.13, .235, .86), (0, .245, .92), (.13, .235, .86), (.185, .20, .68), (.175, .165, .46), (.18, .175, .25), (.205, .24, 0)], 90)
        obs.append(tube(P, .014, m, seg=10))
        P = spline([(-.10, .172, .46), (-.115, .20, .64), (-.07, .222, .78), (0, .228, .82), (.07, .222, .78), (.115, .20, .64), (.10, .172, .46)], 50)
        obs.append(tube(P, .010, m, seg=8))
        j = join(obs, 'bentwood')
        hide(j)
        _cache[k] = j
    o = _cache[k].copy()
    link(o)
    o.hide_render = False
    o.scale = (scale,) * 3
    return o


def stool(h=.75, mat=None, seat=None, r=.17):
    mat = mat or M.metal('black', .35)
    obs = [lathe([(0, h - .02), (r * .9, h - .02), (r, h), (r, h + .035), (r * .9, h + .055), (0, h + .065)], seat or M.leather('#4a1a12'), 48, smooth_pts=40)]
    for i in range(4):
        a = pi / 4 + i * pi / 2
        obs.append(tube([(r * .6 * math.cos(a), r * .6 * math.sin(a), h - .02), (r * 1.05 * math.cos(a), r * 1.05 * math.sin(a), 0)], .012, mat, seg=8))
    t = np.linspace(0, TAU, 40, endpoint=False)
    obs.append(tube(np.stack([r * .92 * np.cos(t), r * .92 * np.sin(t), h * .3 + 0 * t], 1), .008, M.metal('brass'), cyclic=True))
    return group(obs, 'stool')


def round_table(r=.32, h=.74, top=None, base=None):
    base = base or M.metal('black', .4)
    return group([lathe([(0, h - .022), (r - .004, h - .022), (r, h - .016), (r, h - .005), (r - .005, h), (0, h)], top or M.marble('white', 2), 72),
                  lathe([(r + .001, h - .017), (r + .003, h - .016), (r + .003, h - .006), (r + .001, h - .005)], M.metal('brass'), 72),
                  lathe([(0, 0), (.20, 0), (.205, .012), (.17, .022), (.05, .04), (.028, .07), (.022, .12), (.03, .16), (.022, .20), (.020, h * .8), (.032, h * .86), (.06, h - .025), (0, h - .022)], base, 40)], 'table')


def table(w, d, h=.75, mat=None, legs='turned', cloth=None, drop=.28):
    mat = mat or M.wood('oak', 1.5, axis='X')
    obs = [box(w, d, .035, mat, .006, loc=(0, 0, h - .035))]
    for x in (-1, 1):
        for y in (-1, 1):
            if legs == 'turned':
                obs.append(place(lathe([(0, 0), (.02, 0), (.026, .02), (.018, .05), (.030, .15), (.034, .3), (.022, .5), (.036, .56), (.036, h - .035), (0, h - .035)], mat, 20), (x * (w / 2 - .07), y * (d / 2 - .07), 0)))
            else:
                obs.append(box(.05, .05, h - .035, mat, .004, loc=(x * (w / 2 - .05), y * (d / 2 - .05), 0)))
    if cloth:
        obs.append(tablecloth(w, d, h, cloth, drop))
    return group(obs, 'table')


def tablecloth(w, d, h, mat, drop=.3, seed=0, folds_=7):
    """Cloth over a table: top plus four falling, folded sides."""
    n = 220
    t = np.linspace(0, 1, n, endpoint=False)
    per = 2 * (w + d)

    def fn(U, V):
        s = U * per
        # rounded-rect outline
        x = np.where(s < w, -w / 2 + s, np.where(s < w + d, w / 2, np.where(s < 2 * w + d, w / 2 - (s - w - d), -w / 2)))
        y = np.where(s < w, -d / 2, np.where(s < w + d, -d / 2 + (s - w), np.where(s < 2 * w + d, d / 2, d / 2 - (s - 2 * w - d))))
        nx = np.where(s < w, 0, np.where(s < w + d, 1, np.where(s < 2 * w + d, 0, -1)))
        ny = np.where(s < w, -1, np.where(s < w + d, 0, np.where(s < 2 * w + d, 1, 0)))
        corner = np.minimum(np.abs(np.abs(x) - w / 2), 1) + np.minimum(np.abs(np.abs(y) - d / 2), 1)
        cr = np.exp(-(corner / .09) ** 2)
        top = np.clip(V * 3, 0, 1)
        f = np.clip((V - .333) / .667, 0, 1)
        k = .018 * np.cos(s * 11 + 2 * np.sin(s * 3)) * f + .012 * noise1(s * 7, seed) * f
        ou = .008 + k + .022 * f + .07 * cr * f
        sx, sy = np.sign(x), np.sign(y)
        px = x * top + nx * ou + np.where(cr > .3, sx * .05 * cr * f, 0)
        py = y * top + ny * ou + np.where(cr > .3, sy * .05 * cr * f, 0)
        z = h + .004 - np.where(V > .333, f * drop * (1 + .12 * cr), 0) + .001 * noise1(x * 20 + y * 9, seed)
        return px, py, z
    return sheet(fn, n, 40, mat, wrap_u=True, thick=.002, uvscale=(per, .5))


# --------------------------------------------------------------- tableware
def plate(r=.13, mat=None, rim=None):
    mat = mat or M.ceramic('#f2ede2')
    obs = [lathe([(0, .004), (r * .55, .003), (r * .62, .006), (r * .72, .012), (r * .98, .018), (r, .0195), (r * .98, .0205), (r * .72, .0145), (r * .60, .0085), (0, .0075)], mat, 72, angle=60)]
    if rim:
        obs.append(lathe([(r * .90, .0182), (r * .99, .0208), (r * 1.004, .0196)], rim, 72))
    return group(obs, 'plate')


def cup(r=.042, h=.062, mat=None, saucer=True, coffee=True, rim=None):
    mat = mat or M.ceramic('#f4efe6')
    z = .012 if saucer else 0
    obs = [lathe([(0, z + .003), (r * .48, z), (r * .52, z + .004), (r * .80, z + .018), (r * .97, z + h * .7), (r, z + h), (r * .95, z + h), (r * .90, z + h * .7), (r * .7, z + .02), (0, z + .012)], mat, 48, smooth_pts=50, angle=70)]
    P = spline([(r * .93, 0, z + h * .82), (r * 1.45, 0, z + h * .85), (r * 1.55, 0, z + h * .5), (r * .82, 0, z + h * .32)], 20)
    obs.append(tube(P, .0036, mat, seg=8))
    if saucer:
        obs.append(lathe([(0, .004), (r * .7, .003), (r * 1.6, .013), (r * 1.62, .015), (r * .8, .008), (0, .007)], mat, 56))
    if coffee:
        obs.append(lathe([(0, z + h * .84), (r * .92, z + h * .84)], M.plain('#6b4326', .3), 32))
    if rim:
        obs.append(lathe([(r * 1.0, z + h - .003), (r * 1.012, z + h - .001), (r * .99, z + h + .001)], rim, 40))
    return group(obs, 'cup')


def teapot(s=1.0, mat=None, trim=None, band=None):
    mat = mat or M.ceramic('#123a52')
    trim = trim or GOLD()
    r = .075
    obs = [lathe([(0, 0), (.042, 0), (.044, .006), (.060, .02), (r, .055), (.072, .085), (.052, .112), (.040, .120), (.038, .124), (0, .124)], mat, 64, smooth_pts=60, angle=60),
           lathe([(.041, .122), (.042, .126), (.030, .138), (.012, .146), (.006, .150), (.007, .156), (.012, .163), (.008, .172), (0, .174)], mat, 48, smooth_pts=40),
           tube(spline([(r * .85, 0, .042), (r * 1.35, 0, .055), (r * 1.6, 0, .095), (r * 1.92, 0, .128)], 30), .012, mat, radii=[1.5, 1.2, .8, .62], seg=16),
           tube(spline([(-r * .72, 0, .100), (-r * 1.45, 0, .122), (-r * 1.75, 0, .08), (-r * 1.3, 0, .036), (-r * .88, 0, .034)], 36), .0062, mat, seg=10),
           lathe([(.0405, .1195), (.044, .122), (.0405, .125)], trim, 48), lathe([(.045, .004), (.0465, .006), (.045, .009)], trim, 48), ball(.0075, trim, (0, 0, .172), 14)]
    if band:
        obs.append(lathe([(.0752, .052), (.0765, .056), (.0752, .062)], band, 64))
    return place(group(obs, 'teapot'), scale=s)


def wineglass(h=.20, r=.036, fill=None, mat=None):
    g = mat or M.glass('#ffffff', 0, 1.42)
    o = [lathe([(0, 0), (.034, .001), (.033, .003), (.006, .008), (.0038, .02), (.0036, h * .45), (.008, h * .5), (r * .8, h * .62), (r, h * .76), (r * .82, h), (r * .80, h), (r * .97, h * .76), (r * .77, h * .625), (0, h * .525)], g, 40, angle=60)]
    if fill:
        o.append(lathe([(0, h * .53), (r * .76, h * .628), (r * .93, h * .72), (0, h * .72)], fill, 36))
    return group(o, 'glass')


def flute(h=.22, fill=None):
    g = M.glass('#ffffff', 0, 1.42)
    o = [lathe([(0, 0), (.030, .001), (.029, .003), (.004, .008), (.0034, h * .36), (.010, h * .42), (.021, h * .6), (.022, h * .8), (.0195, h), (.0182, h), (.0205, h * .8), (.0195, h * .6), (0, h * .43)], g, 32, angle=60),
         lathe([(0, h * .435), (.0192, h * .6), (.0202, h * .8), (0, h * .8)], fill or M.glass('#f0c060', 0, 1.33), 28)]
    return group(o, 'flute')


def tumbler(h=.09, r=.036, fill=None):
    g = M.glass('#ffffff', 0, 1.45)
    o = [lathe([(0, 0), (r * .9, 0), (r, h), (r * .95, h), (r * .86, .008), (0, .008)], g, 32, angle=40)]
    if fill:
        o.append(lathe([(0, .009), (r * .85, .009), (r * .90, h * .5), (0, h * .5)], fill, 28))
    return group(o, 'tumbler')


def bottle(kind='bordeaux', glass=None, label=None, cap=None, h=.30, lab_h=.09, text_=None, seed=0):
    """Wine/spirit bottle with wrapped label and capsule."""
    g = glass or M.lacquer('#0b1a0f', .05)
    prof = {'bordeaux': [(0, 0), (.034, 0), (.037, .004), (.0375, .19), (.034, .205), (.018, .225), (.0145, .24), (.0142, .285), (.016, .287), (.016, .294), (.0135, .30), (0, .30)],
            'burgundy': [(0, 0), (.037, 0), (.040, .004), (.0405, .14), (.036, .17), (.020, .215), (.0150, .24), (.0145, .285), (.0165, .287), (.0165, .294), (.0135, .30), (0, .30)],
            'champagne': [(0, 0), (.040, 0), (.0435, .005), (.044, .14), (.039, .17), (.022, .215), (.017, .245), (.016, .275), (.019, .278), (.019, .286), (.0155, .30), (0, .30)],
            'spirit': [(0, 0), (.044, 0), (.047, .005), (.047, .165), (.043, .180), (.018, .196), (.0145, .205), (.0145, .235), (.019, .237), (.019, .262), (0, .264)],
            'square': [(0, 0), (.055, 0), (.058, .006), (.058, .16), (.052, .172), (.018, .182), (.015, .19), (.015, .215), (.020, .217), (.020, .245), (0, .247)]}[kind]
    k = h / .30
    sq = kind == 'square'
    o = lathe(np.array(prof) * k, g, 4 if sq else 48, angle=35)
    if sq:
        o.rotation_euler = (0, 0, pi / 4)
        m = o.modifiers.new('b', 'BEVEL')
        m.width = .006
        m.segments = 3
    obs = [o]
    cap = cap or M.metal('gold', .3)
    if kind != 'champagne':
        obs.append(lathe(np.array([(.0155 if kind in ('bordeaux', 'burgundy') else .0195, .248 if kind in ('bordeaux', 'burgundy') else .216), (.0172 if kind in ('bordeaux', 'burgundy') else .0205, .296 if kind in ('bordeaux', 'burgundy') else .25), (0, .3015 if kind in ('bordeaux', 'burgundy') else .252)]) * k, cap, 32, angle=30))
    else:
        obs.append(lathe(np.array([(.0240, .212), (.0178, .245), (.0168, .274), (.0200, .277), (.0200, .288), (.0170, .3015), (0, .304)]) * k, cap, 32, angle=50))
    r = {'bordeaux': .0379, 'burgundy': .0409, 'champagne': .0444, 'spirit': .0474, 'square': .0415}[kind] * k
    lab = label or M.paper('#eee4cc', .7)
    a = np.linspace(-1.15, 1.15, 26)
    z0 = .045 * k
    H = lab_h * k
    if sq:
        L = box(.062 * k, .001, H, lab, 0, loc=(0, -r, z0))
        obs.append(L)
    else:
        obs.append(loft([[(r * math.sin(q), -r * math.cos(q), z0) for q in a], [(r * math.sin(q), -r * math.cos(q), z0 + H) for q in a]], lab, 'label', False, False, uvscale=(1, 1)))
        ink = M.plain('#2a1a10', .7)
        rs = np.random.RandomState(seed)
        for zz, w, th in ((.78, .7, .008), (.62, .5, .003), (.45, .8, .002), (.3, .6, .002), (.18, .4, .002)):
            q = np.linspace(-w * rs.uniform(.8, 1.05), w * rs.uniform(.8, 1.05), 14)
            obs.append(loft([[(r * 1.004 * math.sin(p), -r * 1.004 * math.cos(p), z0 + H * zz - th * k / 2) for p in q], [(r * 1.004 * math.sin(p), -r * 1.004 * math.cos(p), z0 + H * zz + th * k / 2) for p in q]], ink if zz < .7 else cap, 'ink', False, False))
    return group(obs, 'bottle')


def proto(key, fn):
    """Build once, join, reuse."""
    if key not in _cache:
        o = join([fn()], str(key))
        hide(o)
        _cache[key] = o
    o = _cache[key].copy()
    link(o)
    o.hide_render = False
    return o


def clock(r=.14, face='#f3ead6', rim=None, hm=(10, 9), roman=True, depth=.05):
    """Round wall clock facing -y, centred."""
    rim = rim or BRASS()
    obs = [place(lathe([(0, 0), (r * 1.02, 0), (r * 1.08, .01), (r * 1.09, depth * .7), (r * 1.03, depth), (r * .98, depth * .9), (r * .97, depth * .6)], rim, 72, angle=40), (0, 0, 0), (90, 0, 0)),
           place(cyl(r, .01, M.paper(face, .6), 0, 72), (0, -depth * .45, 0), (90, 0, 0))]
    ink = M.plain('#12100e', .5)
    y = -depth * .45 - .0112
    for i in range(12):
        a = TAU * i / 12
        if roman:
            n = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'][i]
            t = text(n, 'cinzel', r * .20, ink, .0005, weight=600)
            t.location = (r * .78 * math.sin(a), y, r * .78 * math.cos(a))
            t.rotation_euler = (0, a, 0)
            obs.append(t)
        else:
            b = box(r * .035, .001, r * .14, ink, 0, base=False)
            b.location = (r * .82 * math.sin(a), y, r * .82 * math.cos(a))
            b.rotation_euler = (0, a, 0)
            obs.append(b)
    h, m = hm
    for a, l, w in ((TAU * (h + m / 60) / 12, .5, .035), (TAU * m / 60, .74, .024)):
        s = shape([[(-w * r, -.12 * r), (w * r, -.12 * r), (w * r * 1.6, l * r * .6), (0, l * r), (-w * r * 1.6, l * r * .6)]], .0015, ink)
        s.location = (0, y - .004, 0)
        s.rotation_euler = (0, a, 0)
        obs.append(s)
    obs.append(ball(r * .04, rim, (0, y - .005, 0), 16))
    return group(obs, 'clock')


def mantel_clock(h=.30, mat=None):
    mat = mat or M.wood('mahogany', 2, .2, .6)
    b = BRASS()
    w = h * .8
    c = clock(h * .26, rim=b, depth=.02)
    c.location = (0, -.062, h * .56)
    return group([box(w * 1.12, .15, .03, mat, .008, 3), box(w, .12, h * .78, mat, .004, loc=(0, 0, .03)), box(w * 1.1, .14, .02, mat, .008, 3, loc=(0, 0, h * .78 + .03)),
                  lathe([(w * .62, h * .78 + .05), (w * .60, h * .83), (w * .40, h * .92), (w * .15, h * .97), (0, h * .98)], mat, 4, angle=5), ball(.014, b, (0, 0, h * 1.02)), c] +
                 [place(lathe([(0, 0), (.016, 0), (.016, .012), (.010, .02), (.010, h * .72), (.016, h * .74), (.016, h * .76), (0, h * .76)], b, 20), (s * w * .46, -.062, .03)) for s in (-1, 1)], 'mclock')


def radiator(w=.8, h=.6, mat=None, n=14):
    mat = mat or M.paint('#d9d2c4')
    c = proto(('rad', h), lambda: lathe([(0, 0), (.02, .01), (.026, .06), (.022, .12), (.022, h - .1), (.027, h - .04), (.016, h)], mat, 16))
    obs = [c] + [dup(c) for _ in range(n - 1)]
    for i, o in enumerate(obs):
        o.location = (-w / 2 + w * (i + .5) / n, 0, 0)
        o.scale = (1, 2.2, 1)
    return group(obs, 'rad')
