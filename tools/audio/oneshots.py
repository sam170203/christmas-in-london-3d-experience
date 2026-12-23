"""Single sounds: steps, bells, doors, cups, camera, interface."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from lib import dsp, kit
from lib.found import CIV, CC, RPG, IMPACT, RUB, HOUSE, BLANKET, mono, rate, onset, mix, seam
from lib.paths import SR, OUT
from bells import bell, tower

done = {}


def put(name, x, peak=-3., lufs=None, tail=.03, head=.002):
    x = np.atleast_2d(x)
    if x.shape[0] == 2:
        x = x.mean(0, keepdims=True)
    e = np.convolve(np.abs(x[0]), np.ones(220) / 220, 'same')
    last = np.nonzero(e > e.max() * dsp.db(-52))[0][-1]
    x = x[:, :min(last + int(.02 * SR), x.shape[1])]
    x = dsp.fade(x, head, min(tail, x.shape[1] / SR / 2))
    if lufs is not None:
        k = x if x.shape[1] > .5 * SR else np.tile(x, (1, int(np.ceil(.5 * SR / x.shape[1]))))
        x = dsp.limit(x * dsp.db(lufs - dsp.lufs(k)), peak)
    else:
        x = x * dsp.db(peak) / np.abs(x).max()
    dsp.save(OUT / f'{name}.wav', x)
    done[name] = round(x.shape[1] / SR, 2)


def steps():
    r = np.random.default_rng(5)
    heel = [onset(mono(RPG / f'footstep0{i}.ogg')) for i in range(10)]
    wet = [onset(mono(RUB / f'sfx100v2_footstep_wet_0{i}.ogg'), .01) for i in (1, 2, 3)]
    grit = [onset(mono(RUB / f'sfx100v2_footstep_0{i}.ogg'), .01) for i in (1, 2)] + [onset(mono(RUB / f'sfx100v2_stones_0{i}.ogg')) for i in (1, 2, 3)]
    conc = [mono(IMPACT / f'footstep_concrete_00{i}.ogg') for i in range(5)]
    air = lambda x, w: dsp.reverb(np.pad(x, (0, int(.12 * SR)))[None], 'street', w).mean(0)
    order = [0, 1, 7, 8, 2, 3, 5, 6]
    for i in range(8):
        h = rate(heel[order[i]], r.uniform(.90, 1.04))
        w = rate(wet[i % 3], r.uniform(.9, 1.2))[:int(.26 * SR)]
        w = dsp.eq(w * np.hanning(2 * len(w))[len(w) // 3:][:len(w)] if False else w, ('hp', 700), ('hs', 7000, .7, -5))
        c = rate(conc[i % 5], r.uniform(.8, .95))
        x = mix((h, 0, 0), (w, r.uniform(-19, -14), r.uniform(.005, .03)), (c, -9, 0))
        x = dsp.eq(x, ('hp', 70), ('pk', 180, 1, -2), ('hs', 5500, .7, -4))
        put(f'step_stone_{i + 1}', air(x, .07), lufs=-24, peak=-4)
    for i in range(8):
        h = rate(heel[order[(i * 3 + 1) % 8]], r.uniform(.78, .90))
        g = rate(grit[i % 5], r.uniform(.85, 1.1))[:int(.3 * SR)]
        c = rate(conc[(i + 2) % 5], r.uniform(.62, .75))
        x = mix((h, 0, 0), (dsp.eq(g, ('hp', 500), ('hs', 6000, .7, -6)), r.uniform(-17, -12), r.uniform(.02, .06)), (c, -6, r.uniform(0, .012)), (rate(conc[i % 5], 1.0), -13, r.uniform(.07, .12)))
        x = dsp.eq(x, ('hp', 65), ('pk', 750, 1, 2), ('hs', 5000, .7, -5))
        put(f'step_cobble_{i + 1}', air(x, .10), lufs=-24, peak=-4)
    wood = [onset(mono(RUB / f'sfx100v2_footstep_wood_0{i}.ogg')) for i in (3, 4, 1, 3)]
    kw = [mono(IMPACT / f'footstep_wood_00{i}.ogg') for i in range(5)]
    for i in range(4):
        x = mix((rate(wood[i], (1., .97, 1.05, .92)[i]), 0, 0), (rate(kw[i], .9), -5, .002), (heel[order[i]], -15, 0))
        put(f'step_wood_{i + 1}', air(dsp.eq(x, ('hp', 60), ('pk', 110, 1, -3), ('hs', 6000, .7, -3)), .05), lufs=-24, peak=-4)


def street():
    ding = onset(mono(CIV / 'fx-stopbell-2.opus'))
    ding = dsp.eq(ding, ('hs', 6000, .7, -4))
    put('bus_bell', mix((ding[:int(1.6 * SR)], -1.5, 0), (rate(ding, 1.003), 0, .27)), -5, tail=.3)
    h = mono(CIV / 'horn-3.opus', .02, 1.05)
    toot = lambda a, b: dsp.fade(h[int(a * SR):int(b * SR)][None], .006, .035)[0]
    x = mix((toot(.1, .24), 0, 0), (toot(.3, .62), 0, .24))
    put('taxi_horn', dsp.reverb(np.pad(rate(x, .97), (0, SR // 2))[None], 'street', .16), -5, tail=.2)
    latch, slam, thud = onset(mono(RPG / 'metalLatch.ogg')), onset(mono(RPG / 'doorClose_4.ogg')), mono(IMPACT / 'impactSoft_heavy_001.ogg')
    x = mix((dsp.eq(latch, ('hs', 5000, .7, -6)), -15, 0), (dsp.eq(rate(slam, .85), ('lp', 3000)), 0, .05), (rate(thud, .72), 1, .05), (dsp.eq(latch, ('lp', 5000)), -17, .10))
    put('car_door', dsp.reverb(np.pad(x, (0, SR // 3))[None], 'street', .09), -4, tail=.1)
    # brakes: two sliding, trembling tones under breathy friction
    r = np.random.default_rng(3)
    n = int(1.7 * SR)
    t = np.arange(n) / SR
    f = 2150 - 260 * t / 1.7 + 14 * np.sin(2 * np.pi * 7 * t) + 25 * dsp.smooth_random(n, 9, 3)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.interp(t, (0, .18, .7, 1.35, 1.7), (0, .6, 1, .55, 0)) * (1 + .3 * dsp.smooth_random(n, 14, 4))
    x = (np.sin(ph) + .35 * np.sin(1.504 * ph + 1) + .18 * np.sin(2.01 * ph)) * env * .5 + dsp.eq(r.standard_normal(n), ('bp', 2300, 1.6)) * env * .22 + dsp.eq(r.standard_normal(n), ('bp', 500, .5)) * env * .16
    put('brake_squeal_1', dsp.reverb(np.pad(x, (0, SR // 2))[None], 'street', .25), -9, tail=.3)
    put('brake_squeal_2', dsp.reverb(np.pad(rate(x[int(.35 * SR):], 1.13), (0, SR // 2))[None], 'street', .3), -11, tail=.3, head=.12)
    a = mono(CIV / 'fx-hiss.opus', .38)
    put('air_hiss_1', dsp.eq(a[:int(1.1 * SR)] * np.exp(-np.arange(int(1.1 * SR)) / (.32 * SR)), ('hs', 6000, .7, -5)), -8, tail=.2)
    put('air_hiss_2', dsp.eq(mono(CIV / 'fx-hiss-2.opus'), ('hp', 120), ('hs', 7000, .7, -3)), -7, tail=.2)
    put('shop_bell', mono(CIV / 'shop-bell.opus'), -8, tail=.3)
    put('boat_horn', dsp.reverb(dsp.eq(np.pad(rate(mono(CIV / 'boat-horn-2.opus'), .9), (0, 2 * SR)), ('hs', 1500, .7, -8))[None], 'church', .5), -5, tail=1)
    put('applause', dsp.eq(mono(CIV / 'applause-2.opus'), ('hs', 6000, .7, -3)), -8, tail=1.5)


def towers():
    x = mono(CIV / 'bell-peal.opus')
    x = dsp.fade(dsp.eq(x, ('hp', 100), ('hs', 3000, .7, -4))[None], .6, 4)
    put('church_bells_1', dsp.reverb(np.pad(x, ((0, 0), (0, 2 * SR))), 'church', .18), -4, tail=1.5, head=.3)
    # rounds and a call change on eight bells, rung the English way: the bells are struck in turn, with a breath at each handstroke lead
    y = np.zeros((2, int(24 * SR)))
    f0 = 311.1
    sc = [1, 9 / 8, 5 / 4, 4 / 3, 3 / 2, 5 / 3, 15 / 8, 2][::-1]
    rows = [[0, 1, 2, 3, 4, 5, 6, 7], [0, 1, 2, 3, 4, 5, 6, 7], [1, 0, 3, 2, 5, 4, 6, 7], [1, 3, 0, 5, 2, 4, 6, 7], [3, 1, 5, 0, 4, 2, 6, 7], [3, 5, 1, 4, 0, 2, 6, 7], [0, 1, 2, 3, 4, 5, 6, 7]]
    ring = [bell(f0 * q, 6, 50 + i, .6, 1.0) for i, q in enumerate(sc)]
    r = np.random.default_rng(8)
    t = .2
    for k, row in enumerate(rows):
        for b in row:
            dsp.add(y, ring[b], t + r.normal(0, .012), .5 * (1 + r.normal(0, .06)))
            t += .272
        t += .27 if k % 2 else 0
    put('church_bells_2', tower(y, .7), -4, tail=4)
    c = mono(CIV / 'big-ben.opus')
    put('clock_quarter', dsp.reverb(np.pad(dsp.eq(c, ('hp', 90), ('hs', 3500, .7, -4))[None], ((0, 0), (0, SR))), 'street', .2), -4, tail=2)
    put('clock_hour', tower(np.pad(bell(166.5, 11, 77, .55, 1.7), ((0, 0), (0, SR))), .5), -3, tail=3)


def small():
    H, S = HOUSE / 'Kitchen', HOUSE / 'Paper & Stationery'
    put('cup_clink_1', dsp.eq(onset(mono(H / 'Kitchen_12.wav'), .02), ('hp', 180), ('hs', 8000, .7, -3)), -9)
    put('cup_clink_2', dsp.eq(onset(mono(H / 'Kitchen_10.wav'), .02), ('hp', 180), ('hs', 8000, .7, -3)), -9)
    put('cup_clink_3', dsp.eq(onset(mono(H / 'Kitchen_05.wav'), .02), ('hp', 150)), -10)
    put('camera_1', mono(CIV / 'camera-shutter-2.opus'), -8)
    put('camera_2', dsp.eq(onset(mono(HOUSE / 'Camera/Camera_02.wav'), .01), ('hp', 160)), -9)
    put('ui_tick_1', dsp.eq(onset(mono(S / 'Stationery_24.wav'))[:int(.09 * SR)], ('hp', 220), ('lp', 5200)), -14)
    put('ui_tick_2', dsp.eq(rate(onset(mono(S / 'Stationery_24.wav')), 1.1)[:int(.08 * SR)], ('hp', 240), ('lp', 4800)), -15)
    for i, k in enumerate((10, 42, 39)):
        put(f'ui_paper_{i + 1}', dsp.eq(mono(S / f'Stationery_{k}.wav'), ('hp', 200), ('hs', 7000, .7, -4)), -13)
    put('ui_open', dsp.eq(onset(mono(RPG / 'bookFlip2.ogg'), .02), ('hp', 150), ('hs', 6000, .7, -4)), -12)
    put('ui_close', dsp.eq(onset(mono(RPG / 'bookPlace2.ogg'), .01), ('hp', 120), ('hs', 5000, .7, -4)), -14)
    # discovery: a rising ripple of music box and handbell, Dmaj9, left open
    x = np.zeros((2, int(4.5 * SR)))
    for i, p in enumerate((74, 78, 81, 85, 88)):
        dsp.add(x, kit.tine(p, .5 + .04 * i, p, 3.2), .05 + i * .085, .8)
    dsp.add(x, kit.handbell(86, .45, 4, 4.), .05 + 5 * .085, .9)
    dsp.add(x, kit.handbell(74, .35, 5, 4.), .05, .5)
    put('discover', dsp.reverb(x, 'hall', .3), -8, tail=1.2)
    b, one = np.zeros((2, int(3.2 * SR))), kit.hits("sleigh")
    r = np.random.default_rng(12)
    for i in range(9):
        dsp.add(b, one.hit(.65 if i % 2 == 0 else .45), .02 + i * .235 + r.normal(0, .008), .8 if i % 2 else 1)
    put('sleigh_bells', dsp.reverb(b, 'street', .15), -6, tail=.4)


def brazier():
    """Chestnuts over coals: a real fire, close, with skins splitting and a shaken pan."""
    r = np.random.default_rng(21)
    f = np.atleast_2d(dsp.load(BLANKET / 'fireplace.ogg'))
    n = int(23 * SR)
    x = dsp.norm(dsp.eq(f[:, :n], ('hp', 140), ('hs', 7000, .7, -3)).mean(0, keepdims=True), -24)[0]
    for _ in range(26):                                                # little pops
        k = int(r.uniform(.004, .02) * SR)
        q = np.arange(5 * k)
        p = (dsp.eq(r.standard_normal(len(q)), ('bp', r.uniform(900, 3500), 1.5)) * np.exp(-q / k)) * r.lognormal(-1.9, .5)
        i = int(r.integers(n - len(q)))
        x[i:i + len(q)] += p
    pan = [onset(mono(RPG / f'metalPot{i}.ogg'), .01) for i in (1, 2, 3)]
    for t in (4.1, 4.42, 4.7, 5.05, 15.6, 15.95, 16.2):
        p = dsp.eq(rate(pan[int(r.integers(3))], r.uniform(.9, 1.15)), ('hp', 400), ('hs', 4500, .7, -8))
        i = int(t * SR)
        x[i:i + len(p)] += p / np.abs(p).max() * r.uniform(.03, .06)
    dsp.save(OUT / 'chestnuts.wav', dsp.limit(dsp.norm(x[None], -22), -3))


if __name__ == '__main__':
    for f in (steps, street, towers, small, brazier):
        f()
    print(done)
