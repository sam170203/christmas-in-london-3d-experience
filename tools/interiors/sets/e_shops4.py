"""Enchanted forest, ballet, music, stationer, wine, pub, restaurant, cafes, clothes shops, high street."""
from .common import *
from .a_fashion import fig


def _w(o, loc=(0, 0, 0), rot=(0, 0, 0)):
    return group([o], 'w', loc, rot)


@window('win_18', 'Winter wood: a fox under the stars', ['luxury', 'department'], ['Winterbourne', 'Hawthorne Lane'], '#0e1f1a')
def forest():
    world((.02, .04, .07), 1)
    st = B.Stage(M.snow(), M.plain('#0c1c30', .95), ceil=M.plain('#050b18', .95))
    mesh('sky', [(-1.6, 2.355, 0), (1.6, 2.355, 0), (1.6, 2.355, 2.6), (-1.6, 2.355, 2.6)], [(0, 1, 2, 3)], M.stars_night('#071233', '#2f6c96', 90, 2.2), None)
    # faint far trunks belong to the backdrop
    far = M.plain('#1c3a54', .95)
    rs = scatter_rs(18)
    for i in range(26):
        x = rs.uniform(-1.5, 1.5)
        tube([(x, 2.30, .2), (x + rs.normal(0, .05), 2.30, 1.4), (x + rs.normal(0, .08), 2.30, 2.6)], rs.uniform(.008, .026), far, seg=8)
    backdrop()
    G.snow_drift(3.0, 2.3, .26, 7).location = (0, .02, -.02)
    for i, (x, y, r) in enumerate(((-1.28, 1.3, .055), (-.92, 1.95, .045), (-.55, 2.1, .035), (.62, 2.05, .038), (.98, 1.75, .050), (1.34, 1.15, .060), (-1.42, .75, .045), (.30, 2.15, .030))):
        o = G.birch(2.65, r, i, .03, 5, True)
        o.location = (x, y, st.fz(y) - .05)
    for i, (x, y, h) in enumerate(((-.96, 1.55, 1.25), (1.12, 1.45, 1.45), (.72, 1.9, 1.0), (-.30, 2.05, .85), (-1.36, 1.05, .70))):
        t = G.tree(h, h * .32, i + 3, 'gold', 0, 70 if i < 3 else 40, 'star' if i == 1 else None, frost=True)
        t.location = (x, y, st.fz(y) + .02)
    f = T.fox(1.28)
    f.location = (-.18, .92, st.fz(.92) + .085)
    f.rotation_euler = (0, 0, math.radians(18))
    d = T.deer(.98, M.wool('#8a5a34'), M.plain('#d9c9a8', .6))
    d.location = (.40, 1.62, st.fz(1.62) + .04)
    d.rotation_euler = (0, 0, math.radians(-16))
    # low plants, cones, lanterns
    for i in range(9):
        x, y = rs.uniform(-1.35, 1.35), rs.uniform(.35, 1.2)
        if abs(x + .18) < .4 and y > .6:
            continue
        h = G.holly(rs.uniform(.16, .30), i)
        h.location = (x, y, st.fz(y) + .10)
        h.rotation_euler = (rs.uniform(-1.4, -.6), 0, rs.uniform(0, 6))
    for i in range(12):
        x, y = rs.uniform(-1.4, 1.4), rs.uniform(.2, 1.0)
        c = G.cone_(rs.uniform(.07, .11), True)
        _w(c, (x, y, st.fz(y) + .10), (rs.uniform(-1.4, 1.4), rs.uniform(-1, 1), 0))
    for x, y, h in ((.62, .62, .42), (.88, .46, .30), (-1.08, .62, .36)):
        l = H.lantern(h, M.metal('oldbrass', .35))
        l.location = (x, y, st.fz(y) + .07)
        l.rotation_euler = (0, 0, x)
    # hanging stars and glass drops
    for i in range(46):
        x, y, z = rs.uniform(-1.4, 1.4), rs.uniform(.4, 2.1), rs.uniform(1.45, 2.45)
        k = i % 4
        o = G.star(rs.uniform(.03, .10), M.glitter('#e8d9a8'), 5, .35) if k == 0 else X.snowflake(rs.uniform(.03, .08), M.glitter('#dfe8f4'), i) if k < 3 else G.bauble(rs.uniform(.025, .05), M.glass('#dcecff', 0, 1.3), 'drop')
        o.location = (x, y, z)
        X.hang(o, 2.6, r=.0006)
    fl = G.bulb_mesh(.0042, '#eef6ff', 3)
    for i in range(160):
        o = fl.copy()
        link(o)
        o.hide_render = False
        nodepth(o)
        o.location = (rs.uniform(-1.4, 1.4), rs.uniform(.2, 2.1), rs.uniform(.4, 2.5))
    key(-.18, .95, .55, 120, .35, .15, a=30, k=3100)
    key(-.18, .95, .45, 50, -.8, .2, a=30, k=4200)
    key(.45, 1.6, .9, 70, 1.0, .4, a=36, k=3300)
    for x in (-1.1, -.3, .5, 1.2):
        spot((x, 1.9, 2.5), (x * .8, 1.3, .3), 34, kelvin(9000), 70, .9, .05)
        spot((x, .1, 2.55), (x, .9, .4), 16, kelvin(7000), 60, .9, .05)
    back((-1, 0, 1), 26, 9000)
    sides(8, 8000)
    fill(3, 6500)


@window('win_19', 'Ballet: tutus and pointe shoes', ['dance', 'luxury', 'clothing'], ['Pirouette'], '#7b5560')
def ballet():
    street_glow(1.3)
    world((.05, .035, .035), 1)
    wall = M.paint('#c99a94', .5, .1)
    st = B.Stage(M.parquet('oak', .9, .25), wall, ceil=M.plain('#a87c78', .9))
    B.panelling(st, wall, 3, 0, gilt=M.metal('gold', .25))
    base = st.fz(2.3)
    for x in (-.96, 0, .96):
        m = B.mirror(.70, 1.55, M.metal('gold', .2), 1)
        m.location = (x, 2.30, base + 1.05)
    rail_ = M.wood('oak', 2, axis='X')
    tube([(-1.40, 2.14, base + .92), (1.40, 2.14, base + .92)], .020, rail_, seg=14)
    for x in (-1.2, -.4, .4, 1.2):
        tube([(x, 2.14, base + .92), (x, 2.30, base + .86)], .010, M.metal('brass'))
    backdrop()
    rs = scatter_rs(19)
    for i, (x, y, r, h, a, b, t) in enumerate(((0, 1.02, .52, 1.50, '#efe3e0', '#f8efec', None), (-.96, 1.38, .43, 1.28, '#c96f7c', '#f0b8bc', 0), (.96, 1.38, .43, 1.30, '#8fa6c9', '#cfdcf0', 1))):
        o = R.tutu(a, b, r, h, i, trim=[M.metal('gold', .15), M.metal('silver', .12)][i % 2])
        st.put(o, x, y, 8 * (i - 1))
    # curtain of pointe shoes on ribbons
    for i in range(17):
        x = rs.uniform(-1.4, 1.4)
        y = rs.uniform(.45, 2.0)
        z = rs.uniform(1.62, 2.10) if abs(x) > .32 else rs.uniform(1.98, 2.1)
        o = R.pointe(['#e3afa8', '#f0cfc6', '#d98f92', '#efe0d4'][i % 4])
        o.location = (x, y, z)
        o.rotation_euler = (rs.uniform(-.25, .25), rs.uniform(-.3, .3), rs.uniform(-1.2, 1.2))
        tube([(x, y, z + .45), (x, y, 2.6)], .0035, M.satin('#e3afa8'), seg=4)
    # a pair on a velvet stool, music box, roses thrown on the boards
    st.put(H.stool(.42, M.metal('gold', .2), M.velvet('#a8505e'), .19), .52, .46)
    for s in (-1, 1):
        o = R.pointe('#e3afa8', s)
        o.scale = (1.2,) * 3
        st.put(o, .52 + s * .06, .44, 14 * s, .435)
        o = R.pointe('#f0cfc6', s)
        o.scale = (1.25,) * 3
        st.put(o, -.42 + s * .07, .40, 20 * s, 0)
    for i in range(18):
        x, y = rs.uniform(-1.35, 1.35), rs.uniform(.14, .75)
        o = G.rose(rs.uniform(.035, .055), ['#b01528', '#f3ddd0', '#d98a86'][i % 3], i)
        o.location = (x, y, st.fz(y) + .022)
        o.rotation_euler = (rs.uniform(.6, 1.4), 0, rs.uniform(0, 6))
        a = rs.uniform(0, TAU)
        tube(spline([(x, y, st.fz(y) + .02), (x + .10 * math.cos(a), y + .06 * math.sin(a), st.fz(y) + .012), (x + .24 * math.cos(a), y + .10 * math.sin(a), st.fz(y) + .012)], 10), .003, M.leaf('#2c4a28'), seg=5)
    st.put(X.gift(.26, .22, .16, M.wrap('#c96f7c', '#f0d9a0', 'dots'), M.satin('#f3e6dc'), seed=1), -1.18, .50, 14)
    st.put(X.gift(.20, .18, .12, M.wrap('#efe3d8', '#c96f7c', 'stripes', metal2=False), M.satin('#c96f7c'), seed=2), -1.17, .51, -8, .162)
    st.put(X.gift(.28, .24, .20, M.wrap('#8fa6c9', '#f2e6c4', 'thin'), M.satin('#f3e6dc'), seed=3), 1.18, .52, -12)
    ch = H.chandelier(.42, 8, drop=.1)
    ch.location = (0, 1.7, 1.98)
    key(0, 1.0, 1.05, 130, .6, .15, a=44, k=3400)
    key(0, 1.0, 1.05, 60, -.7, .15, a=44, k=3700)
    for s in (-1, 1):
        key(s * .96, 1.35, .95, 100, s * .5, .3, a=42, k=3400)
        spot((s * .8, .06, 2.55), (s * .7, .5, .2), 36, kelvin(3300), 40, .8, .03)
    wash((-1.0, 0, 1.0), 34, 3400, 1.3)
    back((-.9, .9), 26, 4200)
    sides(14, 3400)
    fill(5, 3500)


@window('win_20', 'Music shop: violins, a cello and a gramophone', ['music'], ['Cadenza & Co.'], '#2a1510')
def music():
    world((.014, .012, .014), 1)
    wall = M.paint('#3a2036', .45, .15)
    st = B.Stage(M.parquet('dark', 1, .3), wall, ceil=M.plain('#140a12', .9))
    B.panelling(st, wall, 5, .70, gilt=M.metal('gold', .3))
    backdrop()
    rs = scatter_rs(20)
    # violins hung in a gentle arc
    cols = ['#7a2e0e', '#8f3a10', '#5e210c', '#a04a18', '#6a2810']
    for i in range(7):
        t = (i - 3) / 3
        x = t * 1.18
        z = 1.42 + .22 * (1 - t * t)
        if i == 3:
            continue
        o = Z.violin(.66 if i % 2 else .60, cols[i % 5], False)
        o.location = (x, 1.95, z)
        o.rotation_euler = (0, 0, rs.uniform(-.2, .2))
        tube([(x, 1.95, z + .60), (x, 1.95, 2.6)], .0022, M.metal('brass'), seg=5)
    ce = Z.violin(1.42, '#8a3510', False)
    st.put(ce, .02, 1.42, 6, .16)
    tube([(.02, 1.42, st.fz(1.42)), (.02, 1.42, st.fz(1.42) + .18)], .006, M.metal('steel'))
    b = Z.violin(.62, '#7a2e0e', True)
    # gramophone on a table
    st.put(H.round_table(.34, .62, M.wood('mahogany', 1.6), M.wood('mahogany', 1.6)), -.84, 1.15)
    g = Z.gramophone(.96)
    st.put(g, -.84, 1.15, -18, .625)
    # music stand with score
    ms = M.metal('brass', .18)
    x, y = .88, 1.05
    z0 = st.fz(y)
    tube([(x, y, z0 + .06), (x, y, z0 + 1.0)], .010, ms, seg=10)
    for a in (30, 150, 270):
        tube(spline([(x, y, z0 + .14), (x + .12 * math.cos(math.radians(a)), y + .12 * math.sin(math.radians(a)), z0 + .06), (x + .22 * math.cos(math.radians(a)), y + .22 * math.sin(math.radians(a)), z0 + .005)], 12), .008, ms, seg=8)
    sheet_ = lambda sd: _score(sd)
    desk = box(.46, .012, .32, M.metal('brass', .25), .004)
    desk.location = (x, y - .03, z0 + .96)
    desk.rotation_euler = (math.radians(-22), 0, 0)
    for s in (-1, 1):
        p = _score(s + 3)
        p.location = (x + s * .112, y - .045, z0 + .975)
        p.rotation_euler = (math.radians(-22), 0, 0)
    b.location = (-.30, .62, st.fz(.62) + .0)
    b.rotation_euler = (math.radians(-12), 0, .2)
    b.location = (.42, .66, st.fz(.66) + .02)
    # french horn on a plinth, metronomes, books, drum
    st.put(B.plinth(.40, .36, .34, M.lacquer('#2a1510', .2), cap=ms), -.22 - .98, .66, 6)
    h = Z.french_horn(1.15)
    st.put(h, -1.20, .62, 14, .52)
    st.put(T.drum(.16, .22, '#7a0f16'), 1.22, .66, -10)
    for i, (x, y) in enumerate(((-.52, .52), (.92, .46))):
        m = group([loft([[(-.07, -.06, 0), (.07, -.06, 0), (.07, .06, 0), (-.07, .06, 0)], [(-.028, -.026, .25), (.028, -.026, .25), (.028, .026, .25), (-.028, .026, .25)]], M.wood('mahogany', 3, .2, .7), angle=20), box(.040, .004, .17, M.plain('#efe6cf'), 0, loc=(0, -.052, .05)), tube([(0, -.056, .05), (.030 * (-1) ** i, -.046, .24)], .002, M.metal('steel')), box(.018, .010, .022, ms, .002, loc=(.020 * (-1) ** i, -.056, .165))], 'metronome')
        m.children[1].rotation_euler = (math.radians(-9), 0, 0)
        st.put(m, x, y, rs.uniform(-15, 15))
    # sheet music in flight
    P = spline([(-1.3, .5, .9), (-.7, .4, 1.25), (0, .5, 1.15), (.6, .45, 1.5), (1.1, .7, 1.95), (.4, 1.1, 2.25), (-.6, 1.0, 2.2), (-1.3, .8, 1.9)], 300)
    for i in range(19):
        p = P[int(i / 19 * 299)]
        if abs(p[0]) < .30 and p[2] < 1.8:
            continue
        o = _score(10 + i, curl=.03)
        o.location = p + rs.normal(0, .06, 3)
        o.rotation_euler = (rs.uniform(-.9, .5), rs.uniform(-.9, .9), rs.uniform(-.8, .8))
        o.scale = (.86,) * 3
    G.garland([(x, 2.2, 2.38 - .14 * abs(math.sin((x + 1.42) / 2.84 * pi * 2))) for x in np.linspace(-1.42, 1.42, 11)], .85, 6, True, 'gold', .2)
    st.put(X.gift(.26, .22, .14, M.wrap('#3a2036', '#d9b566', 'thin'), GOLDSAT(), seed=1), .24, .34, 10)
    st.put(X.gift(.22, .20, .20, M.wrap('#efe4cf', '#c9a24e', 'dots'), REDSAT(), seed=2), -.88, .36, -12)
    key(.02, 1.4, 1.0, 130, .7, .2, a=40, k=3000)
    key(-.84, 1.1, 1.0, 110, -.4, .15, a=40, k=3000)
    key(.88, 1.0, .9, 90, 1.1, .15, a=40, k=3100)
    for x in (-1.15, -.4, .4, 1.15):
        spot((x * .95, .9, 2.52), (x, 1.95, 1.7), 60, kelvin(3000), 60, .9, .03)
        spot((x, .06, 2.55), (x, .6, .2), 34, kelvin(3000), 38, .8, .03)
    wash((-1, 0, 1), 24, 3200)
    sides(12, 3000)
    fill(4, 3000)


_scores = {}


def _score(seed, curl=.012, w=.22, h=.30):
    """A page of invented notation: staves, stems, beams."""
    rs = np.random.RandomState(seed)
    ink = M.plain('#14100c', .8)
    pg = sheet(lambda U, V: ((U - .5) * w, curl * np.sin(U * 3 + V * 4 + seed) - .0, V * h), 14, 18, M.paper('#f3ead2', .85, .25), thick=.0006)
    y = lambda x, z: curl * np.sin((x / w + .5) * 3 + z / h * 4 + seed) - .0011
    L = []
    N_ = []
    for s in range(6):
        z0 = h * (.10 + s * .145)
        for k in range(5):
            z = z0 + k * .0042
            L.append([(x, y(x, z), z) for x in np.linspace(-w * .43, w * .43, 9)])
        x = -w * .38
        while x < w * .40:
            z = z0 + rs.randint(0, 9) * .0021
            up = .020 if z < z0 + .010 else -.020
            N_.append((x, z))
            L.append([(x + .0026, y(x, z), z), (x + .0026, y(x, z + up), z + up)])
            x += rs.uniform(.011, .022)
    b = [place(ball(1, ink, seg=8), (x, y(x, z), z), (0, -20, 0), (.0033, .0006, .0024)) for x, z in N_]
    j = join([tubes(L, .00038, ink, seg=3)] + b, 'notes')
    return group([pg, j], 'score')


@window('win_21', 'Stationer: letters flying to the North Pole', ['stationery', 'book'], ['Inkling & Quire'], '#1e2b45')
def stationer():
    world((.02, .024, .034), 1)
    wall = M.paint('#243a5e', .5, .15)
    st = B.Stage(M.parquet('oak', 1, .4), wall, ceil=M.plain('#101c30', .9))
    B.panelling(st, wall, 4, .0, gilt=M.metal('gold', .3))
    backdrop()
    rs = scatter_rs(22)
    pb = R.pillar_box(1.42)
    st.put(pb, .66, 1.32, -10)
    G.snow_drift(.62, .44, .06, 3, M.snow()).location = (.66, 1.10, st.fz(1.32) + 1.385)
    w = G.wreath(.15, 1.0, 2, 'red', REDSAT(), True)
    # spiral of envelopes rising from the slot
    cols = ['#f1e7d0', '#f7f1e4', '#d9b98a', '#a8c0cc', '#c94a42', '#e8d7b8']
    n = 58
    for i in range(n):
        t = i / (n - 1)
        a = 2.4 + t * 8.6
        q = .20 + .95 * t ** .8
        x = .55 - .62 * t + q * math.cos(a)
        y = 1.05 + .55 * q * math.sin(a) - .1 * t
        z = 1.28 + .10 * math.sin(a * 1.3) + 1.02 * t ** .75 - .35 * (q * max(-math.cos(a), 0)) * (1 - t)
        x, y, z = np.clip(x, -1.36, 1.36), np.clip(y, .22, 2.1), min(z, 2.42)
        e = Z.envelope(.17 + .03 * rs.rand(), .115, M.paper(cols[i % 6], .85), [None, '#8a1016', '#1d3a2c'][i % 3] if i % 2 else '#8a1016')
        e.location = (x, y, z)
        e.rotation_euler = (rs.uniform(-.7, .7), rs.uniform(-.7, .7) + .3 * math.sin(a), rs.uniform(-.7, .7) + (pi if rs.rand() < .25 else 0))
        k = .75 + .55 * t
        e.scale = (k,) * 3
    # writing desk
    wd = M.wood('mahogany', 1.4)
    st.put(H.table(1.05, .52, .66, wd, 'turned'), -.72, 1.22, 4)
    zt = st.fz(1.22) + .66 + .005
    b = H.banker(.38)
    b.location = (-1.02, 1.32, zt)
    gl = Z.globe(.12)
    gl.location = (-.36, 1.34, zt)
    ip = group([box(.09, .09, .055, M.glass('#1a2a5a', 0, 1.4), .008, 3), cyl(.022, .022, M.metal('brass'), .002, 24, loc=(0, 0, .055))], 'ink', (-.80, 1.12, zt))
    pg = _score(1) if False else None
    for i in range(3):
        s_ = sheet(lambda U, V, i=i: ((U - .5) * .19, (V - .5) * .26, .002 + .002 * i + .006 * V ** 4), 6, 10, M.paper('#f6efdc'))
        s_.location = (-.68 + .03 * i, 1.10, zt)
        s_.rotation_euler = (0, 0, rs.uniform(-.3, .3))
    pn_ = Z.pen(.17)
    pn_.scale = (1.5,) * 3
    pn_.location = (-.60, 1.02, zt + .012)
    pn_.rotation_euler = (0, math.radians(84), .7)
    st.put(H.bentwood(wd), -.72, .78, 180)
    # stacks of notebooks, giant pencils, wrapped papers, wax
    note = [M.leather('#6a1018', .4), M.leather('#1d3a2c', .4), M.leather('#c98a3a', .4), M.leather('#14243f', .4), M.wrap('#efe4cf', '#8f0f1a', 'diag', metal2=False)]
    for (x, y, n_) in ((-1.26, .62, 7), (1.22, .70, 9), (1.02, .42, 5)):
        z = 0
        for i in range(n_):
            q = .24 - .012 * i
            o = group([box(q, q * .74, .030, note[(i + int(x * 9)) % 5], .003), box(q * .97, q * .70, .024, M.paper('#f1e8d2'), .001, loc=(.006, 0, .003)), box(.010, q * .75, .031, REDSAT(), .001, loc=(q * .30, 0, 0))], 'nb')
            st.put(o, x, y, rs.uniform(-9, 9), z)
            z += .0305
    jar = lathe([(0, 0), (.075, 0), (.082, .01), (.082, .16), (.086, .165), (.078, .165), (.072, .02), (0, .015)], M.ceramic('#efe6d4'), 48)
    st.put(jar, .28, .56)
    for i in range(9):
        c = ['#a5101c', '#1d4030', '#d9a441', '#24395c', '#efe4cf'][i % 5]
        p = group([lathe([(0, 0), (.0088, 0), (.0088, .30), (.0022, .335), (0, .345)], M.lacquer(c, .2), 6, angle=10), lathe([(.0092, -.004), (.0092, .022)], M.metal('gold'), 16)], 'pencil')
        a = i * 2.4
        st.put(p, .28 + .035 * math.cos(a), .56 + .035 * math.sin(a), 0, .02)
        p.rotation_euler = (math.radians(9) * math.sin(a), math.radians(9) * math.cos(a), 0)
    rol = [M.wrap('#8f1019', '#e2c27a', 'dots'), M.wrap('#1d4030', '#e2c27a', 'thin'), M.wrap('#efe4cf', '#8f1019', 'stripes', metal2=False), M.wrap('#24395c', '#e2c27a', 'dots')]
    st.put(D.basket(.30, .26, .30, lid=False), -.26, .54, 6)
    for i in range(6):
        r = cyl(.026, .70, rol[i % 4], .001, 28)
        st.put(r, -.32 + .055 * (i % 3), .50 + .07 * (i // 3), 0, .06)
        r.rotation_euler = (rs.normal(0, .08), rs.normal(0, .10), 0)
    for i in range(9):
        y = rs.uniform(.14, .7)
        e = Z.envelope(.17, .115, M.paper(cols[i % 6], .85), '#8a1016')
        e.location = (rs.uniform(-1.3, 1.3), y, st.fz(y) + .006)
        e.rotation_euler = (-pi / 2 + .02, 0, 0)
        e = group([e], 'fl')
    w.location = (.66 - .02, 1.32 - .30, st.fz(1.32) + .98) if False else (-.72, 2.26, 1.86)
    w.scale = (1.9,) * 3
    G.garland([(x, 2.2, 2.42 - .10 * abs(math.sin((x + 1.42) / 2.84 * pi * 3))) for x in np.linspace(-1.42, 1.42, 13)], .85, 2, True, 'red', .2)
    key(.66, 1.2, .95, 140, .2, .15, a=40, k=3200)
    key(.66, 1.2, .9, 60, 1.25, .2, a=40, k=3400)
    key(-.72, 1.1, .8, 90, -.5, .15, a=42, k=3000)
    for x in (-.9, 0, .8):
        spot((x, .2, 2.5), (x * .6, 1.2, 1.9), 40, kelvin(3500), 80, .9, .04)
        spot((x, .06, 2.55), (x, .55, .15), 40, kelvin(3100), 42, .8, .03)
    wash((-1.1, -.4, .4, 1.1), 40, 3300)
    sides(14, 3300)
    fill(5, 3300)


@window('win_29', 'Wine merchant: barrels, racks and candlelight', ['wine', 'food'], ['Bartholomew Cork'], '#3a0d18')
def wine():
    world((.012, .010, .010), 1)
    br = M.brick('#6a4a38', '#8a6650', '#5a4c40', 1.0)
    st = B.Stage(M.brick('#4a3c32', '#5e4e40', '#2a231e', 1.3), M.plaster('#7a5e48', .9, .5), ceil=M.wood('dark', 1))
    # three brick vault bays with racks inside
    base = st.fz(2.3)
    for x in (-1.46, -.50, .50, 1.46):
        box(.16, .30, 1.62, br, .006, loc=(x, 2.20, base))
    for x in (-.98, 0, .98):
        a = np.linspace(0, pi, 24)
        out = [(-.55, 0), (.55, 0), (.55, .80), (-.55, .80)]
        hole = [(.40 * math.cos(t), .34 * math.sin(t)) for t in a]
        s_ = shape([[(-.49, -.0), (-.40, 0)] + hole[::-1] + [(.40, 0), (.49, 0), (.49, .85), (-.49, .85)]], .30, br, .004)
        s_.location = (x, 2.20, base + 1.62)
    backdrop()
    ok = M.wood('oak', 1.4, .5, .1)
    for i, x in enumerate((-.98, 0, .98)):
        r = R.rack(.80, 1.56, .22, ok, .150, .94, i)
        r.location = (x, 2.18, base + .02)
        point((x, 1.98, base + 1.75), 5, kelvin(2300), .04)
    rs = scatter_rs(23)
    for i, (x, y, r, l) in enumerate(((-1.02, 1.34, .30, True), (1.02, 1.34, .30, True), (-1.06, 1.36, .30, 2), (.0, 1.30, .28, False))):
        b = R.barrel(r, .70 if l is not False else .78, lying=bool(l))
        z = 0 if l is not 2 else .56
        st.put(b, x, y, 6 * (1 - i) if l is not False else 0, z)
    zb = st.fz(1.30) + .78 * .965 + .004
    # on the barrel head: decanter, glasses, cheese
    dc = lathe([(0, .004), (.02, 0), (.085, .004), (.105, .03), (.09, .075), (.035, .13), (.020, .17), (.018, .24), (.034, .275), (.031, .275), (.015, .24)], M.glass('#ffffff', 0, 1.45), 56, smooth_pts=60, angle=180)
    dw = lathe([(0, .010), (.08, .010), (.098, .03), (.086, .068), (0, .068)], M.glass('#5a0612', 0, 1.35), 48)
    for o in (dc, dw):
        o.location = (-.06, 1.26, zb)
        o.scale = (1.15,) * 3
    for x, y in ((.09, 1.17), (.17, 1.27)):
        g = H.wineglass(.22, .040, M.glass('#5a0612', 0, 1.35))
        g.location = (x, y, zb)
    g = D.fruit('grape')
    g.location = (-.18, 1.13, zb + .07)
    # crates and bottles
    pn = M.wood('pine', 1.6, .7, 0, axis='X')
    def crate(w, h, d, s):
        o = [box(w, d, .015, pn, .002)]
        for z in np.linspace(.012, h - .07, 3):
            for y in (-d / 2, d / 2):
                o.append(box(w, .012, .062, pn, .002, loc=(0, y, z)))
            for x in (-w / 2, w / 2):
                o.append(box(.012, d, .062, pn, .002, loc=(x, 0, z)))
        t = text(s, 'old-standard-tt', .062, M.plain('#2a1208', .9), .0004, weight=700)
        t.location = (0, -d / 2 - .0068, h * .42)
        return group(o + [t], 'crate')
    kinds = ['bordeaux', 'burgundy', 'champagne']
    glm = [None, M.lacquer('#2a0a0c', .05), M.lacquer('#1a2a10', .06)]
    for (x, y, s, r) in ((-.72, .72, 'CHATEAU VALE', 8), (.74, .70, 'BARTHOLOMEW', -8)):
        st.put(crate(.50, .24, .32, s), x, y, r)
        for i in range(6):
            o = H.bottle(kinds[(i + int(x > 0)) % 3], glm[i % 3], seed=i)
            st.put(o, x - .16 + .16 * (i % 3), y - .06 + .12 * (i // 3), rs.uniform(-20, 20), .03)
            o.scale = (1.1,) * 3
    for i, (x, y) in enumerate(((-1.30, .74), (-1.18, .60), (-.18, .56), (-.05, .46), (.12, .56), (1.24, .66), (1.34, .80), (.26, .42))):
        o = H.bottle(kinds[i % 3], glm[(i + 1) % 3], cap=[None, M.lacquer('#6a0f16', .25), M.lacquer('#14110f', .3)][i % 3], seed=i)
        st.put(o, x, y, rs.uniform(-24, 24))
        o.scale = (1.18,) * 3
    for i, (x, y, h) in enumerate(((-.42, .42, .16), (-.34, .34, .10), (.44, .36, .13), (.52, .46, .20), (1.08, .40, .12), (-1.06, .38, .14))):
        c = X.candle(h, .028, M.wax('#f0e2c4', .5), None, True, False, i)
        st.put(c, x, y)
        point((x, y - .02, st.fz(y) + h + .06), 1.2, kelvin(1950), .015)
    for i in range(60):
        y = rs.uniform(.12, .8)
        o = cyl(.011, .040, M.crust('#c49a6a', '#8a6238', .85), .001, 12)
        o.location = (rs.uniform(-1.4, 1.4), y, st.fz(y) + .011)
        o.rotation_euler = (pi / 2, 0, rs.uniform(0, 6))
    G.garland([(-1.45, 1.9, 2.05), (-.98, 1.9, 2.30), (-.5, 1.9, 2.02), (0, 1.9, 2.30), (.5, 1.9, 2.02), (.98, 1.9, 2.30), (1.45, 1.9, 2.05)], 1.0, 9, True, 'red', .2)
    for x in (-.5, .5):
        p = H.pendant('cone', M.metal('oldbrass', .3), r=.15, drop=.4)
        p.location = (x, 1.0, 2.06)
    key(0, 1.25, .95, 90, .4, .2, a=36, k=2850)
    for s in (-1, 1):
        key(s * 1.0, 1.2, .5, 80, s * .6, .2, a=42, k=2850)
        spot((s * .75, .06, 2.55), (s * .72, .7, .2), 70, kelvin(2900), 36, .8, .03)
        spot((s * .95, 1.4, 2.5), (s * .98, 2.2, 1.0), 40, kelvin(2700), 70, .9, .03)
    spot((0, 1.4, 2.5), (0, 2.2, 1.2), 34, kelvin(2700), 70, .9, .03)
    spot((0, .06, 2.55), (0, .5, .1), 40, kelvin(2900), 36, .8, .03)
    sides(12, 2700)
    fill(3, 2800)


@window('win_22', 'Pub: etched glass and a glowing bar', ['pub'], ['The Gilded Stag', 'The Lamplighter', 'The Robin & Crown'], '#16251c')
def pub():
    street_glow()
    world((.012, .010, .008), 1)
    mah = M.wood('mahogany', 1.2, .25, .6)
    mx = M.wood('mahogany', 1.2, .25, .6, axis='X')
    st = B.Stage(M.wood('dark', 1, .5, .1, axis='Y'), M.paint('#5a1a16', .5, .15), ceil=M.lacquer('#6a2a18', .3))
    base = st.fz(2.2)
    # back bar: columns, arches, mirrors, shelves
    box(2.9, .02, 1.55, M.metal('chrome', .06), 0, loc=(0, 2.33, base + .72))
    box(2.9, .26, .74, mah, .004, loc=(0, 2.22, base))
    for x in (-1.40, -.70, 0, .70, 1.40):
        o = lathe([(.0, 0), (.045, 0), (.045, .05), (.030, .07), (.027, .5), (.026, .98), (.04, 1.02), (.045, 1.06), (0, 1.06)], mah, 32)
        o.location = (x, 2.14, base + .76)
        box(.12, .16, .06, mah, .006, loc=(x, 2.18, base + 1.82))
    box(2.92, .24, .07, mah, .015, 3, loc=(0, 2.20, base + 1.88))
    box(2.96, .28, .04, mah, .012, 3, loc=(0, 2.18, base + 1.95))
    for z in (.76, 1.12, 1.46):
        box(2.8, .18, .020, mah if z < 1 else M.pane('#d8f0ea', .1), .002, loc=(0, 2.20, base + z))
    backdrop()
    rs = scatter_rs(24)
    gls = [M.glass(c, 0, 1.36) for c in ('#b5651d', '#d9a441', '#8a3a10', '#e8dcc0', '#3a6a3a', '#a8c8d0')]
    for z in (.782, 1.142, 1.482):
        x = -1.30
        while x < 1.32:
            if min(abs(x - q) for q in (-1.40, -.70, 0, .70, 1.40)) < .06:
                x += .03
                continue
            k = rs.choice(['spirit', 'square', 'bordeaux', 'champagne'], p=[.45, .25, .2, .1])
            o = H.bottle(k, gls[rs.randint(6)] if k in ('spirit', 'square') else None, M.paper(['#eee4cc', '#1a1a1c', '#8a1a1a', '#e8d9a8'][rs.randint(4)]), [M.metal('gold', .3), M.lacquer('#8a0f16'), M.lacquer('#0f0f10')][rs.randint(3)], seed=int(rs.randint(99)))
            o.location = (x, 2.20 + rs.uniform(-.02, .02), base + z)
            k_ = .88
            o.scale = (k_,) * 3
            x += rs.uniform(.092, .115)
    for x in (-1.05, -.35, .35, 1.05):
        point((x, 2.16, base + 1.80), 3.4, kelvin(2350), .03)
    # the bar itself
    by = 1.32
    zb = st.fz(by) + 1.02
    box(2.9, .46, 1.0, mah, .004, loc=(0, by, st.fz(by)))
    for i in range(6):
        f = B.frame(.36, .62, mah, scale=.9)
        f.location = (-1.21 + i * .484, by - .235, st.fz(by) + .52)
    box(2.98, .60, .05, mx, .014, 4, loc=(0, by - .02, zb - .02))
    bz = zb + .03
    tube([(-1.45, by - .36, st.fz(by) + .16), (1.45, by - .36, st.fz(by) + .16)], .022, M.metal('brass', .12), seg=14)
    for i, x in enumerate((-.30, -.10, .10, .30)):
        o = R.beer_pump(i % 3)
        o.location = (x, by - .05, bz)
        o.scale = (1.12,) * 3
    drip = box(.86, .20, .014, M.metal('brass', .15), .004, loc=(0, by - .16, bz))
    beer = M.glass('#a5521a', 0, 1.34)
    for i, (x, y) in enumerate(((-.62, by - .12), (-.50, by - .20), (.62, by - .15), (.92, by - .08), (-1.10, by - .1))):
        pt = group([lathe([(0, .004), (.030, 0), (.034, .01), (.040, .10), (.044, .125), (.043, .152), (.041, .152), (.038, .10), (.031, .014), (0, .014)], M.glass('#ffffff', 0, 1.45), 40), lathe([(0, .015), (.030, .016), (.038, .10), (.0405, .128), (0, .128)], [beer, M.glass('#3a1608', 0, 1.34)][i % 2], 36), lathe([(0, .128), (.0405, .128), (.041, .146), (.03, .150), (0, .149)], M.plain('#f3e9d2', .8, sss=.3), 36)], 'pint')
        pt.location = (x, y, bz + .001)
        pt.scale = (1.15,) * 3
    for x in (-1.24, 1.22):
        l = H.lamp(.46, 'column', M.metal('brass', .15), '#d9a860', 3.0, .13, 9)
        l.location = (x, by + .02, bz)
    # stools
    for x in (-.95, -.32, .34, .98):
        st.put(H.stool(.76, mah, M.leather('#5a1014', .3), .18), x, .78, 20 * x)
    rg = R.rack_glasses(9)
    rg.location = (-.72, by + .02, 2.24)
    rg = R.rack_glasses(9)
    rg.location = (.72, by + .02, 2.24)
    for x in (-1.0, 0, 1.0):
        p = H.pendant('globe', M.metal('brass', .15), r=.13, drop=.35)
        p.location = (x, .95, 2.14)
    G.garland([(x, 1.98, 2.36 - .10 * abs(math.sin((x + 1.45) / 2.9 * pi * 4))) for x in np.linspace(-1.45, 1.45, 17)], 1.0, 3, True, 'red', .16)
    G.garland([(x, by - .33, bz - .06 - .10 * abs(math.sin((x + 1.45) / 2.9 * pi * 5))) for x in np.linspace(-1.45, 1.45, 21)], .75, 5, True, 'red', .18)
    w = G.wreath(.17, 1, 4, 'red', REDSAT(), True)
    w.location = (0, 2.02, base + 1.72)
    # etched lower lights right behind the pane, in a mahogany glazing bar
    et = M.etched('#e6dcc0', .5)
    for i in range(4):
        x = -1.2 + i * .8
        p = box(.76, .006, .56, et, 0, loc=(x, .045, .10))
        a = np.linspace(0, TAU, 60, endpoint=False)
        cl = M.pane('#fff6e0', .06)
        fr = B.frame(.62, .42, M.plain('#f6edd4', .6), scale=.35)
        fr.location = (x, .040, .38)
        for r, k in ((.13, 1.0), (.105, 1.0)):
            tube(np.stack([x + r * 1.35 * np.cos(a), 0 * a + .040, .38 + r * np.sin(a)], 1), .003, M.plain('#fff6e2', .6), cyclic=True, seg=4)
        s_ = X.snowflake(.085, M.plain('#fff6e2', .6), 3)
        s_.location = (x, .040, .38)
        for q in (-1, 1):
            for j in range(5):
                l = G.petal(.05, .022, .1, .1, M.plain('#fff6e2', .6))
                l.location = (x + q * (.20 + .012 * j), .038, .30 + .035 * j)
                l.rotation_euler = (pi / 2, q * (.8 - .1 * j), 0)
    box(3.2, .05, .06, mx, .010, 3, loc=(0, .045, .68))
    box(3.2, .05, .07, mx, .010, 3, loc=(0, .045, .02))
    for x in (-1.58, -.80, 0, .80, 1.58):
        box(.045, .05, .64, mah, .010, 3, loc=(x, .045, .06))
    for x in (-1.1, -.4, .4, 1.1):
        spot((x, .5, 2.5), (x, by - .1, bz), 70, kelvin(2700), 60, .9, .04)
        spot((x, 1.3, 2.5), (x, 2.2, 1.2), 44, kelvin(2500), 70, .9, .04)
        spot((x, .35, 2.5), (x, .8, .4), 34, kelvin(2700), 60, .9, .04)
    area((0, .30, .9), (0, .02, .35), (2.8, .5), 16, kelvin(2600))
    sides(16, 2600)
    fill(3, 2700)


@window('win_23', 'Restaurant: candlelit tables', ['restaurant'], ['Juniper & Thyme', 'Osteria Bellwether'], '#202a26')
def restaurant():
    street_glow()
    world((.012, .010, .008), 1)
    pn = M.paint('#1d2f2a', .4, .2)
    st = B.Stage(M.parquet('dark', 1, .3), pn, ceil=M.plain('#0c1412', .9))
    B.panelling(st, pn, 4, .0, gilt=M.metal('gold', .3))
    base = st.fz(2.3)
    for x in (-.96, 0, .96):
        m = B.mirror(.66, .92, M.metal('gold', .2), 1)
        m.location = (x, 2.29, base + 1.62)
    bq = R.banquette(2.86, M.velvet('#6a1622'), 1.05)
    bq.location = (0, 2.02, base - .02)
    backdrop()
    cl = M.linen('#f0e9db')
    ch = M.wood('mahogany', 1.4)
    rs = scatter_rs(25)
    def lay(x, y, r, d, n, round_=False):
        z = st.fz(y) + .74
        e = []
        if round_:
            st.put(H.round_table(r, .72, ch, M.metal('iron')), x, y)
            a = np.linspace(0, TAU, 160, endpoint=False)
            o = sheet(lambda U, V: ((r + .015 + .05 * np.clip(V - .3, 0, 1)) * np.minimum(V / .3, 1) * np.cos(U * TAU) * (1 + .05 * np.cos(U * TAU * 9) * np.clip(V - .35, 0, 1)), (r + .015 + .05 * np.clip(V - .3, 0, 1)) * np.minimum(V / .3, 1) * np.sin(U * TAU) * (1 + .05 * np.cos(U * TAU * 9) * np.clip(V - .35, 0, 1)), z - np.clip(V - .3, 0, 1) * .62), 160, 26, cl, wrap_u=True)
            o.location = (x, y, 0)
        else:
            st.put(H.table(r * 2, d, .735, ch, 'turned', cl, .30), x, y)
        z += .007
        pts = [(-1, 0), (1, 0)] if not round_ else [(math.cos(q), math.sin(q)) for q in np.linspace(0, TAU, n, endpoint=False) + .4]
        for i, (a, b) in enumerate(pts):
            px, py = x + a * r * .58, y + b * r * .55
            p = H.plate(.125, M.ceramic('#f4efe6'), M.metal('gold'))
            p.location = (px, py, z)
            nk = lathe([(0, 0), (.032, 0), (.026, .03), (.012, .07), (.0, .12)], M.linen('#7a1622'), 12, fn=lambda V, th, p: V * rad(1 + .2 * np.cos(4 * th)[None], p))
            nk.location = (px, py, z + .012)
            g = H.wineglass(.21, .038, M.glass('#5a0612', 0, 1.35) if i % 2 else None)
            g.location = (x + a * r * .30 + .05, y + b * r * .3 + .10, z)
        c = X.candle(.085, .024, M.wax('#f3e6cc', .7), None, True, False, int(rs.randint(99)))
        c.location = (x, y, z + .004)
        t = H.tumbler(.10, .040)
        t.location = (x, y, z)
        point((x, y - .03, z + .13), 3.0, kelvin(2000), .015)
        bv = lathe([(0, 0), (.022, 0), (.028, .03), (.012, .08), (.014, .11), (.011, .11)], M.ceramic('#1d3a34'), 28)
        bv.location = (x - .09, y + .06, z)
        for i in range(3):
            rr = G.rose(.022, ['#b01522', '#f1e3d6'][i % 2], i)
            rr.location = (x - .09 + .02 * math.cos(i * 2.1), y + .06 + .02 * math.sin(i * 2.1), z + .13)
        sp = G.holly(.09, int(rs.randint(50)))
        sp.location = (x + .10, y - .06, z + .010)
        sp.rotation_euler = (-1.3, 0, 1)
    lay(-.92, 1.52, .34, .56, 2)
    lay(.0, 1.56, .34, .56, 2)
    lay(.92, 1.52, .34, .56, 2)
    lay(-.62, .74, .42, .8, 3, True)
    lay(.66, .70, .42, .8, 3, True)
    for x, y, r in ((-1.18, .86, 80), (-.60, .30, 180), (-.06, .82, -80), (.12, .62, 95), (.70, .24, 184), (1.22, .82, -76)):
        st.put(H.bentwood(ch, M.velvet('#6a1622')), x, y, r)
    for x in (-1.0, -.34, .34, 1.0):
        p = H.pendant('globe', M.metal('brass', .15), r=.105, drop=.5)
        p.location = (x, 1.15, 1.98 + .08 * (abs(x) < .5))
    G.garland([(x, 2.18, 2.36 - .08 * abs(math.sin((x + 1.45) / 2.9 * pi * 3))) for x in np.linspace(-1.42, 1.42, 13)], .9, 7, True, 'gold', .2)
    st.put(G.tree(1.7, .42, 5, 'gold', 40, 130, 'star', pot=M.metal('brass', .3)), 1.28, 1.86)
    for x in (-.92, 0, .92):
        spot((x, 1.0, 2.5), (x, 1.55, .9), 50, kelvin(2700), 40, .8, .03)
        spot((x, 1.5, 2.5), (x, 2.2, 1.1), 26, kelvin(2600), 70, .9, .03)
    for x in (-.62, .66):
        spot((x, .12, 2.52), (x, .74, .8), 80, kelvin(2700), 36, .8, .03)
    sides(16, 2600)
    fill(3, 2700)
