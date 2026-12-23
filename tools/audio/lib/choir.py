"""A small choir. Sung syllables start as speech by many different British readers (Piper VCTK voices),
are taken apart with the WORLD vocoder, held on their vowels, and re-synthesised on the written notes.
Every singer has their own voice, tuning, timing, vibrato and breath."""
import hashlib
import json
import numpy as np
import pyworld as pw
from scipy import signal, ndimage
from .paths import SR, TTS, CACHE
from . import dsp

R = 22050
FP = 5.0                       # frame period, ms
D = TTS / 'vits-piper-en_GB-vctk-medium'
ENGLISH = 'p225 p226 p227 p228 p229 p230 p231 p232 p233 p236 p239 p240 p243 p244 p250 p254 p256 p257 p258 p259 p267 p268 p269 p270 p273 p274 p276 p277 p278 p279 p282 p286 p287'.split()
_S = {}


def _model():
    if 's' not in _S:
        import onnxruntime as ort
        o = ort.SessionOptions()
        o.intra_op_num_threads = 2
        _S['s'] = ort.InferenceSession(str(D / 'en_GB-vctk-medium.onnx'), o)
        _S['c'] = json.loads((D / 'en_GB-vctk-medium.onnx.json').read_text())
    return _S['s'], _S['c']


def speak(ph, spk, length=1.5, noise=.2):
    """Phoneme string -> 22.05 kHz speech of one reader (cached)."""
    key = CACHE / ('say_' + hashlib.md5(f'{ph}|{spk}|{length}|{noise}'.encode()).hexdigest()[:16] + '.npy')
    if key.exists():
        return np.load(key)
    s, c = _model()
    m = c['phoneme_id_map']
    ids = [m['^'][0], m['_'][0]]
    for ch in ph:
        ids += [m[ch][0], m['_'][0]]
    ids.append(m['$'][0])
    y = s.run(None, dict(input=np.array([ids], np.int64), input_lengths=np.array([len(ids)], np.int64), scales=np.array([noise, length, .3], np.float32), sid=np.array([c['speaker_id_map'][spk]], np.int64)))[0].squeeze().astype(np.float64)
    np.save(key, y)
    return y


_A = {}


def analyse(ph, spk):
    k = (ph, spk)
    if k not in _A:
        x = np.pad(speak(ph, spk), 800)
        f0, t = pw.harvest(x, R, f0_floor=65, f0_ceil=420, frame_period=FP)
        f0 = pw.stonemask(x, f0, t, R)
        sp = pw.cheaptrick(x, f0, t, R)
        ap = pw.d4c(x, f0, t, R)
        e = np.array([(x[max(0, int(q * R) - 220):int(q * R) + 220] ** 2).mean() for q in t]) + 1e-12
        _A[k] = (f0, sp, ap, 10 * np.log10(e))
    return _A[k]


VOW = 'aɑɒæʌeɛəɜiɪɔoʊuː'


def syllable(ph, spk, hold=.45):
    """-> (log spectrum, aperiodicity, voiced) for onset, vowel and coda, with the frame to linger on."""
    f0, sp, ap, e = analyse(ph, spk)
    on = np.nonzero(e > e.max() - 38)[0]
    a, z = max(on[0] - 1, 0), min(on[-1] + 2, e.size)
    v = f0 > 0
    # the vowel nucleus: longest loud voiced stretch
    loud = v & (e > e.max() - 11)
    lab, n = ndimage.label(loud)
    if n == 0:
        lab, n = ndimage.label(e > e.max() - 11)
    k = 1 + int(np.argmax(ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))))
    q = np.nonzero(lab == k)[0]
    n0, n1 = q[0], q[-1] + 1
    return dict(L=np.log(sp[a:z] + 1e-14), A=ap[a:z], V=v[a:z], n0=n0 - a, n1=n1 - a, h=int(n0 - a + (n1 - n0) * hold), e=e[a:z])


class Singer:
    def __init__(s, spk, seed, detune=9., late=.0, spread=.028, vib=(5.3, 28), shift=1.0, air=0.):
        s.spk, s.r = spk, np.random.default_rng(seed)
        s.det, s.late, s.spread = s.r.normal(0, detune), late + s.r.normal(0, .012), spread
        s.vr, s.vd = vib[0] * s.r.uniform(.92, 1.08), vib[1] * s.r.uniform(.55, 1.25)
        s.shift = shift * s.r.uniform(.985, 1.015)
        s.air = air

    def sing(s, notes, seconds, tilt=0., vowel_floor=True):
        """notes: [(t, dur, midi, phonemes, vel)]; consecutive notes with phonemes '~' keep the vowel (melisma)."""
        r = s.r
        F = int(seconds * 1000 / FP) + 1
        nb = 513
        groups = []
        for nt in notes:
            if nt[3] == '~' and groups:
                groups[-1].append(nt)
            else:
                groups.append([nt])
        LL, AA, G = np.full((F, nb), -26.), np.ones((F, nb)) * .999, np.zeros(F)
        W = np.zeros(F)
        f0 = np.zeros(F)
        t = np.arange(F) * FP / 1000
        prev = None
        for gi, g in enumerate(groups):
            t0, ph, vel = g[0][0] + s.late + r.normal(0, s.spread), g[0][3], g[0][4]
            t1 = g[-1][0] + g[-1][1] + s.late + r.normal(0, s.spread * .7)
            nxt = groups[gi + 1][0][0] + s.late if gi + 1 < len(groups) else 1e9
            joined = nxt - t1 < .16
            if joined:                                                  # sing through into the next syllable's consonant
                q = syllable(groups[gi + 1][0][3], s.spk)
                t1 = nxt - min(q['n0'], int(.17 * 1000 / FP)) * FP / 1000 + .03
            y = syllable(ph, s.spk, r.uniform(.32, .46))
            n = y['L'].shape[0]
            on, off = y['n0'], n - y['n1']
            pre, post = y['h'] - y['n0'], y['n1'] - y['h']
            onset = min(on, int(.17 * 1000 / FP))                      # frames of consonant before the beat
            coda = min(off, int(.16 * 1000 / FP))
            if joined and ph[-1] in VOW:
                coda = min(coda, 3)
            f_on, f_end = int(t0 * 1000 / FP), int(t1 * 1000 / FP)
            total = f_end - f_on
            glide = min(post, int(.13 * 1000 / FP), max(total // 3, 4))
            stay = max(total - min(pre, total // 3) - glide - coda, 2)
            pr = min(pre, total // 3)
            w = np.concatenate([np.linspace(on - onset, y['n0'], onset, endpoint=False), np.linspace(y['n0'], y['h'], pr, endpoint=False)])
            wander = np.cumsum(r.normal(0, .5, stay))
            wander = 3.0 * np.sin(np.linspace(0, stay / 34, stay) + r.uniform(0, 6)) + np.clip(wander - np.linspace(0, wander[-1], stay), -3, 3)
            w = np.concatenate([w, np.clip(y['h'] + wander, y['n0'], y['n1'] - 1), np.linspace(y['h'], y['n1'], glide, endpoint=False), np.linspace(y['n1'], min(y['n1'] + coda, n - 1), coda, endpoint=False)])
            w = ndimage.gaussian_filter1d(w, 1.2)
            i = np.clip(w.astype(int), 0, n - 2)
            fr = np.clip(w - i, 0, 1)[:, None]
            L = y['L'][i] * (1 - fr) + y['L'][i + 1] * fr
            A = y['A'][i] * (1 - fr) + y['A'][i + 1] * fr
            V = y['V'][i]
            s0 = f_on - onset
            m = min(w.size, F - s0)
            if s0 < 0 or m <= 4:
                continue
            # level: vowels are evened out, consonants keep their distance to the vowel
            lev = y['e'][i] - y['e'][y['h']]
            body = np.zeros(m)
            body[:] = np.minimum(lev[:m], 2)
            core = slice(onset, min(onset + pr + stay + glide, m))
            body[core] *= .35
            u = np.clip((np.arange(m) - onset) / max(total, 1), 0, 1)
            shape = -2.5 * np.exp(-u * 9) + 1.2 * np.sin(np.pi * u) - (.6 if joined else 2.6) * np.clip((u - .82) / .18, 0, 1)
            gdb = body + shape + 22 * (vel - .6) + r.normal(0, .6) - 10 * np.log10(np.exp(y['L'][y['h']]).mean())
            xf = 7
            win = np.ones(m)
            win[:xf] = np.linspace(0, 1, xf + 1)[1:]
            win[-xf:] = np.linspace(1, 0, xf + 1)[:-1]
            sl = slice(s0, s0 + m)
            LL[sl] = np.where(W[sl, None] > 0, (LL[sl] * (1 - win[:, None]) + (L[:m] + gdb[:, None] * np.log(10) / 10) * win[:, None]), L[:m] + gdb[:, None] * np.log(10) / 10 + np.log(win[:, None] ** 2 + 1e-6))
            AA[sl] = np.clip(A[:m], .001, .999)
            W[sl] = np.maximum(W[sl], win)
            fade_out = np.log(np.linspace(1, 0, xf + 1)[:-1] ** 2 + 1e-5)
            if s0 + m < F and not joined:
                LL[s0 + m - xf:s0 + m] += fade_out[:, None]
            # pitch
            for ni, (nt0, nd, p, _, _) in enumerate(g):
                a = s0 if ni == 0 else int((nt0 + s.late) * 1000 / FP)
                b = s0 + m if ni == len(g) - 1 else int((g[ni + 1][0] + s.late) * 1000 / FP)
                a, b = max(a, 0), min(b, F)
                if b <= a:
                    continue
                k = np.arange(b - a) * FP / 1000
                c = np.full(b - a, p * 100. + s.det)
                if prev is not None and abs(prev - p) < 13 and nt0 - last < .25:
                    d = (prev - p) * 100
                    c += d * (1 / (1 + np.exp((k - (.03 if ni else onset * FP / 1000 * .8)) / .016)))
                else:
                    c -= r.uniform(20, 70) * np.exp(-k / .05)
                grow = np.clip((k - .28) / .45, 0, 1)
                c += grow * s.vd * np.sin(2 * np.pi * s.vr * k + r.uniform(0, 1.5) + .4 * np.sin(k * 1.7))
                c += ndimage.gaussian_filter1d(r.normal(0, 1, b - a), 14) * 22 + ndimage.gaussian_filter1d(r.normal(0, 1, b - a), 3) * 5
                f0[a:b] = 440 * 2 ** ((c / 100 - 69) / 12)
                prev, last = p, nt0 + nd
            vv = np.zeros(m, bool)
            vv[:] = V[:m]
            f0[sl] = np.where(vv, f0[sl], 0)
            # unvoiced frames keep their hiss but not the rumble of a closed mouth (it would turn into thuds)
            lowcut = np.clip(np.log2(np.maximum(np.linspace(0, R / 2, nb), 20) / 420), -3, 0) * 9 * np.log(10) / 10 * 1.4
            LL[sl] += np.where(vv[:, None], 0, lowcut[None] - .55)
        if s.shift != 1:                                               # vocal tract length
            ax = np.arange(nb)
            src = np.clip(ax / s.shift, 0, nb - 1)
            j = np.clip(src.astype(int), 0, nb - 2)
            q = src - j
            LL = LL[:, j] * (1 - q) + LL[:, j + 1] * q
        fq = np.linspace(0, R / 2, nb)
        LL = LL + (tilt * np.log2(np.maximum(fq, 200) / 500) * np.log(10) / 10)[None]
        AA = np.clip(AA + s.air * (fq / R * 2)[None], .001, .999)
        y = pw.synthesize(f0.copy(order='C'), np.exp(LL).copy(order='C'), AA.copy(order='C'), R, FP)
        return y


def section(notes, seconds, speakers, seed=0, pan=(-.3, .3), depth=0., **kw):
    """Several singers on one line -> stereo at 44.1 kHz."""
    out = np.zeros((2, int(seconds * SR)))
    r = np.random.default_rng(seed)
    for i, sp in enumerate(speakers):
        k = dict(kw)
        tilt = k.pop('tilt', 0.)
        y = Singer(sp, seed * 100 + i, **k).sing(notes, seconds, tilt)
        y = signal.resample_poly(y, 2, 1)
        y = y / (np.sqrt((y ** 2).mean()) + 1e-9) * .05 * dsp.db(r.normal(0, 1.2))
        p = np.interp(i, [0, max(len(speakers) - 1, 1)], pan)
        dsp.add(out, dsp.pan(y, float(p)), r.uniform(0, .004))
    return out


def gender():
    """Median pitch of each reader, measured once."""
    f = CACHE / 'vctk_pitch.json'
    if f.exists():
        return json.loads(f.read_text())
    out = {}
    for s in ENGLISH:
        x = speak('ɹaʊnd', s)
        f0, _ = pw.harvest(x, R)
        out[s] = float(np.median(f0[f0 > 0]))
    f.write_text(json.dumps(out))
    return out
