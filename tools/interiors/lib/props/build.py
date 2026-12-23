"""Stage architecture: raked floor, walls, panelling, frames, drapes, plinths, shelves, light tracks."""
from ..core import *
from .. import mats as M


class Stage:
    """Tapered theatre set. fz(y) is the floor height at depth y."""

    def __init__(self, floor, wall, side=None, ceil=None, rake=0.28, taper=0.16, drop=0.10, back=2.36, spec=SPEC):
        # these four numbers are baked into relief.glsl's `box`: do not vary them per window
        self.rake, self.taper, self.drop, self.back, self.spec = rake, taper, drop, back, spec
        w, h = spec.w / 2, spec.h
        e = 0.06
        side = side or wall
        ceil = ceil or side
        b = back + 0.03
        self.halfw = lambda y: w - taper * y / back
        self.fz = lambda y: rake * y / back
        self.cz = lambda y: h - drop * y / back
        hw, fz, cz = self.halfw(b), self.fz(b), self.cz(b)
        mesh('floor', [(-w - e, -0.02, -0.0025), (w + e, -0.02, -0.0025), (hw + e, b, fz), (-hw - e, b, fz)], [(0, 1, 2, 3)], floor, None,
             [(-w, 0), (w, 0), (hw, b), (-hw, b)])
        mesh('back', [(-hw - .05, back, fz - .1), (hw + .05, back, fz - .1), (hw + .05, back, cz + .1), (-hw - .05, back, cz + .1)], [(0, 1, 2, 3)], wall, None,
             [(-hw, 0), (hw, 0), (hw, cz), (-hw, cz)])
        for s in (-1, 1):
            mesh('side', [(s * w, 0, -.1), (s * hw, b, -.1), (s * hw, b, h), (s * w, 0, h)], [(0, 1, 2, 3)], side, None, [(0, 0), (b, 0), (b, h), (0, h)])
        mesh('ceil', [(-w - e, 0, h), (w + e, 0, h), (hw + e, b, cz), (-hw - e, b, cz)], [(0, 1, 2, 3)], ceil, None, [(-w, 0), (w, 0), (hw, b), (-hw, b)])
        # dark world outside
        k = M.plain('#020202', 0.9)
        for s in (-1, 1):
            mesh('mask', [(s * (w + .01), -0.05, -.3), (s * (w + .01), b, -.3), (s * (w + .01), b, h + .3), (s * (w + .01), -0.05, h + .3)], [(0, 1, 2, 3)], k, None)

    def put(self, ob, x, y, rot=0.0, dz=0.0, scale=None):
        ob.location = (x, y, self.fz(y) + dz)
        ob.rotation_euler[2] += math.radians(rot)
        if scale:
            ob.scale = (scale,) * 3
        return ob


MOULD = [(0.0, 0.0), (0.004, 0.012), (0.012, 0.018), (0.020, 0.014), (0.026, 0.006), (0.034, 0.009), (0.042, 0.004), (0.045, 0.0)]
PICTURE = [(-0.004, 0.004), (0.0, 0.012), (0.008, 0.014), (0.014, 0.022), (0.030, 0.034), (0.044, 0.036), (0.052, 0.030), (0.056, 0.016), (0.062, 0.014), (0.062, 0.0)]


def frame(w, h, mat, profile=MOULD, scale=1.0, loc=(0, 0, 0), arch=0, inset=False):
    """Mitred moulding round a rectangle (or arched top), standing proud of the wall toward -y. Origin at centre."""
    pr = np.array(profile) * scale
    s = -1 if inset else 1
    rings = []
    if arch:
        n = 24
        r = w / 2
        for o, f in pr:
            o = o * s
            a = np.linspace(0, pi, n)
            pts = [(-(r + o), -h / 2 - o), (r + o, -h / 2 - o)] + [((r + o) * math.cos(t), h / 2 - r + (r + o) * math.sin(t)) for t in a]
            rings.append([(x, -f, z) for x, z in pts])
    else:
        for o, f in pr:
            o = o * s
            rings.append([(x * (w / 2 + o), -f, z * (h / 2 + o)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    ob = loft(rings, mat, 'frame', cap=False, angle=20 if not arch else 32)
    return place(ob, loc)


def panelling(st, mat, cols=5, dado=0.85, y=None, top=True, gap=0.09, gilt=None, skirt_h=0.16, cornice=True):
    """Classic boiserie across the back wall."""
    y = y or st.back
    hw = st.halfw(y)
    f, c = st.fz(y), st.cz(y)
    W = 2 * hw
    cw = W / cols
    obs = []
    z0 = f + skirt_h + gap
    for i in range(cols):
        x = -hw + cw * (i + 0.5)
        if dado:
            obs.append(frame(cw - 2 * gap, dado - gap - skirt_h - 0.05, mat, loc=(x, y, (z0 + f + dado - 0.05) / 2)))
        z1 = f + (dado + 0.06 + gap * 0.7 if dado else skirt_h + gap)
        z2 = c - (0.17 if cornice else 0.08) - gap * 0.6
        obs.append(frame(cw - 2 * gap, z2 - z1, mat, loc=(x, y, (z1 + z2) / 2)))
        if gilt:
            obs.append(frame(cw - 2 * gap - 0.05, z2 - z1 - 0.05, gilt, [(0, 0), (0.002, 0.006), (0.006, 0.006), (0.008, 0)], loc=(x, y, (z1 + z2) / 2)))
    rail = [(0, 0), (0.0, 0.012), (0.012, 0.02), (0.03, 0.026), (0.04, 0.018), (0.052, 0.012), (0.056, 0)]

    def strip(prof, z, up=1):
        V = [[(-hw - .02, y - p[1], z + up * p[0]), (hw + .02, y - p[1], z + up * p[0])] for p in prof]
        return loft(V, mat, 'strip', closed_ring=False, cap=False, angle=25)
    if dado:
        obs.append(strip(rail, f + dado))
    obs.append(strip([(0, 0.02), (skirt_h * 0.7, 0.02), (skirt_h * 0.78, 0.014), (skirt_h * 0.9, 0.012), (skirt_h, 0.0)], f))
    if cornice:
        obs.append(strip([(0, 0.11), (0.015, 0.11), (0.03, 0.085), (0.055, 0.06), (0.075, 0.05), (0.08, 0.032), (0.10, 0.028), (0.13, 0.012), (0.15, 0.010), (0.155, 0)], c, -1))
    return obs


def pilaster(h, w, mat, d=0.05):
    obs = [box(w, d, h, mat, 0.004)]
    for k in range(5):
        x = (k - 2) * w * 0.16
        obs.append(place(lathe([(0.0, 0), (w * 0.045, 0.01), (w * 0.045, h * 0.78), (0, h * 0.78 + .01)], mat, 12), (x, -d / 2, h * 0.09)))
    obs += [box(w * 1.2, d * 1.4, 0.10, mat, 0.008), box(w * 1.12, d * 1.25, 0.03, mat, 0.01, loc=(0, 0, 0.10)),
            box(w * 1.2, d * 1.4, 0.05, mat, 0.012, loc=(0, 0, h - 0.05)), box(w * 1.12, d * 1.2, 0.02, mat, 0.008, loc=(0, 0, h - 0.10))]
    return group(obs, 'pilaster')


def drape(w, h, mat, folds=9, amp=0.045, seed=0, gather=None, side=1, thick=0.0):
    """Pleated curtain, top at z=h. gather=(z, factor): tied back toward `side`."""
    nu, nv = folds * 16, 60

    def fn(U, V):
        z = h * (1 - V)
        ph = U * folds * TAU + 0.8 * noise1(U * folds * 0.5, seed)
        a = amp * (0.75 + 0.35 * noise1(U * folds + 7, seed + 1)) * (0.6 + 0.4 * np.clip(V * 2.0, 0, 1))
        y = a * np.sign(np.sin(ph)) * np.abs(np.sin(ph)) ** 0.75
        x = (U - 0.5) * w + 0.012 * np.cos(ph) + 0.012 * noise1(V * 3 + U * 4, seed + 2)
        if gather:
            zg, f = gather
            k = np.where(z > zg, np.clip((h - z) / (h - zg), 0, 1) ** 1.8, np.clip(1 - (zg - z) / (zg * 1.6), 0.45, 1))
            edge = side * w / 2
            x = edge + (x - edge) * (1 - k * (1 - f))
            y = y * (1 + 0.6 * k) - 0.05 * k * np.sin(np.clip((h - z) / (h - zg), 0, 1) * pi) * (z > zg)
            z = z - 0.10 * k * np.abs(U - (1 if side > 0 else 0)) * (z > zg)
        return x, y, z
    return sheet(fn, nu, nv, mat, 'drape', thick, 180, uvscale=(w * 1.6, h))


def pelmet(w, mat, h=0.32, swags=3, trim=None):
    """Swagged valance."""
    obs = []
    sw = w / swags
    for i in range(swags):
        x0 = -w / 2 + sw * (i + 0.5)

        def fn(U, V, x0=x0):
            u = (U - 0.5) * 2
            sag = (1 - u ** 2)
            z = -V * h * (0.35 + 0.65 * sag) + 0.0
            y = -0.05 - 0.05 * np.sin(V * pi * 5.0 + 0.6) * (0.25 + 0.75 * sag) * 0.55 - 0.05 * sag * np.sin(V * pi)
            return x0 + u * sw * 0.53, y, z
        obs.append(sheet(fn, 40, 60, mat, thick=0.004))
        if trim:
            u = np.linspace(-1, 1, 40)
            obs.append(tube(np.stack([x0 + u * sw * 0.53, np.full(40, -0.06), -h * (0.35 + 0.65 * (1 - u ** 2))], -1), 0.008, trim))
    return group(obs, 'pelmet')


def plinth(w, d, h, mat, edge=0.006, cap=None):
    obs = [box(w, d, h, mat, edge, 3)]
    if cap:
        obs.append(box(w + 0.02, d + 0.02, 0.018, cap, 0.004, 2, loc=(0, 0, h)))
    return group(obs, 'plinth')


def drum(r, h, mat, cap=None):
    obs = [cyl(r, h, mat, 0.006, 72)]
    if cap:
        obs.append(cyl(r + 0.008, 0.014, cap, 0.004, 72, loc=(0, 0, h)))
    return group(obs, 'drum')


def shelf_unit(w, h, mat, shelves=5, d=0.26, back=None, led=None, led_w=0.6, bays=1, t=0.025, brackets=False, strength=9):
    """Open shelving, origin bottom centre of the front edge plane (runs back +y). Returns (group, [shelf z])."""
    obs = [box(w, 0.012, h, back or mat, 0.0, loc=(0, d - 0.006, 0))]
    for i in range(bays + 1):
        obs.append(box(t, d, h, mat, 0.003, loc=(-w / 2 + t / 2 + (w - t) * i / bays, d / 2, 0)))
    zs = []
    for i in range(shelves + 1):
        z = (h - t) * i / shelves
        zs.append(z + t)
        obs.append(box(w, d, t, mat, 0.003, loc=(0, d / 2, z)))
        if led and i > 0:
            obs.append(box(w - 2 * t, 0.012, 0.006, M.emit('#ffcf96', strength), 0, loc=(0, 0.03, z - 0.007)))
    return group(obs, 'shelves'), zs[:-1]


def track(st, n=5, y=0.22, mat=None, col='#ffd9a8'):
    """Visible lighting track heads at the top of the window (tiny glowing lenses)."""
    mat = mat or M.metal('black', 0.4)
    z = st.spec.h - 0.02
    obs = [box(st.spec.w * 0.94, 0.03, 0.022, mat, 0.002, loc=(0, y, z - 0.012))]
    for i in range(n):
        x = -st.spec.w * 0.42 + st.spec.w * 0.84 * i / (n - 1)
        obs.append(cyl(0.028, 0.10, mat, 0.003, 24, loc=(x, y, z - 0.10), rot=(24, 0, 0)))
    return obs


def arch_niche(w, h, d, mat, inner=None, rim=None):
    """Free-standing arch frame (arched opening w x h, depth d)."""
    n = 28
    r = w / 2
    a = np.linspace(0, pi, n)
    inn = [(r, 0)] + [(r * math.cos(t), h - r + r * math.sin(t)) for t in a] + [(-r, 0)]
    rings = [[(x, 0, z) for x, z in inn], [(x, d, z) for x, z in inn]]
    ob = loft(rings, inner or mat, 'arch', closed_ring=False, cap=False, angle=40)
    obs = [ob]
    if rim:
        t = 0.03
        out = [(r + t, 0)] + [((r + t) * math.cos(q), h - r + (r + t) * math.sin(q)) for q in a] + [(-r - t, 0)]
        R = [[(x, 0.0, z) for x, z in inn], [(x, -0.02, z) for x, z in inn], [(x, -0.02, z) for x, z in out], [(x, 0.0, z) for x, z in out]]
        obs.append(loft(R, rim, 'rim', closed_ring=False, cap=False, angle=30))
    return group(obs, 'arch')


def mirror(w, h, fmat, arch=0):
    g = M.metal('chrome', 0.03)
    if arch:
        r = w / 2
        a = np.linspace(0, pi, 24)
        poly = [(-r, -h / 2), (r, -h / 2)] + [(r * math.cos(t), h / 2 - r + r * math.sin(t)) for t in a]
        m = shape([poly], 0.004, g)
    else:
        m = box(w, 0.004, h, g, 0.0, base=False)
    return group([m, frame(w, h, fmat, PICTURE, arch=arch)], 'mirror')


def picture(w, h, img_mat, fmat, scale=0.7):
    q = mesh('pic', [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], img_mat, None, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return group([q, frame(w, h, fmat, PICTURE, scale)], 'picture')


def tiles(w, h, mat, tw=0.15, th=0.075, grout=None, offset=True, seed=0):
    """Glazed metro tiles as real bevelled geometry."""
    rs = np.random.RandomState(seed)
    m = box(tw - 0.004, 0.010, th - 0.004, mat, 0.004, 2)
    obs = [box(w, 0.004, h, grout or M.plain('#6b675f', 0.9), 0, loc=(0, 0.007, 0))]
    first = True
    for j in range(int(h / th) + 1):
        for i in range(int(w / tw) + 2):
            x = -w / 2 + tw * (i + (0.5 if offset and j % 2 else 0))
            if x > w / 2 or (j + 1) * th > h + 0.02:
                continue
            o = m if first else dup(m)
            first = False
            place(o, (x, 0, j * th), (rs.normal(0, 0.5), 0, 0))
            obs.append(o)
    return group(obs, 'tiles')


def bricks(w, h, mat, seed=0):
    return mesh('bricks', [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], mat, None, [(0, 0), (w, 0), (w, h), (0, h)])
