"""Score language, tempo maps, swing, phrasing and human feel."""
import re
from dataclasses import dataclass, field
import numpy as np
from .sampler import midi

PC = 'C C# D D# E F F# G G# A A# B'.split()


def name(p):
    return f'{PC[int(round(p)) % 12]}{int(round(p)) // 12 - 1}'


@dataclass
class N:
    b: float            # beat
    d: float            # duration in beats
    p: float            # midi pitch
    v: float = .6
    o: dict = field(default_factory=dict)

    def copy(s, **k):
        n = N(s.b, s.d, s.p, s.v, dict(s.o))
        for a, x in k.items():
            setattr(n, a, x)
        return n


def _num(t):
    if '/' in t:
        a, b = t.split('/')
        return float(a) / float(b)
    return float(t)


TOK = re.compile(r'^(?P<body>\[[^\]]+\]|[A-Ga-g][#b]?-?\d|r)(?::(?P<d>\d+/\d+|\d*\.\d+|\d+))?(?P<m>[>.~!+\-^]*)$')


def parse(text, start=0., bar=None, v=.6, tr=0, pickup=0., strict=True):
    """'C4:1.5 D4:.5 | [C4,E4,G4]:2 r:1'  duration carries over. '|' checked against the metre.
    marks: > accent, ^ strong accent, . short, - full, ~ tie into next equal note, ! softer, + bit louder"""
    out, t, d, tie = [], start, 1., None
    origin = start + pickup
    for tok in text.replace('[', ' [').replace('|', ' | ').split():
        if tok == '|':
            if bar and strict:
                r = (t - origin) / bar
                if abs(r - round(r)) > 1e-4:
                    raise ValueError(f'bar line off at beat {t - origin:.3f} (bar {r:.3f}) near: {[name(n.p) for n in out[-6:]]}')
            continue
        m = TOK.match(tok)
        if not m:
            raise ValueError('bad token ' + tok)
        if m['d']:
            d = _num(m['d'])
        marks = m['m'] or ''
        if m['body'] != 'r':
            ps = [midi(q) for q in m['body'].strip('[]').split(',')]
            vv = v + .1 * marks.count('>') + .18 * marks.count('^') - .1 * marks.count('!') + .05 * marks.count('+')
            o = {}
            if '.' in marks:
                o['art'] = .45
            if '-' in marks:
                o['art'] = 1.
            if tie is not None:
                for n in out[tie[0]:tie[1]]:
                    n.d += d
                tie = (tie[0], tie[1]) if '~' in marks else None
            else:
                a = len(out)
                out += [N(t, d, p + tr, vv, dict(o)) for p in ps]
                tie = (a, len(out)) if '~' in marks else None
        t += d
    return out


def end(ns):
    return max(n.b + n.d for n in ns)


def shift(ns, beats=0., tr=0, dv=0.):
    return [n.copy(b=n.b + beats, p=n.p + tr, v=float(np.clip(n.v + dv, .03, 1))) for n in ns]


def cut(ns, a, b, at=None):
    """Notes starting in [a, b), moved to begin at `at`."""
    at = a if at is None else at
    return [n.copy(b=n.b - a + at) for n in ns if a - 1e-6 <= n.b < b - 1e-6]


def swing(b, r):
    f = b - np.floor(b)
    if abs(f * 3 - round(f * 3)) < 1e-4:
        return b                                        # triplets are already where they belong
    k = np.floor(b)
    return k + (f * r / .5 if f < .5 else r + (f - .5) * (1 - r) / .5)


class Tempo:
    """Piecewise tempo with phrase rubato and ritardandi. marks: [(beat, bpm)...] linear between marks."""

    def __init__(s, marks, length, phrases=(), rits=(), breath=()):
        s.g = 1 / 24
        b = np.arange(0, length + 40, s.g)
        bpm = np.interp(b, [m[0] for m in marks], [m[1] for m in marks])
        for a, z, amt in phrases:               # push gently into the middle of a phrase, relax at its end
            u = (b - a) / (z - a)
            k = (u >= 0) & (u < 1)
            w = np.sin(np.pi * np.clip(u, 0, 1)) ** 1.0 - .45
            bpm = np.where(k, bpm * (1 + amt * w - amt * 1.3 * np.clip((u - .86) / .14, 0, 1)), bpm)
        for a, z, amt in rits:                   # slow to (1-amt) of the tempo between a and z, then a tempo
            u = np.clip((b - a) / (z - a), 0, 1)
            bpm = np.where((b >= a) & (b < z), bpm * (1 - amt * u ** 1.6), bpm)
        ker = np.hanning(25)
        bpm = np.convolve(np.pad(bpm, 12, mode='edge'), ker / ker.sum(), 'valid')
        dt = 60 / bpm * s.g
        for at, sec in breath:                   # a small breath (luftpause) just before a beat
            dt[int(at / s.g) - 1] += sec
        s.t = np.concatenate([[0], np.cumsum(dt)])
        s.b = np.concatenate([b, [b[-1] + s.g]])

    def __call__(s, beat):
        return np.interp(beat, s.b, s.t)


def dynamics(ns, marks):
    """Adds a loudness curve over beats: marks [(beat, dv)...] linear."""
    xs, ys = zip(*marks)
    for n in ns:
        n.v = float(np.clip(n.v + np.interp(n.b, xs, ys), .03, 1))
    return ns


def phrase(ns, spans, depth=.08, contour=.004):
    """Arch each phrase and lean slightly into higher notes."""
    if not ns:
        return ns
    mp = np.mean([n.p for n in ns])
    for a, z, *k in spans:
        pk = k[0] if k else .6
        for n in ns:
            if a <= n.b < z:
                u = (n.b - a) / (z - a)
                w = np.sin(np.pi * (u / (2 * pk) if u < pk else .5 + (u - pk) / (2 * (1 - pk))))
                n.v += depth * (w - .5)
    for n in ns:
        n.v = float(np.clip(n.v + contour * (n.p - mp), .03, 1))
    return ns


def metre(ns, bar, strong=.05, mid=.02, off=-.03, offset=0.):
    for n in ns:
        x = (n.b - offset) % bar
        if abs(x) < 1e-3:
            n.v += strong
        elif abs(x - bar / 2) < 1e-3 and bar % 2 == 0:
            n.v += mid
        elif abs(x - round(x)) > 1e-3:
            n.v += off
        n.v = float(np.clip(n.v, .03, 1))
    return ns


class Feel:
    """How one player departs from the grid."""

    def __init__(s, seed=0, jitter=.007, drift=.006, vel=.035, push=0., roll=.007, lead=0., swing=None):
        s.r = np.random.default_rng(seed)
        s.jitter, s.driftamt, s.vel, s.push, s.roll, s.lead, s.swing = jitter, drift, vel, push, roll, lead, swing
        s.d = 0.

    def play(s, ns, tempo):
        """-> [(seconds, seconds, note)] sorted"""
        ns = sorted(ns, key=lambda n: (round(n.b, 4), n.p))
        out, i = [], 0
        while i < len(ns):
            j = i
            while j < len(ns) and abs(ns[j].b - ns[i].b) < 1e-3:
                j += 1
            grp = ns[i:j]
            s.d = .82 * s.d + s.r.normal(0, s.driftamt * .57)
            base = s.push + s.d + s.r.normal(0, s.jitter)
            for k, n in enumerate(grp):
                b0 = swing(n.b, s.swing) if s.swing else n.b
                b1 = swing(n.b + n.d, s.swing) if s.swing else n.b + n.d
                t0, t1 = float(tempo(b0)), float(tempo(b1))
                dt = base + (k * s.roll * s.r.uniform(.6, 1.4) if len(grp) > 1 else 0)
                if len(grp) > 1 and k == len(grp) - 1:
                    dt -= s.lead
                dt += n.o.get('dt', 0)
                q = n.copy(v=float(np.clip(n.v + s.r.normal(0, s.vel), .03, 1)))
                art = n.o.get('art', n.o.get('len', .97))
                out.append((max(t0 + dt, 0), max((t1 - t0) * art, .04), q))
            i = j
        return out


_CAR = {}


def carol(key, part='s', start=0., tr=0, v=.55, a=None, b=None):
    """Notes of one voice of a public-domain four-part setting (carols.json), optionally only beats a..b."""
    import json
    from .paths import TOOLS
    if not _CAR:
        _CAR.update(json.loads((TOOLS / 'carols.json').read_text()))
    q = _CAR[key][part]
    lo = 0 if a is None else a
    return [N(x[0] - lo + start, x[1], x[2] + tr, v) for x in q if (a is None or x[0] >= a - 1e-6) and (b is None or x[0] < b - 1e-6)]


def text(ns, bar=4., pickup=0.):
    """Readable dump of a voice, one bar per cell."""
    out, cur = [], None
    for n in sorted(ns, key=lambda n: (n.b, n.p)):
        k = int((n.b - pickup + 1e-6) // bar)
        if k != cur:
            out.append(f'| {k}: ')
            cur = k
        out.append(f'{name(n.p)}:{n.d:g} ')
    return ''.join(out)
