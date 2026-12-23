"""Stems, sends, bus processing, mastering."""
import numpy as np
from . import dsp
from .paths import SR, OUT
from .critic import balance


class Mix:
    def __init__(s, seconds):
        s.n = int(seconds * SR)
        s.dry = np.zeros((2, s.n))
        s.sends = {}
        s.stems = {}

    def stem(s):
        return np.zeros((2, s.n), np.float64)

    def add(s, name, x, lu=None, gain=0., pan=0., width=1., eq=(), rev=None, comp=None):
        """lu: loudness this stem should have in the mix (LUFS). rev: {'hall': .3}. comp: kwargs of dsp.compress."""
        x = np.asarray(x, np.float64)
        if eq:
            x = dsp.eq(x, *eq)
        if comp:
            x = dsp.compress(x, **comp)
        if x.shape[0] == 2 and width != 1:
            x = dsp.width(x, width)
        if pan:
            x = dsp.pan(x, pan)
        if lu is not None:
            x = x * dsp.db(np.clip(lu - dsp.lufs(x), -60, 60))
        x = x * dsp.db(gain)
        s.stems[name] = dsp.lufs(x) if np.abs(x).max() > 1e-6 else -99
        s.dry += x
        for k, a in (rev or {}).items():
            s.sends.setdefault(k, np.zeros((2, s.n)))
            s.sends[k] += x * a

    def master(s, target=-16., rev_eq=(('hp', 200), ('pk', 350, .8, -2)), glue=True, tone=(), tail=None, ceiling=-1.5, note='', arc=None):
        """arc: [(seconds, dB)...] slow level automation applied before the bus processing."""
        y = s.dry.copy()
        for k, b in s.sends.items():
            y += dsp.conv(dsp.eq(b, *rev_eq), dsp.ir(k))[:, :s.n]
        y = dsp.eq(y, ('hp', 28))
        if arc:
            y = y * dsp.db(np.interp(np.arange(y.shape[1]) / SR, [a[0] for a in arc], [a[1] for a in arc]))
        y = dsp.norm(y, -18)
        if glue:
            y = dsp.compress(y, thr=-17, ratio=1.7, att=.03, rel=.25, knee=10)
        if tone:
            y = dsp.eq(y, *tone)
        # end where the music has really faded away
        e = np.sqrt(np.convolve((y ** 2).mean(0), np.ones(4410) / 4410, 'same'))
        last = np.nonzero(e > e.max() * 10 ** (-58 / 20))[0]
        y = y[:, :min(int(last[-1]) + int(.3 * SR), y.shape[1])]
        y = dsp.norm(y, target)
        for _ in range(3):
            y = dsp.limit(y, ceiling - .2)
            y = y * dsp.db(np.clip(target - dsp.lufs(y), -3, 3))
        y = dsp.limit(y, ceiling - .2)
        y = dsp.fade(y, .004, tail or .8)
        s.report = f"{note:26s} {y.shape[1] / SR:6.1f}s  {dsp.lufs(y):6.1f} LUFS  tp {dsp.true_peak(y):5.1f}  stems " + ' '.join(f'{k}:{v:.0f}' for k, v in s.stems.items()) + '\n    bands ' + balance(y)
        return y


def write(name, y):
    dsp.save(OUT / f'{name}.wav', y)
