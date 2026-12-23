"""Mannequins (derived from the CC0 MakeHuman base mesh) and tailored garments lofted over them."""
import gzip, json, math, os
import numpy as np
import bpy
from .core import *
from . import mats as M

MH = os.environ.get('MH_DATA', '/tmp/christmas-in-london/ext/mpfb2/src/mpfb/data')
_static = {}
_cache = {}


def _load():
    if 'v' in _static:
        return
    V, F, grp, cur = [], [], {}, None
    for l in open(MH + '/3dobjs/base.obj'):
        if l.startswith('v '):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '):
            cur = l.split()[1]
        elif l.startswith('f '):
            f = [int(t.split('/')[0]) - 1 for t in l.split()[1:]]
            grp.setdefault(cur, []).append(f)
    _static['v'] = np.array(V)
    _static['g'] = grp
    _static['rig'] = json.load(open(MH + '/rigs/standard/rig.default.json'))
    _static['w'] = json.load(open(MH + '/rigs/standard/weights.default.json'))['weights']


def _target(path, amt, V):
    for l in gzip.open(f'{MH}/targets/macrodetails/{path}.target.gz', 'rt'):
        p = l.split()
        if len(p) == 4 and p[0] != '#':
            V[int(p[0])] += amt * np.array([float(x) for x in p[1:]])


def _rot(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 4, Vector(axis)))


FEMALE = [('caucasian-female-young', 1.0), ('universal-female-young-averagemuscle-minweight', 0.75),
          ('universal-female-young-averagemuscle-averageweight', 0.25),
          ('proportions/female-young-averagemuscle-minweight-idealproportions', 0.8),
          ('height/female-young-averagemuscle-minweight-maxheight', 0.45)]
MALE = [('caucasian-male-young', 1.0), ('universal-male-young-averagemuscle-averageweight', 1.0),
        ('proportions/male-young-averagemuscle-averageweight-idealproportions', 0.8),
        ('height/male-young-averagemuscle-averageweight-maxheight', 0.3)]
CHILD = [('caucasian-female-child', 1.0), ('universal-female-child-averagemuscle-averageweight', 1.0)]

# rotations are world axes at rest: +x = figure's left, -y = front, z = up
POSES = {
    'stand': {'upperarm01.L': [((0, 1, 0), 33), ((1, 0, 0), 4)], 'upperarm01.R': [((0, 1, 0), -33), ((1, 0, 0), 4)],
              'lowerarm01.L': [((0, 1, 0), 6), ((1, 0, 0), -14)], 'lowerarm01.R': [((0, 1, 0), -6), ((1, 0, 0), -14)]},
    'hip': {'upperarm01.L': [((0, 1, 0), 14), ((1, 0, 0), 12)], 'lowerarm01.L': [((0, 1, 0), 98), ((1, 0, 0), -10)],
            'upperarm01.R': [((0, 1, 0), -34), ((1, 0, 0), 5)], 'lowerarm01.R': [((0, 1, 0), -5), ((1, 0, 0), -16)],
            'spine03': [((0, 1, 0), 3)], 'head': [((0, 0, 1), 22)]},
    'walk': {'upperarm01.L': [((0, 1, 0), 34), ((1, 0, 0), -16)], 'upperarm01.R': [((0, 1, 0), -34), ((1, 0, 0), 20)],
             'lowerarm01.L': [((0, 1, 0), 4), ((1, 0, 0), -26)], 'lowerarm01.R': [((0, 1, 0), -4), ((1, 0, 0), -14)],
             'upperleg01.L': [((1, 0, 0), 10)], 'upperleg01.R': [((1, 0, 0), -12)], 'lowerleg01.L': [((1, 0, 0), 12)],
             'lowerleg01.R': [((1, 0, 0), 3)], 'head': [((0, 0, 1), -16)]},
    'hold': {'upperarm01.L': [((0, 1, 0), 32), ((1, 0, 0), -8)], 'lowerarm01.L': [((1, 0, 0), -82), ((0, 0, 1), -28)],
             'upperarm01.R': [((0, 1, 0), -33), ((1, 0, 0), 4)], 'lowerarm01.R': [((0, 1, 0), -6), ((1, 0, 0), -14)],
             'head': [((0, 0, 1), -20), ((1, 0, 0), 6)]},
    'reach': {'upperarm01.L': [((0, 1, 0), -34), ((1, 0, 0), -30)], 'lowerarm01.L': [((0, 1, 0), -34), ((1, 0, 0), -20)],
              'upperarm01.R': [((0, 1, 0), -30), ((1, 0, 0), 6)], 'lowerarm01.R': [((0, 1, 0), -10), ((1, 0, 0), -20)],
              'head': [((0, 0, 1), 18), ((1, 0, 0), -12)]},
}


class Body:
    """Posed body arrays plus the joints garments hang from. Feet on z = 0, facing -y."""

    def __init__(self, kind='female', pose='stand', height=1.78, heel=0.06, slim=0.91, leg=1.09):
        _load()
        V = _static['v'].copy()
        for t, a in dict(female=FEMALE, male=MALE, child=CHILD)[kind]:
            _target(t, a, V)
        V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) / 10
        g = _static['g']
        body_f = g['body']
        bi = np.unique(np.concatenate([np.array(f) for f in body_f]))
        V *= height / (V[bi, 2].max() - V[bi, 2].min())
        V[:, 2] -= V[bi, 2].min()
        # display-figure proportions: longer leg, narrower frame
        cz = 0.47 * height
        V[:, 2] = np.where(V[:, 2] < cz, V[:, 2] * leg, V[:, 2] + cz * (leg - 1))
        V *= height / V[bi, 2].max()
        V[:, :2] *= slim
        rig, W = _static['rig'], _static['w']

        def pt(e):
            if e['strategy'] == 'CUBE':
                return V[np.unique(np.concatenate([np.array(f) for f in g[e['cube_name']]]))].mean(0)
            if e['strategy'] == 'MEAN':
                return V[e['vertex_indices']].mean(0)
            return V[e['vertex_index']]
        heads = {b: pt(r['head']) for b, r in rig.items()}
        tails = {b: pt(r['tail']) for b, r in rig.items()}
        P = dict(POSES[pose] if isinstance(pose, str) else pose)
        # softly curled fingers
        for s, sg in (('L', 1), ('R', -1)):
            for i in range(2, 6):
                for j in (1, 2, 3):
                    P.setdefault(f'finger{i}-{j}.{s}', [((0, 1, 0), sg * (9 + 2 * i))])
        if heel:
            for s in 'LR':
                P.setdefault(f'foot.{s}', [((1, 0, 0), 28)])
                P.setdefault(f'toe1-1.{s}', [((1, 0, 0), -24)])
                for k in range(2, 6):
                    P.setdefault(f'toe{k}-1.{s}', [((1, 0, 0), -24)])
        Mx = {}

        def mat(b):
            if b in Mx:
                return Mx[b]
            p = rig[b]['parent']
            m = mat(p) if p else np.eye(4)
            if b in P:
                h = heads[b]
                R = np.eye(4)
                for ax, d in P[b]:
                    R = _rot(ax, d) @ R
                T, Ti = np.eye(4), np.eye(4)
                T[:3, 3], Ti[:3, 3] = h, -h
                m = m @ T @ R @ Ti
            Mx[b] = m
            return m
        acc = np.zeros((len(V), 4, 4))
        tot = np.zeros(len(V))
        arm = np.zeros(len(V))
        hd = np.zeros(len(V))
        for b, lst in W.items():
            if not lst or b not in rig:
                continue
            idx = np.array([int(a[0]) for a in lst])
            wt = np.array([a[1] for a in lst])
            np.add.at(acc, idx, wt[:, None, None] * mat(b))
            np.add.at(tot, idx, wt)
            if any(k in b for k in ('arm', 'finger', 'wrist', 'metacarpal')):
                np.add.at(arm, idx, wt)
            if any(k in b for k in ('head', 'jaw', 'eye', 'levator', 'oculi', 'oris', 'orbic', 'risorius', 'special', 'temporalis', 'tongue')):
                np.add.at(hd, idx, wt)
        ok = tot > 0
        acc[ok] /= tot[ok][:, None, None]
        acc[~ok] = np.eye(4)
        Vh = np.hstack([V, np.ones((len(V), 1))])
        Pv = np.einsum('nij,nj->ni', acc, Vh)[:, :3]
        dz = Pv[bi, 2].min()
        Pv[:, 2] -= dz

        def jt(b, tail=False):
            q = np.append(tails[b] if tail else heads[b], 1)
            r = (mat(b) @ q)[:3]
            r[2] -= dz
            return r
        self.V, self.bi, self.F = Pv, bi, body_f
        self.arm, self.head_w = arm, hd
        self.j = {b: jt(b) for b in rig}
        self.jt = {b: jt(b, True) for b in rig}
        self.height = height
        self.kind = kind
        # smoothing neighbourhood
        re = -np.ones(len(V), int)
        re[bi] = np.arange(len(bi))
        self.re = re
        f = [[re[i] for i in q] for q in body_f]
        e = np.array([(q[i], q[(i + 1) % len(q)]) for q in f for i in range(len(q))])
        n = len(bi)
        from scipy.sparse import coo_matrix, diags
        A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
        A.data[:] = 1
        L = diags(1 / np.maximum(A.sum(1).A1 if hasattr(A.sum(1), 'A1') else np.asarray(A.sum(1)).ravel(), 1)) @ A
        X = Pv[bi].copy()
        h = np.clip(hd[bi], 0, 1)[:, None]
        for _ in range(90):  # featureless abstract head
            X = X + h * 0.6 * (L @ X - X)
        for _ in range(4):
            X = X + 0.4 * (L @ X - X)
        hv = Pv[bi][h[:, 0] > 0.9]
        lo, hi = hv.min(0), hv.max(0)
        self.head_c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2 + 0.004, (lo[2] + hi[2]) / 2 + 0.006])
        self.head_r = np.array([0.0735, 0.090, 0.113]) * height / 1.78
        self.head_R = mat('head')[:3, :3]
        self.X, self.f = X, f
        self._rings()

    # torso radial profile R(z, theta); theta 0 = front (-y), increasing towards +x
    def _rings(self):
        X, arm = self.X, self.arm[self.bi]
        keep = arm < 0.35
        P = X[keep]
        self.zs = np.linspace(0.02 * self.height, 0.90 * self.height, 150)
        self.nt = 96
        self.th = np.linspace(-pi, pi, self.nt, endpoint=False)
        C, R = [], []
        for z in self.zs:
            s = P[np.abs(P[:, 2] - z) < 0.016 * self.height]
            if len(s) < 8:
                C.append(C[-1])
                R.append(R[-1])
                continue
            c = (s[:, :2].max(0) + s[:, :2].min(0)) / 2
            d = s[:, :2] - c
            dirs = np.stack([np.sin(self.th), -np.cos(self.th)], 1)
            sup = (d @ dirs.T).max(0)          # support function -> cloth-like convex section
            t = self.th
            r = np.array([np.min(sup / np.maximum(np.cos(t - a), 0.05)) for a in t])
            C.append(c)
            R.append(r)
        C, R = np.array(C), np.array(R)
        from scipy.ndimage import gaussian_filter, gaussian_filter1d
        self.C = gaussian_filter1d(C, 2, axis=0)
        self.R = gaussian_filter(R, (1.5, 1.5), mode=('nearest', 'wrap'))

    def ring(self, z, th):
        """radius & centre at heights z (array) and angles th (array, same shape)."""
        zi = np.clip((z - self.zs[0]) / (self.zs[1] - self.zs[0]), 0, len(self.zs) - 1.001)
        ti = ((th + pi) % TAU) / TAU * self.nt
        a, b = zi.astype(int), ti.astype(int) % self.nt
        fz, ft = zi - a, ti - ti.astype(int)
        b1 = (b + 1) % self.nt
        r = (self.R[a, b] * (1 - ft) + self.R[a, b1] * ft) * (1 - fz) + (self.R[a + 1, b] * (1 - ft) + self.R[a + 1, b1] * ft) * fz
        c = self.C[a] * (1 - fz)[..., None] + self.C[a + 1] * fz[..., None]
        return r, c

    def surf(self, th, z, off=0.0):
        r, c = self.ring(np.asarray(z, float), np.asarray(th, float))
        r = r + off
        return c[..., 0] + r * np.sin(th), c[..., 1] - r * np.cos(th), np.asarray(z, float)

    # landmarks as fractions of height
    @property
    def waist(self):
        return self.j['spine03'][2] * 0.5 + self.j['spine04'][2] * 0.5

    @property
    def hip(self):
        return self.j['upperleg01.L'][2]

    @property
    def neck(self):
        return self.j['neck01'][2]


def mannequin(body, mat, headless=False, feet=True, arms=True):
    """Smooth abstract display figure. Always dress it."""
    X, f = body.X, body.f
    keep = np.ones(len(X), bool)
    if headless:
        nk = body.neck + 0.055 * body.height / 1.78
        keep &= ~((X[:, 2] > nk) & (body.arm[body.bi] < 0.3))
    if not arms:
        keep &= body.arm[body.bi] < 0.5
    if not feet:
        keep &= X[:, 2] > 0.26
    if not headless:
        keep &= ~((X[:, 2] > body.neck + 0.035) & (body.arm[body.bi] < 0.3))
    ff = [q for q in f if all(keep[i] for i in q)]
    ob = mesh('mannequin', X, ff, mat, 180)
    s = ob.modifiers.new('ss', 'SUBSURF')
    s.levels = s.render_levels = 1
    obs = [ob]
    if not headless:
        n = 48
        a = np.linspace(0, pi, n)
        prof = np.stack([np.sin(a) * (1 - 0.16 * np.clip(-np.cos(a) * -1, -1, 1) * -1 * 1.0), -np.cos(a)], 1)
        prof[:, 0] = np.sin(a) * np.where(np.cos(a) > 0, 1 - 0.20 * np.cos(a) ** 1.5, 1.0) if True else prof[:, 0]
        egg = lathe(prof, mat, 56, 'head', angle=180)
        R = Matrix(body.head_R.tolist()).to_euler()
        egg.location = body.head_c
        egg.rotation_euler = R
        egg.scale = body.head_r
        nb = body.j['neck01']
        neck = tube(spline([nb + [0, .004, -.02], (nb + body.head_c) / 2 + [0, .012, 0], body.head_c + [0, .010, -.02]], 24), 0.047 * body.height / 1.78, mat, radii=[1.10, .98, .98], seg=24)
        obs += [egg, neck]
    if headless:
        c = body.surf(np.array([0.0]), np.array([nk]))[0]
        r, cc = body.ring(np.array([nk - 0.004]), np.array([0.0]))
        obs.append(place(lathe([(0.0, 0.028), (0.012, 0.027), (0.02, 0.018), (0.045, 0.008), (0.056, 0), (0.056, -0.01)], mat, 40),
                         (cc[0, 0], cc[0, 1] + 0.004, nk - 0.004)))
    return group(obs, 'mannequin')


def base_plate(mat, r=0.19):
    return cyl(r, 0.012, mat, 0.004, 64)


# ------------------------------------------------------------------ garments
def _front_edge(z, zb, zt, amax, lap):
    """Angle of the front edge: overlap below the break point, opening above it."""
    t = np.clip((z - zb) / (zt - zb), 0, 1)
    return np.where(z < zb, -lap, -lap + (amax + lap) * t ** 0.85)


def folds(th, z, ztop, zbot, amp, k=9, seed=0, sharp=1.6):
    """Hanging folds that deepen toward the hem."""
    rs = np.random.RandomState(seed)
    t = np.clip((ztop - z) / (ztop - zbot), 0, 1)
    out = 0
    for i in range(4):
        kk = max(2, int(k + rs.randint(-3, 4)))
        ph = rs.uniform(0, TAU)
        w = np.cos(kk * th + ph + 0.5 * np.sin(2 * th + rs.uniform(0, 6)) + 0.6 * t * rs.uniform(-1, 1))
        w = np.sign(w) * np.abs(w) ** (1 / sharp)
        out = out + w * rs.uniform(0.5, 1.0) * (1.0 if i == 0 else 0.45)
    return amp * t ** 1.3 * out


def coat(b, mat, hem=0.52, flare=0.09, ease=0.022, belt=None, lapel='notch', db=True, button=None, collar_mat=None, lining=None,
         zbreak=None, k=8, seed=1, fold=0.022, fur_trim=None, pockets=True, wrinkle=1.0, sleeve_w=1.0, cuffs=True, shoulder=0.012):
    """Tailored coat over Body b. hem = hem height (m). lapel: notch, shawl, funnel, none."""
    H = b.height / 1.78
    waist, hip, neck = b.waist, b.hip, b.neck
    ztop = neck - 0.012 * H
    zb = zbreak if zbreak else waist + 0.10 * H
    lap = 0.34 if db else 0.10
    amax = 0.55 if lapel in ('notch', 'shawl') else 0.12
    collar_mat = collar_mat or mat
    lining = lining or mat
    button = button or M.metal('oldbrass')
    nu, nv = 220, 170
    U, Vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    z = ztop - Vv * (ztop - hem)
    e = _front_edge(z, zb, ztop, amax, lap)
    e2 = _front_edge(z, zb, ztop, amax, 0.10)
    th = e + U * (TAU - e - e2)                       # wearer's right front overlaps left

    def radius(th, z, extra=0.0):
        r, c = b.ring(np.clip(z, waist * 0.9, 9), th)
        # below hip: hang from the hip/seat ring
        rh, ch = b.ring(np.full_like(z, hip + 0.05 * H), th)
        t = np.clip((hip + 0.05 * H - z) / (hip - hem), 0, 1.2)
        low = z < hip + 0.05 * H
        r = np.where(low, rh + flare * t, r)
        c = np.where(low[..., None], ch, c)
        g = ease * (1 + 0.6 * np.clip((z - waist) / 0.2, 0, 1) * np.clip((neck - 0.10 * H - z) / 0.08, 0, 1))
        if belt is None:
            g = g + 0.020 * np.exp(-((z - waist) / 0.10) ** 2)
        else:
            g = g - 0.004 * np.exp(-((z - waist) / 0.03) ** 2)
        # shoulder line: soft pad
        g = g + shoulder * np.exp(-((z - (neck - 0.075 * H)) / 0.035) ** 2) * np.abs(np.sin(th)) ** 2
        r = r + g + extra
        r = r + folds(th, z, waist - 0.02, hem - 0.05, fold * 2.1, k, seed)
        n = noise1(th * 9 + 3, seed, 2) * np.exp(-np.abs(z - waist) / 0.07) * (0.006 if belt is not None else 0.0025)
        upper = np.clip((z - waist + 0.05) / 0.12, 0, 1)
        n = n + (0.004 * noise1(th * 3.0 + z * 11, seed + 3, 3) + 0.003 * noise1(z * 26 + 2.5 * np.sin(th * 2), seed + 5, 2)) * (0.12 + 0.88 * upper)
        return r + n * wrinkle, c

    def pos(th, z, extra=0.0):
        r, c = radius(th, z, extra)
        return c[..., 0] + r * np.sin(th), c[..., 1] - r * np.cos(th), z

    over = np.clip((lap + 0.25 - (th - e)) / 0.25, 0, 1) * 0.0  # base sheet
    lift = np.where(U < 0.5, 0.010 * np.clip((0.35 - (th + lap)) / 0.12, 0, 1), 0)
    X, Y, Z = pos(th, z, lift + over)
    rr = 0.16 * H
    uv = np.stack([(th * rr).ravel(), z.ravel()], -1)
    sh = mesh('coat', np.stack([X, Y, Z], -1).reshape(-1, 3), [f[::-1] for f in grid_faces(nu, nv)], [mat, lining], 180, uv)
    so = sh.modifiers.new('s', 'SOLIDIFY')
    so.thickness = 0.005
    so.offset = -1
    so.material_offset = 1
    so.material_offset_rim = 0
    obs = [sh]

    # lapels
    if lapel in ('notch', 'shawl'):
        for side in (1, -1):
            nz, nw = 60, 14
            zz = np.linspace(zb - 0.02, ztop - 0.012, nz)
            t = (zz - zz[0]) / (zz[-1] - zz[0])
            if lapel == 'notch':
                w = np.interp(t, [0, 0.25, 0.60, 0.72, 0.74, 0.86, 1.0], [0.0, 0.17, 0.46, 0.52, 0.34, 0.36, 0.30])
            else:
                w = 0.42 * np.sin(np.clip(t * 1.05, 0, 1) * pi * 0.80) ** 0.8
            ed = _front_edge(zz, zb, ztop, amax, lap if side == 1 else 0.10)
            S, T = np.meshgrid(np.linspace(0, 1, nw), np.arange(nz))
            tt = ed[T] + S * w[T] - 0.015
            zq = zz[T] + S * 0.018 * (t[T])
            roll = 0.012 + 0.008 * np.sin(S * pi) + (0.010 if side == 1 else 0.0)
            x, y, zq = pos(side * tt, zq, roll)
            uvq = np.stack([(tt * rr).ravel(), zq.ravel()], -1)
            o = mesh('lapel', np.stack([x, y, zq], -1).reshape(-1, 3), grid_faces(nw, nz), collar_mat, 180, uvq)
            m = o.modifiers.new('s', 'SOLIDIFY')
            m.thickness = 0.006
            m.offset = 0
            obs.append(o)
        # collar: stands behind the neck and folds down to meet the lapels
        nu2, nv2 = 90, 16
        U2, V2 = np.meshgrid(np.linspace(0, 1, nu2), np.linspace(0, 1, nv2))
        a0 = amax + 0.02
        th2 = a0 + U2 * (TAU - 2 * a0)
        bk = np.sin(U2 * pi) ** 0.6
        prof_r = np.interp(V2, [0, 0.35, 0.5, 0.65, 1.0], [0.004, 0.006, 0.013, 0.022, 0.034])
        prof_z = np.interp(V2, [0, 0.35, 0.5, 0.65, 1.0], [-0.02, 0.022, 0.028, 0.020, -0.045])
        zc = ztop + 0.002 + prof_z * (0.45 + 0.75 * bk)
        rz, cz = b.ring(np.full_like(th2, ztop + 0.034 * H), th2)
        rq = rz + ease * 0.45 + 0.006 + prof_r * (0.8 + 0.5 * bk)
        x = cz[..., 0] + rq * np.sin(th2)
        y = cz[..., 1] - rq * np.cos(th2)
        o = mesh('collar', np.stack([x, y, zc], -1).reshape(-1, 3), grid_faces(nu2, nv2), collar_mat, 180,
                 np.stack([(th2 * 0.1).ravel(), zc.ravel()], -1))
        m = o.modifiers.new('s', 'SOLIDIFY')
        m.thickness = 0.006
        m.offset = 0
        obs.append(o)
    elif lapel == 'funnel':
        nu2, nv2 = 100, 18
        U2, V2 = np.meshgrid(np.linspace(0, 1, nu2), np.linspace(0, 1, nv2))
        th2 = -0.25 + U2 * (TAU + 0.35)
        zc = ztop - 0.015 + V2 * 0.085 * H + 0.012 * np.cos(th2) * V2
        rz, cz = b.ring(np.full_like(th2, ztop), th2)
        rq = rz * (1 - 0.10 * V2) + ease * 0.7 + 0.012 * V2 + 0.008 * (1 - U2) + 0.004 * noise1(th2 * 3 + V2 * 2, seed + 9)
        o = mesh('funnel', np.stack([cz[..., 0] + rq * np.sin(th2), cz[..., 1] - rq * np.cos(th2), zc], -1).reshape(-1, 3),
                 grid_faces(nu2, nv2), collar_mat, 180, np.stack([(th2 * 0.1).ravel(), zc.ravel()], -1))
        m = o.modifiers.new('s', 'SOLIDIFY')
        m.thickness = 0.008
        obs.append(o)

    # sleeves
    for s in 'LR':
        obs.append(sleeve(b, s, mat, ease=0.015 * sleeve_w, seed=seed + (0 if s == 'L' else 7), cuff=(collar_mat if cuffs else None), lining=lining))

    # buttons
    zs = np.linspace(zb - 0.015, max(hip - 0.12 * H, hem + 0.12), 4 if db else 5)
    for zq in zs:
        for a in ((-0.02 + lap * 0.62, -lap * 0.70) if db else (0.0,)):
            ta = np.array([a if not db else (0.27 if a > 0 else -0.21)])
            x, y, zz = pos(ta, np.array([zq]), 0.012 if ta[0] < 0.2 else 0.005)
            obs.append(place(lathe([(0, 0.004), (0.005, 0.0042), (0.009, 0.006), (0.0125, 0.005), (0.014, 0.002), (0.0135, 0)], button, 24),
                             (x[0], y[0], zz[0]), (90, 0, math.degrees(ta[0]))))
    # belt
    if belt is not None:
        nu2 = 120
        t = np.linspace(-pi, pi, nu2, endpoint=False)
        rings = []
        for dz, off in ((-0.022, 0.004), (-0.021, 0.009), (0.021, 0.009), (0.022, 0.004)):
            zq = np.full_like(t, waist + dz) + 0.004 * np.sin(t)
            rings.append(np.stack(pos(t, zq, off + 0.004), -1))
        obs.append(loft(rings, belt, 'belt', cap=False, uvscale=(0.6, 0.05)))
        x, y, zz = pos(np.array([0.06]), np.array([waist]), 0.02)
        obs.append(place(knot(belt, seed), (x[0], y[0], zz[0]), (0, 0, 4)))
    if pockets:
        for sd in (1, -1):
            zz, aa = np.meshgrid(np.linspace(hip + 0.045 * H, hip + 0.0 * H, 8), np.linspace(0.62, 1.22, 16), indexing='ij')
            x, y, q = pos(sd * aa, zz + 0.03 * (aa - 0.62), 0.007)
            o = mesh('flap', np.stack([x, y, q], -1).reshape(-1, 3), grid_faces(16, 8), mat, 180, np.stack([(aa * rr).ravel(), q.ravel()], -1))
            m = o.modifiers.new('s', 'SOLIDIFY')
            m.thickness = 0.006
            m.offset = 0
            obs.append(o)
    if fur_trim is not None:
        from .props.soft import fur_on
        zq = np.array([hem + 0.03, hem + 0.055, hem + 0.055, hem + 0.03, hem - 0.012, hem - 0.012])
        t = np.linspace(-pi, pi, 90, endpoint=False)
        rings = [np.stack(pos(t, np.full_like(t, a), o), -1) for a, o in zip(zq, (0.0, 0.006, 0.02, 0.028, 0.020, 0.0))]
        rg = loft(rings, fur_trim, 'trim', cap=False)
        obs += [rg, fur_on(rg, 14000, 0.018, fur_trim, seed)]
    return group(obs, 'coat')


def knot(mat, seed=0, L=0.34):
    """Tied belt: knot plus two hanging tails."""
    obs = [ball(0.021, mat, (0, -0.004, 0), 20, scale=(1.15, 0.7, 1.0))]
    for sd, l in ((-1, L), (1, L * 0.86)):
        def fn(U, V, sd=sd, l=l):
            w = 0.040
            x = sd * (0.012 + 0.035 * V + 0.01 * np.sin(V * 5)) + (U - 0.5) * w * (0.55 + 0.45 * np.clip(V * 4, 0, 1))
            y = -0.012 - 0.012 * np.sin(V * 3) + 0.004 * np.sin(U * 6 + V * 7)
            return x, y, -V * l - 0.008 * U
        obs.append(sheet(fn, 8, 30, mat, thick=0.005))
    return group(obs, 'knot')


def _arm_path(b, s, n=60, z_ext=0.0, end='wrist'):
    j = b.j
    sh = j[f'upperarm01.{s}']
    el = j[f'lowerarm01.{s}']
    wr = j[f'wrist.{s}'] if f'wrist.{s}' in j else b.jt[f'lowerarm02.{s}']
    d0 = (el - sh)
    cl = j[f'clavicle.{s}']
    inn = sh + (cl - sh) * 0.42 + np.array([0, 0.006, -0.012])
    p = np.array([inn, sh + (cl - sh) * 0.08 + d0 * 0.02, sh + d0 * 0.22, sh + d0 * 0.6, el, el + (wr - el) * 0.5, wr + (wr - el) * 0.05])
    P = spline(p, n)
    return P


def _frames(P):
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0, 1.0, 0])
    A = np.cross(T, ref)
    A /= np.linalg.norm(A, axis=1)[:, None]
    B = np.cross(T, A)
    return T, A, B


def sleeve(b, s, mat, ease=0.02, seed=0, cuff=None, length=1.0, lining=None, r0=None, r1=None, puff=0.0):
    n, k = 90, 44
    P = _arm_path(b, s, n)
    if length < 1:
        P = P[:int(n * length)]
        n = len(P)
    T, A, B = _frames(P)
    t = np.linspace(0, 1, n)[:, None]
    th = np.linspace(0, TAU, k, endpoint=False)[None]
    H = b.height / 1.78
    f = 1.0 if b.kind != 'male' else 1.22
    r = np.interp(t[:, 0] * length, [0, 0.08, 0.16, 0.26, 0.6, 0.82, 1.0], [0.036, 0.043, 0.049, 0.048, 0.040, 0.035, 0.030])[:, None] * H * f + ease * np.interp(t, [0, .15], [.2, 1])
    if r0:
        r = r + np.interp(t, [0, 1], [r0, r1 or 0])
    r = r + puff * np.exp(-((t - 0.12) / 0.10) ** 2)
    # elbow and forearm creases
    cr = 0.006 * noise1(t * 26 + 1.6 * np.sin(th + 1), seed, 2) * (np.exp(-((t - 0.52) / 0.12) ** 2) + 0.35 + 0.6 * np.exp(-((t - 0.95) / 0.08) ** 2))
    cr = cr + 0.004 * noise1(t * 9 + th * 1.5, seed + 2, 2) * 0.7
    r = r * (1 + 0.06 * np.cos(2 * th)) + cr
    V = P[:, None] + A[:, None] * (r * np.cos(th))[..., None] + B[:, None] * (r * np.sin(th))[..., None]
    uv = np.stack([np.tile(th[0] * 0.055, n), np.repeat(-t[:, 0] * 0.6, k)], -1)
    o = mesh('sleeve', V.reshape(-1, 3), grid_faces(k, n, wrap_u=True), [mat, lining or mat], 180, uv)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = 0.005
    m.offset = -1
    m.material_offset = 1
    m.material_offset_rim = 0
    obs = [o]
    if cuff is not None:
        i0 = int(n * 0.86)
        R = r[i0:] + 0.006
        R[0] -= 0.007
        V = P[i0:, None] + A[i0:, None] * (R * np.cos(th))[..., None] + B[i0:, None] * (R * np.sin(th))[..., None]
        c = mesh('cuff', V.reshape(-1, 3), grid_faces(k, n - i0, wrap_u=True), cuff, 180,
                 np.stack([np.tile(th[0] * 0.055, n - i0), np.repeat(-t[i0:, 0] * 0.6, k)], -1))
        m = c.modifiers.new('s', 'SOLIDIFY')
        m.thickness = 0.004
        obs.append(c)
    return group(obs, 'sleeve')


def top(b, mat, hem=None, ease=0.012, neck='crew', sleeves=True, seed=3, rib=None, sleeve_len=1.0, ztop=None, wrinkle=1.0):
    """Jumper / roll-neck / bodice."""
    H = b.height / 1.78
    hem = hem if hem is not None else b.hip + 0.03
    ztop = ztop or b.neck - (0.02 if neck != 'v' else 0.03) * H
    nu, nv = 130, 100
    U, V = np.meshgrid(np.linspace(-pi, pi, nu, endpoint=False), np.linspace(0, 1, nv))
    z = ztop - V * (ztop - hem)
    r, c = b.ring(z, U)
    r = r + ease + 0.010 * np.exp(-((z - b.waist) / 0.09) ** 2)
    r = r + wrinkle * (0.003 * noise1(U * 3 + z * 16, seed, 3) + 0.004 * noise1(z * 30 + 2 * np.sin(U * 2), seed + 1, 2) * np.exp(-((z - b.waist) / 0.12) ** 2))
    uv = np.stack([((U + pi) * 0.15).ravel(), z.ravel()], -1)
    o = mesh('top', np.stack([c[..., 0] + r * np.sin(U), c[..., 1] - r * np.cos(U), z], -1).reshape(-1, 3), grid_faces(nu, nv, wrap_u=True), mat, 180, uv)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = 0.005
    m.offset = -1
    obs = [o]
    if neck == 'roll':
        t = np.linspace(-pi, pi, 64, endpoint=False)
        rings = []
        for dz, off in ((-0.02, 0.012), (0.03, 0.014), (0.062, 0.016), (0.068, 0.020), (0.060, 0.025), (0.02, 0.026), (-0.004, 0.024)):
            rr, cc = b.ring(np.full_like(t, min(ztop + max(dz, 0) + 0.01, b.zs[-1])), t)
            rings.append(np.stack([cc[:, 0] + (rr + off) * np.sin(t), cc[:, 1] - (rr + off) * np.cos(t), np.full_like(t, ztop + dz)], -1))
        obs.append(loft(rings, rib or mat, 'roll', cap=False, uvscale=(0.5, 0.1)))
    if sleeves:
        for s in 'LR':
            obs.append(sleeve(b, s, mat, ease=ease + 0.002, seed=seed + ord(s), length=sleeve_len))
    return group(obs, 'top')


def skirt(b, mat, ztop=None, hem=0.45, flare=0.25, k=12, amp=0.05, ease=0.008, seed=2, power=1.0, train=0.0, thick=0.003, cage=None):
    """Full or slim skirt from the waist. power<1 bells out early."""
    ztop = ztop or b.waist + 0.01
    nu, nv = 320, 110
    U, V = np.meshgrid(np.linspace(-pi, pi, nu, endpoint=False), np.linspace(0, 1, nv))
    z = ztop - V * (ztop - hem)
    zz = np.maximum(z, b.hip - 0.02)
    r, c = b.ring(zz, U)
    t = np.clip((ztop - z) / (ztop - hem), 0, 1)
    bell = flare * np.sin(np.clip(t, 0, 1) * pi / 2) ** power if power < 1 else flare * t ** power
    r = r + ease + bell + folds(U, z, ztop + 0.02, hem, amp, k, seed, 1.3) * (1 if amp else 0)
    r = r + train * t ** 2 * np.clip(-np.cos(U), 0, 1)
    c2, _ = b.ring(np.full_like(z, b.waist), U)
    z = z + 0.01 * noise1(U * 4, seed) * t
    uv = np.stack([((U + pi) * 0.3).ravel(), z.ravel()], -1)
    o = mesh('skirt', np.stack([c[..., 0] + r * np.sin(U), c[..., 1] - r * np.cos(U), z], -1).reshape(-1, 3), grid_faces(nu, nv, wrap_u=True), mat, 180, uv)
    if thick:
        m = o.modifiers.new('s', 'SOLIDIFY')
        m.thickness = thick
    return o


def trousers(b, mat, hem=0.05, ease=0.018, seed=4):
    """Two lofted legs following the posed limb joints, plus a seat yoke."""
    obs = []
    H = b.height / 1.78
    fm = 1.12 if b.kind == 'male' else 1.0
    for s in 'LR':
        hipj = b.j[f'upperleg01.{s}']
        kn = b.j[f'lowerleg01.{s}']
        an = b.j[f'foot.{s}']
        an = an.copy()
        an[2] = max(hem, 0.03)
        P = spline(np.array([hipj + (hipj - kn) * 0.06, hipj + (kn - hipj) * 0.35, kn, (kn + an) / 2, an]), 90)
        T, A, B = _frames(P)
        t = np.linspace(0, 1, 90)[:, None]
        th = np.linspace(0, TAU, 52, endpoint=False)[None]
        r = np.interp(t, [0, 0.12, 0.3, 0.5, 0.7, 1], [0.098, 0.092, 0.078, 0.060, 0.056, 0.052]) * H * fm + ease
        cr = 0.007 * noise1(t * 24 + 1.5 * np.sin(th), seed + ord(s), 2) * (0.25 + np.exp(-((t - 0.5) / 0.12) ** 2) + 1.2 * np.exp(-((t - 0.96) / 0.08) ** 2))
        crease = 0.008 * np.exp(-(((th - pi * 1.5 + pi) % TAU - pi) / 0.10) ** 2)
        r = r + cr + crease
        V = P[:, None] + A[:, None] * (r * np.cos(th))[..., None] + B[:, None] * (r * np.sin(th))[..., None]
        obs.append(mesh('leg', V.reshape(-1, 3), grid_faces(52, 90, wrap_u=True), mat, 180,
                        np.stack([np.tile(th[0] * 0.08, 90), np.repeat(-t[:, 0], 52)], -1)))
    obs.append(top(b, mat, hem=b.hip - 0.05, ease=ease * 0.7, sleeves=False, ztop=b.waist + 0.02, seed=seed))
    return group(obs, 'trousers')


def scarf_worn(b, mat, seed=0, fringe=True, tail=0.55):
    """Wrapped scarf: two loops round the neck and hanging tails with fringe."""
    obs = []
    z0 = b.neck + 0.005
    for i in range(3):
        t = np.linspace(-pi, pi, 72, endpoint=False)
        r, c = b.ring(np.full_like(t, min(z0 + 0.02 * i, b.zs[-1])), t)
        R = r + 0.030 + 0.010 * (2 - i)
        zc = z0 + 0.024 * i - 0.034 * np.cos(t + 0.3 * i) - 0.004
        P = np.stack([c[:, 0] + R * np.sin(t), c[:, 1] - R * np.cos(t), zc], -1)
        a = np.linspace(0, TAU, 18, endpoint=False)
        Tn = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        Tn /= np.linalg.norm(Tn, axis=1)[:, None]
        up = np.array([0, 0, 1.0])
        o2 = np.cross(Tn, up)
        o2 /= np.linalg.norm(o2, axis=1)[:, None]
        rr = 0.024 * (1 + 0.25 * noise1(np.arange(72)[:, None] * 0.35 + a[None] * 1.2, seed + i, 3)[..., None])
        V = P[:, None] + o2[:, None] * (np.cos(a)[None, :, None] * rr * 0.75) + up[None, None] * (np.sin(a)[None, :, None] * rr * 1.25)
        obs.append(mesh('loop', V.reshape(-1, 3), grid_faces(18, 72, wrap_u=True, wrap_v=True), mat, 180,
                        np.stack([np.tile(a * 0.03, 72), np.repeat(np.arange(72) * 0.012, 18)], -1)))
    for sd, l in ((-1, tail), (1, tail * 0.82)):
        nv = 60

        def fn(U, V, sd=sd, l=l):
            z = z0 - 0.03 - V * l
            th = sd * (0.16 + 0.05 * V) + (U - 0.5) * (0.62 + 0.2 * V)
            r, c = b.ring(np.clip(z, b.hip, 9), th)
            r = r + 0.040 + 0.010 * np.sin(U * 9 + sd) * (0.6 + V) + 0.006 * (sd > 0) + 0.004 * noise1(V * 8 + U * 2, seed)
            return c[..., 0] + r * np.sin(th), c[..., 1] - r * np.cos(th), z
        s = sheet(fn, 20, nv, mat, thick=0.008, uvscale=(0.18, l))
        obs.append(s)
        if fringe:
            paths = []
            for q in np.linspace(0.02, 0.98, 26):
                x, y, z = fn(np.array([[q]]), np.array([[1.0]]))
                p0 = np.array([x[0, 0], y[0, 0], z[0, 0]])
                e = np.random.RandomState(int(q * 1000)).uniform(-1, 1, 2) * 0.006
                paths.append([p0 + (0, 0, 0.004), p0 + (e[0] * .5, e[1], -0.03), p0 + (e[0], e[1], -0.065)])
            obs.append(tubes(paths, 0.0022, mat))
    return group(obs, 'scarf')


def hat_worn(b, mat, kind='beret', band=None, tilt=8):
    """Hat sitting on the abstract head."""
    from .props.fashion import hat
    c, r = b.head_c, b.head_r
    h = hat(kind, mat, band, r=r[0] * 1.12)
    return place(h, (c[0], c[1] + 0.008, c[2] + r[2] * 0.36), (-7, tilt, math.degrees(math.atan2(b.head_R[1, 0], b.head_R[0, 0]))))


def pumps(b, mat, sole=None):
    """Court shoes: shrink-wrap the feet and add heels."""
    foot = np.zeros(len(b.X), bool)
    obs = []
    for s in 'LR':
        an = b.j[f'foot.{s}']
        near = (np.abs(b.X[:, 0] - an[0]) < 0.11) & (b.X[:, 2] < an[2] - 0.004) & (np.linalg.norm(b.X[:, :2] - an[:2], axis=1) < 0.24)
        foot |= near
        heelp = b.X[near]
        i = heelp[:, 1].argmax()
        hp = heelp[i]
        obs.append(place(lathe([(0.0, 0), (0.006, 0), (0.006, hp[2] * 0.4), (0.010, hp[2] * 0.8), (0.022, hp[2] * 1.0 + 0.012), (0, hp[2] + 0.014)], mat, 20),
                         (hp[0], hp[1] - 0.026, 0.0)))
    # normals offset
    X = b.X.copy()
    n = np.zeros_like(X)
    for q in b.f:
        if foot[q].all():
            a = np.cross(X[q[1]] - X[q[0]], X[q[2]] - X[q[0]])
            n[q] += a
    ln = np.linalg.norm(n, axis=1)[:, None]
    X = X + np.where(ln > 0, n / np.maximum(ln, 1e-9), 0) * 0.004
    vamp = []
    for q in b.f:
        if foot[q].all():
            c = X[q].mean(0)
            s = 'L' if c[0] > 0 else 'R'
            an = b.j[f'foot.{s}']
            fwd = an[1] - c[1]
            if not (c[2] > 0.045 + 0.10 * max(0, 0.12 - fwd) and fwd > 0.02 and fwd < 0.135):
                vamp.append(q)
    o = mesh('pumps', X, vamp, mat, 180)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = 0.003
    ss = o.modifiers.new('ss', 'SUBSURF')
    ss.levels = ss.render_levels = 1
    obs.append(o)
    return group(obs, 'pumps')


def boots(b, mat, h=.36, heel=.055, **k):
    """Tall boots over the feet of a flat-footed Body(heel=0); lift the figure by `heel`."""
    from .props.fashion import boot
    obs = []
    for s in 'LR':
        an = b.j[f'foot.{s}']
        kn = b.j[f'lowerleg01.{s}']
        o = boot(mat, h, heel, **k)
        yaw = 10 if s == 'L' else -10
        o.location = (an[0], an[1] - .012, an[2] - .085 - heel)
        o.rotation_euler = (math.atan2(-(kn[1] - an[1]), kn[2] - an[2]) * .5, math.atan2(kn[0] - an[0], kn[2] - an[2]), math.radians(yaw))
        obs.append(o)
    return group(obs, 'boots')
