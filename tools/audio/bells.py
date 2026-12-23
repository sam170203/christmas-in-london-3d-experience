"""Bells from their partials: hum, prime, tierce, quint, nominal and the upper partials, each a slowly beating pair."""
import numpy as np
from lib import dsp
from lib.paths import SR

# ratio to the nominal/2 (strike note), level, decay in seconds for a one-second strike note scale
PART = ((.5, .42, 9.5), (1.0, .62, 5.2), (1.183, .75, 4.4), (1.506, .30, 2.6), (2.0, 1.0, 2.9), (2.514, .34, 1.5), (2.662, .30, 1.4), (3.011, .42, 1.2), (4.166, .30, .75), (5.433, .20, .5), (6.796, .13, .33), (8.215, .08, .22), (9.66, .05, .16))


def bell(f, sec, seed=0, hard=.6, size=1.):
    """f: strike note in Hz. size stretches the decay (big bells ring longer)."""
    r = np.random.default_rng(seed)
    n = int(sec * SR)
    t = np.arange(n) / SR
    y = np.zeros((2, n))
    for i, (q, a, d) in enumerate(PART):
        fr = f * q * (1 + r.normal(0, .004))
        if fr > 15000:
            continue
        a = a * (hard + .4) ** (i * .35)
        w = r.uniform(.25, 1.1) * (1 + q * .2)
        for c in range(2):
            y[c] += a * np.exp(-t / (d * size)) * (np.sin(2 * np.pi * fr * t + r.uniform(0, 6.3)) * .62 + np.sin(2 * np.pi * (fr + w) * t + r.uniform(0, 6.3)) * .38)
    m = int(.05 * SR)
    y[:, :m] += dsp.eq(r.standard_normal((2, m)), ('bp', min(f * 6, 5000), .5)) * np.exp(-np.arange(m) / (.007 * SR)) * .8 * hard
    k = int(.0025 * SR)
    y[:, :k] *= np.linspace(0, 1, k) ** 2
    return y / 3


def tower(x, far=.6, seed=0):
    """Heard from the street below: softened, with the slap of the opposite wall and a long open tail."""
    x = dsp.eq(x, ('hp', 90), ('hs', 2600, .7, -5 - 7 * far))
    return dsp.reverb(dsp.reverb(x, 'street', .35), 'church', .12 + .22 * far)
