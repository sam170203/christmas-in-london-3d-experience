"""The cast. Every function dresses one body; TINTS are the default slot colours (linear RGB)."""
import numpy as np, sys
import mh, geom, body, garment as G, head as Hd, hair as Hr, legs as Lg
from wear import *
from wear import _neckish
from mh import BI

SH = Hr.sheets()
hexc = lambda h: tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 255 / 12.92 for i in (0, 2, 4))
WOMAN = {'eyes/*-eye-scale-incr': .28, 'eyes/*-eye-height2-incr': .22, 'mouth/mouth-upperlip-volume-incr': .35, 'mouth/mouth-lowerlip-volume-incr': .35, 'mouth/mouth-angles-up': .3, 'nose/nose-scale-horiz-decr': .25,
         'nose/nose-scale-depth-decr': .22, 'chin/chin-width-decr': .30, 'head/head-oval': .3, 'eyebrows/eyebrows-trans-up': .25}
MAN = {'mouth/mouth-angles-up': .25, 'eyes/*-eye-scale-incr': .12, 'eyes/*-eye-height2-incr': .2}
KID = {'eyes/*-eye-scale-incr': .2, 'mouth/mouth-angles-up': .35, 'mouth/mouth-scale-horiz-incr': .1}
SMILE = {'mouth-corner-puller': .28}
mix = lambda *d: {k: v for x in d for k, v in x.items()}


HAIRLINE = lambda b: Hd.scalp_mask(b) * (b[:, 1] > 7.75) * (b[:, 2] > .1) * (.35 + ss(b[:, 2], .6, 1.1))


class Char:
    def __init__(s, id, arch, macros, details, seed, tints, label, props=(), expr=None, scale=1.):
        s.id, s.arch, s.seed, s.label, s.props, s.scale = id, arch, seed, label, props, scale; s.P = []
        s.tints = {COAT: (1, 1, 1), SCARF: (1, 1, 1), TROUSERS: (1, 1, 1), HAIR: (.05, .03, .02), SKINT: (1, 1, 1)}; s.tints.update(tints)
        s.v = body.person(arch, macros, details, expr); s.cx = Ctx(arch, s.v, seed); s.fr, s.k = s.cx.fr, s.cx.k; s.chest = s.fr.H[BI['Chest']][1]

    def add(s, x): s.P += x if isinstance(x, list) else [x]; return x

    # ------------------------------------------------ outfits
    def wool(s, hem, belt_y=None, squeeze=.018, vt=None, ease=.024, flute=.018, flare=.05, dbl=False, lap=.085, buttons=4, pockets=True, notchless=False, collar_=True, shirt=(.05, .05, .055), bcol=(.04, .03, .025), belt_kw=None, layer=MELTON, col=None, tris=(2200, 620, 165), slot=COAT, metal=False, vent=True, sleeve=2.06, cuff=None, wrinkle=1.045, yoke=False, lum=None, up=0., cf=None, tile=1., belt_col=None):
        cx, fr, k = s.cx, s.fr, s.k; vt = s.chest + .09 * k if vt is None else vt
        U = G.upper(fr, s.v, cx.sdf, hem=hem, sleeve=sleeve, belt=None if belt_y is None else (belt_y, .03, squeeze), ease=ease, flute=flute, flare=flare, seed=s.seed, wrinkle=wrinkle)
        S = Surface(U.v, U.f, U.W, cx, arm=U.arm); s.U, s.S = U, S; ov = (.085 if dbl else .045) * k
        pk = [(50, fr.hip[1] + .035 * k, .075 * k, .022 * k, .22)] if pockets else None
        s.add(coat_part(cx, U, coat_shade(cx, hem, overlap=ov, vtop=vt, pockets=pk, vent=vent and hem < fr.hip[1], cuff=cuff, yoke=yoke, lum=lum), tris, layer=layer, slot=slot, short=hem > fr.hip[1] - .15 * k, tile=tile))
        col_parts = []
        if collar_:
            col_parts += lapels(cx, S, fr.neck[1] - .02 * k, vt, x0=.045 * k, x1=(.045 if dbl else .030) * k, wmax=lap * k, slot=slot, layer=layer)
            col_parts.append(collar(cx, S, yfront=fr.neck[1] - .03 * k, slot=slot, layer=layer, up=up, fall=.075 * k, **(cf or {})))
            s.add(bib(cx, S, vt - .02 * k, fr.neck[1], w=.10 * k, col=shirt))
        s.add(col_parts)
        ys = [vt - .03 * k - i * .118 * k for i in range(buttons)]; bx = .030 * k; xs = [(bx, y) for y in ys] if not dbl else [(q, y) for y in ys for q in (.070 * k, -.055 * k)]
        if buttons: s.add(disc_buttons(cx, S, xs, r=.0115 * k, col=bcol, metal=metal))
        if belt_y is not None and belt_kw is not False: s.add(belt(cx, S, belt_y, h=.042 * k, slot=slot, layer=layer if belt_col is None else LEATHER, col=belt_col, **(belt_kw or {})))
        s.SM = merged(cx, U, col_parts); return s

    def puffer(s, hem=None, pitch=.080, ease=.040, hood=False, collar_h=.075, tris=(2300, 640, 170), depth=.013, slot=COAT, fur=None):
        cx, fr, k = s.cx, s.fr, s.k; hem = fr.hip[1] - .015 * k if hem is None else hem
        U = G.upper(fr, s.v, cx.sdf, hem=hem, sleeve=2.03, ease=ease * k, sleeve_ease=.030 * k, flute=.0, flare=.02, seed=s.seed, wrinkle=1.02, relax=70, steps=40, thick=.016 * k, belt=(hem + .02, .022, .014 * k) if hem > fr.hip[1] - .04 * k else None)
        quilt_push(U, fr, pitch * k, depth * k, hem); S = Surface(U.v, U.f, U.W, cx, arm=U.arm); s.U, s.S = U, S
        zip_ = lambda c, L: L * np.where((c['arm'] < .5) & (np.cos(c['th']) > 0), 1 - .55 * bump(c['p'][:, 0], .0055), 1)
        s.add(coat_part(cx, U, coat_shade(cx, hem, overlap=-9, vent=False, quilt=quilt_rows(pitch * k, depth * k, k, hem), wool=.5, damp=0, lum=zip_, pockets=[(58, fr.hip[1] + .10 * k, .004 * k, .075 * k, -.18)]), tris, layer=NYLON, slot=slot, short=hem > fr.hip[1] - .15 * k, fuzz=0.))
        c = [stand_collar(cx, S, height=collar_h * k, gap=.020, thick=.016 * k, slot=slot)]
        if hood: c += hood_down(cx, S, layer=NYLON, size=.95, slot=slot, fur=fur)
        s.add(c); s.SM = merged(cx, U, c); return s

    def parka(s, hem=None, fur=(.40, .30, .21), waist=.010, tris=(2100, 600, 160), hood=True, ease=.036, layer=TWEED, slot=COAT, size=1.05, flare=.03):
        cx, fr, k = s.cx, s.fr, s.k; hem = fr.hip[1] - .20 * k if hem is None else hem
        U = G.upper(fr, s.v, cx.sdf, hem=hem, sleeve=2.05, ease=ease * k, sleeve_ease=.027 * k, flute=.008, flare=flare, seed=s.seed, wrinkle=1.075, relax=55, belt=(fr.waist - .01, .02, waist * k), thick=.015 * k)
        S = Surface(U.v, U.f, U.W, cx, arm=U.arm); s.U, s.S = U, S
        s.add(coat_part(cx, U, coat_shade(cx, hem, overlap=.040 * k, wool=1.1, vent=False, yoke=True, cuff=1.88, damp=.05, pockets=[(44, fr.hip[1] - .02 * k, .078 * k, .080 * k, 0.), (44, fr.hip[1] + .055 * k, .082 * k, .020 * k, 0.), (30, s.chest + .06 * k, .055 * k, .018 * k, 0.)]), tris, layer=layer, slot=slot, fuzz=.1))
        c = [stand_collar(cx, S, height=.060 * k, gap=.016, thick=.010 * k, slot=slot, layer=layer, puff=.2)]
        if hood: c += hood_down(cx, S, layer=layer, size=size, fur=SH['fur'] if fur else None, furcol=fur or (0, 0, 0), slot=slot, seed=s.seed)
        ys = np.linspace(s.chest + .13 * k, fr.hip[1] - .05 * k, 5); s.add(disc_buttons(cx, S, [(.022 * k, y) for y in ys], r=.008 * k, col=(.25, .20, .12), metal=True)); s.add(c); s.SM = merged(cx, U, c); return s

    def duffle(s, hem=None, tris=(2000, 580, 155), slot=COAT):
        cx, fr, k = s.cx, s.fr, s.k; hem = fr.hip[1] - .24 * k if hem is None else hem
        U = G.upper(fr, s.v, cx.sdf, hem=hem, sleeve=2.04, ease=.030 * k, sleeve_ease=.021 * k, flute=.012, flare=.05, seed=s.seed, wrinkle=1.045)
        S = Surface(U.v, U.f, U.W, cx, arm=U.arm); s.U, s.S = U, S
        s.add(coat_part(cx, U, coat_shade(cx, hem, overlap=.045 * k, vent=False, yoke=True, pockets=[(42, fr.hip[1] - .02 * k, .075 * k, .085 * k, 0.), (42, fr.hip[1] + .060 * k, .080 * k, .022 * k, 0.)]), tris, slot=slot))
        s.add(toggles(cx, S, [s.chest + .10 * k - i * .105 * k for i in range(4)])); c = hood_down(cx, S, size=1.0, slot=slot, seed=s.seed); s.add(c); s.SM = merged(cx, U, c); return s

    # ------------------------------------------------ shared bits
    def face(s, cull_hair=True, **kw): s.add(Hd.head_parts(s.cx, seed=s.seed, **kw)); return s
    def scarf(s, **kw): s.add(scarf(s.cx, s.SM, seed=s.seed, fringe=SH['fringe'], **kw)); return s
    def field(s): return Hr.Field(s.cx, [p for p in s.P if p.v[:, 1].max() > s.fr.neck[1] - .3 * s.k])
    def long(s, length=.28, n=34, wave=.007, hatted=False, part=.012, volume=.006, tris=(560, 160, 44), width=.028, **kw):
        s.add(Hr.cap_hair(s.cx, .003, s.seed, hatted=hatted, top_extra=.0, comb=(0, 0, -.5), tris=(170, 56, 0), base=.5, dens=1., name='scalp')); F = s.field(); p, P, _ = Hr.curtain(s.cx, F, part_x=part, length=length, wave=wave, volume=0. if hatted else volume, hatted=hatted, seed=s.seed, tris=tris, **kw); s.add(p); s.add(Hr.locks(s.cx, F, P, SH['lock'], n, s.seed, hatted=hatted, width=width, rng=(.42, .98) if hatted else (.10, .98), keep=(1, .35, 0))); return s
    def jeans(s, hem_top, **kw): s.add(Lg.lower(s.cx, hem_top, seed=s.seed, **kw)); return s
    def boots(s, top, **kw): s.add(Lg.boots(s.cx, top, seed=s.seed, **kw)); return s
    def tights(s, top, bot, col=(.012, .011, .012)): s.add(Lg.lower(s.cx, top, ybot=bot, ease=.002, steps=0, kind='tights', col=col, slot=0, layer=SMOOTH, tris=(300, 84, 24), thick=.0015, hem_in=0, relax=0, sub=0, name='tights', dens=.4)); return s
    def gloves(s, col=(.02, .018, .018), **kw): s.add(Hd.hands(s.cx, glove=col, **kw)); return s


def player():
    c = Char('player', 'woman', dict(age=.50, weight=.42), mix(WOMAN, {'chin/chin-jaw-drop-decr': .2, 'cheek/*-cheek-bones-incr': .25, 'mouth/mouth-scale-horiz-incr': .12, 'eyes/*-eye-scale-incr': .36, 'nose/nose-point-up': .15, 'head/head-oval': .45}), 11, {COAT: hexc('7a1226'), SCARF: hexc('e9dfcb'), HAIR: hexc('4a2c1c')}, 'Player: burgundy belted coat, cream scarf and bobble hat', expr={'mouth-corner-puller': .50})
    fr, k = c.fr, c.k; c.wool(fr.knee - .06 * k, belt_y=fr.waist + .01, flute=.026, flare=.09, tris=(2500, 700, 180), shirt=(.62, .55, .45))
    c.scarf(tails=((.040, .075, .40, .16), (-.035, -.055, .30, .15)), tris=(720, 190, 50)); c.add(beanie(c.cx, slouch=.036, bobble=SH['fur'], tris=(560, 150, 38)))
    c.long(.27, 40, .009, hatted=True, back_len=.40, tris=(700, 180, 50)); c.face(skin='light', iris='hazel', brow=(.045, .024, .014), makeup=.55, lips=.75, blush=.62, buzz=((.05, .028, .018), .9), dens=4.2)
    c.gloves((.60, .53, .42)); c.boots(fr.knee - .045 * k, shaft=.011, col=(.030, .016, .010)); c.tights(fr.knee + .15 * k, fr.knee - .10 * k); return c


def w1():
    c = Char('w1', 'woman', dict(age=.60, weight=.46), mix(WOMAN, {'nose/nose-scale-vert-incr': .2, 'head/head-oval': .5}), 21, {COAT: hexc('b98a55'), SCARF: hexc('8b8f96'), TROUSERS: hexc('26344d'), HAIR: hexc('c79b5e')}, 'Camel wool coat, grey scarf, blonde bob, jeans', expr=SMILE)
    fr, k = c.fr, c.k; c.wool(fr.knee + .06 * k, flute=.016, flare=.05, shirt=(.55, .53, .50)); c.scarf(tails=((.04, .06, .34, .15),), rings=2)
    c.long(.070, 34, .003, part=-.022, open_=52, volume=.012, tip_in=.05); c.face(skin='fair', iris='blue', brow=(.20, .12, .06), makeup=.3, lips=.4, age=.5, buzz=((.38, .24, .12), .8))
    c.gloves(hexc('3a2a22')); c.jeans(c.fr.knee + .20 * k); c.boots(fr.ankle + .13 * k, ease=.012, col=(.05, .026, .014), top=None) if False else c.boots(fr.ankle + .10 * k, col=(.05, .026, .014)); c.add(crossbody(c.cx, c.SM, col=(.14, .05, .025))); return c


def w2():
    c = Char('w2', 'woman', dict(age=.50, african=1., caucasian=0., weight=.5), mix(WOMAN, {}), 22, {COAT: hexc('c98a1b'), SCARF: hexc('2b2b30'), TROUSERS: hexc('1b2536'), HAIR: hexc('2a1d18')}, 'Mustard puffer jacket, curls, backpack', expr=SMILE)
    fr, k = c.fr, c.k; c.puffer(hood=False); c.add(Hr.afro(c.cx, SH['curl'], .050, c.seed)); c.face(skin='deep', iris='dark', brow=(.012, .009, .008), lips=.3, blush=.2, buzz=((.012, .009, .008), .95)); c.scarf(tails=(), rings=1, bulk=.95, drop=.028)
    c.add(Hd.hands(c.cx, 'deep')); c.jeans(fr.hip[1] + .06 * k, tris=(1100, 300, 80), ease=.006); c.boots(fr.ankle + .06 * k, col=(.72, .70, .66), solecol=(.65, .62, .56), sneaker=True, lace=True, layer=SMOOTH); c.add(backpack(c.cx, c.SM, col=(.03, .055, .06))); return c


def w3():
    c = Char('w3', 'woman', dict(age=.88, weight=.58), mix(WOMAN, {'eyes/*-eye-scale-incr': .15, 'head/head-fat-incr': .2}), 23, {COAT: hexc('1f4a3a'), SCARF: hexc('ffffff'), TROUSERS: hexc('24242a'), HAIR: hexc('c9c5c0')}, 'Bottle-green coat, tartan scarf, silver hair', expr=SMILE)
    fr, k = c.fr, c.k; c.wool(fr.knee + .02 * k, flute=.014, dbl=True, buttons=3, lap=.095, shirt=(.5, .48, .46), ease=.030)
    c.scarf(shade=tartan([(3, hexc('8e1b22')), (1, hexc('1d2c46')), (3, hexc('8e1b22')), (.5, hexc('e8dcc0')), (2, hexc('23452f')), (.5, hexc('e8dcc0'))], .055), tails=((-.03, -.05, .30, .15),), rings=2, layer=TWEED)
    c.long(.060, 34, .005, part=.02, open_=50, volume=.005, lift=.010, tip_in=.06, tris=(500, 150, 42)); c.face(skin='fair', iris='grey', age=.85, brow=(.35, .32, .30), brow_dark=.5, lips=.5, makeup=.15, buzz=((.45, .43, .41), .7)); c.gloves(hexc('5a1620')); c.jeans(fr.knee + .18 * k, kind='suit', layer=SMOOTH); c.boots(fr.ankle + .10 * k, col=(.02, .016, .015)); c.add(crossbody(c.cx, c.SM, col=(.025, .02, .02), side=1)); return c


def w4():
    c = Char('w4', 'woman', dict(age=.48, caucasian=.72, african=.28, weight=.45), mix(WOMAN, {'eyes/*-eye-scale-incr': .25, 'eyes/*-eye-height2-incr': .10}), 24, {COAT: hexc('5c5a62'), SCARF: hexc('b58a86'), TROUSERS: hexc('17171b')}, 'Long grey coat, dusty-rose hijab', expr=SMILE)
    fr, k = c.fr, c.k; c.wool(fr.ankle + .18 * k, belt_y=fr.waist + .015, belt_kw=dict(buckle=False, tie=True), flute=.024, flare=.07, buttons=4, collar_=True, shirt=(.10, .06, .07)); c.add(hijab(c.cx, c.SM, seed=c.seed)); cov = c.cx.covered
    c.face(skin='tan', iris='dark', brow=(.018, .011, .008), makeup=.6, lips=.5, blush=.3, cull=lambda p, b: cov(p)); c.gloves((.02, .017, .018)); c.jeans(fr.ankle + .34 * k, kind='suit', layer=SMOOTH, tris=(300, 90, 26)); c.boots(fr.ankle + .10 * k, col=(.028, .018, .014)); return c


def w5():
    c = Char('w5', 'woman', dict(age=.45, asian=1., caucasian=0., weight=.40), mix(WOMAN, {'eyes/*-eye-scale-incr': .35, 'head/head-round': .3}), 25, {COAT: hexc('1e2a4a'), SCARF: hexc('b3202c'), TROUSERS: hexc('ffffff'), HAIR: hexc('2b221f')}, 'Navy duffle coat, red scarf, tartan skirt, beret', expr=SMILE)
    fr, k = c.fr, c.k; c.duffle(hem=fr.hip[1] - .15 * k); c.scarf(tails=((.035, .05, .30, .14),), rings=2, layer=KNIT); c.add(beret(c.cx)); c.long(.20, 34, .002, hatted=True, part=0., open_=54, back_len=.30)
    c.face(skin='eastasian', iris='dark', brow=(.035, .024, .02), makeup=.3, lips=.5, blush=.5, buzz=((.02, .016, .015), .9)); c.gloves((.03, .03, .035)); c.add(Lg.skirt(c.cx, fr.hip[1] - .07 * k, fr.knee + .06 * k, under=c.S, coat_hem=fr.hip[1] - .15 * k, pleats=22, shade=tartan([(3, hexc('5b1a22')), (1.2, hexc('1a2238')), (.4, hexc('d9c9a0')), (2, hexc('24324a'))], .06), flare=.22)); c.tights(fr.knee + .16 * k, fr.ankle + .10 * k); c.boots(fr.ankle + .14 * k, col=(.02, .014, .012), lace=True); return c


def w6():
    c = Char('w6', 'woman', dict(age=.66, african=.75, caucasian=.25, weight=.52), mix(WOMAN, {'cheek/*-cheek-bones-incr': .3}), 26, {COAT: hexc('b9a27c'), SCARF: hexc('6b2232'), TROUSERS: hexc('1c1c22'), HAIR: hexc('241a16')}, 'Belted trench coat, wine scarf, hair in a bun', expr=SMILE)
    fr, k = c.fr, c.k; c.wool(fr.knee - .02 * k, belt_y=fr.waist + .01, squeeze=.022, belt_kw=dict(buckle=True, tie=False), dbl=True, buttons=4, lap=.10, flute=.028, flare=.10, layer=SMOOTH, cuff=1.84, yoke=True, wrinkle=1.07, shirt=(.42, .40, .38), bcol=(.10, .06, .03)); c.scarf(tails=(), rings=2, bulk=.85)
    c.add([Hr.cap_hair(c.cx, .006, c.seed, top_extra=.003, comb=(0, .1, -1), base=.62, tris=(420, 120, 34)), Hr.bun(c.cx, r=.043)]); c.face(skin='brown', iris='dark', brow=(.014, .010, .008), makeup=.5, lips=.6, blush=.25, age=.45, buzz=((.016, .011, .009), .97)); c.gloves(hexc('2e1a14'), layer=LEATHER); c.tights(fr.knee + .2 * k, fr.knee - .12 * k); c.boots(fr.knee - .05 * k, shaft=.012, col=(.020, .013, .011)); c.add(crossbody(c.cx, c.SM, col=(.05, .018, .02), side=-1)); return c


def w7():
    c = Char('w7', 'woman', dict(age=.52, weight=.48), mix(WOMAN, {'nose/nose-point-up': .2}), 27, {COAT: hexc('4c5236'), SCARF: hexc('c46a2c'), TROUSERS: hexc('30435f'), HAIR: hexc('a8542a')}, 'Olive parka with fur hood, bobble hat, long red hair', expr=SMILE)
    fr, k = c.fr, c.k; c.parka(); c.add(beanie(c.cx, layer=KNIT, slouch=.030, bobble=SH['fur'])); c.long(.27, 40, .010, hatted=True, back_len=.36); c.face(skin='fair', iris='green', brow=(.16, .07, .03), freckles=1., makeup=.2, lips=.25, blush=.55, buzz=((.22, .09, .04), .85)); c.gloves(hexc('4a3a30')); c.jeans(fr.hip[1] - .02 * k, tris=(950, 260, 70), ease=.007); c.boots(fr.ankle + .15 * k, col=(.11, .06, .03), lace=True); return c


def m1():
    c = Char('m1', 'man', dict(age=.60), MAN, 31, {COAT: hexc('1c2438'), SCARF: hexc('8a8d93'), TROUSERS: hexc('2a2b30'), HAIR: hexc('5a3d28')}, 'Navy overcoat, grey scarf, short brown hair')
    fr, k = c.fr, c.k; c.wool(fr.knee + .03 * k, flute=.012, flare=.03, ease=.028, buttons=3, lap=.09, shirt=(.60, .62, .66)); c.scarf(tails=((.045, .065, .38, .15), (-.045, -.065, .34, .14)), rings=1, bulk=.95, drop=.012); c.add(Hr.cap_hair(c.cx, .009, c.seed, part=-.35, top_extra=.014)); c.add(Hr.tufts(c.cx, SH['lock'], 40, .046, c.seed, region=HAIRLINE, comb=(.8, 0., -.45), width=.024, droop=.35, jitter=.16, lift=.005, off=.010)); c.face(skin='light', iris='hazel', stubble=.45, brow=(.05, .03, .018), brow_w=1.25, age=.5, buzz=((.06, .035, .022), .85)); c.gloves((.018, .015, .014), layer=LEATHER); c.jeans(fr.knee + .18 * k, kind='suit', layer=SMOOTH); c.boots(fr.ankle + .05 * k, col=(.030, .016, .010), ease=.008); return c


def m2():
    c = Char('m2', 'man', dict(age=.50, african=1., caucasian=0.), MAN, 32, {COAT: hexc('17181c'), SCARF: hexc('9c2a1f'), TROUSERS: hexc('3d4a5e'), HAIR: hexc('1a1412')}, 'Black puffer jacket, rust beanie, short beard', expr=SMILE)
    fr, k = c.fr, c.k; c.puffer(hood=True, pitch=.088); c.add(beanie(c.cx, slouch=.018, cuff=.062)); c.face(skin='deep', iris='dark', stubble=.97, beardcol=(.012, .009, .008), brow=(.012, .009, .008), brow_w=1.3, buzz=((.012, .009, .008), .95), blush=.15); c.add(Hd.hands(c.cx, 'deep')); c.jeans(fr.hip[1] + .06 * k, tris=(1100, 300, 80)); c.boots(fr.ankle + .06 * k, col=(.65, .64, .62), solecol=(.62, .60, .56), sneaker=True, lace=True, layer=SMOOTH); return c


def m3():
    c = Char('m3', 'man', dict(age=.92, weight=.62), mix(MAN, {'nose/nose-volume-incr': .3}), 33, {COAT: hexc('5a4a38'), SCARF: hexc('ffffff'), TROUSERS: hexc('4c4030'), HAIR: hexc('d6d3ce')}, 'Tweed coat, flat cap, white beard', expr=SMILE)
    fr, k = c.fr, c.k
    def herr(q, L): u = np.where(q['arm'] < .5, q['th'] * .19, q['ang'] * .06); v = np.where(q['arm'] < .5, q['p'][:, 1], q['t'] * .27); z = np.abs(((u / .022) % 1) - .5) * .022; return L * (1 + .16 * np.sign(np.sin((v + z) * 520))) * (1 + .10 * noise3(q['p'] * 120, 4))
    c.wool(fr.hip[1] - .16 * k, flute=.006, flare=.02, ease=.030, buttons=3, lap=.085, layer=TWEED, lum=herr, shirt=(.10, .13, .09), bcol=(.09, .05, .025)); c.scarf(shade=tartan([(3, hexc('b8955a')), (1, hexc('2a2622')), (.5, hexc('9c2a22')), (2, hexc('d9c49a'))], .05), tails=((.04, .055, .30, .14),), rings=1, bulk=.95, drop=.015, layer=TWEED); c.add(flat_cap(c.cx, col=(.13, .11, .085))); c.add(Hr.cap_hair(c.cx, .007, c.seed, hatted=True, base=.8, tris=(260, 80, 20))); c.add(Hr.beard(c.cx, None, .012, c.seed, grow_=.014)); c.face(skin='fair', iris='blue', age=.95, brow=(.5, .48, .46), brow_dark=.6, brow_w=1.4, stubble=.75, beardcol=(.52, .50, .48), blush=.6, buzz=((.45, .43, .41), .7)); c.gloves(hexc('3a2a1e'), layer=LEATHER); c.jeans(fr.hip[1] - .02 * k, kind='cord', layer=SMOOTH, ease=.014, tris=(850, 240, 64)); c.boots(fr.ankle + .08 * k, col=(.085, .040, .018)); return c


def m4():
    c = Char('m4', 'man', dict(age=.68, weight=.6, muscle=.6), MAN, 34, {COAT: hexc('5d5a42'), SCARF: hexc('2e3138'), TROUSERS: hexc('1e2a3f'), HAIR: hexc('4a2e1c')}, 'Khaki parka, fur hood, bald with a full beard', expr=SMILE)
    fr, k = c.fr, c.k; c.parka(fur=(.20, .16, .13)); c.add(Hr.beard(c.cx, None, .012, c.seed, grow_=.010)); c.face(skin='light', iris='brown', age=.6, brow=(.06, .033, .018), brow_w=1.35, stubble=.85, beardcol=(.07, .036, .018), blush=.4, buzz=((.16, .10, .07), .28)); c.gloves((.03, .03, .032)); c.jeans(fr.hip[1] - .02 * k, tris=(950, 260, 70), ease=.012); c.boots(fr.ankle + .14 * k, col=(.13, .075, .035), lace=True); c.add(backpack(c.cx, c.SM, col=(.07, .035, .02), acc=(.4, .33, .2))); return c


def m5():
    c = Char('m5', 'man', dict(age=.46, asian=1., caucasian=0., weight=.42), MAN, 35, {COAT: hexc('b48a57'), SCARF: hexc('24324e'), TROUSERS: hexc('2d2f36'), HAIR: hexc('1f1a18')}, 'Camel duffle coat, navy scarf, black hair', expr=SMILE)
    fr, k = c.fr, c.k; c.duffle(); c.scarf(tails=((-.035, -.05, .32, .15),), rings=2, bulk=.95, chin=-.018); c.add([Hr.cap_hair(c.cx, .014, c.seed, top_extra=.018, comb=(.15, .1, .6), front=1.), Hr.tufts(c.cx, SH['lock'], 26, .050, c.seed, region=lambda b: Hd.scalp_mask(b) * ss(b[:, 2], .9, 1.2) * (b[:, 1] > 7.8), comb=(.3, -.1, 1.), width=.020, droop=.9, jitter=.18, lift=.012)]); c.face(skin='eastasian', iris='dark', brow=(.02, .015, .013), brow_w=1.2, buzz=((.015, .012, .011), .92)); c.add(Hd.hands(c.cx, 'eastasian')); c.jeans(fr.hip[1] - .06 * k, kind='chino', layer=SMOOTH, tris=(900, 250, 66)); c.boots(fr.ankle + .10 * k, col=(.075, .035, .018), lace=True); return c


def m6():
    c = Char('m6', 'man', dict(age=.66, caucasian=.7, african=.3, weight=.56), mix(MAN, {'nose/nose-hump-incr': .3}), 36, {COAT: hexc('33353a'), SCARF: hexc('5e1b26'), TROUSERS: hexc('23242a'), HAIR: hexc('1c1614')}, 'Charcoal overcoat, burgundy scarf, combed black hair')
    fr, k = c.fr, c.k; c.wool(fr.knee + .01 * k, flute=.012, flare=.03, ease=.030, dbl=True, buttons=3, lap=.10, shirt=(.55, .56, .60)); c.scarf(tails=((-.045, -.065, .36, .14), (.045, .060, .30, .14)), rings=1, bulk=.9, drop=.012, layer=TWEED); c.add(Hr.cap_hair(c.cx, .009, c.seed, part=.33, top_extra=.012)); c.add(Hr.tufts(c.cx, SH['lock'], 36, .046, c.seed, region=HAIRLINE, comb=(-.6, 0., -.8), width=.022, droop=.35, jitter=.13, lift=.005, off=.009)); c.face(skin='tan', iris='dark', age=.6, brow=(.016, .011, .009), brow_w=1.4, stubble=.80, beardcol=(.02, .015, .012), blush=.25, buzz=((.018, .013, .011), .92)); c.gloves((.018, .015, .014), layer=LEATHER); c.jeans(fr.knee + .18 * k, kind='suit', layer=SMOOTH); c.boots(fr.ankle + .05 * k, col=(.016, .012, .011), ease=.008); return c


def m7():
    c = Char('m7', 'man', dict(age=.48, african=.5, caucasian=.5, weight=.45), MAN, 37, {COAT: hexc('1a2233'), SCARF: hexc('7d8f7a'), TROUSERS: hexc('4a5a70'), HAIR: hexc('2f1f16')}, 'Navy pea coat, sage scarf, curly hair', expr=SMILE)
    fr, k = c.fr, c.k; c.wool(fr.hip[1] - .09 * k, flute=.0, flare=.01, ease=.030, dbl=True, buttons=3, lap=.105, shirt=(.35, .33, .30), up=.0, vent=False, bcol=(.05, .04, .04)); c.scarf(tails=((.04, .055, .28, .15),), rings=2, bulk=1., chin=-.018); c.add(Hr.afro(c.cx, SH['curl'], .030, c.seed, cards=100)); c.face(skin='brown', iris='brown', stubble=.55, beardcol=(.02, .013, .01), brow=(.02, .013, .010), brow_w=1.25, blush=.25, buzz=((.022, .015, .011), .95)); c.add(Hd.hands(c.cx, 'brown')); c.jeans(fr.hip[1] + .03 * k, tris=(1050, 290, 76)); c.boots(fr.ankle + .13 * k, col=(.03, .02, .016), lace=True); return c


def c1():
    c = Char('c1', 'child', dict(gender=.15), KID, 41, {COAT: hexc('b01c28'), SCARF: hexc('f0e6d6'), TROUSERS: hexc('2b3550'), HAIR: hexc('8a5a34')}, 'Girl: red duffle coat, cream bobble hat', expr=SMILE)
    fr, k = c.fr, c.k; c.duffle(hem=fr.hip[1] - .17 * k); c.scarf(tails=((.03, .045, .24, .13),), rings=2, bulk=1.05); c.add(beanie(c.cx, layer=KNIT, slouch=.034, bobble=SH['fur'], cuff=.060)); c.long(.13, 32, .006, hatted=True, back_len=.10, tris=(480, 140, 40)); c.face(skin='fair', iris='blue', brow=(.16, .09, .045), brow_w=.7, blush=.8, freckles=.4, buzz=((.16, .09, .045), .8), age=.1); c.gloves((.80, .74, .64), mitten=True, grow=.004); c.tights(fr.knee + .22 * k, fr.ankle + .10 * k, col=hexc('2b3550')); c.boots(fr.knee - .16 * k, col=(.45, .03, .035), shaft=.020, wrinkle=1.0, layer=NYLON); return c


def c2():
    c = Char('c2', 'child', dict(gender=.9, african=.5, caucasian=.5), KID, 42, {COAT: hexc('1f5a8c'), SCARF: hexc('d98a1f'), TROUSERS: hexc('3a4048'), HAIR: hexc('2a1c14')}, 'Boy: blue puffer jacket, orange beanie', expr=SMILE)
    fr, k = c.fr, c.k; c.puffer(hood=True, pitch=.082, ease=.042); c.add(beanie(c.cx, slouch=.022, bobble=SH['fur'])); c.add(Hr.cap_hair(c.cx, .008, c.seed, hatted=True, tris=(220, 70, 18))); c.face(skin='brown', iris='dark', brow=(.02, .013, .01), brow_w=.8, blush=.45, buzz=((.022, .015, .011), .9), age=.1); c.gloves(hexc('1c1f26'), mitten=True, grow=.004); c.jeans(fr.hip[1] + .06 * k, tris=(1000, 280, 74), ease=.014); c.boots(fr.ankle + .15 * k, col=(.09, .055, .03), lace=True); return c


def choir():
    c = Char('choir', 'woman', dict(age=.64, weight=.52), mix(WOMAN, {}), 51, {COAT: hexc('141a33'), SCARF: hexc('ffffff'), TROUSERS: hexc('141a33'), HAIR: hexc('6b4a32')}, 'Carol band member: navy tunic, brass buttons, peaked cap', expr=SMILE, props=('songbook',))
    fr, k = c.fr, c.k; c.wool(fr.hip[1] - .14 * k, belt_y=fr.waist + .01, squeeze=.012, belt_kw=dict(buckle=True), belt_col=(.02, .017, .016), collar_=False, vt=fr.neck[1] + .01, buttons=6, bcol=(.70, .48, .16), metal=True, flute=.010, flare=.05, ease=.018, vent=True); st = stand_collar(c.cx, c.S, height=.045 * k, thick=.005, gap=.008, layer=MELTON, open_=14, puff=.1, lean=.004, tris=(170, 50, 14)); c.add(st)
    red = np.array(hexc('9c1420')); P = [];
    for s_ in (1, -1):
        x = np.linspace(.080, .138, 8) * s_ * k; pd, nd, wd = c.S.down(x, np.full(8, fr.sh[2] + .002)); c.add(ribbon(c.cx, 'epaulette' + 'LR'[s_ < 0], pd + nd * .003, nd, wd, .045 * k, .006, (42, 14, 0), flat_shade(red), layer=MELTON))
    c.add(Lg.skirt(c.cx, fr.hip[1] - .06 * k, fr.knee - .10 * k, under=c.S, coat_hem=fr.hip[1] - .14 * k, flare=.12, amp=.014, layer=MELTON)); c.add(peaked_cap(c.cx)); c.add(Hr.cap_hair(c.cx, .008, c.seed, hatted=True, top_extra=.0, comb=(0, 0, -1), tris=(300, 90, 24))); c.add(Hr.bun(c.cx, c=np.array([0, HeadFrame(c.cx).brow - .035 * k, HeadFrame(c.cx).back - .004]), r=.036)); c.face(skin='fair', iris='blue', age=.5, brow=(.09, .055, .035), lips=.4, blush=.5, makeup=.2, buzz=((.10, .06, .04), .85)); c.gloves((.018, .015, .016)); c.tights(fr.knee + .06 * k, fr.ankle + .02 * k); c.boots(fr.ankle + .035 * k, col=(.016, .013, .013), ease=.007); return c


def busker():
    c = Char('busker', 'man', dict(age=.58, weight=.46), mix(MAN, {'cheek/*-cheek-bones-incr': .4}), 61, {COAT: hexc('4a3526'), SCARF: hexc('2f5d5a'), TROUSERS: hexc('2a3242'), HAIR: hexc('5c3a24')}, 'Busker: waxed jacket, teal scarf, trilby, fingerless gloves', expr=SMILE, props=('violin', 'bow'))
    fr, k = c.fr, c.k; c.wool(fr.hip[1] - .09 * k, flute=.0, flare=.01, ease=.028, buttons=4, lap=.05, shirt=(.20, .19, .18), layer=SMOOTH, wrinkle=1.08, vent=False, cuff=1.90, yoke=True, bcol=(.30, .20, .09), metal=True, cf=dict(fuzz=0.)); c.scarf(tails=((.04, .06, .34, .15), (-.03, -.045, .26, .14)), rings=2, bulk=.95, chin=-.020); c.add(brim_hat(c.cx, col=(.055, .045, .038))); c.add(Hr.cap_hair(c.cx, .014, c.seed, hatted=True, tris=(280, 84, 22), rough_=2.)); c.long(.030, 22, .008, hatted=True, part=0., open_=70, tris=(260, 80, 24), width=.022); c.add(Hr.beard(c.cx, None, .006, c.seed)); c.face(skin='light', iris='green', age=.5, stubble=.75, beardcol=(.08, .045, .025), brow=(.06, .034, .02), brow_w=1.3, blush=.6, buzz=((.08, .045, .027), .8)); c.gloves(hexc('3c3f3a'), fingerless=True); c.jeans(fr.hip[1] + .02 * k, tris=(950, 260, 70), ease=.012); c.boots(fr.ankle + .14 * k, col=(.06, .034, .018), lace=True); return c


CAST = [player, w1, w2, w3, w4, w5, w6, w7, m1, m2, m3, m4, m5, m6, m7, c1, c2, choir, busker]
