"""Programme 1: a late-night quartet. Own arrangements of public-domain carols."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from lib.score import N, parse, Tempo, Feel, shift, cut, phrase, dynamics, end
from lib.theory import chart, comp, walk, lead, avoid, voicing, tones
from lib import player as P, kit
from lib.mix import Mix, write
from lib.paths import SR

SCORE_ONLY = False      # set by qc.py to inspect the notes without rendering

MUTE = (('pk', 2100, .9, -5), ('pk', 700, .8, 1.5), ('hs', 4200, .6, -5))      # takes the wasp out of the harmon mute

# comping rhythms (4/4): (beat, length, dynamic)
C4 = [
    [(0, 1.0, .02), (1.5, .5, .04)],
    [(1.5, .5, .04), (3, .6, -.02)],
    [(.5, .5, .02), (2.5, 1.2, .03)],
    [(1, .5, 0), (2.5, .5, .04)],
    [(0, 2.2, -.02), (3.5, .5, .04)],
    [(1.5, 1.8, .02)],
    [(.5, .5, .0), (1.5, .5, .03), (3.5, .5, .03)],
]
C4_soft = [[(0, 3.2, 0)], [(0, 1.8, 0), (2.5, 1.2, -.03)], [(.5, 2.5, -.02)], [(1.5, 2.2, 0)]]
C3 = [[(0, 1.6, .02), (1.5, 1.2, .0)], [(1, .6, 0), (2, .8, .02)], [(0, .6, .02), (1.5, 1.2, .02)], [(1.5, 1.3, .03)], [(0, 2.6, 0)]]


def brushes(b0, b1, bar=4, seed=0, ride=False, light=0., accents=(), sw=None):
    """2 and 4 on the hi-hat foot, taps on the snare, optional ride, feathered bass drum."""
    r = np.random.default_rng(seed)
    ev = []
    b = b0
    while b < b1 - 1e-6:
        for k in range(bar):
            if (bar == 4 and k in (1, 3)) or (bar == 3 and k == 1):
                ev.append((b + k, 'hatfoot', .5 + r.normal(0, .03) + light))
            if bar == 4 or k == 0:
                ev.append((b + k, 'kick', .16 + (.05 if k == 0 else 0) + light * .5))
        if ride:
            pat = [(0, .5), (1, .6), (1.5, .4), (2, .5), (3, .6), (3.5, .42)] if bar == 4 else [(0, .56), (1, .46), (1.5, .36), (2, .5)]
            for q, v in pat:
                if q in (1.5, 3.5) and r.random() < .16:
                    continue
                ev.append((b + q, 'ride', v - .08 + r.normal(0, .035) + light))
        else:                                               # brush taps: "tah  ta-ka" over the swirl
            pat = [(1, .40), (1.5, .24), (3, .42), (3.5, .26)] if bar == 4 else [(1, .3), (2, .36), (2.5, .22)]
            for q, v in pat:
                if q % 1 and r.random() < .3:
                    continue
                ev.append((b + q, 'snare', v + r.normal(0, .03) + light))
        if r.random() < .28:                                 # conversational ghost notes
            ev.append((b + float(r.choice([.5, 2.5, bar - .5])), 'edge', .2 + r.random() * .1))
        b += bar
    return ev + [(q, k, v) for q, k, v in accents]


def band(name, tempo, total, parts, balance=None, room='club', wet=.17, tone=(), arc=None, reed_eq=()):
    """Shared mix for the quartet: a small wooden room, instruments close, a little plate on the melody."""
    M = Mix(total)
    lv = dict(piano=-20.5, comp=-26, bass=-23.5, vibes=-21.5, reed=-20.5, swirl=-34, kit=-31)
    lv.update(balance or {})
    for k, x in parts.items():
        if k == 'bass':
            M.add(k, x, lv[k], eq=(('hp', 46), ('pk', 105, .9, 1.0), ('pk', 420, 1, -2.5), ('pk', 1900, .9, 3), ('lp', 7500, .6)), rev={room: wet * .45}, width=.35, comp=dict(thr=-22, ratio=2.6, att=.012, rel=.14))
        elif k in ('piano', 'comp'):
            M.add(k, x, lv[k], pan=-.12, width=.8, eq=(('hp', 55), ('pk', 260, .9, -2), ('pk', 3000, .8, 1), ('hs', 9000, .7, -1.5)), rev={room: wet, 'plate': .05})
        elif k == 'vibes':
            M.add(k, x, lv[k], pan=.22, width=.8, eq=(('hp', 120), ('pk', 700, .8, -1), ('hs', 6000, .7, 1)), rev={room: wet, 'plate': .10})
        elif k == 'reed':
            M.add(k, x, lv[k], pan=.12, width=.5, eq=(('hp', 140), ('pk', 1100, 1, -1.5), ('hs', 7000, .7, -1)) + tuple(reed_eq), rev={room: wet, 'plate': .14}, comp=dict(thr=-22, ratio=2, att=.02, rel=.2))
        elif k == 'kit':
            M.add(k, x, lv[k], eq=(('hp', 45), ('pk', 380, .9, -2), ('hs', 9000, .7, -1)), rev={room: wet * 1.1})
        elif k == 'swirl':
            M.add(k, x, lv[k], eq=(('hp', 420), ('lp', 10500, .6)), rev={room: wet * .6})
    if arc:
        arc = [(float(tempo(q)), v) for q, v in arc]
    y = M.master(-16, tone=(('hs', 9000, .7, .8),) + tuple(tone), note=name, arc=arc, tail=2.2)
    write(name, y)
    print(M.report)
    return y


def layout(form, bar=4):
    """[(name, chart text)] -> chart, section starts, length"""
    ch, pos, t = [], {}, 0.
    for k, f in form:
        c = chart(f, bar, t)
        pos[k] = t
        ch += c
        t = c[-1][0] + c[-1][1]
    pos['end'] = t
    return ch, pos, t


def sub(ch, a, b):
    return [c for c in ch if a - 1e-6 <= c[0] < b - 1e-6]


def arches(a, b, step):
    return [(x, x + step) for x in np.arange(a, b, step)]


# ------------------------------------------------------------------ Jingle Bells
def jingle():
    """Medium swing in F, piano head, vibes verse, split solo chorus, tag."""
    A = 'F69 | Em7b5 A7b9 | Dm9 Db9#11 | Cm9 F13b9 | Bb69 | Eb9#11 D7b9 | Gm9 C13 | C9sus C7b9 |'
    A2 = 'F69 | Em7b5 A7b9 | Dm9 Db9#11 | Cm9 F13b9 | Bb69 | Eb9#11 D7b9 | Gm9 C13 | F69 C7alt |'
    B = '''Fmaj9 | Dm9 | Cm9 F13 | Bbmaj9 | Gm9 | C13 | C9sus C7b9 | F69 C7#5 |
           Fmaj9 | Dm9 | Cm9 F13 | Bbmaj9 Bdim7 | Gm9 | Am7 D7b9 | Gm9 C13 | F69 C7alt |'''
    intro = 'Fmaj9 D7b9 | Gm9 C13 | Am7 D7b9 | Gm9 C7alt |'
    tag = 'Am7 D7b9 | Gm9 C13 | Am7 D7b9 | Gm9 C13b9 | F69 | Bb9#11 | F69 |'
    A2t = A2.replace('F69 C7alt |', '')
    form = [('intro', intro), ('A1', A + A2), ('B', B), ('S', A + A2), ('A3', A + A2t), ('tag', tag)]
    ch, pos, L = layout(form)
    tempo = Tempo([(0, 148), (pos['S'], 152), (pos['tag'], 149), (L, 146)], L, rits=[(L - 10, L - 3, .3)])

    a = 'A4:1. A4:1. A4:1.5 C5:.5! | A4:1. A4:1. A4:2 | A4:1 C5:1 F4:1.5 G4:.5 | A4:3 r:1 |' \
        'Bb4:1. Bb4:1. Bb4:1.5 Bb4:.5! | Bb4:1 A4:1. A4:1.5 A4:.5! | A4:1 G4:1 G4:1 A4:1 |'
    h1 = a + 'G4:2 C5:1.5 r:.5 |' + a.replace('A4:3 r:1', 'A4:2 r:.5 C5:.5! D5:.5! C5:.5!') .replace('A4:1 G4:1 G4:1 A4:1', 'C5:1. C5:1. Bb4:1 G4:1') + 'F4:2.5 r:1.5 |'
    # (second eight ends C C Bb G | F)
    pno_intro = 'r:.5 [A4,C5]:.5 [A4,C5]:1. [A4,C5]:1.5 F#4:.5 | [Bb4,D5]:1.5 A4:.5 G4:.5 E4:.5 D4:1 | r:.5 [G4,C5]:.5 [G4,C5]:1. A4:.5 C5:.5 Eb5:1 | D5:.5 Bb4:.5 A4:.5 G4:.5 [E4,Ab4]:1.5 r:.5 |'
    melA = parse(h1, pos['A1'], 4, .62)
    verse = 'C5:1. A5:1 G5:1 F5:1 | C5:2.5 r:.5 C5:.5! C5:.5 | C5:1 A5:1. G5:1.5 F5:.5 | D5:3 D5:1! |' \
            'D5:1 Bb5:1. A5:1 G5:1 | E5:2.5 r:.5 E5:1! | C6:1. C6:1. Bb5:1.5 G5:.5 | A5:2.5 r:.5 C5:1! |' \
            'C5:1. A5:1 G5:1.5 F5:.5 | C5:3 C5:1! | C5:1 A5:1. G5:1 F5:1 | D5:2 r:1 D5:1! |' \
            'D5:1 Bb5:1 A5:1 G5:1 | C6:1. C6:1. C6:1.5 C6:.5 | D6:1 C6:1 Bb5:1 G5:1 | F5:2.5 r:1.5 |'
    melB = parse(verse, pos['B'], 4, .58)
    vs = '''r:.5 C5 D5 F5 A5:1 G5:.5 F5 | E5:.5 G5 Bb5 A5 G5:1/3 F5 E5 C#5:1 | D5:1.5 A4:.5 r:.5 F5 Eb5 B4 | Bb4:.5 C5 Eb5 G5 F5 Eb5 C5 A4 |
            D5:1.5 C5:.5 Bb4 C5 D5 F5 | G5:1 F5:.5 Db5 Eb5 C5 A4 F#4 | G4:.5 Bb4 D5 F5 A5:1/3 G5 E5 D5:1 | C5:1.5 Db5:.5 Bb4 G4 E4:1 |'''
    ps = '''A4:.5 C5 D5 C5 A4 G4 F4 D4 | E4:.5 G4 Bb4 D5 C#5:1 Bb4:.5 A4 | F5:1 E5:.5 C5 r Ab4 B4 Eb5 | D5:1.5 Bb4:.5 A4 Gb4 F4 Eb4 |
            D4:.5 F4 G4 Bb4 C5:1 r:.5 D5 | Db5:.5 Bb4 A4 G4 F#4 A4 C5 Eb5 | D5:.5 Bb4 G4 A4 Bb4 C5 D5 E5 | F5:1 r:.5 [C5,F5]:.5 r:1 r:1 |'''
    solo_v = parse(vs, pos['S'], 4, .6)
    solo_p = parse(ps, pos['S'] + 32, 4, .62)
    out = 'A5:1. A5:1. A5:1.5 C6:.5! | A5:1. A5:1. A5:2 | A5:1 C6:1 F5:1.5 G5:.5 | A5:2.5 r:1.5 |' \
          'Bb5:1. Bb5:1. Bb5:1.5 Bb5:.5! | Bb5:1 A5:1. A5:1.5 A5:.5! | A5:1 G5:1 G5:1 A5:1 | G5:2 C6:2 |' \
          'A5:1. A5:1. A5:1.5 C6:.5! | A5:1. A5:1. A5:2 | A5:1 C6:1 F5:1.5 G5:.5 | A5:2 r:2 |' \
          'Bb5:1. Bb5:1. Bb5:1.5 Bb5:.5! | Bb5:1 A5:1. A5:1.5 A5:.5! | C6:1. C6:1. Bb5:1 G5:1 |'
    melO = parse(out, pos['A3'], 4, .6)
    tg = 'A5:2.5 r:1.5 | C6:1. C6:1. Bb5:1 G5:1 | A5:2 r:2 | C6:1 C6:1 Bb5:1.5 G5:.5 | F5:4 | r:4 | r:4 |'
    melT = parse(tg, pos['tag'], 4, .56)
    fill = parse('r:4 | r:4 | r:.5 [E4,A4]:.5 [E4,A4]:1 [D#4,F#4]:1 r:1 | r:4 | r:1.5 [A4,D5]:.5 r:.5 [A4,D5]:.5 [G4,C5]:1 | r:.5 D5:.5 E5 G5 Bb5:1/3 A5 G5 E5:1/3 D5 C5 |', pos['tag'], 4, .5)
    last = [N(L - 4, 9, p, v) for p, v in ((41, .4), (48, .34), (57, .36), (62, .36), (67, .4), (72, .44), (76, .42))]

    comp_head = comp([c for c in ch if pos['A1'] <= c[0] < pos['B']], C4, melA, 3, .36, 55)
    comp_intro = comp(sub(ch, 0, pos['A1']), C4_soft, parse(pno_intro, 0, 4, .56), 8, .34, 54)
    comp_b = comp([c for c in ch if pos['B'] <= c[0] < pos['S']], C4, melB, 4, .42, 60)
    comp_sv = comp([c for c in ch if pos['S'] <= c[0] < pos['S'] + 32], C4, solo_v, 5, .42, 58)
    comp_sp = comp([c for c in ch if pos['S'] + 32 <= c[0] < pos['A3']], C4, solo_p, 6, .34, 53, n=3)
    comp_o = comp([c for c in ch if pos['A3'] <= c[0] < L - 4], C4, melO + melT, 7, .43, 60)
    pn = parse(pno_intro, 0, 4, .56) + phrase(melA, [(pos['A1'] + i * 16, pos['A1'] + i * 16 + 16) for i in range(4)], .1) + phrase(solo_p, [(pos['S'] + 32 + i * 8, pos['S'] + 40 + i * 8) for i in range(4)], .14)
    vb = phrase(melB, [(pos['B'] + i * 16, pos['B'] + 16 + i * 16) for i in range(4)], .1) + phrase(solo_v, [(pos['S'] + i * 8, pos['S'] + 8 + i * 8) for i in range(4)], .14) + melO + melT
    bs = walk([c for c in ch if c[0] < pos['A1'] + 32], 11, two=True) + walk([c for c in ch if pos['A1'] + 32 <= c[0] < L - 12], 12) + parse('F2:1 A2:1 C3:1 D3:1 | Bb2:2 Bb1:1.5 C2:.5 | F1:4 |', L - 12, 4, .6)
    sw = .645
    total = float(tempo(L)) + 6
    n = int(total * SR)
    info = dict(tempo=tempo, ch=ch, mel=dict(head=melA, verse=melB, solo=solo_v + solo_p, out=melO + melT), all=pn + comp_intro + comp_head + comp_b + comp_sv + comp_sp + comp_o + fill + vb + last, bass=bs,
                refs=dict(head=('abc:Jingle Bells', (52, 104)), out=('abc:Jingle Bells', (52, 104)), verse=('abc:Jingle Bells', (0, 52))))
    if SCORE_ONLY:
        return info
    parts = dict(
        piano=P.keys(pn, tempo, n, Feel(1, .008, .006, .04, -.004, .006, swing=sw), pedal=None),
        comp=P.keys(comp_intro + comp_head + comp_b + comp_sv + comp_sp + comp_o + fill, tempo, n, Feel(2, .008, .006, .03, .010, .005, swing=sw)) + P.keys(last, tempo, n, Feel(9, .004, .0, .02, 0, .028)),
        vibes=P.keys(vb, tempo, n, Feel(3, .008, .007, .04, .012, .004, swing=sw), 'vibes'),
        bass=P.bass(bs, tempo, n, Feel(4, .005, .005, .035, -.006, swing=sw), seed=2),
        swirl=kit.swirl(n, tempo, 0, L - 4, 1),
    )
    acc = [(pos['B'] - 1.5, 'snare', .5), (pos['S'] - .5, 'crash', .32), (pos['A3'] - .5, 'snare', .55), (pos['A3'], 'crash', .3), (L - 4, 'crash', .24), (L - 4, 'kick', .4)]
    ev = brushes(8, pos['B'], 4, 1) + brushes(pos['B'], pos['S'], 4, 2, light=.02) + brushes(pos['S'], pos['A3'], 4, 3, ride=True) + brushes(pos['A3'], L - 4, 4, 4, ride=True, light=.03) + acc
    parts['kit'] = P.drums(ev, n, tempo, Feel(5, .004, .004, .03, 0, swing=sw))
    band('jazz_jingle_bells', tempo, total, parts, arc=[(0, -3), (pos['A1'], -2), (pos['B'], -.5), (pos['S'], -1.5), (pos['A3'] - 8, .6), (pos['A3'] + 60, 1), (pos['tag'] + 16, -1), (L, -2)])
    return info


# ------------------------------------------------------------------ God Rest Ye Merry, Gentlemen
def godrest():
    """Minor swing in D minor. Clarinet low and warm over a bass figure; piano and clarinet solos."""
    vamp = 'Dm69 | Dm69 | Dm69 | Em7b5 A7b9 |'
    A1 = 'Dm69 | Bbmaj7#11 | Gm9 A7b9 | Dm69 A7b9 | Dm69 | Bbmaj7#11 | Gm9 A7b9 | Dm69 D7b9 |'
    B1 = 'Gm9 C13 | F69 Bbmaj7 | Gm9 A7b9 | C9sus C9 |'
    B2 = 'F69 | Em7b5 A7b9 | Dm69 | Gm9 C9sus | F69 Bbmaj9 | Em7b5 A7b9 | Dm69 |'
    form = [('intro', vamp), ('A', A1), ('B', B1 + B2 + 'Em7b5 A7alt |'), ('S1', A1), ('S2', B1 + 'F69 | Em7b5 A7b9 | Dm69 | Gm9 C9sus |'), ('B3', B1 + B2 + 'Bbmaj7#11 |'), ('out', 'Gm9 A7b9 | Dm69 | Bbmaj7#11 A7b9 | Dm69 | Dm69 |')]
    ch, pos, L = layout(form)
    tempo = Tempo([(0, 118), (pos['S1'], 121), (pos['out'], 118), (L, 116)], L, rits=[(L - 14, L - 4, .34)])
    a = 'D4:1. A4:1. A4:1.5 G4:.5 | F4:1 E4:1. D4:1.5 C4:.5! | D4:1 E4:1 F4:1 G4:1 | A4:3 '
    hA = 'D4:1! | ' + a + 'D4:1! | D4:1. A4:.5 C5:.5! A4:1.5 G4:.5 | F4:1.5 E4:.5 D4:1 C4:1 | D4:1. E4:1. F4:1.5 G4:.5 | A4:2.5 r:.5 A4:1! |'
    hB = '''Bb4:1 G4:1. A4:1 Bb4:1 | C5:1 D5:1. A4:1.5 G4:.5 | F4:1. D4:1. E4:1 F4:1 | G4:2.5 r:.5 F4:.5! G4:.5! |
            A4:2.5 Bb4:.5 A4:1 | A4:1 G4:1. F4:1 E4:1 | D4:1.5 r:.5 F4:.5 E4:.5 D4:1 | G4:2.5 r:.5 F4:.5! G4:.5! |
            A4:1 Bb4:1. C5:1 D5:1 | A4:1. G4:1. F4:1.5 E4:.5 | D4:3 r:1 |'''
    head = parse(hA, pos['A'] - 1, 4, .56, pickup=1) + parse(hB, pos['B'], 4, .58)
    s1 = '''r:.5 A4 D5 E5 F5:1 E5:.5 D5 | C5:.5 D5 F5 A5 E5:1.5 D5:.5 | Bb4:.5 D5 F5 A5 G5:1/3 F5 E5 C#5:1 | D5:1.5 A4:.5 r Bb4 C#5 E5 |
            F5:1 D5:.5 B4 A4 F4 D4:1 | r:.5 E4 F4 A4 C5 D5 E5 F5 | D5:.5 Bb4 A4 G4 F4 E4 C#4 E4 | D4:2 r:.5 F#4 A4 Eb5 |'''
    s2 = '''D5:1.5 Bb4:.5 C5 D5 E5:1 | F5:.5 E5 D5 C5 A4:1 D5:1 | Bb4:.5 A4 G4 F4 E4 G4 Bb4 C#5 | D5:2.5 r:1.5 |
            C5:.5 D5 F5:1 r:.5 A4 C5 D5 | E5:1.5 D5:.5 C#5 Bb4 G4 F4 | E4:.5 F4 A4 D5 E5:2 | D5:1/3 C5 Bb4 A4:1 G4:1 F4:.5! G4! |'''
    sol1, sol2 = parse(s1, pos['S1'], 4, .58), parse(s2, pos['S2'], 4, .58)
    h3 = '''Bb4:1 G4:1. A4:1 Bb4:1 | C5:1 D5:1. A4:1.5 G4:.5 | F4:1. D4:1. E4:1 F4:1 | G4:2.5 r:.5 F4:.5! G4:.5! |
            A4:2.5 Bb4:.5 A4:1 | A4:1 G4:1. F4:1 E4:1 | D4:1.5 r:.5 F4:.5 E4:.5 D4:1 | G4:2.5 r:.5 F4:.5! G4:.5! |
            A4:1 Bb4:1. C5:1 D5:1 | A4:1. G4:1. F4:1.5 E4:.5 | D4:2.5 r:.5 A4:.5! G4:.5! |  A4:2 r:2 |
            F4:1 G4:1. F4:1 E4:1 | D4:3 r:1 | F4:1 E4:1 C#4:1 E4:1 | D4:7 r:1 |'''
    re = parse(h3, pos['B3'], 4, .57)
    riff = 'D2:1.5 A2:.5 C3:1 A2:1 | D2:1.5 F2:.5 G2:1 Ab2:.5 A2:.5 |'
    bs = parse(riff + 'D2:1.5 A2:.5 C3:1 A2:1 | E2:1.5 Bb2:.5 A2:1 C#2:1 |', 0, 4, .6)
    bs = [b.copy(p=b.p if b.p >= 28 else b.p + 12) for b in bs]
    bs += walk(sub(ch, pos['A'], pos['B']), 21, two=True) + walk(sub(ch, pos['B'], pos['out'] + 4), 23) + parse('D2:2 A2:2 | Bb2:2 A2:2 | D2:7 r:1 |', pos['out'] + 4, 4, .56)
    answers = parse('r:4 | r:1 [F4,A4]:.5 [F4,A4]:.5. r:.5 [E4,G4]:.5 [F4,A4]:1 |', pos['intro'], 4, .4) + parse('r:2 r:.5 [G4,C#5]:.5 [F4,B4]:.5 [E4,Bb4]:.5 |', pos['A'] + 12, 4, .42) \
        + parse('r:2.5 A4:.5! C5:.5 E5:.5 |', pos['B'] + 12, 4, .4) + parse('r:1 D5:1/3 E5 F5 A5:1 r:1 |', pos['B'] + 40, 4, .42) + parse('r:2 E5:1/3 D5 C5 A4:.5 E4:.5 |', pos['B3'] + 44, 4, .4)
    lead_all = head + re
    cp = comp(sub(ch, 0, pos['A']), [[(1.5, .5, 0), (3, .5, .02)], [(1.5, .5, .02)]], answers, 31, .34, 56) + comp(sub(ch, pos['A'], pos['S1']), C4, head + answers, 32, .36, 57) \
        + comp(sub(ch, pos['S1'], pos['S2']), C4, sol1, 33, .32, 52, n=3) + comp(sub(ch, pos['S2'], pos['B3']), C4, sol2, 34, .4, 58) + comp(sub(ch, pos['B3'], L - 8), C4, re + answers, 35, .38, 57)
    last = [N(L - 8, 13, p, .36 + i * .015) for i, p in enumerate((50, 53, 59, 64, 69))] + [N(L - 5, 10, 81, .3), N(L - 4, 9, 86, .26)]
    sw = .66
    total = float(tempo(L)) + 5
    n = int(total * SR)
    info = dict(tempo=tempo, ch=ch, mel=dict(head=head, solo1=sol1, solo2=sol2, out=re), all=lead_all + sol1 + sol2 + answers + cp + last, bass=bs, refs=dict(head=('abc:God Rest Ye', None)))
    if SCORE_ONLY:
        return info
    cl = phrase(lead_all, arches(pos['A'], pos['S1'], 8) + arches(pos['B3'], L, 8), .1) + phrase(sol2, arches(pos['S2'], pos['B3'], 8), .12)
    parts = dict(
        reed=P.line(cl, tempo, n, Feel(11, .008, .008, .03, .012, swing=sw), 'clarinet', legato=.10, porta=.10, vib=(5.0, 9, .45), swell=3, seed=1),
        piano=P.keys(phrase(sol1, arches(pos['S1'], pos['S2'], 8), .13) + answers, tempo, n, Feel(12, .008, .006, .04, 0, .006, swing=sw)),
        comp=P.keys(cp, tempo, n, Feel(13, .008, .006, .03, .010, .005, swing=sw)) + P.keys(last, tempo, n, Feel(19, .004, 0, .02, 0, .035)),
        bass=P.bass(bs, tempo, n, Feel(14, .005, .005, .035, -.004, swing=sw), seed=3),
        swirl=kit.swirl(n, tempo, 4, L - 6, 2),
        kit=P.drums(brushes(8, pos['S1'], 4, 11) + brushes(pos['S1'], pos['B3'], 4, 12, ride=True) + brushes(pos['B3'], L - 8, 4, 13)
                    + [(pos['S1'] - .5, 'crash', .26), (pos['S2'] - 1.5, 'snare', .5), (pos['B3'] - 1, 'snare', .4), (pos['B3'] - .5, 'snare', .5), (L - 8, 'crash', .2)], n, tempo, Feel(15, .004, .004, .03, 0, swing=sw)),
    )
    band('jazz_god_rest', tempo, total, parts, dict(piano=-21, comp=-25.5), arc=[(0, -4), (pos['A'], -2), (pos['B'], -1), (pos['S1'], 0), (pos['S2'], .6), (pos['B3'], 0), (pos['out'], -1.5), (L, -3)])
    return info


# ------------------------------------------------------------------ We Three Kings
def kings():
    """Modal jazz waltz in G minor. Harmon-muted trumpet, vibes solo, open fourths in the piano."""
    V = 'Gm9 | C13 | D7b9 | Gm69 | Gm9 | C13 | D7b9 | Gm69 | Ebmaj9 | F13 | Bbmaj9 | Gm7 | Cm9 | D7b9 | Gm69 | Gm9 |'
    O = 'F13 | F13 |'
    C = 'Bb69 | Gm9 | Ebmaj9 | Bb69 | Bb69 | Gm9 | Ebmaj9 | D7b13 | Gm9 | F13 | Cm9 | F13sus | Bb69 | Gm9 | Ebmaj9 | D7b13 |'.replace('F13sus', 'F9sus')
    form = [('intro', 'Gm9 | C13 | ' * 4), ('V', V), ('O', O), ('C', C), ('S', V), ('V2', V), ('out', 'Gm9 | C13 | Gm9 | C13 | Ebmaj9 | D7b9 | Gm69 | Gm69 |')]
    ch, pos, L = layout(form, 3)
    tempo = Tempo([(0, 138), (pos['S'], 142), (pos['out'], 138), (L, 135)], L, rits=[(L - 12, L - 3, .36)])
    v = '''D5:2 C5:1 | Bb4:2 G4:1 | A4:1 Bb4:1 A4:1 | G4:3 | D5:2 C5:1 | Bb4:1.5 G4:1.5 | A4:1 Bb4:1. A4:1 | G4:2 r:1 |
           Bb4:2 Bb4:1 | C5:2 C5:1 | D5:2 D5:1 | F5:1 Eb5:1 D5:1 | C5:1 D5:1. C5:1 | Bb4:2 A4:1 | G4:3 | r:3 |'''
    c = '''Bb4:2 Bb4:1 | Bb4:2 F4:1 | Bb4:2 G4:1 | Bb4:2 r:1 | Bb4:2 Bb4:1 | Bb4:1.5 F4:1.5 | Bb4:2 G4:1 | Bb4:2 r:1 |
           Bb4:2 Bb4:1 | C5:2 D5:1 | Eb5:2 D5:1 | C5:2 D5:1 | Bb4:2 Bb4:1 | Bb4:2 F4:1 | Bb4:2 G4:1 | Bb4:3 |'''
    v2 = '''D5:2 C5:1 | Bb4:2 G4:1 | A4:1 Bb4:1 A4:1 | G4:2.5 r:.5 | D5:1.5 C5:1.5 | Bb4:2 G4:1 | A4:1 Bb4:1. A4:1 | G4:2 r:1 |
            Bb4:2 Bb4:1 | C5:2 C5:1 | D5:2 D5:1 | F5:1 Eb5:1 D5:1 | C5:1 D5:1 C5:1 | Bb4:2 A4:1 | G4:2 r:1 | r:3 |
            D5:3 | C5:3 | Bb4:3 | G4:2 r:1 | Bb4:2 C5:1 | A4:3 | G4:6 |'''
    m1, mo, mc, m2 = parse(v, pos['V'], 3, .56), parse('A4:3 | C5:2.5 r:.5 |', pos['O'], 3, .58), parse(c, pos['C'], 3, .6), parse(v2, pos['V2'], 3, .57)
    so = '''r:.5 D5 F5 G5 A5:1 | G5:.5 E5 D5 C5 Bb4:1 | A4:.5 C5 Eb5 F#5 Bb5:1 | A5:2 D5:1 | r:1 Bb4:.5 D5 F5 A5 | E5:1.5 D5:.5 C5 A4 | Bb4:.5 C5 D5 F#5 Eb5 C5 | D5:2.5 r:.5 |
            F5:1 D5:.5 Bb4 G4 F4 | A4:.5 C5 D5 G5 Eb5:1 | F5:1.5 D5:.5 C5 A4 | Bb4:1 D5:1 F5:1 | Eb5:.5 D5 C5 Bb4 G4 Eb4 | F#4:.5 A4 C5 Eb5 D5:1 | G4:.5 A4 Bb4 D5 E5:1 | D5:2 r:1 |'''
    sol = parse(so, pos['S'], 3, .58)
    # piano figure: stacked fourths rocking over the pedal point
    fig = parse('[A3,D4,G4]:1.5 [Bb3,D4,A4]:1.5 | [Bb3,E4,A4]:1.5 [G3,D4,G4]:1.5 | ' * 4, 0, 3, .42)
    fig_out = parse('[A3,D4,G4]:1.5 [Bb3,D4,A4]:1.5 | [Bb3,E4,A4]:1.5 [G3,D4,A4]:1.5 | ' * 2, pos['out'], 3, .4)
    vfill = parse('r:3 | r:.5 A5:.5! G5 E5 D5:1 |', pos['V'] + 18, 3, .42) + parse('D5:.5 G5 A5 D6:1.5 |', pos['V'] + 45, 3, .4) + parse('r:.5 F5:.5! G5 Bb5 D6:1 |', pos['C'] + 21, 3, .42) + parse('Bb4:.5 D5 F5 A5 D6:1 |', pos['V2'] + 45, 3, .42)
    mel = m1 + mo + mc + m2
    allm = mel + sol + vfill
    cp = comp(sub(ch, pos['V'], pos['S']), C3, mel + vfill, 41, .38, 58, bar=3) + comp(sub(ch, pos['S'], pos['V2']), C3, sol, 42, .42, 56, bar=3) + comp(sub(ch, pos['V2'], pos['out']), C3, m2 + vfill, 43, .4, 58, bar=3) + comp(sub(ch, pos['out'] + 12, L - 6), C3[-1:], m2, 44, .34, 57, bar=3)
    last = [N(L - 6, 12, p, .36 + i * .012) for i, p in enumerate((50, 58, 64, 69, 74))]
    pedal_bass = parse('G2:2 D3:1 | G2:1.5 C3:.5 D3:1 | ' * 4, 0, 3, .58)
    bs = pedal_bass + walk(sub(ch, pos['V'], pos['S']), 51, bar=3., ghosts=.06, v=.58) + walk(sub(ch, pos['S'], pos['out']), 52, bar=3., ghosts=.14) + parse('G2:2 D3:1 | G2:1.5 C3:.5 D3:1 | G2:2 D3:1 | C3:2 G2:1 | Eb2:2 Bb2:1 | D2:2 A2:1 | G1:6 |'.replace('Eb2', 'Eb3').replace('D2:2', 'D3:2').replace('G1:6', 'G2:6'), pos['out'], 3, .56)
    sw = .63
    total = float(tempo(L)) + 5
    n = int(total * SR)
    info = dict(tempo=tempo, ch=ch, bar=3, mel=dict(verse=m1 + mo, chorus=mc, solo=sol, out=m2), all=allm + cp + fig + fig_out + last, bass=bs, refs=dict(verse=('abc:We Three', (0, 40)), chorus=('abc:We Three', (40, 99))))
    if SCORE_ONLY:
        return info
    parts = dict(
        reed=P.line(phrase(mel, arches(pos['V'], pos['S'], 12) + arches(pos['V2'], L, 12), .12), tempo, n, Feel(21, .009, .009, .03, .016, swing=sw), 'trumpet_mute', legato=.09, porta=.14, vib=(5.2, 14, .3), swell=3, seed=2, bright=-2),
        vibes=P.keys(phrase(sol, arches(pos['S'], pos['V2'], 12), .13) + vfill, tempo, n, Feel(22, .008, .007, .04, .010, .004, swing=sw), 'vibes'),
        comp=P.keys(fig + cp + fig_out, tempo, n, Feel(23, .008, .006, .03, .006, .006, swing=sw)) + P.keys(last, tempo, n, Feel(29, .004, 0, .02, 0, .035)),
        bass=P.bass(bs, tempo, n, Feel(24, .005, .005, .035, -.004, swing=sw), seed=4),
        swirl=kit.swirl(n, tempo, 6, L - 5, 3),
        kit=P.drums(brushes(12, pos['C'], 3, 21) + brushes(pos['C'], pos['V2'], 3, 22, ride=True) + brushes(pos['V2'], L - 6, 3, 23, ride=True, light=-.03)
                    + [(pos['C'], 'crash', .26), (pos['S'] - .5, 'snare', .5), (pos['V2'], 'crash', .24), (L - 6, 'crash', .2)], n, tempo, Feel(25, .004, .004, .03, 0, swing=sw)),
    )
    band('jazz_three_kings', tempo, total, parts, dict(comp=-24, vibes=-22, reed=-22), reed_eq=MUTE, arc=[(0, -4), (pos['V'], -2), (pos['O'], -.5), (pos['C'], .5), (pos['S'], 0), (pos['V2'], .3), (pos['out'], -1.5), (L, -4)])
    return info


# ------------------------------------------------------------------ O Christmas Tree
def tannenbaum():
    """Last-set ballad in F, 3/4. Piano alone with bass, then muted trumpet for the second chorus."""
    A1 = 'F69 Dm9 | Am7 D7b9 | Gm9 C13b9 | F69 C7#5 |'
    A2 = 'F69 Dm9 | Cm9 F13b9 | Bb69 C13 | F69 F7#5 |'
    B = 'F69 D7b9 | Gm9 | C9sus C7b9 | Fmaj9 C7#5 |'
    A3 = 'F69 Dm9 | Am7 D7b9 | Gm9 C13b9 | F69 C7#5 |'
    form = [('intro', 'Fmaj9 | Dm9 | Gm9 | C9sus C7b9 |'), ('c1', A1 + A2 + B + A3), ('c2', A1 + A2 + B + 'F69 Dm9 | Am7 D7b9 | Gm9 C13b9 | Am7 D7b9 |'), ('out', 'Gm9 C13b9 | F69 | Dbmaj9 | F69 | F69 |')]
    ch, pos, L = layout(form, 3)
    ph = [(a, a + 12, .055) for a in np.arange(0, L - 12, 12)]
    tempo = Tempo([(0, 66), (12, 70), (pos['c2'], 72), (L, 68)], L, phrases=ph, rits=[(9, 12, .14), (L - 15, L - 5, .36)])
    tune = '''C4:1! | F4:.75 F4:.25! F4:1 G4:1 | A4:.75 A4:.25! A4:1.5 A4:.5! | G4:.5 A4:.5 Bb4:1 E4:1 | G4:1 F4:1 C4:1! |
              F4:.75 F4:.25! F4:1 G4:1 | A4:.75 A4:.25! A4:1.5 A4:.5! | G4:.5 A4:.5 Bb4:1 E4:1 | G4:1 F4:1.5 C5:.5! |
              C5:.5 A4:.5 D5:1.5 C5:.5! | C5:.5 Bb4:.5 Bb4:1.5 Bb4:.5! | Bb4:.5 G4:.5 C5:1.5 Bb4:.5! | Bb4:.5 A4:.5 A4:1 C4:1! |
              F4:.75 F4:.25! F4:1 G4:1 | A4:.75 A4:.25! A4:1.5 A4:.5! | G4:.5 A4:.5 Bb4:1 E4:1 | G4:1 F4:2 |'''
    m1 = parse(tune, pos['c1'] - 1, 3, .5, tr=12, pickup=1)
    t2 = '''C4:1! | F4:1 F4:.5! F4:.5 G4:1 | A4:1.5 A4:1 A4:.5! | G4:.5 A4:.5 Bb4:1.5 E4:.5! | G4:1 F4:1 C4:1! |
            F4:.75 F4:.25! F4:.5 A4:.5 G4:1 | A4:.75 C5:.25! A4:1.5 A4:.5! | G4:.5 A4:.5 Bb4:1 E4:1 | G4:1 F4:1.5 C5:.5! |
            C5:.5 A4:.5 D5:1.5 C5:.5! | C5:.5 Bb4:.5 Bb4:1.5 Bb4:.5! | Bb4:.5 G4:.5 C5:1.5 Bb4:.5! | Bb4:.5 A4:.5 A4:1 C4:1! |
            F4:.75 F4:.25! F4:1 G4:1 | A4:.75 A4:.25! A4:1.5 A4:.5! | G4:.5 A4:.5 Bb4:1 E4:1 | A4:2 A4:1! | G4:.5 A4:.5 Bb4:1 E4:1 | F4:3 | r:3 | r:6 |'''
    m2 = parse(t2, pos['c2'] - 1, 3, .5, pickup=1)
    intro = parse('r:.5 [C5,E5]:1 [A4,C5]:.5 G4:1 | r:.5 [A4,C5]:1 [F4,A4]:.5 E4:1 | r:.5 [Bb4,D5]:1 [A4,C5]:.5 [G4,Bb4]:1 | [F4,D5]:1.5 E5:.5 Db5:.5 |'.replace('Db5:.5 |', 'Db5:1 |'), 0, 3, .44)
    fills = [
        parse('r:1.75 A5:.25! C6:.5 D6:.5 |', pos['c1'] + 9, 3, .3, strict=False)[:0],
        parse('r:1 r:.5 E5:.25 G5 Bb5 D6 C6 Ab5 |', pos['c2'] + 9, 3, .36, strict=False),
        parse('r:1.5 C5:.25 Eb5 G5 Bb5 D6 C6 |', pos['c2'] + 15, 3, .35),
        parse('r:1 r:.5 A5:.25 G5 E5 D5 A4 C5 |', pos['c2'] + 21, 3, .36, strict=False),
        parse('r:1.5 D5:.25 F5 A5 D6 C6 A5 |', pos['c2'] + 27, 3, .36),
        parse('r:1 F5:1/3! A5 C6 D6:1 |', pos['c2'] + 45, 3, .36),
        parse('r:.5 A4 C5 D5 F5 G5 | r:.5 Ab4 C5 Eb5 F5 Ab5 | r:.5 A5:.5 D6 G6 r:1 |'.replace('r:.5 A4 C5', 'r:.5 A4:.5 C5'), pos['out'] + 3, 3, .36),
    ]
    fl = sum(fills, [])
    spread = [[(0, 2.9, 0)], [(0, 1.9, 0), (2, .95, -.03)], [(0, 1.45, 0), (1.5, 1.4, -.03)]]
    cp = comp(sub(ch, 0, pos['c1']), spread[:1], intro, 61, .33, 54, bar=3, art=.95) + comp(sub(ch, pos['c1'], pos['c2']), spread[1:], m1, 62, .34, 57, bar=3, art=.95) \
        + comp(sub(ch, pos['c2'], L - 6), spread, m2 + fl, 63, .36, 59, bar=3, art=.95)
    inner = shift([m for m in m1 if m.d >= 1 and m.v > .45], 0, -9)      # a soft sixth under held melody notes
    inner = [q for q in inner if int(q.p) % 12 in tones(next(c[2] for c in reversed(ch) if c[0] <= q.b + 1e-6))]
    for q in inner:
        q.v -= .14
    last = [N(L - 6, 11, p, .3 + i * .014) for i, p in enumerate((41, 48, 57, 62, 67, 72, 76))]
    bs = []
    for b, d, sym in ch:
        if b < 3:
            continue
        w = walk([(b, d, sym)], int(b), two=True, start=33)
        w[0].d = d * .97
        bs += [w[0].copy(v=.52)] if b < L - 6 else []
    r = np.random.default_rng(5)
    for a, z in zip(bs[:-1], bs[1:]):                                       # little walk-ups into the next root
        if a.d > 1.5 and r.random() < .35 and pos['c1'] < a.b < pos['out']:
            a.d -= .5
            bs.append(N(z.b - .5, .5, z.p + (-1 if r.random() < .6 else 2), .4))
    bs = sorted(bs, key=lambda q: q.b) + [N(L - 6, 6, 29 + 12 - 12 + 12, .46)]
    ped = sorted({round(c[0], 3) for c in ch})
    sw = .6
    total = float(tempo(L)) + 6
    n = int(total * SR)
    info = dict(tempo=tempo, ch=ch, bar=3, mel=dict(c1=m1, c2=m2, fills=fl), all=m1 + m2 + intro + fl + cp + inner + last, bass=bs, refs=dict(c1=('abc:O Tannenbaum', None), c2=('abc:O Tannenbaum', None)))
    if SCORE_ONLY:
        return info
    pn = phrase(m1, arches(pos['c1'] - 1, pos['c2'] - 1, 12), .12)
    parts = dict(
        piano=P.keys(intro + pn + inner + fl, tempo, n, Feel(41, .012, .010, .035, 0, .014, .012, swing=sw), pedal=ped),
        comp=P.keys(cp, tempo, n, Feel(42, .010, .008, .03, .012, .018, swing=sw), pedal=ped) + P.keys(last, tempo, n, Feel(49, .004, 0, .02, 0, .06)),
        reed=P.line(phrase(m2, arches(pos['c2'] - 1, L, 12), .12), tempo, n, Feel(43, .014, .014, .03, .03, swing=sw), 'trumpet_mute', legato=.09, porta=.16, vib=(5.0, 17, .35), swell=3.5, seed=3, bright=-3),
        bass=P.bass(bs, tempo, n, Feel(44, .007, .006, .03, .004, swing=sw), seed=5, slides=.25),
        swirl=kit.swirl(n, tempo, pos['c1'], L - 5, 4, bar=3),
        kit=P.drums([(b + 1, 'hatfoot', .34) for b in np.arange(pos['c1'], L - 6, 3)] + [(b, 'kick', .12) for b in np.arange(pos['c2'], L - 6, 3)] + [(pos['c2'], 'crash', .12), (L - 6, 'crash', .12)], n, tempo, Feel(45, .006, .005, .03, 0, swing=sw)),
    )
    band('jazz_christmas_tree', tempo, total, parts, dict(piano=-20, comp=-24.5, bass=-24, swirl=-35, kit=-37, reed=-22), wet=.2, reed_eq=MUTE, arc=[(0, -2), (pos['c1'], -1), (pos['c2'], .5), (pos['c2'] + 30, 1), (pos['out'], -1), (L, -3)])
    return info


PIECES = dict(jingle=jingle, godrest=godrest, kings=kings, tannenbaum=tannenbaum)
if __name__ == '__main__':
    for k in (sys.argv[1:] or PIECES):
        PIECES[k]()
