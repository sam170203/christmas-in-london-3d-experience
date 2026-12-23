"""Eight invented adverts for the curved Piccadilly screen, 1536 x 640.
   python3 screens.py [ids...] [--samples 40] [--scale 1] [--type-only]   hero shots in Cycles, lettering in PIL -> public/textures/screens/"""
import argparse, json, math, os, sys, time, traceback
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sets import registry  # noqa: F401  (first: it loads every set module)
from sets.common import *
from sets import common
from lib import core, post
from signs import font as ttf

WW, HH = 1536, 640
OUT = f'{core.REPO}/public/textures/screens'
RAW = f'{core.SCRATCH}/screens'
ADS = {}
CAM = {}


def ad(id, brand, theme, dur=9):
    def d(f):
        ADS[id] = dict(fn=f, brand=brand, theme=theme, dur=dur)
        return f
    return d


def cam(loc, tgt, lens=70, fstop=None, focus=None, gain=None):
    CAM.clear()
    CAM.update(loc=loc, tgt=tgt, lens=lens, fstop=fstop, focus=focus, gain=gain)


def _camera(spec=None):
    c = bpy.data.cameras.new('c')
    c.lens = CAM['lens'] * .48  # lens values below are for a double-width gate
    c.clip_start = .01
    o = link(bpy.data.objects.new('c', c))
    o.location = CAM['loc']
    o.rotation_euler = (Vector(CAM['tgt']) - Vector(CAM['loc'])).to_track_quat('-Z', 'Y').to_euler()
    if CAM['fstop']:
        c.dof.use_dof = True
        c.dof.aperture_fstop = CAM['fstop']
        c.dof.focus_distance = CAM['focus'] or (Vector(CAM['tgt']) - Vector(CAM['loc'])).length
    bpy.context.scene.camera = o
    return o


core.camera = _camera
common.GAIN = 1.0


def bokeh(n, box_, col, r=.012, s=30, seed=0):
    rs = np.random.RandomState(seed)
    ms = [M.bulb(c, s) for c in col]
    pr = [ball(r, m, (0, 0, -50), 10) for m in ms]
    for i in range(n):
        dup(pr[i % len(pr)], [rs.uniform(*b) for b in box_], scale=(rs.uniform(.5, 1.4),) * 3)


def ground(mat, y1=6):
    mesh('g', [(-9, -4, 0), (9, -4, 0), (9, y1, 0), (-9, y1, 0)], [(0, 1, 2, 3)], mat, None)


def wall(mat, y=6):
    mesh('w', [(-14, y, -2), (14, y, -2), (14, y, 9), (-14, y, 9)], [(0, 1, 2, 3)], mat, None)


# ---------------------------------------------------------------- lettering
def hexc(c):
    return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))


def put(im, s, fnt, size, xy, col='#ffffff', wt=400, track=0.0, anchor='l', glow=0, style='normal', grad=None, shadow=.55):
    """Tracked line; anchor l/m/r on x, y = baseline. Drawn at 3x and laid over with optional glow, gradient and soft shadow."""
    q = 3
    f = ImageFont.truetype(ttf(fnt, wt, style), int(size * q))
    lay = Image.new('L', (WW * q, int(size * 2.4 * q)), 0)
    d = ImageDraw.Draw(lay)
    base = int(size * 1.6 * q)
    if track < .004:
        w = f.getlength(s)
        x0 = xy[0] * q - (w / 2 if anchor == 'm' else w if anchor == 'r' else 0)
        d.text((x0, base), s, 255, font=f, anchor='ls')
    else:
        adv = [f.getlength(s[i:i + 2]) - f.getlength(s[i + 1:i + 2]) if i + 1 < len(s) else f.getlength(s[i]) for i in range(len(s))]
        w = sum(adv) + track * size * q * (len(s) - 1)
        x = xy[0] * q - (w / 2 if anchor == 'm' else w if anchor == 'r' else 0)
        for c, a in zip(s, adv):
            d.text((x, base), c, 255, font=f, anchor='ls')
            x += a + track * size * q
    a = lay.resize((WW, lay.height // q), Image.LANCZOS)
    full = Image.new('L', (WW, HH), 0)
    full.paste(a, (0, int(round(xy[1] - base / q))))
    A = np.asarray(full, np.float32)[..., None] / 255
    B = np.asarray(im, np.float32)
    if shadow:
        sh = np.asarray(full.filter(ImageFilter.GaussianBlur(9)), np.float32)[..., None] / 255
        B = B * (1 - shadow * np.clip(sh * 1.3, 0, 1))
    if glow:
        g = np.asarray(full.filter(ImageFilter.GaussianBlur(14)), np.float32)[..., None] / 255
        B = B + np.array(hexc(col), np.float32) * g * glow
    c = np.array(hexc(col), np.float32)[None, None]
    if grad:
        y0, y1 = xy[1] - size * .78, xy[1] + size * .05
        t = np.clip((np.arange(HH) - y0) / (y1 - y0), 0, 1)[:, None, None]
        stops = [np.array(hexc(k), np.float32) for k in grad]
        k = t * (len(stops) - 1)
        i = np.clip(np.floor(k).astype(int), 0, len(stops) - 2)
        S_ = np.stack(stops)
        c = S_[i[..., 0]] * (1 - (k - i)) + S_[i[..., 0] + 1] * (k - i)
    return Image.fromarray(np.clip(B * (1 - A) + c * A, 0, 255).astype(np.uint8))


def rule(im, x0, x1, y, col, w=2):
    d = ImageDraw.Draw(im)
    d.rectangle((x0, y, x1, y + w - 1), fill=hexc(col))
    return im


GOLDG = ['#fff1c4', '#e9c06a', '#a8742a', '#f4d68c']


# ---------------------------------------------------------------- the adverts
@ad('watch', 'Everard Gaunt', 'watch')
def watch_():
    world((.004, .007, .006), 1)
    wall(M.velvet('#0d2a22'), 3)
    ground(M.lacquer('#050a08', .05), 3)
    gd = M.metal('gold', .12)
    br, st_ = M.metal('brass', .2), M.metal('steel', .15)
    c = np.array([.86, 0, .72])
    ink = M.metal('chrome', .12)
    face = M.N('dial')
    q = face.node('SeparateXYZ')
    face.link(face.coord('Object'), q.inputs[0])
    face.set(base='#0e3a2d', metal=.55, rough=.32, aniso=.7, coat=.5)
    D_ = [place(lathe([(0, 0), (.50, 0), (.545, .015), (.555, .05), (.54, .085), (.515, .098), (.495, .090), (.485, .062)], gd, 120, angle=30), (0, 0, 0), (90, 0, 0)),
          place(cyl(.49, .01, face.m, 0, 120), (0, -.045, 0), (90, 0, 0))]
    y = -.0565
    for i in range(60):
        a = TAU * i / 60
        if i % 5 == 0:
            m_ = box(.020 if i % 15 else .030, .010, .085, gd, .003, base=False)
            rr = .385
            if i == 30:
                continue
        else:
            m_ = box(.0045, .002, .022, ink, 0, base=False)
            rr = .445
        m_.location = (rr * math.sin(a), y - .003, rr * math.cos(a))
        m_.rotation_euler = (0, a, 0)
        D_.append(m_)
    D_.append(place(lathe([(.125, 0), (.128, .003), (.133, .003), (.136, 0)], gd, 60), (0, y, -.25), (90, 0, 0)))
    for i in range(12):
        a = TAU * i / 12
        m_ = box(.004, .002, .018, ink, 0, base=False)
        m_.location = (.108 * math.sin(a), y - .001, -.25 + .108 * math.cos(a))
        m_.rotation_euler = (0, a, 0)
        D_.append(m_)
    for t_, f_, sz, z_ in (('EVERARD GAUNT', 'cinzel', .038, .185), ('LONDON', 'jost', .022, .145)):
        t = text(t_, f_, sz, gd, .001, spacing=1.1)
        t.location = (0, y - .002, z_)
        D_.append(t)
    for a, l, w, k in ((TAU * (10 + 9 / 60) / 12, .235, .017, 0), (TAU * 9 / 60, .37, .013, 1), (TAU * 34 / 60, .41, .0028, 2)):
        h_ = shape([[(-w * .5, -.05 - .04 * (k == 2)), (w * .5, -.05 - .04 * (k == 2)), (w, l * .70), (0, l), (-w, l * .70)]], .006, gd if k < 2 else M.lacquer('#c41424'), .0015)
        h_.location = (0, y - .016 - .008 * k, 0)
        h_.rotation_euler = (0, a, 0)
        D_.append(h_)
    s2 = shape([[(-.004, -.02), (.004, -.02), (.001, .10), (-.001, .10)]], .003, gd)
    s2.location = (0, y - .006, -.25)
    s2.rotation_euler = (0, 2.1, 0)
    D_ += [s2, ball(.018, gd, (0, y - .034, 0), 20)]
    D_.append(place(lathe([(0, .012), (.30, .010), (.44, .004), (.488, -.002)], M.glass('#ffffff', 0, 1.18), 90, smooth_pts=40, angle=180), (0, -.092, 0), (90, 0, 0)))
    cr = lathe([(0, 0), (.040, 0), (.046, .010), (.046, .055), (.040, .065), (0, .068)], gd, 120, angle=30, fn=lambda V, th, p: V * rad(1 + .05 * np.sign(np.sin(24 * th))[None] * (np.abs(p[:, 1:2] - .033) < .024), p))
    D_.append(place(cr, (.545, -.045, 0), (0, 90, 0)))
    d = group(D_, 'watch', c, (0, 0, -10))
    lug = M.metal('gold', .15)
    for s in (-1, 1):
        L = [[(c[0] + x, c[1] + .03 + .10 * t ** 1.5, c[2] + s * (.46 + 1.1 * t)) for x in (-.27 + .02 * t, -.13, 0, .13, .27 - .02 * t)] for t in np.linspace(0, 1, 16)]
        o = loft(L, M.leather('#3a1c0e', .35), 'strap', False, False)
        m = o.modifiers.new('s', 'SOLIDIFY')
        m.thickness = .05
        for x in (-.25, .25):
            tube(spline([(c[0] + x * 1.1, .03, c[2] + s * .44), (c[0] + x * 1.13, .015, c[2] + s * .54), (c[0] + x * 1.10, .07, c[2] + s * .64)], 14), .042, lug, seg=16)
    for i, (x, y, z, r, t, m) in enumerate(((.10, 1.5, 1.30, .30, 28, br), (1.55, 1.1, .92, .52, 44, br), (1.30, 1.4, .12, .34, 30, st_), (2.05, 1.5, 1.45, .34, 30, gd), (.02, 1.3, .30, .26, 26, st_))):
        g = R.gear(r, t, .05, m, 5 + i % 3)
        g.location = (x, y, z)
        g.rotation_euler = (0, i * .4, 0)
    bokeh(60, ((-.2, 3), (1.6, 2.8), (.2, 2.2)), ['#ffb866', '#ffe0a8'], .014, 22, 3)
    area((-.9, -1.6, 1.9), c, (.5, 1.2), 46, kelvin(4200))
    area((1.9, -1.0, 1.2), c, (.2, 1.4), 30, kelvin(3000))
    spot((-1.4, -.8, 2.2), (-.7, 1.0, .7), 110, kelvin(2900), 60, .9, .1)
    spot((1.8, -.4, 2.2), (1.5, 1.1, .7), 60, kelvin(2900), 60, .9, .1)
    cam((0, -3.6, .78), (0, 0, .66), 66, 1.1, 3.55)

    def ty(im):
        im = put(im, 'EVERARD GAUNT', 'cinzel', 74, (84, 276), wt=600, track=.10, grad=GOLDG)
        im = rule(im, 86, 300, 316, '#c9a25a')
        im = put(im, 'Time, kept beautifully.', 'cormorant-garamond', 50, (84, 380), '#f6ecd6', 500, style='italic' if False else 'normal')
        return put(im, 'WATCHMAKERS  ·  LONDON', 'jost', 21, (86, 436), '#c9b68c', 400, .30)
    return ty


@ad('perfume', 'Rosalind Thorne', 'perfume')
def perfume_():
    world((.02, .008, .012), 1)
    sat = M.satin('#7a0f22', .3)
    rs = np.random.RandomState(4)
    sheet(lambda U, V: ((U - .5) * 5.6, -1.2 + V * 4.2, .05 + .10 * noise1(U * 9 + V * 5, 2, 3) + .06 * np.sin(U * 26 + V * 9 + 2 * np.sin(V * 6)) + np.clip(V - .55, 0, 1) ** 2 * 6.5), 220, 160, sat)
    p = Z.perfume(1, '#f0a070', M.metal('gold', .10), 1.06)
    p.location = (-.92, .05, .10)
    p.rotation_euler = (0, 0, .2)
    bm = [M.metal('gold', .05), M.lacquer('#a30f1c', .05), M.glitter('#e8c070'), M.lacquer('#5a0812', .05), M.metal('champagne', .06)]
    for i in range(30):
        a = rs.uniform(0, TAU)
        q = rs.uniform(.55, 1.0)
        r = float(rs.choice([.05, .08, .11, .14]))
        x, y = -.92 + q * 1.35 * math.cos(a), .22 + q * .75 * math.sin(a)
        if y < -.35 and abs(x + .92) < .5 and r > .06:
            r = .05
        o = G.bauble(r, bm[i % 5], ['plain', 'rib', 'plain', 'band'][i % 4], seed=i)
        o.location = (x, y, r + .07)
        o.rotation_euler = (rs.uniform(-1.2, 1.2), rs.uniform(-1.2, 1.2), 0)
    G.garland([(-2.5, .75, .16), (-1.9, .62, .15), (-1.3, .85, .18), (-.6, .85, .18), (.0, .66, .15), (.6, .8, .16)], 1.5, 5, True, 'gold', .20)
    bokeh(130, ((-3.2, 3.2), (1.9, 2.8), (.7, 2.4)), ['#ffb060', '#ff8a6a', '#ffe0b0'], .014, 20, 8)
    area((-2.3, -.9, 1.5), (-.9, 0, .6), (.4, 1.4), 34, kelvin(4200))
    area((.3, .9, 1.8), (-.9, 0, .6), (.8, .8), 40, kelvin(3000))
    spot((-1.2, -1.5, 2.6), (-.9, .1, .3), 150, kelvin(3400), 50, .9, .1)
    spot((1.6, -1.5, 2.6), (1.3, .6, .3), 60, kelvin(3000), 60, .9, .1)
    spot((-.5, 1.3, 1.5), (-.92, .05, .45), 120, kelvin(2700), 40, .9, .12)
    spot((-1.5, 1.2, .9), (-.92, .05, .5), 60, kelvin(2700), 40, .9, .12)
    cam((0, -3.7, .80), (0, 0, .62), 66, 1.4, 3.7)

    def ty(im):
        im = put(im, 'Noël', 'pinyon-script', 270, (1050, 330), anchor='m', grad=['#fff4d8', '#f0cd86', '#c98f4a', '#f7dfa6'])
        im = put(im, 'ROSALIND THORNE', 'cinzel', 46, (1060, 440), '#fbeee0', 500, .18, 'm')
        return put(im, 'EAU DE PARFUM', 'jost', 22, (1060, 486), '#eec9b0', 400, .42, 'm')
    return ty


def _aurora(w=1800, h=600):
    """Night sky with curtains of northern lights, painted ray by ray."""
    rs = np.random.RandomState(12)
    yy = np.linspace(1, 0, h)[:, None]
    stops = [(0, '#4d7fae'), (.16, '#2f5f9a'), (.36, '#173a7c'), (.65, '#0a1d50'), (1, '#050d2c')]
    sky = np.stack([np.interp(yy[:, 0], [q for q, _ in stops], [M.srgb(c)[k] for _, c in stops]) for k in range(3)], -1)[:, None].repeat(w, 1)
    A = np.zeros((h, w, 3))
    up = np.arange(h)[::-1]                                   # height in rows from the bottom
    for x0, x1, base, amp, hh, gain, sd in ((-.05, .62, .40, .055, .34, 1.0, 1), (.38, 1.06, .46, .075, .40, 1.15, 2), (.1, .9, .60, .05, .24, .45, 3)):
        n = 3200
        t = np.linspace(0, 1, n)
        x = x0 + (x1 - x0) * t + .030 * np.sin(t * 17 + sd) + .012 * np.sin(t * 43 + 2 * sd)
        y = base + amp * np.sin(t * 7 + sd * 1.7) + .02 * np.sin(t * 23 + sd)
        ray = (.55 + .45 * noise1(t * 150, sd, 3)) * (.65 + .5 * noise1(t * 14, sd + 5, 2)) * np.sin(np.clip(t, 0, 1) * pi) ** .6
        H_ = hh * (.8 + .35 * noise1(t * 40, sd + 9, 2))
        for i in range(n):
            c = int(x[i] * w)
            if not 0 <= c < w - 1:
                continue
            q = (up / h - y[i]) / H_[i]
            v = np.where(q < 0, np.exp(-(q / .035) ** 2), np.exp(-q * 3.0)) * max(ray[i], 0) * gain
            f = np.clip(q * 1.5, 0, 1)[:, None]
            col = np.array(M.srgb('#3dffae')) * (1 - f) + np.array(M.srgb('#7a52e8')) * f
            A[:, c:c + 2] += v[:, None, None] * col[:, None] * .085
    import cv2
    A = cv2.GaussianBlur(A, (0, 0), 1.6) + .35 * cv2.GaussianBlur(A, (0, 0), 16)
    st = np.zeros((h, w))
    st[rs.randint(0, int(h * .72), 520), rs.randint(0, w, 520)] = rs.rand(520) ** 4 * 5
    st = cv2.GaussianBlur(st, (0, 0), .8)[..., None]
    p = f'{RAW}/aurora.png'
    Image.fromarray((post.enc(sky + A + st) * 255 + .5).astype(np.uint8)).save(p)
    return p


@ad('airline', 'Northerly', 'airline')
def airline_():
    world((.01, .02, .05), 1)
    mesh('sky', [(-30, 26, -3), (30, 26, -3), (30, 26, 17), (-30, 26, 17)], [(0, 1, 2, 3)], M.image(_aurora(), 1, 1.0), None, [(0, 0), (1, 0), (1, 1), (0, 1)])
    sn = M.snow()
    for i, (y0, hh, sd, off) in enumerate(((20, 6.4, 3, 0), (15, 3.4, 7, 1.4), (11, 1.5, 12, 2))):
        def f(U, V, y0=y0, hh=hh, sd=sd, off=off):
            X_ = (U - .5) * (36 - i * 6)
            Y_ = y0 + (V - .5) * 6
            r = 0
            am, fr = 1, .22
            for o in range(7):
                k = noise1(X_ * fr + 3.1 * o + 1.7 * noise1(Y_ * fr * 1.3 + o * 5, sd + o, 2), sd * 7 + o, 1)
                r = r + am * (1 - np.abs(k)) ** 2
                am *= .43
                fr *= 2.05
            return X_, Y_, hh * (r / 1.7) ** 1.35 * np.exp(-((V - .5) / .28) ** 2) - .3
        sheet(f, 520, 90, sn, angle=60)
    sheet(lambda U, V: ((U - .5) * 26, -2 + V * 12, .16 * noise1(U * 14 + V * 6, 3, 3) + .10 * noise1(V * 20, 5, 2)), 200, 90, sn)
    rs = np.random.RandomState(6)
    fir = M.needles('#0d2a24', '#c8d8e0')
    def firt(sd):
        ob = []
        for i in range(13):
            f = i / 13
            r = .30 * (1 - f) ** .9 + .02
            zz = .12 + .92 * f
            ob.append(lathe([(0, zz + .16), (r * .5, zz + .05), (r, zz - .05), (r * .8, zz - .03), (0, zz + .03)], [fir, sn][(i + sd) % 5 == 0], 26, smooth_pts=None,
                            fn=lambda V, th, p, i=i: V * rad(1 + .22 * np.sin(9 * th + i * 1.7)[None] + .12 * np.sin(17 * th + i)[None], p) - np.array([0, 0, 1]) * (.05 * np.abs(np.sin(4.5 * th + i))[None, :, None])))
        return group(ob, 'fir')
    prt = [firt(k) for k in range(3)]
    for i in range(420):
        y = rs.uniform(2.6, 11)
        x = rs.uniform(-1, 1) * (y * .75 + 3.6)
        if (abs(x - 1.7) < 1.5 and y < 5.4) or noise1(np.array([x * .5 + 40 + y * .3]), 4, 2)[0] < -.12:
            continue
        o = dup(prt[i % 3], (x, y, .02))
        k = rs.uniform(.45, 1.15)
        o.scale = (k * .8, k * .8, k * rs.uniform(1, 1.35))
    for p in prt:
        p.location = (0, -50, 0)
    # cabin with lit windows
    lg = M.wood('dark', 2, .8, 0, axis='X')
    cab = [box(1.0, .8, .46, lg, .01), shape([[(-.40, 0), (.40, 0), (0, .40)]], .98, lg)]
    cab[1].rotation_euler = (0, 0, pi / 2)
    cab[1].location = (0, 0, .46)
    for x in (-.20, .20):
        q = box(.012, .16, .19, M.emit('#ffb35a', 6), 0, loc=(-.505, x, .17))
        cab.append(q)
    cab += [box(.17, .012, .19, M.emit('#ffb35a', 6), 0, loc=(x, -.405, .17)) for x in (-.26, .28)]
    cab.append(box(.014, .13, .15, M.emit('#ffb35a', 6), 0, loc=(-.505, 0, .52)))
    for s_ in (-1, 1):
        r = box(1.24, .68, .11, sn, .05, 4, base=False)
        r.rotation_euler = (s_ * math.radians(-45), 0, 0)
        r.location = (0, s_ * .245, .70)
        cab.append(r)
    cab += [box(.13, .13, .34, M.brick('#7a4a3a', '#8a5a48', '#4a3a34', 4), .004, loc=(.25, .12, .80)), box(.15, .15, .05, sn, .02, 3, loc=(.25, .12, 1.14))]
    c = group(cab, 'cabin', (1.8, 3.0, .02), (0, 0, 38))
    point((1.1, 2.3, .3), 14, kelvin(2100), .1)
    spot((-7, -2, 9), (0, 12, 1.5), 5200, kelvin(9000), 70, 1, .6)
    spot((6, 2, 8), (1, 6, .3), 900, kelvin(8000), 80, 1, .6)
    # aeroplane, tiny and lit
    wh = M.lacquer('#eef2f6', .2)
    pl = group([lathe([(0, -.5), (.045, -.44), (.055, -.30), (.055, .28), (.03, .46), (0, .5)], wh, 24), shape([[(-.02, -.10), (.0, .06), (.55, -.16), (.55, -.22)]], .010, wh), shape([[(.02, -.10), (.0, .06), (-.55, -.16), (-.55, -.22)]], .010, wh), shape([[(0, -.36), (.18, -.50), (.18, -.53), (0, -.47)]], .008, wh), shape([[(0, -.36), (-.18, -.50), (-.18, -.53), (0, -.47)]], .008, wh)], 'plane')
    pl.scale = (1.25,) * 3
    pl.location = (4.2, 12, 6.3)
    pl.rotation_euler = (math.radians(-10), math.radians(62), math.radians(12))
    for q in ((4.0, 11.4, 6.3),):
        spot((3, 6, 9), q, 700, kelvin(4500), 30, 1, .2)
    cam((0, -5.2, 1.05), (0, 6, 1.95), 46)

    def ty(im):
        im = put(im, 'Somewhere north,', 'playfair-display', 72, (84, 236), '#ffffff', 500)
        im = put(im, "it's already snowing.", 'playfair-display', 72, (84, 322), '#ffffff', 500)
        im = put(im, 'northerly', 'outfit', 58, (84, 560), '#ffffff', 600, .02)
        return put(im, 'LONDON TO LAPLAND, DAILY', 'jost', 22, (360, 558), '#cfe2f4', 400, .24)
    return ty


@ad('chocolate', 'Delafield', 'chocolate')
def choc_():
    world((.02, .012, .01), 1)
    ground(M.lacquer('#1a0906', .10), 4)
    wall(M.velvet('#4a0d18'), 3.4)
    rs = np.random.RandomState(5)
    pr = [H.proto(('tr', k), lambda k=k: D.truffle(k)) for k in range(8)]
    for i in range(170):
        q = rs.rand() ** .7
        x = .95 + rs.normal(0, .42)
        y = rs.uniform(-.55, .9)
        zz = max(0, .40 * (1 - ((x - .95) / .8) ** 2) * (1 - ((y - .2) / .8) ** 2)) * rs.rand()
        o = dup(pr[int(rs.randint(8))], (x, y, zz))
        o.scale = (6.6,) * 3
        o.rotation_euler = (rs.normal(0, .35), rs.normal(0, .35), rs.uniform(0, 6))
    for k in range(8):
        hide(pr[k])
    b = D.choc_box(6, 4, M.lacquer('#4a0d18', .3), True, M.satin('#d9a86a'), 3, 64)
    b.scale = (5.6,) * 3
    b.location = (1.25, 1.15, .0)
    b.rotation_euler = (0, 0, -.2)
    bokeh(90, ((-3, 3), (2.4, 3.2), (.4, 2.2)), ['#ffb060', '#ffd9a0'], .014, 18, 4)
    area((-1.2, -1.2, 2.0), (.9, .1, .2), (.6, 1.0), 60, kelvin(3900))
    area((2.6, .2, 1.5), (.9, .1, .2), (.3, 1.2), 50, kelvin(2900))
    spot((.2, -1.4, 2.6), (1.0, .2, .2), 160, kelvin(3200), 60, .9, .1)
    cam((0, -3.4, 1.25), (0, .1, .56), 60, 1.6, 3.5)

    def ty(im):
        im = put(im, 'DELAFIELD', 'cinzel-decorative', 92, (84, 262), wt=700, track=.06, grad=GOLDG)
        im = put(im, 'December,', 'petit-formal-script', 54, (88, 362), '#f7e6d0')
        im = put(im, 'by the boxful.', 'petit-formal-script', 54, (88, 430), '#f7e6d0')
        return put(im, 'CHOCOLATIERS  ·  REGENT STREET', 'jost', 20, (88, 506), '#d9a87a', 400, .28)
    return ty


@ad('theatre', 'The Snow Palace', 'theatre')
def theatre_():
    world((.006, .006, .012), 1)
    ground(M.parquet('dark', 1.0, .16), 4)
    red = M.velvet('#8a0a14')
    for s in (-1, 1):
        for i in range(3):
            d = B.drape(1.25, 3.2, red, 9, .10, 3 + i + s, gather=None)
            d.location = (s * (2.75 - .62 * i), 1.0 + .5 * i, 0)
    back_ = M.N('snowback')
    s = back_.node('SeparateXYZ')
    back_.link(back_.coord('Object'), s.inputs[0])
    back_.set(base='#0c1c4a', rough=1, emit=back_.ramp(back_.rng(s.outputs[2], 0, 3, 0, 1), [(0, '#9fc4ea'), (.35, '#3f6fc0'), (1, '#0d1c58')]), emits=.42)
    wall(back_.m, 3.6)
    for i, (y, h, m) in enumerate(((3.3, 1.5, '#5a7fc0'), (3.0, 1.1, '#a9c4e8'), (2.7, .7, '#e4eef8'))):
        o = Z.paper_city(6, h, 20 + i, M.paper(m, .9, .3), .01, 'landmarks' if i == 0 else 'terrace')
        o.location = (0, y, 0)
        for x in (-1.4, 0, 1.4):
            point((x, y + .14, .4), 5, kelvin(2200), .05)
    t = R.tutu('#eef2fa', '#dfeaf8', .52, 1.30, 2, trim=M.metal('silver', .1))
    t.location = (0, .55, 0)
    for s_ in (-1, 1):
        p = R.pointe('#e8b8b4', s_)
        p.location = (s_ * .85, .35, 0)
        p.rotation_euler = (0, 0, .4 * s_)
        p.scale = (1.7,) * 3
    rs = np.random.RandomState(3)
    fl = G.bulb_mesh(.010, '#eaf4ff', 5)
    for i in range(240):
        o = fl.copy()
        link(o)
        o.hide_render = False
        o.location = (rs.uniform(-1.25, 1.25), rs.uniform(.2, 3), rs.uniform(.1, 2.6))
        k = rs.uniform(.4, 1.3)
        o.scale = (k,) * 3
    G.snow_drift(5, 1.6, .10, 4).location = (0, 1.2, 0)
    spot((-1.4, -1.6, 3.6), (0, .55, .9), 420, kelvin(5200), 26, .5, .06)
    spot((1.4, -1.6, 3.6), (0, .55, .9), 260, kelvin(4000), 26, .5, .06)
    for s_ in (-1, 1):
        spot((s_ * 1.0, -2.2, 3.0), (s_ * 2.2, 1.1, 1.2), 240, kelvin(3000), 70, .9, .2)
    spot((0, 2.4, 3.4), (0, .5, .8), 160, kelvin(7500), 50, .8, .1)
    cam((0, -4.6, 1.12), (0, .4, .98), 62)

    def ty(im):
        im = put(im, 'THE SNOW', 'limelight', 92, (74, 250), track=.02, grad=['#ffffff', '#f7e2ac', '#d9a24a', '#fff0c8'], glow=.25)
        im = put(im, 'PALACE', 'limelight', 92, (1462, 250), track=.02, anchor='r', grad=['#ffffff', '#f7e2ac', '#d9a24a', '#fff0c8'], glow=.25)
        im = put(im, 'A new Christmas ballet', 'cormorant-garamond', 40, (74, 308), '#fdf3df', 600)
        im = put(im, 'Until Twelfth Night', 'cormorant-garamond', 40, (1462, 308), '#fdf3df', 600, anchor='r')
        im = put(im, 'THE ALDERSGATE LYRIC THEATRE', 'jost', 19, (74, 590), '#f1d9a8', 500, .24)
        return put(im, '★ ★ ★ ★ ★' if False else 'EVENINGS 7.30', 'jost', 19, (1462, 590), '#f1d9a8', 500, .24, 'r')
    return ty


@ad('store', 'Trevanion', 'department')
def store_():
    world((.03, .015, .012), 1)
    ground(M.lacquer('#7a0c14', .07), 4)
    wall(M.satin('#8a0e18', .5), 3)
    rs = np.random.RandomState(7)
    pap = [M.wrap('#efe2c8', '#c9983e', 'dots'), M.wrap('#7a0c14', '#e2bd6a', 'thin'), M.wrap('#113a2c', '#e2bd6a', 'plain'), M.wrap('#efe2c8', '#8f0f1a', 'stripes', metal2=False), M.wrap('#c9983e', '#fff2cc', 'plain'), M.wrap('#113a2c', '#e2bd6a', 'diag')]
    rb = [M.satin('#8f0f1a'), M.satin('#d9ae5a', .22), M.satin('#efe2c8'), M.satin('#113a2c')]
    items = [(-1.55, .5, .55, .50, .60), (-.98, .15, .46, .42, .36), (-1.02, .16, .32, .30, .26, .365), (-1.95, -.05, .40, .36, .30), (-.45, .55, .52, .46, .78), (-.42, .02, .38, .34, .22), (-.05, .30, .34, .32, .42), (-1.50, .48, .36, .34, .28, .61), (-1.45, -.18, .34, .30, .20), (-.46, .54, .34, .30, .24, .79)]
    for i, it in enumerate(items):
        x, y, w, d, h = it[:5]
        z = it[5] if len(it) > 5 else 0
        o = X.gift(w, d, h, pap[i % 6], rb[(i * 2 + 1) % 4] if i % 6 not in (1,) else rb[1], seed=i)
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, rs.uniform(-.35, .35))
    for i in range(26):
        r = rs.choice([.05, .07, .10])
        x, y = rs.uniform(-2.3, .35), rs.uniform(-.6, -.25)
        o = G.bauble(r, [M.metal('gold', .06), M.lacquer('#a30f1c', .05), M.glitter('#e8c070'), M.lacquer('#113a2c', .05)][i % 4], ['plain', 'rib', 'band'][i % 3], seed=i)
        o.location = (x, y, r)
        o.rotation_euler = (rs.uniform(-1, 1), rs.uniform(-1, 1), 0)
    G.garland([(-2.6, .9, 1.75), (-1.7, .8, 1.55), (-.8, .8, 1.68), (.1, .9, 1.52), (1.1, 1.0, 1.70), (2.4, 1.1, 1.50)], 2.0, 3, True, 'gold', .22)
    bokeh(110, ((-3, 3), (2.0, 2.8), (.2, 2.2)), ['#ffb866', '#ffe2b0'], .014, 22, 6)
    area((-2.6, -1.4, 2.2), (-.9, .2, .4), (.6, 1.2), 70, kelvin(3900))
    area((.8, -.8, 2.2), (-.7, .2, .4), (.8, .8), 60, kelvin(3100))
    spot((-1, -2.2, 2.8), (-.9, .2, .3), 240, kelvin(3400), 60, .9, .15)
    spot((1.6, -1.5, 2.8), (1.5, 1.5, .8), 110, kelvin(3000), 80, .9, .15)
    cam((0, -4.0, 1.0), (0, .1, .74), 62, 2.2, 4.1)

    def ty(im):
        im = put(im, 'TREVANION', 'cinzel', 84, (1072, 300), wt=700, track=.12, anchor='m', grad=['#fff6dc', '#f0cf86', '#cf9a48', '#f9e3ae'])
        im = put(im, 'Christmas begins here.', 'great-vibes', 74, (1072, 400), '#fff3de', anchor='m')
        return put(im, 'OPEN LATE UNTIL CHRISTMAS EVE', 'jost', 21, (1072, 470), '#f3cfa6', 400, .28, 'm')
    return ty


@ad('tea', 'Quillfeather Tea Co.', 'tea')
def tea_():
    world((.012, .02, .018), 1)
    ground(M.wood('walnut', .5, .22, .5, axis='X'), 4)
    wall(M.paint('#0f3d36', .5, .1), 3)
    por = M.ceramic('#efe8da')
    t = H.teapot(1.0, M.ceramic('#0f4a40'), M.metal('gold', .15), M.metal('gold', .15))
    t.scale = (5.2,) * 3
    t.location = (-1.05, .2, 0)
    for x, y, r in ((-.10, -.18, .3), (-1.95, -.22, 2.6)):
        c = H.cup(mat=por, rim=M.metal('gold', .15))
        c.scale = (4.4,) * 3
        c.location = (x, y, 0)
        c.rotation_euler = (0, 0, r)
    rs = np.random.RandomState(3)
    for i, (x, y, c) in enumerate(((.32, .95, '#8a1a1a'), (-.18, 1.15, '#123a34'), (-2.35, .9, '#c9902c'))):
        o = D.tin(.055, .17, M.lacquer(c, .15), M.metal('gold', .2), sq=i % 2 == 0)
        o.scale = (4.4,) * 3
        o.location = (x, y, 0)
    for i in range(5):
        o = D.gingerbread_man()
        o.location = (-.62 + i * .16, -.55 + .05 * (i % 2), .02)
        o.rotation_euler = (math.radians(-86), 0, rs.uniform(-.5, .5))
        o.scale = (2.0,) * 3
    for i in range(7):
        h = G.holly(.34, i)
        h.location = (rs.uniform(-2.4, .2), rs.uniform(.45, .9), .04)
        h.rotation_euler = (rs.uniform(-1.4, -.9), 0, rs.uniform(0, 6))
    bokeh(110, ((-3, 3), (2.2, 2.9), (.4, 2.2)), ['#ffb866', '#ffe2b0'], .014, 20, 9)
    area((-2.8, -1.0, 2.0), (-1, .1, .4), (.5, 1.2), 60, kelvin(4300))
    area((1.2, .4, 1.8), (-.8, .1, .4), (.6, .8), 60, kelvin(2900))
    spot((-.9, -2.2, 2.8), (-.9, .1, .2), 170, kelvin(3300), 56, .9, .1)
    cam((0, -3.8, .98), (0, .1, .62), 62, 2.0, 3.9)

    def ty(im):
        # steam
        a = np.zeros((HH, WW), np.float32)
        r = np.random.RandomState(2)
        yy = np.arange(HH)
        for cx, y0 in ((690, 330), (250, 340)):
            for k in range(5):
                p = r.uniform(0, 6)
                xs = cx + 26 * np.sin(yy / 52 + p) * np.clip((y0 - yy) / 160, 0, 1.4) + r.uniform(-12, 12)
                for y in range(60, y0):
                    f = (y0 - y) / (y0 - 60)
                    a[y] += np.exp(-((np.arange(WW) - xs[y]) / (7 + 26 * f)) ** 2) * .16 * math.sin(min(f * 5, 1) * pi / 2) * (1 - f) ** 1.1
        im = Image.fromarray(np.clip(np.asarray(im, np.float32) + (a[..., None] * 200), 0, 255).astype(np.uint8))
        im = put(im, 'Put the kettle on,', 'libre-caslon-display', 74, (850, 262), '#fbf3e0')
        im = put(im, 'London.', 'libre-caslon-display', 74, (850, 346), '#fbf3e0')
        im = rule(im, 854, 1010, 388, '#d9b46a')
        return put(im, 'QUILLFEATHER TEA CO.', 'gilda-display', 30, (852, 446), '#e6c582', 400, .16)
    return ty


@ad('merry', 'London', 'greeting', 12)
def merry_():
    world((.015, .025, .06), 1)
    bg = M.N('dusk2')
    s = bg.node('SeparateXYZ')
    bg.link(bg.coord('Object'), s.inputs[0])
    bg.set(base=(0, 0, 0), rough=1, emit=bg.ramp(bg.rng(s.outputs[2], 0, 3.4, 0, 1), [(0, '#ffb98a'), (.16, '#d98a8a'), (.38, '#5f6bb0'), (.7, '#1c3478'), (1, '#0a1642')]), emits=.62)
    wall(bg.m, 4.2)
    G.snow_drift(9, 4.6, .14, 5).location = (0, -1.2, 0)
    ms = [M.paper('#6d7fb8', .9, .3), M.paper('#a9b8dc', .9, .3), M.paper('#e6e8f0', .85, .3)]
    a = Z.paper_city(7.4, 1.05, 3, ms[0], .01, 'mid')
    a.location = (0, 3.9, 0)
    for k, x, w, h, y, m in (('landmarks', 0, 6.4, 2.05, 3.2, 1),):
        o = Z.paper_city(w, h, 1, ms[m], .012, k)
        o.location = (x, y, 0)
    for x0, sd in ((-2.75, 5), (2.75, 6)):
        o = Z.paper_city(1.9, .95, sd, ms[2], .012, 'terrace')
        o.location = (x0, 2.0, 0)
        box(1.7, .004, .60, M.emit('#ffb765', 1.0), 0, loc=(x0, 2.2, .02))
    for x in np.linspace(-2.8, 2.8, 8):
        point((x, 3.4, .5), 9, kelvin(2100), .05)
        point((x, 2.2, .4), 3, kelvin(2100), .05)
    for i, (x, y, h) in enumerate(((-2.35, .9, 1.25), (2.35, .9, 1.35), (-2.85, .3, 1.0), (2.9, .3, .95))):
        t = G.tree(h, h * .30, i, 'gold', 40, 110, 'star', frost=True)
        t.location = (x, y, .03)
    gd = M.metal('gold', .30)
    for t_, f_, sz, z, tr in (('LONDON', 'cinzel', .66, .16, 1.22),):
        t = text(t_, f_, sz, gd, .05, .007, spacing=tr, weight=700)
        t.location = (0, .55, z)
    rs = np.random.RandomState(3)
    fl = G.bulb_mesh(.012, '#f2f7ff', 4)
    for i in range(330):
        o = fl.copy()
        link(o)
        o.hide_render = False
        o.location = (rs.uniform(-3.3, 3.3), rs.uniform(-1.6, 3), rs.uniform(.05, 2.9))
        k = rs.uniform(.35, 1.2)
        o.scale = (k,) * 3
    area((-2.4, -2.2, 2.4), (0, .5, .8), (1.2, 1.6), 150, kelvin(3600))
    area((2.6, -1.6, 1.8), (0, .5, .8), (.6, 1.6), 90, kelvin(2700))
    area((0, -3.4, 2.6), (0, .5, .8), (7, 1.2), 420, kelvin(3500))
    area((0, -3.0, .25), (0, .5, .8), (6, .5), 90, kelvin(2700))
    spot((0, -1, 4), (0, 3.2, 1), 900, kelvin(5200), 90, .9, .3)
    cam((0, -5.0, 1.02), (0, .5, .98), 60, gain=1.8)

    def ty(im):
        return put(im, 'Merry Christmas', 'great-vibes', 190, (768, 236), anchor='m', grad=['#fffbe8', '#ffe6a6', '#f0b95a', '#fff0c4'], glow=.30)
    return ty


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--samples', type=int, default=48)
    ap.add_argument('--scale', type=float, default=1)
    ap.add_argument('--type-only', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(RAW, exist_ok=True)
    spec = core.SPEC
    for i in a.ids or list(ADS):
        t0 = time.time()
        try:
            core.reset(seed=sum(map(ord, i)))
            spec.__dict__.update(w=4.8, h=2.0, rx=WW, ry=HH)
            if a.type_only:
                ty = ADS[i]['fn']()
                im = Image.open(f'{RAW}/{i}.png')
            else:
                ty = ADS[i]['fn']()
                core.bake_modifiers()
                lin = core.render_color(f'{RAW}/{i}.exr', spec, a.samples, a.scale, 2)
                img, w, _ = post.finish(lin, 1.0, .09, scale=a.scale, pct=98.6)
                if CAM.get('gain'):
                    img, w, _ = post.finish(lin, 1.0, .09, scale=a.scale, white=w / CAM['gain'])
                im = Image.fromarray(img).resize((WW, HH), Image.LANCZOS)
                im.save(f'{RAW}/{i}.png')
            im = ty(im)
            im.save(f'{OUT}/{i}.webp', quality=86, method=6)
            print('DONE', i, f'{time.time() - t0:.0f}s', os.path.getsize(f'{OUT}/{i}.webp') // 1024, 'KB', flush=True)
        except Exception:
            print('FAIL', i)
            traceback.print_exc()
    js = [dict(id=k, file=f'{k}.webp', brand=v['brand'], theme=v['theme'], seconds=v['dur']) for k, v in ADS.items() if os.path.exists(f'{OUT}/{k}.webp')]
    for j in js:
        px = np.asarray(Image.open(f'{OUT}/{j["file"]}').resize((96, 40)), np.float32) / 255
        lin = np.where(px <= .04045, px / 12.92, ((px + .055) / 1.055) ** 2.4)
        j['avg'] = [round(float(x), 4) for x in lin.mean((0, 1))]
    json.dump(dict(size=[WW, HH], encoding='sRGB', screens=js), open(f'{OUT}/screens.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
