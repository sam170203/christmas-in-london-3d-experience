"""Static street props: a parked roadster bicycle with a wicker basket, and a pedicab dressed in fairy lights."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from vlib.geo import *
from vlib.kit import *
from vlib.model import Model, lin
from vlib import tex


def xpanel(poly, h, s, x, bevel=0.0, back=True):
    """(y, z) outline extruded sideways: s = 1 towards the left, -1 towards the right"""
    return extrude(A(poly) * [s, 1], h, (s, 0, 0), (0, s, 0), (x, 0, 0), bevel, back)


def low_wheel(at, R):
    return ring_torus(R - .022, .024, 14, 3, "x").move(at), ("trim", "#141415")


def cycle_wheel(R, tr=.019, spokes=28, hub=.03, seed=0):
    """(tyre, rim, spokes + hub) in the YZ plane, axle along X"""
    ty = ring_torus(R - tr, tr, 40, 8, "x")
    rim = fixout(lathe([(R - 2 * tr - .012, -.011), (R - 2 * tr + .004, -.013), (R - 2 * tr + .004, .013), (R - 2 * tr - .012, .011)], 40, "x"), 0)
    r2 = rim.copy()
    r2.N = -r2.N
    r2 = fix(r2)
    sp = []
    for i in range(spokes):
        a = 2 * np.pi * i / spokes
        b = a + (.34 if i % 4 < 2 else -.34)
        x = hub if i % 2 else -hub
        sp.append(tube([(x, .020 * np.cos(b), .020 * np.sin(b)), (0, (R - 2 * tr) * np.cos(a), (R - 2 * tr) * np.sin(a))], .0013, 3, caps=False))
    sp.append(lathe([(0, -hub - .02), (.012, -hub - .02), (.012, -hub), (.026, -hub), (.026, -hub + .006), (.014, -hub + .010), (.014, hub - .010), (.026, hub - .006), (.026, hub), (.012, hub), (.012, hub + .02), (0, hub + .02)], 12, "x"))
    return ty, merge([rim, r2]), merge(sp)


def guard(R, w, a0, a1, n=22):
    """mudguard: shallow curved strip around the wheel"""
    t = np.radians(np.linspace(a0, a1, n))
    c = np.stack([np.cos(t), np.sin(t)], 1)
    u = np.linspace(-1, 1, 5)
    P = np.stack([np.stack([np.full(n, w / 2 * k), (R - .010 * k * k) * c[:, 0], (R - .010 * k * k) * c[:, 1]], 1) for k in u])
    N = np.stack([unit(np.stack([np.full(n, .55 * k), c[:, 0], c[:, 1]], 1)) for k in u])
    a = fix(grid(P, N))
    b = fix(grid(P - N * .002, -N))
    return merge([a, b])


def saddle(at, L=.27, w=.19, c=None):
    s = np.linspace(0, 1, 9)
    P = []
    for k in np.linspace(-1, 1, 9):
        hw = .5 * (.035 + (w - .035) * s ** 1.6 * (1 - .28 * np.clip(s - .85, 0, 1) / .15))
        P.append(np.stack([k * hw, L * (s - .5), .018 * s - .050 * np.abs(k) ** 3 - .012 * np.sin(np.pi * s)], 1))
    P = np.array(P)
    g = grid(P)
    renormal(g, 80)
    if g.N[:, 2].sum() < 0:
        g.F, g.N = g.F[:, ::-1], -g.N
    b = g.copy()
    b.F, b.N = b.F[:, ::-1], -b.N
    b.V[:, 2] -= .012
    return merge([g, b]).move(at)


def basket(sx, sy, sz, at, rng):
    """woven willow: uprights with alternating weavers"""
    gs = []
    n = 44
    t = np.arange(n) / n * 2 * np.pi
    sq = lambda k: np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .55 * sx / 2 * k, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .55 * sy / 2 * k], 1)
    rows = 11
    for r in range(rows):
        h = r / (rows - 1)
        p = sq(.80 + .20 * h)
        d = unit(p) * (.0035 * np.where((np.arange(n) + r) % 2, 1, -1))[:, None]
        g = tube(np.c_[p + d, np.full(n, h * sz)], sz / rows * .46, 5, closed=True)
        gs.append(g.color(lin("#a5713a") * rng.uniform(.75, 1.15)))
    for i in range(0, n, 2):
        gs.append(tube([(*sq(.80)[i], 0), (*sq(1.0)[i], sz + .006)], .0035, 4, caps=False).color(lin("#86582a")))
    p = sq(1.01)
    gs.append(tube(np.c_[p, np.full(n, sz + .008)], .011, 6, closed=True).color(lin("#9a6833")))
    gs.append(flat(sq(.80)[::2], at=(0, 0, .004)).color(lin("#6d4722")))
    return merge(gs).move(at)


def sprig(rng, n=60, r=.10):
    gs = []
    for i in range(n):
        d = unit(A([rng.normal(), rng.normal(), abs(rng.normal()) * .9 + .15]))
        b = d * r * rng.uniform(.1, .45)
        w = unit(np.cross(d, rng.normal(size=3)))
        L = r * rng.uniform(.5, .9)
        nn = unit(np.cross(w, d))
        nn = nn if nn[2] > 0 else -nn
        gs.append(fix(Geo([b, b + d * L * .5 + w * r * .07, b + d * L, b + d * L * .5 - w * r * .07], [(0, 1, 2), (0, 2, 3)], [nn] * 4)).color(lin("#3f7a45") * rng.uniform(.6, 1.2)))
    for i in range(8):
        d = unit(A([rng.normal(), rng.normal(), abs(rng.normal()) + .5]))
        gs.append(ball(.0075, d * r * .55, 6, 4).color(lin("#c01824")))
    return merge(gs)


def parcel(sx, sy, sz, col, rib):
    g = [rbox(sx, sy, sz, .004).color(lin(col)), rbox(sx + .003, .018, sz + .003, .001).color(lin(rib)), rbox(.018, sy + .003, sz + .003, .001).color(lin(rib))]
    for s in (-1, 1):
        lp = catmull([(0, 0, sz / 2), (s * .03, .006, sz / 2 + .028), (s * .052, 0, sz / 2 + .016), (s * .03, -.006, sz / 2 + .002), (0, 0, sz / 2 + .002)], 4)
        g.append(sweep(lp, [(-.007, -.0006), (.007, -.0006), (.007, .0006), (-.007, .0006)], up=(0, 1, .01)).color(lin(rib)))
    return merge(g)


def handlebar(z, y, w=.58, back=.20):
    P = catmull([(0, y, z), (.07, y - .01, z + .02), (.17, y + .01, z + .055), (.25, y + .07, z + .06), (w / 2, y + back, z + .035)], 5)
    return np.r_[(P * [-1, 1, 1])[::-1], P[1:]]


def front_end(M, hub, R, zbar, paint="paint_body"):
    """fork, stem, handlebar with grips, bell, brake levers and lamp; returns the head axis"""
    top = hub + A([0, .245, .62])
    crown = hub + A([0, .150, R + .055])
    hd = unit(top - crown)
    fork = []
    for s in (-1, 1):
        fork.append(tube(catmull([hub + [s * .052, 0, 0], hub + [s * .054, .032, .10], hub + [s * .052, .095, R * .72], crown + [s * .045, 0, 0], crown + [s * .02, .006, .022]], 5), .0115, 8))
    M.add(fork, paint)
    M.add(tube([crown - hd * .015, crown + hd * .03], .020, 10), "metal_chrome")
    M.add(tube([crown + hd * .02, top], .019, 12), paint)
    st = top + hd * (zbar - top[2]) / hd[2]
    M.add(tube([top, st], .0125, 10), "metal_chrome")
    M.add(tube([st + [0, .01, 0], st + [0, -.045, .006]], .014, 10), "metal_chrome")
    P = handlebar(st[2] + .006, st[1] - .045)
    M.add(tube(P, .0112, 8), "metal_chrome")
    for s in (-1, 1):
        q = P[-1] if s > 0 else P[0]
        e = P[-4] if s > 0 else P[3]
        d = unit(q - e)
        M.add(tube([q - d * .115, q + d * .008], .0165, 10), "rubber")
        M.add(tube(catmull([q - d * .15 + [0, 0, -.012], q - d * .11 + [0, -.040, -.022], q - d * .02 + [s * .004, -.050, -.026]], 4), .0045, 5), "metal_chrome")
        M.add(tube(catmull([q - d * .16, q - d * .20 + [0, -.10, -.02], st + [s * .03, -.10, -.06], crown + [s * .02, -.02, .10]], 6), .0028, 4, caps=False), "rubber")
    M.add(fixout(lathe([(.026, 0), (.027, .010), (.018, .024), (0, .029)], 14, "z"), 2).move(P[len(P) // 2 + 6] + [0, .0, .010]), "metal_chrome")
    lp = crown + A([0, -.075, .085])
    M.add([lathe([(0, .05), (.022, .045), (.038, .012), (.042, -.012), (.038, -.016)][::-1], 18, "y").move(lp)], "metal_chrome")
    M.add(dome(.038, .010, 16, 3).move(lp + [0, -.012, 0]), "emit_head")
    M.add(tube([crown + [0, 0, .03], lp + [0, .02, -.03]], .006, 6), "metal_chrome")
    return crown, top, hd, st


def bicycle():
    M = Model("bicycle", dict(paint_body=dict(c="#17394a", r=.2)))
    rng = np.random.default_rng(4)
    R = .345
    f, r = A([0, -.545, R]), A([0, .530, R])
    for hub in (f, r):
        a, b, c = cycle_wheel(R)
        M.add(a.move(hub), "rubber"), M.add(b.move(hub), "metal_chrome"), M.add(c.move(hub), "metal_chrome")
    crown, top, hd, st = front_end(M, f, R, 1.03)
    bb = A([0, .075, .285])
    seat = A([0, .265, .790])
    sd = unit(seat - bb)
    lug = lambda p, d, rr=.020: M.add(tube([p - unit(d) * .016, p + unit(d) * .016], rr, 10), "paint_body")
    M.add([tube([top - hd * .045, seat - sd * .02], .0135, 10), tube([crown + hd * .035, bb], .0145, 10), tube([bb, seat], .0145, 10)], "paint_body")
    M.add(tube([bb - [.036, 0, 0], bb + [.036, 0, 0]], .021, 12), "paint_body")
    for s in (-1, 1):
        M.add([tube([bb + [s * .022, .02, 0], r + [s * .056, 0, 0]], .0085, 8), tube([seat - sd * .02 + [s * .012, .01, 0], r + [s * .056, 0, .004]], .0070, 8)], "paint_body")
        # carrier and stand
        M.add([tube([r + [s * .062, 0, .01], (s * .060, .60, .770)], .0045, 5), tube([(s * .060, .32, .775), (s * .060, .78, .775)], .0050, 6)], "metal_chrome")
    for y in np.linspace(.36, .76, 5):
        M.add(tube([(-.060, y, .775), (.060, y, .775)], .0040, 5), "metal_chrome")
    M.add(tube([seat, seat + sd * .085], .0125, 10), "metal_chrome")
    M.add(saddle(seat + sd * .085 + [0, .015, .050]), "trim", c="#5a3218")
    for s in (-1, 1):
        q = seat + sd * .085
        M.add(ring_torus(.016, .0035, 10, 4, "z").move(q + [s * .042, .085, .018]), "metal_chrome")
        M.add(tube([q + [s * .018, -.09, .034], q + [s * .020, .09, .030]], .0035, 5), "metal_chrome")
    M.add(guard(R + .022, .052, 55, 200).move(f), "paint_body")
    M.add(guard(R + .022, .052, -18, 152).move(r), "paint_body")
    for h, a in ((f, 185), (r, -8), (r, 60)):
        t = np.radians(a)
        for s in (-1, 1):
            M.add(tube([h + [s * .055, 0, 0], h + [s * .024, (R + .02) * np.cos(t), (R + .02) * np.sin(t)]], .0022, 4, caps=False), "metal_chrome")
    # chain case, cranks, pedals
    out = [(bb[1] - .10, bb[2] - .055), (bb[1] - .10, bb[2] + .065), (bb[1] + .02, bb[2] + .110), (r[1] + .02, r[2] + .050), (r[1] + .055, r[2]), (r[1] + .02, r[2] - .042), (bb[1] + .02, bb[2] - .105)]
    M.add(xpanel(rpoly(out, .04, 4), .022, -1, -.038, .006), "paint_body")
    for s, a in ((1, 62), (-1, 242)):
        t = np.radians(a)
        d = A([0, np.cos(t), np.sin(t)])
        M.add(tube([bb + [s * .070, 0, 0], bb + [s * .078, 0, 0] + d * .168], .009, 6), "metal_chrome")
        M.add(rbox(.085, .055, .022, .004).move(bb + [s * .125, 0, 0] + d * .168), "rubber")
    M.add(tube([bb + [.03, .05, 0], (.145, .20, .012)], .0075, 6), "metal_chrome")
    # basket and its Christmas shopping
    ba = st + A([0, -.235, -.180])
    M.add(basket(.36, .27, .22, ba, rng), "trim")
    M.add([tube([st + [s * .10, -.05, .0], ba + [s * .10, .12, .20]], .004, 5) for s in (-1, 1)], "metal_chrome")
    M.add([parcel(.17, .13, .12, "#8c1420", "#d9b45a").rot("z", 12).move(ba + [-.055, .02, .165]), parcel(.12, .16, .09, "#e4d9bf", "#2d6a3c").rot("z", -18).rot("x", 8).move(ba + [.095, -.02, .195]), sprig(rng).move(ba + [.02, -.06, .19])], "trim")
    M.add(tube([ba + [.10, .06, .10], ba + [.135, .075, .33]], .026, 9).color(lin("#1d3b22")), "trim_gloss")
    M.add([fixout(lathe([(.018, -.004), (.018, .008), (.010, .014), (0, .015)], 12, "y"), 1).move(0, .81, .72)], "emit_tail")
    M.add(rbox(.04, .02, .05, .008, at=(0, .797, .72)), "trim_gloss", c="#0c0c0d")
    pb = ("paint_body", None)
    M.far = [low_wheel(f, R), low_wheel(r, R)] + [(tube(q, .017, 3, caps=False), pb) for q in ([top, seat], [crown, bb], [bb, seat], [bb, r], [seat, r], [top, f])]
    M.far += [(lathe([(0, 0), (.14, 0), (.165, .22), (0, .19)], 8, "z", smooth=60).move(ba), ("trim", "#8a5a2c")), (tube([P_ for P_ in handlebar(st[2], st[1] - .04)[::7]], .014, 3, caps=False), ("trim", "#77797b")),
              (rbox(.15, .25, .05, 0, at=seat + sd * .085 + [0, .015, .03]), ("trim", "#5a3218"))]
    M.info = dict(length=1.78, width=.62, height=1.12, wheelbase=1.075, wheelRadius=R)
    return M, {"emit_head": tex.head_lens()}


def pedicab():
    M = Model("pedicab", dict(paint_body=dict(c="#7a0f1c", r=.2), fabric_moquette=dict(c=(1, 1, 1), r=.92), emit_fairy=dict(s=12)))
    rng = np.random.default_rng(7)
    R = .335
    f = A([0, -1.16, R])
    a, b, c = cycle_wheel(R, .023)
    M.add(a.move(f), "rubber"), M.add(b.move(f), "metal_chrome"), M.add(c.move(f), "metal_chrome")
    for s in (-1, 1):
        h = A([s * .565, .62, R])
        a, b, c = cycle_wheel(R, .023)
        M.add(a.move(h), "rubber"), M.add(b.move(h), "metal_chrome"), M.add(c.move(h), "metal_chrome")
        M.add(guard(R + .034, .095, 12, 172, 24).move(h), "paint_body")
        M.add(tube([(0, .62, R), h], .014, 8), "trim", c="#1b1b1d")
    crown, top, hd, st = front_end(M, f, R, 1.05)
    M.add(guard(R + .026, .060, 55, 200).move(f), "paint_body")
    bb, seat = A([0, -.50, .31]), A([0, -.335, .800])
    sd = unit(seat - bb)
    M.add([tube([top - hd * .05, seat - sd * .03], .017, 10), tube([crown + hd * .04, bb], .021, 10), tube([bb, seat], .017, 10), tube([bb, (0, .62, R)], .021, 10)], "paint_body")
    M.add(tube([seat, seat + sd * .09], .0125, 10), "metal_chrome")
    M.add(saddle(seat + sd * .09 + [0, .015, .050], .28, .22), "trim_gloss", c="#19191b")
    M.add(lathe([(0, .030), (.088, .030), (.090, .034), (.088, .038), (0, .038)], 26, "x").move(bb), "metal_chrome")
    for s, an in ((1, 80), (-1, 260)):
        d = A([0, np.cos(np.radians(an)), np.sin(np.radians(an))])
        M.add(tube([bb + [s * .070, 0, 0], bb + [s * .078, 0, 0] + d * .168], .009, 6), "metal_chrome")
        M.add(rbox(.085, .055, .022, .004).move(bb + [s * .125, 0, 0] + d * .168), "rubber")
    # ---- passenger body: tub with footwell, buttoned bench, folding hood
    side = [(-.06, .36), (.02, .33), (.86, .33), (1.10, .56), (1.17, 1.02), (1.10, 1.06), (.98, .80), (.62, .74), (.30, .70), (.22, .52), (.0, .46)]
    p = rpoly(side, [.03, .03, .10, .16, .03, .03, .08, .12, .08, .06, .03], 4)
    for s in (-1, 1):
        M.add(xpanel(p, .035, s, s * .465, .010), "paint_body")
        P = catmull(np.c_[np.full(5, s * .485), [.22, .34, .62, .90, 1.10], [.60, .80, .86, .90, 1.10]], 5)
        M.add(tube(P, .019, 8), "metal_chrome")
        M.add([rbox(.075, .40, .045, .02, 2, at=(s * .485, .60, .895))], "trim_gloss", c="#2a1010")
        # gilt coach line
        q = offset2(p, -.045)
        q = simplify_path(np.c_[np.full(len(q), s * .5015), q], .002, True)
        M.add(tube(q, .0030, 4, closed=True), "gold_trim" if "gold_trim" in M.mats else "metal_alu", c="#d9a94a")
    M.add([rbox(.93, 1.02, .03, .006, at=(0, .42, .345)), rbox(.93, .03, .36, .006).rot("x", 20).move(0, 1.03, .52)], "trim", c="#2b1a12")
    M.add(rbox(.93, .035, .58, .01).rot("x", -12).move(0, 1.10, .80), "paint_body")
    M.add([cushion(.92, .50, .15, .06, 3, (0, .66, .68), .02).uvbox(.34), cushion(.92, .13, .58, .06, 3).rot("x", -13).move(0, .985, .98).uvbox(.34)], "fabric_moquette")
    for x in (-.28, 0, .28):
        for z in (.86, 1.04, 1.20):
            y = .985 - .068 + (z - .98) * .23
            M.add(ball(.011, (x, y, z), 7, 4), "metal_chrome")
    # tartan-free travelling rug folded over the arm
    M.add([rbox(.34, .20, .035, .015, 2, at=(-.22, .56, .785)), rbox(.32, .19, .030, .014, 2, at=(-.22, .56, .815))], "trim", c="#e8e0cc")
    n, m = 17, 9
    t = np.linspace(0, 1, n)
    prof_ = catmull([(0, 1.170, 1.02), (0, 1.235, 1.45), (0, 1.02, 1.84), (0, .60, 1.965), (0, .20, 1.875)], 4)
    P2 = resample(prof_[:, 1:], .085, closed=False)
    X = np.linspace(-1, 1, m)
    Pt = np.stack([np.c_[x * (.50 + .012 * np.sin(np.linspace(0, 3.14, len(P2)))), P2[:, 0], P2[:, 1] - .055 * np.abs(x) ** 3 * np.linspace(.2, 1, len(P2))] for x in X])
    tan = np.gradient(P2, axis=0)
    nr = unit(np.c_[0 * tan[:, 0], -tan[:, 1], tan[:, 0]])
    nr = nr if nr[len(nr) // 2, 2] > 0 else -nr
    N = np.stack([unit(nr + [np.sign(x) * .45 * abs(x) ** 2, 0, 0]) for x in X])
    M.add([fix(grid(Pt, N)), fix(grid(Pt - N * .006, -N))], "trim", c="#6d0f1b")
    ribs = [0, len(P2) // 3, 2 * len(P2) // 3, len(P2) - 1]
    for i in ribs:
        M.add(tube(Pt[:, i] - N[:, i] * .012, .0085, 6), "metal_chrome")
    for s, k in ((-1, 0), (1, m - 1)):
        for i in ribs[1:]:
            M.add(tube([(s * .497, 1.04, 1.02), Pt[k, i] - N[k, i] * .012], .0075, 6), "metal_chrome")
        M.add(tube(Pt[k], .0085, 5), "trim", c="#c89a45")
    M.add(tube(Pt[:, -1], .012, 6), "trim", c="#c89a45")
    # scalloped valance
    v = []
    for j in range(8):
        x0, x1 = -.5 + j * .125, -.5 + (j + 1) * .125
        a = np.linspace(0, np.pi, 7)
        q = np.c_[(x0 + x1) / 2 + .0625 * np.cos(a), -.055 * np.sin(a)]
        z = float(np.interp((x0 + x1) / 2, Pt[:, -1, 0], Pt[:, -1, 2]))
        for sg in (-1, 1):
            v.append(Geo(np.c_[q[:, 0], np.full(7, P2[-1, 0] + .001 * sg), z + q[:, 1]], [(0, i, i + 1) for i in range(1, 6)], [(0, sg, 0)] * 7))
    M.add([fix(g) for g in v], "trim", c="#c89a45")
    # ---- fairy lights: along every hood rib and edge, the arms, the frame and round the tub
    runs = [Pt[:, i] + N[:, i] * .014 for i in ribs] + [Pt[k] + N[k] * .012 for k in (0, m - 1)] + [Pt[k] - N[k] * .02 for k in (2, m - 3)]
    for s in (-1, 1):
        runs.append(np.c_[np.full(len(p), s * .512), p])
    runs.append(np.array([top - hd * .05 + (seat - sd * .03 - top + hd * .05) * k + [.024 * np.cos(k * 40), 0, .024 * np.sin(k * 40)] for k in np.linspace(0, 1, 60)]))
    bulbs, wire = [], []
    for P in runs:
        P = A(P)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        wire.append(tube(simplify_path(P, .003), .0018, 3, caps=False))
        for q in np.arange(.02, d[-1], .068):
            c = A([np.interp(q, d, P[:, i]) for i in range(3)]) + rng.normal(0, .003, 3)
            bulbs.append(ball(.0085, c, 4, 2, 1.3))
    M.add(wire, "trim", c="#16301b")
    M.add(bulbs, "emit_fairy")
    fol, bl = wreath(.15, .042, 200, bulbs=12)
    fol.rot("z", 180), bl.rot("z", 180)
    M.add(fol.move(0, 1.265, 1.30), "trim"), M.add(bl.move(0, 1.265, 1.30), "emit_fairy")
    for s in (-1, 1):
        M.add(fixout(lathe([(.030, -.01), (.030, .012), (.018, .020), (0, .022)], 14, "y"), 1).move(s * .36, 1.115, .62), "emit_tail")
        M.add(sprig(rng, 44, .11).move(s * .485, .24, .66), "trim")
    pb = ("paint_body", None)
    M.far = [low_wheel(q, R) for q in (f, [-.565, .62, R], [.565, .62, R])] + [(tube(q, .021, 3, caps=False), pb) for q in ([top, seat], [crown, bb], [bb, seat], [bb, (0, .62, R)], [top, f])]
    M.far += [(xpanel(A(side)[[0, 2, 3, 4, 6, 8]], .035, s, s * .465), pb) for s in (-1, 1)]
    cut = [0, len(P2) // 4, len(P2) // 2, 3 * len(P2) // 4, len(P2) - 1]
    hd_ = lambda sg: fix(grid((Pt - N * (0 if sg > 0 else .012))[::4][:, cut], N[::4][:, cut] * sg))
    M.far += [(hd_(1), ("trim", "#6d0f1b")), (hd_(-1), ("trim", "#4a0a12")), (extrude([(-.46, .40), (.46, .40), (.46, .92), (-.46, .92)], .12, at=(0, 0, .62)), ("trim", "#6a1a1e")),
              (extrude([(-.46, .96), (.46, .96), (.46, 1.10), (-.46, 1.10)], .85, at=(0, 0, .45)), ("trim", "#6a1a1e")), (extrude([(-.46, -.06), (.46, -.06), (.46, .92), (-.46, .92)], .03, at=(0, 0, .33)), ("trim", "#2b1a12")),
              (tube(handlebar(st[2], st[1] - .04)[::7], .014, 3, caps=False), ("trim", "#77797b"))]
    M.info = dict(length=2.79, width=1.24, height=1.97, wheelbase=1.78, wheelRadius=R)
    return M, {"emit_head": tex.head_lens(), "fabric_moquette": tex.moquette()}


def build(name):
    return dict(bicycle=bicycle, pedicab=pedicab)[name]()


def lod(name, M, tx, level):
    """LOD1: parts thinned one by one. LOD2: a few hand-placed shapes, because thin tubes do not simplify"""
    from vlib import lod as L
    out = Model(M.name, dict(paint_body=dict(M.mats["paint_body"]), trim=dict(r=.45), emit_lights=dict(c=(.02, .02, .02), m=0, r=.12, e=(1, 1, 1), s=L.STR, uv=True)))
    tol, dmin = .0045, .10
    goal = dict(bicycle=2600, pedicab=4200)[name]
    for _ in range(40):
        out.parts = []
        for g, m, n in M.parts:
            if m == "emit_fairy":
                step = 2 if level == 1 else 5
                nb = 16                                                      # triangles in one bulb (ball 4 x 2)
                c = g.V[g.F[:len(g.F) // nb * nb].reshape(-1, nb * 3)].mean(1)[::step]
                s = .011 if level == 1 else .020
                o = A([[s, 0, 0], [-s, 0, 0], [0, s, 0], [0, -s, 0], [0, 0, s], [0, 0, -s]])
                f = A([[4, 0, 2], [4, 2, 1], [4, 1, 3], [4, 3, 0]]) if level == 1 else A([[4, 0, 2], [4, 1, 3]])
                V = (c[:, None] + o).reshape(-1, 3)
                b = Geo(V, (f[None] + 6 * np.arange(len(c))[:, None, None]).reshape(-1, 3), np.tile(unit(o), (len(c), 1)))
                L.emit(out, b, ("emit", "fairy"), None, 16)
                continue
            if m.startswith("emit"):
                for q in L.islands(g, .03):
                    L.emit(out, L.billboard(q), ("emit", "head" if "head" in m else "tail"), None, 16)
                continue
            for q in L.islands(g, dmin) if level == 1 else ():
                r = L._shrink(q, min(tol, .005) if m == "paint_body" else tol)
                if len(r.F) < 2:
                    continue
                if m == "paint_body":
                    L.emit(out, r, ("paint_body", None), None, 16)
                    continue
                base = lin(M.mats[m]["c"]) * (.75 if M.mats[m]["m"] > .5 else 1)
                if m in tx:
                    r.C = np.repeat(L.tex_mean(tx[m], A([[0, 0], [2, 2.]]))[None], len(r.V), 0)
                r.C = (np.ones((len(r.V), 3)) if r.C is None else r.C) * base
                L.emit(out, r, ("trim", None), None, 16)
        if level == 2:
            for g, lab in M.far:
                L.emit(out, g.copy(), lab, None, 16)
            break
        if out.tris() <= goal:
            break
        tol, dmin = tol * 1.12, dmin * 1.06
    out.bake_ao(rays=48)
    out.info = M.info
    out.img = {"emit_lights": (None, L.strip_image(None))}
    return out
