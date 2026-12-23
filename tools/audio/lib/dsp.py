"""Signal processing used by every renderer. Audio is float32/64 arrays shaped (channels, samples)."""
import numpy as np
import soundfile as sf
from numba import njit
from scipy import signal
from .paths import SR


def db(x):
    return 10 ** (np.asarray(x) / 20)


def to_db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-12))


# ---------------------------------------------------------------- io
def load(path, sr=SR, mono=False):
    x, r = sf.read(str(path), dtype='float32', always_2d=True)
    x = x.T
    if r != sr:
        g = np.gcd(int(r), int(sr))
        x = signal.resample_poly(x, sr // g, r // g, axis=1).astype(np.float32)
    if mono:
        x = x.mean(0, keepdims=True)
    return x


def save(path, x, sr=SR, subtype='PCM_24'):
    x = np.atleast_2d(x)
    sf.write(str(path), x.T, sr, subtype=subtype)


# ---------------------------------------------------------------- filters (RBJ cookbook)
def _bq(kind, f, q=.707, g=0., sr=SR):
    w = 2 * np.pi * min(f, sr * .49) / sr
    a, c, s = 10 ** (g / 40), np.cos(w), np.sin(w)
    al = s / (2 * q)
    if kind == 'lp':
        b, d = [(1 - c) / 2, 1 - c, (1 - c) / 2], [1 + al, -2 * c, 1 - al]
    elif kind == 'hp':
        b, d = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al]
    elif kind == 'bp':
        b, d = [al, 0, -al], [1 + al, -2 * c, 1 - al]
    elif kind == 'pk':
        b, d = [1 + al * a, -2 * c, 1 - al * a], [1 + al / a, -2 * c, 1 - al / a]
    elif kind == 'ls':
        r = 2 * np.sqrt(a) * al
        b = [a * ((a + 1) - (a - 1) * c + r), 2 * a * ((a - 1) - (a + 1) * c), a * ((a + 1) - (a - 1) * c - r)]
        d = [(a + 1) + (a - 1) * c + r, -2 * ((a - 1) + (a + 1) * c), (a + 1) + (a - 1) * c - r]
    elif kind == 'hs':
        r = 2 * np.sqrt(a) * al
        b = [a * ((a + 1) + (a - 1) * c + r), -2 * a * ((a - 1) + (a + 1) * c), a * ((a + 1) + (a - 1) * c - r)]
        d = [(a + 1) - (a - 1) * c + r, 2 * ((a - 1) - (a + 1) * c), (a + 1) - (a - 1) * c - r]
    b, d = np.array(b), np.array(d)
    return np.concatenate([b, d]) / d[0]


def eq(x, *bands, sr=SR):
    """eq(x, ('hp', 80), ('pk', 300, 1, -2), ('hs', 8000, .7, 2))"""
    if not bands:
        return x
    sos = np.array([_bq(b[0], b[1], b[2] if len(b) > 2 else .707, b[3] if len(b) > 3 else 0., sr) for b in bands])
    return signal.sosfilt(sos, x, axis=-1)


# ---------------------------------------------------------------- dynamics
@njit(cache=True)
def _env(level, att, rel):
    out = np.empty_like(level)
    e = level[0]
    for i in range(level.size):
        v = level[i]
        e += (att if v > e else rel) * (v - e)
        out[i] = e
    return out


def compress(x, thr=-20, ratio=2., att=.02, rel=.2, knee=8., makeup=0., mix=1., sr=SR, hp=90):
    """Stereo-linked RMS compressor, soft knee, high-passed detector."""
    det = eq(x, ('hp', hp), sr=sr)
    lv = np.sqrt(_env((det ** 2).mean(0).astype(np.float64), 1 - np.exp(-1 / (.01 * sr)), 1 - np.exp(-1 / (.01 * sr))) + 1e-12)
    over = to_db(lv) - thr
    gr = np.where(over < -knee / 2, 0., np.where(over > knee / 2, over, (over + knee / 2) ** 2 / (2 * knee))) * (1 / ratio - 1)
    gr = -_env(-gr, 1 - np.exp(-1 / (att * sr)), 1 - np.exp(-1 / (rel * sr)))
    return x * (1 - mix + mix * db(gr + makeup))


@njit(cache=True)
def _min_hold(g, n):
    out = np.empty_like(g)
    m = g.size
    dq = np.empty(m, np.int64)
    h = t = 0
    for i in range(m + n):
        if i < m:
            while t > h and g[dq[t - 1]] >= g[i]:
                t -= 1
            dq[t] = i
            t += 1
        j = i - n
        if j >= 0:
            while dq[h] < j - n:
                h += 1
            out[j] = g[dq[h]]
    return out


def limit(x, ceil_db=-1.5, look=.004, rel=.08, sr=SR):
    """Look-ahead limiter working on a 4x oversampled peak estimate."""
    up = np.abs(signal.resample_poly(x, 4, 1, axis=1)).max(0)
    pk = up[:x.shape[1] * 4].reshape(-1, 4).max(1)
    c = db(ceil_db)
    g = np.minimum(1., c / np.maximum(pk, 1e-9))
    n = int(look * sr)
    g = _min_hold(g, n)
    g = -_env(-g, 1., 1 - np.exp(-1 / (rel * sr)))
    k = np.hanning(2 * n + 1)
    g = np.minimum(g, signal.fftconvolve(np.pad(g, n, mode='edge'), k / k.sum(), 'valid'))
    return x * g


def saturate(x, drive=1.5):
    """Soft tape-ish curve, unity gain for small signals."""
    return np.tanh(x * drive) / drive


# ---------------------------------------------------------------- loudness (BS.1770-4)
def _kweight(x, sr=SR):
    return eq(x, ('hs', 1681.97, .7072, 4.0), ('hp', 38.135, .5003), sr=sr)


def lufs(x, sr=SR):
    y = _kweight(np.atleast_2d(x), sr) ** 2
    n, h = int(.4 * sr), int(.1 * sr)
    if y.shape[1] < n:
        y = np.pad(y, ((0, 0), (0, n - y.shape[1] + 1)))
    cs = np.cumsum(np.pad(y.sum(0), (1, 0)))
    p = (cs[n::h] - cs[:-n:h][:len(cs[n::h])]) / n
    if x.ndim == 1 or x.shape[0] == 1:
        p = p * 2          # judge mono as if played from both speakers
    l = -.691 + 10 * np.log10(p + 1e-12)
    p = p[l > -70]
    if not p.size:
        return -99.
    r = -.691 + 10 * np.log10(p.mean()) - 10
    q = p[-.691 + 10 * np.log10(p) > r]
    return float(-.691 + 10 * np.log10(q.mean()))


def norm(x, target=-16., sr=SR):
    return x * db(target - lufs(x, sr))


def true_peak(x):
    return float(to_db(np.abs(signal.resample_poly(np.atleast_2d(x), 4, 1, axis=1)).max()))


# ---------------------------------------------------------------- space
def pan(x, p):
    """Equal-power pan / balance, p in -1..1. Mono in -> stereo out."""
    x = np.atleast_2d(x)
    a = (p + 1) * np.pi / 4
    if x.shape[0] == 1:
        x = np.repeat(x, 2, 0)
    return x * np.array([[np.cos(a)], [np.sin(a)]]) * np.sqrt(2)


def width(x, w):
    m, s = (x[0] + x[1]) / 2, (x[0] - x[1]) / 2
    return np.stack([m + s * w, m - s * w])


def conv(x, ir):
    x = np.atleast_2d(x)
    if x.shape[0] == 1:
        x = np.repeat(x, 2, 0)
    return np.stack([signal.fftconvolve(x[c], ir[c]) for c in range(2)])


def make_ir(rt=(1.6, 1.5, 1.2, .7, .35), size=(18, 11, 8), pre=.012, er=.5, seed=1, bands=(200, 800, 2500, 7000), sr=SR, damp=9000, dist=.45):
    """Room impulse response: image-source early reflections in a shoebox + band-wise decaying diffuse tail.
    rt: RT60 per band (low..high). Left and right tails are decorrelated above ~200 Hz."""
    r = np.random.default_rng(seed)
    n = int((max(rt) * 1.15 + pre) * sr)
    t = np.arange(n) / sr
    tail = np.zeros((2, n))
    edges = [30, *bands, sr * .47]
    common = r.standard_normal(n)
    for b in range(len(rt)):
        lo, hi = edges[b], edges[b + 1]
        sos = signal.butter(2, [lo, hi], 'bp', fs=sr, output='sos')
        for c in range(2):
            k = .75 if b == 0 else .12
            z = signal.sosfilt(sos, k * common + np.sqrt(1 - k * k) * r.standard_normal(n))
            tail[c] += z * 10 ** (-3 * t / rt[b])
    build = 1 - np.exp(-t / (.006 + size[0] / 343 * .35))      # diffuse field builds up over the mean free path
    tail *= build
    tail /= np.sqrt((tail ** 2).sum(1, keepdims=True))
    early = np.zeros((2, n))
    L = np.array(size, float)
    src, mic = L * [.42, .5 - dist * .6, .22], L * [.52, .5 + dist * .7, .3]
    for i in range(-3, 4):
        for j in range(-3, 4):
            for k in range(-1, 2):
                o = abs(i) + abs(j) + abs(k)
                if not 0 < o <= 4:
                    continue
                im = np.array([(2 * (i // 2) * L[0] + (src[0] if i % 2 == 0 else 2 * L[0] - src[0])),
                               (2 * (j // 2) * L[1] + (src[1] if j % 2 == 0 else 2 * L[1] - src[1])),
                               (2 * (k // 2) * L[2] + (src[2] if k % 2 == 0 else 2 * L[2] - src[2]))])
                v = im - mic
                d = np.linalg.norm(v)
                az = v[0] / (np.hypot(v[0], v[1]) + 1e-9)
                g = .74 ** o / d * (1 if r.random() > .5 else -1)
                for c in range(2):
                    s = 1 if c else -1
                    dt = (d - np.linalg.norm(src - mic)) / 343 + (-s * az) * .0003 + r.uniform(0, .0004)
                    ix = int(max(dt, 0) * sr)
                    if ix < n - 40:
                        early[c, ix:ix + 24] += g * (1 + .45 * s * az) * np.hanning(24)
    early /= np.sqrt((early ** 2).sum(1, keepdims=True)) + 1e-9
    ir = np.pad(early * er + tail * np.sqrt(1 - er * er), ((0, 0), (int(pre * sr), 0)))
    ir = eq(ir, ('lp', damp, .6), ('hp', 90, .6))
    return ir / np.sqrt((ir ** 2).sum(1).mean())


_IR = {}
PRESETS = dict(
    club=dict(rt=(.55, .6, .55, .42, .28), size=(9, 7, 3.2), pre=.006, er=.62, seed=3, damp=8500),
    studio=dict(rt=(.9, 1.0, .95, .7, .4), size=(12, 9, 5), pre=.012, er=.45, seed=5, damp=9500),
    parlour=dict(rt=(1.2, 1.35, 1.2, .8, .4), size=(10, 7, 4), pre=.014, er=.4, seed=8, damp=7000),
    plate=dict(rt=(1.8, 2.1, 2.0, 1.5, .8), size=(8, 6, 4), pre=.022, er=.12, seed=11, damp=10000),
    hall=dict(rt=(2.4, 2.3, 2.0, 1.35, .65), size=(34, 21, 14), pre=.02, er=.38, seed=13, damp=8500),
    church=dict(rt=(3.2, 3.4, 2.9, 1.8, .8), size=(42, 17, 16), pre=.03, er=.3, seed=17, damp=7500),
    street=dict(rt=(.7, .8, .75, .5, .25), size=(60, 19, 40), pre=.02, er=.75, seed=19, damp=6000, dist=.2),
    arcade=dict(rt=(1.5, 1.6, 1.4, .9, .4), size=(40, 14, 11), pre=.015, er=.5, seed=23, damp=7000),
)


def ir(name):
    if name not in _IR:
        _IR[name] = make_ir(**PRESETS[name])
    return _IR[name]


def reverb(x, name, wet=.2, hp=180):
    """Adds wet signal (dry stays at unity). Output is longer than the input by the tail."""
    y = conv(eq(np.atleast_2d(x), ('hp', hp)), ir(name)) * wet
    x = np.atleast_2d(x)
    y[:, :x.shape[1]] += x
    return y


def fade(x, a=0., b=0., sr=SR):
    x = np.array(x, dtype=np.float64)
    if a:
        n = int(a * sr)
        x[..., :n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    if b:
        n = int(b * sr)
        x[..., -n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    return x


def add(buf, x, at, gain=1.):
    """Mix x into buf at time `at` seconds, clipping to the buffer."""
    i = int(round(at * SR))
    j = max(0, -i)
    i = max(i, 0)
    n = min(x.shape[-1] - j, buf.shape[-1] - i)
    if n > 0:
        buf[..., i:i + n] += x[..., j:j + n] * gain


def colored(n, tilt=-3., seed=0, ch=2, sr=SR):
    """Noise with a spectral tilt in dB per octave."""
    r = np.random.default_rng(seed)
    X = np.fft.rfft(r.standard_normal((ch, n)))
    f = np.fft.rfftfreq(n, 1 / sr)
    f[0] = f[1]
    X *= (np.maximum(f, 20) / 1000) ** (tilt / 6.0206)
    X[:, 0] = 0
    y = np.fft.irfft(X, n)
    return y / y.std()


def smooth_random(n, rate, seed=0, sr=SR, ch=None):
    """Band-limited random curve in roughly -1..1, `rate` changes per second."""
    r = np.random.default_rng(seed)
    m = int(n / sr * rate) + 6
    shape = (m,) if ch is None else (ch, m)
    from scipy.interpolate import CubicSpline
    k = r.standard_normal(shape) * .5
    xs = np.linspace(2, m - 4, n)
    return np.clip(CubicSpline(np.arange(m), k, axis=-1)(xs), -1.2, 1.2)
