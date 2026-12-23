"""Turns raw Overture/OSM rows into the compact city description used by the runtime.

in : <osm>/ov_*.json   (see fetch.py)
out: public/data/city.json, public/data/ground.bin.gz, tools/city/.cache/*.json (debug)
Local frame: metres, x east, z south, origin at Eros (Piccadilly Circus).
"""
import json, math, sys, os, gzip, hashlib, collections, random
import numpy as np
import mapbox_earcut as earcut
from shapely.geometry import Polygon, MultiPolygon, LineString, MultiLineString, Point, box, shape
import warnings; warnings.filterwarnings('ignore', category=DeprecationWarning)
from shapely.ops import unary_union, linemerge, transform
from shapely.strtree import STRtree
from shapely import prepared, affinity
from shapely.validation import make_valid

OSM = sys.argv[1]; OUT = os.path.join(os.path.dirname(__file__), '../../public/data')
LON0, LAT0, KX, KY = -0.13470, 51.51005, 69287.0, 111240.0
CUT = 1760.0                     # everything east of this comes from the Tower Bridge block
SHIFT = (-1950.0, 290.0)         # (east, north) applied to that block
def loc(c): return ((c[0]-LON0)*KX, (c[1]-LAT0)*KY)     # x east, y NORTH while in python
WEST = box(-900, -1250, CUT, 950); EAST = box(CUT, -760, 2560, 480)

def geom(row):
    g = transform(lambda x, y, z=None: ((np.asarray(x)-LON0)*KX, (np.asarray(y)-LAT0)*KY), shape(row['geometry']))
    return g
def parts(g, kind=('Polygon',)):
    if g.is_empty: return []
    if g.geom_type in kind: return [g]
    if hasattr(g, 'geoms'): return [p for q in g.geoms for p in parts(q, kind)]
    return []
def place(g):
    """split a geometry between the real west part and the shifted east part"""
    out = []
    w = g.intersection(WEST) if g.intersects(WEST) else None
    if w is not None and not w.is_empty: out.append(w)
    e = affinity.translate(g, *SHIFT)
    if e.intersects(EAST):
        e = e.intersection(EAST)
        if not e.is_empty: out.append(e)
    return out
load = lambda n: json.load(open(f'{OSM}/ov_{n}.json'))
name = lambda r: ((r.get('names') or {}).get('primary') or '')

# ------------------------------------------------------------------ water
thames = []
for r in load('water'):
    if r['geometry']['type'] in ('Polygon', 'MultiPolygon') and (r['class'] in ('river', 'sea') or 'Thames' in name(r) or r['geometry'] and shape(r['geometry']).area*KX*KY > 60000 and shape(r['geometry']).centroid.x > -0.1262):
        for g in place(make_valid(geom(r))): thames += parts(g)
river = unary_union(thames).buffer(0.01)
# join the two reaches
def bank(x):
    c = river.intersection(LineString([(x, -900), (x, 700)]))
    segs = sorted(parts(c, ('LineString',)), key=lambda s: -s.length); ys = [p[1] for p in segs[0].coords]
    return min(ys), max(ys)
bl, br = bank(CUT-22), bank(CUT+22)
print('banks', bl, br)
river = unary_union([river, Polygon([(CUT-25, bl[0]), (CUT+25, br[0]), (CUT+25, br[1]), (CUT-25, bl[1])])])
river = max(parts(river), key=lambda p: p.area)
river = Polygon(river.exterior).simplify(0.8)

# ------------------------------------------------------------------ region that can be explored
REGION = Polygon([(-655, 500), (-655, 690), (-200, 728), (60, 745), (235, 760), (330, 640), (560, 560), (800, 520), (1020, 480), (1170, 420), (1330, 330), (1560, 235), (1700, 215),
                  (1790, 330), (2130, 345), (2300, 330), (2470, 120), (2500, -200), (2400, -470), (2230, -600), (1900, -600), (1760, -480),
                  (1560, -520), (1500, -690), (1290, -790), (1230, -890), (1010, -890), (1010, -1030), (880, -1030), (800, -900), (760, -640), (600, -560), (500, -560), (395, -420), (150, -350),
                  (-120, -330), (-170, -130), (-330, -160), (-420, 60), (-560, 260)])

# ------------------------------------------------------------------ roads
ROADW = {'trunk': 7.2, 'primary': 7.2, 'secondary': 6.6, 'tertiary': 6.6, 'residential': 5.6, 'unclassified': 5.6, 'living_street': 5.0, 'service': 3.6, 'pedestrian': 7.0}
NAMEW = {'Regent Street': 6.9, 'Oxford Street': 9.0, 'Piccadilly': 7.4, 'Strand': 7.2, 'Shaftesbury Avenue': 8.6, 'Haymarket': 9.0, 'Charing Cross Road': 8.6, 'Victoria Embankment': 12.5, 'Waterloo Bridge': 7.0,
         'Tower Bridge': 9.6, 'Tower Bridge Road': 9.6, 'Tower Bridge Approach': 11.0, 'Northumberland Avenue': 12.0, 'Whitehall': 9.0, 'Long Acre': 6.6, 'Kingsway': 9.0, 'Aldwych': 11.0, 'Stamford Street': 9.5, 'Upper Ground': 7.0, 'Belvedere Road': 7.5, 'Tooley Street': 9.5, 'Coventry Street': 7.0}
PEDESTRIAN = {'Carnaby Street', 'Leicester Square', 'Swiss Court', 'James Street', 'Neal Street', 'Covent Garden', 'Irving Street', 'Ganton Street', 'Heddon Street', 'The Queen\'s Walk', 'Floral Street'}
segs = []
for r in load('segment'):
    if r['subtype'] != 'road' or r['geometry']['type'] != 'LineString': continue
    fl = [v for f in (r.get('road_flags') or []) for v in (f['values'] or [])]
    if any(f in fl for f in ('is_tunnel', 'is_indoor', 'is_abandoned', 'is_under_construction')): continue
    oneway = 0
    for a in (r.get('access_restrictions') or []):
        w = a.get('when') or {}
        if a.get('access_type') == 'denied' and not w.get('mode') and not w.get('using') and not w.get('during'):
            if w.get('heading') == 'backward': oneway = 1
            if w.get('heading') == 'forward': oneway = -1
    if name(r) in ('Oxford Street', 'Oxford Circus') and r['class'] == 'pedestrian': r['class'] = 'primary'; oneway = 0   # keep its buses and cabs
    for g in place(geom(r)):
        for l in parts(g, ('LineString',)):
            if l.length > 0.5: segs.append(dict(cls=r['class'], sub=r.get('subclass'), name=name(r), line=l, oneway=oneway, cov='is_covered' in fl))
# connecting carriageways between the two blocks
def link(nm, pts, cls='primary', oneway=0): segs.append(dict(cls=cls, sub=None, name=nm, line=LineString(pts), oneway=oneway, cov=False))
link('Tower Bridge', [(2229, -52), (2083, -401)], 'trunk')            # the bridge deck itself is missing from the source rows
for o in (-7.4, 7.4): segs.append(dict(cls='footway', sub='sidewalk', name='Tower Bridge', line=LineString([(2229, -52), (2083, -401)]).offset_curve(o), oneway=0, cov=False))
print('segments', len(segs))
# ------------------------------------------------------------------ buildings
SKIP = {}  # filled from landmarks: footprints replaced by hand-made models
LAND = {'Covent Garden Market': 'covent_market', 'The National Gallery': 'national_gallery', 'National Gallery': 'national_gallery', 'St Martin-in-the-Fields': 'st_martin', 'London Eye': 'london_eye', 'Tower Bridge North Tower': 'tower_bridge', 'Tower Bridge South Tower': 'tower_bridge',
        'White Tower': 'tower_of_london', 'The Shard': 'shard', "St Paul's Cathedral": 'st_pauls', 'Royal Festival Hall': 'royal_festival_hall', 'Palace of Westminster': 'parliament', 'Elizabeth Tower': 'elizabeth_tower', "Nelson's Column": 'nelson'}
raw = []; pbyb = collections.defaultdict(list)
for r in load('building_part'): pbyb[r['building_id']].append(r)
used = 0
def H(r): 
    if r.get('height'): return float(r['height'])
    if r.get('num_floors'): return 5.0 + (min(int(r['num_floors']), 60)-1)*3.55
    return None
for r in load('building'):
    if r.get('is_underground'): continue
    g = make_valid(geom(r)); nm = name(r)
    if g.area < 14: continue
    rows = [(g, H(r), r)]
    ps = [p for p in pbyb.get(r['id'], []) if not p.get('is_underground')]
    if ps and nm not in LAND:
        pg = [(make_valid(geom(p)), H(p) or H(r), p) for p in ps if (p.get('min_height') or 0) < 1 and (p.get('min_floor') or 0) < 1]
        pg = [q for q in pg if q[0].area > 14]
        if pg and unary_union([q[0] for q in pg]).area > 0.82*g.area: rows = pg; used += 1
        elif H(r) is None:
            hs = [H(p) for p in ps if H(p)]
            if hs: rows = [(g, float(np.median(hs)), r)]
    for gg, h, rr in rows:
        for q in place(gg):
            for p in parts(q):
                if p.area >= 14: raw.append(dict(poly=p, h=h, r=rr, name=nm or name(rr), id=r['id'], mat=rr.get('facade_material') or r.get('facade_material'), cls=r.get('class')))
print('buildings', len(raw), 'multi-part', used)
# clean footprints
clean = []
for b in raw:
    p = Polygon(b['poly'].exterior).buffer(0)
    p = p.simplify(0.35)
    for q in parts(p):
        if q.area < 14: continue
        if not q.exterior.is_ccw: q = Polygon(list(q.exterior.coords)[::-1])
        clean.append({**b, 'poly': q})
B = clean
tree = STRtree([b['poly'] for b in B])
# drop duplicates/contained outlines
drop = set()
for i, b in enumerate(B):
    for j in tree.query(b['poly']):
        if j == i or j in drop or i in drop: continue
        o = B[j]['poly']
        if b['poly'].area <= o.area and b['poly'].intersection(o).area > 0.8*b['poly'].area:
            if (b['h'] or 0) <= (B[j]['h'] or 0)+2.5 or B[j]['name'] in LAND: drop.add(i)
B = [b for i, b in enumerate(B) if i not in drop]
# heights for the unknown ones: neighbours' median with a stable jitter
tree = STRtree([b['poly'] for b in B])
known = [b['h'] for b in B]
def rnd(b, k=0): return int(hashlib.md5(f"{b['id']}{round(b['poly'].centroid.x)}{k}".encode()).hexdigest()[:8], 16)/0xffffffff
for i, b in enumerate(B):
    if b['h'] is None:
        near = [known[j] for j in tree.query(b['poly'].buffer(45)) if known[j]]
        m = float(np.median(near)) if near else 16.0
        if b['poly'].area < 60: m = min(m, 9)
        b['h'] = min(30.0, max(7.0, m + (rnd(b)-0.5)*5))
    b['h'] = min(b['h'], 200)

# road polygons, width limited by the real gap between the buildings
allb = [b['poly'] for b in B]; bt = STRtree(allb)
def gap(line):
    """median free half-widths left/right of a line"""
    L = []; R = []
    n = max(2, int(line.length/12))
    for k in range(1, n):
        s = line.length*k/n; p = line.interpolate(s); q = line.interpolate(min(line.length, s+0.5))
        dx, dy = q.x-p.x, q.y-p.y; m = math.hypot(dx, dy) or 1; nx, ny = -dy/m, dx/m
        for sg, A in ((1, L), (-1, R)):
            ray = LineString([(p.x, p.y), (p.x+nx*28*sg, p.y+ny*28*sg)]); d = 28.0
            for j in bt.query(ray):
                if allb[j].intersects(ray): d = min(d, Point(p).distance(allb[j].intersection(ray)))
            A.append(d)
    f = lambda a: float(np.percentile(a, 35)) if a else 8.0
    return f(L), f(R)
asphalt = []; paved = []; drive = []
for s in segs:
    if s['cls'] not in ROADW: continue
    ped = s['cls'] == 'pedestrian' or s['name'] in PEDESTRIAN
    if s['cls'] == 'service' and (s['line'].length < 25 or s['cov']): continue
    w = NAMEW.get(s['name'], ROADW[s['cls']])
    gl, gr = gap(s['line']); s['gap'] = (gl, gr)
    lim = 2*min(gl, gr) - 2*(1.5 if s['cls'] not in ('service',) else 0.6)
    if s['cls'] not in ('service', 'pedestrian'): w = max(3.2, min(w, lim)) if lim > 3.0 else 3.0
    else: w = max(2.6, min(w, lim+1.0))
    s['w'] = w; s['ped'] = ped
    if ped: paved.append(s['line'].buffer(max(w/2, 2.5), cap_style=1)); continue
    if s['cls'] == 'service' and not REGION.contains(s['line']): continue
    asphalt.append(s['line'].buffer(w/2, cap_style=1, join_style=1)); drive.append(s)
print('road polys', len(asphalt))
bu = unary_union([p.buffer(1.1, join_style=2) for p in allb])
road = unary_union(asphalt)
road = road.buffer(4.5, join_style=1).buffer(-4.5, join_style=1)            # proper kerb radii at junctions, fills slivers between carriageways
road = road.difference(bu).buffer(-0.4).buffer(0.4)
road = unary_union([p for p in parts(road) if p.area > 60])
# small pavement islands disappear, larger ones stay as refuges
road = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > 14]) for p in parts(road)]).simplify(0.12)
area = REGION.buffer(140).simplify(5)
bridges = []
for nm, w in (('Waterloo Bridge', 25.0),):
    ls = [s['line'] for s in segs if s['name'] == nm and s['cls'] == 'primary']
    c = unary_union(ls).buffer(12).buffer(-12+ (w-8)/2 - 3.5); bridges.append(c)
jub = [LineString([(840, -378), (1131, -523)]), LineString([(866, -336), (1151, -477)])]
jubp = unary_union([l.buffer(2.5, cap_style=2) for l in jub]); bridges.append(jubp)
tbl = [s['line'] for s in segs if s['name'] == 'Tower Bridge' and s['cls'] in ('primary', 'trunk')]
tb = unary_union(tbl).buffer(9.0, cap_style=2); bridges.append(tb)
bridge = unary_union(bridges)
road = road.difference(river.difference(bridge))
water = river.difference(bridge)
grass = []
for r in load('land_use'):
    if r['class'] in ('grass', 'garden', 'park', 'flowerbed', 'recreation_ground') and r['geometry']['type'] in ('Polygon', 'MultiPolygon'):
        for g in place(make_valid(geom(r))): grass += [p for p in parts(g) if p.area > 12]
for r in load('land'):
    if r['class'] in ('grass', 'grassland', 'scrub', 'shrubbery', 'wood', 'forest') and r['geometry']['type'] in ('Polygon', 'MultiPolygon'):
        for g in place(make_valid(geom(r))): grass += [p for p in parts(g) if p.area > 12]
pedu = unary_union(paved)
grass = unary_union(grass).difference(unary_union([road.buffer(1.6), pedu, river.buffer(3), bu]))
grass = unary_union([p for p in parts(grass.buffer(-0.5).buffer(0.5)) if p.area > 25]).simplify(0.3)
# cobbled setts: Covent Garden piazza and friends
SETTS = {'Covent Garden', 'James Street', 'Floral Street', 'Neal\'s Yard', 'Shad Thames', 'Goodwin\'s Court'}
cg = Polygon([(735, 205), (850, 330), (965, 245), (850, 120)]) # piazza hull
setts = unary_union([s['line'].buffer(12) for s in segs if s['name'] in SETTS] + [cg]).intersection(unary_union([pedu.buffer(8), cg])).difference(road)
pave = area.difference(unary_union([road, water, grass, setts]))
big_inner = unary_union([p.buffer(-1.0) for p in allb if p.area > 120])
pave = pave.difference(big_inner); setts = setts.difference(big_inner)

# ------------------------------------------------------------------ facades: which edges face what
roadp = prepared.prep(road.buffer(0.1)); openp = prepared.prep(unary_union([road, pedu.buffer(1), setts]).buffer(0.1))
named = [s for s in segs if s['name'] and s['cls'] in ROADW and s['cls'] != 'service']; nt = STRtree([s['line'] for s in named])
bt = STRtree([b['poly'] for b in B]); regp = prepared.prep(REGION.buffer(60))
streets = []; sidx = {}
def street(nm):
    if nm not in sidx: sidx[nm] = len(streets); streets.append(nm)
    return sidx[nm]
FRONT, SIDE, REAR, PARTY = 0, 1, 2, 3
def edges(i, b):
    ring = list(b['poly'].exterior.coords)[:-1]; n = len(ring); E = []
    for k in range(n):
        a, c = ring[k], ring[(k+1) % n]; dx, dy = c[0]-a[0], c[1]-a[1]; L = math.hypot(dx, dy)
        if L < 0.05: E.append(None); continue
        nx, ny = dy/L, -dx/L     # outward for ccw
        ph = 0; hit = 0
        for f in (0.2, 0.5, 0.8):
            p = Point(a[0]+dx*f+nx*0.7, a[1]+dy*f+ny*0.7)
            hs = [B[j]['h'] for j in bt.query(p) if j != i and B[j]['poly'].contains(p)]
            if hs: hit += 1; ph = max(ph, max(hs))
        ang = math.atan2(dy, dx)
        if hit >= 2: E.append((PARTY, -1, ph, ang, L)); continue
        m = (a[0]+dx/2, a[1]+dy/2); typ = REAR; st = -1; free = 24.0
        ray = LineString([(m[0]+nx*0.7, m[1]+ny*0.7), (m[0]+nx*24, m[1]+ny*24)])
        for j in bt.query(ray):
            if j != i and B[j]['poly'].intersects(ray): free = min(free, 0.7+Point(ray.coords[0]).distance(B[j]['poly'].intersection(ray)))
        for d in np.arange(1.0, min(free, 17.0), 1.0):
            if openp.contains(Point(m[0]+nx*d, m[1]+ny*d)): typ = FRONT; break
        q = Point(m[0]+nx*7, m[1]+ny*7); best = 26.0
        for j in nt.query(q.buffer(26)):
            d = named[j]['line'].distance(q)
            if d < best: best = d; st = street(named[j]['name'])
        if typ == REAR and free > 9: typ = SIDE
        E.append((typ, st, 0, ang, L))
    return ring, E
# the map under-reports many heights: the great shopping streets have strict, well-known cornice lines
MINH = {'Regent Street': (21.5, 25.0), 'Oxford Street': (17.5, 25.0), 'Piccadilly': (18.5, 25.0), 'Haymarket': (17.0, 23.0), 'Strand': (16.5, 23.0), 'Shaftesbury Avenue': (15.5, 20.0), 'Charing Cross Road': (14.5, 20.0), 'Coventry Street': (16.0, 22.0), 'Piccadilly Circus': (21.0, 25.0), 'Leicester Square': (15.0, 21.0), 'Long Acre': (13.0, 17.5), 'Whitehall': (17.0, 22.0), 'Cockspur Street': (18.0, 24.0)}
for b in B:
    if b['name'] in LAND or b['poly'].area < 45: continue
    for j in nt.query(b['poly'].buffer(17)):
        lo_hi = MINH.get(named[j]['name'])
        if lo_hi and named[j]['line'].distance(b['poly']) < 17 and b['h'] < lo_hi[0]: b['h'] = lo_hi[0]+(lo_hi[1]-lo_hi[0])*rnd(b, 'minh')
out = []
rng = random.Random(7)
def style(b, st, fronts):
    nm = streets[st] if st >= 0 else ''; r = rnd(b, 'style'); m = b['mat']; h = b['h']
    c = b['poly'].centroid
    def pick(*t):
        a = 0
        for w, s in t:
            a += w
            if r < a: return s
        return t[-1][1]
    if nm == 'Regent Street' or nm in ('Piccadilly Circus',): return 'regent'
    if h > 48: return 'glass' if r < .6 else 'modern'
    if c.x > CUT: return pick((.45, 'warehouse'), (.25, 'modern'), (.2, 'glass'), (.1, 'brick')) if c.y < 0 else pick((.4, 'portland'), (.3, 'modern'), (.3, 'glass'))
    if c.y < -220 and c.x > 1150: return pick((.6, 'modern'), (.2, 'glass'), (.2, 'brick'))
    if m == 'glass': return 'glass'
    if m == 'concrete': return 'modern'
    if nm == 'Oxford Street': return pick((.38, 'portland'), (.26, 'modern'), (.18, 'redbrick'), (.18, 'dept'))
    if nm in ('Piccadilly', 'Haymarket', 'Pall Mall', 'Pall Mall East', 'Cockspur Street', 'Trafalgar Square', 'Charing Cross', 'Northumberland Avenue', 'Whitehall', 'Aldwych', 'Kingsway', 'Lancaster Place', 'Regent Street St James\'s', 'Waterloo Place', 'Victoria Embankment', 'Coventry Street'): return pick((.72, 'portland'), (.12, 'redbrick'), (.16, 'stucco'))
    if nm in ('Leicester Square', 'Swiss Court', 'Cranbourn Street'): return pick((.35, 'portland'), (.3, 'redbrick'), (.35, 'modern'))
    if nm in ('Strand',): return pick((.5, 'portland'), (.22, 'redbrick'), (.14, 'modern'), (.14, 'stucco'))
    if nm in ('Shaftesbury Avenue', 'Charing Cross Road', 'Long Acre', 'St Martin\'s Lane'): return pick((.45, 'redbrick'), (.25, 'brick'), (.2, 'portland'), (.1, 'stucco'))
    if nm == 'Carnaby Street': return pick((.45, 'brick'), (.25, 'stucco'), (.3, 'redbrick'))
    if m == 'stone': return 'portland'
    if b['cls'] in ('office', 'commercial') and b['poly'].area > 900: return pick((.4, 'modern'), (.35, 'portland'), (.25, 'redbrick'))
    return pick((.52, 'brick'), (.2, 'redbrick'), (.2, 'stucco'), (.08, 'portland'))
STY = ['regent', 'portland', 'brick', 'redbrick', 'stucco', 'modern', 'glass', 'warehouse', 'dept']
marks = {}
for i, b in enumerate(B):
    c = b['poly'].centroid
    land = LAND.get(b['name'])
    if land:
        marks.setdefault(land, []).append([round(v, 2) for p in b['poly'].exterior.coords[:-1] for v in (p[0], -p[1])]); 
        if land != 'national_gallery' or b['poly'].area > 2500: continue
    if tb.buffer(6).contains(c) or jubp.intersects(b['poly']) or river.buffer(-4).contains(c): continue
    inside = regp.intersects(b['poly'])
    if not inside and (c.distance(REGION) > 420 or b['poly'].area < 150): continue
    if inside:
        ring, E = edges(i, b)
        ok = [k for k, e in enumerate(E) if e]
        ring = [ring[k] for k in ok]; E = [E[k] for k in ok]
        n = len(E); start = 0
        def brk(k):
            a, c2 = E[k-1], E[k]
            t = abs((c2[3]-a[3]+math.pi) % (2*math.pi)-math.pi)
            return a[0] != c2[0] or t > math.radians(24) or (a[0] == PARTY and abs(a[2]-c2[2]) > 0.5) or (a[0] == FRONT and a[1] != c2[1] and t > math.radians(8))
        for k in range(n):
            if brk(k): start = k; break
        ring = ring[start:]+ring[:start]; E = E[start:]+E[:start]
        ch = []
        for k in range(n):
            if k == 0 or brk(k): ch.append([k, 1, E[k][0], E[k][1], round(E[k][2], 1)])
            else: ch[-1][1] += 1
        fr = [(sum(E[x][4] for x in range(c2[0], c2[0]+c2[1])), c2[3]) for c2 in ch if c2[2] == FRONT]
        st = max(fr)[1] if fr else -1
    else:
        ring = [p for p in b['poly'].simplify(1.2).exterior.coords[:-1]]; ch = []; st = -1; fr = []
    out.append(dict(p=[int(round(v*100)) for q in ring for v in (q[0], -q[1])], h=round(b['h'], 1), s=STY.index(style(b, st, fr)), r=int(rnd(b, 'seed')*65535), c=ch, st=st, n=b['name'] if inside and b['name'] else None))
print('kept', len(out), 'inside', sum(1 for o in out if o['c']))

# ------------------------------------------------------------------ street things
pts = collections.defaultdict(list)
def add(kind, row, keep=True):
    for g in place(geom(row)):
        if g.geom_type == 'Point' and REGION.contains(g): pts[kind].append(g)
for r in load('infrastructure'):
    k = r['class']
    if k in ('street_lamp', 'bench', 'post_box', 'bus_stop', 'traffic_signals', 'crossing', 'artwork', 'fountain', 'bollard', 'waste_basket', 'subway_station', 'bicycle_parking') and r['geometry']['type'] == 'Point': add(k, r)
for r in load('land'):
    if r['class'] == 'tree' and r['geometry']['type'] == 'Point': add('tree', r)
free = lambda p, d: not any(allb[j].distance(p) < d for j in STRtree_all.query(p.buffer(d)))
STRtree_all = STRtree(allb)
# lamps: along both kerbs, staggered
lamps = []
for p in parts(road):
    for ring in [p.exterior, *p.interiors]:
        L = ring.length
        if L < 40: continue
        n = int(L/26)
        for k in range(n):
            s = L*(k+0.5)/n; a = ring.interpolate(s); c2 = ring.interpolate((s+0.5) % L); dx, dy = c2.x-a.x, c2.y-a.y; m = math.hypot(dx, dy) or 1
            for sg in (1, -1):
                q = Point(a.x-dy/m*0.65*sg, a.y+dx/m*0.65*sg)
                if not road.contains(q): break
            if not REGION.buffer(20).contains(q) or not free(q, 0.9): continue
            if any((q.x-o[0])**2+(q.y-o[1])**2 < 15**2 for o in lamps): continue
            ndx, ndy = a.x-q.x, a.y-q.y
            lamps.append((q.x, q.y, math.atan2(ndx, -ndy)))
# riverside lamps
for poly in parts(water):
    ring = poly.exterior; L = ring.length; n = int(L/22)
    for k in range(n):
        a = ring.interpolate(L*(k+.5)/n)
        if not REGION.contains(a): continue
        c2 = ring.interpolate((L*(k+.5)/n+0.5) % L); dx, dy = c2.x-a.x, c2.y-a.y; m = math.hypot(dx, dy) or 1
        for sg in (1, -1):
            q = Point(a.x-dy/m*0.6*sg, a.y+dx/m*0.6*sg)
            if not water.contains(q): break
        if free(q, 0.6) and not road.contains(q) and not bridge.contains(q): lamps.append((q.x, q.y, 9.0))
print('lamps', len(lamps), {k: len(v) for k, v in pts.items()})
def near_road_dir(p, r=16):
    best = None; bd = r
    for s in drive:
        d = s['line'].distance(p)
        if d < bd: bd = d; best = s
    if not best: return None
    t = best['line'].project(p); a = best['line'].interpolate(max(0, t-1)); c2 = best['line'].interpolate(min(best['line'].length, t+1))
    return math.atan2(c2.x-a.x, -(c2.y-a.y)), best
cross = []
for p in pts['crossing']:
    nr = near_road_dir(p, 5)
    if nr and road.contains(p) and not any((p.x-o[0])**2+(p.y-o[1])**2 < 6**2 for o in cross): cross.append([p.x, p.y, nr[0], round(nr[1]['w'], 1)])
# ------------------------------------------------------------------ graphs
def rl(l): return [round(v, 2) for c in l.coords for v in (c[0], -c[1])]
G = []
for s in drive:
    if s['cls'] == 'service' or not REGION.buffer(25).intersects(s['line']): continue
    G.append(dict(p=rl(s['line'].simplify(0.3)), w=round(s['w'], 1), o=s['oneway'], c=s['cls'], n=street(s['name']) if s['name'] else -1))
W = []
walkable = prepared.prep(REGION.difference(unary_union([water, unary_union([p.buffer(0.15) for p in allb])])).buffer(0.05))
for s in segs:
    if s['cls'] in ('footway', 'path', 'pedestrian', 'living_street') and s['line'].length > 3 and REGION.contains(s['line']):
        if s['name'] == 'Tower Bridge' and s['line'].length > 500: continue
        if s['name'] != 'Tower Bridge' and not walkable.contains(s['line']): continue
        W.append(dict(p=rl(s['line'].simplify(0.25)), t=1 if s['sub'] == 'crosswalk' else (2 if s['cls'] == 'pedestrian' else 0), w=round(min(s.get('gap', (2, 2)))*1.0, 1) if s['cls'] == 'pedestrian' else 1.6))
print('graph', len(G), 'walk', len(W), 'cross', len(cross))

# ------------------------------------------------------------------ write
os.makedirs(OUT, exist_ok=True)
from shapely.geometry.polygon import orient
# exterior rings counter-clockwise (map view), holes clockwise: the inside is always on the left of the direction of travel
rings = lambda g: [[int(round(v*100)) for c in r.coords[:-1] for v in (c[0], -c[1])] for p in map(orient, parts(g)) for r in [p.exterior, *p.interiors]]
# the Queen's Walk is mapped as an area, not a path
W.append(dict(p=[1082, 625, 1077, 646, 1073, 667, 1069, 689, 1066, 711, 1063, 733, 1060, 755, 1057, 776, 1054, 798, 1051, 820, 1049, 842, 1045, 856, 1040, 866, 1039, 880], t=2, w=5))
city = dict(v=1, streets=streets, styles=STY, buildings=out, lamps=[[round(a, 2), round(-b, 2), round(c, 3)] for a, b, c in lamps],
            points={k: [[round(p.x, 2), round(-p.y, 2)] for p in v] for k, v in pts.items() if k not in ('crossing', 'street_lamp')},
            crossings=[[round(a, 2), round(-b, 2), round(c, 3), w] for a, b, c, w in cross], roads=G, walks=W,
            kerbs=rings(road.intersection(REGION.buffer(130))), river=rings(water), bridge=rings(bridge.intersection(river.buffer(2))), region=rings(REGION), marks=marks,
            pave_simple=rings(road.intersection(REGION.buffer(60)).simplify(1.0)))
json.dump(city, open(f'{OUT}/city.json', 'w'), separators=(',', ':'))
# ground triangles
def tri(g, cell=70):
    V = []; I = []; n = 0
    x0, y0, x1, y1 = g.bounds
    for p0 in parts(g):
        bx0, by0, bx1, by1 = p0.bounds; pp = prepared.prep(p0)
        for ix in range(int(bx0//cell), int(bx1//cell)+1):
            for iy in range(int(by0//cell), int(by1//cell)+1):
                bb = box(ix*cell, iy*cell, (ix+1)*cell, (iy+1)*cell)
                if not pp.intersects(bb): continue
                for p in parts(bb if pp.contains(bb) else p0.intersection(bb)):
                    if p.area < 0.02: continue
                    rs = [np.array(r.coords[:-1]) for r in [p.exterior, *p.interiors]]; v = np.concatenate(rs); e = np.cumsum([len(r) for r in rs]).astype(np.uint32)
                    t = earcut.triangulate_float64(v, e); V.append(v); I.append(np.asarray(t, np.uint32)+n); n += len(v)
    if not V: return np.zeros((0, 2), np.float32), np.zeros(0, np.uint32)
    v = np.concatenate(V).astype(np.float32); v[:, 1] *= -1; i = np.concatenate(I).reshape(-1, 3)
    a, b, c = v[i[:, 0]], v[i[:, 1]], v[i[:, 2]]
    cr = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0])   # want normal +Y: clockwise in (x,z)
    fl = cr > 0; i[fl] = i[fl][:, ::-1]
    return v, i.reshape(-1).astype(np.uint32)
blob = b''; head = {}
for nm, g in dict(road=road.intersection(area), pave=pave, setts=setts, grass=grass.intersection(area), river=water).items():
    v, i = tri(g, 70 if nm != 'river' else 60); head[nm] = dict(v=[len(blob), len(v)], i=[len(blob)+v.nbytes, len(i)]); blob += v.tobytes()+i.tobytes(); print(nm, len(v), len(i)//3)
hj = json.dumps(head).encode(); hj += b' '*((4-len(hj) % 4) % 4)
with gzip.open(f'{OUT}/ground.bin.gz', 'wb', 9) as f: f.write(np.uint32(len(hj)).tobytes()+hj+blob)
print({f: os.path.getsize(f'{OUT}/{f}') for f in ('city.json', 'ground.bin.gz')})
