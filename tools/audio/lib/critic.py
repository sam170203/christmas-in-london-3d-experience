"""Objective listening: pictures, harmony checks, tune-vs-source checks, tuning of rendered stems."""
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import signal
from . import dsp
from .paths import SR, PNG, SRC
from .score import name
from .theory import tones, scale, at, clashes


def picture(x, title, path=None, fmax=16000, t0=0., t1=None):
    x = np.atleast_2d(x)
    a, b = int(t0 * SR), int((t1 or x.shape[1] / SR) * SR)
    x = x[:, a:b]
    m = x.mean(0)
    fig, ax = plt.subplots(3, 1, figsize=(13, 7.2), height_ratios=[1, 3.2, 1], constrained_layout=True)
    ts = np.arange(m.size) / SR + t0
    k = max(1, m.size // 6000)
    e = m[:m.size // k * k].reshape(-1, k)
    ax[0].fill_between(ts[::k][:len(e)], e.min(1), e.max(1), lw=0, color='#345')
    ax[0].set_ylim(-1, 1); ax[0].set_xlim(ts[0], ts[-1]); ax[0].set_title(title, fontsize=10)
    f, t, S = signal.stft(m, SR, nperseg=4096, noverlap=4096 - max(512, m.size // 1500))
    S = 20 * np.log10(np.abs(S) + 1e-7)
    ax[1].pcolormesh(t + t0, f[1:], S[1:], vmin=-105, vmax=-25, cmap='magma', shading='nearest', rasterized=True)
    ax[1].set_yscale('log'); ax[1].set_ylim(35, fmax)
    n = int(.4 * SR)
    h = int(.1 * SR)
    y = dsp._kweight(x) ** 2
    cs = np.cumsum(np.pad(y.sum(0), (1, 0)))
    if cs.size > n + h:
        l = -.691 + 10 * np.log10((cs[n::h] - cs[:-n:h][:len(cs[n::h])]) / n + 1e-9)
        ax[2].plot(np.arange(l.size) * .1 + .2 + t0, l, color='#a33', lw=1)
    ax[2].set_ylim(-50, -5); ax[2].set_xlim(ts[0], ts[-1]); ax[2].grid(alpha=.3)
    p = path or PNG / (title.split()[0] + '.png')
    fig.savefig(p, dpi=75)
    plt.close(fig)
    return p


def tune_check(mel, ref, label=''):
    """Is `ref` (pitch sequence, any octave/key) contained in order in `mel`? Compares interval contours via alignment."""
    a = [int(round(n.p)) for n in sorted(mel, key=lambda n: (n.b, -n.p))]
    b = list(ref)
    best = (-1, 0)
    for tr in range(-36, 37):
        c = [q + tr for q in b]
        # longest common subsequence, melody may add ornaments
        L = np.zeros((len(c) + 1, len(a) + 1), int)
        for i, x in enumerate(c):
            for j, y in enumerate(a):
                L[i + 1, j + 1] = L[i, j] + 1 if x == y else max(L[i, j + 1], L[i + 1, j])
        best = max(best, (int(L[-1, -1]), tr))
    print(f'  tune {label}: {best[0]}/{len(b)} notes of the source in order (transposed {best[1]:+d}), arrangement has {len(a)}')
    return best[0] / len(b)


def harmony_check(mel, ch, label='', verbose=True):
    """Melody notes that are neither chord nor scale tones, on or off the beat."""
    odd = []
    for n in mel:
        c = at(ch, n.b + 1e-3)
        c2 = at(ch, n.b + .5 + 1e-3)
        pc = int(round(n.p)) % 12
        if pc not in tones(c) | scale(c) and not (n.b % 1 > .4 and pc in tones(c2) | scale(c2)):
            odd.append((round(n.b, 2), name(n.p), c, n.d))
    print(f'  harmony {label}: {len(mel) - len(odd)}/{len(mel)} notes fit the chord scale', odd[:12] if verbose else '')
    return odd


def clash_report(notes, label='', **k):
    c = clashes(notes, **k)
    print(f'  semitone overlaps {label}: {len(c)}', c[:14])
    return c


def stem_pitch(x, notes, tempo, label='', tol=.35, skip=.06):
    """Measured pitch of a rendered monophonic stem against the score, in cents."""
    from .sampler import f0_yin
    m = x.mean(0)
    dev, bad = [], []
    for n in notes:
        a, b = float(tempo(n.b)) + skip, float(tempo(n.b + n.d)) - .02
        if b - a < .16:
            continue
        s = m[int(a * SR):int(min(b, a + .8) * SR)]
        if s.std() < 1e-6:
            bad.append((round(n.b, 2), name(n.p), 'silent')); continue
        f = 440 * 2 ** ((n.p - 69) / 12)
        h = f0_yin(s, f / 2.6, min(f * 2.6, 5000))
        d = 12 * np.log2(h / f) if h else 99
        dev.append(d)
        if abs(d) > tol:
            bad.append((round(n.b, 2), name(n.p), round(d, 2)))
    dev = np.array(dev) if dev else np.zeros(1)
    ok = np.abs(dev) < tol
    print(f'  pitch {label}: {ok.mean():.0%} of {dev.size} notes within {tol*100:.0f} cents, median {np.median(dev[ok])*100 if ok.any() else 0:+.0f}c, spread {dev[ok].std()*100 if ok.any() else 0:.0f}c', bad[:8])


def ref(fn, voice='sopMusic', tr=0):
    from .ly import parse
    return [(b, d, p + tr) for b, d, p in parse((SRC / 'ly' / f'{fn}.ly').read_text(), voice)]


def abc(title):
    """Pitch list of a tune from the second source, a plain ABC tune book."""
    import re
    src = (SRC / 'abc' / 'xmas.abc').read_text().replace('\r', '')
    blk = next(b for b in src.split('X:')[1:] if 'T:' + title in b)
    key = re.search(r'K:([A-G][#b]?)(m?)', blk)
    sharps = {'C': 0, 'G': 1, 'D': 2, 'A': 3, 'E': 4, 'B': 5, 'F': -1}[key[1]] - (3 if key[2] else 0)
    acc = {}
    for i, n in enumerate('FCGDAEB'):
        if i < sharps:
            acc[n] = 1
    for i, n in enumerate('BEADGCF'):
        if i < -sharps:
            acc[n] = -1
    body = re.sub(r'"[^"]*"|\[[^\]]*\]|H', '', blk[key.end():])
    body = re.sub(r'\n[A-Z]:.*', '', body)
    out = []
    for m in re.finditer(r"([_^=]?)([A-Ga-g])([',]*)", body):
        n = m[2].upper()
        p = 60 + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[n] + (12 if m[2].islower() else 0)
        p += {'^': 1, '_': -1, '=': 0}.get(m[1], acc.get(n, 0))
        out.append(p + 12 * (m[3].count("'") - m[3].count(',')))
    return out


def balance(x):
    """Octave-band levels relative to the 500 Hz band, dB."""
    f, P = signal.welch(np.atleast_2d(x).mean(0), SR, nperseg=16384)
    c = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 14000]
    e = [10 * np.log10(P[(f >= k / 1.414) & (f < k * 1.414)].sum() + 1e-15) for k in c]
    return ' '.join(f'{k}:{v - e[3]:+.0f}' for k, v in zip(c, e))
