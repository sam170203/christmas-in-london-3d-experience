"""Extracts four-part note data of public-domain carols from the LilyPond sources into carols.json."""
import json
from lib.ly import parse
from lib.paths import SRC, TOOLS

WANT = {'013': 'ocome', '014': 'joy', '018': 'hark', '035': 'silent', '041': 'whatchild', '052': 'godrest', '080': 'oholy', '096': 'holly', '106': 'kings', '108': 'bells',
        '111': 'tannenbaum', '112': 'deck', '113': 'wish', '114': 'jingle', '182': 'bleak', 'nowell': 'nowell', 'gkw': 'wenceslas'}
out = {}
for k, n in WANT.items():
    f = next((SRC / 'ly').glob(f'{k}*.ly'))
    t = f.read_text()
    v = {}
    for p, b in (('s', 'sopMusic'), ('a', 'altoMusic'), ('t', 'tenorMusic'), ('b', 'bassMusic')):
        try:
            v[p] = [[round(x, 4) for x in q] for q in parse(t, b)]
        except Exception as e:
            print(n, p, e)
    out[n] = v
(TOOLS / 'carols.json').write_text(json.dumps(out, separators=(',', ':')))
print({k: {p: len(q) for p, q in v.items()} for k, v in out.items()})
