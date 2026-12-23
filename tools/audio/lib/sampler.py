"""Expressive sample player: measured tuning, velocity layers, round robins, legato, loops, swells."""
import glob
import json
import re
import zlib
from pathlib import Path
import numpy as np
from numba import njit
from scipy import signal
from .dsp import load, eq, db, to_db, lufs, _kweight
from .paths import SR, SRC, CACHE

NAMES = {'C': 0, 'C#': 1, 'DB': 1, 'D': 2, 'D#': 3, 'EB': 3, 'E': 4, 'F': 5, 'F#': 6, 'GB': 6, 'G': 7, 'G#': 8, 'AB': 8, 'A': 9, 'A#': 10, 'BB': 10, 'B': 11}


def midi(name):
    m = re.match(r'^([A-Ga-g])([#b]?)(-?\d+)$', name)
    return NAMES[(m[1] + m[2]).upper()] + 12 * (int(m[3]) + 1)


@njit(cache=True, fastmath=True)
def _cubic(src, pos, out):
    n = src.shape[1]
    for i in range(pos.size):
        p = pos[i]
        k = int(p)
        if k + 2 >= n or p < 0:
            continue
        f = p - k
        for c in range(src.shape[0]):
            a = src[c, k - 1] if k > 0 else src[c, 0]
            b, d, e = src[c, k], src[c, k + 1], src[c, k + 2]
            c1 = .5 * (d - a)
            c2 = a - 2.5 * b + 2 * d - .5 * e
            c3 = .5 * (e - a) + 1.5 * (b - d)
            out[c, i] = ((c3 * f + c2) * f + c1) * f + b
    return out


# ------------------------------------------------------------ analysis
def _onset(x):
    e = np.convolve((x ** 2).mean(0), np.ones(64) / 64, 'same')
    pk = np.sqrt(e.max())
    hit = np.nonzero(np.sqrt(e) > pk * .02)[0]
    return max(0, int(hit[0]) - 90) if hit.size else 0


def f0_yin(x, lo=30, hi=3000, sr=SR):
    """Median YIN pitch over a few windows (Hz)."""
    res = []
    W = int(min(.12, x.size / sr / 2.2) * sr)
    for s in np.linspace(0, max(x.size - 2 * W - 1, 0), 7).astype(int):
        a = x[s:s + 2 * W].astype(np.float64)
        if a.size < 2 * W or a.std() < 1e-6:
            continue
        a = a - a.mean()
        tmax = min(int(sr / lo), W - 1)
        F = np.fft.rfft(a, 4 * W)
        ac = np.fft.irfft(F * np.conj(np.fft.rfft(a[:W], 4 * W)))[:tmax]
        cs = np.cumsum(np.pad(a ** 2, (1, 0)))
        d = cs[W] + (cs[W:W + tmax] - cs[:tmax]) - 2 * ac
        cm = d * np.arange(tmax) / np.maximum(np.cumsum(d), 1e-12)
        cm[0] = 1
        t0 = int(sr / hi)
        below = np.nonzero(cm[t0:] < .18)[0]
        if below.size:
            i = below[0] + t0
            while i + 1 < tmax and cm[i + 1] < cm[i]:
                i += 1
        else:
            i = int(np.argmin(cm[t0:]) + t0)
        if 1 <= i < tmax - 1:
            y0, y1, y2 = cm[i - 1:i + 2]
            i = i + .5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
        res.append(sr / i)
    return float(np.median(res)) if res else 0.


def refine(x, m, span=.7, harm=6, sr=SR):
    """Fine tuning: comb match around MIDI pitch m, returns fractional MIDI."""
    n = max(x.size, sr) * 4
    X = np.abs(np.fft.rfft(x * np.hanning(x.size), n)) ** .5
    c = np.arange(-span, span + .001, .01)
    f = 440 * 2 ** ((m + c - 69) / 12)
    s = np.zeros_like(c)
    for h in range(1, harm + 1):
        b = f * h * n / sr
        ok = b < X.size - 2
        k = np.where(ok, b, 0).astype(int)
        s += ok * (X[k] * (1 - (b - k)) + X[k + 1] * (b - k)) / h ** .5
    s = np.convolve(s, np.hanning(9) / np.hanning(9).sum(), 'same')
    return m + float(c[np.argmax(s)])


class Zone:
    __slots__ = ('path', 'pitch', 'layer', 'loud', 'onset', 'rise', '_x', 'dur', 'ch')

    def __init__(s, path, pitch, layer, loud, onset, rise, dur):
        s.path, s.pitch, s.layer, s.loud, s.onset, s.rise, s.dur, s._x = path, pitch, layer, loud, onset, rise, dur, None

    @property
    def x(s):
        if s._x is None:
            s._x = load(s.path)[:2, s.onset:]
        return s._x


class Inst:
    """
    pattern: glob under SRC, rx: regex with groups note / vel. layers: ordered velocity labels, soft to loud.
    kind 'decay' (struck, plucked) or 'sustain' (bowed, blown; looped when a note is longer than the recording).
    dyn: loudness range in dB from vel 0 to 1. tune: correct measured pitch errors.
    """

    def __init__(s, name, pattern, rx, layers, kind='decay', dyn=26, tune=True, rel=.25, octave=None, sel=None,
                 even=.8, comp=1., maxshift=5, trim=0., pre_fx=None):
        s.name, s.kind, s.dyn, s.rel, s.comp, s.maxshift, s.trim, s.pre_fx = name, kind, dyn, rel, comp, maxshift, trim, pre_fx
        s.layers = layers
        files = sorted(f for p in ([pattern] if isinstance(pattern, str) else pattern) for f in glob.glob(str(SRC / p)))
        rows, R = [], re.compile(rx)
        for f in files:
            m = R.search(Path(f).name)
            if not m or (sel and not sel(f)):
                continue
            g = m.groupdict()
            v = g.get('vel') or layers[0]
            if v in layers:
                rows.append((f, midi(g['note']) if g.get('note') else 60, layers.index(v)))
        if not rows:
            raise FileNotFoundError(name + ' ' + str(pattern))
        key = f"{name}_{zlib.crc32(repr([(r, tune, octave) for r in rows]).encode()):08x}.json"
        cf = CACHE / key
        if cf.exists():
            data = json.loads(cf.read_text())
        else:
            data = s._analyse(rows, tune, octave)
            cf.write_text(json.dumps(data))
        s.shift = data['shift']
        s.zones = [Zone(*z) for z in data['zones']]
        s.nl = len(layers)
        # even out note-to-note loudness inside each layer, keep the natural slope over the range
        s.layer_loud = {}
        for l in range(s.nl):
            zs = [z for z in s.zones if z.layer == l]
            if not zs:
                continue
            p, v = np.array([z.pitch for z in zs]), np.array([z.loud for z in zs])
            co = np.polyfit(p - 60, v, 2 if len(set(p.round())) > 5 else 0)
            for z in zs:
                z.loud = z.loud - (1 - even) * (z.loud - np.polyval(co, z.pitch - 60))
            s.layer_loud[l] = co
        s.rr = {}
        s.span = (min(z.pitch for z in s.zones), max(z.pitch for z in s.zones))

    def _analyse(s, rows, tune, octave):
        rec, det = [], []
        for f, m, l in rows:
            x = load(f)[:2]
            o = _onset(x)
            y = x[:, o:]
            mono = y.mean(0)
            a, b = int(.08 * SR), int((1.2 if s.kind == 'sustain' else .9) * SR)
            seg = mono[a:b] if mono.size > a + 4000 else mono
            hz = f0_yin(seg, 25, 4400)
            det.append(69 + 12 * np.log2(hz / 440) - m if hz > 0 else np.nan)
            k = _kweight(y[:, :int((1.0 if s.kind == 'sustain' else .35) * SR)].astype(np.float64))
            loud = 10 * np.log10((k ** 2).sum(0).mean() + 1e-12)
            e = np.sqrt(np.convolve((y[:, :SR] ** 2).mean(0), np.ones(441) / 441, 'same'))
            ref = np.percentile(e, 90)
            rise = float(np.argmax(e > .5 * ref) / SR)
            rec.append([f, m, l, loud, o, rise, y.shape[1] / SR, seg])
        sh = octave if octave is not None else int(np.round(np.nanmedian(det) / 12) * 12)
        zones, bad = [], 0
        for r, d in zip(rec, det):
            m = r[1] + sh
            fine = m
            if tune:
                fine = refine(r[7], m)
                if abs(fine - m) > .6:
                    bad += 1
                    fine = m
            zones.append([r[0], round(fine, 3), *r[2:7]])
        res = np.array(det) - sh
        print(f'  [{s.name}] {len(rows)} samples, octave shift {sh:+d}, yin within 0.5 st: {np.mean(np.abs(res) < .5):.0%}, untuned {bad}')
        return dict(shift=sh, zones=zones)

    # -------------------------------------------------------- playing
    def pick(s, p, layer, avoid=0):
        zs = [z for z in s.zones if z.layer == layer]
        if not zs:
            layer = min(s.layer_loud, key=lambda q: abs(q - layer))
            zs = [z for z in s.zones if z.layer == layer]
        ds = sorted({round(abs(z.pitch - p) * 2) / 2 for z in zs})
        best = [z for z in zs if abs(z.pitch - p) <= ds[min(avoid, len(ds) - 1)] + .3 and abs(z.pitch - p) >= ds[min(avoid, len(ds) - 1)] - .3]
        best = sorted(best, key=lambda z: (round(z.pitch), z.path))
        k = (layer, round(p), avoid)
        s.rr[k] = s.rr.get(k, -1) + 1
        return best[s.rr[k] % len(best)]

    def _sustained(s, z, need):
        """Sample data long enough for `need` source samples: smooth, correlation-aligned crossfade loop."""
        x = z.x
        n = x.shape[1]
        if n >= need:
            return x
        usable = n
        e = np.sqrt(np.convolve((x ** 2).mean(0), np.ones(2205) / 2205, 'same'))
        ref = np.median(e[int(n * .2):int(n * .7)])
        good = np.nonzero(e > ref * .6)[0]
        if good.size:
            usable = max(int(good[-1]) - int(.05 * SR), int(n * .5))
        xf = int(min(.4 * SR, usable * .2))
        end = usable
        a0 = int(max(usable * .3, .35 * SR))
        a0 = min(a0, end - 2 * xf - 100)
        if a0 < 200:
            return x
        tgt = x[:, end - xf:end].mean(0)
        zone = x[:, a0:a0 + xf + 2400].mean(0)
        c = signal.fftconvolve(zone, tgt[::-1], 'valid')
        a = a0 + int(np.argmax(c))
        w = np.linspace(0, np.pi / 2, xf)
        loop = x[:, a:end].copy()                     # region repeated from a (after its own fade-in part)
        out = [x[:, :end - xf]]
        seam = x[:, end - xf:end] * np.cos(w) + x[:, a:a + xf] * np.sin(w)
        corr = float((tgt * x[:, a:a + xf].mean(0)).sum() / (np.linalg.norm(tgt) * np.linalg.norm(x[:, a:a + xf].mean(0)) + 1e-9))
        seam /= np.sqrt(1 + max(corr, 0) * np.sin(2 * w))
        body = np.concatenate([seam, loop[:, xf:-xf]], 1)
        tot = out[0].shape[1]
        while tot < need + xf:
            out.append(body)
            tot += body.shape[1]
        return np.concatenate(out, 1)

    def note(s, p, vel=.6, dur=1., legato=0., bend=None, swell=None, detune=0., avoid=0, layer=None, rel=None, att=0., bright=0., vib=None, ring=None):
        """
        Returns (stereo audio, lead) where lead = seconds the audio starts before the notated onset.
        legato: seconds skipped into the sample (soft joins). bend: [(t, cents)...]. swell: [(frac, dB)...] over the note.
        vib: (rate Hz, cents, delay s). ring: let decaying notes sound this much longer after note-off.
        """
        vel = float(np.clip(vel, .02, 1))
        pos = vel * s.nl - .5
        l = int(np.clip(round(pos), 0, s.nl - 1)) if layer is None else layer
        z = s.pick(p, l, avoid)
        l = z.layer
        rel = s.rel if rel is None else rel
        ratio = 2 ** ((p - z.pitch + detune / 100) / 12)
        total = dur + rel * (3.2 if s.kind == 'decay' else 2.2) + (ring or 0)
        n = int(total * SR)
        start = int(min(legato, z.dur * .3) * SR)
        if bend or vib:
            t = np.arange(n) / SR
            cents = np.zeros(n)
            if bend:
                cents += np.interp(t, [b[0] for b in bend], [b[1] for b in bend])
            if vib:
                r, dep, dl = vib
                cents += dep * np.clip((t - dl) / .35, 0, 1) * np.sin(2 * np.pi * r * t + 1.3)
            rate = ratio * 2 ** (cents / 1200)
            ph = start + np.concatenate([[0], np.cumsum(rate)[:-1]])
        else:
            ph = start + ratio * np.arange(n)
        need = int(ph[-1]) + 4
        src = s._sustained(z, need) if s.kind == 'sustain' else z.x
        out = np.zeros((src.shape[0], n), np.float32)
        _cubic(src, ph.astype(np.float64), out)
        # loudness: layer mean at this pitch -> wanted level
        lv = np.polyval(s.layer_loud[l], 0) if l in s.layer_loud else z.loud
        want = -s.dyn * (1 - vel) ** 1.0
        g = db(want - 14 - (z.loud - (np.polyval(s.layer_loud[l], z.pitch - 60) - lv)) + s.trim)
        # brightness follows velocity inside a layer
        off = (vel * s.nl - .5 - l) * 2.2 * s.comp + bright
        if abs(off) > .3:
            out = eq(out, ('hs', 2600, .5, float(np.clip(off, -9, 6))))
        env = np.ones(n)
        a = max(att, .03 if legato else 0.)
        if a:
            k = min(int(a * SR), n)
            env[:k] = np.sin(np.linspace(0, np.pi / 2, k)) ** (1 if legato else 1.5)
        off_i = int((dur + (ring or 0)) * SR)
        if off_i < n:
            tt = np.arange(n - off_i) / SR
            env[off_i:] *= np.exp(-tt / (rel * (.55 if s.kind == 'decay' else .4))) * np.minimum(1, (tt[-1] - tt) / .02 + 1e-9).clip(0, 1)
        if swell:
            env *= db(np.interp(np.arange(n) / SR / max(dur, .01), [q[0] for q in swell], [q[1] for q in swell]))
        out = out * (env * g)
        if out.shape[0] == 1:
            out = np.repeat(out, 2, 0)
        lead = 0. if (s.kind == 'decay' or legato) else min(z.rise * .75, .09)
        return out, lead
