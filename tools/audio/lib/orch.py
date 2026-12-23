"""A small conductor: collects what every section plays, renders the stems, keeps the notes for checking."""
import numpy as np
from . import player as P, kit
from .score import N, Feel
from .arrange import stage
from .paths import SR

DEF = {                       # default playing manners per section
    'violins': dict(double=2, swell=2.5), 'violins2': dict(double=1, swell=2.5), 'violas': dict(double=1, swell=2.5), 'celli': dict(double=1, swell=2.5), 'basses': dict(double=0, swell=2.),
    'horns': dict(double=1, swell=2.5), 'trumpets': dict(double=1, swell=2.), 'trombones': dict(double=1, swell=2.), 'tuba': dict(swell=2.),
    'flute': dict(vib=(4.9, 8, .35), swell=2.5), 'oboe': dict(swell=2.5), 'clarinet': dict(swell=2.5), 'bassoon': dict(swell=2.5),
}
SAMPLE = dict(violins2='violins', trumpets='trumpet', trombones='trombone')
SHORT = dict(violins='violins_sp', violins2='violins_sp', violas='violas_sp', celli='celli_sp', basses='basses_sp')
PLUCK = dict(violins='violins_pz', violins2='violins_pz', violas='violas_pz', celli='celli_pz', basses='basses_pz')


_M = {}


def _match(b, i):
    """Gain that puts a section's short notes at the strength of its bowed ones (the recordings were made at different levels)."""
    if (b, i) not in _M:
        from .score import Tempo
        p, t, n = {'violins': 74, 'violins2': 74, 'violas': 62, 'celli': 50, 'basses': 38}[b], Tempo([(0, 60)], 4), 4 * SR
        loud = lambda x, k: np.sqrt(np.convolve((x ** 2).mean(0), np.ones(k) / k, 'same').max()) + 1e-9
        a = np.mean([loud(P.line([N(.5, 2, p + q, .5)], t, n, Feel(1), SAMPLE.get(b, b), double=0), 22050) for q in (0, 5)])
        c = np.mean([loud(P.keys([N(.5, .3, p + q, .5)], t, n, Feel(1), i), 4410) for q in (0, 5)])
        _M[b, i] = float(np.clip(a / c * 1.5, .02, 20))
    return _M[b, i]


class Orch:
    def __init__(s, tempo, length, extra=5., seed=0, dry=False):
        s.tempo, s.total, s.seed, s.dry = tempo, float(tempo(length)) + extra, seed, dry
        s.n = int(s.total * SR)
        s.st, s.notes, s.k = {}, [], 0

    def _add(s, k, x):
        s.st[k] = s.st[k] + x if k in s.st else x

    def f(s, *a, **k):
        s.k += 1
        return Feel(s.seed * 100 + s.k, *a, **k)

    def line(s, seat, notes, g=1., inst=None, **kw):
        s.notes += notes
        if notes and not s.dry:
            b = seat.split(':')[0]
            o = dict(DEF.get(b, {}), **kw)
            s._add(seat, P.line(notes, s.tempo, s.n, s.f(.009, .007, .02), inst or SAMPLE.get(b, b), seed=s.seed * 50 + s.k, **o) * g)
        return s

    def short(s, seat, notes, g=1., pizz=False):
        """Spiccato or pizzicato section."""
        s.notes += notes
        if notes and not s.dry:
            b = seat.split(':')[0]
            i = (PLUCK if pizz else SHORT)[b]
            x = P.keys(notes, s.tempo, s.n, s.f(.007, .005, .035, 0, .004), i)
            y = P.keys(notes, s.tempo, s.n, s.f(.010, .006, .035, .008, .004), i, detune=6)
            s._add(seat, (x + .7 * y) * g * _match(b, i))
        return s

    def keys(s, seat, notes, g=1., inst=None, **kw):
        s.notes += notes
        if notes and not s.dry:
            s._add(seat, P.keys(notes, s.tempo, s.n, s.f(.007, .006, .03, 0, .010), inst or seat.split(':')[0], **kw) * g)
        return s

    def hits(s, ev, seat='perc'):
        if ev and not s.dry:
            s._add(seat, P.drums(ev, s.n, s.tempo, s.f(.004, .003, .03)))
        return s

    def timp(s, ev):
        """[(beat, pitch, vel)] or [(beat0, pitch, v0, beat1, v1)] for rolls"""
        if s.dry:
            return s
        o = np.zeros((2, s.n))
        for i, e in enumerate(ev):
            t = float(s.tempo(e[0]))
            if len(e) == 3:
                from .dsp import add
                add(o, kit.timp(e[1], e[2], i), t)
            else:
                kit.timp_roll(o, e[1], t, float(s.tempo(e[3])), e[2], e[4], i)
        s._add('timpani', o)
        return s

    def cym(s, ev):
        """[(beat of the peak, seconds, gain)]"""
        if not s.dry:
            o = np.zeros((2, s.n))
            for b, sec, g in ev:
                kit.cymbal_swell(o, float(s.tempo(b)), sec, g)
            s._add('perc:cym', o)
        return s

    def mix(s, name, levels, **kw):
        if s.dry:
            return
        for k in s.st:
            assert k in levels, k
        stage(name, s.tempo, s.total, s.st, levels, **kw)
