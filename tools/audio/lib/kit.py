"""Brush kit, orchestral percussion and synthesised instruments (music box, handbells)."""
import glob
import re
import subprocess
from pathlib import Path
import numpy as np
from .dsp import load, eq, db, add, colored, smooth_random, lufs, fade
from .paths import SR, SRC, CACHE, WORK
from .sampler import _onset, NAMES

SW = 'karoryfer.swirly-drums/Samples/'


LV = dict(pp=0, p=1, mp=2, mf=3, f=4, ff=5, fff=6, loud=6)


class Hits:
    """Unpitched samples grouped by velocity layer and round robin."""

    def __init__(s, pattern, rx=r'vl(\d+)_rr(\d+)', dyn=30, trim=0., sel=None, tau=None):
        s.by = {}
        for f in sorted(glob.glob(str(SRC / pattern))):
            m = re.search(rx, Path(f).name)
            if m and (not sel or sel(f)):
                s.by.setdefault(LV.get(m[1], 0) if m[1] in LV else int(m[1] or 0), []).append(f)
        if not s.by:
            raise FileNotFoundError(pattern)
        s.lv, s.dyn, s.trim, s.k, s.c, s.tau = sorted(s.by), dyn, trim, 0, {}, tau
        s.ref = None

    def _x(s, f):
        if f not in s.c:
            x = load(f)[:2]
            x = x[:, _onset(x):]
            if s.tau:                                   # a hand or the next stroke damps long cymbals
                x = x[:, :int(s.tau * 5 * SR)] * np.exp(-np.arange(min(x.shape[1], int(s.tau * 5 * SR))) / (s.tau * SR))
            s.c[f] = x
        return s.c[f]

    def hit(s, v):
        i = int(np.clip(v * len(s.lv), 0, len(s.lv) - 1))
        fs = s.by[s.lv[i]]
        s.k += 1
        x = s._x(fs[s.k % len(fs)])
        if s.ref is None:
            s.ref = {}
        key = s.lv[i]
        if key not in s.ref:
            s.ref[key] = np.sqrt((s._x(fs[0])[:, :int(.15 * SR)] ** 2).mean()) + 1e-9
        return x * float(db(-s.dyn * (1 - v) - 18 + s.trim) / s.ref[key])


_H = {}


def hits(name):
    D = dict(
        ride=dict(pattern=SW + 'ride/*.wav', tau=.55), hatfoot=dict(pattern=SW + 'hat_foot/*.wav', trim=-6), kick=dict(pattern=SW + 'kick_buzz/*.wav'),
        snare=dict(pattern=SW + 'snare_main/*_top.wav'), dig=dict(pattern=SW + 'snare_dig/*_top.wav'), edge=dict(pattern=SW + 'snare_edge/*_top.wav'),
        hat=dict(pattern=SW + 'hat_tight/*.wav'), hathalf=dict(pattern=SW + 'hat_half/*.wav'), crash=dict(pattern=SW + 'crash/*.wav', tau=1.5), splash=dict(pattern=SW + 'splash/*.wav'),
        cymbal=dict(pattern='VSCO-2-CE/Percussion/susCymb1-hit_*', rx=r'hit_(p+|mp|mf|f+)_rr', dyn=22),
        tamb=dict(pattern='VCSL/Idiophones/Struck Idiophones/Tambourine 1/Tamb1_Hit*', rx=r'Hit_v(\d)_rr(\d)', dyn=20), bdrum=dict(pattern='VCSL/Membranophones/Struck Membranophones/Bass Drum 1/*', rx=r'hit_v(\d)_rr(\d)', dyn=26),
        tomlo=dict(pattern=SW + 'tom_floor/*.wav'), tomhi=dict(pattern=SW + 'tom_mhi/*.wav'),
        stir=dict(pattern=SW + 'snare_stir/stir_dl*_rr*.wav', rx=r'stir_dl(\d)_rr(\d)', dyn=20),
        sleigh=dict(pattern='VCSL/Idiophones/Struck Idiophones/Sleigh Bells/Sleighbells_Hit_*', rx=r'Hit_()', dyn=22),
        tri=dict(pattern='VCSL/Idiophones/Struck Idiophones/Triangles/Triangle1_Hit_v*', rx=r'Hit_v(\d)_rr(\d)', dyn=20),
        clash=dict(pattern='VCSL/Idiophones/Struck Idiophones/Clash Cymbals 1/cymbal_crash1_*', rx=r'crash1_(p+|mp|mf|f+)\d', dyn=22),
    )
    if name not in _H:
        _H[name] = Hits(**D[name])
    return _H[name]


def one(path, start=None):
    x = load(SRC / path)[:2]
    x = x[:, _onset(x) if start is None else int(start * SR):]
    return np.repeat(x, 2, 0) if x.shape[0] == 1 else x


# ------------------------------------------------------------------ brushes
def swirl(n, tempo, b0, b1, seed=0, level=.5, bar=4):
    """Continuous circular brushing on the snare: filtered skin noise that breathes twice a bar.
    The grain comes from the recorded brush kit's own long strokes."""
    r = np.random.default_rng(seed)
    src = np.concatenate([fade(hits('stir')._x(f)[:, int(.02 * SR):], .05, .08) for f in sum(hits('stir').by.values(), [])], 1)
    # normalise the strokes into an even texture, then impose a wrist motion
    e = np.sqrt(np.convolve((src ** 2).mean(0), np.ones(1323) / 1323, 'same'))
    good = e > np.percentile(e, 35)
    tex = src[:, good] / np.maximum(e[good], 1e-6)
    out = np.zeros((2, n))
    b = b0
    while b < b1:
        t0, t1 = float(tempo(b)), float(tempo(b + 1))
        m = int((t1 - t0 + .09) * SR)
        o = int(r.integers(0, tex.shape[1] - m - 10))
        seg = tex[:, o:o + m]
        u = np.linspace(0, 1, m)
        strong = (b - b0) % 2 >= 1                      # the hand leans in on 2 and 4
        w = np.sin(np.pi * np.clip(u, 0, 1)) ** .8 * (.72 + .28 * np.sin(np.pi * u - .6))
        seg = seg * w * (1.0 if strong else .66) * (1 + r.normal(0, .08))
        seg = eq(seg, ('hp', 380), ('pk', 2300 + (900 if strong else 0), .7, 4), ('lp', 9500, .6))
        add(out, seg, t0 - .045 + r.normal(0, .004), level)
        b += 1
    return out


# ------------------------------------------------------------------ synthesised bells
def tine(p, vel=.6, seed=0, dur=3.5):
    """One music box comb tooth: clamped-bar partials, plucked by a pin, coupled to a small wooden box."""
    r = np.random.default_rng(seed)
    f = 440 * 2 ** ((p - 69) / 12) * 2 ** (r.normal(0, 3.5) / 1200)
    n = int(dur * SR)
    t = np.arange(n) / SR
    k = (p - 72) / 24
    y = np.zeros((2, n))
    for ratio, a, dec in ((1, 1, 1.5), (2.003, .10, .75), (3.01, .035, .5), (5.42, .16 * vel, .16), (6.267, .22 * vel, .13), (11.8, .05 * vel, .05), (17.55, .06 * vel, .03)):
        fr = f * ratio
        if fr > 17000:
            continue
        tau = dec * 2 ** (-k * .9) * r.uniform(.9, 1.1)
        ph = r.uniform(0, 2 * np.pi)
        w = np.exp(-t / tau) * a
        beat = 1 + .06 * np.sin(2 * np.pi * r.uniform(.6, 1.8) * t + ph) if ratio == 1 else 1
        y[0] += w * beat * np.sin(2 * np.pi * fr * t + ph)
        y[1] += w * beat * np.sin(2 * np.pi * fr * 1.0002 * t + ph + .15)
    a = int(.0012 * SR)
    y[:, :a] *= np.linspace(0, 1, a)
    m = int(.018 * SR)
    pin = eq(r.standard_normal((2, m)) * np.exp(-np.arange(m) / (.0028 * SR)), ('bp', 3600, .8), ('hp', 900)) * .07 * (.4 + vel)
    y[:, :m] += pin
    y = eq(y, ('pk', 520, 1.2, 2.5), ('pk', 1250, 1.5, 2), ('hs', 7000, .7, -3))
    return y * db(-24 * (1 - vel) - 14)


def handbell(p, vel=.6, seed=0, dur=5.):
    """English handbell: strong fundamental and twelfth, slow beating doublets, soft clapper."""
    r = np.random.default_rng(seed)
    f = 440 * 2 ** ((p - 69) / 12) * 2 ** (r.normal(0, 2) / 1200)
    n = int(dur * SR)
    t = np.arange(n) / SR
    k = (p - 72) / 12
    y = np.zeros((2, n))
    for ratio, a, dec in ((1, 1, 3.0), (3.0, .5 * (.35 + vel), 1.05), (2.0, .05, .9), (5.93, .16 * vel, .3), (8.8, .09 * vel, .16), (12.4, .05 * vel, .09), (.5, .02, .6)):
        fr = f * ratio
        if fr > 16000:
            continue
        tau = dec * 2 ** (-k * .55)
        split = r.uniform(.25, .9) * (1 if ratio == 1 else 1.7)
        for c in range(2):
            ph = r.uniform(0, 6.28)
            y[c] += a * np.exp(-t / tau) * (.62 * np.sin(2 * np.pi * fr * t + ph) + .38 * np.sin(2 * np.pi * (fr + split) * t + ph + 1))
    a = int(.003 * SR)
    y[:, :a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    m = int(.03 * SR)
    y[:, :m] += eq(r.standard_normal((2, m)) * np.exp(-np.arange(m) / (.004 * SR)), ('bp', min(f * 4, 9000), .7)) * .1 * vel
    return y * db(-22 * (1 - vel) - 15)


# ------------------------------------------------------------------ SoundFont notes as samples (celesta)
SF = '/usr/share/sounds/sf3/MuseScore_General_Full.sf3'


def _vlq(n):
    b = [n & 127]
    while n > 127:
        n >>= 7
        b.insert(0, n & 127 | 128)
    return bytes(b)


def bake_sf(name, preset, lo, hi, step=3, vels=(45, 90), hold=2.5, gap=2.5, bank=0):
    """Plays single notes of a General MIDI preset dry and slices them into wavs the sampler can use."""
    d = SRC / 'baked' / name
    if d.exists() and any(d.iterdir()):
        return
    d.mkdir(parents=True, exist_ok=True)
    ev, order = b'', []
    ev += b'\x00' + bytes([0xB0, 0, bank]) + b'\x00' + bytes([0xC0, preset])
    first = True
    for v in vels:
        for p in range(lo, hi + 1, step):
            ev += _vlq(0 if first else int(gap * 960)) + bytes([0x90, p, v]) + _vlq(int(hold * 960)) + bytes([0x80, p, 0])
            order.append((p, v))
            first = False
    ev += _vlq(int(gap * 960)) + b'\xff\x2f\x00'
    mid = d / '_all.mid'
    mid.write_bytes(b'MThd\x00\x00\x00\x06\x00\x00\x00\x01\x01\xe0MTrk' + len(ev).to_bytes(4, 'big') + ev)
    subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', '0.7', '-r', str(SR), '-F', str(d / '_all.wav'), SF, str(mid)], check=True, capture_output=True)
    x = load(d / '_all.wav')
    from .dsp import save
    PCN = 'C C# D D# E F F# G G# A A# B'.split()
    for i, (p, v) in enumerate(order):
        a = int(i * (hold + gap) * SR)
        save(d / f'{PCN[p % 12]}{p // 12 - 1}_v{vels.index(v) + 1}.wav', fade(x[:, a:a + int((hold + gap) * SR) - 200], 0, .02))
    (d / '_all.wav').unlink()


# ------------------------------------------------------------------ timpani
_T = None
_TX = {}


def _timps():
    """The library names its drum hits by drum number and tension, so each one is measured once."""
    global _T
    if _T is None:
        import json
        cf = CACHE / 'timpani.json'
        if cf.exists():
            _T = json.loads(cf.read_text())
        else:
            _T = []
            for f in sorted(glob.glob(str(SRC / 'VCSL/Membranophones/Struck Membranophones/Timpani 2/Hit/*_main.wav'))):
                x = load(f).mean(0)
                o = _onset(x[None])
                s = x[o + int(.12 * SR):o + int(1.3 * SR)]
                s = s * np.hanning(s.size)
                X = np.abs(np.fft.rfft(s, 1 << 18))
                fr = np.fft.rfftfreq(1 << 18, 1 / SR)
                m = (fr > 60) & (fr < 230)
                k = np.argmax(X * m)
                loud = float(np.sqrt((x[o:o + int(.4 * SR)] ** 2).mean()))
                v = int(re.search(r'_v(\d)', f)[1])
                _T.append([69 + 12 * np.log2(fr[k] / 440), v, f, loud, int(o), float(X[k] / np.sort(X * m)[-400])])
            cf.write_text(json.dumps(_T))
    return _T


def timp(p, vel=.6, k=0):
    T = _timps()
    v = 2 if vel < .4 else 3 if vel < .7 else 5
    c = sorted([t for t in T if t[1] == v], key=lambda t: abs(t[0] - p))[:3]
    c = [t for t in c if abs(t[0] - p) < abs(c[0][0] - p) + .6]
    t = c[k % len(c)]
    if t[2] not in _TX:
        _TX[t[2]] = load(t[2])[:2]
    x = _TX[t[2]][:, t[4]:]
    r = 2 ** ((p - t[0]) / 12)
    n = int(min(x.shape[1] / r - 4, 4.5 * SR))
    ph = np.arange(n) * r
    i = ph.astype(int)
    f = ph - i
    y = x[:, i] * (1 - f) + x[:, i + 1] * f
    if y.shape[0] == 1:
        y = np.repeat(y, 2, 0)
    y = fade(y, 0, .4)
    return eq(y, ('lp', 1500 + 5500 * vel, .6)) * float(db(-26 * (1 - vel) - 12)) / t[3] * .35


def timp_roll(out, p, t0, t1, v0, v1, seed=0):
    r = np.random.default_rng(seed)
    t, k = t0, 0
    while t < t1:
        u = (t - t0) / (t1 - t0)
        add(out, timp(p, float(np.clip(v0 + (v1 - v0) * u + r.normal(0, .02), .05, 1)), k), t, .5)
        t += r.normal(.074, .006)
        k += 1
    return out


SUS = {1.5: 'Suspended Cymbal 1/susCymb1_cresc_1.5s.wav', 2.5: 'Suspended Cymbal 2/susCymb2_cresc_2.5s2.wav', 4: 'Suspended Cymbal 1/susCymb1_cresc_4s.wav', 7: 'Suspended Cymbal 2/susCymb2_cresc_7s.wav'}


def cymbal_swell(out, at, sec, gain=0.):
    """Mallet roll that peaks at time `at`."""
    k = min(SUS, key=lambda s: abs(s - sec))
    x = one('VCSL/Idiophones/Struck Idiophones/' + SUS[k])
    e = np.convolve((x ** 2).mean(0), np.ones(4410) / 4410, 'same')
    pk = int(np.argmax(e))
    x = x / (np.sqrt(e.max()) + 1e-9) * .2 * float(db(gain))
    add(out, x, at - pk / SR)
    return out
