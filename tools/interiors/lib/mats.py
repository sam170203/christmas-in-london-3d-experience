"""Procedural materials. Every function returns a cached bpy material."""
import math
import bpy

_cache = {}


def srgb(h):
    """'#rrggbb' -> linear rgb tuple."""
    if not isinstance(h, str):
        return tuple(h[:3])
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def cached(fn):
    def w(*a, **k):
        key = (fn.__name__, a, tuple(sorted(k.items())))
        if key not in _cache:
            m = fn(*a, **k)
            _cache[key] = m
        return _cache[key]
    w.__name__ = fn.__name__
    return w


class N:
    """Tiny node-graph helper."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = self.t.nodes['Principled BSDF']
        self.out = self.t.nodes['Material Output']

    def node(self, kind, **k):
        n = self.t.nodes.new('ShaderNode' + kind)
        for a, v in k.items():
            setattr(n, a, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def set(self, **k):
        names = dict(base='Base Color', metal='Metallic', rough='Roughness', ior='IOR', alpha='Alpha', spec='Specular IOR Level',
                     trans='Transmission Weight', coat='Coat Weight', coatr='Coat Roughness', sheen='Sheen Weight',
                     sheenr='Sheen Roughness', sheent='Sheen Tint', emit='Emission Color', emits='Emission Strength',
                     sss='Subsurface Weight', ssr='Subsurface Radius', sss_scale='Subsurface Scale', aniso='Anisotropic',
                     film='Thin Film Thickness', coatt='Coat Tint')
        for a, v in k.items():
            s = self.b.inputs[names[a]]
            if isinstance(v, str):
                v = srgb(v)
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, s)
            elif isinstance(v, (tuple, list)) and len(v) == 3 and s.type == 'RGBA':
                s.default_value = (*v, 1)
            else:
                s.default_value = v
        return self

    def coord(self, which='Object', scale=(1, 1, 1), rot=(0, 0, 0)):
        c = self.node('TexCoord')
        mp = self.node('Mapping')
        mp.inputs['Scale'].default_value = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        mp.inputs['Rotation'].default_value = rot
        self.link(c.outputs[which], mp.inputs[0])
        return mp.outputs[0]

    def noise(self, vec, scale=5, detail=4, rough=0.5, dist=0.0):
        n = self.node('TexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = dist
        self.link(vec, n.inputs['Vector'])
        return n.outputs[0]

    def wave(self, vec, scale=5, dist=0.0, axis='X', detail=2, profile='SIN', kind='BANDS', dscale=1.0):
        n = self.node('TexWave', wave_type=kind, wave_profile=profile)
        if kind == 'BANDS':
            n.bands_direction = axis
        n.inputs['Scale'].default_value = scale
        n.inputs['Distortion'].default_value = dist
        n.inputs['Detail'].default_value = detail
        n.inputs['Detail Scale'].default_value = dscale
        self.link(vec, n.inputs['Vector'])
        return n.outputs['Fac'] if 'Fac' in n.outputs else n.outputs[1]

    def voronoi(self, vec, scale=5, feature='F1', out='Distance', rand=1.0):
        n = self.node('TexVoronoi', feature=feature)
        n.inputs['Scale'].default_value = scale
        n.inputs['Randomness'].default_value = rand
        self.link(vec, n.inputs['Vector'])
        return n.outputs[out]

    def ramp(self, fac, stops, interp='LINEAR'):
        r = self.node('ValToRGB')
        r.color_ramp.interpolation = interp
        el = r.color_ramp.elements
        while len(el) > 1:
            el.remove(el[-1])
        el[0].position = stops[0][0]
        el[0].color = (*srgb(stops[0][1]), 1)
        for p, c in stops[1:]:
            e = el.new(p)
            e.color = (*srgb(c), 1)
        self.link(fac, r.inputs[0])
        return r.outputs[0]

    def rng(self, fac, a, b, c, d, clamp=True):
        r = self.node('MapRange', clamp=clamp)
        for i, v in enumerate((a, b, c, d)):
            r.inputs[i + 1].default_value = v
        self.link(fac, r.inputs[0])
        return r.outputs[0]

    def math(self, op, a, b=0.0):
        n = self.node('Math', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def mix(self, fac, a, b, blend='MIX'):
        n = self.node('MixRGB', blend_type=blend)
        for i, v in enumerate((fac, a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, n.inputs[i])
            elif i == 0:
                n.inputs[0].default_value = v
            else:
                n.inputs[i].default_value = (*srgb(v), 1)
        return n.outputs[0]

    def bump(self, h, strength=0.3, dist=0.002, prev=None):
        n = self.node('Bump')
        n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = dist
        self.link(h, n.inputs['Height'])
        if prev is not None:
            self.link(prev, n.inputs['Normal'])
        self.link(n.outputs[0], self.b.inputs['Normal'])
        return n.outputs[0]

    def objrand(self):
        return self.node('ObjectInfo').outputs['Random']


# ------------------------------------------------------------------ basic
@cached
def plain(col, rough=0.5, metal=0.0, coat=0.0, spec=0.5, sss=0.0):
    n = N('plain')
    c = srgb(col)
    n.set(base=c, rough=rough, metal=metal, coat=coat, spec=spec)
    if sss:
        n.set(sss=sss, sss_scale=0.01)
    v = n.noise(n.coord('Object'), 9, 5)
    n.set(rough=n.rng(v, 0.3, 0.7, max(rough - 0.06, 0.02), min(rough + 0.08, 1)))
    return n.m


@cached
def paint(col, rough=0.35, coat=0.3):
    """Satin joinery paint with faint brushing and grime."""
    n = N('paint')
    c = srgb(col)
    v = n.noise(n.coord('Object', (3, 3, 40)), 4, 5)
    base = n.mix(n.rng(n.noise(n.coord('Object'), 2.5, 5), 0.35, 0.75, 0, 0.35), c, tuple(x * 0.7 for x in c))
    n.set(base=base, rough=n.rng(v, 0.3, 0.7, rough - 0.07, rough + 0.1), coat=coat, coatr=0.25)
    n.bump(v, 0.08, 0.001)
    return n.m


@cached
def lacquer(col, rough=0.12):
    n = N('lacquer')
    n.set(base=srgb(col), rough=0.4, coat=1.0, coatr=rough)
    return n.m


@cached
def metal(kind='gold', rough=0.22, brushed=False):
    cols = dict(gold=(0.95, 0.62, 0.22), brass=(0.75, 0.50, 0.20), champagne=(0.88, 0.70, 0.48), copper=(0.86, 0.42, 0.26),
                silver=(0.86, 0.86, 0.87), chrome=(0.75, 0.76, 0.78), steel=(0.5, 0.51, 0.53), rose=(0.9, 0.55, 0.42),
                oldbrass=(0.42, 0.28, 0.11), black=(0.02, 0.02, 0.022), pewter=(0.35, 0.34, 0.33), iron=(0.05, 0.048, 0.045))
    n = N('metal_' + kind)
    c = cols[kind]
    v = n.noise(n.coord('Object', (1, 1, 60) if brushed else 1), 30 if brushed else 14, 4)
    n.set(base=n.mix(n.rng(n.noise(n.coord('Object'), 6, 4), 0.4, 0.75, 0, 0.4), c, tuple(x * 0.75 for x in c)), metal=1.0,
          rough=n.rng(v, 0.3, 0.7, max(rough - 0.07, 0.03), rough + 0.1))
    n.bump(v, 0.05 if not brushed else 0.12, 0.0006)
    return n.m


@cached
def glitter(col='#d9a441', rough=0.35):
    n = N('glitter')
    vo = n.voronoi(n.coord('Object'), 420, out='Color')
    sep = n.node('SeparateColor')
    n.link(vo, sep.inputs[0])
    c = srgb(col)
    n.set(base=n.mix(sep.outputs[0], tuple(x * 0.35 for x in c), tuple(min(1, x * 1.5) for x in c)), metal=0.9, rough=rough)
    nm = n.node('NormalMap')
    nm.inputs[0].default_value = 0.9
    n.link(vo, nm.inputs[1])
    n.link(nm.outputs[0], n.b.inputs['Normal'])
    return n.m


@cached
def glass(col='#ffffff', rough=0.0, ior=1.45, density=0.0):
    n = N('glass')
    n.set(base=srgb(col), rough=rough, ior=ior, trans=1.0)
    if density:
        a = n.node('VolumeAbsorption')
        a.inputs[0].default_value = (*srgb(col), 1)
        a.inputs[1].default_value = density
        n.link(a.outputs[0], n.out.inputs['Volume'])
    return n.m


@cached
def pane(tint='#ffffff', refl=0.08, rough=0.02):
    """Thin non-refracting glass (display cases, shelves)."""
    n = N('pane')
    t = n.node('BsdfTransparent')
    t.inputs[0].default_value = (*srgb(tint), 1)
    g = n.node('BsdfGlossy')
    g.inputs['Roughness'].default_value = rough
    f = n.node('Fresnel')
    f.inputs[0].default_value = 1.5
    mx = n.node('MixShader')
    n.link(n.math('ADD', n.math('MULTIPLY', f.outputs[0], 0.9), refl - 0.04), mx.inputs[0])
    n.link(t.outputs[0], mx.inputs[1])
    n.link(g.outputs[0], mx.inputs[2])
    n.link(mx.outputs[0], n.out.inputs[0])
    return n.m


@cached
def emit(col='#ffc98a', strength=4.0, vis=1.0):
    n = N('emit')
    n.set(base=(0, 0, 0), emit=srgb(col), emits=strength, rough=0.4)
    return n.m


@cached
def bulb(col='#ffb35a', strength=60.0):
    n = N('bulb')
    n.set(base=srgb(col), emit=srgb(col), emits=strength, rough=0.2)
    n.m.cycles.emission_sampling = 'NONE'      # seen, not sampled: sets add real lights where they matter
    return n.m


# ------------------------------------------------------------------ cloth
@cached
def velvet(col, sheen=1.0, crush=0.35):
    n = N('velvet')
    c = srgb(col)
    v = n.noise(n.coord('Object'), 7, 6, 0.6, 0.6)
    base = n.mix(n.rng(v, 0.35, 0.7, 0, 1), tuple(x * (1 - crush) for x in c), tuple(min(1, x * (1 + crush)) for x in c))
    n.set(base=base, rough=0.85, sheen=sheen, sheenr=0.32, sheent=tuple(min(1, x * 2.2 + 0.08) for x in c), spec=0.15)
    n.bump(n.noise(n.coord('Object'), 240, 3), 0.25, 0.002)
    return n.m


@cached
def wool(col, col2=None, pattern='plain', scale=1.0, rough=0.95):
    """Coating wool. pattern: plain, herringbone, tweed, check, tartan, hounds, boucle, stripe."""
    n = N('wool_' + pattern)
    c = srgb(col)
    c2 = srgb(col2) if col2 else tuple(x * 0.45 for x in c)
    co = n.coord('UV' if pattern in ('herringbone', 'check', 'tartan', 'hounds', 'stripe') else 'Object')
    fine = n.noise(n.coord('Object'), 260 * scale, 3, 0.7)
    big = n.noise(n.coord('Object'), 14, 5)
    if pattern == 'plain':
        base = n.mix(n.rng(fine, 0.35, 0.7, 0, 0.55), c, c2)
    elif pattern == 'tweed':
        fl = n.noise(n.coord('Object'), 420 * scale, 2, 0.8)
        base = n.ramp(fl, [(0.36, tuple(x * 0.5 for x in c2)), (0.46, c2), (0.54, c), (0.66, tuple(min(1, x * 1.6) for x in c))])
    elif pattern == 'boucle':
        vo = n.voronoi(n.coord('Object'), 150 * scale)
        base = n.mix(n.rng(vo, 0.1, 0.6, 0, 1), c, c2)
        n.bump(vo, 0.9, 0.005)
    else:
        s = n.node('SeparateXYZ')
        n.link(co, s.inputs[0])
        u, v = s.outputs[0], s.outputs[1]
        k = 1.0 / scale
        if pattern == 'herringbone':
            tri = n.math('PINGPONG', n.math('MULTIPLY', u, 34 * k), 1.0)
            w = n.math('FRACT', n.math('ADD', n.math('MULTIPLY', v, 90 * k), n.math('MULTIPLY', tri, 1.0)))
            base = n.mix(n.rng(w, 0.4, 0.6, 0, 1), c, c2)
        elif pattern == 'stripe':
            w = n.math('FRACT', n.math('MULTIPLY', u, 18 * k))
            base = n.mix(n.rng(w, 0.86, 0.9, 0, 1), c, c2)
        else:
            f = {'check': 14, 'tartan': 9, 'hounds': 40}[pattern] * k
            fu = n.math('FRACT', n.math('MULTIPLY', u, f))
            fv = n.math('FRACT', n.math('MULTIPLY', v, f))
            a = n.rng(n.math('PINGPONG', fu, 0.5), 0.22, 0.25, 0, 1)
            b = n.rng(n.math('PINGPONG', fv, 0.5), 0.22, 0.25, 0, 1)
            both = n.math('MULTIPLY', n.math('ADD', a, b), 0.5)
            if pattern == 'hounds':
                base = n.mix(n.math('MULTIPLY', n.math('ADD', a, b), 0.5), c, c2)
            elif pattern == 'check':
                base = n.mix(both, c, c2)
            else:
                base = n.mix(both, c, c2)
                lu = n.rng(n.math('ABSOLUTE', n.math('SUBTRACT', fu, 0.5)), 0.0, 0.03, 1, 0)
                lv = n.rng(n.math('ABSOLUTE', n.math('SUBTRACT', fv, 0.5)), 0.0, 0.03, 1, 0)
                base = n.mix(n.math('MULTIPLY', n.math('MAXIMUM', lu, lv), 0.75), base, '#e8c56a')
                lu = n.rng(n.math('ABSOLUTE', n.math('SUBTRACT', fu, 0.08)), 0.0, 0.02, 1, 0)
                lv = n.rng(n.math('ABSOLUTE', n.math('SUBTRACT', fv, 0.08)), 0.0, 0.02, 1, 0)
                base = n.mix(n.math('MULTIPLY', n.math('MAXIMUM', lu, lv), 0.7), base, '#0a0a0a')
        base = n.mix(n.rng(fine, 0.4, 0.75, 0, 0.4), base, (0.01, 0.01, 0.01))
    base = n.mix(n.rng(big, 0.4, 0.8, 0, 0.25), base, (0.005, 0.005, 0.005))
    n.set(base=base, rough=rough, sheen=0.45, sheenr=0.5, sheent=tuple(min(1, x * 1.5 + 0.1) for x in c), spec=0.15)
    if pattern != 'boucle':
        n.bump(fine, 0.35, 0.002)
    return n.m


@cached
def knit(col, scale=1.0, cable=True):
    n = N('knit')
    c = srgb(col)
    co = n.coord('UV')
    rib = n.wave(co, 22 * scale, 0, 'X', 0)
    st = n.wave(co, 60 * scale, 2.2, 'Y', 0, dscale=12)
    h = n.math('ADD', n.math('MULTIPLY', rib, 1.0), n.math('MULTIPLY', st, 0.35))
    if cable:
        cb = n.wave(co, 5.0 * scale, 5, 'X', 0, dscale=1.2)
        h = n.math('ADD', h, n.math('MULTIPLY', cb, 0.9))
    fz = n.noise(n.coord('Object'), 300, 2)
    n.set(base=n.mix(n.rng(h, 0.3, 1.3, 0.75, 0), c, tuple(x * 0.28 for x in c)), rough=0.95, sheen=0.6, sheenr=0.5,
          sheent=tuple(min(1, x * 1.3 + 0.1) for x in c), spec=0.1)
    b = n.bump(h, 0.8, 0.006)
    n.bump(fz, 0.3, 0.001, b)
    return n.m


@cached
def satin(col, rough=0.28):
    n = N('satin')
    c = srgb(col)
    v = n.noise(n.coord('Object', (2, 2, 60)), 20, 3)
    n.set(base=c, rough=n.rng(v, 0.3, 0.7, rough - 0.05, rough + 0.12), sheen=0.3, sheenr=0.25, sheent=tuple(min(1, x * 1.6 + 0.1) for x in c),
          spec=0.7, aniso=0.5)
    n.bump(n.noise(n.coord('Object'), 5, 3), 0.15, 0.01)
    return n.m


@cached
def linen(col, rough=0.9):
    n = N('linen')
    c = srgb(col)
    w = n.math('ADD', n.wave(n.coord('Object'), 260, 1.5, 'X', 2), n.wave(n.coord('Object'), 260, 1.5, 'Z', 2))
    v = n.noise(n.coord('Object'), 12, 5)
    n.set(base=n.mix(n.rng(v, 0.35, 0.75, 0, 0.3), c, tuple(x * 0.75 for x in c)), rough=rough, sheen=0.25, spec=0.2)
    n.bump(w, 0.12, 0.0008)
    return n.m


@cached
def tulle(col, alpha=0.35):
    n = N('tulle')
    c = srgb(col)
    n.set(base=c, rough=0.8, sheen=0.8, sheent=c, alpha=alpha)
    return n.m


@cached
def fur(col, col2=None):
    n = N('fur')
    c = srgb(col)
    c2 = srgb(col2) if col2 else tuple(x * 0.5 for x in c)
    v = n.noise(n.coord('Object'), 40, 3)
    n.set(base=n.mix(n.rng(v, 0.35, 0.7, 0, 1), c, c2), rough=0.7, sheen=0.4, sheent=c, spec=0.2)
    return n.m


@cached
def leather(col, rough=0.38, grain=1.0):
    n = N('leather')
    c = srgb(col)
    vo = n.voronoi(n.coord('Object'), 260 * grain, 'SMOOTH_F1')
    v = n.noise(n.coord('Object'), 8, 5)
    n.set(base=n.mix(n.rng(v, 0.35, 0.75, 0, 0.6), c, tuple(x * 0.45 for x in c)), rough=n.rng(v, 0.3, 0.7, rough - 0.06, rough + 0.12), coat=0.15,
          coatr=0.25)
    n.bump(vo, 0.25, 0.0012)
    return n.m


# ------------------------------------------------------------------ solid
@cached
def wood(kind='walnut', scale=1.0, rough=0.38, coat=0.25, axis='Z'):
    pal = dict(walnut=('#2a160b', '#5a3319', '#3d2110'), oak=('#7a5228', '#b58548', '#936535'), mahogany=('#2b0d07', '#5e2110', '#401409'),
               pine=('#b0814a', '#d8ae74', '#c4955b'), dark=('#120a06', '#2b1810', '#1c100a'), ebony=('#080605', '#17100c', '#0f0a08'),
               ash=('#a58e70', '#cdb898', '#b8a383'), painted=('#d8d2c4', '#e6e1d6', '#dedacd'), driftwood=('#6b6257', '#9c9284', '#857b6e'))
    a, b, c = pal[kind]
    n = N('wood_' + kind)
    s = {'Z': (6, 6, 0.6), 'X': (0.6, 6, 6), 'Y': (6, 0.6, 6)}[axis]
    co = n.coord('Object', tuple(x * scale for x in s))
    g = n.noise(co, 3.2, 8, 0.62, 1.6)
    f = n.noise(n.coord('Object', tuple(x * scale * 7 for x in s)), 6, 4, 0.7)
    col = n.ramp(g, [(0.3, a), (0.48, c), (0.62, b), (0.75, c)])
    col = n.mix(n.rng(f, 0.45, 0.72, 0, 0.55), col, a, 'MIX')
    n.set(base=col, rough=n.rng(f, 0.3, 0.7, rough - 0.05, rough + 0.12), coat=coat, coatr=0.2)
    n.bump(f, 0.15, 0.0015)
    return n.m


@cached
def parquet(kind='oak', scale=1.0, rough=0.3):
    """Floorboards running back into the set (y)."""
    n = N('boards')
    a, b, c = dict(oak=('#4a2c14', '#8a5c30', '#6b4522'), dark=('#140b06', '#321c10', '#22130b'), pale=('#7f6748', '#b99e78', '#9d8462'),
                   grey=('#3a3733', '#6b665f', '#524e48'))[kind]
    s = n.node('SeparateXYZ')
    n.link(n.coord('Object', scale), s.inputs[0])
    bw = 9.0
    bx = n.math('MULTIPLY', s.outputs[0], bw)
    idx = n.math('FLOOR', bx)
    wn = n.node('TexWhiteNoise', noise_dimensions='1D')
    n.link(idx, wn.inputs['W'])
    g = n.noise(n.coord('Object', (30 * scale, 1.6 * scale, 1)), 3, 7, 0.6, 1.2)
    t = n.math('ADD', n.math('MULTIPLY', g, 0.75), n.math('MULTIPLY', wn.outputs[0], 0.35))
    col = n.ramp(t, [(0.3, a), (0.52, c), (0.8, b)])
    gap = n.rng(n.math('PINGPONG', bx, 0.5), 0.0, 0.03, 1, 0)
    col = n.mix(gap, col, (0.004, 0.003, 0.002))
    n.set(base=col, rough=n.rng(g, 0.3, 0.7, rough - 0.05, rough + 0.12), coat=0.35, coatr=0.15)
    n.bump(gap, -0.5, 0.002)
    return n.m


@cached
def marble(kind='white', scale=1.0, rough=0.12):
    pal = dict(white=('#e9e6e1', '#a9a6a3', '#77736f'), black=('#0a0a0c', '#1c1b1d', '#c9b48c'), green=('#0c2a1e', '#1d4a36', '#9db7a4'),
               grey=('#8b8a89', '#6b6a6a', '#d8d6d2'), pink=('#d9b5a5', '#b98a78', '#f0dccf'))
    a, b, v = pal[kind]
    n = N('marble_' + kind)
    co = n.coord('Object', scale)
    d = n.noise(co, 1.8, 8, 0.6, 1.5)
    vein = n.noise(co, 2.4, 10, 0.55, 2.2)
    line = n.rng(n.math('ABSOLUTE', n.math('SUBTRACT', vein, 0.5)), 0.0, 0.035, 1, 0)
    col = n.mix(n.rng(d, 0.35, 0.7, 0, 1), a, b)
    col = n.mix(n.math('MULTIPLY', line, 0.65), col, v)
    n.set(base=col, rough=rough, coat=0.4, coatr=0.05)
    return n.m


@cached
def plaster(col, rough=0.85, amt=0.3):
    n = N('plaster')
    c = srgb(col)
    v = n.noise(n.coord('Object'), 1.6, 8, 0.62)
    f = n.noise(n.coord('Object'), 60, 4)
    n.set(base=n.mix(n.rng(v, 0.35, 0.75, 0, 1), c, tuple(x * (1 - amt) for x in c)), rough=rough)
    n.bump(f, 0.08, 0.002)
    return n.m


@cached
def paper(col, rough=0.8, trans=0.0):
    n = N('paper')
    c = srgb(col)
    f = n.noise(n.coord('Object'), 180, 4)
    n.set(base=n.mix(n.rng(f, 0.4, 0.75, 0, 0.12), c, tuple(x * 0.8 for x in c)), rough=rough, spec=0.25)
    n.bump(f, 0.12, 0.0006)
    if trans:
        t = n.node('BsdfTranslucent')
        t.inputs[0].default_value = (*c, 1)
        mx = n.node('MixShader')
        mx.inputs[0].default_value = trans
        n.link(n.b.outputs[0], mx.inputs[1])
        n.link(t.outputs[0], mx.inputs[2])
        n.link(mx.outputs[0], n.out.inputs[0])
    return n.m


@cached
def wrap(col, col2='#e9d5a0', pattern='dots', scale=1.0, foil=0.0, rough=0.45, metal2=True):
    """Gift wrap. UVs are in metres. pattern: plain, dots, stripes, diag, check, stars, damask, foil, fir."""
    n = N('wrap_' + pattern)
    c = srgb(col)
    c2 = srgb(col2)
    co = n.coord('UV', 1.0 / scale)
    s = n.node('SeparateXYZ')
    n.link(co, s.inputs[0])
    u, v = s.outputs[0], s.outputs[1]
    m = None
    if pattern == 'stripes':
        m = n.rng(n.math('PINGPONG', n.math('MULTIPLY', u, 28), 0.5), 0.27, 0.29, 0, 1)
    elif pattern == 'thin':
        m = n.rng(n.math('PINGPONG', n.math('MULTIPLY', u, 32), 0.5), 0.40, 0.42, 0, 1)
    elif pattern == 'diag':
        m = n.rng(n.math('PINGPONG', n.math('MULTIPLY', n.math('ADD', u, v), 22), 0.5), 0.27, 0.29, 0, 1)
    elif pattern == 'dots':
        vo = n.voronoi(n.coord('UV', 26 / scale), 1.0, rand=0.0)
        m = n.rng(vo, 0.2, 0.23, 1, 0)
    elif pattern == 'confetti':
        vo = n.voronoi(n.coord('UV', 40 / scale), 1.0, rand=0.9)
        m = n.rng(vo, 0.15, 0.18, 1, 0)
    elif pattern == 'check':
        a = n.rng(n.math('PINGPONG', n.math('MULTIPLY', u, 14), 0.5), 0.24, 0.26, 0, 1)
        b = n.rng(n.math('PINGPONG', n.math('MULTIPLY', v, 14), 0.5), 0.24, 0.26, 0, 1)
        m = n.math('MULTIPLY', n.math('ADD', a, b), 0.5)
    elif pattern == 'damask':
        w = n.wave(n.coord('UV', 1 / scale), 6, 6, 'X', 3, dscale=3)
        w2 = n.wave(n.coord('UV', 1 / scale), 6, 6, 'Y', 3, dscale=3)
        m = n.rng(n.math('MULTIPLY', w, w2), 0.3, 0.34, 0, 1)
    base = c if m is None else n.mix(m, c, c2)
    n.set(base=base, rough=rough, coat=0.2, coatr=0.2, metal=foil)
    if m is not None and metal2 and not foil:
        n.set(metal=n.math('MULTIPLY', m, 0.85), rough=n.rng(m, 0, 1, rough, 0.3))
    n.bump(n.noise(n.coord('Object'), 14, 4, 0.5, 1.0), 0.18, 0.004)
    return n.m


@cached
def ceramic(col, rough=0.08):
    n = N('ceramic')
    n.set(base=srgb(col), rough=0.35, coat=1.0, coatr=rough, sss=0.05, sss_scale=0.01)
    n.bump(n.noise(n.coord('Object'), 10, 2), 0.03, 0.002)
    return n.m


@cached
def wax(col='#f3ead6', glow=0.0):
    n = N('wax')
    c = srgb(col)
    n.set(base=c, rough=0.45, sss=0.6, ssr=(0.6, 0.35, 0.2), sss_scale=0.03)
    if glow:
        n.set(emit=srgb('#ff9a4a'), emits=glow)
    return n.m


@cached
def snow():
    n = N('snow')
    f = n.noise(n.coord('Object'), 90, 5, 0.7)
    n.set(base=(0.82, 0.86, 0.92), rough=0.75, sss=0.35, ssr=(0.3, 0.4, 0.6), sss_scale=0.03, sheen=0.2)
    b = n.bump(n.noise(n.coord('Object'), 9, 4), 0.35, 0.03)
    n.bump(f, 0.5, 0.004, b)
    return n.m


@cached
def needles(col='#17351d', tip='#4d7440'):
    n = N('needles')
    r = n.objrand()
    v = n.noise(n.coord('Object'), 30, 2)
    c = n.mix(n.rng(v, 0.3, 0.7, 0, 1), col, tip)
    c = n.mix(n.math('MULTIPLY', r, 0.45), c, tuple(x * 0.4 for x in srgb(col)))
    n.set(base=c, rough=0.5, spec=0.4)
    return n.m


@cached
def leaf(col='#1d3b1a', col2='#4c6b34', rough=0.35, trans=0.25):
    n = N('leaf')
    v = n.noise(n.coord('Object'), 14, 3)
    c = n.mix(n.rng(v, 0.3, 0.7, 0, 1), col, col2)
    n.set(base=c, rough=rough, coat=0.2, coatr=0.25)
    t = n.node('BsdfTranslucent')
    n.link(c, t.inputs[0])
    mx = n.node('MixShader')
    mx.inputs[0].default_value = trans
    n.link(n.b.outputs[0], mx.inputs[1])
    n.link(t.outputs[0], mx.inputs[2])
    n.link(mx.outputs[0], n.out.inputs[0])
    return n.m


@cached
def crust(col='#c98436', dark='#6b3410', rough=0.45, scale=1.0):
    """Baked pastry / bread."""
    n = N('crust')
    v = n.noise(n.coord('Object'), 26 * scale, 6, 0.6)
    n.set(base=n.ramp(v, [(0.3, dark), (0.5, col), (0.72, tuple(min(1, x * 1.5) for x in srgb(col)))]), rough=rough, sss=0.12, sss_scale=0.01, coat=0.25,
          coatr=0.3)
    n.bump(v, 0.35, 0.004)
    return n.m


@cached
def chocolate(col='#2a1109', rough=0.25):
    n = N('choc')
    v = n.noise(n.coord('Object'), 30, 4)
    n.set(base=srgb(col), rough=n.rng(v, 0.3, 0.7, rough - 0.05, rough + 0.12), sss=0.1, sss_scale=0.004, coat=0.3, coatr=0.2)
    n.bump(v, 0.08, 0.002)
    return n.m


@cached
def shade(col='#f2dfbf', glow=2.5, light='#ffb469'):
    """Lamp-shade fabric glowing from inside, hotter in the middle (object-space z 0..1 via generated)."""
    n = N('shade')
    s = n.node('SeparateXYZ')
    n.link(n.coord('Generated'), s.inputs[0])
    g = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', s.outputs[2], 0.45)), 1.35))
    w = n.wave(n.coord('Object'), 160, 1, 'Z', 1)
    n.set(base=srgb(col), rough=0.9, emit=n.mix(0.35, srgb(light), srgb(col), 'MULTIPLY'),
          emits=n.math('MULTIPLY', n.math('MULTIPLY', g, glow), n.rng(w, 0, 1, 0.92, 1.05)))
    return n.m


@cached
def etched(col='#dfe7e4', rough=0.45):
    n = N('etched')
    n.set(base=srgb(col), rough=rough, trans=0.9, ior=1.2)
    return n.m


@cached
def wicker(col='#8a5a2c'):
    n = N('wicker')
    c = srgb(col)
    v = n.noise(n.coord('Object'), 30, 4)
    n.set(base=n.mix(n.rng(v, 0.3, 0.7, 0, 1), c, tuple(x * 0.4 for x in c)), rough=0.6, coat=0.1)
    return n.m


@cached
def image(path, rough=0.5, emit_strength=0.0, coat=0.0):
    n = N('img')
    t = n.node('TexImage')
    t.image = bpy.data.images.load(path, check_existing=True)
    n.link(n.coord('UV'), t.inputs[0])
    n.set(base=t.outputs[0], rough=rough, coat=coat)
    if emit_strength:
        n.set(emit=t.outputs[0], emits=emit_strength)
    return n.m


@cached
def brick(c1='#5d2c1e', c2='#7d4430', mortar='#3b352f', scale=1.0):
    n = N('brick')
    b = n.node('TexBrick')
    b.inputs['Color1'].default_value = (*srgb(c1), 1)
    b.inputs['Color2'].default_value = (*srgb(c2), 1)
    b.inputs['Mortar'].default_value = (*srgb(mortar), 1)
    b.inputs['Scale'].default_value = 4.4 * scale
    b.inputs['Mortar Size'].default_value = 0.018
    co = n.coord('UV')
    n.link(co, b.inputs['Vector'])
    v = n.noise(n.coord('Object'), 12, 6)
    n.set(base=n.mix(n.rng(v, 0.35, 0.75, 0, 0.6), b.outputs[0], (0.02, 0.012, 0.01)), rough=0.9)
    n.bump(b.outputs[1], -0.6, 0.006)
    return n.m


@cached
def stars_night(top='#050a1e', bot='#17305e', density=220, glow=1.5):
    """Night-sky backdrop, gradient over generated z, with pin-prick stars."""
    n = N('night')
    s = n.node('SeparateXYZ')
    n.link(n.coord('Generated'), s.inputs[0])
    col = n.mix(s.outputs[2], bot, top)
    v = n.voronoi(n.coord('Object'), density / 14)
    st = n.rng(v, 0.0, 0.055, 1, 0)
    sz = n.noise(n.coord('Object'), 5, 1)
    st = n.math('MULTIPLY', st, n.rng(sz, 0.4, 0.7, 0.1, 1))
    n.set(base=col, rough=0.9, emit=n.mix(st, tuple(x * 0.12 for x in srgb(bot)), '#fff2d8'), emits=n.rng(st, 0, 1, 0.35, 4 * glow))
    return n.m
