"""Passers-by. Short British lines (Kokoro-82M voices, Apache-2.0) placed out of doors, each checked with speech recognition."""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from scipy import signal
from lib import dsp
from lib.paths import SR, TTS, OUT

VOICES = {'bf_alice': 20, 'bf_emma': 21, 'bf_isabella': 22, 'bf_lily': 23, 'bm_daniel': 24, 'bm_fable': 25, 'bm_george': 26, 'bm_lewis': 27}
# id, voice, speed, text
LINES = [
    ('angels', 'bf_emma', .98, "Oh, look at the angels!"),
    ('mulled_wine', 'bm_george', 1.04, "Shall we get a mulled wine?"),
    ('hot_chocolate', 'bf_isabella', 1.04, "One hot chocolate, please."),
    ('beautiful', 'bf_lily', .95, "Oh, isn't it beautiful?"),
    ('snowing', 'bf_alice', .98, "Look, it's snowing!"),
    ('photo', 'bm_daniel', 1.05, "Go on, stand there, I'll take a photo."),
    ('happy_christmas', 'bm_lewis', 1.0, "Happy Christmas, mate!"),
    ('merry_christmas', 'bf_emma', 1.0, "Merry Christmas!"),
    ('same_to_you', 'bf_lily', 1.03, "Merry Christmas! And to you!"),
    ('freezing', 'bf_isabella', 1.05, "My hands are absolutely freezing."),
    ('lights', 'bm_fable', .98, "I never get tired of these lights."),
    ('choir', 'bf_alice', 1.0, "Listen, they're singing."),
    ('mince_pie', 'bm_george', 1.05, "Go on then, one more mince pie."),
    ('gran', 'bf_lily', 1.05, "Gran's going to love this."),
    ('hold_hand', 'bf_emma', .98, "Come here, give me your hand."),
    ('tree', 'bm_daniel', 1.0, "Wow. Look at the size of that tree!"),
    ('chestnuts', 'bm_lewis', 1.02, "Can you smell the roasted chestnuts?"),
    ('last_present', 'bf_isabella', 1.06, "Right, that's the last present. I promise."),
    ('walk_home', 'bm_fable', .97, "Shall we walk? It's such a lovely night."),
    ('bus', 'bf_alice', 1.06, "Quick, that's our bus!"),
    ('every_year', 'bm_george', .96, "We come here every year, you know."),
    ('scarf', 'bf_lily', 1.02, "Here, have my scarf."),
    ('wish', 'bf_emma', .94, "I wish we could stay a bit longer."),
    ('window', 'bf_isabella', 1.0, "Oh, come and see this window!"),
    ('warm_up', 'bm_daniel', 1.03, "Let's find somewhere warm for a cup of tea."),
    ('romantic', 'bm_lewis', .97, "You look lovely tonight."),
    ('cheers', 'bm_fable', 1.04, "Cheers, everyone. Happy Christmas!"),
    ('bus_here', 'bf_alice', 1.0, "Hurry up, the bus is here!"),
    ('gran_love', 'bf_lily', 1.0, "Oh, my gran would love this."),
    ('hear_choir', 'bm_fable', .98, "Listen. Can you hear the choir?"),
    ('presents_done', 'bm_daniel', 1.02, "Right, that's all the presents done."),
    ('darling', 'bm_george', .96, "Merry Christmas, darling."),
    ('london', 'bf_alice', .95, "London at Christmas. There's nothing like it."),
]
SKIP = {'bus', 'last_present', 'merry_christmas', 'choir', 'gran'}           # lines that did not come out clearly enough
_T = {}


def tts(text, voice, speed=1.):
    import sherpa_onnx
    if 't' not in _T:
        k = str(TTS / 'kokoro-multi-lang-v1_0') + '/'
        _T['t'] = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
            kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(model=k + 'model.onnx', voices=k + 'voices.bin', tokens=k + 'tokens.txt', data_dir=k + 'espeak-ng-data', dict_dir=k + 'dict', lexicon=k + 'lexicon-gb-en.txt', lang='en-gb'), num_threads=1)))
    a = _T['t'].generate(text, sid=VOICES[voice], speed=speed)
    x = np.array(a.samples, np.float64)
    g = np.gcd(a.sample_rate, SR)
    return signal.resample_poly(x, SR // g, a.sample_rate // g)


def asr(x):
    import glob
    import sherpa_onnx
    if 'a' not in _T:
        w = str(TTS) + '/sherpa-onnx-whisper-base.en/base.en-'
        _T['a'] = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=w + 'encoder.int8.onnx', decoder=w + 'decoder.int8.onnx', tokens=w + 'tokens.txt', num_threads=1)
    y = signal.resample_poly(np.pad(np.atleast_2d(x).mean(0), (3000, 12000)), 160, 441)
    s = _T['a'].create_stream()
    s.accept_waveform(16000, y.astype(np.float32))
    _T['a'].decode_stream(s)
    return s.result.text.strip()


def words(t):
    return re.sub(r"[^a-z ]", '', t.lower().replace("'", '').replace('-', ' ')).split()


def wer(ref, hyp):
    a, b = words(ref), words(hyp)
    d = np.arange(len(b) + 1)
    for i, x in enumerate(a):
        p, d = d, np.empty(len(b) + 1, int)
        d[0] = i + 1
        for j, y in enumerate(b):
            d[j + 1] = min(p[j] + (x != y), p[j + 1] + 1, d[j] + 1)
    return d[-1] / max(len(a), 1)


def trim(x, thr=-45):
    e = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, 'same'))
    on = np.nonzero(e > e.max() * dsp.db(thr))[0]
    return x[max(on[0] - 300, 0):on[-1] + 1500]


def outdoors(x, dist=.3, seed=0):
    """Closeness off, street air on: proximity and studio sheen removed, wall echoes and a trace of diffuse tail added."""
    x = dsp.eq(x, ('hp', 170, .7), ('pk', 240, .8, -3), ('pk', 2600, .8, 1.5), ('hs', 6500, .7, -3 - 6 * dist))
    x = dsp.compress(x[None], thr=-24, ratio=2, att=.01, rel=.12)[0]
    y = dsp.reverb(x[None], 'street', .10 + .22 * dist).mean(0)
    return y


def main():
    rep = []
    want = sys.argv[1:]
    for i, (k, v, sp, text) in enumerate(LINES):
        if k in SKIP or (want and k not in want):
            continue
        x = trim(tts(text, v, sp))
        h = asr(x)
        y = outdoors(x, [.15, .35, .25, .45][i % 4], i)
        y = dsp.fade(y[None], .01, .15)
        y = dsp.limit(dsp.norm(y, -20), -3)
        rep.append((k, v, round(y.shape[1] / SR, 2), round(wer(text, h), 2), round(wer(text, asr(y)), 2), h))
        dsp.save(OUT / f'voice_{k}.wav', y)
        print(rep[-1], flush=True)


if __name__ == '__main__':
    main()
