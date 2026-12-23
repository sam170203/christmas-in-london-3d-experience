"""Toy shop, chocolatier, bookshop, perfumer."""
from .common import *


@window('win_02', 'Toy shop with train, teddy bears and nutcrackers', ['toy', 'luxury'], ["Hartley's Toys", 'The Tin Soldier'], '#7a0f16')
def toys():
    world((.02, .015, .02), 1)
    wall = M.paint('#0f3b42', .5, .15)
    st = B.Stage(M.parquet('oak', 1, .45), wall, ceil=M.plain('#0a1a1e', .9))
    B.panelling(st, wall, 4, .75, gilt=M.metal('gold', .3))
    red = M.velvet('#8a0c14')
    p = B.pelmet(3.1, red, .40, 4, M.metal('gold', .3))
    p.location = (0, .13, 2.60)
    for s in (-1, 1):
        d = B.drape(.62, 2.55, red, 6, .045, 5 + s, gather=(1.05, .42), side=s)
        d.location = (s * 1.27, .22, .03)
    backdrop()
    crate = M.wood('oak', 1.4, axis='X')
    rs = scatter_rs(3)
    # terraces
    st.put(B.plinth(1.25, .62, .46, M.lacquer('#8f1019', .2), cap=M.metal('gold', .25)), -.10, 1.72)
    st.put(T.carousel(.37, .98), -.12, 1.70, 12, .478)
    st.put(T.nutcracker(1.42), -1.08, 1.45, 10)
    st.put(T.nutcracker(1.30, T.BLUE, T.CREAM_, T.BLACK), 1.20, 1.90, -10)
    st.put(S.teddy(1.02, '#a06a36', '#d9b27c', M.satin('#0f4a30')), .74, 1.18, -14)
    st.put(S.teddy(.50, '#c9a068', '#ead2a6', REDSAT(), 3), .26, .92, 12)
    st.put(S.teddy(.38, '#5a3a22', '#a8794a', M.satin('#c9a45a'), 5), 1.22, .74, -24)
    st.put(T.dolls_house(.66, .28, .74), -.72, 1.06, 6, .0)
    # railway: loops round the front on a low viaduct
    y0 = .40
    P = [(-1.72, .98, .36), (-1.32, .52, .36), (-.75, .34, .36), (0, .30, .36), (.72, .34, .36), (1.30, .50, .36), (1.72, .92, .36)]
    st_ = T.train(P, start=.70)
    for px in np.linspace(-1.35, 1.35, 13):
        q = spline(P, 200)
        i = int(np.argmin(abs(q[:, 0] - px)))
        yy = q[i, 1]
        for dy in (-.05, .05):
            tube([(px, yy + dy * 1.7, st.fz(yy)), (px, yy + dy, .352)], .009, crate, seg=6)
        box(.02, .15, .014, crate, .002, loc=(px, yy, .338))
        tube([(px, yy - .075, .10), (px, yy + .055, .30)], .005, crate, seg=6)
    q = spline(P, 80)
    for o in (-.055, .055):
        tube(q + [0, o, -.006], .008, crate, seg=6)
    st.put(T.drum(.11, .15), -.28, .72, 8)
    st.put(T.blocks('LONDON', .085), -.20, .13, 3)
    st.put(T.top_(.075, T.BLUE), .62, .14)
    st.put(T.top_(.055, '#c9881a'), .80, .20)
    st.put(T.rocking_horse(.92), -1.10, .72, 18)
    for (x, y, z, r, a, b) in ((-.62, 1.5, 2.06, .21, T.RED, T.CREAM_), (.52, 1.7, 2.02, .17, T.BLUE, '#d9b25a'), (.12, 1.1, 2.24, .11, T.GREEN, T.CREAM_)):
        o = T.balloon(r, a, b)
        o.location = (x, y, z)
        X.hang(o, 2.6)
    st.put(X.gift(.24, .22, .18, M.wrap('#0f4a30', '#e2c27a', 'dots'), REDSAT(), seed=2), 1.36, .30, -12)
    st.put(X.gift(.18, .18, .12, M.wrap('#ecdfc6', '#8f1019', 'stripes', metal2=False), REDSAT(), seed=3), 1.34, .31, 10, .182)
    st.put(X.gift(.20, .20, .20, M.wrap('#8f1019', '#e2c27a', 'thin'), GOLDSAT(), seed=4), -1.38, .24, 12)
    for i in range(5):
        c = D.candy_cane(.46 + .08 * (i % 2), .016)
        st.put(c, .42 + .055 * i, 1.62, -20 + i * 14, .0)
    gx = np.linspace(-1.40, 1.40, 9)
    G.garland([(x, 2.26, 2.10 - .16 * abs(math.sin((x + 1.4) / 2.8 * pi * 3))) for x in gx], .8, 2, True, 'red', .2)
    key(-.1, 1.5, .95, 150, .5, y=.40)
    key(-1.08, 1.4, .8, 130, -.45, y=.40)
    key(.80, 1.15, .6, 170, .25, y=.36)
    key(1.2, 1.8, .8, 130, .75, y=.40)
    key(-.72, 1.0, .5, 80, -1.0, y=.36)
    for x in (-1.0, -.3, .4, 1.1):
        spot((x, .34, 2.5), (x, .40, .3), 44, kelvin(3000), 50, .9, .03)
    for x in (-1.1, 0, 1.1):                              # warm wash on velvet and front row from outside the glass
        spot((x, -1.6, 2.2), (x, .4, 1.0), 46, kelvin(3000), 60, .9, .2)
    wash(p=85, k=3300)
    sides(22)
    fill(9)


@window('win_03', 'Chocolatier with copper, cocoa and towers of boxes', ['luxury', 'food'], ['Ashcombe & Rye', 'Delafield Chocolatiers'], '#2a130c')
def chocolate():
    world((.02, .012, .012), 1)
    wall = M.paint('#3a1a22', .45, .2)
    st = B.Stage(M.marble('black', .7, .35), wall, ceil=M.plain('#12080a', .9))
    sh, zs = B.shelf_unit(2.86, 2.05, M.wood('walnut', 1.2, axis='X'), 5, .30, M.wood('dark', 1), led=True, bays=4, strength=3.5)
    sh.location = (0, 2.03, st.fz(2.05) + .02)
    B.panelling(st, wall, 4, 0)
    backdrop()
    rs = scatter_rs(5)
    pal = [('#4a0d18', '#d9a86a'), ('#0f3a3e', '#d9a86a'), ('#d9b3a4', '#5a1a20'), ('#1d0f0c', '#c98a5a'), ('#efe1cc', '#8a5a3a')]
    papers = [M.wrap(a, b, k) for (a, b), k in zip(pal, ('plain', 'thin', 'dots', 'plain', 'diag'))]
    ribs = [M.satin('#c98a5a', .22), M.satin('#7a1520'), M.satin('#e6cfa6'), M.satin('#d9a86a', .22)]
    base = st.fz(2.05) + .02
    for r, z in enumerate(zs[:5]):
        x = -1.36
        while x < 1.32:
            k = rs.randint(5)
            n = rs.randint(1, 4)
            w = rs.uniform(.15, .24)
            if x + w > 1.38:
                break
            if rs.rand() < .22:
                o = D.tin(.05, .16, M.lacquer(['#4a0d18', '#0f3a3e', '#1d0f0c'][rs.randint(3)], .2), M.metal('copper', .2), M.metal('copper', .2))
                w = .13
            else:
                h = rs.uniform(.045, .075)
                o = X.pile([(w * (1 - .08 * j), .18 * (1 - .06 * j), h, papers[(k + j) % 5], ribs[(k + j) % 4], 'cross') for j in range(n)], int(rs.randint(99)), .004)
            o.location = (x + w / 2, 2.18, base + z)
            x += w + rs.uniform(.03, .07)
    cop = M.metal('copper', .16)
    mk = lambda r_: H.proto(('tr', int(r_.randint(8))), lambda: D.truffle(0))
    for k in range(8):
        H.proto(('tr', k), lambda k=k: D.truffle(k))
        remove(bpy.data.objects[-1]) if False else None
    # centre: a conical tree of truffles
    st.put(B.drum(.36, .52, M.marble('pink', 1.5), cop), 0, 1.20)
    st.put(D.cake_stand(.30, .16, cop), 0, 1.20, 0, .534)
    z0 = st.fz(1.2) + .534 + .165
    cone_m = lathe([(0, 0), (.225, 0), (.02, .98), (0, 1.0)], M.chocolate('#241009'), 48)
    cone_m.location = (0, 1.20, z0)
    n = 21
    tr = {k: H.proto(('tr', k), lambda: None) for k in range(8)}
    for i in range(n):
        f = i / n
        R = .235 * (1 - f) + .018
        m = max(5, int(TAU * R / .043))
        for j in range(m):
            a = TAU * (j + .5 * (i % 2)) / m
            o = tr[int(rs.choice(8, p=[.22, .05, .16, .13, .22, .06, .10, .06]))].copy()
            link(o)
            o.hide_render = False
            o.location = (R * math.cos(a), 1.20 + R * math.sin(a), z0 + .030 + f * .97)
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = Vector((math.cos(a), math.sin(a), .23)).to_track_quat('Z', 'X')
            o.scale = (1.35,) * 3
    for o in tr.values():
        o.hide_render = True
    s = G.star(.085, M.metal('gold', .15))
    s.location = (0, 1.2, z0 + 1.07)
    # stepped plinths either side
    for sg in (-1, 1):
        st.put(B.plinth(.46, .46, .80, M.lacquer('#2a0c14', .25), cap=cop), sg * .80, 1.46, sg * 4)
        st.put(B.plinth(.52, .44, .46, M.lacquer('#4a0d18', .25), cap=cop), sg * 1.02, 1.02, sg * -6)
        st.put(B.plinth(.56, .40, .20, M.marble('pink', 1.5), cap=cop), sg * .62, .66, sg * 5)
    p = papers
    st.put(X.pile([(.36, .34, .12, p[0], ribs[0], 'cross'), (.29, .27, .11, p[2], ribs[1], 'cross'), (.22, .21, .10, p[1], ribs[0], 'cross'), (.15, .15, .09, p[4], ribs[1], 'cross')], 1), -.80, 1.46, 6, .82)
    st.put(X.pile([(.34, .33, .10, p[1], ribs[3], 'cross'), (.29, .28, .10, p[4], ribs[1], 'cross'), (.24, .23, .10, p[0], ribs[0], 'cross'), (.18, .18, .09, p[3], ribs[2], 'cross'), (.12, .12, .08, p[2], ribs[1], 'cross')], 2), .80, 1.46, -8, .82)
    c1 = D.choc_box(6, 4, p[0], True, ribs[0], 1, 66)
    st.put(c1, -1.04, .98, 8, .485)
    c1.scale = (1.45,) * 3
    c2 = D.choc_box(5, 4, p[1], True, ribs[3], 2, 66)
    st.put(c2, 1.04, .98, -10, .485)
    c2.scale = (1.5,) * 3
    st.put(D.cake_stand(.16, .13, M.ceramic('#e9d3c4'), True), -.62, .68, 0, .222)
    st.put(D.cake('chocolate', .115, .085), -.62, .68, 0, .222 + .134)
    st.put(D.cake_stand(.16, .13, cop), .62, .68, 0, .222)
    pr = D.pyramid(5, lambda r_: G.dup(tr[int(r_.choice([0, 2, 4, 6]))]) if False else _t(tr, r_), .026, 1.75, 3)
    st.put(pr, .62, .68, 20, .222 + .130)
    # foreground: copper pans, open boxes, cinnamon-coloured ribbons
    pan = lathe([(0, .004), (.10, 0), (.115, .012), (.13, .085), (.136, .087), (.126, .014), (.10, .008), (0, .010)], cop, 64)
    st.put(pan, -.18, .42)
    tube(spline([(.0, .30, .10), (.12, .20, .13), (.24, .10, .11)], 20), .008, M.metal('oldbrass')).location = (-.12, .10, .02)
    for i in range(46):
        a, q = rs.uniform(0, TAU), .095 * math.sqrt(rs.rand())
        o = _t(tr, rs)
        o.location = (-.18 + q * math.cos(a), .42 + q * math.sin(a), st.fz(.42) + .018 + .028 * rs.rand() + .02 * (1 - q / .1))
        o.rotation_euler = rs.uniform(-.6, .6, 3)
    c3 = D.choc_box(6, 5, p[2], True, ribs[1], 5, 70)
    st.put(c3, .22, .44, -12)
    c3.scale = (1.25,) * 3
    st.put(X.gift(.26, .26, .16, p[3], ribs[0], seed=8), -1.28, .46, 16)
    st.put(X.gift(.20, .20, .12, p[4], ribs[1], seed=9), -1.02, .30, -14)
    st.put(X.gift(.30, .22, .14, p[0], ribs[2], seed=10), 1.22, .46, -14)
    st.put(X.gift(.16, .16, .14, p[1], ribs[0], seed=11), .98, .28, 20)
    key(0, 1.1, 1.3, 150, .55, a=30)
    key(0, 1.1, .6, 60, -.6, a=40)
    for s in (-1, 1):
        key(s * .8, 1.4, 1.1, 90, s * .3, a=30)
        key(s * 1.04, .95, .6, 60, s * .7, a=32)
    for x in (-1.15, -.3, .3, 1.1):
        spot((x, .06, 2.5), (x, .45, .2), 36, kelvin(2900), 40, .9, .03)
    for x in (-1.1, -.4, .4, 1.1):
        spot((x, .75, 2.5), (x * 1.02, 2.2, 1.45), 60, kelvin(3000), 62, .9, .04)
    back((-1, 1), 22, 3400)
    sides(20, 2900)
    fill(7, 3000)


def _t(tr, rs):
    o = tr[int(rs.randint(8))].copy()
    link(o)
    o.hide_render = False
    o.scale = (1.25,) * 3
    return o


@window('win_04', 'Bookshop: green velvet armchair by lamplight', ['book', 'luxury'], ['Whitlock & Daughters', 'Candlewick Books'], '#14281e')
def bookshop():
    world((.012, .012, .012), 1)
    wd = M.wood('walnut', 1.1, axis='Z')
    st = B.Stage(M.parquet('dark', 1, .4), wd, ceil=M.plain('#0c0705', .9))
    base = st.fz(2.0)
    sh, zs = B.shelf_unit(2.90, 2.28, wd, 6, .34, M.wood('dark', 1), bays=4, t=.03)
    sh.location = (0, 2.02, base)
    rug = box(1.9, 1.35, .012, M.wool('#5a1216', '#1a2a3a', 'tartan', 2.2), .004, loc=(.05, 1.02, 0))
    rug.location = (.1, .95, st.fz(.95) + .004)
    rug.rotation_euler = (math.atan(st.rake / st.back), 0, 0)
    backdrop()
    rs = scatter_rs(7)
    for r, z in enumerate(zs):
        for b in range(4):
            x = -1.45 + 2.9 * (b + .5) / 4
            if rs.rand() < .10:
                o = H.book_stack(5, int(rs.randint(99)))
                o.location = (x + rs.uniform(-.1, .1), 2.13, base + z)
                continue
            w = .66 if rs.rand() < .7 else rs.uniform(.34, .52)
            o = H.book_row(w, int(r * 10 + b), .30)
            o.location = (x - (.66 - w) / 2, 2.10, base + z)
            if w < .6:
                k = [lambda: H.mantel_clock(.20), lambda: Z.globe(.07), lambda: X.candlestick(.12, None, .10), lambda: G.eucalyptus(.2, 3)][rs.randint(4)]()
                k.location = (x + w / 2 + .02, 2.14, base + z)
    ch = H.wingback(M.velvet('#17503c'), piping=M.velvet('#0c2a20'), scale=1.06)
    st.put(ch, .22, 1.22, -24)
    c = S.cushion(.40, .40, .16, M.wool('#8a1620', '#1d3a2c', 'tartan', .6), seed=2)
    c.location = (.24, 1.10, st.fz(1.2) + .70)
    c.rotation_euler = (math.radians(-14), 0, math.radians(-24))
    thr = S.sheet(lambda U, V: (-.02 + .34 * (U - .5), .02 * np.sin(U * 14) * V + np.where(V < .4, -.09 + .1 * V, -.05 - .10 * (V - .4) - .02), np.where(V < .4, .02 * np.sin(V * 7), -.95 * (V - .4))), 40, 50, M.knit('#d9c9a8', 1.0), thick=.010)
    thr.rotation_euler = (0, 0, math.radians(-24 + 90))
    thr.location = (.62, 1.05, st.fz(1.2) + .715)
    st.put(H.round_table(.23, .60, M.wood('mahogany', 2), M.wood('mahogany', 2)), -.52, 1.06)
    zt = st.fz(1.06) + .60
    l = H.lamp(.56, 'gourd', M.ceramic('#8a2a1a'), '#f0d8a8', 3.4, .19, 20)
    l.location = (-.56, 1.12, zt)
    b = H.open_book(.24, .17)
    b.location = (-.44, .95, zt)
    b.rotation_euler = (0, 0, .2)
    cu = H.cup()
    cu.location = (-.66, .94, zt)
    # stacks on the floor
    for x, y, n, s in ((-.98, .62, 9, 1), (-1.24, .56, 6, 2), (-.80, .36, 4, 3), (1.02, .60, 11, 4), (1.26, .50, 7, 5), (.80, .36, 5, 6), (-1.36, 1.0, 13, 8), (1.38, 1.0, 14, 9)):
        o = H.book_stack(n, s)
        st.put(o, x, y, rs.uniform(-14, 14))
        o.scale = (1.15,) * 3
    st.put(H.lantern(.34), -1.0, .58, 10, .37)
    t = S.teddy(.34, '#9a6a3a', '#d9b27c', REDSAT())
    st.put(t, 1.03, .60, -10, .455)
    o = H.open_book(.36, .26)
    st.put(o, .1, .40, -12, .03)
    o.rotation_euler = (math.radians(24), 0, math.radians(-10))
    gl = X.candlestick(.10, None, .12)
    st.put(gl, .80, .36, 0, .20)
    # tree in the corner
    st.put(G.tree(1.72, .50, 4, 'red', 44, 120, 'star', pot=M.wicker('#8a5a2c')), 1.10, 1.62)
    st.put(X.gift(.26, .22, .16, M.wrap('#1d3a2c', '#e2c27a', 'thin'), REDSAT(), seed=2), .62, .62, -12)
    st.put(X.gift(.20, .16, .05, M.paper('#a8794a'), REDSAT(), seed=3), .60, .62, 14, .162)
    # ladder
    for dx in (-.17, .17):
        tube([(-1.02 + dx, 1.62, st.fz(1.6)), (-1.02 + dx, 2.00, 2.42)], .018, M.wood('oak', 2), seg=8)
    for i in range(8):
        q = (i + 1) / 9
        tube([(-1.19, 1.62 + .38 * q, .19 + 2.23 * q), (-.85, 1.62 + .38 * q, .19 + 2.23 * q)], .013, M.wood('oak', 2), seg=8)
    G.garland([(x, 2.00, 2.36 - .10 * math.cos(x * 4.4) ** 2) for x in np.linspace(-1.42, 1.42, 11)], .85, 5, True, 'red', .17)
    # open books in flight across the top
    for i, (x, y, z, a, b_) in enumerate(((-.25, .8, 2.20, 20, -18), (.18, .55, 2.02, 35, 14), (-.62, .6, 1.92, 15, 26), (.52, .9, 2.30, 28, -8))):
        o = H.open_book(.26, .19, M.leather(['#5a1216', '#14304a', '#1e3d2a', '#6b4a1e'][i]))
        o.location = (x, y, z)
        o.rotation_euler = (math.radians(a + 40), math.radians(b_), math.radians(b_))
        X.hang(o, 2.6)
    key(.22, 1.1, .8, 60, .7, a=34, k=3000)
    key(.1, .4, .1, 26, -.3, a=40)
    key(-1.1, .6, .4, 40, -.6, a=36)
    key(1.1, .7, .5, 60, .6, a=38)
    for x in (-1.1, -.36, .36, 1.1):
        spot((x, 1.62, 2.5), (x, 2.2, .9), 44, kelvin(2800), 90, .9, .03)
        spot((x, .5, 2.5), (x, 2.1, 1.2), 40, kelvin(2900), 60, .9, .04)
    sides(12, 2800)
    fill(4, 2900)


@window('win_05', 'Perfumer: crystal flacons among roses', ['luxury', 'beauty'], ['Rosalind Thorne', 'Maison Everleigh'], '#6d3f45')
def perfume():
    world((.05, .035, .035), 1)
    wall = M.plaster('#d8a79c', .7, .15)
    st = B.Stage(M.marble('pink', .8, .30), wall, ceil=M.plaster('#c99a90', .8))
    B.panelling(st, M.paint('#dbab9f', .45), 3, 0, gilt=M.metal('rose', .2), cornice=True)
    # glowing arched niche
    n_ = B.arch_niche(1.16, 2.02, .10, M.paint('#dbab9f'), rim=M.metal('gold', .15))
    n_.location = (0, 2.22, st.fz(2.2))
    pn = M.N('glowpanel')
    s = pn.node('SeparateXYZ')
    pn.link(pn.coord('Generated'), s.inputs[0])
    pn.set(base=(.9, .6, .5), emit=pn.mix(s.outputs[2], '#ffdcbc', '#e08a76'), emits=.62)
    a = np.linspace(0, pi, 30)
    pl = shape([[(-.58, 0), (.58, 0)] + [(.58 * math.cos(t), 1.44 + .58 * math.sin(t)) for t in a]], .01, pn.m)
    pl.location = (0, 2.33, st.fz(2.2))
    backdrop()
    gold = M.metal('gold', .12)
    rs = scatter_rs(9)
    st.put(B.drum(.30, .50, M.marble('white', 1.2, .2), gold), 0, 1.50)
    big = Z.perfume(1, '#f0a070', gold, 1.02)
    st.put(big, 0, 1.50, 0, .515)
    st.put(B.drum(.21, .82, M.marble('white', 1.2, .2), gold), -.66, 1.62)
    st.put(B.drum(.21, .66, M.marble('white', 1.2, .2), gold), .68, 1.58)
    st.put(B.drum(.24, .34, M.lacquer('#b86a66', .2), gold), -.98, 1.06)
    st.put(B.drum(.24, .46, M.lacquer('#b86a66', .2), gold), 1.02, 1.10)
    st.put(B.drum(.20, .16, M.marble('white', 1.2, .2), gold), -.48, .72)
    st.put(B.drum(.22, .22, M.marble('white', 1.2, .2), gold), .50, .78)
    st.put(Z.perfume(0, '#f2b07a', gold, .40), -.66, 1.60, 14, .835)
    st.put(Z.perfume(4, '#e88a80', gold, .42), .68, 1.56, 0, .675)
    st.put(Z.perfume(5, '#f0a0a0', gold, .32), -.98, 1.04, 0, .355)
    st.put(Z.perfume(3, '#f7c08a', gold, .36), 1.02, 1.08, -8, .475)
    st.put(Z.perfume(2, '#f0b0a0', gold, .24), -.55, .72, 0, .175)
    st.put(Z.perfume(0, '#e8a0a0', gold, .17), -.40, .66, -12, .175)
    st.put(Z.perfume(1, '#f2c08a', gold, .20), .56, .78, 0, .235)
    st.put(Z.perfume(4, '#f0a890', gold, .16), .41, .70, 0, .235)
    for i, (x, y, k, h) in enumerate(((-1.22, .46, 2, .26), (-1.02, .38, 1, .20), (-.80, .30, 0, .17), (-.16, .36, 5, .21), (.12, .30, 3, .20), (.84, .34, 2, .24), (1.02, .44, 4, .19), (1.24, .42, 0, .22), (-1.36, .62, 3, .2))):
        st.put(Z.perfume(k, ['#f2b07a', '#e88a80', '#f7c890', '#f0a0a0'][i % 4], gold if i % 3 else M.metal('rose', .12), h), x, y, rs.uniform(-20, 20))
    # rose garland climbing the arch
    cols = ['#e9b8ac', '#f3ddd0', '#c96a72', '#f7ece2', '#d98a86']
    P = spline([(-.80, 2.05, st.fz(2.1)), (-.72, 2.12, .9), (-.66, 2.14, 1.6), (-.44, 2.14, 2.12), (0, 2.12, 2.34), (.46, 2.14, 2.10), (.68, 2.14, 1.55), (.70, 2.14, 1.2)], 200)
    lf = G.petal(.075, .04, .1, .2, M.leaf('#31502f', '#7a9a6a'))
    for i in range(330):
        t = rs.rand() ** .85
        p = P[int(t * 199)] + rs.normal(0, .050, 3) * [1, .5, 1] * (1.25 - .5 * t)
        if i % 5 < 3:
            o = G.rose(rs.uniform(.030, .062) * (1.2 - .35 * t), cols[rs.randint(5)])
            d = Vector((rs.normal(0, .5), -1, rs.normal(.15, .5)))
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = d.to_track_quat('Z', 'Y')
            o.location = p + [0, -.03, 0]
        else:
            o = dup(lf, p + [0, .01, 0])
            o.rotation_euler = rs.uniform(-1.4, 1.4, 3)
            o.scale = (rs.uniform(.7, 1.4),) * 3
    remove(lf)
    for i in range(70):                                         # loose blooms and petals on the floor
        y = rs.uniform(.12, 1.2)
        x = rs.uniform(-1.4, 1.4)
        o = G.rose(rs.uniform(.026, .05), cols[rs.randint(5)])
        o.location = (x, y, st.fz(y) + .012)
        o.rotation_euler = (rs.normal(0, .5), rs.normal(0, .5), 0)
    for i in range(26):
        b = G.bauble(rs.choice([.03, .045, .06, .085]), [M.metal('rose', .08), M.metal('gold', .08), M.glass('#ffd9c9', 0, 1.3), M.lacquer('#d98a86', .05)][rs.randint(4)], 'plain')
        b.location = (rs.uniform(-1.4, 1.4), rs.uniform(.5, 2.0), rs.uniform(1.85, 2.42))
        X.hang(b, 2.6, gold)
    key(0, 1.4, 1.1, 70, .6, a=30, k=3400)
    key(0, 1.4, 1.1, 40, -.7, a=30, k=3400)
    for s in (-1, 1):
        key(s * .67, 1.5, 1.1, 50, s * .3, a=26, k=3300)
        key(s * 1.0, 1.0, .6, 50, s * .6, a=30, k=3300)
    for x in (-1.1, -.4, .4, 1.1):
        spot((x, .06, 2.5), (x, .42, .2), 26, kelvin(3300), 40, .9, .03)
    wash((-1.2, 1.2), 22, 3500)
    for x in (-.62, 0, .62):
        spot((x * .5, .9, 2.5), (x, 2.1, 2.0 if x == 0 else 1.4), 30, kelvin(3900), 50, .9, .03)
    back((-1.1, 1.1), 26, 4300)
    sides(12, 3500)
    fill(4, 3500)
