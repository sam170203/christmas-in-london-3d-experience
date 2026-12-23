"""Jeweller, hats, tea, cheese, patisserie, florist, watches, knitwear."""
from .common import *


@window('win_06', 'Jeweller: diamonds in midnight velvet', ['jewellery', 'luxury'], ['Larkspur & Sons', 'Orrin Vale'], '#0a1230', exposure=2.6)
def jeweller():
    world((.004, .006, .016), 1)
    vel = M.velvet('#0c1a4e')
    st = B.Stage(M.velvet('#0a1440'), vel, ceil=M.plain('#04060f', .9))
    # velvet swags as a sky, pin-prick stars, a crescent moon
    for i in range(9):
        x = -1.52 + i * .38
        d = B.drape(.46, 2.45, vel, 4, .060, 20 + i)
        d.location = (x, 2.26, .10)
    rs = scatter_rs(11)
    pts = [(rs.uniform(-1.5, 1.5), 2.12, 1.0 + 1.5 * rs.rand() ** .8) for _ in range(150)]
    pr = {r: G.bulb_mesh(r, '#dbe6ff', 7) for r in (.003, .0045, .007)}
    for p in pts:
        o = pr[[.003, .0045, .007][rs.choice(3, p=[.6, .3, .1])]].copy()
        link(o)
        o.hide_render = False
        o.location = p
    backdrop()
    a = np.linspace(math.radians(42), math.radians(318), 60)
    b_ = np.linspace(math.radians(303.6), math.radians(56.4), 50)
    out = [(.34 * math.cos(t), .34 * math.sin(t)) for t in a] + [(.10 + .275 * math.cos(t), .275 * math.sin(t)) for t in b_]
    moon = shape([[(-x, z) for x, z in out[::-1]]], .035, M.glitter('#dfe4ee'), .006)
    moon.location = (-.78, 1.75, 1.86)
    moon.rotation_euler = (0, math.radians(-20), .1)
    X.hang(moon, 2.6)
    blk = M.lacquer('#070a18', .06)
    sil = M.metal('silver', .10)
    gold = M.metal('gold', .10)
    # tall black glass plinths with busts
    for x, y, w, h, bh, r in ((0, 1.25, .46, .62, .78, 0), (-.70, 1.02, .40, .40, .62, 10), (.72, 1.08, .40, .48, .62, -10)):
        st.put(B.plinth(w, w, h, blk, cap=sil), x, y, r)
        b = A.bust(M.velvet('#101f58'), bh)
        st.put(b, x, y, r, h + .02)
        nk = A.necklace('riviere' if x == 0 else ('pendant' if x < 0 else 'pearls'))
        st.put(nk, x, y, r, h + .02)
        nk.scale = (bh / .30,) * 3
    # ring boxes, bracelets on low steps
    gpr = {True: A.gem_(.0075), False: A.gem_(.0075, M.glass('#3a66f0', 0, 1.77))}
    for o in gpr.values():
        hide(o)
    for i, (x, y, h) in enumerate(((-1.18, .72, .30), (1.18, .74, .34), (-.36, .62, .18), (.36, .62, .18), (-.84, .42, .12), (.84, .42, .12), (0, .40, .10))):
        st.put(B.plinth(.24, .24, h, blk, cap=sil), x, y, rs.uniform(-8, 8))
        z = h + .02
        if i % 3 == 0:
            for j, (dx, dy) in enumerate(((-.065, .03), (.065, .04), (0, -.05))):
                g = A.ring_(.0095, [sil, gold][j % 2], M.glass(['#ffffff', '#2a5ae0', '#ffffff'][j], 0, 2.0))
                g.scale = [q * 3.0 for q in g.scale]
                st.put(g, x + dx, y + dy, rs.uniform(-20, 20), z)
        elif i % 3 == 1:
            bx = group([box(.13, .11, .045, M.leather('#0e1c50', .3), .006), box(.115, .095, .004, M.velvet('#dfe3ee'), .002, loc=(0, 0, .044))], 'rbox')
            lid = group([box(.13, .11, .030, M.leather('#0e1c50', .3), .006), box(.115, .095, .004, M.satin('#e4e8f2'), .002, loc=(0, 0, .029))], 'lid')
            lid.rotation_euler = (math.radians(96), 0, 0)
            lid.location = (0, .085, .05)
            e = group([bx, lid], 'ringbox')
            st.put(e, x, y, rs.uniform(-12, 12), z)
            g = A.ring_()
            g.scale = [q * 3.2 for q in g.scale]
            st.put(g, x, y, 0, z + .046)
        else:
            t = np.linspace(0, TAU, 34, endpoint=False)
            for r_, zz in ((.052, .010), (.046, .024)):
                for q in t:
                    k = dup(gpr[zz < .02])
                    k.location = (x + r_ * math.cos(q), y + r_ * math.sin(q), st.fz(y) + z + zz)
                    k.rotation_mode = 'QUATERNION'
                    k.rotation_quaternion = Vector((math.cos(q), math.sin(q), .1)).to_track_quat('Z', 'Y')
    # chandelier rain of crystals
    gl = {r: A.gem_(r) for r in (.010, .016, .024)}
    for i in range(110):
        r = [.010, .016, .024][rs.choice(3, p=[.5, .35, .15])]
        y = rs.uniform(.5, 2.0)
        x = rs.uniform(-1.35, 1.35)
        z = 2.45 - rs.uniform(.05, 1.0) * (.35 + .65 * abs(x) / 1.35)
        o = dup(gl[r], (x, y, z))
        X.hang(o, 2.6, sil) if i % 2 else None
        if not i % 2:
            tube([(x, y, z), (x, y, 2.6)], .0006, sil, seg=4)
    for o in gl.values():
        remove(o)
    # frosted silver birch twigs low at the sides, mirrored baubles on the velvet
    for sgn in (-1, 1):
        for i in range(5):
            m_ = M.glitter('#c9d3e6')
            x0, y0 = sgn * (1.34 - .04 * i), 1.1 + .16 * i
            H_ = .9 + .5 * rs.rand()
            P = spline([(x0, y0, st.fz(y0)), (x0 - sgn * .04, y0, .3 * H_), (x0 - sgn * .02 * i, y0 - .05, .7 * H_), (x0 - sgn * (.05 + .06 * i), y0 - .06, H_)], 40)
            tube(P, .006, m_, radii=[1.4, 1, .3], seg=6)
            for j in range(9):
                p = P[8 + j * 3]
                d = np.array([rs.normal(0, .12), rs.normal(-.03, .06), .10 + .10 * rs.rand()])
                tube(spline([p, p + d * .5 + [0, 0, .01], p + d], 8), .0028, m_, radii=[1, .3], seg=5)
    for i in range(24):
        y = rs.uniform(.12, 1.5)
        r = rs.choice([.022, .032, .05, .07])
        x = rs.uniform(-1.42, 1.42)
        b = ball(r, [M.metal('silver', .04), M.lacquer('#14307a', .04), M.glitter('#aab8d8')][i % 3], (x, y, st.fz(y) + r), 40)
    for x, y, tz, p in ((0, 1.25, 1.15, 90), (-.70, 1.05, .9, 70), (.72, 1.1, .95, 70)):
        key(x, y, tz + .15, p * 1.3, x + .35, a=26, k=4300, blend=.5)
        key(x, y, tz + .15, p * .9, x - .5, a=26, k=4000, blend=.5)
    for x in (-1.18, -.86, -.36, 0, .36, .86, 1.18):
        spot((x * .9, .08, 2.55), (x, .55, .3), 26, kelvin(4300), 20, .6, .02)
    back((-1.2, 0, 1.2), 22, 6500)
    wash((-1.0, 0, 1.0), 26, 5200, 1.0)
    sides(14, 5200)
    spot((.2, .6, 2.5), (-.72, 1.75, 1.92), 30, kelvin(4000), 40, .9, .03)
    fill(2, 4500)


@window('win_07', 'Hatter and glover: a tree of hats', ['hats', 'clothing', 'luxury'], ['Thistlewood Hatters', 'Briar & Glove'], '#3b1418')
def hats():
    world((.03, .022, .018), 1)
    wall = M.paper('#a8894e', .7)
    wd = M.wood('oak', 1.2, axis='Z')
    st = B.Stage(M.parquet('oak', 1.2, .4), M.paint('#8f6d2c', .6, .1), ceil=M.plain('#2a1f10', .9))
    B.panelling(st, M.paint('#7c5a22', .5, .15), 5, .72)
    mir = B.mirror(.62, .92, M.metal('gold', .2))
    mir.location = (.98, 2.30, 1.35)
    for i, (x, z, w, h) in enumerate(((-1.12, 1.98, .34, .42), (-.68, 2.10, .28, .34), (-1.10, 1.42, .30, .36))):
        q = B.picture(w, h, M.plain(['#d9cba8', '#c9b48e', '#e2d6b8'][i], .8), M.metal('oldbrass', .3))
        im = X.snowflake(.10, M.plain('#5a4320', .8), i) if i % 2 else A.hat('top', M.plain('#241a10', .8))
        im.scale = (1, .05, 1)
        im.location = (x, 2.295, z - (.0 if i % 2 else .05))
        q.location = (x, 2.32, z)
    backdrop()
    felt = {k: M.wool(c) for k, c in dict(red='#8a1418', navy='#1b2746', green='#26452f', camel='#b07a42', grey='#77746e', black='#141314', cream='#e4d9c4', plum='#4a1830', rust='#a3461c').items()}
    # sculptural tree of turned brass and wood with hats as leaves
    br = M.metal('brass', .18)
    base = st.fz(1.35)
    st.put(B.drum(.34, .16, M.lacquer('#3b1418', .15), br), 0, 1.35)
    tube([(0, 1.35, base + .16), (0, 1.35, 2.36)], .020, br, radii=[1.3, .7], seg=16)
    rs = scatter_rs(4)
    lay = [(-.62, .74, 'wide', 'red', 1.18), (.60, .70, 'fedora', 'camel', 1.2), (-.12, .92, 'cloche', 'green', 1.2), (-.60, 1.22, 'fedora', 'navy', 1.15), (.64, 1.18, 'wide', 'plum', 1.05), (.04, 1.42, 'top', 'black', 1.1),
           (-.44, 1.68, 'cloche', 'rust', 1.1), (.48, 1.64, 'beret', 'red', 1.2), (-.06, 1.98, 'fedora', 'grey', 1.0), (.0, 2.36, 'beret', 'cream', .95)]
    for i, (x, z, k, c, s) in enumerate(lay):
        y = 1.35 - .30 + .14 * math.sin(i * 2.1)
        z0 = max(z - .22, base + .30)
        tube(spline([(0, 1.35, z0), (x * .5, 1.35 - .15, z0 + .02), (x * .92, y, z - .12), (x, y, z - .015)], 26), .0085, br, seg=8)
        ball(.034, wd, (x, y, z + .02), 20)
        h = A.hat(k, M.satin('#121113') if k == 'top' else felt[c], M.satin(['#1a1512', '#c9a45a', '#5a1016'][i % 3]))
        h.scale = [q * s for q in h.scale]
        h.location = (x, y, z)
        h.rotation_euler = (math.radians(rs.uniform(12, 24)), math.radians(rs.uniform(-10, 10)), rs.uniform(-.5, .5))
    # glove hands reaching out of boxes
    gl = [('#7a1218', M.fur('#e6dccb')), ('#3a2414', None), ('#1f3527', M.fur('#c9b79a')), ('#c08a4a', None), ('#15131a', M.fur('#d9d2c4'))]
    for i, (x, y, z0) in enumerate(((-1.12, .92, .56), (-.86, .72, .34), (.86, .74, .36), (1.12, .95, .60), (1.02, .48, .16))):
        st.put(B.drum(.12, z0, M.lacquer(['#3b1418', '#c9a86a', '#22402f'][i % 3], .2), br), x, y)
        g = A.glove(M.leather(gl[i][0], .4), trim=gl[i][1])
        g.scale = [q * 1.22 for q in g.scale]
        st.put(g, x, y, rs.uniform(-22, 22), z0 + .01)
    # hat boxes
    stripes = [M.wrap('#efe4cf', '#3b1418', 'stripes', metal2=False), M.wrap('#3b1418', '#d9b566', 'thin'), M.wrap('#22402f', '#d9b566', 'dots'), M.wrap('#d9c49a', '#7a5520', 'damask')]
    def hbox(r, h, m, rib):
        o = [lathe([(0, 0), (r, 0), (r, h * .72), (0, h * .72)], m, 72, angle=30), lathe([(0, h), (r * 1.035, h), (r * 1.035, h * .70), (r, h * .70)], M.lacquer('#3b1418', .3) if m is not stripes[1] else stripes[0], 72, angle=30)]
        t = np.linspace(0, TAU, 60, endpoint=False)
        o.append(tube(np.stack([r * 1.038 * np.cos(t), r * 1.038 * np.sin(t), 0 * t + h * .71], 1), .003, br, cyclic=True, seg=4))
        o.append(box(.030, r * 2.09, .003, rib, .001, loc=(0, 0, h)))
        o.append(box(.032, .003, h, rib, .001, loc=(0, -r * 1.045, 0)))
        b = S.bow(.12, rib)
        b.location = (0, -.01, h + .012)
        o.append(b)
        return group(o, 'hatbox')
    bur = M.satin('#7d0f1a')
    gd = M.satin('#c39a4e', .25)
    st.put(hbox(.24, .24, stripes[0], bur), -.52, .60, 8)
    st.put(hbox(.19, .18, stripes[1], gd), -.52, .60, -20, .25)
    st.put(hbox(.22, .22, stripes[2], gd), .42, .58, -14)
    st.put(hbox(.16, .15, stripes[3], bur), .02, .36, 14)
    st.put(hbox(.26, .26, stripes[3], bur), -1.22, .40, 12)
    st.put(hbox(.17, .16, stripes[2], gd), 1.32, .36, 0)
    um = A.umbrella(mat=M.satin('#5a1016'))
    st.put(um, 1.34, 1.25, 20)
    f = A.hat('fedora', felt['green'], M.satin('#c39a4e'))
    st.put(f, .42, .56, 14, .236)
    f.scale = [q * 1.15 for q in f.scale]
    G.garland([(x, 2.26, 2.34 - .22 * abs(math.sin((x + 1.42) / 2.84 * pi * 2))) for x in np.linspace(-1.42, 1.42, 11)], .85, 3, True, 'gold', .2)
    key(0, 1.1, 1.5, 150, .75, a=50, k=3000)
    key(0, 1.1, 1.5, 70, -.85, a=50, k=3000)
    key(0, .9, .9, 60, 0, a=50)
    for x in (-1.12, -.5, .4, 1.1):
        spot((x * .95, .06, 2.55), (x, .62, .3), 44, kelvin(2950), 34, .8, .03)
    wash((-1.2, -.6, 0, .6, 1.2), 46, 2900)
    sides(16, 2900)
    fill(4, 3000)


@window('win_08', 'Tea merchant: tins, china and rising steam', ['food', 'tea', 'luxury'], ['Quillfeather Tea Co.', 'Singleton & Brae'], '#123a34')
def tea():
    world((.02, .022, .02), 1)
    wall = M.paint('#0e3f3a', .4, .2)
    st = B.Stage(M.marble('white', 1.2, .25), wall, ceil=M.plain('#071c1a', .9))
    wdk = M.wood('mahogany', 1.2, axis='X')
    base = st.fz(2.0) + .02
    sh, zs = B.shelf_unit(2.84, 2.06, wdk, 5, .30, M.lacquer('#0a2f2b', .3), led=True, bays=3, strength=2.6)
    sh.location = (0, 2.03, base)
    backdrop()
    rs = scatter_rs(13)
    cols = ['#123a34', '#8a1a1a', '#1c2f5a', '#c9902c', '#5a2a4a', '#2f5a3a', '#e4d9c0']
    tins = {}
    for i, c in enumerate(cols):
        for sq in (0, 1):
            tins[i, sq] = D.tin(.062, .19, M.lacquer(c, .15), M.metal('gold', .2), sq=bool(sq))
            hide(tins[i, sq])
            for ch in tins[i, sq].children_recursive:
                ch.hide_render = True
    def tin(i, sq):
        e = tins[i, sq]
        n = group([], 'tin')
        for ch in e.children:
            q = ch.copy()
            link(q)
            q.hide_render = False
            q.parent = n
        return n
    for r, z in enumerate(zs[:5]):
        for b in range(3):
            xc = -1.42 + 2.84 * (b + .5) / 3
            if (r + b) % 4 == 3:
                for j, k in enumerate((-.24, .02, .27)):
                    o = H.teapot() if j == 1 else H.cup()
                    o.location = (xc + k, 2.12, base + z)
                    o.scale = [q * (1.15 if j == 1 else 1.4) for q in o.scale]
                continue
            i, sq = int(rs.randint(7)), int(rs.randint(2))
            for j in range(5):
                if rs.rand() < .25:
                    i = int(rs.randint(7))
                o = tin(i, sq)
                o.location = (xc - .34 + j * .17, 2.14, base + z)
                o.rotation_euler = (0, 0, rs.uniform(-.12, .12))
                if rs.rand() < .28 and r < 4:
                    o.scale = (1, 1, .62)
                    q = tin(int(rs.randint(7)), 1 - sq)
                    q.location = (xc - .34 + j * .17, 2.14, base + z + .12)
                    q.scale = (.9, .9, .60)
    # counter with silver samovar, china tower, cakes
    top = M.marble('white', 1.4, .2)
    st.put(B.plinth(1.9, .52, .60, M.paint('#0c332f', .35, .3), cap=top), 0, 1.25)
    zc = st.fz(1.25) + .60 + .02
    sil = M.metal('silver', .10)
    sam = group([lathe([(0, 0), (.12, 0), (.125, .015), (.07, .05), (.055, .10), (.10, .16), (.155, .26), (.165, .38), (.135, .50), (.09, .56), (.095, .575), (.10, .60), (.05, .63), (.04, .66), (.055, .68), (.02, .70), (0, .72)], sil, 64, smooth_pts=70, angle=60),
                 tube([(0, -.15, .24), (0, -.21, .24), (0, -.22, .20)], .011, sil), tube([(-.016, -.19, .275), (.016, -.19, .275)], .004, wdk)] +
                [tube(spline([(s * .155, 0, .32), (s * .215, 0, .36), (s * .21, 0, .46), (s * .145, 0, .47)], 20), .008, sil) for s in (-1, 1)], 'samovar')
    sam.location = (0, 1.25, zc)
    sam.scale = (1.15,) * 3
    for sgn in (-1, 1):
        t = D.tiered(3, .17, .15, items=lambda r_, l: D.cupcake(['#f0d9c8', '#e8b8b8', '#d9e0c0'][l], '#a5101c') if l != 1 else D.macaron(['#d98a9a', '#b8c98a', '#e0b060'][int(r_.randint(3))]), seed=4 + sgn)
        t.location = (sgn * .60, 1.20, zc)
        o = H.teapot(1.0, M.ceramic('#1c2f5a' if sgn < 0 else '#8a1a1a'), M.metal('gold'))
        o.location = (sgn * .30, 1.14, zc)
        o.scale = [q * 1.1 for q in o.scale]
        o.rotation_euler = (0, 0, 0 if sgn > 0 else pi)
        c = H.cup()
        c.location = (sgn * .86, 1.10, zc)
        c.scale = [q * 1.2 for q in c.scale]
    for i in range(4):
        fr = B.frame(.40, .40, M.metal('gold', .25))
        fr.location = (-.69 + .46 * i, 1.25 - .264, st.fz(1.25) + .30)
    for x in (-1.0, -.33, .33, 1.0):
        spot((x, .55, 2.5), (x, 2.1, 1.3), 66, kelvin(3000), 62, .9, .04)
    # foreground: tea chest pyramid, loose tea in brass scoops, tins, baubles
    chest = M.wood('pine', 1.6, .7, 0, axis='X')
    def tchest(w, h, s):
        o = [box(w, w * .8, h, chest, .004)]
        for x in (-w / 2, w / 2):
            for y in (-w * .4, w * .4):
                o.append(box(.022, .022, h + .006, M.metal('oldbrass', .4), .002, loc=(x, y, -.003)))
        for z in (0, h - .012):
            o.append(box(w + .01, w * .8 + .01, .014, M.metal('oldbrass', .4), .002, loc=(0, 0, z)))
        t = text(s, 'rye', w * .17, M.plain('#2a1a10', .9), .0004)
        t.location = (0, -w * .4 - .001, h * .55)
        t2 = text('LONDON', 'rye', w * .11, M.plain('#2a1a10', .9), .0004)
        t2.location = (0, -w * .4 - .001, h * .30)
        return group(o + [t, t2], 'chest')
    st.put(tchest(.40, .32, 'ASSAM'), -1.08, .82, 10)
    st.put(tchest(.30, .24, 'CEYLON'), -1.10, .84, -12, .335)
    st.put(tchest(.38, .28, 'DARJEELING'), 1.08, .84, -8)
    o = D.basket(.40, .28, .16, lid=False, handle=True)
    st.put(o, 1.08, .84, -6, .295)
    for i in range(6):
        q = tin(int(rs.randint(7)), i % 2)
        st.put(q, .96 + .075 * (i % 4), .80 + .07 * (i // 4), rs.uniform(-20, 20), .32)
    bowls = M.ceramic('#efe9dc')
    for i, (x, y, c) in enumerate(((-.56, .52, '#2a1a10'), (-.24, .40, '#4a5a2a'), (.10, .46, '#5a2412'), (.44, .40, '#8a6a2a'), (.74, .50, '#3a2016'))):
        st.put(lathe([(.03, 0), (.045, .004), (.085, .045), (.105, .075), (.101, .077), (.08, .045), (0, .012)], bowls, 48, smooth_pts=30), x, y)
        n = 260
        lf = box(.011, .0022, .0014, M.plain(c, .8), 0)
        for j in range(n):
            q = .088 * math.sqrt(rs.rand())
            a = rs.uniform(0, TAU)
            dup(lf, (x + q * math.cos(a), y + q * math.sin(a), st.fz(y) + .055 + .034 * (1 - (q / .09) ** 2) + rs.uniform(0, .004))).rotation_euler = (rs.normal(0, .4), rs.normal(0, .4), rs.uniform(0, 6))
        remove(lf)
    st.put(X.gift(.24, .20, .16, M.wrap('#8a1a1a', '#e2c27a', 'thin'), GOLDSAT(), seed=3), -1.32, .34, 14)
    st.put(X.gift(.22, .22, .20, M.wrap('#123a34', '#e2c27a', 'dots'), REDSAT(), seed=5), 1.30, .36, -16)
    # hanging cups and pendants
    for i, (x, z, y) in enumerate(((-1.05, 1.98, 1.0), (-.70, 2.18, .8), (-.36, 2.02, 1.1), (.36, 2.10, .9), (.70, 1.96, 1.1), (1.05, 2.16, .85), (0, 2.24, .7))):
        c = H.teapot() if i % 3 == 1 else H.cup()
        c.scale = [q * 1.25 for q in c.scale]
        c.location = (x, y, z)
        c.rotation_euler = (math.radians(24), math.radians(rs.uniform(-20, 20)), rs.uniform(-1, 1))
        X.hang(c, 2.6)
    G.garland([(x, 2.26, 2.40 - .10 * abs(math.sin((x + 1.42) / 2.84 * pi * 3))) for x in np.linspace(-1.42, 1.42, 13)], .7, 6, True, 'red', .16)
    key(0, 1.2, 1.1, 110, .5, a=40)
    for s in (-1, 1):
        key(s * .6, 1.2, 1.0, 80, s * .95, a=34)
        key(s * 1.08, .85, .5, 80, s * .8, a=36)
    for x in (-.6, 0, .6):
        spot((x, .06, 2.55), (x, .45, .15), 38, kelvin(3000), 34, .8, .03)
    sides(18, 3000)
    fill(4, 3000)


@window('win_09', 'Cheese and hampers', ['food', 'cheese'], ['Pennywhistle & Rind', 'The Larder Room'], '#1c2f4a')
def cheese():
    world((.02, .018, .014), 1)
    wd = M.wood('oak', 1.2, axis='X')
    st = B.Stage(M.wood('oak', .9, .5, .1, axis='Y'), M.plain('#d9d0bb', .5), ceil=M.wood('dark', 1))
    t_ = B.tiles(2.88, 2.3, M.ceramic('#e6dfcc'), .15, .075, M.plain('#8a8270', .9))
    t_.location = (0, 2.33, st.fz(2.33))
    base = st.fz(2.1)
    for z in (1.02, 1.46, 1.90):
        box(2.80, .30, .040, wd, .004, loc=(0, 2.16, z))
        for x in (-1.1, 0, 1.1):
            tube(spline([(x, 2.30, z - .16), (x, 2.20, z - .13), (x, 2.05, z)], 14), .008, M.metal('iron', .5), seg=6)
    backdrop()
    rs = scatter_rs(17)
    ks = ['wheel', 'cloth', 'red', 'wheel', 'blue', 'brie']
    for r, z in enumerate((1.06, 1.50, 1.94)):
        x = -1.30
        while x < 1.25:
            k = ks[int(rs.randint(6))]
            if r == 2 and rs.rand() < .5:
                o = D.jar(.045, .13, ['#8a1a14', '#c97a1c', '#4a1a3a', '#6a7a2a', '#b8901c'][int(rs.randint(5))], cloth=[None, M.wool('#8a1a1a', '#e9e0d0', 'check'), M.wool('#22406a', '#e9e0d0', 'check')][int(rs.randint(3))])
                w, n, h = .11, 1, 0
            else:
                w, h, n = dict(wheel=(.31, .096, 3), cloth=(.21, .162, 2), red=(.20, .112, 2), blue=(.21, .151, 1), brie=(.13, .034, 4))[k]
                n = int(rs.randint(1, n + 1))
                o = None
            if x + w > 1.36:
                break
            if o is None:
                for j in range(n):
                    o = D.cheese(k, j)
                    o.location = (x + w / 2 + rs.normal(0, .004), 2.14, z + j * h)
                    o.rotation_euler = (0, 0, rs.uniform(-.3, .3) + o.rotation_euler[2])
            else:
                o.location = (x + w / 2, 2.12, z)
            x += w + rs.uniform(.015, .05)
    # great open hamper, centre
    for (x, y, w, h) in ((-.04, 1.20, 1.2, .34), (1.05, 1.12, .62, .30), (-1.08, 1.15, .56, .44)):
        n = max(1, int(w / .38))
        for i in range(n):
            fr = B.frame(w / n - .07, h - .10, M.paint('#27405f', .5, .2))
            fr.location = (x + (i - (n - 1) / 2) * w / n, y - .31 if w > 1 else y - .262, st.fz(y) + h / 2 + .005)
    st.put(B.plinth(1.2, .60, .34, M.paint('#1c2f4a', .5, .2), cap=wd), -.04, 1.20)
    h = D.basket(.84, .50, .32, straps=M.leather('#4a2412', .35))
    st.put(h, -.04, 1.22, 0, .36)
    zh = st.fz(1.22) + .36 + .32
    straw = M.plain('#c9a85a', .8)
    for i in range(500):
        x, y = rs.uniform(-.40, .36), 1.22 + rs.uniform(-.23, .2)
        a = rs.uniform(0, TAU)
        q = np.array([x, y, zh - .03 + rs.uniform(0, .05)])
        d = np.array([math.cos(a), math.sin(a), rs.normal(0, .5)]) * .05
        tube([q - d, q + [0, 0, .012], q + d], .0012, straw, seg=3)
    cont = [(-.33, .10, lambda: H.bottle('champagne'), 1.0, 0), (-.23, .06, lambda: H.bottle('burgundy'), 1.0, 0), (.30, .10, lambda: H.bottle('champagne'), .95, 0),
            (-.10, .06, lambda: D.cheese('cloth'), .85, .02), (.13, .08, lambda: D.tin(.055, .20, M.lacquer('#8a1a1a', .2), M.metal('gold'), sq=True), 1, 0), (.02, -.10, lambda: D.jar(.040, .11, '#c97a1c', cloth=M.wool('#8a1a1a', '#e9e0d0', 'check')), 1, .0), (.12, -.12, lambda: D.jar(.040, .11, '#5a1020'), 1, 0), (.24, -.08, lambda: D.cheese('red'), .75, .0), (-.24, -.12, lambda: D.cake('christmas', .09, .075), 1, .0)]
    for x, y, f, s, dz in cont:
        o = f()
        o.scale = [q * s for q in o.scale]
        o.location = (-.04 + x, 1.22 + y, zh - .04 + dz)
        o.rotation_euler = (rs.uniform(-.05, .1), rs.uniform(-.06, .06), rs.uniform(-.2, .2))
    fg = D.fruit('grape')
    fg.location = (-.36, .97, zh + .0)
    fg.scale = (1.3,) * 3
    # side stacks
    st.put(B.plinth(.62, .5, .30, M.paint('#1c2f4a', .5, .2), cap=wd), 1.05, 1.12, -4)
    for j in range(3):
        st.put(D.cheese('wheel', j), 1.05, 1.12, 20 * j, .32 + .096 * j)
    st.put(D.cheese('blue'), 1.04, 1.10, 0, .32 + .29)
    st.put(D.cheese('cloth'), 1.26, .78, 0)
    st.put(D.cheese('cloth'), 1.26, .78, 30, .163)
    st.put(B.plinth(.56, .5, .44, M.paint('#1c2f4a', .5, .2), cap=wd), -1.08, 1.15, 5)
    b2 = D.basket(.44, .32, .22, straps=M.leather('#4a2412', .35))
    st.put(b2, -1.08, 1.16, 6, .46)
    for x, k in ((-.13, 'champagne'), (-.03, None), (.10, 'champagne')):
        o = H.bottle(k) if k else H.bottle()
        st.put(o, -1.08 + x, 1.18, 0, .60)
    # foreground board
    bd = box(.70, .34, .030, M.wood('walnut', 2, axis='X'), .008, 3)
    st.put(bd, .10, .56, -5)
    for x, y, k, s in ((-.18, .02, 'wedge', 1.2), (.0, .06, 'brie', 1.3), (.20, .0, 'blue', .72), (-.05, -.09, 'wedge', .9)):
        o = D.cheese(k, int(x * 10) + 5)
        o.scale = (s,) * 3
        st.put(o, .10 + x, .56 + y, 0, .031)
    g = D.fruit('grape')
    st.put(g, .36, .46, 0, .13)
    for i, (x, y) in enumerate(((-.44, .40), (-.34, .30), (-.52, .30), (.62, .36), (.70, .46), (-1.30, .52), (-1.22, .42))):
        o = D.fruit(['apple', 'pear', 'apple', 'orange', 'orange', 'apple', 'pear'][i])
        st.put(o, x, y, 30 * i, .034 if o.name.startswith('o') else 0)
        o.scale = (1.15,) * 3
    st.put(D.loaf('boule'), -.76, .58, 0)
    st.put(D.loaf('boule'), -.90, .40, 50)
    for i in range(5):
        o = D.loaf('baguette')
        o.location = (1.32 + .045 * (i % 3) - .04, .42 + .05 * (i // 3), .34)
        o.rotation_euler = (0, math.radians(-82 + 4 * i), .2 * i)
    st.put(D.basket(.26, .26, .30, lid=False), 1.32, .45, 0)
    for x in (-.9, 0, .9):
        p = H.pendant('dome', r=.15, drop=.42)
        p.location = (x, 1.0, 2.14)
    G.garland([(x, 2.02, 2.30 - .14 * abs(math.sin((x + 1.42) / 2.84 * pi * 3))) for x in np.linspace(-1.42, 1.42, 13)], .8, 9, True, 'red', .16)
    key(-.04, 1.1, .9, 120, .4, a=42)
    key(1.05, 1.1, .6, 90, .7, a=36)
    key(-1.08, 1.1, .7, 90, -.7, a=36)
    for x in (-1.0, -.3, .3, 1.1):
        spot((x, .06, 2.55), (x, .5, .1), 40, kelvin(2950), 36, .8, .03)
    wash((-1.2, -.6, 0, .6, 1.2), 36, 2950, 1.3)
    sides(12, 2950)
    fill(4, 3000)
