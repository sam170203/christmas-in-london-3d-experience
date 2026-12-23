"""Finished WAVs -> public/audio/*.mp3 + manifest.json. Encodes only what is new; leaves out what has not been rendered.

    python encode.py            everything
    python encode.py --force    encode again even if the mp3 is newer than the wav
"""
import json
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import dsp
from lib.paths import OUT, PUBLIC, SR
from voices import LINES, SKIP

MUSIC = dict(
    jazz=[('jazz_jingle_bells', 'Jingle Bells', 'James Pierpont, 1857'), ('jazz_god_rest', 'God Rest You Merry, Gentlemen', 'English traditional'),
          ('jazz_three_kings', 'We Three Kings', 'John Henry Hopkins Jr., 1857'), ('jazz_christmas_tree', 'O Christmas Tree', 'German traditional')],
    peaceful=[('peaceful_bleak_midwinter', 'In the Bleak Midwinter', 'Gustav Holst, 1906'), ('peaceful_coventry_carol', 'Coventry Carol', 'English, 16th century'),
              ('peaceful_o_holy_night', 'O Holy Night', 'Adolphe Adam, 1847'), ('peaceful_greensleeves', 'Greensleeves', 'English, 16th century')],
    orchestral=[('orch_carol_of_the_bells', 'Carol of the Bells', 'Mykola Leontovych, 1916'), ('orch_o_come_all_ye_faithful', 'O Come, All Ye Faithful', 'attr. John Francis Wade, 18th century'),
                ('orch_hark_the_herald', 'Hark! The Herald Angels Sing', 'Felix Mendelssohn, 1840'), ('orch_holly_and_ivy', 'The Holly and the Ivy', 'English traditional')])
WISH = ('wish_silent_night', 'Silent Night', 'Franz Xaver Gruber, 1818')
# street musicians: a complete performance, a pause, then again
LIVE = dict(carol_choir=1., busker_violin=.9, busker_sax=.9, carousel_organ=.85, handbells=.9, brass_band=1.)
BEDS = dict(amb_city=.9, amb_street_busy=.9, amb_crowd=.9, amb_market=.9, amb_cafe=.9, amb_river=.9, amb_wind=.8, amb_snow_hush=.7, chestnuts=.9)
FOLD = 3.                                                             # seconds of overlap when a bed is looped in the browser
SHOTS = dict(step_stone=.85, step_cobble=.9, step_wood=.8, bus_bell=.5, taxi_horn=.4, car_door=.6, brake_squeal=.35, air_hiss=.4, shop_bell=.4, boat_horn=.45, applause=.5,
             church_bells=.6, clock_quarter=.7, clock_hour=.7, cup_clink=.45, camera=.55, ui_tick=.6, ui_paper=.6, ui_open=.6, ui_close=.6, discover=.55, sleigh_bells=.5)
# idle and drive loops with the tape speeds that stand for the bottom and the top of the engine's range
ENGINES = dict(bus=dict(idle='bus_idle', drive='bus_drive', idleRate=[1., 1.55], driveRate=[.62, 1.32], gain=.9),
               cab=dict(idle='cab_idle', drive='cab_drive', idleRate=[1., 1.6], driveRate=[.6, 1.5], gain=.75),
               car=dict(idle='car_idle', drive='car_drive', idleRate=[1., 1.6], driveRate=[.52, 1.5], gain=.7))

made = set()


def mp3(name, folder, *opts):
    src, dst = OUT / f'{name}.wav', PUBLIC / folder / f'{name}.mp3'
    made.add(dst)
    if '--force' in sys.argv or not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-threads', '1', '-i', str(src), '-map_metadata', '-1', '-c:a', 'libmp3lame', *opts, '-ar', str(SR), str(dst)], check=True)
    return f'{folder}/{name}.mp3'


def wav(name):
    p = OUT / f'{name}.wav'
    return dsp.load(p) if p.exists() else None


def main():
    missing = []
    m = dict(version=1, music={}, wish=None, loops={}, shots={}, voices=[], engines={})

    def track(id, title, composer):
        x = wav(id)
        if x is None:
            missing.append(id)
            return None
        return dict(id=id, file=mp3(id, 'music', '-q:a', '5', '-cutoff', '17000'), title=title, composer=composer, seconds=round(x.shape[1] / SR, 3), lufs=round(float(dsp.lufs(x)), 1))
    for k, v in MUSIC.items():
        m['music'][k] = [t for t in (track(*q) for q in v) if t]
    m['wish'] = track(*WISH)

    def loop(id, gain, rule, ch, *opts, **kw):
        x = wav(id)
        if x is None:
            missing.append(id)
            return
        m['loops'][id] = dict(file=mp3(id, 'loops', '-ac', str(ch), *opts), seconds=round(x.shape[1] / SR, 4), channels=ch, gain=gain, loop=rule, **kw)
    for id, g in LIVE.items():
        loop(id, g, dict(mode='repeat', gap=[2.5, 7]), 1, '-b:a', '72k', '-cutoff', '15500', musical=True)
    for id, g in BEDS.items():
        loop(id, g, dict(mode='overlap', overlap=2. if id == 'chestnuts' else FOLD, curve='power'), 1 if id == 'chestnuts' else 2, '-b:a', '72k' if id == 'chestnuts' else '96k')
    per = json.loads((OUT / 'vehicles.json').read_text())
    for id, w in per.items():
        loop(id, 1., dict(mode='periodic', **w), 1, '-b:a', '96k')
    m['engines'] = {k: v for k, v in ENGINES.items() if v['idle'] in m['loops'] and v['drive'] in m['loops']}

    for id, g in SHOTS.items():
        fs = sorted(p.stem for p in OUT.glob(f'{id}*.wav') if re.fullmatch(re.escape(id) + r'(_\d+)?', p.stem))
        if not fs:
            missing.append(id)
            continue
        m['shots'][id] = dict(files=[mp3(f, 'shots', '-ac', '1', '-b:a', '80k') for f in fs], gain=g)
    for k, _, _, text in LINES:
        if k in SKIP:
            continue
        x = wav(f'voice_{k}')
        if x is None:
            missing.append(f'voice_{k}')
            continue
        m['voices'].append(dict(file=mp3(f'voice_{k}', 'voices', '-ac', '1', '-b:a', '64k'), seconds=round(x.shape[1] / SR, 2), text=text, gain=.9))
    for p in PUBLIC.rglob('*.mp3'):
        if p not in made:
            p.unlink()
    (PUBLIC / 'manifest.json').write_text(json.dumps(m, indent=1, ensure_ascii=False))
    size = {}
    for p in sorted(PUBLIC.rglob('*.mp3')):
        size[p.parent.name] = size.get(p.parent.name, 0) + p.stat().st_size
    print({k: round(v / 1e6, 2) for k, v in size.items()}, 'total MB', round(sum(size.values()) / 1e6, 2))
    print('not rendered yet:', missing)


if __name__ == '__main__':
    main()
