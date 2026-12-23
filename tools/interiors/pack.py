"""Grade the finished renders and write public/textures/windows/.   python3 pack.py [ids...]   (no ids: everything rendered)
Re-reads the linear .npy files, so exposure, glow and saturation in the sets can be changed without rendering again."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import core, post
from sets import registry

S, OUT = f'{core.SCRATCH}/final', f'{core.REPO}/public/textures/windows'
os.makedirs(OUT, exist_ok=True)
BOX = dict(window=dict(size=[3.2, 2.6], box=[2.4, 2.36, .16, .28], drop=.10, px=[1024, 832]),
           room=dict(size=[1.2, 2.0], box=[3.0, 2.95, .14, .06], drop=.30, px=[384, 640]))
Q = dict(window=(80, 74, 76, 70), room=(78, 72, 74, 68))


def webp(im, name, q=None):
    p = f'{OUT}/{name}.webp'
    im.save(p, method=6, **(dict(quality=q) if q else dict(lossless=True, quality=100, exact=True)))
    return os.path.getsize(p)


ids = sys.argv[1:] or [i for i in registry.SETS if os.path.exists(f'{S}/{i}.d.png')]
for i in ids:
    w = registry.SETS[i]
    a = [np.load(f'{S}/{i}{x}.npy').astype(np.float32) for x in ('', '.b')]
    k = dict(exposure=w.get('exposure', 1.0), glow_amt=w.get('glow', .10), sat=w.get('sat', 1.0))
    sc = a[0].shape[1] / w['spec']['rx']
    img, white, avg = post.finish(a[0], scale=sc, white=w.get('white'), **k)
    bk, _, _ = post.finish(a[1], scale=sc * .5, white=white, **k)
    im, bk, d = Image.fromarray(img), Image.fromarray(bk), Image.open(f'{S}/{i}.d.png')
    q = Q[w['kind']]
    n = webp(im, i, q[0]) + webp(bk, i + '.b', q[1]) + webp(d, i + '.d')
    hs = (im.width // 2, im.height // 2)
    n2 = webp(im.resize(hs, Image.LANCZOS), i + '.half', q[2]) + webp(bk.resize((hs[0] // 2, hs[1] // 2), Image.LANCZOS), i + '.half.b', q[3]) + webp(d.resize(hs, Image.NEAREST), i + '.half.d')
    json.dump(dict(id=i, white=white, avg=[float(x) for x in avg]), open(f'{S}/{i}.json', 'w'))
    print(i, f'{n // 1024}+{n2 // 1024} KB  white {white:.2f}')

out = dict(version=1, encoding='colour sRGB; depth linear', kinds=BOX, windows=[], rooms=[])
for i, w in registry.SETS.items():
    if not os.path.exists(f'{OUT}/{i}.webp'):
        continue
    j = json.load(open(f'{S}/{i}.json'))
    avg = np.array(j['avg'])
    lum = float(avg @ [.2126, .7152, .0722])
    rel = avg / j['white']                       # mean of the texture in linear light, before `intensity`
    # even out the sets: mean luminance 0.16 +- a little, never more than x3 the texture
    inten = float(np.clip(.16 / (lum / j['white']) ** .75 / .16 ** .25, .8, 3.0)) * (1 if w['kind'] == 'window' else .6)
    e = dict(id=i, theme=w['theme'], tags=w['tags'], intensity=round(inten, 3), avg=[round(float(x), 4) for x in rel])
    if w['kind'] == 'window':
        e.update(names=w['names'], fascia=w['fascia'])
    out['windows' if w['kind'] == 'window' else 'rooms'].append(e)
for k in ('windows', 'rooms'):
    out[k].sort(key=lambda e: e['id'])
json.dump(out, open(f'{OUT}/windows.json', 'w'), indent=1)
print(len(out['windows']), 'windows', len(out['rooms']), 'rooms', sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)) // 1024, 'KB in all')
