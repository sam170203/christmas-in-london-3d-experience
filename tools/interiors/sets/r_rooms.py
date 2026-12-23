"""Upper-floor rooms seen through sash windows at night: 1.2 x 2.0 m opening, 3 m deep."""
from .common import *
from .common import _spot
from .registry import room
from lib import core


def st_(floor, wall, ceil='#8a8378', **k):
    return B.Stage(floor, wall, ceil=M.plain(ceil, .9), rake=.06, taper=.14, drop=.30, back=2.95, spec=core.SPEC)


def cornice(st, mat, z=None):
    y = 2.93
    box(2 * st.halfw(y), .05, .05, mat, .015, 3, loc=(0, y - .02, st.cz(y) - .05))
    box(2 * st.halfw(y), .02, .13, mat, .008, 3, loc=(0, y, st.fz(y)))


def curtains(mat, y=.09, w=.30, h=1.98, tie=.62, n=6, z=0):
    for s in (-1, 1):
        d = B.drape(w, h, mat, n, .045, 3 + s, gather=(.85, tie), side=s) if tie else B.drape(w, h, mat, n, .045, 3 + s)
        d.location = (s * (.60 - w / 2 + .01), y, z)


def lamp_at(st, x, y, h, table=.55, col='#efd2a0', kind='urn', mat=None, glow=2.6, p=9, tw=.20):
    st.put(H.round_table(tw, table, M.wood('walnut', 2), M.wood('walnut', 2)), x, y)
    l = H.lamp(h, kind, mat or M.ceramic('#2c4a5a'), col, glow, h * .32, p)
    st.put(l, x, y, 0, table + .005)


@room('room_01', 'Living room with tree and lamp', ['home'])
def r1():
    world((.02, .016, .012), 1)
    st = st_(M.parquet('oak', 1), M.wrap('#7a8f86', '#92a59a', 'damask', metal2=False))
    cornice(st, M.paint('#e6dfd0'))
    f = B.picture(.42, .52, M.wrap('#22384a', '#c9a87a', 'damask', metal2=False), M.metal('gold', .3))
    f.location = (-.12, 2.93, 1.22)
    backdrop()
    st.put(G.tree(1.42, .44, 3, 'red', 40, 150, 'star', pot=M.wicker()), .22, 1.85)
    lamp_at(st, -.36, 1.9, .44, .52, p=7)
    for i, (x, y, w, h, c, r) in enumerate(((.02, 1.30, .22, .14, '#8f1019', 12), (.28, 1.24, .26, .10, '#1d4030', -8), (.27, 1.25, .17, .10, '#efe4cf', 10), (.44, 1.42, .16, .22, '#c9983e', -14))):
        st.put(X.gift(w, w * .8, h, M.wrap(c, '#e2c27a', ['dots', 'thin', 'stripes', 'plain'][i]), REDSAT() if i % 2 else GOLDSAT(), seed=i), x, y, r, .102 if i == 2 else 0)
    curtains(M.velvet('#6a1a22'), w=.26, tie=.55)
    area((0, 1.2, 1.7), (0, 2.4, .8), (.6, .6), 13, kelvin(2700))
    fill(2, 2700, 1.2, .8)


@room('room_02', 'Half-drawn curtains', ['home'])
def r2():
    world((.012, .010, .008), 1)
    st = st_(M.parquet('dark', 1), M.paint('#a98a6a', .7, 0), '#c9b89a')
    cornice(st, M.paint('#e6dfd0'))
    backdrop()
    lamp_at(st, .16, 2.2, .50, .66, '#f0d4a0', 'gourd', M.ceramic('#8a3a2a'), 3.2, 14)
    b = H.book_stack(4, 2)
    st.put(H.wingback(M.wool('#5a3a28', '#3a2418', 'tweed'), scale=.9), -.20, 2.2, 24)
    lin = M.linen('#d9c7a4')
    for s, w in ((-1, .52), (1, .34)):
        d = B.drape(w, 1.99, lin, 10, .04, 5 + s)
        d.location = (s * (.61 - w / 2), .10, 0)
    area((.1, 1.3, 1.6), (0, .12, 1.0), (.8, .8), 11, kelvin(2550))


@room('room_03', 'Office with desk lamps, working late', ['office'])
def r3():
    world((.02, .022, .024), 1)
    st = st_(M.wool('#3a4048', '#2c3138', 'tweed'), M.paint('#a9b0ae', .8, 0), '#d8dad6')
    for x in (-.24, .24):
        for y in (1.0, 2.1):
            z = st.cz(y) - .012
            p = box(.30, .62, .010, M.emit('#f2f6ff', 2.6, True), 0, loc=(x, y, z))
    sh, zs = B.shelf_unit(.98, 1.35, M.wood('oak', 1.4), 4, .24, M.wood('oak', 1.4))
    sh.location = (0, 2.80, st.fz(2.8))
    backdrop()
    rs = scatter_rs(3)
    cols = ['#22384a', '#8a1a22', '#e8e4da', '#3a5a4a', '#b98a3a', '#1c1c20']
    for r, z in enumerate(zs[:4]):
        x = -.44
        while x < .42:
            w = rs.choice([.045, .06, .075])
            h = rs.uniform(.20, .26)
            if rs.rand() < .14:
                x += .06
                continue
            box(w * .96, .18, h, M.plain(cols[rs.randint(6)], .5), .002, loc=(x + w / 2, 2.78, st.fz(2.8) + z))
            box(w * .5, .002, .05, M.plain('#f2efe6', .7), 0, loc=(x + w / 2, 2.688, st.fz(2.8) + z + h * .55))
            x += w + .002
    st.put(H.table(1.02, .56, .66, M.wood('walnut', 1.4)), .02, 1.35)
    zt = st.fz(1.35) + .665
    for x in (-.28, .30):
        g = H.banker(.34, 4)
        g.location = (x - .13, 1.42, zt)
        box(.34, .016, .21, M.lacquer('#0b0c0e', .2), .004, loc=(x + .06, 1.30, zt + .08))
        box(.03, .03, .09, M.metal('steel'), .002, loc=(x + .06, 1.32, zt))
        box(.16, .12, .008, M.metal('steel'), .002, loc=(x + .06, 1.32, zt))
        s_ = X.gift(.08, .08, .07, M.wrap('#8f1019', '#e2c27a', 'dots'), GOLDSAT(), seed=int(x * 10) + 5)
        s_.location = (x + .10, 1.18, zt)
    t = G.tree(.34, .13, 5, 'gold', 6, 26, 'star')
    t.location = (.02, 1.36, zt)
    st.put(H.book_stack(4, 6), -.40, 1.2, 10, .67)
    G.lights_along(np.array([[x, 2.62, st.fz(2.8) + 1.40 + .03 * math.cos(x * 20)] for x in np.linspace(-.48, .48, 40)]), .06, .005, '#ffb866', 60)
    area((0, 1.2, 1.66), (0, 1.6, 0), (.8, 1.0), 10, kelvin(4200))


@room('room_04', 'Drawing room under a chandelier', ['home', 'grand'])
def r4():
    world((.02, .017, .014), 1)
    wall = M.paint('#2f4f58', .55, .1)
    st = st_(M.parquet('oak', 1), wall, '#cfc6b4')
    wh = M.paint('#e9e2d2', .4, .2)
    cornice(st, wh)
    for x in (-.30, .30):
        f = B.frame(.40, 1.02, wh, scale=.7)
        f.location = (x, 2.94, .98)
    f = R.fireplace(.92, .92, M.marble('white', 1.4, .25))
    f.location = (0, 2.93, st.fz(2.93))
    m = B.mirror(.62, .72, M.metal('gold', .2), 1)
    m.location = (0, 2.91, 1.44)
    backdrop()
    G.garland([(-.52, 2.70, .82), (-.42, 2.68, 1.03), (0, 2.68, 1.05), (.42, 2.68, 1.03), (.52, 2.70, .80)], .9, 2, True, 'gold', .13)
    c = H.chandelier(.34, 8, drop=.25, power=2.6)
    c.location = (0, 1.7, 1.30)
    X.hang(c, 1.9)
    st.put(H.wingback(M.velvet('#a8742c'), scale=.86), -.34, 2.05, 40)
    st.put(H.wingback(M.velvet('#a8742c'), scale=.86), .36, 2.05, -40)
    curtains(M.satin('#c9a86a', .5), w=.24, tie=.6)
    area((0, 1.6, 1.7), (0, 2.6, .7), (.6, .6), 12, kelvin(2800))
    fill(2, 2800, 1.2, .8)


@room('room_05', 'Study lined with books', ['home', 'book'])
def r5():
    world((.014, .011, .008), 1)
    wd = M.wood('mahogany', 1.3)
    st = st_(M.parquet('dark', 1), wd, '#6a5238')
    sh, zs = B.shelf_unit(1.02, 1.58, wd, 6, .24, M.wood('dark', 1))
    sh.location = (0, 2.80, st.fz(2.8))
    backdrop()
    for r, z in enumerate(zs[:6]):
        o = H.book_row(.96, r + 30, .22)
        o.location = (0, 2.78, st.fz(2.8) + z)
    st.put(H.table(.92, .50, .62, wd, 'turned'), .0, 1.75)
    zt = st.fz(1.75) + .625
    g = H.banker(.38, 7)
    g.location = (-.18, 1.80, zt)
    gl = Z.globe(.11)
    gl.location = (.28, 1.82, zt)
    o = H.open_book(.26, .19)
    o.location = (.02, 1.64, zt)
    s = H.book_stack(5, 8)
    s.location = (-.36, 1.68, zt)
    G.garland([(-.48, 2.60, 1.54), (0, 2.60, 1.46), (.48, 2.60, 1.54)], .8, 4, True, 'red', .11)
    lamp_at(st, .42, 2.3, .42, .52, p=8)
    area((0, 1.5, 1.68), (0, 2.75, .8), (.8, .3), 16, kelvin(2700))
    curtains(M.velvet('#23402f'), w=.20, tie=None)


@room('room_06', 'Hotel room', ['hotel'])
def r6():
    world((.02, .017, .014), 1)
    st = st_(M.wool('#5a4a44', '#4a3c38', 'tweed'), M.paint('#b9a78e', .7, 0), '#d9cfba')
    cornice(st, M.paint('#e9e2d2'))
    hb = box(.98, .07, .62, M.velvet('#27424c'), .03, 4, loc=(0, 2.90, .42))
    f = B.picture(.52, .34, M.wrap('#c9b48a', '#7a8f8a', 'damask', metal2=False), M.metal('gold', .3))
    f.location = (0, 2.93, 1.38)
    backdrop()
    b = sheet(lambda U, V: ((U - .5) * .96, 1.75 + V * 1.12, .50 + .02 * noise1(U * 8 + V * 5, 3, 3) - .42 * np.clip(np.abs(U - .5) * 2 - .92, 0, 1) / .08), 60, 40, M.linen('#efe9dc'))
    box(.94, 1.1, .44, M.linen('#e4dccb'), .03, 3, loc=(0, 2.30, .05))
    box(.98, .36, .05, M.velvet('#27424c'), .02, 3, loc=(0, 1.95, .49))
    for x in (-.24, .24):
        c = S.cushion(.44, .30, .14, M.linen('#f4f0e6'), seed=int(x * 9) + 4)
        c.location = (x, 2.74, .66)
        c.rotation_euler = (math.radians(-22), 0, 0)
    c = S.cushion(.30, .22, .11, M.velvet('#a8742c'), seed=4)
    c.location = (0, 2.60, .63)
    c.rotation_euler = (math.radians(-24), 0, 0)
    for x in (-.45, .45):
        l = H.lamp(.36, 'column', M.metal('brass', .2), '#f3dcae', 3.0, .11, 7)
        l.location = (x, 2.74, .60)
    st.put(H.stool(.40, M.metal('brass'), M.velvet('#27424c'), .17), -.28, 1.1)
    sh = M.linen('#efe7d4')
    for s in (-1, 1):
        d = B.drape(.22, 1.99, M.velvet('#27424c'), 6, .04, 5 + s)
        d.location = (s * .50, .10, 0)
    fill(2, 2800, 1.2, .8)


@room('room_07', 'Venetian blinds with the light on', ['plain', 'office'])
def r7():
    world((.02, .018, .015), 1)
    st = st_(M.plain('#5a4a3a'), M.paint('#c9b48c', .8, 0), '#e0d2b0')
    backdrop()
    lamp_at(st, .18, 2.0, .5, .6, p=16, glow=3.2)
    n = 38
    sl = M.paint('#efe6d2', .5, .1)
    for i in range(n):
        z = 1.96 - i * .050
        b = box(1.18, .046, .0022, sl, .0008, base=False)
        b.location = (0, .12, z)
        b.rotation_euler = (math.radians(-38 if i < 30 else -38), 0, 0)
    for x in (-.42, 0, .42):
        tube([(x, .10, .05), (x, .10, 2.0)], .0016, M.plain('#d9cdb4'), seg=4)
        tube([(x, .14, .05), (x, .14, 2.0)], .0016, M.plain('#d9cdb4'), seg=4)
    area((0, 1.4, 1.65), (0, .1, .9), (.9, .9), 20, kelvin(2650))


@room('room_08', 'Dim room, door ajar to a lit hall', ['plain', 'dim'])
def r8():
    world((.006, .007, .010), 1)
    st = st_(M.parquet('dark', 1), M.paint('#5a6468', .7, 0), '#4a5054')
    wh = M.paint('#d9d2c2', .5, .1)
    y = 2.94
    box(.44, .012, 1.30, M.emit('#ffc98a', .5), 0, loc=(.22, y, .06))
    f = B.frame(.54, 1.40, wh, scale=1.4)
    f.location = (.22, y - .005, .74)
    dr = [box(.40, .035, 1.28, wh, .004, loc=(.20, 0, 0))]
    for z, h in ((.34, .42), (.92, .56)):
        q = B.frame(.28, h, wh, scale=.5)
        q.location = (.20, -.018, z)
        dr.append(q)
    group(dr, 'door', (.0, y - .02, .06), (0, 0, -58))
    backdrop()
    st.put(H.table(.62, .36, .60, M.wood('mahogany', 1.4), 'turned'), -.28, 2.2)
    v = lathe([(0, 0), (.05, 0), (.08, .10), (.04, .20), (.05, .24)], M.ceramic('#2c4a5a'), 40)
    st.put(v, -.30, 2.2, 0, .605)
    for i in range(6):
        e = G.eucalyptus(.34, i)
        e.location = (-.30, 2.2, st.fz(2.2) + .82)
        e.rotation_euler = (rs_(i) * .4, rs_(i + 9) * .4, i)
    spot((.24, 2.92, .9), (-.05, .6, .1), 26, kelvin(2600), 80, .8, .15)
    curtains(M.linen('#8a8476'), w=.18, tie=None)
    fill(.8, 5000, 1.2, .8)


def rs_(i):
    return float(np.random.RandomState(i).uniform(-1, 1))


@room('room_09', 'Candle arch and paper star on the sill', ['home'])
def r9():
    world((.012, .010, .009), 1)
    st = st_(M.parquet('oak', 1), M.paint('#8a5a44', .7, 0), '#b89a7a')
    cornice(st, M.paint('#e6dfd0'))
    backdrop()
    lamp_at(st, .30, 2.4, .42, .60, p=8)
    st.put(H.bentwood(M.wood('oak', 1.4)), -.18, 2.1, 20)
    ok = M.wood('oak', 2.4)
    box(1.16, .16, .02, M.paint('#e9e2d2', .4, .2), .004, loc=(0, .12, .0))
    # seven-light arch
    a = np.linspace(0, pi, 40)
    for r in (.30, .20):
        tube(np.stack([r * np.cos(a), 0 * a + .13, .06 + r * .72 * np.sin(a)], 1), .010, ok, seg=8)
    box(.68, .07, .035, ok, .005, loc=(0, .13, .02))
    for i in range(7):
        q = pi * (i + .5) / 7
        x, z = .30 * math.cos(q), .06 + .216 * math.sin(q)
        cyl(.008, .055, M.wax('#f6eeda'), .001, 16, loc=(x, .13, z))
        ball(.008, M.bulb('#ffc27a', 60), (x, .13, z + .066), 12, scale=(1, 1, 1.7))
        point((x, .11, z + .07), .35, kelvin(2100), .01)
    s = X.paper_star(.20, M.paper('#e8b04a', .8, .5))
    s.location = (0, .30, 1.48)
    X.hang(s, 2.0)
    point((0, .30, 1.48), 4, kelvin(2200), .03)
    curtains(M.linen('#cfc2a6'), y=.34, w=.24, tie=None)
    area((0, 1.4, 1.6), (0, 2.6, .8), (.5, .5), 6, kelvin(2700))


@room('room_10', 'Kitchen table under a pendant', ['home'])
def r10():
    world((.02, .017, .013), 1)
    st = st_(M.parquet('oak', 1.2), M.paint('#6f8468', .6, .05), '#d9d2bc')
    wh = M.paint('#ece5d4', .45, .15)
    box(1.08, .34, .56, wh, .004, loc=(0, 2.76, st.fz(2.76)))
    for x in (-.36, 0, .36):
        f = B.frame(.30, .44, wh, scale=.5)
        f.location = (x, 2.585, st.fz(2.7) + .28)
    box(1.10, .38, .03, M.wood('oak', 1.6, axis='X'), .004, loc=(0, 2.75, st.fz(2.76) + .56))
    t = B.tiles(1.06, .34, M.ceramic('#e6e2d4'), .12, .06, M.plain('#a9a698'))
    t.location = (0, 2.93, st.fz(2.76) + .59)
    box(1.04, .18, .025, M.wood('oak', 1.6, axis='X'), .003, loc=(0, 2.85, 1.12))
    backdrop()
    rs = scatter_rs(10)
    x = -.46
    while x < .44:
        k = rs.randint(3)
        o = [D.jar(.036, .12, '#7a4a20'), H.cup(saucer=False, coffee=False), D.tin(.036, .11, M.lacquer(['#8a1a1a', '#1f4a44'][rs.randint(2)], .2))][k]
        o.location = (x + .045, 2.85, 1.146)
        x += rs.uniform(.09, .12)
    te = H.teapot(1.1, M.ceramic('#a8302a'))
    te.location = (-.28, 2.72, st.fz(2.76) + .59)
    st.put(H.round_table(.42, .60, M.wood('oak', 1.4), M.wood('oak', 1.4)), 0, 1.75)
    z = st.fz(1.75) + .605
    b = lathe([(0, 0), (.06, 0), (.15, .08), (.155, .08), (.06, .01)], M.ceramic('#efe8da'), 48)
    b.location = (0, 1.75, z)
    for i in range(6):
        f = D.fruit('orange')
        f.location = (.065 * math.cos(i * 1.2), 1.75 + .06 * math.sin(i * 1.2), z + .07 + .03 * (i % 2))
    for x, r in ((-.42, 70), (.42, -70)):
        st.put(H.bentwood(M.wood('oak', 1.4)), x, 1.9, r)
    p = H.pendant('dome', M.lacquer('#8a1a1a', .2), r=.17, drop=.35, power=16)
    p.location = (0, 1.7, 1.24)
    w = G.wreath(.14, 1, 4, 'red', REDSAT(), True)
    w.location = (0, .10, 1.30)
    tube([(0, .11, 1.44), (0, .11, 2.0)], .004, M.satin('#8f0f1a'), seg=5)
    area((0, 1.2, 1.7), (0, 2.6, .8), (.7, .5), 14, kelvin(2850))
    for s in (-1, 1):
        d = B.drape(.20, 1.99, M.wool('#efe4cf', '#8a1a1a', 'check'), 5, .035, 5 + s)
        d.location = (s * .51, .09, 0)
