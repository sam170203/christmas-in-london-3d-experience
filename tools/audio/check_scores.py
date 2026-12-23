import sys, importlib; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib.critic import *
mod=importlib.import_module('music.'+sys.argv[1]); mod.SCORE_ONLY=True
for k in sys.argv[2:] or mod.PIECES:
    i=mod.PIECES[k](); print('##',k)
    for m,ns in i['mel'].items():
        if 'ch' in i: harmony_check(ns,i['ch'],m)
        if m in i.get('refs',{}):
            f,sec=i['refs'][m][:2]
            if f.startswith('abc:'):
                r=abc(f[4:]); r=r[sec[0]:sec[1]] if sec else r; tune_check(ns,r,m); continue
            if not f.isdigit():
                from lib.score import carol; tune_check(ns,[x.p for x in carol(f)],m); continue
            r=ref(f)
            if sec=='verse' and f=='114': r=[x for x in r if x[0]<32.4]
            if sec=='chorus': r=[x for x in r if x[0]>=32.4]
            if isinstance(sec,tuple): r=[x for x in r if sec[0]<=x[0]<sec[1]]
            tune_check(ns,[x[2] for x in r],m)
    clash_report(i['all'],'pitched parts',minlen=float(__import__('os').environ.get('ML','.12')))
    if 'bass' in i and 'ch' in i: harmony_check([n for n in i['bass'] if n.b%i.get('bar',4)<.01],i['ch'],'bass on 1')
