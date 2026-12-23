"""Tiling micro-detail layers (weave, knit, denim, hair, skin pores). One RGBA tile per layer:
R,G = tangent normal xy, B = luminance multiplier / 2, A = roughness offset (0.5 = none)."""
import numpy as np
from scipy import ndimage as ndi

S = 256
#        name      tile (m)  normal strength
LAYERS = [('smooth', .09, .55), ('melton', .11, .95), ('tweed', .07, .9), ('knit', .075, 1.), ('rib', .075, 1.), ('denim', .04, .9), ('leather', .07, .7), ('nylon', .08, .5),
          ('skin', .05, .35), ('hair', .06, .8), ('fur', .06, 1.)]
TILE = np.array([l[1] for l in LAYERS] + [.05] * 3)              # 11 eye, 12 screen, 13 brass: flat


def tnoise(sig, seed, an=(1, 1)):
    r = np.random.default_rng(seed).normal(size=(S, S)); x = ndi.gaussian_filter(r, (sig * an[0], sig * an[1]), mode='wrap'); return x / x.std()


def fibres(n, length, seed, width=1., ang=None):
    """random short wool hairs, tileable"""
    r = np.random.default_rng(seed); o = np.zeros((S, S)); t = np.linspace(0, 1, length * 2)
    for i in range(n):
        a = r.uniform(0, np.pi) if ang is None else ang + r.normal(0, .25); c = r.normal(0, 1.2); th = a + c * (t - .5); d = length / len(t); x = r.uniform(0, S) + np.cumsum(np.cos(th)) * d; y = r.uniform(0, S) + np.cumsum(np.sin(th)) * d
        np.maximum.at(o, (y.astype(int) % S, x.astype(int) % S), r.uniform(.4, 1) * np.sin(np.pi * t) ** .5)
    return ndi.gaussian_filter(o, width * .6, mode='wrap')


def height(name):
    y, x = np.mgrid[0:S, 0:S] / S
    if name == 'smooth':                      # fine gabardine twill
        h = .5 * np.sin(2 * np.pi * (x * 40 + y * 40)) + .35 * tnoise(1.2, 1); return h * .5, 1 + .05 * np.sin(2 * np.pi * (x * 40 + y * 40)) + .03 * tnoise(3, 2)
    if name == 'melton':
        f = fibres(2600, 26, 3); h = f * 2.2 + .5 * tnoise(2.2, 4) + .6 * tnoise(6, 5); return h, 1 + .16 * (f - f.mean()) / f.std() * .5 + .06 * tnoise(5, 6)
    if name == 'tweed':
        w = np.sin(2 * np.pi * 26 * x) * np.sin(2 * np.pi * 26 * y); f = fibres(1500, 14, 7); r = tnoise(1.6, 8); return w * .8 + f * 1.2 + .3 * r, 1 + .10 * w + .13 * r
    if name in ('knit', 'rib'):
        n = 10 if name == 'knit' else 8; m = 14                       # columns of V stitches
        u = (x * n) % 1; s = np.abs(u - .5) * 2; v = (y * m + .55 * (1 - s)) % 1
        yarn = np.sqrt(np.clip(1 - ((s - .5) / .56) ** 2, 0, 1)); st = np.sqrt(np.clip(1 - ((v - .5) / .54) ** 2, 0, 1)); h = 3.2 * yarn * (.35 + .65 * st)
        if name == 'rib': k = (np.floor(x * n) % 2); h = h * (.42 + .58 * k) + 2.6 * k * yarn
        f = fibres(1500, 16, 9); L = .60 + .46 * np.clip(h / h.max(), 0, 1) ** .7 + .08 * (f - f.mean()); return h + f * .8, L / L.mean()
    if name == 'denim':
        t = np.sin(2 * np.pi * (x * 26 + y * 26)); r = tnoise(1., 11); sl = tnoise(1., 12, (14, .7)); return t * .8 + .3 * r, 1 + .13 * t + .10 * sl + .06 * r
    if name == 'leather':
        r = np.random.default_rng(13); p = r.uniform(0, S, (900, 2)); q = np.concatenate([p + [i * S, j * S] for i in (-1, 0, 1) for j in (-1, 0, 1)]); from scipy.spatial import cKDTree
        g = np.stack(np.mgrid[0:S, 0:S], -1).reshape(-1, 2); d = cKDTree(q).query(g, 2)[0]; e = (d[:, 1] - d[:, 0]).reshape(S, S); h = np.minimum(e / 3.2, 1) ** .6; return h * 1.6, .90 + .12 * h
    if name == 'nylon':
        w = np.sin(2 * np.pi * 48 * x) * np.sin(2 * np.pi * 48 * y); return w * .25 + .5 * tnoise(7, 14) + .3 * tnoise(2.4, 15), 1 + .025 * tnoise(8, 16)
    if name == 'skin':
        r = tnoise(1.3, 17); return .5 * r + .4 * tnoise(3, 18), 1 + .035 * r + .05 * tnoise(9, 19)
    if name == 'hair':                        # strands along v
        a = tnoise(1., 20, (40, .8)); b = tnoise(1., 21, (26, 2.0)); return 1.0 * a + 1.2 * b, np.clip(1 + .17 * a + .15 * b, .3, 1.7)
    if name == 'fur':
        f = fibres(3600, 30, 22, .7); g = tnoise(5, 23); return f * 3 + g, .72 + .45 * f / f.max() + .10 * g


def tiles():
    out = []
    for n, t, k in LAYERS:
        h, L = height(n); g = .55 * k; dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * g; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * g
        z = 1 / np.sqrt(1 + dx ** 2 + dy ** 2); L = L / L.mean(); ro = np.clip(.5 + .25 * (h.mean() - h) / (h.std() + 1e-6) * .3, 0, 1)
        out.append(np.stack([-dx * z * .5 + .5, -dy * z * .5 + .5, np.clip(L * .5, 0, 1), ro], -1))
    out += [np.tile([.5, .5, .5, .5], (S, S, 1))] * 3
    return np.stack(out).astype(np.float32)


if __name__ == '__main__':
    import sys; from PIL import Image
    T = tiles(); Image.fromarray((np.concatenate([np.concatenate([np.concatenate([T[i, ..., :2], T[i, ..., :1] * 0 + 1], -1), np.repeat(T[i, ..., 2:3], 3, -1)], 0) for i in range(len(T))], 1) * 255).astype(np.uint8)).save(sys.argv[1])
