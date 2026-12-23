"""The clip library. make(rig, who) -> {name: Anim}. Distances are in units of rig.k (woman 1.035, man 1.10, child .78)."""
import numpy as np
from mocap import *
from mh import BI

SEAT = .45                    # metres, top of a bench


def osc(n, cycles, ph=0., a=1.): return a * np.sin(2 * np.pi * (cycles * np.arange(n) / n + ph))


def kf(n, keys, loop=True):
    """eased keyframes [(seconds, value)] -> per frame values; wraps"""
    T = n / FPS; k = sorted(keys); t = np.array([q[0] for q in k], float); v = np.array([q[1] for q in k], float)
    if loop: t = np.r_[t[-1] - T, t, t[0] + T]; v = np.concatenate([v[-1:], v, v[:1]])
    x = np.arange(n) / FPS; i = np.clip(np.searchsorted(t, x, 'right') - 1, 0, len(t) - 2); u = (x - t[i]) / np.maximum(t[i + 1] - t[i], 1e-6); u = np.clip(u, 0, 1); u = u * u * (3 - 2 * u)
    return v[i] + (v[i + 1] - v[i]) * (u if v.ndim == 1 else u[:, None])


def resample(o, m):
    t = np.arange(m) / m * o.n; i = t.astype(int); f = t - i; j = (i + 1) % o.n; c = Anim(o.rig, m); c.R = qlerp(o.R[i], o.R[j], np.tile(f[:, None], (1, NB))); c.hip = o.hip[i] * (1 - f[:, None]) + o.hip[j] * f[:, None]; c.v = o.v * o.n / m; c.info = getattr(o, 'info', {}); return c


def bend(o, b, pitch=0., yaw=0., roll=0.):
    n = o.n; f = lambda a: np.broadcast_to(np.asarray(a, float), (n,)); o.turn(b, ry(f(yaw)) @ rx(f(pitch)) @ rz(f(roll)))


def look(o, pitch=0., yaw=0., roll=0., body=1.):
    """shared between chest, neck and head"""
    for b, w, wp in (('Spine', .10, .03), ('Chest', .15, .10), ('Neck', .35, .39), ('Head', .40, .48)): bend(o, b, np.asarray(pitch) * wp, np.asarray(yaw) * w, np.asarray(roll) * w)


class Chest:
    """bind-space points that ride on the chest; stab: 0 = follows fully, 1 = follows only slowly"""
    def __init__(s, o, stab=3.): s.o = o; i = BI['Chest']; P = o.pos(); s.p = smooth(P[:, i], stab, True); q = Rot.from_matrix(o.R[:, i]).as_quat(); q *= np.where((q @ q[0]) < 0, -1, 1)[:, None]; s.R = Rot.from_quat(smooth(q, stab, True)).as_matrix(); s.H = o.rig.H[i]; s.k = o.rig.k
    def __call__(s, x): x = np.broadcast_to(np.asarray(x, float), (s.o.n, 3)) * s.k; return s.p + np.einsum('tij,tj->ti', s.R, x - s.H)
    def d(s, x): return np.einsum('tij,tj->ti', s.R, np.broadcast_to(unit(np.asarray(x, float)), (s.o.n, 3)))


def grip(o, side, fwd=.085, palm=.026):
    f, p = o.rig.hand[side]; return o.pos()[:, BI['Hand' + side]] + np.einsum('tij,j->ti', o.R[:, BI['Hand' + side]], (f * fwd + p * palm) * o.rig.k)


def hand_frame(o, side):
    """prop axes: Y against the fingers, Z towards the thumb (identity for an arm hanging straight down)"""
    f, p = o.rig.hand[side]; th = np.cross(f, p) * (-1 if side == 'L' else 1); y = -f; z = th; B = np.stack([np.cross(y, z), y, z], 1); return o.R[:, BI['Hand' + side]] @ B


def hang(o, side, swing=1.):
    """things dangling from the hand: vertical, facing where the body faces, lagging behind like a pendulum"""
    g = grip(o, side); n = o.n; dt = 1 / FPS; acc = (np.roll(g, -1, 0) - 2 * g + np.roll(g, 1, 0)) / dt ** 2; acc = smooth(acc, 1.2, True); w0 = 5.0; z = .25; x = np.zeros(2); v = np.zeros(2); out = []
    for t in range(n * 6 if n < 90 else n * 2):
        a = acc[t % n]; f = np.array([a[2], -a[0]]) / 9.8 * 1.2
        for _ in range(3): v = v + (w0 ** 2 * (f * swing - x) - 2 * z * w0 * v) * dt / 3; x = x + v * dt / 3
        out.append(x)
    x = np.clip(np.array(out[-n:]), -.45, .45); yaw = smooth(heading(o), 2, True) * .8; return ry(yaw) @ Rot.from_rotvec(np.stack([x[:, 0], 0 * x[:, 0], x[:, 1]], 1)).as_matrix(), g


def finish(o, **kw):
    """coat panels, then default props"""
    panels(o, **kw)
    for s in 'LR':
        if s not in o.prop: o.prop[s] = hang(o, s)
    return o


def seated(o):
    """the coat lies along the thighs instead of hanging"""
    H = o.R[:, 0]; X = lambda s: o.R[:, BI['UpLeg' + s]]; P = o.pos(); h = o.rig.H; o.skirt = np.zeros((6, 3))
    for s, q in (('L', 1), ('R', -1)):
        for b, up, t in (('SkF', 5., 1.), ('SkS', 0., .97), ('SkB', -7., .98)): 
            i, j = BI[b + s], BI['UpLeg' + s]; o.R[:, i] = qlerp(H, X(s), np.full(o.n, t)) @ rx(-up)
            # hinged where the thigh is, not at the waistband: one constant shift per panel, in the frame of the hips
            at = P[:, j] + np.einsum('tij,j->ti', X(s), h[i] - h[j]) + [0, .010 if b == 'SkF' else 0, 0]; o.skirt[i - BI['SkFL']] = (np.einsum('tji,tj->ti', H, at - P[:, 0]) - (h[i] - h[0])).mean(0)
    return o


def calm(o, ref, w):
    """tones a gesture down towards a quieter clip (arms only)"""
    for s in 'LR':
        rel = lambda a, b, p: np.swapaxes(a.R[:, BI[p]], 1, 2) @ a.R[:, BI[b]]; j = np.arange(o.n) % ref.n; new = {}
        for b, p in (('Shoulder', 'Chest'), ('Arm', 'Shoulder'), ('ForeArm', 'Arm'), ('Hand', 'ForeArm'), ('Fing', 'Hand'), ('FingB', 'Fing'), ('Thumb', 'Hand')): new[b] = qlerp(rel(o, b + s, p if p == 'Chest' else p + s), rel(ref, b + s, p if p == 'Chest' else p + s)[j], np.full(o.n, w if b in ('Shoulder', 'Arm', 'ForeArm') else 0.))
        for b, p in (('Shoulder', 'Chest'), ('Arm', 'Shoulder'), ('ForeArm', 'Arm'), ('Hand', 'ForeArm'), ('Fing', 'Hand'), ('FingB', 'Fing'), ('Thumb', 'Hand')): o.R[:, BI[b + s]] = o.R[:, BI[p if p == 'Chest' else p + s]] @ new[b]
    return o


def arms_down(o, w, spread=.05, swing=.25, sides='LR'):
    P = o.pos()
    for s in sides:
        q = 1 if s == 'L' else -1; sh = P[:, BI['Arm' + s]]; k = o.rig.k; ln = np.linalg.norm(o.rig.off[BI['ForeArm' + s]]) + np.linalg.norm(o.rig.off[BI['Hand' + s]]); wr = P[:, BI['Hand' + s]]
        z = (wr[:, 2] - sh[:, 2]); z = (z - z.mean()) * swing; t = sh + np.stack([np.full(o.n, q * (spread + .045) * k), np.full(o.n, -ln * .955), z + .02 * k], 1); arm(o, s, t, [q * .35, 0, -1.], [0, -1, .08], [-q, 0, -.12], w)


# ------------------------------------------------------------------------------------------- clips
def make(rig, who, only=None):
    k = rig.k; C = {}; want = lambda n: only is None or n in only
    kid = who == 'child'
    base = lambda still=.6, n=0: idle(rig, '111_28', 225, 225 + 180, still=still) if n == 0 else idle(rig, '111_28', 200, 200 + n, still=still)

    if want('idle_a'): o = idle(rig, '111_28', 215, 455); look(o, -2 + osc(240, 1, .2, 2.5), kf(240, [(0, 0), (1.5, 14), (3.2, 12), (4.6, -16), (6.4, -10)])); C['idle_a'] = finish(o)
    if want('idle_b'): o = idle(rig, '113_21', 75, 315, still=.9); C['idle_b'] = finish(o)
    if want('look_up'):
        n = 240; o = idle(rig, '111_28', 215, 455, still=.7); look(o, kf(n, [(0, -22), (2, -30), (4, -27), (6, -32)]), kf(n, [(0, -10), (1.8, 22), (3.4, -14), (5.2, -18), (7, 4)]), kf(n, [(0, 0), (3, 4), (6, -3)])); bend(o, 'Spine', 5)
        w = kf(n, [(2.6, 0), (3.5, 1), (5.1, 1), (6.1, 0)]); sh = o.pos()[:, BI['ArmR']]; L = np.linalg.norm(rig.off[BI['ForeArmR']]) + np.linalg.norm(rig.off[BI['HandR']]); d = unit(np.array([-.28, .62, .74])); sweep = kf(n, [(3.4, 0), (5., .16)]); d = unit(d + np.stack([sweep, 0 * sweep, 0 * sweep], 1)); arm(o, 'R', sh + d * L * .97, [-.5, -.9, -.2], d + [0, .1, 0], [.25, -.8, .4], w); fingers(o, 'R', 22 - 14 * w); C['look_up'] = finish(o)
    if want('walk_f'): o = resample(walk(rig, '69_01'), 31 if not kid else 25); look(o, 4); C['walk_f'] = finish(o)
    if want('walk_m'): o = walk(rig, '35_01'); C['walk_m'] = finish(o)
    if want('walk_bags'): o = resample(walk(rig, '69_01'), 32); arms_down(o, 1., .055, .30); fingers(o, 'L', 48); fingers(o, 'R', 48); C['walk_bags'] = finish(o)
    for nme, side in (('walk_couple', 'R'), ('walk_couple_b', 'L')):
        if not want(nme): continue
        o = walk(rig, '69_01'); o = resample(o, 34); v = .92 if not kid else .92
        if kid: o = resample(walk(rig, '69_01'), 26)
        o.v = v; plant(o); q = 1 if side == 'L' else -1; hz = osc(o.n, 1, .02, .055)
        if nme == 'walk_couple_b' : pass
        t = np.stack([np.full(o.n, q * .300), np.full(o.n, .935 if not kid else .84), hz + .05], 1) + o.hip * [0, 0, 0]
        arm(o, side, t, [q * .5, -.1, -1.], [q * .12, -.97, .20], [-q * .25, 0, -1.] if side == 'L' else [-q * .25, 0, -1.], 1.); fingers(o, side, 42); look(o, 0, kf(o.n, [(0, q * 12)])); C[nme] = finish(o)
    if want('run'): o = walk(rig, '16_35', rng=(16, 30), vmin=1.5); fingers(o, 'L', 48); fingers(o, 'R', 48); C['run'] = finish(o)
    if want('talk_a'): C['talk_a'] = finish(idle(rig, '18_08', 105, 345))
    if want('talk_b'): C['talk_b'] = finish(calm(idle(rig, '19_08', 75, 315, still=.95), idle(rig, '113_21', 75, 315, still=.9), .52))
    if want('photo'):
        n = 180; o = base(.5); pan = kf(n, [(0, -8), (1.6, -6), (3.2, 12), (4.8, 6)]); pit = kf(n, [(0, -6), (2, -12), (4, -9)])
        for b, w in (('Spine', .3), ('Chest', .5), ('Neck', .2)): bend(o, b, pit * w, pan * w)
        look(o, 5); c = Chest(o, 4.); z = kf(n, [(0, .40), (2.4, .43), (4.4, .385)]); y = 1.435; x = .118
        cen = c(np.stack([0 * z, 0 * z + y + .062, z + .035], 1))
        for s, q in (('L', 1), ('R', -1)): arm(o, s, c(np.stack([0 * z + q * x, 0 * z + y - .035, z - .03], 1)), c.d([q * .75, -1, -.1]), c.d([-q * .18, .86, .40]), c.d([-q * .80, -.10, .55]), 1.); fingers(o, s, 26)
        o.prop['R'] = (c.R @ rx(-6.), cen); C['photo'] = finish(o)
    if want('pose'):
        n = 150; o = base(.45, 150); o.hip[:, 0] -= .030 * k; feet_still(o); P = o.pos(); bend(o, 'Hips', 0, 0, -4); leg(o, 'L', P[:, BI['FootL']] + [0.02 * k, 0, .10 * k], ry(22.), pole=np.array([.32, 0, 1.])); leg(o, 'R', P[:, BI['FootR']], ry(-10.)); bend(o, 'Spine', 0, 0, 3); bend(o, 'Chest', -2, 4 + osc(n, 1, 0, 2), 3); look(o, -2, -6 + osc(n, 1, .3, 5), kf(n, [(0, -7), (2.5, -10)])); c = Chest(o, 2.)
        arm(o, 'L', c([.205, 1.005, .035]), c.d([1., .05, -.55]), c.d([-.55, -.45, .55]), c.d([-.75, .1, -.55]), 1.); fingers(o, 'L', 18); arm(o, 'R', c(np.stack([np.full(n, -.055), 1.235 + osc(n, 1, 0, .006), np.full(n, .215)], 1)), c.d([-.8, -.9, .1]), c.d([.62, .72, .02]), c.d([.10, .0, -1.]), 1.); fingers(o, 'R', 24); C['pose'] = finish(o)
    if want('sing'):
        n = 180; o = base(.5); sw = osc(n, 1, 0, 1.); o.hip[:, 0] += sw * .014 * k; feet_still(o); bend(o, 'Spine', 0, 0, sw * 1.6); bend(o, 'Chest', osc(n, 3, 0, 1.3) - 2, sw * 2, sw * 1.2); look(o, kf(n, [(0, 13), (1.2, 12), (1.8, -7), (3.0, -5), (3.6, 12), (4.8, 9), (5.3, -3)]), kf(n, [(0, 0), (2, 9), (4, -8)])); c = Chest(o, 5.)
        for s, q in (('L', 1), ('R', -1)): arm(o, s, c([q * .125, 1.115, .265]), c.d([q * .9, -1., -.15]), c.d([-q * .28, .28, .9]), c.d([-q * .35, .86, -.25]), 1.); fingers(o, s, 26)
        o.prop['L'] = (c.R @ rx(-38.), c([0, 1.165, .345])); C['sing'] = finish(o)
    if want('violin'):
        n = 192; o = idle(rig, '111_28', 215, 215 + n, still=.5); sw = osc(n, 2, 0, 1.); o.hip[:, 0] += sw * .010 * k; feet_still(o); bend(o, 'Spine', osc(n, 4, .1, 1.), sw * 2.5, sw * 1.5); bend(o, 'Chest', osc(n, 2, .3, 2.), sw * 2, sw * 1.2); c = Chest(o, 1.)
        for b, w in (('Neck', .4), ('Head', .6)): bend(o, b, (15 + osc(n, 4, .1, 2)) * w, 34 * w, 15 * w)
        o_ = c([.062, 1.372, .100]); d = unit(np.array([.66, .02, .75])); up = unit(np.array([-.42, .88, .18])); up = unit(up - d * (up @ d)); D, U = c.d(d), c.d(up); X = np.cross(U, D); Rv = np.stack([X, U, D], -1)         # violin: Z to the scroll, Y out of the top plate
        vib = osc(n, 38, 0, .0025); hs = kf(n, [(0, .395), (1.5, .395), (1.9, .36), (3.4, .36), (3.8, .41), (5.6, .41)])
        arm(o, 'L', o_ + D * (hs + vib)[:, None] * 1. - U * .052 + X * .040 * 1. , c.d([.2, -1., .0]), unit(-X * .50 + U * .80 - D * .28), unit(-X * .85 - U * .35 - D * .10), 1.); fingers(o, 'L', 48 + 6 * osc(n, 7, 0))
        st = kf(n, [(0, .10), (.8, .56), (1.2, .30), (1.6, .56), (2.4, .10), (3.2, .54), (3.6, .28), (4.0, .52), (4.4, .30), (5.2, .58)]); roll = np.radians(kf(n, [(0, 6), (1.6, -10), (3.2, 12), (4.8, -4)])); B = unit(-X * np.cos(roll)[:, None] * -1. * -1. + U * np.sin(roll)[:, None]); B = unit(B)
        con = o_ + D * .195 + U * .042; frog = con + B * st[:, None]; arm(o, 'R', frog + U * .045 - D * .055 + B * .03, unit(B * .6 - [0, .9, 0]), unit(D * .55 - U * .55 - B * .55), unit(-U * .75 - D * .45), 1.); fingers(o, 'R', 30)
        Z = -B; Yb = unit(U - Z * (U * Z).sum(1, keepdims=True)); o.prop['L'] = (Rv, o_); o.prop['R'] = (np.stack([np.cross(Yb, Z), Yb, Z], -1), frog); C['violin'] = finish(o)
    if want('sax'):
        n = 180; o = base(.6); sw = osc(n, 2, 0, 1.); o.hip[:, 0] += sw * .014 * k; o.hip[:, 1] -= .012 * k * (1 + osc(n, 4)); feet_still(o); bend(o, 'Spine', 3 + osc(n, 2, .2, 3.), sw * 3, sw * 2); bend(o, 'Chest', -4 + osc(n, 2, .3, 3.), sw * 3, sw); look(o, 7 + osc(n, 2, .4, 4)); c = Chest(o, 1.); P = o.pos(); hd = BI['Head']; mouth = P[:, hd] + np.einsum('tij,j->ti', o.R[:, hd], (np.array([0, 1.466, .138]) * k - rig.H[hd]))
        low = c([-.085, .965, .200]); Y = unit(mouth - [0, .05, -.06] - low); Zs = c.d([-.12, 0, 1.]); Zs = unit(Zs - Y * (Zs * Y).sum(1, keepdims=True)); Rs = np.stack([np.cross(Y, Zs), Y, Zs], -1); o.prop['R'] = (Rs, mouth); at = lambda x: mouth + np.einsum('tij,tj->ti', Rs, np.broadcast_to(x, (n, 3)))
        arm(o, 'L', at([.075, -.215, .035]), c.d([.8, -1, -.1]), unit(Rs @ np.array([-.80, .10, .50])), unit(Rs @ np.array([-.45, 0, -.85])), 1.); fingers(o, 'L', 36 + 8 * osc(n, 9)); arm(o, 'R', at([-.075, -.455, .015]), c.d([-.8, -1, -.35]), unit(Rs @ np.array([.70, -.10, .60])), unit(Rs @ np.array([.60, 0, -.80])), 1.); fingers(o, 'R', 36 + 8 * osc(n, 11, .3)); C['sax'] = finish(o)
    if want('sit'):
        n = 180; o = base(.55); sit(o, SEAT + .085 * k, .385, .0); look(o, 2, kf(n, [(0, 0), (1.5, 16), (3.4, -14), (5, -4)])); bend(o, 'Spine', -3); P = o.pos(); c = Chest(o, 6.)
        for s, q in (('L', 1), ('R', -1)): kn, hp = P[:, BI['Leg' + s]], P[:, BI['UpLeg' + s]]; arm(o, s, hp * .30 + kn * .70 + np.array([-q * .035, .092, -.055]) * k, [q * .9, -.15, -.7], [-q * .32, -.12, .93], [0, -1., -.1], 1.); fingers(o, s, 20)
        C['sit'] = seated(finish(o, wobble=0.))
    if want('drive'):
        n = 120; o = base(.35, 120); sit(o, SEAT + .085 * k, .52, .12, spread=.10); bend(o, 'Spine', -7); look(o, 6, kf(n, [(0, 0), (1.2, 10), (2.4, -9), (3.3, 0)])); wh = kf(n, [(0, 0), (1., 7), (2., -6), (3., 3)]); base_y = o.hip[:, 1].mean() / k; c0 = np.array([0, base_y + .245, .435]) * k; Rw = rx(-62.) @ rz(wh)      # wheel plane
        for s, q in (('L', 1), ('R', -1)): a = np.radians(20.); g = c0 + np.einsum('tij,j->ti', Rw, np.array([q * np.cos(a), np.sin(a), 0]) * .185); fd = np.einsum('tij,j->ti', Rw, unit(np.array([-q * .45, .75, -.5]))); arm(o, s, g + np.array([q * .015, -.045, -.075]) * k, [q * .55, -1., 0], [-q * .30, .50, .80], [-q * .55, -.35, .55], 1.); fingers(o, s, 52)
        C['drive'] = seated(finish(o, wobble=0.))
    if want('wave'):
        n = 90; o = base(.6, 90); look(o, -4, -6, 4); wv = osc(n, 3, 0, 1.); c = Chest(o, 2.); up = 1.0; sh = np.array([-.235, 1.475, .155]); t = c(np.stack([sh[0] - .055 * wv, sh[1] - .012 * np.abs(wv), np.full(n, sh[2])], 1)); arm(o, 'R', t, c.d([-.75, -1., -.1]), c.d(np.stack([-.12 - .42 * wv, np.full(n, .95), np.full(n, .10)], 1)), c.d([.08, .05, 1.]), up); fingers(o, 'R', 8); C['wave'] = finish(o)
    if want('drink'):
        n = 180; o = base(.6); w = kf(n, [(0, 0), (1.6, 0), (2.5, 1), (3.6, 1), (4.5, 0)]); look(o, -7 * w + 3 * (1 - w), kf(n, [(0, 8), (1.4, 12), (2.4, 0), (3.8, 0), (5, 10)])); c = Chest(o, 2.); P = o.pos(); hd = BI['Head']; m = P[:, hd] + np.einsum('tij,j->ti', o.R[:, hd], np.array([0, 1.458, .142]) * k - rig.H[hd])
        lowc = c([-.075, 1.175, .285]); tilt = 34 * ss(w, .7, 1.) * kf(n, [(2.4, .4), (3., 1), (3.6, .5)]); Rc = c.R @ rx(-tilt); hgt = .118; cup = lowc * (1 - w[:, None]) + (m - np.einsum('tij,j->ti', Rc, np.array([0, hgt, -.034])) + np.einsum('tij,j->ti', c.R, np.array([0, -.004, .006]))) * w[:, None]     # cup origin: centre of its base
        arm(o, 'R', cup + np.einsum('tij,j->ti', Rc, np.array([-.052, .040, -.075 ]) * [k, 1, k]), c.d([-.8, -1, -.05]), np.einsum('tij,j->ti', Rc, unit(np.array([.42, .16, .90]))), np.einsum('tij,j->ti', Rc, unit(np.array([.90, .05, -.42]))), 1.); fingers(o, 'R', 34); o.prop['R'] = (Rc, cup); C['drink'] = finish(o)
    if want('phone'):
        # reading a message: phone upright in the right hand, chin down, the other arm at rest
        n = 180; o = base(.6); look(o, kf(n, [(0, 25), (2.2, 27), (3.0, 12), (4.0, 13), (4.7, 26)]), kf(n, [(0, -5), (2.2, -4), (3.0, 14), (4.0, 10), (4.7, -5)])); bend(o, 'Chest', 4); c = Chest(o, 4.)
        cen = c(np.stack([np.full(n, -.065), 1.215 + kf(n, [(0, 0), (2.4, .004), (3.2, -.03), (4.0, -.03), (4.8, 0)]), np.full(n, .285)], 1)); Rp = c.R @ ry(-10.) @ rx(42.); u, s_, l_ = Rp[:, :, 1], -Rp[:, :, 2], Rp[:, :, 0]; fd = unit(u * .62 + l_ * .72); arm(o, 'R', cen - fd * .078 * k - s_ * .034 * k, c.d([-.75, -1., -.1]), fd, s_, 1.); fingers(o, 'R', 30)
        o.prop['R'] = (Rp @ rz(90.), cen); C['phone'] = finish(o)
    if want('sell'):
        # behind a stall: hands together, a sweep over the goods to one side, then the other, then an offer
        n = 240; o = base(.6, 240); look(o, 6, kf(n, [(0, 0), (1.1, -4), (2., -18), (3.0, -6), (4., 16), (5.0, 8), (5.8, 0)])); bend(o, 'Spine', kf(n, [(0, 2), (2, 4), (4, 4), (5.6, 8), (7, 2)])); c = Chest(o, 2.)
        for s, q, wk, ok in (('R', -1, [(0, 0), (1., 0), (1.7, 1), (2.6, 1), (3.3, 0)], 1.), ('L', 1, [(0, 0), (3.0, 0), (3.7, 1), (4.5, 1), (5.2, 0)], .75)):
            g = kf(n, wk)[:, None]; of = (kf(n, [(0, 0), (4.9, 0), (5.6, 1), (6.4, 1), (7.3, 0)]) * ok)[:, None]; of = of * (1 - g); r = 1 - g - of; mix_ = lambda a, b, d: a * r + b * g + d * of; V = lambda *x: np.array(x, float)[None]
            t = mix_(V(q * .062, 1.075, .235), V(q * .330, 1.120, .360), V(q * .150, 1.150, .430)); t[:, 1] += osc(n, 5, 0, .004); f = mix_(V(-q * .85, -.25, .45), V(q * .45, .05, .90), V(-q * .05, .12, 1.)); p = mix_(V(-q * .10, -.55, -.80), V(-q * .20, .95, 0.), V(-q * .30, .93, -.1))
            if s == 'L': t[:, 2] += .030 * r[:, 0]
            arm(o, s, c(t), c.d([q * .8, -1, -.35]), np.einsum('tij,tj->ti', c.R, unit(f)), np.einsum('tij,tj->ti', c.R, unit(p)), 1.); fingers(o, s, 26 - 14 * (g + of)[:, 0])
        C['sell'] = finish(o)
    if want('clap'):
        n = 90; o = base(.6, 90); bend(o, 'Chest', -2 + osc(n, 7, .2, .7), osc(n, 1, 0, 2)); look(o, -5, osc(n, 1, .2, 5)); c = Chest(o, 2.); ph = 2 * np.pi * 7 * np.arange(n) / n; op = (.5 - .5 * np.cos(ph)) ** .8
        for s, q, a in (('L', 1, .045), ('R', -1, .085)): t = np.stack([q * (.030 + a * op), 1.205 + (.012 if s == 'R' else 0) + .018 * op, np.full(n, .275)], 1); arm(o, s, c(t), c.d([q * .85, -1, -.2]), c.d([-q * (.30 if s == 'R' else .18), .62, .72]), c.d([-q, .05 * q, .05]), 1.); fingers(o, s, 10)
        C['clap'] = finish(o)
    for nme, o in C.items(): o.name = nme
    return C


def sit(o, y, zf, foot_y, spread=.095, knees=.0):
    rig, k = o.rig, o.rig.k; o.hip = np.stack([o.hip[:, 0] * .4, np.full(o.n, y), 0 * o.hip[:, 2] - .0], 1); bend(o, 'Hips', -8)
    for b in ('Spine',): bend(o, b, 8)
    ll = np.linalg.norm(rig.off[BI['FootL']]); ank = rig.H[BI['FootL']][1]; yk = y
    for s, q in (('L', 1), ('R', -1)):
        ay = max(ank + foot_y * 0, y - .02 * k - ll * .985) + foot_y * k; t = np.tile([q * spread * k, ay, zf * k + (.03 * k if s == 'R' else 0)], (o.n, 1)); leg(o, s, t, ry(q * 7.) @ rx(-14. if foot_y else 0.), pole=np.array([q * .10, 1., .35]))


WALKS = ('walk_f', 'walk_m', 'walk_bags', 'walk_couple', 'walk_couple_b', 'run')
KID = ('idle_a', 'idle_b', 'look_up', 'walk_f', 'walk_couple', 'walk_couple_b', 'run', 'talk_a', 'talk_b', 'photo', 'pose', 'sing', 'sit', 'wave', 'drink', 'clap')
