"""The air of the city: eight stereo beds, built from CC0 field recordings, synthesised weather and a crowd of small British voices.
Each file is FOLD seconds longer than its loop: the browser folds that tail over the start."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from numba import njit
from lib import dsp
from lib.found import CIV, RPG, HOUSE, BLANKET, mono, rate, onset, lay, ring_noise
from lib.paths import SR, OUT

FOLD = 3.
q = lambda n: CIV / f'{n}.opus'


def curve(n, r_hz, seed, depth):
    """Slow loudness drift around 1."""
    return np.exp(depth * dsp.smooth_random(n, r_hz, seed))


def stereo(files, sec, seed, xf=1.5, rates=(.93, 1.07)):
    """Two different walks through the same recordings: wide, and never the same twice."""
    a, b = lay(files, sec, seed, xf, rates), lay(files, sec, seed + 100, xf, rates)
    return np.stack([a + .35 * b, b + .35 * a])


def lev(x, db_):
    return dsp.norm(x, db_)


def moving(x, sec_from, p0, p1, n, far=6., near=2.2):
    """A source that passes from one side to the other, with distance and a little Doppler left to the recording."""
    k = x.shape[-1]
    u = np.linspace(-1, 1, k)
    pos = p0 + (p1 - p0) * (1 / (1 + np.exp(-4 * u)))
    th = (np.clip(pos, -1, 1) + 1) * np.pi / 4
    y = np.zeros((2, n))
    i = int(sec_from * SR)
    m = min(k, n - i)
    y[0, i:i + m], y[1, i:i + m] = (x * np.cos(th))[:m], (x * np.sin(th))[:m]
    return y


def talk(n, seed, density, dist, width=.9, out=True):
    """People in small groups: remarks answer each other from one spot, near ones clear, far ones only a murmur."""
    from walla import lines
    L = lines()
    r = np.random.default_rng(seed)
    y, far = np.zeros((2, n)), np.zeros((2, n))
    groups = int(density * n / SR / 6)
    order = r.permutation(len(L))
    k = 0
    for _ in range(groups):
        t, p, d = r.uniform(-3, n / SR), r.uniform(-width, width), r.uniform(*dist)
        for _ in range(int(r.integers(2, 5))):
            x = L[order[k % len(L)]]
            k += 1
            x = rate(x, r.uniform(.96, 1.05))
            x = dsp.eq(x, ('hp', 160), ('lp', 9000 / (1 + d * .55)), ('hs', 2500, .7, -2.2 * d))
            g = 1 / (1 + d) ** 1.25 * r.lognormal(0, .25)
            i = int(t * SR)
            a, b = max(0, i), min(n, i + len(x))
            if b > a:
                th = (np.clip(p + r.normal(0, .04), -1, 1) + 1) * np.pi / 4
                s = np.outer((np.cos(th), np.sin(th)), x[a - i:b - i]) * g
                y[:, a:b] += s / (1 + .4 * d)
                far[:, a:b] += s
            t += len(x) / SR + r.uniform(-.25, .7)
    return y + dsp.reverb(far, 'street' if out else 'parlour', .55 if out else .25)[:, :n]


def walkers(n, seed, per_sec, dist=(1., 5.)):
    """Footsteps of passers-by: each has a pace, a shoe and a direction."""
    r = np.random.default_rng(seed)
    from lib import dsp as d_
    st = [np.atleast_2d(d_.load(OUT / f'step_stone_{i}.wav'))[0] for i in range(1, 9)]
    y = np.zeros((2, n))
    for _ in range(int(per_sec * n / SR)):
        t, pace, sh, d = r.uniform(-4, n / SR), r.uniform(.46, .62), r.uniform(.85, 1.2), r.uniform(*dist)
        p0, p1 = r.uniform(-1, 1), r.uniform(-1, 1)
        for s in range(int(r.integers(7, 16))):
            x = rate(st[int(r.integers(8))], sh * r.uniform(.96, 1.04))
            i = int((t + s * pace * (1 + r.normal(0, .03))) * SR)
            if i < 0 or i + len(x) >= n:
                continue
            th = (p0 + (p1 - p0) * s / 12 + 1) * np.pi / 4
            y[:, i:i + len(x)] += np.outer((np.cos(np.clip(th, 0, 1.57)), np.sin(np.clip(th, 0, 1.57))), dsp.eq(x, ('lp', 7000 / d ** .5))) * np.sin(np.pi * (s + 1) / 17) / d
    return y


def scatter(n, seed, sounds, times, gain=(.4, 1), pan=.9, tone=()):
    """Single events (cups, coins, a till) dropped about the scene."""
    r = np.random.default_rng(seed)
    y = np.zeros((2, n))
    for _ in range(times):
        x = sounds[int(r.integers(len(sounds)))]
        x = rate(x / np.abs(x).max(), r.uniform(.9, 1.12)) * r.uniform(*gain)
        if tone:
            x = dsp.eq(x, *tone)
        i = int(r.integers(0, n - len(x) - 1))
        th = (r.uniform(-pan, pan) + 1) * np.pi / 4
        y[:, i:i + len(x)] += np.outer((np.cos(th), np.sin(th)), x)
    return y


def put(name, layers, target=-24., room=None, eq=()):
    y = sum(layers)
    if room:
        y = dsp.reverb(y, *room)[:, :y.shape[1]]                      # no tail: the fold needs full level to the last sample
    y = dsp.eq(y, ('hp', 32), *eq)
    y = dsp.compress(dsp.norm(y, -22), thr=-20, ratio=1.8, att=.03, rel=.4)
    y = dsp.limit(dsp.norm(y, target), -4)
    dsp.save(OUT / f'{name}.wav', y)
    print(f'{name:16s} {y.shape[1] / SR:5.1f}s {dsp.lufs(y):6.1f} LUFS tp {dsp.true_peak(y):5.1f}', flush=True)


def rumble(n, seed, f=90):
    a = ring_noise(n, lambda x: 1 / (1 + (x / f) ** 2.4) * (x > 28), seed)
    b = ring_noise(n, lambda x: 1 / (1 + (x / f) ** 2.4) * (x > 28), seed + 1)
    return np.stack([a + .5 * b, b + .5 * a])


def city():
    """From a side street at night: the hum of the whole town, one far siren-free road, a bell a long way off."""
    sec = 41 + FOLD
    n = int(sec * SR)
    t = stereo([mono(q('traffic'))], sec, 1, 3)
    far = dsp.eq(t, ('lp', 2600), ('hs', 500, .7, -5)) * curve(n, .12, 2, .3)
    hall = dsp.eq(stereo([mono(q('zone-com')), mono(q('station-hall'))], sec, 3, 3), ('lp', 1500), ('hp', 120))
    cars = np.zeros((2, n))
    for s, f, a, b in ((5, 'pass-car', -.8, .7), (17, 'pass-car-3', .9, -.5), (29.5, 'bus-pass', -.6, .8), (36, 'pass-car-2', .7, -.9)):
        cars += moving(dsp.eq(mono(q(f)), ('lp', 1400)), s, a, b, n)
    bell = np.atleast_2d(dsp.load(OUT / 'clock_hour.wav'))[0]
    b = dsp.eq(moving(bell, 11, -.5, -.4, n), ('lp', 1100)) + dsp.eq(moving(bell, 14.2, -.5, -.4, n), ('lp', 1100))
    put('amb_city', [lev(rumble(n, 5), -33), lev(far, -25), lev(hall, -34), lev(cars, -36), lev(b, -42)], -25, ('street', .12))


def street():
    """Kerbside on a wet evening: engines, tyres hissing past, a bus pulling away."""
    sec = 45 + FOLD
    n = int(sec * SR)
    r = np.random.default_rng(6)
    t = stereo([mono(q('traffic'))], sec, 11, 2.5) * curve(n, .15, 12, .25)
    wet = np.atleast_2d(dsp.load(OUT / 'tyres_wet.wav'))[0]
    p = np.zeros((2, n))
    for i, s in enumerate(np.cumsum(r.uniform(2.6, 4.6, 12))):
        if s > sec - 7:
            break
        side = 1 if r.random() < .5 else -1
        k = int(r.uniform(3.2, 5.2) * SR)
        u = np.linspace(-1, 1, k)
        hump = 1 / (1 + (u * r.uniform(3.5, 6)) ** 2) - .04
        sh = rate(np.tile(wet, 2), r.uniform(.85, 1.15))[:k]
        car = np.resize(mono(q(('pass-car', 'pass-car-2', 'pass-car-3')[i % 3])), k)
        car = car / car.std() * wet.std()
        p += moving((sh * .9 + dsp.eq(car, ('lp', 2500)) * .8) * hump * np.hanning(k) ** .35, s, -side * .95, side * .95, n) * r.uniform(.6, 1.1)
    bus = np.zeros((2, n))
    for s, f, a, b in ((9, 'bus-pass', -.9, .8), (30, 'bus-pass-2', .9, -.7)):
        x = dsp.eq(mono(q(f)), ('hs', 5000, .7, -5))
        bus += moving(x * np.hanning(len(x)) ** .5, s, a, b, n)
    hiss = np.atleast_2d(dsp.load(OUT / 'air_hiss_1.wav'))[0]
    bus += moving(hiss, 15.5, .6, .6, n) * .2
    put('amb_street_busy', [lev(t, -25), lev(p, -26), lev(bus, -28), lev(rumble(n, 15, 110), -34), lev(walkers(n, 16, .25, (2, 6)), -40)], -24, ('street', .16))


def crowd():
    sec = 48 + FOLD
    n = int(sec * SR)
    base = stereo([mono(q('pub')), mono(q('crowd')), mono(q('zone-com'))], sec, 21, 2.5)
    base = dsp.eq(base, ('hp', 150), ('hs', 3000, .7, -1)) * curve(n, .15, 22, .15)
    near, mid = talk(n, 23, 4.5, (1.2, 4)), talk(n, 24, 14, (4, 10))
    kids = np.zeros((2, n))
    for s, p in ((8, -.6), (33, .7)):
        x = rate(mono(q('kids-yard')), .97)
        kids += moving(dsp.eq(x * np.hanning(len(x)) ** .5, ('lp', 3000)), s, p, p * .6, n)
    put('amb_crowd', [lev(base, -26), lev(near, -27), lev(mid, -27), lev(dsp.reverb(kids, 'street', .6)[:, :n], -40), lev(walkers(n, 25, 1.3), -33)], -24, ('street', .10), (('hs', 1700, .6, 5), ('hs', 5000, .7, 2)))


def market():
    """Between the stalls: a close, cheerful crowd, mugs and coins, something frying, a far fairground organ."""
    sec = 48 + FOLD
    n = int(sec * SR)
    base = dsp.eq(stereo([mono(q('pub')), mono(q('zone-com')), mono(q('zone-com-2'))], sec, 31, 2.5), ('hp', 140), ('hs', 3500, .7, -3))
    near, mid = talk(n, 33, 6, (1., 3.5)), talk(n, 34, 10, (4, 9))
    K = HOUSE / 'Kitchen'
    cups = [onset(mono(K / f'Kitchen_{i}.wav'), .01) for i in ('10', '12', '05')] + [mono(OUT / f'cup_clink_{i}.wav') for i in (1, 2, 3)]
    coins = [onset(mono(f), .01) for f in (RPG / 'handleCoins.ogg', RPG / 'handleCoins2.ogg')] + [onset(mono(HOUSE / f'Money/Money_{i:02d}.wav'), .01) for i in (3, 7, 12)]
    fire = np.atleast_2d(dsp.load(BLANKET / 'fireplace.ogg'))
    fry = dsp.eq(np.tile(fire, (1, 3))[:, :n], ('hp', 1200), ('hs', 7000, .7, -4)) * curve(n, .3, 36, .35)
    organ = np.atleast_2d(dsp.load(OUT / 'carousel_organ.wav'))[0][int(3 * SR):][:n]
    organ = np.pad(organ, (0, max(0, n - len(organ))))
    organ = dsp.eq(np.stack([organ * .5, organ]), ('lp', 1300), ('hp', 250))
    put('amb_market', [lev(base, -26), lev(near, -26), lev(mid, -28), lev(scatter(n, 37, cups, 26, tone=(('hs', 5000, .7, -4),)), -38), lev(scatter(n, 38, coins, 9, tone=(('hs', 6000, .7, -6),)), -42),
                       lev(fry, -37), lev(dsp.reverb(organ, 'street', .8)[:, :n], -43), lev(walkers(n, 39, 1.), -35)], -24, ('street', .10), (('hs', 1700, .6, 4),))


def cafe():
    """Inside, coats on chairs: talk, cups on saucers, the hiss of the steam arm."""
    sec = 42 + FOLD
    n = int(sec * SR)
    base = dsp.eq(stereo([mono(q('pub')), mono(q('crowd')), mono(q('zone-com-2'))], sec, 41, 2.5), ('hp', 110), ('hs', 3500, .7, -3))
    near = talk(n, 43, 6, (1., 4), .9, False)
    K = HOUSE / 'Kitchen'
    cups = [mono(OUT / f'cup_clink_{i}.wav') for i in (1, 2, 3)] + [onset(mono(K / f'Kitchen_{i}.wav'), .01) for i in ('03', '04', '06', '11', '14')]
    r = np.random.default_rng(45)
    steam = np.zeros((2, n))
    for s, d in ((11, 2.6), (15, 1.1), (31, 3.2)):
        k = int(d * SR)
        x = dsp.eq(r.standard_normal(k), ('bp', 4200, .5), ('pk', 2300, 3, 5)) * np.interp(np.linspace(0, 1, k), (0, .06, .7, .93, 1), (0, 1, .7, .8, 0)) * (1 + .25 * dsp.smooth_random(k, 16, int(s)))
        steam += moving(x, s, .55, .5, n)
    knock = scatter(n, 46, [onset(mono(K / 'Kitchen_18.wav'), .01), onset(mono(K / 'Kitchen_22.wav'), .01)], 3, pan=.6)
    put('amb_cafe', [lev(base, -25), lev(near, -26), lev(scatter(n, 47, cups, 34, tone=(('hs', 6000, .7, -3),)), -33), lev(steam, -41), lev(knock, -43)], -25, ('parlour', .14), (('hs', 1700, .6, 4),))


def river():
    """On the embankment: water working at the stone, moored boats creaking, the town behind you."""
    sec = 45 + FOLD
    n = int(sec * SR)
    lap = stereo([mono(q('water'))], sec, 51, 2, (.72, .95))
    boat = np.atleast_2d(dsp.load(BLANKET / 'boat.ogg'))
    boat = dsp.eq(np.tile(boat, (1, 2))[:, :n], ('hs', 3000, .7, -8)) if boat.shape[1] < n else dsp.eq(boat[:, :n], ('hs', 3000, .7, -8))
    town = dsp.eq(stereo([mono(q('traffic'))], sec, 53, 3), ('lp', 700))
    swell = np.stack([ring_noise(n, lambda f: 1 / f ** .8 * (f > 90) / (1 + (f / 1800) ** 2), 54 + i) for i in (0, 1)]) * curve(n, .22, 56, .45)
    horn = np.atleast_2d(dsp.load(OUT / 'boat_horn.wav'))[0]
    h = moving(dsp.eq(horn, ('lp', 900)), 22, .5, .5, n)
    put('amb_river', [lev(dsp.eq(lap, ('hs', 5000, .7, -4)), -26), lev(swell, -29), lev(boat, -35), lev(town, -32), lev(h, -46)], -25)


def wind():
    sec = 36 + FOLD
    n = int(sec * SR)
    w = np.atleast_2d(dsp.load(BLANKET / 'wind.ogg'))
    a = np.stack([lay([w[0], w[1]], sec, 61 + i, 3, (.9, 1.08)) for i in (0, 1)])
    # gusts round the corner of a building: noise through a slowly moving throat
    r = np.random.default_rng(62)
    f = 420 * np.exp(.35 * dsp.smooth_random(n, .25, 63))
    out = np.zeros((2, n))
    for c in range(2):
        out[c] = sweep(r.standard_normal(n), f * (1.04 if c else 1), .9)
    gust = out * np.clip(.35 + .5 * dsp.smooth_random(n, .2, 64), 0, 2) ** 2
    put('amb_wind', [lev(a, -27), lev(dsp.eq(gust, ('hs', 2500, .7, -6)), -32)], -26)


@njit(cache=True)
def sweep(x, f, bw):
    """State-variable band-pass whose centre moves."""
    lo, bp = 0., 0.
    y = np.empty_like(x)
    for i in range(x.size):
        g = 2 * np.sin(np.pi * f[i] / 44100)
        hi = x[i] - lo - bw * bp
        bp += g * hi
        lo += g * bp
        y[i] = bp
    return y


def hush():
    """Falling snow: the town under a blanket, and the faintest ticking of flakes on a sleeve."""
    sec = 36 + FOLD
    n = int(sec * SR)
    r = np.random.default_rng(71)
    air = np.stack([ring_noise(n, lambda f: 1 / f ** .55 * (f > 60) / (1 + (f / 5200) ** 3), 72 + i) for i in (0, 1)]) * curve(n, .15, 74, .2)
    fl = np.zeros((2, n))
    for _ in range(int(sec * 34)):
        k = int(r.uniform(.0006, .0025) * SR)
        x = r.standard_normal(6 * k) * np.exp(-np.arange(6 * k) / k) * r.lognormal(-1.5, .8)
        i, th = int(r.integers(0, n - len(x))), r.uniform(0, np.pi / 2)
        fl[:, i:i + len(x)] += np.outer((np.cos(th), np.sin(th)), x)
    fl = dsp.eq(fl, ('hp', 2200), ('lp', 9000))
    town = dsp.eq(stereo([mono(q('traffic'))], sec, 75, 3), ('lp', 420))
    put('amb_snow_hush', [lev(air, -30), lev(fl, -41), lev(town, -34)], -30)


ALL = dict(city=city, street=street, crowd=crowd, market=market, cafe=cafe, river=river, wind=wind, hush=hush)
if __name__ == '__main__':
    for k in (sys.argv[1:] or ALL):
        ALL[k]()
