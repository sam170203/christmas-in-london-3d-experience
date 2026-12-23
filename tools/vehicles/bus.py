"""1960s London half-cab double-decker with a full two-deck interior."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from PIL import Image
from vlib.geo import *
from vlib.sdf import *
from vlib.kit import *
from vlib.model import Model, lin
from vlib import tex, ads

WF, WR, RT = -3.46, 1.67, .500
BH = -2.52                                  # front bulkhead of the lower saloon
PB = 2.96                                   # rear bulkhead / platform step
F0, F1, F2 = .44, .68, 2.52                 # platform, lower floor, upper floor
HS = prof([(.2, 1.196), (.5, 1.212), (.9, 1.220), (2.5, 1.220), (3.05, 1.212), (3.4, 1.196), (3.85, 1.150), (4.2, 1.090), (4.5, 1.02)], .07)
TOP = prof([(-4.3, 4.06), (-4.0, 4.20), (-3.6, 4.31), (-3.0, 4.365), (-2.2, 4.382), (2.4, 4.382), (3.3, 4.350), (3.8, 4.25), (4.1, 4.12), (4.4, 3.95)], .14)
YFU = prof([(2.3, -4.105), (2.9, -4.105), (3.15, -4.085), (3.5, -4.015), (3.9, -3.900), (4.2, -3.79), (4.5, -3.66)], .08)
YRE = prof([(.2, 4.185), (3.0, 4.185), (3.4, 4.170), (3.8, 4.120), (4.1, 4.05), (4.5, 3.93)], .09)
CABF = prof([(.3, -4.125), (1.0, -4.135), (1.48, -4.125), (1.60, -4.105), (2.4, -3.955)], .04)


def common(x, y, z):
    ax = np.abs(x)
    d = smax(ax - HS(z), z - (TOP(y) - .115 * (ax / 1.1) ** 2.4), .24)
    return smax(d, y - (YRE(z) - .13 * (ax / 1.2) ** 4), .20)


def saloon(x, y, z, c=None):
    c = common(x, y, z) if c is None else c
    a = smax(smax(c, BH - y, .05), .36 - z, .03)
    fu = YFU(z) + .26 * (np.abs(x) / 1.2) ** 3.4 - y
    b = smax(smax(c, fu, .22), 2.405 - z, .045)
    return np.minimum(a, b)


def cabf(x, y, z):
    s = np.abs(x) - HS(z)
    s = np.where(x < 0, s, -1.)
    fr = CABF(z) + .10 * (np.clip(-x - .1, 0, 9) / 1.1) ** 3.4 - y
    d = smax(s, fr, .13)
    d = smax(d, x - .005, .035)
    d = smax(d, .44 - z, .04)
    return np.maximum(np.maximum(d, z - 2.45), y - (BH + .03))


def bonnet(x, y, z):
    cx = np.abs(x - .150)
    side = cx - (.345 + .02 * sstep(1.2 - z, 0, .5) + .05 * sstep(y, -4.1, -3.0))
    top = z - (1.560 + .020 * sstep(y, -4.1, -3.0) - .30 * cx ** 2)
    d = smax(side, top, .11)
    d = smax(d, -4.200 + .06 * (cx / .35) ** 3 - y, .035)
    d = smax(d, .50 - z, .03)
    return np.maximum(d, y - (BH + .03))


def wing(x, y, z):
    """nearside front mudguard: arched top, open space above it up to the bulkhead"""
    s = x - (HS(z) - .012)
    r = np.hypot((y - WF) / 1.02, z - .50)
    top = r - .745
    d = smax(s, top, .085)
    d = smax(d, .40 - x, .05)
    d = smax(d, -4.135 + .10 * (np.clip(x - .1, 0, 9) / 1.1) ** 3.4 - y, .10)
    d = smax(d, .46 - z, .03)
    apron = smax(smax(smax(s, -4.135 + .10 * (np.clip(x - .1, 0, 9) / 1.1) ** 3.4 - y, .12), z - (1.17 - .10 * (np.clip(x - .4, 0, 1)) ** 2), .10), y + 3.70, .04)
    apron = smax(smax(apron, .44 - z, .03), .1 - x, .02)
    d = smin(d, apron, .06)
    return np.maximum(d, y - (BH + .03))


def fext(x, y, z):
    d = np.minimum(saloon(x, y, z), cabf(x, y, z))
    n = smin(bonnet(x, y, z), wing(x, y, z), .07)
    return smin(d, n, .012)


LO, HI = (-1.3283, -4.3492, .2771), (1.33, 4.36, 4.48)      # phase keeps flat faces off the grid planes
B = Body(fext, LO, HI, .021, sym=False)
IN = .052
S_ = Body(lambda x, y, z: saloon(x, y, z), LO, HI, .03, sym=False)

PIL = [-2.50, -1.135, .230, 1.595, 2.96]
LOWW = [rrect(PIL[i] + .062, 1.395, PIL[i + 1] - .062, 2.175, .065) for i in range(4)]
UPW = [rrect(PIL[i] + .062, 3.135, PIL[i + 1] - .062, 3.845, .065) for i in range(4)]
UPF = rpoly([(-3.690, 3.135), (-2.562, 3.135), (-2.562, 3.845), (-3.560, 3.845)], [.09, .065, .065, .12])
UPR = rrect(3.022, 3.135, 3.720, 3.845, .10)
FRW = [rpoly([(s * .045, 3.120), (s * .945, 3.120), (s * .905, 3.835), (s * .045, 3.835)], [.05, .13, .13, .05]) for s in (1, -1)]
RRW = rrect(-.50, 3.10, .50, 3.82, .11)
CABW = rpoly([(-1.070, 1.590), (-.110, 1.590), (-.110, 2.270), (-1.045, 2.270)], [.09, .05, .05, .09])
CABS = rpoly([(-3.905, 1.560), (-2.700, 1.560), (-2.700, 2.250), (-3.780, 2.250)], [.07, .05, .05, .09])
CABN = rpoly([(-3.880, 1.680), (-2.640, 1.680), (-2.640, 2.260), (-3.780, 2.260)], .06)
BHN = rrect(.60, 1.62, 1.09, 2.20, .06)
GRI = rpoly([(-.115, .640), (.415, .640), (.415, 1.462), (-.115, 1.462)], [.05, .05, .13, .13])


def plat(P, e=0.0):
    """the open rear corner"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    return smax(smax((PB + .03 + e) - y, (-.13 + e) - x, .05), smax(z - (2.215 - e), .43 + e - z, .01), .09)


def shell():
    s = Shell(B)
    s.cut("void", lambda P: np.minimum(*[np.where(np.abs(P[:, 0]) > .74, np.hypot(P[:, 1] - y, P[:, 2] - .50) - .592, .5) for y in (WF, WR)]))
    s.cut("void", plat)
    for i, w in enumerate(LOWW + UPW + [UPF, UPR]):
        for sg in (1, -1):
            s.cut("glass", pside(w, 1.0, sg))
    for w in FRW:
        s.cut("glass", pfront(w, lambda P: P[:, 1] < -3.3))
    s.cut("glass", pfront(RRW, lambda P: P[:, 1] > 3.5))
    s.cut("glass", pfront(CABW, lambda P: (P[:, 1] < -3.7) & (P[:, 2] < 2.38)))
    s.cut("glass", pside(CABS, 1.0, -1))
    s.cut("glass", lambda P: np.where(np.abs(P[:, 0]) < .06, sd_poly(P[:, 1], P[:, 2], CABN), .5))
    s.cut("glass", pfront(BHN, lambda P: (P[:, 1] > -2.62) & (P[:, 1] < -2.4)))
    s.cut("grille", pfront(GRI, lambda P: P[:, 1] < -4.08))
    s.cut("cream", lambda P: np.maximum(np.abs(P[:, 2] - 2.500) - .052, np.where(P[:, 2] < 2.43, 1, -1)), "body")
    # black mudguards
    for y, r in ((WF, .662), (WR, .662)):
        s.cut("black", lambda P: np.where((np.abs(P[:, 0]) > .55) & (P[:, 2] < 1.32) & ~((np.abs(P[:, 0]) < 1.0) & (np.abs(P[:, 1]) < 3.6)), np.hypot((P[:, 1] - y) / (1.02 if y < 0 else 1), P[:, 2] - .50) - r, .5), "body")
    s.cut("bonlid", lambda P: np.where((np.abs(P[:, 0] - .15) < .5) & (P[:, 1] < -2.6) & (P[:, 2] > 1.0), np.maximum(np.maximum(1.18 - P[:, 2], -4.115 - P[:, 1]), P[:, 1] + 2.72), .5), "body")
    s.cut("under", lambda P: P[:, 2] - .385, "body")
    return s


# --------------------------------------------------------------------------------------------
def build():
    M = Model("bus", dict(paint_body=dict(c="#a3121b", r=.17), paint_cream=dict(c="#e9dcb4", r=.22), paint_black=dict(c="#0b0b0c", r=.16),
                          fabric_moquette=dict(c=(1, 1, 1), r=.92), floor_slats=dict(c=(1, 1, 1), r=.45), trim_print=dict(c=(1, 1, 1), r=.38),
                          gold_print=dict(c=(1, 1, 1), m=.55, r=.34, mask=.5), emit_blind_front=dict(c=(1, 1, 1), r=.4, e=(1, .93, .78), s=1.7),
                          emit_blind_side=dict(c=(1, 1, 1), r=.4, e=(1, .93, .78), s=1.7), emit_blind_rear=dict(c=(1, 1, 1), r=.4, e=(1, .93, .78), s=1.7)))
    M.lights = []
    s = M.shell = shell()
    M.B = B
    exterior(M, s)
    at, uv, dec, duv = textures()
    graphics(M, uv, duv)
    lamps(M)
    wheels(M)
    interior(M, uv)
    stairs(M)
    cabin(M, uv)
    xmas(M)
    empties(M)
    M.info = dict(length=8.40, width=2.44, height=4.38, wheelbase=WR - WF, track=2.08, wheelRadius=RT, steeringAxis=[0, 0, 1])
    fr = tex.blind("15", "TOWER HILL", ["TRAFALGAR SQUARE", "ST PAUL'S  BANK"], 512, 128)
    si = tex.blind("15", "TOWER HILL", None, 384, 96)
    return M, {"trim_print": at, "emit_dial": (at, at), "gold_print": dec, "emit_head": tex.head_lens(), "fabric_moquette": tex.moquette(), "floor_slats": tex.slats(),
               "emit_blind_front": (fr, fr), "emit_blind_side": (si, si), "emit_blind_rear": (si, si)}


def textures():
    ims = {"plate_f": tex.plate("XMS 125B"), "plate_r": tex.plate("XMS 125B", True), **ads.side_ads(), **ads.interior_cards(),
           "dial": tex.dial("MPH", 6, 60, 128, needle=.3)}
    at, uv = tex.atlas(ims, 1024)
    d = {"london": tex.lettering("LONDON", 512, 84, "cabin", 700, underline=True, sp=16), "fleet": tex.lettering("CL 1225", 192, 40, "cabin", 700, sp=4),
         "legal": tex.lettering("LONDON OMNIBUSES  55 HIGH HOLBORN", 384, 20, "cabin-condensed", 600, sp=1), "garage": tex.lettering("HC  25", 128, 32, "cabin", 700, sp=2)}
    dec, duv = tex.atlas(d, 512, mode="RGBA")
    # keep letter colour under transparent texels so mip-maps do not darken the edges
    a = np.asarray(dec).copy()
    a[a[..., 3] == 0, :3] = (226, 178, 84)
    return at, uv, Image.fromarray(a), duv


def exterior(M, s):
    M.add(s.panel("body", tol=.0018, gap=.004), "paint_body")
    M.add(s.panel("bonlid", tol=.0012, gap=.005), "paint_body")
    M.add(s.panel("cream", tol=.0009, lips=False), "paint_cream")
    M.add(s.panel("black", tol=.0012, gap=.003), "paint_black")
    M.add(s.panel("under", tol=.006, lips=False), "trim", c="#0a0a0a")
    g = s.panel("glass", tol=.0013, nw=.02, lips=False)
    g.V -= g.N * .008
    M.add(g, "glass_body")
    side = lambda y, z: B.side(y, z, 1)
    sidr = lambda y, z: B.side(y, z, -1)
    L = lambda poly, plc: glaze(M, B, poly, plc, 0, bright=0, rub=.028, h=.007, step=.06, inner=False)
    for w in LOWW + UPW + [UPF, UPR]:
        L(w, side), L(w, sidr)
    for w in FRW:
        L(w, lambda x, z: B.front(x, z))
    L(RRW, lambda x, z: B.rear(x, z))
    L(CABW, lambda x, z: B.front(x, z))
    L(CABS, sidr)
    L(CABN, lambda y, z: B.cast(np.stack([np.full_like(y, .30), y, z], -1), (-1, 0, 0), .5))
    L(BHN, lambda x, z: B.front(x, z, y0=-2.9))
    # wind-down window bars
    for i, w in enumerate(LOWW + UPW):
        zc = 1.905 if i < 4 else 3.60
        if i % 4 == 3 and i < 4:
            continue
        y = np.linspace(w[:, 0].min() + .004, w[:, 0].max() - .004, 4)
        for pl in (side, sidr):
            P = pl(y, np.full_like(y, zc))
            N = B.normal(P)
            M.add(strip(P - N * .004, N, .022, .014), "metal_alu")
    # mouldings: thin beads above and below the cream band, all round, and a waist rail
    for z, w, h in ((2.445, .016, .010), (2.555, .016, .010)):
        P = simplify_path(ring_path(z), .0012, True)
        M.add(strip(P, B.normal(P), w, h, True, tol=0), "paint_cream")
    for sg, a, b in ((1, -2.46, 2.93), (-1, -2.46, 4.02)):
        y = np.linspace(a, b, 24)
        for z in (1.285, .875):
            yy = y if z > 1 else y[np.abs(y - WR) > .70]
            for seg in ([yy] if z > 1 else [y[y < WR - .69], y[y > WR + .69]]):
                P = B.side(seg, np.full_like(seg, z), sg)
                M.add(strip(P, B.normal(P), .024, .011), "paint_body")
    # wheel arches: rolled lip and well
    for y in (WF, WR):
        a = np.radians(np.linspace(-9, 189, 44))
        for sg in (1, -1):
            P = B.side(y + .5945 * np.cos(a), .50 + .5945 * np.sin(a), sg)
            M.add(strip(P, B.normal(P), .024, .014), "paint_black")
            l = arch_liner(0, y, .50, .598, .56, 1.19, n=20, a0=-10, a1=190)
            M.add(l if sg > 0 else l.mx(), "trim", c="#070707")
    # platform: skirt edge and rounded opening frame
    z = [2.19, 1.9, 1.5, 1.0, .46]
    # ---- radiator
    g = simplify(s.region("grille"), .001)
    g.V[:, 1] += .05
    M.add(g, "trim", c="#050505")
    from shapely.geometry import Polygon, LineString
    fr = lambda x, z: B.front(x, z)
    for x in np.linspace(-.080, .380, 19):
        b = Polygon(GRI).intersection(LineString([(x, 0), (x, 2)])).bounds
        z = np.linspace(b[1] + .006, b[3] - .006, 5)
        P = fr(np.full_like(z, x), z)
        P[:, 1] += .006
        M.add(sweep(simplify_path(P, .0008), [(.0075, -.016), (.0035, .006), (-.0035, .006), (-.0075, -.016)], up=(0, -1, 0), prof_closed=False, smooth=50), "metal_alu")
    M.add(gasket(GRI, fr, B, .050, .026, tol=.0008), "metal_chrome")
    M.add(gasket(offset2(GRI, -.016), fr, B, .014, .024, lift=-.018), "metal_chrome")
    z = np.linspace(.66, 1.45, 4)
    P = fr(np.full_like(z, .15), z)
    M.add(strip(P, B.normal(P), .030, .014), "metal_chrome")
    q = fr(.15, 1.515)
    n = B.normal(q)
    M.add(extrude(circle(.048, 24), .012, (0, -1, .05), (1, 0, 0), (.15, q[1] + .004, 1.512), .004), "metal_chrome")
    M.add(extrude(circle(.040, 24), .003, (0, -1, .05), (1, 0, 0), (.15, q[1] - .0075, 1.5126), .001), "paint_body")
    M.add(extrude(rrect(-.054, -.009, .054, .009, .003), .005, (0, -1, .05), (1, 0, 0), (.15, q[1] - .0080, 1.5126), .0015), "metal_chrome")
    # filler cap, bonnet handles
    M.add(fixout(lathe([(.040, 0), (.040, .022), (.030, .032), (0, .034)], 18, "z"), 2).move(B.top(.15, -4.02, 1.9)), "metal_chrome")
    for y0 in (-3.9, -3.0):
        q = B.cast((1.2, y0, 1.30), (-1, 0, 0), 1.2)
        M.add(rbox(.022, .10, .025, .008, at=q + [.010, 0, 0]), "metal_chrome")
    # nearside mirror, offside mirror on arms
    for sg, y0, z0 in ((1, -4.00, 2.10), (-1, -4.02, 1.98)):
        b = B.side(-3.95 if sg > 0 else -3.80, 2.52 if sg > 0 else 2.18, sg)
        M.add(tube(catmull([b, b + [sg * .12, -.08, -.03], (sg * 1.36, y0, z0 + .16)], 5), .009, 6), "trim_gloss", c="#0a0a0a")
        M.add(rbox(.16, .035, .27, .016, 2, at=(sg * 1.36, y0, z0)), "trim_gloss", c="#0a0a0a")
        M.add(quad((sg * 1.36, y0 + .0185, z0), (-1, 0, 0), (0, 0, 1), .135, .24, (0, 0, 1, 1)), "metal_chrome")
    # wipers and cab grab handle
    P0 = fr(-.60, 2.31)
    b0, b1 = fr(-.58, 2.20), fr(-.86, 1.70)
    k = np.linspace(0, 1, 5)[:, None]
    q = b0 * (1 - k) + b1 * k
    bl = fr(q[:, 0], q[:, 2])
    M.add(sweep(bl + B.normal(bl) * .010, [(-.005, -.008), (.005, -.008), (.002, .006), (-.002, .006)], up=B.normal(bl)), "rubber")
    M.add(tube([P0 + [0, -.02, 0], bl[2] + [0, -.022, 0]], .004, 5), "metal_chrome")
    q0, q1 = B.side(-2.64, 1.05, -1), B.side(-2.64, 1.48, -1)
    M.add(tube(fillet_path([q0, q0 + [-.05, 0, 0], q1 + [-.05, 0, 0], q1], .03, 4), .011, 8), "metal_chrome")
    y = np.array([-3.12, -3.12, -2.60, -2.60])
    for y0 in (-3.98, -2.665):
        zz = np.linspace(.72 if y0 > -3 else 1.38, 2.30, 10)
        P = B.side(np.full_like(zz, y0), zz, -1)
        M.add(strip(P, B.normal(P), .006, .003), "trim", c="#120202")


def ring_path(z, n=.10):
    """points all round the bus at height z, cast inwards along the plan normal"""
    p = resample(rrect(-1.2, -4.0, 1.2, 4.15, .32, 9), n)
    d = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0))
    nn = np.c_[d[:, 1], -d[:, 0], 0 * d[:, 0]]
    return B.cast(np.c_[p, np.full(len(p), z)] + nn * .5, -nn, 1.0)


def graphics(M, uv, duv):
    # advert boards between decks, in thin bright frames
    def board(sg, y0, y1, z0, z1, k):
        yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
        yy = np.linspace(y0, y1, 3)
        u = uv[k]
        x = [float(B.side(yc, z, sg)[0]) for z in (z0, z1)]
        up = unit(A([x[1] - x[0], 0, z1 - z0]))
        c = A([(x[0] + x[1]) / 2, yc, zc])
        nn = unit(np.cross((0, sg, 0), up))
        M.add(quad(c + nn * .012, (0, sg, 0), up, y1 - y0, z1 - z0, u), "trim_print")
        fr = [(y0 - .012, z0 - .012), (y1 + .012, z0 - .012), (y1 + .012, z1 + .012), (y0 - .012, z1 + .012)]
        P = A([[np.interp(z, [z0, z1], x), y, z] for y, z in fr]) + nn * .004
        M.add(sweep(P, [(-.012, -.006), (.012, -.006), (.010, .012), (-.010, .012)], up=nn, closed=True, smooth=30), "metal_alu")
    board(1, -2.44, .16, 2.640, 3.030, "ad_long1")
    board(1, .30, 2.84, 2.640, 3.030, "ad_long2")
    board(-1, -2.44, .16, 2.640, 3.030, "ad_long2")
    board(-1, .30, 2.84, 2.640, 3.030, "ad_long1")

    def rearpanel(x0, x1, z0, z1, k):
        c = B.rear((x0 + x1) / 2, (z0 + z1) / 2)
        yb = max(float(B.rear(x, z)[1]) for x in (x0, x1) for z in (z0, z1))
        yb = max(yb, c[1]) + .010
        M.add(quad(((x0 + x1) / 2, yb + .004, (z0 + z1) / 2), (-1, 0, 0), (0, 0, 1), x1 - x0, z1 - z0, uv[k]), "trim_print")
        M.add(rbox(x1 - x0 + .03, .020, z1 - z0 + .03, .006, at=((x0 + x1) / 2, yb - .008, (z0 + z1) / 2)), "metal_alu")
    rearpanel(-1.02, -.60, 2.66, 3.06, "ad_sq1")
    rearpanel(.60, 1.02, 2.66, 3.06, "ad_sq2")
    rearpanel(-1.00, -.24, 1.30, 2.10, "ad_rear")
    # gilded lettering
    def decal(sg, yc, zc, w, h, k):
        P = B.side(A([yc - w / 2, yc + w / 2]), A([zc, zc]), sg)
        c = P.mean(0) + [sg * .0035, 0, 0]
        M.add(quad(c, (0, sg, 0), (0, 0, 1), w, h, duv[k]), "gold_print")
    decal(1, -.45, 1.075, 1.75, .287, "london")
    decal(-1, -.45, 1.075, 1.75, .287, "london")
    decal(1, -2.18, .60, .62, .032, "legal")
    decal(-1, -3.55, 1.385, .42, .0875, "fleet")
    q = B.front(-.62, 1.42)
    M.add(quad(q + [0, -.006, 0], (1, -.02, 0), (0, 0, 1), .40, .083, duv["fleet"]), "gold_print")
    q = B.cast((1.4, -3.30, 1.33), (-1, 0, 0), 1.3)
    M.add(quad(q + [.004, 0, 0], (0, 1, 0), (0, 0, 1), .22, .055, duv["garage"]), "gold_print")
    # plates
    q = B.front(.15, .56)
    plates(M, ((.15, q[1] - .012, .552), 0), None, uv, .52, .112)
    q = B.rear(-.62, .98)
    plates(M, None, ((-.62, q[1] + .008, .98), 0), uv, .52, .112)
    M.add(rbox(.40, .035, .025, .01, at=(-.62, q[1] + .015, 1.06)), "metal_chrome")
    # ---- destination blinds: glazed boxes
    def box(node, at, sd, w, h, out):
        up = A([0, 0, 1.])
        at = A(at)
        M.node(node)
        M.add(quad(at + out * .004, sd, up, w, h, (0, 0, 1, 1)), "emit_" + node, node)
        fr = [at + unit(sd) * a * (w / 2 + .012) + up * b * (h / 2 + .012) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        M.add(sweep(fr, [(-.016, -.03), (.016, -.03), (.012, .014), (-.012, .014)], up=out, closed=True, smooth=30), "paint_black")
    q = B.front(0, 2.84)
    box("blind_front", (0, q[1] - .022, 2.840), (1, 0, 0), 1.36, .34, A([0, -1., 0]))
    q = B.side(3.48, 2.835, 1)
    box("blind_side", (q[0] + .012, 3.44, 2.835), (0, 1, 0), .92, .23, A([1., 0, 0]))
    q = B.rear(0, 2.85)
    box("blind_rear", (0, q[1] + .012, 2.850), (-1, 0, 0), .96, .24, A([0, 1., 0]))


def lamps(M):
    for sg in (1, -1):
        q = B.front(sg * .845, .930)
        headlamp(M, (sg * .845, q[1] - .004, .930), .102, .017, lens_h=.028)
        M.empty("light_head_" + "LR"[sg < 0], (sg * .845, q[1] - .05, .930))
        q = B.front(sg * .98, 2.72)
        n = B.normal(q)
        M.add(place(dome(.030, .018, 14, 3), q + n * .004, np.degrees(np.arctan2(n[0], -n[1]))), "emit_indicator")
        M.add(place(fixout(lathe([(.030, 0), (.037, -.004), (.040, .02)], 14, "y"), 1), q + n * .004, np.degrees(np.arctan2(n[0], -n[1]))), "metal_chrome")
        q = B.front(sg * .985, 1.150) if sg > 0 else B.front(-.985, 1.20)
        M.add(dome(.026, .016, 12, 3).move(q + [0, -.003, 0]), "emit_side")
        M.add(fixout(lathe([(.026, 0), (.032, -.004), (.034, .03)], 12, "y"), 1).move(q + [0, -.001, 0]), "metal_chrome")
    q = B.front(.56, .74)
    # rear lamps: offside panel stack, nearside single on the platform edge
    for x, zs in ((-1.045, (.74, .87, 1.00)), (1.02, (2.33,))):
        for i, z in enumerate(zs):
            q = B.rear(x, z)
            n = B.normal(q)
            y = np.degrees(np.arctan2(-n[0], n[1]))
            m = ("emit_tail", "emit_brake", "emit_indicator")[i]
            M.add(dome(.043, .020, 16, 3, "y", 1).rot("z", y).move(q + n * .006), m)
            M.add(fixout(lathe([(.043, 0), (.051, .004), (.054, -.02)], 16, "y"), 1).rot("z", y).move(q + n * .006), "metal_chrome")
    q = B.rear(-1.045, .74)
    M.empty("light_tail_R", q + [0, .05, 0])
    M.empty("light_tail_L", (1.02, q[1] + .05, .74))
    # low tail lamp on the platform riser, nearside
    M.add(dome(.040, .016, 16, 3, "y", 1).move(.98, 4.172, .405), "emit_tail")


def wheels(M):
    R = RT
    tf = tyre(R, .265, .268, 40, 2)
    rf = lathe([(.262, .085), (.262, .120), (.250, .126), (.240, .118), (.225, .070), (.150, .052), (.128, .075), (.105, .100), (.085, .108), (.080, .150), (.055, .162), (0, .164)], 40, "x", smooth=42)
    bf = bolt_ring(.182, .060, 10, .015, .026)
    ringf = fixout(lathe([(.205, .064), (.212, .082), (.219, .064)], 40, "x", smooth=80), 0)
    td = tyre(R, .235, .268, 40, 2).move(.075)
    ti = tyre(R, .235, .268, 20, 0).move(-.215)
    rr = lathe([(.262, .150), (.262, .180), (.250, .186), (.240, .176), (.225, .030), (.165, .010), (.155, .040), (.135, .120), (.120, .165), (.098, .178), (0, .180)], 40, "x", smooth=42)
    br = bolt_ring(.192, .018, 10, .015, .026)
    bh = bolt_ring(.105, .172, 8, .009, .012)
    put_wheels(M, [(tf, "rubber", None, "F"), (rf, "paint_body", None, "F"), (bf, "metal_chrome", None, "F"), (ringf, "metal_chrome", None, "F"),
                   (td, "rubber", None, "R"), (ti, "rubber", None, "R"), (rr, "paint_body", None, "R"), (br, "metal_chrome", None, "R"), (bh, "metal_chrome", None, "R")],
               WF, WR, 1.030, .985, RT)


# --------------------------------------------------------------------------------------------
GREEN, BURG, CREAM = "#3e5a48", "#5c1a20", "#e6d7a8"


def inner(M):
    """linings of both saloons: burgundy rexine, green window surrounds, cream ceilings"""
    bod = S_
    g = bod.mesh(off=-IN, h=.034)
    ib = Body(lambda x, y, z: saloon(x, y, z) + IN, LO, HI, .034, False)
    lab = np.zeros(len(g.F), int)
    for w in LOWW + UPW + [UPF, UPR]:
        for sg in (1, -1):
            g, lab = split(g, lab, pside(offset2(w, .002), .9, sg), 9, ib)
    for w in FRW:
        g, lab = split(g, lab, pfront(offset2(w, .002), lambda P: P[:, 1] < -3.3), 9, ib)
    g, lab = split(g, lab, pfront(offset2(RRW, .002), lambda P: P[:, 1] > 3.5), 9, ib)
    for w in (BHN, rrect(-.94, 1.62, -.16, 2.20, .06)):
        g, lab = split(g, lab, pfront(offset2(w, .002), lambda P: (P[:, 1] > -2.6) & (P[:, 1] < -2.3)), 9, ib)
    g, lab = split(g, lab, lambda P: plat(P, .012), 9, ib)
    g, lab = split(g, lab, lambda P: P[:, 2] - .45, 9, ib)
    # floor void between decks; over the staircase the wall runs on unbroken from one deck to the next
    g, lab = split(g, lab, lambda P: np.maximum(np.maximum(np.maximum(2.445 - P[:, 2], P[:, 2] - F2), BH - P[:, 1]), -np.maximum(P[:, 0] + .1, 1.9 - P[:, 1])), 9, ib)
    z = lambda P, lo, hi: np.maximum(lo - P[:, 2], P[:, 2] - hi)
    g, lab = split(g, lab, lambda P: z(P, .4, 1.36), 1, ib, [0])
    g, lab = split(g, lab, lambda P: z(P, 2.4, 3.095), 1, ib, [0])
    g, lab = split(g, lab, lambda P: z(P, 1.36, 2.215), 2, ib, [0])
    g, lab = split(g, lab, lambda P: z(P, 3.095, 3.885), 2, ib, [0])
    for k, c in ((0, CREAM), (1, BURG), (2, GREEN)):
        q = simplify(compact(Geo(g.V, g.F[lab == k], g.N)), .003, .03)
        M.add(q.flip(), "trim_gloss" if k == 0 else "trim", "interior", c)
    # bright beads covering the lining joints
    for zz, a, b, sg in ((1.36, BH + .08, PB - .02, 1), (1.36, BH + .08, 4.0, -1), (3.095, -3.62, 3.80, 1), (3.095, -3.62, 3.80, -1), (3.885, -3.40, 3.70, 1), (3.885, -3.40, 3.70, -1), (2.215, BH + .08, PB - .02, 1), (2.215, BH + .08, 4.0, -1)):
        x = float(HS(zz)) - IN
        M.add(rbox(.012, b - a, .022, .004, at=(sg * (x - .004), (a + b) / 2, zz)), "metal_alu", "interior")
    # window reveals between outer skin and lining are closed by green frames
    for w, zs in [(w, 1) for w in LOWW + UPW + [UPF, UPR]]:
        for sg in (1, -1):
            q, r = reveal(w)
            Pi, Po = ib.side(q[:, 0], q[:, 1], sg), B.side(r[:, 0], r[:, 1], sg)
            frame(M, Pi, Po - B.normal(Po) * .0095, ib)
    for w in FRW:
        q, r = reveal(w)
        Pi, Po = ib.front(q[:, 0], q[:, 1]), B.front(r[:, 0], r[:, 1])
        frame(M, Pi, Po - B.normal(Po) * .0095, ib)
    q, r = reveal(RRW)
    Pi, Po = ib.rear(q[:, 0], q[:, 1]), B.rear(r[:, 0], r[:, 1])
    frame(M, Pi, Po - B.normal(Po) * .0095, ib)


def reveal(w, d=.013):
    """matching inner outline and slightly smaller outer outline of a window"""
    q = simplify_path(np.c_[w, 0 * w[:, 0]], .001, True)[:, :2]
    e = unit(np.roll(q, -1, 0) - q)
    n = np.c_[e[:, 1], -e[:, 0]]
    v = unit(n + np.roll(n, 1, 0))
    if ((q - q.mean(0)) * v).sum() < 0:
        v = -v
    return q, q - v * d


def frame(M, Pi, Po, ib):
    """reveal quad strip + a thin raised inner frame"""
    c = Pi.mean(0)
    m = len(Pi)
    d = np.roll(Pi, -1, 0) - np.roll(Pi, 1, 0)
    n = unit(np.cross(d, Po - Pi))
    if ((c - Pi) * n).sum() < 0:
        n = -n
    g = Geo(np.r_[Pi, Po], [(i, (i + 1) % m, m + (i + 1) % m) for i in range(m)] + [(i, m + (i + 1) % m, m + i) for i in range(m)], np.r_[n, n])
    M.add(fix(g), "trim", "interior", GREEN)
    N = ib.normal(Pi)
    M.add(sweep(Pi - N * .002, [(.014, 0), (.011, .008), (-.004, .008), (-.004, 0)], up=-N, closed=True, prof_closed=False, smooth=40), "metal_alu", "interior")


def seat2(M, x, y, z0, face=1, w=.86, back=True):
    """double seat: moquette cushion and squab, red leathercloth roll, tubular frame"""
    I = "interior"
    fab = [cushion(w, .43, .115, .042, 1, (0, -.02, .435))]
    if back:
        fab.append(cushion(w - .02, .075, .44, .034, 1).rot("x", -9).move(0, .235, .690))
    for g in fab:
        g.uvbox(.34)
        if face < 0:
            g.rot("z", 180)
        M.add(g.move(x, y, z0), "fabric_moquette", I)
    parts = [cushion(w, .070, .060, .028, 1).rot("x", -9).move(0, .272, .925), rbox(w - .02, .012, .50, .005).rot("x", -9).move(0, .281, .690)]
    g = merge(parts)
    if face < 0:
        g.rot("z", 180)
    M.add(g.move(x, y, z0), "trim", I, "#6a1a1e")
    g = merge([rbox(.075, .006, .028, .002).rot("x", -9).move(0, .291, .800), rbox(w - .06, .005, .010, .002).rot("x", -9).move(0, .307, .895)])
    if face < 0:
        g.rot("z", 180)
    M.add(g.move(x, y, z0), "metal_alu", I)
    h = w / 2
    s = 1 if x < 0 else -1                      # aisle side
    fr = [tube(fillet_path([(s * (h + .012), .245, .60), (s * (h + .012), .300, 1.00), (-s * (h - .02), .300, 1.00)], .055, 5), .0125, 7),
          tube([(s * (h - .04), -.18, 0), (s * (h - .04), -.18, .39)], .011, 6), tube([(s * (h - .04), .18, 0), (s * (h - .04), .18, .39)], .011, 6)]
    g = merge(fr)
    if face < 0:
        g.rot("z", 180)
    M.add(g.move(x, y, z0), "metal_chrome", I)


def slab(M, x0, x1, y0, y1, z, t=.03, mat="floor_slats", c=None, k=.40, under=None):
    # finely gridded top so baked light and contact shadows have vertices to live on
    xs, ys = np.linspace(x0, x1, max(2, int((x1 - x0) / .19))), np.linspace(y0, y1, max(2, int((y1 - y0) / .24)))
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    g = grid(np.stack([X, Y, np.full_like(X, z)], -1), np.broadcast_to(A([0, 0, 1.]), X.shape + (3,)))
    g = merge([g, rbox(x1 - x0, y1 - y0, t, .004, at=((x0 + x1) / 2, (y0 + y1) / 2, z - t / 2 - .001))])
    g.uvbox(k)
    M.add(g, mat, "interior", c)


def lamp(M, x, y, z):
    I = "interior"
    M.add(fixout(lathe([(.058, 0), (.056, -.010), (.036, -.020), (.022, -.012)], 12, "z", smooth=60), 2).move(x, y, z), "metal_chrome", I)
    M.add(ball(.024, (x, y, z - .030), 8, 5, 1.15), "emit_interior", I)
    M.lights.append(((x, y, z - .07), 1.0))


def interior(M, uv):
    I = "interior"
    inner(M)
    W0 = 1.150
    # ---- floors
    n = 7
    for a, b in zip(np.linspace(BH + .05, PB, n)[:-1], np.linspace(BH + .05, PB, n)[1:]):
        slab(M, -W0, W0, a, b, F1)
    slab(M, -W0, 1.205, PB, 4.165, F0, .06)
    M.add(rbox(2.30, .025, .24, .004, at=(0, PB + .005, .56)), "metal_alu", I)
    M.add(rbox(1.35, .03, .035, .008, at=(.54, 4.170, .425)), "metal_alu", I)
    M.add(rbox(.03, 1.20, .035, .008, at=(1.212, 3.58, .425)), "metal_alu", I)
    ys = np.linspace(-4.02, 2.30, 8)
    for a, b in zip(ys[:-1], ys[1:]):
        w = W0 if a > -3.9 else 1.10
        slab(M, -w, w, a, b, F2)
    slab(M, -.42, W0, 2.30, 3.2, F2)
    slab(M, -.42, W0, 3.2, 4.12, F2)
    # ceiling of the lower deck and platform
    M.add(rbox(2.32, PB - BH, .02, .004, at=(0, (PB + BH) / 2, 2.455)), "trim_gloss", I, CREAM)
    M.add(rbox(1.56, 1.16, .02, .004, at=(.38, 3.57, 2.455)), "trim_gloss", I, CREAM)
    for y in np.linspace(BH + .5, PB - .4, 7):
        M.add(rbox(2.30, .03, .010, .004, at=(0, y, 2.441)), "metal_alu", I)
    # ---- lower saloon seats
    for r in range(4):
        y = -1.98 + r * .715
        for x in (-.70, .70):
            seat2(M, x, y, F1)
    for sg in (1, -1):                           # longitudinal seats over the wheel arches
        M.add(rbox(.52, 2.10, .36, .02, at=(sg * .885, 1.83, F1 + .19)), "trim", I, BURG)
        for k in range(4):
            g = cushion(.46, .52, .115, .042, 2, (sg * .87, 1.055 + k * .525, F1 + .435))
            M.add(g.uvbox(.34), "fabric_moquette", I)
            g = cushion(.075, .515, .42, .034, 2).rot("y", sg * 8).move(sg * 1.095, 1.055 + k * .525, F1 + .70)
            M.add(g.uvbox(.34), "fabric_moquette", I)
        M.add(tube(fillet_path([(sg * .66, .74, F1 + .30), (sg * .66, .74, F1 + .82), (sg * 1.10, .74, F1 + .82)], .06, 5), .0125, 7), "metal_chrome", I)
    # ---- poles and ceiling rails, lower deck
    for sg in (1, -1):
        M.add(tube([(sg * .26, BH + .12, 2.36), (sg * .26, PB - .05, 2.36)], .014, 8), "metal_chrome", I)
        for y in np.linspace(BH + .2, PB - .1, 6):
            M.add(tube([(sg * .26, y, 2.36), (sg * .26, y, 2.45)], .009, 5), "metal_chrome", I)
        for y in (-1.02, .41, .74, 2.90):
            M.add(tube([(sg * (.275 if y < .7 else .66 if y < 2 else .36), y, F1 if y > .7 else F1 + .95), (sg * (.275 if y < .7 else .66 if y < 2 else .36), y, 2.45)], .015, 8), "metal_chrome", I)
    M.add(tube([(.0, BH + .1, 2.40), (0, PB + .8, 2.40)], .003, 4), "trim", I, "#8a1518")
    # rear bulkheads beside the gangway
    for sg in (1, -1):
        M.add(rbox(.80, .035, .68, .012, at=(sg * .76, PB - .02, 1.02)), "trim", I, BURG)
        M.add(rbox(.80, .045, .035, .012, at=(sg * .76, PB - .02, 1.375)), "metal_alu", I)
        M.add(rbox(.80, .035, .22, .012, at=(sg * .76, PB - .02, 2.335)), "trim_gloss", I, CREAM)
        M.add(quad((sg * .76, PB - .02, 1.81), (1, 0, 0), (0, 0, 1), .78, .84, (0, 0, 1, 1)), "glass_body", I)
    # platform poles
    for x, y in ((1.105, 4.045), (1.13, PB + .06), (.36, PB + .02)):
        M.add(tube([(x, y, F0), (x, y, 2.45)], .019, 12), "metal_chrome", I)
        M.add(fixout(lathe([(.034, 0), (.034, .008), (.020, .016)], 12, "z"), 2).move(x, y, F0), "metal_chrome", I)
    M.add(tube(catmull([(1.13, PB + .06, 1.25), (1.145, PB + .30, 1.32), (1.145, PB + .42, 1.60)], 5), .012, 7), "metal_chrome", I)
    # ---- upper saloon seats
    M.seats = []
    for r in range(9):
        y = -3.22 + r * .715
        for x in (.70, -.70):
            if x < 0 and r > 6:
                continue
            seat2(M, x, y, F2, w=.86 if r else .82)
            M.seats.append((x, y))
    # stairwell screen
    M.add([rbox(.030, 1.72, .80, .012, at=(-.395, 3.18, F2 + .40)), rbox(.76, .030, .80, .012, at=(-.775, 2.315, F2 + .40))], "trim", I, BURG)
    M.add(tube(fillet_path([(-1.12, 2.315, F2 + .90), (-.395, 2.315, F2 + .90), (-.395, 4.02, F2 + .90)], .08, 6), .016, 8), "metal_chrome", I)
    for x, y in ((-.395, 2.315), (-.395, 3.2)):
        M.add(tube([(x, y, F2 + .80), (x, y, F2 + 1.62 if y < 3 else F2 + .90)], .014, 8), "metal_chrome", I)
    # upper deck: front rail, ledge, ceiling ribs and lamps
    x = np.linspace(-1.02, 1.02, 17)
    yb = YFU(3.05) + .26 * (np.abs(x) / 1.2) ** 3.4
    M.add(extrude(np.r_[np.c_[x, yb + .045], [(1.02, float(yb[-1]) + .13), (.6, float(yb[8]) + .20), (-.6, float(yb[8]) + .20), (-1.02, float(yb[-1]) + .13)]], .030, at=(0, 0, 3.045), bevel=.010), "trim_gloss", I, "#6b1c22")
    P = np.c_[x[1:-1], yb[1:-1] + .185, np.full(15, 3.175)]
    M.add(tube(P, .0135, 8), "metal_chrome", I)
    for k in (0, 7, 14):
        M.add(tube([P[k], P[k] + [0, -.05, -.10]], .010, 6), "metal_chrome", I)
    for y in PIL[:-1] + [2.96]:
        q = np.linspace(-1.0, 1.0, 15)
        P = S_.top(q, np.full_like(q, y), 4.4)
        P[:, 2] -= IN + .002
        M.add(sweep(simplify_path(P, .002), [(-.022, 0), (.022, 0), (.018, -.010), (-.018, -.010)], up=(0, 0, 1), smooth=30), "metal_alu", I)
    for y in [-3.35] + [(PIL[i] + PIL[i + 1]) / 2 for i in range(4)] + [3.45]:
        for sg in (1, -1):
            q = S_.top(sg * .60, y, 4.4)
            lamp(M, sg * .60, y, q[2] - IN - .001)
            if BH < y < PB:
                lamp(M, sg * .66, y, 2.444)
    for x in (.72, .15):
        lamp(M, x, 3.58, 2.444)
    # little adverts over the windows
    ks = ["card1", "card2", "card3", "card4"]
    for i in range(4):
        yc = (PIL[i] + PIL[i + 1]) / 2
        for sg in (1, -1):
            M.add(quad((sg * (float(HS(2.31)) - IN - .010), yc, 2.315), (0, -sg, 0), (0, 0, 1), .60, .15, uv[ks[(i + (sg > 0)) % 4]]), "trim_print", I)
    # bell push, fare chart, used-ticket box
    M.add(rbox(.07, .02, .07, .008, at=(.40, PB - .045, 2.05)), "metal_chrome", I)
    M.add(rbox(.14, .10, .22, .02, 2, at=(-.42, PB + .09, 1.05)), "trim_gloss", I, "#7e1a1e")


def stairs(M):
    """quarter-turn staircase in the rear offside corner"""
    I = "interior"
    n0 = A([-.42, 3.10])                          # newel
    rise = (F2 - F0) / 9
    xw, yw = -1.155, 4.10
    treads = []
    # entry step, winders around the newel, straight flight forwards
    ang = np.radians(np.linspace(78, 180, 6))      # direction from newel, 90 = rearwards, 180 = offside

    def ray(a):
        d = A([np.cos(a), np.sin(a)])
        t = []
        if d[1] > 1e-6:
            t.append((yw - n0[1]) / d[1])
        if d[0] < -1e-6:
            t.append((xw - n0[0]) / d[0])
        return n0 + d * min(t)
    for i in range(5):
        a, b = ray(ang[i]), ray(ang[i + 1])
        p = [n0, a]
        if a[1] > yw - 1e-6 and b[0] < xw + 1e-6 and not (b[1] > yw - 1e-6):
            p.append(A([xw, yw]))
        p.append(b)
        treads.append(A(p))
    ys = np.linspace(3.10, 2.335, 4)
    for i in range(3):
        treads.append(A([(n0[0], ys[i]), (xw, ys[i]), (xw, ys[i + 1]), (n0[0], ys[i + 1])]))
    for i, p in enumerate(treads):
        z = F0 + rise * (i + 1)
        c = p.mean(0)
        q = p + (p - c) * .02
        g = extrude(q, .035, at=(0, 0, z - .035), bevel=.004, back=True).uvbox(.40)
        M.add(g, "floor_slats", I)
        # riser under the leading edge + bright nosing
        a, b = p[0], p[1]
        d = unit(b - a)
        nn = A([d[1], -d[0]])
        if (nn @ (c - a)) > 0:
            nn = -nn
        m = (a + b) / 2
        L = np.linalg.norm(b - a)
        rot = np.degrees(np.arctan2(d[1], d[0]))
        M.add(rbox(L, .014, rise, .003).rot("z", rot).move(m[0], m[1], z - rise / 2 - .005), "trim_gloss", I, CREAM)
        M.add(rbox(L, .040, .012, .004).rot("z", rot).move(m[0] - nn[0] * .008, m[1] - nn[1] * .008, z + .001), "metal_alu", I)
    # curved inner stringer / panel seen from the platform
    M.add(tube([(n0[0], n0[1], F0), (n0[0], n0[1], F2 + .90)], .026, 12), "metal_chrome", I)
    M.add(rbox(.03, .78, 1.0, .01, at=(-.415, 2.72, F0 + 1.55)), "trim_gloss", I, CREAM)
    M.add(rbox(.72, .03, 2.0, .01, at=(-.79, PB + .02, F0 + 1.0)), "trim_gloss", I, CREAM)
    # sweeping handrails
    a = np.linspace(80, 180, 14)
    P = [(n0[0] + (.66 * np.cos(np.radians(t)) if t > 90 else .1 * np.cos(np.radians(t))) * 1.0, min(4.04, n0[1] + .93 * np.sin(np.radians(t))), F0 + .95 + (t - 80) / 100 * rise * 5) for t in a]
    P += [(-1.085, 2.75, F0 + .95 + rise * 6.6), (-1.085, 2.36, F0 + .95 + rise * 8)]
    M.add(tube(catmull(P, 3), .015, 8), "metal_chrome", I)
    M.add(tube(catmull([(-.10, 4.04, F0 + .55), (-.12, 4.05, F0 + 1.1), (-.30, 4.05, F0 + 1.35)], 5), .013, 7), "metal_chrome", I)


def cabin(M, uv):
    I = "interior"
    cb = Body(lambda x, y, z: cabf(x, y, z) + .035, LO, HI, .04, False)
    g = Body(cabf, (-1.3, -4.3, .4), (.1, -2.4, 2.5), .036, False).mesh(off=-.035)
    lab = np.zeros(len(g.F), int)
    g, lab = split(g, lab, pfront(offset2(CABW, .003), lambda P: P[:, 1] < -3.7), 9, cb)
    g, lab = split(g, lab, pside(offset2(CABS, .003), 1.0, -1), 9, cb)
    g, lab = split(g, lab, lambda P: np.where(np.abs(P[:, 0]) < .1, sd_poly(P[:, 1], P[:, 2], offset2(CABN, .003)), .5), 9, cb)
    g, lab = split(g, lab, pfront(rrect(-.94, 1.62, -.16, 2.20, .06), lambda P: P[:, 1] > -2.65), 9, cb)
    g, lab = split(g, lab, lambda P: P[:, 2] - .98, 9, cb)
    g, lab = split(g, lab, lambda P: 2.33 - P[:, 2], 1, cb, [0])
    for k, c in ((0, "#2c4636"), (1, CREAM)):
        M.add(simplify(compact(Geo(g.V, g.F[lab == k], g.N)), .003, .03).flip(), "trim", I, c)
    # cab window frames
    for w, pi, po in ((CABW, cb.front, B.front), (CABS, lambda y, z: cb.side(y, z, -1), lambda y, z: B.side(y, z, -1))):
        q, r = reveal(w)
        Pi, Po = pi(q[:, 0], q[:, 1]), po(r[:, 0], r[:, 1])
        frame(M, Pi, Po - B.normal(Po) * .0095, cb)
    q, r = reveal(CABN)
    X = lambda u, b: b.cast(np.stack([np.full_like(u[:, 0], .30), u[:, 0], u[:, 1]], -1), (-1, 0, 0), .6)
    Pi, Po = X(q, cb), X(r, B)
    frame(M, Pi, Po - B.normal(Po) * .0095, cb)
    M.add(rbox(1.12, 1.56, .03, .005, at=(-.60, -3.33, 1.0)), "trim", I, "#1a1a19")
    # bulkhead glass between cab and saloon
    M.add(quad((-.55, BH + .01, 1.91), (1, 0, 0), (0, 0, 1), .80, .60, (0, 0, 1, 1)), "glass_body", I)
    M.add(sweep([(-.94, BH + .01, 1.62), (-.16, BH + .01, 1.62), (-.16, BH + .01, 2.20), (-.94, BH + .01, 2.20)], [(-.02, -.05), (.02, -.05), (.02, .05), (-.02, .05)], up=(0, 1, 0), closed=True, smooth=30), "trim", I, GREEN)
    # driver's seat
    M.add([cushion(.48, .46, .13, .05, 3, (-.62, -2.98, 1.40)), cushion(.46, .10, .46, .045, 3).rot("x", -8).move(-.62, -2.72, 1.68)], "trim_gloss", I, "#26241f")
    M.add([rbox(.34, .34, .34, .03, 2, at=(-.62, -2.98, 1.17))], "trim", I, "#141414")
    # dash shelf, instrument, switch box
    M.add([rbox(1.00, .24, .06, .02, 2, at=(-.60, -3.94, 1.535)), rbox(1.00, .05, .40, .01, at=(-.60, -3.99, 1.32))], "trim", I, "#22352a")
    M.add(rbox(.24, .12, .18, .03, 3, at=(-.60, -3.90, 1.635)), "trim_gloss", I, "#0d0d0d")
    dial_face(M, uv["dial"], (-.60, -3.835, 1.640), .068, tilt=10)
    M.add(rbox(.16, .10, .12, .02, 2, at=(-.94, -3.88, 1.60)), "trim_gloss", I, "#0d0d0d")
    for k in range(4):
        M.add(fixout(lathe([(.008, 0), (.006, .022), (0, .024)], 8, "y"), 1).move(-.985 + .03 * k, -3.832, 1.60), "metal_chrome", I)
    # large near-flat wheel
    lean = 24
    p = A([-.62, -3.42, 1.655])
    tilt_node(M, "steering_wheel", p, lean)
    a, b, c = steering(.265, .014, (45, 135, 225, 315), .035, .050, 56)     # spokes clear of the speedometer
    M.add(a, "trim_gloss", "steering_wheel", "#0c0c0c")
    M.add(b, "trim_gloss", "steering_wheel", "#101010")
    M.add(c, "trim_gloss", "steering_wheel", "#0c0c0c")
    d = A([0, np.sin(np.radians(lean)), np.cos(np.radians(lean))])
    M.add(tube([p - d * .05, p - d * .66], .030, 12), "trim_gloss", I, "#101010")
    M.add(tube([p - d * .10, p - d * .09 + [.20, 0, .03]], .008, 6), "metal_chrome", I)
    M.add(ball(.016, p - d * .09 + [.20, 0, .03], 8, 6), "trim_gloss", I, "#0a0a0a")
    M.add(tube(catmull([(-.95, -3.05, 1.02), (-.95, -3.10, 1.30), (-.95, -3.16, 1.46)], 4), .012, 6), "metal_chrome", I)
    M.add(ball(.026, (-.95, -3.165, 1.485), 10, 7), "trim_gloss", I, "#7a1016")
    for x in (-.78, -.50):
        M.add(rbox(.10, .02, .14, .006).rot("x", -35).move(x, -3.80, 1.10), "rubber", I)
    M.add(rbox(.05, .05, .05, .01, at=(-.30, -3.0, 2.39)), "emit_dash", I)


def xmas(M):
    # wreath on the radiator
    fol, bl = wreath(.200, .058, 420, seed=5, bulbs=18)
    q = B.front(.15, 1.12)
    M.add(fol.move(.15, q[1] - .045, 1.10), "trim")
    M.add(bl.move(.15, q[1] - .045, 1.10), "emit_fairy")
    # fairy lights looped round the upper-deck windows, inside
    ib = Body(lambda x, y, z: saloon(x, y, z) + IN, LO, HI, .034, False)
    I = "interior"
    pts = []
    ysd = [-3.60] + PIL + [3.76]
    runs = []
    for sg in (1, -1):
        r = []
        for a, b in zip(ysd[:-1], ysd[1:]):
            k = np.linspace(0, 1, 9)[:-1]
            y = a + (b - a) * k
            z = 3.925 - .055 * 4 * k * (1 - k)
            r.append(np.c_[y, z])
        r = np.concatenate(r)
        P = ib.side(r[:, 0], r[:, 1], sg)
        runs.append(P + ib.normal(P) * -.016)
    x = np.linspace(-.98, .98, 17)
    z = 3.915 - .045 * np.abs(np.sin((x + .98) / 1.96 * np.pi * 2))
    P = ib.front(x, z)
    runs.append(P - ib.normal(P) * .016)
    for sg in (-1, 0, 1):
        z = np.linspace(3.90, 3.14, 6)
        P = ib.front(np.full_like(z, sg * .985 if sg else 0.0), z)
        runs.append(P - ib.normal(P) * .016)
    # along the sills too, so the windows are framed in light
    x = np.linspace(-.98, .98, 15)
    P = ib.front(x, np.full_like(x, 3.105))
    runs.append(P - ib.normal(P) * .018)
    rng = np.random.default_rng(1)
    bulbs = []
    for P in runs:
        M.add(tube(P, .0022, 3, caps=False), "trim", I, "#1d3a24")
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for t in np.arange(.05, d[-1], .135):
            c = A([np.interp(t, d, P[:, i]) for i in range(3)])
            bulbs.append(ball(.0095, c + [0, 0, -.010], 4, 3, 1.35))
    M.add(bulbs, "emit_fairy", I)


def empties(M):
    e = M.empty
    e("cam_driver", (-.62, -3.02, 2.06))
    e("cam_upper_front", (.62, -3.24, F2 + 1.17))
    e("cam_upper_front_R", (-.62, -3.24, F2 + 1.17))
    e("cam_passenger", (.68, -.60, F1 + 1.17))
    e("cam_platform", (.45, 3.55, F0 + 1.60))
    e("door", (1.95, 3.60, 0))
    e("stairs_bottom", (.10, 3.62, F0))
    e("stairs_top", (0, 2.05, F2))
    e("seat_driver", (-.62, -2.98, 1.47))
    i = 1
    for x, y in M.seats:
        for dx in (-.21, .21):
            e("seat_upper_%d" % i, (x + dx, y, F2 + .50))
            i += 1
    i = 1
    for r in range(4):
        for x in (-.70, .70):
            for dx in (-.21, .21):
                e("seat_lower_%d" % i, (x + dx, -1.98 + r * .715, F1 + .50))
                i += 1


if __name__ == "__main__":
    import time
    t = time.time()
    M, tx = build()
    print({n: M.tris(n) for n in M.nodes}, M.tris(), round(time.time() - t, 1))
    M.bake_ao(rays=64)
    M.bake_light(M.lights, (1, .74, .44))
    M.write(sys.argv[1], tx)
    print(round(time.time() - t, 1))
