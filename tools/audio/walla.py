"""Raw material for crowds: about 150 short, ordinary remarks by some forty British speakers (Piper, VCTK voices), cached as one file."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from scipy import signal
from lib.paths import SR, CACHE

SPK = 'p225 p226 p227 p228 p229 p230 p231 p232 p233 p236 p239 p240 p243 p244 p250 p254 p256 p257 p258 p259 p267 p268 p269 p270 p273 p274 p276 p277 p278 p279 p282 p286 p287'.split()
SAY = """No, honestly, it's just round the corner.|Did you book a table, or shall we just try our luck?|She said she'd meet us by the fountain at half past six.|I told him, you can't wear trainers to that.|Oh, that's lovely. Is it wool?
And then he turned round and said, well, that's Christmas for you.|Mind the puddle.|What time's the last train, do you know?|I've still got to get something for my mum.|It was absolutely packed in there.
Yeah, yeah, no, I know what you mean.|We went last year with the kids and they loved it.|Hang on, let me just check my phone.|Is that the one with the big windows?|I could murder a cup of tea.
Oh my goodness, look at the queue.|Let's go down this way, it's quieter.|How much was that in the end?|He's never on time, is he?|That smells amazing. What is it?
Sorry, excuse me.|Ooh, it's cold tonight.|Do you remember when we came here with your sister?|They had them in red, but not in my size.|Right, who wants chips?
We should do this every year.|I think it was the blue one she liked.|Come on, keep up, you two.|It's only ten minutes if we walk.|Well, I thought it was brilliant.
You've got sugar all over your coat.|Shall we stop for a drink first?|No, I haven't wrapped a single thing yet.|I can't believe how pretty it all is.|That's what I said to him.
Are you warm enough?|The office party was, well, it was an office party.|Honestly, best sausage roll in London.|Can you take one of us together?|There's a carol service at six, I think.
Don't lose your gloves again.|I said I'd bring the pudding.|She's flying home on the twenty third.|Look, up there, above the shops.|Two of the big ones, please, and a hot chocolate.
Oh, thank you, that's very kind.|You go left and I'll wait by the door.|It feels like proper Christmas now.|My feet are killing me.|Is it always this busy?""".replace('\n', '|').split('|')


def lines():
    f = CACHE / 'walla.npz'
    if not f.exists():
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        from phonemizer import phonemize
        from lib import choir
        ph = phonemize(SAY, language='en-gb', backend='espeak', with_stress=True, preserve_punctuation=True, strip=True)
        ok = choir._model()[1]['phoneme_id_map']
        r = np.random.default_rng(4)
        out = {}
        for i in range(3 * len(SAY)):
            s = SPK[(i * 7 + i // len(SPK)) % len(SPK)]
            x = choir.speak(''.join(c for c in ph[i % len(SAY)] if c in ok), s, round(float(r.uniform(1.08, 1.35)), 2), .75)
            x = signal.resample_poly(x, 2, 1)
            out[f'{i:03d}_{s}'] = (x / np.sqrt((x ** 2).mean()) * .1).astype(np.float32)
        np.savez(f, **out)
    z = np.load(f)
    return [z[k].astype(np.float64) for k in z.files]


if __name__ == '__main__':
    q = lines()
    print(len(q), 'lines', round(sum(map(len, q)) / SR), 's')
