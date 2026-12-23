"""parts -> LOD meshes + texture tiles, atlas packing, preview renders"""
import numpy as np, time
import geom, bake
from mh import NB


def drift(P, f, hi):
    """how far the outline has moved: 95th percentile distance from the detailed surface to the simple one"""
    from scipy.spatial import cKDTree
    n = 9; i, j = np.meshgrid(np.arange(n), np.arange(n)); m = i + j < n; a, b = i[m] / (n - 1), j[m] / (n - 1); t = P.v[f]; q = (t[:, None, 0] * (1 - a - b)[None, :, None] + t[:, None, 1] * a[None, :, None] + t[:, None, 2] * b[None, :, None]).reshape(-1, 3)
    c = P.v[hi].mean(1); return np.percentile(cKDTree(q).query(c[:: max(1, len(c) // 1500)])[0], 95)


def build(parts, ppm=220, rays=24, verbose=True, lods=3):
    """bakes every part; returns list of dicts with per-LOD index lists and texture tiles"""
    t0 = time.time()
    occ_v, occ_f, n = [], [], 0
    for P in parts:
        if not P.occl: continue
        occ_v.append(P.v); occ_f.append(P.f + n); n += len(P.v)
    occ = (np.concatenate(occ_v), np.concatenate(occ_f)) if occ_v else None
    out = []
    for i, P in enumerate(parts):
        L = []; base = None
        for k in range(lods):
            if P.tris[k] <= 0: L.append((np.zeros((0, 3), int), P.n)); continue
            if P.keep is not None: f = P.keep[k]
            else: f = bake.simplify(P, P.tris[k], base if k and len(base) > P.tris[k] * 1.5 else None)
            if k and P.keep is None and not P.two:                       # thin tubes (legs, straps) must not collapse into strings
                hi = L[0][0]; tg = P.tris[k]; q = 0
                while drift(P, f, hi) > (.016, .028)[k - 1] and q < 5: tg = int(tg * 1.3) + 4; q += 1; f = bake.simplify(P, tg, base if len(base) > tg * 1.5 else None)
            if k == 0: base = f
            L.append((f, bake.lp_normals(P, f)))
        src = P.share or P
        if P.share is None:
            A, N = bake.bake_part(P, ppm * P.dens, occ, L[0][0] if len(L[0][0]) else P.f, L[0][1], rays=rays, seed=i)
        else: A = N = None
        if N is not None: lift = .55 if P.name.startswith('scarf') else .18; N[..., 2] = lift + (1 - lift) * N[..., 2]            # light still gets into folds
        out.append(dict(part=P, lods=L, A=A, N=N, ppm=ppm * P.dens))
        if verbose: print(f'  {P.name:10s} hi {len(P.f):6d} lod', [len(l[0]) for l in L], None if A is None else A.shape[:2], f'{time.time() - t0:.1f}s', flush=True)
    # winding sanity: the outside of a part must see more sky than its inside
    if occ is not None:
        for P in parts:
            if P.two or P.alpha or len(P.f) < 20: continue
            r = np.random.default_rng(0); q = r.choice(len(P.f), min(160, len(P.f)), replace=False); c = P.v[P.f[q]]; g = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-12; m = c.mean(1)
            a, b = geom.ao(*occ, m, g, 24, .3, 1, bias=.003).mean(), geom.ao(*occ, m, -g, 24, .3, 1, bias=.003).mean()
            if b > a + .05: print(f'  !! {P.name}: inside out? {a:.2f} {b:.2f}', flush=True)
    # vertex AO
    for d in out:
        P = d['part']; use = np.unique(np.concatenate([l[0].ravel() for l in d['lods']]).astype(int))
        d['vao'] = np.ones(len(P.v))
        if len(use) and occ is not None: li = .5 if P.name.startswith('scarf') else .55 if P.two and P.share is not None else .12; d['vao'][use] = li + (1 - li) * geom.ao(*occ, P.v[use], P.n[use], 24, .32, 1, bias=.004)
    return out


def shelf(rects, W):
    """rects [(w,h)] -> positions, height; simple best-fit shelves sorted by height"""
    o = sorted(range(len(rects)), key=lambda i: -rects[i][1]); pos = [None] * len(rects); sh = []; H = 0
    for i in o:
        w, h = rects[i]; best = None
        for s in sh:
            if s[2] + w <= W and h <= s[1] and (best is None or s[1] < best[1]): best = s
        if best is None: best = [H, h, 0]; sh.append(best); H += h
        pos[i] = (best[2], best[0]); best[2] += w
    return pos, H


def skyline(rects, W):
    """bottom-left skyline packing, tighter than shelves"""
    o = sorted(range(len(rects)), key=lambda i: (-rects[i][1], -rects[i][0])); pos = [None] * len(rects)
    sky = np.zeros(W, int)
    for i in o:
        w, h = rects[i]
        from scipy.ndimage import maximum_filter1d
        m = maximum_filter1d(sky, w, origin=-(w // 2) if w % 2 else -(w // 2) + 0)[: W - w + 1] if False else np.lib.stride_tricks.sliding_window_view(sky, w).max(1)
        x = int(m.argmin()); y = int(m[x]); pos[i] = (x, y); sky[x:x + w] = y + h
    return pos, int(sky.max())


def atlas(builds, W, H=None):
    """places all tiles; writes d['auv'] (atlas uv per hi-res vertex); returns colour, normal atlases"""
    T = [d for b in builds for d in b if d['A'] is not None]
    pos, h = skyline([(d['A'].shape[1], d['A'].shape[0]) for d in T], W)
    H = H or h
    A, N = np.ones((max(H, h), W, 4), np.float32) * [.5, .5, .5, 1], np.ones((max(H, h), W, 3), np.float32) * [.5, .5, 1]
    for d, (x, y) in zip(T, pos):
        q = d['A']; A[y:y + q.shape[0], x:x + q.shape[1]] = q; N[y:y + q.shape[0], x:x + q.shape[1]] = d['N']; d['pos'] = (x, y)
    where = {id(d['part']): d for d in T}
    for b in builds:
        for d in b:
            s = where[id(d['part'].share or d['part'])]; P = d['part']
            lo = s['part'].extent()[0]
            d['auv'] = ((P.uv - lo) * s['ppm'] + 3 + np.array(s['pos'])) / [W, max(H, h)]
    return A, N, h


def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)


ROUGH = {0: .80, 1: .95, 2: .95, 3: .92, 4: .9, 5: .85, 6: .42, 7: .56, 8: .52, 9: .62, 10: .95, 11: .12, 12: .3, 13: .30}


def preview(char, tints, path, views=((0, 0),), lod=0, size=(420, 720), eye=(0, 1.05, 4.6), target=(0, .86, 0), fov=24, samples=24, threads=2, ppm=None, light=2.2, tex=True, spacing=.95):
    """char = build(...) output; tints {slot: linear rgb}. views: list of (yaw degrees, lod)"""
    import render as R
    A, N, _ = atlas([char], 1024 if ppm is None else ppm)
    R.clear()
    TX = np.stack([A[..., 0], A[..., 1], A[..., 2], A[..., 3]], -1)
    col = R.image('alb', srgb(TX), True); nrm = np.concatenate([N[..., :2], np.sqrt(np.clip(1 - ((N[..., :2] * 2 - 1) ** 2).sum(-1), 0, 1))[..., None] * .5 + .5], -1)
    ni = R.image('nrm', nrm, False); ai = R.image('ao', np.repeat(N[..., 2:], 3, 2), False)
    import bpy
    mats = {}
    def mat(slot, layer, alpha, fuzz):
        k = (slot, layer, alpha, fuzz)
        if k in mats: return mats[k]
        m = bpy.data.materials.new(str(k)); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = col
        a = nt.nodes.new('ShaderNodeTexImage'); a.image = ai
        x = nt.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = tints.get(slot, (1, 1, 1))
        y = nt.nodes.new('ShaderNodeVectorMath'); y.operation = 'MULTIPLY'
        nt.links.new(t.outputs[0], x.inputs[0]); nt.links.new(x.outputs[0], y.inputs[0]); nt.links.new(a.outputs[0], y.inputs[1])
        nt.links.new(y.outputs[0], b.inputs['Base Color'])
        q = nt.nodes.new('ShaderNodeTexImage'); q.image = ni; r = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(q.outputs[0], r.inputs['Color']); nt.links.new(r.outputs[0], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = ROUGH[layer]
        if fuzz: b.inputs['Sheen Weight'].default_value = fuzz * .5
        if alpha:
            g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .45; nt.links.new(t.outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs['Alpha'])
        mats[k] = m; return m
    import body
    for i, (yaw, l) in enumerate(views):
        M = body.roty(np.radians(yaw)); off = ((i - (len(views) - 1) / 2) * spacing, 0, 0)
        for d in char:
            P = d['part']; f, n = d['lods'][l]
            if not len(f): continue
            u, inv = np.unique(f, return_inverse=True); ff = inv.reshape(f.shape)
            R.mesh_obj(P.name, P.v[u] @ M.T, ff, mat(P.slot, P.layer, P.alpha, P.fuzz) if tex else None, uv=d['auv'][f], normals=n[u] @ M.T, loc=off)
    R.street_light((0, target[1], 0), light)
    R.render(path, eye, target, size, fov, samples, threads)
    return A, N
