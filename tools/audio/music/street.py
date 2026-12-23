"""Music that lives in the streets: mono, fairly dry, loopable performances for positional playback."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from lib.score import N, parse, Tempo, Feel, shift, cut, phrase, dynamics, carol, metre
from lib.arrange import harm, broken, inner, bassline, roll, pcs, stack
from lib import player as P, kit, dsp
from lib.critic import balance
from lib.paths import SR, OUT

SCORE_ONLY = False


def mono(name, x, room='street', wet=.10, eq=(), target=-18., tail=1.2, comp=True, lead=.0):
    y = dsp.reverb(dsp.eq(x, ('hp', 45), *eq), room, wet)
    y = y.mean(0, keepdims=True)
    if comp:
        y = dsp.compress(dsp.norm(y, -20), thr=-20, ratio=1.8, att=.02, rel=.25)
    e = np.sqrt(np.convolve((y ** 2).mean(0), np.ones(4410) / 4410, 'same'))
    on = np.nonzero(e > e.max() * .003)[0]
    y = y[:, max(on[0] - int(lead * SR), 0):on[-1] + int(.2 * SR)]
    for _ in range(3):
        y = dsp.limit(dsp.norm(y, target), -2.2)
    y = dsp.fade(y, .01, tail)
    dsp.save(OUT / f'{name}.wav', y)
    print(f'{name:22s} {y.shape[1] / SR:6.1f}s {dsp.lufs(y):6.1f} LUFS tp {dsp.true_peak(y):5.1f}  {balance(y)}', flush=True)
    return y


# ------------------------------------------------------------------ Silent Night, a carol choir under a street lamp
V1 = [(0, 'saɪ'), (1, 'lənt'), (1.5, 'naɪt'), (3, 'həʊ'), (4, 'li'), (4.5, 'naɪt'), (6, 'ɔːl'), (7, 'ɪz'), (7.5, 'kɑːm'), (9, 'ɔːl'), (10, 'ɪz'), (10.5, 'bɹaɪt'),
      (12, 'ɹaʊnd'), (13, 'jɒn'), (13.5, 'vɜː'), (14.5, 'dʒɪn'), (15, 'mʌ'), (15.75, 'ðə'), (16, 'ænd'), (16.5, 'tʃaɪld'), (18, 'həʊ'), (19, 'li'), (19.5, 'ɪn'), (20.25, 'fənt'), (20.5, 'səʊ'), (21, 'tɛn'), (21.75, 'də'), (22, 'ænd'), (22.5, 'maɪld'),
      (24, 'sliːp'), (25, 'ɪn'), (25.5, 'hɛ'), (26.25, 'vən'), (26.5, 'li'), (27, 'piːs'), (30, 'sliː'), (31, 'pɪn'), (31.5, 'hɛ'), (32.25, 'vən'), (32.5, 'li'), (33, 'piːs')]
V2 = [(0, 'saɪ'), (1, 'lənt'), (1.5, 'naɪt'), (3, 'həʊ'), (4, 'li'), (4.5, 'naɪt'), (6, 'sʌn'), (7, 'ɒv'), (7.5, 'ɡɒd'), (9, 'lʌvz'), (10, 'pjɔː'), (10.5, 'laɪt'),
      (12, 'ɹeɪ'), (13, 'diənt'), (13.5, 'biːmz'), (14.5, 'fɹɒm'), (15, 'ðaɪ'), (15.75, 'həʊ'), (16, 'li'), (16.5, 'feɪs'), (18, 'wɪð'), (19, 'ðə'), (19.5, 'dɔːn'), (20.5, 'ɒv'), (21, 'ɹi'), (21.75, 'diː'), (22, 'mɪŋ'), (22.5, 'ɡɹeɪs'),
      (24, 'dʒiː'), (25, 'zəs'), (25.5, 'lɔːd'), (26.25, 'æt'), (26.5, 'ðaɪ'), (27, 'bɜːθ'), (30, 'dʒiː'), (31, 'zəs'), (31.5, 'lɔːd'), (32.25, 'æt'), (32.5, 'ðaɪ'), (33, 'bɜːθ')]
PARTS = dict(
    s='''F4:.75 G4:.25 F4:.5 D4:1.5 | F4:.75 G4:.25 F4:.5 D4:1.5 | C5:1 C5:.5 A4:1.5 | Bb4:1 Bb4:.5 F4:1.5 | G4:1 G4:.5 Bb4:.75 A4:.25 G4:.5 | F4:.75 G4:.25 F4:.5 D4:1.2 r:.3 | G4:1 G4:.5 Bb4:.75 A4:.25 G4:.5 | F4:.75 G4:.25 F4:.5 D4:1.2 r:.3 |
         C5:1 C5:.5 Eb5:.75 C5:.25 A4:.5 | Bb4:1.5 D5:1.2 r:.3 | Bb4:.5 F4:.5 D4:.5 F4:.75 Eb4:.25 C4:.5 | Bb3:2.7 r:.3 |''',
    a='''D4:.75 Eb4:.25 D4:.5 Bb3:1.5 | D4:.75 Eb4:.25 D4:.5 Bb3:1.5 | Eb4:1 Eb4:.5 C4:1.5 | D4:1 D4:.5 D4:1.5 | Eb4:1 Eb4:.5 G4:.75 F4:.25 Eb4:.5 | D4:.75 Eb4:.25 D4:.5 Bb3:1.2 r:.3 | Eb4:1 Eb4:.5 G4:.75 F4:.25 Eb4:.5 | D4:.75 Eb4:.25 D4:.5 Bb3:1.2 r:.3 |
         Eb4:1 Eb4:.5 C4:.75 Eb4:.25 C4:.5 | D4:1.5 F4:1.2 r:.3 | D4:1 Bb3:.5 D4:.75 C4:.25 A3:.5 | Bb3:2.7 r:.3 |''',
    t='''Bb3:1 Bb3:.5 F3:1.5 | Bb3:1 Bb3:.5 F3:1.5 | A3:1 A3:.5 F3:1.5 | F3:1 F3:.5 Bb3:1.5 | Bb3:1 Bb3:.5 G3:.75 A3:.25 Bb3:.5 | Bb3:1 Bb3:.5 F3:1.2 r:.3 | Bb3:1 Bb3:.5 G3:.75 A3:.25 Bb3:.5 | Bb3:1 Bb3:.5 F3:1.2 r:.3 |
         A3:1 A3:.5 A3:1 F3:.5 | F3:1.5 Bb3:1.2 r:.3 | F3:1 F3:.5 F3:1 Eb3:.5 | D3:2.7 r:.3 |''',
    b='''Bb2:1 Bb2:.5 Bb2:1.5 | Bb2:1 Bb2:.5 Bb2:1.5 | F3:1 F3:.5 F3:1.5 | Bb2:1 Bb2:.5 Bb2:1.5 | Eb3:1 Eb3:.5 Eb3:1 Eb3:.5 | Bb2:1 Bb2:.5 Bb2:1.2 r:.3 | Eb3:1 Eb3:.5 Eb3:1 Eb3:.5 | Bb2:1 Bb2:.5 Bb2:1.2 r:.3 |
         F3:1 F3:.5 F3:1 F3:.5 | Bb2:2.7 r:.3 | F2:1 F2:.5 F2:1 F2:.5 | Bb2:2.7 r:.3 |''')


def underlay(notes, syl):
    """Fit words to a voice: each syllable starts on its beat, extra notes inside it are slurred, held notes are re-articulated."""
    out = []
    for i, (b0, ph) in enumerate(syl):
        b1 = syl[i + 1][0] if i + 1 < len(syl) else b0 + 3
        first = True
        for n in notes:
            a, z = max(n.b, b0), min(n.b + n.d, b1)
            if z - a > .02:
                out.append((a, z - a, n.p, ph if first else '~', n.v))
                first = False
    return out


SOPR, ALTO, TENOR, BASS = 'p236 p240 p276 p244 p250'.split(), 'p257 p268 p239 p228'.split(), 'p232 p278 p279 p243 p259'.split(), 'p254 p256 p270 p274 p287'.split()


def choir():
    from lib import choir as C
    L = 75.
    tempo = Tempo([(0, 66), (36, 67), (72, 64)], L, phrases=[(x, x + 6, .04) for x in np.arange(0, 72, 6)], rits=[(32, 36, .12), (66, 72, .26)], breath=[(12, .12), (24, .15), (36, .55), (48, .12), (60, .15)])
    seconds = float(tempo(72)) + 3.2
    out = np.zeros((2, int(seconds * SR)))
    r = {}
    cfg = dict(s=(SOPR, 0., (-.5, .0), dict(vib=(5.6, 26), shift=1.02, air=.05)), a=(ALTO, -1.5, (.0, .45), dict(vib=(5.4, 24), air=.04)), t=(TENOR, -1., (-.35, .15), dict(vib=(5.3, 26), shift=1.03, air=.03)), b=(BASS, .5, (.1, .55), dict(vib=(5.0, 24), shift=.98, air=.02)))
    allp = []
    for k, (spk, lv, pan, kw) in cfg.items():
        ns = []
        for v, (off, words, dv) in enumerate(((0, V1, 0.), (36, V2, .03))):
            q = parse(PARTS[k], 0, 3, .56)
            dynamics(q, [(0, 0), (18, .02), (24, .08), (27, .12), (33, .0), (36, -.06)])
            for n in q:
                n.v += dv
            allp += shift(q, off)
            for a, d, p, ph, vel in underlay(q, words):
                t0, t1 = float(tempo(a + off)), float(tempo(a + off + d))
                ns.append((t0 + .35, t1 - t0, p, ph, vel))
        if SCORE_ONLY:
            continue
        x = C.section(ns, seconds, spk, dict(s=1, a=2, t=3, b=4)[k], pan, tilt=dict(s=-1., a=-.6, t=0, b=.4)[k], **kw)
        x = dsp.eq(x, ('hp', dict(s=230, a=180, t=120, b=75)[k], .7), ('pk', 420 if k in 'sa' else 300, .8, 1.5), ('pk', 2900, 1., 1.5 if k in 'tb' else 0), ('hs', 6500, .7, 2))
        r[k] = x
        out += dsp.norm(x, -22 + lv)
        print('  section', k, 'done', flush=True)
    if SCORE_ONLY:
        return dict(tempo=tempo, all=allp, mel={})
    dsp.save(OUT / 'carol_choir_dry.wav', out * .5)
    mono('carol_choir', out, 'street', .16, tail=1.5)


# ------------------------------------------------------------------ The First Nowell, solo violin
def violin():
    s = carol('nowell', 's', 0, 0, .52)                       # pickup at beat 0
    V, R = [q for q in s if q.b < 24.9], [q for q in s if q.b >= 48.9 - .01]
    v1 = V
    v2 = shift([q for q in s if 24.9 <= q.b < 48.9], 0)
    ref = shift(R, 0)
    L1 = v1 + v2 + ref                                         # 0..72
    ref2 = [q.copy(b=q.b + 24, p=q.p + 12 if q.b + 24 < 85 else q.p + 12) for q in ref]
    mel = L1 + ref2
    mel = sorted(mel, key=lambda q: q.b)
    end_b = 96.
    tempo = Tempo([(0, 92), (48, 95), (72, 90), (96, 84)], 100, phrases=[(x + 1, x + 13, .09) for x in range(0, 96, 12)], rits=[(43, 48, .14), (90, 96, .3)], breath=[(25, .12), (49, .25), (73, .3)])
    # double stops on open strings and sixths, quietly
    al = {q.b: q for q in carol('nowell', 'a', 0, 0, .34)}
    ds = [N(b0, d, p, .34) for b0, d, p in ((50.0, 2, 62), (53, 2, 62), (56, 3, 62), (59, 2, 69), (68, 2, 69), (71, 1.6, 62), (74, 2, 69), (77, 2, 69), (80, 3, 74), (92, 1.5, 69), (95, 3.2, 74))]
    mel[-1].d = 3.2
    orn = []
    for q in mel:                                              # little grace turns on some long notes of the second half
        if q.b > 25 and q.d == 2 and int(q.b) % 12 in (3,):
            orn.append(N(q.b - .09, .09, q.p + 2, q.v - .1))
    if SCORE_ONLY:
        return dict(tempo=tempo, all=mel + ds, mel=dict(v=mel), refs=dict(v=('nowell', None)))
    n = int((float(tempo(97)) + 3) * SR)
    x = P.line(phrase(mel, [(q + 1, q + 13) for q in range(0, 96, 12)], .14), tempo, n, Feel(601, .014, .012, .03), 'violin', legato=.07, porta=.22, vib=(5.6, 13, .22), swell=3.5, seed=61)
    x += P.line(ds, tempo, n, Feel(602, .012, .01, .03), 'violin', legato=.05, vib=(5.4, 7, .3), swell=3, seed=62) * .55
    mono('busker_violin', x, 'street', .12, (('hp', 170), ('hp', 170), ('pk', 2800, .9, -2), ('hs', 7500, .7, -2)))


# ------------------------------------------------------------------ Greensleeves, alto saxophone
def sax():
    A1 = 'D4:.5! | F4:1 G4:.5 A4:.75 Bb4:.25 A4:.5 | G4:1 E4:.5 C4:.75 D4:.25 E4:.5 | F4:1 D4:.5 D4:.75 C#4:.25 D4:.5 | E4:1 C#4:.5 A3:1 D4:.5! | F4:1 G4:.5 A4:.75 Bb4:.25 A4:.5 | G4:1 E4:.5 C4:.75 D4:.25 E4:.5 | F4:.75 E4:.25 D4:.5 C#4:.75 B3:.25 C#4:.5 | D4:2.5 r:.5 |'
    B1 = 'C5:1.5 C5:.75 B4:.25 A4:.5 | G4:1 E4:.5 C4:.75 D4:.25 E4:.5 | F4:1 D4:.5 D4:.75 C#4:.25 D4:.5 | E4:1 C#4:.5 A3:1.2 r:.3 | C5:1.5 C5:.75 B4:.25 A4:.5 | G4:1 E4:.5 C4:.75 D4:.25 E4:.5 | F4:.75 E4:.25 D4:.5 C#4:.75 B3:.25 C#4:.5 | D4:2.5'
    # second time: a freer, bluer reading of the first half, then the refrain an octave up where it sings
    A2 = 'D4:.25! E4:.25! | F4:.75 G4:.25 G4:.5 A4:1/2 D5:1/2 C5:1/4 A4:1/4 | G4:1.5 E4:.25 D4 C4:.5 E4:.25 G4 | F4:.75 E4:.25 D4:1 F4:.25 E4 D4 C#4 | E4:1.5 A4:.5 G4:.25 E4 C#4 A3 | D4:.25 F4 A4 C5 D5:1 C5:.25 Bb4 A4:.5 | G4:1 Bb4:.25 A4 G4:.5 E4:.5 C4:.5 | F4:.5 G4:.25 F4 E4 D4 C#4:.5 E4:.25 G4 Bb4 C#5 | D5:2.2 r:.8 |'
    B2 = 'F5:1.5 F5:.75 E5:.25 D5:.5 | C5:1 A4:.5 F4:.75 G4:.25 A4:.5 | Bb4:1 A4:.5 G4:.75 F4:.25 E4:.5 | E4:1 C#4:.5 A3:1.2 r:.3 | C5:1.5 D5:.5 C5:.25 A4 G4:.5 | G4:1 E4:.5 C4:.75 D4:.25 E4:.5 | F4:.75 E4:.25 D4:.5 C#4:.75 B3:.25 C#4:.5 | D4:3.5'
    s1, s2 = .5, 48.5
    m = parse(A1 + B1 + ' r:.5 |', s1 - .5, 3, .52, pickup=.5) + parse(A2, s2 - .5, 3, .54, pickup=.5) + parse(B2, s2 + 24, 3, .56, strict=False)
    m = sorted(m, key=lambda q: q.b)
    L = s2 + 48
    tempo = Tempo([(0, 86), (24, 90), (48, 84), (72, 90), (L, 78)], L + 3, phrases=[(x + s1, x + s1 + 12, .10) for x in range(0, 96, 12)], rits=[(20, 24, .12), (44, 48, .22), (L - 8, L - 1, .34)], breath=[(24.5, .3), (48.0, .5), (72.5, .3)])
    if SCORE_ONLY:
        return dict(tempo=tempo, all=m, mel=dict(v=m), refs=dict(v=('whatchild', None)))
    n = int((float(tempo(L + 1)) + 3) * SR)
    for q in m:
        if q.d < .6:
            q.v -= .03
    x = P.line(phrase(m, [(s1 + q, s1 + q + 6) for q in range(0, 96, 6)], .12), tempo, n, Feel(611, .016, .016, .03, swing=None), 'sax', legato=.06, porta=.30, vib=(5.1, 20, .35), swell=4, seed=63)
    # breath before phrases
    r = np.random.default_rng(3)
    for q in range(0, 96, 6):
        t = float(tempo(s1 + q)) - .42
        if t > 0 and q % 12 == 0:
            k = int(.3 * SR)
            z = dsp.eq(r.standard_normal((2, k)), ('bp', 1500, .6), ('hp', 500)) * np.sin(np.linspace(0, np.pi, k)) ** 1.5 * .006
            dsp.add(x, z, t)
    mono('busker_sax', x, 'street', .14, (('hp', 130), ('pk', 1200, 1, -1.5), ('hs', 6500, .7, -2)))


# ------------------------------------------------------------------ We Wish You a Merry Christmas, fairground organ
def organ():
    s = carol('wish', 's', 0, 11, .6)                          # A flat -> G an octave up; pickup at 0
    V = 48.
    s = [q.copy(b=q.b) for q in s]
    tempo = Tempo([(0, 168)], 3 * V + 20, rits=[(3 * V - 5, 3 * V + 1, .12)])
    H = 'G | C/E | A7/C# | D | B7/D# | Em Em:1 | C:1 D:1 D7:1 | G |' + 'G | D | A7 | D | B7/D# | Em Em:1 | C:1 D:1 D7:1 | G |'
    H = H.replace('Em Em:1', 'Em')
    ch = sum([[(b + i * V, d, c) for b, d, c in harm(H, 3, 1)] for i in range(3)], [])
    mel = s + shift(s, V) + shift(s, 2 * V)
    r = np.random.default_rng(7)
    oom = []
    for b, d, c in ch:
        st = stack(c, 38, 52)
        up = [p for p in range(57, 70) if p % 12 in pcs(c)[0]][:3]
        beat = int(round((b - 1) % 3))
        for k in range(int(d)):
            if (beat + k) % 3 == 0:
                oom.append(N(b + k, .8, st[0], .6, {'art': .75}))
            else:
                oom += [N(b + k, .5, p, .42, {'art': .62}) for p in up]
    # filigree: arpeggio runs in the piccolo rank (second time), trills on long notes (third time)
    fil = []
    for b, d, c in ch:
        if V + 1 <= b < 2 * V + 1 or b >= 2 * V + 25:
            st = [p for p in range(79, 98) if p % 12 in pcs(c)[0]]
            k0 = int((b - 1) / 3) % 2
            m = int(d * 2)
            seq = list(range(m)) if k0 == 0 else list(range(m))[::-1]
            fil += [N(b + i * .5, .45, st[j % len(st)], .4, {'art': .7}) for i, j in enumerate(seq)]
    trill = []
    for q in mel:
        if q.b >= 2 * V and q.d >= 2 and q.b < 3 * V - 3:
            k = int(q.d * 4)
            trill += [N(q.b + i * .25, .24, q.p + (2 if i % 2 else 0), .42) for i in range(k)]
    counter = parse('''r:1 | r:3 | r:1 G4:1 E4:1 | r:3 | r:1 F#4:1 A4:1 | r:3 | r:1 G4:1 B4:1 | A4:2 C5:1 | B4:3 | D5:3 | A4:3 | C#5:3 | D5:3 | D#5:3 | E5:3 | C5:1 A4:2 | G4:2 |''', V, 3, .5, pickup=1, strict=False)
    intro = parse('D5:.5 E5 F#5 G5 A5 B5 | C6:.5 B5 A5 G5 F#5 E5 | D5:1 F#5:1 A5:1 | D6:2 |', -11, 3, .5, strict=False)
    outro = parse('r:1 | G5:1 B5:1 D6:1 | G6:1 r:1 D5:1 | G5:2.6 |', 3 * V, 3, .55, pickup=1, strict=False)[0:]
    off = 11.
    A = lambda q: shift(q, off)
    end_ch = [N(3 * V + 1 + k, .7, p, .5, {'art': .7}) for k, ps in ((0, (43,)), (1, (62, 67, 71)), (2, (62, 67, 71)), (3, (43,)), (6, (43, 55, 62, 67, 71))) for p in ps]
    intro_b = [N(-11 + k, .8, p, .5, {'art': .7}) for k, ps in ((0, (50,)), (1, (57, 60, 66)), (2, (57, 60, 66)), (3, (45,)), (4, (57, 60, 66)), (5, (57, 60, 66)), (6, (50,)), (7, (57, 60, 66)), (8, (57, 60, 66)), (9, (50, 57, 60, 66))) for p in ps]
    allp = A(mel + oom + fil + counter + intro + outro + end_ch + intro_b)
    if SCORE_ONLY:
        return dict(tempo=tempo, all=allp, mel=dict(v=A(mel)), refs=dict(v=('wish', None)))
    tempo2 = Tempo([(0, 168)], 3 * V + 40, rits=[(3 * V + off - 5, 3 * V + off + 1, .12)])
    n = int((float(tempo2(3 * V + off + 10)) + 1.5) * SR)
    F = lambda i: Feel(620 + i, .003, .002, .0, 0, .0)
    solid = lambda q, inst, g=1., tr=0, det=0.: P.keys(shift(A(q), 0, tr), tempo2, n, F(1), inst, detune=det) * g
    pipes = solid(mel + intro + outro, 'organ8') + solid(mel + intro + outro, 'organ8', .7, 0, 9) + solid([q for q in mel if q.b >= V] + outro, 'organ4', .8, 12) + solid(oom + end_ch + intro_b, 'organ8', .8) + solid([q for q in oom if q.p < 53], 'organ8', .6, -12 if min(q.p for q in oom) > 47 else 0) \
        + solid(counter, 'organ', .7) + solid(fil + trill, 'organ4', .42, 0)
    # tremulant and slightly unsteady wind
    t = np.arange(n) / SR
    pipes = pipes * (1 + .07 * np.sin(2 * np.pi * 6.1 * t) + .02 * dsp.smooth_random(n, 1.5, 3))
    g = P.keys(A([q.copy(p=q.p + 12) for q in mel if q.b >= 2 * V] + outro), tempo2, n, F(2), 'glock')
    ev = []
    for b in range(int(-9 + 1 + 0), int(3 * V + 4)):
        k = (b - 1) % 3
        if b >= 3 * V + 5:
            break
        ev.append((b + off, 'bdrum' if k == 0 else 'snare', .5 if k == 0 else .34))
        if k == 0:
            ev.append((b + off, 'cymbal', .3))
        if k == 2 and (b // 3) % 4 == 3:
            ev += [(b + off + .5, 'snare', .3)]
    d = P.drums([(b, k2, v) for b, k2, v in ev if b >= 0], n, tempo2, F(3))
    y = dsp.norm(pipes, -20) + dsp.norm(g, -34) + dsp.norm(d, -31)
    mono('carousel_organ', y, 'street', .12, (('pk', 500, .7, 1.5), ('hs', 6000, .7, -2)), comp=False, tail=.4)


# ------------------------------------------------------------------ Joy to the World, English handbells
def bells():
    s = carol('joy', 's', 0, 12, .56)
    a, t, b = carol('joy', 'a', 0, 12, .44), carol('joy', 't', 0, 12, .42), carol('joy', 'b', 0, 12, .5)
    round_ = [86, 85, 83, 81, 79, 78, 76, 74]                # rounds, then a few changes of plain hunt on eight
    rows = [round_]
    x = list(range(8))
    for i in range(3):
        for k in range(0 if i % 2 == 0 else 1, 7, 2):
            x[k], x[k + 1] = x[k + 1], x[k]
        rows.append([round_[j] for j in x])
    rows.append(round_)
    intro = [N(i * 4 + k * .5, .5, p, .5 + (.05 if k == 0 else 0)) for i, r in enumerate(rows) for k, p in enumerate(r)]
    o1 = 20. + 1
    link = [N(o1 + 40 + k * .5, .5, p, .46) for k, p in enumerate(round_)]
    o2 = o1 + 45
    tempo = Tempo([(0, 100), (16, 104), (o1, 98), (o2, 100), (o2 + 40, 92)], o2 + 48, phrases=[(x + o1, x + o1 + 8, .04) for x in range(0, 40, 8)], rits=[(17, 20, .1), (o2 + 32, o2 + 39, .24)])
    ms = lambda q, o, **k: [n.copy(b=n.b + o, **k) for n in q]
    v1 = ms(s, o1) + ms(a, o1)
    v2 = ms(s, o2) + ms(a, o2) + ms(t, o2) + ms(b, o2)
    for v, to in ((v1, o1 + 40), (v2, o2 + 40)):               # the last chord rings on until the next bell is due
        last = max(q.b for q in v)
        for q in v:
            if q.b + q.d > last + .01:
                q.d = to - q.b
    fin = [N(o2 + 40, 4, p, .5, {'dt': i * .07}) for i, p in enumerate((62, 69, 74, 78, 81, 86))]
    allp = intro + v1 + link + v2 + fin
    if SCORE_ONLY:
        return dict(tempo=tempo, all=allp, mel=dict(v=ms(s, o1)), refs=dict(v=('joy', None)))
    n = int((float(tempo(o2 + 44)) + 4) * SR)
    x = np.zeros((2, n))
    for q0, dur in ((intro + link, None), (v1, None), (v2 + fin, None)):
        for i, (t0, d, q) in enumerate(Feel(631, .010, .006, .04, 0, .006).play(q0, tempo)):
            y = kit.handbell(q.p, q.v, int(q.p) * 31 + i % 2, 4.5)
            # each bell is damped on the shoulder when its note is over
            k = int(max(d * 1.15, .45) * SR)
            env = np.ones(y.shape[1])
            env[k:] = np.exp(-np.arange(y.shape[1] - k) / (.11 * SR))
            dsp.add(x, y * env, t0)
    mono('handbells', x, 'street', .14, (('hs', 7000, .7, -2),))


# ------------------------------------------------------------------ Good King Wenceslas, brass quartet
def brass():
    tr = -2                                                   # A -> G, a comfortable cornet key
    P4 = {k: carol('wenceslas', k, 0, tr, .55) for k in 'satb'}
    for k in P4:                                               # last bar: written long, breathe earlier
        P4[k] = [q.copy(d=min(q.d, 3.6)) for q in P4[k]]
    V = 68.
    intro = {k: [q.copy(b=q.b - 56) for q in P4[k] if q.b >= 56] for k in 'satb'}       # "in his master's steps": last line
    s1, s2 = 12., 12. + V
    tempo = Tempo([(0, 112), (s1, 112), (s2, 116), (s2 + V, 108)], s2 + V + 4, phrases=[(x + s1, x + s1 + 16, .02) for x in range(0, 128, 16)], rits=[(8, 12, .1), (s2 - 5, s2, .1), (s2 + V - 14, s2 + V - 2, .22)])
    get = lambda k, o: [q.copy(b=q.b + o) for q in P4[k]]
    c1 = intro['s'] + get('s', s1) + get('s', s2)
    c2 = intro['a'] + get('a', s1) + get('a', s2)
    desc = parse('r:4 | r:4 | r:4 | r:4 | D5:1 D5:1 E5:1 E5:1 | D5:2 B4:2 | C5:1 B4:1 C5:1 D5:1 | B4:4 |', s2, 4, .5)
    desc = []
    ho = intro['t'] + get('t', s1) + get('t', s2)
    eu = intro['b'] + get('b', s1) + get('b', s2)
    m = lambda q: [n.copy(v=n.v + (.05 if int(round(n.b - s1)) % 4 == 0 else 0), o={'art': .86 if n.d <= 1 else .95}) for n in q]
    if SCORE_ONLY:
        return dict(tempo=tempo, all=c1 + c2 + ho + eu, mel=dict(v=get('s', s1)), refs=dict(v=('wenceslas', None)))
    n = int((float(tempo(s2 + V)) + 3) * SR)
    F = lambda i: Feel(640 + i, .010, .008, .02)
    fl = [(s1 + q, s1 + q + 8) for q in range(0, 136, 8)]
    x = P.line(phrase(m(c1), fl, .08), tempo, n, F(1), 'trumpet', vib=(5.5, 8, .35), swell=2.5, seed=64, bright=-3) + .8 * P.line(m(c2), tempo, n, F(2), 'trumpet', vib=(5.3, 7, .35), swell=2.5, seed=65, bright=-4)
    x += .95 * P.line(m(ho), tempo, n, F(3), 'horns', swell=2.5, seed=66) + 1.05 * P.line(m(eu), tempo, n, F(4), 'trombone', vib=(5.0, 6, .4), swell=2.5, seed=67, bright=-3) + .8 * P.line([q.copy(p=q.p - 12, v=q.v - .02) for q in m(eu)], tempo, n, F(5), 'tuba', swell=2, seed=68)
    mono('brass_band', x, 'street', .16, (('pk', 330, .8, -1.5), ('hs', 5000, .7, -2.5)))


PIECES = dict(choir=choir, violin=violin, sax=sax, organ=organ, bells=bells, brass=brass)
if __name__ == '__main__':
    for k in (sys.argv[1:] or PIECES):
        PIECES[k]()
