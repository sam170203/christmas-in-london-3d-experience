"""Walk-in cafe: 8 x 11 x 3.4 m, door and window at y = 0 (glTF z = 0), room running back to y = 11 (glTF z = -11).
   python3 cafe.py build            geometry, atlas UVs, saves $SCRATCH/cafe/cafe.blend
   python3 cafe.py look             three quick Cycles views  -> $SCRATCH/cafe/view_*.png
   python3 cafe.py bake [spp]       lightmap                  -> $SCRATCH/cafe/light.npy
   python3 cafe.py export           public/models/interiors/cafe.{glb,json,light.webp}"""
import json, math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import core
from lib.core import *
from lib import mats as M

D_ = f'{core.SCRATCH}/cafe'
OUT = f'{core.REPO}/public/models/interiors'
os.makedirs(D_, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
rs = np.random.RandomState(8)
LIGHTS, SEATS = [], []
DENS = {}          # object name prefix -> lightmap density class


# ------------------------------------------------------------------ materials
def pm(name, col=(1, 1, 1), rough=.5, metal=0.0, emit=0, tex=None, alpha=None, coat=0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    c = (*M.srgb(col), 1)
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = emit
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    if tex:
        i = t.nodes.new('ShaderNodeTexImage')
        i.image = bpy.data.images.load(tex, check_existing=True)
        t.links.new(i.outputs[0], b.inputs['Base Color'])
        if alpha == 'mask':
            t.links.new(i.outputs[1], b.inputs['Alpha'])
            m.surface_render_method = 'DITHERED'
        if emit:
            t.links.new(i.outputs[0], b.inputs['Emission Color'])
    elif alpha is not None:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    return m


PAL = {}


def pal(col, gloss=False):
    """Small solid-coloured things share one palette texture."""
    k = (col, gloss)
    if k not in PAL:
        PAL[k] = len(PAL)
    m = pm(f'pal_{PAL[k]}', col, .28 if gloss else .75)
    return m


def green(): return pm('paint_green', '#1f4034', .42)
def cream(): return pm('paint_cream', '#d9cba9', .6)
def ceilm(): return pm('paint_ceiling', '#e6dcc4', .85)
def brass(): return pm('metal_brass', '#c8963c', .24, 1)
def steel(): return pm('metal_steel', '#c9ccd0', .22, 1)
def wood(): return pm('tri_wood', '#5a3420', .45)
def woodl(): return pm('tri_wood_light', '#a87444', .5)
def marble(): return pm('marble', '#ffffff', .16, tex=f'{D_}/marble.png')
def velvet(): return pm('velvet_rust', '#8a3a1e', .85)
def black(): return pal('#17171a', True)
def glow(k=6): return pm('emit_lamp', '#ffd29a', 1, emit=k)


# ------------------------------------------------------------------ low-poly helpers
FINE = 1        # 2 for the few things right in front of the window seat


def ball(r, mat=None, loc=(0, 0, 0), seg=10, scale=(1, 1, 1), name='ball'):
    """Low-poly sphere sized to what can be seen of it."""
    e = r * max(scale)
    n = 4 if e < .013 else 5 if e < .020 else 6 if e < .045 else 8 if e < .06 else 12
    k = 1 if e < .020 else 2 if e < .045 else 3 if e < .06 else 6
    a = np.linspace(-pi / 2, pi / 2, k + 2)
    return place(lathe([(r * math.cos(t), r * math.sin(t)) for t in a], mat, n, name, angle=180), loc, (0, 0, 0), scale)


def lbox(w, d, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, base=True):
    return box(w, d, h, mat, bevel, 1, loc, tuple(rot), base=base)


def wire(pts, r, mat, n=5, closed=False, radii=None):
    P = np.asarray(pts, float)
    T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.maximum(np.linalg.norm(T, axis=1)[:, None], 1e-9)
    up = np.array([0, 0, 1.0]) if abs(T[:, 2]).mean() < .8 else np.array([0, 1.0, 0])
    A = np.cross(T, up)
    A /= np.maximum(np.linalg.norm(A, axis=1)[:, None], 1e-6)
    B_ = np.cross(T, A)
    a = np.linspace(0, TAU, n, endpoint=False)
    rr = r * (np.ones(len(P)) if radii is None else np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(radii)), radii))
    R = P[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B_[:, None])
    if closed:
        R = np.concatenate([R, R[:1]])
    return loft(R, mat, 'wire', True, not closed, 60)


def turn(p, mat, seg=14, **k):
    r = max(a for a, _ in p)
    n = max(5, min(seg, 6 if r < .04 else 7 if r < .062 else 11 if r < .09 else 8 if r < .14 else seg))
    return lathe(p, mat, n * FINE, **k)


def quad(w, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), uv=(0, 0, 1, 1), nm='card'):
    """Upright card facing -y, origin bottom centre."""
    o = mesh(nm, [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], mat, None, [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])
    return place(o, loc, rot)


def panel(u0, u1, z0, z1, mat, d=.022, m=.055):
    """Raised moulding rectangle with a slightly recessed field."""
    pr = [(0, 0), (.012, d), (.030, d * .8), (.044, d * .25), (m, 0)]
    V, F = [], []
    for (i, y) in pr:
        V += [(u0 + i, -y, z0 + i), (u1 - i, -y, z0 + i), (u1 - i, -y, z1 - i), (u0 + i, -y, z1 - i)]
    for r in range(len(pr) - 1):
        for k in range(4):
            a, b = r * 4 + k, r * 4 + (k + 1) % 4
            F.append((a, b, b + 4, a + 4))
    return mesh('panel', V, F, mat, 25)


def strip(u0, u1, prof, mat):
    """Moulding run along a wall; prof = [(out, z), ...]."""
    V = [(u, -o, z) for u in (u0, u1) for o, z in prof]
    n = len(prof)
    return mesh('mould', V, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], mat, 25)


def light(kind, loc, power, k=2700, size=.05, tgt=None, ang=100, blend=.8):
    LIGHTS.append(dict(kind=kind, loc=[float(x) for x in loc], power=power, k=k, size=size, tgt=tgt, ang=ang, blend=blend))


# ------------------------------------------------------------------ textures
def _font(n, w=400):
    from signs import font as f
    return f(n, w)


def textures():
    # herringbone oak
    n = 1024
    pw, pl = 64, 256                                  # plank in pixels; the tile is 1.28 m
    yy, xx = np.mgrid[0:n, 0:n]
    u, v = (xx + yy), (xx - yy)
    img = np.zeros((n, n, 3), np.float32)
    # 90-degree herringbone on an axis-aligned grid, then sheared through tileable coordinates
    k = pl // pw
    cx, cy = xx // pw, yy // pw
    q = (cx - cy) % (2 * k)
    hor = q < k
    ix = np.where(hor, cx - q, cx) % (n // pw)
    iy = np.where(hor, cy, cy - (2 * k - 1 - q)) % (n // pw)
    pid = ix * 131 + iy * 17 + hor * 7919
    r = np.random.RandomState(4)
    tone = r.rand(20000)[pid % 20000]
    along = np.where(hor, xx - (cx - q) * pw, yy - (cy - (2 * k - 1 - q)) * pw).astype(float)
    across = np.where(hor, yy % pw, xx % pw).astype(float)
    sd = (pid % 97) * 13.7
    g = noise1(across * .22 + sd + .6 * noise1(along * .012 + sd, 3, 2), 5, 3)
    fine = noise1(across * 1.3 + sd * 2, 7, 2)
    val = .78 + .30 * (tone - .5) + .12 * g + .06 * fine
    gap = np.minimum(np.minimum(across, pw - 1 - across), np.minimum(along, pl - 1 - along))
    val = val * np.clip(.35 + .4 * gap, 0, 1)
    col = np.array(M.srgb('#a06a3c')) * val[..., None] + (tone[..., None] - .5) * np.array([.03, .0, -.01])
    enc = lambda a: (np.clip(np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 0) ** (1 / 2.4) - .055), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(enc(col)).save(f'{D_}/floor.png')
    # marble
    m = 512
    yy, xx = np.mgrid[0:m, 0:m] / m
    w = noise1(xx * 3 + 1.5 * noise1(yy * 4, 3, 3), 8, 4) + noise1(yy * 3 + 1.3 * noise1(xx * 5, 9, 3), 2, 4)
    v = np.exp(-np.abs(np.sin((xx + yy * .6) * 5 + 2.4 * w)) * 9)
    c = np.array(M.srgb('#ece9e2')) * (1 - .45 * v[..., None]) - .02 * np.clip(w, 0, 1)[..., None]
    Image.fromarray(enc(c)).save(f'{D_}/marble.png')
    # chalkboards
    B_ = Image.new('RGB', (1024, 512), (24, 27, 26))
    ns = np.random.RandomState(2).normal(0, 1, (64, 128))
    sm = np.asarray(Image.fromarray(((ns - ns.min()) / np.ptp(ns) * 255).astype(np.uint8)).resize((1024, 512), Image.BICUBIC), float)[..., None]
    B_ = Image.fromarray((np.asarray(B_, float) + (sm - 128) * .10).clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(B_)
    ch, gd = (236, 232, 220), (240, 200, 120)
    F_ = lambda nme, s, w_=400: ImageFont.truetype(_font(nme, w_), s)
    d.text((256, 62), 'Warm Things', gd, F_('pacifico', 46), anchor='mm')
    for i, (a, b) in enumerate((('flat white', '3.4'), ('mulled apple', '3.8'), ('gingerbread latte', '4.2'), ('hot chocolate', '4.0'), ('spiced chai', '3.6'), ('english breakfast', '2.8'))):
        y = 128 + i * 56
        d.text((44, y), a, ch, F_('amatic-sc', 50, 700), anchor='lm')
        d.text((470, y), b, ch, F_('amatic-sc', 50, 700), anchor='rm')
        x0 = 54 + d.textlength(a, F_('amatic-sc', 50, 700))
        for x in range(int(x0), 404, 12):
            d.ellipse((x, y + 10, x + 2, y + 12), fill=(150, 146, 138))
    d.text((768, 62), 'Baked Today', gd, F_('pacifico', 46), anchor='mm')
    for i, (a, b) in enumerate((('mince pie', '2.6'), ('stollen', '3.2'), ('cheddar toastie', '6.5'), ('clementine cake', '3.9'), ('gingerbread friend', '2.4'))):
        y = 128 + i * 56
        d.text((556, y), a, ch, F_('amatic-sc', 50, 700), anchor='lm')
        d.text((982, y), b, ch, F_('amatic-sc', 50, 700), anchor='rm')
    d.text((768, 440), 'Merry Christmas!', (240, 150, 130), F_('pacifico', 44), anchor='mm')
    d.line((512, 30, 512, 482), fill=(120, 116, 108), width=2)
    B_.filter(ImageFilter.GaussianBlur(.6)).save(f'{D_}/board.png')
    # pictures: small prints in warm colours, painted here
    A = Image.new('RGB', (1024, 256))
    for i, (bg, fg, hi) in enumerate((('#20344a', '#d9b46a', '#f1e6cc'), ('#c9b48a', '#2f4a3a', '#8a2a20'), ('#7a2a20', '#efe2c4', '#e0a04a'), ('#e9dfc8', '#1d3a4a', '#b5442c'))):
        p = Image.new('RGB', (768, 768), bg)
        q = ImageDraw.Draw(p)
        r = np.random.RandomState(i)
        if i == 0:                                            # skyline and moon
            q.ellipse((470, 110, 620, 260), fill=hi)
            x = 0
            while x < 768:
                w_ = r.randint(40, 90); h_ = r.randint(150, 330)
                q.rectangle((x, 768 - h_, x + w_, 768), fill=fg)
                for a in range(x + 10, x + w_ - 12, 20):
                    for b in range(768 - h_ + 16, 750, 34):
                        q.rectangle((a, b, a + 8, b + 14), fill=bg)
                x += w_
            q.polygon([(180, 768), (180, 330), (205, 250), (230, 330), (230, 768)], fill=fg)
        elif i == 1:                                          # sprig
            q.line((384, 700, 384, 90), fill=fg, width=8)
            for k in range(11):
                y = 640 - k * 50; L = 210 - k * 14
                for s in (-1, 1):
                    q.polygon([(384, y), (384 + s * L * .5, y - 70), (384 + s * L, y - 90), (384 + s * L * .6, y - 30)], fill=fg)
                    if k % 2:
                        q.ellipse((384 + s * 40 - 14, y - 14, 384 + s * 40 + 14, y + 14), fill=hi)
        elif i == 2:                                          # cup
            q.pieslice((200, 200, 560, 700), 0, 180, fill=fg)
            q.arc((500, 420, 660, 570), -80, 110, fill=fg, width=26)
            q.rounded_rectangle((150, 690, 610, 712), 10, fill=fg)
            for k in range(3):
                q.line([(300 + 80 * k + 24 * math.sin(t / 14), 400 - t) for t in range(0, 220, 6)], fill=hi, width=12)
        else:                                                 # robin
            q.ellipse((210, 250, 560, 600), fill=fg)
            q.ellipse((230, 330, 430, 590), fill=hi)
            q.ellipse((250, 170, 430, 350), fill=fg)
            q.polygon([(255, 250), (190, 270), (258, 285)], fill='#c98a2c')
            q.polygon([(520, 470), (690, 560), (660, 600), (500, 560)], fill=fg)
            q.ellipse((300, 225, 325, 250), fill='#e9dfc8')
            q.line((120, 640, 660, 620), fill='#5a3a20', width=16)
            for a in (360, 420):
                q.line((a, 590, a - 8, 632), fill='#5a3a20', width=7)
        A.paste(p.resize((256, 256), Image.LANCZOS), (i * 256, 0))
    A.save(f'{D_}/art.png')
    # rug
    m = 512
    y, x = np.mgrid[0:m, 0:m] / m
    e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    c1, c2, c3, c4 = [np.array(M.srgb(c)) for c in ('#7a1f1a', '#1f2f45', '#cdb07a', '#b5562c')]
    p = np.abs(np.sin(x * pi * 14)) + np.abs(np.sin(y * pi * 20))
    md = np.abs(x - .5) * 1.5 + np.abs(y - .5)
    im = np.where((p > 1.55)[..., None], c3, c1)
    im = np.where(((md % .16) < .02)[..., None], c3, im)
    im = np.where((md < .16)[..., None], np.where((p > 1.2)[..., None], c4, c2), im)
    bd = (e < .13)
    im = np.where(bd[..., None], np.where((np.sin(x * pi * 28) * np.sin(y * pi * 28) > .35)[..., None], c4, c2), im)
    im = np.where(((np.abs(e - .13) < .008) | (np.abs(e - .03) < .008))[..., None], c3, im)
    im = im * (.8 + .25 * np.random.RandomState(1).rand(m, m)[..., None])
    Image.fromarray(enc(im)).save(f'{D_}/rug.png')


def foliage():
    """Fir spray and garland cards, rendered from the full-detail props in the window library."""
    from lib.props import green as G
    for nm, w, h, rx, ry in (('fir', 1.0, 1.0, 512, 512), ('garland', 2.0, .36, 1024, 184)):
        core.reset(seed=3)
        core.SPEC.__dict__.update(w=w, h=h, depth=2.0, rx=rx, ry=ry)
        world((.5, .5, .52), 1.0)
        if nm == 'fir':
            # a fir branch: stem with two ranks of twigs, longest in the middle
            q = np.random.RandomState(5)
            pr = G.twigs()
            top = group([], 'fir')
            wire([(0, .5, 0), (.01, .5, .5), (0, .5, .96)], .008, pal('#4a3322'), 5, radii=[1.4, .9, .3])
            for i in range(46):
                t = i / 45
                z = .04 + .84 * t
                L_ = (.17 + .27 * math.sin(pi * min(t * .9 + .18, 1)) ** 1.1) * q.uniform(.85, 1.1)
                sd = -1 if i % 2 else 1
                ang = math.radians(56 - 22 * t + q.normal(0, 5))
                d = np.array([sd * math.sin(ang), q.normal(0, .22), math.cos(ang)])
                for k in range(3):                            # each side shoot is a few twigs end to end
                    G._put(pr[(i + k) % 4], np.array([0, .5, z]) + d * L_ * k / 3, d + q.normal(0, .06, 3) * k, q, L_ / 3 / .17 * 1.7, top)
            for k in range(5):
                G._put(pr[k % 4], np.array([0, .5, .78 + .03 * k]), np.array([q.normal(0, .16), q.normal(0, .2), 1]), q, 1.0, top)
        else:
            G.garland([(x, .5, .18 + .012 * math.sin(x * 9)) for x in np.linspace(-1.06, 1.06, 14)], 1.0, 3, False, None, .15)
        area((-.8, -1.6, 2.2), (0, .5, .4), (1, 1), 26, kelvin(4200))
        core.bake_modifiers()
        s = bpy.context.scene
        s.render.film_transparent = True
        s.render.image_settings.file_format = 'PNG'
        s.render.image_settings.color_mode = 'RGBA'
        s.view_settings.view_transform = 'Standard'
        core.camera()
        s.render.resolution_x, s.render.resolution_y = rx, ry
        s.cycles.samples = 48
        s.render.filepath = f'{D_}/{nm}.png'
        bpy.ops.render.render(write_still=True)
        a = np.asarray(Image.open(f'{D_}/{nm}.png')).astype(np.float32)
        # spread colour under the transparent texels so mip-maps have no dark fringe
        import cv2
        al = a[..., 3:] / 255
        num, den = a[..., :3] * al, al
        o = a[..., :3].copy()
        for sg in (2, 6, 20):
            nb, db = cv2.GaussianBlur(num, (0, 0), sg), cv2.GaussianBlur(den, (0, 0), sg)
            db = db[..., None] if db.ndim == 2 else db
            o = np.where(al > .5, a[..., :3], np.where(db > .02, nb / np.maximum(db, 1e-4), o))
        al = np.clip((al - .12) * 1.5, 0, 1)
        Image.fromarray(np.concatenate([o, al * 255], -1).clip(0, 255).astype(np.uint8)).save(f'{D_}/{nm}.png')


# ------------------------------------------------------------------ furniture
def chair(x, y, r, seat=None, pad=None):
    w = wood()
    P = lambda *p: spline(p, 5)
    o = [turn([(0, .455), (.19, .455), (.205, .445), (.205, .428), (.19, .42)], w, 16),
         turn([(0, .462), (.17, .460), (.185, .450)], pad or pal('#b98a4a'), 14)]
    for sx in (-1, 1):
        o.append(wire(P((sx * .155, -.15, .43), (sx * .175, -.175, .22), (sx * .195, -.20, 0)), .015, w, 5))
        o.append(wire(P((sx * .150, .15, .43), (sx * .165, .185, .22), (sx * .185, .24, 0)), .015, w, 5))
    o.append(wire(spline([(-.165, .13, .43), (-.185, .19, .66), (-.15, .235, .86), (0, .25, .925), (.15, .235, .86), (.185, .19, .66), (.165, .13, .43)], 13), .014, w, 5))
    o.append(wire(spline([(-.095, .15, .45), (-.105, .20, .64), (0, .235, .81), (.105, .20, .64), (.095, .15, .45)], 9), .010, w, 4))
    a = np.linspace(0, TAU, 12, endpoint=False)
    o.append(wire(np.stack([.155 * np.cos(a), .155 * np.sin(a), 0 * a + .26], 1), .009, w, 4, True))
    group(o, 'chair', (x, y, 0), (0, 0, r))


def seat(x, y, r, z=.46):
    SEATS.append((x, y, z, r))


def table(x, y, r=.33, h=.735, top=None, setting=2, seed=0):
    q = np.random.RandomState(seed)
    o = [turn([(0, h), (r - .006, h), (r, h - .006), (r, h - .020), (r - .008, h - .026), (0, h - .026)], top or marble(), 20),
         turn([(r + .001, h - .004), (r + .004, h - .008), (r + .004, h - .020), (r + .001, h - .024)], brass(), 20),
         turn([(0, h - .03), (.10, h - .03), (.045, h - .06), (.026, h - .14), (.024, .30), (.040, .20), (.028, .12), (.05, .055), (0, .05)], pal('#1a1a1c', True), 12)]
    for k in range(4):
        a = TAU * k / 4 + .4
        o.append(wire([(.03 * math.cos(a), .03 * math.sin(a), .09), (.14 * math.cos(a), .14 * math.sin(a), .055), (.25 * math.cos(a), .25 * math.sin(a), .012)], .018, pal('#1a1a1c', True), 5, radii=[1, .8, 1.1]))
    g = group(o, 'table', (x, y, 0))
    for k in range(setting):
        a = q.uniform(0, .6) + TAU * k / max(setting, 1) + (0 if setting != 2 else 0)
        cup(x + .17 * math.cos(a), y + .17 * math.sin(a), h, q.uniform(0, 6), q.rand() < .3)
    candle_(x + .02, y + .03, h, .07)
    if q.rand() < .75:
        a = q.uniform(0, 6)
        plate_(x + .15 * math.cos(a + 1.6), y + .15 * math.sin(a + 1.6), h, q.randint(5))
    sprig(x - .09, y + .10, h, .13, q.uniform(0, 360))
    return g


def cup(x, y, z, r=0, saucer_only=False):
    por = pal('#f1ece0', True)
    o = [turn([(0, .004), (.045, .005), (.070, .014), (.071, .016), (.045, .009), (.02, .008), (0, .008)], por, 14)]
    if not saucer_only:
        o += [turn([(.018, .009), (.034, .022), (.041, .060), (.043, .064), (.040, .063), (.037, .050), (0, .050)], por, 14),
              turn([(0, .0515), (.0375, .0515)], pal(['#6a3a1c', '#d9b48a', '#3a1c0e'][int(r * 10) % 3], True), 12),
              wire(spline([(.038, 0, .052), (.060, 0, .052), (.058, 0, .030), (.034, 0, .026)], 7), .0036, por, 4)]
    group(o, 'cup', (x, y, z), (0, 0, math.degrees(r)))


def plate_(x, y, z, k):
    o = [turn([(0, .004), (.055, .005), (.085, .014), (.086, .016), (.055, .010), (0, .009)], pal('#f1ece0', True), 16)]
    g = group(o, 'plate', (x, y, z))
    bake_item(k, x, y, z + .010, 1.0)


def bake_item(k, x, y, z, s=1.0, r=None):
    """Croissant, cupcake, mince pie, macarons, slice of cake, biscuit."""
    r = rs.uniform(0, 360) if r is None else r
    if k == 0:
        t = np.linspace(-1, 1, 11)
        P = np.stack([.055 * np.sin(t * 1.35), .040 * np.cos(t * 1.35) - .025, 0 * t + .020], 1)
        rad_ = [.35, .62, .74, 1.0, .98, 1.25, .98, 1.0, .74, .62, .35]
        o = [wire(P, .021, pal('#b8712c'), 7, radii=rad_)]
    elif k == 1:
        c = ['#f0d9c8', '#e0a0a4', '#f3ead6'][rs.randint(3)]
        o = [turn([(0, 0), (.024, 0), (.033, .034), (0, .036)], pal('#6a3a20'), 10), turn([(.036, .034), (.034, .046), (.022, .056), (.024, .060), (.010, .072), (0, .078)], pal(c), 10), ball(.006, pal('#a5101c', True), (0, 0, .080), 6)]
    elif k == 2:
        o = [turn([(0, 0), (.026, 0), (.037, .020), (.038, .024), (.030, .026), (0, .030)], pal('#c98a44'), 12), place(shape([[(.018 * math.cos(a) * (1 if i % 2 else .45), .018 * math.sin(a) * (1 if i % 2 else .45)) for i, a in enumerate(np.linspace(0, TAU, 10, endpoint=False))]], .003, pal('#d9a058'), plane='XY'), (0, 0, .030))]
    elif k == 3:
        o = []
        for i, c in enumerate(('#d98a9a', '#b8c98a', '#e8c37a')):
            o.append(place(turn([(0, 0), (.019, .001), (.021, .008), (.018, .010), (.018, .013), (.021, .015), (.019, .022), (0, .024)], pal(c), 10), (.024 * math.cos(i * 2.1), .024 * math.sin(i * 2.1), 0)))
    elif k == 4:
        a = np.linspace(-.35, .35, 5)
        top = [(0, 0)] + [(.10 * math.sin(q), .10 * math.cos(q)) for q in a]
        o = []
        for z0, h, c in ((0, .022, '#8a5228'), (.022, .008, '#f3ead6'), (.030, .022, '#8a5228'), (.052, .008, '#f7f0e0')):
            s_ = shape([top], h, pal(c), plane='XY')
            s_.location = (0, -.05, z0 + h / 2)
            o.append(s_)
    else:
        o = [shape([[(-.012, 0), (-.004, .03), (-.03, .036), (-.03, .046), (-.010, .048), (-.013, .066), (0, .076), (.013, .066), (.010, .048), (.03, .046), (.03, .036), (.004, .03), (.012, 0), (.004, 0), (0, .014), (-.004, 0)]], .007, pal('#9a5a28'))]
    group(o, 'bake', (x, y, z), (0, 0, r), s)


def candle_(x, y, z, h=.09, holder=True):
    o = [turn([(.0, h), (.017, h), (.018, h - .004), (.018, .004), (0, .004)], pal('#f3e6cc'), 10), place(ball(.006, pm('emit_flame', '#ffc070', 1, emit=22), seg=6), (0, 0, h + .016), scale=(1, 1, 2.1))]
    if holder:
        o.append(turn([(.0, .0), (.034, .001), (.036, .006), (.030, .012), (.036, .060), (.037, .062), (.033, .060), (.027, .012)], pm('glass_votive', '#ffcf9a', .05, alpha=.25), 12))
    group(o, 'candle', (x, y, z))


def sprig(x, y, z, s, r):
    quad(s, s, fir_(), (x, y, z + .012), (-84, 0, r), nm='leaf')
    for k in range(2):
        ball(.006, pal('#b3101c', True), (x + .012 * math.cos(k * 2), y + .012 * math.sin(k * 2), z + .014), 6)


def fir_():
    return pm('fir', '#ffffff', .8, tex=f'{D_}/fir.png', alpha='mask')


def garl_():
    return pm('garland', '#ffffff', .8, tex=f'{D_}/garland.png', alpha='mask')


def bulb_(p, r, mat):
    r *= 1.35
    a = [(r, 0, -r * .6), (-r * .5, r * .87, -r * .6), (-r * .5, -r * .87, -r * .6), (0, 0, r)]
    mesh('bulb', a, [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)], mat, 180).location = p


def garland(pts, w=.22, bulbs=.11, baub=.42, seed=0, col=('#b3101c', '#d9a441')):
    """Three crossed ribbons of the garland card along a path, with bulbs and small baubles."""
    q = np.random.RandomState(seed)
    P = spline(pts, max(6, int(np.linalg.norm(np.diff(np.asarray(pts, float), axis=0), axis=1).sum() / .11)))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    A = np.cross(T, [0, 0, 1.0])
    A /= np.maximum(np.linalg.norm(A, axis=1)[:, None], 1e-6)
    B_ = np.cross(T, A)
    for k in range(2):
        a = pi * k / 2 + .6
        N_ = math.cos(a) * A + math.sin(a) * B_
        V = np.stack([P - N_ * w / 2, P + N_ * w / 2], 1).reshape(-1, 3)
        uv = np.stack([np.repeat(L / (w / .36 * 2) + k * .37, 2), np.tile([0, 1], len(P))], 1)
        mesh('leaf', V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(P) - 1)], garl_(), None, uv)
    em = pm('emit_fairy', '#ffbe6e', 1, emit=26)
    for s in np.arange(.04, L[-1], bulbs * 1.8):
        c = np.array([np.interp(s, L, P[:, i]) for i in range(3)]) + q.normal(0, 1, 3) * w * .23
        bulb_(c, .0095, em)
    for s in np.arange(.2, L[-1], baub):
        c = np.array([np.interp(s, L, P[:, i]) for i in range(3)])
        ball(q.uniform(.022, .034), pal(col[q.randint(len(col))], True) if q.rand() < .7 else pm('gold_leaf', '#d9a441', .2, 1), c + [q.normal(0, .02), q.normal(0, .02), -w * .22], 10)
    for s in np.arange(.5, L[-1], 1.1):
        c = np.array([np.interp(s, L, P[:, i]) for i in range(3)])
        light('point', c, 2.2, 2200, .06)


def bow(x, y, z, s=.16, mat=None, r=(0, 0, 0)):
    m = mat or pal('#9a1019')
    o = []
    for q in (-1, 1):
        t = np.linspace(0, 1, 9)
        P = np.stack([q * s * np.sin(t * pi) * (1 + .1 * t), 0 * t, s * .55 * np.sin(t * TAU) * .8 + .02 * s], 1)
        o.append(sheet(lambda U, V, P=P: (np.interp(U, t, P[:, 0]), (V - .5) * s * .34 * (.35 + .65 * np.sin(U * pi)), np.interp(U, t, P[:, 2])), 9, 2, m))
        o.append(sheet(lambda U, V, q=q: (q * s * (.10 + .42 * V) + (U - .5) * s * .26, .006 * np.sin(V * 6), -s * 1.15 * V), 2, 4, m))
    o.append(ball(s * .13, m, seg=8))
    group(o, 'bow', (x, y, z), r)


def pendant(x, y, z, kind='dome', power=26, drop=None):
    br = brass()
    if kind == 'dome':
        o = [turn([(.012, .19), (.05, .185), (.10, .15), (.155, .07), (.168, 0), (.172, -.004), (.166, -.004), (.150, .066), (.095, .142), (.03, .17)], br, 16),
             place(ball(.042, glow(), seg=12), (0, 0, .060)), turn([(.0, .25), (.018, .245), (.020, .19), (0, .19)], br, 10)]
    else:
        o = [place(ball(.125, pm('emit_globe', '#ffd9a6', 1, emit=3.2), seg=18), (0, 0, .06)), turn([(0, .25), (.03, .245), (.05, .19), (.052, .172), (0, .172)], br, 14)]
    o.append(wire([(0, 0, .24), (0, 0, 3.36 - z)], .006, br, 4))
    o.append(turn([(0, 3.40 - z), (.055, 3.40 - z), (.055, 3.385 - z), (.02, 3.36 - z), (0, 3.36 - z)], br, 12))
    group(o, 'pendant', (x, y, z))
    if kind == 'dome':
        light('spot', (x, y, z + .02), power * 1.5, 2650, .05, (x, y, 0), 135, .9)
        light('point', (x, y, z - .06), power * .22, 2650, .05)
    else:
        light('point', (x, y, z + .06), power, 2650, .12)


def book(w, h, d, mat, loc, rot=(0, 0, 0)):
    lbox(w, d, h, mat, loc, rot)


def books(x0, x1, y, z, seed, hmax=.26, ax='x', sgn=1):
    q = np.random.RandomState(seed)
    cols = ['#5a1a1a', '#1f3a30', '#22304a', '#8a5a24', '#c9b48a', '#3a2a20', '#6a2a3a', '#2c4a4a', '#a8743a', '#e0d4b8']
    x = x0
    while x < x1 - .02:
        w = q.uniform(.018, .042)
        if q.rand() < .04:
            x += q.uniform(.05, .14)
            continue
        h = q.uniform(.66, 1) * hmax
        d = q.uniform(.13, .17)
        m = pal(cols[q.randint(10)])
        if ax == 'x':
            lbox(w * .96, d, h, m, (x + w / 2, y, z))
        else:
            lbox(d, w * .96, h, m, (y, x + w / 2, z))
        x += w


# ------------------------------------------------------------------ the room
def wall_side(sx):
    """Panelled long wall; built facing -y along u = 0..11 then turned."""
    g = []
    u0, u1 = 0, 11
    gr, cr = green(), cream()
    g.append(mesh('wall', [(u0, 0, 0), (u1, 0, 0), (u1, 0, 2.50), (u0, 0, 2.50)], [(0, 1, 2, 3)], gr, None))
    g.append(mesh('wall', [(u0, 0, 2.50), (u1, 0, 2.50), (u1, 0, 3.4), (u0, 0, 3.4)], [(0, 1, 2, 3)], cr, None))
    n = 11
    for i in range(n):
        a, b = i * 1.0 + .07, (i + 1) * 1.0 - .07
        g.append(panel(a, b, .24, .86, gr))
        g.append(panel(a, b, 1.06, 2.36, gr))
    return g


def mouldings(u0, u1):
    gr, cr = green(), cream()
    return [strip(u0, u1, [(0, .17), (.012, .165), (.022, .15), (.024, 0)], gr),
            strip(u0, u1, [(0, 1.02), (.030, 1.01), (.042, .99), (.034, .965), (.014, .945), (0, .93)], gr),
            strip(u0, u1, [(0, 2.56), (.050, 2.555), (.055, 2.53), (.030, 2.50), (.012, 2.46), (0, 2.45)], gr),
            strip(u0, u1, [(.16, 3.40), (.15, 3.37), (.10, 3.34), (.055, 3.28), (.045, 3.22), (.02, 3.20), (0, 3.18)], cr)]


def build():
    core.reset(seed=8)
    textures()
    if not (os.path.exists(f'{D_}/fir.png') and os.path.exists(f'{D_}/garland.png')):
        foliage()
        core.reset(seed=8)
    gr, cr, br, wd = green(), cream(), brass(), wood()
    # shell
    mesh('floor', [(-4, -.18, 0), (4, -.18, 0), (4, 11, 0), (-4, 11, 0)], [(0, 1, 2, 3)], pm('floor', '#ffffff', .32, tex=f'{D_}/floor.png'), None, [(-4 / 1.28, 0), (4 / 1.28, 0), (4 / 1.28, 11.18 / 1.28), (-4 / 1.28, 11.18 / 1.28)])
    mesh('ceiling', [(-4, 0, 3.4), (-4, 11, 3.4), (4, 11, 3.4), (4, 0, 3.4)], [(0, 1, 2, 3)], ceilm(), None)
    for y in (2.75, 5.5, 8.25):                                    # downstand beams
        lbox(8, .24, .16, cr, (0, y, 3.24), bevel=.012)
    group(wall_side(-1) + mouldings(0, 11), 'left', (-4, 0, 0), (0, 0, 90))
    group(wall_side(1) + mouldings(0, 11), 'right', (4, 11, 0), (0, 0, -90))
    bk = [mesh('wall', [(-4, 0, 0), (4, 0, 0), (4, 0, 2.5), (-4, 0, 2.5)], [(0, 1, 2, 3)], gr, None), mesh('wall', [(-4, 0, 2.5), (4, 0, 2.5), (4, 0, 3.4), (-4, 0, 3.4)], [(0, 1, 2, 3)], cr, None)] + mouldings(-4, 4)
    for a, b in ((-3.93, -3.07), (3.07, 3.93)):
        bk += [panel(a, b, .24, .86, gr), panel(a, b, 1.06, 2.36, gr)]
    group(bk, 'back', (0, 11, 0))

    # ------- shopfront, seen from both sides
    T_ = .18
    fz, tz = .56, 2.62                                             # stallriser and transom heights
    def front(w, h, x, z, d=T_, m=gr, b=.006):
        lbox(w, d, h, m, (x, -d / 2, z), bevel=b)
    for s in (-1, 1):
        front(3.26, fz, s * 2.37, 0)
        front(3.36, .06, s * 2.33, fz, .26)                       # sill
        for x in (.62, 2.36, 3.92):
            front(.12 if x != 2.36 else .06, 3.4 if x != 2.36 else tz - fz, s * x, 0 if x != 2.36 else fz, T_ if x != 2.36 else .08)
        for z, h in ((tz, .07), (2.20, .045)):
            front(3.26, h, s * 2.32, z, .10)
        for a, b in ((.72, 1.50), (1.56, 2.30), (2.42, 3.12), (3.16, 3.84)):
            group([panel(a, b, .10, .46, gr)], 'p', (0, 0, 0)).scale = (s, 1, 1)
            o = group([panel(a, b, .10, .46, gr)], 'p', (0, -T_, 0))
            o.scale = (s, 1, 1)
        gl = pm('glass_window', '#dfeeea', .03, alpha=.10)
        for a, b in ((.68, 2.33), (2.39, 3.86)):
            mesh('glass', [(s * a, -.09, fz + .06), (s * b, -.09, fz + .06), (s * b, -.09, tz), (s * a, -.09, tz)], [(0, 1, 2, 3)], gl, None)
        for x in np.linspace(.62, 3.92, 9)[1:-1]:                 # little lights over the transom
            front(.022, tz - 2.2, s * x, 2.22, .05, b=0)
    front(1.36, .07, 0, 2.38, .16)
    mesh('glass', [(-.56, -.09, 2.45), (.56, -.09, 2.45), (.56, -.09, 2.72), (-.56, -.09, 2.72)], [(0, 1, 2, 3)], gl, None)
    front(8, .68, 0, 2.72, .20)                                    # fascia
    front(8.0, .08, 0, 3.34, .34)
    lbox(1.12, .50, .012, pal('#4a3a28'), (0, .42, 0), bevel=.004)  # doormat
    lbox(1.14, .22, .02, pm('metal_brass'), (0, -.09, -.008))
    # door, standing open against the inside of the left-hand window
    dr = [lbox(.10, .045, 2.34, gr, (.05, 0, 0), bevel=.004), lbox(.10, .045, 2.34, gr, (1.03, 0, 0), bevel=.004), lbox(.90, .045, .62, gr, (.54, 0, 0), bevel=.004), lbox(.90, .045, .12, gr, (.54, 0, 2.22), bevel=.004),
          mesh('glass', [(.10, 0, .62), (.98, 0, .62), (.98, 0, 2.22), (.10, 0, 2.22)], [(0, 1, 2, 3)], gl, None), panel(.16, .92, .10, .54, gr)]
    dr[-1].location = (0, -.023, 0)
    p2 = panel(.16, .92, .10, .54, gr)
    p2.rotation_euler = (0, 0, pi)
    p2.location = (1.08, .023, 0)
    for s in (-1, 1):
        dr.append(wire([(.98, s * .03, .98), (.98, s * .065, 1.0), (.98, s * .065, 1.36), (.98, s * .03, 1.38)], .010, br, 6))
    group(dr + [p2], 'door', (-.56, .03, .012), (0, 0, 96))
    wreath((-.56 - .06, .60, 1.52), .20, (0, 0, 96 + 180))

    # ------- banquette and tables down the left side
    y0, y1 = 1.55, 7.6
    vl = velvet()
    lbox(.50, y1 - y0, .30, wd, (-3.72, (y0 + y1) / 2, 0), bevel=.006)
    n = 6
    for i in range(n):
        yy = y0 + (i + .5) * (y1 - y0) / n
        lbox(.56, (y1 - y0) / n - .012, .15, vl, (-3.70, yy, .30), bevel=.045)
        b = lbox(.13, (y1 - y0) / n - .012, .52, vl, (-3.90, yy, .47), (0, -8, 0), bevel=.045)
        for dy in (-.25, 0, .25):
            for dz in (.16, .36):
                ball(.013, br, (-3.815 - dz * .10, yy + dy + (.125 if dz > .3 else 0), .47 + dz), 6)
    lbox(.16, y1 - y0 + .06, .05, wd, (-3.92, (y0 + y1) / 2, 1.005), bevel=.01)
    for i, yy in enumerate((2.15, 3.65, 5.15, 6.75)):
        table(-3.10, yy, .33, seed=i + 1)
        chair(-2.48, yy + .02, -84 + 7 * i)
        if i in (0, 2):
            seat(-2.48, yy, 90)
    for i, (yy, c, r) in enumerate(((1.80, '#c98a2c', 12), (3.0, '#1f4a44', -14), (4.45, '#efe2c8', 8), (5.9, '#c98a2c', -10), (7.2, '#8a1a22', 10))):
        o = sheet(lambda U, V: ((U - .5) * .38, 0 * U, (V - .5) * .38), 7, 7, pal(c), 'cush')
        vv = o.data.vertices
        for v in vv:
            e = (1 - (abs(v.co.x) / .19) ** 3) * (1 - (abs(v.co.z) / .19) ** 3)
            v.co.y = -.075 * max(e, 0) ** .5
            v.co.x *= 1 - .12 * (abs(v.co.z) / .19 < .7)
        o2 = dup(o)
        o2.scale = (1, -1, 1)
        group([o, o2], 'cushion', (-3.74, yy, .67), (-8, r, 90))
    # pictures and brass wall lights
    for i, yy in enumerate((1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5)):
        if i % 2 == 0:
            k = i // 2
            art = quad(.46, .46, pm('art', '#ffffff', .5, tex=f'{D_}/art.png'), uv=(k / 4, 0, (k + 1) / 4, 1))
            fr = panel(-.27, .27, -.04, .50, pm('gold_frame', '#c9973e', .3, 1), .035, .045)
            mt = quad(.54, .54, pal('#efe6d2'), (0, .004, -.04))
            art.location = (0, -.008, 0)
            group([art, fr, mt], 'pic', (-3.965, yy, 1.50), (0, 0, 90))
        else:
            wall_light(-3.97, yy, 1.86, 90)
    # mirror between
    # ------- counter on the right
    cx, c0, c1 = 2.10, 3.10, 8.10
    L = c1 - c0
    lbox(.52, L, .98, gr, (cx, (c0 + c1) / 2, .05), bevel=.004)
    lbox(.44, L - .08, .06, pal('#17171a'), (cx, (c0 + c1) / 2, 0))
    pn = [panel(i * L / 8 + .05, (i + 1) * L / 8 - .05, .16, .88, gr) for i in range(8)]
    group(pn, 'cp', (cx - .262, c1, 0), (0, 0, -90))
    lbox(.74, L + .10, .04, marble(), (cx, (c0 + c1) / 2, 1.03), bevel=.008)
    wire([(cx - .40, c0, .17), (cx - .40, c1, .17)], .019, br, 8)
    for y in np.linspace(c0 + .3, c1 - .3, 5):
        wire([(cx - .26, y, .17), (cx - .40, y, .17)], .012, br, 5)
    # return end panel
    ct = 1.07
    pastry_case(cx - .02, 4.15, ct)
    espresso_(cx + .06, 6.55, ct)
    grinder(cx + .10, 7.18, ct)
    grinder(cx + .10, 7.42, ct)
    till(cx + .02, 5.45, ct)
    for i, (y, k) in enumerate(((3.36, 0), (5.12, 1), (7.78, 2))):
        dome_cake(cx - .02 if i else cx - .10, y, ct, k)
    for i in range(2):
        for j in range(3 - i):
            o = turn([(.018, .0), (.034, .013), (.041, .051), (.043, .055), (.040, .054), (.034, .016), (0, .010)], pal('#f1ece0', True), 12)
            place(o, (cx + .20, 6.02 + .09 * j, ct + .052 * i))
    jar(cx - .22, 5.72, ct, .055, .17, '#d9a45a')
    vase(cx - .16, 7.62, ct)
    garland([(cx - .39, c0 + .05, .96)] + [(cx - .42, c0 + .05 + (L - .1) * t, .96 - .17 * abs(math.sin(t * pi * 4))) for t in np.linspace(.03, .97, 25)] + [(cx - .39, c1 - .05, .96)], .20, .12, .5, 4)
    for t in (0, .25, .5, .75, 1):
        bow(cx - .46, c0 + .05 + (L - .1) * t, .95, .12, None, (0, 0, 90))
    # back-bar: cupboards, shelves, tiles
    lbox(.46, L + .3, .86, gr, (3.76, (c0 + c1) / 2, 0), bevel=.004)
    lbox(.50, L + .34, .04, woodl(), (3.74, (c0 + c1) / 2, .86), bevel=.006)
    group([panel(i * (L + .3) / 8 + .04, (i + 1) * (L + .3) / 8 - .04, .10, .80, gr) for i in range(8)], 'cp', (3.525, c1 + .15, 0), (0, 0, -90))
    mesh('tiles', [(3.985, c1 + .15, .90), (3.985, c0 - .15, .90), (3.985, c0 - .15, 2.42), (3.985, c1 + .15, 2.42)], [(0, 1, 2, 3)], pm('tiles', '#ffffff', .18, tex=_tiles()), None, [(0, 0), ((L + .3) / .6, 0), ((L + .3) / .6, 1.52 / .6), (0, 1.52 / .6)])
    for z in (1.36, 1.74):
        lbox(.26, L, .035, woodl(), (3.85, (c0 + c1) / 2, z), bevel=.004)
        for y in np.linspace(c0 + .2, c1 - .2, 6):
            wire([(3.98, y, z - .15), (3.90, y, z - .10), (3.76, y, z)], .008, br, 5)
    stock(3.85, c0 + .06, c1 - .06, (1.395, 1.775), .90)
    # chalkboard menus over the shelves
    for k, y in enumerate((4.55, 6.65)):
        b_ = quad(1.62, .62, pm('board', '#ffffff', .85, tex=f'{D_}/board.png'), uv=(k / 2, 0, (k + 1) / 2, 1)) if False else quad(1.02, 1.02 * 1.0, pm('board', '#ffffff', .85, tex=f'{D_}/board.png'), uv=(k / 2, 0, (k + 1) / 2, 1))
        fr = panel(-.56, .56, -.05, 1.07, wd, .03, .06)
        b_.location = (0, -.006, 0)
        b_.scale = (1, 1, .84)
        fr.scale = (1, 1, .84)
        group([b_, fr], 'menu', (3.62, y, 2.10), (-14, 0, -90))
        light('spot', (2.7, y, 3.1), 26, 3000, .04, (3.62, y, 2.5), 62, .7)
        wire(spline([(3.60, y, 3.06), (3.35, y, 3.16), (3.12, y, 3.10)], 8), .009, br, 5)
        place(turn([(.0, .08), (.02, .075), (.045, .0), (.038, .0)], br, 12), (3.10, y, 3.03), (0, 38, 0))

    # ------- fireplace end
    fireplace_(0, 11)
    for s in (-1, 1):
        shelves(s * 2.15, 10.84, 1.44, s)
    armchair(-1.05, 9.35, -146, '#8a3a1e')
    armchair(1.10, 9.30, 148, '#24504a')
    table(0, 9.05, .30, .50, woodl(), 2, 21)
    seat(-1.05, 9.35, 34, .44)
    seat(1.10, 9.30, -32, .44)
    rug = mesh('rug', [(-1.7, 8.2, .012), (1.7, 8.2, .012), (1.7, 10.3, .012), (-1.7, 10.3, .012)], [(0, 1, 2, 3)], pm('rug', '#ffffff', .95, tex=f'{D_}/rug.png'), None, [(0, 0), (1, 0), (1, 1), (0, 1)])
    lbox(3.44, 2.14, .010, pal('#cdb07a'), (0, 9.25, 0))
    # ------- tree in the far left corner
    tree(-3.0, 9.35, 2.72, 1.02)
    # ------- floor tables
    for i, (x, y) in enumerate(((-.55, 3.25), (-.35, 5.35), (-.60, 7.25))):
        table(x, y, .36, seed=i + 11)
        a0 = [15, -20, 30][i]
        for k in range(2 if i != 1 else 3):
            a = math.radians(a0 + (180 if i != 1 else 120) * k)
            chair(x + .62 * math.cos(a), y + .62 * math.sin(a), math.degrees(a) - 90)
            if k == 0 and i < 2:
                seat(x + .62 * math.cos(a), y + .62 * math.sin(a), math.degrees(a) + 90 + 180 - 180)
    # window seat: high bar with stools, right of the door
    lbox(2.9, .34, .05, woodl(), (2.36, .30, 1.0), bevel=.008)
    for x in (1.0, 3.72):
        lbox(.05, .28, 1.0, gr, (x, .28, 0), bevel=.004)
    for i, x in enumerate((1.45, 2.36, 3.27)):
        stool(x, .82)
    global FINE
    FINE = 2
    cup(1.6, .28, 1.05, 1)
    cup(2.24, .36, 1.05, 2)
    plate_(2.50, .37, 1.05, 0)
    candle_(2.06, .24, 1.05)
    candle_(2.70, .22, 1.05, .07)
    poins(2.94, .25, 1.05)
    FINE = 1
    # left window: presents and a small tree
    lbox(2.6, .62, .46, gr, (-2.36, .36, 0), bevel=.006)
    lbox(2.66, .66, .03, woodl(), (-2.36, .36, .46), bevel=.004)
    for i, (x, y, w, h, c, r) in enumerate(((-3.3, .36, .34, .24, '#9a1019', 12), (-3.28, .36, .22, .16, '#e6d8b8', -14), (-2.85, .28, .26, .34, '#1f4a3a', 6), (-1.55, .34, .36, .20, '#c9983e', -8), (-1.52, .34, .24, .14, '#9a1019', 16), (-1.95, .26, .20, .20, '#e6d8b8', 20))):
        gift_(x, y, .49 + (.24 if i == 1 else .20 if i == 4 else 0), w, h, c, ['#d9b46a', '#9a1019', '#d9b46a', '#9a1019', '#efe2c8', '#1f4a3a'][i], r)
    tree(-2.40, .40, 1.05, .34, .49, False, 5)
    # swags over both windows, along the beams and the picture rails
    for s in (-1, 1):
        garland([(s * (.7 + 3.2 * t), .16, 2.66 - .17 * abs(math.sin(t * pi * 3))) for t in np.linspace(0, 1, 19)], .24, .11, .45, 6 + s)
    for y in (2.75, 5.5, 8.25):
        garland([(-3.9 + 7.8 * t, y - .15, 3.24 - .20 * abs(math.sin(t * pi * 5))) for t in np.linspace(0, 1, 31)], .22, .13, .6, int(y))
    garland([(-3.9, .3 + 8.0 * t, 2.60 - .16 * abs(math.sin(t * pi * 6))) for t in np.linspace(0, 1, 37)], .20, .13, .55, 31)
    # ------- lamps
    for y in (3.75, 4.85, 6.0, 7.2):
        pendant(cx - .06, y, 1.96, 'dome', 34)
    for x, y in ((-.55, 3.25), (-.35, 5.35), (-.60, 7.25)):
        pendant(x, y, 2.02, 'globe', 30)
    for y in (2.15, 5.15):
        pendant(-3.10, y, 2.02, 'dome', 24)
    pendant(-3.10, 3.65, 2.02, 'dome', 24)
    pendant(-3.10, 6.75, 2.02, 'dome', 24)
    pendant(2.36, .95, 2.06, 'globe', 22)
    pendant(0, 1.45, 2.42, 'globe', 26)
    # paper stars in the window
    for x, z, r in ((-3.1, 1.95, .17), (-1.5, 2.02, .14), (1.35, 1.98, .15), (3.25, 1.92, .17)):
        star_(x, .10, z, r)
    # soft general light, as bounced from everything we did not model
    light('area', (0, 3.6, 3.15), 34, 2750, (6, 6), (0, 3.6, 0))
    light('area', (0, 8.6, 3.15), 24, 2700, (6, 3), (0, 8.6, 0))
    light('area', (-2.4, -.7, 1.9), 14, 5200, (3, 1.8), (-2.4, 3, .8))
    light('area', (2.4, -.7, 1.9), 14, 5200, (3, 1.8), (2.4, 3, .8))


def _tiles():
    p = f'{D_}/tiles.png'
    n = 256
    y, x = np.mgrid[0:n, 0:n]
    row = y // 32
    xx = (x + (row % 2) * 32) % 256
    e = np.minimum(np.minimum(xx % 64, 63 - xx % 64), np.minimum(y % 32, 31 - y % 32))
    r = np.random.RandomState(3).uniform(.9, 1.03, (8, 5))[row, np.minimum(xx // 64, 4)]
    c = np.array([226, 224, 208]) * r[..., None]
    c = np.where((e < 1)[..., None], [150, 146, 132], c * np.clip(.93 + .03 * e, 0, 1)[..., None])
    Image.fromarray(c.clip(0, 255).astype(np.uint8)).save(p)
    return p


def wall_light(x, y, z, r):
    br = brass()
    o = [turn([(0, .0), (.045, 0), (.05, .006), (.03, .016), (0, .018)], br, 14)]
    o[0].rotation_euler = (pi / 2, 0, 0)
    for s in (-1, 1):
        o.append(wire(spline([(0, -.01, 0), (s * .07, -.05, -.05), (s * .13, -.09, -.02), (s * .135, -.09, .03)], 8), .007, br, 5))
        o.append(place(turn([(.036, 0), (.045, .012), (.068, .10), (.066, .10), (.042, .012)], pm('emit_shade', '#ffc98a', 1, emit=2.4), 14), (s * .135, -.09, .035)))
        q = math.radians(r)
        lx, ly = s * .135, -.09
        light('point', (x + lx * math.cos(q) - ly * math.sin(q), y + lx * math.sin(q) + ly * math.cos(q), z + .10), 6, 2500, .04)
    group(o, 'sconce', (x, y, z), (0, 0, r))


def wreath(loc, r, rot):
    a = np.linspace(0, TAU, 13)
    o0 = set(bpy.data.objects)
    garland([(r * math.cos(q), 0, r * math.sin(q)) for q in a], r * .8, .10, .22, 3)
    bow(0, -.05, -r * .95, r * .55)
    n = [o for o in bpy.data.objects if o not in o0 and o.parent is None]
    group(n, 'wreath', loc, rot)


def poins(x, y, z):
    o = [turn([(0, 0), (.05, 0), (.065, .10), (.068, .105), (.058, .10), (0, .09)], pal('#a4532c'), 12)]
    for k in range(22):
        a, e = k * 2.4, .5 - .022 * k
        l = .13 - .003 * k
        c = pal('#2a4a2c') if k < 7 else pal('#b3101c')
        p = mesh('petal', [(0, 0, 0), (-.026, l * .5, .012), (0, l, -.006), (.026, l * .5, .012)], [(0, 3, 2, 1)], c, None)
        place(p, (0, 0, .13 + .003 * k), (math.degrees(.75 - e * 1.2), 0, math.degrees(a)))
        o.append(p)
    group(o, 'poins', (x, y, z))


def star_(x, y, z, r):
    m = pm('emit_star', '#ffbe72', 1, emit=1.7)
    V, F = [(0, -r * .36, 0), (0, r * .36, 0)], []
    for k in range(12):
        a = TAU * k / 12 + pi / 2
        q = r if k % 2 == 0 else r * .42
        V.append((q * math.cos(a), 0, q * math.sin(a)))
    for k in range(12):
        a, b = 2 + k, 2 + (k + 1) % 12
        F += [(0, a, b), (1, b, a)]
    group([mesh('star', V, F, m, None), wire([(0, 0, r), (0, 0, 2.62 - z)], .0015, black(), 3)], 'pstar', (x, y, z))
    light('point', (x, y + .02, z), 3, 2300, .1)


def stool(x, y):
    br = brass()
    o = [turn([(0, .74), (.155, .735), (.17, .715), (.168, .69), (0, .685)], velvet(), 16)]
    for k in range(4):
        a = TAU * k / 4 + pi / 4
        o.append(wire([(.12 * math.cos(a), .12 * math.sin(a), .69), (.20 * math.cos(a), .20 * math.sin(a), 0)], .012, black(), 5))
    a = np.linspace(0, TAU, 16, endpoint=False)
    o.append(wire(np.stack([.176 * np.cos(a), .176 * np.sin(a), 0 * a + .26], 1), .009, br, 5, True))
    group(o, 'stool', (x, y, 0))


def gift_(x, y, z, w, h, c, rc, r):
    m, q = pal(c), pal(rc, True)
    o = [lbox(w, w * .82, h, m, bevel=.004), lbox(.03, w * .83, h * 1.012, q, (0, 0, -.0)), lbox(w * 1.01, .03, h * 1.012, q)]
    g = group(o, 'gift', (x, y, z), (0, 0, r))
    bow(x, y, z + h + .03, min(w * .26, .09), q, (0, 0, r + 20))


def soft(w, d, h, mat, loc, rot=(0, 0, 0), bevel=.05):
    return box(w, d, h, mat, bevel, 2, loc, tuple(rot))


def armchair(x, y, r, c):
    m = pm('velvet_' + c[1:], c, .85)
    o = [soft(.62, .60, .16, m, (0, 0, .28), bevel=.05), soft(.56, .56, .13, m, (0, -.03, .42), bevel=.05)]
    for s in (-1, 1):
        o.append(soft(.15, .64, .36, m, (s * .36, -.01, .26), bevel=.06))
        w_ = soft(.09, .24, .42, m, (s * .345, .20, .60), (0, 0, s * -14), bevel=.035)
        o.append(w_)
        for yy in (-.27, .25):
            o.append(place(turn([(.0, 0), (.014, 0), (.024, .12), (.026, .28), (0, .28)], wood(), 8), (s * .33, yy, 0)))
    o.append(soft(.64, .15, .76, m, (0, .29, .34), (-9, 0, 0), bevel=.06))
    for i in range(3):
        for j in range(3):
            o.append(ball(.012, m, (-.18 + .18 * i + (.09 if j == 1 else 0) - (.09 if j == 1 and i == 2 else 0), .205 + .035 * j, .62 + .15 * j), 6))
    group(o, 'armchair', (x, y, 0), (0, 0, r))


def jar(x, y, z, r, h, c, lid=True):
    o = [turn([(0, .006), (r * .92, .006), (r * .92, h * .78), (0, h * .80)], pal(c), 10), turn([(0, 0), (r * .95, 0), (r, .008), (r, h * .86), (r * .82, h * .94), (r * .82, h)], pm('glass_jar', '#eaf4f0', .04, alpha=.22), 12)]
    if lid:
        o.append(turn([(0, h * 1.10), (r * .3, h * 1.09), (r * .86, h * 1.03), (r * .86, h * .98), (0, h * .98)], brass(), 12))
    group(o, 'jar', (x, y, z))


def tin(x, y, z, r, h, c):
    group([turn([(0, 0), (r, 0), (r, h * .8), (r * 1.03, h * .8), (r * 1.03, h * .94), (r * .9, h), (0, h * 1.01)], pal(c, True), 12), turn([(r * 1.004, h * .28), (r * 1.004, h * .60)], pal('#efe2c4'), 12)], 'tin', (x, y, z))


def vase(x, y, z):
    o = [turn([(0, 0), (.035, 0), (.052, .05), (.038, .11), (.030, .14), (.036, .155), (.026, .14)], pal('#24504a', True), 12)]
    for k in range(7):
        a = k * .9
        o.append(quad(.17, .24, fir_(), (0, 0, .11), (rs.uniform(-28, 28), rs.uniform(-28, 28), math.degrees(a)), nm='leaf'))
    for k in range(9):
        a = k * 2.4
        o.append(ball(.010, pal('#b3101c', True), (.05 * math.cos(a), .05 * math.sin(a), .22 + .012 * (k % 4)), 6))
    group(o, 'vase', (x, y, z))


def stock(x, y0, y1, zs, zw):
    q = np.random.RandomState(6)
    cols = ['#6a3a1c', '#3a1c0c', '#c9a06a', '#8a4a20', '#d9b48a', '#5a2a16']
    tc = ['#1f4a3a', '#8a1a1a', '#c9902c', '#22304a', '#1a1a1c']
    for z in zs:
        y = y0
        while y < y1 - .10:
            k = q.randint(6)
            if k == 0:
                jar(x, y + .07, z, .058, q.uniform(.15, .22), cols[q.randint(6)])
                y += .135
            elif k in (1, 2):
                n = q.randint(2, 4)
                c = tc[q.randint(5)]
                for i in range(n):
                    tin(x, y + .055, z, .048, .17, c)
                    y += .108
            elif k == 3:
                for i in range(q.randint(2, 4)):
                    for j in range(q.randint(1, 4)):
                        place(turn([(.018, .0), (.034, .013), (.041, .051), (.043, .055), (.040, .054), (.034, .016), (0, .010)], pal(['#f1ece0', '#f1ece0', '#24504a'][q.randint(3)], True), 10), (x - .02, y + .05, z + .050 * j))
                    y += .095
            elif k == 4:
                c = ['#2a4a2c', '#5a2a10', '#8a1a22', '#c9902c'][q.randint(4)]
                for i in range(q.randint(2, 5)):
                    group([turn([(0, 0), (.034, 0), (.036, .01), (.036, .15), (.014, .20), (.013, .26), (0, .26)], pal(c, True), 10), turn([(.0365, .04), (.0365, .11)], pal('#efe2c4'), 10)], 'bottle', (x, y + .04, z))
                    y += .082
            else:
                group([turn([(0, 0), (.045, 0), (.058, .08), (.05, .08), (0, .07)], pal('#a4532c'), 10)] + [quad(.15, .20, fir_(), (0, 0, .06), (q.uniform(-30, 30), q.uniform(-20, 20), k_ * 60), nm='leaf') for k_ in range(4)], 'pot', (x, y + .08, z))
                y += .17
            y += q.uniform(.015, .05)
    # worktop
    for y in (3.25, 3.42, 3.62):
        jar(3.80, y, zw, .07, .24, cols[int(y * 10) % 6])
    lbox(.30, .22, .24, steel(), (3.80, 5.0, zw), bevel=.02)
    lbox(.34, .46, .34, black(), (3.76, 7.55, zw), bevel=.02)
    for i in range(4):
        lbox(.24, .15, .018, woodl(), (3.86 - .03 * i, 4.2 + .02 * i, zw + .1), (0, 74, 0), bevel=.004)
    for i in range(5):
        for j in range(4 - i // 2):
            place(turn([(0, .004), (.055, .005), (.095, .014), (.096, .016), (0, .008)], pal('#f1ece0', True), 14), (3.74, 5.6 + .22 * (i % 3), zw + .012 * j + .048 * (i // 3)))


def pastry_case(x, y, z):
    w, d, h = 1.55, .50, .44                                      # w runs along y
    br = brass()
    gl = pm('glass_case', '#e6f2ee', .03, alpha=.12)
    for a in (-1, 1):
        for b in (-1, 1):
            lbox(.016, .016, h, br, (x + a * d / 2, y + b * w / 2, z))
        lbox(.016, w, .016, br, (x + a * d / 2, y, z + h - .016))
        lbox(.016, w, .016, br, (x + a * d / 2, y, z))
        lbox(d, .016, .016, br, (x, y + a * w / 2, z + h - .016))
        lbox(d, .016, .016, br, (x, y + a * w / 2, z))
    X0, X1, Y0, Y1 = x - d / 2, x + d / 2, y - w / 2, y + w / 2
    mesh('glass', [(X0, Y1, z), (X0, Y0, z), (X0, Y0, z + h), (X0, Y1, z + h)], [(0, 1, 2, 3)], gl, None)
    mesh('glass', [(X0, Y0, z), (X1, Y0, z), (X1, Y0, z + h), (X0, Y0, z + h)], [(0, 1, 2, 3)], gl, None)
    mesh('glass', [(X1, Y1, z), (X0, Y1, z), (X0, Y1, z + h), (X1, Y1, z + h)], [(0, 1, 2, 3)], gl, None)
    mesh('glass', [(X0, Y0, z + h), (X1, Y0, z + h), (X1, Y1, z + h), (X0, Y1, z + h)], [(0, 1, 2, 3)], gl, None)
    mesh('glass', [(X0 + .02, Y0, z + .22), (X1, Y0, z + .22), (X1, Y1, z + .22), (X0 + .02, Y1, z + .22)], [(0, 1, 2, 3)], gl, None)
    lbox(d - .03, w - .03, .010, marble(), (x, y, z + .010))
    lbox(.012, w - .06, .010, pm('emit_led', '#ffe0b0', 1, emit=9), (X0 + .03, y, z + h - .028))
    light('area', (x, y, z + h - .03), 9, 2900, (.35, 1.4), (x, y, z))
    light('area', (x, y, z + .20), 5, 2900, (.35, 1.4), (x, y, z))
    for r, z0 in enumerate((z + .022, z + .224)):
        for i in range(9):
            for j in range(2):
                k = [(0, 0, 2, 2, 4, 4, 1, 1, 5), (1, 1, 3, 3, 3, 2, 2, 5, 5)][r][i]
                bake_item(k, X0 + .12 + j * .19, Y0 + .10 + i * .168 + rs.uniform(-.008, .008), z0, 1.18, rs.uniform(-14, 14) + (90 if k in (0, 5) else 0))


def dome_cake(x, y, z, k):
    por = pal('#f1ece0', True)
    o = [turn([(0, .0), (.06, 0), (.02, .02), (.014, .09), (.03, .105), (.13, .110), (.135, .118), (0, .116)], por, 18)]
    c = [('#8a5228', '#f7f0e0'), ('#3a1c0e', '#5a2a16'), ('#c98a44', '#f7f0e0')][k]
    o += [turn([(0, .118), (.092, .118), (.095, .124), (.095, .195), (0, .198)], pal(c[0]), 18), turn([(.097, .188), (.098, .200), (.090, .206), (0, .206)], pal(c[1]), 18)]
    for i in range(8):
        a = TAU * i / 8
        o.append(ball(.011, pal('#b3101c', True), (.072 * math.cos(a), .072 * math.sin(a), .212), 6))
    o.append(turn([(.122, .118), (.124, .20), (.10, .265), (.05, .295), (0, .302)], pm('glass_jar', '#eaf4f0', .04, alpha=.22), 18))
    o.append(ball(.013, brass(), (0, 0, .314), 8))
    group(o, 'cake', (x, y, z))


def espresso_(x, y, z):
    """Two-group machine, barista side to the wall (+x), its back to the room."""
    st, br = steel(), brass()
    o = [lbox(.46, .74, .10, st, (0, 0, .06), bevel=.012), lbox(.40, .74, .20, pal('#7a1a1a', True), (-.02, 0, .26), bevel=.03), lbox(.14, .72, .16, st, (-.15, 0, .13), bevel=.01),
         lbox(.42, .70, .012, st, (-.02, 0, .465)), lbox(.18, .62, .008, black(), (.13, 0, .162))]
    for a in (-1, 1):
        for b in (-1, 1):
            o.append(place(turn([(.018, 0), (.020, .06), (0, .06)], st, 8), (a * .18, b * .32, 0)))
        o.append(wire([(-.21, a * .34, .48), (-.21, a * .34, .52), (.16, a * .34, .52)], .006, br, 5))
        o.append(place(turn([(0, 0), (.032, 0), (.034, .06), (0, .06)], st, 12), (.12, a * .16, .22)))
        o.append(wire([(.13, a * .16, .21), (.30, a * .16, .20)], .011, black(), 6))
        o.append(wire(spline([(.17, a * .34, .30), (.23, a * .35, .26), (.23, a * .35, .15)], 6), .006, st, 5))
    o.append(wire([(-.21, -.34, .52), (-.21, .34, .52)], .006, br, 5))
    # brass eagle-less crest: a plain roundel and lettering plate on the room side
    q = turn([(0, .008), (.055, .008), (.062, .004), (.064, 0)], br, 18)
    q.rotation_euler = (0, -pi / 2, 0)
    q.location = (-.222, 0, .36)
    o.append(q)
    for i in range(6):
        for j in range(1):
            o.append(place(turn([(.018, .0), (.034, .013), (.041, .051), (.043, .055), (.040, .054), (.034, .016), (0, .010)], pal('#f1ece0', True), 10), (-.12 + .10 * j, -.27 + .108 * i, .477)))
    group(o, 'espresso', (x, y, z))


def grinder(x, y, z):
    group([lbox(.16, .17, .24, black(), (0, 0, 0), bevel=.02), turn([(.05, .24), (.045, .27), (.075, .40), (.078, .40), (.05, .26)], pm('glass_jar', '#eaf4f0', .04, alpha=.22), 12), turn([(0, .25), (.045, .27), (.066, .36), (0, .365)], pal('#3a1c0c'), 10), turn([(0, .43), (.05, .42), (.08, .405), (.08, .398), (0, .398)], black(), 12)], 'grinder', (x, y, z))


def till(x, y, z):
    a = lbox(.03, .30, .20, black(), (-.02, 0, .11), (0, 16, 0), bevel=.006)
    b = quad(.27, .165, pm('emit_screen', '#cfe0ea', 1, emit=.5), (0, 0, 0))
    b.rotation_euler = (0, 0, pi / 2)
    group([b], 'scr', (.012, 0, .13), (0, 16, 0))
    g = group([a, lbox(.10, .12, .11, steel(), (0, 0, 0), bevel=.01), bpy.data.objects['scr']], 'till', (x, y, z))
    lbox(.09, .16, .035, black(), (x - .22, y + .02, z), (0, -12, 0), bevel=.006)
    turnj = turn([(0, .0), (.04, 0), (.045, .09), (.040, .09), (0, .02)], pm('glass_jar', '#eaf4f0', .04, alpha=.22), 12)
    turnj.location = (x - .20, y - .20, z)
    for i in range(6):
        place(turn([(0, 0), (.012, 0), (.012, .002), (0, .002)], pm('gold_leaf', '#d9a441', .2, 1), 8), (x - .20 + .02 * math.cos(i), y - .20 + .02 * math.sin(i), z + .010 + .003 * i))


def fireplace_(x, y):
    st = pal('#e4dcc8')
    o = [lbox(.24, .20, 1.10, st, (-.76, -.10, 0), bevel=.008), lbox(.24, .20, 1.10, st, (.76, -.10, 0), bevel=.008), lbox(1.80, .22, .22, st, (0, -.11, .98), bevel=.008),
         lbox(2.0, .32, .05, st, (0, -.15, 1.20), bevel=.012), lbox(2.0, .55, .05, pal('#3a3634'), (0, -.28, 0), bevel=.006)]
    for s in (-1, 1):
        o.append(panel(s * .76 - .09, s * .76 + .09, .14, .92, st, .016, .04))
        o[-1].location = (0, -.20, 0)
        o.append(lbox(.28, .24, .10, st, (s * .76, -.11, 0), bevel=.006))
    bk = pm('tri_brick', '#4a2c22', .9)
    o += [mesh('firebox', [(-.64, -.02, 0), (.64, -.02, 0), (.64, -.02, .98), (-.64, -.02, .98)], [(0, 1, 2, 3)], bk, None)]
    g = black()
    o.append(lbox(.66, .24, .03, g, (0, -.17, .12)))
    for i in range(9):
        o.append(wire([(-.30 + .075 * i, -.29, .10), (-.30 + .075 * i, -.30, .30)], .007, g, 4))
    o += [wire([(-.32, -.30, .30), (.32, -.30, .30)], .009, brass(), 5)]
    q = np.random.RandomState(4)
    for i in range(7):
        a = q.uniform(-.25, .25)
        o.append(place(turn([(0, 0), (.030, 0), (.032, .34), (0, .34)], pal('#2a1a12'), 8), (-.16 + .05 * i * q.rand(), -.17 + q.uniform(-.05, .05), .17 + .035 * i), (0, 82 + q.uniform(-14, 14), q.uniform(-20, 20))))
    em = pm('emit_ember', '#ff5a18', 1, emit=7)
    for i in range(14):
        o.append(ball(.03, em, (q.uniform(-.26, .26), -.17 + q.uniform(-.08, .08), .155), scale=(1.1, .85, .6)))
    fl = pm('emit_fire', '#ff9a3a', 1, emit=8)
    for i in range(9):
        h = q.uniform(.14, .34)
        a = q.uniform(-.24, .24)
        t = np.linspace(0, 1, 6)
        w_ = q.uniform(.03, .055)
        L_ = [(a - w_ * math.sin(pi * min(s_ * .8 + .22, 1)) + .02 * math.sin(6 * s_ + i), -.16 + q.uniform(-.004, .004), .17 + h * s_) for s_ in t]
        R_ = [(a + w_ * math.sin(pi * min(s_ * .8 + .22, 1)) + .02 * math.sin(6 * s_ + i), -.16, .17 + h * s_) for s_ in t]
        o.append(mesh('flame', L_ + R_, [(k, k + 6, k + 7, k + 1) for k in range(5)], fl, None))
    # mirror above
    fr = panel(-.58, .58, 0, .98, pm('gold_frame', '#c9973e', .3, 1), .05, .08)
    mr = mesh('mirror', [(-.52, -.004, .06), (.52, -.004, .06), (.52, -.004, .92), (-.52, -.004, .92)], [(0, 1, 2, 3)], pm('metal_mirror', '#cfd4d2', .04, 1), None)
    o.append(group([fr, mr], 'mir', (0, -.03, 1.42)))
    group(o, 'fireplace', (x, y, 0))
    light('area', (x, y - .34, .34), 34, 1900, (.5, .3), (x, y - 2, .3))
    light('point', (x, y - .17, .40), 10, 1900, .10)
    garland([(x - 1.0, y - .30, .82), (x - .97, y - .31, 1.14), (x - .5, y - .24, 1.29), (x, y - .22, 1.31), (x + .5, y - .24, 1.29), (x + .97, y - .31, 1.14), (x + 1.0, y - .30, .80)], .26, .09, .34, 9)
    for i, (dx, h) in enumerate(((-.82, .22), (-.68, .30), (.68, .30), (.82, .22))):
        place(turn([(0, 0), (.036, 0), (.03, .012), (.010, .02), (.009, h - .02), (.020, h - .01), (.020, h), (0, h)], brass(), 10), (x + dx, y - .13, 1.25))
        group([turn([(0, 0), (.010, 0), (.0095, .20), (0, .20)], pal('#f3e6cc'), 8), place(ball(.006, pm('emit_flame', '#ffc070', 1, emit=22), seg=6), (0, 0, .216), scale=(1, 1, 2.1))], 'taper', (x + dx, y - .13, 1.25 + h))
        light('point', (x + dx, y - .16, 1.25 + h + .23), 2.0, 2000, .02)
    for i, dx in enumerate((-.48, -.16, .17, .50)):
        c = ['#9a1019', '#efe2c8', '#1f4a3a', '#c98a2c'][i]
        P = spline([(0, 0, 0), (0, 0, -.12), (0, 0, -.20), (.03, 0, -.255), (.10, 0, -.275), (.135, 0, -.275)], 10)
        s_ = wire(P, .050, pal(c), 8, radii=[1, .95, .92, .95, 1.05, .95, .8, .45])
        for v in s_.data.vertices:
            v.co.y *= .55
        cf = turn([(.050, -.05), (.057, -.045), (.058, .012), (.050, .016)], pal('#f4efe4' if i != 1 else '#9a1019'), 10)
        cf.scale = (1, .62, 1)
        group([s_, cf], 'stocking', (x + dx, y - .33, 1.14), (0, [5, -4, 3, -6][i], 0))


def shelves(x, y, w, s):
    wd = wood()
    h = 2.42
    for a in (-1, 1):
        lbox(.05, .32, h, wd, (x + a * w / 2, y, 0), bevel=.003)
    lbox(w, .02, h, green(), (x, y + .15, 0))
    zs = (.08, .52, .92, 1.30, 1.68, 2.04)
    for z in zs + (h - .03,):
        lbox(w, .30, .028, wd, (x, y, z - .028), bevel=.002)
    lbox(w + .14, .38, .06, wd, (x, y - .01, h), bevel=.012)
    q = np.random.RandomState(int(x * 10) + 60)
    for i, z in enumerate(zs):
        hm = min((zs + (h,))[i + 1] - z - .06, .30)
        if i in (2, 4) and True:
            m = x + (-.32 if (i == 2) == (s > 0) else .32)
            if m < x:
                books(m + .24, x + w / 2 - .04, y - .02, z, i + 7 + int(x), hm)
            else:
                books(x - w / 2 + .04, m - .24, y - .02, z, i + 9 + int(x), hm)
            if i == 2:
                poins(m, y - .02, z)
            else:
                candle_(m - .07, y - .05, z, .10)
                candle_(m + .06, y - .02, z, .07)
                light('point', (m, y - .12, z + .16), 2.2, 2000, .03)
        else:
            books(x - w / 2 + .04, x + w / 2 - .04, y - .02, z, i * 5 + int(x) + 3, hm)
    garland([(x - w / 2 - .05 + (w + .1) * t, y - .20, h + .02 - .10 * abs(math.sin(t * pi * 2))) for t in np.linspace(0, 1, 11)], .20, .11, .4, int(x) + 20)


def tree(x, y, h, r, z0=0, pot=True, seed=2):
    q = np.random.RandomState(seed)
    if pot:
        place(turn([(0, 0), (.20, 0), (.25, .30), (.262, .30), (.262, .33), (.235, .33), (0, .29)], pm('metal_brass'), 20), (x, y, z0))
        z0 += .24
        h -= .24
    wire([(x, y, z0), (x, y, z0 + h * .96)], .03 * h / 2.4, pal('#3a2618'), 6)
    n = int(210 * (1 if h > 1.5 else .45))
    for i in range(n):
        t = (i / n) ** 1.0
        t = 1 - math.sqrt(1 - t * .985)                           # even cover on a cone
        R = r * (1 - t) ** .92 + .03
        a = i * 2.39996 + q.normal(0, .12)
        L_ = R * q.uniform(.86, 1.10) + .10 * h / 2.6
        w_ = L_ * q.uniform(.62, .80) + .05
        droop = math.radians(100 + 14 * (1 - t) - 48 * t ** 3 + q.normal(0, 5))
        z = z0 + h * (.05 + .93 * t)
        o = quad(w_, L_, fir_(), nm='leaf')
        o.rotation_euler = Euler((-droop, q.normal(0, .22), 0), 'XYZ')
        g = group([o], 'br', (x, y, z), (0, 0, math.degrees(a)))
    em = pm('emit_fairy', '#ffbe6e', 1, emit=26)
    nb = int(200 * (h / 2.5) ** 1.3)
    for i in range(nb):
        t = 1 - math.sqrt(1 - (i + .5) / nb * .97)
        a = i * 2.39996 + 1.9
        R = (r * (1 - t) ** .92 + .03) * q.uniform(.74, 1.0) + .02
        bulb_((x + R * math.cos(a), y + R * math.sin(a), z0 + h * (.03 + .93 * t) - .02), .0105 if h > 1.5 else .008, em)
        if i % 14 == 0:
            light('point', (x + (R + .06) * math.cos(a), y + (R + .06) * math.sin(a), z0 + h * (.03 + .93 * t)), 1.7 if h > 1.5 else .8, 2200, .04)
    cols = [pal('#a5101c', True), pm('gold_leaf', '#d9a441', .2, 1), pal('#e9e2d4', True), pal('#1f4a3a', True)]
    nb = int(64 * (h / 2.5) ** 1.2)
    for i in range(nb):
        t = 1 - math.sqrt(1 - (i + .5) / nb * .92)
        a = i * 2.39996 + 1
        R = (r * (1 - t) ** .92 + .03) * q.uniform(.90, 1.04)
        rr = q.uniform(.028, .048) * (1 - .3 * t) * (1 if h > 1.5 else .6)
        c = (x + R * math.cos(a), y + R * math.sin(a), z0 + h * (.02 + .92 * t) - .06)
        ball(rr, cols[q.choice(4, p=[.42, .34, .16, .08])], c, 12)
    for i in range(7 if h > 1.5 else 0):
        t = .08 + .11 * i
        a = i * 2.2 + .5
        R = r * (1 - t) ** .92 + .05
        bow(x + R * math.cos(a), y + R * math.sin(a), z0 + h * (.03 + .93 * t), .11, None, (0, 0, math.degrees(a) + 90))
    V, F = [(0, -.03, 0), (0, .03, 0)], []
    s = .15 if h > 1.5 else .07
    for k in range(10):
        a = TAU * k / 10 + pi / 2
        q_ = s if k % 2 == 0 else s * .42
        V.append((q_ * math.cos(a), 0, q_ * math.sin(a)))
    for k in range(10):
        F += [(0, 2 + k, 2 + (k + 1) % 10), (1, 2 + (k + 1) % 10, 2 + k)]
    mesh('star', V, F, pm('emit_topstar', '#ffd08a', 1, emit=3.0), None).location = (x, y, z0 + h + s * .5)
    light('point', (x, y - .1, z0 + h + s * .5), 3, 2400, .05)
    if pot:
        for i, (dx, dy, w, hh, c, r_) in enumerate(((.55, -.62, .40, .26, '#9a1019', 14), (.12, -.86, .30, .18, '#e6d8b8', -10), (.78, -.12, .30, .36, '#1f4a3a', 30), (.52, -.60, .26, .16, '#c9983e', -16), (.42, -1.02, .20, .14, '#1f4a3a', 20))):
            gift_(x + dx, y + dy, .26 if i == 3 else 0, w, hh, c, ['#d9b46a', '#9a1019', '#d9b46a', '#9a1019', '#d9b46a'][i], r_)


# ------------------------------------------------------------------ gather into one mesh with UV0 + UV1
COUNT = {}
SMALL = ('cup', 'plate', 'bake', 'candle', 'jar', 'tin', 'bottle', 'bow', 'bulb', 'leaf', 'cake', 'taper', 'gift', 'vase', 'pot', 'poins', 'grinder', 'wire', 'sphere')


def gather():
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    P, N_, U, MI, CL = [], [], [], [], []
    mats, idx = [], {}
    for ob in list(bpy.context.scene.objects):
        if ob.type not in ('MESH', 'CURVE'):
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        if not nt:
            continue
        mw = np.array(ob.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        lo, ve, mi = np.empty(nt * 3, np.int32), np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
        me.loop_triangles.foreach_get('loops', lo)
        me.loop_triangles.foreach_get('vertices', ve)
        me.loop_triangles.foreach_get('material_index', mi)
        cn = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get('vector', cn)
        nn = cn.reshape(-1, 3) @ np.linalg.inv(mw[:3, :3])
        nn /= np.maximum(np.linalg.norm(nn, axis=1)[:, None], 1e-9)
        if me.uv_layers:
            uv = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[0].data.foreach_get('uv', uv)
            uv = uv.reshape(-1, 2)
        else:
            uv = np.zeros((len(me.loops), 2), np.float32)
        p, n, u = co[ve].reshape(-1, 3, 3), nn[lo].reshape(-1, 3, 3), uv[lo].reshape(-1, 3, 2)
        if np.linalg.det(mw[:3, :3]) < 0:
            p, n, u = p[:, ::-1], n[:, ::-1], u[:, ::-1]
        sl = [s.material for s in ob.material_slots] or [None]
        q = np.empty(nt, np.int32)
        for k in range(nt):
            m = sl[min(mi[k], len(sl) - 1)]
            if m.name not in idx:
                idx[m.name] = len(mats)
                mats.append(m)
            q[k] = idx[m.name]
        root = ob
        nm = ob.name
        while root.parent:
            root = root.parent
            nm = root.name + '/' + nm
        big = max(ob.dimensions) if ob.dimensions else 1
        cl = 0
        if any(s in nm for s in SMALL) or big < .25:
            cl = 2
        elif any(s in nm for s in ('chair', 'table', 'stool', 'pendant', 'sconce', 'espresso', 'books')) or big < .5:
            cl = 1
        COUNT[nm.split('/')[0].split('.')[0]] = COUNT.get(nm.split('/')[0].split('.')[0], 0) + nt
        P.append(p); N_.append(n); U.append(u); MI.append(q); CL.append(np.full(nt, cl))
        ev.to_mesh_clear()
    return np.concatenate(P), np.concatenate(N_), np.concatenate(U), np.concatenate(MI), np.concatenate(CL), mats


def assemble():
    import xatlas
    P, N_, U, MI, CL, mats = gather()
    # drop degenerate triangles
    ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    ok = ar > 1e-9
    P, N_, U, MI, CL = P[ok], N_[ok], U[ok], MI[ok], CL[ok]
    print('triangles', len(P), 'materials', len(mats))
    print(sorted(COUNT.items(), key=lambda t: -t[1])[:36])
    by = {}
    for k, m in enumerate(mats):
        by[m.name] = int((MI == k).sum())
    print(sorted(by.items(), key=lambda t: -t[1])[:24])
    # palette
    keys = list(PAL)
    n = 16
    im = np.zeros((n * 4, n * 4, 3), np.uint8)
    for (c, g), i in PAL.items():
        y, x = divmod(i, n)
        im[y * 4:y * 4 + 4, x * 4:x * 4 + 4] = [int(c[j:j + 2], 16) for j in (1, 3, 5)]
    Image.fromarray(im).save(f'{D_}/palette.png')
    m0, m1 = pm('prop_matte', '#ffffff', .75, tex=f'{D_}/palette.png'), pm('prop_gloss', '#ffffff', .28, tex=f'{D_}/palette.png')
    final = []
    remap = np.zeros(len(mats), int)
    for k, m in enumerate(mats):
        t = m
        if m.name.startswith('pal_'):
            i = int(m.name[4:])
            t = m1 if keys[i][1] else m0
            y, x = divmod(i, n)
            U[MI == k] = ((x + .5) / n, 1 - (y + .5) / n)
        if t not in final:
            final.append(t)
        remap[k] = final.index(t)
    MI = remap[MI]
    for k, m in enumerate(final):                                 # no texture: UV0 is not needed
        if not any(q.type == 'TEX_IMAGE' for q in m.node_tree.nodes):
            U[MI == k] = 0
    # emissive things and glass need no light: give them almost no atlas space
    dens = np.array([1.0, .75, .42])[CL]
    for k, m in enumerate(final):
        if m.name.startswith(('emit_', 'glass_')):
            dens[MI == k] = .06
    at = xatlas.Atlas()
    parts = []
    for v in np.unique(dens):
        s = np.where(dens == v)[0]
        flat = np.concatenate([P[s].reshape(-1, 3), N_[s].reshape(-1, 3), U[s].reshape(-1, 2), np.repeat(MI[s], 3)[:, None]], 1).astype(np.float32)
        q = np.round(flat * [1e4] * 1 if False else flat * np.array([1e4] * 3 + [200] * 3 + [4096] * 2 + [1])).astype(np.int64)
        _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
        vv = flat[first]
        inv = inv.reshape(-1, 3).astype(np.uint32)
        at.add_mesh((vv[:, :3] * v).astype(np.float32), inv, vv[:, 3:6].astype(np.float32))
        parts.append((s, vv, inv))
    co, po = xatlas.ChartOptions(), xatlas.PackOptions()
    co.max_iterations = 2
    co.normal_deviation_weight = 2.0
    po.resolution = 2048
    po.padding = 2
    po.bilinear = True
    po.bruteForce = False
    t0 = time.time()
    # binary search for the density that fills one 2048 page
    lo_, hi_, best = 20.0, 140.0, None
    at.generate(co, po)
    print('atlas', at.width, at.height, 'pages', at.atlas_count, 'util', at.utilization, 'texels/m', at.texels_per_unit, f'{time.time() - t0:.0f}s')
    V, F, UV0, UV1, NN, MM = [], [], [], [], [], []
    off = 0
    W_ = max(at.width, at.height)
    for i, (s, vv, inv) in enumerate(parts):
        vm, ind, uv = at[i]
        V.append(vv[vm, :3]); NN.append(vv[vm, 3:6]); UV0.append(vv[vm, 6:8]); UV1.append(uv * [at.width / W_, at.height / W_])
        F.append(ind.astype(np.int64) + off)
        MM.append(vv[vm[ind[:, 0]], 8].astype(int))
        off += len(vm)
    V, F, UV0, UV1, NN, MM = map(np.concatenate, (V, F, UV0, UV1, NN, MM))
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new('cafe')
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
    for m in final:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', MM.astype(np.int32))
    for nm, uv in (('UVMap', UV0), ('Light', UV1)):
        l = me.uv_layers.new(name=nm)
        l.data.foreach_set('uv', uv[F.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.validate()
    me.normals_split_custom_set([tuple(map(float, n)) for n in NN[F.ravel()]])
    ob = link(bpy.data.objects.new('cafe', me))
    for i, (x, y, z, r) in enumerate(SEATS[:6]):
        e = link(bpy.data.objects.new(f'seat_{i + 1}', None))
        e.location = (x, y, z)
        e.rotation_euler = (0, 0, math.radians(r))
    e = link(bpy.data.objects.new('view_window', None))      # sitting at the bar in the window, looking out to the street
    e.location = (2.36, 1.02, 1.32)
    e = link(bpy.data.objects.new('counter', None))
    e.location = (1.55, 5.45, 0)
    e.rotation_euler = (0, 0, math.radians(90))
    for l in LIGHTS:
        c = kelvin(l['k'])
        if l['kind'] == 'point':
            core.point(l['loc'], l['power'], c, l['size'])
        elif l['kind'] == 'spot':
            core.spot(l['loc'], l['tgt'], l['power'], c, l['ang'], l['blend'], l['size'])
        else:
            core.area(l['loc'], l['tgt'], l['size'], l['power'], c)
    print('lights', len(LIGHTS), 'verts', len(V), 'tris', len(F))
    bpy.ops.wm.save_as_mainfile(filepath=f'{D_}/cafe.blend', compress=True)


def load():
    bpy.ops.wm.open_mainfile(filepath=f'{D_}/cafe.blend')
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.render.threads_mode = 'FIXED'
    s.render.threads = 2
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 4
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 3
    return s


def look(spp=24, sc=.5):
    s = load()
    w = s.world or bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.010, .014, .024, 1)
    s.view_settings.view_transform = 'AgX'
    s.view_settings.exposure = .2
    s.cycles.samples = spp
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = int(1280 * sc), int(720 * sc)
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    s.collection.objects.link(c)
    c.data.lens = 21
    s.camera = c
    for i, (a, b) in enumerate((((.2, .5, 1.62), (-.3, 9, 1.35)), ((-.9, 8.6, 1.62), (1.2, 1.5, 1.2)), ((-1.0, 4.4, 1.6), (3.4, 5.6, 1.35)), ((.4, 6.6, 1.55), (-2.4, 10.6, 1.3)))):
        c.location = a
        c.rotation_euler = (Vector(b) - Vector(a)).to_track_quat('-Z', 'Y').to_euler()
        s.render.filepath = f'{D_}/view_{i}.png'
        bpy.ops.render.render(write_still=True)
        print('view', i, flush=True)


def bake(spp=64, size=2048):
    s = load()
    im = bpy.data.images.new('LM', size, size, float_buffer=True, alpha=True)
    im.colorspace_settings.name = 'Non-Color'
    ob = bpy.data.objects['cafe']
    for m in ob.data.materials:
        t = m.node_tree
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = im
        for q in t.nodes:
            q.select = False
        n.select = True
        t.nodes.active = n
    ob.data.uv_layers.active = ob.data.uv_layers['Light']
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    s.cycles.samples = spp
    s.cycles.use_adaptive_sampling = False
    s.render.bake.margin = 0
    s.render.bake.use_pass_color = False
    s.render.bake.use_pass_direct = s.render.bake.use_pass_indirect = True
    t0 = time.time()
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True)
    a = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(a)
    np.save(f'{D_}/light.npy', a.reshape(size, size, 4)[::-1].astype(np.float16))
    print(f'bake {time.time() - t0:.0f}s')


def export():
    import cv2
    a = np.load(f'{D_}/light.npy').astype(np.float32)
    s = load()
    ob = bpy.data.objects['cafe']
    size = a.shape[0]
    # which texels belong to charts
    F = np.empty(len(ob.data.loops) * 2, np.float32)
    ob.data.uv_layers['Light'].data.foreach_get('uv', F)
    T = F.reshape(-1, 3, 2) * size
    T[..., 1] = size - T[..., 1]
    mask = np.zeros((size, size), np.uint8)
    cv2.fillPoly(mask, [t for t in np.round(T * 16).astype(np.int32)], 1, shift=4) if False else [cv2.fillConvexPoly(mask, t, 1, shift=4) for t in np.round((T - .5) * 16).astype(np.int32)]
    mask = ((mask > 0) & (a[..., 3] > .5)).astype(np.float32)
    rgb = np.maximum(a[..., :3], 0)
    # edge-aware smoothing in log space inside charts only
    L = np.log2(rgb + .01)
    g = L.mean(-1)
    out, wsum = np.zeros_like(L), np.zeros((size, size), np.float32)
    med = cv2.GaussianBlur(g * mask, (0, 0), 2.2) / np.maximum(cv2.GaussianBlur(mask, (0, 0), 2.2), 1e-3)
    for dy in range(-7, 8):
        for dx in range(-7, 8):
            w = math.exp(-(dx * dx + dy * dy) / (2 * 3.4 ** 2))
            m2, l2, g2 = [np.roll(q, (dy, dx), (0, 1)) for q in (mask, L, med)]
            k = w * m2 * np.exp(-((g2 - med) / .42) ** 2)
            out += l2 * k[..., None]
            wsum += k
    L = out / np.maximum(wsum, 1e-6)[..., None]
    rgb = np.maximum(2 ** L - .01, 0) * mask[..., None]
    # grow charts into the gutters
    m = mask.copy()
    for _ in range(12):
        k = np.ones((3, 3), np.float32)
        n = cv2.filter2D(m, -1, k)
        c = cv2.filter2D(rgb * m[..., None], -1, k) / np.maximum(n, 1e-6)[..., None]
        new = (m < .5) & (n > 0)
        rgb[new] = c[new]
        m[new] = 1
    mean = rgb[mask > 0].mean(0)
    rgb[m < .5] = mean
    scale = float(np.percentile(rgb[mask > 0].max(-1), 99.6))
    x = np.clip(rgb / scale, 0, 1)
    e = np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
    Image.fromarray((e * 255 + .5).astype(np.uint8)).save(f'{OUT}/cafe.light.webp', quality=84, method=6)
    nd = {o.name: dict(position=[round(float(v), 3) for v in (o.location.x, o.location.z, -o.location.y)], yaw=round(math.degrees(o.rotation_euler.z), 1)) for o in bpy.data.objects if o.type == 'EMPTY'}
    json.dump(dict(model='cafe.glb', lightmap='cafe.light.webp', lightScale=round(scale, 4), note='white-surface radiance = srgbToLinear(texel) * lightScale; in three.js use lightMapIntensity = lightScale * PI', size=[8, 3.4, 11], nodes=nd), open(f'{OUT}/cafe.json', 'w'), indent=1)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o)
    for m in ob.data.materials:                      # lit bulbs carry the bake; on screen they only need to glow without turning white
        if m.name.startswith('emit_'):
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Emission Strength'].default_value = min(n.inputs['Emission Strength'].default_value, 3.0)
    raw = f'{D_}/raw.glb'
    bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', export_yup=True, export_apply=False, export_texcoords=True, export_normals=True, export_materials='EXPORT', export_image_format='AUTO', export_animations=False, export_cameras=False, export_lights=False)
    print('raw', os.path.getsize(raw) // 1024, 'KB; lightScale', scale, 'lightmap', os.path.getsize(f'{OUT}/cafe.light.webp') // 1024, 'KB')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'build':
        build()
        assemble()
    elif c == 'look':
        look(*(int(sys.argv[2]) if len(sys.argv) > 2 else 24,))
    elif c == 'bake':
        bake(*(int(sys.argv[2]) if len(sys.argv) > 2 else 64,))
    elif c == 'export':
        export()
