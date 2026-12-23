"""Hand props. Model space = prop bone space: for hanging things the origin is the grip, Y up, Z forward (see clips.hang);
held things have their own convention, noted per prop. Every vertex is rigidly bound to PropL (the runtime shifts it to PropR)."""
import numpy as np
import geom, bake
from bake import Part
from wear import *
from wear import rbox
from mh import NB, BI

EMIT, BRASS = 12, 13
W1 = lambda p: bone_w(PropL=1)(np.asarray(p).reshape(-1, 3))


def g(name, P, **k):
    P = np.asarray(P, float); k.setdefault('slot', 0); return grid(name, P, W=W1(P).reshape(P.shape[:2] + (NB,)), **k)


def tube(name, C, r, K=8, tris=(80, 24, 0), shade=None, layer=SMOOTH, cap=True, squash=None, up=None, **k):
    C = np.asarray(C, float); n = len(C); r = np.broadcast_to(np.asarray(r, float), (n,)).copy(); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    N = np.zeros_like(C); a = np.array([0, 1., 0]) if up is None else np.array(up, float); a = a if abs(a @ T[0]) < .9 else np.array([1., 0, 0]); q = a - T[0] * (a @ T[0]); N[0] = q / np.linalg.norm(q)
    for i in range(1, n): q = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = q / np.linalg.norm(q)
    B = np.cross(T, N); th = np.linspace(0, 2 * np.pi, K, endpoint=False); s = 1. if squash is None else squash
    P = np.stack([C[i] + (np.cos(th)[:, None] * N[i] * s + np.sin(th)[:, None] * B[i]) * r[i] for i in range(n)])
    if cap: P = np.concatenate([C[:1, None].repeat(K, 1) + (P[:1] - C[:1, None]) * .02, P, C[-1:, None].repeat(K, 1) + (P[-1:] - C[-1:, None]) * .02])
    return g(name, P, cu=True, tris=tris, shade=shade or flat_shade((.1, .1, .1)), layer=layer, flip=False, **k)


def sheet_quad(name, c, x, y, shade, tris=(2, 2, 0), layer=SMOOTH, two=True, nx=2, ny=2, bow=0., **k):
    c, x, y = map(lambda q: np.asarray(q, float), (c, x, y)); u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny)); n = np.cross(x, y); n /= np.linalg.norm(n); P = c + u[..., None] * x + v[..., None] * y + n * (bow * (1 - u ** 2))[..., None]
    return g(name, P, shade=shade, tris=tris, layer=layer, two=two, flip=False, **k)


def star(u, v, r, n=6):
    """snowflake-like motif, 1 inside"""
    a = np.arctan2(v, u); d = np.hypot(u, v); q = np.abs(((a / (2 * np.pi) * n) % 1) - .5) * 2; q = 1 - q; w = d * q * np.pi / n
    m = (w < .035 * r) & (d < r); br = np.abs(w - (d - .55 * r) * .8) < .03 * r; br2 = np.abs(w - (d - .30 * r) * .8) < .03 * r; return (m | (br & (d > .55 * r) & (d < .85 * r)) | (br2 & (d > .3 * r) & (d < .55 * r))).astype(float)


def bag(kind):
    H, Wz, Dx, dr = (.36, .30, .12, .150) if kind == 'a' else (.29, .24, .10, .140); base, ink = ((.33, .018, .028), (.72, .50, .20)) if kind == 'a' else ((.40, .265, .15), (.03, .10, .055))
    rows = []; C = 48; y = np.linspace(0, 1, 15)
    a = np.linspace(0, 2 * np.pi, C, endpoint=False); e = .18; sq = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e], 1)
    for t in y:
        s = sq * [Dx / 2, Wz / 2]; pinch = 1 - .38 * t ** 1.5 * (1 - np.abs(s[:, 0]) / (Dx / 2) * .0); x = s[:, 0] * pinch; gus = np.abs(s[:, 1]) > Wz * .47; z = s[:, 1] - np.sign(s[:, 1]) * gus * .022 * t * (1 - np.abs(x) / (Dx / 2 * pinch + 1e-6)); rows.append(np.stack([x, np.full(C, -dr - H + H * t), z], 1))
    P = np.stack(rows); P[..., 0] += .003 * noise3(P * 14, 3); bot = np.concatenate([P[:1] * [.02, 1, .02], P[:1] * [.995, 1, .998]]); ins = P[::-1][:4] * [.90, 1, .96]; P = np.concatenate([bot, P, ins])
    base, ink = np.array(base), np.array(ink)
    def sh(c):
        p = c['p']; v = (p[:, 1] + dr + H) / H; side = np.abs(p[:, 0]) > Dx * .24; L = 1 + .06 * noise3(p * 30, 2) - .25 * bump(np.abs(p[:, 2]) - Wz * .485, .003); a_ = base * L[:, None]; m = star(p[:, 2], p[:, 1] + dr + H * .52, H * .24) if kind == 'a' else np.maximum(bump(np.hypot(p[:, 2], p[:, 1] + dr + H * .5) - .062, .009) * (noise3(p * 190, 5) > -.35), 0)
        bd = np.maximum(bump(v - .06, .008), bump(v - .93, .008)); k = np.clip(np.maximum(m * side, bd), 0, 1)[:, None]; a_ = a_ * (1 - k) + ink * k; a_ = a_ * np.where(c['gv'] > .72, .35, 1)[:, None]; return dict(albedo=a_, height=.0010 * noise3(p * 18, 6) + .0012 * np.abs(noise3(p * [30, 9, 9], 8)))
    o = [g('bag', P, cu=True, tris=(190, 40, 0), shade=sh, layer=SMOOTH, flip=True, dens=1.1)]; o[0].keep = None
    # rope handles
    for s in (1, -1):
        t = np.linspace(0, np.pi, 13); C_ = np.stack([s * Dx * .29 * (1 - np.sin(t) * .86), -dr - .025 + (dr + .022) * np.sin(t) ** .8, np.cos(t) * Wz * .22], 1); o.append(tube('handle', C_, .0033, 5, (70, 24, 0), flat_shade(ink * .9 if kind == 'a' else np.array((.30, .21, .12))), cap=False))
    # tissue paper
    r = np.random.default_rng(4); n = 26; th = np.linspace(0, 2 * np.pi, n, endpoint=False); Q = []
    for q, (rr, hh) in enumerate(((1., -.03), (1.02, .006), (.72, .050), (.34, .010), (.05, -.02))):
        z = rr * (1 + .16 * r.normal(size=n) * (q in (2, 3))); Q.append(np.stack([np.cos(th) * Dx * .30 * z, -dr + hh + .024 * r.normal(size=n) * (q == 2) + .01 * r.normal(size=n) * (q == 3), np.sin(th) * Wz * .44 * z], 1))
    o.append(g('tissue', np.stack(Q), cu=True, tris=(90, 22, 0), shade=lambda c: dict(albedo=np.array((.86, .84, .80)) * (1 + .1 * noise3(c['p'] * 60, 3))[:, None], height=.002 * noise3(c['p'] * 45, 4)), layer=SMOOTH, flip=True)); return o


def phone():
    def scr(c): u, v = c['p'][:, 0] / .072, c['p'][:, 1] / .034; s = np.clip(.5 + .5 * v, 0, 1); a = np.array((.10, .13, .24)) * (1 - s)[:, None] + np.array((.75, .42, .18)) * (s ** 2)[:, None] * (.6 + .4 * noise3(c['p'] * 160, 2))[:, None]; dots = (noise3(c['p'] * 420, 7) > .55)[:, None]; return dict(albedo=np.clip(a + dots * np.array((1., .75, .4)) * .8, 0, 1), height=0 * u)
    B = rbox([0, 0, 0], .076, .037, .0044, R=8, C=24, p=7.); o = [g('case', B, cu=True, tris=(60, 20, 0), shade=flat_shade((.02, .02, .024)), layer=LEATHER, flip=True)]
    s = sheet_quad('screen', [0, 0, -.0047], [-.071, 0, 0], [0, .033, 0], scr, layer=EMIT, two=False, dens=1.4); return o + [s]


def cup():
    h = .108; t = np.array([0, .0, .002, .03, .032, .078, .080, h, h + .001, h + .003, h + .006, h + .008, h + .013, h + .013]); r = np.array([.002, .0290, .0298, .0325, .0338, .0372, .0362, .0400, .0425, .0430, .0415, .0385, .0365, .002]); K = 24; a = np.linspace(0, 2 * np.pi, K, endpoint=False); P = np.stack([np.stack([np.cos(a) * q, np.full(K, y), np.sin(a) * q], 1) for y, q in zip(t, r)])
    def sh(c):
        y = c['p'][:, 1]; sl = (y > .030) & (y < .080); lid = y > h - .0005; an = np.arctan2(c['p'][:, 2], c['p'][:, 0]); a_ = np.where(lid[:, None], (.035, .032, .03), np.where(sl[:, None], np.array((.36, .235, .13)) * (1 + .08 * np.sin(an * 60))[:, None], np.array((.42, .03, .035))))
        m = star(((an + np.pi * .5 + np.pi) % (2 * np.pi) - np.pi) * .035, y - .055, .017) * sl; a_ = a_ * (1 - m[:, None]) + np.array((.85, .8, .7)) * m[:, None]; return dict(albedo=a_, height=.0004 * np.sin(an * 60) * sl)
    return [g('cup', P, cu=True, tris=(260, 60, 0), shade=sh, layer=SMOOTH, flip=True, dens=1.6)]


def songbook():
    w, h = .165, .125; u = np.linspace(-1, 1, 25); prof = np.where(np.abs(u) > .02, .020 * np.exp(-((np.abs(u) - .22) / .30) ** 2) + .004, .003); z = np.linspace(-1, 1, 3); P = np.stack([np.stack([u * w, prof, np.full(25, q * h)], 1) for q in z])
    def pg(c):
        x, zz = c['p'][:, 0], c['p'][:, 2]; ax = np.abs(x); inn = (ax > .018) & (ax < w - .014) & (np.abs(zz) < h - .016); s = ((zz + h) / .036) % 1; st = inn * (s > .25) * (np.abs((s * 9.) % 1 - .5) > .40) * (s < .82); nt = inn * (s > .2) * (s < .85) * (noise3(np.stack([x * 260, np.floor((zz + h) / .0032) * 7.3, 0 * x], 1), 3) > .58); wd = inn * (s < .14) * (noise3(np.stack([x * 420, np.floor((zz + h) / .036) * 9.7, 0 * x], 1), 5) > -.1)
        L = 1 - .75 * np.clip(st * .55 + nt + wd * .7, 0, 1); return dict(albedo=np.array((.80, .74, .62)) * (L * (1 - .35 * bump(x, .012)))[:, None], height=0 * x)
    o = [g('pages', P, tris=(48, 12, 0), shade=pg, layer=SMOOTH, flip=True, dens=1.7)]
    P2 = np.stack([np.stack([u * (w + .005), prof * .55 - .004, np.full(25, q * (h + .005))], 1) for q in z]); o.append(g('cover', P2, tris=(24, 8, 0), shade=lambda c: dict(albedo=np.array((.20, .018, .024)) * (1 + .1 * noise3(c['p'] * 60, 2))[:, None] * (1 - star(np.abs(c['p'][:, 0]) - w / 2, c['p'][:, 2], .05))[:, None] + np.array((.6, .42, .16)) * star(np.abs(c['p'][:, 0]) - w / 2, c['p'][:, 2], .05)[:, None], height=0 * c['p'][:, 0]), layer=LEATHER, flip=False)); return o


def violin():
    L = .356; z = np.linspace(0, 1, 33); hw = np.interp(z, [0, .03, .10, .22, .36, .44, .52, .60, .70, .82, .93, .985, 1.], [.02, .055, .088, .104, .090, .060, .055, .058, .076, .083, .066, .030, .018]); C = 24; a = np.linspace(0, 2 * np.pi, C, endpoint=False); rows = []
    for t, w in zip(z, hw):
        x = np.cos(a); y = np.sin(a); ed = np.abs(x) ** .35 * np.sign(x) * w; arch = .010 * np.clip(1 - (np.abs(ed) / (w + 1e-9)) ** 2, 0, 1) * np.sin(np.pi * np.clip(t, .02, .98)) ** .4; rows.append(np.stack([ed, np.sign(y) * (.016 + arch) * np.minimum(1, np.abs(y) * 4), np.full(C, t * L)], 1))
    P = np.stack(rows); P = np.concatenate([P[:1] * [.02, .3, 1], P, P[-1:] * [.02, .3, 1]])
    def sh(c):
        x, y, z_ = c['p'].T; top = y > .010; gr = np.sin(x * 900 + 2 * noise3(c['p'] * [20, 1, 6], 2)); a_ = np.where(top[:, None], (.36, .135, .035), (.22, .065, .020)) * (1 + .08 * gr + .12 * noise3(c['p'] * 14, 3))[:, None]; w = np.interp(z_ / L, z, hw); ed = bump(np.abs(x) - w + .005, .0018) * top; fh = top * bump(np.abs(x) - .036 - .010 * np.sin((z_ - .19) * 55), .0028) * (np.abs(z_ - .19) < .035); k = np.clip(np.maximum(ed * .7, fh), 0, 1)[:, None]; return dict(albedo=a_ * (1 - k) + np.array((.012, .008, .006)) * k, height=-.0006 * fh)
    o = [g('violin', P, cu=True, tris=(420, 90, 0), shade=sh, layer=LEATHER, flip=False, dens=1.4)]; blk = flat_shade((.014, .011, .010)); wood = flat_shade((.24, .075, .022))
    bx = lambda n, c, hx, hy, hz, s, t=(24, 12, 0), **k: g(n, rbox(c, hx, hy, hz, R=6, C=12, p=8., **k), cu=True, tris=t, shade=s, layer=LEATHER, flip=True, dens=.6)
    o += [bx('neck', [0, .012, .43], .012, .011, .085, wood), bx('finger', [0, .030, .36], .012, .0035, .145, blk), bx('tail', [0, .028, .062], .017, .004, .055, blk), bx('bridge', [0, .029, .195], .021, .014, .002, flat_shade((.5, .32, .16))), bx('chin', [.045, .030, .035], .034, .007, .026, blk)]
    t = np.linspace(0, 1, 12); ang = 4.2 * t; r = .017 * (1 - .75 * t); o.append(tube('scroll', np.concatenate([[[0, .012, .50], [0, .010, .535]], np.stack([0 * t, .012 + .004 + r * np.sin(ang) - .010, .565 + r * np.cos(ang) * .9], 1)]), np.r_[.011, .0105, np.linspace(.010, .006, 12)], 6, (90, 20, 0), wood, LEATHER))
    for i, (x, z_) in enumerate(((.026, .515), (-.026, .523), (.026, .533), (-.026, .541))): o.append(tube(f'peg{i}', [[0, .014, z_], [x, .014, z_]], [.0028, .0052], 5, (12, 0, 0), blk, LEATHER))
    o.append(g('strings', np.stack([np.array([[-.0165 * (1 - .45 * q), .0425 - .006 * q * 1.5, .195 + (q * .325 if q > 0 else 0)], [.0165 * (1 - .45 * q), .0425 - .006 * q * 1.5, .195 + (q * .325 if q > 0 else 0)]]) for q in (0, 1)]), tris=(2, 0, 0), shade=lambda c: dict(albedo=np.tile((.55, .53, .50), (len(c['p']), 1)), alpha=(np.abs((c['gu'] * 3.99) % 1 - .5) > .38) * 1.), layer=LEATHER, alpha=True, two=True, flip=False, dens=1.4)); return o


def bow():
    st = flat_shade((.13, .040, .015)); z = np.linspace(-.02, .73, 12); C = np.stack([0 * z, .022 - .013 * np.sin(np.pi * np.clip(z / .73, 0, 1)), z], 1); o = [tube('stick', C, .0042, 6, (110, 24, 0), st, LEATHER)]
    o.append(sheet_quad('hair', [0, .001, .365], [.0045, 0, 0], [0, 0, .355], flat_shade((.78, .74, .64)), layer=HAIRL)); o.append(g('frog', rbox([0, .010, .012], .006, .010, .022, R=5, C=10, p=6.), cu=True, tris=(24, 8, 0), shade=flat_shade((.012, .010, .010)), layer=LEATHER, flip=True)); o.append(g('tip', rbox([0, .011, .724], .004, .011, .007, R=5, C=8, p=5.), cu=True, tris=(16, 0, 0), shade=flat_shade((.7, .66, .58)), layer=LEATHER, flip=True)); return o


def sax():
    br = lambda c: dict(albedo=np.array((.78, .50, .17)) * (1 + .10 * noise3(c['p'] * 40, 2))[:, None], height=.0004 * noise3(c['p'] * 60, 3)); dk = flat_shade((.02, .018, .017))
    t = np.linspace(0, 1, 8); neck = np.concatenate([[[0, -.004, .045]], np.stack([0 * t, .004 - .062 * t ** 2, .055 + .058 * np.sin(np.pi / 2 * t) + .004], 1)]); body = np.stack([0 * t, -.065 - .425 * t, .118 - .030 * t], 1)[1:]; th = np.linspace(0, np.pi, 9)[1:]; bw = np.stack([0 * th, -.49 - .048 * np.sin(th), .088 + .046 * (1 - np.cos(th))], 1); u = np.linspace(0, 1, 8)[1:]; bell = np.stack([0 * u, -.49 + .235 * u, .180 + .020 * u + .035 * u ** 3], 1)
    C = np.concatenate([neck, body, bw, bell]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))] / 1.; s /= s[-1]; r = np.interp(s, [0, .12, .16, .55, .72, .86, .95, 1.], [.0085, .0125, .0140, .0260, .0330, .0390, .0500, .0660]); o = [tube('horn', C, r, 14, (560, 120, 0), br, BRASS, cap=False, up=[1, 0, 0], two=True)]
    o.append(tube('mouthpiece', [[0, -.002, -.018], [0, .001, .012], [0, 0, .052]], [.006, .0105, .0125], 8, (32, 8, 0), dk, LEATHER))
    for i, (y, x) in enumerate([(-.14, .020), (-.18, .022), (-.22, .023), (-.30, -.024), (-.34, -.026), (-.38, -.027), (-.43, .030)]): zc = .118 + .030 * (y + .065) / .425 + (.022 + .016 * abs(y)); a = np.linspace(0, 2 * np.pi, 10, endpoint=False); o.append(g(f'key{i}', np.stack([np.stack([x * .4 + np.cos(a) * q, y + np.sin(a) * q, np.full(10, zc + h)], 1) for q, h in ((.014, -.006), (.014, .003), (.012, .005), (.001, .004))]), cu=True, tris=(40, 0, 0), shade=br, layer=BRASS, flip=False, dens=.6))
    for x in (.026, -.028): o.append(tube('rod', [[x, -.10, .130], [x * 1.15, -.46, .100]], .0032, 5, (12, 6, 0), br, BRASS))
    return o


def present():
    s = np.array([.105, .070, .085]); c = np.array([0, -.035 - s[1], 0]); base, rib = np.array((.045, .16, .085)), np.array((.62, .05, .045)); B = rbox(c, *s, R=12, C=40, p=16.)
    def sh(q): l = (q['p'] - c) / s; k = np.maximum((np.abs(l[:, 0]) < .13) * 1., (np.abs(l[:, 2]) < .16) * 1.); d = noise3(np.round(q['p'] / .024) * 17.3, 3); fl = np.maximum(star(((q['p'][:, 0] + q['p'][:, 2]) / .042 % 1 - .5) * .042, (q['p'][:, 1] / .042 % 1 - .5) * .042, .013), 0); a = base * (1 + .05 * d)[:, None]; a = a * (1 - .8 * fl[:, None]) + np.array((.75, .60, .30)) * .8 * fl[:, None]; a = np.where(k[:, None] > 0, rib * (1 + .08 * noise3(q['p'] * 90, 2))[:, None], a); return dict(albedo=a, height=.0012 * k)
    o = [g('gift', B, cu=True, tris=(120, 40, 0), shade=sh, layer=SMOOTH, flip=True, dens=1.3)]; rs = flat_shade(rib, .12)
    for i, a in enumerate((25, 155, 205, 335)):
        a = np.radians(a); t = np.linspace(0, 2 * np.pi, 14); d = np.array([np.cos(a), 0, np.sin(a)]); q = np.array([-d[2], 0, d[0]]); P = np.stack([np.array([0, -.036, 0]) + d * ((1 - np.cos(tt)) * .032) + [0, .024 * np.sin(tt) * (1 - np.cos(tt)) * .7 + .012 * (1 - np.cos(tt)) / 2, 0] + q * np.array([[-1.], [1.]]) * (.006 + .008 * (1 - np.cos(tt)) / 2) for tt in t]); o.append(g(f'loop{i}', P, tris=(26, 8, 0), shade=rs, layer=SMOOTH, two=True))
    return o


def umbrella():
    t = np.linspace(0, 1, 9); hook = np.stack([0 * t, .035 + .042 * np.sin(np.pi * t), .042 * (1 - np.cos(np.pi * t))], 1); C = np.concatenate([[[0, -.10, 0], [0, -.03, 0], [0, .01, 0]], hook, [[0, .015, .084]]]); o = [tube('grip', C, .0105, 8, (130, 30, 0), flat_shade((.16, .060, .022)), LEATHER)]
    y = np.linspace(-.10, -.62, 14); K = 40; a = np.linspace(0, 2 * np.pi, K, endpoint=False); r = np.interp(y, [-.62, -.58, -.45, -.25, -.14, -.10], [.007, .012, .023, .030, .021, .013]); P = np.stack([np.stack([np.cos(a) * q, np.full(K, yy), np.sin(a) * q], 1) for yy, q in zip(y, r * 1.)]); f = 1 + .22 * np.sin(8 * a[None] + 5.5 * (y[:, None] + .1) / .5); P[..., 0] *= f; P[..., 2] *= f; navy = np.array((.022, .032, .070))
    o.append(g('canopy', P[::-1], cu=True, tris=(260, 60, 0), shade=lambda c: dict(albedo=navy * (1 + .15 * noise3(c['p'] * 30, 2))[:, None] * (1 - .5 * bump(c['p'][:, 1] + .30, .006))[:, None], height=.001 * noise3(c['p'] * [50, 10, 50], 3)), layer=NYLON, flip=True)); o.append(tube('ferrule', [[0, -.61, 0], [0, -.68, 0]], [.0055, .0035], 6, (24, 8, 0), flat_shade((.45, .40, .32)), LEATHER)); return o


PROPS = dict(bag_red=lambda: bag('a'), bag_kraft=lambda: bag('b'), phone=phone, cup=cup, songbook=songbook, violin=violin, bow=bow, sax=sax, present=present, umbrella=umbrella)


def all_props(): return {k: f() for k, f in PROPS.items()}
