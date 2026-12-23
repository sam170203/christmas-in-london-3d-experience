"""Chord symbols, rootless voicings with voice leading, comping, walking bass, clash checks."""
import re
import numpy as np
from .score import N, name, midi

ROOT = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
# chord tones (semitones over the root): guide tones first, then colour, in voicing priority
Q = {
    'maj9': (4, 11, 2, 7), 'maj7': (4, 11, 7, 2), 'maj13': (4, 11, 9, 2), 'maj7#11': (4, 11, 6, 2), '69': (4, 9, 2, 7), '6': (4, 9, 7, 2),
    '7': (4, 10, 7, 2), '9': (4, 10, 2, 7), '13': (4, 10, 9, 2), '7b9': (4, 10, 1, 7), '13b9': (4, 10, 9, 1), '7#9': (4, 10, 3, 8), '7#5': (4, 10, 8, 2),
    '7alt': (4, 10, 8, 3), '9#11': (4, 10, 6, 2), '7b13': (4, 10, 8, 1), '9sus': (5, 10, 2, 7), '13sus': (5, 10, 9, 2), '7sus': (5, 10, 7, 2),
    'm7': (3, 10, 7, 5), 'm9': (3, 10, 2, 7), 'm11': (3, 10, 5, 2), 'm6': (3, 9, 7, 2), 'm69': (3, 9, 2, 7), 'mmaj7': (3, 11, 7, 2), 'm7b5': (3, 10, 6, 5), 'dim7': (3, 9, 6, 11),
    '': (4, 7, 0, 2), 'm': (3, 7, 0, 2),
}
SCALE = {'maj': (0, 2, 4, 5, 7, 9, 11), 'min': (0, 2, 3, 5, 7, 9, 10), 'dom': (0, 2, 4, 5, 7, 9, 10), 'half': (0, 1, 3, 5, 6, 8, 10), 'dim': (0, 2, 3, 5, 6, 8, 9), 'alt': (0, 1, 3, 4, 6, 8, 10)}


def chord(sym):
    m = re.match(r'^([A-G])([#b]?)([^/]*)(?:/([A-G][#b]?))?$', sym)
    r = ROOT[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]]
    b = r if not m[4] else ROOT[m[4][0]] + {'#': 1, 'b': -1}.get(m[4][1:], 0)
    return r % 12, m[3], b % 12


def tones(sym):
    """all acceptable pitch classes of a chord incl. root and fifth"""
    r, q, b = chord(sym)
    s = {(r + i) % 12 for i in Q[q]} | {r, b}
    if not any(k in q for k in ('b5', '#5', 'alt', 'dim', '#11', 'b13', '#9')):
        s.add((r + 7) % 12)
    return s


def scale(sym):
    r, q, _ = chord(sym)
    k = 'half' if q == 'm7b5' else 'dim' if q == 'dim7' else 'min' if q.startswith('m') and not q.startswith('maj') else 'maj' if q.startswith(('maj', '6')) or q == '' else 'alt' if q in ('7alt', '7#9', '7b9', '7b13', '13b9') else 'dom'
    return {(r + i) % 12 for i in SCALE[k]}


def chart(text, bar=4., start=0.):
    """'F69 | Gm9 C13 | ...' -> [(beat, beats, symbol)]. '%' repeats the bar before."""
    out, t, last = [], start, None
    for b in text.strip().strip('|').split('|'):
        cs = b.split()
        if cs == ['%']:
            cs = last
        last = cs
        d = bar / len(cs)
        if bar == 3 and len(cs) == 2:
            ds = [2, 1]
        else:
            ds = [d] * len(cs)
        for c, dd in zip(cs, ds):
            out.append((t, dd, c))
            t += dd
    return out


def at(ch, beat):
    for b, d, c in ch:
        if b - 1e-6 <= beat < b + d - 1e-6:
            return c
    return ch[-1][2]


def voicing(sym, prev=None, centre=57, n=4, lo=48, hi=70):
    """Rootless close voicing nearest to the previous one, centred, no semitone at the bottom or top."""
    r, q, b = chord(sym)
    pcs = [(r + i) % 12 for i in Q[q][:n]]
    best, bs = None, 1e9
    for base in range(lo, hi - 5):
        if base % 12 not in pcs:
            continue
        v = sorted(p + 12 * int(np.ceil((base - p) / 12)) for p in pcs)
        if v[-1] > hi:
            continue
        s = abs(np.mean(v) - centre) * .8
        if prev:
            s += sum(min(abs(x - y) for y in prev) for x in v) + .6 * abs(v[-1] - prev[-1])
        if v[1] - v[0] == 1:
            s += 7                 # muddy
        if v[-1] - v[-2] == 1:
            s += 7                 # a minor second on top fights the tune
        if v[0] < 50 and v[1] - v[0] < 3:
            s += 4
        if s < bs:
            best, bs = v, s
    return best


def lead(ch, **k):
    out, p = [], None
    for b, d, c in ch:
        p = voicing(c, p, **k)
        out.append((b, d, c, p))
    return out


def clash(p, q):
    return (p - q) % 12 in (1, 11)


def avoid(voices, melody, beat, dur, keep=2):
    """Drop inner notes that grind a semitone against any melody note sounding in the span, or double it."""
    ms = [m.p for m in melody if m.b < beat + dur + .2 and m.b + m.d * .8 > beat + .05]
    out = [v for v in voices if not any(clash(v, m) for m in ms) and not any(v == m or v > m - 1 and v < m + 2 for m in ms)]
    return out if len(out) >= keep else [v for v in voices if not any(clash(v, m) for m in ms)][:3]


def comp(ch, patterns, melody=(), seed=0, v=.4, centre=57, bar=4., n=4, art=.55, vary=.05):
    """patterns: list of bars, each a list of (beat in bar, length, dv). Chosen per bar, never twice running."""
    r = np.random.default_rng(seed)
    vs, out, last = lead(ch, centre=centre, n=n), [], -1
    b, e = ch[0][0], ch[-1][0] + ch[-1][1]
    while b < e - 1e-6:
        k = int(r.integers(len(patterns)))
        if k == last and len(patterns) > 1:
            k = (k + 1) % len(patterns)
        last = k
        for q, d, dv in patterns[k]:
            t = b + q
            # an off-beat just before a chord change anticipates it
            look = t + (.5 if (t % 1) > .4 else 0)
            v4 = next((x[3] for x in vs if x[0] - 1e-6 <= look < x[0] + x[1] - 1e-6), vs[-1][3])
            for p in avoid(v4, melody, t, d):
                out.append(N(t, d, p, v + dv + r.normal(0, vary), {'len': art if d <= .6 else .92}))
        b += bar
    return out


def walk(ch, seed=0, lo=28, hi=50, v=.62, bar=4., two=False, ghosts=.12, start=33):
    """Walking bass: roots on changes, chord and scale tones between, chromatic or fifth approach into the next root."""
    r = np.random.default_rng(seed)
    out, prev, dirn = [], start, 1

    def near(pc, ref, low=lo, high=hi):
        c = [p for p in range(low, high + 1) if p % 12 == pc]
        return min(c, key=lambda p: abs(p - ref) + (6 if p == ref else 0))
    for i, (b, d, sym) in enumerate(ch):
        rt, q, bs = chord(sym)
        nxt = chord(ch[i + 1][2])[2] if i + 1 < len(ch) else bs
        beats = int(round(d))
        same = i > 0 and ch[i - 1][2] == sym
        first = near(bs, prev + 2 * dirn)
        if same and r.random() < .6:
            first = near((rt + (7 if (rt + 7) % 12 in tones(sym) else Q[q][0])) % 12, prev)
        line = [first]
        if two:
            out.append(N(b, min(d, bar / 2) * .98, first, v))
            if d >= bar - 1e-6:
                fifth = near((rt + (6 if 'b5' in q or 'dim' in q else 7)) % 12, first - 3)
                out.append(N(b + bar / 2, bar / 2 * .9, fifth, v - .08))
            prev = out[-1].p
            continue
        tgt = near(nxt, first + (3 if first < (lo + hi) / 2 else -3))
        if beats > 1:
            ap = [tgt - 1, tgt + 1, near((nxt + 7) % 12, first)]
            w = np.array([.42, .38, .2]) if tgt != first else np.array([.35, .3, .35])
            a = int(ap[int(r.choice(3, p=w))])
            a = min(max(a, lo - 1), hi + 1)
            mid = beats - 2
            pool = sorted(p for p in range(lo, hi + 1) if p % 12 in tones(sym))
            sc = sorted(p for p in range(lo, hi + 1) if p % 12 in scale(sym))
            cur = first
            for k in range(mid):
                goal = cur + (a - cur) * (k + 1) / (mid + 1)
                if abs(a - first) < 3:              # little distance to travel: make an arch
                    goal = first + (5 if first < (lo + hi) / 2 else -5) * (1 if k < mid - 1 or mid == 1 else .6)
                src = pool if k % 2 == 0 or r.random() < .5 else sc
                c = [p for p in src if p != cur and p != a]
                cur = min(c, key=lambda p: abs(p - goal) + (.8 if abs(p - cur) > 7 else 0) + r.random() * 1.2)
                line.append(cur)
            line.append(a)
        for k, p in enumerate(line):
            o = {}
            out.append(N(b + k, .96, p, v + (.04 if k % 2 else 0) + (.03 if k == 0 else 0), o))
            if r.random() < ghosts and k in (1, 3):
                out.append(N(b + k + .5, .3, p, v - .34, {'len': .5}))
                out[-2].d = .5
        dirn = 1 if line[-1] < (lo + hi) / 2 else -1
        prev = line[-1]
    return out


# ------------------------------------------------------------------ critic
def clashes(notes, allow=(), minlen=.12, tempo=None):
    """Semitone / minor-ninth collisions that last: [(beat, pitch, pitch)]. `allow` = pitch class pairs that are meant."""
    ns = sorted(notes, key=lambda n: n.b)
    out = []
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            if b.b >= a.b + a.d - .02:
                break
            iv = abs(a.p - b.p)
            ov = min(a.b + a.d, b.b + b.d) - b.b
            if iv in (1, 13) and ov > minlen:
                pr = tuple(sorted((int(a.p) % 12, int(b.p) % 12)))
                if pr not in allow:
                    out.append((round(b.b, 2), name(a.p), name(b.p), round(ov, 2)))
    return out
