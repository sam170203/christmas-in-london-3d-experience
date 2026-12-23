"""Cafe and clothes-shop interiors, modern high-street windows."""
from .common import *
from .common import _spot
from .a_fashion import fig


def _w(o, loc=(0, 0, 0), rot=(0, 0, 0)):
    return group([o], 'w', loc, rot)


@window('win_24', 'Cafe counter: pastry case, espresso machine, pendants', ['cafe', 'food'], ['The Copper Kettle', 'Clementine Bakehouse'], '#1f3a33')
def cafe_a():
    world((.022, .020, .017), 1)
    st = B.Stage(M.parquet('oak', 1.1, .4), M.paint('#1f4a40', .45, .15), ceil=M.plain('#1a2a24', .9))
    base = st.fz(2.33)
    t_ = B.tiles(2.88, 1.9, M.ceramic('#dfe6da'), .15, .075, M.plain('#8a9288', .9))
    t_.location = (0, 2.34, base)
    ok = M.wood('oak', 1.3, axis='X')
    for z in (1.34, 1.72):
        box(1.35, .24, .035, ok, .004, loc=(-.72, 2.20, base + z))
        for x in (-1.3, -.72, -.14):
            tube(spline([(x, 2.32, base + z - .14), (x, 2.24, base + z - .11), (x, 2.10, base + z)], 12), .007, M.metal('brass'), seg=6)
    c = R.chalkboard(1.12, .84, ['flat white  3.4', 'mulled apple  3.8', 'gingerbread latte  4.2', 'hot chocolate & marshmallow  4', 'mince pie  2.6'], 'Christmas Specials', fnt='amatic-sc')
    c.location = (.76, 2.30, base + 1.22)
    backdrop()
    rs = scatter_rs(26)
    for z in (1.375, 1.755):
        x = -1.34
        while x < -.10:
            k = rs.randint(5)
            if k < 2:
                o, w = H.cup(saucer=False, coffee=False), .11
                o.scale = (1.2,) * 3
                if rs.rand() < .6:
                    q = H.cup(saucer=False, coffee=False)
                    q.scale = (1.2,) * 3
                    q.location = (x + w / 2, 2.19, base + z + .055)
            elif k == 2:
                o, w = D.jar(.05, .16, ['#3a1c0c', '#6a3a18', '#c9a06a'][rs.randint(3)], lid=M.wood('oak', 3)), .13
            elif k == 3:
                o, w = D.tin(.05, .16, M.lacquer(['#1f4a40', '#8a1a1a', '#c9902c'][rs.randint(3)], .2), M.metal('gold')), .13
            else:
                o, w = G.eucalyptus(.22, int(rs.randint(50))), .14
                p = G.pot_(M.plain('#b0603a', .85), .05, .09)
                p.location = (x + w / 2, 2.19, base + z)
                o.location.z = 0
            o.location = (x + w / 2, 2.19, base + z + (.07 if k == 4 else 0))
            x += w + rs.uniform(.01, .04)
    # counter
    by = 1.40
    zb = st.fz(by) + .98
    gp = M.paint('#173a33', .4, .2)
    box(2.8, .56, .96, gp, .004, loc=(0, by, st.fz(by)))
    for i in range(7):
        f = B.frame(.32, .66, gp, scale=.8)
        f.location = (-1.2 + i * .40, by - .285, st.fz(by) + .50)
    tube([(-1.38, by - .36, st.fz(by) + .15), (1.38, by - .36, st.fz(by) + .15)], .016, M.metal('brass', .15), seg=12)
    box(2.9, .66, .04, M.marble('white', 1.4, .15), .008, 3, loc=(0, by, zb - .02))
    zb += .02
    cream = ['#f0d9c8', '#e8b8b8', '#d9c4a0']
    def items(r_, s):
        k = r_.randint(6)
        return [lambda: D.croissant(s=.62), lambda: D.cupcake(cream[r_.randint(3)], '#a5101c'), lambda: D.macaron(['#d98a9a', '#b8c98a', '#e8c37a'][r_.randint(3)]), lambda: D.cake('tart', .040, .03), lambda: D.gingerbread_man(), lambda: D.cake('chocolate', .040, .042)][k]()
    pc = R.pastry_case(1.24, .52, .48, 2, items, seed=4)
    pc.location = (-.62, by - .02, zb)
    es = R.espresso(.78)
    es.location = (.62, by + .02, zb)
    for i, x in enumerate((1.14, 1.26)):
        g = group([lathe([(0, 0), (.05, 0), (.05, .16), (.035, .18), (.035, .20), (.075, .34), (.07, .345), (0, .345)], M.lacquer('#0b0b0c', .15), 32, angle=40), lathe([(.075, .345), (.08, .35), (.04, .40), (0, .41)], M.metal('brass'), 32)], 'grinder')
        g.location = (x, by + .12 - .1 * i, zb)
    for i in range(3):
        q = [D.cake_stand(.13, .10 + .05 * i, M.ceramic('#f4efe6'), True)][0]
        q.location = (-1.0 + .36 * i, by, zb + .575)
        k = D.cake(['victoria', 'chocolate', 'christmas'][i], .095, .075)
        k.location = (-1.0 + .36 * i, by, zb + .575 + .104 + .05 * i)
    for i in range(2):
        q = H.cup(rim=M.metal('gold'))
        q.location = (.16 + .14 * i, by - .18, zb)
        q.scale = (1.15,) * 3
    # tables in front
    mb = M.marble('white', 2, .15)
    bw = M.wood('mahogany', 1.4)
    for x, y in ((-.78, .62), (.86, .58)):
        st.put(H.round_table(.31, .72, mb, M.metal('iron')), x, y)
        z = st.fz(y) + .727
        for dx, dy in ((-.12, -.05), (.12, .04)):
            q = H.cup()
            q.location = (x + dx, y + dy, z)
            q.scale = (1.15,) * 3
        pl = H.plate(.085)
        pl.location = (x + .02, y - .16, z)
        cr = D.croissant(s=.8)
        cr.location = (x + .02, y - .16, z + .008)
        cd = X.candle(.07, .022, M.wax('#f3e6cc', .7), None, True, False, 3)
        cd.location = (x, y + .10, z)
        point((x, y + .08, z + .12), 1.8, kelvin(2000), .015)
    for x, y, r in ((-1.22, .60, 84), (-.36, .60, -80), (.42, .56, 80), (1.28, .60, -84)):
        st.put(H.bentwood(bw), x, y, r)
    for x in (-1.0, -.34, .34, 1.0):
        p = H.pendant('dome', M.metal('brass', .16), r=.15, drop=.45)
        p.location = (x, by - .25, 2.04)
    G.garland([(x, 2.18, 2.40 - .07 * abs(math.sin((x + 1.45) / 2.9 * pi * 4))) for x in np.linspace(-1.42, 1.42, 17)], .9, 4, True, 'red', .18)
    G.garland([(x, by - .33, zb - .05 - .11 * abs(math.sin((x + 1.4) / 2.8 * pi * 4))) for x in np.linspace(-1.4, 1.4, 25)], .75, 8, True, 'red', .2)
    for x in (-1.0, -.3, .4, 1.0):
        spot((x, .5, 2.5), (x, by, zb), 60, kelvin(2850), 56, .9, .04)
        spot((x, .15, 2.52), (x * .9, .6, .7), 36, kelvin(2800), 50, .9, .04)
    wash((-1.1, -.4, .4, 1.1), 40, 2900, 1.4)
    sides(14, 2800)
    fill(5, 2850)


@window('win_25', 'Cafe parlour: armchairs, books and a fire', ['cafe', 'book'], ['Milk & Marmalade', 'The Copper Kettle'], '#8a4a1e')
def cafe_b():
    world((.02, .016, .013), 1)
    wall = M.paint('#8a3f22', .6, .05)
    st = B.Stage(M.parquet('oak', .9, .35), wall, ceil=M.plain('#3a1c10', .9))
    wh = M.paint('#e9dcc4', .45, .15)
    base = st.fz(2.33)
    B.panelling(st, M.paint('#5e2a18', .5, .1), 5, .80, top=False)
    f = R.fireplace(1.12, 1.06, M.wood('mahogany', 1.3))
    f.location = (0, 2.33, base)
    backdrop()
    rs = scatter_rs(27)
    for i, (x, z, w, h) in enumerate(((-1.18, 1.92, .40, .30), (-.76, 1.90, .28, .38), (-1.02, 1.48, .34, .26), (0, 1.86, .54, .44), (.72, 1.94, .30, .36), (1.14, 1.88, .38, .48), (.80, 1.46, .32, .26))):
        im = M.N(f'pic{i}')
        v = im.noise(im.coord('Object'), 5 + i, 4, .6, 1)
        im.set(base=im.ramp(v, [(.3, ['#2c4a5a', '#5a3a20', '#33502f', '#1f3346'][i % 4]), (.5, ['#a9b8a0', '#c9a06a', '#c9b48a', '#d9a878'][i % 4]), (.7, '#efe2c4')]), rough=.6)
        q = B.picture(w, h, im.m, [M.metal('gold', .3), M.wood('dark', 2)][i % 2])
        q.location = (x, 2.31, z)
    st.put(H.wingback(M.velvet('#c98a2c')), -.96, 1.36, 28)
    st.put(H.wingback(M.velvet('#1f4a44')), .96, 1.36, -28)
    for x, m, r in ((-.94, M.wool('#efe2c8', '#8a1a1a', 'check'), 28), (.94, M.wool('#8a1620', '#1d3a2c', 'tartan'), -28)):
        c = S.cushion(.36, .36, .14, m, seed=2)
        c.location = (x, 1.24, st.fz(1.3) + .64)
        c.rotation_euler = (math.radians(-14), 0, math.radians(r))
    st.put(H.round_table(.34, .48, M.wood('walnut', 1.8), M.wood('walnut', 1.8)), .0, 1.02)
    z = st.fz(1.02) + .487
    t = H.teapot(1.25, M.ceramic('#efe6d4'), M.metal('gold'))
    t.location = (-.02, 1.08, z)
    for dx in (-.20, .19):
        c = H.cup(rim=M.metal('gold'))
        c.location = (dx, .96, z)
        c.scale = (1.3,) * 3
    pl = H.plate(.12)
    pl.location = (.02, .84, z)
    for i in range(5):
        o = D.gingerbread_man()
        o.location = (.02 + .05 * (i % 3 - 1), .84 + .04 * (i // 3), z + .015 + .012 * i)
        o.rotation_euler = (math.radians(-88), 0, i * 1.3)
    # shelves of books each side
    for s in (-1, 1):
        sh, zs = B.shelf_unit(.62, 1.02, M.wood('walnut', 1.3), 3, .26, M.wood('dark', 1))
        sh.location = (s * 1.10, 2.16, base)
        for r, zz in enumerate(zs[:3]):
            o = H.book_row(.52, r + 4 * (s > 0), .27)
            o.location = (s * 1.10, 2.16, base + zz)
        for i in range(3):
            o = [X.candlestick(.14, None, .14), H.lantern(.26), G.poinsettia(.15, '#b3101c', 3)][(i + (s > 0)) % 3]
            o.location = (s * 1.10 + (i - 1) * .20, 2.16, base + 1.05 + (.12 if (i + (s > 0)) % 3 == 2 else 0))
    G.garland([(-.66, 2.10, base + .92), (-.52, 2.08, base + 1.09), (0, 2.08, base + 1.11), (.52, 2.08, base + 1.09), (.66, 2.10, base + .92)], 1.1, 6, True, 'red', .16)
    for i, x in enumerate((-.36, -.12, .14, .38)):
        s_ = R.stocking(.30, M.knit(['#8f1019', '#e9dfcc', '#c98a2c', '#1f4a44'][i], 1.0), seed=i)
        s_.location = (x, 2.04, base + .70)
    for x in (-.40, -.28, .28, .40):
        c = X.candlestick(.12 + .06 * (abs(x) > .3), M.metal('brass'), .16)
        c.location = (x, 2.16, base + 1.085)
    st.put(G.tree(1.95, .50, 12, 'gold', 60, 160, 'star', pot=M.wicker()), -1.26, .78)
    # bentwood table for two by the window
    st.put(H.round_table(.30, .72, M.marble('white', 2), M.metal('iron')), .86, .52)
    z = st.fz(.52) + .727
    for dx in (-.10, .11):
        c = H.cup()
        c.location = (.86 + dx, .50, z)
        c.scale = (1.2,) * 3
    s_ = D.cake_stand(.13, .10)
    s_.location = (.88, .62, z)
    k = D.cake('victoria', .095, .08)
    k.location = (.88, .62, z + .104)
    for x, r in ((.44, 80), (1.30, -82)):
        st.put(H.bentwood(M.wood('oak', 1.4), M.wicker('#b98a4a')), x, .54, r)
    st.put(D.basket(.40, .30, .24, lid=False), -.46, .54, 10)
    for i in range(7):
        o = cyl(.036, .34, M.wood('dark', 3, .9, 0), .003, 20)
        o.location = (-.56 + .06 * (i % 4), .54 + .06 * (i // 4), st.fz(.54) + .06 + .04 * (i // 4))
        o.rotation_euler = (rs.normal(0, .2), rs.normal(0, .3), 0)
    st.put(H.book_stack(5, 3), .12, .38, 20)
    l = H.lamp(.50, 'gourd', M.ceramic('#1f4a44'), '#f0d8a8', 3.2, .17, 18)
    st.put(H.round_table(.17, .56, M.wood('walnut', 2), M.wood('walnut', 2)), 1.36, 1.02)
    st.put(l, 1.36, 1.02, 0, .565)
    ch = H.chandelier(.36, 6, drop=.1)
    ch.location = (0, 1.3, 1.98)
    for s in (-1, 1):
        key(s * .96, 1.3, .7, 80, s * .5, .2, a=40, k=2850)
        spot((s * .9, .06, 2.52), (s * .9, .55, .6), 46, kelvin(2900), 44, .9, .03)
    key(0, 1.0, .5, 50, .2, .1, a=36, k=2850)
    wash((-1.0, 0, 1.0), 34, 2800, 1.6)
    sides(14, 2700)
    fill(4, 2800)


def _garms(rs, cols, kinds, n):
    return [((M.wool if rs.rand() < .6 else M.satin)(cols[int(rs.randint(len(cols)))]), kinds[int(rs.randint(len(kinds)))], rs.uniform(.80, 1.02)) for _ in range(n)]


@window('win_26', 'Boutique interior: rails, tree and chandelier', ['clothing', 'luxury'], ['Isolde Wren', 'Marlow & Finch'], '#2a1a20')
def boutique():
    street_glow(1.3)
    world((.03, .028, .025), 1)
    wall = M.paint('#d9cfbd', .5, .1)
    st = B.Stage(M.parquet('oak', .9, .3), wall, ceil=M.plain('#b8ad9a', .9))
    B.panelling(st, wall, 3, .0, gilt=M.metal('gold', .3))
    base = st.fz(2.3)
    m = B.mirror(.84, 1.75, M.metal('gold', .2), 1)
    m.location = (0, 2.29, base + 1.02)
    backdrop()
    rs = scatter_rs(28)
    br = M.metal('brass', .15)
    r1 = A.rail(.98, 1.62, br, _garms(rs, ['#6a1018', '#2a3550', '#b08a5a', '#1c1c20', '#e6dcc8', '#4a5a40', '#7a3a4a'], ['coat', 'dress', 'jacket'], 15))
    st.put(r1, -.96, 1.86)
    r2 = A.rail(.98, 1.62, br, _garms(rs, ['#1d3a30', '#c9b48a', '#8a1a22', '#e9e2d4', '#33334a', '#a86a3a'], ['coat', 'dress', 'shirt'], 15), seed=3)
    st.put(r2, .96, 1.86)
    for x in (-.96, .96):
        for i in range(3):
            o = [A.hat('fedora', M.wool('#5a3a22')), A.handbag(mat=M.leather('#6a1018')), A.hat('wide', M.wool('#1c1c20'))][(i + (x > 0)) % 3]
            o.location = (x - .32 + .32 * i, 1.86, st.fz(1.86) + 1.66 + (.02 if (i + (x > 0)) % 3 != 1 else 0))
    skin = M.plain('#e4dbcf', .3, coat=.5)
    fig('female', 'hip', -.64, .98, 10, st, skin, 1.80, heel=0, dress=[
        lambda b: F.coat(b, M.wool('#22304c', '#141d30', 'herringbone'), hem=.40, flare=.10, belt=M.leather('#3a1d10', .3), lapel='notch', seed=4, button=M.metal('gold', .15), lining=M.satin('#7a1a24')),
        lambda b: F.top(b, M.knit('#e9dfcc', 1.4), hem=b.waist + .10, neck='roll', sleeves=False, ease=.003), lambda b: F.boots(b, M.leather('#1a100a', .25))])
    fig('female', 'stand', 1.10, 1.02, -14, st, skin, 1.80, heel=.07, dress=[
        lambda b: F.top(b, M.satin('#8a0f1c'), hem=b.waist - .02, neck='v' if False else 'crew', sleeves=True, ease=.012), lambda b: F.skirt(b, M.satin('#8a0f1c')), lambda b: F.pumps(b, M.lacquer('#0f0d10', .06))])
    # centre table of knitwear
    st.put(H.table(1.10, .56, .62, M.wood('walnut', 1.4), 'turned'), .22, .92)
    z = st.fz(.92) + .625
    cs = [['#e9dfcc', '#d9c7a4', '#b89a70'], ['#7a1a24', '#a84a4a', '#d9a49a'], ['#22304c', '#50688a', '#a9b8c8']]
    for i in range(3):
        o = S.stack([M.knit(c, 1.2, False) for c in cs[i]], .30, .26, .052, seed=i)
        o.location = (-.14 + .36 * i, .94, z)
    b_ = A.bust(M.velvet('#1c1c20'), .34)
    b_.location = (.22, .96, z + .16)
    n_ = A.necklace('pearls')
    n_.scale = (.34 / .30,) * 3
    n_.location = (.22, .96, z + .16)
    st.put(G.tree(1.95, .52, 14, 'gold', 60, 170, 'star', pot=M.metal('brass', .3)), 0, 1.90)
    for i, (x, y, w, d, h, r) in enumerate(((-.30, 1.55, .26, .22, .18, 10), (.30, 1.55, .24, .24, .24, -10), (-.02, .48, .30, .24, .14, 6), (-.02, .48, .20, .16, .10, -10), (-1.22, .48, .28, .26, .22, 14), (1.30, .50, .26, .22, .18, -14))):
        st.put(X.gift(w, d, h, M.wrap(['#efe4cf', '#6a1018', '#22304c'][i % 3], ['#6a1018', '#d9b566', '#d9b566'][i % 3], ['stripes', 'dots', 'thin'][i % 3], metal2=i % 3 > 0), [REDSAT(), GOLDSAT()][i % 2], seed=i), x, y, r, .142 if i == 3 else 0)
    ch = H.chandelier(.50, 10, drop=.04)
    ch.location = (0, 1.0, 1.98)
    for x in (-1.0, 1.0):
        w = G.wreath(.20, 1, 3, 'gold', REDSAT(), True)
        w.location = (x, 2.24, 2.12)
    key(-.64, .95, 1.1, 120, -.2, .15, a=42, k=3150)
    key(1.10, 1.0, 1.1, 110, .7, .15, a=42, k=3150)
    key(.22, .9, .7, 60, .2, .1, a=36, k=3150)
    for x in (-.96, .96):
        spot((x, .9, 2.5), (x, 1.86, 1.0), 70, kelvin(3150), 60, .9, .04)
    wash((-1.1, 0, 1.1), 26, 3200, 1.4)
    sides(16, 3200)
    fill(6, 3200)


@window('win_27', 'High street: party edit in LED light', ['highstreet', 'clothing'], ['Kestrel Row', 'juno & otto'], '#101215')
def high_a():
    world((.02, .02, .024), 1)
    wall = M.plaster('#a8a6a4', .9, .25)
    st = B.Stage(M.plaster('#6e6c6a', .45, .2), wall, ceil=M.plain('#1a1a1c', .9))
    # nested LED frames marching to the back
    led = M.emit('#fff0dc', 3.2)
    pk = M.emit('#ff5a78', 3.2)
    for i, y in enumerate((2.30, 1.70, 1.10)):
        w, h = 2.62 - .0 * i, 2.18 - .02 * i
        z0 = st.fz(y) + .02
        w = 2 * st.halfw(y) - .16 if callable(getattr(st, 'halfw', None)) else w
        m = pk if i == 1 else led
        for x in (-w / 2, w / 2):
            box(.022, .022, h, m, 0, loc=(x, y, z0))
        box(w, .022, .022, m, 0, loc=(0, y, z0 + h - .02))
    backdrop()
    n = Z.neon('merry everything', 'pacifico', .34, '#ff8a5a', 11, .0075)
    n.location = (0, 2.20, 1.98)
    skin = M.plain('#1a1a1c', .3, coat=.4)
    seq = lambda c: M.glitter(c, .22)
    fig('female', 'walk', -.92, 1.20, 12, st, skin, 1.82, heel=.07, dress=[lambda b: F.top(b, seq('#c9354a'), hem=b.waist - .02, neck='crew', sleeves=True, ease=.010), lambda b: F.skirt(b, seq('#c9354a')), lambda b: F.pumps(b, M.metal('silver', .1))])
    fig('male', 'stand', -.10, 1.50, 0, st, skin, 1.90, heel=0, dress=[lambda b: F.trousers(b, M.wool('#16161a')), lambda b: F.top(b, M.knit('#e8e0d0', 1.0), hem=b.waist - .12, neck='roll', sleeves=True, ease=.022), lambda b: F.scarf_worn(b, M.wool('#e0632c')), lambda b: F.hat_worn(b, M.knit('#e0632c'), 'beanie'), lambda b: F.boots(b, M.leather('#111112'))])
    fig('female', 'hip', .82, 1.22, -12, st, skin, 1.82, heel=0, dress=[
        lambda b: F.coat(b, M.wool('#e7a7b4', '#d98a9c', 'boucle'), hem=.62, flare=.07, lapel='notch', seed=9, button=M.lacquer('#1a1a1c'), lining=M.satin('#1a1a1c')), lambda b: F.top(b, M.knit('#1a1a1c', 1.4), hem=b.waist + .1, neck='roll', sleeves=False, ease=.003), lambda b: F.boots(b, M.leather('#e9e4dc', .3))])
    rs = scatter_rs(29)
    for i, (x, y, z, r) in enumerate(((-1.22, .8, 2.08, .17), (-.55, .6, 2.26, .11), (.42, .8, 2.18, .15), (1.24, 1.0, 1.92, .20), (1.02, .5, 2.32, .09), (-.98, 1.6, 2.34, .10), (.10, 1.8, 1.70, .08), (-1.34, 1.5, 1.66, .10))):
        o = R.disco(r)
        o.location = (x, y, z)
        X.hang(o, 2.6, M.metal('black'))
    cb = ['#e0632c', '#e7a7b4', '#e8e0d0', '#c9354a', '#1f2f6a']
    for i, (x, y, w, h, z) in enumerate(((-.50, .72, .42, .42, 0), (-.46, .74, .28, .28, .42), (.36, .62, .36, .36, 0), (1.26, .72, .44, .30, 0), (1.26, .72, .30, .30, .30), (-1.30, .56, .34, .34, 0), (.36, .62, .20, .20, .36), (.02, .34, .22, .22, 0))):
        st.put(X.gift(w, w, h, M.lacquer(cb[i % 5], .35), M.satin(cb[(i + 2) % 5]), seed=i), x, y, rs.uniform(-20, 20), z)
    for i in range(34):
        r = float(rs.choice([.03, .045, .07]))
        y = rs.uniform(.12, .9)
        ball(r, [M.metal('silver', .05), M.lacquer('#c9354a', .05), M.lacquer('#e0632c', .05), M.lacquer('#e7a7b4', .05)][i % 4], (rs.uniform(-1.42, 1.42), y, st.fz(y) + r), 32)
    for x, p in ((-.92, 210), (-.10, 190), (.82, 210)):
        key(x, 1.25, 1.1, p, x + .4, .15, a=42, k=3900)
        key(x, 1.25, 1.1, p * .4, x - .6, .15, a=42, k=5200)
    for x in (-1, 0, 1):
        spot((x, .06, 2.55), (x, .6, .1), 30, kelvin(4000), 44, .8, .03)
    _spot((-1.2, 2.2, 2.4), (-.6, 1.0, 1.0), 60, (1, .25, .45), 60, .9, .05)
    _spot((1.2, 2.2, 2.4), (.6, 1.0, 1.0), 60, (1, .25, .45), 60, .9, .05)
    sides(14, 4000)
    fill(7, 4000)


@window('win_28', 'High street: puffer coats and a giant candy cane arch', ['highstreet', 'clothing', 'shoes'], ['Hawthorne Lane', 'Paddlefoot'], '#1c1b1a')
def high_b():
    world((.05, .055, .06), 1)
    st = B.Stage(M.lacquer('#e9ecee', .12), M.plain('#8fc3cf', .7), ceil=M.plain('#d9e6ea', .9))
    bg = M.N('sweep')
    s = bg.node('SeparateXYZ')
    bg.link(bg.coord('Object'), s.inputs[0])
    bg.set(base=bg.ramp(bg.rng(s.outputs[2], .2, 2.5, 0, 1), [(0, '#cfe6ea'), (1, '#4f9fb2')]), rough=.7)
    mesh('sweep', [(-1.5, 2.35, 0), (1.5, 2.35, 0), (1.5, 2.35, 2.6), (-1.5, 2.35, 2.6)], [(0, 1, 2, 3)], bg.m, None)
    backdrop()
    for i, (y, r, rr) in enumerate(((2.05, 1.22, .070), (1.75, .92, .060))):
        t = np.linspace(0, pi, 60)
        P = np.vstack([[(-r, y, z) for z in np.linspace(st.fz(y), 1.10, 20)], np.stack([-r * np.cos(t), 0 * t + y, 1.10 + r * .98 * np.sin(t)], 1), [(r, y, z) for z in np.linspace(1.10, st.fz(y), 20)]])
        P = spline(P[::4], 200)
        n = M.N(f'canearch{i}')
        q = n.node('SeparateXYZ')
        n.link(n.coord('UV'), q.inputs[0])
        k = n.rng(n.math('PINGPONG', n.math('ADD', n.math('MULTIPLY', q.outputs[1], 22), q.outputs[0]), .5), .22, .25, 0, 1)
        n.set(base=n.mix(k, '#f6f4ef', '#c41424' if i == 0 else '#e06a8a'), rough=.10, coat=.8)
        T_ = np.gradient(P, axis=0)
        T_ /= np.linalg.norm(T_, axis=1)[:, None]
        A_ = np.array([0, 1.0, 0])
        B_ = np.cross(T_, A_)
        a = np.linspace(0, TAU, 28)
        V = P[:, None] + rr * (np.cos(a)[None, :, None] * A_ + np.sin(a)[None, :, None] * B_[:, None])
        uv = np.stack([np.tile(a / TAU, 200), np.repeat(np.linspace(0, 1, 200), 28)], 1)
        mesh('arch', V.reshape(-1, 3), grid_faces(28, 200), n.m, 180, uv)
        G.lights_along(P + np.array([0, -rr * 1.05, 0]), .10, .012, '#fff0d8', 24, False, .0, i, fill=.02)
    skin = M.plain('#f2efe9', .35, coat=.4)
    fig('female', 'walk', -.50, 1.22, 14, st, skin, 1.80, heel=0, dress=[lambda b: F.trousers(b, M.wool('#f1ece2')), lambda b: F.coat(b, M.satin('#e8b62c', .5), hem=.74, flare=.05, lapel='funnel', seed=3, button=M.metal('silver'), lining=M.satin('#f1ece2')), lambda b: F.hat_worn(b, M.knit('#c41424'), 'beanie'), lambda b: F.boots(b, M.leather('#f1ece2', .3))])
    fig('child', 'stand', .06, .98, 0, st, skin, 1.22, heel=0, dress=[lambda b: F.trousers(b, M.wool('#22335a')), lambda b: F.top(b, M.knit('#c41424', 1.0), hem=b.waist - .10, neck='roll', sleeves=True, ease=.020), lambda b: F.hat_worn(b, M.knit('#f1ece2'), 'beanie'), lambda b: F.scarf_worn(b, M.wool('#f1ece2', '#22335a', 'stripe'))])
    fig('male', 'stand', .60, 1.26, -12, st, skin, 1.88, heel=0, dress=[lambda b: F.trousers(b, M.wool('#3a3f4a')), lambda b: F.coat(b, M.satin('#1f5a4a', .5), hem=.80, flare=.03, lapel='funnel', seed=6, button=M.metal('silver'), lining=M.satin('#e8b62c')), lambda b: F.scarf_worn(b, M.wool('#e8b62c')), lambda b: F.boots(b, M.leather('#6a3a1c'))])
    rs = scatter_rs(30)
    for i, (x, y, h) in enumerate(((-1.18, 1.35, 1.15), (1.18, 1.35, 1.0), (-1.32, .80, .60), (1.32, .82, .70))):
        # flocked cone trees
        ob = lathe([(0, 0), (h * .28, 0), (h * .27, .02), (.008, h), (0, h)], M.fur(['#f4f6f6', '#c41424', '#f4b8c4', '#1f5a4a'][i]), 48)
        S.fur_on(ob, 5200, .022, M.fur(['#f4f6f6', '#c41424', '#f4b8c4', '#1f5a4a'][i]), i, .0016, .3, .3).parent = ob
        st.put(group([ob], 'cone'), x, y)
        s_ = G.star(.07, M.metal('gold', .1))
        s_.location = (x, y, st.fz(y) + h + .05)
    cb = ['#c41424', '#e8b62c', '#f4b8c4', '#1f5a4a', '#f6f4ef']
    for i, (x, y, w, h, z) in enumerate(((-.96, .60, .34, .34, 0), (-.94, .62, .22, .22, .34), (.98, .58, .38, .28, 0), (.98, .58, .26, .26, .28), (-.46, .46, .26, .20, 0), (.50, .44, .28, .28, 0), (.02, .40, .20, .16, 0))):
        st.put(X.gift(w, w, h, M.wrap(cb[i % 5], cb[(i + 4) % 5], ['plain', 'dots', 'stripes'][i % 3], metal2=False), M.satin(cb[(i + 2) % 5]), seed=i), x, y, rs.uniform(-18, 18), z)
    for i in range(40):
        r = rs.uniform(.04, .11)
        x, y, z = rs.uniform(-1.4, 1.4), rs.uniform(.4, 2.1), rs.uniform(1.95, 2.45)
        o = X.snowflake(r, M.paper('#ffffff', .8, .2), i % 9) if i % 2 else G.bauble(r * .7, [M.lacquer('#c41424', .05), M.metal('silver', .05), M.lacquer('#f4b8c4', .05), M.lacquer('#e8b62c', .05)][i % 4])
        o.location = (x, y, z)
        X.hang(o, 2.6)
    for x, p in ((-.5, 120), (.6, 120), (.06, 70)):
        key(x, 1.2, 1.0, p, x + .4, .15, a=46, k=4300)
    wash((-1.0, 0, 1.0), 40, 4600, 1.2)
    for x in (-1, 0, 1):
        spot((x, .06, 2.55), (x, .6, .2), 34, kelvin(4300), 46, .8, .03)
    sides(16, 4600)
    fill(8, 4600)
