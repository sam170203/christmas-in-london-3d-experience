"""Bakes every lamp, shop window and decoration into a light volume. Run after tools/city/lights.ts.
Output: public/textures/vol_a.webp (fluence), vol_b.webp (direction + concentration), 2 x 5 layer atlases, public/data/volume.json"""
import json, math, numpy as np, numba as nb
from PIL import Image, ImageDraw
from scipy.ndimage import uniform_filter
X0, Z0, W, D = -700.0, -780.0, 3260.0, 1840.0
NX, NZ, NY = 1024, 576, 10
CX, CZ = W/NX, D/NZ
YS = np.array([1.2*(math.exp(0.42*k)-1) for k in range(NY)], np.float32)
L = np.fromfile('tools/city/.cache/lights.bin', np.float32).reshape(-1, 6)
L = L[(L[:, 0] > X0) & (L[:, 0] < X0+W) & (L[:, 2] > Z0) & (L[:, 2] < Z0+D)]
H = np.fromfile('tools/city/.cache/heights.bin', np.float32)
S = 2; hm = Image.new('F', (NX*S, NZ*S), 0); dr = ImageDraw.Draw(hm); i = 0; polys = []
while i < len(H):
    h, n = H[i], int(H[i+1]); p = H[i+2:i+2+2*n].reshape(-1, 2); i += 2+2*n; polys.append((h, p))
for h, p in sorted(polys, key=lambda q: q[0]): dr.polygon([((x-X0)/CX*S-0.5, (z-Z0)/CZ*S-0.5) for x, z in p], fill=float(h))
hm = np.array(hm, np.float32)
@nb.njit(parallel=True, fastmath=True, cache=True)
def bake(L, hm, YS, NX, NZ, NY, CX, CZ, X0, Z0, S, nt):
    out = np.zeros((NY, NZ, NX, 6), np.float32)
    # rows are split between threads so no two threads touch the same cell
    for th in nb.prange(nt):
        for l in range(L.shape[0]):
            lx, ly, lz, r, g, b = L[l]; I = max(r, g, b); R = min(60.0, math.sqrt(I/0.0035))
            j0 = max(0, int((lz-R-Z0)/CZ)); j1 = min(NZ-1, int((lz+R-Z0)/CZ)); i0 = max(0, int((lx-R-X0)/CX)); i1 = min(NX-1, int((lx+R-X0)/CX))
            for j in range(j0, j1+1):
                if j % nt != th: continue
                z = Z0+(j+0.5)*CZ
                for i in range(i0, i1+1):
                    x = X0+(i+0.5)*CX; dx = x-lx; dz = z-lz; d2 = dx*dx+dz*dz
                    if d2 > R*R: continue
                    n = int(math.sqrt(d2)/1.5)+1
                    # highest obstruction angle along the way: visible heights follow from it
                    for k in range(NY):
                        y = YS[k]; dy = y-ly; vis = 1.0
                        for q in range(1, n):
                            t = q/n; hx = int((lx+dx*t-X0)/CX*S); hz = int((lz+dz*t-Z0)/CZ*S)
                            if hx < 0 or hz < 0 or hx >= NX*S or hz >= NZ*S: continue
                            if hm[hz, hx] > ly+dy*t: vis = 0.0; break
                        if vis == 0.0: continue
                        dd = d2+dy*dy; f = 1.0/(dd+1.6); f *= max(0.0, 1.0-dd/(R*R*1.3)); inv = 1.0/math.sqrt(dd+0.3)
                        c = out[k, j, i]; lum = (r*0.3+g*0.55+b*0.15)*f
                        c[0] += r*f; c[1] += g*f; c[2] += b*f; c[3] -= dx*inv*lum; c[4] -= dy*inv*lum; c[5] -= dz*inv*lum
    return out
import time; t = time.time(); V = bake(L, hm, YS, NX, NZ, NY, CX, CZ, X0, Z0, S, nb.get_num_threads()); print('direct', round(time.time()-t, 1), 's', V[..., :3].max(), np.percentile(V[1, ..., 1], [50, 80, 95, 99, 99.9]))
hc = hm.reshape(NZ, S, NX, S).max((1, 3)); free = (YS[:, None, None] >= hc[None]-0.2).astype(np.float32)   # outdoor cells
# one soft bounce: light that has already hit something nearby
amb = np.zeros_like(V[..., :3])
for k in range(NY):
    w = uniform_filter(free[k], 9)+1e-3
    for c in range(3): e = uniform_filter(uniform_filter(V[k, ..., c]*free[k], 7), 5)/w; amb[k, ..., c] = e
amb = amb*np.array([0.30, 0.28, 0.25], np.float32); amb = 0.5*amb+0.25*np.concatenate([amb[:1], amb[:-1]])+0.25*np.concatenate([amb[1:], amb[-1:]])
F = V[..., :3]+amb; lum = F@np.array([0.3, 0.55, 0.15], np.float32); dirv = V[..., 3:]/np.maximum(lum, 1e-5)[..., None]
# grow outdoor values into walls so facades do not sample darkness
def grow(A, m):
    A = A*m[..., None]; m = m.copy()
    for _ in range(4):
        n = np.zeros_like(A); w = np.zeros_like(m)
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): n += np.roll(A, (dz, dx), (1, 2)); w += np.roll(m, (dz, dx), (1, 2))
        new = (m == 0) & (w > 0); A[new] = n[new]/w[new][:, None]; m[new] = 1
    return A
G = grow(np.concatenate([F, dirv], -1), free); F, dirv = G[..., :3], G[..., 3:]
gain = 14.0
E = np.clip(F/gain, 0, 1); lut_c = np.linspace(0, 1, 4096); lut_v = lut_c**2*(lut_c*0.3+0.7); A = np.interp(E, lut_v, lut_c)
B = np.clip(dirv*0.5+0.5, 0, 1)
def atlas(T, w, h): return np.concatenate([np.concatenate([T[r*2+c] for c in range(2)], 1) for r in range(5)], 0)
rng = np.random.default_rng(1); q = lambda T: np.clip(T*255+rng.random(T.shape)*0.9+0.05, 0, 255).astype(np.uint8)
Image.fromarray(q(atlas(A, NX, NZ))).save('public/textures/vol_a.webp', quality=90, method=5)
B2 = B.reshape(NY, NZ//2, 2, NX//2, 2, 3).mean((2, 4)); Image.fromarray(q(atlas(B2, 0, 0))).save('public/textures/vol_b.webp', quality=88, method=5)
json.dump(dict(min=[X0, Z0], size=[W, D], n=[NX, NZ, NY], gain=gain), open('public/data/volume.json', 'w'))
import os; print({f: os.path.getsize('public/textures/'+f)//1024 for f in ('vol_a.webp', 'vol_b.webp')}, 'KB')
import sys
if len(sys.argv) > 1: Image.fromarray(np.clip((atlas(F, 0, 0)[:NZ*1, :NX*2]/3)**(1/2.2)*255, 0, 255).astype(np.uint8)).save(sys.argv[1])
