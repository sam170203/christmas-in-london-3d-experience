"""Turns note lists into performed stems: pedalling, legato joins, bow swells, sections, breaths."""
import numpy as np
from .dsp import add, eq, db, fade, reverb, colored
from .paths import SR
from . import kit
from .score import N


def _inst(name):
    import instruments
    return instruments.get(name)


def keys(notes, tempo, n, feel, inst='piano', pedal=None, soft=0., out=None, detune=0.):
    """Piano, harp, celesta, vibes, bells. pedal: beats where the pedal is changed; notes ring until the next change."""
    out = np.zeros((2, n)) if out is None else out
    I = _inst(inst)
    pc = np.array(sorted(pedal)) if pedal is not None and len(pedal) else None
    for t, d, q in feel.play(notes, tempo):
        dur = d
        if pc is not None and not q.o.get('dry'):
            nx = pc[pc > q.b + .02]
            up = float(tempo(nx[0])) + .05 if nx.size else t + d
            dur = max(d, up - t)
        dur = min(dur, 14)
        x, lead = I.note(q.p, q.v, dur, bright=-soft, detune=detune)
        # soundboard image: low strings left, high strings right, gently
        x = x * np.array([[1 - (q.p - 62) * .0045], [1 + (q.p - 62) * .0045]])
        add(out, x, t - lead)
    return out


def release_noise(notes, tempo, n, feel_seed=0, level=-44):
    """Tiny felt and key noises of an upright close to the ear."""
    r = np.random.default_rng(feel_seed)
    out = np.zeros((2, n))
    for q in notes:
        for b, g in ((q.b, 1.), (q.b + q.d, .55)):
            m = int(r.uniform(.018, .04) * SR)
            z = r.standard_normal((2, m)) * np.exp(-np.arange(m) / (m * .22))
            z = eq(z, ('bp', r.uniform(260, 620), .8)) * g * r.uniform(.5, 1.2)
            add(out, z, float(tempo(b)) + r.normal(0, .006) - .004, db(level) * 6)
    return out


def line(notes, tempo, n, feel, inst, legato=None, porta=0., vib=None, swell=2.5, double=0, trim_attack=0., breath=None, seed=0, bright=0., out=None):
    """One melodic voice. Touching notes are joined; long notes swell and relax. double: extra desks from neighbour samples."""
    out = np.zeros((2, n)) if out is None else out
    I = _inst(inst)
    if legato is None:          # skip just the slow start of the recorded attack when notes are slurred
        legato = float(np.clip(np.median([z.rise for z in I.zones]) * .95, .06, .32))
    r = np.random.default_rng(seed + 77)
    ev = feel.play(notes, tempo)
    for i, (t, d, q) in enumerate(ev):
        joined = i > 0 and t - (ev[i - 1][0] + ev[i - 1][1]) < .07 and q.p != ev[i - 1][2].p and not q.o.get('art')
        nxj = i + 1 < len(ev) and ev[i + 1][0] - (t + d) < .07 and not ev[i + 1][2].o.get('art')
        bend = None
        if joined and porta:
            iv = ev[i - 1][2].p - q.p
            k = np.clip(iv, -5, 5) * 100 * porta
            bend = [(0, k), (.045 + .02 * abs(iv) ** .5, 0)]
        sw = None
        if d > .55 and swell:
            pk = .42 if d < 1.6 else .5
            sw = [(0, -swell * .8 if not joined else -swell * .35), (pk, swell * .4), (.85, -swell * .3), (1, -swell * (.5 if nxj else 1.4))]
        vb = None
        if vib and d > .35:
            vb = (vib[0] * r.uniform(.94, 1.06), vib[1] * r.uniform(.8, 1.15), min(vib[2], d * .4))
        for k in range(double + 1):
            x, lead = I.note(q.p, q.v, d + (.07 if nxj else 0), legato=(legato if joined else trim_attack), bend=bend, swell=sw,
                             detune=0 if k == 0 else r.normal(0, 5), avoid=k, vib=vb, bright=bright)
            dt = 0 if k == 0 else r.uniform(.004, .022)
            if k:
                p = .35 * (1 if k % 2 else -1)
                x = np.stack([x[0] * (1 - p), x[1] * (1 + p)])
            add(out, x, t - lead + dt - (.02 if joined else 0), 1. if k == 0 else .62)
    return out


def pad(notes, tempo, n, feel, inst, swell=3., double=1, seed=0, att=.0, trim=0., out=None, legato=False):
    """Sustained chords or independent inner parts of a section."""
    out = np.zeros((2, n)) if out is None else out
    I = _inst(inst)
    r = np.random.default_rng(seed + 5)
    for t, d, q in feel.play(notes, tempo):
        sw = q.o.get('swell') or ([(0, -swell), (.4, 0), (.8, -swell * .25), (1, -swell * .9)] if swell and d > .5 else None)
        for k in range(double + 1):
            x, lead = I.note(q.p, q.v, d + .05, swell=sw, detune=0 if k == 0 else r.normal(0, 5), avoid=k, att=att, legato=trim)
            if k:
                p = .3 * (1 if k % 2 else -1)
                x = np.stack([x[0] * (1 - p), x[1] * (1 + p)])
            add(out, x, t - lead + (0 if k == 0 else r.uniform(.003, .025)), 1. if k == 0 else .6)
    return out


def bass(notes, tempo, n, feel, out=None, inst='bass', slides=.18, seed=0):
    """Upright pizzicato: let notes bloom into the next, small slides into some notes."""
    out = np.zeros((2, n)) if out is None else out
    I = _inst(inst)
    r = np.random.default_rng(seed)
    ev = feel.play(notes, tempo)
    for i, (t, d, q) in enumerate(ev):
        bend = None
        if q.v > .45 and i and r.random() < slides and d > .3:
            bend = [(0, -r.choice([70, 100, 140])), (.055, 0)]
        elif d > .5:
            bend = [(0, 9), (.12, 0)]
        x, lead = I.note(q.p, q.v, d * .98, bend=bend)
        add(out, x, t - lead)
    return out


def tines(notes, tempo, n, feel, seed=0, out=None, dur=3.5):
    out = np.zeros((2, n)) if out is None else out
    for i, (t, d, q) in enumerate(feel.play(notes, tempo)):
        x = kit.tine(q.p, q.v, seed * 1000 + int(q.p) * 7 + i % 3, dur)
        add(out, x * np.array([[1 - (q.p - 84) * .012], [1 + (q.p - 84) * .012]]), t)
    return out


def drums(events, n, tempo, feel, swing=None, out=None):
    """events: [(beat, name, vel)]"""
    out = np.zeros((2, n)) if out is None else out
    PAN = dict(ride=.35, hatfoot=-.3, hat=-.3, kick=0, snare=-.05, dig=-.05, edge=-.05, crash=-.35, splash=.3, tomlo=.3, tomhi=-.15, sleigh=.25, tri=.4)
    notes = [N(b, .25, 60, v, {'k': k}) for b, k, v in events]
    feel.roll = 0
    for t, d, q in feel.play(notes, tempo):
        x = kit.hits(q.o['k']).hit(q.v)
        p = PAN.get(q.o['k'], 0)
        x = np.stack([x[0], x[-1]]) * np.array([[1 - p * .6], [1 + p * .6]])
        add(out, x, t)
    return out
