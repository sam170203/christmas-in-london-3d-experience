"""The finale: Silent Night (Gruber, 1818) for music box, piano and distant strings."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from lib.score import N, parse, Tempo, Feel, shift, phrase, dynamics, metre
from lib.arrange import harm, broken, inner, bassline, stage, roll
from lib import player as P
from lib.paths import SR
from music.peaceful import strings, ped, spans

SCORE_ONLY = False
TUNE = '''F4:.75 G4:.25 F4:.5 D4:1.5 | F4:.75 G4:.25 F4:.5 D4:1.5 | C5:1 C5:.5 A4:1.5 | Bb4:1 Bb4:.5 F4:1.5 | G4:1 G4:.5 Bb4:.75 A4:.25 G4:.5 | F4:.75 G4:.25 F4:.5 D4:1.5 | G4:1 G4:.5 Bb4:.75 A4:.25 G4:.5 | F4:.75 G4:.25 F4:.5 D4:1.5 |
          C5:1 C5:.5 Eb5:.75 C5:.25 A4:.5 | Bb4:1.5 D5:1.5 | Bb4:.5 F4:.5 D4:.5 F4:.75 Eb4:.25 C4:.5 | Bb3:3 |'''


def wish():
    H1 = 'Bb | Bb | F7 | Bb | Eb | Bb | Eb | Bb | F7 | Bb | Bb/F:1.5 F7:1.5 | Bb |'
    H2 = 'Bbadd9 | Gm7 | F9sus:1.5 F7:1.5 | Bb/D | Ebmaj7 | Bb/D:1.5 Gm7:1.5 | Ebmaj7:1.5 Cm7:1.5 | Bb/F:1.5 Gm7:1.5 | Cm7/Eb:1.5 F7:1.5 | Bb/D:1.5 Gm7:1.5 | Bb/F:1.5 F7:1.5 | Bbadd9 |'
    H3 = 'Bb | Bb/D | F/C:1.5 F7:1.5 | Gm7:1.5 Bb/F:1.5 | Ebmaj7:1.5 Eb:1.5 | Bb/D | Ebmaj7:1.5 Cm7:1.5 | Bb/F:1.5 Gm7:1.5 | Cm7/Eb:1.5 F7:1.5 | Gm7:1.5 Ebmaj7:1.5 | Bb/F:1.5 F7:1.5 | Bb |'
    M = 'Ebmaj7 | Bb/D | Cm7 | F9sus:1.5 F7:1.5 |'
    CO = 'Ebmaj7:1.5 Bb/D:1.5 | Cm7:1.5 F7:1.5 | Bb | Bb | Bb |'
    ch = harm(H1 + H2 + M + H3 + CO, 3, 6)
    ch = harm('Bb | Bb |', 3) + ch
    v1, v2 = 6., 42.
    md, v3 = 78., 90.
    co = 126.
    L = co + 15
    tempo = Tempo([(0, 60), (v1, 62), (v2, 60), (md, 63), (v3, 62), (co, 57), (L, 50)], L, phrases=[(x + o, x + o + 6, .05) for x in (v1, v2, v3) for o in range(0, 36, 6)],
                  rits=[(v1 + 31, v1 + 36, .12), (v2 + 31, v2 + 36, .12), (v3 - 3, v3, .16), (v3 + 24, v3 + 28.5, .08), (v3 + 31, v3 + 36, .16), (co + 3, co + 12, .42)], breath=[(v2, .35), (v3, .15), (co, .5)])
    # a real music box: tune on the upper comb, simple broken chords below, no dynamics to speak of
    mb1 = parse(TUNE, v1, 3, .55, tr=12)
    mb_lo = broken([c for c in ch if c[0] < v2 and c[1] > 2], [(0, 0, .5), (.5, 1, .5), (1, 2, .5), (1.5, 0, .5), (2, 1, .5), (2.5, 2, .5)], 65, 80, .36, 3, .02) + broken([c for c in ch if v1 <= c[0] < v2 and c[1] < 2], [(0, 0, .5), (.5, 1, .5), (1, 2, .5)], 65, 80, .36, 1.5)
    mb_lo = [q for q in mb_lo if not any(abs(q.b - m.b) < .3 and abs(q.p - m.p) < 2 for m in mb1)]
    # piano verse
    p2 = parse(TUNE, v2, 3, .44)
    c2 = [c for c in ch if v2 <= c[0] < md]
    lh = broken([c for c in c2 if c[1] > 2], [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 4, .5), (2, 3, .5), (2.5, 2, .5)], 34, 58, .25, 3, .05, .015, 1) + broken([c for c in c2 if c[1] < 2], [(0, 0, .5), (.5, 2, .5), (1, 3, .5)], 34, 58, .25, 1.5, .05, .015, 2)
    al = inner(c2, p2, ((53, 65),), v=.25)[0]
    al = [q for q in al if q.p < min((m.p for m in p2 if m.b < q.b + q.d and m.b + m.d > q.b), default=99) - 1]
    s2 = inner(c2, [q.copy(p=q.p + 12) for q in p2], ((65, 77), (57, 69), (50, 62)), v=.24)
    for q in s2:
        dynamics(q, [(v2, -.12), (v2 + 12, -.02), (v2 + 27, .04), (md, -.02)])
    s2 = [[n for n in q if n.b >= v2 + 6] for q in s2]
    # a cello answers
    vc = parse('G3:1.5 Bb3:1 D4:.5 | F4:2 D4:1 | Eb4:1 D4:.5 C4:1 Bb3:.5 | A3:1.5 C4:1.5 |', md, 3, .5)
    vc = [q.copy(p=q.p + 0) for q in vc]
    pm = broken([c for c in ch if md <= c[0] < v3 and c[1] > 2], [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 4, .5), (2, 5, .5), (2.5, 4, .5)], 34, 72, .27, 3) + broken([c for c in ch if md <= c[0] < v3 and c[1] < 2], [(0, 0, .5), (.5, 2, .5), (1, 3, .5)], 34, 72, .27, 1.5)
    # last verse: strings carry the tune, music box far above, piano rocking beneath
    m3 = parse(TUNE, v3, 3, .46, tr=12)
    ar = [(v3, -.06), (v3 + 12, .02), (v3 + 24, .12), (v3 + 28, .14), (v3 + 36, -.10)]
    dynamics(m3, ar)
    c3 = [c for c in ch if v3 <= c[0] < co]
    s3 = inner(c3, m3, ((65, 77), (57, 69), (50, 62)), v=.38)
    b3 = bassline(c3, 38, 51, .38)
    for q in s3 + [b3]:
        dynamics(q, ar)
    p3 = broken([c for c in c3 if c[1] > 2], [(0, 0, .5), (.5, 2, .5), (1, 3, .5), (1.5, 5, .5), (2, 4, .5), (2.5, 3, .5)], 34, 74, .28, 3, .05, .015, 3) + broken([c for c in c3 if c[1] < 2], [(0, 0, .5), (.5, 2, .5), (1, 4, .5)], 34, 74, .28, 1.5, .05, .015, 4)
    mb3 = parse('r:3 | r:1.5 F6:.5 Bb6 D7 | r:3 | r:1.5 F6:.5 Bb6 D7 | r:3 | r:1.5 F6:.5 Bb6 D7 | r:3 | r:1.5 D6:.5 F6 Bb6 |', v3, 3, .42) + [q.copy(v=.42, p=q.p + 12) for q in parse(TUNE, v3, 3, .42, tr=12) if q.b >= v3 + 24]
    # coda: the box winds down on the last phrase
    cd = parse('C6:1 C6:.5 Eb6:.75 C6:.25 A5:.5 | Bb5:.5 F5:.5 D5:.5 F5:.75 Eb5:.25 C5:.5 | Bb4:3 | F5:1 Bb5:1 D6:1 | Bb6:3 |'.replace('C6:1 C6:.5 Eb6:.75 C6:.25 A5:.5', 'G5:1 G5:.5 Bb5:.75 A5:.25 F5:.5'), co, 3, .5)
    cdl = parse('r:.5 Bb4:.5 Eb5 r Bb4 D5 | r:.5 G4:.5 Bb4 r A4 Eb5 | r:.5 D5:.5 F5 Bb5 F5 D5 |', co, 3, .34)
    hush = [N(co, 9, p, .2) for p in ()] + parse('G4:1.5 F4:1.5 | Eb4:1.5 Eb4:1.5 | D4:8 |', co, 3, .24, strict=False) + parse('Bb3:1.5 Bb3:1.5 | G3:1.5 A3:1.5 | Bb3:8 |', co, 3, .22, strict=False) + parse('Eb3:1.5 D3:1.5 | C3:1.5 F3:1.5 | Bb2:8 |', co, 3, .24, strict=False)
    pe = [N(co + 6, 9, p, v) for p, v in ((34, .2), (46, .16), (53, .16), (58, .15))]
    piano = metre(phrase(p2, spans(v2, md, 6), .10), 3) + lh + al + pm + p3 + pe
    box = mb1 + mb_lo + mb3 + cd + cdl
    allp = piano + box + sum(s2 + s3, []) + b3 + vc + m3 + hush
    info = dict(tempo=tempo, all=allp, mel=dict(v1=mb1, v2=p2, v3=m3), refs=dict(v1=('silent', None)))
    if SCORE_ONLY:
        return info
    total = float(tempo(L)) + 6
    n = int(total * SR)
    st3 = strings(phrase(m3, spans(v3, co, 6), .06), s3, b3, tempo, n, 500, 2)
    st2 = strings(None, s2, None, tempo, n, 520, 2)
    st = {k: st3.get(k, 0) + .9 * st2.get(k, 0) for k in set(st3) | set(st2)}
    st['violas'] = P.pad(hush, tempo, n, Feel(540), 'violas', 3, 1, 54, out=st['violas']) if min(q.p for q in hush) >= 48 else st['violas'] + P.pad([q for q in hush if q.p >= 48], tempo, n, Feel(540), 'violas', 3, 1, 54)
    st['celli'] = st['celli'] + P.pad([q for q in hush if q.p < 48], tempo, n, Feel(541), 'celli', 3, 1, 55)
    parts = dict(piano=P.keys(piano, tempo, n, Feel(501, .012, .010, .02, 0, .010, .012), 'piano', pedal=ped(ch), soft=7) + P.release_noise(p2 + lh, tempo, n, 6) * .45,
                 box=P.tines(box, tempo, n, Feel(502, .005, .003, .02), 5), **st)
    parts['celli:solo'] = P.line(phrase(vc, [(md, v3)], .10), tempo, n, Feel(503, .012, .01, .02), 'celli', double=0, porta=.12, vib=(5.0, 10, .3), swell=3.5, seed=56)
    stage('wish_silent_night', tempo, total, parts, {'box': -22.5, 'piano': -21, 'violins': -23.5, 'violins2': -27.5, 'violas': -27, 'celli': -26.5, 'basses': -30, 'celli:solo': -23},
          over={'piano': dict(room='parlour', wet=1.2, rev={'hall': .12}, eq=(('hs', 5200, .6, -4),)), 'box': dict(room='parlour', wet=1.0, rev={'hall': .14}), **{k: dict(room='church', wet=1.25, eq=(('hs', 3500, .6, -3),)) for k in ('violins', 'violins2', 'violas', 'celli', 'basses')}, 'celli:solo': dict(pan=.22, wet=1.1)},
          arc=[(0, 1.5), (v1 + 30, 1.5), (v2, .5), (md, 0), (v3, -.5), (v3 + 28, 0), (co, 2), (L, 2)], target=-16.5, tail=2.5)
    return info


PIECES = dict(wish=wish)
if __name__ == '__main__':
    wish()
