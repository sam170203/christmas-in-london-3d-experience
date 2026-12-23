"""Classical part-writing helpers and the orchestral stage plan."""
import itertools
import numpy as np
from .score import N, name
from .theory import chord
from . import dsp
from .mix import Mix, write
from .paths import SR

TRI = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'sus': (0, 5, 7), 'sus2': (0, 2, 7), '7sus': (0, 5, 7, 10),
       'add9': (0, 4, 7, 2), 'maj9': (0, 4, 7, 11, 2), 'm9': (0, 3, 7, 10, 2), 'madd9': (0, 3, 7, 2), '9': (0, 4, 7, 10, 2), '9sus': (0, 5, 7, 10, 2), 'dim7': (0, 3, 6, 9), 'm7b5': (0, 3, 6, 10), '5': (0, 7), 'dim': (0, 3, 6), '7b9': (0, 4, 7, 10, 1), 'aug': (0, 4, 8)}


def harm(text, bar=4., start=0.):
    """Like theory.chart but classical symbols and explicit lengths: 'Am:1 B7:2 | Em |'"""
    out, t, last = [], start, None
    for b in text.strip().strip('|').split('|'):
        cs = b.split()
        if cs == ['%']:
            cs = last
        last = cs
        free = [c for c in cs if ':' not in c]
        used = sum(float(c.split(':')[1]) for c in cs if ':' in c)
        for c in cs:
            if ':' in c:
                c, d = c.split(':')
                d = float(d)
            else:
                d = (bar - used) / len(free)
            out.append((t, d, c))
            t += d
        assert abs((t - start) / bar - round((t - start) / bar)) < 1e-6, b
    return out


def pcs(sym):
    r, q, b = chord(sym)
    return [(r + i) % 12 for i in TRI[q]], b


def stack(sym, lo, hi, bass=True, omit=()):
    """Chord tones upward from `lo`; the lowest is the bass note."""
    p, b = pcs(sym)
    p = [x for i, x in enumerate(p) if i not in omit]
    out = [x for x in range(lo, hi + 1) if x % 12 in p]
    if bass:
        root = next(x for x in range(lo, lo + 12) if x % 12 == b)
        out = [root] + [x for x in out if x > root + 2]
    return out


def broken(ch, shape, lo=41, hi=84, v=.4, unit=None, accent=.05, vary=0, seed=0, omit=()):
    """Broken chords. shape: list of (offset in beats, index in the stack, length). Repeats every `unit` beats inside a chord."""
    r = np.random.default_rng(seed)
    out = []
    for b, d, c in ch:
        st = stack(c, lo, hi, omit=omit)
        u = unit or max(s[0] + s[2] for s in shape)
        k = 0
        while k * u < d - 1e-6:
            for o, i, ln in shape:
                if k * u + o >= d - 1e-6:
                    break
                j = i if (k == 0 or i) else (2 if len(st) > 2 else 0)
                out.append(N(b + k * u + o, ln, st[min(j, len(st) - 1)], v + (accent if o == 0 else 0) + r.normal(0, vary)))
            k += 1
    return out


def roll(sym, b, d, lo, hi, v=.4, spread=.05, step=.5):
    """Harp roll as single notes with increasing delays (seconds)."""
    st = stack(sym, lo, hi)
    return [N(b, d, p, v + i * .008, {'dt': i * spread}) for i, p in enumerate(st)]


def gliss(b0, b1, lo, hi, scale_pcs, v0=.25, v1=.5):
    ps = [p for p in range(lo, hi + 1) if p % 12 in scale_pcs] if lo < hi else [p for p in range(lo, hi - 1, -1) if p % 12 in scale_pcs]
    n = len(ps)
    return [N(b0 + (b1 - b0) * i / n, (b1 - b0) / n + .8, p, v0 + (v1 - v0) * i / n) for i, p in enumerate(ps)]


def inner(ch, mel, ranges=((55, 69), (48, 62)), below=2, seed=0, v=.45):
    """Inner parts that move as little as possible, complete the chord, stay under the tune and never grind against it.
    Dynamic programming over all placements. -> one note list per range (high to low), repeated notes tied."""
    segs = []
    for b, d, c in ch:
        ms = [m for m in mel if m.b < b + d - .05 and m.b + m.d > b + .05]
        segs.append((b, d, c, ms))
    states = []
    for b, d, c, ms in segs:
        p, bs = pcs(c)
        third = p[1] if len(p) > 1 else p[0]
        top = min((m.p for m in ms), default=99)
        cand = []
        for v3 in itertools.product(*[[x for x in range(a, z + 1) if x % 12 in p] for a, z in ranges]):
            if any(v3[i] <= v3[i + 1] for i in range(len(v3) - 1)):
                continue
            s = 0.
            if v3[0] > top - below:
                s += 3 + (v3[0] - top + below)
            for m in ms:
                w = min(m.b + m.d, b + d) - max(m.b, b)
                for x in v3:
                    if (m.p - x) % 12 in (1, 11):
                        s += 6 * w + 2
            got = {x % 12 for x in v3} | {m.p % 12 for m in ms if m.d >= .5} | {bs}
            s += 5 * (third not in got) + 1.0 * sum(q not in got for q in p[1:4])
            s += 2 * (sum(x % 12 == third for x in v3) > 1) + 1.5 * (len(set(v3)) < len(v3))
            for i in range(len(v3) - 1):
                g = v3[i] - v3[i + 1]
                s += (g > 12) * 2 + (g < 3) * 1.5
            s += .04 * sum(abs(x - (a + z) / 2) for x, (a, z) in zip(v3, ranges))
            cand.append((v3, s))
        states.append(cand or [(tuple(int((a + z) / 2) for a, z in ranges), 99)])
    cost, back = [s for _, s in states[0]], []
    for k in range(1, len(states)):
        nc, bk = [], []
        for v3, s in states[k]:
            opts = [cost[i] + sum(abs(x - y) * (.5 if abs(x - y) < 3 else .9) for x, y in zip(v3, u)) for i, (u, _) in enumerate(states[k - 1])]
            i = int(np.argmin(opts))
            nc.append(opts[i] + s)
            bk.append(i)
        cost = nc
        back.append(bk)
    i = int(np.argmin(cost))
    path = [i]
    for bk in reversed(back):
        i = bk[i]
        path.append(i)
    path = path[::-1]
    parts = [[] for _ in ranges]
    for (b, d, c, ms), cand, i in zip(segs, states, path):
        for q, x in zip(parts, cand[i][0]):
            if q and q[-1].p == x and abs(q[-1].b + q[-1].d - b) < 1e-6 and q[-1].d + d <= 6.01:
                q[-1].d += d
            else:
                q.append(N(b, d, x, v))
    return parts


def bassline(ch, lo=36, hi=52, v=.45, tie=True):
    out, prev = [], None
    for b, d, c in ch:
        bs = chord(c)[2]
        o = [x for x in range(lo, hi + 1) if x % 12 == bs]
        x = min(o, key=lambda q: abs(q - (prev if prev is not None else (lo + hi) / 2 - 2)))
        if tie and out and out[-1].p == x and abs(out[-1].b + out[-1].d - b) < 1e-6 and out[-1].d + d <= 6.01:
            out[-1].d += d
        else:
            out.append(N(b, d, x, v))
        prev = x
    return out


# ------------------------------------------------------------------ the stage
# name: (pan, width, equaliser, hall send)
SEATS = dict(
    violins=(-.38, .9, (('hp', 170), ('pk', 2600, .8, -1.5), ('hs', 7500, .7, -1.5)), .34), violins2=(-.18, .9, (('hp', 170), ('pk', 2600, .8, -1.5), ('hs', 7000, .7, -2)), .36),
    violas=(.12, .9, (('hp', 110), ('pk', 380, .9, -1.5), ('hs', 6500, .7, -1.5)), .34), celli=(.34, .9, (('hp', 58), ('pk', 260, .9, -2)), .30), basses=(.42, .8, (('hp', 34), ('pk', 180, .9, -1.5)), .24),
    violin=(-.2, .6, (('hp', 180), ('pk', 3000, .9, -2)), .36), cello=(.2, .7, (('hp', 60), ('pk', 240, 1, -2)), .34),
    harp=(-.45, .8, (('hp', 45), ('pk', 220, .8, -1.5), ('hs', 6000, .7, 1.5)), .34), piano=(0, .9, (('hp', 40), ('pk', 240, .8, -2)), .26), celesta=(-.3, .8, (('hp', 220), ('hs', 8000, .7, -1)), .42),
    flute=(-.1, .6, (('hp', 220), ('hs', 8000, .7, -2)), .42), oboe=(.08, .6, (('hp', 200), ('pk', 1400, 1.2, -1.5), ('hs', 7000, .7, -2)), .42), clarinet=(-.12, .6, (('hp', 130),), .42), bassoon=(.14, .6, (('hp', 60),), .40),
    horns=(-.28, .9, (('hp', 70), ('pk', 320, .9, -1.5)), .48), trumpets=(.24, .8, (('hp', 150), ('pk', 3200, .8, -1.5)), .42), trombones=(.36, .8, (('hp', 60), ('pk', 300, .9, -1)), .40), tuba=(.42, .7, (('hp', 34),), .34),
    timpani=(.05, .9, (('hp', 34),), .36), glock=(-.36, .8, (('hp', 400), ('hs', 9000, .7, -2)), .40), chimes=(-.3, .9, (('hp', 300),), .40), tubular=(.4, .9, (('hp', 150),), .46), perc=(.2, 1., (('hp', 120),), .40),
    choir=(0, 1.2, (('hp', 120), ('pk', 3000, .8, -1)), .55), box=(-.1, .8, (('hp', 200),), .34),
)


def stage(name_, tempo, seconds, parts, levels, room='hall', wet=1., over=None, tone=(), arc=None, target=-16., glue=True, extra=None, tail=1.2):
    """parts: {'violins': audio...}; a key like 'violins:hi' uses the seat before the colon. levels: LUFS of each stem before mastering."""
    M = Mix(seconds)
    for k, x in parts.items():
        if np.abs(x).max() < 1e-7:
            continue
        p, w, q, h = SEATS[k.split(':')[0]]
        o = (over or {}).get(k, {})
        M.add(k, x, levels[k], pan=o.get('pan', p), width=o.get('width', w), eq=tuple(q) + tuple(o.get('eq', ())), rev={o.get('room', room): h * wet * o.get('wet', 1.), **o.get('rev', {})})
    if arc:
        arc = [(float(tempo(q)), v) for q, v in arc]
    y = M.master(target, tone=tone, note=name_, arc=arc, glue=glue, tail=tail)
    write(name_, y)
    print(M.report, flush=True)
    return y
