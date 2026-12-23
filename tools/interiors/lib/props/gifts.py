"""Wrapped boxes, crackers, candles, ornaments hung in space, paper snowflakes."""
from ..core import *
from .. import mats as M
from .soft import bow

_cache = {}


def gift(w=.3, d=.3, h=.2, paper=None, ribbon=None, style='cross', bow_size=None, seed=0, rw=None, bow_style=2, lid=False):
    """Wrapped box with ribbon and a real bow. Origin bottom centre."""
    rs = np.random.RandomState(seed)
    paper = paper or M.wrap('#7d0f1a')
    ribbon = ribbon or M.satin('#e2c27a')
    obs = [box(w, d, h, paper, .005, 3)]
    if lid:
        obs.append(box(w + .012, d + .012, min(.06, h * .35), paper, .004, 2, loc=(0, 0, h - min(.06, h * .35) + .004)))
        h = h + .004
    rw = rw or min(w, d, .5) * .13 + .008
    e = .0025 + (.006 if lid else 0)
    if style in ('cross', 'single'):
        obs.append(box(rw, d + 2 * e, h + 2 * e, ribbon, .0015, 1, loc=(0, 0, -e)))
    if style == 'cross':
        obs.append(box(w + 2 * e, rw, h + 2 * e, ribbon, .0015, 1, loc=(0, 0, -e)))
    if style == 'side':
        obs.append(box(rw, d + 2 * e, h + 2 * e, ribbon, .0015, 1, loc=(-w * .24, 0, -e)))
    if style:
        b = bow(bow_size or min(w, d) * .42, ribbon, .55, seed, bow_style)
        b.location = (-w * .24 if style == 'side' else 0, -d * .0 - .01, h + min(w, d) * .06)
        b.rotation_euler = (math.radians(-38), 0, rs.uniform(-.4, .4))
        obs.append(b)
    return group(obs, 'gift', rot=(0, 0, rs.uniform(-9, 9)))


def pile(specs, seed=0, spread=.02):
    """Vertical stack of gifts: specs = [(w,d,h,paper,ribbon,style)]."""
    rs = np.random.RandomState(seed)
    obs, z = [], 0
    for i, (w, d, h, p, r, s) in enumerate(specs):
        last = i == len(specs) - 1
        g = gift(w, d, h, p, r, s, seed=seed * 9 + i, bow_size=None if last else .001)
        if not last and s:
            for c in list(g.children):
                if c.name.startswith('bow'):
                    for k in list(c.children):
                        remove(k)
                    remove(c)
        g.location = (rs.uniform(-spread, spread), rs.uniform(-spread, spread), z)
        obs.append(g)
        z += h
    return group(obs, 'pile')


def snowflake(r=.1, mat=None, seed=0, depth=.0025, fold=True):
    """Six-fold cut-paper snowflake (alternating folded ribs), facing -y."""
    rs = np.random.RandomState(seed)
    mat = mat or M.paper('#f6f1e6', .8, .35)
    # half-arm outline in polar steps -> mirrored
    arm = [(0.0, .0)]
    w0 = rs.uniform(.045, .07)
    V, F = [], []

    def strip(p, q, w, w2=None):
        p, q = np.array(p), np.array(q)
        d = (q - p) / np.linalg.norm(q - p)
        s = np.array([-d[1], d[0]])
        w2 = w if w2 is None else w2
        i = len(V)
        rz = .16 * w
        V.extend([(*(p - s * w), 0), (*(p), -rz * 2.4), (*(p + s * w), 0), (*(q - s * w2), 0), (*(q), -rz * 2.4), (*(q + s * w2), 0)])
        F.extend([(i, i + 1, i + 4, i + 3), (i + 1, i + 2, i + 5, i + 4)])
    nb = rs.randint(2, 5)
    br = [(t, rs.uniform(.16, .40) * (1.1 - .6 * t)) for t in np.linspace(.32, .86, nb)]
    ring = rs.uniform(.22, .36)
    for k in range(6):
        a = pi / 2 + k * pi / 3
        c, s = math.cos(a), math.sin(a)
        R = lambda u, v: (c * u - s * v, s * u + c * v)
        strip(R(.0, 0), R(.98, 0), w0, w0 * .5)
        for t, l in br:
            for sg in (-1, 1):
                strip(R(t, 0), R(t + l * .62, sg * l * .72), w0 * .62, w0 * .35)
        a2 = a + pi / 3
        strip((ring * c, ring * s), (ring * math.cos(a2), ring * math.sin(a2)), w0 * .8)
        # tip diamond
        i = len(V)
        for u, v in ((.90, 0), (.98, .055), (1.08, 0), (.98, -.055)):
            V.append((*R(u, v), -.004))
        F.append((i, i + 1, i + 2, i + 3))
    V = np.array(V) * r
    V = np.stack([V[:, 0], V[:, 2], V[:, 1]], 1)
    o = mesh('flake', V, F, mat, None)
    m = o.modifiers.new('s', 'SOLIDIFY')
    m.thickness = depth
    return o


def rosette_fan(r=.12, mat=None, n=40):
    """Pleated paper rosette."""
    V, F = [(0, -.01, 0)], []
    for i in range(n):
        a = TAU * i / n
        k = .02 if i % 2 else -.02
        V.append((r * math.cos(a), k, r * math.sin(a)))
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    o = mesh('fan', V, F, mat or M.paper('#f0e6d2'), None)
    return o


def paper_star(r=.14, mat=None, mat2=None):
    from .green import star
    return star(r, mat or M.paper('#f3ead8', .8, .4), 5, .30, .40)


def candle(h=.2, r=.012, mat=None, holder=None, lit=True, taper=True, seed=0):
    """Taper or pillar candle with wick, flame and light."""
    mat = mat or M.wax('#f3ead6', .25)
    obs = [lathe([(0, 0), (r, 0), (r * 1.02, .003), (r * (.8 if taper else 1), h - .004), (r * (.7 if taper else .92), h), (r * .3, h - .003), (0, h - .003)], mat, 24)]
    if lit:
        obs.append(tube([(0, 0, h - .004), (.001, 0, h + .008)], .0008, M.plain('#0a0a0a')))
        fl = lathe([(0, 0), (.0040, .006), (.0052, .014), (.0032, .026), (0, .040)], M.bulb('#ffb14d', 55), 16, smooth_pts=20)
        fl.location = (0, 0, h + .003)
        obs.append(fl)
        p = point((0, -.0, h + .025), .55, CANDLE, .012)
        obs.append(p)
    return group(obs, 'candle')


def candlestick(h=.22, mat=None, candle_h=.2, lit=True, r=.05):
    mat = mat or M.metal('brass', .2)
    s = lathe([(0, 0), (r, 0), (r, .006), (r * .8, .012), (r * .35, .022), (r * .2, .04), (r * .3, .055), (r * .2, .07), (r * .17, h * .55), (r * .34, h * .62), (r * .2, h * .68),
               (r * .2, h * .85), (r * .42, h * .92), (r * .46, h * .93), (r * .3, h), (0, h)], mat, 40)
    c = candle(candle_h, .011, lit=lit)
    c.location = (0, 0, h - .01)
    return group([s, c], 'candlestick')


def candelabra(h=.42, arms=2, mat=None, candle_h=.2, span=.17):
    mat = mat or M.metal('silver', .15)
    obs = [candlestick(h, mat, candle_h)]
    for i in range(arms):
        for s in (-1, 1):
            sp = span * (1 + i) / arms
            z = h * (.62 + .1 * i)
            obs.append(tube(spline([(0, 0, z), (s * sp * .5, 0, z - .05), (s * sp, 0, z - .01), (s * sp, 0, z + .07)], 30), .0055, mat))
            cup = lathe([(0, 0), (.012, .004), (.026, .012), (.026, .015), (.012, .018), (.011, .035), (0, .035)], mat, 24)
            cup.location = (s * sp, 0, z + .06)
            obs.append(cup)
            c = candle(candle_h * .95, .0105)
            c.location = (s * sp, 0, z + .08)
            obs.append(c)
    return group(obs, 'candelabra')


def cracker(l=.30, r=.022, paper=None, band=None, seed=0):
    """Christmas cracker lying along x."""
    paper = paper or M.wrap('#0f4a34', '#e6c56e', 'thin', foil=.0)
    band = band or M.metal('gold', .25)
    prof = [(-.5, 1.12), (-.47, 1.0), (-.36, .95), (-.285, .42), (-.27, .38), (-.255, .5), (-.22, .98), (-.20, 1.0), (.20, 1.0), (.22, .98), (.255, .5), (.27, .38), (.285, .42), (.36, .95), (.47, 1.0), (.5, 1.12)]
    fl = lambda V, th, p: V * rad(1 + .12 * np.cos(11 * th)[None] * (np.abs(p[:, 1]) > .23 * l)[:, None], p)
    o = lathe([(q * r, x * l) for x, q in prof], paper, 44, fn=fl)
    obs = [o] + [lathe([(r * 1.0, x * l), (r * 1.03, x * l + .002), (r * 1.03, x * l + .012), (r * 1.0, x * l + .014)], band, 32) for x in (-.17, .12)]
    for x in (-.27, .27):
        obs.append(place(lathe([(r * .36, -.004), (r * .5, 0), (r * .36, .004)], band, 20), (0, 0, x * l)))
    g = group(obs, 'cr')
    g.rotation_euler = (0, pi / 2, 0)
    return group([g], 'cracker')


def hang(ob, z_top, mat=None, r=.0009):
    """Thread from an object up to the ceiling."""
    x, y, z = ob.location
    return nodepth(tube([(x, y, z), (x, y, z_top)], r, mat or M.plain('#cfcabd', .6), seg=4))


def tag(w=.05, h=.08, mat=None):
    return box(w, .0012, h, mat or M.paper('#efe6d2'), .0004)
