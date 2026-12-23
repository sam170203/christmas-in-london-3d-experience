"""Contemporary rounded red double-decker with diagonal glazing. Invented design, no marque."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from PIL import Image, ImageDraw
from shapely.geometry import Polygon
from shapely.ops import unary_union
from vlib.geo import *
from vlib.sdf import *
from vlib.kit import *
from vlib.model import Model, lin
from vlib import tex, ads

WF, WR, RT = -2.86, 3.02, .485
F1, F2 = .36, 2.44
HW = 1.262
HS = prof([(.1, 1.17), (.3, 1.222), (.6, 1.250), (1.1, 1.260), (2.5, 1.260), (3.2, 1.243), (3.7, 1.205), (4.1, 1.135), (4.5, 1.03)], .09)
TOP = prof([(-5.6, 3.55), (-5.35, 3.86), (-5.0, 4.13), (-4.5, 4.29), (-3.6, 4.375), (-2.0, 4.395), (3.8, 4.395), (4.6, 4.33), (5.1, 4.19), (5.6, 3.92)], .20)
YF = prof([(.1, -5.36), (.35, -5.465), (.8, -5.500), (1.4, -5.490), (2.4, -5.385), (3.2, -5.200), (3.8, -4.985), (4.4, -4.68)], .12)
YR = prof([(.1, 5.40), (.4, 5.475), (1.0, 5.500), (2.4, 5.480), (3.3, 5.380), (3.9, 5.230), (4.4, 5.02)], .12)
ARCH = .565


def f(x, y, z):
    ax = np.abs(x)
    q = np.clip(ax / 1.2, 0, 1.4)
    d = smax(ax - HS(z), z - (TOP(y) - .10 * q ** 2.6), .26)
    d = smax(d, YF(z) + .50 * q ** 3.6 - y, .22)
    d = smax(d, y - (YR(z) - .34 * q ** 4), .20)
    return smax(d, .27 - z, .05)


B = Body(f, (-1.3283, -5.62, .1771), (1.33, 5.62, 4.50), .027, sym=False)


def union(*ps, r=.10):
    u = unary_union([Polygon(p) for p in ps])
    u = u.buffer(r, join_style=1).buffer(-2 * r, join_style=1).buffer(r, join_style=1)       # round every corner both ways
    return A(u.exterior.coords)[:-1]


UP = [(-4.93, 2.98), (4.72, 2.98), (4.72, 3.74), (-4.80, 3.74)]
OFFS = union(UP, [(-3.72, 1.40), (3.40, 1.40), (3.40, 2.20), (-3.72, 2.20)], [(2.35, 1.80), (3.40, 1.80), (4.72, 3.30), (3.55, 3.30)])           # driver's side
NEAR = union(UP, [(1.00, 1.40), (3.30, 1.40), (3.30, 2.20), (1.00, 2.20)], [(2.30, 1.80), (3.30, 1.80), (4.72, 3.30), (3.55, 3.30)])
NEAR2 = rrect(-3.30, 1.40, -.66, 2.20, .10)
DOOR1 = rrect(-4.86, .40, -3.62, 2.30, .06)
DOOR2 = rrect(-.52, .40, .84, 2.30, .06)
CAB = rpoly([(-4.98, 1.20), (-3.90, 1.36), (-3.90, 2.20), (-4.90, 2.20)], .09)
WS = rpoly([(-1.10, 1.16), (0, 1.03), (1.10, .92), (1.06, 2.32), (-1.06, 2.32)], [.14, .5, .14, .12, .12])
WSB = rpoly([(-1.16, .60), (1.16, .60), (1.16, 2.38), (-1.16, 2.38)], [.10, .10, .12, .12])
BL = rrect(-.72, 2.475, .72, 2.775, .05)
UF = rpoly([(-1.08, 2.90), (1.08, 2.90), (1.00, 3.82), (-1.00, 3.82)], [.12, .12, .2, .2])
RW = union([(-.86, 2.98), (.86, 2.98), (.78, 3.76), (-.78, 3.76)], [(.30, 1.52), (.90, 1.52), (.90, 2.30), (.20, 3.20), (-.62, 3.20)], r=.10)
HEAD = rpoly([(.66, .66), (1.09, .70), (1.10, .84), (.70, .80)], .035)
TAIL = rrect(.93, .86, 1.055, 1.66, .045)
GRI = rrect(-.74, .56, .74, 1.24, .06)


def shell():
    s = Shell(B)
    s.cut("void", lambda P: np.minimum(*[np.where(np.abs(P[:, 0]) > .74, np.hypot(P[:, 1] - y, P[:, 2] - RT) - ARCH, .5) for y in (WF, WR)]))
    s.cut("glass", pside(OFFS, .9, -1))
    s.cut("glass", pside(CAB, .9, -1))
    for w in (NEAR, NEAR2, DOOR1, DOOR2):
        s.cut("glass", pside(w, .9, 1))
    fr, re = (lambda P: P[:, 1] < -4.9), (lambda P: P[:, 1] > 4.8)
    s.cut("glass", pfront(WS, fr))
    s.cut("glass", pfront(UF, lambda P: P[:, 1] < -4.5))
    s.cut("glass", pfront(RW, re))
    ax = lambda P: np.c_[np.abs(P[:, 0]), P[:, 1:]]
    s.cut("head", lambda P: np.where(P[:, 1] < -4.7, sd_poly(np.abs(P[:, 0]), P[:, 2], HEAD), .5), "body")
    s.cut("tail", lambda P: np.where(P[:, 1] > 4.7, sd_poly(np.abs(P[:, 0]), P[:, 2], TAIL), .5), "body")
    s.cut("band", pfront(WSB, fr), "body")
    s.cut("band", pfront(offset2(BL, .05), fr), "body")
    s.cut("grille", pfront(GRI, re), "body")
    s.cut("under", lambda P: P[:, 2] - .30, "body")
    return s


def build():
    glow = dict(c=(1, 1, 1), r=.25, e=(1, 1, 1), s=2.6)
    M = Model("bus_modern", dict(paint_body=dict(c="#a80f17", r=.16), glass_body=dict(a=.30), trim_print=dict(c=(1, 1, 1), r=.35), emit_blind_front=glow, emit_blind_side=glow, emit_blind_rear=glow,
                                 emit_interior=dict(e=(1, .80, .56), s=3.2)))
    s = M.shell = shell()
    M.B = B
    M.lights = []
    front, rear = (lambda x, z: B.front(x, z)), (lambda x, z: B.rear(x, z))
    T = dict(tol=.0026, nw=.014, lips=False)
    M.add([s.panel("body", **T)], "paint_body")
    M.add(s.panel("band", **T), "trim_gloss", c="#08090a")
    M.add(s.panel("under", tol=.01, lips=False), "trim", c="#0a0a0a")
    g = s.panel("glass", tol=.0035, nw=.03, lips=False)
    M.add(g, "glass_body")
    for w, sg in ((OFFS, -1), (CAB, -1), (NEAR, 1), (NEAR2, 1), (DOOR1, 1), (DOOR2, 1)):
        g = gasket(w, lambda y, z, sg=sg: B.side(y, z, sg), B, .040, .006, .10, tol=.003)
        M.add(g, "trim_gloss", c="#070808")
    for w, pl in ((WS, front), (UF, front), (RW, rear)):
        M.add(gasket(w, pl, B, .040, .006, .08, tol=.003), "trim_gloss", c="#070808")
    # black divisions behind the bonded glass
    def bar(sg, y0, z0, y1, z1, w=.07, n=5):
        t = np.linspace(0, 1, n)
        P = B.side(y0 + (y1 - y0) * t, z0 + (z1 - z0) * t, sg)
        N = B.normal(P)
        M.add(strip(P + N * .001, N, w, .004, tol=.002), "trim_gloss", c="#070808")
    for sg in (1, -1):
        for y in (-3.5, -2.1, -.7, .7, 2.1, 3.5):
            bar(sg, y, 2.99, y, 3.73)
        bar(sg, 2.42, 2.0, 3.62, 3.18, .05)
        for y in ((-2.35, -.95, .55, 2.0) if sg < 0 else (-1.98, 2.1)):
            bar(sg, y, 1.41, y, 2.19)
    for w in (DOOR1, DOOR2):
        ym = w[:, 0].mean()
        bar(1, ym, .41, ym, 2.29, .075, 6)
        for d in (-1, 1):
            y = ym + d * (np.ptp(w[:, 0]) / 2 - .04)
            bar(1, y, .41, y, 2.29, .06, 6)
        for z in (.45, 2.25):
            bar(1, w[:, 0].min() + .02, z, w[:, 0].max() - .02, z, .07, 3)
        for d in (-.09, .09):
            z = np.linspace(.95, 1.75, 5)
            P = B.side(np.full(5, ym + d), z, 1)
            M.add(tube(P + [.035, 0, 0], .013, 5), "trim_gloss", c="#d9a514")
    z = np.linspace(1.05, 2.31, 6)
    # shut lines and skirt panels
    for sg in (1, -1):
        for z in (.405, 2.84):
            y = np.linspace(-4.7, 4.9, 12)
            y = y[(np.abs(y - WF) > .62) & (np.abs(y - WR) > .62)] if z < 1 else y
            seg = np.split(y, np.flatnonzero(np.diff(y) > 1.3) + 1) if z < 1 else [y]
            for q in seg:
                if len(q) > 1:
                    P = B.side(q, np.full(len(q), z), sg)
                    M.add(strip(P, B.normal(P), .008, .0016, tol=.002), "trim", c="#3a0508")
        for y in (-1.2, 1.1, 2.2, 4.2) if sg < 0 else (-1.6, 1.4, 4.2):
            bar_z = np.linspace(.33, 1.36, 4)
            P = B.side(np.full(4, y), bar_z, sg)
            M.add(strip(P, B.normal(P), .008, .0016, tol=.002), "trim", c="#3a0508")
    for wy in (WF, WR):
        t = np.radians(np.linspace(-14, 194, 26))
        for sg in (1, -1):
            P = B.side(wy + ARCH * np.cos(t), RT + ARCH * np.sin(t), sg)
            M.add(strip(P, B.normal(P), .034, .012, tol=.002), "trim", c="#0a0a0b")
        g = arch_liner(0, wy, RT, ARCH + .004, .60, HW - .03, 14)
        M.add([g, g.mx()], "trim", c="#080808")
    # ---- lamps
    g = s.panel("head", tol=.002, lips=False)
    M.add(recess(g, .022), "trim_gloss", c="#1b1d20")
    M.add(g, "glass_lamp")
    for sg in (1, -1):
        for x, r in ((.80, .044), (.93, .044)):
            q = front(sg * x, .752)
            n = B.normal(q)
            yw = np.degrees(np.arctan2(n[0], -n[1])) * .5
            M.add(place(dome(r, .014, 12, 2), q - n * .012, yw), "emit_head")
        x = sg * np.linspace(.70, 1.06, 7)
        P = front(x, np.interp(np.abs(x), [.66, 1.09], [.676, .714]) + .010)
        N = B.normal(P)
        g = strip(P if sg > 0 else P[::-1], N if sg > 0 else N[::-1], .014, .004, tol=.001)
        g.UV[:] = .5
        M.add(g, "emit_head")
        q = front(sg * 1.115, .775)
        for z0, z1, m in ((1.42, 1.62, "emit_brake"), (1.17, 1.37, "emit_indicator"), (.90, 1.00, "emit_reverse")):
            z = np.linspace(z0, z1, 3)
            P = rear(np.full(3, sg * .992), z)
            N = B.normal(P)
            M.add(strip(P + N * .001, N, .085, .006), m)
        q = rear(sg * .80, 4.02)
        M.add(rbox(.16, .02, .04, .008, at=q + [0, .004, 0]), "emit_tail")
        yy = np.linspace(-4.3, 4.3, 5)
        for y in yy:
            q = B.side(y, .62 if abs(y - WF) > .6 and abs(y - WR) > .6 else 1.16, sg)
            M.add(rbox(.012, .09, .030, .004, at=q + [sg * .003, 0, 0]), "emit_side")
    M.add(s.panel("tail", tol=.002, lips=False), "emit_tail")
    g = s.panel("grille", tol=.003, lips=False)
    M.add(recess(g, .04), "trim", c="#050506")
    for z in np.linspace(.62, 1.18, 8):
        x = np.linspace(-.725, .725, 5)
        P = rear(x[::-1], np.full(5, z))
        N = B.normal(P)
        M.add(sweep(P - N * .012, [(.014, -.024), (.012, .006), (-.014, -.004)], up=N, prof_closed=False, smooth=40), "trim_gloss", c="#6f0a10")
    M.add(gasket(GRI, rear, B, .014, .005, .08, tol=.003), "trim_gloss", c="#1a0507")
    # ---- destination displays: amber LED
    fr, si = led("38", "PICCADILLY", 512, 104), led("38", "PICCADILLY", 384, 78)
    def disp(n, at, side, w, h, nrm, tilt=None):
        M.add(quad(at, side, tilt if tilt is not None else (0, 0, 1), w, h, (0, 0, 1, 1)), "emit_blind_" + n[6:], n)
    P = front(A([0, 0]), A([2.49, 2.76]))
    up = unit(P[1] - P[0])
    q = front(0, 2.625)
    M.node("blind_front", (0, 0, 0)), M.node("blind_side", (0, 0, 0)), M.node("blind_rear", (0, 0, 0))
    n = B.normal(q)
    disp("blind_front", q + n * .006, (1, 0, 0), 1.36, .276, None, up)
    q = B.side(-1.98, 2.02, 1)
    disp("blind_side", q + [.007, 0, 0], (0, 1, 0), 1.02, .207, None)
    q = rear(-.30, 2.66)
    P = rear(A([-.3, -.3]), A([2.55, 2.75]))
    disp("blind_rear", q + B.normal(q) * .008, (-1, 0, 0), .84, .171, None, unit(P[1] - P[0]))
    # ---- print: plates, roundel-free fleet name, festive side advert
    ims = {"plate_f": tex.plate("LK24 HMB"), "plate_r": tex.plate("LK24 HMB", True), **{k: v for k, v in list(ads.side_ads().items())[:2]}}
    at, uv = tex.atlas(ims, 1024)
    keys = [k for k in uv if not k.startswith("plate")]
    q0, q1 = front(0, .47), rear(0, .44)
    plates(M, ((0, q0[1] - .010, .47), -4), ((0, q1[1] + .010, .44), 4), uv, .52, .111)
    for sg, k in ((1, keys[0]), (-1, keys[-1])):
        u = uv[k]
        im = ims[k]
        w = 3.6
        h = w * im.size[1] / im.size[0]
        h = min(h, .50)
        q = B.side(.15, 2.575, sg)
        M.add(quad(q + [sg * .008, 0, 0], (0, sg, 0), (0, 0, 1), h * im.size[0] / im.size[1], h, u), "trim_print")
        M.add(rbox(.010, h * im.size[0] / im.size[1] + .03, h + .03, .003, at=q + [sg * .001, 0, 0]), "trim_gloss", c="#101010")
    # ---- mirrors, wipers
    for sg in (1, -1):
        q = B.side(-4.98, 2.36, sg)
        P = catmull([q + [0, 0, 0], q + [sg * .16, -.26, .06], q + [sg * .20, -.40, -.06], q + [sg * .20, -.42, -.18]], 4)
        M.add(tube(P, .018, 6), "trim_gloss", c="#0c0c0d")
        g = rbox(.21, .10, .40, .045, 2, at=q + [sg * .20, -.43, -.34])
        M.add(g, "trim_gloss", c="#0c0c0d")
        M.add(quad(q + [sg * .20, -.378, -.34], (-1, 0, 0), (0, 0, 1), .165, .34, (0, 0, 1, 1)), "metal_chrome")
    wiper(M, front, B, front(-.30, .99), (-.28, 1.18), (-1.00, 1.32))
    wiper(M, front, B, front(.62, .90), (.66, 1.02), (-.14, 1.17))
    # ---- wheels
    n = 28
    parts = [(tyre(RT, .30, .295, n, 0), "rubber", None), (rim_steel(.295, .30, .105, 24, .06), "trim_gloss", "#8b8e92"), (hubcap(.085, .07, .05, 14), "trim_gloss", "#5f6266"), (bolt_ring(.155, .045, 10, .013, .02, 5), "metal_alu", None, "F"),
             (tyre(RT, .29, .295, 20, 0).move(-.32, 0, 0), "rubber", None, "R"), (bolt_ring(.155, .045, 10, .013, .02, 5), "metal_alu", None, "R")]
    put_wheels(M, parts, WF, WR, 1.075, 1.075, RT)
    cabin(M)
    for sg in (1, -1):
        q = front(sg * .87, .752)
        M.empty("light_head_" + "LR"[sg < 0], q - [0, .02, 0])
        q = rear(sg * .99, 1.3)
        M.empty("light_tail_" + "LR"[sg < 0], q + [0, .02, 0])
    M.info = dict(length=11.0, width=2.52, height=4.395, wheelbase=WR - WF, track=2.15, wheelRadius=RT, steeringAxis=[0, 0, 1])
    return M, {"trim_print": at, "emit_head": tex.head_lens(), "emit_blind_front": (fr, fr), "emit_blind_side": (si, si), "emit_blind_rear": (si, si)}


def led(num, dest, w, h):
    """amber dot-matrix display"""
    k = 4
    a = Image.new("L", (w // k, h // k), 0)
    d = ImageDraw.Draw(a)
    H, W = h // k, w // k
    nw = int(W * .23)
    tex.text(d, (nw / 2, H / 2), num, tex.fit(d, num, "cabin-condensed", 700, nw * .9, H * .95), 255)
    tex.text(d, (nw + (W - nw) / 2, H / 2), dest, tex.fit(d, dest, "cabin-condensed", 700, (W - nw) * .94, H * .74), 255)
    v = np.kron(np.asarray(a, float) / 255, np.ones((k, k)))
    y, x = np.mgrid[0:v.shape[0], 0:v.shape[1]]
    dot = np.clip(1.5 - np.hypot(x % k - 1.5, y % k - 1.5) * .72, 0, 1)
    c = (v ** .8 * dot)[..., None] * A([255, 156, 26]) + A([7, 6, 5])
    return Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))


def cabin(M):
    I = "interior"
    def box(sx, sy, sz, at, c, m="trim"):
        M.add(rbox(sx, sy, sz, .004, at=at), m, I, c)
    slab_ = lambda x0, x1, y0, y1, z, c: M.add([grid(np.stack(np.broadcast_arrays(*[q[..., None] if False else q for q in (*np.meshgrid(np.linspace(x0, x1, 4), np.linspace(y0, y1, 14), indexing="ij"), np.full((4, 14), z))]), -1), np.broadcast_to(A([0, 0, 1.]), (4, 14, 3))),
                                               rbox(x1 - x0, y1 - y0, .05, .004, at=((x0 + x1) / 2, (y0 + y1) / 2, z - .027))], "trim", I, c)
    slab_(-1.17, 1.17, -4.95, 5.02, F1, "#3a3634")
    slab_(-1.20, 1.20, -4.90, 5.10, F2, "#3a3634")
    # linings: ceilings and side walls as simple warm surfaces just inside the shell
    cuts = [pside(w, .8, -1) for w in (OFFS, CAB)] + [pside(w, .8, 1) for w in (NEAR, NEAR2, DOOR1, DOOR2)] + [pfront(WS, lambda P: P[:, 1] < -4.7), pfront(UF, lambda P: P[:, 1] < -4.4), pfront(RW, lambda P: P[:, 1] > 4.6)]
    g = inner_skin(B, .05, cuts, .40, h=.045, tol=.005)
    g.C = np.where((g.V[:, 2] > 3.70)[:, None], lin("#e6dcc6"), np.where((g.V[:, 2] > F2 - .3)[:, None], lin("#cfc3aa"), lin("#b9ab92")))
    M.add(g, "trim", I)
    M.add(quad((0, .1, F2 - .06), (1, 0, 0), (0, -1, 0), 2.3, 9.7, (0, 0, 1, 1)), "trim", I, "#e6dcc6")
    for z, ys in ((F2 - .075, np.arange(-4.0, 4.9, 1.45)), (4.235, np.arange(-3.9, 4.6, 1.45))):
        for y in ys:
            for x in (-.42, .42):
                M.add(rbox(.075, 1.05, .022, .004, at=(x, y, z)), "emit_interior", I)
                M.lights.append(((x, y, z - .05), 1.5))
    # upper floor carried forward to the curved front, corner posts, and a rail under the front window
    x = np.linspace(-1.10, 1.10, 13)
    P = B.front(x, np.full(13, F2))
    q = np.r_[np.c_[x, P[:, 1] + .045], [[1.10, -4.5], [-1.10, -4.5]]]
    M.add(extrude(q, .04, at=(0, 0, F2 - .044)), "trim", I, "#3a3634")
    for sg in (1, -1):
        for x0, z0, z1 in ((1.09, 2.88, 3.86), (1.115, .95, 2.36)):
            z = np.linspace(z0, z1, 6)
            Q = B.front(np.full(6, sg * x0), z)
            M.add(tube(Q - B.normal(Q) * .062, .052, 8), "trim_gloss", I, "#17181a")
    x = np.linspace(-.98, .98, 9)
    Q = B.front(x, np.full(9, 3.06))
    M.add(tube(Q - B.normal(Q) * .14, .017, 6), "trim_gloss", I, "#d8a81c")
    def pair(x, y, z, face=1, c="#7c1420"):
        w = .86
        g = [rbox(w, .43, .12, .03, at=(0, 0, .42)), rbox(w, .09, .62, .03).rot("x", -9).move(0, .25, .78), rbox(w - .1, .10, .36, .01, at=(0, .10, .19))]
        g = merge(g)
        if face < 0:
            g.rot("z", 180)
        M.add(g.move(x, y, z), "trim", I, c)
        M.add(rbox(w - .1, .035, .035, .008, at=(x, y + face * .31, z + 1.11)), "trim_gloss", I, "#d8a81c")
    for i in range(11):
        y = -4.15 + i * .79
        for x in (-.74, .74):
            if x > 0 and 2.2 < y < 4.2:
                continue                                                       # stairwell
            pair(x, y, F2)
    for y in (-1.9, -1.1, 1.35, 2.15, 2.95, 3.75, 4.5):
        for x in (-.74, .74):
            pair(x, y, F1 + (.25 if y > 2 else 0))
    # staircase enclosure, driver's screen, poles
    M.add(extrude([(2.2, F1), (4.5, F2 + .02), (4.5, F2 + .95), (2.2, F1 + 1.0)], .05, (1, 0, 0), (0, 1, 0), (.42, 0, 0), .01), "trim", I, "#c9bda4")
    box(1.10, .05, 2.0, (-.62, -3.80, F1 + 1.0), "#2b2c2e")
    for x, y, z0, z1 in ((.55, -3.4, F1, F2), (-.30, -2.6, F1, F2), (.55, .95, F1, F2), (.55, -.62, F1, F2), (.3, 1.6, F2, 4.2), (-.3, -1.6, F2, 4.2), (.3, -3.2, F2, 4.2)):
        M.add(tube([(x, y, z0), (x, y, z1)], .017, 5, caps=False), "trim_gloss", I, "#d8a81c")
    # driver's place
    box(1.9, .42, .55, (-.1, -4.93, 1.02), "#141517")
    seat(M, -.62, -4.22, F1 + .55, .48, .46, .62, 8, "#1d1e21", seg=1)
    pos = A([-.62, -4.62, 1.30])
    tilt_node(M, "steering_wheel", pos, 28)
    a, b, c = steering(.225, .015, (90, 210, 330), .03, .05, 20)
    M.add([a, b, c], "trim_gloss", "steering_wheel", "#101113")
    M.add(tube([pos - A([0, np.sin(.489), np.cos(.489)]) * d for d in (.04, .35)], .03, 6), "trim_gloss", I, "#101113")
    M.empty("cam_driver", (-.62, -4.16, 1.86))
    M.empty("cam_passenger", (.74, 1.33, F1 + 1.20))
    M.empty("cam_upper_front", (.74, -4.10, F2 + 1.17))
    M.empty("door", (1.75, -4.24, 0))
    M.empty("seat_driver", (-.62, -4.22, F1 + .62))


if __name__ == "__main__":
    import time
    t = time.time()
    M, tx = build()
    print({n: M.tris(n) for n in M.nodes}, M.tris(), round(time.time() - t, 1), flush=True)
    M.bake_ao(rays=64)
    M.bake_light(M.lights, (1, .80, .56), gain=.5)
    M.write(sys.argv[1], tx)
