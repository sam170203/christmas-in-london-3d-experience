"""Fast preview: embree primary + shadow rays, same tangent frame and texture lookups as the runtime shader."""
import numpy as np, trimesh
from PIL import Image
import geom, bake, body
from assemble import atlas, srgb, ROUGH
import detail
DET = detail.tiles()

LIGHTS = [((-1.8, 1.6, 2.4), (1, .70, .42), 3.4, .35), ((2.2, .9, 1.4), (1, .80, .58), 1.2, .5), ((.9, 1.9, -2.0), (1, .66, .38), 2.6, .3)]
AMB = np.array([.10, .115, .15]) * 1.5


MIPS = [DET]
for _ in range(6): q_ = MIPS[-1]; MIPS.append((q_[:, ::2, ::2] + q_[:, 1::2, ::2] + q_[:, ::2, 1::2] + q_[:, 1::2, 1::2]) / 4)


def scene(char, views, lod=None, spacing=.95, pose=None):
    V, F, N, U, M, D, off = [], [], [], [], [], [], 0
    for i, (yaw, l) in enumerate(views):
        R = body.roty(np.radians(yaw)); o = np.array([(i - (len(views) - 1) / 2) * spacing, 0, 0])
        for d in char:
            P = d['part']; f, n = d['lods'][l]
            if not len(f): continue
            u, inv = np.unique(f, return_inverse=True); v = P.v[u]; nn = n[u]
            if pose is not None: v, nn = pose(P, u, v, nn, i)
            V.append(v @ R.T + o); N.append(nn @ R.T); U.append(d['auv'][u]); D.append(P.uv[u] / detail.TILE[P.layer]); F.append(inv.reshape(f.shape) + off); off += len(u)
            tint = np.ones(3) if getattr(P, 'tint', None) is None else P.tint
            M.append(np.tile([P.slot, P.layer, P.alpha, P.two, P.fuzz, *tint, (P.alpha and P.share is not None) or P.name.startswith('scarf')], (len(f), 1)))
    return map(np.concatenate, (V, F, N, U, M, D))


def shoot(char, tints, path, views=((0, 0),), eye=(0, 1.05, 4.6), target=(0, .86, 0), fov=24, size=(420, 720), aa=2, spacing=.95, exposure=1., tex=None, pose=None, ground=True, bg=(.055, .065, .09), wide=None):
    A, N, _ = tex if tex is not None else atlas([char], 1024)
    v, f, n, uv, m, duv = scene(char, views, spacing=spacing, pose=pose)
    mesh = trimesh.Trimesh(v, f, process=False); w, h = size[0] * aa, size[1] * aa
    e, t = np.array(eye, float), np.array(target, float); z = (t - e) / np.linalg.norm(t - e); x = np.cross(z, [0, 1, 0]); x /= np.linalg.norm(x); y = np.cross(x, z)
    k = np.tan(np.radians(fov / 2)); jj, ii = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2)
    d = z + x * (jj * k * w / h)[..., None] + y * (ii * k)[..., None]; d = d.reshape(-1, 3); d /= np.linalg.norm(d, axis=1, keepdims=True); o = np.broadcast_to(e, d.shape).copy()
    img = np.tile(np.array(bg), (len(d), 1)); act = np.arange(len(d)); H, W = A.shape[:2]
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    if ground:
        tg = -o[:, 1] / np.where(d[:, 1] < -1e-6, d[:, 1], -1e-9); g = (d[:, 1] < -1e-6) & (tg < 12); gp = o[g] + d[g] * tg[g, None]; img[g] = _light(gp, np.tile([0, 1., 0], (g.sum(), 1)), -d[g], np.tile([.09, .09, .095], (g.sum(), 1)), np.full(g.sum(), .5), np.full(g.sum(), 1.), mesh)
    for it in range(5):
        if not len(act): break
        ti, r, p = geom._first(mesh, o[act], d[act])
        if not len(ti): break
        T = f[ti]; bc = trimesh.triangles.points_to_barycentric(v[T], p); q = (uv[T] * bc[..., None]).sum(1); mm = m[ti]
        px = q * [W, H] - .5; x0 = np.floor(px).astype(int); fr = px - x0; S = lambda I: sum(I[np.clip(x0[:, 1] + j, 0, H - 1), np.clip(x0[:, 0] + i, 0, W - 1)] * ((fr[:, :1] if i else 1 - fr[:, :1]) * (fr[:, 1:] if j else 1 - fr[:, 1:])) for i in (0, 1) for j in (0, 1))
        al = S(A); ok = (mm[:, 2] < .5) | (al[:, 3] > .45); view = -d[act][r]
        gn = np.cross(b[ti] - a[ti], c[ti] - a[ti]); front = (gn * view).sum(1) > 0; 
        hit = np.nonzero(ok)[0]
        if len(hit):
            hh = hit; TT, BB, NN = bake.frame_on(ti[hh], bc[hh], v, n, uv, f); nm = S(N)[hh]; xy = nm[:, :2] * 2 - 1
            dq = (duv[T[hh]] * bc[hh][..., None]).sum(1); fp = np.clip(1.6 * (np.linalg.norm(p[hh] - e, axis=1) * 2 * k / h) / (detail.TILE[mm[hh, 1].astype(int)] / 256), 1, 64); lv = np.minimum(np.log2(fp), 6).round().astype(int); dt = np.zeros((len(hh), 4))
            for q_ in np.unique(lv):
                g_ = lv == q_; MP = MIPS[q_]; sz = MP.shape[1]; dt[g_] = MP[mm[hh[g_], 1].astype(int), np.floor(dq[g_, 1] * sz).astype(int) % sz, np.floor(dq[g_, 0] * sz).astype(int) % sz]
            xy = xy + (dt[:, :2] * 2 - 1); zz = np.sqrt(np.clip(1 - (xy ** 2).sum(1), .02, 1)); nn = TT * xy[:, :1] + BB * xy[:, 1:] + NN * zz[:, None]; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            bk = ~front[hh] & (mm[hh, 8] < .5); nn[bk] *= -1; vw = view[hh]
            tn = np.stack([np.array(tints.get(s, (1, 1, 1))) for s in range(6)])[mm[hh, 0].astype(int)] * mm[hh, 5:8]; base = al[hh, :3] * tn * (dt[:, 2:3] * 2) * np.where(bk, .45, 1)[:, None]
            nv = np.abs((nn * vw).sum(1)); base = base * (1 + mm[hh, 4] * 1.1 * (1 - nv) ** 3)[:, None]
            rg = np.array([ROUGH[int(q_)] for q_ in range(14)])[mm[hh, 1].astype(int)]
            img[act[r[hh]]] = _light(p[hh], nn, vw, base, rg, nm[:, 2], mesh)
        go = np.nonzero(~ok)[0]; nact = act[r[go]]; o[nact] = p[go] + d[nact] * 1e-4; act = nact
    img = img * exposure; img = img * (1 + img / 9) / (1 + img); im = srgb(img).reshape(h, w, 3); im = im.reshape(size[1], aa, size[0], aa, 3).mean((1, 3))
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(path); return A, N


def _light(p, n, v, base, rough, ao, mesh):
    out = base * AMB * ao[:, None] * (.6 + .4 * n[:, 1:2]); rng = np.random.default_rng(0); ctr = np.array([0, .9, 0])
    for L, c, I, soft in LIGHTS:
        l = np.array(L) + ctr + rng.normal(0, soft * .35, p.shape) - np.array([0, .9, 0]) * 0 - p * [1, .0, 1] * 0; l = l - p * [0, 1, 0] - p * [0, 0, 1]; ll = np.linalg.norm(l, axis=1, keepdims=True); l /= ll
        nl = np.clip((n * l).sum(1), 0, 1); s = np.zeros(len(p)); k = nl > 0
        if k.any(): s[k] = ~mesh.ray.intersects_any(p[k] + n[k] * .003 + l[k] * .002, l[k])
        hv = l + v; hv /= np.linalg.norm(hv, axis=1, keepdims=True); nh = np.clip((n * hv).sum(1), 0, 1); vh = np.clip((v * hv).sum(1), 0, 1); a2 = np.maximum(rough, .08) ** 4; spec_ao = ao; D = a2 / (np.pi * (nh ** 2 * (a2 - 1) + 1) ** 2); nv = np.clip(np.abs((n * v).sum(1)), .05, 1); kk = (rough + 1) ** 2 / 8; G = 1 / ((nl * (1 - kk) + kk) * (nv * (1 - kk) + kk)) / 4; Fz = (.04 + .96 * (1 - vh) ** 5) * np.where(rough > .6, .55, 1.)
        out = out + (base / np.pi + (D * G * Fz * spec_ao)[:, None]) * (nl * s * I * (.35 + .65 * ao))[:, None] * np.array(c)
    return out
