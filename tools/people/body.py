"""Archetype skeletons, bind pose and dressed-body building blocks."""
import functools, numpy as np
import mh, geom
from mh import BI, NB, PARENT, BNAME

ARCH = {
    'woman': dict(macros=dict(gender=0., age=.5, weight=.46, height=.60, proportions=.7), height=1.66),
    'man': dict(macros=dict(gender=1., age=.5, weight=.5, height=.52, proportions=.65), height=1.77),
    'child': dict(macros=dict(gender=.5, age=.215, weight=.45, height=.5), height=1.28),
}


LIFT = dict(woman=.028, man=.026, child=.018)


def rotz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def rotx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c.real]])
def roty(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _dir(H, a, b): d = H[BI[b]] - H[BI[a]]; return d / np.linalg.norm(d)


def bind_pose(v):
    """MakeHuman A-pose -> relaxed bind pose: upper arms 27 deg off vertical, legs under the hips."""
    H, T = mh.joints(v)
    D = {}
    for s, k in (('L', 1), ('R', -1)):
        want = np.array([k * np.sin(np.radians(27)), -np.cos(np.radians(27)), .02]); D['Arm' + s] = mh._align(_dir(H, 'Arm' + s, 'ForeArm' + s), want / np.linalg.norm(want))
        want = np.array([k * np.sin(np.radians(20)), -np.cos(np.radians(20)), .30]); want /= np.linalg.norm(want)
        D['ForeArm' + s] = mh._align(D['Arm' + s] @ _dir(H, 'ForeArm' + s, 'Hand' + s), want)
        want = np.array([k * .035, -1, .03]); D['UpLeg' + s] = mh._align(_dir(H, 'UpLeg' + s, 'Leg' + s), want / np.linalg.norm(want))
        want = np.array([k * .02, -1, -.035]); D['Leg' + s] = mh._align(D['UpLeg' + s] @ _dir(H, 'Leg' + s, 'Foot' + s), want / np.linalg.norm(want))
    R = [np.eye(3)] * NB; P = H.copy()
    for i, n in enumerate(BNAME):
        p = PARENT[i]
        if p >= 0: P[i] = P[p] + R[p] @ (H[i] - H[p]); R[i] = R[p]
        if n in D:
            R[i] = (D[n] @ R[p]) if n[:-1] in ('Arm', 'UpLeg') else D[n] @ (D[BNAME[p]] @ R[PARENT[p]])
            R[i] = _orth(R[i])
        if n[:-1] == 'Foot': R[i] = roty(np.radians(4 if n[-1] == 'L' else -4))   # toes a little outwards
        if n[:-1] == 'Toe': R[i] = R[p]
    W = mh.weights(); out = np.zeros_like(v)
    for i in range(NB):
        if W[:, i].any(): out += W[:, i:i + 1] * ((v - H[i]) @ R[i].T + P[i])
    out[:, 1] -= out[slice(*mh.BODY), 1].min()
    return out


def _orth(m): u, _, w = np.linalg.svd(m); return u @ w


@functools.lru_cache(None)
def archetype(name):
    a = ARCH[name]
    v = bind_pose(mh.shape(a['macros']))
    k = a['height'] / v[slice(*mh.BODY), 1].max(); v *= k
    v[:, 1] += LIFT[name]                 # everybody stands on soles
    H, T = mh.joints(v)
    return dict(name=name, v=v, H=H, T=T, lift=LIFT[name])


def person(arch, macros=None, details=None, expression=None):
    """body of one individual, warped onto the archetype skeleton"""
    A = archetype(arch)
    m = dict(ARCH[arch]['macros']); m.update(macros or {})
    v = mh.shape(m, details, expression)
    v = bind_pose(v); v *= ARCH[arch]['height'] / v[slice(*mh.BODY), 1].max()
    H, _ = mh.joints(v)
    return mh.fit_to(v, H, A['H'])


SUIT_F = lambda: mh.base()[2]['helper-tights'][..., 0]
BODY_F = lambda: mh.base()[2]['body'][..., 0]


def suit(v):
    """closed-looking under-suit (tights helper): v, quads, weights"""
    f = SUIT_F(); f, vv, W, u = geom.compact(f, v, mh.weights())
    return vv, f, W


def body_sdf(v, h=.008):
    """distance field of suit + head + hands; the collision body for all garments"""
    fb = BODY_F()
    hi = v[fb].mean(1)
    W = mh.weights()
    keep = (W[fb].mean(1)[:, [BI['Head'], BI['Neck']]].sum(1) > .3)
    vs, fs, _ = suit(v)
    return geom.SDF(vs, fs, h)
