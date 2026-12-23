"""python3 build.py [ids|all] [--ppm 200] [--jobs 2]  -> dresses and bakes characters into $PEOPLE_SCRATCH/cache/<id>.pkl"""
import os, sys
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ.setdefault(k, '1')
os.environ.setdefault('NUMBA_NUM_THREADS', '1')
import pickle, time, argparse, traceback
import numpy as np
SCR = os.environ.get('PEOPLE_SCRATCH', '/tmp/christmas-in-london/people'); CACHE = SCR + '/cache'


def slim(b):
    """keep only what the pack needs"""
    P = b['part']; return dict(name=P.name, v=P.v.astype(np.float32), W=P.W.astype(np.float32), uv=P.uv.astype(np.float32), slot=P.slot, layer=P.layer, alpha=P.alpha, two=P.two, fuzz=P.fuzz, tint=P.tint, share=None if P.share is None else P.share.name, ext=P.extent()[0],
                                 lods=[(f.astype(np.int32), n.astype(np.float32)) for f, n in b['lods']], A=None if b['A'] is None else b['A'].astype(np.float16), N=None if b['N'] is None else b['N'].astype(np.float16), ppm=b['ppm'], vao=b['vao'].astype(np.float32))


def one(a):
    i, ppm = a; t = time.time()
    try:
        import characters as CH, assemble as AS
        if i == 'sheets': B = AS.build(list(CH.SH.values()), ppm=ppm, rays=0, verbose=False); o = dict(id=i, parts=[slim(b) for b in B])
        elif i == 'props':
            import props as PR
            o = dict(id=i, props={k: [slim(b) for b in AS.build(q, ppm=ppm * 1.6, rays=20, verbose=False)] for k, q in PR.all_props().items()}); B = []
        else:
            c = getattr(CH, i)(); td = time.time() - t; B = AS.build(c.P, ppm=ppm, rays=20, verbose=False)
            o = dict(id=i, arch=c.arch, label=c.label, tints=c.tints, scale=c.scale, h=c.fr.h, parts=[slim(b) for b in B])
        os.makedirs(CACHE, exist_ok=True); pickle.dump(o, open(f'{CACHE}/{i}.tmp', 'wb')); os.replace(f'{CACHE}/{i}.tmp', f'{CACHE}/{i}.pkl')
        return f'{i}: {time.time() - t:.0f}s tris {[sum(len(b["lods"][l][0]) for b in B) for l in range(3)]}'
    except Exception: return f'{i}: FAILED\n' + traceback.format_exc()[-1500:]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='?', default='all'); ap.add_argument('--ppm', type=float, default=200); ap.add_argument('--jobs', type=int, default=2); a = ap.parse_args()
    import re; allc = re.findall(r'^CAST = \[(.*)\]', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'characters.py')).read(), re.M)[0].split(', ')
    ids = ['sheets', 'props'] + allc if a.ids == 'all' else a.ids.split(',')
    from multiprocessing import get_context
    with get_context('spawn').Pool(a.jobs, maxtasksperchild=4) as p:
        for r in p.imap_unordered(one, [(i, a.ppm) for i in ids]): print(r, flush=True)
