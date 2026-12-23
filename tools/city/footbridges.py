"""Hungerford's two footbridges are models standing high over the river: take the flat pavement out from under them and
let the water run through, on the ground mesh and in the map's river outline. It only touches what is near the bridge,
so it can be run again safely.

python3 tools/city/footbridges.py   (after prepare.py)
"""
import gzip, json, math
import numpy as np, mapbox_earcut as earcut
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
F = 'public/data/ground.bin.gz'
raw = gzip.open(F, 'rb').read(); n = int(np.frombuffer(raw[:4], np.uint32)[0]); head = json.loads(raw[4:4+n]); blob = raw[4+n:]
mesh = {k: (np.frombuffer(blob, np.float32, h['v'][1]*2, h['v'][0]).reshape(-1, 2), np.frombuffer(blob, np.uint32, h['i'][1], h['i'][0]).reshape(-1, 3)) for k, h in head.items()}
C, YAW = (1000., 429.), -0.45902
c, s = math.cos(YAW), math.sin(YAW)
W = lambda x, z: (C[0]+x*c+z*s, C[1]-x*s+z*c)
strips = [Polygon([W(-127, z-2.7), W(146, z-2.7), W(146, z+2.7), W(-127, z+2.7)]) for z in (-24.5, 24.5)]; S = unary_union(strips); near = S.buffer(1)
parts = lambda g: [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > 0.02]
def tri(g, cell=70):
    V, I, k = [], [], 0; x0, y0, x1, y1 = g.bounds
    for i in range(int(x0//cell), int(x1//cell)+1):
        for j in range(int(y0//cell), int(y1//cell)+1):
            for p in parts(g.intersection(box(i*cell, j*cell, (i+1)*cell, (j+1)*cell))):
                rs = [np.array(r.coords[:-1]) for r in [p.exterior, *p.interiors]]; v = np.concatenate(rs); e = np.cumsum([len(r) for r in rs]).astype(np.uint32)
                V.append(v); I.append(np.asarray(earcut.triangulate_float64(v, e), np.uint32)+k); k += len(v)
    v = np.concatenate(V).astype(np.float32); t = np.concatenate(I).reshape(-1, 3); a, b, q = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    up = (b[:, 0]-a[:, 0])*(q[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(q[:, 0]-a[:, 0]) > 0; t[up] = t[up][:, ::-1]; return v, t
river = unary_union([Polygon(mesh['river'][0][t]).buffer(0.01) for t in mesh['river'][1] if Polygon(mesh['river'][0][t]).distance(S) < 6])
for k in ('road', 'pave', 'setts', 'grass'):
    v, t = mesh[k]; hit = np.array([near.intersects(Polygon(v[q])) for q in t]) if len(t) else np.zeros(0, bool)
    if not hit.any(): continue
    left = unary_union([Polygon(v[q]).buffer(0.002) for q in t[hit]]).difference(S); nv, nt = tri(left) if not left.is_empty and left.area > 0.05 else (np.zeros((0, 2), np.float32), np.zeros((0, 3), np.uint32))
    print(k, 'triangles near the bridge', int(hit.sum()), '->', len(nt)); mesh[k] = (np.concatenate([v, nv]), np.concatenate([t[~hit], nt+len(v)]).astype(np.uint32))
gap = S.buffer(0.2).difference(river)
if gap.area > 20:
    v, t = mesh['river']; nv, nt = tri(gap, 60); mesh['river'] = (np.concatenate([v, nv]), np.concatenate([t, nt+len(v)]).astype(np.uint32)); print('water added', round(gap.area), 'm2')
out, h2 = b'', {}
for k, (v, t) in mesh.items(): v = v.astype(np.float32); t = t.reshape(-1).astype(np.uint32); h2[k] = dict(v=[len(out), len(v)], i=[len(out)+v.nbytes, len(t)]); out += v.tobytes()+t.tobytes()
hj = json.dumps(h2).encode(); hj += b' '*((4-len(hj) % 4) % 4)
with gzip.open(F, 'wb', 9) as f: f.write(np.uint32(len(hj)).tobytes()+hj+out)
# the map: one river from bank to bank (the rails of the footbridges are walls of their own, see src/world/bridges.ts)
M = 'public/data/city.json'; city = json.load(open(M)); ring = lambda r: Polygon([(r[k]/100, r[k+1]/100) for k in range(0, len(r), 2)])
side = [r for r in city['river'] if ring(r).distance(S) < 6]; rest = [r for r in city['river'] if ring(r).distance(S) >= 6]
if len(side) > 1:
    ccw = ring(side[0]).exterior.is_ccw; u = unary_union([ring(r) for r in side]); u = unary_union([u, u.buffer(4, join_style=2).buffer(-4, join_style=2).intersection(S.buffer(4))]).buffer(0.02, join_style=2).buffer(-0.02, join_style=2).simplify(0.03)
    for p in parts(u):
        q = list(p.exterior.coords)[:-1]; q = q if p.exterior.is_ccw == ccw else q[::-1]; rest.append([round(v*100) for xy in q for v in xy]); assert not p.interiors, 'a hole in the river'
    print('river outlines', len(city['river']), '->', len(rest)); city['river'] = rest; json.dump(city, open(M, 'w'), separators=(',', ':'), ensure_ascii=False)
