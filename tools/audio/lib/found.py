"""Paths of the recorded sounds (all CC0 or public domain, see README) and small helpers for one-shots and loops."""
import numpy as np
from . import dsp
from .paths import SRC, SR

CIV = SRC / 'civ/r/packages/client/src/audio/files'
CC = SRC / 'kenney/cc/demos/audio_source_library/extracted'
RPG, IMPACT, RUB = CC / 'kenney_rpg-audio_cc0/Audio', CC / 'kenney_impact-sounds_cc0/Audio', CC / 'oga_sfx_100_v2_cc0'
HOUSE = CC / 'oga_more_household_sounds_cc0'
BLANKET = SRC / 'blanket/data/resources/sounds'


def mono(path, a=0., b=None):
    x = np.atleast_2d(dsp.load(path, mono=True))[0]
    return x[int(a * SR):None if b is None else int(b * SR)]


def rate(x, r):
    """Tape speed change."""
    n = int(len(x) / r)
    return np.interp(np.arange(n) * r, np.arange(len(x)), dsp.eq(x, ('lp', min(20000, 21000 / max(r, 1)))) if r > 1 else x)


def onset(x, pre=.004, thr=.12):
    e = np.convolve(np.abs(x), np.ones(66) / 66, 'same')
    i = int(np.argmax(e > e.max() * thr))
    return x[max(0, i - int(pre * SR)):]


def mix(*layers):
    """layers: (signal, gain in dB, start in seconds) with every signal peak-normalised first."""
    n = max(len(x) + int(t * SR) for x, _, t in layers)
    y = np.zeros(n)
    for x, g, t in layers:
        i = int(t * SR)
        y[i:i + len(x)] += x / (np.abs(x).max() + 1e-9) * dsp.db(g)
    return y


def ring_noise(n, shape, seed):
    """Noise that repeats exactly every n samples. shape(f) is the wanted amplitude at frequency f."""
    r = np.random.default_rng(seed)
    f = np.fft.rfftfreq(n, 1 / SR)
    y = np.fft.irfft(shape(np.maximum(f, 1)) * (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))), n)
    return y / y.std()


def ring_wave(n, rate_hz, seed):
    """Slow random curve (mean 0, sd 1) that repeats every n samples."""
    return ring_noise(n, lambda f: np.exp(-(f / rate_hz) ** 2), seed)


def ring_eq(x, *bands):
    y = dsp.eq(np.tile(x, 3), *bands)
    return y[len(x):2 * len(x)]


def seam(x, sec, power=True):
    """Fold the last `sec` seconds over the start (same rule as the browser uses)."""
    x = np.atleast_2d(x)
    n = int(sec * SR)
    m = x.shape[1] - n
    t = (np.arange(n) + .5) / n
    u, d = (np.sin(t * np.pi / 2), np.cos(t * np.pi / 2)) if power else (t, 1 - t)
    y = x[:, :m].copy()
    y[:, :n] = x[:, :n] * u + x[:, m:] * d
    return y


def lay(files, seconds, seed, xf=1.5, rates=(.94, 1.06)):
    """An endless bed from short recordings: random excerpts at slightly different speeds, cross-faded at constant power."""
    r = np.random.default_rng(seed)
    out = np.zeros(int((seconds + 30) * SR))
    k, t = int(xf * SR), 0
    while t < seconds * SR + k:
        x = files[int(r.integers(len(files)))]
        x = rate(x, r.uniform(*rates))
        x = np.roll(x, int(r.integers(len(x))))                      # the sources are themselves seamless loops
        m = min(len(x), int(r.uniform(7, 14) * SR))
        y = x[:m].copy()
        y[:k] *= np.sin(np.linspace(0, np.pi / 2, k))
        y[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))
        out[t:t + m] += y
        t += m - k
    return out[k:k + int(seconds * SR)]
