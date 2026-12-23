"""LOD1 / LOD2: one node, three materials (paint_body, trim, emit_lights), colour in COLOR_0."""
import numpy as np
from PIL import Image
from .geo import *
from .sdf import _simplify, compact, mirror_half, weld
from .kit import *
from .model import Model, lin

GLASS = "#0d1216"
# swatches of the shared emissive strip, linear rgb relative to strength STR
STR = 8.0
SW = {"head": (1, .90, .72), "tail": (.42, .012, .006), "brake": (.42, .012, .006), "ind": (.0, .0, .0), "sign": (.46, .24, .035), "fairy": (1, .62, .24), "blind": (.10, .092, .075), "inside": (.16, .115, .062)}
EM = {"emit_head": "head", "emit_tail": "tail", "emit_brake": "tail", "emit_sign": "sign", "emit_fairy": "fairy", "emit_side": "sign", "emit_indicator": None, "emit_reverse": None}


def srgb8(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return (np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)


def strip_image(windows=None):
    """emissive atlas: 8 swatches in the bottom 16 rows, window pictures (linear, already / STR) above"""
    H = 16
    W = 128
    if windows is not None:
        h, W = windows.shape[:2]
        H = h + 16
    im = np.zeros((H, W, 3), np.uint8)
    if windows is not None:
        im[: H - 16] = srgb8(windows)
    n = W // 8
    for i, k in enumerate(SW):
        im[H - 16:, i * n:(i + 1) * n] = srgb8(SW[k])
    return Image.fromarray(im)


def sw_uv(k, H=16):
    return ((list(SW).index(k) + .5) / 8, 1 - 8 / H)


def reduce(g, target, tol0=.001, tmax=.12, nw=.02):
    """raise the tolerance until the triangle budget is met"""
    t = tol0
    while len(g.F) > target and t < tmax:
        for _ in range(4):
            n = len(g.F)
            g = _simplify(g, t, nw, target)
            if len(g.F) <= target or len(g.F) > .97 * n:
                break
        t *= 1.35
    return g


def ribbons(s, labels):
    """faces of the pillars between side windows: at a distance each deck is one band of light"""
    c = s.g.V[s.g.F].mean(1)
    n = s.g.N[s.g.F].mean(1)
    g = np.isin(s.lab, [i for i, k in enumerate(s.names) if labels.get(k, (0,))[0] == "win"])
    out = g.copy()
    for sg in (1, -1):
        sd = (n[:, 0] * sg > .75)
        for z0, z1 in ((1.0, 2.35), (2.7, 4.0)):
            w = sd & (c[:, 2] > z0) & (c[:, 2] < z1)
            q = w & g
            if q.any():
                lo, hi = c[q, 2].min(), c[q, 2].max()
                a, b = c[q, 1].min(), c[q, 1].max()
                out |= w & (c[:, 2] > lo) & (c[:, 2] < hi) & (c[:, 1] > a) & (c[:, 1] < b) & (np.isin(s.lab, [i for i, k in enumerate(s.names) if k in ("body", "band")]))
    return out


def whole(g):
    """mirror a half shell and stitch it along x = 0, so the simplifier is free to drop the centre line"""
    m = g.mx()
    n = len(g.V)
    mid = np.abs(g.V[:, 0]) < 1e-6
    r = np.arange(n) + n
    r[mid] = np.flatnonzero(mid)
    return compact(Geo(np.r_[g.V, m.V], np.r_[g.F, r[m.F]], np.r_[g.N, m.N], np.r_[g.UV, g.UV]))


def shade(g, k, crease=52):
    """normals that belong to the coarse surface: area-weighted, split at creases, blended with the true ones"""
    P = np.round(g.V / 1e-5).astype(np.int64)
    _, w = np.unique(P, axis=0, return_inverse=True)
    w = w.ravel()
    fn = np.cross(g.V[g.F[:, 1]] - g.V[g.F[:, 0]], g.V[g.F[:, 2]] - g.V[g.F[:, 0]])
    fu = unit(fn)
    by = {}
    for f, t in enumerate(w[g.F].tolist()):
        for v in t:
            by.setdefault(v, []).append(f)
    c = np.cos(np.radians(crease))
    V, N, U, F, seen = [], [], [], [], {}
    for f, t in enumerate(g.F.tolist()):
        o = []
        for v in t:
            q = by[int(w[v])]
            q = [j for j in q if fu[j] @ fu[f] > c]
            n = fn[q].sum(0)
            n = n / (np.linalg.norm(n) + 1e-20)
            m = g.N[v] * (1 - k) + n * k if g.N[v] @ n > .3 else n
            m = m / np.linalg.norm(m)
            key = (v, *np.round(m, 2))
            if key not in seen:
                seen[key] = len(V)
                V.append(g.V[v]), N.append(m), U.append(g.UV[v])
            o.append(seen[key])
        F.append(o)
    g.V, g.N, g.UV, g.F = A(V), A(N), A(U), A(F)
    return g


def tex_mean(im, uv):
    a = np.asarray(im.convert("RGB"), float) / 255
    h, w = a.shape[:2]
    if np.ptp(uv, axis=0).max() > 1.01 or uv.min() < -.01 or uv.max() > 1.01:
        return lin(a).reshape(-1, 3).mean(0)            # tiled
    u0, v0 = np.clip(uv.min(0), 0, 1)
    u1, v1 = np.clip(uv.max(0), 0, 1)
    q = a[int(v0 * h):max(int(v1 * h), int(v0 * h) + 1), int(u0 * w):max(int(u1 * w), int(u0 * w) + 1)]
    return lin(q).reshape(-1, 3).mean(0)


def wheel_low(R, w, rim, n, hub, face, lod):
    if lod == 1:
        ty = orient(lathe([(rim, w * .42), (R * .97, w * .46), (R, w * .22), (R, -w * .40)], n, "x", smooth=60))
        d = lathe([(rim, w * .42), (rim * .84, face - .02), (0, face)], n, "x", smooth=60)
        d.N[:, 0] = np.abs(d.N[:, 0])
        d.N = unit(d.N)
        return [(ty, "#101011"), (fix(d), hub)]
    ty = orient(lathe([(R, w * .45), (R, -w * .45)], n, "x"))
    ring = fix(lathe([(R, w * .45), (R * .52, w * .45)], n, "x"))
    t = np.arange(n) / n * 2 * np.pi
    d = Geo(np.stack([0 * t + w * .45, R * .52 * np.cos(t), R * .52 * np.sin(t)], 1), [(0, i, i + 1) for i in range(1, n - 1)], [(1, 0, 0)] * n)
    ring.N[:] = (1, 0, 0)
    return [(ty, "#101011"), (fix(ring), "#101011"), (fix(d), hub)]


def orient(g):
    s = (g.V[:, 1] * g.N[:, 1] + g.V[:, 2] * g.N[:, 2])
    if s.sum() < 0:
        g.N = -g.N
    return fix(g)


def make(M, tx, labels, level, shell_target, part_min, part_tol, wheels, win=None, drop=(), part_cap=10 ** 9, extra=None):
    """labels: shell label -> ('paint_body', None) | ('trim', colour) | ('emit', swatch) | ('win', fallback)
    wheels: [(x, y, R, w, rim, hub colour)]"""
    out = Model(M.name, dict(paint_body=dict(M.mats["paint_body"]), trim=dict(r=.36), emit_lights=dict(c=(.02, .02, .02), m=0, r=.12, e=(1, 1, 1), s=STR, uv=True)))
    H = 16 if win is None else win[0].shape[0] + 16
    extra = getattr(M, "lod_extra", extra)
    s = M.shell
    # ---- shell, all regions at once so borders stay watertight
    keys, gs = [], []
    off = 0
    V, N, F, K = [], [], [], []
    fl = np.array([-1] * len(s.g.F))
    if level == 2 and win:
        fl[ribbons(s, labels)] = 0
        keys.append(("win", None))
    for li, name in enumerate(s.names):
        if name == "void":
            lab = ("trim", "#060607") if not win else ("win", None)
        else:
            lab = labels[name]
        if lab == ("emit", "head"):
            lab = ("trim", "#17191c") if level == 1 else ("paint_body", None)       # only the projectors glow
        elif level == 2 and (lab[0] == "emit" or name in ("ind", "rev")):
            h = s.region(name)                          # lamps become flat patches of their own
            for q in islands(merge([h, h.mx()]) if s.b.sym else h, .10) if lab[0] == "emit" else ():
                q = billboard(q)
                q.V += q.N * .012
                emit(out, q, lab, win, H)
            lab = ("paint_body", None)
        if lab not in keys:
            keys.append(lab)
        m = (s.lab == li) & (fl < 0)
        if name == "void" and win:
            c = s.g.V[s.g.F].mean(1)
            low = m & (np.abs(c[:, 2] - .5) < .75) & ~((c[:, 1] > 2.9) & (c[:, 0] > -.2) & (M.name == "bus"))
            k2 = ("trim", "#060607")
            if k2 not in keys:
                keys.append(k2)
            fl[low] = keys.index(k2)
            m &= ~low
        fl[m] = keys.index(lab)
    m = fl >= 0
    F.append(s.g.F[m]), K.append(fl[m])
    F, K = np.concatenate(F), np.concatenate(K)
    u, inv = np.unique(F * len(keys) + K[:, None], return_inverse=True)
    vi, vk = u // len(keys), u % len(keys)
    g = Geo(s.g.V[vi], inv.reshape(-1, 3), s.g.N[vi], np.c_[vk, vk * 0])
    if s.b.sym:
        g = whole(g)
    g = reduce(g, shell_target)
    out.shell_tris = len(g.F)
    kk = np.round(g.UV[g.F[:, 0], 0]).astype(int)
    well = keys.index(("trim", "#060607")) if ("trim", "#060607") in keys else -1
    if level == 1 and well >= 0:                        # wheel wells: sink the opening behind the wheel's face
        q = compact(Geo(g.V, g.F[kk == well], g.N))
        emit(out, recess(q, .15), keys[well], win, H)
        g.F, kk = g.F[kk != well], kk[kk != well]
    f0 = len(g.F)
    shade(g, .8 if level == 2 else .35)
    assert len(g.F) == f0
    for i, lab in enumerate(keys):
        q = compact(Geo(g.V, g.F[kk == i], g.N))
        if len(q.F):
            emit(out, q, lab, win, H)
    # ---- separate parts big enough to matter
    cnt = 0
    P = [(g, m, n) for g, m, n in M.parts if n == "body" or n.startswith("blind")]
    for g, m, n in P:
        if g.tag == "shell" or m.startswith("glass") or m in ("rubber", "gold_print", "trim_decal") or any(d in m for d in drop):
            continue
        if m in EM:
            if EM[m] is None or (level == 2 and EM[m] in ("fairy", "inside")):
                continue
            # lamps always survive: they are what one sees of distant traffic
            for q in islands(g, .06 if level == 1 else .09):
                emit(out, billboard(q) if level == 2 or len(q.F) > 60 else q, ("emit", EM[m]), win, H)
            continue
        for q in islands(g, part_min):
            if m == "trim_print" or m.startswith("emit_blind"):
                im = tx[m][0] if isinstance(tx[m], tuple) else tx[m]
                q.C = np.repeat(tex_mean(im, q.UV)[None], len(q.V), 0)
                if m.startswith("emit_blind"):
                    q.C = None
                    r = win[1].get(m[5:]) if win else None
                    if r:
                        q.UV = (A(r[:2]) + q.UV * (A(r[2:]) - A(r[:2]))) / [win[0].shape[1], H]
                        out.add(q, "emit_lights")
                    else:
                        emit(out, q, ("emit", "blind"), win, H)
                    continue
                emit(out, q, ("trim", None), win, H)
                continue
            r = reduce(q, min(part_cap, len(q.F)), part_tol, part_tol * 1.01) if len(q.F) < 40 else _shrink(q, part_tol)
            if not len(r.F) or area(r) > 1.35 * area(q):        # a thin ring that collapsed across its own opening
                continue
            if m == "paint_body":
                emit(out, r, ("paint_body", None), win, H)
                continue
            base = lin(M.mats[m]["c"]) * (.75 if M.mats[m]["m"] > .5 else 1)
            r.C = (np.ones((len(r.V), 3)) if r.C is None else r.C) * base
            emit(out, r, ("trim", None), win, H)
    for x, y, R, w, rim, hub in wheels:
        for g, c in wheel_low(R, w, rim, 12 if level == 1 else 7, hub, w * .30, level):
            if x < 0:
                g = g.copy().rot("z", 180)
            if level == 2:                              # no wells out here: wheels are discs just proud of the body
                xs = max(abs(s.b.side(y, z, np.sign(x))[0]) for z in (R, R * 1.7))
                x = np.sign(x) * (xs + .008 - w * .45)
            g = g.move(x, y, R)
            if c is not None:
                g.color(lin(c) * (.45 if c == hub else 1))
            emit(out, g, ("trim", None), win, H)
    if extra:
        extra(level, lambda g, lab: emit(out, g, lab, win, H))
    out.img = {"emit_lights": (None, strip_image(None if win is None else win[0]))}
    return out


def billboard(q):
    """flat eight-sided or square patch standing in for a lamp"""
    n = unit(q.N.mean(0))
    n = unit(n * [1, 1, 0]) if np.abs(n[2]) < .9 else n
    side = unit(np.cross([0, 0, 1.] if abs(n[2]) < .9 else [1., 0, 0], n))
    up = np.cross(n, side)
    c = (q.V.min(0) + q.V.max(0)) / 2
    d = q.V - c
    a, b, h = np.abs(d @ side).max(), np.abs(d @ up).max(), (d @ n).max()
    rd = .30 if .8 < a / max(b, 1e-6) < 1.25 else 0
    P = [(-1, -1), (1, -1), (1, 1), (-1, 1)] if not rd else [(np.cos(t) * 1.04, np.sin(t) * 1.04) for t in np.radians(np.arange(6) * 60)]
    V = [c + side * a * x + up * b * y + n * h * .8 for x, y in P]
    return Geo(V, [(0, i, i + 1) for i in range(1, len(P) - 1)], [n] * len(P))


def area(g):
    a, b, c = (g.V[g.F[:, i]] for i in range(3))
    return np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2


def _shrink(q, tol):
    for _ in range(6):
        n = len(q.F)
        q = _simplify(q, tol, tol * 2, 0)
        if len(q.F) > .97 * n:
            break
    return q


def islands(g, dmin):
    """connected pieces whose bounding diagonal is at least dmin"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    k = np.round(g.V / 1e-5).astype(np.int64)
    _, w = np.unique(k, axis=0, return_inverse=True)
    w = w.ravel()[g.F]
    n = w.max() + 1
    e = np.r_[w[:, :2], w[:, 1:]]
    nc, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)
    fl = lab[w[:, 0]]
    if nc > 60:                                 # foliage and the like: treat as one
        return [g] if np.linalg.norm(np.ptp(g.V, axis=0)) >= dmin else []
    out = []
    for i in range(nc):
        q = compact(Geo(g.V, g.F[fl == i], g.N, g.UV, g.C))
        if np.linalg.norm(np.ptp(q.V, axis=0)) >= dmin:
            out.append(q)
    return out


def emit(out, g, lab, win, H):
    kind, c = lab
    if kind == "paint_body":
        g.C = None
        out.add(g, "paint_body")
    elif kind == "trim":
        out.add(g, "trim", c=c)
    elif kind == "emit":
        u, v = sw_uv(c, H)
        g.UV = np.tile([u, v], (len(g.V), 1))
        out.add(g, "emit_lights")
    elif kind == "win":
        img, rects, (y0, y1, x1, zt) = win
        h = img.shape[0]
        # choose the picture by facing
        for nm, sel in (("left", lambda n: (n[:, 0] > .5)), ("right", lambda n: n[:, 0] < -.5), ("front", lambda n: (n[:, 1] < 0) & (np.abs(n[:, 0]) <= .5)), ("rear", lambda n: (n[:, 1] >= 0) & (np.abs(n[:, 0]) <= .5))):
            m = sel(g.N[g.F].mean(1))
            if not m.any():
                continue
            q = compact(Geo(g.V, g.F[m], g.N))
            a = {"left": (q.V[:, 1] - y0) / (y1 - y0), "right": (y1 - q.V[:, 1]) / (y1 - y0), "front": (q.V[:, 0] + x1) / (2 * x1), "rear": (x1 - q.V[:, 0]) / (2 * x1)}[nm]
            r = rects[nm]
            q.UV = np.c_[r[0] + (r[2] - r[0]) * a, (r[1] + (r[3] - r[1]) * (1 - q.V[:, 2] / zt))]
            q.UV = q.UV / [img.shape[1], H]
            out.add(q, "emit_lights")
