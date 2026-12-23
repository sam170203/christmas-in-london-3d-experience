"""Reads the CC0 MakeHuman data (base mesh, macro/detail targets, rig weights) straight from the
MPFB2 data folder and builds a body for a set of parameters. No MakeHuman/MPFB code is used.
Units out: metres, Y up, facing +Z, feet on y = 0."""
import gzip, json, os, functools
import numpy as np

SCRATCH = os.environ.get('PEOPLE_SCRATCH', '/tmp/christmas-in-london/people')
MPFB = os.environ.get('MPFB_DATA', '/tmp/christmas-in-london/ext/mpfb2/src/mpfb/data')

BODY = (0, 13380); TIGHTS = (15328, 18002); SKIRT = (18002, 18722); HAIR = (18722, 19150)
EYE_L = (14598, 14670); EYE_R = (14670, 14742)


@functools.lru_cache(None)
def base():
    c = os.path.join(SCRATCH, 'base.npz')
    if os.path.exists(c):
        d = np.load(c, allow_pickle=True)
        return d['v'], d['vt'], d['groups'].item()
    v, vt, g, F = [], [], None, {}
    for l in open(os.path.join(MPFB, '3dobjs/base.obj')):
        if l.startswith('v '): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): vt.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '): g = l.split()[1]
        elif l.startswith('f '):
            t = [[int(q) - 1 for q in p.split('/')[:2]] for p in l.split()[1:]]
            if len(t) == 3: t.append(t[2])
            F.setdefault(g, []).append(t)
    G = {k: np.array(x, np.int32) for k, x in F.items()}
    v, vt = np.array(v), np.array(vt)
    np.savez(c, v=v, vt=vt, groups=np.array(G, dtype=object))
    return v, vt, G


@functools.lru_cache(None)
def target(rel):
    p = os.path.join(MPFB, 'targets', rel + '.target.gz')
    if not os.path.exists(p): return None
    i, d = [], []
    for l in gzip.open(p, 'rt'):
        if l[0] in '#\n': continue
        s = l.split(); i.append(int(s[0])); d.append([float(x) for x in s[1:4]])
    return np.array(i, np.int32), np.array(d).reshape(-1, 3)


def _split(x, stops):
    """stops: [(value,name)...] ascending -> {name: weight}"""
    for (a, n), (b, m) in zip(stops, stops[1:]):
        if x <= b:
            t = (x - a) / (b - a)
            return {k: w for k, w in ((n, 1 - t), (m, t)) if w > 1e-6}
    return {stops[-1][1]: 1.0}


def macro(gender=0., age=.5, muscle=.5, weight=.5, height=.5, proportions=.5, cup=.5, firm=.5,
          caucasian=1., african=0., asian=0.):
    g = _split(gender, [(0, 'female'), (1, 'male')])
    a = _split(age, [(0, 'baby'), (.1875, 'child'), (.5, 'young'), (1, 'old')])
    m = _split(muscle, [(0, 'minmuscle'), (.5, 'averagemuscle'), (1, 'maxmuscle')])
    w = _split(weight, [(0, 'minweight'), (.5, 'averageweight'), (1, 'maxweight')])
    h = _split(height, [(0, 'minheight'), (.5, ''), (1, 'maxheight')])
    p = _split(proportions, [(0, 'uncommonproportions'), (.5, ''), (1, 'idealproportions')])
    c = _split(cup, [(0, 'mincup'), (.5, 'averagecup'), (1, 'maxcup')])
    fi = _split(firm, [(0, 'minfirmness'), (.5, 'averagefirmness'), (1, 'maxfirmness')])
    s = caucasian + african + asian
    r = {'caucasian': caucasian / s, 'african': african / s, 'asian': asian / s}
    T = {}
    add = lambda k, x: T.__setitem__(k, T.get(k, 0) + x)
    for gn, gw in g.items():
        for an, aw in a.items():
            for rn, rw in r.items():
                if rw > 0: add(f'macrodetails/{rn}-{gn}-{an}', gw * aw * rw)
            for mn, mw in m.items():
                for wn, ww in w.items():
                    k = gw * aw * mw * ww
                    add(f'macrodetails/universal-{gn}-{an}-{mn}-{wn}', k)
                    for hn, hw in h.items():
                        if hn: add(f'macrodetails/height/{gn}-{an}-{mn}-{wn}-{hn}', k * hw)
                    for pn, pw in p.items():
                        if pn: add(f'macrodetails/proportions/{gn}-{an}-{mn}-{wn}-{pn}', k * pw)
                    if gn == 'female':
                        for cn, cw in c.items():
                            for fn, fw in fi.items():
                                if (cn, fn) != ('averagecup', 'averagefirmness'):
                                    add(f'breast/{gn}-{an}-{mn}-{wn}-{cn}-{fn}', k * cw * fw)
    return T


def shape(macros, details=None, expression=None):
    """details: {'nose/nose-hump-incr': .3, 'eyes/*-eye-scale-incr': .2} ('*' = l and r)."""
    v = base()[0].copy()
    T = macro(**macros)
    for k, x in (details or {}).items():
        for kk in ([k.replace('*', s) for s in 'lr'] if '*' in k else [k]):
            assert target(kk) is not None, kk
            T[kk] = T.get(kk, 0) + x
    for k, x in (expression or {}).items():
        r = 'caucasian'
        kk = f'expression/units/{r}/{k}'
        assert target(kk) is not None, kk
        T[kk] = T.get(kk, 0) + x
    for k, x in T.items():
        t = target(k)
        if t is None: continue
        v[t[0]] += t[1] * x
    v *= .1
    v[:, 1] -= v[BODY[0]:BODY[1], 1].min()
    return v


@functools.lru_cache(None)
def vgroups():
    return json.load(open(os.path.join(MPFB, 'mesh_metadata/basemesh_vertex_groups.json')))


def cube(v, name):
    a, b = vgroups()[name][0]
    return v[a:b + 1].mean(0)


# --------------------------------------------------------------------------- skeleton
# name, parent, head joint, tail joint, MakeHuman 'default' rig bones that collapse into it
def _sided(s):
    S = s.upper(); q = '.' + S
    fin = lambda k, js: [f'finger{f}-{j}{q}' for f in range(2, 6) for j in js]
    return [
        (f'Shoulder{S}', 'Chest', f'joint-{s}-clavicle', f'joint-{s}-shoulder', ['clavicle' + q, 'shoulder01' + q]),
        (f'Arm{S}', f'Shoulder{S}', f'joint-{s}-shoulder', f'joint-{s}-elbow', ['upperarm01' + q, 'upperarm02' + q]),
        (f'ForeArm{S}', f'Arm{S}', f'joint-{s}-elbow', f'joint-{s}-hand', ['lowerarm01' + q, 'lowerarm02' + q]),
        (f'Hand{S}', f'ForeArm{S}', f'joint-{s}-hand', f'joint-{s}-finger-3-1', ['wrist' + q] + [f'metacarpal{i}{q}' for i in range(1, 5)]),
        (f'Fing{S}', f'Hand{S}', f'joint-{s}-finger-3-1', f'joint-{s}-finger-3-2', fin(0, [1])),
        (f'FingB{S}', f'Fing{S}', f'joint-{s}-finger-3-2', f'joint-{s}-finger-3-4', fin(0, [2, 3])),
        (f'Thumb{S}', f'Hand{S}', f'joint-{s}-finger-1-1', f'joint-{s}-finger-1-4', [f'finger1-{j}{q}' for j in (1, 2, 3)]),
        (f'UpLeg{S}', 'Hips', f'joint-{s}-upper-leg', f'joint-{s}-knee', ['pelvis' + q, 'upperleg01' + q, 'upperleg02' + q]),
        (f'Leg{S}', f'UpLeg{S}', f'joint-{s}-knee', f'joint-{s}-ankle', ['lowerleg01' + q, 'lowerleg02' + q]),
        (f'Foot{S}', f'Leg{S}', f'joint-{s}-ankle', f'joint-{s}-toe-2-1', ['foot' + q]),
        (f'Toe{S}', f'Foot{S}', f'joint-{s}-toe-2-1', f'joint-{s}-toe-2-4', [f'toe{a}-{b}{q}' for a in range(1, 6) for b in range(1, 4)]),
    ]


BONES = [
    ('Hips', None, 'joint-pelvis', 'joint-spine-4', ['root', 'spine05']),
    ('Spine', 'Hips', 'joint-spine-4', 'joint-spine-2', ['spine04', 'spine03']),
    ('Chest', 'Spine', 'joint-spine-2', 'joint-neck', ['spine02', 'spine01', 'breast.L', 'breast.R']),
    ('Neck', 'Chest', 'joint-neck', 'joint-head', ['neck01', 'neck02', 'neck03']),
    ('Head', 'Neck', 'joint-head', 'joint-head-2', None),   # None: everything left over
] + _sided('l') + _sided('r') + [
    # coat / skirt panels: hang from the hips, simulated per clip
    ('SkFL', 'Hips', None, None, []), ('SkFR', 'Hips', None, None, []),
    ('SkSL', 'Hips', None, None, []), ('SkSR', 'Hips', None, None, []),
    ('SkBL', 'Hips', None, None, []), ('SkBR', 'Hips', None, None, []),
    # whatever is held in each hand (follows the hand unless a clip places it)
    ('PropL', 'HandL', None, None, []), ('PropR', 'HandR', None, None, []),
]
BNAME = [b[0] for b in BONES]
BI = {n: i for i, n in enumerate(BNAME)}
PARENT = np.array([-1 if b[1] is None else BI[b[1]] for b in BONES])
NB = len(BONES)
SKIRT_ANG = {'SkFL': 35, 'SkFR': -35, 'SkSL': 95, 'SkSR': -95, 'SkBL': 150, 'SkBR': -150}  # degrees from +Z towards +X


def joints(v):
    """head and tail positions for every bone"""
    H, T = np.zeros((NB, 3)), np.zeros((NB, 3))
    for i, (n, p, a, b, _) in enumerate(BONES):
        if a: H[i], T[i] = cube(v, a), cube(v, b)
    hip = (H[BI['UpLegL']] + H[BI['UpLegR']]) / 2
    knee = (H[BI['LegL']] + H[BI['LegR']]) / 2
    r = abs(H[BI['UpLegL']][0]) * 1.45
    for n, a in SKIRT_ANG.items():
        a = np.radians(a)
        H[BI[n]] = hip + [np.sin(a) * r, .02, np.cos(a) * r * .8]
        T[BI[n]] = H[BI[n]] * [1, 0, 1] + [0, knee[1] - .1, 0]
    for s in 'LR':
        H[BI['Prop' + s]] = H[BI['Hand' + s]]; T[BI['Prop' + s]] = T[BI['Hand' + s]]
    return H, T


@functools.lru_cache(None)
def weights():
    """(19158, NB) collapsed deform weights"""
    w = json.load(open(os.path.join(MPFB, 'rigs/standard/weights.default.json')))['weights']
    owner = {}
    for i, b in enumerate(BONES):
        for m in (b[4] or []): owner[m] = i
    W = np.zeros((19158, NB))
    for k, l in w.items():
        i = owner.get(k, BI['Head'])
        if l:
            a = np.array(l); np.add.at(W[:, i], a[:, 0].astype(int), a[:, 1])
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def fit_to(v, H, Ha):
    """Warps a body so its joints land on the archetype joints (linear blend of per-bone similarity moves)."""
    W = weights()
    n = np.zeros((len(v), 3))
    for i, b in enumerate(BONES):
        if b[4] == []: continue
        # rotate+scale the bone segment onto the archetype's
        kids = [j for j in range(NB) if PARENT[j] == i and BONES[j][4] != []]
        a0, a1 = H[i], Ha[i]
        M = np.eye(3)
        nm = BNAME[i]
        nxt = {'Arm': 'ForeArm', 'ForeArm': 'Hand', 'UpLeg': 'Leg', 'Leg': 'Foot', 'Shoulder': 'Arm'}
        for k, q in nxt.items():
            if nm[:-1] == k:
                j = BI[q + nm[-1]]
                d0, d1 = H[j] - a0, Ha[j] - a1
                M = _align(d0, d1)
                s = np.linalg.norm(d1) / np.linalg.norm(d0)
                u = d0 / np.linalg.norm(d0)
                M = M @ (np.eye(3) + (s - 1) * np.outer(u, u))
        n += W[:, i:i + 1] * ((v - a0) @ M.T + a1)
    return n


def _align(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    c = np.cross(a, b); d = a @ b
    K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    return np.eye(3) + K + K @ K / (1 + d)
