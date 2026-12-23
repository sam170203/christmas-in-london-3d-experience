"""Small 1960s British car in racing green with a white roof, Christmas tree on the rack."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from vlib.geo import *
from vlib.sdf import *
from vlib.kit import *
from vlib.model import Model, lin
from vlib import tex

WF, WR, TRK = -1.018, 1.018, .600       # axles, half track
RT = .254                               # tyre radius
GUT = prof([(-1.0, 1.21), (-.44, 1.232), (0, 1.243), (.6, 1.236), (1.02, 1.205), (1.4, 1.17)], .08)

T = prof([(-1.6, .752), (-1.42, .778), (-1.2, .832), (-.95, .882), (-.75, .915), (-.3, .912), (.6, .905), (1.1, .892), (1.5, .87)], .07)
W = prof([(-1.6, .600), (-1.42, .628), (-1.15, .672), (-.8, .695), (-.2, .703), (.5, .703), (.95, .690), (1.25, .655), (1.5, .615)], .10)
S = prof([(.10, -.075), (.2, -.040), (.34, -.008), (.52, .0), (.70, -.004), (.82, -.016), (.92, -.030), (1.05, -.040)], .035)
YF = prof([(.10, -1.40), (.25, -1.435), (.42, -1.462), (.62, -1.468), (.76, -1.455), (.9, -1.42)], .04)
YR = prof([(.10, 1.40), (.25, 1.445), (.42, 1.462), (.60, 1.448), (.78, 1.405), (.92, 1.36), (1.1, 1.30)], .05)
BOT = prof([(-1.5, .215), (-1.2, .185), (-.8, .165), (.8, .165), (1.2, .19), (1.5, .235)], .08)
ROOF = prof([(-.9, 1.20), (-.52, 1.281), (-.2, 1.334), (.2, 1.350), (.6, 1.340), (.95, 1.303), (1.25, 1.25)], .09)
GHW = prof([(.80, .682), (.90, .664), (1.05, .628), (1.20, .588), (1.35, .545)], .05)
GPL = prof([(-.95, -.030), (-.5, -.006), (0, 0), (.6, -.006), (1.0, -.026), (1.3, -.055)], .10)


def f(x, y, z):
    ax = np.abs(x)
    q = (ax / .66)
    # lower body
    wing = .017 * bump(ax, .555, .075) * sstep(-y, .80, 1.15) - .006 * bump(ax, .435, .05) * sstep(-y, .75, 1.1) + .016 * (1 - np.clip(ax / .42, 0, 1) ** 2) * sstep(-y, .7, 1.1)
    top = z - (T(y) - .030 * q ** 2 + wing)
    side = ax - (W(y) + S(z))
    fr = (YF(z) + .085 * np.abs(q) ** 2.6) - y
    rr = y - (YR(z) - .105 * np.abs(q) ** 2.6)
    bot = BOT(y) - z
    d = smax(side, top, .055)
    d = smax(d, fr, .085)
    d = smax(d, rr, .075)
    d = smax(d, bot, .04)
    # headlamp cowls in the wing fronts
    r = np.hypot(ax - .492, z - .640)
    cowl = smax(r - .112, smax(-1.462 - y, y + 1.12, .02), .022)
    d = smin(d, cowl, .035)
    # wheel arch lips
    for wy in (WF, WR):
        rr_ = np.hypot(y - wy, z - .262)
        d = d - .013 * bump(rr_, .298, .032) * sstep(ax, .5, .62)
    # greenhouse
    ws = (-.815 + (z - .90) * .92 + .085 * (ax / .6) ** 2.2) - y
    rw = y - (1.262 - (z - .90) * .50 - .10 * (ax / .6) ** 2.4)
    rf = z - (ROOF(y) - .052 * (ax / .56) ** 2.2)
    gs = ax - (GHW(z) + GPL(y))
    g = smax(gs, rf, .062)
    g = smax(g, ws, .050)
    g = smax(g, rw, .070)
    g = smax(g, .7 - z, .02)
    return smin(d, g, .022)


BODY = Body(f, (-.80, -1.56, .10), (.80, 1.56, 1.42), .012)

DOOR = rpoly([(-.652, .235), (.315, .235), (.322, .93), (.300, 1.222), (-.425, 1.218), (-.655, .925)], [.05, .05, 0, .05, .05, .03])
WDOOR = rpoly([(-.585, .940), (.268, .940), (.256, 1.196), (-.385, 1.190)], [.022, .022, .035, .035])
WQTR = rpoly([(.365, .940), (1.075, .945), (.930, 1.186), (.352, 1.196)], [.022, .05, .06, .035])
WSC = rpoly([(-.585, .958), (.585, .958), (.515, 1.208), (-.515, 1.208)], [.055, .055, .06, .06])
WREAR = rpoly([(-.465, .965), (.465, .965), (.420, 1.182), (-.420, 1.182)], .06)
BOOT = rrect(-.43, .455, .43, .865, .055)
BONN = rpoly([(-.468, -1.60), (.468, -1.60), (.505, -1.1), (.560, -.862), (-.560, -.862), (-.505, -1.1)], [0, 0, .1, .05, .05, .1])
GRILLE = rpoly([(-.355, .500), (.355, .500), (.372, .60), (.335, .722), (-.335, .722), (-.372, .60)], [.075, .075, .05, .035, .035, .05])


def shell(h=None):
    s = Shell(BODY, h)
    s.cut("void", lambda P: np.minimum(np.where(P[:, 0] > .43, np.hypot(P[:, 1] - WF, P[:, 2] - .262) - .290, .5),
                                       np.where(P[:, 0] > .43, np.hypot(P[:, 1] - WR, P[:, 2] - .255) - .285, .5)))
    s.cut("ws", pfront(WSC, lambda P: (P[:, 1] < -.2) & (P[:, 2] > .9)))
    s.cut("rw", pfront(WREAR, lambda P: (P[:, 1] > .9) & (P[:, 2] > .9)))
    s.cut("dw", pside(WDOOR))
    s.cut("qw", pside(WQTR))
    s.cut("roof", lambda P: GUT(P[:, 1]) - P[:, 2], "body")
    s.cut("door", pside(DOOR, .4), "body")
    s.cut("grille", pfront(GRILLE, lambda P: P[:, 1] < -1.3), "body")
    s.cut("bonnet", ptop(BONN, lambda P: (P[:, 1] < -.7) & (P[:, 2] > .742)), "body")
    s.cut("boot", pfront(BOOT, lambda P: P[:, 1] > 1.2), "body")
    s.cut("under", lambda P: P[:, 2] - BOT(P[:, 1]) - .012, "body")
    return s


def tree(L=1.95, R=.27):
    """netted Nordmann lying on its side, tip backwards (along +Y); returns foliage, net, trunk, tag"""
    rng = np.random.default_rng(7)
    rad = prof([(-.02, .10), (.10, .60), (.35, 1.0), (.8, .92), (1.3, .62), (1.75, .24), (1.98, .03)], .06)
    n, m = 40, 26
    y = np.linspace(0, L, n)
    t = np.linspace(0, 2 * np.pi, m, endpoint=False)
    # the net bites into the branches: diamond quilting
    Y, Th = np.meshgrid(y, t, indexing="ij")
    q = np.abs(np.sin(Th * 5 + Y * 26)) * np.abs(np.sin(Th * 5 - Y * 26))
    r = R * rad(Y) * (.80 + .15 * q + .05 * rng.random(Y.shape))
    sq = 1 - .16 * np.clip(-np.sin(Th), 0, 1)           # sags on the slats
    core = grid(np.stack([r * np.cos(Th) * 1.05, Y, r * np.sin(Th) * sq], -1), closed_v=True)
    renormal(core, 180)
    if (core.N[:, 0] * core.V[:, 0]).sum() < 0:
        core.flip()
    core.color(lin("#28502f"))
    tw = []
    for i in range(1250):
        yy = rng.uniform(0.02, L * .985) ** 1.0
        th = rng.uniform(0, 2 * np.pi)
        rr = R * float(rad(yy)) * .88
        nrm = A([np.cos(th), 0, np.sin(th)])
        b = A([rr * np.cos(th) * 1.05, yy, rr * np.sin(th) * (1 - .16 * max(0, -np.sin(th)))])
        d = unit(A([0, 1.15, 0]) + nrm * rng.uniform(.12, .62) + rng.normal(0, .22, 3))
        w = unit(np.cross(d, nrm))
        Lg = rng.uniform(.05, .105) * (1 - .35 * yy / L)
        Wd = Lg * .17
        nn = unit(nrm + d * -.2)
        g = Geo([b - w * Wd * .3, b + d * Lg * .5 + w * Wd, b + d * Lg, b + d * Lg * .5 - w * Wd], [(0, 1, 2), (0, 2, 3)], [nn, unit(nn + w * .6), nn, unit(nn - w * .6)])
        if np.cross(g.V[1] - g.V[0], g.V[2] - g.V[0]) @ nn < 0:
            g.F = g.F[:, ::-1]
        g.color(lin(["#44804e", "#3a744a", "#528a58", "#659a66"][rng.integers(4)]) * rng.uniform(.7, 1.15))
        tw.append(g)
    net = []
    for k in range(5):
        for sg in (-1, 1):
            yy = np.linspace(.03, L * .97, 26)
            th = k * 2 * np.pi / 5 + sg * yy * 3.6
            rr = R * rad(yy) * .985
            P = np.stack([rr * np.cos(th) * 1.05, yy, rr * np.sin(th) * (1 - .16 * np.clip(-np.sin(th), 0, 1))], 1)
            net.append(tube(P, .0016, 3, caps=False))
    trunk = lathe([(.034, -.10), (.036, .15)], 12, "y")
    trunk = merge([fixout(trunk, 1), fix(lathe([(0, -.10), (.034, -.10)], 12, "y"))])
    return merge([core] + tw), merge(net), trunk


def build():
    M = Model("car", dict(paint_body=dict(c="#0a3a22", r=.17), paint_roof=dict(c="#ece7d8", r=.2), trim_print=dict(c=(1, 1, 1), r=.35)))
    s = M.shell = shell()
    M.B = BODY
    B = BODY
    side = lambda y, z: B.side(y, z)
    front = lambda x, z: B.front(x, z)
    wsp = lambda x, z: B.front(x, z, y0=-1.0)
    rear = lambda x, z: B.rear(x, z)
    both = lambda g: merge([g, g.mx()])
    # ---- painted panels with true shut lines
    for n in ("body", "door", "bonnet", "boot"):
        M.add(s.panel(n), "paint_body")
    M.add(s.panel("roof", gap=.001, depth=.01), "paint_roof")
    M.add(s.panel("under", tol=.003, lips=False), "trim", c="#0b0b0c")
    # ---- glass sits 7 mm inside the opening
    for n in ("ws", "rw", "dw", "qw"):
        g = s.panel(n, tol=.0012, nw=.02, lips=False)
        g.V -= g.N * .007
        M.add(g, "glass_body")
    # ---- window rubbers with a bright filler strip
    for poly, pl, mir in ((WSC, wsp, 0), (WREAR, rear, 0), (WDOOR, side, 1), (WQTR, side, 1)):
        g = gasket(poly, pl, B, .021, .0065)
        c = gasket(poly, pl, B, .007, .0045, lift=.0042)
        r = gasket(offset2(poly, -.006), pl, B, .012, .012, lift=-.012)
        M.add([both(x) if mir else x for x in (g, r)], "rubber")
        M.add(both(c) if mir else c, "metal_chrome")
    # sliding side windows: vertical divider and catch
    for y0 in (-.12,):
        z = np.linspace(.946, 1.19, 6)
        P = B.side(np.full_like(z, y0), z)
        N = B.normal(P)
        M.add(both(strip(P - N * .003, N, .014, .008)), "metal_alu")
    # ---- roof gutter
    # follow the paint break all the way round: march around the greenhouse by angle
    t = np.linspace(-np.pi, np.pi, 140, endpoint=False)
    O = np.stack([np.zeros_like(t), np.full_like(t, .28), np.full_like(t, 1.2)], 1)
    P = []
    for a in t:
        d = A([np.sin(a), -np.cos(a), 0])
        lo, hi = 0., 1.4
        for _ in range(30):
            m = (lo + hi) / 2
            q = A([0, .28, 0]) + d * m
            q[2] = GUT(q[1])
            lo, hi = (m, hi) if f(*q) < 0 else (lo, m)
        P.append(q)
    P = A(P)
    N = B.normal(P)
    nh = unit(N * [1, 1, .25])
    M.add(sweep(P, [(-.007, -.004), (.004, -.004), (.004, .012), (.0065, .017), (.0035, .019), (-.001, .015), (-.007, .003)], up=nh, closed=True, smooth=50), "metal_chrome")
    # ---- body seams: the external welded flanges
    for y0, z0, y1, z1 in ((-.742, .912, -.735, .20), (1.268, .93, 1.325, .24)):
        k = np.linspace(0, 1, 26)
        yy, zz = y0 + (y1 - y0) * k + (.018 * np.sin(k * np.pi) if y0 > 0 else 0), z0 + (z1 - z0) * k
        P = B.side(yy, zz)
        N = B.normal(P)
        P = simplify_path(P, .0006)
        N = B.normal(P)
        M.add(both(sweep(P - N * .003, [(-.0035, 0), (.0035, 0), (.0028, .0105), (-.0028, .0105)], up=N, smooth=30)), "paint_body")
    # sill finisher
    yy = np.linspace(-.70, .72, 12)
    P = B.side(yy, np.full_like(yy, .212))
    M.add(both(strip(P, B.normal(P), .020, .008)), "metal_chrome")
    # wheel-arch chrome lips
    for wy, zc, r in ((WF, .262, .2925), (WR, .255, .2875)):
        a = np.radians(np.linspace(-6, 186, 40))
        P = B.side(wy + r * np.cos(a), zc + r * np.sin(a))
        M.add(both(strip(P, B.normal(P), .013, .006)), "metal_chrome")
        M.add(both(arch_liner(0, wy, zc, r + .004, .42, .688)), "trim", c="#080808")
    # ---- grille: dark mouth, bright horizontal slats, moustache surround
    g = simplify(mirror_half(s.region("grille")), .001)
    g.V[:, 1] += .045
    M.add(g, "trim", c="#050506")
    zs = np.linspace(.520, .704, 10)
    for i, z in enumerate(zs):
        from shapely.geometry import Polygon, LineString
        ln = Polygon(GRILLE).intersection(LineString([(-1, z), (1, z)]))
        x0, x1 = ln.bounds[0] + .004, ln.bounds[2] - .004
        x = np.linspace(x0, x1, 57)
        zz = z + .0042 * np.cos(x * 2 * np.pi / .071)
        P = B.front(x, zz)
        P[:, 1] += .010
        M.add(sweep(P, [(.0055, -.006), (.004, .004), (-.004, .004), (-.0055, -.006)], up=(0, -1, .0), prof_closed=False, smooth=70), "metal_chrome")
    for x in np.linspace(-.27, .27, 7):
        z = np.linspace(.507, .717, 5)
        P = B.front(np.full_like(z, x), z)
        P[:, 1] += .018
        M.add(tube(P, .0035, 5), "metal_alu")
    M.add(gasket(GRILLE, front, B, .024, .011), "metal_chrome")
    # moustache whiskers running out under the lamps
    x = np.linspace(.335, .615, 12)
    P = B.front(x, .497 - .035 * ((x - .335) / .28) ** 1.4)
    M.add(both(strip(P, B.normal(P), .020, .009)), "metal_chrome")
    # ---- lamps
    hp = B.front(.492, .640)
    for sg in (1, -1):
        headlamp(M, (sg * .492, hp[1] - .003, .640), .083, .016, tilt=0)
        q = B.front(.500, .478)
        M.add(dome(.029, .016, 18, 4).move(sg * .500, q[1] - .004, .478), "emit_indicator")
        M.add(fixout(lathe([(.029, 0), (.034, -.004), (.036, .02)], 18, "y"), 1).move(sg * .500, q[1] - .002, .478), "metal_chrome")
        # oval rear lamp: amber over red over brake
        c = B.rear(.552, .605)
        n = B.normal(c)
        nn = unit(n * [1, 1, 0])
        sd = unit(np.cross((0, 0, 1), nn))
        ov = circle(.036, 20, .074)
        top, bot = ov[ov[:, 1] > .022], ov[ov[:, 1] < -.004]

        def part(zlo, zhi, mt):
            from shapely.geometry import Polygon, box
            p = A(Polygon(circle(.034, 28, .071)).intersection(box(-1, zlo, 1, zhi)).exterior.coords)[:-1]
            g = extrude(p, .022, nn, sd, c + nn * .004, .007)
            M.add(g if sg > 0 else g.mx(), mt)
        part(.026, .08, "emit_indicator")
        part(-.022, .025, "emit_brake")
        part(-.08, -.023, "emit_tail")
        g = extrude(ov * 1.10, .010, nn, sd, c - nn * .004, .004)
        M.add(g if sg > 0 else g.mx(), "metal_chrome")
        M.empty("light_head_" + "LR"[sg < 0], (sg * .492, hp[1] - .03, .640))
        M.empty("light_tail_" + "LR"[sg < 0], (sg * .552, c[1] + .03, .59))
    # ---- bumpers: a rolled blade standing off the body
    cb = [(-.044, -.010), (-.040, .004), (-.024, .0125), (0, .0155), (.024, .0125), (.040, .004), (.044, -.010), (.036, -.006), (0, .006), (-.036, -.006)]
    for fr in (1, 0):
        x = np.linspace(-.655, .655, 40)
        z = .372 if fr else .392
        q = (B.front if fr else B.rear)(np.clip(x, -.60, .60), z)
        yy = q[:, 1]
        sgn = -1 if fr else 1
        yy = np.array([np.interp(v, np.linspace(-.6, .6, 60), (B.front if fr else B.rear)(np.linspace(-.6, .6, 60), z)[:, 1]) for v in np.clip(x, -.6, .6)])
        wrap = np.clip((np.abs(x) - .57) / .085, 0, 1) ** 2 * .10
        P = np.stack([x, yy + sgn * .045 - sgn * wrap, np.full_like(x, z)], 1)
        P = simplify_path(P, .0006)
        M.add(sweep(P, cb, up=(0, sgn, .001), smooth=50), "metal_chrome")
        for sg in (-1, 1):
            xo = sg * .335
            yb = float(np.interp(xo, P[:, 0], P[:, 1]))
            o = rbox(.040, .046, .150, .018, 2)
            o.V[:, 0] *= 1 - .30 * (np.abs(o.V[:, 2]) / .075) ** 2
            o.V[:, 1] *= 1 - .25 * (o.V[:, 2] / .075) ** 2
            renormal(o, 60)
            M.add(o.move(xo, yb + sgn * .018, z + .004), "metal_chrome")
            M.add(rbox(.03, .06, .03, .005, at=(xo, yb - sgn * .03, z)), "trim", c="#0c0c0c")
    # ---- plates
    ims = {"plate_f": tex.plate("CDL 625B"), "plate_r": tex.plate("CDL 625B", True), "dial": tex.dial("MPH", 9, 90, 256), "dial2": tex.dial("AMPS", 2, 60, 128, needle=.5),
           "dial3": tex.dial("OIL", 2, 100, 128, needle=.55), "badge": badge()}
    at, uv = tex.atlas(ims, 512)
    pf = B.front(0, .275)
    pr = B.rear(0, .640)
    nr = B.normal(pr)
    lean = np.degrees(np.arctan2(nr[2], nr[1]))
    plates(M, ((0, pf[1] - .028, .283), 0), ((0, pr[1] + .016, .640), lean), uv, .50, .108)
    M.add(rbox(.10, .035, .022, .008, at=(0, pr[1] + .020, .712)), "metal_chrome")
    # boot handle, badge, hinges, door furniture
    q = B.rear(0, .775)
    M.add(place(rbox(.115, .022, .018, .008), q + [0, .014, 0], 0, 0), "metal_chrome")
    for x in (-.26, .26):
        q = B.rear(x, .462)
        M.add(rbox(.05, .016, .03, .006, at=q + [0, .006, 0]), "metal_chrome")
    q = B.front(0, .757)
    M.add(extrude(rpoly([(-.062, .012), (-.022, .016), (0, .020), (.022, .016), (.062, .012), (.050, -.004), (.018, -.014), (0, -.018), (-.018, -.014), (-.050, -.004)], .003, 2), .008, (0, -1, .12), (1, 0, 0), q + [0, -.001, .002], .002), "metal_chrome")
    for sg in (1, -1):
        q = B.side(.232, .800, sg)
        h = rbox(.013, .100, .014, .006, at=(.028, -.022, 0))
        h = merge([h, lathe([(.016, 0), (.016, .010), (.010, .014), (.008, .03), (0, .032)], 12, "x", smooth=40)])
        M.add((h if sg > 0 else h.mx()).move(q), "metal_chrome")
        for z in (.40, .77):
            q = B.side(-.672, z, sg)
            M.add(rbox(.016, .055, .030, .006, at=q + [sg * .004, 0, 0]), "paint_body")
        # wing mirrors
        q = B.top(sg * .545, -.985)
        st = tube(catmull([q - [0, 0, .01], q + [sg * .012, .004, .05], q + [sg * .035, .010, .085]], 5), .0045, 6)
        c = fixout(lathe([(.0, -.032), (.022, -.028), (.040, -.014), (.047, 0), (.048, .004)], 20, "y", smooth=80), 1)
        c.N = unit(np.stack([c.V[:, 0], np.full(len(c.V), -.02), c.V[:, 2]], 1))
        c = fix(c)
        M.add([st, c.move(q + [sg * .048, .010, .098])], "metal_chrome")
        gl = lathe([(0, .004), (.046, .004)], 20, "y")
        gl.N[:] = (0, 1, 0)
        M.add(fix(gl).move(q + [sg * .048, .010, .098]), "metal_alu")
    # filler cap, exhaust, wipers
    q = B.side(1.335, .775)
    n = B.normal(q)
    cap = lathe([(.030, 0), (.034, .006), (.034, .018), (.028, .024), (0, .026)], 20, "x", smooth=40)
    M.add(cap.rot("z", np.degrees(np.arctan2(n[1], n[0]))).move(q), "metal_chrome")
    M.add(tube([(.16, 1.2, .20), (.16, 1.50, .20)], .017, 12, caps=False), "metal_chrome")
    M.add(tube([(.16, 1.2, .20), (.16, 1.49, .20)], .014, 12).flip(), "trim", c="#030303")
    for x0 in (.10, -.34):
        p0 = B.top(x0, -.852)
        a, b = B.front(x0 + .06, .985, y0=-1.1), B.front(x0 + .36, 1.075, y0=-1.1)
        k = np.linspace(0, 1, 8)[:, None]
        bl = B.front((a * (1 - k) + b * k)[:, 0], (a * (1 - k) + b * k)[:, 2], y0=-1.1)
        bl += B.normal(bl) * .010
        M.add(sweep(bl, [(-.004, -.008), (.004, -.008), (.002, .005), (-.002, .005)], up=B.normal(bl)), "rubber")
        mid = bl[4] + B.normal(bl[4]) * .010
        M.add([tube(catmull([p0 + [0, 0, .015], p0 * .5 + mid * .5 + [0, -.018, .012], mid], 5), .0035, 6), fixout(lathe([(.012, -.01), (.012, .014), (.006, .020), (0, .021)], 12, "z"), 2).move(p0)], "metal_chrome")
    wheels(M)
    interior(M, uv, s)
    # ---- roof rack and tree
    zr = 1.425
    feet = []
    for y0 in (-.18, .30, .78):
        P = []
        for sg in (-1, 1):
            z0 = GUT(y0) + .012
            q = B.side(y0, z0, sg)
            feet.append(rbox(.022, .05, .045, .008, at=(q[0] + sg * .010, y0, z0 + .010)))
            feet.append(tube(fillet_path([(q[0] + sg * .010, y0, z0 + .02), (q[0] - sg * .015, y0, zr), (q[0] - sg * .1, y0, zr)], .03, 5), .009, 8))
        feet.append(tube([(-.52, y0, zr), (.52, y0, zr)], .009, 8))
    loop = fillet_path([(0, -.26, zr + .045), (.49, -.26, zr + .045), (.49, .86, zr + .045), (-.49, .86, zr + .045), (-.49, -.26, zr + .045), (0, -.26, zr + .045)], .06, 6)[:-1]
    feet.append(tube(loop, .009, 8, closed=True))
    for y0 in (-.18, .30, .78):
        for sg in (-1, 1):
            feet.append(tube([(sg * .49, y0, zr), (sg * .49, y0, zr + .045)], .006, 6))
    M.add(feet, "metal_chrome")
    for x in np.linspace(-.36, .36, 6):
        M.add(rbox(.055, 1.06, .014, .004, at=(x, .30, zr + .016)), "trim", c="#8a6238")
    fo, net, trunk = tree()
    pos = (.02, -.62, zr + .245)
    M.add(fo.move(pos), "trim")
    M.add(net.move(pos), "trim", c="#c9c4b2")
    M.add(trunk.move(pos), "trim", c="#6d4b2c")
    rad = prof([(-.02, .10), (.10, .60), (.35, 1.0), (.8, .92), (1.3, .62), (1.75, .24), (1.98, .03)], .06)
    for y0 in (-.10, .42, .80):
        r = .27 * float(rad(y0 + .62)) * 1.03
        a = np.radians(np.linspace(-20, 200, 20))
        arc = np.stack([.02 + 1.06 * r * np.cos(a), np.full(20, y0), zr + .245 + r * np.sin(a)], 1)
        P = np.r_[[(.49, y0 + .02, zr + .045)], arc, [(-.49, y0 - .02, zr + .045)]]
        M.add(tube(P, .0045, 6), "trim", c="#a5262a")

    def far(level, put):
        """rack and tree for the low levels of detail"""
        bar = lambda w, l, h, at: extrude([(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)], h, (0, 0, 1), (1, 0, 0), at)
        put(bar(.98, 1.12, .035, (0, .30, zr + .01)), ("trim", "#6e6152"))
        for y0 in (-.18, .78):
            for sg in (-1, 1):
                put(bar(.03, .05, .17, (sg * .50, y0, zr - .15)), ("trim", "#8d9092"))
        if level == 2:
            t = lathe([(.27 * float(rad(v)), v) for v in (.0, .12, .4, 1.1, 1.98)], 6, "y", smooth=80)
            put(t.move(pos), ("trim", "#1c4226"))
    M.lod_extra = far
    fol, bl = wreath(.105, .032, 170, bulbs=10)
    q = B.front(0, .60)
    M.add(fol.move(0, q[1] - .022, .612), "trim")
    M.add(bl.move(0, q[1] - .022, .612), "emit_fairy")
    M.info = dict(length=3.05, width=1.41, height=1.35, wheelbase=WR - WF, track=2 * TRK, wheelRadius=RT, steeringAxis=[0, 0, 1])
    return M, {"trim_print": at, "emit_dial": (at, at), "emit_head": tex.head_lens()}


def badge():
    from PIL import Image
    return Image.new("RGB", (16, 16), (150, 20, 24))


def wheels(M):
    ty = tyre(RT, .138, .137, 40, 2)
    rm = rim_steel(.137, .11, .052, 32, .030)
    cap = hubcap(.066, .022, .026, 24)
    dr = brake(.12, -.01)
    for nm, x, y in (("FL", TRK, WF), ("FR", -TRK, WF), ("RL", TRK - .02, WR), ("RR", -TRK + .02, WR)):
        M.node("wheel_" + nm, (x, y, RT))
        fl = (lambda g: g) if x > 0 else (lambda g: g.copy().rot("z", 180))
        M.add(fl(ty), "rubber", "wheel_" + nm)
        M.add(fl(rm), "paint_roof", "wheel_" + nm)
        M.add(fl(cap), "metal_chrome", "wheel_" + nm)
        M.add(fl(fixout(lathe([(.137, .046), (.1395, .053), (.133, .056), (.128, .050)], 40, "x", smooth=60), 0)), "metal_chrome", "wheel_" + nm)
        M.add(fl(dr), "trim", "wheel_" + nm, "#141414")


def interior(M, uv, s):
    B = BODY
    I = "interior"
    cuts = [lambda P: np.where((P[:, 0] > .25), sd_poly(P[:, 1], P[:, 2], offset2(WDOOR, .004)), .5), lambda P: np.where(P[:, 0] > .25, sd_poly(P[:, 1], P[:, 2], offset2(WQTR, .004)), .5),
            pfront(offset2(WSC, .004), lambda P: (P[:, 1] < -.2) & (P[:, 2] > .9)), pfront(offset2(WREAR, .004), lambda P: (P[:, 1] > .8) & (P[:, 2] > .9))]
    g = inner_skin(B, .030, cuts, .235, extra=lambda P: np.maximum(P[:, 2] - .905, np.minimum(P[:, 1] + .78, 1.16 - P[:, 1])))
    c = np.where((g.V[:, 2] > .925)[:, None], lin("#cfc8b4"), lin("#173524"))
    g.C = c
    M.add(g, "trim", I)
    # floor, tunnel, bulkheads
    M.add([rbox(1.20, 1.95, .02, .005, at=(0, .20, .235)), rbox(.20, 1.55, .10, .03, 2, at=(0, .0, .27))], "trim", I, "#1d1c1b")
    M.add(rbox(1.24, .03, .60, .01, at=(0, -.79, .55)), "trim", I, "#141414")
    # seats
    red = "#7a1f22"
    pipe = "#d8cfb8"
    for x in (-.31, .31):
        M.add([cushion(.45, .46, .13, .05, 2, (x, .00, .42)), cushion(.44, .13, .50, .055, 2).rot("x", -14).move(x, .26, .68)], "trim_gloss", I, red)
        for k in np.linspace(-.13, .13, 4):
            M.add([tube([(x + k, -.19, .488), (x + k, .17, .490)], .0045, 5)], "trim_gloss", I, "#571417")
        M.add(tube(fillet_path([(x - .19, -.20, .24), (x - .19, -.20, .36), (x + .19, -.20, .36), (x + .19, -.20, .24)], .04), .010, 6), "metal_chrome", I)
    M.add([cushion(1.02, .42, .14, .05, 2, (0, .80, .46)), cushion(1.02, .13, .44, .055, 2).rot("x", -18).move(0, 1.05, .72)], "trim_gloss", I, red)
    x = np.linspace(-.58, .58, 13)
    M.add(extrude(np.r_[np.stack([x, 1.195 - .10 * np.abs(x / .6) ** 2.4], 1), [(.58, .94), (-.58, .94)]], .016, at=(0, 0, .905), bevel=.004), "trim", I, "#1b1b1a")
    M.add(extrude(np.r_[np.stack([x, -.785 + .085 * np.abs(x / .6) ** 2.2], 1), [(.58, -.64), (-.58, -.64)]], .035, at=(0, 0, .885), bevel=.010), "trim", I, "#171717")
    # parcel-shelf dash with the central clock
    M.add([rbox(1.22, .26, .018, .006, at=(0, -.63, .70))], "trim", I, "#171717")
    M.add(rbox(1.22, .016, .035, .007, at=(0, -.50, .705)), "metal_chrome", I)
    M.add(rbox(1.22, .02, .19, .006, at=(0, -.755, .80)), "trim", I, "#16331f")
    pod = extrude(rpoly([(-.20, -.075), (.20, -.075), (.20, .055), (.09, .095), (-.09, .095), (-.20, .055)], [.03, .03, .03, .05, .05, .03]), .10, (0, 1, .12), (1, 0, 0), (0, -.745, .815), .012)
    M.add(pod, "trim_gloss", I, "#121212")

    def gauge(x, z, r, k):
        n = 32
        d = dome(r, .001, n, 1, "y", 1)
        d.UV = np.stack([.5 - d.V[:, 0] / (2 * r), .5 - d.V[:, 2] / (2 * r)], 1)
        u = uv[k]
        d.UV = np.stack([u[0] + (u[2] - u[0]) * d.UV[:, 0], u[1] + (u[3] - u[1]) * d.UV[:, 1]], 1)
        M.add(d.rot("x", 7).move(x, -.638, z), "emit_dial", I)
        M.add(ring_torus(r * 1.04, .005, 32, 8, "y").rot("x", 7).move(x, -.634, z), "metal_chrome", I)
    gauge(0, .832, .070, "dial")
    gauge(-.128, .815, .036, "dial2")
    gauge(.128, .815, .036, "dial3")
    for k in range(4):
        M.add(tube([(-.045 + .03 * k, -.66, .752), (-.045 + .03 * k, -.615, .748)], .005, 6), "metal_chrome", I)
    # steering
    tilt_node(M, "steering_wheel", (-.31, -.415, .775), 32)
    a, b, c = steering(.192, .0095, (0, 180), .045, .038)
    M.add(a, "trim_gloss", "steering_wheel", "#0d0d0d")
    M.add(b, "metal_chrome", "steering_wheel")
    M.add(c, "trim_gloss", "steering_wheel", "#101010")
    d = A([0, np.sin(np.radians(32)), np.cos(np.radians(32))])
    p = A([-.31, -.415, .775])
    M.add(tube([p - d * .06, p - d * .42], .020, 10), "trim_gloss", I, "#101010")
    M.add(tube([p - d * .10, p - d * .10 + [.15, -.01, .02]], .005, 6), "metal_chrome", I)
    # gear lever, handbrake, pedals, mirror, door bins
    M.add(tube(catmull([(0, -.50, .30), (0, -.32, .42), (0, -.18, .60)], 5), .006, 6), "metal_chrome", I)
    M.add([ball(.022, (0, -.175, .61), 12, 8)], "trim_gloss", I, "#0a0a0a")
    M.add(tube(catmull([(0.03, .16, .31), (.03, .05, .37), (.03, -.04, .41)], 4), .010, 6), "metal_chrome", I)
    for x in (-.42, -.34, -.24):
        M.add(rbox(.05, .012, .06, .004, at=(x, -.70, .36)), "rubber", I)
    M.add([rbox(.20, .022, .055, .01, 2, at=(0, -.385, 1.175))], "trim_gloss", I, "#141414")
    M.add(quad((0, -.372, 1.175), (-1, 0, 0), (0, 0, 1), .185, .042, (0, 0, 1, 1)), "metal_chrome", I)
    M.add(tube([(0, -.39, 1.19), (0, -.40, 1.255)], .005, 6), "metal_chrome", I)
    for sg in (1, -1):
        M.add(rbox(.05, .80, .11, .02, 1, at=(sg * .625, -.16, .36)), "trim", I, "#12281b")
        q = tube([(sg * .655, -.50, .84), (sg * .655, .20, .84)], .008, 6)
        M.add(q, "metal_chrome", I)
        M.add(rbox(.16, .02, .10, .02, 1, at=(sg * .33, -.38, 1.215)), "trim", I, "#cfc8b4")
    M.add(rbox(.09, .05, .022, .008, 2, at=(0, .25, 1.296)), "emit_interior", I)
    M.empty("cam_driver", (-.31, .10, 1.115))
    M.empty("cam_passenger", (.31, .12, 1.105))
    M.empty("door", (-1.05, -.05, 0))
    M.empty("seat_driver", (-.31, .02, .50))
    M.empty("seat_passenger_1", (.31, .02, .50))
    M.empty("seat_passenger_2", (-.28, .82, .54))
    M.empty("seat_passenger_3", (.28, .82, .54))


if __name__ == "__main__":
    import time
    t = time.time()
    out = sys.argv[1]
    M, tx = build()
    print({n: M.tris(n) for n in M.nodes}, M.tris(), round(time.time() - t, 1))
    M.bake_ao()
    M.write(out, tx)
    print("done", round(time.time() - t, 1))
