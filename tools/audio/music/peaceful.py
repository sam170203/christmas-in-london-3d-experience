"""Programme 2: piano, harp, celesta and soft strings. Own arrangements of public-domain carols."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from lib.score import N, parse, Tempo, Feel, shift, cut, phrase, dynamics, end, metre
from lib.arrange import harm, broken, inner, bassline, stage, roll, gliss, stack, pcs
from lib import player as P, kit
from lib.paths import SR

SCORE_ONLY = False
FELT = dict(soft=7)


def spans(a, b, step):
    return [(x, x + step) for x in np.arange(a, b, step)]


def strings(mel, inn, bs, tempo, n, seed, double=1, mel_inst='violins', swell=3.):
    """violins / violins2 / violas / celli / basses from a tune, two or three inner parts and a bass."""
    F = lambda i: Feel(seed + i, .012, .010, .02, .0)
    out = {}
    if mel:
        out['violins'] = P.line(mel, tempo, n, F(0), mel_inst, double=double, swell=swell, seed=seed)
    names = ['violins2', 'violas', 'celli']
    if len(inn) == 2:
        names = ['violas', 'celli']
    for i, (k, q) in enumerate(zip(names, inn)):
        out[k] = P.line(q, tempo, n, F(i + 1), 'violins' if k == 'violins2' else k, double=double, swell=swell, seed=seed + i + 1)
    if bs:
        lo = [q.copy(p=q.p - 12 if q.p - 12 >= 28 else q.p) for q in bs]
        k = P.line(bs, tempo, n, F(7), 'celli', double=0, swell=swell, seed=seed + 7)
        out['celli'] = out.get('celli', 0) + k * .8
        out['basses'] = P.line(lo, tempo, n, F(8), 'basses', double=0, swell=swell, seed=seed + 8)
    return out


def ped(ch):
    return sorted({round(c[0], 3) for c in ch})


# ------------------------------------------------------------------ In the Bleak Midwinter (Holst, 1906)
def bleak():
    V = 'F:2 F/A:2 | Dm7 | Gm/Bb:2 F/A:2 | Gm7 C7 | F:2 F/A:2 | Dm7 | Bb6:2 C7:2 | F | Bb/D Bb/F | Bb Dm7 | F/A Bbmaj7 | C7sus C | F:2 F/A:2 | Dm7 | Bb6:2 C7:2 |'
    I = 'F | Bb/F |'
    ch = harm(I + V + 'F |' + 'F Dm7 | Bb C7sus |' + V + 'F |' + 'Bbmaj7/F | F | F |')
    L = 4. * 39
    a, m, b = 8., 8 + 64., 8 + 64 + 8.
    tempo = Tempo([(0, 62), (a, 66), (b, 69), (L, 64)], L, phrases=[(x, x + 16, .06) for x in (a, a + 16, a + 32, a + 48, b, b + 16, b + 32, b + 48)], rits=[(4, 8, .14), (a + 60, a + 64, .12), (m + 5, m + 8, .12), (b + 58, b + 64, .16), (L - 12, L - 3, .3)])
    tune = '''A4:1.5 Bb4:.5 C5:1 A4:1 | G4:2 F4:2 | G4:1.5 A4:.5 G4:1 D4:1 | G4:4 | A4:1.5 Bb4:.5 C5:1 A4:1 | G4:2 F4:2 | G4:1 A4:1 G4:1.5 F4:.5 | F4:4 |
              Bb4:1.5 A4:.5 Bb4:1 C5:1 | D5:1 D5:1 A4:2 | C5:1 A4:1 G4:1 F4:1 | E4:4 | A4:1.5 Bb4:.5 C5:1 A4:1 | G4:2 F4:2 | G4:1 A4:1 G4:1.5 F4:.5 | F4:4 |'''
    m1 = parse(tune, a, 4, .46)
    # verse 1: a tenor thumb line under the tune, and slow broken tenths in the left hand
    thumb = parse('''F4:2 F4:2 | D4:2 D4:2 | D4:3 r:1 | D4:2 E4:2 | F4:2 F4:2 | D4:2 A3:2 | D4:2 E4:2 | A3:4 |
                     F4:2 F4:1 F4:1 | F4:2 F4:2 | F4:2 D4:2 | C4:2 C4:2 | F4:2 F4:2 | D4:2 A3:2 | D4:2 E4:2 | C4:2 A3:2 |''', a, 4, .29)
    lh = broken([c for c in ch if a <= c[0] < m], [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 2, .5)], 38, 60, .27, 2, .05, .015, 1)
    lh = [q for q in lh if not any(abs(q.b - t.b) < .01 and q.p == t.p for t in thumb + m1)]
    intro = parse('r:1 C5:.5 F5:.5 A5:1 G5:1 | r:1 Bb4:.5 D5:.5 G5:1.5 F5:.5 |', 0, 4, .34) + broken(ch[:2], [(0, 0, 1), (1, 2, 1), (2, 3, 1), (3, 2, 1)], 41, 62, .26, 4)
    inter = parse('A5:1.5 C6:.5 F5:2 | D5:1 F5:1 G5:1.5 E5:.5 |', m, 4, .36)
    inter_lh = broken([c for c in ch if m <= c[0] < b], [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 2, .5)], 38, 60, .27, 2)
    # verse 2: strings; the third line opens out an octave higher
    m2 = parse(tune, b, 4, .46)
    hi = [q.copy(p=q.p + 12) for q in m2 if b + 32 <= q.b < b + 48]
    vln = [q for q in m2 if q.b < b + 32] + hi
    vln = dynamics(phrase(vln, spans(b, b + 48, 8), .10), [(b, -.04), (b + 24, .02), (b + 38, .16), (b + 48, .0)])
    c2 = [c for c in ch if b <= c[0] < b + 64]
    inn = inner(c2, m2, ((57, 69), (50, 64), (45, 57)), v=.4)
    for q in inn:
        dynamics(q, [(b, -.04), (b + 38, .12), (b + 48, -.02), (b + 64, -.06)])
    bs = dynamics(bassline(c2, 38, 53, .42), [(b, -.04), (b + 38, .1), (b + 50, -.04)])
    tail_ch = [c for c in ch if c[0] >= b + 64]
    tail = [N(b + 64, 11, p, .26) for p in (65, 60, 57)]
    harp = broken([c for c in c2 if c[0] < b + 60], [(0, 0, 1), (.5, 1, 1), (1, 2, 1), (1.5, 3, .5)], 41, 77, .36, 2, .05, .02, 3) + broken([c for c in c2 if b + 32 <= c[0] < b + 48], [(0, 5, .5), (.5, 6, .5), (1, 7, .5), (1.5, 6, .5)], 41, 89, .32, 2)
    m3 = [q.copy(v=.44) for q in m2 if q.b >= b + 48]
    th3 = [q.copy(b=q.b - a + b, v=.28) for q in thumb if q.b >= a + 48]
    lh3 = broken([c for c in c2 if c[0] >= b + 48], [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 2, .5)], 38, 60, .26, 2)
    cel = parse('r:4 | r:1 A5:.5 C6:.5 D6:1 C6:1 | r:4 | r:1 A5:.5 C6:.5 F6:2 |', b + 48, 4, .36) + parse('r:1 D6:1 A6:2 | r:1 C6:1 A6:2 | F6:4 |', b + 64, 4, .3)
    end_p = parse('[D4,A4]:2 G4:1.5 F4:.5 | F4:4 | r:4 |', b + 64, 4, .36) + broken(tail_ch[:2], [(0, 0, 1), (1, 2, 1), (2, 3, 1), (3, 2, 1)], 41, 62, .24, 4) + roll('Fadd9', L - 4, 9, 41, 77, .16, .085)
    piano = intro + metre(phrase(m1, spans(a, m, 8), .10), 4) + thumb + lh + inter + inter_lh + phrase(m3, spans(b + 48, b + 64, 8), .08) + th3 + lh3 + end_p
    allp = piano + vln + sum(inn, []) + harp + cel
    info = dict(tempo=tempo, all=allp, mel=dict(v1=m1, v2=m2), refs=dict(v1=('bleak', None)))
    if SCORE_ONLY:
        return info
    total = float(tempo(L)) + 6
    n = int(total * SR)
    st = strings(vln, inn, bs + tail_ch and bs, tempo, n, 100, 2)
    st['violas'] = P.pad(tail, tempo, n, Feel(120), 'violas', 4, 1, 3, out=st['violas'])
    parts = dict(
        piano=P.keys(piano, tempo, n, Feel(101, .012, .010, .022, 0, .010, .010), 'piano', pedal=ped(ch), **FELT) + P.release_noise(m1 + lh, tempo, n, 3) * .5,
        harp=P.keys(harp, tempo, n, Feel(102, .010, .008, .03, 0, .01), 'harp'), celesta=P.keys(cel, tempo, n, Feel(103, .010, .008, .03), 'celesta'), **st)
    stage('peaceful_bleak_midwinter', tempo, total, parts, dict(piano=-20, harp=-28, celesta=-31, violins=-23, violins2=-27, violas=-26, celli=-26, basses=-30),
          over=dict(piano=dict(room='parlour', wet=1.2, rev={'hall': .10}, eq=(('hs', 5200, .6, -4),))), arc=[(0, -1), (a, 0), (m, 0), (b, 0), (b + 40, 1.5), (b + 48, 0), (L, -1)])
    return info


# ------------------------------------------------------------------ Coventry Carol (1591)
def coventry():
    R = 'Em:2 B/D#:1 | Em:2 Em/G:1 | Am6 | B | Em:1 D/F#:1 Em/G:1 | Am:1 Bm:2 | Em:2 Em/G:1 | D/F#:2 G:1 | Bm:2 Em:1 | Bm/D:2 C:1 | B | Em:1 D/F#:1 Em/G:1 | Am:1 B:2 |'
    I = 'Em | Cmaj7/E | Em | Bm/D |'
    ch = harm(I + R + 'E |' + R + 'E |' + R + 'E |' + R + 'E |' + 'Am6/E | E | Am6/E | E | E |', 3)
    v = [12. + 42 * i for i in range(4)]
    e = v[3] + 42
    L = e + 15
    tempo = Tempo([(0, 88), (v[1], 93), (v[2], 95), (v[3], 97), (e, 92), (L, 88)], L, phrases=[(x + o, x + o + w, .06) for x in v for o, w in ((0, 12), (12, 9), (21, 12), (33, 9))], rits=[(9, 12, .12)] + [(x + 38, x + 42, .16) for x in v] + [(L - 10, L - 2, .3)])
    tune = '''E4:1 E4 D#4 | E4:2 G4:1 | F#4:1.5 F#4:.5 E4:.5 E4:.5 | D#4:3 | E4:1 F#4 G4 | A4:1 F#4:2 | E4:2 B4:1 | A4:1.5 A4:.5 G4:.5 G4:.5 | F#4:2 G4:1 | F#4:2 E4:1 | D#4:3 | E4:1 F#4 G4 | A4:1 F#4:2 | G#4:3 |'''
    t2 = tune.replace('E4:1 F#4 G4 | A4:1 F#4:2 | G#4:3 |', 'E4:1 D#4 E4 | A4:1 F#4:2 | G#4:3 |')
    m1 = parse(tune, v[0], 3, .5)
    m2 = parse(t2, v[1], 3, .48, tr=-12)
    m3 = parse(t2, v[2], 3, .46, tr=12)
    m4 = parse(tune, v[3], 3, .5, tr=12)
    sec = lambda i: [c for c in ch if v[i] <= c[0] < v[i] + 42]
    drone = [N(0, 6, 40, .3), N(6, 6, 40, .3), N(0, 6, 47, .26), N(6, 6, 47, .26)] + [N(v[0] + x, 6, p, .26) for x in range(0, 42, 6) for p in (40, 47)]
    drone = [q for q in drone if q.b < v[0] or not (q.b - v[0]) in (6, 30)]     # bare fifth rests while the tune sits on the dominant
    hi0 = parse('B4:1 E5 G5 | B5:2 G5:1 | B4:1 E5 G5 | F#5:3 |', 0, 3, .4)
    lh0 = broken(ch[:4], [(0, 0, 1), (1, 1, 1), (2, 2, 1)], 40, 64, .34, 3)
    h1 = m1 + [q for q in broken(sec(0), [(0, 0, 1), (.5, 1, .5), (1, 2, 1)], 40, 62, .32, 3)] + broken([c for c in sec(0) if c[1] >= 2], [(1.5, 2, .5), (2, 3, 1)], 40, 62, .26, 3)
    h2 = broken(sec(1), [(0, 0, .5), (.5, 1, .5), (1, 2, .5), (1.5, 3, .5), (2, 4, .5), (2.5, 3, .5)], 52, 84, .36, 3, .04, .02, 4)
    h3 = broken(sec(2), [(0, 0, 1), (.5, 2, .5), (1, 3, .5), (1.5, 2, .5), (2, 1, .5), (2.5, 2, .5)], 40, 69, .33, 3, .05, .02, 5)
    h4 = broken(sec(3), [(0, 0, .5), (.5, 1, .5), (1, 2, .5), (1.5, 3, .5), (2, 4, .5), (2.5, 5, .5)], 40, 84, .38, 3, .06, .02, 6)
    hend = parse('B4:1 E5 G#5 | B5:3 | A4:1 C5 F#5 | E5:3 |', e, 3, .36) + broken([c for c in ch if e <= c[0] < L - 3], [(0, 0, 1), (1, 1, 1), (2, 2, 1)], 40, 62, .3, 3) + roll('E', L - 3, 8, 40, 80, .19, .09)
    in2 = inner(sec(1), m2, ((57, 69), (55, 64)), below=-24, v=.36)
    in3 = inner(sec(2), [q.copy(p=q.p - 12) for q in m3], ((59, 72), (52, 66), (47, 59)), below=0, v=.36)
    in4 = inner(sec(3), m4, ((64, 76), (55, 69), (47, 60)), below=2, v=.42)
    b3, b4 = bassline(sec(2), 40, 52, .36), bassline(sec(3), 38, 52, .42)
    vl4 = dynamics(phrase(m4, spans(v[3], e, 12), .10), [(v[3], 0), (v[3] + 24, .10), (e - 6, .02), (e, -.08)])
    hum = [N(e, 12, p, .24) for p in (64, 56, 52)] if False else [N(e + 3, 9, p, .22) for p in (68, 64, 59)]
    desc = parse('B5:3 | r:3 | A5:2 G5:1 | F#5:3 | r:3 | r:3 | G5:2 E5:1 | F#5:2 D5:1 | D5:2 E5:1 | B5:2 A5:1 | F#5:3 | r:3 | r:3 | B5:3 |', v[1], 3, .36)
    allp = hi0 + lh0 + h1 + h2 + h3 + h4 + hend + m2 + m3 + vl4 + in2[0] + in2[1] + sum(in3 + in4, []) + desc
    info = dict(tempo=tempo, all=allp, mel=dict(v1=m1, v4=m4))
    if SCORE_ONLY:
        return info
    total = float(tempo(L)) + 6
    n = int(total * SR)
    s2 = P.line(phrase(m2, spans(v[1], v[2], 12), .10), tempo, n, Feel(201, .012, .01, .02), 'celli', double=1, seed=21)
    s2v = P.line(phrase(m2, spans(v[1], v[2], 12), .10), tempo, n, Feel(202, .012, .01, .02), 'violas', double=0, seed=22) if False else 0
    s3 = strings(None, in3, b3, tempo, n, 230, 1)
    s4 = strings(vl4, in4, b4, tempo, n, 240, 2)
    st = {k: s3.get(k, 0) * .8 + s4.get(k, 0) for k in set(s3) | set(s4)}
    st['violas'] = st['violas'] + P.line(in2[0], tempo, n, Feel(203), 'violas', double=1, seed=23) * .7 + P.line(in2[1], tempo, n, Feel(204), 'violas', double=0, seed=24) * .6
    st['celli'] = st['celli'] + s2 * 1.25 + P.pad(drone, tempo, n, Feel(205), 'celli', 3, 0, 25, trim=.05) * .5
    st['violins2'] = P.pad(hum, tempo, n, Feel(206), 'violins', 4, 1, 26, out=st['violins2'])
    parts = dict(
        harp=P.keys(hi0 + lh0 + h1 + h2 + h3 + h4 + hend, tempo, n, Feel(207, .010, .009, .03, 0, .014, .006), 'harp'),
        flute=P.line(phrase(m3, spans(v[2], v[3], 12), .10), tempo, n, Feel(208, .012, .012, .02), 'flute', vib=(4.8, 8, .4), swell=3, seed=27),
        clarinet=P.line(desc, tempo, n, Feel(209, .012, .012, .02), 'clarinet', swell=3.5, seed=28),
        celesta=P.keys([q.copy(v=q.v - .1) for q in cut(m4, v[3] + 21, v[3] + 42)] + parse('r:3 | r:1 G#6:1 B6:1 | r:3 | r:1 G#6:1 B6:1 |', e, 3, .3), tempo, n, Feel(210), 'celesta'), **st)
    stage('peaceful_coventry_carol', tempo, total, parts, dict(harp=-20.5, flute=-22.5, clarinet=-28, celesta=-31, violins=-22.5, violins2=-26.5, violas=-26, celli=-23.5, basses=-29.5), room='church', wet=.62,
          arc=[(0, 0), (v[1], 0), (v[2], 0), (v[3], .8), (v[3] + 30, 1.5), (e, 0), (L, -1)])
    return info


# ------------------------------------------------------------------ O Holy Night (Adam, 1847)
def oholy():
    V1 = 'D | D/F# | G | D | D | D | A7 | D | D |'
    V2 = 'D | D/F# | G | D | F#m/C# | F#m/C# | C#7 | F#m | F#m:1.5 A7:1.5 |'
    V3 = 'A7 | A7/C# | D | D | A7 | A7/C# | D | D |'
    C1 = 'Bm | Bm/A | F#m | F#m | Em | Em/G | Bm | Bm:1.5 A:1.5 |'
    C2 = 'D | A/C# | Bm | G | D/A | A7 | D | D/F# | A7sus:1.5 A7:1.5 | A7/G | D/F# | Gm6 | D/A | A7 | G/D | D |'
    ch = harm('D | G/D | D | A7sus |' + V1 + V2 + V3 + C1 + C2 + 'G/D | D | D |', 3)
    v1, v2, v3 = 12., 12 + 27., 12 + 54.
    c1 = v3 + 24
    c2 = c1 + 24
    e = c2 + 48
    L = e + 9
    tempo = Tempo([(0, 84), (v1, 86), (v3, 90), (c1, 88), (c2, 90), (c2 + 36, 86), (L, 80)], L, phrases=[(x, x + 12, .05) for x in np.arange(v1, c1, 13.5)] + [(x, x + 12, .05) for x in np.arange(c1, e, 12)], rits=[(9, 12, .16), (v3 - 3, v3, .12), (c1 - 3, c1, .16), (c2 - 2, c2, .12), (c2 + 30, c2 + 33, .1), (c2 + 36, c2 + 45, .22), (L - 9, L - 2, .3)])
    t1 = '''F#4:1.5 F#4:1 F#4:.5 | A4:2.5 A4:.5 | B4:1 B4:.5 G4:1 B4:.5 | D5:3 | A4:1 A4:.5 F#4:1 E4:.5 | D4:1.5 F#4:1 G4:.5 | A4:1.5 G4:1 E4:.5 | D4:3 | r:3 |
            F#4:1.5 F#4:1 F#4:.5 | A4:2.5 A4:.5 | B4:1 B4:.5 G4:1 B4:.5 | D5:3 | A4:1 A4:.5 G#4:1 F#4:.5 | C#5:1.5 A4:1 B4:.5 | C#5:1.5 D5:1 C#5:.5 | F#4:3 | r:2.5 A4:.5 |
            A4:1.5 B4:1.5 | E4:1.5 A4:1.5 | B4:1 A4:.5 D5:1 F#4:.5 | B4:1.5 A4:1 A4:.5 | A4:1.5 B4:1.5 | E4:1.5 A4:1.5 | B4:1 A4:.5 D5:1 F#4:.5 | A4:2.5 r:.5 |'''
    t2 = '''D5:3~ | D5:1 r:.5 C#5:1 B4:.5 | C#5:3~ | C#5:1 r:.5 C#5:1.5 | E5:3~ | E5:.5 r:.5 B4:.5 B4:1 B4:.5 | D5:3~ | D5:1.5 r:1 D5:.5 |
            F#5:3 | E5:2.5 A4:.5 | D5:3~ | D5:1 r:.5 C#5:1 B4:.5 | A4:3~ | A4:.5 r:.5 A4:.5 B4:1 A4:.5 | A4:3~ | A4:1 r:.5 D5:1.5 | E5:3~ | E5:1 r:.5 A4:1.5 | A5:3~ | A5:1 F#5:.5 E5:1.5 | D5:2.5 r:.5 | C#5:1.5 D5:1 E5:.5 | D5:6 |'''
    m1 = parse(t1, v1, 3, .47)
    m2 = parse(t2, c1, 3, .5)
    m2 = dynamics(m2, [(c1, .0), (c1 + 18, .10), (c2, .20), (c2 + 12, .10), (c2 + 24, .14), (c2 + 32, .26), (c2 + 40, .08), (e, -.05)])
    sh = [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 4, .5), (2, 3, .5), (2.5, 2, .5)]
    half = [(0, 0, .5), (.5, 2, .5), (1, 3, .5)]
    lh = broken([c for c in ch if c[0] < c1 and c[1] > 2], sh, 38, 66, .27, 3, .06, .015, 7) + broken([c for c in ch if c[0] < c1 and c[1] < 2], half, 38, 66, .27, 1.5)
    lh = [q for q in lh if not any(abs(q.b - m.b) < .01 and (q.p == m.p) for m in m1) and not any(m.b <= q.b < m.b + m.d and q.p > m.p - 3 for m in m1)]
    intro = parse('F#5:1.5 A5:1 F#5:.5 | B5:1.5 G5:1.5 | A5:1 F#5:.5 D5:1 F#5:.5 | E5:3 |', 0, 3, .36)
    thumb = [N(m.b, m.d, m.p - 9 if (m.p - 9) % 12 in pcs(next(c[2] for c in reversed(ch) if c[0] <= m.b + 1e-6))[0] else m.p - 8, .27) for m in m1 if m.d >= 1.5 and m.p > 66]
    thumb = [q for q in thumb if int(q.p) % 12 in pcs(next(c[2] for c in reversed(ch) if c[0] <= q.b + 1e-6))[0]]
    cel = parse('r:3 | r:3 | r:3 | r:.5 F#6:.5 A6 D7:1.5 |', v1, 3, .34) + parse('r:1 A6:.5 F#6 D6 A5 | F#6:3 |', v1 + 21, 3, .34) + parse('r:.5 F#6:.5 A6 D7:1.5 |', v2 + 9, 3, .34) + parse('r:.5 C#6:.5 F#6 A6:1.5 |', v2 + 21, 3, .32) \
        + parse('E6:.5 C#6 A5 G6:1.5 | r:3 | F#6:.5 D6 A5 F#6:1.5 | r:3 | E6:.5 C#6 A5 G6:1.5 | r:3 | F#6:.5 D6 A5 F#6:1.5 | D6:.5 F#6 A6 D7:1.5 |', v3, 3, .3)
    # strings creep in under "a thrill of hope", then carry the chorus
    c3 = [c for c in ch if v3 <= c[0] < c1]
    pads = inner(c3, m1, ((55, 66), (50, 62)), v=.3)
    for q in pads:
        dynamics(q, [(v3, -.10), (c1, .08)])
    cc = [c for c in ch if c1 <= c[0] < e]
    inn = inner(cc, m2, ((61, 74), (55, 67), (47, 60)), v=.42)
    arcv = [(c1, -.04), (c1 + 18, .06), (c2, .14), (c2 + 14, .04), (c2 + 32, .20), (c2 + 42, .02), (e, -.08)]
    for q in inn:
        dynamics(q, arcv)
    bs = dynamics(bassline(cc, 38, 52, .42), arcv)
    pno = broken([c for c in cc if c[1] > 2], sh, 38, 74, .34, 3, .06, .02, 9) + broken([c for c in cc if c[1] < 2], half, 38, 74, .34, 1.5)
    hp = broken([c for c in cc if c[1] > 2 and c[0] >= c2], [(0, 2, .5), (.5, 3, .5), (1, 4, .5), (1.5, 5, .5), (2, 6, .5), (2.5, 7, .5)], 50, 92, .4, 3, .03, .02, 10) + gliss(c2 + 28.2, c2 + 30, 57, 93, pcs('D')[0] + [4, 11], .2, .42)
    end_n = parse('r:.5 G5:.5 B5 D6:1.5 | r:.5 F#5:.5 A5 D6:1.5 | r:3 |', e, 3, .34)
    end_p = broken([c for c in ch if e <= c[0] < e + 6], sh, 38, 66, .24, 3) + roll('D', e + 6, 8, 38, 78, .16, .08)
    tail = [N(e, 8, p, .24) for p in (66, 62, 57)]
    horn = [q.copy(v=q.v - .1) for q in inn[2] if q.b >= c2]
    piano = intro + metre(phrase(m1, spans(v1, c1, 12), .10), 3) + thumb + lh + pno + end_p
    allp = piano + m2 + sum(pads + inn, []) + hp + cel + end_n
    info = dict(tempo=tempo, all=allp, mel=dict(verse=m1, chorus=m2), refs=dict(verse=('abc:O Holy', (0, 72)), chorus=('abc:O Holy', (72, 200))))
    if SCORE_ONLY:
        return info
    total = float(tempo(L)) + 6
    n = int(total * SR)
    st = strings(phrase(m2, spans(c1, e, 12), .06), inn, bs, tempo, n, 300, 2)
    lo8 = P.line([q.copy(p=q.p - 12, v=q.v - .08) for q in m2 if q.b >= c2], tempo, n, Feel(330), 'celli', double=1, seed=33)
    st['celli'] = st['celli'] + lo8 * .8 + P.line(pads[1], tempo, n, Feel(331), 'celli', double=1, seed=34)
    st['violas'] = P.pad(tail, tempo, n, Feel(333), 'violas', 4, 1, 36, out=st['violas'] + P.line(pads[0], tempo, n, Feel(332), 'violas', double=1, seed=35))
    parts = dict(
        piano=P.keys(piano, tempo, n, Feel(301, .012, .010, .022, 0, .012, .010), 'piano', pedal=ped(ch), soft=5) + P.release_noise(m1, tempo, n, 4) * .4,
        harp=P.keys(hp, tempo, n, Feel(302, .008, .006, .03), 'harp'), celesta=P.keys(cel + end_n, tempo, n, Feel(303, .008, .006, .03), 'celesta'),
        horns=P.line(horn, tempo, n, Feel(304), 'horns', swell=3, seed=37), **st)
    stage('peaceful_o_holy_night', tempo, total, parts, dict(piano=-20.5, harp=-27, celesta=-29.5, violins=-20.5, violins2=-25, violas=-25, celli=-23.5, basses=-28, horns=-29),
          over=dict(piano=dict(room='parlour', rev={'hall': .10}, eq=(('hs', 5200, .6, -2.5),))), arc=[(0, 0), (v1, 0), (v3, 0), (c1, -.5), (c2, .8), (c2 + 34, 1.5), (e, -.5), (L, -1)])
    return info


# ------------------------------------------------------------------ Greensleeves / What Child Is This (16th century)
def greensleeves():
    A = 'Em:1.5 G:1.5 | D:1.5 D/F#:1.5 | Em:1.5 C:1.5 | B | Em:1.5 G:1.5 | D:1.5 D/F#:1.5 | Em:1.5 B:1.5 | Em |'
    B = 'G:1.5 G/B:1.5 | D:1.5 D/F#:1.5 | Em:1.5 C:1.5 | B | G:1.5 G/B:1.5 | D:1.5 D/F#:1.5 | Em:1.5 B:1.5 | Em |'
    ch = harm('Em | Cmaj7 | Em | B |' + (A + B) * 3 + 'Cmaj7 | Em/B | Am6 | E | E |', 3)
    c = [12. + 48 * i for i in range(3)]
    e = c[2] + 48
    L = e + 15
    tempo = Tempo([(0, 86), (c[1], 90), (c[2], 92), (e, 86), (L, 80)], L, phrases=[(x + o, x + o + 12, .06) for x in c for o in (0, 12, 24, 36)], rits=[(9, 12, .14)] + [(x + 44.5, x + 48, .14) for x in c] + [(L - 12, L - 3, .3)])
    A1 = 'E4:.5! | G4:1 A4:.5 B4:.75 C5:.25 B4:.5 | A4:1 F#4:.5 D4:.75 E4:.25 F#4:.5 | G4:1 E4:.5 E4:.75 D#4:.25 E4:.5 | F#4:1 D#4:.5 B3:1 E4:.5! | G4:1 A4:.5 B4:.75 C5:.25 B4:.5 | A4:1 F#4:.5 D4:.75 E4:.25 F#4:.5 | G4:.75 F#4:.25 E4:.5 D#4:.75 C#4:.25 D#4:.5 | E4:3 |'
    B1 = 'D5:1.5 D5:.75 C#5:.25 B4:.5 | A4:1 F#4:.5 D4:.75 E4:.25 F#4:.5 | G4:1 E4:.5 E4:.75 D#4:.25 E4:.5 | F#4:1 D#4:.5 B3:1.5 | D5:1.5 D5:.75 C#5:.25 B4:.5 | A4:1 F#4:.5 D4:.75 E4:.25 F#4:.5 | G4:.75 F#4:.25 E4:.5 D#4:.75 C#4:.25 D#4:.5 | E4:2.5'
    full = lambda s, v, tr: parse(A1 + B1 + ' r:.5 |', s - .5, 3, v, tr=tr, pickup=.5)
    m1, m2, m3 = full(c[0], .5, 12), full(c[1], .48, 0), full(c[2], .5, 12)
    sec = lambda i, a=0, z=48: [q for q in ch if c[i] + a <= q[0] < c[i] + z]
    s15 = [(0, 0, .5), (.5, 1, .5), (1, 2, .5)]
    s15b = [(0, 0, .5), (.5, 2, .5), (1, 3, .5)]
    hp = broken(ch[:4], [(0, 0, .5), (.5, 1, .5), (1, 2, .5), (1.5, 3, .5), (2, 4, .5), (2.5, 3, .5)], 40, 79, .34, 3) + broken(sec(0), s15b, 40, 71, .34, 1.5, .05, .02, 11) + broken(sec(1), s15, 52, 83, .34, 1.5, .05, .02, 12) \
        + broken(sec(2), s15b, 40, 76, .38, 1.5, .06, .02, 13) + broken([q for q in ch if e <= q[0] < L - 3], [(0, 0, .5), (.5, 1, .5), (1, 2, .5), (1.5, 3, .5), (2, 4, .5), (2.5, 3, .5)], 40, 79, .3, 3) + roll('E', L - 3, 8, 40, 80, .18, .09)
    in1 = inner(sec(0, 24), [q.copy(p=q.p - 12) for q in m1], ((55, 67), (50, 62)), below=-2, v=.32)
    b1 = bassline(sec(0, 24), 40, 52, .32)
    in2 = inner(sec(1), m2, ((62, 74), (55, 67)), below=-20, v=.34)
    b2 = bassline(sec(1), 38, 50, .4)
    in3 = inner(sec(2), m3, ((62, 76), (55, 69), (47, 60)), v=.42)
    b3 = bassline(sec(2), 38, 52, .44)
    ar3 = [(c[2], -.04), (c[2] + 24, .12), (c[2] + 40, .02), (e, -.10)]
    for q in in3 + [b3]:
        dynamics(q, ar3)
    v3 = dynamics(phrase(m3, spans(c[2], e, 12), .08), ar3)
    cl2 = [q.copy(p=q.p - 12) for q in m2 if q.b < c[1] + 23.4]
    vl2 = [q for q in m2 if q.b >= c[1] + 23.4]
    ob = parse('r:3 | F#5:1.5 A5:1.5 | r:3 | B4:1 D#5:.5 F#5:1.5 | r:3 | F#5:1.5 A5:1.5 | G5:1.5 F#5:1.5 | E5:3 |', c[1] + 24, 3, .36) + parse('B5:2 G5:1 | A5:3 | G5:1.5 E5:1.5 | F#5:3 | B5:2 G5:1 | A5:3 | G5:1.5 F#5:1.5 | G5:3 |', c[2], 3, .34, tr=-12)
    intro = parse('r:3 | r:3 | B5:1.5 G5:1.5 | F#5:2 D#5:1 |', 0, 3, .32)
    cel = parse('r:3 | r:1.5 A6:.5 F#6 D6 | r:3 | r:1.5 F#6:.5 D#6 B5 | r:3 | r:1.5 A6:.5 F#6 D6 | r:3 | r:.5 G6:.5 B6 E7:1.5 |', c[2] + 24, 3, .32) + parse('B6:1.5 G6:1.5 | E6:3 | F#6:1.5 E6:1.5 | G#6:3 | r:3 |', e, 3, .3)
    tail = [N(e, 3, 64, .28), N(e + 3, 3, 64, .26), N(e + 6, 3, 64, .25), N(e + 9, 5.5, 64, .24), N(e, 3, 59, .26), N(e + 3, 3, 59, .25), N(e + 6, 3, 60, .25), N(e + 9, 5.5, 59, .24), N(e, 3, 55, .26), N(e + 3, 3, 55, .25), N(e + 6, 3, 54, .25), N(e + 9, 5.5, 56, .24)]
    allp = hp + m1 + cl2 + vl2 + v3 + sum(in1 + in2 + in3, []) + ob + cel + intro
    info = dict(tempo=tempo, all=allp, mel=dict(c1=m1), refs=dict(c1=('whatchild', None)))
    if SCORE_ONLY:
        return info
    total = float(tempo(L)) + 6
    n = int(total * SR)
    s1, s2, s3 = strings(None, in1, b1, tempo, n, 400, 1), strings(vl2, [in2[0], in2[1]], b2, tempo, n, 410, 1), strings(v3, in3, b3, tempo, n, 420, 2)
    st = {k: s1.get(k, 0) + s2.get(k, 0) + s3.get(k, 0) for k in set(s1) | set(s2) | set(s3)}
    st['celli'] = st['celli'] + P.line(phrase(cl2, spans(c[1], c[1] + 24, 12), .10), tempo, n, Feel(440, .012, .01, .02), 'celli', double=2, seed=44) * 1.3
    st['violas'] = P.pad(tail, tempo, n, Feel(441), 'violas', 3, 1, 45, out=st['violas'])
    parts = dict(harp=P.keys(hp, tempo, n, Feel(401, .009, .008, .03, 0, .014, .006), 'harp'),
                 flute=P.line(phrase(intro + m1, spans(c[0], c[1], 12), .10), tempo, n, Feel(402, .012, .012, .02), 'flute', vib=(4.9, 9, .35), swell=3, seed=46),
                 oboe=P.line(ob, tempo, n, Feel(403, .012, .012, .02), 'oboe', swell=3, seed=47),
                 celesta=P.keys(cel, tempo, n, Feel(404), 'celesta'), **st)
    stage('peaceful_greensleeves', tempo, total, parts, dict(harp=-22, flute=-21, oboe=-27.5, celesta=-30, violins=-21.5, violins2=-26.5, violas=-25.5, celli=-23.5, basses=-29),
          arc=[(0, 0), (c[1], 0), (c[2], .5), (c[2] + 30, 1.5), (e, 0), (L, -1)])
    return info


PIECES = dict(bleak=bleak, coventry=coventry, oholy=oholy, greensleeves=greensleeves)
if __name__ == '__main__':
    for k in (sys.argv[1:] or PIECES):
        PIECES[k]()
