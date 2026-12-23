"""Motion: CMU mocap (BVH) -> our skeleton, seamless loops with locked feet, authored arm work on top, coat panels, props.

Everything is expressed as global rotations R[t, bone] relative to the bind pose plus the hip position, so a skin matrix is
simply  x -> R (x - H[bone]) + pos[bone]."""
import os, numpy as np
from scipy.spatial.transform import Rotation as Rot, Slerp
from scipy import ndimage as ndi
import mh
from mh import BI, NB, PARENT, BNAME

CMU = os.environ.get('CMU_BVH', '/tmp/christmas-in-london/ext/cmu-mocap/data')
FPS = 30
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
rx = lambda a: Rot.from_euler('x', np.asarray(a, float)[..., None], degrees=True).as_matrix()
ry = lambda a: Rot.from_euler('y', np.asarray(a, float)[..., None], degrees=True).as_matrix()
rz = lambda a: Rot.from_euler('z', np.asarray(a, float)[..., None], degrees=True).as_matrix()


# ------------------------------------------------------------------------------------------- source
def load_bvh(clip):
    """clip 'NN_MM' -> dict(names, parent, off, G (T,J,3,3) global rotations, P (T,J,3) global positions) at 30 fps; index 0 is the T-pose"""
    a = clip.split('_')[0]; L = open(f'{CMU}/{int(a):03d}/{clip}.bvh').read().split('\n'); names, parent, off, ch, st = [], [], [], [], []; i = 0; end = False
    while not L[i].startswith('MOTION'):
        t = L[i].split(); i += 1
        if not t: continue
        if t[0] in ('ROOT', 'JOINT'): names.append(t[1]); parent.append(st[-1] if st else -1); off.append(None); ch.append([]); st.append(len(names) - 1)
        elif t[0] == 'End': st.append(None)
        elif t[0] == '}': st.pop()
        elif t[0] == 'OFFSET' and st[-1] is not None: off[st[-1]] = [float(x) for x in t[1:4]]
        elif t[0] == 'CHANNELS': ch[-1] = t[2:]
    n = int(L[i + 1].split()[1]); D = np.array([[float(x) for x in l.split()] for l in L[i + 3:i + 3 + n]]); J = len(names); off = np.array(off)
    k = 0; Rl = []; root = None
    for j in range(J):
        c = ch[j]; d = D[:, k:k + len(c)]; k += len(c)
        if len(c) == 6: root = d[:, :3]; d = d[:, 3:]; c = c[3:]
        Rl.append(Rot.from_euler(''.join(x[0] for x in c), d, degrees=True).as_matrix())
    G, P = [None] * J, [None] * J
    for j in range(J):
        p = parent[j]
        if p < 0: G[j], P[j] = Rl[j], root
        else: G[j] = G[p] @ Rl[j]; P[j] = P[p] + np.einsum('tij,j->ti', G[p], off[j])
    G, P = np.stack(G, 1), np.stack(P, 1); idx = np.r_[0, np.arange(1, n, 4)]                      # 120 -> 30 fps
    q = Rot.from_matrix(G[1:].reshape(-1, 3, 3)).as_quat().reshape(n - 1, J, 4)
    for t in range(1, n - 1): q[t] *= np.where((q[t] * q[t - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    q = ndi.gaussian_filter1d(q, 1.8, axis=0, mode='nearest'); Ps = ndi.gaussian_filter1d(P[1:], 1.8, axis=0, mode='nearest')
    G = np.concatenate([G[:1], Rot.from_quat(q[::4].reshape(-1, 4)).as_matrix().reshape(-1, J, 3, 3)]); P = np.concatenate([P[:1], Ps[::4]])
    return dict(names=names, I={n: i for i, n in enumerate(names)}, G=G, P=P)


SRC = {'Hips': 'Hips', 'Spine': 'LowerBack', 'Chest': 'Spine1', 'Neck': 'Neck1', 'Head': 'Head'}
for s, S_ in (('L', 'Left'), ('R', 'Right')):
    SRC.update({f'Shoulder{s}': S_ + 'Shoulder', f'Arm{s}': S_ + 'Arm', f'ForeArm{s}': S_ + 'ForeArm', f'Hand{s}': S_ + 'Hand', f'UpLeg{s}': S_ + 'UpLeg', f'Leg{s}': S_ + 'Leg', f'Foot{s}': S_ + 'Foot', f'Toe{s}': S_ + 'ToeBase'})
NEXT = {'Arm': 'ForeArm', 'ForeArm': 'Hand', 'UpLeg': 'Leg', 'Leg': 'Foot'}


class Rig:
    """bind joints of an archetype"""
    def __init__(s, H, T, lift):
        s.H, s.T, s.lift = H, T, lift; s.k = H[BI['Head']][1] / 1.50; s.off = np.array([H[i] - H[PARENT[i]] if PARENT[i] >= 0 else H[i] for i in range(NB)])
        s.hipy = H[BI['UpLegL']][1]; s.leg = np.linalg.norm(H[BI['LegL']] - H[BI['UpLegL']]) + np.linalg.norm(H[BI['FootL']] - H[BI['LegL']])
        # hands: finger direction and palm normal in bind
        s.hand = {}
        for q in 'LR':
            f = unit(T[BI['Hand' + q]] - H[BI['Hand' + q]]); th = T[BI['Thumb' + q]] - H[BI['Hand' + q]]; th = unit(th - f * (th @ f)); p = np.cross(f, th) * (1 if q == 'L' else -1); s.hand[q] = (f, p)


class Anim:
    def __init__(s, rig, n): s.rig = rig; s.R = np.tile(np.eye(3), (n, NB, 1, 1)); s.hip = np.tile(rig.H[0], (n, 1)); s.prop = {}; s.v = 0.; s.loop = True; s.n = n
    def copy(s): o = Anim(s.rig, s.n); o.R = s.R.copy(); o.hip = s.hip.copy(); o.v = s.v; o.loop = s.loop; o.prop = dict(s.prop); return o
    def pos(s):
        P = np.zeros((s.n, NB, 3)); P[:, 0] = s.hip
        for i in range(1, NB): p = PARENT[i]; P[:, i] = P[:, p] + np.einsum('tij,j->ti', s.R[:, p], s.rig.off[i])
        return P
    def tip(s, b, P=None): P = s.pos() if P is None else P; i = BI[b]; return P[:, i] + np.einsum('tij,j->ti', s.R[:, i], s.rig.T[i] - s.rig.H[i])
    def local(s, i): p = PARENT[i]; return np.einsum('tji,tjk->tik', s.R[:, p], s.R[:, i])
    def desc(s, i): o = [i]; [o.append(j) for j in range(NB) if PARENT[j] in o and j not in o]; return o
    def turn(s, b, M, local=False):
        """rotate bone b and everything below it by M (T,3,3) or (3,3), in world axes"""
        M = np.broadcast_to(M, (s.n, 3, 3)); i = BI[b]
        for j in s.desc(i): s.R[:, j] = M @ s.R[:, j]
    def cut(s, a, b): o = Anim(s.rig, b - a); o.R = s.R[a:b].copy(); o.hip = s.hip[a:b].copy(); o.v = s.v; return o


def retarget(rig, clip, a=0, b=None, hand=.5):
    m = load_bvh(clip); G, P, I = m['G'], m['P'], m['I']; T0 = G[0]; b = len(G) - 1 if b is None else b; X = slice(1 + a, 1 + b); n = len(G[X]); o = Anim(rig, n)
    leg = np.linalg.norm(P[0, I['LeftLeg']] - P[0, I['LeftUpLeg']]) + np.linalg.norm(P[0, I['LeftFoot']] - P[0, I['LeftLeg']]); sc = rig.leg / leg
    D = np.einsum('tjik,jlk->tjil', G[X], T0)                         # world rotation from the T-pose
    for i, nme in enumerate(BNAME):
        q = SRC.get(nme)
        if q is None: continue
        B = np.eye(3); st = nme[:-1]
        if st in NEXT:
            s0 = P[0, I[SRC[NEXT[st] + nme[-1]]]] - P[0, I[q]]; d0 = rig.H[BI[NEXT[st] + nme[-1]]] - rig.H[i]; B = mh._align(d0, s0)
        elif st == 'Hand': B = mh._align(rig.H[i] - rig.H[BI['ForeArm' + nme[-1]]], P[0, I[q]] - P[0, I[SRC['ForeArm' + nme[-1]]]])
        o.R[:, i] = D[:, I[q]] @ B
        if st == 'Hand' and hand < 1:
            f = o.R[:, BI['ForeArm' + nme[-1]]]; f2 = D[:, I[SRC['ForeArm' + nme[-1]]]] @ B; rel = Rot.from_matrix(np.einsum('tji,tjk->tik', f2, o.R[:, i])); o.R[:, i] = f2 @ Rot.from_rotvec(rel.as_rotvec() * hand).as_matrix()
    # the mocap hips joint sits at the pelvis centre; match hip-joint centres
    hc = (P[X, I['LeftUpLeg']] + P[X, I['RightUpLeg']]) / 2 * sc; my = (rig.H[BI['UpLegL']] + rig.H[BI['UpLegR']]) / 2 - rig.H[0]; o.hip = hc - np.einsum('tij,j->ti', o.R[:, 0], my)
    follow(o); return o


def follow(o, curl=22., thumb=10.):
    """bones without a source: fingers, skirt, props follow their parent"""
    for i, nme in enumerate(BNAME):
        if nme[:4] in ('Fing', 'Thum') or nme[:2] == 'Sk' or nme[:4] == 'Prop': o.R[:, i] = o.R[:, PARENT[i]]
    fingers(o, 'L', curl); fingers(o, 'R', curl)


def fingers(o, side, curl, thumb=8.):
    f, p = o.rig.hand[side]; ax = np.cross(f, p); c = np.broadcast_to(np.asarray(curl, float), (o.n,)); H = o.R[:, BI['Hand' + side]]
    M = lambda a: Rot.from_rotvec(np.radians(a)[:, None] * ax).as_matrix()
    o.R[:, BI['Fing' + side]] = H @ M(c); o.R[:, BI['FingB' + side]] = H @ M(c * 2.1); tx = f * .8 + 0 * p; o.R[:, BI['Thumb' + side]] = H @ Rot.from_rotvec(np.tile(np.radians(thumb) * tx * (-1 if side == 'L' else 1), (o.n, 1)) + np.radians(np.clip(c - 20, 0, 60) * .35)[:, None] * ax).as_matrix()


def heading(o):
    """yaw (degrees) of the hips per frame"""
    f = o.R[:, 0] @ np.array([0, 0, 1.]); return np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 2])))


def spin(o, yaw, piv=None):
    M = ry(-np.broadcast_to(yaw, (o.n,))); o.R = np.einsum('tij,tbjk->tbik', M, o.R); o.hip = np.einsum('tij,tj->ti', M, o.hip); return o


def qlerp(A, B, w):
    """blend rotation arrays (...,3,3); w broadcastable"""
    sh = A.shape[:-2]; r = Rot.from_matrix(np.einsum('...ji,...jk->...ik', A, B).reshape(-1, 3, 3)).as_rotvec().reshape(sh + (3,)); return A @ Rot.from_rotvec((r * np.asarray(w)[..., None]).reshape(-1, 3)).as_matrix().reshape(sh + (3, 3))


# ------------------------------------------------------------------------------------------- limbs
def two_bone(a, t, l1, l2, pole):
    """joint position for a chain a -> ? -> t bending towards pole; returns mid, clamped target"""
    d = t - a; L = np.linalg.norm(d, axis=1, keepdims=True); m = (l1 + l2) * .9985; t = np.where(L > m, a + d / L * m, t); d = t - a; L = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), abs(l1 - l2) * 1.05); u = d / L
    x = (l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L); h = np.sqrt(np.maximum(l1 ** 2 - x ** 2, 1e-8)); p = pole - u * (pole * u).sum(1, keepdims=True); return a + u * x + unit(p) * h, t


def frame(x, h):
    x = unit(x); h = unit(h - x * (h * x).sum(-1, keepdims=True)); return np.stack([x, h, np.cross(x, h)], -1)


def arm(o, side, target, pole, fingers_dir=None, palm=None, w=1., twist=.5):
    """puts the wrist at target (T,3 world). pole: where the elbow points. fingers_dir/palm: hand orientation"""
    rg = o.rig; A, F, Hn = BI['Arm' + side], BI['ForeArm' + side], BI['Hand' + side]; P = o.pos(); n = o.n; w = np.broadcast_to(np.asarray(w, float), (n,)); target = np.broadcast_to(target, (n, 3)); pole = np.broadcast_to(np.asarray(pole, float), (n, 3))
    u0, f0 = rg.H[F] - rg.H[A], rg.H[Hn] - rg.H[F]; el, tg = two_bone(P[:, A], target, np.linalg.norm(u0), np.linalg.norm(f0), pole)
    hb = np.array([-1., 0, 0]); u, f = el - P[:, A], tg - el; hinge = np.cross(unit(u), unit(f)); hinge = np.where(np.linalg.norm(hinge, axis=1, keepdims=True) < .02, np.cross(unit(u), -pole), hinge)
    RA = frame(u, hinge) @ frame(u0, hb).T; RF = frame(f, hinge) @ frame(f0, hb).T
    if fingers_dir is None: RH = RF
    else:
        fb, pb = rg.hand[side]; fd, pm = np.broadcast_to(np.asarray(fingers_dir, float), (n, 3)), np.broadcast_to(np.asarray(palm, float), (n, 3)); RH = frame(fd, pm) @ frame(fb, pb).T
        # share the twist about the forearm with the forearm bone
        rel = Rot.from_matrix(RH @ np.swapaxes(RF, 1, 2)).as_rotvec(); fu = unit(f); tw = (rel * fu).sum(1); RF = Rot.from_rotvec(fu * (tw * twist)[:, None]).as_matrix() @ RF
    old = {j: o.R[:, j].copy() for j in o.desc(A)}
    for j, Rn in ((A, RA), (F, RF), (Hn, RH)): o.R[:, j] = qlerp(old[j], Rn, w)
    for j in o.desc(Hn)[1:]: o.R[:, j] = o.R[:, Hn] @ np.swapaxes(old[Hn], 1, 2) @ old[j]


def leg(o, side, ankle, footR=None, w=1., pole=None):
    """moves the ankle to a target keeping the knee direction"""
    rg = o.rig; U, L, F, Te = [BI[x + side] for x in ('UpLeg', 'Leg', 'Foot', 'Toe')]; P = o.pos(); u0, f0 = rg.H[L] - rg.H[U], rg.H[F] - rg.H[L]; w = np.broadcast_to(np.asarray(w, float), (o.n,))
    pl = o.R[:, U] @ np.array([0, 0, 1.]) if pole is None else np.broadcast_to(pole, (o.n, 3)); kn, tg = two_bone(P[:, U], ankle, np.linalg.norm(u0), np.linalg.norm(f0), pl); hb = np.array([1., 0, 0])
    u, f = kn - P[:, U], tg - kn; fw = pl - unit(ankle - P[:, U]) * (pl * unit(ankle - P[:, U])).sum(1, keepdims=True); hinge = np.cross(unit(fw), unit(ankle - P[:, U])) ; RU = frame(u, hinge) @ frame(u0, np.cross([0, 0, 1.], unit(u0))).T; RL = frame(f, hinge) @ frame(f0, np.cross([0, 0, 1.], unit(f0))).T
    oF, oT = o.R[:, F].copy(), o.R[:, Te].copy(); o.R[:, U] = qlerp(o.R[:, U], RU, w); o.R[:, L] = qlerp(o.R[:, L], RL, w)
    if footR is not None: nF = qlerp(oF, np.broadcast_to(footR, oF.shape), w); o.R[:, F] = nF; o.R[:, Te] = nF @ np.swapaxes(oF, 1, 2) @ oT


def soles(o, P=None):
    """heel and ball contact points (world) for each foot"""
    P = o.pos() if P is None else P; out = {}; rg = o.rig
    for s in 'LR':
        F, T = BI['Foot' + s], BI['Toe' + s]; heel = rg.H[F] * [1, 0, 1] + [0, 0, -.045 * rg.k]; ball = rg.H[T] * [1, 0, 1]; tip = rg.T[T] * [1, 0, 1] + [0, 0, .01]
        out[s] = tuple(P[:, b] + np.einsum('tij,j->ti', o.R[:, b], q - rg.H[b]) for b, q in ((F, heel), (F, ball), (T, tip)))
    return out


def smooth(x, s, loop): return ndi.gaussian_filter1d(x, s, axis=0, mode='wrap' if loop else 'nearest')


# ------------------------------------------------------------------------------------------- loops
def dist(o, i, j):
    """pose distance between frames (rotations of the main bones + foot height)"""
    b = [BI[x] for x in ('Hips', 'Spine', 'Chest', 'UpLegL', 'UpLegR', 'LegL', 'LegR', 'ArmL', 'ArmR', 'ForeArmL', 'ForeArmR', 'Head', 'FootL', 'FootR')]; w = np.array([1, 1, 1, 2, 2, 1.5, 1.5, .8, .8, .5, .5, .5, .6, .6])
    d = 0
    for k in (-1, 0, 1):
        A, B = o.R[(i + k) % o.n][b], o.R[(j + k) % o.n][b]; d += (((A - B) ** 2).sum((1, 2)) * w).sum()
    return d


def close(o, wrapbones=None):
    """o has n+1 frames where the last should equal the first: spreads the mismatch over the clip and drops the last frame"""
    n = o.n - 1; t = np.arange(o.n) / n; w = t - .5
    for i in range(NB):
        e = Rot.from_matrix(o.R[-1, i] @ o.R[0, i].T).as_rotvec(); o.R[:, i] = Rot.from_rotvec(-e[None] * w[:, None]).as_matrix() @ o.R[:, i]
    e = o.hip[-1] - o.hip[0]; o.hip = o.hip - e * w[:, None]; return o.cut(0, n)


def straighten(o, v_yaw):
    """travel direction -> +Z, then remove constant forward motion; returns speed"""
    return spin(o, v_yaw)


def walk(rig, clip, cycles=1, search=None, rng=(24, 48), vmin=.6, yawfix=.7):
    """finds the best looping stretch, straightens it, removes root motion and locks the stance feet"""
    o = retarget(rig, clip); s0, s1 = search or (4, o.n - 6)
    # straight travel direction from the hips
    best = None
    for a in range(s0, s1):
        for L in range(rng[0] * cycles, rng[1] * cycles + 1):
            if a + L > s1: break
            d = dist(o, a, a + L)
            if np.linalg.norm((o.hip[a + L] - o.hip[a])[[0, 2]]) * FPS / L < vmin: continue
            hy = abs(o.hip[a, 1] - o.hip[a + L, 1]); d += hy * 8
            if best is None or d < best[0]: best = (d, a, L)
    if best is None: raise ValueError(clip + ' too short')
    d, a, L = best; c = o.cut(a, a + L + 1); e = c.hip[-1] - c.hip[0]; yaw = np.degrees(np.arctan2(e[0], e[2])); spin(c, yaw); c.hip -= c.hip[0] * [1, 0, 1]
    speed = c.hip[-1, 2] / (L / FPS); c.hip[:, 2] -= c.hip[-1, 2] * np.arange(L + 1) / L; c = close(c)
    # centre: mean heading straight ahead
    h = heading(c).mean() * yawfix; M = ry(-h); c.R = np.einsum('ij,tbjk->tbik', M, c.R); c.hip[:, 0] -= c.hip[:, 0].mean(); c.hip[:, 2] -= c.hip[:, 2].mean(); c.v = speed; c.loop = True
    info = dict(clip=clip, start=int(a), frames=int(L), error=float(d), speed=float(speed)); plant(c); c.info = info; return c


def plant(o, v=None, hold=1., rounds=2, tol=.03):
    """lock stance feet against the ground moving at -v, keep every sole above it"""
    v = o.v if v is None else v; rg = o.rig; dt = 1 / FPS; n = o.n; t = np.arange(n)
    # height: average lowest contact on the ground
    S = soles(o); low = np.minimum.reduce([p[:, 1] for s in 'LR' for p in S[s]]); base = np.percentile(low, 40) if v else np.median(low); o.hip[:, 1] -= base
    for it in range(rounds):
        S = soles(o); P = o.pos()
        for s in 'LR':
            h, b, tp = S[s]; F = BI['Foot' + s]; ank = P[:, F].copy()
            def cont(q):
                vel = (np.roll(q, -1, 0) - np.roll(q, 1, 0)) / (2 * dt) if o.loop else np.gradient(q, dt, axis=0)
                vel = vel + [0, 0, v]; sp = np.linalg.norm(vel, axis=1); return ndi.median_filter(((q[:, 1] < tol + .012 * (v > 0)) & (sp < .45 + .22 * v)).astype(float), 3, mode='wrap' if o.loop else 'nearest')
            ch, cb = cont(h), cont(b); on = np.maximum(ch, cb); w = smooth(on, 1.0 if v else 2.0, o.loop) if on.any() else on
            w = np.clip(w * 1.35, 0, 1); corr = np.zeros((n, 3))
            # one anchor per contact run
            for run in runs(on, o.loop):
                heel = ch[run].mean() > .5 if v == 0 else None; tt = np.arange(len(run)) * dt; track = np.zeros((len(run), 3)); wt = np.zeros(len(run))
                for q, c in ((h, ch), (b, cb)):
                    x = q[run] + np.stack([0 * tt, 0 * tt, v * tt], 1); m = c[run] > 0
                    if m.any(): a = np.median(x[m], 0); a[1] = 0; e = a - x; track += e * m[:, None]; wt += m
                corr[run] = track / np.maximum(wt, 1)[:, None]
            # spread corrections outside contact
            corr = fill(corr, on, o.loop); corr = smooth(corr, 1.2, o.loop)
            under = np.maximum(0, -np.minimum(np.minimum(h[:, 1], b[:, 1]), tp[:, 1]) - corr[:, 1] * 1.0); corr[:, 1] += smooth(under, .6, o.loop)
            leg(o, s, ank + corr * hold)
        # pull the hips down when a leg is overstretched
        P = o.pos()
    return o


def runs(on, loop):
    n = len(on); idx = np.nonzero(on > .5)[0]
    if len(idx) == 0: return []
    if len(idx) == n: return [np.arange(n)]
    st = [i for i in idx if on[i - 1 if i or loop else i] < .5 or (i == 0 and not loop)]; out = []
    for i in st:
        r = [i]
        while on[(r[-1] + 1) % n] > .5 and (loop or r[-1] + 1 < n) and len(r) < n: r.append((r[-1] + 1) % n)
        out.append(np.array(r))
    return out


def fill(c, on, loop):
    n = len(on); idx = np.nonzero(on > .5)[0]
    if len(idx) == 0: return c * 0
    x = np.arange(n)
    if loop: ix = np.r_[idx - n, idx, idx + n]; cc = np.concatenate([c[idx]] * 3)
    else: ix, cc = idx, c[idx]
    return np.stack([np.interp(x, ix, cc[:, i]) for i in range(3)], 1)


def idle(rig, clip, a, b, xf=22, still=1., yaw=True, plant_=True):
    """standing clip: feet pinned, ends cross-faded into the beginning"""
    o = retarget(rig, clip, max(a - xf, 0), b); n = o.n - xf; h = heading(o).mean(); spin(o, h); o.loop = False; c = o.hip.mean(0); o.hip -= c * [1, 0, 1]
    w = ss(np.arange(xf), 0, xf - 1); out = o.cut(xf, o.n); m = out.n
    # last xf frames blend towards the frames that precede the start
    for q in range(xf): out.R[m - xf + q] = qlerp(out.R[m - xf + q], o.R[q], np.full(NB, w[q])); out.hip[m - xf + q] = out.hip[m - xf + q] * (1 - w[q]) + o.hip[q] * w[q]
    out.loop = True; out.v = 0.
    if still < 1:                                                   # damp towards the mean pose
        for i in range(NB): mR = Rot.from_matrix(out.R[:, i]).mean().as_matrix(); out.R[:, i] = qlerp(np.broadcast_to(mR, out.R[:, i].shape).copy(), out.R[:, i], np.full(out.n, still))
        out.hip = out.hip.mean(0) + (out.hip - out.hip.mean(0)) * still
    if plant_: feet_still(out)
    out.info = dict(clip=clip, start=a, frames=m); return out


def feet_still(o, stance=None, toe_out=9.):
    """both feet flat and fixed"""
    rg = o.rig; P = o.pos(); S = soles(o, P); low = np.median(np.minimum(S['L'][0][:, 1], S['R'][0][:, 1])); o.hip[:, 1] -= low; P = o.pos(); th = {}
    for s in 'LR':
        F, T = BI['Foot' + s], BI['Toe' + s]; f = Rot.from_matrix(o.R[:, F]).mean().as_matrix() @ np.array([0, 0, 1.]); yaw = np.clip(np.degrees(np.arctan2(f[0], f[2])), -35, 35); x = np.median(P[:, F], 0)
        if stance is not None: x = np.array([(stance if s == 'L' else -stance), 0, x[2] * .4]); yaw = toe_out * (1 if s == 'L' else -1)
        x[1] = rg.H[F][1]; th[s] = (x, ry(yaw))
    gap = th['L'][0][0] - th['R'][0][0]
    if gap < .16 * rg.k: d = (.16 * rg.k - gap) / 2; th['L'][0][0] += d; th['R'][0][0] -= d
    # hips must allow nearly straight legs
    for s in 'LR':
        r = np.linalg.norm((o.pos()[:, BI['UpLeg' + s]] - th[s][0]), axis=1) - rg.leg * .9965; o.hip[:, 1] -= smooth(np.maximum(r, 0), 3, o.loop) * 1.05
    for s in 'LR':
        x, M = th[s]; leg(o, s, np.tile(x, (o.n, 1)), M); o.R[:, BI['Toe' + s]] = M
    return o


# ------------------------------------------------------------------------------------------- secondary motion
def panels(o, hem=None, r0=.0, drag=.35, wobble=1.):
    """coat / skirt panels: pushed out by thighs and calves, pulled back by gravity, with a little lag"""
    rg = o.rig; P = o.pos(); n = o.n; k = rg.k; I = o.R[:, 0]; Hinv = np.swapaxes(I, 1, 2)
    pts, rad = [], []
    for s in 'LR':
        a, b, c = P[:, BI['UpLeg' + s]], P[:, BI['Leg' + s]], P[:, BI['Foot' + s]]
        for t, r in ((.35, .078), (.6, .068), (.8, .060), (1., .056)): pts.append(a + (b - a) * t); rad.append(r * k)
        for t, r in ((.2, .056), (.4, .052)): pts.append(b + (c - b) * t); rad.append(r * k)
    pts = np.stack(pts, 1); rad = np.array(rad); Pb = []                    # bind positions of the same samples
    for s in 'LR':
        a, b, c = rg.H[BI['UpLeg' + s]], rg.H[BI['Leg' + s]], rg.H[BI['Foot' + s]]; Pb += [a + (b - a) * t for t in (.35, .6, .8, 1.)] + [b + (c - b) * t for t in (.2, .4)]
    Pb = np.array(Pb)
    for nme, ang in mh.SKIRT_ANG.items():
        i = BI[nme]; a = np.radians(ang); d = np.array([np.sin(a), 0, np.cos(a)]); side = np.array([np.cos(a), 0, -np.sin(a)]); piv = rg.H[i]
        q = np.einsum('tij,tmj->tmi', Hinv, pts - P[:, None, 0]) + rg.H[0] - piv; qb = Pb - piv
        lat = np.exp(-((q @ side) / (.11 * k)) ** 2); down = np.maximum(-q[..., 1], .10 * k); downb = np.maximum(-qb[:, 1], .10 * k)
        need = np.arctan2((q @ d) + rad, down); have = np.arctan2(np.maximum(qb @ d + rad, .0) + .012 * k, downb); e = (need - have) * lat; push = np.maximum(e.max(1), 0) * (1.26 if abs(d[2]) > .5 else 1.05)
        # gravity keeps the panel vertical while the pelvis tilts
        g = np.einsum('tij,j->ti', Hinv, np.array([0, -1., 0])); hang = np.arctan2(g @ d, -g[:, 1]) * .8
        tgt = np.maximum(push, hang); hipv = np.gradient(np.concatenate([P[-3:, 0], P[:, 0], P[:3, 0]]), axis=0)[3:-3] if o.loop else np.gradient(P[:, 0], axis=0); acc = np.gradient(hipv, axis=0) * FPS ** 2 / 9.8
        tgt = tgt - (np.einsum('tij,tj->ti', Hinv, acc) @ d) * .25 * wobble - np.radians(1.6) * o.v * d[2] * drag
        # damped follower (runs the loop three times to settle)
        x, vel, out = tgt[0], 0., []; reps = 4 if o.loop else 1; w0, z = 13., .55
        for t in range(n * reps):
            for _ in range(3): f = tgt[t % n]; vel += (w0 ** 2 * (f - x) - 2 * z * w0 * vel) / FPS / 3; x += vel / FPS / 3; x = max(x, push[t % n] * .92)
            out.append(x)
        th = smooth(np.array(out[-n:]), .8, o.loop); ax = np.cross([0, -1., 0], d); o.R[:, i] = I @ Rot.from_rotvec(th[:, None] * ax).as_matrix()
    return o


def skin(o):
    """(T, NB, 3, 4) matrices bind -> posed. o.prop[side] = (R (T,3,3), pos (T,3)) places prop bones; props are modelled around the bind wrist"""
    P = o.pos(); R = o.R.copy()
    for s, (Rp, pp) in o.prop.items(): i = BI['Prop' + s]; R[:, i] = Rp; P[:, i] = pp
    if hasattr(o, 'skirt'): i = BI['SkFL']; P = P.copy(); P[:, i:i + 6] += np.einsum('tij,sj->tsi', o.R[:, 0], o.skirt)
    t = P - np.einsum('tbij,bj->tbi', R, o.rig.H); return np.concatenate([R, t[..., None]], -1)
