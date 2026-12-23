"""Vehicle parts shared by all builders."""
import numpy as np
from .geo import *
from .sdf import *
from .model import lin


class Q:
    """global detail switch: 0 = hero, 1 = lod1, 2 = lod2"""
    lod = 0


# ------------------------------------------------------------------ body shell
class Shell:
    def __init__(s, body, h=None):
        s.b = body
        s.g = body.mesh(h=h)
        s.lab = np.zeros(len(s.g.F), int)
        s.names = ["body"]

    def id(s, n):
        if n not in s.names:
            s.names.append(n)
        return s.names.index(n)

    def cut(s, name, gf, only=None):
        o = None if only is None else [s.id(k) for k in ([only] if isinstance(only, str) else only)]
        s.g, s.lab = split(s.g, s.lab, gf, s.id(name), s.b, o)
        return s

    def region(s, *names):
        m = np.isin(s.lab, [s.id(n) for n in names])
        return compact(Geo(s.g.V, s.g.F[m], s.g.N))

    def panel(s, *names, **k):
        g = s._panel(*names, **k)
        g.tag = "shell"
        return g

    def _panel(s, *names, tol=.0008, nw=.006, gap=.0045, edge=.002, depth=.016, mirror=True, lips=True):
        g = simplify(s.region(*names), tol, nw)
        if not len(g.F):
            return g
        if lips:
            if mirror and s.b.sym and np.any(np.abs(g.V[:, 0]) < 1e-6):
                return lip(mirror_half(g), gap, edge, depth, skip_x0=False)
            g = lip(g, gap, edge, depth)
        elif mirror and s.b.sym and np.any(np.abs(g.V[:, 0]) < 1e-6):
            return mirror_half(g)
        return merge([g, g.mx()]) if mirror and s.b.sym else g


def pside(poly, xmin=.25, sg=1):
    """cut field: outline in side view (y, z)"""
    return lambda P: np.where(P[:, 0] * sg > xmin, sd_poly(P[:, 1], P[:, 2], poly), .5)


def pfront(poly, cond):
    """outline in front view (x, z), limited by cond(P)"""
    return lambda P: np.where(cond(P), sd_poly(P[:, 0], P[:, 2], poly), .5)


def ptop(poly, cond):
    return lambda P: np.where(cond(P), sd_poly(P[:, 0], P[:, 1], poly), .5)


GASKET = A([(.012, -.003), (.0095, .0035), (0, .0058), (-.0095, .0035), (-.012, -.003)])      # open strip, right to left


def gasket(poly, place, body, w=.022, h=.006, step=.03, tol=.001, inset=0.0, closed=True, lift=0):
    """rubber / chrome strip along an outline on the body"""
    q = offset2(poly, inset) if inset else poly
    P, N = surf_loop(q, place, body, step, tol, closed, lift)
    pr = GASKET * A([w / .024, h / .0055])
    return sweep(P, pr, up=N, closed=closed, prof_closed=False, smooth=60)


def strip(P, N, w, h, closed=False, tol=.0006):
    P = A(P)
    return sweep(P, GASKET * A([w / .024, h / .0055]), up=N, closed=closed, prof_closed=False, smooth=60)


def arch_liner(cx, cy, cz, r, x_in, x_out, n=18, a0=2, a1=178):
    """wheel well: curved roof and inner wall (left side; mirror for the right)"""
    t = np.radians(np.linspace(a0, a1, n))
    c = np.stack([np.cos(t), np.sin(t)], 1)
    ring = lambda x, rr: np.stack([np.full(n, x), cy + rr * c[:, 0], cz + rr * c[:, 1]], 1)
    a = grid(np.stack([ring(x_out, r), ring(x_in, r)]), np.stack([np.stack([0 * t, -c[:, 0], -c[:, 1]], 1)] * 2))
    fix(a)
    ctr = np.repeat(A([[x_in, cy, cz]]), n, 0)
    b = grid(np.stack([ring(x_in, r), ctr]), np.stack([np.repeat(A([[1., 0, 0]]), n, 0)] * 2))
    fix(b)
    return merge([a, b])


def fix(g):
    """wind triangles to agree with their normals, drop degenerates"""
    fn = np.cross(g.V[g.F[:, 1]] - g.V[g.F[:, 0]], g.V[g.F[:, 2]] - g.V[g.F[:, 0]])
    bad = (fn * g.N[g.F].mean(1)).sum(1) < 0
    g.F = g.F.copy()
    g.F[bad] = g.F[bad][:, ::-1]
    g.F = g.F[np.linalg.norm(fn, axis=1) > 1e-12]
    return g


def recess(g, d, wall=None):
    """push a surface region in by d and close the step with walls that face into the opening"""
    f = g.copy()
    f.V = f.V - f.N * d
    out = [f]
    for L in boundary_loops(g):
        L = A(L)
        P, N = g.V[L], g.N[L]
        t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
        o = -unit(np.cross(t, N))
        m = len(L)
        i = np.arange(m)
        j = (i + 1) % m
        out.append(fix(Geo(np.r_[P + N * .001, P - N * d], np.r_[np.c_[i, i + m, j + m], np.c_[i, j + m, j]], np.r_[o, o])))
    out = merge(out)
    out.tag = g.tag
    return out


# ------------------------------------------------------------------ wheels (axis X, +X outside)
def tyre(R, w, rim, n=48, grooves=3):
    h = w / 2
    sh = min(.018, w * .12)
    # profile runs outboard (+h) to inboard, flipped at the end
    p = [(rim - .004, -h * .72), (rim + .004, -h * .82), (rim + (R - rim) * .30, -h * .97), (rim + (R - rim) * .55, -h),
         (R - sh * 1.3, -h * .95), (R - sh * .35, -h * .86), (R, -h * .72)]
    if grooves and Q.lod == 0:
        gw, gd = w * .025, .007
        for c in np.linspace(-.42, .42, grooves) * h:
            p += [(R + .001, c - gw), (R - gd, c - gw * .7), (R - gd, c + gw * .7), (R + .001, c + gw)]
    q = [p[6], p[5], p[3], p[1]]                    # the inboard sidewall is barely seen
    return lathe([(a, b) for a, b in p] + [(a, -b) for a, b in q], n, "x", smooth=42).rot("z", 180)


def rim_steel(rim, w, face, n=40, dish=.03, slots=8, hub=.06):
    """pressed steel wheel seen from outside; face = x of the bead edge"""
    p = [(0, face - dish * .4), (hub, face - dish * .4), (hub + .012, face - dish * .75), (rim * .52, face - dish * 1.15), (rim * .66, face - dish * .8),
         (rim * .80, face - dish * 1.5), (rim * .87, face - dish * 1.5), (rim * .90, face - .006), (rim * .96, face), (rim, face - .006), (rim + .004, face - .02)]
    return lathe(p[::-1], n, "x", smooth=50)


def hubcap(r, x, h=.03, n=32):
    t = np.linspace(0, np.pi / 2, 7)
    p = [(r * 1.02, x)] + [(r * np.cos(a), x + .006 + h * np.sin(a)) for a in t]
    return lathe(p, n, "x", smooth=60)


def rim_alloy(rim, face, n=36, spokes=5, w=.12, twin=False, depth=.05, back=-.06):
    gs = [lathe([(rim + .003, face - .016), (rim + .003, face - .003), (rim - .004, face), (rim - .016, face - .004), (rim - .024, face - .02), (rim - .03, back)][::-1], n, "x", smooth=40),
          lathe([(0, face - .012), (.030, face - .012), (.034, face - .018), (.055, face - .026), (.062, face - .06)][::-1], 20, "x", smooth=50)]
    rr = rim - .018
    for i in range(spokes):
        a = 360 * i / spokes
        for off in ((-.5, .5) if twin else (0,)):
            wa, wb = (w * .30, w * .26) if twin else (w * .55, w * .42)
            u0, u1 = off * w * .45, off * w * 1.25
            V = [(face - .024, -wa / 2 + u0, .04), (face - .024, wa / 2 + u0, .04), (face - .010, wb / 2 + u1, rr), (face - .010, -wb / 2 + u1, rr)]
            f = A(V)
            c = .007
            tp = f.copy()
            tp[[0, 3], 1] += c
            tp[[1, 2], 1] -= c
            bt = f - A([depth * .8, 0, 0])
            md = f - A([c, 0, 0])
            quads = [(tp, [0, 1, 2, 3])]
            g = [Geo(tp, [(0, 1, 2), (0, 2, 3)], np.repeat(A([[1., 0, 0]]), 4, 0))]
            for i0, i1, s in ((0, 3, -1), (1, 2, 1)):
                nn = A([0, s, 0.])
                g.append(Geo([tp[i0], tp[i1], md[i1], md[i0]], [(0, 1, 2), (0, 2, 3)], [(1, 0, 0), (1, 0, 0), nn, nn]))
                g.append(Geo([md[i0], md[i1], bt[i1], bt[i0]], [(0, 1, 2), (0, 2, 3)], [nn] * 4))
            gs.append(fix(merge(g)).rot("x", a))
    return merge(gs)


def brake(r, x, n=24):
    return lathe([(0, x - .02), (r, x - .02), (r, x), (0, x)], n, "x")


# ------------------------------------------------------------------ lamps (facing -Y)
def dome(r, h, n=24, rings=5, ax="y", sgn=-1):
    """shallow lens cap of radius r, height h, facing sgn*axis; UV = planar"""
    R = (r * r + h * h) / (2 * h)
    a = np.linspace(0, np.arcsin(min(1, r / R)), rings + 1)
    p = [(R * np.sin(t), sgn * (R * np.cos(t) - R + h)) for t in a]
    g = lathe(p, n, ax, smooth=80)
    k = {"y": (0, 2), "x": (1, 2), "z": (0, 1)}[ax]
    g.UV = g.V[:, k] / (2 * r) * A([1, -1]) + .5
    # normals must face outwards
    i = {"x": 0, "y": 1, "z": 2}[ax]
    if (g.N[:, i] * sgn).sum() < 0:
        g.N = -g.N
    return fix(g)


def headlamp(M, at, r=.088, bez=.013, tilt=0, node="body", ring="metal_chrome", yaw=0, lens_h=.022, n=32):
    """round sealed-beam lamp with chrome bezel"""
    n = n if Q.lod == 0 else (14 if Q.lod == 1 else 8)
    g = dome(r, lens_h, n, 4 if Q.lod == 0 else 1)
    if Q.lod == 0:
        t = np.linspace(0, np.pi, 8)
        b = lathe([(r + bez / 2 + bez / 2 * np.cos(a) * 1.0, -np.sin(a) * bez * .9) for a in t] + [(r + bez, .03)][:0], n, "y", smooth=80)
        t2 = lathe([(r + bez, 0), (r + bez, .05)], n, "y")
        b = merge([b, t2])
        fixout(b, 1)
        M.add(place(b, at, yaw, tilt), ring, node)
    M.add(place(g, at, yaw, tilt), "emit_head", node)


def fixout(g, ax):
    """radial-outward normals for ring lathes around an axis"""
    o = [k for k in range(3) if k != ax]
    s = (g.V[:, o] * g.N[:, o]).sum(1)
    return fix(g)


def place(g, at, yaw=0, tilt=0):
    return g.copy().rot("x", tilt).rot("z", yaw).move(at)


def lens(shape, at, up, side, h=.02, mat=None, bevel=.008):
    return extrude(shape, h, up, side, at, bevel)


# ------------------------------------------------------------------ cabin furniture
def cushion(sx, sy, sz, r=.05, seg=2, at=(0, 0, 0), puff=.012):
    g = rbox(sx, sy, sz, r, seg)
    h = A([sx, sy, sz]) / 2
    q = np.clip(1 - (g.V / h) ** 2, 0, 1)
    bul = np.sqrt(q[:, 0] * q[:, 1] + 1e-9)
    g.V[:, 2] += np.sign(g.V[:, 2]) * (np.abs(g.V[:, 2]) > h[2] * .5) * puff * bul
    g.N[:, 0] += .25 * g.V[:, 0] / h[0] * (np.abs(g.N[:, 2]) > .8) * puff / .02
    g.N[:, 1] += .25 * g.V[:, 1] / h[1] * (np.abs(g.N[:, 2]) > .8) * puff / .02
    g.N = unit(g.N)
    return g.move(at)


def ring_torus(R, r, n=40, m=10, axis="z"):
    t = np.arange(n) / n * 2 * np.pi
    P = np.stack([R * np.cos(t), R * np.sin(t), 0 * t], 1)
    if axis == "y":
        P = P[:, [0, 2, 1]]
    if axis == "x":
        P = P[:, [2, 0, 1]]
    return tube(P, r, m, closed=True)


def steering(R, r=.012, spokes=(90, 210, 330), dish=.05, hub=.045, n=48):
    """wheel in its own frame: rim in the XY plane, local +Z points at the driver"""
    gs = [ring_torus(R, r, n, 8)]
    sp = []
    for a in spokes:
        t = np.radians(a)
        c, s = np.cos(t), np.sin(t)
        P = catmull([(c * hub * .7, s * hub * .7, -dish), (c * R * .45, s * R * .45, -dish * .75), (c * R * .8, s * R * .8, -dish * .25), (c * R, s * R, 0)], 4 if n > 30 else 2)
        sp.append(sweep(P, circle(.011, 6, .004), up=(0, 0, 1), smooth=80))
    hb = lathe([(0, -dish - .03), (hub * .8, -dish - .03), (hub, -dish - .01), (hub, -dish + .008), (hub * .8, -dish + .02), (hub * .3, -dish + .026), (0, -dish + .026)], 24 if n > 30 else 14, "z", smooth=50)
    return gs[0], merge(sp), hb


def tilt_node(M, name, pos, lean):
    """node whose local Z is the steering column axis: leaning `lean` deg back from vertical towards the driver (+Y)"""
    R = rotm("x", -lean)
    M.node(name, pos, R)
    return R


# ------------------------------------------------------------------ Christmas dressing
def wreath(R=.16, r=.045, n=230, seed=2, bulbs=14, bow=True, facing=-1):
    """evergreen wreath facing -Y: (foliage, bow+berries, bulbs)"""
    rng = np.random.default_rng(seed)
    core = ring_torus(R, r * .55, 22, 6, "y")
    leaves = []
    for i in range(n):
        a = rng.uniform(0, 2 * np.pi)
        b = rng.uniform(-2.0, 2.0)
        c = A([np.cos(a), 0, np.sin(a)])
        nrm = unit(c * np.sin(b) + A([0, -1., 0]) * np.cos(b))
        tan = A([-np.sin(a), 0, np.cos(a)])
        d = unit(tan * rng.choice([1, 1, 1, -1]) * .75 + nrm * rng.uniform(.3, .9) + rng.normal(0, .25, 3))
        w = unit(np.cross(d, nrm))
        base = c * R + nrm * r * .35
        L, W = rng.uniform(.6, 1.1) * r * 1.15, r * .16
        tip = base + d * L
        mid = base + d * L * .45 + nrm * .004
        tone = rng.uniform(.55, 1.25)
        g = Geo([base, mid + w * W, tip, mid - w * W], [(0, 1, 2), (0, 2, 3)], [nrm, unit(nrm + w * .5), nrm, unit(nrm - w * .5)])
        fn = np.cross(g.V[1] - g.V[0], g.V[2] - g.V[0])
        if fn @ nrm < 0:
            g.F = g.F[:, ::-1]
        g.color(lin("#44804c") * tone)
        leaves.append(g)
    core.color(lin("#23492b"))
    red = []
    for k in range(9):
        a = rng.uniform(0, 2 * np.pi)
        p = A([np.cos(a), 0, np.sin(a)]) * (R + rng.uniform(-.4, .4) * r) + A([0, -r * .7, 0])
        red.append(ball(r * .19, p, 6, 4))
    if bow:
        z = -R
        for sg in (-1, 1):
            lp = catmull([(0, -r * .9, z), (sg * r * .9, -r * 1.25, z + r * .75), (sg * r * 1.7, -r * 1.0, z + r * .5), (sg * r * 1.6, -r * .9, z - r * .25), (sg * r * .7, -r * 1.1, z - r * .1), (0, -r * .95, z)], 4)
            red.append(sweep(lp, [(-r * .34, -.0012), (r * .34, -.0012), (r * .34, .0012), (-r * .34, .0012)], up=(0, -1, .01), smooth=30))
            tl = catmull([(0, -r * .9, z), (sg * r * .5, -r * 1.1, z - r * .9), (sg * r * .85, -r * .85, z - r * 2.0)], 4)
            red.append(sweep(tl, [(-r * .3, -.0012), (r * .3, -.0012), (r * .3, .0012), (-r * .3, .0012)], up=(0, -1, .01), smooth=30))
        red.append(rbox(r * .5, r * .35, r * .5, r * .1, at=(0, -r * 1.05, z)))
    red = merge(red).color(lin("#c01824"))
    bl = []
    for k in range(bulbs):
        a = 2 * np.pi * (k + .3) / bulbs
        p = A([np.cos(a), 0, np.sin(a)]) * (R + (.45 if k % 2 else -.35) * r) + A([0, -r * .85, 0])
        bl.append(ball(.0055, p, 5, 3))
    return merge([core] + leaves + [red]), merge(bl)


def ball(r, at=(0, 0, 0), n=10, m=6, sz=1):
    a = np.linspace(-np.pi / 2, np.pi / 2, m + 1)
    g = lathe([(r * np.cos(t), r * sz * np.sin(t)) for t in a], n, "z", smooth=89)
    return g.move(at)


def bolt_ring(r, x, n, br=.011, h=.012, m=6):
    gs = []
    for i in range(n):
        a = 2 * np.pi * i / n
        gs.append(lathe([(br, x), (br, x + h), (br * .7, x + h * 1.15), (0, x + h * 1.15)], m, "x", smooth=30).move(0, r * np.cos(a), r * np.sin(a)))
    return merge(gs)


def quad(at, side, up, w, h, uv, bulge=0):
    """textured rectangle centred at `at`: side = reading direction, up = text up"""
    side, up = unit(side), unit(up)
    n = np.cross(side, up)
    at = A(at, float)
    V = [at - side * w / 2 - up * h / 2, at + side * w / 2 - up * h / 2, at + side * w / 2 + up * h / 2, at - side * w / 2 + up * h / 2]
    u0, v0, u1, v1 = uv
    return Geo(V, [(0, 1, 2), (0, 2, 3)], [n] * 4, [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])


def plates(M, front, rear, uv, w=.52, h=.112, node="body", mat="trim_print"):
    """front (at, tilt) facing -Y and rear facing +Y"""
    if front is not None:
        at, t = front
        g = [quad((0, -.007, 0), (1, 0, 0), (0, 0, 1), w, h, uv["plate_f"])]
        M.add(merge(g).rot("x", t).move(at), mat, node)
        M.add(rbox(w + .012, .012, h + .012, .004).rot("x", t).move(at), "trim", node, c="#101010")
    if rear is not None:
        at, t = rear
        g = quad((0, .007, 0), (-1, 0, 0), (0, 0, 1), w, h, uv["plate_r"])
        M.add(g.rot("x", t).move(at), mat, node)
        M.add(rbox(w + .012, .012, h + .012, .004).rot("x", t).move(at), "trim", node, c="#101010")


def inner_skin(body, off, cuts, zmin, h=.028, tol=.002, extra=None):
    """inside lining: offset surface, windows cut out, facing the cabin"""
    g = body.mesh(off=-off, h=h)
    lab = np.zeros(len(g.F), int)
    B = Body(lambda x, y, z: body.f(x, y, z) + off, body.lo, body.hi, h, body.sym)
    for c in cuts:
        g, lab = split(g, lab, c, 1, B)
    g, lab = split(g, lab, lambda P: P[:, 2] - zmin, 1, B)
    if extra is not None:
        g, lab = split(g, lab, extra, 1, B)
    g = compact(Geo(g.V, g.F[lab == 0], g.N))
    g = simplify(g, tol, .02)
    g = mirror_half(g) if body.sym else g
    return g.flip()


# ------------------------------------------------------------------ assembly helpers
def both(g):
    return merge([g, g.mx()])


def glaze(M, B, poly, plc, mirror, bright=.007, rub=.021, h=.0065, step=.03, inner=True):
    """rubber surround, reveal and optional bright filler strip round one window"""
    m = both if mirror else (lambda g: g)
    M.add([m(gasket(poly, plc, B, rub, h, step))] + ([m(gasket(offset2(poly, -.006), plc, B, .012, .012, step, lift=-.012))] if inner else []), "rubber")
    if bright:
        M.add(m(gasket(poly, plc, B, bright, .0045, step, lift=.0042)), "metal_chrome")


def panes(M, s, names, tol=.0012, inset=.007, mat="glass_body"):
    for n in names:
        g = s.panel(n, tol=tol, nw=.02, lips=False)
        g.V -= g.N * inset
        M.add(g, mat)


def arches(M, B, defs, x_in, x_out, lipmat="trim", w=.013, h=.006, c="#0b0b0b", mat_c="#080808", a=(-6, 186)):
    """defs: [(y, z, r)]: lip strip on the body edge plus wheel well"""
    for wy, zc, r in defs:
        t = np.radians(np.linspace(a[0], a[1], 40))
        P = B.side(wy + (r + .0025) * np.cos(t), zc + (r + .0025) * np.sin(t))
        if lipmat:
            M.add(both(strip(P, B.normal(P), w, h, tol=.001)), lipmat, c=c if lipmat.startswith("trim") else None)
        M.add(both(arch_liner(0, wy, zc, r + .004, x_in, x_out)), "trim", c=mat_c)


def put_wheels(M, parts, WF, WR, xf, xr, RT):
    """parts: [(geo, material, colour)] modelled for the left side (+X outboard)"""
    for nm, x, y in (("FL", xf, WF), ("FR", -xf, WF), ("RL", xr, WR), ("RR", -xr, WR)):
        n = "wheel_" + nm
        M.node(n, (x, y, RT))
        for p in parts:
            g, mt, c = p[:3]
            only = p[3] if len(p) > 3 else None
            if only and only != nm[0]:
                continue
            M.add(g if x > 0 else g.copy().rot("z", 180), mt, n, c)


def blade(plan, z, prof_, sgn, mat_up=(0, 0, 0)):
    """bumper: profile swept along a plan curve [(x, y)] at height z, facing sgn*Y"""
    P = np.c_[plan, np.full(len(plan), z)]
    return sweep(simplify_path(P, .0008), prof_, up=(0, sgn, .001), smooth=50)


def seat(M, x, y, z, w=.50, d=.50, hb=.58, lean=12, c="#222", mat="trim_gloss", node="interior", head=True, r=.055, seg=3, face=1):
    """bucket seat; face=1 looks forwards (-Y)"""
    g = [cushion(w, d, .13, r, seg, (0, 0, 0)), cushion(w * .95, .12, hb, r, seg).rot("x", -lean).move(0, d * .5 + .03, hb * .5 - .02)]
    if head:
        g.append(cushion(w * .52, .09, .17, .035, seg).rot("x", -lean).move(0, d * .5 + .03 + np.sin(np.radians(lean)) * hb * .62, hb + .07))
    g = merge(g)
    if face < 0:
        g.rot("z", 180)
    M.add(g.move(x, y, z), mat, node, c)


def dial_face(M, uvr, at, r, node="interior", tilt=7, ring="metal_chrome"):
    d = dome(r, .001, 28, 1, "y", 1)
    d.UV = np.stack([uvr[0] + (uvr[2] - uvr[0]) * (.5 - d.V[:, 0] / (2 * r)), uvr[1] + (uvr[3] - uvr[1]) * (.5 - d.V[:, 2] / (2 * r))], 1)
    M.add(d.rot("x", tilt).move(at), "emit_dial", node)        # printed face, softly lit from behind
    if ring:
        M.add(ring_torus(r * 1.04, .004, 28, 6, "y").rot("x", tilt).move(A(at) + [0, .003, 0]), ring, node)


def wiper(M, plc, B, p0, a, b, node="body"):
    """pivot p0; blade between front-view points a, b on the screen"""
    k = np.linspace(0, 1, 7)[:, None]
    q = A(a) * (1 - k) + A(b) * k
    bl = plc(q[:, 0], q[:, 1])
    N = B.normal(bl)
    bl = bl + N * .010
    M.add(sweep(bl, [(-.004, -.008), (.004, -.008), (.002, .005), (-.002, .005)], up=N), "rubber", node)
    mid = bl[3] + N[3] * .010
    p0 = A(p0)
    M.add([tube(catmull([p0 + [0, 0, .012], p0 * .5 + mid * .5 + N[3] * .014, mid], 4), .004, 5), fixout(lathe([(.011, -.01), (.011, .012), (.006, .018), (0, .019)], 10, "z"), 2).move(p0)], "trim_gloss", node, "#0b0b0b")
