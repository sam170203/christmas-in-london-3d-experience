"""Patisserie, florist, watchmaker, knitwear, shoes, laid table, great bauble, paper London."""
from .common import *


def _w(o, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Position without touching the prop's own scale."""
    return group([o], 'w', loc, rot)


@window('win_10', 'Patisserie: cakes under glass and a gingerbread terrace', ['food', 'patisserie', 'cafe'], ['Butterwick Patisserie', 'Clementine Bakehouse'], '#4b6a72')
def patisserie():
    world((.035, .035, .035), 1)
    wall = M.paint('#7fa3a4', .45, .15)
    wh = M.paint('#ece5d6', .4, .2)
    st = B.Stage(M.marble('white', 1.0, .2), wall, ceil=M.plain('#5c7a7c', .9))
    B.panelling(st, wall, 3, 0, gilt=wh)
    brass = M.metal('brass', .16)
    marb = M.marble('white', 1.6, .15)
    for z in (1.42, 1.86):
        box(2.7, .28, .028, marb, .003, loc=(0, 2.18, z))
        for x in (-1.2, -.4, .4, 1.2):
            tube(spline([(x, 2.31, z - .15), (x, 2.24, z - .12), (x, 2.06, z - .005)], 14), .007, brass, seg=8)
    backdrop()
    rs = scatter_rs(10)
    for z in (1.45, 1.89):
        x = -1.24
        while x < 1.2:
            k = rs.randint(5)
            if k == 0:
                o, w = D.loaf('boule'), .26
            elif k == 1:
                o, w = D.cake('bundt', .10, .085), .24
            elif k == 2:
                o, w = D.basket(.30, .20, .10, lid=False), .34
                for j in range(7):
                    c = D.croissant(s=.9)
                    c.location = (x + .06 + .045 * j, 2.14, z + .085 + .02 * (j % 2))
                    c.rotation_euler = (.3, 0, rs.uniform(-.6, .6))
            elif k == 3:
                o, w = D.cake(['victoria', 'chocolate'][rs.randint(2)], .10, .085), .24
            else:
                o, w = D.jar(.05, .15, ['#d98a3a', '#8a1a2a', '#e8c9a0'][rs.randint(3)], cloth=M.wool('#7fa3a4', '#f4efe4', 'check')), .13
            o.location = (x + w / 2, 2.16, z)
            x += w + rs.uniform(.03, .08)
    # marble counter with centrepiece
    st.put(B.plinth(2.0, .56, .56, wh, cap=marb), 0, 1.30)
    zc = st.fz(1.30) + .582
    s = D.cake_stand(.22, .16, M.ceramic('#f4efe6'))
    s.location = (0, 1.30, zc)
    c = D.cake('wedding', .20, .16)
    c.location = (0, 1.30, zc + .165)
    for sg in (-1, 1):
        s = D.cake_stand(.17, .10 + .06 * (sg > 0), M.ceramic('#7fa3a4') if sg > 0 else brass, True)
        s.location = (sg * .44, 1.26, zc)
        c = D.cake('christmas' if sg < 0 else 'chocolate', .125, .09)
        c.location = (sg * .44, 1.26, zc + .104 + .06 * (sg > 0))
        # macaron cone trees
        x, y = sg * .82, 1.32
        lathe([(0, 0), (.095, 0), (.012, .50), (0, .50)], M.plain('#f3e6d4', .7), 40).location = (x, y, zc + .03)
        cols = ['#d98a9a', '#b8c98a', '#e8c37a', '#c9a0c0', '#f0e2cc', '#8ab0b0']
        for i in range(13):
            f = i / 13
            R = .100 * (1 - f) + .012
            m = max(3, int(TAU * R / .045))
            for j in range(m):
                a = TAU * (j + .5 * (i % 2)) / m
                o = H.proto(('mac', (i + j) % 6), lambda q=(i + j) % 6: D.macaron(cols[q]))
                o.location = (x + R * math.cos(a), y + R * math.sin(a), zc + .05 + f * .48)
                o.rotation_mode = 'QUATERNION'
                o.rotation_quaternion = Vector((math.cos(a), math.sin(a), .22)).to_track_quat('Z', 'X')
        t = G.star(.045, M.metal('gold', .15))
        t.location = (x, y, zc + .58)
    # gingerbread terrace on a snowy bank in front
    G.snow_drift(2.7, .8, .10, 2, M.plain('#f8f5ee', .8)).location = (0, .62, st.fz(.62) - .01)
    for i, (x, y, sc, r) in enumerate(((-.98, .72, 1.25, 8), (-.52, .80, 1.05, -4), (.52, .80, 1.1, 5), (1.0, .70, 1.35, -8))):
        h = D.gingerbread_house(sc, i)
        st.put(h, x, y, r, .055)
        h.scale = (sc, sc, sc * [1, 1.25, 1.12, 1][i])
        q = point((x, y - .30, st.fz(y) + .16), .5, kelvin(2200), .03)
    for i in range(9):
        o = D.gingerbread_man()
        x = -1.2 + i * .30 + rs.uniform(-.04, .04)
        st.put(o, x, .40 + .05 * math.sin(i * 2), rs.uniform(-16, 16), .045)
        o.scale = (1.15,) * 3
    for i in range(16):
        y = rs.uniform(.45, 1.0)
        x = rs.uniform(-1.4, 1.4)
        o = lathe([(0, .26), (.035, .15), (.028, .15), (.055, .06), (.044, .06), (.07, 0), (0, 0)], M.crust('#3f6a3a', '#1f3a1c', .6), 9, angle=20)
        k = rs.uniform(.6, 1.1)
        o.scale = (k,) * 3
        o.location = (x, y, st.fz(y) + .05)
    for i in range(7):
        st.put(D.candy_cane(.36, .013), [-1.38, -1.30, -.20, -.06, .10, .24, 1.36][i], .56 + .05 * (i % 2), i * 40, .05)
    for x in (-.92, 0, .92):
        p = H.pendant('globe', brass, r=.11, drop=.5)
        p.location = (x, 1.15, 2.16)
    G.garland([(x, 2.24, 2.36 - .10 * abs(math.sin((x + 1.36) / 2.72 * pi * 4))) for x in np.linspace(-1.36, 1.36, 17)], .75, 4, True, 'red', .18)
    key(0, 1.2, 1.1, 90, .4, a=36, k=3200)
    for s in (-1, 1):
        key(s * .6, 1.25, .9, 80, s * .9, a=40, k=3200)
        spot((s * .75, .06, 2.55), (s * .75, .7, .2), 55, kelvin(3100), 36, .8, .03)
    spot((0, .06, 2.55), (0, .6, .1), 40, kelvin(3100), 40, .8, .03)
    wash((-1.1, -.4, .4, 1.1), 34, 3300, 1.5)
    sides(14, 3300)
    fill(4, 3300)


@window('win_11', 'Florist: wreath wall, amaryllis and frosted eucalyptus', ['florist'], ['Fern & Hellebore', 'Posy Whitlow'], '#24392c')
def florist():
    world((.02, .025, .02), 1)
    wd = M.wood('dark', 1.3, .7, 0, axis='Z')
    st = B.Stage(M.brick('#3a322c', '#51463c', '#26221e', 1.4), M.paint('#2c352e', .7, 0), ceil=M.wood('dark', 1))
    for i in range(20):
        box(.142, .02, 2.3, wd, .004, loc=(-1.36 + i * .1445, 2.33, st.fz(2.33)))
    backdrop()
    rs = scatter_rs(21)
    red, gd, iv, gr = REDSAT(), GOLDSAT(), M.satin('#efe4d0'), M.velvet('#1d4a34')
    for i, (x, z, R, style, bw, fr) in enumerate(((0, 1.80, .40, 'red', red, False), (-.82, 2.02, .24, 'gold', gd, False), (-.98, 1.42, .27, 'red', iv, True), (.84, 1.98, .26, 'red', gr, True), (1.02, 1.40, .24, 'gold', red, False))):
        w = G.wreath(R, 1.05 if R < .3 else 1.3, i, style, bw, True, fr)
        w.location = (x, 2.24, z)
        tube([(x, 2.29, z + R * .95), (x, 2.31, 2.50)], .003, M.satin('#8f0f1a'), seg=5)
    # stepped staging
    zn = M.metal('pewter', .4)
    crate = M.wood('pine', 1.6, .75, 0, axis='X')
    for y, h, w in ((1.72, .62, 2.6), (1.36, .40, 2.7), (1.02, .20, 2.75)):
        z = st.fz(y)
        for i in range(3):
            box(w, .10, .022, crate, .003, loc=(0, y - .11 + i * .11, z + h))
        for x in np.linspace(-w / 2 + .1, w / 2 - .1, 4):
            box(.05, .28, h, crate, .004, loc=(x, y, z))
    terr = M.plain('#a4532c', .85)
    pots = [terr, M.ceramic('#e9e2d4'), M.lacquer('#22402f', .3), M.metal('copper', .25)]
    am = ['#b80f1c', '#f0e4da', '#c8283a', '#e9a9a4']
    for i, x in enumerate(np.linspace(-1.12, 1.12, 8)):
        o = G.amaryllis(.50 + .07 * (i % 3), am[i % 4], i, pots[(i * 3) % 4])
        o.location = (x + rs.uniform(-.03, .03), 1.72, st.fz(1.72) + .645)
    for i, x in enumerate(np.linspace(-1.18, 1.18, 8)):
        if i % 3 == 1:
            o = group([lathe([(0, 0), (.085, 0), (.11, .20), (.114, .20), (.112, .206), (.10, .20), (0, .17)], zn, 48)] + [_w(G.eucalyptus(.42, i * 5 + j), (.05 * math.cos(j * 1.05), .05 * math.sin(j * 1.05), .16), (rs.uniform(-18, 18), rs.uniform(-24, 24), j * 60)) for j in range(6)], 'bucket')
        else:
            o = group([_w(G.poinsettia(.17 + .02 * (i % 2), ['#b3101c', '#f0e2cf', '#c96a72'][i % 3], i), (0, 0, .26)), G.pot_(pots[i % 4], .085, .14)], 'pt')
        o.location = (x + rs.uniform(-.03, .03), 1.36, st.fz(1.36) + .425)
    for i, x in enumerate(np.linspace(-1.22, 1.22, 9)):
        k = i % 3
        if k == 0:
            o = G.tree(.46, .17, i, ['gold', 'red', 'gold'][i % 3], 10, 26, 'none' if False else 'star', pot=pots[(i // 3 + 1) % 4])
        elif k == 1:
            o = group([lathe([(0, 0), (.08, 0), (.10, .17), (.104, .17), (.09, .165), (0, .14)], zn, 48)] + [_w(G.rose(.042, ['#f1e3d6', '#b01522', '#e0a49a'][i % 3], j), (.062 * math.cos(j * 2.4) * math.sqrt(j / 16) * 1.5, .062 * math.sin(j * 2.4) * math.sqrt(j / 16) * 1.5, .215 - .03 * j / 16), (math.degrees(-math.sin(j * 2.4) * .5), math.degrees(math.cos(j * 2.4) * .5), 0)) for j in range(17)], 'roses')
        else:
            o = group([G.pot_(pots[(i + 1) % 4], .08, .13)] + [_w(G.holly(.15, i * 7 + j), (.03 * math.cos(j), .03 * math.sin(j), .12 + .02 * j), (rs.uniform(-60, -10), 0, j * 72)) for j in range(6)], 'hol')
        o.location = (x, 1.02, st.fz(1.02) + .225)
    # floor: logs, lanterns, buckets, ribbon reels
    bark = M.wood('dark', 3, .9, 0)
    cut = M.wood('pine', 4, .8, 0)
    for i, (x, z) in enumerate(((-1.20, 0), (-1.08, 0), (-.96, 0), (-1.14, .105), (-1.02, .105), (-1.08, .21))):
        y = .62
        c = group([cyl(.058, .30, bark, .002, 28), lathe([(0, .3005), (.052, .3005)], cut, 28)], 'log')
        c.rotation_euler = (pi / 2, 0, 0)
        c.location = (x, y + .15, st.fz(y) + .058 + z)
    st.put(H.lantern(.46), -.62, .60, 8)
    st.put(H.lantern(.34), -.38, .42, -12)
    st.put(H.lantern(.40, M.metal('copper', .3)), 1.22, .58, -14)
    for i, (x, y, k) in enumerate(((.10, .56, 0), (.44, .48, 1), (.80, .56, 2))):
        b = group([lathe([(0, 0), (.095, 0), (.125, .24), (.130, .24), (.128, .247), (.115, .24), (0, .2)], zn, 48)] +
                  ([_w(G.cone_(.10), (rs.uniform(-.07, .07), rs.uniform(-.07, .07), .21 + .02 * (j % 3)), (rs.uniform(-70, 70), rs.uniform(-70, 70), 0)) for j in range(9)] if k == 0 else
                   [_w(G.amaryllis(.42, am[(j + i) % 4], j + 20 * i), (.05 * math.cos(j * 2.1), .05 * math.sin(j * 2.1), .10), (rs.uniform(-12, 12), rs.uniform(-14, 14), j * 120)) for j in range(3)] if k == 1 else
                   [_w(G.holly(.24, j), (.05 * math.cos(j), .05 * math.sin(j), .20), (rs.uniform(-80, -30), rs.uniform(-20, 20), j * 60)) for j in range(9)]), 'bk')
        st.put(b, x, y)
    for i in range(70):
        y = rs.uniform(.1, .8)
        o = G.petal(.022, .016, .2, .4, M.leaf(['#b01522', '#f1e3d6', '#31502f'][i % 3]))
        o.location = (rs.uniform(-1.4, 1.4), y, st.fz(y) + .004)
        o.rotation_euler = (rs.normal(0, .3), rs.normal(0, .3), rs.uniform(0, 6))
    # greenery ceiling
    G.garland([(x, 1.5 + .2 * math.sin(x * 3), 2.44 - .07 * math.cos(x * 5)) for x in np.linspace(-1.45, 1.45, 11)], 1.6, 3, True, 'red', .2)
    for i in range(15):
        e = G.eucalyptus(.30 + .2 * rs.rand(), 40 + i)
        e.rotation_euler = (pi + rs.normal(0, .15), rs.normal(0, .2), rs.uniform(0, 6))
        e.location = (rs.uniform(-1.35, 1.35), rs.uniform(.9, 1.7), 2.46)
    for x in (-.72, .72):
        p = H.pendant('cone', M.metal('copper', .25), r=.16, drop=.4)
        p.location = (x, .95, 2.18)
    key(0, 2.2, 1.7, 150, 0, .5, a=40, k=3000)
    for x in (-1.0, -.35, .35, 1.0):
        key(x, 1.5, 1.0, 130, x * .9, .3, a=50, k=3050)
        spot((x, .06, 2.55), (x, .6, .2), 90, kelvin(3000), 36, .8, .03)
    wash((-.9, 0, .9), 95, 3000, 1.6)
    sides(14, 3000)
    fill(9, 3100)


@window('win_12', 'Watchmaker: inside the great clock', ['watch', 'luxury'], ['Everard Gaunt'], '#12201c')
def watches():
    world((.006, .008, .008), 1)
    st = B.Stage(M.lacquer('#070b0a', .06), M.paint('#10231e', .4, .2), ceil=M.plain('#050807', .9))
    br, gd, st_, cop = M.metal('brass', .2), M.metal('gold', .15), M.metal('steel', .18), M.metal('copper', .2)
    rs = scatter_rs(6)
    # back layer of slow, dark wheels
    for i, (x, z, r, t, m) in enumerate(((-1.22, 2.05, .40, 34, br), (-1.30, 1.18, .42, 38, st_), (1.24, 2.10, .38, 32, cop), (1.30, 1.28, .40, 36, br), (-.86, .62, .34, 30, cop), (.92, .66, .32, 28, st_), (0, 2.42, .34, 30, br))):
        g = R.gear(r, t, .03, m, 5 + i % 3)
        g.location = (x, 2.24, z)
        g.rotation_euler = (0, rs.uniform(0, 1), 0)
    backdrop()
    cx, cz, Rr = 0, 1.42, .92
    # skeleton dial: chapter ring only, movement visible behind
    ring = lathe([(Rr * .80, 0), (Rr * .80, .02), (Rr * 1.0, .02), (Rr * 1.0, 0)], M.ceramic('#f0e8d6', .15), 160, angle=30)
    ring.rotation_euler = (pi / 2, 0, 0)
    ring.location = (cx, 1.52, cz)
    for r0, r1, d in ((1.0, 1.09, .07), (.775, .80, .035)):
        q = lathe([(Rr * r0, 0), (Rr * r0, d * .8), (Rr * (r0 + r1) / 2, d), (Rr * r1, d * .7), (Rr * r1, 0)], gd, 160, angle=50)
        q.rotation_euler = (pi / 2, 0, 0)
        q.location = (cx, 1.53, cz)
    blk = M.lacquer('#0a0a10', .15)
    for i, s in enumerate(['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
        a = TAU * i / 12
        t = text(s, 'playfair-display', .165, blk, .003, weight=700)
        t.location = (cx + Rr * .90 * math.sin(a), 1.497, cz + Rr * .90 * math.cos(a))
        t.rotation_euler = (0, a, 0)
        for ch in t.children:
            pass
    for i in range(60):
        a = TAU * i / 60
        b = box(.004 if i % 5 else .010, .003, .020 if i % 5 else .028, blk, 0, base=False)
        b.location = (cx + Rr * .985 * math.sin(a), 1.497, cz + Rr * .985 * math.cos(a))
        b.rotation_euler = (0, a, 0)
    def hand(L, w, ang):
        e = shape([[(-w * .3, -.16 * L), (w * .3, -.16 * L), (w * .5, L * .10), (w * .28, L * .52), (w * .9, L * .66), (w * .30, L * .78), (0, L), (-w * .30, L * .78), (-w * .9, L * .66), (-w * .28, L * .52), (-w * .5, L * .10)]], .012, M.lacquer('#14306a', .08), .003)
        e.location = (cx, 1.45, cz)
        e.rotation_euler = (0, math.radians(ang), 0)
        return e
    hand(.52, .055, 309)
    o = hand(.80, .042, 57)
    o.location.y = 1.43
    ball(.045, gd, (cx, 1.43, cz), 32, scale=(1, .5, 1))
    # movement
    for i, (x, z, r, t, m, y) in enumerate(((0, 0, .36, 48, br, 1.86), (-.40, .20, .22, 28, gd, 1.78), (-.30, -.34, .20, 26, cop, 1.80), (.36, .26, .24, 32, gd, 1.80), (.40, -.22, .26, 34, br, 1.84), (.04, -.46, .17, 22, st_, 1.76), (-.02, .48, .18, 24, st_, 1.82), (.16, .06, .13, 16, st_, 1.68), (-.17, -.08, .15, 20, gd, 1.70), (-.56, -.12, .16, 22, st_, 1.86), (.62, .06, .15, 20, cop, 1.9))):
        g = R.gear(r, t, .028, m, 4 + i % 3)
        g.location = (cx + x, y, cz + z)
        g.rotation_euler = (0, rs.uniform(0, 1), 0)
    t = np.linspace(0, TAU * 6, 260)
    tube(np.stack([cx + .02 - .0 + (.02 + .017 * t / TAU) * np.cos(t), 1.62 + 0 * t, cz - .22 + (.02 + .017 * t / TAU) * np.sin(t)], 1), .0025, M.lacquer('#1c3f8a', .1), seg=5)
    # tiers with watches on ivory cushions
    vel = M.velvet('#123228')
    for i, (y, h, w) in enumerate(((1.12, .34, 2.1), (.84, .22, 2.35), (.56, .11, 2.6))):
        st.put(B.plinth(w, .28, h, vel, cap=gd), 0, y)
        n = 7 + i * 1
        for j in range(n):
            x = (j - (n - 1) / 2) * w * .90 / (n - 1)
            if i == 0 and abs(x) < .1:
                continue
            q = Z.watch(.022 + .003 * ((i + j) % 2), ['#1a1008', '#4a1a12', '#14243a', '#2a3a2c', '#6a4a2a'][(i * 3 + j) % 5], [gd, st_, M.metal('rose', .12)][(i + j) % 3], ['#f4efe4', '#0f1f3a', '#122a20', '#f0e2c4'][(i * 2 + j) % 4])
            q.scale = (1.75,) * 3
            st.put(q, x, y, rs.uniform(-8, 8), h + .02 + .062)
            box(.07, .06, .016, M.lacquer('#0a0f0d', .1), .003, loc=(x, y, st.fz(y) + h + .014))
    st.put(H.mantel_clock(.40), 0, 1.12, 0, .355)
    for i, (x, y) in enumerate(((-1.24, .34), (-1.05, .26), (1.20, .32), (.92, .24), (-.40, .24), (.30, .26))):
        g = R.gear([.10, .06, .11, .07, .05, .065][i], [22, 16, 24, 18, 14, 16][i], .014, [br, cop, gd, st_, br, gd][i], 5)
        g.rotation_euler = (math.radians(-78), 0, rs.uniform(0, 3))
        g.location = (x, y, st.fz(y) + .03)
    st.put(X.gift(.22, .20, .16, M.wrap('#123228', '#d9b566', 'thin'), GOLDSAT(), seed=1), -1.30, .52, 16)
    st.put(X.gift(.20, .20, .13, M.wrap('#efe4cf', '#c9a24e', 'dots'), M.satin('#123228'), seed=2), 1.32, .54, -12)
    # brass pendulums hanging
    for x, z in ((-1.18, 1.0), (1.18, .98)):
        tube([(x, 1.1, z), (x, 1.1, 2.6)], .006, br)
        d = lathe([(0, .018), (.07, .012), (.095, 0), (.07, -.012), (0, -.018)], gd, 56, smooth_pts=30)
        d.rotation_euler = (pi / 2, 0, 0)
        d.location = (x, 1.1, z)
    key(0, 1.5, 1.4, 120, -.8, .4, a=54, k=3300)
    key(0, 1.5, 1.4, 90, .9, .4, a=54, k=3000)
    for x in (-.7, .7):
        spot((x, 1.66, 2.5), (x * .4, 1.95, 1.3), 60, kelvin(2700), 80, .9, .03)
    point((0, 2.1, 1.4), 16, kelvin(2300), .1)
    for x in (-.9, -.3, .3, .9):
        spot((x * 1.05, .10, 2.55), (x, .85, .4), 60, kelvin(3500), 26, .7, .02)
    sides(12, 3000)
    fill(3, 3300)


@window('win_13', 'Cashmere and knitwear: a wall of folded colour', ['clothing', 'cashmere', 'luxury'], ['Loom & Lantern', 'Fenella Ashby'], '#3a2a22')
def knitwear():
    world((.03, .026, .022), 1)
    oak = M.wood('oak', 1.2, .5, .1, axis='X')
    st = B.Stage(M.parquet('oak', 1.0, .4), M.wood('oak', 1.2, .5, .1), ceil=M.plain('#3a2c20', .9))
    base = st.fz(2.1)
    sh, zs = B.shelf_unit(2.88, 2.16, oak, 6, .32, M.wood('oak', 1.2, .55, .1), bays=6, t=.028)
    sh.location = (0, 2.03, base)
    backdrop()
    rs = scatter_rs(3)
    grad = [['#7a1218', '#97202a', '#b34a4a', '#cf8a80', '#e3bdb0', '#efe0d2'], ['#8a2f14', '#a8481c', '#c26a2e', '#d18e4e', '#dcb27e', '#ead6b4'], ['#6d4a24', '#8c6534', '#a98450', '#c0a072', '#d6be98', '#e8dac0'],
            ['#1f3a2a', '#35543c', '#557355', '#7c9474', '#a5b598', '#d0d6c0'], ['#16253f', '#24395c', '#3e587e', '#6680a2', '#98abc2', '#ccd4dc'], ['#33203a', '#4e3556', '#705378', '#957c9a', '#bba8ba', '#ddd2d8']]
    kn = {c: M.knit(c, 1.2, False) for r in grad for c in r}
    for r in range(6):
        for b in range(6):
            if (r, b) in ((2, 1), (4, 4)):
                o = S.yarn(.10, M.wool(grad[r][b]), r)
                o.location = (-1.44 + 2.88 * (b + .5) / 6, 2.02, base + zs[r] + .10)
                continue
            c = kn[grad[r][b]]
            n = 4
            o = S.stack([c] * n, .35, .26, .054, seed=r * 6 + b)
            o.location = (-1.44 + 2.88 * (b + .5) / 6, 2.04, base + zs[r])
    skin = M.linen('#d9cbb2')
    from .a_fashion import fig
    crm = M.knit('#e9dfcc', 1.0)
    fig('female', 'stand', -.78, 1.20, 12, st, skin, 1.80, headless=True, heel=0, dress=[
        lambda b: F.trousers(b, M.wool('#6e6152')), lambda b: F.top(b, crm, hem=b.waist - .16, neck='roll', sleeves=True, ease=.022), lambda b: F.scarf_worn(b, M.wool('#a5303a', '#e9dcc4', 'tartan')), lambda b: F.boots(b, M.leather('#3a2012'))])
    fig('male', 'stand', .80, 1.26, -12, st, skin, 1.88, headless=True, heel=0, dress=[
        lambda b: F.trousers(b, M.wool('#2b303a')), lambda b: F.top(b, M.knit('#35543c', 1.0), hem=b.waist - .14, neck='roll', sleeves=True, ease=.024), lambda b: F.scarf_worn(b, M.wool('#c9a878', '#5a4028', 'check')), lambda b: F.boots(b, M.leather('#1a120c'))])
    # giant wool balls and needles
    big = [(0, .82, .36, '#a8202c'), (-.42, .50, .22, '#e4d6bc'), (.46, .52, .25, '#c98a3a'), (-1.10, .56, .20, '#35543c'), (1.12, .58, .21, '#24395c'), (.10, .32, .13, '#e9dfcc'), (-.76, .32, .12, '#c26a2e'), (.84, .30, .13, '#97202a')]
    for i, (x, y, r, c) in enumerate(big):
        o = S.yarn(r, M.wool(c), i)
        o.location = (x, y, st.fz(y) + r * .98)
    nd = M.wood('pine', 1.6, .35, .3)
    for s in (-1, 1):
        e = group([lathe([(0, 0), (.013, .05), (.013, 1.28), (0, 1.28)], nd, 24), ball(.038, nd, (0, 0, 1.30), 24)], 'needle')
        e.location = (s * -.17, .86, st.fz(.8) + .20)
        e.rotation_euler = (0, math.radians(s * 25), 0)
    for i in range(3):
        P = spline([(rs.uniform(-1, 1), rs.uniform(.2, .5), 0) for _ in range(9)], 260)
        P[:, 2] = np.array([st.fz(y) for y in P[:, 1]]) + .008
        tube(P, .006, M.wool(['#a8202c', '#e4d6bc', '#c98a3a'][i]), seg=6)
    st.put(D.basket(.44, .32, .24, lid=False), -1.22, .92, 8)
    for i in range(6):
        o = S.yarn(.07, M.wool(['#e4d6bc', '#cf8a80', '#7c9474', '#6680a2', '#dcb27e', '#97202a'][i]), 20 + i)
        o.location = (-1.34 + .12 * (i % 3), .86 + .12 * (i // 3), st.fz(.9) + .27)
    G.garland([(x, 2.0, 2.40 - .05 * math.cos(x * 6)) for x in np.linspace(-1.42, 1.42, 9)], .9, 7, True, 'gold', .24)
    for s in (-1, 1):
        key(s * .80, 1.2, 1.3, 130, s * .35, a=40, k=3050)
        key(s * .80, 1.2, 1.2, 50, s * 1.25, a=40, k=3050)
        key(s * .85, .5, .3, 50, s * .8, a=40, k=3000)
    key(0, .75, .4, 100, .3, a=36, k=3050)
    wash((-1.2, -.72, -.24, .24, .72, 1.2), 34, 3050, 1.0, 1.55)
    for x in (-1.1, -.4, .4, 1.1):
        spot((x, .6, 2.5), (x, 2.1, 1.0), 44, kelvin(3050), 64, .9, .04)
    sides(12, 3000)
    fill(5, 3100)


@window('win_14', 'Shoemaker: the ribboned staircase', ['shoes', 'luxury'], ['Tidewell & Crane'], '#3a2114')
def shoes():
    world((.02, .03, .026), 1)
    em = M.paint('#0f4a3a', .35, .25)
    st = B.Stage(M.marble('black', .8, .15), em, ceil=M.plain('#08201a', .9))
    B.panelling(st, em, 4, 0, gilt=M.metal('gold', .25))
    backdrop()
    iv, gd, red = M.lacquer('#efe6d4', .18), M.metal('gold', .15), M.velvet('#8f0c16')
    rs = scatter_rs(8)
    # helical stair rising left -> right -> centre
    steps = []
    n = 13
    for i in range(n):
        t = i / (n - 1)
        a = -2.35 + t * 4.6
        x = 1.02 * math.cos(a - pi / 2) * (1 - .32 * t) * 1.0
        y = 1.28 + .55 * math.sin(a - pi / 2) * (1 - .3 * t)
        z = .10 + 1.56 * t
        steps.append((x, y, z, math.degrees(a)))
    kinds = [('pump', '#8f0c16'), ('brogue', '#5a2c14'), ('pump', '#0e0d10'), ('boot', '#3a1d10'), ('pump', '#c9a24e'), ('brogue', '#120d0b'), ('boot', '#6a1018'), ('pump', '#e8dcc8')]
    for i, (x, y, z, r) in enumerate(steps):
        b = box(.52, .30, .060, iv, .008, 3)
        b.location = (x, y, z)
        g_ = box(.53, .31, .012, gd, .003, 2)
        g_.location = (x, y, z + .010)
        c = box(.26, .315, .008, red, .003, 2)
        c.location = (x, y, z + .060)
        c2 = box(.26, .008, .065, red, .002)
        c2.location = (x, y - .154, z)
        tube([(x + .20, y + .05, st.fz(y)), (x + .20, y + .05, z)], .010, gd)
        tube([(x - .20, y + .05, st.fz(y)), (x - .20, y + .05, z)], .010, gd)
        if i % 1 == 0:
            k, c = kinds[(i * 3) % 8]
            m = M.leather(c, .22) if k != 'pump' else (M.lacquer(c, .06) if c != '#c9a24e' else M.glitter('#d9b566'))
            for s in (-1, 1):
                o = A.pump(m) if k == 'pump' else (A.brogue(m) if k == 'brogue' else A.boot(m, h=.30))
                o.location = (x + s * .068, y - .03 + s * .03, z + .068)
                o.rotation_euler = (0, 0, math.radians(62 + s * 6) if i % 2 else math.radians(118 + s * 6))
                o.scale = [q * 1.08 for q in o.scale]
    # satin ribbon winding through
    P = spline([(-1.5, .9, .30), (-.9, .5, .55), (0, .55, .70), (.9, .7, 1.05), (1.1, 1.5, 1.45), (.2, 1.9, 1.85), (-.8, 1.7, 2.05), (-1.2, 1.2, 2.32)], 240)
    T_ = np.gradient(P, axis=0)
    T_ /= np.linalg.norm(T_, axis=1)[:, None]
    tw = np.linspace(0, 7, 240)
    up = np.stack([.45 * np.sin(tw), .35 * np.cos(tw * 1.3), 1 + 0 * tw], 1)
    up /= np.linalg.norm(up, axis=1)[:, None]
    loft([P + up * .055, P + up * .02, P - up * .02, P - up * .055], M.satin('#a30f1c'), 'ribbon', False, False)
    # shoe boxes, open, tissue spilling
    bxm = [M.lacquer('#0f4a3a', .4), M.wrap('#efe6d4', '#c9a24e', 'thin'), M.lacquer('#8f0c16', .4)]
    for i, (x, y, r, m) in enumerate(((-1.12, .60, 12, 0), (-1.10, .62, -6, 1), (1.14, .56, -14, 2), (.52, .36, 10, 1), (-.42, .34, -12, 2))):
        z = .14 if i == 1 else 0
        b = group([box(.36, .24, .012, bxm[m], .002), box(.36, .006, .12, bxm[m], .001, loc=(0, -.117, 0)), box(.36, .006, .12, bxm[m], .001, loc=(0, .117, 0)), box(.006, .24, .12, bxm[m], .001, loc=(-.177, 0, 0)), box(.006, .24, .12, bxm[m], .001, loc=(.177, 0, 0))], 'shoebox')
        st.put(b, x, y, r, z)
        if i in (1, 2, 3, 4):
            for q in range(3):
                o = sheet(lambda U, V, q=q: ((U - .5) * .33, (V - .5) * .22, .10 + .035 * noise1(U * 7 + V * 5 + q * 3, q) + .05 * (np.abs(V - .5) * 2) ** 3), 24, 18, M.paper('#f6f0e4', .8, .3))
                st.put(o, x, y, r + q * 5, z)
            for s in (-1, 1):
                o = A.pump(M.lacquer(['#8f0c16', '#e8dcc8', '#0f3a2c', '#141014'][i - 1], .06))
                st.put(o, x + s * .055, y, r + 90 + 20 * s, z + .13)
                o.rotation_euler = (math.radians(-10), 0, math.radians(r + 80 + 24 * s))
    st.put(G.tree(1.0, .30, 3, 'gold', 30, 90, 'star', pot=M.lacquer('#efe6d4', .2)), 1.24, 1.66)
    for i in range(30):
        y = rs.uniform(.12, 1.4)
        r = rs.choice([.025, .035, .05])
        ball(r, [M.metal('gold', .06), M.lacquer('#8f0c16', .05), M.lacquer('#0f4a3a', .05), M.glitter('#d9b566')][i % 4], (rs.uniform(-1.42, 1.42), y, st.fz(y) + r), 36)
    ch = H.chandelier(.34, 8, drop=.02)
    ch.location = (-.62, 1.35, 1.88)
    key(.1, 1.1, .9, 130, .9, a=60, k=3150)
    key(-.1, 1.1, .9, 100, -.9, a=60, k=3150)
    key(0, 1.4, 1.5, 70, 0, .3, a=40, k=3150)
    for x in (-1.0, -.2, .5, 1.1):
        spot((x, .06, 2.55), (x, .5, .1), 38, kelvin(3100), 36, .8, .03)
    wash((-1.0, 0, 1.0), 44, 3300)
    back((-1, 1), 20, 3900)
    sides(14, 3200)
    fill(4, 3200)


@window('win_15', 'Christmas dinner laid by the fire', ['home', 'luxury'], ['Hearth & Holly', 'Meridew Home'], '#2f3d38')
def table_():
    street_glow(.7)
    world((.018, .014, .012), 1)
    pp = M.N('damaskwall')
    v = pp.wave(pp.coord('Object'), 5, 9, 'X', 2)
    pp.set(base=pp.mix(pp.rng(v, .45, .6, 0, 1), '#5a1118', '#6d1a20'), rough=.6)
    st = B.Stage(M.parquet('dark', 1, .35), pp.m, ceil=M.plain('#2a0f10', .9))
    wh = M.paint('#e9e0cd', .4, .2)
    base = st.fz(2.3)
    box(2.9, .03, .72, wh, .004, loc=(0, 2.34, base))
    box(2.9, .05, .05, wh, .012, 3, loc=(0, 2.33, base + .70))
    f = R.fireplace(1.40, 1.10, M.marble('white', 1.2, .25))
    f.location = (0, 2.33, base)
    m = B.mirror(1.05, .86, M.metal('gold', .2))
    m.location = (0, 2.31, base + 1.60)
    backdrop()
    G.garland([(-.80, 2.08, base + .95), (-.70, 2.08, base + 1.13), (0, 2.08, base + 1.15), (.70, 2.08, base + 1.13), (.80, 2.08, base + .92)], 1.15, 4, True, 'red', .16)
    for i, x in enumerate((-.42, -.14, .16, .44)):
        s = R.stocking(.36, M.knit(['#8f1019', '#e9dfcc', '#1d4030', '#8f1019'][i], 1.0), seed=i)
        s.location = (x, 2.03, base + .66)
        s.rotation_euler = (0, math.radians([-4, 3, -2, 5][i]), 0)
    for i, x in enumerate((-.58, -.46, .46, .58)):
        c = X.candlestick(.16 + .05 * (i % 2), M.metal('brass'), .18)
        c.location = (x, 2.12, base + 1.13)
    cl = H.mantel_clock(.24)
    cl.location = (0, 2.12, base + 1.13)
    # trees either side of the breast
    st.put(G.tree(1.78, .52, 8, 'red', 60, 150, 'star', pot=M.wicker()), 1.14, 1.88)
    for i, (x, y, w, d, h, c, r) in enumerate(((.86, 1.60, .28, .24, .20, '#8f1019', 10), (1.20, 1.52, .30, .26, .16, '#1d4030', -8), (1.20, 1.52, .22, .20, .12, '#efe4cf', 12), (.62, 1.66, .20, .18, .24, '#1d4030', -16))):
        st.put(X.gift(w, d, h, M.wrap(c, '#d9b566', ['dots', 'thin', 'damask', 'stripes'][i]), [GOLDSAT(), REDSAT()][i % 2], seed=i), x, y, r, .162 if i == 2 else 0)
    ch = H.wingback(M.wool('#2f4a3c', '#203428', 'tweed'), scale=.98)
    st.put(ch, -1.10, 1.78, 26)
    # table across the front
    ty, tw, td, th = .92, 2.36, .78, .74
    zt = st.fz(ty) + th
    cloth = M.linen('#efe8da')
    t = H.table(tw, td, th, M.wood('mahogany', 1.4), 'turned', cloth, .30)
    st.put(t, 0, ty)
    rn = sheet(lambda U, V: ((U - .5) * (tw + .02), (V - .5) * .28 + .004 * np.sin(U * 40), zt + .0085 + .0015 * noise1(U * 60, 1)), 90, 8, M.velvet('#7a0f18'), thick=.002)
    rn.location = (0, ty, 0)
    br = M.metal('brass', .16)
    for i, x in enumerate((-.88, -.30, .30, .88)):
        for y, sgn in ((ty - .24, -1), (ty + .26, 1)):
            p1 = H.plate(.145, M.ceramic('#1d4030'), M.metal('gold'))
            p1.location = (x, y, zt + .008)
            p2 = H.plate(.115, M.ceramic('#f2ece0'), M.metal('gold'))
            p2.location = (x, y, zt + .020)
            nk = box(.075, .15, .010, M.linen('#8f1019'), .004)
            nk.location = (x, y, zt + .036)
            hol = G.holly(.07, i + (y > ty) * 7)
            hol.location = (x, y - .02, zt + .050)
            hol.rotation_euler = (-1.2, 0, 0)
            for q, dx in enumerate((.165, .185, -.170)):
                tube([(x + dx, y - .09, zt + .011), (x + dx, y + .06, zt + .013), (x + dx, y + .10, zt + .012)], .004, M.metal('silver', .1), radii=[.7, .6, 1.8], seg=6)
            for q, (dx, k) in enumerate(((.20, 1.0), (.27, .82))):
                g = H.wineglass(.20 * k, .036 * k, M.glass('#4a0610', 0, 1.35) if q == 0 else None)
                g.location = (x + dx, y + .10 * sgn * -1 + .02, zt + .006)
            cr = X.cracker(.27, .021, [M.wrap('#8f1019', '#d9b566', 'dots'), M.wrap('#efe4cf', '#8f1019', 'stripes', metal2=False)][(i + (y > ty)) % 2])
            cr.location = (x, y - sgn * -.155 if sgn < 0 else y - .16, zt + .030)
            cr.rotation_euler = (0, 0, .15 * (-1) ** i)
    G.garland([(x, ty, zt + .035) for x in np.linspace(-1.12, 1.12, 9)], .8, 11, True, 'red', .12)
    for x, a, h in ((-.60, 4, .44), (.60, 4, .44)):
        c = X.candelabra(h, 4, M.metal('silver', .08), .20)
        c.location = (x, ty, zt + .006)
    pu = D.cake('christmas', .13, .11)
    s = D.cake_stand(.17, .11, M.metal('silver', .1))
    s.location = (0, ty, zt + .006)
    pu.location = (0, ty, zt + .12)
    for x in (-.86, 0, .86):
        c = H.bentwood(M.wood('mahogany', 1.6))
        st.put(c, x, .34, 180 + 6 * x)
    cd = H.chandelier(.46, 10, drop=.1)
    cd.location = (0, 1.05, 1.86)
    X.hang(cd, 2.6)
    for x in (-.85, 0, .85):
        spot((x, .10, 2.55), (x, ty, zt), 150, kelvin(3000), 36, .8, .03)
    key(-1.1, 1.7, .7, 130, -.8, a=36, k=2900)
    key(1.14, 1.7, 1.0, 100, .8, a=36, k=2900)
    wash((-1.2, 1.2), 60, 2800, 1.4)
    spot((0, 1.2, 2.5), (0, 2.3, 1.5), 60, kelvin(2800), 60, .9, .03)
    for x in (-.86, 0, .86):
        spot((x, -.6, 1.6), (x, .4, .5), 26, kelvin(2900), 50, .9, .2)
    sides(12, 2800)
    fill(6, 2900)


@window('win_16', 'The great golden bauble', ['luxury', 'department'], ['Trevanion', 'Winterbourne'], '#16161a')
def bauble():
    world((.004, .004, .006), 1)
    street_glow(3.2)
    st = B.Stage(M.lacquer('#050506', .04), M.velvet('#15110c'), ceil=M.plain('#040404', .9))
    # light curtain of warm strings
    rs = scatter_rs(16)
    for i in range(44):
        x = -1.40 + 2.8 * i / 43
        G.lights_along([(x, 2.26, 2.5), (x, 2.26, .35)], .075, .0036, '#ffbe70', 30, True, .004, i, fill=.04)
    backdrop()
    gold = M.metal('gold', .13)
    n = M.N('engraved')
    s = n.node('SeparateXYZ')
    n.link(n.coord('Generated'), s.inputs[0])
    n.set(base=(.95, .62, .24), rough=n.rng(n.noise(n.coord('Object'), 3, 3), .3, .7, .09, .16), metal=1)
    R0 = .80
    c = np.array([0, 1.30, st.fz(1.3) + .20 + R0])
    ball(R0, gold, c, 128)
    # filigree bands: applied stars and beads
    gl = M.glitter('#f2d08a')
    for lat, k, kind in ((.0, 22, 'star'), (.30, 44, 'bead'), (-.30, 44, 'bead'), (.52, 18, 'drop'), (-.52, 18, 'drop')):
        for i in range(k):
            a = TAU * i / k
            d = np.array([math.cos(lat) * math.cos(a), math.cos(lat) * math.sin(a), math.sin(lat)])
            if d[1] > .35:
                continue
            p = c + d * (R0 + .004)
            q = Vector(d).to_track_quat('Z', 'X')
            if kind == 'bead':
                ball(.013, gl, p, 12)
            elif kind == 'star':
                pts = []
                for j in range(16):
                    r = (.080 if j % 4 == 0 else .046 if j % 2 == 0 else .018)
                    pts.append((r * math.cos(TAU * j / 16), r * math.sin(TAU * j / 16)))
                o = loft([[(x, y, 0) for x, y in pts], [(x * .1, y * .1, .014) for x, y in pts]], gl, 'st', angle=20)
                o.location = p
                o.rotation_mode = 'QUATERNION'
                o.rotation_quaternion = Vector(d).to_track_quat('Z', 'Y')
            else:
                o = ball(1, gl, p, 16, scale=(.018, .034, .008))
                o.rotation_mode = 'QUATERNION'
                o.rotation_quaternion = Vector(d).to_track_quat('Z', 'Y')
    for lat in (.20, -.20, .40, -.40):
        t = np.linspace(0, TAU, 140, endpoint=False)
        tube(np.stack([c[0] + (R0 + .003) * math.cos(lat) * np.cos(t), c[1] + (R0 + .003) * math.cos(lat) * np.sin(t), c[2] + (R0 + .003) * math.sin(lat) + 0 * t], 1), .007, gl, cyclic=True, seg=8)
    cap = lathe([(.13, 0), (.15, .012), (.15, .05), (.135, .06), (.135, .085), (.11, .10), (.04, .115), (0, .118)], M.metal('oldbrass', .2), 64, fn=lambda V, th, p: V * rad(1 + .03 * np.cos(24 * th)[None], p))
    cap.location = c + [0, 0, R0 - .010]
    t = np.linspace(0, TAU, 40, endpoint=False)
    tube(np.stack([c[0] + .06 * np.cos(t), c[1] + 0 * t, c[2] + R0 + .155 + .06 * np.sin(t)], 1), .010, M.metal('oldbrass', .2), cyclic=True)
    b = S.bow(.62, M.velvet('#8f0c16'), .95, 3, 2)
    b.location = c + [0, -.10, R0 + .13]
    X_ = [M.metal('gold', .05), M.metal('rose', .05), M.glitter('#e8c070'), M.metal('champagne', .08), M.metal('oldbrass', .25)]
    # nest of smaller baubles
    P = []
    tries = 0
    while len(P) < 74 and tries < 9000:
        tries += 1
        r = float(rs.choice([.045, .065, .09, .125, .16], p=[.3, .28, .22, .13, .07]))
        a = rs.uniform(0, TAU)
        q = rs.uniform(.30, 1.55)
        x, y = c[0] + q * math.cos(a), c[1] + q * .85 * math.sin(a)
        if not (-1.42 + r < x < 1.42 - r and .10 + r < y < 2.15):
            continue
        z = st.fz(y) + r
        if np.linalg.norm(np.array([x, y, z]) - c) < R0 + r + .004 or any((x - a_) ** 2 + (y - b_) ** 2 + (z - c_) ** 2 < (r + r_) ** 2 for a_, b_, c_, r_ in P):
            continue
        P.append((x, y, z, r))
    for i, (x, y, z, r) in enumerate(P):
        k = ['plain', 'plain', 'rib', 'band', 'plain'][i % 5]
        o = G.bauble(r, X_[rs.randint(5)], k, seed=i)
        o.location = (x, y, z)
        o.rotation_euler = (rs.uniform(-1.3, 1.3), rs.uniform(-1.3, 1.3), rs.uniform(0, 6))
    for i in range(34):
        r = float(rs.choice([.03, .045, .065, .09]))
        x = rs.uniform(-1.4, 1.4)
        z = rs.uniform(1.5, 2.42)
        y = rs.uniform(.4, 2.1)
        if abs(x) < .75 and z < 2.3 or abs(x) < .45:
            continue
        o = G.bauble(r, X_[rs.randint(5)], ['plain', 'rib', 'drop', 'onion'][i % 4], seed=i)
        o.location = (x, y, z)
        X.hang(o, 2.6, gold)
    key(0, 1.1, 1.2, 160, -.9, .2, a=50, k=3000)
    key(0, 1.1, 1.2, 70, .9, .2, a=50, k=3000)
    key(0, 1.1, 2.0, 60, .1, .3, a=30, k=3000)
    a = area((-1.0, -1.2, 2.5), (0, 1.3, 1.5), (1.5, 1.0), 60, kelvin(3400))
    for x in (-1.1, -.4, .4, 1.1):
        spot((x, .06, 2.5), (x, .6, .2), 26, kelvin(2900), 40, .8, .03)
    back((-1.2, 1.2), 30, 3200)
    sides(10, 2800)


@window('win_17', 'Paper-cut London by moonlight', ['stationery', 'department', 'luxury'], ['Inkling & Quire', 'Winterbourne'], '#1e2b45')
def paper_london():
    world((.02, .035, .07), 1)
    bg = M.N('duskpaper')
    s = bg.node('SeparateXYZ')
    bg.link(bg.coord('Object'), s.inputs[0])
    bg.set(base='#1a3a6a', rough=.9, emit=bg.ramp(bg.rng(s.outputs[2], .3, 2.5, 0, 1), [(0, '#e8b98a'), (.18, '#c98f8a'), (.42, '#5a6da0'), (.75, '#1c3a78'), (1, '#0c1c48')]), emits=.55)
    st = B.Stage(M.paper('#e9e4da', .9), M.paper('#2a4a80', .9), ceil=M.paper('#12244e', .9))
    mesh('sky', [(-1.6, 2.35, 0), (1.6, 2.35, 0), (1.6, 2.35, 2.6), (-1.6, 2.35, 2.6)], [(0, 1, 2, 3)], bg.m, None)
    backdrop()
    rs = scatter_rs(12)
    moon = lathe([(0, .012), (.24, .012), (.25, .006), (.25, 0)], M.emit('#ffeccb', 2.4), 96)
    moon.rotation_euler = (pi / 2, 0, 0)
    moon.location = (.80, 2.26, 2.02)
    for r in (.33, .43):
        q = lathe([(r - .006, 0), (r, .004), (r + .006, 0)], M.paper('#f4e9d0', .8), 96)
        q.rotation_euler = (pi / 2, 0, 0)
        q.location = (.80, 2.28, 2.02)
    far, mid, near, front = M.paper('#7f96c4', .9, .3), M.paper('#b9c7de', .9, .3), M.paper('#e4e6e6', .85, .3), M.paper('#f6f0e2', .85, .25)
    lay = [('mid', 2.9, .72, 2.06, .02, far, 3, 0), ('landmarks', 2.9, 1.50, 1.78, .02, mid, 1, 0), ('terrace', 2.95, .62, 1.50, .02, mid, 8, 0), ('bridge', 1.0, .92, 1.22, 0, near, 2, .62), ('terrace', 2.95, .66, .96, 0, near, 5, 0), ('terrace', 3.0, .58, .62, 0, front, 11, 0)]
    for i, (k, w, h, y, dz, m, sd, dx) in enumerate(lay):
        if i == 4:
            for x0, x1, sd2 in ((-1.48, -.05, 5), (1.30, 1.50, 6)):
                o = Z.paper_city(x1 - x0, h, sd2, m, .006, k)
                o.location = ((x0 + x1) / 2, y, st.fz(y) + dz)
        elif i == 5:
            for x0, x1, sd2 in ((-1.5, -.62, 11), (.72, 1.5, 12)):
                o = Z.paper_city(x1 - x0, h, sd2, m, .006, k)
                o.location = ((x0 + x1) / 2, y, st.fz(y) + dz)
        else:
            o = Z.paper_city(w, h, sd, m, .006, k)
            o.location = (dx, y, st.fz(y) + dz)
        # warm light living behind each layer
        for x in np.linspace(-1.2, 1.2, 5):
            point((x, y + .12, st.fz(y) + .20), 1.1, kelvin(2100), .04)
        if k in ('terrace', 'mid'):
            e = box(2.7 if i < 4 else .9, .004, h * .62, M.emit('#ffb765', .85), 0, loc=(0 if i < 4 else ((-1.06 if i == 5 else -.76)), y + .16, st.fz(y) + .02))
            if i >= 4:
                box(.8 if i == 5 else .2, .004, h * .62, M.emit('#ffb765', .85), 0, loc=(1.10 if i == 5 else 1.40, y + .16, st.fz(y) + .02))
    # paper bus on the bridge approach and a river of paper waves
    red = M.paper('#b3161c', .8)
    bus = group([box(.44, .15, .30, red, .012, 2, loc=(0, 0, .04))] + [box(.052, .004, .062, M.emit('#ffd08a', 1.8), 0, loc=(-.175 + j * .070, -.0765, z)) for z in (.09, .225) for j in range(6)] + [box(.445, .154, .010, front, .002, loc=(0, 0, .185))] +
                [place(cyl(.036, .012, M.paper('#1a1c22'), .002, 28), (x, -.074, .038), (90, 0, 0)) for x in (-.13, .13)], 'paperbus')
    st.put(bus, -.18, .70, 5)
    bus.scale = (1.15,) * 3
    for i in range(5):
        y = .22 + i * .085
        x = np.linspace(-1.5, 1.5, 200)
        z = .05 + .020 * i * .4 + .016 * np.sin(x * 22 + i * 1.7)
        s_ = shape([[(-1.5, 0)] + [(a, b) for a, b in zip(x, z)][::-1][::-1] + [(1.5, 0)]], .003, M.paper(['#d9e2ec', '#b7c9de', '#8fabc9', '#6d8db6', '#547aa8'][i], .9))
        s_.location = (0, y, st.fz(y) - .012)
    # paper trees
    for i, (x, y, h) in enumerate(((-1.30, .36, .52), (-1.02, .30, .38), (1.26, .34, .56), (.98, .28, .40), (.52, .52, .30), (-.62, .46, .32), (-1.42, .24, .30))):
        m = [M.paper('#2f6a55', .85), M.paper('#e9efe6', .85), M.paper('#1d4a44', .85)][i % 3]
        for a in (0, 60, 120):
            pts = []
            for j in range(5):
                f = j / 5
                pts += [(h * .30 * (1 - f), h * (.12 + .88 * f)), (h * .17 * (1 - f), h * (.12 + .88 * (f + .14)))]
            pts.append((0, h))
            o = shape([[(-.008, 0), (.008, 0), (.008, h * .12)] + pts + [(-p[0], p[1]) for p in pts[:-1][::-1]] + [(-.008, h * .12)]], .0025, m)
            o.location = (x, y, st.fz(y))
            o.rotation_euler = (0, 0, math.radians(a + 8))
    # stars, snow and a sleigh of birds
    for i in range(46):
        r = float(rs.choice([.018, .03, .05, .08], p=[.45, .3, .17, .08]))
        x, y, z = rs.uniform(-1.45, 1.45), rs.uniform(.35, 2.1), rs.uniform(1.3, 2.45)
        if (x - .8) ** 2 + (z - 2.02) ** 2 < .16:
            continue
        o = X.snowflake(r, front, i) if i % 3 else G.star(r * .9, M.paper('#f3dca8', .7), 5, .3)
        o.location = (x, y, z)
        X.hang(o, 2.6, r=.0006)
    for x in (-1.1, -.4, .4, 1.1):
        spot((x, .06, 2.55), (x, .8, .5), 80, kelvin(3900), 46, .9, .05)
        spot((x, 1.0, 2.5), (x, 1.75, .9), 60, kelvin(4800), 60, .9, .05)
    sides(26, 5200)
    fill(12, 4600)
