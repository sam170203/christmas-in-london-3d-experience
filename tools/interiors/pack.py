"""Grade the finished renders and write the layer strips the game loads.   python3 pack.py
   public/textures/windows/  windows.<n>.webp  windows.<n>.d.webp  windows.<n>.b.webp  windows.json   (and rooms.*)
   the same with .lo. in the name at half size
Works from the linear .npy files, so exposure, glow and saturation in the sets can be changed without rendering again."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import core, post
from sets import registry

S = f'{core.SCRATCH}/final'
KIND = dict(window=dict(name='windows', size=[3.2, 2.6], depth=2.4, box=[2.4, 2.36, .16, .28], drop=.10, layer=[768, 624], per=13, q=90),
            room=dict(name='rooms', size=[1.2, 2.0], depth=3.0, box=[3.0, 2.95, .14, .06], drop=.30, layer=[384, 640], per=12, q=90))


def strip(ims):
    w, h = ims[0].size
    o = Image.new('RGB', (w, h * len(ims)))
    for i, m in enumerate(ims):
        o.paste(m, (0, i * h))
    return o


def done(i):
    return all(os.path.exists(f'{S}/{i}{x}') for x in ('.d.png', '.npy', '.b.npy', '.json'))


for kind, K in KIND.items():
    OUT = f"{core.REPO}/public/textures/windows"
    ids = [i for i in sorted(registry.SETS) if registry.SETS[i]['kind'] == kind and done(i)]
    if not ids:
        continue
    os.makedirs(OUT, exist_ok=True)
    W, H = K['layer']
    C, D, B, L = [], [], [], []
    for n, i in enumerate(ids):
        w = registry.SETS[i]
        a = [np.load(f'{S}/{i}{x}.npy').astype(np.float32) for x in ('', '.b')]
        k = dict(exposure=w.get('exposure', 1.0), glow_amt=w.get('glow', .10), sat=w.get('sat', 1.0))
        sc = a[0].shape[1] / w['spec']['rx']
        img, white, avg = post.finish(a[0], scale=sc, white=w.get('white'), **k)
        bk, _, _ = post.finish(a[1], scale=sc * .5, white=white, **k)
        C.append(Image.fromarray(img).resize((W, H), Image.LANCZOS))
        B.append(Image.fromarray(bk).resize((W // 2, H // 2), Image.LANCZOS))
        D.append(Image.open(f'{S}/{i}.d.png').convert('RGB').resize((W, H), Image.NEAREST))
        px = np.asarray(C[-1], np.float32) / 255
        lin = np.where(px <= .04045, px / 12.92, ((px + .055) / 1.055) ** 2.4).mean((0, 1))
        lum = float(lin @ [.2126, .7152, .0722])
        # even the sets out towards a mean luminance of 0.16, without flattening their differences
        gain = float(np.clip((.16 / lum) ** .75, .8, 3.0)) * (1 if kind == 'window' else .7)
        e = dict(id=i, layer=n, theme=w['theme'], tags=w['tags'], gain=round(gain, 3), avg=[round(float(x), 4) for x in lin])
        if kind == 'window':
            e.update(names=w['names'], fascia=w['fascia'])
        L.append(e)
    for f in [f for f in os.listdir(OUT) if f.startswith(K['name'] + '.')]:
        os.remove(f'{OUT}/{f}')
    files, p = [], K['per']
    for c in range(0, len(ids), p):
        f = f"{K['name']}.{c // p}"
        strip(C[c:c + p]).save(f'{OUT}/{f}.webp', quality=K['q'], method=6)
        strip(B[c:c + p]).save(f'{OUT}/{f}.b.webp', quality=76, method=6)
        strip(D[c:c + p]).save(f'{OUT}/{f}.d.webp', lossless=True, quality=100, method=6, exact=True)
        half = lambda A, m: strip([x.resize((x.width // 2, x.height // 2), m) for x in A[c:c + p]])
        g = f"{K['name']}.lo.{c // p}"
        half(C, Image.LANCZOS).save(f'{OUT}/{g}.webp', quality=86, method=6)
        half(B, Image.LANCZOS).save(f'{OUT}/{g}.b.webp', quality=76, method=6)
        half(D, Image.NEAREST).save(f'{OUT}/{g}.d.webp', lossless=True, quality=100, method=6, exact=True)
        files.append(dict(first=c, count=len(C[c:c + p]), colour=f + '.webp', depth=f + '.d.webp', backdrop=f + '.b.webp', lo=dict(colour=g + '.webp', depth=g + '.d.webp', backdrop=g + '.b.webp')))
    json.dump(dict(size=K['size'], depth=K['depth'], box=K['box'], drop=K['drop'], layer=[W, H], backdropLayer=[W // 2, H // 2], layers=len(ids), files=files, items=L), open(f"{OUT}/{K['name']}.json", 'w'), indent=1)
    print(K['name'], len(ids), sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT) if f.startswith(K['name'] + '.')) // 1024, 'KB')
