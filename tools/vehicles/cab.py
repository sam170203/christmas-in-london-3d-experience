"""Black London taxi: proud rounded bonnet, upright grille, tall greenhouse, amber roof sign."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from PIL import Image, ImageDraw
from vlib.geo import *
from vlib.sdf import *
from vlib.kit import *
from vlib.model import Model, lin
from vlib import tex

WF, WR, TRK, RT = -1.490, 1.396, .748, .336
T = prof([(-2.35, .865), (-2.12, .925), (-1.8, .985), (-1.4, 1.035), (-1.02, 1.068), (0, 1.066), (1.3, 1.062), (1.75, 1.045), (2.05, .99), (2.35, .90)], .09)
W = prof([(-2.35, .745), (-2.05, .820), (-1.6, .872), (-1.0, .886), (0, .888), (1.2, .886), (1.7, .866), (2.05, .812), (2.35, .72)], .12)
S = prof([(.10, -.085), (.22, -.045), (.36, -.012), (.52, 0), (.72, 0), (.88, -.010), (1.0, -.026), (1.12, -.050)], .04)
YF = prof([(.15, -2.105), (.28, -2.150), (.45, -2.170), (.62, -2.165), (.82, -2.145), (.95, -2.10), (1.1, -2.0)], .05)
YR = prof([(.15, 2.10), (.30, 2.165), (.50, 2.185), (.72, 2.180), (.90, 2.130), (1.04, 2.04), (1.2, 1.94)], .05)
BOT = prof([(-2.3, .27), (-1.9, .225), (-1.1, .205), (1.0, .205), (1.8, .25), (2.3, .31)], .10)
ROOF = prof([(-1.1, 1.50), (-.70, 1.655), (-.35, 1.748), (.05, 1.798), (.5, 1.812), (.95, 1.795), (1.35, 1.735), (1.75, 1.63), (2.0, 1.55)], .12)
GHW = prof([(.95, .862), (1.08, .842), (1.25, .806), (1.45, .752), (1.62, .694), (1.80, .620)], .06)
GPL = prof([(-1.2, -.075), (-.7, -.020), (-.1, 0), (.7, -.002), (1.2, -.020), (1.6, -.060), (2.0, -.125)], .12)


def f(x, y, z):
    ax = np.abs(x)
    q = ax / .83
    nose = sstep(-y, .95, 1.55)
    hump = (.050 * (1 - sstep(ax, .40, .535)) - .012 * bump(ax, .535, .035) + .016 * bump(ax, .70, .10)) * nose
    top = z - (T(y) - .040 * q ** 2.4 + hump - .018 * nose)
    side = ax - (W(y) + S(z))
    prow = .045 * (1 - sstep(ax, .33, .50)) * sstep(z, .50, .60)          # grille stands forward of the wings
    fr = (YF(z) + .20 * q ** 2.8 - prow) - y
    rr = y - (YR(z) - .19 * q ** 2.8)
    d = smax(side, top, .10)
    d = smax(d, fr, .105)
    d = smax(d, rr, .10)
    d = smax(d, BOT(y) - z, .05)
    # round lamp nacelles
    r = np.hypot(ax - .640, z - .785)
    cowl = smax(r - .132, smax(-2.112 + .02 - y, y + 1.7, .02), .035)
    d = smin(d, cowl, .055)
    for wy in (WF, WR):
        r = np.hypot(y - wy, z - RT)
        d = d - .016 * bump(r, .402, .040) * sstep(ax, .66, .80)
    ws = (-1.075 + (z - 1.05) * .70 + .16 * (ax / .75) ** 2.4) - y
    rw = y - (1.965 - (z - 1.05) * .52 - .17 * (ax / .72) ** 2.6)
    rf = z - (ROOF(y) - .070 * (ax / .66) ** 2.3)
    g = smax(ax - (GHW(z) + GPL(y)), rf, .095)
    g = smax(g, ws, .065)
    g = smax(g, rw, .105)
    g = smax(g, .8 - z, .02)
    return smin(d, g, .030)


B = BODY = Body(f, (-1.0, -2.36, .12), (1.0, 2.36, 1.90), .015)
AF, AR = (WF, RT + .004, .393), (WR, RT - .004, .388)
DF = rpoly([(-1.020, .300), (-.012, .300), (-.012, 1.10), (.012, 1.655), (-.505, 1.640), (-.700, 1.455), (-1.000, 1.09)], [.06, .05, 0, .05, .10, .12, .05])
DR = rpoly([(-.012, .300), (.935, .300), (1.030, .74), (1.030, 1.10), (.985, 1.655), (.012, 1.655), (-.012, 1.10)], [.05, .06, .2, 0, .07, .05, 0])
WD1 = rpoly([(-.905, 1.118), (-.062, 1.112), (-.050, 1.592), (-.480, 1.580), (-.640, 1.438)], [.03, .03, .05, .10, .10])
WD2 = rpoly([(.062, 1.112), (.975, 1.112), (.938, 1.592), (.070, 1.600)], [.03, .03, .06, .05])
WQ = rpoly([(1.085, 1.118), (1.560, 1.135), (1.440, 1.500), (1.300, 1.560), (1.055, 1.580)], [.03, .08, .12, .10, .05])
WSC = rpoly([(-.700, 1.128), (.700, 1.128), (.575, 1.620), (-.575, 1.620)], [.07, .07, .09, .09])
WRE = rpoly([(-.590, 1.150), (.590, 1.150), (.500, 1.555), (-.500, 1.555)], [.08, .08, .10, .10])
BONN = rpoly([(-.500, -2.6), (.500, -2.6), (.535, -1.9), (.560, -1.120), (-.560, -1.120), (-.535, -1.9)], [0, 0, .1, .07, .07, .1])
BOOT = rpoly([(-.560, .470), (.560, .470), (.600, .80), (.575, 1.035), (-.575, 1.035), (-.600, .80)], [.06, .06, .1, .07, .07, .1])
LAMP = rpoly([(.690, .625), (.800, .625), (.792, .965), (.675, .965)], .04)
GRI = rpoly([(-.300, .585), (.300, .585), (.335, .80), (.318, .938), (-.318, .938), (-.335, .80)], [.07, .07, .12, .075, .075, .12])
BUMF = prof([(-1.2, .505), (0, .505), (1.2, .505)], .05)


def shell():
    s = Shell(BODY)
    s.cut("void", lambda P: np.minimum(*[np.where(P[:, 0] > .55, np.hypot(P[:, 1] - y, P[:, 2] - z) - r, .5) for y, z, r in (AF, AR)]))
    s.cut("ws", pfront(WSC, lambda P: (P[:, 1] < -.2) & (P[:, 2] > 1.05)))
    s.cut("rw", pfront(WRE, lambda P: (P[:, 1] > 1.2) & (P[:, 2] > 1.05)))
    s.cut("w1", pside(WD1)).cut("w2", pside(WD2)).cut("w3", pside(WQ))
    for nm, a, b in (("tail", .055, .2), ("brake", -.048, .055), ("ind", -.108, -.048), ("rev", -.2, -.108)):
        s.cut(nm, lambda P: np.where((P[:, 1] > 1.6) & (P[:, 0] > .3), np.maximum(np.maximum(sd_poly(P[:, 0], P[:, 2], LAMP), a + .795 - P[:, 2]), P[:, 2] - b - .795), .5), "body")
    s.cut("bumper", lambda P: np.where(np.abs(P[:, 1]) > 1.75, P[:, 2] - .508, .5), "body")
    s.cut("grille", pfront(GRI, lambda P: P[:, 1] < -1.8), "body")
    s.cut("d1", pside(DF, .5), "body").cut("d2", pside(DR, .5), "body")
    s.cut("bonnet", ptop(BONN, lambda P: (P[:, 1] < -.8) & (P[:, 2] > .952)), "body")
    s.cut("boot", pfront(BOOT, lambda P: P[:, 1] > 1.6), "body")
    s.cut("under", lambda P: P[:, 2] - BOT(P[:, 1]) - .015, ["body", "bumper"])
    return s


def taxi_sign():
    w, h = 384, 96
    im = Image.new("RGB", (w, h), (255, 176, 30))
    d = ImageDraw.Draw(im)
    f_ = tex.fit(d, "TAXI", "cabin", 700, w * .72, h * .74, 14)
    tex.text(d, (w / 2, h * .52), "TAXI", f_, (22, 8, 0), sp=14)
    y, x = np.mgrid[0:h, 0:w]
    g = .72 + .28 * np.exp(-((x - w / 2) / (w * .42)) ** 2) * np.exp(-((y - h / 2) / (h * .6)) ** 2)
    e = Image.fromarray((np.asarray(im, float) * g[..., None]).astype(np.uint8))
    return im, e


def licence():
    im = Image.new("RGB", (220, 150), (236, 236, 230))
    d = ImageDraw.Draw(im)
    d.rectangle([3, 3, 216, 146], outline=(20, 60, 40), width=4)
    f_ = tex.font("cabin-condensed", 25, 600)
    tex.text(d, (110, 28), "LICENSED TAXI", f_, (20, 60, 40))
    tex.text(d, (110, 78), "4127", tex.font("cabin", 58, 700), (20, 20, 20))
    tex.text(d, (110, 124), "TO CARRY 5 PERSONS", tex.font("cabin-condensed", 19, 600), (20, 60, 40))
    return im


def fare():
    im = Image.new("RGB", (160, 64), (6, 6, 8))
    d = ImageDraw.Draw(im)
    tex.text(d, (80, 34), "FARE  3.80", tex.font("cabin-condensed", 34, 700), (255, 60, 30))
    return im


def build():
    M = Model("cab", dict(paint_body=dict(c="#0a0a0c", r=.14), trim_print=dict(c=(1, 1, 1), r=.35), emit_meter=dict(c=(.1, .1, .1), m=0, r=.3, e=(1, 1, 1), s=2.5)))
    s = M.shell = shell()
    M.B = BODY
    side, front, rear = (lambda y, z: B.side(y, z)), (lambda x, z: B.front(x, z)), (lambda x, z: B.rear(x, z))
    wsp = lambda x, z: B.front(x, z, y0=-1.5)
    for n in ("body", "d1", "d2", "bonnet", "boot"):
        M.add(s.panel(n), "paint_body")
    M.add(s.panel("bumper", gap=.006), "trim", c="#17181a")
    M.add(s.panel("under", tol=.004, lips=False), "trim", c="#0b0b0c")
    panes(M, s, ("ws", "rw", "w1", "w2", "w3"))
    for poly, pl, mir in ((WSC, wsp, 0), (WRE, rear, 0), (WD1, side, 1), (WD2, side, 1), (WQ, side, 1)):
        glaze(M, B, poly, pl, mir, bright=0, rub=.024)
    # bright waist moulding under the glass
    yy = np.linspace(-1.03, 1.58, 60)
    P = side(yy, np.full_like(yy, 1.092))
    M.add(both(strip(P, B.normal(P), .014, .008, tol=.0008)), "metal_chrome")
    for zz, a, b, w in ((.60, -1.02, .93, .042),):
        yy = np.linspace(a, b, 30)
        P = side(yy, np.full_like(yy, zz))
        M.add(both(strip(P, B.normal(P), w, .012)), "trim", c="#131416")
    # quarter-light divider on the front door
    z = np.linspace(1.125, 1.475, 6)
    P = side(np.full_like(z, -.60), z)
    N = B.normal(P)
    M.add(both(strip(P - N * .003, N, .020, .010)), "trim_gloss", c="#0c0c0d")
    arches(M, B, (AF, AR), .52, .865)
    # ---- grille
    g = simplify(mirror_half(s.region("grille")), .001)
    g.V[:, 1] += .055
    M.add(g, "trim", c="#050506")
    from shapely.geometry import Polygon, LineString
    for z in np.linspace(.625, .905, 9):
        ln = Polygon(GRI).intersection(LineString([(-1, z), (1, z)])).bounds
        x = np.linspace(ln[0] + .005, ln[2] - .005, 15)
        P = front(x, np.full_like(x, z))
        P[:, 1] += .010
        M.add(sweep(P, [(.0085, -.014), (.006, .004), (-.006, .005), (-.0085, -.014)], up=(0, -1, 0), prof_closed=False, smooth=70), "metal_chrome")
    z = np.linspace(.590, .935, 8)
    P = front(np.zeros(8), z)
    P[:, 1] += .004
    M.add(strip(P, B.normal(P), .020, .010), "metal_chrome")
    M.add(gasket(GRI, front, B, .042, .020), "metal_chrome")
    M.add(gasket(offset2(GRI, -.012), front, B, .016, .02, lift=-.016), "metal_chrome")
    q = front(0, .962)
    M.add(extrude(circle(.034, 24, .022), .010, B.normal(q), (1, 0, 0), q - B.normal(q) * .003, .003), "metal_chrome")
    M.add(extrude(circle(.027, 24, .016), .003, B.normal(q), (1, 0, 0), q + B.normal(q) * .006, .001), "trim_gloss", c="#7c1420")
    # ---- lamps
    for sg in (1, -1):
        h = front(.640, .785)
        headlamp(M, (sg * .640, h[1] + .002, .785), .098, .014, lens_h=.03)
        q = front(.655, .612)
        n = B.normal(q)
        ya = np.degrees(np.arctan2(n[0], -n[1]))
        M.add(place(dome(.040, .02, 18, 4), (sg * q[0], q[1] - .002, q[2]), sg * ya), "emit_indicator")
        M.add(place(fixout(lathe([(.040, 0), (.046, -.005), (.049, .02)], 18, "y"), 1), (sg * q[0], q[1], q[2]), sg * ya), "metal_chrome")
        q = front(.560, .395)
        M.add(dome(.046, .012, 18, 3).move(sg * .560, q[1] - .001, .395), "glass_lamp")
        M.add(dome(.046, .001, 18, 1).move(sg * .560, q[1] + .003, .395), "metal_alu")
        M.add(fixout(lathe([(.046, -.004), (.056, -.007), (.060, .02)], 18, "y"), 1).move(sg * .560, q[1] + .001, .395), "trim_gloss", c="#0b0b0b")
        c = rear(.700, .770)
        M.empty("light_head_" + "LR"[sg < 0], (sg * .640, h[1] - .04, .785))
        M.empty("light_tail_" + "LR"[sg < 0], (sg * .700, c[1] + .04, .80))
    for nm, mt in (("tail", "emit_tail"), ("brake", "emit_brake"), ("ind", "emit_indicator"), ("rev", "emit_reverse")):
        g = s.panel(nm, gap=.002, edge=.003, depth=.006)
        g.V += g.N * .003
        M.add(g, mt)
    M.add(both(gasket(LAMP, rear, B, .015, .009)), "metal_chrome")
    # front lower intake
    x = np.linspace(-.34, .34, 9)
    for z in (.345, .385, .425):
        P = front(x, np.full_like(x, z))
        P[:, 1] -= .001
        M.add(strip(P, B.normal(P), .022, .006), "trim", c="#050505")
    # ---- plates, badges
    ims = {"plate_f": tex.plate("XM25 LDN"), "plate_r": tex.plate("XM25 LDN", True), "lic": licence(), "dial": tex.dial("MPH", 7, 140, 192), "dial2": tex.dial("RPM x100", 6, 60, 160, needle=.2)}
    at, uv = tex.atlas(ims, 512)
    pf, pr = front(0, .455), rear(0, .620)
    plates(M, ((0, pf[1] - .012, .470), 0), None, uv, .52, .112)
    nr = B.normal(pr)
    plates(M, None, ((0, pr[1] + .008, .620), np.degrees(np.arctan2(nr[2], nr[1]))), uv, .52, .112)
    M.add(rbox(.60, .030, .030, .010, at=(0, rear(0, .705)[1] + .008, .705)), "metal_chrome")
    q = rear(.42, .800)
    M.add(quad((q[0] - .0, q[1] + .008, .80), (-1, .20, 0), (0, 0, 1), .15, .102, uv["lic"]), "trim_print")
    # high level brake lamp
    q = rear(0, 1.605)
    M.add(rbox(.26, .03, .022, .008, at=q + [0, .004, 0]), "emit_brake")
    # ---- roof sign: moulded pod on the front of the roof
    q = B.top(0, -.40)
    pod = rbox(.50, .22, .150, .045, 3)
    pod.V[:, 0] *= 1 - .22 * np.clip(pod.V[:, 2] / .075, 0, 1) ** 2
    pod.V[:, 2] += .035 * np.where(pod.V[:, 1] > 0, -pod.V[:, 1] / .11, 0) * (pod.V[:, 2] > 0)
    renormal(pod, 60)
    zc = q[2] + .035
    M.add(pod.move(0, -.385, zc), "paint_body")
    M.add(extrude(rrect(-.205, -.040, .205, .046, .022), .012, (0, -1, .10), (1, 0, 0), (0, -.489, zc + .004), .004), "trim_gloss", c="#0a0a0a")
    M.add(quad((0, -.5025, zc + .008), (1, 0, 0), (0, .10, 1), .385, .072, (0, 0, 1, 1)), "emit_sign")
    # ---- mirrors, handles, wipers, aerial, exhaust
    for sg in (1, -1):
        q = B.side(-.86, 1.125, sg)
        m = rbox(.215, .10, .165, .045, 3)
        m.V[:, 1] -= .035 * (1 - (m.V[:, 0] / .11) ** 2) * (m.V[:, 1] < 0)
        renormal(m, 60)
        M.add(m.move(sg * .915, -.875, 1.185), "paint_body")
        M.add(rbox(.11, .05, .05, .018, 2, at=(q[0] + sg * .02, -.865, 1.130)), "trim_gloss", c="#0b0b0c")
        M.add(quad((sg * .915, -.8235, 1.185), (-1, 0, 0), (0, 0, 1), .175, .125, (0, 0, 1, 1)), "metal_chrome")
        for y0 in (-.105, .890):
            q = B.side(y0, .985, sg)
            M.add(rbox(.026, .150, .030, .012, 2, at=q + [sg * .016, 0, 0]), "metal_chrome")
            M.add(rbox(.006, .175, .055, .003, at=q + [sg * .001, 0, 0]), "trim", c="#0a0a0a")
    wiper(M, wsp, B, B.top(-.12, -1.10), (-.06, 1.155), (-.60, 1.20))
    wiper(M, wsp, B, B.top(.46, -1.03), (.52, 1.155), (.02, 1.19))
    M.add(tube([(.45, 1.9, .24), (.45, 2.13, .24)], .022, 12), "metal_alu")
    q = B.top(.30, 1.25)
    M.add(tube([q, q + [0, .12, .40]], .0025, 4), "trim", c="#111111")
    # ---- wheels: steel with a slotted silver trim
    ty = tyre(RT, .190, .205, 40, 2)
    rm = rim_alloy(.205, .082, 32, 9, .125, depth=.03, back=-.05)
    dark = brake(.198, .035, 28)
    put_wheels(M, [(ty, "rubber", None), (rm, "trim_gloss", "#b9bcc0"), (dark, "trim", "#101010"), (hubcap(.050, .066, .016, 20), "metal_chrome", None)], WF, WR, TRK, TRK, RT)
    interior(M, uv)
    M.info = dict(length=4.58, width=2.04, bodyWidth=1.78, height=1.90, wheelbase=WR - WF, track=2 * TRK, wheelRadius=RT, steeringAxis=[0, 0, 1])
    return M, {"trim_print": at, "emit_dial": (at, at), "emit_head": tex.head_lens(), "emit_sign": taxi_sign(), "emit_meter": (fare(), fare())}


def window_linings(M, I, c):
    """returns between glass and lining, and solid windscreen pillars: at lining depth the screen and door openings
    overlap, so the offset skin alone leaves no pillar between them"""
    wsp = lambda x, z: B.front(x, z, y0=-1.5)
    for w, pl, mir in ((WSC, wsp, 0), (WD1, lambda y, z: B.side(y, z), 1), (WD2, lambda y, z: B.side(y, z), 1)):
        q = simplify_path(np.c_[offset2(w, .004), 0 * w[:, 0]], .001, True)[:, :2]
        P = pl(q[:, 0], q[:, 1])
        N = B.normal(P)
        Po, Pi = P - N * .011, P - N * .042
        m = len(P)
        n = unit(np.cross(np.roll(Pi, -1, 0) - np.roll(Pi, 1, 0), Po - Pi))
        if ((Pi.mean(0) - Pi) * n).sum() < 0:
            n = -n
        i, j = np.arange(m), (np.arange(m) + 1) % m
        g = fix(Geo(np.r_[Pi, Po], np.r_[np.c_[i, j, m + j], np.c_[i, m + j, m + i]], np.r_[n, n]))
        M.add(both(g) if mir else g, "trim", I, c)
    z = np.linspace(1.09, 1.61, 12)
    a = wsp(.700 - (z - 1.128) * .254 + .001, z)
    d = B.side(np.interp(z, [1.09, 1.118, 1.438, 1.580, 1.61], [-.925, -.905, -.640, -.480, -.450]) + .001, z)
    na, nd = B.normal(a), B.normal(d)
    k = np.interp(z, [1.09, 1.40, 1.52, 1.61], [.043, .043, .038, .034])[:, None]      # sinks behind the roof lining at the top
    P, N = [a - na * .010], [unit(d - a) * -1]
    for u in np.linspace(0, 1, 7):
        q = B.project(a * (1 - u) + d * u, it=8)
        n = B.normal(q)
        P.append(q - n * k)
        N.append(-n)
    P.append(d - nd * .010), N.append(unit(d - a))
    M.add(both(fix(grid(np.stack(P), np.stack(N)))), "trim", I, c)


def interior(M, uv):
    I = "interior"
    cuts = [pside(offset2(p, .004)) for p in (WD1, WD2, WQ)] + [pfront(offset2(WSC, .004), lambda P: (P[:, 1] < -.2) & (P[:, 2] > 1.05)), pfront(offset2(WRE, .004), lambda P: (P[:, 1] > 1.2) & (P[:, 2] > 1.05))]
    g = inner_skin(B, .040, cuts, .30, h=.032, extra=lambda P: np.maximum(P[:, 2] - 1.035, np.minimum(P[:, 1] + 1.02, 1.80 - P[:, 1])))
    g.C = np.where((g.V[:, 2] > 1.09)[:, None], lin("#b9b5aa"), lin("#2b2d30"))
    M.add(g, "trim", I)
    window_linings(M, I, "#b9b5aa")
    M.add(rbox(1.60, 2.75, .02, .005, at=(0, .35, .315)), "trim", I, "#17181a")
    M.add(rbox(1.60, .04, .72, .01, at=(0, -1.02, .68)), "trim", I, "#111214")
    # dash: long shelf with a hooded binnacle on the right
    x = np.linspace(-.74, .74, 15)
    M.add(extrude(np.r_[np.stack([x, -1.045 + .16 * np.abs(x / .75) ** 2.4], 1), [(.74, -.72), (-.74, -.72)]], .05, at=(0, 0, 1.035), bevel=.02), "trim", I, "#1c1d20")
    M.add([rbox(1.50, .22, .20, .05, 3, at=(0, -.80, .955)), rbox(.42, .16, .10, .04, 3, at=(-.38, -.735, 1.075)), rbox(.34, .26, .46, .04, 3, at=(0, -.78, .66))], "trim", I, "#222428")
    dial_face(M, uv["dial"], (-.445, -.652, 1.045), .055, tilt=12)
    dial_face(M, uv["dial2"], (-.315, -.652, 1.045), .050, tilt=12)
    M.add(rbox(.19, .05, .085, .012, at=(0, -.690, 1.01)), "trim_gloss", I, "#0a0a0b")
    M.add(quad((0, -.6645, 1.01), (-1, 0, 0), (0, 0, 1), .16, .062, (0, 0, 1, 1)), "emit_meter", I)
    for x0 in (-.62, .20, .60):
        M.add(rbox(.13, .012, .07, .01, at=(x0, -.688, .985)), "trim_gloss", I, "#0c0c0d")
    for k in range(3):
        M.add(fixout(lathe([(.018, 0), (.016, .016), (0, .018)], 14, "y"), 1).move(-.06 + .06 * k, -.655, .80), "metal_alu", I)
    tilt_node(M, "steering_wheel", (-.38, -.500, 1.005), 58)
    a, b, c = steering(.200, .014, (0, 180, 270), .040, .065)
    M.add(a, "trim_gloss", "steering_wheel", "#101113")
    b.scale(1, 1, 1)
    M.add([b, c], "trim_gloss", "steering_wheel", "#17181a")
    d = A([0, np.sin(np.radians(58)), np.cos(np.radians(58))])
    p = A([-.38, -.500, 1.005])
    M.add(tube([p - d * .05, p - d * .30], .032, 12), "trim_gloss", I, "#121315")
    for sg in (-1, 1):
        M.add(tube([p - d * .07, p - d * .06 + [sg * .16, 0, .02]], .007, 6), "trim_gloss", I, "#101010")
    # driver's seat, luggage bay on the left, partition behind
    seat(M, -.38, -.18, .66, .50, .50, .60, 10, "#1b1c1f")
    M.add(rbox(.46, .44, .26, .04, 2, at=(-.38, -.18, .46)), "trim", I, "#141517")
    M.add(tube(catmull([(-.10, -.42, .34), (-.10, -.38, .55), (-.10, -.36, .72)], 4), .009, 6), "trim_gloss", I, "#0b0b0b")
    M.add(ball(.026, (-.10, -.36, .74), 12, 8), "trim_gloss", I, "#0b0b0b")
    M.add(rbox(.52, .60, .012, .004, at=(.42, -.45, .335)), "rubber", I)
    M.add(rbox(1.56, .045, .78, .015, at=(0, .165, .70)), "trim", I, "#26282b")
    M.add([rbox(1.44, .030, .030, .010, at=(0, .165, 1.60)), rbox(.03, .03, .54, .01, at=(.0, .165, 1.345)), rbox(1.56, .06, .03, .012, at=(0, .165, 1.095))], "trim", I, "#1b1c1e")
    M.add([quad((sg * .36, .165, 1.345), (1, 0, 0), (0, 0, 1), .68, .47, (0, 0, 1, 1)) for sg in (-1, 1)], "glass_body", I)
    # rear bench: blue-grey with piping, and two tip-up seats on the partition
    cl, pipe = "#28385c", "#c9a227"
    M.add([cushion(1.46, .52, .17, .06, 2, (0, 1.12, .62)), cushion(1.46, .15, .66, .065, 2).rot("x", -14).move(0, 1.43, .98)], "trim_gloss", I, cl)
    M.add(rbox(1.46, .46, .24, .02, at=(0, 1.14, .42)), "trim", I, "#141517")
    for x0 in (-.25, .25):
        M.add([rbox(.006, .44, .006, .002, at=(x0, 1.10, .716)), rbox(.006, .006, .56, .002).rot("x", -14).move(x0, 1.352, .985)], "trim", I, "#18233d")
    for sg in (-1, 1):
        M.add([cushion(.40, .07, .36, .03, 2).move(sg * .42, .235, .72), cushion(.38, .06, .30, .03, 2).move(sg * .42, .225, 1.10 - .12)], "trim_gloss", I, cl)
        # the bright yellow grab handles
        for P in ([(sg * .78, .25, 1.02), (sg * .745, .25, 1.02), (sg * .745, .25, 1.42), (sg * .72, .25, 1.42)], [(sg * .14, .22, .80), (sg * .14, .27, .80), (sg * .14, .27, 1.05), (sg * .14, .22, 1.05)]):
            M.add(tube(fillet_path(P, .03, 4), .013, 8), "trim_gloss", I, "#e8b41c")
        M.add(rbox(.05, .80, .05, .02, 2, at=(sg * .805, .52, .86)), "trim", I, "#1b1c1f")
        M.add(rbox(.05, .60, .05, .02, 2, at=(sg * .800, -.45, .86)), "trim", I, "#1b1c1f")
    M.add(rbox(1.30, .22, .02, .006, at=(0, 1.62, 1.075)), "trim", I, "#1b1c1f")
    M.add([rbox(.20, .10, .022, .008, 2, at=(0, .62, 1.752)), rbox(.16, .07, .022, .008, 2, at=(0, -.30, 1.70))], "emit_interior", I)
    M.add(rbox(.24, .022, .065, .012, 2, at=(0, -.50, 1.565)), "trim_gloss", I, "#0c0c0c")
    M.add(quad((0, -.488, 1.565), (-1, 0, 0), (0, 0, 1), .22, .05, (0, 0, 1, 1)), "metal_chrome", I)
    M.empty("cam_driver", (-.38, -.05, 1.42))
    M.empty("cam_passenger", (.40, 1.12, 1.36))
    M.empty("door", (1.35, .50, 0))
    M.empty("door_driver", (-1.35, -.45, 0))
    M.empty("seat_driver", (-.38, -.16, .73))
    for i, (x0, y0) in enumerate([(.45, 1.10), (0, 1.10), (-.45, 1.10)]):
        M.empty("seat_passenger_%d" % (i + 1), (x0, y0, .71))


if __name__ == "__main__":
    import time
    t = time.time()
    M, tx = build()
    print({n: M.tris(n) for n in M.nodes}, M.tris(), round(time.time() - t, 1))
    M.bake_ao()
    M.write(sys.argv[1], tx)
