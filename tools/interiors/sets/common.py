"""Shared imports and lighting recipes for sets."""
from lib.core import *
from lib import mats as M, figure as F, sdf
from lib.props import build as B, soft as S, green as G, gifts as X, fashion as A, home as H, food as D, toys as T, misc as Z, shopfit as R
from .registry import window, room

TOP = 2.57
_spot, _area = spot, area
GAIN = 1.9                 # display lighting against the self-lit things (bulbs, lamps, glowing panels)


def spot(loc, target, power, *a, **k):
    return _spot(loc, target, power * GAIN, *a, **k)


def area(loc, target, size, power, *a, **k):
    return _area(loc, target, size, power * GAIN, *a, **k)


def key(tx, ty, tz=1.0, p=90, x=None, y=.15, a=36, k=2900, blend=.75, r=.03):
    """Track spot from the window head onto a target."""
    return spot((tx + .5 if x is None else x, y, TOP), (tx, ty, tz), p, kelvin(k), a, blend, r)


def wash(xs=(-1.2, -.4, .4, 1.2), p=45, k=3200, tz=.9, y=1.98, a=70):
    """Scallops of light down the back wall."""
    for x in xs:
        spot((x, y, 2.47), (x * .97, 2.36, tz), p, kelvin(k), a, .9, .03)


def sides(p=18, k=3200, y=.9):
    """Keep the side walls alive: they are what you see when walking past."""
    for s in (-1, 1):
        spot((s * .55, y, 2.5), (s * 1.55, y + .3, 1.1), p, kelvin(k), 100, .9, .05)


def fill(p=5, k=3200, z=.25, w=2.8):
    area((0, -.3, z), (0, 1.2, .9), (w, .3), p, kelvin(k))


def back(xs=(-1, 0, 1), p=24, k=4200, tz=1.2, ty=.9):
    """Rim light from the rear."""
    for x in xs:
        spot((x, 2.2, 2.45), (x * .6, ty, tz), p, kelvin(k), 60, .8, .04)


def scatter_rs(seed):
    return np.random.RandomState(seed)


GOLDSAT = lambda: M.satin('#b98a3a', .25)
REDSAT = lambda: M.satin('#8f0f1a')


def street_glow(k=1.0):
    """What mirrors and polished things see: the street behind us, dusk blue with soft warm lamps. Reflections only."""
    n = M.N('streetglow')
    v = n.voronoi(n.coord('Object', (1.0, 1, 1.0)), 1.7)
    q = n.node('SeparateXYZ')
    n.link(n.coord('Object'), q.inputs[0])
    warm = n.math('POWER', n.rng(v, .42, .0, 0, 1), 2.2)
    band = n.math('MULTIPLY', n.rng(q.outputs[2], -.4, .5, 0, 1), n.rng(q.outputs[2], 3.6, 1.6, 0, 1))
    base = n.ramp(n.rng(q.outputs[2], -1, 4, 0, 1), [(0, '#2a1c14'), (.35, '#4a3526'), (.7, '#1c2230'), (1, '#0c1322')])
    n.set(base=(0, 0, 0), rough=1, emit=n.mix(n.math('MULTIPLY', warm, band), base, '#ffc27a'), emits=1.1 * k)
    o = mesh('streetglow', [(-5, -2.6, -1.5), (5, -2.6, -1.5), (5, -2.6, 5), (-5, -2.6, 5)], [(0, 1, 2, 3)], n.m, None)
    o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False
    nodepth(o)
    return o
