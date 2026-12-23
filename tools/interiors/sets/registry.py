"""Registry of sets: @window(id, ...) and @room(id, ...)."""
SETS = {}


def window(id, theme, tags, names, fascia, **k):
    def d(fn):
        SETS[id] = dict(id=id, kind='window', theme=theme, tags=tags, names=names, fascia=fascia, fn=fn,
                        spec=dict(w=3.2, h=2.6, depth=2.4, rx=1024, ry=832), **k)
        return fn
    return d


def room(id, theme, tags, **k):
    def d(fn):
        SETS[id] = dict(id=id, kind='room', theme=theme, tags=tags, names=[], fascia=None, fn=fn,
                        spec=dict(w=1.2, h=2.0, depth=3.0, rx=384, ry=640), **k)
        return fn
    return d


import importlib, pkgutil, os
for m in sorted(x.name for x in pkgutil.iter_modules([os.path.dirname(__file__)])):
    if m != 'registry':
        importlib.import_module('sets.' + m)
