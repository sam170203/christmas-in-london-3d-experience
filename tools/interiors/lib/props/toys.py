"""Toy-shop pieces: nutcrackers, steam train, carousel, rocking horse, blocks, drum, dolls' house, balloons, tops."""
from ..core import *
from .. import mats as M
from .. import sdf
from .home import proto
from .soft import fur_on, tassel

_cache = {}
RED, BLUE, GREEN, CREAM_, BLACK = '#9a0e18', '#12305e', '#0f4a30', '#f0e6d0', '#0c0a0a'
L = lambda c, r=.12: M.lacquer(c, r)
G = lambda: M.metal('gold', .18)


def nutcracker(h=.5, coat_=RED, trouser=CREAM_, hat_=BLACK, seed=0):
    key = ('nut', coat_, trouser, hat_)

    def f():
        c, t, k, g = L(coat_), L(trouser), L(BLACK), G()
        skin = L('#d9a07a', .25)
        w = L('#f5f1ea', .4)
        ob = [box(.30, .22, .06, L(GREEN), .008), box(.32, .24, .012, g, .003, loc=(0, 0, .055))]
        for s in (-1, 1):
            x = s * .058
            ob += [lathe([(0, .065), (.040, .065), (.044, .075), (.036, .10), (.040, .20), (.043, .235), (0, .236)], k, 32), lathe([(.040, .232), (.046, .236), (.046, .246), (.040, .25)], g, 32),
                   lathe([(.036, .24), (.042, .30), (.044, .40), (.040, .44), (0, .44)], t, 32)]
            for o in ob[-3:]:
                o.location.x = x
            ob.append(place(ball(1, k, seg=24), (x, -.045, .082), (0, 0, 0), (.040, .068, .024)))
            ob.append(box(.006, .003, .17, g, 0, loc=(x * 1.62, -.012, .255)))
            # arms
            a = lathe([(0, .0), (.030, .004), (.030, .02), (.028, .20), (.034, .235), (.024, .262), (0, .27)], c, 28)
            place(a, (s * .148, 0, .470), (0, -s * 5, 0))
            ob += [a, place(lathe([(.030, 0), (.036, .004), (.036, .026), (.030, .03)], g, 28), (s * .138, 0, .488)), place(ball(1, skin, seg=20), (s * .137, -.004, .462), (0, 0, 0), (.026, .024, .030)),
                   place(lathe([(0, .03), (.03, .022), (.056, .008), (.058, 0), (.05, -.003), (0, 0)], g, 32), (s * .128, 0, .735), (0, s * 18, 0))]
            for i in range(14):
                q = TAU * i / 14
                ob.append(tube([(s * .128 + s * .002 + .054 * math.cos(q), .054 * math.sin(q), .735 - s * .0), (s * .13 + .057 * math.cos(q), .057 * math.sin(q), .700)], .0042, g))
        ob += [lathe([(0, .425), (.098, .425), (.108, .435), (.098, .52), (.092, .55), (.104, .64), (.106, .71), (.07, .745), (0, .75)], c, 44, squash=.80), lathe([(.094, .535), (.101, .540), (.101, .570), (.094, .575)], k, 44, squash=.82),
               box(.045, .012, .038, g, .003, loc=(0, -.083, .537))]
        for i in range(4):
            z = .60 + i * .034
            for s in (-1, 1):
                ob.append(ball(.0085, g, (s * .036, -.082 - .001 * i, z), 14))
            ob.append(tube([(-.036, -.084 - .001 * i, z), (.036, -.084 - .001 * i, z)], .0035, g))
        # head
        ob += [lathe([(0, .745), (.055, .748), (.072, .77), (.074, .84), (.074, .92), (0, .92)], skin, 40, squash=.95), lathe([(.062, .735), (.078, .742), (.078, .756), (.062, .762)], g, 40)]
        for s in (-1, 1):
            ob += [place(ball(1, w, seg=18), (s * .028, -.066, .868), (0, 0, 0), (.0135, .007, .0125)), place(ball(1, k, seg=14), (s * .028, -.0725, .867), (0, 0, 0), (.0065, .004, .0072)),
                   tube([(s * .012, -.071, .889), (s * .030, -.072, .896), (s * .046, -.062, .887)], .0040, k), place(ball(1, L('#c25a4a', .4), seg=14), (s * .044, -.057, .842), (0, 0, 0), (.012, .006, .010)),
                   tube(spline([(s * .004, -.080, .832), (s * .022, -.080, .826), (s * .044, -.068, .842)], 12), .0062, w, radii=[1, 1, .3])]
        ob += [place(ball(1, skin, seg=18), (0, -.080, .850), (0, 0, 0), (.011, .015, .013)), box(.050, .012, .020, w, .002, loc=(0, -.073, .800)), box(.052, .008, .004, k, 0, loc=(0, -.0785, .808))]
        # beard and hair
        hb = place(ball(1, M.plain('#eee8dc', .9), seg=24), (0, -.056, .762), (0, 0, 0), (.044, .028, .050))
        hr = place(lathe([(.060, .78), (.080, .79), (.082, .86), (.074, .90)], M.plain('#eee8dc', .9), 40, fn=lambda V, th, p: V + np.where(np.sin(th) < -.35, .03, 0)[None, :, None] * np.array([0, 1, 0])), (0, 0, 0))
        ob += [hb, hr, fur_on(hb, 2600, .030, M.plain('#f5f0e6', .8), 1, .0014, 1.2, .4), fur_on(hr, 5200, .022, M.plain('#f5f0e6', .8), 2, .0013, 1.0, .4)]
        # hat
        hk = L(hat_)
        ob += [lathe([(.076, .905), (.084, .908), (.084, .930), (.078, .935), (.082, 1.06), (.092, 1.10), (.090, 1.108), (0, 1.115)], hk, 44), lathe([(.084, .907), (.088, .910), (.088, .926), (.084, .929)], g, 44), lathe([(.089, 1.085), (.095, 1.09), (.095, 1.104), (.090, 1.108)], g, 44),
               place(ball(1, g, seg=6), (0, -.086, 1.00), (0, 0, 0), (.028, .006, .034)), tube(spline([(0, -.085, 1.10), (.004, -.090, 1.14), (0, -.080, 1.19)], 14), .014, L(RED, .5), radii=[.8, 1.2, .3], seg=10)]
        sheet_ = sheet(lambda U, V: ((U - .5) * .13, -.078 - .034 * V * (1 - (2 * U - 1) ** 2 * .6), .914 - .012 * V), 20, 5, k, thick=.004)
        ob.append(sheet_)
        return group(ob, 'nut')
    o = proto(key, f)
    o.scale = (h / 1.2,) * 3
    return o


def wheel(r=.03, mat=None, spokes=8, rim=None, w=.010):
    mat = mat or L(RED)
    rim = rim or M.metal('steel', .25)
    ob = [lathe([(r * .82, -w / 2), (r, -w / 2), (r, w / 2), (r * .82, w / 2), (r * .82, -w / 2)], mat, 40, angle=30), lathe([(r * .985, -w * .55), (r * 1.03, -w * .5), (r * 1.03, w * .5), (r * .985, w * .55)], rim, 40, angle=30), cyl(r * .2, w * 1.5, rim, .001, 20, loc=(0, 0, -w * .75))]
    for i in range(spokes):
        a = TAU * i / spokes
        ob.append(tube([(0, 0, 0), (r * .86 * math.cos(a), r * .86 * math.sin(a), 0)], r * .055, mat, seg=6))
    for o in ob:
        o.rotation_euler = (pi / 2, 0, 0)
    return group(ob, 'wheel')


def loco(body=GREEN):
    """Tank-style steam engine, side view, running toward +x. ~36 cm long. Origin on the rail, centre."""
    def f():
        g, k, m = G(), L(BLACK, .25), L(body)
        st = M.metal('steel', .2)
        ob = [box(.34, .070, .016, L(RED), .003, loc=(0, 0, .040))]
        B = lathe([(0, 0), (.040, 0), (.043, .004), (.043, .19), (0, .19)], m, 48)
        place(B, (-.045, 0, .098), (0, 90, 0))
        ob.append(B)
        for x in (-.03, .025, .08, .135):
            ob.append(place(lathe([(.0432, 0), (.0445, .001), (.0445, .006), (.0432, .007)], g, 48), (x, 0, .098), (0, 90, 0)))
        ob += [place(lathe([(0, .012), (.03, .010), (.045, .002), (.046, 0), (.044, -.012), (0, -.012)], k, 48), (.150, 0, .098), (0, 90, 0)), place(cyl(.008, .008, g, .001, 20), (.160, 0, .098), (0, 90, 0))]
        ob += [place(lathe([(.012, 0), (.014, .01), (.0145, .055), (.024, .078), (.026, .084), (.022, .088), (.016, .086), (0, .08)], k, 32), (.115, 0, .135)), place(lathe([(.0205, .084), (.0272, .086), (.0272, .089), (.0205, .091)], g, 32), (.115, 0, .135)),
               place(lathe([(.020, 0), (.018, .012), (.018, .022), (.012, .034), (0, .037)], g, 32), (.045, 0, .135)), place(lathe([(.010, 0), (.009, .02), (.004, .026), (0, .027)], g, 24), (-.005, 0, .137))]
        # cab
        ob += [box(.085, .078, .062, m, .003, loc=(-.100, 0, .052)), box(.105, .096, .008, k, .003, 3, loc=(-.098, 0, .186))]
        for x in (-.138, -.062):
            for y in (-.036, .036):
                ob.append(box(.007, .006, .078, m, .001, loc=(x, y, .110)))
        ob.append(box(.074, .066, .070, M.emit('#ffb45a', 1.6), 0, loc=(-.10, .004, .112)))
        ob.append(frame_line(.070, .044, g, (-.100, -.0395, .084)))
        for x, r in ((-.105, .030), (-.035, .030), (.035, .030), (.105, .020), (.145, .020)):
            for y in (-.040, .040):
                w = wheel(r, L(RED), 10 if r > .025 else 7)
                w.location = (x, y, r)
                ob.append(w)
        ob += [tube([(-.105, -.049, .022), (.035, -.049, .022)], .0035, st, seg=6), tube([(-.035, -.053, .024), (.105, -.052, .034)], .003, st, seg=6), place(lathe([(0, 0), (.015, 0), (.015, .05), (0, .05)], g, 24), (.095, -.046, .040), (0, 90, 0))]
        ob += [place(lathe([(0, 0), (.013, 0), (.013, .018), (0, .018)], g, 24), (.150, 0, .152), (0, 90, 0)), place(ball(.010, M.bulb('#ffd48a', 25), seg=14), (.168, 0, .152), (0, 0, 0), (.4, 1, 1))]
        cow = [tube([(.172, 0, .042 - .0), (.205, y, .006)], .0028, L(RED), seg=6) for y in np.linspace(-.032, .032, 7)]
        ob += cow + [tube([(.205, -.032, .006), (.205, .032, .006)], .003, L(RED))]
        return group(ob, 'loco')
    return proto(('loco', body), f)


def frame_line(w, h, mat, loc):
    x, y, z = loc
    return tube([(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)], .0013, mat, cyclic=True, seg=4)


def carriage(body=RED, kind='coach'):
    def f():
        g, m = G(), L(body)
        ob = [box(.22, .070, .012, L(BLACK), .002, loc=(0, 0, .040))]
        if kind == 'coach':
            ob += [box(.215, .074, .036, m, .002, loc=(0, 0, .052)), box(.215, .074, .022, m, .002, loc=(0, 0, .122)), box(.205, .066, .040, M.emit('#ffb860', 2.2), 0, loc=(0, 0, .085)),
                   sheet(lambda U, V: ((V - .5) * .232, -.046 * np.cos(U * pi), .142 + .020 * np.sin(U * pi)), 20, 4, L(CREAM_, .3), thick=.003)]
            for i in range(7):
                ob.append(box(.010, .075, .038, m, .001, loc=(-.1025 + i * .0342, 0, .086)))
            ob += [box(.216, .0755, .0025, g, 0, loc=(0, 0, .0865)), box(.216, .0755, .0025, g, 0, loc=(0, 0, .121)), box(.216, .0755, .002, g, 0, loc=(0, 0, .058))]
        else:
            rs = np.random.RandomState(4)
            ob += [box(.205, .070, .045, m, .002, loc=(0, 0, .052)), box(.208, .072, .003, g, 0, loc=(0, 0, .092))]
            from .gifts import gift
            from .soft import teddy
            for i, (x, c, r) in enumerate(((-.070, RED, '#e2c27a'), (-.018, CREAM_, RED), (.030, BLUE, '#e2c27a'), (.075, GREEN, RED))):
                q = gift(.045, .05, .045 + .012 * (i % 3), M.wrap(c, '#e2c27a', ['dots', 'thin', 'plain', 'diag'][i], .3), M.satin(r), seed=i)
                q.location = (x, 0, .085)
                ob.append(q)
        for x in (-.075, -.048, .048, .075):
            for y in (-.038, .038):
                w = wheel(.0165, L(BLACK), 6)
                w.location = (x, y, .0165)
                ob.append(w)
        ob.append(tube([(.108, 0, .044), (.125, 0, .044)], .003, M.metal('steel')))
        return group(ob, 'car')
    return proto(('car', body, kind), f)


def train(P, y=None, bodies=((GREEN, 'loco'), (RED, 'coach'), (RED, 'coach'), ('#12305e', 'cargo')), start=.5, gap=.245, rails=True, scale=1.0, closed=False):
    """Train set out along a polyline track. Engine leads toward increasing arclength."""
    P = spline(P, 300, closed)
    if closed:
        P = np.vstack([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    at = lambda q: np.array([np.interp(q, s, P[:, i]) for i in range(3)])
    ob = []
    q = start * s[-1]
    for i, (c, k) in enumerate(bodies):
        o = loco(c) if k == 'loco' else carriage(c, k)
        o.scale = (scale,) * 3
        d = at(q + .03) - at(q - .03)
        o.location = at(q) + np.array([0, 0, .012])
        o.rotation_euler = (0, 0, math.atan2(d[1], d[0]))
        ob.append(o)
        q -= (gap if i else gap + .055) * scale
    if rails:
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        N = np.stack([-T[:, 1], T[:, 0], 0 * T[:, 0]], 1)
        w = .040 * scale
        ob.append(tubes([P + N * w + [0, 0, .009], P - N * w + [0, 0, .009]], .0034, M.metal('steel', .18)))
        n = int(s[-1] / .038)
        sl = proto('sleeper', lambda: box(.016, .115, .007, M.wood('dark', 3, .7, 0), .001))
        for i in range(n):
            z = s[-1] * i / n
            d = at(z + .01) - at(z - .01)
            o = dup(sl)
            o.location = at(z)
            o.scale = (scale,) * 3
            o.rotation_euler = (0, 0, math.atan2(d[1], d[0]))
            ob.append(o)
        remove(sl)
    return group(ob, 'train')


def horse(kind='carousel', col='#efe6d6', saddle=RED, mane='#c9a86a', scale=1.0):
    """Sculpted horse, side-on, facing +x. ~0.42 m long, origin at the belly centre."""
    def f():
        c = sdf.cone
        gal = kind == 'carousel'
        P = [sdf.ell((-.085, 0, .012), (.085, .054, .066)), sdf.ell((.055, 0, .010), (.082, .050, .062)), sdf.ell((-.02, 0, .0), (.10, .049, .056)),
             c((.095, 0, .035), (.150, 0, .125), .042, .026), c((.150, 0, .125), (.178, 0, .160), .027, .024), (c((.176, 0, .158), (.232, 0, .108), .024, .0145), .014), (sdf.ell((.236, 0, .104), (.016, .013, .013)), .01)]
        for s in (-1, 1):
            y = s * .028
            P.append((c((.166, s * .013, .176), (.163, s * .017, .206), .0085, .002), .006))
            if gal:
                fr = [(.095, y, -.015), (.160 + .01 * s, y, -.045), (.150, y, -.110), (.128 + .02 * s, y, -.150)] if s > 0 else [(.095, y, -.015), (.140, y, -.070), (.185, y, -.105), (.200, y, -.150)]
                bk = [(-.120, y, -.005), (-.150, y, -.075), (-.205, y, -.110), (-.235 - .01 * s, y, -.165)] if s > 0 else [(-.115, y, -.005), (-.125, y, -.080), (-.180, y, -.125), (-.190, y, -.180)]
            else:
                fr = [(.090, y, -.015), (.110, y * 1.2, -.080), (.150, y * 1.3, -.135), (.185, y * 1.35, -.195)]
                bk = [(-.110, y, -.005), (-.125, y * 1.2, -.080), (-.175, y * 1.3, -.130), (-.190, y * 1.35, -.195)]
            for q, rr in ((fr, (.030, .0165, .0105, .0095)), (bk, (.042, .021, .0125, .0100))):
                for i in range(3):
                    P.append((c(q[i], q[i + 1], rr[i], rr[i + 1]), .014))
        body = sdf.build(P, .030, .0036, L(col, .12), 'horse')
        g = G()
        ob = [body]
        # hooves
        for q in ([(.132 + .016, .028), (-.150, 0), 0] if False else []):
            pass
        # mane and tail: overlapping locks
        mm = L(mane, .3)
        rs = np.random.RandomState(2)
        for i in range(26):
            t = i / 25
            p = np.array([.176 - .085 * t, 0, .186 - .128 * t])
            for s in (-1, 1):
                ob.append(tube(spline([p, p + [-.018, s * .020, .002], p + [-.030 - .01 * rs.rand(), s * .034, -.030], p + [-.022, s * .036, -.055 - .01 * rs.rand()]], 14), .0062, mm, radii=[1, 1.1, .8, .1], seg=6))
        ob.append(tube(spline([(.180, 0, .188), (.196, 0, .180), (.206, .004, .158)], 12), .008, mm, radii=[1, 1, .1], seg=6))
        for i in range(14):
            a, b = rs.uniform(-.02, .02, 2)
            ob.append(tube(spline([(-.162, a * .3, .045), (-.205, a, .050 + b * .4), (-.235, a * 1.4, -.010 + b), (-.225, a * 1.6, -.085 + b)], 18), .0075, mm, radii=[.8, 1.2, 1, .1], seg=6))
        # tack
        sd = L(saddle)
        ob.append(sheet(lambda U, V: (-.055 + .095 * V + .012 * np.cos((U - .5) * 6), .0575 * np.sin((U - .5) * 3.4), .004 + .069 * np.cos((U - .5) * 3.4) * (1 + .0) + .014 * np.abs(V - .45) ** 1.5 * 3), 26, 16, sd, thick=.006))
        ob.append(sheet(lambda U, V: (-.070 + .125 * V, .0545 * np.sin((U - .5) * 4.4), .000 + .066 * np.cos((U - .5) * 4.4)), 26, 16, L(BLUE if saddle != BLUE else RED), thick=.003))
        t = np.linspace(0, TAU, 40, endpoint=False)
        ob += [tube(np.stack([.108 + .012 * np.sin(t), .0475 * np.cos(t), .020 + .058 * np.sin(t)], 1), .0050, sd, cyclic=True), tube(np.stack([.205 + .010 * np.sin(t), .0205 * np.cos(t), .131 + .021 * np.sin(t)], 1), .0032, sd, cyclic=True),
               tube(spline([(.205, -.021, .130), (.150, -.040, .085), (.050, -.040, .075)], 16), .0028, g)]
        for i in range(9):
            ob.append(ball(.0052, g, (.108 + .012 * math.sin(-2.6 + i * .32), -.0525 * math.cos(-2.6 + i * .32) * -1 if False else -.052 * abs(math.cos(-1.2 + i * .28)), .020 + .060 * math.sin(-1.2 + i * .28)), 10))
        ob += [ball(.0052, L(BLACK, .05), (.190, s * .0205, .152), 12) for s in (-1, 1)]
        return group(ob, 'horse')
    o = proto(('horse', kind, col, saddle), f)
    o.scale = (scale,) * 3
    return o


def rocking_horse(scale=1.0, col='#b9b2a6', saddle='#5a1016'):
    h = horse('rocking', col, saddle, '#2a1c12')
    h.location = (0, 0, .262)
    ob = [h]
    for y in (-.050, .050):
        t = np.linspace(-.92, .92, 30)
        ob.append(tube(np.stack([.38 * np.sin(t), y + 0 * t, .40 - .38 * np.cos(t) + .0], 1), .010, M.wood('mahogany', 2), seg=8))
    for x in (-.16, .16):
        ob.append(tube([(x, -.055, .055), (x, .055, .055)], .008, M.wood('mahogany', 2)))
    return place(group(ob, 'rocking'), scale=scale)


def carousel(r=.40, h=.95, seed=0, c1=RED, c2=CREAM_, lights=True):
    """Fairground gallopers: striped canopy, mirrors, twisted poles, lights."""
    g = G()
    n = 16
    ob = [lathe([(0, 0), (r * 1.02, 0), (r * 1.04, .01), (r * 1.04, .035), (r * .98, .045), (r * .98, .060), (0, .060)], L(c1), 80), lathe([(r * 1.04, .012), (r * 1.052, .016), (r * 1.052, .030), (r * 1.04, .034)], g, 80)]
    # canopy: alternating gores
    zc = h * .70
    for i in range(n):
        a0, a1 = TAU * i / n, TAU * (i + 1) / n
        m = L(c1 if i % 2 else c2, .3)
        ob.append(sheet(lambda U, V, a0=a0, a1=a1: ((1.06 * r * (1 - V) + .02) * np.cos(a0 + (a1 - a0) * U), (1.06 * r * (1 - V) + .02) * np.sin(a0 + (a1 - a0) * U), zc + .055 + (h * .22) * (V ** 1.35) + .008 * np.sin(U * pi) * (1 - V)), 8, 14, m))
        # scalloped rounding board
        ob.append(sheet(lambda U, V, a0=a0, a1=a1: (1.075 * r * np.cos(a0 + (a1 - a0) * U), 1.075 * r * np.sin(a0 + (a1 - a0) * U), zc + .062 - V * (.070 + .026 * np.sin(U * pi))), 12, 6, L(c2 if i % 2 else c1, .25), thick=.006))
        am = (a0 + a1) / 2
        sc = place(ball(1, g, seg=20), (1.088 * r * math.cos(am), 1.088 * r * math.sin(am), zc + .024), (0, 0, math.degrees(am)), (.006, .024, .024))
        ob.append(sc)
        ob.append(tube([(1.085 * r * math.cos(a0), 1.085 * r * math.sin(a0), zc + .066), (1.085 * r * math.cos(a0), 1.085 * r * math.sin(a0), zc - .012)], .006, g))
    t = np.linspace(0, TAU, 100, endpoint=False)
    ob.append(tube(np.stack([1.085 * r * np.cos(t), 1.085 * r * np.sin(t), zc + .066 + 0 * t], 1), .007, g, cyclic=True))
    ob.append(lathe([(0, 0), (.030, .0), (.034, .01), (.014, .03), (.022, .05), (.010, .075), (.004, .11), (0, .13)], g, 32))
    ob[-1].location = (0, 0, zc + .05 + h * .22)
    # drum with mirrors
    ob.append(lathe([(r * .30, .06), (r * .30, zc + .06)], L(CREAM_), 12, angle=5))
    for i in range(12):
        a = TAU * (i + .5) / 12
        ob.append(place(box(r * .11, .004, zc * .55, M.metal('chrome', .05), .001), (r * .296 * math.cos(a), r * .296 * math.sin(a), .06 + zc * .18), (0, 0, math.degrees(a) + 90)))
        ob.append(place(ball(1, g, seg=16), (r * .30 * math.cos(a), r * .30 * math.sin(a), .06 + zc * .82), (0, 0, math.degrees(a)), (.006, .026, .018)))
    cols = [('#efe6d6', RED), ('#e6d2b0', BLUE), ('#efe6d6', GREEN), ('#8a7a6a', RED)]
    for i in range(9):
        a = TAU * i / 9 + .25
        z = .20 + .075 * math.sin(i * 2.2)
        p = np.array([r * .74 * math.cos(a), r * .74 * math.sin(a), 0])
        c, s = cols[i % 4]
        H = horse('carousel', c, s, scale=r / .40 * .62)
        H.location = p + [0, 0, z + .06]
        H.rotation_euler = (0, 0, a + pi / 2)
        ob.append(H)
        q = np.linspace(0, 1, 60)
        for ph in (0, pi):
            ob.append(tube(np.stack([p[0] + .0042 * np.cos(q * 60 + ph), p[1] + .0042 * np.sin(q * 60 + ph), .06 + q * zc], 1), .0042, g))
    if lights:
        from .green import bulb_mesh
        b = bulb_mesh(.0055, '#ffc070', 80)
        for i in range(48):
            a = TAU * i / 48
            for R, z in ((1.095, zc + .082), (1.03, zc - .004 - .0)):
                if R < 1.05 and i % 2:
                    continue
                o = b.copy()
                link(o)
                o.hide_render = False
                o.location = (R * r * math.cos(a), R * r * math.sin(a), z)
                ob.append(o)
        for i in range(6):
            a = TAU * i / 6
            ob.append(point((r * .60 * math.cos(a), r * .60 * math.sin(a), zc - .02), 1.5, kelvin(2700), .02))
    return group(ob, 'carousel')


def drum(r=.09, h=.12, c=RED):
    g = G()
    ob = [lathe([(0, 0), (r, 0), (r, h), (0, h)], L(c), 64, angle=30), lathe([(0, h + .001), (r * .97, h + .003), (r * .99, h)], M.paper('#efe3c8', .6), 64)]
    for z in (0, h - .014):
        ob.append(lathe([(r, z - .001), (r * 1.05, z), (r * 1.05, z + .014), (r, z + .015)], g, 64, angle=30))
    n = 10
    P = [(r * 1.045 * math.cos(TAU * i / (2 * n)), r * 1.045 * math.sin(TAU * i / (2 * n)), h - .012 if i % 2 else .012) for i in range(2 * n)]
    ob.append(tube(P, .0022, M.linen('#efe6d0'), cyclic=True))
    for s in (-1, 1):
        ob.append(place(group([tube([(0, 0, 0), (0, 0, .17)], .0045, M.wood('pine', 4)), ball(.010, M.wood('pine', 4), (0, 0, .175), 14)], 'st'), (s * .03, -.02, h + .008), (84, 0, s * 38)))
    return group(ob, 'drum')


def blocks(word='XMAS', s=.06, seed=0):
    rs = np.random.RandomState(seed)
    ob = []
    for i, ch in enumerate(word):
        c = [RED, BLUE, GREEN, '#c9881a', '#5a2a5a'][i % 5]
        b = box(s, s, s, M.wood('pine', 3, .5, .1), s * .06, 3)
        t = text(ch, 'playfair-display', s * .85, L(c, .3), .001, weight=700)
        t.location = (0, -s / 2 - .0006, s * .5)
        f = tube([(-s * .4, -s / 2 - .0004, s * .1), (s * .4, -s / 2 - .0004, s * .1), (s * .4, -s / 2 - .0004, s * .9), (-s * .4, -s / 2 - .0004, s * .9)], s * .018, L(c, .3), cyclic=True, seg=4)
        e = group([b, t, f], 'block', (i * s * 1.12, rs.uniform(-.01, .01), 0), (0, 0, rs.uniform(-14, 14)))
        ob.append(e)
    return group(ob, 'blocks')


def top_(r=.05, c=RED):
    return lathe([(0, 0), (.004, .008), (r * .5, .03), (r, .055), (r * .98, .066), (r * .4, .085), (r * .12, .095), (r * .10, .13), (r * .18, .14), (0, .146)], L(c), 48, smooth_pts=50, angle=50)


def dolls_house(w=.62, d=.26, h=.72, wall='#dcd3c0', roof='#2c3540', door=RED, seed=0):
    """Georgian doll's house front, lit rooms behind sash windows."""
    m, tr, rf = L(wall, .4), L('#f5f1e8', .3), M.wood('dark', 2, .7, 0)
    hb = h * .74
    ob = [box(w, d, hb, m, .003), box(w * 1.08, d * 1.1, .02, tr, .004, loc=(0, 0, 0)), box(w * 1.06, d * 1.1, .022, tr, .006, 3, loc=(0, 0, hb))]
    R = h - hb
    rfv = [(-w * .54, -d * .56, hb + .02), (w * .54, -d * .56, hb + .02), (w * .54, d * .56, hb + .02), (-w * .54, d * .56, hb + .02), (-w * .36, -d * .12, h), (w * .36, -d * .12, h), (w * .36, d * .12, h), (-w * .36, d * .12, h)]
    ob.append(mesh('roof', rfv, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], M.plain(roof, .7), None))
    for s in (-1, 1):
        ob += [box(.07, .05, .12, M.brick(scale=4), .002, loc=(s * w * .33, 0, h - .05)), box(.08, .06, .012, tr, .003, loc=(s * w * .33, 0, h + .07))]
    y = -d / 2
    rs = np.random.RandomState(seed)
    for r in range(3):
        for c in range(5):
            x = (c - 2) * w * .19
            z = hb * (.07 + .315 * r)
            hh = hb * (.21 if r < 2 else .16)
            if r == 0 and c == 2:
                ob += [box(.062, .012, hh * 1.22, L(door), .002, loc=(x, y, .02)), box(.10, .02, .014, tr, .003, loc=(x, y - .006, hh * 1.3 + .02)), shape([[(-.052, 0), (.052, 0), (0, .034)]], .018, tr)]
                ob[-1].location = (x, y - .006, hh * 1.32 + .03)
                for s in (-1, 1):
                    ob.append(place(lathe([(0, 0), (.007, 0), (.006, .01), (.0055, hh * 1.25), (.008, hh * 1.28), (0, hh * 1.28)], tr, 16), (x + s * .042, y - .012, .02)))
                ob.append(ball(.0035, G(), (x + .02, y - .008, .08), 10))
                continue
            wn = w * .105
            glow_ = [2.4, 1.2, .3][rs.choice(3, p=[.55, .3, .15])]
            ob.append(box(wn, .004, hh, M.emit('#ffb765', glow_), 0, loc=(x, y + .0, z)))
            ob.append(tubes([[(x - wn / 2, y - .004, z), (x + wn / 2, y - .004, z)], [(x - wn / 2, y - .004, z + hh / 2), (x + wn / 2, y - .004, z + hh / 2)], [(x - wn / 2, y - .004, z + hh), (x + wn / 2, y - .004, z + hh)],
                             [(x - wn / 2, y - .004, z), (x - wn / 2, y - .004, z + hh)], [(x + wn / 2, y - .004, z), (x + wn / 2, y - .004, z + hh)], [(x, y - .004, z), (x, y - .004, z + hh)]], .0022, tr))
            ob += [box(wn * 1.25, .014, .008, tr, .002, loc=(x, y - .004, z - .010)), box(wn * 1.2, .010, .012, tr, .002, loc=(x, y - .003, z + hh))]
    return group(ob, 'dhouse')


def balloon(r=.22, c1=RED, c2=CREAM_, basket_=True, n=12):
    """Hot-air balloon with gores and wicker basket."""
    ob = []
    for i in range(n):
        a0, a1 = TAU * i / n, TAU * (i + 1) / n

        def fn(U, V, a0=a0, a1=a1):
            t = V
            rr = r * np.interp(t, np.linspace(0, 1, 9), [.12, .30, .52, .76, .93, 1.0, .92, .62, 0.0])
            z = r * np.interp(t, np.linspace(0, 1, 9), [-1.42, -1.18, -.92, -.62, -.28, .10, .52, .88, 1.02])
            b = 1 + .030 * np.sin(U * pi) * np.sin(t * pi)
            a = a0 + (a1 - a0) * U
            return rr * b * np.cos(a), rr * b * np.sin(a), z
        ob.append(sheet(fn, 7, 34, M.satin(c1 if i % 2 else c2, .5)))
    if basket_:
        k = r * .16
        ob.append(lathe([(0, 0), (k * .85, 0), (k, r * .20), (k * .92, r * .20), (k * .8, .004), (0, .004)], M.wicker(), 32))
        ob[-1].location = (0, 0, -r * 1.92)
        for i in range(6):
            a = TAU * i / 6
            ob.append(tube([(k * math.cos(a), k * math.sin(a), -r * 1.73), (r * .12 * math.cos(a), r * .12 * math.sin(a), -r * 1.42)], .0014, M.linen('#c9b48a')))
    return group(ob, 'balloon')


def fox(scale=1.0, sitting=True, col='#b2541c'):
    """Seated fox, ~55 cm, facing -y with a slight turn; strands for coat."""
    k = 'fox'
    if k not in _cache:
        c, e = sdf.cone, sdf.ell
        P = [e((0, .07, .13), (.092, .115, .125)), c((0, .04, .16), (0, -.035, .29), .092, .066), c((0, -.035, .29), (0, -.055, .385), .056, .050), e((0, -.075, .425), (.066, .062, .055)),
             (c((0, -.10, .415), (0, -.185, .392), .034, .0145), .025)]
        for s in (-1, 1):
            P += [(e((s * .068, .085, .085), (.052, .095, .085)), .03), (c((s * .070, .04, .030), (s * .072, -.07, .018), .026, .020), .02), (c((s * .040, -.045, .23), (s * .034, -.062, .10), .031, .0185), .03),
                  (c((s * .034, -.062, .10), (s * .034, -.070, .020), .0185, .0165), .01), (e((s * .034, -.085, .014), (.019, .030, .014)), .01), (c((s * .040, -.055, .462), (s * .056, -.050, .535), .027, .003), .016)]
        body = sdf.build(P, .045, .0058, None, 'fox')
        T = sdf.build([c((.05, .16, .05), (.16, .10, .045), .028, .045), c((.16, .10, .045), (.19, -.03, .050), .046, .050), c((.19, -.03, .05), (.13, -.13, .045), .050, .012)], .03, .006, None, 'tail')
        hide(body)
        hide(T)
        _cache[k] = (body, T)
    n = M.N('foxfur')
    s = n.node('SeparateXYZ')
    n.link(n.coord('Object'), s.inputs[0])
    x, y, z = s.outputs
    front = n.math('MULTIPLY', n.rng(y, -.02, -.075, 0, 1), n.rng(n.math('ABSOLUTE', x), .046, .026, 0, 1))
    chest = n.math('MULTIPLY', front, n.math('MULTIPLY', n.rng(z, .11, .15, 0, 1), n.rng(z, .425, .395, 0, 1)))
    cheek = n.math('MULTIPLY', n.rng(y, -.085, -.12, 0, 1), n.rng(z, .420, .400, 0, 1))
    wh = n.math('MAXIMUM', chest, cheek)
    dark = n.math('MAXIMUM', n.math('MULTIPLY', n.rng(z, .10, .065, 0, 1), n.rng(y, -.03, -.05, 0, 1)), n.rng(z, .495, .520, 0, 1))
    v = n.noise(n.coord('Object'), 30, 3)
    cc = M.srgb(col)
    col_ = n.mix(n.rng(v, .3, .7, 0, 1), cc, tuple(q * .55 for q in cc))
    col_ = n.mix(wh, col_, '#efe6d8')
    col_ = n.mix(dark, col_, '#140c08')
    n.set(base=col_, rough=.7, sheen=.4, spec=.2)
    nt = M.N('foxtail')
    st = nt.node('SeparateXYZ')
    nt.link(nt.coord('Object'), st.inputs[0])
    tipm = nt.math('MULTIPLY', nt.rng(st.outputs[1], -.06, -.09, 0, 1), 1.0)
    nt.set(base=nt.mix(tipm, cc, '#efe6d8'), rough=.7, sheen=.4, spec=.2)
    ob = []
    for src, m, cnt, ln in ((_cache[k][0], n.m, 60000, .013), (_cache[k][1], nt.m, 26000, .026)):
        o = src.copy()
        o.data = o.data.copy()
        link(o)
        o.hide_render = False
        o.data.materials.append(m)
        ob += [o, fur_on(o, cnt, ln, m, 1, .0011, .5, .45)]
    ey = L('#1a0d05', .04)
    ob += [place(ball(1, ey, seg=16), (s * .030, -.127, .437), (0, 0, s * 18), (.0085, .006, .0095)) for s in (-1, 1)] + [place(ball(1, ey, seg=16), (0, -.200, .396), (0, 0, 0), (.0105, .008, .0085))]
    g = group(ob, 'foxg')
    return place(g, scale=scale)


def deer(scale=1.0, mat=None, antlers=None):
    """Standing stag, stylised smooth sculpture, side-on facing +x with turned head. ~1.3 m at antlers."""
    k = 'deer'
    if k not in _cache:
        c, e = sdf.cone, sdf.ell
        P = [e((-.20, 0, .70), (.19, .115, .135)), e((.12, 0, .70), (.18, .11, .15)), e((-.04, 0, .69), (.22, .105, .125)), c((.22, 0, .76), (.36, 0, 1.00), .092, .055), c((.36, 0, 1.00), (.385, 0, 1.08), .054, .050),
             (c((.385, 0, 1.085), (.505, 0, 1.030), .050, .026), .03), (e((.512, 0, 1.026), (.028, .024, .022)), .02), (c((-.375, 0, .76), (-.415, 0, .70), .026, .010), .02)]
        for s in (-1, 1):
            P += [(c((.365, s * .040, 1.115), (.325, s * .115, 1.150), .018, .006), .015)]
            f0 = .02 * s
            for q, r in (([(.19, s * .062, .64), (.195 + f0, s * .064, .38), (.185 + f0, s * .064, .06), (.195 + f0, s * .064, .015)], (.062, .026, .017, .021)), ([(-.27, s * .066, .66), (-.245 - f0, s * .070, .43), (-.315 - f0, s * .068, .30), (-.300 - f0, s * .068, .015)], (.092, .036, .020, .020))):
                for i in range(3):
                    P.append((c(q[i], q[i + 1], r[i], r[i + 1]), .035))
        o = sdf.build(P, .08, .0115, None, 'deer')
        hide(o)
        _cache[k] = o
    o = _cache[k].copy()
    o.data = o.data.copy()
    link(o)
    o.hide_render = False
    o.data.materials.append(mat or M.metal('gold', .2))
    a = antlers or mat or M.metal('gold', .2)
    ob = [o]
    for s in (-1, 1):
        B = spline([(.36, s * .028, 1.12), (.32, s * .10, 1.22), (.28, s * .20, 1.32), (.31, s * .25, 1.46), (.37, s * .24, 1.58)], 40)
        ob.append(tube(B, .013, a, radii=[1.3, 1, .8, .6, .15], seg=8))
        for t, d in ((.18, (.12, s * .02, .10)), (.42, (.15, s * .04, .11)), (.62, (-.06, s * .10, .12)), (.80, (.12, s * .05, .07))):
            p = B[int(t * 39)]
            ob.append(tube(spline([p, p + np.array(d) * .6 + [0, 0, -.01], p + np.array(d)], 12), .0095, a, radii=[1, .8, .1], seg=8))
    return place(group(ob, 'deer'), scale=scale)
