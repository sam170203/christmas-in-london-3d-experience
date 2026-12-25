"""Download the map of central London from Overture Maps (open data, no key needed).

pip install pyarrow shapely
python3 tools/city/fetch.py <folder> [release]     e.g. 2026-12-16.0; about 95 MB, a few minutes. Then: prepare.py <folder>
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import pyarrow.fs as fs, pyarrow.parquet as pq
from shapely import wkb
from shapely.geometry import mapping
OUT, RELEASE = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '2026-12-16.0'
X0, Y0, X1, Y1 = -0.1460, 51.5000, -0.0700, 51.5170
LAYERS = ['buildings/building', 'buildings/building_part', 'transportation/segment', 'base/infrastructure', 'base/land', 'base/land_use', 'base/water']
os.makedirs(OUT, exist_ok=True); s3 = fs.S3FileSystem(anonymous=True, region='us-west-2')
def one(path):
    f = pq.ParquetFile(path, filesystem=s3); md = f.metadata; names = [md.schema.column(i).path for i in range(md.num_columns)]
    ix = {k: names.index('bbox.' + k) for k in ('xmin', 'xmax', 'ymin', 'ymax')}; out = []
    for r in range(md.num_row_groups):
        s = {k: md.row_group(r).column(i).statistics for k, i in ix.items()}
        if not (s['xmin'].min <= X1 and s['xmax'].max >= X0 and s['ymin'].min <= Y1 and s['ymax'].max >= Y0): continue
        for row in f.read_row_group(r).to_pylist():
            b = row.pop('bbox')
            if b['xmin'] <= X1 and b['xmax'] >= X0 and b['ymin'] <= Y1 and b['ymax'] >= Y0: row['geometry'] = mapping(wkb.loads(row['geometry'])); out.append(row)
    return out
for layer in LAYERS:
    theme, kind = layer.split('/'); t = time.time()
    files = [f.path for f in s3.get_file_info(fs.FileSelector(f'overturemaps-us-west-2/release/{RELEASE}/theme={theme}/type={kind}/')) if f.size]
    with ThreadPoolExecutor(12) as ex: rows = [r for part in ex.map(one, files) for r in part]
    json.dump(rows, open(f'{OUT}/ov_{kind}.json', 'w'), default=str); print(kind, len(rows), f'{time.time() - t:.0f} s', flush=True)
