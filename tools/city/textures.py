"""Procedural, tileable PBR surfaces. Everything is original (no external images).
Facade layers (512 px) are packed in two vertical strips used as WebGL texture arrays:
  surf_a: albedo RGB (sRGB) + roughness in A   surf_b: normal X, normal Y, AO, height
Ground sets are 1024 px pairs with the same packing."""
import numpy as np, os
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
OUT = os.path.join(os.path.dirname(__file__), '../../public/textures'); os.makedirs(OUT, exist_ok=True)
def rng(s): return np.random.default_rng(s)
def noise(n, lo, hi, seed, beta=1.0):
    """tileable band-limited noise, zero mean, unit std; lo/hi in cycles per tile"""
    f = np.fft.fftfreq(n)*n; r = np.hypot(*np.meshgrid(f, f)); r[0, 0] = 1
    a = r**-beta * (r >= lo) * (r <= hi) * np.exp(-(r/hi)**4); a[0, 0] = 0
    z = np.fft.ifft2(np.fft.fft2(rng(seed).standard_normal((n, n)))*a).real
    return z/(z.std()+1e-9)
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def vor(n, cells, seed, jitter=0.9):
    g = rng(seed); k = int(cells); yy, xx = np.mgrid[0:k, 0:k]
    p = (np.stack([xx, yy], -1).reshape(-1, 2)+0.5+(g.random((k*k, 2))-.5)*jitter)/k % 1
    t = cKDTree(p, boxsize=1); y, x = np.mgrid[0:n, 0:n]; q = np.stack([(x+.5)/n, (y+.5)/n], -1).reshape(-1, 2)
    d, i = t.query(q, 2); return d[:, 0].reshape(n, n)*k, d[:, 1].reshape(n, n)*k, i[:, 0].reshape(n, n), k*k
def normal(h, n, size, strength=1.0):
    """h in metres, size = tile size in metres"""
    px = size/n; dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*px); dy = (np.roll(h, 1, 0)-np.roll(h, -1, 0))/(2*px)
    v = np.stack([-dx*strength, -dy*strength, np.ones_like(h)], -1); return v/np.linalg.norm(v, axis=-1, keepdims=True)
def ao(h, n, size, r=0.012, k=60): 
    s = max(1.0, r/size*n); return np.clip(1-np.maximum(gaussian_filter(h, s, mode='wrap')-h, 0)*k, 0.25, 1)
def pack(col, rough, h, size, strength=1.0, aok=60):
    n = h.shape[0]; N = normal(h, n, size, strength); A = ao(h, n, size, k=aok)
    hh = (h-h.min())/(np.ptp(h)+1e-9)
    a = np.dstack([np.clip(col, 0, 1), np.clip(rough, 0.02, 1)]); b = np.dstack([N[..., 0]*.5+.5, N[..., 1]*.5+.5, A, hh])
    return (a*255+.5).astype(np.uint8), (b*255+.5).astype(np.uint8)
def tint(base, *terms):
    c = np.ones(terms[0][0].shape+(3,))*np.array(base)/255.
    for f, d in terms: c = c+f[..., None]*np.array(d)/255.
    return c
N = 512
def portland(s=1):
    n = N; m = noise(n, 2, 14, s); f = noise(n, 30, 250, s+1, .6); p = noise(n, 60, 200, s+2, .2); pits = smooth(2.0, 3.0, p); shell = smooth(1.7, 2.4, noise(n, 24, 70, s+3, .3))
    h = f*0.00025+m*0.0005-pits*0.0016+shell*0.0004
    return pack(tint((205, 199, 184), (m, (5, 5, 5)), (f, (3, 3, 3)), (-pits, (45, 45, 42)), (shell, (10, 9, 6))), .82+.05*f, h, 2.0, 1.4)
def brick(base, var, mortar, s, rowh=.075, course=.3375, reps=4, rows=18, rough=.88):
    n = N; size = course*reps; y, x = np.mgrid[0:n, 0:n]; u = (x+.5)/n*size; v = (y+.5)/n*rows*rowh
    wob = noise(n, 3, 40, s+9)*.0008; row = np.floor(v/rowh).astype(int); fv = v-row*rowh+wob
    off = np.where(row % 2 == 0, 0, course/2-.0563+.0563); uu = (u+off+noise(n, 3, 40, s+8)*.0008) % size; c = np.floor(uu/course); fu = uu-c*course
    hd = fu > .225; bu = np.where(hd, fu-.225, fu); bw = np.where(hd, .1125, .225); idx = (row*97+c*2+hd).astype(int) % 4096
    g = rng(s); T = g.standard_normal(4096); T2 = g.random(4096); T3 = g.standard_normal((4096, 2))
    m = .0055; e = np.minimum(np.minimum(bu, bw-bu), np.minimum(fv, rowh-fv))-m+noise(n, 20, 120, s+4)*.0007
    face = smooth(0, .004, e); fine = noise(n, 20, 240, s+2, .5); mid = noise(n, 5, 30, s+3)
    h = face*(.0065+T[idx]*.0009+fine*.0005+mid*.0004)+(1-face)*(fine*.0005) + face*(T3[idx][..., 0]*(bu/bw-.5)+T3[idx][..., 1]*(fv/rowh-.5))*.0008
    dark = (T2[idx] > .86)*.35
    cb = tint(base, (T[idx]*.8+fine*.35+mid*.35, var))*(1-dark[..., None]); cm = tint(mortar, (fine, (7, 7, 7)), (mid, (6, 6, 5)))
    return pack(cb*face[..., None]+cm*(1-face[..., None]), rough+fine*.03, h, size, 1.0, 45)
def stucco(s=20):
    n = N; f = noise(n, 20, 160, s, .7); m = noise(n, 1, 9, s+1); st = noise(n, 1, 60, s+2); st = gaussian_filter(st, (40, 1), mode='wrap'); st /= st.std()
    return pack(tint((226, 222, 211), (m, (5, 5, 5)), (np.maximum(st, 0), (-7, -8, -9))), .6+.05*f, f*.0002+m*.0006, 2.0)
def paint(s=30):
    n = N; f = noise(n, 6, 60, s); br = gaussian_filter(noise(n, 1, 250, s+1, .1), (14, .7), mode='wrap'); br /= br.std()
    return pack(tint((236, 236, 236), (f, (3, 3, 3))), .3+.04*f+.03*br, br*.00005+f*.0001, .5)
def granite(s=40):
    n = N; d, d2, i, k = vor(n, 90, s); g = rng(s).random(k)[i]; d3, d4, j, k2 = vor(n, 38, s+1); g2 = rng(s+1).random(k2)[j]
    v = np.where(g > .72, 60, np.where(g > .3, 118, 150))+(g2-.5)*36; c = np.dstack([v*1.0, v*.985, v*.98])/255.
    return pack(c, .32+.1*(g > .72), noise(n, 40, 220, s, .4)*.00004, .6)
def slate(s=50):
    n = N; size = 2.0; y, x = np.mgrid[0:n, 0:n]; u = (x+.5)/n*size; v = (y+.5)/n*size; rh = .2; cw = .25; r = np.floor(v/rh).astype(int); uu = (u+(r % 2)*cw/2) % size; c = np.floor(uu/cw).astype(int); fu = uu-c*cw; fv = v-r*rh
    g = rng(s); T = g.standard_normal(4096); id_ = (r*53+c) % 4096; e = np.minimum(fu, cw-fu); f = noise(n, 10, 200, s, .8)
    h = (fv/rh)*.006+T[id_]*.0008-smooth(.004, 0, e)*.006+f*.0004
    return pack(tint((74, 79, 90), (T[id_], (9, 9, 9)), (f, (5, 5, 5))), .5+.05*T[id_], h, size, 1.0, 40)
def lead(s=60):
    n = N; m = noise(n, 1, 12, s); f = noise(n, 20, 160, s+1); y, x = np.mgrid[0:n, 0:n]; u = (x+.5)/n*2; e = np.abs((u % .5)-.25); roll = smooth(.03, .0, e)
    return pack(tint((108, 114, 120), (m, (9, 9, 9)), (f, (3, 3, 3))), .48+.06*m, roll*.018+m*.001, 2.0)
def concrete(s=70):
    n = N; m = noise(n, 1, 10, s); f = noise(n, 20, 240, s+1, .7); p = smooth(2.2, 3.2, noise(n, 30, 120, s+2, .3)); y, x = np.mgrid[0:n, 0:n]; b = np.floor((y+.5)/n*2/.125).astype(int); T = rng(s).standard_normal(64); fr = ((y+.5)/n*2) % .125
    return pack(tint((158, 155, 148), (m, (8, 8, 8)), (f, (4, 4, 4)), (T[b % 16], (4, 4, 4)), (-p, (30, 30, 30))), .8+.04*f, f*.0003-p*.002+smooth(.004, 0, np.minimum(fr, .125-fr))*.0012, 2.0)
def wood(s=80):
    n = N; g = gaussian_filter(noise(n, 1, 250, s, .1), (30, .9), mode='wrap'); g /= g.std(); m = gaussian_filter(noise(n, 1, 20, s+1), (60, 3), mode='wrap'); m /= m.std()
    return pack(tint((112, 68, 38), (g, (13, 10, 7)), (m, (14, 9, 5))), .42+.05*g, g*.0001, 1.0)
def terracotta(s=90):
    n = N; m = noise(n, 2, 20, s); f = noise(n, 30, 200, s+1)
    return pack(tint((176, 98, 66), (m, (12, 8, 6)), (f, (5, 4, 3))), .7+.04*f, f*.0002+m*.0006, 2.0)
def fabric(s=95):
    n = N; y, x = np.mgrid[0:n, 0:n]; w = np.sin(x*2*np.pi*64/n)*np.sin(y*2*np.pi*64/n); f = noise(n, 10, 200, s)
    return pack(tint((230, 230, 230), (w, (10, 10, 10)), (f, (4, 4, 4))), .9+0*f, w*.0002, .5)
L = [portland(), brick((150, 116, 78), (24, 20, 15), (150, 141, 126), 3), brick((139, 66, 48), (22, 12, 9), (158, 146, 132), 4), stucco(), paint(), granite(), slate(), lead(), concrete(), wood(), terracotta(), fabric()]
Image.fromarray(np.concatenate([l[0] for l in L])).save(f'{OUT}/surf_a.webp', quality=90, method=6, exact=True, alpha_quality=80)
Image.fromarray(np.concatenate([l[1] for l in L])).save(f'{OUT}/surf_b.webp', quality=92, method=6, exact=True, alpha_quality=80)
# ----------------------------------------------------------------- ground, 1024
n = 1024
def asphalt(s=100):
    size = 2.4; d, d2, i, k = vor(n, 190, s); g = rng(s); r = g.random(k)[i]; t = g.standard_normal(k)[i]; stone = smooth(.62, .25, d+(r-.5)*.3); d3, d4, j, k3 = vor(n, 90, s+5); r3 = rng(s+5).random(k3)[j]; big = smooth(.5, .2, d3)*(r3 > .7)
    m = noise(n, 1, 8, s+1); f = noise(n, 60, 500, s+2, .3); crack = smooth(.018, .0, np.abs(noise(n, 1.5, 14, s+7, 1.3)))*smooth(.6, 1.6, noise(n, 1, 4, s+8))
    h = stone*.0022+big*.0018+f*.0002+m*.0012-crack*.004
    c = tint((50, 50, 52), (stone*(.6+t*.5), (20, 20, 20)), (big, (22, 21, 19)), (m, (4, 4, 4)), (-crack, (22, 22, 22)))
    return pack(c, .86-.1*stone, h, size, .9, 30)
def slabs(s=110):
    size = 3.6; y, x = np.mgrid[0:n, 0:n]; u = (x+.5)/n*size; v = (y+.5)/n*size; rh = .6; r = np.floor(v/rh).astype(int); cw = .9; uu = (u+(r % 2)*.45+(r % 3)*.0) % size; c = np.floor(uu/cw).astype(int); fu = uu-c*cw; fv = v-r*rh; id_ = (r*31+c) % 512; g = rng(s); T = g.standard_normal(512); A = g.standard_normal((512, 2)); H = g.standard_normal(512)
    e = np.minimum(np.minimum(fu, cw-fu), np.minimum(fv, rh-fv))+noise(n, 10, 80, s+4)*.0006; j = smooth(.0025, .007, e); f = noise(n, 30, 480, s+1, .5); m = noise(n, 1, 16, s+2); rif = gaussian_filter(noise(n, 4, 60, s+3), (2, 10), mode='wrap'); rif /= rif.std(); gum = smooth(2.75, 2.95, noise(n, 20, 40, s+6, .1))
    h = j*(.006+H[id_]*.0012+(A[id_][..., 0]*(fu/cw-.5)+A[id_][..., 1]*(fv/rh-.5))*.0016+rif*.0005+f*.00018)
    c = tint((128, 121, 109), (T[id_], (11, 11, 10)), (m, (6, 6, 5)), (f, (4, 4, 4)), (rif, (2, 2, 2)), (-gum, (26, 26, 26)))*(.42+.58*j[..., None])
    return pack(c, .78+.05*f-.08*m*.5, h, size, 1.0, 40)
def setts(s=120):
    size = 2.4; y, x = np.mgrid[0:n, 0:n]; wx = noise(n, 2, 16, s+8)*.006; wy = noise(n, 2, 16, s+9)*.004; u = (x+.5)/n*size+wx; v = (y+.5)/n*size+wy; rh = .12; r = np.floor(v/rh).astype(int) % 20; cw = .2; uu = (u+(r % 2)*.1) % size; c = np.floor(uu/cw).astype(int); fu = uu-c*cw; fv = v-np.floor(v/rh)*rh; id_ = (r*13+c) % 512; g = rng(s); T = g.standard_normal(512); H = g.standard_normal(512); A = g.standard_normal((512, 2)); C = g.random(512)
    ex = np.minimum(fu, cw-fu); ey = np.minimum(fv, rh-fv); e = np.minimum(ex, ey)-.006+noise(n, 10, 90, s+3)*.0012; dome = np.sqrt(np.clip(smooth(0, .035, e), 0, 1)); f = noise(n, 40, 480, s+1, .4)
    h = dome*(.017+H[id_]*.0025)+(A[id_][..., 0]*(fu/cw-.5)+A[id_][..., 1]*(fv/rh-.5))*.004*dome+f*.0005
    base = np.where((C[id_] > .7)[..., None], np.array([112, 98, 92]), np.where((C[id_] > .35)[..., None], np.array([98, 99, 102]), np.array([118, 114, 106])))/255.
    c = (base+(T[id_]*.035+f*.03)[..., None])*(.3+.7*smooth(.0, .5, dome))[..., None]
    return pack(c, .62+.06*f-.1*dome, h, size, .8, 18)
for nm, (a, b) in dict(asphalt=asphalt(), slabs=slabs(), setts=setts()).items():
    Image.fromarray(a).save(f'{OUT}/{nm}_a.webp', quality=88, method=6, exact=True, alpha_quality=80); Image.fromarray(b).save(f'{OUT}/{nm}_b.webp', quality=90, method=6, exact=True, alpha_quality=80)
# blue-ish noise + large-scale macro variation used by many shaders
q = 256; Image.fromarray((np.clip(np.dstack([noise(q, 1, 6, 1)*.18+.5, noise(q, 4, 24, 2)*.18+.5, noise(q, 16, 100, 3)*.18+.5, rng(5).random((q, q))]), 0, 1)*255).astype(np.uint8)).save(f'{OUT}/noise.png')
# contact sheet
S = Image.new('RGB', (256*6, 256*6))
for i, l in enumerate(L):
    for k in (0, 1): S.paste(Image.fromarray(l[k][..., :3]).resize((256, 256)), ((i % 6)*256, (i//6*2+k)*256))
for i, nm in enumerate(('asphalt', 'slabs', 'setts')):
    for k, x in enumerate('ab'): S.paste(Image.open(f'{OUT}/{nm}_{x}.webp').convert('RGB').resize((256, 256)), (i*512+k*256, 1024))
S.save('/tmp/christmas-in-london/tex.png')
