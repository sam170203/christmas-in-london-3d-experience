"""Victorian galloper carousel, about 8 m across. Everything but the plinth hangs under the node `spin` (turn about Y).
python3 carousel.py OUT -> OUT/carousel_raw.glb, OUT/carousel.lod1_raw.glb, OUT/carousel.prop.json"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: F401
from vlib.geo import *
from vlib.sdf import *
from vlib.kit import *
from vlib.model import Model, lin

RED, CREAM, GREEN, BLUE = "#8e1420", "#efe3c4", "#1d4a37", "#1f3f66"
SP = "spin"


def cap(P, a, b, ra, rb):
    a, b = A(a, float), A(b, float)
    d = b - a
    t = np.clip(((P - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)


def blend(parts, k):
    def f(x, y, z):
        P = np.stack(np.broadcast_arrays(np.abs(x), y, z), -1)
        d = None
        for q in parts:
            c = cap(P, *q)
            d = c if d is None else smin(d, c, k)
        return d
    return f


def horse(lod):
    """leaping horse facing -Y, origin on the pole at mid height: {name: geometry}"""
    coat = [((0, -.30, 0), (0, .33, .02), .185, .195), ((0, -.40, .03), (0, -.66, .43), .150, .078), ((0, -.665, .45), (0, -.79, .345), .082, .066), ((0, -.79, .345), (0, -.925, .235), .064, .045),
            ((.040, -.640, .50), (.050, -.625, .60), .024, .006),
            ((.09, -.34, -.06), (.10, -.62, -.16), .085, .048), ((.10, -.62, -.16), (.10, -.56, -.40), .042, .027), ((.10, -.56, -.40), (.10, -.53, -.47), .036, .044),
            ((.10, .34, -.02), (.11, .54, -.24), .125, .055), ((.11, .54, -.24), (.11, .76, -.36), .045, .028), ((.11, .76, -.36), (.11, .84, -.43), .034, .044)]
    hair = [((.012, -.665, .555), (.020, -.56, .42), .032, .045), ((.020, -.56, .42), (.024, -.40, .22), .045, .036), ((.0, -.70, .55), (0, -.775, .44), .026, .014),
            ((0, .50, .10), (0, .68, .08), .040, .060), ((0, .68, .08), (0, .80, -.20), .060, .020)]
    h, tol = (.024, .0035) if lod == 0 else (.045, .016)
    def mesh(f, lo, hi, h=h):
        g = simplify(Body(f, lo, hi, h).mesh(), tol, .025)
        return mirror_half(g)
    out = {"coat": mesh(blend(coat, .055), (-.35, -1.05, -.60), (.35, 1.0, .70)), "hair": mesh(blend(hair, .03), (-.2, -.90, -.35), (.2, .95, .70), h * .85)}
    # saddle cloth and saddle hug the barrel
    def saddle_(r, w, z0):
        c = blend(coat[:1], .01)
        return lambda x, y, z: np.maximum(np.maximum(np.abs(c(x, y, z)) - r, np.abs(y + .02) - w), z0 - z)
    out["cloth"] = mesh(saddle_(.012, .21, -.10), (-.3, -.35, -.2), (.3, .35, .3), h * .7)
    out["saddle"] = mesh(lambda x, y, z: np.maximum(saddle_(.030, .15, .03)(x, y, z - .10 * np.clip(np.abs(y + .02) - .05, 0, 1)), -1), (-.3, -.35, -.1), (.3, .35, .4), h * .7)
    return out


def frus(r0, r1, z0, z1, i, n, m=1):
    """one of n sectors of a cone, outward normals"""
    t = np.linspace(i, i + 1, m + 1) * 2 * np.pi / n
    c, s = np.cos(t), np.sin(t)
    P = np.stack([np.stack([r0 * c, r0 * s, 0 * t + z0], 1), np.stack([r1 * c, r1 * s, 0 * t + z1], 1)])
    k = unit(A([z1 - z0, r0 - r1]))
    N = np.stack([np.stack([k[0] * c, k[0] * s, 0 * t + k[1]], 1)] * 2)
    return fix(grid(P, N))


def disc(r0, r1, z, up, n=48):
    t = np.arange(n + 1) * 2 * np.pi / n
    P = np.stack([np.stack([r * np.cos(t), r * np.sin(t), 0 * t + z], 1) for r in (r0, r1)])
    return fix(grid(P, np.broadcast_to(A([0, 0, float(up)]), P.shape)))


def build(lod=0):
    M = Model("carousel", dict(paint_horse=dict(c=(1, 1, 1), r=.22, vc=True), paint_panel=dict(c=(1, 1, 1), r=.25, vc=True), gold_leaf=dict(c="#d9a441", m=1, r=.28),
                               metal_brass=dict(c="#d8b26a", m=1, r=.22), emit_fairy=dict(s=10), emit_canopy=dict(c=(.5, .4, .3), r=.6, e=(1, .66, .34), s=.16)))
    hi = lod == 0
    n = 16
    seg = 64 if hi else 32
    ring = lambda R, r, z: ring_torus(R, r, seg, 6 if hi else 3).move(0, 0, z)
    # ---- fixed plinth with one step
    for r0, z0, z1, c in ((4.02, 0, .16, "#2a2320"), (3.86, .16, .34, "#5c1218")):
        M.add([frus(r0, r0, z0, z1, 0, 1, seg)], "trim", c=c)
        M.add(disc(r0 - .20 if z1 < .2 else 3.60, r0, z1, 1, seg), "trim", c="#4c4038")
    M.add(ring(3.865, .018, .325), "gold_leaf")
    # ---- turning platform: boards in rings
    M.node(SP)
    for i in range(32 if hi else 16):
        k = 32 if hi else 16
        t = np.linspace(i, i + 1, 3) * 2 * np.pi / k
        P = np.stack([np.stack([r * np.cos(t), r * np.sin(t), 0 * t + .38], 1) for r in (.9, 2.3, 3.74)])
        M.add(fix(grid(P, np.broadcast_to(A([0, 0, 1.]), P.shape))), "trim", SP, "#7a5130" if i % 2 else "#694426")
    M.add(frus(3.74, 3.74, .30, .38, 0, 1, seg), "gold_leaf", SP)
    # ---- centre drum: mirrors in gilt frames, painted panels above and below
    for i in range(n):
        a = (i + .5) * 2 * np.pi / n
        d, s = A([np.cos(a), np.sin(a), 0]), A([-np.sin(a), np.cos(a), 0])
        w = 2 * .95 * np.tan(np.pi / n)
        for z, h, c, m in ((.72, .66, (RED, GREEN)[i % 2], "paint_panel"), (1.90, 1.60, None, "metal_chrome"), (3.02, .56, (CREAM, RED)[i % 2], "paint_panel")):
            M.add(quad(d * .95 + [0, 0, z], s, (0, 0, 1), w, h, (0, 0, 1, 1)), m, SP, c)
        e = A([np.cos(a + np.pi / n), np.sin(a + np.pi / n), 0]) * .985
        M.add(tube([e + [0, 0, .38], e + [0, 0, 3.32]], .022, 6 if hi else 3, caps=False), "gold_leaf", SP)
        if hi:
            for z in (.72, 3.02):
                M.add(extrude([(-.10, 0), (0, -.16), (.10, 0), (0, .16)], .012, d, s, d * .952 + [0, 0, z], .005), "gold_leaf", SP)
    for z in (.42, 1.08, 2.72, 3.30):
        M.add(ring(.965, .030, z), "gold_leaf", SP)
    # ---- striped tilt, seen from above and, softly glowing, from below
    prof_ = [(3.98, 4.02), (2.6, 4.52), (1.3, 5.02), (.42, 5.55), (.10, 5.80)]
    ns = 32
    for i in range(ns):
        for (r0, z0), (r1, z1) in zip(prof_, prof_[1:]):
            g = frus(r0, r1, z0, z1, i, ns, 2 if hi else 1)
            M.add(g, "trim", SP, RED if i % 2 else CREAM)
            if i % 2 == 0 or not hi:
                pass
    for i in range(ns if hi else 16):
        k = ns if hi else 16
        g = frus(3.95, .95, 3.98, 4.62, i, k, 1)
        g.flip()
        M.add(g, "emit_canopy" if i % 2 else "trim", SP, None if i % 2 else "#a5252c")
    M.add([lathe([(0, 5.76), (.13, 5.76), (.16, 5.84), (.07, 5.90), (.10, 5.98), (.13, 6.07), (.09, 6.17), (.02, 6.24), (0, 6.42)], 16 if hi else 8, "z", smooth=60)], "gold_leaf", SP)
    # ---- rounding boards: arched, painted, gilt framed
    bulbs = []
    for i in range(n):
        a = (i + .5) * 2 * np.pi / n
        d, s = A([np.cos(a), np.sin(a), 0]), A([-np.sin(a), np.cos(a), 0])
        R = 3.98
        hw = R * np.tan(np.pi / n) - .004
        t = np.linspace(0, np.pi, 11 if hi else 5)
        low = np.c_[np.linspace(-hw, hw, len(t)), 3.42 + .11 * np.sin(t)]
        up_ = np.c_[np.linspace(hw, -hw, len(t)), 4.06 + .24 * np.sin(t) ** 1.5]
        q = np.r_[low, up_]
        c = (CREAM, RED, CREAM, GREEN)[i % 4]
        M.add(extrude(q, .03, d, s, d * R, .008 if hi else 0, True), "paint_panel", SP, c)
        frame = np.array([d * (R + .034) + s * u + [0, 0, z] for u, z in q])
        if hi:
            M.add(tube(simplify_path(frame, .002, True), .016, 5, closed=True), "gold_leaf", SP)
            M.add(tube([d * (R + .032) + s * (.30 * np.cos(v)) + [0, 0, 3.80 + .19 * np.sin(v)] for v in np.arange(20) * np.pi / 10], .011, 5, closed=True), "gold_leaf", SP)
            M.add(extrude([(.26 * np.cos(v), .15 * np.sin(v)) for v in np.arange(20) * np.pi / 10], .006, d, s, d * (R + .029) + [0, 0, 3.80]), "paint_panel", SP, (BLUE, CREAM)[i % 2])
            st = [(.115 * (1 if v % 2 == 0 else .45) * np.sin(v * np.pi / 8), .115 * (1 if v % 2 == 0 else .45) * np.cos(v * np.pi / 8)) for v in range(16)]
            M.add(extrude(st, .010, d, s, d * (R + .034) + [0, 0, 3.80], .003), "gold_leaf", SP)
        for line in (low, up_):
            for u in np.linspace(0, len(line) - 1, 7)[:-1]:
                p = A([np.interp(u, np.arange(len(line)), line[:, j]) for j in (0, 1)])
                bulbs.append(d * (R + .060) + s * p[0] + [0, 0, p[1]])
        # rafters with their own row of lamps
        e = A([np.cos(a), np.sin(a), 0])
        M.add(tube([e * .95 + [0, 0, 3.70], e * 3.94 + [0, 0, 3.86]], .032, 6 if hi else 3, caps=False), "gold_leaf", SP)
        for r in np.linspace(1.2, 3.7, 10):
            bulbs.append(e * r + [0, 0, 3.655 + .16 * (r - .95) / 3])
        for z in np.linspace(.55, 3.2, 9):
            f_ = A([np.cos(a + np.pi / n), np.sin(a + np.pi / n), 0])
            bulbs.append(f_ * 1.015 + [0, 0, z])
    b = ball(.026, (0, 0, 0), 6, 4) if hi else ball(.034, (0, 0, 0), 4, 2)
    M.add([b.copy().move(p) for p in bulbs[:: 1 if hi else 2]], "emit_fairy", SP)
    # ---- sixteen gallopers in two rings
    H = horse(lod)
    rng = np.random.default_rng(3)
    coats = ["#efe7d6", "#e9dfca", "#2c2320", "#8a5a34", "#b9b3aa", "#f2ecdf"]
    hairs = ["#caa35a", "#4a2f1d", "#e8dcc0", "#2a1c14", "#6e6a66", "#7d4f25"]
    cols = [RED, BLUE, GREEN, "#6a2a5c"]
    seats = []
    for ringi, (R, k, off) in enumerate(((3.18, 10, 0.), (2.05, 6, .3))):
        for i in range(k):
            a = 2 * np.pi * (i + off) / k
            z = 1.42 + .17 * np.sin(i * 2 * np.pi * 3 / k + ringi)
            sc = 1.0 if ringi == 0 else .92
            j = int(rng.integers(6))
            yaw = np.degrees(a)                        # nose along the direction of travel (clockwise from above, as in Britain)
            at = A([R * np.cos(a), R * np.sin(a), z])
            pl = lambda g: g.copy().scale(sc, sc, sc).rot("z", yaw).move(at)
            M.add(pl(H["coat"]), "paint_horse", SP, coats[j]), M.add(pl(H["hair"]), "paint_horse", SP, hairs[j])
            M.add(pl(H["cloth"]), "paint_horse", SP, cols[(i + ringi) % 4]), M.add(pl(H["saddle"]), "paint_horse", SP, "#5a2c17")
            bar = [at * [1, 1, 0] + [0, 0, q] for q in (.38, 3.74)]
            if hi:                                       # barley-sugar brass
                q = np.linspace(.38, 3.74, 38)
                M.add([tube(np.stack([at[0] + .010 * np.cos(q * 22 + v), at[1] + .010 * np.sin(q * 22 + v), q], 1), .015, 5, caps=False) for v in (0, np.pi)], "metal_brass", SP)
                rein = catmull([(.045, -.86, .27), (.135, -.62, .22), (.14, -.38, .17), (.05, -.17, .235)], 4)
                M.add([pl(tube(rein * [v, 1, 1], .008, 4)) for v in (1, -1)], "gold_leaf", SP)
                M.add(pl(ring_torus(.078, .009, 14, 4, "y").rot("x", 40).move(0, -.80, .335)), "gold_leaf", SP)
                M.add([pl(ball(.011, (v * .062, -.735, .452), 6, 4)) for v in (1, -1)], "trim_gloss", SP, "#0a0706")
                M.add([pl(extrude([(.03 * np.cos(w), .03 * np.sin(w)) for w in np.arange(8) * np.pi / 4], .012, (v, 0, 0), (0, 1, 0), (v * .198, .12, -.04), .004)) for v in (1, -1)], "gold_leaf", SP)
            else:
                M.add(tube(bar, .022, 4, caps=False), "metal_brass", SP)
            seats.append(at + [0, 0, .22 * sc])
    for i, p in enumerate(seats):
        M.empty("seat_%d" % (i + 1), p)
    return M


if __name__ == "__main__":
    out = sys.argv[1]
    tri = {}
    for lod, suf in ((0, ""), (1, ".lod1")):
        M = build(lod)
        # turning parts keep only their own occlusion
        M.bake_ao(rays=48, ground=False)
        M.write(f"{out}/carousel{suf}_raw.glb")
        tri["lod%d" % lod] = M.tris()
        print("carousel", lod, M.tris(), flush=True)
        if lod == 0:
            J = dict(diameter=8.08, height=6.42, spin=dict(node="spin", axis=[0, 1, 0], sense="negative angle: horses move nose first"),
                     points={k: [round(float(p[0]), 3), round(float(p[2]), 3), round(float(-p[1]), 3)] for k, (p, _) in M.empties.items()}, materials=M.material_names)
    J["triangles"] = tri
    json.dump(J, open(out + "/carousel.prop.json", "w"))
