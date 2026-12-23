"""Engines. A real diesel at tick-over is cut into single combustion strokes, which are then laid out again at any engine speed.
Every loop is exactly periodic and carries a short run-in and run-out, so the browser can loop between two exact times."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from lib import dsp
from lib.found import CIV, mono, rate, ring_noise, ring_wave, ring_eq, onset
from lib.paths import SR, OUT

PRE = .15
_G = {}


def strokes():
    """Windowed single strokes of the recorded four-cylinder diesel, grouped by cylinder."""
    if 's' in _G:
        return _G['s']
    x = mono(CIV / 'veh-boat.opus')
    e = np.convolve(np.abs(dsp.eq(x, ('hp', 500))), np.hanning(500) / 250, 'same')
    P = .0329 * SR
    m = [int(np.argmax(e[:int(P)]) + 2 * P)]
    while m[-1] + 3 * P < len(x):
        a, b = int(m[-1] + .82 * P), int(m[-1] + 1.18 * P)
        m.append(a + int(np.argmax(e[a:b])))
    w = np.hanning(2 * int(P * 1.02))
    h = len(w) // 2
    lead = int(.30 * P)                                                      # keep the crack early in the window
    g = [[], [], [], []]
    for i, c in enumerate(m):
        s = c - lead - h // 2
        y = x[s:s + 2 * h]
        if s >= 0 and len(y) == 2 * h:
            g[i % 4].append(y * w)
    _G['s'] = g
    return g


def petrol(seed, n=60):
    """Soft strokes of a small old petrol engine: exhaust thump, tinny tail pipe, tappet tick."""
    r = np.random.default_rng(seed)
    t = np.arange(int(.075 * SR)) / SR
    out = [[], [], [], []]
    for i in range(n):
        y = np.zeros(len(t))
        for f, a, d in ((92, 1, .020), (178, .55, .014), (311, .32, .010), (520, .16, .007), (890, .07, .005)):
            y += a * r.uniform(.75, 1.2) * np.exp(-t / d) * np.sin(2 * np.pi * f * r.uniform(.97, 1.03) * t + r.uniform(-.3, .3))
        y += dsp.eq(r.standard_normal(len(t)), ('bp', 1500, .5)) * np.exp(-t / .012) * .22
        k = int(r.uniform(.006, .012) * SR)
        y[k:] += (dsp.eq(r.standard_normal(len(t)), ('bp', 4200, 1.2)) * np.exp(-t / .0022))[:len(t) - k] * .10
        y *= 1 - np.exp(-t / .0009)
        out[i % 4].append(y * np.cos(np.clip((t - .05) / .025, 0, 1) * np.pi / 2))
    return out


def engine(grains, fire, seconds, cyl, seed, jitter=.02, uneven=.10, size=1.):
    """fire: strokes per second. The length is rounded to whole engine cycles."""
    r = np.random.default_rng(seed)
    cyc = max(1, round(seconds * fire / cyl))
    n = int(round(cyc * cyl / fire * SR))
    lv, br = 1 + uneven * r.standard_normal(cyl), r.uniform(.98, 1.02, cyl)
    y = np.zeros(n)
    slow = ring_wave(n, 1.5, seed + 9)
    for i in range(cyc * cyl):
        c = i % cyl
        pool = grains[c % len(grains)]
        g = rate(pool[int(r.integers(len(pool)))], size * br[c])
        at = int((i + jitter * r.standard_normal()) * n / (cyc * cyl))
        g = g * lv[c] * (1 + .08 * r.standard_normal()) * (1 + .05 * slow[at % n])
        idx = (at + np.arange(len(g))) % n
        np.add.at(y, idx, g)
    return y / y.std()


def orders(n, fire_cycles, amps, seed):
    """Tonal exhaust note: harmonics of the firing rate with a slow life of their own."""
    t = np.arange(n) / n * 2 * np.pi
    y = np.zeros(n)
    for i, (o, a) in enumerate(amps):
        k = max(1, round(fire_cycles * o))
        y += a * np.sin(k * t + i * 1.7 + .35 * ring_wave(n, .8, seed + i)) * (1 + .15 * ring_wave(n, 2, seed + 40 + i))
    return y / y.std()


def save(name, y, lufs=-20.):
    n = len(y)
    p = int(PRE * SR)
    y = ring_eq(y, ('hp', 32), ('hp', 32))
    y = np.concatenate([y[-p:], y, y[:p]])[None]
    g = lufs - dsp.lufs(np.tile(y, (1, max(1, int(np.ceil(3 * SR / n))))))
    y = y * dsp.db(g)
    pk = np.abs(y).max()
    if pk > .8:
        y = .8 * np.tanh(y / .8)
    dsp.save(OUT / f'{name}.wav', y)
    META[name] = dict(start=PRE, end=PRE + n / SR)
    print(f'{name:14s} {n / SR:5.2f}s peak {np.abs(y).max():.2f} {dsp.lufs(np.tile(y, (1, 2))):.1f} LUFS', flush=True)


META = {}


def main():
    d = strokes()
    print('strokes', [len(q) for q in d])
    pk = lambda n: (lambda f: 1 / np.sqrt(f))
    # --- double-decker: big slow six, 600 rpm and about 1350 rpm
    y = engine(d, 30, 5.2, 6, 1, .018, .16, .74)
    n = len(y)
    y = ring_eq(y, ('pk', 62, 1.2, 5), ('pk', 1300, .7, -3), ('hs', 3200, .7, -7)) + .30 * orders(n, 30 * n / SR, ((.5, .5), (1, 1), (2, .4)), 11) + .05 * ring_noise(n, lambda f: 1 / f ** .4 / (1 + (f / 3500) ** 2), 12)
    save('bus_idle', y)
    y = engine(d, 67.5, 5.2, 6, 2, .012, .10, .80)
    n = len(y)
    mod = 1 + .5 * np.sin(np.arange(n) / n * 2 * np.pi * round(67.5 * n / SR))
    whine = orders(n, 67.5 * n / SR, ((8.67, 1), (17.33, .35)), 15)
    y = ring_eq(y, ('pk', 110, 1, 4), ('pk', 420, .8, 2), ('hs', 2800, .7, -7)) + .55 * orders(n, 67.5 * n / SR, ((.5, .45), (1, 1), (1.5, .3), (2, .6), (3, .25)), 13) + .22 * mod * ring_noise(n, lambda f: 1 / f ** .5 / (1 + (f / 2500) ** 2) * (f > 90), 14) + .035 * whine
    save('bus_drive', y)
    # --- black cab: busy four-cylinder diesel with plenty of rattle, 800 and 2000 rpm
    y = engine(d, 26.7, 4.8, 4, 3, .02, .14, 1.12)
    n = len(y)
    y = ring_eq(y, ('hp', 45), ('pk', 95, 1.2, 3), ('pk', 1900, .8, 1), ('hs', 5000, .7, -5)) + .18 * orders(n, 26.7 * n / SR, ((1, 1), (2, .7), (3, .3)), 21)
    save('cab_idle', y)
    y = engine(d, 66.7, 4.8, 4, 4, .012, .09, 1.15)
    n = len(y)
    mod = 1 + .5 * np.sin(np.arange(n) / n * 2 * np.pi * round(66.7 * n / SR))
    y = ring_eq(y, ('hp', 50), ('pk', 180, .9, 3), ('hs', 3800, .7, -6)) + .5 * orders(n, 66.7 * n / SR, ((.5, .3), (1, 1), (2, .7), (3, .35), (4, .2)), 23) + .2 * mod * ring_noise(n, lambda f: 1 / f ** .4 / (1 + (f / 3000) ** 2) * (f > 120), 24)
    save('cab_drive', y)
    # --- small classic car: soft petrol four, 850 and 2700 rpm
    g = petrol(5)
    y = engine(g, 28.3, 4.6, 4, 5, .03, .16)
    n = len(y)
    y = ring_eq(y, ('hs', 5000, .7, -4)) + .05 * ring_noise(n, lambda f: 1 / f ** .3 / (1 + (f / 5000) ** 2) * (f > 300), 31)
    save('car_idle', y)
    y = engine(g, 90, 4.6, 4, 6, .012, .08)
    n = len(y)
    mod = 1 + .6 * np.sin(np.arange(n) / n * 2 * np.pi * round(90 * n / SR))
    y = ring_eq(y, ('pk', 360, .8, 3), ('hs', 4000, .7, -5)) + .45 * orders(n, 90 * n / SR, ((.5, .35), (1, 1), (1.5, .2), (2, .8), (3, .4), (4, .25), (5, .15)), 33) + .16 * mod * ring_noise(n, lambda f: 1 / f ** .3 / (1 + (f / 3500) ** 2) * (f > 200), 34) + .03 * orders(n, 90 * n / SR, ((11.3, 1),), 35)
    save('car_drive', y)
    # --- tyres on a wet road
    n = int(7 * SR)
    r = np.random.default_rng(7)
    hiss = ring_noise(n, lambda f: (f / 1000) ** .5 / (1 + (f / 4200) ** 2.2) / (1 + (500 / f) ** 2), 41) * (1 + .13 * ring_wave(n, 4, 42) + .12 * ring_wave(n, 25, 43))
    spray = np.zeros(n)
    for _ in range(2600):
        k = int(r.uniform(.0015, .006) * SR)
        i = int(r.integers(n))
        q = np.arange(3 * k)
        s = np.sin(2 * np.pi * r.uniform(1800, 7500) * q / SR + r.uniform(0, 6)) * np.exp(-q / k) * r.lognormal(-1.2, .8)
        np.add.at(spray, (i + q) % n, s)
    rum = ring_noise(n, lambda f: 1 / (1 + (f / 140) ** 2) * (f > 35), 44)
    save('tyres_wet', hiss * .8 + spray / spray.std() * .28 + rum * .35, -22)
    (OUT / 'vehicles.json').write_text(json.dumps(META))


if __name__ == '__main__':
    main()
