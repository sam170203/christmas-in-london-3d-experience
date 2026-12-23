"""python3 pack.py  -> public/models/people/{people.json, people.bin, people_main.webp, people_color.webp, people_detail.webp}

Everything that was baked (cache/*.pkl) plus all clips, quantised for download. Format: see README.md"""
import os, sys
os.environ.setdefault('OMP_NUM_THREADS', '2')
import json, gzip, pickle, re, shutil, time, numpy as np, cv2
from PIL import Image
import assemble as AS, build as BD, mocap as M, clips as CL, body, mh, detail
HERE = os.path.dirname(os.path.abspath(__file__)); DEST = os.environ.get('PEOPLE_OUT', os.path.join(HERE, '../../public/models/people')); OUT = os.path.join(BD.SCR, 'staging')      # finished files are checked, then moved to DEST
W, H, HC = 2048, 3072, 1536                                             # main atlas, colour atlas height (covers the top of the main one)
SLOTS = ('none', 'coat', 'scarf', 'trousers', 'hair', 'skin')
CLIP_PROPS = {'photo': {'R': ['phone']}, 'phone': {'R': ['phone']}, 'sell': {}, 'clap': {}, 'drink': {'R': ['cup']}, 'sing': {'L': ['songbook']}, 'violin': {'L': ['violin'], 'R': ['bow']}, 'sax': {'R': ['sax']}}
HANG = ['bag_red', 'bag_kraft', 'present', 'umbrella']
LAYER_NAMES = ['smooth', 'melton', 'tweed', 'knit', 'rib', 'denim', 'leather', 'nylon', 'skin', 'hair', 'fur', 'eye', 'screen', 'brass']


def load():
    ids = re.findall(r'^CAST = \[(.*)\]', open(HERE + '/characters.py').read(), re.M)[0].split(', '); C = []
    for i in ids:
        f = f'{BD.CACHE}/{i}.pkl'
        if os.path.exists(f): C.append(pickle.load(open(f, 'rb')))
        else: print('missing', i)
    return C, pickle.load(open(f'{BD.CACHE}/sheets.pkl', 'rb')), pickle.load(open(f'{BD.CACHE}/props.pkl', 'rb'))


def split(p, white=False):
    """-> (is_colour, vertex tint, tile (h,w,6): rgb or lum^.5, nx, ny, alpha)"""
    A, N = p['A'].astype(np.float32), p['N'].astype(np.float32); rgb = np.clip(A[..., :3], 0, 1); a = A[..., 3]; m = a > .4; q = rgb[m] if m.any() else rgb.reshape(-1, 3); c = q.mean(0) + 1e-5; d = c / np.linalg.norm(c); l = q @ d; res = np.sqrt((((q - l[:, None] * d) ** 2).sum(1)).mean()) / (np.sqrt((q ** 2).sum(1).mean()) + 1e-6)
    ao = np.clip(N[..., 2], 0, 1); free = p['slot'] in (0, 5) or white; colour = free and (p['name'] == 'head' or res > .06)
    if colour: tint = np.ones(3); L = ao; C = rgb
    else: hi = np.percentile(l, 99.5) * 1.02 + 1e-5; tint = np.clip(d * hi, 0, 1); L = np.clip(rgb @ d / hi, 0, 1) * ao; C = None
    if not free or p['name'].startswith('sh_'): L = np.clip(rgb.mean(-1), 0, 1) * ao; tint = np.ones(3); C = None; colour = False
    return colour, tint, C, np.sqrt(L), N[..., :2], a


def layout(items):
    """items: list of dict(p, dens). Finds the largest texel density that fits both regions"""
    lo, hi = .3, 1.4
    def attempt(f, commit=False):
        for reg, y0, hh in ((True, 0, HC), (False, HC, H - HC)):
            I = [i for i in items if i['colour'] == reg]; s = f[0] if reg else f[1]; R = [(max(4, int(round(i['w'] * i['dens'] * s))), max(4, int(round(i['h'] * i['dens'] * s)))) for i in I]
            if max(r[0] for r in R) > W: return False
            pos, h = AS.skyline(R, W)
            if h > hh: yield False; continue
            if commit:
                for i, r, q in zip(I, R, pos): i['size'], i['pos'] = r, (q[0], q[1] + y0)
            yield True
    out = []
    for k in (0, 1):
        a, b = lo, hi
        for _ in range(9):
            m = (a + b) / 2; r = list(attempt([m, m]))
            if r[k]: a = m
            else: b = m
        out.append(a)
    list(attempt(out, True)); return out


def check(d):
    """reads the written files back the way CrowdPack does and stops on anything it could not use"""
    J = json.load(open(d + '/people.json')); raw = gzip.decompress(open(d + '/people.bin', 'rb').read()); assert len(raw) == J['bin']['bytes']; TY = dict(uint8=np.uint8, int8=np.int8, uint16=np.uint16, int16=np.int16, uint32=np.uint32, float32=np.float32)
    def ref(r): assert type(r['offset']) is int and type(r['length']) is int; return np.frombuffer(raw, TY[r['type']], r['length'], r['offset'])
    for k, t in J['textures'].items():
        assert all(type(v) is int and v > 0 for n, v in t.items() if n != 'file'), (k, t); w, h = Image.open(f"{d}/{t['file']}").size
        assert (w, h) == dict(main=(t.get('width'), 4 * t.get('height', 0)), color=(t.get('width'), t.get('height')), detail=(t.get('size', 0) * t.get('layers', 0), 4 * t.get('size', 0)))[k], (k, w, h, t)
    nb = len(J['bones'])
    for m in J['characters'] + J['props']:
        assert 1 <= len(m['lods']) <= 3 and all(b > a for a, b in zip(m['min'], m['max'])), m['id']
        for l in m['lods']:
            n = l['vertices']; i = ref(l['index']); assert len(i) == l['triangles'] * 3 and i.max() < n, m['id']
            for k, c in (('position', 3), ('normal', 3), ('uv', 2), ('skinIndex', 4), ('skinWeight', 4), ('aux', 4), ('tint', 4)): assert l[k]['length'] == n * c, (m['id'], k)
            assert ref(l['skinIndex']).max() < nb and (ref(l['skinWeight']).reshape(-1, 4).astype(int).sum(1) == 255).all(), m['id']; a = ref(l['aux']).reshape(-1, 4); assert a[:, 2].max() < len(J['layers']) and (a[:, 1] & 15).max() < 6
    for a in J['archetypes']:
        assert a['quats']['length'] == a['rows'] * nb * 4 and a['hips']['length'] == a['rows'] * 3 and a['props']['length'] == a['rows'] * 6 and a['joints']['length'] == nb * 3 and sum(c['frames'] for c in a['clips'].values()) == a['rows']
        assert np.isfinite(ref(a['hips'])).all() and np.isfinite(ref(a['props'])).all() and np.isfinite(ref(a['joints'])).all(); assert set(a['clips']) <= set(J['clips']), a['id']
    print('pack checked:', len(J['characters']), 'characters,', len(J['props']), 'props,', len(J['clips']), 'clips')


def clips_ts(J, path):
    """a small table for whoever moves the people; stride = metres per cycle at scale 1"""
    A = J['archetypes']; L = ['/** Written by tools/people/pack.py. Times in seconds, speeds in metres per second and strides in metres per cycle, for a person of scale 1. */', 'export interface ClipFacts { duration: number; walk: boolean; speed: Partial<Record<\'woman\' | \'man\' | \'child\', number>>; stride: Partial<Record<\'woman\' | \'man\' | \'child\', number>>; frames: Partial<Record<\'woman\' | \'man\' | \'child\', number>>; props: { L?: readonly string[]; R?: readonly string[] } }', 'export const CLIPS = {']
    for n, c in J['clips'].items():
        w = c['walk']; g = lambda f: '{ ' + ', '.join(f"{a['id']}: {f(a['clips'][n])}" for a in A if n in a['clips']) + ' }'; p = '{ ' + ', '.join(f"{s}: {json.dumps(v)}" for s, v in c['props'].items()) + ' }' if n in CLIP_PROPS else '{}'
        L.append(f"  {n}: {{ duration: {round(c['duration'], 3)}, walk: {str(w).lower()}, speed: {g(lambda x: round(x['speed'], 3)) if w else '{}'}, stride: {g(lambda x: round(x['speed'] * x['frames'] / J['fps'], 3)) if w else '{}'}, frames: {g(lambda x: x['frames'])}, props: {p} }},")
    L += ['} as const satisfies Record<string, ClipFacts>', 'export type ClipName = keyof typeof CLIPS', '']; s = '\n'.join(L)
    if not os.path.exists(path) or open(path).read() != s: open(path, 'w').write(s)


def main():
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); C, SH, PR = load(); items = []; idx = {}
    def add(p, key, dens, white=False):
        if p['A'] is None: return
        col, tint, rgb, L, N, a = split(p, white); it = dict(key=key, colour=col, tint=tint, rgb=rgb, L=L, N=N, a=a, h=L.shape[0], w=L.shape[1], ppm=p['ppm'], ext=p['ext'], dens=dens); items.append(it); idx[key] = it
    for p in SH['parts']: add(p, ('sheet', p['name']), 1.)
    for k, ps in PR['props'].items():
        for p in ps: add(p, (k, p['name']), .8)
    for c in C:
        for p in c['parts']: d = (1.25 if c['id'] == 'player' else 1.) * (1. if p['name'] != 'head' else 1.); add(p, (c['id'], p['name']), d, p['slot'] and tuple(c['tints'].get(p['slot'], (1, 1, 1))) == (1., 1., 1.))
    f = layout(items); print('texel scale colour %.2f, main %.2f; %d tiles, %d in colour' % (*f, len(items), sum(i['colour'] for i in items)), [i['key'] for i in items if i['colour'] and i['key'][1] not in ('head',)])
    main_ = np.zeros((H, W, 4), np.float32); main_[..., :2] = .5; main_[..., 2] = .6; main_[..., 3] = 1; colr = np.full((HC, W, 3), .4, np.float32)
    for i in items:
        (w, h), (x, y) = i['size'], i['pos']; rs = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA if w < i['w'] else cv2.INTER_LINEAR)
        a = rs(i['a']); main_[y:y + h, x:x + w, :2] = rs(i['N']); main_[y:y + h, x:x + w, 2] = rs(i['L']); main_[y:y + h, x:x + w, 3] = a
        if i['colour']: colr[y:y + h, x:x + w] = rs(i['rgb'])
    # ---- images
    planes = np.concatenate([main_[..., j] for j in range(4)], 0); im = Image.fromarray((np.clip(planes, 0, 1) * 255 + .5).astype(np.uint8), 'L').convert('RGB'); im.save(OUT + '/people_main.webp', quality=int(os.environ.get('Q_MAIN', 91)), method=6)
    Image.fromarray((AS.srgb(colr) * 255 + .5).astype(np.uint8)).save(OUT + '/people_color.webp', quality=93, method=6)
    D = detail.tiles()[:11]; tile_px = D.shape[1]; Image.fromarray((np.clip(np.concatenate([np.concatenate(list(D[..., j]), 1) for j in range(4)], 0), 0, 1) * 255 + .5).astype(np.uint8), 'L').convert('RGB').save(OUT + '/people_detail.webp', quality=88, method=6)
    # ---- meshes
    B = []; pos_ = [0]
    def put(a):
        b = np.ascontiguousarray(a).tobytes(); pad = (-len(b)) % 4; o = pos_[0]; B.append(b + b'\0' * pad); pos_[0] += len(b) + pad; return dict(offset=o, length=int(a.size), type=a.dtype.name)
    def shuffle(a):  # byte planes compress far better
        return a
    def mesh(parts, owner, bone_shift=None):
        lods = []; lo = np.min([p['v'].min(0) for p in parts], 0); hi = np.max([p['v'].max(0) for p in parts], 0)
        for l in range(3):
            V = [[] for _ in range(7)]; F = []; n = 0
            for p in parts:
                fc, nr = p['lods'][l]
                if not len(fc): continue
                key = (owner, p['name']) if p['share'] is None else ((owner, p['share']) if (owner, p['share']) in idx else ('sheet', p['share'])); it = idx[key]; u, inv = np.unique(fc, return_inverse=True); sc = np.array(it['size']) / [it['w'], it['h']]
                uv = (((p['uv'][u] - it['ext']) * it['ppm'] + 3) * sc + it['pos']) / [W, H]; wt = p['W'][u]; o = np.argsort(-wt, 1)[:, :4]; ww = np.take_along_axis(wt, o, 1); ww /= ww.sum(1, keepdims=True); wi = np.floor(ww * 255).astype(int); wi[:, 0] += 255 - wi.sum(1); o = np.where(wi > 0, o, o[:, :1])
                tile = detail.TILE[p['layer']]; rep = W / (it['ppm'] * sc[0]) / tile; card = (p['alpha'] and p['share'] is not None) or p['name'].startswith('scarf'); flags = (1 if it['colour'] else 0) | (2 if card else 0) | (4 if p['alpha'] else 0); nn = nr[u]; nn = nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9); T = np.ones(3) if p['tint'] is None else np.array(p['tint'], float); T = np.clip(T * it['tint'], 0, 1)
                m = len(u); V[0].append(np.round((p['v'][u] - lo) / (hi - lo) * 65535).astype(np.uint16)); V[1].append(np.round(nn * 127).astype(np.int8)); V[2].append(np.round(np.clip(uv, 0, 1) * 65535).astype(np.uint16)); V[3].append(o.astype(np.uint8)); V[4].append(wi.astype(np.uint8)); V[5].append(np.stack([np.round(np.clip(p['vao'][u], 0, 1) * 255), np.full(m, p['slot'] | flags << 4), np.full(m, p['layer']), np.full(m, np.clip(round(rep), 1, 255))], 1).astype(np.uint8)); V[6].append(np.round(np.concatenate([np.tile(np.sqrt(T), (m, 1)), np.full((m, 1), min(p['fuzz'], 1.))], 1) * 255).astype(np.uint8)); F.append(inv.reshape(fc.shape) + n); n += m
            if not F: continue
            a = [np.concatenate(x) for x in V]; i = np.concatenate(F).astype(np.uint16 if n < 65536 else np.uint32)
            from meshopt_order import order
            i, perm = order(i, n); a = [x[perm] for x in a]
            nm = ('position', 'normal', 'uv', 'skinIndex', 'skinWeight', 'aux', 'tint'); lods.append(dict(vertices=n, triangles=len(i) , index=put(i.ravel()), **{k: put(x) for k, x in zip(nm, a)}))
        return dict(min=[round(float(x), 5) for x in lo], max=[round(float(x), 5) for x in hi], lods=lods)
    chars = []
    for c in C:
        m = mesh(c['parts'], c['id']); sl = sorted({p['slot'] for p in c['parts'] if p['slot']}); t = {SLOTS[s]: [round(float(x), 4) for x in c['tints'][s]] for s in sl if s != 5}
        base = {'scarf': [1, 1, 1]}; chars.append(dict(id=c['id'], label=c['label'], archetype=c['arch'], tints=t, recolour=[k for k, v in t.items() if tuple(v) != (1., 1., 1.)], height=round(float(m['max'][1]), 3), **m)); print(c['id'], [(l['vertices'], l['triangles']) for l in m['lods']], 'tints', t.keys())
    props = []
    for k, ps in PR['props'].items():
        for p in ps: p['W'] = np.eye(mh.NB, dtype=np.float32)[np.full(len(p['v']), mh.BI['PropL'])]
        props.append(dict(id=k, hang=k in HANG, **mesh(ps, k)))
    mesh_bytes = pos_[0]
    # ---- animation
    arch = []; clip_meta = {}
    for a in ('woman', 'man', 'child'):
        A = body.archetype(a); r = M.Rig(A['H'], A['T'], A['lift']); S = CL.make(r, a, CL.KID if a == 'child' else None); rows = 0; cl = {}; Q, Hp, Pp = [], [], []
        for n, o in S.items():
            P = o.pos(); R = o.R.copy(); pr = np.zeros((o.n, 6), np.float32)
            for j, s in enumerate('LR'): Rp, pp = o.prop[s]; R[:, mh.BI['Prop' + s]] = Rp; pr[:, j * 3:j * 3 + 3] = pp
            q = M.Rot.from_matrix(R.reshape(-1, 3, 3)).as_quat().reshape(o.n, mh.NB, 4)
            q *= np.where(q[:1, :, 3:] < 0, -1, 1)
            for t in range(1, o.n): q[t] *= np.where((q[t] * q[t - 1]).sum(-1, keepdims=True) < 0, -1, 1)
            Q.append(q); Hp.append(o.hip); Pp.append(pr); cl[n] = dict(start=rows, frames=o.n, speed=round(float(o.v), 4), **({'skirt': np.round(o.skirt, 4).ravel().tolist()} if hasattr(o, 'skirt') else {})); rows += o.n
            clip_meta.setdefault(n, dict(duration=round(o.n / M.FPS, 4), loop=True, walk=n in CL.WALKS, props=CLIP_PROPS.get(n, {'L': HANG, 'R': HANG})))
        q = np.round(np.concatenate(Q) * 32767).astype(np.int16); q = np.diff(q.reshape(rows, -1), axis=0, prepend=np.zeros((1, mh.NB * 4), np.int16)).astype(np.int16).T                       # channel major, delta over time
        arch.append(dict(id=a, rows=rows, clips=cl, joints=put(A['H'].astype(np.float32).ravel()), quats=put(q.ravel()), hips=put(np.concatenate(Hp).astype(np.float32).T.ravel()), props=put(np.concatenate(Pp).astype(np.float32).T.ravel()))); print(a, rows, 'frames')
    rough = [AS.ROUGH[i] for i in range(14)]
    J = dict(version=1, fps=M.FPS, bones=mh.BNAME, parents=mh.PARENT.tolist(), slots=SLOTS, layers=[dict(name=n, roughness=rough[i], metalness=.9 if n == 'brass' else 0, emissive=1. if n == 'screen' else 0) for i, n in enumerate(LAYER_NAMES)],
             textures=dict(main=dict(file='people_main.webp', width=W, height=H), color=dict(file='people_color.webp', width=W, height=HC), detail=dict(file='people_detail.webp', size=int(tile_px), layers=len(D))), seatHeight=CL.SEAT, clips=clip_meta, archetypes=arch, characters=chars, props=props)
    raw = b''.join(B); gz = gzip.compress(raw, 9, mtime=0); open(OUT + '/people.bin', 'wb').write(gz); J['bin'] = dict(file='people.bin', bytes=len(raw), compressed='gzip'); open(OUT + '/people.json', 'w').write(json.dumps(J, separators=(',', ':')))
    check(OUT); clips_ts(J, os.environ.get('PEOPLE_CLIPS_TS', os.path.join(HERE, '../../src/systems/crowd/clips.ts'))); os.makedirs(DEST, exist_ok=True)
    for f_ in sorted(os.listdir(OUT), key=lambda n: n.endswith('.json')): shutil.copy(f'{OUT}/{f_}', f'{DEST}/{f_}.tmp'); os.replace(f'{DEST}/{f_}.tmp', f'{DEST}/{f_}')
    print('mesh %.2f MB, anim %.2f MB raw, gz %.2f MB' % (mesh_bytes / 1e6, (len(raw) - mesh_bytes) / 1e6, len(gz) / 1e6)); tot = 0
    for f_ in sorted(os.listdir(OUT)): z = os.path.getsize(f'{OUT}/{f_}'); tot += z; print(f'  {f_} {z / 1e6:.2f} MB')
    gpu = (W * H * 4 + W * HC * 4) * 4 / 3 + 256 * 256 * 14 * 4 * 4 / 3 + 315 * (max(a['rows'] for a in arch) + 40) * 8; print('download %.2f MB, GPU textures %.1f MB, %.0fs' % (tot / 1e6, gpu / 1e6, time.time() - t0))


if __name__ == '__main__': main()
