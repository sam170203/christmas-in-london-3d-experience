"""Bars, cafes, theatre and workshop pieces: tutus, gears, pillar box, barrels, espresso machine, beer pumps, fireplace, stockings, mirror balls."""
from ..core import *
from .. import mats as M
from .home import proto, bottle, wineglass, cup
from .soft import bow

_cache = {}
G = lambda: M.metal('gold', .15)


def tutu(bodice='#e8c3bd', net='#f2d5d0', r=.44, h=1.25, seed=0, stand=True, trim=None):
    """Classical pancake tutu on a turned stand. h = shoulder height."""
    rs = np.random.RandomState(seed)
    ob = []
    sat = M.satin(bodice)
    w = h - .34
    prof = [(w - .06, .118, .095), (w, .112, .088), (w + .06, .120, .092), (w + .14, .140, .108), (w + .20, .148, .118), (w + .245, .140, .108)]
    th = np.linspace(0, TAU, 60, endpoint=False)
    rings = []
    for z, a, b in prof:
        dip = np.where(z > w + .22, -.030 * np.cos(th * 2) ** 2 * (np.sin(th) < 0) + .012 * np.cos(4 * th), 0)
        bust = .016 * np.exp(-((np.abs(np.cos(th)) - .55) / .3) ** 2) * (np.sin(th) < 0) * (1 if w + .12 < z < w + .24 else 0)
        rings.append(np.stack([(a + bust) * np.cos(th), (b + bust) * np.sin(th), z + dip], 1))
    ob.append(loft(rings, sat, 'bodice', cap=True, angle=70))
    g = trim or G()
    for q in (-.9, -.45, 0, .45, .9):                                    # boning seams
        a = -pi / 2 + q
        ob.append(tube([(c[0] * math.cos(a) * 1.01, c[1] * math.sin(a) * 1.01, c[2]) for c in [(p[1], p[2], p[0]) for p in prof[1:5]]], .0014, g, seg=4))
    ob += [tube(spline([(s * .085, -.085, w + .235), (s * .092, -.02, w + .33), (s * .085, .07, w + .24)], 16), .004, sat, seg=6) for s in (-1, 1)]
    for l in range(9):
        R = r * (1 - .045 * abs(l - 3)) if l < 7 else r * (.70 - .16 * (l - 7))
        zz = w - .05 - .016 * l
        k = 24
        ph = rs.uniform(0, 6)
        droop = .03 + .045 * l / 9 + (.10 if l > 6 else 0)

        def fn(U, V, R=R, zz=zz, ph=ph, droop=droop):
            a = U * TAU
            q = .10 + (R - .10) * V
            f = V * (.016 * np.sin(k * a + ph) + .010 * np.sin((k * 1.7) * a + ph * 2))
            pts = 1 - .035 * V ** 6 * np.abs(np.sin(a * 30))
            return q * pts * np.cos(a), q * pts * np.sin(a), zz - droop * V ** 2 + f
        ob.append(sheet(fn, 260, 12, M.tulle(net, .55 if l < 2 else .42), wrap_u=True))
    b = ball(.0055, M.glass('#ffffff', 0, 1.9) if trim is None else g, seg=10)
    for i in range(80):
        a, q = rs.uniform(0, TAU), r * rs.uniform(.35, .92)
        dup(b, (q * math.cos(a), q * math.sin(a), w - .040 - .03 * (q / r) ** 2)).parent = None
        ob.append(bpy.data.objects[-1]) if False else None
    remove(b)
    if stand:
        ob += [lathe([(0, 0), (.13, 0), (.135, .01), (.05, .035), (.016, .06), (.014, w - .1), (.03, w - .06), (0, w - .05)], g, 40, smooth_pts=40), lathe([(0, w + .24), (.045, w + .245), (.05, w + .26), (.03, w + .29), (.010, w + .31), (.022, w + .335), (0, w + .36)], g, 32, smooth_pts=30)]
    return group(ob, 'tutu')


def pointe(col='#e3aFA8', side=1, ribbon=True, l=.235):
    """Pointe shoe standing on its box, toe down; origin at the toe tip. Ribbons trail up to z = .55."""
    sat = M.satin(col)
    n, k = 70, 36
    t = np.linspace(0, 1, n)
    wx = np.interp(t, [0, .02, .10, .30, .55, .80, .95, 1], [.016, .024, .031, .039, .030, .031, .026, .010])
    dy = np.interp(t, [0, .02, .10, .30, .55, .80, .95, 1], [.013, .020, .025, .030, .034, .037, .030, .012])
    cy = .018 * np.sin(t * pi) * 1.0
    th = np.linspace(0, TAU, k, endpoint=False)
    V = np.stack([wx[:, None] * np.cos(th), cy[:, None] + dy[:, None] * np.sin(th), np.repeat((t * l)[:, None], k, 1)], -1)
    # opening: front (y<0) above t=.34
    keep = []
    for i in range(n - 1):
        for j in range(k):
            a = th[j] + pi / k
            f = -math.sin(a)
            edge = .30 + .10 * (1 - max(f, 0)) ** 2 + (.5 if f < .15 else 0) * (1 if t[i] < .93 else 1)
            if f > .12 and t[i] > edge and t[i] < .955:
                continue
            j2 = (j + 1) % k
            keep.append((i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j))
    o = mesh('pointe', V.reshape(-1, 3), keep, [sat, M.linen('#efe0cf')], 180)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = .0025
    m.material_offset = 1
    ob = [o, box(.036, .004, l * .55, M.leather('#c9a88a', .6), .002, loc=(0, .056, l * .30))]
    if ribbon:
        for s in (-1, 1):
            ob.append(sheet(lambda U, V, s=s: (s * .028 + .035 * np.sin(V * 9 + s) * V * s + .010 * (U - .5), .02 - .02 * V + .012 * (U - .5) * 2 * np.cos(V * 9), l * .72 + V * .34 + .010 * np.sin(V * 5)), 3, 50, sat, thick=.0006))
        b = bow(.05, sat)
        b.location = (0, -.025, l * .36)
        ob.append(b)
    return group(ob, 'pointe')


def gear(r=.2, teeth=24, th=.03, mat=None, spokes=5, hub=None):
    mat = mat or M.metal('brass', .22)
    m = TAU / teeth
    out = []
    d = 2.2 * r / teeth
    for i in range(teeth):
        a = i * m
        for f, q in ((-.25, r - d), (-.16, r + d * .1), (-.09, r + d), (.09, r + d), (.16, r + d * .1), (.25, r - d)):
            out.append((q * math.cos(a + f * m * 1.0), q * math.sin(a + f * m * 1.0)))
    holes = []
    ri, ro = r * .24, r * .78
    for i in range(spokes):
        a0, a1 = TAU * i / spokes + .16, TAU * (i + 1) / spokes - .16
        w0 = .16 * (ro / ri - 1) * .35
        A = np.linspace(a0 + .02, a1 - .02, 12)
        B = np.linspace(a0 + w0, a1 - w0, 8)
        holes.append([(ro * math.cos(t), ro * math.sin(t)) for t in A] + [(ri * math.cos(t), ri * math.sin(t)) for t in B[::-1]])
    o = shape([out], th, mat, th * .08, holes=holes)
    h = lathe([(0, -th * .9), (r * .12, -th * .9), (r * .14, -th * .7), (r * .14, th * .7), (0, th * .7)], hub or M.metal('steel', .15), 36, angle=30)
    h.rotation_euler = (pi / 2, 0, 0)
    j = lathe([(0, 0), (r * .055, 0), (r * .05, .006), (0, .010)], M.lacquer('#8a0f2a', .05), 24)
    j.rotation_euler = (pi / 2, 0, 0)
    j.location = (0, -th * .7, 0)
    return group([o, h, j], 'gear')


def pillar_box(h=1.55):
    """Cast-iron red letter box, generic pattern, no cipher."""
    r = .215
    red = M.lacquer('#a30d12', .12)
    blk = M.lacquer('#0b0b0c', .2)
    ob = [lathe([(0, 0), (r * 1.10, 0), (r * 1.10, .15), (r * 1.06, .165)], blk, 80, angle=30), lathe([(r * 1.06, .16), (r * 1.0, .185), (r, h - .24), (r * 1.03, h - .235), (r * 1.03, h - .215), (r, h - .21), (r * 1.0, h - .165)], red, 80, angle=30),
          lathe([(r * 1.0, h - .17), (r * 1.16, h - .16), (r * 1.19, h - .145), (r * 1.19, h - .105), (r * 1.14, h - .09), (r * 1.06, h - .05), (r * .7, h - .012), (0, h)], red, 80, fn=None, angle=40)]
    n = 40
    for i in range(n):
        a = TAU * i / n
        ob.append(place(ball(1, red, seg=8), (r * 1.19 * math.cos(a), r * 1.19 * math.sin(a), h - .125), (0, 0, math.degrees(a)), (.006, .010, .014)))
    a = np.linspace(-.52, .52, 20)
    def patch(z0, z1, w, m, o, a=a):
        return loft([[(r * o * math.sin(t * w), -r * o * math.cos(t * w), z) for t in a] for z in (z0, z1)], m, 'p', False, False)
    ob += [patch(h - .345, h - .305, 1.0, M.plain('#050505', .9), 1.012)]
    A = np.linspace(-.56, .56, 24)
    ob.append(sheet(lambda U, V: (r * (1.0 + .07 * V) * np.sin((U - .5) * 1.12), -r * (1.0 + .07 * V) * np.cos((U - .5) * 1.12), h - .295 - .012 * V), 24, 3, red, thick=.006))
    fr = [(r * 1.012 * math.sin(t), -r * 1.012 * math.cos(t), z) for t, z in [(q, .36) for q in A] + [(q, h - .42) for q in A[::-1]]]
    ob.append(tube(fr, .0045, red, cyclic=True, seg=6))
    ob.append(patch(.95, 1.10, .42, M.lacquer('#f1ead9', .2), 1.014))
    for i in range(6):
        ob.append(patch(1.075 - i * .021, 1.082 - i * .021, .30 if i else .2, M.plain('#1a1a1a'), 1.018))
    ob.append(patch(.30 + .28, .30 + .30, .06, M.metal('brass'), 1.016))
    ob.append(place(cyl(.018, .010, M.metal('brass', .2), .002, 28), (r * .30, -r * .97, .70), (90, 0, 16)))
    return group(ob, 'pillarbox')


def barrel(r=.24, h=.64, mat=None, lying=False):
    m = mat or M.wood('oak', 1.4, .55, .05, axis='Z')
    n = 26
    t = np.linspace(0, 1, 26)
    R = r * (.84 + .16 * np.sin(t * pi))
    th = np.linspace(0, TAU, n * 8, endpoint=False)
    gap = 1 - .010 * np.exp(-((((th * n / TAU) % 1) - .5) / .09) ** 2)
    V = np.stack([R[:, None] * gap * np.cos(th), R[:, None] * gap * np.sin(th), np.repeat((t * h)[:, None], len(th), 1)], -1)
    ob = [mesh('staves', V.reshape(-1, 3), grid_faces(len(th), 26, wrap_u=True), m, 50)]
    ir = M.metal('iron', .45)
    for z in (.02, .15, .30, .70, .85, .98):
        q = r * (.84 + .16 * math.sin(z * pi)) * 1.004
        q2 = r * (.84 + .16 * math.sin(min(z + .055, 1) * pi)) * 1.004
        z0 = min(z, .945) * h
        ob.append(lathe([(q, z0), (q + .004, z0 + .001), (q2 + .004, z0 + h * .05), (q2, z0 + h * .052)], ir, 64, angle=30))
    lid = M.wood('oak', 1.4, .55, .05, axis='X')
    ob += [lathe([(0, h * .965), (r * .83, h * .965)], lid, 64), lathe([(0, h * .035), (r * .83, h * .035)], lid, 64)]
    g = group(ob, 'barrel')
    if not lying:
        return g
    g.rotation_euler = (pi / 2, 0, 0)
    g.location = (0, h / 2, r)
    tap = group([cyl(.012, .06, M.metal('brass'), .001, 20), place(cyl(.007, .05, M.metal('brass'), .001, 16), (0, 0, .045), (90, 0, 0)), box(.012, .012, .045, M.metal('brass'), .003, loc=(0, 0, .055))], 'tap')
    tap.rotation_euler = (pi / 2, 0, 0)
    tap.location = (0, -h / 2 + .02, r * .42)
    return group([g, tap], 'barrelL')


def rack(w, h, d, mat, cell=.13, fill=.92, seed=0):
    """Diamond-lattice wine rack with bottles lying neck-out."""
    rs = np.random.RandomState(seed)
    ob = [box(.03, d, h, mat, .003, loc=(s * (w / 2 - .015), 0, 0)) for s in (-1, 1)] + [box(w, d, .03, mat, .003, loc=(0, 0, z)) for z in (0, h - .03)]
    k = cell * math.sqrt(2)
    for sg in (-1, 1):
        for i in range(-int(h / k) - 1, int(w / k) + int(h / k) + 2):
            x0 = -w / 2 + i * k
            pts = []
            for t in np.linspace(0, h, 60):
                x = x0 + t if sg > 0 else x0 + h - t
                if -w / 2 + .01 < x < w / 2 - .01 and .02 < t < h - .02:
                    pts.append((x, t))
            if len(pts) > 3:
                (xa, za), (xb, zb) = pts[0], pts[-1]
                L = math.hypot(xb - xa, zb - za)
                b = box(L, d * .96, .012, mat, .001, base=False)
                b.location = ((xa + xb) / 2, 0, (za + zb) / 2)
                b.rotation_euler = (0, -math.atan2(zb - za, xb - xa), 0)
                ob.append(b)
    gl = [M.lacquer('#0a1a0e', .06), M.lacquer('#1a0c06', .06), M.lacquer('#10240f', .06)]
    cp = [M.metal('gold', .3), M.lacquer('#6a0f16', .25), M.lacquer('#14110f', .3), M.lacquer('#1c3a2c', .3), M.lacquer('#c9a45a', .3)]
    pr = []
    for i in range(6):
        p = group([lathe([(0, .30), (.0135, .30), (.0165, .294), (.0165, .23), (.030, .205), (.038, .185), (.038, .02), (0, .02)], gl[i % 3], 32, angle=60), lathe([(.0172, .225), (.0178, .296), (.0150, .302), (0, .302)], cp[i % 5], 28, angle=40)], 'b')
        pr.append(p)
    r = 0
    z = k / 2
    while z < h - .05:
        x = -w / 2 + (k / 2 if r % 2 == 0 else k)
        while x < w / 2 - .05:
            if rs.rand() < fill and z > .06:
                for j, (dx, dz) in enumerate(((0, -.036),) if rs.rand() < .5 else ((-.030, -.016), (.030, -.016))) if cell > .16 else enumerate(((0, -.022),)):
                    o = dup_tree(pr[int(rs.randint(6))])
                    o.location = (x + dx, .14, z + dz)
                    o.rotation_euler = (pi / 2, 0, rs.uniform(-.03, .03))
                    ob.append(o)
            x += k
        z += k / 2
        r += 1
    for p in pr:
        hide_tree(p)
    return group(ob, 'rack')


def dup_tree(e):
    """Linked copy of a group (one level)."""
    n = bpy.data.objects.new(e.name, None)
    link(n)
    for ch in e.children:
        q = ch.copy()
        link(q)
        q.hide_render = False
        q.parent = n
    return n


def hide_tree(e):
    for ch in e.children_recursive:
        ch.hide_render = True


def beer_pump(kind=0):
    """Hand-pull: turned handle, brass collar, enamel badge."""
    br = M.metal('brass', .14)
    h = [M.lacquer('#0b0a0a', .08), M.ceramic('#efe9dc'), M.wood('mahogany', 3, .2, .6)][kind % 3]
    ob = [box(.07, .10, .012, br, .003), lathe([(0, .01), (.028, .01), (.030, .03), (.022, .06), (.018, .12), (.022, .125), (.022, .135), (.012, .14)], br, 36, smooth_pts=30),
          lathe([(0, .135), (.013, .135), (.015, .15), (.021, .22), (.0235, .27), (.017, .325), (.012, .335), (.016, .345), (.013, .362), (0, .367)], h, 36, smooth_pts=40), lathe([(.0205, .205), (.0232, .208), (.0232, .216), (.0212, .219)], br, 36),
          tube(spline([(0, -.02, .10), (0, -.075, .105), (0, -.09, .08), (0, -.092, .02)], 18), .0075, br, seg=10)]
    a = np.linspace(0, TAU, 28, endpoint=False)
    c = [('#7a0f16', '#e0be6a'), ('#12305e', '#e8e2d2'), ('#1c3f2c', '#e0be6a')][kind % 3]
    p = shape([[(.036 * math.cos(t), .044 * math.sin(t) + (.008 if abs(math.cos(t)) > .6 else 0)) for t in a]], .006, M.lacquer(c[0], .15), .002)
    p.location = (0, -.030, .100)
    q = shape([[(.026 * math.cos(t), .032 * math.sin(t)) for t in a]], .004, M.lacquer(c[1], .2), .001)
    q.location = (0, -.034, .100)
    return group(ob + [p, q], 'pump')


def espresso(w=.78, mat=None):
    """Two-group lever machine, polished steel and brass eagle-less dome."""
    st, br, bk = M.metal('chrome', .10), M.metal('brass', .14), M.lacquer('#0b0b0c', .15)
    en = mat or M.lacquer('#0f3a32', .10)
    ob = [box(w, .46, .10, st, .012, 3, loc=(0, 0, .03)), box(w * .96, .40, .008, M.metal('steel', .35), .001, loc=(0, -.02, .13)), box(w * .96, .24, .30, en, .02, 4, loc=(0, .10, .13)), box(w, .46, .045, st, .015, 4, loc=(0, 0, .43)), box(w * .98, .44, .012, br, .004, loc=(0, 0, .420))]
    for i in range(18):
        ob.append(box(.012, .20, .010, bk, .001, loc=(-w * .44 + i * w * .88 / 17, -.12, .134)))
    for s in (-1, 1):
        x = s * w * .20
        ob += [cyl(.040, .05, st, .004, 36, loc=(x, -.10, .32)), lathe([(0, .285), (.036, .285), (.040, .295), (.040, .325), (0, .325)], br, 36), tube([(x, -.13, .305), (x, -.26, .295)], .012, bk, radii=[.8, 1.1], seg=12),
               tube([(x, -.10, .37), (x, -.13, .60)], .008, st), tube([(x, -.13, .60), (x, -.145, .72)], .013, M.wood('walnut', 3), radii=[.8, 1.1, .9], seg=12), lathe([(0, .36), (.028, .36), (.028, .55), (.02, .57), (0, .57)], st, 32)]
        ob[-1].location = (x, -.09, 0)
        ob[-5].location = (x, -.10, 0)
        c = cup(.036, .055)
        c.location = (x, -.11, .142)
        ob.append(c)
        ob.append(tube(spline([(s * w * .43, -.10, .38), (s * w * .47, -.20, .34), (s * w * .46, -.21, .20)], 16), .006, st))
        ob.append(ball(.018, bk, (s * w * .43, -.21, .39), 18))
    ob += [place(cyl(.045, .018, br, .003, 40), (0, -.015, .30), (90, 0, 0)), place(cyl(.038, .004, M.plain('#f3ecd9'), 0, 40), (0, -.032, .30), (90, 0, 0)), tube([(0, -.037, .30), (.018, -.037, .322)], .002, bk, seg=4)]
    for i in range(7):
        for j in range(2):
            c = cup(.036, .05, saucer=False, coffee=False)
            c.location = (-w * .42 + i * w * .14, -.06 + j * .11, .475)
            ob.append(c)
            if (i + j) % 3:
                c = cup(.036, .05, saucer=False, coffee=False)
                c.location = (-w * .42 + i * w * .14, -.06 + j * .11, .518)
                ob.append(c)
    for x in (-w * .44, w * .44):
        for y in (-.18, .18):
            ob.append(cyl(.018, .035, bk, .003, 20, loc=(x, y, 0)))
    return group(ob, 'espresso')


def fireplace(w=1.35, h=1.12, mat=None, fire=True):
    """Marble chimneypiece with coal fire. Back at y=0, projects to -y."""
    m = mat or M.marble('white', 1.1, .25)
    ob = []
    for s in (-1, 1):
        x = s * (w / 2 - .12)
        ob += [box(.22, .16, h - .16, m, .004, loc=(x, -.08, 0)), box(.25, .19, .10, m, .006, loc=(x, -.095, 0)), box(.12, .02, h - .42, m, .008, loc=(x, -.165, .16)), box(.24, .19, .035, m, .010, 3, loc=(x, -.095, h - .20))]
        ob.append(place(lathe([(0, 0), (.045, 0), (.05, .008), (.02, .02), (.0, .022)], m, 32), (x, -.16, h - .115), (90, 0, 0)))
    ob += [box(w - .3, .14, .20, m, .004, loc=(0, -.07, h - .20)), box(w + .12, .27, .045, m, .014, 4, loc=(0, -.135, h - .02)), box(w + .04, .22, .03, m, .010, 3, loc=(0, -.11, h - .05)), box(.40, .02, .10, m, .008, 3, loc=(0, -.145, h - .155))]
    bw, bh = w - .46, h - .20
    ob += [box(bw, .02, bh, M.plain('#0a0706', .95), 0, loc=(0, -.005, 0)), box(w + .3, .42, .025, M.plain('#1a1818', .35), .004, loc=(0, -.30, 0))]
    ir = M.metal('iron', .4)
    ob += [box(bw * .98, .04, .05, ir, .006, loc=(0, -.13, .16))] + [tube([(x, -.15, .06), (x, -.15, .23)], .006, ir, seg=6) for x in np.linspace(-bw * .42, bw * .42, 11)]
    for s in (-1, 1):
        ob.append(lathe([(0, .02), (.026, .02), (.012, .05), (.014, .26), (.028, .285), (.014, .31), (.024, .34), (0, .37)], M.metal('brass', .15), 28, smooth_pts=40))
        ob[-1].location = (s * bw * .47, -.17, 0)
    if fire:
        rs = np.random.RandomState(3)
        for i in range(44):
            hot = rs.rand()
            o = sdfless_rock(.030 + .02 * rs.rand(), i, M.emit('#ff5a14', .5 + 5 * hot ** 3) if hot > .45 else M.plain('#0c0a09', .9))
            o.location = (rs.uniform(-bw * .40, bw * .40), -.08 + rs.uniform(-.04, .04), .19 + rs.uniform(0, .05))
            ob.append(o)
        for i in range(15):
            x = rs.uniform(-bw * .36, bw * .36)
            H = rs.uniform(.12, .30) * (1.15 - abs(x) / (bw * .5))
            f = tube(spline([(x, -.08, .20), (x + rs.normal(0, .02), -.08, .20 + H * .4), (x + rs.normal(0, .03), -.08, .20 + H * .8), (x + rs.normal(0, .04), -.08, .20 + H)], 20), .030, M.emit(['#ff8a2a', '#ffb347', '#ff6a1a'][i % 3], 3.2, .65), radii=[.6, 1.0, .5, .04], seg=10)
            ob.append(nodepth(f))
        ob.append(point((0, -.16, .34), 16, kelvin(2000), .10))
        ob.append(point((0, -.42, .30), 6, kelvin(2000), .12))
    return group(ob, 'fireplace')


def sdfless_rock(r, seed, mat):
    rs = np.random.RandomState(seed)
    o = ball(r, mat, seg=10)
    co = np.array([v.co for v in o.data.vertices])
    co *= (1 + .28 * noise1(co[:, 0] * 60 + co[:, 1] * 37 + co[:, 2] * 51 + seed, seed))[:, None]
    co *= rs.uniform(.7, 1.2, 3)
    o.data.vertices.foreach_set('co', co.ravel())
    return o


def stocking(h=.42, mat=None, cuff=None, seed=0):
    from .. import sdf
    m = mat or M.knit('#8f1019')
    c = sdf.cone
    k = h / .42
    P = [c((0, 0, .42), (.005, 0, .16), .066, .058), (c((.005, 0, .14), (.10, 0, .062), .060, .052), .04), (c((.10, 0, .062), (.135, 0, .058), .050, .046), .03)]
    o = sdf.build(P, .03, .006, m, 'stocking')
    o.scale = (1, .55, 1)
    f = cuff or M.fur('#efe8dc')
    c1 = lathe([(.070, .33), (.078, .335), (.079, .43), (.072, .437), (.060, .43)], f, 40, squash=.62)
    lp = tube(spline([(-.06, 0, .43), (-.075, 0, .49), (-.05, 0, .48), (-.052, 0, .43)], 16), .004, m, seg=6)
    return place(group([o, c1, lp], 'stocking'), scale=k)


def disco(r=.16):
    """Mirror ball: real flat facets."""
    V, F = [], []
    n = int(pi * r / .016)
    for i in range(n):
        a0, a1 = pi * i / n + .02 / n * pi, pi * (i + 1) / n - .02 / n * pi
        k = max(3, int(TAU * r * math.sin((a0 + a1) / 2) / .016))
        for j in range(k):
            b0, b1 = TAU * (j + .04) / k, TAU * (j + .96) / k
            s = len(V)
            for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                V.append((r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * math.cos(a)))
            F.append((s, s + 1, s + 2, s + 3))
    o = mesh('disco', V, F, M.metal('chrome', .02), None)
    return group([ball(r * .992, M.plain('#0a0a0c'), seg=40), o, cyl(r * .18, r * .12, M.metal('chrome', .1), .003, 24, loc=(0, 0, r * .97))], 'disco')


def banquette(w=2.4, mat=None, h=1.02, buttons=True, legs=None):
    """Upholstered bench with channelled back."""
    m = mat or M.velvet('#5a1420')
    ob = [box(w, .56, .30, M.wood('walnut', 1.5, axis='X'), .006, loc=(0, 0, 0)), box(w, .58, .16, m, .05, 5, loc=(0, -.02, .30))]
    n = max(3, int(round(w / .16)))
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        ob.append(place(ball(1, m, seg=28), (x, .22, .72), (-6, 0, 0), (w / n * .54, .075, .34)))
    ob.append(box(w, .10, .05, M.wood('walnut', 1.5, axis='X'), .012, 3, loc=(0, .27, h - .02)))
    return group(ob, 'banquette')


def chalkboard(w=.9, h=.7, lines=(), title='', fmat=None, fnt='amatic-sc'):
    f = fmat or M.wood('oak', 1.5)
    n = M.N('slate')
    v = n.noise(n.coord('Object', (3, 3, 1.4)), 3, 5)
    n.set(base=n.mix(v, '#141716', '#2c302e'), rough=.85)
    ob = [box(w, .015, h, n.m, .001)] + [box(w + .06, .03, .035, f, .004, loc=(0, -.004, z)) for z in (-.03, h - .005)] + [box(.035, .03, h, f, .004, loc=(s * (w / 2 + .012), -.004, 0)) for s in (-1, 1)]
    ch = M.plain('#efeade', .95)
    if title:
        t = text(title, fnt, h * .20, ch, .0003, weight=700)
        t.location = (0, -.009, h * .80)
        ob += [t, tube([(-w * .32, -.009, h * .75), (0, -.009, h * .745), (w * .32, -.009, h * .75)], .0016, ch, seg=4)]
    for i, l in enumerate(lines):
        t = text(l, fnt, h * .115, ch, .0003, weight=700)
        t.location = (0, -.009, h * (.62 - i * .60 / max(len(lines), 1)))
        ob.append(t)
    return group(ob, 'chalk')


def rack_glasses(n=8, gap=.085, y=0):
    """Stemmed glasses hanging upside down from brass runners."""
    ob = []
    g = proto('hangglass', lambda: wineglass(.19, .036))
    for i in range(n):
        o = dup_tree(g) if g.type == 'EMPTY' else g.copy()
        o.location = ((i - (n - 1) / 2) * gap, y, 0)
        o.rotation_euler = (pi, 0, 0)
        ob.append(o)
    hide_tree(g)
    ob.append(tube([(-n * gap / 2, y - .02, 0), (n * gap / 2, y - .02, 0)], .004, M.metal('brass')))
    ob.append(tube([(-n * gap / 2, y + .02, 0), (n * gap / 2, y + .02, 0)], .004, M.metal('brass')))
    return group(ob, 'hanging')


def pastry_case(w=1.3, h=.62, d=.50, shelves=2, items=None, frame_=None, seed=0):
    """Glazed counter case, brass framed, lit, with trays of cakes. items(rs, shelf) -> object ~8 cm."""
    rs = np.random.RandomState(seed)
    f = frame_ or M.metal('brass', .16)
    ob = [box(w, d, .03, M.marble('white', 1.5, .15), .003)]
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2):
            ob.append(box(.014, .014, h, f, .002, loc=(x * .99, y * .97, .03)))
    for z in (.03, h + .016):
        ob += [box(w, .014, .014, f, .002, loc=(0, y * .97, z)) for y in (-d / 2, d / 2)] + [box(.014, d, .014, f, .002, loc=(x * .99, 0, z)) for x in (-w / 2, w / 2)]
    ob.append(nodepth(box(w * .98, .003, h - .02, M.pane('#f4fbff', .05), 0, loc=(0, -d * .485, .04))))
    ob.append(nodepth(box(w * .98, d * .96, .004, M.pane('#f4fbff', .05), 0, loc=(0, 0, h + .024))))
    ob.append(box(w * .97, .006, h - .02, M.metal('chrome', .12), 0, loc=(0, d * .47, .04)))
    H = h / (shelves + 0)
    for s in range(shelves):
        z = .035 + s * H
        if s:
            ob.append(box(w * .97, d * .8, .006, M.pane('#e8f6f2', .10), .001, loc=(0, .03, z)))
        ob.append(box(w * .94, .008, .006, M.emit('#ffd9a0', 9), 0, loc=(0, -d * .40, z + H - .035)))
        ob.append(area((0, -d * .36, z + H - .05), (0, .05, z), (w * .9, .04), 2.2, kelvin(3000)))
        x = -w / 2 + .10
        while x < w / 2 - .08:
            tw = .20
            t = box(tw, d * .62, .008, M.metal('silver', .15) if s % 2 else M.ceramic('#f4efe6'), .003, loc=(x + tw / 2 - .02, .0, z + .006))
            ob.append(t)
            k = int(rs.randint(1000))
            for i in range(2):
                for j in range(3):
                    if items is None:
                        continue
                    o = items(np.random.RandomState(k), s)
                    o.location = (x + tw / 2 - .02 + (i - .5) * .088, (j - 1) * .088 - .01, z + .014)
                    o.rotation_euler = (0, 0, rs.uniform(-.2, .2))
                    ob.append(o)
            x += tw + .02
    return group(ob, 'case')
