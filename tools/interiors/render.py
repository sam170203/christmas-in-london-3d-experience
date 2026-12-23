"""Render window dioramas / rooms.
  python3 render.py win_01 win_02          quick preview  -> $SCRATCH/prev/<id>.png
  python3 render.py --final win_01         full quality   -> $SCRATCH/final/<id>.{png,d.png,json}   (pack.py then writes public/)
"""
import argparse, json, os, resource, sys, time, traceback
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import core, post
from sets import registry

ap = argparse.ArgumentParser()
ap.add_argument('ids', nargs='*')
ap.add_argument('--final', action='store_true')
ap.add_argument('--all', action='store_true')
ap.add_argument('--scale', type=float, default=None)
ap.add_argument('--samples', type=int, default=None)
ap.add_argument('--threads', type=int, default=2)
ap.add_argument('--crop', default=None)
ap.add_argument('--depth-only', action='store_true')
ap.add_argument('--nodepth', action='store_true')
ap.add_argument('--skip-done', action='store_true')
a = ap.parse_args()
sc = a.scale or (1.0 if a.final else .5)
sp = a.samples or (110 if a.final else 28)
S = core.SCRATCH
for d in ('prev', 'final', 'exr'):
    os.makedirs(f'{S}/{d}', exist_ok=True)
ids = list(registry.SETS) if a.all else a.ids
for i in ids:
    w = registry.SETS[i]
    if a.skip_done and os.path.exists(f'{S}/final/{i}.json'):
        continue
    t0 = time.time()
    try:
        core.reset(seed=sum(map(ord, i)))
        core.SPEC.__dict__.update(w['spec'])
        w['fn']()
        core.bake_modifiers()
        t1 = time.time()
        m1 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
        if a.depth_only:
            d, rear = [core.render_depth(f'{S}/exr/{i}_{os.getpid()}_d.exr', core.SPEC, sc, a.threads, rear=r) for r in (False, True)]
            Image.fromarray(post.pack_depth(post.depth8(d), core.SPEC.w, core.SPEC.depth, rear=rear)).save(f'{S}/final/{i}.d.png')
            print('DEPTH', i, f'{time.time() - t0:.0f}s', flush=True)
            continue
        lin = core.render_color(f'{S}/exr/{i}_{os.getpid()}.exr', core.SPEC, sp, sc, a.threads)
        t2 = time.time()
        img, white, avg = post.finish(lin, w.get('exposure', 1.0), w.get('glow', .10), scale=sc, sat=w.get('sat', 1.0), white=w.get('white'))
        out = f'{S}/final' if a.final else f'{S}/prev'
        Image.fromarray(img).save(f'{out}/{i}.png')
        if a.final:
            np.save(f'{out}/{i}.npy', np.minimum(lin, 6e4).astype(np.float16))
        if not a.nodepth:
            d = post.depth8(core.render_depth(f'{S}/exr/{i}_{os.getpid()}_d.exr', core.SPEC, sc, a.threads))
            rear = core.render_depth(f'{S}/exr/{i}_{os.getpid()}_d.exr', core.SPEC, sc, a.threads, rear=True)
            bl = core.render_back(f'{S}/exr/{i}_{os.getpid()}_b.exr', core.SPEC, max(24, sp // 2), sc * .5, a.threads)
            bi, _, _ = post.finish(bl, w.get('exposure', 1.0), w.get('glow', .10), scale=sc * .5, sat=w.get('sat', 1.0), white=white)
            Image.fromarray(bi).save(f'{out}/{i}.b.png')
            if a.final:
                np.save(f'{out}/{i}.b.npy', np.minimum(bl, 6e4).astype(np.float16))
            Image.fromarray(post.pack_depth(d, core.SPEC.w, core.SPEC.depth, rear=rear)).save(f'{out}/{i}.d.png')
        json.dump(dict(id=i, white=white, avg=[float(x) for x in avg]), open(f'{out}/{i}.json', 'w'))
        for x in ('', '_d', '_b'):
            try:
                os.remove(f'{S}/exr/{i}_{os.getpid()}{x}.exr')
            except OSError:
                pass
        print(f'DONE {i} build {t1 - t0:.0f}s render {t2 - t1:.0f}s mem {m1}/{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}MB white {white:.2f} avg {avg.round(3)}', flush=True)
    except Exception:
        print('FAIL', i)
        traceback.print_exc()
