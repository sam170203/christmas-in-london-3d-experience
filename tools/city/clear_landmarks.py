"""Take the map's plain blocks out from under the hand-made landmarks. Run after prepare.py, or when a landmark is added.

python3 tools/city/clear_landmarks.py   (then lights.ts and bake_light.py again)
"""
import json, math
from shapely.geometry import Polygon
from shapely.ops import unary_union
CITY = 'public/data/city.json'
raw = open(CITY).read(); city = json.loads(raw); marks = json.load(open('public/models/landmarks/landmarks.json')); area = {}
for name, m in marks.items():
    if m.get('kit') or not m.get('position'): continue
    x, _, z = m['position']; c, s = math.cos(m.get('yaw', 0)), math.sin(m.get('yaw', 0))
    area[name] = unary_union([Polygon([(x + px*c + pz*s, z - px*s + pz*c) for px, pz in q['poly']]).buffer(0.3) for q in m.get('collision') or []])
keep = []
for b in city['buildings']:
    p = b['p']; poly = Polygon([(p[i]/100, p[i+1]/100) for i in range(0, len(p), 2)]).buffer(0)
    hit = 'actors_church' if b.get('n') == "St Paul's Church" else next((n for n, a in area.items() if not a.is_empty and a.intersects(poly) and a.intersection(poly).area > 0.4*poly.area and 'Portrait' not in (b.get('n') or '')), None)
    if hit: print('removed', b.get('n') or 'unnamed', f"{poly.area:.0f} m2, h {b['h']}: under", hit)
    else: keep.append(b)
city['buildings'] = keep; open(CITY, 'w').write(json.dumps(city, separators=(',', ':'), ensure_ascii='\\u' in raw))
