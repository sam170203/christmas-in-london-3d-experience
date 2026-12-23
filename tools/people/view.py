"""look at cached builds: python3 view.py sheet out.png id[,id..] | python3 view.py clip out.png id clip[,clip..] [n frames] [yaw]"""
import os, sys
os.environ.setdefault('OMP_NUM_THREADS', '1')
import pickle, numpy as np
from types import SimpleNamespace as NS
from PIL import Image
import assemble as AS, quick as Q, build as BD, mocap as M, body, mh


class P_(NS):
    def extent(s): return s.ext, None


def load(i, k=None):
    d = pickle.load(open(f'{BD.CACHE}/{i}.pkl', 'rb')); ps = d['parts'] if k is None else d['props'][k]; out = []; by = {}
    for p in ps:
        part = P_(**{q: p[q] for q in ('name', 'v', 'W', 'uv', 'slot', 'layer', 'alpha', 'two', 'fuzz', 'tint', 'share', 'ext')}); by[p['name']] = part; out.append(dict(part=part, lods=p['lods'], A=None if p['A'] is None else p['A'].astype(np.float32), N=None if p['N'] is None else p['N'].astype(np.float32), ppm=p['ppm'], vao=p['vao']))
    d['B'] = out; d['by'] = by; return d


SHT = None


def ready(i):
    """character with textures resolved; returns (dict, atlas)"""
    global SHT
    if SHT is None: SHT = load('sheets')
    d = load(i); sh = SHT['by']
    for b in d['B']:
        n = b['part'].share
        if n is not None: b['part'].share = d['by'].get(n) or sh[n]
    return d, AS.atlas([SHT['B'], d['B']], 1024)


def rig(arch): A = body.archetype(arch); return M.Rig(A['H'], A['T'], A['lift'])


def posed(o, frames, yaws):
    S = M.skin(o)
    def f(P, u, v, nn, i):
        m = np.einsum('vb,bij->vij', P.W[u], S[frames[i]]); return np.einsum('vij,vj->vi', m[..., :3], v) + m[..., 3], M.unit(np.einsum('vij,vj->vi', m[..., :3], nn))
    return f


def clip_strip(i, names, path, n=8, yaw=0, lod=1, size=(190, 330), props=True, frames=None, zoom=1., ty=.5):
    import clips
    d, tx = ready(i); r = rig(d['arch']); C = clips.make(r, d['arch'], names); rows = []; h = d['h']; PR = None; PM = {'photo': dict(R='phone'), 'phone': dict(R='phone'), 'drink': dict(R='cup'), 'sing': dict(L='songbook'), 'violin': dict(L='violin', R='bow'), 'sax': dict(R='sax'), 'walk_bags': dict(L='bag_red', R='bag_kraft')}
    for nme in names:
        o = C[nme]; fr = np.linspace(0, o.n, n, endpoint=False).astype(int) if frames is None else frames; B = d['B']
        if props and nme in PM and os.path.exists(f'{BD.CACHE}/props.pkl'):
            ex = []
            for s, k in PM[nme].items():
                q = load('props', k)['B']
                for b in q:
                    if b['part'].share: b['part'].share = [x['part'] for x in q if x['part'].name == b['part'].share][0]
                    b['part'].v = b['part'].v + r.H[mh.BI['Prop' + s]]; b['part'].W = np.eye(mh.NB)[np.full(len(b['part'].v), mh.BI['Prop' + s])]
                ex += q
            # props carry their own origin: undo the wrist offset used by skin()
            B = d['B'] + ex; tx = AS.atlas([SHT['B'], B], 1024)
        ex_y = yaw if np.isscalar(yaw) else 0; f = f'{path}.{nme}.png'
        Q.shoot(B, d['tints'], f, views=tuple((ex_y, lod) for _ in fr), size=(size[0] * len(fr), size[1]), fov=2 * np.degrees(np.arctan(h * 1.12 / 2 / 6.5)) / zoom, eye=(0, h * (ty + .02), 6.5), target=(0, h * ty, 0), spacing=h * 1.12 / zoom * size[0] / size[1], tex=tx, pose=posed(o, fr, None), aa=2); rows.append(Image.open(f)); os.remove(f)
    W = max(r_.width for r_ in rows); o = Image.new('RGB', (W, sum(r_.height for r_ in rows))); y = 0
    for r_ in rows: o.paste(r_, (0, y)); y += r_.height
    o.save(path)


def sheet(ids, path, rows=None, scale=.55):
    I = []
    for i in ids:
        d, tx = ready(i); h = d['h']; a, b = f'{path}.a.png', f'{path}.b.png'
        Q.shoot(d['B'], d['tints'], a, views=((-28, 0), (90, 0), (180, 0), (20, 1), (20, 2)), size=(1100, 560), fov=23, eye=(0, h * .62, 4.9 * h / 1.66), target=(0, h * .5, 0), spacing=.84 * h / 1.66, tex=tx, aa=1 if len(ids) > 3 else 2)
        Q.shoot(d['B'], d['tints'], b, views=((0, 0), (-42, 0)), size=(840, 560), fov=8.6 * h / 1.66, eye=(0, h * .945, 3.8), target=(0, h * .915, 0), spacing=.40 * h / 1.66, tex=tx, ground=False); A, B = Image.open(a), Image.open(b); o = Image.new('RGB', (A.width + B.width, 560)); o.paste(A, (0, 0)); o.paste(B, (A.width, 0)); I.append(o)
    c = 1; o = Image.new('RGB', (I[0].width, 560 * len(I)))
    for k, im in enumerate(I): o.paste(im, (0, 560 * k))
    o.save(path); os.remove(a); os.remove(b)


if __name__ == '__main__':
    m, path, ids = sys.argv[1:4]
    if m == 'sheet': sheet(ids.split(','), path)
    else: clip_strip(ids, sys.argv[4].split(','), path, int(sys.argv[5]) if len(sys.argv) > 5 else 8, float(sys.argv[6]) if len(sys.argv) > 6 else 0)
