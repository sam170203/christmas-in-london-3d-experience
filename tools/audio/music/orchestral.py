"""Programme 3: symphonic carols. Own orchestrations of public-domain tunes and harmonies."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from lib.score import N, parse, Tempo, shift, cut, phrase, dynamics, carol, end
from lib.arrange import harm, broken, inner, bassline, gliss, stack, roll, pcs
from lib.orch import Orch

SCORE_ONLY = False


def spans(a, b, step):
    return [(x, x + step) for x in np.arange(a, b, step)]


def rep(ns, n, step):
    return sum([shift(ns, i * step) for i in range(n)], [])


def stacc(ns, k=.5):
    return [q.copy(o=dict(q.o, art=k)) for q in ns]


# ------------------------------------------------------------------ Carol of the Bells (Leontovych, 1916)
def bells():
    B = 3.
    p2 = 36 + 12                                      # second pass begins here (bars); the bridge sits between
    br = 36
    big = p2 + 24                                     # broad statement of the bridge tune
    fin = big + 8
    L = (fin + 15) * B
    bar = lambda k: k * B
    tempo = Tempo([(0, 152), (bar(12), 158), (bar(br), 154), (bar(p2), 160), (bar(big), 154), (bar(fin), 156), (L, 150)], L,
                  rits=[(bar(br + 10), bar(p2), .10), (bar(big) - 3, bar(big), .10), (bar(fin) - 3, bar(fin), .08), (bar(fin + 10), bar(fin + 13), .34)])
    cell = 'Bb4:1> A4:.5 Bb4:.5 G4:1 |'
    m = lambda k0, k1, tr=0, v=.42: parse(cell * int(k1 - k0), bar(k0), 3, v, tr=tr)
    down = lambda k, a='G4:3 | F4:3 | Eb4:3 | D4:3 |', tr=0, v=.42: parse(a, bar(k), 3, v, tr=tr)
    o = Orch(tempo, L, 5, 5, SCORE_ONLY)
    # --- first pass
    o.keys('celesta', m(0, 16, 12, .40) + m(28, 36, 12, .34))
    o.keys('glock', [N(bar(k), 1, 91, .16) for k in range(4, 16, 2)])
    o.line('clarinet', down(4, v=.42)).line('celli', down(4, tr=-12, v=.36)).short('violins', stacc(m(8, 12, 0, .34)), pizz=True)
    o.line('oboe', down(8, v=.42)).line('bassoon', down(8, 'Eb4:3 | D4:3 | C4:3 | G3:3 |', v=.42)).line('celli', down(8, 'Eb3:3 | D3:3 | C3:3 | G3:3 |', v=.36))
    pulse = lambda k0, chords, v: [N(bar(k0 + i) + q, d, p, v + a, {'art': .6}) for i, c in enumerate(chords) for q, d, a in ((0, 1, .06), (1, .5, 0), (1.5, .5, 0), (2, 1, .02)) for p in c]
    grow = lambda ns, k0, k1, d: dynamics(ns, [(bar(k0), 0), (bar(k1), d)])
    o.short('violins', grow(stacc(m(12, 16, 12, .40), .6), 12, 16, .12))
    o.short('violas', grow(pulse(12, [(60, 67), (62, 67), (63, 67), (62, 67)], .40), 12, 16, .12)).short('celli', grow(pulse(12, [(51,), (55,), (60,), (55,)], .42), 12, 16, .12)).short('basses', [N(bar(12 + i), 1, p, .45) for i, p in enumerate((39, 43, 36, 43))], pizz=True)
    o.line('horns', [N(bar(12), 6, 55, .3), N(bar(12), 3, 63, .3), N(bar(13), 3, 62, .3), N(bar(14), 6, 55, .36), N(bar(14), 3, 63, .36), N(bar(15), 3, 62, .4)])
    ding = 'D5:1> C5:.5 D5:.5 Bb4:1 |' * 4
    tenor = 'D4:3 | E4:3 | F4:1 Eb4:1 D4:1 | G4:.5 F4:.5 Eb4:1 D4:1 |'

    def dingdong(k, v, full):
        o.short('violins', stacc(parse(ding, bar(k), 3, v, tr=12), .6)).line('flute', stacc(parse(ding, bar(k), 3, v - .05, tr=12), .8)).short('violins2', stacc(m(k, k + 4, 12 if full else 0, v), .6))
        o.line('horns', parse(tenor, bar(k), 3, v - .02)).short('celli', stacc(m(k, k + 4, -12, v), .6)).short('basses', [N(bar(k + i) + q, 1, 43, v + .04) for i in range(4) for q in (0, 2)], pizz=not full)
        o.line('oboe', stacc(m(k, k + 4, 0, v - .06), .8)).timp([(bar(k + i), 43, .34 if not full else .6) for i in range(4)])
    dingdong(16, .48, False)
    mel20 = 'G5:1> G5:.5 G5:.5 F5:.5 Eb5:.5 | D5:1> D5:.5 D5:.5 C5:.5 Bb4:.5 | C5:1> C5:.5 C5:.5 D5:.5 C5:.5 | G4:1> G4:.5 G4:.5 G4:1 |'
    alt20 = 'Bb4:1 Bb4:.5 Bb4:.5 Bb4:1 | G4:1 G4:.5 G4:.5 G4:1 | G4:1 G4:.5 G4:.5 A4:.5 G4:.5 | D4:1 D4:.5 D4:.5 D4:1 |'

    def pound(k, v, full):
        o.line('violins', parse(mel20, bar(k), 3, v, tr=12 if full else 0)).line('violins2', parse(mel20 if full else alt20, bar(k), 3, v - .04)).line('violas', parse(alt20, bar(k), 3, v - .04, tr=0 if full else -12))
        o.short('celli', stacc(m(k, k + 4, -12, v + .02), .65)).short('basses', stacc(m(k, k + 4, -24, v), .6)).line('bassoon', stacc(m(k, k + 4, -12, v), .8))
        o.line('horns', parse(alt20, bar(k), 3, v - .04, tr=-12)).line('flute', parse(mel20, bar(k), 3, v - .04, tr=12))
        if full:
            o.line('trumpets', stacc(parse(mel20, bar(k), 3, v - .06), .85)).line('trombones', parse('Bb3:3 | G3:3 | Eb4:2 D4:1 | D4:3 |', bar(k), 3, v - .06)).line('trombones', parse('D3:3 | D3:3 | C3:3 | B2:3 |'.replace('B2', 'Bb2'), bar(k), 3, v - .06)).line('tuba', parse('G2:3 | G2:3 | C2:3 | G2:3 |', bar(k), 3, v - .06, tr=12))
        o.timp([(bar(k + i) + q, 43, (.55 if full else .4) - .1 * (q > 0)) for i in range(4) for q in (0, 2)])
    pound(20, .54, False)
    run = 'D4:.5 E4 F#4 G4 A4 Bb4 | C5:.5 D5 C5:1 Bb4:1 | D4:.5 E4 F#4 G4 A4 Bb4 | C5:.5 D5 C5:1 Bb4:1 |'

    def runs(k, v, full):
        q = lambda tr, d=0: dynamics(parse(run, bar(k), 3, v + d, tr=tr), [(bar(k), -.10), (bar(k) + 4, .08), (bar(k + 2), -.06), (bar(k + 3) + 1, .12)])
        o.line('violins', q(12)).line('violins2', q(0)).line('flute', q(12, -.04)).line('clarinet', q(0, -.02)).line('violas', parse('D4:3 | E4:1 F#4:1 G4:1 | D4:3 | E4:1 F#4:1 G4:1 |', bar(k), 3, v - .05))
        o.line('horns', m(k, k + 4, -12, v)).line('celli', [N(bar(k), 6, 50, v), N(bar(k + 2), 6, 50, v)]).line('basses', [N(bar(k), 6, 38, v), N(bar(k + 2), 6, 38, v)])
        o.timp([(bar(k), 50, .16, bar(k + 2), .34), (bar(k + 2), 50, .2, bar(k + 4), .5 if full else .24)])
        if full:
            o.line('trombones', [N(bar(k), 6, 50, v - .1), N(bar(k + 2), 6, 50, v - .04)]).line('trombones', [N(bar(k), 6, 62, v - .1), N(bar(k + 2), 6, 62, v - .04)]).line('trumpets', stacc(m(k, k + 4, 0, v - .08), .8))
    runs(24, .5, False)
    calm = dict(a='D4:3 | Bb3:3 | F4:3 | Eb4:3 | D4:12 |', t='Bb3:3 | G3:3 | C4:3 | C4:3 | Bb3:12 |', b='G3:3 | Eb3:3 | A2:3 | C3:3 | G2:12 |')
    o.line('violas', parse(calm['a'], bar(28), 3, .36, strict=False)).line('celli', parse(calm['t'], bar(28), 3, .34, strict=False)).line('celli', parse(calm['b'], bar(28), 3, .34, strict=False)).line('basses', parse(calm['b'], bar(28), 3, .3, tr=-12, strict=False)[:2] + [N(bar(30), 3, 33, .3), N(bar(31), 3, 36, .3), N(bar(32), 12, 31, .3)])
    o.line('clarinet', m(32, 36, 0, .28))
    # --- bridge: the bell figure walks through the harmony under a long new line
    B1 = [('Gm', 70, 69, 67), ('Dm/F', 65, 64, 62), ('Eb', 67, 65, 63), ('Bb/D', 62, 60, 58), ('Cm', 63, 62, 60), ('Gm/Bb', 70, 69, 67), ('Am7b5', 72, 70, 69), ('D7', 66, 64, 62), ('Gm', 70, 69, 67), ('Eb', 67, 65, 63), ('Cm', 63, 62, 60), ('D', 66, 64, 62)]
    ch = harm(' | '.join(c[0] for c in B1) + ' |', 3, bar(br))
    fig = lambda k, rows, tr, v: [N(bar(k + i) + q, d, x + tr, v + a) for i, (_, a3, a2, a1) in enumerate(rows) for q, d, x, a in ((0, 1, a3, .05), (1, .5, a2, 0), (1.5, .5, a3, 0), (2, 1, a1, 0))]
    tune = 'D5:3 | F5:2 D5:1 | Eb5:3 | D5:2 Bb4:1 | C5:3 | D5:2 Bb4:1 | A4:3 | F#4:2 A4:1 | Bb4:2 D5:1 | G5:3 | Eb5:2 C5:1 | D5:3 |'
    mb = phrase(parse(tune, bar(br), 3, .46), spans(bar(br), bar(p2), 12), .10)
    o.keys('harp', fig(br, B1, 0, .36) + broken(ch, [(0, 0, 1), (1, 1, 1), (2, 2, 1)], 43, 62, .34, 3)).keys('celesta', fig(br, B1[:4] + B1[8:], 12, .3)[:16] + fig(br + 8, B1[8:], 12, .3))
    o.line('oboe', [q for q in mb if q.b < bar(br + 4)]).line('violins', [q for q in mb if q.b >= bar(br + 4)]).line('celli', [q.copy(p=q.p - 12, v=q.v - .06) for q in mb if q.b >= bar(br + 4)])
    ib = inner(ch, mb, ((60, 70), (54, 65)), v=.34)
    o.line('violas', ib[0]).line('clarinet', [q for q in ib[1] if q.b >= bar(br + 4)]).line('violins2', [q.copy(v=.3) for q in ib[0] if q.b >= bar(br + 8)])
    o.line('basses', [N(q.b, q.d, q.p - 12 if q.p > 43 else q.p, .36) for q in bassline(ch, 38, 52)]).line('horns', [N(bar(p2) - 6, 3, 60, .3), N(bar(p2) - 3, 3, 62, .4), N(bar(p2) - 6, 3, 55, .3), N(bar(p2) - 3, 3, 54, .4)])
    # --- second pass, everyone
    k = p2
    v = .56
    o.short('violins', stacc(m(k, k + 12, 12, v), .6)).short('violins2', stacc(m(k, k + 12, 0, v), .6)).line('flute', stacc(m(k, k + 4, 24, v - .12), .8) + stacc(m(k + 8, k + 12, 12, v - .06), .8)).keys('glock', m(k, k + 4, 12, .22) + [N(bar(k + i), 1, 91, .3) for i in range(4, 12)])
    o.line('horns', down(k, v=v)).line('horns', down(k, tr=-12, v=v)).line('celli', down(k, tr=-12, v=v)).line('basses', down(k, tr=-24, v=v - .04)).line('violas', down(k, 'Bb3:3 | Bb3:3 | G3:3 | Bb3:3 |', v=v - .06))
    o.line('horns', down(k + 4, v=v + .02)).line('trombones', down(k + 4, 'Eb4:3 | D4:3 | C4:3 | Bb3:3 |', v=v)).line('trombones', down(k + 4, 'Eb3:3 | D3:3 | C3:3 | G3:3 |', v=v)).line('celli', down(k + 4, 'Eb3:3 | D3:3 | C3:3 | G3:3 |', v=v)).line('basses', down(k + 4, 'Eb2:3 | D2:3 | C2:3 | G2:3 |', v=v)).line('violas', down(k + 4, 'Bb3:3 | Bb3:3 | G3:3 | Bb3:3 |', v=v - .04))
    o.timp([(bar(k + i), 43 if i in (0, 3, 7) else 50 if i in (1, 5) else 48, .5) for i in range(8)] + [(bar(k + 8 + i) + q, 43, .5 + .03 * i) for i in range(4) for q in (0, 2)])
    o.line('trumpets', stacc(m(k + 8, k + 12, 0, v), .8)).short('violas', pulse(k + 8, [(60, 67), (62, 67), (63, 67), (62, 67)], v)).short('celli', pulse(k + 8, [(51,), (55,), (48,), (55,)], v)).line('trombones', [N(bar(k + 8 + i), 3, p, v - .08) for i, p in enumerate((60, 62, 63, 62))]).line('trombones', [N(bar(k + 8 + i), 3, p, v - .08) for i, p in enumerate((51, 55, 48, 55))]).short('basses', [N(bar(k + 8 + i), 1, p, v) for i, p in enumerate((39, 43, 36, 43))]).line('tuba', [N(bar(k + 8 + i), 2, p, v - .1) for i, p in enumerate((39, 43, 36, 43))])
    dingdong(k + 12, .58, True)
    o.keys('tubular', [N(bar(k + 12 + i), 3, 74 if i % 2 == 0 else 70, .42) for i in range(4)])
    pound(k + 16, .64, True)
    runs(k + 20, .62, True)
    o.cym([(bar(k + 12), 4, -7), (bar(big), 4, 0)]).hits([(bar(k + 16), 'clash', .5), (bar(big), 'clash', .62), (bar(big + 4), 'clash', .5)] + [(bar(k + 16 + i), 'bdrum', .4) for i in range(4)] + [(bar(big), 'bdrum', .6)])
    # --- the broad tune
    B2 = B1[8:] + [('Eb', 67, 65, 63), ('Cm', 63, 62, 60), ('D7sus', 67, 64, 62), ('D7', 66, 64, 62)]
    cb = harm(' | '.join(c[0] for c in B2) + ' |', 3, bar(big))
    t2 = parse('Bb4:2 D5:1 | G5:3 | Eb5:2 C5:1 | D5:3 | G5:2 Bb5:1 | Eb5:2 D5:1 | D5:2 C5:1 | D5:3 |'.replace('D5:2 C5:1', 'C5:2 G4:1').replace('| D5:3 |', '| A4:3 |', 0), bar(big), 3, .62)
    o.line('violins', shift(t2, 0, 12)).line('violins2', t2).line('trumpets', [q.copy(v=.54) for q in t2]).line('horns', shift(t2, 0, -12, -.02))
    ic = inner(cb, t2, ((57, 69), (50, 62)), v=.54)
    o.line('violas', ic[0]).line('trombones', ic[0]).line('trombones', ic[1]).line('celli', ic[1]).keys('harp', broken(cb, [(i * .5, i, .5) for i in range(6)], 43, 82, .5, 3))
    bb = bassline(cb, 38, 50, .58)
    o.line('celli', bb).line('basses', shift(bb, 0, -12)).line('tuba', shift(bb, 0, 0, -.06)).short('violins', stacc(fig(big, B2, 12, .5), .6)).keys('glock', fig(big, B2, 12, .24)).line('flute', stacc(fig(big, B2, 24, .5), .8))
    o.timp([(bar(big + i), {'Gm': 43, 'Eb': 51, 'Cm': 48, 'D': 50, 'D7sus': 50, 'D7': 50}[c[0]], .55) for i, c in enumerate(B2)] + [(bar(big + 6), 50, .3, bar(big + 8), .6)])
    # --- it recedes
    k = fin
    o.short('violins', stacc(m(k, k + 4, 0, .42), .6)).keys('celesta', m(k, k + 12, 12, .34)).line('horns', parse('D4:3 | Bb3:3 | F4:3 | Eb4:3 | D4:9 |', bar(k), 3, .38, strict=False)).keys('harp', roll('Gm', bar(k), 3, 43, 82, .42, .05))
    o.line('violas', parse('Bb3:3 | G3:3 | C4:3 | C4:3 | Bb3:12 |', bar(k), 3, .36, strict=False)).line('celli', parse('G3:3 | Eb3:3 | A2:3 | C3:3 | G2:12 |', bar(k), 3, .36, strict=False)).line('basses', [N(bar(k), 3, 43, .36), N(bar(k + 1), 3, 39, .34), N(bar(k + 2), 3, 33, .34), N(bar(k + 3), 3, 36, .32), N(bar(k + 4), 12, 31, .3)])
    o.line('clarinet', m(k + 4, k + 8, 0, .3)).timp([(bar(k), 43, .5), (bar(k + 4), 43, .3), (bar(k + 6), 43, .22)])
    e = bar(k + 12)
    o.keys('celesta', parse('D5:1 C5:.5 D5:.5 G4:4 |', e, 3, .36, tr=12, strict=False)).keys('harp', parse('D4:1 C4:.5 D4:.5 [G3,D4,G4]:4 |', e, 3, .36, strict=False)).short('violins', [N(e + 2, 1, p, .3) for p in (67, 70, 74)], pizz=True).short('celli', [N(e + 2, 1, 55, .36), N(e + 2, 1, 43, .36)], pizz=True).short('basses', [N(e + 2, 1, 31, .36)], pizz=True).keys('glock', [N(e + 2, 3, 91, .2)])
    info = dict(tempo=tempo, all=o.notes, mel={})
    o.mix('orch_carol_of_the_bells', dict(celesta=-25, glock=-33, clarinet=-27, oboe=-26, bassoon=-28, flute=-28, horns=-24, trumpets=-24, trombones=-25, tuba=-28, violins=-20.5, violins2=-24, violas=-24.5, celli=-22, basses=-25, harp=-25.5, timpani=-26, tubular=-30, perc=-31, **{'perc:cym': -32}),
          arc=[(0, 2), (bar(12), 1), (bar(20), 0), (bar(28), 1), (bar(p2), -.5), (bar(big), .5), (bar(fin), 0), (L, 1.5)])
    return info


# ------------------------------------------------------------------ O Come, All Ye Faithful (Wade, 18th century)
def ocome():
    T, V = 'ocome', 80.
    i0, a, br = 0., 16., 16 + 80.
    b = br + 8
    L = b + V + 12
    tempo = Tempo([(0, 98), (a, 96), (br, 98), (b, 98), (b + 60, 95), (L, 90)], L, phrases=[(x + o - 1, x + o + w - 1, .035) for x in (a, b) for o, w in ((0, 16), (16, 16), (32, 16), (48, 16), (64, 16))],
                  rits=[(a - 3, a - 1, .12), (a + 76, a + 79, .12), (b - 3, b - 1, .12), (b + 66, b + 79, .22), (L - 9, L - 2, .24)])
    o = Orch(tempo, L, 5.5, 6, SCORE_ONLY)
    part = lambda p, s, v, tr=0, x=None, y=None: carol(T, p, s - 1 + (x or 0), tr, v, x, y)      # beat 1 of bar 1 falls on `s`
    F = lambda ns, d=.08: phrase(ns, [(x + q - 1, x + q + 15) for x in (a, b) for q in range(0, 80, 16)], d)
    # introduction: horns call, strings answer
    o.line('horns', parse('E4:2 A4:2 | B4:2 E4:2 | r:4 | r:4 |', 0, 4, .5)).line('horns', parse('C#4:2 E4:2 | G#4:2 B3:2 | r:4 | r:4 |', 0, 4, .46)).line('horns', parse('A3:4 | E3:4 | r:4 | r:4 |', 0, 4, .44))
    o.line('violins', parse('r:4 | r:4 | C#5:1 B4:1 C#5:1 D5:1 | C#5:2 B4:1 |', 0, 4, .5, strict=False)).line('violins2', parse('r:4 | r:4 | E4:2 E4:1 F#4:1 | E4:3 |', 0, 4, .44, strict=False)).line('violas', parse('r:4 | r:4 | A3:1 B3:1 A3:2 | A3:2 G#3:1 |', 0, 4, .44, strict=False)).line('celli', parse('r:4 | r:4 | A2:1 G#2:1 A2:1 D3:1 | E3:3 |', 0, 4, .44, strict=False)).line('basses', parse('r:4 | r:4 | A2:1 G#2:1 A2:1 D3:1 | E2:3 |', 0, 4, .4, tr=0, strict=False))
    o.timp([(0, 45, .3), (4, 40, .3)])
    # verse 1: strings alone, warm and close; winds colour the second line; refrain grows voice by voice
    mv = F(part('s', a, .48))
    o.line('violins', mv).line('violins2', F(part('a', a, .42))).line('violas', F(part('t', a, .42))).line('celli', F(part('b', a, .44))).line('basses', shift(F(part('b', a, .40, 0, 0, 48)), 0, -12) + shift(part('b', a, .46, 0, 60, 80), 0, -12))
    o.line('clarinet', F(part('s', a, .38, 0, 16, 32))).line('horns', F(part('t', a, .34, 0, 16, 32))).line('horns', F(part('b', a, .34, 0, 16, 32)))
    o.line('flute', F(part('s', a, .42, 12, 32, 49))).line('oboe', F(part('s', a, .44, 0, 32, 49)))
    r = dynamics(part('s', a, .42, 12, 60, 80), [(a + 60, 0), (a + 78, .16)])
    o.line('violins:hi', r, double=1).line('horns', part('t', a, .44, 0, 60, 80)).line('horns', part('a', a, .44, 0, 60, 80)).line('trumpets', part('s', a, .42, 0, 64, 80)).line('trombones', part('b', a, .42, 0, 64, 80))
    o.timp([(a + 63.99, 47, .3), (a + 67, 52, .36), (a + 71, 40 + 12, .22, a + 74.6, .5), (a + 75, 45, .5)])
    # bridge fanfare
    o.line('trumpets', parse('A4:1 A4:.5 A4:.5 C#5:1 E5:1 | D5:1 C#5:1 B4:1 |', br - 1, 4, .56, strict=False)).line('trumpets', parse('E4:1 E4:.5 E4:.5 A4:1 C#5:1 | B4:1 A4:1 G#4:1 |', br - 1, 4, .52, strict=False)).line('trombones', parse('C#4:2 E4:2 | F#3:1 A3:1 E3:1 |', br - 1, 4, .5, strict=False)).line('trombones', parse('A3:2 A3:2 | D3:1 D3:1 E3:1 |', br - 1, 4, .5, strict=False))
    o.line('trumpets', parse('A4:3 |', br + 7 - 0, 4, .01, strict=False)[:0]).timp([(br - 1, 45, .55), (br + 1, 45, .45), (br + 3, 50, .5), (br + 5, 52, .3, br + 7, .6)]).cym([(b - 1, 4, 0)])
    o.line('violins', gliss(br + 4, br + 7, 69, 88, (9, 11, 1, 2, 4, 6, 8), .3, .55), swell=0)
    # verse 2: full orchestra, bells, and a descant over the refrain
    v = .62
    o.line('violins', F(part('s', b, v, 12, 0, 56), .05)).line('violins2', F(part('s', b, v - .02), .05)).line('trumpets', F(part('s', b, v - .06, 0, 0, 33), .05)).line('trumpets', F(part('s', b, v - .02, 0, 60, 80), .05))
    o.line('horns', part('a', b, v - .04)).line('horns', part('t', b, v - .04)).line('violas', part('a', b, v - .04)).line('trombones', part('t', b, v - .08)).line('trombones', part('b', b, v - .04)).line('celli', part('b', b, v)).line('basses', shift(part('b', b, v), 0, -12)).line('tuba', shift(part('b', b, v - .08, 0, 0, 60), 0, -12) + shift(part('b', b, v - .02, 0, 60, 80), 0, -12))
    o.line('flute', part('s', b, v - .06, 12, 32, 60)).line('oboe', part('s', b, v - .06, 0, 32, 60)).line('clarinet', part('a', b, v - .06, 0, 32, 60)).line('bassoon', part('t', b, v - .06, 0, 48, 60))
    o.line('violins:hi', parse('E5:1 | A5:1 B5:1 A5:1 B5:1 | A5:2 G#5:1 A5:1 | B5:1 C#6:1 B5:1 A5:1 | B5:2 A5:1 A5:1 | A5:2 G#5:1.5 A5:.5 | A5:3 |', b + 55, 4, .62, pickup=1, strict=False), double=2)
    bell = [(0, 69), (4, 71), (8, 76), (12, 76), (32, 73), (36, 69), (40, 76), (60, 69), (64, 74), (68, 76), (71, 69)]
    o.keys('tubular', [N(b + q, 2.5, p, .42) for q, p in bell]).keys('glock', part('s', b, .28, 12, 60, 80))
    o.keys('harp', sum([roll(c, b + q, 1.5, 45, 85, .44, .03) for q, c in ((0, 'A'), (8, 'A'), (16, 'F#m'), (32, 'A'), (64, 'E'))], []))
    dom = [(0, 45), (4, 52), (8, 45), (12, 52), (16, 54), (24, 52), (28, 47), (30, 52), (32, 45), (36, 47), (38, 45), (60, 45 + 5)]
    o.timp([(b + q, p, .52) for q, p in dom] + [(b + 63, 47, .5), (b + 65, 52, .5), (b + 67, 52, .55), (b + 71, 52, .35, b + 74.6, .7), (b + 75, 45, .7)]).hits([(b, 'clash', .5), (b + 32, 'clash', .42), (b + 75, 'clash', .6), (b, 'bdrum', .45), (b + 75, 'bdrum', .55)]).cym([(b + 60, 2.5, -4), (b + 75, 4, 0)])
    # close
    z = b + V - 1
    o.line('trumpets', parse('C#5:1.5 D5:.5 E5:1 C#5:1 | A4:1 B4:1 C#5:2~ | C#5:4 |', z, 4, .56, strict=False)).line('trumpets', parse('A4:1.5 B4:.5 C#5:1 A4:1 | E4:1 G#4:1 A4:2~ | A4:4 |', z, 4, .52, strict=False))
    o.line('horns', parse('E4:2 A4:2 | F#4:1 E4:1 E4:2~ | E4:4 |', z, 4, .56, strict=False)).line('trombones', parse('A3:2 E4:2 | D4:1 B3:1 C#4:2~ | C#4:4 |', z, 4, .54, strict=False)).line('trombones', parse('A2:4 | D3:1 E3:1 A2:2~ | A2:4 |', z, 4, .56, strict=False)).line('tuba', parse('A2:4 | D2:1 E2:1 A2:2~ | A2:4 |', z, 4, .5, strict=False))
    for s_, t_ in (('violins', 'C#6:2 E6:2 | F#5:1 E5:1 A5:2~ | A5:4 |'), ('violins2', 'A5:2 C#6:2 | D5:1 B4:1 C#5:2~ | C#5:4 |'), ('violas', 'E4:2 A4:2 | A4:1 G#4:1 E4:2~ | E4:4 |'), ('celli', 'A2:4 | D3:1 E3:1 A2:2~ | A2:4 |'), ('basses', 'A2:4 | D2:1 E2:1 A1:2~ | A1:4 |')):
        o.line(s_, parse(t_, z, 4, .58, strict=False))
    o.keys('tubular', [N(z + 6, 6, 69, .46), N(z + 6, 6, 76, .4)]).timp([(z, 45, .5), (z + 4, 50, .5), (z + 5, 52, .55), (z + 6, 45, .35, z + 9.4, .68), (z + 9.5, 45, .66)]).cym([(z + 6, 2.5, -2)]).hits([(z + 6, 'clash', .5)]).keys('harp', roll('A', z + 6, 5, 45, 93, .5, .025))
    info = dict(tempo=tempo, all=o.notes, mel=dict(v1=mv), refs=dict(v1=('ocome', None)))
    o.mix('orch_o_come_all_ye_faithful', {'violins': -21, 'violins:hi': -24.5, 'violins2': -23.5, 'violas': -24, 'celli': -22.5, 'basses': -25.5, 'clarinet': -30, 'flute': -29, 'oboe': -29, 'bassoon': -31, 'horns': -23.5, 'trumpets': -23, 'trombones': -24.5, 'tuba': -27, 'timpani': -26, 'tubular': -29, 'glock': -34, 'harp': -29, 'perc': -31, 'perc:cym': -31},
          arc=[(0, 1), (a, 2), (a + 50, 1.5), (br, 0), (b, 0), (b + 40, -.5), (b + 60, .5), (L, 0)], tail=1.8)
    return info


# ------------------------------------------------------------------ Hark! the Herald Angels Sing (Mendelssohn, 1840)
def hark():
    T = 'hark'
    a, b = 16., 16. + 80
    L = b + 80 + 8
    tempo = Tempo([(0, 112), (a, 108), (b, 112), (b + 64, 108), (L, 100)], L, phrases=[(x + o, x + o + 16, .03) for x in (a, b) for o in range(0, 80, 16)], rits=[(a - 3, a, .12), (b - 3, b, .12), (b + 68, b + 80, .18), (L - 7, L - 1, .2)])
    o = Orch(tempo, L, 5.5, 7, SCORE_ONLY)
    part = lambda p, s, v, tr=0, x=0, y=80: carol(T, p, s + x, tr, v, x, y)
    F = lambda ns, d=.07: phrase(ns, [(x + q, x + q + 8) for x in (a, b) for q in range(0, 80, 8)], d)
    # introduction: last line of the tune as a brass call over a timpani roll
    for p, seat, tr in (('s', 'trumpets', 0), ('a', 'trumpets', 0), ('t', 'trombones', 0), ('b', 'trombones', 0), ('b', 'tuba', -12 + 12)):
        o.line(seat, carol(T, p, 0, tr, .54, 64, 80))
    o.line('horns', carol(T, 's', 0, -12, .5, 64, 80)).timp([(0, 48, .5), (3, 47, .4), (4, 45, .4), (6, 45, .42), (8, 42 + 12, .4), (11, 43, .4), (12, 50, .25, 14, .5), (14, 43, .55)]).line('violins', gliss(14, 16, 67, 86, (7, 9, 11, 0, 2, 4, 6), .3, .5), swell=0)
    # verse 1: woodwind choir with plucked strings, then bowed
    mv = F(part('s', a, .5))
    o.line('oboe', [q for q in mv if q.b < a + 16]).line('flute', F(part('s', a, .46, 12, 0, 16)) + F(part('s', a, .48, 12, 32, 48))).line('clarinet', F(part('a', a, .46, 0, 0, 32))).line('bassoon', F(part('t', a, .44, 0, 0, 32))).line('bassoon', F(part('b', a, .44, 0, 0, 32)))
    o.line('violins', [q for q in mv if q.b >= a + 16]).line('violins2', F(part('a', a, .42, 0, 16, 80))).line('violas', F(part('t', a, .42, 0, 16, 80))).line('celli', F(part('b', a, .44, 0, 16, 80))).line('basses', shift(F(part('b', a, .42, 0, 16, 80)), 0, -12))
    pz = lambda p, tr=0: [q.copy(d=min(q.d, 1), v=.42) for q in part(p, a, .42, tr, 0, 16)]
    o.short('violas', pz('t'), pizz=True).short('celli', pz('b'), pizz=True).short('basses', shift(pz('b'), 0, -12), pizz=True).short('violins2', pz('a'), pizz=True)
    o.keys('harp', broken(harm('G D/F# | G/B D | G Am | D G |', 4, a), [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 4, .5)], 43, 79, .36, 2))
    o.line('horns', part('t', a, .42, 0, 32, 80)).line('horns', part('a', a, .42, 0, 32, 64)).line('oboe', F(part('s', a, .46, 0, 48, 80))).line('trumpets', part('s', a, .46, 0, 64, 80)).line('trombones', part('b', a, .42, 0, 64, 80)).line('trombones', part('t', a, .4, 0, 64, 80))
    o.timp([(a + 32, 50, .36), (a + 40, 50, .36), (a + 46, 50, .3), (a + 64, 48, .42), (a + 72, 54, .36), (a + 76, 50, .2, a + 78, .5), (a + 78, 43, .5)]).cym([(b, 4, -1)])
    # verse 2: everybody, with a descant
    v = .62
    o.line('violins', F(part('s', b, v, 12, 0, 64), .05)).line('violins2', F(part('s', b, v - .02), .05)).line('trumpets', F(part('s', b, v - .04), .05)).line('trumpets', part('a', b, v - .1, 0, 48, 80)).line('horns', part('a', b, v - .04)).line('horns', part('t', b, v - .04)).line('violas', part('a', b, v - .06))
    o.line('trombones', part('t', b, v - .08)).line('trombones', part('b', b, v - .04)).line('celli', part('b', b, v)).line('basses', shift(part('b', b, v), 0, -12)).line('tuba', [q.copy(p=q.p - 12 if q.p > 43 else q.p) for q in part('b', b, v - .06)])
    o.line('flute', part('s', b, v - .08, 12, 32, 64)).line('oboe', part('s', b, v - .08, 0, 32, 64)).line('clarinet', part('a', b, v - .08, 0, 32, 64))
    o.line('violins:hi', parse('G5:1.5 G5:.5 A5:1 B5:1 | C6:1 B5:1 A5:2 | A5:1 G5:.5 F#5:.5 G5:1.5 B5:.5 | B5:1 A5:1 G5:2 |', b + 64, 4, .62), double=2)
    o.line('flute', parse('G6:1.5 G5:.5 A5:1 B5:1 | C6:1 B5:1 A5:2 | A5:1 G5:.5 F#5:.5 G5:1.5 B5:.5 | B5:1 A5:1 G5:2 |'.replace('G6:1.5', 'G5:1.5'), b + 64, 4, .54, tr=12))
    o.keys('tubular', [N(b + q, 2, p, .42) for q, p in ((0, 67), (4, 74), (8, 71), (14, 67), (32, 74), (40, 74), (46, 74), (48, 72), (54, 69), (62, 71), (64, 72), (70, 69), (78, 67))]).keys('glock', part('s', b, .26, 12, 48, 80))
    o.timp([(b + q, p, .5) for q, p in ((0, 43), (4, 47), (6, 50), (8, 47), (12, 50), (14, 43), (16, 43), (24, 47), (28, 43), (30, 50), (32, 50), (36, 54), (38, 50), (40, 50), (44, 54), (46, 50), (48, 48), (52, 45), (54, 45), (62, 43), (64, 48), (68, 45), (70, 45), (72, 54))] + [(b + 76, 50, .3, b + 78, .68), (b + 78, 43, .7)])
    o.hits([(b, 'clash', .5), (b, 'bdrum', .45), (b + 48, 'clash', .42), (b + 64, 'clash', .55), (b + 78, 'clash', .6), (b + 78, 'bdrum', .55)] + [(b + 32 + q, 'tri', .3) for q in (0, 2, 4, 6, 8, 10, 12, 14)]).cym([(b + 48, 2.5, -4), (b + 64, 4, -1), (b + 78, 2.5, -2)])
    z = b + 80
    for s_, t_ in (('trumpets', 'D5:.5 D5:.5 D5:1 E5:1 C5:1 | D5:4 |'), ('trumpets', 'B4:.5 B4:.5 B4:1 C5:1 A4:1 | B4:4 |'), ('horns', 'G4:.5 G4:.5 G4:1 G4:1 E4:1 | G4:4 |'), ('trombones', 'D4:2 C4:1 C4:1 | D4:4 |'), ('trombones', 'G3:2 C3:1 D3:1 | G2:4 |'), ('tuba', 'G2:2 C3:1 D3:1 | G2:4 |'), ('violins', 'G5:2 C6:1 A5:1 | G5:4 |'), ('violins2', 'D5:2 E5:1 F#5:1 | D5:4 |'), ('violas', 'B4:2 G4:1 C5:1 | B4:4 |'), ('celli', 'G3:2 C3:1 D3:1 | G2:4 |'), ('basses', 'G2:2 C2:1 D2:1 | G1:4 |')):
        o.line(s_, parse(t_, z, 4, .58))
    o.timp([(z, 43, .5), (z + 2, 48, .5), (z + 3, 50, .55), (z + 4, 43, .35, z + 6.6, .68), (z + 6.7, 43, .66)]).keys('tubular', [N(z + 4, 5, 67, .44), N(z + 4, 5, 74, .38)]).hits([(z + 4, 'clash', .5)]).keys('harp', roll('G', z + 4, 5, 43, 91, .5, .025))
    info = dict(tempo=tempo, all=o.notes, mel=dict(v1=mv), refs=dict(v1=('hark', None)))
    o.mix('orch_hark_the_herald', {'violins': -21, 'violins:hi': -24.5, 'violins2': -23.5, 'violas': -24, 'celli': -22.5, 'basses': -25.5, 'clarinet': -26.5, 'flute': -26.5, 'oboe': -25.5, 'bassoon': -27, 'horns': -24, 'trumpets': -22.5, 'trombones': -24.5, 'tuba': -27, 'timpani': -26, 'tubular': -29.5, 'glock': -34, 'harp': -28, 'perc': -31, 'perc:cym': -31},
          arc=[(0, -1), (14, -.5), (a, 1.8), (a + 40, 1), (a + 70, 0), (b, -.3), (b + 64, .4), (L, 0)], tail=1.8)
    return info


# ------------------------------------------------------------------ The Holly and the Ivy (traditional)
def holly():
    T = 'holly'
    V = 48.
    s1, s2, md, s3 = 12., 60., 108., 120.
    e = s3 + V
    L = e + 15
    tempo = Tempo([(0, 116), (s1, 118), (s2, 120), (s3, 116), (e, 114), (L, 108)], L, phrases=[(x + o - 1, x + o + 11, .04) for x in (s1, s2, s3) for o in range(0, 48, 12)], rits=[(s1 - 4, s1 - 1, .14), (s2 - 4, s2 - 1, .10), (s3 - 5, s3 - 1, .16), (e - 6, e - 1, .14), (L - 11, L - 3, .3)])
    o = Orch(tempo, L, 5, 8, SCORE_ONLY)
    part = lambda p, s, v, tr=0, x=None, y=None: carol(T, p, s - 1 + (x or 0), tr, v, x, y)
    F = lambda ns, s, d=.09: phrase(ns, [(s + q - 1, s + q + 11) for q in range(0, 48, 12)], d)
    C = 'C:.5 C/E:.5 G:1 C/G:1 | G:2 Em:1 | G/B:1 Em:1 C:1 | D:2 D7/F#:1 | Em:1 Em/B:1 Bm:1 | C:1 G:1 Em:.5 D/F#:.5 | C:.5 C/E:.5 G/D:1 D7:1 | G:3 |'
    cc = lambda s: harm(C + C, 3, s)
    dance = [(0, 0, 1), (1, 2, .5), (1.5, 3, .5), (2, 4, 1)]
    short = lambda ns, v: [q.copy(d=min(q.d, .9), v=v) for q in ns]
    # introduction: horn call in the distance, harp, sleigh bells
    o.line('horns', parse('G3:.5 G3:.5 G3:1 E4:1 | D4:3 | r:3 | r:3 |', 0, 3, .4)).line('horns', parse('r:3 | B3:3 | r:3 | r:3 |', 0, 3, .34)).line('flute', parse('r:3 | r:3 | B5:.5 C6:.5 B5:1 A5:1 | G5:2 |', 0, 3, .42, strict=False)).line('clarinet', parse('r:3 | r:3 | G4:1 G4:1 F#4:1 | G4:2 |', 0, 3, .38, strict=False))
    o.keys('harp', broken(harm('G | G | C:.5 C/E:.5 G/D:1 D7:1 | G |', 3, 0), [(0, 0, 1), (.5, 2, .5), (1, 3, 1), (1.5, 4, .5), (2, 5, 1)], 43, 79, .38, 3)).short('celli', parse('G2:1 r:2 | G2:1 r:2 | C3:.5 E3:.5 D3:1 D3:1 | G2:1 r:2 |', 0, 3, .42), pizz=True)
    # verse 1: oboe over harp and pizzicato
    m1 = F(part('s', s1, .5), s1)
    o.line('oboe', [q for q in m1 if q.b < s1 + 23]).line('flute', [q.copy(p=q.p + 12) for q in m1 if q.b >= s1 + 23])
    o.keys('harp', broken(cc(s1), [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 4, .5)], 43, 74, .36, 2, .05, .02, 1))
    o.short('violas', short(part('t', s1, .4), .38), pizz=True).short('celli', short(part('b', s1, .4), .44), pizz=True).short('basses', [q.copy(p=q.p - 12) for q in short(part('b', s1, .4), .4) if abs((q.b - s1) % 3) < .01], pizz=True).line('clarinet', F(part('a', s1, .36, 0, 24, 49), s1)).line('bassoon', F(part('t', s1, .32, 0, 24, 49), s1))
    # verse 2: clarinet and flute converse, violins answer in the chorus
    m2 = F(part('s', s2, .48), s2)
    o.line('clarinet', [q for q in m2 if q.b < s2 + 23]).line('bassoon', F(part('t', s2, .38, 0, 0, 24), s2)).line('flute', parse('r:1 | r:3 | r:1 B5:.5 D6:.5 G5:1 | r:3 | A5:.5 B5:.5 A5:1 F#5:1 | r:3 | r:3 | G5:.5 E5:.5 B5:1 C6:.5 A5:.5 | B5:2 |', s2 - 1, 3, .4, pickup=1, strict=False))
    o.line('violins', [q for q in m2 if q.b >= s2 + 23]).line('violins2', F(part('a', s2, .42, 0, 24, 49), s2)).line('violas', F(part('t', s2, .42, 0, 24, 49), s2)).line('celli', F(part('b', s2, .44, 0, 24, 49), s2)).short('celli', short(part('b', s2, .4, 0, 0, 24), .44), pizz=True).short('violas', short(part('a', s2, .4, 0, 0, 24), .36), pizz=True)
    o.line('basses', shift(part('b', s2, .4, 0, 24, 49), 0, -12)).keys('harp', broken([c for c in cc(s2) if c[0] < s2 + 23], [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 4, .5)], 43, 74, .34, 2, .05, .02, 2)).keys('celesta', part('s', s2, .26, 12, 24, 49))
    # interlude: running deer in the horns
    o.line('horns', parse('G3:.5 A3:.5 B3:.5 C4:.5 D4:1 | E4:.5 D4:.5 B3:1 G3:1 | C4:.5 D4:.5 E4:.5 F#4:.5 G4:1 | A4:1 F#4:1 |', md, 3, .5, strict=False)).line('horns', parse('G3:3 | G3:3 | G3:2 C4:1 | D4:1 D4:1 |', md, 3, .42, strict=False)).short('celli', parse('G2:1 D3:1 G2:1 | C3:1 G2:1 E3:1 | C3:1 G2:1 E3:1 | D3:1 D3:1 |', md, 3, .46, strict=False), pizz=True).short('basses', parse('G2:1 r:2 | C2:1 r:2 | C2:1 r:2 | D2:1 D2:1 |', md, 3, .44, strict=False), pizz=True)
    o.short('violins2', parse('r:1 [B4,D5]:1 [B4,D5]:1 | r:1 [B4,D5]:1 [B4,D5]:1 | r:1 [C5,E5]:1 [C5,E5]:1 | [A4,D5]:1 [A4,C5]:1 |', md, 3, .38, strict=False), pizz=True).timp([(md, 43, .34), (md + 6, 48, .34), (md + 9, 50, .2, md + 11, .44)])
    # verse 3: full, horns under the violins, trumpets only for the chorus
    m3 = F(part('s', s3, .58), s3, .07)
    o.line('violins', [q.copy(p=q.p + 12) for q in m3]).line('violins2', m3).line('violas', F(part('a', s3, .52), s3)).line('horns', F(part('t', s3, .5), s3)).line('horns', F(part('a', s3, .48), s3)).line('celli', F(part('b', s3, .54), s3)).line('basses', shift(part('b', s3, .52), 0, -12))
    o.line('flute', F(part('s', s3, .46, 24, 24, 49), s3)).line('oboe', F(part('s', s3, .48, 12, 0, 24), s3)).line('trumpets', F(part('s', s3, .46, 0, 24, 49), s3)).line('trombones', part('t', s3, .42, 0, 24, 49)).line('trombones', part('b', s3, .44, 0, 24, 49)).line('bassoon', part('b', s3, .46))
    o.keys('harp', broken(cc(s3), [(0, 0, .5), (.5, 2, .5), (1, 4, .5), (1.5, 5, .5)], 43, 84, .44, 2, .05, .02, 3)).keys('glock', part('s', s3, .22, 12, 24, 49))
    o.timp([(s3 + q, p, .42) for q, p in ((0, 48), (3, 43), (9, 50), (12, 52), (15, 48), (21, 43), (24, 48), (27, 43), (33, 50), (36, 52), (39, 48))] + [(s3 + 43, 50, .26, s3 + 45, .56), (s3 + 45, 43, .56)]).cym([(s3, 2.5, -4), (s3 + 24, 2.5, -3)]).hits([(s3 + 24, 'clash', .4)] + [(s3 + q, 'tri', .3) for q in range(24, 46, 3)])
    # close
    o.line('violins', parse('B4:.5 C5:.5 B4:1 A4:1 | B4:3 | G4:9 |', e - 0, 3, .42, strict=False)).line('violas', parse('G4:1 G4:1 F#4:1 | G4:3 | D4:9 |', e, 3, .38, strict=False)).line('violas', parse('E4:1 D4:1 C4:1 | D4:3 | B3:9 |', e, 3, .36, strict=False)).line('celli', parse('C3:1 D3:1 D3:1 | E3:3 | G2:9 |', e, 3, .4, strict=False)).line('basses', parse('C2:1 D2:1 D2:1 | E2:3 | G1:9 |', e, 3, .36, strict=False))
    o.line('horns', parse('r:3 | r:3 | r:1 G3:.5 G3:.5 G3:1 | E4:1 D4:5 |', e, 3, .36, strict=False)).line('flute', parse('r:3 | r:3 | r:3 | r:1 B5:.5 C6:.5 B5:1 | A5:1 G5:2 |', e, 3, .36, strict=False)).keys('celesta', parse('r:3 | r:3 | r:3 | r:3 | r:1 G6:2 |', e, 3, .3)).keys('harp', broken(harm('G | G |', 3, e + 6), [(0, 0, 1), (.5, 2, .5), (1, 3, 1), (1.5, 4, .5), (2, 5, 1)], 43, 79, .32, 3) + roll('G', e + 12, 3, 43, 86, .3, .07)).timp([(e + 12, 43, .2)])
    jing = [(b, 'sleigh', .46 if (b % 3) == 0 else .30) for b in np.arange(0, s2 + 24, 1.) if not s1 <= b < s1 + 24] + [(b + h, 'sleigh', .42 if (b % 3) == 0 and h == 0 else .26) for b in np.arange(md, e, 1.) for h in ((0, .5) if b % 3 == 1 else (0,))] + [(b, 'sleigh', .3) for b in (e + 6, e + 7, e + 8, e + 9, e + 10, e + 11, e + 12)]
    o.hits(jing, 'perc:sleigh')
    info = dict(tempo=tempo, all=o.notes, mel=dict(v1=m1), refs=dict(v1=('holly', None)))
    o.mix('orch_holly_and_ivy', {'violins': -21.5, 'violins2': -24, 'violas': -25, 'celli': -23, 'basses': -26, 'clarinet': -23.5, 'flute': -24.5, 'oboe': -23.5, 'bassoon': -27.5, 'horns': -24.5, 'trumpets': -26, 'trombones': -27.5, 'timpani': -28, 'glock': -34, 'celesta': -31, 'harp': -25, 'perc': -34, 'perc:cym': -34, 'perc:sleigh': -34},
          arc=[(0, 1), (s1, 1), (s2, .5), (md, 0), (s3, -.5), (e, .5), (L, 1.5)])
    return info


PIECES = dict(bells=bells, ocome=ocome, hark=hark, holly=holly)
if __name__ == '__main__':
    for k in (sys.argv[1:] or PIECES):
        PIECES[k]()
