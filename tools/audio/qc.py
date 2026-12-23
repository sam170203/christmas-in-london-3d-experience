"""Listens to what will be shipped: decodes every mp3 and checks level, clipping, holes, length and the loop seams.

    python qc.py [part of a name ...]     exit code 1 if anything is out of bounds
"""
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from lib import dsp
from lib.found import seam
from lib.paths import PUBLIC, SR


def decode(f, ch):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(PUBLIC / f), '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-'], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).reshape(-1, ch).T.astype(np.float64)


def click(x, at):
    """How much the step and the high band at a splice stand out from the rest of the sound (1 = a typical loud moment)."""
    y = dsp.eq(x, ('hp', 3000))
    e = np.sqrt(np.convolve((y ** 2).mean(0), np.ones(64) / 64, 'same'))
    d = np.abs(np.diff(x, axis=1)).max(0)
    w = slice(max(at - 200, 0), at + 200)
    return max(e[w].max() / np.percentile(e, 99.5), d[w].max() / np.percentile(d, 99.9))


def bump(x, at, sec=.4):
    """Change of loudness across a splice, in dB, against the usual change between neighbouring moments."""
    k = int(sec * SR)
    p = dsp.to_db(np.sqrt((x ** 2).mean(0)[:x.shape[1] // k * k].reshape(-1, k).mean(1)) + 1e-9)
    q = lambda a: dsp.to_db(np.sqrt((x[:, max(a, 0):a + k] ** 2).mean()) + 1e-9)
    return abs(q(at) - q(at - k)), np.percentile(np.abs(np.diff(p)), 95)


def main():
    m, want, bad = json.loads((PUBLIC / 'manifest.json').read_text()), sys.argv[1:], []
    pick = lambda n: not want or any(w in n for w in want)

    def base(n, f, ch, sec=None, peak=-.3):
        x = decode(f, ch)
        lu, pk = dsp.lufs(np.tile(x, (1, 3)) if x.shape[1] < SR else x), dsp.true_peak(x)
        note = []
        if pk > peak:
            note.append(f'PEAK {pk:.1f}')
        if sec and abs(x.shape[1] / SR - sec) > .06:
            note.append(f'LENGTH {x.shape[1] / SR:.2f} not {sec:.2f}')
        if np.abs(x.mean(1)).max() > .002:
            note.append('DC')
        return x, lu, pk, note

    def say(n, sec, lu, pk, extra, note):
        print(f'{n:28s} {sec:6.1f}s {lu:6.1f} LUFS  peak {pk:5.1f}  {extra} {"  <-- " + ", ".join(note) if note else ""}', flush=True)
        if note:
            bad.append(n)
    for t in sum(m['music'].values(), []) + [m['wish']]:
        if t and pick(t['id']):
            x, lu, pk, note = base(t['id'], t['file'], 2, t['seconds'])
            k = SR // 2
            e = dsp.to_db(np.sqrt((x ** 2).mean(0)[:x.shape[1] // k * k].reshape(-1, k).mean(1)) + 1e-9)
            hole = int((e[2:-8] < -48).sum())
            if hole:
                note.append(f'{hole / 2:.1f}s of silence')
            if abs(lu + 16) > .8:
                note.append('LOUDNESS')
            say(t['id'], x.shape[1] / SR, lu, pk, f'quiet..loud {np.percentile(e, 10):.0f}..{np.percentile(e, 95):.0f} dB', note)
    for n, d in m['loops'].items():
        if not pick(n):
            continue
        x, lu, pk, note = base(n, d['file'], d['channels'], d['seconds'])
        r, extra = d['loop'], d['loop']['mode']
        if r['mode'] != 'repeat':
            y = seam(x, r['overlap'], r['curve'] == 'power') if r['mode'] == 'overlap' else x[:, int(round(r['start'] * SR)):int(round(r['end'] * SR))]
            two = np.concatenate([y, y], 1)
            c = click(two, y.shape[1])
            b, usual = bump(two, y.shape[1])
            extra += f' seam: click {c:.2f}  step {b:.1f} dB (usual {usual:.1f})'
            if c > 1.6:
                note.append('CLICK')
            if b > max(3., 1.6 * usual):
                note.append('STEP')
        say(n, x.shape[1] / SR, lu, pk, extra, note)
    for n, d in m['shots'].items():
        for f in d['files']:
            if pick(f):
                x, lu, pk, note = base(n, f, 1)
                k = int(.03 * SR)
                e = np.abs(x[0])
                lead = int(np.argmax(e > e.max() * .1)) / SR
                if n.startswith('step') and lead > .06:
                    note.append(f'LATE {lead * 1000:.0f} ms')
                if e[-32:].max() > .02:
                    note.append('CUT OFF')
                say(Path(f).stem, x.shape[1] / SR, lu, pk, f'attack at {lead * 1000:.0f} ms', note)
    for d in m['voices']:
        if pick(d['file']):
            x, lu, pk, note = base(d['file'], d['file'], 1, d['seconds'])
            say(Path(d['file']).stem, x.shape[1] / SR, lu, pk, d['text'], note)
    print('all within bounds' if not bad else f'look at: {bad}')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
