"""quick clay strips of a clip, to judge motion: strip(anim, arch_name, path, frames, yaw)"""
import numpy as np, trimesh
from PIL import Image
import geom, body, mh, mocap as M

_c = {}


def clay(name):
    if name not in _c:
        A = body.archetype(name); v = A['v']; W = mh.weights(); f = np.concatenate([geom.tris(body.SUIT_F()), geom.tris(body.BODY_F())]); 
        # bare body only above the neck and past the wrists
        nb = len(geom.tris(body.SUIT_F())); w = W[f].mean(1); keep = np.ones(len(f), bool); hd = w[:, [mh.BI['Head'], mh.BI['Neck']]].sum(1) + w[:, [mh.BI[x + s] for s in 'LR' for x in ('Hand', 'Fing', 'FingB', 'Thumb')]].sum(1); keep[nb:] = hd[nb:] > .5
        f = f[keep]; u, i = np.unique(f, return_inverse=True); _c[name] = (v[u], i.reshape(f.shape), W[u], A)
    return _c[name]


def strip(o, name, path, frames=None, yaw=90, size=(150, 300), gap=.0, extra=None, travel=False, h=None):
    v, f, W, A = clay(name); S = M.skin(o); frames = np.linspace(0, o.n, 10, endpoint=False).astype(int) if frames is None else frames; out = []; h = h or A['H'][mh.BI['Head']][1] * 1.2; w_ = h * size[0] / size[1]
    if np.isscalar(yaw): yaw = [yaw]
    for yw in yaw:
        row = []
        for t in frames:
            m = np.einsum('vb,bij->vij', W, S[t]); p = np.einsum('vij,vj->vi', m[..., :3], v) + m[..., 3]; p = p @ body.roty(np.radians(yw)).T; ff = f
            if extra is not None:
                for ev, ef in extra(t): ff = np.concatenate([ff, ef + len(p)]); p = np.concatenate([p, ev @ body.roty(np.radians(yw)).T])
            mesh = trimesh.Trimesh(p, ff, process=False); W_, H_ = size[0] * 2, size[1] * 2; x, y = np.meshgrid((np.arange(W_) + .5) / W_ - .5, 1 - (np.arange(H_) + .5) / H_); o_ = np.stack([x.ravel() * w_, y.ravel() * h * 1.04 - .04 * h, np.full(x.size, 3.)], 1); d = np.tile([0, 0, -1.], (len(o_), 1))
            ti, r, _ = geom._first(mesh, o_, d); im = np.full((W_ * H_), .18); nn = mesh.face_normals[ti]; im[r] = .15 + .75 * np.clip(nn @ M.unit(np.array([.5, .6, .7])), 0, 1); im = im.reshape(H_, W_); im[int(H_ * (1 - .04 / 1.04)):][:1] = .9; row.append(im.reshape(size[1], 2, size[0], 2).mean((1, 3)))
        out.append(np.concatenate(row, 1))
    Image.fromarray((np.concatenate(out, 0) * 255).astype(np.uint8)).save(path)
